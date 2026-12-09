# Miranda VO over Hila — callouts to supply

> **Current status (closed through D135 / D138 / D139 / D142):** `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` ships **`1,062` `.stream` files + `7` `.ogg` Vorbis-fallback clips** across `100%` pure purpose-authored Mira MP3 takes (`0` ME2 OGGs active):
> - **`regular_vox` (`85/85` slots, `860` `.stream` + `27` Vorbis hybrid fallback, `0` `left_vanilla`):** `156` takes (`41` round-robin pools; Whisper-small verify: `144 MATCH / 12 PARTIAL / 0 DIFFERS`) from `LAWSON VOICE (PAYDAY 2).7z` (`36/36`), `Mira 2026.12.05.7z.001` (`41` regular + `2` mission = `43/46`, D135), and `Mira 20261205 2.7z` (`75` regular + `37` mission = `112/112`, D138).
> - **`robbers_mission_gen` (`202/202` Hila-exclusive IDs, `0` `left_vanilla`):** `174` IDs via `41` `mission.*` slots (`67` takes in `packs/hila_miranda/mission_takes.csv`, `17` pools; Whisper-small verify: `58 MATCH / 9 PARTIAL / 0 DIFFERS`) + `28` IDs reusing `8` `regular_vox` slots, completed by `Mira 20261205 3.7z` (`28/31` used; `mission.greeting` take 2 stays transcripts-only, D139).
> - **Named teammate callouts (only open optional item):** `call_teammate.hoxton` (`"Arivus!"` / `"White boy!"`) and `call_teammate.rust` (`"Geralt!"`) have dedicated slots; all other `142` `Call <Name>` IDs across **18 teammates** route to `call_teammate.hey_you` (`2`-take `"Hey!"` pool). D139 briefly split `call_teammate.clover` (`"Lira!"`), and D142 (2026-12-08) reverted it back into `call_teammate.hey_you` (`f21n_sin` back in `move.follow`; the `3` `"Lira!"` MP3s stay in `Mira 20261205 3.7z` as provenance and do not ship).

Original 2026-12-05 recording brief (kept below as provenance for what `Mira 2026.12.05.7z.001` and `Mira 20261205 2.7z` answered). Current tables live in `shared/slots.csv`, `shared/cuts.csv`, `packs/hila_miranda/takes.csv`, and `packs/hila_miranda/mission_{cuts,takes}.csv` (see [`README.md`](README.md)); pack sizes and hashes are printed by `make -sC tools/pd2-las status`. Avoid ME2-specific names, ranks and ammo jargon.

**Historical note on Sections 1 & 2 below:** both asks are **closed** (all 18 `removed` slots in Section 1 and 9 of 10 ME2 upgrades in Section 2 landed in D135, and D138 replaced all remaining ME2 OGGs and cleared all `left_vanilla` IDs). “IDs” means Hila IDs assigned to a slot, *not* separate recordings needed; text in quotation marks in the historical tables describes the pre-D135 state, not what ships today.

## 1. Missing callouts — the 2026-12-05 ask (all 18 now ship; the table is the reasoning)

| Slot | Hila IDs | Suggested Miranda line to supply | Why the old ME2 cut was rejected |
| --- | ---: | --- | --- |
| `pager.clear` | 32 | “Nothing to report. All clear.” | “Understood” acknowledges a radio call; it does not clear suspicion. |
| `assault.ready` | 18 (17 ADPCM) | “Get ready. They're coming!” | “Ready” describes her own readiness, not a warning to the crew. |
| `move.this_way` | 15 | “This way! Follow me!” | “Come on” urges movement but does not give a direction. |
| `kill.taser` | 10 | “Taser down!” | “Nice shot” does not identify the special enemy. |
| `civ.talk` | 9 | “Talk. Now.” | “What happened?” sounds curious, not like a hostage interrogation. |
| `hurt.medic` | 9 | “I need a medic bag!” | “I don't know how much more I can take” does not ask for a bag. |
| `kill.medic` | 9 | “Medic down!” | “Not anymore” does not identify the dead medic. |
| `hurt.hit` | 8 | “I'm hit!” | “We're getting slaughtered up here” concerns the team, not Miranda's injury. |
| `mark.guard` | 7 | “Guard, over there!” | “Patrols” does not identify the guard being marked. |
| `mark.medic` | 7 | “Medic, over there!” | “It's a med” is a clipped fragment. |
| `tech.fix` | 6 | “Fix it! Get it working again!” | “You'll have to do it” delegates a tutorial task, not a drill/hack repair. If the drill and computer contexts need different wording, split the routing before recording two variants. |
| `civ.ties` | 5 (3 ADPCM) | “Tie them up!” | “Just lie still” does not mention restraints. |
| `nade.generic` | 5 | “Grenade out! Heads up!” | “Heads up” alone was judged too generic for the grenade event. |
| `tech.comp` | 5 | “The computer's jammed. Get it running!” | “Activate the console” is the wrong direction of speech for a stalled hack. |
| `drop.body` | 4 | “Body bags here!” | “Those bodies” is an incomplete fragment, not a body-bag-case deploy. |
| `move.on_me` | 4 | “On me!” | “Moving out” reports what Miranda is doing; it does not call teammates to follow. |
| `curse.slow` | 2 | “What's taking so long?” | “Hurry!” orders others along; the owner previously rejected it for this complaint slot. |
| `pager.cover` | 1 | “False alarm. All clear.” | “Understood” does not provide the false-alarm cover story. |

