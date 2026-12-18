#!/usr/bin/env python3
"""Which event plays a stream id — read out of the shipped Wwise banks (D177).

The voice table states a pair per id row: `stream_id` (the numeric id the pack writes as
`<bank>/<id>.stream`) and `event_ids` (the events that are supposed to post it). Both halves are
checkable against the game, and they live in **different id spaces**:

* an `event_ids` name is the FNV-1 hash of a string, and the banks hold that hash as a HIRC
  `Event` object (type 4) — see `vo.wwise` (D174);
* a `stream_id` is not a HIRC object id at all: it is the **source id** of a HIRC `Sound` object
  (type 2), the field at body offset 5 right after the plugin id and the stream-type byte, and it
  is what names `soundbanks/streamed/<bank>/<id>.stream`.

So the only way to join them is the bank's own object graph, and that graph is walked here:

    Event (4)  --action list-->  Action (3)  --target-->  a node (Sound / container)
    Sound (2)  --`DirectParentID`-->  its parent  --> … -->  the node the action targets

`DirectParentID` is the field Wwise stores on every node's base params (`NodeBaseParams`), which
is what makes the walk possible without re-implementing the whole parameter block: for a `Sound`
the base params start after the 14-byte source record, so the field sits at body offset 23; for a
container (Random/Sequence 5, Switch 6, Actor-Mixer 7, Blend 9) the base params start at 0 and the
field sits at offset 9. Both offsets are pinned by `tests/test_vo_event_trace.py` over every
object in the two voice banks, so a format change fails the suite instead of quietly mis-tracing.

What this answers, and what it does not: it says *which events can reach a stream id in the
shipped banks*. It does not say what the line means, and it does not settle a slot — that stays
with the sheet (D175). A claimed pair the banks do not confirm is reported, never silently
rewritten.

    python3 tools/vo/trace_events.py                  # per-bank summary
    python3 tools/vo/trace_events.py --check          # compare with voices.csv, exit 1 on drift
    python3 tools/vo/trace_events.py --disagreements  # print the unconfirmed pairs
"""
from __future__ import annotations

import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools")]

from vo import ledger, wwise  # noqa: E402

ARCHIVE = ROOT / "references" / "sheets" / "Soundbanks.7z.001"
NAME_LIST = ROOT / "references" / "wwise" / "wwise-string-list.json"
WORKDIR = ROOT / "build" / "vo-banks"

#: HIRC object types this walk knows: Sound and the node types whose base params start at 0
SOUND = 2
ACTION = 3
EVENT = 4
CONTAINERS = (5, 6, 7, 9)

#: where `DirectParentID` sits in each object's body (see the module docstring)
PARENT_OFFSET = {SOUND: 23, 5: 9, 6: 9, 7: 9, 9: 9}
#: the `Sound` source record: u32 plugin id, u8 stream type, u32 source id
SOURCE_OFFSET = 5
#: an `Action` body: u16 (scope|type), u32 target; `0x03` in the low byte is "Play"
ACTION_TYPE_PLAY = 0x03
ACTION_TARGET_OFFSET = 2


def var(blob: bytes, pos: int) -> tuple[int, int]:
    """Wwise `var`: 7 bits per byte, continuation in the top bit. Returns (value, next pos)."""
    value = blob[pos] & 0x7F
    while blob[pos] & 0x80:
        pos += 1
        value = (value << 7) | (blob[pos] & 0x7F)
    return value, pos + 1


def action_target(obj_id: int, body: bytes) -> int | None:
    """The node a Play action points at, else None (a Stop/SetState action routes no audio)."""
    if len(body) < ACTION_TARGET_OFFSET + 4:
        return None
    if struct.unpack_from("<H", body, 0)[0] & 0xFF != ACTION_TYPE_PLAY:
        return None
    return struct.unpack_from("<I", body, ACTION_TARGET_OFFSET)[0]


