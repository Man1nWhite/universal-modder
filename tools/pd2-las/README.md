# pd2-las — outfits and head packs for PAYDAY 2

Builds PAYDAY 2 mod_overrides packages as Diesel `.model`/`.texture`/`.material_config`,
Wwise `.stream`, and BeardLib `<Sounds>` Ogg Vorbis (plus the `model_to_glb.py` glTF 2.0 exporter).
Retired L4D2/Skyrim/Geralt-v2/GLB builders and dead diagnostics were pruned (D115, D120, D127); what
remains builds and verifies the tracked packs below.
After unpacking the inputs, every builder runs in Python; no Source compile step, Blender, or running game is needed.

| Tracked pack (`dist/<group>/<name>.zip`) | Source archive | Builder | `make` target |
| --- | --- | --- | --- |
| `Geralt_Armor_over_Rust` — **head-only** replacement from the owner's XPS scene (D113): Geralt's armoured head over Rust's `g_head`, repacked into a 2048² atlas (`Miranda_Custom_over_Hila` was retired in D126 and its `.glb` pack in D127) | `references/characters/Geralt armor set.zip` | `tools/build_xps_head_mods.py` | `xps_heads` |
| `Miranda_over_Hila_v2` — **head-only** Hila replacement from the owner's Blender scene (`Miranda.blend`, D124–D126): keeps `mat0` (`mtr_head`, skin-matched to `OfficeSuite_over_Bunny`) and the D118 atlases while re-sculpting `mat1` (`mtr_hair`) outward/backward so the long hair drapes outside Hila's collar and shoulders | `references/characters/Miranda.blend` → `references/miranda_v2/head_v2.json`, plus D118 XPS/eye textures and `references/honoka/L_3.dds` | `tools/build_miranda_v2_mod.py` | `miranda_v2` |
| `Miranda_over_Hila_v3` — v2's head geometry, skin-matched diffuse and neck fixes with the owner's `HMF_HED_PROMiranda_Face_Norm.png` face-normal tile (D137) | v2's tracked inputs plus `references/textures/HMF_HED_PROMiranda_Face_Norm.png` | `tools/build_miranda_v3_mod.py` | `miranda_v3` |
| `OfficeSuite_over_Bunny` — replaces the vanilla **Hop to It** outfit with the OfficeSuite body and FPS arms (D85; builds the intermediate body into `build/honoko2/dist/`, D103; the FPS arms are cut at the `Arm` joints and bound to the arm chains alone, as vanilla's are, D134) | `references/honoka/Honoka_DOAXVV_Secret_Reportout.dae` + `references/templates/ccmt_acc_bunny.7z` | `build_bunny_body_mod.py` | `bunny` |
| `Miranda_Lawson_VO_over_Hila_Stream` — id-keyed Wwise IMA ADPCM `.stream` files named after Hila's voice-line ids in `soundbanks/streamed/{regular_vox,robbers_mission_gen}/`, plus an optional BeardLib `<Sounds prefix="rb21">` Ogg fallback for Wwise Vorbis IDs (install contract in `voice_lines_vox/REFERENCE.md`) | `references/voice/LAWSON VOICE (PAYDAY 2).7z`, `references/voice/Mira 2026.12.05.7z.001`, `references/voice/Mira 20261205 2.7z`, `references/voice/Mira 20261205 3.7z`, `references/voice/Mira 2026-12-10.7z` (the 866-ME2-ogg provenance archive was deleted; 0 active ME2 OGGs were shipped) | `tools/build_vo_mod.py --mod hila` over `wwise_ima.py` | `voices_stream` |
| `Arivus_over_Hoxton_v2` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu and Safe House models) from the owner's Blender scene with D79 neck skirt, legacy `0xFFFFFFFF` geometry channels, shared `matgroup` preservation and `1.17x` rig rescale (D97, D101, D102) | `references/templates/Arivus Head BLEND.7z` → `references/arivus_v2/head_v2.json` | `tools/build_arivus_v2_mod.py` over `build_joy_head_mods.py` | `heads_v2` |
| `Arivus_VO_over_Old_Hoxton` — Russian Arivus Ogg Vorbis takes over Old Hoxton (`prefix="rb5"`) via BeardLib `<Sounds>` + XAudio lifecycle fix | Arivus ZIP and both December 12 archives in `references/voice/` + `voice_lines_vox/big_table_hoxton.csv` | `tools/build_vo_mod.py --mod arivus` | `voices_arivus` |
| `Geralt_VO_over_Rust` — 196 Russian v2 takes as mono 44.1 kHz Ogg Vorbis over Rust (`prefix="rb16"`) via BeardLib `<Sounds>` plus `beardlib_sound_fix.lua` so XAudio buffers survive `Setup:unload_packages` into heists (D99) | `references/voice/Geralt-Over-Rust VO v2.zip` + `voice_lines_vox/big_table_rust.csv` (D151: the ledger carries every take) | `tools/build_vo_mod.py --mod geralt` | `voices_geralt` |
| `Head_Menu_Icons` — the owner-edited blackmarket character-menu icons of the three head packs (`Arivus_over_Hoxton_v2`, `Miranda_over_Hila_v3`, `Geralt_Armor_over_Rust`) unpacked as standalone 128x128 `.dds` files (D140): a resource bundle, not a mod, so it installs nothing itself — and since D141 the three packs install these same bytes in-game | `references/textures/Head_Menu_Icons_Edited.zip` (the owner's edits, PR #148) | `tools/build_head_menu_icons.py` | `head_icons` |

See `docs/pd2-las/HANDOFF.md` for in-game evidence.
## Status

Authoritative: `python3 tools/pd2-las/status.py` — read-only, no venv needed, one JSON object: the environment, every tracked pack (size, sha256, `make` target, whether the zip `is` what git tracks), the next command.
## Commands

The toolkit requires Python 3.11+ everywhere (the CLI floor and CI).
From the repo root, `make -sC tools/pd2-las` with no target lists them.

```sh
make -sC tools/pd2-las env      # fresh clone or restarted sandbox: missing tracked files, pinned .venv; ends with status
make -sC tools/pd2-las status   # the JSON above; when something is missing, its "hint" is the command to run
make -sC tools/pd2-las bunny    # or heads_v2 | xps_heads | miranda_v2 | miranda_v3 | voices_stream | voices_arivus | voices_geralt | head_icons | all
make -sC tools/pd2-las fresh    # every tracked pack built again in a copy, each zip against its sha256, no tolerance
make -sC tools/pd2-las test     # the whole suite, offline
make -sC tools/pd2-las green    # everything the test workflow checks, test and fresh included, one line each
```

- `make -n <target>` prints what a target runs. Without `-s`, make wraps the JSON in "Entering directory" lines.
- Windows: `env` is a bash script; create the venv with `py -3.11 -m venv .venv`, install `pip install -c tools/pd2-las/pins.txt`, then use the same calls under git-bash/MSYS, which finds `.venv/Scripts/python.exe`.
- A build **overwrites the tracked zips** in `dist/`, so only `"is": "tracked"` (the zip is what git holds) proves a rebuild; the builder's output is in `build/pd2-las/<target>.log`. In the pinned environment an unchanged tree reproduces the zips on any x86-64 Linux machine: every builder uses the declared `determinism.py` code path. `fresh` verifies original checksums before building in a copy; `check --builders NAME` limits what it rebuilds.
- **Done means:** `green` passes and `status` shows `changed` only for the packs you meant to change.
## File map

| Path (tools/pd2-las/) | Role |
| --- | --- |
| `build_models.py` | 2B template loader, mesh retargeting (`retarget_maps`), `transfer_group`, `assemble_model`, and `audit_model` library shared by `build_honoko2_dae.py` and the test suite |
| `build_honoko2_dae.py`, `build_bunny_body_mod.py`, `hila_texture_atlas.py`, `tmc_las.py`, `tmc.py`, `tmc_export.py`, `tmc_skeleton_map.json`, `wrist_compare.py` | `OfficeSuite` intermediate body built from the Collada `.dae` with TMC skinning, the `OfficeSuite_over_Bunny` native outfit replacement and 6-tile BC3 atlas packer, TMC decoder + glTF exporter, MOT → PD2 bone map, and D75 wrist junction comparison |
| `packs.py`, `dist_paths.py`, `las_outfit_pack.py` | **the one pack table** (name → `dist/` folder, make target, builder); the path map derived from it; shared registration, hook, localization, unit/object XML, deterministic zip, and glove adapter |
| `xps.py`, `xps_import.py`, `xps_head_atlas.py`, `xps_head_plans.py` | the XPS head packs: reader, mapper into Diesel centimetres (UV repeats folded into an atlas, winding), tile table, head plans |
| `model_to_glb.py`, `arivus_v2_from_blend.py`, `resave_arivus_blend.py`, `miranda_v2_from_blend.py` | Diesel `.model` → glTF + DDS exporter, plus the `bpy` helpers for the owners' Arivus v2 and Miranda v2 `.blend` scenes |
| `diesel_model.py`, `wwise_ima.py`, `dds_encode.py` | Diesel `.model` codec, Wwise IMA ADPCM `.stream` codec, and BC3/DXT5 encoder |
| `vpk.py`, `source_model.py`, `vtf.py`, `gma.py`, `smd.py`, `inspect_gma.py`, `inspect_textures.py` | Source-engine readers (VPK, MDL 44–49 + VVD + VTX, VTF, GMA), SMD exporter, and GMod/Source addon geometry & texture inspectors |
| `segment_fit.py`, `preview.py`, `preview_textured.py` | mesh-vs-skeleton fit measurements and flat/textured software rasterisers; `skeleton_map.json` / `las_target_skeleton.json` hold the Source → PD2 bone map and PD2 rig |
| `Makefile`, `status.py`, `recover_env.sh`, `extract_2b.py`, `pins.txt` | the commands above, the state of the distribution packs, environment (`env` runs `recover_env.sh`), the 2B templates check (`references/templates/2b/`, D117), and the pinned Pillow/NumPy versions |
| `pack_checksum.py`, `archive_cache.py` | the sha256 sidecars of tracked and scratch packs (`python tools/pd2-las/pack_checksum.py`), and content-hashed extraction caches under `build/` |
| `determinism.py`, `tangents.py`, `fresh.py`, `trace_run.py` | CPU-independent code path and rounding margin, deterministic tangent frames from stored values, clean-copy rebuild verification (`fresh`), and builder checkpoint tracing |

## Do not

- Do not copy the 2B pack's defects (an unregistered `ss.model`, empty
  `cooked_physics` files, `Hooks` in `main.xml` where the folder is hooks/).
