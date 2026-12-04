# Primary voice references and working-data analysis

The owner designated the Rust, Sydney, Hila and Houston archives in `references/voice/` as the
primary source of truth for their **supplied reference audio**. Preserve the split parts as a set.
When an older sheet, replacement pack or machine transcript conflicts with a recording, verify the
recording and correct the derived annotation; do not silently overwrite evidence. The archives do
not by themselves establish what an audio clip says, whether it is unmodified vanilla, the runtime
bank path, an event mapping, or which replacement clip should be used. Use `(archive, folder, id)`
as the inventory key; numeric IDs alone are not globally unique. Houston's flat folder does not
establish its runtime bank.

## Inventory and comparison

`shared/reference_audio_inventory.csv` lists every file from the four 7z directory listings,
including member paths and uncompressed sizes. Rebuild with
`python tools/inventory_voice_references.py` (requires the project's `py7zr` dependency).
All members are named `<numeric id>.english.wav`; listing the directory is not a test of every
compressed member's integrity, codec, content, or transcription. No audio was listened to for this
inventory. Counts below are distinct IDs within each listed folder.

| Reference | Archive folders and files | Comparison with current working data |
|---|---|---|
| Rust, 3 parts | `char_rust` 1,085; `robbers_mission_gen` 230 | Old `shared/char_rust_dedicated.csv` has 1,046 IDs: 1,045 match `char_rust`, 40 reference IDs are absent, and old ID `200445677` is absent from that folder (it appears in the archive's `robbers_mission_gen`). The mission sheet contains 226 of the 230 mission IDs. |
| Sydney, 3 parts | `char_sydney` 1,078; `robbers_mission_gen` 232 | All 1,078 IDs match `vo_master/char_sydney.csv`; the normalized community sheet has 1,037 of them. The mission sheet contains 231 of 232 mission IDs. |
| Hila, 2 parts | `char_hila` 887; `robbers_mission_gen` 202 | All 887 IDs match `shared/cuts.csv`; the mission sheet contains 196 of 202 mission IDs. Archive folder `char_hila` differs from the existing pack's `regular_vox` output path: ID equality does not settle the runtime routing. |
| Houston, 1 part | flat `Houston` folder 373 | 362 IDs occur in the normalized mission sheet; this is an ID overlap only, not proof the folder is a complete mission bank or that all sheet texts match the audio. |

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
Houston .001 311601a8315f5f4286a3a8ab114f5648e98b2abed249e7ffde2288a9b605d8e0
```

## What the rest of `voice_lines_vox` means now

- `shared/sheets/` are normalized community annotations; their upstream exports and limitations are
  documented in its README. Text and speaker labels require checking against the primary audio.
- `shared/cuts.csv` and `shared/slots.csv` are Hila replacement routing and semantic decisions, not
  transcripts verified against the new archive. `sheet_id`, intentional vanilla exclusions, and
  Vorbis flags describe earlier evidence and pack-specific decisions.
- `shared/char_rust_dedicated.csv` is an older replacement-pack measurement, not a complete index of
  the Rust reference. `shared/transcripts.csv` contains unverified ASR of older replacement packs,
  not transcripts of the four new archives. Do not substitute them for the reference recordings.
- `packs/hila_miranda/` contains Miranda source annotations and replacement takes;
  `packs/rust_geralt/` contains Geralt takes and an empty Rust event/ID mapping template. These are
  build inputs and decisions, not original character audio. Existing packs are not changed by this
  inventory.
- `vo_master.xlsx` is the **secondary source of truth** for consolidated VO working data;
  `vo_master/*.csv` are generated mirrors. Both are derived from earlier sources and are subordinate
  to the primary reference audio. In particular their old Rust 1,046 count and statements that a Rust
  extraction is unavailable predate this archive; 1,085 Rust `char_rust` files are now inventoried,
  but their spoken lines and event mappings remain unverified. The generated workbook does not yet
  ingest the new inventory. Rebuild it only via `tools/build_vo_master.py`; do not hand-edit mirrors.
- `vo_master` also holds coverage, install/format, pack, source, callout, Bodhi, mission and slot
  views. They retain their historical scope and should not be read as audio verification. In
  particular, replacement-stream format observations do not establish the format or runtime route
  of these WAV references.

## Next verification steps

1. Test extraction and audio integrity of every part, then inspect codecs and listen/transcribe with
   provenance keyed by archive folder and ID; record uncertain or unintelligible lines explicitly.
2. Compare verified text against sheets, distinguish missing IDs from missing text, and reconcile the
   Rust 40/1 discrepancy without deleting the historical measurement.
3. Independently confirm game bank paths and event mappings before changing builders or installed
   packs; compare Hila's `char_hila` archive folder with the `regular_vox` install route in game.
4. Integrate verified data and the inventory into the workbook generator and update its historical
   claims; regenerate workbook and CSV mirrors together. No claim of complete semantic analysis or
   in-game verification is made here.
