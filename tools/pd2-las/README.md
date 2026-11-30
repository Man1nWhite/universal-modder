# pd2-las — outfits and head packs for PAYDAY 2

Builds PAYDAY 2 mod_overrides and LAS packages as Diesel `.model`/`.texture`/`.material_config`.
The retired routes (the L4D2 LAS outfit, the L4D2 and v2 Geralt head packs, the 2B LAS reference)
were removed with the LAS line; what remains builds and ships the tracked packs below. After unpacking
the inputs the builders run in Python; no Source compile step, Blender, or running game is needed.

| Tracked pack (`dist/<character>/<name>.zip`) | Source archive | Builder | `make` target |
| --- | --- | --- | --- |
| `Geralt_Armor_over_Rust`, `Miranda_Custom_over_Hila` — **head-only** replacements from the owners' XPS scenes (D113): Geralt's armoured head (face, eyes, teeth, lashes, both hair meshes) over Rust's `g_head`, the custom outfit's head (face, scalp, neck, hair, lashes, eyes) over Hila's. The eye pair is placed on the targets' own landmarks; each scene is repacked into one 2048² atlas. No body, no FPS arms | `references/characters/Geralt armor set.zip`, `references/characters/Miranda Lawson Custom Outfit.zip` (`.xps` + textures) | `tools/build_xps_head_mods.py` | `xps_heads` |
| `Miranda_Custom_over_Hila_GLB` — the same head as a **glTF 2.0 interchange** `.glb`: one `g_head` mesh with its four-joint bind-pose skin and both atlas tiles embedded, built from the tracked head pack so the geometry is the game's, for readers the game does not serve (Blender, three.js, a viewer). Not installable, no game-side check (D119); needs `xps_heads` built first | `dist/Miranda/Miranda_Custom_over_Hila.zip` (the built pack is the source) | `tools/pd2-las/build_glb_pack.py` | `glb` |
| `OfficeSuite_over_Bunny` — replaces the vanilla **Hop to It** outfit with that same body and FPS arms (D85; the LAS pack it used to ship is retired, D103, and this builder builds that body itself into `build/honoko2/dist/`) | `references/honoka/Honoka_DOAXVV_Secret_Reportout.dae` + `references/templates/ccmt_acc_bunny.7z` | `build_bunny_body_mod.py` | `bunny` |
| `Miranda_Lawson_VO_over_Hila_Stream` — the same audio on the id-keyed route: 699 Wwise IMA ADPCM `.stream` files named after Hila's voice-line ids in `soundbanks/streamed/regular_vox/`, no BeardLib (`install` tab of voice_lines_vox/vo_master.xlsx) | references/voice/Голос Лоусон.7z (clips), `references/voice/LAWSON VOICE (PAYDAY 2).7z` (purpose-authored takes for the slots below the fit floor), `references/voice/Tokoyami Hila.7z` (the container it copies) | `tools/build_hila_stream_mod.py` over `wwise_ima.py` | `voices_stream` |
| `Arivus_over_Hoxton_v2` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu and Safe House models) built from the owner's Blender scene of the head: re-sculpted crown and back of skull (max 0.68 cm, every move above z 168.6 cm), D79 neck skirt, legacy `0xFFFFFFFF` geometry channels, shared `matgroup` preservation and `chill` `bone_offset=1` (D97, D101) | `references/templates/Arivus Head BLEND.7z` → `references/arivus_v2/head_v2.json` | `tools/build_arivus_v2_mod.py` over `build_joy_head_mods.py` | `heads_v2` |
| `Geralt_VO_over_Rust` — all 36 Geralt takes as mono 44.1 kHz Ogg Vorbis clips over Rust (`prefix="rb16"`): 29 bark slots (`<random>` on `civ.down`, `inspire.faster`, `mask.go`) + 2 summon shouts (`f21ab_sin` Hila, `f21d_sin` Old Hoxton), paired with a companion Lua `SoundManager` lifecycle fix (`beardlib_sound_fix.lua`) so BeardLib 5.2.0 keeps `<Sounds>` buffers open in heists (D97) | `references/voice/GERALT VOICE (PAYDAY 2).zip` + `voice_lines_vox/geralt/rust_beardlib_takes.csv` | `tools/build_geralt_vo_mod.py` | `voices_geralt` |

