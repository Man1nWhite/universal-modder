# universal-modder, Man1nWhite's fork

A fork of [rehan-remade/universal-modder](https://github.com/rehan-remade/universal-modder): skills, the `um`
CLI and a knowledge base with which an AI coding agent mods PC games. Upstream's README describes the
toolkit, its skills and its examples. This page says what is different here — and it is the one
document for the repository's file structure, pipelines, VO data and source archives.

**Agents start at [`AGENTS.md`](AGENTS.md).** It has one command per question, and this page repeats none
of them.

## Contents

- [Repository map](#repository-map)
- [What this fork adds](#what-this-fork-adds)
- [Packs and previews](#packs-and-previews)
- [The PAYDAY 2 pipelines](#the-payday-2-pipelines)
- [PAYDAY 2 voice-line data](#payday-2-voice-line-data)
- [pd2-las: outfits and head packs](#pd2-las-outfits-and-head-packs)
- [Source and reference archives](#source-and-reference-archives)
- [Cloning](#cloning) · [Installing](#installing) · [Licence](#licence)

## Repository map

| Path | What lives there |
|---|---|
| [`AGENTS.md`](AGENTS.md) | the instruction file every harness loads; one command per question |
| [`README.md`](README.md) | this page: fork overview, the three pipelines, the VO ledgers, the pd2-las pack table, the archive catalog |
| `dist/` | the tracked pack ZIPs with `.sha256` sidecars, grouped by character (`Miranda/`, `Geralt/`, `Arivus/`, `Icons/`); rebuilt byte-for-byte by the builders |
| `references/` | the provenance shelf: source archives the builders read — characters, templates, textures, honoka, voice, sheets (catalog below) |
| `references/voice/` | one folder per character for the packs' own takes (`Geralt/`, `Miranda/`, `Arivus/` — the ten take archives were unpacked into them and deleted, 2026-12-13), plus the five reference split archives the ledgers' provenance columns cite |
| `voice_lines_vox/` | the five VO ledgers `big_table_*.csv` (the only takes input), `REFERENCE.md` (install/format/column contract), `intent_audit.csv`/`.md` |
| `tools/` | the builders: `build_vo_mod.py`, the head/body pack builders, `vo/` (ledger and pack code), `pd2-las/` (the make targets and pack table), `pd2-port/` (sibling pipeline, link/skip/status checks) |
| `tests/` | the suite; `make -sC tools/pd2-las test` runs it, `green` runs everything CI checks |
| `docs/` | `renders/` (capture index), `pd2-las/` (HANDOFF — what was seen in game; DECISIONS — the `D<n>` log), `audits/` (dated records), `ci.md` |
| `knowledge/`, `skills/`, `examples/`, `um/`, `bin/` | the upstream toolkit: knowledge base, agent skills, worked examples, the `um` CLI |

## What this fork adds

PAYDAY 2 packs, tracked in `dist/` and rebuilt byte for byte by CI: the OfficeSuite body as a native
outfit over Hop to It (`OfficeSuite_over_Bunny`), the XPS head pack over Rust
(`Geralt_Armor_over_Rust`, D113, accepted in game), the Blender-sculpted Miranda heads over Hila
(`Miranda_over_Hila_v2`, D124–D126, accepted in game, superseding the v1 XPS head
`Miranda_Custom_over_Hila`; plus `Miranda_over_Hila_v3` with the owner's custom face-normal tile, D137), a head
replacement over Old Hoxton sculpted in the owner's Blender scene (`Arivus_over_Hoxton_v2`),
and the fork's audio — Miranda
Lawson's barks and mission callouts over Hila's `rb21` voice lines, as id-keyed Wwise IMA ADPCM `.stream` files
plus an optional BeardLib `<Sounds prefix="rb21">` Ogg fallback for Wwise Vorbis IDs
(`Miranda_Lawson_VO_over_Hila_Stream`, BeardLib optional; install contract and
format in [`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md)), plus Geralt's barks and squad summon callouts over Rust (`rb16`)
via BeardLib `<Sounds>` and a companion XAudio lifecycle fix (`Geralt_VO_over_Rust`, D99).
The retired lines (the L4D2 LAS outfit, the L4D2 and v2 head packs over Hila and Rust, the Romance
line) and their orphaned builders/diagnostics were removed (D115, D120); git history keeps them.
Three pipelines under `tools/` build them — [the PAYDAY 2 pipelines](#the-payday-2-pipelines) says
which builds what, how a pack is installed and what the pipelines share.

## Packs and previews

- Browse the ZIPs and their checksum sidecars in [`dist/`](dist/): [Miranda](dist/Miranda/),
  [Geralt](dist/Geralt/) and [Arivus](dist/Arivus/). The Miranda folder holds the OfficeSuite body
  over the vanilla bunny outfit, the Blender-sculpted `Miranda_over_Hila_v2` and `Miranda_over_Hila_v3` heads over Hila,
  and the voice swap; [Icons](dist/Icons/) holds `Head_Menu_Icons.zip`, the owner-edited
  blackmarket menu icons of the three head packs, unpacked as `.dds` files (D140) — the same
  bytes the three head packs now install in-game (D141). The retired
  lines are gone as packs: `OfficeSuite.zip` and `Miranda_L4D2_LAS.zip` on 2026-11-28 (D103, D104),
  the L4D2 over-Hila head pack, both Geralt v2 hairstyle packs and the split-head Rust pack on
  2026-11-29, and `Miranda_Custom_over_Hila.zip` + `Miranda_Custom_over_Hila_GLB.zip` on
  2026-12-01 (D126, D127); `OfficeSuite` lives on as a build intermediate under `build/` (inside
  `OfficeSuite_over_Bunny.zip`) and git history keeps the rest.
- The ME2 Romance line was retired on 2026-11-26: the Romance LAS outfit, the Romance head over
  Hila, the native OfficeSuite + Romance override (D82) and `OfficeSuite_Head` (D83). Active pack
  and capture renders live in [`docs/renders/`](docs/renders/README.md).
- See the current [render overview](docs/renders/overview/model/README.md),
  the [Arivus over Old Hoxton v2](docs/renders/arivus/model/over-hoxton-v2/README.md) sheet, and the
  [render index](docs/renders/README.md). Software renders are not proof of in-game behavior;
  screenshots do not establish the installed pack hashes.
- The [handoff](docs/pd2-las/HANDOFF.md) distinguishes in-game observations from offline results.

## The PAYDAY 2 pipelines

Commands for all of them are make targets in `tools/pd2-las/Makefile`, listed in `AGENTS.md`;
`make -sC tools/pd2-las status` prints every pack with the target that rebuilds it.
**Without make** (native Windows, where the Makefile's `.venv/bin/python`, `bash` and GNU make do
not exist), every target has the same name in `tools/tasks.py`:
`python tools/tasks.py status`, `python tools/tasks.py bunny`, `python tools/tasks.py green`.
`tests/test_tasks.py` fails while the two lists differ, so a target added to one is added to the
other. The build targets write their builder's log to `build/pd2-las/<target>.log` either way. Which archive feeds which
pack: [Source and reference archives](#source-and-reference-archives). ZIPs are grouped by character in `dist/` (the one exception is
the `Icons/` folder, which holds a resource bundle rather than a mod); their internal mod
folders remain the installable names.

| | `tools/pd2-las/` — 2B retarget / COLLADA / GLB exporter | Native heister & VO overrides |
| --- | --- | --- |
| Builds | Standalone LAS packs are retired (D103, D104, D115) and the orphaned L4D2/Geralt-v2 builders were pruned in D120; `tools/pd2-las/build_models.py` stays as the 2B retarget/authoring library, `build_honoko2_dae.py` builds the `OfficeSuite` body on demand from COLLADA + TMC skinning for `OfficeSuite_over_Bunny`, and `model_to_glb.py` stays as the Diesel `.model` → glTF 2.0 exporter library (`Miranda_Custom_over_Hila_GLB` retired in D127) | `Arivus_over_Hoxton_v2` (`tools/build_arivus_v2_mod.py` over `tools/build_joy_head_mods.py`, make `heads_v2`, D101/D102); `Miranda_over_Hila_v2` (`tools/build_miranda_v2_mod.py` from `references/characters/Miranda.blend` → `references/miranda_v2/head_v2.json` + D118/D125 atlases, make `miranda_v2`, D124–D126) and `Miranda_over_Hila_v3` (`tools/build_miranda_v3_mod.py` adding `references/textures/HMF_HED_PROMiranda_Face_Norm.png`, make `miranda_v3`, D137); the head-only XPS pack `Geralt_Armor_over_Rust` (`tools/build_xps_head_mods.py`, make `xps_heads`, D113; `Miranda_Custom_over_Hila` retired in D126 and its `.glb` pack in D127); `OfficeSuite_over_Bunny` (`tools/pd2-las/build_bunny_body_mod.py`, make `bunny`, D85). Audio packs: `Miranda_Lawson_VO_over_Hila_Stream` (`tools/build_vo_mod.py --mod hila`, id-keyed `.stream` route over `wwise_ima.py` + optional BeardLib `<Sounds prefix="rb21">` Vorbis fallback, make `voices_stream`); `Arivus_VO_over_Old_Hoxton` (`tools/build_vo_mod.py --mod arivus`, make `voices_arivus`) on the id-keyed `.stream` route over `wwise_ima.py`: `1,510` + `199` Russian ADPCM files across `regular_vox` and `robbers_mission_gen`, SuperBLT only, no BeardLib (D154); `Geralt_VO_over_Rust` (`tools/build_vo_mod.py --mod geralt`, make `voices_geralt`) shipping 196 v2 Geralt Ogg Vorbis takes over Rust (the 2 event-less `cop.drop` takes ship nowhere) (`prefix="rb16"`) via BeardLib `<Sounds>` plus `beardlib_sound_fix.lua` (D99); packaging and install contract in [`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md) |
| Voice-line id tables | `tools/build_stream_tables.py` (make `voices_tables`) writes on-demand shared tables to `build/vo/`, reading the 1,085 measured `char_rust` IDs from the ledger (`voice_lines_vox/big_table_rust.csv`'s `char_rust` id rows, 1,085 rows over 75/85 slots — the id -> line map is **filled**, awaiting in-game ear/event verification plus a builder, the stream builder having been pruned in D120; D76 as amended). The five ledgers under `voice_lines_vox/big_table_*.csv` (6,493 rows across Hoxton/Clover/Hila/Rust/Sydney) are the **only** takes input since D151 — the pre-ledger `shared/` tables and the `packs/` they carried were retired and removed in this migration (nothing reads them). The install contract and format write-up live in [`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md); the mission route is scoped, not built, in `docs/pd2-las/MISSION_VO_ROUTE.md` |
| Start at | this page's [pd2-las section](#pd2-las-outfits-and-head-packs); the dated record is `docs/pd2-las/HANDOFF.md` | the docstrings of `tools/build_xps_head_mods.py`, `tools/build_miranda_v2_mod.py`, `tools/build_miranda_v3_mod.py`, `tools/build_arivus_v2_mod.py` and `tools/pd2-las/build_bunny_body_mod.py`. Renders: `docs/renders/README.md` — every render is tracked there, `build/` is not a render destination (D110) |
| Pack layout | (nothing ships from this tree any more) | `OfficeSuite_over_Bunny`, `Geralt_Armor_over_Rust`, `Miranda_over_Hila_v2`, `Miranda_over_Hila_v3`, `Arivus_over_Hoxton_v2`, `Miranda_Lawson_VO_over_Hila_Stream`, `Arivus_VO_over_Old_Hoxton`, `Geralt_VO_over_Rust` — native replacements, VO packs and mod_overrides outfits under their character folders in `dist/`, plus `Head_Menu_Icons` (the head packs' owner-edited menu icons as `.dds`, D140) in `dist/Icons/`, plus `InGameFolder` (the drop-into-the-PAYDAY-2-root bundle: the four asset packs under `assets/mod_overrides/`, the three VO packs and the OfficeSuite Bunny Forearm Fix under `mods/`) in `dist/InGameFolder/` |
| Install | extract into `PAYDAY 2\assets\mod_overrides\`; needs SuperBLT + BeardLib + Legendary Armour Skins | head/outfit overrides: `PAYDAY 2\assets\mod_overrides\`; VO packs: `PAYDAY 2\\mods\\` (`Miranda_Lawson_VO_over_Hila_Stream`, `Arivus_VO_over_Old_Hoxton`) or `assets\\mod_overrides\\` / `mods\\` (`Geralt_VO_over_Rust`) |
| `.model` dialect | plain container, shifted types, float normals (byte-exact to the game-tested 2B template) | |
| Rig work | `skeleton_map.json` + the retarget in `build_models.py` | |
| Verification | the codec round-trip and DODB reader suites (`tests/test_diesel_model.py`), the authoring suites, byte round-trips of the codec | the pack suites in `tests/`: `test_xps_heads.py`, `test_miranda_v2.py`, `test_miranda_v3.py`, `test_arivus_v2.py`, `test_bunny_body_mod.py`, `test_vo_takes.py`, `test_vo_stream_pack.py`, `test_vo_beardlib_pack.py`, `test_vo_cut_edges.py` |

### Invariants that hold in every pipeline (do not break)

A pipeline's own invariants, and the tests that enforce them, are in its section.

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

### Sharing code between the trees

Two tools that do one job may be merged only if no byte of a tracked pack changes. What was merged, what was
left apart and why, with the measurements: `docs/audits/2026-11-12-tool-merge.md`. A merge is held to
`make -sC tools/pd2-las green` and to `tests/test_one_implementation.py`.

- The remaining `.model` writer is the plain dialect of the 2B template, byte-exact to it. The DODB writer
  that `tools/pd2-port/` had went with the pack it built (D83).
- Porting a method across the trees is fine: reimplement it in the target tree's dialect and keep both
  suites green.

### Looking at a compiled unit: `.model` → `.glb` + `.dds`

`tools/pd2-las/model_to_glb.py` writes a glTF 2.0 `.glb` (and the unit's `.texture` files as
`.dds` — a PAYDAY 2 `.texture` is a DDS buffer) from a `.model`, a directory or a pack. It is
the one place a compiled unit leaves this tree in a form Blender, three.js or a phone can open:

    .venv/bin/python tools/pd2-las/model_to_glb.py dist/Arivus/Arivus_over_Hoxton_v2.zip \
        -o build/arivus_glb --all-textures --skin

Its conventions — metres/y-up, the UV flip, global RenderAtom indices, DXT5nm → tangent-space RGB,
`ALPHA_MASKED` → `alphaMode: MASK`, and the bind-pose skin whose matrices compose to the identity — are
pinned by `tests/test_model_to_glb.py` on a synthetic unit, so the test needs no game asset.
Ad-hoc exports default to gitignored `build/` (D74, D103).

## PAYDAY 2 voice-line data

Working data for PAYDAY 2 voice-line packs.

**Active heister scope:** **Hoxton, Hila, Rust, Sydney, and Clover** (other heisters including
Houston and Bodhi, `Tokoyami Hila.7z`, and legacy Marine `char_rust`/transcripts were pruned on
2026-12-04).

**Supplied character audio references:** Rust, Sydney, Hila, Hoxton and Clover under
`references/voice/` are the source of truth for their supplied audio and member IDs.
`Hoxton.7z.001` (moved from the repository root) and `Clover.7z.001` were inventoried and
Whisper-small transcribed on 2026-12-05. Their archive folders are *not* verified game bank paths;
transcriptions are machine drafts, not lines confirmed by listening.
The three packs' own takes now live unpacked in `references/voice/Geralt/`,
`references/voice/Miranda/` and `references/voice/Arivus/` — one folder per character, the ten
take archives deleted 2026-12-13 — so a take can be pruned with `git rm` and then dropped from
its ledger row and repacked; `tests/test_voice_files.py` fails while a ledger row names a file
the folder no longer holds.
**Secondary source of truth:** the per-heister ledgers [`big_table_clover.csv`](voice_lines_vox/big_table_clover.csv),
[`big_table_hila.csv`](voice_lines_vox/big_table_hila.csv), [`big_table_hoxton.csv`](voice_lines_vox/big_table_hoxton.csv),
[`big_table_rust.csv`](voice_lines_vox/big_table_rust.csv) and [`big_table_sydney.csv`](voice_lines_vox/big_table_sydney.csv) are the
consolidated reference for VO working data — one row per (bank, id), one file per heister, secondary to
those primary recordings. The ledgers were compiled once from the reference archives and the retired
community sheet exports; the community-sheet rows moved to
[`references/sheets/community_inventory.csv`](references/sheets/community_inventory.csv) (2026-12-14);
they are owned in place
by the tools that verify and re-judge the audio
(`tools/verify_vo_whisper.py`, `tools/vo/hila.py`, `tools/vo/geralt.py`) and read back by
`tools/vo/ledger.py` — the **only** takes input since D151, with the pre-ledger
`shared/` tables retired and removed. The install contract and format write-up live in
[`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md). Neither the ledgers nor the reference
document overrides the primary recordings. Do not treat an ID match alone as proof of a transcript,
a game bank path, or an event mapping. The active Geralt-over-Rust build now uses only the supplied
v2 archive and its explicit event/take table; it still needs an in-game check.

Current packs:

- **`InGameFolder`** (`dist/InGameFolder/InGameFolder.zip`, `tools/build_ingame_folder.py`, `make -sC tools/pd2-las ingame_folder`): one archive to extract into the PAYDAY 2 root — `assets/mod_overrides/` holds the four asset packs (`Arivus_over_Hoxton_v2`, `Geralt_Armor_over_Rust`, `Miranda_over_Hila_v3`, `OfficeSuite_over_Bunny`) and `mods/` holds the three VO packs plus the `OfficeSuite Bunny Forearm Fix`, which ships inside `OfficeSuite_over_Bunny.zip` and whose `mod.txt`/README say to install it into `mods/` (SuperBLT hook). Pure repack of the seven tracked zips: byte-identical rebuild from unchanged inputs. **Since D154** those inputs repack past GitHub's hard 100 MB per-file limit (the push is declined with GH001) — so the tracked bundle still holds the pre-D154 content; rebuild it locally with `make -sC tools/pd2-las ingame_folder`, or move the bundle to a release asset / Git LFS before it can follow the pack zips into the tree.
- **`Miranda_Lawson_VO_over_Hila_Stream`** (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, `tools/build_vo_mod.py --mod hila`, `make -sC tools/pd2-las voices_stream`): replaces Hila (`rb21`) via **`1,062`** numeric `.stream` files (`860` under `soundbanks/streamed/regular_vox/` + `202` under `soundbanks/streamed/robbers_mission_gen/`) plus an optional hybrid BeardLib `<Sounds prefix="rb21">` fallback (`35` `voicelines/mira_*.ogg` + `beardlib_sound_fix.lua` across `12` bark events) for the `27` Wwise Vorbis IDs. 100% pure purpose-authored Mira MP3 takes from `references/voice/Miranda/` — the five recording batches unpacked into the folder `2026-12-13` (archives deleted): LAWSON (`36/36`), 2026.12.05 (`43/46` unique MP3s across `45` take rows), 20261205 2 (`112/112`), 20261205 3 (`28/31`, D139), and 2026-12-10 (`28/28`, D141: fresh takes for the seven Wwise-Vorbis slots, so the fallback rotates `35` oggs instead of `7`); the 866-ME2-ogg source archive was deleted 2026-12-11 (`0` active ME2 OGGs since D138), and the `2` `Lira!` callouts + `1` duplicate greeting of the 20261205 3 batch ship nowhere — the Clover call is the generic `"Hey, you."` (D142).
- **`Arivus_VO_over_Old_Hoxton`** (`dist/Arivus/Arivus_VO_over_Old_Hoxton.zip`, `tools/build_vo_mod.py --mod arivus`, `make -sC tools/pd2-las voices_arivus`): replaces Old Hoxton (`rb5`) via **`1,709`** numeric `.stream` files (`1,510` under `soundbanks/streamed/regular_vox/` + `199` under `soundbanks/streamed/robbers_mission_gen/`) — the same id-keyed route as Miranda, SuperBLT only, no BeardLib (his ledger carries no Wwise Vorbis ids, so there is no fallback to render; D154 moved him off the old `prefix="rb5"` `<Sounds>` pack). The pool is the `186` recorded take rows in `voice_lines_vox/big_table_hoxton.csv` from `references/voice/Arivus/` (the batches unpacked `2026-12-13`, archives deleted): the ids deal them round-robin per slot; `23` ids sit on slots that ship no take (`mark.generic`, `tech.generic`, `callout.exit`), `9` are left vanilla (the `drop.body` stealth shout, the owner's standing exclusion), `8` unclassified ledger rows name no slot, and of the `472` mission-bank ids `199` ship, `4` stay vanilla and `269` are community reference rows that ship nothing.
- **`Geralt_VO_over_Rust`** (`dist/Geralt/Geralt_VO_over_Rust.zip`, `tools/build_vo_mod.py --mod geralt`, `make -sC tools/pd2-las voices_geralt`): ships `196` Russian Ogg Vorbis takes from `references/voice/Geralt/` over Rust (`rb16`) via BeardLib `<Sounds>` + Lua `SoundManager` lifecycle fix. It covers `66` shared slots (incl. `mission.swat_van`, p42), `30` direct callout pools, and `170` event redirects. `198` take rows total (`196` shipped + `2` event-less `cop.drop` rows that ship no redirect); `4` source files remain unmapped. No takes outside the source folder are active. In-game verification is still pending.

The install contract lives in [`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md), and in each pack's own `README.txt` inside the zip. The retired shared-bank character `.stream` packs (`Geralt_VO_over_Rust_Stream`, `Arivus_VO_over_Hoxton_Stream`) were deleted in D89; Arivus is back on the id-keyed route under his standing pack name since D154 (the `char_*` shared-bank design stays retired).

### Slot rule: Call vs Follow & One slot, one clip

- `Call Hoxton` (`8` IDs) routes to `call_teammate.hoxton` (`Mira-Hoxton.mp3` `"Arivus!"` + `Mira-Hoxton (2).mp3` `"White boy!"` round-robin), `Call Rust` (`8` IDs) routes to `call_teammate.rust` (`Mira-Rust.mp3` `"Geralt!"`), and all remaining `Call <Name>` (`142` IDs) route to `call_teammate.hey_you` (2-take Mira `"Hey!"` pool from `references/voice/Miranda/`, D138/D142). `Follow` / `On me.` routes to `move.on_me` (2-take `"On me!"` pool from `references/voice/Miranda/`, D135).
- Every numeric ID routed to a slot plays that slot's clip. In `regular_vox`, all `11` previously `left_vanilla` IDs were resolved in D138 (`0` left vanilla). In `robbers_mission_gen`, all `202` Hila-exclusive IDs (`174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots) are active (`0` `left_vanilla` in the mission bank's ledger rows, D139/D151).

### Files

Miranda's regular and mission recording batches are complete (`robbers_mission_gen` `202/202` shipped). The Geralt bark-side recording plan (what still needs recording, one row per slot) was pruned on 2026-12-11: the tracked ledgers below are the sources a session plans from, and `MISSION_VO_ROUTE` scopes the mission bank. Since D151 the ledgers are the **only** takes input: the per-take `packs/` tables are retired. Since D152 the shared/ tables are deleted (the ledgers carry every column they had — the raw drafts are regenerated under gitignored `build/` on demand by `tools/transcribe_rust_whisper.py` and the member inventory by `tools/inventory_voice_references.py`, not kept twice), and every take's source, trim, wording and Whisper verdict lives on the ledger row that deals it.

| File | Role |
| --- | --- |
| [`big_table_clover.csv`](voice_lines_vox/big_table_clover.csv) · [`big_table_hila.csv`](voice_lines_vox/big_table_hila.csv) · [`big_table_hoxton.csv`](voice_lines_vox/big_table_hoxton.csv) · [`big_table_rust.csv`](voice_lines_vox/big_table_rust.csv) · [`big_table_sydney.csv`](voice_lines_vox/big_table_sydney.csv) | **The build input for every VO pack.** One row per (bank, id) — every bank a pack touches, mission banks included: Clover 306 (`robbers_mission_gen` archive), Hoxton 2,208 (1,550 `regular_vox` id rows + 472 `robbers_mission_gen` archive + 186 Arivus clip rows), Hila 1,156 (887 `regular_vox` id rows + 202 `robbers_mission_gen` id rows + 67 mission slot takes), Rust 1,513 (1,315 `id` rows — 1,085 `char_rust` + 230 mission — plus 143 `slot` and 55 `callout` rows), Sydney 1,310 = **6,493 rows** over the standardized **49 columns** (identity, the words, shipping, decisions, provenance, then files/numbers far right; the 1,379 community-sheet rows live in [`references/sheets/community_inventory.csv`](references/sheets/community_inventory.csv)). Each row states the exact take (`take_index`, `source_file`, `t_start`/`t_end`), how the id ships (`route`, `state`) and the BeardLib names (`event_ids`, `prefix`, `sound_id`, `group_id`, `ogg_name`); `kind` is `id` (a numeric-stream row), `slot` (a BeardLib take pool cycling a slot's ids) or `callout` (a BeardLib group answering its own event); the take-level columns (`clip_text`, `takes_note`, `whisper_transcript`, `duration_s`, `n_ids`, `example_id`, `avg_logprob`, `no_speech_prob`, `whisper_note`, `named_by`, `source_row`) are carried on the row that deals them. Read back by `tools/vo/ledger.py`; `tests/test_big_table.py` pins the counts ([`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md) §4 is the column contract). All three VO zips rebuild byte-identically from these rows. The `regular_vox` ids are Hila's pack-bank ids (0 appear in the community export — finding F1). |
| [`intent_audit.csv`](voice_lines_vox/intent_audit.csv) · [`intent_audit.md`](voice_lines_vox/intent_audit.md) | **Every pack slot read against its event.** One row per `regular_vox`/`robbers_mission_gen`/`callout.*` slot: its `event_ids`, the event name the reference sheet gives them, the English reference line, every Hila/Rust take, the takes Sydney speaks with the same token, a `verdict` (`match`, or `sarcasm`/`register`/`homonym`/`mismatch` with a reason) and a note. Generated by `tools/audit_intents.py` (`--check` fails when stale); the `.md` is the readable summary. The reading behind D147. |
| [`REFERENCE.md`](voice_lines_vox/REFERENCE.md) | The install contract, the `.stream` format contract, the rules and findings and the coverage table (moved here from the deleted workbook's `install`/`format`/README/coverage tabs). |
| `big_table_hoxton.csv` · `big_table_clover.csv` | **Look up Hoxton or Clover by numeric stream ID here:** one row per supplied WAV (`778` total), `community_line` beside the unchanged Whisper draft (`whisper_line`). Use the community mission sheet's `community_line` for 243 of the 244 matching IDs; Clover `87311280` is the exception (`FWB heat speech` is only a summary, so the full Whisper draft is the safe reading). Two Hoxton sheet lines (`52105353`, `58117371`) were specifically ear-verified by the owner; the other 241 sheet choices are owner-directed, not individually ear-verified. For 534 IDs without a sheet line, use the unverified Whisper draft. `notes` flags the heat speech and short unlabelled clips for ear-check. |
| `big_table_hila.csv` — `regular_vox` rows | Authoritative Miranda/Hila `regular_vox` takes + decoded ADPCM Whisper small verification (`184` pure Mira MP3 rows across all `85` slots: `159 MATCH`, `25 HOMOPHONE`, `48` round-robin pools, `0` ME2 OGGs). |
| `big_table_hila.csv` — `robbers_mission_gen` id rows | Hila-exclusive `robbers_mission_gen` ID mapping (`202` rows: `202` active = `174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots; `0` `left_vanilla=true` on the shipped ids, D139/D151). The 2 review-flagged community-sheet folds (`39508356`, `48755212`) moved to [`references/sheets/community_inventory.csv`](references/sheets/community_inventory.csv) (2026-12-14); they ship nothing. |
| `big_table_hila.csv` — `robbers_mission_gen` take rows | Authoritative `robbers_mission_gen` takes + decoded ADPCM Whisper small verification (`67` pure Mira MP3 rows across `41` `mission.*` slots, `17` round-robin pools: `58 MATCH`, `9 HOMOPHONE`; batch-3 + batch-4 takes + `2` reused batch-2 `Target-spotted!`). |
| `big_table_rust.csv` — `slot`/`callout` rows | Authoritative `198` Russian Geralt take rows (`197` `char_rust` + the `1` `mission.swat_van` row of the mission bank) + Whisper-small (`ru`) verification (`142` shared-slot takes across `66` slots + `55` direct callout takes across `30` groups, `170` unique event redirects; the `2` event-less rows of `cop.drop` are the 2026-12-10 phrase-matrix retirement and ship nowhere). Named-special kill pools: Cloaker ×5, Dozer ×7, Medic ×6, Shield ×3, Sniper ×4, Taser ×5. Machine mapping/transcript verification is provisional and not a substitute for listening or an in-game test. |
| `big_table_rust.csv` — `char_rust` id rows | Semantic slot mapping (`category` + `stream_id` + `named_by`, `1,085` rows across `75` of the `85` slots) from Whisper-small transcripts + audited manual overrides; awaiting in-game bank/event verification (D76). |

### Rules enforced by `tools/vo/` & `tests/test_vo_schema.py` (incl. the per-heister ledgers, `voice_lines_vox/big_table_*.csv`)

Run the full quality gate with `python3 tools/check_voice_lines.py` (row-level ledger validation + `tools/audit_intents.py --check` + the VO pytest suite).

- **Relational Option 5 hygiene:** UTF-8 without BOM, LF (`\n`) line endings only, pure RFC 4180 headers with no duplicate column names, explicit `true`/`false` booleans, standardized schemas (`SLOTS_SCHEMA`, `SOURCE_TRANSCRIPTS_SCHEMA`, `CORE_SCHEMA`, `BEARDLIB_SCHEMA`), and strict primary/foreign-key integrity verified offline in `tests/test_vo_schema.py`.
- **No names or Mass Effect terms:** `"Shepard"`, `"Commander"`, `"Commando"`, and `"thermal clip(s)"` are excluded/trimmed from all Hila/Miranda clips.
- **Level matching & bitexact builds:** clips target `-1.5 dBFS` peak (`+12 dB` / `-9 dB` bounds) with `ffmpeg -fflags +bitexact` and pinned ZipInfo timestamps for byte-identical ZIPs.
- **Coverage & gaps:** of Hila's `887` `regular_vox` IDs, `27` are Wwise Vorbis (`fmt 0xFFFF`, skipped on the `.stream` layer and covered by the bundled hybrid BeardLib `<Sounds prefix="rb21">` fallback: `35` `voicelines/mira_*.ogg` takes + `beardlib_sound_fix.lua` across `12` bark events), `0` belong to removed slots (`85 / 85` slots covered, D138), and `0` are `left_vanilla=true` -> **`860` `regular_vox` + `202` `robbers_mission_gen` = `1,062` `.stream` files** ship. See [the checklist](docs/pd2-las/in-game-checklist.md) for open in-game checks (including Rust's bank question O1).

## pd2-las: outfits and head packs

Builds PAYDAY 2 mod_overrides packages as Diesel `.model`/`.texture`/`.material_config`,
Wwise `.stream`, and BeardLib `<Sounds>` Ogg Vorbis (plus the `model_to_glb.py` glTF 2.0 exporter).
Retired L4D2/Skyrim/Geralt-v2/GLB builders and dead diagnostics were pruned (D115, D120, D127); what
remains builds and verifies the tracked packs below.
After unpacking the inputs, every builder runs in Python; no Source compile step, Blender, or running game is needed.

| Tracked pack (`dist/<group>/<name>.zip`) | Source archive | Builder | `make` target |
| --- | --- | --- | --- |
| `Geralt_Armor_over_Rust` — **head-only** replacement from the owner's XPS scene (D113): Geralt's armoured head over Rust's `g_head`, repacked into a 2048² atlas (`Miranda_Custom_over_Hila` was retired in D126 and its `.glb` pack in D127) | `references/characters/Geralt armor set.zip` | `tools/build_xps_head_mods.py` | `xps_heads` |
| `Miranda_over_Hila_v2` — **head-only** Hila replacement from the owner's Blender scene (`references/characters/Miranda.blend`, D124–D126): keeps `mat0` (`mtr_head`, skin-matched to `OfficeSuite_over_Bunny`) and the D118 atlases while re-sculpting `mat1` (`mtr_hair`) outward/backward so the long hair drapes outside Hila's collar and shoulders | `references/characters/Miranda.blend` → `references/miranda_v2/head_v2.json`, plus D118 XPS/eye textures and `references/honoka/L_3.dds` | `tools/build_miranda_v2_mod.py` | `miranda_v2` |
| `Miranda_over_Hila_v3` — v2's head geometry, skin-matched diffuse and neck fixes with the owner's `HMF_HED_PROMiranda_Face_Norm.png` face-normal tile (D137) | v2's tracked inputs plus `references/textures/HMF_HED_PROMiranda_Face_Norm.png` | `tools/build_miranda_v3_mod.py` | `miranda_v3` |
| `OfficeSuite_over_Bunny` — replaces the vanilla **Hop to It** outfit with the OfficeSuite body and FPS arms (D85; builds the intermediate body into `build/honoko2/dist/`, D103; the FPS arms are cut at the `Arm` joints and bound to the arm chains alone, as vanilla's are, D134) | `references/honoka/Honoka_DOAXVV_Secret_Reportout.dae` + `references/templates/ccmt_acc_bunny.7z` | `tools/pd2-las/build_bunny_body_mod.py` | `bunny` |
| `Miranda_Lawson_VO_over_Hila_Stream` — id-keyed Wwise IMA ADPCM `.stream` files named after Hila's voice-line ids in `soundbanks/streamed/{regular_vox,robbers_mission_gen}/`, plus an optional BeardLib `<Sounds prefix="rb21">` Ogg fallback for Wwise Vorbis IDs (install contract in [`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md)) | `references/voice/Miranda/` (the five recording batches unpacked `2026-12-13`; archives deleted; the 866-ME2-ogg provenance archive was deleted earlier; 0 active ME2 OGGs were shipped) | `tools/build_vo_mod.py --mod hila` over `wwise_ima.py` | `voices_stream` |
| `Arivus_over_Hoxton_v2` — Old Hoxton head replacement (`g_head_old_hoxton` across heist, menu and Safe House models) from the owner's Blender scene with D79 neck skirt, legacy `0xFFFFFFFF` geometry channels, shared `matgroup` preservation and `1.17x` rig rescale (D97, D101, D102) | `references/templates/Arivus Head BLEND.7z` → `references/arivus_v2/head_v2.json` | `tools/build_arivus_v2_mod.py` over `tools/build_joy_head_mods.py` | `heads_v2` |
| `Arivus_VO_over_Old_Hoxton` — id-keyed Wwise IMA ADPCM `.stream` files named after Old Hoxton's voice-line ids in `soundbanks/streamed/{regular_vox,robbers_mission_gen}/` (SuperBLT only; the BeardLib `prefix="rb5"` `<Sounds>` route retired in D154) | `references/voice/Arivus/` (the recording batches unpacked `2026-12-13`; archives deleted) + `voice_lines_vox/big_table_hoxton.csv` | `tools/build_vo_mod.py --mod arivus` over `wwise_ima.py` | `voices_arivus` |
| `Geralt_VO_over_Rust` — 196 Russian v2 takes as mono 44.1 kHz Ogg Vorbis over Rust (`prefix="rb16"`) via BeardLib `<Sounds>` plus `beardlib_sound_fix.lua` so XAudio buffers survive `Setup:unload_packages` into heists (D99) | `references/voice/Geralt/` + `voice_lines_vox/big_table_rust.csv` (D151: the ledger carries every take) | `tools/build_vo_mod.py --mod geralt` | `voices_geralt` |
| `Head_Menu_Icons` — the owner-edited blackmarket character-menu icons of the three head packs (`Arivus_over_Hoxton_v2`, `Miranda_over_Hila_v3`, `Geralt_Armor_over_Rust`) unpacked as standalone 128x128 `.dds` files (D140): a resource bundle, not a mod, so it installs nothing itself — and since D141 the three packs install these same bytes in-game | `references/textures/Head_Menu_Icons_Edited.zip` (the owner's edits, PR #148) | `tools/build_head_menu_icons.py` | `head_icons` |
| `InGameFolder` — the drop-into-the-PAYDAY-2-root bundle: the four asset packs under `assets/mod_overrides/` (Arivus v2, Geralt armour, Miranda v3, OfficeSuite over Bunny) and the three VO packs plus the OfficeSuite Bunny Forearm Fix under `mods/`; a pure repack of the seven tracked pack zips above (the forearm fix moves out of `OfficeSuite_over_Bunny.zip` into `mods/` per its own install instructions), so a fresh install is two copy steps instead of seven packs | the seven tracked pack zips in `dist/` (re-read, not rebuilt) | `tools/build_ingame_folder.py` | `ingame_folder` |

See `docs/pd2-las/HANDOFF.md` for in-game evidence.

### Status

Authoritative: `python3 tools/pd2-las/status.py` — read-only, no venv needed, one JSON object: the environment, every tracked pack (size, sha256, `make` target, whether the zip `is` what git tracks), the next command.

### Commands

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

### File map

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

### Do not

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
- Do not put dates or measurements in this file (`docs/pd2-las/HANDOFF.md`, `tools/pd2-las/MODLOG.md`, the packs' `BUILD_INFO.json`),
  nor a size, a hash or a test count in any document: `status` and `green` print them.
- Do not write commands, invariants or open work anywhere else: `AGENTS.md`
  and `docs/pd2-las/HANDOFF.md` point here, and a test keeps them from growing their own.

### Next

1. In-game checks (`docs/pd2-las/in-game-checklist.md`) still need a human with PAYDAY 2: the jewelry swap,
   the OfficeSuite palm cut and its first-person arms after D134, `Arivus_over_Hoxton_v2`'s rescaled envelope, `Miranda_over_Hila_v2`/`Miranda_over_Hila_v3`'s draped hair and face normal, `Miranda_Lawson_VO_over_Hila_Stream`'s D138/D139 expansion,
   and `Geralt_VO_over_Rust`. The XPS head (`Geralt_Armor_over_Rust`) and `Miranda_over_Hila_v2` were accepted in game (D119, D126); a rebuild of any pack reopens its checklist.

### Further reading

- The sibling pipelines (tools/pd2-port/, `tools/build_joy_head_mods.py`): [The PAYDAY 2 pipelines](#the-payday-2-pipelines)
- Why it is built this way: `docs/pd2-las/DECISIONS.md`; dated audits: docs/audits/; renders: `docs/renders/README.md`
- The tracked bytes, what was seen in game and when, dead ends: `docs/pd2-las/HANDOFF.md`
- LAS runtime contract and gotchas: `knowledge/games/payday-2/las-armor-skin-outfit.md`
- Retarget and matrix conventions: the `build_models.py` docstring, `retarget_maps`

## Source and reference archives

Character archives, reference PAYDAY 2 mods, voice packs and community sheets the build pipelines
read. Source archives and extracted inputs are grouped by what reads them; this index records their
provenance and build outputs. Packaged downloads are grouped under `dist/`, and previews with their
source provenance are in the [render index](docs/renders/README.md).

| Folder | What it is |
|---|---|
| `references/characters/` | the XPS sources of the two head-only packs (D113) plus `Miranda.blend` (D124) |
| `references/templates/` | the 2B rig donor models, vanilla PD2 unit templates, the Arivus `.blend`, and the Honoka Outfit-109 TMC archive |
| `references/textures/` | supplied head/eye/face-normal texture overrides (`old_hoxton_head_df.dds`, `Miranda_Eyes_Diff.zip`, `HMF_HED_PROMiranda_Face_Norm.png`), the 128-byte character icon header, the owner-edited menu icons (`Head_Menu_Icons_Edited.zip`), and reference head/render assets (`stylized_anime_female_head.glb`, `image-4.png`) |
| `references/honoka/` | the DOAXVV Collada export and the DDS garment/override textures `build_honoko2_dae.py` reads |
| `references/voice/` | the packs the two VO routes copy containers, tables and clips from |
| `references/sheets/` | the community voice-line sheets, held as the full exports, plus `community_inventory.csv` — the ledgers' 1,379 `kind=sheet` rows moved here (2026-12-14) |
| `references/arivus_v2/` | the owner's v2 Arivus head, re-sculpted from the Blender scene |
| `references/miranda_v2/` | the owner's v2 Miranda head digest, re-sculpted from `Miranda.blend` |

This directory is a provenance shelf as much as an input shelf: nothing in it is generated by this
repository, and every pack in `dist/` is rebuilt from it, so a file that leaves the tree leaves the
record. The audit that sorted it — what is read, what was removed on 2026-11-26 and why, and what a
move costs — is `docs/audits/2026-11-26-references-inventory.md`. Later sweeps removed the retired
routes' inputs (the L4D2 outfit, the Geralt port and its v2 NIF, the deleted packs' beard/eye textures,
the `2b.rar` archive [D92/D117], the glasses prop set, and the retired ARIVUS/Marine voice packs); the
tracked packs in `dist/` and their builders keep what follows.

### `references/characters/` — 19 MB

| Archive | Source Format | Consumed By | Outputs in `dist/` |
|---|---|---|---|
| `Geralt armor set.zip` | The XPS Geralt armour set: source meshes/textures the head is cut from | `tools/build_xps_head_mods.py` (`xps_heads`) | `dist/Geralt/Geralt_Armor_over_Rust.zip` |
| `Miranda Lawson Custom Outfit.zip` | The XPS Miranda Lawson custom outfit: source meshes/textures the head is cut from | `tools/build_miranda_v2_mod.py` (`miranda_v2`), `tools/build_miranda_v3_mod.py` (`miranda_v3`), `tools/build_xps_head_mods.py` (`build_miranda_custom`) | `dist/Miranda/Miranda_over_Hila_v2.zip`, `dist/Miranda/Miranda_over_Hila_v3.zip` |
| `Miranda.blend` | Owner's Blender 5.1 scene of Miranda's `g_head` with re-sculpted lower hair draped outside Hila's collar and shoulders | `tools/pd2-las/miranda_v2_from_blend.py` → `references/miranda_v2/head_v2.json` → `tools/build_miranda_v2_mod.py` (`miranda_v2`), `tools/build_miranda_v3_mod.py` (`miranda_v3`) | `dist/Miranda/Miranda_over_Hila_v2.zip`, `dist/Miranda/Miranda_over_Hila_v3.zip` |

### `references/templates/` — 55 MB

| Archive | Purpose | Consumed By |
|---|---|---|
| `2b/2b.model`, `2b/fps_2b.model` | Tracked third-person and first-person Diesel `.model` skeleton/container donors extracted from the 2B LAS reference (restored in D117; `2b.rar` itself stays deleted) | `tools/pd2-las/extract_2b.py`, `tools/pd2-las/build_models.py`, `tools/pd2-las/build_honoko2_dae.py` → `dist/Miranda/OfficeSuite_over_Bunny.zip` |
| `Outfit for Honoka-109-1-1-1628020933.zip` | Original DOAXVV "Secret Report" TMC/TMCL skinning archive (`Honoka_DOAXVV_Secret_Report.tmc`), restored in D117 | `tools/pd2-las/build_honoko2_dae.py` (`SOURCE_ZIP`) → `dist/Miranda/OfficeSuite_over_Bunny.zip` |
| `Heister - FPS Gloves in TPS 2.zip` | Reference heister third-person & Safe House `.model` templates (`npc_criminal_female_1.model`, `npc_criminal_bonnie.model`, `npc_criminal_sydney.model`, `npc_criminal_female_chill.model`, `npc_criminal_bonnie_chill.model`, plus the Joy, Wild and Max units) | `tools/build_xps_head_mods.py` (`build_head_mods`) |
| `npc_criminals_ecp_female.7z` | Reference Hila `mod_overrides` unit (H3H3 collaboration heister, DLC folder `ecp`): `npc_criminal_ecp_female.model` / `_menu.model`, both `.object`s and `mtr_criminal_ecp_female[_cc].material_config`; her hair is `g_hair_mask_off` / `g_hair_mask_on` and her head `g_head` carries two atoms | `tools/build_joy_head_mods.py` (`ensure_hila_extracted`), called by `tools/build_xps_head_mods.py` |
| `npc_criminals_suit_1.7z` | Vanilla Old Hoxton shared-suit unit folder (user game extract 2026-11-24, DieselBundleViewer): cooked DODB `npc_criminals_suit_1.model`, `npc_criminals_suit_menu_1.model` (byte-identical to the heist one), the `.object`s and `mtr_old_hoxton[_cc].material_config`, per-heister `.unit`s | `tools/build_joy_head_mods.py` (`build_arivus_hoxton_mod`) → `dist/Arivus/Arivus_over_Hoxton_v2.zip` |
| `Arivus Head BLEND.7z` | Owner's Blender 4.2 scene (`Arivus Head GLB/Untitled.blend`) re-sculpting the Arivus crown and back of skull, bundled with the archived v1 GLB/DDS baseline (`Arivus Head GLB/arivus_head_over_old_hoxton.glb`) | `tools/pd2-las/arivus_v2_from_blend.py` → `references/arivus_v2/head_v2.json` → `tools/build_arivus_v2_mod.py` → `dist/Arivus/Arivus_over_Hoxton_v2.zip`; `tests/test_arivus_v2.py` |
| `ccmt_acc_bunny.7z` | Vanilla **Hop to It** (`player_styles.bunny`) outfit folder (`units/pd2_dlc_ccmt/characters/ccmt_acc_bunny/`): the five third-person body `.model`/`.object`/`.unit` variants (`female_average`, `female_fat`, `male_average`, `male_big`), first-person `ccmt_acc_fps_bunny_male`, `shared_materials/ccmt_acc_bunny[_fps].material_config`, outfit `.dds` textures and `bunny.dds` menu icon | `tools/pd2-las/build_bunny_body_mod.py` → `dist/Miranda/OfficeSuite_over_Bunny.zip` (D85) |

### `references/textures/` — 29 MB

| File | Purpose | Consumed By |
|---|---|---|
| `Miranda_Eyes_Diff.zip` | User-supplied 256×256 RGB PNG (`Miranda_Eyes_Diff.png`, PR #101) overriding `HMF_HED_PROMiranda_Eye_Diff.png` on `24_MirandaEyes` UVs: crisp blue iris detail and upper-left catchlights (3,622 modified texels inside `x: 96..158, y: 87..170`) | `tools/pd2-las/xps_head_plans.py` (`MIRANDA_CUSTOM.texture_overrides`) → `tools/build_miranda_v2_mod.py`, `tools/build_miranda_v3_mod.py`, `tools/build_xps_head_mods.py` → `dist/Miranda/Miranda_over_Hila_v2.zip`, `dist/Miranda/Miranda_over_Hila_v3.zip` (D118) |
| `HMF_HED_PROMiranda_Face_Norm.png` | User-supplied custom Miranda face normal-map tile overriding `HMF_HED_PROMiranda_Face_Norm` in the v3 head atlas (D137) | `tools/build_miranda_v3_mod.py` → `dist/Miranda/Miranda_over_Hila_v3.zip` |
| `old_hoxton_head_df.dds` | The user's supplied 2048×2048 DXT5 edit of the Arivus head/hair atlas (not vanilla Hoxton UVs), and the current build input. The 2026-11-28 upload supersedes the `old_hoxton_head_df(1).dds` retouch: 73,493 texels (1.75%) repainted inside one face box, softer and warmer skin with lighter brows, every other texel and the alpha cutout untouched. The name is older than the file — the *first* edit once carried it and was removed on 2026-11-26 — so trust the sha256 (`c1397b75…`), not the name. | `tools/build_joy_head_mods.py` (`build_arivus_hoxton_mod`): preserves the supplied base-level BC3 blocks and builds cutout-aware mips for `dist/Arivus/Arivus_over_Hoxton_v2.zip` |
| `icon_header_128x128_bgra8.dds` | A 128-byte DDS header, no pixels: the header the earlier reference Joy icon carried, which every head pack's 128x128 character icon is written under (extracted once from `Ada Wong over Joy.7z` on 2026-11-27, D91; the archive and one-off extractor are gone, D120) | `tools/build_joy_head_mods.py` (`ICON_HEADER`); `tools/build_xps_head_mods.py` |
| `Head_Menu_Icons_Edited.zip` | The owner's edited blackmarket character-menu icons of the three head packs — `Arivus_over_Hoxton_v2.dds`, `Geralt_Armor_over_Rust.dds`, `Miranda_over_Hila_v3.dds` — as single-level 128x128 DXT5 DDS files (the packs' own icons were uncompressed BGRA8; PR #148) | `tools/build_head_menu_icons.py` → `dist/Icons/Head_Menu_Icons.zip` (D140); the head packs' builders install the same bytes in-game (D141) |
| `stylized_anime_female_head.glb`, `image-4.png` | Owner-supplied stylized female `.glb` mesh and reference image kept on the provenance shelf | Provenance / reference (no tracked pack reads them today) |

### `references/honoka/` — 13 MB

| honoka/ | What it is |
|---|---|
| `Honoka_DOAXVV_Secret_Reportout.dae` | the Collada export `build_honoko2_dae.py` reads: the costume's meshes plus the collar-clip and hand-cut edits the OfficeSuite body is built from (3,623 KB) |
| `L_3.dds`, `L_4.dds`, `L_7.dds`, `L_8.dds`, `L_14.dds`, `L_15.dds`, `L_17.dds`, `L_23.dds`, `L_24.dds` (12 files) | the diffuse/normal pairs `build_honoko2_dae.MAT_TEXTURE_SOURCES` reads for the body, suit, panties, bra, shoes and jewelry slots (7.49 MB) |
| `Tex_07(L_7)3.dds` | the diffuse override for `L_7`: black jacket over a light shirt (D44/D45), same UVs as `L_7` (1,024 KB) |
| `Tex_23(L_23)2.dds` | the jewellery diffuse override, updated 2026-11-18 (D50): gold jewellery texture (1,024 KB) |

Unpacked Honoka sources read by `build_honoko2_dae.py`; findings in `docs/pd2-las/honoka-tmc-format.md`.

### `references/voice/` — approximately 222 MiB

| Archive | What it is | Consumed By |
|---|---|---|
| `references/voice/Miranda/` | Purpose-authored Miranda takes — the five recording batches unpacked into one folder (2026-12-13, archives deleted; every file renamed `<slot>.<take_index>.<text>.mp3` on 2026-12-14, the 6 files no ledger row cites as `unmapped.<original>`): LAWSON (batch 1, 36 MP3s; `36/36` used) for slots the ME2 barks did not cover; 2026.12.05 (batch 2, 46 mono 44.1 kHz MP3s under `Mira/`; `43/46` used: restores all 18 previously removed Hila slots and upgrades 9 ME2 slots (D135), plus 2 `Target-spotted!` takes reused in mission takes (D138)); 20261205 2 (batch 3, 112 mono 44.1 kHz MP3s, SHA-256 `9ff1bd97…`; `112/112` used: `75` `regular_vox` + `37` `robbers_mission_gen`: eliminates all remaining ME2 OGGs and `regular_vox` `left_vanilla` IDs and adds `146/202` mission `.stream`s (D138)); 20261205 3 (batch 4, 31 mono 44.1 kHz MP3s; `28/31` used: closes the remaining `56` `robbers_mission_gen` IDs (`202/202` active, D139); its `2` `Lira!` callouts and `1` duplicate greeting stay unused per D142); 2026-12-10 (batch 5, 28 mono 44.1 kHz MP3s; `28/28` used: fresh takes for the seven Wwise-Vorbis slots the `.stream` layer cannot replace (D141)) | `tools/vo/hila.py` (`MIRA_DIR`) via `tools/build_vo_mod.py --mod hila` |
| `references/voice/Arivus/` | Russian Arivus sources for Old Hoxton — `ARIVUS VOICE (PAYDAY 2).zip` + `Arivus 2026.12.12.7z` + `Arivus 2026.12.12 2.7z` unpacked into one folder (2026-12-13, archives deleted; every file renamed `<slot>.<take_index>.<text>` on 2026-12-14, the 109 files no ledger row cites as `unmapped.<original>`). The Hoxton ledger identifies each selected member. | `tools/build_vo_mod.py --mod arivus` |
| `references/voice/Geralt/` | Active Russian Geralt source — 189 MP3s: `Geralt-Over-Rust VO v2.zip`'s 187 plus 2 old-batch `civ.down` variants, unpacked 2026-12-13 (both Geralt archives deleted; every name of the superseded `GERALT VOICE (PAYDAY 2).zip` is present but its 2 unique files sit unmapped, so no superseded audio is active; every file renamed `<slot>.<take_index>.<text>.mp3` on 2026-12-14, the 4 files no ledger row cites as `unmapped.<original>`). The pack ships 196 routed takes (198 take rows; the 2 `cop.drop` takes ship nowhere by the 2026-12-10 phrase matrix; 4 source files remain unmapped); take/event assignments are provisional and still need listening and in-game verification. | `tools/vo/geralt.py` (`GERALT_DIR`) via `tools/build_vo_mod.py --mod geralt` → `dist/Geralt/Geralt_VO_over_Rust.zip` |
| `Rust.7z.001`–`.003` | Primary Rust reference WAV archive (1,085 `char_rust` + 230 `robbers_mission_gen`); renamed from `Rust-20261204T164847Z-1-001.7z.NNN` (2026-12-14, same bytes) | the Rust rows of [`big_table_rust.csv`](voice_lines_vox/big_table_rust.csv) (`ref`/provenance columns of the ledger; no tool rebuilds them) |
| `Sydney.7z.001`–`.003` | Primary Sydney reference WAV archive (1,078 `char_sydney` + 232 `robbers_mission_gen`); renamed from `sydney-20261204T164843Z-1-001.7z.NNN` (2026-12-14, same bytes) | the Sydney rows of [`big_table_sydney.csv`](voice_lines_vox/big_table_sydney.csv) (`ref`/provenance columns of the ledger; no tool rebuilds them) |
| `Hila.7z.001`–`.002` | Primary Hila reference WAV archive (887 `char_hila` + 202 `robbers_mission_gen`); renamed from `Hila-20261204T164856Z-1-001.7z.NNN` (2026-12-14, same bytes) | the Hila rows of [`big_table_hila.csv`](voice_lines_vox/big_table_hila.csv) (`ref`/provenance columns of the ledger; no tool rebuilds them) |
| `Hoxton.7z.001` | Supplied Hoxton reference audio (472 `Hoxton/<numeric id>.english.wav` members); moved from the repository root on 2026-12-05, SHA-256 `58c503cc2d4be238862a7c8beb33ea06cb61b05570dad9885abccab60e1d9db6`. All members passed `py7zr`'s `testzip()`. | the Hoxton rows of [`big_table_hoxton.csv`](voice_lines_vox/big_table_hoxton.csv) (machine drafts carried on the ledger rows; no pack routing change). |
| `Clover.7z.001` | Existing supplied Clover reference archive (306 WAV members; `py7zr` integrity test passed). Earlier VO docs incorrectly said no Clover archive was present. | the Clover rows of [`big_table_clover.csv`](voice_lines_vox/big_table_clover.csv) (machine drafts carried on the ledger rows; no pack routing change). |

SHA-256 identity record of the supplied voice archives (of the compressed parts, not the WAVs;
`*.7z.001` for single-volume archives):

```text
Rust .001    d9cd817cc6286269bf3eeed17c5c2b67d6b6913736dc5b11231317d96ec630a3
Rust .002    1293f396522811f90373f9a24241240f9790e93ed170ed984b408901dc7bce99
Rust .003    39db8a65eff1a0a3744f7800dc04c72b4ce0a182e2dc9bb94d623e6cc4e5a248
Sydney .001  6635d51058195d95114de29db1573613c12e1098638b27ac4ba5834d2893989b
Sydney .002  c10100a687b12dd349e7c317518f3541e2c1683a2f0c011ce981abacc6050fd0
Sydney .003  2691d18677246e441fe84ba33a0904d594c57c6a89129ae13c78027002a2020a
Hila .001    6c0c4c35ab8e72645c36897c2d409427fd5b7871a3813144984501a11a6084fa
Hila .002    6bee99517bce2801496e89acfca5d896dd4711aabdde312473aff0a71cb347c5
Hoxton .001  58c503cc2d4be238862a7c8beb33ea06cb61b05570dad9885abccab60e1d9db6
Clover .001  30d5950c046e94e50af56c3e24fc1ae8e6344371c8d46f01c580d38f8ed68a1a
```

### `references/sheets/` — 2.3 MB

The raw community voice-line sheets are retained here intact as upstream provenance (D81). The raw
exports are the inputs the per-id ledger rows were compiled from; the per-id links stay on the
ledgers (`sheet_id`, `sheet_text`, `community_line`), and the 1,379 community-sheet rows the ledgers
used to carry are now `community_inventory.csv` — one row per kept sheet line (`heister`, `bank`,
`stream_id`, `community_line`, `sheet_note`, `sheet_needs_review`), moved out 2026-12-14.

| File | What it is |
|---|---|
| `PAYDAY 2 Sound files - regular_vox.csv` | Raw upstream `regular_vox` export (20,404 rows); the pruned Hoxton + Clover rows are the `kind=sheet` folds in the ledgers |
| `PAYDAY 2 Sound files - robbers_mission_gen.csv` | Raw upstream `robbers_mission_gen` export (5,499 rows); the pruned 5-heister + primary-archive mission rows are the `kind=sheet` folds in the ledgers |
| `PAYDAY 2 Sound files - char_sydney.csv` | Raw upstream `char_sydney` export: 1,037 rows, all complete, every one Sydney |
| `Payday 2 Voiceline IDs - Heister Voice IDs.csv` | The community callout sheet (`g01`–`g92`, `p01`–`p28`, `v04`/`v08`/`v23`/`v32`, the drill and pager lines) — the raw provenance for the heister callouts |
| `Syndey Voicelines.docx` | Word export of the Sydney sheet with **two tables**: `char_sydney` (1,077 distinct ids against the CSV tab's 1,037) and Sydney's `robbers_mission_gen` chatter (224 ids) (D88) |
| `Soundbanks.7z.001` | The game's Wwise Soundbanks dump — the `.bnk` bank files (`143` of them) held as a single 7z volume; the bank/event inventory the id work reads |
| `char_hila.bnk` · `char_rust.bnk` · `char_sydney.bnk` | User-uploaded character banks (2026-12-14, PR #185) — **header-only stubs** (48 B: `BKHD` only, no `DIDX`/`HIRC`/`DATA`); kept for provenance, unusable for id/event diagnosis — the real banks are in `Soundbanks.7z.001` |

### Notes on specific inputs

**Game input (Old Hoxton / Arivus head pack):** `dist/Arivus/Arivus_over_Hoxton_v2.zip` replaces the
`g_head_old_hoxton` drawable of the **shared suit model**, built from `references/templates/npc_criminals_suit_1.7z` — the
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
`Honoka/location` (a `Location$` shell artifact), a duplicate of Hila's `regular_vox` sheet (`hila_regular_vox.csv`), the superseded first Arivus atlas under the `old_hoxton_head_df.dds` name (in git history; the
2026-11-28 upload reuses that path for different bytes) and the retired `Honoko4` suit diffuse
`Tex_07(L_7) 2.dds` — and moved everything else into the six folders above. On 2026-11-28, the retired
Arivus v1 ped archive (`characters/1581859199_135363.rar`) was removed along with the v1 pack and GLB
export (`docs/pd2-las/DECISIONS.md`, D101). On 2026-11-29 the retired routes' inputs were removed with
their packs: the L4D2 outfit archive, the Mass Effect 2 romance archive, the Witcher 3 Geralt port and
its v2 No Beard NIF, the tracked Glasses and EYE_Diff textures, the beard/head DDS pairs, the 2B LAS
reference (D92), the Outfit-109 zip, the ARIVUS/Marine Rust voice packs and the head packs' inputs the
XPS scenes replaced. Git history keeps them all.

### Primary character voice references (2026-12-04)

The user-designated primary **audio** references for Rust, Sydney, and Hila are the corresponding
archives in `references/voice/`: `Rust.7z.001`–`.003`, `Sydney.7z.001`–`.003`, and `Hila.7z.001`–`.002`
(renamed 2026-12-14 from the dated `…-20261204T…-1-001.7z.NNN` names; same bytes).
Keep all parts together. On 2026-12-04, `Tokoyami Hila.7z`, `Houston.7z.001`, `Bodhi Voicelines.zip`,
and duplicate root copies of `Rust-*.7z.001`/`.003` were pruned to scope VO data strictly to the 5
active heisters (**Hoxton, Hila, Rust, Sydney, Clover**).
On 2026-12-05, `Hoxton.7z.001` and `Clover.7z.001` were also inventoried and transcribed with
Whisper small; their numeric IDs and machine draft lines are in
[`voice_lines_vox/big_table_hoxton.csv`](voice_lines_vox/big_table_hoxton.csv) and
[`voice_lines_vox/big_table_clover.csv`](voice_lines_vox/big_table_clover.csv) (the Hoxton/Clover rows).
The [`voice_lines_vox/big_table_*.csv`](voice_lines_vox/big_table_hoxton.csv) ledgers are the
secondary source of truth for consolidated VO working data, subordinate to these recordings;
individual rows remain subject to verification. The member inventory lives in the ledgers'
archive/provenance columns; the install contract, format contract and findings are in
[`voice_lines_vox/REFERENCE.md`](voice_lines_vox/REFERENCE.md). They are
reference audio, **not** replacements for the separate Miranda/Geralt clip sources used by builders.

## Cloning

This is a heavy checkout by design: about 73 MB of built packs under `dist/`, ~174 MB of source
archives under `references/` (the only copy of some of them), and ~30 MB of archived renders, so
`.git` is around 284 MB with no Git LFS. Two ways to pay less:

```sh
git clone --filter=blob:none https://github.com/Man1nWhite/universal-modder   # blobs on demand
git clone --depth 1 https://github.com/Man1nWhite/universal-modder            # one commit only
```

Agents that only need the toolkit, the knowledge base and the skills can go further and skip the
packs and archives with a sparse checkout (`git sparse-checkout set --no-cone '/*' '!/dist' '!/references'`),
then read [pd2-las: outfits and head packs](#pd2-las-outfits-and-head-packs) before rebuilding anything.
`tests/test_repo_weight.py` stops a new file over 25 MB from being committed unnoticed.

## Installing

Upstream's plugin, marketplace and extension commands install upstream, which has none of the above. To work
on this fork, clone it and start the agent inside the clone.

| In a clone | reads |
|---|---|
| Claude Code 2.1.277 or later, Codex, Cursor, Copilot, OpenCode | `AGENTS.md` |
| Gemini CLI | `GEMINI.md`, which is the one line `@AGENTS.md` |

Skills are in `skills/`, copied to `.agents/skills` and `.claude/skills` where the harnesses look. MCP
config is in `.mcp.json`, `.codex/config.toml`, `.cursor/mcp.json`, `.vscode/mcp.json`,
`gemini-extension.json` and `opencode.json`.

## Licence

The **code, skills, knowledge base and documentation** are MIT licensed ([`LICENSE`](LICENSE));
credits are in upstream's README. That grant covers what this repository authored, not the
third-party material it carries as build input and as deliverables: the archives under
`references/`, the game-derived meshes, textures and voice lines inside the ZIPs under `dist/`,
and the archived captures under `docs/renders/` remain the property of their creators and are
here at the owner's call. [`NOTICE.md`](NOTICE.md) says which is which and points at the
per-archive provenance table in [Source and reference archives](#source-and-reference-archives).
