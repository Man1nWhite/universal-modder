#!/usr/bin/env python3
"""Read the owner's Miranda Blender scene into the tracked digest the v2 head pack builds from.

    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_v2_from_blend.py
        # writes references/miranda_v2/head.json
    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_v2_from_blend.py --check
        # fails while the tracked digest is stale

`references/characters/Miranda.blend` is a Blender scene of the `Miranda_Custom_over_Hila`
head: one mesh object `g_head` in the two materials the pack draws (`mtr_head` opaque,
`mtr_hair` cutout), an armature of four PD2 bone sections, and the pack's own 2048² atlas
packed in beside it. It is read *once*, here, into `references/miranda_v2/head.json`
through `head_digest.py` (Blender is not a build dependency, D5), so
`tools/build_miranda_v2_mod.py` stays pure Python.

What the scene is, measured against the two things it could have been:

* **The head is the accepted XPS head.** `mtr_head` is 10,275 vertices and 19,496 triangles,
  the same counts as `Miranda_Custom_over_Hila.zip`'s atom 0, and its vertices sit within
  0.004 cm of them with identical UVs — float noise, not an edit. The 23,350-vertex whole is
  the XPS plan's merged mesh (`xps_head_plans.MIRANDA_CUSTOM`), so this scene is that head
  re-opened in Blender rather than a second sculpt of it.
* **The hair is the edit.** The 13,075 hair vertices run ±17.30 cm across and down to
  z 148.07 cm, against the XPS source's ±15.11 and 147.45: below the jaw the cards are
  pushed out along the radius by 2.8–3.6 cm (and lifted 1.2–2.5 cm), tapering to 0.1 cm at
  the crown. That is the opposite of what the XPS builder does to them
  (`break_hair_at_collar` pulls the long locks in to a 7 cm radius so they hang inside
  Hila's coat); the scene drapes them over the shoulders instead.
* **The art is the accepted art.** The packed diffuse is byte-identical to
  `dist/Miranda/Miranda_Custom_over_Hila.zip`'s `_head_df` (every texel, alpha included),
  which is how the scene says it was made from the D118 build. The pack builder therefore
  keeps the XPS plan's atlas (D114/D118 card art, the same bytes) and takes only geometry
  from here.

Why a script and not a build step, and why a digest at all: the pinned `.venv` cannot carry
`bpy` (Blender's wheels pin their own NumPy), so the scene is read here and the pack is
built from integers. The blend is saved by Blender **5.1** (`BLENDER17-01v0501`, zstd), and
`config-blender` in this repository is 5.0.1, which reads it with a "written by newer
Blender binary" warning and no loss on this scene (positions, UVs, normals, materials and
packed images all come back). `bootstrap_bpy.py` supplies the GL/X11 stubs a headless
`bpy` needs.

`--check` re-reads the scene and compares it with the tracked digest, so the digest cannot
drift from the file it names; it needs `bpy`, which the build `.venv` does not carry (D5) —
see the bootstrap docstring for the scratch environment that runs it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import head_digest  # noqa: E402

BLEND = ROOT / "references/characters/Miranda.blend"
OBJECT = "g_head"
OUT = ROOT / "references/miranda_v2/head.json"
#: the scene's material slots, in the order the triangles index them
MATERIALS = ("mtr_head", "mtr_hair")


def read_scene() -> dict:
    """The evaluated `g_head` mesh, in Diesel centimetres, plus the attributes the digest wants."""
    import bpy
    import numpy as np

    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    objects = [o for o in bpy.data.objects if o.type == "MESH" and o.name == OBJECT]
    if len(objects) != 1:
        raise SystemExit(f"{BLEND.name}: expected one mesh object named {OBJECT!r}, found "
                         f"{[o.name for o in bpy.data.objects if o.type == 'MESH']}")
    obj = objects[0]
    slots = [slot.material.name if slot.material is not None else "" for slot in obj.material_slots]
    if tuple(slots) != MATERIALS:
        raise SystemExit(f"{BLEND.name}: {OBJECT} has the material slots {slots}, "
                         f"expected {list(MATERIALS)}")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        count = len(mesh.vertices)
        if not mesh.uv_layers:
            raise SystemExit(f"{BLEND.name}: {OBJECT} has no UV layer")
        corners = np.zeros(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", corners)
        totals = np.zeros(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("loop_total", totals)
        if (totals != 3).any():
            raise SystemExit(f"{BLEND.name}: {int((totals != 3).sum())} non-triangle polygons; "
                             "the digest stores triangles only")
        starts = np.zeros(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("loop_start", starts)
        triangles = corners[starts[:, None] + np.arange(3)].astype(np.int32)
        triangle_material = np.zeros(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("material_index", triangle_material)

        co = np.zeros(count * 3)
        mesh.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        world = np.array(evaluated.matrix_world)
        positions = (co @ world[:3, :3].T + world[:3, 3]) * 100.0          # metres -> cm

        loop_uv = np.zeros(len(mesh.loops) * 2)
        mesh.uv_layers[0].data.foreach_get("uv", loop_uv)
        loop_uv = loop_uv.reshape(-1, 2)
        loop_normal = np.zeros(len(mesh.loops) * 3)
        mesh.corner_normals.foreach_get("vector", loop_normal)
        loop_normal = loop_normal.reshape(-1, 3)

        # One attribute pair per vertex: its first corner. The scene splits a normal at 23
        # of its 23,350 vertices and a UV at none, and the shipped head the pack draws is the
        # per-vertex normal, so the first corner is what the digest carries.
        first = np.full(count, len(corners), np.int64)
        np.minimum.at(first, corners, np.arange(len(corners)))
        if (first >= len(corners)).any():
            raise SystemExit(f"{BLEND.name}: {int((first >= len(corners)).sum())} vertices with no loop")
        uv = loop_uv[first]
        normals = loop_normal[first]

        lengths = np.linalg.norm(normals, axis=1)
        if not np.isfinite(normals).all() or abs(lengths.min() - 1.0) > 1e-2 or abs(lengths.max() - 1.0) > 1e-2:
            raise SystemExit(f"{BLEND.name}: corner normals are not unit length "
                             f"({lengths.min():.4f}..{lengths.max():.4f})")
        if not np.isfinite(positions).all():
            raise SystemExit(f"{BLEND.name}: non-finite vertex positions")
        return {
            "positions": positions,
            "uv": uv,
            "normals": normals,
            "triangles": triangles,
            "triangle_material": triangle_material,
            "blender": ".".join(str(part) for part in tuple(bpy.data.version)[:2]),
        }
    finally:
        evaluated.to_mesh_clear()


def document_source(scene: dict) -> dict:
    return {
        "path": BLEND.relative_to(ROOT).as_posix(),
        "sha256": head_digest.sha256_file(BLEND),
        "blender": scene["blender"],
        "object": OBJECT,
        "armature": "Armature",
        "evaluated": True,
        "reader": "tools/pd2-las/miranda_v2_from_blend.py",
    }


def write_digest(scene: dict) -> Path:
    return head_digest.write(
        OUT,
        source=document_source(scene),
        materials=list(MATERIALS),
        positions=scene["positions"],
        uv=scene["uv"],
        normals=scene["normals"],
        triangles=scene["triangles"],
        triangle_material=scene["triangle_material"],
    )


def check() -> int:
    """Re-read the scene and compare it with the tracked digest, writing nothing."""
    import numpy as np

    if not OUT.is_file():
        raise SystemExit(f"{OUT.relative_to(ROOT)} is not there; run this script without --check")
    tracked = head_digest.read(OUT)
    scene = read_scene()
    fresh = {
        "positions": np.asarray(scene["positions"], np.float64),
        "uv": np.asarray(scene["uv"], np.float64),
        "normals": np.asarray(scene["normals"], np.float64),
        "triangles": np.asarray(scene["triangles"], np.int64),
        "triangle_material": np.asarray(scene["triangle_material"], np.int64),
    }
    problems = []
    if document_source(scene)["sha256"] != tracked.document["source"]["sha256"]:
        problems.append(f"the scene is now {document_source(scene)['sha256'][:16]}, the digest "
                        f"was read from {tracked.document['source']['sha256'][:16]}")
    # compare the document's own integers, not the cm/uv floats `read()` handed back
    steps = {"positions": head_digest.POSITION_UNITS_PER_CM, "uv": head_digest.UV_UNITS,
             "normals": head_digest.NORMAL_UNITS}
    stored = tracked.document
    for name, values in fresh.items():
        key = name
        if name in steps:
            values = np.rint(values * steps[name]).astype(np.int64)
            key = {"positions": "positions", "uv": "uv", "normals": "normals"}[name]
        values = values.astype(np.int64).ravel()
        recorded = np.asarray(stored[key], np.int64).ravel()
        if recorded.shape != values.shape:
            problems.append(f"{name}: {values.size} values in the scene, {recorded.size} in the digest")
        elif not np.array_equal(values, recorded):
            moved = np.abs(values - recorded).max()
            problems.append(f"{name}: differs from the digest (up to {int(moved)} quantisation steps)")
    if problems:
        print(f"{OUT.relative_to(ROOT)} is stale:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        print("re-read the scene: python tools/bootstrap_bpy.py -- "
              "tools/pd2-las/miranda_v2_from_blend.py", file=sys.stderr)
        return 1
    counts = tracked.document["counts"]
    print(f"{OUT.relative_to(ROOT)}: {counts['vertices']:,} vertices, {counts['triangles']:,} "
          f"triangles, {counts['triangles_per_material']} — current")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true",
                        help="re-read the scene and compare with the tracked digest, writing nothing")
    args = parser.parse_args(argv)
    if args.check:
        return check()
    scene = read_scene()
    path = write_digest(scene)
    document = head_digest.read(path).document
    counts = document["counts"]
    print(f"wrote {path.relative_to(ROOT)}: {counts['vertices']:,} vertices, "
          f"{counts['triangles']:,} triangles, {counts['triangles_per_material']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