def event_actions(body: bytes) -> list[int]:
    """The action ids an Event lists."""
    if not body:
        return []
    count, pos = var(body, 0)
    return [struct.unpack_from("<I", body, pos + 4 * i)[0]
            for i in range(count) if pos + 4 * i + 4 <= len(body)]


def parent_of(obj_id: int, kind: int, body: bytes) -> int:
    """`DirectParentID`, or 0 when the node sits at the top of the hierarchy."""
    offset = PARENT_OFFSET.get(kind)
    if offset is None or len(body) < offset + 4:
        return 0
    return struct.unpack_from("<I", body, offset)[0]


def source_id(kind: int, body: bytes) -> int | None:
    """The streamed file id a Sound plays (`<id>.stream`), None for anything else."""
    if kind != SOUND or len(body) < SOURCE_OFFSET + 4:
        return None
    return struct.unpack_from("<I", body, SOURCE_OFFSET)[0]


def bank_objects(path: Path) -> dict[int, tuple[int, bytes]]:
    """Every HIRC object of one bank: id -> (type, body without the id)."""
    sections = wwise.sections(Path(path).read_bytes())
    if "HIRC" not in sections:
        return {}
    return wwise.objects(sections["HIRC"][0])


def events_of_target(objs: dict[int, tuple[int, bytes]]) -> dict[int, set[int]]:
    """Node id -> the Event ids whose Play action targets it."""
    events_of_action: dict[int, set[int]] = defaultdict(set)
    for obj_id, (kind, body) in objs.items():
        if kind == EVENT:
            for act in event_actions(body):
                events_of_action[act].add(obj_id)
    out: dict[int, set[int]] = defaultdict(set)
    for obj_id, (kind, body) in objs.items():
        if kind != ACTION:
            continue
        target = action_target(obj_id, body)
        if target is not None:
            out[target] |= events_of_action.get(obj_id, set())
    return out


def trace(objs: dict[int, tuple[int, bytes]]) -> dict[int, set[int]]:
    """Source id -> the Event ids that reach a Sound playing it, through the parent chain."""
    targeted = events_of_target(objs)

    def walk(node: int) -> set[int]:
        found: set[int] = set()
        seen: set[int] = set()
        while node and node in objs and node not in seen:
            seen.add(node)
            found |= targeted.get(node, set())
            kind, body = objs[node]
            node = parent_of(node, kind, body)
        return found

    out: dict[int, set[int]] = defaultdict(set)
    for obj_id, (kind, body) in objs.items():
        sid = source_id(kind, body)
        if sid is not None:
            out[sid] |= walk(obj_id)
    return out


def hash_to_names() -> dict[int, set[str]]:
    """FNV-1 hash -> every spelling we know for it (the community dump plus this table's own)."""
    names: set[str] = set()
    if NAME_LIST.is_file():
        names |= set(json.loads(NAME_LIST.read_text(encoding="utf-8")))
    for row in ledger.read_ledger(ledger.voices_path(ROOT / "voice_lines_vox")):
        for column in ("event_ids", "slot_event_ids"):
            names |= {n.strip() for n in (row.get(column) or "").split("|") if n.strip()}
    out: dict[int, set[str]] = defaultdict(set)
    for name in names:
        out[wwise.fnv1(name)].add(name)
    return out


def bank_paths() -> dict[str, Path]:
    """`bank` -> its `.bnk`, extracting the shipped archive under the gitignored `build/` once."""
    banks = WORKDIR / "Soundbanks"
    if not banks.is_dir() or not any(banks.glob("*.bnk")):
        if not ARCHIVE.is_file():
            return {}
        import py7zr  # local import: only a real bank walk needs the archive reader

        WORKDIR.mkdir(parents=True, exist_ok=True)
        with py7zr.SevenZipFile(ARCHIVE) as archive:
            archive.extract(path=str(WORKDIR),
                            targets=[n for n in archive.getnames() if n.endswith(".bnk")])
    return {path.stem: path for path in sorted(banks.glob("*.bnk"))}


