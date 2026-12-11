"""Option 5 schema, hygiene, type, and relational foreign-key invariants for `voice_lines_vox/`.

Every CSV under `voice_lines_vox/` must follow one plain-text relational contract:
UTF-8 without BOM, LF (`\\n`) line endings only, pure RFC 4180 headers, explicit
`true`/`false` booleans, standardized column names, and strict primary/foreign keys.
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

BOOLS = {"true", "false"}
VERDICTS = {"MATCH", "PARTIAL", "CONTAINS", "TRANSCRIBED-INTENT", "TRANSCRIBED-NEW",
            "HOMOPHONE"}

EXPECTED_CSVS = {
    # the per-id ledger, one file per kept heister (the combined ledger is retired)
    "big_table_clover.csv",
    "big_table_hila.csv",
    "big_table_hoxton.csv",
    "big_table_rust.csv",
    "big_table_sydney.csv",
    # the per-slot reading of every take against its event (D147), generated not hand-edited
    "intent_audit.csv",
    "shared/cuts.csv",
    "shared/reference_audio_inventory.csv",
    "shared/sheets/char_sydney.csv",
    "shared/sheets/regular_vox.csv",
    "shared/sheets/robbers_mission_gen.csv",
    "shared/slots.csv",
    "shared/transcripts.csv",
    "shared/source_transcripts.csv",
}


def _ledger_takes(bank: str) -> tuple[list[str], list[dict[str, str]]]:
    """The retired takes table for `bank`, projected off the ledger (D151).

    `packs/` is gone; the takes-table columns still exist as the ledger's take-level columns,
    and every invariant the old file was checked for holds of this projection.
    """
    from vo import ledger as ledger_mod

    ledger_path = VOX / ("big_table_%s.csv" % HEISTER_OF_BANK[bank])
    rows = ledger_mod.as_takes_table(ledger_mod.read_ledger(ledger_path), bank)
    fields = ledger_mod.TAKES_FIELDS[bank]
    return fields, rows


#: which ledger a bank's rows live in
HEISTER_OF_BANK = {"regular_vox": "hila", "robbers_mission_gen": "hila",
                   "char_rust": "rust", "char_rust_ids": "rust", "mission_cuts": "hila"}


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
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


def test_shared_slots_and_cuts_schema_and_fk():
    s_fields, s_rows = _read_csv(VOX / "shared/slots.csv")
    assert s_fields == takes.SLOTS_SCHEMA
    slots: dict[str, dict[str, str]] = {}
    for r in s_rows:
        slot = r["slot"]
        assert slot and slot not in slots, f"duplicate/empty slot {slot!r}"
        slots[slot] = r
        assert int(r["uses"]) >= 1
        assert r["status"] in {"kept", "removed", "replaced_tts"}, r
        if r["score"]:
            assert 0.0 <= float(r["score"]) <= 10.0
        if r["status"] == "removed":
            assert r["old_source_file"] and r["removed_reason"] and r["removed_date"], slot
            assert 0.0 <= float(r["old_t_start"]) < float(r["old_t_end"]), slot
            assert r["clip_text"] == r["old_clip_text"], slot
        else:
            assert not r["old_source_file"] and not r["removed_reason"], slot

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
        assert int(r["words"]) == len(r["cut_line"].split()), f"cuts.words drift on {line_id}"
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

    _, inventory = _read_csv(VOX / "shared/reference_audio_inventory.csv")
    rust_ids = [r["id"] for r in inventory
                if r["character"] == "Rust" and r["archive_folder"] == "char_rust"]
    assert len(rust_ids) == len(set(rust_ids)) == 1085
    assert all(i.isdigit() for i in rust_ids)

    t_fields, t_rows = _read_csv(VOX / "shared/transcripts.csv")
    assert t_fields == [
        "source_archive", "bank", "source_file", "id", "fmt", "rate_hz", "channels",
        "duration_s", "engine", "transcript", "note",
    ]
    assert len(t_rows) == 4932
    expected_archives = {
        "LAWSON VOICE (PAYDAY 2).7z": "references/voice/LAWSON VOICE (PAYDAY 2).7z",
        "Mira 2026.12.05.7z.001": "references/voice/Mira 2026.12.05.7z.001",
        "Mira 20261205 2.7z": "references/voice/Mira 20261205 2.7z",
        "Mira 20261205 3.7z": "references/voice/Mira 20261205 3.7z",
        "Mira 2026-12-10.7z": "references/voice/Mira 2026-12-10.7z",
        "Geralt-Over-Rust VO v2.zip": "references/voice/Geralt-Over-Rust VO v2.zip",
        "Rust-20261204T164847Z-1-001.7z": "references/voice/Rust-20261204T164847Z-1-001.7z.001",
        "Hila-20261204T164856Z-1-001.7z": "references/voice/Hila-20261204T164856Z-1-001.7z.001",
        "sydney-20261204T164843Z-1-001.7z": "references/voice/sydney-20261204T164843Z-1-001.7z.001",
        "Hoxton.7z": "references/voice/Hoxton.7z.001",
        "Clover.7z": "references/voice/Clover.7z.001",
    }
    assert {r["source_archive"] for r in t_rows} == set(expected_archives)
    if (ROOT / "references/voice").is_dir():
        for arch, disk_rel in expected_archives.items():
            assert (ROOT / disk_rel).is_file(), f"transcripts.csv references missing archive {disk_rel}"
    cp437_box = set("░▒▓│┤╡╢╖╕╣║╗╝╜╛┐└┴┬├─┼╞╟╚╔╩╦╠═╬╧╨╤╥╙╘╒╓╫╪┘┌█▄▌▐▀")
    for r in t_rows:
        assert r["fmt"] in {"adpcm", "mp3", "ogg", "pcm", "vorbis"}
        assert r["engine"].startswith("faster-whisper small"), (
            f"legacy/non-Whisper engine in transcripts.csv: {r['source_archive']} -> {r['engine']!r}"
        )
        assert not (set(r["source_file"]) & cp437_box), (
            f"CP866/CP437 mojibake in transcripts.csv source_file: {r['source_file']!r}"
        )
        if r["duration_s"]:
            assert float(r["duration_s"]) >= 0.0


def test_pack_hila_miranda_tables_and_fks():
    _, s_rows = _read_csv(VOX / "shared/slots.csv")
    slots = {r["slot"]: r for r in s_rows}

    st_fields, st_rows = _read_csv(VOX / "shared/source_transcripts.csv")
    assert st_fields == takes.SOURCE_TRANSCRIPTS_SCHEMA
    st_by_file = {r["source_file"]: r for r in st_rows}
    assert len(st_by_file) == len(st_rows) == 866
    for r in st_rows:
        dur = float(r["duration_s"])
        assert dur > 0.0, r["source_file"]
        n_ph = int(r["n_phrases"])
        ph = takes.parse_splits(r["phrases"])
        assert n_ph >= 1 and len(ph) == n_ph, r["source_file"]
        assert all(0.0 <= a < b for a, b in ph), r["source_file"]
        assert ph == sorted(ph), r["source_file"]
        assert r["changed"] in BOOLS
        assert (r["whisper_transcript"] != r["corrected_transcript"]) == (r["changed"] == "true"), r["source_file"]

    tk_fields, tk_rows = _ledger_takes("regular_vox")
    assert tk_fields == takes.CORE_SCHEMA
    tk_keys: set[tuple[str, str]] = set()
    t1_by_slot: dict[str, dict[str, str]] = {}
    for r in tk_rows:
        key = (r["slot"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        if r["take_index"] == "1":
            t1_by_slot[r["slot"]] = r
        assert r["slot"] in slots, f"hila take FK missing slot {r['slot']!r}"
        assert slots[r["slot"]]["status"] != "removed", f"take targets removed slot {r['slot']!r}"
        assert r["cut_line"] == slots[r["slot"]]["cut_line"], (
            f"hila takes.csv cut_line drift on {r['slot']}#{r['take_index']}: "
            f"{r['cut_line']!r} != {slots[r['slot']]['cut_line']!r}"
        )
        if r["source_file"].endswith(".ogg"):
            assert r["source_file"] in st_by_file, r["source_file"]
        if r["splits"]:
            assert not r["t_start"] and not r["t_end"]
            assert len(takes.parse_splits(r["splits"])) >= 2
        else:
            assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"hila:{r['slot']}#{r['take_index']}")

    for slot, s_row in slots.items():
        if s_row["status"] != "removed":
            assert slot in t1_by_slot, f"active slot {slot} has no take 1"
            assert s_row["clip_text"] == t1_by_slot[slot]["clip_text"], f"slots.clip_text drift on {slot}"

    # Pure Mira MP3 pack (D138): 0 active ME2 OGGs in regular_vox or mission takes
    assert all(r["source_file"].endswith(".mp3") for r in tk_rows)

    # robbers_mission_gen tables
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
    _, reg_cuts = _read_csv(VOX / "shared/cuts.csv")
    reg_ids = {r["id"] for r in reg_cuts}
    mc_ids: set[str] = set()
    for r in mc_rows:
        assert r["id"].isdigit() and r["id"] not in mc_ids and r["id"] not in reg_ids, r["id"]
        mc_ids.add(r["id"])
        assert r["left_vanilla"] in BOOLS
        if r["left_vanilla"] == "false":
            assert r["slot"] in mk_slots or r["slot"] in t1_by_slot, r["slot"]
            expected_cut = next(iter(mk_cut_lines[r["slot"]])) if r["slot"] in mk_slots else slots[r["slot"]]["cut_line"]
            assert r["cut_line"] == expected_cut, f"mission_cuts.csv cut_line drift on {r['id']} ({r['slot']})"
        else:
            assert r["vanilla_reason"], r["id"]
    assert sum(1 for r in mc_rows if r["left_vanilla"] == "false") == 202
    assert sum(1 for r in mc_rows if r["left_vanilla"] == "true") == 0


def test_pack_rust_geralt_tables_and_fks():
    _, s_rows = _read_csv(VOX / "shared/slots.csv")
    slots = {r["slot"]: r for r in s_rows}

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
            assert r["slot"] in slots, f"geralt take FK missing slot {r['slot']!r}"
            assert r["cut_line"] == slots[r["slot"]]["cut_line"], (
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
    _, inventory = _read_csv(VOX / "shared/reference_audio_inventory.csv")
    ded_ids = {r["id"] for r in inventory
               if r["character"] == "Rust" and r["archive_folder"] == "char_rust"}
    assert len(id_rows) == 1085
    mapped_ids = [r["id"] for r in id_rows]
    assert len(mapped_ids) == len(set(mapped_ids)) == 1085
    assert set(mapped_ids) == ded_ids
    for r in id_rows:
        assert r["slot"] in slots, f"char_rust_ids FK missing slot {r['slot']!r}"
        assert r["named_by"] in {"whisper-small-semantic", "whisper-small-manual"}, r


def test_reference_audio_inventory_keys():
    fields, rows = _read_csv(VOX / "shared/reference_audio_inventory.csv")
    assert fields == ["character", "archive", "archive_folder", "id", "member_path", "uncompressed_bytes"]
    keys = [(r["character"], r["archive"], r["archive_folder"], r["id"]) for r in rows]
    assert len(keys) == len(set(keys)) == 4492
    assert all(r["id"].isdigit() and int(r["uncompressed_bytes"]) > 0 for r in rows)
    assert Counter(r["character"] for r in rows) == {
        "Rust": 1315, "Sydney": 1310, "Hila": 1089, "Hoxton": 472, "Clover": 306,
    }
    _, transcripts = _read_csv(VOX / "shared/transcripts.csv")
    indexed = {(r["archive"], r["archive_folder"], r["id"]): r for r in rows}
    for character, archive in (("Hoxton", "Hoxton.7z"), ("Clover", "Clover.7z")):
        drafts = [r for r in transcripts if r["source_archive"] == archive]
        assert len(drafts) == {"Hoxton": 472, "Clover": 306}[character]
        for r in drafts:
            key = (archive, r["bank"], r["id"])
            assert key in indexed and indexed[key]["member_path"] == r["source_file"]
            assert r["engine"].startswith("faster-whisper small")
            assert r["transcript"].strip(), key



def test_pruned_sheets_keep_only_active_heisters():
    kept = {"hoxton", "hila", "rust", "sydney", "syndey", "clover"}
    _, reg = _read_csv(VOX / "shared/sheets/regular_vox.csv")
    assert {r["who"].strip().lower() for r in reg} == {"hoxton", "clover"}
    _, rob = _read_csv(VOX / "shared/sheets/robbers_mission_gen.csv")
    assert {r["who"].strip().lower() for r in rob if r["who"].strip()} <= kept
    _, syd = _read_csv(VOX / "shared/sheets/char_sydney.csv")
    assert {r["who"].strip().lower() for r in syd} == {"sydney"}
