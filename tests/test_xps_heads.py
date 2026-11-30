"""The XPS reader, mapper and atlas, and the two head packs they build.

The two source archives are tracked (`references/characters/*.zip`), so these
tests read the real files — no fixture scene is invented, and a change to a
source would fail here rather than in a pack nobody rebuilt.

Two layers:

* `xps.py` / `xps_import.py` / `xps_head_atlas.py` — the format and the space
  conversion, where the interesting failures are silent (a stride one byte off
  still parses; a UV repeat folded the wrong way still renders). The assertions
  are therefore counts and invariants, most of them measured off the shipped
  packs rather than asserted from the source.
* the packs in `dist/` — the invariants every head pack already promises (three
  weights summing to one, parents first, atoms inside their own vertex block,
  identity material mapping for a private group), checked through the codec.
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "pd2-las"))
sys.path.insert(0, str(REPO / "tools" / "pd2-port"))

import diesel_model as dm  # noqa: E402
import xps  # noqa: E402
import xps_head_atlas as atlas  # noqa: E402
import build_xps_head_mods as builder  # noqa: E402
import xps_head_plans as plans  # noqa: E402
import xps_import as xi  # noqa: E402

GERALT_ZIP = REPO / "references" / "characters" / "Geralt armor set.zip"
MIRANDA_ZIP = REPO / "references" / "characters" / "Miranda Lawson Custom Outfit.zip"


@pytest.fixture(scope="module")
def geralt() -> xps.XpsModel:
    return plans.GERALT_ARMOR.scene_object().model


@pytest.fixture(scope="module")
def miranda() -> xps.XpsModel:
    return plans.MIRANDA_CUSTOM.scene_object().model


@pytest.fixture(scope="module")
def geralt_parts():
    return plans.build_parts(plans.GERALT_ARMOR)


@pytest.fixture(scope="module")
def miranda_parts():
    return plans.build_parts(plans.MIRANDA_CUSTOM)


# --- the reader -----------------------------------------------------------------------------

def test_the_two_scenes_are_the_versions_the_plans_assume(geralt, miranda):
    # Geralt was written by 2.15 (fixed four weights), Miranda by 3.15 (a count per vertex).
    assert geralt.version == (2, 15)
    assert miranda.version == (3, 15)
    assert (geralt.has_tangents, miranda.has_tangents) == (False, False)
    assert (geralt.variable_weights, miranda.variable_weights) == (False, True)


def test_the_bone_and_mesh_tables_match_the_scene_headers(geralt, miranda):
    assert len(geralt.bones) == 222
    assert len(geralt.meshes) == 27
    assert len(miranda.bones) == 129
    assert len(miranda.meshes) == 14
    assert geralt.bones[0]["name"] == "root ground"
    assert geralt.bones[0]["parent"] == -1


def test_the_reader_consumes_almost_the_whole_file(geralt, miranda):
    """A stride or an element count that is off shows up here first.

    Both files end with a 97-byte trailer the reader does not interpret (the
    scene's `Generic_Item.mesh` XML and checksums); everything before it is
    parsed. An error of one byte per vertex would land megabytes away.
    """
    for model in (geralt, miranda):
        assert model.size - model.bytes_read == 97


def test_every_triangle_indexes_a_vertex_of_its_own_mesh(miranda):
    for mesh in miranda.meshes:
        assert mesh.triangles.max() < len(mesh.positions), mesh.name
        assert mesh.triangles.min() >= 0, mesh.name


def test_weights_are_normalised_and_variable_where_the_format_says_so(miranda):
    """Miranda's scene carries up to 11 weights per vertex: no four-slot assumption survives it."""
    counts = np.concatenate([mesh.weight_count for mesh in miranda.meshes])
    assert counts.min() >= 1
    assert counts.max() > 4                 # measured: 11 on `25_leipantsubk`
    for mesh in miranda.meshes:
        sums = mesh.bone_weight.sum(axis=1)
        assert np.allclose(sums, 1.0, atol=1e-3), mesh.name


def test_non_finite_normals_are_repaired_at_the_reader(geralt):
    """`41_hair 03` stores six (NaN, NaN, NaN) normals; nothing downstream should see them."""
    for mesh in geralt.meshes:
        assert np.isfinite(mesh.normals).all(), mesh.name
        lengths = np.linalg.norm(mesh.normals, axis=1)
        assert np.allclose(lengths, 1.0, atol=0.35), mesh.name


def test_a_missing_header_field_is_an_error_not_a_guess():
    with pytest.raises(xps.XpsFormatError):
        xps.read_bytes(b"not an xps file at all")


def test_the_three_texture_slots_are_named_the_way_each_scene_names_them(geralt, miranda):
    face = next(m for m in geralt.meshes if m.name.startswith("40_geralt head"))
    assert face.texture(0) == "h_01_mg__geralt_d01.tga"
    assert face.slot("_n01") == "h_01_mg__geralt_n01.tga"
    assert face.render_group == 0           # the trailing `_0.1_16_16`
    mface = next(m for m in miranda.meshes if m.name.startswith("24_MirandaFace"))
    assert mface.slot("_norm") == "HMF_HED_PROMiranda_Face_Norm.png"
    assert mface.texture(1) == "light.png"


# --- the map into Diesel space --------------------------------------------------------------

def test_the_map_is_minus_x_then_z_then_y_times_ten(geralt):
    """One known vertex, mapped by hand: XPS is Y-up, Diesel is Z-up in centimetres."""
    mesh = next(m for m in geralt.meshes if m.name.startswith("4_geralt eye"))
    part = xi.map_part(
        mesh,
        xi.HeadAtlasTile(0, 0, 512, 512),
        scale=1.0,
        translation=np.zeros(3),
        drop_triangles=False,
    )
    # the part drops unused vertices, so compare the bounding boxes of the map itself
    raw = np.stack([-mesh.positions[:, 0], mesh.positions[:, 2], mesh.positions[:, 1]], axis=1) * 100.0
    assert np.allclose(part.positions.min(axis=0), raw.min(axis=0), atol=1e-4)
    assert np.allclose(part.positions.max(axis=0), raw.max(axis=0), atol=1e-4)
    # the eyes sit at head height and in front of the neck, in Diesel terms
    assert 170.0 < part.positions[:, 2].mean() < 180.0
    assert part.positions[:, 1].mean() > 0.0


def test_the_fit_lands_every_head_on_the_pack_eye_pair(geralt_parts, miranda_parts):
    """Both packs put the eyeballs 6.1 cm apart at z 174.9, the value the shipped packs use."""
    for plan in (plans.GERALT_ARMOR, plans.MIRANDA_CUSTOM):
        fit = plan.check_fit(plan.scene_object())
        assert fit["ipd"] == pytest.approx(6.1, abs=1e-3)
        assert fit["eye_z"] == pytest.approx(174.9, abs=1e-3)
        assert fit["eye_y"] == pytest.approx(15.5, abs=1e-3)
        # the resulting skull height: the shipped heads measure 186.9 and 188.2
        assert 183.0 < fit["crown_z"] < 190.0


def test_a_zero_width_eye_pair_is_rejected_rather_than_divided_by():
    with pytest.raises(ValueError):
        xi.similarity_from_eyes(
            np.zeros(3), np.zeros(3), np.array([-3.0, 0, 0]), np.array([3.0, 0, 0])
        )


def test_uv_repeats_are_folded_inside_their_tile(geralt_parts, miranda_parts):
    """The atlas has one copy of each map and a hard border; no kept UV may leave [0, 1]."""
    for mesh, images, parts, scale, translation in (geralt_parts, miranda_parts):
        assert mesh["uvs"].min() >= -1e-6
        assert mesh["uvs"].max() <= 1.0 + 1e-6
        for part in parts:
            lo, hi = part.uvs.min(axis=0), part.uvs.max(axis=0)
            assert lo[0] >= -1e-6 and lo[1] >= -1e-6, part.mesh
            assert hi[0] <= 1.0 + 1e-6 and hi[1] <= 1.0 + 1e-6, part.mesh


def test_the_eye_mesh_really_does_repeat_its_texture(geralt):
    """Four copies of the eye image share one mesh; that is *why* the fold exists."""
    mesh = next(m for m in geralt.meshes if m.name.startswith("4_geralt eye"))
    uv = mesh.uv[:, 0]
    assert uv.min() < -1.0 and uv.max() > 1.5


def test_winding_is_reversed_once(geralt_parts):
    """XPS winds clockwise seen from outside; every part comes out positive-volume."""
    mesh, images, parts, scale, translation = geralt_parts
    verts, tris = mesh["verts"], mesh["tris"]
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    volume = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0
    assert volume > 0, "the merged soup is inside out"
    # and the vertex normals agree with the triangle winding overall
    normals = mesh["normals"]
    geometric = np.cross(b - a, c - a)
    agree = (geometric * (normals[tris[:, 0]] + normals[tris[:, 1]] + normals[tris[:, 2]])).sum(axis=1)
    assert (agree > 0).mean() > 0.9


# --- the atlas ------------------------------------------------------------------------------

def test_the_tile_table_has_no_overlap_and_sits_on_the_block_grid():
    atlas.check_tiles(atlas.HEAD_TILES)
    covered = sum(t.w * t.h for t in atlas.HEAD_TILES.values())
    assert covered < atlas.SIZE ** 2     # there is slack for mip bleed
    assert set(atlas.HEAD_TILES) >= {"face", "eyes", "hair", "lashes", "neck"}


def test_an_overlapping_tile_table_is_refused():
    bad = {"a": atlas.Tile(0, 0, 512, 512), "b": atlas.Tile(256, 256, 512, 512)}
    with pytest.raises(ValueError, match="overlap"):
        atlas.check_tiles(bad)


def test_the_cutout_half_is_binary_and_the_opaque_half_keeps_its_gloss():
    images = {name: np.full((t.h, t.w, 4), 200, np.uint8) for name, t in atlas.HEAD_TILES.items()}
    images["lashes"][:, :, 3] = np.where(np.arange(images["lashes"].shape[1]) % 2, 255, 0)
    out = atlas.build(atlas.HEAD_TILES, images, normal=False, cutout_tiles={"hair", "lashes"})
    lashes = atlas.HEAD_TILES["lashes"]
    alpha = out[lashes.y:lashes.y + lashes.h, lashes.x:lashes.x + lashes.w, 3]
    assert set(np.unique(alpha)) <= {0, 255}
    face = atlas.HEAD_TILES["face"]
    assert out[face.y:face.y + face.h, face.x:face.x + face.w, 3].max() <= 28


def test_a_normal_atlas_is_in_the_diesel_layout():
    images = {name: np.full((t.h, t.w, 4), [128, 128, 255, 255], np.uint8)
              for name, t in atlas.HEAD_TILES.items()}
    out = atlas.build(atlas.HEAD_TILES, images, normal=True)
    assert out[:, :, 0].min() == 255      # red unused
    assert out[:, :, 2].max() == 0        # blue unused


def test_the_encoded_atlas_is_a_full_mipmapped_bc3():
    images = {name: np.full((t.h, t.w, 4), 160, np.uint8) for name, t in atlas.HEAD_TILES.items()}
    data = atlas.encode(atlas.build(atlas.HEAD_TILES, images, normal=False,
                                    cutout_tiles={"hair", "lashes"}))
    assert data[:4] == b"DDS "
    assert data[84:88] == b"DXT5"
    import struct

    height, width = struct.unpack_from("<II", data, 12)
    assert (width, height) == (atlas.SIZE, atlas.SIZE)
    assert struct.unpack_from("<I", data, 28)[0] == 12     # 2048 -> 1 is twelve levels


# --- the packs ------------------------------------------------------------------------------

def _head(model_bytes: bytes, draw: str = "g_head") -> tuple[dict, dict, dm.ModelFile]:
    mf = dm.ModelFile.read(model_bytes)
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if md.get("name_hash") != dm.hash64(draw):
            continue
        pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
        return md, dm.decode_geometry(mf.by_id(pg["geometry"]).payload), mf
    raise AssertionError(f"no {draw} drawable")


def _model_member(zip_path: Path) -> bytes:
    with zipfile.ZipFile(zip_path) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".model") and "menu" not in n)
        return zf.read(name)


