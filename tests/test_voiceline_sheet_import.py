"""The community voice-line sheet import: preamble, ids, review flags, and slot leads.

`tests/fixtures/regular_vox_head.csv` is the first 25 data rows of the `regular_vox` sheet
(the tab that prompted the importer), status block and all, kept verbatim so the preamble
handling is pinned to the real shape rather than to a tidy one.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools" / "pd2-las")]

import import_voiceline_sheet as sheet  # noqa: E402
from vo import ledger as ledger_mod  # noqa: E402

FIXTURE = REPO / "tests" / "fixtures" / "regular_vox_head.csv"


def ledger_rows(slug, REPO):
    return ledger_mod.read_ledger(REPO / "voice_lines_vox" / f"big_table_{slug}.csv")


def rows_of(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run(tmp_path: Path, *args: str) -> int:
    return sheet.main(["--sheet", str(FIXTURE), "--out", str(tmp_path), *args])


def test_the_status_block_is_not_data(tmp_path):
    """Rows 1-6 are 99.88% / 20293 complete / ... ; only id | who | what rows are data."""
    assert run(tmp_path, "--tab", "regular_vox") == 0
    rows = rows_of(tmp_path / "regular_vox.csv")
    assert rows and all(r["id"].isdigit() for r in rows)
    assert not [r for r in rows if r["id"] in {"99.88%", "50", "0", "32"}]
    assert rows[0] == {"id": "71550", "who": "Clover",
                       "what": "Woohoo, that Taser just went tits up!",
                       "note": "", "needs_review": "false"}


def test_every_row_survives_in_order(tmp_path):
    """25 data rows in the fixture, ids ascending, none dropped or reordered."""
    run(tmp_path, "--tab", "regular_vox")
    rows = rows_of(tmp_path / "regular_vox.csv")
    assert len(rows) == 25
    ids = [int(r["id"]) for r in rows]
    assert ids == sorted(ids)
    assert len(set(ids)) == len(ids)


def test_notes_are_kept_and_the_review_mark_is_carried(tmp_path):
    """A `(?)` in the line is the sheet's own `need review` flag; notes stay as written."""
    run(tmp_path, "--tab", "regular_vox")
    by_id = {r["id"]: r for r in rows_of(tmp_path / "regular_vox.csv")}
    assert by_id["413529"]["note"] == "control phase"
    assert by_id["1255800"]["note"] == "Houston callout"
    assert by_id["1808883"]["needs_review"] == "true"       # "Speaking swedish (?)"
    assert by_id["1808883"]["what"] == "Speaking swedish (?)"


def test_who_keeps_one_speaker_and_names_it_when_missing(tmp_path):
    assert run(tmp_path, "--tab", "regular_vox", "--who", "Hoxton") == 0
    rows = rows_of(tmp_path / "regular_vox_hoxton.csv")
    assert rows and {r["who"] for r in rows} == {"Hoxton"}
    with pytest.raises(SystemExit) as caught:
        run(tmp_path, "--tab", "regular_vox", "--who", "Rust")
    assert "not in the sheet" in str(caught.value)
    assert "Hoxton" in str(caught.value)          # it lists who the tab does name


def test_leads_are_similarity_only_and_land_on_one_slot(tmp_path):
    assert run(tmp_path, "--tab", "regular_vox", "--keys") == 0
    leads = rows_of(tmp_path / "regular_vox_keys.csv")
    assert leads
    assert {r["slot"] for r in leads} <= {r["slot"] for r in sheet.hila.load_cuts()}
    top = {r["slot"]: r for r in leads if r["score"] == "1.00"}
    assert top["move.on_me"]["id"] == "236512"        # "On me"
    assert top["mark.taser"]["id"] == "413529"        # "Taser!"
    assert top["hurt.medic"]["id"] == "986174"        # "I need a medic bag"
    # a line must not be sold to a slot on one shared word
    assert not [r for r in leads if r["id"] == "1880135"]   # the Pager's sentence


def test_a_line_of_small_words_still_scores(tmp_path):
    """"On me." is all stop words; without a fallback it could never match `move.on_me`."""
    assert sheet.f1(sheet.tokens("On me."), sheet.tokens("On me.")) == 1.0
    assert sheet.f1(sheet.tokens("On me"), sheet.tokens("Follow me")) < 0.6


