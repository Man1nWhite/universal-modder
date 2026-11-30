"""`Miranda_Custom_over_Hila_GLB`: the shipped XPS head as glTF 2.0 interchange.

The pack exists for readers the game does not serve — Blender, three.js, a viewer — so the
thing that can go wrong is a file that loads but is not *this* head: a second export of the
XPS scene that drifted from the tracked pack, a skeleton-less mesh, UVs the wrong way up, an
atlas missing from the file. The tests below therefore compare the `.glb` against the pack it
is built from (`dist/Miranda/Miranda_Custom_over_Hila.zip`), vertex for vertex, instead of
asserting the numbers the builder prints.
"""
from __future__ import annotations

import json
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "pd2-las"))

import diesel_model as dm  # noqa: E402

PACK = REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila_GLB.zip"
SOURCE = REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila.zip"
FOLDER = "Miranda Custom over Hila (GLB)"
GLB = f"{FOLDER}/Miranda_Custom_over_Hila.glb"

#: the head the pack ships: 23,350 vertices over two atoms (head 58,488 indices, hair 121,056)
VERTICES = 23350
TRIANGLES = 59848


def _read() -> tuple[list[str], bytes, dict, bytes]:
    """The zip's members, the glb's three parts (header, JSON chunk, binary chunk)."""
    if not PACK.is_file():
        pytest.skip("Miranda_Custom_over_Hila_GLB.zip is not built; run make -sC tools/pd2-las glb")
    with zipfile.ZipFile(PACK) as zf:
        names = zf.namelist()
        glb = zf.read(GLB)
    magic, version, total = struct.unpack("<4sII", glb[:12])
    assert magic == b"glTF" and version == 2 and total == len(glb)
    json_len, json_type = struct.unpack("<I4s", glb[12:20])
    assert json_type == b"JSON"
    js = json.loads(glb[20:20 + json_len])
    bin_len, bin_type = struct.unpack("<I4s", glb[20 + json_len:28 + json_len])
    assert bin_type == b"BIN\x00"
    assert bin_len == js["buffers"][0]["byteLength"]
    return names, glb, js, glb[28 + json_len:28 + json_len + bin_len]


def _accessor(js: dict, binary: bytes, index: int) -> np.ndarray:
    acc = js["accessors"][index]
    view = js["bufferViews"][acc["bufferView"]]
    raw = binary[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]
    dtype = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[acc["componentType"]]
    width = {"VEC3": 3, "VEC2": 2, "VEC4": 4, "SCALAR": 1, "MAT4": 16}[acc["type"]]
    return np.frombuffer(raw, dtype).reshape(acc["count"], width)


def _source_head() -> dict:
    """`g_head`'s decoded geometry from the Diesel pack, the mesh the glb must reproduce."""
    if not SOURCE.is_file():
        pytest.skip("Miranda_Custom_over_Hila.zip is not built; run make -sC tools/pd2-las xps_heads")
    with zipfile.ZipFile(SOURCE) as zf:
        model = zf.read(next(n for n in zf.namelist()
                             if n.endswith(".model") and "menu" not in n))
    mf = dm.ModelFile.read(model)
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if md.get("name_hash") != dm.hash64("g_head"):
            continue
        pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
        geometry = dm.decode_geometry(mf.by_id(pg["geometry"]).payload)
        indices = dm.decode_topology(mf.by_id(pg["topology"]).payload)["indices"]
        return {"geometry": geometry, "indices": np.asarray(indices, np.uint32),
                "atoms": md["atoms"], "model": mf}
    raise AssertionError("the pack holds no g_head drawable")


def test_the_pack_is_one_glb_and_its_readme():
    names, _, _, _ = _read()
    assert sorted(names) == sorted([GLB, f"{FOLDER}/README.txt"])
    readme = zipfile.ZipFile(PACK).read(f"{FOLDER}/README.txt").decode("utf-8")
    assert "g_head" in readme and "glTF 2.0" in readme
    # it is an interchange file, not an installable mod: nothing of a mod_overrides pack is here
    assert not [n for n in names if n.endswith((".model", ".texture", ".object", ".lua",
                                                ".material_config", ".xml"))]


def test_the_glb_is_this_head_and_nothing_else():
    _, _, js, _ = _read()
    assert js["asset"]["version"] == "2.0"
    assert [mesh["name"] for mesh in js["meshes"]] == ["g_head"]
    assert [node["name"] for node in js["nodes"] if "mesh" in node] == ["g_head"]
    # two atoms: the head on mtr_head, the masked hair/lash cards on mtr_hair
    assert [primitive["material"] for primitive in js["meshes"][0]["primitives"]] == [0, 1]
    assert [material["name"] for material in js["materials"]] == ["mtr_head", "mtr_hair"]
    assert js["extras"]["pd2_model"].endswith("npc_criminal_ecp_female.model")
    assert "menu" not in js["extras"]["pd2_model"]


def test_the_masked_hair_keeps_the_packs_cutout():
    _, _, js, _ = _read()
    head, hair = js["materials"]
    assert "alphaMode" not in head                      # the head is opaque
    assert hair["alphaMode"] == "MASK"
    assert hair["alphaCutoff"] == pytest.approx(0.05)   # the pack's own alpha_ref
    assert "ALPHA_MASKED" in hair["extras"]["pd2_template"]


