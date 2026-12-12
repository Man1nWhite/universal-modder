"""Option 5 schema, hygiene, type, and relational foreign-key invariants for `voice_lines_vox/`.

Every CSV under `voice_lines_vox/` must follow one plain-text relational contract:
UTF-8 without BOM, LF (`\\n`) line endings only, pure RFC 4180 headers, explicit
`true`/`false` booleans, standardized column names, and strict primary/foreign keys.

D151/D152: the shared/ tables are retired. The per-heister `big_table_*.csv` ledgers are the
only tables (the 35-column ledger contract plus the absorbed slot, inventory, cut, sheet and
transcript columns), and `intent_audit.csv` is the per-slot event reading.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import takes  # noqa: E402
from vo import ledger as ledger_mod  # noqa: E402

BOOLS = {"true", "false"}
VERDICTS = {"MATCH", "PARTIAL", "CONTAINS", "TRANSCRIBED-INTENT", "TRANSCRIBED-NEW",
            "HOMOPHONE"}

EXPECTED_CSVS = {
    # the per-id ledger, one file per kept heister — the single source of truth (D151/D152)
    "big_table_clover.csv",
    "big_table_hila.csv",
    "big_table_hoxton.csv",
    "big_table_rust.csv",
    "big_table_sydney.csv",
    # the per-slot reading of every take against its event (D147), generated not hand-edited
    "intent_audit.csv",
}

LEDGER_FILES = ["big_table_clover.csv", "big_table_hila.csv", "big_table_hoxton.csv",
                "big_table_rust.csv", "big_table_sydney.csv"]

HEISTER_OF_BANK = {"regular_vox": "hila", "robbers_mission_gen": "hila",
                   "char_rust": "rust", "char_rust_ids": "rust", "mission_cuts": "hila",
                   "char_sydney": "sydney", "char_sydney_ids": "sydney"}


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    return fields, rows


def _ledger_rows(heister: str) -> list[dict[str, str]]:
    return ledger_mod.read_ledger(VOX / f"big_table_{heister}.csv", write=True)


def _ledger_takes(bank: str) -> tuple[list[str], list[dict[str, str]]]:
    """The retired takes table for `bank`, projected off the ledger (D151)."""
    ledger_path = VOX / ("big_table_%s.csv" % HEISTER_OF_BANK[bank])
    rows = ledger_mod.as_takes_table(ledger_mod.read_ledger(ledger_path), bank)
    fields = ledger_mod.TAKES_FIELDS[bank]
    return fields, rows


def _assert_whisper_columns(row: dict[str, str], label: str) -> None:
    assert int(row["n_ids"]) >= 1, label
    assert row["example_id"], label
    assert float(row["duration_s"]) > 0.0, label
    assert row["whisper_transcript"], label
    assert float(row["avg_logprob"]) <= 0.0, label
    assert 0.0 <= float(row["no_speech_prob"]) <= 1.0, label
    assert row["verdict"] in VERDICTS, f"{label}: unexpected verdict {row['verdict']!r}"
    assert row["whisper_note"], label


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
    assert len(fields) == len(set(fields)), f"{rel} has duplicate column names"
    for i, row in enumerate(rows, 2):
        assert None not in row, f"{rel}:{i} has extra columns"
        assert all(v is not None for v in row.values()), f"{rel}:{i} has missing columns"


def test_ledger_schema_and_uniqueness():
    """The ledger is the one table set: uniform header, one (bank, stream_id) per row."""
    expected_cols = set(ledger_mod.FIELDS)
    total = 0
    for rel in LEDGER_FILES:
        fields, rows = _read_csv(VOX / rel)
        assert set(fields) == expected_cols, f"{rel}: header drift"
        assert len(fields) == len(set(fields))
        seen: set[tuple] = set()
        for r in rows:
            if r["kind"] == "sheet":
                continue
            assert r["bank"], "bank empty"
            if r["kind"] == "id":
                assert r["stream_id"], "stream_id empty on a kind=id row"
                key = (r["bank"], r["stream_id"])
            else:
                key = (r["bank"], r["category"], r["take_index"], r["kind"])
            assert key not in seen, f"duplicate row {key} in {rel}"
            seen.add(key)
        total += len(rows)
    assert total == 7675


def test_slot_metadata_on_regular_vox_id_rows():
    """Hila's regular_vox id rows carry the shared slot metadata as columns (D152 slot-cols-on-ids)."""
    rows = [r for r in _ledger_rows("hila")
            if r["kind"] == "id" and r["bank"] == "regular_vox"]
    assert len(rows) == 887

    uses_by_slot: dict[str, int] = Counter()
    for r in rows:
        assert r["category"], r
        uses_by_slot[r["category"]] += 1

    for r in rows:
        slot = r["category"]
        assert r["uses"], f"uses missing on {r['stream_id']}"
        assert int(r["uses"]) == uses_by_slot[slot], f"uses drift on {slot}"
        assert r["slot_hila_category"], f"slot_hila_category missing on {r['stream_id']}"
        # the 2026-12-10 phrase-matrix retirements (cop.drop, civ.nophone) keep an empty
        # event list: the row keeps its v2 source for provenance and ships no redirect
        if slot not in ("cop.drop", "civ.nophone"):
            assert r["event_ids"], f"event_ids missing on {r['stream_id']}"
        assert r["status"] in {"kept", "removed", "replaced_tts"}
        if r["score"]:
            assert 0.0 <= float(r["score"]) <= 10.0
        assert r["words"], f"words missing on {r['stream_id']}"
        assert int(r["words"]) == len(r["cut_line"].split()), (
            f"words drift on {r['stream_id']} ({r['category']})"
        )
        assert 0.0 <= float(r["overlap_with_original"]) <= 1.0
        assert r["vorbis"] in BOOLS
        assert r["left_vanilla"] in BOOLS
        if r["status"] == "removed":
            assert r["old_source_file"] and r["removed_reason"] and r["removed_date"]
            assert 0.0 <= float(r["old_t_start"]) < float(r["old_t_end"])
            assert r["clip_text"] == r["old_clip_text"]
        else:
            assert r["old_source_file"] == "" and r["removed_reason"] == ""

    # every regular_vox slot is voiced exactly `uses` times, and each slot has a take 1
    for slot, n in uses_by_slot.items():
        slot_rows = [r for r in rows if r["category"] == slot]
        assert len(slot_rows) == n
        assert int(slot_rows[0]["uses"]) == n
        assert any(r["take_index"] == "1" for r in slot_rows), slot


