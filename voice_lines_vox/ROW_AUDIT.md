# Row audit (2026-12-04)

## Scope and result

The 2026-12-04 pass below predates the Hoxton/Clover transcription and the `Mira 2026.12.05.7z.001`
update (D135). Current state after D135: **26,293 data rows in 25 CSV files**, a **15-tab**
workbook, **4,492** indexed WAVs and **4,629** transcript rows (`4,492` reference WAVs + `46`
`Mira 2026.12.05.7z.001` Whisper-small rows + `91` legacy pack-take drafts), with `122` Miranda/Hila
takes across all `80` slots (`846` `.stream` files). See the dated passes below; the older counts are
historical.

A structural pass read all **23,873 data rows in 24 CSV files** (pruned from 67,243 rows across 25
CSVs to scope VO data strictly to **Hoxton, Hila, Rust, Sydney, and Clover**, plus all **3,714**
primary Rust/Hila/Sydney Whisper-small transcripts and **1,085** `char_rust` → `slots.csv`
mappings), including the 3,714-row primary reference inventory. Every row parsed with the expected
number of columns. This number includes mirrors and generated rows; it is not a count of unique
voice lines. Run `python tools/audit_voice_rows.py` to reproduce the CSV shape and workbook
comparison (requires `openpyxl`). A passing result is **not** proof that any line's text, meaning,
ID, speaker, audio or game event is correct.

### Follow-up structural check (2026-12-05)

Re-ran `python tools/audit_voice_rows.py` after placing the supplied Hoxton archive in
`references/voice/`. For every CSV, checked the first 20 data records (or all records if fewer)
with strict CSV parsing and column-width comparison; the script also checked **all** rows in
all 24 CSVs and compared all 14 workbook tabs to their source CSVs. **No wrong-width rows or
workbook differences** were found. 23 CSVs contain at least 20 data records. The exception is
generated `vo_master/packs.csv`, which contains only **4** pack records; all 4 were checked.
No rows were added to manufacture a 20-row minimum. This is a structural check, not a listening
or semantic verification of the VO content. The newly supplied `Hoxton.7z.001` is not yet in
the generated inventory, transcripts, or workbook. A follow-up comparison exposed a documentation
error overlooked by that check: `references/voice/Clover.7z.001` **does** exist (306 WAV members),
although this file, the VO README, the reference analysis, and generated workbook text had claimed
no Clover archive existed. Corrected the prose and workbook generator, then regenerated the workbook
and its CSV mirrors. Both Clover and Hoxton have **zero entries** in the current
three-archive inventory; this is a coverage gap, not a CSV shape error. The newly supplied audio
has not been listened to or reconciled with the community sheets.

The 14 workbook sheets were also compared cell-by-cell, including headers and empty cells, to their
corresponding CSV files: zero differing rows. The `transcripts` and `miranda_transcripts` sheets
were compared with their source CSVs under `shared/` and `packs/`; the other 12 were compared to
`vo_master/*.csv`. This only establishes that these copies agree. The generator's `--check` also
reports that its CSV outputs are current. `tests/test_vo_schema.py` passes all schema, relationship,
and consistency checks; it does not establish semantic accuracy.

### Hoxton and Clover Whisper pass (2026-12-05)

Fetched the pinned Whisper-small CTranslate2 int8 model using
`python tools/verify_vo_whisper.py --fetch-model build/whisper-small-ct2` (SHA-256 checked),
then ran `tools/transcribe_rust_whisper.py --character Hoxton --character Clover`. Both 7z
archives passed `py7zr testzip()`; every extracted WAV decoded as 16-bit mono PCM. Inventory
and transcript keys are `(archive, archive_folder, numeric id)`; **472/472** Hoxton and
**306/306** Clover WAVs have a Whisper draft (zero empty), in
[`shared/transcripts.csv`](shared/transcripts.csv) and the filtered
[`vo_master/hoxton_clover.csv`](vo_master/hoxton_clover.csv) workbook tab. The `.csv`
adds the original member path, duration, engine, confidence/mode note, and any matching
community mission text without overwriting it. The two archives overlap **148** Hoxton and
**96** Clover community mission labels (no overlap with the community `regular_vox` slice);
word-overlap scores are Hoxton 120 high / 13 partial / 15 low, Clover 82 high / 8 partial /
6 low. These raw lexical comparisons are **not** ear-verified correctness: punctuation,
contractions and short words produce low scores even for plausible lines. Under the owner's
subsequent sheet-precedence decision below, low overlap does not itself require an ear-check. The `Hoxton` and
`Clover` archive folders are **not** confirmed in-game bank paths. No installed pack changed.