@pytest.fixture(scope="module")
def pack_models() -> dict[str, tuple[dict, dict, dm.ModelFile]]:
    packs = {
        name: REPO / "dist" / group / f"{name}.zip"
        for name, group in (("Geralt_Armor_over_Rust", "Geralt"),
                            ("Miranda_Custom_over_Hila", "Miranda"))
    }
    for path in packs.values():
        if not path.is_file():
            pytest.skip(f"{path.name} is not built; run make -sC tools/pd2-las xps_heads")
    return {name: _head(_model_member(path)) for name, path in packs.items()}


def test_both_packs_carry_two_atoms_one_per_material(pack_models):
    for name, (md, gd, mf) in pack_models.items():
        atoms = md["atoms"]
        assert len(atoms) == 2, name
        assert [a["material_id"] for a in atoms] == [0, 1], name
        assert all(a["slice_len"] > 0 and a["tri_count"] > 0 for a in atoms), name
        group = dm.decode_material_group(mf.by_id(md["matgroup"]).payload)
        names = {dm.decode_material(mf.by_id(i).payload)["name_hash"] for i in group["material_ids"]}
        # Both packs draw their masked atom with `mtr_hair`: hair and lashes share
        # one atlas, and a second material would need a third atom for nothing.
        assert names == {dm.hash64("mtr_head"), dm.hash64("mtr_hair")}, name


