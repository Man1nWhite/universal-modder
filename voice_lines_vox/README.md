# voice_lines_vox

Working data for PAYDAY 2 voice-line packs.

**Active heister scope:** **Hoxton, Hila, Rust, Sydney, and Clover** (other heisters including
Houston and Bodhi, `Tokoyami Hila.7z`, and legacy Marine `char_rust`/transcripts were pruned on
2026-12-04).

**Supplied character audio references:** Rust, Sydney, Hila, Hoxton and Clover under
`references/voice/` are the source of truth for their supplied audio and member IDs.
`Hoxton.7z.001` (moved from the repository root) and `Clover.7z.001` were inventoried and
Whisper-small transcribed on 2026-12-05. Their archive folders are *not* verified game bank paths;
transcriptions are machine drafts, not lines confirmed by listening.
The member inventory, transcripts, community exports, Hila cut mappings, and slot metadata are embedded in the `catalog_json` column of [`big_table_hila.csv`](big_table_hila.csv); no parallel `shared/` tree is used. The five per-heister big tables are the sole tracked voice-data inputs and contain all pack mappings and supporting catalog data. `tools/build_big_table.py --check` validates them; it never rebuilds them from another directory. Neither the ledgers nor the reference document overrides the primary recordings. Do not treat an ID match alone as proof of a transcript, a game bank path, or an event mapping. The active Geralt-over-Rust build now uses only the supplied v2 archive and its explicit event/take table; it still needs an in-game check.

Current packs:

- **`Miranda_Lawson_VO_over_Hila_Stream`** (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, `tools/build_vo_mod.py --mod hila`, `make -sC tools/pd2-las voices_stream`): replaces Hila (`rb21`) via **`1,062`** numeric `.stream` files (`860` under `soundbanks/streamed/regular_vox/` + `202` under `soundbanks/streamed/robbers_mission_gen/`) plus an optional hybrid BeardLib `<Sounds prefix="rb21">` fallback (`35` `voicelines/mira_*.ogg` + `hooks/beardlib_sound_fix.lua` across `12` bark events) for the `27` Wwise Vorbis IDs. 100% pure purpose-authored Mira MP3 takes from `LAWSON VOICE (PAYDAY 2).7z` (`36/36`), `Mira 2026.12.05.7z.001` (`43/46` unique MP3s across `45` take rows), `Mira 20261205 2.7z` (`112/112`), and `Mira 20261205 3.7z` (`28/31`, D139), and `Mira 2026-12-10.7z` (`28/28`, D141: fresh takes for the seven Wwise-Vorbis slots, so the fallback rotates `35` oggs instead of `7`); the 866-ME2-ogg source archive was deleted 2026-12-11 (`0` active ME2 OGGs since D138), and the `2` `Lira!` callouts + `1` duplicate greeting in `Mira 20261205 3.7z` ship nowhere — the Clover call is the generic `"Hey, you."` (D142).
- **`Geralt_VO_over_Rust`** (`dist/Geralt/Geralt_VO_over_Rust.zip`, `tools/build_vo_mod.py --mod geralt`, `make -sC tools/pd2-las voices_geralt`): ships `185` Russian Ogg Vorbis takes from `references/voice/Geralt-Over-Rust VO v2.zip` over Rust (`rb16`) via BeardLib `<Sounds>` + Lua `SoundManager` lifecycle fix. It covers `57` shared slots, `30` direct callout pools, and `117` event redirects. All `187` v2 tracks keep their takes rows; the `2` rows without a bark event (the 2026-12-10 phrase-matrix retirement `cop.drop`) ship no redirect and are excluded from the pack. No old-archive takes are active. In-game verification is still pending.

The install contract lives in [`REFERENCE.md`](REFERENCE.md), and in each pack's own `README.txt` inside the zip. The retired shared-bank character `.stream` packs (`Geralt_VO_over_Rust_Stream`, `Arivus_VO_over_Hoxton_Stream`) were deleted in D89.

## Slot rule: Call vs Follow & One slot, one clip

- `Call Hoxton` (`8` IDs) routes to `call_teammate.hoxton` (`Mira-Hoxton.mp3` `"Arivus!"` + `Mira-Hoxton (2).mp3` `"White boy!"` round-robin), `Call Rust` (`8` IDs) routes to `call_teammate.rust` (`Mira-Rust.mp3` `"Geralt!"`), and all remaining `Call <Name>` (`142` IDs) route to `call_teammate.hey_you` (2-take Mira `"Hey!"` pool from `Mira 20261205 2.7z`, D138/D142). `Follow` / `On me.` routes to `move.on_me` (2-take `"On me!"` pool from `Mira 2026.12.05.7z.001`, D135).
- Every numeric ID routed to a slot plays that slot's clip. In `regular_vox`, all `11` previously `left_vanilla` IDs were resolved in D138 (`0` left vanilla). In `robbers_mission_gen`, all `202` Hila-exclusive IDs (`174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots) are active (`0` `left_vanilla` in the mission bank's ledger rows, D139/D151).

