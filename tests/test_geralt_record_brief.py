"""The Geralt-over-Rust recording brief: the table of what is still vanilla.

`voice_lines_vox/GERALT_RECORDING_BRIEF.md` and `voice_lines_vox/geralt_recording_needs.csv`
answer one question — "what do I still have to record to replace Rust?" — by joining the
tracked tables (`shared/slots.csv`, `vo_master/char_rust.csv`,
`packs/rust_geralt/{char_rust_ids,takes}.csv`) in `tools/geralt_rust_record_brief.py`.

Each test here fails when the brief drifts from the tables it is generated from, or when
the hand-written half (`SUGGESTED`, the tiers) loses a slot.
"""
from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "geralt_rust_record_brief", ROOT / "tools" / "geralt_rust_record_brief.py")
brief = importlib.util.module_from_spec(_spec)
sys.modules["geralt_rust_record_brief"] = brief
_spec.loader.exec_module(brief)


def _rows() -> list[dict]:
    return brief.table_rows(brief.collect())


def test_the_brief_and_its_csv_are_current(capsys):
    assert brief.main(["--check"]) == 0, capsys.readouterr().out


def test_every_slot_with_an_event_is_one_row():
    data = brief.collect()
    rows = {r["slot"] for r in data["rows"]}
    slots = {slot for slot, meta in data["slots"].items() if meta["event_ids"]}
    shipped = set(data["takes"])
    assert slots <= rows, sorted(slots - rows)
    assert shipped <= rows, sorted(shipped - rows)   # the Hila call has a take and no slots.csv row


def test_a_shipped_take_is_only_asked_for_again_when_it_is_too_long():
    for row in _rows():
        if row["already_recorded"] != "true":
            continue
        if row["status"] == "overlong":
            assert int(row["record_min"]) >= 1, row["slot"]
        else:
            assert row["record_min"] == "0", row["slot"]


def test_a_slot_with_rust_lines_and_no_take_is_missing():
    data = brief.collect()
    by_slot = {r["slot"]: r for r in data["rows"]}
    for slot, meta in data["slots"].items():
        if slot in data["takes"] or not meta["event_ids"]:
            continue
        row = by_slot[slot]
        if row["rust_line_ids"]:
            assert row["status"] == "missing", slot
        elif slot == "call_teammate.rust":
            continue
        else:
            assert row["status"] == "addition", slot


def test_the_totals_match_the_tables():
    data = brief.collect()
    rows = _rows()
    todo = [r for r in rows if r["status"] in {"missing", "addition"}]
    shipping = {s for s in set(data["takes"]) & set(data["slots"])}
    assert len(todo) == len(data["slots"]) - len(shipping) - 1   # minus call_teammate.rust
    # v2 ships one generic "Hey, you." take instead of 18 name calls; every slot left
    # still needs at least one take.
    assert sum(int(r["record_min"]) for r in todo) >= len(todo)
    assert {r["slot"]: r for r in _rows()}["call_teammate.hey_you"]["status"] == "done"


def test_no_recording_advice_is_missing():
    """Every slot a session could record has a suggested line and a reason."""
    rows = _rows()
    lacking = [r["slot"] for r in rows
               if r["status"] in {"missing", "addition"} and not r["suggested_geralt_line"]]
    assert not lacking, lacking
    unexplained = [r["slot"] for r in rows if not r["why"]]
    assert not unexplained, unexplained


def test_v2_ships_one_generic_hey_you_call():
    """v2 replaced the planned 18 name calls with one Russian "Эй, ты!" take."""
    rows = {r["slot"]: r for r in _rows()}
    assert rows["call_teammate.hey_you"]["status"] == "done"
    assert int(rows["call_teammate.hey_you"]["record_min"]) == 0
    # the vanilla vocabulary the old plan split into 18 takes is still 18 names
    assert len(set(brief.NAMES)) == len(brief.NAMES) == 18


def test_an_overlong_take_is_flagged_for_a_redo():
    """A shipped take well past its slot's vanilla length is a recording to redo."""
    rows = {r["slot"]: r for r in _rows()}
    assert rows["move.hold"]["status"] == "overlong"
    assert rows["spot.place"]["status"] == "overlong"
    assert int(rows["move.hold"]["record_min"]) >= 1
    assert rows["ammo.low"]["status"] == "done"


def test_the_csv_carries_the_same_rows_as_the_table():
    with brief.OUT_CSV.open(newline="", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    assert [r["slot"] for r in csv_rows] == [r["slot"] for r in _rows()]
    assert set(csv_rows[0]) == set(brief.CSV_FIELDS)


def test_the_depth_rule_matches_the_distinct_lines_in_the_slot():
    """More takes where Rust has more ways to say it; never a one-take slot with 73 lines."""
    assert brief.take_depth(1) == 1
    assert brief.take_depth(2) == 1
    assert brief.take_depth(3) == 2
    assert brief.take_depth(6) == 2
    assert brief.take_depth(7) == 3
    assert brief.take_depth(15) == 3
    assert brief.take_depth(16) == 4
    assert brief.take_depth(73) == 4


def test_every_slot_that_wants_several_takes_has_that_many_lines():
    """`SUGGESTED` is take 1; `ALTERNATES` must supply the rest, or the sheet cannot fill a row."""
    rows = {r["slot"]: r for r in _rows()}
    for slot, row in rows.items():
        if slot == "call_teammate.hey_you":
            continue
        wanted = int(row["alternatives_wanted"])
        if wanted <= 1:
            continue
        have = 1 + len(brief.ALTERNATES.get(slot, []))
        assert have >= wanted, (slot, wanted, have)


def test_the_alternates_are_different_lines():
    """A pool of the same words is one take, not four."""
    for slot, alts in brief.ALTERNATES.items():
        first = brief.SUGGESTED.get(slot, "").split(" — ")[0].strip("“”")
        assert len(set(alts)) == len(alts), slot
        overlap = [a for a in alts if a.strip("“”") == first.strip("“”")]
        assert not overlap, (slot, overlap)


def test_the_brief_is_denser_than_the_miranda_pack():
    """Miranda: 156 takes / 85 slots = 1.84. One take per slot was 1.34 — too thin."""
    rows = [r for r in _rows() if r["status"] in {"missing", "addition"}]
    takes = sum(int(r["alternatives_wanted"]) for r in rows)
    assert takes / len(rows) > 1.84, (takes, len(rows))
