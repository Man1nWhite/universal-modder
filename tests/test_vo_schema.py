"""Schema, hygiene, type, and relational foreign-key invariants for `voice_lines_vox/`.

Every CSV under `voice_lines_vox/` must follow one plain-text relational contract:
UTF-8 without BOM, LF (`\\n`) line endings only, pure RFC 4180 headers, explicit
`true`/`false` booleans, standardized column names, and strict primary/foreign keys.

The `shared/` tables are gone — the five ledgers (`big_table_<heister>.csv`) carry the
same data, and these tests pin what used to be checked there: the per-slot record, the
per-id sheet record and the audio provenance all live on the ledger, one row each.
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
from vo.ledger import ENGINES  # noqa: E402
from vo.ledger import VALID_VERDICTS as VERDICTS  # noqa: E402

BOOLS = {"true", "false"}

EXPECTED_CSVS = {
    # the per-id ledger, one file per kept heister (the combined ledger is retired)
    "big_table_clover.csv",
    "big_table_hila.csv",
    "big_table_hoxton.csv",
    "big_table_rust.csv",
    "big_table_sydney.csv",
    # the per-slot reading of every take against its event (D147), generated not hand-edited
    "intent_audit.csv",
}

#: which ledger a bank's rows live in
HEISTER_OF_BANK = {"regular_vox": "hila", "robbers_mission_gen": "hila",
                   "char_rust": "rust", "char_rust_ids": "rust", "mission_cuts": "hila"}


def _ledger_rows(name: str) -> list[dict[str, str]]:
    return _read_csv(VOX / f"big_table_{name}.csv")[1]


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
    """The shared-slot record: 85 slots, one per ledger row, FK'd from the per-id rows."""
    regular = _ledger_rows("hila")
    regular_ids = [r for r in regular if r["bank"] == "regular_vox" and r["kind"] == "id"]
    slots: dict[str, dict[str, str]] = {}
    for r in regular_ids:
        slots.setdefault(r["category"], r)
    assert len(slots) == 85
    for slot, r in slots.items():
        assert r["slot_event_ids"] or slot in ("cop.drop", "civ.nophone"), slot
        assert int(r["uses"]) >= 1, slot
        assert r["status"] in {"kept", "replaced_tts"}, r
        if r["score"]:
            assert 0.0 <= float(r["score"]) <= 10.0, slot

    # the per-id (cuts) FK: every regular_vox row names a slot in the shared table
    ids_seen: set[str] = set()
    slot_counts: Counter[str] = Counter()
    for r in regular_ids:
        line_id = r["stream_id"]
        assert line_id.isdigit() and line_id not in ids_seen, line_id
        ids_seen.add(line_id)
        if r["sheet_id"]:
            assert r["sheet_id"].isdigit()
        assert r["category"] in slots, f"cuts FK missing slot {r['category']!r}"
        slot_counts[r["category"]] += 1
        assert int(r["words"]) == len(r["cut_line"].split()), f"cuts.words drift on {line_id}"
        assert 0.0 <= float(r["overlap_with_original"]) <= 1.0
        assert r["vorbis"] in BOOLS
        assert r["left_vanilla"] in BOOLS
        assert r["cut_line"] == slots[r["category"]]["cut_line"], (
            f"cuts.cut_line drift on {line_id}: {r['cut_line']!r}")
        assert r["slot_clip_text"] == slots[r["category"]]["slot_clip_text"], (
            f"cuts.slot_clip_text drift on {line_id}: {r['slot_clip_text']!r}")

    for slot, r in slots.items():
        assert int(r["uses"]) == slot_counts[slot], f"slots.uses drift on {slot}"


