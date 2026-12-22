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
    assert float(ledger_mod.duration_of(row)) > 0.0, label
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
    """Hila's regular_vox: 163 event pools (+ blank-event ids), FK'd from per-id rows.

    The table is one row per ``id x event``: an id's rows share one voice
    (state, cut, clip) and each row's cut must sit in its own event pool.
    """
    regular = _ledger_rows("hila")
    regular_ids = [r for r in regular if r["bank"] == "regular_vox" and r["kind"] == "id"]
    pools: dict[str, set[str]] = {}
    for r in regular_ids:
        pools.setdefault(ledger_mod.pool_key(r), set()).add(r["cut_line"])
    assert len(pools) == 163  # 163 event pools (the §9 fills emptied the blank key)
    for pk, cuts in pools.items():
        assert pk or cuts, pk

    by_id: dict[str, dict[str, str]] = {}
    for r in regular_ids:
        line_id = r["stream_id"]
        assert line_id.isdigit(), line_id
        first = by_id.setdefault(line_id, r)
        for col in ("state", "cut_line", "source_file", "t_start", "t_end"):
            assert r[col] == first[col], f"{line_id}: {col} drifts across the id's rows"
        pk = ledger_mod.pool_key(r)
        assert pk in pools, f"cuts FK missing pool {pk!r}"
        assert r["cut_line"] in pools[pk], (
            f"cut_line drift on {line_id}: {r['cut_line']!r}")
    assert len(by_id) == 887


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
        "Hoxton.7z": 528,
        "Hila.7z": 2136,
        "references/voice/Miranda": 71,
        "Rust.7z": 3969,
        "references/voice/Geralt": 317,
        "Sydney.7z": 1310,
        "references/voice/Arivus": 2141,
    }


def _assert_take_windows(rows: list[dict[str, str]], label: str, *,
                         whisper_audit: bool = True) -> None:
    """Every take row: a usable window, and Whisper evidence where it claims some.

    ``whisper_audit=False`` for the mission id rows: they assert clip + event
    but omit the Whisper audit columns (the slot inventory rows carry them),
    so only rows that do carry a transcript are checked.
    """
    for r in rows:
        key = (ledger_mod.pool_key(r), r["take_index"])
        assert r["cut_line"].strip(), key
        splits = r.get("splits") or ""
        if ledger_mod.parse_splits(splits):
            assert not r["t_start"] and not r["t_end"]
            assert len(ledger_mod.parse_splits(splits)) >= 2
        else:
            assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        if whisper_audit:
            _assert_whisper_columns(r, f"{label}:{key[0]}#{key[1]}")
        elif r.get("whisper_transcript"):
            assert float(ledger_mod.duration_of(r)) > 0.0, f"{label}:{key[0]}#{key[1]}"


def test_pack_hila_miranda_tables_and_fks():
    """Miranda's packs: the regular and mission pools, FK'd from the id rows."""
    rows = _ledger_rows("hila")
    regular_ids = [r for r in rows if r["bank"] == "regular_vox" and r["kind"] == "id"]
    regular_take_rows = [r for r in regular_ids if (r.get("take_index") or "").strip()]
    _assert_take_windows(regular_take_rows, "hila")

    pools = ledger_mod.pools(regular_ids)
    assert len(pools) == 163
    # every pooled take row addresses its own clip at its stored pool position,
    # and every pool carries at least one take with Whisper evidence.
    for r in regular_take_rows:
        pk = ledger_mod.pool_key(r)
        if not pk:
            continue  # event-less shipped takes carry no pool
        take = pools[pk][int(r["take_index"]) - 1]
        assert (take["source_file"], take["t_start"], take["t_end"]) == \
            (r["source_file"], r["t_start"], r["t_end"]), (
            f"hila:{pk}#{r['take_index']}")
    assert all(any(t["whisper_transcript"] for t in takes) for takes in pools.values())
    assert all(r["source_file"].endswith(".mp3") for r in regular_take_rows)

    mission_rows = [r for r in rows
                    if r["bank"] == "robbers_mission_gen" and r["kind"] == "id"]
    mission_take_rows = [r for r in mission_rows if (r.get("take_index") or "").strip()]
    _assert_take_windows(mission_take_rows, "hila_mission", whisper_audit=False)
    mission_pools = ledger_mod.pools(mission_rows)
    assert len(mission_pools) == 62
    assert sum(len(v) for v in mission_pools.values()) == 111
    for r in mission_take_rows:
        pk = ledger_mod.pool_key(r)
        if not pk:
            continue  # event-less mission takes carry no pool
        take = mission_pools[pk][int(r["take_index"]) - 1]
        assert (take["source_file"], take["t_start"], take["t_end"]) == \
            (r["source_file"], r["t_start"], r["t_end"]), (
            f"mission:{pk}#{r['take_index']}")
        assert r["source_file"].rsplit(".", 2)[0] in MISSION_SLUGS, r["source_file"]
    # mission_cuts: one record per mission id (the ids are one row each here),
    # FK'd into the mission or regular pools by event and cut.
    mc_rows = [r for r in mission_rows]
    assert len(mc_rows) == 205
    mc_ids = [r["stream_id"] for r in mc_rows]
    reg_ids = {r["stream_id"] for r in regular_ids}
    assert len(set(mc_ids)) == len(mc_ids) == 205
    assert not (set(mc_ids) & reg_ids)
    all_cuts: dict[str, set[str]] = {pk: {t["cut_line"] for t in takes}
                                     for pk, takes in pools.items()}
    for pk, takes in mission_pools.items():
        all_cuts.setdefault(pk, set()).update(t["cut_line"] for t in takes)
    for r in mc_rows:
        assert r["stream_id"].isdigit(), r["stream_id"]
        pk = ledger_mod.pool_key(r)
        if pk:
            assert pk in all_cuts, f"mission_cuts FK missing pool {pk!r}"
            assert r["cut_line"] in all_cuts[pk], (
                f"mission_cuts cut_line drift on {r['stream_id']} ({pk})")


