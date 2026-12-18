"""Render a 3D model (GLB) into sprite frames from a game's camera, with Blender.

    um render3d model.glb out/ --preset aoe2 --length 80 --anims idle:10:bob,walk:12:bob,attack:16:lunge,death:20:die --shadows
    um render3d model.glb out/ --preset side --canvas 128 --length 110            # platformer: facing right + left
    um render3d model.glb out/ --preset iso8 --canvas 256x256 --length 150 --engine eevee

This is how the AoE2 San Franciscans units were made: fal concept art -> `um fal model3d` (image-to-3D)
-> these renders -> the engine's sprite format. Rendering from 3D keeps every facing and frame consistent,
which per-frame image generation can't. Presets (camera elevation, headings, direction order):
  aoe2      ortho 30 deg, 16 headings clockwise from east (AoE2 DE / Genie unit order)
  iso8      ortho 30 deg (2:1 diamond tiles), 8 headings clockwise from east
  trueiso   ortho 35.264 deg, 8 headings
  topdown   ortho 90 deg, 8 headings (twin-stick / top-down shooters)
  side      ortho 0 deg, 2 headings: facing right, facing left (platformers, Terraria-style)
  turntable persp 20 deg, 24 headings (icons, previews, promo spins)
Needs Blender on PATH (or BLENDER=/path/to/blender). Frames: <out>/<anim>_<heading>_<frame>.png (+ _s shadow pass).
Pack them with `um sprite sheet`, or with an engine-specific writer (examples/aoe2-de-civ/sld.py).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import cast

from um.common import die, parse_size, safe_component, text_utf8

PRESETS = {
    "aoe2": dict(type="ortho", elevation_deg=30, headings=16, start_deg=0, clockwise=True),
    "iso8": dict(type="ortho", elevation_deg=30, headings=8, start_deg=0, clockwise=True),
    "trueiso": dict(type="ortho", elevation_deg=35.264, headings=8, start_deg=0, clockwise=True),
    "topdown": dict(type="ortho", elevation_deg=89.9, headings=8, start_deg=0, clockwise=True),
    "side": dict(type="ortho", elevation_deg=0.01, headings=2, start_deg=0, clockwise=True),
    "turntable": dict(type="persp", elevation_deg=20, headings=24, start_deg=0, clockwise=False, fov_deg=30),
}
MOTIONS = {
    "bob": dict(kind="bob", amp=1.0, cycles=1), "walk": dict(kind="bob", amp=0.8, pitch=0.8, cycles=2),
    "lunge": dict(kind="lunge", dist=12, pitch=-3), "die": dict(kind="die", roll=80, sink=3), "wreck": dict(kind="wreck", roll=80, sink=3),
    "spin": dict(kind="spin", turns=1), "still": None,
}


def blender_bin() -> str:
    b = os.environ.get("BLENDER") or shutil.which("blender")
    if not b:
        for c in ("/Applications/Blender.app/Contents/MacOS/Blender", r"C:\Program Files\Blender Foundation\Blender\blender.exe"):
            if Path(c).exists():
                return c
        die("Blender not found: install it (blender.org, or `snap install blender --classic`) or set BLENDER=/path/to/blender")
    return b


def parse_anims(spec: str) -> dict:
    """'idle:10:bob,walk:12:walk,death:20:die' -> {name: {frames, motion}}"""
    out = {}
    for part in spec.split(","):
        bits = part.split(":")
        try:
            frames = int(bits[1]) if len(bits) > 1 else 1
        except ValueError:
            die(f"invalid animation frame count in {part!r}: use name:frames:motion")
        name = safe_component(bits[0], "animation name")
        if frames <= 0:
            die(f"animation {name!r} must have at least one frame")
        motion = MOTIONS.get(bits[2] if len(bits) > 2 else "still", None)
        out[name] = dict(frames=frames, motion=motion)
    return out


def render(glb: str, out_dir: str, preset: str = "aoe2", canvas="200", length: float = 80, forward_yaw: float = 0, anims="idle:1",
           shadows=False, samples=40, engine="cycles", elevation=None, headings=None, sun=4.0, ambient=0.9, ground_y=None,
           measure="length", timeout: float = 1800):
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    try:
        timeout = float(timeout)
        length = float(length)
    except (TypeError, ValueError):
        die("--timeout and --length must be numbers")
    if not math.isfinite(timeout) or timeout <= 0:
        die("--timeout must be a finite number greater than zero")
    if not math.isfinite(length) or length <= 0:
        die("--length must be a finite number greater than zero")
    cam = dict(PRESETS[preset])
    if elevation is not None:
        cam["elevation_deg"] = elevation
    if headings is not None:
        if isinstance(headings, bool) or not isinstance(headings, int) or headings <= 0:
            die("--headings must be a positive integer")
        cam["headings"] = headings
    w, h = parse_size(str(canvas))
    animations = parse_anims(anims) if isinstance(anims, str) else anims
    if not isinstance(animations, dict) or not animations:
        die("at least one animation is required")
    if not all(isinstance(name, str) and isinstance(anim, dict) for name, anim in animations.items()):
        die("animations must map names to objects")
    for name, anim in animations.items():
        safe_component(name, "animation name")
        frames = anim.get("frames", 1)
        if isinstance(frames, bool) or not isinstance(frames, int) or frames <= 0:
            die(f"animation {name!r} must have a positive integer frame count")
    cfg = dict(glb=str(Path(glb).resolve()), out_dir=str(out), canvas=[w, h], length_px=length, forward_yaw_deg=forward_yaw,
               camera=cam, anims=animations, shadows=shadows, samples=samples,
               engine=engine.upper(), light=dict(sun=sun, ambient=ambient), measure=measure)
    if ground_y is None and preset == "side":
        ground_y = h * 0.92          # side view: stand on the bottom of the frame
    if ground_y is not None:
        cfg["ground_y"] = ground_y
    script = Path(__file__).parent / "blender" / "render_sprites.py"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        config_path = Path(f.name)
        try:
            json.dump(cfg, f)
        except (TypeError, ValueError):
            config_path.unlink(missing_ok=True)
            raise
    # The validation above establishes integer frames/headings; cast only for mypy,
    # and use the validated local mapping rather than the heterogeneous JSON cfg.
    n = (sum(cast(int, a["frames"]) for a in animations.values())
         * cast(int, cam["headings"]) * (2 if shadows else 1))
    print(f"rendering {n} images with Blender ({engine}, {samples} samples) -> {out}")
    try:
        try:
            r = subprocess.run([blender_bin(), "-b", "--python", str(script), "--", str(config_path)],
                               capture_output=True, timeout=timeout, **text_utf8())
        except subprocess.TimeoutExpired:
            die(f"Blender did not finish within {timeout:.0f}s; no frames were accepted from this run")
        except OSError as e:
            die(f"could not start Blender: {e}")
        done = [l for l in r.stdout.splitlines() if l.startswith("UM_RENDER_DONE")]
        if r.returncode or not done:
            die("Blender failed:\n" + (r.stderr or r.stdout)[-3000:])
        print(done[-1].replace("UM_RENDER_DONE", "rendered"))
        return out
    finally:
        config_path.unlink(missing_ok=True)


def main(a):
    render(a.glb, a.out, a.preset, a.canvas, a.length, a.forward_yaw, a.anims, a.shadows, a.samples, a.engine,
           a.elevation, a.headings, a.sun, a.ambient, a.ground_y, a.measure, timeout=a.timeout)


def register(sub):
    import argparse
    p = sub.add_parser("render3d", help="render a GLB into sprite frames from a game's camera (Blender)",
                       description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("glb")
    p.add_argument("out")
    p.add_argument("--preset", default="aoe2", choices=list(PRESETS))
    p.add_argument("--canvas", default="200", help="frame size px: N or WxH")
    p.add_argument("--length", type=float, default=80, help="model's longest horizontal side (or height with --measure height) in px")
    p.add_argument("--measure", default="length", choices=["length", "height"])
    p.add_argument("--forward-yaw", type=float, default=0, help="degrees to turn the model so its front faces +X (east)")
    p.add_argument("--anims", default="idle:1", help="name:frames:motion,... motions: " + ",".join(MOTIONS))
    p.add_argument("--shadows", action="store_true", help="also render a shadow-only pass (_s.png)")
    p.add_argument("--samples", type=int, default=40)
    p.add_argument("--timeout", type=float, default=1800, help="maximum seconds for the whole Blender render (default: 1800)")
    p.add_argument("--engine", default="cycles", choices=["cycles", "eevee"])
    p.add_argument("--elevation", type=float, help="override camera elevation (deg)")
    p.add_argument("--headings", type=int, help="override number of facings")
    p.add_argument("--sun", type=float, default=4.0)
    p.add_argument("--ambient", type=float, default=0.9)
    p.add_argument("--ground-y", type=float, help="px from the top where the ground point lands (default: canvas centre)")
    p.set_defaults(func=main)
