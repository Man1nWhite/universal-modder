"""`dist/Miranda/Miranda Lawson_over_Hila.7z`: the owner's Blender-sculpted Miranda head over Hila.

The pack builds from the tracked mesh digest `references/miranda_v2/head_v2.json` (extracted
from `references/characters/Miranda.blend`) through the v2 head library
(`tools/build_miranda_v2_mod.py`: `read_mesh`, `scene_atoms`, `clear_hair_neck_and_collar`,
`upright_neck_normals`, `match_skin_tone_to_honoka`, `level_neck_tone`) and reuses the D118
Miranda atlas pipeline (`xps_head_plans.MIRANDA_CUSTOM` + `build_xps_head_mods`), replacing
only the `face` tile of the normal atlas with `references/textures/HMF_HED_PROMiranda_Face_Norm.png`
(D123/D137). These tests cover:

* **the Diesel `.model` & XML invariants** — exact 9-file Hila layout, opaque contoured
  `mtr_head` + `ALPHA_MASKED` (`alpha_ref=0.05`) `mtr_hair`, collapsed vanilla hair meshes
  (`g_hair_mask_off`/`on`), global topology indices, double-sided `atom1` (`40,352` tris),
  three normalized skin weights (`bone_offset=1`, `jaw_lift=7.5`), and orthonormal tangents;
* **what changed vs `Miranda_Custom_over_Hila`** — `mat0` (face, eyes, scalp, neck) stays
  at the exact D118 landmark envelope while `mat1` hair flares outward/backward outside Hila's
  collar and shoulders (`x`, `-y`) without `break_hair_at_collar`, and `clear_hair_neck_and_collar`
  plus `match_skin_tone_to_honoka` (D125) match Miranda's skin to `OfficeSuite_over_Bunny` (`L_3.dds`)
  and clear both the neck (including under head rotation) and the white shirt collar;
* **the v3 face-normal tile** — the `face` tile carries the supplied PNG (`pd2_normal_channels`,
  invert Y, PCF-compressed) and every other normal tile matches the v1/XPS atlas;
* **textures, icon & GLB round-trip** — matte cutout gloss (`alpha=20`), the owner's edited
  menu icon (D141), `model_to_glb` exportability, and `--check` immutability.
"""
from __future__ import annotations

import io
import re
import subprocess
import sys
import tempfile
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_xps_head_mods as bxps  # noqa: E402
import diesel_model as dm  # noqa: E402
import dds as dds_port  # noqa: E402
import model_to_glb  # noqa: E402
import sevenzip_pack  # noqa: E402
import xps_head_atlas as atlas_mod  # noqa: E402
import xps_head_plans as plans  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

V3_PACK = dist_path(ROOT, "Miranda Lawson_over_Hila.7z")
V3_PREFIX = "Miranda Lawson over Hila"
ICON_KEY = "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture"
STEM = "npc_criminal_ecp_female"
HILA_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
EXPECTED_FILES = {
    ICON_KEY,
    f"{HILA_DIR}/{STEM}.model",
    f"{HILA_DIR}/{STEM}_menu.model",
    f"{HILA_DIR}/{STEM}.object",
    f"{HILA_DIR}/{STEM}_menu.object",
    f"{HILA_DIR}/mtr_criminal_ecp_female.material_config",
    f"{HILA_DIR}/mtr_criminal_ecp_female_cc.material_config",
    f"{HILA_DIR}/{STEM}_head_df.texture",
    f"{HILA_DIR}/{STEM}_head_nm.texture",
}
EDITED_ICONS = ROOT / "references/textures/Head_Menu_Icons_Edited.zip"
FACE_NORM_PNG = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"


@lru_cache(maxsize=1)
def _members(path: Path = V3_PACK) -> dict[str, bytes]:
    with sevenzip_pack.Archive(path) as zf:
        return {name.removeprefix(f"{V3_PREFIX}/"): zf.read(name) for name in zf.namelist()}


