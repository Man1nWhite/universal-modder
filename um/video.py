"""Showcase videos: pick moments, cut, title, transition, score, export. ffmpeg + Pillow only.

    um video probe clip.mp4                              # duration, size, fps, audio
    um video contact clip.mp4 sheet.png --every 2        # timestamped grid of frames: look, then choose in/out points
    um video first-frame take.mkv                        # first real gameplay frame (skips dark/flat loading screens)
    um video beats music.mp3                             # tempo + first beat, to cut on the beat
    um video mux take.mkv take.mkv.audio.raw take.mkv.json out.mp4   # recorder output -> mp4 (see `um win record`)
    um video compile edl.json out.mp4 [--preview]        # the edit, described as JSON (below)

EDL (edit decision list) - every key but "segments" is optional:
  {"size": [1920, 1080], "fps": 30, "bpm": 128,
   "theme": {"accent": "#B6FF3B", "text": "#FFFFFF", "chip": "#0A0D12E0"},   # + "title_font"/"body_font"/"mono_font": .ttf paths
   "transition": {"type": "fade", "duration": 0.3},        # any ffmpeg xfade type, or "cut"
   "clip_volume": 0.6, "music": {"path": "track.mp3", "volume": 0.8, "start": 0, "fade_in": 0.2},
   "watermark": {"path": "logo.png", "height": 54, "corner": "br", "opacity": 0.9},
   "counter": false, "fade_out": 0.8, "beat_lock": true, "normalize_audio": true,
   "sfx": [{"path": "whoosh.mp3", "at": 12.5, "volume": 0.8}],
   "segments": [
     {"card": {"title": "Every game is moddable now.", "sub": "", "bg": "#05070A", "logo": "logo.png"}, "dur": 2.2},
     {"clip": "a.mp4", "in": 12.0, "dur": 4.0, "title": "Minecraft inside Elden Ring", "credit": "@TobynJacobs",
      "fill": "blur", "volume": 0.6, "speed": 1.0, "zoom": 1.0, "crop": [0, 0, 1920, 1080], "transition": {"type": "pixelize"}},
     {"clip": "b.mp4", "in": 0, "beats": 8, "hook": "Point Claude at any game."}]}
  "dur" is seconds, or give "beats" with a top-level "bpm" (+ "beat_lock" so cuts land on the grid despite transitions).
  "fill": blur | crop | pad for clips that aren't 16:9. "watermark": false on a segment hides the logo there.
  Titles are one line, bottom-left, sliding in after the transition; "credit" sits on the same line.
  Space Grotesk has Latin glyphs only: for Cyrillic, Greek or CJK titles set the theme's *_font to a font that has them.

Style that works on X: open on the strongest moment (<= 2-3 s before real gameplay), one-line titles,
3-5 s per clip, credit every creator whose footage you use, end on the name/URL, fade out.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from um.common import die, need

FONTS = Path(__file__).parent / "fonts"
TITLE_FONT = FONTS / "SpaceGrotesk-Bold.ttf"
BODY_FONT = FONTS / "SpaceGrotesk-Medium.ttf"
MONO_FONT = FONTS / "JetBrainsMono-Bold.ttf"
FONT_OVERRIDES: dict[Path, str] = {}   # set per EDL from the theme's title_font / body_font / mono_font


def _number(value, label: str, *, positive=False, nonnegative=False) -> float:
    """A finite EDL/CLI number; reject the values that make loops or filters nonsense."""
    try:
        if isinstance(value, bool):
            raise ValueError
        n = float(value)
    except (TypeError, ValueError):
        die(f"{label} must be a number, got {value!r}")
    if not math.isfinite(n):
        die(f"{label} must be finite, got {value!r}")
    if positive and n <= 0:
        die(f"{label} must be greater than zero, got {value!r}")
    if nonnegative and n < 0:
        die(f"{label} must not be negative, got {value!r}")
    return n


def _stderr(data: bytes | str | None) -> str:
    if isinstance(data, bytes):
        return data.decode("utf-8", "replace")
    return data or ""


def ff(*args, quiet=True, timeout=3600):
    timeout = _number(timeout, "ffmpeg timeout", positive=True)
    cmd = ["ffmpeg", "-hide_banner", "-y"] + (["-loglevel", "error"] if quiet else []) + [str(a) for a in args]
    try:
        # Raw frames/PCM and ffmpeg's diagnostics are bytes. Decoding stderr as
        # UTF-8 used to crash on an arbitrary frame or a non-UTF-8 filename.
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        die(f"ffmpeg did not finish within {timeout:.0f}s; the command line was:\n" + " ".join(cmd)[:3000])
    if r.returncode:
        die("ffmpeg failed:\n" + " ".join(cmd)[:3000] + "\n" + _stderr(r.stderr)[-3000:])
    return r


def _probe_ffmpeg(path) -> dict:
    """ffprobe-less fallback: parse `ffmpeg -i` banner."""
    try:
        err = _stderr(subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path)],
                                     capture_output=True, timeout=120).stderr)
    except subprocess.TimeoutExpired:
        die(f"ffmpeg -i {path} timed out after 120s")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    v = re.search(r"Stream #\S+.*Video: .*?(\d{2,5})x(\d{2,5})", err)
    if not m and not v:
        detail = err.strip().splitlines()
        die(f"cannot read {path}: {detail[-1] if detail else 'no duration or video stream'}")
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    fps = re.search(r"([\d.]+) fps", err)
    a = re.search(r"Stream #\S+.*Audio: .*?(\d+) Hz", err)
    return dict(path=str(path), duration=dur, width=int(v.group(1)) if v else None, height=int(v.group(2)) if v else None,
                fps=float(fps.group(1)) if fps else None, audio=bool(a), audio_rate=int(a.group(1)) if a else None)


def probe(path) -> dict:
    if not shutil.which("ffprobe"):
        return _probe_ffmpeg(path)
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
                           capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        die(f"ffprobe {path} timed out after 120s")
    if r.returncode:
        die(f"ffprobe {path}: {_stderr(r.stderr).strip()}")
    try:
        d = json.loads(r.stdout)
        v: dict = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
        a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
        duration = float(d["format"].get("duration") or v.get("duration") or 0)
        num, den = (v.get("avg_frame_rate") or "0/1").split("/")
        fps = round(float(num) / float(den), 3) if float(den) else None
        rate = int(a["sample_rate"]) if a else None
    except (KeyError, TypeError, ValueError) as e:
        die(f"ffprobe {path}: malformed probe result: {e}")
    return dict(path=str(path), duration=duration, width=v.get("width"), height=v.get("height"),
                fps=fps, audio=bool(a), audio_rate=rate)


# --------------------------------------------------------------------------- look at footage


def contact(path, out, every=2.0, cols=6, width=320, start=0.0, end=None):
    """A grid of frames with timestamps, so an agent (or you) can choose in/out points by looking."""
    Image = need("PIL", "pillow") and __import__("PIL.Image", fromlist=["Image"])
    from PIL import ImageDraw, ImageFont
    every = _number(every, "contact --every", positive=True)
    if isinstance(cols, bool) or not isinstance(cols, int) or cols <= 0:
        die(f"contact --cols must be a positive integer, got {cols!r}")
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        die(f"contact --width must be a positive integer, got {width!r}")
    start = _number(start, "contact --start", nonnegative=True)
    info = probe(path)
    duration = _number(info.get("duration"), f"duration of {path}", positive=True)
    end = duration if end is None else _number(end, "contact --end", nonnegative=True)
    end = min(end, duration)
    if end <= start:
        die(f"contact range is empty: start={start}, end={end}")
    times = [t for t in frange(start, end - 0.05, every)]
    tmp = Path(tempfile.mkdtemp(prefix="um_contact_"))
    h = round(width * (info["height"] or 9) / (info["width"] or 16) / 2) * 2
    # one decoding pass: every-th second from start (fast for clips; long videos use per-frame seeks)
    if (end - start) / every <= 240 and (end - start) <= 600:
        ff("-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", path, "-vf", f"fps=1/{every},scale={width}:{h}", tmp / "%04d.png")
        shots = sorted(tmp.glob("*.png"))
        tiles = [(start + k * every, Image.open(p).convert("RGB")) for k, p in enumerate(shots) if start + k * every <= end]
    else:
        tiles = []
        for i, t in enumerate(times):
            p = tmp / f"{i:04d}.png"
            ff("-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale={width}:{h}", p)
            if p.exists():
                tiles.append((t, Image.open(p).convert("RGB")))
    if not tiles:
        die("no frames extracted")
    rows = -(-len(tiles) // cols)
    sheet = Image.new("RGB", (cols * width, rows * (h + 22)), (12, 14, 18))
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(MONO_FONT), 15)
    for i, (t, im) in enumerate(tiles):
        x, y = (i % cols) * width, (i // cols) * (h + 22)
        sheet.paste(im, (x, y + 22))
        dr.text((x + 6, y + 3), f"{t:6.1f}s", fill=(182, 255, 59), font=font)
    sheet.save(out)
    shutil.rmtree(tmp, ignore_errors=True)
    print(out, f"{len(tiles)} frames, {start:.1f}-{end:.1f}s every {every}s")


def frange(a, b, step):
    a = _number(a, "range start")
    b = _number(b, "range end")
    step = _number(step, "range step", positive=True)
    t = a
    while t <= b + 1e-9:
        yield round(t, 3)
        next_t = t + step
        if next_t <= t:
            die(f"range step {step} is too small to advance from {t}")
        t = next_t


def first_frame(path, start=0.0, step=0.5, limit=90, min_mean=45, min_std=18) -> float:
    """Loading screens are dark and flat; gameplay isn't. First bright, busy frame (seconds)."""
    np = need("numpy")
    t = _number(start, "first-frame start", nonnegative=True)
    step = _number(step, "first-frame step", positive=True)
    limit = _number(limit, "first-frame limit", positive=True)
    min_mean = _number(min_mean, "first-frame min_mean", nonnegative=True)
    min_std = _number(min_std, "first-frame min_std", nonnegative=True)
    while t < limit:
        next_t = t + step
        if next_t <= t:
            die(f"first-frame step {step} is too small to advance from {t}")
        try:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-vf", "scale=160:90,format=gray",
                                  "-f", "rawvideo", "-"], capture_output=True, timeout=60).stdout
        except subprocess.TimeoutExpired:
            break
        if not raw:
            break
        a = np.frombuffer(raw, np.uint8).reshape(-1, 160)[5:-5, 20:140].astype(float)
        if a.mean() > min_mean and a.std() > min_std:
            return t
        t = next_t
    return 0.0


