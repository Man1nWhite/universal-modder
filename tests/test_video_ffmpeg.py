"""Real ffmpeg regression tests for binary stdout/stderr and bounded probes.

imageio-ffmpeg ships the same binary the pack toolchain pins, so these run
without a system ffmpeg/ffprobe. A non-UTF-8 filename reproduces the old text
pipe crash on Linux; raw gray frames and float PCM reproduce it without one.
"""
from __future__ import annotations

import math
import os
import shutil
import subprocess

import pytest

from um import video

imageio_ffmpeg = pytest.importorskip("imageio_ffmpeg")
REAL_RUN = subprocess.run


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    root = tmp_path_factory.mktemp("video-binary")
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    clip, audio = root / "clip.mp4", root / "audio.wav"
    REAL_RUN([exe, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=10:duration=1",
              "-pix_fmt", "yuv420p", str(clip)], check=True, capture_output=True, timeout=30)
    REAL_RUN([exe, "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
              str(audio)], check=True, capture_output=True, timeout=30)
    if os.name != "posix":
        pytest.skip("non-UTF-8 filename reproducer is POSIX-specific")
    weird_clip = root / os.fsdecode(b"\xff-clip.mp4")
    weird_audio = root / os.fsdecode(b"\xff-audio.wav")
    shutil.copyfile(clip, weird_clip)
    shutil.copyfile(audio, weird_audio)
    return dict(exe=exe, clip=clip, audio=audio, weird_clip=weird_clip, weird_audio=weird_audio, root=root)


@pytest.fixture
def binary_ffmpeg(monkeypatch, media):
    def run(cmd, *args, **kwargs):
        assert not kwargs.get("text"), "raw ffmpeg pipes must not be decoded as text"
        assert "encoding" not in kwargs and "errors" not in kwargs
        if cmd and cmd[0] in ("ffmpeg", "ffprobe"):
            cmd = [media["exe"], *cmd[1:]]
        return REAL_RUN(cmd, *args, **kwargs)

    monkeypatch.setattr(video.subprocess, "run", run)
    monkeypatch.setattr(video.shutil, "which", lambda name: None)  # exercise the ffmpeg banner fallback
    return media


def test_probe_reads_a_non_utf8_filename_from_binary_stderr(binary_ffmpeg):
    info = video.probe(binary_ffmpeg["weird_clip"])
    assert info["duration"] == pytest.approx(1.0, abs=0.05)
    assert (info["width"], info["height"]) == (160, 90)


def test_ff_keeps_stdout_and_stderr_as_bytes(binary_ffmpeg, tmp_path):
    out = tmp_path / "copy.mp4"
    result = video.ff("-i", binary_ffmpeg["weird_clip"], "-c", "copy", out)
    assert isinstance(result.stdout, bytes) and isinstance(result.stderr, bytes)
    assert out.is_file()


def test_first_frame_consumes_raw_gray_bytes(binary_ffmpeg):
    timestamp = video.first_frame(binary_ffmpeg["weird_clip"], limit=1)
    assert isinstance(timestamp, float) and 0 <= timestamp <= 1


def test_beats_consumes_raw_float_pcm_bytes(binary_ffmpeg):
    beat = video.beats(binary_ffmpeg["weird_audio"])
    assert math.isfinite(beat["bpm"]) and 70 <= beat["bpm"] <= 180
    assert math.isfinite(beat["first_beat"]) and beat["duration"] == pytest.approx(1.0, abs=0.05)


def test_invalid_media_is_an_error_not_a_zero_duration_probe(binary_ffmpeg, tmp_path, capsys):
    bad = tmp_path / "not-video.mp4"
    bad.write_bytes(b"this is not a video")
    with pytest.raises(SystemExit):
        video.probe(bad)
    assert "cannot read" in capsys.readouterr().err
