#!/usr/bin/env python3
"""Write `voice_lines_vox/voices.csv`: one readable row per ledger row, all five heisters in one file.

The five per-heister ledgers (`voice_lines_vox/big_table_<heister>.csv`) are the build input and
stay authoritative (D151/D152/D157): 49 columns, one row per (bank, id), every take, trim, route
and note. That is what the pack builders read and what the schema tests pin — and it is not a
database a person can browse: fifteen columns are blank on any given row, the same fact appears in
`state`, `route` and three note columns, and the interesting wording sits at the far right.

This tool compacts the five ledgers into one tracked table a person can read and grep:

* **one file, all rows** — 6,042 `id` rows and 452 `slot`/`callout` take rows, Clover and Sydney
  included and marked `reference` (they have no pack);
* **a `key` column** — the numeric stream id on an `id` row, `heister:bank:kind:category:take_index`
  on a take row, so a row can be named, cited and joined without reading the whole width;
* **short readable columns** — the words that play, the English reading, the normalized status, the
  route, the events, the Whisper verdict, the QA flags and the one file the audio comes from;
* **normalized `status`** — the ledger's thirteen `state` values collapse to nine, because four of
  them say the same thing two ways (`recorded (stream take pool)` and `recorded (id-keyed bank; the
  ids carry it)` are both `recorded`; the two `.stream` states are both `shipped_stream` — the `bank`
  column already tells a mission bank from a regular one);
* **a terse `review` column** — the provenance and QA flags the ledgers state in prose, as
  space-free tags, sorted, `,`-joined. `TAGS` below is the closed set and each tag names the exact
  phrase or state it reads, so the summary cannot drift into opinion.

Nothing is computed that a ledger row does not say: `line` picks the pack's words when the row
ships and the English reading when it does not, `en` is the English reading either way, `events`
is `event_ids` (the events this id reaches) else `slot_event_ids` (the slot's canonical events).

    python3 tools/build_voices_db.py            # rewrite voice_lines_vox/voices.csv
    python3 tools/build_voices_db.py --check    # exit 1 if the tracked file is stale (CI, `green`)

`tools/check_voice_lines.py` runs `--check`; `tests/test_voices_db.py` pins the shape, the closed
vocabularies and the ledger-derived spot checks. The ledgers remain the only build input: no builder,
test or tool reads this file to decide what a pack contains.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
OUT = VOX / "voices.csv"

sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import ALL_HEISTERS, read_all_ledgers, route_of  # noqa: E402

#: the compact table's columns, in order. `key` first so `heister` is not the only identity.
FIELDS = (
    "key",       # <numeric id> | <heister>:<bank>:<kind>:<category>:<take_index>
    "heister",   # Clover, Hila, Hoxton, Rust, Sydney
    "bank",      # soundbanks/streamed/<bank>/
    "kind",      # id | slot | callout
    "category",  # the slot the row answers; blank where nothing upstream names one
    "intent",    # what the line is for (one closed vocabulary, D146/D147)
    "line",      # the words that play: the pack's line when the row ships, else the English reading
    "en",        # the English reading of the row's own audio
    "status",    # normalized `state`: one of STATUS below
    "route",     # stream | beardlib | hybrid | blank
    "events",    # event_ids, else the slot's slot_event_ids
    "verdict",   # the Whisper verdict on the row's take (blank when the row has no take)
    "review",    # sorted, `,`-joined QA/provenance tags from TAGS
    "source",    # the file the row's audio comes from, one path
)

#: `state` -> normalized `status`. Every ledger state maps; a new one must be added here.
STATUS = {
    "shipped (.stream)": "shipped_stream",
    "shipped (.stream, mission bank)": "shipped_stream",
    "shipped (BeardLib)": "shipped_beardlib",
    "fallback (Vorbis hybrid; no ADPCM .stream)": "shipped_hybrid",
    "reference bank (no pack)": "reference",
    "left vanilla (unwritten)": "vanilla",
    "mapped, no take (vanilla audio)": "mapped_no_take",
    "recorded (stream take pool)": "recorded",
    "recorded (id-keyed bank; the ids carry it)": "recorded",
    "event-less (unshipped)": "event_less",
    "recorded (no event, unshipped)": "recorded_unshipped",
}

#: the statuses in which the row's own words are what plays (so `line` is the pack's line)
PLAYS = {"shipped_stream", "shipped_beardlib", "shipped_hybrid", "recorded"}

#: the closed review-tag set: tag -> the ledger phrase or state it reads. Sorted on output.
#: A tag is a *summary of a stated reason*, never a judgement this tool invents.
TAGS = {
    "ambiguous": "notes: `ambiguous`",
    "bonnie_bodhi": "notes name both readings of a called teammate (Bonnie/Bodhi)",
    "classified_by_vanilla_line": "notes: `classified by vanilla line`",
    "docx_mislabeled": "notes: `docx mislabeled`",
    "ear_check": "whisper_note `review by ear`, or notes `check by ear` / `needs ear review`",
    "ear_verified": "notes `ear-verified`, or whisper_note `ear-confirmed`",
    "events_never_fire": "notes: `never fire`",
    "heard_in_game": "notes: `line heard` (the owner heard the id in game)",
    "id_absent": "notes: `id absent` (the id is in no extracted bank)",
    "left_vanilla_intentional": "notes: `intentionally left vanilla`",
    "mission_not_built": "state `left vanilla (unwritten)` on a `robbers_mission_gen` row",
    "no_event": "notes `no drop-weapon event`, or notes `no sheet event maps`",
    "no_numeric_id": "notes: `no numeric id` (a take no id reaches)",
    "no_take": "notes `no Arivus take`, or notes `no recorded take`",
    "not_in_docx": "notes: `not in the .docx`",
    "owner_mapping": "notes: `owner mapping`",
    "sheet_id_fix": "a non-blank `sheet_id` (the sheet's id was mistyped and corrected)",
    "sheet_needs_review": "notes: `sheet_needs_review:`",
    "sheet_summary_only": "notes: `sheet is only a`",
    "short_clip_asr": "whisper_note: `sub-second` (a machine transcript of a very short clip)",
    "slot_redirect": "notes: `BeardLib slot redirect`",
    "source_conflict": "notes cite a take archive (`references/voice/<Char>`) the row's `takes_note` does not",
    "take_reused": "takes_note: `reused` (the take is another slot's take)",
}


#: a take archive named in a note (`references/voice/Miranda`), the ledger's own provenance prose
_CITED = re.compile(r"references/voice/(\w+)")


def _english(row: dict[str, str]) -> str:
    """The English reading of the row's own audio: the Whisper draft, else the curated line."""
    return row["whisper_line"] or row["cut_line"]


