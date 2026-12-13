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
**Secondary source of truth:** the per-heister ledgers [`big_table_clover.csv`](big_table_clover.csv),
[`big_table_hila.csv`](big_table_hila.csv), [`big_table_hoxton.csv`](big_table_hoxton.csv),
[`big_table_rust.csv`](big_table_rust.csv) and [`big_table_sydney.csv`](big_table_sydney.csv) are the
consolidated reference for VO working data — one row per (bank, id), one file per heister, secondary to
those primary recordings. The ledgers were compiled once from the reference archives and the retired
community sheet exports; the fold ids are typed `kind=sheet` rows (D153); they are owned in place
by the tools that verify and re-judge the audio
(`tools/verify_vo_whisper.py`, `tools/vo/hila.py`, `tools/vo/geralt.py`) and read back by
`tools/vo/ledger.py` — the **only** takes input since D151, with `packs/` and the pre-ledger
`shared/` tables retired and removed. The install contract and format write-up live in
[`REFERENCE.md`](REFERENCE.md). Neither the ledgers nor the reference
document overrides the primary recordings. Do not treat an ID match alone as proof of a transcript,
a game bank path, or an event mapping. The active Geralt-over-Rust build now uses only the supplied
v2 archive and its explicit event/take table; it still needs an in-game check.

Current packs:

- **`Miranda_Lawson_VO_over_Hila_Stream`** (`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip`, `tools/build_vo_mod.py --mod hila`, `make -sC tools/pd2-las voices_stream`): replaces Hila (`rb21`) via **`1,062`** numeric `.stream` files (`860` under `soundbanks/streamed/regular_vox/` + `202` under `soundbanks/streamed/robbers_mission_gen/`) plus an optional hybrid BeardLib `<Sounds prefix="rb21">` fallback (`35` `voicelines/mira_*.ogg` + `hooks/beardlib_sound_fix.lua` across `12` bark events) for the `27` Wwise Vorbis IDs. 100% pure purpose-authored Mira MP3 takes from `LAWSON VOICE (PAYDAY 2).7z` (`36/36`), `Mira 2026.12.05.7z.001` (`43/46` unique MP3s across `45` take rows), `Mira 20261205 2.7z` (`112/112`), and `Mira 20261205 3.7z` (`28/31`, D139), and `Mira 2026-12-10.7z` (`28/28`, D141: fresh takes for the seven Wwise-Vorbis slots, so the fallback rotates `35` oggs instead of `7`); the 866-ME2-ogg source archive was deleted 2026-12-11 (`0` active ME2 OGGs since D138), and the `2` `Lira!` callouts + `1` duplicate greeting in `Mira 20261205 3.7z` ship nowhere — the Clover call is the generic `"Hey, you."` (D142).
- **`Arivus_VO_over_Old_Hoxton`** (`make -sC tools/pd2-las voices_arivus`): 186 Russian Ogg takes over Old Hoxton (`rb5`), 157 redirects. Take rows live in `big_table_hoxton.csv` alongside the original IDs and sheet rows.
- **`Geralt_VO_over_Rust`** (`dist/Geralt/Geralt_VO_over_Rust.zip`, `tools/build_vo_mod.py --mod geralt`, `make -sC tools/pd2-las voices_geralt`): ships `186` Russian Ogg Vorbis takes from `references/voice/Geralt-Over-Rust VO v2.zip` over Rust (`rb16`) via BeardLib `<Sounds>` + Lua `SoundManager` lifecycle fix. It covers `58` shared slots, `30` direct callout pools, and `169` event redirects. The ledger has `188` takes from `185` distinct v2 sources; the `2` rows without a bark event (the 2026-12-10 phrase-matrix retirement `cop.drop`) ship no redirect and are excluded from the pack. No old-archive takes are active. In-game verification is still pending.

The install contract lives in [`REFERENCE.md`](REFERENCE.md), and in each pack's own `README.txt` inside the zip. The retired shared-bank character `.stream` packs (`Geralt_VO_over_Rust_Stream`, `Arivus_VO_over_Hoxton_Stream`) were deleted in D89.

### Recheck Russian dialogue

`python tools/verify_vo_whisper.py --pack-type arivus --recheck-verdicts` compares stored
`whisper_transcript` evidence against the expected `clip_text`. Use `--pack-type geralt` for
Rust. To transcribe the shipped OGGs again, install `faster-whisper` and `soundfile`, run
`python tools/verify_vo_whisper.py --fetch-model build/whisper-small-ct2`, then replace
`--recheck-verdicts` with `--model-dir build/whisper-small-ct2`. Both packs default to Russian.
A model run updates ASR fields, not the authored lines or the vanilla `whisper_line`.
Event-less Geralt takes have MP3 evidence only. `PARTIAL` and `DIFFERS` need listening;
a `HOMOPHONE` indicates a known transcription variant, not human confirmation.