def test_every_atom_indexes_only_its_own_vertex_block(pack_models):
    for name, (md, gd, mf) in pack_models.items():
        pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
        indices = np.asarray(dm.decode_topology(mf.by_id(pg["topology"]).payload)["indices"])
        cursor = 0
        for atom in md["atoms"]:
            block = indices[cursor:cursor + atom["tri_count"] * 3]
            assert block.min() >= atom["base_vertex"], name
            assert block.max() < atom["base_vertex"] + atom["slice_len"], name
            cursor += atom["tri_count"] * 3
        assert cursor == len(indices), name


def test_the_heads_have_three_weights_that_sum_to_one(pack_models):
    for name, (md, gd, mf) in pack_models.items():
        weights = np.asarray(gd["blendweights"], np.float64)
        assert weights.shape[1] == 3, name
        assert np.allclose(weights.sum(axis=1), 1.0, atol=1e-5), name
        assert weights.min() >= 0.0, name


def test_the_neck_is_weighted_to_the_bones_above_it(pack_models):
    """Low vertices follow a lower bone than high ones — the blend runs the right way."""
    for name, (md, gd, mf) in pack_models.items():
        verts = np.asarray(gd["verts"], np.float64)
        indices = np.asarray(gd["blendindices"]).reshape(len(verts), -1)
        low = verts[:, 2] < np.percentile(verts[:, 2], 5)
        assert (indices[low, 0] < indices[:, 0].max()).mean() > 0.5, name


