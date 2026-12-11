# Whisper clip check: the shipped Hila `.stream` clips vs `hila_stream_takes.csv`

Date: 2026-12-01. Pack under test: `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`
(`bbef4bf7…e23637`, 699 `.stream` files → 61 unique clips, one per slot).
Base commit: `9e56970`. D129.

> Names since: D131 replaced the per-voice tools with one config-driven builder. The checker is now
> `tools/verify_vo_whisper.py` (`--pack-type hila`), and the takes ↔ report join is
> `tests/test_vo_takes.py`. The findings below are the 2026-12-01 state; D130 records what was re-cut.
> The tracked report is the checker's output for the pack as it stands: re-run on the 2026-12-03
> rebuild (D132) it gave the same 76 clips, transcripts and verdicts (75 MATCH / 1 PARTIAL) and only
> the per-take id counts moved with the corrected routing.

## Summary

Downloaded Whisper (small, CTranslate2 int8, run locally — see Method) and transcribed
every unique clip the pack ships, decoded with the repo's own `wwise_ima` codec, i.e.
exactly the bytes the game plays. Compared against
`voice_lines_vox/miranda_lawson/hila_stream_takes.csv`:

- **14 OGG clips match the table exactly**, 7 more are correct with benign ASR
  artifacts (one-phoneme onset confusion, a hallucinated "And", a documented /d/
  bleed on the 158-id `call_teammate.hey_you` clip).
- **8 OGG clips need re-cuts** (wrong windows, bleeding neighbours, mid-word chops).
  Two of them (`mark.captain`, `downed.want_fight`) play audibly wrong words; the
  takes notes claiming "silence-verified boundaries" on two of the eight are refuted
  by the energy maps below.