def _take_line(row: dict[str, str]) -> str:
    """The pack's words for the row: its pack line, else the take's own text."""
    return row["pack_line"] or row["clip_text"]


def _review(row: dict[str, str]) -> str:
    """The row's QA/provenance flags, sorted and `,`-joined (empty when the ledgers state none)."""
    notes, takes, whisper = row["notes"], row["takes_note"], row["whisper_note"]
    tags: list[str] = []
    if "ambiguous" in notes:
        tags.append("ambiguous")
    if "Bonnie" in notes and "Bodhi" in notes:
        tags.append("bonnie_bodhi")
    if "classified by vanilla line" in notes:
        tags.append("classified_by_vanilla_line")
    if "docx mislabeled" in notes:
        tags.append("docx_mislabeled")
    if "review by ear" in whisper or "check by ear" in notes or "needs ear review" in notes:
        tags.append("ear_check")
    if "ear-verified" in notes or "ear-confirmed" in whisper:
        tags.append("ear_verified")
    if "never fire" in notes:
        tags.append("events_never_fire")
    if "line heard" in notes:
        tags.append("heard_in_game")
    if "id absent" in notes:
        tags.append("id_absent")
    if "intentionally left vanilla" in notes:
        tags.append("left_vanilla_intentional")
    if row["state"] == "left vanilla (unwritten)" and row["bank"] == "robbers_mission_gen":
        tags.append("mission_not_built")
    if "no drop-weapon event" in notes or "no sheet event maps" in notes:
        tags.append("no_event")
    if "no numeric id" in notes:
        tags.append("no_numeric_id")
    if "no Arivus take" in notes or "no recorded take" in notes:
        tags.append("no_take")
    if "not in the .docx" in notes:
        tags.append("not_in_docx")
    if "owner mapping" in notes:
        tags.append("owner_mapping")
    if row["sheet_id"]:
        tags.append("sheet_id_fix")
    if "sheet_needs_review:" in notes:
        tags.append("sheet_needs_review")
    if "sheet is only a" in notes:
        tags.append("sheet_summary_only")
    if "sub-second" in whisper:
        tags.append("short_clip_asr")
    if "BeardLib slot redirect" in notes:
        tags.append("slot_redirect")
    cited, dealt = set(_CITED.findall(notes)), set(_CITED.findall(takes))
    if dealt and cited - dealt:
        tags.append("source_conflict")
    if "reused" in takes:
        tags.append("take_reused")
    return ",".join(sorted(tags))


