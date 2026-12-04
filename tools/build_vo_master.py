#!/usr/bin/env python3
"""Build `voice_lines_vox/vo_master.xlsx`: the secondary source of truth for PD2 VO working data.

    python tools/build_vo_master.py            # rebuild the workbook + the per-tab CSVs
    python tools/build_vo_master.py --asr      # also re-transcribe every audio source (pocketsphinx)
    python tools/build_vo_master.py --check    # exit 1 if the tracked outputs are out of date

The workbook joins the earlier voice-line sources onto rows by id: the
community sheets (imported by ``tools/import_voiceline_sheet.py`` into ``voice_lines_vox/shared/sheets/``),
the measured ``char_rust`` ids (``voice_lines_vox/shared/char_rust_dedicated.csv``), Hila's unified
cut/slot tables (``shared/cuts.csv``, ``shared/slots.csv``, and ``packs/hila_miranda/takes.csv``),
Geralt's takes (``packs/rust_geralt/takes.csv``), the Sydney documents
(``references/sheets/Syndey Voicelines.docx``/``.pdf``), the Bodhi sheet
(``references/sheets/Bodhi Voicelines.zip``), the Heister callout table, and a machine transcript
of every audio file the reference packs carry (``voice_lines_vox/shared/transcripts.csv``).

Every machine transcript is an unverified draft: whisper's model hosts are unreachable from this
environment, so ``--asr`` runs **pocketsphinx** (bundled en-us model) and marks the engine in the
table. Do not treat its wording as final; treat it as a reading aid, flagged for review.

``--asr`` needs the reference archives extracted: it does that itself into
``build/vo-master/`` (a few hundred MB of scratch, gitignored), then decodes each ``.stream``
with ``tools/pd2-las/wwise_ima.py`` (the 27 Wwise Vorbis ids cannot be decoded here and are
recorded as such), and each ``.ogg``/``.mp3`` with the ffmpeg that ``imageio-ffmpeg`` ships.

The default build reads only tracked files plus ``shared/transcripts.csv``; it needs ``openpyxl``,
``pypdf`` and ``python-docx`` (all in the pinned ``.venv``).
"""
from __future__ import annotations

import argparse
import csv
import io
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
        return re.findall(r"[a-z0-9']+", (s or '').lower())
    ta, tb = toks(a), toks(b)
    if not ta or not tb:
        return 0.0
    sa, sb = set(ta), set(tb)
    return len(sa & sb) / max(1, len(sa | sb))

# ----------------------------------------------------------------- ASR (--asr)

VOICE_ARCHIVES = [
    ("references/voice/Tokoyami Hila.7z", "tokoyami", "7z"),
    ("references/voice/LAWSON VOICE (PAYDAY 2).7z", "mira_takes", "7z"),
    ("references/voice/GERALT VOICE (PAYDAY 2).zip", "geralt", "zip"),
]

def _extract(archive, dst, kind):
    import py7zr
    dst = Path(dst)
    if list(dst.iterdir()) if dst.exists() else False:
        return  # reuse a populated scratch dir
    dst.mkdir(parents=True, exist_ok=True)
    if kind == "zip":
        with zipfile.ZipFile(archive) as z:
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
    rust_ded = [r for r in read_csv(SHARED / 'char_rust_dedicated.csv')]
    return rust_ded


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

REGULAR_VOX_FIELDS = ['bank_space', 'id', 'who', 'what', 'note', 'needs_review',
                      'hila_line', 'hila_speech', 'hila_category', 'intent', 'slot',
                      'cut_line', 'written_miranda',
                      'vorbis', 'removed_slot', 'removed_reason', 'left_vanilla', 'vanilla_reason',
                      'tokoyami_transcript', 'transcript_match']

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
        t = tok.get(('Tokoyami Hila.7z', 'regular_vox', id_))
        transcript = t['transcript'] if t else ''
        slot = cut.get('slot', '')
        rows.append({
            'bank_space': 'hila-dlc-bank', 'id': id_, 'who': '', 'what': '', 'note': '',
            'needs_review': 'false', 'hila_line': 'true',
            'hila_speech': speech, 'hila_category': category,
            'intent': cut.get('intent', ''), 'slot': slot, 'cut_line': cut.get('cut_line', ''),
            'written_miranda': _written_miranda(id_, slot, removed, vorbis, vanilla),
            'vorbis': 'true' if id_ in vorbis else 'false',
            'removed_slot': 'true' if slot in removed else 'false',
            'removed_reason': removed[slot]['reason'] if slot in removed else '',
            'left_vanilla': 'true' if id_ in vanilla else 'false',
            'vanilla_reason': vanilla.get(id_, ''),
            'tokoyami_transcript': transcript,
            'transcript_match': match_label(transcript, speech),
        })
    rows.sort(key=lambda r: (int(r['id']) if r['id'].isdigit() else 0, r['bank_space']))
    return REGULAR_VOX_FIELDS, rows

def _regular_row(r, id_, space, data):
    hila, cuts, sem, removed, vorbis, vanilla = data['hila']
    speech, category = hila.get(id_, ('', ''))
    cut = cuts.get(id_, {})
    t = data['transcripts_by_id'].get(('Tokoyami Hila.7z', 'regular_vox', id_))
    transcript = t['transcript'] if t else ''
    slot = cut.get('slot', '')
    return {
        'bank_space': space, 'id': id_, 'who': r['who'], 'what': r['what'],
        'note': r['note'], 'needs_review': r['needs_review'],
        'hila_line': 'true' if id_ in hila else 'false',
        'hila_speech': speech, 'hila_category': category,
        'intent': cut.get('intent', ''), 'slot': slot, 'cut_line': cut.get('cut_line', ''),
        'written_miranda': _written_miranda(id_, slot, removed, vorbis, vanilla),
        'vorbis': 'true' if id_ in vorbis else 'false' if id_ in hila else '',
        'removed_slot': 'true' if slot in removed else 'false' if id_ in hila else '',
        'removed_reason': removed[slot]['reason'] if slot in removed else '',
        'left_vanilla': 'true' if id_ in vanilla else 'false' if id_ in hila else '',
        'vanilla_reason': vanilla.get(id_, ''),
        'tokoyami_transcript': transcript,
        'transcript_match': match_label(transcript, speech or r['what']),
    }

def _written_miranda(id_, slot, removed, vorbis, vanilla):
    if id_ in vorbis or id_ in vanilla:
        return 'false'
    if slot in removed:
        return 'false'
    return 'true' if slot else ''

ROBBERS_FIELDS = ['id', 'who', 'what', 'note', 'needs_review',
                  'in_tokoyami', 'in_marine', 'transcript_tokoyami', 'transcript_marine',
                  'tokoyami_match', 'marine_match',
                  'sydney_docx', 'sydney_what', 'sydney_category', 'sydney_match']

