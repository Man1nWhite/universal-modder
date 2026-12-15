# VO reference: install contract, format, rules and findings

Replaces the `install` and `format` tabs (and the workbook's README/coverage/sources docs) that
were deleted 2026-12-11 in favor of the per-id ledger — one file per kept heister under
`voice_lines_vox/big_table_*.csv`.
Read [PAYDAY 2 voice-line data](../README.md#payday-2-voice-line-data) for the files table. The member-level record lives
the ledgers' archive/provenance columns; the retired `shared/` tables (including the member inventory
and the ME2 `source_transcripts.csv`) are removed. Nothing here overrides the primary recordings in
`references/voice/`.

## 1. Install contract

**Prerequisites.** `Miranda_Lawson_VO_over_Hila_Stream`: any BLT / SuperBLT build for all 1,062
`.stream` files; BeardLib 5.x (with SuperBLT XAudio) is optional and activates the 35 Ogg Vorbis
fallback takes for the 27 Wwise Vorbis ids. `Arivus_VO_over_Old_Hoxton`: any BLT / SuperBLT build
for all 1,709 `.stream` files — no BeardLib at all (his ledger carries no Wwise Vorbis ids, so
there is no fallback to register; D154). `Geralt_VO_over_Rust`: SuperBLT + BeardLib 5.x
(required for `<Sounds prefix="rb16">` redirects).

**Layout.**

```
PAYDAY 2/
 └─ mods/ (or assets/mod_overrides/ for Geralt_VO_over_Rust)
     ├─ Miranda Lawson VO over Hila Stream/
         ├─ main.xml               ← mod marker + optional BeardLib <Sounds prefix="rb21"> Vorbis fallback
         ├─ mod.txt               ← makes the folder appear in the main-menu mod list
         ├─ README.txt
         ├─ hooks/beardlib_sound_fix.lua  ← idempotent BeardLib 5.2.0 XAudio lifecycle fix
         ├─ voicelines/mira_*.ogg ← 35 Ogg Vorbis takes for the 7 Wwise Vorbis-affected slots
         ├─ hila_stream_map.csv + hila_mission_stream_map.csv  ← build manifests
         └─ soundbanks/streamed/{regular_vox,robbers_mission_gen}/<id>.stream
     └─ Arivus VO over Old Hoxton/
         ├─ main.xml               ← mod marker only (no hooks, no scripts, no <Sounds>)
         ├─ mod.txt / README.txt
         ├─ arivus_stream_map.csv + arivus_mission_stream_map.csv  ← build manifests
         └─ soundbanks/streamed/{regular_vox,robbers_mission_gen}/<id>.stream
```

**Steps.** 1. Unzip into `PAYDAY 2/mods/` so that `mods/Miranda Lawson VO over Hila Stream/main.xml`
exists (one folder deep — double nesting is the classic failure); `Arivus_VO_over_Old_Hoxton.zip`
extracts the same way (`mods/Arivus VO over Old Hoxton/main.xml`). For
`Geralt_VO_over_Rust.zip`, extract `Geralt VO over Rust` into `PAYDAY 2/assets/mod_overrides/` (or `mods/`).
2. Start the game. 3. Play a heist as the pack's heister. 4. Without BeardLib, the Miranda
`.stream` files play with no Lua activity; with BeardLib 5.x installed,
`hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across heist transitions. The Arivus
pack needs neither BeardLib nor any hook: its folder is `main.xml` + `mod.txt` + `soundbanks/`.

**Uninstall.** Remove the folder, or toggle the mod off in the main-menu list. Nothing is written
elsewhere; removal is complete.

**If a line still sounds vanilla.** It is one of: (a) one of the 27 Vorbis ids when BeardLib 5.x is
not installed (or event `s32x_sin`, intentionally skipped in the BeardLib fallback because `p31`
overlaps non-Vorbis IDs); (b) a slot left vanilla by rule — Hila: 0 removed slots, 0 `left_vanilla`
ids, the mission bank ships all 202 of its ledger rows; Arivus: 23 ids on the three mapped-but-
untaken slots (`mark.generic`, `tech.generic`, `callout.exit`), 9 `left_vanilla` (the `drop.body`
stealth shout) plus the 8 unclassified rows that name no slot, and in the mission bank 4 vanilla
ids + the 269 community reference rows; (c) an uncovered Rust bark/mission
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
`hooks/beardlib_sound_fix.lua` across 12 bark events; 0 removed slots; 0 `left_vanilla`) +
202/202 `robbers_mission_gen` `.stream` files. Total 1,062 — 100% pure Mira MP3
(0 ME2 OGGs). Manifests: `hila_stream_map.csv` and `hila_mission_stream_map.csv`. Heard in game
(user, 2026-11-25): works; expanded 2026-12-05 (D138) to 85/85 `regular_vox` slots.
`Geralt_VO_over_Rust`: 185 mono 44.1 kHz Ogg Vorbis takes from
`references/voice/Geralt/` across 88 bark groups — 58 slot groups (all in the ledger, 85-slot
metadata shared) + 30 direct callout groups (`callout.*`, `mission.*`, `call_teammate.hila`) — = 117 redirects on
`prefix="rb16"`. All 189 source MP3s of the folder back the take rows of `big_table_rust.csv`
(D151): 184 `char_rust`, the `mission.swat_van` row of the mission bank, 4 unmapped; the 2 event-less
`cop.drop` takes ship nowhere. Of the 1,085 `char_rust` ids, only the 840 in a shipping slot get a
Geralt line: 237 sit in slots that carry event names but no recorded take (they play vanilla Rust
audio, `state` = `mapped, no take (vanilla audio)`) and 8 are `event-less (unshipped)`.
BeardLib `<Sounds>` + `hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across
`Setup:unload_packages` into heists. Extract into
`PAYDAY 2/assets/mod_overrides/Geralt VO over Rust/` (or `mods/`).
`Geralt_VO_over_Rust_Stream` (historical): 315 `.stream` files for the 29 slots the set carries
(alternate takes `civ.down` (2..4), `mask.go` (2), `inspire.faster` (2) left unused). Retired and
deleted from `dist/` 2026-11-28 (D89); superseded by `Geralt_VO_over_Rust` (D99).
`Arivus_VO_over_Old_Hoxton` (current, D154): 1,709 `.stream` files — 1,510 `regular_vox`
(1,542 loadable ids: 1,510 shipped, 23 mapped-no-take, 9 left vanilla; 8 unclassified rows name
no slot) + 199 `robbers_mission_gen` (of 472: 4 vanilla, 269 community reference rows ship
nothing). The pool is the 186 recorded take rows of `big_table_hoxton.csv`; ids deal them
round-robin per slot. 0 Wwise Vorbis ids → no BeardLib, no hooks, no `<Sounds>`. Manifests:
`arivus_stream_map.csv` + `arivus_mission_stream_map.csv`. Extract into `PAYDAY 2/mods/`. Not yet
heard in game.
`Arivus over Old Hoxton` (historical): 324 `.stream` files — 18 slots the set carries plus
`call_teammate.hey_you` (the Geralt "Hoxton." callout borrowed per the owner's 2026-11-25 decision).
Retired and deleted from `dist/` 2026-11-28 (D89); never heard in game; superseded 2026-12-14 by
the id-keyed pack of the standing name (D154).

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
`big_table_hila.csv` reports them with state `fallback (Vorbis hybrid; no ADPCM .stream)`.

**Codec and build.** `tools/pd2-las/wwise_ima.py` — read/decode/encode/write a `.stream`: header,
duration, peak. Reproducible (integer-only numpy batches; `-fflags +bitexact`; per-block start-index
search). Manifests: `hila_stream_map.csv` + `hila_mission_stream_map.csv` (Miranda) ·
`arivus_stream_map.csv` + `arivus_mission_stream_map.csv` (Arivus, D154) ·
`geralt_rust_vo_map.csv` (Geralt).

## 3. Rules and findings

**Rules.**
- **R1. The ID is the handle.** Wwise strips every name; a line is a file
  `soundbanks/streamed/<bank>/<id>.stream`. Line text is evidence, never an override.
- **R2. Install one .stream pack per id set** — today `Miranda_Lawson_VO_over_Hila_Stream`
  (Hila's 887 + 202 ids) and `Arivus_VO_over_Old_Hoxton` (Old Hoxton's 1,542 + 472 ids): the two
  id sets are disjoint (finding F1's corollary), so they install side by side. The Geralt
  shared-bank stream pack was retired and deleted 2026-11-28 (D89); Rust ships via BeardLib
  `<Sounds>` event redirects. Never install two packs that write the same ids.
- **R3. Uncovered slots stay VANILLA.** Hila: 27 ids are Wwise Vorbis (skipped on the .stream
  layer; covered by the optional BeardLib fallback); 0 removed slots; 0 `left_vanilla` ids.
  Arivus: 0 Vorbis; 23 ids on slots that ship no take, 9 `left_vanilla` (all of them the
  `drop.body` stealth-shout ids), 8 rows name no slot and ship nothing.
- **R4. Community-sheet wording is community-sourced:** wrong, stale and duplicated rows exist;
  `sheet_needs_review` marks them. Sydney rows are document-sourced; pdf-only ids are unverified.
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
  in `big_table_hila.csv`. The original sheet listed 124587299 and 134605380 twice each, and the two
  missing ids — 124616049 and 134711817 — are tracked via `sheet_id` / `correction_evidence` in
  `big_table_hila.csv` (D132).
- **F3.** Primary `char_rust` (1,085 ids) shares 0 ids with community `regular_vox` and 0 ids with
  kept `robbers_mission_gen`. Rust's bank question (D71) stays open; `Geralt_VO_over_Rust` ships
  via BeardLib `<Sounds>` event redirects on `prefix="rb16"` (D99).
- **F4.** The Miranda pack was heard in game and works (2026-11-25, user report). The Geralt pack
  has NOT been heard in game yet. Nothing here is in-game-verified beyond the Miranda pack.
- **F5.** Hila's bank carries 27 Wwise Vorbis ids (fmt tag `0xFFFF`, flagged `vorbis=true` in
  `big_table_hila.csv`) — none of them decodable with the ADPCM codec; a dedicated-bank ADPCM pack
  must filter Vorbis out the same way.

**Coverage (as at 2026-12-09).**

| Metric | Value |
|---|---|
| regular_vox — community slice held | 2,927 rows (Hoxton 1,550 · Clover 1,377) |
| regular_vox — total (with hila-dlc-bank) | 3,814 rows (2,927 community + 887 hila-dlc-bank) |
| regular_vox ∩ Hila pack bank (887) | **0** — the pack bank's ids appear nowhere in the community export (finding F1) |
| Hila pack bank — written | 860 written · 27 Vorbis · 0 removed-slot (0 slots) · 0 left vanilla on purpose |
| Arivus pack banks — written (D154) | regular_vox 1,510 written · 23 removed-slot ids (3 slots) · 9 left vanilla · 8 unclassified rows name no slot; robbers_mission_gen 199 written · 4 vanilla · 269 reference rows ship nothing; 0 Vorbis |
| robbers_mission_gen — community slice held | 897 rows |
| robbers_mission_gen — primary archives | Hila 202 (196 in kept sheet) · Rust 230 (224 in kept sheet) · Sydney 232 (231 in kept sheet) |
| robbers_mission_gen — ledger rows | Hila 202 = 202 shipped (the 2 review-flagged sheet folds live in `references/sheets/community_inventory.csv`) |
| char_rust — primary bank | 1,085 ids (0 shared with community regular_vox or kept robbers_mission_gen) |
| char_rust — slot mapping | 1,085/1,085 ids (75/85 slots) |
| char_sydney — union | 1,078 ids (CSV 1,037 · .docx 1,077 · .pdf 1,077; 1 CSV-only id) |
| Hoxton/Clover — drafts | 472/472 · 306/306 non-empty |
| reference inventory — 5 archives | 4,492 WAV members |

## 4. The per-heister ledgers — the build input

One file per kept heister under `voice_lines_vox/`, **one row per (bank, id)**, compiled from the
reference archives and the retired community sheet exports (D151/D153) and read back by the pack builders
(`tools/vo/ledger.py`):

| ledger | rows | banks |
|---|---|---|
| `big_table_clover.csv` | 306 | `robbers_mission_gen` 306 archive rows |
| `big_table_hoxton.csv` | 2,208 | `regular_vox` 1,550 id rows + `robbers_mission_gen` 472 archive rows, plus 164 `slot` and 22 `callout` Arivus clip rows |
| `big_table_hila.csv` | 1,156 | `regular_vox` 887 + `robbers_mission_gen` 202, plus 67 mission `slot` takes |
| `big_table_rust.csv` | 1,513 | `char_rust` 1,283 (1,085 id + 143 `slot` + 55 `callout`) + `robbers_mission_gen` 230 |
| `big_table_sydney.csv` | 1,310 | `char_sydney` 1,078 + `robbers_mission_gen` 232 |

That is **6,493 rows** over the standardized **49 columns** (identical header on all five; the
1,379 community-sheet rows moved to `references/sheets/community_inventory.csv`, 2026-12-14). The
three packs are built *from* these files: `vo.stream` takes the ids, the
vanilla/Vorbis flags and the exact per-id take from the ledger for `hila` and `arivus` (D154), and
`vo.beardlib` takes the routed clip rows (`sound_id`/`group_id`/`ogg_name`/`prefix`/`event_ids`) as
the clip list for `geralt` — Arivus's 186 clip rows keep their provenance but carry no route since
D154. All three rebuilds are byte-identical to the tracked zips. Every take, trim, split and source lives on the row that deals
it — nothing reads a separate takes or cuts table.

**Columns.**

- `kind` — `id` (a numeric-stream row: a voice-line id) or `slot`/`callout` (a BeardLib take, one
  row per take that cycles a slot's ids or answers a callout group; Rust's 143 slot rows and 55
  callout groups). A `slot`/`callout` row has a blank `stream_id`. (The community-sheet rows are
  `kind=sheet` no more: they live in `references/sheets/community_inventory.csv`.)
- `bank` — the `soundbanks/streamed/<bank>/` folder, and always the real one: the archive a row
  was extracted from lives in `ref`, never in `bank`. A pack writes one or two
  of these.
- `state` — what the **pack** does with the id, not whether a slot is mapped. `shipped (.stream)`
  (860 Hila + 1,510 Hoxton `regular_vox` + 199 Hoxton mission), `fallback (Vorbis hybrid; no ADPCM .stream)` (27 Hila), `shipped (.stream, mission
  bank)` (202 Hila), `recorded (id-keyed bank; the ids carry it)` (the 67 Hila
  mission take rows and the 184 Hoxton Arivus clip rows: the ids are written, the take rows carry
  their own Whisper columns), `shipped (BeardLib)` (840 Rust), `mapped, no take (vanilla audio)`
  (237 Rust + 23 Hoxton: the slot has event names but no recorded take), `event-less (unshipped)`
  (8 Rust `cop.drop`), `recorded (no event, unshipped)` (the 2 Rust `cop.drop` takes and the 2
  Hoxton `drop.body` stealth-shout takes), `left vanilla (unwritten)` (Rust's 230 mission ids,
  Hoxton's 17 — the 9 `drop.body` ids + 8 unclassified —, all Hila 0), `reference
  bank (no pack)` (Sydney, Hoxton, Clover). `left_vanilla` and `vorbis` are `true`/`false` on
  every row.
- `route` — how a shipping id ships: `stream` (an id-keyed Wwise file), `beardlib` (an Ogg plus
  event redirects), `hybrid` (the BeardLib fallback for an id the vanilla bank streams as Vorbis),
  blank when nothing ships.
- `take_index` — the exact take that id plays, 1-based into the slot's pool. The ledger carries the
  round-robin assignment and the builder applies it.
- `source_file` — the take's file in its archive, the thing a `.stream` build cuts.
- `event_ids`, `prefix`, `sound_id`, `group_id`, `ogg_name` — the BeardLib names: which events a
  group redirects, on which heister switch, to which Ogg. Blank on a `.stream` row.
- `intent` — **what the line is for**, from one closed vocabulary
  (`tools/vo/intents.py`: 31 base tokens + one token per distinct mission event = 86). A token is
  the **event's** meaning, not the slot's name: the reference sheet's event names decide, so `v07`
  "It's Done" (`mission_done`), `v23` "The Drill is done" (`mission_drill_done`) and `v24` "The
  Computer is done" (`mission_obj_done`) are three tokens, and `mission.vents` / `mission.swat_van`
  / `assault.incoming` are three different barks. Hila's `intent` column carries the slot's token on
  the `regular_vox` rows of `big_table_hila.csv`, and one mission token per `robbers_mission_gen`
  slot. Rust: the same token as the event it re-voices (Rust authors none of its own — it is a
  re-voice of the same barks), its own `callout.*` where Hila has no id, and `call_teammate` for a
  call by name. Sydney: a per-category mapping from her free-text `.docx` labels, both tables, so her
  wording lands on the same tokens.
  Blank only where nothing exists upstream: all of Clover's 306 rows, Hoxton's 472
  `robbers_mission_gen` archive rows, the 8 Hoxton `regular_vox` ids no category names, and
  Rust's 230 vanilla mission-bank ids (Clover and the Hoxton archive carry no categories at all).
  The builder refuses an unknown token;
  `tests/test_intent_vocabulary.py` pins it, and `voice_lines_vox/intent_audit.csv` (generated by
  `tools/audit_intents.py`) is the per-slot reading of every take against its event.
- `cut_line` / `community_line` / `whisper_line` — the reference line, the community sheet's
  wording, and the Whisper draft.
- `pack_line` — the line the pack plays. Hila: the assigned take's `clip_text`. Rust: the slot's
  **Russian** pool joined by ` | `. It is *not* the English reference line (that is
  the slot's row in `big_table_hila.csv`/`big_table_rust.csv`).
- `source_file`, `t_start`, `t_end`, `verdict` — the take's source and trim, and the Whisper verdict:
  `MATCH`, `CONTAINS`, `HOMOPHONE`, `PARTIAL`, `DIFFERS`, `NO-SPEECH`, `TRANSCRIBED-INTENT`,
  `TRANSCRIBED-NEW`. `HOMOPHONE` (D148) means the only difference between the take and its
  `clip_text` is a known mishearing (`tools/vo/homophones.py`): the recording is right and the
  transcription is not, so `whisper_transcript` keeps what was heard and `whisper_note` names every
  respelling applied. Re-judge the stored transcripts after a rules change with
  `python3 tools/verify_vo_whisper.py --pack-type <hila|hila_mission|geralt> --recheck-verdicts`
  (no audio, no model). On a Rust `char_rust` id row the mirrored take window and stats were
  dropped (2026-12-14): the row keeps `take_index` + `source_file` as its binding pointer to the
  clip row that carries the actual `t_start`/`t_end`/`verdict`. Hila's id rows *are* the per-id
  take record (ids within a slot bind different takes), so theirs stay. Hoxton's shipped id rows
  carry their own `t_start`/`t_end`/`source_file` too since D154 — copied from the clip row the
  take comes from, because the `.stream` build cuts from the id row — while the mapped-no-take and
  left-vanilla id rows keep no binding at all.
  Take files are named `<slot>.<take_index>.<text>.mp3` since 2026-12-14 — the original
  filename's line text after the heister/session/style prefixes (a file feeding several slots
  keeps the name of its first citing row); files no ledger row cites are `unmapped.<original>`.
- Sydney `category` is the fine `.docx` category; `notes` starts with the community CSV's coarser
  `note` (a reuse group: `Name`, `Hurt`, `Command`, `Special Unit`, `Timer`, …), so a `notes` that
  differs from `category` is not a contradiction. Where the `.docx` and the CSV disagree on which
  heister is called (`66760172`, `610889584`, `301565555`, `180275842`: "Bonnie" vs "Bodhi"),
  `notes` names both readings and what the Whisper draft heard; the 64 ids whose category is empty
  in both sources say so.

Every machine transcript carried in the ledgers was produced locally with Whisper small
(`faster-whisper`, CTranslate2 int8; `ru` for Geralt) and the `engine` column says which:
`faster-whisper small (ct2 int8, en)`, `faster-whisper small (ct2 int8, ru)`, or `manual` — the
Arivus pack's purpose-authored takes, whose text is the pack's own, not an ASR draft.
Community-sheet wording is community-sourced;
the ledger reports what the source says, not what the audio proves. The retired `shared/transcripts.csv` (4,932 rows) held the same data and is removed; the ledgers are the record.

The community heister-callout table (236 `(category, event, meaning, raw_cell)` rows) that the
retired workbook carried as its `heister_callouts` tab is not replicated in the big table; the raw
community source — `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv` — is unchanged
and kept as provenance.

Run `python3 tools/vo/ledger.py --check` (or the full gate `python3 tools/check_voice_lines.py`) to validate all five ledgers against this contract.
