#!/usr/bin/env python3
"""Transcribe and inventory every MP3 in the active Geralt-over-Rust v2 archive.

    .venv/bin/python tools/transcribe_geralt_v2.py --model-dir build/whisper-small-ct2

The ZIP's names are legacy CP866, its recordings are Russian, and the v1 archive is
intentionally not consulted. The output replaces only the v2 archive's rows in
``voice_lines_vox/shared/transcripts.csv``; every other archive's transcript rows are
preserved. A source-CSV cache can be supplied to import an already-run local Whisper
audit without repeating inference:

    .venv/bin/python tools/transcribe_geralt_v2.py \
        --asr-cache build/geralt_v2_source_asr.csv

This is source-level inventory, not a human listening report. The active BeardLib subset
is listed in ``packs/rust_geralt/takes.csv``; custom timestamped and numeric mission-bank
recordings remain catalogued here, but are not routed through event redirects.
"""
from __future__ import annotations

import argparse
import csv
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "references/voice/Geralt-Over-Rust VO v2.zip"
TAKES = ROOT / "voice_lines_vox/packs/rust_geralt/takes.csv"
TRANSCRIPTS = ROOT / "voice_lines_vox/shared/transcripts.csv"
ASR_CACHE = ROOT / "build/geralt_v2_source_asr.csv"
ENGINE = "faster-whisper small (ct2 int8, ru)"
TRANSCRIPT_FIELDS = [
    "source_archive", "bank", "source_file", "id", "fmt", "rate_hz", "channels",
    "duration_s", "engine", "transcript", "note",
]
CACHE_FIELDS = [
    "source_file", "size_bytes", "duration_s", "silence_start_s", "silence_end_s",
    "transcript", "avg_logprob", "no_speech_prob", "segments", "label",
]
INITIAL_PROMPT = (
    "Геральт, PAYDAY 2, Клокер, Бульдозер, Тейзер, щитовик, снайпер, медик, "
    "камера, охранник, заложник, дрель, ключ-карта, копы."
)


def _cache_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != CACHE_FIELDS:
            raise SystemExit(f"{path}: expected the Geralt v2 ASR cache columns")
        rows = list(reader)
    names = [r["source_file"] for r in rows]
    if len(names) != len(set(names)):
        raise SystemExit(f"{path}: duplicate source_file rows")
    return rows


def _transcribe(archive: Path, model_dir: Path, cache_path: Path, beam_size: int) -> list[dict[str, str]]:
    try:
        import imageio_ffmpeg
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SystemExit(f"missing local ASR dependency: {exc}; install the VO environment first") from exc

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8")
    rows: list[dict[str, str]] = []
    with zipfile.ZipFile(archive, "r", metadata_encoding="cp866") as zf:
        members = [i for i in zf.infolist() if i.filename.lower().endswith(".mp3")]
        for index, info in enumerate(members, 1):
            data = zf.read(info.filename)
            probe = subprocess.run(
                [ffmpeg, "-hide_banner", "-i", "pipe:0", "-f", "null", "-"],
                input=data, capture_output=True, check=False,
            )
            metadata = probe.stderr.decode("utf-8", "replace")
            stream = re.search(
                r"Stream #0:\d+: Audio:[^\n]*?,\s*(\d+) Hz,\s*(mono|stereo|\d+ channels)",
                metadata,
            )
            if not stream:
                raise SystemExit(f"cannot read MP3 stream metadata: {info.filename}")
            source_rate = int(stream.group(1))
            source_channels = 1 if stream.group(2) == "mono" else 2 if stream.group(2) == "stereo" else int(stream.group(2).split()[0])
            if (source_rate, source_channels) != (44100, 1):
                raise SystemExit(
                    f"unexpected source format for {info.filename}: {source_rate} Hz, {source_channels} channels"
                )

            decoded = subprocess.run(
                [ffmpeg, "-v", "error", "-threads", "1", "-i", "pipe:0", "-ac", "1",
                 "-ar", "16000", "-f", "f32le", "pipe:1"],
                input=data, capture_output=True, check=True,
            ).stdout
            audio = np.frombuffer(decoded, dtype="<f4").copy()
            duration = len(audio) / 16000.0
            segments, _meta = model.transcribe(
                audio, language="ru", beam_size=beam_size,
                condition_on_previous_text=False, initial_prompt=INITIAL_PROMPT,
                vad_filter=False,
            )
            segments = list(segments)
            transcript = " ".join(s.text.strip() for s in segments if s.text.strip())
            avg_logprob = sum(s.avg_logprob for s in segments) / len(segments) if segments else 0.0
            no_speech = max(s.no_speech_prob for s in segments) if segments else 1.0

            silence = subprocess.run(
                [ffmpeg, "-hide_banner", "-i", "pipe:0", "-af",
                 "silencedetect=noise=-45dB:d=0.04", "-f", "null", "-"],
                input=data, capture_output=True, check=False,
            ).stderr.decode("utf-8", "replace")
            starts = [float(x) for x in re.findall(r"silence_start: ([0-9.]+)", silence)]
            ends = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", silence)]
            speech_start = ends[0] if starts and starts[0] <= 0.005 and ends else 0.0
            speech_end = duration
            if starts and ends and len(starts) == len(ends) and ends[-1] >= duration - 0.01:
                if starts[-1] > speech_start:
                    speech_end = starts[-1]
            elif len(starts) > len(ends) and starts[-1] > speech_start:
                speech_end = starts[-1]

            rows.append({
                "source_file": info.filename,
                "size_bytes": str(info.file_size),
                "duration_s": f"{duration:.3f}",
                "silence_start_s": f"{speech_start:.3f}",
                "silence_end_s": f"{speech_end:.3f}",
                "transcript": transcript,
                "avg_logprob": f"{avg_logprob:.3f}",
                "no_speech_prob": f"{no_speech:.3f}",
                "segments": str(len(segments)),
                "label": info.filename,
                "_rate_hz": str(source_rate),
                "_channels": str(source_channels),
            })
            if index % 10 == 0 or index == len(members):
                print(f"[{index}/{len(members)}] {info.filename} -> {transcript[:90]}", flush=True)

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with cache_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CACHE_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: row[k] for k in CACHE_FIELDS} for row in rows)
    return rows


