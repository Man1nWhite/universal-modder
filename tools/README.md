# tools/ — the PAYDAY 2 pipelines

Commands for all of them are make targets in `tools/pd2-las/Makefile`, listed in `AGENTS.md`;
`make -sC tools/pd2-las status` prints every pack with the target that rebuilds it.
**Without make** (native Windows, where the Makefile's `.venv/bin/python`, `bash` and GNU make do
not exist), every target has the same name in `tools/tasks.py`:
`python tools/tasks.py status`, `python tools/tasks.py bunny`, `python tools/tasks.py green`.
`tests/test_tasks.py` fails while the two lists differ, so a target added to one is added to the
other. The build targets write their builder's log to `build/pd2-las/<target>.log` either way. Which archive feeds which
pack: `references/README.md`. ZIPs are grouped by character in `dist/` (the one exception is
the `Icons/` folder, which holds a resource bundle rather than a mod); their internal mod
folders remain the installable names.

| | `tools/pd2-las/` — 2B retarget / COLLADA / GLB exporter | Native heister & VO overrides |
| --- | --- | --- |
| Builds | Standalone LAS packs are retired (D103, D104, D115) and the orphaned L4D2/Geralt-v2 builders were pruned in D120; `tools/pd2-las/build_models.py` stays as the 2B retarget/authoring library, `build_honoko2_dae.py` builds the `OfficeSuite` body on demand from COLLADA + TMC skinning for `OfficeSuite_over_Bunny`, and `model_to_glb.py` stays as the Diesel `.model` → glTF 2.0 exporter library (`Miranda_Custom_over_Hila_GLB` retired in D127) | `Arivus_over_Hoxton_v2` (`tools/build_arivus_v2_mod.py` over `tools/build_joy_head_mods.py`, make `heads_v2`, D101/D102); `Miranda_over_Hila_v2` (`tools/build_miranda_v2_mod.py` from `references/characters/Miranda.blend` → `references/miranda_v2/head_v2.json` + D118/D125 atlases, make `miranda_v2`, D124–D126) and `Miranda_over_Hila_v3` (`tools/build_miranda_v3_mod.py` adding `references/textures/HMF_HED_PROMiranda_Face_Norm.png`, make `miranda_v3`, D137); the head-only XPS pack `Geralt_Armor_over_Rust` (`tools/build_xps_head_mods.py`, make `xps_heads`, D113; `Miranda_Custom_over_Hila` retired in D126 and its `.glb` pack in D127); `OfficeSuite_over_Bunny` (`tools/pd2-las/build_bunny_body_mod.py`, make `bunny`, D85). Audio packs: `Miranda_Lawson_VO_over_Hila_Stream` (`tools/build_vo_mod.py --mod hila`, id-keyed `.stream` route over `wwise_ima.py` + optional BeardLib `<Sounds prefix="rb21">` Vorbis fallback, make `voices_stream`); `Geralt_VO_over_Rust` (`tools/build_vo_mod.py --mod geralt`, make `voices_geralt`) shipping all 36 Geralt Ogg Vorbis takes over Rust (`prefix="rb16"`) via BeardLib `<Sounds>` plus `beardlib_sound_fix.lua` (D99); packaging and install contract in `voice_lines_vox/vo_master.xlsx` |
| Voice-line id tables | `tools/build_stream_tables.py` (make `voices_tables`) writes on-demand shared tables to `build/vo/` and reads the 1,085 measured `char_rust` IDs directly from `voice_lines_vox/shared/reference_audio_inventory.csv` (the single inventory; the id -> line map is **filled** — `voice_lines_vox/packs/rust_geralt/char_rust_ids.csv`, 1,085 rows over 75/85 slots, from `tools/map_char_rust_slots.py` — so what still blocks the dedicated-bank re-key is in-game ear/event verification plus a builder, the stream builder having been pruned in D120; D76 as amended); `tools/import_voiceline_sheet.py` (make `voices_sheets SHEET=<export>.csv [WANT=Rust] [LEADS=1]`) normalizes community `id | who | what` exports into `voice_lines_vox/shared/sheets/<tab>.csv` (D77, D81); `tools/build_vo_master.py` (make `voices_master`) compiles `voice_lines_vox/vo_master.xlsx` and `voice_lines_vox/vo_master/*.csv` (plus optional `--sqlite`); `tools/geralt_rust_record_brief.py` writes the Geralt-over-Rust recording table (`voice_lines_vox/GERALT_RECORDING_BRIEF.md` + `geralt_recording_needs.csv`, `--check` in `green`) from the same slot, event and Rust-line tables; `tools/geralt_miranda_crossref.py` puts that table beside the Miranda pack (`voice_lines_vox/GERALT_MIRANDA_CROSSREF.md` + `miranda_geralt_crossref.csv`, `--check` in `green`): per slot, what each pack says, whether the two agree, and whether the Miranda clip can serve as the reference for the Rust take; `tools/geralt_recording_sheet.py` turns the brief into a session plan (`voice_lines_vox/GERALT_RECORDING_SHEET.md` + `geralt_recording_takes.csv`, `--check` in `green`): one row per take in recording order, the Rust lines it replaces, the line to say and how many IDs hear it; the take count per slot comes from how many distinct lines vanilla Rust has there, so a slot with 73 lines asks for 4 takes, not 1 | `tools/geralt_mission_sheet.py` covers the bank the slot sheet cannot reach (`voice_lines_vox/GERALT_MISSION_SHEET.md` + `geralt_mission_takes.csv`, `--check` in `green`): Rust's 230 `robbers_mission_gen` lines are one file per numeric id, not an event, so every line gets a row, identical lines share one `take_group`, and each row carries the exact length from the tracked inventory; `mission_slot` is a word-overlap lead against Miranda's `mission.*` clips (104 of 230 group on 25 slots, the other 126 say `ungrouped` with the reason). The route is scoped, not built, in `docs/pd2-las/MISSION_VO_ROUTE.md` |
| Start at | `tools/pd2-las/README.md`; the dated record is `docs/pd2-las/HANDOFF.md` | the docstrings of `tools/build_xps_head_mods.py`, `tools/build_miranda_v2_mod.py`, `tools/build_miranda_v3_mod.py`, `tools/build_arivus_v2_mod.py` and `tools/pd2-las/build_bunny_body_mod.py`. Renders: `docs/renders/README.md` — every render is tracked there, `build/` is not a render destination (D110) |
| Pack layout | (nothing ships from this tree any more) | `OfficeSuite_over_Bunny`, `Geralt_Armor_over_Rust`, `Miranda_over_Hila_v2`, `Miranda_over_Hila_v3`, `Arivus_over_Hoxton_v2`, `Miranda_Lawson_VO_over_Hila_Stream`, `Geralt_VO_over_Rust` — native replacements, VO packs and mod_overrides outfits under their character folders in `dist/`, plus `Head_Menu_Icons` (the head packs' owner-edited menu icons as `.dds`, D140) in `dist/Icons/` |
| Install | extract into `PAYDAY 2\assets\mod_overrides\`; needs SuperBLT + BeardLib + Legendary Armour Skins | head/outfit overrides: `PAYDAY 2\assets\mod_overrides\`; VO packs: `PAYDAY 2\mods\` (`Miranda_Lawson_VO_over_Hila_Stream`) or `assets\mod_overrides\` / `mods\` (`Geralt_VO_over_Rust`) |
| `.model` dialect | plain container, shifted types, float normals (byte-exact to the game-tested 2B template) | |
| Rig work | `skeleton_map.json` + the retarget in `build_models.py` | |
| Verification | the codec round-trip and DODB reader suites (`tests/test_diesel_model.py`), the authoring suites, byte round-trips of the codec | the pack suites in `tests/`: `test_xps_heads.py`, `test_miranda_v2.py`, `test_miranda_v3.py`, `test_arivus_v2.py`, `test_bunny_body_mod.py`, `test_vo_takes.py`, `test_vo_stream_pack.py`, `test_vo_beardlib_pack.py`, `test_vo_cut_edges.py` |

## Invariants that hold in every pipeline (do not break)

A pipeline's own invariants, and the tests that enforce them, are in its README.

1. **Two Diesel `.model` Parsers**:
   - `tools/pd2-las/diesel_model.py` (`dm.ModelFile.read` + `dm.decode_geometry` / `dm.decode_topology` / `dm.decode_model_data`) decodes any legacy PAYDAY 2 `.model` (`2b.model`, `miranda.model`, `npc_criminal_ecp_female.model`).
   - `tools/pd2-port/dmodel.py` (`DieselModel.from_bytes`) is the independent DODB reader the geometry check and the preview renderer use; it is the port of the model tool that used to be the second implementation's home (D29).
2. **Global `Topology` Indices in Multi-Atom Drawables**:
   - In Diesel `.model` files (`npc_criminal_joy_1.model`, `miranda.model`), triangle indices in `Topology` for `RenderAtom` `i` are **global vertex indices** in `[base_vertex, base_vertex + slice_len - 1]`, never local `0 .. slice_len - 1`.
3. **UV Coordinate Convention (`v_diesel = 1.0 - v_img`)**:
   - Diesel `Geometry.uv0` stores OpenGL/COLLADA bottom-up `v` (`v = 1.0` is top row `y_img = 0` of the DDS image; `v = 0.0` is bottom row `y_img = H - 1`).
   - When packing a 2×2 atlas at top-down quadrant `(qx, qy) ∈ {0, 1}²`, map `u_diesel = 0.5 * qx + 0.5 * u_img` and `v_diesel = 1.0 - (0.5 * qy + 0.5 * v_img)`.
4. **DXT5 Diffuse Alpha = Specular/Gloss & DXT5nm Normal Maps**:
   - In `generic:...:DIFFUSE_TEXTURE:NORMALMAP:...` shaders (without `ALPHA_MASKED`), the diffuse texture's alpha channel is **gloss/specular intensity** (`alpha = 255` makes skin/fabric look like wet plastic in-game). Keep diffuse alpha low (`<= 28` or normal-slope attenuated).
   - Diesel normal maps are **DXT5** with X in alpha and Y in green (Y+: a DirectX-style source has its green inverted). The shader reads only those two channels; both writers here, `dds.pd2_normal_channels(arr, invert_y=True)` in `tools/pd2-port/` and `swizzle_source_normal_dxt5_to_pd2` in `tools/pd2-las/dds_encode.py`, fill red with 255 and blue with 0.
5. **Standing-Pose Shoulder/Arm Alignment & Elbow Hinge Axis (Full-Body LAS)**:
   - PAYDAY 2's in-game standing pose swings `RightShoulder`/`LeftShoulder` ~19° downward from bind pose (`z: 147→142 cm`). Retargeting must align clavicle/upper-arm/forearm directions in the **animated standing pose**, and the elbow has to bend about the axis PD2 bends it about so it never shears.
   - On the PD2 rig that axis is the `ForeArm`'s **local Y**. Measured on the 2B skeleton: the bind elbow is bent 72.1°, local Y is the normal of that bend, and local X runs along the forearm, so a rotation about X is a twist that leaves the elbow angle unchanged.
6. **Joy Head-Replacement (`mod_overrides`) Collar & Skinning Contract**:
   - `npc_criminal_joy_1.model` (`and identical npc_criminal_joy_1_menu.model`) uses `g_head_mask_off` (`id=120`, `geo=228`, `topo=229`) and `g_head` (`id=121`, `geo=233`, `topo=234`), both bound to `SkinBones 44` (`['Spine2', 'Neck', 'Head']`).
   - Joy's `g_body` hoodie collar (`z ∈ [151, 160]`) is weighted `95.5%` to `Spine2` (`0% Neck`), with an inner collar cone at `y ≈ 7.2–8.5 cm` and outer V-neck lapel at `y ∈ [12.9, 15.5] cm`. Keep lower-throat vertices in the collar channel `y ∈ [9.0, 10.6] cm` and weight `z <= 156 cm` `100%` to `Spine2` so the neck never separates from the collar when `Neck`/`Head` rotate.

## Sharing code between the trees

Two tools that do one job may be merged only if no byte of a tracked pack changes. What was merged, what was
left apart and why, with the measurements: `docs/audits/2026-11-12-tool-merge.md`. A merge is held to
`make -sC tools/pd2-las green` and to `tests/test_one_implementation.py`.

- The remaining `.model` writer is the plain dialect of the 2B template, byte-exact to it. The DODB writer
  that `tools/pd2-port/` had went with the pack it built (D83).
- Porting a method across the trees is fine: reimplement it in the target tree's dialect and keep both
  suites green.

## Looking at a compiled unit: `.model` → `.glb` + `.dds`

`tools/pd2-las/model_to_glb.py` writes a glTF 2.0 `.glb` (and the unit's `.texture` files as
`.dds` — a PAYDAY 2 `.texture` is a DDS buffer) from a `.model`, a directory or a pack. It is the
one place a compiled unit leaves this tree in a form Blender, three.js or a phone can open:

    .venv/bin/python tools/pd2-las/model_to_glb.py dist/Arivus/Arivus_over_Hoxton_v2.zip \
        -o build/arivus_glb --all-textures --skin

Its conventions — metres/y-up, the UV flip, global RenderAtom indices, DXT5nm → tangent-space RGB,
`ALPHA_MASKED` → `alphaMode: MASK`, and the bind-pose skin whose matrices compose to the identity —
are pinned by `tests/test_model_to_glb.py` on a synthetic unit, so the test needs no game asset.
Ad-hoc exports default to gitignored `build/` (D74, D103).
