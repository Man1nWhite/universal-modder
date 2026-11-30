# Source and Reference Archives

Character archives, reference PAYDAY 2 mods, voice packs and community sheets the build pipelines
read. Source archives and extracted inputs are grouped by what reads them; this index records their
provenance and build outputs. Packaged downloads are grouped under `dist/`, and previews with their
source provenance are in the [render index](../docs/renders/README.md).

| Folder | Files | Size | What it is |
|---|---|---|---|
| `characters/` | 2 | 19 MB | the XPS sources of the two head-only packs (D113) |
| `templates/` | 8 | 55 MB | the 2B rig donor models, vanilla PD2 unit templates, the Arivus `.blend`, and the Honoka Outfit-109 TMC archive |
| `textures/` | 3 | 4.1 MB | supplied head/eye texture overrides (`old_hoxton_head_df.dds`, `Miranda_Eyes_Diff.zip`) and the 128-byte character icon header |
| `honoka/` | 15 | 13 MB | the DOAXVV Collada export and the 14 DDS garment/override textures `build_honoko2_dae.py` reads |
| `voice/` | 4 | 37 MB | the packs the two VO routes copy containers, tables and clips from |
| `sheets/` | 7 | 2.4 MB | the community voice-line sheets, held as the full exports |
| `arivus_v2/` | 1 | 1.0 MB | the owner's v2 Arivus head, re-sculpted from the Blender scene |

This directory is a provenance shelf as much as an input shelf. `miranda_blend/` is a generated
extraction of the supplied Blender scene (see its README); the other inputs are supplied sources, and every pack in `dist/` is rebuilt from it, so a file that leaves the tree leaves the
record. The audit that sorted it — what is read, what was removed on 2026-11-26 and why, and what a
move costs — is `docs/audits/2026-11-26-references-inventory.md`. Later sweeps removed the retired
routes' inputs (the L4D2 outfit, the Geralt port and its v2 NIF, the deleted packs' beard/eye textures,
the `2b.rar` archive [D92/D117], the glasses prop set, and the retired ARIVUS/Marine voice packs); the
seven tracked packs and their builders keep exactly what follows.

## Additional Blender head

[`characters/Miranda.blend`](characters/Miranda.blend) is the owner-supplied scene for the separate
`Miranda_Blend_over_Hila` head-only pack. [`miranda_blend/README.md`](miranda_blend/README.md) records
the extracted inputs, extraction/build commands, installation and verification limits.

## `characters/` — original XPS sources

| Archive | Source Format | Consumed By | Outputs in `dist/` |
|---|---|---|---|
| `Geralt armor set.zip` | The XPS Geralt armour set: source meshes/textures the head is cut from | `tools/build_xps_head_mods.py` (`xps_heads`) | `dist/Geralt/Geralt_Armor_over_Rust.zip` |
| `Miranda Lawson Custom Outfit.zip` | The XPS Miranda Lawson custom outfit: source meshes/textures the head is cut from | `tools/build_xps_head_mods.py` (`xps_heads`) | `dist/Miranda/Miranda_Custom_over_Hila.zip` |

## `templates/` — 55 MB

