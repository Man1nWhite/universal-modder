"""The per-character stream tables: event_ids -> bank -> id, and the bank module each target uses.

A VO pack replaces a line by writing the file the game streams, so the only two things that
decide whether a line is replaced are *the bank folder* the heister streams from and *the
numeric id* of the line. `tools/build_stream_tables.py` writes the shared table to `build/vo/`
(untracked, generated on demand); these tests keep it equal to the ledger's picks.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import build_stream_tables as tables  # noqa: E402
from vo import hila  # noqa: E402
from vo.ledger import event_set  # noqa: E402


def _rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _picks(rel: str, bank: str | None = None) -> set[str]:
    return tables.load_picks(rel, bank)


def test_shared_table_is_generated_with_the_shared_ids(tmp_path, monkeypatch):
    """One row per shared `regular_vox` id, and the id set is the Hila cut table's, nothing else."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    expected = [hila_id for hila_id, _pk, _also in hila.load_ids()]
    for target in tables.TARGETS:
        rows = _rows(tables.write_shared(target))
        assert [r["id"] for r in rows] == expected, target
        assert {r["bank"] for r in rows} == {"regular_vox"}, target
        assert {r["event_ids"] for r in rows} <= (
            {r["event_ids"] for r in hila.load_cuts()} | {""}
        ), target


def test_the_written_column_is_the_picks_coverage_minus_the_vorbis_ids(tmp_path, monkeypatch):
    """`written=true` is exactly the non-Vorbis ids whose `event_ids` intersect Rust's events."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    vorbis = set(hila.load_vorbis_ids())
    for target, cfg in tables.TARGETS.items():
        rows = _rows(tables.write_shared(target))
        picks = _picks(cfg["picks"], cfg.get("picks_bank"))
        written = {r["id"] for r in rows if r["written"] == "true"}
        assert not written & vorbis, f"{target} claims to write a Vorbis id"
        expected = {
            r["id"] for r in rows
            if bool(event_set(r["event_ids"]) & picks) and r["id"] not in vorbis
        }
        assert written == expected, target


def test_a_pool_without_a_pick_is_vanilla_and_says_so(tmp_path, monkeypatch):
    """The shared table may not invent coverage: every `false` row is a vorbis id or uncovered."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    vorbis = set(hila.load_vorbis_ids())
    for target, cfg in tables.TARGETS.items():
        picks = _picks(cfg["picks"], cfg.get("picks_bank"))
        for row in _rows(tables.write_shared(target)):
            covered = bool(event_set(row["event_ids"]) & picks)
            if row["written"] == "false":
                assert row["id"] in vorbis or not covered, row
                assert row["note"], row
            else:
                assert covered and row["id"] not in vorbis, row


def test_generated_shared_table_is_deterministic_and_well_formed(tmp_path, monkeypatch):
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    for target in tables.TARGETS:
        path = tables.write_shared(target)
        first = path.read_bytes()
        assert all(None not in row for row in _rows(path)), target
        second = tables.write_shared(target).read_bytes()
        assert first == second, target


def test_the_bank_module_is_not_the_voice_switch():
    assert tables.TARGETS["rust"]["bank"] == "char_rust"
    assert tables.TARGETS["rust"]["voice"] == "rb16"
    assert "char_" + tables.TARGETS["rust"]["voice"] not in tables.TARGETS["rust"]["bank"]


def test_dedicated_ids_are_read_from_the_voice_table():
    inventory = _rows(ROOT / "voice_lines_vox" / "voices.csv")
    rust = [r for r in inventory if r["bank"] == "char_rust" and r["stream_id"]]
    # One row per (id, event): 3744 rows across the 1090 distinct char_rust ids.
    assert len(rust) == 3744
    assert len({r["stream_id"] for r in rust}) == 1090
    assert {r["stream_id"] for r in rust}.isdisjoint(
        {line_id for line_id, _pk, _also in hila.load_ids()}
    )


def test_the_reference_and_the_voice_table_name_the_bank_and_the_open_question():
    reference = (ROOT / "voice_lines_vox" / "REFERENCE.md").read_text(encoding="utf-8")
    table = (ROOT / "voice_lines_vox" / "voices.csv").read_text(encoding="utf-8")
    both = reference + table
    assert "voices.csv" in reference
    for target, cfg in tables.TARGETS.items():
        assert cfg["bank"] in both, target
        assert cfg["voice"] in both, target
    assert "open" in both.lower() and "regular_vox" in both


def test_the_documents_do_not_describe_a_map_that_is_no_longer_empty():
    mapped = [r for r in _rows(ROOT / "voice_lines_vox" / "voices.csv")
              if r["bank"] == "char_rust" and r["stream_id"]]
    assert len({r["stream_id"] for r in mapped}) == 1090, (
        "the char_rust map is filled, so no document may call it empty")

    for stale in ("voice_lines_vox/targets", "voice_lines_vox/geralt"):
        assert not (ROOT / stale).exists(), f"{stale} is gone; documents must not cite it"

    docs = [
        ROOT / "README.md",
    ]
    for path in docs:
        text = path.read_text(encoding="utf-8")
        assert "no rows yet" not in text, f"{path.name} still calls the map empty"
        for line in text.splitlines():
            if "targets/rust_dedicated_char_rust.csv" in line:
                assert any(mark in line for mark in
                           ("never existed", "never been committed", "has never", "Corrected",
                            "amendment", "no commit has ever")), (
                    f"{path.name} cites a table no commit has ever carried: {line.strip()[:90]}")