def _source(row: dict[str, str], voice_dir: str) -> str:
    """The one file the row's audio comes from: its take, else its extracted archive member.

    An `id` row's take is what a `.stream` build cuts, so it wins when the row has one; a row
    with no take (vanilla, reference bank, a BeardLib id that borrows its clip row's take) names
    the reference audio instead: `<archive>:<member basename>`. A vanilla Hoxton id with neither
    says nothing rather than naming a file it does not have.
    """
    if row["source_file"]:
        return f"{voice_dir}/{row['source_file']}" if voice_dir else row["source_file"]
    if row["ref"] and row["member_path"]:
        return f"{row['ref']}:{Path(row['member_path']).name}"
    return ""


def _key(row: dict[str, str]) -> str:
    if row["kind"] == "id":
        return row["stream_id"]
    return ":".join((row["heister"], row["bank"], row["kind"], row["category"], row["take_index"]))


def _sort_key(row: dict[str, str]) -> tuple:
    """Heister, then bank, then kind, then the numeric id (ids) or the slot + take (clips)."""
    kind_rank = {"id": 0, "slot": 1, "callout": 2}[row["kind"]]
    if row["kind"] == "id":
        return (ALL_HEISTERS.index(row["heister"]), row["bank"], kind_rank, int(row["stream_id"]), "")
    return (ALL_HEISTERS.index(row["heister"]), row["bank"], kind_rank,
            -1, f"{row['category']}:{int(row['take_index']):03d}")


def build(ledger_dir: Path = VOX) -> list[dict[str, str]]:
    """Every ledger row as one compact row, in a stable order."""
    ledgers = read_all_ledgers(ledger_dir)
    # the take archive each heister's clips cite (`references/voice/<Char>`): data, not a table
    voice_dir: dict[str, str] = {}
    for heister, rows in ledgers.items():
        for row in rows:
            if row["source_file"] and row["ref"].startswith("references/voice/"):
                voice_dir.setdefault(heister, row["ref"])

    out: list[dict[str, str]] = []
    for heister in ALL_HEISTERS:
        for row in sorted(ledgers[heister], key=_sort_key):
            status = STATUS[row["state"]]
            english = _english(row)
            take_line = _take_line(row)
            out.append({
                "key": _key(row),
                "heister": heister,
                "bank": row["bank"],
                "kind": row["kind"],
                "category": row["category"],
                "intent": row["intent"],
                "line": take_line if status in PLAYS and take_line else english,
                "en": english,
                "status": status,
                "route": route_of(row),
                "events": row["event_ids"] or row["slot_event_ids"],
                "verdict": row["verdict"],
                "review": _review(row),
                "source": _source(row, voice_dir.get(heister, "")),
            })
    return out


def write(rows: list[dict[str, str]], path: Path = OUT) -> None:
    """Emit the table: LF, no BOM, `FIELDS` order — the one writer, so the header cannot drift."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    rows = build()
    if "--check" in args:
        if not OUT.is_file():
            print(f"{OUT.name} is missing: run `python3 tools/build_voices_db.py`", file=sys.stderr)
            return 1
        with OUT.open(newline="", encoding="utf-8") as f:
            have = list(csv.DictReader(f))
        if have != rows:
            print(f"{OUT.name} is stale: run `python3 tools/build_voices_db.py`", file=sys.stderr)
            return 1
        print(f"voices: up to date ({len(rows)} rows)")
        return 0
    write(rows)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(rows)} rows, {len(FIELDS)} columns)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
