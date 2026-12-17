"""Every ledger row carries an intent: a slot's token, a line reading, or `unclassified` (D161, D165).

`intent` is a closed vocabulary and a total column. Two things can fill it for a row that has **no**
`category` from upstream:

* a **line reading** (`tools/vo/readings.py`): the English line says what the take does —
  `Here's one!` is an item find, `Shit's stuck.` is jammed hardware, `Get stuffed, you arseholes!` is
  a taunt. The reading writes the token only; `category` stays blank, because a line says nothing
  about which slot a take sits in (D165);
* `unclassified`, the vocabulary's own token for "upstream gives no category and the line itself is
  not readable" — a garbled line, a one-word question with no object. Every leftover carries the
  **reason** in its own `notes` cell, from `readings.LEFTOVER`.

The `notes` cell keeps its structure (`<why> | stream route: <route>`): the blank-why part is
replaced by `line read as \`taunt\` (D165)` or `line not read: <reason> (D165)`, and every other
part — bank checks, ear verifications, route notes — is left exactly as it was.

`--check` reports what would change and exits non-zero, so `tools/check_voice_lines.py` catches a
ledger that drifted back to a stale cell (the ledger validator enforces the same rules).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import readings  # noqa: E402
from vo.ledger import ALL_HEISTERS, read_heister, write_heister  # noqa: E402

TOKEN = "unclassified"

#: the note fragments that only ever said "upstream is silent". They are replaced by the reading or
#: the leftover reason; every other fragment of the cell is kept.
BLANK_WHY = (
    "category empty in the .docx and in the community CSV (unclassified upstream)",
    "category empty in the .docx's second table and in the community CSV (unclassified upstream)",
    "ambiguous vanilla line (not classifiable by text)",
    "ambiguous vanilla line (taunt/win ambiguous)",
    "ambiguous vanilla line",
    "ambiguous/garbled vanilla line",
)


def token_of(row: dict[str, str]) -> str:
    """The reading for the row's line, or `unclassified` when the line has no reading."""
    return readings.token_for(row.get("line", ""), row.get("whisper_line", ""),
                              row.get("cut_line", ""), row.get("community_line", "")) or TOKEN


def why_of(row: dict[str, str]) -> str:
    return readings.reason_for(row.get("line", ""), row.get("whisper_line", ""),
                               row.get("cut_line", ""), row.get("community_line", ""))


def remark(row: dict[str, str]) -> str:
    """The `<why>` fragment this row's notes should start with."""
    token = token_of(row)
    if token != TOKEN:
        return f"line read as `{token}` (D165)"
    return f"line not read: {why_of(row) or 'no reading applies (D165)'} (D165)"


def notes_of(row: dict[str, str]) -> str:
    """The row's notes, with the blank-why fragments replaced (idempotent)."""
    kept = []
    for part in (row.get("notes") or "").split(" | "):
        for phrase in BLANK_WHY:
            part = part.replace(phrase, "")
        part = part.strip().strip(";").strip()
        if not part or part == remark(row) or part.startswith("line not read: (D165)"):
            continue
        if part.startswith("line read as `") or part.startswith("line not read:"):
            continue  # a previous run's remark, rebuilt below
        kept.append(part)
    return " | ".join([remark(row)] + kept)


def plan(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """The rows whose intent or notes are not what the readings say they should be."""
    out = []
    for r in rows:
        if (r.get("category") or "").strip():
            continue
        want = token_of(r)
        if (r.get("intent") or "") != want or (r.get("notes") or "") != notes_of(r):
            out.append(r)
    return out


def fill(heisters: tuple[str, ...] = ALL_HEISTERS, *, write: bool) -> dict[str, int]:
    """Write the reading on every category-less row; returns {heister: rows changed}."""
    changed: dict[str, int] = {}
    for h in heisters:
        rows = read_heister(h, VOX)
        todo = plan(rows)
        changed[h] = len(todo)
        if todo and write:
            for r in todo:
                r["intent"] = token_of(r)
                r["notes"] = notes_of(r)
            write_heister(h, rows, VOX)
    return changed


def counts() -> dict[str, int]:
    """Rows per outcome: each reading token, plus `unclassified` for the leftovers."""
    out: dict[str, int] = {}
    for h in ALL_HEISTERS:
        for r in read_heister(h, VOX):
            if (r.get("category") or "").strip():
                continue
            token = token_of(r)
            out[token] = out.get(token, 0) + 1
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    check = "--check" in args
    changed = fill(write=not check)
    total = sum(changed.values())
    detail = ", ".join(f"{h} {n}" for h, n in changed.items() if n) or "none"
    if check:
        if total:
            print(f"{total} ledger rows do not match their line reading ({detail}): run "
                  "`python3 tools/fill_unclassified.py`", file=sys.stderr)
            return 1
        print("intent: every category-less row carries its reading or a stated reason")
        return 0
    print(f"wrote the reading on {total} rows ({detail})")
    for token, n in sorted(counts().items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {token:22s} {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
