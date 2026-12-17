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
`.stream` files; BeardLib 5.x (with SuperBLT XAudio) is optional and activates the 33 Ogg Vorbis
fallback takes for the 27 Wwise Vorbis ids. `Geralt_VO_over_Rust`: SuperBLT + BeardLib 5.x
(required for `<Sounds prefix="rb16">` redirects).

**Layout.**

```
PAYDAY 2/
 └─ mods/ (or assets/mod_overrides/ for Geralt_VO_over_Rust)
     └─ Miranda Lawson VO over Hila Stream/
         ├─ main.xml               ← mod marker + optional BeardLib <Sounds prefix="rb21"> Vorbis fallback
         ├─ mod.txt               ← makes the folder appear in the main-menu mod list
         ├─ README.txt
         ├─ hooks/beardlib_sound_fix.lua  ← idempotent BeardLib 5.2.0 XAudio lifecycle fix
         ├─ voicelines/mira_*.ogg ← 33 Ogg Vorbis takes for the 7 Wwise Vorbis-affected slots
         ├─ hila_stream_map.csv + hila_mission_stream_map.csv  ← build manifests
         └─ soundbanks/streamed/{regular_vox,robbers_mission_gen}/<id>.stream
```

**Steps.** 1. Unzip into `PAYDAY 2/mods/` so that `mods/Miranda Lawson VO over Hila Stream/main.xml`
exists (one folder deep — double nesting is the classic failure). For
`Geralt_VO_over_Rust.zip`, extract `Geralt VO over Rust` into `PAYDAY 2/assets/mod_overrides/` (or `mods/`).
2. Start the game. 3. Play a heist as the pack's heister. 4. Without BeardLib, the Miranda
`.stream` files play with no Lua activity; with BeardLib 5.x installed,
`hooks/beardlib_sound_fix.lua` keeps XAudio buffers alive across heist transitions.

**Uninstall.** Remove the folder, or toggle the mod off in the main-menu list. Nothing is written
elsewhere; removal is complete.