def beats(path) -> dict:
    """Rough tempo + first-beat offset from onset strength (good enough to cut on the beat)."""
    np = need("numpy")
    sr = 22050
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                             capture_output=True, timeout=600).stdout
    except subprocess.TimeoutExpired:
        die(f"ffmpeg reading {path} timed out after 600s")
    x = np.frombuffer(raw, np.float32)
    if x.size < sr:
        die("audio too short")
    hop, win = 512, 1024
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win)
    mag = np.abs(np.fft.rfft(frames, axis=1))
    flux = np.maximum(np.diff(np.log1p(mag), axis=0), 0).sum(1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fps = sr / hop
    ac = np.correlate(flux, flux, "full")[flux.size - 1:]
    lags = np.arange(ac.size)
    bpms = 60 * fps / np.maximum(lags, 1)
    ok = (bpms >= 70) & (bpms <= 180)
    lag = lags[ok][np.argmax(ac[ok])]
    bpm = 60 * fps / lag
    # phase: the offset whose comb of beats collects the most onset energy
    period = lag
    scores = [flux[int(o)::int(period)].sum() if period >= 1 else 0 for o in range(int(period))]
    offset = int(np.argmax(scores)) / fps
    return dict(bpm=round(float(bpm), 2), first_beat=round(float(offset), 3), duration=round(x.size / sr, 2))


def mux(video, raw_audio, meta_json, out, offset=None):
    """Recorder output (video .mkv + game-only f32le audio + QPC timing json) -> mp4 with synced sound."""
    meta = json.loads(Path(meta_json).read_text(encoding="utf-8"))
    dur = probe(video)["duration"]
    start = offset if offset is not None else meta.get("audio_offset_s", 0.0)
    ff("-i", video, "-f", meta.get("format", "f32le"), "-ar", meta.get("rate", 48000), "-ac", meta.get("channels", 2), "-ss", f"{max(0.0, start):.3f}", "-i", raw_audio,
       "-map", "0:v", "-map", "1:a", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
    print(out)


# --------------------------------------------------------------------------- graphics (Pillow)


def _rgba(hexs, default="#FFFFFF"):
    s = (hexs or default).lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + ((int(s[6:8], 16),) if len(s) >= 8 else (255,))


def _font(path, size):
    from PIL import ImageFont
    return ImageFont.truetype(str(FONT_OVERRIDES.get(path, path)), size)


def title_chip(text, credit, W, H, theme, out):
    """One-line lower-left title: dark rounded chip, accent bar, bold title, credit handle in mono accent."""
    from PIL import Image, ImageDraw
    s = H / 1080
    big, small = _font(TITLE_FONT, round(50 * s)), _font(MONO_FONT, round(30 * s))
    img = Image.new("RGBA", (W, H))
    dr = ImageDraw.Draw(img)
    pad_x, bar = round(30 * s), round(8 * s)
    tw = dr.textlength(text, font=big)
    cw = dr.textlength(credit, font=small) if credit else 0
    gap = round(22 * s) if credit else 0
    w = int(bar + pad_x + tw + gap + cw + pad_x)
    h = round(84 * s)
    x0, y0 = round(64 * s), H - round(70 * s) - h
    dr.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=round(16 * s), fill=_rgba(theme.get("chip"), "#0A0D12E0"))
    dr.rounded_rectangle((x0, y0, x0 + bar + round(10 * s), y0 + h), radius=round(16 * s), fill=_rgba(theme.get("accent"), "#B6FF3B"))
    dr.rectangle((x0 + bar, y0, x0 + bar + round(10 * s), y0 + h), fill=_rgba(theme.get("chip"), "#0A0D12E0"))
    ty = y0 + (h - (big.getbbox("Ag")[3] - big.getbbox("Ag")[1])) // 2 - big.getbbox("Ag")[1]
    dr.text((x0 + bar + pad_x, ty), text, font=big, fill=_rgba(theme.get("text"), "#FFFFFF"))
    if credit:
        cy = y0 + (h - (small.getbbox("@g")[3] - small.getbbox("@g")[1])) // 2 - small.getbbox("@g")[1]
        dr.text((x0 + bar + pad_x + tw + gap, cy), credit, font=small, fill=_rgba(theme.get("accent"), "#B6FF3B"))
    img.save(out)
    return x0


def hook_text(text, W, H, theme, out, size=112):
    """Big centred statement with a soft shadow, for the cold open."""
    from PIL import Image, ImageDraw, ImageFilter
    s = H / 1080
    f = _font(TITLE_FONT, round(size * s))
    lines = text.split("\n")
    img = Image.new("RGBA", (W, H))
    sh = Image.new("RGBA", (W, H))
    dr, ds = ImageDraw.Draw(img), ImageDraw.Draw(sh)
    lh = round(f.size * 1.08)
    y = (H - lh * len(lines)) // 2
    for line in lines:
        tw = dr.textlength(line, font=f)
        x = (W - tw) / 2
        ds.text((x, y + round(6 * s)), line, font=f, fill=(0, 0, 0, 200))
        dr.text((x, y), line, font=f, fill=_rgba(theme.get("text"), "#FFFFFF"))
        y += lh
    sh = sh.filter(ImageFilter.GaussianBlur(round(14 * s)))
    sh.alpha_composite(img)
    sh.save(out)


def card(spec, W, H, theme, out):
    """Full-frame title card: solid/gradient or image background, big title, optional sub line and logo."""
    from PIL import Image, ImageDraw, ImageFilter
    s = H / 1080
    bg = spec.get("bg", "#05070A")
    if isinstance(bg, str) and Path(bg).exists():
        im = Image.open(bg).convert("RGB")
        r = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H)).convert("RGBA")
        if spec.get("dim", 0.45):
            im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * spec.get("dim", 0.45)))))
    else:
        c = _rgba(bg)
        im = Image.new("RGBA", (W, H), c)
        # soft radial glow in the accent colour
        glow = Image.new("RGBA", (W, H))
        gd = ImageDraw.Draw(glow)
        acc = _rgba(theme.get("accent"), "#B6FF3B")
        gd.ellipse((W * 0.2, H * 0.05, W * 0.8, H * 0.95), fill=acc[:3] + (46,))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(round(220 * s))))
    dr = ImageDraw.Draw(im)
    y = H / 2
    logo = spec.get("logo")
    title, sub = spec.get("title", ""), spec.get("sub", "")
    tf, sf = _font(TITLE_FONT, round(spec.get("size", 104) * s)), _font(BODY_FONT, round(spec.get("sub_size", 44) * s))
    blocks = []
    if logo and Path(logo).exists():
        L = Image.open(logo).convert("RGBA")
        lh = round(spec.get("logo_height", 150) * s)
        L = L.resize((round(L.width * lh / L.height), lh), Image.LANCZOS)
        blocks.append(("img", L, lh))
    for line in title.split("\n") if title else []:
        blocks.append(("t", line, round(tf.size * 1.12)))
    if sub:
        blocks.append(("s", sub, round(sf.size * 1.6)))
    total = sum(b[2] for b in blocks) + (round(30 * s) if logo else 0)
    y = (H - total) / 2
    for kind, v, h in blocks:
        if kind == "img":
            im.alpha_composite(v, (int((W - v.width) / 2), int(y)))
            y += h + round(30 * s)
        elif kind == "t":
            dr.text(((W - dr.textlength(v, font=tf)) / 2, y), v, font=tf, fill=_rgba(theme.get("text"), "#FFFFFF"))
            y += h
        else:
            dr.text(((W - dr.textlength(v, font=sf)) / 2, y + round(10 * s)), v, font=sf, fill=_rgba(spec.get("sub_color") or theme.get("accent"), "#B6FF3B"))
            y += h
    im.convert("RGB").save(out)


