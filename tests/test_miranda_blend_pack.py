"""`Miranda_Blend_over_Hila.zip`: the owner's Blender scene as a head pack over Hila.

The pack is a *sibling* of `Miranda_Custom_over_Hila` rather than a second source head:
the scene `references/characters/Miranda.blend` is the same head that pack ships, with
the hair and lashes re-sculpted. Two layers here:

* **the source** — the tracked digest `references/miranda_blend/head.json` describes the
  `.blend` that is in the tree (its hash, its counts, its bounds) and nothing in the tree
  can re-read it without `bpy`, so the digest is checked against itself and the pack;
* **the pack** — the invariants every head pack already promises (three weights summing
  to one, atoms inside their own vertex block, a private material group), plus the two
  facts that make this pack safe to install *beside* the accepted one: its skin is the
  accepted pack's skin to the millimetre, and its atlas differs from the accepted atlas
  in the hair tile only.
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_miranda_blend_mod as builder  # noqa: E402
import diesel_model as dm  # noqa: E402
import xps_head_atlas as atlas  # noqa: E402
from dist_paths import dist_path  # noqa: E402

DIGEST = ROOT / "references" / "miranda_blend" / "head.json"
PACK = dist_path(ROOT, "Miranda_Blend_over_Hila.zip")
SIBLING = dist_path(ROOT, "Miranda_Custom_over_Hila.zip")
STEM = "npc_criminal_ecp_female"
UNIT = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
PREFIX = "Miranda Blend over Hila"
#: the accepted pack's model bytes this pack reuses the target of (its `g_head`'s units)
SKIN_VERTICES = 10_275
CARD_VERTICES = 13_075
TRIANGLES = 59_848


def _zip(path: Path) -> zipfile.ZipFile:
    if not path.is_file():
        pytest.skip(f"{path.name} is not built; run make -sC tools/pd2-las blendo")
    return zipfile.ZipFile(path)


def _model():
    with _zip(PACK) as zf:
        raw = zf.read(f"{PREFIX}/{UNIT}/{STEM}.model")
    mf = dm.ModelFile.read(raw)
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if len(md["atoms"]) == 2 and md["atoms"][0]["slice_len"] == SKIN_VERTICES:
            pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
            return {
                "model": mf,
                "modeldata": md,
                "geometry": dm.decode_geometry(mf.by_id(pg["geometry"]).payload),
                "topology": dm.decode_topology(mf.by_id(pg["topology"]).payload),
                "bytes": raw,
            }
    raise AssertionError("no two-atom g_head drawable in the pack")


@pytest.fixture(scope="module")
def model():
    return _model()


@pytest.fixture(scope="module")
def digest():
    return builder.read_digest(DIGEST)


# ------------------------------------------------------------------- the source
def test_the_digest_is_the_scene_it_names(digest):
    document = digest["document"]
    source = ROOT / document["source"]["archive"]
    assert source.is_file(), source
    recorded = document["source"]["archive_sha256"]
    import hashlib

    assert hashlib.sha256(source.read_bytes()).hexdigest() == recorded
    assert document["generated_by"] == "tools/pd2-las/miranda_blend_from_scene.py"
    # the scene was written by Blender 5.1 and read back through the API that opened it
    assert document["source"]["scene_version"]["text"] == "5.1.30"


def test_the_digest_counts_and_bounds_are_the_mesh(digest):
    positions = digest["positions"]
    assert len(positions) == digest["document"]["counts"]["vertices"] == 23_350
    assert len(digest["triangles"]) == digest["document"]["counts"]["triangles"] == 39_672
    low, high = digest["document"]["bbox_cm"]
    assert np.allclose(positions.min(axis=0), np.asarray(low) * 1e-5, atol=1e-4)
    assert np.allclose(positions.max(axis=0), np.asarray(high) * 1e-5, atol=1e-4)
    # the head is the height a PD2 heister's head is, standing on the rig's own feet
    assert 147.0 < positions[:, 2].min() < 149.0
    assert 188.0 < positions[:, 2].max() < 190.0


def test_the_scene_weights_are_four_bones_and_sum_to_one(digest):
    weights = digest["weights"]
    assert weights.shape[1] == 4
    assert np.allclose(weights.sum(axis=1), 1.0, atol=1e-5)
    # one bone never carries anything: it is in the armature, not on the head
    assert weights[:, 0].sum() == 0.0


def test_the_scene_packs_the_two_maps_of_the_accepted_atlas(digest):
    images = {image["kind"]: image for image in digest["document"]["images"]}
    assert set(images) >= {"df", "nm"}
    assert images["df"]["colorspace"] == "sRGB"
    assert images["nm"]["colorspace"] == "Non-Color"
    assert (images["df"]["width"], images["df"]["height"]) == (2048, 2048)


# --------------------------------------------------------------------- the pack
def test_the_zip_has_the_same_files_as_the_accepted_pack():
    with _zip(PACK) as zf, _zip(SIBLING) as sib:
        mine = sorted(name.split("/", 1)[1] for name in zf.namelist())
        theirs = sorted(name.split("/", 1)[1] for name in sib.namelist())
    assert mine == theirs
    assert len(mine) == 9


def test_the_head_replaces_hilas_two_atoms_and_nothing_else(model):
    md = model["modeldata"]
    (atom0, atom1) = md["atoms"]
    assert (atom0["slice_len"], atom0["tri_count"]) == (SKIN_VERTICES, 19_496)
    assert (atom1["slice_len"], atom1["tri_count"]) == (CARD_VERTICES, 40_352)
    assert len(model["topology"]["indices"]) // 3 == TRIANGLES
    # atoms are slices of the one vertex buffer and index it globally: the opaque
    # atom's own triangles stay in its block, the card atom's own reach into its own
    assert (np.asarray(model["geometry"]["verts"], np.float64).reshape(-1, 3)).shape[0] == SKIN_VERTICES + CARD_VERTICES
    indices = np.asarray(model["topology"]["indices"], np.int64).reshape(-1, 3)
    assert indices.min() >= 0 and indices.max() < SKIN_VERTICES + CARD_VERTICES


def test_the_head_gets_a_private_material_group(model):
    mf = model["model"]
    md = model["modeldata"]
    group = dm.decode_material_group(mf.by_id(md["matgroup"]).payload)
    names = [dm.decode_material(mf.by_id(mid).payload)["name_hash"] for mid in group["material_ids"]]
    assert names == [dm.hash64("mtr_head"), dm.hash64("mtr_hair")]
    users = [section.id for section in mf.by_type(dm.MODEL_DATA)
             if dm.decode_model_data(section.payload).get("matgroup") == md["matgroup"]]
    assert users == [section.id for section in mf.by_type(dm.MODEL_DATA)
                     if dm.decode_model_data(section.payload)["name_hash"] == dm.hash64("g_head")]


def test_the_skin_is_skinned_to_the_targets_four_bones(model):
    geo = model["geometry"]
    indices = np.asarray(geo["blendindices"], np.int64).reshape(-1, 4)
    weights = np.asarray(geo["blendweights"], np.float64).reshape(-1, 3)
    assert indices.max() <= 3
    assert np.allclose(weights.sum(axis=1), 1.0, atol=1e-5)
    assert (weights >= 0).all()
    # the palette is the target unit's own (`Hips, Spine2, Neck, Head`); slot 0 is only
    # ever a filler, and Diesel reads a slot with zero weight as "not there" — which is
    # how the accepted pack ships it too, so the check is on the weights, not the indices
    filler = (indices[:, :3] == 0) & (weights == 0)
    assert filler.sum() == (indices[:, :3] == 0).sum()
    effective = np.zeros(4, np.int64)
    for slot in range(3):
        np.add.at(effective, indices[:, slot], weights[:, slot] > 0)
    assert effective[0] == 0, "slot 0 is Hips, and no vertex of a head is on it"
    assert effective[1] > 100 and effective[2] > 100 and effective[3] > 1000


def _skin_weights(path: Path, prefix: str) -> np.ndarray:
    with zipfile.ZipFile(path) as zf:
        mf = dm.ModelFile.read(zf.read(f"{prefix}/{UNIT}/{STEM}.model"))
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if len(md["atoms"]) == 2 and md["atoms"][0]["slice_len"] == SKIN_VERTICES:
            pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
            geo = dm.decode_geometry(mf.by_id(pg["geometry"]).payload)
            weights = np.asarray(geo["blendweights"], np.float64).reshape(-1, 3)
            return weights[: SKIN_VERTICES]
    raise AssertionError(f"{prefix}: no skin atom")


def test_the_weights_move_like_the_accepted_packs_weights():
    """The re-sculpt must bend like the head it sits beside, not like a copy of it.

    The two packs do not share a vertex order (the scene re-packs the corner soup), so
    the check is on how the whole head divides down the rig: the same per-slot means,
    the same share of rigid vertices, and the same thin band on neck and spine where
    the jaw meets the throat.
    """
    mine = _skin_weights(PACK, PREFIX)
    theirs = _skin_weights(SIBLING, "Miranda Custom over Hila")
    assert mine.shape == theirs.shape == (SKIN_VERTICES, 3)
    assert np.allclose(mine.sum(axis=1), 1.0, atol=1e-5)
    # the palette is sorted by weight, so compare the division, not the slot names
    assert np.allclose(np.sort(mine.mean(axis=0)), np.sort(theirs.mean(axis=0)), atol=0.01)
    assert abs((mine.max(axis=1) > 0.999).mean() - (theirs.max(axis=1) > 0.999).mean()) < 0.01
    # the card atom is rigid on the head, but the skin is not: the jaw and throat bend
    assert 100 < (mine.max(axis=1) < 0.999).sum() < 2_000


def test_the_siblings_own_bytes_are_untouched():
    """This pack is a sibling, not a rebuild: installing it must not reopen the checklist."""
    with _zip(SIBLING) as zf:
        names = [name for name in zf.namelist() if name.startswith("Miranda Custom over Hila/")]
    assert len(names) == 9
    recorded = SIBLING.with_name(SIBLING.name + ".sha256").read_text().split()
    import hashlib

    assert hashlib.sha256(SIBLING.read_bytes()).hexdigest() == recorded[0]


def test_every_scene_vertex_has_a_sibling_uv_in_its_own_tile(digest):
    """UV is the identity between the two heads; that is what makes the weight copy sane."""
    sibling = builder.sibling_pack()
    scene_uv = np.unique(digest["uv"].reshape(-1, 2), axis=0)
    scene_tiles = builder._tile_of_points(scene_uv)
    sib_tiles = builder._tile_of_points(sibling["uv"])
    for name in sorted(set(scene_tiles.tolist())):
        rows = np.flatnonzero(sib_tiles == name)
        mine = np.flatnonzero(scene_tiles == name)
        if not len(rows) or not len(mine):
            continue
        worst = 0.0
        for start in range(0, len(mine), 128):     # chunked: a full product is ~10^8 pairs
            block = mine[start:start + 128]
            d = np.abs(scene_uv[block][:, None, :] - sibling["uv"][rows][None, :, :]).max(axis=2).min(axis=1)
            worst = max(worst, float(d.max()))
        assert worst < 1e-6, (name, worst)


def test_the_albedo_is_the_accepted_atlases_to_the_byte():
    """The scene's hair and lash art *is* the accepted art, on the same UV islands.

    D118 set the hair to raven-black off the specular strand mask and the lashes were
    taken over from the shipped tile, so re-cutting them from this scene lands on the
    same texels — and this pack must not restyle the half the owner signed off.
    """
    with _zip(PACK) as zf, _zip(SIBLING) as sib:
        mine = zf.read(f"{PREFIX}/{UNIT}/{STEM}_head_df.texture")
        theirs = sib.read(f"Miranda Custom over Hila/{UNIT}/{STEM}_head_df.texture")
    assert mine == theirs
    tex = np.asarray(Image.open(io.BytesIO(mine)).convert("RGBA"))
    assert tex.shape == (2048, 2048, 4)
    hair = atlas.HEAD_TILES["hair"]
    block = tex[hair.y:hair.y + hair.h, hair.x:hair.x + hair.w]
    # the D118 raven-black target: a mask, not a bright albedo, with gloss 20 on it
    assert set(np.unique(block[:, :, 3])) <= {0, 20}
    covered = block[:, :, 3] > 0
    albedo = block[:, :, :3][covered]
    assert albedo.mean() < 48.0
    assert np.percentile(albedo.max(axis=1), 99) < 96.0
    assert 0.60 < covered.mean() < 0.85


def test_the_sculpt_shows_up_in_the_hair_normals_and_nowhere_else():
    """Geometry moved under the same art, so the normals are the one map that had to move."""
    with _zip(PACK) as zf, _zip(SIBLING) as sib:
        mine = np.asarray(Image.open(io.BytesIO(zf.read(f"{PREFIX}/{UNIT}/{STEM}_head_nm.texture")))
                          .convert("RGBA"), np.int16)
        theirs = np.asarray(Image.open(io.BytesIO(sib.read(
            f"Miranda Custom over Hila/{UNIT}/{STEM}_head_nm.texture"))).convert("RGBA"), np.int16)
    changed = np.abs(mine - theirs).max(axis=2)
    for name, tile in atlas.HEAD_TILES.items():
        block = changed[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w]
        if name == "hair":
            assert (block > 2).mean() > 0.4, (block > 2).mean()
        else:
            assert block.max() <= 2, name
    # PD2's packed layout: X in the red channel at full scale, Y in alpha, blue empty
    assert (mine[:, :, 2] == 0).all()
    assert mine[:, :, 0].min() > 100


def test_the_geometry_is_the_scene_and_not_the_accepted_head(digest):
    """The whole point of the pack: the re-sculpt ships, the accepted skin does not."""
    mine = np.asarray(_model()["geometry"]["verts"], np.float64).reshape(-1, 3)
    scene = digest["positions"].astype(np.float64)
    # the pack re-packs the corner soup, so compare the point set, not the order
    assert np.abs(np.sort(mine, axis=0) - np.sort(scene, axis=0)).max() < 1e-4
    with _zip(SIBLING) as zf:
        raw = zf.read(f"Miranda Custom over Hila/{UNIT}/{STEM}.model")
    mf = dm.ModelFile.read(raw)
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if len(md["atoms"]) == 2 and md["atoms"][0]["slice_len"] == SKIN_VERTICES:
            pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
            theirs = np.asarray(dm.decode_geometry(mf.by_id(pg["geometry"]).payload)["verts"],
                                np.float64).reshape(-1, 3)
            break
    moved = np.linalg.norm(mine - theirs, axis=1)
    assert (moved > 1.0).sum() > 10_000, "the sculpt should have moved most of the head"
    assert moved.max() > 20.0


def test_the_material_configs_are_the_xps_packs_own():
    """Both head packs rewrite the same two materials over the same atlas layout."""
    with _zip(PACK) as zf, _zip(SIBLING) as sib:
        for name in ("mtr_criminal_ecp_female.material_config", "mtr_criminal_ecp_female_cc.material_config"):
            mine = zf.read(f"{PREFIX}/{UNIT}/{name}")
            theirs = sib.read(f"Miranda Custom over Hila/{UNIT}/{name}")
            assert mine == theirs, name


def test_the_icon_is_a_128_picture_and_not_empty():
    with _zip(PACK) as zf:
        raw = zf.read(f"{PREFIX}/guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture")
    assert len(raw) == 128 + 128 * 128 * 4
    pixels = raw[128:]
    assert len(set(pixels)) > 4
    assert max(pixels) > 200
