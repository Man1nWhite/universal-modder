#!/usr/bin/env python3
"""Inventory the supplied Rust, Sydney, Hila, Hoxton and Clover voice archives.

Requires py7zr (the repository dependency). Split volumes are concatenated in order;
7z header parsing validates that the complete archive directory is present. This is
not an audio integrity test or a transcription.

Since D152 the ledger is the absorbed record of these rows (every ``kind=id`` row carries
``source_archive``, ``archive_folder``, ``member_path`` and ``uncompressed_bytes``), so this
tool's output is an **untracked, regenerable audit**: it re-reads the archives and writes
``build/reference_audio_inventory.csv`` for comparison with the ledger.
"""
import csv
import io
from pathlib import Path

import py7zr

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'Rust': ('Rust-20261204T164847Z-1-001.7z', 3),
    'Sydney': ('sydney-20261204T164843Z-1-001.7z', 3),
    'Hila': ('Hila-20261204T164856Z-1-001.7z', 2),
    'Hoxton': ('Hoxton.7z', 1),
    'Clover': ('Clover.7z', 1),
}
OUTPUT = ROOT / 'build' / 'reference_audio_inventory.csv'


def main():
    rows = []
    for character, (base, count) in SOURCES.items():
        parts = [ROOT / 'references/voice' / f'{base}.{n:03}' for n in range(1, count + 1)]
        with py7zr.SevenZipFile(io.BytesIO(b''.join(p.read_bytes() for p in parts))) as archive:
            for item in archive.list():
                if item.is_directory:
                    continue
                name = Path(item.filename)
                if not name.name.endswith('.english.wav') or not name.name[:-12].isdigit():
                    raise ValueError(f'Unexpected archive member: {item.filename}')
                rows.append((character, base, name.parent.name, name.name[:-12], item.filename, item.uncompressed))
    rows.sort(key=lambda r: (r[0], r[2], int(r[3]), r[4]))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('character', 'archive', 'archive_folder', 'id', 'member_path', 'uncompressed_bytes'))
        writer.writerows(rows)
    print(f'{OUTPUT.relative_to(ROOT)}: {len(rows)} members')


if __name__ == '__main__':
    main()
