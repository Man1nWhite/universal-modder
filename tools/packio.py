#!/usr/bin/env python3
"""One archive I/O for the repo: deterministic, max-compression `.7z`.

Every tracked pack and reference archive is a `.7z` written at LZMA2 preset 9
(the maximum), through this module, so the bytes depend only on the content:

* py7zr stores each entry's LAST_WRITE_TIME, so entries are written from a
  temp file whose mtime is pinned — ``writestr`` would stamp `now` and break
  `fresh.py`'s byte-identical rebuild comparison.
* Entry order is the caller's order: builders pass sorted names (the root
  bundle passes its deliberate pack order with the forearm fix last).

    from packio import archive_bytes, read_archive, write_archive
"""
from __future__ import annotations

import hashlib
import io
import shutil
import zipfile

import calendar
import os
import tempfile
from pathlib import Path

import py7zr

#: LZMA2 at preset 9 — the compression every tracked archive ships at.
FILTERS = [{"id": py7zr.FILTER_LZMA2, "preset": 9}]

#: Default entry mtime (UTC seconds) when a caller pins no date of its own.
EPOCH = calendar.timegm((2020, 1, 1, 0, 0, 0))


def mtime_of(date: tuple[int, ...]) -> int:
    """A pinned ``ZipInfo``-style date tuple as the UTC mtime py7zr stores."""
    return calendar.timegm(tuple(date) + (0,) * (6 - len(date)))


def write_archive(target: Path | str, entries, *, mtime: int = EPOCH) -> Path:
    """Write ``(arcname, data)`` pairs to ``target`` atomically, at preset 9."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td)
        with py7zr.SevenZipFile(tmp, "w", filters=FILTERS) as z:
            for i, (arcname, data) in enumerate(entries):
                entry = stage / f"entry-{i:06d}"
                entry.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
                os.utime(entry, (mtime, mtime))
                z.write(entry, arcname)
    os.replace(tmp, target)
    return target


def archive_bytes(entries, *, mtime: int = EPOCH) -> bytes:
    """The bytes ``write_archive`` would write, for callers that fan out copies."""
    with tempfile.TemporaryDirectory() as td:
        path = write_archive(Path(td) / "archive.7z", entries, mtime=mtime)
        return path.read_bytes()


def read_archive(path: Path | str) -> dict[str, bytes]:
    """Every member of the archive as ``{arcname: bytes}`` (directories dropped)."""
    out: dict[str, bytes] = {}
    with py7zr.SevenZipFile(path, "r") as z:
        names = z.getnames()
        if not names:
            return out
        with tempfile.TemporaryDirectory() as td:
            z.extractall(path=td)
            root = Path(td)
            for item in sorted(root.rglob("*")):
                if item.is_file():
                    out[item.relative_to(root).as_posix()] = item.read_bytes()
    return out


def archive_names(path: Path | str) -> list[str]:
    """Member names in archive order, without extracting."""
    with py7zr.SevenZipFile(path, "r") as z:
        return z.getnames()


# ---------------------------------------------------------------------------
# a read view over either suffix - zipfile.ZipFile's surface, for .zip and .7z
# ---------------------------------------------------------------------------

class _Info:
    """The zipfile.ZipFile.info bits this repo's readers touch."""
    __slots__ = ("filename",)

    def __init__(self, filename: str) -> None:
        self.filename = filename

    def is_dir(self) -> bool:
        return self.filename.endswith("/")


class ArchiveReader:
    """Read a `.zip` or a `.7z` through the zipfile calls the readers make."""

    def __init__(self, path, mode: str = "r", *args, **kwargs) -> None:
        if mode != "r":
            raise ValueError("packio archives are read-only; write with write_archive()")
        self.path = Path(path)
        if self.path.suffix.lower() == ".7z":
            try:
                self._members = read_archive(self.path)
            except Exception as error:  # py7zr's errors are not zipfile's
                raise zipfile.BadZipFile(f"{self.path}: {error}") from error
            self._zip = None
        else:
            self._members = None
            self._zip = zipfile.ZipFile(self.path)

    def read(self, name):
        key = name if isinstance(name, str) else name.filename
        if self._members is not None:
            if key not in self._members:
                raise KeyError(key)
            return self._members[key]
        return self._zip.read(key)

    def open(self, name):
        key = name if isinstance(name, str) else name.filename
        if self._members is not None:
            if key not in self._members:
                raise KeyError(key)
            return io.BytesIO(self._members[key])
        return self._zip.open(key)

    def namelist(self) -> list:
        if self._members is not None:
            return list(self._members)
        return self._zip.namelist()

    def infolist(self) -> list:
        if self._members is not None:
            return [_Info(name) for name in self._members]
        return self._zip.infolist()

    def getinfo(self, name):
        key = name if isinstance(name, str) else name.filename
        if self._members is not None:
            if key not in self._members:
                raise KeyError(key)
            return _Info(key)
        return self._zip.getinfo(key)

    def close(self) -> None:
        if self._zip is not None:
            self._zip.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        self.close()
        return False


def open(path):  # noqa: A001 - zipfile.ZipFile's name, kept so readers swap cleanly
    """Open either suffix for reading; `.7z` is raised into zipfile's error type."""
    return ArchiveReader(path)
