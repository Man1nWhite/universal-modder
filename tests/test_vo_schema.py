"""Option 5 schema, hygiene, type, and relational foreign-key invariants for `voice_lines_vox/`.

Every CSV under `voice_lines_vox/` must follow one plain-text relational contract:
UTF-8 without BOM, LF (`\\n`) line endings only, pure RFC 4180 headers, explicit
`true`/`false` booleans, standardized column names, and strict primary/foreign keys
matching the SQLite export in `tools/build_vo_master.py --sqlite`.
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import build_vo_master as master  # noqa: E402
from vo import takes  # noqa: E402

BOOLS = {"true", "false"}

EXPECTED_CSVS = {
    "shared/char_rust_dedicated.csv",
    "shared/cuts.csv",
    "shared/sheets/char_sydney.csv",
    "shared/sheets/regular_vox.csv",
    "shared/sheets/robbers_mission_gen.csv",
    "shared/slots.csv",
    "shared/transcripts.csv",
    "packs/hila_miranda/phrase_splits.csv",
    "packs/hila_miranda/source_transcripts.csv",
    "packs/hila_miranda/takes.csv",
    "packs/hila_miranda/whisper_check.csv",
    "packs/rust_geralt/char_rust_ids.csv",
    "packs/rust_geralt/takes.csv",
    "packs/rust_geralt/whisper_check.csv",
    "vo_master/bodhi.csv",
    "vo_master/char_rust.csv",
    "vo_master/char_sydney.csv",
    "vo_master/coverage.csv",
    "vo_master/format.csv",
    "vo_master/heister_callouts.csv",
    "vo_master/install.csv",
    "vo_master/packs.csv",
    "vo_master/readme.csv",
    "vo_master/regular_vox.csv",
    "vo_master/robbers_mission_gen.csv",
    "vo_master/slots.csv",
    "vo_master/sources.csv",
}

WHISPER_CHECK_SCHEMA = [
    "slot", "take_index", "n_ids", "example_id", "cut_line", "clip_text_expected",
    "source_file", "t_start", "t_end", "splits", "duration_s", "whisper_transcript",
    "avg_logprob", "no_speech_prob", "verdict", "note",
]


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    return fields, rows


def test_expected_csv_layout():
    actual = {p.relative_to(VOX).as_posix() for p in VOX.rglob("*.csv")}
    assert actual == EXPECTED_CSVS


@pytest.mark.parametrize("rel", sorted(EXPECTED_CSVS))
def test_csv_hygiene_lf_no_bom_pure_rfc4180(rel: str):
    path = VOX / rel
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), f"{rel} has UTF-8 BOM"
    assert b"\r" not in raw, f"{rel} contains CR/CRLF line endings"
    assert raw.endswith(b"\n"), f"{rel} missing trailing newline"
    text = raw.decode("utf-8")
    first_line = text.splitlines()[0]
    assert not first_line.startswith("#"), f"{rel} has non-CSV comment header"
    fields, rows = _read_csv(path)
    assert fields and all(f and not f.startswith(" ") for f in fields), rel
    for i, row in enumerate(rows, 2):
        assert None not in row, f"{rel}:{i} has extra columns"
        assert all(v is not None for v in row.values()), f"{rel}:{i} has missing columns"


def test_shared_slots_and_cuts_schema_and_fk():
    s_fields, s_rows = _read_csv(VOX / "shared/slots.csv")
    assert s_fields == [
        "slot", "uses", "cut_line", "hila_category", "event_ids", "event_note", "event",
        "clip_text", "score", "rationale", "status", "old_source_file", "old_t_start",
        "old_t_end", "old_clip_text", "removed_reason", "removed_date",
    ]
    slots: dict[str, dict[str, str]] = {}
    for r in s_rows:
        slot = r["slot"]
        assert slot and slot not in slots, f"duplicate/empty slot {slot!r}"
        slots[slot] = r
        assert int(r["uses"]) >= 1
        assert r["status"] in {"kept", "removed", "replaced_tts"}, r
        if r["score"]:
            assert 0.0 <= float(r["score"]) <= 10.0
        if r["old_t_start"] or r["old_t_end"]:
            assert 0.0 <= float(r["old_t_start"]) < float(r["old_t_end"])

    c_fields, c_rows = _read_csv(VOX / "shared/cuts.csv")
    assert c_fields == [
        "id", "sheet_id", "hila_speech", "hila_category", "intent", "slot", "cut_line",
        "words", "overlap_with_original", "vorbis", "vorbis_note", "left_vanilla",
        "vanilla_reason", "correction_evidence",
    ]
    ids_seen: set[str] = set()
    slot_counts: Counter[str] = Counter()
    for r in c_rows:
        line_id = r["id"]
        assert line_id.isdigit() and line_id not in ids_seen, line_id
        ids_seen.add(line_id)
        if r["sheet_id"]:
            assert r["sheet_id"].isdigit()
        assert r["slot"] in slots, f"cuts FK missing slot {r['slot']!r}"
        slot_counts[r["slot"]] += 1
        assert int(r["words"]) >= 1
        assert 0.0 <= float(r["overlap_with_original"]) <= 1.0
        assert r["vorbis"] in BOOLS
        assert r["left_vanilla"] in BOOLS

    for slot, r in slots.items():
        assert int(r["uses"]) == slot_counts[slot], f"slots.uses drift on {slot}"


def test_shared_sheets_and_dedicated_tables():
    for name in ("regular_vox", "robbers_mission_gen", "char_sydney"):
        fields, rows = _read_csv(VOX / "shared/sheets" / f"{name}.csv")
        assert fields == ["id", "who", "what", "note", "needs_review"]
        assert rows
        assert all(r["needs_review"] in BOOLS for r in rows), name

    d_fields, d_rows = _read_csv(VOX / "shared/char_rust_dedicated.csv")
    assert d_fields == [
        "slot", "bank", "id", "vanilla_kind", "written", "target", "model",
        "dedicated_bank", "note",
    ]
    d_ids = [r["id"] for r in d_rows]
    assert len(d_ids) == len(set(d_ids)) == 1046
    assert all(i.isdigit() for i in d_ids)
    assert {r["bank"] for r in d_rows} == {"char_rust"}

    t_fields, t_rows = _read_csv(VOX / "shared/transcripts.csv")
    assert t_fields == [
        "source_archive", "bank", "source_file", "id", "fmt", "rate_hz", "channels",
        "duration_s", "engine", "transcript", "note",
    ]
    assert t_rows
    for r in t_rows:
        assert r["fmt"] in {"adpcm", "mp3", "ogg", "vorbis"}
        if r["duration_s"]:
            assert float(r["duration_s"]) >= 0.0


def test_pack_hila_miranda_tables_and_fks():
    _, s_rows = _read_csv(VOX / "shared/slots.csv")
    slots = {r["slot"]: r for r in s_rows}

    st_fields, st_rows = _read_csv(VOX / "packs/hila_miranda/source_transcripts.csv")
    assert st_fields == ["source_file", "duration_s", "whisper_transcript", "corrected_transcript", "changed"]
    st_by_file = {r["source_file"]: r for r in st_rows}
    assert len(st_by_file) == len(st_rows) == 866
    for r in st_rows:
        assert float(r["duration_s"]) >= 0.0
        assert r["changed"] in BOOLS

    ps_fields, ps_rows = _read_csv(VOX / "packs/hila_miranda/phrase_splits.csv")
    assert ps_fields == ["source_file", "duration_s", "n_phrases", "phrases"]
    ps_by_file = {r["source_file"]: r for r in ps_rows}
    assert set(ps_by_file) == set(st_by_file)
    for r in ps_rows:
        assert float(r["duration_s"]) >= 0.0
        assert int(r["n_phrases"]) >= 0

    tk_fields, tk_rows = _read_csv(VOX / "packs/hila_miranda/takes.csv")
    assert tk_fields == takes.CORE_SCHEMA
    tk_keys: set[tuple[str, str]] = set()
    for r in tk_rows:
        key = (r["slot"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        assert r["slot"] in slots, f"hila take FK missing slot {r['slot']!r}"
        assert slots[r["slot"]]["status"] != "removed", f"take targets removed slot {r['slot']!r}"
        if r["source_file"].endswith(".ogg"):
            assert r["source_file"] in st_by_file, r["source_file"]
            assert r["source_file"] in ps_by_file, r["source_file"]
        if r["splits"]:
            assert not r["t_start"] and not r["t_end"]
            assert len(takes.parse_splits(r["splits"])) >= 2
        else:
            assert 0.0 <= float(r["t_start"]) < float(r["t_end"])

    wc_fields, wc_rows = _read_csv(VOX / "packs/hila_miranda/whisper_check.csv")
    assert wc_fields == WHISPER_CHECK_SCHEMA
    wc_keys = {(r["slot"], r["take_index"]) for r in wc_rows}
    assert wc_keys == tk_keys and len(wc_rows) == len(tk_rows)


def test_pack_rust_geralt_tables_and_fks():
    _, s_rows = _read_csv(VOX / "shared/slots.csv")
    slots = {r["slot"] for r in s_rows}

    tk_fields, tk_rows = _read_csv(VOX / "packs/rust_geralt/takes.csv")
    assert tk_fields == takes.BEARDLIB_SCHEMA
    tk_keys: set[tuple[str, str]] = set()
    sound_ids: set[str] = set()
    ogg_names: set[str] = set()
    for r in tk_rows:
        key = (r["slot"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        assert r["kind"] in {"slot", "callout"}
        if r["kind"] == "slot":
            assert r["slot"] in slots, f"geralt take FK missing slot {r['slot']!r}"
        assert r["sound_id"] not in sound_ids
        assert r["ogg_name"] not in ogg_names
        sound_ids.add(r["sound_id"])
        ogg_names.add(r["ogg_name"])
        assert 0.0 <= float(r["t_start"]) < float(r["t_end"])

    wc_fields, wc_rows = _read_csv(VOX / "packs/rust_geralt/whisper_check.csv")
    assert wc_fields == WHISPER_CHECK_SCHEMA
    wc_keys = {(r["slot"], r["take_index"]) for r in wc_rows}
    assert wc_keys == tk_keys and len(wc_rows) == len(tk_rows)

    id_fields, id_rows = _read_csv(VOX / "packs/rust_geralt/char_rust_ids.csv")
    assert id_fields == ["slot", "id", "named_by"]
    assert id_rows == []


def test_sqlite_export_builds_with_foreign_keys(tmp_path):
    db_path = tmp_path / "vo_master.sqlite"
    out_dir = tmp_path / "csvs"
    master.build_all(emit_xlsx=False, out_dir=out_dir, out_xlsx=tmp_path / "vo.xlsx", sqlite_path=db_path)
    assert db_path.is_file()
    conn = sqlite3.connect(db_path)
    try:
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        assert fk_errors == []
        assert conn.execute("SELECT COUNT(*) FROM cuts").fetchone()[0] == 887
        assert conn.execute("SELECT COUNT(*) FROM slots").fetchone()[0] == 78
        assert conn.execute("SELECT COUNT(*) FROM hila_miranda_takes").fetchone()[0] == 98
        assert conn.execute("SELECT COUNT(*) FROM rust_geralt_takes").fetchone()[0] == 36
        bad_takes = conn.execute(
            "SELECT slot, clip_text FROM hila_miranda_takes "
            "WHERE lower(clip_text) LIKE '%thermal clip%' OR lower(cut_line) LIKE '%thermal clip%'"
        ).fetchall()
        assert bad_takes == []
    finally:
        conn.close()
