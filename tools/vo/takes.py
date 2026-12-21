"""The standardized VO takes-table schemas and loader.

Every projected takes table starts with the same 13 core columns — 9 authoring
columns (`AUTHORING_SCHEMA`) plus 4 shipped-clip Whisper verification columns
(`WHISPER_SCHEMA`) — followed by route-specific columns when needed (BeardLib
packs append the 5 routing columns in `BEARDLIB_COLS`). A pool may carry
several takes (`take_index` 1..N, gapless, in row order); the builders cycle
them for variety (round-robin across ids on the stream route, `<random>` on the
BeardLib route). Rows whose `kind` is not `slot` (Geralt's direct event-callout
pools) are carried through as callouts instead of shared pools.
"""
from __future__ import annotations

import csv
from pathlib import Path

from . import ledger as ledger_mod
from . import pack_slots

ROOT = Path(__file__).resolve().parents[2]

#: the 9 authoring columns every mod's takes projection opens with
AUTHORING_SCHEMA = [
    "pool_key", "kind", "take_index", "source_file", "t_start", "t_end",
    "splits", "cut_line", "clip_text",
]
#: the 4 shipped-clip Whisper columns merged into every takes projection
WHISPER_SCHEMA = [
    "duration_s", "whisper_transcript", "avg_logprob", "no_speech_prob",
]
#: the 13 core columns every mod's takes projection starts with, in order
CORE_SCHEMA = AUTHORING_SCHEMA + WHISPER_SCHEMA
#: the 5 BeardLib routing columns appended on BeardLib `<Sounds>` packs
BEARDLIB_COLS = ["prefix", "sound_id", "group_id", "ogg_name", "event_ids"]
BEARDLIB_SCHEMA = CORE_SCHEMA + BEARDLIB_COLS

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


class TakesTable:
    """A parsed takes projection: rows in order, takes grouped by pool_key, callouts aside."""

    def __init__(self, path: Path, rows: list[dict]):
        self.path = path
        self.rows = rows
        indexed: dict[str, list[tuple[int, dict]]] = {}
        self.by_pool: dict[str, list[dict]] = {}
        self.callouts: list[dict] = []
        for r in rows:
            pk = r["pool_key"]
            take = {
                **r,
                "source_ogg": r["source_file"],
                "source_mp3": r["source_file"],
            }
            if r["kind"] != "slot":
                self.callouts.append(take)
                continue
            if not pk:
                raise ValueError(f"{path.name}: a pool take names no pool_key")
            try:
                take_index = int(r["take_index"])
            except ValueError:
                raise ValueError(
                    f"{path.name}: invalid take_index for {pk!r}: {r['take_index']!r}") from None
            indexed.setdefault(pk, []).append((take_index, take))
        for pk, takes in indexed.items():
            takes.sort(key=lambda t: t[0])
            if [t[0] for t in takes] != list(range(1, len(takes) + 1)):
                raise ValueError(f"{path.name}: take_index gap for {pk!r}: {[t[0] for t in takes]}")
            self.by_pool[pk] = [t[1] for t in takes]


def load_takes(path: Path, *, beardlib: bool = False, bank: str | None = None,
               heister: str | None = None) -> TakesTable:
    """Read `voices.csv` (or a projected takes table) into a `TakesTable`."""
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        if columns == ledger_mod.FIELDS:
            rows = list(reader)
            if bank is None:
                bank = "char_rust" if beardlib else "regular_vox"
            rows = ledger_mod.as_takes_table(rows, bank, heister=heister)
            rows = [r for r in rows if ";" not in (r.get("t_start") or "")]
            columns = BEARDLIB_SCHEMA if beardlib else CORE_SCHEMA
        else:
            rows = [r for r in reader if r.get("pool_key")]
    expected = BEARDLIB_SCHEMA if beardlib else CORE_SCHEMA
    if columns[:len(expected)] != expected:
        raise SystemExit(f"{path.name} does not start with the expected takes schema {expected}")
    if beardlib:
        rows = [r for r in rows if (r.get("event_ids") or "").strip()]
    if not rows:
        raise SystemExit(f"{path} has no rows")
    return TakesTable(path, rows)


def load_pool_events(path: Path | None = None) -> dict[str, list[str]]:
    """pool_key -> the event names the pool's rows claim (D179).

    The claims come from the trusted `event_ids` cells only — the sheet wording surfaced by
    `tools/audit_intents.py`, never the removed `slot_event_ids` mapping. Pool keys are event
    ids now, so the result maps each exact event set to the individual events its rows claim;
    the value is the union over the pool's `regular_vox` rows in table order, deduplicated.
    Mission-bank rows and the mission-batch clips kept in the shared tables never claim a
    shared pool — their routes belong to the extra bank (D179; the batch is declared by
    cut line / group id in `vo.pack_slots.MISSION_POOLS`, D181).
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
                mission_batch = pack_slots.MISSION_POOLS.get(row.get("heister") or "", ())
                if (row.get("cut_line") or "") in mission_batch or (row.get("group_id") or "") in mission_batch:
                    continue
                bucket = out.setdefault(pk, [])
                for event in events(row):
                    if event not in bucket:
                        bucket.append(event)
    return out


def events(row: dict[str, str], column: str = "event_ids") -> list[str]:
    return [e for e in (row.get(column) or "").split("|") if e]