def badge(text, W, H, theme, out):
    from PIL import Image, ImageDraw
    s = H / 1080
    f = _font(MONO_FONT, round(26 * s))
    img = Image.new("RGBA", (W, H))
    dr = ImageDraw.Draw(img)
    tw = dr.textlength(text, font=f)
    x0, y0 = round(64 * s), round(56 * s)
    dr.rounded_rectangle((x0, y0, x0 + tw + round(28 * s), y0 + round(46 * s)), radius=round(10 * s), fill=_rgba(theme.get("chip"), "#0A0D12E0"))
    dr.text((x0 + round(14 * s), y0 + round(8 * s)), text, font=f, fill=_rgba(theme.get("accent"), "#B6FF3B"))
    img.save(out)


# --------------------------------------------------------------------------- compile


def _seg_dur(seg, bpm):
    if "beats" in seg:
        bpm = _number(bpm, "EDL bpm", positive=True)
        return _number(seg["beats"], "segment beats", positive=True) * 60.0 / bpm
    return _number(seg.get("dur", 4.0), "segment duration", positive=True)


def _fill_filter(fill, W, H, zoom=1.0, crop=None):
    zoom = _number(zoom, "clip zoom", positive=True)
    if crop is not None:
        if not isinstance(crop, (list, tuple)) or len(crop) != 4:
            die(f"crop must be [left, top, width, height], got {crop!r}")
        _left, _top, width, height = [_number(v, "crop value", nonnegative=True) for v in crop]
        if width <= 0 or height <= 0:
            die(f"crop width and height must be greater than zero, got {crop!r}")
    pre = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else ""
    z = f",scale=iw*{zoom}:ih*{zoom},crop={W}:{H}" if zoom != 1.0 else ""
    if fill == "crop":
        return f"{pre}scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}{z}"
    if fill == "pad":
        return f"{pre}scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black{z}"
    # blur: blurred, darkened cover behind a fitted foreground
    return (f"{pre}split[fa][fb];[fa]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},boxblur=12:2,"
            f"eq=brightness=-0.12:saturation=1.2,scale={W}:{H}[bgd];[fb]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fgd];"
            f"[bgd][fgd]overlay=(W-w)/2:(H-h)/2{z}")


