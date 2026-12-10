#!/usr/bin/env python3
"""Write **what to record for Geralt**: one row per take a session can actually cut.

The recording brief (`tools/geralt_rust_record_brief.py`) answers *coverage* — which slot has a
take and which does not. This sheet answers the session's question instead: **pick up a mic, what
do I say, how long, and how many times.** They are different tables on purpose:

* one row per **take**, not per slot, so a 4-take pool is four rows and a two-take redo
  is two rows (the v2 restart shipped the generic "Hey, you." call, so the old 18-name
  batch is no longer in the session);
* `rust_line_examples` is what vanilla Rust actually says in that slot (Whisper drafts from
  `vo_master/char_rust.csv`) — the intent to beat, not the slot's label;
* `suggested_geralt_line` is written against those lines, not against the label, because the
  label is often wrong for Rust's register ("`There!`" for a slot where Rust snarks at the
  scene);
* `n_slot_ids` / `n_events` say how often the take will be heard — a `pager.clear` is 38 IDs,
  a `move.on_me` is one.

    voice_lines_vox/geralt_recording_takes.csv     one queue: shared takes + mission IDs
    voice_lines_vox/GERALT_RECORDING_SHEET.md      the shared-bank session plan: batches, order, notes

    python tools/geralt_recording_sheet.py            # write both files
    python tools/geralt_recording_sheet.py --check    # exit 1 if they are stale

Reads `geralt_recording_needs.csv` (the brief's table) and the Rust lines; the per-slot wording
lives in `SUGGESTED_TWEAKS` below and is the only hand-written part. Nothing is built into
`dist/` and no audio is touched.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
BRIEF_CSV = VOX / "geralt_recording_needs.csv"
RUST_LINES_CSV = VOX / "vo_master" / "char_rust.csv"
IDS_CSV = VOX / "packs" / "rust_geralt" / "char_rust_ids.csv"

OUT_CSV = VOX / "geralt_recording_takes.csv"
OUT_MD = VOX / "GERALT_RECORDING_SHEET.md"

# One line-level plan across both routes. Shared-bank rows are one per recording
# take/slot; mission-bank rows are one per numeric Rust ID and retain take groups.
CSV_FIELDS = [
    "bank", "order", "batch", "family", "grouping", "slot", "mission_slot", "id",
    "take", "take_group", "shares_take_with", "priority", "status", "n_slot_ids",
    "n_events", "event_meanings", "alternatives_needed", "rust_line",
    "rust_line_confidence", "length_s", "len_window_s", "rust_line_examples",
    "suggested_geralt_line", "delivery", "heard", "why",
]

#: The brief's 18 names, in the order the game lists them.
NAMES = ["Bodhi", "Bonnie", "Chains", "Clover", "Dallas", "Dragan", "Houston", "Jacket",
         "Jimmy", "Jiro", "Sokol", "Sydney", "Tony", "Wick", "Wolf", "Ethan", "Sangres", "Duke"]

#: Recording order: a set that is shot in one sitting keeps its energy consistent. The `move.*`
#: batch is one movement session, `inspire.*` is the only set shouted over gunfire, the calls
#: are a name-reading session.
BATCHES = [
    ("Calls", ["call_teammate.hey_you"]),
    ("Movement", ["move.follow", "move.go", "move.left", "move.right", "move.in", "move.up",
                  "move.this_way", "move.hold", "move.on_me", "move.coming", "move.over_there",
                  "move.down", "move.wrong_way"]),
    ("Inspire", ["inspire.get_up", "inspire.move", "inspire.run", "caution.wait", "caution.watch"]),
    ("Combat marks", ["mark.generic", "mark.camera", "mark.guard", "mark.turret", "mark.medic",
                      "mark.captain"]),
    ("Kills and grenades", ["kill.medic", "nade.generic"]),
    ("Civilians", ["civ.dontmove", "civ.down", "civ.talk", "civ.ties", "cop.cuffs", "cop.hands",
                   "cop.kneel", "cop.drop"]),
    ("Support", ["hurt.hit", "hurt.medic", "downed.need_help", "downed.want_fight",
                 "cuffed.pick", "drop.fak", "drop.medic", "drop.body", "loot.secured", "ack.copy"]),
    ("Tech and pager", ["tech.generic", "tech.comp", "tech.drill_jam", "tech.fix", "tech.drilling",
                        "pager.clear", "pager.cover", "assault.ready", "curse.shit", "curse.slow",
                        "spot.place", "spot.generic"]),
]

#: The sheet does not hold a second copy of the wording: `SUGGESTED` in
#: `tools/geralt_rust_record_brief.py` is the one source, and this sheet reads it through
#: `geralt_recording_needs.csv`. This dict only adds a session note where the brief has none.
RECORDING_NOTES: dict[str, str] = {
    "civ.down": "the four shipped takes run 1.9-3.6 s against a 0.57-1.82 s slot; two are re-dos",
    "civ.dontmove": "the shipped take is 6.26 s (a whole speech) against a 0.76-2.00 s slot",
}

#: Slots where the brief's suggested line already matches Rust's lines; used as the fallback.
DEFAULT_DELIVERY = "shouted, one breath"

#: Length the take is cut to: the slot's 90th-percentile vanilla line, floored at the time a
#: spoken word needs (~0.36 s) so a two-word line is never given an impossible target.
MIN_WORDS = {"move.on_me": 2, "loot.secured": 1, "ack.copy": 1, "inspire.run": 1}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def clean(text: str) -> str:
    """One line, no quotes/ellipses: the cells go into a spreadsheet a person reads at a mic."""
    text = (text or "").replace("“", "").replace("”", "").replace("…", "...")
    return re.sub(r"\s+", " ", text).strip()


def first_examples(lines: list[str], limit: int = 3) -> str:
    """Up to `limit` distinct Rust lines, shortest first so the sheet reads like barks."""
    seen = list(dict.fromkeys(clean(x) for x in lines if x and x.strip()))
    seen.sort(key=len)
    return " / ".join(seen[:limit])


def recording_why(row: dict, base: str) -> str:
    """The brief's `why` is written for a coverage ledger; this one is read at a mic."""
    status, n_ids, events = row["status"], int(row["rust_line_ids"] or 0), row["bark_events"]
    if row["slot"].startswith("call_teammate"):
        return "a name call, nothing else; the routing needs one slot per name"
    if status == "addition":
        return "Rust has no line here, but the event fires on him: nothing is being replaced"
    if not n_ids:
        return "no Rust line in char_rust behind this slot"
    return f"{n_ids} Rust IDs across {events} event(s) still play vanilla; this replaces them"


