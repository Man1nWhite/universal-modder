#!/usr/bin/env python3
"""Verify the per-heister ledgers: the build input for both VO packs (D151/D152).

`voice_lines_vox/big_table_<heister>.csv` is the single build input for both packs: the builders
(`vo.stream`, `vo.beardlib`) read it back, and the tests and docs count and join on it. It was
generated from the retired `packs/` takes tables and the shared/ tables absorbed in D152 by the
this file; since that migration the ledgers are **hand-editable** — a hand edit is legitimate and
the packs rebuild from the rows. This file no longer generates them, because nothing can rebuild
them: the takes tables and the shared tables are gone, and anything this tool claimed to reproduce
would be re-seeding from deleted data.

What it now does is the one thing left that is worth a command: check that the five tracked
ledgers hold together.

    python tools/build_big_table.py --check

The checks are the ones `tests/test_vo_schema.py` does not make: the schema and uniqueness are
tests' work, this is the gate a CI documentation step runs, so it reports, without the test
framework, the identity every row carries and the per-slot gap of the take rows.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path.insert(0, str(ROOT / "tools"))

from vo import ledger  # noqa: E402

LEDGERS = ["big_table_clover.csv", "big_table_hila.csv", "big_table_hoxton.csv",
           "big_table_rust.csv", "big_table_sydney.csv"]
HEISTER = {"big_table_clover.csv": "Clover", "big_table_hila.csv": "Hila",
           "big_table_hoxton.csv": "Hoxton", "big_table_rust.csv": "Rust",
           "big_table_sydney.csv": "Sydney"}


def check(name: str) -> list[str]:
    path = VOX / name
    if not path.is_file():
        return [f"{name}: missing"]
    try:
        rows = ledger.read_ledger(path)
    except SystemExit as exc:
        return [f"{name}: {exc}"]
    problems: list[str] = []
    heister = HEISTER[name]
    per_kind = Counter()
    id_keys: set[tuple] = set()
    clip_keys: set[tuple] = set()
    sheet_keys: set[tuple] = set()
    takes_by_slot: dict[tuple, set[int]] = {}
    for i, r in enumerate(rows, 2):
        kind = r.get("kind", "")
        per_kind[kind] += 1
        if r.get("heister") != heister:
            problems.append(f"{name}:{i}: heister is {r.get('heister')!r}, expected {heister!r}")
        if kind == "id":
            if not r.get("stream_id"):
                problems.append(f"{name}:{i}: kind=id row with no stream_id")
            key = (r["bank"], r["stream_id"])
            if key in id_keys:
                problems.append(f"{name}:{i}: duplicate kind=id row {key}")
            id_keys.add(key)
        elif kind in ("slot", "callout"):
            if not r.get("category"):
                problems.append(f"{name}:{i}: kind={kind} row with no category")
            try:
                take = int(r["take_index"])
            except (KeyError, ValueError):
                problems.append(f"{name}:{i}: kind={kind} row with no take_index")
                continue
            key = (r["bank"], r["category"], take, kind)
            if key in clip_keys:
                problems.append(f"{name}:{i}: duplicate clip row {key}")
            clip_keys.add(key)
            takes_by_slot.setdefault((r["bank"], r["category"], kind), set()).add(take)
        elif kind == "sheet":
            if not r.get("stream_id") or not r.get("sheet_what"):
                problems.append(f"{name}:{i}: kind=sheet row missing stream_id or sheet_what")
            key = (r["bank"], r["stream_id"])
            if key in sheet_keys:
                problems.append(f"{name}:{i}: duplicate kind=sheet row {key}")
            sheet_keys.add(key)
        else:
            problems.append(f"{name}:{i}: unknown kind {kind!r}")
        if not r.get("bank"):
            problems.append(f"{name}:{i}: bank empty")
    for (bank, category, kind), take_no in sorted(takes_by_slot.items()):
        if take_no != set(range(1, len(take_no) + 1)):
            problems.append(f"{name}: {bank} {kind} {category!r}: take_index is not gapless 1..N "
                            f"(have {sorted(take_no)})")
    kinds = sorted(per_kind)
    if set(kinds) > ledger.KINDS:
        problems.append(f"{name}: kinds {kinds} not in the schema")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true",
                    help="accepted; a run is the check (nothing can regenerate the ledgers)")
    args = ap.parse_args()

    problems: list[str] = []
    totals: dict[str, int] = {}
    banks: dict[str, int] = {}
    for name in LEDGERS:
        found = check(name)
        problems.extend(found)
        path = VOX / name
        if path.is_file():
            rows = ledger.read_ledger(path)
            totals[name] = len(rows)
            for r in rows:
                banks[r["bank"]] = banks.get(r["bank"], 0) + 1

    if problems:
        for p in problems:
            print(p)
        print(f"big_table --check FAILED ({len(problems)} problem(s))")
        return 1

    total = sum(totals.values())
    per = ", ".join(f"{name.removeprefix('big_table_').removesuffix('.csv')} {n}"
                    for name, n in totals.items())
    print(f"big_table: up to date ({total} rows: {per})")
    print("            banks: " + ", ".join(f"{b} {n}" for b, n in sorted(banks.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
