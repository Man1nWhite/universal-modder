"""D165: the line readings — what a take does when upstream hands us no category.

The table is `tools/vo/readings.py`. Its two commitments, both checked here:

* **a reading is a whole line**, matched on the normalized English text and nothing else. So every
  line in the table must be a line some ledger row actually carries, no normalized line may be read
  twice, and no reading may be a keyword rule;
* **a leftover has a reason**. The rows that stay `unclassified` are the ones whose line cannot be
  read (garbled, objectless), and each names why — in the table and in its own `notes` cell.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import readings  # noqa: E402
from vo.intents import INTENTS, all_tokens  # noqa: E402


def _rows() -> list[dict[str, str]]:
    with (VOX / "voices.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _candidates(row: dict[str, str]) -> tuple[str, ...]:
    return (row["line"], row["whisper_line"], row["cut_line"], row["community_line"])


def test_the_reading_tokens_are_in_the_vocabulary_and_found_item_is_retired():
    for token in ("taunt", "celebrate"):
        assert token in INTENTS, token
        assert all_tokens()[token].strip(), token   # a token without a gloss is a bare word
    assert "found_item" not in all_tokens()         # retired in D166
    assert "mission_question" not in all_tokens()   # retired in D167
    assert len(INTENTS) == 34   # 2026-12-18 added `blinded` for the flashbang reaction slot
    assert len(all_tokens()) == 88


def test_every_reading_is_a_whole_line_and_no_line_is_read_twice():
    keys = [readings.normalize(line) for _why, lines in readings.READINGS.values() for line in lines]
    assert len(keys) == len(set(keys))
    assert all(keys)
    # a reading is never a keyword rule: dropping the last word of a line must stop it matching
    # (an exact-line table cannot read `Shit's stuck.` because it read `Shit!`, or the reverse)
    for key in keys:
        words = key.split()
        if len(words) > 1:
            prefix = " ".join(words[:-1])
            if prefix not in readings.LINES:   # `Careful now!` shortens to the real line `Careful!`
                assert readings.token_for(prefix) == "", key
    assert len(readings.LINES) == sum(len(lines) for _why, lines in readings.READINGS.values())


def test_each_reading_line_is_a_line_the_table_actually_carries():
    texts = {readings.normalize(t) for r in _rows() for t in _candidates(r) if t}
    missing = sorted(set(readings.LINES) - texts)
    assert not missing, missing[:5]


def test_each_leftover_line_has_a_reason_and_is_a_real_line():
    texts = {readings.normalize(t) for r in _rows() for t in _candidates(r) if t}
    for line, why in readings.REASONS.items():
        assert len(why) > 20, line       # "cannot be read" is a claim, not an answer
        assert line in texts, line
        assert line not in readings.LINES


def test_the_readings_account_for_every_row_with_no_category():
    rows = [r for r in _rows() if not r["category"].strip()]
    read = [r for r in rows if r["intent"] != "unclassified"]
    left = [r for r in rows if r["intent"] == "unclassified"]
    assert len(rows) == 207
    assert len(read) == 195
    assert len(left) == 12
    # the row's token comes from its own line, never from a guess elsewhere on the row
    for r in rows:
        token = readings.token_for(*_candidates(r))
        assert r["intent"] == (token or "unclassified"), r["key"]
    # and no reading ever claims a slot
    assert not [r for r in read if r["category"].strip()]
    assert Counter(r["heister"] for r in left) == {"Clover": 6, "Sydney": 5, "Rust": 1}


def test_the_readings_cover_the_six_tokens_that_carry_most_of_the_gap():
    counts = Counter(r["intent"] for r in _rows()
                     if not r["category"].strip() and r["intent"] in readings.READINGS)
    assert counts["taunt"] == 62
    assert counts["curse"] == 31
    assert counts["celebrate"] == 23
    assert counts["squad_move"] == 12
    assert counts["inspire"] == 10
    assert counts["objective_tech"] == 9
    assert counts["mission_got_one"] == 6
    assert counts["mission_found_another"] == 3
    assert counts["mission_arrived"] == 1
    assert counts["mission_explosion"] == 1
    assert counts["caution"] == 5
    assert counts["found_item"] == 0


def test_a_reading_is_a_stated_claim_not_a_keyword_rule():
    """No reading may come from a substring: `Hurry up.` and `Can you bloody hurry up?` differ."""
    assert readings.token_for("Can you bloody hurry up?") == "inspire"
    assert readings.token_for("Hurry up") == "inspire"          # punctuation and case fold
    assert readings.token_for("HURRY UP!") == "inspire"
    assert readings.token_for("Hurry") == ""                    # the word alone is not the line
    assert readings.token_for("Ah, come on.") == "curse"        # the complaint, not the urging
    assert readings.token_for("Come on!") == "inspire"


def test_a_leftover_reason_is_printed_in_the_audit():
    md = (VOX / "intent_audit.md").read_text(encoding="utf-8")
    assert "Lines read off the text (D165)" in md
    assert "stay `unclassified`" in md
    flat = readings.normalize(md)   # the md quotes the lines as they are spoken
    for line, why in readings.REASONS.items():
        assert line in flat, line
        assert readings.normalize(why)[:20] in flat, line


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