def tab_robbers(data):
    comm = {r['id']: r for r in read_csv(SHEETS / 'robbers_mission_gen.csv')}
    _, rob_docx, _ = sydney_documents()
    rows, ids = [], set(comm)
    tok_rows = {}
    for (archive, bank, id_), t in data['transcripts_by_id'].items():
        if archive == 'Tokoyami Hila.7z' and bank == 'robbers_mission_gen':
            tok_rows.setdefault(id_, t)
    mar_rows = {}
    for (archive, bank, id_), t in data['transcripts_by_id'].items():
        if archive == 'Marine VO for Rust.7z.001' and bank == 'robbers_mission_gen':
            mar_rows.setdefault(id_, t)
    ids |= set(tok_rows) | set(mar_rows) | set(rob_docx)
    for id_ in sorted(ids, key=lambda x: int(x) if x.isdigit() else 0):
        r = comm.get(id_)
        t_tok, t_mar = tok_rows.get(id_), mar_rows.get(id_)
        comm_what = (r or {}).get('what', '')
        comm_who = (r or {}).get('who', '')
        notes = (r or {}).get('note', '')
        syn = rob_docx.get(id_)
        syn_what = syn[0] if syn else ''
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
            who, what = comm_who, comm_what
            if not r:
                notes = (notes + '; ' if notes else '') + 'audio-only row: no community line'
            needs_review, sydney_match = ((r or {}).get('needs_review', 'false') if r else 'true'), ''
        rows.append({
            'id': id_, 'who': who, 'what': what,
            'note': notes, 'needs_review': needs_review,
            'in_tokoyami': 'true' if t_tok else 'false', 'in_marine': 'true' if t_mar else 'false',
            'transcript_tokoyami': t_tok['transcript'] if t_tok else '',
            'transcript_marine': t_mar['transcript'] if t_mar else '',
            'tokoyami_match': match_label(t_tok['transcript'] if t_tok else '', what),
            'marine_match': match_label(t_mar['transcript'] if t_mar else '', what),
            'sydney_docx': 'true' if syn else 'false',
            'sydney_what': syn_what,
            'sydney_category': syn[1] if syn else '',
            'sydney_match': sydney_match,
        })
    return ROBBERS_FIELDS, rows

SYDNEY_FIELDS = ['id', 'what', 'category', 'in_csv', 'in_docx', 'in_pdf', 'note']

_SYDNEY_CACHE = None

def sydney_documents():
    global _SYDNEY_CACHE
    if _SYDNEY_CACHE is not None:
        return _SYDNEY_CACHE
    from docx import Document
    from pypdf import PdfReader
    syd_docx, rob_docx = {}, {}
    d = Document(ROOT / 'references/sheets/Syndey Voicelines.docx')
    for i, t in enumerate(d.tables):
        for row in t.rows:
            cells = [c.text.strip() for c in row.cells]
            if cells and cells[0].isdigit():
                (syd_docx if i == 0 else rob_docx)[cells[0]] = (cells[1] if len(cells) > 1 else '',
                                                                 cells[2] if len(cells) > 2 else '')
    r = PdfReader(ROOT / 'references/sheets/Syndey Voicelines.pdf')
    txt = '\n'.join((p.extract_text() or '') for p in r.pages)
    pdf_ids = set(re.findall(r'\d{5,10}', txt))
    _SYDNEY_CACHE = (syd_docx, rob_docx, pdf_ids)
    return _SYDNEY_CACHE

def tab_sydney(data):
    comm = {r['id']: r for r in read_csv(SHEETS / 'char_sydney.csv')}
    docx_rows, _, pdf_ids = sydney_documents()
    ids = set(comm) | set(docx_rows)  # the pdf is the same document's print; it adds no ids to this bank
    rows = []
    for id_ in sorted(ids, key=lambda x: int(x)):
        csv_r, doc_r = comm.get(id_), docx_rows.get(id_)
        what = (doc_r[0] if doc_r else '') or (csv_r['what'] if csv_r else '')
        category = (doc_r[1] if doc_r else '') or (csv_r['note'] if csv_r else '')
        notes = []
        if csv_r:
            if csv_r['note']:
                notes.append(csv_r['note'])
            if csv_r['needs_review'] in ('true', 'yes'):
                notes.append('needs_review')
        if id_ not in docx_rows:
            notes.append('not in the .docx')
        if id_ not in pdf_ids:
            notes.append('not in the .pdf')
        if id_ in pdf_ids and id_ not in docx_rows:
            notes.append('pdf-only id; line text unverified')
        rows.append({'id': id_, 'what': what, 'category': category,
                     'in_csv': 'true' if csv_r else 'false', 'in_docx': 'true' if doc_r else 'false',
                     'in_pdf': 'true' if id_ in pdf_ids else 'false', 'note': '; '.join(notes)})
    return SYDNEY_FIELDS, rows

CHAR_RUST_FIELDS = ['row', 'id', 'bank', 'fmt', 'rate_hz', 'channels', 'duration_s',
                    'transcript', 'slot', 'engine', 'note']

def tab_char_rust(data):
    measured = read_csv(SHARED / 'char_rust_dedicated.csv')
    tok = data['transcripts_by_id']
    rows = []
    for i, r in enumerate(measured, 1):
        id_ = r['id']
        t = tok.get(('Marine VO for Rust.7z.001', 'char_rust', id_))
        rows.append({
            'row': i, 'id': id_, 'bank': 'char_rust',
            'fmt': (t or {}).get('fmt', ''), 'rate_hz': (t or {}).get('rate_hz', ''),
            'channels': (t or {}).get('channels', ''), 'duration_s': (t or {}).get('duration_s', ''),
            'transcript': (t or {}).get('transcript', ''),
            'slot': '',
            'engine': (t or {}).get('engine', ''),
            'note': (t or {}).get('note', '') or 'measured in Marine VO for Rust.7z.001; the line each id answers is unknown — a game extraction must name it (D76)',
        })
    return CHAR_RUST_FIELDS, rows

SLOTS_FIELDS = ['slot', 'intent', 'uses', 'hila_category', 'cut_line',
                'semantic_score', 'semantic_status', 'semantic_rationale',
                'written_miranda_pack', 'removed_vanilla', 'removed_reason', 'left_vanilla_ids',
                'miranda_take', 'geralt_take']


def _miranda_take_cell(takes):
    if not takes:
        return ''
    first = takes[0].get('source_ogg', '')
    return first if len(takes) == 1 else f"{first} (+{len(takes) - 1} takes)"


def tab_slots(data):
    hila, cuts, sem, removed, vorbis, vanilla = data['hila']
    m_picks = hila_vo.load_picks()
    g_picks = {
        r['slot']: r
        for r in read_csv(GERALT_PACK / 'takes.csv')
        if r.get('kind') == 'slot' and r.get('take_index') == '1'
    }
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
            'hila_category': _first(cut['hila_category'] for cut in cuts.values() if cut['slot'] == slot) or '',
            'cut_line': _first(cut['cut_line'] for cut in cuts.values() if cut['slot'] == slot) or s.get('cut_line', ''),
            'semantic_score': s.get('score', ''),
            'semantic_status': s.get('status', ''),
            'semantic_rationale': s.get('rationale', ''),
            'written_miranda_pack': f"{written}/{len(ids)}",
            'removed_vanilla': 'true' if rem else 'false',
            'removed_reason': rem['reason'] if rem else '',
            'left_vanilla_ids': ', '.join(sorted((i for i in ids if i in vanilla), key=int)),
            'miranda_take': _miranda_take_cell(m_picks.get(slot) or []),
            'geralt_take': (g_picks.get(slot) or {}).get('source_file', ''),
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


