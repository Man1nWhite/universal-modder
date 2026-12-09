"""The mission half of the Geralt plan: Rust's 230 `robbers_mission_gen` lines.

The mission rows now share `voice_lines_vox/geralt_recording_takes.csv` with the bark rows,
because barks are reached by `<redirect id=EVENT>` while mission lines are one file per numeric id,
so the pack's `<Sounds>` route reaches none of them (D76's `char_rust` question is about the
other bank — see `docs/pd2-las/MISSION_VO_ROUTE.md`).

The tests hold three things that are easy to get silently wrong: that every line is covered,
that the length is the measured one rather than a guess, and that identical lines share a take
instead of asking for the same recording twice.
"""
from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "geralt_mission_sheet", ROOT / "tools" / "geralt_mission_sheet.py")
mission = importlib.util.module_from_spec(_spec)
sys.modules["geralt_mission_sheet"] = mission
_spec.loader.exec_module(mission)


def _rows() -> list[dict]:
    return mission.collect()["rows"]


def test_the_sheet_is_current(capsys):
    assert mission.main(["--check"]) == 0, capsys.readouterr().out


def test_every_rust_mission_line_is_one_row():
    source = [r for r in mission.read_csv(mission.MISSION_CSV) if r["who"] == "Rust"]
    said = [r for r in source if (r["what"] or r["rust_whisper_transcript"]).strip()]
    assert len(_rows()) == len(said)


def test_the_length_is_measured_not_guessed():
    """PCM at rate_hz: bytes / (rate * 2). Checked against every duration char_rust measures."""
    inv = {r["id"]: r for r in mission.read_csv(mission.INVENTORY_CSV)}
    rates = {r["id"]: float(r["rate_hz"]) for r in mission.read_csv(mission.RUST_LINES_CSV)
             if r["rate_hz"]}
    measured = {r["id"]: float(r["duration_s"]) for r in mission.read_csv(mission.RUST_LINES_CSV)
                if r["duration_s"]}
    checked = 0
    for rid, seconds in measured.items():
        if rid not in inv or rid not in rates:
            continue
        computed = float(inv[rid]["uncompressed_bytes"]) / (rates[rid] * 2)
        assert abs(computed - seconds) < 0.01, (rid, computed, seconds)
        checked += 1
    assert checked > 1000, checked


def test_every_row_has_a_length():
    for row in _rows():
        assert row["length_s"], row
        assert float(row["length_s"]) > 0.05, row


def test_identical_lines_share_one_take():
    """`Got it.` is four ids and one recording; the sheet must not ask for it four times."""
    by_take: dict[str, set[str]] = {}
    for row in _rows():
        by_take.setdefault(row["take_group"], set()).add(mission._take_key(row["rust_line"]))
    for take, keys in by_take.items():
        assert len(keys) == 1, (take, keys)   # one take = one set of words
    assert len(by_take) < len(_rows())


def test_a_grouping_is_only_claimed_when_the_words_overlap():
    rows = _rows()
    grouped = [r for r in rows if r["grouping"] == "grouped"]
    ungrouped = [r for r in rows if r["grouping"] == "ungrouped"]
    assert grouped and ungrouped
    for row in grouped:
        assert row["score"] >= 0.5, row
        assert row["mission_slot"].startswith("mission."), row
    for row in ungrouped:
        assert row["mission_slot"] == "", row
        assert row["score"] < 0.5, row


def test_mission_rows_are_in_the_combined_recording_queue():
    path = ROOT / "voice_lines_vox" / "geralt_recording_takes.csv"
    with path.open(newline="", encoding="utf-8") as f:
        csv_rows = [r for r in csv.DictReader(f) if r["bank"] == "robbers_mission_gen"]
    rows = _rows()
    assert [r["order"] for r in csv_rows] == [r["order"] for r in rows]
    assert len(csv_rows) == 230
    assert csv_rows[0]["id"] == rows[0]["id"]
    assert csv_rows[0]["rust_line"] == rows[0]["rust_line"]
    assert {"bank", "id", "rust_line", "take_group", "suggested_geralt_line"} <= set(csv_rows[0])
