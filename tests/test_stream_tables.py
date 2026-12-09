"""The per-character stream tables: slot -> bank -> id, and the bank module each target uses.

A VO pack replaces a line by writing the file the game streams, so the only two things that
decide whether a line is replaced are *the bank folder* the heister streams from and *the
numeric id* of the line. `tools/build_stream_tables.py` writes the shared tables to
`build/vo/` and keeps the measured dedicated table in `voice_lines_vox/shared/`; these tests keep
them equal to the cut table and the picks, so a table cannot drift into a second, stale copy of
the keying.

The two facts these tests also pin, because both were inferred rather than read anywhere:

* a heister's *shared* bank is `regular_vox` and nothing else — a pack writing it replaces the
  line for everyone on the bank, which is why the three packs are alternatives;
* a *dedicated* bank folder is `char_<module>` — `char_rust` for Rust, whose `robber` switch is
  `rb16`, and no documented folder at all for Old Hoxton (his packs are shared-bank packs).

All of it reads tracked CSVs: no ffmpeg, no archives, no game install.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import build_stream_tables as tables  # noqa: E402
from vo import hila  # noqa: E402

SHARED = ROOT / "voice_lines_vox" / "shared"


def _rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _picks(rel: str) -> set[str]:
    return tables.load_picks(rel)


def test_shared_table_is_generated_with_the_shared_ids(tmp_path, monkeypatch):
    """One row per shared `regular_vox` id, and the id set is the Hila cut table's, nothing else."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    expected = [hila_id for hila_id, _slot, _also in hila.load_ids()]
    for target in tables.TARGETS:
        rows = _rows(tables.write_shared(target))
        assert [r["id"] for r in rows] == expected, target
        assert {r["bank"] for r in rows} == {"regular_vox"}, target
        assert {r["slot"] for r in rows} <= {slot for _i, slot, _a in hila.load_ids()}


def test_the_written_column_is_the_picks_coverage_minus_the_vorbis_ids(tmp_path, monkeypatch):
    """`written=true` is exactly the non-Vorbis ids whose slot the picks name."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    vorbis = set(hila.load_vorbis_ids())
    for target, cfg in tables.TARGETS.items():
        rows = _rows(tables.write_shared(target))
        picks = _picks(cfg["picks"])
        written = {r["id"] for r in rows if r["written"] == "true"}
        assert not written & vorbis, f"{target} claims to write a Vorbis id"
        expected = {r["id"] for r in rows if r["slot"] in picks and r["id"] not in vorbis}
        assert written == expected, target


def test_a_slot_without_a_pick_is_vanilla_and_says_so(tmp_path, monkeypatch):
    """The shared table may not invent coverage: every `false` row is a vorbis id or an unpicked slot."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    vorbis = set(hila.load_vorbis_ids())
    for target, cfg in tables.TARGETS.items():
        picks = _picks(cfg["picks"])
        for row in _rows(tables.write_shared(target)):
            if row["written"] == "false":
                assert row["id"] in vorbis or row["slot"] not in picks, row
                assert row["note"], row
            else:
                assert row["slot"] in picks and row["id"] not in vorbis, row


def test_generated_shared_table_is_deterministic_and_well_formed(tmp_path, monkeypatch):
    """Rebuilding the shared table twice yields identical well-formed CSV bytes."""
    monkeypatch.setattr(tables, "SHARED_OUT", tmp_path)
    for target in tables.TARGETS:
        path = tables.write_shared(target)
        first = path.read_bytes()
        assert all(None not in row for row in _rows(path)), target
        second = tables.write_shared(target).read_bytes()
        assert first == second, target


def test_the_bank_module_is_not_the_voice_switch():
    """`char_rust` and `rb16` name different things: a folder and a Wwise switch."""
    assert tables.TARGETS["rust"]["bank"] == "char_rust"
    assert tables.TARGETS["rust"]["voice"] == "rb16"
    assert "char_" + tables.TARGETS["rust"]["voice"] not in tables.TARGETS["rust"]["bank"]


