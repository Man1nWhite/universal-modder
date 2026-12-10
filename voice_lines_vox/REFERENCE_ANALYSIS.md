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
| Rust, 3 parts | `char_rust` 1,085; `robbers_mission_gen` 230 | All 1,085 `char_rust` IDs are selected from `shared/reference_audio_inventory.csv` and joined into `vo_master/char_rust.csv` (replacing the legacy 1,046 Marine VO list). All 230 mission IDs are tracked in `vo_master/robbers_mission_gen.csv` (`224` in the kept community slice; `6` archive-only/cross-labeled). |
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

## What the rest of `voice_lines_vox` means now

- `shared/sheets/` are pruned normalized community annotations for Hoxton, Hila, Rust, Sydney, and
  Clover; their upstream exports and import commands are documented in its README. Text and speaker
  labels require checking against the primary audio.
- `shared/cuts.csv` and `shared/slots.csv` are Hila replacement routing and semantic decisions, not
  transcripts verified against the new archive. `sheet_id`, intentional vanilla exclusions, and
  Vorbis flags describe earlier evidence and pack-specific decisions.
- `shared/reference_audio_inventory.csv` is the canonical index of the primary Rust `char_rust`
  stream IDs from `Rust-20261204T164847Z-1-001.7z.*` (select `Rust` + `char_rust`). All **4,492** supplied WAVs across five archive sets
  (`Rust` 1,315, `Hila` 1,089, `Sydney` 1,310, `Hoxton` 472, `Clover` 306)
  have been transcribed locally with Whisper small (`faster-whisper`, int8,
  `tools/transcribe_rust_whisper.py`) and stored in `shared/transcripts.csv` alongside **448**
  voice-pack MP3 rows (`LAWSON VOICE` 36; Mira batches 1–3: 46 + 112 + 31 EN; active Geralt v2
  187 RU; retained Geralt v1 provenance 36 RU; **4,940** rows total, `0` legacy `pocketsphinx`
  rows). Geralt v2's source inventory and event-keyed pack selection are documented in
  [`README.md`](README.md); Whisper drafts are not ear-verified. Hoxton/Clover have a dedicated
  [`hoxton_clover` table](vo_master/hoxton_clover.csv), keyed by archive folder + ID.
- `packs/rust_geralt/char_rust_ids.csv` maps all **1,085** `char_rust` IDs across **75 / 85**
  slots in `shared/slots.csv` via `tools/map_char_rust_slots.py` (`910` `whisper-small-semantic`
  + `175` `whisper-small-manual`; 10 slots have no Rust `char_rust` line: 5 original slots
  `call_teammate.rust`, `civ.nophone`, `mark.captain`, `mark.medic`, `kill.medic` + 5 D138 Hila
  sub-slots `ack.copy`, `move.coming`, `move.down`, `move.over_there`, `move.wrong_way`). In-game
  bank/event verification is still pending (D76).
- `packs/hila_miranda/` contains Miranda source annotations and replacement takes;
  `packs/rust_geralt/` contains the active Geralt v2 event-keyed takes and the separate `char_rust`
  slot mapping. These are build inputs and decisions, not original character audio. This primary
  bank-ID inventory does not alter those mappings; the Geralt v2 BeardLib rebuild is an independent
  route documented in [`README.md`](README.md).
- `vo_master.xlsx` is the **secondary source of truth** for consolidated VO working data (15 tabs);
  `vo_master/*.csv` are generated mirrors (13 CSVs). Both are subordinate to the primary reference
  audio and join the primary reference inventory and Whisper-small transcripts into `char_rust`
  (1,085 rows, with `slot` + `slot_named_by`), `slots` (`rust_char_ids`), `regular_vox`
  (`hila_whisper_transcript` + `hila_whisper_match` for all 887 Hila rows), `char_sydney`
  (`whisper_transcript` + `whisper_match` for all 1,078 Sydney rows), and `robbers_mission_gen`
  (`in_ref_*` + `*_whisper_transcript` + `*_whisper_match` for Hila 202, Rust 230, Sydney 232),
  and `hoxton_clover` (all 778 new archive IDs plus optional community mission text).
  Rebuild only via `tools/build_vo_master.py`; do not hand-edit mirrors.

## Next verification steps

1. Test extraction and audio integrity of every part, then inspect codecs and listen/transcribe with
   provenance keyed by archive folder and ID; record uncertain or unintelligible lines explicitly.
2. Compare verified text against sheets and distinguish missing IDs from missing text.
3. Independently confirm game bank paths and event mappings before changing builders or installed
   packs; compare Hila's `char_hila` archive folder with the `regular_vox` install route in game.
4. Continue the human listening audit where needed; Whisper transcripts and pack checks are machine
   evidence, not ear verification. Rebuild the workbook and CSV mirrors only via
   `tools/build_vo_master.py`. No claim of complete semantic analysis or in-game verification is made here.
