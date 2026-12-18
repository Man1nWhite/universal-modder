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

from . import ledger as ledger_mod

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

#: the one voice table that holds the slot-level event/clip data (D164; was five `big_table_*`)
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


def load_takes(path: Path, *, beardlib: bool = False, bank: str | None = None,
               heister: str | None = None) -> TakesTable:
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
        if columns == ledger_mod.FIELDS:
            # the voice table (D164), not a takes table: project the rows onto the schema callers
            # use. `bank=` picks which bank is asked about (default: the heister's pack bank).
            rows = list(reader)
            if bank is None:
                bank = "char_rust" if beardlib else "regular_vox"
            rows = ledger_mod.as_takes_table(rows, bank, heister=heister)
            # a BeardLib id row pools its group's takes into `;`-joined windows; the clip row
            # already carries its own single `t_start`/`t_end`, so those rows drop out here
            rows = [r for r in rows if ";" not in (r.get("t_start") or "")]
            columns = BEARDLIB_SCHEMA if beardlib else CORE_SCHEMA
        else:
            rows = [r for r in reader if r.get("slot")]
    expected = BEARDLIB_SCHEMA if beardlib else CORE_SCHEMA
    if columns[:len(expected)] != expected:
        raise SystemExit(f"{path.name} does not start with the expected takes schema {expected}")
    if beardlib:
        rows = [r for r in rows if (r.get("event_ids") or "").strip()]
    if not rows:
        raise SystemExit(f"{path} has no rows")
    return TakesTable(path, rows)


def load_slot_events(path: Path | None = None) -> dict[str, list[str]]:
    """slot -> the PD2 bark event names that slot's clip answers.

    Read from the ledgers' slot-level `slot_event_ids` column (the retired
    `shared/slots.csv`'s `event_ids`). Hila's regular-bank map is authoritative for
    shared slots, including an intentionally empty map. A Hoxton-only direct callout
    may have retained take rows whose `slot_event_ids` cell is blank; for those rows
    the populated slot map, or the direct take's `event_ids` when no slot map exists,
    is the answer. Thus a blank first row cannot hide a later callout route, while a
    local ID alias cannot overwrite Hila's canonical map.

    Rows from the mission bank are skipped: it is dealt by numeric id and routes
    nothing, so since D162 its reference lines carry a position's name (a turret shout
    is `mark.turret`, an incursion is `assault.incoming`) with no events of their own,
    and a mission-bank row must never be what a shared slot's redirect list is read
    from.

    The ids are what PD2 actually posts (`PlayerSound:say(name)`), not the numeric
    voice-line ids of the cut tables: `<Sounds>` matches on the posted id, and the
    heister is chosen by the `robber` switch.
    """
    paths = [path] if path is not None else [p for p in LEDGERS if p.is_file()]
    rows: list[dict[str, str]] = []
    for ledger_path in paths:
        with ledger_path.open(newline="", encoding="utf-8") as f:
            rows.extend(csv.DictReader(f))

    # Keep the ledger's slot order, but select each slot's source explicitly rather
    # than letting whichever heister happens to occur first win. Mission-bank rows
    # are reference/ID assignments, not shared redirect definitions (D162).
    regular = [r for r in rows if r.get("bank") == "regular_vox" and (r.get("category") or "")]
    hila_slots = {r["category"] for r in regular if r.get("heister") == "Hila"}
    # A Hoxton-only `mission.*` category is a named mission position, not a shared
    # bark redirect (D160/D162). Direct `callout.*` groups, on the other hand, do
    # route by their own event and must remain visible to this reader.
    shared = list(dict.fromkeys(r["category"] for r in regular
                                if not r["category"].startswith("mission.")
                                or r["category"] in hila_slots))

    def events(row: dict[str, str], column: str = "slot_event_ids") -> list[str]:
        return [e for e in (row.get(column) or "").split("|") if e]

    def populated(candidates: list[dict[str, str]]) -> list[str] | None:
        for row in candidates:
            value = events(row)
            if value:
                return value
        return None

    out: dict[str, list[str]] = {}
    for slot in shared:
        candidates = [r for r in regular if r["category"] == slot]
        hila = [r for r in candidates if r.get("heister") == "Hila"]
        if hila:
            # An all-empty Hila map is a deliberate event-less slot, not a reason to
            # borrow another heister's aliases. Prefer a populated map only when the
            # authoritative ledger itself has one.
            out[slot] = populated(hila) or []
            continue

        hoxton = [r for r in candidates if r.get("heister") == "Hoxton"]
        if hoxton:
            take_rows = [r for r in hoxton if r.get("kind") in {"slot", "callout"}]
            if take_rows:
                # Take rows describe the direct callout route. Never let an ID-row
                # alias override them merely because the take's slot map is blank.
                value = populated(take_rows)
                if value is not None:
                    out[slot] = value
                else:
                    # Direct callouts historically left slot_event_ids blank on
                    # every take row; their event_ids are the actual group route.
                    out[slot] = next((events(r, "event_ids") for r in take_rows
                                      if events(r, "event_ids")), [])
            else:
                # With no retained take row, a regular-bank ID slot map is the
                # only available reference. Raw per-ID event_ids still do not
                # become a canonical route, and mission-bank rows never enter here.
                out[slot] = populated(hoxton) or []
            continue

        # Custom/single-heister ledgers use the same populated-map rule. An empty
        # map remains empty unless a direct take explicitly supplies its route.
        value = populated(candidates)
        if value is not None:
            out[slot] = value
        else:
            takes = [r for r in candidates if r.get("kind") in {"slot", "callout"}]
            out[slot] = events(takes[0], "event_ids") if takes else []
    return out
