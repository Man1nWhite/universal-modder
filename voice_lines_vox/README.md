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
See the [member inventory](shared/reference_audio_inventory.csv).
**Secondary source of truth:** the per-heister ledgers [`big_table_clover.csv`](big_table_clover.csv),
[`big_table_hila.csv`](big_table_hila.csv), [`big_table_hoxton.csv`](big_table_hoxton.csv),
[`big_table_rust.csv`](big_table_rust.csv) and [`big_table_sydney.csv`](big_table_sydney.csv) are the
consolidated reference for VO working data — one row per stream id, one file per heister, secondary to
those primary recordings. They are generated from the tracked inputs by `tools/build_big_table.py`;
they are not hand-edited. The install contract and format write-up live in
[`REFERENCE.md`](REFERENCE.md). Neither the ledgers nor the reference document overrides the primary
recordings. Do not treat an ID match alone as
proof of a transcript, a game bank path, or an event mapping. The active Geralt-over-Rust build now
uses only the supplied v2 archive and its explicit event/take table; it still needs an in-game check.

Current packs:

- **`Miranda_Lawson_VO_over_Hila_Stream`** (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, `tools/build_vo_mod.py --mod hila`, `make -sC tools/pd2-las voices_stream`): replaces Hila (`rb21`) via **`1,062`** numeric `.stream` files (`860` under `soundbanks/streamed/regular_vox/` + `202` under `soundbanks/streamed/robbers_mission_gen/`) plus an optional hybrid BeardLib `<Sounds prefix="rb21">` fallback (`35` `voicelines/mira_*.ogg` + `hooks/beardlib_sound_fix.lua` across `12` bark events) for the `27` Wwise Vorbis IDs. 100% pure purpose-authored Mira MP3 takes from `LAWSON VOICE (PAYDAY 2).7z` (`36/36`), `Mira 2026.12.05.7z.001` (`43/46` unique MP3s across `45` take rows), `Mira 20261205 2.7z` (`112/112`), and `Mira 20261205 3.7z` (`28/31`, D139), and `Mira 2026-12-10.7z` (`28/28`, D141: fresh takes for the seven Wwise-Vorbis slots, so the fallback rotates `35` oggs instead of `7`); the 866-ME2-ogg source archive was deleted 2026-12-11 (`0` active ME2 OGGs since D138), and the `2` `Lira!` callouts + `1` duplicate greeting in `Mira 20261205 3.7z` ship nowhere — the Clover call is the generic `"Hey, you."` (D142).
- **`Geralt_VO_over_Rust`** (`dist/Geralt/Geralt_VO_over_Rust.zip`, `tools/build_vo_mod.py --mod geralt`, `make -sC tools/pd2-las voices_geralt`): ships `185` Russian Ogg Vorbis takes from `references/voice/Geralt-Over-Rust VO v2.zip` over Rust (`rb16`) via BeardLib `<Sounds>` + Lua `SoundManager` lifecycle fix. It covers `57` shared slots, `30` direct callout pools, and `117` event redirects. All `187` v2 tracks keep their takes rows; the `2` rows without a bark event (the 2026-12-10 phrase-matrix retirement `cop.drop`) ship no redirect and are excluded from the pack. No old-archive takes are active. In-game verification is still pending.

The install contract lives in [`REFERENCE.md`](REFERENCE.md), and in each pack's own `README.txt` inside the zip. The retired shared-bank character `.stream` packs (`Geralt_VO_over_Rust_Stream`, `Arivus_VO_over_Hoxton_Stream`) were deleted in D89.

## Slot rule: Call vs Follow & One slot, one clip

- `Call Hoxton` (`8` IDs) routes to `call_teammate.hoxton` (`Mira-Hoxton.mp3` `"Arivus!"` + `Mira-Hoxton (2).mp3` `"White boy!"` round-robin), `Call Rust` (`8` IDs) routes to `call_teammate.rust` (`Mira-Rust.mp3` `"Geralt!"`), and all remaining `Call <Name>` (`142` IDs) route to `call_teammate.hey_you` (2-take Mira `"Hey!"` pool from `Mira 20261205 2.7z`, D138/D142). `Follow` / `On me.` routes to `move.on_me` (2-take `"On me!"` pool from `Mira 2026.12.05.7z.001`, D135).
- Every numeric ID routed to a slot plays that slot's clip. In `regular_vox`, all `11` previously `left_vanilla` IDs were resolved in D138 (`0` left vanilla). In `robbers_mission_gen`, all `202` Hila-exclusive IDs (`174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots) are active (`0` `left_vanilla=true` in `packs/hila_miranda/mission_cuts.csv`, D139).

## Files

