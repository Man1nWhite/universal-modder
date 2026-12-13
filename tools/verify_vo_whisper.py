#!/usr/bin/env python3
"""Transcribe a shipped VO pack with Whisper and check each clip against its takes table.

Every VO pack here replaces game barks with curated takes, and every takes table used
to say "wording not verified" until somebody listened. This tool closes that gap with
machine evidence: it decodes each shipped audio file with the repo's own codecs (exactly
the bytes the game plays), de-duplicates identical clips, transcribes each unique clip
with Whisper, and compares the transcript to the slot's ``cut_line`` / ``clip_text``.

Four pack types (``--pack-type``), one report shape:

- ``hila`` (default): ``Miranda_Lawson_VO_over_Hila_Stream.zip`` — one Wwise IMA ADPCM
  ``.stream`` per Hila voice-line id, several ids sharing each take, checked and written
  in-place onto the ledger's ``regular_vox`` rows in ``voice_lines_vox/big_table_hila.csv``.
- ``hila_mission``: the mission bank of the same Hila pack.
- ``arivus``: Russian Old Hoxton OGG takes in ``voice_lines_vox/big_table_hoxton.csv``.
- ``geralt``: ``Geralt_VO_over_Rust.zip`` — one Ogg Vorbis take per row (plus
  ``<random>`` pools), checked and written in-place onto the ledger's ``char_rust`` rows in
  ``voice_lines_vox/big_table_rust.csv``.

D151: ``packs/`` is retired. Every verdict column lives on the ledger row now, so a write fans
out to every ledger row that deals the judged (slot, take) — one per id in that pool.

The model is OpenAI Whisper **small** in CTranslate2 int8 format, run locally via
``faster-whisper`` — no API, no Hugging Face, no Azure. The weights ship split over
four pinned npm tarballs (``registry.npmjs.org``) because the usual model hosts are
unreachable from the build sandbox::

    python tools/verify_vo_whisper.py --fetch-model build/whisper-small-ct2
    python tools/verify_vo_whisper.py --model-dir build/whisper-small-ct2
    python tools/verify_vo_whisper.py --pack-type arivus --model-dir build/whisper-small-ct2
    python tools/verify_vo_whisper.py --pack-type geralt --model-dir build/whisper-small-ct2

Only ``--fetch-model`` runs on a bare stdlib interpreter; transcribing needs
``faster-whisper`` (+ ``numpy``), ``soundfile`` for both Russian packs, and the repo's
``wwise_ima`` (``numpy``) for ``hila``. Machine transcription is still not a substitute
for listening: the report is evidence to review, and sub-second clips are flagged as
low-confidence.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The Whisper small (CTranslate2 int8) weights, split into four npm tarballs.
# Pinned by version; the joined model.bin is verified against MODEL_SHA256.
MODEL_PARTS = tuple(
    f"https://registry.npmjs.org/@skillninja/shortmovie-telop-model-p{i}"
    f"/-/shortmovie-telop-model-p{i}-1.0.0.tgz"
    for i in range(4)
)
MODEL_SHA256 = "ca732cb1379efc49417d028465f543d83a39de2c61f3027678de103dc404ce73"
MODEL_FILES = ("config.json", "tokenizer.json", "vocabulary.json", "preprocessor_config.json")

sys.path.insert(0, str(ROOT / "tools"))
from vo import arivus, geralt  # noqa: E402
from vo.takes import WHISPER_SCHEMA  # noqa: E402
from vo.homophones import canon, respellings  # noqa: E402
from vo import hila as _vo_hila  # noqa: E402

PACKS = {
    "hila": {
        "pack": _vo_hila.CONFIG.out_zip,
        "takes": _vo_hila.CONFIG.takes_csv,
        "bank": "regular_vox",
        "manifest": _vo_hila.CONFIG.manifest_name,
        "language": _vo_hila.CONFIG.language,
        "prefix": _vo_hila.CONFIG.beardlib_sound_prefix,
    },
    "hila_mission": {
        "pack": _vo_hila.CONFIG.out_zip,
        # D151: one ledger feeds both Hila banks; `bank` picks which rows
        "takes": _vo_hila.CONFIG.ledger_csv,
        "bank": "robbers_mission_gen",
        "manifest": _vo_hila.CONFIG.extra_banks[0].manifest_name,
        "language": _vo_hila.CONFIG.language,
    },
    **{
        cfg.name: {
            "pack": cfg.out_zip, "takes": cfg.takes_csv,
            "bank": bank, "language": cfg.language, "manifest": cfg.manifest_name,
        }
        for cfg, bank in ((geralt.CONFIG, "char_rust"), (arivus.CONFIG, "regular_vox"))
    },
}

_WORD = re.compile(r"[\w']+", re.UNICODE)


def norm_words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower().replace("’", "'")) if w.strip("'_")]


def fetch_model(dest: Path) -> Path:
    """Download the four npm tarballs, join model.bin, verify its SHA-256."""
    dest.mkdir(parents=True, exist_ok=True)
    parts: list[bytes] = []
    for i, url in enumerate(MODEL_PARTS):
        print(f"fetch part {i}/3: {url}", flush=True)
        with urllib.request.urlopen(url) as r:
            blob = r.read()
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as t:
            if i == 0:
                for name in MODEL_FILES:
                    data = t.extractfile(f"package/{name}").read()
                    (dest / name).write_bytes(data)
            parts.append(t.extractfile(f"package/model.bin.part{i}").read())
    model = b"".join(parts)
    digest = hashlib.sha256(model).hexdigest()
    if digest != MODEL_SHA256:
        raise SystemExit(f"model.bin sha256 {digest} != pinned {MODEL_SHA256}")
    (dest / "model.bin").write_bytes(model)
    print(f"model ready: {dest} ({len(model) / 1e6:.0f} MB, sha256 ok)", flush=True)
    return dest


def _is_ledger(fieldnames: list[str]) -> bool:
    return bool(fieldnames) and fieldnames[0] == "heister"


def load_takes(path: Path, bank: str | None = None
               ) -> tuple[list[str], list[dict], dict[tuple[str, str], dict]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    if _is_ledger(fieldnames):
        from vo import ledger as ledger_mod
        rows = ledger_mod.as_takes_table(rows, bank or "regular_vox")
        fieldnames = list(ledger_mod.TAKES_FIELDS[bank or "regular_vox"])
    by_key = {(r["slot"], r["take_index"]): r for r in rows}
    if len(by_key) != len(rows):
        raise SystemExit(f"{path.name}: duplicate slot and take index")
    return fieldnames, rows, by_key


def write_takes(path: Path, fieldnames: list[str], rows: list[dict], bank: str | None = None,
                *, verdicts_only: bool = False) -> None:
    """Write the judged rows back: onto a takes table, or onto the ledger rows they came from."""
    with path.open(newline="", encoding="utf-8") as f:
        header = next(csv.reader(f), [])
    if _is_ledger(header):
        from vo import ledger as ledger_mod
        by_key = {(r["slot"], r["take_index"]): r for r in rows}
        ledger_rows = ledger_mod.read_ledger(path)
        columns = ("verdict", "whisper_note") if verdicts_only else WHISPER_SCHEMA
        # Rust IDs carry evidence for one representative take, but verdicts for
        # the whole group, in take-index order. Never copy authored fields back.
        pools = {}
        if bank == "char_rust":
            for take in rows:
                pools.setdefault(take["slot"], []).append(take)
            for pool in pools.values():
                pool.sort(key=lambda take: int(take["take_index"]))
        for row in ledger_rows:
            if row["bank"] != (bank or "regular_vox") or not row["take_index"]:
                continue
            judged = by_key.get((row["category"], row["take_index"]))
            if judged is None:
                continue
            for col in columns:
                row[col] = judged.get(col, "")
            if row["kind"] == "id" and row["category"] in pools:
                pool = pools[row["category"]]
                if row["mp3"] != "; ".join(t["source_file"] for t in pool):
                    raise SystemExit(f"{path.name}: inconsistent take pool for {row['category']}")
                row["verdict"] = "; ".join(t["verdict"] for t in pool)
        ledger_mod.write_ledger(path, ledger_rows)
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _to_16k_mono(rate: int, pcm):
    import numpy as np

    x = np.asarray(pcm)
    if x.ndim == 2:
        x = x.mean(axis=1)
    if x.dtype != np.float32:
        x = x.astype(np.float32) / 32768.0
    n_out = max(int(round(len(x) * 16000 / rate)), 1)
    idx = np.linspace(0, len(x) - 1, n_out)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def iter_clips(pack_type: str, pack: Path):
    """Yield (key, rows, audio16k) per unique shipped clip.

    ``rows`` are the manifest rows sharing this exact audio (one per id for hila,
    one per take for BeardLib); ``key`` selects their takes-table row.
    """
    with zipfile.ZipFile(pack) as z:
        names = z.namelist()
        if pack_type in ("hila", "hila_mission"):
            sys.path[:0] = [str(ROOT / "tools" / "pd2-las")]
            import wwise_ima

            cfg = PACKS[pack_type]
            mname = cfg["manifest"]
            bank = cfg["bank"]
            manifest = next(n for n in names if n.endswith(mname))
            folder = manifest.rsplit(mname, 1)[0]
            rows = list(csv.DictReader(z.read(manifest).decode("utf-8").splitlines()))
            # Every id dealt a take, Vorbis rows included. A Vorbis-slot take ships
            # as the BeardLib fallback ogg (voicelines/<group>[_n].ogg, one ogg per
            # take, played through <random>) instead of a .stream, so those keys are
            # read from the ogg; n_ids still counts every id the take was dealt to.
            by_key: dict[tuple[str, str], list[dict[str, str]]] = {}
            for r in rows:
                if r.get("take_index"):
                    by_key.setdefault((r["slot"], r["take_index"]), []).append(r)
            for key, krows in by_key.items():
                slot, take = key
                live = [r for r in krows if not r["skipped"]]
                if live:
                    first = live[0]  # the shipped .stream lives under the first live id
                    blob = z.read(folder + f"{bank}/{first['hila_id']}.stream")
                    rate, pcm = wwise_ima.decode_file(blob)
                    assert rate == wwise_ima.SAMPLE_RATE, first["hila_id"]
                    yield key, live + [r for r in krows if r["skipped"]], _to_16k_mono(rate, pcm)
                    continue
                # every id dealt this take is Vorbis: the shipped clip is the fallback ogg
                import soundfile as sf

                slug = slot.replace(".", "_")
                group = f"{cfg.get('prefix') or slug}_{slug}"
                n_take = max(int(t) for s, t in by_key if s == slot)
                sid = group if n_take == 1 else f"{group}_{int(take)}"
                member = f"{folder}voicelines/{sid}.ogg"
                if member not in names:
                    raise SystemExit(f"fallback ogg missing from {pack.name}: {member}")
                pcm, rate = sf.read(io.BytesIO(z.read(member)), dtype="float32", always_2d=False)
                yield key, krows, _to_16k_mono(rate, pcm)
        else:
            try:
                import soundfile as sf
            except ImportError:
                raise SystemExit("need soundfile: pip install soundfile") from None
            mname = PACKS[pack_type]["manifest"]
            manifest = next(n for n in names if n.endswith(mname))
            folder = manifest.removesuffix(mname)
            rows = list(csv.DictReader(z.read(manifest).decode("utf-8").splitlines()))
            for r in rows:
                blob = z.read(folder + r["ogg_path"])
                pcm, rate = sf.read(io.BytesIO(blob), dtype="float32", always_2d=False)
                yield (r["intent_id"], r["take_index"]), [r], _to_16k_mono(rate, pcm)


def transcribe(model_dir: Path, clips: list, beam_size: int, language: str) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("need faster-whisper: pip install faster-whisper") from None
    print("loading Whisper small (CTranslate2 int8, cpu)...", flush=True)
    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8")
    # Short, isolated Russian barks were checked without timestamp tokens or
    # temperature fallback. Do not truncate longer pager lines with a token cap.
    options = {"without_timestamps": True, "temperature": 0.0} if language == "ru" else {}
    out = {}
    for n, (key, rows, audio) in enumerate(clips, 1):
        print(f"[{n}/{len(clips)}] {key[0]} take {key[1]} ({len(rows)} file(s))...", flush=True)
        segments, info = model.transcribe(audio, language=language, beam_size=beam_size,
                                          condition_on_previous_text=False, **options)
        texts, logprobs, no_speech = [], [], []
        for s in segments:
            texts.append(s.text.strip())
            logprobs.append(s.avg_logprob)
            no_speech.append(s.no_speech_prob)
        out[key] = {
            "transcript": " ".join(t for t in texts if t),
            "avg_logprob": sum(logprobs) / len(logprobs) if logprobs else 0.0,
            "no_speech_prob": max(no_speech) if no_speech else 1.0,
        }
    return out


def verdict_for(take: dict, transcript: str, clip_s: float, *, language: str = "en") -> tuple[str, str]:
    """(verdict, note) comparing the clip transcript to the takes table."""
    expected = (take.get("clip_text") or "").strip()
    unverified_take = expected.startswith("(") or not expected
    cut = (take.get("cut_line") or "").strip()
    t_words = norm_words(transcript)
    notes = []
    if clip_s < 0.6:
        notes.append("sub-second clip: single-word ASR is low-confidence, listen to confirm")
    if not t_words:
        return "NO-SPEECH", "; ".join(notes + ["whisper heard no speech"])
    if unverified_take:
        # A TTS take with no documented wording: the transcript IS the finding;
        # compare to the slot's intent label.
        c_words = norm_words(cut)
        overlap = [w for w in c_words if w in t_words]
        if c_words and len(overlap) == len(c_words):
            return "TRANSCRIBED-INTENT", "; ".join(notes + ["first transcript of this take; wording matches the slot intent"])
        if language != "en":
            return "TRANSCRIBED-NEW", "; ".join(
                notes + [f"Whisper-small ({language}) transcript for English slot intent {cut!r}"])
        return "TRANSCRIBED-NEW", "; ".join(
            notes + [f"first transcript of this take; TTS wording differs from the intent label {cut!r}"])
    e_words = norm_words(expected)
    if t_words == e_words:
        return "MATCH", "; ".join(notes + ["clip transcript equals the takes table"]) if notes else "clip transcript equals the takes table"
    # A consistent mishearing is a transcription artefact, not a bad take: canonicalise BOTH sides
    # through `vo.homophones` and judge again. The raw transcript stays in the table as evidence,
    # the note names every respelling applied, and `HOMOPHONE` keeps it distinguishable from a
    # clean MATCH (D148).
    c_expected, c_heard = canon(expected, language), canon(transcript, language)
    if c_expected and c_expected == c_heard:
        fixed = "; ".join(f"{a!r}->{b!r}" for a, b in respellings(transcript, language))
        return "HOMOPHONE", "; ".join(
            notes + ["heard as a homophone of the clip text; raw transcript kept as evidence",
                     f"respellings: {fixed}"])
    # Ordered containment of the expected words in the transcript.
    it = iter(t_words)
    contained = all(any(w == t for t in it) for w in e_words)
    if contained:
        extra = " ".join(w for w in t_words if w not in e_words)
        return "CONTAINS", "; ".join(notes + [f"expected words present in order; whisper adds: {extra!r}"])
    # from here on the words are compared canonically, so a homophone cannot sink a take
    e_words, t_words = c_expected, c_heard
    hit = sum(1 for w in e_words if w in t_words)
    if hit / max(len(e_words), 1) >= 0.5:
        return "PARTIAL", "; ".join(notes + [f"{hit}/{len(e_words)} expected words heard"])
    if len(e_words) == 1 and len(t_words) == 1:
        from difflib import SequenceMatcher

        if SequenceMatcher(None, e_words[0], t_words[0]).ratio() >= 0.6:
            return "PARTIAL", "; ".join(
                notes + [f"phonetic near-match on single word: expected {expected!r}"]
            )
    return "DIFFERS", "; ".join(notes + [f"expected {expected!r}"])


def evidence_note(verdict: str, note: str, language: str, *, shipped: bool = True) -> str:
    if language != "ru":
        return note
    source = "shipped OGG" if shipped else "source MP3 (unshipped)"
    review = " Listen to confirm." if verdict not in {"MATCH", "HOMOPHONE"} else ""
    return f"Whisper-small (ru), {source}: {note}.{review}"


def recheck_verdicts(args) -> int:
    """Re-judge the stored transcripts. The evidence does not change; only the verdict does."""
    from collections import Counter

    cfg = PACKS[args.pack_type]
    takes_path = args.takes or cfg["takes"]
    language = args.language or str(cfg["language"])
    fieldnames, rows, _by_key = load_takes(takes_path, cfg.get("bank"))
    before = Counter(r["verdict"] for r in rows)
    changed = []
    for r in rows:
        if not (r.get("whisper_transcript") or "").strip():
            continue
        clip_s = float(r.get("duration_s") or 0)
        verdict, note = verdict_for(r, r["whisper_transcript"], clip_s, language=language)
        if verdict != r["verdict"]:
            changed.append((r["slot"], r["take_index"], r["verdict"], verdict))
            r["verdict"] = verdict
            r["whisper_note"] = evidence_note(verdict, note, language, shipped=bool(r.get("event_ids")))
    # a no-op recheck must not touch the file: the ledger is hand-editable, and a needless rewrite
    # is the one way a reader can lose an edit to a column this tool does not own
    if changed:
        write_takes(takes_path, fieldnames, rows, cfg.get("bank"), verdicts_only=True)
    after = Counter(r["verdict"] for r in rows)
    print(f"{takes_path.name}: {len(changed)} verdict(s) re-judged")
    for slot, take, was, now in changed:
        print(f"  {slot} take {take}: {was} -> {now}")
    for verdict in sorted(set(before) | set(after)):
        print(f"  {verdict:16} {before[verdict]:3} -> {after[verdict]:3}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pack-type", choices=sorted(PACKS), default="hila")
    ap.add_argument("--model-dir", type=Path, default=None,
                    help="joined Whisper small CTranslate2 dir (see --fetch-model)")
    ap.add_argument("--fetch-model", type=Path, default=None, metavar="DIR",
                    help="download the pinned weights into DIR and exit")
    ap.add_argument("--pack", type=Path, default=None)
    ap.add_argument("--takes", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--language", default=None,
                    help="override spoken language code (defaults to the mod's CONFIG.language)")
    ap.add_argument("--recheck-verdicts", action="store_true",
                    help="re-judge the stored whisper_transcript against clip_text (no audio, no "
                         "model needed): for when the verdict rules change, e.g. the D148 "
                         "homophone table. Rewrites only verdict/whisper_note.")
    args = ap.parse_args(argv)
    if args.fetch_model is not None:
        fetch_model(args.fetch_model)
        return 0
    if args.recheck_verdicts:
        return recheck_verdicts(args)
    if args.model_dir is None:
        ap.error("--model-dir is required (or run --fetch-model first)")
    cfg = PACKS[args.pack_type]
    language = args.language or str(cfg["language"])
    pack = args.pack or cfg["pack"]
    takes_path = args.takes or cfg["takes"]
    out = args.out or takes_path
    if not pack.is_file():
        raise SystemExit(f"missing pack: {pack}")
    fieldnames, take_rows, takes = load_takes(takes_path, cfg.get("bank"))
    for col in WHISPER_SCHEMA:
        if col not in fieldnames:
            fieldnames.append(col)
    clips = sorted(iter_clips(args.pack_type, pack), key=lambda c: (c[1][0].get("slot", c[1][0].get("intent_id", "")), c[0][1]))
    if args.pack_type == "hila_mission":
        clips = [c for c in clips if c[0] in takes]
    # Recorded takes without an event (Geralt cop.drop) have no shipped OGG.
    # Leave their source evidence untouched; reject any other missing take.
    beardlib = args.pack_type in ("arivus", "geralt")
    expected = {key for key, take in takes.items() if not beardlib or take["event_ids"]}
    actual = {key for key, _, _ in clips}
    if expected != actual or len(actual) != len(clips):
        raise SystemExit(f"{pack.name}: missing {expected - actual}, unexpected {actual - expected}, "
                         f"duplicates {len(clips) - len(actual)}")
    if beardlib:
        for key, manifest_rows, _ in clips:
            entry = manifest_rows[0]
            take = takes[key]
            if (entry["sound_id"] != take["sound_id"]
                    or Path(entry["ogg_path"]).name != take["ogg_name"]
                    or entry["source_mp3"] != take["source_file"]):
                raise SystemExit(f"{pack.name}: manifest disagrees with {takes_path.name} for {key}")
    n_files = sum(len(rows) for _key, rows, _audio in clips)
    print(f"{pack.name}: {n_files} files -> {len(clips)} unique clips (language={language})", flush=True)
    results = transcribe(args.model_dir, clips, args.beam_size, language)

    updates: dict[tuple[str, str], dict[str, str]] = {}
    for key, rows, _audio in clips:
        take = takes[key]
        first = rows[0]
        example = first.get("hila_id") or first.get("sound_id") or Path(first.get("ogg_path", "")).name
        clip_s = float(first.get("clip_s") or first.get("duration_s") or 0)
        r = results[key]
        verdict, note = verdict_for(take, r["transcript"], clip_s, language=language)
        updates[key] = {
            "n_ids": str(len(rows)),
            "example_id": str(example),
            "duration_s": str(first.get("clip_s") or first.get("duration_s") or ""),
            "whisper_transcript": r["transcript"],
            "avg_logprob": f"{r['avg_logprob']:.3f}",
            "no_speech_prob": f"{r['no_speech_prob']:.3f}",
            "verdict": verdict,
            "whisper_note": evidence_note(verdict, note, language),
        }
    merged_rows = [{**r, **updates.get((r["slot"], r["take_index"]), {})} for r in take_rows]
    out.parent.mkdir(parents=True, exist_ok=True)
    if out != takes_path:
        # Ledger writes need the untouched IDs, sheets and other banks as well.
        shutil.copyfile(takes_path, out)
    write_takes(out, fieldnames, merged_rows, cfg.get("bank"))
    from collections import Counter
    print(f"wrote {out}")
    for verdict, n in sorted(Counter(r["verdict"] for r in merged_rows).items()):
        print(f"  {verdict:16} {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