Re-ran the CSV-shape/workbook parity audit on all 25 CSVs / 15 tabs (zero wrong-width rows,
zero differing workbook rows), plus the generator's `--check` and `tests/test_vo_schema.py`.
Human listening remains needed for short/uncertain lines and any label disagreements.

**Owner ear verification (2026-12-05):** the owner listened to Hoxton `52105353` and
`58117371` and confirmed the community mission sheet over Whisper. The `hoxton_clover`
workbook tab and CSV show the sheet lines as `preferred_text` (`"Wipe the twats out"` and
`"Open up you twat"`) with owner ear-verification provenance. The raw Whisper drafts
(`"White, the twat's out!"` and `"Open up your SWAT!"`) remain unchanged in
`shared/transcripts.csv` and in the same workbook rows for comparison. The lexical mismatch
remains visible, but these two are no longer flagged as unresolved for ear-check.

**Owner sheet-precedence decision (2026-12-05):** trust the community mission sheet for
all **243** matching Hoxton/Clover IDs whose text is a line, even when Whisper disagrees
(e.g. Hoxton `881241`, `2424515`). The exception is Clover `87311280`: its sheet cell
`"FWB heat speech"` is a category-style summary, not a spoken transcript. Use the full
19.6-second Whisper draft as `preferred_text` there, flagged for ear review. The two
explicitly owner-ear-verified Hoxton IDs above retain their stronger provenance; the
other **241** sheet choices are owner-directed, **not** individually ear-verified. For the
**534** IDs without community mission text, `preferred_text` remains an unverified Whisper
draft. The raw draft, sheet cell and lexical match stay visible in every row. Only the
**24** sub-second clips without a sheet line and the one heat speech are flagged for
further review (**25** rows total); absence of a flag does not imply audio verification.

### Discrepancy fixes & 5-heister prune (2026-12-04)

- **`shared/cuts.csv`:** recomputed `words` (55 stale rows across 8 slots) and
  `overlap_with_original` (295 stale rows) from `cut_line` and `hila_speech`.
- **`packs/hila_miranda/source_transcripts.csv`:** fixed 6 Mass Effect Whisper proper-noun slips
  (`Geff`/`gath`/`Gath` → `geth`, `Sheppard` → `Shepard`, `arenas` → `R&R`) and synced `changed`.
- **5-heister prune (Hoxton, Hila, Rust, Sydney, Clover):**
  - Removed `references/voice/Tokoyami Hila.7z`, `references/voice/Houston.7z.001`,
    `references/sheets/Bodhi Voicelines.zip`, `voice_lines_vox/vo_master/bodhi.csv` (and the
    `bodhi` workbook tab), and duplicate root copies of `Rust-20261204T164847Z-1-001.7z.{001,003}`.
  - Updated `shared/reference_audio_inventory.csv` to 3,714 members (Rust 1,315, Sydney 1,310, Hila 1,089).
  - Replaced legacy 1,046 Marine IDs in `shared/char_rust_dedicated.csv` with the 1,085 primary Rust `char_rust` stream IDs from `Rust-20261204T164847Z-1-001.7z.*`.
  - Pruned `shared/transcripts.csv` from 2,450 to 91 pack-take rows (Lawson 36, Geralt 36, Arivus 19), dropping legacy Tokoyami and Marine Pocketsphinx drafts.
  - Pruned `shared/sheets/regular_vox.csv` (2,927 Hoxton/Clover rows) and `shared/sheets/robbers_mission_gen.csv` (897 rows for the 5 kept heisters + primary-archive mission IDs) via `tools/import_voiceline_sheet.py --heisters Hoxton,Hila,Rust,Sydney,Clover`, keeping raw upstream exports in `references/sheets/` intact.
