"""`Miranda_over_Hila_v2.7z`: the owner's Blender-sculpted Miranda head over Hila.

The pack builds from the tracked mesh digest `references/miranda_v2/head_v2.json` (extracted
from `references/characters/Miranda.blend`) and reuses the D118 Miranda atlas pipeline
(`xps_head_plans.MIRANDA_CUSTOM` + `build_xps_head_mods`). These tests cover:

* **the source** — the tracked digest matches `references/characters/Miranda.blend` sha256
  and counts (`23,350` verts, `19,496` opaque `mtr_head` tris, `20,176` single-sided `mtr_hair` tris);
* **the Diesel `.model` & XML invariants** — exact 9-file Hila layout, opaque contoured
  `mtr_head` + `ALPHA_MASKED` (`alpha_ref=0.05`) `mtr_hair`, collapsed vanilla hair meshes
  (`g_hair_mask_off`/`on`), global topology indices, double-sided `atom1` (`40,352` tris),
  three normalized skin weights (`bone_offset=1`, `jaw_lift=7.5`), and orthonormal tangents;
* **what changed vs `Miranda_Custom_over_Hila`** — `mat0` (face, eyes, scalp, neck) stays
  at the exact D118 landmark envelope while `mat1` hair flares outward/backward outside Hila's
  collar and shoulders (`x`, `-y`) without `break_hair_at_collar`, and `clear_hair_neck_and_collar`
  plus `match_skin_tone_to_honoka` (D125) match Miranda's skin to `OfficeSuite_over_Bunny` (`L_3.dds`)
  and clear both the neck (including under head rotation) and the white shirt collar;
* **textures, icon & GLB round-trip** — matte cutout gloss (`alpha=20`), `model_to_glb`
  exportability, and `--check` immutability.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_miranda_v2_mod as bmv2  # noqa: E402
import build_xps_head_mods as bxps  # noqa: E402
import diesel_model as dm  # noqa: E402
import model_to_glb  # noqa: E402
import sevenzip_pack  # noqa: E402
import xps_head_atlas as xa  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

PACK = dist_path(ROOT, "Miranda_over_Hila_v2.7z")
MESH = ROOT / "references/miranda_v2/head_v2.json"
BLEND = ROOT / "references/characters/Miranda.blend"
PREFIX = "Miranda over Hila v2"
HILA_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
STEM = "npc_criminal_ecp_female"
EXPECTED_FILES = {
    "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture",
    f"{HILA_DIR}/{STEM}.model",
    f"{HILA_DIR}/{STEM}_menu.model",
    f"{HILA_DIR}/{STEM}.object",
    f"{HILA_DIR}/{STEM}_menu.object",
    f"{HILA_DIR}/mtr_criminal_ecp_female.material_config",
    f"{HILA_DIR}/mtr_criminal_ecp_female_cc.material_config",
    f"{HILA_DIR}/{STEM}_head_df.texture",
    f"{HILA_DIR}/{STEM}_head_nm.texture",
}


@lru_cache(maxsize=1)
def _members(pack: Path = PACK) -> dict[str, bytes]:
    with sevenzip_pack.Archive(pack) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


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


def test_pack_is_tracked_and_matches_sidecar():
    assert PACK.is_file(), f"{PACK.relative_to(ROOT)} is missing"
    verify_checksum(PACK, ROOT)
    assert make_target(PACK.stem) == "miranda_v2"


def test_digest_matches_blend_and_counts():
    doc = json.loads(MESH.read_text(encoding="utf-8"))
    assert doc["source"]["blend"] == "references/characters/Miranda.blend"
    assert doc["source"]["blend_sha256"] == hashlib.sha256(BLEND.read_bytes()).hexdigest()
    assert doc["counts"] == {
        "vertices": 23350,
        "triangles": 39672,
        "atom0_triangles": 19496,
        "atom1_triangles": 20176,
    }
    mesh = bmv2.read_mesh()
    assert mesh["positions"].shape == (23350, 3)
    assert mesh["normals"].shape == (23350, 3)
    assert mesh["uv"].shape == (39672, 3, 2)
    z = mesh["positions"][:, 2]
    assert 147.5 <= z.min() <= 149.0 and 188.5 <= z.max() <= 190.5


def test_zip_inventory_and_material_configs():
    files = _members(PACK)
    assert set(files) == EXPECTED_FILES
    with sevenzip_pack.Archive(PACK) as zf:
        assert all(name.startswith(f"{PREFIX}/") for name in zf.namelist())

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
    files = _members(PACK)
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


def test_face_unchanged_and_hair_sculpted_outside_collar_vs_v1():
    v1 = _g_head(_members(bxps.ensure_miranda_custom())[f"{HILA_DIR}/{STEM}.model"])
    v2 = _g_head(_members(PACK)[f"{HILA_DIR}/{STEM}.model"])

    # Face/eyes/scalp/neck (atom0) stays at the exact same landmark positions as v1
    assert np.allclose(v2["verts"][:10275], v1["verts"][:10275], atol=0.05)

    # Hair (atom1) is sculpted significantly wider in X and deeper in -Y outside the collar
    h1 = v1["verts"][10275:]
    h2 = v2["verts"][10275:]
    assert h2[:, 0].min() < h1[:, 0].min() - 2.5
    assert h2[:, 0].max() > h1[:, 0].max() + 2.5
    assert h2[:, 1].min() < h1[:, 1].min() - 4.5


def test_diffuse_atlas_cutout_alpha_and_icon():
    files = _members(PACK)
    with Image.open(io.BytesIO(files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as df_im:
        assert df_im.size == (2048, 2048)
        alpha = np.asarray(df_im.convert("RGBA"))[:, :, 3]
    # Hair & lash cutout tiles sit in the bottom half (y >= 1024) with matte gloss alpha <= 28
    bottom = alpha[1024:, :]
    nonzero = bottom[bottom > 0]
    assert nonzero.size > 1000 and nonzero.max() <= 28

    icon = files["guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture"]
    assert icon[:4] == b"DDS " and len(icon) == 128 + 128 * 128 * 4


def test_model_exports_to_glb_and_check_is_clean():
    with model_to_glb.Source(PACK) as src:
        matcfg = model_to_glb.read_material_configs(src)
        unit = model_to_glb.read_unit(src, f"{PREFIX}/{HILA_DIR}/{STEM}.model", matcfg)
        with tempfile.TemporaryDirectory() as td:
            out_glb = Path(td) / "miranda_v2.glb"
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

    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_miranda_v2_mod.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_skin_tone_matches_honoka_body():
    """`face` and `neck` skin pixels match `references/honoka/L_3.dds` while hair/eyes stay D118."""
    v1_files = _members(bxps.ensure_miranda_custom())
    v2_files = _members(PACK)
    with Image.open(io.BytesIO(v1_files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as im1:
        df1 = np.asarray(im1.convert("RGBA"), np.float32)
    with Image.open(io.BytesIO(v2_files[f"{HILA_DIR}/{STEM}_head_df.texture"])) as im2:
        df2 = np.asarray(im2.convert("RGBA"), np.float32)

    with Image.open(ROOT / "references/honoka/L_3.dds") as l3_im:
        l3 = np.asarray(l3_im.convert("RGBA"), np.uint8)[:, :, :3]
    bright = (l3[:, :, 0] > 170) & (l3[:, :, 1] > 120) & (l3[:, :, 2] > 90)
    target = np.percentile(l3[bright], 80, axis=0) * np.array([1.02, 0.99, 1.00])

    for label in ("face", "neck", "scalp"):
        t = xa.HEAD_TILES[label]
        tile = df2[t.y : t.y + t.h, t.x : t.x + t.w]
        r, g, b = tile[:, :, 0], tile[:, :, 1], tile[:, :, 2]
        sm = (r > 120) & (r - b > 30) & (r > g) & (g > b)
        med = np.median(tile[sm, :3], axis=0)
        assert np.all(np.abs(med - target) <= 6.0), f"{label} median {med} too far from {target}"

    for label in ("eyes", "hair", "lashes"):
        t = xa.HEAD_TILES[label]
        diff = np.mean(
            np.abs(
                df2[t.y : t.y + t.h, t.x : t.x + t.w, :3]
                - df1[t.y : t.y + t.h, t.x : t.x + t.w, :3]
            )
        )
        assert diff < 1.5, f"{label} shifted by {diff:.2f}"


def test_hair_clears_neck_and_officesuite_collar():
    """`mat1` hair clears both `mat0` neck (bind & rotated) and OfficeSuite's shirt collar."""
    head = _g_head(_members(PACK)[f"{HILA_DIR}/{STEM}.model"])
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
    tile = xa.HEAD_TILES["neck"]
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


