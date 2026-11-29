"""SMD read/write: the Blender hand-off, and the rig it must not lose.

The reason this file exists is a gap: the repo reads MDL/VVD/VTX/VTF/VPK/GMA but
wrote none of them, and Blender (Crowbar, Blender Source Tools, SourceIO) reads
**SMD**. A wrong SMD is worse than no SMD — Blender will happily import a rig with
zeroed bind-pose rotations and it will look almost right — so the tests are
weighted towards the two things that silently destroy a skeleton:

* bind-pose rotation (a ValveBiped pelvis is a 90° turn about X, not identity),
* weight links (SMD allows any number, `SkinVertex` carries three).

Plus the format's sharp edges: it has no index buffer (consecutive triples *are*
triangles, so vertices must be de-indexed on write) and no way to express "this is
an animation" other than a second `time` block, which a reference-mesh reader must
refuse rather than bake as a bind pose.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "pd2-las"))

import smd  # noqa: E402
from source_model import Bone, ModelData, SkinVertex, SubMesh  # noqa: E402
from vpk import VpkArchive  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
TPP = (
    "models/survivors/survivor_producer.mdl",
    "models/survivors/survivor_producer.vvd",
    "models/survivors/survivor_producer.dx90.vtx",
)


# ------------------------------------------------------------------- parsing

HAND_WRITTEN = """\
version 1
nodes
0 "root" -1
1 "child" 0
end
skeleton
time 0
0 0.000000 0.000000 0.000000 0.000000 0.000000 0.000000
1 1.000000 2.000000 3.000000 1.570796 0.000000 0.000000
end
triangles
mymat
0 0.0 0.0 0.0 0.0 0.0 1.0 0.0 0.0 1 0 1.0
0 1.0 0.0 0.0 0.0 0.0 1.0 1.0 0.0 2 0 0.25 1 0.75
0 0.0 1.0 0.0 0.0 0.0 1.0 0.0 1.0 1 0 1.0
end
"""


def test_parses_nodes_skeleton_and_weights():
    model = smd.parse_smd(HAND_WRITTEN)
    assert model.nodes == [("root", -1), ("child", 0)]
    assert model.skeleton[1][0] == 1
    assert model.skeleton[1][1] == (1.0, 2.0, 3.0)
    assert model.skeleton[1][2][0] == pytest.approx(math.pi / 2)
    (mesh,) = model.meshes
    assert mesh.material == "mymat"
    assert mesh.triangles == [(0, 1, 2)]
    assert mesh.vertices[1].links == ((0, 0.25), (1, 0.75))


def test_comments_and_crlf_are_tolerated():
    text = HAND_WRITTEN.replace("\n", "\r\n").replace("mymat", "mymat // body")
    (mesh,) = smd.parse_smd(text).meshes
    assert mesh.material == "mymat"


def test_an_animation_is_refused_not_baked():
    """Two `time` blocks is an animation; frame 0 is not a bind pose."""
    text = HAND_WRITTEN.replace("time 0\n", "time 0\n").replace(
        "end\ntriangles", "time 1\n0 0 0 0 0 0 0\nend\ntriangles"
    )
    with pytest.raises(smd.SmdError, match="animation"):
        smd.parse_smd(text)


def test_a_vertex_count_that_is_not_a_triangle_triple_is_refused():
    text = HAND_WRITTEN.replace(
        "0 0.0 1.0 0.0 0.0 0.0 1.0 0.0 1.0 1 0 1.0\n", ""
    )
    with pytest.raises(smd.SmdError, match="not a multiple of 3"):
        smd.parse_smd(text)


def test_the_optional_link_count_field_is_skipped():
    """Source writes `<links> id w …`; a naive reader shifts every later field."""
    text = HAND_WRITTEN.replace("2 0 0.25 1 0.75", "2 0 0.250000 1 0.750000")
    (mesh,) = smd.parse_smd(text).meshes
    assert mesh.vertices[1].links == ((0, 0.25), (1, 0.75))
    assert mesh.vertices[1].uv == (1.0, 0.0)


def test_single_vertex_triangle_line_is_an_error():
    text = HAND_WRITTEN.replace("0 0.0 0.0 0.0 0.0 0.0 1.0 0.0 0.0 1 0 1.0",
                                "0 0.0 0.0 0.0")
    with pytest.raises(smd.SmdError):
        smd.parse_smd(text)


# ------------------------------------------------------------------- writing

def test_written_smd_parses_back_identically():
    model = smd.parse_smd(HAND_WRITTEN)
    again = smd.parse_smd(smd.write_smd(model))
    assert again.nodes == model.nodes
    assert again.skeleton == model.skeleton
    assert again.meshes[0].vertices[1].links == model.meshes[0].vertices[1].links


# ------------------------------------------------------- skeleton round-trip

def test_identity_quaternion_is_zero_angles():
    assert smd.quat_to_euler((0.0, 0.0, 0.0, 1.0)) == (0.0, 0.0, 0.0)
    assert smd._euler_to_quat((0.0, 0.0, 0.0)) == (0.0, 0.0, 0.0, 1.0)


def test_a_quarter_turn_about_x_is_pitch_not_yaw():
    q = (math.sin(math.pi / 4), 0.0, 0.0, math.cos(math.pi / 4))
    pitch, yaw, roll = smd.quat_to_euler(q)
    assert pitch == pytest.approx(math.pi / 2)
    assert yaw == pytest.approx(0.0) and roll == pytest.approx(0.0)


def test_yaw_and_roll_land_in_the_right_fields():
    for axis, index in ((1, 1), (2, 2)):  # Y -> yaw, Z -> roll
        q = [0.0, 0.0, 0.0, 1.0]
        q[axis] = math.sin(0.3 / 2)
        q[3] = math.cos(0.3 / 2)
        angles = smd.quat_to_euler(tuple(q))
        assert angles[index] == pytest.approx(0.3)
        assert [a for i, a in enumerate(angles) if i != index] == pytest.approx([0.0, 0.0])


