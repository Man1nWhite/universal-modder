#!/usr/bin/env python3
"""Validate and migrate the five per-heister big tables.

The big tables are the complete, authoritative VO data store. This command never
rebuilds them from sheets, takes files, archives, or another directory.

    python tools/build_big_table.py --check   # validate schema and embedded catalog
    python tools/build_big_table.py --migrate # widen old headers without dropping data
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
FILES = tuple(VOX / f"big_table_{name}.csv"
              for name in ("clover", "hila", "hoxton", "rust", "sydney"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate without writing")
    parser.add_argument("--migrate", action="store_true", help="add current columns to older tables")
    args = parser.parse_args(argv)
    if args.check and args.migrate:
        parser.error("--check and --migrate are mutually exclusive")

    from vo import ledger

    errors = []
    for path in FILES:
        if not path.is_file():
            errors.append(f"{path.name} is missing")
            continue
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            header = list(reader.fieldnames or [])
        if header != ledger.FIELDS:
            if args.migrate and set(header) <= set(ledger.FIELDS):
                rows = ledger.read_ledger(path, write=True)
                ledger.write_ledger(path, rows)
                print(f"migrated {path.name} to {len(ledger.FIELDS)} columns")
            else:
                errors.append(f"{path.name}: schema mismatch; missing "
                              f"{[field for field in ledger.FIELDS if field not in header]}")
    if errors:
        print("big_table validation failed:")
        for error in errors:
            print(f"  {error}")
        return 1
    from vo.catalog import read_catalog
    try:
        catalog = read_catalog()
    except (OSError, ValueError, SystemExit) as exc:
        print(f"big_table catalog invalid: {exc}")
        return 1
    print(f"big_table: five authoritative tables valid; catalog contains {len(catalog)} datasets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
