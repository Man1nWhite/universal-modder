# Miranda Blender head over Hila

## 2026-11-30 — separate head-only pack

Owner request: another Miranda head over Hila, using `references/characters/Miranda.blend`.
Output: `dist/Miranda/Miranda_Blend_over_Hila.zip`. Alternative to, not an update of,
`Miranda_Custom_over_Hila`. No body or voice replacement.

The scene identifies itself as written by Blender 5.1 (501.30); the scratch bpy 5.0.1
reader warns that it is newer. Extraction succeeds and a second extraction is byte-identical.
The scene has `g_head`, its armature and an unrelated Icosphere. Raw mesh coordinates
reach 354 cm; the evaluated armature places the head at z=148.068..189.285 cm.
Extract only that evaluated head: 39,672 triangles, two original material assignments,
world-space loop normals and unmodified UVs. No new backfaces or collar shaping.
Packed diffuse is matte RGBA (maximum alpha 20), packed normal is tangent-space RGB;
convert X to alpha, Y to green, red=255/blue=0 for Diesel DXT5nm. Preserve packed art.
Reuse Hila's native container/skeleton and existing procedural Spine2/Neck/Head weights,
renormalising after tiny-weight truncation. Collapse vanilla mask-on/off hair drawables.
Both menu/heist models and normal/CC material configs ship with an icon and install notes.

## Reproduce

- `make -sC tools/pd2-las miranda_blend` (or `python tools/tasks.py miranda_blend`).
- Derived mesh and PNGs are tracked so normal builds do not require Blender.
- Re-extract with a scratch bpy environment:
  `build/bpy-env/bin/python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_from_blend.py`.
  Append `--check` to compare instead of writing; the environment used bpy==5.0.1.
- The builder rejects a changed `.blend` until derived inputs are refreshed.
- Preview: `docs/renders/pd2-las/diagnostics/miranda-blend-portrait.png`, an offline CPU portrait of
  the extracted geometry and packed diffuse; not a screenshot or in-game proof.

## Validation and remaining work

51 focused tests pass (new pack, existing XPS packs, task registry and pack table).
Checks include source SHA256, evaluated bounds, triangle counts, global atom indices,
normal lengths, weight sums, checksum, and unchanged Hila body geometry.
Rebuilt existing XPS Miranda pack after sharing the Hila packaging helper: byte-identical.
Re-extraction `--check` passes. In-game appearance remains UNVERIFIED: check masks,
neck/collar motion, hair and lash cutouts, lighting and the portrait in PAYDAY 2.
Disable other Hila head/model/portrait replacements before installing this alternative.

Final suite after registering the new pack in the fresh-build/task inventories:
**1004 passed, 39 skipped**. Repeated pack builds produced the same SHA256
(recorded in the distribution sidecar). New builder/extractor/tests pass Ruff;
`git diff --check` is clean. No game launch or installation was performed.
