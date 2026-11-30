# Miranda over Hila — v2 (from the Blender scene)

![Four-panel preview of Miranda_Custom_over_Hila_v2.zip: Portrait Front (0°), Collar & Head 3/4 (32°), Back Collar & Hair (180°) and the full heister rig (22°), plus the HUD icon](miranda_custom_over_hila_v2_sheet.png)

![Hair before and after: the shipped XPS pack's four views over the scene's four views at the same angles](miranda_custom_over_hila_v2_hair_before-after.png)

- **Pack:** `dist/Miranda/Miranda_Custom_over_Hila_v2.zip`
  (`make -sC tools/pd2-las miranda_v2`, `tools/build_miranda_v2_mod.py`) — a sibling of the
  shipped `Miranda_Custom_over_Hila`, which is untouched. Both are built from the same XPS plan
  and the same cart art; they differ in `g_head` and the HUD icon (D124).
- **Source:** `references/characters/Miranda.blend` (Blender 5.1) → tracked digest
  `references/miranda_v2/head.json` (`um-head-digest/1`, written by
  `tools/pd2-las/miranda_v2_from_blend.py`). The builder reads the digest, not the `.blend`, so
  the pack rebuilds without Blender and fails if the scene's sha256 has moved.
- **What the scene changes:** the hair, and only the hair. The opaque half of `g_head` is the
  shipped pack's atom 0, vertex for vertex; the scene's single-sided cards are lifted out of
  `break_hair_at_collar`'s collar crush — 90th-percentile radius `+4.1` cm at `z = 155` cm,
  `+3.1` at `160`, `+1.8` at `165`, `+0.5` at `170`, unchanged above `175` — and doubled, so the
  masked atom draws `40,352` triangles over `mtr_hair`'s `13,075` vertices.
- **Textures:** the scene's diffuse is byte-identical to the shipped `_head_df`; its normal map
  is green-up, so the builder runs `dds.pd2_normal_channels(..., invert_y=True)` — shipping the
  blend's own `_nm` would light the cards inside out.
- **Rendered by:** `.venv/bin/python tools/render_mod_previews.py --only-miranda-v2`
  (`render_miranda_v2_sheets`, `render_miranda_v2_hair_sheet`). Offline software preview, bind
  pose, vertex normals only and no cutout — the flush, fuzzy edge is the preview's, not the
  pack's alpha reference. Not in-game verification (`docs/pd2-las/HANDOFF.md`).
