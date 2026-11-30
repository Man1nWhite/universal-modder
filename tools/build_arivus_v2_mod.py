#!/usr/bin/env python3
"""Build `Arivus_over_Hoxton_v2.zip`: the owner's re-sculpted Arivus head over Old Hoxton.

    make -sC tools/pd2-las heads_v2          # writes dist/Arivus/Arivus_over_Hoxton_v2.zip
    .venv/bin/python tools/build_arivus_v2_mod.py --check   # ... and fails if bytes move

Reads the owner's Blender scene through the tracked digest
`references/arivus_v2/head_v2.json` and packages it via
`build_joy_head_mods.build_arivus_hoxton_mod` (the hair's back faces, the weights,
the atlas and its mip chain, the flat normal map, the icon, the two `.object` files,
the three material configs, and the heist/menu/Safe-House models). The earlier v1 pack
and its Random4 `.dff` source archive are retired.

Why the scene: it is the owner's own edit of this head (`references/templates/Arivus Head BLEND.7z`),
re-rigged onto three bones and re-sculpted at the crown and the back of the skull
(0.03 cm median, 0.26 cm p95, 0.68 cm max, none of it below z 168.6), and it already
carries the D79 neck skirt and outward winding. `tests/test_arivus_v2.py` holds those
geometry, container, material-group and skinning invariants on the shipped zip.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent            # the repository root: this file lives in tools/
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import determinism  # noqa: E402
import build_joy_head_mods as v1  # noqa: E402
from dist_paths import dist_path  # noqa: E402

MESH = ROOT / "references/arivus_v2/head_v2.json"
PACK = dist_path(ROOT, "Arivus_over_Hoxton_v2.zip")
PREFIX = "Arivus over Hoxton v2"
#: the atlas cells the v1 builder cuts the `.dff` into (`extract_arivus_part(5, 0, .5, 0, .5)`
#: for skin, `(6, 0, .5, .5, .5)` for hair). The scene carries the same two cells; a `v`
#: below 0.5 is the cutout hair sheet.
HAIR_V = 0.5

#: Rig-scale & landmark alignment onto vanilla `g_head_old_hoxton` (`npc_criminals_suit_1.model`, D102).
#: The Blender scene inherited the legacy v1 `0.8325x` shrink (`15.09 cm` ear-to-ear vs vanilla
#: male `17.62–19.58 cm`) and sat slightly off-centre, recessed, and high (`eye anchor = (0.12,
#: 12.64, 176.10)` vs vanilla Old Hoxton `(0.00, 15.40, 174.54)`), leaving `a_head` hats/visors and
#: sunglasses floating around the head. A uniform `1.17x` similarity transform anchored at the
#: eye reference aligns pupils (`y = 15.40, z = 174.54`), nose tip (`19.98, 170.95`), forehead
#: visor band (`17.23 cm`, hair width `17.71 cm` inside vanilla `16.47–17.73 cm`), ears (`17.65 cm`),
#: and chin (`z = 162.58`), while smoothly tucking the lower neck (`orig_z < 164.0`) behind the
#: suit tie knot and keeping the 22-vertex D79 skirt ring enclosed at `z = 148.0`.
HEAD_SCALE = 1.17
SRC_EYE_CM = (0.12, 12.64, 176.10)
DST_EYE_CM = (0.00, 15.40, 174.54)
NECK_BLEND_Z_CM = (160.2, 165.0)
SKIRT_BLEND_Z_CM = (148.5, 158.5)
COLLAR_X_TAPER = 0.92


def fit_positions_to_old_hoxton(positions):
    """Scale and align Diesel-space scene vertices onto Old Hoxton's head rig and collar (D102).

    Uses only IEEE-754 ``+ - * /`` and clamping so the output is bit-identical across
    platforms without libm transcendental calls (D26). Every vertex above ``orig_z = 165.0``
    (all of the chin, jaw, face, eyes, ears, skull, hair, and the owner's crown re-sculpt)
    undergoes an exact uniform ``1.17x`` similarity transform.
    """
    import numpy as np

    p = np.asarray(positions, dtype=np.float64)
    src = np.asarray(SRC_EYE_CM, dtype=np.float64)
    dst = np.asarray(DST_EYE_CM, dtype=np.float64)
    z = p[:, 2]

    z0_s, z1_s = SKIRT_BLEND_Z_CM
    u_z = np.clip((z - z0_s) / (z1_s - z0_s), 0.0, 1.0)
    w_z = u_z * u_z * (3.0 - 2.0 * u_z)

    z0_n, z1_n = NECK_BLEND_Z_CM
    u_neck = np.clip((z - z0_n) / (z1_n - z0_n), 0.0, 1.0)
    w_neck = u_neck * u_neck * (3.0 - 2.0 * u_neck)

    p_head = (p - src) * HEAD_SCALE + dst
    is_skirt = z < 150.0
    p_col_x = np.where(is_skirt, p[:, 0], p_head[:, 0] * COLLAR_X_TAPER)
    p_col_y = p[:, 1]

    out = np.empty_like(p)
    out[:, 0] = np.where(is_skirt, p[:, 0], p_col_x + w_neck * (p_head[:, 0] - p_col_x))
    out[:, 1] = np.where(is_skirt, p[:, 1], p_col_y + w_neck * (p_head[:, 1] - p_col_y))
    out[:, 2] = z + w_z * (p_head[:, 2] - z)
    return out


def read_mesh(path: Path = MESH) -> dict:
    """The tracked digest as float arrays, in Diesel centimetres."""
    import numpy as np

    document = json.loads(path.read_text())
    positions = np.asarray(document["positions"], np.float64) * 1e-5
    uv = np.asarray(document["uv"], np.float64) * 1e-6       # (triangle, corner, 2)
    triangles = np.asarray(document["triangles"], np.int32)
    counts = document["counts"]
    if positions.shape != (counts["vertices"], 3):
        raise SystemExit(f"{path}: {positions.shape} of positions for {counts['vertices']} vertices")
    if triangles.shape != (counts["triangles"], 3) or uv.shape != (len(triangles), 3, 2):
        raise SystemExit(f"{path}: {triangles.shape} triangles and {uv.shape} corner UVs")
    # the digest is only trustworthy if it still describes the archive it names
    import hashlib

    archive = ROOT / document["source"]["archive"]
    recorded = document["source"]["archive_sha256"]
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != recorded:
        raise SystemExit(f"{path}: was read from {recorded[:16]}, but {archive.relative_to(ROOT)} "
                         f"is now {actual[:16]}: re-read it with "
                         f"tools/pd2-las/arivus_v2_from_blend.py")
    return {"positions": positions, "uv": uv, "triangles": triangles, "document": document}


def scene_parts(mesh: dict) -> dict[str, dict]:
    """The scene as the two meshes `build_arivus_hoxton_mod` cuts the `.dff` into.

    Same shape as `extract_arivus_part`'s return value, so the v1 pipeline cannot tell
    which source it was handed. The scene is one welded mesh with one vertex per corner
    value, so its corners are the triangle soup the `.dff` route starts from: emit one
    vertex per (triangle, corner) and let `deduplicate_mesh` weld it back.

    The normals are ``face_normals()`` — area-weighted vertex normals recomputed from the
    triangles — not the scene's own per-corner normals. `read_mesh()` does not carry
    `corner_normals`, so the branch below that would read them never runs: the shipped
    pack's bytes are the recomputed ones (D101, D102). Passing the scene's normals would be
    a different, unverified shade, and it moves the tracked bytes; leave it as it is.
    """
    import numpy as np

    verts = mesh["positions"]
    corner_uv = mesh["uv"]
    triangles = mesh["triangles"]
    corner_normals = mesh.get("corner_normals")
    if corner_normals is None:
        corner_normals = face_normals(verts, triangles)[triangles.ravel()]
    else:
        corner_normals = np.asarray(corner_normals, np.float64) * 1e-6
        corner_normals = corner_normals.reshape(-1, 3)

    hair_tri = corner_uv.mean(axis=1)[:, 1] < HAIR_V
    parts = {}
    for name, wanted in (("head", ~hair_tri), ("hair", hair_tri)):
        tris = triangles[wanted]
        soup = tris.reshape(-1)                       # one vertex per corner, in order
        parts[name] = {
            "verts": verts[soup].astype(np.float32),
            "normals": corner_normals[wanted.reshape(-1, 1).repeat(3, 1).ravel()].astype(np.float32),
            "uvs": corner_uv[wanted].reshape(-1, 2).astype(np.float32),
            "tris": np.arange(len(soup), dtype=np.int32).reshape(-1, 3),
        }
    return parts


def face_normals(positions, triangles):
    """Area-weighted vertex normals, for a digest without the scene's own normals."""
    import numpy as np

    v0, v1, v2 = positions[triangles[:, 0]], positions[triangles[:, 1]], positions[triangles[:, 2]]
    face = np.cross(v1 - v0, v2 - v0)
    normals = np.zeros_like(positions)
    for corner in range(3):
        np.add.at(normals, triangles[:, corner], face)
    return normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)


def build(out_path: Path = PACK) -> Path:
    determinism.enter(__file__)
    mesh = read_mesh()
    fitted = dict(mesh, positions=fit_positions_to_old_hoxton(mesh["positions"]))
    v1.build_arivus_hoxton_mod(
        v1.ensure_suit_reference(v1.EXTRACT_DIR / "suit_extract"),
        [out_path],
        parts=scene_parts(fitted),
        prefix=PREFIX,
        # the scene already carries the D79 skirt
        close_neck=False,
    )
    return out_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="rebuild into memory and compare with the tracked bytes, writing nothing")
    args = ap.parse_args(argv)
    if not args.check:
        build()
        return 0
    # `--check` writes nothing: the rebuild goes to a temporary directory, so the tracked
    # zip, its sidecar and their modification times are exactly as they were. It used to
    # call `build()` and overwrite dist/ with the rebuild it was only supposed to compare.
    before = PACK.read_bytes()
    with tempfile.TemporaryDirectory(prefix="arivus_v2_check_") as td:
        after = build(Path(td) / PACK.name).read_bytes()
    if before != after:
        print(f"{PACK.name}: rebuilt bytes differ from the tracked ones")
        return 1
    print(f"{PACK.name}: rebuild reproduced the tracked bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
