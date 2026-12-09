"""Validate extracted build inputs by archive and payload, not by sentinel files."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

from pack_checksum import sha256_file

STAMP = ".archive-cache.json"


@contextmanager
def _lock(tree: Path):
    """Serialize validation/replacement across builders and reader processes.

    The lock is a stable sibling, never inside the tree being replaced. Keep
    the file after unlocking: unlinking it would let waiters lock different
    inodes while a third process creates a new lock file.
    """
    lock = tree.with_name(f".{tree.name}.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with open(lock, "a+b") as fh:
        if os.name == "nt":
            import msvcrt

            win32 = cast(Any, msvcrt)
            locking = win32.locking
            fh.seek(0, os.SEEK_END)
            if fh.tell() == 0:
                fh.write(b"\0")
                fh.flush()
            fh.seek(0)
            while True:
                try:
                    locking(fh.fileno(), win32.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                fh.seek(0)
                win32.locking(fh.fileno(), win32.LK_UNLCK, 1)
            else:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _files(tree: Path) -> dict[str, str]:
    return {path.relative_to(tree).as_posix(): sha256_file(path)
            for path in sorted(tree.rglob("*")) if path.is_file() and path != tree / STAMP}


def _current(archive: Path, tree: Path) -> bool:
    try:
        saved = json.loads((tree / STAMP).read_text(encoding="utf-8"))
        return (isinstance(saved, dict) and saved.get("archive_sha256") == sha256_file(archive)
                and bool(saved.get("files")) and saved["files"] == _files(tree))
    except (OSError, ValueError):
        return False


def current(archive: Path, tree: Path) -> bool:
    """An altered archive, missing file, or edited payload invalidates the cache."""
    with _lock(tree):
        return _current(archive, tree)


def refresh(archive: Path, tree: Path, unpack: Callable[[Path], None],
            required: Iterable[Path | str]) -> None:
    """Extract into an empty staging tree; keep the old tree if unpacking fails.

    The exclusive lock covers the recheck as well as publication. Two builders
    that both see a stale cache therefore extract it once, and a reader cannot
    validate the stamp while another process is removing/replacing the tree.
    """
    required = tuple(required)
    tree.parent.mkdir(parents=True, exist_ok=True)
    with _lock(tree):
        if _current(archive, tree) and all((tree / name).is_file() for name in required):
            return
        digest = sha256_file(archive)
        with tempfile.TemporaryDirectory(prefix=f".{tree.name}-", dir=tree.parent) as scratch:
            output = Path(scratch) / "payload"
            output.mkdir()
            unpack(output)
            missing = [str(name) for name in required if not (output / name).is_file()]
            if missing:
                raise ValueError(f"{archive} did not contain: {', '.join(missing)}")
            if sha256_file(archive) != digest:
                raise ValueError(f"{archive} changed during extraction")
            stamp = {"archive_sha256": digest, "files": _files(output)}
            (output / STAMP).write_text(json.dumps(stamp, indent=2) + "\n", encoding="utf-8")
            if tree.is_symlink() or tree.is_file():
                tree.unlink()
            elif tree.exists():
                shutil.rmtree(tree)
            output.rename(tree)