def test_hila_takes_projection_and_slot_fks():
    """The regular_vox take projection (D151): CORE_SCHEMA rows, take-1 per slot, FKs to metadata."""
    tk_fields, tk_rows = _ledger_takes("regular_vox")
    assert tk_fields == takes.CORE_SCHEMA
    ledger = {r["category"]: r for r in _ledger_rows("hila")
              if r["kind"] == "id" and r["bank"] == "regular_vox"}

    tk_keys: set[tuple[str, str]] = set()
    t1_by_slot: dict[str, dict[str, str]] = {}
    for r in tk_rows:
        key = (r["slot"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        if r["take_index"] == "1":
            t1_by_slot[r["slot"]] = r
        assert r["slot"] in ledger, f"hila take FK missing slot {r['slot']!r}"
        assert ledger[r["slot"]]["status"] != "removed", f"take targets removed slot {r['slot']!r}"
        if r["splits"]:
            assert not r["t_start"] and not r["t_end"]
            assert len(takes.parse_splits(r["splits"])) >= 2
        else:
            assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"hila:{r['slot']}#{r['take_index']}")

    for slot, s_row in ledger.items():
        if s_row["status"] != "removed":
            assert slot in t1_by_slot, f"active slot {slot} has no take 1"

    # Pure Mira MP3 pack (D138): 0 active ME2 OGGs in regular_vox or mission takes
    assert all(r["source_file"].endswith(".mp3") for r in tk_rows)


def test_hila_mission_tables_and_fks():
    mk_fields, mk_rows = _ledger_takes("robbers_mission_gen")
    assert mk_fields == takes.CORE_SCHEMA
    assert len(mk_rows) == 67
    assert all(r["source_file"].endswith(".mp3") for r in mk_rows)
    mk_keys: set[tuple[str, str]] = set()
    mk_slots: set[str] = set()
    mk_cut_lines: dict[str, set[str]] = {}
    for r in mk_rows:
        key = (r["slot"], r["take_index"])
        assert key not in mk_keys, key
        mk_keys.add(key)
        mk_slots.add(r["slot"])
        mk_cut_lines.setdefault(r["slot"], set()).add(r["cut_line"])
        assert r["slot"].startswith("mission."), r["slot"]
        assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"hila_mission:{r['slot']}#{r['take_index']}")
    assert len(mk_slots) == 41
    assert all(len(v) == 1 for v in mk_cut_lines.values()), mk_cut_lines

    mc_fields, mc_rows = _ledger_takes("mission_cuts")
    assert mc_fields == ["id", "hila_speech", "slot", "cut_line", "left_vanilla", "vanilla_reason"]
    assert len(mc_rows) == 202
    reg_ids = {r["stream_id"] for r in _ledger_rows("hila")
               if r["kind"] == "id" and r["bank"] == "regular_vox"}
    take1 = {r["slot"]: r for r in _ledger_takes("regular_vox")[1] if r["take_index"] == "1"}
    mc_ids: set[str] = set()
    for r in mc_rows:
        assert r["id"].isdigit() and r["id"] not in mc_ids and r["id"] not in reg_ids, r["id"]
        mc_ids.add(r["id"])
        assert r["left_vanilla"] in BOOLS
        if r["left_vanilla"] == "false":
            assert r["slot"] in mk_slots or r["slot"] in take1, r["slot"]
            expected_cut = (next(iter(mk_cut_lines[r["slot"]])) if r["slot"] in mk_slots
                            else take1[r["slot"]]["cut_line"])
            assert r["cut_line"] == expected_cut, (
                f"mission_cuts.csv cut_line drift on {r['id']} ({r['slot']})"
            )
        else:
            assert r["vanilla_reason"], r["id"]
    assert sum(1 for r in mc_rows if r["left_vanilla"] == "false") == 202
    assert sum(1 for r in mc_rows if r["left_vanilla"] == "true") == 0


