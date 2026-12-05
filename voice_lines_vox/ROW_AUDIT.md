# Row audit (2026-12-04)

## Scope and result

A structural pass read all **23,873 data rows in 24 CSV files** (pruned from 67,243 rows across 25
CSVs to scope VO data strictly to **Hoxton, Hila, Rust, Sydney, and Clover**, plus all **3,714**
primary Rust/Hila/Sydney Whisper-small transcripts and **1,085** `char_rust` → `slots.csv`
mappings), including the 3,714-row primary reference inventory. Every row parsed with the expected
number of columns. This number includes mirrors and generated rows; it is not a count of unique
voice lines. Run `python tools/audit_voice_rows.py` to reproduce the CSV shape and workbook
comparison (requires `openpyxl`). A passing result is **not** proof that any line's text, meaning,
ID, speaker, audio or game event is correct.

The 14 workbook sheets were also compared cell-by-cell, including headers and empty cells, to their
corresponding CSV files: zero differing rows. The `transcripts` and `miranda_transcripts` sheets
were compared with their source CSVs under `shared/` and `packs/`; the other 12 were compared to
`vo_master/*.csv`. This only establishes that these copies agree. The generator's `--check` also
reports that its CSV outputs are current. `tests/test_vo_schema.py` passes all schema, relationship,
and consistency checks; it does not establish semantic accuracy.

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
    0 empty rows, 0 prompt-bleed rows; note no Clover audio archive exists in the repository) via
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

## Audio integrity and outstanding verification

`py7zr` `testzip()` returned no bad member for each of the three kept concatenated reference
archives, and all 3,714 extracted WAVs decoded cleanly as 16-bit mono PCM during Whisper-small
transcription. Direct word-overlap against existing text labels reached **97.4%** on `char_hila`
(839 high / 25 partial / 23 low out of 887), **91.7%** on `char_sydney` (925 high / 64 partial /
89 low out of 1,078), and **94.7%** on labeled `robbers_mission_gen` Sydney rows (195 high / 20
partial / 12 low out of 227), while filling in **308** previously blank mission lines (`163` Rust,
`140` Hila, `5` Sydney) and all **1,085** `char_rust` lines.

**Human listening verification and in-game bank/event confirmation are still pending.** Whisper
small is an automated ASR pass (short accented lines and Aussie slang can produce homophones), no
Clover audio exists in the repo, and game bank paths / event mappings still require in-game
verification before changing installed packs.
