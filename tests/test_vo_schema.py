"""Schema, hygiene, type, and relational foreign-key invariants for `voice_lines_vox/`.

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

from vo import ledger as ledger_mod  # noqa: E402
from vo import takes  # noqa: E402

BOOLS = {"true", "false"}

EXPECTED_CSVS = {
    "voices.csv",
    "intent_audit.csv",
}

#: the take-file slugs of the `robbers_mission_gen` batch (D181 names, one per recorded
#: line): a mission-bank take is a recording of exactly these lines — a source outside the
#: set is contamination from another batch's session.
MISSION_SLUGS = frozenset({
    "bain", "chopper", "computers-done", "copy-that", "cover-your-ears", "done", "down",
    "down-now", "escape-is-here", "excellent-work", "got-it",
    "focus-on-the-objective", "found-a-crowbar", "found-another-one", "found-it",
    "get-it-open", "get-the-keycard", "give-me-a-shout-if-you-need-me", "got-one",
    "got-the-keycard", "grab-everything-you-can", "i-dont-like-this", "im-on-it",
    "its-here", "its-open-move-in", "its-stuck-somethings-wrong", "keep-looking",
    "keycard-worked",
    "listen-up-this-is-a-robbery-well-harm-no-one-were-after-the-banks-money-not-yours-"
    "your-money-is-insured-by-the-federal-government-youre-not-gonna-lose-a-dime-you-hear-"
    "dont-try-to-be-a-hero",
    "move-the-loot", "murkies-everywhere", "next-objective-move", "nicely-done",
    "on-to-the-next-one", "one-more", "open-the-door", "our-rides-here", "search-the-area",
    "shit", "so-is-this-enough",
    "stop-them-theyre-taking-our-loot", "swat-van", "take-him-down", "target-spotted",
    "thats-all-of-it", "thats-it-lets-clear-them-out", "thats-one-bag", "the-drills-done",
    "there-it-is", "theyre-in-the-vents", "this-doesnt-look-good", "this-is-the-place",
    "we-got-everything", "were-done-here", "were-in",
    "were-through-the-wall", "what-now", "whats-that-smell", "whats-up",
    "wheres-the-bank-manager", "why-am-i-doing-this", "you-go-ahead-ill-keep-watch",
})


def _ledger_rows(name: str) -> list[dict[str, str]]:
    """One heister's rows of the one voice table (`name` is case-insensitive)."""
    return [r for r in _read_csv(VOX / "voices.csv")[1] if r["heister"].casefold() == name.casefold()]


def _ledger_takes(bank: str) -> tuple[list[str], list[dict[str, str]]]:
    """The projected takes table for `bank`, derived from `voices.csv`."""
    rows = ledger_mod.as_takes_table(ledger_mod.read_ledger(VOX / "voices.csv"), bank)
    fields = ledger_mod.TAKES_FIELDS[bank]
    return fields, rows


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    return fields, rows


def _assert_whisper_columns(row: dict[str, str], label: str) -> None:
    assert float(row["duration_s"]) > 0.0, label
    assert row["whisper_transcript"], label
    assert float(row["avg_logprob"]) <= 0.0, label
    assert 0.0 <= float(row["no_speech_prob"]) <= 1.0, label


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


def test_shared_pools_and_cuts_schema_and_fk():
    """Hila's regular_vox: 125 event pools (+ blank-event ids), FK'd from per-id rows."""
    regular = _ledger_rows("hila")
    regular_ids = [r for r in regular if r["bank"] == "regular_vox" and r["kind"] == "id"]
    pools: dict[str, set[str]] = {}
    for r in regular_ids:
        pools.setdefault(ledger_mod.pool_key(r), set()).add(r["cut_line"])
    assert len(pools) == 126  # 125 event sets + the blank-event key
    for pk, cuts in pools.items():
        assert pk or cuts, pk

    ids_seen: set[str] = set()
    for r in regular_ids:
        line_id = r["stream_id"]
        assert line_id.isdigit() and line_id not in ids_seen, line_id
        ids_seen.add(line_id)
        pk = ledger_mod.pool_key(r)
        assert pk in pools, f"cuts FK missing pool {pk!r}"
        assert r["cut_line"] in pools[pk], (
            f"cut_line drift on {line_id}: {r['cut_line']!r}")


