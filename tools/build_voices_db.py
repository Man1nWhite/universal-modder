#!/usr/bin/env python3
"""Keep the derived cells of `voice_lines_vox/voices.csv` honest (D164).

`voices.csv` is the one voice table: `tools/vo/ledger.py` owns the schema and the builders read
it directly. Five of its columns are *derived* — nobody types them, this tool recomputes them
from the row itself:

* **`key`** — the numeric stream id on an `id` row, `heister:bank:kind:category:take_index` on a
  take row, so a row can be named, cited and joined without reading the whole width;
* **`line`** — the words that play: the pack's line when the row ships, else the English reading;
* **`en`** — the English reading of the row's own audio (the Whisper draft, else the cut line);
* **`status`** — the row's `state` normalized to nine values, because four states say the same
  thing two ways (`recorded (stream take pool)` and `recorded (id-keyed bank; the ids carry it)`
  are both `recorded`; the two `.stream` states are both `shipped_stream` — the `bank` column
  already tells a mission bank from a regular one);
* **`source`** — the one file the row's audio comes from;
* **`review`** — the provenance and QA flags the row states in prose, as space-free tags sorted
  and `,`-joined. `TAGS` below is the closed set and each tag names the exact phrase or state it
  reads, so the summary cannot drift into opinion.

Everything else in the file is typed by hand or by the tool that filled it; this tool never
touches those cells, never reorders rows and never drops one.

    python3 tools/build_voices_db.py            # rewrite the derived cells in place
    python3 tools/build_voices_db.py --check     # exit 1 if a derived cell is stale (CI, `green`)

`tools/check_voice_lines.py` runs `--check`; `tests/test_voices_db.py` pins the shape, the closed
vocabularies and the derived spot checks.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"

sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import ALL_HEISTERS, DERIVED, FIELDS, read_ledger, voices_path, write_ledger  # noqa: E402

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
    "not_read": "notes: `line not read:` (the leftover reason, D165)",
    "owner_mapping": "notes: `owner mapping`",
    "read_from_line": "notes: `line read as` (a line reading, D165)",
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
    if "line not read:" in notes:
        tags.append("not_read")
    if "owner mapping" in notes:
        tags.append("owner_mapping")
    if "line read as" in notes:
        tags.append("read_from_line")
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


def refresh(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """The same rows with the derived cells recomputed — order kept, every other cell untouched."""
    # the take archive each heister's clips cite (`references/voice/<Char>`): data, not a table
    voice_dir: dict[str, str] = {}
    for row in rows:
        if row["source_file"] and row["ref"].startswith("references/voice/"):
            voice_dir.setdefault(row["heister"], row["ref"])

    out: list[dict[str, str]] = []
    for row in rows:
        status = STATUS[row["state"]]
        english = _english(row)
        take_line = _take_line(row)
        fresh = dict(row)
        fresh.update({
            "key": _key(row),
            "line": take_line if status in PLAYS and take_line else english,
            "en": english,
            "status": status,
            "source": _source(row, voice_dir.get(row["heister"], "")),
            "review": _review(row),
        })
        out.append(fresh)
    return out


def write(rows: list[dict[str, str]], path: Path | None = None) -> None:
    """Write through the schema owner, so the header order can never drift."""
    write_ledger(path or voices_path(VOX), rows)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    out = voices_path(VOX)
    rows = read_ledger(out)
    fresh = refresh(rows)
    if "--check" in args:
        stale = [i for i, (a, b) in enumerate(zip(rows, fresh, strict=True))
                 if any(a[k] != b[k] for k in DERIVED)]
        if stale:
            print(f"{out.name}: {len(stale)} row(s) have a stale derived cell: "
                  f"run `python3 tools/build_voices_db.py`", file=sys.stderr)
            for i in stale[:10]:
                print(f"  row {i + 2} ({rows[i]['key']})", file=sys.stderr)
            return 1
        print(f"voices: {len(rows)} rows, derived cells up to date")
        return 0
    write(fresh, out)
    print(f"wrote {out.relative_to(ROOT)} ({len(fresh)} rows, {len(FIELDS)} columns)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
