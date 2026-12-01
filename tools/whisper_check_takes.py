#!/usr/bin/env python3
"""Run Whisper over the shipped Hila stream pack and its source cuts; compare both to the takes table.

`voice_lines_vox/miranda_lawson/hila_stream_takes.csv` is the hand-curated clip per slot: the
source file, the time window (or `splits`), `cut_line` (the wording the slot is meant to carry)
and, for the OGG cuts, `clip_text` (what the curator believes the cut says). Until this tool
existed the `verification` column could only say what had *not* been done ("not Whisper
verified", "cut not independently verified"), because the Whisper model hosts were unreachable
from the build environment. This tool does the check:

1. **The mod file.** Every shipped `soundbanks/streamed/regular_vox/<id>.stream` of
   `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` is decoded with `tools/pd2-las/wwise_ima.py`
   (one clip per slot; the pack writes the same bytes under every id of a slot) and transcribed.
   That is what the game will play, after the ADPCM encode and the level match.
2. **The source cut.** The takes row's own window is cut from the decoded source OGG/MP3 and
   transcribed the same way, so an encode that changed what is heard shows up as a difference.
3. **The full source**, with word timestamps: the fresh transcript is compared with the table's
   `source_whisper_transcript` / `source_corrected_transcript`, and the words whose midpoint falls
   inside the window are compared with `cut_line` / `clip_text` — an independent read of the cut
   boundaries, with flags where a word straddles an edge.

Each transcript is compared with the expected line on normalised word tokens (case, punctuation
and apostrophes dropped): identical -> `MATCH`; the clip carries extra words -> `CLIP_EXTRA_WORDS`;
the clip is missing words -> `CLIP_MISSING_WORDS`; otherwise word-level Levenshtein ratio >= 0.5
-> `CLOSE_DIFFERENT_WORDING`, else `MISMATCH`. Whisper mishears clean audio too, so every verdict
is a flag for a human ear, not a verdict on the pack; the report keeps the raw transcript, the
word timings, the average log-probability and the no-speech probability next to each verdict.

The model is any faster-whisper (CTranslate2) directory: `model.bin`, `config.json`,
`tokenizer.json`, `vocabulary.json`. Pass it with `--model`; this tool never downloads one.
Transcriptions are cached by audio content under `build/whisper_cache/`, so a second run with
the same model and settings only re-reads the cache.

    python tools/whisper_check_takes.py --model /path/to/whisper-small-int8
    python tools/whisper_check_takes.py --model ... --update-verification   # write `verification`

Dependencies beyond the toolkit's: `faster-whisper` (with `av`, which decodes OGG/MP3 without an
ffmpeg binary) and optionally `scipy` for the 44.1 -> 16 kHz resample (a numpy FFT resample is
the fallback). `py7zr` unpacks the reference archives when `--sources` is not given.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import difflib
import hashlib
import io
import json
import re
import sys
import zipfile
from math import gcd
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]
import wwise_ima  # noqa: E402  (the .stream decoder the pack builder encodes with)

TAKES = ROOT / "voice_lines_vox/miranda_lawson/hila_stream_takes.csv"
REPORT = ROOT / "voice_lines_vox/miranda_lawson/hila_stream_takes_whisper_check.csv"
PACK = ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip"
ARCHIVES = (
    ROOT / "references/voice/Голос Лоусон.7z",
    ROOT / "references/voice/LAWSON VOICE (PAYDAY 2).7z",
)
CACHE = ROOT / "build/whisper_cache/transcripts.json"
SOURCES = ROOT / "build/whisper_sources"
RATE = 16000
#: the placeholder the takes table carries in `clip_text` for TTS takes whose wording nobody has read
CLIP_TEXT_PLACEHOLDER = "(Mira TTS take; text unverified)"
#: how far a word boundary may sit from a window edge before the cut is called mid-word (s)
EDGE_TOLERANCE = 0.10

REPORT_FIELDS = [
    "intent_id", "source_mp3", "t_start", "t_end", "splits", "cut_line", "clip_text",
    "stream_ids", "stream_seconds",
    "stream_transcript", "stream_words", "stream_logprob", "stream_no_speech",
    "source_cut_transcript", "sim_stream_vs_source_cut",
    "full_source_transcript", "full_source_words", "full_source_seconds",
    "csv_whisper_transcript", "csv_corrected_transcript", "sim_full_vs_csv_whisper",
    "words_in_window", "window_edge_flags",
    "sim_cut_line_stream", "verdict",
    "sim_clip_text_stream", "verdict_clip_text",
    "flags", "verification",
]


# --- audio ---------------------------------------------------------------------------------------

def _resample_fft(x: np.ndarray, rate: int) -> np.ndarray:
    """The no-scipy fallback: resample by truncating/zero-padding the spectrum."""
    n = int(round(len(x) * RATE / rate))
    return (np.fft.irfft(np.fft.rfft(x), n=n) * (n / len(x))).astype(np.float32)


def resample(x: np.ndarray, rate: int) -> np.ndarray:
    """Mono float32 at RATE from mono float32 at `rate` (polyphase FIR; FFT fallback)."""
    if rate == RATE:
        return x.astype(np.float32)
    try:
        from scipy.signal import resample_poly
    except ImportError:
        return _resample_fft(x, rate)
    g = gcd(rate, RATE)
    return resample_poly(x, RATE // g, rate // g).astype(np.float32)


def decode_stream(blob: bytes) -> np.ndarray:
    """A Wwise IMA ADPCM `.stream` as mono float32 at RATE (the pack's own decoder)."""
    rate, pcm = wwise_ima.decode_file(blob)
    mono = pcm.astype(np.float32) / 32768.0
    if mono.ndim == 2:
        mono = mono.mean(axis=1)
    return resample(mono, rate)


def decode_file(path: Path) -> np.ndarray:
    """Any source audio (OGG Vorbis, MP3) as mono float32 at RATE through PyAV."""
    from faster_whisper import decode_audio
    return decode_audio(str(path), sampling_rate=RATE)


def parse_splits(spec: str) -> list[tuple[float, float]]:
    out = []
    for bit in (spec or "").split("|"):
        if "-" in bit:
            a, b = bit.split("-", 1)
            out.append((float(a), float(b)))
    return out


def windows(row: dict) -> list[tuple[float, float]]:
    """The takes row's cut, the way `build_hila_stream_mod.cut_clip` reads it."""
    return parse_splits(row.get("splits", "")) or [(float(row["t_start"]), float(row["t_end"]))]


def cut(full: np.ndarray, wins: list[tuple[float, float]]) -> np.ndarray:
    return np.concatenate([full[int(a * RATE):int(b * RATE)] for a, b in wins])


# --- transcripts ---------------------------------------------------------------------------------

class Transcriber:
    """faster-whisper behind a content-keyed cache; one model, many short clips."""

    def __init__(self, model_dir: Path, cache: Path, beam: int, language: str, threads: int):
        from faster_whisper import WhisperModel
        self.model = WhisperModel(str(model_dir), device="cpu", compute_type="int8", cpu_threads=threads)
        self.cache_path = cache
        self.params = {"beam": beam, "language": language}
        self.cache: dict[str, dict] = {}
        if cache.is_file():
            self.cache = json.loads(cache.read_text(encoding="utf-8"))
        self.new = 0

    def key(self, audio: np.ndarray) -> str:
        h = hashlib.sha1(np.ascontiguousarray(audio, np.float32).tobytes()).hexdigest()[:20]
        return h + hashlib.sha1(json.dumps(self.params, sort_keys=True).encode()).hexdigest()[:8]

    def run(self, audio: np.ndarray) -> dict:
        key = self.key(audio)
        if key not in self.cache:
            segments, info = self.model.transcribe(
                audio, language=self.params["language"], beam_size=self.params["beam"],
                temperature=0.0, condition_on_previous_text=False, vad_filter=False,
                word_timestamps=True,
            )
            segments = list(segments)
            words = [
                {"w": w.word.strip(), "s": round(float(w.start), 3), "e": round(float(w.end), 3),
                 "p": round(float(w.probability), 3)}
                for s in segments for w in (s.words or [])
            ]
            # faster-whisper 1.2 keeps the confidence figures on the segments, not on TranscriptionInfo
            logprob = (sum(float(s.avg_logprob) for s in segments) / len(segments)) if segments else float("nan")
            no_speech = max((float(s.no_speech_prob) for s in segments), default=1.0)
            self.cache[key] = {
                "text": " ".join(s.text.strip() for s in segments).strip(),
                "words": words,
                "logprob": round(logprob, 3) if np.isfinite(logprob) else None,
                "no_speech": round(no_speech, 3),
                "duration": round(float(info.duration), 3),
            }
            self.new += 1
            if self.new % 10 == 0:
                self.save()
        return self.cache[key]

    def save(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache), encoding="utf-8")


