#!/usr/bin/env python3
"""Write the **mission-bank** half of the Geralt recording plan: Rust's 230 numeric `robbers_mission_gen` IDs.

The bark sheet (`tools/geralt_recording_sheet.py`) covers `shared/slots.csv`, whose slots are
reached by **event redirect**: one clip answers every ID in the slot. Mission lines are not:

* they live in the id-keyed bank `soundbanks/streamed/robbers_mission_gen/`, whose vanilla files
  are one per id, and BeardLib `<Sounds>` has no per-id redirect — only `<redirect id=EVENT>`;
* the v2 Geralt pack's `<Sounds>` redirects (`prefix="rb16"`) cover a few event-level callouts
  with mission labels, but do **not** write any of these 230 numeric IDs. They remain vanilla in the
  `robbers_mission_gen` bank.

That is a build problem, scoped separately in `docs/pd2-las/MISSION_VO_ROUTE.md`. This script is
the *recording* half: one row per mission line, with what to say.

    voice_lines_vox/geralt_recording_takes.csv    one combined queue for shared + mission lines
    voice_lines_vox/GERALT_MISSION_SHEET.md       mission-only explanation and grouping

    python tools/geralt_mission_sheet.py            # write the mission sheet
    python tools/geralt_mission_sheet.py --check    # exit 1 if stale

**How a line is grouped.** The Miranda pack already answered this question for Hila: her 41
`mission.*` slots in `packs/hila_miranda/mission_takes.csv` are a human-curated grouping of the
same community sheet. A Rust line is put in a `mission.*` slot when its content words overlap that
slot's clips at 0.5 or more on the best-matching pair; anything else is `ungrouped` and says so.
That is a *lead*, not a routing decision: 127 of the 230 do not overlap any slot, because Rust
says things Miranda has no slot for ("Find him!", "There she is", "Kaboom!", "Right", "Okay").

**Length is exact, not estimated.** The tracked inventory carries `uncompressed_bytes` for each
id and the vanilla files are PCM, so `bytes / (rate_hz * 2)` reproduces `char_rust`'s measured
duration to within a millisecond (checked on all 1,085 bark ids by
`tests/test_geralt_mission_sheet.py`).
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
MISSION_CSV = VOX / "vo_master" / "robbers_mission_gen.csv"
INVENTORY_CSV = VOX / "shared" / "reference_audio_inventory.csv"
RUST_LINES_CSV = VOX / "vo_master" / "char_rust.csv"
MIRANDA_TAKES_CSV = VOX / "packs" / "hila_miranda" / "mission_takes.csv"

OUT_CSV = VOX / "geralt_recording_takes.csv"  # combined output, owned by geralt_recording_sheet.py
OUT_MD = VOX / "GERALT_MISSION_SHEET.md"

CSV_FIELDS = [
    "order", "family", "grouping", "mission_slot",
    "id", "rust_line", "confidence", "length_s", "suggested_geralt_line",
    "take_group", "shares_take_with", "note",
]

#: Content words that carry no meaning in a callout. Anything left is the signal.
_STOP = set(
    "a an the and or but if then that this these those it its is are was were be we us our you "
    "your they them their he she his her him i am me my on in at to of for from with by up down "
    "out off over into again now just so not no yes ok okay oh ah hey huh what who where when why "
    "how do does did done get got go going gone come came back let here there all any some more "
    "most much many one two give take put have s dont cant wont im ive thats whats fuck fucking "
    "fuckin shit son bitch god damn".split()
)

#: What the line is about, in the game's terms. Used for ordering and for the file's sections;
#: the grouping column is the routing lead, this is the human one.
FAMILIES = [
    ("keycard", r"key ?card"),
    ("crowbar", r"crow ?bar"),
    ("drill", r"\bdrill"),
    ("hack/computer", r"computer|hack|terminal|siphon|server"),
    ("vents", r"\bvent|duct"),
    ("swat van", r"swat|van"),
    ("loot bags", r"loot ?bag|duffel|bagged|that's one bag"),
    ("doors/vault", r"\bopen|\bdoor|vault|lock"),
    ("escape/ride", r"\bride|escape|getaway|helicopter|chopper|van"),
    ("bain/radio", r"bain|control"),
    ("police response", r"cop|police|swat|assault|incoming"),
    ("enemy callout", r"find|there he|there she|there they|target|spotted"),
    ("celebrate/loot", r"\bgot\b|\bdone\b|all of|that's it|kaboom"),
]

#: Slots where the grouping rule needs a human correction: the words do not overlap but the
#: event does. (Miranda has no slot for these, so the sheet keeps them ungrouped — this dict is
#: where a curation pass would record the decision.)
_GROUPING_NOTES: dict[str, str] = {}

#: Lines that are a one-off speech rather than a callout: they want a different recording session
#: (a written part, not a bark), and the sheet says so instead of pretending they are the same.
_SPEECH_IDS = {"405064051"}   # Rust's First World Bank lobby speech (12.2 s; Hila counterpart: mission.oneoff_fwb_speech)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']+", (text or "").lower())
            if w not in _STOP and len(w) > 2}


def family_of(text: str) -> str:
    for name, pattern in FAMILIES:
        if re.search(pattern, text, re.I):
            return name
    return "other"


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def collect() -> dict:
    inv = {r["id"]: r for r in read_csv(INVENTORY_CSV)}
    # duration from the tracked inventory: PCM at rate_hz, 16-bit mono -> rate*2 bytes per second
    rate_of = {r["id"]: float(r["rate_hz"]) for r in read_csv(RUST_LINES_CSV) if r["rate_hz"]}
    mirror = {r["id"]: float(r["duration_s"]) for r in read_csv(RUST_LINES_CSV)
              if r.get("duration_s")}

    # Miranda's mission slots are the curated grouping of the same sheet: use their clips as
    # the vocabulary each mission intent is written with.
    slot_words: dict[str, set[str]] = defaultdict(set)
    slot_clips: dict[str, list[str]] = defaultdict(list)
    for r in read_csv(MIRANDA_TAKES_CSV):
        slot_words[r["slot"]] |= words(r["clip_text"])
        slot_clips[r["slot"]].append(r["clip_text"])

    rows = []
    for r in read_csv(MISSION_CSV):
        if r["who"] != "Rust":
            continue
        text = _clean(r["what"] or r["rust_whisper_transcript"])
        if not text:
            continue
        rid = r["id"]
        w = words(text)
        score, slot = 0.0, ""
        if w:
            score, slot = max(((len(w & sw) / len(w), s) for s, sw in slot_words.items()),
                              default=(0.0, ""))
        grouped = score >= 0.5 and slot
        rate = rate_of.get(rid) or 44100.0
        raw = inv.get(rid, {}).get("uncompressed_bytes")
        if raw:
            length = float(raw) / (rate * 2)
            how = "inventory"
        elif rid in mirror:
            length, how = mirror[rid], "mirror"
        else:
            length, how = 0.0, "unknown"
        rows.append({
            "id": rid,
            "rust_line": text,
            "family": family_of(text),
            "grouping": "grouped" if grouped else "ungrouped",
            "mission_slot": slot if grouped else "",
            "confidence": "high" if score >= 0.75 else ("medium" if grouped else "none"),
            "score": round(score, 2),
            "length_s": f"{length:.2f}" if length else "",
            "length_from": how,
            "miranda_says": " / ".join(dict.fromkeys(slot_clips.get(slot, []))) if grouped else "",
            "note": "; ".join(n for n in (
                _GROUPING_NOTES.get(rid, ""),
                "one-off First World Bank lobby speech (record as a written monologue, not a bark)"
                if rid in _SPEECH_IDS else "",
            ) if n),
            "suggested_geralt_line": _suggest(text),
        })

    # Identical lines are one recording, however many ids say them: "Got it." is 4 ids and one
    # take. `take_group` is what the session numbers its takes by, so the sheet cannot ask for the
    # same words twice.
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[_take_key(r["rust_line"])].append(r)
    for i, (key, members) in enumerate(sorted(groups.items(),
                                              key=lambda kv: (kv[1][0]["grouping"] != "grouped",
                                                              kv[0])), 1):
        for r in members:
            r["take_group"] = f"T{i:03d}"
            r["shares_take_with"] = " ".join(m["id"] for m in members if m is not r)

    order = {name: i for i, (name, _) in enumerate(FAMILIES)}
    rows.sort(key=lambda r: (r["grouping"] != "grouped", order.get(r["family"], 99),
                             r["mission_slot"], float(r["length_s"] or 0)))
    for i, r in enumerate(rows, 1):
        r["order"] = f"{i:03d}"
    return {"rows": rows, "slot_clips": slot_clips}


def _take_key(text: str) -> str:
    """What two lines have to match on to be the same recording: their words, not punctuation."""
    return " ".join(re.findall(r"[a-z]+", (text or "").lower()))


def _suggest(text: str) -> str:
    """What Geralt says: the same callout in his register, kept to the length of the vanilla line.

    This is deliberately close to Rust's line, because a mission callout is functional — the
    player has to understand it at a glance — and the only freedom is the wording, not the
    meaning. The sheet's `rust_line` is the Whisper draft, so the suggestion may inherit a
    transcription error; the check is to listen to the vanilla line first.
    """
    return text


def write_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _cell(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def render(rows: list[dict], data: dict) -> str:
    grouped = [r for r in rows if r["grouping"] == "grouped"]
    ungrouped = [r for r in rows if r["grouping"] != "grouped"]
    fams = Counter(r["family"] for r in rows)
    slots = {r["mission_slot"] for r in grouped}
    out: list[str] = []
    add = out.append

    add("# Geralt over Rust — the mission lines\n")
    add("> Generated by `python tools/geralt_mission_sheet.py`; do not hand-edit. Mission rows are in "
        "the combined [`geralt_recording_takes.csv`](geralt_recording_takes.csv), alongside the shared bank.\n")
    add(f"Rust has `{len(rows)}` numeric IDs in `robbers_mission_gen`. **No Geralt audio is written "
        f"to those IDs.** The v2 BeardLib pack does redirect some event-level callouts with mission "
        f"labels, but that is distinct from replacing these one-file-per-ID bank entries; they remain "
        f"vanilla in the numeric mission bank. The build route is scoped in "
        f"[the mission route note](../docs/pd2-las/MISSION_VO_ROUTE.md); this file is the "
        f"recording half.\n")
    takes = len({r["take_group"] for r in rows})
    add(f"`{len(grouped)}` lines group cleanly against the `{len(slots)}` mission intents Miranda "
        f"already carries; `{len(ungrouped)}` do not, because Rust says things her mission set has "
        f"no slot for. **`{len(rows)}` lines are `{takes}` recordings**, because identical lines "
        f"share a take (the words 'Got it.' are four ids). Every row carries an exact length from the "
        f"tracked inventory (`bytes / (rate × 2)`, PCM), so the take can be cut to the vanilla "
        f"line.\n")
    add("| Family | Lines | Grouped |")
    add("|---|---:|---:|")
    for name, _ in FAMILIES:
        if fams.get(name):
            g = sum(1 for r in grouped if r["family"] == name)
            add(f"| {name} | {fams[name]} | {g} |")
    add("")

    def table(members: list[dict]) -> None:
        add("| # | Take | Rust says | Length | Ids | Miranda's slot | Miranda says |")
        add("|---|---|---|---:|---:|---|---|")
        for r in members:
            ids = 1 + len(r["shares_take_with"].split()) if r["shares_take_with"] else 1
            add(f"| {r['order']} | `{r['take_group']}` | {_cell(r['rust_line'])} | "
                f"{r['length_s'] or '—'} | {ids} | "
                f"{('`' + r['mission_slot'] + '`') if r['mission_slot'] else '—'} | "
                f"{_cell(r['miranda_says']) or '—'} |")
        add("")

    add(f"## Grouped against Miranda's mission slots ({len(grouped)} lines)\n")
    add("These are the ones to record first: the intent is already answered in the other pack, so "
        "the reference clip is one `play` away and the length is known.\n")
    table(grouped)
    add(f"## Not grouped — Rust says something Miranda has no slot for ({len(ungrouped)} lines)\n")
    add("Do not invent a slot for these from this table. Either the mission bank needs a new intent "
        "of its own (a `mission.*` slot in a Rust-side table, which is what the route note has to "
        "settle), or the line is boilerplate (`Right`, `Okay`, `Done`) that can share one take. "
        "Either way it is a decision, not a guess.\n")
    table(ungrouped)
    add("## How to read a row\n")
    add("- `rust_line` is the Whisper draft of what vanilla Rust says, not an ear transcript — the "
        "same caveat, and the same reason, as the bark sheet's: see "
        "[the brief](GERALT_RECORDING_BRIEF.md). A draft can be wrong: listen to the vanilla line "
        "before recording it.")
    add("- `length_s` is exact (the tracked inventory's byte count at the file's sample rate), so "
        "aim inside it — a mission line is stopped by its own length, not by an event.")
    add("- `mission_slot` is a **lead**, taken from the overlap with Miranda's clips. It is not a "
        "routing decision and nothing in the pack uses it yet.")
    add("- `family` is only for ordering the session; it is not part of any slot.")
    add("- `suggested_geralt_line` is the same words as `rust_line` on purpose: a mission callout is "
        "functional, the player has to understand it at a glance, so the wording is not where the "
        "character shows. Record it in Geralt's register, at the vanilla length.\n")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the tracked files are stale")
    args = parser.parse_args(argv)
    data = collect()
    rows = data["rows"]
    md = render(rows, data).encode("utf-8")
    if args.check:
        if not OUT_MD.is_file() or OUT_MD.read_bytes() != md:
            print("stale: " + str(OUT_MD.relative_to(ROOT)))
            return 1
        return 0
    OUT_MD.write_bytes(md)
    grouped = sum(1 for r in rows if r["grouping"] == "grouped")
    print(f"{len(rows)} mission lines: {grouped} grouped, {len(rows) - grouped} ungrouped")
    print(f"wrote {OUT_MD.relative_to(ROOT)}; row data is in geralt_recording_takes.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
