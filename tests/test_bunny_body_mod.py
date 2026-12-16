"""Verification of `dist/Miranda/OfficeSuite_over_Bunny.7z` (D85).

Checks the native `mod_overrides` Hop to It (`player_styles.bunny`, `ccmt_acc_bunny`)
replacement pack offline without needing the 2B templates unpacked:
- checksum sidecar, pack registration, and archive layout (no `.unit` overrides);
- every `.material_config` texture reference resolves inside the zip, and `bunny.texture`
  matches `OfficeSuite`'s 256x256 BC3 icon byte for byte;
- all five third-person `.model` variants and `ccmt_acc_fps_bunny_male.model` decode in both
  `diesel_model` and `dmodel`, with `IBM @ World == I` on every weighted joint and `g_arms`
  inside `co_box`;
- 0-texel-diff parity between `OfficeSuite`'s six diffuse tiles and the 4096x2048 BC3 atlas,
  plus exact `Hips`-local vertex parity on the TPP rig, and on the FPS rig for everything
  outboard of the `Arm` joints (D134 cuts the rest away);
- D70 palm cut dominance invariant and warning-free skinned `.glb` export;
- D134: the first-person arms start at the `Arm` joints and are bound to the arm chains alone,
  as vanilla's `g_arms` in the tracked template is, and `trim_fps_arms` on a hand-built strip.
"""
from __future__ import annotations

import hashlib
import io
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import diesel_model as dm  # noqa: E402
import dmodel  # noqa: E402
import hila_texture_atlas as hta  # noqa: E402
import model_to_glb as mtg  # noqa: E402
import build_bunny_body_mod as bbm  # noqa: E402
import sevenzip_pack  # noqa: E402
from build_bunny_body_mod import (  # noqa: E402
    ARM_HASHES, COMPANION, FPS_UNIT, ICON_PATH, MOD_PREFIX, TPP_UNITS, UNIT_ROOT,
)
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

PACK = dist_path(ROOT, "OfficeSuite_over_Bunny.7z")
#: the OfficeSuite body, a build intermediate since the LAS pack was retired (D103)
SOURCE = ROOT / "build" / "honoko2" / "dist" / "OfficeSuite.7z"
#: The body is a build intermediate since the LAS pack was retired (D103); without it these
#: comparisons have nothing to compare against, and `fresh.py` is what checks the bytes.
needs_body = pytest.mark.skipif(not SOURCE.is_file(),
                                reason="the OfficeSuite body is a build intermediate (D103)")
PREFIX = f"{MOD_PREFIX}/"

HAND_AND_FINGER_HASHES = {
    dm.hash64(f"{side}{part}")
    for side in ("Left", "Right")
    for part in (
        "Hand",
        "HandThumb1", "HandThumb2", "HandThumb3",
        "HandIndex1", "HandIndex2", "HandIndex3",
        "HandMiddle1", "HandMiddle2", "HandMiddle3",
        "HandRing1", "HandRing2", "HandRing3",
        "HandPinky1", "HandPinky2", "HandPinky3",
    )
}


def _worlds(mf: dm.ModelFile) -> tuple[dict[int, dict], dict[int, np.ndarray]]:
    objs = {
        s.id: dm.decode_object3d(s.payload)
        for s in mf.sections
        if s.type in (dm.OBJECT3D, dm.MODEL_DATA)
    }
    out: dict[int, np.ndarray] = {}

    def get(sid: int) -> np.ndarray:
        if sid not in out:
            loc = np.asarray(objs[sid]["matrix"], dtype=np.float64).reshape(4, 4)
            pid = objs[sid]["parent"]
            out[sid] = loc @ get(pid) if pid in objs and pid != sid else loc
        return out[sid]

    for sid in objs:
        get(sid)
    return objs, out


@needs_body
def test_pack_is_paired_and_registered():
    assert PACK.is_file() and SOURCE.is_file()
    assert verify_checksum(PACK, ROOT) == hashlib.sha256(PACK.read_bytes()).hexdigest()
    assert make_target(PACK.stem) == "bunny"
    assert (ROOT / "tools/pd2-las/build_bunny_body_mod.py").is_file()
    assert "\nbunny:" in (ROOT / "tools/pd2-las/Makefile").read_text()


