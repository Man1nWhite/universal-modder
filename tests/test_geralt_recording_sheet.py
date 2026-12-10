"""The Geralt recording sheet: one row per take, in recording order.

`voice_lines_vox/GERALT_RECORDING_SHEET.md` and `geralt_recording_takes.csv` are what a
session picks up a mic with. The brief next to them answers *coverage*; this answers *the
session*, and the two must never disagree: every take in the sheet comes from a brief row
whose status is still `missing`, `addition` or `overlong`, and every such row is in the
sheet. The wording has **one** source — `SUGGESTED` in the brief — and these tests stop a
second copy growing here.
"""
from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


brief = _load("geralt_rust_record_brief", ROOT / "tools" / "geralt_rust_record_brief.py")
sheet = _load("geralt_recording_sheet", ROOT / "tools" / "geralt_recording_sheet.py")


def _rows() -> list[dict]:
    return sheet.collect()["rows"]


def test_the_sheet_and_its_csv_are_current(capsys):
    assert sheet.main(["--check"]) == 0, capsys.readouterr().out


def test_every_slot_that_still_needs_a_take_is_in_the_sheet():
    wanted = {r["slot"] for r in brief.table_rows(brief.collect())
              if r["status"] in {"missing", "addition", "overlong"}}
    have = {r["slot"] for r in _rows()}
    assert have == wanted, sorted(wanted ^ have)


def test_the_take_count_matches_the_brief():
    """The sheet splits a slot into takes; the total must be the brief's `record_recommended`."""
    brief_rows = {r["slot"]: r for r in brief.table_rows(brief.collect())
                  if r["status"] in {"missing", "addition", "overlong"}}
    counts: dict[str, int] = {}
    for row in _rows():
        counts[row["slot"]] = counts.get(row["slot"], 0) + 1
    for slot, brief_row in brief_rows.items():
        assert counts[slot] == int(brief_row["record_recommended"]), (
            slot, counts[slot], brief_row["record_recommended"])


def test_the_sheet_is_not_thinner_than_the_pack_it_imitates():
    """One take per slot was 75 takes / 56 slots = 1.34, below Miranda's 156 / 85 = 1.84.

    The v2 restart shipped 140 barks over 59 slots, so only 31 slots still need a take;
    the remaining session is smaller, but a slot with many distinct vanilla lines still
    must not fall back to one clip. Hold the density above the Miranda pack's.
    """
    rows = _rows()
    slots = {r["slot"] for r in rows}
    assert len(rows) / len(slots) >= 1.84, (len(rows), len(slots))
    assert len(rows) == 63, len(rows)


def test_a_slot_with_lots_of_vanilla_variety_gets_several_takes():
    counts: dict[str, int] = {}
    for row in _rows():
        counts[row["slot"]] = counts.get(row["slot"], 0) + 1
    # pager.clear / curse.shit / inspire.get_up / move.left are shipped in v2; these
    # are the remaining high-variety slots and still get a real pool.
    for slot in ("assault.ready", "hurt.hit", "civ.talk", "pager.cover"):
        assert counts[slot] >= 3, (slot, counts[slot])
    for slot in ("move.in", "mark.generic", "move.this_way"):
        assert counts[slot] >= 2, (slot, counts[slot])


def test_no_slot_asks_for_the_same_line_twice():
    """A pool of one line recorded N times is one take and N-1 wasted trips."""
    seen: dict[tuple[str, str], int] = {}
    for row in _rows():
        key = (row["slot"], row["suggested_geralt_line"])
        seen[key] = seen.get(key, 0) + 1
        assert "(alt" not in row["suggested_geralt_line"], row
    assert {k: v for k, v in seen.items() if v > 1} == {}


