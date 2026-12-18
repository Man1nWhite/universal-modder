#!/usr/bin/env python3
"""Keep the derived cells of `voice_lines_vox/voices.csv` honest (D164).

`voices.csv` is the one voice table: `tools/vo/ledger.py` owns the schema and the builders read
it directly. Four of its columns are *derived* — nobody types them, this tool recomputes them
from the row itself:

* **`key`** — the numeric stream id on an `id` row, `heister:bank:kind:category:take_index` on a
  take row, so a row can be named, cited and joined without reading the whole width;
* **`line`** — the words that play: the pack's line when the row ships, else the English reading;
* **`en`** — the English reading of the row's own audio (the Whisper draft, else the cut line);
* **`status`** — the row's `state` normalized to nine values, because four states say the same
  thing two ways (`recorded (stream take pool)` and `recorded (id-keyed bank; the ids carry it)`
  are both `recorded`; the two `.stream` states are both `shipped_stream` — the `bank` column
  already tells a mission bank from a regular one);
* **`source`** — the one file the row's audio comes from.

The `review` column and the prose columns it summarised (`notes`, `takes_note`, `whisper_note`,
`whisper_draft_note`) are gone (D176): a tag list built by matching phrases in a note is our own
reading, not something the table can be checked against.

Everything else in the file is typed by hand or by the tool that filled it; this tool never
touches those cells, never reorders rows and never drops one.

    python3 tools/build_voices_db.py            # rewrite the derived cells in place
    python3 tools/build_voices_db.py --check     # exit 1 if a derived cell is stale (CI, `green`)

`tools/check_voice_lines.py` runs `--check`; `tests/test_voices_db.py` pins the shape, the closed
vocabularies and the derived spot checks.
"""
from __future__ import annotations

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

def _english(row: dict[str, str]) -> str:
    """The English reading of the row's own audio: the Whisper draft, else the curated line."""
    return row["whisper_line"] or row["cut_line"]


def _take_line(row: dict[str, str]) -> str:
    """The pack's words for the row: its pack line, else the take's own text."""
    return row["pack_line"] or row["clip_text"]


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
