# Shipping Geralt's mission lines: the route question, scoped

**Status: scoped, not built.** This note answers *"why are mission lines missing from the Geralt
pack, and what would it take to ship them?"* It does not change the pack. The recording half is
[`voice_lines_vox/GERALT_MISSION_SHEET.md`](../../voice_lines_vox/GERALT_MISSION_SHEET.md).

## What is missing

Rust has **230 numeric IDs** in `soundbanks/streamed/robbers_mission_gen/`. The active
`Geralt_VO_over_Rust.zip` is now built from the 187 MP3s in `Geralt-Over-Rust VO v2.zip` and ships
185 Ogg Vorbis takes (the 2 event-less `cop.drop` takes ship nowhere) with 117 unique BeardLib
event redirects across 57 shared-slot groups that carry redirects (58 slot groups in the takes
table, one of which — `cop.drop` — ships none) and 30 direct-event groups.
Two direct groups have mission labels (`v50`, `v56`), but those are event-level callouts, not writes
to the 230 numeric IDs; the `robbers_mission_gen` files remain uncovered. That bank has no event
names to redirect by ID.

That is not an oversight in the recording plan — it is a difference in route. `shared/slots.csv`
slots are keyed by **event code** (`f21d_sin`, `v32`), and one clip fills every ID in the slot. A
mission line is keyed by **numeric id** (2265462), one vanilla file each, so the only mechanism that
reaches it is the id-keyed Wwise `.stream` route — the one the Miranda pack already uses.

## The mechanism already exists in this tree

`StreamMod` (`tools/vo/config.py`) has carried `extra_banks: tuple[ExtraStreamBank, ...]` since
D138, and the Hila pack uses it:

| | Hila (Miranda) | Rust (Geralt) |
|---|---|---|
| route | id-keyed `.stream` + hybrid `<Sounds>` | `<Sounds>` `<redirect>` only |
| bark bank | `char_hila` | `char_rust` |
| mission bank | `robbers_mission_gen` | `robbers_mission_gen` |
| mission ids written | **202** | **0** |
| `robbers_mission_gen` ID-keyed takes | 67 over 41 slots | 0 (the 185-shipped v2 pack separately redirects 2 event-level mission-labeled callouts) |

Adding a second `ExtraStreamBank(bank="soundbanks/streamed/robbers_mission_gen", …)` to a Rust
`StreamMod` is the same wiring the Hila pack already does. **No new mechanism is needed.**

## What blocks it — and what does not

**Does not block:** the id → line map. (Both banks, in fact.) The reason D76 leaves the `char_rust` re-key open — Wwise
keeps no names and the Marine pack ships no id list — does not apply here. The mission bank is
already measured from Rust's own archive:

- `shared/reference_audio_inventory.csv` holds **230** rows for `character=Rust,
  archive_folder=robbers_mission_gen`, each with `id`, `member_path`, `uncompressed_bytes`;
- `vo_master/robbers_mission_gen.csv` holds the matching **230** lines (`rust_whisper_transcript`)
  and nothing else — the two id sets are identical;
- the vanilla files are PCM, so `bytes / (rate_hz × 2)` gives the exact duration (checked against
  all 1,085 measured `char_rust` durations to within 1 ms).

So for the mission bank, id → line **and** length are both known today.

**Does block:**

1. **A mission-only pack needs no `char_rust` re-key — and that is the cheap path.**
   `StreamMod.build()` takes one `cuts_csv` and writes that bank; nothing requires the bark bank to
   be in the same pack (the Hila pack proves it: its `char_hila` and `robbers_mission_gen` banks are
   separate members of one pack, but they are independent writes). So a **second** small pack —
   Geralt's mission lines only, ~196 `.stream` files, no OGGs, no `<redirect>`s — ships alongside the
   existing bark pack without touching it, and without closing D76. The alternative (one pack, both
   banks) waits on the `char_rust` ear check. **Mission-only first is the smaller risk.**
2. **A grouping decision for 126 of the 230.** Rust's lines only line up with Miranda's 41
   `mission.*` intents for 104 of them; the other 126 say things her set has no slot for
   (*"Find him!"*, *"There she is"*, *"Kaboom!"*, *"Right"*, *"Okay"*). A `mission.*` table for Rust
   has to be written before the bank can be built, because a take is chosen per **slot**, not per
   id — the same rule as the barks.
3. **Two packs, one mission bank.** `robbers_mission_gen` is shared: 202 Hila ids, 230 Rust, 232
   Sydney, **0 overlap between characters**. Two packs can write it at once without colliding,
   which the `char_rust`/`char_hila` split does *not* guarantee. Worth asserting in the builder
   before it writes.

## The build, if it is picked up

1. A Rust `mission.*` table (`slots` + `takes`) modelled on `packs/hila_miranda/mission_takes.csv`,
   covering the 104 grouped lines now and the 126 decision lines after a curation pass.
2. `StreamMod` config for Rust: `bank="soundbanks/streamed/char_rust"`, `extra_banks=(… 
   robbers_mission_gen …)`, `id_column="id"`. The slot map is **already filled**:
   `packs/rust_geralt/char_rust_ids.csv` holds `1,085` ids over `75` slots, matched to slot
   metadata by `tools/map_char_rust_slots.py`. What D76 leaves open is not the map but whether
   the *game* reads those ids through `char_rust` — an in-game ear check, not an extraction.
3. **A builder has to be written first.** The one this route was designed against,
   `tools/build_character_stream_mod.py`, was pruned in D120, so there is no `--bank char_rust`
   path and no `voices_char_rust` target today. `tools/vo/stream.py` + a `StreamMod` config is the
   whole mechanism (that is how Miranda's pack builds), so the work is a config and a small entry
   point, not a new backend — but it is work, and the mission half cannot ship before the bark half.
4. Either shape works: a second mission-only pack now (recommended — it cannot break the bark
   pack), or one pack with both banks once `char_rust` is ear-checked.

## What is *not* claimed

- The 104 groupings are a **text-overlap lead** (content-word Jaccard ≥ 0.5 against Miranda's
  clips), not a routing decision. One match is not an event match.
- The suggested lines in the mission sheet are the Whisper drafts themselves: a mission callout is
  functional, so the wording is not where the character shows, and a bad draft is a bad take.
- Nothing here has been tested in game. The `.stream` route is verified offline (D138/D139) for
  Hila; it has never been run for a Rust bank.

## Source

`tools/geralt_mission_sheet.py`, `voice_lines_vox/geralt_recording_takes.csv` (shared + mission rows),
`voice_lines_vox/shared/reference_audio_inventory.csv`, `vo_master/robbers_mission_gen.csv`,
`packs/hila_miranda/mission_{cuts,takes}.csv`, `tools/vo/{config,stream}.py`,
the design it was scoped against, `tools/build_character_stream_mod.py` (**pruned in D120**), [D76](DECISIONS.md#d76--geralts-takes-are-re-keyed-to-char_rust-the-map-that-names-the-ids-is-the-one-open-input),
D138, D139.