See `docs/pd2-las/HANDOFF.md` for in-game evidence.
## Status

Authoritative: `python3 tools/pd2-las/status.py` — read-only, no venv needed, one JSON object: the environment, every tracked pack of the three pipelines (size, sha256, `make` target, whether the zip `is` what git tracks), the next command.
## Commands

The toolkit requires Python 3.11+ everywhere (the CLI floor and CI).
From the repo root, `make -sC tools/pd2-las` with no target lists them.

```sh
make -sC tools/pd2-las env      # fresh clone or restarted sandbox: missing tracked files, pinned .venv; ends with status
make -sC tools/pd2-las status   # the JSON above; when something is missing, its "hint" is the command to run
make -sC tools/pd2-las bunny    # or heads_v2 | xps_heads | voices_stream | voices_geralt | all
make -sC tools/pd2-las fresh    # every tracked pack built again in a copy, each zip against its sha256, no tolerance
make -sC tools/pd2-las test     # the whole suite, offline
make -sC tools/pd2-las green    # everything the test workflow checks, test and fresh included, one line each
```

- `make -n <target>` prints what a target runs. Without `-s`, make wraps the JSON in "Entering directory" lines.
- Windows: `env` is a bash script; create the venv with `py -3.11 -m venv .venv`, install `pip install -c tools/pd2-las/pins.txt`, then use the same calls under git-bash/MSYS, which finds `.venv/Scripts/python.exe`.
- A build **overwrites the tracked zips** in dist/, so only
  `"is": "tracked"` (the zip is what git holds) proves a rebuild
  (the L4D2 outfit is not a tracked zip any more: `build_models.py` writes it to gitignored `build/pd2-las/`, D104); the builder's output is in
  `build/pd2-las/<target>.log`. In the pinned environment an unchanged tree reproduces the zips on any x86-64
  Linux machine: every builder uses the declared `determinism.py` code path. `fresh` verifies original
  checksums before building in a copy; `check --builders NAME` limits what it rebuilds. `build_models.py`
  writes nothing outside its `--out`; the outfit build carries no sidecar to verify.
- **Done means:** `green` passes and `status` shows `changed` only for the packs
  you meant to change.
## File map

