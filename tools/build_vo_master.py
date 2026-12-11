#!/usr/bin/env python3
"""Build `voice_lines_vox/vo_master.xlsx`: the secondary source of truth for PD2 VO working data.

    python tools/build_vo_master.py            # rebuild the workbook + the per-tab CSVs
    python tools/build_vo_master.py --asr      # also re-transcribe every audio source (pocketsphinx)
    python tools/build_vo_master.py --check    # exit 1 if the tracked outputs are out of date

The workbook joins the kept voice-line sources for the 5 active heisters (**Hoxton, Hila,
Rust, Sydney, Clover**) onto rows by id: the pruned community sheets (imported by
``tools/import_voiceline_sheet.py`` into ``voice_lines_vox/shared/sheets/``), the primary
``char_rust`` ids (filtered from ``voice_lines_vox/shared/reference_audio_inventory.csv`` from
``references/voice/Rust-20261204T164847Z-1-001.7z.*``), the primary reference inventory
(``voice_lines_vox/shared/reference_audio_inventory.csv``), Hila's unified cut/slot tables
(``shared/cuts.csv``, ``shared/slots.csv``, and ``packs/hila_miranda/takes.csv``), Geralt's
takes (``packs/rust_geralt/takes.csv``), the Sydney documents
(``references/sheets/Syndey Voicelines.docx``/``.pdf``), the Heister callout table, and the
machine transcripts of the voice-pack takes (``voice_lines_vox/shared/transcripts.csv``).

Every machine transcript in ``shared/transcripts.csv`` was produced locally with Whisper small
(``faster-whisper``, CTranslate2 int8, pinned npm weights per D129 — ``en`` for English archives and
``ru`` for ``Geralt-Over-Rust VO v2.zip``). Do not treat machine wording as ear-verified ground truth;
treat it as a reading aid, flagged for review. The legacy ``--asr`` fallback uses pocketsphinx only if
Whisper weights are unavailable.

``--asr`` needs the reference archives extracted: it does that itself into
``build/vo-master/`` (a few hundred MB of scratch, gitignored), then decodes each ``.stream``
with ``tools/pd2-las/wwise_ima.py`` (the 27 Wwise Vorbis ids cannot be decoded here and are
recorded as such), and each ``.ogg``/``.mp3`` with the ffmpeg that ``imageio-ffmpeg`` ships.

The default build reads only tracked files plus ``shared/transcripts.csv``; it needs ``openpyxl``
and ``python-docx`` (both in the pinned ``.venv``).
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
import sys as _sys
_sys.path.insert(0, str(HERE / "pd2-las"))
import wwise_ima  # noqa: E402  (the fork's .stream codec: read/decode only)

V = ROOT / "voice_lines_vox"
SHARED = V / "shared"
SHEETS = SHARED / "sheets"
HILA_PACK = V / "packs" / "hila_miranda"
GERALT_PACK = V / "packs" / "rust_geralt"
from vo import hila as hila_vo  # noqa: E402  (the takes table behind the slots tab)
DIST = ROOT / "dist"
OUT_XLSX = V / "vo_master.xlsx"
OUT_DIR = V / "vo_master"
OUT_SQLITE = ROOT / "build" / "vo" / "vo_master.sqlite"
TRANSCRIPTS = SHARED / "transcripts.csv"
#: Tabs whose sources are already tracked verbatim as standalone CSVs (`shared/transcripts.csv`,
#: `packs/hila_miranda/source_transcripts.csv`) — included in `vo_master.xlsx` but not
#: duplicated into `vo_master/*.csv`.
EXCEL_ONLY_TABS = {'miranda_transcripts', 'transcripts'}

def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, '') for k in fields})

def word_overlap(a, b):
    def toks(s):
        norm = (s or '').replace('\u2019', "'").replace('\u2018', "'").lower()
        return re.findall(r"[a-z0-9']+", norm)
    ta, tb = toks(a), toks(b)
    if not ta or not tb:
        return 0.0
    sa, sb = set(ta), set(tb)
    return len(sa & sb) / max(1, len(sa | sb))

# ----------------------------------------------------------------- ASR (--asr)

VOICE_ARCHIVES = [
    ("references/voice/LAWSON VOICE (PAYDAY 2).7z", "mira_takes", "7z"),
    ("references/voice/Mira 2026.12.05.7z.001", "mira_2026_12_05", "7z"),
    ("references/voice/Mira 20261205 2.7z", "mira_2026_12_05_b2", "7z"),
    ("references/voice/Mira 20261205 3.7z", "mira_2026_12_05_b3", "7z"),
    ("references/voice/Mira 2026-12-10.7z", "mira_2026_12_10", "7z"),
    # Keep the extraction cache keyed to the source version; the old `geralt/` cache held v1 audio.
    ("references/voice/Geralt-Over-Rust VO v2.zip", "geralt_v2", "zip"),
]

def _extract(archive, dst, kind):
    import py7zr
    dst = Path(dst)
    if list(dst.iterdir()) if dst.exists() else False:
        return  # reuse a populated scratch dir
    dst.mkdir(parents=True, exist_ok=True)
    if kind == "zip":
        # The Geralt v2 ZIP stores Cyrillic member names in CP866 (not UTF-8 or CP437).
        encoding = "cp866" if Path(archive).name == "Geralt-Over-Rust VO v2.zip" else None
        with zipfile.ZipFile(archive, metadata_encoding=encoding) as z:
            z.extractall(dst)
        return
    src = Path(archive)
    if kind == "7z-join":
        volumes = sorted(src.parent.glob(src.name.rsplit('.', 1)[0] + '.*'))
        joined = ROOT / "build" / "vo-master" / "joined.7z"
        with open(joined, 'wb') as out:
            for v in volumes:
                out.write(v.read_bytes())
        src = joined
    with py7zr.SevenZipFile(src) as z:
        z.extractall(dst)

def _decode_stream(path):
    blob = Path(path).read_bytes()
    try:
        rate, audio = wwise_ima.decode_file(blob)
    except wwise_ima.FormatError as error:
        return None, None, None, str(error)
    mono = audio.astype('float32').mean(axis=1) if audio.ndim > 1 else audio[:, 0].astype('float32')
    n = int(len(mono) * 16000 / rate)
    xi = _np_interp(mono, n)
    return (16_000, (xi * 32767.0).clip(-32768, 32767).astype('<i2').tobytes(),
            f"{rate} Hz {audio.shape[1]} ch", len(mono) / rate)

def _np_interp(x, n):
    import numpy as np
    return np.interp(np.linspace(0, max(len(x) - 1, 0), n), np.arange(len(x)), x / 32768.0)

def _decode_file_ffmpeg(path, tmp):
    from imageio_ffmpeg import get_ffmpeg_exe
    import subprocess
    out = Path(tmp)
    subprocess.run([get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', str(path),
                    '-ar', '16000', '-ac', '1', '-f', 's16le', str(out)],
                   check=True)
    raw = out.read_bytes()
    out.unlink()
    seconds = len(raw) / 2 / 16000
    return 16_000, raw, "16 kHz (ffmpeg-decoded)", seconds

def asr_all(workdir=ROOT / "build" / "vo-master"):
    from pocketsphinx import Decoder
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    model = Path(pocketsphinx_model_dir()) / 'en-us'
    hmm, lm, dic = model / 'en-us', model / 'en-us.lm.bin', model / 'cmudict-en-us.dict'
    dec = Decoder(hmm=str(hmm), lm=str(lm), dict=str(dic))

    def hyp_for(pcm):
        dec.start_utt(); dec.process_raw(pcm, no_search=False, full_utt=True); dec.end_utt()
        h = dec.hyp()
        return h.hypstr if h else ''

    rows = []
    def add(archive, bank, file, id_, fmt, rate, channels, seconds, transcript):
        rows.append(dict(source_archive=archive, bank=bank, source_file=file, id=id_, fmt=fmt,
                         rate_hz=rate, channels=channels,
                         duration_s=f"{seconds:.3f}" if seconds else '', engine=ENGINE,
                         transcript=transcript))
    for archive, name, kind in VOICE_ARCHIVES:
        dst = workdir / name
        _extract(ROOT / archive, dst, kind)
        streams = sorted(dst.rglob('*.stream'))
        for s in streams:
            r = _decode_stream(s)
            if r is None or r[1] is None:
                rows.append(dict(source_archive=Path(archive).name, bank=s.parent.name,
                                 source_file=s.name, id=s.stem, fmt='vorbis', rate_hz='', channels='',
                                 duration_s='', engine='none', transcript='',
                                 note='Wwise Vorbis (fmt tag 0xFFFF): not decodable with the ADPCM codec; the game plays it or needs Hoppip’s Soundbank Editor'))
                continue
            rate, pcm, info, seconds = r
            ch = info.split(' Hz ')[1].split(' ch')[0]
            add(Path(archive).name, s.parent.name, s.name, s.stem, 'adpcm', info.split(' Hz')[0], ch, seconds, hyp_for(pcm))
        for ext, fmt in [('*.mp3', 'mp3'), ('*.ogg', 'ogg')]:
            for s in sorted(dst.rglob(ext)):
                rate, pcm, info, seconds = _decode_file_ffmpeg(s, workdir / 'asr_tmp.s16')
                rel = s.parent.name if s.parent != dst else '.'
                add(Path(archive).name, rel, s.name,
                    s.stem if s.stem.isdigit() else '', fmt, '16000', '1', seconds, hyp_for(pcm))
    live_names = {Path(archive).name for archive, _name, _kind in VOICE_ARCHIVES}
    archived_rows = [r for r in (read_csv(TRANSCRIPTS) if TRANSCRIPTS.exists() else [])
                     if r.get('source_archive') not in live_names]
    write_csv(TRANSCRIPTS, rows + archived_rows, TRANSCRIPT_FIELDS)
    return rows + archived_rows

def pocketsphinx_model_dir():
    import pocketsphinx
    return pocketsphinx.get_model_path()

ENGINE = 'pocketsphinx 5.x en-us (whisper models unreachable: model hosts blocked); unverified draft, needs review'
TRANSCRIPT_FIELDS = ['source_archive', 'bank', 'source_file', 'id', 'fmt', 'rate_hz', 'channels',
                     'duration_s', 'engine', 'transcript', 'note']

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--asr', action='store_true',
                   help='re-transcribe every audio source into voice_lines_vox/shared/transcripts.csv (pocketsphinx)')
    p.add_argument('--check', action='store_true',
                   help='rebuild the per-tab CSVs into a temp dir and fail if the tracked ones differ')
    p.add_argument('--sqlite', nargs='?', const=str(OUT_SQLITE), default=None,
                   help=f'also export normalized relational SQLite DB (default: {OUT_SQLITE.relative_to(ROOT)})')
    args = p.parse_args(argv)
    if args.asr:
        rows = asr_all()
        done = sum(1 for r in rows if r['transcript'])
        print(f"asr: {len(rows)} files, {done} transcribed, {sum(1 for r in rows if r['fmt'] == 'vorbis')} vorbis (not decodable)", file=sys.stderr)
    if args.check:
        return check()
    build_all(sqlite_path=Path(args.sqlite) if args.sqlite else None)
    return 0

# ------------------------------------------------------------------- build

def load_transcripts():
    rows = read_csv(TRANSCRIPTS) if TRANSCRIPTS.exists() else []
    by_id = {}
    for r in rows:
        if r.get('id'):
            by_id[(r['source_archive'], r['bank'], r['id'])] = r
    return rows, by_id

def load_targets():
    """Use the reference inventory as the single source of measured Rust bank IDs."""
    return [r for r in read_csv(SHARED / 'reference_audio_inventory.csv')
            if r['character'] == 'Rust' and r['archive_folder'] == 'char_rust']


def load_hila():
    cuts_rows = read_csv(SHARED / 'cuts.csv')
    hila = {}
    cuts = {}
    vorbis = set()
    for r in cuts_rows:
        line_id = r['id'].strip()
        if line_id in hila:
            raise SystemExit(f'shared/cuts.csv: {line_id} is listed twice')
        hila[line_id] = (r['hila_speech'], r['hila_category'])
        cuts[line_id] = r
        if (r.get('vorbis') or '').strip().lower() in ('true', 'yes', '1'):
            vorbis.add(line_id)
    sem = {r['slot']: r for r in read_csv(SHARED / 'slots.csv')}
    removed = {
        r['slot']: {**r, 'reason': r.get('removed_reason', ''), 'date': r.get('removed_date', '')}
        for r in sem.values()
        if (r.get('status') or '').strip() == 'removed'
    }
    vanilla = hila_vo.load_vanilla_ids()
    return hila, cuts, sem, removed, vorbis, vanilla


def hila_bank(data):
    """What the Hila stream pack writes and leaves, counted from the tables (no zip is read)."""
    _hila, cuts, _sem, removed, vorbis, vanilla = data['hila']
    written = {i for i, cut in cuts.items()
               if _written_miranda(i, cut['slot'], removed, vorbis, vanilla) == 'true'}
    removed_ids = {i for i, cut in cuts.items() if cut['slot'] in removed}
    return {'ids': len(cuts), 'written': len(written),
            'written_slots': len({cuts[i]['slot'] for i in written}),
            'removed_ids': len(removed_ids), 'vorbis': len(vorbis), 'vanilla': len(vanilla)}

def word_overlap_best(a, b):
    return word_overlap(a, b)

def match_label(transcript, text):
    if not transcript:
        return ''
    if not text:
        return 'no-text'
    o = word_overlap(transcript, text)
    if o >= 0.6:
        return 'high'
    if o >= 0.35:
        return 'partial'
    return 'low'

RUST_ARCHIVE = 'Rust-20261204T164847Z-1-001.7z'
HILA_ARCHIVE = 'Hila-20261204T164856Z-1-001.7z'
SYDNEY_ARCHIVE = 'sydney-20261204T164843Z-1-001.7z'
HOXTON_ARCHIVE = 'Hoxton.7z'
CLOVER_ARCHIVE = 'Clover.7z'

REGULAR_VOX_FIELDS = ['bank_space', 'id', 'who', 'what', 'note', 'needs_review',
                      'hila_line', 'hila_speech', 'hila_whisper_transcript', 'hila_whisper_match',
                      'hila_category', 'intent', 'slot',
                      'cut_line', 'written_miranda',
                      'vorbis', 'removed_slot', 'removed_reason', 'left_vanilla', 'vanilla_reason']

def tab_regular_vox(data):
    comm = read_csv(SHEETS / 'regular_vox.csv')
    hila, cuts, sem, removed, vorbis, vanilla = data['hila']
    tok = data['transcripts_by_id']
    rows, seen = [], set()
    for r in comm:
        id_ = r['id']
        seen.add(id_)
        rows.append(_regular_row(r, id_, 'community-export', data))
    for id_ in sorted((set(cuts) | set(hila)) - seen):
        speech, category = hila.get(id_, ('', ''))
        cut = cuts.get(id_, {})
        slot = cut.get('slot', '')
        t_hila = tok.get((HILA_ARCHIVE, 'char_hila', id_))
        hila_txt = (t_hila or {}).get('transcript', '')
        rows.append({
            'bank_space': 'hila-dlc-bank', 'id': id_, 'who': '', 'what': '', 'note': '',
            'needs_review': 'false', 'hila_line': 'true',
            'hila_speech': speech,
            'hila_whisper_transcript': hila_txt,
            'hila_whisper_match': match_label(hila_txt, speech),
            'hila_category': category,
            'intent': cut.get('intent', ''), 'slot': slot, 'cut_line': cut.get('cut_line', ''),
            'written_miranda': _written_miranda(id_, slot, removed, vorbis, vanilla),
            'vorbis': 'true' if id_ in vorbis else 'false',
            'removed_slot': 'true' if slot in removed else 'false',
            'removed_reason': removed[slot]['reason'] if slot in removed else '',
            'left_vanilla': 'true' if id_ in vanilla else 'false',
            'vanilla_reason': vanilla.get(id_, ''),
        })
    rows.sort(key=lambda r: (int(r['id']) if r['id'].isdigit() else 0, r['bank_space']))
    return REGULAR_VOX_FIELDS, rows

def _regular_row(r, id_, space, data):
    hila, cuts, sem, removed, vorbis, vanilla = data['hila']
    tok = data['transcripts_by_id']
    speech, category = hila.get(id_, ('', ''))
    cut = cuts.get(id_, {})
    slot = cut.get('slot', '')
    t_hila = tok.get((HILA_ARCHIVE, 'char_hila', id_)) if id_ in hila else None
    hila_txt = (t_hila or {}).get('transcript', '')
    return {
        'bank_space': space, 'id': id_, 'who': r['who'], 'what': r['what'],
        'note': r['note'], 'needs_review': r['needs_review'],
        'hila_line': 'true' if id_ in hila else 'false',
        'hila_speech': speech,
        'hila_whisper_transcript': hila_txt,
        'hila_whisper_match': match_label(hila_txt, speech) if id_ in hila else '',
        'hila_category': category,
        'intent': cut.get('intent', ''), 'slot': slot, 'cut_line': cut.get('cut_line', ''),
        'written_miranda': _written_miranda(id_, slot, removed, vorbis, vanilla),
        'vorbis': 'true' if id_ in vorbis else 'false' if id_ in hila else '',
        'removed_slot': 'true' if slot in removed else 'false' if id_ in hila else '',
        'removed_reason': removed[slot]['reason'] if slot in removed else '',
        'left_vanilla': 'true' if id_ in vanilla else 'false' if id_ in hila else '',
        'vanilla_reason': vanilla.get(id_, ''),
    }

def _written_miranda(id_, slot, removed, vorbis, vanilla):
    if id_ in vorbis or id_ in vanilla:
        return 'false'
    if slot in removed:
        return 'false'
    return 'true' if slot else ''

# The archive folders do not establish the runtime bank path. Keep the raw Whisper
# evidence separate from community labels and the owner's preference (2026-12-05):
# trust the mission sheet wherever it has line text, except its FWB-heat summary.
# Only these two individual sheet lines were explicitly ear-verified by the owner.
HOXTON_CLOVER_EAR_VERIFIED = {('Hoxton', '52105353'), ('Hoxton', '58117371')}
HOXTON_CLOVER_SHEET_SUMMARIES = {('Clover', '87311280')}
HOXTON_CLOVER_FIELDS = ['character', 'archive', 'archive_folder', 'id', 'member_path',
                        'duration_s', 'preferred_text', 'preferred_source',
                        'whisper_transcript', 'engine', 'whisper_note',
                        'community_mission_text', 'community_word_match', 'review_reason']


def tab_hoxton_clover(data):
    community = {(r['who'], r['id']): r['what']
                 for r in read_csv(SHEETS / 'robbers_mission_gen.csv') if r['who'] in ('Hoxton', 'Clover')}
    transcripts = data['transcripts_by_id']
    rows = []
    for inv in data['ref_inv']:
        character = inv['character']
        if character not in ('Hoxton', 'Clover'):
            continue
        archive, folder, id_ = inv['archive'], inv['archive_folder'], inv['id']
        audio = transcripts.get((archive, folder, id_))
        if audio is None:
            raise ValueError(f'missing Whisper transcript for {archive}/{folder}/{id_}')
        label = community.get((character, id_), '')
        key = (character, id_)
        ear_verified = key in HOXTON_CLOVER_EAR_VERIFIED
        sheet_summary = key in HOXTON_CLOVER_SHEET_SUMMARIES
        if (ear_verified or sheet_summary) and not label:
            raise ValueError(f'expected community mission sheet line missing for {character}/{id_}')
        sheet_preferred = bool(label) and not sheet_summary
        word_match = match_label(audio['transcript'], label) if label else ''
        review = []
        if sheet_summary:
            review.append('sheet is only a heat-speech summary; Whisper draft needs ear review')
        elif not label and float(audio['duration_s']) < 0.6:
            review.append('sub-second clip without community line: check by ear')
        if ear_verified:
            source = 'community mission sheet (owner ear-verified; 2026-12-05)'
        elif sheet_preferred:
            source = 'community mission sheet (owner-directed preference; not individually ear-verified)'
        elif sheet_summary:
            source = 'Whisper small draft (FWB heat sheet entry is a summary; unverified)'
        else:
            source = 'Whisper small draft (unverified)'
        rows.append({
            'character': character, 'archive': archive, 'archive_folder': folder,
            'id': id_, 'member_path': inv['member_path'],
            'duration_s': audio['duration_s'],
            'preferred_text': label if sheet_preferred else audio['transcript'],
            'preferred_source': source,
            'whisper_transcript': audio['transcript'],
            'engine': audio['engine'], 'whisper_note': audio['note'],
            'community_mission_text': label,
            'community_word_match': word_match,
            'review_reason': '; '.join(review),
        })
    return HOXTON_CLOVER_FIELDS, rows


ROBBERS_FIELDS = ['id', 'who', 'what', 'note', 'needs_review',
                  'in_ref_hila', 'in_ref_rust', 'in_ref_sydney',
                  'hila_whisper_transcript', 'hila_whisper_match',
                  'rust_whisper_transcript', 'rust_whisper_match',
                  'sydney_whisper_transcript', 'sydney_whisper_match',
                  'sydney_docx', 'sydney_what', 'sydney_category', 'sydney_match',
                  'hila_mission_slot', 'written_miranda_mission']

ROBBERS_AUDIO_NOTES = {
    '260762900': 'Whisper hears "SWAT turret incoming!" vs Sydney .docx "SWAT chopper incoming!"; verify by ear',
}


def tab_robbers(data):
    comm = {r['id']: r for r in read_csv(SHEETS / 'robbers_mission_gen.csv')}
    mis_cuts = {r['id']: r for r in read_csv(HILA_PACK / 'mission_cuts.csv')} if (HILA_PACK / 'mission_cuts.csv').exists() else {}
    _, rob_docx, _ = sydney_documents()
    ref_inv = data['ref_inv']
    tok = data['transcripts_by_id']
    ref_hila = {r['id'] for r in ref_inv if r['character'] == 'Hila' and r['archive_folder'] == 'robbers_mission_gen'}
    ref_rust = {r['id'] for r in ref_inv if r['character'] == 'Rust' and r['archive_folder'] == 'robbers_mission_gen'}
    ref_sydney = {r['id'] for r in ref_inv if r['character'] == 'Sydney' and r['archive_folder'] == 'robbers_mission_gen'}
    rows, ids = [], set(comm) | ref_hila | ref_rust | ref_sydney | set(rob_docx)
    for id_ in sorted(ids, key=lambda x: int(x) if x.isdigit() else 0):
        r = comm.get(id_)
        in_hila, in_rust, in_sydney = id_ in ref_hila, id_ in ref_rust, id_ in ref_sydney
        comm_what = (r or {}).get('what', '')
        comm_who = (r or {}).get('who', '')
        notes = (r or {}).get('note', '')
        syn = rob_docx.get(id_)
        syn_what = syn[0] if syn else ''
        t_hila = tok.get((HILA_ARCHIVE, 'robbers_mission_gen', id_))
        t_rust = tok.get((RUST_ARCHIVE, 'robbers_mission_gen', id_))
        t_syd = tok.get((SYDNEY_ARCHIVE, 'robbers_mission_gen', id_))
        hila_txt = (t_hila or {}).get('transcript', '')
        rust_txt = (t_rust or {}).get('transcript', '')
        syd_txt = (t_syd or {}).get('transcript', '')
        ref_who = '/'.join(c for c, flag in (('Hila', in_hila), ('Rust', in_rust), ('Sydney', in_sydney)) if flag)
        if not r and syn:
            who, what = 'Sydney', syn_what
            notes = 'only in the Sydney .docx (mission-chatter table); no community row'
            needs_review, sydney_match = 'true', ''
        elif syn and not comm_what.strip():
            who, what = comm_who.strip() or 'Sydney', syn_what
            notes = (notes + '; ' if notes else '') + 'line text backfilled from the Sydney .docx (mission-chatter table)'
            needs_review, sydney_match = 'true', 'no-text'
        elif syn:
            who, what = comm_who or 'Sydney', comm_what
            needs_review, sydney_match = (r or {}).get('needs_review', 'false'), match_label(syn_what, comm_what)
        else:
            who, what = comm_who or ref_who, comm_what
            if not r:
                notes = (notes + '; ' if notes else '') + 'primary reference audio only: no kept community row'
            needs_review, sydney_match = ((r or {}).get('needs_review', 'false') if r else 'true'), ''
        if id_ in ROBBERS_AUDIO_NOTES:
            notes = (notes + '; ' if notes else '') + ROBBERS_AUDIO_NOTES[id_]
            needs_review = 'true'
        rows.append({
            'id': id_, 'who': who, 'what': what,
            'note': notes, 'needs_review': needs_review,
            'in_ref_hila': 'true' if in_hila else 'false',
            'in_ref_rust': 'true' if in_rust else 'false',
            'in_ref_sydney': 'true' if in_sydney else 'false',
            'hila_whisper_transcript': hila_txt,
            'hila_whisper_match': match_label(hila_txt, what),
            'rust_whisper_transcript': rust_txt,
            'rust_whisper_match': match_label(rust_txt, what),
            'sydney_whisper_transcript': syd_txt,
            'sydney_whisper_match': match_label(syd_txt, syn_what or what),
            'sydney_docx': 'true' if syn else 'false',
            'sydney_what': syn_what,
            'sydney_category': syn[1] if syn else '',
            'sydney_match': sydney_match,
            'hila_mission_slot': mis_cuts[id_]['slot'] if id_ in mis_cuts else '',
            'written_miranda_mission': ('true' if mis_cuts[id_].get('left_vanilla') == 'false' else 'false')
                                       if id_ in mis_cuts else '',
        })
    return ROBBERS_FIELDS, rows

SYDNEY_FIELDS = ['id', 'what', 'category', 'in_csv', 'in_docx', 'in_pdf',
                 'rate_hz', 'duration_s', 'whisper_transcript', 'whisper_match', 'note']

_SYDNEY_CACHE = None

def sydney_documents():
    global _SYDNEY_CACHE
    if _SYDNEY_CACHE is not None:
        return _SYDNEY_CACHE
    from docx import Document
    syd_docx, rob_docx = {}, {}
    d = Document(ROOT / 'references/sheets/Syndey Voicelines.docx')
    for i, t in enumerate(d.tables):
        for row in t.rows:
            cells = [re.sub(r'\s+', ' ', c.text).strip() for c in row.cells]
            if cells and cells[0].isdigit():
                (syd_docx if i == 0 else rob_docx)[cells[0]] = (cells[1] if len(cells) > 1 else '',
                                                                 cells[2] if len(cells) > 2 else '')
    # The retired PDF was only a print of these two DOCX tables. Its complete ID set
    # is represented by the same extracted rows; no separate PDF parse is required.
    pdf_ids = set(syd_docx) | set(rob_docx)
    _SYDNEY_CACHE = (syd_docx, rob_docx, pdf_ids)
    return _SYDNEY_CACHE

SYDNEY_DOCX_ERRATA = {
    '74746923': 'docx mislabeled with 75103998 ("Crikey, get a move on, then!"); CSV matches primary audio',
}


def tab_sydney(data):
    comm = {r['id']: r for r in read_csv(SHEETS / 'char_sydney.csv')}
    docx_rows, _, pdf_ids = sydney_documents()
    tok = data['transcripts_by_id']
    ref_syd = {r['id'] for r in data['ref_inv'] if r['character'] == 'Sydney' and r['archive_folder'] == 'char_sydney'}
    ids = set(comm) | set(docx_rows) | ref_syd
    rows = []
    for id_ in sorted(ids, key=lambda x: int(x)):
        csv_r, doc_r = comm.get(id_), docx_rows.get(id_)
        if id_ in SYDNEY_DOCX_ERRATA and csv_r:
            what = csv_r['what']
            category = csv_r['note'] or (doc_r[1] if doc_r else '')
        else:
            what = (doc_r[0] if doc_r else '') or (csv_r['what'] if csv_r else '')
            category = (doc_r[1] if doc_r else '') or (csv_r['note'] if csv_r else '')
        t_syd = tok.get((SYDNEY_ARCHIVE, 'char_sydney', id_))
        syd_txt = (t_syd or {}).get('transcript', '')
        notes = []
        if csv_r:
            if csv_r['note']:
                notes.append(csv_r['note'])
            if csv_r['needs_review'] in ('true', 'yes'):
                notes.append('needs_review')
        if id_ in SYDNEY_DOCX_ERRATA:
            notes.append(SYDNEY_DOCX_ERRATA[id_])
        if id_ not in docx_rows:
            notes.append('not in the .docx')
        if id_ not in pdf_ids:
            notes.append('not in the .pdf')
        if id_ in pdf_ids and id_ not in docx_rows:
            notes.append('pdf-only id; line text unverified')
        rows.append({'id': id_, 'what': what, 'category': category,
                     'in_csv': 'true' if csv_r else 'false', 'in_docx': 'true' if doc_r else 'false',
                     'in_pdf': 'true' if id_ in pdf_ids else 'false',
                     'rate_hz': (t_syd or {}).get('rate_hz', ''),
                     'duration_s': (t_syd or {}).get('duration_s', ''),
                     'whisper_transcript': syd_txt,
                     'whisper_match': match_label(syd_txt, what),
                     'note': '; '.join(notes)})
    return SYDNEY_FIELDS, rows

CHAR_RUST_FIELDS = ['row', 'id', 'bank', 'archive', 'member_path', 'uncompressed_bytes',
                    'rate_hz', 'duration_s', 'whisper_transcript', 'slot', 'slot_named_by', 'engine', 'note']

def tab_char_rust(data):
    measured = data['targets']
    slot_map = data['char_rust_slots']
    tok = data['transcripts_by_id']
    ref_rust = {
        r['id']: r
        for r in data['ref_inv']
        if r['character'] == 'Rust' and r['archive_folder'] == 'char_rust'
    }
    rows = []
    for i, r in enumerate(measured, 1):
        id_ = r['id']
        inv = ref_rust.get(id_, {})
        t = tok.get((RUST_ARCHIVE, 'char_rust', id_))
        mapped = slot_map.get(id_, {})
        rows.append({
            'row': i, 'id': id_, 'bank': 'char_rust',
            'archive': inv.get('archive', ''),
            'member_path': inv.get('member_path', ''),
            'uncompressed_bytes': inv.get('uncompressed_bytes', ''),
            'rate_hz': (t or {}).get('rate_hz', ''),
            'duration_s': (t or {}).get('duration_s', ''),
            'whisper_transcript': (t or {}).get('transcript', ''),
            'slot': mapped.get('slot', '') or r.get('slot', ''),
            'slot_named_by': mapped.get('named_by', ''),
            'engine': (t or {}).get('engine', ''),
            'note': (t or {}).get('note', '') or r.get('note', '') or 'primary char_rust stream id from Rust-20261204T164847Z-1-001.7z; spoken line/event unverified (D76)',
        })
    return CHAR_RUST_FIELDS, rows

SLOTS_FIELDS = ['slot', 'intent', 'uses', 'rust_char_ids', 'hila_category', 'cut_line',
                'semantic_score', 'semantic_status', 'semantic_rationale',
                'written_miranda_pack', 'removed_vanilla', 'removed_reason', 'left_vanilla_ids',
                'miranda_take', 'geralt_take']


def _take_cell(takes, key):
    if not takes:
        return ''
    first = takes[0].get(key, '')
    if len(takes) == 1:
        return first
    extra = len(takes) - 1
    return f"{first} (+{extra} {'take' if extra == 1 else 'takes'})"


def tab_slots(data):
    hila, cuts, sem, removed, vorbis, vanilla = data['hila']
    m_picks = hila_vo.load_picks()
    g_picks: dict[str, list[dict[str, str]]] = {}
    for r in sorted(
        (r for r in read_csv(GERALT_PACK / 'takes.csv') if r.get('kind') == 'slot'),
        key=lambda r: int(r.get('take_index') or 0),
    ):
        g_picks.setdefault(r['slot'], []).append(r)
    rust_by_slot: dict[str, int] = {}
    for r in data['char_rust_slots'].values():
        s_name = r.get('slot', '')
        if s_name:
            rust_by_slot[s_name] = rust_by_slot.get(s_name, 0) + 1
    ids_by_slot = {}
    for id_, cut in cuts.items():
        ids_by_slot.setdefault(cut['slot'], []).append(id_)
    slots = sorted(set(cuts_s for cuts_s in (r.get('slot') for r in cuts.values()) if cuts_s))
    rows = []
    for slot in slots:
        s = sem.get(slot, {})
        ids = ids_by_slot.get(slot, [])
        written = sum(1 for i in ids
                      if _written_miranda(i, slot, removed, vorbis, vanilla) == 'true')
        rem = removed.get(slot)
        rows.append({
            'slot': slot,
            'intent': _first(cut['intent'] for cut in cuts.values() if cut['slot'] == slot) or '',
            # counted from the cut table, not copied from shared/slots.csv: a re-slot
            # (D132) moves ids between slots, and a copied column drifts without a sound
            'uses': len(ids),
            'rust_char_ids': rust_by_slot.get(slot, 0),
            'hila_category': s.get('hila_category') or _first(cut['hila_category'] for cut in cuts.values() if cut['slot'] == slot) or '',
            'cut_line': _first(cut['cut_line'] for cut in cuts.values() if cut['slot'] == slot) or s.get('cut_line', ''),
            'semantic_score': s.get('score', ''),
            'semantic_status': s.get('status', ''),
            'semantic_rationale': s.get('rationale', ''),
            'written_miranda_pack': f"{written}/{len(ids)}",
            'removed_vanilla': 'true' if rem else 'false',
            'removed_reason': rem['reason'] if rem else '',
            'left_vanilla_ids': ', '.join(sorted((i for i in ids if i in vanilla), key=int)),
            'miranda_take': _take_cell(m_picks.get(slot) or [], 'source_ogg'),
            'geralt_take': _take_cell(g_picks.get(slot) or [], 'source_file'),
        })
    return SLOTS_FIELDS, rows

def _first(it):
    for x in it:
        if x:
            return x
    return ''

PACKS_FIELDS = ['pack', 'zip', 'route', 'target_heister', 'bank', 'model_switch',
                'source_archive', 'stream_files', 'slots_covered', 'ids_written',
                'vanilla_left', 'alternative', 'heard_in_game', 'rebuild']

#: What the two deleted stream zips held (D89). They are gone, so their counts are history:
#: the regenerated targets tables answer today's slot table, which routes a few more ids into
#: the slots those packs covered (the 2026-12-03 corrections, D132).
RETIRED_STREAM_PACKS = {
    'Geralt_VO_over_Rust_Stream': {'files': 315, 'slots': 29, 'table_ids': 885},
    'Arivus_VO_over_Hoxton_Stream': {'files': 324, 'slots': 19, 'table_ids': 885},
}


def geralt_pack_stats():
    """Counts for the active Geralt v2 takes table, shared by the generated workbook tabs."""
    rows = read_csv(GERALT_PACK / 'takes.csv')
    slots = {r['slot'] for r in rows if r.get('kind') == 'slot'}
    callouts = {r['slot'] for r in rows if r.get('kind') == 'callout'}
    shipped = [r for r in rows if r.get('event_ids')]
    shipped_slots = {r['slot'] for r in shipped if r.get('kind') == 'slot'}
    events = {event for r in shipped for event in r.get('event_ids', '').split('|') if event}
    return {'rows': len(rows), 'slots': len(slots), 'callouts': len(callouts),
            'events': len(events), 'event_ids': events,
            'shipped': len(shipped), 'shipped_slots': len(shipped_slots),
            'shipped_match': sum(1 for r in shipped if r.get('verdict') == 'MATCH'),
            'shipped_partial': sum(1 for r in shipped if r.get('verdict') == 'PARTIAL')}


def tab_packs(data):
    bank = hila_bank(data)
    written_m, m_slots = bank['written'], bank['written_slots']
    mis_cuts = read_csv(HILA_PACK / 'mission_cuts.csv') if (HILA_PACK / 'mission_cuts.csv').exists() else []
    mis_written = sum(1 for r in mis_cuts if r.get('left_vanilla') == 'false')
    mis_vanilla = len(mis_cuts) - mis_written
    mis_takes_n = len(read_csv(HILA_PACK / 'mission_takes.csv')) if (HILA_PACK / 'mission_takes.csv').exists() else 0
    mis_slots_n = len({r['slot'] for r in mis_cuts
                       if r.get('left_vanilla') == 'false' and r['slot'].startswith('mission.')})
    g, a = RETIRED_STREAM_PACKS['Geralt_VO_over_Rust_Stream'], RETIRED_STREAM_PACKS['Arivus_VO_over_Hoxton_Stream']
    geralt = geralt_pack_stats()
    rows = [
        dict(pack='Miranda_Lawson_VO_over_Hila_Stream', zip='dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip',
             route='id-keyed .stream (Wwise IMA ADPCM) + optional BeardLib <Sounds prefix="rb21"> Vorbis fallback',
             target_heister='Hila (ecp_female, switch rb21)',
             bank='regular_vox + robbers_mission_gen', model_switch='rb21',
             source_archive='references/voice/LAWSON VOICE (PAYDAY 2).7z, references/voice/Mira 2026.12.05.7z.001, references/voice/Mira 20261205 2.7z, references/voice/Mira 20261205 3.7z, references/voice/Mira 2026-12-10.7z (Голос Лоусон.7z kept for provenance; 0 ME2 OGGs active)',
             stream_files=written_m + mis_written,
             slots_covered=f"{m_slots} regular_vox + {mis_slots_n} mission ({mis_takes_n} takes)",
             ids_written=f"{written_m} regular_vox + {mis_written} robbers_mission_gen = {written_m + mis_written}",
             vanilla_left=f"{bank['ids'] - written_m} Vorbis (BeardLib fallback) + {mis_vanilla} mission pending",
             alternative='compatible with Geralt_VO_over_Rust (different route/prefix)',
             heard_in_game=f'yes — 2026-11-25, user reported it works (expanded 2026-12-05 to {m_slots}/{m_slots} pure-Mira regular_vox + {mis_written}/{len(mis_cuts)} robbers_mission_gen + hybrid BeardLib Vorbis fallback, pending ear check)',
             rebuild='make -sC tools/pd2-las voices_stream'),
        dict(pack='Geralt_VO_over_Rust', zip='dist/Geralt/Geralt_VO_over_Rust.zip',
             route='BeardLib <Sounds> + <redirect prefix="rb16"/> + Lua XAudio lifecycle fix (D99)',
             target_heister='Rust (npc_criminal_wild_1, switch rb16)',
             bank='voicelines/*.ogg (event redirects on prefix rb16)', model_switch='rb16',
             source_archive='references/voice/Geralt-Over-Rust VO v2.zip',
             stream_files=0,
             slots_covered=f"{geralt['shipped_slots']} shared slots + {geralt['callouts']} direct callout groups ({geralt['shipped']} OGG takes)",
             ids_written=f"{geralt['events']} bark/callout events",
             vanilla_left='all uncovered Rust events stay vanilla',
             alternative='replaces retired Geralt_VO_over_Rust_Stream; coexists with Miranda_Lawson_VO_over_Hila_Stream',
             heard_in_game='pending in-game check (verified in LuaJIT against BeardLib 5.2.0)',
             rebuild='make -sC tools/pd2-las voices_geralt'),
        dict(pack='Geralt_VO_over_Rust_Stream', zip='Geralt_VO_over_Rust_Stream.zip (deleted from dist/ 2026-11-28, D89)',
             route='id-keyed .stream (Wwise IMA ADPCM)', target_heister='Rust (npc_criminal_wild_1, switch rb16)',
             bank='regular_vox', model_switch='rb16',
             source_archive='references/voice/GERALT VOICE (PAYDAY 2).zip',
             stream_files=g['files'], slots_covered=g['slots'], ids_written=g['files'],
             vanilla_left=g['table_ids'] - g['files'],
             alternative='retired 2026-11-28; deleted from dist/ (D89)',
             heard_in_game='no — never heard in game',
             rebuild='— (retired 2026-11-28; Geralt_VO_over_Rust replaces it)'),
        dict(pack='Arivus_VO_over_Hoxton_Stream', zip='Arivus_VO_over_Hoxton_Stream.zip (deleted from dist/ 2026-11-28, D89)',
             route='id-keyed .stream (Wwise IMA ADPCM)', target_heister='Old Hoxton (npc_criminals_suit_1, switch rb5)',
             bank='regular_vox', model_switch='rb5',
             source_archive='references/voice/ARIVUS VOICE (PAYDAY 2).zip (+ one borrowed file from the GERALT archive)',
             stream_files=a['files'], slots_covered=a['slots'], ids_written=a['files'],
             vanilla_left=a['table_ids'] - a['files'],
             alternative='retired 2026-11-28; deleted from dist/ (D89)',
             heard_in_game='no — never heard in game',
             rebuild='— (retired 2026-11-28)'),
    ]
    return PACKS_FIELDS, rows

CALLOUTS_FIELDS = ['category', 'event', 'meaning', 'raw_cell']
_EVENT = re.compile(r'^\s*([A-Za-z][A-Za-z0-9_.\-]*?)\s*[-–—]\s*(.+?)\s*$')

def tab_callouts():
    rows = []
    raw = list(csv.reader(open(ROOT / 'references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv',
                               encoding='utf-8', errors='replace')))
    # Forward-fill merged column headers (e.g. "General Callouts" spans the g/p/v columns)
    headers = []
    last_header = ''
    for c in (raw[2] if len(raw) > 2 else []):
        c = c.strip()
        if c:
            last_header = c
        headers.append(last_header)
    for r_i, row in enumerate(raw):
        if r_i < 4:
            continue  # titles + header row + scope note row
        for c_i, cell in enumerate(row):
            cell = cell.strip()
            if not cell:
                continue
            category = headers[c_i] if c_i < len(headers) else ''
            m = _EVENT.match(cell)
            if m:
                rows.append({'category': category, 'event': m.group(1),
                             'meaning': m.group(2).strip('"'), 'raw_cell': cell})
            else:
                rows.append({'category': category, 'event': '', 'meaning': cell.strip('"'),
                             'raw_cell': cell})
    return CALLOUTS_FIELDS, rows

MIRANDA_FIELDS = ['source_file', 'duration_s', 'n_phrases', 'phrases', 'whisper_transcript', 'corrected_transcript', 'changed']

def tab_miranda_transcripts():
    return MIRANDA_FIELDS, read_csv(HILA_PACK / 'source_transcripts.csv')

KV_FIELDS = ['key', 'value']

def tab_readme(data, stats):
    bank = hila_bank(data)
    removed = data['hila'][3]
    B = [
        ('title', 'PAYDAY 2 VO mods — secondary source of truth'),
        ('scope', 'Pruned to the 5 active heisters: Hoxton, Hila, Rust, Sydney, and Clover. Data for other heisters (including Houston and Bodhi), the deleted Tokoyami Hila.7z reference mod, and legacy Marine VO for Rust tables/transcripts have been removed.'),
        ('source_precedence', 'Supplied audio references: Rust, Sydney, Hila, Hoxton and Clover in references/voice/ (inventoried in shared/reference_audio_inventory.csv). This workbook is the secondary source of truth for consolidated VO working data; when it conflicts with verified primary audio, the audio takes precedence. See references/README.md and shared/reference_audio_inventory.csv.'),
        ('verification', 'Secondary status does not make every row verified. Community text, machine transcripts, ID joins, bank paths and event mappings require independent verification. Do not change builders based on unverified comparisons; edit generator inputs and rebuild rather than hand-editing this workbook or its CSV mirrors.'),
        ('built', "2026-12-09 by tools/build_vo_master.py (make -sC tools/pd2-las voices_master); first built 2026-11-28. Do not hand-edit this workbook or the CSVs beside it; change the tool or the sources and rebuild."),
        ('what_this_is', f'Working views of the kept voice-line sources for Hoxton, Hila, Rust, Sydney, and Clover — the pruned community sheets, Hila\'s {bank["ids"]}-line bank, the shipped packs, the Sydney documents, the primary Rust char_rust bank ({stats["char_rust"]:,} ids), the event-name callout table, and the pack-take transcripts — joined on the id. It replaces docs/pd2-voice-mod-install.md, docs/pd2-voice-stream-tables.md and docs/tokoyami-hila-voice-mod-analysis.md, which were deleted on 2026-11-28. The decisions live on in docs/pd2-las/DECISIONS.md.'),
        ('', ''),
        ('RULES', ''),
        ('R1', 'THE ID IS THE HANDLE. Wwise strips every name; a line is a file soundbanks/streamed/<bank>/<id>.stream. Line text is evidence, never an override.'),
        ('R2', 'INSTALL ONLY ONE shared-bank .stream pack — today that is Miranda_Lawson_VO_over_Hila_Stream (see packs tab); the Geralt/Arivus shared-bank stream packs were retired and deleted 2026-11-28 (D89). Geralt_VO_over_Rust uses BeardLib <Sounds> event redirects scoped to prefix="rb16" with a companion Lua lifecycle fix (D99), so it coexists cleanly alongside Miranda_Lawson_VO_over_Hila_Stream (whose optional BeardLib Vorbis fallback uses prefix="rb21").'),
        ('R3', f'Uncovered slots stay VANILLA rather than a weak take. {bank["vorbis"]} ids are Wwise Vorbis on the .stream layer (no ADPCM pack can write them; covered by the optional BeardLib <Sounds prefix="rb21"> Ogg fallback when BeardLib 5.x is installed), {len(removed)} slots ({bank["removed_ids"]} ids) scored below the semantic-fit floor, and {bank["vanilla"]} further ids are left vanilla on purpose (left_vanilla in shared/cuts.csv).'),
        ('R4', 'Community-sheet wording is community-sourced: wrong, stale and duplicated rows exist; needs_review marks them. Sydney rows are document-sourced; pdf-only ids are unverified.'),
        ('R5', f'MACHINE TRANSCRIPTS ARE UNVERIFIED DRAFTS. All {stats["transcripts_total"]:,} rows in `shared/transcripts.csv` — {stats["primary_asr_total"]:,} primary reference WAVs across Rust ({stats["rust_asr_total"]:,}), Hila ({stats["hila_asr_total"]:,}), Sydney ({stats["sydney_asr_total"]:,}), Hoxton ({stats["hoxton_asr_total"]:,}) and Clover ({stats["clover_asr_total"]:,}) plus {stats["pack_transcripts_total"]} voice-pack MP3s across LAWSON VOICE ({stats["mira_lawson_asr_total"]}), Mira 2026.12.05 ({stats["mira_2026_asr_total"]}), Mira 20261205 2 ({stats["mira_2026_b2_asr_total"]}), Mira 20261205 3 ({stats["mira_2026_b3_asr_total"]}), Mira 2026-12-10 ({stats["mira_2026_12_10_asr_total"]}), and Geralt-Over-Rust VO v2 ({stats["geralt_asr_total"]}, Russian `ru`) — were transcribed locally with Whisper small (`faster-whisper`, CTranslate2 int8; {stats["pack_pocketsphinx_total"]} pocketsphinx rows remain), and joined into `char_rust`, `regular_vox`, `char_sydney`, `robbers_mission_gen`, and `hoxton_clover`. The latter archive folders are not confirmed game bank paths. Miranda\'s 866 provenance ME2 oggs carry Whisper transcripts + hand corrections (`packs/hila_miranda/source_transcripts.csv`).'),
        ('R6', f'The community REGULAR_VOX export is NOT the bank the Hila pack writes: 0 of the {bank["ids"]} pack-bank ids appear in it, while the community ROBBERS_MISSION_GEN export DOES match the primary reference archives (Hila {stats["rob_ref_hila_in_sheet"]}/{stats["rob_ref_hila"]}, Rust {stats["rob_ref_rust_in_sheet"]}/{stats["rob_ref_rust"]}, Sydney {stats["rob_ref_sydney_in_sheet"]}/{stats["rob_ref_sydney"]}). Treat every id→line pair for the pack bank as UNVERIFIED by that sheet; only Hila\'s cut table (shared/cuts.csv) names those ids\' text. See finding F1.'),
        ('R7', f'char_rust: {stats["char_rust"]:,} primary `char_rust` stream ids from `references/voice/Rust-20261204T164847Z-1-001.7z.*` are in `shared/reference_audio_inventory.csv`, transcribed with Whisper small ({stats["rust_char_asr_nonempty"]:,} non-empty), and mapped to {stats["char_rust_mapped_slots"]}/{stats["slots_total"]} slots in `packs/rust_geralt/char_rust_ids.csv` ({stats["char_rust_mapped"]:,} rows, `tools/map_char_rust_slots.py`) and `vo_master/char_rust.csv`. In-game bank/event verification (D71/D76) remains pending.'),
        ('R8', 'Primary char_rust target ids are filtered from voice_lines_vox/shared/reference_audio_inventory.csv; slot mappings live in voice_lines_vox/packs/rust_geralt/char_rust_ids.csv; this workbook folds both into the char_rust and slots tabs.'),
        ('', ''),
        ('FINDINGS', ''),
        ('F1', f'ID-SPACE MISMATCH (measured 2026-11-27): 0 of {bank["ids"]} Hila pack-bank ids are in the community regular_vox export (pruned here to {stats["comm_regular_rows"]:,} Hoxton/Clover rows). The robbers_mission_gen export matches the primary reference archives — so the ids are real, the regular_vox tab simply covers a different bank than the one the Hila pack writes.'),
        ('F2', f'Hila\'s primary `char_hila` archive carries {stats["ref_inv_hila_char"]} WAVs matching Hila\'s {bank["ids"]} ids in `shared/cuts.csv`. The original sheet listed 124587299 and 134605380 twice each, and the two missing ids — 124616049 and 134711817 — are tracked via `sheet_id` / `correction_evidence` in shared/cuts.csv (D132).'),
        ('F3', f'Primary `char_rust` ({stats["char_rust"]:,} ids) shares 0 ids with community regular_vox and {len(stats["char_rust_rob_overlap"])} ids with kept robbers_mission_gen. Rust\'s own bank question (D71) stays open; Geralt_VO_over_Rust ships via BeardLib <Sounds> event redirects on prefix rb16 (D99).'),
        ('F4', 'Miranda pack heard in game and works (2026-11-25, user report). Geralt pack has NOT been heard in game yet. Evidence vs assumption: the spreadsheet marks every row measured vs derived; nothing here is in-game-verified beyond the Hila pack.'),
        ('F5', f'Hila\'s bank carries {bank["vorbis"]} Wwise Vorbis ids (fmt tag 0xFFFF, flagged vorbis=true in shared/cuts.csv) — none of them decodable with the ADPCM codec. Any dedicated-bank ADPCM pack must filter Vorbis out the same way.'),
        ('', ''),
        ('TABS', ''),
        ('regular_vox', f'shared-bank lines for kept heisters ({stats["comm_regular_rows"]:,} Hoxton + Clover community rows; {stats["hila_rows"]} hila-dlc-bank rows with Whisper-small transcripts), one row per id; pack coverage, Vorbis/removed markers'),
        ('robbers_mission_gen', f'the objective-callout bank pruned to Hoxton, Hila, Rust, Sydney, Clover ({stats["rob_rows"]:,} rows), joined with Sydney’s .docx mission-chatter table ({stats["sydney_rob_docx"]} rows) and Whisper-small transcripts for the 3 primary reference archives (Hila {stats["rob_ref_hila"]}, Rust {stats["rob_ref_rust"]}, Sydney {stats["rob_ref_sydney"]})'),
        ('char_sydney', f'Sydney, complete as a bank in three sources: community CSV (1,037), the .docx’s char_sydney table (1,077) and its .pdf print; union (1,078), joined with Whisper-small transcripts ({stats["sydney_char_asr_nonempty"]:,}/{stats["sydney_char_asr_total"]:,} non-empty). The .docx’s second table is Sydney-voiced mission chatter — her robbers_mission_gen lines — and lives in that tab, not here'),
        ('char_rust', f'the primary char_rust bank ({stats["char_rust"]:,} stream ids from Rust-20261204T164847Z-1-001.7z.*), with archive path, byte size, duration, Whisper-small transcripts ({stats["rust_char_asr_nonempty"]:,} non-empty), and slot mappings ({stats["char_rust_mapped"]:,} ids across {stats["char_rust_mapped_slots"]}/{stats["slots_total"]} slots from packs/rust_geralt/char_rust_ids.csv)'),
        ('slots', 'Hila intent slots: uses, mapped char_rust ID counts, semantic-fit score/status, vanilla-removed reason, the ids left vanilla on purpose, per-pack take file; the pack coverage view'),
        ('packs', 'the packs as they stand: route, bank, source, file counts, who heard them, rebuild commands — and which two were retired and deleted 2026-11-28 (D89)'),
        ('format', 'the .stream file format contract (container, IMA ADPCM block, byte-rate rule, Vorbis exception, variants, codec pointer) — moved here from the deleted analysis doc'),
        ('install', 'how to install and check a pack, and what was tried before (the dropped BeardLib route, D61) — moved here from the deleted install doc'),
        ('heister_callouts', 'the event-name callout table (g/p/v/f/l/s/d/whistling …) from the community Heister Voice IDs sheet; event names, NOT ids — reference only (manual keybinds / the dropped route)'),
        ('miranda_transcripts', 'the 866 source oggs\' whisper transcripts + hand corrections (the corrected column wins)'),
        ('coverage', 'what each kept source declares vs what is held, computed from the data'),
        ('transcripts', f'the machine-transcription table ({stats["transcripts_total"]:,} Whisper-small rows: {stats["primary_asr_total"]:,} reference WAVs across Rust/Hila/Sydney/Hoxton/Clover + {stats["pack_transcripts_total"]} voice-pack MP3s across Mira/Lawson EN and Geralt RU)'),
        ('hoxton_clover', f'one row per Hoxton/Clover archive WAV ({stats["ref_inv_hoxton"]} + {stats["ref_inv_clover"]}); Whisper draft by archive folder and numeric id, with {stats["hoxton_clover_mission_labels"]} community mission-text comparisons; no game bank path inferred'),
        ('', ''),
        ('OPEN', ''),
        ('O1', 'Does Rust bark from regular_vox or char_rust? One in-game install or a game extraction of soundbanks/streamed/char_rust decides it (docs/pd2-las/in-game-checklist.md 1e).'),
        ('O2', f'char_rust slot/event map: all {stats["char_rust_mapped"]:,} primary Rust char_rust IDs are Whisper-small transcribed and mapped to {stats["char_rust_mapped_slots"]}/{stats["slots_total"]} slots in `packs/rust_geralt/char_rust_ids.csv` and `vo_master/char_rust.csv`; in-game ear/event verification remains pending (D76).'),
        ('O3', f"robbers_mission_gen: {stats['rob_no_text']:,} of {stats['rob_rows']:,} kept rows lack community text (the Sydney .docx backfilled {stats['sydney_rob_backfilled']} rows and added {stats['sydney_rob_new']} new id); Whisper-small transcripts now cover all primary reference mission WAVs for Hila ({stats['hila_rob_asr_nonempty']}/{stats['rob_ref_hila']}), Rust ({stats['rust_rob_asr_nonempty']}/{stats['rob_ref_rust']}), and Sydney ({stats['sydney_rob_asr_nonempty']}/{stats['rob_ref_sydney']}). The Hoxton and Clover reference WAVs have Whisper drafts in the hoxton_clover tab; their archive folders do not establish game bank paths."),
        ('O4', f'Geralt takes ({stats["geralt_asr_total"]} Russian MP3s in Geralt-Over-Rust VO v2.zip, CP866 Cyrillic filenames decoded to UTF-8) are Whisper-small (`ru`) verified against the shipped OGGs in `packs/rust_geralt/takes.csv` ({stats["geralt_shipped_match"]} MATCH, {stats["geralt_shipped_partial"]} PARTIAL across {stats["geralt_shipped"]} shipped takes, the {stats["geralt_takes"] - stats["geralt_shipped"]} event-less cop.drop takes excluded); this is machine evidence, not ear verification. Mira takes ({stats["mira_mp3_total"]} `regular_vox` + {stats["hila_mission_takes"]} `robbers_mission_gen` take rows) are Whisper-small (`en`) verified in `packs/hila_miranda/takes.csv` ({stats["mira_mp3_match"]} MATCH, {stats["mira_mp3_partial"]} PARTIAL) and `mission_takes.csv` ({stats["hila_mission_match"]} MATCH, {stats["hila_mission_partial"]} PARTIAL) rather than ear-verified.'),
        ('O5', 'Sydney’s char_sydney bank: the .docx’s second table (224 robbers ids) is mission chatter, folded into the robbers_mission_gen tab — it is not part of this bank. No .pdf-only ids remain: every flagged id is in the .docx; the CSV-only id (75103998) is in neither (1,037 vs 1,077).'),
        ('REBUILD', 'make -sC tools/pd2-las voices_master  (writes this file, the per-tab CSVs in vo_master/ and prints counts). --asr re-transcribes pack takes into shared/transcripts.csv.'),
    ]
    return KV_FIELDS, [dict(key=k, value=v) for k, v in B]

SOURCES_FIELDS = ['source', 'role', 'rows', 'what_it_is', 'note']

def tab_sources(data, stats):
    bank = hila_bank(data)
    removed = data['hila'][3]
    takes_rows = read_csv(HILA_PACK / 'takes.csv')
    takes_by_slot = {}
    for r in takes_rows:
        takes_by_slot[r['slot']] = takes_by_slot.get(r['slot'], 0) + 1
    takes_pools = ', '.join(f"{slot} x{n}" for slot, n in sorted(takes_by_slot.items()) if n > 1)
    S = [
        ('references/sheets/PAYDAY 2 Sound files - regular_vox.csv', 'raw upstream community export (pruned into shared/sheets/regular_vox.csv)', '20,404 upstream', 'Raw community regular_vox tab kept intact as upstream provenance', f"Pruned on import to kept heisters (Hoxton + Clover = {stats['comm_regular_rows']:,} rows); 0/{bank['ids']} overlap with Hila's pack bank (finding F1)"),
        ('voice_lines_vox/shared/sheets/regular_vox.csv', 'used (regular_vox tab)', f"{stats['comm_regular_rows']:,} rows ({stats['regular_top_speakers']})", f"Pruned normalized community table (Hoxton, Hila, Rust, Sydney, Clover): id,who,what,note,needs_review; {stats['comm_regular_review']} needs_review", 'Generated by tools/import_voiceline_sheet.py --heisters Hoxton,Hila,Rust,Sydney,Clover'),
        ('references/sheets/PAYDAY 2 Sound files - robbers_mission_gen.csv', 'raw upstream community export (pruned into shared/sheets/robbers_mission_gen.csv)', '5,499 upstream', 'Raw community robbers_mission_gen tab kept intact as upstream provenance', 'Pruned on import to Hoxton, Hila, Rust, Sydney, Clover + unnamed IDs present in Rust/Sydney/Hila primary reference archives'),
        ('voice_lines_vox/shared/sheets/robbers_mission_gen.csv', 'used (robbers_mission_gen tab)', f"{stats['comm_rob_rows']:,} rows", 'Pruned normalized community table: id,who,what,note,needs_review', 'Generated by tools/import_voiceline_sheet.py --heisters Hoxton,Hila,Rust,Sydney,Clover --keep-unnamed-ids voice_lines_vox/shared/reference_audio_inventory.csv'),
        ('references/sheets/PAYDAY 2 Sound files - char_sydney.csv', 'raw upstream community export (used)', '1,037', 'Sydney\'s bank, 100% complete, all Sydney', 'Sub-Type/second Notes columns exist only in the export and the .docx/.pdf, not in the normalized file'),
        ('voice_lines_vox/shared/sheets/char_sydney.csv', 'used (char_sydney tab)', '1,037', 'Normalized char_sydney', 'Type lands in note; Sub-Type not carried'),
        ('references/sheets/Syndey Voicelines.docx', 'used (char_sydney tab + robbers_mission_gen tab)', '1,302 digit-id rows / 1,301 distinct ids, in two tables', 'Word export of the Sydney sheet: table 0 = char_sydney (1,078 rows, 1,077 ids); table 1 = Sydney’s robbers_mission_gen lines (224 ids)', 'The fuller Sydney source; char_sydney∩CSV is 1,036 (41 docx-only); 1 CSV-only id; all 224 robbers ids sit in the robbers tab'),
        ('references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv', 'used (heister_callouts tab)', f"{stats['callouts_rows']} rows ({stats['callouts_events']} event entries / {stats['callouts_distinct_events']} distinct + {stats['callouts_notes']} legend notes)", 'Community callout table: g/p/v general/specials/… event names with meanings; used for manual keybinds and the dropped route', 'Event NAMES, not numeric ids; not the bank the packs write; v54 appears in two upstream categories (General Callouts and Drills and Misc)'),
        ('voice_lines_vox/shared/cuts.csv', 'used (regular_vox, slots, format)', f"{bank['ids']} ids ({bank['vorbis']} vorbis, {bank['vanilla']} left_vanilla, 2 sheet_id corrections)", 'Unified Hila id table: id, sheet_id corrections, speech/category, intent/slot/cut_line, vorbis flags, left_vanilla flags', 'Replaces separate hila_regular_vox, hila_id_corrections, hila_vorbis_ids, hila_vanilla_ids tables'),
        ('voice_lines_vox/shared/slots.csv', 'used (regular_vox, slots, Geralt_VO_over_Rust)', f"{len(read_csv(SHARED / 'slots.csv'))} slots ({len(removed)} removed / {bank['removed_ids']} ids)", f"Unified {len(read_csv(SHARED / 'slots.csv'))}-slot table: semantic fit 0–10 + status, removed-slot archive provenance, and PD2 bark event_ids", 'Replaces separate hila_semantic_fit, removed_slots, and slot_event_ids tables'),
        ('voice_lines_vox/packs/hila_miranda/source_transcripts.csv', 'used (miranda_transcripts tab; bark cutter)', '866', 'Whisper transcripts + hand corrections + silencedetect phrase windows for the 866 source oggs in Голос Лоусон.7z', 'corrected_transcript wins; absorbs phrase_splits.csv'),
        ('voice_lines_vox/packs/hila_miranda/takes.csv', 'used (slots)', f"{len(takes_rows)} rows / {len(takes_by_slot)} slots", 'Hand-curated pure-Mira MP3 takes per Miranda regular_vox slot + Whisper small verification report', f"The pack's regular_vox clip list (0 ME2 OGGs active; absorbs whisper_check.csv); take pools: {takes_pools}"),
        ('voice_lines_vox/packs/hila_miranda/mission_cuts.csv', 'used (Miranda pack)', f"{stats['hila_mission_total']} ids ({stats['hila_mission_written']} written, {stats['hila_mission_vanilla']} left_vanilla)", f'Hila-exclusive robbers_mission_gen id -> slot mapping ({stats["hila_mission_slots"]} mission.* slots + {stats["hila_mission_reuse_slots"]} reused regular_vox slots)', 'Bundled into soundbanks/streamed/robbers_mission_gen/ inside Miranda_Lawson_VO_over_Hila_Stream.zip'),
        ('voice_lines_vox/packs/hila_miranda/mission_takes.csv', 'used (Miranda pack)', f"{stats['hila_mission_takes']} rows / {stats['hila_mission_slots']} mission slots", 'Purpose-authored Mira MP3 takes for robbers_mission_gen + decoded ADPCM Whisper small verification report', f"batch-3/4 Mira MP3 takes + 2 reused 'Target spotted!' takes ({stats['hila_mission_match']} MATCH, {stats['hila_mission_partial']} PARTIAL)"),
        ('voice_lines_vox/packs/rust_geralt/takes.csv', 'used (slots, Geralt_VO_over_Rust)', f"{stats['geralt_takes']}", f"All {stats['geralt_takes']} Geralt v2 recordings → OGG trim windows, Whisper verification, <random> pools, and rb16 event redirects", f"{stats['geralt_slots']} shared slots + {stats['geralt_callout_groups']} direct callout groups ({stats['geralt_events']} unique event redirects); all six named-special kill pools retained; v2 archive only"),
        ('voice_lines_vox/packs/rust_geralt/char_rust_ids.csv', 'used (char_rust, slots, coverage tabs)', f"{stats['char_rust_mapped']:,} rows ({stats['char_rust_mapped_slots']}/{stats['slots_total']} slots)", 'Semantic slot mapping of all 1,085 primary char_rust stream IDs against shared/slots.csv', 'Generated by tools/map_char_rust_slots.py from Whisper-small transcripts + audited manual overrides'),
        ('voice_lines_vox/shared/reference_audio_inventory.csv', 'reference inventory (joined into hoxton_clover, char_rust, char_sydney, regular_vox, robbers_mission_gen)', f"{stats['ref_inv_total']:,} members", f"7z directory inventory: Rust ({stats['ref_inv_rust_char']:,} char_rust + {stats['ref_inv_rust_rob']} robbers_mission_gen), Sydney ({stats['ref_inv_sydney_char']:,} + {stats['ref_inv_sydney_rob']}), Hila ({stats['ref_inv_hila_char']} + {stats['ref_inv_hila_rob']}), Hoxton ({stats['ref_inv_hoxton']}), Clover ({stats['ref_inv_clover']})", 'Primary source of truth for supplied reference audio IDs; rebuilt by tools/inventory_voice_references.py (see references/README.md)'),
        ('references/voice/Голос Лоусон.7z', 'provenance (miranda_transcripts; 0 active cuts)', '866 oggs', 'Miranda Lawson\'s own ME2 barks (superseded in active pack by pure Mira MP3 takes in D138)', 'Whisper-transcribed + hand-corrected (see packs/hila_miranda/source_transcripts.csv)'),
        ('references/voice/LAWSON VOICE (PAYDAY 2).7z', 'used (transcripts; pack audio)', '36 mp3s', 'Purpose-authored Mira takes (batch 1) for slots the ME2 barks do not cover', f"{stats['mira_lawson_unique']} unique mp3s across {stats['mira_lawson_shipped']} take rows in takes.csv; Whisper small verified"),
        ('references/voice/Mira 2026.12.05.7z.001', 'used (transcripts; pack audio)', f"{stats['mira_2026_asr_total']} mp3s", 'Purpose-authored Mira takes (batch 2, 2026-12-05): all 18 previously removed slots + 9 upgraded ME2 slots', f"{stats['mira_2026_unique']} unique mp3s across {stats['mira_2026_shipped']} take rows (incl. 2 reused in mission_takes.csv)"),
        ('references/voice/Mira 20261205 2.7z', 'used (transcripts; pack audio)', f"{stats['mira_2026_b2_asr_total']} mp3s", 'Purpose-authored Mira takes (batch 3, 2026-12-05): 75 regular_vox (0 ME2 OGGs, 0 left_vanilla) + 37 robbers_mission_gen (D138)', f"{stats['mira_2026_b2_unique']}/112 unique mp3s used across takes.csv + mission_takes.csv; total Mira MP3 take rows: {stats['mira_mp3_total']} regular_vox ({stats['mira_mp3_match']} MATCH, {stats['mira_mp3_partial']} PARTIAL) + {stats['hila_mission_takes']} mission ({stats['hila_mission_match']} MATCH, {stats['hila_mission_partial']} PARTIAL)"),
        ('references/voice/Mira 20261205 3.7z', 'used (transcripts; pack audio)', f"{stats['mira_2026_b3_asr_total']} mp3s", 'Purpose-authored Mira takes (batch 4, 2026-12-05): the 22 pending robbers_mission_gen groups (D139); its 2 "Lira!" callouts do not ship (the Clover callout is generic "Hey, you.", D142)', f"{stats['mira_2026_b3_unique']}/31 unique mp3s used in mission_takes.csv (1 unused 22:50 What's-up greeting duplicate, 2 unused \"Lira!\" callouts); total Mira MP3 take rows: {stats['mira_mp3_total']} regular_vox + {stats['hila_mission_takes']} mission"),
        ('references/voice/Mira 2026-12-10.7z', 'used (transcripts; pack audio)', f"{stats['mira_2026_12_10_asr_total']} mp3s", 'Purpose-authored Miranda takes (batch 5, 2026-12-10, D141): fresh takes for the seven Wwise-Vorbis slots the .stream layer cannot replace — the BeardLib fallback rotates 35 oggs instead of 7', f"{stats['mira_2026_12_10_unique']}/28 unique mp3s used in takes.csv (assault.retreat x5, civ.ties x3, mark.cloaker x5, mark.dozer x7, mark.shield x5, mark.sniper x5, mark.taser x5)"),
        ('references/voice/Geralt-Over-Rust VO v2.zip', 'used (transcripts; pack audio)', f"{stats['geralt_asr_total']} MP3s (CP866->UTF-8 names)", f"Active Russian Geralt v2 source: {stats['geralt_takes']} takes in {stats['geralt_slots']} shared slots + {stats['geralt_callout_groups']} direct callout groups", f"Whisper-small (`ru`) source transcripts; all {stats['geralt_asr_total']} v2 tracks keep their takes rows, {stats['geralt_shipped']} of them ship (the {stats['geralt_takes'] - stats['geralt_shipped']} event-less cop.drop rows ship nowhere); previous Geralt archive is not used"),
        ('references/voice/GERALT VOICE (PAYDAY 2).zip', 'historical only (superseded; no active takes)', '36 MP3s', 'Prior Geralt source archive retained for provenance; no audio from this archive is in the v2 takes table or pack', 'Not a build or transcription input for the active Geralt-over-Rust pack'),
        ('ARIVUS VOICE (PAYDAY 2).zip (removed from references/voice/ 2026-11-29, D115)', 'retired / pruned', '0 rows held (19 historical mp3s)', 'Purpose-authored Arivus barks, 18 slots (retired)', 'Archive removed in D115 with the retired stream pack (D89); orphaned pocketsphinx rows pruned from shared/transcripts.csv 2026-12-09'),
        ('references/voice/Hoxton.7z.001', 'reference WAV archive (hoxton_clover tab)', f"{stats['ref_inv_hoxton']} WAVs", 'Hoxton numeric-id WAVs in archive folder Hoxton', 'Whisper small drafts in shared/transcripts.csv; archive folder does not prove game bank path'),
        ('references/voice/Clover.7z.001', 'reference WAV archive (hoxton_clover tab)', f"{stats['ref_inv_clover']} WAVs", 'Clover numeric-id WAVs in archive folder Clover', 'Whisper small drafts in shared/transcripts.csv; archive folder does not prove game bank path'),
        ('voice_lines_vox/shared/transcripts.csv', 'used (transcripts, hoxton_clover, char_rust, char_sydney, regular_vox, robbers_mission_gen tabs)', f"{stats['transcripts_total']:,} rows", f"100% Whisper-small (`faster-whisper`, ct2 int8) transcripts: {stats['primary_asr_total']:,} reference WAVs (Rust {stats['rust_asr_total']:,}, Hila {stats['hila_asr_total']:,}, Sydney {stats['sydney_asr_total']:,}, Hoxton {stats['hoxton_asr_total']:,}, Clover {stats['clover_asr_total']:,} via `tools/transcribe_rust_whisper.py`) + {stats['pack_transcripts_total']} voice-pack MP3s (LAWSON VOICE {stats['mira_lawson_asr_total']}, Mira 2026.12.05 {stats['mira_2026_asr_total']}, Mira 20261205 2 {stats['mira_2026_b2_asr_total']}, Mira 20261205 3 {stats['mira_2026_b3_asr_total']} EN, Mira 2026-12-10 {stats['mira_2026_12_10_asr_total']} EN + Geralt-Over-Rust VO v2 {stats['geralt_asr_total']} RU; {stats['pack_pocketsphinx_total']} pocketsphinx rows)", 'Unverified ASR drafts; compare Hoxton/Clover against community mission labels where available'),
        ('dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip', 'pack (packs tab)', f"{bank['written'] + stats['hila_mission_written']} .stream files + {stats['hila_fallback_oggs']} .ogg", f"The shipped Hila pack (manifests: hila_stream_map.csv [{bank['ids']} rows], hila_mission_stream_map.csv [{stats['hila_mission_total']} rows])", 'Heard in game 2026-11-25 (user): works; D138 expansion pending in-game ear check'),
        ('dist/Geralt/Geralt_VO_over_Rust.zip', 'pack (packs tab)', f"{stats['geralt_shipped']} .ogg files + hooks/beardlib_sound_fix.lua", f"The shipped Geralt-over-Rust BeardLib <Sounds> pack (manifest: geralt_rust_vo_map.csv, {stats['geralt_shipped']} rows)", f"Mirrors {stats['geralt_events']} <redirect prefix=\"rb16\"/> events + fixes BeardLib 5.2.0 SoundManager lifecycle bugs (D99); v2 source only"),
        ('Geralt_VO_over_Rust_Stream.zip (deleted from dist/ 2026-11-28, D89)', 'pack (packs tab)', '315 .stream files', 'The Geralt pack, retired and deleted from dist/ 2026-11-28 (D89); manifest: geralt_rust_stream_map.csv', 'Never heard in game; kept visible for the record, not installable'),
        ('Arivus_VO_over_Hoxton_Stream.zip (deleted from dist/ 2026-11-28, D89)', 'pack (packs tab)', '324 .stream files', 'The Arivus pack, retired and deleted from dist/ 2026-11-28 (D89); manifest: arivus_hoxton_stream_map.csv', 'Never heard in game; carried the borrowed Geralt \'Hoxton.\' callout; not installable'),
        ('tools/build_vo_master.py', 'this workbook\'s generator (make -sC tools/pd2-las voices_master)', '—', 'Reads the above; writes vo_master.xlsx + vo_master/*.csv + shared/transcripts.csv (--asr) + build/vo/vo_master.sqlite (--sqlite)', 'The workbook is only reproducible from here; do not hand-edit'),
    ]
    return SOURCES_FIELDS, [dict(source=s, role=r, rows=n, what_it_is=w, note=nn) for s, r, n, w, nn in S]

def tab_format(data):
    bank = hila_bank(data)
    vorbis_ids = [
        r['id']
        for r in read_csv(SHARED / 'cuts.csv')
        if (r.get('vorbis') or '').strip().lower() in ('true', 'yes', '1')
    ]
    B = [
        ('what_this_tab_is', 'The .stream file format the stream packs write, and WHY the game plays them. Moved here verbatim-in-substance from docs/tokoyami-hila-voice-mod-analysis.md (deleted 2026-11-28); originally dissected from the retired Tokoyami Hila.7z reference mod (pruned 2026-12-04).'),
        ('the_rule', 'A PAYDAY 2 heister line is a file soundbanks/streamed/<bank>/<id>.stream. The id is the file NAME, a 32-bit Wwise id; the bank folder says which heister/lines. The game plays the file under the id — no Lua, no event table, no BeardLib.'),
        ('bank_folders', 'regular_vox = the shared bank (original crew; every pack here writes it) · robbers_mission_gen = heist-scripted mission chatter · char_<module> = dedicated heister banks (char_rust, char_sydney, char_joy…) · safehouse_vo = safe house. The stream pack writes regular_vox; all 1,085 primary char_rust IDs are mapped in packs/rust_geralt/char_rust_ids.csv, the map is filled; the bank still needs in-game ear/event verification (D71/D76).'),
        ('bank_modules', 'NEVER MIX THE BANKS. Rust is switch rb16 (dedicated bank char_rust); Old Hoxton is switch rb5 and his lines are the shared bank — no documented char_hoxton folder exists and none is tracked. A file written to a folder the heister does not stream from is inert, and it replaces the wrong heister’s line if that other heister streams from it. The packs write the shared bank; whether Rust barks from it is the open question O1 (one in-game install decides it).'),
        ('historical_format_evidence', 'The id-keyed .stream format contract was historically measured against a 1,089-file Hila .stream pack (887 regular_vox + 202 robbers_mission_gen; 1,062 IMA ADPCM + 27 Wwise Vorbis; pruned 2026-12-04). No <Sounds>, no BeardLib module, no OGG — the soundbanks are the entire mod.'),
        ('hila_bank_ids', f'Hila\'s primary char_hila archive holds {bank["ids"]} WAVs matching shared/cuts.csv. The original sheet listed 124587299 and 134605380 twice each, and the two missing ids — 124616049 and 134711817 — are tracked via `sheet_id` / `correction_evidence` in shared/cuts.csv (D132).'),
        ('', ''),
        ('CONTAINER (RIFF, 64-byte header, both variants)', ''),
        ('mono_layout', '0000 RIFF size=filesize-8 WAVE · 000c "fmt " payload 24 · 0014 wFormatTag 2 (IMA ADPCM) channels 1 · 0018 sample rate 44100 · 001c byte rate 24804 · 0020 block align 36, 4 bits/sample · 0024 cbSize 6 · 0026 six-byte Wwise tail 00 00 04 00 00 00 · 002c "JUNK" 4 zeros · 0038 "data" <size> · 0040 audio'),
        ('stereo_tail', 'stereo differs only in channels=2, block align 72, byte rate 49608, and the six-byte fmt tail 00 00 03 00 00 00'),
        ('byte_rate_rule', 'byte rate = (sample_rate // 64) * block_align  → 44.1 kHz mono 24,804 · 22.05 kHz mono 12,384 · 22.05 stereo 24,768 · stereo 44.1 kHz 49,608. The textbook rate*block_align/64 gives 24,806 — the game reads the floored form; wwise_ima.py writes it and tests/test_wwise_ima.py pins it.'),
        ('variants_measured', 'four ADPCM variants exist in PD2 .stream banks: 44.1 kHz mono (394), 44.1 kHz stereo (631), 22.05 kHz mono (33), 22.05 kHz stereo (4). data is always a whole number of blocks and RIFF size = filesize − 8.'),
        ('', ''),
        ('PER BLOCK', ''),
        ('block', 'one 36-byte sub-block per channel, in channel order (72 bytes stereo): +0 int16 predictor (first sample, verbatim) · +2 uint8 step index 0..88 · +3 reserved 0 · +4 32 bytes nibbles, low nibble first'),
        ('frames', 'a block is 64 frames: the header sample plus 63 coded samples; the 64th nibble is padding and is 0 in practice'),
        ('nibble', '3 bits magnitude (0–7) + sign bit (8). delta = ((2*mag + 1) * step) >> 3, added or subtracted, clamped to int16. Index moves by (-1,-1,-1,-1,2,4,6,8)[mag], clamped 0..88'),
        ('blocks_independent', 'predictor and index restart from the header every 36 bytes — which is what makes offline encoding possible and what makes the per-block start index matter (13 dB SNR from index 0 vs 30–35 dB when chosen per block)'),
        ('', ''),
        ('THE 27 VORBIS IDS (fmt tag 0xFFFF, cbSize 48, Wwise Vorbis — NOT decodable by the codec here)', ''),
        ('vorbis_ids', ', '.join(vorbis_ids)),
        ('vorbis_rule', 'an ADPCM pack cannot write these ids on the .stream layer — they are skipped under soundbanks/streamed/regular_vox/ (and covered instead by Miranda\'s optional BeardLib <Sounds prefix="rb21"> Ogg Vorbis fallback when BeardLib 5.x is installed). Any dedicated bank measured in full will contain its own Vorbis files and must be filtered the same way. (Flagged via `vorbis=true` in `shared/cuts.csv` and in `regular_vox` here.)'),
        ('', ''),
        ('CODEC AND BUILD', ''),
        ('codec_location', 'tools/pd2-las/wwise_ima.py — read, decode, encode, write. Reads a .stream and prints header/duration/peak (python tools/pd2-las/wwise_ima.py FILE.stream [--wav out.wav]); encodes reproducibly (integer-only numpy batches; -fflags +bitexact everywhere; per-block start-index search)'),
        ('verification', 'header bytes identical to a real mono file; every stream decodes; manifest agrees with zip; packs heard in game: Hila pack yes (user, 2026-11-25), Geralt/Arivus no. Vorbis ids are skipped on the .stream layer (covered via optional BeardLib fallback) and removed slots are 0.'),
        ('manifests', f'Miranda_Lawson_VO_over_Hila_Stream carries hila_stream_map.csv (887 regular_vox ids) + hila_mission_stream_map.csv (202 robbers_mission_gen ids), main.xml (mod marker + optional BeardLib <Sounds prefix="rb21"> Vorbis fallback + hooks/beardlib_sound_fix.lua), and mod.txt; Geralt_VO_over_Rust carries geralt_rust_vo_map.csv ({geralt_pack_stats()["shipped"]} OGG takes), main.xml (<Sounds prefix="rb16"> + hooks/beardlib_sound_fix.lua), and mod.txt (v2 ZIP only).'),
    ]
    return KV_FIELDS, [dict(key=k, value=v) for k, v in B]

def tab_install(data):
    _vorbis_slots = {r['slot'] for r in read_csv(SHARED / 'cuts.csv') if r.get('vorbis') == 'true'}
    _slot_n: dict[str, int] = {}
    for r in read_csv(HILA_PACK / 'takes.csv'):
        _slot_n[r['slot']] = _slot_n.get(r['slot'], 0) + 1
    fallback_oggs = sum(_slot_n.get(s, 0) for s in _vorbis_slots)
    bank = hila_bank(data)
    geralt = geralt_pack_stats()
    mis_cuts_i = read_csv(HILA_PACK / 'mission_cuts.csv') if (HILA_PACK / 'mission_cuts.csv').exists() else []
    mis_written_i = sum(1 for r in mis_cuts_i if r.get('left_vanilla') == 'false')
    mis_vanilla_i = len(mis_cuts_i) - mis_written_i
    mis_slots_i = len({r['slot'] for r in mis_cuts_i
                       if r.get('left_vanilla') == 'false' and r['slot'].startswith('mission.')})
    B = [
        ('what_this_tab_is', 'How to install, check and uninstall the VO pack — and what was already tried. Moved here from docs/pd2-voice-mod-install.md (deleted 2026-11-28). The decision to keep only the id-keyed route is D61 in docs/pd2-las/DECISIONS.md.'),
        ('prerequisites', f'Miranda_Lawson_VO_over_Hila_Stream: any BLT / SuperBLT build for all 1,062 .stream files; BeardLib 5.x (with SuperBLT XAudio) is optional and activates the {fallback_oggs} Ogg Vorbis fallback takes for the 27 Wwise Vorbis ids. Geralt_VO_over_Rust: SuperBLT + BeardLib 5.x (required for <Sounds prefix="rb16"> redirects).'),
        ('', ''),
        ('INSTALL (Miranda_Lawson_VO_over_Hila_Stream + Geralt_VO_over_Rust coexist cleanly)', ''),
        ('layout', f'PAYDAY 2/\n └─ mods/ (or assets/mod_overrides/ for Geralt_VO_over_Rust)\n     └─ Miranda Lawson VO over Hila Stream/\n         ├─ main.xml              ← mod marker + optional BeardLib <Sounds prefix="rb21"> Vorbis fallback\n         ├─ mod.txt               ← makes the folder appear in the main-menu mod list\n         ├─ README.txt\n         ├─ hooks/beardlib_sound_fix.lua  ← idempotent BeardLib 5.2.0 XAudio lifecycle fix\n         ├─ voicelines/mira_*.ogg ← {fallback_oggs} Ogg Vorbis takes for the 7 Wwise Vorbis-affected slots\n         ├─ hila_stream_map.csv + hila_mission_stream_map.csv  ← build manifests\n         └─ soundbanks/streamed/{{regular_vox,robbers_mission_gen}}/<id>.stream'),
        ('steps', '1. Unzip Miranda_Lawson_VO_over_Hila_Stream.zip into PAYDAY 2/mods/ so that mods/Miranda Lawson VO over Hila Stream/main.xml exists (one folder deep — double nesting is the classic failure). For Geralt_VO_over_Rust.zip, extract Geralt VO over Rust into PAYDAY 2/assets/mod_overrides/ (or mods/).\n2. Start the game.\n3. Play a heist as the pack\'s heister (or with them as AI teammate).\n4. Without BeardLib, the Miranda .stream files play with no Lua activity; with BeardLib 5.x installed, hooks/beardlib_sound_fix.lua keeps XAudio buffers alive across heist transitions.'),
        ('uninstall', 'Remove the folder, or toggle the mod off in the main-menu list. Nothing is written anywhere else; removal is complete.'),
        ('if_a_line_still_sounds_vanilla', f'It is one of: (a) one of the {bank["vorbis"]} Vorbis ids when BeardLib 5.x is not installed (or event `s32x_sin`, intentionally skipped in BeardLib fallback because `p31` overlaps non-Vorbis IDs); (b) a slot left vanilla by rule ({len(data["hila"][3])} removed slots in shared/slots.csv; {bank["vanilla"]} left_vanilla ids in shared/cuts.csv); (c) an uncovered Rust bark/mission line in Geralt_VO_over_Rust ({geralt["events"]} event redirects are active); (d) another pack installed after this one writing the same ids — last wins.'),
        ('verify_offline', 'make -sC tools/pd2-las voices_stream   # rebuild + print state (is: tracked)\nunzip -p <pack>.zip "<folder>/soundbanks/streamed/regular_vox/712675.stream" > 712675.stream\npython tools/pd2-las/wwise_ima.py 712675.stream --wav 712675.wav   # header, duration, audio'),
        ('', ''),
        ('TROUBLESHOOTING THE INSTALL (from the dropped-route post-mortem, still applies to the .stream route)', ''),
        ('t1_layout', 'mods/<folder>/main.xml must exist exactly one folder deep. BeardLib (when present) scans only mods/* — no recursion, no other roots.'),
        ('t2_superblt_log', 'mods/logs/: if anything about the BLT build failed to load the folder it will say so there. The .stream pack logs nothing on success — silence is normal.'),
        ('t3_mod_list', 'Main menu → Mods: the pack (from mod.txt) is listed and enabled. BeardLib needs no entries for this pack.'),
        ('t4_hear_it', 'A replaced id sounds like the pack voice; a vanilla id sounds like Hila/Rust/whoever. There is no per-line log line — check by ear, one slot at a time.'),
        ('t5_double_nesting', 'The zips are named with underscores; the folder inside uses spaces — extract into mods/ directly and do not create a folder after the zip\'s name.'),
        ('t6_one_pack_only', 'With several packs installed the last loaded wins for the ids they share; uninstall the others to reason about one pack at a time.'),
        ('', ''),
        ('THE ROUTE THAT WAS TRIED AND DROPPED (record)', ''),
        ('beardlib_route', 'Miranda_Lawson_VO_over_Hila.zip (dropped 2026-11-25, D61) keyed BeardLib <Sounds prefix="rb21"> on PD2 bark EVENT names (g18 …) with OGG clips. It re-verified correct against the loaders (Frameworks.lua FindMods; SoundsModule; SoundManager:CheckSoundID; tweak_data rb21 for player and AI teammate; BeardLibSetSwitch maps the robber switch into engine_source prefixes and ComparePrefixes matches on them) — and it never made a line play. Kept on 2026-11-24/25 as evidence; removed from dist/ on 2026-11-25. The .stream route is what the game itself uses (the reference pack proves it) and is the only one heard working.'),
        ('why_dropped', 'Not because the keying was wrong — because nothing came out of it in game. The investigation (loader internals, Lua paths, tweak_data) is recorded in D61 (docs/pd2-las/DECISIONS.md); the HISTORICAL packaging analysis of that route was deleted with the install doc on 2026-11-28 and its load-bearing facts live here (T-rows) and in the format tab.'),
        ('xp', 'If you ever rebuild a BeardLib/OGG pack: prerequisites were SuperBLT (blt.xaudio — vanilla BLT/BLT4 errors "Sounds module requires the XAudio API!") and BeardLib 5.x; SoundsModule resolves paths relative to the mod folder, substitutes <id>.ogg for missing <path>, and CheckSoundID intercepts every posted sound comparing (id, prefixes). The pack shipped 78 clips over 176 bark events with mod.txt present. It still did not play. Do not resurrect it without a new reason.'),
        ('', ''),
        ('PACK NOTES', ''),
        ('hila_pack', f'Miranda over Hila: {bank["written"]} regular_vox .stream files (all {bank["ids"]} ids minus {bank["vorbis"]} Vorbis, covered by the optional hybrid BeardLib <Sounds prefix="rb21"> fallback: {fallback_oggs} voicelines/mira_*.ogg + hooks/beardlib_sound_fix.lua across 12 bark events; {bank["removed_ids"]} removed, {bank["vanilla"]} left_vanilla) + {mis_written_i}/{len(mis_cuts_i)} robbers_mission_gen .stream files ({mis_vanilla_i} pending vanilla). Total {bank["written"] + mis_written_i} .stream files, 100% pure Mira MP3 (0 ME2 OGGs). Manifests: hila_stream_map.csv and hila_mission_stream_map.csv. Heard in game (user, 2026-11-25): works; expanded 2026-12-05 (D138) to 85/85 regular_vox slots, then D139 (Mira 20261205 3.7z) closed the last {mis_vanilla_i} pending mission IDs: {mis_slots_i} mission slots, {bank["written_slots"]}/{bank["written_slots"]} regular_vox slots + {mis_written_i}/{len(mis_cuts_i)} mission IDs.'),
        ('geralt_vo_rust', f'Geralt_VO_over_Rust: {geralt["shipped"]} mono 44.1 kHz Ogg Vorbis takes from Geralt-Over-Rust VO v2.zip across {geralt["shipped_slots"]} shared slots + {geralt["callouts"]} direct callout groups = {geralt["events"]} redirects on prefix="rb16". All v2 source MP3s are included in takes.csv ({geralt["rows"]} takes); the 2 event-less cop.drop takes ship nowhere. The old Geralt archive is not active. BeardLib <Sounds> + hooks/beardlib_sound_fix.lua keeps XAudio buffers alive across Setup:unload_packages into heists. Extract into PAYDAY 2/assets/mod_overrides/Geralt VO over Rust/ (or mods/). Uncovered Rust lines stay vanilla.'),
        ('geralt_pack', 'Geralt_VO_over_Rust_Stream (historical): 315 .stream files for the 29 slots the set carries (alternate takes civ.down (2..4), mask.go (2), inspire.faster (2) left unused). Retired and deleted from dist/ 2026-11-28 (D89); superseded by Geralt_VO_over_Rust (D99).'),
        ('arivus_pack', 'Arivus over Old Hoxton: 324 .stream files — 18 slots the set carries plus call_teammate.hey_you, which plays the GERALT \'Hoxton.\' callout (borrowed per the user\'s 2026-11-25 decision); that slot is Geralt\'s voice. The pack otherwise is Arivus\'s. Caveat: Old Hoxton is on the shared bank, so the pack replaces the line for every heister on regular_vox, not for Hoxton alone. Retired and deleted from dist/ 2026-11-28 (D89); never heard in game.'),
        ('rekey', 'voice_lines_vox/packs/rust_geralt/char_rust_ids.csv maps all 1,085 primary char_rust IDs across 75/85 slots from Whisper-small transcripts (tools/map_char_rust_slots.py) — the id -> line map is FILLED, not pending. What is still missing is (a) in-game ear/event verification of the bank (D71/D76) and (b) a builder: the stream builder that carried --bank char_rust was pruned in D120, so the re-key needs a new builder before it can build. Rust currently ships via BeardLib <Sounds> event redirects (Geralt_VO_over_Rust, D99); the mission-bank route is scoped in docs/pd2-las/MISSION_VO_ROUTE.md (D143).'),
    ]
    return KV_FIELDS, [dict(key=k, value=v) for k, v in B]

COV_FIELDS = ['metric', 'value', 'note']

def tab_coverage(data, stats):
    bank = hila_bank(data)
    geralt = geralt_pack_stats()
    removed = data['hila'][3]
    comm = read_csv(SHEETS / 'regular_vox.csv')
    top = stats['regular_top_speakers']
    R = [
        ('scope — active heisters', 'Hoxton, Hila, Rust, Sydney, Clover', 'pruned 2026-12-04: other heisters (including Houston and Bodhi), Tokoyami Hila.7z, and legacy Marine char_rust/transcripts removed'),
        ('regular_vox — community slice held', f"{stats['comm_regular_rows']:,} rows ({top})", f"pruned from the raw 20,404-row upstream export to kept heisters; {stats['comm_regular_review']} rows carry needs_review"),
        ('regular_vox — workbook total (with hila-dlc-bank)', f"{stats['regular_rows']:,} / {stats['regular_distinct']:,} distinct ids", f"{stats['comm_regular_rows']:,} community-export rows + {stats['hila_rows']} hila-dlc-bank rows"),
        (f'regular_vox ∩ Hila pack bank ({bank["ids"]})', '0', f'MEASURED: the pack bank\'s {bank["ids"]} ids appear nowhere in the community export — the export is a different bank than the one the packs write (finding F1)'),
        ('Hila pack bank — in this workbook', f"{stats['hila_rows']} rows, all {bank['ids']} ids", "the original sheet's 887 rows had 885 ids (two rows repeated an id); the two corrections in shared/cuts.csv make it 887 distinct ids, all hila-dlc-bank rows"),
        ('Hila pack bank — written / left vanilla', f"{bank['written']} written · {bank['vorbis']} Vorbis · {bank['removed_ids']} removed-slot ({len(removed)} slots) · {bank['vanilla']} left vanilla on purpose", 'the pack writes one .stream per written id; every other id plays the vanilla Hila line (R3); the manifest names the reason per id'),
        ('robbers_mission_gen — community slice held', f"{stats['comm_rob_rows']:,} rows", 'pruned from the raw 5,499-row upstream export to Hoxton, Hila, Rust, Sydney, Clover + unnamed IDs in Rust/Sydney/Hila primary reference archives'),
        ('robbers_mission_gen — workbook total', f"{stats['rob_rows']:,} / {stats['rob_distinct']:,} distinct ids", f"{stats['rob_rows'] - stats['rob_no_text']:,} rows carry community text after Sydney .docx backfill; {stats['rob_no_text']:,} lack community text (Whisper-small drafts cover all primary Rust/Hila/Sydney mission WAVs)"),
        ('robbers_mission_gen — primary reference archives', f"Hila {stats['rob_ref_hila']} ({stats['rob_ref_hila_in_sheet']} in kept sheet) · Rust {stats['rob_ref_rust']} ({stats['rob_ref_rust_in_sheet']} in kept sheet) · Sydney {stats['rob_ref_sydney']} ({stats['rob_ref_sydney_in_sheet']} in kept sheet)", 'primary WAVs inventoried in shared/reference_audio_inventory.csv'),
        ('char_rust — primary bank', f"{stats['char_rust']:,} ids", f"primary Rust archive (Rust-20261204T164847Z-1-001.7z.*); 0 shared with community regular_vox; {len(stats['char_rust_rob_overlap'])} shared with kept robbers_mission_gen ({', '.join(stats['char_rust_rob_overlap']) or 'none'})"),
        ('char_rust — slot mapping', f"{stats['char_rust_mapped']:,} / {stats['char_rust']:,} ids ({stats['char_rust_mapped_slots']}/{stats['slots_total']} slots)", 'packs/rust_geralt/char_rust_ids.csv via tools/map_char_rust_slots.py; the 10 unmapped slots are 5 original ones (call_teammate.rust, mark.medic, kill.medic, mark.captain, civ.nophone) + 5 D138 Hila sub-slots — Rust has no line in them, so they are additions, not misses'),
        ('char_rust — Whisper small transcripts', f"{stats['rust_char_asr_nonempty']:,} of {stats['rust_char_asr_total']:,} non-empty", 'faster-whisper small (ct2 int8, en) via tools/transcribe_rust_whisper.py'),
        ('char_hila — Whisper small transcripts', f"{stats['hila_char_asr_nonempty']:,} of {stats['hila_char_asr_total']:,} non-empty", f"compared with shared/cuts.csv hila_speech: {stats['hila_char_match']['high']} high, {stats['hila_char_match']['partial']} partial, {stats['hila_char_match']['low']} low"),
        ('char_sydney — Whisper small transcripts', f"{stats['sydney_char_asr_nonempty']:,} of {stats['sydney_char_asr_total']:,} non-empty", f"compared with Sydney .docx/CSV text: {stats['sydney_char_match']['high']} high, {stats['sydney_char_match']['partial']} partial, {stats['sydney_char_match']['low']} low"),
        ('robbers_mission_gen — Whisper small transcripts', f"Rust {stats['rust_rob_asr_nonempty']}/{stats['rust_rob_asr_total']} · Hila {stats['hila_rob_asr_nonempty']}/{stats['hila_rob_asr_total']} · Sydney {stats['sydney_rob_asr_nonempty']}/{stats['sydney_rob_asr_total']}", f"Rust vs sheet: {stats['rust_rob_match']['high']} high / {stats['rust_rob_match']['partial']} partial / {stats['rust_rob_match']['low']} low / {stats['rust_rob_match']['no-text']} no-text; Hila vs sheet: {stats['hila_rob_match']['high']}h/{stats['hila_rob_match']['partial']}p/{stats['hila_rob_match']['low']}l/{stats['hila_rob_match']['no-text']}nt; Sydney vs docx/sheet: {stats['sydney_rob_match']['high']}h/{stats['sydney_rob_match']['partial']}p/{stats['sydney_rob_match']['low']}l/{stats['sydney_rob_match']['no-text']}nt; Hoxton/Clover reference WAVs in hoxton_clover tab"),
        ('reference inventory — 5 archives', f"{stats['ref_inv_total']:,} WAV members", f"shared/reference_audio_inventory.csv: Rust {stats['ref_inv_rust_char']:,}+{stats['ref_inv_rust_rob']} · Sydney {stats['ref_inv_sydney_char']:,}+{stats['ref_inv_sydney_rob']} · Hila {stats['ref_inv_hila_char']}+{stats['ref_inv_hila_rob']} · Hoxton {stats['ref_inv_hoxton']} · Clover {stats['ref_inv_clover']}"),
        ('Hoxton/Clover — Whisper small drafts', f"Hoxton {stats['hoxton_asr_nonempty']}/{stats['hoxton_asr_total']} · Clover {stats['clover_asr_nonempty']}/{stats['clover_asr_total']}", f"hoxton_clover tab: {stats['hoxton_clover_mission_labels']} community mission-text labels for comparison; archive folder is not a validated runtime bank"),
        ('char_sydney — CSV', f"{stats['sydney_csv']:,} ids (0 needs_review)", 'the complete written-up dedicated bank'),
        ('char_sydney — .docx', f"{stats['sydney_docx']:,} ids (a fuller sheet, not a duplicate; table 0 only — table 1 is mission chatter, in the robbers tab)", f"{stats['sydney_docx_only']} ids beyond the CSV; overlap with CSV is 1,036; {stats['sydney_csv_only']} CSV-only id"),
        ('char_sydney — .pdf', f"{stats['sydney_pdf']:,} ids", 'printed edition of the .docx (both tables); the char_sydney tab holds the char_sydney share; text not re-parsed'),
        ('char_sydney — union in this workbook', f"{stats['sydney_union']:,} ids", 'what the char_sydney tab holds; flags say which source has each'),
        ('char_sydney — pdf-only ids (no line text anywhere)', str(stats['sydney_pdf_only']), 'the print adds no id beyond the .docx; flags only'),
        ('robbers_mission_gen — Sydney .docx lines', f"{stats['sydney_rob_docx']} rows ({stats['sydney_rob_backfilled']} backfilled community audio-only rows, {stats['sydney_rob_new']} new id)", 'Sydney-voiced mission chatter from the same .docx; 223 of the 224 sit in the community export'),
        ('packs — Miranda_Lawson_VO_over_Hila_Stream', f"{bank['written'] + stats['hila_mission_written']} .stream files ({bank['written']} regular_vox + {stats['hila_mission_written']} robbers_mission_gen) + {stats['hila_fallback_oggs']} .ogg · {bank['written_slots']} regular_vox + {stats['hila_mission_slots']} mission slots", f"heard in game 2026-11-25 (user): works; D138 (Mira 20261205 2.7z) + D139 (Mira 20261205 3.7z) — 100% pure Mira MP3 (0 ME2 OGGs, 0 regular_vox left_vanilla, {stats['hila_mission_vanilla']} mission pending vanilla)"),
        ('packs — Geralt_VO_over_Rust', f"{geralt['shipped']} .ogg files · {geralt['shipped_slots']} shared slots + {geralt['callouts']} direct callout groups · {geralt['events']} event redirects on rb16", f'BeardLib <Sounds> + Lua XAudio lifecycle fix (D99); all v2 tracks keep their takes rows, {geralt["shipped"]} ship (the {geralt["rows"] - geralt["shipped"]} event-less cop.drop takes ship nowhere); uncovered Rust lines stay vanilla'),
        ('packs — Geralt_VO_over_Rust_Stream', '315 .stream files · 29 slots', 'RETIRED 2026-11-28: deleted from dist/ (D89); never heard in game'),
        ('packs — Arivus_VO_over_Hoxton_Stream', '324 .stream files · 19 slots (18 + call_teammate.hey_you)', 'RETIRED 2026-11-28: deleted from dist/ (D89); never heard in game; carried the borrowed Geralt callout'),
        ('machine transcription — engines', 'faster-whisper small (ct2 int8, en + ru)', f'Whisper small (pinned npm weights, D129) transcribed all {stats["transcripts_total"]:,} rows in shared/transcripts.csv ({stats["primary_asr_total"]:,} reference WAVs across Rust, Hila, Sydney, Hoxton, Clover + {stats["pack_transcripts_total"]} voice-pack MP3s across LAWSON VOICE, Mira batches 1–3 EN, and Geralt-Over-Rust VO v2 RU; {stats["pack_pocketsphinx_total"]} pocketsphinx rows remain)'),
        ('machine transcription — total rows', f"{stats['transcripts_total']:,} files, {stats['transcripts_done']:,} non-empty", f"Rust ({stats['rust_asr_total']:,}) + Hila ({stats['hila_asr_total']:,}) + Sydney ({stats['sydney_asr_total']:,}) + Hoxton ({stats['hoxton_asr_total']:,}) + Clover ({stats['clover_asr_total']:,}) + voice-pack takes (Lawson {stats['mira_lawson_asr_total']}, Mira 2026.12.05 {stats['mira_2026_asr_total']}, Mira 20261205 2 {stats['mira_2026_b2_asr_total']}, Mira 20261205 3 {stats['mira_2026_b3_asr_total']}, Mira 2026-12-10 {stats['mira_2026_12_10_asr_total']}, Geralt {stats['geralt_asr_total']})"),
        ('Miranda source oggs — transcribed', '866/866 (whisper + hand corrections)', 'packs/hila_miranda/source_transcripts.csv; corrected_transcript is the text of record'),
        ('needs_review — regular_vox rows', str(sum(1 for r in comm if r['needs_review'] in ('true', 'yes'))), 'community flags'),
        ('needs_review — robbers_mission_gen rows', str(sum(1 for r in read_csv(SHEETS / 'robbers_mission_gen.csv') if r['needs_review'] in ('true', 'yes'))), f"sheet flags ({stats['rob_review']} flagged in workbook tab incl. Sydney .docx backfills and archive-only IDs)"),
        ('needs_review — char_sydney rows', '0', 'complete bank'),
    ]
    return COV_FIELDS, [dict(metric=m, value=str(v), note=n) for m, v, n in R]

TEXT_WRAP_TABS = {'README', 'SOURCES', 'format', 'install', 'coverage'}

def build_all(emit_xlsx=True, out_dir: Path = OUT_DIR, out_xlsx: Path = OUT_XLSX, sqlite_path: Path | None = None):
    hila = load_hila()
    targets = load_targets()
    transcripts, by_id = load_transcripts()
    comm_reg = read_csv(SHEETS / 'regular_vox.csv')
    comm_rob = read_csv(SHEETS / 'robbers_mission_gen.csv')
    speakers_nonempty: dict[str, int] = {}
    blank_who = 0
    for r in comm_reg:
        who = (r.get('who') or '').strip()
        if who:
            speakers_nonempty[who] = speakers_nonempty.get(who, 0) + 1
        else:
            blank_who += 1
    top_speakers = ' · '.join(
        f"{k} {v:,}" for k, v in sorted(speakers_nonempty.items(), key=lambda kv: -kv[1])[:3]
    )
    hila_takes_mp3 = [r for r in read_csv(HILA_PACK / 'takes.csv') if r.get('source_file', '').endswith('.mp3')]
    hila_mis_cuts = read_csv(HILA_PACK / 'mission_cuts.csv') if (HILA_PACK / 'mission_cuts.csv').exists() else []
    hila_mis_takes = read_csv(HILA_PACK / 'mission_takes.csv') if (HILA_PACK / 'mission_takes.csv').exists() else []
    all_mira_takes_mp3 = hila_takes_mp3 + [r for r in hila_mis_takes if r.get('source_file', '').endswith('.mp3')]
    lawson_files = {Path(t['source_file']).name for t in transcripts if t['source_archive'] == 'LAWSON VOICE (PAYDAY 2).7z'}
    mira_2026_files = {Path(t['source_file']).name for t in transcripts if t['source_archive'] == 'Mira 2026.12.05.7z.001'}
    mira_2026_b2_files = {Path(t['source_file']).name for t in transcripts if t['source_archive'] == 'Mira 20261205 2.7z'}
    mira_2026_b3_files = {Path(t['source_file']).name for t in transcripts if t['source_archive'] == 'Mira 20261205 3.7z'}
    mira_2026_12_10_files = {Path(t['source_file']).name for t in transcripts if t['source_archive'] == 'Mira 2026-12-10.7z'}
    ref_inv_path = SHARED / 'reference_audio_inventory.csv'
    ref_inv = read_csv(ref_inv_path) if ref_inv_path.exists() else []
    ref_counts: dict[tuple[str, str], int] = {}
    for r in ref_inv:
        k = (r['character'], r['archive_folder'])
        ref_counts[k] = ref_counts.get(k, 0) + 1
    stats = {'transcripts_total': len(transcripts),
             'transcripts_done': sum(1 for t in transcripts if t['transcript']),
             'transcripts_vorbis': sum(1 for t in transcripts if t['fmt'] == 'vorbis'),
             'arivus_mp3s': sum(1 for t in transcripts if t['source_archive'] == 'ARIVUS VOICE (PAYDAY 2).zip'),
             'comm_regular_rows': len(comm_reg),
             'comm_regular_review': sum(1 for r in comm_reg if r.get('needs_review') in ('true', 'yes')),
             'comm_rob_rows': len(comm_rob),
             'regular_speakers': len(speakers_nonempty),
             'regular_blank_who': blank_who,
             'regular_top_speakers': top_speakers,
             'slots_total': len(read_csv(SHARED / 'slots.csv')),
             'mira_mp3_total': len(hila_takes_mp3),
             'mira_lawson_shipped': sum(1 for r in all_mira_takes_mp3 if Path(r['source_file']).name in lawson_files),
             'mira_lawson_unique': len({Path(r['source_file']).name for r in all_mira_takes_mp3 if Path(r['source_file']).name in lawson_files}),
             'mira_2026_shipped': sum(1 for r in all_mira_takes_mp3 if Path(r['source_file']).name in mira_2026_files),
             'mira_2026_unique': len({Path(r['source_file']).name for r in all_mira_takes_mp3 if Path(r['source_file']).name in mira_2026_files}),
             'mira_2026_b2_unique': len({Path(r['source_file']).name for r in all_mira_takes_mp3 if Path(r['source_file']).name in mira_2026_b2_files}),
             'mira_2026_b3_unique': len({Path(r['source_file']).name for r in all_mira_takes_mp3 if Path(r['source_file']).name in mira_2026_b3_files}),
             'mira_2026_12_10_unique': len({Path(r['source_file']).name for r in all_mira_takes_mp3 if Path(r['source_file']).name in mira_2026_12_10_files}),
             'mira_mp3_match': sum(1 for r in hila_takes_mp3 if r.get('verdict') == 'MATCH'),
             'mira_mp3_partial': sum(1 for r in hila_takes_mp3 if r.get('verdict') == 'PARTIAL'),
             'hila_mission_total': len(hila_mis_cuts),
             'hila_mission_written': sum(1 for r in hila_mis_cuts if r.get('left_vanilla') == 'false'),
             'hila_mission_vanilla': sum(1 for r in hila_mis_cuts if r.get('left_vanilla') != 'false'),
             'hila_mission_takes': len(hila_mis_takes),
             'hila_mission_slots': len({r['slot'] for r in hila_mis_cuts
                                        if r.get('left_vanilla') == 'false' and r['slot'].startswith('mission.')}),
             'hila_mission_reuse_slots': len({r['slot'] for r in hila_mis_cuts
                                              if r.get('left_vanilla') == 'false' and not r['slot'].startswith('mission.')}),
             'hila_mission_match': sum(1 for r in hila_mis_takes if r.get('verdict') == 'MATCH'),
             'hila_mission_partial': sum(1 for r in hila_mis_takes if r.get('verdict') == 'PARTIAL'),
             'ref_inv_total': len(ref_inv),
             'ref_inv_rust_char': ref_counts.get(('Rust', 'char_rust'), 0),
             'ref_inv_rust_rob': ref_counts.get(('Rust', 'robbers_mission_gen'), 0),
             'ref_inv_sydney_char': ref_counts.get(('Sydney', 'char_sydney'), 0),
             'ref_inv_sydney_rob': ref_counts.get(('Sydney', 'robbers_mission_gen'), 0),
             'ref_inv_hila_char': ref_counts.get(('Hila', 'char_hila'), 0),
             'ref_inv_hila_rob': ref_counts.get(('Hila', 'robbers_mission_gen'), 0),
             'ref_inv_hoxton': ref_counts.get(('Hoxton', 'Hoxton'), 0),
             'ref_inv_clover': ref_counts.get(('Clover', 'Clover'), 0),
             'char_rust_rob_overlap': sorted({r['id'] for r in targets}
                                              & {r['id'] for r in comm_rob})}
    char_rust_slots_rows = read_csv(GERALT_PACK / 'char_rust_ids.csv') if (GERALT_PACK / 'char_rust_ids.csv').exists() else []
    char_rust_slots = {r['id']: r for r in char_rust_slots_rows if r.get('id')}
    stats['char_rust_mapped'] = len(char_rust_slots)
    stats['char_rust_mapped_slots'] = len({r['slot'] for r in char_rust_slots.values() if r.get('slot')})

    data = {'hila': hila, 'targets': targets, 'transcripts': transcripts,
            'transcripts_by_id': by_id, 'ref_inv': ref_inv,
            'char_rust_slots': char_rust_slots}

    tabs = []
    def add(name, fields, rows):
        tabs.append((name, fields, rows))

    hc_fields, hc_rows = tab_hoxton_clover(data)
    add('hoxton_clover', hc_fields, hc_rows)
    stats['hoxton_clover_mission_labels'] = sum(bool(r['community_mission_text']) for r in hc_rows)

    # regular_vox first so coverage can quote it
    rv_fields, rv_rows = tab_regular_vox(data)
    add('regular_vox', rv_fields, rv_rows)
    stats['regular_rows'] = len(rv_rows)
    stats['regular_distinct'] = len({r['id'] for r in rv_rows})
    stats['hila_rows'] = sum(1 for r in rv_rows if r['hila_line'] == 'true')
    stats['hila_char_match'] = {
        k: sum(1 for r in rv_rows if r['hila_line'] == 'true' and r['hila_whisper_match'] == k)
        for k in ('high', 'partial', 'low', 'no-text')
    }

    rob_fields, rob_rows = tab_robbers(data)
    add('robbers_mission_gen', rob_fields, rob_rows)
    stats['rob_rows'] = len(rob_rows)
    stats['rob_distinct'] = len({r['id'] for r in rob_rows})
    comm_rob_ids = {r['id'] for r in comm_rob}
    stats['rob_ref_hila'] = sum(1 for r in rob_rows if r['in_ref_hila'] == 'true')
    stats['rob_ref_rust'] = sum(1 for r in rob_rows if r['in_ref_rust'] == 'true')
    stats['rob_ref_sydney'] = sum(1 for r in rob_rows if r['in_ref_sydney'] == 'true')
    stats['rob_ref_hila_in_sheet'] = sum(1 for r in rob_rows if r['in_ref_hila'] == 'true' and r['id'] in comm_rob_ids)
    stats['rob_ref_rust_in_sheet'] = sum(1 for r in rob_rows if r['in_ref_rust'] == 'true' and r['id'] in comm_rob_ids)
    stats['rob_ref_sydney_in_sheet'] = sum(1 for r in rob_rows if r['in_ref_sydney'] == 'true' and r['id'] in comm_rob_ids)
    stats['rust_rob_match'] = {
        k: sum(1 for r in rob_rows if r['rust_whisper_match'] == k)
        for k in ('high', 'partial', 'low', 'no-text')
    }
    stats['hila_rob_match'] = {
        k: sum(1 for r in rob_rows if r['hila_whisper_match'] == k)
        for k in ('high', 'partial', 'low', 'no-text')
    }
    stats['sydney_rob_match'] = {
        k: sum(1 for r in rob_rows if r['sydney_whisper_match'] == k)
        for k in ('high', 'partial', 'low', 'no-text')
    }

    syd_fields, syd_rows = tab_sydney(data)
    add('char_sydney', syd_fields, syd_rows)
    stats['sydney_csv'] = sum(1 for r in syd_rows if r['in_csv'] == 'true')
    stats['sydney_docx'] = sum(1 for r in syd_rows if r['in_docx'] == 'true')
    stats['sydney_pdf'] = sum(1 for r in syd_rows if r['in_pdf'] == 'true')
    stats['sydney_union'] = len(syd_rows)
    stats['sydney_char_match'] = {
        k: sum(1 for r in syd_rows if r['whisper_match'] == k)
        for k in ('high', 'partial', 'low', 'no-text')
    }
    stats['sydney_pdf_only'] = sum(1 for r in syd_rows
                                   if r['in_pdf'] == 'true' and r['in_docx'] != 'true' and r['in_csv'] != 'true')
    stats['sydney_csv_only'] = sum(1 for r in syd_rows if r['in_csv'] == 'true' and r['in_docx'] != 'true')
    stats['sydney_docx_only'] = sum(1 for r in syd_rows if r['in_docx'] == 'true' and r['in_csv'] != 'true')
    stats['sydney_rob_docx'] = sum(1 for r in rob_rows if r['sydney_docx'] == 'true')
    stats['sydney_rob_backfilled'] = sum(1 for r in rob_rows
                                         if r['sydney_docx'] == 'true' and 'backfilled' in (r['note'] or ''))
    stats['sydney_rob_new'] = sum(1 for r in rob_rows
                                  if r['sydney_docx'] == 'true' and 'only in the Sydney .docx' in (r['note'] or ''))
    stats['rob_no_text'] = sum(1 for r in rob_rows if not r['what'].strip())
    stats['rob_review'] = sum(1 for r in rob_rows if r.get('needs_review') in ('true', 'yes'))

    stats['char_rust'] = len(targets)
    def _asr_stats(archive, bank):
        sub = [t for t in transcripts if t['source_archive'] == archive and t['bank'] == bank]
        return len(sub), sum(1 for t in sub if t['transcript'].strip())
    stats['rust_char_asr_total'], stats['rust_char_asr_nonempty'] = _asr_stats(RUST_ARCHIVE, 'char_rust')
    stats['rust_rob_asr_total'], stats['rust_rob_asr_nonempty'] = _asr_stats(RUST_ARCHIVE, 'robbers_mission_gen')
    stats['hila_char_asr_total'], stats['hila_char_asr_nonempty'] = _asr_stats(HILA_ARCHIVE, 'char_hila')
    stats['hila_rob_asr_total'], stats['hila_rob_asr_nonempty'] = _asr_stats(HILA_ARCHIVE, 'robbers_mission_gen')
    stats['sydney_char_asr_total'], stats['sydney_char_asr_nonempty'] = _asr_stats(SYDNEY_ARCHIVE, 'char_sydney')
    stats['sydney_rob_asr_total'], stats['sydney_rob_asr_nonempty'] = _asr_stats(SYDNEY_ARCHIVE, 'robbers_mission_gen')
    stats['rust_asr_total'] = stats['rust_char_asr_total'] + stats['rust_rob_asr_total']
    stats['hila_asr_total'] = stats['hila_char_asr_total'] + stats['hila_rob_asr_total']
    stats['sydney_asr_total'] = stats['sydney_char_asr_total'] + stats['sydney_rob_asr_total']
    stats['hoxton_asr_total'], stats['hoxton_asr_nonempty'] = _asr_stats(HOXTON_ARCHIVE, 'Hoxton')
    stats['clover_asr_total'], stats['clover_asr_nonempty'] = _asr_stats(CLOVER_ARCHIVE, 'Clover')
    stats['primary_asr_total'] = sum(stats[f'{ch}_asr_total'] for ch in
                                     ('rust', 'hila', 'sydney', 'hoxton', 'clover'))
    stats['mira_lawson_asr_total'] = sum(1 for t in transcripts if t['source_archive'] == 'LAWSON VOICE (PAYDAY 2).7z')
    stats['mira_2026_asr_total'] = sum(1 for t in transcripts if t['source_archive'] == 'Mira 2026.12.05.7z.001')
    stats['mira_2026_b2_asr_total'] = sum(1 for t in transcripts if t['source_archive'] == 'Mira 20261205 2.7z')
    stats['mira_2026_b3_asr_total'] = sum(1 for t in transcripts if t['source_archive'] == 'Mira 20261205 3.7z')
    stats['mira_2026_12_10_asr_total'] = sum(1 for t in transcripts if t['source_archive'] == 'Mira 2026-12-10.7z')
    # one fallback ogg per take of the seven Wwise-Vorbis slots (D141: 35, was 7)
    _vorbis_slots = {r['slot'] for r in read_csv(SHARED / 'cuts.csv') if r.get('vorbis') == 'true'}
    _slot_n: dict[str, int] = {}
    for r in read_csv(HILA_PACK / 'takes.csv'):
        _slot_n[r['slot']] = _slot_n.get(r['slot'], 0) + 1
    stats['hila_fallback_oggs'] = sum(_slot_n.get(s, 0) for s in _vorbis_slots)
    stats['geralt_asr_total'] = sum(1 for t in transcripts if t['source_archive'] == 'Geralt-Over-Rust VO v2.zip')
    geralt_takes = read_csv(GERALT_PACK / 'takes.csv')
    stats['geralt_takes'] = len(geralt_takes)
    stats['geralt_slots'] = len({r['slot'] for r in geralt_takes if r.get('kind') == 'slot'})
    stats['geralt_callout_groups'] = len({r['slot'] for r in geralt_takes if r.get('kind') == 'callout'})
    stats['geralt_events'] = len({e for r in geralt_takes for e in r.get('event_ids', '').split('|') if e})
    _geralt_shipped = [r for r in geralt_takes if r.get('event_ids')]
    stats['geralt_shipped'] = len(_geralt_shipped)
    stats['geralt_take_match'] = sum(1 for r in geralt_takes if r.get('verdict') == 'MATCH')
    stats['geralt_take_partial'] = sum(1 for r in geralt_takes if r.get('verdict') == 'PARTIAL')
    stats['geralt_shipped_match'] = sum(1 for r in _geralt_shipped if r.get('verdict') == 'MATCH')
    stats['geralt_shipped_partial'] = sum(1 for r in _geralt_shipped if r.get('verdict') == 'PARTIAL')
    stats['pack_transcripts_total'] = len(transcripts) - stats['primary_asr_total']
    stats['pack_pocketsphinx_total'] = sum(1 for t in transcripts if 'pocketsphinx' in (t.get('engine') or '').lower())

    cr_fields, cr_rows = tab_char_rust(data)
    add('char_rust', cr_fields, cr_rows)

    slot_fields, slot_rows = tab_slots(data)
    add('slots', slot_fields, slot_rows)
    pack_fields, pack_rows = tab_packs(data)
    add('packs', pack_fields, pack_rows)
    fmt_fields, fmt_rows = tab_format(data)
    add('format', fmt_fields, fmt_rows)
    add('install', KV_FIELDS, tab_install(data)[1])
    call_fields, call_rows = tab_callouts()
    add('heister_callouts', call_fields, call_rows)
    call_events = [r['event'] for r in call_rows if r['event']]
    stats['callouts_rows'] = len(call_rows)
    stats['callouts_events'] = len(call_events)
    stats['callouts_distinct_events'] = len(set(call_events))
    stats['callouts_notes'] = len(call_rows) - len(call_events)
    mir_fields, mir_rows = tab_miranda_transcripts()
    add('miranda_transcripts', mir_fields, mir_rows)
    cov_fields, cov_rows = tab_coverage(data, stats)
    add('coverage', cov_fields, cov_rows)
    add('transcripts', TRANSCRIPT_FIELDS, transcripts)
    add('README', KV_FIELDS, tab_readme(data, stats)[1])
    add('SOURCES', SOURCES_FIELDS, tab_sources(data, stats)[1])

    # reorder: README first
    order = ['README', 'SOURCES', 'hoxton_clover', 'regular_vox', 'robbers_mission_gen', 'char_sydney',
             'char_rust', 'slots', 'packs', 'format', 'install', 'heister_callouts',
             'miranda_transcripts', 'coverage', 'transcripts']
    by_name = {n: (f, r) for n, f, r in tabs}
    tabs = [(n, *by_name[n]) for n in order]

    out_dir.mkdir(exist_ok=True)
    for name, fields, rows in tabs:
        if name not in EXCEL_ONLY_TABS:
            write_csv(out_dir / (name.lower() + '.csv'), rows, fields)
    if emit_xlsx:
        write_xlsx(out_xlsx, tabs)
    if sqlite_path is not None:
        write_sqlite(sqlite_path, tabs)
    for name, fields, rows in tabs:
        print(f"{name}: {len(rows)} rows")


def write_sqlite(path: Path, tabs) -> Path:
    """Export normalized working tables + joined views to a relational SQLite database."""
    import sqlite3

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.executescript(
            """
            CREATE TABLE slots (
                slot TEXT PRIMARY KEY,
                uses INTEGER NOT NULL,
                cut_line TEXT NOT NULL,
                hila_category TEXT NOT NULL,
                event_ids TEXT NOT NULL,
                event_note TEXT NOT NULL,
                clip_text TEXT NOT NULL,
                score REAL,
                rationale TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('kept', 'removed', 'replaced_tts')),
                old_source_file TEXT NOT NULL,
                old_t_start REAL,
                old_t_end REAL,
                old_clip_text TEXT NOT NULL,
                removed_reason TEXT NOT NULL,
                removed_date TEXT NOT NULL
            );
            CREATE TABLE cuts (
                id TEXT PRIMARY KEY,
                sheet_id TEXT NOT NULL,
                hila_speech TEXT NOT NULL,
                hila_category TEXT NOT NULL,
                intent TEXT NOT NULL,
                slot TEXT NOT NULL REFERENCES slots(slot),
                cut_line TEXT NOT NULL,
                words INTEGER NOT NULL,
                overlap_with_original REAL,
                vorbis TEXT NOT NULL CHECK (vorbis IN ('true', 'false')),
                vorbis_note TEXT NOT NULL,
                left_vanilla TEXT NOT NULL CHECK (left_vanilla IN ('true', 'false')),
                vanilla_reason TEXT NOT NULL,
                correction_evidence TEXT NOT NULL
            );
            CREATE TABLE hila_miranda_source_transcripts (
                source_file TEXT PRIMARY KEY,
                duration_s REAL NOT NULL,
                n_phrases INTEGER NOT NULL,
                phrases TEXT NOT NULL,
                whisper_transcript TEXT NOT NULL,
                corrected_transcript TEXT NOT NULL,
                changed TEXT NOT NULL CHECK (changed IN ('true', 'false'))
            );
            CREATE TABLE hila_miranda_takes (
                slot TEXT NOT NULL REFERENCES slots(slot),
                kind TEXT NOT NULL,
                take_index INTEGER NOT NULL,
                source_file TEXT NOT NULL,
                t_start REAL,
                t_end REAL,
                splits TEXT NOT NULL,
                cut_line TEXT NOT NULL,
                clip_text TEXT NOT NULL,
                note TEXT NOT NULL,
                n_ids INTEGER NOT NULL,
                example_id TEXT NOT NULL,
                duration_s REAL NOT NULL,
                whisper_transcript TEXT NOT NULL,
                avg_logprob REAL NOT NULL,
                no_speech_prob REAL NOT NULL,
                verdict TEXT NOT NULL,
                whisper_note TEXT NOT NULL,
                PRIMARY KEY (slot, take_index)
            );
            CREATE TABLE rust_geralt_takes (
                slot TEXT NOT NULL,
                kind TEXT NOT NULL CHECK (kind IN ('slot', 'callout')),
                take_index INTEGER NOT NULL,
                source_file TEXT NOT NULL,
                t_start REAL,
                t_end REAL,
                splits TEXT NOT NULL,
                cut_line TEXT NOT NULL,
                clip_text TEXT NOT NULL,
                note TEXT NOT NULL,
                n_ids INTEGER NOT NULL,
                example_id TEXT NOT NULL,
                duration_s REAL NOT NULL,
                whisper_transcript TEXT NOT NULL,
                avg_logprob REAL NOT NULL,
                no_speech_prob REAL NOT NULL,
                verdict TEXT NOT NULL,
                whisper_note TEXT NOT NULL,
                prefix TEXT NOT NULL,
                sound_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                ogg_name TEXT NOT NULL,
                event_ids TEXT NOT NULL,
                PRIMARY KEY (slot, take_index)
            );
            CREATE TABLE rust_geralt_char_rust_ids (
                slot TEXT NOT NULL REFERENCES slots(slot),
                id TEXT PRIMARY KEY,
                named_by TEXT NOT NULL
            );
            CREATE TABLE hila_miranda_mission_cuts (
                id TEXT PRIMARY KEY,
                hila_speech TEXT NOT NULL,
                slot TEXT NOT NULL,
                cut_line TEXT NOT NULL,
                left_vanilla TEXT NOT NULL CHECK (left_vanilla IN ('true', 'false')),
                vanilla_reason TEXT NOT NULL
            );
            CREATE TABLE hila_miranda_mission_takes (
                slot TEXT NOT NULL,
                kind TEXT NOT NULL,
                take_index INTEGER NOT NULL,
                source_file TEXT NOT NULL,
                t_start REAL,
                t_end REAL,
                splits TEXT NOT NULL,
                cut_line TEXT NOT NULL,
                clip_text TEXT NOT NULL,
                note TEXT NOT NULL,
                n_ids INTEGER NOT NULL,
                example_id TEXT NOT NULL,
                duration_s REAL NOT NULL,
                whisper_transcript TEXT NOT NULL,
                avg_logprob REAL NOT NULL,
                no_speech_prob REAL NOT NULL,
                verdict TEXT NOT NULL,
                whisper_note TEXT NOT NULL,
                PRIMARY KEY (slot, take_index)
            );
            """
        )

        def _num(v, cast):
            s = (v or "").strip()
            return cast(s) if s != "" else None

        slots_rows = read_csv(SHARED / "slots.csv")
        conn.executemany(
            "INSERT INTO slots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    r["slot"], int(r["uses"]), r["cut_line"], r["hila_category"],
                    r["event_ids"], r["event_note"], r["clip_text"],
                    _num(r["score"], float), r["rationale"], r["status"],
                    r["old_source_file"], _num(r["old_t_start"], float),
                    _num(r["old_t_end"], float), r["old_clip_text"],
                    r["removed_reason"], r["removed_date"],
                )
                for r in slots_rows
            ],
        )
        cuts_rows = read_csv(SHARED / "cuts.csv")
        conn.executemany(
            "INSERT INTO cuts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    r["id"], r["sheet_id"], r["hila_speech"], r["hila_category"],
                    r["intent"], r["slot"], r["cut_line"], int(r["words"]),
                    _num(r["overlap_with_original"], float), r["vorbis"],
                    r["vorbis_note"], r["left_vanilla"], r["vanilla_reason"],
                    r["correction_evidence"],
                )
                for r in cuts_rows
            ],
        )
        src_tr = read_csv(HILA_PACK / "source_transcripts.csv")
        conn.executemany(
            "INSERT INTO hila_miranda_source_transcripts VALUES (?,?,?,?,?,?,?)",
            [
                (
                    r["source_file"], float(r["duration_s"]), int(r["n_phrases"]),
                    r["phrases"], r["whisper_transcript"], r["corrected_transcript"],
                    r["changed"],
                )
                for r in src_tr
            ],
        )
        hila_takes = read_csv(HILA_PACK / "takes.csv")
        conn.executemany(
            "INSERT INTO hila_miranda_takes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    r["slot"], r["kind"], int(r["take_index"]), r["source_file"],
                    _num(r["t_start"], float), _num(r["t_end"], float),
                    r["splits"], r["cut_line"], r["clip_text"], r["note"],
                    int(r["n_ids"]), r["example_id"], float(r["duration_s"]),
                    r["whisper_transcript"], float(r["avg_logprob"]),
                    float(r["no_speech_prob"]), r["verdict"], r["whisper_note"],
                )
                for r in hila_takes
            ],
        )
        if (HILA_PACK / "mission_cuts.csv").exists():
            conn.executemany(
                "INSERT INTO hila_miranda_mission_cuts VALUES (?,?,?,?,?,?)",
                [
                    (r["id"], r["hila_speech"], r["slot"], r["cut_line"],
                     r["left_vanilla"], r["vanilla_reason"])
                    for r in read_csv(HILA_PACK / "mission_cuts.csv")
                ],
            )
        if (HILA_PACK / "mission_takes.csv").exists():
            conn.executemany(
                "INSERT INTO hila_miranda_mission_takes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    (
                        r["slot"], r["kind"], int(r["take_index"]), r["source_file"],
                        _num(r["t_start"], float), _num(r["t_end"], float),
                        r["splits"], r["cut_line"], r["clip_text"], r["note"],
                        int(r["n_ids"]), r["example_id"], float(r["duration_s"]),
                        r["whisper_transcript"], float(r["avg_logprob"]),
                        float(r["no_speech_prob"]), r["verdict"], r["whisper_note"],
                    )
                    for r in read_csv(HILA_PACK / "mission_takes.csv")
                ],
            )
        geralt_takes = read_csv(GERALT_PACK / "takes.csv")
        conn.executemany(
            "INSERT INTO rust_geralt_takes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    r["slot"], r["kind"], int(r["take_index"]), r["source_file"],
                    _num(r["t_start"], float), _num(r["t_end"], float),
                    r["splits"], r["cut_line"], r["clip_text"], r["note"],
                    int(r["n_ids"]), r["example_id"], float(r["duration_s"]),
                    r["whisper_transcript"], float(r["avg_logprob"]),
                    float(r["no_speech_prob"]), r["verdict"], r["whisper_note"],
                    r["prefix"], r["sound_id"], r["group_id"], r["ogg_name"],
                    r["event_ids"],
                )
                for r in geralt_takes
            ],
        )
        char_rust_ids = read_csv(GERALT_PACK / "char_rust_ids.csv")
        conn.executemany(
            "INSERT INTO rust_geralt_char_rust_ids VALUES (?,?,?)",
            [(r["slot"], r["id"], r["named_by"]) for r in char_rust_ids],
        )
        for name, fields, rows in tabs:
            tname = f"view_{name.lower()}"
            cols = ", ".join(f'"{f}" TEXT' for f in fields)
            conn.execute(f'CREATE TABLE "{tname}" ({cols})')
            placeholders = ", ".join("?" for _ in fields)
            conn.executemany(
                f'INSERT INTO "{tname}" VALUES ({placeholders})',
                [[str(r.get(f, "")) for f in fields] for r in rows],
            )
        conn.commit()
    finally:
        conn.close()
    return path

def write_xlsx(path, tabs):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    import datetime
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, fields, rows in tabs:
        ws = wb.create_sheet(name)
        ws.append(fields)
        for row in rows:
            ws.append([row.get(f, '') for f in fields])
        header_fill = PatternFill('solid', fgColor='263238')
        for cell in ws[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = header_fill
            cell.alignment = Alignment(vertical='center')
        ws.freeze_panes = 'A2'
        if fields != KV_FIELDS:
            ws.auto_filter.ref = ws.dimensions
        wrap = name in TEXT_WRAP_TABS
        for i, f in enumerate(fields, 1):
            width = _col_width(ws, i, wrap)
            ws.column_dimensions[get_column_letter(i)].width = width
        if wrap:
            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(wrap_text=True, vertical='top')
        ws.sheet_view.showGridLines = False
    wb.properties.title = 'PAYDAY 2 VO mods — secondary source of truth'
    wb.properties.creator = 'universal-modder (tools/build_vo_master.py)'
    wb.properties.created = datetime.datetime(2026, 11, 27)
    wb.properties.modified = datetime.datetime(2026, 11, 27)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)

def _col_width(ws, idx, wrap):
    if wrap:
        return 118 if idx == 2 else 34
    longest = len(str(ws.cell(row=1, column=idx).value or ''))
    for row in ws.iter_rows(min_row=2, max_col=idx, values_only=True):
        v = row[idx - 1]
        longest = max(longest, min(len(str(v)) if v is not None else 0, 60))
        if longest >= 60:
            break
    return min(max(longest + 2, 9), 62)

def check():
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix='vo_master_check_'))
    saved_dir = OUT_DIR
    if not saved_dir.exists() or not any(saved_dir.glob('*.csv')):
        shutil.rmtree(tmp, ignore_errors=True)
        print('voice_lines_vox/vo_master/ is missing — run `python tools/build_vo_master.py` first')
        return 1
    try:
        # explicit output paths: no module globals are mutated, so --check is pure
        build_all(emit_xlsx=False, out_dir=tmp, out_xlsx=tmp / 'vo_master.xlsx')
        bad = []
        for f in sorted(saved_dir.glob('*.csv')):
            other = tmp / f.name
            if not other.exists() or other.read_bytes() != f.read_bytes():
                bad.append(f.name)
        for f in sorted(tmp.glob('*.csv')):
            if not (saved_dir / f.name).exists():
                bad.append(f.name + ' (missing in repo)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if bad:
        print('vo_master CSVs out of date:', ', '.join(bad))
        return 1
    print('vo_master: CSVs up to date (xlsx is rebuilt from the same rows)')
    return 0

if __name__ == "__main__":
    sys.exit(main())
