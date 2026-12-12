#!/usr/bin/env python3
"""Apply declared slot remaps directly to the authoritative big tables.

    python tools/vo/remap_pack_slots.py --check
    python tools/vo/remap_pack_slots.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOX = ROOT / "voice_lines_vox"
sys.path.insert(0, str(ROOT / "tools"))
from vo import catalog, ledger  # noqa: E402
from vo.pack_slots import MOVES, RENAMES, SINGLE_MOVES  # noqa: E402

TABLE_BANKS = {"hila_miranda": {"regular_vox", "robbers_mission_gen"},
               "rust_geralt": {"char_rust"}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="report pending remaps without writing")
    args = ap.parse_args(argv)
    ledgers = {"hila_miranda": (VOX / "big_table_hila.csv", ledger.read_ledger(VOX / "big_table_hila.csv")),
               "rust_geralt": (VOX / "big_table_rust.csv", ledger.read_ledger(VOX / "big_table_rust.csv"))}
    data = catalog.read_catalog()
    pending = 0
    updates = []
    for table_name, (_path, rows) in ledgers.items():
        allowed = TABLE_BANKS[table_name]
        renames = RENAMES.get(table_name, {})
        moves = MOVES.get(table_name, {})
        singles = SINGLE_MOVES.get(table_name, {})
        for row in rows:
            if row["bank"] not in allowed or not row["take_index"]:
                continue
            key = (row["category"], row["source_file"])
            target = row["category"]
            cut_line = row["cut_line"]
            intent = row["intent"]
            if target in renames:
                target, cut_line, intent = renames[target]
                intent = intent or row["intent"]
            elif key in singles:
                target, cut_line, intent = singles[key]
            elif key in moves:
                target = moves[key]
            if target != row["category"]:
                pending += 1
                updates.append((row, target, cut_line, intent))

    if args.check:
        print(f"{pending} pending big-table slot remap(s)")
        return 1 if pending else 0

    for row, target, cut_line, intent in updates:
        old = row["category"]
        row["category"] = target
        row["cut_line"] = cut_line or row["cut_line"]
        row["intent"] = intent or row["intent"]
        for cut in data.get("cuts.csv", []):
            if cut.get("slot") == old and cut.get("id") == row.get("stream_id"):
                cut["slot"] = target
                cut["cut_line"] = row["cut_line"]
                cut["intent"] = row["intent"]
        for slot in data.get("slots.csv", []):
            if slot.get("slot") == old:
                slot["slot"] = target
                slot["cut_line"] = row["cut_line"]
                slot["hila_category"] = row["intent"]
    for path, rows in ledgers.values():
        ledger.write_ledger(path, rows)
    if updates:
        catalog.store_catalog(data)
    print(f"applied {pending} big-table slot remap(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
