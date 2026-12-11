"""The Miranda ↔ Geralt cross-reference: what the other pack already recorded.

`voice_lines_vox/GERALT_MIRANDA_CROSSREF.md` and
`voice_lines_vox/miranda_geralt_crossref.csv` put the two packs' answers to the same slot
side by side, from `tools/geralt_miranda_crossref.py`. The tests hold three things: the
table is identical to what the generator writes, the verdicts keep their meaning on the
rows where the answer is known by hand, and no verdict is passed off as a reuse when it
is not one.
"""
from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "geralt_miranda_crossref", ROOT / "tools" / "geralt_miranda_crossref.py")
xref = importlib.util.module_from_spec(_spec)
sys.modules["geralt_miranda_crossref"] = xref
_spec.loader.exec_module(xref)


def _rows() -> list[dict]:
    return xref.table_rows(xref.collect())


def test_the_table_and_its_markdown_are_current(capsys):
    assert xref.main(["--check"]) == 0, capsys.readouterr().out


def test_every_slot_with_an_event_is_one_row():
    data = xref.collect()
    rows = [r["slot"] for r in data["rows"]]
    slots = {slot for slot, meta in data["slots"].items() if meta["event_ids"]}
    assert len(rows) == len(set(rows)) == len(slots), sorted(slots - set(rows))


def test_every_verdict_is_one_of_the_known_kinds():
    for row in _rows():
        assert row["verdict"] in xref.VERDICT_ORDER, row["slot"]
        assert row["verdict"] in xref.REFERENCE, row["slot"]


def test_only_a_recorded_slot_reports_no_reference():
    """A shipped or skipped slot needs no reference; every slot still to record gets a verdict."""
    for row in _rows():
        if row["geralt_status"] in {"done", "overlong", "skip"}:
            assert row["reference_for_geralt"] == "—", row["slot"]
        else:
            assert row["reference_for_geralt"] != "—", row["slot"]


def test_a_generic_miranda_line_is_a_reference_and_a_name_is_not():
    rows = {r["slot"]: r for r in _rows()}
    # "Move it!" on both sides: the Miranda clip is the take's reference
    assert rows["inspire.move"]["verdict"] == "same line"
    assert rows["inspire.move"]["reference_for_geralt"].startswith("yes")
    # Miranda names the teammate ("Arivus!"), Geralt names the heister ("Hoxton.")
    assert rows["call_teammate.hoxton"]["verdict"] == "name split"
    assert rows["call_teammate.hoxton"]["reference_for_geralt"] == "—"


def test_a_narrow_label_is_judged_on_the_lines_not_the_label():
    """The two slots whose cut_line is narrower than their events.

    Judging these on the label is what made an earlier version of this table call them
    "wrong slot": `spot.generic`'s label is "There." but both packs say a reaction, and
    `mark.generic`'s label is "Camera." while its events are generic warnings.
    """
    rows = {r["slot"]: r for r in _rows()}
    spot, mark = rows["spot.generic"], rows["mark.generic"]
    assert spot["verdict"] != "wrong slot" and spot["verdict"] != "one side only", spot
    assert mark["verdict"] != "wrong slot" and mark["verdict"] != "one side only", mark
    # both are still to record, and both have a reference
    assert spot["geralt_status"] in {"missing", "addition"}
    assert spot["reference_for_geralt"].startswith(("yes", "partly"))
    assert mark["reference_for_geralt"].startswith(("yes", "partly"))


def test_every_slot_still_to_record_has_a_verdict_note():
    for row in _rows():
        assert row["verdict_note"], row["slot"]
        assert row["fit"] in xref.FIT_ORDER, row["slot"]


def test_civ_talk_is_reported_unrecorded_for_its_interrogation_event():
    """2026-12-10 phrase matrix: `f46x_any` is `civ.talk`'s canonical event and the
    v2 pack has no take for it; `f40_any` rides the `move.this_way` escort row."""
    rows = {r["slot"]: r for r in _rows()}
    row = rows["civ.talk"]
    assert row["geralt_status"] == "missing"
    assert row["geralt_wording"] == "to record"
    assert "f46x_any = Taxman Interrogation lines" in row["rust_event_means"]
    assert row["reference_for_geralt"] != "—", "Miranda's clip can serve as the reference"
    assert "record new" in row["recommendation"]
    this_way = rows["move.this_way"]
    assert "f40_any" in this_way["rust_event_means"]
    # the escort take ships but overshoots the vanilla window, so it is flagged
    assert this_way["geralt_status"] == "overlong"


def test_the_rust_call_is_kept_vanilla():
    rows = {r["slot"]: r for r in _rows()}
    row = rows["call_teammate.rust"]
    assert row["geralt_status"] == "skip"
    assert row["verdict"] == "one side only"
    assert "himself" in row["note"]


def test_every_status_comes_from_the_brief():
    """The cross-reference reads slot status from the brief, not direct-callout rows.

    The brief also lists direct-event groups, but this table is one row per shared slot.
    """
    data = xref.collect()
    rows = {r["slot"]: r["geralt_status"] for r in data["rows"]}
    for slot, brief_row in data["brief"].items():
        if slot in rows:
            assert rows[slot] == brief_row["status"], slot
    shared = {slot for slot, meta in data["slots"].items() if meta["event_ids"]}
    assert set(rows) == shared
    # brief keys absent from this table: callout groups with no slots.csv row, plus
    # the slots.csv rows the 2026-12-10 phrase matrix left without an event
    # (cop.drop, civ.nophone — recorded, routed nowhere, listed by the brief only).
    no_event = {slot for slot in data["brief"]
                if slot in data["slots"] and not data["slots"][slot]["event_ids"]}
    assert set(data["brief"]) - set(rows) == (set(data["brief"]) - set(data["slots"])) | no_event


def test_the_generic_hey_you_callout_is_not_presented_as_the_name_slot():
    row = {r["slot"]: r for r in _rows()}["call_teammate.hey_you"]
    assert row["geralt_status"] == "missing"
    assert row["geralt_line"] == "18 name takes pending; generic direct callout is separate"
    assert row["geralt_wording"] == "unverified shared-slot mapping"
    assert not row["geralt_seconds"]
    assert "159 Rust IDs" in row["note"]
    assert "18 name takes" in row["note"]
    assert "unverified" in row["note"]


def test_the_csv_is_the_sorted_row_list():
    with xref.OUT_CSV.open(newline="", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    rows = _rows()
    assert [r["slot"] for r in csv_rows] == [r["slot"] for r in rows]
    assert set(csv_rows[0]) == set(xref.CSV_FIELDS)