def test_archive_provenance_is_carried_on_every_row():
    """Audio provenance: archive, member, size, rate, engine — one ledger row, one provenance set.

    The old `reference_audio_inventory.csv`/`transcripts.csv` carried this per table; the ledger
    carries it per row, so the check is internal consistency. The PCM rows (the original 4,492
    inventory rows) must all have uncompressed bytes > 0; the take rows (Mira/Geralt Oggs)
    carry neither (an mp3 has no uncompressed size).
    """
    archive_counts: Counter[str] = Counter()
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        with open(VOX / f"big_table_{name}.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if not r["archive"]:
                    continue
                archive_counts[r["archive"]] += 1
                if r["fmt"] == "pcm":
                    assert r["member_path"], f"{name}:{r['stream_id']} archive row names no member"
                assert r["engine"] in ENGINES, r["engine"]
                if r["fmt"]:
                    # an inventory row: the extracted audio file itself
                    assert r["fmt"] in {"pcm", "mp3"}, r["fmt"]
                    assert int(r["rate_hz"]) > 0 and r["channels"] == "1", r
                    if r["fmt"] == "pcm":
                        assert int(r["uncompressed_bytes"]) > 0, r["stream_id"]
                        assert float(r["audio_duration_s"]) > 0.0, r["stream_id"]
                else:
                    # a BeardLib clip row: its provenance is the source mp3 it takes from
                    assert r["mp3"], r["stream_id"]
                assert r["transcript_bank"], r["stream_id"]
    # the take archives were unpacked into one folder per character (2026-12-13), so the
    # take rows cite `references/voice/<Char>`; the reference split archives stay as-is
    assert archive_counts == {
        "Clover.7z": 306,
        "Hoxton.7z": 472,
        "Hila-20261204T164856Z-1-001.7z": 1089,
        "references/voice/Miranda": 67,
        "Rust-20261204T164847Z-1-001.7z": 1315,
        "references/voice/Geralt": 198,
        "sydney-20261204T164843Z-1-001.7z": 1310,
        "references/voice/Arivus": 186,
    }


def _assert_core_takes(rows: list[dict[str, str]], label: str) -> None:
    tk_keys: set[tuple[str, str]] = set()
    t1_by_slot: dict[str, dict[str, str]] = {}
    for r in rows:
        key = (r["slot"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        if r["take_index"] == "1":
            t1_by_slot[r["slot"]] = r
        assert r["cut_line"].strip(), key
        if r["splits"]:
            assert not r["t_start"] and not r["t_end"]
            assert len(takes.parse_splits(r["splits"])) >= 2
        else:
            assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"{label}:{r['slot']}#{r['take_index']}")
    return t1_by_slot


def test_pack_hila_miranda_tables_and_fks():
    rows = _ledger_rows("hila")
    regular_ids = [r for r in rows if r["bank"] == "regular_vox" and r["kind"] == "id"]
    shared = {r["category"]: r for r in regular_ids}
    slots = {slot: shared[slot] for slot in shared}

    tk_fields, tk_rows = _ledger_takes("regular_vox")
    assert tk_fields == takes.CORE_SCHEMA
    t1_by_slot = _assert_core_takes(tk_rows, "hila")
    for r in tk_rows:
        assert r["slot"] in slots, f"hila take FK missing slot {r['slot']!r}"
        assert slots[r["slot"]]["status"] != "removed", f"take targets removed slot {r['slot']!r}"
        assert r["cut_line"] == slots[r["slot"]]["cut_line"], (
            f"hila takes.csv cut_line drift on {r['slot']}#{r['take_index']}: "
            f"{r['cut_line']!r} != {slots[r['slot']]['cut_line']!r}"
        )
    for slot, s_row in slots.items():
        assert slot in t1_by_slot, f"active slot {slot} has no take 1"
        assert s_row["slot_clip_text"] == t1_by_slot[slot]["clip_text"], f"slots.clip_text drift on {slot}"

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
    # the 202 shipped mission ids — the 2 kind=sheet rows ship nothing and are
    # left out of the projection (they stay in the ledger as review-flagged rows)
    assert len(mc_rows) == 202
    reg_ids = {r["stream_id"] for r in regular_ids}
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
    rows = _ledger_rows("rust")
    ids = [r for r in rows if r["kind"] == "id"]
    clips = [r for r in rows if r["kind"] in ("slot", "callout")]
    # the slot's canonical line lives on its clip row (the id row carries no line)
    shared_slots = {r["category"]: r for r in clips if r["kind"] == "slot" and r["category"]}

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
            assert r["cut_line"] == shared_slots[r["slot"]]["cut_line"], (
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
    # every Rust id with a shared slot is in the slot FK set, and each row's naming agrees
    mapped_ids = [r["id"] for r in id_rows]
    assert len(id_rows) == 1085
    assert len(mapped_ids) == len(set(mapped_ids)) == 1085
    for r in id_rows:
        assert r["slot"] in {id_row["category"] for id_row in ids if id_row["category"]}, (
            f"char_rust_ids FK missing slot {r['slot']!r}")
        assert r["named_by"] in {"whisper-small-semantic", "whisper-small-manual"}, r


def test_ledger_provenance_keys_agree_across_the_tables():
    """Each heister's inventory rows: 4,492 PCM rows across the five ledgers, 1,085 Rust."""
    pcm_counts: Counter[str] = Counter()
    total = 0
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        rows = _ledger_rows(name)
        for r in rows:
            if not r["archive"]:
                continue
            if r["fmt"] != "pcm":
                continue
            total += 1
            pcm_counts[name] += 1
    assert total == 4492
    assert pcm_counts == {"clover": 306, "hoxton": 472, "hila": 1089, "rust": 1315, "sydney": 1310}
    # a PCM row carries an id (the ledger row type), not a blank stream_id, and a real member path
    rust = [r for r in _ledger_rows("rust") if r["fmt"] == "pcm"]
    assert all(r["stream_id"].isdigit() for r in rust)
    assert all(r["member_path"] for r in rust)
    assert len({r["archive"] for r in rust}) == 1


def test_pruned_sheets_keep_only_active_heisters():
    """The sheets fold into the ledgers, so no sheet csv is left; the kind=sheet rows
    carry the community line and the note, never a category that would shadow the one
    the per-id record already holds."""
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        for r in _ledger_rows(name):
            if r["kind"] == "sheet":
                assert r["bank"] in ("regular_vox", "robbers_mission_gen"), r
                assert r["heister"].lower() == name, r
                assert r["sheet_needs_review"] in BOOLS, r
                assert r["community_line"].strip(), r
                assert r["state"] == "", r
                assert not r["category"] and not r["intent"], r
                assert not r["take_index"] and not r["source_file"] and not r["archive"], r
                assert not r["sheet_id"] and not r["slot_clip_text"], r


def test_all_ledgers_pass_row_level_validation():
    """The central ledger validator (tools/vo/ledger.py --check) must pass on every ledger."""
    from vo.ledger import validate_all

    problems = validate_all(VOX)
    assert problems == {}, problems