def render_segment(i, seg, edl, work: Path, W, H, fps, dur, t_in, t_out, total_n):
    dur = _number(dur, f"segment {i} duration", positive=True)
    fps = _number(fps, "EDL fps", positive=True)
    theme = edl.get("theme", {})
    out = work / f"seg_{i:02d}.mkv"
    vcodec = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(fps)]
    acodec = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]
    if "card" in seg:
        png = work / f"card_{i:02d}.png"
        card(seg["card"], W, H, theme, png)
        frames = max(1, round(dur * fps))
        zin = seg["card"].get("push", 0.04)
        vf = (f"scale={W * 2}:{H * 2},zoompan=z='1+{zin}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={fps},"
              f"format=yuv420p")
        ff("-loop", "1", "-framerate", fps, "-t", f"{dur:.3f}", "-i", png, "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a", "-t", f"{dur:.3f}", *vcodec, *acodec, out)
        return out

    src = seg["clip"]
    info = probe(src)
    source_duration = _number(info.get("duration"), f"duration of {src}", positive=True)
    speed = _number(seg.get("speed", 1.0), f"segment {i} speed", positive=True)
    src_len = _number(dur * speed, f"segment {i} source length", positive=True)
    start = _number(seg.get("in", 0.0), f"segment {i} in", nonnegative=True)
    zoom = _number(seg.get("zoom", 1.0), f"segment {i} zoom", positive=True)
    if start + src_len > source_duration + 0.05:
        die(f"segment {i}: {src} is {info['duration']:.2f}s; in={start} + {src_len:.2f}s runs past the end")
    inputs = ["-ss", f"{start:.3f}", "-t", f"{src_len + 0.1:.3f}", "-i", src]
    n_in = 1
    graph = [f"[0:v]setpts=(PTS-STARTPTS)/{speed},fps={fps},{_fill_filter(seg.get('fill', 'blur'), W, H, zoom, seg.get('crop'))},setsar=1[base]"]
    last = "base"
    overlays = []
    if seg.get("title"):
        png = work / f"title_{i:02d}.png"
        title_chip(seg["title"], seg.get("credit"), W, H, theme, png)
        overlays.append(("title", png))
    if seg.get("hook"):
        png = work / f"hook_{i:02d}.png"
        hook_text(seg["hook"], W, H, theme, png, seg.get("hook_size", 112))
        overlays.append(("hook", png))
    if edl.get("counter") and seg.get("title"):
        png = work / f"badge_{i:02d}.png"
        badge(f"{seg.get('index', i):02d}/{total_n:02d}", W, H, theme, png)
        overlays.append(("badge", png))
    for kind, png in overlays:
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(png)]
        k = n_in
        n_in += 1
        if kind == "hook":
            a0, a1 = seg.get("hook_in", 0.15), seg.get("hook_out", dur - t_out - 0.1)
            graph.append(f"[{k}:v]format=rgba,fade=t=in:st={a0:.2f}:d=0.3:alpha=1,fade=t=out:st={max(a0 + 0.3, a1 - 0.3):.2f}:d=0.3:alpha=1[o{k}]")
            graph.append(f"[{last}][o{k}]overlay=0:0:shortest=1[v{k}]")
        else:
            t0 = t_in + seg.get("title_delay", 0.2)
            t1 = min(dur - t_out - 0.1, t0 + seg.get("title_hold", 99))
            graph.append(f"[{k}:v]format=rgba,fade=t=in:st={t0:.2f}:d=0.25:alpha=1,fade=t=out:st={max(t0 + 0.3, t1 - 0.25):.2f}:d=0.25:alpha=1[o{k}]")
            slide = f"-70*pow(1-clip((t-{t0:.2f})/0.4\\,0\\,1)\\,3)" if kind == "title" else "0"
            graph.append(f"[{last}][o{k}]overlay=x='{slide}':y=0:shortest=1[v{k}]")
        last = f"v{k}"
    graph.append(f"[{last}]format=yuv420p[v]")
    vol = _number(seg.get("volume", edl.get("clip_volume", 0.6)), f"segment {i} volume", nonnegative=True)
    if info["audio"]:
        tempo = []
        sp = speed
        while sp > 2.0:
            tempo.append("atempo=2.0")
            sp /= 2.0
        while sp < 0.5:
            tempo.append("atempo=0.5")
            sp /= 0.5
        tempo.append(f"atempo={sp:.4f}")
        norm = "loudnorm=I=-18:TP=-2:LRA=11," if edl.get("normalize_audio") else ""
        graph.append(f"[0:a]asetpts=PTS-STARTPTS,{','.join(tempo)},aresample=48000,aformat=channel_layouts=stereo,{norm}"
                     f"aresample=48000,volume={vol},apad[a]")
        amap = "[a]"
    else:
        inputs += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = f"{n_in}:a"
    ff(*inputs, "-filter_complex", ";".join(graph), "-map", "[v]", "-map", amap, "-t", f"{dur:.3f}", *vcodec, *acodec, out)
    return out


