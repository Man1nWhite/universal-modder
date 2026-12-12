#!/usr/bin/env python3
"""Verify the slot remaps declared in `tools/vo/pack_slots.py` are all applied.

A take row is keyed by the slot it answers. When the recording is for a *different* bark than the
row claims, the fix is a move; when the *slot* is the thing that is wrong, the fix is a rename and
it has to re-key every table that names the slot at once. Both were applied to the ledgers when
the packs/ tables were live (D149/D150); the ledger is now the only place those takes live, so
this file reports instead of editing.

    python3 tools/vo/remap_pack_slots.py --check

The checks:

* no row is left on a slot renamed away (`civ.killthreat`, `nade.generic`);
* every declared `(slot, source_file)` move's take is not under its old slot;
* applying every declaration to a copy of the takes table moves nothing (idempotent).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.pack_slots import MOVES, RENAMES, SINGLE_MOVES, apply_moves, apply_single_moves  # noqa: E402
from vo import takes  # noqa: E402

#: the takes-table the declaration applies to (the ledger is projected onto the takes schema)
TABLES = {
    "hila_miranda": (VOX / "big_table_hila.csv", False),
    "rust_geralt": (VOX / "big_table_rust.csv", True),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="report (the only mode)")
    args = ap.parse_args()

    problems: list[str] = []
    for table, (path, beardlib) in TABLES.items():
        rows = [dict(r) for r in takes.load_takes(path, beardlib=beardlib).rows]
        live = {(r["slot"], r["source_file"]) for r in rows}
        for old in RENAMES.get(table, {}):
            names = {r["slot"] for r in rows}
            if old in names:
                problems.append(f"{path.name}: {sum(1 for r in rows if r['slot'] == old)} take(s) "
                                f"still filed under renamed slot {old!r}")
        for (slot, source), dest in MOVES.get(table, {}).items():
            if (slot, source) in live:
                problems.append(f"{path.name}: declared move {(slot, source)!r} is still filed "
                                f"under {slot!r}")
        for (slot, source), (new, _cut_line, _token) in SINGLE_MOVES.get(table, {}).items():
            if (slot, source) in live and slot != new:
                problems.append(f"{path.name}: declared single move {(slot, source)!r} is still "
                                f"filed under {slot!r}")
        slot_events = takes.load_slot_events()
        n_moves = apply_moves(table, rows, slot_events)
        n_singles = apply_single_moves(table, rows, [])
        if n_moves or n_singles:
            problems.append(f"{path.name}: a second pass moves {n_moves + n_singles} take(s)")

    if problems:
        for p in problems:
            print(p)
        print("remap --check FAILED")
        return 1
    print("remap: up to date (all declared renames/moves applied; a second pass moves nothing)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
