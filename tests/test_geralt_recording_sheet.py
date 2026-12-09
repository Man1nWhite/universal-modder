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


def test_the_eighteen_names_are_eighteen_takes():
    names = [r["take"] for r in _rows() if r["slot"] == "call_teammate.hey_you"]
    assert len(names) == 18
    assert sorted(names) == sorted(f"{i}/18 {n}" for i, n in enumerate(sheet.NAMES, 1))
    # the take says the name and nothing else
    said = {r["suggested_geralt_line"] for r in _rows() if r["slot"] == "call_teammate.hey_you"}
    assert said == {f"{n}!" for n in sheet.NAMES}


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


def test_the_wording_comes_from_the_brief_not_a_copy():
    """No second `SUGGESTED`: the sheet reads the brief's CSV."""
    assert not hasattr(sheet, "SUGGESTED_TWEAKS")
    rows = {r["slot"]: r for r in _rows()}
    for slot in ("spot.generic", "mark.generic", "assault.ready", "move.on_me"):
        assert rows[slot]["suggested_geralt_line"], slot


def test_the_two_narrow_label_slots_do_not_say_the_label():
    """`spot.generic` is a reaction and `mark.generic` is about cameras — not "There."/"Camera."."""
    rows = {r["slot"]: r for r in _rows()}
    assert "There" not in rows["spot.generic"]["suggested_geralt_line"]
    assert rows["mark.generic"]["suggested_geralt_line"] != "Camera."
    assert "camera" in rows["mark.generic"]["suggested_geralt_line"].lower()
    assert "that" in rows["spot.generic"]["suggested_geralt_line"].lower()


def test_the_csv_is_the_row_list():
    with sheet.OUT_CSV.open(newline="", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    assert [r["order"] for r in csv_rows] == [r["order"] for r in _rows()]
    assert set(csv_rows[0]) == set(sheet.CSV_FIELDS)
    assert len(csv_rows) == len(_rows())