def test_pack_rust_geralt_tables_and_fks():
    """Geralt's pack: the char_rust take rows and their BeardLib names, FK'd."""
    rows = _ledger_rows("rust")
    ids = [r for r in rows if r["kind"] == "id"]
    clips = [r for r in rows if r["kind"] in ("slot", "callout")]
    shared_pools = {ledger_mod.event_key(r): r for r in clips
                    if r["kind"] == "slot" and r["group_id"]
                    and ledger_mod.event_key(r)}

    take_rows = [r for r in clips
                 if r["bank"] == "char_rust" and (r.get("take_index") or "").strip()
                 and ledger_mod.event_key(r)]
    assert len(take_rows) == 307
    names = ledger_mod.beardlib_names(take_rows)
    tk_keys: set[tuple[str, str]] = set()
    sound_ids: set[str] = set()
    ogg_names: set[str] = set()
    for r in take_rows:
        ev = ledger_mod.event_key(r)
        key = (ev, r["take_index"])
        assert key not in tk_keys, key
        tk_keys.add(key)
        assert r["kind"] in {"slot", "callout"}
        if r["kind"] == "slot":
            assert ev in shared_pools, f"geralt take FK missing pool {ev!r}"
            assert r["cut_line"] == shared_pools[ev]["cut_line"], (
                f"geralt takes cut_line drift on {ev}#{r['take_index']}"
            )
        assert r["clip_text"].strip(), f"geralt clip_text empty on {key}"
        sound_id, ogg_name = names[(r["heister"], ev, r["take_index"].strip())]
        assert sound_id and sound_id not in sound_ids
        assert ogg_name and ogg_name not in ogg_names
        sound_ids.add(sound_id)
        ogg_names.add(ogg_name)
        assert 0.0 <= float(r["t_start"]) < float(r["t_end"])
        _assert_whisper_columns(r, f"geralt:{ev}#{r['take_index']}")

    # char_rust_ids: one record per distinct id, its events joined
    by_id: dict[str, list[dict[str, str]]] = {}
    for r in ids:
        if r["bank"] == "char_rust" and r["stream_id"]:
            by_id.setdefault(r["stream_id"], []).append(r)
    id_rows = []
    for line_id, rs in by_id.items():
        events = "|".join(dict.fromkeys(
            e for x in rs for e in (x["event_ids"] or "").split("|") if e))
        id_rows.append({"pool_key": events, "id": line_id, "rows": rs})
    assert len(id_rows) == 1090
    mapped_ids = [r["id"] for r in id_rows]
    assert len(mapped_ids) == len(set(mapped_ids)) == 1090
    id_pools = {ledger_mod.pool_key(id_row) for id_row in ids
                if ledger_mod.pool_key(id_row)}
    # D179: the ids with no group/cut/event answer nothing of ours — vanilla audio, no take
    unmapped = [r for r in id_rows if not r["pool_key"]]
    assert len(unmapped) == 3
    assert {x["state"] for r in unmapped for x in r["rows"]} \
        == {"mapped, no take (vanilla audio)"}
    for r in id_rows:
        for ev in filter(None, r["pool_key"].split("|")):
            assert ev in id_pools, (
                f"char_rust_ids FK missing pool {ev!r}")
        assert r["id"].isdigit(), r


def test_ledger_provenance_keys_agree_across_the_tables():
    """Each heister's inventory rows: 8,016 PCM rows across the five heisters, 1,090 Rust ids."""
    pcm_counts: Counter[str] = Counter()
    total = 0
    for name in ("clover", "hila", "hoxton", "rust", "sydney"):
        rows = _ledger_rows(name)
        for r in rows:
            if not r["ref"] or not r["ref"].endswith(".7z"):
                continue
            total += 1
            pcm_counts[name] += 1
    assert total == 8249
    assert pcm_counts == {"clover": 306, "hoxton": 528, "hila": 2136, "rust": 3969, "sydney": 1310}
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
