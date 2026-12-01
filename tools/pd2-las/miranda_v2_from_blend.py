#!/usr/bin/env python3
"""Read the owner's Miranda v2 Blender scene into the tracked mesh `build_miranda_v2_mod.py` builds from.

    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_v2_from_blend.py
        # writes references/miranda_v2/head_v2.json
    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_v2_from_blend.py --check
        # fails while the tracked file is stale

`references/characters/Miranda.blend` is the owner's Blender 5.1 scene of Miranda's
`g_head` (sculpted hair draped outward/backward over Hila's collar and shoulders, with
the D118 face/eye/lash/hair textures packed in). This script is the only thing that
reads it.

Why a script and not a build step: Blender is not a build dependency of this repository
(D5 — no external tool on the build path), and the pinned `.venv` cannot carry `bpy`.
So the scene is read *once*, here, into a tracked JSON digest (`references/miranda_v2/head_v2.json`):
quantised integer positions, per-vertex normals (averaged from the scene's corner normals
so welded seams stay welded), per-corner UVs, triangles, and per-triangle material indices
(0 = `mtr_head`, 1 = `mtr_hair`), so two runs are byte-identical and the pack builder
stays pure Python.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BLEND = ROOT / "references/characters/Miranda.blend"
OBJECT = "g_head"
OUT = ROOT / "references/miranda_v2/head_v2.json"

#: integers, not floats: 1e-5 cm is 0.1 µm, 1e-6 of a UV texel is 1/512 of a texel on
#: the 2048 atlas. Both are far below anything the game or a render can show.
POS_SCALE = 100_000
UV_SCALE = 1_000_000
NORMAL_SCALE = 1_000_000


def blend_sha256() -> str:
    return hashlib.sha256(BLEND.read_bytes()).hexdigest()


def read_scene() -> dict:
    """The evaluated mesh of ``OBJECT``, in Diesel space, from ``BLEND``."""
    import bpy
    import numpy as np

    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    obj = bpy.data.objects.get(OBJECT)
    if obj is None or obj.type != "MESH":
        raise SystemExit(f"{BLEND.name}: expected mesh object {OBJECT!r}, found "
                         f"{[(o.name, o.type) for o in bpy.data.objects]}")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        count = len(mesh.vertices)
        co = np.zeros(count * 3, dtype=np.float64)
        mesh.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        mw = np.asarray(evaluated.matrix_world, dtype=np.float64)
        co = co @ mw[:3, :3].T + mw[:3, 3]

        uv = np.zeros(len(mesh.loops) * 2, dtype=np.float64)
        mesh.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)

        corner_normals = np.zeros(len(mesh.corner_normals) * 3, dtype=np.float64)
        mesh.corner_normals.foreach_get("vector", corner_normals)
        corner_normals = corner_normals.reshape(-1, 3)

        polys = [tuple(int(i) for i in p.vertices) for p in mesh.polygons]
        materials = [int(p.material_index) for p in mesh.polygons]
        if any(len(p) != 3 for p in polys):
            raise SystemExit(f"{BLEND.name}: {OBJECT} is not all triangles")
        if any(m not in (0, 1) for m in materials):
            raise SystemExit(f"{BLEND.name}: unexpected material indices {sorted(set(materials))}")
        used = sorted({i for p in polys for i in p})
        if used != list(range(count)):
            raise SystemExit(f"{BLEND.name}: {count - len(used)} vertices are unused")
    finally:
        evaluated.to_mesh_clear()

    # Average corner normals per vertex so vertices remain welded at exact scene topology
    tris_arr = np.asarray(polys, dtype=np.int64)
    v_norms = np.zeros((count, 3), dtype=np.float64)
    np.add.at(v_norms, tris_arr.ravel(), corner_normals)
    n_len = np.linalg.norm(v_norms, axis=1, keepdims=True)
    v_norms = np.where(n_len > 1e-12, v_norms / np.maximum(n_len, 1e-12), np.array([0.0, 1.0, 0.0]))

    # Scene coordinates are already Diesel's axes in metres: +z up, +y forward.
    diesel = co * 100.0
    mat_names = [m.name if m else None for m in obj.data.materials]

    return {
        "blend_file": BLEND.name,
        "blender": bpy.data.version,
        "object": obj.name,
        "material_slots": mat_names,
        "vertices": count,
        "triangles": len(polys),
        "positions": np.rint(diesel * POS_SCALE).astype(np.int64),
        "normals": np.rint(v_norms * NORMAL_SCALE).astype(np.int64),
        "uvs": np.rint(uv * UV_SCALE).astype(np.int64).reshape(-1, 3, 2),
        "polys": polys,
        "materials": materials,
        "bbox_cm": [np.rint(diesel.min(axis=0) * POS_SCALE).astype(int).tolist(),
                    np.rint(diesel.max(axis=0) * POS_SCALE).astype(int).tolist()],
    }


def as_document(scene: dict) -> dict:
    """The tracked file: the mesh, plus what a reader needs to trust it."""
    return {
        "what": "Miranda head, v2: the g_head mesh of the owner's Blender scene "
                "(re-sculpted hair draped over Hila's collar/shoulders), in Diesel space",
        "generated_by": "tools/pd2-las/miranda_v2_from_blend.py",
        "source": {
            "blend": BLEND.relative_to(ROOT).as_posix(),
            "blend_sha256": blend_sha256(),
            "blender_that_read_it": ".".join(str(part) for part in scene["blender"]),
            "object": scene["object"],
            "material_slots": scene["material_slots"],
        },
        "units": {
            "positions": "integer, 1e-5 of a Diesel centimetre (z-up, y-forward)",
            "normals": "integer, 1e-6 of a unit vector, one per vertex",
            "uvs": "integer, 1e-6 of a UV unit, in the pack's own uv0 convention (no flip)",
            "bbox": "integer, 1e-5 of a centimetre",
        },
        "counts": {
            "vertices": scene["vertices"],
            "triangles": scene["triangles"],
            "atom0_triangles": sum(1 for m in scene["materials"] if m == 0),
            "atom1_triangles": sum(1 for m in scene["materials"] if m == 1),
        },
        "bbox_cm": scene["bbox_cm"],
        "uv": [[[int(a) for a in corner] for corner in scene["uvs"][i]]
               for i in range(len(scene["polys"]))],
        "positions": [[int(v) for v in row] for row in scene["positions"]],
        "normals": [[int(v) for v in row] for row in scene["normals"]],
        "triangles": [[int(a) for a in tri] for tri in scene["polys"]],
        "materials": [int(m) for m in scene["materials"]],
    }


def write(document: dict) -> bytes:
    """Fixed key order, one row per line: a diff of this file is a diff of the mesh."""
    lines = ["{"]
    for key, value in document.items():
        if key in ("positions", "normals", "triangles", "uv"):
            rows = json.dumps(value)[1:-1]
            rows = rows.replace("]], [[[", "]],\n[[[").replace("], [", "],\n[")
            lines.append(f' "{key}": [{rows}],')
        else:
            lines.append(f' "{key}": {json.dumps(value, sort_keys=True)},')
    lines[-1] = lines[-1].rstrip(",")
    lines.append("}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail while the tracked file is stale")
    args = ap.parse_args(argv)

    scene = read_scene()
    payload = write(as_document(scene))
    if args.check:
        if not OUT.is_file():
            raise SystemExit(f"{OUT.relative_to(ROOT).as_posix()} is missing; run "
                             "python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_v2_from_blend.py")
        tracked = OUT.read_bytes()
        if tracked != payload:
            raise SystemExit(f"{OUT.relative_to(ROOT).as_posix()} is stale: the scene now reads "
                             f"{len(payload)} bytes, the tracked file is {len(tracked)}")
        print(f"{OUT.relative_to(ROOT).as_posix()}: up to date")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(payload)
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {scene['vertices']} vertices, "
          f"{scene['triangles']} triangles, {len(payload)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