**If a line still sounds vanilla.** It is one of: (a) one of the 27 Vorbis ids when BeardLib 5.x is
not installed (or event `s32x_sin`, intentionally skipped in the BeardLib fallback because `p31`
overlaps non-Vorbis IDs); (b) a slot left vanilla by rule (0 removed slots; 0 `left_vanilla` ids in the Hila ledger;
     the mission bank ships all 202 of its ledger rows); (c) an uncovered Rust bark/mission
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
ids minus 27 Vorbis, covered by the optional hybrid BeardLib fallback: 33 `voicelines/mira_*.ogg` +
`hooks/beardlib_sound_fix.lua` across 12 bark events; 0 removed slots; 0 `left_vanilla`) +
202/202 `robbers_mission_gen` `.stream` files. Total 1,062 — 100% pure Mira MP3
(0 ME2 OGGs). Manifests: `hila_stream_map.csv` and `hila_mission_stream_map.csv`. Heard in game
(user, 2026-11-25): works; expanded 2026-12-05 (D138) to 85/85 `regular_vox` slots.
The Vorbis ids `180008979` ("Make sure they behave.") and `395725229` ("Keep the civilians
in check.") were incorrectly filed under `g26` (use cable ties). Their source sheet says
"Watch the civilians": they now route through `civ.watch` / BeardLib `g27`. This
corrects the manifest and redirect; live in-game playback still needs confirmation.
`Geralt_VO_over_Rust`: 196 mono 44.1 kHz Ogg Vorbis files from `references/voice/Geralt/`
across 97 groups — 67 slot groups (including the new kneel group) + 30 direct callout groups
(`callout.*`, `mission.*`, `call_teammate.hila`) — with 170 event redirects on `prefix="rb16"`.
The `cop.kneel` take reuses the existing `cop.hands` surrender recording (`Сдавайся или пристрелю!`)
for `l02x_sin` and `l02x_plu`; no separate kneel recording was added. All 189 source MP3s in the
folder back the take rows of `big_table_rust.csv` (D151): 184 `char_rust`, the `mission.swat_van`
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
`big_table_hila.csv` reports them with state `fallback (Vorbis hybrid; no ADPCM .stream)`.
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
| `big_table_hoxton.csv` | 2,208 | `regular_vox` 1,550 id rows + `robbers_mission_gen` 472 id rows, plus 164 `slot` and 22 `callout` Arivus source-take rows |
| `big_table_hila.csv` | 1,156 | `regular_vox` 887 + `robbers_mission_gen` 202, plus 67 mission `slot` takes |
| `big_table_rust.csv` | 1,514 | `char_rust` 1,284 (1,085 id + 144 `slot` + 55 `callout`) + `robbers_mission_gen` 230 |
| `big_table_sydney.csv` | 1,310 | `char_sydney` 1,078 + `robbers_mission_gen` 232 |

That is **6,494 rows** over the standardized **49 columns** (identical header on all five; the
1,379 community-sheet rows moved to `references/sheets/community_inventory.csv`, 2026-12-14). The
three voice packs are built *from* these files: `vo.stream` takes the ids, the
vanilla/Vorbis flags and the exact per-id take from the ledger; `vo.beardlib` takes the Rust clip
rows (`sound_id`/`group_id`/`ogg_name`/`prefix`/`event_ids`) as the clip list. Arivus over Hoxton
now uses `vo.stream` like Miranda over Hila, with regular and mission-bank IDs assigned to trimmed
takes. Every take, trim, split and source lives on the row that deals it (or on a retained source-take
row when no numeric ID routes it) — nothing reads a separate takes or cuts table.

**Columns.**

- `kind` — `id` (a numeric voice-line ID) or `slot`/`callout` (a row without a numeric ID).
  Rust's rows are BeardLib take groups; Hoxton's 186 rows are retained source-take inventory that
  supports the stream-ID assignments; Hila's mission-bank slot rows are source takes for its IDs.
  A `slot`/`callout` row has a blank `stream_id`. (The community-sheet rows are
  `kind=sheet` no more: they live in `references/sheets/community_inventory.csv`.)
- `bank` — the `soundbanks/streamed/<bank>/` folder, and always the real one: the archive a row
  was extracted from lives in `ref`, never in `bank`. A pack writes one or two
  of these.
- `state` — what the **pack** does with the id, not whether a slot is mapped. `shipped (.stream)`
  (860 Hila; 1,288 Hoxton), `fallback (Vorbis hybrid; no ADPCM .stream)` (27 Hila), `shipped (.stream,
  mission bank)` (202 Hila; 199 Hoxton), `recorded (id-keyed bank; the ids carry it)` (Hila's 67
  mission take rows), `recorded (stream take pool)` (Hoxton's 186 retained source-take rows),
  `shipped (BeardLib)` (848 Rust), `mapped, no take (vanilla audio)` (229 Rust),
  `event-less (unshipped)` (12 Rust), `recorded (no event, unshipped)` (Rust's 3
  takes, including the excluded `drop.body` shout), `left vanilla (unwritten)` (Rust's 230 mission IDs; Hoxton's 262 regular and
  273 mission IDs), and `reference bank (no pack)` (Sydney and Clover). `left_vanilla` and `vorbis`
  are `true`/`false` on every row.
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
  The mission bank is read line by line (D162): Arivus's, Clover's and Geralt's ids carry no
  category upstream, so each English line was read against the mission positions and the shared
  slots — `SWAT van coming in.` is `mission.swat_van`, `I found the keycard.` is
  `mission.keycard_found`, `Mind that turret gang!` is `mark.turret`, the cop incursions are
  `assault.incoming` — and the reading is the table in `tools/classify_mission_lines.py`
  (`--check` re-derives it; it is corroborated by the event ids Arivus's ids already carry, 567
  pairs with no disagreement). 555 of the 655 lines answer a position.
  Never blank (D161): a row with no category upstream — the 99 mission-bank lines that name
  nothing (`Yeah, yeah.`, `For Ireland!`), Arivus's 8 ambiguous `regular_vox` IDs, Sydney's 100
  unmapped labels — carries `unclassified`, the vocabulary's own token for "upstream gives no
  category at all". `tools/fill_unclassified.py` writes it, the ledger validator and
  `tests/test_intent_vocabulary.py` refuse an empty cell, and it is never a guess at a slot.
  The builder refuses an unknown token;
  `tests/test_intent_vocabulary.py` pins it, and `voice_lines_vox/intent_audit.csv` (generated by
  `tools/audit_intents.py`) is the per-slot reading of every take against its event. A `mission.*`
  slot is *named* rather than routed — Miranda's mission ids are not in the reference sheet — so
  the audit's `event_ids` column states the vanilla event the slot stands in for (D160). It is
  complete in both directions: every slot a ledger carries is a row, and every declared token has
  one too (D163) — the nine no slot carries are Sydney's alone, and `unclassified`, each with her
  takes attached by intent and a note saying why it has no slot.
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
  (no audio, no model). On a Rust `char_rust`/Hoxton id row the mirrored take window and stats
  were dropped (2026-12-14): the Rust id row keeps its binding pointer to a BeardLib clip row.
  Hila's id rows are the per-ID take record, and Hoxton's converted stream IDs now carry their
  exact `take_index` + `source_file` + `t_start`/`t_end` directly; all shipped rows have a positive
  trim window. The per-ID take deal is deterministic round-robin in the stream manifest's
  ID order (the IDs are ordered lexically by their decimal string representation).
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

## 5. The readable voice database — `voices.csv`

[`voices.csv`](voices.csv) is one tracked table over all five ledgers: **6,494 rows, 14 columns**,
generated by `tools/build_voices_db.py` and never hand-edited (`--check` fails while the file is
stale; `tools/check_voice_lines.py` runs that check). It is a **view**, not a second source: no
builder, test or tool reads it to decide what a pack contains, and every column comes from a
ledger cell. What it buys is one row a person can read — 49 columns with fifteen blank on any
given row, in five files, is not a table you can grep for a line.

All five heisters are in it. Clover and Sydney are `reference` (no pack owns their takes); Hila,
Hoxton and Rust carry the three packs' rows.

| column | what it holds |
| --- | --- |
| `key` | the row's identity: the numeric voice-line id on an `id` row, `heister:bank:kind:category:take_index` on a `slot`/`callout` row |
| `heister` · `bank` · `kind` | `Clover`/`Hila`/`Hoxton`/`Rust`/`Sydney`; the `soundbanks/streamed/<bank>/` folder; `id` (a numeric voice-line row) or `slot`/`callout` (a take no numeric id reaches) |
| `category` · `intent` | the slot the row answers (blank where nothing upstream names one) and what the line is **for** (`tools/vo/intents.py`, D146/D147) |
| `line` | the words that play: the pack's line when the row ships (`pack_line`, else the take's own `clip_text`), the English reading when it does not |
| `en` | the English reading the row answers: the Whisper draft (`whisper_line`), else the curated reference line (`cut_line`). Never blank |
| `status` | the ledger's `state`, normalized (below) |
| `route` · `events` | `stream`/`beardlib`/`hybrid`, blank when nothing ships; the events the id reaches (`event_ids`), else the slot's (`slot_event_ids`) |
| `verdict` | the Whisper verdict on the row's take, blank when the row deals no take |
| `review` | the provenance/QA flags the ledgers state in prose, as sorted `,`-joined tags (below) |
| `source` | the one file the row's audio comes from: its take (`references/voice/<Char>/<name>.mp3`), else its extracted archive member (`<archive>.7z:<id>.english.wav`), else blank |

**`status`** is the closed normalization of the thirteen `state` values — four of them say the same
thing two ways, and the `bank` column already tells a mission bank from a regular one:

| `status` | rows | ledger `state` |
| --- | --- | --- |
| `shipped_stream` | 2,549 | `shipped (.stream)` 2,148 + `shipped (.stream, mission bank)` 401 |
| `reference` | 1,616 | `reference bank (no pack)` |
| `shipped_beardlib` | 1,044 | `shipped (BeardLib)` |
| `vanilla` | 761 | `left vanilla (unwritten)` |
| `recorded` | 253 | `recorded (stream take pool)` 186 + `recorded (id-keyed bank; the ids carry it)` 67 |
| `mapped_no_take` | 229 | `mapped, no take (vanilla audio)` |
| `shipped_hybrid` | 27 | `fallback (Vorbis hybrid; no ADPCM .stream)` |
| `event_less` | 12 | `event-less (unshipped)` |
| `recorded_unshipped` | 3 | `recorded (no event, unshipped)` |

**`review`** is the terse summary: 23 space-free tags, sorted, `,`-joined, each one reading a
phrase or a state the ledger itself states — never a judgement this table invents. 3,129 rows carry
at least one (2,664 one, 441 two, 20 three, 4 four); 3,365 carry none, which is the normal case.

| tag | rows | what it reads |
| --- | --- | --- |
| `source_conflict` | 983 | `notes` cite a `references/voice/<Char>` take the row's `takes_note` does not — Rust's barks keep both the Mira rationale and Geralt's take |
| `events_never_fire` | 722 | `notes`: `never fire` — the events the id links never fire it |
| `mission_not_built` | 499 | a `robbers_mission_gen` id the pack leaves vanilla (Hoxton 273, Rust 226) |
| `id_absent` | 345 | `notes`: `id absent` — the id is in no extracted bank |
| `no_take` | 331 | `notes`: `no Arivus take` (249) / `no recorded take` (82) |
| `ear_check` | 198 | `whisper_note` `review by ear`, or `notes` `check by ear` / `needs ear review` |
| `short_clip_asr` | 149 | `whisper_note`: `sub-second` — a machine transcript of a very short clip |
| `slot_redirect` | 147 | `notes`: `BeardLib slot redirect` |
| `ear_verified` | 102 | `notes` `ear-verified`, or `whisper_note` `ear-confirmed` |
| `no_numeric_id` | 31 | `notes`: `no numeric id` — a take no id reaches |
| `take_reused` | 25 | `takes_note`: `reused` — the take is another slot's take |
| `classified_by_vanilla_line` | 25 | `notes`: `classified by vanilla line` |
| `no_event` | 19 | `notes`: `no drop-weapon event` (17) / `no sheet event maps` (2) |
| `ambiguous` | 9 | `notes`: `ambiguous` |
| `left_vanilla_intentional` | 9 | `notes`: `intentionally left vanilla` |
| `not_in_docx` | 9 | `notes`: `not in the .docx` (Sydney) |
| `heard_in_game` | 4 | `notes`: `line heard` — the owner heard the id in game |
| `owner_mapping` | 4 | `notes`: `owner mapping` |
| `bonnie_bodhi` | 4 | both readings of a called teammate (Bonnie vs Bodhi, Sydney) |
| `sheet_needs_review` | 3 | `notes`: `sheet_needs_review:` |
| `sheet_id_fix` | 2 | a non-blank `sheet_id` — the sheet's id was mistyped and corrected |
| `sheet_summary_only` | 1 | `notes`: `sheet is only a` (Clover `87311280`) |
| `docx_mislabeled` | 1 | `notes`: `docx mislabeled` (Sydney `74746923`) |

Rows are ordered heister (`Clover`, `Hila`, `Hoxton`, `Rust`, `Sydney`), then bank, then kind
(`id`, `slot`, `callout`), then the numeric id — Hoxton's ledger is not sorted by id, this is — or
the slot and take index. Regenerate with `python3 tools/build_voices_db.py`; the file is UTF-8, LF,
no BOM, like every other table here.
