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
    """Hila's regular_vox: one pool per event claim (+ the blank-event key), FK'd from per-id rows."""
    regular = _ledger_rows("hila")
    regular_ids = [r for r in regular if r["bank"] == "regular_vox" and r["kind"] == "id"]
    pools: dict[str, set[str]] = {}
    for r in regular_ids:
        pools.setdefault(ledger_mod.pool_key(r), set()).add(r["cut_line"])
    assert len(pools) == 163  # every kept id row carries an event claim (D184)
    for pk, cuts in pools.items():
        assert pk or cuts, pk

    for r in regular_ids:
        line_id = r["stream_id"]
        assert line_id.isdigit(), line_id
        pk = ledger_mod.pool_key(r)
        assert pk in pools, f"cuts FK missing pool {pk!r}"
        assert r["cut_line"] in pools[pk], (
            f"cut_line drift on {line_id}: {r['cut_line']!r}")
    # one row per event (D184): a multi-event id legitimately repeats across rows
    ids_seen = {r["stream_id"] for r in regular_ids}
    assert 0 < len(ids_seen) < len(regular_ids)


def test_archive_provenance_is_carried_on_every_row():
    """Audio provenance: archive/folder ref and format/source checks across all rows.

    Row counts are the one-row-per-event table's (D184); the archive-backed ids
    behind them stay 306/456/1,089/1,315/1,310 distinct (see the provenance-keys test).
    """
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
        "Hoxton.7z": 528,
        "Hila.7z": 2136,
        "references/voice/Miranda": 71,
        "Rust.7z": 2310,
        "references/voice/Geralt": 317,
        "Sydney.7z": 1310,
        "references/voice/Arivus": 2141,
    }


def test_pack_hila_miranda_tables_and_fks():
    """Hila's take pools and mission ids stay FK-consistent (the takes table is
    derived at read time from the one-row-per-event voice table, D184)."""
    rows = _ledger_rows("hila")
    regular_ids = [r for r in rows if r["bank"] == "regular_vox" and r["kind"] == "id"]
    pools: dict[str, set[str]] = {}
    for r in regular_ids:
        pools.setdefault(ledger_mod.pool_key(r), set()).add(r["cut_line"])

    regular_rows = [r for r in rows if r["bank"] == "regular_vox"]
    takes_by_pool = ledger_mod.pools(regular_rows)
    t1_by_pool: dict[str, dict[str, str]] = {}
    for pk, tks in takes_by_pool.items():
        assert pk in pools, f"hila take FK missing pool {pk!r}"
        for t in tks:
            assert t["cut_line"] in pools[pk], (
                f"hila takes cut_line drift on {pk}#{t['take_index']}")
            assert t["source_file"].endswith(".mp3"), t
            assert t["whisper_transcript"], t
            assert float(t["duration_s"]) > 0.0, t
            if not t["splits"]:
                assert 0.0 <= float(t["t_start"]) < float(t["t_end"]), t
        if tks:
            t1_by_pool[pk] = tks[0]
    for pk in pools:
        if pk:
            assert pk in t1_by_pool, f"active pool {pk} has no take 1"

    mission_rows = [r for r in rows if r["bank"] == "robbers_mission_gen"]
    mk = ledger_mod.pools(mission_rows)
    mk_rows = [t for tks in mk.values() for t in tks]
    assert len(mk_rows) == 111
    assert all(t["source_file"].endswith(".mp3") for t in mk_rows)
    mk_keys: set[tuple[str, str]] = set()
    mk_cut_lines: dict[str, set[str]] = {}
    for t in mk_rows:
        key = (t["pool_key"], t["take_index"])
        assert key not in mk_keys, key
        mk_keys.add(key)
        mk_cut_lines.setdefault(t["pool_key"], set()).add(t["cut_line"])
        assert t["source_file"].rsplit(".", 2)[0] in MISSION_SLUGS, t["source_file"]
        assert 0.0 <= float(t["t_start"]) < float(t["t_end"])
        # Mission id rows assert clip + event but omit the Whisper audit columns;
        # slot inventory rows carry them. The pool takes prefer rows that do.
        if t["whisper_transcript"]:
            assert float(t["duration_s"]) > 0.0, f"hila_mission:{t['pool_key']}#{t['take_index']}"
    assert len(mk) == 62
    # Event pools may span several legacy cut lines; FK is by event, not by line.

    mission_ids = [r for r in rows if r["bank"] == "robbers_mission_gen" and r["kind"] == "id"]
    assert len(mission_ids) == 205
    reg_ids = {r["stream_id"] for r in regular_ids}
    mc_ids: set[str] = set()
    for r in mission_ids:
        assert r["stream_id"].isdigit() and r["stream_id"] not in mc_ids \
            and r["stream_id"] not in reg_ids, r["stream_id"]
        mc_ids.add(r["stream_id"])
        pk = ledger_mod.pool_key(r)
        assert not pk or pk in mk or pk in takes_by_pool, pk
        if pk:
            allowed_cuts = mk_cut_lines.get(pk, set()) | pools.get(pk, set())
            assert r["cut_line"] in allowed_cuts, (
                f"mission id cut_line drift on {r['stream_id']} ({pk})")


