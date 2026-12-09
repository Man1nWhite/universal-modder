# Miranda VO over Hila — callouts to supply

> **Status update (2026-12-05, D139 — the current state of the pack; sizes are `make -sC tools/pd2-las status`'s job, so this block does not quote any):** `references/voice/Mira 20261205 3.7z` (31/31 mono 44.1 kHz MP3s, 30 shipped as take rows) is wired into `Miranda_Lawson_VO_over_Hila_Stream.zip` (`1,062` `.stream` + `7` `.ogg`):
> - **`robbers_mission_gen` is complete:** **`202/202`** Hila-exclusive IDs wired (`174` via `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots; `67` takes in `mission_takes.csv`), **`0` `left_vanilla`** — the `56` pending IDs from D138 all have takes now. `mission.greeting` take 2 stays transcripts-only.
> - **`call_teammate.clover` (reversed 2026-12-08, D142):** the `Lira!` takes (22-50) were wired here for the 8 `call_teammate.hey_you`-re-keyed ids, then pulled at the user's ask — the Clover call is generic **"Hey, you."** again (`takes.csv` `158 -> 156`, `slots.csv` `86 -> 85`, `f21n_sin` back in `move.follow`'s 20 come-codes). None of the 3 `Lira!` MP3s ships; they stay in the tracked archive as provenance.
> - **Whisper verify:** `regular_vox` `144 MATCH / 14 PARTIAL / 0 DIFFERS`; `robbers_mission_gen` `58 MATCH / 9 PARTIAL / 0 DIFFERS`.
>
> **Status update (2026-12-05, D138 — superseded by D139 above; the `146/202` and `56 pending` below are the numbers as of that build):** `references/voice/Mira 20261205 2.7z` (112/112 mono 44.1 kHz MP3s) has been wired into `Miranda_Lawson_VO_over_Hila_Stream.zip` (`1,006` `.stream` + `7` `.ogg`):
> - **`regular_vox` is 100% pure Mira MP3:** `85/85` slots (`5` new sub-slots: `ack.copy`, `move.coming`, `move.down`, `move.over_there`, `move.wrong_way`), `156` takes (`41` pools), **`0` ME2 OGGs**, **`0` `left_vanilla`** (`860` `.stream` + `27` Vorbis hybrid BeardLib fallback).
> - **`robbers_mission_gen`:** **`146/202`** Hila-exclusive IDs wired (`118` via `19` `mission.*` slots + `28` reusing `8` `regular_vox` slots; `39` takes in `mission_takes.csv`). The other **`56` IDs across `22` groups** were still `left_vanilla=true` in `packs/hila_miranda/mission_cuts.csv` at this build — D139 closed them (plus optional per-heister named splits inside `call_teammate.hey_you`).
>
> **Status update (2026-12-05, D135):** `references/voice/Mira 2026.12.05.7z.001` (46 mono 44.1 kHz MP3s) has been wired into `tools/vo/hila.py`, `voice_lines_vox/shared/slots.csv`, `voice_lines_vox/packs/hila_miranda/takes.csv`, `voice_lines_vox/shared/transcripts.csv`, `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` (`846` `.stream` files), and `voice_lines_vox/vo_master.xlsx`.
> - **Section 1 (all 18 missing callouts): DONE** — all 18 previously `removed` slots (`153` writable ADPCM IDs + `3` Vorbis) now ship with Whisper-small-verified takes (`80 / 80` slots covered, `0` removed).
> - **Section 2 (ME2 cut upgrades): 9 of 10 DONE** — `move.hold`, `mark.camera` (x2), `mark.captain` (x2), `drop.ammo`, `cop.hands` (x2), `loot.secured` (x2), `mark.generic` (x2), `revive.hold` take 5 (+ take 7), and `move.go` take 4 (+ take 7) are shipped. Only **`call_teammate.hey_you`** (per-heister name calls across 18 named teammates) remains open if named teammate callouts are desired in a future batch.

Original working recording brief, 2026-12-05 (kept below as provenance for what `Mira 2026.12.05.7z.001` answered). It uses `shared/slots.csv` (`status`, `uses`, `cut_line`, `clip_text`), `shared/cuts.csv` (Vorbis/vanilla exclusions), `packs/hila_miranda/takes.csv` (the actual shipped takes), and the `hila_stream_map.csv` inside `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` (take assignments). Avoid ME2-specific names, ranks and ammo jargon.

**Start with the missing table.** *(Ask, 2026-12-05 — **answered and closed**: all 18 `removed`
slots now ship, so `shared/slots.csv` has `0` removed and `85/85` `replaced_tts`; the status block
above is the outcome. Kept for the reasoning, not as work.)* All 18 `removed` slots have no fitting
take and stay vanilla Hila (156 numeric IDs; 3 are Wwise Vorbis, leaving **153 ADPCM IDs potentially
writable** after a validated route change, which is what D135 then did). A new audio file does not
automatically enable the slot. “IDs” below means Hila IDs assigned to that slot, *not* the number of separate recordings needed. For example, a single `pager.clear` take can cover 32 IDs. Text in quotation marks under “Old ME2 attempt” is the *rejected* cut, not a clip currently shipping for that slot.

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
| `call_teammate.hey_you` | 142 | One generic call (six pooled ME2 cuts of “You!”, now the 2-take `"Hey!"` pool, D138) covers calls to **18 named teammates**. | One spoken name/call per heister (for example, “Clover!”, “Sydney!”), if named calls are desired. | Biggest identity gap, and still open. **Not a one-clip swap:** requires splitting IDs into name-specific slots and validating routing. A `Lira!` batch was tried for Clover on 2026-12-08 and pulled again the same day (D142), so Clover's call is the generic `"Hey, you."`. See note below. |
| `move.hold` | 11 | “Take cover.” | “Hold position!” | Cover is not the same order as staying put. |
| `mark.camera` | 9 | “Security has tightened.” | “Camera! Watch it!” | Describes general security, not the camera being marked. |
| `mark.captain` | 8 | “This Captain.” | “Captain Winters!” | Fragment of an ME2 line instead of a clear PD2 special-enemy mark. |
| `drop.ammo` | 8 | “Grab some more heavy ammo.” | “Ammo bag here!” | ME2's *heavy ammo* wording, not a PAYDAY 2 ammo-bag deploy. |
| `cop.hands` | 5 | “Stop.” | “Hands up!” | A generic stop rather than a surrender command. |
| `loot.secured` | 4 | “Now we've stored it.” | “Loot secured!” | Understandable but scene-bound/awkward for a generic heist confirmation. |
| `mark.generic` | 2 | “Acquiring target.” | “Target spotted!” | Describes acquiring a target rather than sharing a mark with the crew. |
| `revive.hold` **take 5 only** | 29 in slot; **5 use take 5** | “I'm the one who put you back together.” | “I've got you. Stay with me.” | ME2 backstory line in an ordinary teammate revive; the other five takes need not be replaced. |
| `move.go` **take 4 only** | 15 in slot; **2 use take 4** | “Get to the door! Run!” | “Move out!” | Assumes a door that may not be present; the other five takes need not be replaced. |

**Lower-priority polish, not necessarily bad:** `move.right` has 9 assigned IDs, but **5 are deliberately vanilla** because their Hila lines mean “Be right there” or “Right on,” not a rightward direction. A more explicit “Go right!” can improve only the 4 eligible direction IDs without separate remapping for those 5.

**Name-call routing:** the 142 `call_teammate.hey_you` IDs are calls to Bodhi (9); Sokol, Bonnie, Wolf, Jiro, Scarface/Tony, Dragan, Clover, Chains, Dallas, Jimmy, Houston, Ethan, Sangres and Wick (8 each); and Jacket, Duke and Sydney (7 each). Hoxton and Rust already have separate `call_teammate.hoxton` / `.rust` TTS name takes (“Arivus!” / “Geralt!”); replacing those is a separate voice-choice decision. Provide only the names you want recorded; the current `hey_you` slot cannot select a different clip per name without code/data changes.

**Separate from this request:** some active slots used purpose-authored Miranda MP3/TTS rather than cuts from ME2 (all of them do since D138 — see the status block). Some have awkward or ASR-partial wording, but they are not counted as missing or ME2-cut defects here. Also outside this table: heist-scripted/mission chatter outside the 887-ID Hila table (now covered by `packs/hila_miranda/mission_cuts.csv`, D139). Supplying one more line for an existing slot will not fix a slot mapping that contradicts its speech. Keep the original source archives and old takes for provenance; do not silently overwrite them.