def compile_edl(edl_path, out, preview=False, keep=False):
    edl_path = Path(edl_path)
    try:
        edl = json.loads(edl_path.read_text(encoding="utf-8"))   # not the locale encoding: titles can be any script
    except (OSError, ValueError) as e:
        die(f"cannot read EDL {edl_path}: {e}")
    if not isinstance(edl, dict) or not isinstance(edl.get("segments"), list) or not edl["segments"]:
        die("EDL must contain a non-empty 'segments' list")
    if not all(isinstance(s, dict) and (("clip" in s) ^ ("card" in s)) for s in edl["segments"]):
        die("each EDL segment must contain exactly one of 'clip' or 'card'")
    if not all(isinstance(s.get("clip"), str) and s["clip"] if "clip" in s else isinstance(s.get("card"), dict)
               for s in edl["segments"]):
        die("each clip must be a path and each card must be an object")
    theme = edl.get("theme", {})
    if not isinstance(theme, dict):
        die("EDL theme must be an object")
    if not all(isinstance(s.get("transition", {}), dict) for s in edl["segments"]):
        die("segment transition must be an object")
    base = edl_path.parent

    def rel(p):
        return str((base / p).resolve()) if p and not Path(p).is_absolute() else p

    FONT_OVERRIDES.clear()
    for key, default in (("title_font", TITLE_FONT), ("body_font", BODY_FONT), ("mono_font", MONO_FONT)):
        if theme.get(key):
            FONT_OVERRIDES[default] = rel(theme[key])

    for seg in edl["segments"]:
        if "clip" in seg:
            seg["clip"] = rel(seg["clip"])
        if "card" in seg:
            for k in ("bg", "logo"):
                if seg["card"].get(k) and not str(seg["card"][k]).startswith("#"):
                    seg["card"][k] = rel(seg["card"][k])
    size = edl.get("size", [1920, 1080])
    if not isinstance(size, (list, tuple)) or len(size) != 2:
        die(f"size must be [width, height], got {size!r}")
    W = _number(size[0], "EDL width", positive=True)
    H = _number(size[1], "EDL height", positive=True)
    if not W.is_integer() or not H.is_integer() or int(W) % 2 or int(H) % 2:
        die(f"size {W}x{H}: width and height must be even integers (yuv420p H.264 refuses odd sizes)")
    W, H = int(W), int(H)
    fps = _number(edl.get("fps", 30), "EDL fps", positive=True)
    if preview:
        # quarter size, kept even: 1080x1350 would halve to 540x675, which libx264 refuses
        W, H, fps = W // 4 * 2, H // 4 * 2, min(fps, 30)
        if W < 2 or H < 2:
            die("EDL size is too small for --preview")
    bpm = _number(edl["bpm"], "EDL bpm", positive=True) if edl.get("bpm") is not None else None
    default_tr = edl.get("transition", {"type": "fade", "duration": 0.3})
    if not isinstance(default_tr, dict):
        die("EDL transition must be an object")
    segs = edl["segments"]
    durs = [_seg_dur(s, bpm) for s in segs]
    trans = []
    for k in range(len(segs) - 1):
        t = dict(default_tr, **segs[k + 1].get("transition", {}))
        t["duration"] = _number(t.get("duration", 0), "transition duration", nonnegative=True)
        if not isinstance(t.get("type"), str):
            die(f"transition type must be text, got {t.get('type')!r}")
        if t["type"] == "cut" or t["duration"] < 1.5 / fps:
            t = dict(type="cut", duration=0.0)     # hard cut: concat (a sub-frame xfade breaks the chain)
        trans.append(t)
    if edl.get("beat_lock"):
        # xfade overlaps segments by the transition length; lengthen each segment by it so every cut lands on the grid
        durs = [d + (trans[k]["duration"] if k < len(trans) else 0.0) for k, d in enumerate(durs)]
    work = Path(tempfile.mkdtemp(prefix="um_video_"))
    n_titled = sum(1 for s in segs if s.get("title"))
    idx = 0
    files = []
    for i, (seg, dur) in enumerate(zip(segs, durs)):
        if seg.get("title"):
            idx += 1
            seg["index"] = idx
        t_in = trans[i - 1]["duration"] if i > 0 else 0.0
        t_out = trans[i]["duration"] if i < len(trans) else 0.0
        print(f"  segment {i + 1}/{len(segs)}: {'card' if 'card' in seg else Path(seg['clip']).name} {dur:.2f}s")
        files.append(render_segment(i, seg, edl, work, W, H, fps, dur, t_in, t_out, n_titled))

    # join with transitions
    inputs, graph = [], []
    for f in files:
        inputs += ["-i", f]
    for k in range(len(files)):
        # xfade needs one timebase and a declared frame rate on both inputs. FFmpeg 7.0/7.1's setpts marks its output
        # rate unknown (1/0), so fps= declares it again; settb=AVTB comes last because fps= sets 1/fps and concat
        # (a cut) outputs AVTB, which a later xfade must match
        graph.append(f"[{k}:v]setpts=PTS-STARTPTS,fps={fps},settb=AVTB[s{k}]")
    total = durs[0]
    vlast, alast = "s0", "0:a"
    for k in range(1, len(files)):
        d = trans[k - 1]["duration"]
        if trans[k - 1]["type"] == "cut":
            graph.append(f"[{vlast}][s{k}]concat=n=2:v=1:a=0[xv{k}]")
            graph.append(f"[{alast}][{k}:a]concat=n=2:v=0:a=1[xa{k}]")
        else:
            off = total - d
            graph.append(f"[{vlast}][s{k}]xfade=transition={trans[k - 1].get('type', 'fade')}:duration={d}:offset={off:.4f}[xv{k}]")
            graph.append(f"[{alast}][{k}:a]acrossfade=d={d}:c1=tri:c2=tri[xa{k}]")
        vlast, alast = f"xv{k}", f"xa{k}"
        total = total + durs[k] - d
    n = len(files)
    fade_out = min(_number(edl.get("fade_out", 0.8), "fade_out", nonnegative=True), total)
    wm = edl.get("watermark")
    if wm and Path(rel(wm["path"])).exists():
        from PIL import Image
        L = Image.open(rel(wm["path"])).convert("RGBA")
        s = H / 1080
        lh = round(wm.get("height", 54) * s)
        L = L.resize((round(L.width * lh / L.height), lh), Image.LANCZOS)
        a = L.getchannel("A").point(lambda v: int(v * wm.get("opacity", 0.9)))
        L.putalpha(a)
        wpath = work / "wm.png"
        L.save(wpath)
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{total:.3f}", "-i", wpath]
        m = round(wm.get("margin", 40) * s)
        pos = {"br": f"W-w-{m}:H-h-{m}", "bl": f"{m}:H-h-{m}", "tr": f"W-w-{m}:{m}", "tl": f"{m}:{m}"}[wm.get("corner", "br")]
        # hide on cards (they carry the logo already)
        spans, t = [], 0.0
        for k, seg in enumerate(segs):
            if "card" in seg or seg.get("watermark") is False:
                spans.append((t, t + durs[k]))
            t += durs[k] - (trans[k]["duration"] if k < len(trans) else 0)
        en = "+".join(f"between(t,{a0:.2f},{a1:.2f})" for a0, a1 in spans) or "0"
        graph.append(f"[{vlast}][{n}:v]overlay={pos}:enable='not({en})'[wmv]")
        vlast = "wmv"
        n += 1
    graph.append(f"[{vlast}]fade=t=out:st={total - fade_out:.3f}:d={fade_out},format=yuv420p[vout]")
    mix = [alast]
    for j, fx in enumerate(edl.get("sfx", [])):   # one-shot sounds on the final timeline: {"path", "at", "volume"}
        if not Path(rel(fx["path"])).exists():
            continue
        inputs += ["-i", rel(fx["path"])]
        ms = int(float(fx.get("at", 0)) * 1000)
        graph.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={fx.get('volume', 0.8)},adelay={ms}|{ms}[fx{j}]")
        mix.append(f"fx{j}")
        n += 1
    if len(mix) > 1:
        graph.append("".join(f"[{m}]" for m in mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0[sfxmix]")
        alast = "sfxmix"
    music = edl.get("music")
    if music and Path(rel(music["path"])).exists():
        inputs += ["-ss", str(music.get("start", 0)), "-i", rel(music["path"])]
        graph.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={music.get('volume', 0.8)},"
                     f"afade=t=in:d={music.get('fade_in', 0.2)},atrim=0:{total:.3f}[mus]")
        graph.append(f"[{alast}][mus]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={total - fade_out:.3f}:d={fade_out},alimiter=limit=0.95[aout]")
    else:
        graph.append(f"[{alast}]afade=t=out:st={total - fade_out:.3f}:d={fade_out},alimiter=limit=0.95[aout]")
    enc = ["-c:v", "libx264", "-preset", "veryfast" if preview else "slow", "-crf", "23" if preview else "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    ff(*inputs, "-filter_complex", ";".join(graph), "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}", *enc, out)
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    print(f"wrote {out}  ({total:.2f}s, {W}x{H}@{fps})")


def main(a):
    if a.cmd == "probe":
        print(json.dumps(probe(a.input), indent=2))
    elif a.cmd == "contact":
        contact(a.input, a.output, a.every, a.cols, a.width, a.start, a.end)
    elif a.cmd == "first-frame":
        print(first_frame(a.input))
    elif a.cmd == "beats":
        print(json.dumps(beats(a.input)))
    elif a.cmd == "mux":
        mux(a.video, a.audio, a.meta, a.output, a.offset)
    elif a.cmd == "compile":
        compile_edl(a.edl, a.output, a.preview, a.keep)


def register(sub):
    import argparse
    p = sub.add_parser("video", help="compile styled showcase videos, contact sheets, trim, mux",
                       description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cs = p.add_subparsers(dest="cmd", metavar="<cmd>")
    q = cs.add_parser("probe", help="duration / size / fps / audio")
    q.add_argument("input")
    q.set_defaults(func=main)
    q = cs.add_parser("contact", help="timestamped frame grid for choosing moments")
    q.add_argument("input")
    q.add_argument("output")
    q.add_argument("--every", type=float, default=2.0)
    q.add_argument("--cols", type=int, default=6)
    q.add_argument("--width", type=int, default=320)
    q.add_argument("--start", type=float, default=0.0)
    q.add_argument("--end", type=float)
    q.set_defaults(func=main)
    q = cs.add_parser("first-frame", help="seconds until the first gameplay frame")
    q.add_argument("input")
    q.set_defaults(func=main)
    q = cs.add_parser("beats", help="tempo and first beat of a music file")
    q.add_argument("input")
    q.set_defaults(func=main)
    q = cs.add_parser("mux", help="recorder .mkv + .audio.raw + .json -> mp4")
    q.add_argument("video")
    q.add_argument("audio")
    q.add_argument("meta")
    q.add_argument("output")
    q.add_argument("--offset", type=float, help="audio offset override (s)")
    q.set_defaults(func=main)
    q = cs.add_parser("compile", help="render an EDL json into a finished video")
    q.add_argument("edl")
    q.add_argument("output")
    q.add_argument("--preview", action="store_true", help="half resolution, fast encode")
    q.add_argument("--keep", action="store_true", help="keep the work folder")
    q.set_defaults(func=main)