These 18 rows total **156** Hila IDs. The three currently non-ADPCM rows are one under `assault.ready` and two under `civ.ties`; the present stream builder does not write them just because new takes exist. `pager.clear`/`pager.cover` should be convincingly casual radio replies, not combat shouts.

## 2. Existing ME2 cuts worth replacing — 9 of 10 upgraded in D135; the table is why

These are **candidate semantic mismatches** in slots that already ship; the existing pack's own fit scores are 8–10, so this is an improvement list, not a declaration that every clip is broken. The count is the slot's Hila ID count; a note about a take number means only the IDs assigned that take play the questionable line. Suggestions are new scripts, not mandatory exact wording.

| Slot | Slot IDs / actual affected | Current ME2-derived take | Better line to provide | Reason / priority |
| --- | ---: | --- | --- | --- |
| `call_teammate.hey_you` | 142 | Six pooled cuts of “You!” cover calls to **18 named teammates**. | One spoken name/call per heister (for example, “Clover!”, “Sydney!”), if named calls are desired. | Biggest identity gap. **Not a one-clip swap:** requires splitting IDs into name-specific slots and validating routing. See note below. |
| `move.hold` | 11 | “Take cover.” | “Hold position!” | Cover is not the same order as staying put. |
| `mark.camera` | 9 | “Security has tightened.” | “Camera! Watch it!” | Describes general security, not the camera being marked. |
| `mark.captain` | 8 | “This Captain.” | “Captain Winters!” | Fragment of an ME2 line instead of a clear PD2 special-enemy mark. |
| `drop.ammo` | 8 | “Grab some more heavy ammo.” | “Ammo bag here!” | ME2's *heavy ammo* wording, not a PAYDAY 2 ammo-bag deploy. |
| `cop.hands` | 5 | “Stop.” | “Hands up!” | A generic stop rather than a surrender command. |
| `loot.secured` | 4 | “Now we've stored it.” | “Loot secured!” | Understandable but scene-bound/awkward for a generic heist confirmation. |
| `mark.generic` | 2 | “Acquiring target.” | “Target spotted!” | Describes acquiring a target rather than sharing a mark with the crew. |
| `revive.hold` **take 5 only** | 29 in slot; **5 use take 5** | “I'm the one who put you back together.” | “I've got you. Stay with me.” | ME2 backstory line in an ordinary teammate revive; the other five takes need not be replaced. |
| `move.go` **take 4 only** | 15 in slot; **2 use take 4** | “Get to the door! Run!” | “Move out!” | Assumes a door that may not be present; the other five takes need not be replaced. |

**Historical lower-priority notes (resolved in D138/D139):** at the time of the 2026-12-05 ask, `ammo.low` used “I'm out” and `move.right` left 5 colliding IDs vanilla (“Be right there” / “Right on”); D138 split `move.coming` / `ack.copy` / `move.down` / `move.over_there` / `move.wrong_way`, replaced all remaining ME2 OGGs with pure Mira MP3s (`0` `left_vanilla`), and D139 completed `robbers_mission_gen` (`202/202`).

**Name-call routing (still the rule if splitting `call_teammate.hey_you` later):** the `142` `call_teammate.hey_you` IDs are calls to Bodhi (9); Sokol, Bonnie, Wolf, Jiro, Scarface/Tony, Dragan, Clover, Chains, Dallas, Jimmy, Houston, Ethan, Sangres and Wick (8 each); and Jacket, Duke and Sydney (7 each). Hoxton and Rust already have separate `call_teammate.hoxton` / `.rust` takes (“Arivus!” / “White boy!” and “Geralt!”); Clover was reverted to `hey_you` in D142. Supplying named calls for any subset requires splitting their IDs and `f21<code>_sin` events into dedicated slots. Keep the original source archives and old takes for provenance; do not silently overwrite them.