def test_archive_provenance_is_carried_on_every_row():
    """Audio provenance: archive/folder ref and format/source checks across all rows."""
    archive_counts: Counter[str] = Counter()
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        for r in _ledger_rows(name):
            if not r["ref"]:
                continue
            archive_counts[r["ref"]] += 1
            if r["ref"].endswith(".7z"):
                assert float(r["audio_duration_s"]) > 0.0, r["stream_id"]
            else:
                assert r["source_file"], r["stream_id"]
    assert archive_counts == {
        "Clover.7z": 306,
        "Hoxton.7z": 456,
        "Hila.7z": 1089,
        "references/voice/Miranda": 71,
        "Rust.7z": 1315,
        "references/voice/Geralt": 201,
        "Sydney.7z": 1310,
        "references/voice/Arivus": 897,
    }


def _assert_core_takes(rows: list[dict[str, str]], label: str) -> dict[str, dict[str, str]]:
    tk_keys: set[tuple[str, str]] = set()
    t1_by_pool: dict[str, dict[str, str]] = {}
    for r in rows:
        key = (r["pool_key"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        if r["take_index"] == "1":
            t1_by_pool[r["pool_key"]] = r
        assert r["cut_line"].strip(), key
        if r["splits"]:
            assert not r["t_start"] and not r["t_end"]
            assert len(takes.parse_splits(r["splits"])) >= 2
        else:
            assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"{label}:{r['pool_key']}#{r['take_index']}")
    return t1_by_pool


def test_pack_hila_miranda_tables_and_fks():
    rows = _ledger_rows("hila")
    regular_ids = [r for r in rows if r["bank"] == "regular_vox" and r["kind"] == "id"]
    pools: dict[str, set[str]] = {}
    for r in regular_ids:
        pools.setdefault(ledger_mod.pool_key(r), set()).add(r["cut_line"])

    tk_fields, tk_rows = _ledger_takes("regular_vox")
    assert tk_fields == takes.CORE_SCHEMA
    t1_by_pool = _assert_core_takes(tk_rows, "hila")
    for r in tk_rows:
        assert r["pool_key"] in pools, f"hila take FK missing pool {r['pool_key']!r}"
        assert r["cut_line"] in pools[r["pool_key"]], (
            f"hila takes cut_line drift on {r['pool_key']}#{r['take_index']}"
        )
    for pk in pools:
        if pk:
            assert pk in t1_by_pool, f"active pool {pk} has no take 1"

    assert all(r["source_file"].endswith(".mp3") for r in tk_rows)

    mk_fields, mk_rows = _ledger_takes("robbers_mission_gen")
    assert mk_fields == takes.CORE_SCHEMA
    assert len(mk_rows) == 110
    assert all(r["source_file"].endswith(".mp3") for r in mk_rows)
    mk_keys: set[tuple[str, str]] = set()
    mk_pools: set[str] = set()
    mk_cut_lines: dict[str, set[str]] = {}
    for r in mk_rows:
        key = (r["pool_key"], r["take_index"])
        assert key not in mk_keys, key
        mk_keys.add(key)
        mk_pools.add(r["pool_key"])
        mk_cut_lines.setdefault(r["pool_key"], set()).add(r["cut_line"])
        assert r["source_file"].rsplit(".", 2)[0] in MISSION_SLUGS, r["source_file"]
        assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        # Mission id rows assert clip + event but omit the Whisper audit columns;
        # slot inventory rows carry them. The projection prefers rows that do.
        if r["whisper_transcript"]:
            assert float(r["duration_s"]) > 0.0, f"hila_mission:{r['pool_key']}#{r['take_index']}"
    assert len(mk_pools) == 62
    # Event pools may span several legacy cut lines; FK is by event, not by line.

    mc_fields, mc_rows = _ledger_takes("mission_cuts")
    assert mc_fields == ["id", "hila_speech", "pool_key", "cut_line"]
    assert len(mc_rows) == 205
    reg_ids = {r["stream_id"] for r in regular_ids}
    mc_ids: set[str] = set()
    for r in mc_rows:
        assert r["id"].isdigit() and r["id"] not in mc_ids and r["id"] not in reg_ids, r["id"]
        mc_ids.add(r["id"])
        assert not r["pool_key"] or r["pool_key"] in mk_pools or r["pool_key"] in t1_by_pool, r["pool_key"]
        if r["pool_key"]:
            allowed_cuts = mk_cut_lines.get(r["pool_key"], set()) | pools.get(r["pool_key"], set())
            assert r["cut_line"] in allowed_cuts, f"mission_cuts cut_line drift on {r['id']} ({r['pool_key']})"


def test_pack_rust_geralt_tables_and_fks():
    rows = _ledger_rows("rust")
    ids = [r for r in rows if r["kind"] == "id"]
    clips = [r for r in rows if r["kind"] in ("slot", "callout")]
    shared_pools = {ledger_mod.event_key(r): r for r in clips
                    if r["kind"] == "slot" and r["group_id"] and ledger_mod.event_key(r)}

    tk_fields, tk_rows = _ledger_takes("char_rust")
    assert tk_fields == takes.BEARDLIB_SCHEMA
    tk_keys: set[tuple[str, str]] = set()
    sound_ids: set[str] = set()
    ogg_names: set[str] = set()
    for r in tk_rows:
        key = (r["pool_key"], r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        assert r["kind"] in {"slot", "callout"}
        if r["kind"] == "slot":
            assert r["pool_key"] in shared_pools, f"geralt take FK missing pool {r['pool_key']!r}"
            assert r["cut_line"] == shared_pools[r["pool_key"]]["cut_line"], (
                f"geralt takes cut_line drift on {r['pool_key']}#{r['take_index']}"
            )
        assert r["clip_text"].strip(), f"geralt clip_text empty on {key}"
        assert r["sound_id"] not in sound_ids
        assert r["ogg_name"] not in ogg_names
        sound_ids.add(r["sound_id"])
        ogg_names.add(r["ogg_name"])
        assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"geralt:{r['pool_key']}#{r['take_index']}")

    id_fields, id_rows = _ledger_takes("char_rust_ids")
    assert id_fields == ["pool_key", "id"]
    mapped_ids = [r["id"] for r in id_rows]
    assert len(id_rows) == 1090
    assert len(mapped_ids) == len(set(mapped_ids)) == 1090
    id_pools = {ledger_mod.pool_key(id_row) for id_row in ids if ledger_mod.pool_key(id_row)}
    # D179: the ids with no group/cut/event answer nothing of ours — vanilla audio, no take
    unmapped = [r for r in id_rows if not r["pool_key"]]
    assert len(unmapped) == 15
    assert {r["state"] for r in ids
            if r["bank"] == "char_rust" and not ledger_mod.pool_key(r)} \
        == {"mapped, no take (vanilla audio)"}
    for r in id_rows:
        if r["pool_key"]:
            assert r["pool_key"] in id_pools, f"char_rust_ids FK missing pool {r['pool_key']!r}"
        assert r["id"].isdigit(), r


def test_ledger_provenance_keys_agree_across_the_tables():
    """Each heister's inventory rows: 4,476 PCM rows across the five heisters, 1,085 Rust."""
    pcm_counts: Counter[str] = Counter()
    total = 0
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        rows = _ledger_rows(name)
        for r in rows:
            if not r["ref"] or not r["ref"].endswith(".7z"):
                continue
            total += 1
            pcm_counts[name] += 1
    assert total == 4476
    assert pcm_counts == {"clover": 306, "hoxton": 456, "hila": 1089, "rust": 1315, "sydney": 1310}
    rust = [r for r in _ledger_rows("rust") if r["ref"].endswith(".7z")]
    assert all(r["stream_id"].isdigit() for r in rust)
    assert all(
        ledger_mod.source_of(r, "references/voice/Geralt")
        == (f"references/voice/Geralt/{r['source_file']}" if r["source_file"]
            else f"{r['ref']}:{r['stream_id']}.english.wav")
        for r in rust
    )
    assert len({r["ref"] for r in rust}) == 1


def test_pruned_sheets_keep_only_active_heisters():
    """Community-sheet rows live in `references/sheets/community_inventory.csv` (Clover and Hila)."""
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        assert not [r for r in _ledger_rows(name) if r["kind"] == "sheet"], name
    side = ROOT / "references" / "sheets" / "community_inventory.csv"
    with side.open(newline="", encoding="utf-8") as f:
        side_rows = list(csv.DictReader(f))
    assert {r["heister"] for r in side_rows} == {"Clover", "Hila"}
    for r in side_rows:
        assert r["community_line"].strip(), r
        assert r["sheet_needs_review"] in BOOLS, r


def test_all_ledgers_pass_row_level_validation():
    """The central ledger validator (tools/vo/ledger.py --check) must pass."""
    from vo.ledger import validate_all

    problems = validate_all(VOX)
    assert problems == {}, problems
