# HANDOFF — where the pd2-las packs stand

> **Start at [`README.md`](../../README.md).** Commands, status, the file map,
> the invariants and the open work are written there and nowhere else. This page is the state a person has
> seen: which bytes were in game and when, and which approaches are dead ends. It gives no commands and
> keeps no work queue.

## Tracked packs

Which bytes are tracked is not written here. `make -sC tools/pd2-las status` prints each pack's size and sha256
and whether the zip is what git holds; `dist/<character>/<name>.zip.sha256` is the hash itself.

Rebuildable packs use fixed timestamps and a declared numeric code path.

The DOAXVV "Secret Report" outfit is built from the Collada `.dae` by `build_honoko2_dae.py` into the
body that `build_bunny_body_mod.py` packs as `OfficeSuite_over_Bunny`; the LAS pack it used to ship,
`OfficeSuite`, was retired on 2026-11-28 (D103), and the body now lands in `build/honoko2/dist/`
untracked, built on demand. CI rebuilds the bunny pack and verifies its bytes. Two earlier builds of the same source
were removed at the user's direction and stay reachable through git history: the TMC-only build, dropped
once the `.dae` pack proved the better one (D40), and `Honoko2`, `Honoko3` and `Honoko4` — the base,
5%-slim and alternate-suit siblings — dropped so that only `OfficeSuite` is worked on from then on (D57).
The in-game captures of 2026-11-15 are of `Honoko2`; they are kept as the record of that build and of what
the outfit looked like before the fit and colourway changes below.

`OfficeSuite` applies the user's revised third colourway (black jacket, light shirt,
`references/honoka/Tex_07(L_7)3.dds`, D45/D46), updated jewelry diffuse (`references/honoka/Tex_23(L_23)2.dds`),
and waist/hip/cuff fit adjustments (D50). It carries the 5% bone-anchored slim (`_slim_groups`, D42) and the
layer-clearance pass with the trimmed shadow caster that answer the 2026-11-15 neck and chest close-ups (D44).
Earlier user-supplied captures show `OfficeSuite` prior to the jewelry texture update. It also ships a
first-person arms unit (D53): the same slim/cleared arms, registered with an `fps_unit` and depth-scaled
materials, and no head. Its hands are cut on the plane where the palm begins — through the PD2 `Hand` joint,
perpendicular to the palm, 3.98° off the forearm axis — in the third-person body, the shadow caster and the
first-person arms; the triangles that cross it are split rather than dropped, the rim is capped, and the
plane itself is back on the crease (`PALM_EXTEND_CM` / `palm_cut.extend_cm` 0.0): D70 reverted the
D62/D63/D65 extensions after the user saw skin at the glove cuff, so no arm skin is kept past where
the palm begins. It registers `own_hands`, not the glove adapter: no default glove unit spawns, so
the outfit's body has no hands by default, and a glove the player picks by name is what puts hands on
it (D60). The adapter D59 registered is what put a vanilla bare-forearm band at the wrist in game.
The cut on the crease leaves a capped end above the glove — the gap D62 was meant to fix and D70
knowingly restores — so the sleeve ends read as sleeve, cuff and jewellery cuff with no hands of
their own. The 2026-11-15 captures predate both the arms unit and the cut; the D59, D60, D62, D65 and
D70 builds are the ones seen in game at the wrist, and the first-person arms have not been seen in a
build with the current cut.

D75 is the answer to the wrist the 2026-11-26 first-person captures showed standing through a dress
glove's cuff: after the slim, a `_wrist_pass` hands the distal forearm's weight to `ForeArmRoll` on
vanilla Sydney's own curve, blends the last 2.6 cm of wrist skin up to 0.30 of `Hand`, tucks that
stretch 0.35 cm inwards, and re-centres the ring the cut leaves on the palm's axis (it was 0.28 cm off
on the left wrist, 0.54 cm on the right, which is what the retarget's per-segment fit costs). The cut,
the bracelet and the registration are unchanged; the pass records itself in `BUILD_INFO.json` under
`wrist`. Posed against Sydney's, Joy's and Clover's own gloves the worst sector of skin outside a cuff
fell from +2.7/+3.2/−2.6 mm to +1.6/−1.8/−5.5 mm. `OfficeSuite` carries it. The D75 bytes have not been
seen in game: the two packs they were first measured on — the native `OfficeSuite_Miranda_Romance_over_Hila`
override (D82) and `OfficeSuite_Head` (D83) — were both retired on 2026-11-26.

