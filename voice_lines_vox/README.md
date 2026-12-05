# voice_lines_vox

Working data for PAYDAY 2 voice-line packs.

**Active heister scope:** **Hoxton, Hila, Rust, Sydney, and Clover** (other heisters including
Houston and Bodhi, `Tokoyami Hila.7z`, and legacy Marine `char_rust`/transcripts were pruned on
2026-12-04).

**Primary character audio references:** the Rust, Sydney, and Hila archives under
`references/voice/` are the source of truth for the supplied reference audio and its member IDs.
See [reference analysis](REFERENCE_ANALYSIS.md), the [member inventory](shared/reference_audio_inventory.csv),
and the [row audit](ROW_AUDIT.md).
**Secondary source of truth:** `vo_master.xlsx` is the consolidated reference for VO working data,
secondary to those primary recordings. It is generated from the tracked inputs, and its CSV mirrors
represent the same data. Neither the workbook nor the tables override the primary recordings. Do not treat an ID match alone as
proof of a transcript, a game bank path, or an event mapping. Builders still use their specified
Miranda/Geralt source clips and existing routing until independently validated.

Current packs:

- **`Miranda_Lawson_VO_over_Hila_Stream`** (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, `tools/build_vo_mod.py --mod hila`, `make -sC tools/pd2-las voices_stream`): replaces Hila (`rb21`) via numeric `.stream` files under `soundbanks/streamed/regular_vox/`, cutting from `references/voice/Голос Лоусон.7z` and `references/voice/LAWSON VOICE (PAYDAY 2).7z`.
- **`Geralt_VO_over_Rust`** (`dist/Geralt/Geralt_VO_over_Rust.zip`, `tools/build_vo_mod.py --mod geralt`, `make -sC tools/pd2-las voices_geralt`): ships 36 Ogg Vorbis takes from `references/voice/GERALT VOICE (PAYDAY 2).zip` over Rust (`rb16`) via BeardLib `<Sounds>` + Lua `SoundManager` lifecycle fix (D99).

The install/format contract lives in [`vo_master.xlsx`](vo_master.xlsx) (`install`/`format` tabs). The retired shared-bank character `.stream` packs (`Geralt_VO_over_Rust_Stream`, `Arivus_VO_over_Hoxton_Stream`) were deleted in D89.

## Slot rule: Call vs Follow & One slot, one clip

- `Call Hoxton` (`8` IDs) routes to `call_teammate.hoxton` (`Mira-Hoxton.mp3` `"Arivus!"` + `Mira-Hoxton (2).mp3` `"White boy!"` round-robin), `Call Rust` (`8` IDs) routes to `call_teammate.rust` (`Mira-Rust.mp3` `"Geralt!"`), and all remaining `Call <Name>` (`142` IDs) route to `call_teammate.hey_you` (emphatic `"You!"` takes). `Follow` / `On me.` routes to `move.on_me` (below semantic-fit floor 8, left vanilla).
- Every numeric ID routed to a slot plays that slot's clip, so 14 IDs whose line means something else than their slot's clip (keyword collisions such as `"Be right there."` under `move.right`) are flagged `left_vanilla=true` in `shared/cuts.csv` (D132).

## Files

