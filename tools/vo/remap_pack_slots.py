#!/usr/bin/env python3
"""Apply the takes-table slot remaps in `tools/vo/pack_slots.py`.

A take row is keyed by the slot it answers. When a take was filed under the wrong slot — a taunt
in a "this is the place" pool, a "Down!" *direction* in the "stay down" hostage pool, the same
recording shipped twice — the fix is a move, and a move has to carry the take's English reference
line and keep `take_index` gapless for both the slot it left and the slot it joined.

`MOVES` is the whole edit, declaratively; this tool applies it and nothing else. Idempotent: a
row already in its destination slot is not moved again.

    python3 tools/vo/remap_pack_slots.py            # apply
    python3 tools/vo/remap_pack_slots.py --check    # report, change nothing
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.pack_slots import MOVES, apply_moves  # noqa: E402

TABLES = {
    "hila_miranda": [VOX / "packs/hila_miranda/takes.csv",
                     VOX / "packs/hila_miranda/mission_takes.csv"],
    "rust_geralt": [VOX / "packs/rust_geralt/takes.csv"],
}


def shared_slots() -> dict[str, dict[str, str]]:
    with (VOX / "shared/slots.csv").open(newline="", encoding="utf-8") as f:
        return {r["slot"]: r for r in csv.DictReader(f)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="report pending moves, write nothing")
    args = ap.parse_args(argv)
    total = 0
    for table, paths in TABLES.items():
        for path in paths:
            with path.open(newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                rows, fields = list(reader), list(reader.fieldnames or [])
            pending = sum(1 for r in rows
                          if MOVES.get(table, {}).get((r["slot"], r["source_file"]))
                          and MOVES[table][(r["slot"], r["source_file"])] != r["slot"])
            if not pending:
                print(f"{path.relative_to(ROOT)}: up to date")
                continue
            if args.check:
                print(f"{path.relative_to(ROOT)}: {pending} take(s) filed under the wrong slot")
                total += pending
                continue
            moved = apply_moves(table, rows, shared_slots())
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
            print(f"{path.relative_to(ROOT)}: {moved} take(s) moved")
            total += moved
    if args.check and total:
        print("run `python3 tools/vo/remap_pack_slots.py` to apply", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
