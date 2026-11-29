# Overview — All PAYDAY 2 Model Packages in `dist/`

| Sheet | Contents |
| --- | --- |
| [`all_dist_mods_sheet.png`](all_dist_mods_sheet.png) | Side-by-side thumbnail grid of all 6 model packages in `dist/` — `OfficeSuite_over_Bunny`, `Geralt_over_Rust`, `Miranda_L4D2_over_Hila`, `Arivus_over_Hoxton_v2`, and the two head-only XPS packs `Geralt_Armor_over_Rust` and `Miranda_Custom_over_Hila` (D111) (the two audio-only packs, `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` and `dist/Geralt/Geralt_VO_over_Rust.zip`, have no model sheets). Neither LAS outfit the repository used to ship has a cell any more: the OfficeSuite body the bunny pack is built from (pack retired, D103) and the L4D2 outfit the over-Hila head is baked from (D104) are build intermediates under `build/` |
| [`all_renders_sheet.png`](all_renders_sheet.png) | Contact sheet of **every** tracked image under `docs/renders/` in path order — the generated sheets and the archived in-game captures together, captioned with their own paths. A derived index of the tree, not a render of a pack: it answers "what is in `docs/renders/` and is it stale" in one image. Regenerate only it with `.venv/bin/python tools/render_mod_previews.py --unified --only-all-renders` |

## Included Packages

1. `dist/Miranda/OfficeSuite_over_Bunny.zip` — Native `mod_overrides` outfit replacement over **Hop to It** (`player_styles.bunny`, `ccmt_acc_bunny`) across all 5 body variants + `ccmt_acc_fps_bunny_male.model` + BlackMarket icon, with bundled SuperBLT forearm companion (D85, `make -sC tools/pd2-las bunny`); the body it replaces the vanilla outfit with is the `OfficeSuite` body (5% slim DOAXVV Honoka Secret Report DAE, user's third suit & jewelry colourway, palms cut at the wrist line, D70/D75) that `build_honoko2_dae.py` writes to `build/honoko2/dist/` on demand — the LAS pack that used to ship that body was retired (D103).
2. `dist/Geralt/Geralt_over_Rust.zip` — Rust head/hair/beard replacement (`g_head` + `g_hair`) from Witcher 3 Geralt of Rivia (`make -sC tools/pd2-las heads`).
3. `dist/Miranda/Miranda_L4D2_over_Hila.zip` — Hila head, hair & 3D eyelash replacement (`g_head` + `g_hair_mask_off` + `g_hair_mask_on`) from the L4D2 port (`make -sC tools/pd2-las heads`).
4. `dist/Geralt/Geralt_Armor_over_Rust.zip` — a head-only Rust replacement (`g_head` only: face, eyes, teeth, hair, lashes, on one 2048² atlas) taken from the owner's XPS scene of Geralt's armoured set (`make -sC tools/pd2-las xps_heads`, D111).
5. `dist/Miranda/Miranda_Custom_over_Hila.zip` — a head-only Hila replacement (`g_head` only: face, scalp, neck, long hair, lashes, eyes) taken from the owner's XPS scene of the custom outfit (`make -sC tools/pd2-las xps_heads`, D111).
6. `dist/Arivus/Arivus_over_Hoxton_v2.zip` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu & Safe House models) built from the owner's re-sculpted Blender scene (`make -sC tools/pd2-las heads_v2`, D97/D101; the earlier v1 pack and GLB export were retired in D101).

Regenerate the tracked sheets with `.venv/bin/python tools/render_mod_previews.py` — it writes into `docs/renders/` directly, which is the only render destination (D110).
