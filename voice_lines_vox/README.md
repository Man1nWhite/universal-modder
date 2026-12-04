# voice_lines_vox

Working data for PAYDAY 2 voice-line packs:

- **`Miranda_Lawson_VO_over_Hila_Stream`** (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, `tools/build_vo_mod.py --mod hila`, `make -sC tools/pd2-las voices_stream`): replaces Hila (`rb21`) via numeric `.stream` files under `soundbanks/streamed/regular_vox/`, cutting from `references/voice/Голос Лоусон.7z` and `references/voice/LAWSON VOICE (PAYDAY 2).7z`.
- **`Geralt_VO_over_Rust`** (`dist/Geralt/Geralt_VO_over_Rust.zip`, `tools/build_vo_mod.py --mod geralt`, `make -sC tools/pd2-las voices_geralt`): ships 36 Ogg Vorbis takes from `references/voice/GERALT VOICE (PAYDAY 2).zip` over Rust (`rb16`) via BeardLib `<Sounds>` + Lua `SoundManager` lifecycle fix (D99).

The install/format contract lives in [`vo_master.xlsx`](vo_master.xlsx) (`install`/`format` tabs). The retired shared-bank character `.stream` packs (`Geralt_VO_over_Rust_Stream`, `Arivus_VO_over_Hoxton_Stream`) were deleted in D89.

## Slot rule: Call vs Follow & One slot, one clip

- `Call <Name>` (`CH_Name`) routes to `call_teammate.hey_you` (emphatic `"You!"` takes). `Follow` / `On me.` routes to `move.on_me` (below semantic-fit floor 8, left vanilla).
- Every numeric ID routed to a slot plays that slot's clip, so 14 IDs whose line means something else than their slot's clip (keyword collisions such as `"Be right there."` under `move.right`) are flagged `left_vanilla=true` in `shared/cuts.csv` (D132).

## Files

| File | Role |
| --- | --- |
| `vo_master.xlsx` | Single workbook source of truth (15 tabs), built by `tools/build_vo_master.py` (`make -sC tools/pd2-las voices_master`; `--sqlite` writes `build/vo/vo_master.sqlite`); do not hand-edit. |
| `vo_master/` | Per-tab CSV mirrors (`*.csv`, lowercase) of `vo_master.xlsx` for `--check` and diffs (excluding `transcripts` and `miranda_transcripts`, which already live under `shared/` and `packs/hila_miranda/`). |
| `shared/cuts.csv` | Unified `887`-ID Hila table: `id`, `sheet_id` corrections (D132), `hila_speech`, `hila_category`, `intent`, `slot`, `cut_line`, `vorbis` (`27`), `left_vanilla` (`14`), `correction_evidence`. |
| `shared/slots.csv` | Unified `78`-slot metadata table: `uses`, semantic fit `score`/`status` (`17` `removed` slots / `157` IDs), removed-slot archive provenance, and PD2 bark `event_ids`. |
| `shared/char_rust_dedicated.csv` | Measured `1,046` `char_rust` file IDs (`Marine VO for Rust.7z.001`). |
| `shared/transcripts.csv` | Pocketsphinx drafts of every audio file in the reference archives (unverified reading aid). |
| [`shared/sheets/`](shared/sheets/README.md) | Normalized community exports (`regular_vox.csv`, `robbers_mission_gen.csv`, `char_sydney.csv`) built by `tools/import_voiceline_sheet.py`. |
| `packs/hila_miranda/takes.csv` | Authoritative Miranda/Hila takes (`98` rows across `61` slots, 10-column core stream schema, round-robin pools). |
| `packs/hila_miranda/source_transcripts.csv` | Whisper + hand-corrected transcripts for all `866` Miranda source OGGs. |
| `packs/hila_miranda/phrase_splits.csv` | `silencedetect` phrase windows for all `866` Miranda source OGGs. |
| `packs/hila_miranda/whisper_check.csv` | Whisper small verification report for all `98` shipped Hila clips (`97 MATCH`, `1 PARTIAL`). |
| `packs/rust_geralt/takes.csv` | Authoritative `36` Geralt takes (15-column BeardLib schema: `29` bark slots including `civ.down` x4 / `inspire.faster` x2 / `mask.go` x2 pools + `2` callouts `f21ab_sin`/`f21d_sin`). |
| `packs/rust_geralt/whisper_check.csv` | Whisper small verification report for the `36` Geralt takes. |
| [`packs/rust_geralt/char_rust_ids.csv`](packs/rust_geralt/char_rust_ids.csv) | Empty template (`slot,id,named_by`) awaiting game extraction of `char_rust` (D76). |

## Rules enforced by `tools/vo/` & `tests/test_vo_schema.py`

- **Relational Option 5 hygiene:** UTF-8 without BOM, LF (`\n`) line endings only, pure RFC 4180 headers, explicit `true`/`false` booleans, and strict primary/foreign-key integrity verified offline in `tests/test_vo_schema.py`.
- **No names or Mass Effect terms:** `"Shepard"`, `"Commander"`, `"Commando"`, and `"thermal clip(s)"` are excluded/trimmed from all Hila/Miranda clips.
- **Level matching & bitexact builds:** clips target `-1.5 dBFS` peak (`+12 dB` / `-9 dB` bounds) with `ffmpeg -fflags +bitexact` and pinned ZipInfo timestamps for byte-identical ZIPs.
- **Coverage & gaps:** of Hila's `887` IDs, `27` are Wwise Vorbis (`fmt 0xFFFF`), `157` belong to the `17` removed slots (`3` also Vorbis), and `14` are `left_vanilla=true` -> **`692` `.stream` files** ship. See [the checklist](../docs/pd2-las/in-game-checklist.md) for open in-game checks (including Rust's bank question O1).