@needs_body
def test_members_cover_all_five_body_types_fps_materials_textures_and_icon():
    expected = sorted([
        f"{PREFIX}README.txt",
        f"{PREFIX}{COMPANION}/mod.txt",
        f"{PREFIX}{COMPANION}/forearm_fix.lua",
        f"{PREFIX}{ICON_PATH}",
        f"{PREFIX}{UNIT_ROOT}/shared_materials/ccmt_acc_bunny.material_config",
        f"{PREFIX}{UNIT_ROOT}/shared_materials/ccmt_acc_bunny_fps.material_config",
        f"{PREFIX}{UNIT_ROOT}/acc_bunny_df.texture",
        f"{PREFIX}{UNIT_ROOT}/acc_bunny_nm.texture",
        f"{PREFIX}{UNIT_ROOT}/acc_bunny_fps_df.texture",
        f"{PREFIX}{UNIT_ROOT}/acc_bunny_fps_nm.texture",
        *(f"{PREFIX}{UNIT_ROOT}/{u}/{u}.model" for u in (*TPP_UNITS, FPS_UNIT)),
        *(f"{PREFIX}{UNIT_ROOT}/{u}/{u}.object" for u in (*TPP_UNITS, FPS_UNIT)),
    ])
    with sevenzip_pack.Archive(PACK) as zf, sevenzip_pack.Archive(SOURCE) as src:
        names = zf.namelist()
        assert names == expected
        assert not any(n.endswith(".unit") for n in names)

        for cfg_rel in (
            f"{PREFIX}{UNIT_ROOT}/shared_materials/ccmt_acc_bunny.material_config",
            f"{PREFIX}{UNIT_ROOT}/shared_materials/ccmt_acc_bunny_fps.material_config",
        ):
            root = ET.fromstring(zf.read(cfg_rel))
            for tag in ("diffuse_texture", "bump_normal_texture"):
                for elem in root.iter(tag):
                    tex_rel = f"{PREFIX}{elem.attrib['file']}.texture"
                    assert tex_rel in names, f"missing texture referenced by {cfg_rel}: {tex_rel}"

        icon_bytes = zf.read(f"{PREFIX}{ICON_PATH}")
        src_icon = src.read("OfficeSuite/assets/guis/dlcs/officesuite/armor_skins/officesuite.texture")
        assert icon_bytes == src_icon
        im = Image.open(io.BytesIO(icon_bytes))
        assert im.size == (256, 256)


def test_all_models_parse_in_both_parsers_with_valid_skinbones_and_bounds():
    co_box_hash = dm.hash64("co_box")
    g_arms_hash = dm.hash64("g_arms")
    with sevenzip_pack.Archive(PACK) as zf:
        for stem in (*TPP_UNITS, FPS_UNIT):
            raw = zf.read(f"{PREFIX}{UNIT_ROOT}/{stem}/{stem}.model")
            mf = dm.ModelFile.read(raw)
            parsed = dmodel.DieselModel.from_bytes(raw)
            assert len(parsed.sections) == len(mf.sections)
            assert mf.write() == raw

            objs, worlds = _worlds(mf)
            for sb_sec in mf.by_type(dm.SKINBONES):
                sb = dm.decode_skinbones(sb_sec.payload)
                for bid, rot in zip(sb["objects"], sb["rotations"]):
                    ibm = np.asarray(rot, dtype=np.float64).reshape(4, 4)
                    prod = ibm @ worlds[bid]
                    assert np.max(np.abs(prod - np.eye(4))) < 2e-5, f"{stem} bone {bid}"

            for md_sec in mf.by_type(dm.MODEL_DATA):
                md = dm.decode_model_data(md_sec.payload)
                if md["version"] == 6:
                    continue
                pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
                geo = dm.decode_geometry(mf.by_id(pg["geometry"]).payload)
                topo = dm.decode_topology(mf.by_id(pg["topology"]).payload)
                assert len(md["atoms"]) == 1
                a = md["atoms"][0]
                assert a["base_vertex"] == 0 and a["slice_len"] == geo["vert_count"]
                assert min(topo["indices"]) >= 0 and max(topo["indices"]) < geo["vert_count"]

                # Dominant weight must never sit on Hand or finger joints (D70 palm cut).
                if md["skinbones"] and "uv0" in geo and "blendindices" in geo:
                    sb = dm.decode_skinbones(mf.by_id(md["skinbones"]).payload)
                    pal = sb["maps"][0]
                    for bi, bw in zip(geo["blendindices"], geo["blendweights"]):
                        w4 = (*bw, max(0.0, 1.0 - sum(bw)))
                        dom_slot = bi[int(np.argmax(w4))]
                        dom_hash = objs[sb["objects"][pal[dom_slot]]]["name_hash"]
                        assert dom_hash not in HAND_AND_FINGER_HASHES

            if stem == FPS_UNIT:
                md_map = {
                    dm.decode_model_data(s.payload)["name_hash"]: dm.decode_model_data(s.payload)
                    for s in mf.by_type(dm.MODEL_DATA)
                    if dm.decode_model_data(s.payload)["version"] != 6
                }
                md_arms_id = next(
                    s.id for s in mf.by_type(dm.MODEL_DATA)
                    if dm.decode_model_data(s.payload)["version"] != 6
                    and dm.decode_model_data(s.payload)["name_hash"] == g_arms_hash
                )
                md_cobox_id = next(
                    s.id for s in mf.by_type(dm.MODEL_DATA)
                    if dm.decode_model_data(s.payload)["version"] != 6
                    and dm.decode_model_data(s.payload)["name_hash"] == co_box_hash
                )
                arms_geo = dm.decode_geometry(
                    mf.by_id(dm.decode_passthroughgp(mf.by_id(md_map[g_arms_hash]["passthroughgp"]).payload)["geometry"]).payload
                )
                cobox_geo = dm.decode_geometry(
                    mf.by_id(dm.decode_passthroughgp(mf.by_id(md_map[co_box_hash]["passthroughgp"]).payload)["geometry"]).payload
                )
                arms_v = np.column_stack([np.asarray(arms_geo["verts"]), np.ones(arms_geo["vert_count"])]) @ worlds[md_arms_id]
                box_v = np.column_stack([np.asarray(cobox_geo["verts"]), np.ones(cobox_geo["vert_count"])]) @ worlds[md_cobox_id]
                assert np.all(arms_v[:, :3].min(axis=0) >= box_v[:, :3].min(axis=0))
                assert np.all(arms_v[:, :3].max(axis=0) <= box_v[:, :3].max(axis=0))


