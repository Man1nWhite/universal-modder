"""Every ledger row carries an intent: a row with no upstream category says `unclassified` (D161).

`intent` is a closed vocabulary and a total column — `tools/vo/intents.py` gives it a token for
"upstream gives no category at all (not *we have not decided*)", and Sydney's ledger has always used
it that way (100 rows: the `.docx` labels with no slot and the mission-bank ids). The other four
banks left the same situation empty instead, so `voice_lines_vox/voices.csv` showed 663 blank cells —
all of them mission-bank ids or ambiguous lines of Clover, Arivus and Geralt, and 44 of them the very
SWAT-van and keycard lines the owner keeps pointing at.

This tool writes that token where it belongs and is the only thing that ever should:

* a row with **no** `category` and no `intent` gets `intent = "unclassified"`;
* nothing else is touched — a row with a category keeps the token its slot resolves to, and a token
  is never replaced or guessed.

`--check` reports what would change and exits non-zero, so `tools/check_voice_lines.py` catches a
ledger that has drifted back to empty cells (the ledger validator enforces the same rule).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import ALL_HEISTERS, ledger_path_for, read_ledger, write_ledger  # noqa: E402

TOKEN = "unclassified"


def plan(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """The rows that need the token, so the caller can count before writing."""
    return [r for r in rows if not (r["category"] or "").strip() and not (r["intent"] or "").strip()]


def fill(heisters: tuple[str, ...] = ALL_HEISTERS, *, write: bool) -> dict[str, int]:
    """Fill every category-less row's `intent`; returns {heister: rows changed}."""
    changed: dict[str, int] = {}
    for h in heisters:
        path = ledger_path_for(h, VOX)
        rows = read_ledger(path)
        todo = plan(rows)
        changed[h] = len(todo)
        if todo and write:
            for r in todo:
                r["intent"] = TOKEN
            write_ledger(path, rows)
    return changed


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    check = "--check" in args
    changed = fill(write=not check)
    total = sum(changed.values())
    detail = ", ".join(f"{h} {n}" for h, n in changed.items() if n) or "none"
    if check:
        if total:
            print(f"{total} ledger rows still carry no intent ({detail}): run "
                  "`python3 tools/fill_unclassified.py`", file=sys.stderr)
            return 1
        print("intent: every ledger row carries a token")
        return 0
    print(f"wrote `{TOKEN}` on {total} rows ({detail})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