def _strip_quotes(text: str) -> str:
    return text.strip().strip("“”").strip()


def variant_lines(row: dict) -> list[str]:
    """Every line the slot should be recorded with, in recording order.

    The brief writes the first take in `suggested_geralt_line` (opinion first, reason after an
    em dash, alternates split by a quoted "/") and the rest in `alternate_lines`. The sheet
    needs them flat: one entry per take, never the same words twice.
    """
    note = RECORDING_NOTES.get(row["slot"])
    text = clean(row["suggested_geralt_line"])
    if not text:
        # a re-done slot has no suggestion: it re-says what vanilla says, shorter
        alts = [_strip_quotes(clean(a)) for a in (row.get("alternate_lines") or "").split(" | ")]
        alts = [a for a in alts if a]
        return alts or [f"{row['cut_line'].rstrip('.')} — shorter this time"]
    # the line itself may contain an em dash ("Cameras — stay off them"), so split on the last
    line, dash, reason = text.rpartition(" — ")
    if dash and RECORDING_NOTES.get(row["slot"]):
        line = text                     # a recording note replaces the brief's reason
    else:
        line = line if dash else text
    # A "/" in the brief is "either wording will do for take 1": a hint, not two recordings.
    # Take the first, so take 1 is one line and the added alternates are the later rows.
    line = line.split(" / ")[0]
    out = [_strip_quotes(line)] if _strip_quotes(line) else []
    for alt in (row.get("alternate_lines") or "").split(" | "):
        alt = _strip_quotes(clean(alt))
        # take 1 may already be this line (the brief's "A / B" and the alternates overlap)
        if alt and alt not in out:
            out.append(alt)
    # de-duplicate while keeping order: two takes of the same words are a wasted take
    return list(dict.fromkeys(out)) or ([note] if note else [])


def suggested(row: dict) -> tuple[list[str], str]:
    """The slot's lines (first = the brief's suggestion) and the reason to show."""
    text = clean(row["suggested_geralt_line"])
    _, dash, reason = text.rpartition(" — ")
    note = RECORDING_NOTES.get(row["slot"]) or (reason if dash else "") or clean(row.get("why", ""))
    return variant_lines(row), note


