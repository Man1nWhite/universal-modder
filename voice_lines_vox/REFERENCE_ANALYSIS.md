# Primary voice references and working-data analysis

The supplied Rust, Sydney, Hila, Hoxton and Clover archives in `references/voice/` are the
source of truth for their **supplied reference audio** (active heister scope: **Hoxton, Hila,
Rust, Sydney, and Clover**; `Houston.7z.001`, `Tokoyami Hila.7z`, `Bodhi Voicelines.zip`, and
duplicate root Rust archive copies were pruned on 2026-12-04). Preserve split parts as a set.
The newly moved `references/voice/Hoxton.7z.001` (472 WAV members) and existing
`references/voice/Clover.7z.001` (306 WAV members) passed archive-integrity testing and were
Whisper-small transcribed on 2026-12-05. Their archive folders do not establish a game bank path.
When an older sheet, replacement pack or machine transcript conflicts with a recording, verify the
recording and correct the derived annotation; do not silently overwrite evidence. The archives do
not by themselves establish what an audio clip says, whether it is unmodified vanilla, the runtime
bank path, an event mapping, or which replacement clip should be used. Use `(archive, folder, id)`
as the inventory key; numeric IDs alone are not globally unique.

## Inventory and comparison

`shared/reference_audio_inventory.csv` lists all five archive sets (**4,492** WAV members),
including member paths and uncompressed sizes. Rebuild with
`python tools/inventory_voice_references.py` (requires `py7zr`). All members are named
`<numeric id>.english.wav`. The five archive sets passed `py7zr testzip()`; all 778 new WAVs
also decoded during transcription. Neither an integrity test nor Whisper replaces human
listening. Counts below are distinct IDs within each listed folder.

| Reference | Archive folders and files | Comparison with current working data |
|---|---|---|
| Rust, 3 parts | `char_rust` 1,085; `robbers_mission_gen` 230 | All 1,085 `char_rust` IDs now populate `shared/char_rust_dedicated.csv` and `vo_master/char_rust.csv` (replacing the legacy 1,046 Marine VO list). All 230 mission IDs are tracked in `vo_master/robbers_mission_gen.csv` (`224` in the kept community slice; `6` archive-only/cross-labeled). |
| Sydney, 3 parts | `char_sydney` 1,078; `robbers_mission_gen` 232 | All 1,078 IDs match `vo_master/char_sydney.csv`; the normalized community sheet has 1,037 of them. All 232 mission IDs are tracked in `vo_master/robbers_mission_gen.csv` (`231` in the kept community slice). |
| Hila, 2 parts | `char_hila` 887; `robbers_mission_gen` 202 | All 887 IDs match `shared/cuts.csv`; all 202 mission IDs are tracked in `vo_master/robbers_mission_gen.csv` (`196` in the kept community slice). Archive folder `char_hila` differs from the existing pack's `regular_vox` output path: ID equality does not settle the runtime routing. |
| Hoxton, `.001` | `Hoxton` 472 | All 472 archive IDs have Whisper drafts in `shared/transcripts.csv` and `vo_master/hoxton_clover.csv`; 148 overlap with Hoxton community mission labels; 0 overlap with the Hoxton community `regular_vox` slice. No runtime bank inferred. |
| Clover, `.001` | `Clover` 306 | All 306 archive IDs have Whisper drafts in `shared/transcripts.csv` and `vo_master/hoxton_clover.csv`; 96 overlap with Clover community mission labels; 0 overlap with the Clover community `regular_vox` slice. No runtime bank inferred. |

The split 7z headers were read after concatenating parts in numerical order. A SHA-256 identity
record of each supplied part follows (hashes are of the compressed parts, not the WAVs):

```text
Rust .001    d9cd817cc6286269bf3eeed17c5c2b67d6b6913736dc5b11231317d96ec630a3
Rust .002    1293f396522811f90373f9a24241240f9790e93ed170ed984b408901dc7bce99
Rust .003    39db8a65eff1a0a3744f7800dc04c72b4ce0a182e2dc9bb94d623e6cc4e5a248
Sydney .001  6635d51058195d95114de29db1573613c12e1098638b27ac4ba5834d2893989b
Sydney .002  c10100a687b12dd349e7c317518f3541e2c1683a2f0c011ce981abacc6050fd0
Sydney .003  2691d18677246e441fe84ba33a0904d594c57c6a89129ae13c78027002a2020a
Hila .001    6c0c4c35ab8e72645c36897c2d409427fd5b7871a3813144984501a11a6084fa
Hila .002    6bee99517bce2801496e89acfca5d896dd4711aabdde312473aff0a71cb347c5
Hoxton .001  58c503cc2d4be238862a7c8beb33ea06cb61b05570dad9885abccab60e1d9db6
Clover .001  30d5950c046e94e50af56c3e24fc1ae8e6344371c8d46f01c580d38f8ed68a1a
```

## Precedence & working-data boundary

The file-by-file inventory and row counts live in [`README.md`](README.md) and [`vo_master/coverage.csv`](vo_master/coverage.csv). What matters when reading those tables against the five reference archives above:

- **Primary audio wins over annotations, not over build routing:** `shared/sheets/` (community exports), `shared/cuts.csv` / `shared/slots.csv` (Hila pack routing), `packs/hila_miranda/` and `packs/rust_geralt/` (pack takes and semantic slot maps), and `vo_master.xlsx` (`vo_master/*.csv`) are subordinate to the supplied reference WAVs when verifying what a vanilla clip says, which IDs exist in an archive, or how long a clip runs.
- **Machine transcripts are drafts:** all `4,492` reference WAVs (`tools/transcribe_rust_whisper.py`) and the Mira MP3 batches are Whisper-small transcribed in `shared/transcripts.csv` and joined into `vo_master.xlsx` (including [`vo_master/hoxton_clover.csv`](vo_master/hoxton_clover.csv)). Uncertain or short clips still require ear-verification before treating a transcript as ground truth.
- **Archive folders do not prove runtime bank paths:** Hila's archive uses `char_hila` while the working `.stream` pack writes `regular_vox` + `robbers_mission_gen`; Hoxton and Clover sit in `Hoxton/` and `Clover/`; Rust's `1,085` `char_rust` IDs are mapped in `packs/rust_geralt/char_rust_ids.csv`, but runtime bank/event confirmation remains pending in-game verification (D71, D76).

## Remaining open verification (in-game / human ear)

Extraction integrity (`py7zr testzip()`), local Whisper-small transcription, `char_rust` semantic slot mapping, and `vo_master.xlsx` integration are complete. What still requires human listening or the running game:

1. **Ear-verify flagged/short clips** (such as `review_reason` rows in `vo_master/hoxton_clover.csv`, `PARTIAL` ASR rows in `takes.csv` / `mission_takes.csv`, and low-overlap sheet rows) before treating machine text as verified wording.
2. **Confirm runtime bank paths and event mappings in PAYDAY 2** before changing builders — specifically Rust's `char_rust` vs `regular_vox` bark question (`O1` in [`../docs/pd2-las/in-game-checklist.md`](../docs/pd2-las/in-game-checklist.md)) and Hila's `char_hila` archive folder vs `regular_vox` install route.