`Arivus_over_Hoxton_v2` (`tools/build_arivus_v2_mod.py`, `references/arivus_v2/head_v2.json` from
`references/templates/Arivus Head BLEND.7z`, packaged by `build_arivus_hoxton_mod`) replaces Old
Hoxton's head — the `g_head_old_hoxton` drawable inside the shared suit model (`npc_criminals_suit_1.model`
+ `npc_criminals_suit_menu_1.model`, plus `npc_criminals_suit_chill.model` for the Safe House) — with the
owner's re-sculpted Blender scene of the Arivus head and hair (crown and back of skull adjusted by up to
0.68 cm above z 168.6 cm, preserving the D79 neck skirt at z 148). It overrides the four
`shared_textures/old_hoxton_head[_p_]df/_nm` textures with the user-supplied 2048 BC3 atlas
(`references/textures/old_hoxton_head_df.dds`, opaque skin top half, cutout hair bottom half) and rewrites
the head as two atoms (D128): opaque face/eyes/teeth on vanilla's contoured `mtr_head`, and cutout hair
on `mtr_hair` with `ALPHA_MASKED` + `alpha_ref 0.05`. This is the same material split that fixed Geralt's
missing behind-wall head outline; the previous single masked atom could not participate in the contour
pass. The earlier v1 pack, its GTA SA Random4 `.dff` source archive, and the standalone GLB interchange
pack were retired on 2026-11-28 (D101). On the same date, the
user reported a PAYDAY 2 startup access violation (`load_packages()` at `lib/setups/menusetup.lua:76`) on
the initial v2 build; D101 fixed all three `.model` defects in `patch_female_heister_model` /
`build_arivus_hoxton_mod`: (1) re-encoding all 41 unpatched `DODB` v1 `GEOMETRY` sections in `suit_1` and
`suit_menu_1` to legacy `0xFFFFFFFF` channel headers, (2) preserving shared `MATERIAL_GROUP` `id=29`
(`[mtr_hair, mtr_head]`) for its 16 sibling drawables and setting `g_head_old_hoxton`'s atom
`material_id=1`, and (3) applying `bone_offset=1` on `npc_criminals_suit_chill.model` whose `SkinBones`
prepends `Hips` at slot 0. In-game testing the same day confirmed the startup crash was resolved and
showed `a_head` visor hats and sunglasses floating around an undersized head (`15.09` cm legacy `0.8325x`
shrink); D102 added `fit_positions_to_old_hoxton` (`1.17x` uniform head scale anchored onto vanilla Old
Hoxton's `(0.00, 15.40, 174.54)` eyeball midpoint with a smooth collar blend onto the `z = 148` skirt).

## Seen in game

What a person has reported from the game, by date. Only the user has run the game; the screenshots are the
user's, and "no record" means that nothing in the repository says anyone looked.

`runtime_verified` in a pack's `BUILD_INFO.json` is a constant its builder writes, and it is `false` in every
pack that has one. The flag does not say whether the tracked bytes were in game. This table does.

| Pack | Last seen in game | Were those the tracked bytes? |
| --- | --- | --- |
| `Miranda_L4D2_LAS` (**retired 2026-11-28, D104; its model outlived it as the over-Hila head's build input, and the whole L4D2 line was deleted on 2026-11-29**) | no record | — (the outfit was never heard back on in game) |
| `Geralt_over_Rust` (split head D108; beard colour D109 → 0.45 in D112; hair levels remap + orthonormal tangent frame D111, re-cut darker in D112; **deleted 2026-11-29**) | 2026-11-28, the user's in-game screenshots and report: the head has no wall outline and the beard reads as a bright speckled mass. 2026-11-29: in-game frames of the split-head build — face, hair, beard, sunglasses and suit all draw, so the split is confirmed, but the beard read as frost; then five more screenshots, the owner's one-line verdict **"Pretty bad"** | **no** — those frames are the PR #96 bytes (the D111/D112 build has never been in game); those bytes are gone from `dist/` as of 2026-11-29; git history keeps them |
| `Geralt_over_Rust_v2` (user screenshots; variant/hash unknown; **deleted 2026-11-29**) | 2026-11-28, character-menu close-ups show triangular neck/collar faceting and texture patches | **no** — screenshots do not identify the installed ZIP/hash; the corrected variants (v2.a/v2.b) also removed and never retested |
| `Geralt_over_Rust_v2.a` (Long Pony Tail; **deleted 2026-11-29**) | no record of the corrected 2026-11-28 bytes | — never in game; the variant/build audit it pointed at is gone with it (git history) |
| `Geralt_over_Rust_v2.b` (Short Pony Tail; **deleted 2026-11-29**) | no record of the corrected 2026-11-28 bytes | — never in game; the variant/build audit it pointed at is gone with it (git history) |
| `Geralt_Armor_over_Rust` (XPS scene, head only, D113) | 2026-11-29, the owner's in-game screenshots of the head in heists and the menu, with and without `a_head` sunglasses: the head, its white hair, its beard, the scar and the eye colour all read correctly — **accepted, done** | **yes** — the frames are this pack's tracked bytes (`9f7f6ad4…`), and the owner's verdict on this build is *done* |
| `Miranda_Custom_over_Hila` (XPS scene, head only, D113; card art and lash cutout re-cut, D114; raven-black matte hair and the supplied eye diffuse, D118; **deleted 2026-12-01, D126**) | 2026-11-29, the first build read *relatively normal* ("С Лоусон относительно нормально") with two defects — the hair glared and the lashes drew as "просто черные крылья"; 2026-11-30, the owner's five in-game menu frames of the re-cut build: black hair with visible strand separation and no wet-plastic glare, lashes drawn as strands, blue irises with catchlights, sunglasses seated on the face — **accepted, done** | **no** (deleted from `dist/` on 2026-12-01 in favour of `Miranda_over_Hila_v2`, D126; the intermediate still builds under `build/xps_heads/` for v1/v2 regression tests). The 2026-11-30 captures were pruned as retired-build evidence |
| `Miranda_over_Hila_v2` (Blender scene `references/characters/Miranda.blend`, D124; `OfficeSuite_over_Bunny` skin-tone match + neck/collar hair clearance, D125; neck tone and normals levelled, D137) | 2026-11-30, first build showed darker/cooler head-neck skin and left hair collar clipping; 2026-12-01, the owner's in-game menu screenshot of the D125 build wearing `OfficeSuite_over_Bunny`: face/neck skin tone matches Honoka's chest and the wavy hair drapes cleanly outside the white collar on both sides, blue irises with catchlights, strand lashes, matte black hair — **accepted, done**; 2026-12-05, the owner's captures of that build over `OfficeSuite_over_Bunny` showed a horizontal break at the throat ([archived](../renders/miranda/in-game/miranda-over-hila-v2/2026-12-05/README.md)) | **no** — the tracked bytes are the D137 rebuild of 2026-12-05 (the neck's diffuse gradient and downward normals levelled; `Miranda_over_Hila_v3` rebuilt with it): the D126 acceptance stands for the D125 build, and the rebuild has not been seen; installed hashes were not measured from the screenshots. D125 build captured in [the renders tree](../renders/miranda/in-game/miranda-over-hila-v2/2026-12-01/README.md) |
| `Arivus_over_Hoxton_v2` (D97 scene + D101 `.model` fixes + D102 `1.17x` Old Hoxton rig rescale + D128 contoured shell/masked-hair split) | 2026-11-28, user confirmed the D101 build booted cleanly (fixing the `menusetup.lua:76` crash) and supplied visor & sunglasses screenshots reporting the head was too small; 2026-12-01, user reported the current head had no outline behind walls | **no** — D128 rebuilds the head as two atoms and puts the opaque shell on vanilla's `CONTOUR` template; these bytes await an in-game behind-wall check |
| `Arivus_VO_over_Old_Hoxton` (D154: native Wwise IMA `.stream` over the supported Hoxton IDs) | no record | **no** — the current candidate writes its supported `regular_vox` and `robbers_mission_gen` IDs; test the replacement barks, mission lines, remaining vanilla IDs, same-ID reuse and menu/heist transitions per the [checklist](in-game-checklist.md). The ID route is not heister-switch scoped. |
| `Miranda_L4D2_over_Hila` (eye quadrant D84; tilted posture D86; measured accessory fit D100; raised on the neck and squeezed into Hila's silhouette D105; squeeze relaxed so the hair stops folding D106; strand art lifted D111, linear floor remap D112; **deleted 2026-11-29 with the L4D2 line**) | 2026-11-28/29, three rounds: the eyewear cutting the brow/cheek with the arm riding the hair; then (D100 bytes) *"Still not quite there yet. Maybe just a bit longer neck. But glasses don't sit right."*; then (D105 bytes) *"Good now fix hair."*; then five screenshots — the hair a glossy near-black ribbon helmet, owner's verdict **"Pretty bad"** | **no** — those frames are the PR #96 bytes (the D111/D112 build has never been in game); those bytes are gone from `dist/` as of 2026-11-29; git history keeps them |
| `OfficeSuite_Miranda_Romance_over_Hila` (**retired 2026-11-26, D82**) | no record | — (native body and head override; retired in favour of `OfficeSuite_Head`, which carried the same body, cut and head as a registered LAS item — and that one went too, D83) |
| `OfficeSuite_Head` (**retired 2026-11-26, D83**) | no record | — (the whole-character pack; the D75 wrist pass and its palettes are still checked on the `OfficeSuite` body it shared) |
| `Miranda_Romance_LAS` (**retired 2026-11-26, D83**) | no record | — (the ME2 Romance LAS outfit and the port that built it; retired port journals were pruned) |
| `Miranda_Romance_over_Hila` (**retired 2026-11-26, D83**) | no record | — (the ME2 Romance head over Hila) |
| `Honoko2` (removed, D57) | 2026-11-15, outfit-menu preview, user report | yes per the user — the captures are of this pack; installed hashes not measured |
| `Honoko3`, `Honoko4` (removed, D57) | no record | — (built after the captures; the close-ups that drove D44 were of `Honoko3`) |
| `OfficeSuite` (**retired 2026-11-28, D103; its body ships inside `OfficeSuite_over_Bunny`**) | 2026-11-15, user-supplied menu/lobby captures; 2026-11-25, user-supplied wrist screenshots of the D60 and D62 builds; 2026-11-26, the same user-supplied wrist captures in first person, with white dress gloves, that drove D75 (a **partial** — the wrist, not the whole outfit) | **no** — captures precede the `Tex_23(L_23)2.dds` jewelry diffuse rebuild, the first-person arms (D53) and every hand build (D55's own hands, D59's palm cut, D60's cut on the plane with no default glove, D62/D63/D65's extensions, D70's reversion to the plane and D75's wrist pass); installed hash not measured |
| `OfficeSuite_over_Bunny` (native override plus SuperBLT forearm companion, D85; first-person arms cut at the `Arm` joints, D134; body centre seam stitched, D136) | 2026-11-28, user supplied screenshots of the D85 companion build and reported it **good**; 2026-12-05, a user-supplied heist screenshot of that build in first person with strips of the outfit across the right of the view ([archived](../renders/honoka/in-game/officesuite/2026-12-05/README.md)); 2026-12-05, the owner's captures of `Miranda_over_Hila_v2` over this outfit showed a dotted line down the centre of the chest ([archived](../renders/miranda/in-game/miranda-over-hila-v2/2026-12-05/README.md)) | **no** — the tracked bytes are the D134 and D136 rebuilds that followed the 2026-12-05 captures: the first-person arms have not been seen, and neither has the stitched centre seam (all five third-person models and the shadow caster, a ≤ 1.4 mm vertex move); the forearm companion and the native override are what the 2026-11-28 screenshots show; installed hashes not measured; see [the checklist](in-game-checklist.md#officesuite-over-bunny--native-hop-to-it-outfit-override-2026-11-27-d85) |
| `Miranda_Lawson_VO_over_Hila` (audio/BeardLib, **dropped 2026-11-25, D61**) | 2026-11-24, user installed in `mods/` and reported vanilla Hila still playing | **no** — the keying was re-verified against BeardLib's SoundManager and the game Lua (`rb21` in both the player and team-AI paths) and still nothing played, so the pack is out of `dist/` and its builder with it; the reasoning stays in [`voice_lines_vox/REFERENCE.md`](../../voice_lines_vox/REFERENCE.md) |
| `Geralt_VO_over_Rust` (audio, BeardLib `<Sounds>` on `prefix="rb16"` + Lua `SoundManager` lifecycle fix, D99) | 2026-12-10, user tested the v2 pack in game: Rust remained on hostage orders, not all civilian-threat lines were heard, a repair bark played at drill completion, and Miranda/Hila was heard on retreat | **no** — the installed hash was not measured. The current candidate is the tracked `dist/Geralt/Geralt_VO_over_Rust.zip`; its checksum is in the adjacent `.sha256` sidecar, and it needs another in-game pass. The drill follow-up routes start (`g21`), repair (`d04_sin`), and completion (`g22`/`v23`) separately. Geralt's “Следуй за мной!” take now routes the confirmed civilian-escort events `f41_sin/plu` and `f40_any` (`escort_keep/escort_go`); `f21*` teammate summons and `f38_any` squad follow are not used as hostage routes. The 1.570 s take is longer than the measured `move.this_way` vanilla range (0.51–0.79 s), so whether the full phrase is audible remains an in-game check. All four civilian-command pools include their recorded takes, but `<random>` does not enforce round-robin; compare repeated plays of the same logged event before calling a variant missing. `civ.ties` and a separate interrogation/talk take remain unrecorded. A `p24` Miranda line is expected if Hila is the speaker; Geralt remains scoped to Rust (`rb16`). Transcripts and other mappings remain provisional; the generic `call_teammate.hey_you` direct callout is not verified against the shared slot's 159 Rust IDs / 18 name takes. See [the checklist](in-game-checklist.md) |
| `Geralt_VO_over_Rust_Stream` / `Arivus_VO_over_Hoxton_Stream` (audio, id-keyed; **retired and deleted 2026-11-28, D89**) | no record | — (built 2026-11-25; never heard in game; whether Rust plays from the shared `regular_vox` bank is an open question — O1) |
| `Miranda_Lawson_VO_over_Hila_Stream` (audio, id-keyed) | 2026-11-25, user installed in `mods/` and reported it **works** | **partly** — the report hears Miranda on Hila's barks through this route (the BeardLib pack of 2026-11-24 did not), and names two clips cut inside a word: `civ.down` ("keep you head down, Shep") and `call_teammate.hey_you` ("just you"). All were re-cut right after the report, and `hey_you` again once more — it is now a single shouted "You" (0.289 s, D67) — so the tracked bytes have not been heard; see [the checklist](in-game-checklist.md#miranda_lawson_vo_over_hila_stream--audio-only-2026-11-25) |

The 2026-11-15 OfficeSuite menu/lobby captures were pruned as superseded build evidence; they did not establish installed hashes, first-person behavior or animation.

Eight captures of `Honoko2` (no longer a tracked pack, D57) on 2026-11-15 — the outfit menu, not a
heist — were archived under
the `honoka/in-game/2026-11-15/` folder of the renders tree: the purple
"Secret Report" blazer and skirt with the vanilla blue heister gloves over the wrist cut, from the front,
three-quarter, side and back; they were removed with the 2026-11-29 sweep, as was an earlier set of six
captures (archived at `da891d7`, removed in the `docs/renders/README.md` cleanup). Lobby/heist
behaviour, the inner elbow under a rifle, movement, the cuff/glove stack in every pose and the crash logs
remain unchecked — the [checklist](in-game-checklist.md) is still waiting for a person with the game. The builds
installed on 2026-11-15 were identified by the user, not hash-measured from the captured bytes.

- **The Miranda LAS outfits** are retired (D103 OfficeSuite, D104 L4D2); the checklist's LAS steps in
  `docs/pd2-las/in-game-checklist.md` stay as the record of what was never confirmed in game.
- **The two XPS heads (D113)** are the first head packs built from an author's `.xps` scene rather than a
  compiled Source/PD2 model or the owner's Blender file: one reader, one mapper and two plans. Both are
  **done**: Geralt's was accepted on its first build, and Miranda's was accepted as *relatively normal*
  with two defects, both of them in her card art rather than in the geometry (the hair glared and the
  lashes drew as solid black wings, D114). D118 adds the owner's
  `references/textures/Miranda_Eyes_Diff.zip` eye diffuse override (PR #101), composes raven-black strand
  diffuse from `HMF_HIR_PROMiranda_Spec.tga` instead of multiplying the brown-skewed `Diff Brown.tga`,
  drops cutout gloss alpha from `255` to `20` with coverage-preserving mips, orthonormalizes `g_head`
  tangents, and damps hair normal ridges (`0.45`). The owner's 2026-11-30 frames of that build show both
  defects gone and accept it (D119).
- **`Miranda_Custom_over_Hila_GLB` (retired and deleted 2026-12-01, D127)** was the v1 Miranda
  head as a glTF 2.0 interchange file (D119, rebuilt for DCC bone pivoting and Khronos validation
  in D121/D122); deleted from `dist/` along with `build_glb_pack.py` once `Miranda_over_Hila_v2`
  was accepted and v1 retired. `tools/pd2-las/model_to_glb.py` stays as the general Diesel `.model`
  → glTF 2.0 exporter.
- **Head packs, coverage.** Clover and Bonnie replace the heist, menu *and* Safe House (`*_chill`) models; Joy,
  Sydney and Hila replace the heist + menu models only, so their Safe House units keep the vanilla head (Hila
  has no Safe House unit to swap). The over-Hila head pack carried the user-supplied
  the user-supplied eye-diff picture in the eye quadrant (D41), and since 2026-11-27 so did the
  `Miranda_L4D2_LAS` outfit's `miranda_eyes` texture (D84). Both were deleted on 2026-11-29 with the L4D2
  line; git history keeps them. There is no checklist for the head packs.

## Dead ends — do not retry

- Raw frame-delta retargeting (all forms: `v·inv(S)`, shortest-arc,
  per-source Umeyama, unit-scaled deltas) → ribbon artifacts. Use
  `retarget_maps` as-is.
- One shared fit across both legs (`FIT_MIN_PAIRS` pair-count inheritance)
  → thighs collapse onto one point. Leg fits stay local/mirrored.
- Speculative whole-heister retargeting and replacing the stock rig — retired route, dead. The native Hila
  pack instead keeps her rig and object/physics contract and uses the already authored body and head (D52).
- `z.write()` for reproducible zips (embeds mtimes) — `las_outfit_pack.zip_bytes`
  already solves this.
- Seam repair by *merging coincident vertex indices* → the two rims carry
  different UV islands, so the seam comes back as a texture tear. Weld the
  attributes (position/normal/weights), rewire the faces, keep the corners.
- Bridging the rims **before** welding them → zero-area triangles (a new
  triangle closes a pair that is already coincident at post-weld positions).
- Spanning a run gap of 3+ rim pairs while stitching → that "gap" is the
  armhole. The sleeve seam only ever jumps 1-2 rim pairs.
- Envelope "violations" measured as per-cell max-vs-max (the head's max y in a
  cell against Hila's max y in the cell) → phantom clips: the two maxima belong
  to different verts. The jaw-corner "+1.86" and cheekbone "+0.85" of the
  2026-11-28 analysis were this artifact; pointwise vertex-vs-envelope is the
  only reading to design from.
- A position-based clamp of several surfaces onto one target sheet → the layers
  collapse onto each other (skin pulled into the hair curtain, eyelashes sunk
  onto the tucked lid, z-fighting at the sheet). Gates must exclude every other
  surface by measurement, and the eye bundle (eyeballs, teeth, lashes) rides the
  D86 base only.
- Clamping against the pre-warp coordinate while the base warp still moves that
  axis → the composed map folds (negative Jacobian, flipped shading normals) at
  full clamp. Each stage clamps against the position the previous stage left.