def test_the_importer_never_writes_a_bank_table_or_dist(tmp_path, monkeypatch):
    """The output directory is all it touches: no ledger, no `dist/` member."""
    tracked = [p for p in (REPO / "voice_lines_vox").glob("*.csv")]
    before = {p: p.stat().st_mtime for p in tracked}
    run(tmp_path, "--tab", "regular_vox", "--keys")
    after = {p: p.stat().st_mtime for p in tracked}
    assert before == after
    assert {p.name for p in tmp_path.iterdir()} == {"regular_vox.csv", "regular_vox_keys.csv"}


def test_a_pipe_table_is_read_like_the_export(tmp_path):
    """What a page reader returns: the id column is the unlabeled one before `Who`."""
    table = "\n".join([
        "|     |     |     |     |",
        "| --- | --- | --- | --- |",
        "| Status |  |  |  |",
        "| 99.88% | 20293 | complete |  |",
        "|  | Who | What | Notes |",
        "| 71550 | Clover | Woohoo, that Taser just went tits up! |  |",
        "| 413529 | Wolf | Taser! | control phase |",
    ])
    # scratch goes in tmp_path, never into the tracked tests/fixtures/ directory
    path = tmp_path / "_pipe_sheet.csv"
    path.write_text(table + "\n", encoding="utf-8")
    rows = sheet.normalize(sheet.read_rows(path), "pipe")
    assert [r["id"] for r in rows] == ["71550", "413529"]
    assert rows[1]["note"] == "control phase"
    assert rows[1]["who"] == "Wolf"


EXPORTS = REPO / "references" / "sheets"


KEPT_HEISTERS = "Hoxton,Hila,Rust,Sydney,Clover"
#: the keep-unnamed filter reads a reference inventory; derive it from the ledger (D152) — a
#: CSV with the same character/archive_folder/id columns the ledger's id rows carry
def ref_inventory(tmp_path) -> Path:
    import csv as _csv

    path = tmp_path / "inv.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = _csv.writer(f, lineterminator="\n")
        writer.writerow(["character", "archive", "archive_folder", "id", "member_path",
                         "uncompressed_bytes"])
        for slug in ("clover", "hila", "hoxton", "rust", "sydney"):
            rows = ledger_rows(slug, REPO)
            for r in rows:
                if r["kind"] != "id":
                    continue
                writer.writerow([r["heister"], r["source_archive"], r["archive_folder"],
                                 r["stream_id"], r["member_path"], r["uncompressed_bytes"]])
    return path


def _ledger_sheet_columns(REPO, slug, tab):
    """The ledger's sheet-row columns for ``tab``, as (stream_id -> sheet_who/sheet_what/...)."""
    rows = ledger_rows(slug, REPO)
    return {r["stream_id"]: {k: r[k] for k in ("sheet_who", "sheet_what", "sheet_note",
                                              "sheet_needs_review")}
            for r in rows if r["bank"] == tab and r["kind"] == "id"}


def _ledger_sheet_kind_rows(REPO, slug, tab):
    rows = ledger_rows(slug, REPO)
    return {r["stream_id"]: {"sheet_who": r["sheet_who"], "sheet_what": r["sheet_what"],
                             "sheet_note": r["sheet_note"],
                             "sheet_needs_review": r["sheet_needs_review"]}
            for r in rows if r["bank"] == tab and r["kind"] == "sheet"}


def _all_ledger_sheet_rows(REPO, tab):
    out = {}
    for slug in ("clover", "hila", "hoxton", "rust", "sydney"):
        out.update(_ledger_sheet_kind_rows(REPO, slug, tab))
    return out


@pytest.mark.parametrize("tab,slug", [("regular_vox", "clover"),
                                      ("robbers_mission_gen", "hila"),
                                      ("char_sydney", "sydney")])
