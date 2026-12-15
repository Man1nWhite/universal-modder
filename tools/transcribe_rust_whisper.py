#!/usr/bin/env python3
"""Transcribe primary character reference WAV archives with Whisper small (CTranslate2 int8).

Reads the split 7z archives in ``references/voice/`` for Rust, Hila, Sydney, Hoxton,
and/or Clover (or pre-extracted WAV directories under ``build/<char>_wavs``), transcribes
every PCM WAV locally
using ``faster-whisper`` and the pinned npm Whisper small weights
(``tools/verify_vo_whisper.py --fetch-model``), and writes the drafts to
``build/transcripts.csv`` (untracked output; the ledger carries the absorbed drafts).

**D156: the five reference archives were deleted from ``references/voice/`` on 2026-12-15.**
Their member inventory, drafts and verdicts live on the ledger rows; this tool now fails
closed unless ``--wav-dir`` already holds the extracted WAVs (it never deletes anything and
cannot re-download what is gone — recover the archives from git history first).

To stay fast on CPU without sacrificing accuracy, short clips are packed into ~27 s windows
separated by 1.4 s of silence and aligned back to their exact clip spans using Whisper word
timestamps; any clip that comes back empty, has an ambiguous word near a silence boundary,
runs longer than 10 s, or scores low confidence (``avg_logprob < -0.9`` or
``no_speech_prob > 0.5``) is automatically re-transcribed standalone.

    python tools/verify_vo_whisper.py --fetch-model build/whisper-small-ct2
    python tools/transcribe_rust_whisper.py --character Rust
    python tools/transcribe_rust_whisper.py --character Hila --character Sydney
"""
from __future__ import annotations

import argparse
import csv
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VOICE_DIR = ROOT / "references" / "voice"
#: untracked, regenerable output — the ledger is the absorbed record of these drafts
TRANSCRIPTS_CSV = ROOT / "build" / "transcripts.csv"
LEDGERS = {
    "Rust": ROOT / "voice_lines_vox" / "big_table_rust.csv",
    "Hila": ROOT / "voice_lines_vox" / "big_table_hila.csv",
    "Sydney": ROOT / "voice_lines_vox" / "big_table_sydney.csv",
    "Hoxton": ROOT / "voice_lines_vox" / "big_table_hoxton.csv",
    "Clover": ROOT / "voice_lines_vox" / "big_table_clover.csv",
}

#: archive stem (the tracked names before D156 deleted them) and expected WAV count
CHARACTER_ARCHIVES = {
    "Rust": ("Rust.7z", 1315),
    "Hila": ("Hila.7z", 1089),
    "Sydney": ("Sydney.7z", 1310),
    "Hoxton": ("Hoxton.7z", 472),
    "Clover": ("Clover.7z", 306),
}
ENGINE_LABEL = "faster-whisper small (ct2 int8, en)"
TRANSCRIPT_FIELDS = [
    "source_archive", "bank", "source_file", "id", "fmt", "rate_hz", "channels",
    "duration_s", "engine", "transcript", "note",
]

PD2_PROMPT_TEMPLATE = (
    "PAYDAY 2 heister {character} voice lines: Cloaker, Bulldozer, Dozer, Taser, Shield, "
    "Sniper, Medic, Captain Winters, SWAT, turret, drill, thermal drill, keycard, vault, "
    "pager, Dallas, Wolf, Chains, Houston, Hoxton, Wick, Clover, Dragan, Jacket, "
    "Bonnie, Sokol, Jiro, Bodhi, Jimmy, Sydney, Rust, Scarface, Sangres, Duke, "
    "Joy, Ethan, Hila, Bain, civilian, hostage, get down, zip tie, med bag, medic bag, "
    "ammo bag, first aid kit, body bag, ECM, loot, thermal paste, C4, shaped charge."
)

SAMPLE_RATE_WHISPER = 16000
GAP_S = 1.4
LEAD_S = 0.3
MAX_WINDOW_S = 27.0
BOUNDARY_MARGIN_S = 0.55
STANDALONE_MAX_DUR_S = 10.0