@needs_body
def test_atlas_preserves_texel_identity_and_bone_local_geometry():
    hips_hash = dm.hash64("Hips")
    g_body_hash = dm.hash64("g_body")
    g_arms_hash = dm.hash64("g_arms")
    slot_by_hash = {dm.hash64(f"officesuite_{s}"): s for s in hta.TILES}

    with sevenzip_pack.Archive(PACK) as zf, sevenzip_pack.Archive(SOURCE) as src:
        atlas_im = np.asarray(
            Image.open(io.BytesIO(zf.read(f"{PREFIX}{UNIT_ROOT}/acc_bunny_df.texture"))).convert("RGBA")
        )
        tile_ims = {
            s: np.asarray(
                Image.open(
                    io.BytesIO(
                        src.read(f"OfficeSuite/assets/units/officesuite/skins/officesuite/officesuite_{s}_df.texture")
                    )
                ).convert("RGBA")
            )
            for s in hta.TILES
        }

        mf_src = dm.ModelFile.read(src.read("OfficeSuite/assets/units/officesuite/skins/officesuite/officesuite.model"))
        mf_dst = dm.ModelFile.read(
            zf.read(f"{PREFIX}{UNIT_ROOT}/ccmt_acc_bunny_female_average/ccmt_acc_bunny_female_average.model")
        )
        src_objs, src_worlds = _worlds(mf_src)
        dst_objs, dst_worlds = _worlds(mf_dst)

        src_md = next(
            dm.decode_model_data(s.payload) for s in mf_src.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == g_body_hash
        )
        dst_md = next(
            dm.decode_model_data(s.payload) for s in mf_dst.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == g_body_hash
        )
        src_geo = dm.decode_geometry(
            mf_src.by_id(dm.decode_passthroughgp(mf_src.by_id(src_md["passthroughgp"]).payload)["geometry"]).payload
        )
        dst_geo = dm.decode_geometry(
            mf_dst.by_id(dm.decode_passthroughgp(mf_dst.by_id(dst_md["passthroughgp"]).payload)["geometry"]).payload
        )
        src_mats = {s.id: dm.decode_material(s.payload)["name_hash"] for s in mf_src.by_type(dm.MATERIAL)}
        src_mg = dm.decode_material_group(mf_src.by_id(src_md["matgroup"]).payload)

        src_uv = np.asarray(src_geo["uv0"], dtype=np.float64)
        dst_uv = np.asarray(dst_geo["uv0"], dtype=np.float64)
        src_faces = np.asarray(
            dm.decode_topology(
                mf_src.by_id(dm.decode_passthroughgp(mf_src.by_id(src_md["passthroughgp"]).payload)["topology"]).payload
            )["indices"],
            dtype=np.int64,
        ).reshape(-1, 3)
        ah, aw = atlas_im.shape[:2]

        for atom in src_md["atoms"]:
            slot = slot_by_hash[src_mats[src_mg["material_ids"][atom["material_id"]]]]
            tile = tile_ims[slot]
            th, tw = tile.shape[:2]
            rx, ry, rside = hta.TILES[slot]
            expected_rect = np.repeat(np.repeat(tile, rside // th, axis=0), rside // tw, axis=1)
            assert np.array_equal(atlas_im[ry:ry + rside, rx:rx + rside], expected_rect), slot

            bi, tc = atom["base_index"] // 3, atom["tri_count"]
            tri_idx = src_faces[bi:bi + tc]
            c_src = (src_uv[tri_idx].mean(axis=1) * (1.0, -1.0)) % 1.0
            c_dst = (dst_uv[tri_idx].mean(axis=1) * (1.0, -1.0)) % 1.0
            mapped_px = c_dst * (aw, ah)
            expected_px = c_src * rside + (rx, ry)
            assert np.max(np.abs(mapped_px - expected_px)) < 1e-3, slot

        # Hips-local vertex parity: the TPP unit whole, then the FPS unit outboard of the cut.
        # The one deliberate difference is the centre-seam stitch (D136): the builder's own
        # stitch, applied to the source drawable here, names the vertices allowed to differ.
        src_hips = next(src_worlds[i][3, :3] for i, o in src_objs.items() if o["name_hash"] == hips_hash)
        dst_hips = next(dst_worlds[i][3, :3] for i, o in dst_objs.items() if o["name_hash"] == hips_hash)
        src_local = np.asarray(src_geo["verts"], dtype=np.float64) - src_hips
        dst_local = np.asarray(dst_geo["verts"], dtype=np.float64) - dst_hips
        packed_src = bbm._extract_office_drawable(mf_src, g_body_hash, remap_atlas=True)
        assert np.allclose(
            np.asarray(packed_src["verts"], dtype=np.float64) - np.asarray(packed_src["hips_pos"]),
            src_local, atol=1e-4,
        )
        stitched = bbm.stitch_center_seam(packed_src, skin_only=True)
        seam_idx = np.where(
            np.abs(
                np.asarray(stitched["verts"], dtype=np.float64)
                - np.asarray(packed_src["verts"], dtype=np.float64)
            ).max(axis=1) > 0
        )[0]
        assert len(seam_idx) > 0
        delta = dst_local - src_local
        off_seam = np.ones(len(delta), dtype=bool)
        off_seam[seam_idx] = False
        assert np.max(np.abs(delta[off_seam])) < 1e-4
        # the seam vertices move in x alone, and land on the centre plane
        assert np.max(np.abs(delta[seam_idx][:, 1:])) < 1e-4
        assert np.max(np.abs(dst_local[seam_idx, 0])) < 1e-4

        mf_src_fps = dm.ModelFile.read(src.read("OfficeSuite/assets/units/officesuite/skins/officesuite/fps_officesuite.model"))
        mf_dst_fps = dm.ModelFile.read(zf.read(f"{PREFIX}{UNIT_ROOT}/{FPS_UNIT}/{FPS_UNIT}.model"))
        sf_objs, sf_worlds = _worlds(mf_src_fps)
        df_objs, df_worlds = _worlds(mf_dst_fps)
        sf_md = next(
            dm.decode_model_data(s.payload) for s in mf_src_fps.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == g_body_hash
        )
        df_md = next(
            dm.decode_model_data(s.payload) for s in mf_dst_fps.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == g_arms_hash
        )
        sf_geo = dm.decode_geometry(
            mf_src_fps.by_id(dm.decode_passthroughgp(mf_src_fps.by_id(sf_md["passthroughgp"]).payload)["geometry"]).payload
        )
        df_geo = dm.decode_geometry(
            mf_dst_fps.by_id(dm.decode_passthroughgp(mf_dst_fps.by_id(df_md["passthroughgp"]).payload)["geometry"]).payload
        )
        sf_hips = next(sf_worlds[i][3, :3] for i, o in sf_objs.items() if o["name_hash"] == hips_hash)
        df_hips = next(df_worlds[i][3, :3] for i, o in df_objs.items() if o["name_hash"] == hips_hash)
        # The first-person arms are the source's, cut on the Arm joints' planes (D134): what is
        # outboard of them is the source vertex for vertex, in the source's order, and every
        # vertex after those is a crossing point on a plane.
        x_left, x_right = (
            next(df_worlds[i][3, 0] for i, o in df_objs.items() if o["name_hash"] == h) for h in ARM_HASHES
        )
        src_local = np.asarray(sf_geo["verts"]) - sf_hips
        dst_local = np.asarray(df_geo["verts"]) - df_hips
        src_x = src_local[:, 0] + df_hips[0]
        outboard = src_local[(src_x < x_left) | (src_x > x_right)]
        assert 0 < len(outboard) < len(src_local) and len(outboard) < len(dst_local)
        assert np.max(np.abs(outboard - dst_local[:len(outboard)])) < 1e-4
        rim_x = np.asarray(df_geo["verts"])[len(outboard):, 0]
        assert np.max(np.minimum(np.abs(rim_x - x_left), np.abs(rim_x - x_right))) < 1e-4


def test_glb_skin_export_reports_no_missing_textures_or_warnings(tmp_path: Path):
    src = mtg.Source(PACK)
    cfg = mtg.read_material_configs(src)
    for model_name in ("ccmt_acc_bunny_female_average.model", f"{FPS_UNIT}.model"):
        rel = next(iter(mtg.models_in(src, model_name)))
        unit = mtg.read_unit(src, rel, cfg)
        rep = mtg.export_glb(src, unit, cfg, tmp_path / f"{model_name}.glb", skin=True)
        assert rep["missing"] == []
        assert rep["warnings"] == []


@needs_body
def test_tangents_sbody_headers_and_bc3_mip_chain_invariants():
    import struct

    with sevenzip_pack.Archive(PACK) as zf, sevenzip_pack.Archive(SOURCE) as src:
        mf_src = dm.ModelFile.read(src.read("OfficeSuite/assets/units/officesuite/skins/officesuite/officesuite.model"))
        mf_dst = dm.ModelFile.read(
            zf.read(f"{PREFIX}{UNIT_ROOT}/ccmt_acc_bunny_female_average/ccmt_acc_bunny_female_average.model")
        )
        g_body_md_src = next(
            dm.decode_model_data(s.payload) for s in mf_src.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == dm.hash64("g_body")
        )
        g_body_md_dst = next(
            dm.decode_model_data(s.payload) for s in mf_dst.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == dm.hash64("g_body")
        )
        s_body_md_dst = next(
            dm.decode_model_data(s.payload) for s in mf_dst.by_type(dm.MODEL_DATA)
            if dm.decode_model_data(s.payload)["version"] != 6
            and dm.decode_model_data(s.payload)["name_hash"] == dm.hash64("s_body")
        )
        src_geo = dm.decode_geometry(
            mf_src.by_id(dm.decode_passthroughgp(mf_src.by_id(g_body_md_src["passthroughgp"]).payload)["geometry"]).payload
        )
        dst_geo = dm.decode_geometry(
            mf_dst.by_id(dm.decode_passthroughgp(mf_dst.by_id(g_body_md_dst["passthroughgp"]).payload)["geometry"]).payload
        )
        s_geo = dm.decode_geometry(
            mf_dst.by_id(dm.decode_passthroughgp(mf_dst.by_id(s_body_md_dst["passthroughgp"]).payload)["geometry"]).payload
        )

        # Stored tangent vectors must survive atlas UV affine remap unflipped. The centre-seam
        # stitch (D136) is the one exception: the seam vertices' tangents are recomputed from
        # the stitched sliver triangles and may swing (the skin normal map there is near-flat,
        # so the frame barely matters); they must still land finite and non-degenerate.
        packed_src = bbm._extract_office_drawable(mf_src, dm.hash64("g_body"), remap_atlas=True)
        stitched = bbm.stitch_center_seam(packed_src, skin_only=True)
        seam_idx = np.where(
            np.abs(
                np.asarray(stitched["verts"], dtype=np.float64)
                - np.asarray(packed_src["verts"], dtype=np.float64)
            ).max(axis=1) > 0
        )[0]
        assert len(seam_idx) > 0
        assert float(np.abs(np.asarray(dst_geo["verts"], dtype=np.float64)[seam_idx, 0]).max()) < 1e-4
        # a vertex's tangent is computed from its own triangles, so the stitch also moves the
        # seam vertices' one-ring neighbours; everywhere else the remap invariant holds as before
        topo = dm.decode_topology(
            mf_src.by_id(dm.decode_passthroughgp(mf_src.by_id(g_body_md_src["passthroughgp"]).payload)["topology"]).payload
        )
        faces = np.asarray(topo["indices"], dtype=np.int64).reshape(-1, 3)
        near_seam = np.zeros(len(src_geo["verts"]), dtype=bool)
        near_seam[faces[np.isin(faces, seam_idx).any(axis=1)].ravel()] = True
        for key in ("normals", "uvdir_u", "uvdir_v"):
            a = np.asarray(src_geo[key], dtype=np.float64)
            b = np.asarray(dst_geo[key], dtype=np.float64)
            cos = np.sum(a * b, axis=1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1))
            assert float(cos[~near_seam].min()) > 0.9999, (key, float(cos[~near_seam].min()))
            assert np.isfinite(b[near_seam]).all() and float(np.linalg.norm(b[near_seam], axis=1).min()) > 0.5, key

        # Shadow caster geometry keeps vanilla legacy header stream layout (pos, blendindices, blendweights).
        assert [(h["enum_type"], h["disk_type"]) for h in s_geo["headers"]] == [(1, 1), (17, 15), (19, 17)]
        assert s_geo["normals"] == [] and s_geo["uv0"] == []

        # Full BC3 mip chain (13 mips for 4096x2048) has matte diffuse alpha and DXT5nm (R=255, B=0) normal encoding.
        for tex_name, is_nm in (("acc_bunny_df.texture", False), ("acc_bunny_nm.texture", True)):
            raw = zf.read(f"{PREFIX}{UNIT_ROOT}/{tex_name}")
            h, w = struct.unpack_from("<II", raw, 12)
            mips = struct.unpack_from("<I", raw, 28)[0]
            assert (w, h, mips) == (4096, 2048, 13)
            hdr_1 = bytearray(raw[:128])
            struct.pack_into("<I", hdr_1, 28, 1)
            off = 128
            for level in range(mips):
                mw, mh = max(1, w >> level), max(1, h >> level)
                size = max(1, (mw + 3) // 4) * max(1, (mh + 3) // 4) * 16
                struct.pack_into("<II", hdr_1, 12, mh, mw)
                struct.pack_into("<I", hdr_1, 20, size)
                arr = np.asarray(Image.open(io.BytesIO(bytes(hdr_1) + raw[off:off + size])).convert("RGBA"))
                off += size
                if is_nm:
                    assert int(arr[..., 0].min()) == 255 and int(arr[..., 2].max()) == 0
                else:
                    assert int(arr[..., 3].max()) <= 24
            assert off == len(raw)


def _first_person_arms(raw: bytes) -> dict:
    """`g_arms` of a first-person model: vertices, faces, per-vertex {bone hash: weight}, the rig."""
    mf = dm.ModelFile.read(raw)
    objs, worlds = bbm._object_worlds(mf)
    md = next(
        dm.decode_model_data(s.payload) for s in mf.by_type(dm.MODEL_DATA)
        if dm.decode_model_data(s.payload)["version"] != 6
        and dm.decode_model_data(s.payload)["name_hash"] == dm.hash64("g_arms")
    )
    pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
    geo = dm.decode_geometry(mf.by_id(pg["geometry"]).payload)
    sb = dm.decode_skinbones(mf.by_id(md["skinbones"]).payload)
    palette = [objs[sb["objects"][slot]]["name_hash"] for slot in sb["maps"][0]]
    weights = []
    for bi, bw in zip(geo["blendindices"], geo["blendweights"]):
        row: dict[int, float] = {}
        for slot, w in zip(bi, (*bw, max(0.0, 1.0 - sum(bw)))):
            if w > bbm.WEIGHT_EPS:
                row[palette[slot]] = row.get(palette[slot], 0.0) + w
        weights.append(row)
    by_hash = {o["name_hash"]: sid for sid, o in objs.items()}
    return {
        "verts": np.asarray(geo["verts"], dtype=np.float64),
        "faces": np.asarray(dm.decode_topology(mf.by_id(pg["topology"]).payload)["indices"]).reshape(-1, 3),
        "weights": weights,
        "chains": bbm.arm_chains(objs),
        "arm_x": tuple(worlds[by_hash[h]][12] for h in ARM_HASHES),
    }


def test_first_person_arms_start_at_the_arm_joints_and_ride_the_arm_chains_alone(tmp_path: Path):
    """D134: in first person the spine and the shoulders sit on the camera, so nothing hangs off them.

    The 2026-12-05 heist capture showed the outfit's shoulders and collar as long strips across
    the view: `fps_officesuite` reached 12 cm inboard of the `Arm` joints and was part-bound to
    `Spine2`, `Neck` and the `Shoulder`s. Vanilla's own `g_arms` is the contract, and it is read
    here from the tracked template, not assumed.
    """
    import py7zr

    member = f"ccmt_acc_bunny/{FPS_UNIT}/{FPS_UNIT}.model"
    with py7zr.SevenZipFile(ROOT / "references/templates/ccmt_acc_bunny.7z", mode="r") as archive:
        archive.extract(path=tmp_path, targets=[member])
    vanilla = _first_person_arms((tmp_path / member).read_bytes())
    with sevenzip_pack.Archive(PACK) as zf:
        ours = _first_person_arms(zf.read(f"{PREFIX}{UNIT_ROOT}/{FPS_UNIT}/{FPS_UNIT}.model"))

    left_arm, right_arm = ARM_HASHES
    for name, arms in (("vanilla", vanilla), ("pack", ours)):
        x_left, x_right = arms["arm_x"]
        assert x_left < 0.0 < x_right
        x = arms["verts"][:, 0]
        # The contract, as vanilla keeps it: its rim is a ring within a centimetre of the joints.
        slack = 1.0 if name == "vanilla" else 1e-4
        assert not np.any((x > x_left + slack) & (x < x_right - slack)), name
        for xi, row in zip(x, arms["weights"]):
            chain = arms["chains"][left_arm if xi < 0.0 else right_arm]
            assert set(row) <= chain, name
            assert abs(sum(row.values()) - 1.0) < 1e-5, name

    # The cut is on the planes and nothing continues past it: an edge that lies on a plane has
    # one triangle, the kept one.
    x_left, x_right = ours["arm_x"]
    verts = ours["verts"]
    on_plane = np.minimum(np.abs(verts[:, 0] - x_left), np.abs(verts[:, 0] - x_right)) < 1e-4
    assert on_plane.sum() > 100
    welded = {}
    point = [welded.setdefault(tuple(np.round(v, 4)), len(welded)) for v in verts]
    edges: dict[tuple[int, int], int] = {}
    for a, b, c in ours["faces"]:
        for u, v in ((a, b), (b, c), (c, a)):
            if on_plane[u] and on_plane[v] and point[u] != point[v]:
                key = (min(point[u], point[v]), max(point[u], point[v]))
                edges[key] = edges.get(key, 0) + 1
    assert len(edges) > 100 and set(edges.values()) == {1}


def _strip() -> dict:
    """Two triangles from the left arm (x = -30) across the left plane (x = -20) to x = -10.

    Vertices 0 and 1 are on the arm, bound to `LeftForeArm`; 2 and 3 are inboard, bound half to
    `Spine2` and half to `LeftArm`. Vertex 4 is a spare arm vertex that holds `LeftShoulder` weight.
    """
    spine, shoulder, arm, forearm = (dm.hash64(n) for n in ("Spine2", "LeftShoulder", "LeftArm", "LeftForeArm"))
    return {
        "hips_pos": np.zeros(3),
        "verts": [(-30.0, 0.0, 0.0), (-30.0, 4.0, 0.0), (-10.0, 0.0, 0.0), (-10.0, 4.0, 0.0), (-40.0, 0.0, 0.0)],
        "normals": [(0.0, 0.0, 1.0)] * 5,
        "uv0": [(0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (1.0, 1.0), (-0.5, 0.0)],
        "faces": [(0, 2, 1), (1, 2, 3), (4, 0, 1)],
        "palette_hashes": [spine, shoulder, arm, forearm],
        "blendindices": [(3, 0, 0, 0), (3, 0, 0, 0), (0, 2, 0, 0), (0, 2, 0, 0), (1, 3, 0, 0)],
        "blendweights": [(1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.5, 0.5, 0.0), (0.5, 0.5, 0.0), (0.25, 0.75, 0.0)],
    }


def test_trim_fps_arms_splits_on_the_plane_and_folds_torso_weight():
    spine, shoulder, arm, forearm = (dm.hash64(n) for n in ("Spine2", "LeftShoulder", "LeftArm", "LeftForeArm"))
    chains = {ARM_HASHES[0]: {arm, forearm}, ARM_HASHES[1]: {dm.hash64("RightArm")}}
    out = bbm.trim_fps_arms(_strip(), (-20.0, 20.0), chains)

    # The two inboard vertices went; the three arm vertices keep their order; three crossings
    # follow: edges 0-2 and 1-2 (shared by both triangles) and 1-3.
    assert out["verts"][:3] == [(-30.0, 0.0, 0.0), (-30.0, 4.0, 0.0), (-40.0, 0.0, 0.0)]
    assert sorted(out["verts"][3:]) == [(-20.0, 0.0, 0.0), (-20.0, 2.0, 0.0), (-20.0, 4.0, 0.0)]
    assert out["trim"]["tris_split"] == 2 and out["trim"]["tris_dropped"] == 0
    assert out["trim"]["verts_added"] == 3 and out["trim"]["verts_dropped"] == 2
    # the first triangle left one triangle, the second a quad; the third was never touched
    assert len(out["faces"]) == 4 and out["faces"][0] == (2, 0, 1)
    assert out["indices"] == [i for f in out["faces"] for i in f]
    # the area of the strip outboard of the plane, in the winding the strip had
    area = 0.0
    for a, b, c in out["faces"][1:]:
        (ax, ay, _), (bx, by, _), (cx, cy, _) = (out["verts"][i] for i in (a, b, c))
        signed = 0.5 * ((bx - ax) * (cy - ay) - (cx - ax) * (by - ay))
        assert signed > 0.0
        area += signed
    assert area == pytest.approx(10.0 * 4.0)

    # Spine2 and LeftShoulder are out of the palette; what they held is on LeftArm.
    assert out["palette_hashes"] == [arm, forearm]
    assert out["trim"]["bones_folded"] == sorted({spine, shoulder})
    assert out["trim"]["bones_dropped"] == [spine, shoulder]
    weights = []
    for bi, bw in zip(out["blendindices"], out["blendweights"]):
        row = {}
        for slot, w in zip(bi, (*bw, 1.0 - sum(bw))):
            if w > bbm.WEIGHT_EPS:
                row[out["palette_hashes"][slot]] = w
        weights.append(row)
    assert weights[0] == {forearm: 1.0} and weights[1] == {forearm: 1.0}
    assert weights[2] == {forearm: 0.75, arm: 0.25}       # the spare vertex's shoulder weight
    for row, vert in zip(weights[3:], out["verts"][3:]):  # halfway along an edge
        assert vert[0] == -20.0
        assert row == pytest.approx({forearm: 0.5, arm: 0.5})
    # crossing UVs are interpolated: halfway between u = 0 and u = 1
    assert all(uv[0] == pytest.approx(0.5) for uv in out["uv0"][3:])


def test_trim_fps_arms_leaves_an_arm_that_is_already_inside_the_envelope_alone():
    forearm = dm.hash64("LeftForeArm")
    packed = _strip()
    packed["verts"] = [(x - 20.0, y, z) for x, y, z in packed["verts"]]     # all of it outboard
    packed["blendindices"] = [(3, 0, 0, 0)] * 5
    packed["blendweights"] = [(1.0, 0.0, 0.0)] * 5
    chains = {ARM_HASHES[0]: {dm.hash64("LeftArm"), forearm}, ARM_HASHES[1]: {dm.hash64("RightArm")}}
    out = bbm.trim_fps_arms(packed, (-20.0, 20.0), chains)
    assert out["verts"] == packed["verts"] and out["faces"] == packed["faces"]
    assert out["blendweights"] == packed["blendweights"]
    assert out["palette_hashes"] == [forearm] and set(out["blendindices"]) == {(0, 0, 0, 0)}
    assert out["trim"]["tris_split"] == out["trim"]["verts_rebound"] == 0


def test_trim_fps_arms_stops_on_a_vertex_that_lies_on_the_plane():
    import determinism

    packed = _strip()
    packed["verts"][2] = (-20.0, 0.0, 0.0)
    chains = {ARM_HASHES[0]: {dm.hash64("LeftArm")}, ARM_HASHES[1]: {dm.hash64("RightArm")}}
    with pytest.raises(determinism.TooClose):
        bbm.trim_fps_arms(packed, (-20.0, 20.0), chains)


def _drawable_geometry(mf: dm.ModelFile, name: str) -> dict:
    md = next(
        dm.decode_model_data(s.payload) for s in mf.by_type(dm.MODEL_DATA)
        if dm.decode_model_data(s.payload)["version"] != 6
        and dm.decode_model_data(s.payload)["name_hash"] == dm.hash64(name)
    )
    return dm.decode_geometry(
        mf.by_id(dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)["geometry"]).payload
    )


def test_stitch_center_seam_snaps_only_the_seam():
    body_uv = (640 / hta.WIDTH, -640 / hta.HEIGHT)          # centre of the body tile
    jewelry_uv = (1920 / hta.WIDTH, -1664 / hta.HEIGHT)     # centre of the jewelry tile
    packed = {
        "hips_pos": (0.0, 5.0, 100.0),
        "verts": [
            (-0.10, 10.0, 150.0),   # front seam, skin: snaps
            (0.14, -2.0, 160.0),    # back seam, skin: snaps
            (0.30, 10.0, 150.0),    # first real column out: stays
            (-0.10, 10.0, 120.0),   # below the chest/neck band: stays
            (-0.10, 3.0, 150.0),    # side of the torso (mid y): stays
            (-0.10, 10.0, 150.0),   # seam position but jewelry: stays while skin_only
        ],
        "uv0": [body_uv] * 5 + [jewelry_uv],
    }
    out = bbm.stitch_center_seam(packed, skin_only=True)
    assert [float(v[0]) for v in out["verts"]] == [0.0, 0.0, 0.30, -0.10, -0.10, -0.10]
    assert out["seam"]["verts_snapped"] == 2
    assert out["seam"]["max_shift_cm"] == pytest.approx(0.14)
    # nothing but x moves, and the input is not touched
    for before, after in zip(packed["verts"], out["verts"]):
        assert float(after[1]) == before[1] and float(after[2]) == before[2]
    assert packed["verts"][0][0] == -0.10
    out_all = bbm.stitch_center_seam(packed, skin_only=False)
    assert float(out_all["verts"][5][0]) == 0.0 and out_all["seam"]["verts_snapped"] == 3


def test_center_seam_is_shut_in_the_shipped_pack():
    """D136: in every shipped TPP unit the body skin's centre seam lies on the centre
    plane through the whole chest/neck band, shadow caster included. Reads only the
    shipped pack, so it runs where the OfficeSuite intermediate was never built."""
    hips_hash = dm.hash64("Hips")
    tile_x, tile_y, tile_side = hta.TILES["body"]
    with sevenzip_pack.Archive(PACK) as zf:
        for unit in TPP_UNITS:
            mf = dm.ModelFile.read(zf.read(f"{PREFIX}{UNIT_ROOT}/{unit}/{unit}.model"))
            objs, worlds = _worlds(mf)
            hips = next(worlds[i][3, :3] for i, o in objs.items() if o["name_hash"] == hips_hash)
            geo = _drawable_geometry(mf, "g_body")
            verts = np.asarray(geo["verts"], dtype=np.float64)
            uv = np.asarray(geo["uv0"], dtype=np.float64)
            in_body = (
                (uv[:, 0] * hta.WIDTH >= tile_x) & (uv[:, 0] * hta.WIDTH < tile_x + tile_side)
                & ((-uv[:, 1]) * hta.HEIGHT >= tile_y) & ((-uv[:, 1]) * hta.HEIGHT < tile_y + tile_side)
            )
            band = (
                (verts[:, 2] >= hips[2] + bbm.SEAM_Z_REL_HIPS_CM[0])
                & (verts[:, 2] <= hips[2] + bbm.SEAM_Z_REL_HIPS_CM[1])
                & ((verts[:, 1] >= 6.5) | (verts[:, 1] <= 0.0))
            )
            near = in_body & band & (np.abs(verts[:, 0] - hips[0]) <= bbm.SEAM_HALF_WIDTH_CM)
            assert int(near.sum()) >= 60, unit
            assert float(np.abs(verts[near, 0] - hips[0]).max()) < 1e-4, unit

        # the shadow caster of the representative unit, by the bare geometry rule (no UVs)
        mf = dm.ModelFile.read(
            zf.read(f"{PREFIX}{UNIT_ROOT}/ccmt_acc_bunny_female_average/ccmt_acc_bunny_female_average.model")
        )
        objs, worlds = _worlds(mf)
        hips = next(worlds[i][3, :3] for i, o in objs.items() if o["name_hash"] == hips_hash)
        s_verts = np.asarray(_drawable_geometry(mf, "s_body")["verts"], dtype=np.float64)
        s_band = (
            (s_verts[:, 2] >= hips[2] + bbm.SEAM_Z_REL_HIPS_CM[0])
            & (s_verts[:, 2] <= hips[2] + bbm.SEAM_Z_REL_HIPS_CM[1])
            & ((s_verts[:, 1] >= 6.5) | (s_verts[:, 1] <= 0.0))
        )
        s_near = s_band & (np.abs(s_verts[:, 0] - hips[0]) <= bbm.SEAM_HALF_WIDTH_CM)
        assert int(s_near.sum()) >= 300
        assert float(np.abs(s_verts[s_near, 0] - hips[0]).max()) < 1e-4


def test_out_outside_dist_writes_a_portable_sidecar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """`--out build/...7z` (the docstring example) must not crash on repo=None (T1).

    `write_pack_checksum` picks the portable basename-only sidecar itself when the
    pack is outside ROOT/dist, so main() must hand it ROOT, never None.
    """
    import build_bunny_body_mod as bbm
    import determinism

    monkeypatch.setattr(bbm, "build_members", lambda **kwargs: {"a/test.txt": b"ok"})
    monkeypatch.setattr(determinism, "enter", lambda *a, **k: None)
    out = tmp_path / "scratch.7z"
    assert bbm.main(["--out", str(out)]) == 0
    sidecar = out.with_name(out.name + ".sha256")
    assert out.is_file() and sidecar.is_file()
    assert sidecar.read_text(encoding="utf-8").endswith("  scratch.7z\n")
    assert verify_checksum(out, ROOT, portable=True) == hashlib.sha256(out.read_bytes()).hexdigest()
