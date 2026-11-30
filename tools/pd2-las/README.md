# pd2-las — outfits and head packs for PAYDAY 2

Builds PAYDAY 2 mod_overrides packages and interchange exports as Diesel `.model`/`.texture`/`.material_config`,
Wwise `.stream`, BeardLib `<Sounds>` Ogg Vorbis, and glTF 2.0 `.glb`. Retired L4D2/Skyrim/Geralt-v2 builders
and dead diagnostics were pruned (D115, D120); what remains builds and verifies the seven tracked packs below.
After unpacking the inputs, every builder runs in Python; no Source compile step, Blender, or running game is needed.

| Tracked pack (`dist/<character>/<name>.zip`) | Source archive | Builder | `make` target |
| --- | --- | --- | --- |
| `Geralt_Armor_over_Rust`, `Miranda_Custom_over_Hila` — **head-only** replacements from the owners' XPS scenes (D113, D118): Geralt's armoured head over Rust's `g_head`, and Miranda's custom-outfit head over Hila's, each repacked into a 2048² atlas | `references/characters/Geralt armor set.zip`, `references/characters/Miranda Lawson Custom Outfit.zip`, `references/textures/Miranda_Eyes_Diff.zip` | `tools/build_xps_head_mods.py` | `xps_heads` |
| `Miranda_Custom_over_Hila_GLB` — the same Miranda head as a **glTF 2.0 interchange** `.glb` with its four-joint bind-pose skin and embedded PNG atlas tiles (D119); not installable, needs `xps_heads` built first | `dist/Miranda/Miranda_Custom_over_Hila.zip` | `tools/pd2-las/build_glb_pack.py` | `glb` |
| `OfficeSuite_over_Bunny` — replaces the vanilla **Hop to It** outfit with the OfficeSuite body and FPS arms (D85; builds the intermediate body into `build/honoko2/dist/`, D103) | `references/honoka/Honoka_DOAXVV_Secret_Reportout.dae` + `references/templates/ccmt_acc_bunny.7z` | `build_bunny_body_mod.py` | `bunny` |
| `Miranda_Lawson_VO_over_Hila_Stream` — id-keyed Wwise IMA ADPCM `.stream` files named after Hila's voice-line ids in `soundbanks/streamed/regular_vox/`, no BeardLib (`install` tab of `voice_lines_vox/vo_master.xlsx`) | `references/voice/Голос Лоусон.7z`, `references/voice/LAWSON VOICE (PAYDAY 2).7z`, `references/voice/Tokoyami Hila.7z` | `tools/build_hila_stream_mod.py` over `wwise_ima.py` | `voices_stream` |
| `Arivus_over_Hoxton_v2` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu and Safe House models) from the owner's Blender scene with D79 neck skirt, legacy `0xFFFFFFFF` geometry channels, shared `matgroup` preservation and `1.17x` rig rescale (D97, D101, D102) | `references/templates/Arivus Head BLEND.7z` → `references/arivus_v2/head_v2.json` | `tools/build_arivus_v2_mod.py` over `build_joy_head_mods.py` | `heads_v2` |
| `Geralt_VO_over_Rust` — Geralt takes as mono 44.1 kHz Ogg Vorbis clips over Rust (`prefix="rb16"`) via BeardLib `<Sounds>` plus `beardlib_sound_fix.lua` so XAudio buffers survive `Setup:unload_packages` into heists (D99) | `references/voice/GERALT VOICE (PAYDAY 2).zip` + `voice_lines_vox/geralt/rust_beardlib_takes.csv` | `tools/build_geralt_vo_mod.py` | `voices_geralt` |

See `docs/pd2-las/HANDOFF.md` for in-game evidence.
## Status

Authoritative: `python3 tools/pd2-las/status.py` — read-only, no venv needed, one JSON object: the environment, every tracked pack (size, sha256, `make` target, whether the zip `is` what git tracks), the next command.
## Commands