## Files

The only tracked voice-data tables are the five per-heister big tables. Every table uses the same 37-column schema. The first Hila row carries a `catalog_json` cell containing supporting reference data (cuts, slots/events, community sheet exports, reference inventory, machine transcripts, and corrected source transcripts); the other catalog cells are blank. This keeps the full working dataset in the same authoritative table set while letting specialized tools query structured catalog records.

| File | Role |
| --- | --- |
| [`big_table_clover.csv`](big_table_clover.csv) · [`big_table_hila.csv`](big_table_hila.csv) · [`big_table_hoxton.csv`](big_table_hoxton.csv) · [`big_table_rust.csv`](big_table_rust.csv) · [`big_table_sydney.csv`](big_table_sydney.csv) | **The authoritative VO data and build inputs.** One row per bank/id plus take rows where needed: Clover 306, Hila 1,156, Hoxton 472, Rust 1,502, Sydney 1,310 = 4,746 rows. The shared catalog is embedded in Hila's `catalog_json` field. All five schemas are identical; add columns uniformly. `tools/vo/ledger.py` reads these tables and the pack builders consume them directly. `tools/build_big_table.py --check` validates schema and catalog integrity. |
| [`intent_audit.csv`](intent_audit.csv) · [`intent_audit.md`](intent_audit.md) | Generated audit of pack slot/event alignment, derived from the big tables and the reference voice-ID sheet. |
| [`REFERENCE.md`](REFERENCE.md) | Install and audio format contract, rules, findings, and coverage. |

The catalog preserves the former reference datasets without a second tracked location: 887 Hila cuts, 85 slot/event records, 4,492 reference-audio inventory members, 4,932 Whisper transcripts, 866 corrected source-transcript records, and the three normalized community exports. Catalog readers in `tools/vo/catalog.py` always load from `big_table_hila.csv`; no tool may fall back to a deleted directory.

`big_table_hila.csv` contains the authoritative Hila `regular_vox` takes and `robbers_mission_gen` mappings/takes. `big_table_rust.csv` contains the 187 Russian Geralt v2 takes and 1,085 mapped `char_rust` IDs. Hoxton, Clover, and Sydney reference rows retain their community and Whisper text on the same per-heister tables.

## Rules enforced by `tools/vo/` & `tests/test_vo_schema.py` (incl. the per-heister ledgers, `voice_lines_vox/big_table_*.csv`)

- **Relational Option 5 hygiene:** UTF-8 without BOM, LF (`\n`) line endings only, pure RFC 4180 headers with no duplicate column names, explicit `true`/`false` booleans, standardized schemas (`SLOTS_SCHEMA`, `SOURCE_TRANSCRIPTS_SCHEMA`, `CORE_SCHEMA`, `BEARDLIB_SCHEMA`), and strict primary/foreign-key integrity verified offline in `tests/test_vo_schema.py`.
- **No names or Mass Effect terms:** `"Shepard"`, `"Commander"`, `"Commando"`, and `"thermal clip(s)"` are excluded/trimmed from all Hila/Miranda clips.
- **Level matching & bitexact builds:** clips target `-1.5 dBFS` peak (`+12 dB` / `-9 dB` bounds) with `ffmpeg -fflags +bitexact` and pinned ZipInfo timestamps for byte-identical ZIPs.
- **Coverage & gaps:** of Hila's `887` `regular_vox` IDs, `27` are Wwise Vorbis (`fmt 0xFFFF`, skipped on the `.stream` layer and covered by the bundled hybrid BeardLib `<Sounds prefix="rb21">` fallback: `35` `voicelines/mira_*.ogg` takes + `hooks/beardlib_sound_fix.lua` across `12` bark events), `0` belong to removed slots (`85 / 85` slots covered, D138), and `0` are `left_vanilla=true` -> **`860` `regular_vox` + `202` `robbers_mission_gen` = `1,062` `.stream` files** ship. See [the checklist](../docs/pd2-las/in-game-checklist.md) for open in-game checks (including Rust's bank question O1).
