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
    """The transcript columns stay what they were at migration: the 28 OGG sources' full-file
    transcripts, and nothing for the 33 TTS takes. What Whisper heard in the *shipped* clips is
    the report's business (below), not these columns'."""
    with (ROOT / 'voice_lines_vox/hila_stream/miranda_transcripts_corrected.csv').open(newline='', encoding='utf-8') as f:
        transcripts = {r['filename']: r for r in csv.DictReader(f)}
    picks = vo.load_picks().values()
    assert sum(r['source_ogg'] in transcripts for r in picks) == 28
    for row in picks:
        source = transcripts.get(row['source_ogg'])
        if source:
            assert row['source_whisper_transcript'] == source['whisper_transcript']
            assert row['source_corrected_transcript'] == source['corrected_transcript']
        else:
            assert not row['source_whisper_transcript'] and not row['source_corrected_transcript']


def test_verification_column_is_the_whisper_check_of_the_shipped_pack():
    """`verification` is no longer a placeholder: every slot carries what `tools/whisper_check_takes.py`
    heard in the shipped `.stream` of that slot, and the text is the report's, row for row, so the
    table and the report cannot drift apart without this failing."""
    with vo.PICKS.open(newline='', encoding='utf-8') as f:
        takes = {r['intent_id']: r for r in csv.DictReader(f)}
    report_path = ROOT / 'voice_lines_vox/miranda_lawson/hila_stream_takes_whisper_check.csv'
    with report_path.open(newline='', encoding='utf-8') as f:
        report = {r['intent_id']: r for r in csv.DictReader(f)}
    assert set(takes) == set(report) and len(takes) == 61
    for slot, row in takes.items():
        verification = row['verification']
        assert verification == report[slot]['verification'], slot
        assert verification.startswith('Whisper ') and f".stream heard \"{report[slot]['stream_transcript']}\"" in verification
        assert verification == verification.strip() and 'not Whisper verified' not in verification
        # every slot of the table ships a clip, so every check heard the pack's own bytes
        assert report[slot]['stream_ids'] and float(report[slot]['stream_seconds']) > 0
        # the shipped clip and the source cut are the same audio: whatever differs is Whisper's
        # spelling of it, never the words (the five that differ at all are 0.85-0.97 alike)
        assert float(report[slot]['sim_stream_vs_source_cut']) >= 0.8, slot
