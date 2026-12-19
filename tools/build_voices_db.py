#!/usr/bin/env python3
"""Keep the derived cells of `voice_lines_vox/voices.csv` honest (D164).

`voices.csv` is the one voice table: `tools/vo/ledger.py` owns the schema and the builders read
it directly. One column is *derived* — nobody types it, this tool recomputes it from the row
itself:

* **`intent_gloss`** — reference-sheet glosses for each event named in `event_ids`.

Everything else in the file is typed by hand or by the tool that filled it; this tool never
touches those cells, never reorders rows and never drops one. What the schema no longer stores
is a pure function of these columns: `vo.ledger.line_of` / `is_vorbis` / `duration_of` /
`sound_id_of` / `ogg_name_of` / `beardlib_names` / `source_of` derive the words that play, the
Vorbis flag, the trim length, the BeardLib names, and the source locator at read time.

    python3 tools/build_voices_db.py            # rewrite the derived cells in place
    python3 tools/build_voices_db.py --check     # exit 1 if a derived cell is stale (CI, `green`)

`tools/check_voice_lines.py` runs `--check`; `tests/test_voices_db.py` pins the shape and derived
spot checks.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"

sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import (  # noqa: E402
    DERIVED,
    FIELDS,
    read_ledger,
    row_label,
    sheet_events,
    voices_path,
    write_ledger,
)


def _intent_gloss(events: str, sheet: dict[str, str]) -> str:
    """Keep every event named, including those absent from the sheet, in source order."""
    names = list(dict.fromkeys(e.strip() for e in events.split("|") if e.strip()))
    return " | ".join(f"{event}: {sheet.get(event, '[not in reference sheet]')}" for event in names)


def refresh(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """The same rows with the derived cells recomputed — order kept, every other cell untouched."""
    sheet = sheet_events()
    out: list[dict[str, str]] = []
    for row in rows:
        fresh = dict(row)
        fresh.update({"intent_gloss": _intent_gloss(row["event_ids"], sheet)})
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
                print(f"  row {i + 2} ({row_label(rows[i])})", file=sys.stderr)
            return 1
        print(f"voices: {len(rows)} rows, derived cells up to date")
        return 0
    write(fresh, out)
    print(f"wrote {out.relative_to(ROOT)} ({len(fresh)} rows, {len(FIELDS)} columns)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
