# Overview — All PAYDAY 2 Model Packages in `dist/`

| Sheet | Contents |
| --- | --- |
| [`all_renders_sheet.png`](all_renders_sheet.png) | Contact sheet of **every** tracked image under `docs/renders/` in path order — the generated sheets and the archived in-game captures together, captioned with their own paths. A derived index of the tree, not a render of a pack: it answers "what is in `docs/renders/` and is it stale" in one image. Regenerate only it with `.venv/bin/python tools/render_mod_previews.py --unified --only-all-renders` |

## Included Packages

1. `dist/Miranda/OfficeSuite_over_Bunny.zip` — Native `mod_overrides` outfit replacement over **Hop to It** (`player_styles.bunny`, `ccmt_acc_bunny`) across all 5 body variants + `ccmt_acc_fps_bunny_male.model` + BlackMarket icon, with bundled SuperBLT forearm companion (D85, `make -sC tools/pd2-las bunny`); the body it replaces the vanilla outfit with is the `OfficeSuite` body (5% slim DOAXVV Honoka Secret Report DAE, user's third suit & jewelry colourway, palms cut at the wrist line, D70/D75) that `build_honoko2_dae.py` writes to `build/honoko2/dist/` on demand — the LAS pack that used to ship that body was retired (D103).
2. `dist/Geralt/Geralt_Armor_over_Rust.zip` — a head-only Rust replacement (`g_head` only: face, eyes, teeth, hair, lashes, on one 2048² atlas) taken from the owner's XPS scene of Geralt's armoured set (`make -sC tools/pd2-las xps_heads`, D113).
3. `dist/Miranda/Miranda_over_Hila_v2.zip` — a head-only Hila replacement (`g_head` only: face, scalp, neck, long hair, lashes, eyes) from the owner's Blender hair sculpt (`references/characters/Miranda.blend`) with D118 eye/hair art and D125 skin-tone/collar fixes (`make -sC tools/pd2-las miranda_v2`, D124–D126; retired v1 `Miranda_Custom_over_Hila` lives on as the GLB intermediate).
   - `dist/Miranda/Miranda_over_Hila_v3.zip` — the same head and the same inputs with the supplied face normal (`references/textures/HMF_HED_PROMiranda_Face_Norm.png`, PR #113) on the face tile only (`make -sC tools/pd2-las miranda_v3`, D129); its sheet is [`miranda/model/over-hila-v3/`](../../miranda/model/over-hila-v3/README.md) and the relief comparison is [`miranda/texture/face-normal/`](../../miranda/texture/face-normal/README.md).
4. `dist/Arivus/Arivus_over_Hoxton_v2.zip` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu & Safe House models) built from the owner's re-sculpted Blender scene (`make -sC tools/pd2-las heads_v2`, D97/D101; the earlier v1 pack and GLB export were retired in D101).

Regenerate the tracked sheets with `.venv/bin/python tools/render_mod_previews.py` — it writes into `docs/renders/` directly, which is the only render destination (D110).