| File | Role |
| --- | --- |
| `vo_master.xlsx` | Secondary source-of-truth workbook (14 tabs; pruned to Hoxton, Hila, Rust, Sydney, Clover), built by `tools/build_vo_master.py` (`make -sC tools/pd2-las voices_master`; `--sqlite` writes `build/vo/vo_master.sqlite`); do not hand-edit. |
| `vo_master/` | Per-tab CSV mirrors (`*.csv`, lowercase) of `vo_master.xlsx` for `--check` and diffs (excluding `transcripts` and `miranda_transcripts`, which already live under `shared/` and `packs/hila_miranda/`). |
| `shared/cuts.csv` | Unified `887`-ID Hila table: `id`, `sheet_id` corrections (D132), `hila_speech`, `hila_category`, `intent`, `slot`, `cut_line`, `vorbis` (`27`), `left_vanilla` (`14`), `correction_evidence`. |
| `shared/slots.csv` | Unified `80`-slot metadata table (16 columns): `uses`, PD2 bark `event_ids`/`event_note`, active `clip_text` synced to `takes.csv`, semantic fit `score`/`status` (`62` active slots + `18` `removed` slots / `156` IDs), and removed-slot provenance. |
| `shared/char_rust_dedicated.csv` | Primary `1,085` `char_rust` stream IDs from `references/voice/Rust-20261204T164847Z-1-001.7z.*` (replaces legacy 1,046 Marine VO IDs); paired with Whisper-small transcripts and slot mappings in `vo_master/char_rust.csv`. |
| `shared/transcripts.csv` | Machine transcripts (`3,805` rows): all `3,714` Whisper-small transcripts of the primary reference archives (`Rust` 1,315, `Hila` 1,089, `Sydney` 1,310 via `tools/transcribe_rust_whisper.py`; no Clover audio archive exists in the repo) plus `91` voice-pack take drafts (Lawson 36, Geralt 36, Arivus 19). |
| [`shared/sheets/`](shared/sheets/README.md) | Pruned normalized community exports for Hoxton, Hila, Rust, Sydney, and Clover (`regular_vox.csv`, `robbers_mission_gen.csv`, `char_sydney.csv`) built by `tools/import_voiceline_sheet.py`. |
| `packs/hila_miranda/takes.csv` | Authoritative Miranda/Hila takes + Whisper small verification (`87` rows across `62` slots, 18-column `CORE_SCHEMA`: `84 MATCH`, `3 PARTIAL`, round-robin pools; all `36/36` `LAWSON VOICE (PAYDAY 2).7z` MP3s used). |
| `packs/hila_miranda/source_transcripts.csv` | Unified source metadata (`866` rows, 7 columns): `silencedetect` `duration_s` + `n_phrases`/`phrases` windows, Whisper transcripts, and hand-corrected transcripts for all `866` Miranda source OGGs. |
| `packs/rust_geralt/takes.csv` | Authoritative `36` Geralt takes + Whisper small verification (23-column `BEARDLIB_SCHEMA`: 18 core/Whisper columns + 5 BeardLib routing columns for `29` bark slots including `civ.down` x4 / `inspire.faster` x2 / `mask.go` x2 pools + `2` callouts `f21ab_sin`/`f21d_sin`). |
| [`packs/rust_geralt/char_rust_ids.csv`](packs/rust_geralt/char_rust_ids.csv) | Semantic slot mapping (`slot,id,named_by`, `1,085` rows across `75/80` slots in `shared/slots.csv`) generated by `tools/map_char_rust_slots.py` from Whisper-small transcripts + audited manual overrides; awaiting in-game bank/event verification (D76). |

## Rules enforced by `tools/vo/` & `tests/test_vo_schema.py`

- **Relational Option 5 hygiene:** UTF-8 without BOM, LF (`\n`) line endings only, pure RFC 4180 headers with no duplicate column names, explicit `true`/`false` booleans, standardized schemas (`SLOTS_SCHEMA`, `SOURCE_TRANSCRIPTS_SCHEMA`, `CORE_SCHEMA`, `BEARDLIB_SCHEMA`), and strict primary/foreign-key integrity verified offline in `tests/test_vo_schema.py`.
- **No names or Mass Effect terms:** `"Shepard"`, `"Commander"`, `"Commando"`, and `"thermal clip(s)"` are excluded/trimmed from all Hila/Miranda clips.
- **Level matching & bitexact builds:** clips target `-1.5 dBFS` peak (`+12 dB` / `-9 dB` bounds) with `ffmpeg -fflags +bitexact` and pinned ZipInfo timestamps for byte-identical ZIPs.
- **Coverage & gaps:** of Hila's `887` IDs, `27` are Wwise Vorbis (`fmt 0xFFFF`), `156` belong to the `18` removed slots (`3` also Vorbis), and `14` are `left_vanilla=true` -> **`693` `.stream` files** ship. See [the checklist](../docs/pd2-las/in-game-checklist.md) for open in-game checks (including Rust's bank question O1).