def test_both_atlas_tiles_are_embedded_at_full_size():
    _, _, js, binary = _read()
    assert len(js["images"]) == 2
    for image in js["images"]:
        view = js["bufferViews"][image["bufferView"]]
        png = binary[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", png[16:24])
        assert (width, height) == (2048, 2048), image["name"]
    # a self-contained file: every texture the materials name is one of those two images
    assert {texture["source"] for texture in js["textures"]} == {0, 1}


def test_the_head_is_skinned_to_the_packs_own_joints():
    _, _, js, binary = _read()
    assert len(js["skins"]) == 1
    skin = js["skins"][0]
    assert len(skin["joints"]) == 4                     # the Diesel bones g_head is weighted to
    for joint in skin["joints"]:
        assert "matrix" in js["nodes"][joint]           # flat: a Diesel .model has no parents
    assert _accessor(js, binary, skin["inverseBindMatrices"]).shape == (4, 16)  # one MAT4 each
    for primitive in js["meshes"][0]["primitives"]:
        assert {"JOINTS_0", "WEIGHTS_0"} <= set(primitive["attributes"])


def test_the_skin_has_the_common_root_gltf_requires():
    """The Khronos validator rejects a skin whose joints have no common root
    (`SKIN_NO_COMMON_ROOT`). The rig is flat — a Diesel `.model` stores no parents — so
    the four joints hang off one identity root, which cannot move them."""
    _, _, js, _ = _read()
    skin = js["skins"][0]
    root = js["nodes"][skin["skeleton"]]
    assert root["children"] == skin["joints"]
    assert not {"matrix", "translation", "rotation", "scale"} & set(root)
    assert not set(skin["joints"]) & set(js["scenes"][0]["nodes"])


def test_the_joints_are_named_after_the_rig_bones():
    """A joint is named by its Object3D's name_hash: the head's four bones are the
    rig's own Hips/Spine2/Neck/Head, not `bone_0037`-style section-id fallbacks."""
    _, _, js, _ = _read()
    names = [js["nodes"][joint]["name"] for joint in js["skins"][0]["joints"]]
    assert {"Head", "Neck", "Spine2"} <= set(names), names
    assert not [name for name in names if name.startswith("bone_")], names


def test_the_joints_stand_at_the_bones_not_underground():
    """The bind world is conjugated into unit-scale glTF metres, so the head joint
    sits at head height (+1.67 m). A one-sided basis multiply put it at -1.67 m
    with 0.01 scale, which poses the mesh about a pivot under the floor."""
    _, _, js, _ = _read()
    nodes = {js["nodes"][joint]["name"]: js["nodes"][joint] for joint in js["skins"][0]["joints"]}
    head = np.array(nodes["Head"]["matrix"], np.float64).reshape(4, 4)
    assert head[3, 1] > 1.5, head[3, :3]
    assert head[3, :3] == pytest.approx([0.0, 1.6676, -0.0533], abs=1e-3)
    for name, node in nodes.items():
        world = np.array(node["matrix"], np.float64).reshape(4, 4)
        rot = world[:3, :3]
        assert np.linalg.det(rot) == pytest.approx(1.0, abs=1e-6), name
        assert np.linalg.norm(rot, axis=0) == pytest.approx([1.0, 1.0, 1.0], abs=1e-6), name


def test_the_geometry_is_the_packs_geometry():
    """Every vertex, normal and UV in the glb is the pack's, through the measured conversion."""
    _, _, js, binary = _read()
    head = _source_head()
    geometry = head["geometry"]
    diesel = np.asarray(geometry["verts"], np.float64)
    assert diesel.shape == (VERTICES, 3)

    positions = _accessor(js, binary, 0).astype(np.float64)
    # Diesel z-up centimetres -> glTF y-up metres: (x, z, -y) / 100
    expected = np.stack([diesel[:, 0], diesel[:, 2], -diesel[:, 1]], axis=1) * 0.01
    assert np.allclose(positions, expected, atol=1e-6)
    assert float(positions[:, 1].min()) == pytest.approx(1.4745, abs=1e-3)   # the chin
    assert float(positions[:, 1].max()) == pytest.approx(1.8923, abs=1e-3)   # crown and hair

    normals = _accessor(js, binary, 1).astype(np.float64)
    diesel_normals = np.asarray(geometry["normals"], np.float64)
    expected_normals = np.stack([diesel_normals[:, 0], diesel_normals[:, 2],
                                 -diesel_normals[:, 1]], axis=1)
    assert np.allclose(normals, expected_normals, atol=1e-6)

    uvs = _accessor(js, binary, 2).astype(np.float64)
    diesel_uvs = np.asarray(geometry["uv0"], np.float64)
    # the image origin in glTF is top-left, Diesel's decoded uv0 is bottom-up
    assert np.allclose(uvs[:, 0], diesel_uvs[:, 0], atol=1e-6)
    assert np.allclose(uvs[:, 1], 1.0 - diesel_uvs[:, 1], atol=1e-6)


def test_the_two_atoms_index_the_packs_triangles():
    _, _, js, binary = _read()
    head = _source_head()
    primitives = js["meshes"][0]["primitives"]
    indices = np.concatenate([_accessor(js, binary, primitive["indices"])[:, 0]
                              for primitive in primitives]).astype(np.uint32)
    assert len(indices) // 3 == TRIANGLES
    assert np.array_equal(indices, head["indices"])
    assert [primitive["mode"] for primitive in primitives] == [4, 4]      # triangles
    assert int(indices.max()) == VERTICES - 1
    # the atoms keep their own triangle blocks, in the pack's order
    cursor = 0
    for atom in head["atoms"]:
        block = indices[cursor:cursor + atom["tri_count"] * 3]
        assert cursor % 3 == 0
        assert block.min() >= atom["base_vertex"]
        assert block.max() < atom["base_vertex"] + atom["slice_len"]
        cursor += atom["tri_count"] * 3
    assert cursor == len(indices)