def test_the_alternatives_column_says_how_many_takes_the_slot_wants():
    for row in _rows():
        assert row["alternatives_needed"], row["slot"]
    counts: dict[str, set[str]] = {}
    for row in _rows():
        counts.setdefault(row["slot"], set()).add(row["alternatives_needed"])
    for slot, wanted in counts.items():
        assert len(wanted) == 1, (slot, wanted)   # one value per slot, not a per-row drift
        n = int(next(iter(wanted)))
        assert sum(1 for r in _rows() if r["slot"] == slot) == n, slot


def test_the_v2_generic_call_needs_no_name_takes():
    """v2 ships one generic "Эй, ты!" take; the 18 name calls are no longer a session."""
    name_rows = [r for r in _rows() if r["slot"] == "call_teammate.hey_you"]
    assert name_rows == []
    assert len(sheet.NAMES) == 18   # the vanilla vocabulary the old plan used


def test_every_row_can_be_read_at_a_mic():
    """A sheet cell has to be a line, a take and a window — not a log message."""
    for row in _rows():
        assert row["order"] and row["take"], row["slot"]
        assert row["suggested_geralt_line"] not in {"", "—"}, row["slot"]
        assert "  " not in row["suggested_geralt_line"], row["slot"]
        assert "TARGET" not in row["why"], row["slot"]
        assert row["len_window_s"] or row["n_slot_ids"] == "0", row["slot"]


def test_the_why_column_reads_at_a_mic_not_like_a_log():
    """The brief's `why` is a coverage ledger ("8 Rust line(s) in 1 event(s)"); the sheet's is not."""
    for row in _rows():
        assert "Rust line(s)" not in row["why"], row["slot"]
        assert "shipped 0 take(s)" not in row["why"], row["slot"]
        assert row["why"], row["slot"]


def test_the_generic_call_is_not_split_into_alternatives():
    """The v2 generic call is shipped; the 18-take depth-band exception is gone."""
    rows = [r for r in _rows() if r["slot"] == "call_teammate.hey_you"]
    assert rows == []


def test_the_wording_comes_from_the_brief_not_a_copy():
    """No second `SUGGESTED`: the sheet reads the brief's CSV."""
    assert not hasattr(sheet, "SUGGESTED_TWEAKS")
    rows = {r["slot"]: r for r in _rows()}
    # spot.generic ships in v2; these four are still in the session
    for slot in ("mark.generic", "assault.ready", "move.on_me", "pager.cover"):
        assert rows[slot]["suggested_geralt_line"], slot


def test_the_two_narrow_label_slots_do_not_say_the_label():
    """`spot.generic` is a reaction (shipped in v2) and `mark.generic` is about cameras."""
    rows = {r["slot"]: r for r in _rows()}
    assert rows["mark.generic"]["suggested_geralt_line"] != "Camera."
    assert "camera" in rows["mark.generic"]["suggested_geralt_line"].lower()
    with (ROOT / "voice_lines_vox" / "packs" / "rust_geralt" / "takes.csv").open(
            newline="", encoding="utf-8") as f:
        spot_takes = [r for r in csv.DictReader(f) if r["slot"] == "spot.generic"]
    assert len(spot_takes) == 1
    assert spot_takes[0]["clip_text"] != "There."
    assert "There" not in spot_takes[0]["clip_text"]


def test_the_combined_csv_contains_shared_and_mission_rows():
    with sheet.OUT_CSV.open(newline="", encoding="utf-8") as f:
        all_rows = list(csv.DictReader(f))
    shared = [r for r in all_rows if r["bank"] == "regular_vox"]
    mission = [r for r in all_rows if r["bank"] == "robbers_mission_gen"]
    assert [r["order"] for r in shared] == [r["order"] for r in _rows()]
    assert set(all_rows[0]) == set(sheet.CSV_FIELDS)
    assert len(shared) == len(_rows()) == 63
    assert len(mission) == 230
    assert len({r["id"] for r in mission}) == 230
    assert {"assault.ready", "mark.generic"} <= {r["slot"] for r in shared}
    assert all(r["slot"] == "" and r["id"] for r in mission)
    assert all(r["slot"] and not r["id"] for r in shared)