def collect() -> dict:
    brief = read_csv(BRIEF_CSV)
    rust: dict[str, list[str]] = defaultdict(list)
    for r in read_csv(RUST_LINES_CSV):
        if r["whisper_transcript"]:
            rust[r["slot"]].append(r["whisper_transcript"])
    ids = Counter(r["slot"] for r in read_csv(IDS_CSV))

    by_slot = {r["slot"]: r for r in brief}
    order_of = {slot: (batch, i) for batch, slots in BATCHES for i, slot in enumerate(slots)
                for slot in [slot]}
    batch_of = {slot: batch for batch, slots in BATCHES for slot in slots}

    rows: list[dict] = []
    for slot, row in by_slot.items():
        status = row["status"]
        if status == "done" or status == "skip":
            continue
        lines, _ = suggested(row)
        why = RECORDING_NOTES.get(slot) or recording_why(row, "")
        if not lines:
            lines = [f"{row['cut_line'].rstrip('.')} — shorter this time (redo)"]
        examples = first_examples(rust.get(slot, []))
        events = clean(row["event_means"]).replace("; ", " / ")
        if why and why[0].islower():
            why = why[0].upper() + why[1:]
        base = {
            "batch": batch_of.get(slot, "Other"),
            "slot": slot,
            "priority": row["priority"],
            "status": status,
            "n_slot_ids": str(ids.get(slot, 0)),
            "alternatives_needed": row.get("alternatives_wanted", ""),
            "n_events": row["bark_events"],
            "event_meanings": events,
            "heard": (f"{ids.get(slot, 0)} IDs" if ids.get(slot) else "no Rust ID"),
            "len_window_s": (f"{row['vanilla_len_lo_s']}-{row['vanilla_len_hi_s']}"
                             if row["vanilla_len_lo_s"] else ""),
            "rust_line_examples": examples,
            "suggested_geralt_line": lines[0],
            "delivery": DEFAULT_DELIVERY,
            "why": why,
        }
        if slot == "call_teammate.hey_you":
            for i, name in enumerate(NAMES, 1):
                rows.append({**base,
                             "rust_line_examples": name,   # the ID is the name alone
                             "take": f"{i}/18 {name}",
                             "suggested_geralt_line": f"{name}!",
                             "why": "the name alone, one take per name; a routing split per "
                                    "name, not an extra recording"})
        else:
            n = int(row["record_recommended"]) or 1
            # one row per take, each with its own line: a pool of the same words is a wasted take
            for i in range(n):
                if i >= len(lines):
                    raise SystemExit(
                        f"{slot} wants {n} takes but has {len(lines)} lines: add alternates "
                        f"to ALTERNATES in tools/geralt_rust_record_brief.py")
                said = lines[i]
                take = f"{i + 1}/{n}" + (" (redo)" if status == "overlong" else "")
                rows.append({**base, "take": take, "suggested_geralt_line": said})

    rows.sort(key=lambda r: (order_of.get(r["slot"], ("Other", 99))))
    for i, r in enumerate(rows, 1):
        r["order"] = f"{i:02d}"
    return {"rows": rows, "brief": by_slot, "batches": BATCHES}


def combined_rows(shared_rows: list[dict], mission_rows: list[dict]) -> list[dict]:
    """Normalize both bank routes into the one recording queue CSV."""
    out = []
    for row in shared_rows:
        out.append({
            "bank": "regular_vox", **row,
            "family": "", "grouping": "", "mission_slot": "", "id": "",
            "take_group": "", "shares_take_with": "", "rust_line": row.get("rust_line_examples", ""),
            "rust_line_confidence": "", "length_s": "",
        })
    for row in mission_rows:
        out.append({
            "bank": "robbers_mission_gen", "order": row["order"], "batch": "Mission",
            "family": row["family"], "grouping": row["grouping"], "slot": "",
            "mission_slot": row["mission_slot"], "id": row["id"], "take": "",
            "take_group": row["take_group"], "shares_take_with": row["shares_take_with"],
            "priority": "", "status": "required", "n_slot_ids": "1", "n_events": "",
            "event_meanings": "", "alternatives_needed": "", "rust_line": row["rust_line"],
            "rust_line_confidence": row["confidence"], "length_s": row["length_s"],
            "len_window_s": "", "rust_line_examples": row["rust_line"],
            "suggested_geralt_line": row["suggested_geralt_line"], "delivery": "",
            "heard": "1 ID", "why": row["note"],
        })
    return out