- **All 33 Mira TTS takes transcribed for the first time.** Most serve their slots;
  three needed an owner decision: `tech.fix` said "Cups! Now!" (wrong audio for the
  slot — replaced in D130), `civ.killthreat` is off-character ("Stop staring at my
  tits…" — kept by the owner 2026-12-02, §7), `revive.hold` taunts the downed
  teammate ("you cry baby" — kept by the owner 2026-12-02 under the humorous-at-moments
  ruling, §7). Four unit-word takes need an ear check (`cloaker`/`dozer` are
  out-of-vocabulary for Whisper).
- Nothing was re-cut and no pack byte changed: this audit checks, it does not rebuild.
  Recommended windows are listed so the re-cuts are a takes-table edit plus a rebuild.

| Verdict (tool) | n | Meaning |
|---|---|---|
| MATCH | 14 | clip transcript equals the takes table |
| CONTAINS | 8 | expected words present; Whisper adds neighbours (real bleed, §2) |
| PARTIAL | 1 | `caution.watch`: "Book out." for "Look out." — one-phoneme ASR error, clip confirmed good by source timings |
| DIFFERS | 3 | `downed.want_fight` + `move.left` mis-cut; `move.in` was a stale table cell (fixed) |
| NO-SPEECH | 2 | `caution.wait` (chopped tail) + `mark.captain` (wrong word) — both need re-cuts, not just "too short for ASR" |
| TRANSCRIBED-INTENT | 11 | first Mira transcript, wording matches the slot intent |
| TRANSCRIBED-NEW | 22 | first Mira transcript, TTS-authored wording (see §3) |

## Method

- Tool: `tools/verify_hila_stream_whisper.py` (new, standalone — no make target: it needs
  network for the one-time model fetch and heavy pip packages, so it stays out of the
  offline `green` chain like `fit_hila_intents.py`).
- Model: OpenAI Whisper **small**, CTranslate2 int8, run locally via `faster-whisper`
  1.2.1 (`device=cpu`, `compute_type=int8`, `language=en`, `beam_size=5`,
  `condition_on_previous_text=False`). The usual model hosts (Azure/HF) are unreachable
  from the sandbox, so the weights come from four pinned npm tarballs —
  `@skillninja/shortmovie-telop-model-p0..p3@1.0.0` on `registry.npmjs.org` — joined
  to `model.bin` and verified against SHA-256
  `ca732cb1379efc49417d028465f543d83a39de2c61f3027678de103dc404ce73`
  (`--fetch-model` reproduces this; the 237 MB weights are not committed).
- Decode path: `wwise_ima.decode_file` → 44.1 kHz mono → linear resample to 16 kHz
  float32 → Whisper. No ffmpeg involved.
- Follow-ups: full-source transcriptions with word timestamps for 11 OGG sources
  (window placement forensics), 10 ms RMS energy maps for 8 slots (boundary
  verification), and multi-temperature re-runs (0.0/0.2/0.4, beam 10) for the 8
  ambiguous clips (stability check). All stability re-runs agreed with the report
  except `mark.turret`'s homophone spelling (turret/torrent).

Repro:

    pip install faster-whisper py7zr soundfile   # model itself needs no py7zr/soundfile
    python tools/verify_hila_stream_whisper.py --fetch-model build/whisper-small-ct2
    python tools/verify_hila_stream_whisper.py --model-dir build/whisper-small-ct2
    # → voice_lines_vox/hila_stream/whisper_clip_check.csv

## 1. OGG takes confirmed good (21 slots)

Exact matches (14): `cop.hands`, `curse.shit`, `curse.slow`, `drop.ammo`,
`inspire.faster`, `mark.generic`, `move.follow`, `move.hold`, `move.right`, `move.up`,
`revived.thanks`, `spot.generic`, `tech.generic`, `win.generic`.

Benign artifacts (7), each confirmed against the full source with word timings:

- `caution.watch` ("Look out." → "Book out."): the window holds exactly "Look out."
  (words at 0.00–0.18/0.18–0.38, window 0.00–0.47). One-phoneme onset confusion.
- `spot.place` ("There it is." → "And there it is."): window 0.00–0.748 holds exactly
  "There it is," + silence. Leading "And" is a Whisper insertion.
- `move.go` ("Let's go," → "Let's go c-"): 0.5 s clip ends on the next word's onset.
  Heard as "Let's go".
- `call_teammate.hey_you` ("You!" → "You don't.", 158 ids): the documented /d/ bleed
  — "don't" starts at 0.33, the window ends 0.30. Known and intended.
- `tech.drilling` ("we can cut through" → "We can cut through the-"): the splice joins
  mid-word on both ends (A ends 60 ms into "down", B starts mid-"through" and ends
  mid-"cargo"), but the join lands so the ear — and Whisper — hear the intended words.
  Optional cleanup: A `0.000-0.520` → `0.000-0.450`, B `0.800-1.150` → `0.700-1.060`.
- `mark.camera`: expected words confirmed present; the "U.S. government … election"
  tail is a textbook Whisper hallucination loop (worst confidence in the report:
  logprob −0.95, no-speech 0.87; the real neighbours are "Obviously"/"since you were
  last here"). The boundaries still need work — see §2.
- `move.in`: the clip says exactly "Let's get in." — the table cell held the whole
  12-word source sentence, impossible in 0.65 s. Table fixed to "Let's get in"
  (re-scored MATCH).

## 2. OGG takes needing re-cuts (8 slots)

Windows are `t_start`–`t_end` into the source file. "Recommended" values come from
Whisper word timings ± the 10 ms energy maps; verify by ear before cutting — speech is
continuous at most of these boundaries, so the cuts land mid-stream either way.

| Slot | Source | Current (ships) | Actually contains | Recommended |
|---|---|---|---|---|
| `downed.want_fight` | `procer_wakeup_a_S_INT.002.ogg` | 1.480–2.100 | "…healed, but I need" — the key word "you" (starts 2.10) is cut off; Whisper hears "He'll bring it." (no-speech 0.74) | ~1.76–2.26 |
| `mark.captain` | `twrvxl_theswitch_h_S_INT.011.ogg` | 1.335–1.590 | the tail of "Anyala" ("yala") — "Captain" ends at 1.32, just before the window; Whisper hears no speech | ~0.98–1.34 |
| `ammo.low` | `norvx_loyalty_01_h_S_INT.023.ogg` | 2.240–2.660 | "but I'm out of" (ends mid-"of") — the "(silence both sides)" note is wrong; energy is continuous 2.24–2.98 with the only gap at 2.19–2.23 | ~2.30–2.62 |
| `move.left` | `omggra_attack_c_S_INT.021.ogg` | 1.335–1.665 | "…me left" — "time" runs to 1.44, inside the window; heard as "timelapse"/"time limit" (stable across temps) | ~1.44–1.70 |
| `caution.wait` | `norvx_relationship_03_h_S_INT.045.ogg` | 0.560–0.780 | first 220 ms of "wait" (~0.55–0.90), tail chopped; silence runs 0.90–1.24 | ~0.55–0.88 |
| `mark.camera` | `cithub_first_time_d_S_INT.072.ogg` | 0.660–1.750 | "(se)curity has tightened since you" — chops the "security" onset, keeps the "since you" the note claims was trimmed | ~0.36–1.36 |
| `loot.secured` | `norgta_debrief_h_S_INT.029.ogg` | 3.374–4.550 | "(For) now we've stored it in E—" — bleeds both sides, ends mid-word | ~3.64–4.32 |
| `inspire.move` | `endgm2_biotic_success_c_S_INT.006.ogg` | 0.240–1.020 | "(Shep)ard, we need to move!" — the "Shepard" tail (0.24–0.34) is heard as "but" | ~0.36–1.02 |

Notes:

- The takes notes claiming "silence/energy-verified boundaries" (`mark.captain`,
  `move.left`) and "(silence both sides)" (`ammo.low`) are refuted: the energy maps
  show continuous speech at those boundaries (the only sub-−40 dB gaps nearby are
  mid-word stop closures: the /p/ in "Captain", the /t/ in "tightened"/"time").
- `caution.wait` / `mark.captain` NO-SPEECH verdicts are not merely "too short for
  ASR": the windows demonstrably miss or chop the word. Duration alone does not
  explain them — `move.up` (0.21 s), `cop.hands` (0.28 s) and `spot.generic` (0.28 s)
  all MATCH.
- After re-cutting, rebuild the pack and re-run the tool: the report + takes
  `verification` column are pinned together by `tests/test_miranda_takes.py`.

## 3. Mira TTS takes: first transcripts (33 slots)

High confidence throughout (logprob −0.2…−0.7, no-speech < 0.2 except where noted).
Intent = the slot's `cut_line`.

| Slot | Intent | TTS actually says | Fit |
|---|---|---|---|
| `assault.incoming` | Cops incoming. | "Well, let's show them what we're capable of." | rallying line, fits |
| `assault.retreat` | They are pulling back. | "They're falling back to regroup!" | fits |
| `civ.dontmove` | Do not move. | "DON'T FUCKING MOVE!" | apt, profane |
| `civ.down` | Down. Now. | "Down! Now!" | exact |
| `civ.killthreat` | Bunker down | "Stop staring at my tits and hit the fucking ground!" | **kept by the owner 2026-12-02** (§7): sexualized + profane, off-character for Miranda — ships as transcribed anyway |
| `civ.nophone` | No calls. | "On the ground! Don't even try to take a fucking selfie with me!" | on-intent, profane, long (4 s) |
| `cop.cuffs` | Cuffs. Now. | "Help me with these cuffs!" | reads as needing help; acceptable |
| `cop.drop` | Don't. | "Drop your gun!" | better than the label |
| `cop.kneel` | On your knees. | "On your knees!" | exact |
| `downed.need_help` | I need help. | "I need backup!" | fits |
| `drop.fak` | First aid here. | "First aid here!" | exact |
| `drop.medic` | Medic bag here. | "Medic bag here!" | exact |
| `inspire.get_up` | On your feet. | "Don't you fucking dare!" | "don't you dare (die)" — apt, profane |
| `inspire.run` | Run. | "Move it!" | fits |
| `kill.cloaker` | Cloaker down. | "Cloak Unneutralized" (stable across temps) | **ear-check**: likely an ASR re-segmentation of "Cloaker neutralized" ("cloak-er-neutralized" → "cloak-un-neutralized"), but a genuine "un-" would invert the meaning |
| `kill.dozer` | Dozer down. | "Those are neutralized!" | likely "Dozer neutralized!" — "dozer" is OOV for Whisper (/doʊzər/ → "those are"); ear-check |
| `kill.shield` | Shield down. | "SHIELD NEUTRALIZED!" | fits |
| `kill.sniper` | Sniper down. | "The Sniper is no more!" | fits |
| `mark.cloaker` | Cloaker. | "It's Cloca!" | likely "It's a cloaker!" (dropped /kər/); ear-check |
| `mark.dozer` | Take out the armor | "Those are spotted!" | likely "Dozer spotted!"; ear-check |
| `mark.shield` | Shield. | "It's a shield!" | fits |
| `mark.sniper` | Sniper. | "Sniper! Be careful!" | fits |
| `mark.taser` | Taser. | "TASER!" | exact |
| `mark.turret` | Turret. | "Turret! Dead ahead!" ("TORRENT" spelling at some settings — homophone, audio confirmed) | fits |
| `mask.go` | Let us begin. | "Are you ready? Showtime!" | fits |
| `move.generic` | With me. | "Follow me!" | fits |
| `nade.grenade` | Grenade. | "Grenade!" | exact |
| `nade.smoke` | Smoke. | "Smoke!" | exact |
| `nade.tear` | Tear gas. | "Tear gas!" | exact |
| `revive.critical` | Stay with me. | "Pull yourself together! You've been through worse!" | fits |
| `revive.hold` | I have you. | "Get up and walk it off, you cry baby!" | **kept by the owner 2026-12-02** (§7): taunts the downed teammate, but comedic — covered by the humorous-at-moments ruling |
| `tech.drill_jam` | Drill jammed. | "Great! The drill is jammed!" | fits (sarcastic, very Miranda) |
| `tech.fix` | Fix it. | "Cups! Now!" (stable across temps) | **wrong audio for the slot**: no drill-repair phrasing sounds like "cups"; the take (a `......Now.` fallback file, not a `Mira-tech.fix` take) should be replaced or the slot left vanilla |

Notes:

- The five `......` filenames (`cop.cuffs`, `cop.drop`, `cop.kneel`, `mark.taser`,
  `tech.fix`) are truncated literally in `LAWSON VOICE (PAYDAY 2).7z` — the archive
  listing confirms there is no hidden prompt text to recover.
- `cop.cuffs` "Help me with these cuffs!" is the weakest fit after the flagged three:
  it asks for help rather than giving an order. Left to the owner; not flagged in the
  table.

## 4. Files changed

- `tools/verify_hila_stream_whisper.py` (new): the checker, incl. `--fetch-model`.
- `voice_lines_vox/hila_stream/whisper_clip_check.csv` (new): the 61-row machine report.
- `voice_lines_vox/miranda_lawson/hila_stream_takes.csv`: `verification` on all 61
  rows (verdict + transcript, audit pointers on the 13 rows needing attention),
  `clip_text` filled for the 33 Mira takes + `move.in` corrected to "Let's get in".
- `tests/test_miranda_takes.py`: the provenance test now joins takes ↔ report.
- `voice_lines_vox/README.md`: the "Whisper was not run" paragraph updated.
- `docs/pd2-las/DECISIONS.md`: D129.

## 5. Limitations

- Machine transcription is not listening: every verdict above is evidence, and the
  sub-second single-word clips carry an explicit low-confidence note in the report.
- Whisper small, not large: the `cloaker`/`dozer` unit words are out-of-vocabulary and
  the `mark.camera` tail shows the model can hallucinate whole news sentences on
  noisy audio. High-confidence long-form transcripts (all 33 Mira takes) are the
  reliable end; short OGG fragments were always cross-checked against full-source word
  timings, never trusted alone.
- Word timestamps are approximate (±0.1–0.2 s); every recommended window pairs them
  with the energy map, and each still needs an ear check.
- The pack bytes are unchanged: the eight mis-cut OGG clips and the three Mira
  decisions above are still shipping as found. Re-cutting is a takes-table edit plus
  `voices_stream` rebuild plus a re-run of the tool.

## 6. 2026-12-02 follow-up (D130): re-cuts applied, `tech.fix` swapped, 6-take pools, checker generalized

The owner confirmed the mod is humorous at moments (comedic lines stay), ordered
`tech.fix` replaced with a completely different line, and picked six takes for the
three most-used slots. All 24 changed/new cuts were Whisper-verified before the build
(same small model, same −1.5 dBFS peak norm as the builder), and the pack was rebuilt:

- **Final windows** (take-indexed in `hila_stream_takes.csv`, 76 rows / 61 slots):
  `downed.want_fight` 1.76–2.26 ("I need you."); `mark.captain`
  `twrvxl_theswitch_h_S_INT.011.ogg` 0.84–1.42 ("this captain." — the §3 window kept
  hearing "kept.", rescoped to the earlier phrase); `ammo.low` 2.32–2.62 ("I'm out.");
  `move.left` 1.44–1.70 ("left."); `caution.wait` 0.55–0.95 (energy-verified, Whisper
  silent on the isolated 0.4 s — **still needs an ear check**); `mark.camera`
  0.36–1.50 ("security has tightened."); `loot.secured` 3.48–4.30 ("Now we've stored
  it."); `inspire.move` 0.36–1.02 ("We need to move."); `call_teammate.hey_you` take 2
  widened 0.70 → 0.74 after the shipped cut scored NO-SPEECH (the IMA round-trip eats
  the release tail Whisper needs).
- **`tech.fix`**: Mira "Cups! Now!" replaced with "You'll have to do it."
  (`procer_storm_tutorial_a_S_INT.001.ogg` 2.82–3.66), Whisper-verified.
- **Pools**: `call_teammate.hey_you` (6× "You"), `move.generic` ("Moving out." + 4×
  "Come on."), `civ.down` ("Down. Now." + five cover/down variants), each take
  Whisper-verified, dealt round-robin across the slot's ids; the manifests gained a
  `take_index` column.
- **Re-check**: 76 unique clips, 67 MATCH / 5 CONTAINS / 3 PARTIAL / 1 NO-SPEECH
  (`caution.wait`), zero DIFFERS. Verdicts recorded in the takes table.
- **Checker**: renamed to `tools/verify_vo_whisper.py` with `--pack-type hila|geralt`;
  the Geralt BeardLib OGG proof run transcribed all 36 takes
  (path since moved: `voice_lines_vox/geralt/` no longer exists, and the per-take Whisper verdict
  columns now live on the ledger's own rows (`voice_lines_vox/big_table_hila.csv`, D151) — see
  `WHISPER_SCHEMA` in `tools/vo/takes.py`).

**Update 2026-12-02:** per the owner's "trust Whisper more", the `caution.wait`
NO-SPEECH was re-cut instead of ear-checked: 0.55–0.95 held only a breath, the word
is the loud 1.20–1.60 blob, final window 1.15–1.65 verifies "Wait." (MATCH). Final
tally 68 MATCH / 5 CONTAINS / 3 PARTIAL, zero DIFFERS, zero NO-SPEECH.

**Update 2026-12-02 (edge bleeds):** the last 5 CONTAINS + 2 PARTIALs were all real
edge faults, fixed with word-timing-guided re-cuts verified through the shipped path
(ammo.low 2.29–2.58, hey_you T1 0.00–0.13, caution.watch 0.00–0.42, loot.secured
3.44–4.28, move.go 0.00–0.42, spot.place 0.00–0.55, tech.drilling split2 0.74–0.92).
Final tally 75 MATCH / 1 PARTIAL (mark.turret TORRENT homophone spelling — audio
correct, unfixable by cutting).

## 7. 2026-12-02: the two remaining content calls — both kept

With byte-identicality explicitly waived for mistakes, the two D129 items still
flagged "owner decision" went back to the owner with four options each (keep,
re-cut, drop to vanilla, supply a new take). The archive holds no alternate takes
for either slot (37 members, one take per slot), so a re-voice would need new audio
from outside the tree. The owner kept both:

- **`civ.killthreat`** — "Stop staring at my tits and hit the fucking ground!"
  ships as transcribed. Sexualized + profane and off-character for Miranda, kept
  anyway: the mod is edgy at moments, not just humorous ones.
- **`revive.hold`** — "Get up and walk it off, you cry baby!" ships as transcribed,
  covered by the humorous-at-moments ruling from §6.

No takes-table edit, no rebuild: the shipped pack already carries exactly these
bytes. Nothing in this audit is still awaiting a decision.

## 8. 2026-12-03 follow-up (D133): 25 more takes, and an energy audit of every cut's two edges

The owner chose take variety as the next upgrade path after D132. Three slots had pools;
six high-frequency slots answered every one of their ids with a single clip. 25 takes were
added (`voice_lines_vox/miranda_lawson/hila_stream_takes.csv`, 76 → 101 rows, still 61 slots):

| slot | event | ids | takes | added |
|---|---|---|---|---|
| `revive.hold` | `r02a_sin` | 29 | 6 | "Wake up." · "Do you hear me?" · "We're here to help you." · "I'm the one who put you back together." · "Don't die." |
| `curse.shit` | `g29\|g60` | 21 | 6 | five more "Damn it!" |
| `win.generic` | `g24\|v08` | 21 | 6 | "Nice work." · "Perfect." · "Excellent choice." · "Not bad." · "Coast is clear." |
| `move.go` | `g13\|g17` | 15 | 6 | "Let's go!" · "We need to move fast." · "Get to the door! Run!" · "We should go." · "Hurry!" |
| `ammo.low` | `g81x_plu` | 16 | 4 | "Load up a thermal clip!" · "Lock in another thermal clip." · "Find a thermal clip and get moving!" |
| `tech.generic` | `d05` | 12 | 3 | "That can't be right." · "There. On the monitor." |

**How they were picked.** Wording that fits each slot was mined from the 866 corrected
transcripts (42 candidates, 8 already in use); a first window came from Whisper word
timestamps, the two edges were put in the source's quietest 10 ms frames, and every window
was probed before it was added (cut the way the builder cuts, level-matched, transcribed,
edge envelopes printed). Rejected: "Hang on" (`twrvxl_uptospeed_h_S_INT.036.ogg` — the
source runs straight on, all four end variants hear "Hang on a-"), "Are you all right?"
(`omghub_shepard_sick_d_S_INT.024.ogg` — 0.400 s is mid-speech), "It's okay"
(`twrvxl_aboutaboy_h_S_INT.030.ogg` — runs into "Shepard") and "Hurry, Shepard!"
(no pause after "Hurry").

**Verification.** The shipped-path clip check on the rebuilt pack: 101 clips, **100 MATCH /
1 PARTIAL** (the same `mark.turret` TORRENT spelling), zero DIFFERS, zero NO-SPEECH. All 25
new takes are MATCH; `curse.shit` take 3 is written down as "Dammit" because the cut is
heard as one word (the line is "Damn it."). Their `verification` cells carry the 2026-12-03
verdicts and `tests/test_vo_takes.py` pins them to the report.

**Edge audit (new in D133).** Whisper scores the words, not the cut, so every shipped clip
was also measured: decode the `.stream`, take 10 ms RMS frames, and compare the first and
last frame with the clip's loudest frame (and, in the source, with the frame just outside
each edge). The shipped audio starts exactly at the window (cross-correlation lag 0.0 ms on
the eleven takes measured) and is 11–20 ms shorter than it, because the cut stops at a Vorbis
block boundary. For the 25 new takes the last 10 ms frame is 22–66 dB below the clip's peak,
and the first frame is a file start or a dip, with one exception: `revive.hold` take 5 ends
17 dB below its peak, on the decay of "together" 10 ms before the source's only dip (there is
no pause before "remember", so there is no cleaner end to cut to). One window was changed by
the audit: `curse.shit` take 3 ended at 0.360 s, where the next word starts, and now ends at
0.350 s.

**What the audit says about the older takes — measured, not changed.** 25 of the 76 older
clips have an edge within 20 dB of their own peak: the six one-word `call_teammate.hey_you`
barks cut at a closure, the five `civ.down` OGG takes, four `move.generic` takes and ten
single takes. For the ones below the level is flat or rising into the cut, which is where an
abrupt ending would be heard:

| clip | last 8 frames, dB re the clip's peak | reading |
|---|---|---|
| `ammo.low` t1 | −0 −1 −1 −1 −2 −2 −1 −1 | "I'm out": the vowel ends on an unreleased /t/ (extending the window to 2.70 s makes Whisper hear "I'm out of.") |
| `call_teammate.hey_you` t3 | −5 −4 −2 −1 −1 −1 −3 −5 | "You" cut where the source goes on at the same level |
| `call_teammate.hey_you` t4 | −2 −1 −1 −2 −3 −2 −2 −2 | same |
| `civ.down` t2 | −4 −6 −5 −6 −6 −6 −5 −5 | "Get behind cover now!" — flat to the cut |
| `downed.want_fight` t1 | −7 −8 −10 −10 −13 −13 −6 −3 | "I need you" — the level rises back into the cut |
| `spot.place` t1 | −7 −12 −13 −11 −9 −6 −3 −2 | "There it is." — the level rises back into the cut |
| `civ.down` t3 | −0 −1 −3 −12 −15 −18 −14 −8 | "Get into cover!" — falls to −18, then rises back to −8 at the cut |
| `civ.down` t6 | −18 −16 −14 −10 −6 −6 −6 −9 | "Find some cover" — rises to −6 and stops at −9 |
| `tech.drilling` t1 | −20 −14 −12 −10 −9 −7 −6 −8 | "we can cut through" (splice; second window 0.74–0.92 s) — rises to −6 and stops at −8 |

Whisper scores all of them MATCH, and several were re-cut in D130's edge-bleed pass in
answer to the owner's in-game reports, so none was touched in D133 (the scope was take
variety). Whether they sound abrupt is an ear question — they are the first thing to listen
for in game, and a re-cut pass over them would be the next step.

**Not yet heard in game.** The D133 pack has not been played. `ammo.low` takes 2–4 are
reload directives rather than low-ammo lines (the archive has no second low-ammo line), so
that slot now answers with "I'm out" and three "load / lock in / find a thermal clip"
orders — an owner call whether that reads right in play.
