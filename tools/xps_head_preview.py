"""Render one XPS head plan into PD2 space, so a fit can be looked at before a pack ships.

    .venv/bin/python tools/xps_head_preview.py geralt
    .venv/bin/python tools/xps_head_preview.py miranda --both

This reads the *same* `xps_head_plans` the builder reads, so the picture is the
geometry the pack will contain: same meshes, same fit, same atlas tiles. It is a
flat z-buffer of the merged soup with a single directional light — enough to
judge placement, scale, UV winding and where a hair card ends up, not a
renderer.

The pictures are written into the tracked render tree (D110), one batch per
plan, and `build/` is not a destination:

    docs/renders/<plan>/model/xps-head/<plan>_head_front.png
    docs/renders/<plan>/model/xps-head/<plan>_head_side.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "pd2-las"))
sys.path.insert(0, str(HERE / "pd2-port"))

import build_xps_head_mods as builder  # noqa: E402
import xps_head_atlas as atlas_mod  # noqa: E402
import xps_head_plans as plans  # noqa: E402

ROOT = HERE.parent
SIZE = 640
RENDERS = ROOT / "docs" / "renders"


def _batch(plan) -> Path:
    return RENDERS / plan.name.lower().split()[0] / "model" / "xps-head"


def render_paths() -> set[str]:
    """Every image this tool writes, relative to `docs/renders` — the map a test checks (D110)."""
    return {str((_batch(plan) / f"{plan.name.lower().split()[0]}_head_{view}.png").relative_to(RENDERS))
            for plan in plans.PLANS.values() for view in ("front", "side")}


def render(mesh, atlas, out: Path, *, side: bool = False) -> None:
    img = np.full((SIZE, SIZE, 3), [26, 28, 36], np.uint8)
    zbuf = np.full((SIZE, SIZE), -1e9, np.float32)
    verts, normals, uvs, tris = (mesh["verts"], mesh["normals"], mesh["uvs"], mesh["tris"])
    height = verts[:, 2]
    zc = 0.5 * (height.min() + height.max())
    scale = (SIZE * 0.92) / (height.max() - height.min())
    light = np.array([-0.9, 0.2, 0.2] if side else [0.25, 0.8, 0.5], np.float32)
    light /= np.linalg.norm(light)
    across = -verts[:, 1] if side else verts[:, 0]
    depth = verts[:, 0] if side else verts[:, 1]
    sx = SIZE * 0.5 + across * scale
    sy = SIZE * 0.5 - (height - zc) * scale
    shade = np.clip(0.3 + 0.8 * np.maximum(0.0, normals @ light), 0.15, 1.2)
    th, tw = atlas.shape[:2]
    for a, b, c in tris:
        x0, x1, x2, y0, y1, y2 = sx[a], sx[b], sx[c], sy[a], sy[b], sy[c]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if den <= 1e-6:
            continue
        i0, i1 = max(0, int(min(x0, x1, x2))), min(SIZE - 1, int(max(x0, x1, x2)) + 1)
        j0, j1 = max(0, int(min(y0, y1, y2))), min(SIZE - 1, int(max(y0, y1, y2)) + 1)
        if i0 > i1 or j0 > j1:
            continue
        px, py = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
        w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / den
        w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / den
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any():
            continue
        d = w0 * depth[a] + w1 * depth[b] + w2 * depth[c]
        hit = inside & (d > zbuf[py, px])
        if not hit.any():
            continue
        u = w0 * uvs[a, 0] + w1 * uvs[b, 0] + w2 * uvs[c, 0]
        v = w0 * uvs[a, 1] + w1 * uvs[b, 1] + w2 * uvs[c, 1]
        ti = np.clip((u * (tw - 1)).astype(int), 0, tw - 1)
        tj = np.clip(((1.0 - v) * (th - 1)).astype(int), 0, th - 1)
        texel = atlas[tj, ti]          # (h, w, 4): ti/tj are meshgrids, not 1-D
        hit &= texel[..., 3] > 0
        if not hit.any():
            continue
        rgb = texel[..., :3] * (w0 * shade[a] + w1 * shade[b] + w2 * shade[c])[..., None]
        zbuf[py[hit], px[hit]] = d[hit]
        img[py[hit], px[hit]] = np.clip(rgb[hit], 0, 255).astype(np.uint8)
    Image.fromarray(img).save(out)
    print(f"wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan", choices=sorted(k.lower().split()[0] for k in plans.PLANS))
    ap.add_argument("out", type=Path, nargs="?", help="write one image here instead of the render tree")
    ap.add_argument("--side", action="store_true", help="profile view instead of front")
    ap.add_argument("--both", action="store_true", help="front and profile into the render tree")
    args = ap.parse_args()

    plan = next(p for p in plans.PLANS.values() if p.name.lower().startswith(args.plan))
    # one parse of the scene for the parts, the card art and the fit check
    with plan.scene_object() as scene:
        mesh, images, parts, scale, translation = plans.build_parts(plan, scene=scene)
        if plan.card_art:
            images = builder.dress_cards(images, plan.card_art, scenes={plan.archive: scene})
        if plan.extra.get("long_hair"):
            mesh["verts"] = builder.break_hair_at_collar(mesh["verts"], z_top=163.0,
                                                         z_bottom=151.0)
        fit = plan.check_fit(scene)
    print(f"{plan.name}: scale {scale:.4f}  " + "  ".join(f"{k}={v:.2f}" for k, v in fit.items()))
    atlas = atlas_mod.build(
        atlas_mod.HEAD_TILES,
        images,
        normal=False,
        cutout_tiles={"hair", "lashes"},
        cutout_alpha=plan.cutout_alpha,
        cutout_coverage=plan.cutout_coverage or 0.25,
    )
    if args.out:
        render(mesh, atlas, args.out, side=args.side)
        return
    stem = plan.name.lower().split()[0]
    batch = _batch(plan)
    batch.mkdir(parents=True, exist_ok=True)
    for side in ([False, True] if args.both else [args.side]):
        view = "side" if side else "front"
        render(mesh, atlas, batch / f"{stem}_head_{view}.png", side=side)


if __name__ == "__main__":
    main()
