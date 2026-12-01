"""`tools/whisper_check_takes.py` — the comparison logic, offline (no model, no audio).

The tool's verdicts are only as good as the token comparison under them, and that comparison is
pure text, so every label it can print is pinned here on the wording that actually occurs in the
Miranda table: the TTS take that says something else entirely, the cut that carries a neighbour's
word, the cut that lost one, the spelling variant of the same sounds, silence.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import whisper_check_takes as check  # noqa: E402


@pytest.mark.parametrize(("expected", "heard", "verdict"), [
    ("Cuffs. Now.", "Cuffs. Now!", "MATCH"),
    ("On your knees.", "On your knees!", "MATCH"),
    ("I'm out", "I'm out.", "MATCH"),                      # punctuation and case are not words
    ("Damn it.", "Dammit", "CLOSE_DIFFERENT_WORDING"),     # same sounds, one spelling
    ("Something is wrong.", "Something's wrong.", "CLOSE_DIFFERENT_WORDING"),
    ("We can cut through", "we can cut through the", "CLIP_EXTRA_WORDS"),   # the splice keeps "the"
    ("Shield.", "It's a shield!", "CLIP_EXTRA_WORDS"),
    ("Hey, you.", "You!", "CLIP_MISSING_WORDS"),           # no "hey" anywhere in the source
    ("Hey, you.", "You don't.", "MISMATCH"),               # "don't" is not "hey": neither contains the other
    ("I have you.", "Get up and walk it off, you cry baby!", "MISMATCH"),   # the TTS take's real wording
    ("Careful.", "Look out.", "MISMATCH"),
    ("Wait.", "", "NO_SPEECH"),
])
def test_similarity_labels(expected, heard, verdict):
    sim, label = check.similarity(expected, heard)
    assert label == verdict
    assert 0.0 <= sim <= 1.0
    assert (sim == 1.0) == (verdict == "MATCH")


def test_tokens_drop_case_punctuation_and_apostrophes_only():
    assert check.tokens("Don't smile, Shepard.") == ["dont", "smile", "shepard"]
    assert check.tokens("“I’m out!”") == ["im", "out"]
    assert check.tokens("Tear gas.") == check.tokens("tear gas")
    assert check.tokens("") == []


def test_windows_follow_the_builder_splits_first():
    """`splits` wins over t_start/t_end, as in `build_hila_stream_mod.cut_clip`."""
    row = {"t_start": "0.000", "t_end": "0.000", "splits": "0.000-0.520|0.800-1.150"}
    assert check.windows(row) == [(0.0, 0.52), (0.8, 1.15)]
    row = {"t_start": "2.240", "t_end": "2.660", "splits": ""}
    assert check.windows(row) == [(2.24, 2.66)]
    assert check.parse_splits("") == []


def test_cut_concatenates_the_windows_in_playback_order():
    rate = check.RATE
    full = np.arange(rate, dtype=np.float32)  # one second, sample index as value
    out = check.cut(full, [(0.0, 0.1), (0.5, 0.6)])
    assert out.shape == (int(0.2 * rate),)
    assert out[0] == 0 and out[int(0.1 * rate)] == int(0.5 * rate)  # the second window follows the first


def test_words_in_windows_take_the_midpoint_and_flag_straddlers():
    words = [
        {"w": "You", "s": 0.00, "e": 0.40},
        {"w": "don't", "s": 0.40, "e": 0.62},
        {"w": "know", "s": 0.62, "e": 1.00},
    ]
    inside, flags = check.words_in_windows(words, [(0.0, 0.30)])
    assert [w["w"] for w in inside] == ["You"] and flags == []
    # ends 130 ms into "know": past the tolerance, so the cut is called out as mid-word
    inside, flags = check.words_in_windows(words, [(0.0, 0.75)])
    assert [w["w"] for w in inside] == ["You", "don't"]
    assert flags == ["cut ends inside 'know' (0.62-1.00) at 0.75"]
    # starts 250 ms into "You"
    inside, flags = check.words_in_windows(words, [(0.25, 1.10)])
    assert [w["w"] for w in inside] == ["don't", "know"]
    assert flags == ["cut starts inside 'You' (0.00-0.40) at 0.25"]
    # a splice: a word counts once, by its midpoint, so the dropped middle word is not in either
    inside, flags = check.words_in_windows(words, [(0.0, 0.30), (0.60, 1.10)])
    assert [w["w"] for w in inside] == ["You", "know"] and flags == []


def _assert_tone_survives(out: np.ndarray):
    assert out.dtype == np.float32
    assert abs(len(out) - check.RATE) <= 2
    peak = int(np.argmax(np.abs(np.fft.rfft(out))))
    assert abs(peak - 440) <= 1


def test_resample_keeps_a_tone_and_its_length():
    """44.1 kHz -> 16 kHz by either path (polyphase FIR when scipy is installed, else the FFT
    fallback) moves no frequency and lands on one second of audio."""
    rate = 44100
    t = np.arange(rate) / rate
    tone = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    _assert_tone_survives(check._resample_fft(tone, rate))
    _assert_tone_survives(check.resample(tone, rate))
    assert check.resample(tone, check.RATE) is not tone and check.resample(tone, check.RATE).dtype == np.float32


def test_stream_decoder_reads_the_pack_codec(monkeypatch):
    """`decode_stream` is `wwise_ima.decode_file` plus mono fold-down and resample."""
    blob = bytearray(64 + 36 * 10)
    blob[0:4], blob[8:12] = b"RIFF", b"WAVE"

    class Fake:
        SAMPLE_RATE = 44100

        @staticmethod
        def decode_file(b):
            assert bytes(b) == bytes(blob)
            return 44100, np.full((4410, 1), 16384, np.int16)  # 0.1 s of DC at half scale

    monkeypatch.setattr(check, "wwise_ima", Fake)
    out = check.decode_stream(bytes(blob))
    assert out.dtype == np.float32 and abs(len(out) - 1600) <= 2
    assert np.allclose(out[10:-10], 0.5, atol=0.02)