def test_every_material_the_head_names_is_declared_and_reads_the_atlas(pack_models):
    """A material group that names a material the config does not declare renders untextured."""
    stem = {"Geralt_Armor_over_Rust": "npc_criminal_wild_1",
            "Miranda_Custom_over_Hila": "npc_criminal_ecp_female"}
    # `Geralt_Armor_over_Rust` carries the heist, `_cc` and the Safe House (chill) copy,
    # the same three files the L4D2-era Rust pack ships.
    expected = {"Geralt_Armor_over_Rust": 3, "Miranda_Custom_over_Hila": 2}
    packs = {"Geralt_Armor_over_Rust": REPO / "dist" / "Geralt" / "Geralt_Armor_over_Rust.zip",
             "Miranda_Custom_over_Hila": REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila.zip"}
    for name, (md, gd, mf) in pack_models.items():
        ids = dm.decode_material_group(mf.by_id(md["matgroup"]).payload)["material_ids"]
        wanted = {dm.decode_material(mf.by_id(i).payload)["name_hash"] for i in ids}
        prefix = "mtr_criminal_wild_1" if name.startswith("Geralt") else "mtr_criminal_ecp_female"
        with zipfile.ZipFile(packs[name]) as zf:
            configs = [n for n in zf.namelist()
                       if n.rsplit("/", 1)[-1] in (f"{prefix}.material_config",
                                                   f"{prefix}_cc.material_config")]
            assert len(configs) == expected[name], (name, configs)
            for member in configs:
                text = zf.read(member).decode("utf-8", "ignore")
                for block in re.findall(r'<material\s[^>]*name="mtr_([a-z_]+)"[^>]*>(.*?)</material>',
                                        text, re.DOTALL):
                    if dm.hash64(f"mtr_{block[0]}") not in wanted:
                        continue
                    assert f"/{stem[name]}_head_df" in block[1], (name, member, block[0])
                    assert f"/{stem[name]}_head_nm" in block[1], (name, member, block[0])


def test_both_packs_are_heads_only(pack_models):
    """Neither may ship a body, an outfit or a voice: the tallest-z vertices are all head height."""
    for name, (md, gd, mf) in pack_models.items():
        verts = np.asarray(gd["verts"], np.float64)
        assert verts[:, 2].min() > 140.0, f"{name} reaches below the neck"
        assert verts[:, 2].max() > 184.0, f"{name} does not reach the crown"

def test_the_lash_fan_keeps_vanillas_own_coverage():
    """A lash fan is a spray of strands: a low cutout threshold closes the gaps.

    Measured against the game's own lashes: Hila's shipped `lashes_df` carries
    0.231 of its 256² tile at or above 64 of 255. Cut at 0.25 the XPS fan keeps
    0.302 (it reads as one card, the 2026-11-29 report); cut at 0.5 it keeps
    0.232, which is vanilla's own number.
    """
    plan = plans.MIRANDA_CUSTOM
    mesh, images, parts, scale, translation = plans.build_parts(plan)
    atlas_arr = builder._diffuse_atlas(plan, images)
    tile = atlas.HEAD_TILES["lashes"]
    cut = atlas_arr[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w, 3]
    coverage = (cut > 0).mean()
    assert 0.20 <= coverage <= 0.26, f"lash coverage {coverage:.3f}, vanilla Hila's is 0.231"

    loose = atlas.build(atlas.HEAD_TILES, images, normal=False,
                        cutout_tiles={"hair", "lashes"}, cutout_coverage=0.25)
    loose_cut = loose[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w, 3]
    assert (loose_cut > 0).mean() > coverage + 0.05, "the 0.25 cut keeps more than the 0.5 one"


def test_the_crushed_card_art_is_lifted_without_stopping_being_black():
    """Her cards arrive near-black; a lift has to leave them black (the 2026-11-29 report).

    The authored hair tile never leaves 0..36 (p50 6/4/3) and the lash art is
    exactly (0, 0, 0). Both are lifted onto a range where a specular lobe has
    structure to modulate, but the hair stays unmistakably black — the owner asked
    for less glare, not a colour change — and the lashes take vanilla's own lash
    albedo, because no multiplicative remap can move a texel that is exactly 0.
    """
    plan = plans.MIRANDA_CUSTOM
    mesh, images, parts, scale, translation = plans.build_parts(plan)
    dressed = builder.dress_cards(images, plan.card_art)

    hair = dressed["hair"]
    covered = hair[..., 3] > 0
    p50 = np.percentile(hair[..., :3][covered], 50)
    assert 18 <= p50 <= 45, p50
    assert np.percentile(hair[..., :3][covered], 99) <= 80, "the hair stopped being black"
    assert np.array_equal(dressed["hair"][..., 3], images["hair"][..., 3]), "the alpha is the cutout"

    lash = dressed["lashes"]
    colours = np.unique(lash[..., :3][lash[..., 3] > 0].reshape(-1, 3), axis=0)
    assert colours.tolist() == [[16, 12, 8]], colours      # vanilla Hila's own lash albedo


def test_miranda_eyes_come_from_supplied_override_zip():
    """`Miranda_Custom_over_Hila` wears `references/textures/Miranda_Eyes_Diff.zip` (PR #101, D118)."""
    import io
    from PIL import Image

    plan = plans.MIRANDA_CUSTOM
    assert plan.texture_overrides.get("eyes") == (
        "references/textures/Miranda_Eyes_Diff.zip",
        "Miranda_Eyes_Diff.png",
    )
    _, images, _, _, _ = plans.build_parts(plan)
    scene = plan.scene_object()
    scene_eye = atlas.fit_image(
        scene.texture(scene.mesh("24_MirandaEyes").texture(0)),
        (atlas.HEAD_TILES["eyes"].w, atlas.HEAD_TILES["eyes"].h),
    )
    assert not np.array_equal(images["eyes"][..., :3], scene_eye[..., :3])
    # The supplied texture paints a bright white catchlight (> 245) absent from the XPS eye.
    assert int(images["eyes"][..., :3].max()) >= 245

    pack_zip = REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila.zip"
    if not pack_zip.is_file():
        pytest.skip("Miranda_Custom_over_Hila.zip is not built")
    with zipfile.ZipFile(pack_zip) as zf:
        df_bytes = zf.read(next(n for n in zf.namelist() if n.endswith("_head_df.texture")))
    df_rgba = np.asarray(Image.open(io.BytesIO(df_bytes)).convert("RGBA"))
    et = atlas.HEAD_TILES["eyes"]
    eye_tile = df_rgba[et.y:et.y + et.h, et.x:et.x + et.w, :3]
    assert int(eye_tile.max()) >= 235


def test_miranda_hair_stays_raven_black_and_matte_across_mips():
    """Kill the wet-plastic glare and D114 brown shift on Miranda's hair (D118)."""
    import dds

    plan = plans.MIRANDA_CUSTOM
    _, images, _, _, _ = plans.build_parts(plan)
    dressed = builder.dress_cards(images, plan.card_art)
    hair = dressed["hair"]
    covered = hair[..., 3] >= 64
    rgb = hair[..., :3][covered].astype(np.int32)
    # Neutral raven-black (matching Scalp_Diff), not D114's 2.3:1.0 chestnut brown:
    assert int(np.percentile(rgb[:, 0] - rgb[:, 2], 95)) <= 6
    assert float(rgb.std()) >= 3.5, "strand relief from HMF_HIR_PROMiranda_Spec.tga must survive"

    pack_zip = REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila.zip"
    if not pack_zip.is_file():
        pytest.skip("Miranda_Custom_over_Hila.zip is not built")
    with zipfile.ZipFile(pack_zip) as zf:
        df_bytes = zf.read(next(n for n in zf.namelist() if n.endswith("_head_df.texture")))
        nm_bytes = zf.read(next(n for n in zf.namelist() if n.endswith("_head_nm.texture")))

    # Check BC3-decoded cutout alpha & coverage across mips 0..4: alpha must stay <= 28
    # (matte gloss, not 255 mirror plastic) while covered texels stay >= 18 (> alpha_ref 12.75).
    ht = atlas.HEAD_TILES["hair"]
    lt = atlas.HEAD_TILES["lashes"]
    off = 128
    for lvl in range(5):
        sz = 2048 >> lvl
        nbytes = (sz // 4) * (sz // 4) * 16
        mip = dds.decode_dxt5(df_bytes[off:off + nbytes], sz, sz)
        off += nbytes
        h_a = mip[ht.y >> lvl:(ht.y + ht.h) >> lvl, ht.x >> lvl:(ht.x + ht.w) >> lvl, 3]
        l_a = mip[lt.y >> lvl:(lt.y + lt.h) >> lvl, lt.x >> lvl:(lt.x + lt.w) >> lvl, 3]
        assert set(np.unique(h_a).tolist()) == {0, 20}, f"mip {lvl} hair alpha: {np.unique(h_a)}"
        assert set(np.unique(l_a).tolist()) == {0, 20}, f"mip {lvl} lash alpha: {np.unique(l_a)}"
        assert 0.68 <= float((h_a >= 13).mean()) <= 0.85
        assert 0.20 <= float((l_a >= 13).mean()) <= 0.38

    nm0 = dds.decode_dxt5(nm_bytes[128:128 + 512 * 512 * 16], 2048, 2048)
    nm_hair = nm0[ht.y:ht.y + ht.h, ht.x:ht.x + ht.w]
    assert float(nm_hair[..., 3].std()) <= 6.5


def test_miranda_tangents_are_orthonormal(pack_models):
    """Miranda's hair cards had sheared tangents (`max|U·V| = 0.9999`); D118 orthonormalizes them."""
    md, gd, _ = pack_models["Miranda_Custom_over_Hila"]
    n = np.asarray(gd["normals"], np.float64)
    u = np.asarray(gd["uvdir_u"], np.float64)
    v = np.asarray(gd["uvdir_v"], np.float64)
    for atom in md["atoms"]:
        sl = slice(atom["base_vertex"], atom["base_vertex"] + atom["slice_len"])
        assert float(np.abs((u[sl] * v[sl]).sum(axis=1)).max()) <= 0.02
        assert float(np.abs((n[sl] * u[sl]).sum(axis=1)).max()) <= 0.02
        assert float(np.abs((n[sl] * v[sl]).sum(axis=1)).max()) <= 0.02



class _StubScene:
    """The two things `dress_cards` asks of a scene: a texture and a close."""

    def __init__(self):
        self.closed = 0

    def texture(self, name):
        from PIL import Image
        return Image.fromarray(np.full((4, 4, 4), 90, dtype=np.uint8), "RGBA")

    def close(self):
        self.closed += 1


def _one_tile_art():
    return {"hair": {"spec": "spec.png", "spec_archive": "opened-here.zip",
                     "base": 20, "spec_gain": 1.0, "lum_gain": 1.0}}


def test_dress_cards_removes_the_archive_it_opened_from_the_callers_dict(monkeypatch):
    """A scene this call opened must not be left behind closed in `scenes`.

    Closing it is not enough: the caller's dict would still hold it, and its next
    reuse would read from a closed archive (or silently re-open a second handle).
    """
    stub = _StubScene()
    monkeypatch.setattr(xi.XpsScene, "open", classmethod(lambda cls, path: stub))
    scenes: dict = {}
    images = {"hair": np.full((4, 4, 4), 10, dtype=np.uint8)}
    builder.dress_cards(images, _one_tile_art(), scenes)
    assert stub.closed == 1
    assert scenes == {}, "a closed scene was left in the caller's dict"


def test_dress_cards_keeps_the_scene_the_caller_handed_in(monkeypatch):
    """The caller owns what it passed: it stays in the dict and stays open."""
    def _no_open(cls, path):
        raise AssertionError("re-opened an archive the caller already provided")

    monkeypatch.setattr(xi.XpsScene, "open", classmethod(_no_open))
    mine = _StubScene()
    scenes = {"opened-here.zip": mine}
    images = {"hair": np.full((4, 4, 4), 10, dtype=np.uint8)}
    builder.dress_cards(images, _one_tile_art(), scenes)
    assert mine.closed == 0
    assert scenes == {"opened-here.zip": mine}