def _g_head(model_bytes: bytes) -> dict:
    mf = dm.ModelFile.read(model_bytes)
    want = dm.hash64("g_head")
    for s in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(s.payload)
        if md.get("version") == 3 and md.get("atoms") and md.get("name_hash") == want:
            gp = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
            geo = dm.decode_geometry(mf.by_id(gp["geometry"]).payload)
            topo = dm.decode_topology(mf.by_id(gp["topology"]).payload)
            sb = dm.decode_skinbones(mf.by_id(md["skinbones"]).payload)
            mg = dm.decode_material_group(mf.by_id(md["matgroup"]).payload)
            return {
                "md": md,
                "geo": geo,
                "topo": np.asarray(topo["indices"], np.int64),
                "sb": sb,
                "mg": mg,
                "verts": np.asarray(geo["verts"], np.float64),
                "normals": np.asarray(geo["normals"], np.float64),
                "uv0": np.asarray(geo["uv0"], np.float64),
                "uvdir_u": np.asarray(geo["uvdir_u"], np.float64),
                "uvdir_v": np.asarray(geo["uvdir_v"], np.float64),
                "bi": np.asarray(geo["blendindices"], np.int64),
                "bw": np.asarray(geo["blendweights"], np.float64),
            }
    raise AssertionError("g_head not found in model")


def test_check_is_clean() -> None:
    res = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_miranda_v3_mod.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr


def test_pack_is_tracked_and_matches_sidecar():
    assert V3_PACK.is_file(), f"{V3_PACK.relative_to(ROOT)} is missing"
    verify_checksum(V3_PACK, ROOT)
    assert make_target(V3_PACK.stem) == "miranda_v3"


def test_zip_inventory_and_material_configs():
    files = _members()
    assert set(files) == EXPECTED_FILES
    with sevenzip_pack.Archive(V3_PACK) as zf:
        assert all(name.startswith(f"{V3_PREFIX}/") for name in zf.namelist())

    for cfg in (
        f"{HILA_DIR}/mtr_criminal_ecp_female.material_config",
        f"{HILA_DIR}/mtr_criminal_ecp_female_cc.material_config",
    ):
        text = files[cfg].decode("utf-8")
        assert 'name="mtr_head"' in text
        assert "CONTOUR:DIFFUSE_TEXTURE:NORMALMAP:RL_PLAYERS:SKINNED_3WEIGHTS" in text
        assert 'name="mtr_hair"' in text
        assert "ALPHA_MASKED:DIFFUSE_TEXTURE:EXTERNAL_ALPHA_REF:NORMALMAP:SKINNED_3WEIGHTS" in text
        assert 'name="alpha_ref"' in text and 'value="0.05"' in text

    for obj_name in (f"{HILA_DIR}/{STEM}.object", f"{HILA_DIR}/{STEM}_menu.object"):
        text = files[obj_name].decode("utf-8")
        assert re.search(r'<object\s+name="g_hair_mask_off"\s+enabled="false"', text)
        assert re.search(r'<object\s+name="g_hair_mask_on"\s+enabled="false"', text)


def test_model_atoms_skinning_and_orthonormal_tangents():
    files = _members()
    for rel in (f"{HILA_DIR}/{STEM}.model", f"{HILA_DIR}/{STEM}_menu.model"):
        head = _g_head(files[rel])
        atoms = head["md"]["atoms"]
        assert len(atoms) == 2
        assert atoms[0]["tri_count"] == 19496
        assert atoms[1]["tri_count"] == 40352  # double-sided 20,176 hair + lash tris
        assert atoms[0]["base_vertex"] == 0
        assert atoms[1]["base_vertex"] == 10275
        assert len(head["verts"]) == 23350

        # Global topology indices stay inside each atom's vertex span
        a0_tris = head["topo"][atoms[0]["base_index"]:atoms[0]["base_index"] + atoms[0]["tri_count"] * 3]
        a1_tris = head["topo"][atoms[1]["base_index"]:atoms[1]["base_index"] + atoms[1]["tri_count"] * 3]
        assert 0 <= a0_tris.min() and a0_tris.max() < 10275
        assert 10275 <= a1_tris.min() and a1_tris.max() < 23350

        # SkinWeights sum to 1.0, bone_offset=1, lower shoulder/back hair anchored to Spine2
        assert np.allclose(head["bw"].sum(axis=1), 1.0, atol=0.02)
        low_back_hair = (head["verts"][10275:, 2] < 155.0) & (head["verts"][10275:, 1] < 5.0)
        assert low_back_hair.any()
        assert np.all(head["bi"][10275:][low_back_hair, 0] == 1)
        assert np.all(head["bw"][10275:][low_back_hair, 0] > 0.9)

        # Orthonormal tangents (D118)
        u_dot_v = np.abs((head["uvdir_u"] * head["uvdir_v"]).sum(axis=1))
        n_dot_u = np.abs((head["normals"] * head["uvdir_u"]).sum(axis=1))
        n_dot_v = np.abs((head["normals"] * head["uvdir_v"]).sum(axis=1))
        assert u_dot_v.max() <= 0.02 and n_dot_u.max() <= 0.02 and n_dot_v.max() <= 0.02

        # Vanilla Hila hair masks are collapsed to a 3-vertex dummy triangle
        mf = dm.ModelFile.read(files[rel])
        for hair_name in ("g_hair_mask_off", "g_hair_mask_on"):
            want = dm.hash64(hair_name)
            for s in mf.by_type(dm.MODEL_DATA):
                md = dm.decode_model_data(s.payload)
                if md.get("version") == 3 and md.get("name_hash") == want:
                    gp = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
                    geo = dm.decode_geometry(mf.by_id(gp["geometry"]).payload)
                    assert geo["vert_count"] == 3


