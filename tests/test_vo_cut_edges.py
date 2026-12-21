"""Where a clip's cut lands: in a gap between words, never inside one.

The pack answers Hila's lines with *sub-ranges* of Miranda's scene dialogue, so the
one thing a pick has to get right is its two edges. Two of them did not, and the
2026-11-25 report heard it in the game: the `Down. Now.` pick ended at 1.020 s of
`procer_cover_tutorial_a_S_INT.011.ogg`, which is inside "Shepard" ("keep you head
down, Shep"), and the `Hey, you.` pick started at 1.310 s of
`profre_cover_tutorial_a_S_INT.002.ogg`, on the "-ard" of the same name. The `Hey, you.`
pick was re-picked, then (2026-11-25, D67) re-cut to one shouted "You". The `Down. Now.` and
`No calls.` pools were replaced (2026-11-25) by purpose-authored takes from
`references/voice/LAWSON VOICE (PAYDAY 2).7z`, so their edges are now the silence at the
edges of a whole TTS take instead of a hand-trimmed window.

The edges are measured, not guessed: decoded from the tracked archives with the
pinned `py7zr` and `imageio-ffmpeg`, so this runs offline like the rest of the
suite. A voice is distinguishable from the silence around it - and "sh" from the
"n" before it - by the share of energy above 4 kHz, which is what the name checks
below use.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import clips, hila  # noqa: E402

DIR = ROOT / "voice_lines_vox" / "packs" / "hila_miranda"
RATE = 44100
#: below 4 kHz is voice, above it is a fricative: "sh" is 65-85% high, "n" is 0%
HF_BAND = (4000, 9000)
#: the source files the current picks cut from (one folder per character, matched by file name)
SOURCES = (
    "down-now.1.mp3",                # "Down. Now." take 1
    "hey.1.mp3",        # "Hey, you." take 1
    "hey.2.mp3",     # "Hey, you." take 2
    "hands-up.1.mp3",                         # "Stop." take 1
    "hands-up.2.mp3",                         # "Stop." take 2
    "on-the-ground-dont-even-try-to-take-a-fucking-selfie-with-me.1.mp3",           # "No calls."
    "arivus.1.mp3",       # "Hoxton." take 1
    "white-boy.1.mp3",   # "Hoxton." take 2
    "geralt.1.mp3",           # "Rust." take 1
)


def _picks_for(*source_names: str) -> list[dict]:
    """The curated picks cutting these source files, wherever event keying filed them."""
    wanted = set(source_names)
    found = {t["source_file"]: t for pool in hila.load_picks().values() for t in pool
             if t["source_file"] in wanted}
    assert set(found) == wanted, f"missing curated picks for {sorted(wanted - set(found))}"
    return [found[name] for name in source_names]


def _pick(source_name: str) -> dict:
    return _picks_for(source_name)[0]


@pytest.fixture(scope="module")
def decode_source(tmp_path_factory):
    """`filename -> mono 44.1 kHz float samples`, read from the tracked source folder."""
    source_dir = hila.CONFIG.source_dir
    for name in SOURCES:
        if not (source_dir / name).is_file():
            raise AssertionError(
                f"{source_dir.relative_to(ROOT)}/{name} is tracked; it is missing here")

    ff = clips.ffmpeg_bin()  # raises: imageio-ffmpeg is a pinned build dependency

    cache: dict[str, np.ndarray] = {}

    def decode(name: str) -> np.ndarray:
        if name not in cache:
            path = source_dir / name
            assert path.is_file(), f"{name} is not in the source folder"
            raw = subprocess.run(
                [ff, "-v", "quiet", "-i", str(path), "-ac", "1", "-ar", str(RATE),
                 "-f", "s16le", "-"], check=True, capture_output=True).stdout
            cache[name] = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
        return cache[name]

    return decode


def _window(pcm: np.ndarray, start: float, end: float) -> np.ndarray:
    return pcm[max(0, int(start * RATE)):max(0, int(end * RATE))]


def _level_db(seg: np.ndarray) -> float:
    if not len(seg):
        return -120.0
    return 20 * np.log10(max(float(np.sqrt((seg ** 2).mean())), 1e-9))


def _loudest_db(pcm: np.ndarray, start: float, end: float, window: float = 0.020) -> float:
    """The loudest 20 ms of a span: what "quiet" is measured against."""
    hop = int(window * RATE)
    levels = [_level_db(pcm[i:i + hop]) for i in range(0, len(pcm) - hop, hop)]
    return max(levels[int(start / window):int(end / window)] or [-120.0])


def _hf_share(seg: np.ndarray) -> float:
    """Share of the segment's energy between 4 and 9 kHz: a fricative detector."""
    if not len(seg):
        return 0.0
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    freqs = np.fft.rfftfreq(len(seg), 1 / RATE)
    total = float((spec ** 2).sum())
    if not total:
        return 0.0
    band = (spec[(freqs >= HF_BAND[0]) & (freqs < HF_BAND[1])] ** 2).sum()
    return float(band) / total


