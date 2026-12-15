"""`Arivus_over_Hoxton_v2.7z`: the owner's Blender scene as a head pack over Old Hoxton.

The pack builds from the tracked mesh digest `references/arivus_v2/head_v2.json` (extracted
from `references/templates/Arivus Head BLEND.7z`, which also holds the archived v1 GLB export
`Arivus Head GLB/arivus_head_over_old_hoxton.glb` the scene was sculpted from). These tests
cover four groups:

* **the source** — the tracked digest is the scene it says it is, and the `.blend` opens in
  the pinned Blender 4.2;
* **Diesel `.model` container, material-group & skinning invariants** — every `GEOMETRY`
  section in the legacy `0xFFFFFFFF` container uses legacy channel headers (preventing the
  `menusetup.lua:76` `load_packages()` crash on `DODB` v1 inputs), shared `MATERIAL_GROUP`
  `id=29` in `suit_1`/`suit_menu_1` stays intact (`[mtr_hair, mtr_head]`, atom material IDs `[1, 0]`),
  and Safe House `npc_criminals_suit_chill.model` shifts `blendindices` by `bone_offset=1`
  past `Hips` slot `0`;
* **what must not move** — the complete 10-file zip inventory, triangle count, uv0, normals,
  and palette weights against the archived v1 GLB baseline;
* **what did move** — the crown and the back of the skull, by a measured, small amount, and
  nowhere else, with the neck skirt enclosed inside the suit on all three models.
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import arivus_v2_from_blend as arivus  # noqa: E402
import build_arivus_v2_mod as bav2  # noqa: E402
import build_joy_head_mods as bj  # noqa: E402
import diesel_model as dm  # noqa: E402
import sevenzip_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

PACK = dist_path(ROOT, "Arivus_over_Hoxton_v2.7z")
MESH = ROOT / "references/arivus_v2/head_v2.json"
SCENE = ROOT / "references/templates/Arivus Head BLEND.7z"
ARCHIVED_V1_GLB = "Arivus Head GLB/arivus_head_over_old_hoxton.glb"
PREFIX = "Arivus over Hoxton v2"
HEAD = "g_head_old_hoxton"
SUIT_MODELS = (
    "units/payday2/characters/npc_criminals_suit_1/npc_criminals_suit_1.model",
    "units/payday2/characters/npc_criminals_suit_1/npc_criminals_suit_menu_1.model",
    "units/pd2_dlc_chill/characters/shared_character/npc_criminals_suit_chill.model",
)
NON_MODEL_FILES = (
    "guis/textures/pd2/blackmarket/icons/characters/old_hoxton.texture",
    "units/payday2/characters/shared_textures/old_hoxton_head_df.texture",
    "units/payday2/characters/shared_textures/old_hoxton_head_nm.texture",
    "units/payday2/characters/shared_textures/old_hoxton_head_p_df.texture",
    "units/payday2/characters/shared_textures/old_hoxton_head_p_nm.texture",
    "units/payday2/characters/npc_criminals_suit_1/mtr_old_hoxton.material_config",
    "units/payday2/characters/npc_criminals_suit_1/mtr_old_hoxton_cc.material_config",
    "units/pd2_dlc_chill/characters/shared_character/mtr_old_hoxton.material_config",
    "units/payday2/characters/npc_criminals_suit_1/npc_criminals_suit_1.object",
    "units/payday2/characters/npc_criminals_suit_1/npc_criminals_suit_menu_1.object",
)


def _nearest(points: np.ndarray, queries: np.ndarray, chunk: int = 512) -> np.ndarray:
    """Distance from each query to the nearest point, in chunks to bound the pairwise array."""
    out = np.empty(len(queries))
    for start in range(0, len(queries), chunk):
        block = queries[start:start + chunk]
        diff = block[:, None, :] - points[None, :, :]
        out[start:start + chunk] = np.sqrt((diff * diff).sum(axis=2)).min(axis=1)
    return out


def _radii(points: np.ndarray, queries: np.ndarray, radius: float, chunk: int = 512) -> list[np.ndarray]:
    """Index of every point within `radius` of each query, as a list of arrays."""
    out: list[np.ndarray] = []
    for start in range(0, len(queries), chunk):
        block = queries[start:start + chunk]
        diff = block[:, None, :] - points[None, :, :]
        inside = (diff * diff).sum(axis=2) <= radius * radius
        out.extend(np.nonzero(row)[0] for row in inside)
    return out


@lru_cache(maxsize=1)
def _members() -> dict[str, bytes]:
    with sevenzip_pack.Archive(PACK) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


@lru_cache(maxsize=1)
def _archived_v1_drawable() -> dict:
    """Read the v1 `g_head_old_hoxton` baseline from `Arivus Head BLEND.7z` in Diesel cm."""
    py7zr = pytest.importorskip("py7zr", reason="the archived v1 GLB is inside a .7z")
    with tempfile.TemporaryDirectory() as scratch:
        with py7zr.SevenZipFile(SCENE, mode="r") as archive:
            archive.extract(path=scratch, targets=[ARCHIVED_V1_GLB])
        raw = (Path(scratch) / ARCHIVED_V1_GLB).read_bytes()
    magic, version, _ = struct.unpack_from("<III", raw, 0)
    assert (magic, version) == (0x46546C67, 2)
    jlen, _ = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20:20 + jlen])
    blen, _ = struct.unpack_from("<II", raw, 20 + jlen)
    blob = raw[28 + jlen:28 + jlen + blen]
    prim = gltf["meshes"][0]["primitives"][0]
    attrs = prim["attributes"]

    def _buf(acc_idx: int, dtype, cols: int) -> np.ndarray:
        acc = gltf["accessors"][acc_idx]
        bv = gltf["bufferViews"][acc["bufferView"]]
        arr = np.frombuffer(blob, dtype=dtype, count=acc["count"] * cols,
                            offset=bv.get("byteOffset", 0) + acc.get("byteOffset", 0))
        return arr.reshape(acc["count"], cols) if cols > 1 else arr

    pos_g = _buf(attrs["POSITION"], np.float32, 3).astype(np.float64)
    nrm_g = _buf(attrs["NORMAL"], np.float32, 3).astype(np.float64)
    uv0 = _buf(attrs["TEXCOORD_0"], np.float32, 2).astype(np.float64).copy()
    uv0[:, 1] = 1.0 - uv0[:, 1]  # model_to_glb flips v: glTF top-left -> Diesel bottom-up
    joints = _buf(attrs["JOINTS_0"], np.uint16, 4).astype(np.int64)
    weights = _buf(attrs["WEIGHTS_0"], np.float32, 4).astype(np.float64)
    tris = _buf(prim["indices"], np.uint32, 1).astype(np.int64).reshape(-1, 3)

    # Inverse of model_to_glb.TO_GLTF: (x, y, z)_dm = (100*x, -100*z, 100*y)_gltf
    verts = np.column_stack([100.0 * pos_g[:, 0], -100.0 * pos_g[:, 2], 100.0 * pos_g[:, 1]])
    normals = np.column_stack([nrm_g[:, 0], -nrm_g[:, 2], nrm_g[:, 1]])
    return {
        "verts": verts,
        "normals": normals,
        "uv0": uv0,
        "blendindices": joints[:, :3],
        "blendweights": weights[:, :3],
        "tris": tris,
    }


def _drawable(model_bytes: bytes, name: str = HEAD) -> dict:
    """One drawable of a packed `.model`: its geometry, topology and SkinBones palette."""
    mf = dm.ModelFile.read(model_bytes)
    want = dm.hash64(name)
    for shape in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(shape.payload)
        if md.get("version") != 3 or not md.get("atoms") or md.get("name_hash") != want:
            continue
        gp = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
        geo = dm.decode_geometry(mf.by_id(gp["geometry"]).payload)
        topo = dm.decode_topology(mf.by_id(gp["topology"]).payload)
        indices = np.asarray(topo["indices"], np.int64)
        tris = np.vstack([
            indices[atom["base_index"]:atom["base_index"] + atom["tri_count"] * 3].reshape(-1, 3)
            for atom in md["atoms"]
        ])
        skinbones = dm.decode_skinbones(mf.by_id(md["skinbones"]).payload)
        return {
            "model_data": md,
            "verts": np.asarray(geo["verts"], np.float64),
            "normals": np.asarray(geo["normals"], np.float64),
            "uv0": np.asarray(geo["uv0"], np.float64),
            "blendindices": np.asarray(geo["blendindices"], np.int64),
            "blendweights": np.asarray(geo["blendweights"], np.float64),
            "tris": tris,
            "palette": skinbones["objects"],
        }
    raise AssertionError(f"{name} is not in the model")


# ------------------------------------------------------------------ the source

def test_the_pack_is_tracked_and_has_a_builder():
    assert PACK.is_file(), f"{PACK.relative_to(ROOT)} is missing"
    verify_checksum(PACK, ROOT)
    assert make_target(PACK.stem) == "heads_v2"


def test_the_digest_is_the_tracked_scene():
    """The builder reads this file, so the file must be the archive it names."""
    document = json.loads(MESH.read_text())
    assert document["source"]["archive"] == "references/templates/Arivus Head BLEND.7z"
    assert document["source"]["archive_sha256"] == hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert document["counts"] == {"vertices": len(document["positions"]),
                                  "triangles": len(document["triangles"])}
    assert np.asarray(document["uv"]).shape == (document["counts"]["triangles"], 3, 2)
    assert np.asarray(document["corner_normals"]).shape == (document["counts"]["triangles"], 3, 3)


def test_the_scene_opens_in_the_pinned_blender():
    """The tracked `.blend` is saved by 4.2, the Blender this repository pins."""
    py7zr = pytest.importorskip("py7zr", reason="the scene is inside a .7z")

    with tempfile.TemporaryDirectory() as scratch:
        with py7zr.SevenZipFile(SCENE, mode="r") as archive:
            name = next(n for n in archive.getnames() if n.endswith(".blend"))
            archive.extract(path=scratch, targets=[name])
        blend = Path(scratch) / name
        header = arivus.blend_header(blend)
    assert header[:7] == b"BLENDER", header[:12]
    stamp = header[9:12].decode("ascii", "replace")
    major, minor = int(stamp[0]), int(stamp[1:])
    assert (major, minor) <= (4, 2), (
        f"the tracked scene is saved by {major}.{minor}: Blender 4.2 refuses it "
        f"(run tools/pd2-las/resave_arivus_blend.py)")
    assert json.loads(MESH.read_text())["source"]["blender_that_wrote_it"] == f"{major}.{minor}"


def test_the_archive_kept_everything_but_the_blend():
    """The re-save replaced the `.blend` and left the v1 export folder beside it alone."""
    py7zr = pytest.importorskip("py7zr", reason="the scene is inside a .7z")

    with py7zr.SevenZipFile(SCENE, mode="r") as archive:
        names = set(archive.getnames())
    assert "Arivus Head GLB/Untitled.blend" in names
    for name in (ARCHIVED_V1_GLB,
                 "Arivus Head GLB/manifest.json",
                 "Arivus Head GLB/old_hoxton_head_df.dds"):
        assert name in names, name
    assert json.loads(MESH.read_text())["source"]["member"] == "Untitled.blend"


def test_the_digest_is_in_diesel_centimetres():
    """Metres x100, z up: the head's own height, and the neck at the collar's 148."""
    document = json.loads(MESH.read_text())
    z = np.asarray(document["positions"], np.float64)[:, 2] / 1e5
    assert 148.0 <= z.min() <= 148.05, f"the neck ring is at z {z.min():.2f}, not the collar's 148"
    assert 186.0 <= z.max() <= 190.0, f"the crown is at z {z.max():.2f}"


def test_the_scene_carries_v1s_neck_skirt_so_it_is_not_stitched_twice():
    """The scene already ends at the D79 ring and is not given a second skirt."""
    document = json.loads(MESH.read_text())
    z = np.asarray(document["positions"], np.float64)[:, 2] / 1e5
    ring = np.nonzero(np.abs(z - 148.0) < 0.01)[0]
    assert 20 <= len(ring) <= 26, f"{len(ring)} scene vertices at z 148, expected v1's ring of 22"
    v2 = _drawable(_members()[SUIT_MODELS[0]])
    assert abs(len(v2["verts"]) - 4618) <= 2, "v2 must not carry a second skirt"


# --------------------- Diesel .model container, material-group & skinning bugs

@pytest.mark.parametrize("model", SUIT_MODELS)
def test_every_packed_model_uses_legacy_geometry_channels(model: str):
    """Regression test for the `menusetup.lua:76` `load_packages()` access violation.

    `ModelFile.write()` writes legacy `0xFFFFFFFF` container headers; leaving `DODB` v1
    `GEOMETRY` payloads (`disk_type` 17/19/22/23, `item_size` 8/9) un-reencoded inside a
    `0xFFFFFFFF` container crashes Diesel's legacy reader when loading `suit_1` at boot.
    """
    raw = _members()[model]
    magic, _ = struct.unpack_from("<II", raw, 0)
    assert magic == 0xFFFFFFFF, (model, hex(magic))
    mf = dm.ModelFile.read(raw)
    geometries = mf.by_type(dm.GEOMETRY)
    assert len(geometries) >= 26, model
    for section in geometries:
        _, header_count = struct.unpack_from("<II", section.payload, 0)
        for i in range(header_count):
            item_size, disk_type = struct.unpack_from("<II", section.payload, 8 + 8 * i)
            assert item_size <= 7 and disk_type <= 21, (
                f"{model} GEOMETRY id={section.id} still carries cooked DODB channel "
                f"(item_size={item_size}, disk_type={disk_type})")
        decoded = dm.decode_geometry(section.payload)
        assert decoded["vert_count"] > 0, (model, section.id)


@pytest.mark.parametrize("model", SUIT_MODELS)
def test_shared_material_group_is_preserved_for_sibling_drawables(model: str):
    """Shrinking shared `matgroup=29` (`[30, 31]`) to `[31]` broke 16 sibling drawables."""
    mf = dm.ModelFile.read(_members()[model])
    materials = {s.id: dm.decode_material(s.payload)["name_hash"] for s in mf.by_type(dm.MATERIAL)}
    matgroups = {s.id: dm.decode_material_group(s.payload)["material_ids"]
                 for s in mf.by_type(dm.MATERIAL_GROUP)}
    head_md = None
    for s in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(s.payload)
        if md.get("version") != 3 or not md.get("atoms"):
            continue
        mg_list = matgroups[md["matgroup"]]
        for atom in md["atoms"]:
            assert 0 <= atom["material_id"] < len(mg_list), (
                f"{model} MODEL_DATA id={s.id} atom material_id={atom['material_id']} "
                f"out of range for matgroup {md['matgroup']} ({mg_list})")
        if md.get("name_hash") == dm.hash64(HEAD):
            head_md = md
    assert head_md is not None, model
    mg_list = matgroups[head_md["matgroup"]]
    assert len(head_md["atoms"]) == 2, model
    atom_materials = [materials[mg_list[atom["material_id"]]] for atom in head_md["atoms"]]
    assert atom_materials == [dm.hash64("mtr_head"), dm.hash64("mtr_hair")], model
    if "suit_chill" in model:
        # The vanilla chill head group has no hair, so the patcher allocates a private pair.
        assert len(mg_list) == 2, model
    else:
        assert head_md["matgroup"] == 29 and mg_list == [30, 31], model
        assert [atom["material_id"] for atom in head_md["atoms"]] == [1, 0], model
        assert materials[30] == dm.hash64("mtr_hair") and materials[31] == dm.hash64("mtr_head")


def test_material_configs_split_the_contoured_shell_from_masked_hair():
    """The Geralt fix: never combine CONTOUR and ALPHA_MASKED on one head material."""
    import xml.etree.ElementTree as ET

    for path in NON_MODEL_FILES:
        if not path.endswith(".material_config"):
            continue
        root = ET.fromstring(_members()[path])
        named = {m.attrib.get("name"): m for m in root.findall("material")}
        assert list(m.attrib.get("name") for m in root.findall("material")).count("mtr_head") == 1, path
        assert list(m.attrib.get("name") for m in root.findall("material")).count("mtr_hair") == 1, path
        head, hair = named["mtr_head"], named["mtr_hair"]
        assert head.attrib["unique"] == "true", path
        assert head.attrib["render_template"] == (
            "generic:CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS"
        ), path
        assert hair.attrib["unique"] == "true", path
        assert hair.attrib["render_template"] == (
            "generic:ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS"
        ), path
        assert head.find("diffuse_texture").attrib["file"] == hair.find("diffuse_texture").attrib["file"], path
        assert head.find("bump_normal_texture").attrib["file"] == hair.find("bump_normal_texture").attrib["file"], path
        variables = {v.attrib["name"] for v in head.findall("variable")}
        assert variables == {"contour_color", "contour_opacity"}, path
        assert hair.find("variable").attrib == {
            "value": "0.05", "type": "scalar", "name": "alpha_ref"
        }, path


@pytest.mark.parametrize("model", SUIT_MODELS)
def test_chill_safe_house_skinbones_skips_hips_slot_zero(model: str):
    """`suit_1`/`suit_menu_1` have `[Spine2, Neck, Head]`; `chill` prepends `Hips` at slot 0."""
    head = _drawable(_members()[model])
    active = set(head["blendindices"][:, :3][head["blendweights"] > 1e-5].tolist())
    if "suit_chill" in model:
        assert len(head["palette"]) == 4, model
        assert active == {1, 2, 3}, f"{model} weights Hips slot 0: {sorted(active)}"
    else:
        assert len(head["palette"]) == 3, model
        assert active == {0, 1, 2}, (model, sorted(active))


def test_model_to_glb_exports_all_three_packed_models_with_skin(tmp_path: Path):
    """Every drawable in all three packed `.model` files decodes and exports to skinned glTF."""
    import model_to_glb

    assert model_to_glb.main([str(PACK), "-o", str(tmp_path), "--skin", "--all-textures"]) == 0
    for stem in ("npc_criminals_suit_1", "npc_criminals_suit_menu_1", "npc_criminals_suit_chill"):
        glb = tmp_path / f"{stem}.glb"
        assert glb.is_file() and glb.stat().st_size > 1_000_000, stem


# ------------------------------------------------------- what must not move

def test_the_pack_holds_exact_member_inventory():
    members = _members()
    assert set(members) == set(SUIT_MODELS) | set(NON_MODEL_FILES)
    for rel in NON_MODEL_FILES:
        assert len(members[rel]) > 0, rel


def test_the_geometry_is_v1s_topology_and_uvs():
    """Same triangle count, same UV keys: the atlas lands on it exactly as on v1."""
    v2 = _drawable(_members()[SUIT_MODELS[0]])
    v1 = _archived_v1_drawable()
    assert len(v2["tris"]) == len(v1["tris"]) == 8692, "the hair's back faces are doubled in both"
    assert sum(atom["tri_count"] for atom in v2["model_data"]["atoms"]) == 8692
    near = _nearest(v1["uv0"], v2["uv0"])
    assert near.max() < 3e-3, f"a v2 corner is {near.max():.4f} UV from any v1 corner"
    assert near.mean() < 1e-4, f"the two atlases are laid out differently (mean {near.mean():.5f})"


def test_the_weights_match_the_rig_formula():
    """Continuous 3-bone blend onto `[Spine2, Neck, Head]`, shifted by `+1` in Safe House (`chill`)."""
    for model in SUIT_MODELS:
        v2 = _drawable(_members()[model])
        assert len(v2["palette"]) in (3, 4), model
        assert v2["blendindices"].max() < len(v2["palette"]), (
            f"{model}: a vertex weights a palette slot that does not exist")
        assert np.allclose(v2["blendweights"].sum(axis=1), 1.0, atol=1e-3), model
        offset = 1 if "suit_chill" in model else 0
        exp_idx, exp_w = bj.compute_joy_head_weights(
            v2["verts"].astype(np.float32), bone_offset=offset, jaw_lift=7.5
        )
        exp_idx_arr = np.asarray(exp_idx, np.int64)[:, :3]
        exp_w_arr = np.asarray(exp_w, np.float64)
        active = v2["blendweights"] > 1e-5
        assert np.array_equal(v2["blendindices"][:, :3][active], exp_idx_arr[active]), model
        assert np.allclose(v2["blendweights"], exp_w_arr, atol=5e-3), model

        # Skirt ring moves 100% with Spine2; chin and face move 100% with Head.
        skirt = np.abs(v2["verts"][:, 2] - 148.0) < 0.05
        assert np.all(v2["blendindices"][skirt, 0] == offset)
        assert np.allclose(v2["blendweights"][skirt, 0], 1.0, atol=1e-3)
        chin = (v2["verts"][:, 2] >= 162.0) & (v2["verts"][:, 1] > 12.0)
        assert int(chin.sum()) > 10
        assert np.all(v2["blendindices"][chin, 0] == 2 + offset)
        assert np.allclose(v2["blendweights"][chin, 0], 1.0, atol=1e-3)


def test_head_scale_and_landmarks_match_vanilla_old_hoxton():
    """Regression test for D102: full male head scale & `a_head` hat/glasses landmark alignment."""
    py7zr = pytest.importorskip("py7zr", reason="vanilla suit_1 template is inside a .7z")
    with tempfile.TemporaryDirectory() as scratch:
        with py7zr.SevenZipFile(ROOT / "references/templates/npc_criminals_suit_1.7z", "r") as z:
            z.extractall(path=scratch)
        van_raw = next(Path(scratch).rglob("npc_criminals_suit_1.model")).read_bytes()
    van = _drawable(van_raw)
    v2 = _drawable(_members()[SUIT_MODELS[0]])

    verts = v2["verts"]
    skin = verts[v2["uv0"][:, 1] > 0.5]

    # Full male ear-to-ear width (vanilla male heisters: 17.62–19.58 cm; undersized v1/v2 was 15.09 cm)
    ears = skin[(skin[:, 2] >= 170.0) & (skin[:, 2] <= 177.0)]
    ear_width = float(ears[:, 0].max() - ears[:, 0].min())
    assert 17.5 <= ear_width <= 18.5, f"ear width {ear_width:.2f} cm outside male heister range"
    assert abs(float(ears[:, 0].max() + ears[:, 0].min())) < 0.25, "head is off-centre in X"

    # Visor headband slice z in [178, 181] (vanilla male heisters: 16.47–17.73 cm width, y=17.16–18.44)
    visor = verts[(verts[:, 2] >= 178.0) & (verts[:, 2] <= 181.0)]
    visor_width = float(visor[:, 0].max() - visor[:, 0].min())
    visor_front_y = float(visor[np.abs(visor[:, 0]) < 1.5, 1].max())
    assert 16.5 <= visor_width <= 17.8, f"visor-band width {visor_width:.2f} cm"
    assert 17.0 <= visor_front_y <= 17.8, f"forehead visor y {visor_front_y:.2f} cm"

    # Nose tip & chin match vanilla Old Hoxton within a few mm
    van_nose = van["verts"][(np.abs(van["verts"][:, 0]) < 1.0) & (van["verts"][:, 2] >= 168.0) & (van["verts"][:, 2] <= 176.0)]
    van_nose_tip = van_nose[np.argmax(van_nose[:, 1])]
    v2_nose = skin[(np.abs(skin[:, 0]) < 1.0) & (skin[:, 2] >= 168.0) & (skin[:, 2] <= 176.0)]
    v2_nose_tip = v2_nose[np.argmax(v2_nose[:, 1])]
    assert np.linalg.norm(v2_nose_tip - van_nose_tip) < 0.35, (v2_nose_tip, van_nose_tip)

    van_chin_z = float(
        van["verts"][
            (np.abs(van["verts"][:, 0]) < 1.5)
            & (van["verts"][:, 1] > 12.0)
            & (van["verts"][:, 2] >= 161.0)
            & (van["verts"][:, 2] < 167.0),
            2,
        ].min()
    )
    v2_chin_z = float(
        skin[
            (np.abs(skin[:, 0]) < 1.5)
            & (skin[:, 1] > 12.0)
            & (skin[:, 2] >= 161.0)
            & (skin[:, 2] < 167.0),
            2,
        ].min()
    )
    assert abs(v2_chin_z - van_chin_z) < 0.35, (v2_chin_z, van_chin_z)

    # Lower-neck front clavicle stays tucked behind g_body's tie knot (front_y ~ 10.68 at z <= 159)
    low_front = verts[(verts[:, 2] > 150.0) & (verts[:, 2] <= 159.0)]
    assert float(low_front[:, 1].max()) <= 10.2, f"lower neck pokes forward to y={low_front[:, 1].max():.2f}"


# ------------------------------------------------------------- what did move

def _fitted_v1_drawable() -> dict:
    """The archived v1 baseline mapped through the same D102 Old Hoxton rig placement."""
    v1 = _archived_v1_drawable()
    return dict(v1, verts=bav2.fit_positions_to_old_hoxton(v1["verts"]))


def _paired(v1: dict, v2: dict) -> tuple[np.ndarray, np.ndarray]:
    """v2 vertex -> its v1 vertex: same uv0 cell, nearest position."""
    near = _radii(v1["uv0"], v2["uv0"], 3e-3)
    i_v2, i_v1 = [], []
    for i, candidates in enumerate(near):
        if not len(candidates):
            continue
        i_v2.append(i)
        i_v1.append(int(min(candidates,
                            key=lambda q: np.linalg.norm(v1["verts"][q] - v2["verts"][i]))))
    return np.asarray(i_v2), np.asarray(i_v1)


def test_the_re_sculpt_is_present_and_small():
    """The reason the pack exists: a moved crown, and nothing else moved far relative to fitted v1."""
    v1 = _fitted_v1_drawable()
    v2 = _drawable(_members()[SUIT_MODELS[0]])
    i2, i1 = _paired(v1, v2)
    assert len(i2) > 4000, f"only {len(i2)} of {len(v2['verts'])} v2 vertices paired with v1"
    moved = np.linalg.norm(v2["verts"][i2] - v1["verts"][i1], axis=1)
    assert np.median(moved) < 0.06, f"median vertex move {np.median(moved):.3f} cm: not a re-sculpt of v1"
    assert moved.max() < 1.2, f"a vertex moved {moved.max():.2f} cm: that is a different shape"
    big = moved > 0.35
    assert big.sum() >= 40, "nothing moved: the packaged head is not the scene's"
    assert v2["verts"][i2][big][:, 2].min() > 165.0, (
        f"the neck moved: lowest large move at z {v2['verts'][i2][big][:, 2].min():.1f}")


def test_the_scene_supplies_the_normals_and_they_are_v1s():
    """v2's normals agree with the archived v1 baseline across the fitted mesh."""
    v1 = _fitted_v1_drawable()
    v2 = _drawable(_members()[SUIT_MODELS[0]])
    assert np.allclose(np.linalg.norm(v2["normals"], axis=1), 1.0, atol=1e-3)
    near = _radii(v1["uv0"], v2["uv0"], 3e-3)
    agree = total = 0
    for i in range(len(v2["verts"])):
        candidates = [q for q in near[i]
                      if np.linalg.norm(v1["verts"][q] - v2["verts"][i]) < 0.85]
        if not candidates:
            continue
        total += 1
        agree += max(float(np.dot(v2["normals"][i], v1["normals"][q])) for q in candidates) > 0.9
    assert total > 4500, f"only {total} v2 vertices have a v1 twin to compare with"
    assert agree / total > 0.95, f"only {agree / total * 100:.1f}% of normals agree with v1's"