- **`tools/build_vo_master.py` + regenerated `vo_master.xlsx` / `vo_master/*.csv`:**
  - Normalized internal newlines in Sydney `.docx` table cells (0 embedded `\n` in `vo_master/char_sydney.csv`).
  - Forward-filled merged headers in `tab_callouts()` (0 blank `category` cells in `vo_master/heister_callouts.csv`; `v54` now distinguishes `General Callouts` vs `Drills and Misc`).
  - Synced `vo_master/slots.csv` `hila_category` to `shared/slots.csv` (6 slot labels) and formatted multi-take `geralt_take` cells with `(+N takes)` parity.
  - Joined the 3 primary reference archives directly into `char_rust` (1,085 rows) and `robbers_mission_gen` (`in_ref_hila`, `in_ref_rust`, `in_ref_sydney`), and dynamically computed all counts in `sources.csv`, `coverage.csv`, and `readme.csv`.

- **Primary archive Whisper-small transcription & `char_rust` slot mapping (2026-12-04):**
  - Transcribed all **3,714** primary reference WAVs (`Rust` 1,315, `Hila` 1,089, `Sydney` 1,310;
    0 empty rows, 0 prompt-bleed rows; the present Clover archive was not included) via
    `tools/transcribe_rust_whisper.py` into `shared/transcripts.csv` (`3,805` total rows).
  - Mapped all **1,085** `char_rust` IDs across **75 / 80** `shared/slots.csv` slots via
    `tools/map_char_rust_slots.py` → `packs/rust_geralt/char_rust_ids.csv` (`910` semantic + `175`
    audited manual overrides), and joined all transcripts + slot mappings into `vo_master.xlsx` and
    `vo_master/*.csv` (`char_rust`, `slots`, `regular_vox`, `char_sydney`, `robbers_mission_gen`).
  - **Primary-audio discrepancy fixes:** patched Sydney `.docx` errata on `char_sydney` `74746923`
    (restored verified CSV text `"We got a jammed drill on our hands."` / `Timer` where `.docx`
    had mistakenly pasted `75103998`'s line) in `tools/build_vo_master.py`, and applied audited
    upstream errata in `tools/import_voiceline_sheet.py` (`robbers_mission_gen` `43552547`
    `Clover` → `Sydney`, `75542569` `Syndey` → `Sydney`, `23566089` `"Damn!"` → `"Done!"`,
    `110539869` Aussie spoonerism `"No wuckin' furries, here it is!"`, `needs_review=true` on
    archive-absent Hila IDs `39508356`/`48755212`, and ear-check note on `260762900`).
- **31-file 30-row audit & metadata/doc consistency pass (2026-12-05):**
  - Audited all 31 files under `voice_lines_vox/` (every CSV checked >=30 rows, except `<30`-row
    mirrors `vo_master/packs.csv` [4], `vo_master/format.csv` [27], `vo_master/install.csv` [29],
    and `shared/sheets/README.md` [29 lines]). Zero encoding, quoting, width, formula-prefix, or
    workbook-mirror defects.
  - Synced stale docs/counts: `README.md` (`20` `kept` + `60` `replaced_tts`; `36` LAWSON + `44`
    Mira 2026.12.05 + `42` ME2 OGG takes), `docs/pd2-las/DECISIONS.md` (D135 `20`/`60`),
    `REFERENCE_ANALYSIS.md` (`4,629` rows incl. 46 `Mira 2026.12.05.7z.001` Whisper-small rows),
    and `shared/sheets/README.md` (`Clover 96`, `Sydney 81`, `4 needs_review=true`).
  - Fixed `tools/build_vo_master.py`: dynamically computed `LAWSON` (`36`) and `Mira 2026.12.05`
    (`44`) shipped counts on `SOURCES`; corrected +2-byte hex offsets in `format` `mono_layout`
    (`0024` `cbSize`, `0026` Wwise tail, `002c` `JUNK`, `0038` `data`, `0040` audio); updated
    `format` `bank_folders` (`char_rust_ids.csv` maps 1,085 IDs); changed `install` `arivus_pack`
    `"Hog:"` → `"Caveat:"`; clarified `coverage` `robbers_mission_gen` blank-community-text and
    `needs_review` (`4` sheet vs `162` workbook tab) notes; fixed `_take_cell` singular `(+1 take)`.
  - Fixed relational CSV metadata: restored `/voice/` in 91 stale archive paths (`31`
    `packs/hila_miranda/takes.csv`, `31` `shared/slots.csv`, `29` `packs/rust_geralt/takes.csv`),
    updated 12 stale pool-size notes in `packs/hila_miranda/takes.csv` and 3 active `<random>`
    alternate-take notes in `packs/rust_geralt/takes.csv`, corrected `Watch the civillians` →
    `Watch the civilians` in `shared/{slots,cuts}.csv`, aligned `inspire.get_up` `intent` on IDs
    `360192217`/`360212887` (`inspire` → `inspire_revive`), updated 6 `move.generic` `left_vanilla`
    `vanilla_reason` strings to single-take `"Follow me!"`, synced `mark.camera` (`Camera.`) and
    `tech.comp` (`Computer jammed.`) `cut_line` (recomputing `words` and `overlap_with_original`),
    and fixed 8 Mass Effect 2 proper-noun casing/ASR slips in `packs/hila_miranda/source_transcripts.csv`
    (`Collector` ×4, `Reaper` ×2, `EDI`, `Tali`; `changed` count `102` → `109`).
  - Intentionally left unmodified pending ear verification or upstream provenance: unverified OGG
    `cspcr2_bridge_trap_d_S_INT.024.ogg` (`"the command is right"`), and verbatim upstream typos
    in `vo_master/heister_callouts.csv` (`Sheild`, `Tazer`, `Gyro`, duplicate `v54`). All 4 batch-1
    `LAWSON` Whisper homophone `clip_text` values (`kill.cloaker`, `kill.dozer`, `mark.dozer`,
    `mark.cloaker`) were ear-verified fine by the owner on 2026-12-05 and updated to `"Cloaker
    neutralized!"`, `"Dozer neutralized!"`, `"Dozer spotted!"`, and `"It's Cloaker!"` (`PARTIAL`
    verdicts; `111 MATCH`, `11 PARTIAL`).
  - **Hybrid BeardLib `<Sounds prefix="rb21">` fallback for Wwise Vorbis slots (2026-12-05):**
    added config-driven hybrid fallback fields (`beardlib_vorbis_prefix`, `beardlib_sound_prefix`,
    `beardlib_skip_events`) to `StreamMod` (`tools/vo/{config,stream,hila}.py`), packing 7
    deterministic mono 44.1 kHz Ogg Vorbis takes (`voicelines/mira_*.ogg`), `hooks/beardlib_sound_fix.lua`
    (reusing the idempotent D99 fix), and 12 `<redirect prefix="rb21"/>` entries in `main.xml`
    (`s32x_sin` excluded so `"Tie them up!"` does not fire on last cable tie) for the 7 slots
    carrying all 27 Wwise Vorbis IDs. Plain SuperBLT users without BeardLib still get all 849
    `.stream` files.
  - **Semantic ID reroutes & Mira MP3 take reuses (2026-12-05):** rerouted **34** misrouted Hila IDs
    in `shared/cuts.csv` to exact-match existing slots (rescuing **3** `left_vanilla` IDs: `180206718`
    → `inspire.faster`, `257706439`/`378357184` → `move.hold`; fixing `159825962` → `civ.killthreat`,
    `195239764` → `civ.talk`, `105461661` → `civ.nophone`, `647014110` → `cop.cuffs`, `900495465` →
    `hurt.medic`, `488475479` → `nade.smoke`, Vorbis `611761996` → `assault.retreat`; moving 10 tech
    IDs to `tech.drill_jam`/`tech.comp`/`tech.fix`, 6 last-down revives to `revive.critical`, 3
    impatience lines to `curse.slow`, `750434665` CCTV to `mark.camera`, 2 `"This is it"` lines to
    `spot.place`, and 2 `"Upstairs."` lines to `move.up`). Reused existing verified Mira MP3 takes
    on **4** slots (`move.follow` ← `Mira-move.generic.mp3`, `inspire.move` ← `Mira-inspire.run.mp3`,
    `downed.want_fight` ← `Mira-downed.need_help.mp3`, `mark.generic` ← `mark.camera` 2-take pool).
    Net effect: `left_vanilla` `14` → `11`, shipped streams `846` → **`849`**, Mira MP3 coverage
    `528` → **`563`** IDs (`63` `replaced_tts` / `17` `kept` slots), ME2 OGG `318` → **`286`** IDs
    (`39` OGG take rows).
  - **Batch-3 `Mira 20261205 2.7z` wiring & `robbers_mission_gen` bank (2026-12-05, D138):**
    merged `origin/main` (`6d91516`) and wired all **112/112** mono 44.1 kHz MP3s (`75` `regular_vox`
    + `37` `robbers_mission_gen`, `0` edge warnings `>= -45 dBFS` outside trim). Eliminated all `39`
    remaining ME2 OGG cuts (`Голос Лоусон.7z` now provenance-only) and all `11` `regular_vox`
    `left_vanilla` IDs (`85/85` `replaced_tts` slots, `156` pure Mira MP3 takes across `41` pools,
    `860` `.stream` + `27` Vorbis hybrid; decoded ADPCM Whisper small: `144 MATCH`, `12 PARTIAL`).
    Added multi-bank `robbers_mission_gen` output (`packs/hila_miranda/mission_cuts.csv`, `202` rows;
    `mission_takes.csv`, `39` MP3 takes across `19` `mission.*` slots + `8` reused `regular_vox`
    slots): **`146`** `.stream` written (`34 MATCH`, `5 PARTIAL`), **`56`** left vanilla across `22`
    pending groups. Total shipped ZIP: **`1,006` `.stream` + `7` `.ogg`** (`26,020,986` B,
    `59932b68e388…`). Note: Hila's `robbers_mission_gen` reference archive stores decoded `44100 Hz`
    PCM WAVs without raw Wwise codec headers, so unflagged Vorbis IDs inside the `146` mission
    `.stream`s cannot be ruled out offline.

## Audio integrity and outstanding verification

`py7zr` `testzip()` returned no bad member for each of the three kept concatenated reference
archives, and all 3,714 extracted WAVs decoded cleanly as 16-bit mono PCM during Whisper-small
transcription. Direct word-overlap against existing text labels reached **97.4%** on `char_hila`
(839 high / 25 partial / 23 low out of 887), **91.8%** on `char_sydney` (926 high / 64 partial /
88 low out of 1,078), and **94.7%** on labeled `robbers_mission_gen` Sydney rows (195 high / 20
partial / 12 low out of 227), while filling in **308** previously blank mission lines (`163` Rust,
`140` Hila, `5` Sydney) and all **1,085** `char_rust` lines.

**Human listening verification and in-game bank/event confirmation are still pending.** Whisper
small is an automated ASR pass (short accented lines and Aussie slang can produce homophones),
Hoxton and Clover audio is now indexed and machine-transcribed but remains unverified by ear;
game bank paths / event mappings still require in-game verification before changing installed packs.