| Archive | Purpose | Consumed By |
|---|---|---|
| `2b/2b.model`, `2b/fps_2b.model` | Tracked third-person and first-person Diesel `.model` skeleton/container donors extracted from the 2B LAS reference (restored in D117; `2b.rar` itself stays deleted) | `tools/pd2-las/extract_2b.py`, `tools/pd2-las/build_models.py`, `tools/pd2-las/build_honoko2_dae.py` -> `dist/Miranda/OfficeSuite_over_Bunny.zip` |
| `Outfit for Honoka-109-1-1-1628020933.zip` | Original DOAXVV "Secret Report" TMC/TMCL skinning archive (`Honoka_DOAXVV_Secret_Report.tmc`), restored in D117 | `tools/pd2-las/build_honoko2_dae.py` (`SOURCE_ZIP`) -> `dist/Miranda/OfficeSuite_over_Bunny.zip` |
| `Heister - FPS Gloves in TPS 2.zip` | Reference heister third-person & Safe House `.model` templates (`npc_criminal_female_1.model`, `npc_criminal_bonnie.model`, `npc_criminal_sydney.model`, `npc_criminal_female_chill.model`, `npc_criminal_bonnie_chill.model`, plus the Joy, Wild and Max units) | `tools/build_xps_head_mods.py` (`xps_heads`) |
| `npc_criminals_ecp_female.7z` | Reference Hila `mod_overrides` unit (H3H3 collaboration heister, DLC folder `ecp`): `npc_criminal_ecp_female.model` / `_menu.model`, both `.object` files and `mtr_criminal_ecp_female[_cc].material_config`; her hair is `g_hair_mask_off` / `g_hair_mask_on` and her head `g_head` carries two atoms | `tools/build_joy_head_mods.py` (`ensure_hila_extracted`), called by `tools/build_xps_head_mods.py` |
| `npc_criminals_suit_1.7z` | Vanilla Old Hoxton shared-suit unit folder (user game extract 2026-11-24, DieselBundleViewer): cooked DODB `npc_criminals_suit_1.model`, `npc_criminals_suit_menu_1.model` (byte-identical), `.object`s, `mtr_old_hoxton[_cc].material_config`, per-heister `.unit`s | `tools/build_joy_head_mods.py` (`build_arivus_hoxton_mod`) -> `dist/Arivus/Arivus_over_Hoxton_v2.zip` |
| `Arivus Head BLEND.7z` | Owner's Blender 4.2 scene (`Arivus Head GLB/Untitled.blend`) re-sculpting the Arivus crown and back of skull, bundled with the archived v1 GLB/DDS baseline (`Arivus Head GLB/arivus_head_over_old_hoxton.glb`) | `tools/pd2-las/arivus_v2_from_blend.py` -> `references/arivus_v2/head_v2.json` -> `tools/build_arivus_v2_mod.py` -> `dist/Arivus/Arivus_over_Hoxton_v2.zip`; `tests/test_arivus_v2.py` |
| `ccmt_acc_bunny.7z` | Vanilla **Hop to It** (`player_styles.bunny`) outfit folder (`units/pd2_dlc_ccmt/characters/ccmt_acc_bunny/`): the five third-person body `.model`/`.object`/`.unit` variants (`female_average`, `female_fat`, `male_average`, `male_big`, `male_fat`), first-person `ccmt_acc_fps_bunny_male`, `shared_materials/ccmt_acc_bunny[_fps].material_config`, outfit `.dds` textures and `bunny.dds` menu icon | `tools/pd2-las/build_bunny_body_mod.py` -> `dist/Miranda/OfficeSuite_over_Bunny.zip` (D85) |

## `textures/` — 4.2 MB

