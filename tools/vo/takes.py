"""The takes table every VO mod is built from: one row per take, grouped by slot.

A takes table starts with the same 13 columns in every mod — intent, kind, take
index, BeardLib routing, source file + trim window, wording, bark events, prefix —
followed by whatever the mod needs after them (Miranda's table adds `clip_text`,
`splits`, transcripts and `verification`). A slot may carry several takes
(`take_index` 1..N, gapless, in row order); the builders cycle them for variety
(round-robin across ids on the stream route, `<random>` on the BeardLib route).
Rows whose `kind` is not `slot` (Geralt's two summon callouts) are carried through
as callouts instead of takes.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: the 13 columns every mod's takes table starts with, in order
SCHEMA_13 = ["intent_id", "kind", "take_index", "sound_id", "group_id", "ogg_name",
             "source_mp3", "t_start", "t_end", "cut_line", "event_ids", "prefix", "note"]

#: slot -> the PD2 bark event names that slot's clip answers; shared by every mod
SLOT_EVENTS = ROOT / "voice_lines_vox/hila_stream/slot_event_ids.csv"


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
        self.by_slot: dict[str, list[dict]] = {}
        self.callouts: list[dict] = []
        for r in rows:
            slot = r["intent_id"]
            take = {**r, "slot": slot, "source_ogg": r["source_mp3"]}
            if r["kind"] != "slot":
                self.callouts.append(take)
                continue
            if not slot:
                raise ValueError(f"{path.name}: a slot take names no intent")
            try:
                take_index = int(r["take_index"])
            except ValueError:
                raise ValueError(
                    f"{path.name}: invalid take_index for {slot!r}: {r['take_index']!r}") from None
            self.by_slot.setdefault(slot, []).append((take_index, take))
        for slot, takes in self.by_slot.items():
            takes.sort(key=lambda t: t[0])
            if [t[0] for t in takes] != list(range(1, len(takes) + 1)):
                raise ValueError(f"{path.name}: take_index gap for {slot!r}: {[t[0] for t in takes]}")
            self.by_slot[slot] = [t[1] for t in takes]


def load_takes(path: Path) -> TakesTable:
    """Read a takes table: the 13-column schema, then grouped takes + callouts."""
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = [r for r in reader if r.get("intent_id")]
    if columns[:len(SCHEMA_13)] != SCHEMA_13:
        raise SystemExit(f"{path.name} does not start with the 13-column takes schema")
    if not rows:
        raise SystemExit(f"{path} has no rows")
    return TakesTable(path, rows)


def load_slot_events(path: Path = SLOT_EVENTS) -> dict[str, list[str]]:
    """slot -> the PD2 bark event names that slot's clip answers (see the CSV's notes).

    The ids are what PD2 actually posts (`PlayerSound:say(name)`), not the numeric
    voice-line ids of the cut tables: `<Sounds>` matches on the posted id, and the
    heister is chosen by the `robber` switch.
    """
    with path.open(newline="", encoding="utf-8") as f:
        return {r["slot"]: [e for e in r["event_ids"].split("|") if e]
                for r in csv.DictReader(f)}
