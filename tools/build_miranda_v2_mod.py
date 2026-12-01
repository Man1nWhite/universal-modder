#!/usr/bin/env python3
"""Build `Miranda_over_Hila_v2.zip`: the owner's Blender-sculpted Miranda head over Hila.

    make -sC tools/pd2-las miranda_v2       # writes dist/Miranda/Miranda_over_Hila_v2.zip
    .venv/bin/python tools/build_miranda_v2_mod.py --check   # ... and fails if bytes move

Reads the owner's Blender scene (`references/characters/Miranda.blend`) through the
tracked digest `references/miranda_v2/head_v2.json` and packages it onto Hila's
`ecp_female` rig using the D118 Miranda texture pipeline (`build_xps_head_mods`,
`xps_head_plans.MIRANDA_CUSTOM`) and Hila unit patchers (`build_joy_head_mods`).

Why the scene: `Miranda_Custom_over_Hila` ran `break_hair_at_collar()`, tucking the
lower hair inward where it clipped into Hila's shirt collar and shoulders. In
`Miranda.blend`, the owner re-sculpted `mat1` (`mtr_hair` + lashes) outward and
backward so the long hair drapes cleanly outside the collar and shoulders, while
leaving `mat0` (`mtr_head`: face, eyes, scalp, neck) and the D118 atlases untouched.
`tests/test_miranda_v2.py` holds those geometry, container, material-group, atlas,
and skinning invariants on the shipped zip.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import build_joy_head_mods as joy  # noqa: E402
import build_xps_head_mods as xps_mods  # noqa: E402
import determinism  # noqa: E402
import xps_head_plans as plans  # noqa: E402
from dist_paths import dist_path  # noqa: E402

MESH = ROOT / "references/miranda_v2/head_v2.json"
L3_DDS = ROOT / "references/honoka/L_3.dds"
PACK = dist_path(ROOT, "Miranda_over_Hila_v2.zip")
PACK_V3 = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
FACE_NORMAL_V3 = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"
PREFIX = "Miranda over Hila v2"

# Outer radial envelope (cm around XY=(0, 4.5)) of OfficeSuite_over_Bunny's shirt collar
# + vanilla ecp_female's g_body collar across Z=148..167.5 (14 x 32 angular sectors).
# Kept inline so miranda_v2 builds independently of OfficeSuite_over_Bunny.zip in `fresh`.
_COLLAR_CENTER_XY = (0.0, 4.5)
_COLLAR_Z = (
    148.0, 149.5, 151.0, 152.5, 154.0, 155.5, 157.0,
    158.5, 160.0, 161.5, 163.0, 164.5, 166.0, 167.5,
)
_COLLAR_ENVELOPE_RAD = (
    (26.67, 26.84, 26.84, 20.40, 18.63, 14.17, 12.42, 11.50, 11.50, 12.44, 14.06, 18.79, 20.28, 27.11, 27.11, 27.11, 24.47, 21.84, 18.69, 19.01, 20.06, 20.06, 19.75, 18.87, 18.89, 22.07, 22.07, 20.65, 19.07, 18.62, 21.88, 24.55),
    (25.38, 25.38, 25.11, 21.87, 12.67, 11.54, 10.42, 9.40, 9.39, 10.39, 11.49, 12.64, 21.71, 25.10, 25.36, 25.36, 23.38, 21.84, 16.34, 16.93, 19.84, 19.84, 18.86, 14.83, 14.92, 20.40, 20.40, 20.39, 17.19, 16.42, 21.88, 23.41),
    (25.38, 25.38, 23.91, 20.80, 15.88, 13.51, 11.55, 10.66, 10.66, 11.59, 13.41, 15.93, 20.56, 23.90, 23.90, 23.90, 23.43, 20.07, 16.67, 17.07, 17.07, 15.79, 14.23, 14.01, 13.69, 18.66, 19.33, 19.33, 17.79, 16.85, 20.11, 23.45),
    (23.89, 23.89, 22.17, 19.71, 15.88, 13.51, 11.55, 10.66, 10.66, 11.59, 13.41, 15.93, 15.93, 22.17, 22.17, 22.18, 22.18, 19.64, 14.78, 17.07, 17.07, 15.79, 12.84, 9.45, 9.45, 15.93, 18.01, 18.01, 17.09, 14.83, 19.56, 22.19),
    (20.68, 20.49, 20.43, 19.20, 14.83, 12.51, 10.47, 9.71, 9.71, 10.42, 12.34, 14.89, 19.16, 20.43, 20.49, 20.67, 20.67, 16.63, 14.22, 14.23, 14.23, 10.78, 10.78, 8.66, 8.66, 11.82, 11.82, 14.25, 14.25, 14.25, 16.66, 20.68),
    (20.23, 20.23, 18.86, 14.83, 14.83, 12.51, 10.47, 9.17, 9.17, 10.42, 12.34, 14.89, 14.89, 18.88, 20.29, 20.29, 17.28, 16.05, 12.47, 12.19, 12.19, 10.77, 10.08, 7.92, 7.82, 10.76, 10.80, 12.22, 12.22, 12.96, 16.09, 17.96),
    (16.62, 16.62, 14.88, 13.48, 11.80, 9.83, 9.83, 9.17, 9.17, 9.81, 9.81, 11.79, 13.57, 14.83, 16.62, 16.62, 16.22, 14.16, 12.23, 10.17, 9.96, 9.96, 7.92, 7.92, 7.82, 9.79, 9.98, 9.98, 10.87, 12.27, 14.20, 16.27),
    (12.65, 12.92, 12.92, 11.49, 10.20, 8.65, 8.65, 7.94, 7.94, 8.57, 8.57, 10.06, 11.46, 12.89, 12.89, 12.61, 12.43, 11.81, 11.05, 11.05, 8.83, 6.84, 6.54, 6.40, 7.26, 9.20, 9.56, 9.56, 11.02, 11.02, 11.81, 12.49),
    (12.21, 12.21, 11.15, 11.15, 9.99, 8.72, 8.64, 8.42, 8.41, 8.57, 8.69, 9.94, 11.15, 11.92, 12.21, 12.21, 11.80, 9.72, 10.02, 10.02, 9.02, 4.35, 4.27, 4.27, 4.29, 4.29, 6.15, 9.06, 10.06, 10.06, 9.73, 11.88),
    (10.20, 10.54, 10.54, 9.24, 9.24, 8.92, 8.59, 8.59, 8.59, 8.59, 8.90, 9.21, 9.21, 10.50, 10.50, 10.16, 9.39, 9.39, 6.91, 4.63, 3.83, 3.83, 3.69, 3.50, 3.50, 3.69, 3.84, 7.99, 7.99, 6.96, 9.41, 9.41),
    (7.86, 9.53, 9.53, 8.17, 8.41, 8.41, 8.26, 8.26, 8.26, 8.26, 8.38, 8.38, 8.12, 9.50, 9.50, 7.82, 6.11, 6.11, 5.54, 3.60, 3.60, 3.48, 3.48, 3.42, 3.42, 3.48, 3.48, 3.60, 3.60, 6.24, 6.24, 6.41),
    (5.95, 6.32, 7.18, 7.18, 7.71, 7.71, 7.41, 7.59, 7.59, 7.39, 7.68, 7.68, 7.13, 7.13, 5.81, 5.81, 5.81, 3.66, 3.66, 3.56, 3.56, 3.65, 3.65, 3.73, 3.73, 3.65, 3.65, 3.56, 3.56, 3.76, 3.76, 4.00),
    (4.68, 4.68, 6.53, 6.53, 6.81, 6.81, 7.01, 7.24, 7.24, 6.99, 6.77, 6.77, 6.49, 6.49, 4.67, 4.67, 4.22, 3.70, 3.70, 3.59, 3.59, 3.65, 3.65, 0.00, 0.00, 3.65, 3.65, 3.59, 3.59, 3.70, 3.70, 4.22),
    (4.68, 4.68, 5.27, 5.27, 5.60, 5.78, 6.02, 6.20, 6.20, 6.02, 5.77, 5.60, 5.26, 5.26, 4.67, 4.67, 4.22, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 4.22),
)


def read_mesh(path: Path = MESH) -> dict:
    """The tracked digest as float arrays, in Diesel centimetres."""
    import numpy as np

    document = json.loads(path.read_text(encoding="utf-8"))
    positions = np.asarray(document["positions"], np.float64) * 1e-5
    normals = np.asarray(document["normals"], np.float64) * 1e-6
    uv = np.asarray(document["uv"], np.float64) * 1e-6           # (triangle, corner, 2)
    triangles = np.asarray(document["triangles"], np.int32)
    materials = np.asarray(document["materials"], np.int32)
    counts = document["counts"]
    if positions.shape != (counts["vertices"], 3) or normals.shape != (counts["vertices"], 3):
        raise SystemExit(
            f"{path}: {positions.shape} positions / {normals.shape} normals for {counts['vertices']} vertices"
        )
    if triangles.shape != (counts["triangles"], 3) or uv.shape != (len(triangles), 3, 2):
        raise SystemExit(f"{path}: {triangles.shape} triangles and {uv.shape} corner UVs")
    if materials.shape != (counts["triangles"],) or not set(np.unique(materials)).issubset({0, 1}):
        raise SystemExit(f"{path}: unexpected material indices in {path}")

    blend = ROOT / document["source"]["blend"]
    recorded = document["source"]["blend_sha256"]
    actual = hashlib.sha256(blend.read_bytes()).hexdigest()
    if actual != recorded:
        raise SystemExit(
            f"{path}: was read from {recorded[:16]}, but {blend.relative_to(ROOT)} "
            f"is now {actual[:16]}: re-read it with "
            f"tools/pd2-las/miranda_v2_from_blend.py"
        )
    return {
        "positions": positions,
        "normals": normals,
        "uv": uv,
        "triangles": triangles,
        "materials": materials,
        "document": document,
    }


def scene_atoms(mesh: dict) -> tuple[dict[str, object], dict[str, object]]:
    """Split the digest into deduplicated opaque (`mat0`) and cutout (`mat1`) meshes."""
    import numpy as np

    verts = mesh["positions"]
    normals = mesh["normals"]
    corner_uv = mesh["uv"]
    triangles = mesh["triangles"]
    materials = mesh["materials"]

    atoms: list[dict[str, object]] = []
    for mat_id in (0, 1):
        wanted = materials == mat_id
        tris = triangles[wanted]
        soup = tris.reshape(-1)
        v_d, n_d, uv_d, t_d = joy.deduplicate_mesh(
            verts[soup].astype(np.float32),
            normals[soup].astype(np.float32),
            corner_uv[wanted].reshape(-1, 2).astype(np.float32),
            np.arange(len(soup), dtype=np.int32).reshape(-1, 3),
        )
        atoms.append({"verts": v_d, "normals": n_d, "uvs": uv_d, "tris": t_d})
    return atoms[0], atoms[1]


def _collar_envelope_rad(z: float, ang: float) -> float:
    import math
    import numpy as np

    z_step = _COLLAR_Z[1] - _COLLAR_Z[0]
    zf = float(np.clip((z - _COLLAR_Z[0]) / z_step, 0.0, len(_COLLAR_Z) - 1.0001))
    zi = int(zf)
    zt = zf - zi
    n_ang = len(_COLLAR_ENVELOPE_RAD[0])
    af = ((ang + math.pi) / (2.0 * math.pi) * n_ang - 0.5) % n_ang
    ai0 = int(af) % n_ang
    ai1 = (ai0 + 1) % n_ang
    at = af - int(af)
    row0, row1 = _COLLAR_ENVELOPE_RAD[zi], _COLLAR_ENVELOPE_RAD[zi + 1]
    r0 = row0[ai0] * (1.0 - at) + row0[ai1] * at
    r1 = row1[ai0] * (1.0 - at) + row1[ai1] * at
    return r0 * (1.0 - zt) + r1 * zt


def clear_hair_neck_and_collar(
    atom0: dict[str, object], atom1: dict[str, object]
) -> dict[str, object]:
    """Smoothly drape `mat1` hair outside Miranda's neck and collar/shoulder envelope."""
    import numpy as np

    v0 = np.asarray(atom0["verts"], np.float64)
    n0 = np.asarray(atom0["normals"], np.float64)
    v1 = np.asarray(atom1["verts"], np.float64).copy()
    n1 = np.asarray(atom1["normals"], np.float64).copy()
    t1 = np.asarray(atom1["tris"], np.int32)
    uv1 = np.asarray(atom1["uvs"], np.float32)
    is_hair = uv1[:, 0] < 0.5  # excludes lashes (u >= 0.5)

    pos_key = np.round(v1 * 1000.0).astype(np.int64)
    _, weld_first, weld_inv = np.unique(pos_key, axis=0, return_index=True, return_inverse=True)
    n_w = len(weld_first)
    adj_sets = [set() for _ in range(n_w)]
    for a, b, c in t1:
        wa, wb, wc = int(weld_inv[a]), int(weld_inv[b]), int(weld_inv[c])
        adj_sets[wa].update((wb, wc))
        adj_sets[wb].update((wa, wc))
        adj_sets[wc].update((wa, wb))

    vw = v1[weld_first]
    hw = is_hair[weld_first]
    adj = [sorted(j for j in s if hw[j]) for s in adj_sets]

    neck_mask = v0[:, 2] < 168.0
    vn, nn = v0[neck_mask], n0[neck_mask]
    cx, cy = _COLLAR_CENTER_XY
    req_disp = np.zeros_like(vw)

    for wi in np.nonzero(hw & (vw[:, 2] < 168.5))[0]:
        p = vw[wi]
        rad_xy = np.array([p[0] - cx, p[1] - cy, 0.0], dtype=np.float64)
        r_p = float(np.linalg.norm(rad_xy))
        dir_rad = rad_xy / max(r_p, 1e-9)

        d2_n = ((vn - p) ** 2).sum(axis=1)
        ni = int(d2_n.argmin())
        if float(np.sqrt(d2_n[ni])) < 2.6 and p[2] < 167.0:
            sn = float(np.dot(p - vn[ni], nn[ni]))
            target_c = 1.55 * float(np.clip((167.0 - p[2]) / 3.0, 0.0, 1.0))
            if sn < target_c:
                push = dir_rad * 0.6 + np.array([nn[ni, 0], nn[ni, 1], 0.0]) * 0.4
                push /= max(float(np.linalg.norm(push)), 1e-9)
                req_disp[wi] += push * (target_c - sn)

        p_cur = p + req_disp[wi]
        if 150.0 <= p_cur[2] <= 167.0:
            r_cur = float(np.hypot(p_cur[0] - cx, p_cur[1] - cy))
            ang_cur = float(np.arctan2(p_cur[1] - cy, p_cur[0] - cx))
            max_cr = _collar_envelope_rad(float(p_cur[2]), ang_cur)
            if r_cur < max_cr + 0.85:
                need = (max_cr + 0.85) - r_cur
                push = dir_rad.copy()
                if p_cur[1] > 6.5:
                    push = push * 0.85 + np.array([0.0, 0.30, 0.0])
                    push /= max(float(np.linalg.norm(push)), 1e-9)
                req_disp[wi] += push * need

    disp = req_disp.copy()
    for _ in range(22):
        nxt = disp.copy()
        for wi in np.nonzero(hw)[0]:
            nbrs = adj[wi]
            if not nbrs:
                continue
            cand_d = disp[wi] * 0.35 + disp[nbrs].mean(axis=0) * 0.65
            rmag = float(np.linalg.norm(req_disp[wi]))
            if rmag > 1e-6:
                rdir = req_disp[wi] / rmag
                proj = float(np.dot(cand_d, rdir))
                if proj < rmag:
                    cand_d = cand_d + rdir * (rmag - proj)
            if vw[wi, 2] > 168.0:
                cand_d *= float(np.clip((172.5 - vw[wi, 2]) / 4.5, 0.0, 1.0))
            nxt[wi] = cand_d
        disp = nxt

    v1_new = v1 + disp[weld_inv]

    tri_v = v1_new[t1]
    fn = np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0])
    vn_new = np.zeros_like(v1_new)
    for k in range(3):
        np.add.at(vn_new, t1[:, k], fn)
    wn = np.zeros((n_w, 3), dtype=np.float64)
    np.add.at(wn, weld_inv, vn_new)
    wn /= np.maximum(np.linalg.norm(wn, axis=1, keepdims=True), 1e-12)
    vn_new = wn[weld_inv]
    alpha_n = np.clip(np.linalg.norm(disp[weld_inv], axis=1) / 0.5, 0.0, 1.0)[:, None]
    n1_new = n1 * (1.0 - alpha_n) + vn_new * alpha_n
    n1_new /= np.maximum(np.linalg.norm(n1_new, axis=1, keepdims=True), 1e-12)

    return {
        "verts": v1_new.astype(np.float32),
        "normals": n1_new.astype(np.float32),
        "uvs": atom1["uvs"],
        "tris": t1,
    }