def write_csv(shared_rows: list[dict], mission_rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(combined_rows(shared_rows, mission_rows))
    return buf.getvalue().encode("utf-8")


def _cell(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def render(rows: list[dict]) -> str:
    lines: list[str] = []
    add = lines.append
    batches = Counter(r["batch"] for r in rows)
    add("# What to record for Geralt\n")
    add("> Generated by `python tools/geralt_recording_sheet.py`; do not hand-edit. "
        "The combined [`geralt_recording_takes.csv`](geralt_recording_takes.csv) has the shared-bank "
        "take plan and the mission-bank ID queue.\n")
    slots = len({r["slot"] for r in rows})
    add(f"`{len(rows)}` takes across `{slots}` slots and `{sum(1 for b in batches if b)}` batches — "
        f"`{len(rows) / slots:.2f}` per slot, above the Miranda pack's `156 / 85 = 1.84`, because the "
        f"variety is the point: one take per slot came to `75`, and it left Geralt repeating a single "
        f"clip for up to `73` vanilla lines (`assault.ready`). The companion "
        f"[recording brief](GERALT_RECORDING_BRIEF.md) answers *coverage*; this answers *the "
        f"session*: what to say, how long, how often the take will be heard.\n")
    add("`Alternatives wanted` is how many takes the slot asks for — the band rule that sets it "
        "lives in [the brief](GERALT_RECORDING_BRIEF.md) and is not repeated here, so the two cannot "
        "disagree. Each take is a *different line*: a pool of the same words recorded twice is one "
        "take and one wasted trip.\n")
    add("**Read `rust_line_examples` before `suggested_geralt_line`.** It is what vanilla Rust says "
        "in the slot (Whisper drafts), and on a handful of slots the label is a worse guide than the "
        "lines — `spot.generic` is a reaction (`What's that?`), not a spot call, and "
        "`mark.generic`'s lines are all about cameras. Where the two disagree the `why` column "
        "says so.\n")
    add("| Batch | Takes | Slots | Notes |")
    add("|---|---:|---:|---|")
    notes = {
        "Calls": "one name per take, one session, keep them short and flat",
        "Movement": "one session so the energy matches; the biggest set",
        "Inspire": "shouted over gunfire — most headroom, shortest words",
        "Combat marks": "the shout is the content; these are heard under fire",
        "Kills and grenades": "two takes, both combat peaks",
        "Civilians": "these are orders to hostages: cold, not frantic",
        "Support": "pained for `hurt.*`, calm for the drops",
        "Tech and pager": "the calm set (pager) next to the loudest (`assault.ready`)",
    }
    for batch, _ in BATCHES:
        if batch in batches:
            slots = len({r["slot"] for r in rows if r["batch"] == batch})
            add(f"| {batch} | {batches[batch]} | {slots} | {notes.get(batch, '')} |")
    add("")
    for batch, _ in BATCHES:
        members = [r for r in rows if r["batch"] == batch]
        if not members:
            continue
        add(f"## {batch} ({len(members)} takes)\n")
        add("| # | Slot | Take | Alt. wanted | Rust says | Say | Length | Heard | Why |")
        add("|---|---|---|---:|---|---|---|---:|---|")
        for r in members:
            heard = f"{r['n_slot_ids']} IDs" if r["n_slot_ids"] != "0" else "no Rust ID"
            add(f"| {r['order']} | `{r['slot']}` | {_cell(r['take'])} | "
                f"{r['alternatives_needed']} | "
                f"{_cell(r['rust_line_examples']) or '—'} | {_cell(r['suggested_geralt_line'])} | "
                f"{r['len_window_s'] or '—'} | {heard} | {_cell(r['why'])} |")
        add("")
    add("## How this sheet relates to the brief\n")
    add("- The **brief** is one row per slot and is the coverage ledger; `--check` guards it. "
        "The **sheet** is one row per take and is the session plan. They share the brief's status "
        "and lengths; the sheet adds the take split, the Rust examples and the wording.")
    add("- `n_slot_ids` is how many `char_rust` line IDs the slot answers — a take for a 38-ID slot "
        "(`pager.clear`) is heard 38 times more often than a take for a one-ID slot (`move.on_me`). "
        "`0` means the slot ships or needs a take with no `char_rust` line behind it (an addition).")
    add("- Lengths are the slot's 10th–90th percentile vanilla line: aim inside that window, and "
        "let the engineer trim to it. PAYDAY 2 stops a bark when the event ends.")
    add("- Rust's examples are Whisper drafts, not an ear transcript; the wording in this sheet is "
        "written against them, so a bad draft can make a good suggestion look off. Listen to one "
        "Rust line per slot before recording a batch.\n")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the tracked files are stale")
    args = parser.parse_args(argv)
    data = collect()
    rows = data["rows"]
    if str(ROOT / "tools") not in sys.path:
        sys.path.insert(0, str(ROOT / "tools"))
    import geralt_mission_sheet as mission
    mission_rows = mission.collect()["rows"]
    md = render(rows).encode("utf-8")
    table = write_csv(rows, mission_rows)
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, want in ((OUT_MD, md), (OUT_CSV, table))
                 if not p.is_file() or p.read_bytes() != want]
        if stale:
            print("stale: " + ", ".join(stale))
            return 1
        return 0
    OUT_MD.write_bytes(md)
    OUT_CSV.write_bytes(table)
    print(f"{len(rows)} takes over {len({r['slot'] for r in rows})} slots / "
          f"{len({r['batch'] for r in rows})} batches")
    print(f"wrote {OUT_CSV.relative_to(ROOT)} and {OUT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