def _write_inventory(rows: list[dict[str, str]], archive: Path, takes_path: Path,
                     transcripts_path: Path) -> None:
    try:
        with zipfile.ZipFile(archive, "r", metadata_encoding="cp866") as zf:
            infos = {i.filename: i for i in zf.infolist() if i.filename.lower().endswith(".mp3")}
    except (OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"cannot read source archive {archive}: {exc}") from exc
    if not infos:
        raise SystemExit(f"no MP3 members in {archive}")
    if {r["source_file"] for r in rows} != set(infos):
        raise SystemExit("ASR cache/source mismatch: it must contain every v2 MP3 exactly once")

    with takes_path.open(newline="", encoding="utf-8") as f:
        active = list(csv.DictReader(f))
    active_by_source = {r["source_file"]: r for r in active}
    archive_name = archive.name
    inventory_rows = []
    for row in rows:
        source_file = row["source_file"]
        active_take = active_by_source.get(source_file)
        if active_take:
            route = (f"active in Geralt_VO_over_Rust: {active_take['slot']} take "
                     f"{active_take['take_index']}; routed on rb16")
        elif re.search(r"mission\.(?:murkies|oneoff_)", source_file, re.IGNORECASE):
            route = "numeric mission-bank candidate; intentionally not routed by this event-keyed pack"
        else:
            route = ("retained v2 source recording; no verified Rust event-code mapping in this pack; "
                     "not routed by BeardLib redirects")
        note = (
            f"avg_logprob={row['avg_logprob']}; no_speech={row['no_speech_prob']}; "
            f"source-level Whisper draft (ru), not ear-verified; {route}"
        )
        inventory_rows.append({
            "source_archive": archive_name,
            "bank": "geralt",
            "source_file": source_file,
            "id": "",
            "fmt": "mp3",
            "rate_hz": row.get("_rate_hz", "44100"),
            "channels": row.get("_channels", "1"),
            "duration_s": row["duration_s"],
            "engine": ENGINE,
            "transcript": row["transcript"],
            "note": note,
        })
    if any(not r["transcript"].strip() for r in inventory_rows):
        empty = [r["source_file"] for r in inventory_rows if not r["transcript"].strip()]
        raise SystemExit(f"Whisper produced empty transcripts: {empty}")

    old_rows = []
    if transcripts_path.exists():
        with transcripts_path.open(newline="", encoding="utf-8") as f:
            old_rows = [r for r in csv.DictReader(f) if r["source_archive"] != archive_name]
    combined = old_rows + inventory_rows
    transcripts_path.parent.mkdir(parents=True, exist_ok=True)
    with transcripts_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TRANSCRIPT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(combined)
    print(f"wrote {transcripts_path} ({len(inventory_rows)} v2 source transcripts; "
          f"{len(active_by_source)} routed into the BeardLib pack)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--takes", type=Path, default=TAKES)
    parser.add_argument("--transcripts", type=Path, default=TRANSCRIPTS)
    parser.add_argument("--model-dir", type=Path, default=None,
                        help="local Whisper small CTranslate2 int8 model; required unless --asr-cache is used")
    parser.add_argument("--asr-cache", type=Path, default=None,
                        help="reuse an existing source-level ASR CSV (same columns as build/geralt_v2_source_asr.csv)")
    parser.add_argument("--cache-out", type=Path, default=ASR_CACHE,
                        help=f"where to save the source-level ASR cache (default: {ASR_CACHE.relative_to(ROOT)})")
    parser.add_argument("--beam-size", type=int, default=5)
    args = parser.parse_args(argv)
    if not args.archive.is_file():
        raise SystemExit(f"missing source archive: {args.archive}")
    if args.asr_cache:
        rows = _cache_rows(args.asr_cache)
        # Cache imports retain their measured dimensions where present; production caches
        # from this tool save them as 44100 Hz mono alongside the raw fields.
        for row in rows:
            row["_rate_hz"] = row.get("rate_hz", "44100")
            row["_channels"] = row.get("channels", "1")
    else:
        if not args.model_dir or not args.model_dir.is_dir():
            parser.error("--model-dir is required and must exist unless --asr-cache is used")
        rows = _transcribe(args.archive, args.model_dir, args.cache_out, args.beam_size)
    _write_inventory(rows, args.archive, args.takes, args.transcripts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