def match_skin_tone_to_honoka(images: dict, l3_path: Path = L3_DDS) -> dict:
    """Skin-masked RGB match on `face`/`neck`/`scalp` to Honoka's `L_3.dds` body skin."""
    import numpy as np
    from PIL import Image

    with Image.open(l3_path) as l3_im:
        l3 = np.asarray(l3_im.convert("RGBA"), np.uint8)[:, :, :3]
    bright = (l3[:, :, 0] > 170) & (l3[:, :, 1] > 120) & (l3[:, :, 2] > 90)
    # p80 of L_3.dds bright skin ([206, 158, 132]) with slight R/G balance matching the
    # OfficeSuite upper-chest UV patch and compensating vertical neck diffuse shading.
    target_rgb = np.percentile(l3[bright], 80, axis=0).astype(np.float32) * np.array(
        [1.02, 0.99, 1.00], dtype=np.float32
    )

    out = dict(images)
    for tile_name in ("face", "neck", "scalp"):
        arr = np.asarray(out[tile_name], np.float32).copy()
        r, b = arr[:, :, 0], arr[:, :, 2]
        w_lum = np.clip((r - 55.0) / 55.0, 0.0, 1.0)
        w_warm = np.clip(((r - b) - 10.0) / 20.0, 0.0, 1.0)
        w = w_lum * w_warm
        src_med = np.median(arr[w > 0.85, :3], axis=0)
        gain = target_rgb / src_med
        scale = (1.0 - w[:, :, None]) + w[:, :, None] * gain[None, None, :]
        arr[:, :, :3] = np.clip(np.rint(arr[:, :, :3] * scale), 0.0, 255.0)
        out[tile_name] = arr.astype(np.uint8)
    return out


