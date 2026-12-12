#!/usr/bin/env python3
"""Apply the slot remaps declared in `tools/vo/pack_slots.py`.

A take row is keyed by the slot it answers, and the slot is what the game calls that bark on. When
the recording is for a *different* bark than the row claims, the row is wrong even though its audio
and transcript are fine — the fix is a move. When the *slot* is the thing that is wrong (its name,
`cut_line` and token taken from a neighbouring bark while the ids and takes correctly answer their
own event), the fix is a rename, and it has to re-key every table that names the slot at once.

Three kinds of edit, all declarative in `pack_slots.py`, all idempotent here:

* `RENAMES` — re-key a misnamed slot in `shared/slots.csv`, `shared/cuts.csv` and the takes tables.
* `SINGLE_MOVES` — move one take to a slot of its own family; the slot it leaves keeps the rest.
* `MOVES` — move a take between pool-level slots (the D149 `loot.secured` split).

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

from vo.pack_slots import (MOVES, RENAMES, SINGLE_MOVES, apply_moves,  # noqa: E402
                          apply_renames, apply_single_moves)

TABLES = {
    "hila_miranda": [VOX / "packs/hila_miranda/takes.csv",
                     VOX / "packs/hila_miranda/mission_takes.csv"],
    "rust_geralt": [VOX / "packs/rust_geralt/takes.csv"],
}
#: a slot name is also a key in the per-id tables, so a rename has to reach those too
ID_TABLES = {"rust_geralt": [VOX / "packs/rust_geralt/char_rust_ids.csv"]}
SLOTS_CSV = VOX / "shared/slots.csv"
CUTS_CSV = VOX / "shared/cuts.csv"


def _read(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames or [])


def _write(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def pending_rename(table: str, rows: list[dict[str, str]]) -> int:
    names = RENAMES.get(table, {})
    return sum(1 for r in rows if r["slot"] in names)


def pending_moves(table: str, rows: list[dict[str, str]]) -> int:
    singles = SINGLE_MOVES.get(table, {})
    pairs = MOVES.get(table, {})
    n = 0
    for r in rows:
        key = (r["slot"], r["source_file"])
        if key in singles and singles[key][0] != r["slot"]:
            n += 1
        elif key in pairs and pairs[key] != r["slot"]:
            n += 1
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="report pending edits, write nothing")
    args = ap.parse_args(argv)

    slot_rows, slot_fields = _read(SLOTS_CSV)
    cut_rows, cut_fields = _read(CUTS_CSV)
    tables = {table: [(p, *_read(p)) for p in paths] for table, paths in TABLES.items()}

    total = 0
    dirty = False

    # --- slot renames: one pass over the shared tables, then every takes table that names it
    for table, paths in tables.items():
        n = pending_rename(table, [r for _p, rs, _f in paths for r in rs])
        if not n:
            continue
        if args.check:
            print(f"{table}: {n} take row(s) name a slot that should be re-keyed")
            total += n
            continue
        # the shared tables are shared: rename once, then re-apply to the takes rows only
        apply_renames(table, [], slot_rows, cut_rows)
        for path, rows, fields in paths:
            apply_renames(table, rows, slot_rows, cut_rows)
            _write(path, rows, fields)
        print(f"{table}: {n} take row(s) re-keyed")
        total += n
        dirty = True

    # --- the per-id tables key on the slot too
    for table, paths in ID_TABLES.items():
        for path in paths:
            rows, fields = _read(path)
            n = pending_rename(table, rows)
            if not n:
                continue
            if args.check:
                print(f"{path.relative_to(ROOT)}: {n} id(s) keyed on a slot that should be re-keyed")
                total += n
                continue
            # the shared tables are already renamed by the pass above; rename the rows here
            apply_renames(table, rows, [], [])
            _write(path, rows, fields)
            print(f"{path.relative_to(ROOT)}: {n} id(s) re-keyed")
            total += n
            dirty = True

    # --- take moves
    for table, paths in tables.items():
        for path, rows, fields in paths:
            n = pending_moves(table, rows)
            if not n:
                print(f"{path.relative_to(ROOT)}: up to date")
                continue
            if args.check:
                print(f"{path.relative_to(ROOT)}: {n} take(s) filed under the wrong slot")
                total += n
                continue
            moved = apply_moves(table, rows, {r["slot"]: r for r in slot_rows})
            moved += apply_single_moves(table, rows, slot_rows)
            dirty = True
            _write(path, rows, fields)
            print(f"{path.relative_to(ROOT)}: {moved} take(s) moved")
            total += moved
            dirty = True

    if args.check:
        if total:
            print("run `python3 tools/vo/remap_pack_slots.py` to apply", file=sys.stderr)
            return 1
        return 0
    if dirty or total:
        _write(SLOTS_CSV, slot_rows, slot_fields)
        _write(CUTS_CSV, cut_rows, cut_fields)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
