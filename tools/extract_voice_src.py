#!/usr/bin/env python3
"""Extract the Geralt, Miranda and Arivus source takes from ``references/voice/`` into ``voice_src/``.

``voice_src/<Character>/<archive>/...`` mirrors each archive's audio members one-to-one, so a
take can be pruned with ``git rm`` instead of by editing an archive: delete the file, then drop
its ledger row and repack — ``tests/test_voice_src.py`` fails on any drift and names what the
archive still holds.

Refills missing files only: a file deleted from ``voice_src/`` stays deleted until it is
restored on purpose (``--force`` re-extracts everything from the archives).
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

import py7zr

ROOT = Path(__file__).resolve().parents[1]
VOICE = ROOT / "references" / "voice"
DEST = ROOT / "voice_src"

#: character -> (archive file, filename encoding of that archive's zip members; ``None`` for 7z,
#: which stores names as UTF-16). The three VO packs' recording sources, per the ledgers' own
#: ``archive``/``mp3`` columns and the take sources named in README.md.
ARCHIVES: dict[str, list[tuple[str, str | None]]] = {
    "Geralt": [
        ("GERALT VOICE (PAYDAY 2).zip", "cp866"),
        ("Geralt-Over-Rust VO v2.zip", "cp866"),
    ],
    "Miranda": [
        ("LAWSON VOICE (PAYDAY 2).7z", None),
        ("Mira 2026.12.05.7z.001", None),
        ("Mira 20261205 2.7z", None),
        ("Mira 20261205 3.7z", None),
        ("Mira 2026-12-10.7z", None),
    ],
    "Arivus": [
        ("ARIVUS VOICE (PAYDAY 2).zip", "utf-8"),
        ("Arivus 2026.12.12.7z", None),
        ("Arivus 2026.12.12 2.7z", None),
    ],
}

#: what counts as a voice file worth extracting
AUDIO = (".mp3", ".ogg", ".wav", ".flac", ".m4a", ".opus")


def stem(archive: str) -> str:
    """Folder name for an archive: ``x.zip`` / ``x.7z`` / ``x.7z.001`` -> ``x``."""
    for suffix in (".7z.001", ".7z", ".zip"):
        if archive.endswith(suffix):
            return archive[: -len(suffix)]
    return archive


def list_audio(archive: Path, encoding: str | None) -> list[str]:
    """Every audio member of one archive, by its path inside the archive."""
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive, metadata_encoding=encoding) as z:
            return [n for n in z.namelist() if n.lower().endswith(AUDIO) and not n.endswith("/")]
    with py7zr.SevenZipFile(archive) as z:
        return [n for n in z.getnames() if n.lower().endswith(AUDIO)]


def extract(force: bool = False) -> list[str]:
    """Fill ``voice_src/`` from the archives; return one summary line per archive."""
    lines: list[str] = []
    for char, archives in ARCHIVES.items():
        for name, encoding in archives:
            src = VOICE / name
            if not src.is_file():
                raise SystemExit(f"missing tracked archive: {src.relative_to(ROOT)}")
            members = list_audio(src, encoding)
            root = DEST / char / stem(name)
            if src.suffix == ".zip":
                written = kept = 0
                with zipfile.ZipFile(src, metadata_encoding=encoding) as z:
                    for member in members:
                        dest = root / member
                        if dest.is_file() and not force:
                            kept += 1
                            continue
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(z.read(member))
                        written += 1
                lines.append(f"{char}/{stem(name)}: +{written} kept {kept} of {len(members)}")
            else:
                have = [m for m in members if (root / m).is_file() and not force]
                todo = [m for m in members if m not in set(have)]
                if todo:
                    root.mkdir(parents=True, exist_ok=True)
                    with py7zr.SevenZipFile(src) as z:
                        z.extract(targets=todo, path=root)
                lines.append(
                    f"{char}/{stem(name)}: +{len(todo)} kept {len(have)} of {len(members)}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true",
                    help="re-extract every file, overwriting voice_src/ (restores deletions)")
    args = ap.parse_args(argv)
    for line in extract(force=args.force):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