def test_upright_neck_normals_levels_only_the_tilt():
    tile = xa.HEAD_TILES["neck"]
    neck_uv = ((tile.x + tile.w / 2) / 2048.0, 1.0 - (tile.y + tile.h / 2) / 2048.0)
    atom0 = {
        "verts": np.array(
            [[0.0, 10.0, 165.0], [0.0, 10.0, 165.0], [0.0, 10.0, 155.0]], np.float32
        ),
        "normals": np.array(
            [[0.0, 0.6, -0.8], [0.0, 0.6, -0.8], [0.0, 0.6, -0.8]], np.float32
        ),
        "uvs": np.array([neck_uv, (0.1, 0.1), neck_uv], np.float32),
        "tris": np.array([[0, 1, 2]], np.int32),
    }
    out = bmv2.upright_neck_normals(atom0)
    n = np.asarray(out["normals"], np.float64)
    # in the band and in the tile: tilt levelled toward -0.12, azimuth kept
    assert -0.35 < float(n[0, 2]) < -0.10 and float(n[0, 1]) > 0.9 and float(n[0, 0]) == 0.0
    # outside the neck tile, and below the band inside it: untouched
    assert np.allclose(n[1], [0.0, 0.6, -0.8]) and np.allclose(n[2], [0.0, 0.6, -0.8])
    assert np.array_equal(np.asarray(out["verts"]), np.asarray(atom0["verts"]))