def test_the_ledger_carries_the_import_output(tmp_path, tab, slug):
    """Re-running the importer against the tracked export reproduces the ledger's sheet columns.

    The export is the input (D81): importing it again with the active 5-heister filter
    (`Hoxton,Hila,Rust,Sydney,Clover`) must land exactly the values the ledger absorbed — on the
    id rows the community sheet's rows matched, plus `kind=sheet` rows for ids no pack ships.
    """
    export = EXPORTS / f"PAYDAY 2 Sound files - {tab}.csv"
    assert export.is_file(), f"{export.relative_to(REPO)} is the tab's export; it is tracked"
    argv = ["--sheet", str(export), "--tab", tab, "--heisters", KEPT_HEISTERS, "--out", str(tmp_path)]
    if tab == "robbers_mission_gen":
        argv += ["--keep-unnamed-ids", str(ref_inventory(tmp_path))]
    assert sheet.main(argv) == 0
    tracked = rows_of(tmp_path / f"{tab}.csv")
    by_id = {r["id"]: r for r in tracked}

    for slug_name in ("clover", "hila", "hoxton", "rust", "sydney"):
        id_cols = _ledger_sheet_columns(REPO, slug_name, tab)
        kind_cols = _ledger_sheet_kind_rows(REPO, slug_name, tab)
        for sid, cols in id_cols.items():
            row = by_id.get(sid)
            if row is None:
                # the export names no row for this id: the ledger must carry no values for it
                assert not any(v.strip() for v in cols.values()), (tab, sid, "absent from import but carries sheet values")
                continue
            # the ledger's sheet columns are the absorbed values of the importer's row for this id
            assert row["who"] == cols["sheet_who"], (tab, sid, "who")
            assert row["what"] == cols["sheet_what"], (tab, sid, "what")
            assert row["note"] == cols["sheet_note"], (tab, sid, "note")
            assert row["needs_review"] == cols["sheet_needs_review"], (tab, sid, "review")
        # the ids absorbed as kind=sheet rows no id row covers
        for sid, cols in kind_cols.items():
            assert sid in by_id, f"{tab}: kind=sheet id {sid} missing from the import"
            row = by_id[sid]
            assert row["who"] == cols["sheet_who"], (tab, sid, "who")
            assert row["what"] == cols["sheet_what"], (tab, sid, "what")
            assert row["note"] == cols["sheet_note"], (tab, sid, "note")
            assert row["needs_review"] == cols["sheet_needs_review"], (tab, sid, "review")


def test_the_leads_generator_is_reproducible_from_the_export(tmp_path):
    """`--keys` is reproducible on demand from the export (the leads are never tracked)."""
    export = EXPORTS / "PAYDAY 2 Sound files - regular_vox.csv"
    assert export.is_file()
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    out1.mkdir()
    out2.mkdir()
    assert sheet.main(["--sheet", str(export), "--tab", "regular_vox",
                       "--heisters", KEPT_HEISTERS, "--out", str(out1), "--keys"]) == 0
    assert sheet.main(["--sheet", str(export), "--tab", "regular_vox",
                       "--heisters", KEPT_HEISTERS, "--out", str(out2), "--keys"]) == 0
    assert (out1 / "regular_vox_keys.csv").read_bytes() == (out2 / "regular_vox_keys.csv").read_bytes()
    assert rows_of(out1 / "regular_vox_keys.csv")


def test_the_declared_coverage_is_read_from_the_status_block(tmp_path):
    """The status block is the only statement of how big the tab is, so it is parsed, not skipped."""
    rows = sheet.read_rows(FIXTURE)
    assert sheet.declared(rows) == {
        "complete": 20293, "partially complete": 50, "incomplete": 0,
        "need review": 32, "total": 20343,
    }
    out = tmp_path / "o"
    out.mkdir()
    assert sheet.main(["--sheet", str(FIXTURE), "--tab", "t", "--out", str(out)]) == 0


def test_incompleteness_is_reported_and_can_fail_a_gate(tmp_path, capsys):
    """A 25-row file of a 20,343-row tab must say so out loud, and `--require-full` must refuse.

    This is the guard against the mistake that matters here: calling a head a full import.
    """
    out = tmp_path / "o"
    out.mkdir()
    assert sheet.main(["--sheet", str(FIXTURE), "--tab", "t", "--out", str(out)]) == 0
    said = capsys.readouterr().out
    assert "INCOMPLETE" in said and "25 of 20343" in said

    assert sheet.main(["--sheet", str(FIXTURE), "--tab", "t", "--out", str(out),
                       "--require-full"]) == 2


def test_a_full_import_reports_full(tmp_path, capsys):
    """A file holding exactly what the tab declares is accepted by `--require-full`."""
    path = tmp_path / "tiny.csv"
    path.write_text(
        "Status,,,,\n100.00%,2,complete,,,\n,0,partially complete,,,\n,0,incomplete,,,\n"
        ",0,\"need review, marked with (?)\",,\n,Who,What,Notes,\n"
        "1,Clover,Oi,,,\n2,Dallas,Over here,,,\n", encoding="utf-8")
    out = tmp_path / "o"
    out.mkdir()
    assert sheet.main(["--sheet", str(path), "--tab", "tiny", "--out", str(out),
                       "--require-full"]) == 0
    assert "FULL: 2 of 2" in capsys.readouterr().out
