# sheets

Normalized community voice-line sheets (`id,who,what,note,needs_review`, `needs_review` is `true`/`false`), built from
`references/sheets/` by `tools/import_voiceline_sheet.py` (`make -sC tools/pd2-las voices_sheets
SHEET="references/sheets/<file>.csv" TAB=<tab> [WANT=Rust] [LEADS=1]`). Passing `--who` or
`--keys` writes `<tab>_<who>.csv` / `<tab>_keys.csv` leads on demand without tracking derived copies.

**A sheet names its own bank.** `regular_vox` is the shared bank the original crew streams from, so
its ids say nothing about a dedicated `char_<module>` bank — importing it does **not** fill
[`../../packs/rust_geralt/char_rust_ids.csv`](../../packs/rust_geralt/char_rust_ids.csv) (D76). A `_keys.csv` row is a word-overlap *lead* only; nothing in `dist/` is built from leads (D77).

The unmodified exports are tracked in [`../../../references/sheets/`](../../../references/README.md) (D81), so every file below is byte-reproducible offline (`tests/test_voiceline_sheet_import.py`).

| File | Rows | Declared | What it is |
| --- | --- | --- | --- |
| `regular_vox.csv` | 20,404 | 20,343 (`20,293` complete / `50` partial / `32` `(?)`) | Full shared bank (`20,403` distinct ids; duplicate `1052460785` kept, `29` `needs_review=true`). 22 speakers (`Cop (static)` 3,159, `Cop` 2,291, `Chains` 1,911). |
| `robbers_mission_gen.csv` | 5,499 | 4,220 (`1,720` complete / `93` partial / `2,407` incomplete / `14` `(?)`) | Objective-callout bank: `1,811` rows carry a `who` (`1,722` with text); `3,686` carry neither. Names Rust lines by id (`3115131`), which are **not** `char_rust` ids (D78). |
| `char_sydney.csv` | 1,037 | 1,037 (`100%` complete) | Sydney's dedicated bank, complete (`0` `needs_review=true`). `Type` lands in `note`; `Sub-Type`/extra `Notes` remain in the export. |

## Source coverage & `gid` rule

All four community tabs (`1c3uXGyH5wRb7J1BH…NCv4` `gid=0` for Hila's `regular_vox`, plus the three tabs of `196bzO0M-VAmtjd7V…ZvA` above) are held in full (D81). Tabs are selected by **`gid`**, never `&sheet=<name>` (which falls back to tab 1).

- **Stale status blocks:** `regular_vox` (`20,404` vs `20,343`) and `robbers_mission_gen` (`5,499` vs `4,220`) grew after their status blocks were written; `--require-full` checks both counts.
- **Hila's bank (`887` ids):** normalized directly in [`../cuts.csv`](../cuts.csv) (with `sheet_id` preserving the 2 duplicated IDs corrected in D132).
- **`char_rust`:** neither sheet has a `char_rust` tab (`&gid=` returns tab 1 of `regular_vox`), leaving the D76 dedicated-bank map empty.
- **On-demand workflow for new tabs:** save the sheet CSV into `references/sheets/` and run `make -sC tools/pd2-las voices_sheets SHEET="references/sheets/<file>.csv" TAB=<tab>`.

`tests/fixtures/regular_vox_head.csv` pins the first 25 data rows (status preamble included) for parser tests.