| File | Purpose | Consumed By |
|---|---|---|
| `Miranda_Eyes_Diff.zip` | User-supplied 256×256 RGB PNG (`Miranda_Eyes_Diff.png`, PR #101) overriding `HMF_HED_PROMiranda_Eye_Diff.png` on `24_MirandaEyes` UVs: crisp blue iris detail and upper-left catchlights (3,622 modified texels inside `x: 97..158, y: 87..170`) | `tools/pd2-las/xps_head_plans.py` (`MIRANDA_CUSTOM.texture_overrides`) -> `tools/build_xps_head_mods.py` -> `dist/Miranda/Miranda_Custom_over_Hila.zip` (D118) |
| `old_hoxton_head_df.dds` | The user's supplied 2048×2048 DXT5 edit of the Arivus head/hair atlas (not vanilla Hoxton UVs), and the current build input. The 2026-11-28 upload supersedes the `old_hoxton_head_df(1).dds` retouch: 73,493 texels (1.75%) repainted inside one face box, softer and warmer skin with lighter brows, every other texel and the whole alpha cutout untouched. The name is older than the file — the *first* edit once carried it and was removed on 2026-11-26 — so trust the sha256 (`c1397b75…`), not the name. | `tools/build_joy_head_mods.py` (`build_arivus_hoxton_mod`): preserves the supplied base-level BC3 blocks and builds cutout-aware mips for `dist/Arivus/Arivus_over_Hoxton_v2.zip` |
| `icon_header_128x128_bgra8.dds` | A 128-byte DDS header, no pixels: the header the earlier reference Joy icon carried, which every head pack's 128x128 character icon is written under (extracted once from `Ada Wong over Joy.7z` on 2026-11-27, D91; the archive and one-off extractor are gone, D120) | `tools/build_joy_head_mods.py` (`ICON_HEADER`); `tools/build_xps_head_mods.py` |

## `honoka/` — 13 MB

| `honoka/` | Unpacked Honoka sources read by `build_honoko2_dae.py`: the Collada export `Honoka_DOAXVV_Secret_Reportout.dae`, the 12 garment diffuse/normal DDS maps in `MAT_TEXTURE_SOURCES`, and the user's alternate diffuses `Tex_07(L_7)3.dds` and `Tex_23(L_23)2.dds` (unused `L_*.dds` maps and the standalone `.rigged.glb` preview export were trimmed in D120) | `tools/pd2-las/build_honoko2_dae.py`; findings in `docs/pd2-las/honoka-tmc-format.md` |

| File | Size | What it is |
|---|---|---|
| `Honoka_DOAXVV_Secret_Reportout.dae` | 3,623 KB | the Collada export `build_honoko2_dae.py` reads: the costume's meshes plus the collar-clip and hand-cut edits the OfficeSuite body is built from |
| `L_3.dds`, `L_4.dds`, `L_7.dds`, `L_8.dds`, `L_14.dds`, `L_15.dds`, `L_17.dds`, `L_18.dds`, `L_20.dds`, `L_21.dds`, `L_23.dds`, `L_24.dds` (12 files) | 7.49 MB | the diffuse/normal pairs `build_honoko2_dae.MAT_TEXTURE_SOURCES` reads for the body, suit, panties, bra, shoes and jewelry slots |
| `Tex_07(L_7)3.dds` | 1,024 KB | the user's suit diffuse override: black jacket over a light shirt (D44/D45), same UVs as `L_7` |
| `Tex_23(L_23)2.dds` | 256 KB | the user's jewellery diffuse override, updated 2026-11-18 (D50) |

## `voice/` — 37 MB

| Archive | What it is | Consumed By |
|---|---|---|
| `Tokoyami Hila.7z` | Reference **voice pack** ("Tokoyami Towa Voice for Hila"): `main.xml` with one `<Hooks>` node, `hooks/localization.lua` renaming Hila, 1,089 `.stream` files under `soundbanks/streamed/regular_vox/` (887) and `robbers_mission_gen/` (202), two DDS-wrapped `ecp_female.texture` icons. 1,062 are Wwise IMA ADPCM RIFF (mono/stereo, 44.1/22.05 kHz), 27 are Wwise Vorbis (`fmt` tag `0xFFFF`) | The only working example of the id-keyed `.stream` route: `tools/build_hila_stream_mod.py` and `tools/pd2-las/wwise_ima.py` reproduce its container and block layout, and `voice_lines_vox/miranda_lawson/hila_vorbis_ids.csv` records the 27 ids it keeps as Vorbis. Dissected in the `format` tab of `voice_lines_vox/vo_master.xlsx`. Nothing is copied out of it into `dist/` |
| `Голос Лоусон.7z` | Miranda Lawson's own barks as ~870 whole-line oggs, the clips every Miranda VO route cuts from | `tools/hila_voice_clips.py` (the clip/segmenter) and `tools/build_hila_stream_mod.py`; the audio of `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` |
| `LAWSON VOICE (PAYDAY 2).7z` | Purpose-authored Miranda takes for the slots the real barks do not cover (the ones below the fit floor) | `tools/hila_voice_clips.py` (`MIRA_ARCHIVE`), `tools/build_hila_stream_mod.py` |
| `GERALT VOICE (PAYDAY 2).zip` | Geralt's barks (names read as cp866) for the 29 slots the set covers | `tools/build_geralt_vo_mod.py` -> `dist/Geralt/Geralt_VO_over_Rust.zip` |

## `sheets/` — 2.4 MB

The community voice-line sheets, downloaded rather than paged through (the API only serves them a
page at a time), and imported in full on 2026-11-26 (D81): `voice_lines_vox/sheets/` holds the
normalized tables and `voice_lines_vox/sheets/COVERAGE.md` says what each tab declares against what
it holds. `make -sC tools/pd2-las voices_sheets SHEET="references/sheets/<file>.csv" TAB=<tab>`
imports one again. The exports are inputs, not leftovers: they are what makes the import reproducible
offline.

| File | What it is |
|---|---|
| `PAYDAY 2 Sound files - regular_vox.csv` | `File → Download → CSV` of the community sheet's `regular_vox` tab, status preamble intact: 20,343 rows declared — 20,293 complete, 50 partial, 32 marked `(?)`; the export holds 20,404, because the block is older than the rows. Imported to 20,403 ids |
| `PAYDAY 2 Sound files - robbers_mission_gen.csv` | the same export of the `robbers_mission_gen` tab: 4,220 declared — 1,720 complete, 93 partial, 2,407 incomplete, 14 `(?)`; the export holds 5,499, measured from the tracked file: 1,811 rows carry a `who` (1,720 also carry a line), 2 carry a line and no speaker, 3,686 neither. The tab that names Rust lines by id, in a third bank |
| `PAYDAY 2 Sound files - char_sydney.csv` | the same export of the `char_sydney` tab: 1,037 rows, all complete, every one Sydney — the one dedicated bank that is written up in full |
| `Payday 2 Voiceline IDs - Heister Voice IDs.csv` | the community callout sheet (`g01`–`g92`, `p01`–`p28`, `v04`/`v08`/`v23`/`v32`, the drill and pager lines) that the `heister_callouts` tab of `voice_lines_vox/vo_master.xlsx` now carries |
| `Syndey Voicelines.docx` | a Word export of the Sydney sheet with **two tables**: the first (`char_sydney`, 1,077 distinct ids against the CSV tab's 1,037 — a fuller sheet) and the second (Sydney's `robbers_mission_gen` chatter, 224 ids). The char_sydney tab uses the first; the second is folded into the robbers_mission_gen tab of the VO workbook (D88) |
| `Syndey Voicelines.pdf` | the same document printed to 68 pages — the printed id set is both .docx tables together (1,301) — kept because a VO mod may need the printed table |
| `Bodhi Voicelines.zip` | one `Bodhi Voicelines.xlsx`: the only Bodhi data in the repository |

## Notes on specific inputs

**Game input (Old Hoxton / Arivus head pack):** `dist/Arivus/Arivus_over_Hoxton_v2.zip` replaces the
`g_head_old_hoxton` drawable of the **shared suit model**, built from `templates/npc_criminals_suit_1.7z` — the
vanilla `units/payday2/characters/npc_criminals_suit_1/` folder (`npc_criminals_suit_1.model` = cooked
DODB container, `npc_criminals_suit_menu_1.model` (byte-identical to the heist one), the `.object`s and
`mtr_old_hoxton[_cc].material_config`), user-extracted from `assets/bundle_db_blb` with DieselBundleViewer
and supplied on 2026-11-24. `tools/pd2-las/diesel_model.py` reads DODB containers and cooked geometry
channels (packed UByte4N normals/UV directions, Half2 UVs); every `GEOMETRY` section in the patched models
is re-encoded to the legacy container layout (`0xFFFFFFFF`, D101).

**Removed source inputs:** the Skyrim source archives `1.zip` through `5.zip` were deleted from the
repository on 2026-11-04, after the Skyrim outfit port was cancelled, and the tools that read them on
2026-11-13 (`docs/pd2-las/DECISIONS.md`, D33). Do not fetch or republish the archives unless the user
explicitly reopens the work. On 2026-11-26 the same sweep removed four files that nothing read —
`Honoka/location` (a `Location$` shell artifact), a duplicate of `voice_lines_vox/hila_regular_vox.csv`,
the superseded first Arivus atlas under the `old_hoxton_head_df.dds` name (in git history; the
2026-11-28 upload reuses that path for different bytes) and the retired `Honoko4` suit diffuse
`Tex_07(L_7) 2.dds` — and moved everything else into the six folders above. On 2026-11-28, the retired
Arivus v1 ped archive (`characters/1581859199_135363.rar`) was removed along with the v1 pack and GLB
export (`docs/pd2-las/DECISIONS.md`, D101). On 2026-11-29 the retired routes' inputs were removed with
their packs: the L4D2 outfit archive, the Mass Effect 2 romance archive, the Witcher 3 Geralt port and
its v2 No Beard NIF, the tracked Glasses and EYE_Diff textures, the beard/head DDS pairs, the 2B LAS
reference (D92), the Outfit-109 zip, the ARIVUS/Marine Rust voice packs and the head packs' inputs the
XPS scenes replaced. Git history keeps them all.

