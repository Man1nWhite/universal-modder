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
PACK = dist_path(ROOT, "Miranda_over_Hila_v2.zip")
PREFIX = "Miranda over Hila v2"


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


def build(out_path: Path = PACK) -> Path:
    determinism.enter(__file__)
    mesh = read_mesh()
    atom0, atom1 = scene_atoms(mesh)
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
    print(f"Miranda_over_Hila_v2: atom0 {len(atom0['verts']):,}v/{len(atom0['tris']):,}t, "
          f"atom1 {len(atom1['verts']):,}v/{len(atom1['tris']):,}t")

    with plan.scene_object() as scene:
        _, images, _, _, _ = plans.build_parts(plan, scene)
        images = xps_mods.dress_cards(images, plan.card_art, scenes={plan.archive: scene})
        head_df_dds, head_nm_dds = xps_mods._head_textures(plan, images, scene=scene)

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
