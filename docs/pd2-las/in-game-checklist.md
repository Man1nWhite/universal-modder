# In-game verification checklist

> **2026-12-09:** `Miranda_Custom_over_Hila` (v1) and `Miranda_Custom_over_Hila_GLB` were retired
> and deleted from `dist/` once `Miranda_over_Hila_v2` was accepted in game (D126, D127); earlier
> retired lines (the L4D2 LAS outfit, Geralt split-head/v2, 2B LAS reference) were removed on
> 2026-11-29. What ships now is what this page checks: `OfficeSuite_over_Bunny`,
> `Geralt_Armor_over_Rust`, `Miranda_over_Hila_v2`, `Miranda_over_Hila_v3`, `Arivus_over_Hoxton_v2`,
> the two VO packs (`Miranda_Lawson_VO_over_Hila_Stream`, `Geralt_VO_over_Rust`), and the D141
> edited character-menu icons unpacked in `Head_Menu_Icons`.

Nothing here can be verified offline — every item needs the running game.
Report failures with the item number and a screenshot.

## OfficeSuite — the jewelry diffuse (2026-11-18)

**Retired, D103:** the LAS pack is gone. The outfit installs only as
`dist/Miranda/OfficeSuite_over_Bunny.zip` (extract `OfficeSuite over Bunny/` into
`PAYDAY 2\assets\mod_overrides\`, plus the bundled `mods/` companion); the checks below
still describe the body it carries.
Only the jewelry diffuse changed (`references/honoka/Tex_23(L_23)2.dds`, D50); the geometry, the
suit and the registration are the same as the build the 2026-11-15 captures show, so a difference
seen here and nowhere else belongs to `L_23`. The pack also ships a first-person arms unit now
(D53): the third-person body is untouched, but the first-person check below is new.

1. **The jewelry reads correctly** — necklace, chain and brooch sit on the jacket with no seam
   across the collar and no wrong-chroma patch where the old diffuse's UV island was.
2. **It matches the suit** — the jewelry and the black jacket are lit by the same light without the
   jewelry looking like a separate cut-out pasted on top.
3. **First person** — a heist with a weapon out, reload and interact once: the outfit's sleeves run
   on past the wrist and end inside the gloves, the jewelry cuff and the bra straps read as part of
   the outfit, and nothing is missing, duplicated or clipped. The cuff and straps are arm-weighted
   geometry by construction; the pack models no hands at all, and no glove spawns by default (D60).

Everything else for this pack is covered by the 2026-11-15 sections of the render pages; the
captures there predate this texture and cannot be used to judge the jewelry, and predate the
first-person unit entirely.

## OfficeSuite — the palms are cut, and no glove is spawned over them (2026-11-25, D60/D70)

Install `dist/Miranda/OfficeSuite_over_Bunny.zip` as above. The body has no hands in it: everything from where
the palm begins outwards is gone, and D70 has reverted the D62/D63/D65 extensions, so the cut is back
**on that line** (`palm_cut` in `BUILD_INFO.json`: `extend_cm` and `clipped_to_cm` both `0.0`,
`kept_to_cm` -0.76 / -0.79 after the slim) with the rim capped. The plane is D60's: through the PD2
`Hand` joint, perpendicular to the palm. The pack registers
`officesuite_own_hands.lua`, not the glove adapter: no default glove unit spawns, so the body has no
hands by default, and a glove the player picks by name is the only thing that puts hands on the
character. Offline the sleeve ends read as a clean cuff; what only the game can show:

1. **No vanilla skin at the wrist.** The D59 build showed a salmon-pink band with a seam between the
   sleeve and the black glove — that was the adapter's `hnd_forearms`, a vanilla bare forearm drawn
   outside the outfit. There must be none now: the sleeve, its black cuff and the jewelry cuff, then
   either the cut or the glove. Fail: any second skin band, any band with a seam in it, any vanilla
   `hnd_glv_heistwrinkled` glove at the cuff.
2. **No hands by default.** With gloves on "Default" the character's hands must be *absent* where the
   outline of a hand would be: the sleeve ends at the crease in a capped end, and no stock bare
   hand shows beside it. This is the D60 state and it is intended to look handless.
   **The wrist is D70's reversion:** D62 closed D60's in-game gap by cutting 4 cm into the palm,
   D63 cut 1.5 cm and D65 cut 1.25 cm, and each still showed arm skin at the glove in the user's
   screenshots. The cut is back on the palm line, so a flat cap above the heister's glove and a gap
   between it and the cuff are the *expected* result of this choice, not a build error. What still
   fails is any skin extending past the crease, a band of second skin, or a hand modelled by the
   outfit. Move the hand, aim, and reload and check that no skin pops through a glove in any pose.
   **D75 is the answer to what that check found:** first person with white dress gloves showed a
   sliver of the outfit's wrist in the glove's cuff (2026-11-26 captures, now archived under
   `docs/renders/honoka/in-game/officesuite/2026-11-26/`). The wrist now twists on `ForeArmRoll`,
   its last 2.6 cm blend up to 0.30 of `Hand`, that stretch is tucked 0.35 cm inwards and the cut
   ring is centred on the palm's axis. Check the same view again with the buttoned dress gloves:
   the cuff should close over the skin in aim, reload and sprint, and the bracelet should turn with
   the forearm instead of staying square to the sleeve. What still fails is skin *inside* the cuff
   showing through the glove, or the bracelet bending.
3. **A chosen glove wins.** Equip a named glove (Bone Mittens): it must spawn and read as the
   character's hands, with the sleeve's cuff still outside it. Since the arm ends on the crease, the
   glove may not reach the cut and a gap can remain; what matters is that no bare hand of ours sits
   above it. Then go back to "Default": the glove must disappear again rather than stick.
4. **The first-person arms match.** The `fps_officesuite` arms are cut on the same plane; a weapon
   held and a reload should show the sleeve ending at the crease, with no hand modelled in the outfit
   and no vanilla skin band at the wrist — with a glove equipped, the glove is what holds the weapon.
   This is the view that showed the skin wedge in D65, so check it in motion.
5. **The shadow.** The trimmed shadow caster is cut too: look at the character's own shadow on the
   ground while turning — no hand, and no hole where the hands used to be.

`OfficeSuite_Head` shared this body and would have needed the same checks; it was retired on
2026-11-26 (D83), as was the native Hila override (D82).

## Retired: `OfficeSuite_Head` and the native Hila override (D82/D83)

Both packs are gone from `dist/` (2026-11-26), and so is the Romance line they were built from, so
this page has no install steps for them and no checks left open. What was left unconfirmed at the
time stays on the record in [`HANDOFF.md`](HANDOFF.md): the lashes on the `opacity:` shader, the neck
under the collar, and whether the mask came back — none of them was ever seen in game.

## `Miranda_Lawson_VO_over_Hila` — audio only (2026-11-24, dropped 2026-11-25)

**This pack no longer ships (D61).** It was installed on 2026-11-24 and vanilla Hila still played;
the keying was re-verified against the loaders and was right, so the route itself never produced a
line. The id-keyed stream pack below does, and it is the only one in `dist/Miranda/`. The steps stay as
the record of what was asked of it, and as the checklist a future pack on that route would start
from; the packaging contract (and the reason for the drop) is the `install` tab of
[`voice_lines_vox/vo_master.xlsx`](../../voice_lines_vox/vo_master.xlsx).

1. **The mod list.** BeardLib's Mods menu lists *Miranda Lawson VO over Hila*, enabled, no red error line.
2. **It replaces at all.** Play Hila in any heist: the interaction and movement barks ("On me.", "Follow
   me.", "Get ready.") are Miranda, not Hila. If Hila still talks, the pack loaded but matched nothing —
   run the next step before touching any file.
3. **Only Hila's lines change.** With a second heister in the crew, their copies of the same barks
   (`On me.`, `Get ready.`) stay vanilla. That is what `prefix="rb21"` buys.
4. **Coverage, with `Log Sounds` on** (Mods → BeardLib options, default off): every bark you hear as
   vanilla and would expect to be replaced shows an `Incoming sound check: ID … Prefixes …` line in
   `payday2_win32_release_*.log`. A `Prefixes` list containing `rb21` is Hila's; the install doc §4d says
   what to do with an id you want answered.
5. **The deliberate gaps stay vanilla.** The heist-scripted callouts with heist-specific text (`p33`–`p47`,
   most of `v01`–`v58`, `g61`–`g68`) are left alone on purpose; hearing Hila there is not a bug. §4d of
   the install doc lists them.
6. **Bleed-over absences.** No subtitle, no lip movement: the clips are audio only, so a subtitle that
   still says Hila's line is expected and not fixable from the pack.

## `Miranda_Lawson_VO_over_Hila_Stream` — audio only (2026-11-25; expanded D135 / D138 / D139 / D142)

The Hila voice pack: SuperBLT alone serves all **1,062 `.stream` files** (`860` in `regular_vox` +
`202` in `robbers_mission_gen`, `0` `left_vanilla` in either bank) across **`85/85` regular bark slots**
and **`41` `mission.*` slots** (`100%` pure purpose-authored Mira MP3s, `0` ME2 OGGs active). The `27`
Wwise Vorbis IDs in `shared/cuts.csv` cannot be written as IMA ADPCM `.stream` files and are served
instead by the bundled optional BeardLib `<Sounds prefix="rb21">` fallback (`7` `voicelines/mira_*.ogg`
+ `hooks/beardlib_sound_fix.lua` across `12` bark events) when BeardLib + SuperBLT XAudio are installed.
**Heard in game on 2026-11-25: the user installed the initial build and reported it works — the tracked
pack has since switched to 100% pure Mira MP3s across four batches (`LAWSON VOICE`, `Mira 2026.12.05`,
`Mira 20261205 2/3.7z`) plus `robbers_mission_gen` and the hybrid Vorbis fallback, and NONE of those
rebuilds has been ear-checked in game yet.**

1. **It replaces at all.** Play Hila in any heist with the stream pack as the *only* Hila voice pack
   installed: both regular movement/interaction barks (`regular_vox`) and heist-scripted objective
   callouts (`robbers_mission_gen`) are Miranda. Passed 2026-11-25 on the initial `regular_vox` build.
1a. **Teammate callouts & previously re-cut slots (historical 2026-11-25 reports superseded by D138/D142).**
   The 2026-11-25 in-game reports caught ME2 word-edge cuts on `civ.down`, `cop.hands`, `civ.nophone`,
   and `call_teammate.hey_you`. Since D138, **all** ME2 OGG cuts are retired (`0` active); verify the
   pure-Mira replacements instead:
   - `call_teammate.hoxton` (`8` IDs) rotates `"Arivus!"` / `"White boy!"`; `call_teammate.rust` (`8` IDs)
     plays `"Geralt!"`.
   - `call_teammate.hey_you` (`142` IDs across the other 18 teammates — including Clover again after D142
     pulled the `"Lira!"` split) rotates the 2-take `"Hey!"` pool (`Mira 20261205 2.7z`).
   - `civ.down` (`46` IDs), `cop.hands` (`5` IDs), and `civ.nophone` (`1` ID) play clean whole-phrase
     Mira MP3 takes with no clipped edges.
1b. **All `85/85` `regular_vox` slots + `202/202` `robbers_mission_gen` IDs (D135, D138, D139; open).**
   Every Hila slot now ships pure Mira MP3 takes (`156` `regular_vox` takes across `41` round-robin pools
   + `67` `mission_takes.csv` takes across `17` pools, whole takes at `-1.5 dBFS`), including all 18
   formerly removed slots (`pager.clear`, `pager.cover`, `assault.ready`, `move.this_way`, `move.on_me`,
   `kill.taser`, `kill.medic`, `civ.talk`, `civ.ties`, `hurt.medic`, `hurt.hit`, `mark.guard`,
   `mark.medic`, `tech.fix`, `tech.comp`, `nade.generic`, `drop.body`, `curse.slow`), the 5 D138
   sub-slots (`ack.copy`, `move.coming`, `move.down`, `move.over_there`, `move.wrong_way`), and all
   `202` Hila-exclusive mission callouts. Trigger barks repeatedly to confirm round-robin pool rotation
   and natural levels/pacing in heists.
1c. **Hybrid Vorbis fallback (`27` IDs, D138; open).**
   - *Without BeardLib:* only those `27` Wwise Vorbis IDs (`vorbis=true` in `shared/cuts.csv`) can still
     sound like vanilla Hila.
   - *With BeardLib + SuperBLT XAudio installed:* `main.xml` + `hooks/beardlib_sound_fix.lua` redirect
     their `12` bark events on `prefix="rb21"` to `voicelines/mira_*.ogg` without touching other heisters,
     and survive `3+` menu -> heist -> menu transitions without losing audio or stacking gain (D121).
1e. **`Geralt_VO_over_Rust` — BeardLib `<Sounds>` + XAudio lifecycle fix (2026-11-28, D99; rebuilt
   2026-11-30, D121).** Extract
   `Geralt VO over Rust` from `dist/Geralt/Geralt_VO_over_Rust.zip` into `PAYDAY 2\assets\mod_overrides\`
   (or `PAYDAY 2\mods\`, never both at once; requires SuperBLT + BeardLib). Play a heist as Rust (or with
   Rust + Hila + Old Hoxton in the squad): verify Geralt speaks on mask-on (`a01x_any` / `p01`), civilian
   shouts (`f02x_sin`, 4-take rotation on `f03a_sin`), Inspire (`g18`, 2-take rotation), special marks/kills,
   calling Hila (`f21ab_sin` -> "Hila.") and calling Old Hoxton (`f21d_sin` -> "Hoxton."), that uncovered
   Rust lines (including `robbers_mission_gen`) stay vanilla Rust, that Hila/Old Hoxton keep their own voices, and that Geralt still plays
   after returning to the main menu and starting a second heist (`Setup:unload_packages` -> `Sound:Open()`).
   **Do at least three menu -> heist -> menu cycles, not one** (D121): BeardLib wraps
   `SoundDevice.create_source` and `Unit.sound_source` with no guard of its own, so before the fix each
   cycle stacked another closure and every bark ran the source hooks again per cycle. Listen for a bark
   that grows louder, doubled or delayed the longer the session runs, and check `mods/logs/` for the same
   line repeated per cycle. One transition alone cannot show this.
   (The earlier shared-bank `Geralt_VO_over_Rust_Stream` pack was retired and deleted 2026-11-28, D89.)
1f. **`Arivus_VO_over_Hoxton_Stream` — removed 2026-11-28 (D89).** Never heard in game; the zip was
   deleted. Nothing to install for Old Hoxton VO any more (see `voice_lines_vox/vo_master/packs.csv`
   for the retired pack record).
2. **No loader errors.** `mods/logs/` should show the mod folder loaded with no XML or Lua error
   (whether BeardLib is absent or present alongside `hooks/beardlib_sound_fix.lua`).
3. **Line-by-line coverage.** Both `regular_vox` (`860` `.stream` + `27` Vorbis fallback) and Hila's
   `robbers_mission_gen` (`202` `.stream`) are covered (`0` `left_vanilla`). Any line that still plays
   vanilla Hila is either one of the `27` Vorbis IDs when running without BeardLib, an unlisted bank
   (such as `safehouse_vo`), or another pack overriding the same IDs after this one.
4. **Length & subtitles.** Each replacement keeps its own clip length, and subtitles remain vanilla Hila's text.
5. **First person.** Nothing to check — audio only.

## Arivus over Old Hoxton v2 — Blender re-sculpt, `.model` fixes, rig rescale & contour (D97, D101, D102, D128)

Pack to install: `dist/Arivus/Arivus_over_Hoxton_v2.zip` → extract the `Arivus over Hoxton v2`
folder into `PAYDAY 2\assets\mod_overrides\` (remove any older `Arivus over Hoxton` folder first).
Put Old Hoxton in the menu/lobby, in a heist, and in the Safe House (`npc_criminals_suit_chill.model`).

1. **Startup `load_packages()` boot check (verified 2026-11-28).** Launch PAYDAY 2 to the main menu with
   `Arivus over Hoxton v2` installed. D101 re-encoded all 41 unpatched cooked `DODB` v1 `GEOMETRY`
   sections to legacy `0xFFFFFFFF` channel headers, resolving the `menusetup.lua:76` startup crash.
2. **Hats, visors & sunglasses (`a_head` fit, D102).** Equip a dealer visor / cap and aviator sunglasses
   on Old Hoxton in the BlackMarket preview: after the D102 `1.17x` eye-anchored rescale onto vanilla
   `g_head_old_hoxton` (`ear width = 17.65 cm`, `visor width = 17.71 cm`, `eyes = (0, 15.40, 174.54)`),
   the visor headband should sit snugly on the forehead and temples without floating wide or clipping
   hair, and sunglasses should rest on the nose bridge and hook cleanly at the ears.
3. **Sibling heisters on the shared suit unit.** Preview Dallas, Chains, Wolf, Houston, Sokol and Dragan
   in the BlackMarket character screen (`npc_criminals_suit_menu_1.model`) and in a heist
   (`npc_criminals_suit_1.model`). Before D101, overwriting shared `MATERIAL_GROUP` `id=29`
   (`[mtr_hair, mtr_head]`) to `[mtr_head]` invalidated `material_id=1` on 16 sibling head drawables
   and swapped `material_id=0` on `mtr_hair`. Every other shared-suit heister must keep their vanilla
   head and hair materials.
4. **Behind-wall outline (D128).** In a heist, place Old Hoxton behind an opaque wall while the teammate
   contour is active. The outline must continue from the suit around the face and skull instead of
   stopping at the neck. D128 splits the former single masked atom into opaque face/eyes/teeth on
   vanilla's `generic:CONTOUR:...:RL_PLAYERS` `mtr_head` and cutout hair on `mtr_hair`, matching the
   Geralt fix. Also confirm the head is normally lit rather than solid black.
5. **Crown, face & cutout hair.** On Old Hoxton, check the re-sculpted crown and back of the skull in
   the turntable preview and under heist lighting: the supplied 2048 BC3 atlas
   (`old_hoxton_head_df.dds`) should read as natural skin (`alpha >= 15`) with clean `ALPHA_MASKED`
   (`alpha_ref 0.05`) hair cards and no haloing, flickering or exposed scalp at the crown.
6. **Collar & neck skirt.** Turn Old Hoxton from front, three-quarter and behind: the D79 neck skirt
   (ending at `z = 148` inside the suit) should leave an unbroken collar line with no gap, stretch or
   pinching when `Neck` and `Head` rotate.
7. **Safe House (`chill`) skinning.** Enter the Safe House and observe Old Hoxton's idle head turns
   (`npc_criminals_suit_chill.model`). Before D101, `chill` used `bone_offset=0` against a 4-bone
   `[Hips, Spine2, Neck, Head]` palette (binding the lower neck to `Hips`); with `bone_offset=1`, the
   head and neck must track `Spine2`, `Neck` and `Head` cleanly with no torso-root tethering.

## OfficeSuite over Bunny — native Hop to It outfit override (2026-11-27, D85)

**Checked 2026-11-28:** the user supplied screenshots of the D85 companion build and reported it
**good** (the native override, the outfit itself and the forearm companion included). Nothing below
is open unless the user raises it again.

**Raised again 2026-12-05 — step 4 is open.** A heist screenshot of that build showed strips of the
outfit across the right of the first-person view
([capture](../renders/honoka/in-game/officesuite/2026-12-05/README.md)). The pack was rebuilt with
the first-person arms cut at the `Arm` joints and bound to the arm chains alone (D134); only
`ccmt_acc_fps_bunny_male.model` changed, so steps 1–3 and 5 stand as checked. The rebuild has not
been in game.

**Raised again 2026-12-05 — step 2 is open for the centre seam.** The same day's captures of
`Miranda_over_Hila_v2` over this outfit showed a dotted line down the centre of the throat and
chest ([capture](../renders/miranda/in-game/miranda-over-hila-v2/2026-12-05/README.md)). The pack
was rebuilt with the body skin's centre seam stitched onto the centre plane (D136) — all five
third-person models and the shadow caster carry it; the head pack's half of the junction is
D137. Steps 1, 3, 4 and 5 stand as checked. The rebuild has not been in game.

Pack to install: `dist/Miranda/OfficeSuite_over_Bunny.zip` → extract the `OfficeSuite over Bunny`
folder into `PAYDAY 2\assets\mod_overrides\`. Copy its `OfficeSuite Bunny Forearm Fix` folder
into `PAYDAY 2\mods\` and restart. The companion needs SuperBLT; BeardLib and Legendary Armour Skins
are not required. Remove the companion if reverting to the vanilla Bunny outfit.
In-game, open **Outfits** in the BlackMarket and equip **Hop to It** (`bunny`, community / free outfit).

1. **Menu icon & turntable preview.** In the Outfits tab, the **Hop to It** tile shows the OfficeSuite
   icon (`bunny.texture`), and equipping it displays the black blazer, white blouse, skirt, heels,
   anklet, brooch/chain and wrist watch cleanly on both female (Clover/Hila/Joy/Sydney/Bonnie) and male
   heisters with no scrambled UVs or pink materials.
2. **Neck & head seam.** Because `player_styles.bunny` keeps `head = false`, the equipped heister's
   own head (or a head replacement such as `Miranda_Custom_over_Hila`) sits above the OfficeSuite collar;
   turn the character in the lobby and check the base of the neck from front, side and behind. With
   the new Miranda head, also check the pictured beret, tiara and glasses for hair/face intersections;
   the accessory-clearance adjustment is a trial and has not been checked in game.
   **Open (D136):** with `Miranda_over_Hila_v2` (or v3) as the head, no dotted line may run down
   the centre of the throat and upper chest through the pendant, front on, in the menu or in a
   heist; the pendant's own dark face at the centre of the chest is jewellery, not the seam.
3. **Gloves.** With the companion installed, check Default and selected gloves in third and first person:
   the selected gloves should remain, with no separate `hnd_forearms` band over OfficeSuite skin.
   Check cuffs against the D70 palm cut and D75 `ForeArmRoll` wrist twist. Check another outfit too.
4. **First-person viewmodel.** Load a heist solo with **Hop to It** equipped: verify the black sleeves,
   white cuffs and wrist watch appear at normal weapon-holding height, do not vanish when looking up or
   down (`co_box` culling), and twist cleanly when aiming, reloading and interacting.
   **Open (D134):** nothing of the outfit may hang in the view — no strip from a sleeve to the edge of
   the screen, no white or grey panel beside the weapon. Check it where the 2026-12-05 capture was
   taken (standing, weapon held, close to a wall) and while sprinting, reloading, meleeing, carrying a
   bag and in steelsight, with a rifle and with a pistol. The sleeves now end at the shoulder joint as
   the vanilla outfit's do, so report it too if an arm looks cut off or hollow where vanilla's does not.
5. **Shadow caster.** Check the character's ground shadow in third person (`s_body` on `shadow_caster`).

## `Geralt_Armor_over_Rust` — the XPS head, head only (2026-11-29, D113 — **mesh accepted; D141 menu icon open**)

**Mesh accepted (2026-11-29); rebuilt 2026-12-08 (D141) for the edited menu icon:** the owner's in-game
screenshots of 2026-11-29 accepted the head, white hair, beard, scar and eye colour with and without
`a_head` sunglasses. Only the 128×128 BlackMarket character-menu icon changed in D141 (`Head_Menu_Icons_Edited.zip`,
single-level DXT5); check the character-select tile in the BlackMarket menu to confirm the edited icon draws cleanly.

Pack to install: `dist/Geralt/Geralt_Armor_over_Rust.zip` → extract the `Geralt Armor over Rust`
folder into `PAYDAY 2\\assets\\mod_overrides\\`, replacing any other pack that swaps Rust's head. Rust only; the Safe House `chill` unit gets the material, not the mesh.

1. **Only the head changed.** The outfit, the body and the first-person arms stay vanilla Rust; what
   should be Geralt is the head, hair and beard. A body that is also Geralt's means the wrong zip.
2. **Placement.** The eyes should sit where Rust's do — same height on the neck, same spacing — and
   the chin should not hang into the collar. The pack fits the eye pair onto the shipped head packs'
   own landmarks (6.1 cm apart, z 174.9), so a wide-eyed or sunken stare is a fit report.
3. **Hair and beard cards.** The white hair and the beard are alpha-masked cards on one atlas. Report
   hard-edged halos, missing strands, or a scalp hole at the crown where the cards meet the face.
4. **The face.** The avatar's own 2048² atlas carries skin, scar and eyes; the eyes it ships are the
   scene author's, not a red iris. Report a black head (a `CONTOUR` on this masked material, D107),
   a flat-shaded face, or the scar and stubble missing.
5. **Masks.** Any heist mask parented to the head will sit on the head's pivot, not on Geralt's
   skull — report it only if it is grossly inside or outside.

## `Miranda_Custom_over_Hila` — the XPS head, head only (**accepted 2026-11-30, retired 2026-12-01, D126**)

**Retired (D126, D127):** `Miranda_Custom_over_Hila` (v1) and its `.glb` interchange pack
`Miranda_Custom_over_Hila_GLB` were removed from `dist/Miranda/` on 2026-12-01 after
`Miranda_over_Hila_v2` superseded v1 in game; the 2026-11-30 captures stay in
[`docs/renders/miranda/in-game/miranda-custom-over-hila/2026-11-30/`](../renders/miranda/in-game/miranda-custom-over-hila/2026-11-30/README.md).
Use `Miranda_over_Hila_v2` below for Hila.

## `Miranda_over_Hila_v2` — Blender-sculpted hair over Hila (2026-12-01, D124 + D125 — **accepted, done**)

**Done (D126):** the owner's in-game menu frame of 2026-12-01 accepted this build — matched face/neck
skin tone against `OfficeSuite_over_Bunny`, wavy black hair draping cleanly outside the white shirt
collar on both sides, blue irises with catchlights, strand lashes, matte black hair. The capture is
archived in
[`docs/renders/miranda/in-game/miranda-over-hila-v2/2026-12-01/`](../renders/miranda/in-game/miranda-over-hila-v2/2026-12-01/README.md);
the record of the verdict is in [`HANDOFF.md`](HANDOFF.md).

**Raised again 2026-12-05 — the neck part of step 2 is open.** The owner's captures of that build
over `OfficeSuite_over_Bunny` showed a hard horizontal break at the throat
([capture](../renders/miranda/in-game/miranda-over-hila-v2/2026-12-05/README.md)). The pack was
rebuilt with the neck's diffuse gradient and downward normals levelled (D137), and
`Miranda_over_Hila_v3` — the same head with the supplied face normal tile — was rebuilt with it.
Steps 1, 3 and 4 stand as checked. The rebuild has not been in game.

Pack to install: `dist/Miranda/Miranda_over_Hila_v2.zip` → extract the `Miranda over Hila v2`
folder into `PAYDAY 2\\assets\\mod_overrides\\`. Hila only.

1. **Hair drape over Hila's collar and shoulders (D124/D125).** Rotate Hila in the character menu and test
   both her vanilla outfit and `OfficeSuite_over_Bunny`: the re-sculpted lower hair drapes cleanly
   outside the neck (including during head-turn idle poses on the left side) and outside the white
   shirt collar tips, jacket lapels, and shoulders on both sides with no clipping, and follows
   `Spine2` smoothly when her head turns.
2. **Skin-tone continuity with `OfficeSuite_over_Bunny` (D125).** The head, neck, and upper-chest
   seam under lobby and heist key lights: `face`, `neck`, and `scalp` are skin-masked to Honoka's
   `L_3.dds` body tone while keeping D118 brows, lips, eyes, lashes, and hair untouched.
   **Open (D137):** worn over `OfficeSuite_over_Bunny`, the throat must shade continuously into
   the chest — no horizontal tone or shading break under the jaw, in the menu and in heist
   light, front and three-quarter. A soft shadow in the jaw's own fold is expected; a line is
   not.
3. **Face, eyes, lashes, hair shader, and icon.** D118 eye/lash/hair appearance (blue irises, strand
   lashes, matte raven-black hair with no wet-plastic glare) and BlackMarket portrait icon (`v2` keeps
   its auto-rendered BGRA8 icon; `Miranda_over_Hila_v3` installs the D141 owner-edited DXT5 icon).
4. **Accessories.** Sunglasses, beret, and masks against the wider hair temples and sides.

## `Miranda_over_Hila_v3` & D141 edited menu icons (`Head_Menu_Icons`) — **open**

Pack to install (in place of `Miranda over Hila v2`, never alongside it):
`dist/Miranda/Miranda_over_Hila_v3.zip` → extract `Miranda over Hila v3` into
`PAYDAY 2\\assets\\mod_overrides\\`. (`dist/Icons/Head_Menu_Icons.zip` is the standalone `.dds`
resource bundle of the three icons and is not installed into `PAYDAY 2` directly, D140.)

1. **Face normal map (`HMF_HED_PROMiranda_Face_Norm.png`) & D137 throat junction.** Same geometry,
   skin-matched diffuse, and D137 neck levelling as `Miranda_over_Hila_v2`, with the `face` tile of
   `head_nm.texture` replaced by `references/textures/HMF_HED_PROMiranda_Face_Norm.png`. Check face
   key-light shading (nose, brow, lips, cheeks, and face-to-neck seam) and the throat junction over
   `OfficeSuite_over_Bunny`.
2. **Owner-edited DXT5 character-menu icons (D141).** Open the BlackMarket character-select grid with
   `Arivus_over_Hoxton_v2`, `Geralt_Armor_over_Rust`, and `Miranda_over_Hila_v3` installed: confirm
   each character tile renders its edited 128×128 DXT5 portrait cleanly with crisp alpha and no mip or
   compression artifacts (`Miranda_over_Hila_v2` intentionally retains its unedited BGRA8 icon).

