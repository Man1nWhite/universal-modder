#!/usr/bin/env python3
"""Build `Miranda_over_Hila_v3.zip`: v2's Miranda head over Hila, with the owner's
authored ME2 face normal.

    make -sC tools/pd2-las miranda_v3        # writes dist/Miranda/Miranda_over_Hila_v3.zip
    .venv/bin/python tools/build_miranda_v3_mod.py --check   # ... and fails if bytes move

`Miranda_over_Hila_v3` is `Miranda_over_Hila_v2` (D124-D126) with exactly one
change: the face tile of the `_head_nm` atlas is the owner's authored ME2 face
normal `references/textures/HMF_HED_PROMiranda_Face_Norm.png` (a re-save of the
ME2 `HMF_HED_PROMiranda_Face_Norm.tga`), routed through the plan's
`normal_overrides` (`xps_head_plans.MIRANDA_V3`). The XPS archive's own
`HMF_HED_PROMiranda_Face_Norm.png` is the same map with its blue (Z) channel
clamped to 255 and its red/green channels re-authored; PD2's normal shader reads
only red (X, packed into alpha) and green (Y), so the override swaps the face's
bump detail while every other tile, the whole diffuse atlas, the mesh, the
skinning and the collar clearance stay v2's.

Everything else is v2's pipeline, imported rather than re-written so the two
packs cannot drift: the tracked mesh digest `references/miranda_v2/head_v2.json`
(`read_mesh`, `scene_atoms`), the collar/neck hair drape
(`clear_hair_neck_and_collar`), the D118 atlas plan (`xps_head_plans.MIRANDA_V3`
over `build_xps_head_mods`), the skin-tone match to Honoka's `L_3.dds`
(`match_skin_tone_to_honoka`), the Hila unit patchers (`build_joy_head_mods`),
and the deterministic zip writer. `tests/test_miranda_v3.py` holds the
geometry-vs-v2, atlas and `--check` invariants on the shipped zip.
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

import build_miranda_v2_mod as bmv2  # noqa: E402
import build_joy_head_mods as joy  # noqa: E402
import build_xps_head_mods as xps_mods  # noqa: E402
import determinism  # noqa: E402
import xps_head_plans as plans  # noqa: E402
from dist_paths import dist_path  # noqa: E402

PACK = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
PREFIX = "Miranda over Hila v3"
PLAN = plans.MIRANDA_V3


def build(out_path: Path = PACK) -> Path:
    determinism.enter(__file__)
    mesh = bmv2.read_mesh()
    atom0, atom1 = bmv2.scene_atoms(mesh)
    atom1 = bmv2.clear_hair_neck_and_collar(atom0, atom1)

    packed = joy._prepare_combined_head_arrays(
        atom0,
        atom1,
        bone_offset=1,
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
        orthonormal_tangents=PLAN.orthonormal_tangents,
    )
    print(f"Miranda_over_Hila_v3: atom0 {len(atom0['verts']):,}v/{len(atom0['tris']):,}t, "
          f"atom1 {len(atom1['verts']):,}v/{len(atom1['tris']):,}t")

    with PLAN.scene_object() as scene:
        _, images, _, _, _ = plans.build_parts(PLAN, scene)
        images = xps_mods.dress_cards(images, PLAN.card_art, scenes={PLAN.archive: scene})
        images = bmv2.match_skin_tone_to_honoka(images)
        head_df_dds, head_nm_dds = xps_mods._head_textures(PLAN, images, scene=scene)
    for tile, rel in PLAN.normal_overrides.items():
        print(f"Miranda_over_Hila_v3: {tile} normal from {rel}")

    portrait = xps_mods._portrait(PLAN, atom0, atom1, images)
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
