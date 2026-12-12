"""The standardized VO table schemas and takes-table loader.

Every mod's takes table starts with the same 18 core columns — 10 authoring
columns (`AUTHORING_SCHEMA`) plus 8 shipped-clip Whisper verification columns
(`WHISPER_SCHEMA`) — followed by route-specific columns when needed (BeardLib
packs append the 5 routing columns in `BEARDLIB_COLS`). A slot may carry
several takes (`take_index` 1..N, gapless, in row order); the builders cycle
them for variety (round-robin across ids on the stream route, `<random>` on the
BeardLib route). Rows whose `kind` is not `slot` (Geralt's direct event-callout pools)
are carried through as callouts instead of shared-slot takes.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: the 10 authoring columns every mod's takes table opens with
AUTHORING_SCHEMA = [
    "slot", "kind", "take_index", "source_file", "t_start", "t_end",
    "splits", "cut_line", "clip_text", "note",
]
#: the 8 shipped-clip Whisper verification columns merged into every takes table
WHISPER_SCHEMA = [
    "n_ids", "example_id", "duration_s", "whisper_transcript",
    "avg_logprob", "no_speech_prob", "verdict", "whisper_note",
]
#: the 18 core columns every mod's takes table starts with, in order
CORE_SCHEMA = AUTHORING_SCHEMA + WHISPER_SCHEMA
#: the 5 BeardLib routing columns appended on BeardLib `<Sounds>` packs
BEARDLIB_COLS = ["prefix", "sound_id", "group_id", "ogg_name", "event_ids"]
BEARDLIB_SCHEMA = CORE_SCHEMA + BEARDLIB_COLS

#: the slot metadata columns carried by the ledger (16 columns, absorbed from the shared tables).
SLOTS_SCHEMA = [
    "category", "uses", "cut_line", "slot_hila_category", "event_ids", "event_note",
    "clip_text", "score", "rationale", "status", "old_source_file", "old_t_start",
    "old_t_end", "old_clip_text", "removed_reason", "removed_date",
]

#: slot -> the PD2 bark event names that slot's clip answers; shared by every mod
#: (the slot metadata replicates on every row of the slot, so the ledger carries it once)
DEFAULT_LEDGER = ROOT / "voice_lines_vox" / "big_table_hila.csv"


def parse_splits(spec: str) -> list[tuple[float, float]]:
    """`a-b|c-d` phrase windows in playback order (a spliced take's real ranges)."""
    out = []
    for bit in (spec or "").split("|"):
        if "-" in bit:
            a, b = bit.split("-", 1)
            out.append((float(a), float(b)))
    return out


class TakesTable:
    """A parsed takes table: rows in file order, takes grouped by slot, callouts aside."""

    def __init__(self, path: Path, rows: list[dict]):
        self.path = path
        self.rows = rows
        indexed: dict[str, list[tuple[int, dict]]] = {}
        self.by_slot: dict[str, list[dict]] = {}
        self.callouts: list[dict] = []
        for r in rows:
            slot = r["slot"]
            take = {
                **r,
                "intent_id": slot,
                "source_ogg": r["source_file"],
                "source_mp3": r["source_file"],
            }
            if r["kind"] != "slot":
                self.callouts.append(take)
                continue
            if not slot:
                raise ValueError(f"{path.name}: a slot take names no slot")
            try:
                take_index = int(r["take_index"])
            except ValueError:
                raise ValueError(
                    f"{path.name}: invalid take_index for {slot!r}: {r['take_index']!r}") from None
            indexed.setdefault(slot, []).append((take_index, take))
        for slot, takes in indexed.items():
            takes.sort(key=lambda t: t[0])
            if [t[0] for t in takes] != list(range(1, len(takes) + 1)):
                raise ValueError(f"{path.name}: take_index gap for {slot!r}: {[t[0] for t in takes]}")
            self.by_slot[slot] = [t[1] for t in takes]


def load_takes(path: Path, *, beardlib: bool = False, bank: str | None = None) -> TakesTable:
    """Read a takes table: the 18-column core schema (or 23-column BeardLib schema).

    The BeardLib pack routes by event: a row without ``event_ids`` would ship a
    ``<sound>`` nothing ever redirects to (dead weight). Such rows stay in the CSV
    for provenance — every v2 source file keeps its row — but are excluded here,
    so the pack and every consumer of ``beardlib=True`` see only routable takes
    (the 2026-12-10 phrase matrix left ``cop.drop``/``civ.nophone`` recorded but
    event-less).
    """
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = [r for r in reader if r.get("slot")]
    if columns and columns[0] == "heister":
        # D151: a ledger, not a takes table. Project this bank's rows onto the schema callers use.
        # `bank=` picks which bank is asked about; both Hila banks default to the primary one, so
        # a caller wanting the mission bank says so.
        from . import ledger as ledger_mod
        if bank is None:
            bank = "char_rust" if beardlib else "regular_vox"
        rows = ledger_mod.as_takes_table(ledger_mod.read_ledger(path), bank)
        # a BeardLib id row pools its group's takes into `;`-joined windows; the clip row already
        # carries its own single `t_start`/`t_end`, so those rows drop out here
        rows = [r for r in rows if ";" not in (r.get("t_start") or "")]
        columns = BEARDLIB_SCHEMA if beardlib else CORE_SCHEMA
    expected = BEARDLIB_SCHEMA if beardlib else CORE_SCHEMA
    if columns[:len(expected)] != expected:
        raise SystemExit(f"{path.name} does not start with the expected takes schema {expected}")
    if beardlib:
        rows = [r for r in rows if (r.get("event_ids") or "").strip()]
    if not rows:
        raise SystemExit(f"{path} has no rows")
    return TakesTable(path, rows)


def load_slot_events(path: Path | None = None) -> dict[str, list[str]]:
    """slot -> the PD2 bark event names that slot's clip answers (see the ledger's notes).

    The ids are what PD2 actually posts (`PlayerSound:say(name)`), not the numeric
    voice-line ids of the cut tables: `<Sounds>` matches on the posted id, and the
    heister is chosen by the `robber` switch.

    The slot metadata replicates on every row of the slot (the absorbed slot table is
    retired), so the ledger carries it once per slot: the slot columns of any row
    of the slot are the slot's.
    """
    path = path or DEFAULT_LEDGER
    from . import ledger as ledger_mod

    rows = ledger_mod.read_ledger(path, write=True) if path.is_file() else []
    out: dict[str, list[str]] = {}
    # only the shared bark slots (regular_vox-bank id rows): that is what the retired
    # the absorbed slot table described — 85 rows, one event list per slot
    for r in rows:
        if r.get("bank") != "regular_vox":
            continue
        slot = r.get("category", "")
        if not slot or slot in out:
            continue
        events = [e for e in (r.get("event_ids") or "").split("|") if e]
        out[slot] = events
    return out
