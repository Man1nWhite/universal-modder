# sheets

Normalized community voice-line sheets (`id,who,what,note,needs_review`, `needs_review` is `true`/`false`), built from
`references/sheets/` by `tools/import_voiceline_sheet.py` (`make -sC tools/pd2-las voices_sheets
SHEET="references/sheets/<file>.csv" TAB=<tab> [WANT=Rust] [LEADS=1]`). Passing `--who` or
`--keys` writes `<tab>_<who>.csv` / `<tab>_keys.csv` leads on demand without tracking derived copies.

**A sheet names its own bank.** `regular_vox` is the shared bank the original crew streams from, so
its ids say nothing about a dedicated `char_<module>` bank — importing it does **not** fill
[`../../packs/rust_geralt/char_rust_ids.csv`](../../packs/rust_geralt/char_rust_ids.csv), which was filled by transcribing the reference bank (`tools/map_char_rust_slots.py`, D76 as amended). A `_keys.csv` row is a word-overlap *lead* only; nothing in `dist/` is built from leads (D77).

The unmodified upstream exports remain tracked in [`../../../references/sheets/`](../../../references/README.md) (D81); the tables below are pruned on import to the **5 active heisters** (`--heisters Hoxton,Hila,Rust,Sydney,Clover`, plus `--keep-unnamed-ids voice_lines_vox/shared/reference_audio_inventory.csv` for `robbers_mission_gen`), so every file below is byte-reproducible offline (`tests/test_voiceline_sheet_import.py`).

| File | Rows | Upstream export | What it is |
| --- | --- | --- | --- |
| `regular_vox.csv` | 2,927 | 20,404 (`20,343` declared) | Pruned shared bank: `Hoxton` (`1,550`) + `Clover` (`1,377`), `3` `needs_review=true`. |
| `robbers_mission_gen.csv` | 897 | 5,499 (`4,220` declared) | Pruned objective-callout bank: named rows for Hoxton (`148`), Clover (`96`), Sydney (`81`), Rust (`67`), Hila (`64`), plus `441` blank-`who` rows whose ID appears in Rust/Sydney/Hila primary reference archives (`4` `needs_review=true`). |
| `char_sydney.csv` | 1,037 | 1,037 (`100%` complete) | Sydney's dedicated bank, complete (`0` `needs_review=true`). `Type` lands in `note`; `Sub-Type`/extra `Notes` remain in the export. |

## Source coverage & `gid` rule

All four community tabs (`1c3uXGyH5wRb7J1BH…NCv4` `gid=0` for Hila's `regular_vox`, plus the three tabs of `196bzO0M-VAmtjd7V…ZvA` above) are held in full (D81). Tabs are selected by **`gid`**, never `&sheet=<name>` (which falls back to tab 1).

- **Stale status blocks:** `regular_vox` (`20,404` vs `20,343`) and `robbers_mission_gen` (`5,499` vs `4,220`) grew after their status blocks were written; `--require-full` checks both counts.
- **Hila's bank (`887` ids):** normalized directly in [`../cuts.csv`](../cuts.csv) (with `sheet_id` preserving the 2 duplicated IDs corrected in D132).
- **`char_rust`:** neither sheet has a `char_rust` tab (`&gid=` returns tab 1 of `regular_vox`), so the community sheets never held that bank — it could only be filled by transcribing the reference archive, which [`../../packs/rust_geralt/char_rust_ids.csv`](../../packs/rust_geralt/char_rust_ids.csv) now is (`1,085` rows across `75` of the `85` slots, D76 as amended).
- **On-demand workflow for new tabs:** save the sheet CSV into `references/sheets/` and run `make -sC tools/pd2-las voices_sheets SHEET="references/sheets/<file>.csv" TAB=<tab>`.

`tests/fixtures/regular_vox_head.csv` pins the first 25 data rows (status preamble included) for parser tests.