def claims() -> dict[tuple[str, int], set[str]]:
    """`(bank, stream_id)` -> the event names `voices.csv` says post it."""
    out: dict[tuple[str, int], set[str]] = defaultdict(set)
    for row in ledger.read_ledger(ledger.voices_path(ROOT / "voice_lines_vox")):
        if row["kind"] != "id" or not row["stream_id"].isdigit():
            continue
        for name in (row["event_ids"] or "").split("|"):
            if name.strip():
                out[(row["bank"], int(row["stream_id"]))].add(name.strip())
    return out


#: the pairs the shipped banks confirm today, per bank: (confirmed, unconfirmed, absent).
#: A change here means either the table moved or the banks are read differently; both are
#: decisions, so the numbers are pinned rather than "fixed" silently.
BASELINE = {
    "regular_vox": (781, 586, 211),
    "robbers_mission_gen": (102, 35, 45),
}


def compare(paths: dict[str, Path], names: dict[int, set[str]],
            want: dict[tuple[str, int], set[str]]) -> dict[str, tuple[int, int, int]]:
    """Per bank: (confirmed, unconfirmed, absent) over the table's `event_ids` claims."""
    out: dict[str, tuple[int, int, int]] = {}
    for bank, path in paths.items():
        traced = trace(bank_objects(path))
        confirmed = unconfirmed = absent = 0
        for (claim_bank, sid), claimed in want.items():
            if claim_bank != bank:
                continue
            found = {name for event in traced.get(sid, ()) for name in names.get(event, ())}
            if not found and sid not in traced:
                absent += 1
            elif claimed & found:
                confirmed += 1
            else:
                unconfirmed += 1
        out[bank] = (confirmed, unconfirmed, absent)
    return out


def disagreements(paths: dict[str, Path], names: dict[int, set[str]],
                  want: dict[tuple[str, int], set[str]], limit: int | None = None) -> list[str]:
    """The claimed pairs no shipped event confirms, one line each."""
    lines: list[str] = []
    for bank, path in paths.items():
        traced = trace(bank_objects(path))
        for (claim_bank, sid), claimed in sorted(want.items()):
            if claim_bank != bank or sid not in traced:
                continue
            found = {name for event in traced[sid] for name in names.get(event, ())}
            if claimed & found:
                continue
            said = sorted(found)
            shown = "|".join(said[:6]) + (f" (+{len(said) - 6} more)" if len(said) > 6 else "")
            lines.append(f"{bank} {sid}: claims {'|'.join(sorted(claimed))}; "
                         f"the banks say {shown or '(no named event)'}")
            if limit is not None and len(lines) >= limit:
                return lines
    return lines


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    paths = bank_paths()
    if not paths:
        print(f"FAIL  no banks: {ARCHIVE.relative_to(ROOT)} is absent and nothing is extracted")
        return 1
    names = hash_to_names()
    want = claims()
    stats = compare(paths, names, want)
    for bank in ("regular_vox", "robbers_mission_gen"):
        if bank in stats:
            confirmed, unconfirmed, absent = stats[bank]
            print(f"{bank:22} confirmed {confirmed:5}  unconfirmed {unconfirmed:5}  "
                  f"id not in the bank {absent:5}")
    unshipped = sum(1 for bank, _sid in want if bank not in paths)
    print(f"{'banks not shipped':22} {unshipped:5} claimed pairs live in a bank the archive "
          f"does not carry (char_rust, char_sydney) and cannot be traced here")
    if "--disagreements" in args:
        for line in disagreements(paths, names, want, limit=40):
            print(f"  {line}")
    if "--check" not in args:
        return 0
    bad = {bank: stats[bank] for bank in BASELINE if bank in stats and stats[bank] != BASELINE[bank]}
    if bad:
        for bank, got in bad.items():
            print(f"DRIFT {bank}: expected {BASELINE[bank]}, got {got}")
        return 1
    print("OK    the shipped banks confirm the pinned pairs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
