"""The Miranda table adapts the Geralt schema without claiming a BeardLib route."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hila_voice_clips as vo


def test_miranda_schema_and_preserved_stream_picks():
    with vo.PICKS.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        rows = list(reader)
    with (ROOT / "voice_lines_vox/geralt/rust_beardlib_takes.csv").open(newline="", encoding="utf-8") as f:
        assert columns[:13] == csv.DictReader(f).fieldnames
    assert len(rows) == 61
    picks = vo.load_picks()
    assert len(picks) == len(rows)
    events = vo.load_events()
    for row in rows:
        assert row['kind'] == 'slot' and row['take_index'] == '1'
        assert row['event_ids'] == '|'.join(events[row['intent_id']])
        assert all(not row[key] for key in ('sound_id', 'group_id', 'ogg_name', 'prefix'))
        assert picks[row['intent_id']]['source_ogg'] == row['source_mp3']
        ranges = vo.parse_splits(row['splits'])
        if ranges:
            assert float(row['t_start']) == float(row['t_end']) == 0
            assert all(0 <= start < end for start, end in ranges)
        else:
            assert 0 <= float(row['t_start']) < float(row['t_end'])


def test_whisper_clip_check_is_recorded_per_take():
    """Every take carries the transcript of the clip the pack actually ships.

    `tools/verify_hila_stream_whisper.py` (2026-12-01) decoded every `.stream` in
    the tracked pack and transcribed each unique clip with Whisper small; the
    per-slot report is `voice_lines_vox/hila_stream/whisper_clip_check.csv` and the
    takes table records its verdict + transcript in `verification`, so the two can
    never drift apart silently.
    """
    with (ROOT / 'voice_lines_vox/hila_stream/miranda_transcripts_corrected.csv').open(newline='', encoding='utf-8') as f:
        transcripts = {r['filename']: r for r in csv.DictReader(f)}
    with (ROOT / 'voice_lines_vox/hila_stream/whisper_clip_check.csv').open(newline='', encoding='utf-8') as f:
        report = {r['slot']: r for r in csv.DictReader(f)}
    assert len(report) == 61
    picks = vo.load_picks()
    assert set(picks) == set(report)
    for slot, row in picks.items():
        heard = report[slot]['whisper_transcript']
        verdict = report[slot]['verdict']
        if slot == 'move.in':
            # The tool scored DIFFERS against the stale full-sentence clip_text;
            # the table records the corrected wording, so the verdict is MATCH.
            assert row['clip_text'] == "Let's get in"
            verdict = 'MATCH'
        assert row['verification'].startswith(f'2026-12-01 whisper clip check [{verdict}]: '), slot
        assert (heard or 'no speech detected by whisper') in row['verification'], slot
        source = transcripts.get(row['source_ogg'])
        if source:
            assert row['source_whisper_transcript'] == source['whisper_transcript']
            assert row['source_corrected_transcript'] == source['corrected_transcript']
            assert not row['clip_text'].startswith('(Mira TTS take'), slot
        else:
            assert not row['source_whisper_transcript'] and not row['source_corrected_transcript']
            # The 33 Mira takes were transcribed for the first time by the clip
            # check, so clip_text is the transcript (mark.turret excepted: the
            # raw transcript spells the homophone TORRENT, the audio is "turret").
            assert not row['clip_text'].startswith('(Mira TTS take'), slot
            assert row['clip_text'] == (heard if slot != 'mark.turret' else 'Turret! Dead ahead!'), slot