def extract_archive(character: str, out_dir: Path) -> Path:
    """Concatenate and extract the split 7z archive for ``character`` into ``out_dir`` if needed."""
    archive_name, expected_count = CHARACTER_ARCHIVES[character]
    existing = list(out_dir.rglob("*.wav")) if out_dir.exists() else []
    if len(existing) == expected_count:
        return out_dir
    import py7zr

    parts = sorted(VOICE_DIR.glob(f"{archive_name}*"))
    if not parts:
        raise SystemExit(
            f"missing {VOICE_DIR / archive_name}* parts: the reference archives were deleted "
            "on 2026-12-15 (D156). The ledger rows carry the absorbed drafts; restore the "
            "archives from git history or point --wav-dir at extracted WAVs."
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        joined = Path(td) / f"{character.lower()}.7z"
        with joined.open("wb") as out:
            for p in parts:
                out.write(p.read_bytes())
        with py7zr.SevenZipFile(joined) as z:
            z.extractall(out_dir)
    return out_dir


def load_wav_16k(path: Path) -> tuple[int, int, float, np.ndarray]:
    """Return ``(sample_rate, channels, duration_s, float32_16k_mono)``."""
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        n = w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError(f"{path}: unsupported sample width {sw}")
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        pcm = pcm.reshape(-1, ch).mean(axis=1)
    dur = n / float(sr)
    if sr == SAMPLE_RATE_WHISPER:
        audio16 = pcm
    else:
        n_out = max(int(round(len(pcm) * SAMPLE_RATE_WHISPER / sr)), 1)
        idx = np.linspace(0, len(pcm) - 1, n_out)
        audio16 = np.interp(idx, np.arange(len(pcm)), pcm).astype(np.float32)
    return sr, ch, dur, audio16


def load_character_inventory(character: str) -> list[dict[str, str]]:
    """The ledger's id rows for ``character``: member paths, folders and ids to transcribe."""
    import sys
    sys.path[:0] = [str(ROOT / "tools")]
    from vo import ledger as ledger_mod

    rows = [r for r in ledger_mod.read_ledger(LEDGERS[character])
            if r["kind"] == "id" and r["member_path"].strip()]
    # the archive's folder is the member path's parent (the ledger dropped `archive_folder`)
    folder = lambda r: r["member_path"].replace("\\", "/").rsplit("/", 1)[0]  # noqa: E731
    rows.sort(key=lambda r: (folder(r), int(r["stream_id"])))
    return [{"id": r["stream_id"], "archive_folder": folder(r),
             "member_path": r["member_path"]} for r in rows]


def transcribe_standalone(model, audio16: np.ndarray, beam_size: int, prompt: str) -> tuple[str, float, float]:
    segs, _ = model.transcribe(
        audio16,
        language="en",
        beam_size=beam_size,
        condition_on_previous_text=False,
        initial_prompt=prompt,
        vad_filter=False,
    )
    segs = list(segs)
    text = " ".join(s.text.strip() for s in segs if s.text.strip())
    avg_lp = sum(s.avg_logprob for s in segs) / len(segs) if segs else 0.0
    max_nsp = max(s.no_speech_prob for s in segs) if segs else 1.0
    return text, avg_lp, max_nsp


def clean_clip_text(text: str) -> str:
    """Clean trailing comma artifacts from packed-window segmentation."""
    t = " ".join(text.split()).strip()
    if t.endswith(","):
        t = t[:-1].rstrip() + "."
    return t


def transcribe_batch(model, batch: list[dict], beam_size: int, prompt: str) -> dict[str, tuple[str, float, float, bool]]:
    """Transcribe a packed batch; return ``{key: (text, avg_lp, max_nsp, needs_fallback)}``."""
    lead = np.zeros(int(LEAD_S * SAMPLE_RATE_WHISPER), dtype=np.float32)
    gap = np.zeros(int(GAP_S * SAMPLE_RATE_WHISPER), dtype=np.float32)
    parts = [lead]
    spans: list[tuple[str, float, float, float]] = []
    pos = len(lead) / float(SAMPLE_RATE_WHISPER)
    for item in batch:
        a_len = len(item["audio16"]) / float(SAMPLE_RATE_WHISPER)
        spans.append((item["key"], item["dur"], pos, pos + a_len))
        parts.append(item["audio16"])
        parts.append(gap)
        pos += a_len + GAP_S
    buf = np.concatenate(parts)

    segs, _ = model.transcribe(
        buf,
        language="en",
        beam_size=beam_size,
        condition_on_previous_text=False,
        initial_prompt=prompt,
        word_timestamps=True,
        vad_filter=False,
    )
    segs = list(segs)

    words_by_key: dict[str, list[str]] = {k: [] for k, _, _, _ in spans}
    lps_by_key: dict[str, list[float]] = {k: [] for k, _, _, _ in spans}
    nsps_by_key: dict[str, list[float]] = {k: [] for k, _, _, _ in spans}
    boundary_flag: dict[str, bool] = {k: False for k, _, _, _ in spans}

    def _assign(start: float, end: float, text: str, lp: float, nsp: float) -> None:
        mid = 0.5 * (start + end)
        best_k = None
        best_dist = 1e9
        for k, _dur, a, b in spans:
            if (a - BOUNDARY_MARGIN_S) <= mid <= (b + BOUNDARY_MARGIN_S):
                dist = 0.0 if a <= mid <= b else min(abs(mid - a), abs(mid - b))
                if dist < best_dist:
                    best_dist = dist
                    best_k = k
        if best_k is not None:
            words_by_key[best_k].append(text)
            lps_by_key[best_k].append(lp)
            nsps_by_key[best_k].append(nsp)
            if best_dist > 0.35:
                boundary_flag[best_k] = True
        else:
            for k, _dur, a, b in spans:
                if abs(mid - a) < 1.5 or abs(mid - b) < 1.5:
                    boundary_flag[k] = True

    for s in segs:
        if s.words:
            for w in s.words:
                _assign(w.start, w.end, w.word, s.avg_logprob, s.no_speech_prob)
        else:
            _assign(s.start, s.end, s.text, s.avg_logprob, s.no_speech_prob)

    out: dict[str, tuple[str, float, float, bool]] = {}
    for k, dur, _a, _b in spans:
        raw_txt = "".join(words_by_key[k]).strip()
        txt = clean_clip_text(raw_txt)
        lp = sum(lps_by_key[k]) / len(lps_by_key[k]) if lps_by_key[k] else 0.0
        nsp = max(nsps_by_key[k]) if nsps_by_key[k] else 1.0
        fallback = (
            not txt
            or boundary_flag[k]
            or lp < -0.90
            or nsp > 0.50
            or (raw_txt[:1].islower() and dur > 0.4)
        )
        out[k] = (txt, lp, nsp, fallback)
    return out


def load_checkpoint(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        return {f"{r['bank']}:{r['id']}": r for r in csv.DictReader(f)}


def write_checkpoint(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TRANSCRIPT_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def merge_into_transcripts_csv(archive_name: str, char_rows: list[dict[str, str]]) -> None:
    if TRANSCRIPTS_CSV.is_file():
        with TRANSCRIPTS_CSV.open(newline="", encoding="utf-8") as f:
            existing = [r for r in csv.DictReader(f) if r["source_archive"] != archive_name]
    else:
        existing = []
    combined = existing + char_rows
    with TRANSCRIPTS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TRANSCRIPT_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(combined)
    print(f"wrote {len(combined)} rows -> {TRANSCRIPTS_CSV.relative_to(ROOT)} "
          f"({len(existing)} existing + {len(char_rows)} {archive_name})", flush=True)


def run_character(model, character: str, wav_dir: Path, checkpoint: Path, beam_size: int, limit: int) -> None:
    archive_name, _ = CHARACTER_ARCHIVES[character]
    prompt = PD2_PROMPT_TEMPLATE.format(character=character)
    extract_archive(character, wav_dir)
    inv_rows = load_character_inventory(character)
    if limit > 0:
        inv_rows = inv_rows[:limit]

    done = load_checkpoint(checkpoint)
    todo_inv = [r for r in inv_rows if f"{r['archive_folder']}:{r['id']}" not in done]
    print(f"[{character}] inventory: {len(inv_rows)} clips ({len(done)} cached, {len(todo_inv)} to transcribe)",
          flush=True)

    if todo_inv:
        loaded: list[dict] = []
        for r in todo_inv:
            wav_path = wav_dir / r["member_path"]
            if not wav_path.is_file():
                raise SystemExit(f"missing extracted WAV: {wav_path}")
            sr, ch, dur, audio16 = load_wav_16k(wav_path)
            loaded.append({
                "key": f"{r['archive_folder']}:{r['id']}",
                "inv": r,
                "sr": sr,
                "ch": ch,
                "dur": dur,
                "audio16": audio16,
            })

        standalone_items: list[dict] = []
        batches: list[list[dict]] = []
        cur: list[dict] = []
        cur_len = LEAD_S
        for item in loaded:
            if item["dur"] > STANDALONE_MAX_DUR_S:
                standalone_items.append(item)
                continue
            if cur and cur_len + item["dur"] + GAP_S > MAX_WINDOW_S:
                batches.append(cur)
                cur, cur_len = [], LEAD_S
            cur.append(item)
            cur_len += item["dur"] + GAP_S
        if cur:
            batches.append(cur)

        print(f"[{character}] plan: {len(batches)} packed windows + {len(standalone_items)} long standalone clips",
              flush=True)
        t_start = time.time()
        fallback_count = 0
        processed = 0

        def _make_row(item: dict, text: str, lp: float, nsp: float, mode: str) -> dict[str, str]:
            r = item["inv"]
            notes = [f"avg_logprob={lp:.2f}", f"no_speech={nsp:.2f}", mode]
            if item["dur"] < 0.6:
                notes.append("sub-second")
            if not text:
                notes.append("empty-or-nonverbal")
            return {
                "source_archive": archive_name,
                "bank": r["archive_folder"],
                "source_file": r["member_path"],
                "id": r["id"],
                "fmt": "pcm",
                "rate_hz": str(item["sr"]),
                "channels": str(item["ch"]),
                "duration_s": f"{item['dur']:.3f}",
                "engine": ENGINE_LABEL,
                "transcript": text,
                "note": "; ".join(notes),
            }

        for bi, batch in enumerate(batches, 1):
            res = transcribe_batch(model, batch, beam_size, prompt)
            for item in batch:
                txt, lp, nsp, need_fb = res[item["key"]]
                mode = "packed"
                if need_fb:
                    fallback_count += 1
                    txt, lp, nsp = transcribe_standalone(model, item["audio16"], beam_size, prompt)
                    mode = "standalone-verified"
                done[item["key"]] = _make_row(item, txt, lp, nsp, mode)
                processed += 1

            if bi % 5 == 0 or bi == len(batches):
                ordered = [done[f"{r['archive_folder']}:{r['id']}"]
                           for r in inv_rows if f"{r['archive_folder']}:{r['id']}" in done]
                write_checkpoint(checkpoint, ordered)
                elapsed = time.time() - t_start
                rate = processed / max(elapsed, 0.1)
                eta = (len(loaded) - processed) / max(rate, 1e-6)
                print(
                    f"[{character} {bi}/{len(batches)}] {processed}/{len(loaded)} clips "
                    f"(fallbacks={fallback_count}, {elapsed:.0f}s elapsed, ~{eta/60:.1f}m left)",
                    flush=True,
                )

        for item in standalone_items:
            txt, lp, nsp = transcribe_standalone(model, item["audio16"], beam_size, prompt)
            done[item["key"]] = _make_row(item, txt, lp, nsp, "standalone-long")
            processed += 1

        ordered = [done[f"{r['archive_folder']}:{r['id']}"]
                   for r in inv_rows if f"{r['archive_folder']}:{r['id']}" in done]
        write_checkpoint(checkpoint, ordered)
        print(f"[{character}] finished {processed} clips in {(time.time() - t_start)/60:.1f} min "
              f"(standalone fallbacks: {fallback_count})", flush=True)

    ordered = [done[f"{r['archive_folder']}:{r['id']}"] for r in inv_rows]
    if limit == 0:
        merge_into_transcripts_csv(archive_name, ordered)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--character", choices=sorted(CHARACTER_ARCHIVES), action="append",
                    help="repeatable (default: Rust)")
    ap.add_argument("--model-dir", type=Path, default=ROOT / "build" / "whisper-small-ct2")
    ap.add_argument("--wav-dir", type=Path, default=None,
                    help="optional override for a single character's extracted WAV dir")
    ap.add_argument("--checkpoint", type=Path, default=None,
                    help="optional override for a single character's checkpoint CSV")
    ap.add_argument("--beam-size", type=int, default=2)
    ap.add_argument("--cpu-threads", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="transcribe only N clips per character")
    args = ap.parse_args(argv)

    characters = args.character or ["Rust"]
    from faster_whisper import WhisperModel

    print(f"loading Whisper small from {args.model_dir} (int8, threads={args.cpu_threads})...", flush=True)
    model = WhisperModel(str(args.model_dir), device="cpu", compute_type="int8",
                         cpu_threads=args.cpu_threads)

    for ch in characters:
        wav_dir = args.wav_dir if (args.wav_dir and len(characters) == 1) else ROOT / "build" / f"{ch.lower()}_wavs"
        ckpt = args.checkpoint if (args.checkpoint and len(characters) == 1) else ROOT / "build" / f"{ch.lower()}_whisper_checkpoint.csv"
        run_character(model, ch, wav_dir, ckpt, args.beam_size, args.limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
