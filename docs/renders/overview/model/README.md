# Overview — All PAYDAY 2 Model Packages in `dist/`

| Sheet | Contents |
| --- | --- |
| [`all_dist_mods_sheet.png`](all_dist_mods_sheet.png) | Side-by-side thumbnail grid of all 5 model packages in `dist/` — `Miranda_L4D2_LAS`, `OfficeSuite_over_Bunny`, `Geralt_over_Rust`, `Miranda_L4D2_over_Hila`, `Arivus_over_Hoxton_v2` (the two audio-only packs, `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` and `dist/Geralt/Geralt_VO_over_Rust.zip`, have no model sheets). The OfficeSuite body the bunny pack is built from has no cell of its own since its LAS pack was retired (D103) |

## Included Packages

1. `dist/Miranda_L4D2/Miranda_L4D2_LAS.zip` — Full-body LAS outfit (`Miranda_LAS`) + first-person arms (`fps_miranda.model`) from the Left 4 Dead 2 port (`make -sC tools/pd2-las build`).
2. `dist/Miranda/OfficeSuite_over_Bunny.zip` — Native `mod_overrides` outfit replacement over **Hop to It** (`player_styles.bunny`, `ccmt_acc_bunny`) across all 5 body variants + `ccmt_acc_fps_bunny_male.model` + BlackMarket icon, with bundled SuperBLT forearm companion (D85, `make -sC tools/pd2-las bunny`); the body it replaces the vanilla outfit with is the `OfficeSuite` body (5% slim DOAXVV Honoka Secret Report DAE, user's third suit & jewelry colourway, palms cut at the wrist line, D70/D75) that `build_honoko2_dae.py` writes to `build/honoko2/dist/` on demand — the LAS pack that used to ship that body was retired (D103).
3. `dist/Geralt/Geralt_over_Rust.zip` — Rust head/hair/beard replacement (`g_head` + `g_hair`) from Witcher 3 Geralt of Rivia (`make -sC tools/pd2-las heads`).
4. `dist/Miranda/Miranda_L4D2_over_Hila.zip` — Hila head, hair & 3D eyelash replacement (`g_head` + `g_hair_mask_off` + `g_hair_mask_on`) from the L4D2 port (`make -sC tools/pd2-las heads`).
5. `dist/Arivus/Arivus_over_Hoxton_v2.zip` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu & Safe House models) built from the owner's re-sculpted Blender scene (`make -sC tools/pd2-las heads_v2`, D97/D101; the earlier v1 pack and GLB export were retired in D101).

Regenerate into scratch `build/previews/` via `.venv/bin/python tools/render_mod_previews.py` or update `docs/renders/` via `.venv/bin/python tools/render_mod_previews.py --unified`.