def test_a_dedicated_table_is_measured_not_generated():
    """A dedicated bank's ids cannot be derived, so a table only exists with a reference pack.

    The one tracked is `char_rust`, measured in `references/voice/Marine VO for Rust.7z.001` — the ids
    of Rust's own bank, which share nothing with the shared `regular_vox` ids: that 0 is the
    measurement that keeps the two banks from being confused for one another.
    """
    paths = sorted(SHARED.glob("*_dedicated.csv"))
    assert paths, "the measured char_rust table is tracked"
    shared = {hila_id for hila_id, _slot, _also in hila.load_ids()}
    for path in paths:
        rows = _rows(path)
        assert rows and all(r["id"].isdigit() for r in rows), path
        assert {r["bank"] for r in rows} == {"char_rust"}, path
        assert not {r["id"] for r in rows} & shared, f"{path.name} reuses a shared-bank id"
        assert all(r["slot"] == "" for r in rows), "a measured id has no slot until a source names it"


def test_the_workbook_names_the_tables_and_the_open_question():
    """The source of truth an agent reads before a Rust VO build names the dedicated table and the gap."""
    base = ROOT / "voice_lines_vox" / "vo_master"
    sources = (base / "sources.csv").read_text(encoding="utf-8")
    fmt = (base / "format.csv").read_text(encoding="utf-8")
    readme = (base / "readme.csv").read_text(encoding="utf-8")
    both = sources + fmt + readme
    assert "char_rust_dedicated.csv" in sources
    for target, cfg in tables.TARGETS.items():
        assert cfg["bank"] in both, target
        assert cfg["voice"] in both, target
    assert "open" in readme.lower() and "regular_vox" in readme


def test_the_documents_do_not_describe_a_map_that_is_no_longer_empty():
    """The staleness guard: prose said "no rows yet" about a filled 1,085-row map.

    D76's amendment (2026-12-09) exists because two generations of documents described the
    `char_rust` id map as an unfilled template, and one of them pointed at a path
    (`voice_lines_vox/targets/`) that has never been committed. A reader who trusts the prose
    over the tree concludes a hole exists that was filled. These assertions are the prose half of
    `test_a_dedicated_table_is_measured_not_generated`; they read tracked files only.
    """
    mapped = _rows(ROOT / "voice_lines_vox" / "packs" / "rust_geralt" / "char_rust_ids.csv")
    assert len(mapped) == 1085, "the char_rust map is filled, so no document may call it empty"

    # every path a document may cite for the map must exist; targets/ never did
    for stale in ("voice_lines_vox/targets", "voice_lines_vox/geralt"):
        assert not (ROOT / stale).exists(), f"{stale} is gone; documents must not cite it"

    docs = [
        ROOT / "tools" / "README.md",
        ROOT / "docs" / "pd2-las" / "DECISIONS.md",
        ROOT / "voice_lines_vox" / "shared" / "sheets" / "README.md",
    ]
    for path in docs:
        text = path.read_text(encoding="utf-8")
        assert "no rows yet" not in text, f"{path.name} still calls the map empty"
        # the 2026-12-09 sweep found this phrasing in the one file the amendment missed: the guard
        # knew "no rows yet" and let "leaving the ... map empty" through
        assert "map empty" not in text, f"{path.name} still calls the char_rust map empty"
        # the amendment entries cite the dead path *to explain that it is dead*; a citation is only
        # a fault where nothing disowns it on the same line
        for line in text.splitlines():
            if "targets/rust_dedicated_char_rust.csv" in line:
                assert any(mark in line for mark in
                           ("never existed", "never been committed", "has never", "Corrected",
                            "amendment", "no commit has ever")), (
                    f"{path.name} cites a table no commit has ever carried: {line.strip()[:90]}")