| Path (tools/pd2-las/) | Role |
| --- | --- |
| `build_models.py` | the whole Miranda build (both models, the scaffold stage, the zip), and the mesh library every builder imports: retarget (`retarget_maps`), `transfer_group`, `assemble_model`, mesh audits |
| `build_las.py`, `las_pack.py` | scaffold stage: VPK → textures, hook, `main.xml`, locales, unit XML, `BUILD_INFO.json`, reproducible zip. Run alone, `build_las.py` leaves a scaffold without models, marked `WIP_DO_NOT_INSTALL.txt` |
| `build_honoko2_dae.py`, las_head.py, `tmc_las.py`, `tmc.py`, `tmc_export.py`, `tmc_skeleton_map.json`, `render_honoka.py` | the OfficeSuite LAS packs built from the Collada `.dae` with the TMC's skinning, the donor head re-skin, TMC decoder + glTF exporter, MOT → PD2 bone map, and Honoka source preview renderer |
| `build_geralt_v2_mod.py`, `geralt_import.py`, `nif.py`, `bsa.py`, `geralt_archive.py`, `pack_sources.py` | the retired Geralt v2 NIF hairstyle packs; NIF/BSA/DDS audit, provenance, bind-space fit, source-neck boundary audit, tile-clipped atlas and protected-v1 pack build (kept; the packs and their inputs were removed with the LAS line and the builder cannot run) |
| `packs.py`, `dist_paths.py`, `las_outfit_pack.py` | **the one pack table** (name → dist/ folder, make target, builder); the path map derived from it; shared registration, hook, localization, unit/object XML, zip, glove adapter |
| `xps.py`, `xps_import.py`, `xps_head_atlas.py`, `xps_head_plans.py` | the XPS head packs: reader, mapper into Diesel centimetres (UV repeats folded into an atlas, winding), tile table, head plans |
| `diesel_model.py` | Diesel `.model` codec; change it only with the round-trip tests green |
| `vpk.py`, `source_model.py`, `vtf.py`, `dds_encode.py` | Source readers (VPK, MDL 44–49 + VVD + VTX, VTF) and DDS writers |
| `segment_fit.py`, `render_mesh_skeleton.py`, `preview.py` | fit measurements and renders the builders call; `skeleton_map.json` / `las_target_skeleton.json` are the Source → PD2 bone map and the PD2 rig |
| `pose_preview.py`, `preview_textured.py`, `shellview.py` | what those diagnostics render with: the arms-down pose and two rasterisers, one lit, one flat per face |
| `gma.py`, `smd.py`, `inspect_gma.py`, `inspect_textures.py` | GMod/Source addon inspection and SMD export, off the build path |
| `mip_audit.py` | for the L4D2 outfit's textures: which mip level is on screen at which distance, how far each level is from the picture it stands for, and the before/after render (retired with the L4D2 line; kept, cannot run) |
| `Makefile`, `status.py`, `recover_env.sh`, `extract_2b.py`, `pins.txt` | the commands above, the state of the distribution packs, environment (`env` runs `recover_env.sh`), the 2B templates check (the two template models are tracked again, D117; the 2b.rar archive is not), and the pinned Pillow/NumPy versions |
| `pack_checksum.py`, `archive_cache.py` | the sha256 sidecars of the tracked and scratch packs (`python tools/pd2-las/pack_checksum.py`), and validating extracted build inputs by archive and payload instead of sentinel files |
| `build_bunny_body_mod.py`, `build_glb_pack.py`, `model_to_glb.py`, `hila_texture_atlas.py`, `wwise_ima.py`, `arivus_v2_from_blend.py`, `resave_arivus_blend.py` | the `OfficeSuite_over_Bunny` native outfit replacement; `build_glb_pack.py`, the GLB interchange pack built out of the tracked head pack over `model_to_glb.py`'s Diesel `.model` → glTF + DDS reader; the 6-tile BC3 atlas packer for single-material outfit overrides, Wwise IMA in a `.stream`; and the two one-off tools for the owner's Arivus v2 Blender scene: the reader into `references/arivus_v2/head_v2.json`, and the re-save of the `.blend` itself with Blender 4.2 (both need `bpy`, so neither is on the build path) |
| `audit_metrics.py`, `diagnose_mesh.py`, `neck_junction.py`, `elbow_before_after.py`, `glove_check.py`, `pose_zoom.py`, `uv_check.py`, `wrist_compare.py` | one measurement or before/after sheet each, over a shipped pack: the audit numbers, a mesh deep-dive, the neck seam, elbow and wrist, sleeve/glove junctions, the UV convention |
| `determinism.py`, `tangents.py`, `fresh.py`, `trace_run.py` | what keeps the bytes independent of the machine: the declared code path and rounding margin; tangent frames from stored values; the rebuild check behind `fresh` and its variation matrix; a checkpoint trace for any builder |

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

1. In-game checks (`docs/pd2-las/in-game-checklist.md`) still need a human with PAYDAY 2: the jewelry swap and
   the OfficeSuite palm cut. The two XPS heads are accepted and done (D119); a rebuild of either reopens its
   checklist.

## Further reading

- The sibling pipelines (tools/pd2-port/, `tools/build_joy_head_mods.py`): [`tools/README.md`](../README.md)
- Why it is built this way: `docs/pd2-las/DECISIONS.md`; dated audits: docs/audits/; renders: `docs/renders/README.md`
- The tracked bytes, what was seen in game and when, dead ends: `docs/pd2-las/HANDOFF.md`
- LAS runtime contract and gotchas: `knowledge/games/payday-2/las-armor-skin-outfit.md`
- Retarget and matrix conventions: the `build_models.py` docstring, `retarget_maps`
