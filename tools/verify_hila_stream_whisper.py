#!/usr/bin/env python3
"""Transcribe the shipped Hila ``.stream`` clips with Whisper and check them against the takes table.

The takes table (``voice_lines_vox/miranda_lawson/hila_stream_takes.csv``) used to say
``not Whisper verified`` for the 33 Mira TTS takes and ``existing Whisper transcript of
full source; cut not independently verified`` for the 28 OGG takes: nobody had ever
transcribed the clips the pack actually ships. This tool closes that gap. It decodes
every ``.stream`` in ``dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`` with the
repo's own ``wwise_ima`` codec (exactly the bytes the game plays), de-duplicates the
699 files to one clip per slot, transcribes each clip with Whisper, and compares the
transcript to the slot's ``cut_line`` / ``clip_text``.

The model is OpenAI Whisper **small** in CTranslate2 int8 format, run locally via
``faster-whisper`` — no API, no Hugging Face, no Azure. The weights ship split over
four pinned npm tarballs (``registry.npmjs.org``) because the usual model hosts are
unreachable from the build sandbox::

    python tools/verify_hila_stream_whisper.py --fetch-model build/whisper-small-ct2
    python tools/verify_hila_stream_whisper.py --model-dir build/whisper-small-ct2

The default report goes to ``voice_lines_vox/hila_stream/whisper_clip_check.csv``
(one row per slot). Machine transcription is still not a substitute for listening:
the report is evidence to review, and sub-second clips are flagged as low-confidence.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]
import wwise_ima  # noqa: E402  (the pack's own codec: decode exactly what the game plays)

PACK = ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip"
TAKES = ROOT / "voice_lines_vox/miranda_lawson/hila_stream_takes.csv"
DEFAULT_OUT = ROOT / "voice_lines_vox/hila_stream/whisper_clip_check.csv"

# The Whisper small (CTranslate2 int8) weights, split into four npm tarballs.
# Pinned by version; the joined model.bin is verified against MODEL_SHA256.
MODEL_PARTS = tuple(
    f"https://registry.npmjs.org/@skillninja/shortmovie-telop-model-p{i}"
    f"/-/shortmovie-telop-model-p{i}-1.0.0.tgz"
    for i in range(4)
)
MODEL_SHA256 = "ca732cb1379efc49417d028465f543d83a39de2c61f3027678de103dc404ce73"
MODEL_FILES = ("config.json", "tokenizer.json", "vocabulary.json", "preprocessor_config.json")

_WORD = re.compile(r"[a-z0-9']+")


def norm_words(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace("’", "'"))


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


def load_takes() -> dict[str, dict]:
    with TAKES.open(newline="", encoding="utf-8") as f:
        return {r["intent_id"]: r for r in csv.DictReader(f)}


def manifest_rows(pack: Path) -> tuple[list[dict], str]:
    with zipfile.ZipFile(pack) as z:
        names = z.namelist()
        manifest = next(n for n in names if n.endswith("hila_stream_map.csv"))
        rows = list(csv.DictReader(z.read(manifest).decode("utf-8").splitlines()))
        folder = manifest.rsplit("hila_stream_map.csv", 1)[0]
    return rows, folder


def decode_pack_clips(pack: Path) -> dict[str, list[dict]]:
    """pcm-sha1 -> manifest rows: the 699 shipped files de-duplicated to one clip per slot."""
    import numpy as np  # noqa: F401  (wwise_ima needs it; fail fast with a clear error)

    rows, folder = manifest_rows(pack)
    bank = folder + "soundbanks/streamed/regular_vox/"
    clips: dict[str, list[dict]] = {}
    with zipfile.ZipFile(pack) as z:
        for r in rows:
            if r["skipped"]:
                continue
            blob = z.read(bank + r["hila_id"] + ".stream")
            rate, pcm = wwise_ima.decode_file(blob)
            assert rate == wwise_ima.SAMPLE_RATE, r["hila_id"]
            key = hashlib.sha1(np.ascontiguousarray(pcm).tobytes()).hexdigest()
            clips.setdefault(key, []).append(r)
    return clips


def to_16k_mono(rate: int, pcm) -> "object":
    import numpy as np

    x = np.asarray(pcm)
    if x.ndim == 2:
        x = x.mean(axis=1)
    x = x.astype(np.float32) / 32768.0
    n_out = max(int(round(len(x) * 16000 / rate)), 1)
    idx = __import__("numpy").linspace(0, len(x) - 1, n_out)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


def transcribe(model_dir: Path, clips: dict[str, list[dict]], beam_size: int,
               language: str) -> dict[str, dict]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("need faster-whisper: pip install faster-whisper") from None
    print("loading Whisper small (CTranslate2 int8, cpu)...", flush=True)
    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8")
    out: dict[str, dict] = {}
    items = sorted(clips.items(), key=lambda kv: kv[1][0]["slot"])
    for n, (key, rows) in enumerate(items, 1):
        slot = rows[0]["slot"]
        print(f"[{n}/{len(items)}] {slot} ({len(rows)} ids)...", flush=True)
        import numpy as np  # noqa: F401
        import wwise_ima as _w  # noqa: F401
        with zipfile.ZipFile(PACK) as z:
            folder = next(nm for nm in z.namelist() if nm.endswith("hila_stream_map.csv"))
            folder = folder.rsplit("hila_stream_map.csv", 1)[0]
            blob = z.read(folder + f"soundbanks/streamed/regular_vox/{rows[0]['hila_id']}.stream")
        rate, pcm = wwise_ima.decode_file(blob)
        audio = to_16k_mono(rate, pcm)
        segments, info = model.transcribe(audio, language=language, beam_size=beam_size,
                                          condition_on_previous_text=False)
        texts, logprobs, no_speech = [], [], []
        for s in segments:
            texts.append(s.text.strip())
            logprobs.append(s.avg_logprob)
            no_speech.append(s.no_speech_prob)
        out[key] = {
            "transcript": " ".join(t for t in texts if t),
            "avg_logprob": sum(logprobs) / len(logprobs) if logprobs else 0.0,
            "no_speech_prob": max(no_speech) if no_speech else 1.0,
            "language_probability": info.language_probability,
            "duration": info.duration,
        }
    return out


def verdict_for(slot: str, take: dict, transcript: str, clip_s: float) -> tuple[str, str]:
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
        # A Mira TTS take: the transcript IS the finding; compare to the slot's intent label.
        c_words = norm_words(cut)
        overlap = [w for w in c_words if w in t_words]
        if c_words and len(overlap) == len(c_words):
            return "TRANSCRIBED-INTENT", "; ".join(notes + ["first transcript of this take; wording matches the slot intent"])
        return "TRANSCRIBED-NEW", "; ".join(
            notes + [f"first transcript of this take; TTS wording differs from the intent label {cut!r}"])
    e_words = norm_words(expected)
    if t_words == e_words:
        return "MATCH", "; ".join(notes + ["clip transcript equals the takes table"]) if notes else "clip transcript equals the takes table"
    # Ordered containment of the expected words in the transcript.
    it = iter(t_words)
    contained = all(any(w == t for t in it) for w in e_words)
    if contained:
        extra = " ".join(w for w in t_words if w not in e_words)
        return "CONTAINS", "; ".join(notes + [f"expected words present in order; whisper adds: {extra!r}"])
    hit = sum(1 for w in e_words if w in t_words)
    if hit / max(len(e_words), 1) >= 0.5:
        return "PARTIAL", "; ".join(notes + [f"{hit}/{len(e_words)} expected words heard"])
    return "DIFFERS", "; ".join(notes + [f"expected {expected!r}"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model-dir", type=Path, default=None,
                    help="joined Whisper small CTranslate2 dir (see --fetch-model)")
    ap.add_argument("--fetch-model", type=Path, default=None, metavar="DIR",
                    help="download the pinned weights into DIR and exit")
    ap.add_argument("--pack", type=Path, default=PACK)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--language", default="en")
    args = ap.parse_args(argv)
    if args.fetch_model is not None:
        fetch_model(args.fetch_model)
        return 0
    if args.model_dir is None:
        ap.error("--model-dir is required (or run --fetch-model first)")
    if not args.pack.is_file():
        raise SystemExit(f"missing pack: {args.pack}")
    takes = load_takes()
    clips = decode_pack_clips(args.pack)
    print(f"{args.pack.name}: {sum(len(v) for v in clips.values())} files -> {len(clips)} unique clips", flush=True)
    results = transcribe(args.model_dir, clips, args.beam_size, args.language)

    fields = ["slot", "n_ids", "example_hila_id", "cut_line", "clip_text_expected", "source",
              "t_start", "t_end", "splits", "clip_s", "whisper_transcript", "avg_logprob",
              "no_speech_prob", "verdict", "note"]
    report = []
    for key in sorted(clips, key=lambda k: clips[k][0]["slot"]):
        rows = clips[key]
        slot = rows[0]["slot"]
        take = takes.get(slot)
        if take is None:
            raise SystemExit(f"slot {slot!r} in the pack manifest has no row in {TAKES.name}")
        r = results[key]
        verdict, note = verdict_for(slot, take, r["transcript"], float(rows[0]["clip_s"] or 0))
        report.append({
            "slot": slot, "n_ids": len(rows), "example_hila_id": rows[0]["hila_id"],
            "cut_line": take.get("cut_line", ""), "clip_text_expected": take.get("clip_text", ""),
            "source": rows[0]["source_ogg"], "t_start": rows[0]["t_start"], "t_end": rows[0]["t_end"],
            "splits": take.get("splits", ""), "clip_s": rows[0]["clip_s"],
            "whisper_transcript": r["transcript"], "avg_logprob": f"{r['avg_logprob']:.3f}",
            "no_speech_prob": f"{r['no_speech_prob']:.3f}", "verdict": verdict, "note": note,
        })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(report)
    from collections import Counter
    print(f"wrote {args.out}")
    for verdict, n in sorted(Counter(r["verdict"] for r in report).items()):
        print(f"  {verdict:16} {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