- Do not apply tools/pd2-port's vertex-normal winding repair here: these
  meshes are welded, and the hole test is `build_models.orientation_breaks`.
- Do not judge by eye how a mesh sits on the skeleton: `segment_fit.py`
  measures it.
- Do not retry the approaches under "Dead ends" in `docs/pd2-las/HANDOFF.md`.
- Do not revive the speculative whole-heister retarget (`docs/audits/2026-10-18-route-change-audit.md`).
- Do not silence a failing test with a skip or an `xfail`: both are budgeted
  by `tools/pd2-port/check_skip_budget.py`.
- Do not cut a computed value off with `astype(np.uint8)`, and do not decide on a number that is zero up to
  rounding: `determinism.floor8`, `rounded` and `above` stop the build at a boundary; a tie needs a rule (D26).
- Do not put dates or measurements in this file (`HANDOFF.md`, `MODLOG.md`, the packs' `BUILD_INFO.json`),
  nor a size, a hash or a test count in any document: `status` and `green` print them.
- Do not write commands, invariants or open work anywhere else: `AGENTS.md`
  and `HANDOFF.md` point here, and a test keeps them from growing their own.

## Next

1. In-game checks (`docs/pd2-las/in-game-checklist.md`) still need a human with PAYDAY 2: the jewelry swap,
   the OfficeSuite palm cut and its first-person arms after D134, `Arivus_over_Hoxton_v2`'s rescaled envelope, `Miranda_over_Hila_v2`/`Miranda_over_Hila_v3`'s draped hair and face normal, `Miranda_Lawson_VO_over_Hila_Stream`'s D138/D139 expansion,
   and `Geralt_VO_over_Rust`. The XPS head (`Geralt_Armor_over_Rust`) and `Miranda_over_Hila_v2` were accepted in game (D119, D126); a rebuild of any pack reopens its checklist.

## Further reading

- The sibling pipelines (tools/pd2-port/, `tools/build_joy_head_mods.py`): [`tools/README.md`](../README.md)
- Why it is built this way: `docs/pd2-las/DECISIONS.md`; dated audits: docs/audits/; renders: `docs/renders/README.md`
- The tracked bytes, what was seen in game and when, dead ends: `docs/pd2-las/HANDOFF.md`
- LAS runtime contract and gotchas: `knowledge/games/payday-2/las-armor-skin-outfit.md`
- Retarget and matrix conventions: the `build_models.py` docstring, `retarget_maps`