def test_pack_rust_geralt_tables_and_fks():
    rust_rows = _ledger_rows("rust")
    # the shared bark slots, as hila's regular_vox ledger carries them
    shared_slots = {r["category"] for r in _ledger_rows("hila")
                    if r["kind"] == "id" and r["bank"] == "regular_vox"}
    rust_slots: dict[str, dict[str, str]] = {}
    for r in rust_rows:
        if r["kind"] == "slot":
            slot = r["category"]
            if slot and slot not in rust_slots:
                rust_slots[slot] = {"clip_text": r["clip_text"], "cut_line": r["cut_line"],
                                   "status": r["status"]}

    tk_fields, tk_rows = _ledger_takes("char_rust")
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
            assert r["slot"] in shared_slots, f"geralt take FK missing slot {r['slot']!r}"
            assert r["cut_line"] == rust_slots[r["slot"]]["cut_line"], (
                f"geralt takes.csv cut_line drift on {r['slot']}#{r['take_index']}"
            )
        assert r["clip_text"].strip(), f"geralt clip_text empty on {key}"
        assert r["sound_id"] not in sound_ids
        assert r["ogg_name"] not in ogg_names
        sound_ids.add(r["sound_id"])
        ogg_names.add(r["ogg_name"])
        assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"geralt:{r['slot']}#{r['take_index']}")

    id_fields, id_rows = _ledger_takes("char_rust_ids")
    assert id_fields == ["slot", "id", "named_by"]
    assert len(id_rows) == 1085
    mapped_ids = [r["id"] for r in id_rows]
    assert len(mapped_ids) == len(set(mapped_ids)) == 1085
    inv_ids = {r["stream_id"] for r in rust_rows
               if r["bank"] == "char_rust" and r["kind"] == "id"}
    assert set(mapped_ids) == inv_ids
    for r in id_rows:
        assert r["slot"] in shared_slots, f"char_rust_ids FK missing slot {r['slot']!r}"
        assert r["named_by"] in {"whisper-small-semantic", "whisper-small-manual"}, r


def test_reference_audio_inventory_and_transcripts_on_ledger():
    """The inventory and transcript columns live on the ledger; every primary id row carries them."""
    counts_by_heister = {}
    for heister in ("clover", "hila", "hoxton", "rust", "sydney"):
        rows = [r for r in _ledger_rows(heister) if r["kind"] == "id"]
        n_inv = sum(1 for r in rows if r["source_archive"] and r["member_path"]
                    and r["uncompressed_bytes"])
        n_tr = sum(1 for r in rows if r["fmt"] and r["engine"].startswith("faster-whisper small")
                   and r["transcript_note"])
        counts_by_heister[heister] = len(rows)
        assert n_inv == len(rows), f"{heister}: {len(rows) - n_inv} id rows missing inventory"
        assert n_tr == len(rows), f"{heister}: {len(rows) - n_tr} id rows missing transcript"
        assert all(int(r["uncompressed_bytes"]) > 0 for r in rows)
    assert counts_by_heister == {"clover": 306, "hila": 1089, "hoxton": 472,
                                 "rust": 1315, "sydney": 1310}
    sources = {r["source_archive"] for heister in ("clover", "hila", "hoxton", "rust", "sydney")
               for r in _ledger_rows(heister) if r["kind"] == "id"}
    assert sources == {
        "Rust-20261204T164847Z-1-001.7z", "Hila-20261204T164856Z-1-001.7z",
        "sydney-20261204T164843Z-1-001.7z", "Hoxton.7z", "Clover.7z",
    }


