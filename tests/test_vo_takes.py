"""The takes-table contract, for every VO mod's table (D131).

A takes table starts with the same 13 columns in every mod — intent, kind, take
index, BeardLib routing, source file + trim window, wording, bark events, prefix,
note — followed by whatever the mod needs after them. A slot may carry several
takes (`take_index` 1..N, gapless, in row order); the builders cycle them for
variety. These tests read the tracked CSVs without ffmpeg or py7zr: the schema,
the counts, the windows, and each mod's joins (Hila's event table + Whisper
report, Geralt's source archive + slot picks).
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import geralt, hila, takes  # noqa: E402
from vo.mods import CONFIGS  # noqa: E402

#: a Wwise event name: lowercase, no spaces, may carry a `_sin`/`_plu`/`_any` suffix
EVENT_NAME = re.compile(r"[a-z][a-z0-9_]*")

#: per-mod takes-table facts the suite pins (rows / slots / multi-take pools)
EXPECT = {
    "hila": {"rows": 101, "slots": 61,
             "pools": {"ammo.low": 4, "call_teammate.hey_you": 6, "civ.down": 6, "curse.shit": 6,
                       "move.generic": 6, "move.go": 6, "revive.hold": 6, "tech.generic": 3,
                       "win.generic": 6}},
    "geralt": {"rows": 36, "slots": 29,
               "pools": {"civ.down": 4, "inspire.faster": 2, "mask.go": 2}},
}


def _columns_and_rows(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_every_takes_table_starts_with_the_13_shared_columns(mod):
    columns, _rows = _columns_and_rows(CONFIGS[mod].takes_csv)
    assert columns[:13] == takes.SCHEMA_13


def test_geralt_keeps_exactly_the_shared_columns():
    """Hila's table extends the schema (clip text, splits, transcripts, verdicts);
    Geralt's is exactly it, which is what the Hila schema test compares against."""
    columns, _rows = _columns_and_rows(geralt.CONFIG.takes_csv)
    assert columns == takes.SCHEMA_13


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_row_slot_and_pool_counts(mod):
    table = takes.load_takes(CONFIGS[mod].takes_csv)
    want = EXPECT[mod]
    assert len(table.rows) == want["rows"]
    assert len(table.by_slot) == want["slots"]
    assert sum(len(v) for v in table.by_slot.values()) + len(table.callouts) == want["rows"]
    pools = {slot: len(v) for slot, v in table.by_slot.items() if len(v) > 1}
    assert pools == want["pools"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_take_index_is_gapless_per_slot_in_row_order(mod):
    """`load_takes` raises on a gap, so a loaded table proves it; the take dicts
    still have to join back to their rows (source, window, wording)."""
    table = takes.load_takes(CONFIGS[mod].takes_csv)
    for row in table.rows:
        if row["kind"] != "slot":
            continue
        take = table.by_slot[row["intent_id"]][int(row["take_index"]) - 1]
        assert take["source_ogg"] == row["source_mp3"]
        assert take["t_start"] == row["t_start"] and take["t_end"] == row["t_end"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_a_take_window_is_a_positive_window(mod):
    """A take is either one window, or `splits` phrases spliced in that order.

    A spliced take leaves `t_start`/`t_end` at 0: the window is the span its
    splits cover, which is what the builders cut. Both forms have to be real.
    """
    table = takes.load_takes(CONFIGS[mod].takes_csv)
    for row in table.rows:
        slot = row["intent_id"]
        ranges = takes.parse_splits(row.get("splits") or "")
        if ranges:
            assert len(ranges) > 1, slot
            assert all(0.0 <= a < b for a, b in ranges), slot
            assert ranges == sorted(ranges), slot
            start, end = ranges[0][0], ranges[-1][1]
        else:
            start, end = float(row["t_start"]), float(row["t_end"])
            assert 0.0 <= start < end, slot
        assert 0.0 <= start < end, slot


def test_hila_rows_carry_no_beardlib_routing_and_join_the_event_table():
    """Hila's table adapts the Geralt schema without claiming a BeardLib route:
    no sound/group/ogg/prefix cells, and the event ids are the shared table's."""
    columns, rows = _columns_and_rows(hila.CONFIG.takes_csv)
    assert columns[13:] == ["clip_text", "splits", "source_whisper_transcript",
                            "source_corrected_transcript", "verification"]
    events = takes.load_slot_events()
    picks = hila.load_picks()
    assert not takes.load_takes(hila.CONFIG.takes_csv).callouts
    for row in rows:
        assert row["kind"] == "slot"
        assert row["event_ids"] == "|".join(events[row["intent_id"]])
        assert all(not row[key] for key in ("sound_id", "group_id", "ogg_name", "prefix"))
        if takes.parse_splits(row["splits"]):
            assert float(row["t_start"]) == float(row["t_end"]) == 0
        # a bark, not a speech: what is heard stays under six seconds
        heard = (sum(b - a for a, b in takes.parse_splits(row["splits"]))
                 if takes.parse_splits(row["splits"])
                 else float(row["t_end"]) - float(row["t_start"]))
        assert heard < 6.0, row["intent_id"]
    assert sum(len(v) for v in picks.values()) == len(rows)


def test_geralt_takes_cover_the_source_archive_and_agree_with_slot_picks():
    cfg = geralt.CONFIG
    table = takes.load_takes(cfg.takes_csv)
    assert len(table.rows) == 36

    import zipfile

    with zipfile.ZipFile(cfg.source_zip, "r", metadata_encoding=cfg.zip_encoding) as zf:
        archive_mp3s = set(zf.namelist())
    assert len(archive_mp3s) == 36
    assert {r["source_mp3"] for r in table.rows} == archive_mp3s

    with cfg.picks_csv.open(newline="", encoding="utf-8") as f:
        picks = {r["slot"]: r for r in csv.DictReader(f)}
    slot_events = takes.load_slot_events()

    slot_rows = [r for r in table.rows if r["kind"] == "slot"]
    assert {r["intent_id"] for r in slot_rows} == set(picks)
    assert len(table.callouts) == 2

    by_intent: dict[str, list[dict]] = {}
    for r in table.rows:
        by_intent.setdefault(r["intent_id"], []).append(r)
        assert r["prefix"] == cfg.prefix
        evs = [e for e in r["event_ids"].split("|") if e]
        assert evs
        for ev in evs:
            assert EVENT_NAME.fullmatch(ev), f"invalid event name {ev!r}"
            assert not ev.isdigit()

    # Primary take of each of the 29 bark slots matches slot_picks.csv + the event table
    for slot, pk in picks.items():
        primary = by_intent[slot][0]
        assert primary["source_mp3"] == pk["source_ogg"]
        assert float(primary["t_start"]) == pytest.approx(float(pk["t_start"]))
        assert float(primary["t_end"]) == pytest.approx(float(pk["t_end"]))
        assert primary["event_ids"] == "|".join(slot_events[slot])

    # Character-specific summon callouts (PlayerStandard voice_type == "come")
    assert by_intent["call_teammate.hila"][0]["event_ids"] == "f21ab_sin"
    assert by_intent["call_teammate.hoxton"][0]["event_ids"] == "f21d_sin"

    # 45 bark events redirected at Rust in all (the LuaJIT suite fires each one)
    assert len({ev for r in table.rows for ev in r["event_ids"].split("|") if ev}) == 45


def test_hila_whisper_report_is_recorded_per_take():
    """Every take carries the transcript of the clip the pack actually ships.

    `tools/verify_vo_whisper.py` decoded every `.stream` in
    the tracked pack and transcribed each unique clip with Whisper small; the
    per-slot report is `voice_lines_vox/hila_stream/whisper_clip_check.csv` and the
    takes table records its verdict + transcript in `verification`, so the two can
    never drift apart silently.
    """
    with hila.TR.open(newline="", encoding="utf-8") as f:
        transcripts = {r["filename"]: r for r in csv.DictReader(f)}
    with hila.CONFIG.clip_check_csv.open(newline="", encoding="utf-8") as f:
        report = {(r["slot"], r["take_index"]): r for r in csv.DictReader(f)}
    assert len(report) == 101
    picks = hila.load_picks()
    assert {(slot, str(ti)) for slot, takes_ in picks.items()
            for ti in range(1, len(takes_) + 1)} == set(report)
    for slot, takes_ in picks.items():
        for take_index, row in enumerate(takes_, 1):
            key = (slot, str(take_index))
            heard = report[key]["whisper_transcript"]
            verdict = report[key]["verdict"]
            if key == ("move.in", "1"):
                # The tool scored DIFFERS against the stale full-sentence clip_text;
                # the table records the corrected wording, so the verdict is MATCH.
                assert row["clip_text"] == "Let's get in"
                verdict = "MATCH"
            assert row["verification"].startswith(
                row["verification"][:11] + f"whisper clip check [{verdict}]: "), key
            assert (heard or "no speech detected by whisper") in row["verification"], key
            source = transcripts.get(row["source_ogg"])
            if source:
                assert row["source_whisper_transcript"] == source["whisper_transcript"]
                assert row["source_corrected_transcript"] == source["corrected_transcript"]
                assert not row["clip_text"].startswith("(Mira TTS take"), key
            else:
                assert not row["source_whisper_transcript"] and not row["source_corrected_transcript"]
                # The Mira takes were transcribed for the first time by the clip
                # check, so clip_text is the transcript (mark.turret excepted: the
                # raw transcript spells the homophone TORRENT, the audio is "turret").
                assert not row["clip_text"].startswith("(Mira TTS take"), key
                assert row["clip_text"] == (heard if slot != "mark.turret" else "Turret! Dead ahead!"), key


def test_the_event_table_has_one_row_per_slot():
    with takes.SLOT_EVENTS.open(newline="", encoding="utf-8") as f:
        slots = [r["slot"] for r in csv.DictReader(f)]
    assert len(slots) == len(set(slots)), "a slot appears twice; the later row would win"


def test_an_event_name_is_claimed_by_one_slot_only():
    seen = {}
    for slot, ids in takes.load_slot_events().items():
        for ev in ids:
            assert ev not in seen, f"{ev} claimed by {seen[ev]} and {slot}"
            seen[ev] = slot
    assert seen


def test_event_ids_are_wwise_event_names_not_voice_line_ids():
    """The shipped bug: `<sound id="712675">` never matches, because PD2 posts `g18`."""
    cuts = hila.load_cuts()
    hila_ids = {r["hila_id"] for r in cuts}
    ids = [ev for evs in takes.load_slot_events().values() for ev in evs]
    assert ids
    assert [ev for ev in ids if not EVENT_NAME.fullmatch(ev)] == []
    assert [ev for ev in ids if ev.isdigit()] == [], "numeric ids are .stream file names"
    assert [ev for ev in ids if ev in hila_ids] == []