@pytest.mark.parametrize("model", SUIT_MODELS)
def test_the_head_opens_no_neck_into_the_collar(model: str):
    """Every vertex at the skirt's ring is inside the suit's closed neck."""
    members = _members()
    head = _drawable(members[model])
    body = _drawable(members[model], "g_body")
    ring = np.nonzero(np.abs(head["verts"][:, 2] - 148.0) < 0.05)[0]
    assert 20 <= len(ring) <= 26, f"{len(ring)} vertices at the skirt's ring, expected 22"
    outside = [int(i) for i in ring if not _enclosed(head["verts"][i], body)]
    assert not outside, f"{len(outside)} of {len(ring)} skirt vertices stick out of the suit"


def _enclosed(point: np.ndarray, body: dict) -> bool:
    """Ray parity along +-x and +-y against the suit's triangles."""
    verts, tris = body["verts"], body["tris"]
    v0 = verts[tris[:, 0]]
    e1 = verts[tris[:, 1]] - v0
    e2 = verts[tris[:, 2]] - v0
    for axis in (0, 1):
        direction = np.zeros(3)
        direction[axis] = 1.0
        h = np.cross(np.broadcast_to(direction, (len(tris), 3)), e2)
        a = np.einsum("ij,ij->i", h, e1)
        ok = np.abs(a) > 1e-12
        f = np.divide(1.0, a, out=np.zeros_like(a), where=ok)
        s = point - v0
        u = f * np.einsum("ij,ij->i", s, h)
        q = np.cross(s, e1)
        v = f * np.einsum("ij,ij->i", q, np.broadcast_to(direction, (len(tris), 3)))
        t = f * np.einsum("ij,ij->i", e2, q)
        hits = int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)).sum())
        if hits % 2 == 0:
            return False
    return True


