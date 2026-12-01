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


def test_whisper_provenance_is_full_source_only():
    with (ROOT / 'voice_lines_vox/hila_stream/miranda_transcripts_corrected.csv').open(newline='', encoding='utf-8') as f:
        transcripts = {r['filename']: r for r in csv.DictReader(f)}
    picks = vo.load_picks().values()
    assert sum(r['source_ogg'] in transcripts for r in picks) == 28
    for row in picks:
        source = transcripts.get(row['source_ogg'])
        if source:
            assert row['source_whisper_transcript'] == source['whisper_transcript']
            assert row['source_corrected_transcript'] == source['corrected_transcript']
            assert row['verification'] == 'existing Whisper transcript of full source; cut not independently verified'
        else:
            assert not row['source_whisper_transcript'] and not row['source_corrected_transcript']
            assert row['verification'] == 'not Whisper verified'