def _build_variant(
    out_path: Path,
    *,
    version: int,
    normal_overrides: dict[str, Path] | None = None,
) -> Path:
    mesh = read_mesh()
    atom0, atom1 = scene_atoms(mesh)
    atom1 = clear_hair_neck_and_collar(atom0, atom1)
    plan = plans.MIRANDA_CUSTOM
    prefix = PREFIX if version == 2 else f"Miranda over Hila v{version}"
    pack_name = f"Miranda_over_Hila_v{version}"

    packed = joy._prepare_combined_head_arrays(
        atom0,
        atom1,
        bone_offset=1,
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
        orthonormal_tangents=plan.orthonormal_tangents,
    )
    print(f"{pack_name}: atom0 {len(atom0['verts']):,}v/{len(atom0['tris']):,}t, "
          f"atom1 {len(atom1['verts']):,}v/{len(atom1['tris']):,}t")

    with plan.scene_object() as scene:
        _, images, _, _, _ = plans.build_parts(plan, scene)
        images = xps_mods.dress_cards(images, plan.card_art, scenes={plan.archive: scene})
        images = match_skin_tone_to_honoka(images)
        head_df_dds, head_nm_dds = xps_mods._head_textures(
            plan, images, scene=scene, normal_overrides=normal_overrides,
        )

    portrait = xps_mods._portrait(plan, atom0, atom1, images)
    icon_dds = joy.make_character_icon_dds(portrait)

    hila_root = joy.ensure_hila_extracted(joy.EXTRACT_DIR / "ecp_female")
    hair_objs = ["g_hair_mask_off", "g_hair_mask_on"]
    stem = joy.HILA_UNIT_STEM
    model = joy.patch_female_heister_model(
        (hila_root / f"{stem}.model").read_bytes(),
        head_drawables=["g_head"],
        collapse_drawables=hair_objs,
        head_mat_name="mtr_head",
        hair_mat_name="mtr_hair",
        packed_head=packed,
    )
    obj = joy.disable_objects_in_xml((hila_root / f"{stem}.object").read_bytes(), hair_objs)
    menu_obj = joy.disable_objects_in_xml(
        (hila_root / f"{stem}_menu.object").read_bytes(), hair_objs)
    mtr = xps_mods.patch_hila_head_and_hair(
        (hila_root / "mtr_criminal_ecp_female.material_config").read_bytes())
    mtr_cc = xps_mods.patch_hila_head_and_hair(
        (hila_root / "mtr_criminal_ecp_female_cc.material_config").read_bytes())

    files = {
        f"{prefix}/{joy.HILA_ICON_PATH}": icon_dds,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}.model": model,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_menu.model": model,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}.object": obj,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_menu.object": menu_obj,
        f"{prefix}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female.material_config": mtr,
        f"{prefix}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config": mtr_cc,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_head_df.texture": head_df_dds,
        f"{prefix}/{joy.HILA_UNIT_DIR}/{stem}_head_nm.texture": head_nm_dds,
    }
    joy.write_deterministic_zip(files, [out_path])
    return out_path


def build(out_path: Path = PACK) -> Path:
    """Build the accepted v2 pack, retaining its archived XPS normal maps."""
    determinism.enter(__file__)
    return _build_variant(out_path, version=2)


def build_v3(out_path: Path = PACK_V3) -> Path:
    """Build v3 with the supplied face normal map, keeping every other v2 asset."""
    return _build_variant(
        out_path,
        version=3,
        normal_overrides={"face": FACE_NORMAL_V3},
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--check",
        action="store_true",
        help="rebuild into a temp dir and compare with the tracked bytes, writing nothing to dist/",
    )
    args = ap.parse_args(argv)
    if not args.check:
        build()
        return 0
    before = PACK.read_bytes()
    with tempfile.TemporaryDirectory(prefix="miranda_v2_check_") as td:
        rebuilt = build(Path(td) / PACK.name)
        after = rebuilt.read_bytes()
    if before != after:
        print(f"{PACK.name}: rebuilt bytes differ from the tracked ones")
        return 1
    print(f"{PACK.name}: rebuild reproduced the tracked bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
