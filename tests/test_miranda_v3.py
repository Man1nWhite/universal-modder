"""`Miranda_over_Hila_v3.zip`: `Miranda_over_Hila_v2` with the owner's authored ME2 face normal.

The pack builds from the same tracked mesh digest (`references/miranda_v2/head_v2.json`) and the
same D118 atlas pipeline as v2 (`tests/test_miranda_v2.py` holds those invariants); v3's one change
is the face tile of the `_head_nm` atlas, taken from the user-supplied
`references/textures/HMF_HED_PROMiranda_Face_Norm.png` through `xps_head_plans.MIRANDA_V3`'s
`normal_overrides`. These tests hold the v3 contract:

* **the pack** — tracked, matching its sidecar, built by the `miranda_v3` make target;
* **v3 is v2 plus one tile** — the same 9-file Hila layout, and the model, object XML, material
  configs, diffuse atlas and icon are byte for byte v2's;
* **the normal atlas** — the face tile matches the reference PNG reprocessed through the same
  `fit_image` + `pd2_normal_channels` path (BC3 tolerance), differs from v2's face tile, and the
  other six tiles are exactly v2's;
* **the model** — the same two-atom, skinned, orthonormal-tangent `g_head` as v2, GLB-exportable,
  with `--check` immutability.
"""
from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_miranda_v3_mod as bmv3  # noqa: E402  (imported: the builder module must load)
import dds  # noqa: E402
import diesel_model as dm  # noqa: E402
import model_to_glb  # noqa: E402
import xps_head_atlas as xa  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

PACK = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
V2_PACK = dist_path(ROOT, "Miranda_over_Hila_v2.zip")
FACE_NORM = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"
PREFIX = "Miranda over Hila v3"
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
NM_MEMBER = f"{HILA_DIR}/{STEM}_head_nm.texture"


@lru_cache(maxsize=1)
def _members(pack: Path = PACK) -> dict[str, bytes]:
    with zipfile.ZipFile(pack) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


def _normal_atlas(members: dict[str, bytes]) -> np.ndarray:
    with Image.open(io.BytesIO(members[NM_MEMBER])) as im:
        return np.asarray(im.convert("RGBA"), np.float32)


def _reference_face_tile() -> np.ndarray:
    """The reference PNG through the builder's own normal-tile path (pre-BC3)."""
    tile = xa.HEAD_TILES["face"]
    with Image.open(FACE_NORM) as im:
        image = xa.fit_image(im, (tile.w, tile.h))
    return dds.pd2_normal_channels(image, invert_y=True).astype(np.float32)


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
    assert make_target(PACK.stem) == "miranda_v3"


def test_builder_plan_overrides_the_face_normal():
    assert bmv3.PACK == PACK
    assert bmv3.PLAN is not None
    assert bmv3.PLAN.normal_overrides == {
        "face": "references/textures/HMF_HED_PROMiranda_Face_Norm.png"
    }
    assert (ROOT / bmv3.PLAN.normal_overrides["face"]).is_file()
    # v3's plan is v2's plan with that one field changed (and its own name)
    import xps_head_plans as plans

    base = plans.MIRANDA_CUSTOM
    skip = {"name", "normal_overrides"}
    same = {k: v for k, v in vars(bmv3.PLAN).items() if k not in skip}
    base_same = {k: v for k, v in vars(base).items() if k not in skip}
    assert same == base_same


def test_zip_inventory_is_v2_layout():
    files = _members(PACK)
    assert set(files) == EXPECTED_FILES
    with zipfile.ZipFile(PACK) as zf:
        assert all(name.startswith(f"{PREFIX}/") for name in zf.namelist())


def test_everything_except_the_normal_atlas_is_v2_bytes():
    v2_files = _members(V2_PACK)
    v3_files = _members(PACK)
    assert set(v3_files) == set(v2_files)
    moved = sorted(name for name in v2_files if v2_files[name] != v3_files[name])
    assert moved == [NM_MEMBER], f"v3 differs from v2 outside the normal atlas: {moved}"


def test_normal_atlas_face_tile_is_the_reference_and_others_are_v2():
    v2_nm = _normal_atlas(_members(V2_PACK))
    v3_nm = _normal_atlas(_members(PACK))
    assert v3_nm.shape == (2048, 2048, 4)

    face = xa.HEAD_TILES["face"]
    shipped_face = v3_nm[face.y:face.y + face.h, face.x:face.x + face.w]
    reference_face = _reference_face_tile()

    # the shipped face tile is the reference PNG through the builder's normal path
    # (BC3 compression is the only loss; the bounds below sit well above its palette
    # noise and well below v2's own face tile, which is several means away)
    diff = np.abs(shipped_face - reference_face)
    assert diff.mean() <= 0.5, f"face tile drifted from the reference: mean {diff.mean():.2f}"
    assert np.percentile(diff, 99.9) <= 12.0, f"face tile drifted: p99.9 {np.percentile(diff, 99.9)}"
    assert diff.max() <= 48.0, f"face tile drifted from the reference: max {diff.max()}"

    # and it is not v2's face tile (the archive's flattened copy of the same name)
    v2_face = v2_nm[face.y:face.y + face.h, face.x:face.x + face.w]
    assert np.abs(shipped_face - v2_face).mean() > 1.0

    # every other tile is exactly v2's
    for tile in xa.HEAD_TILES:
        if tile == "face":
            continue
        t = xa.HEAD_TILES[tile]
        a = v2_nm[t.y:t.y + t.h, t.x:t.x + t.w]
        b = v3_nm[t.y:t.y + t.h, t.x:t.x + t.w]
        assert np.array_equal(a, b), f"{tile} tile moved between v2 and v3"


def test_model_atoms_skinning_and_tangents_match_v2():
    for rel in (f"{HILA_DIR}/{STEM}.model", f"{HILA_DIR}/{STEM}_menu.model"):
        head = _g_head(_members(PACK)[rel])
        atoms = head["md"]["atoms"]
        assert len(atoms) == 2
        assert atoms[0]["tri_count"] == 19496
        assert atoms[1]["tri_count"] == 40352  # double-sided 20,176 hair + lash tris
        assert len(head["verts"]) == 23350
        assert np.allclose(head["bw"].sum(axis=1), 1.0, atol=0.02)

        u_dot_v = np.abs((head["uvdir_u"] * head["uvdir_v"]).sum(axis=1))
        n_dot_u = np.abs((head["normals"] * head["uvdir_u"]).sum(axis=1))
        n_dot_v = np.abs((head["normals"] * head["uvdir_v"]).sum(axis=1))
        assert u_dot_v.max() <= 0.02 and n_dot_u.max() <= 0.02 and n_dot_v.max() <= 0.02


def test_model_exports_to_glb_and_check_is_clean():
    with model_to_glb.Source(PACK) as src:
        matcfg = model_to_glb.read_material_configs(src)
        unit = model_to_glb.read_unit(src, f"{PREFIX}/{HILA_DIR}/{STEM}.model", matcfg)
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

    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_miranda_v3_mod.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
