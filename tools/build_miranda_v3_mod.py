#!/usr/bin/env python3
"""Build `Miranda Lawson_over_Hila.7z`: Miranda v2 with `HMF_HED_PROMiranda_Face_Norm.png` face normals.

    make -sC tools/pd2-las miranda_v3       # writes dist/Miranda/Miranda Lawson_over_Hila.7z
    .venv/bin/python tools/build_miranda_v3_mod.py --check   # ... and fails if bytes move

Reuses the v2 sculpted head geometry, skin-tone-matched diffuse atlas, and Hila
unit patchers from `tools/build_miranda_v2_mod.py`, replacing only the `face` tile
of the normal-map atlas (`head_nm.texture`) with `references/textures/HMF_HED_PROMiranda_Face_Norm.png`.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import build_joy_head_mods as joy  # noqa: E402
import build_miranda_v2_mod as v2  # noqa: E402
import build_xps_head_mods as xps_mods  # noqa: E402
import dds  # noqa: E402
import determinism  # noqa: E402
import xps_head_atlas as atlas_mod  # noqa: E402
import xps_head_plans as plans  # noqa: E402
from dist_paths import dist_path  # noqa: E402

FACE_NORM_PNG = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"
PACK = dist_path(ROOT, "Miranda Lawson_over_Hila.7z")
PREFIX = "Miranda Lawson over Hila"


def _head_textures_v3(
    plan: plans.HeadPlan,
    images: dict[str, object],
    scene: object,
) -> tuple[bytes, bytes]:
    import numpy as np
    from PIL import Image

    df = xps_mods._diffuse_atlas(plan, images)
    if plan.cutout_alpha < 255:
        df_dds = atlas_mod.encode(
            df,
            tiles=atlas_mod.HEAD_TILES,
            cutout_tiles={"hair", "lashes"},
            cutout_alpha=plan.cutout_alpha,
        )
    else:
        df_dds = atlas_mod.encode(df)

    nm = xps_mods._normal_atlas(plan, images, scene=scene)
    face_tile = atlas_mod.HEAD_TILES["face"]
    face_rgba = np.asarray(Image.open(FACE_NORM_PNG).convert("RGBA"), np.uint8)
    face_rgba = atlas_mod.fit_image(Image.fromarray(face_rgba), (face_tile.w, face_tile.h))
    face_nm = dds.pd2_normal_channels(face_rgba, invert_y=True)
    if "face" in plan.normal_strength:
        face_nm = xps_mods.attenuate_normal_xy(face_nm, plan.normal_strength["face"])
    nm[face_tile.y:face_tile.y + face_tile.h, face_tile.x:face_tile.x + face_tile.w] = face_nm

    return df_dds, atlas_mod.encode(nm)


def build(out_path: Path = PACK) -> Path:
    determinism.enter(__file__)
    mesh = v2.read_mesh()
    atom0, atom1 = v2.scene_atoms(mesh)
    atom1 = v2.clear_hair_neck_and_collar(atom0, atom1)
    atom0 = v2.upright_neck_normals(atom0)
    plan = plans.MIRANDA_CUSTOM

    packed = joy._prepare_combined_head_arrays(
        atom0,
        atom1,
        bone_offset=1,
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
        orthonormal_tangents=plan.orthonormal_tangents,
    )
    print(f"Miranda Lawson_over_Hila: atom0 {len(atom0['verts']):,}v/{len(atom0['tris']):,}t, "
          f"atom1 {len(atom1['verts']):,}v/{len(atom1['tris']):,}t")

    with plan.scene_object() as scene:
        _, images, parts, _, _ = plans.build_parts(plan, scene)
        images = xps_mods.dress_cards(images, plan.card_art, scenes={plan.archive: scene})
        images = v2.match_skin_tone_to_honoka(images)
        images = v2.level_neck_tone(images, parts)
        head_df_dds, head_nm_dds = _head_textures_v3(plan, images, scene=scene)

    icon_dds = joy.edited_icon_dds("Miranda Lawson_over_Hila.dds")   # D141: the owner's edited menu icon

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
        f"{PREFIX}/{joy.HILA_ICON_PATH}": icon_dds,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}.model": model,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_menu.model": model,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}.object": obj,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_menu.object": menu_obj,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female.material_config": mtr,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config": mtr_cc,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_head_df.texture": head_df_dds,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_head_nm.texture": head_nm_dds,
    }
    joy.write_deterministic_zip(files, [out_path])
    return out_path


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
    with tempfile.TemporaryDirectory(prefix="miranda_v3_check_") as td:
        rebuilt = build(Path(td) / PACK.name)
        after = rebuilt.read_bytes()
    if before != after:
        print(f"{PACK.name}: rebuilt bytes differ from the tracked ones")
        return 1
    print(f"{PACK.name}: rebuild reproduced the tracked bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
