"""Tests for the miranda -> 2B LAS skin authoring pipeline (build_models).

Unit tests cover the Procrustes fit, the winding rules and the atom plan. The
integration tests that ran the full L4D2 -> 2B authoring against the tracked
archive were removed on 2026-11-29 with that chain's inputs (the L4D2 archive and
the 2B templates); the pure machinery stays.
"""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "pd2-las"))

import build_models as bm  # noqa: E402
import diesel_model as dm  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- unit: fit


def _apply(m, p):
    x, y, z = p
    return (
        x * m[0] + y * m[4] + z * m[8] + m[12],
        x * m[1] + y * m[5] + z * m[9] + m[13],
        x * m[2] + y * m[6] + z * m[10] + m[14],
    )


def test_umeyama_recovers_similarity():
    # known similarity: yaw 37 deg, scale 2.5, translation (4, -1, 7)
    a = math.radians(37.0)
    c, s = math.cos(a), math.sin(a)
    scale = 2.5
    t = (4.0, -1.0, 7.0)
    colR = (c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0)  # column-major yaw about z

    def fwd(p):
        x, y, z = p
        rx = colR[0] * x + colR[3] * y + colR[6] * z
        ry = colR[1] * x + colR[4] * y + colR[7] * z
        rz = colR[2] * x + colR[5] * y + colR[8] * z
        return (scale * rx + t[0], scale * ry + t[1], scale * rz + t[2])

    src = [(i * 1.3, (i * -0.7) % 3.1, i * 0.9) for i in range(8)]
    tgt = [fwd(p) for p in src]
    m = bm._umeyama_fit(src, tgt, [1.0] * len(src))
    for p, q in zip(src, tgt):
        got = _apply(m, p)
        for a_, b_ in zip(got, q):
            assert abs(a_ - b_) < 1e-6


def test_umeyama_scale_clamped():
    src = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    tgt = [(0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (0.0, 100.0, 0.0)]
    m = bm._umeyama_fit(src, tgt, [1.0] * 3)
    sc = (m[0] ** 2 + m[1] ** 2 + m[2] ** 2) ** 0.5
    assert sc <= bm.FIT_SCALE_CLAMP[1] + 1e-9


def test_render_textured_sampler_orientation(tmp_path):
    """The UV probe's sampler: (u, v) -> (u*(w-1), v*(h-1)), nearest texel.

    An 8x8 gradient (r grows with u, g grows with v) sampled through a
    triangle with known corner uvs locks both the mapping and the flip
    orientation used to compare our UVs with the 2B reference (uv_check.py).
    """
    import preview

    class Tex:
        size = (8, 8)

        def getpixel(self, xy):
            i, j = xy
            return (i * 28, j * 28, 40)

    # triangle in the z=0 plane: uv (0,0) at world origin, u along +x, v along +y
    verts = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    uvs = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    out = tmp_path / "t.png"
    preview.render_textured(verts, [(0, 1, 2)], uvs, Tex(), out, view="top", size=64)
    from PIL import Image

    im = Image.open(out)
    w, h = im.size

    def px(fx, fy):
        return im.getpixel((int(w * fx), int(h * fy)))[:3]

    bl = px(0.32, 0.68)   # near uv (0,0): both channels low
    br = px(0.68, 0.68)   # near uv (1,0): r high
    tl = px(0.32, 0.32)   # near uv (0,1): g high
    assert br[0] > bl[0] + 100, (bl, br)      # u axis -> r channel
    assert tl[1] > bl[1] + 100, (bl, tl)      # v axis -> g channel
    assert bl[0] < 80 and bl[1] < 80, bl      # corner (0,0) stays dark


# ------------------------------------------------------- the winding guard


def _tetra():
    """A tetrahedron, corner-split: each face's three vertices carry its outward normal."""
    import numpy as np

    corners = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    tris = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]], dtype=np.int64)
    verts, faces, normals = [], [], []
    for tri in tris:
        a, b, c = corners[tri]
        n = np.cross(b - a, c - a)
        n /= np.linalg.norm(n)
        base = len(verts)
        verts.extend((a, b, c))
        normals.extend((n, n, n))
        faces.append((base, base + 1, base + 2))
    return np.array(verts), np.array(faces), np.array(normals)