## Slot rule: Call vs Follow & One slot, one clip

- `Call Hoxton` (`8` IDs) routes to `call_teammate.hoxton` (`Mira-Hoxton.mp3` `"Arivus!"` + `Mira-Hoxton (2).mp3` `"White boy!"` round-robin), `Call Rust` (`8` IDs) routes to `call_teammate.rust` (`Mira-Rust.mp3` `"Geralt!"`), and all remaining `Call <Name>` (`142` IDs) route to `call_teammate.hey_you` (2-take Mira `"Hey!"` pool from `Mira 20261205 2.7z`, D138/D142). `Follow` / `On me.` routes to `move.on_me` (2-take `"On me!"` pool from `Mira 2026.12.05.7z.001`, D135).
- Every numeric ID routed to a slot plays that slot's clip. In `regular_vox`, all `11` previously `left_vanilla` IDs were resolved in D138 (`0` left vanilla). In `robbers_mission_gen`, all `202` Hila-exclusive IDs (`174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots) are active (`0` `left_vanilla` in the mission bank's ledger rows, D139/D151).

## Files

Miranda's regular and mission recording batches are complete (`robbers_mission_gen` `202/202` shipped). The Geralt bark-side recording plan (what still needs recording, one row per slot) was pruned on 2026-12-11: the tracked ledgers below are the sources a session plans from, and `MISSION_VO_ROUTE` scopes the mission bank. Since D151 the ledgers are the **only** takes input: `voice_lines_vox/packs/` is retired. Since D152 the shared/ tables are deleted (the ledgers carry every column they had — the raw drafts are regenerated under gitignored `build/` on demand by `tools/transcribe_rust_whisper.py` and the member inventory by `tools/inventory_voice_references.py`, not kept twice), and every take's source, trim, wording and Whisper verdict lives on the ledger row that deals it.


