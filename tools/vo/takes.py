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
    """pool_key -> the PD2 bark event names that pool's clip answers.

    Hila's regular-bank map is authoritative for shared pools, including an intentionally
    empty map (e.g. `Don't.` / `No calls.`). Direct Hoxton `callout` rows on `regular_vox`
    (non-mission callouts whose `source_file` is not `mission.*`) supply their own route
    without letting per-ID aliases overwrite Hila's canonical map or inject mission IDs.
    """
    paths = [path] if path is not None else [p for p in LEDGERS if p.is_file()]
    rows: list[dict[str, str]] = []
    for ledger_path in paths:
        with ledger_path.open(newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))

    regular = [r for r in rows if r.get("bank") == "regular_vox"]
    hila_keys = {ledger_mod.pool_key(r) for r in regular
                 if r.get("heister") == "Hila" and ledger_mod.pool_key(r)}
    shared_keys: list[str] = []
    for r in regular:
        pk = ledger_mod.pool_key(r)
        if not pk:
            continue
        if pk not in hila_keys:
            if r.get("source_file", "").startswith("mission."):
                continue
            if r.get("heister") == "Hoxton" and r.get("kind") not in {"slot", "callout"}:
                continue
        if pk not in shared_keys:
            shared_keys.append(pk)

    def events(row: dict[str, str], column: str = "slot_event_ids") -> list[str]:
        return [e for e in (row.get(column) or "").split("|") if e]

    def populated(candidates: list[dict[str, str]]) -> list[str] | None:
        for row in candidates:
            value = events(row)
            if value:
                return value
        return None

    out: dict[str, list[str]] = {}
    for pk in shared_keys:
        candidates = [r for r in regular if ledger_mod.pool_key(r) == pk]
        hila = [r for r in candidates if r.get("heister") == "Hila"]
        if hila:
            out[pk] = populated(hila) or []
            continue

        hoxton = [r for r in candidates if r.get("heister") == "Hoxton"]
        if hoxton:
            take_rows = [r for r in hoxton if r.get("kind") in {"slot", "callout"}]
            if take_rows:
                value = populated(take_rows)
                if value is not None:
                    out[pk] = value
                else:
                    out[pk] = next((events(r, "event_ids") for r in take_rows
                                    if events(r, "event_ids")), [])
            else:
                out[pk] = populated(hoxton) or []
            continue

        value = populated(candidates)
        if value is not None:
            out[pk] = value
        else:
            take_list = [r for r in candidates if r.get("kind") in {"slot", "callout"}]
            out[pk] = events(take_list[0], "event_ids") if take_list else []
    return out