def test_check_never_writes_into_dist(tmp_path, monkeypatch):
    """`--check` must rebuild away from dist/, leaving the tracked pair untouched (T5).

    It used to call build() with the default PACK, overwriting the shipped zip and
    its sidecar while claiming to write nothing.
    """
    from pack_checksum import sidecar_path

    sidecar = sidecar_path(PACK)
    before = (PACK.read_bytes(), PACK.stat().st_mtime_ns,
              sidecar.read_bytes(), sidecar.stat().st_mtime_ns)
    seen: list[Path] = []
    real_inner = bav2.v1.build_arivus_hoxton_mod

    def spy(reference, out_paths, **kwargs):
        """Record where the *real* build() asked the v1 writer to write.

        Mocking `bav2.build` itself would only prove main() passes some path to a
        function called build; it would not prove build() forwards that path
        rather than writing to its own default. The inner writer is the boundary
        that actually touches the filesystem, so it is the one to watch. It still
        runs, so the rebuild is real and the byte comparison still means something.
        """
        seen.extend(Path(p) for p in out_paths)
        return real_inner(reference, out_paths, **kwargs)

    monkeypatch.setattr(bav2.v1, "build_arivus_hoxton_mod", spy)
    assert bav2.main(["--check"]) == 0
    assert len(seen) == 1
    assert seen[0] != PACK and seen[0].parent != PACK.parent
    assert not seen[0].exists()                   # the temp dir was cleaned up
    after = (PACK.read_bytes(), PACK.stat().st_mtime_ns,
             sidecar.read_bytes(), sidecar.stat().st_mtime_ns)
    assert after == before
