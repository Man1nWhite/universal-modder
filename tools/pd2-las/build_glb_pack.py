#!/usr/bin/env python3
"""`Miranda_Custom_over_Hila_GLB`: the shipped XPS head as a glTF 2.0 interchange ``.glb``.

Why: ``Miranda_Custom_over_Hila.zip`` is a Diesel pack — a compiled ``.model``, its ``.texture``
buffers and a Lua hook — which only PAYDAY 2 reads. Anyone who wants the head in Blender,
three.js, a viewer or another engine needs the standard interchange form of the same mesh, and
the builder that produces the pack cannot give it to them. This pack is that form: it is built
from the tracked pack itself, so the geometry in the ``.glb`` is the geometry the game draws,
not a second export of the XPS scene that could drift from it (D119).

What it holds. One ``.glb``: ``g_head`` with its bind-pose skeleton (the pack's four Diesel
bones — ``Spine`` and the head/neck chain, flat, because a Diesel ``.model`` stores no bone
hierarchy), two materials on ``mtr_head`` / ``mtr_hair``, and both atlas tiles embedded as PNG
(so the file is self-contained). The conventions are ``model_to_glb.py``'s own and are measured
there, not restated here: y-up metres, ``v_gltf = 1 - v``, global atom indices, normal maps
rebuilt from DXT5nm, ``ALPHA_MASKED`` → ``alphaMode: MASK`` at the material's ``alpha_ref``.

Not a game pack: nothing here installs into ``mod_overrides`` and nothing re-colours the hair;
``runtime_verified`` stays false. The in-game record is the zip's own (``docs/pd2-las/HANDOFF.md``).

    .venv/bin/python tools/pd2-las/build_glb_pack.py     # -> dist/Miranda/Miranda_Custom_over_Hila_GLB.zip
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import determinism  # noqa: E402
import las_outfit_pack  # noqa: E402
import model_to_glb  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import write_checksum  # noqa: E402

#: the pack this one is exported from, and the drawable inside it
SOURCE_PACK = "Miranda_Custom_over_Hila.zip"
PACK_NAME = "Miranda_Custom_over_Hila_GLB.zip"
DRAWABLE = "g_head"
#: the pack holds the heist unit and its menu twin; the menu one differs only in its SkinBones
#: bone offset, so the heist copy is the one worth shipping.
MODEL = "npc_criminal_ecp_female.model"
GLB_STEM = "Miranda_Custom_over_Hila"
FOLDER = "Miranda Custom over Hila (GLB)"

README = """\
Miranda Lawson's XPS head over Hila — glTF 2.0 interchange
==========================================================

Miranda_Custom_over_Hila.glb is the head that dist/Miranda/Miranda_Custom_over_Hila.zip
puts over Hila's in PAYDAY 2, converted back out of that pack by
tools/pd2-las/model_to_glb.py (one drawable, g_head, with its bind-pose skeleton).
It is a viewer/interchange file, not a game mod: nothing here installs anywhere.

What is in the file
- One mesh, g_head: face, scalp, neck, long hair, lashes and eyes, welded as the game
  draws them.
- Two materials, mtr_head and mtr_hair. The hair and lashes are alpha-masked cards;
  the material keeps the pack's alphaMode MASK and alpha cutoff.
- Both atlas tiles embedded as PNG, so the .glb needs no sidecar files. They are 2048x2048.
- Four joints (the Diesel bones the head is weighted to) and skin weights, named Hips,
  Spine2, Neck and Head after the rig's own bones. A Diesel .model stores no bone parent
  section, so the rig is flat: the joints are children of one identity node named
  "skeleton", which glTF requires a skin to have, in bind pose. The root has no transform
  of its own, so each joint stands at its own height in metres and posing a bone pivots
  at that bone.

Conventions (measured in tools/pd2-las/model_to_glb.py, not assumed)
- glTF y-up metres, +Z toward the viewer; Diesel z-up centimetres.
- UV origin flipped (v = 1 - v), so the atlas is right-way-up.
- Normals and tangent frames from the pack; the normal map is rebuilt to tangent-space RGB
  from Diesel's DXT5nm.
- The hair card art is the D118 raven-black/matte composition that ships in the pack, and
  the eye tile is the owner's override — the .glb does not re-shade anything.

This is not proof of anything in game. Whether the pack was seen in game, and which bytes,
is recorded in docs/pd2-las/HANDOFF.md.
"""


def build() -> Path:
    """Export the tracked pack's head and write the deterministic zip plus its sidecar."""
    source = dist_path(ROOT, SOURCE_PACK)
    if not source.is_file():
        raise SystemExit(f"{source} is not built; run `make -sC tools/pd2-las xps_heads` first")

    with model_to_glb.Source(source) as src:
        matcfg = model_to_glb.read_material_configs(src)
        keys = model_to_glb.models_in(src, MODEL)
        if len(keys) != 1:
            raise SystemExit(f"{source}: expected one .model matching {MODEL!r}, found {keys}")
        unit = model_to_glb.read_unit(src, keys[0], matcfg)

        out = ROOT / "build" / "pd2-las" / "glb"
        out.mkdir(parents=True, exist_ok=True)
        glb = out / f"{GLB_STEM}.glb"
        report = model_to_glb.export_glb(
            src, unit, matcfg, glb,
            only={DRAWABLE}, skin=True, write_dds=False, write_png=False, all_textures=False,
        )
        if not report["meshes"]:
            raise SystemExit(f"{source}: {DRAWABLE} exported no geometry")
        if report["missing"]:
            raise SystemExit(f"{source}: textures missing from the pack: {report['missing']}")

    files = {
        f"{FOLDER}/README.txt": README.encode("utf-8"),
        f"{FOLDER}/{GLB_STEM}.glb": glb.read_bytes(),
    }
    raw = las_outfit_pack.zip_bytes((name, files[name]) for name in sorted(files))
    target = dist_path(ROOT, PACK_NAME)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    sha = write_checksum(target, root=ROOT)
    print(f"{PACK_NAME}: {report['meshes']} drawable, {report['materials']} materials, "
          f"{report['images']} embedded image(s), {report['joints']} joints "
          f"({report['skins']} skin)")
    print(f"Wrote {target} ({len(raw):,} bytes, sha256={sha[:16]}…)")
    return target


def main() -> int:
    determinism.enter(__file__)
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
