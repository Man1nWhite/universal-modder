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


def test_civ_talk_wants_the_interrogation_take_and_escort_is_canonical():
    """The 2026-12-10 phrase matrix: `f46x_any` is `civ.talk`'s event (no take yet),
    `f40_any` lives on `move.this_way` in slots.csv, and the recorded-but-event-less
    pools stay in the table as retired done rows."""
    data = brief.collect()
    raw = {r["slot"]: r for r in data["rows"]}
    talk = raw["civ.talk"]
    assert talk["status"] == "missing"
    assert talk["event_names"] == ["f46x_any"]
    assert not talk["shipped"]
    assert talk["suggested"], "SUGGESTED['civ.talk'] is offered for the session"
    row = {r["slot"]: r for r in _rows()}["civ.talk"]
    assert row["status"] == "missing"
    assert "f46x_any = Taxman Interrogation lines" in row["event_means"]
    # escort is canonical now: no alias row is faked for civ.talk
    this_way = raw["move.this_way"]
    assert "f40_any" in this_way["event_names"]
    assert this_way["route_alias_from"] == ""
    # the phrase-matrix retirement still sits in the table as a retired done row
    r = raw["cop.drop"]
    assert r["status"] == "done" and r["bark_events"] == 0
    assert r["shipped"] and r.get("retired")
    # civ.nophone's two takes were merged into civ.dontmove: no event, no take, no row
    assert "civ.nophone" not in raw
    dont = raw["civ.dontmove"]
    assert dont["event_names"] == ["f03b_any"] and len(dont["shipped"]) == 5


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
        if not meta["event_ids"]:
            continue
        row = by_slot[slot]
        # The v2 direct generic take is kept as a callout, not used as evidence that the
        # shared name slot's 159 Rust IDs are covered by the 18 per-heister variants.
        if slot == "call_teammate.hey_you":
            assert row["status"] == "missing"
            assert int(row["record_min"]) == int(row["record_recommended"]) == 18
            assert not row["shipped"]
            direct = [r for r in data["takes"][slot] if r["kind"] == "callout"]
            assert len(direct) == 1
            assert direct[0]["event_ids"] == "whistling_attention|f41_any"
            continue
        if slot in data["takes"]:
            continue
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
    covered = {r["slot"] for r in data["rows"]
               if r["slot"] in data["slots"] and r["status"] in {"done", "overlong"}
               and not r.get("retired")}
    # slots.csv rows with neither an event nor a take are omitted from the brief entirely
    # (civ.nophone after its two takes were merged into civ.dontmove on 2026-12-10)
    absent = set(data["slots"]) - {r["slot"] for r in data["rows"]}
    assert all(not data["slots"][s]["event_ids"] and s not in data["takes"] for s in absent)
    retired = {r["slot"] for r in data["rows"] if r.get("retired")}
    assert len(todo) == len(data["slots"]) - len(covered) - len(absent) - 1 - len(retired)  # minus call_teammate.rust
    assert retired == {"cop.drop"}
    # 18 named teammate calls are one take each; every other missing/addition slot is at least one.
    assert sum(int(r["record_min"]) for r in todo) >= len(todo) - 1 + 18


def test_no_recording_advice_is_missing():
    """Every slot a session could record has a suggested line and a reason."""
    rows = _rows()
    lacking = [r["slot"] for r in rows
               if r["status"] in {"missing", "addition"} and not r["suggested_geralt_line"]]
    assert not lacking, lacking
    unexplained = [r["slot"] for r in rows if not r["why"]]
    assert not unexplained, unexplained


def test_every_name_call_is_one_take_each():
    rows = {r["slot"]: r for r in _rows()}
    assert int(rows["call_teammate.hey_you"]["record_min"]) == len(brief.NAMES)
    assert len(set(brief.NAMES)) == len(brief.NAMES) == 18


def test_an_overlong_take_is_flagged_for_a_redo():
    """Only active v2 takes beyond the slot window are queued for a length redo."""
    rows = {r["slot"]: r for r in _rows()}
    assert rows["civ.down"]["status"] == "overlong"
    # dontmove absorbed the two civ.nophone takes on 2026-12-10; one of them (3.326 s)
    # overshoots this slot's short window, so the pool is queued for a redo as well
    assert rows["civ.dontmove"]["status"] == "overlong"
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
        if row["status"] not in {"missing", "addition"} or slot == "call_teammate.hey_you":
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