def test_sheet_rows_and_columns():
    """id-keyed sheet coverage (columns on id rows) + kind=sheet rows for ids no pack ships."""
    # Hila: two ids no ledger carries, kept as kind=sheet rows; the mission bank's id rows carry
    # sheet columns
    hila = _ledger_rows("hila")
    mission_sheet = [r for r in hila if r["kind"] == "sheet"]
    assert len(mission_sheet) == 2
    for r in mission_sheet:
        assert r["bank"] == "robbers_mission_gen"
        assert r["sheet_who"] == "Hila"
        assert r["sheet_needs_review"] in BOOLS
        assert r["stream_id"].isdigit()
    hila_sheet_cols = [r for r in hila if r["kind"] == "id" and r["sheet_who"]]
    assert len(hila_sheet_cols) == 62  # robbers_mission_gen sheet ids

    # clover/hoxton regular_vox: sheet rows no ledger carries — every one is a kind=sheet row
    for heister, expect in (("clover", 1377), ("hoxton", 1550)):
        ledger = _ledger_rows(heister)
        sheets = [r for r in ledger if r["kind"] == "sheet"]
        idrows = [r for r in ledger if r["kind"] == "id"]
        assert len(sheets) == expect
        assert all(r["bank"] == "regular_vox" for r in sheets)
        assert all(r["sheet_needs_review"] in BOOLS for r in sheets)
        sheet_ids = {r["stream_id"] for r in sheets}
        assert len(sheet_ids) == len(sheets)
        assert not (sheet_ids & {r["stream_id"] for r in idrows})
        # the id rows carry sheet columns for their own ids
        expect_cols = {"clover": 96, "hoxton": 148}[heister]
        assert sum(1 for r in idrows if r["sheet_who"]) == expect_cols

    # rust: no sheet-row id rows are duplicated; char_rust ids carry sheet columns
    rust = _ledger_rows("rust")
    assert not [r for r in rust if r["kind"] == "sheet"]
    assert sum(1 for r in rust if r["sheet_who"]) == 67

    # sydney: char_sydney + robbers_mission_gen sheet columns, no kind=sheet rows
    sydney = _ledger_rows("sydney")
    assert all(r["kind"] == "id" for r in sydney)
    with_sydney_sheet = [r for r in sydney if r["sheet_who"]]
    assert len(with_sydney_sheet) == 1118  # char_sydney 1037 + robbers_mission_gen 81
    assert all(r["sheet_who"].strip().lower() == "sydney" for r in with_sydney_sheet)


def test_pruned_sheets_keep_only_active_heisters():
    clover = _ledger_rows("clover")
    hoxton = _ledger_rows("hoxton")
    sydney = _ledger_rows("sydney")
    kept = {"hoxton", "clover", "hila", "rust", "sydney", "syndey"}
    for ledger in (clover, hoxton):
        reg = [r for r in ledger if r["kind"] == "sheet"]
        assert {r["sheet_who"].strip().lower() for r in reg} <= {"hoxton", "clover"}
    char_sydney = [r for r in sydney if r["bank"] == "char_sydney" and r["sheet_who"]]
    assert {r["sheet_who"].strip().lower() for r in char_sydney} == {"sydney"}
    for heister, rows in (("clover", clover), ("hoxton", hoxton), ("hila", _ledger_rows("hila")),
                         ("rust", _ledger_rows("rust")), ("sydney", sydney)):
        for r in rows:
            who = r["sheet_who"].strip().lower()
            if not who:
                continue
            if r["bank"] == "regular_vox":
                assert who in {"hoxton", "clover"}, (heister, r["stream_id"], who)
            elif r["bank"] == "robbers_mission_gen":
                assert who in kept, (heister, r["stream_id"], who)
            else:
                assert who in kept, (heister, r["stream_id"], who)
