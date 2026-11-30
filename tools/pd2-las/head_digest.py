#!/usr/bin/env python3
"""A head scene in Blender, as a tracked digest the pure-Python builders read.

    python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_v2_from_blend.py
        # writes references/miranda_v2/head.json

Blender is not a build dependency (D5): the pinned `.venv` cannot carry `bpy`, whose
wheels pin their own NumPy. So a `.blend` is read *once*, by a script, into this small
document — quantised integers in a fixed order — and the pack builders stay stdlib,
NumPy and Pillow. The two readers (`arivus_v2_from_blend.py`, `miranda_v2_from_blend.py`)
and the builders that consume them share this module so the units, the rounding and the
document shape are written once: a digest the reader writes is one the builder reads, or
`read` says why not.

What is stored, and why exactly this:

* **positions**, one per vertex, in Diesel centimetres (Z up, Y forward) times 100,000 —
  0.1 µm per step. The scene carries the head at the pack's own place and orientation, so
  the only conversion is metres → centimetres (Blender exports to glTF y-up; the `.blend`
  does not).
* **uv**, one per vertex, as the scene stores it, times 1,000,000. That is already this
  repository's `uv0`: the Diesel convention (v = 1 at the top row of the image) is what
  the pack writes, and pairing the scene's corners with a shipped head's by UV matches
  every one of them to 1e-8 with no flip.
* **normals**, one per vertex, times 1,000,000 (a unit vector, so 0.06 µm per step). A
  scene whose hair is cutout cards has per-corner normals; the first corner of a vertex
  is the one stored, which is the per-vertex normal the shipped head carries.
* **triangles** in the scene's polygon order, and **triangle_material**: the index into
  `materials` (`mtr_head` = 0, `mtr_hair` = 1 for the Miranda scene), so a builder splits
  the opaque head from the masked cards without re-deriving it from UVs.

`read` verifies the source file's sha256, so a digest cannot drift from the scene it
names: change the scene and the build stops until the reader runs again (the message
names the command).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import NamedTuple

FORMAT = "um-head-digest/1"
#: integers, not floats: 1e-5 cm is 0.1 µm, 1e-6 of a UV unit is 1/512 of a texel on the
#: 2048 atlas, and 1e-6 of a unit normal is 0.06 µm. All far below what a game or a render
#: can show, and each is written as an integer so the file carries no float formatting.
POSITION_UNITS_PER_CM = 100_000
UV_UNITS = 1_000_000
NORMAL_UNITS = 1_000_000


class HeadDigest(NamedTuple):
    """A read digest: the document itself and its arrays, already in centimetres."""

    document: dict
    positions: object      # (n, 3) float64, cm
    uv: object             # (n, 2) float64, Diesel uv0
    normals: object        # (n, 3) float64, unit
    triangles: object      # (t, 3) int32
    triangle_material: object  # (t,) int32, index into document["materials"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def quantise(values, units: int):
    """Rounded integers for a float array: the one rounding the reader and the builder share."""
    import numpy as np

    return np.rint(np.asarray(values, dtype=np.float64) * units).astype(np.int64)


def write(
    path: Path,
    *,
    source: dict,
    materials: list[str],
    positions,
    uv,
    normals,
    triangles,
    triangle_material,
) -> Path:
    """Write the digest, quantised and in a fixed key order, so two runs are byte-identical.

    ``source`` names the scene the arrays came from — at least ``path`` and ``sha256``,
    which `read` checks; the readers add the Blender version, object and armature.
    """
    import numpy as np

    positions = np.asarray(positions, dtype=np.float64).reshape(-1, 3)
    uv = np.asarray(uv, dtype=np.float64).reshape(-1, 2)
    normals = np.asarray(normals, dtype=np.float64).reshape(-1, 3)
    triangles = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
    triangle_material = np.asarray(triangle_material, dtype=np.int64).reshape(-1)
    if len(triangles) != len(triangle_material):
        raise ValueError(f"{path}: {len(triangles)} triangles and {len(triangle_material)} "
                         "material indices")
    if len(positions) != len(uv) or len(positions) != len(normals):
        raise ValueError(f"{path}: {len(positions)} positions, {len(uv)} uv, {len(normals)} normals")
    if triangles.size and (triangles.min() < 0 or triangles.max() >= len(positions)):
        raise ValueError(f"{path}: a triangle indexes outside the {len(positions)} vertices")
    counts = {int(material): int((triangle_material == material).sum())
              for material in range(len(materials))}
    document = {
        "format": FORMAT,
        "source": dict(source),
        "space": {
            "position_units_per_cm": POSITION_UNITS_PER_CM,
            "uv_units": UV_UNITS,
            "normal_units": NORMAL_UNITS,
            "up": "z",
            "forward": "y",
        },
        "materials": list(materials),
        "counts": {
            "vertices": int(len(positions)),
            "triangles": int(len(triangles)),
            "triangles_per_material": counts,
        },
        "positions": quantise(positions, POSITION_UNITS_PER_CM).ravel().tolist(),
        "uv": quantise(uv, UV_UNITS).ravel().tolist(),
        "normals": quantise(normals, NORMAL_UNITS).ravel().tolist(),
        "triangles": triangles.ravel().tolist(),
        "triangle_material": triangle_material.tolist(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, separators=(",", ":")) + "\n", encoding="utf-8")
    return path


def read(path: Path, *, verify_source: bool = True) -> HeadDigest:
    """The digest's arrays, after checking that it still describes the scene it names."""
    import numpy as np

    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("format") != FORMAT:
        raise SystemExit(f"{path}: format {document.get('format')!r}, expected {FORMAT!r}")
    space = document.get("space", {})
    if space.get("position_units_per_cm") != POSITION_UNITS_PER_CM:
        raise SystemExit(f"{path}: positions are not in 1e-5 cm")
    if space.get("uv_units") != UV_UNITS or space.get("normal_units") != NORMAL_UNITS:
        raise SystemExit(f"{path}: uv or normal units are not the reader's")
    counts = document["counts"]
    vertices, triangles = counts["vertices"], counts["triangles"]
    positions = np.asarray(document["positions"], np.int64).reshape(vertices, 3) / POSITION_UNITS_PER_CM
    uv = np.asarray(document["uv"], np.int64).reshape(vertices, 2) / UV_UNITS
    normals = np.asarray(document["normals"], np.int64).reshape(vertices, 3) / NORMAL_UNITS
    tris = np.asarray(document["triangles"], np.int64).reshape(triangles, 3).astype(np.int32)
    material = np.asarray(document["triangle_material"], np.int64).astype(np.int32)
    if len(material) != triangles:
        raise SystemExit(f"{path}: {len(material)} material indices for {triangles} triangles")
    if triangles and (tris.min() < 0 or tris.max() >= vertices):
        raise SystemExit(f"{path}: a triangle indexes outside the {vertices} vertices")
    if material.size and (material.min() < 0 or material.max() >= len(document["materials"])):
        raise SystemExit(f"{path}: a material index outside {document['materials']}")
    source = document.get("source", {})
    if verify_source:
        scene = Path(source.get("path", ""))
        if not scene.is_file():
            raise SystemExit(f"{path}: names {scene} as its scene, which is not there")
        actual = sha256_file(scene)
        if actual != source.get("sha256"):
            raise SystemExit(
                f"{path}: was read from {str(source.get('sha256'))[:16]}, but {scene} is now "
                f"{actual[:16]}: re-read it with {source.get('reader', 'the scene reader')}")
    return HeadDigest(document, positions, uv, normals, tris, material)