def test_level_neck_tone_flattens_the_gradient_and_keeps_the_level():
    from types import SimpleNamespace

    tile = xa.HEAD_TILES["neck"]
    img = np.zeros((tile.h, tile.w, 4), np.uint8)
    img[:, :, 3] = 255
    rows = np.arange(tile.h, dtype=np.float64)
    # an island down the tile's middle, skin darkening steadily upward
    grad = 210.0 - (tile.h - rows) * 0.18
    img[:, 100:400, 0] = np.clip(grad, 0, 255).astype(np.uint8)[:, None]
    img[:, 100:400, 1] = np.clip(grad * 0.76, 0, 255).astype(np.uint8)[:, None]
    img[:, 100:400, 2] = np.clip(grad * 0.63, 0, 255).astype(np.uint8)[:, None]

    def px_uv(px: float, py: float) -> tuple[float, float]:
        return ((tile.x + px) / 2048.0, 1.0 - (tile.y + py) / 2048.0)

    # quad over the island: z 156 at the bright (low) edge, z 170 at the dark edge
    corners = [(100.0, 400.0, 156.0), (400.0, 400.0, 156.0),
               (400.0, 100.0, 170.0), (100.0, 100.0, 170.0)]
    part = SimpleNamespace(
        tile="neck",
        positions=np.array([[0.0, 0.0, c[2]] for c in corners], np.float64),
        uvs=np.array([px_uv(c[0], c[1]) for c in corners], np.float64),
        tris=np.array([[0, 1, 2], [0, 2, 3]], np.int64),
    )
    skin = (img[:, :, 0] > 120) & (img[:, :, 0] - img[:, :, 2] > 30)
    median_before = np.median(img[skin, :3].astype(np.float64), axis=0)

    out = bmv2.level_neck_tone({"neck": img}, [part])
    levelled = np.asarray(out["neck"], np.float64)
    median_after = np.median(levelled[skin, :3], axis=0)
    assert np.all(np.abs(median_after - median_before) <= 3.0), (median_before, median_after)
    low = levelled[380:400, 200, 0]    # z ~157 texels
    high = levelled[110:130, 200, 0]   # z ~169 texels
    assert float(np.median(high)) >= float(np.median(low)) - 30.0, (np.median(low), np.median(high))
    # alpha untouched, input not mutated
    assert int(np.asarray(out["neck"])[:, :, 3].min()) == 255
    assert int(img[120, 200, 0]) < 180