@lru_cache(maxsize=1)
def _v1_members() -> dict[str, bytes]:
    """The v1 XPS intermediate (`Miranda_Custom_over_Hila`), the baseline these tests diff against."""
    with sevenzip_pack.Archive(bxps.ensure_miranda_custom()) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


def test_face_unchanged_and_hair_sculpted_outside_collar_vs_v1():
    v1 = _g_head(_v1_members()[f"{HILA_DIR}/{STEM}.model"])
    v3 = _g_head(_members()[f"{HILA_DIR}/{STEM}.model"])

    # Face/eyes/scalp/neck (atom0) stays at the exact same landmark positions as v1
    assert np.allclose(v3["verts"][:10275], v1["verts"][:10275], atol=0.05)

    # Hair (atom1) is sculpted significantly wider in X and deeper in -Y outside the collar
    h1 = v1["verts"][10275:]
    h3 = v3["verts"][10275:]
    assert h3[:, 0].min() < h1[:, 0].min() - 2.5
    assert h3[:, 0].max() > h1[:, 0].max() + 2.5
    assert h3[:, 1].min() < h1[:, 1].min() - 4.5


def test_diffuse_atlas_cutout_alpha_and_icon():
    files = _members()
    with Image.open(io.BytesIO(files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as df_im:
        assert df_im.size == (2048, 2048)
        alpha = np.asarray(df_im.convert("RGBA"))[:, :, 3]
    # Hair & lash cutout tiles sit in the bottom half (y >= 1024) with matte gloss alpha <= 28
    bottom = alpha[1024:, :]
    nonzero = bottom[bottom > 0]
    assert nonzero.size > 1000 and nonzero.max() <= 28

    # D141: the owner's edited menu icon, byte for byte from the edited archive
    icon = files[ICON_KEY]
    assert icon[:4] == b"DDS " and icon[84:88] == b"DXT5"
    with zipfile.ZipFile(EDITED_ICONS) as zf:
        assert icon == zf.read("Miranda Lawson_over_Hila.dds")


def test_face_normal_tile_is_the_supplied_png_and_the_rest_matches_v1():
    """D123/D137: only the `face` tile of the normal atlas is replaced by the supplied PNG."""
    nm = np.asarray(Image.open(io.BytesIO(_members()[f"{HILA_DIR}/{STEM}_head_nm.texture"])).convert("RGBA"), np.uint8)
    face = atlas_mod.HEAD_TILES["face"]
    face_rgba = np.asarray(Image.open(FACE_NORM_PNG).convert("RGBA"), np.uint8)
    face_rgba = atlas_mod.fit_image(Image.fromarray(face_rgba), (face.w, face.h))
    want = dds_port.pd2_normal_channels(face_rgba, invert_y=True)
    if "face" in plans.MIRANDA_CUSTOM.normal_strength:
        want = bxps.attenuate_normal_xy(want, plans.MIRANDA_CUSTOM.normal_strength["face"])
    got = nm[face.y:face.y + face.h, face.x:face.x + face.w]
    diff = np.abs(got.astype(np.int16) - want.astype(np.int16))
    assert float(diff.mean()) < 2.0, f"face normal tile is not the supplied PNG (mean abs diff {diff.mean():.2f})"

    nm1 = np.asarray(
        Image.open(io.BytesIO(_v1_members()[f"{HILA_DIR}/{STEM}_head_nm.texture"])).convert("RGBA"), np.uint8
    )
    for tile_name, tile in atlas_mod.HEAD_TILES.items():
        if tile_name == "face":
            continue
        assert np.array_equal(
            nm[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w],
            nm1[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w],
        ), f"non-face normal tile {tile_name!r} should match the XPS atlas"


def test_model_exports_to_glb():
    with model_to_glb.Source(V3_PACK) as src:
        matcfg = model_to_glb.read_material_configs(src)
        unit = model_to_glb.read_unit(src, f"{V3_PREFIX}/{HILA_DIR}/{STEM}.model", matcfg)
        with tempfile.TemporaryDirectory() as td:
            out_glb = Path(td) / "miranda_v3.glb"
            model_to_glb.export_glb(
                src,
                unit,
                matcfg,
                out_glb,
                only={"g_head"},
                skin=True,
                write_dds=False,
                write_png=False,
            )
            glb = out_glb.read_bytes()
    assert glb[:4] == b"glTF" and len(glb) > 1_000_000


def test_skin_tone_matches_honoka_body():
    """`face` and `neck` skin pixels match `references/honoka/L_3.dds` while hair/eyes stay D118."""
    v1_files = _v1_members()
    v3_files = _members()
    with Image.open(io.BytesIO(v1_files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as im1:
        df1 = np.asarray(im1.convert("RGBA"), np.float32)
    with Image.open(io.BytesIO(v3_files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as im2:
        df3 = np.asarray(im2.convert("RGBA"), np.float32)

    with Image.open(ROOT / "references/honoka/L_3.dds") as l3_im:
        l3 = np.asarray(l3_im.convert("RGBA"), np.uint8)[:, :, :3]
    bright = (l3[:, :, 0] > 170) & (l3[:, :, 1] > 120) & (l3[:, :, 2] > 90)
    target = np.percentile(l3[bright], 80, axis=0) * np.array([1.02, 0.99, 1.00])

    for label in ("face", "neck", "scalp"):
        t = atlas_mod.HEAD_TILES[label]
        tile = df3[t.y : t.y + t.h, t.x : t.x + t.w]
        r, g, b = tile[:, :, 0], tile[:, :, 1], tile[:, :, 2]
        sm = (r > 120) & (r - b > 30) & (r > g) & (g > b)
        med = np.median(tile[sm, :3], axis=0)
        assert np.all(np.abs(med - target) <= 6.0), f"{label} median {med} too far from {target}"

    for label in ("eyes", "hair", "lashes"):
        t = atlas_mod.HEAD_TILES[label]
        diff = np.mean(
            np.abs(
                df3[t.y : t.y + t.h, t.x : t.x + t.w, :3]
                - df1[t.y : t.y + t.h, t.x : t.x + t.w, :3]
            )
        )
        assert diff < 1.5, f"{label} shifted by {diff:.2f}"


def test_hair_clears_neck_and_officesuite_collar():
    """`mat1` hair clears both `mat0` neck (bind & rotated) and OfficeSuite's shirt collar."""
    head = _g_head(_members()[f"{HILA_DIR}/{STEM}.model"])
    v0 = head["verts"][:10275]
    v1 = head["verts"][10275:]
    uv1 = head["uv0"][10275:]
    is_hair = uv1[:, 0] < 0.5

    vn = v0[v0[:, 2] < 168.0]
    hair_low = v1[is_hair & (v1[:, 2] < 167.0)]

    # 1. Bind-pose neck clearance >= 0.35 cm (was 0.18 cm on character-left)
    d_neck = np.sqrt(((hair_low[:, None, :] - vn[None, :, :]) ** 2).sum(axis=2).min(axis=1))
    assert float(d_neck.min()) >= 0.35

    # 2. Posed +-15 deg Neck/Head yaw still keeps hair clear of neck
    def _rot_z(p, origin, deg):
        th = np.deg2rad(deg)
        c, s = np.cos(th), np.sin(th)
        d = p - origin
        return origin + np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c, d[:, 2]], axis=1)

    neck_p = np.array([0.0, 5.0, 158.9])
    head_p = np.array([0.0, 5.33, 166.76])
    bi = head["bi"]
    bw = head["bw"]
    for deg in (15.0, -15.0):
        posed = np.zeros_like(head["verts"])
        for slot in range(3):
            bidx = bi[:, slot]
            w = bw[:, slot : slot + 1]
            p_b = head["verts"].copy()
            m_n = bidx == 2
            m_h = bidx == 3
            p_b[m_n] = _rot_z(p_b[m_n], neck_p, deg)
            p_b[m_h] = _rot_z(_rot_z(p_b[m_h], head_p, deg), neck_p, deg)
            posed += w * p_b
        vn_p = posed[:10275][v0[:, 2] < 167.5]
        h_p = posed[10275:][is_hair & (v1[:, 2] < 167.5)]
        d_p = np.sqrt(((h_p[:, None, :] - vn_p[None, :, :]) ** 2).sum(axis=2).min(axis=1))
        assert float(d_p.min()) >= 0.35

    # 3. OfficeSuite_over_Bunny collar/upper body clearance >= 0.70 cm (was clipping by -2.54 cm)
    bunny_zip = dist_path(ROOT, "OfficeSuite_over_Bunny.7z")
    with sevenzip_pack.Archive(bunny_zip) as zf:
        bmf = dm.ModelFile.read(
            zf.read(
                "OfficeSuite over Bunny/units/pd2_dlc_ccmt/characters/ccmt_acc_bunny/"
                "ccmt_acc_bunny_female_average/ccmt_acc_bunny_female_average.model"
            )
        )
    bv = []
    for s in bmf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(s.payload)
        if md.get("version") == 3 and md.get("atoms") and md.get("name_hash") != dm.hash64("s_body"):
            gp = dm.decode_passthroughgp(bmf.by_id(md["passthroughgp"]).payload)
            geo = dm.decode_geometry(bmf.by_id(gp["geometry"]).payload)
            v = np.asarray(geo["verts"], np.float64)
            if len(v):
                bv.append(v[v[:, 2] > 148.0])
    bv_all = np.vstack(bv)
    d_collar = np.sqrt(((hair_low[:, None, :] - bv_all[None, :, :]) ** 2).sum(axis=2).min(axis=1))
    assert float(d_collar.min()) >= 0.70


def _neck_rows(head: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The shipped head's neck-tile vertices: (positions, normals, atlas UVs)."""
    tile = atlas_mod.HEAD_TILES["neck"]
    uv = head["uv0"]
    neck = (
        (uv[:, 0] >= tile.x / 2048.0) & (uv[:, 0] < (tile.x + tile.w) / 2048.0)
        & ((1.0 - uv[:, 1]) >= tile.y / 2048.0) & ((1.0 - uv[:, 1]) < (tile.y + tile.h) / 2048.0)
    )
    return head["verts"][neck], head["normals"][neck], uv[neck]


def test_neck_tone_and_normals_meet_the_body_without_a_step():
    """D137: up the throat the diffuse and the normals stay level with the lower neck,
    so the head meets the OfficeSuite body without a horizontal seam."""
    files = _members()
    head = _g_head(files[f"{HILA_DIR}/{STEM}.model"])
    with Image.open(io.BytesIO(files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as im:
        df = np.asarray(im.convert("RGBA"), np.float64)
    verts, normals, uv = _neck_rows(head)
    px = np.stack([uv[:, 0] * 2048, (1.0 - uv[:, 1]) * 2048], axis=1).astype(int)
    sampled = df[px[:, 1], px[:, 0], :3]

    def band_median(z0: float, z1: float) -> np.ndarray:
        sel = (verts[:, 2] >= z0) & (verts[:, 2] < z1)
        assert int(sel.sum()) > 30
        return np.median(sampled[sel], axis=0)

    # the tone step at the junction: z 166..168 against the z 160..162 the body sees
    drop = band_median(160.0, 162.0) - band_median(166.0, 168.0)
    assert float(drop[0]) <= 40.0, f"neck tone steps down {drop} toward the jaw"

    # the shading step: front-neck normals no longer tilt down past the body's
    front = verts[:, 1] > 6.0
    for z0 in (162.0, 164.0, 166.0):
        sel = front & (verts[:, 2] >= z0) & (verts[:, 2] < z0 + 2.0)
        assert int(sel.sum()) > 10
        assert float(normals[sel][:, 2].mean()) >= -0.22, z0
        assert float(normals[sel][:, 2].min()) >= -0.35, z0