def fmt_words(words: list[dict]) -> str:
    return " ".join(f"{w['w']}@{w['s']:.2f}-{w['e']:.2f}" for w in words)


# --- comparison ----------------------------------------------------------------------------------

def tokens(text: str) -> list[str]:
    t = (text or "").lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"[^a-z0-9' ]+", " ", t).replace("'", "")
    return t.split()


def levenshtein(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def contains(hay: list[str], needle: list[str]) -> bool:
    return len(needle) > 0 and any(hay[i:i + len(needle)] == needle for i in range(len(hay) - len(needle) + 1))


def similarity(expected: str, heard: str) -> tuple[float, str]:
    """(word-level similarity 0..1, verdict label) of `heard` against `expected`."""
    a, b = tokens(expected), tokens(heard)
    if not b:
        return 0.0, "NO_SPEECH"
    if a == b:
        return 1.0, "MATCH"
    if len(b) > len(a) and contains(b, a):
        return round(len(a) / len(b), 2), "CLIP_EXTRA_WORDS"
    if len(a) > len(b) and contains(a, b):
        return round(len(b) / len(a), 2), "CLIP_MISSING_WORDS"
    ratio = 1.0 - levenshtein(a, b) / max(len(a), len(b))
    if ratio < 0.5 and char_ratio(expected, heard) >= 0.75:
        ratio = 0.5  # a spelling variant of the same sounds ("Damn it." / "Dammit")
    return round(ratio, 2), "CLOSE_DIFFERENT_WORDING" if ratio >= 0.5 else "MISMATCH"


def char_ratio(a: str, b: str) -> float:
    return round(difflib.SequenceMatcher(None, " ".join(tokens(a)), " ".join(tokens(b))).ratio(), 2)


def words_in_windows(words: list[dict], wins: list[tuple[float, float]]) -> tuple[list[dict], list[str]]:
    """Words whose midpoint lies in a window, and flags where a word straddles a window edge."""
    inside = [w for w in words if any(a <= (w["s"] + w["e"]) / 2 <= b for a, b in wins)]
    flags = []
    for a, b in wins:
        for w in words:
            mid = (w["s"] + w["e"]) / 2
            if mid < a and w["e"] > a + EDGE_TOLERANCE:
                flags.append(f"cut starts inside '{w['w']}' ({w['s']:.2f}-{w['e']:.2f}) at {a:.2f}")
            if mid > b and w["s"] < b - EDGE_TOLERANCE:
                flags.append(f"cut ends inside '{w['w']}' ({w['s']:.2f}-{w['e']:.2f}) at {b:.2f}")
    return inside, sorted(set(flags))


# --- inputs --------------------------------------------------------------------------------------

def load_takes(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["kind"] == "slot"]


def load_pack(zip_path: Path) -> tuple[list[dict], dict[str, bytes]]:
    """The pack manifest rows and every shipped `.stream` blob keyed by Hila id."""
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        manifest = next(n for n in names if n.endswith("hila_stream_map.csv"))
        with z.open(manifest) as f:
            rows = list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")))
        blobs = {Path(n).stem: z.read(n) for n in names if n.endswith(".stream")}
    return rows, blobs


def extract_sources(wanted: set[str], dest: Path) -> dict[str, Path]:
    """Unpack the archive members this check reads; returns file name -> extracted file."""
    import py7zr
    dest.mkdir(parents=True, exist_ok=True)
    out: dict[str, Path] = {}
    for archive in ARCHIVES:
        if not archive.is_file():
            continue
        with py7zr.SevenZipFile(archive) as z:
            targets = [p for p in z.getnames() if Path(p).name in wanted]
            if targets and not all((dest / p).is_file() for p in targets):
                z.extract(targets=targets, path=dest)
            out.update({Path(p).name: dest / p for p in targets})
    return out


def find_sources(names: set[str], dirs: list[Path]) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for d in dirs:
        for p in d.rglob("*"):
            if p.is_file() and p.name in names and p.name not in found:
                found[p.name] = p
    return found


# --- main ----------------------------------------------------------------------------------------

def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--model", type=Path, required=True,
                   help="faster-whisper model directory (model.bin, config.json, ...)")
    p.add_argument("--label", help="model name for the `verification` text (default: the model directory's name)")
    p.add_argument("--takes", type=Path, default=TAKES)
    p.add_argument("--pack", type=Path, default=PACK)
    p.add_argument("--sources", type=Path, nargs="*",
                   help="directories holding the extracted archives (default: unpack what is needed "
                        "into build/whisper_sources)")
    p.add_argument("--out", type=Path, default=REPORT, help="the per-take report CSV")
    p.add_argument("--cache", type=Path, default=CACHE)
    p.add_argument("--beam", type=int, default=5)
    p.add_argument("--language", default="en")
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--update-verification", action="store_true",
                   help="rewrite the `verification` column of the takes table from the report (CRLF kept)")
    args = p.parse_args(argv)
    label = args.label or args.model.resolve().name
    today = datetime.date.today().isoformat()

    takes = load_takes(args.takes)
    pack_rows, blobs = load_pack(args.pack)
    shipped: dict[str, list[str]] = {}
    for r in pack_rows:
        if not r["skipped"] and r["hila_id"] in blobs:
            shipped.setdefault(r["slot"], []).append(r["hila_id"])

    wanted = {Path(r["source_mp3"]).name for r in takes}
    if args.sources:
        src = find_sources(wanted, args.sources)
    else:
        src = extract_sources(wanted, SOURCES)
    missing = sorted(wanted - set(src))
    if missing:
        raise SystemExit(f"sources not found: {missing}")

    tr = Transcriber(args.model, args.cache, args.beam, args.language, args.threads)
    report: list[dict] = []
    for row in takes:
        slot = row["intent_id"]
        wins = windows(row)
        cut_line, clip_text = row["cut_line"], row["clip_text"]
        source = src[Path(row["source_mp3"]).name]
        full = decode_file(source)
        full_t = tr.run(full)
        src_cut_t = tr.run(cut(full, wins))
        flags: list[str] = []

        ids = shipped.get(slot, [])
        stream_t = None
        stream_secs = 0.0
        if ids:
            # one clip per slot: the pack writes the same bytes under every id, so decode one
            blob = blobs[ids[0]]
            rate, pcm = wwise_ima.decode_file(blob)
            stream_secs = round(pcm.shape[0] / rate, 3)
            stream_t = tr.run(decode_stream(blob))
        else:
            flags.append("no shipped .stream for this slot")

        heard = stream_t["text"] if stream_t else ""
        sim_stream, verdict = similarity(cut_line, heard)
        has_clip_text = clip_text and clip_text.strip() != CLIP_TEXT_PLACEHOLDER
        sim_clip, verdict_clip = similarity(clip_text if has_clip_text else cut_line, heard)
        if stream_t and tokens(heard) != tokens(src_cut_t["text"]):
            flags.append(f"stream and source cut transcribe differently (source cut: \"{src_cut_t['text']}\")")
        in_win, edge_flags = words_in_windows(full_t["words"], wins)
        window_text = " ".join(w["w"] for w in in_win)
        flags.extend(edge_flags)
        if stream_t and stream_t["logprob"] is not None and stream_t["logprob"] < -1.0:
            flags.append(f"low confidence (logprob {stream_t['logprob']})")
        if stream_t and stream_t["no_speech"] > 0.6:
            flags.append(f"no-speech probability {stream_t['no_speech']}")

        def rel(expected: str, verdict_: str) -> str:
            return f"matches {expected}" if verdict_ == "MATCH" else f"differs from {expected} ({verdict_})"

        prefix = f"Whisper {label} ({args.language}) {today}: .stream heard \"{heard}\""
        if has_clip_text:
            # clip_text is what the curator says the cut says; cut_line is the slot's intended wording
            expected_clip = "clip_text \"" + clip_text + "\""
            verification = f"{prefix}; {rel(expected_clip, verdict_clip)}; {rel('cut_line', verdict)}"
        else:
            verification = f"{prefix}; {rel('cut_line', verdict)}"

        report.append({
            "intent_id": slot,
            "source_mp3": row["source_mp3"],
            "t_start": row["t_start"],
            "t_end": row["t_end"],
            "splits": row["splits"],
            "cut_line": cut_line,
            "clip_text": clip_text,
            "stream_ids": "|".join(ids),
            "stream_seconds": stream_secs,
            "stream_transcript": heard,
            "stream_words": fmt_words(stream_t["words"]) if stream_t else "",
            "stream_logprob": stream_t["logprob"] if stream_t else "",
            "stream_no_speech": stream_t["no_speech"] if stream_t else "",
            "source_cut_transcript": src_cut_t["text"],
            "sim_stream_vs_source_cut": char_ratio(src_cut_t["text"], heard),
            "full_source_transcript": full_t["text"],
            "full_source_words": fmt_words(full_t["words"]),
            "full_source_seconds": full_t["duration"],
            "csv_whisper_transcript": row["source_whisper_transcript"],
            "csv_corrected_transcript": row["source_corrected_transcript"],
            "sim_full_vs_csv_whisper": char_ratio(row["source_whisper_transcript"], full_t["text"])
            if row["source_whisper_transcript"] else "",
            "words_in_window": window_text,
            "window_edge_flags": " | ".join(edge_flags),
            "sim_cut_line_stream": sim_stream,
            "verdict": verdict,
            "sim_clip_text_stream": sim_clip,
            "verdict_clip_text": verdict_clip if has_clip_text else "",
            "flags": " | ".join(flags),
            "verification": verification,
        })
        print(f"[{len(report):2d}/{len(takes)}] {slot:26s} {verdict:22s} heard=\"{heard}\"  "
              f"cut_line=\"{cut_line}\"", flush=True)
    tr.save()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REPORT_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(report)

    if args.update_verification:
        with args.takes.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fields, rows = reader.fieldnames, list(reader)
        by_slot = {r["intent_id"]: r["verification"] for r in report}
        for r in rows:
            if r["kind"] == "slot" and r["intent_id"] in by_slot:
                r["verification"] = by_slot[r["intent_id"]]
        with args.takes.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
            w.writeheader()
            w.writerows(rows)
        print(f"verification column rewritten in {args.takes}")

    counts: dict[str, int] = {}
    for r in report:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print(f"\n{len(report)} takes vs cut_line: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    counts = {}
    for r in report:
        if r["verdict_clip_text"]:
            counts[r["verdict_clip_text"]] = counts.get(r["verdict_clip_text"], 0) + 1
    print("vs clip_text (OGG rows): " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    print(f"report: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
