"""`Arivus_over_Hoxton_v2.zip`: the owner's Blender scene as a head pack over Old Hoxton.

The pack builds from the tracked mesh digest `references/arivus_v2/head_v2.json` (extracted
from `references/templates/Arivus Head BLEND.7z`, which also holds the archived v1 GLB export
`Arivus Head GLB/arivus_head_over_old_hoxton.glb` the scene was sculpted from). These tests
cover four groups:

* **the source** — the tracked digest is the scene it says it is, and the `.blend` opens in
  the pinned Blender 4.2;
* **Diesel `.model` container, material-group & skinning invariants** — every `GEOMETRY`
  section in the legacy `0xFFFFFFFF` container uses legacy channel headers (preventing the
  `menusetup.lua:76` `load_packages()` crash on `DODB` v1 inputs), shared `MATERIAL_GROUP`
  `id=29` in `suit_1`/`suit_menu_1` stays intact (`[mtr_hair, mtr_head]`, `material_id=1`),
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
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import arivus_v2_from_blend as arivus  # noqa: E402
import diesel_model as dm  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

PACK = dist_path(ROOT, "Arivus_over_Hoxton_v2.zip")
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
    with zipfile.ZipFile(PACK) as zf:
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
        atom = md["atoms"][0]
        tris = indices[atom["base_index"]:atom["base_index"] + atom["tri_count"] * 3].reshape(-1, 3)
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
    atom_mid = head_md["atoms"][0]["material_id"]
    assert materials[mg_list[atom_mid]] == dm.hash64("mtr_head"), model
    if "suit_chill" in model:
        assert atom_mid == 0 and len(mg_list) == 1, model
    else:
        assert head_md["matgroup"] == 29 and mg_list == [30, 31] and atom_mid == 1, model
        assert materials[30] == dm.hash64("mtr_hair") and materials[31] == dm.hash64("mtr_head")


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
    assert v2["model_data"]["atoms"][0]["tri_count"] == 8692
    near = _nearest(v1["uv0"], v2["uv0"])
    assert near.max() < 3e-3, f"a v2 corner is {near.max():.4f} UV from any v1 corner"
    assert near.mean() < 1e-4, f"the two atlases are laid out differently (mean {near.mean():.5f})"


def test_the_weights_match_the_archived_v1_baseline():
    """Same blend onto `[Spine2, Neck, Head]`, shifted by `+1` in Safe House (`chill`)."""
    v1 = _archived_v1_drawable()
    for model in SUIT_MODELS:
        v2 = _drawable(_members()[model])
        assert len(v2["palette"]) in (3, 4), model
        assert v2["blendindices"].max() < len(v2["palette"]), (
            f"{model}: a vertex weights a palette slot that does not exist")
        assert np.allclose(v2["blendweights"].sum(axis=1), 1.0, atol=1e-3), model
        i2, i1 = _paired(v1, v2)
        assert len(i2) > 4000, model
        offset = 1 if "suit_chill" in model else 0
        active = v2["blendweights"][i2] > 1e-5
        assert np.array_equal(
            v2["blendindices"][i2, :3][active],
            v1["blendindices"][i1][active] + offset,
        ), model
        assert np.allclose(v2["blendweights"][i2], v1["blendweights"][i1], atol=5e-3), model


# ------------------------------------------------------------- what did move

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
    """The reason the pack exists: a moved crown, and nothing else moved far."""
    v1 = _archived_v1_drawable()
    v2 = _drawable(_members()[SUIT_MODELS[0]])
    i2, i1 = _paired(v1, v2)
    assert len(i2) > 4000, f"only {len(i2)} of {len(v2['verts'])} v2 vertices paired with v1"
    moved = np.linalg.norm(v2["verts"][i2] - v1["verts"][i1], axis=1)
    assert np.median(moved) < 0.05, f"median vertex move {np.median(moved):.3f} cm: not a re-sculpt of v1"
    assert moved.max() < 1.0, f"a vertex moved {moved.max():.2f} cm: that is a different shape"
    big = moved > 0.3
    assert big.sum() >= 40, "nothing moved: the packaged head is not the scene's"
    assert v2["verts"][i2][big][:, 2].min() > 165.0, (
        f"the neck moved: lowest large move at z {v2['verts'][i2][big][:, 2].min():.1f}")


def test_the_scene_supplies_the_normals_and_they_are_v1s():
    """v2's normals are the scene's own, and the archived v1 GLB stores the same ones."""
    v1 = _archived_v1_drawable()
    v2 = _drawable(_members()[SUIT_MODELS[0]])
    assert np.allclose(np.linalg.norm(v2["normals"], axis=1), 1.0, atol=1e-3)
    near = _radii(v1["uv0"], v2["uv0"], 3e-3)
    agree = total = 0
    for i in range(len(v2["verts"])):
        candidates = [q for q in near[i]
                      if np.linalg.norm(v1["verts"][q] - v2["verts"][i]) < 0.7]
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
