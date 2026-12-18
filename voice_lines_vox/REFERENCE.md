# VO reference: install contract, format, rules and findings

Replaces the `install` and `format` tabs (and the workbook's README/coverage/sources docs) that were
deleted 2026-12-11 in favor of a per-id ledger, which since D164 is the one table
`voice_lines_vox/voices.csv` (§4).
Read [PAYDAY 2 voice-line data](../README.md#payday-2-voice-line-data) for the files table. The
member-level record lives in the table's archive/provenance columns; the retired `shared/` tables
(including the member inventory and the ME2 `source_transcripts.csv`) are removed. Nothing here
overrides the primary recordings in `references/voice/`.

## 1. Install contract

**Prerequisites.** `Miranda_Lawson_VO_over_Hila_Stream`: any BLT / SuperBLT build for all 1,062
`.stream` files; BeardLib 5.x (with SuperBLT XAudio) is optional and activates 38 Ogg Vorbis
takes across 15 events: 35 takes/14 events for the 27 Wwise Vorbis ids, plus D172's three
`move.hold` takes and one strict `rb21`+`assault` `f48x_any` redirect. `Geralt_VO_over_Rust`: SuperBLT + BeardLib 5.x
(required for `<Sounds prefix="rb16">` redirects).

**Layout.**

```
PAYDAY 2/
 └─ mods/ (or assets/mod_overrides/ for Geralt_VO_over_Rust)
     └─ Miranda Lawson VO over Hila Stream/
         ├─ main.xml               ← mod marker + BeardLib Vorbis fallback and scoped f48x_any redirect
         ├─ mod.txt               ← makes the folder appear in the main-menu mod list
         ├─ README.txt
         ├─ hooks/beardlib_sound_fix.lua  ← idempotent BeardLib 5.2.0 XAudio lifecycle fix
         ├─ voicelines/mira_*.ogg ← 38 Ogg Vorbis takes for 8 fallback slots (7 Vorbis + move.hold)
         ├─ hila_stream_map.csv + hila_mission_stream_map.csv  ← build manifests
         └─ soundbanks/streamed/{regular_vox,robbers_mission_gen}/<id>.stream
```

**Steps.** 1. Unzip into `PAYDAY 2/mods/` so that `mods/Miranda Lawson VO over Hila Stream/main.xml`
exists (one folder deep — double nesting is the classic failure). For
`Geralt_VO_over_Rust.zip`, extract `Geralt VO over Rust` into `PAYDAY 2/assets/mod_overrides/` (or `mods/`).
2. Start the game. 3. Play a heist as the pack's heister. 4. Without BeardLib, the Miranda
`.stream` files play with no Lua activity; with BeardLib 5.x installed,
`hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across heist transitions and the
strict `rb21`+`assault` redirect activates D172's `f48x_any` → `move.hold` exception. Without
BeardLib that exception is inactive; all numeric `.stream` routes still play.

**Uninstall.** Remove the folder, or toggle the mod off in the main-menu list. Nothing is written
elsewhere; removal is complete.

**If a line still sounds vanilla.** It is one of: (a) one of the 27 Vorbis ids when BeardLib 5.x is
not installed (or event `s32x_sin`, intentionally skipped in the BeardLib fallback because `p31`
overlaps non-Vorbis IDs); (b) a slot left vanilla by rule (0 removed slots; 0 `left_vanilla` ids in Hila's rows;
     the mission bank ships all 202 of its ids); (c) an uncovered Rust bark/mission
line in `Geralt_VO_over_Rust` (117 event redirects are active); (d) another pack installed after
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

**Pack notes.** `Miranda_Lawson_VO_over_Hila_Stream`: 860 `regular_vox` `.stream` files (all 887
ids minus 27 Vorbis, covered by the optional hybrid BeardLib fallback: 35 `voicelines/mira_*.ogg` +
`hooks/beardlib_sound_fix.lua` across 14 bark events; D172 adds three `move.hold` OGGs and one
strict `rb21`+`assault` `f48x_any` redirect, for 38 OGGs/15 events total; 0 removed slots;
0 `left_vanilla`) +
202/202 `robbers_mission_gen` `.stream` files. Total 1,062 — 100% pure Mira MP3
(0 ME2 OGGs). Manifests: `hila_stream_map.csv` and `hila_mission_stream_map.csv`. Heard in game
(user, 2026-11-25): works; expanded 2026-12-05 (D138) to 85/85 `regular_vox` slots.
The Vorbis ids `180008979` ("Make sure they behave.") and `395725229` ("Keep the civilians
in check.") were incorrectly filed under `g26` (use cable ties). Their source sheet says
"Watch the civilians": they now route through `civ.watch` / BeardLib `g27`. This
corrects the manifest and redirect; live in-game playback still needs confirmation.
`Geralt_VO_over_Rust`: 195 voiced mono 44.1 kHz Ogg Vorbis files from `references/voice/Geralt/` plus 1 shared `silence.ogg` stub
across 97 groups — 67 slot groups (including the new kneel group) + 30 direct callout groups
(`callout.*`, `mission.*`, `call_teammate.hila`) — with 170 event redirects on `prefix="rb16"`.
The `cop.kneel` take reuses the existing `cop.hands` surrender recording (`Сдавайся или пристрелю!`)
for `l02x_sin` only (D174 dropped `l02x_plu`, which exists in no shipped bank); no separate kneel recording was added. All 189 source MP3s in the
folder back Rust's take rows (D151/D164): 184 `char_rust`, the `mission.swat_van`
row of the mission bank, and 4 unmapped. The two event-less `cop.drop` takes and the excluded
`drop.body` shout ship no redirect. Of the 1,085 `char_rust` ids, 844 now ship and 229 are mapped
to slots without a recorded take (vanilla Rust audio); 12 are event-less. The mission bank adds
4 routed IDs and 226 that stay vanilla.
BeardLib `<Sounds>` + `hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across
`Setup:unload_packages` into heists. Extract into
`PAYDAY 2/assets/mod_overrides/Geralt VO over Rust/` (or `mods/`).
`Geralt_VO_over_Rust_Stream` (historical): 315 `.stream` files for the 29 slots the set carries
(alternate takes `civ.down` (2..4), `mask.go` (2), `inspire.faster` (2) left unused). Retired and
deleted from `dist/` 2026-11-28 (D89); superseded by `Geralt_VO_over_Rust` (D99).
`Arivus over Old Hoxton` (historical prototype): 324 `.stream` files — 18 slots the set carries plus
`call_teammate.hey_you` (the Geralt "Hoxton." callout borrowed per the owner's 2026-11-25 decision).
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

**The 27 Wwise-Vorbis ids** (fmt tag `0xFFFF`, cbSize 48, NOT decodable by the ADPCM codec):
`19464577, 23671359, 29989176, 31514573, 57837082, 73612626, 93274119, 94270922, 106075211, 130859193,
146534951, 180008979, 197975793, 199417180, 203920730, 213835843, 288173111, 319712703, 395725229,
447719148, 611761996, 615445658, 643109388, 651243456, 814815156, 815328029, 1021664295`.
An ADPCM pack cannot write these ids; they are written nowhere and covered by the optional BeardLib
`<Sounds prefix="rb21">` Ogg fallback when BeardLib 5.x is installed. Flagged `vorbis=true`;
Hila's rows report them with state `fallback (Vorbis hybrid; no ADPCM .stream)`.
The two “Watch the civilians” Vorbis IDs (`180008979`, `395725229`) are routed through `g27` (`civ.watch`), corrected from `g26` after the in-game report: “Make sure they behave” belongs to the watch-civilians bark, not “Use Cable Ties.”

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
- **R3. Uncovered slots stay VANILLA.** 27 ids are Wwise Vorbis (skipped on the .stream layer;
  covered by the optional BeardLib fallback); 0 removed slots; 0 `left_vanilla` ids.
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
  (1,085 non-empty) and mapped to 75/85 slots; the map is **filled**, awaiting in-game verification.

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
- **F5.** Hila's bank carries 27 Wwise Vorbis ids (fmt tag `0xFFFF`, flagged `vorbis=true` on
  Hila's rows) — none of them decodable with the ADPCM codec; a dedicated-bank ADPCM pack
  must filter Vorbis out the same way.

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
| char_rust — slot mapping | 1,085/1,085 ids (75/85 slots) |
| char_sydney — union | 1,078 ids (CSV 1,037 · .docx 1,077 · .pdf 1,077; 1 CSV-only id) |
| Hoxton/Clover — drafts | 472/472 · 306/306 non-empty |
| reference inventory — 5 archives | 4,492 WAV members |

## 4. The voice table — `voices.csv`

`voice_lines_vox/voices.csv` is **the one voice table and the only build input** (D164; five
per-heister `big_table_*.csv` files before it, D151): **6,603 rows over 40 columns**, every kept
heister in one file, one row per (bank, id) or per take, compiled once from the reference archives
and the retired community sheet exports. `tools/vo/ledger.py` owns the schema and reads it back;
`vo.stream` takes the ids, the vanilla/Vorbis flags and the exact per-id take; `vo.beardlib` takes
Rust's clip rows (`sound_id`/`group_id`/`ogg_name`/`prefix`/`event_ids`). Nothing reads a separate
takes or cuts table: every take, trim, split and source lives on the row that deals it.

D176 deleted the fifteen columns that were *our* bookkeeping rather than the audio's: the prose
cells (`notes`, `takes_note`, `whisper_note`, `whisper_draft_note`), our verdicts and flags
(`verdict`, `review`, `left_vanilla`, `overlap_with_original`), our counters (`n_ids`, `example_id`)
and the sheet cells (`sheet_id`, `sheet_text`, `named_by`, `source_row`, `transcript_bank`). What a
row is, the sheet says; what plays, the audio and the reading say. The edited ASR draft
(`whisper_line`) stays.

| heister | rows | banks |
|---|---|---|
| Clover | 306 | `robbers_mission_gen` 306 (reference bank, no pack) |
| Hila | 1,156 | `regular_vox` 887 + `robbers_mission_gen` 202, plus 67 mission `slot` takes |
| Hoxton | 2,241 | `regular_vox` 1,558 + `robbers_mission_gen` 472, plus 160 `slot` and 51 `callout` Arivus source-take rows |
| Rust | 1,512 | `char_rust` 1,281 (1,085 id + 138 `slot` + 58 `callout`) + `robbers_mission_gen` 231 |
| Sydney | 1,310 | `char_sydney` 1,078 + `robbers_mission_gen` 232 (reference bank, no pack) |

The 1,379 community-sheet rows are not here: they live in
`references/sheets/community_inventory.csv` (2026-12-14).

**Columns, in file order** (identity, the words, shipping, provenance, files and numbers, then the
derived cells):

- **identity** — `heister` (`Clover`/`Hila`/`Hoxton`/`Rust`/`Sydney`), `key` (the row's name: the
  numeric voice-line id on an `id` row, `heister:bank:kind:category:take_index` on a take row),
  `kind`, `bank` (the real `soundbanks/streamed/<bank>/` folder — the archive a row came from lives
  in `ref`, never in `bank`), `stream_id` (blank on a take row), `category` (the slot the row
  answers; blank where nothing upstream names one), `intent`.
- **the words** — `line` (the words that play), `en` (the English reading), `pack_line` (the line
  the pack plays: Hila the assigned take's `clip_text`, Rust the slot's **Russian** pool joined by
  ` | `), `cut_line` (the curated reference line), `whisper_line` (the edited ASR draft),
  `community_line` (the community sheet's wording), `clip_text` (the take's own text),
  `whisper_transcript` (what the ASR heard verbatim).
- **shipping** — `status`, `route`, `state`, `event_ids` (the events this id reaches),
  `slot_event_ids` (the slot's canonical events), `prefix`/`sound_id`/`group_id`/`ogg_name` (the
  BeardLib names: which heister switch, which Ogg, which group; blank on a `.stream` row),
  `take_index`, `vorbis` (`true`/`false` on every row).
- **provenance** — `ref` (the archive), `engine`, `fmt`.
- **files and numbers** — `source_file`, `t_start`/`t_end`, `duration_s`, `avg_logprob`,
  `no_speech_prob`, `audio_duration_s`, `rate_hz`, `uncompressed_bytes`, `member_path`.
- **derived** — `key`, `line`, `en`, `status` and `source` are computed from the row by
  `tools/build_voices_db.py`; `--check` fails on a stale cell, so nobody types them.

**`kind`** — `id` (a numeric voice-line id) or `slot`/`callout` (a row without one). Rust's rows are
BeardLib take groups; Hoxton's 211 are retained source-take inventory supporting the stream-id
assignments; Hila's 67 mission rows are the source takes for her mission ids.

**`state`, `route`, `status`** — `state` is what the **pack** does with the row, not whether a slot
is mapped:

| `state` | rows | what it means |
|---|---|---|
| `shipped (.stream)` / `shipped (.stream, mission bank)` | 2,037 / 506 | an id-keyed Wwise file the pack writes |
| `shipped (BeardLib)` | 1,042 | an Ogg plus event redirects |
| `fallback (Vorbis hybrid; no ADPCM .stream)` | 27 | the BeardLib fallback for an id vanilla streams as Vorbis |
| `recorded (stream take pool)` / `recorded (id-keyed bank; the ids carry it)` | 211 / 67 | a take the ids above it deal |
| `left vanilla (unwritten)` | 775 | no assigned take (Rust's 226 mission ids; Hoxton's 381 regular and 168 mission ids — `Arivus_VO_over_Old_Hoxton` emits a deterministic silent `.stream` stub for each Hoxton id, D168/D169) |
| `mapped, no take (vanilla audio)` | 229 | a slot with no recorded take (safe Rust events redirect to `silence.ogg`, D168/D169) |
| `event-less (unshipped)` / `recorded (no event, unshipped)` | 12 / 3 | recorded, but no event reaches it (incl. the excluded `drop.body` shout) |
| `reference bank (no pack)` | 1,616 | Clover and Sydney |

`route` is how a shipping id ships — `stream`, `beardlib`, `hybrid`, blank when nothing ships — and
`status` is the closed normalization of the thirteen `state` values (four of them say the same thing
two ways, and `bank` already tells a mission bank from a regular one): `shipped_stream` 2,543,
`reference` 1,616, `shipped_beardlib` 1,042, `vanilla` 775, `recorded` 278, `mapped_no_take` 229,
`shipped_hybrid` 27, `event_less` 12, `recorded_unshipped` 3.

**`source`** is the one file a row's audio comes from: its take
(`references/voice/<Char>/<name>.mp3`), else its extracted archive member (`<archive>.7z:<id>.english.wav`),
else blank (only 381 unvoiced Hoxton regular ids have neither).

**`intent`** — what the line is **for**, from one closed vocabulary (`tools/vo/intents.py`: 33 base
tokens + one token per distinct mission event = 87). A token is the **event's** meaning, not the
slot's name: the reference sheet's event names decide, so `v07` "It's Done" (`mission_done`), `v23`
"The Drill is done" (`mission_drill_done`) and `v24` "The Computer is done" (`mission_obj_done`) are
three tokens. Hila's `regular_vox` rows carry the slot's token, her mission rows one token per
`mission.*` slot; Rust carries the token of the event it re-voices, its own `callout.*` where Hila
has no id, and `call_teammate` for a call by name; Sydney maps her `.docx` labels onto the same
tokens. The mission bank was read line by line (D162): Arivus's, Clover's and Geralt's ids carry no
category upstream, so each English line was read against the mission positions and the shared slots
(`SWAT van coming in.` is `mission.swat_van`, `I found the keycard.` is `mission.keycard_found`), and
`tools/classify_mission_lines.py --check` re-derives the reading (567 corroborating event-id pairs,
no disagreement); 910 of that bank's 1,009 rows answer a position.

Never blank (D161), and never silent (D165/D166). A row with no category upstream carries a token from
**`tools/vo/readings.py`** — the purpose its own English line states (`Here's one!` `mission_got_one`,
`Shit's stuck.` `objective_tech`, `Get stuffed, you arseholes!` `taunt`, `We're through!`
`mission_entered`) — or `unclassified` (12 rows: garbled, or a question with no object; the reason
each one is not read was written in its `notes` cell until D176 retired that column). Whole-line matches only, no keywords; a reading writes the token and
**never** a `category`, because the line says what the take does, not which slot it sits in. The pass
added `taunt` (the sheet's `g90`) and `celebrate` (`found_item` was retired in D166 in favor of
`mission_got_one` and `mission_found_another`). `tools/check_voice_lines.py` re-derives the reading, and `intent_audit.md` prints the rule for every
line: 195 rows read, 12 leftovers, 0 blanks. `voice_lines_vox/intent_audit.csv` (from `tools/audit_intents.py`) is the
sheet-grounded half of that pass: **event rows without a `slot` column** — `event_ids`,
`intent_gloss` (the sheet's own words, verbatim), and three reference columns read from this table
(`en_reference`, `reference_lines`, `sydney_same_intent`). The sheet is authoritative for both
`event_ids` and `intent_gloss`. The 11 columns it carried before D175
(`intent`, `id_event_ids`, `id_event_provenance`, `sheet_event_names`, the four pack-take columns,
`verdict`, `note`) were the tool's own bookkeeping and are gone; the findings they encoded stay in
`docs/pd2-las/DECISIONS.md`. The CSV has one row per distinct sheet event; when several ledger
slots share an event, their reference evidence is combined. A slot whose ids the sheet does not
name contributes no audit row. Rust direct `char_rust` callout rows
are BeardLib routes read by `beardlib.py`, not aliases in the shared regular-bank loader; their
reviewed routes are `callout.breach`/`v14`, `callout.find_target`/`v39`, `callout.key_pickup`/`v11`,
`callout.next_objective`/`v09`, `mission.got_all`/`p28|v22`, `mission.greeting`/`v56`, and
`mission.murkies`/`v50`. Pack-take columns contain actual `slot`/`callout` rows only. Token-only
positions use `reference_lines` for non-pack evidence, and Sydney's fine
unit/throwable/exact-name labels filter `sydney_same_intent`;
broad token comparisons are reference evidence, not routes. The current 162-position table has 85
Hila, 48 Hila-mission, 94 Hoxton-take, 99 Rust-take, 134 Sydney-comparison, and six token-only
reference cells; 144 positions name an event. `python3 tools/audit_intents.py --check` checks both
the CSV and its generated Markdown summary (D170).

**Computer-done ID evidence (D170).** The direct Hoxton `callout.computer_done` takes independently
carry `v24` (“The Computer is done”). Sheet rows support `14838561` and `132611538`; their legacy
`p08|p09` per-ID cells remain provenance while their sheet-supported slot metadata is `v24`; the
direct takes supply the canonical route. `199619767` has a blank sheet row, no raw bank occurrence,
and only an ASR draft, so its legacy `p08|p09` mapping remains
`ear_check,id_absent` pending primary evidence. `238171104` has a blank sheet row/no raw occurrence
and retains `v24` with `id_absent`; `336667434` has a blank sheet row and a raw occurrence in
`robbers_mission_gen.bnk`, with `d01x_sin|d02x_sin` retained as never-fire provenance. These raw
little-endian ID scans are occurrence checks, not semantic HIRC verification or fresh listening.

**Whisper columns** — `whisper_transcript` is what the ASR heard verbatim, beside `avg_logprob` and
`no_speech_prob`. Every machine transcript is Whisper small (`faster-whisper`, CTranslate2 int8; `ru`
for Geralt) and `engine` says which — or `manual` for Arivus's purpose-authored takes. Until D176 a
`verdict` cell (`MATCH`/`CONTAINS`/`HOMOPHONE`/`PARTIAL`/`DIFFERS`/`NO-SPEECH`/…) and its
`whisper_note` recorded our reading of that transcript; both are gone, together with the tool that
re-judged them, because a judgement cell cannot be checked against the audio it describes. `HOMOPHONE` (D148) findings stay in this record and in
`tools/vo/homophones.py`.

**Take windows.** A take row states its `source_file` and trim (`t_start`/`t_end`, or `splits` for a
spliced take); a BeardLib id row joins its group's takes into `;`-joined windows. The per-id deal is
round-robin in the stream manifest's id order (ids ordered lexically by decimal string). Take files
are named `<slot>.<take_index>.<text>.<ext>`; files no row cites use
`unmapped.<number>.<text>.<ext>`. Filename slugs omit Windows-reserved punctuation while
`clip_text` retains the reading verbatim. Unmapped files still retain their own physical
track and take number; they are not omitted from the source census.

**`review`** — the 25 space-free tags that summarised the prose cells (`source_conflict` 981,
`events_never_fire` 577, `mission_not_built` 394, `id_absent` 288, …) were deleted with them in
D176: a tag list built by matching phrases in a note is our reading, and the counts it carried stay
in `docs/pd2-las/DECISIONS.md`. What the notes said about each row was not repudiated, only
unshipped.

**Sydney's `category`** is the fine `.docx` category, which used to sit beside the CSV's coarser
reuse group (`Name`, `Hurt`, `Command`, `Special Unit`, `Timer`, …) in the now-retired `notes`, so
the two differing is not a contradiction. Where the `.docx` and the CSV disagree on a called
teammate (`66760172`, `610889584`, `301565555`, `180275842`: "Bonnie" vs "Bodhi"), the row keeps
both readings in `community_line` and `whisper_transcript`.

Rows are ordered heister (`Clover`, `Hila`, `Hoxton`, `Rust`, `Sydney`), then bank, then kind (`id`,
`slot`, `callout`), then the numeric id (or the slot and take index). The file is UTF-8, LF, no BOM,
like every other table here.

**`event_ids` is checkable against the game, and D177 checks it.** An event name is the FNV-1
hash of a string and the banks hold it as a Wwise `Event`; a `stream_id` is the **source id** of a
`Sound` object, not a Wwise object id, and it names `<bank>/<id>.stream`. The join is therefore the
bank's own graph — `Event → action → Play target → DirectParentID chain → Sound → source id` — and
`python3 tools/vo/trace_events.py` walks it: `--check` compares the walk with this table's
`event_ids` and pins the totals (`regular_vox` 781 confirmed / 586 unconfirmed / 211 ids with no
Sound in the bank; `robbers_mission_gen` 102 / 35 / 45; Rust's 844 BeardLib pairs untraceable, the
archive has no `char_rust.bnk`), and `--disagreements` prints every pair the banks do not confirm —
those rows name the event their **slot** answers, while the bank says which event posts that id.
The tool reports; it never rewrites a cell.

Validate and regenerate with `python3 tools/vo/ledger.py --check`,
`python3 tools/build_voices_db.py --check` (the derived cells) and the full gate
`python3 tools/check_voice_lines.py`; `tests/test_vo_table.py`, `tests/test_vo_schema.py`,
`tests/test_voices_db.py` and `tests/test_vo_event_trace.py` pin what this section says.
