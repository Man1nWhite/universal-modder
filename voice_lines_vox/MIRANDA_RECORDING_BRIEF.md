# Miranda VO over Hila — callouts to supply

Working recording brief, 2026-12-05. This is **not** a pack change or a claim that these clips have been heard in game. It uses `shared/slots.csv` (`status`, `uses`, `cut_line`, `clip_text`), `shared/cuts.csv` (Vorbis/vanilla exclusions), `packs/hila_miranda/takes.csv` (the actual shipped takes), and the `hila_stream_map.csv` inside `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` (take assignments). The suggested words below are **new script proposals**, not Miranda quotes or verified game dialogue. Deliver one clean, dry recording per requested line; the builder must still be wired and rechecked before anything ships. Avoid ME2-specific names, ranks and ammo jargon.

**Start with the missing table.** All 18 `removed` slots currently have no fitting take and stay vanilla Hila (156 numeric IDs; 3 are Wwise Vorbis, leaving **153 ADPCM IDs potentially writable** after a validated route change). A new audio file does not automatically enable the slot. “IDs” below means Hila IDs assigned to that slot, *not* the number of separate recordings needed. For example, a single `pager.clear` take can cover 32 IDs. Text in quotation marks under “Old ME2 attempt” is the *rejected* cut, not a clip currently shipping for that slot.

## 1. Missing callouts — record these first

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

## 2. Existing ME2 cuts worth replacing or reviewing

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

**Lower-priority polish, not necessarily bad:** `ammo.low` (16 IDs) uses “I'm out” rather than explicitly “Low on ammo!”; `move.right` has 9 assigned IDs, but **5 are deliberately vanilla** because their Hila lines mean “Be right there” or “Right on,” not a rightward direction. A more explicit “Go right!” can improve only the 4 eligible direction IDs without separate remapping for those 5.

**Name-call routing:** the 142 `call_teammate.hey_you` IDs are calls to Bodhi (9); Sokol, Bonnie, Wolf, Jiro, Scarface/Tony, Dragan, Clover, Chains, Dallas, Jimmy, Houston, Ethan, Sangres and Wick (8 each); and Jacket, Duke and Sydney (7 each). Hoxton and Rust already have separate `call_teammate.hoxton` / `.rust` TTS name takes (“Arivus!” / “Geralt!”); replacing those is a separate voice-choice decision. Provide only the names you want recorded; the current `hey_you` slot cannot select a different clip per name without code/data changes.

**Separate from this request:** 35 active slots use purpose-authored Miranda MP3/TTS rather than cuts from ME2. Some have awkward or ASR-partial wording, but they are not counted as missing or ME2-cut defects here. Also outside this table: 14 Hila IDs intentionally left vanilla because their current *slot mappings* contradict their speech, and heist-scripted/mission chatter outside the 887-ID Hila table. Supplying one more line for an existing slot will not fix those mappings. Keep the original source archives and old takes for provenance; do not silently overwrite them.