def test_pack_rust_geralt_tables_and_fks():
    """Geralt's BeardLib takes and char_rust ids stay FK-consistent (the takes
    projection derives at read time from the one-row-per-event voice table, D184)."""
    rows = _ledger_rows("rust")
    ids = [r for r in rows if r["kind"] == "id"]
    clips = [r for r in rows if r["kind"] in ("slot", "callout")]
    slot_cuts: dict[str, set[str]] = {}
    for r in clips:
        if r["kind"] == "slot" and ledger_mod.pool_key(r):
            slot_cuts.setdefault(ledger_mod.pool_key(r), set()).add(r["cut_line"])

    takes_by_pool = ledger_mod.pools(clips)
    names = ledger_mod.beardlib_names(clips)
    sound_ids = [sid for sid, _ogg, _pos in names.values()]
    ogg_names = [ogg for _sid, ogg, _pos in names.values()]
    assert len(sound_ids) == len(set(sound_ids))
    assert len(ogg_names) == len(set(ogg_names))
    for pk, tks in takes_by_pool.items():
        for t in tks:
            key = (pk, t["take_index"])
            if pk in slot_cuts:
                assert t["cut_line"] in slot_cuts[pk], (
                    f"geralt takes cut_line drift on {key}")
            assert t["clip_text"].strip(), f"geralt clip_text empty on {key}"
            assert 0.0 <= float(t["t_start"]) < float(t["t_end"]) or t["splits"], t
            assert float(t["duration_s"]) > 0.0, f"geralt:{pk}#{t['take_index']}"
            assert t["whisper_transcript"], f"geralt:{pk}#{t['take_index']}"

    merged = ledger_mod.merge_id_rows(
        [r for r in rows if r["kind"] == "id" and r["bank"] == "char_rust"], "char_rust")
    id_rows = [r for (_bank, _sid), r in merged.items()]
    assert len(id_rows) == 1090
    id_pools = {ledger_mod.pool_key(r) for r in ids if ledger_mod.pool_key(r)}
    # D179: the ids with no group/cut/event answer nothing of ours — vanilla audio, no take
    unmapped = [r for r in id_rows if not ledger_mod.pool_key(r)]
    assert len(unmapped) == 3
    assert {r["state"] for r in ids
            if r["bank"] == "char_rust" and not ledger_mod.pool_key(r)} \
        == {"mapped, no take (vanilla audio)"}
    for r in id_rows:
        for ev in ledger_mod.event_set(r["event_ids"]):
            assert ev in id_pools, f"char_rust_ids FK missing pool {ev!r}"
        assert r["stream_id"].isdigit(), r


def test_ledger_provenance_keys_agree_across_the_tables():
    """Each heister's inventory: 4,476 distinct archive-backed ids across the five heisters, 1,315 Rust."""
    pcm_counts: Counter[str] = Counter()
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        seen: set[str] = set()
        for r in _ledger_rows(name):
            if not r["ref"] or not r["ref"].endswith(".7z"):
                continue
            seen.add(r["stream_id"])
        pcm_counts[name] = len(seen)
    assert sum(pcm_counts.values()) == 4476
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
