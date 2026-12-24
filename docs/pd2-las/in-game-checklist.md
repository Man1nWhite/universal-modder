# In-game verification checklist

> **2026-12-01:** `Miranda_Custom_over_Hila` (v1) and `Miranda_Custom_over_Hila_GLB` were retired
> and deleted from `dist/` once `Miranda_over_Hila_v2` was accepted in game (D126, D127); earlier
> retired lines (the L4D2 LAS outfit, Geralt split-head/v2, 2B LAS reference) were removed on
> 2026-11-29. **2026-12-15:** `Miranda_over_Hila_v2` was retired and deleted from `dist/` as
> superseded by `Miranda Lawson_over_Hila` (same head + the D137 face-normal tile, D156). What ships
> now is what this page checks: `OfficeSuite_over_Bunny`, `Geralt of Rivia_over_Rust`,
> `Miranda Lawson_over_Hila`, `Arivus_over_Hoxton_v2`, and the three VO packs.

Nothing here can be verified offline — every item needs the running game.
Report failures with the item number and a screenshot.

## OfficeSuite — the jewelry diffuse (2026-11-18)

**Retired, D103:** the LAS pack is gone. The outfit installs only as
`dist/Miranda/OfficeSuite_over_Bunny.7z` (extract `OfficeSuite over Bunny/` into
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

Install `dist/Miranda/OfficeSuite_over_Bunny.7z` as above. The body has no hands in it: everything from where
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
2026-11-26 (D83), as was the native Hila override.

## Retired: `OfficeSuite_Head` and the native Hila override

Both packs are gone from `dist/` (2026-11-26), and so is the Romance line they were built from, so
this page has no install steps for them and no checks left open. What was left unconfirmed at the
time stays on the record in [`HANDOFF.md`](HANDOFF.md): the lashes on the `opacity:` shader, the neck
under the collar, and whether the mask came back — none of them was ever seen in game.

## `Miranda_Lawson_VO_over_Hila` — audio only (2026-11-24, dropped 2026-11-25)

**This pack no longer ships (D61).** It was installed on 2026-11-24 and vanilla Hila still played;
the keying was re-verified against the loaders and was right, so the route itself never produced a
line. The id-keyed stream pack below does, and it is the only one in `dist/Miranda/`. The steps stay as
the record of what was asked of it, and as the checklist a future pack on that route would start
from; the packaging contract (and the reason for the drop) is in
[`voice_lines_vox/REFERENCE.md`](../../voice_lines_vox/REFERENCE.md).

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

The only Hila voice pack that ships: SuperBLT alone plays all **1,062 `.stream` files** — 860 in
`regular_vox` + 202 in `robbers_mission_gen` — across all **85/85** `regular_vox` slots + **41**
mission-bank slots (D135, D138, D139). BeardLib 5.x (with SuperBLT XAudio) is optional and activates
the bundled eight-slot `<Sounds prefix="rb21">` Ogg Vorbis fallback (`voicelines/mira_*.ogg` +
`hooks/beardlib_sound_fix.lua` across 15 bark events) for the **27 Wwise Vorbis** ids that cannot
be written as ADPCM `.stream` files: 35 OGGs/14 events on seven Vorbis slots, plus D172's three
`mira_move_hold` OGGs and one strict `rb21`+`assault` `f48x_any` redirect. Ids left vanilla in `regular_vox`: `0` removed-slot ids and
`0` `left_vanilla` ids (`11` keyword-collision ids were resolved in D138). All 202 mission-bank ids
are written (`0` vanilla). **Heard in game on 2026-11-25: the user installed the earlier build and
reported it works — the tracked pack has grown since (`Mira 2026.12.05.7z.001`, then `Mira 20261205
2/3.7z`) and NONE of that expansion is heard in game yet.** The bytes heard on 2026-11-25 are not
the tracked ones.

1. **It replaces at all.** Play Hila in any heist with the stream pack as the *only* Hila voice pack
   installed: the movement and interaction barks are Miranda. Passed 2026-11-25 — this is the check
   the BeardLib pack failed on 2026-11-24, so the id-keyed route is the one that works.
1a. **The two clips the 2026-11-25 report named.** Both were cut inside a word and re-cut by
   measurement (`slot_picks.csv`, `tests/test_vo_cut_edges.py` — renamed from `test_hila_cut_edges.py` in D131):
   - The `Down. Now.` pool (46 ids) should say **"Keep your head down,"** and stop there — no fragment of
     "Shepard" after "down". It used to end 0.2 s inside that name and played as "keep you head down,
     Shep".
   - The `Hey, you.` pool (158 ids) should say **"you take point"** — three words, not just "you".
     *(That check is history: D67 made it one shouted "You", D138 the 2-take "Hey!" pool this slot
     plays now. Since 2026-12-08, D142, the slot answers `142` ids — Clover's 8 are back in it — and
     Clover's call is the generic **"Hey, you."** again; no named callout ships for her.)*
     It used to start on the "-ard" of "Shepard," and end on the next word's fricative.
   If either still sounds wrong, note whether it is *cut short* (the line stops mid-way) or *cut
   wrong* (a fragment of the neighbouring word): the first is a playback-length question, the second
   is another edge to move, and they are different fixes.
1b. **The two clips the next report named** (2026-11-25, same day):
   - The `Stop.` pool (5 ids) should say **"Stop."** as one whole word. It used to play a chopped "smi",
     because 0.420 s of the source is the start of "smiling", not the end of "stop". If it still
     sounds odd, say whether a fricative is missing from the front or the word is cut off at the
     back — those are the two edges, and they move independently.
   - The `No calls.` pool (1 id) is now **"I'd rather we didn't."** rather than "There's nothing we can do,".
     It is the pick the pack's vocabulary allows for *don't make that call*; if a better-sounding
     take exists, it can only be another line from the same archive.
1c. **The `Hey, you.` pool is one word now** (2026-11-25, same day). It shipped 0.667 s of
   "you take point" and the report heard "just you"; the shipped `.stream` decodes as three
   syllables, so the line is now a single shouted "You" (0.289 s). Call a teammate: one clear
   word, not a clipped one. If it still sounds cut, the game is stopping the line before the file
   ends, and the next lever is the vanilla length rather than the cut.
1d. **All 85 `regular_vox` slots + 202/202 `robbers_mission_gen` IDs now ship (2026-12-05 D135/D138/D139; Vorbis-slot takes expanded 2026-12-10 D141 to `35` fallback OGGs; D172 brings the total to `38`; not yet heard in game).**
   100% of active clips are purpose-authored Mira MP3 takes (`0` ME2 OGGs active, D138) from
   `references/voice/Miranda/` — the five recording batches (LAWSON, the three 2026-12-05 Mira
   batches at −1.5 dBFS, and 2026-12-10) unpacked into the folder 2026-12-13 with the archives
   deleted (D141: the seven Vorbis slots' fresh takes),
   including all 18 previously removed slots, all 9 D135 upgraded slots, all 5 D138 movement/ack
   sub-slots (`Copy that.`, `On my way.`, `Down.`, `Over there.`, `Wrong way.`), and all
   `202` Hila mission-bank IDs (`41` mission-bank slots + `8` reused `regular_vox` slots). Only the
   `27` Wwise Vorbis IDs remain skipped on the `.stream` layer (covered by the bundled BeardLib
   `<Sounds prefix="rb21">` Ogg fallback (`35` Vorbis takes before D172; `38` total now, including
   three scoped `mira_move_hold` takes) when BeardLib 5.x is installed;
   `0` `left_vanilla` IDs remain).
1d-i. **D172 Hila route corrections — offline/XML/LuaJIT verified, NOT heard in game.** With
   BeardLib enabled and `Log Sounds` on, trigger Hila's assault `f48x_any` barks. IDs `35750267`,
   `157308488` and `230563670` must use the three-take `mira_move_hold` OGG pool, while their
   `f03a_sin`/`f03a_plu` routes retain their existing `Do not move.` numeric streams. Hila control
   (`378357184`), sources with no switches, and other heisters must not take the scoped redirect.
   Without BeardLib, only the numeric routes play. Also listen for `407710018` using the `On my way.`
   pool take 2 (“On my way!”), `419538427` using take 1, and the two `Wait.` IDs `647665008` /
   `648546553` retaining “Wait for it!”. Their raw `g67` evidence does not create a second shared
   canonical owner; `g67` keeps its own take, and the shared assault map remains `f48x_any`.
   Record the heard line, heister, wave state, event and numeric ID from the log; offline traces are
   not listening verification.
1e. **`Geralt_VO_over_Rust` v2 — user-tested 2026-12-10; drill routes corrected in the follow-up build.**
   Extract `Geralt VO over Rust` from `dist/Geralt/Geralt_VO_over_Rust.7z` into
   `PAYDAY 2\assets\mod_overrides\` (or `PAYDAY 2\mods\`, never both; requires SuperBLT + BeardLib).
   The user's first test reported Rust on hostage orders, only some civilian-threat lines heard, a repair
   bark at drill completion, and Miranda's Hila voice on a retreat line. The installed ZIP hash was not
   measured. The current candidate is the tracked `dist/Geralt/Geralt_VO_over_Rust.7z`; its adjacent
   `.sha256` sidecar identifies the build, which still needs an in-game pass.

   **Drill fix in this build:** `g21` (drill mounted) uses the two `Сверлим!` takes; `d04_sin` (jammed
   thermal lance) uses the repair pool; `g22` (post-repair) and `v23` (drill done) now use the two-take
   `Готово!` pool, shared with `v07`. Verify all three phases in game.

   **Hostage routes to check separately:** since the 2026-12-10 phrase matrix every event sits on the
   pool whose reference lines match the sheet phrase — `f03b_any` (“And don't move!”) → `geralt_civ_dontmove`
   (5 takes, the two no-phone takes merged in); `f03a_sin/plu` (“Stay Down!”),
   `f02x_sin/plu` (“Get Down!”) and `f02b_sin` (“I told you
   to get down!”) → `geralt_civ_down` (3 takes); `g27` (“Watch the Civilians”) → `geralt_civ_watch` (3) — all
   redirected for Rust (`rb16`). Two owner remaps ride in the same build: `s13` (bodybag placed)
   plays the “Мешки тут!” take as `geralt_drop_body`, the `g29|g60` curse pool gained
   “Зараза, сука, падла!”, and `geralt_downed_need_help` (`f11*`) lost its only take — expect vanilla Rust
   when a downed heister calls for help. `f46x_any` (Taxman Interrogation) is the interrogation pool's event but has no
   Geralt take, so it plays vanilla. The escort order is routed too: `f40_any` is the
   `escort_keep/escort_go` “Get Moving!” event and plays Geralt’s “Следуй за мной!” take (D174 retired `f41_sin`/`f41_plu`:
   FNV-1 of both names hits no object in any of the 143 shipped banks, so they could never fire).
   The `f21*` family keeps its existing named teammate-call routes (where present), and `f38_any`
   remains the generic squad-follow event; neither is used as a hostage route.
   The Geralt redirect is scoped to Rust (`rb16`) and does not change Hila's separate voice route.
   The take lasts 1.570 s versus `geralt_move_this_way`'s measured 0.51–0.79 s vanilla range, so check that
   the full Russian phrase finishes in game; if it is cut, it needs a shorter recording.

   The three civilian command groups that still carry events (`geralt_civ_dontmove`, `geralt_civ_down`,
   `geralt_civ_watch`) have their recorded take pools in the XML; the two drop-weapon takes ride
   `geralt_cop_hands` on `l01x_sin`. Each pool is a
   `<random>` choice, not an enforced round-robin: the LuaJIT test fixture cycles through every member
   to prove that each file is loadable, but the game may repeat a choice and a short test may miss a
   variant. When testing, compare repeated triggers of the *same event*; enable BeardLib's Log Sounds
   and note each `Incoming sound check: ID … Prefixes …` line. The v2 source has no separate
   interrogation/talk or cable-tie Geralt take; the cable-tie pool still falls through to Rust. If any listed
   escort/threat event still plays Rust, record its ID and prefix too.

   A Miranda/Hila retreat bark is expected when **Hila** is the speaker: her existing pack redirects
   `p24` under `rb21`; Geralt's `p24` redirect is scoped to `rb16` and must not intercept Hila. If
   Miranda was heard as Rust/the player instead, record which character was speaking and the log line.
   Also verify mask-on (`a01x_any` / `p01`), Inspire (`g18`), special marks/kills, calls to Hila
   (`f21ab_sin`) and Old Hoxton (`f21d_sin`), uncovered Rust barks, and three menu → heist → menu
   cycles to check the BeardLib `Sound:Open()` lifecycle fix. The earlier shared-bank stream pack was
   retired and deleted 2026-11-28 (D89).
1g. **Take variety (D133, updated to exclude `"thermal clip"`).** Eight slots now rotate their
   takes round-robin across their ids, so the same bark triggered repeatedly plays a different clip
   each time: the generic teammate-call pool (6 x "You"), the movement pool ("Follow me!" / "Moving out." /
   4 x "Come on."), the `Down. Now.` pool ("Down! Now!" / "Get behind cover now!" / "Get into cover!" / "Keep
   your head down." / "Stay in cover." / "Find some cover"), and the new pools — the revive-hold pool
   ("Get up and walk it off, you cry baby!" / "Wake up." / "Do you hear me?" / "We're here to help
   you." / "I'm the one who put you back together." / "Don't die."), the curse pool (6 x "Damn it!"),
   the win pool ("Excellent." / "Nice work." / "Perfect." / "Excellent choice." / "Not bad." /
   "Coast is clear."), the go pool ("Let's go," / "Let's go!" / "We need to move fast." / "Get to the
   door! Run!" / "We should go." / "Hurry!"), and the tech pool
   ("Something's wrong." / "That can't be right." / "There. On the monitor."). (`Low ammo.` keeps its
   single clean `"I'm out"` take; `"thermal clip"` takes are excluded by rule.) To hear the rotation,
   trigger one bark several times in a row (calling a teammate is the easiest). Two things to
   judge by ear: the revive-hold take 5 stops on the decay of "together" because the source
   has no pause there; and the older clips that stop on energy (the spot take, the downed-fight take,
   `Down. Now.` takes 2/3/6, `Hey, you.` takes 3/4, the drilling take — audit §8 of
   `docs/audits/2026-12-01-whisper-clip-check.md`, deleted with the old audits, D182) may sound abrupt.
1f. **`Arivus_VO_over_Old_Hoxton` — current id-keyed `.stream` pack (D154/D157; not yet heard in game).**
   Install `dist/Arivus/Arivus_VO_over_Old_Hoxton.7z`: close PAYDAY 2, then extract the whole
   `Arivus VO over Old Hoxton` folder into `PAYDAY 2\\mods\\` (not `assets\\mod_overrides\\`).
   SuperBLT is required, and BeardLib 5.x for the event redirects below. Remove any
   older Arivus VO folder first and leave only this pack installed.
   - Confirm the mod folder loads without an error. Play as Old Hoxton and with him as an AI/co-op
     teammate; check regular barks and the supported mission-bank lines. In particular, listen for
     movement/escort, Inspire, civilian-command and teammate-call barks. The pack replaces by numeric
     voice-line ID using `.stream` files.
   - Owner report, 2026-12-23 (installed hash not measured): the Gage package pickup said «Понял!»,
     and calling Rust and Hila over was silent. Recheck on the rebuilt pack, in first person: call
     Rust over → «Геральт!»; call Hila over → «Миранда!»; pick up a Gage package → «Нашёл!» or
     «Нашли!». A bot's reply to a call must still be «Понял»/«Да»/«Ага». These three play through
     BeardLib (`rb5` redirects of `f21w_sin`, `f21ab_sin`, `g92`).
   - The other voiced events whose shipped ids are Wwise Vorbis go through BeardLib too
     (`VORBIS_EVENTS` in `tools/vo/arivus.py`). Check in first person: call another heister over
     («Следуй за мной!»/«Эй!»); while cuffed, ask for help («Помоги снять наручники!»); spot a
     Bulldozer, Shield, Taser, Cloaker and Sniper, both between and during assaults; a jammed drill
     («Дрель остановилась!»). As an AI or co-op Hoxton only, never from his own first person: smoke
     («Дым!», `g40x_any`), `g50`, `g70`, `s09c`. Vorbis events without a take stay silent.
   - The current build writes all 1,558 regular IDs and 472 mission-bank IDs: 1,177 + 304 voiced
     streams and 381 + 168 deterministic silent stubs (549 silent total). An unvoiced ID is expected
     to be silent, not vanilla. Record any unexpected spoken line and its numeric ID from the game log.
   - D172 adds five bank-only guard IDs (`7447989`, `27994648`, `186725058`, `189384261`,
     `251079634`) on exact `f37_any`/`rb5`/control traces and three camera IDs (`30173123`,
     `116436974`, `174236759`) on `f39_any`/`rb5`/control. Listen for the Russian guard/camera pools
     as Old Hoxton and as an AI teammate. These eight IDs have no community-sheet/ASR row; their
     curated take text is not represented as an invented sheet transcription. Not heard in game yet.
2. **Arivus loader/noise.** `mods/logs/` should show `Arivus VO over Old Hoxton` loaded with no
   error; its `main.xml` registers one `<Sounds prefix="rb5">` block and the shared XAudio hook.
3. **Line-by-line, not event-by-event.** A heist-scripted line Hila speaks as an NPC keeps Hila's
   voice (the `robbers_mission_gen` bank); a heister bark that is still Hila's is either one of the 27
   Vorbis ids (`voice_lines_vox/voices.csv`, `heister=Hila`, `vorbis=true`) or a second pack writing the same
   ids after this one.
4. **Length.** A replacement keeps its clip length (0.22–1.95 s), so a replaced line can be shorter or
   longer than the vanilla one. No subtitle changes: those still show Hila's line.
5. **First person.** Nothing to check — audio only.

## Arivus over Old Hoxton v2 — Blender re-sculpt, `.model` fixes, rig rescale & contour (D97, D101, D102, D128)

Pack to install: `dist/Arivus/Arivus_over_Hoxton_v2.7z` → extract the `Arivus over Hoxton v2`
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

Pack to install: `dist/Miranda/OfficeSuite_over_Bunny.7z` → extract the `OfficeSuite over Bunny`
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

## `Geralt of Rivia_over_Rust` — the XPS head, head only (2026-11-29, D113 — **accepted, done**)

**Done:** the owner's in-game screenshots of 2026-11-29 accepted this build — head, white hair, beard,
scar and eye colour all read correctly, with and without `a_head` sunglasses. The steps below stay as the
record of what was checked (and of what to re-check if the pack is ever rebuilt).

Pack to install: `dist/Geralt/Geralt of Rivia_over_Rust.7z` → extract the `Geralt of Rivia over Rust`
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
`Miranda_over_Hila_v2` superseded v1 in game; the 2026-11-30 capture batch has been pruned as
retired-build evidence. Use `Miranda_over_Hila_v2` below for Hila.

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
`Miranda Lawson_over_Hila` — the same head with the supplied face normal tile — was rebuilt with it.
Steps 1, 3 and 4 stand as checked. The rebuild has not been in game.

Pack to install: `dist/Miranda/Miranda Lawson_over_Hila.7z` → extract `Miranda Lawson over Hila`
into `PAYDAY 2\\assets\\mod_overrides\\`. Hila only. (The v2 pack's build was verified in game
before it was retired in D156; v3 carries the same head with the D137 neck fixes and the
supplied face-normal tile, and has not itself been seen in game.)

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
   lashes, matte raven-black hair with no wet-plastic glare) and BlackMarket portrait icon reflecting
   the v2 hair and skin tone.
4. **Accessories.** Sunglasses, beret, and masks against the wider hair temples and sides.


## Arivus VO over Old Hoxton — the 2026-12-18 placement pass (D173)

Install `dist/Arivus/Arivus_VO_over_Old_Hoxton.7z` (mods folder) and play Old Hoxton. Each item
names what should be heard, not what the file is called; a line in the wrong moment is a failure of
the slot, not of the take.

1. **Critical revive** — go down three times in one heist with a bot nearby: the third-revive bark
   is «Ты выглядишь плохо, ещё раз не выживешь», not an Inspire shout. **Revive hold** — a teammate
   starts reviving you: «Сейчас подниму».
2. **Blinded** — let a flashbang land on you: the `I'm blinded!` pool plays «Я ослеп». Throwing a flashbang
   yourself must not play it.
3. **Civilians** — shout at a civilian from cover: the pool now includes «На землю», «Лицом в пол»
   and «Шевельнёшься! Пристрелю не думаю». They are shouts for a civilian, never for a teammate.
4. **Unit marks and kills** — mark and then kill a Dozer, Medic, Sniper, Taser and Shield: the mark
   names the unit, the kill confirms it. With four ids per kill slot only four lines of each pool
   can play (D173); hearing «Минус Бульдозер» instead of «Бульдозер мёртв» is expected variety,
   hearing one unit's line on another unit is not.
5. **Camera and guard whispers** — in stealth, mark a camera and a guard: the takes are whispered.
   The three shouted ones were deleted, so no mark shout should stand out in a quiet heist.
6. **Mission callouts** — find a crowbar («Монтировка»), breach a wall («Взорвём дверь»), search a
   room («Ищем»/«Ищите»), spot the mark («Вот он»), hear «Мюрки здесь» on Murkywater. Note that
   «Следующий пункт» («Продолжаем») cannot play yet: no id in this bank answers `v09`.
7. **Small talk** — ack a HUD order («Да», «Ага», «Хорошо», «Сделаю», «Ясно», «Понял»), put the
   mask on («Поехали»), call Geralt by name («Геральт»), ask for cuff help («Помоги с
   наручниками»), tell a civilian to drop the phone («Брось телефон»).
