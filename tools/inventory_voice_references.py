#!/usr/bin/env python3
"""Inventory the supplied Rust, Sydney, Hila, Hoxton and Clover voice archives.

Requires py7zr (the repository dependency). Split volumes are concatenated in order;
7z header parsing validates that the complete archive directory is present. This is
not an audio integrity test or a transcription.
"""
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
    from vo.catalog import read_catalog, store_catalog
    data = read_catalog()
    fields = ('character', 'archive', 'archive_folder', 'id', 'member_path', 'uncompressed_bytes')
    data['reference_audio_inventory.csv'] = [dict(zip(fields, row)) for row in rows]
    store_catalog(data)
    print(f'updated big_table_hila.csv catalog: {len(rows)} members')


if __name__ == '__main__':
    main()