| File | Role |
| --- | --- |
| [`big_table_clover.csv`](big_table_clover.csv) · [`big_table_hila.csv`](big_table_hila.csv) · [`big_table_hoxton.csv`](big_table_hoxton.csv) · [`big_table_rust.csv`](big_table_rust.csv) · [`big_table_sydney.csv`](big_table_sydney.csv) | **The build input for all three VO packs.** One row per (bank, id) — every bank a pack touches, mission banks included: Clover 1,683 (1,377 `kind=sheet` rows, no primary audio + 306 archive), Hoxton 2,208 (1,550 + 472 archive + 186 takes), Hila 1,158 (887 `regular_vox` id rows + 202 `robbers_mission_gen` id rows + 2 `kind=sheet` rows + 67 mission slot takes), Rust 1,503 (1,315 `id` rows — 1,085 `char_rust` + 230 mission — plus 133 `slot` and 55 `callout` rows), Sydney 1,310 = **7,862 rows**. Each row states the exact take (`take_index`, `source_file`, `t_start`/`t_end`), how the id ships (`route`, `state`) and the BeardLib names (`event_ids`, `prefix`, `sound_id`, `group_id`, `ogg_name`); `kind` is `id` (a numeric-stream row), `slot` (a BeardLib take pool cycling a slot's ids), `callout` (a BeardLib group answering its own event) or `sheet` (a community-sheet record that ships nothing); the take-level columns (`clip_text`, `splits`, `takes_note`, `whisper_transcript`, `duration_s`, `n_ids`, `example_id`, `avg_logprob`, `no_speech_prob`, `whisper_note`, `named_by`, `source_row`) are carried on the row that deals them. Read back by `tools/vo/ledger.py`; `tests/test_big_table.py` pins the counts (`REFERENCE.md` §4 is the column contract). The Russian VO zips rebuild byte-identically from these rows. The `regular_vox` ids are Hila's pack-bank ids (0 appear in the community export — finding F1). |
| [`intent_audit.csv`](intent_audit.csv) · [`intent_audit.md`](intent_audit.md) | **Every pack slot read against its event.** One row per `regular_vox`/`robbers_mission_gen`/`callout.*` slot: its `event_ids`, the event name the reference sheet gives them, the English reference line, every Hila/Rust take, the takes Sydney speaks with the same token, a `verdict` (`match`, or `sarcasm`/`register`/`homonym`/`mismatch` with a reason) and a note. Generated by `tools/audit_intents.py` (`--check` fails when stale); the `.md` is the readable summary. The reading behind D147. |
| [`REFERENCE.md`](REFERENCE.md) | The install contract, the `.stream` format contract, the rules and findings and the coverage table (moved here from the deleted workbook's `install`/`format`/README/coverage tabs). |
| [`big_table_hoxton.csv`](big_table_hoxton.csv) · [`big_table_clover.csv`](big_table_clover.csv) | **Look up Hoxton or Clover by numeric stream ID here:** one row per supplied WAV (`778` total), `community_line` beside the unchanged Whisper draft (`whisper_line`). Use the community mission sheet's `community_line` for 243 of the 244 matching IDs; Clover `87311280` is the exception (`FWB heat speech` is only a summary, so the full Whisper draft is the safe reading). Two Hoxton sheet lines (`52105353`, `58117371`) were specifically ear-verified by the owner; the other 241 sheet choices are owner-directed, not individually ear-verified. For 534 IDs without a sheet line, use the unverified Whisper draft. `notes` flags the heat speech and short unlabelled clips for ear-check. |
| `big_table_hila.csv` — `regular_vox` rows | Authoritative Miranda/Hila `regular_vox` takes + decoded ADPCM Whisper small verification (`184` pure Mira MP3 rows across all `85` slots: `159 MATCH`, `25 HOMOPHONE`, `48` round-robin pools, `0` ME2 OGGs). |
| `big_table_hila.csv` — `robbers_mission_gen` id rows | Hila-exclusive `robbers_mission_gen` ID mapping (`202` rows: `202` active = `174` across `41` `mission.*` slots + `28` reusing `8` `regular_vox` slots; `0` `left_vanilla=true` on the shipped ids, D139/D151). The ledger carries `204` mission rows: `2` extra rows are `kind=sheet` folds (`39508356`, `48755212`), review-flagged, shipping nothing. |
| `big_table_hila.csv` — `robbers_mission_gen` take rows | Authoritative `robbers_mission_gen` takes + decoded ADPCM Whisper small verification (`67` pure Mira MP3 rows across `41` `mission.*` slots, `17` round-robin pools: `58 MATCH`, `9 HOMOPHONE`; batch-3 + batch-4 takes + `2` reused batch-2 `Target-spotted!`). |
| `big_table_rust.csv` — `slot`/`callout` rows | Authoritative `188` Russian Geralt v2 takes + Whisper-small (`ru`) verification (`133` shared-slot takes across `59` slots + `55` direct callout takes across `30` groups, `169` unique event redirects; the `2` event-less rows of `cop.drop` are the 2026-12-10 phrase-matrix retirement and ship nowhere). Named-special kill pools: Cloaker ×5, Dozer ×7, Medic ×6, Shield ×3, Sniper ×4, Taser ×5. Machine mapping/transcript verification is provisional and not a substitute for listening or an in-game test. |
| `big_table_rust.csv` — `char_rust` id rows | Semantic slot mapping (`category` + `stream_id` + `named_by`, `1,085` rows across `75` of the `85` slots) from Whisper-small transcripts + audited manual overrides; awaiting in-game bank/event verification (D76). |

## Rules enforced by `tools/vo/` & `tests/test_vo_schema.py` (incl. the per-heister ledgers, `voice_lines_vox/big_table_*.csv`)

Run the full quality gate with `python3 tools/check_voice_lines.py` (row-level ledger validation + `tools/audit_intents.py --check` + the VO pytest suite).

- **Relational Option 5 hygiene:** UTF-8 without BOM, LF (`\n`) line endings only, pure RFC 4180 headers with no duplicate column names, explicit `true`/`false` booleans, standardized schemas (`SLOTS_SCHEMA`, `SOURCE_TRANSCRIPTS_SCHEMA`, `CORE_SCHEMA`, `BEARDLIB_SCHEMA`), and strict primary/foreign-key integrity verified offline in `tests/test_vo_schema.py`.
- **No names or Mass Effect terms:** `"Shepard"`, `"Commander"`, `"Commando"`, and `"thermal clip(s)"` are excluded/trimmed from all Hila/Miranda clips.
- **Level matching & bitexact builds:** clips target `-1.5 dBFS` peak (`+12 dB` / `-9 dB` bounds) with `ffmpeg -fflags +bitexact` and pinned ZipInfo timestamps for byte-identical ZIPs.
- **Coverage & gaps:** of Hila's `887` `regular_vox` IDs, `27` are Wwise Vorbis (`fmt 0xFFFF`, skipped on the `.stream` layer and covered by the bundled hybrid BeardLib `<Sounds prefix="rb21">` fallback: `35` `voicelines/mira_*.ogg` takes + `hooks/beardlib_sound_fix.lua` across `12` bark events), `0` belong to removed slots (`85 / 85` slots covered, D138), and `0` are `left_vanilla=true` -> **`860` `regular_vox` + `202` `robbers_mission_gen` = `1,062` `.stream` files** ship. See [the checklist](../docs/pd2-las/in-game-checklist.md) for open in-game checks (including Rust's bank question O1).
