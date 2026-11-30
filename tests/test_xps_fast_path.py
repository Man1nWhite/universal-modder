"""The vectorized fixed-weight XPS decode is bit-identical to the per-vertex loop.

`xps.read_bytes` decodes Geralt's v2.15 layout (a skeleton, four weights, no
per-vertex count, no tangents) in one structured `np.frombuffer` instead of a
Python loop. These tests build a small synthetic file in that layout and parse it
both ways — the real fast path, and the same file relabelled v3.15 so the loop
path reads the identical fixed-weight bytes — and require every array to match
exactly, including the NaN/zero-normal repair. A stride or field-order mistake in
the structured dtype fails here rather than only in a pack nobody rebuilt.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools" / "pd2-las"))

import xps  # noqa: E402


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _string(s: str) -> bytes:
    raw = s.encode("utf-8")
    return _varint(len(raw)) + raw


def _xps_bytes(major: int, minor: int, positions, normals, colors, uv, indices, weights, tris) -> bytes:
    """One mesh, one UV layer, one texture, four fixed weights per vertex."""
    n = len(positions)
    out = bytearray()
    out += struct.pack("<I", xps.MAGIC)
    out += struct.pack("<HH", major, minor)
    out += _string("synthetic")
    out += struct.pack("<I", 0)                     # unknown_count settings dwords
    out += _string("") + _string("") + _string("")  # the three header strings
    out += struct.pack("<I", 1)                     # bone_count
    out += _string("root") + struct.pack("<h", -1) + struct.pack("<3f", 0.0, 0.0, 0.0)
    out += struct.pack("<I", 1)                     # mesh_count
    out += _string("0_test_0.1_1_1")
    out += struct.pack("<II", 1, 1)                 # uv_layers, texture_count
    out += _string("test_d01.png") + struct.pack("<I", 0)
    out += struct.pack("<I", n)                     # vertex_count
    for i in range(n):
        out += struct.pack("<3f", *positions[i])
        out += struct.pack("<3f", *normals[i])
        out += struct.pack("<4B", *colors[i])
        out += struct.pack("<2f", *uv[i])
        if major >= 3:
            out += struct.pack("<H", xps.FIXED_WEIGHT_COUNT)  # per-vertex count (same 4 weights)
        out += struct.pack("<4H", *indices[i])
        out += struct.pack("<4f", *weights[i])
    out += struct.pack("<I", len(tris))             # face_count
    for tri in tris:
        out += struct.pack("<3I", *tri)
    return bytes(out)


def _arrays(model: xps.XpsModel) -> dict:
    m = model.meshes[0]
    return {"positions": m.positions, "normals": m.normals, "colors": m.colors, "uv": m.uv,
            "bone_index": m.bone_index, "bone_weight": m.bone_weight,
            "weight_count": m.weight_count, "triangles": m.triangles}


def test_fixed_weight_fast_path_matches_the_loop_bit_for_bit():
    # six vertices: a NaN normal, a zero normal, and four ordinary ones, so the repair
    # order (NaN -> vertex direction, then zero -> up) is exercised on both paths
    positions = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
                 (0.0, 0.0, 1.0), (2.0, 2.0, 2.0), (-1.0, 3.0, 0.5)]
    normals = [(float("nan"), float("nan"), float("nan")), (0.0, 0.0, 0.0),
               (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.5, 0.5, 0.0)]
    colors = [(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255),
              (255, 255, 0, 255), (0, 255, 255, 255), (255, 0, 255, 255)]
    uv = [(0.1, 0.2), (0.3, 0.4), (0.5, 0.6), (0.7, 0.8), (0.9, 0.1), (0.2, 0.3)]
    indices = [(0, 0, 0, 0)] * 6
    weights = [(1.0, 0.0, 0.0, 0.0)] * 6
    tris = [(0, 1, 2), (1, 2, 3), (2, 3, 4), (3, 4, 5)]

    fast = xps.read_bytes(_xps_bytes(2, 15, positions, normals, colors, uv, indices, weights, tris))
    loop = xps.read_bytes(_xps_bytes(3, 15, positions, normals, colors, uv, indices, weights, tris))

    assert fast.version == (2, 15) and loop.version == (3, 15)
    fa, la = _arrays(fast), _arrays(loop)
    for key in fa:
        assert fa[key].dtype == la[key].dtype, key
        assert fa[key].shape == la[key].shape, key
        # NaNs were repaired on both paths, so a plain array_equal is exact
        assert np.array_equal(fa[key], la[key]), f"{key} differs between fast path and loop"
    # the repair actually ran: no NaN survives, and the zero normal became straight up
    assert np.isfinite(fa["normals"]).all()
    assert np.array_equal(fa["normals"][1], (0.0, 1.0, 0.0))
    assert (fa["weight_count"] == xps.FIXED_WEIGHT_COUNT).all()


def test_real_geralt_scene_parses_with_finite_normals_and_four_weights():
    # the shipped v2.15 source goes through the fast path; its hair carries NaN normals
    import xps_head_plans as plans
    model = plans.GERALT_ARMOR.scene_object().model
    assert model.version == (2, 15)
    for mesh in model.meshes:
        assert np.isfinite(mesh.normals).all(), mesh.name
        assert (mesh.weight_count == xps.FIXED_WEIGHT_COUNT).all(), mesh.name
        assert mesh.bone_index.shape[1] == xps.FIXED_WEIGHT_COUNT, mesh.name
