"""Event/clip helpers over the one voice table (no takes projection).

`voice_lines_vox/voices.csv` carries one row per event claim (D184); there is no takes
table to project and no `load_takes` loader. Builders read the ledger's rows directly
(`vo.ledger.pools`/`takes_of` group them per event), and the helpers here are the small
things several callers share: phrase-window parsing, the `event_ids` cell reader, and the
pool -> claimed-events map the tests audit against.
"""
from __future__ import annotations

import csv
from pathlib import Path

from . import ledger as ledger_mod

ROOT = Path(__file__).resolve().parents[2]

#: the one voice table that holds the event/clip data (D164; was five `big_table_*`)
LEDGERS = (ROOT / "voice_lines_vox" / "voices.csv",)


def parse_splits(spec: str) -> list[tuple[float, float]]:
    """`a-b|c-d` phrase windows in playback order (a spliced take's real ranges)."""
    out = []
    for bit in (spec or "").split("|"):
        if "-" in bit:
            a, b = bit.split("-", 1)
            out.append((float(a), float(b)))
    return out


def events(row: dict[str, str], column: str = "event_ids") -> list[str]:
    return [e for e in (row.get(column) or "").split("|") if e]


def load_pool_events(path: Path | None = None) -> dict[str, list[str]]:
    """pool_key -> the event names the pool's rows claim (D179/D184).

    The claims come from the trusted `event_ids` cells only. One row answers one event
    (D184), so a pool key is that event and its value is the deduplicated claim list.
    Only the `bank` cell scopes a claim: a row outside `regular_vox` answers its own bank
    and claims nothing here.
    """
    paths = [path] if path is not None else [p for p in LEDGERS if p.is_file()]
    out: dict[str, list[str]] = {}
    for ledger_path in paths:
        with ledger_path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("bank") != "regular_vox":
                    continue
                pk = ledger_mod.pool_key(row)
                if not pk:
                    continue
                bucket = out.setdefault(pk, [])
                for event in events(row):
                    if event not in bucket:
                        bucket.append(event)
    return out