The toolkit requires Python 3.11+ everywhere (the CLI floor and CI).
From the repo root, `make -sC tools/pd2-las` with no target lists them.

```sh
make -sC tools/pd2-las env      # fresh clone or restarted sandbox: missing tracked files, pinned .venv; ends with status
make -sC tools/pd2-las status   # the JSON above; when something is missing, its "hint" is the command to run
make -sC tools/pd2-las bunny    # or heads_v2 | xps_heads | glb | voices_stream | voices_geralt | all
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
| `build_glb_pack.py`, `model_to_glb.py`, `arivus_v2_from_blend.py`, `resave_arivus_blend.py` | `Miranda_Custom_over_Hila_GLB` interchange builder over `model_to_glb.py`'s Diesel `.model` → glTF + DDS exporter, plus the two `bpy` helpers for the owner's Arivus v2 `.blend` scene |
| `diesel_model.py`, `wwise_ima.py`, `dds_encode.py` | Diesel `.model` codec, Wwise IMA ADPCM `.stream` codec, and BC3/DXT5 encoder |
| `vpk.py`, `source_model.py`, `vtf.py`, `gma.py`, `smd.py`, `inspect_gma.py`, `inspect_textures.py` | Source-engine readers (VPK, MDL 44–49 + VVD + VTX, VTF, GMA), SMD exporter, and GMod/Source addon geometry & texture inspectors |
| `segment_fit.py`, `preview.py`, `preview_textured.py` | mesh-vs-skeleton fit measurements and flat/textured software rasterisers; `skeleton_map.json` / `las_target_skeleton.json` hold the Source → PD2 bone map and PD2 rig |
| `Makefile`, `status.py`, `recover_env.sh`, `extract_2b.py`, `pins.txt` | the commands above, the state of the distribution packs, environment (`env` runs `recover_env.sh`), the 2B templates check (`references/templates/2b/`, D117), and the pinned Pillow/NumPy versions |
| `pack_checksum.py`, `archive_cache.py` | the sha256 sidecars of tracked and scratch packs (`python tools/pd2-las/pack_checksum.py`), and content-hashed extraction caches under `build/` |
| `determinism.py`, `tangents.py`, `fresh.py`, `trace_run.py` | CPU-independent code path and rounding margin, deterministic tangent frames from stored values, clean-copy rebuild verification (`fresh`), and builder checkpoint tracing |

| `miranda_from_blend.py` | One-off Blender extraction for the alternative Miranda head; normal builds read tracked inputs |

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
   the OfficeSuite palm cut, `Arivus_over_Hoxton_v2`'s rescaled envelope, and `Geralt_VO_over_Rust`. The two
   XPS heads are accepted and done (D119); a rebuild of either reopens its checklist.

## Further reading

- The sibling pipelines (tools/pd2-port/, `tools/build_joy_head_mods.py`): [`tools/README.md`](../README.md)
- Why it is built this way: `docs/pd2-las/DECISIONS.md`; dated audits: docs/audits/; renders: `docs/renders/README.md`
- The tracked bytes, what was seen in game and when, dead ends: `docs/pd2-las/HANDOFF.md`
- LAS runtime contract and gotchas: `knowledge/games/payday-2/las-armor-skin-outfit.md`
- Retarget and matrix conventions: the `build_models.py` docstring, `retarget_maps`

### Miranda Blender head alternative

`make -sC tools/pd2-las miranda_blend` (or `python tools/tasks.py miranda_blend`)
builds `dist/Miranda/Miranda_Blend_over_Hila.zip` from the owner's `Miranda.blend`
via tracked extracted inputs. It leaves the XPS head pack intact: install only one
Hila head replacement at a time. Extract into `PAYDAY 2/assets/mod_overrides/`;
no LAS/BeardLib dependency, no body or voice changes. Offline-validated, not yet
tested in game. See [journal](../../references/miranda_blend/MODLOG.md).