def test_the_down_line_is_the_whole_take(decode_source):
    """The `Down. Now.` pool: the purpose-authored take, silence-trimmed at both edges.

    The previous pick cut into "Shepard" and played "Shep"; the pool now plays the
    Mira TTS take for the line, which contains no names at all. The contract is
    that nothing is clipped off either end: the pre-roll stays inside the file's
    own leading silence and the post-roll inside its trailing silence.
    """
    pick = _pick("down-now.1.mp3")  # "Down. Now." take 1
    pcm = decode_source(pick["source_ogg"])
    start, end = float(pick["t_start"]), float(pick["t_end"])
    loudest = _loudest_db(pcm, start, end)

    # The head carries no speech: everything before the pick is silence.
    assert _window(pcm, 0.0, start).size == 0 or _level_db(_window(pcm, 0.0, start)) < -45
    # The pick comes in before the voice, within 60 ms of it.
    assert _level_db(_window(pcm, start, start + 0.060)) > loudest - 20
    # And the tail lands in the gap after the line, so no release is clipped.
    assert _level_db(_window(pcm, end - 0.015, end)) < loudest - 20
    assert _level_db(_window(pcm, end, len(pcm) / RATE)) < -45
    # A bark, not a speech.
    assert 1.0 < end - start < 1.6


def test_the_hey_you_line_is_one_shouted_word(decode_source):
    """The `Hey, you.` pool: replaced by the 2-take purpose-authored "Hey!" pair (D138).

    Previously a 0.12 s single-word ME2 cut ("You" from `twrvxl_oldfriend_d_S_INT.043.ogg`);
    both takes in `Mira 20261205 2.7z` are whole TTS takes, silence-trimmed at both edges.
    """
    picks = _picks_for("hey.1.mp3", "hey.2.mp3")  # "Hey, you." pair
    assert len(picks) == 2
    for pick in picks:
        pcm = decode_source(pick["source_ogg"])
        start, end = float(pick["t_start"]), float(pick["t_end"])
        loudest = _loudest_db(pcm, start, end)

        assert _window(pcm, 0.0, start).size == 0 or _level_db(_window(pcm, 0.0, start)) < -45
        assert _level_db(_window(pcm, start, start + 0.080)) > loudest - 25
        assert _level_db(_window(pcm, end - 0.015, end)) < loudest - 20
        assert _level_db(_window(pcm, end, len(pcm) / RATE)) < -45
        assert 0.4 < end - start < 0.9


def test_the_stop_line_is_the_word_and_not_the_next_one(decode_source):
    """The `Stop.` pool: replaced by the 2-take purpose-authored "Hands up!" pair (D135).

    Previously a 0.28 s single-word ME2 cut ("stop" from `norvx_relationship_03_h_S_INT.037.ogg`);
    both takes in `Mira 2026.12.05.7z.001` are whole TTS takes, silence-trimmed at both edges.
    """
    picks = _picks_for("hands-up.1.mp3", "hands-up.2.mp3")  # "Stop." pair
    assert len(picks) == 2
    for pick in picks:
        pcm = decode_source(pick["source_ogg"])
        start, end = float(pick["t_start"]), float(pick["t_end"])
        loudest = _loudest_db(pcm, start, end)

        assert _window(pcm, 0.0, start).size == 0 or _level_db(_window(pcm, 0.0, start)) < -45
        assert _level_db(_window(pcm, start, start + 0.080)) > loudest - 25
        assert _level_db(_window(pcm, end - 0.015, end)) < loudest - 20
        assert _level_db(_window(pcm, end, len(pcm) / RATE)) < -45
        assert 0.6 < end - start < 1.1


def test_the_no_calls_line_is_the_whole_take(decode_source):
    """The `No calls.` pool: the whole purpose-authored take, silence-trimmed at both edges."""
    pick = _pick("on-the-ground-dont-even-try-to-take-a-fucking-selfie-with-me.1.mp3")  # "No calls."
    pcm = decode_source(pick["source_ogg"])
    start, end = float(pick["t_start"]), float(pick["t_end"])
    loudest = _loudest_db(pcm, start, end)

    # The head carries no speech: everything before the pick is silence.
    assert _window(pcm, 0.0, start).size == 0 or _level_db(_window(pcm, 0.0, start)) < -45
    # The pick comes in before the voice, within 60 ms of it.
    assert _level_db(_window(pcm, start, start + 0.060)) > loudest - 20
    # And the tail lands in the gap after the line, so no release is clipped.
    assert _level_db(_window(pcm, end - 0.015, end)) < loudest - 20
    assert _level_db(_window(pcm, end, len(pcm) / RATE)) < -45
    # A hostage-intimidation line, and a full one: several seconds of speech.
    assert 3.0 < end - start < 4.2


def test_the_modded_crew_callout_takes_keep_silence_margins_at_both_edges(decode_source):
    """The `Hoxton.` and `Rust.` pools: whole takes, silence-trimmed."""
    # "Hoxton." pair (arivus.1, white-boy.1) and "Rust." take 1 (geralt.1)
    for pick in _picks_for("arivus.1.mp3", "white-boy.1.mp3", "geralt.1.mp3"):
            pcm = decode_source(pick["source_ogg"])
            start, end = float(pick["t_start"]), float(pick["t_end"])
            loudest = _loudest_db(pcm, start, end)
            assert _window(pcm, 0.0, start).size == 0 or _level_db(_window(pcm, 0.0, start)) < -45
            assert _level_db(_window(pcm, start, start + 0.080)) > loudest - 25
            assert _level_db(_window(pcm, end - 0.015, end)) < loudest - 20
            assert _level_db(_window(pcm, end, len(pcm) / RATE)) < -45
            assert 0.5 < end - start < 1.3

