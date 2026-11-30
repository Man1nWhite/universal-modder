# Miranda Blender head — extracted build inputs

Source: [`../characters/Miranda.blend`](../characters/Miranda.blend), supplied by the owner.
This is a separate head-only replacement from the XPS `Miranda_Custom_over_Hila` pack.

- `head.json.gz`: evaluated `g_head` world-space positions in Diesel centimetres,
  loop normals, unchanged UVs, triangulated opaque/masked material atoms, and source
  skin weights. Includes the source scene SHA-256; the builder refuses stale inputs.
- `head_df.png`, `head_nm.png`: exact packed image bytes from the scene. Normal pixels
  are already PD2 DXT5nm channels; do not swizzle or invert them a second time.
- Palette: `bone_10118`, `bone_10121`, `bone_10122`, `bone_10123` maps to Hila's
  `Hips`, `Spine2`, `Neck`, `Head` palette entries 0–3. Keep at most three nonzero weights.

## Re-extract after editing the scene

Install `bpy==5.0.1` in a separate scratch environment, not the build `.venv`:

```sh
python3 -m venv build/bpy-env
build/bpy-env/bin/pip install bpy==5.0.1
build/bpy-env/bin/python tools/bootstrap_bpy.py -- tools/pd2-las/miranda_from_blend.py
```

The scene reports Blender 5.1 and bpy 5.0.1 emits a newer-file warning; this is the
same forward-reading approach used for the original Arivus scene. Extracted mesh:
23,350 source vertices, 19,496 opaque + 20,176 masked triangles. The evaluated
bounds are approximately X −17.30…16.70, Y −11.58…20.27, Z 148.07…189.29 cm.
Raw mesh coordinates are **not** the evaluated pose. The unrelated Icosphere is excluded.

## Build / install

```sh
make -sC tools/pd2-las miranda_blend
# or: python tools/tasks.py miranda_blend
```

Output: `dist/Miranda/Miranda_Blend_over_Hila.zip` plus checksum.
Extract **Miranda Blend over Hila** into `PAYDAY 2/assets/mod_overrides/`.
Disable other Hila head/model replacements (especially **Miranda Custom over Hila**).
No LAS required. Body, outfits, first-person arms and voice remain vanilla; a separate
voice mod can be used. Remove the folder to uninstall.

Offline tests validate topology, normalized skinning, source digest, texture dimensions
and mipmaps, matching menu/heist models, and untouched body geometry and skeleton.
In-game mask fit, animation and outfit clearance remain **unverified**.
