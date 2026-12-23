# VO reference: install contract, format, rules and findings

Replaces the `install` and `format` tabs (and the workbook's README/coverage/sources docs) that were
deleted 2026-12-11 in favor of a per-id ledger, which since D164 is the one table
`voice_lines_vox/voices.csv` (§4).
Read [PAYDAY 2 voice-line data](../README.md#payday-2-voice-line-data) for the files table. The
member-level record lives in the table's archive/provenance columns; the retired `shared/` tables
(including the member inventory and the ME2 `source_transcripts.csv`) are removed. Nothing here
overrides the primary recordings in `references/voice/`.

**Build status:** The slot mapping was removed from `voices.csv`; routing now derives solely from the trusted `event_ids`/intent-gloss audit (D179). VO rebuilding is enabled — rebuild the tracked packs from `voices.csv`.

## 1. Install contract

**Prerequisites.** `Miranda_Lawson_VO_over_Hila_Stream`: any BLT / SuperBLT build for all 1,016
`.stream` files; BeardLib 5.x (with SuperBLT XAudio) is optional and activates 34 Ogg Vorbis
takes across 14 events: 30 takes for all 76 Wwise Vorbis `0x40001` ids across 13 pools
(27 in 10 `<random>` pools + 3 single-`<sound>` events), plus the 4 `mira_move_hold` takes
under one strict `rb21`+`assault` `f48x_any` redirect. `Geralt_VO_over_Rust`:
SuperBLT + BeardLib 5.x (required for `<Sounds prefix="rb16">` redirects).

**Layout.**

```
PAYDAY 2/
 └─ mods/ (or assets/mod_overrides/ for Geralt_VO_over_Rust)
     └─ Miranda Lawson VO over Hila Stream/
         ├─ main.xml               ← mod marker + BeardLib Vorbis fallback and scoped f48x_any redirect
         ├─ mod.txt               ← makes the folder appear in the main-menu mod list
         ├─ README.txt
         ├─ hooks/beardlib_sound_fix.lua  ← idempotent BeardLib 5.2.0 XAudio lifecycle fix
         ├─ voicelines/*.ogg ← 34 Ogg Vorbis takes (event-named) for 14 fallback groups (13 Vorbis + mira_move_hold)
         ├─ hila_stream_map.csv + hila_mission_stream_map.csv  ← build manifests
         └─ soundbanks/streamed/{regular_vox,robbers_mission_gen}/<id>.stream
```

**Steps.** 1. Unzip into `PAYDAY 2/mods/` so that `mods/Miranda Lawson VO over Hila Stream/main.xml`
exists (one folder deep — double nesting is the classic failure). For
`Geralt_VO_over_Rust.zip`, extract `Geralt VO over Rust` into `PAYDAY 2/assets/mod_overrides/` (or `mods/`).
2. Start the game. 3. Play a heist as the pack's heister. 4. Without BeardLib, the Miranda
`.stream` files play with no Lua activity; with BeardLib 5.x installed,
`hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across heist transitions and the
strict `rb21`+`assault` redirect activates D172's `f48x_any` → `mira_move_hold` exception. Without
BeardLib that exception is inactive; all numeric `.stream` routes still play.

**Uninstall.** Remove the folder, or toggle the mod off in the main-menu list. Nothing is written
elsewhere; removal is complete.

**If a line still sounds vanilla.** It is one of: (a) one of the 76 Wwise Vorbis (`0x40001`) ids when BeardLib 5.x is
not installed (or event `s32x_sin`, intentionally skipped in the BeardLib fallback because `p31`
overlaps non-Vorbis IDs); (b) a slot left vanilla by rule (0 removed slots; 0 `left_vanilla` ids in Hila's rows;
     the mission bank ships all 205 of its ids); (c) an uncovered Rust bark/mission
line in `Geralt_VO_over_Rust` (151 voiced + 137 silenced redirects are active); (d) another pack installed after
this one writing the same ids — last wins.

**Troubleshooting the install.** 1. `mods/<folder>/main.xml` must exist exactly one folder deep.
2. `mods/logs/`: if anything about the BLT build failed, it says so there; the `.stream` pack logs
nothing on success — silence is normal. 3. Main menu → Mods: the pack (from `mod.txt`) is listed
and enabled. 4. A replaced id sounds like the pack voice; a vanilla id sounds like
Hila/Rust/whoever. 5. The zips are named with underscores; the folder inside uses spaces —
extract into `mods/` directly, do not create a folder after the zip's name. 6. With several packs
installed the last loaded wins for the ids they share.

**The route that was tried and dropped (record).** `Miranda_Lawson_VO_over_Hila.zip`
(dropped 2026-11-25, D61) keyed BeardLib `<Sounds prefix="rb21">` on PD2 bark EVENT names
(`g18` …) with OGG clips. It re-verified correct against the loaders — and it never made a line
play. Kept on 2026-11-24/25 as evidence; removed from `dist/` on 2026-11-25. The `.stream` route is
what the game itself uses and is the only one heard working. Do not resurrect it without a new reason.

**Pack notes.** `Miranda_Lawson_VO_over_Hila_Stream`: 811 `regular_vox` `.stream` files (all 887
ids minus 76 Wwise Vorbis `0x40001`, covered by the optional hybrid BeardLib fallback: 30 event-named `voicelines/*.ogg` +
`hooks/beardlib_sound_fix.lua` across 13 groups (each group's takes are the deduped union of the event pools its
rows answer); D172 + D178 add four `mira_move_hold` OGGs and one strict `rb21`+`assault` `f48x_any` redirect, for
34 OGGs/14 events total; 0 removed slots;
0 `left_vanilla`) +
205/205 `robbers_mission_gen` `.stream` files (`+3` `rb20+rb21` IDs in D178). Total 1,016 — 100% pure Mira MP3
(0 ME2 OGGs). Manifests: `hila_stream_map.csv` and `hila_mission_stream_map.csv`. Heard in game
(user, 2026-11-25): works; expanded 2026-12-05 (D138) and 2026-12-18 (D178); D179 re-keyed the
table onto event pools and today's table is one row per event — 164 `regular_vox` id pools
(151 `.stream`-only + 13 Vorbis-fallback) and 63 mission pools.
The Vorbis ids `180008979` ("Make sure they behave.") and `395725229` ("Keep the civilians
in check.") route through `g27` (`mira_civ_watch`), separated from `g26` (`mira_civ_ties`).
`Geralt_VO_over_Rust`: 308 voiced mono 44.1 kHz Ogg Vorbis files named after their events from `references/voice/Geralt/` plus 1 shared `silence.ogg` stub —
309 OGGs across 99 take groups (67 slot groups, including `geralt_cop_kneel` with its two surrender takes, the two drop-weapon takes
on `l01x_sin`, four more wired in D178 and `geralt_mission_swat_van` riding the mission bank as `p42`, plus 32 direct callout groups
`geralt_callout_*`, `geralt_mission_*`, `geralt_call_teammate_hila`); 96 of them ship — 9 wrong-moment take rows on the other 3 groups stay event-less — with 151 voiced + 137 silenced event redirects on `prefix="rb16"`.
The wrong-moment group takes were excluded for the silence stub: «Давай дальше!» on the assault-ready events, the pep talk on
the `f11*` help-up calls, and the loud bodybag shout on `s13`; «Ни хуя не вижу!» moved from keep-looking to the new
`geralt_callout_flashbang` (`g41x_any`).
The `geralt_cop_kneel` pool (`l02x_sin`) carries `Сдавайся или пристрелю!` (moved out of `geralt_cop_hands`, where it queued behind the hands-up stage) plus `Сдавайся, Пидор!`; D174 dropped `l02x_plu`, which exists in no shipped bank. All 188 active MP3s in the
folder back Rust's take rows (`307` `char_rust` take representatives + `1` `geralt_mission_swat_van` in `robbers_mission_gen` shipped as `p42`, D178). Of the 1,090 `char_rust` ids (`+5` pure-`rb16` IDs in D178), `833` ship Geralt audio and `257` are mapped-no-take (silenced or left vanilla with their events); in `robbers_mission_gen` (`234` ids, `+4` in D178), `160` ship Geralt audio and `74` stay left vanilla.
BeardLib `<Sounds>` + `hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across
`Setup:unload_packages` into heists. Extract into
`PAYDAY 2/assets/mod_overrides/Geralt VO over Rust/` (or `mods/`).
`Geralt_VO_over_Rust_Stream` (historical): 315 `.stream` files for the 29 slots the set carries
(alternate takes of the down-order, mask-on and inspire-faster pools left unused). Retired and
deleted from `dist/` 2026-11-28 (D89); superseded by `Geralt_VO_over_Rust` (D99).
`Arivus over Old Hoxton` (historical prototype): 324 `.stream` files — 18 slots the set carries plus
the `Hey, you.` pool (the Geralt "Hoxton." callout borrowed per the owner's 2026-11-25 decision).
Retired and deleted from `dist/` 2026-11-28 (D89); never heard in game.

## 2. The `.stream` file format

A PAYDAY 2 heister line is a file `soundbanks/streamed/<bank>/<id>.stream`. The id is the file
NAME, a 32-bit Wwise id; the bank folder says which heister/lines. The game plays the file under the
id — no Lua, no event table, no BeardLib.

- **Bank folders:** `regular_vox` = the shared bank (every pack here writes it) ·
  `robbers_mission_gen` = heist-scripted mission chatter · `char_<module>` = dedicated heister
  banks (`char_rust`, `char_sydney`, …) · `safehouse_vo` = safe house.
- **Bank modules: NEVER MIX THE BANKS.** Rust is switch `rb16` (dedicated bank `char_rust`); Old
  Hoxton is switch `rb5` and his lines are the shared bank — no documented `char_hoxton` folder
  exists. A file written to a folder the heister does not stream from is inert — and it replaces the wrong heister's
  line if that other heister streams from it. The packs write the shared bank; whether Rust barks from it is the
  open question O1 (one in-game install decides it).
- **Historical evidence.** The format was measured against a 1,089-file Hila `.stream` pack (887
  regular_vox + 202 robbers_mission_gen; 1,062 IMA ADPCM + 27 Wwise Vorbis; pruned 2026-12-04).
  No `<Sounds>`, no BeardLib module, no OGG — the soundbanks are the entire mod.

**Container (RIFF, 64-byte header, both variants).** Mono layout: `0000 RIFF size=filesize-8 WAVE`
· `000c "fmt "` payload 24 · `0014 wFormatTag 2` (IMA ADPCM) channels 1 · `0018 sample rate 44100`
· `001c byte rate 24804` · `0020 block align 36` (4 bits/sample) · `0024 cbSize 6` · `0026 six-byte
Wwise tail 00 00 04 00 00 00` · `002c "JUNK" 4 zeros` · `0038 "data" <size>` · `0040 audio`.
Stereo differs only in `channels=2`, block align 72, byte rate 49608, and the six-byte fmt tail
`00 00 03 00 00 00`. Byte rate = `(sample_rate // 64) * block_align` → 44.1 kHz mono 24,804 ·
22.05 kHz mono 12,384 · 22.05 kHz stereo 24,768 · stereo 44.1 kHz 49,608. The textbook
`rate * block_align / 64` gives 24,806 — the game reads the floored form; `wwise_ima.py` writes it
and `tests/test_wwise_ima.py` pins it. Four ADPCM variants exist: 44.1 kHz mono (394), 44.1 kHz
stereo (631), 22.05 kHz mono (33), 22.05 kHz stereo (4). Data is always a whole number of blocks
and RIFF size = filesize − 8.

**Per block.** One 36-byte sub-block per channel, in channel order (72 bytes stereo): `+0 int16
predictor` (first sample, verbatim) · `+2 uint8 step index` 0..88 · `+3 reserved 0` · `+4 32 bytes
nibbles, low nibble first`. A block is 64 frames: the header sample plus 63 coded samples; the
64th nibble is padding and is 0 in practice. Each nibble is 3 bits magnitude (0–7) + sign bit (8).
`delta = ((2*mag + 1) * step) >> 3`, added or subtracted, clamped to int16. Index moves by
`(-1,-1,-1,-1,2,4,6,8)[mag]`, clamped 0..88. Predictor and index restart from the header every 36
bytes — which is what makes offline encoding possible and what makes the per-block start index matter.

**The 76 Wwise-Vorbis (`0x40001`) Hila `regular_vox` ids** (49 in earlier `cbSize 48` + 27 pre-existing `vorbis=true`, after reverting the 4 false-positive ADPCM `p24|g51` IDs `31514573, 106075211, 611761996, 1021664295` to `.stream` in D178):
An ADPCM pack cannot write these ids (`f30x..f34x` ×21, `g90` ×20, `g50` ×13, `g81x_plu` ×8, `g25` ×3, `g26` ×3, `g70` ×3, `i01x_any` ×3, `g27` ×2); they are skipped on the `.stream` layer and covered by the optional BeardLib
`<Sounds prefix="rb21">` Ogg fallback when BeardLib 5.x is installed (`vorbis=true`, state `fallback (Vorbis hybrid; no ADPCM .stream)`).
The two “Watch the civilians” Vorbis IDs (`180008979`, `395725229`) are routed through `g27` (`mira_civ_watch`), separate from `g26` (`mira_civ_ties`).

**Codec and build.** `tools/pd2-las/wwise_ima.py` — read/decode/encode/write a `.stream`: header,
duration, peak. Reproducible (integer-only numpy batches; `-fflags +bitexact`; per-block start-index
search). Manifests: `hila_stream_map.csv` + `hila_mission_stream_map.csv` (Miranda) ·
`geralt_rust_vo_map.csv` (Geralt).

## 3. Rules and findings

**Rules.**
- **R1. The ID is the handle.** Wwise strips every name; a line is a file
  `soundbanks/streamed/<bank>/<id>.stream`. Line text is evidence, never an override.
- **R2. Shared-bank stream packs coexist only while their IDs stay disjoint.** The current
  `Miranda_Lawson_VO_over_Hila_Stream` and `Arivus_VO_over_Old_Hoxton` have no overlapping
  shipped IDs in `regular_vox` or `robbers_mission_gen`; the test suite guards that invariant.
  Geralt over Rust ships via BeardLib `<Sounds>` event redirects. The older D89 shared-bank
  prototypes are retired.
- **R3. Uncovered slots stay VANILLA.** 76 Hila `regular_vox` ids are Wwise Vorbis (`0x40001`, skipped on the `.stream` layer;
  covered by the optional BeardLib fallback); 0 removed slots; 0 `left_vanilla` Hila ids.
  Hoxton has Vorbis ids too, and the Arivus pack writes ADPCM under them, which the game plays as
  silence. Every voiced event with such an id (`VORBIS_EVENTS` in `tools/vo/arivus.py`) is therefore
  an `rb5` BeardLib redirect to its own takes; `f21w_sin` and `f21ab_sin` play only the takes tagged
  `arivus_call_geralt` / `arivus_call_miranda`. `g92` is redirected as well (`arivus_gage_found`)
  because its ids are shared with `r01x_sin`. A redirect cannot follow the assault / control
  `wave_flag` (a global state BeardLib does not record), so an event that is blank in one of the two
  now speaks in both.
- **R4. Community-sheet wording is community-sourced:** wrong, stale and duplicated rows exist, so a
  `community_line` is a candidate reading, never a verification. Sydney rows are
  document-sourced; pdf-only ids are unverified.
- **R5. Machine transcripts are unverified DRAFTS.** Whisper-small rows are a reading aid, never
  a ground truth — treat them as drafts. The 866 ME2 OGGs' hand corrections (retained in the
  retired `shared/source_transcripts.csv`, since removed) are provenance, not an override.
- **R6. The community REGULAR_VOX export is NOT the bank the Hila pack writes:** 0 of the 887
  pack-bank ids appear in it (the pruned 2,927-row export is Hoxton/Clover-only), while the
  community ROBBERS_MISSION_GEN export does match the primary reference archives (Hila 196/202,
  Rust 224/230, Sydney 231/232). Treat every id→line pair for the pack bank as UNVERIFIED by that sheet.
- **R7.** `char_rust`: 1,085 ids from the Rust archive are inventoried, Whisper-small transcribed
  (1,085 non-empty) and mapped — 833 ship Geralt audio, 257 are mapped-no-take — across the pack's 96 shipped groups; the map is **filled**, awaiting in-game verification.

**Findings.**
- **F1. ID-space mismatch** (measured 2026-11-27): 0 of 887 Hila pack-bank ids are in the community
  `regular_vox` export; the `robbers_mission_gen` export matches the primary reference archives —
  so the ids are real, but the regular_vox tab is a different bank than the one the packs write.
- **F2.** Hila's primary `char_hila` archive holds 887 WAVs matching the 887 `regular_vox` ids
  in the Hila rows. The original sheet listed 124587299 and 134605380 twice each, and the two
  missing ids — 124616049 and 134711817 — are tracked via `sheet_id` / `correction_evidence` on
  Hila's rows (D132).
- **F3.** Primary `char_rust` (1,085 ids) shares 0 ids with community `regular_vox` and 0 ids with
  kept `robbers_mission_gen`. Rust's bank question (D71) stays open; `Geralt_VO_over_Rust` ships
  via BeardLib `<Sounds>` event redirects on `prefix="rb16"` (D99).
- **F4.** The Miranda pack was heard in game and works (2026-11-25, user report). The Geralt pack
  has NOT been heard in game yet. Nothing here is in-game-verified beyond the Miranda pack.
- **F5.** Hila's bank carries 27 Wwise Vorbis ids (fmt tag `0xFFFF`, flagged by the
  `fallback (Vorbis hybrid; no ADPCM .stream)` state on Hila's rows) — none of them decodable
  with the ADPCM codec; a dedicated-bank ADPCM pack must filter Vorbis out the same way.

**Coverage (as at 2026-12-09).**

| Metric | Value |
|---|---|
| regular_vox — community slice held | 2,927 rows (Hoxton 1,550 · Clover 1,377) |
| regular_vox — total (with hila-dlc-bank) | 3,814 rows (2,927 community + 887 hila-dlc-bank) |
| regular_vox ∩ Hila pack bank (887) | **0** — the pack bank's ids appear nowhere in the community export (finding F1) |
| Hila pack bank — written | 860 written · 27 Vorbis · 0 removed-slot (0 slots) · 0 left vanilla on purpose |
| robbers_mission_gen — community slice held | 897 rows |
| robbers_mission_gen — primary archives | Hila 202 (196 in kept sheet) · Rust 230 (224 in kept sheet) · Sydney 232 (231 in kept sheet) |
| robbers_mission_gen — table rows | Hila 202 = 202 shipped (the 2 review-flagged sheet folds live in `references/sheets/community_inventory.csv`) |
| char_rust — primary bank | 1,085 ids (0 shared with community regular_vox or kept robbers_mission_gen) |
| char_rust — pool mapping | 1,085/1,085 ids (844 shipped across 68 groups, 229 unvoiced mapped, 12 event-less) |
| char_sydney — union | 1,078 ids (CSV 1,037 · .docx 1,077 · .pdf 1,077; 1 CSV-only id) |
| Hoxton/Clover — drafts | 472/472 · 306/306 non-empty |
| reference inventory — 5 archives | 4,492 WAV members |

## 4. The voice table — `voices.csv`

`voice_lines_vox/voices.csv` is **the one voice table and the only build input** (D164; five
per-heister `big_table_*.csv` files before it, D151): **14,957 rows over 23 columns**, every kept
heister in one file, one row per event (a row that answered N events became N rows, each naming
exactly one; `tools/vo/explode_events.py` is the re-runnable pass), compiled once from the
reference archives and the retired community sheet exports. `tools/vo/ledger.py` owns the schema and reads it back;
`vo.stream` takes the ids, the hybrid-fallback rows, and each id's source take; `vo.beardlib`
takes Rust's clip rows (`prefix`/`group_id`/`event_ids`; the BeardLib `<sound>`/`<random>`/
`<redirect>` and Ogg names derive from the row's event via `ledger.beardlib_names`). Nothing reads a separate takes or cuts table: every take,
trim, and source lives on the row that deals it.

The 15 bookkeeping columns retired in D176 (`notes`, `takes_note`, `whisper_note`,
`whisper_draft_note`, `verdict`, `review`, `left_vanilla`, `overlap_with_original`, `n_ids`,
`example_id`, `sheet_id`, `sheet_text`, `named_by`, `source_row`, `transcript_bank`) and the 9
bookkeeping/redundant columns retired after it (`key`, `category`, `intent`, `status`, `route`,
`engine`, `rate_hz`, `uncompressed_bytes`, `member_path`) are all gone from the table; shipping
route is implied directly by `state` (`ledger.route_of`), and takes group by the full
`event_ids` string — `ledger.pool_key` is the normalized event key, never the removed slot
mapping. (BeardLib packs name their sound pools by event — `group_id` stays as the row's take-group
provenance — and stream builders match each id's asserted clip inside its event pool.)
The 8 columns retired by the schema consolidation (D180) are each a pure function of the 23 that
remain: `whisper_line` merged into `en` (identical on every row where it was set), and `line`,
`vorbis`, `sound_id`, `ogg_name`, `duration_s`, `fmt`, and `source` became `vo.ledger` helpers
(`line_of`, `is_vorbis`, `sound_id_of`, `ogg_name_of`, `beardlib_names`, `duration_of`,
`source_of`) computed at read time — the shipped-pack tests pin the derived names against the
tracked bytes, so nothing else may drift.

| heister | rows | banks |
|---|---|---|
| Clover | 306 | `robbers_mission_gen` 306 (reference bank, no pack) |
| Hila | 2,207 | `regular_vox` 1,934 id rows (887 ids) + `robbers_mission_gen` 205 id rows, plus 68 mission `slot` takes |
| Hoxton | 6,023 | `regular_vox` 4,696 id rows + `robbers_mission_gen` 737 id rows, plus 510 `slot` and 80 `callout` Arivus source-take rows |
| Rust | 4,295 | `char_rust` 4,060 (3,744 id + 248 `slot` + 68 `callout`) + `robbers_mission_gen` 235 (234 id + 1 `slot`) |
| Sydney | 2,126 | `char_sydney` 1,894 + `robbers_mission_gen` 232 (reference bank, no pack) |

The 1,379 community-sheet rows are not here: they live in
`references/sheets/community_inventory.csv` (2026-12-14).

**Columns, in file order** (identity, the words, shipping, provenance, then files and numbers):

- **identity** — `heister` (`Clover`/`Hila`/`Hoxton`/`Rust`/`Sydney`), `kind` (`id`, `slot`, or
  `callout`), `bank` (the real `soundbanks/streamed/<bank>/` folder — the archive a row came from
  lives in `ref`, never in `bank`), `stream_id` (blank on a take row).
- **the words** — `en` (the English reading: the edited ASR draft, else the curated line — the
  column `whisper_line` merged into), `pack_line` (the line
  the pack plays: Hila the assigned take's `clip_text`, Rust the pool's **Russian** lines joined by
  ` | `), `cut_line` (the curated reference line),
  `community_line` (the community sheet's wording), `clip_text` (the take's own text),
  `whisper_transcript` (what the ASR heard verbatim).
- **event intent** — `intent_gloss` is derived from the reference sheet used by the intent audit, preserving each event name. `[not in reference sheet]` means no gloss is available; this cell does not verify an ID-event relationship.
- **shipping** — `state` (implies route `stream`, `beardlib`, `hybrid`, or blank via
  `ledger.route_of`), `event_ids` (recorded event claims), `prefix`/`group_id` (the BeardLib
  binding: which heister switch, which take group; blank on a pure `.stream` row), `take_index`.
- **provenance** — `ref` (the archive `.7z` of extracted `pcm` members, or the loose `mp3` take
  folder; the format is the ref's shape, not its own cell).
- **files and numbers** — `source_file`, `t_start`/`t_end`, `avg_logprob`,
  `no_speech_prob`, `audio_duration_s` (the untrimmed member length).
- **derived** — `intent_gloss` is computed from the row by `tools/build_voices_db.py`;
  `--check` fails on a stale cell, so nobody types it. Glosses come from the reference sheet directly (the same source as the audit), not by joining the audit IDs: the audit uses the table’s `event_ids` claims, which do not by themselves prove an event-to-ID link. Everything else the slimmed schema no longer stores is computed at read time by `vo.ledger` helpers: `line_of` (the words that play: `pack_line`/`clip_text` when the row plays, else `en`), `is_vorbis` (the hybrid-fallback rows), `sound_id_of`/`ogg_name_of`/`beardlib_names` (the BeardLib `<sound>` and Ogg names: the event name, with `_<i>` for a multi-take `<random>` member and bare for a single-take event — `p42` for the `geralt_mission_swat_van` take, matching the shipped pack), `duration_of` (`t_end - t_start`), and `source_of`.

**`kind`** — `id` (a numeric voice-line id) or `slot`/`callout` (a row without one). Rust's rows are
BeardLib take groups; Hoxton's 590 are retained source-take inventory supporting the stream-id
assignments; Hila's 68 mission rows are the source takes for her mission ids.

**`state`** — what the **pack** does with the row, and what `ledger.route_of(row)` reads:

| `state` | rows | implied route | what it means |
|---|---|---|---|
| `shipped (.stream)` / `shipped (.stream, mission bank)` | 6,141 / 808 | `stream` | an id-keyed Wwise file the pack writes |
| `shipped (BeardLib)` | 3,438 | `beardlib` | an Ogg plus event redirects |
| `fallback (Vorbis hybrid; no ADPCM .stream)` | 76 | `hybrid` | the BeardLib fallback for an id vanilla streams as Vorbis (`0x40001`) |
| `recorded (stream take pool)` / `recorded (id-keyed bank; the ids carry it)` | 590 / 68 | — | a take the ids above it deal |
| `left vanilla (unwritten)` | 621 | — | no assigned take (`Arivus_VO_over_Old_Hoxton` emits a deterministic silent `.stream` stub for each Hoxton id, D168/D169) |
| `mapped, no take (vanilla audio)` | 774 | — | an unvoiced Rust `char_rust` id (safe events redirect to `silence.ogg`, D168/D169) |
| `reference bank (no pack)` | 2,432 | — | Clover and Sydney |

**`source`** (`ledger.source_of`) is the one file a row's audio comes from: its take
(`references/voice/<Char>/<name>.mp3`), else its extracted archive member
(`<archive>.7z:<id>.english.wav`), else blank (`342` unvoiced Hoxton regular ids and `4` unvoiced Rust `r03x_sin` ids have neither).

**Intent audit (`voice_lines_vox/intent_audit.csv`, generated by `tools/audit_intents.py`).**
The linked PAYDAY 2 reference sheet (`references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv`)
is the sole authority for `event_ids` and `intent_gloss`. `tools/audit_intents.py` joins the
sheet directly against `voices.csv` on `event_ids` (not slot associations) and emits **only** three
columns: `event_ids`, `intent_gloss` (verbatim from the sheet), and `id` (every
matching numeric `stream_id` and BeardLib `group_id` joined by `|`). The retired classifier tools
`tools/vo/intents.py`, `tools/vo/readings.py`, and `tools/classify_mission_lines.py` are deleted,
and the old reference columns (`en_reference`, `reference_lines`, `sydney_same_intent`) are gone.
`python3 tools/audit_intents.py --check` checks both the CSV and its generated Markdown summary.

**Computer-done ID evidence (D170/D178).** The direct Hoxton computer-done takes independently
carry `v24` (“The Computer is done”). Sheet rows support `14838561` (`p08` and `p09`, one row each) and `robbers_mission_gen.bnk`
places `132611538` directly under `v24` (D178 synced `event_ids` from stale `p08|p09` to `v24`);
the direct takes supply the canonical route. `199619767` answers `p08` and `p09` likewise, `238171104` retains
`v24`, and `336667434` retains `v24` in the former slot mapping.

**Whisper columns** — `whisper_transcript` is what the ASR heard verbatim, beside `avg_logprob` and
`no_speech_prob`. `HOMOPHONE` (D148) findings stay in `tools/vo/homophones.py`.

**Take windows.** A take row states its `source_file` and trim (`t_start`/`t_end`); a BeardLib id
row joins its group's takes into `;`-joined windows. The per-id deal is round-robin in the stream
manifest's id order (ids ordered lexically by decimal string). Take files are named
`<slug>.<take>.<ext>` (D181): `slug` is `clip_text` run through `ledger.slugify` (lowercase,
whitespace to `-`, punctuation dropped, native script kept) and `<take>` numbers that line's
recordings 1..N within the folder — a take whose clip text is «Следуй за мной!» is now
`следуй-за-мной.1.mp3`. `clip_text` retains the reading verbatim; the name is derived from it,
and `tests/test_voice_files.py` pins the derivation and the numbering.

Rows are ordered heister (`Clover`, `Hila`, `Hoxton`, `Rust`, `Sydney`), then bank, then kind (`id`,
`slot`, `callout`), then the numeric id and its event (or pool and take index). The file is UTF-8, LF, no BOM,
like every other table here.

**`event_ids` is checkable against the game, and D177 checks it.** An event name is the FNV-1
hash of a string and the banks hold it as a Wwise `Event`; a `stream_id` is the **source id** of a
`Sound` object, not a Wwise object id, and it names `<bank>/<id>.stream`. The join is therefore the
bank's own graph — `Event → action → Play target → DirectParentID chain → Sound → source id` — and
`python3 tools/vo/trace_events.py` walks it: `--check` compares the walk with this table's
`event_ids` and pins the totals (`regular_vox` 2,229 confirmed / 0 unconfirmed / 224 ids with no
Sound in the bank; `robbers_mission_gen` 1,377 / 0 / 125; 2,126 claimed pairs live in banks the
archive does not carry (`char_rust`, `char_sydney`) and cannot be traced), and `--disagreements` prints every pair the banks do not confirm —
the tool reports; it never rewrites a cell.

Validate and regenerate with `python3 tools/vo/ledger.py --check`,
`python3 tools/build_voices_db.py --check` (the derived cells), `python3 tools/audit_intents.py --check`,
and the full gate `python3 tools/check_voice_lines.py`; `tests/test_vo_table.py`,
`tests/test_vo_schema.py`, `tests/test_voices_db.py`, and `tests/test_vo_event_trace.py` pin what
this section says.
