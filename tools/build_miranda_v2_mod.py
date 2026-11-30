#!/usr/bin/env python3
"""Build `Miranda_Custom_over_Hila_v2.zip`: the owner's Miranda head from their Blender scene.

    make -sC tools/pd2-las miranda_v2       # writes dist/Miranda/Miranda_Custom_over_Hila_v2.zip
    .venv/bin/python tools/build_miranda_v2_mod.py --check   # ... and fails if bytes move

Reads the tracked digest `references/miranda_v2/head.json` (read once from
`references/characters/Miranda.blend` by `tools/pd2-las/miranda_v2_from_blend.py`)
and packages it exactly as the XPS head packs are packaged: the pack replaces Hila's
`g_head` drawable inside `npc_criminal_ecp_female.model` / `_menu.model`, collapses her
two mask-off/on hair drawables in the `.object` files, and draws the head in two atoms —
the opaque `mtr_head` and the `ALPHA_MASKED` `mtr_hair` (hair and lashes share it). The
body, collar, coat and everything else in the unit stay the game's.

What this pack is, and what it is not:

* **The head is the accepted one.** The digest's `mtr_head` half is the XPS head
  `Miranda_Custom_over_Hila.zip` ships, vertex for vertex (within 0.004 cm) — see the
  reader's docstring for the measurement.
* **The hair is the owner's drape.** The scene's cards are pushed out over the shoulders
  instead of being pulled in to a 7 cm radius at the collar (`break_hair_at_collar`, which
  the XPS builder runs); nothing here re-applies that squeeze. The build prints the hair's
  bounds so a rebuild of the wrong scene is visible in the log.
* **The art is unchanged.** The atlas comes from the same `xps_head_plans.MIRANDA_CUSTOM`
  scene, card art and D118 eye override the accepted pack uses, so the two packs ship the
  same `_head_df`/`_head_nm` bytes and differ only in geometry. The scene carries that same
  diffuse packed, byte for byte, which is how it says it was made from the D118 build.
* **Hair is doubled.** The scene's cards are one-sided; `_pack_atoms` doubles the masked
  atom's triangles, as both XPS head packs do, so the cards draw from both sides.

`tests/test_miranda_v2.py` holds these on the shipped zip, and the digest against the
scene it names.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent            # the repository root: this file lives in tools/
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import determinism  # noqa: E402
import head_digest  # noqa: E402
import build_joy_head_mods as joy  # noqa: E402
import build_xps_head_mods as xps  # noqa: E402
import xps_head_plans as plans  # noqa: E402
import xps_import as xi  # noqa: E402
from dist_paths import dist_path  # noqa: E402

DIGEST = ROOT / "references/miranda_v2/head.json"
PACK = dist_path(ROOT, "Miranda_Custom_over_Hila_v2.zip")
PREFIX = "Miranda Custom over Hila v2"
#: the XPS plan whose atlas, card art and eye override this pack ships unchanged
PLAN = plans.MIRANDA_CUSTOM


def scene_parts(digest: head_digest.HeadDigest) -> tuple[dict, list[xi.SourcePart]]:
    """The digest's two materials as the parts `_pack_atoms` splits into the two atoms.

    Material 0 (`mtr_head`) is the opaque atom, material 1 (`mtr_hair`) the masked one;
    the split is by the digest's own `triangle_material`, not by UVs, so a card that
    overhangs the hair tile cannot land in the wrong atom.
    """
    parts: list[xi.SourcePart] = []
    for material, tile, cutout in ((0, "face", False), (1, "hair", True)):
        selected = np.where(digest.triangle_material == material)[0]
        if not len(selected):
            raise SystemExit(f"{DIGEST.relative_to(ROOT)}: no triangles in material {material}")
        triangles = digest.triangles[selected]
        used, inverse = np.unique(triangles.ravel(), return_inverse=True)
        parts.append(xi.SourcePart(
            mesh=f"digest material {material}",
            tile=tile,
            positions=digest.positions[used].astype(np.float64),
            normals=digest.normals[used].astype(np.float64),
            uvs=digest.uv[used].astype(np.float64),
            tris=inverse.reshape(-1, 3).astype(np.int32),
            cutout=cutout,
        ))
    mesh = {
        "verts": np.vstack([part.positions for part in parts]),
        "normals": np.vstack([part.normals for part in parts]),
        "uvs": np.vstack([part.uvs for part in parts]),
        "tris": np.vstack([part.tris + offset for part, offset in
                           zip(parts, np.cumsum([0] + [len(part.positions) for part in parts[:-1]]))]),
    }
    return mesh, parts


def build(out_path: Path = PACK) -> Path:
    determinism.enter(__file__)
    digest = head_digest.read(DIGEST)
    mesh, parts = scene_parts(digest)
    counts = digest.document["counts"]
    hair = digest.positions[digest.triangles[digest.triangle_material == 1].ravel()]
    print(f"{DIGEST.relative_to(ROOT)}: {counts['vertices']:,} vertices, "
          f"{counts['triangles']:,} triangles; head {counts['triangles_per_material']['0']:,}, "
          f"hair {counts['triangles_per_material']['1']:,}")
    print(f"  hair x {hair[:, 0].min():.2f}..{hair[:, 0].max():.2f} cm, "
          f"z {hair[:, 2].min():.2f}..{hair[:, 2].max():.2f} cm (the owner's drape, no collar squeeze)")

    # the atlas, its card art and the eye override are the accepted XPS pack's own inputs
    with PLAN.scene_object() as scene:
        _, images, _, _, _ = plans.build_parts(PLAN, scene)
        images = xps.dress_cards(images, PLAN.card_art, scenes={PLAN.archive: scene})
        packed, atom0, atom1 = xps._pack_atoms(PLAN, mesh, parts)
        head_df, head_nm = xps._head_textures(PLAN, images, scene=scene)

    icon = joy.make_character_icon_dds(xps._portrait(PLAN, atom0, atom1, images))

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
    mtr = xps.patch_hila_head_and_hair(
        (hila_root / "mtr_criminal_ecp_female.material_config").read_bytes())
    mtr_cc = xps.patch_hila_head_and_hair(
        (hila_root / "mtr_criminal_ecp_female_cc.material_config").read_bytes())

    files = {
        f"{PREFIX}/{joy.HILA_ICON_PATH}": icon,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}.model": model,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_menu.model": model,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}.object": obj,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_menu.object": menu_obj,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female.material_config": mtr,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config": mtr_cc,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_head_df.texture": head_df,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_head_nm.texture": head_nm,
    }
    joy.write_deterministic_zip(files, [out_path])
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true",
                        help="rebuild into a temp dir and compare with the tracked bytes, "
                             "writing nothing to dist/")
    args = parser.parse_args(argv)
    if not args.check:
        build()
        return 0
    if not PACK.is_file():
        raise SystemExit(f"{PACK.relative_to(ROOT)} is not there; run make -sC tools/pd2-las miranda_v2")
    before = PACK.read_bytes()
    # Build beside a throwaway copy of the name, never over PACK or its sidecar:
    # --check promises to write nothing into dist/.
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
