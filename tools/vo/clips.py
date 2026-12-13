"""Cutting and level-matching: source archives in, normalized clips out, no packaging.

Both pack routes cut sub-ranges out of reference audio and peak-match them before
encoding; the routes only differ in what they encode to (Wwise IMA ADPCM `.stream`
files vs Ogg Vorbis BeardLib takes) and in the peak they match to. Everything here
is backend-neutral: ffmpeg/archive plumbing plus the two cut chains with their
targets as parameters (each backend's defaults reproduce its historical bytes).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


def ffmpeg_bin() -> str:
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe:
            return str(exe)
    except Exception as exc:
        raise SystemExit(f"ffmpeg is missing (pip install imageio-ffmpeg): {exc}") from exc
    raise SystemExit("ffmpeg is missing (pip install imageio-ffmpeg)")


def import_py7zr():
    """py7zr, with the one-line fix in the message if it is missing."""
    try:
        import py7zr
    except ImportError:
        sys.stderr.write("need py7zr: python3 -m venv .venv && .venv/bin/pip install py7zr\n")
        raise
    return py7zr


def list_7z_members(archive: Path, suffix: str) -> list[tuple[int, str, str]]:
    """(size, basename, member) for one suffix, sorted — the archive's clip sources."""
    import py7zr
    with py7zr.SevenZipFile(archive) as z:
        out = [(info.uncompressed, info.filename.split("/")[-1], info.filename)
               for info in z.list() if info.filename.lower().endswith(suffix)]
    out.sort()
    return out


def extract_selected(paths: set[str], dest: Path, archives: list[Path]) -> dict[str, Path]:
    """Unpack the sources this build touches; returns archive member -> extracted file."""
    py7zr = import_py7zr()
    dest.mkdir(parents=True, exist_ok=True)
    out = {}
    for archive in archives:
        if not archive.is_file():
            continue
        with py7zr.SevenZipFile(archive) as z:
            targets = [p for p in z.getnames() if p in paths]
            if targets:
                z.extract(targets=targets, path=dest)
            out.update({p: dest / p for p in targets})
    return out


def cut_ogg(src: Path, start: float, end: float, dest: Path, ff: str):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dur = max(0.10, end - start)
    subprocess.run(
        [ff, "-y", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
         "-fflags", "+bitexact", "-c:a", "libvorbis", "-q:a", "5", str(dest)],
        check=True, capture_output=True,
    )


def cut_ogg_ranges(src: Path, ranges: list[tuple[float, float]], dest: Path, ff: str):
    """Concatenate several sub-ranges of one ogg (used to drop a single word)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    parts, labels = [], []
    for i, (a, b) in enumerate(ranges):
        parts.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=N/SR/TB[p{i}]")
        labels.append(f"[p{i}]")
    graph = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(ranges)}:v=0:a=1[out]"
    subprocess.run(
        [ff, "-y", "-i", str(src), "-filter_complex", graph, "-map", "[out]",
         "-fflags", "+bitexact", "-c:a", "libvorbis", "-q:a", "5", str(dest)],
        check=True, capture_output=True,
    )


def peak_db(path: Path, ff: str) -> float | None:
    out = subprocess.run(
        [ff, "-hide_banner", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    m = re.search(r"max_volume: ([\-\d.]+) dB", out)
    return float(m.group(1)) if m else None


def match_level(path: Path, ff: str, *, target_dbfs: float = -1.5, min_gain_db: float = -9.0,
                max_gain_db: float = 12.0, threshold_db: float = 0.5) -> float:
    """Bark-to-bark level match: bring the clip's peak to the target (bounded)."""
    peak = peak_db(path, ff)
    if peak is None:
        return 0.0
    gain = max(min_gain_db, min(max_gain_db, target_dbfs - peak))
    if abs(gain) < threshold_db:
        return 0.0
    tmp = path.with_suffix(".norm.ogg")
    subprocess.run(
        [ff, "-y", "-i", str(path), "-af", f"volume={gain:.2f}dB",
         "-fflags", "+bitexact", "-c:a", "libvorbis", "-q:a", "5", str(tmp)],
        check=True, capture_output=True,
    )
    tmp.replace(path)
    return gain


def trim_normalize_pcm(src: Path, start_s: float, end_s: float, ff: str, *,
                       rate: int = 44100, target_dbfs: float = -1.0,
                       min_gain_db: float = -9.0, max_gain_db: float = 12.0,
                       threshold_db: float = 0.2, fade_s: float = 0.005,
                       afilter: str = "") -> tuple[bytes, float, float]:
    """Decode `[start_s, end_s]` to mono int16 PCM, level-matched, edges faded.

    `afilter` is an optional ffmpeg audio filter applied during decode (e.g.
    a compressor) before peak normalization.
    """
    import math

    import numpy as np

    dur_s = max(0.10, end_s - start_s)
    cmd = [ff, "-v", "error", "-threads", "1", "-ss", f"{start_s:.3f}", "-t", f"{dur_s:.3f}",
           "-i", str(src), "-vn"]
    if afilter:
        cmd += ["-af", afilter]
    cmd += ["-ac", "1", "-ar", str(rate), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float64)
    if samples.size == 0:
        raise ValueError(f"decoded 0 samples from {src.name} ({start_s}..{end_s})")

    peak_abs = float(np.max(np.abs(samples))) / 32768.0
    peak_db = 20.0 * math.log10(max(peak_abs, 1e-7))
    gain_db = max(min_gain_db, min(max_gain_db, target_dbfs - peak_db))
    if abs(gain_db) >= threshold_db:
        samples = samples * (10.0 ** (gain_db / 20.0))
    else:
        gain_db = 0.0

    fade_len = min(int(rate * fade_s), samples.size // 4)
    if fade_len > 1:
        ramp = np.linspace(0.0, 1.0, fade_len, dtype=np.float64)
        samples[:fade_len] *= ramp
        samples[-fade_len:] *= ramp[::-1]

    pcm_i16 = np.clip(np.rint(samples), -32768, 32767).astype("<i2")
    actual_dur = float(pcm_i16.size) / float(rate)
    return pcm_i16.tobytes(), actual_dur, gain_db


def encode_vorbis_deterministic(pcm_bytes: bytes, dest_ogg: Path, ff: str, *, rate: int = 44100) -> bytes:
    """Encode mono int16 PCM to deterministic Ogg Vorbis (`libvorbis -q:a 5`)."""
    subprocess.run(
        [ff, "-y", "-v", "error", "-threads", "1", "-f", "s16le", "-ar", str(rate),
         "-ac", "1", "-i", "pipe:0", "-map_metadata", "-1", "-fflags", "+bitexact",
         "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "5", str(dest_ogg)],
        input=pcm_bytes, check=True, capture_output=True,
    )
    return dest_ogg.read_bytes()


def pcm_mono(path: Path, ff: str, *, rate: int):
    import numpy as np
    raw = subprocess.run(
        [ff, "-v", "quiet", "-i", str(path), "-f", "s16le", "-ac", "1",
         "-ar", str(rate), "pipe:1"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.int16)


def available_by_name(source_dir: Path) -> dict[str, Path]:
    """Already-extracted files under `source_dir`, keyed by basename.

    Sorted, so two files sharing a basename in different subdirectories resolve to
    the same one on every machine: `rglob` walks in filesystem order, and the last
    entry wins in the mapping, so an unsorted walk could pick a different clip on
    two checkouts of the same tree.
    """
    return {p.name: p for p in sorted(source_dir.rglob("*")) if p.is_file()}
