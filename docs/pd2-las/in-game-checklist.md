# Miranda LAS — in-game verification checklist

> **Retired, D104:** the L4D2 LAS pack is gone. The outfit's build is a build intermediate
> (`build/pd2-las/Miranda_LAS.zip`) the over-Hila head pack is baked from, and nothing installs it as
> an LAS item any more. **What ships instead is the head over Hila:** install
> `dist/Miranda/Miranda_L4D2_over_Hila.zip` and check the steps below that concern the face.
> The install steps kept here are the record of what the pack did.

The pack used to install as `Miranda_L4D2_LAS.zip` → the `Miranda_LAS` folder into
`PAYDAY 2\assets\mod_overrides\`, with BeardLib + the LegendaryArmours (LAS) framework, exactly like
the 2B reference pack (`2b.rar`). Its bytes are in git history (`git show <sha>:dist/Miranda_L4D2/`
was its path) and the same build is written to `build/pd2-las/` today.

Nothing here can be verified offline — every item needs the running game.
Report failures with the item number and a screenshot.

## Ten minutes: the rebuild of 2026-11-11

> `Miranda_L4D2_LAS` and its head packs were built again on 2026-11-12,
> so that their bytes no longer depend on the CPU that builds them
> (`docs/audits/2026-11-12-cpu-independence.md`). Nothing that should show changed: the steps are the same, on
> the packs as they are tracked now. The one place that could look different is how a surface without texture
> area shades: a few hair cards of Miranda.

`Miranda_L4D2_LAS` and its head packs were rebuilt that day. What changed, and what was measured offline,
is in `docs/audits/2026-11-11-miranda-mips-and-object.md`. None of it has been
seen in the game. These five steps are what would settle it. Write down the
resolution, the FOV setting, the texture quality and the anisotropic filter
before you start: the offline figures assume 1080p or 2160p, the game's default
field of view and no anisotropic filter.

Install `Miranda_L4D2_LAS.zip` (`Miranda_LAS/`). For the comparisons, the packs as they were are
`git show 13538a1:dist/Miranda_LAS.zip` and the same for its head packs.

| Step | What to do | Pass | Fail |
| --- | --- | --- | --- |
| A. It loads | Start the game, open the outfits, equip the outfit | The menu comes up, both outfits are listed, the preview shows the body | A crash, a script error, or an outfit that is missing |
| B. First person | Play any heist alone with the outfit: look at the arms with a weapon out, reload, interact once | The arms are there and move; the heist starts and ends without a crash | No arms, or a crash when the heist loads. This is the step the `.object` change is about |
| C. The face, close | In the outfit preview, zoom in on the face and turn it under the light | The lash lines are clean, the eyes are blue, the sheen on the skin is even | Sparkling dots of gloss on the cheeks or the forehead (the old pack had its gloss scrambled inside each block; a few such dots at mid distance are a known finding for the neck and the body) |
| D. The face, a few metres away | Look at the character where the game shows it from a few metres (the lobby, or a friend's view of you at about 4 m and 8 m), while it moves | At about 4 m the eyes read as blue; the face holds still as it moves. At about 8 m an eye is three pixels wide and the offline render shows it grey-blue: that is expected | Grey eyes at 4 m, or a face that crawls and sparkles as it moves. Do the same with the old pack: it had one mip level, so it should crawl where the new one holds still, and its eyes may look bluer at 8 m. If you cannot tell them apart, or you prefer the old one, say so |
| E. A head pack | Equip the heister whose head pack you use and look at the face in the menu | It looks as it did | A visible change in colour, or gloss dots on the face |

Afterwards read the game's `crash.txt` and `crashlog.txt` (the two files you sent
for the lawson pack) and the BLT log of that session. Pass: no entry from this
session, and no line that names `miranda` or `g_head`.

Step D is the one the offline work cannot replace. In a still frame the old
pack is closer to the ideal picture than the new one at every distance; the mip
levels are there for motion, and only the game shows motion.

## Install sanity

1. Game reaches the menu without script errors (BeardLib console clean).
2. The outfit appears under armor skins as **Miranda Lawson** with the
   face-crop icon.

## Third person (main view)

3. Full body visible in the lobby preview and in-game: head, torso, arms,
   legs, boots — no missing groups (`g_body`, `g_head` enabled per
   `miranda.object`; `s_body` handled by the engine).
4. **Texture orientation** — **pre-verified offline** against the 2B
   reference: `tools/pd2-las/uv_check.py` renders our UVs and the known-good
   2B UVs with an identical sampler; the results match (see
   `docs/renders/pd2-las/diagnostics/uvcheck_*` — face/outfit/eyes land anatomically). The probe
   reads the tracked ZIP and its textures by default. The stored convention is the p2mt GLTF import
   `v = 1 − v_src`, same as 2B. Still confirm in game; if it ever reads
   flipped, it is a single sign flip in `build_models.py`
   (`transfer_group`, the `g.uvs` append) plus the same flip in
   `tests/test_build_models.py`.
5. **Winding** — surfaces opaque from all angles; no inside-out faces
   (signed volume matches the 2B reference offline, so this should hold).
6. Skin weights: elbows, knees, shoulders bend smoothly; no candy-wrapper
   or spiking at joints. Fingers share the hand's similarity fit (rigid
   with the palm), so expect clean but slightly averaged fingers. The face
   region shares one frame and should read cleanly.
7. Face intact at close range: eyes, nose, lips present; slight lip/jaw
   softness is known/acceptable for v1.
8. Shadow (`s_body`) renders under the character. Ground contact: offline the
   lowest vertex of the body is at z = −0.75 cm, so the soles should stand on
   the floor — check for floor clipping or floating and report if visible.

## First person (arms)

9. Arms visible on weapon viewmodels; correct texture (body material with
   `DEPTH_SCALING`, mirroring the 2B fps contract).
10. No shadow mesh clipping into the fps camera.

## Materials

11. Body/face/head/hair use their own `df`/`nm` textures per
    `miranda.material_config`; eyeballs use `miranda_eyes.texture`.
12. Hair renders solid (no alpha-tested cards were authored — the source
    hair is a solid mesh).
13. No pink/error materials anywhere.

## Animation / framework

14. Outfit follows standard LAS animations (the skeleton retarget is
    authored on the 2B LAS skeleton — `units/2b/skins/2b` template tree).
15. `hide_mask` / `hide_armor` / `replace_all` / `fps_hide_armor` /
    `fps_replace_body` flags behave as with 2B.

## Guide watch items (ModWorkshop LAS/MOOG guide)

16. **Normal-map orientation** — check that bumps and creases light correctly. The builder
    swizzles the L4D2 Miranda source channels and inverts source Y when encoding PD2's Y+ maps.
    If the shipped textures look inverted, report the material and lighting; don't edit the
    textures during a check of the shipped bytes.
17. **Contour outline** — the four TPP materials support `CONTOUR` but the shipped configs set
    `contour_opacity=0`. Standing behind a wall alone is not a positive outline test. Only expect
    an outline when testing a game effect that explicitly turns it on.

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

## `Miranda_Lawson_VO_over_Hila_Stream` — audio only (2026-11-25)

The only Hila voice pack that ships: SuperBLT and nothing else, no BeardLib, no `mods/logs` line to
expect. 699 `.stream` files named after Hila's voice-line ids, 189 ids left vanilla — 27 Vorbis in
the vanilla bank, and 162 ids of slots below the semantic-fit floor with no take in either source
archive (2026-11-25 rebuild; those lines are vanilla on purpose). **Heard in game on 2026-11-25: the
user installed the previous build and reported it works — the rebuilt pack is NOT yet heard in game.**
That report also named two clips cut inside a word, which are re-cut below; the rebuilt pack also
swapped 33 slots to purpose-authored takes from `LAWSON VOICE (PAYDAY 2).7z` and silenced nothing —
the sub-8 lines are vanilla now. The bytes it heard are not the tracked ones.

1. **It replaces at all.** Play Hila in any heist with the stream pack as the *only* Hila voice pack
   installed: the movement and interaction barks are Miranda. Passed 2026-11-25 — this is the check
   the BeardLib pack failed on 2026-11-24, so the id-keyed route is the one that works.
1a. **The two clips the 2026-11-25 report named.** Both were cut inside a word and re-cut by
   measurement (`slot_picks.csv`, `tests/test_hila_cut_edges.py`):
   - `civ.down` (46 ids) should say **"Keep your head down,"** and stop there — no fragment of
     "Shepard" after "down". It used to end 0.2 s inside that name and played as "keep you head down,
     Shep".
   - `call_teammate.hey_you` (158 ids) should say **"you take point"** — three words, not just "you".
     It used to start on the "-ard" of "Shepard," and end on the next word's fricative.
   If either still sounds wrong, note whether it is *cut short* (the line stops mid-way) or *cut
   wrong* (a fragment of the neighbouring word): the first is a playback-length question, the second
   is another edge to move, and they are different fixes.
1b. **The two clips the next report named** (2026-11-25, same day):
   - `cop.hands` (5 ids) should say **"Stop."** as one whole word. It used to play a chopped "smi",
     because 0.420 s of the source is the start of "smiling", not the end of "stop". If it still
     sounds odd, say whether a fricative is missing from the front or the word is cut off at the
     back — those are the two edges, and they move independently.
   - `civ.nophone` (1 id) is now **"I'd rather we didn't."** rather than "There's nothing we can do,".
     It is the pick the pack's vocabulary allows for *don't make that call*; if a better-sounding
     take exists, it can only be another line from the same archive.
1c. **`call_teammate.hey_you` is one word now** (2026-11-25, same day). It shipped 0.667 s of
   "you take point" and the report heard "just you"; the shipped `.stream` decodes as three
   syllables, so the line is now a single shouted "You" (0.289 s). Call a teammate: one clear
   word, not a clipped one. If it still sounds cut, the game is stopping the line before the file
   ends, and the next lever is the vanilla length rather than the cut.
1d. **The sub-8 slots are vanilla now** (2026-11-25 rebuild, not yet heard in game). 33 slots play
   purpose-authored takes from `references/voice/LAWSON VOICE (PAYDAY 2).7z` (whole takes, 30 ms pre-roll
   and 50 ms post-roll kept, −1.5 dBFS); 17 slots with no take — among them `civ.nophone`'s neighbours
   (`civ.talk`, `civ.ties`), the squad-move lines (`move.on_me`, `move.this_way`), the medic/police
   body lines (`hurt.medic`, `kill.taser`, `mark.medic`…) and `pager.clear` — are simply absent from
   the pack, so those ids play vanilla Hila. If one of those sounds like vanilla Hila instead of
   Miranda, that is by design, not a miss. The TTS wording itself has not been verified by ear: if a
   new take says something odd in context, that is the take, not the cut.
1e. **`Geralt_VO_over_Rust` — BeardLib `<Sounds>` + XAudio lifecycle fix (2026-11-28, D100).** Extract
   `Geralt VO over Rust` from `dist/Geralt/Geralt_VO_over_Rust.zip` into `PAYDAY 2\assets\mod_overrides\`
   (or `PAYDAY 2\mods\`, never both at once; requires SuperBLT + BeardLib). Play a heist as Rust (or with
   Rust + Hila + Old Hoxton in the squad): verify Geralt speaks on mask-on (`a01x_any` / `p01`), civilian
   shouts (`f02x_sin`, 4-take rotation on `f03a_sin`), Inspire (`g18`, 2-take rotation), special marks/kills,
   calling Hila (`f21ab_sin` -> "Hila.") and calling Old Hoxton (`f21d_sin` -> "Hoxton."), that uncovered
   Rust lines stay vanilla Rust, that Hila/Old Hoxton keep their own voices, and that Geralt still plays
   after returning to the main menu and starting a second heist (`Setup:unload_packages` -> `Sound:Open()`).
   (The earlier shared-bank `Geralt_VO_over_Rust_Stream` pack was retired and deleted 2026-11-28, D89.)
1f. **`Arivus_VO_over_Hoxton_Stream` — removed 2026-11-28 (D89).** Never heard in game; the zip was
   deleted. Nothing to install for Old Hoxton VO any more; the slot picks stay in
   `voice_lines_vox/arivus/slot_picks.csv` as the record of what the set carried.
2. **No loader noise.** `mods/logs/` should show the mod folder loaded and no error from it: the pack
   has no Lua, no hooks and no XML to parse beyond `<mod name=…>`.
3. **Line-by-line, not event-by-event.** A heist-scripted line Hila speaks as an NPC keeps Hila's
   voice (the `robbers_mission_gen` bank); a heister bark that is still Hila's is either one of the 27
   Vorbis ids (`voice_lines_vox/miranda_lawson/hila_vorbis_ids.csv`) or a second pack writing the same
   ids after this one.
4. **Length.** A replacement keeps its clip length (0.22–1.95 s), so a replaced line can be shorter or
   longer than the vanilla one. No subtitle changes: those still show Hila's line.
5. **First person.** Nothing to check — audio only.

## Arivus over Old Hoxton v2 — the re-sculpted crown (2026-11-28, D100)

Install `dist/Arivus/Arivus_over_Hoxton_v2.zip` (**instead of** `Arivus_over_Hoxton.zip` — both write
the same `Arivus over Hoxton*` units and the same four `shared_textures/old_hoxton_head*` overrides, so
only one of them may be in `mod_overrides/` at a time). Put Old Hoxton in a heist, in the lobby, and in
the Safe House. v2 is the owner's Blender scene of the same head: v1's atlas, materials and suit, with
the crown and the back of the skull re-sculpted by up to 0.68 cm. The checks a bind-pose render cannot
make:

1. **The crown reads as hair, from above and behind.** Stand in third person and look down at him in
   the lobby: the top and back of the head should keep the hair card's volume and the same cutout
   edges as v1 — no hole through the scalp, no floating cards, and no sawtooth edge where the crown
   meets the sides.
2. **The neck still closes.** The scene already carried v1's D79 skirt; v2 ships it rather than
   stitching a second one. In the collar opening, at the throat and at the back of the neck, there
   must be no skin gap, no band of the throat's far wall, and no second rim standing inside the suit.
3. **The mask and the alpha test.** The head material keeps v1's `ALPHA_MASKED` template and its 0.05
   cutoff. The hair's cutout edges should be crisp at close range in the blackmarket preview, and the
   hair should be dark but not black through from behind (both faces of each card are in the mesh).
4. **Skinning at the seams.** Turn the head hard left and right in the lobby. The crown's extra
   vertices are weighted to the same `Spine2 / Neck / Head` palette as v1's; a crease, a pinch or a
   patch of head that stays behind belongs in the report with the view it happened in.
5. **Which pack is installed.** If the head looks exactly like v1, check that `Arivus over Hoxton v2`
   is the folder in `mod_overrides/` and that the v1 folder is not beside it — the two cannot be
   installed together, and whichever loads last wins.

## Arivus over Old Hoxton v2 — Blender re-sculpt, `.model` fixes & rig rescale (2026-11-28, D97, D101, D102)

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
4. **Crown, face & cutout hair.** On Old Hoxton, check the re-sculpted crown and back of the skull in
   the turntable preview and under heist lighting: the supplied 2048 BC3 atlas
   (`old_hoxton_head_df.dds`) should read as natural skin (`alpha >= 15`) with clean `ALPHA_MASKED`
   (`alpha_ref 0.05`) hair cards and no haloing, flickering or exposed scalp at the crown.
5. **Collar & neck skirt.** Turn Old Hoxton from front, three-quarter and behind: the D79 neck skirt
   (ending at `z = 148` inside the suit) should leave an unbroken collar line with no gap, stretch or
   pinching when `Neck` and `Head` rotate.
6. **Safe House (`chill`) skinning.** Enter the Safe House and observe Old Hoxton's idle head turns
   (`npc_criminals_suit_chill.model`). Before D101, `chill` used `bone_offset=0` against a 4-bone
   `[Hips, Spine2, Neck, Head]` palette (binding the lower neck to `Hips`); with `bone_offset=1`, the
   head and neck must track `Spine2`, `Neck` and `Head` cleanly with no torso-root tethering.

## OfficeSuite over Bunny — native Hop to It outfit override (2026-11-27, D85)

**Checked 2026-11-28:** the user supplied screenshots of the D85 companion build and reported it
**good** (the native override, the outfit itself and the forearm companion included). Nothing below
is open unless the user raises it again.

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
   own head (or a head replacement such as `Miranda_L4D2_over_Hila`) sits above the OfficeSuite collar;
   turn the character in the lobby and check the base of the neck from front, side and behind. With
   the new Miranda head, also check the pictured beret, tiara and glasses for hair/face intersections;
   the accessory-clearance adjustment is a trial and has not been checked in game.
3. **Gloves.** With the companion installed, check Default and selected gloves in third and first person:
   the selected gloves should remain, with no separate `hnd_forearms` band over OfficeSuite skin.
   Check cuffs against the D70 palm cut and D75 `ForeArmRoll` wrist twist. Check another outfit too.
4. **First-person viewmodel.** Load a heist solo with **Hop to It** equipped: verify the black sleeves,
   white cuffs and wrist watch appear at normal weapon-holding height, do not vanish when looking up or
   down (`co_box` culling), and twist cleanly when aiming, reloading and interacting.
5. **Shadow caster.** Check the character's ground shadow in third person (`s_body` on `shadow_caster`).

## `Geralt_Armor_over_Rust` — the XPS head, head only (2026-11-29, D113 — **accepted, done**)

**Done:** the owner's in-game screenshots of 2026-11-29 accepted this build — head, white hair, beard,
scar and eye colour all read correctly, with and without `a_head` sunglasses. The steps below stay as the
record of what was checked (and of what to re-check if the pack is ever rebuilt).

Pack to install: `dist/Geralt/Geralt_Armor_over_Rust.zip` → extract the `Geralt Armor over Rust`
folder into `PAYDAY 2\\assets\\mod_overrides\\`, replacing any other pack that swaps Rust's head
(`Geralt_over_Rust*`). Rust only; the Safe House `chill` unit gets the material, not the mesh.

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

## `Miranda_Custom_over_Hila` — the XPS head, head only (2026-11-29, D113 + D114)

Pack to install: `dist/Miranda/Miranda_Custom_over_Hila.zip` → extract the `Miranda Custom over Hila`
folder into `PAYDAY 2\\assets\\mod_overrides\\`, replacing any other over-Hila head pack. Hila only.

1. **Only the head changed.** OfficeSuite/the vanilla outfit and the arms stay as installed; the hair
   should now be the long custom-outfit hair rather than a bob.
2. **Placement.** Eyes at Hila's own height and spacing, chin clear of the collar; the neck tile is
   this pack's own, so a black or smeared neck is a report.
3. **Hair over the shoulders.** The long hair is a masked curtain past the collar. Report it cutting
   into the suit, floating off the shoulder, or the shoulder clipping through it.
4. **Lashes and brows (re-cut, D114).** The first build drew the lashes as solid black wings: at the
   0.25 cutout threshold the fan's gaps filled in. They are now cut at 0.5, which keeps 0.232 of the tile
   — vanilla Hila's own lash coverage — and their albedo is vanilla's own `(16, 12, 8)` instead of pure
   black. What to look at: individual strands with visible gaps, not one card; brows still drawn.
5. **Hair glare (re-cut, D114).** The first build's hair glared. The card albedo is lifted out of the
   near-black it is authored in (p50 6 -> 30, still black hair). What to look at: strand separation under
   the game's key light rather than one glossy black mass. If it still glares, the remaining levers are the
   strand normal amplitude or a specular slot — report which.
6. **The same accessory check as `Miranda_L4D2_over_Hila`**: glasses, beret and any mask, since those
   were fitted to Hila's own head envelope (D100).

## `Miranda_L4D2_over_Hila` — the measured accessory fit (2026-11-28/29, D100 + D105 + D106 + D111)

Pack to install: `dist/Miranda/Miranda_L4D2_over_Hila.zip` → extract the `Miranda L4D2 over Hila`
folder into `PAYDAY 2\\assets\\mod_overrides\\` (Hila only; she has no Safe House unit).

1. **The lenses on the eyes.** With the aviator glasses of the 2026-11-28 reports, the lens centres
   should sit on the pupils, the top rim should clear the brow, and the bottom edge should sit on the
   cheekbone instead of hanging past it. The head rose 1.25 cm on the neck for this (D105): the eyes
   are now on Hila's own 3D-lash height, which is where the eyewear was authored.
2. **The temple arms.** From the side and 3/4 the arms should run outside the hair, over the temple,
   with the hair behind them — that is how they sit on vanilla Hila. They should not sink into the
   hair a centimetre past the hinge (the D100 report) and the metal tip should not glint *through*
   the jaw curtain. The head is squeezed into Hila's own silhouette for this (D105).
3. **The neck.** It should read a little longer than before: the chin sits 1.25 cm higher over the
   same collar, and the suit itself is unchanged (`g_body` is byte-identical to vanilla Hila's). What
   fails is a visible seam or gap at the collar, or skin stretched thin under the jaw.
4. **Hair shape.** The bob should still read as the Miranda silhouette — it is up to ~2 cm narrower
   over the ear and in front of it now, so the temple curtain hugs closer than the 2026-11-27 build
   did. Report if that reads as clipped or smeared rather than tucked.
5. **Other hats/masks.** The fit is measured against Hila's own head, not accessory meshes (the repo
   has none): try the beret/tiara of the other screenshots and any mask, and report any new
   intersection — each one is another envelope point to measure.
6. **Hair colour (D111/D112).** The strand art shipped crushed black; D111 lifted it (gamma 0.62,
   later seen as wet glossy ribbons), D112 now remaps it linearly — texels at or below max-channel 96
   land in 26..96, everything above untouched. The mouth-interior/teeth art is byte-identical to the
   D106 bytes, as are the face, the body and the eyes. What to look for: the hair reading as dark brown
   with strand structure — if it is still a black mass, say so (raise `L4D2_HAIR_LIFT_FLOOR`); if it
   reads washed-out or light, say so too (lower it) — one number, not a resculpt.

## Geralt over Rust v2 neck and collar correction (retest required)

On 2026-11-28, the user supplied in-game screenshots showing triangular neck faceting and
texture patches; the installed variant and ZIP hash were not identified. Both variants were
rebuilt to keep the source NIF neck and remove the synthetic extension. The corrected bytes
still need an in-game check.

Choose exactly one pack: `dist/Geralt/Geralt_over_Rust_v2.a.zip` is **Long Pony Tail**;
`dist/Geralt/Geralt_over_Rust_v2.b.zip` is **Short Pony Tail**. Extract the chosen ZIP's
`Geralt over Rust` folder into `PAYDAY 2\\assets\\mod_overrides\\`, replacing any existing
`Geralt over Rust` folder. Do not extract both variants together. v1 remains available separately
as `Geralt_over_Rust.zip`; it is not modified by this build.

1. **Selection and icon.** Record which ZIP was installed and verify the HUD icon and the Rust
   head unit load without an error. Check the selected silhouette in the menu and lobby; the
   unselected ponytail must not appear.
2. **Face, eyes and cutouts.** Inspect the face, eye placement, lash cards and hair alpha from
   the front and both sides under the lobby/menu lighting. Look for missing cutout strands,
   opaque blocks, normal-map inversion, texture bleed into the other hairstyle's atlas cell,
   or a misplaced/empty portrait.
3. **Neck and movement.** From front, side and back close-ups, confirm the old triangular patches
   and texture distortion are gone; check that the neck skin meets the collar without a gap,
   floating surface or body intersection. Turn the head and check ordinary heist movement for
   neck pinching, hair clipping and deformation. The corrected packs retain the original NIF neck
   and add no synthetic neck bridge.
4. **Evidence.** Record the exact variant filename and its `.sha256` digest, game resolution and
   graphics settings; include menu/lobby screenshots and the session's crash/BLT logs. The offline
   topology, UV, normal, texture and render checks do not establish in-game behavior.

## `Geralt_over_Rust` — the split head: outline and beard, one session (2026-11-29, D108 + D109 + D111)

The tracked zip is the two-atom build: the face, teeth and eyes are an opaque `mtr_head` that carries
vanilla's contour template, the hair/beard/lash cards are a masked `mtr_hair` beside it, and the card
cutout is 0/255. Two symptoms are on trial together — the missing wall outline and the bright speckled
beard. Both were reported against earlier bytes, so nothing here is confirmed yet.

0. **The beard's colour moved again (D109 -> D112).** It ships at 0.45 of the tracked diffuse now
   (was 0.65): the owner's in-game captures of the D109 build still read silver grains against the
   face. The hair tile moved as well: its levels remap now lands the crests at ~108 (was 156) after
   the same captures showed the D111 tile near-white under the game's key light, and the strand cards
   carry the orthonormal tangent frame from D111 (`|U·V|` was max 0.195). If the beard and hair now
   read as one mass of dark grey with no strand separation in either, that is the single most useful
   thing to report — the two constants it would move are `HAIR_LEVELS_OUT_HI` and `BEARD_RGB_GAIN`.

1. **The outline.** Whatever you did the first time (behind a wall, outline up), do it again with this
   zip installed. What to look for: the outline follows the suit up the collar **and onto the head** —
   the skull, the ears, the jaw. The hair and beard cards will not be in it (vanilla's `mtr_hair` carries
   no contour either, so the outline hugs the scalp and the strand tips stick out past it). A head-shaped
   hole in the outline means the shell atom still is not being drawn by the pass.
2. **The beard, in the same session.** Lobby lighting first, then a heist. The old symptom was a bright
   speckled mass — pin-holes where filtering ate the strands. What to look for: continuous strands, no
   white background coming through the cards, the beard reading darker than the face instead of glowing.
3. **The face, because the split moved it.** It is a different material now, so confirm the face still
   shades normally (skin, eyes, teeth) and nothing has gone flat or unlit. It is drawn by atom 0 on its
   own template — if *it* is black, the split is wrong and this is a stop-and-report, not a tweak.

Failure modes worth naming when you report:

- **the whole head black** — D107's failure returning through the shell material; say so explicitly,
  it changes what gets tried next;
- **the head lit but still no outline** — the contour is not per-material in the build the game loaded,
  and the next thing to measure is which drawables the pass covers at all;
- **the outline present but ragged at the collar** — two atoms means two bounds; the seam is a thing to
  measure, not a guess.

The sheet that shows the split offline is
[`docs/renders/geralt/model/over-rust/geralt_contour_sheet.png`](../renders/geralt/model/over-rust/geralt_contour_sheet.png)
(gold = atoms the outline pass can see, rust = the ones it cannot). It is a material diagram, not a lit
render: it proves which material each atom is on, not what the game will draw.