def tab_packs(data):
    bank = hila_bank(data)
    written_m, m_slots = bank['written'], bank['written_slots']
    g, a = RETIRED_STREAM_PACKS['Geralt_VO_over_Rust_Stream'], RETIRED_STREAM_PACKS['Arivus_VO_over_Hoxton_Stream']
    rows = [
        dict(pack='Miranda_Lawson_VO_over_Hila_Stream', zip='dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip',
             route='id-keyed .stream (Wwise IMA ADPCM)', target_heister='Hila (ecp_female, switch rb21)',
             bank='regular_vox', model_switch='rb21',
             source_archive='references/voice/Голос Лоусон.7z (clips), references/voice/LAWSON VOICE (PAYDAY 2).7z (takes)',
             stream_files=written_m, slots_covered=m_slots, ids_written=written_m,
             vanilla_left=bank['ids'] - written_m, alternative='compatible with Geralt_VO_over_Rust (different route/prefix)',
             heard_in_game='yes — 2026-11-25, user reported it works',
             rebuild='make -sC tools/pd2-las voices_stream'),
        dict(pack='Geralt_VO_over_Rust', zip='dist/Geralt/Geralt_VO_over_Rust.zip',
             route='BeardLib <Sounds> + <redirect prefix="rb16"/> + Lua XAudio lifecycle fix (D99)',
             target_heister='Rust (npc_criminal_wild_1, switch rb16)',
             bank='voicelines/*.ogg (event redirects on prefix rb16)', model_switch='rb16',
             source_archive='references/voice/GERALT VOICE (PAYDAY 2).zip',
             stream_files=0, slots_covered='29 slots + 2 callouts (36 OGG takes)', ids_written='45 bark events',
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
    headers = [c.strip() for c in raw[2]] if len(raw) > 2 else []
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

BODHI_FIELDS = ['sheet', 'id', 'what', 'note']

def tab_bodhi():
    import openpyxl
    rows = []
    # read the workbook straight out of the zip into memory: --check then writes nothing
    with zipfile.ZipFile(ROOT / 'references/sheets/Bodhi Voicelines.zip') as z:
        wb = openpyxl.load_workbook(io.BytesIO(z.read('Bodhi Voicelines.xlsx')), data_only=True)
    for ws in wb.worksheets:
        if ws.title == 'Blank Sheet':
            continue
        for row in ws.iter_rows(values_only=True):
            if row and isinstance(row[0], int):
                rows.append({'sheet': ws.title, 'id': row[0],
                             'what': row[1] if len(row) > 1 and row[1] is not None else '',
                             'note': row[2] if len(row) > 2 and row[2] is not None else ''})
    rows.sort(key=lambda r: (str(r['sheet']), int(r['id'])))
    return BODHI_FIELDS, rows

MIRANDA_FIELDS = ['source_file', 'duration_s', 'n_phrases', 'phrases', 'whisper_transcript', 'corrected_transcript', 'changed']

def tab_miranda_transcripts():
    return MIRANDA_FIELDS, read_csv(HILA_PACK / 'source_transcripts.csv')

KV_FIELDS = ['key', 'value']

def tab_readme(data, stats):
    bank = hila_bank(data)
    removed = data['hila'][3]
    B = [
        ('title', 'PAYDAY 2 VO mods — secondary source of truth'),
        ('source_precedence', 'Primary audio references: the Rust, Sydney, Hila and Houston archives in references/voice/. This workbook is the secondary source of truth for consolidated VO working data; when it conflicts with verified primary audio, the audio takes precedence. The workbook predates those archives and does not yet ingest their inventory. See voice_lines_vox/REFERENCE_ANALYSIS.md and ROW_AUDIT.md.'),
        ('verification', 'Secondary status does not make every row verified. Community text, machine transcripts, ID joins, bank paths and event mappings require independent verification. Do not change builders based on unverified comparisons; edit generator inputs and rebuild rather than hand-editing this workbook or its CSV mirrors.'),
        ('built', "2026-12-04 by tools/build_vo_master.py (make -sC tools/pd2-las voices_master); first built 2026-11-28. Do not hand-edit this workbook or the CSVs beside it; change the tool or the sources and rebuild."),
        ('what_this_is', f'Working views of earlier voice-line sources — the community sheets (imported in full), Hila\'s {bank["ids"]}-line bank, the shipped .stream pack, the Sydney and Bodhi documents, the event-name callout table — joined on the id, with machine transcripts of every audio file the reference packs carry. It replaces docs/pd2-voice-mod-install.md, docs/pd2-voice-stream-tables.md and docs/tokoyami-hila-voice-mod-analysis.md, which were deleted on 2026-11-28. The decisions live on in docs/pd2-las/DECISIONS.md.'),
        ('', ''),
        ('RULES', ''),
        ('R1', 'THE ID IS THE HANDLE. Wwise strips every name; a line is a file soundbanks/streamed/<bank>/<id>.stream. Line text is evidence, never an override.'),
        ('R2', 'INSTALL ONLY ONE shared-bank .stream pack — today that is Miranda_Lawson_VO_over_Hila_Stream (see packs tab); the Geralt/Arivus shared-bank stream packs were retired and deleted 2026-11-28 (D89). Geralt_VO_over_Rust uses BeardLib <Sounds> event redirects scoped to prefix="rb16" with a companion Lua lifecycle fix (D99), so it coexists cleanly alongside Miranda_Lawson_VO_over_Hila_Stream.'),
        ('R3', f'Uncovered slots stay VANILLA rather than a weak take. {bank["vorbis"]} ids are Wwise Vorbis (no ADPCM pack can write them), {len(removed)} slots ({bank["removed_ids"]} ids) scored below the semantic-fit floor, and {bank["vanilla"]} further ids are left vanilla on purpose because their own line means something else than the clip their slot plays (left_vanilla in shared/cuts.csv) — those play as vanilla Hila.'),
        ('R4', 'Community-sheet wording is community-sourced: wrong, stale and duplicated rows exist; needs_review marks them. Sydney and Bodhi rows are document-sourced, pdf-only ids are unverified.'),
        ('R5', 'MACHINE TRANSCRIPTS ARE UNVERIFIED DRAFTS. The usual Whisper model hosts are unreachable from this environment, so this table\'s transcript columns are pocketsphinx output (see transcripts tab, engine column) — a reading aid to flag for review, never final wording. (Whisper small itself is reachable as pinned npm weights since D129 and checks the pack clips; it did not re-transcribe this table.) Miranda\'s 866 source oggs are the exception: those carry whisper transcripts + hand corrections (packs/hila_miranda/source_transcripts.csv, imported as the miranda_transcripts tab). The reference packs\' audio is not the vanilla lines either: `Tokoyami Hila.7z` is Tokoyami Towa\'s voice over Hila (measured 2026-12-03: Whisper small hears Japanese in many of its clips, and only 55 of its 296 voiced clips share a word with the sheet\'s line), so a draft that does not match the sheet says nothing about the sheet. For a vanilla id, the sheet and the owner\'s review are the evidence for what it says.'),
        ('R6', f'The community REGULAR_VOX export is NOT the bank the packs write: 0 of the {bank["ids"]} pack-bank ids appear in it, while the community ROBBERS_MISSION_GEN export DOES match the packs (196/202 tokoyami, 213/220 marine). Treat every id→line pair for the pack bank as UNVERIFIED by that sheet; only Hila\'s cut table (shared/cuts.csv) names those ids\' text. See finding F1.'),
        ('R7', 'char_rust: the 1,046 ids are measured, the lines are not. The re-key (D76) stays blocked until a game extraction names them. Do not fill slots for them.'),
        ('R8', 'Measured char_rust target ids live in voice_lines_vox/shared/char_rust_dedicated.csv (pinned by tests/test_stream_tables.py); this workbook folds them into the char_rust tab.'),
        ('', ''),
        ('FINDINGS', ''),
        ('F1', f'ID-SPACE MISMATCH (measured 2026-11-27): 0 of {bank["ids"]} pack-bank ids are in the community regular_vox export (20,404 rows, 20,403 ids). The robbers_mission_gen export matches the packs (196/202 and 213/220) — so the ids are real, the regular_vox tab simply covers a different bank than the one the packs write. The 20,404-row table is kept here because it is the only id→line evidence for ITS bank; it cannot verify the pack bank.'),
        ('F2', f'The reference pack writes {stats["tokoyami_regular"]} regular_vox files, and they are Hila\'s {bank["ids"]} ids. The original sheet listed 124587299 and 134605380 twice each, and the two ids the pack has and the sheet lacked — 124616049 and 134711817 — are the ids those two rows really are (`sheet_id` / `correction_evidence` in shared/cuts.csv, D132).'),
        ('F3', 'Marine VO for Rust carries 1 id that also sits in the community robbers_mission_gen export; char_rust and regular_vox (community) share 0. Rust\'s own bank question (D71) stays open; the pack writes the shared bank.'),
        ('F4', 'Miranda pack heard in game and works (2026-11-25, user report). Geralt and Arivus packs have NOT been heard. Evidence vs assumption: the spreadsheet marks every row measured vs derived; nothing here is in-game-verified beyond the Hila pack.'),
        ('F5', 'The Marine reference pack also carries 55 Wwise Vorbis files in char_rust (fmt tag 0xFFFF), on top of Tokoyami’s 27 — none of them decodable with the ADPCM codec. Any dedicated-bank pack must filter Vorbis out the same way (measurement, 2026-11-28).'),
        ('', ''),
        ('TABS', ''),
        ('regular_vox', 'shared-bank lines, both id spaces (community export; hila-dlc-bank), one row per id; pack coverage, Vorbis/removed markers, machine transcript where audio exists'),
        ('robbers_mission_gen', 'the objective-callout bank: community text for 1,722 ids, plus Sydney’s .docx mission-chatter table (224 rows; 145 backfill audio-only community rows, 1 new id), plus machine transcripts from the two reference packs (202 + 220 files)'),
        ('char_sydney', 'Sydney, complete as a bank in three sources: community CSV (1,037), the .docx’s char_sydney table (1,077) and its .pdf print; union, one row each with in_csv/in_docx/in_pdf flags. The .docx’s second table is Sydney-voiced mission chatter — her robbers_mission_gen lines — and lives in that tab, not here'),
        ('char_rust', 'the measured char_rust bank (1,046 ids from Marine VO for Rust), with machine transcripts — slots unknown, see R7'),
        ('slots', 'Hila intent slots: uses, semantic-fit score/status, vanilla-removed reason, the ids left vanilla on purpose, per-pack take file; the pack coverage view'),
        ('packs', 'the packs as they stand: route, bank, source, file counts, who heard them, rebuild commands — and which two were retired and deleted 2026-11-28 (D89)'),
        ('format', 'the .stream file format contract (container, IMA ADPCM block, byte-rate rule, Vorbis exception, variants, codec pointer) — moved here from the deleted analysis doc'),
        ('install', 'how to install and check a pack, and what was tried before (the dropped BeardLib route, D61) — moved here from the deleted install doc'),
        ('heister_callouts', 'the event-name callout table (g/p/v/f/l/s/d/whistling …) from the community Heister Voice IDs sheet; event names, NOT ids — reference only (manual keybinds / the dropped route)'),
        ('bodhi', 'the Bodhi lines (1,351 rows, 1,344 distinct ids, 25 tabs) — the only Bodhi data in the repository'),
        ('miranda_transcripts', 'the 866 source oggs\' whisper transcripts + hand corrections (the corrected column wins)'),
        ('coverage', 'what each source declares vs what is held, computed from the data'),
        ('transcripts', 'the raw machine-transcription table (source → file → id → draft text), the evidence behind every transcript column'),
        ('', ''),
        ('OPEN', ''),
        ('O1', 'Does Rust bark from regular_vox (packs write it) or char_rust (Marine pack exists)? One in-game install or a game extraction of soundbanks/streamed/char_rust decides it (docs/pd2-las/in-game-checklist.md 1e).'),
        ('O2', 'char_rust line→id map: needs a game extraction decoded line by line; the sheet cannot fill it (different bank, no overlap).'),
        ('O3', f"robbers_mission_gen: {stats['rob_no_text']:,} of {stats['rob_rows']:,} ids have no text anywhere reachable (the Sydney .docx backfilled 145 of the 3,686 rows with neither who nor line); the two reference packs cover 422 of them (machine drafts as reading aids, not wording)."),
        ('O4', 'Geralt and Arivus takes are TTS, wording unverified by ear; Mira takes likewise ("text unverified" everywhere).'),
        ('O5', 'Sydney’s char_sydney bank: the .docx’s second table (224 robbers ids) is mission chatter, folded into the robbers_mission_gen tab — it is not part of this bank. No .pdf-only ids remain: every flagged id is in the .docx; the CSV-only id (75103998) is in neither (1,037 vs 1,077).'),
        ('REBUILD', 'make -sC tools/pd2-las voices_master  (writes this file, the per-tab CSVs in vo_master/ and prints counts). --asr re-transcribes into shared/transcripts.csv (needs the reference archives, it extracts them itself into build/vo-master/).'),
    ]
    return KV_FIELDS, [dict(key=k, value=v) for k, v in B]

SOURCES_FIELDS = ['source', 'role', 'rows', 'what_it_is', 'note']

def tab_sources(data, stats):
    bank = hila_bank(data)
    removed = data['hila'][3]
    # counted from the takes table, not written down: a pool added or grown (D133)
    # changes these numbers and a hand-typed row goes stale without a sound
    takes_rows = read_csv(HILA_PACK / 'takes.csv')
    takes_by_slot = {}
    for r in takes_rows:
        takes_by_slot[r['slot']] = takes_by_slot.get(r['slot'], 0) + 1
    takes_pools = ', '.join(f"{slot} x{n}" for slot, n in sorted(takes_by_slot.items()) if n > 1)
    S = [
        ('references/sheets/PAYDAY 2 Sound files - regular_vox.csv', 'community export (used via shared/sheets/regular_vox.csv)', '20,404', 'The community regular_vox tab, status block intact; imported in full 2026-11-26 (D81)', f"NOT the bank the packs write (0/{bank['ids']} id overlap — finding F1); kept as the id→line evidence for its own bank"),
        ('voice_lines_vox/shared/sheets/regular_vox.csv', 'used (regular_vox tab)', '20,404 (20,403 ids + 1 dup id 1052460785, kept not merged)', 'Normalized community table: id,who,what,note,needs_review; 29 needs_review; 22 speakers (Cop (static) 3,159 · Cop 2,291 · Chains 1,911)', 'Generated by tools/import_voiceline_sheet.py; status block re-checked FULL at import'),
        ('references/sheets/PAYDAY 2 Sound files - robbers_mission_gen.csv', 'community export (used via shared/sheets/robbers_mission_gen.csv)', '5,499', 'Community robbers_mission_gen tab (measured): 1,811 rows carry a `who` (1,720 with a line), 1,722 carry a line, 3,686 carry neither', 'Matches the pack banks (196/202 tokoyami, 213/220 marine share ids)'),
        ('voice_lines_vox/shared/sheets/robbers_mission_gen.csv', 'used (robbers_mission_gen tab)', '5,499', 'Normalized: id,who,what,note,needs_review', 'The usable part is the 1,722 text rows; the rest wait for text (Sydney .docx covers 145 of them)'),
        ('references/sheets/PAYDAY 2 Sound files - char_sydney.csv', 'community export (used)', '1,037', 'Sydney\'s bank, 100% complete, all Sydney', 'Sub-Type/second Notes columns exist only in the export and the .docx/.pdf, not in the normalized file'),
        ('voice_lines_vox/shared/sheets/char_sydney.csv', 'used (char_sydney tab)', '1,037', 'Normalized char_sydney', 'Type lands in note; Sub-Type not carried'),
        ('references/sheets/Syndey Voicelines.docx', 'used (char_sydney tab + robbers_mission_gen tab)', '1,302 digit-id rows / 1,301 distinct ids, in two tables', 'Word export of the Sydney sheet: table 0 = char_sydney (1,078 rows, 1,077 ids); table 1 = Sydney’s robbers_mission_gen lines (224 ids)', 'The fuller Sydney source; char_sydney∩CSV is 1,036 (41 docx-only); 1 CSV-only id; all 224 robbers ids sit in the robbers tab'),
        ('references/sheets/Syndey Voicelines.pdf', 'used (char_sydney tab; flags)', '68 pages, 1,301 ids', 'The same document printed; id set = both .docx tables together', 'Line text is not re-parsed from the print; flags only'),
        ('references/sheets/Bodhi Voicelines.zip', 'used (bodhi tab)', '1,351 rows / 1,344 distinct ids / 25 tabs', 'Bodhi Voicelines.xlsx — the only Bodhi data in the repository', 'Blank Sheet (6 rows of notes) excluded; robbers_mission_gen tab carries 245 ids, sheet-specific'),
        ('references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv', 'used (heister_callouts tab)', '230 parsed event entries', 'Community callout table: g/p/v general/specials/… event names with meanings; used for manual keybinds and the dropped route', 'Event NAMES, not numeric ids; not the bank the packs write; Heister sheet\'s own caveats apply'),
        ('voice_lines_vox/shared/cuts.csv', 'used (regular_vox, slots, format)', f"{bank['ids']} ids ({bank['vorbis']} vorbis, {bank['vanilla']} left_vanilla, 2 sheet_id corrections)", 'Unified Hila id table: id, sheet_id corrections, speech/category, intent/slot/cut_line, vorbis flags, left_vanilla flags', 'Replaces separate hila_regular_vox, hila_id_corrections, hila_vorbis_ids, hila_vanilla_ids tables'),
        ('voice_lines_vox/shared/slots.csv', 'used (regular_vox, slots, Geralt_VO_over_Rust)', f"{len(read_csv(SHARED / 'slots.csv'))} slots ({len(removed)} removed / {bank['removed_ids']} ids)", f"Unified {len(read_csv(SHARED / 'slots.csv'))}-slot table: semantic fit 0–10 + status, removed-slot archive provenance, and PD2 bark event_ids", 'Replaces separate hila_semantic_fit, removed_slots, and slot_event_ids tables'),
        ('voice_lines_vox/packs/hila_miranda/source_transcripts.csv', 'used (miranda_transcripts tab; bark cutter)', '866', 'Whisper transcripts + hand corrections + silencedetect phrase windows for the 866 source oggs in Голос Лоусон.7z', 'corrected_transcript wins; absorbs phrase_splits.csv'),
        ('voice_lines_vox/packs/hila_miranda/takes.csv', 'used (slots)', f"{len(takes_rows)} rows / {len(takes_by_slot)} slots", 'Hand-curated clip per Miranda slot + Whisper small verification report', f"The pack's clip list (absorbs whisper_check.csv); take pools: {takes_pools}"),
        ('voice_lines_vox/packs/rust_geralt/takes.csv', 'used (slots, Geralt_VO_over_Rust)', '36', 'All 36 Geralt takes → OGG trim windows, Whisper verification, <random> pools, and rb16 bark event redirects', '29 bark slots (civ.down x4, inspire.faster x2, mask.go x2) + 2 summon callouts (f21ab_sin, f21d_sin); absorbs whisper_check.csv'),
        ('voice_lines_vox/shared/char_rust_dedicated.csv', 'used (char_rust tab)', '1,046', 'Measured char_rust ids (Marine VO for Rust pack); slots unknown', 'The re-key table (D76); refuses to fill without a game extraction'),
        ('references/voice/Tokoyami Hila.7z', 'used (transcripts; format evidence)', '887 regular_vox + 202 robbers_mission_gen', 'The reference .stream pack; proof of the id-keyed route', '1,062 files ADPCM; 27 regular_vox are Vorbis (nothing copied into dist/)'),
        ('Marine VO for Rust.7z.001/.002 (removed from references/voice/ 2026-11-29, D115)', 'archived transcripts + char_rust measurement', '1,046 char_rust + 220 robbers_mission_gen', 'The reference Rust pack; the measured char_rust bank', 'g36x_any (prefix rb16) redirected to four rust_med_kill OGGs in its main.xml; archive removed in D115, transcripts and measured ids retained'),
        ('references/voice/Голос Лоусон.7z', 'used (miranda_transcripts; pack audio)', '866 oggs', 'Miranda Lawson\'s own barks; the clips the Hila pack cuts from', 'Whisper-transcribed + hand-corrected (see packs/hila_miranda/source_transcripts.csv)'),
        ('references/voice/LAWSON VOICE (PAYDAY 2).7z', 'used (transcripts; pack audio)', '36 mp3s', 'Purpose-authored Mira takes for the slots the real barks do not cover', 'Wording unverified by ear'),
        ('references/voice/GERALT VOICE (PAYDAY 2).zip', 'used (transcripts; pack audio)', '36 mp3s (CP866 names)', 'Purpose-authored Geralt barks: 29 slots (with 5 alternates) + 2 callouts (Hila, Hoxton)', 'TTS; file names decode cp866; all 36 takes ship in Geralt_VO_over_Rust.zip'),
        ('ARIVUS VOICE (PAYDAY 2).zip (removed from references/voice/ 2026-11-29, D115)', 'archived transcripts', '18 mp3s', 'Purpose-authored Arivus barks, 18 slots', 'TTS; unverified by ear; archive removed in D115 with the retired stream pack (D89)'),
        ('voice_lines_vox/shared/transcripts.csv', 'used (transcripts tab; every transcript column)', str(stats['transcripts_total']) + ' rows', 'Machine transcription of every audio file above (pocketsphinx, 2026-11-27)', 'Unverified drafts; the engine column says so on every row; 27 Vorbis rows are untranscribable here'),
        ('dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip', 'pack (packs tab)', f"{bank['written']} .stream files", f"The shipped Hila pack (manifest: hila_stream_map.csv, {bank['ids']} rows)", 'Heard in game 2026-11-25 (user): works'),
        ('dist/Geralt/Geralt_VO_over_Rust.zip', 'pack (packs tab)', '36 .ogg files + hooks/beardlib_sound_fix.lua', 'The shipped Geralt-over-Rust BeardLib <Sounds> pack (manifest: geralt_rust_vo_map.csv, 36 rows)', 'Mirrors Marine VO for Rust <redirect prefix="rb16"/> + fixes BeardLib 5.2.0 SoundManager lifecycle bugs (D99)'),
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
        ('what_this_tab_is', 'The .stream file format the stream packs write, and WHY the game plays them. Moved here verbatim-in-substance from docs/tokoyami-hila-voice-mod-analysis.md (deleted 2026-11-28); the dissection of Tokoyami Hila.7z is the evidence.'),
        ('the_rule', 'A PAYDAY 2 heister line is a file soundbanks/streamed/<bank>/<id>.stream. The id is the file NAME, a 32-bit Wwise id; the bank folder says which heister/lines. The game plays the file under the id — no Lua, no event table, no BeardLib.'),
        ('bank_folders', 'regular_vox = the shared bank (original crew; every pack here writes it) · robbers_mission_gen = heist-scripted mission chatter · char_<module> = dedicated heister banks (char_rust, char_sydney, char_joy…) · safehouse_vo = safe house. The packs write regular_vox; the re-key (char_rust) is blocked on the id map (D76).'),
        ('bank_modules', 'NEVER MIX THE BANKS. Rust is switch rb16 (dedicated bank char_rust); Old Hoxton is switch rb5 and his lines are the shared bank — no documented char_hoxton folder exists and none is tracked. A file written to a folder the heister does not stream from is inert, and it replaces the wrong heister’s line if that other heister streams from it. The packs write the shared bank; whether Rust barks from it is the open question O1 (one in-game install decides it).'),
        ('reference_pack', 'Tokoyami Hila.7z (“Tokoyami Towa Voice for Hila”, the evidence this format comes from): main.xml with one <Hooks> node → hooks/localization.lua renaming Hila → “Towa” (cosmetic; audio works without it); 1,089 .stream files — regular_vox 887, robbers_mission_gen 202; 1,062 IMA ADPCM + 27 Wwise Vorbis; two DDS-wrapped ecp_female.texture icons. No <Sounds>, no BeardLib module, no OGG — the soundbanks are the entire mod.'),
        ('reference_pack_ids', f'the 887 regular_vox files are Hila\'s {bank["ids"]} ids. The sheet lists 124587299 and 134605380 twice each, and the two ids the pack has and the sheet lacks are the ids those rows really are: the pack writes one and the same clip under 124587299 as under the three other "Hang on." ids, one and the same clip under 124616049 as under the two medic-bag ids and 401122076 ("I dropped an ammo bag."), and the shared 25 ms stub under 134605380 and 134711817. Its audio is Tokoyami Towa\'s replacement voice, not Hila\'s, so what it shows is which ids its author treated as the same line — and it cannot say which of the two stub ids is "Hey, Hoxton." and which is "Out.": the sheet\'s own row order is the evidence there, and it puts 134711817 at "Out." (`sheet_id` in shared/cuts.csv, D132). The 202 robbers files: 196 ids sit in the community robbers_mission_gen export; 6 do not.'),
        ('', ''),
        ('CONTAINER (RIFF, 64-byte header, both variants)', ''),
        ('mono_layout', '0000 RIFF size=filesize-8 WAVE · 000c "fmt " payload 24 · 0014 wFormatTag 2 (IMA ADPCM) channels 1 · 0018 sample rate 44100 · 001c byte rate 24804 · 0020 block align 36, 4 bits/sample, cbSize 6 · 0028 six-byte Wwise tail 00 00 04 00 00 00 · 002e "JUNK" 4 zeros · 003a "data" <size> · 0040 audio'),
        ('stereo_tail', 'stereo differs only in channels=2, block align 72, byte rate 49608, and the six-byte fmt tail 00 00 03 00 00 00'),
        ('byte_rate_rule', 'byte rate = (sample_rate // 64) * block_align  → 44.1 kHz mono 24,804 · 22.05 kHz mono 12,384 · 22.05 stereo 24,768 · stereo 44.1 kHz 49,608. The textbook rate*block_align/64 gives 24,806 — the game reads the floored form; wwise_ima.py writes it and tests/test_wwise_ima.py pins it.'),
        ('variants_measured', 'across the 1,089 files in Tokoyami Hila.7z only four ADPCM variants exist: 44.1 kHz mono (394), 44.1 kHz stereo (631), 22.05 kHz mono (33), 22.05 kHz stereo (4). data is always a whole number of blocks and RIFF size = filesize − 8.'),
        ('', ''),
        ('PER BLOCK', ''),
        ('block', 'one 36-byte sub-block per channel, in channel order (72 bytes stereo): +0 int16 predictor (first sample, verbatim) · +2 uint8 step index 0..88 · +3 reserved 0 · +4 32 bytes nibbles, low nibble first'),
        ('frames', 'a block is 64 frames: the header sample plus 63 coded samples; the 64th nibble is padding and is 0 in practice'),
        ('nibble', '3 bits magnitude (0–7) + sign bit (8). delta = ((2*mag + 1) * step) >> 3, added or subtracted, clamped to int16. Index moves by (-1,-1,-1,-1,2,4,6,8)[mag], clamped 0..88'),
        ('blocks_independent', 'predictor and index restart from the header every 36 bytes — which is what makes offline encoding possible and what makes the per-block start index matter (13 dB SNR from index 0 vs 30–35 dB when chosen per block)'),
        ('', ''),
        ('THE 27 VORBIS IDS (fmt tag 0xFFFF, cbSize 48, Wwise Vorbis — NOT decodable by the codec here)', ''),
        ('vorbis_ids', ', '.join(vorbis_ids)),
        ('vorbis_rule', 'an ADPCM pack cannot write these ids — they are left vanilla. Any dedicated bank measured in full will contain its own Vorbis files and must be filtered the same way. (Flagged via `vorbis=true` in `shared/cuts.csv` and in `regular_vox` here.)'),
        ('', ''),
        ('CODEC AND BUILD', ''),
        ('codec_location', 'tools/pd2-las/wwise_ima.py — read, decode, encode, write. Reads a .stream and prints header/duration/peak (python tools/pd2-las/wwise_ima.py FILE.stream [--wav out.wav]); encodes reproducibly (integer-only numpy batches; -fflags +bitexact everywhere; per-block start-index search)'),
        ('verification', 'header bytes identical to a real mono file; every stream decodes; manifest agrees with zip; packs heard in game: Hila pack yes (user, 2026-11-25), Geralt/Arivus no. Vorbis ids and removed slots are intentionally vanilla — that is coverage, not failure.'),
        ('manifests', 'each pack carries its build manifest: hila_stream_map.csv / geralt_rust_stream_map.csv / arivus_hoxton_stream_map.csv (id → slot → clip), plus main.xml (a <mod> marker only, no <Sounds>/<Hooks>) and mod.txt (BLT list metadata)'),
    ]
    return KV_FIELDS, [dict(key=k, value=v) for k, v in B]

def tab_install(data):
    bank = hila_bank(data)
    removed = data['hila'][3]
    B = [
        ('what_this_tab_is', 'How to install, check and uninstall the VO pack — and what was already tried. Moved here from docs/pd2-voice-mod-install.md (deleted 2026-11-28). The decision to keep only the id-keyed route is D61 in docs/pd2-las/DECISIONS.md.'),
        ('prerequisites', 'Any BLT / SuperBLT build. No BeardLib, no Lua, no XAudio API, nothing to enable in the mod list beyond the mod itself.'),
        ('', ''),
        ('INSTALL (one pack — see packs tab, install exactly one)', ''),
        ('layout', 'PAYDAY 2/\n └─ mods/\n     └─ <Mod Folder>/            ← folder name is free-form, one folder deep\n         ├─ main.xml              ← <mod name="…"> and nothing else; BLT serves the files\n         ├─ mod.txt               ← makes the folder appear in the main-menu mod list\n         ├─ README.txt\n         ├─ <pack>_stream_map.csv     ← build manifest: id → slot → clip\n         └─ soundbanks/streamed/regular_vox/<id>.stream   ← one file per written voice-line id'),
        ('steps', '1. Unzip the pack into PAYDAY 2/mods/ so that mods/<Mod Folder>/main.xml exists (one folder deep — double nesting is the classic failure).\n2. Start the game.\n3. Play a heist as the pack\'s heister (or with them as AI teammate).\n4. Nothing in mods/logs/ is expected: the pack has no Lua and no loader API to fail.'),
        ('uninstall', 'Remove the folder, or toggle the mod off in the main-menu list. Nothing is written anywhere else; removal is complete.'),
        ('if_a_line_still_sounds_vanilla', f'It is one of: (a) the {bank["vorbis"]} Vorbis ids (format tab) — no pack can fix those; (b) a slot left vanilla by rule (removed slots in shared/slots.csv; slots with no take); (c) one of the {bank["vanilla"]} ids left vanilla on purpose because its own line means something else than its slot\'s clip (left_vanilla in shared/cuts.csv — the manifest\'s skipped column says so per id); (d) another pack installed after this one writing the same ids — last wins; (e) Rust barks from char_rust, not regular_vox — the shared bank pack then changes everyone else, not Rust (open question O1; docs/pd2-las/in-game-checklist.md 1e).'),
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
        ('hila_pack', f'Miranda over Hila: {bank["written"]} .stream files — all of Hila\'s {bank["ids"]} ids minus {bank["vorbis"]} Vorbis, the {bank["removed_ids"]} below-fit ids of the {len(removed)} removed slots, and the {bank["vanilla"]} ids left vanilla on purpose. Manifest hila_stream_map.csv: one row per id, and the skipped column says why an id is not written. Heard in game (user, 2026-11-25): works; clips were re-cut after that report (2026-12-01/02) and the slot routing was corrected on 2026-12-03 (D132), so the tracked bytes are newer than what was heard.'),
        ('geralt_vo_rust', 'Geralt_VO_over_Rust (D99): 36 mono 44.1 kHz Ogg Vorbis takes across 29 bark slots (<random> on civ.down x4, inspire.faster x2, mask.go x2) + 2 summon shouts (f21ab_sin Hila, f21d_sin Old Hoxton) = 45 bark events on prefix="rb16", mirroring Marine VO for Rust\'s <Sounds> layout plus hooks/beardlib_sound_fix.lua so BeardLib 5.2.0 keeps XAudio buffers alive across Setup:unload_packages into heists. Extract into PAYDAY 2/assets/mod_overrides/Geralt VO over Rust/ (or mods/). Uncovered Rust lines stay vanilla.'),
        ('geralt_pack', 'Geralt_VO_over_Rust_Stream (historical): 315 .stream files for the 29 slots the set carries (alternate takes civ.down (2..4), mask.go (2), inspire.faster (2) left unused). Retired and deleted from dist/ 2026-11-28 (D89); superseded by Geralt_VO_over_Rust (D99).'),
        ('arivus_pack', 'Arivus over Old Hoxton: 324 .stream files — 18 slots the set carries plus call_teammate.hey_you, which plays the GERALT \'Hoxton.\' callout (borrowed per the user\'s 2026-11-25 decision); that slot is Geralt\'s voice. The pack otherwise is Arivus\'s. Hog: Old Hoxton is on the shared bank, so the pack replaces the line for every heister on regular_vox, not for Hoxton alone. Retired and deleted from dist/ 2026-11-28 (D89); never heard in game.'),
        ('rekey', 'Dedicated-bank re-key into soundbanks/streamed/char_rust/ remains blocked until voice_lines_vox/packs/rust_geralt/char_rust_ids.csv names every id from a game extraction (D76); the retired stream builder was pruned in D120, and Rust currently ships via BeardLib <Sounds> event redirects (Geralt_VO_over_Rust, D99).'),
    ]
    return KV_FIELDS, [dict(key=k, value=v) for k, v in B]

COV_FIELDS = ['metric', 'value', 'note']

def tab_coverage(data, stats):
    bank = hila_bank(data)
    removed = data['hila'][3]
    t = data['transcripts']
    def cnt(pred):
        return sum(1 for r in t if pred(r))
    comm = read_csv(SHEETS / 'regular_vox.csv')
    speakers = {}
    for r in comm:
        speakers[r['who']] = speakers.get(r['who'], 0) + 1
    top = ' · '.join(f"{k} {v:,}" for k, v in sorted(speakers.items(), key=lambda kv: -kv[1])[:3])
    match = stats['regular_match']
    R = [
        ('regular_vox — community export declares', '20,343 rows (20,293 complete · 50 partial · 0 incomplete · 32 marked (?))', 'status block of the export; the block is stale — rows were added after it was written'),
        ('regular_vox — rows held / distinct ids', f"{stats['regular_rows']:,} / {stats['regular_distinct']:,}", 'one repeated id (1052460785) kept, not merged; 29 rows carry needs_review'),
        ('regular_vox — speakers (top 3)', top, '22 speakers in the export'),
        (f'regular_vox ∩ Hila pack bank ({bank["ids"]})', '0', f'MEASURED: the pack bank\'s {bank["ids"]} ids appear nowhere in the community export — the export is a different bank than the one the packs write (finding F1)'),
        ('Hila pack bank — in this workbook', f"{stats['hila_rows']} rows, all {bank['ids']} ids", "the original sheet's 887 rows had 885 ids (two rows repeated an id); the two corrections in shared/cuts.csv make it 887 distinct ids, all hila-dlc-bank rows"),
        ('Hila pack bank — written / left vanilla', f"{bank['written']} written · {bank['vorbis']} Vorbis · {bank['removed_ids']} removed-slot ({len(removed)} slots) · {bank['vanilla']} left vanilla on purpose", 'the pack writes one .stream per written id; every other id plays the vanilla Hila line (R3); the manifest names the reason per id'),
        ('Tokoyami regular_vox transcription', f"{stats['tokoyami_regular']} of 887 files, {stats['tokoyami_nonempty']} non-empty drafts", 'pocketsphinx; compared with shared/cuts.csv speech text — see match columns; the pack is Tokoyami Towa\'s replacement voice, not vanilla Hila (R5), so a low match is expected and does not question the sheet'),
        ('…high match (≥0.6 word overlap)', str(match['high']), 'text and draft agree'),
        ('…partial match (0.35–0.6)', str(match['partial']), 'directionally right, needs review'),
        ('…low / no match', str(match['low'] + match['no-text']), 'the draft is another voice\'s line for that id (R5), so it cannot corroborate the sheet text'),
        ('robbers_mission_gen — declares', '4,220 rows (1,720 complete · 93 partial · 2,407 incomplete · 14 marked (?))', 'status block of the export; stale the same way'),
        ('robbers_mission_gen — rows held / distinct ids', f"{stats['rob_rows']:,} / {stats['rob_distinct']:,}", '5,499 community rows (+13 pack-only, +1 Sydney .docx-only = 5,513 in this tab); 1,868 rows carry a line after the Sydney .docx backfill, 3,645 carry none (measured)'),
        ('robbers_mission_gen — packs present', f"Tokoyami {stats['rob_tok']} files ({stats['rob_tok_in_sheet']} ids in the community tab) · Marine {stats['rob_mar']} files ({stats['rob_mar_in_sheet']} in it)", 'every pack file transcribed; 6 (Tokoyami) and 7 (Marine) ids appear in no community row'),
        ('robbers_mission_gen — machine drafts', f"Tokoyami {stats['rob_tok_asr']} non-empty · Marine {stats['rob_mar_asr']} non-empty", 'pocketsphinx; unverified; the community text wins where it exists'),
        ('char_rust — measured bank', f"{stats['char_rust']:,} ids", f"Marine VO for Rust.7z.001; 0 shared with community regular_vox; {len(stats['char_rust_rob_overlap'])} shared with community robbers_mission_gen ({', '.join(stats['char_rust_rob_overlap']) or 'none'})"),
        ('char_rust — machine drafts', f"{stats['char_rust_asr']} of {stats['char_rust']:,} non-empty ({stats['char_rust_asr_empty']} files produced no draft)", 'line↔id mapping impossible from the pack; needs a game extraction (D76)'),
        ('char_rust — Vorbis files in the reference pack', str(stats['char_rust_vorbis']), 'MEASURED: Marine char_rust carries this many Wwise Vorbis files (fmt tag 0xFFFF), not decodable with the ADPCM codec — the Tokoyami pack has its own 27 (vorbis=true in shared/cuts.csv); a dedicated-bank pack must filter both the same way'),
        ('char_sydney — CSV', f"{stats['sydney_csv']:,} ids (0 needs_review)", 'the complete written-up dedicated bank'),
        ('char_sydney — .docx', f"{stats['sydney_docx']:,} ids (a fuller sheet, not a duplicate; table 0 only — table 1 is mission chatter, in the robbers tab)", f"{stats['sydney_docx_only']} ids beyond the CSV; overlap with CSV is 1,036; {stats['sydney_csv_only']} CSV-only id"),
        ('char_sydney — .pdf', f"{stats['sydney_pdf']:,} ids", 'printed edition of the .docx (both tables); the char_sydney tab holds the char_sydney share; text not re-parsed'),
        ('char_sydney — union in this workbook', f"{stats['sydney_union']:,} ids", 'what the char_sydney tab holds; flags say which source has each'),
        ('char_sydney — pdf-only ids (no line text anywhere)', str(stats['sydney_pdf_only']), 'the print adds no id beyond the .docx; flags only'),
        ('robbers_mission_gen — Sydney .docx lines', f"{stats['sydney_rob_docx']} rows ({stats['sydney_rob_backfilled']} backfilled community audio-only rows, {stats['sydney_rob_new']} new id)", 'Sydney-voiced mission chatter from the same .docx; 223 of the 224 sit in the community export (9 word-identical, 75 sharing ≥1 word; wording is Sydney’s own)'),
        ('Bodhi — rows / distinct ids', f"{stats['bodhi_rows']:,} / {stats['bodhi_distinct']:,}", '25 tabs; the only Bodhi data in the tree; blank tab excluded'),
        ('packs — Miranda_Lawson_VO_over_Hila_Stream', f"{bank['written']} .stream files · {bank['written_slots']} slots · {bank['ids']} ids mapped", 'heard in game 2026-11-25 (user): works; rebuilt 2026-12-03 with the corrected slot routing (D132), so the tracked bytes are newer than what was heard'),
        ('packs — Geralt_VO_over_Rust', '36 .ogg files · 29 slots + 2 callouts · 45 bark events on rb16', 'BeardLib <Sounds> + Lua XAudio lifecycle fix (D99); uncovered Rust lines stay vanilla'),
        ('packs — Geralt_VO_over_Rust_Stream', '315 .stream files · 29 slots', 'RETIRED 2026-11-28: deleted from dist/ (D89); never heard in game'),
        ('packs — Arivus_VO_over_Hoxton_Stream', '324 .stream files · 19 slots (18 + call_teammate.hey_you)', 'RETIRED 2026-11-28: deleted from dist/ (D89); never heard in game; carried the borrowed Geralt callout'),
        ('machine transcription — engine', 'pocketsphinx 5.x en-us', 'the usual whisper model hosts are unreachable from this environment (HF/Azure blocked); Whisper small ships as pinned npm weights and checks the pack clips only (D129); every draft here is unverified and flagged'),
        ('machine transcription — coverage', f"{stats['transcripts_total']:,} files, {stats['transcripts_done']:,} transcribed, {stats['transcripts_vorbis']} Vorbis (not decodable)", 'Voices transcribed: Tokoyami regular_vox + robbers_mission_gen, Marine char_rust + robbers_mission_gen, Mira/Geralt/Arivus takes, 4 medic_kill takes'),
        ('Miranda source oggs — transcribed', '866/866 (whisper + hand corrections)', 'packs/hila_miranda/source_transcripts.csv; corrected_transcript is the text of record'),
        ('needs_review — regular_vox rows', str(sum(1 for r in comm if r['needs_review'] in ('true', 'yes'))), 'community flags; plus machine-draft rows everywhere'),
        ('needs_review — robbers_mission_gen rows', str(sum(1 for r in read_csv(SHEETS / 'robbers_mission_gen.csv') if r['needs_review'] in ('true', 'yes'))), 'community flags'),
        ('needs_review — char_sydney rows', '0', 'complete bank'),
    ]
    return COV_FIELDS, [dict(metric=m, value=str(v), note=n) for m, v, n in R]

TEXT_WRAP_TABS = {'README', 'SOURCES', 'format', 'install', 'coverage'}

def build_all(emit_xlsx=True, out_dir: Path = OUT_DIR, out_xlsx: Path = OUT_XLSX, sqlite_path: Path | None = None):
    hila = load_hila()
    targets = load_targets()
    transcripts, by_id = load_transcripts()
    stats = {'transcripts_total': len(transcripts),
             'transcripts_done': sum(1 for t in transcripts if t['transcript']),
             'transcripts_vorbis': sum(1 for t in transcripts if t['fmt'] == 'vorbis'),
             'char_rust_rob_overlap': sorted({r['id'] for r in read_csv(SHARED / 'char_rust_dedicated.csv')}
                                              & {r['id'] for r in read_csv(SHEETS / 'robbers_mission_gen.csv')})}
    data = {'hila': hila, 'targets': targets, 'transcripts': transcripts,
            'transcripts_by_id': by_id}

    tabs = []
    def add(name, fields, rows):
        tabs.append((name, fields, rows))

    # regular_vox first so coverage can quote it
    rv_fields, rv_rows = tab_regular_vox(data)
    add('regular_vox', rv_fields, rv_rows)
    stats['regular_rows'] = len(rv_rows)
    stats['regular_distinct'] = len({r['id'] for r in rv_rows})
    stats['hila_rows'] = sum(1 for r in rv_rows if r['hila_line'] == 'true')
    stats['regular_match'] = {k: sum(1 for r in rv_rows if r['transcript_match'] == k)
                              for k in ('high', 'partial', 'low', 'no-text')}

    rob_fields, rob_rows = tab_robbers(data)
    add('robbers_mission_gen', rob_fields, rob_rows)
    stats['rob_rows'] = len(rob_rows)
    stats['rob_distinct'] = len({r['id'] for r in rob_rows})
    stats['rob_tok'] = sum(1 for r in rob_rows if r['in_tokoyami'] == 'true')
    stats['rob_mar'] = sum(1 for r in rob_rows if r['in_marine'] == 'true')
    comm_rob_ids = {r['id'] for r in read_csv(SHEETS / 'robbers_mission_gen.csv')}
    stats['rob_tok_in_sheet'] = sum(1 for r in rob_rows if r['in_tokoyami'] == 'true' and r['id'] in comm_rob_ids)
    stats['rob_mar_in_sheet'] = sum(1 for r in rob_rows if r['in_marine'] == 'true' and r['id'] in comm_rob_ids)
    stats['rob_tok_asr'] = sum(1 for r in rob_rows if r['transcript_tokoyami'])
    stats['rob_mar_asr'] = sum(1 for r in rob_rows if r['transcript_marine'])

    syd_fields, syd_rows = tab_sydney(data)
    add('char_sydney', syd_fields, syd_rows)
    stats['sydney_csv'] = sum(1 for r in syd_rows if r['in_csv'] == 'true')
    stats['sydney_docx'] = sum(1 for r in syd_rows if r['in_docx'] == 'true')
    stats['sydney_pdf'] = sum(1 for r in syd_rows if r['in_pdf'] == 'true')
    stats['sydney_union'] = len(syd_rows)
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

    stats['char_rust'] = len(read_csv(SHARED / 'char_rust_dedicated.csv'))
    stats['char_rust_vorbis'] = sum(1 for t in transcripts if t['source_archive'].startswith('Marine')
                                   and t['bank'] == 'char_rust' and t['fmt'] == 'vorbis')
    stats['char_rust_asr_empty'] = sum(1 for t in transcripts if t['source_archive'].startswith('Marine')
                                      and t['bank'] == 'char_rust' and not t['transcript'] and t['fmt'] != 'vorbis')
    stats['char_rust_asr'] = sum(1 for r in transcripts if r['source_archive'].startswith('Marine')
                                 and r['bank'] == 'char_rust' and r['transcript'])
    stats['tokoyami_regular'] = sum(1 for r in transcripts if r['source_archive'] == 'Tokoyami Hila.7z'
                                    and r['bank'] == 'regular_vox')
    stats['tokoyami_nonempty'] = sum(1 for r in transcripts if r['source_archive'] == 'Tokoyami Hila.7z'
                                     and r['bank'] == 'regular_vox' and r['transcript'])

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
    bod_fields, bod_rows = tab_bodhi()
    add('bodhi', bod_fields, bod_rows)
    stats['bodhi_rows'] = len(bod_rows)
    stats['bodhi_distinct'] = len({r['id'] for r in bod_rows})
    mir_fields, mir_rows = tab_miranda_transcripts()
    add('miranda_transcripts', mir_fields, mir_rows)
    cov_fields, cov_rows = tab_coverage(data, stats)
    add('coverage', cov_fields, cov_rows)
    add('transcripts', TRANSCRIPT_FIELDS, transcripts)
    add('README', KV_FIELDS, tab_readme(data, stats)[1])
    add('SOURCES', SOURCES_FIELDS, tab_sources(data, stats)[1])

    # reorder: README first
    order = ['README', 'SOURCES', 'regular_vox', 'robbers_mission_gen', 'char_sydney',
             'char_rust', 'slots', 'packs', 'format', 'install', 'heister_callouts',
             'bodhi', 'miranda_transcripts', 'coverage', 'transcripts']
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