Miranda's regular and mission recording batches are complete (`robbers_mission_gen` `202/202`). The Geralt bark-side recording plan (what still needs recording, one row per slot) was pruned on 2026-12-11: the tracked tables below — `shared/slots.csv`, `packs/rust_geralt/takes.csv`, `packs/rust_geralt/char_rust_ids.csv`, and [`big_table_rust.csv`](big_table_rust.csv) — are the sources a session plans from, and `MISSION_VO_ROUTE` scopes the mission bank.


| File | Role |
| --- | --- |
| [`big_table_clover.csv`](big_table_clover.csv) · [`big_table_hila.csv`](big_table_hila.csv) · [`big_table_hoxton.csv`](big_table_hoxton.csv) · [`big_table_rust.csv`](big_table_rust.csv) · [`big_table_sydney.csv`](big_table_sydney.csv) | **The build input for both VO packs.** One row per (bank, id) — every bank a pack touches, mission banks included: Clover 306, Hila 1,089, Hoxton 472, Rust 1,500, Sydney 1,310 = **4,677 rows**. Each row states the exact take (`take_index`, `source_file`, `t_start`/`t_end`), how the id ships (`route`, `state`), and the BeardLib names (`event_ids`, `prefix`, `sound_id`, `group_id`, `ogg_name`); `kind=clip` rows carry the clips no numeric id reaches. Generated by `tools/build_big_table.py` (`make -sC tools/pd2-las voices_big_table`), read back by `tools/vo/ledger.py`; do not hand-edit. `REFERENCE.md` §4 is the column contract. Both zips rebuild byte-identically from these rows. |
| [`intent_audit.csv`](intent_audit.csv) · [`intent_audit.md`](intent_audit.md) | **Every pack slot read against its event.** One row per `regular_vox`/`robbers_mission_gen`/`callout.*` slot: its `event_ids`, the event name the reference sheet gives them, the English reference line, every Hila/Rust take, the takes Sydney speaks with the same token, a `verdict` (`match`, or `sarcasm`/`register`/`homonym`/`mismatch` with a reason) and a note. Generated by `tools/audit_intents.py` (`--check` fails when stale); the `.md` is the readable summary. The reading behind D147. |
| [`REFERENCE.md`](REFERENCE.md) | The install contract, the `.stream` format contract, the rules and findings and the coverage table (moved here from the deleted workbook's `install`/`format`/README/coverage tabs). |
| `shared/cuts.csv` | The ledger's source for Hila's `regular_vox` 887 ids (and the intent fitter's input; no builder reads it since D145): `id`, `sheet_id` corrections (D132), `hila_speech`, `hila_category`, `intent`, `slot`, `cut_line`, `vorbis` (`27`), `left_vanilla` (`0`), `correction_evidence`. The `intent` spelling here must be one of the tokens declared in [`../tools/vo/intents.py`](../tools/vo/intents.py) (D146), the one home for the ledger's `intent` vocabulary. |
| `shared/slots.csv` | Unified `85`-slot metadata table (the ledger's source for events and clip text) (16 columns): `uses`, PD2 bark `event_ids`/`event_note`, active `clip_text` synced to `takes.csv`, semantic fit `score`/`status` (`85/85` `replaced_tts`, `0` `kept`, `0` `removed`), and removed-slot provenance columns. |
| `shared/reference_audio_inventory.csv` | Canonical inventory of member paths and numeric IDs for all 4,492 supplied WAVs (Rust 1,315; Hila 1,089; Sydney 1,310; Hoxton 472; Clover 306); Rust's 1,085 `char_rust` IDs are selected by `character=Rust` and `archive_folder=char_rust`. Rebuilt with `tools/inventory_voice_references.py`; the Rust rows of [`big_table_rust.csv`](big_table_rust.csv) join it with Whisper drafts and slot mappings. |
| `shared/transcripts.csv` | Machine transcripts (`4,932` Whisper-small rows, `0` legacy `pocketsphinx` rows): `4,492` reference WAV drafts keyed by archive + folder + ID (Rust 1,315; Hila 1,089; Sydney 1,310; Hoxton 472; Clover 306) via `tools/transcribe_rust_whisper.py` + `440` voice-pack MP3 drafts (`LAWSON VOICE` 36, `Mira 2026.12.05` 46, `Mira 20261205 2` 112, `Mira 20261205 3` 31 EN, `Mira 2026-12-10` 28 + `Geralt-Over-Rust VO v2` 187 RU). The 36-row prior Geralt source is historical only. |
| [`big_table_hoxton.csv`](big_table_hoxton.csv) · [`big_table_clover.csv`](big_table_clover.csv) | **Look up Hoxton or Clover by numeric stream ID here:** one row per supplied WAV (`778` total), `community_line` beside the unchanged Whisper draft (`whisper_line`). Use the community mission sheet's `community_line` for 243 of the 244 matching IDs; Clover `87311280` is the exception (`FWB heat speech` is only a summary, so the full Whisper draft is the safe reading). Two Hoxton sheet lines (`52105353`, `58117371`) were specifically ear-verified by the owner; the other 241 sheet choices are owner-directed, not individually ear-verified. For 534 IDs without a sheet line, use the unverified Whisper draft. `notes` flags the heat speech and short unlabelled clips for ear-check. |
| [`shared/sheets/`](shared/sheets/README.md) | Pruned normalized community exports for Hoxton, Hila, Rust, Sydney, and Clover (`regular_vox.csv`, `robbers_mission_gen.csv`, `char_sydney.csv`) built by `tools/import_voiceline_sheet.py`. |
| `packs/hila_miranda/takes.csv` | Authoritative Miranda/Hila `regular_vox` takes + decoded ADPCM Whisper small verification (`184` pure Mira MP3 rows across all `85` slots, 18-column `CORE_SCHEMA`: `159 MATCH`, `25 HOMOPHONE`, `48` round-robin pools, `0` ME2 OGGs). |
| `packs/hila_miranda/mission_cuts.csv` | Hila-exclusive `robbers_mission_gen` ID mapping (`202` rows: `202` active = `174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots; `0` `left_vanilla=true`, D139). |
| `packs/hila_miranda/mission_takes.csv` | Authoritative `robbers_mission_gen` takes + decoded ADPCM Whisper small verification (`67` pure Mira MP3 rows across `41` `mission.*` slots, `17` round-robin pools: `58 MATCH`, `9 HOMOPHONE`; batch-3 + batch-4 takes + `2` reused batch-2 `Target-spotted!`). |
| `packs/hila_miranda/source_transcripts.csv` | Provenance source metadata (`866` rows, 7 columns): `silencedetect` `duration_s` + `n_phrases`/`phrases` windows, Whisper transcripts, and hand-corrected transcripts for all `866` ME2 Miranda source OGGs (`0` active cuts since D138). |
| `packs/rust_geralt/takes.csv` | Authoritative `187` Russian Geralt v2 takes + Whisper-small (`ru`) verification (23-column `BEARDLIB_SCHEMA`: 18 core/Whisper columns + 5 BeardLib routing columns; `136` shared-slot takes across `59` slots + `49` direct callout takes across `28` groups, `117` unique event redirects; the `2` event-less rows of `cop.drop` are the 2026-12-10 phrase-matrix retirement and ship nowhere). Named-special kill pools: Cloaker ×5, Dozer ×7, Medic ×6, Shield ×3, Sniper ×4, Taser ×5. Machine mapping/transcript verification is provisional and not a substitute for listening or an in-game test. |
| [`packs/rust_geralt/char_rust_ids.csv`](packs/rust_geralt/char_rust_ids.csv) | Semantic slot mapping (`slot,id,named_by`, `1,085` rows across `75` of the `85` slots in `shared/slots.csv`) generated by `tools/map_char_rust_slots.py` from Whisper-small transcripts + audited manual overrides; awaiting in-game bank/event verification (D76). |

## Rules enforced by `tools/vo/` & `tests/test_vo_schema.py` (incl. the per-heister ledgers, `voice_lines_vox/big_table_*.csv`)

- **Relational Option 5 hygiene:** UTF-8 without BOM, LF (`\n`) line endings only, pure RFC 4180 headers with no duplicate column names, explicit `true`/`false` booleans, standardized schemas (`SLOTS_SCHEMA`, `SOURCE_TRANSCRIPTS_SCHEMA`, `CORE_SCHEMA`, `BEARDLIB_SCHEMA`), and strict primary/foreign-key integrity verified offline in `tests/test_vo_schema.py`.
- **No names or Mass Effect terms:** `"Shepard"`, `"Commander"`, `"Commando"`, and `"thermal clip(s)"` are excluded/trimmed from all Hila/Miranda clips.
- **Level matching & bitexact builds:** clips target `-1.5 dBFS` peak (`+12 dB` / `-9 dB` bounds) with `ffmpeg -fflags +bitexact` and pinned ZipInfo timestamps for byte-identical ZIPs.
- **Coverage & gaps:** of Hila's `887` `regular_vox` IDs, `27` are Wwise Vorbis (`fmt 0xFFFF`, skipped on the `.stream` layer and covered by the bundled hybrid BeardLib `<Sounds prefix="rb21">` fallback: `35` `voicelines/mira_*.ogg` takes + `hooks/beardlib_sound_fix.lua` across `12` bark events), `0` belong to removed slots (`85 / 85` slots covered, D138), and `0` are `left_vanilla=true` -> **`860` `regular_vox` + `202` `robbers_mission_gen` = `1,062` `.stream` files** ship. See [the checklist](../docs/pd2-las/in-game-checklist.md) for open in-game checks (including Rust's bank question O1).