def test_winding_agreement_accepts_an_outward_mesh():
    verts, faces, normals = _tetra()
    assert bm.winding_agreement(verts, faces, normals) == 1.0


def test_winding_agreement_catches_reversed_winding():
    """Swapping two corners inside-out is exactly the failure this guards."""
    verts, faces, normals = _tetra()
    flipped = faces[:, [0, 2, 1]]
    assert bm.winding_agreement(verts, flipped, normals) == 0.0


def test_winding_agreement_catches_reversed_normals():
    verts, faces, normals = _tetra()
    assert bm.winding_agreement(verts, faces, -normals) == 0.0


def test_winding_agreement_is_vacuous_without_faces():
    import numpy as np

    assert bm.winding_agreement(np.zeros((3, 3)), np.zeros((0, 3), int),
                                np.zeros((3, 3))) == 1.0


# ---------------------------------------------------------------- unit: render atoms

def test_group_atom_plan_carries_the_vertex_and_the_index_offset_of_each_slice():
    """An atom that has the vertex offset of its slice and not the index offset draws another part
    of the mesh: the hands grafted onto the cancelled outfit were in the file and nothing drew them."""
    g = bm.Group(name="body")
    g.verts = [(0.0, 0.0, 100.0)] * 9
    g.faces = [(0, 1, 2), (0, 1, 2), (3, 4, 5), (6, 7, 8)]
    # (source material, first vertex, first index, triangles, vertices)
    g.slices = [("body", 0, 0, 2, 3), ("hands", 3, 6, 1, 3), ("hands", 6, 9, 1, 3)]
    g.mat_slots = ["mtr_body", "mtr_hands", "mtr_hands"]

    atoms = bm.group_atom_plan(g, sorted(set(g.mat_slots)))

    assert [a["base_index"] for a in atoms] == [0, 6, 9]
    assert [a["base_vertex"] for a in atoms] == [0, 3, 6]
    assert [a["tri_count"] for a in atoms] == [2, 1, 1]
    assert [a["material_id"] for a in atoms] == [0, 1, 1]
    geo = {"verts": g.verts}
    topo = {"indices": [i for face in g.faces for i in face]}
    assert bm.atom_problems(geo, topo, atoms) == []


def test_atom_problems_catches_a_stale_index_offset():
    geo = {"verts": [(0.0, 0.0, 0.0)] * 6}
    topo = {"indices": [0, 1, 2, 3, 4, 5]}
    good = [{"base_vertex": 0, "slice_len": 3, "base_index": 0, "tri_count": 1},
            {"base_vertex": 3, "slice_len": 3, "base_index": 3, "tri_count": 1}]
    assert bm.atom_problems(geo, topo, good) == []
    stale = [dict(good[0]), {**good[1], "base_index": 0}]
    problems = bm.atom_problems(geo, topo, stale)
    assert any("not 1" in p or "draw" in p for p in problems), problems


def test_a_group_without_a_normal_for_every_vertex_is_refused():
    """Every group is written with a normal channel, one entry for each vertex: with another number of
    normals the geometry section is not as long as its header says. Until 2026-11-13 such a group got its
    tangent frames from a fallback and was written like that; nothing ever took that path."""
    g = bm.Group(name="sleeve")
    g.verts = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    g.uvs = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    g.faces = [(0, 1, 2)]
    g.weights = [[(0, 1.0)], [(0, 1.0)], [(0, 1.0)]]

    with pytest.raises(ValueError, match="'sleeve': 0 normals for 3 vertices"):
        bm.author_group_sections(g, None, list(range(6)))
