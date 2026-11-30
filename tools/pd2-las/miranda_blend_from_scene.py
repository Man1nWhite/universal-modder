#!/usr/bin/env python3
"""Read the owner's `references/characters/Miranda.blend` into the tracked mesh the pack builds from.

    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_blend_from_scene.py
        # writes references/miranda_blend/head.json
    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_blend_from_scene.py --check
        # fails while the tracked file is stale

`references/characters/Miranda.blend` is the owner's Blender scene of one head:
`g_head`, parented to an armature of four bones, material `mtr_head` (face,
eyes, neck, scalp) and `mtr_hair` (hair and lashes), with the two 2048² maps
packed in. It is the same head *and the same two atlases* the accepted
`Miranda_Custom_over_Hila` pack ships — the face/eyes/neck/scalp vertices agree
with that pack's `g_head` to 4.3 mm at their farthest and to <1 mm over 98% of
them, and the packed `npc_criminal_ecp_female_head_df`/`_nm` images are the
shipped atlas texel for texel — with the **hair and lashes re-sculpted** (every
hair vertex in the shipped 0.89 m-tall sheet moves by up to 5.5 cm). So the pack
this reader feeds is a sibling of that one, not a second source head.

Why a reader and not a build step: the build `.venv` cannot carry `bpy` (D5), so
the scene is read *once*, here, into a small tracked file — positions, UVs,
corner normals, triangles and vertex weights, quantised and written in a fixed
order, so two runs are byte-identical and the pack builder stays pure Python.

What is read, and why exactly this:

* the **evaluated** mesh, not the object's own coordinates. The armature carries
  the scene's rest pose: the object's local mesh sits at z 285..354 with a
  0.166 scale on it, and the armature-modified mesh is what lands at
  z 148.07..189.29 cm — the box the accepted `Miranda_Custom_over_Hila` pack's
  `g_head` has, agreeing with that pack's skin to 43 µm at its farthest over 98%
  of it and to under 2 mm everywhere (`tests/test_miranda_blend_pack.py` holds
  it). `matrix_world` is applied on top (identity here, but a file should not
  assume that).
* **positions** in Diesel's axes, times 100: the scene is already z-up, +y
  forward, centimetres (the same space the Arivus scene is in). Stored as
  integers in 1e-5 cm (0.1 µm), so the file carries no float formatting.
* **UVs** as the scene stores them, which is this repository's `uv0` (Blender's
  V is bottom-up, like Diesel's; the shipped pack's own `uv0` agrees with them
  to 1e-8). Stored as integers in 1e-6.
* **corner normals**, one per loop, as the scene stores them: the sculpt was
  made against these, and the hair cards are the faces where a derived normal
  would fight the neighbours.
* **triangles** in Blender's polygon order and corner order (the scene's polygons
  are all triangles; a polygon of any other size stops the read rather than
  being fanned into something the scene did not say).
* **vertex weights** per vertex as `{group: weight}` with the group names the
  scene has, plus each group's own rest head/tail, so the pack's palette can be
  derived from the scene instead of from a number in a builder. Decomposed to a
  blend against the target's three head bones by the builder (`hair` cards are
  the only thing this head needs a rigid weight on: it is a head, not a body).

`--check` re-reads the `.blend` and compares, so the tracked file cannot drift
from the scene it claims to be. It needs `bpy`, which the build `.venv` does
not carry, so it runs through `tools/bootstrap_bpy.py` in a scratch environment
(the GL/X11 stubs that headless `bpy` needs are built there; see its docstring).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCENE = ROOT / "references" / "characters" / "Miranda.blend"
MEMBER = "Miranda.blend"
OBJECT = "g_head"
OUT = ROOT / "references" / "miranda_blend" / "head.json"

#: integers, not floats: 1e-5 cm is 0.1 µm, 1e-6 of a UV unit is 1/512 of a texel
#: on the 2048 atlas. Both are far below anything the game or a render can show.
POS_SCALE = 100_000
UV_SCALE = 1_000_000
NORMAL_SCALE = 1_000_000
WEIGHT_SCALE = 1_000_000

#: The two images the scene packs, and the material each hangs off. A scene that
#: packs something else is a different scene, not a re-save.
EXPECTED_IMAGES = {"mtr_head": "npc_criminal_ecp_female_head_df", "mtr_hair": "npc_criminal_ecp_female_head_nm"}


def scene_sha256() -> str:
    return hashlib.sha256(SCENE.read_bytes()).hexdigest()


def scene_version() -> dict:
    """The version Blender stamped on the file, read through the API it opened with.

    The scene is zstd-compressed, and a compressed `.blend` only carries its
    `BLENDER` header inside the compressed stream — Blender 5.1 writes a
    Huffman-coded first block, so the literal is not greppable and reading it
    without a decompressor would need a dependency this repository does not pin
    (`pins.txt` has no `zstandard`). `bpy.data.version` is the same three numbers
    read by the library that just opened the file, so the file is the source of
    the answer and nothing here has to parse it.
    """
    import bpy

    major, minor, patch = (int(v) for v in bpy.data.version)
    return {"major": major, "minor": minor, "patch": patch,
            "text": f"{major}.{minor}.{patch}", "read_by": bpy.app.version_string}


def _q(values, scale: int) -> list[int]:
    """Quantise an iterable of floats to integers, halving (not truncating) at a tie."""
    return [int(round(float(v) * scale)) for v in values]


def _read_by() -> str:
    import bpy

    return bpy.app.version_string


def read_scene() -> dict:
    """The evaluated `g_head` mesh, in Diesel space, from the scene."""
    import bpy
    import numpy as np

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    objects = [o for o in bpy.data.objects if o.type == "MESH" and o.name == OBJECT]
    if len(objects) != 1:
        raise SystemExit(f"{SCENE.name}: expected one mesh named {OBJECT!r}, found "
                         f"{[o.name for o in bpy.data.objects if o.type == 'MESH']}")
    obj = objects[0]

    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    count = len(mesh.vertices)
    co = np.zeros(count * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    # the object's own placement on top of the mesh (identity here)
    world = np.array(obj.matrix_world, dtype=np.float64)
    co = co @ world[:3, :3].T + world[:3, 3]
    positions = co * 100.0

    # one UV per loop, and Blender stores a polygon's loops consecutively
    uv = np.zeros(len(mesh.loops) * 2)
    mesh.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)

    normals = np.zeros(len(mesh.loops) * 3)
    mesh.loops.foreach_get("normal", normals)
    normals = normals.reshape(-1, 3)

    if any(len(poly.vertices) != 3 for poly in mesh.polygons):
        raise SystemExit(f"{SCENE.name}: {OBJECT} has a polygon that is not a triangle")
    loop_start = np.zeros(len(mesh.polygons), dtype=np.int64)
    mesh.polygons.foreach_get("loop_start", loop_start)
    corner = np.asarray([[loop_start[i], loop_start[i] + 1, loop_start[i] + 2]
                         for i in range(len(mesh.polygons))], dtype=np.int64)
    # the loops of each triangle are consecutive, so the corner normals and UVs
    # of triangle i are entries 3i..3i+2 — check it rather than assume it
    loop_vertex = np.zeros(len(mesh.loops), dtype=np.int64)
    mesh.loops.foreach_get("vertex_index", loop_vertex)
    poly_vertices = np.concatenate([np.asarray(p.vertices) for p in mesh.polygons])
    if not np.array_equal(loop_vertex[corner.ravel()], poly_vertices):
        raise SystemExit(f"{SCENE.name}: {OBJECT}'s loops are not stored per polygon")
    # the digest indexes vertices, like every other digest here; the scene indexes
    # loops, so the corners are translated through the loop table once, here
    triangles = loop_vertex[corner]
    if triangles.max() >= count:
        raise SystemExit(f"{SCENE.name}: a triangle indexes vertex {triangles.max()} of {count}")

    groups = [g.name for g in obj.vertex_groups]
    weights = [dict() for _ in range(count)]
    for vertex in mesh.vertices:
        for element in vertex.groups:
            value = int(round(float(element.weight) * WEIGHT_SCALE))
            if value:
                weights[vertex.index][groups[element.group]] = value
    bones = {}
    for armature in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        for bone in armature.data.bones:
            if bone.name in groups:
                bones[bone.name] = {
                    "head_cm": _q(bone.head_local, POS_SCALE),
                    "tail_cm": _q(bone.tail_local, POS_SCALE),
                }
    evaluated.to_mesh_clear()

    images = []
    for name in sorted(image.name for image in bpy.data.images):
        image = bpy.data.images[name]
        if image.packed_file is None:
            continue
        kind = "df" if name.endswith("_df") else "nm" if name.endswith("_nm") else "other"
        images.append({
            "image": name,
            "kind": kind,
            "width": int(image.size[0]),
            "height": int(image.size[1]),
            "colorspace": image.colorspace_settings.name,
            "sha256": hashlib.sha256(image.packed_file.data).hexdigest(),
        })

    return {
        "positions": positions,
        "uv": uv,
        "corner_normals": normals,
        "triangles": triangles,
        "loop_vertex": loop_vertex,
        "weights": weights,
        "groups": groups,
        "bones": bones,
        "images": images,
        "materials": [m.name for m in bpy.data.materials],
        "version": scene_version(),
    }


def document(read: dict) -> dict:
    """The tracked digest: integers in a fixed order, no float formatting anywhere."""
    import numpy as np

    positions = read["positions"]
    return {
        "what": (
            "Miranda's g_head from the owner's Blender scene, in Diesel space, as the "
            "Miranda_Blend_over_Hila pack is built from"
        ),
        "generated_by": "tools/pd2-las/miranda_blend_from_scene.py",
        "source": {
            "archive": str(SCENE.relative_to(ROOT)),
            "archive_sha256": scene_sha256(),
            "scene_version": read["version"],
            "read_by": _read_by(),
            "object": OBJECT,
        },
        "units": {
            "positions": "integer, 1e-5 of a Diesel centimetre, z up and +y forward, feet at z=0",
            "positions_convention": "the scene is already z-up centimetres; only the scale is applied",
            "uv": "integer, 1e-6 of a UV unit, one per triangle corner, in triangle order, in the pack's uv0 convention (no flip)",
            "corner_normals": "integer, 1e-6 of a unit vector, one per triangle corner, in triangle order",
            "vertex_weights": "integer, 1e-6 of a weight, keyed by the scene's own vertex-group name",
        },
        "counts": {
            "vertices": int(len(positions)),
            "triangles": int(len(read["triangles"])),
            "loops": int(len(read["loop_vertex"])),
        },
        "bbox_cm": [_q(positions.min(axis=0), POS_SCALE), _q(positions.max(axis=0), POS_SCALE)],
        "images": read["images"],
        "materials": read["materials"],
        "bones": read["bones"],
        "groups": read["groups"],
        "weights": [
            {name: value for name, value in sorted(row.items())} for row in read["weights"]
        ],
        "uv": [[_q(corner, UV_SCALE) for corner in triangle]
               for triangle in np.asarray(read["uv"]).reshape(-1, 3, 2)],
        "corner_normals": [[_q(corner, NORMAL_SCALE) for corner in triangle]
                           for triangle in np.asarray(read["corner_normals"]).reshape(-1, 3, 3)],
        "positions": [_q(row, POS_SCALE) for row in positions],
        "triangles": [[int(v) for v in tri] for tri in read["triangles"]],
    }


def serialise(doc: dict) -> str:
    """The digest as JSON, with one line per array row so a diff of it is a diff of geometry."""
    arrays = ("positions", "uv", "corner_normals", "triangles", "weights")
    head = {key: value for key, value in doc.items() if key not in arrays}
    text = json.dumps(head, indent=1, sort_keys=True)
    body = text[:-2].rstrip()                      # drop the closing brace of the header object
    parts = [body + ",\n"]
    for key in arrays:
        parts.append(f' "{key}": [\n')
        rows = doc[key]
        parts.append(",\n".join("  " + json.dumps(row, separators=(",", ":")) for row in rows))
        parts.append("\n ]" + ("," if key != arrays[-1] else "") + "\n")
    parts.append("}\n")
    return "".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare and write nothing")
    args = parser.parse_args()

    read = read_scene()
    expect = EXPECTED_IMAGES
    kinds = {image["kind"]: image["image"] for image in read["images"]}
    if kinds.get("df") != expect["mtr_head"] or kinds.get("nm") != expect["mtr_hair"]:
        raise SystemExit(f"{SCENE.name}: expected the two pads {expect}, packed {read['images']}")

    text = serialise(document(read))
    if args.check:
        if not OUT.is_file():
            raise SystemExit(f"{OUT.relative_to(ROOT)} is missing; run this without --check")
        if OUT.read_text() != text:
            raise SystemExit(f"{OUT.relative_to(ROOT)} is stale: the scene reads differently "
                             f"now; re-read it with {Path(__file__).name}")
        print(f"{OUT.relative_to(ROOT)} matches {SCENE.name}")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(read['positions']):,} vertices, "
          f"{len(read['triangles']):,} triangles")


if __name__ == "__main__":
    main()
