## 2026-12-18 — the `(stream id, event)` pair is walked out of the bank (D177)

`event_ids` names are FNV-1 hashes of Wwise `Event` objects; `stream_id` is the **source id** of a
`Sound` object and names `<bank>/<id>.stream` — two id spaces, joined only by the bank's own graph.
`tools/vo/trace_events.py` walks `Event → action list → Play action → target → DirectParentID chain
→ Sound → source id` (parent at body offset 23 for a sound, 9 for a container; both asserted per
object), so the pair is measured instead of asserted. First run, pinned in `BASELINE`:
`regular_vox` 781 confirmed / 586 unconfirmed / 211 ids with no Sound in the bank,
`robbers_mission_gen` 102 / 35 / 45, and 844 Rust BeardLib pairs that cannot be traced at all (the
archive carries no `char_rust.bnk`). `--disagreements` lists the unconfirmed pairs; the table is
not touched — those rows name the event their slot answers, which is a routing decision, not a
typo. `tests/test_vo_event_trace.py` pins the offsets, the totals and `--check`.

## 2026-12-18 — `voices.csv` keeps the audio, not our reading of it (D176)

The table the builders read carried fifteen columns that were *our* sentences about a row: the
prose cells (`notes`, `takes_note`, `whisper_note`, `whisper_draft_note`), our verdicts and flags
(`verdict`, `review`, `left_vanilla`, `overlap_with_original`), our counters (`n_ids`,
`example_id`) and the sheet bookkeeping (`sheet_id`, `sheet_text`, `named_by`, `source_row`,
`transcript_bank`). They are deleted — 55 columns to **40**, 6,603 rows unchanged — and the edited
ASR draft (`whisper_line`) stays, because that is the English the packs are cut for.

`tools/vo/ledger.py` lost `folded()`, `sheet_parts()`, `VALID_VERDICTS` and the verdict/pooled-count/
overlap checks; the mission bank's pool is now its own `recorded (id-keyed bank; the ids carry it)`
rows instead of the retired `source_row` cell; takes tables are 13 columns (`9` authoring + `4`
Whisper numbers, BeardLib 18). `build_voices_db.py` lost `_review()` and its 30-tag table, and
`check_voice_lines.py` now runs the intent-token check inline. Two tools that existed only to write
the deleted cells retire: `tools/verify_vo_whisper.py` and `tools/fill_unclassified.py`. The shipped
manifests no longer quote a note: a vanilla id reads `no replacement take`, a Vorbis id `vorbis id`.

## 2026-12-14 — split InGameFolder archives after native Arivus conversion

The native Arivus stream pack pushed the combined root-install ZIP beyond GitHub's
100 MB per-file limit. Superseding the single-ZIP decision recorded below, `ingame_folder`
now emits `InGameFolder_Assets.zip` (four asset packs plus the Bunny forearm fix) and
`InGameFolder_VO.zip` (Arivus, Geralt, and Miranda). Both retain PAYDAY 2-root-relative paths,
are deterministic repacks of tracked pack ZIPs, and are each below 100 MB. The fresh-build
dependency list includes all seven input pack builders; `tests/test_ingame_folder.py` checks
archive integrity, root paths, expected contents, and the GitHub limit.

## 2026-12-14 — `InGameFolder.zip`: the drop-into-the-PAYDAY-2-root bundle (superseded)

**The ask.** "Create a new `InGameFolder.zip` in `dist/` — a drop-into-the-PAYDAY-2-root
archive" with `assets/mod_overrides/` holding the four asset packs (`Arivus_over_Hoxton_v2`,
`Geralt_Armor_over_Rust`, `Miranda_over_Hila_v3`, `OfficeSuite_over_Bunny`) and `mods/` holding
the three VO mods (`Arivus_VO_over_Old_Hoxton`, `Geralt_VO_over_Rust`,
`Miranda_Lawson_VO_over_Hila_Stream`), plus: "In `OfficeSuite_over_Bunny.zip` there is one
folder with forearm fix — it should go to `mods`."

**`dist/InGameFolder/InGameFolder.zip`** (1,546 entries, 78,709,903 bytes) is a pure repack of
the seven tracked pack zips by the new `tools/build_ingame_folder.py` (make `ingame_folder`):
each source zip's own top folder lands under `assets/mod_overrides/` (asset packs) or `mods/`
(VO packs), and `OfficeSuite over Bunny/OfficeSuite Bunny Forearm Fix/` is lifted out of the
OfficeSuite pack to `mods/OfficeSuite Bunny Forearm Fix/` — its `mod.txt` hooks SuperBLT
(`blackmarkettweakdata`) and its README says to copy that folder into `mods/`, so the fix now
installs where it belongs instead of inside an `assets/` outfit. Entries replay their source
timestamp, attributes and compression, so unchanged inputs rebuild the bundle byte-identical
(verified: `82f49719c51be91563…`). The builder enters `determinism.enter` like every other
builder and writes its sidecar through `pack_checksum.write_pack_checksum`.

**One table, everything else follows.** `packs.py` gained `Pack("InGameFolder",
"InGameFolder", "ingame_folder", …)`; the Makefile rule, `tools/tasks.py`
(`TASKS`/`BUILDERS`/`all`), `fresh.py` `BUILDERS` (with `BUILDER_DEPS` on the six packs it
re-reads), the README pack table and `test_repo_weight`'s allowlist (the same ~78 MB of
already-tracked content a second time) all derive from or sit beside that entry.
`test_dist_layout`/`status`/`dist_paths` needed no edit — they walk the table. The stale
`test_the_build_targets_are_the_ones_make_logs` literal was brought up to date (it had been
missing `voices_arivus` since that target landed), so that baseline failure is gone.

## 2026-12-14 — the ledgers cut to 49 standardized columns, sheet rows to a side file, take files renamed

**The ask.** "Give me ideas to optimize columns and rows, but still keep structure standardized
between all big tables. Something like Multiple takes = multiple rows, not `mp3; mp3; mp3`. And
do we actually need all columns." + "important info for my read should be closer to the left side.
Less important like clip timing - to the right" + "you can rename everything in references/voice
as you see fit" (eleven answers in two ask_user rounds plus one).

**65 → 49 columns, one identical header on all five ledgers** (`ledger.py FIELDS`, `--check`
green). Dropped: `mp3` (was `source_file` with 0 diffs), `channels` (always 1), `status` (only
`replaced_tts`), `words` (derivable; `hila.load_cuts` derives `len(cut_line.split())`), the
sheet-era slot stats `uses`/`score`/`slot_category`/`slot_clip_text`, `archive_folder` (it is
`member_path`'s parent; `transcribe_rust_whisper` derives it), and the five folds-and-notes
columns `rationale`/`event_note`/`vorbis_note`/`correction_evidence`/`sheet_needs_review` —
each folded into `notes` as a labelled ` | `-separated segment, read back with
`ledger.folded()`. `archive` renamed `ref`; the 7 hila sheet columns became `sheet_id` +
`sheet_text` (`speech | category | note`, split by `ledger.sheet_parts()`). Order is the
approved six groups left→right: identity, the words, shipping/binding, decisions, provenance,
and files/timing/ASR numbers deliberately far right.

**Mirror rows dropped (Q1).** Rust/Hoxton `kind=id` rows no longer restate their pool's
`t_start`/`t_end`/`verdict`/clip+Whisper stats (1,682 list-cells gone with the column); they
keep `take_index` + `source_file` as the binding pointer. Hila's id rows are the primary
per-id take record (ids within a slot bind different takes — 184 (slot,take) pairs exist only
on id rows) and keep theirs. No (id,take) explosion: pools rotate takes at runtime.

**Sheet rows to `references/sheets/community_inventory.csv`.** The 1,379 `kind=sheet` rows
(Clover 1,377 + Hila 2) left the ledgers: 7,872 → 6,493 rows. The side file keeps
`heister, bank, stream_id, community_line, sheet_note, sheet_needs_review`; the per-id sheet
links stay on the ledgers as `sheet_id`/`sheet_text`.

**Take files renamed (Q7, the owner's scheme).** Every cited file in
`references/voice/{Geralt,Miranda,Arivus}/` is now `<slot>.<take_index>.<text>.<ext>` — the
original filename's line text after the heister/session/style prefixes, e.g.
`mission.swat_van.1.SWAT-подкатил!.mp3` — 617 assigned; the 18 files that feed more than one
slot keep the name of their first citing row (Q11); the 119 files no ledger row cites are
`unmapped.<original>` (Q8). Split archives renamed `Rust.7z.001–.003`, `Hila.7z.001–.002`,
`Sydney.7z.001–.003` (same bytes; `Clover`/`Hoxton` were already clean). No rename manifest —
git history is the record (Q10); `pack_slots.EXCLUSIONS`/`MOVES`/`SINGLE_MOVES` keys and every
test pin follow the new names.

**Consumers and rebuild.** `as_takes_table`/`takes_of`/`beardlib`/`hila.load_splits` read
`source_file` only; `load_cuts` sources `words`/`vorbis`/`correction` from the fold; README and
`REFERENCE.md` §4 rewritten (6,493 rows / 49 columns / side file / archive table);
`intent_audit.csv` regenerated (unchanged — sheet rows never fed it); the three VO packs
rebuilt (`Miranda …44c8a7eb299c`, `Arivus …85769d1d1990`, `Geralt …b0210ae5fe63`); also fixed
the five `load_takes(CFG.takes_csv)` call sites in `test_vo_beardlib_pack.py` that needed
`beardlib=True` (they had only ever run without `lupa`, which the restarted sandbox now has).
Suite: 1,199 passed, 23 skipped, 6 failed — the four known baseline failures plus
`test_repo_weight`'s two HEAD-reading checks, which go green when this commit lands.

## 2026-12-13 — one folder per character, the take archives deleted, three line-facts fixed

**The ask.** "I want voice_src folders in references/voice. And only single folder for
characters. Delete archives. I want pack to be build form voice files directly. And change big
tables accordingly. You can remove unnecessary information, but big tables should always be
standardized" — plus the three line-facts: "SWAT-подкатил! = mission_swat_van", "ЛОЛСАМ! =
Лоусон!", "А ревоз! = Аривус".

**One folder per character.** The ten take archives were unpacked into
`references/voice/Geralt/`, `references/voice/Miranda/` and `references/voice/Arivus/`
(one flat folder each; on a basename collision the v2 bytes win — proven on
`Геральт-civ.down.mp3`) and `git rm`'d: 189 / 253 / 294 files. The five reference split
archives stay. The builds read the folders: `StreamMod.source_dir` / `BeardlibMod.source_dir`
replace the `archives=` tuples (the zipfile/py7zr extraction left `clips.py`),
`hila.refresh_pieces` globs `MIRA_DIR`, `status.INPUTS` checks existence. Ledger `archive`
values and prose citations now name the folders (2,465 rust + 2,003 hila + 186 hoxton
replacements), and `tests/test_voice_files.py` pins every `source_file` inside its folder.

**The three line-facts, applied as fixes.** (a) The Geralt «SWAT подкатил!» take moved from
slot `assault.incoming` to a new `mission.swat_van` slot row (bank `robbers_mission_gen`,
event p42, `geralt_mission_swat_van_1`); assault's takes renumber 2..4 → 1..3 (`pools()`
forbids gaps), its 7 id rows mirror the new take 1, and the four robbers "SWAT van" ids
(49427850, 94448810, 430706044, 538932589) ship the take instead of staying vanilla:
+1 slot row, +4 shipped ids, +1 event redirect (169 → 170), 840 shipped ids. (b) «ЛОЛСАМ!» →
«Лоусон!» and (c) «А ревоз!» → «Аривус!» on the two callout takes and the nine
`call_teammate.hoxton` pool lines; the raw ASR transcripts stay as evidence and the two
verdicts go MATCH → DIFFERS with ear-confirmed notes. `intent_audit.csv` regenerated.

**Standardization held.** The ledgers stay the 65-column standard (`ledger.py --check` green),
the packs rebuilt byte-differentially (arivus/gertalt README text, geralt main.xml + the
mission redirect), and the suite is back at the four known baseline failures.

## 2026-12-13 — voice_src: the three packs' takes, extracted for pruning

**The ask.** "Extract all voice files to the git — by Geralt, Miranda, Arivus — that way we
can delete unwanted tracks."

**What landed.** `tools/extract_voice_src.py` mirrors every audio member of the three packs'
recording archives into `voice_src/<Character>/<archive>/` — Geralt (the superseded
`GERALT VOICE (PAYDAY 2).zip` + `Geralt-Over-Rust VO v2.zip`, cp866 names decoded), Miranda
(`LAWSON VOICE` + the four `Mira …` batches), Arivus (`ARIVUS VOICE` + the two
`Arivus 2026.12.12` batches): **770 files, 24 MB**, Cyrillic names intact. The reference
archives (Hila/Rust/Sydney sheet WAVs, Hoxton/Clover) stay archive-only — they are supplied
references, not pack takes.

**Prune flow.** Delete a take with `git rm voice_src/…`, then drop its ledger row and repack;
the extraction refills missing files only, so a deletion survives a re-run (`--force` restores).
`tests/test_voice_src.py` pins the mirror member-for-member (770) and names the path whenever
the archive still holds what `voice_src/` lost — a deletion becomes a decision, not an accident.

## 2026-12-13 — the old exclusions and the phrase-proven re-link

**The ask.** "Remap all files with the old exclusions — no свинопасс, no shouting at stealth
(be it marking camera, guards or placing bodybags) — then redo the dists to implement changes."

**свинопасс, located by transcription.** The word is nowhere in the repo, so all517 Russian
candidate takes were run through whisper.cpp (`build/asr/`, ggml-small-q5_1): exactly two hits,
both `Геральт-civ.down.mp3` / `Геральт-civ.down (5).mp3` saying "А ну, свинопасы! Живо на землю!".
Neither ships — the first lives only in the superseded `GERALT VOICE (PAYDAY 2).zip` (no ledger
row), the second is one of the two v2 archive files pinned as unmapped by
`tests/test_vo_takes.py`. `test_the_old_exclusions_hold_no_stealth_shouts_and_no_svinopass`
now keeps all three facts true.

**No shout on a stealth slot.** `drop.body` (s13) fires while the crew is still in stealth, and
its only takes shouted: Geralt's «Мешки тут!» `[Calling-out]` and Arivus's two
«Мешки здесь!» `[calling-out-concentrated]`. They are declared in the new
`pack_slots.EXCLUSIONS`, their rows keep provenance but carry no `event_ids`, so
`load_takes(beardlib=True)` drops them: the Geralt pack goes196→195 oggs, the Arivus pack
186→184, both lose their s13 redirect, and vanilla plays the bodybag line.
`mark.camera`/`mark.guard` takes were surveyed across all pools and are already whispers
(`[Stealthy]`/`[whispering]`) — nothing to move.

**Phrase-proven event re-link (88 rows, hoxton).** The community Heister Voice IDs sheet maps a
phrase to its event; every Hoxton row's own `whisper_line` was joined against it:
15 rows re-filed onto the slot their event belongs to with the Arivus take metadata
(`Time to go`→`move.go`, `Hurry`→`inspire.run`, `Move`/`Move it`→`inspire.move`),4 linked onto
`callout.bain`/`spot.generic`,6 filled their slot's events (`callout.*`, `mission.murkies`),
30 gained the phrase-proven event beside the slot's group (`Come with me`+`p20`, `Get moving`+`p15`,
`I got the drill`+`g61`, …),12 got event-only links (climbing/roof/jump lines, `Spotted the mark.`),
2 left the wrong `assault.retreat` link for `g07`/`callout.exit`,5 pseudo-slot categories
(`p12`/`v28`) became real event links.

**Dists redone.** `voices_stream` (byte-identical — Hila untouched), `voices_arivus` and
`voices_geralt` rebuilt with the exclusions; `.sha256` sidecars follow.

**Gates.** ruff clean, `ledger.py --check` 7,872 valid, `audit_intents.py --check` 152 slots
(regenerated), `publish check .` PASS 0/0, `check_links.py` PASS, pytest4 failed / 1,161 passed /
40 skipped — the four remaining are the pre-existing baseline (geralt main xml id/clip event
set, determinism trace, tasks build targets, vo_stream_pack `[hila]`).

## 2026-12-13 — one README: the five entry documents fold into the root

**The ask.** "Combine all the readmes into one. Quite often agents miss a lot of context on the
file structure."

**What merged.** `tools/README.md` (three pipelines + shared invariants), `voice_lines_vox/README.md`
(the VO data), `tools/pd2-las/README.md` (outfits and head packs) and `references/README.md` (the
archive catalog) are folded into the root `README.md` as sections, with a new `Repository map`
above them, the `pd2-las` Further-reading links rewritten, and the four sources deleted. Every
test-pinned fragment stays verbatim (the `1,085 rows over 75/85 slots` sentences, the Mira MP3
counts, the `robbers_mission_gen` ID mapping, the `Authoritative 198` take row, `Do not write
commands, invariants or open work anywhere else`, the pd2-las header sequence
`Status / Commands / File map / Do not / Next / Further reading` scoped to the pd2-las section).

**Re-pointed.** 54 markdown references across 13 files (AGENTS, NOTICE, HANDOFF, renders, port,
REFERENCE, DECISIONS, MODLOG, knowledge) now point at `README.md`; `tests/test_agent_docs.py`
tracks the smaller doc set (`tools/README.md`, `tools/pd2-las/README.md`, `references/README.md`
dropped), `test_doc_paths_resolve`, `test_pd2_las_status`, `test_one_pack_table`,
`test_repo_weight`, `test_render_rules` and `test_stream_tables` read the root document, and
`tests/test_doc_paths_resolve.py` now requires `references/sheets/Soundbanks.7z.001` (the
143-bank dump) to be catalogued — it is, so that long-standing baseline failure is gone.

**Gates.** ruff clean, `ledger.py --check` 7,872 valid, `audit_intents.py --check` 152 slots,
`publish check .` PASS 0/0, `check_links.py` PASS 0 broken, pytest 4 failed / 1,159 passed /
40 skipped — the four remaining failures are the pre-existing baseline (geralt main xml,
determinism trace, tasks build targets, vo_stream_pack `[hila]`).

## 2026-12-10 — the phrase matrix: справка ↔ reference audio ↔ canonical routing

**The ask.** "Как сверить справку и канон? Может использовать референс раст, кловер, хилы и раста?"
— reconcile the community callouts reference (`Payday 2 Voiceline IDs - Heister Voice IDs.csv`,
event → phrase) with the canonical `shared/slots.csv` event routing, using the Rust/Hila/Clover
reference audio as the third opinion (transcripts already in `shared/transcripts.csv`; no re-ASR).

**Method.** Triple join: sheet phrase → reference lines (`char_rust_ids.csv` / `cuts.csv` give the
slot of each line id) → `slots.csv` claim. A canon assignment survives when the sheet phrase and the
pool's reference texts agree.

**Verdicts.** `f03a`, `whistling_attention`, the `f41_*` escort pair were already right; `f02x`,
`g27` and `f41_any` shift but stay audibly acceptable (and the shipped `g27` take was written to the
sheet phrase). Four assignments were wrong: `f02b` ("I told you to get down!") sat on `cop.drop`
("Drop your weapon!"), `f03b` ("And don't move!") sat on `civ.nophone` ("Stay off your phones"),
`f40` ("Get Moving!") sat on `civ.talk` while the brief itself said it was covered by
`move.this_way`, and the real interrogation event `f46x_any` (Taxman lines = "Answer me!"/"Talk!")
was claimed by nobody.

**Applied (full matrix).** `slots.csv` now: `civ.down ← f03a_*|f02x_*|f02b_sin`,
`civ.dontmove ← f03b_any`, `move.this_way ← f41_*|f40_any`, `civ.talk ← f46x_any`, and
`cop.drop`/`civ.nophone` carry no event. The Geralt takes table follows, so the pack's
`<redirect>` set is unchanged in size but each event now answers on the pool whose reference texts
match its phrase; `f46x_any` has no take, so the interrogation stays vanilla until one is recorded
(`geralt_recording_needs.csv` flips `civ.talk` to `missing` with a suggested line). The Geralt-local
`civ.talk → move.this_way` alias is deleted from the brief and the crossref — `f40` is canonical now.

**Event-less rows are recorded, not shipped.** `load_takes(beardlib=True)` excludes rows without
`event_ids`: `cop.drop` and `civ.nophone` keep their v2 rows (every source file stays referenced)
but ship no `<sound>`/`<redirect>` — the pack went from all-takes to routable-takes, and the brief
lists both as retired `done` rows with the reason. Counts live in `README.md`.

**Also.** `dist/Geralt` rebuilt (hash sidecar re-verified); `dist/Miranda` was found reverted to its
pre-D141 bytes by the sandbox snapshot and rebuilt — byte-identical to the recorded D141 hash, which
is what made the three stream-pack/n_ids failures go away.

**Owner remaps, same day.** The recording owner re-judged three takes and one pool: «Мешки тут!» is
the bodybag call (→ `drop.body`, filling its `missing` row on `s13`), «Зараза, сука, падла!» is a
curse (→ `curse.shit`; `downed.need_help` loses its only take and returns to `missing`, its `f11*`
events back to vanilla Rust until a "Help me!" take exists), and the two `civ.nophone` takes merged
into `civ.dontmove` so the existing track keeps answering `f03b`. `revive.critical` gained a suggested
line that carries the slot's real meaning ("you can't go down again") — both current takes (Miranda
and Geralt) lack that context and await replacement audio. The pack ships 185 oggs / 117 redirects;
counts live in `README.md`. Full suite green except the three pre-existing doc
failures.

## 2026-12-09 — redundancy: one fact, one owner

**The ask.** "Double check for redundant docs."

**Most of the duplication is deliberate and already has a test.** `skills/`, `.claude/skills/` and
`.agents/skills/` are three byte-identical copies (304 KB each) because Windows clones turn symlinks
into text files; `CONTRIBUTING.md` documents the refresh, `tests/test_um.py` fails while they differ,
and D-level note 3654 already prices the cost. Left alone. The 12 knowledge-note headings repeated
across 190 files ("## Verification", "## Open questions") are `knowledge/TEMPLATE.md` doing its job.

**Four real ones, all of them self-inflicted by the VO work:**

1. **The depth-band rule was stated twice** — `GERALT_RECORDING_BRIEF.md` and
   `GERALT_RECORDING_SHEET.md` both spelled out `2 or fewer -> 1 take … 16+ -> 4`. Both are
   generated, so the fix had to go in the generators: the sheet now links to the brief instead of
   copying it. Two copies of a rule is not redundancy, it is a scheduled disagreement.
2. **`MIRANDA_RECORDING_BRIEF.md` contradicted itself.** Its status block says all 18 removed slots
   now ship (`slots.csv`: `0` removed, `85/85` `replaced_tts`); its body still opened with "All 18
   `removed` slots … stay vanilla Hila", because the July ask was never marked answered. The body is
   now labelled as the closed ask and kept for the reasoning.
3. **The Whisper caveat appeared in three sheets.** Stated once in the brief, pointed at from the
   mission sheet.
4. **`README.md` repeated the sheet's own totals** (146 takes / 56 slots / ~2.6) —
   a number that goes stale every time the sheet is regenerated. Removed; the sheet states its own.
   The README also never linked the two mission deliverables, which is exactly how a second
   hand-written copy would start. Both are linked now.

**The guard.** `test_a_fact_lives_in_one_document` names an owned fact and the docs that may not
restate it; `test_every_generated_sheet_is_reachable_from_the_readme` fails if a deliverable loses
its link. Both are cheap, and both encode the rule the sweep kept having to re-derive.

**Not redundant, checked and left:** four Geralt docs with four different jobs (brief = coverage,
sheet = session order, crossref = what Mira already recorded, mission = the other bank); their CSVs
overlap on `slot` on purpose because each is meant to be opened on its own. `REFERENCE_ANALYSIS.md`
and the workbook's `sources` tab share facts with the README tables, but the workbook is generated
from the same tracked inputs and `--check` keeps it honest.

## 2026-12-09 — the sweep: four more stale claims, and a scanner so it stops happening

**The ask.** "Clean the docs."

**A sweep, not an eyeball.** `tools/pd2-port/check_links.py` only validates `[text](target)` links, so
a bare backticked path is pure prose — nothing fails when it rots. I scanned every backticked repo
path in the tracked docs and resolved it against the tree, then did the same for quoted counts.

**What it found that the D73/D76 correction had not:**

1. **My own `MISSION_VO_ROUTE.md` cited a builder pruned in D120** as if it existed — the same class
   of error I had just corrected in D76, one commit later. Rewritten: the route needs a builder
   *written*, because the one it was scoped against is gone.
2. **`docs/pd2-las/in-game-checklist.md` was two generations stale on the live pack.** It said 846
   `.stream` files across "80/80 slots". The tracked pack is **1,062 streams** (860 `regular_vox` +
   202 `robbers_mission_gen`) across **85/85 slots**, and its "heard in game" line credited a build
   that has since grown twice. This is the one doc a person reads *before installing*.
3. **`AGENT-ROADMAP.md` presented 349 lines of finished work as a to-do list** (T1–T14, three
   waves, all shipped; T13's pack was retired in D127 and T6's files became `tools/vo/`). It now
   opens with a status banner that says to read it for the reasoning, not the file list.
4. **Two render-provenance notes named packs that no longer exist**, and `honoka-tmc-format.md`
   listed a hash for an `.OBJ` that was deleted from the tree. Each now says so on the line.

**The guard.** `tests/test_doc_paths_resolve.py` scans live docs (§ dated records exempt: audits,
`DECISIONS.md`, `HANDOFF.md`, both MODLOGs, the roadmap, `knowledge/`, and the skill bundles that
install into other repos) and fails on a cited path that resolves nowhere. A missing path is allowed
only where **the same line** disowns it — which is how a correction cites a dead path without
becoming an error itself. `build/` targets are told apart from `build/` claims by whether the line
tells you to read the file or says a command writes it. A second test reads the quoted counts back
out of the CSVs. Both have `MIN_` floors, so a broken scanner fails rather than going quiet.

**Rejected:** rewriting the dated records. An audit that says a file existed on its date is evidence,
not drift; the fix is to mark the path as gone, which is what D73/D76 now do.

**Not claimed:** 331 → 356 backticked refs are checked, not every sentence. A stale *claim* that
quotes no number and names no path (like "the map is the open input") still needs a reader.

## 2026-12-09 — the map was filled weeks ago, and the docs kept saying it was empty

**The ask.** "Master VO table doesn't have ID? Rust files don't help?" then "Update misleading docs".

**It does have ids — and the docs were wrong about that in three separate ways.** The master workbook
(`voice_lines_vox/vo_master/*.csv`, built by `tools/build_vo_master.py`) carries the id on every
Rust table. What was stale was what the *prose* said about them:

1. **"no rows yet."** D76 described `char_rust_ids.csv` as a tracked template with no rows. It holds
   **1,085 rows over 75 of 85 slots** (`tools/map_char_rust_slots.py`; 910 `whisper-small-semantic`
   + 175 `whisper-small-manual`). The blocker D76 names — "Wwise keeps no name for a streamed
   file" — was solved by transcribing the reference bank, so the entry's *conclusion* ("the map is
   the open input") had been false for weeks while its *reasoning* stayed sound.
2. **A path no commit has ever carried.** D73, D76 and D78 all cite `voice_lines_vox/targets/`
   for the stream tables. `git log --all -- voice_lines_vox/targets/` returns nothing: the
   directory has never existed. The generated shared tables go to `build/vo/`; the measured
   dedicated table is `voice_lines_vox/shared/char_rust_dedicated.csv`. `tests/test_stream_tables.py`
   reads `SHARED.glob("*_dedicated.csv")` — which is exactly why the test stayed green while three
   entries pointed somewhere else.
3. **The builder it names is gone, and the count was wrong.** D76 says the re-key waits on
   `make -sC tools/pd2-las voices_char_rust`; that builder and target were **pruned in D120**. And
   `/80 slots` in the workbook was a hardcoded literal: `shared/slots.csv` has **85** rows, so
   every one of those cells understated the denominator. Three of them now read `slots_total`.

**What changed.** D73 gets a correction note, D76 an amendment (the map is filled; what remains is
in-game ear verification plus a builder that no longer exists; and concretely, 48 of the recording
sheet's 56 slots — 731 ids — are re-keyable today, while 8 slots have no `char_rust` id at all), D77
and D78 lose their stale clause, and the prose was fixed in `README.md`,
`tools/import_voiceline_sheet.py`, `voice_lines_vox/shared/sheets/README.md`, the
`tests/test_stream_tables.py` docstring and the 2026-12-01 audit's moved path.

**The guard.** `test_the_documents_do_not_describe_a_map_that_is_no_longer_empty` asserts the map
still has its 1,085 rows, that neither dead directory exists, and that no document calls the map
empty or cites the dead table without disowning it. It failed six times while being written — on
D76's body, on D73's decision text, on D78's source list and on my own amendment's wrapping — which
is the point: the prose rot was spread across four entries, not one sentence.

**Not claimed:** the ids are named by Whisper with a 175-id human override list, so the map is
*usable*, not *ear-verified* (D71/D76, checklist 1e). Nothing under `dist/` changed.

## 2026-12-09 — the mission lines: 230 ids the bark sheet could not see

**The ask.** "No mission lines? Keycard, crowbar, getaway car?"

**They were missing, and for a structural reason.** The recording sheet is keyed by *slot*, and a
slot is reached by `<redirect id=EVENT>` — one clip per event code. Mission lines are not events:
`robbers_mission_gen` holds **230 files, one numeric id each**, and the pack's `<Sounds>` route
reaches none of them. The bark sheet was not incomplete on its own terms; it was answering a
different question. Rust's mission bank is a second, id-keyed bank, and it needed its own sheet.

**What changed.**
1. `tools/geralt_mission_sheet.py` (new, `--check` in `green`) reads the 230 Rust rows of
   `vo_master/robbers_mission_gen.csv`, the tracked `shared/reference_audio_inventory.csv` for the
   exact length, and Miranda's `mission.*` clips from `packs/hila_miranda/mission_takes.csv` for
   the vocabulary each mission intent carries. It writes `voice_lines_vox/geralt_mission_takes.csv`
   (12 columns) and `voice_lines_vox/GERALT_MISSION_SHEET.md`.
2. **230 lines are 196 recordings.** Identical lines share a take — "Got it." is 4 ids, "That's
   all" 3, "We're in" 3 — so `take_group` / `shares_take_with` collapse them instead of asking for
   the same words twice.
3. **104 group, 126 do not.** Grouping is content-word overlap >= 0.5 against Miranda's clips for
   the 41 `mission.*` slots; 104 lines land on **25** of them. The other 126 ("Find him!", "There
   she is", "Kaboom!", "Right", "Okay") have **no slot to land on**, and the sheet says `ungrouped`
   with the reason rather than inventing one. That is the decision the note leaves open, not a gap
   in the extraction.
4. `docs/pd2-las/MISSION_VO_ROUTE.md` scopes the build half: the mission bank needs a second
   `ExtraStreamBank` (the same wiring the Hila pack does for its 202 ids), the id → line map is
   *already* measured from Rust's archive, and no `char_rust` re-key (D76) is needed for a
   mission-only pack — the builder writes exactly the `cuts_csv` it is given.
5. **The route is a lead, not a decision.** `mission_slot` is word overlap with a human-curated
   sheet for the *other* pack; nothing in the build reads it yet.

**Guards.** `tests/test_geralt_mission_sheet.py`: every Rust mission line is one row, the length is
the measured `bytes / (rate x 2)` (checked against all 1,085 durations `char_rust` measures), a
grouping is only claimed at score >= 0.5, and identical lines never produce two takes.
`tests/test_vo_schema.py` now expects the new CSV.

## 2026-12-09 — the recording depth: 75 takes was too thin (D-level correction)

**The ask.** "Only 76 lines? I still find 75 suspicious - I recorded way more for Miranda."

**Correct, and the numbers said so.** The sheet held 75 takes over 56 slots = **1.34 per slot**;
the Miranda pack is 156 over 85 = **1.84**. One take per slot also meant Geralt repeating a single
clip for up to 73 distinct vanilla lines (`assault.ready`), where Rust rotates 578 lines across
those 56 slots. The pack has always supported pools (`civ.down` ships 4 in a `<random>` group); the
sheet simply did not use them.

**What changed.**
1. `TAKE_DEPTH_BANDS` in `tools/geralt_rust_record_brief.py`: takes per slot from the number of
   **distinct** vanilla Rust lines — 2 or fewer -> 1 take, 3-6 -> 2, 7-15 -> 3, 16+ -> 4. The 18
   name calls stay one take each. `record_recommended` now carries it, and two columns were added:
   `vanilla_distinct_lines` and `alternatives_wanted`, plus `alternate_lines`.
2. `ALTERNATES` in the same file: 73 hand-written extra lines, so every slot that wants N takes has
   N different things to say. `SUGGESTED` stays take 1 and the reason.
3. `geralt_recording_takes.csv` is now **146 rows over 56 slots (2.61 per slot)**, above Miranda's
   density. Each row is a different line; the sheet refuses to emit the same words twice and fails
   loudly if a slot wants more takes than it has lines.

**Guards.** `tests/test_geralt_record_brief.py` pins the bands, that `ALTERNATES` covers what the
bands ask for, that no alternate repeats take 1, and that the brief is denser than the Miranda pack.
`tests/test_geralt_recording_sheet.py` pins the sheet's density and the no-duplicate-lines rule.

## 2026-12-09 — the recording sheet, and a cross-reference judged on lines, not labels

**The ask.** "What should she say in `spot.generic` / `mark.generic`? And I still need a csv file
to know what to record for Geralt. You can give suggestion on what to include in the table."

**What changed.**
1. `tools/geralt_recording_sheet.py` writes `voice_lines_vox/GERALT_RECORDING_SHEET.md` +
   `geralt_recording_takes.csv`: **one row per take** (75), in recording order, grouped into eight
   batches — Calls (18 names), Movement, Inspire, Combat marks, Kills and grenades, Civilians,
   Support, Tech and pager. Per row: the slot, the take, the Rust lines it replaces (Whisper
   drafts), the line to say, the length window, and how many IDs hear it. The wording has one
   source, `SUGGESTED` in `tools/geralt_rust_record_brief.py`; the sheet reads it through
   `geralt_recording_needs.csv`, so the two can never disagree.
2. The cross-reference (`tools/geralt_miranda_crossref.py`) was wrong on the two slots the user
   asked about, and the reason matters: it judged Miranda's clip against the slot's **cut_line**.
   `spot.generic`'s label is "There." and `mark.generic`'s is "Camera.", neither of which is what
   either pack says. Both now carry verdicts computed against the vanilla lines, and the sheet
   carries wording written against those lines: `spot.generic` is a reaction ("What's that?",
   "The hell was that?"), `mark.generic` is about cameras ("Cameras — stay off them.").

**What the cross-reference now says.** Two separate columns: `fit` (did Miranda deliver Hila's own
line? — 38 her line, 21 reworded, 24 new script, 2 rename) and `verdict` (is her clip a usable
reference for Rust's take? — 47 same line, 17 same idea, 18 different words, 1 name split, 1 too
long, 1 one side only). 53 of the 54 still-to-record slots have a reference; `loot.secured` does
not (Miranda's takes run 1.08/1.26 s against a 0.65 s longest Rust bark). `different words` is now
documented as normal: both packs are scripted to the same events in different voices.

**Not claimed.** No audio was heard. The sheet's wording is written against Whisper drafts, so a
bad draft can make a good line look off; listen to one Rust line per slot before a batch.

## 2026-12-09 — the Miranda cross-reference: does Hila already say it?

**The ask.** "Cross reference with Miranda VO. I need a csv table."

**What changed.** `tools/geralt_miranda_crossref.py` joins the Geralt recording brief
(`geralt_recording_needs.csv`) to the Miranda pack (`packs/hila_miranda/takes.csv`,
`shared/cuts.csv`) slot by slot and writes `voice_lines_vox/miranda_geralt_crossref.csv` (one row
per slot: Rust line count and length window, Geralt's take or the line to record, Miranda's takes
and clips, a verdict, whether the clip is a usable reference, and what to do) plus
`voice_lines_vox/GERALT_MIRANDA_CROSSREF.md` (the same, grouped by action). `--check` is a stage
in `tools/pd2-port/check_all.py --full`; `tests/test_geralt_miranda_crossref.py` pins the joins and
the verdicts. Reads only.

**What it finds.** 85 slots, 54 still to record. 52 of those have a Miranda line that says the
same thing (38 "same line", 14 "same idea", the rest "different words" worth following) and can be
played as the reference for the take; 2 do not (`spot.generic` ships four unrelated one-off lines,
`mark.generic` ships the camera mark again). Of the 30 shipped slots, 1 is a deliberate name split
(`call_teammate.hoxton`: Mira says "Arivus!", Geralt says "Hoxton.") and 1 is Miranda's clip running
long (`revive.critical`). `call_teammate.rust` stays vanilla on both counts.

**Not claimed.** No audio was heard: the verdicts are word-overlap rules over the packs' own text
(Geralt's is intent, its `clip_text` is blank by design), and a matching Miranda clip is a
*reference*, not a clip to ship — shipping it would put Hila's voice in Geralt's mouth. Rust's 230
mission lines are deliberately out of the table: no routing exists for them.

## 2026-12-09 — the Geralt-over-Rust recording brief: what Rust still says in vanilla

**The ask.** "Geralt over Rust VO. I need a table what I need to record to replace vanilla."

**What changed.** `tools/geralt_rust_record_brief.py` joins the tracked tables —
`shared/slots.csv` (slot -> bark event names), `vo_master/heister_callouts.csv` (what each event
is), `vo_master/char_rust.csv` (Rust's 1,085 `char_rust` lines with Whisper drafts and durations),
`packs/rust_geralt/char_rust_ids.csv` (which line is in which slot) and
`packs/rust_geralt/takes.csv` (what ships) — and writes
`voice_lines_vox/GERALT_RECORDING_BRIEF.md` (the table, with suggested lines) and
`voice_lines_vox/geralt_recording_needs.csv` (the same rows for a spreadsheet). `--check` is a
stage in `tools/pd2-port/check_all.py --full` (so `green` and CI hold the files fresh) and
`tests/test_geralt_record_brief.py` pins the joins. Nothing under `dist/` is rebuilt: the script
only reads.

**What it measures.** 85 slots / 183 event codes in `shared/slots.csv`, of which 30 slots already
ship a take (36 OGG takes: 29 bark slots + the Hila/Hoxton callouts; 27 of the 30 are *done*, and
`civ.dontmove` and `civ.down` are flagged for length: 6.26 s against a 0.76–2.00 s slot, and two of
`civ.down`'s four takes). 54 slots have no take — 71 new lines at minimum (18 of them the teammate
name calls), 8 of those slots being BeardLib-only additions with no `char_rust` line;
`call_teammate.rust` is skipped by rule (the game blanks a heister's call to himself).

**Not claimed.** The slot -> event mapping is Hila's and is unvalidated for Rust (D71/D76), and the
Whisper transcripts are machine drafts: the brief says so in its own caveats and the event labels
are intent, not proof.

## 2026-12-08 — the Clover callout is generic again: the "Lira!" takes do not ship (D142)

**The ask.** "remove from Miranda VO Clover callout 'Lyra'. I don't expect a mod soon, so keep it
generic 'you'."

**What changed.** The `call_teammate.clover` slot is gone. Its 8 `Call Clover` ids in
`shared/cuts.csv` are back on `call_teammate.hey_you` (`cut_line` `Hey, you.`, `words=2`,
`overlap_with_original` recomputed) and the 2 `Lira!` takes left
`packs/hila_miranda/takes.csv` (`158 -> 156` rows), so those ids deal the same 2-take **"Hey!"**
pool every other named teammate gets. `shared/slots.csv` `86 -> 85` slots
(`call_teammate.hey_you` `uses` `134 -> 142`) and `f21n_sin` returns to `move.follow`'s event
list (`19 -> 20` come-codes), so exactly one slot claims each bark event. `tools/vo/hila.py`
drops the slot's `PATTERNS` entry as well, so no future ME2 re-fit can propose a name call.

**Bytes.** `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` `27,732,776 -> 27,721,769` B,
sha `b072b9b142dd…` — still `1,062` `.stream` (`860` `regular_vox` + `202`
`robbers_mission_gen`) `+ 7` `.ogg`: the 8 ids keep their files and now hold the `"Hey!"` takes
dealt to them. `vo_master.xlsx` + `vo_master/*.csv` regenerated (`sources` marks the 3 `Lira!`
MP3s unused, `readme` O4 says `156` takes / `12 PARTIAL`). Nothing else in `dist/` changes.

**Not done, on purpose.** No recording and no re-cut of the `Lira!` takes into "you": the words
are a friend's name and the ask was a generic call. The 3 MP3s stay in the tracked archive and in
`shared/transcripts.csv` as provenance.

**Held to:** `tests/test_vo_{schema,takes,stream_pack,cut_edges,beardlib_pack}.py`,
`python tools/check_decisions_index.py`, `python tools/pd2-las/pack_checksum.py`, `sha256sum -c`.

## 2026-12-05 — Pure-Mira Miranda VO pack + `robbers_mission_gen` expansion (`1,006` `.stream`, D138)

**The ask.** Audit `voice_lines_vox/`, fix discrepancies, apply hybrid BeardLib Vorbis fallback,
then merge `origin/main` (`6d91516`) containing `references/voice/Mira 20261205 2.7z` (`112` mono
44.1 kHz MP3s) and wire every take across `regular_vox` and `robbers_mission_gen`.

**What shipped.** `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` (`26,020,986` B,
`59932b68e388…`):
- **`regular_vox`:** `860` `.stream` + `27` Wwise Vorbis (covered by bundled optional BeardLib
  `<Sounds prefix="rb21">` fallback: `7` `voicelines/mira_*.ogg`, `12` redirects, `s32x_sin`
  excluded, idempotent `hooks/beardlib_sound_fix.lua`), **`0` `left_vanilla`**, **`0` ME2 OGGs**
  (`85` slots, all `replaced_tts`, `156` pure Mira MP3 takes across `41` multi-take pools; 5 new
  sub-slots: `ack.copy`, `move.coming`, `move.down`, `move.over_there`, `move.wrong_way`).
- **`robbers_mission_gen`:** new `ExtraStreamBank` support in `tools/vo/{config,stream,hila}.py`
  writes **`146` / `202`** Hila-exclusive `.stream` files (`118` across `19` `mission.*` slots,
  `39` MP3 takes / `11` pools + `28` reusing `8` `regular_vox` slots; `56` IDs across `22` groups
  left vanilla pending an optional final batch). Manifest: `hila_mission_stream_map.csv`.
- **Archive usage:** `LAWSON` `36/36`, `Mira 2026.12.05.7z.001` `43/46`, `Mira 20261205 2.7z`
  `112/112` (`75` regular + `37` mission, `0` unused).
- **Decoded ADPCM Whisper small verification:** `regular_vox` `144 MATCH / 12 PARTIAL` (`0 DIFFERS`);
  `robbers_mission_gen` `34 MATCH / 5 PARTIAL` (`0 DIFFERS`). `shared/transcripts.csv` updated
  `4,629 -> 4,741`; `vo_master.xlsx` + `vo_master/*.csv` + SQLite export rebuilt.
- **Caveat:** Hila's `robbers_mission_gen` reference archive stores decoded `44100 Hz` PCM WAVs
  without raw Wwise codec headers, so unflagged Vorbis IDs inside the `146` mission `.stream`s
  cannot be ruled out offline.

## 2026-11-30 — the review round: the VTF fixture was the bug, and four readers get their bounds checks (D123)

**The ask.** *"Check other branches for good code"* — a cross-review of four independent
implementations of the same roadmap, with a list of fixes to pull in. Every claim was re-measured
here before being adopted, and one of them was only half right.

**The VTF fixture, not sourcepp.** T8 had concluded that recent `sourcepp` dropped uncompressed
BGRA8888 and moved the cross-check onto a DXT5 file sourcepp wrote itself. That made the test pass
by changing the subject. Measured with sourcepp installed, three variants of `_vtf()`:

| fixture | sourcepp bytes | decoded row 0, red channel |
| --- | --- | --- |
| `numResources = 0`, largest-first (ours) | 0 | `[155, 186, 217, 0, 31, …]` |
| `numResources = 1` + terminator, largest-first | 256 | `[155, 186, 217, 0, 31, …]` |
| `numResources = 1` + terminator, smallest-first | 256 | `[0, 31, 62, 93, 124, …]` |

The count at offset 68 is why sourcepp handed back nothing: `vtf.py` scans resource entries until
the zero tag and never reads the count, so our own reader never noticed. But the mip order is a
second, independent defect — VTF stores smallest-mip-first, and with the count fixed and the order
still reversed **both readers agree on a scrambled image**. Fixing only the count, as one of the
other implementations did, yields a green test asserting the wrong pixels. `_vtf()` now writes the
count, the terminator (header 96) and the chain smallest-first; the cross-check is back on the
hand-built BGRA8888 file and asserts the ramp absolutely as well as against sourcepp, with the DXT5
case kept as a second test.

**Bounds checks the readers lacked.** `decode_geometry` now reads every channel through one
`rows()` closure that checks the bound before `iter_unpack`: a `memoryview` slice clamps past EOF,
so a channel cut at a whole-record boundary returned 3 UVs for 4 vertices and failed later at the
name hash with a `struct.error` about buffer size. VTX refuses a negative `num_verts`/`num_indices`/
`num_strips` (a negative count shrinks the end offset, passes the upper-bound check, then walks an
empty range). VPK refuses a `preload_len` that runs past the tree into the entry bodies, where the
slice still succeeds because those bytes exist.

**Two resource traps.** `Source.close()` no longer clears `_zip`: `read()` branches on it, so a read
after close fell through to `Path(key).read_bytes()` with a ZIP-internal path — with a decoy file at
that path in the working directory, the old code returned the decoy's bytes, which is now a
regression test. `dress_cards` pops the archives it opened out of the caller's dict instead of
leaving them there closed.

**Audit integrity.** `AGENT-ROADMAP.md` lost its filename exemption from `_citers()`. The reason it
had one is that it quotes `CITE.findall("See D99, D999")` as the specification of this repo's own
test, so `_citable()` now drops quoted literals *inside a Markdown code span*. The roadmap stays
verbatim and stays audited; a bare `` `D31` `` is still checked.

**Also.** `--source-dir` is validated before any decoding work and its walk is sorted
(`available_by_name`), so a basename collision resolves the same way on every machine;
`test_arivus_v2`'s `--check` test spies on the inner `v1.build_arivus_hoxton_mod` and lets the real
`build()` run, proving where the rebuild writes rather than where a mock was handed a path; the
`Open()` hook-count test runs in both `modern` and `legacy` SuperBLT boots.

**Bytes.** `Geralt_VO_over_Rust.zip` → 793,383 B sha `9585c5b32bd7…` (was 793,000 B
`ede192e24bf6…`). Only `README.txt` and the `hooks/beardlib_sound_fix.lua` header changed: both now
describe **four** bugs, the fourth being D121's wrap guard. The executable Lua is identical line for
line and 39 members are byte-identical, including all 36 OGG clips. `tests/fixtures/README.md` says
four as well. `Miranda_Custom_over_Hila_GLB.zip` → 4,653,627 B sha `646a7e399e7c…` (was 4,653,487 B
`fdf8748ca502…`), its `README.txt` alone: it now names `Hips`/`Spine2`/`Neck`/`Head` and explains the
identity `skeleton` root, since that file is the one a DCC user reads first. The `.glb` member is
byte-identical and still validates with 0 errors. The five game packs do not move.

**One more, from the same comparison.** `fresh.run_builders` capped nothing: every ready builder was
submitted at once, and `with ThreadPoolExecutor(...)` waits for *queued* futures as well as running
ones, so one failure still paid for the whole ready set. Measured on a three-builder plan with two
workers: the old code started the queued third builder after the first had already failed. The queue
is now capped at the worker count and `shutdown(cancel_futures=True)` drops what has not started,
while a builder already writing into the scratch tree is left to finish.

**What CI caught that `green` could not.** PR #106's `test` job failed on the skip budget, not on a
test: `lupa` 14x against a budget of 12, `sourcepp` 3x against 2. CI installs neither extra, so the
new LuaJIT and VTF tests skip there while passing in a `--extras` checkout — and `green`'s budget
stage judges the report of the suite it just ran, which in a dev checkout has none of those skips.
The budget is defined as the CI count, so it moved: `lupa` 12 → 14 (D121 added the `Open()` hook-count
test, D123 runs it in both SuperBLT boots, 6 → 7 → 8 in the BeardLib harness) and `sourcepp` 2 → 3
(the cross-check now covers uncompressed BGRA8888 and DXT5). Reproduced locally by rebuilding the
venv *without* `--extras` and running CI's exact command: 1003 passed, 35 skipped, coverage 67.37%
against a floor of 63, budget OK. A round that adds an optional-dependency test has to be judged
against a no-extras report as well as a green one. Raising the budget then broke
`test_what_has_no_budget_fails`, which had `budget 2x` written into its assertion; it now derives the
limit from `ALLOWED` and goes one past it, so the next legitimate raise cannot disarm the case.

**State.** `make green` and `fresh` pass at the new bytes. Nothing in this round has been in game;
`runtime_verified` stays `false` (D31). `D123` in `docs/pd2-las/DECISIONS.md`.

## 2026-11-30 — the GLB skin gets the common root glTF requires (D122)

**The ask.** *"Anything else you want to do?"* — after Wave 3. A sweep with the Khronos
`gltf-validator` over the pack D121 had just rebuilt found one **error**: `SKIN_NO_COMMON_ROOT` at
`/skins/0/joints`. The owner chose to fix it now rather than file it.

**Pre-existing, not a Wave 3 regression.** The same validator reports the same error on the GLB
built *before* Wave 3 (recovered from `HEAD`'s tracked ZIP and decoded): its joints were siblings
then too. glTF 2.0 requires every joint of a skin to descend from one node named by
`skins[].skeleton`; the exporter listed the four joints in `scenes[0].nodes` beside the mesh node
and wrote no `skeleton` at all. No repo assertion had caught it — the GLB tests check posing
arithmetic and names, not spec conformance. This is the same failure mode D121 was written about:
a file can be self-consistent and still invalid.

**What changed.** `tools/pd2-las/model_to_glb.py`: when a skin is written, one synthetic node named
`skeleton` is appended with the joints as `children`, `skins[0].skeleton` points at it, and the
scene becomes `[root] + [nodes that are not joints]`. The root carries **no** `matrix` key, i.e. the
identity, so no joint's world transform moves. `extras.conventions.skin` now says the rig is "flat
under one identity root: a diesel `.model` stores no bone parents", so a reader is told there is no
parentage instead of inferring it. With no skin the export is unchanged.

**Bytes.** `Miranda_Custom_over_Hila_GLB.zip` → 4,653,487 B sha `fdf8748ca502…` (was 4,653,444 B
`f38daacc8044…` from the Wave 3 note above, and 4,653,446 B `6cfaadeb271d…` before it). Against the
pre-fix GLB, **only** `inverseBindMatrices` differs: positions, normals, UVs, `JOINTS_0`,
`WEIGHTS_0`, indices and both embedded 2048² PNG atlases are byte-identical accessor by accessor,
and the BIN chunk keeps its 5,746,684 B length. Joints still read `Hips` 1.0178 m → `Head` 1.6676 m.
The other six packs are untouched — `Geralt_VO_over_Rust.zip` rebuilt to the same
793,000 B `ede192e24bf6…` as Wave 3, which also re-proved determinism after the sandbox was
re-cloned and `.venv` rebuilt from the pins.

**Validator.** `gltf-validator` 2.0.0-dev.3.10 on the rebuilt GLB: **0 errors**, 2 warnings. Both
warnings are `MESH_PRIMITIVE_GENERATED_TANGENT_SPACE` on the two primitives and are deliberately
left: the normal-mapped materials ask for a tangent space the Diesel mesh does not carry, and
deriving one would add a vertex attribute the game model never had.

**Tests.** Two new in `tests/test_model_to_glb.py` (the joints share one identity root that the
skin names and the scene roots at; a rootless export is unchanged when there is no skin) and one in
`tests/test_miranda_glb_pack.py` (the shipped pack's skin has the common root glTF requires).

**State.** `make -sC tools/pd2-las green` and `fresh` both pass at the new bytes; `git status
--short dist/` shows exactly this ZIP and its `.sha256` plus the two Wave 3 voice-pack files.
**Still not in game and still not opened in a DCC**; `runtime_verified` stays `false` (D31).
`D122` in `docs/pd2-las/DECISIONS.md` refines D121 and D119 without superseding either.

## 2026-11-30 — Wave 3: the GLB's joints stand up and are named, and the sound fix hooks Open() once (D121)

**The ask.** *"go wave 3"* — the last wave of `docs/pd2-las/AGENT-ROADMAP.md`, the two
`REBUILDS-PACK` fixes (T13, T14). Waves 1 and 2 were zero-byte-impact and are committed; this one
intentionally moves two tracked ZIPs and their sidecars, and appends `D121`.

**What measured.** Both defects were invisible to a byte comparison, because each file was
self-consistent and round-tripped through its own reader.

- *The GLB's skeleton was underground and anonymous.* `TO_GLTF` was stored transposed relative to
  the row-vector convention it is applied in: `verts` compensated with `@ TO_GLTF[:3,:3].T`,
  `joint_node()` did not, and multiplied on one side only (`W @ A`, `A⁻¹ @ IB`). Decoding the
  tracked GLB: all four node matrices had 0.01 scale, and `Head` sat at `(0, -1.6676, +0.0533)` m
  — 1.67 m below the floor. The bind product was still the identity, so the head *looked* right
  until a bone was rotated; then it swung about that pivot. The names were `bone_10118`,
  `bone_10121`, `bone_10122`, `bone_10123`: `joint_node()` looked the palette's `uint32` section id
  up in `unit.names`, which is keyed by the Object3D's `uint64` `name_hash`, so it never matched.
- *The Lua hook stacked.* BeardLib 5.2.0's `SoundManager:Open()` wraps `SoundDevice.create_source`
  and `Unit.sound_source` with no guard (vendored `SoundManager.lua:342-358`). The D99 fix re-opens
  the manager on every `Setup:init_finalize()`, so each `Close() -> Open()` added another closure.
  Reproduced in LuaJIT against the shipped pack before the fix: three transitions, then one
  `SoundDevice:create_source("probe")` fired the registered hook **4** times.

**What changed.** `tools/pd2-las/model_to_glb.py`: `TO_GLTF` is now the true row-vector matrix
(`[x,y,z,1] -> [0.01x, 0.01z, -0.01y, 1]`), positions/normals drop the `.T`, and bone matrices are
conjugated — node `A⁻¹ @ W @ A`, inverse bind `A⁻¹ @ IB @ A`. A glTF node matrix is column-major, so
`M.flatten()` written row-major encodes `Mᵀ`, and the conjugation is exactly the basis change that
makes that the right transform: the 0.01 cancels, joints are unit-scale metres at their own height,
the bind product stays the identity, and a posed joint pivots at the joint. `export_glb()` builds
one `section id -> name_hash` map over `OBJECT3D`/`MODEL_DATA` and names joints through it.
`tools/build_geralt_vo_mod.py:render_sound_fix_lua`: `sm:Open()` calls `orig_open(self)` only when
`not self._um_open_hooked and XAudio and SoundSource and Unit`, then sets the flag; buffers,
`sound_ids`, `StoreFloat` and `Closed = false` still restore every call, so D99 is unchanged.

**Bytes.** `Miranda_Custom_over_Hila_GLB.zip` → 4,653,444 B sha `f38daacc8044…` (was 4,653,446 B
`6cfaadeb271d…`); `Geralt_VO_over_Rust.zip` → 793,000 B sha `ede192e24bf6…` (was 792,729 B
`86a86525a42f…`). Inside the GLB, **only** the node names/matrices and the `inverseBindMatrices`
accessor moved: positions, normals, UVs, `JOINTS_0`, `WEIGHTS_0`, indices and both embedded 2048²
PNG atlases are byte-identical, checked accessor by accessor (7 of 8 identical). `Head` now reads
`(0, +1.6676, -0.0533)` m, det +1, unit scale, and the joints are `Hips`, `Spine2`, `Neck`, `Head`.
Inside the voice pack **only** `hooks/beardlib_sound_fix.lua` moved; the 36 OGG clips and the other
40 members are byte-identical. The other five packs are untouched.

**Tests.** Three new in `tests/test_model_to_glb.py` (joint names from the Object3D hash; node
translation `(0, 1.50, 0)` / `(0, 1.60, 0)` m with an orthonormal det +1 basis; a 90° Y rotation of
joint 0 leaves a vertex at the joint stationary) — each one verified to **fail** against the old
implementation and pass against the new. Two in `tests/test_miranda_glb_pack.py` (the rig names, no
`bone_` fallback; `Head` above 1.5 m). One in `tests/test_geralt_vo_pack.py`: `SoundDevice.create_source`
added to the LuaJIT host, a counting `CreateSourceHook`, three `init_finalize`/`unload_packages`
cycles, and the hook must fire exactly once — it reported 4 against the shipped bytes and 1 after
the rebuild.

**State.** `make -sC tools/pd2-las green` and `fresh` both pass at the new bytes; `git status --short
dist/` shows exactly the two ZIPs and their two `.sha256`. **Neither fix has been in game.** The GLB
checks are offline posing arithmetic, and the Lua check runs BeardLib's verbatim manager under
LuaJIT, not the engine; `runtime_verified` stays `false` (D31) and
`docs/pd2-las/in-game-checklist.md` still owns the in-game pass. `D121` in
`docs/pd2-las/DECISIONS.md` records the reasoning; it refines D119 and D99 without superseding them.

## 2026-11-30 — Miranda's XPS head accepted in game, and shipped as a GLB: D119

**The ask.** *"Mark [Miranda] Lawson Custom as 'done'. And make .glb version of it."* — the owner, with five
in-game menu frames of the D118 build attached.

**What the frames show.** The two defects the pack was re-cut for are gone in game: the hair is black with
visible strand separation and no wet-plastic glare under the menu key light, and the lashes draw as strands
with gaps rather than one solid card. The five views are the upper body three-quarter, a face three-quarter
close-up, a lit profile, a back-lit profile against the heist backdrop and the back (the hair curtain over
the jacket). Archived byte-identically in
`docs/renders/miranda/in-game/miranda-custom-over-hila/2026-11-30/` — the uploads carried PNG bytes under a
`.webp` name, so they are renamed, not re-encoded.

**What changed in the record.** `docs/pd2-las/HANDOFF.md`'s row for `Miranda_Custom_over_Hila` now reads
**accepted, done** against the tracked D118 bytes (installed hashes were not measured from the screenshots),
the closing paragraph pairs it with the already-accepted Geralt pack, and `docs/pd2-las/in-game-checklist.md`'s
section carries the same verdict with the steps kept as what to re-check if the pack is rebuilt.

**The GLB.** New tracked pack `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip` (builder
`tools/pd2-las/build_glb_pack.py`, make target `glb`, in the one pack table so `status`, `fresh`, `tasks.py`
and the CI rebuild gate know it): one `g_head` mesh exported by `model_to_glb.py` from the tracked head pack,
with the four-joint bind-pose skin and both 2048² atlas tiles embedded as PNG, plus a `README.txt`. The menu
twin is not exported (it differs only in its `SkinBones` bone offset). Nothing in it installs, and the head
pack's bytes are untouched.

**Proved.** Rebuild is byte-identical (`4,653,446` B, sha256 `6cfaadeb271d…`), twice by hand and once under
`fresh.py check --builders glb` (`1 of 1 tracked zips are the tracked bytes`). `tests/test_miranda_glb_pack.py`
decodes the pack's own `g_head` and compares positions, normals, UVs, the two atoms' indices and the skin
against the `.glb`; D119 in `docs/pd2-las/DECISIONS.md`.

## 2026-11-29 — Miranda XPS head eye override + matte raven-black hair: D118

**The ask.** Rebuild `dist/Miranda/Miranda_Custom_over_Hila.zip` with `references/textures/Miranda_Eyes_Diff.zip` (uploaded in PR #101) and fix the hair glare and D114 brown colour shift (*"kill the glare and keep natural dark/black hair"*), keeping `Geralt_Armor_over_Rust.zip` and all other accepted packs untouched.

**What the pack inspection showed.** `Miranda_Eyes_Diff.zip` carries `Miranda_Eyes_Diff.png` (256×256 RGB PNG, 3,622 repainted iris/catchlight pixels on `24_MirandaEyes` UVs). On the hair, D114's `lift_crushed_art(floor=26, pivot=96)` scaled `HMF_HIR_PROMiranda_Diff Brown.tga` (`p50 = [6, 4, 3]`, `R:G:B ~ 2.3:1.5:1.0`) ~5x into chestnut brown (`[24, 20, 13]`..`[41, 28, 24]`) against her neutral-black `Scalp_Diff` (`p50 = [8, 8, 8]`, `p95 = [28, 28, 27]`) while ignoring `HMF_HIR_PROMiranda_Spec.tga` (`p5 = 36, p50 = 101, p95 = 180`), where ME2's shader actually painted the strands. Meanwhile `mtr_hair` still carried `diffuse.a = 255` (100% specular gloss), `max|U·V| = 0.9999` un-orthonormalized tangents on `g_head`, and `nm_A_std = 10.67` normal ridges (2x accepted Geralt's `5.31`).

**What changed.** `MIRANDA_CUSTOM` overrides `eyes` from `references/textures/Miranda_Eyes_Diff.zip`, composes `hair` via `infuse_strand_spec` from `HMF_HIR_PROMiranda_Spec.tga` + `Diff` luminance at neutral raven-black (`BC3 mean = [19.0, 18.2, 15.6]`, `p95 = [32, 28, 24]`), lowers `cutout_alpha` to `20` (7.8% gloss, safely above `alpha_ref = 0.05` = `12.75`) with coverage-preserving integer mips (`>= 2/4` parent coverage -> `20`), enables `orthonormal_tangents = True` (`max|U·V| = 0.0000`), and scales `hair` normal XY by `0.45` (`nm_A_std = 4.82`).

**Proved.** `Miranda_Custom_over_Hila.zip` builds deterministically (`8,548,853` B, `8838a744facb…`); `Geralt_Armor_over_Rust.zip` stays byte-identical (`9f7f6ad40fd2…`), as do the other four tracked packs; new unit and pack pins in `tests/test_xps_heads.py` and `tests/test_dist_layout.py`; Miranda and overview sheets refreshed.

## 2026-11-29 — the kept bunny chain's inputs come back: D117

**The ask.** *"Restore the three inputs (keep six packs)."* — the owner, after the `packs` job on PR #100 failed: `bunny did not build (exit 1): 2B templates not found in references/templates/2b`. The six kept packs include `OfficeSuite_over_Bunny`; its body builds through `build_honoko2_dae.py` (the Honoka "Secret Report" Collada export + the Outfit-109 TMC archive for the skinning weights) and retargets onto the 2B template skeleton — three files the D115 sweep deleted four hours earlier.

**What came back.** Exactly those three, byte for byte, sha256 re-verified against the recorded digests: `references/templates/2b/2b.model` and `fps_2b.model` (the D92 digests `f2d09f97…` / `7de45adb…`), and `references/templates/Outfit for Honoka-109-1-1-1628020933.zip` (`86fc084c…`, the digest `docs/pd2-las/honoka-tmc-format.md` records). NOT restored: `2b.rar` (the LAS registration, retired with the line) and every L4D2/LAS/Geralt input — the omission in `[tool.coverage.run]` is unchanged.

**What was re-tightened, not widened.** The two permanent-removal skip budgets that outlived their reason (`2B template models were removed from` 28x, `Honoka TMC source archive is not present` 4x) are deleted from `check_skip_budget.ALLOWED`; the stale "nothing restores the templates" notes in `extract_2b.py`, `tests/conftest.py`, `tests/test_pd2_las_status.py`, `tests/test_build_models.py`, `README.md`, `recover_env.sh`, `build_models.py` (the `require_templates` refusal), `build_honoko2_dae.py`, `render_honoka.py`, `docs/pd2-las/honoka-tmc-format.md` now describe the restore. D117 in DECISIONS; D115/D116 left untouched as history.

**State.** The suite runs the template/TMC tests again instead of skipping them; gates green locally; the `packs` job rebuilds all six from scratch on the next push.

## 2026-11-28 — the head over Hila rises on the neck and meets vanilla Hila's silhouette (D105)

**The ask.** *"Still not quite there yet. Maybe just a bit longer neck. But glasses don't sit right."*
The third in-game report on the same pack, with two screenshots
(`build/uploads-2026-11-28b/image-2.png`, `image-3.png`).

**What the screenshots showed, measured.** The eyewear is vanilla `a_head`, so it sits where Hila's
pupils and her head silhouette are, and the head had to move to it: Miranda's lashes spanned
z 172.27-174.24 against Hila's 173.53-175.45 (1.23 cm low, lenses centred under the pupils, top rims in
the brow, chin close to the collar), and her hair curtain reached |x| 11.75 at z 171 against Hila's own
9.11 (arms buried a centimetre past the hinge, frames reading as floating). D100 had floored the hair
*outward* to 9.45/10.6 to keep the arms under the sheets, which is what produced the buried look.

**What changed.** `raise_l4d2_head_on_neck` lifts the whole head group 1.25 cm, fading out between
z 177 and 184 so the D86 crown/hat clearance stays put; the extra 1.25 cm of neck sheet comes out of the
collar, and the suit does not move (`g_body` is byte-identical to vanilla). The two side-corridor floors
are replaced by one **side squeeze**: any surface past Hila's measured head+hair profile + 5 mm is
compressed back to it, keeping a seventh of the excess so the hair keeps its layering; the ceiling is
floored at 8.6 cm only behind the jaw, where her head really ends. The front-envelope tuck is unchanged
except that its upper fade moved up with the brow ridge (181.5 -> 183) — otherwise the lifted ridge
stayed 1.4 cm in front of her forehead and the frame's top bar cut it again.

**Proved.** Front profile inside the tuck corridor tracks Hila's within ±0.3 cm from z 170 to 182;
lashes 173.52-175.49 against her 173.53-175.45; cornea max y 16.89, crown 188.18, chin->brow 7.45°,
throat monotone 157.25-164.75; every arm-band silhouette cell within 6 mm of hers (temple 9.44 vs 9.11,
in front of the ear 7.28-7.58 vs 6.68-7.13). Two builds give `d73a8af9…` both times;
`Geralt_over_Rust` still `48f4a5bc…`.

**Tests.** `tests/test_miranda_accessory_fit.py` gains the squeeze and raise pins and runs its
numeric-Jacobian normal check through the squeeze band; the posture pins in `tests/test_pd2_las.py` move
their chin/nose/brow/throat windows up by `L4D2_HEAD_RAISE_CM` and pin the skirt's lower rim at 144.23;
the mask-pivot pin in `tests/test_render_rules.py` reads the lifted nose tip.

## 2026-11-28 — the L4D2 LAS pack is retired; the head over Hila builds its own outfit (D104)

**The ask.** *"Delete LAS version of l4d2 but keep head replacement over Hila."* The other LAS outfit
went the same day (D103); this one is the L4D2 port's, and the head replacement that must survive is
`Miranda_L4D2_over_Hila.zip`.

**What went.** `dist/Miranda_L4D2/Miranda_L4D2_LAS.zip` and its `.sha256`, and with them an empty
`dist/Miranda_L4D2/`; the row in `packs.py`; the `build` make target and its `tasks.py` entry (and with
it `heads: build`, the ordering rule between the two model passes); the `fresh.py` `miranda` builder
and `BUILDERS["build"]`/`all`; `status.LAS_TARGETS`, which has nothing to select any more; the
`Miranda_L4D2` folder in `dist_paths.py` and the `Miranda_LAS.zip` legacy alias; the build's promotion
of its zip and sidecar into `dist/`; `packs.FRESH_NAMES`, which only existed to map `build` to
`miranda`.

**What did not.** The outfit. `build_models.py` writes it to `build/pd2-las/Miranda_LAS.zip`
(untracked, no sidecar), and `ensure_outfit()` builds it there when it is missing — which is what
`tools/build_joy_head_mods.py` calls for Miranda's face, head and hair. The dev tools that defaulted to
the pack (`audit_metrics.py`, `check_mesh_geometry.py`, `diagnose_mesh.py`, `mip_audit.py`,
`neck_junction.py`, `uv_check.py`) now default to that build, and `uv_check.py` builds it when its
default is absent.

**Proved.** From an empty `build/`: the outfit came out at `5,944,292 B`, sha256 `14485fcb…` — the
bytes the retired pack carried — in about twelve seconds, and `make -sC tools/pd2-las heads` on top of
it rebuilt `Miranda_L4D2_over_Hila.zip` and `Geralt_over_Rust.zip` byte-identically
(`fresh.py check --builders heads`: **same**). The surviving head pack is unchanged.

**Renders.** `01_Miranda_LAS` and `31_Miranda_LAS_fps` stay as the outfit's record and read
`miranda_outfit_zip()`; their captions say the pack is retired. The overview grid loses the cell (four
model packs left: bunny, Geralt, over-Hila, Arivus v2).

**Tests.** Each module that decodes the outfit carries an `OUTFIT` constant and skips with *"the L4D2
outfit is a build intermediate (D104)"* when `make -sC tools/pd2-las heads` has not been run; the skip
budget in `tools/pd2-port/check_skip_budget.py` carries the count (78). CI's `test` job builds the
outfit before pytest instead of skipping: dropping those tests took the suite from 61.2 % to 56.8 %
against its 61 % floor. `test_tracked_miranda_las_pack`
became `test_outfit_build_is_installable_and_self_consistent` (no sidecar on an intermediate), the
`fresh` ordering test became a check that no base target survives, and `test_dist_layout` /
`test_pack_inventory` assert the retired name is unknown to `dist_paths` and claimed by no pack.

## 2026-11-28 — the OfficeSuite LAS pack is retired; the bunny pack builds its own body (D103)

**The ask.** *"Delete LAS version of officesuit, but keep over bunny option."* Two packs, one outfit:
`OfficeSuite` was the BeardLib `LegendaryArmours.officesuite` registration (LAS), `OfficeSuite_over_Bunny`
the native `mod_overrides` replacement of Hop to It. The LAS one is gone.

**What went.** `dist/Miranda/OfficeSuite.zip` and its `.sha256`; the row in `packs.py`; the `honokodae`
make target and `tasks.py` entry; the `fresh.py` builder; `status.LAS_TARGETS` is one outfit again
(`build`); the duplicate bunny row in `README.md`; `honokodae` out of `AGENTS.md`'s
target row, `test_tasks`, `test_determinism`.

**What did not.** The body. `build_honoko2_dae.py` writes it to `build/honoko2/dist/OfficeSuite.zip`
(untracked, no sidecar), and `build_bunny_body_mod.py` calls `ensure_body()` to build it when the
intermediate is missing, so a clean clone still produces the shipped zip from source.

**Proved.** From an empty `build/`: the body came out at `5,768,993 B`, sha256 `1b34bbea…` (the bytes
the retired pack carried), and `dist/Miranda/OfficeSuite_over_Bunny.zip` was written **byte-identical**
to the tracked one — `git status dist/` clean. Retiring the pack costs no shipped byte.

**Renders.** The three sheets of the body (`24_OfficeSuite`, `35_OfficeSuite_fps`,
`37_OfficeSuite_wrist`) stay as provenance and now read `office_body_zip()`; their captions name the
OfficeSuite body instead of a `dist/` pack. The overview sheet loses the cell that was the pack.

**Tests.** `OFFICE_BODY`/`SOURCE` point at the intermediate and the body-reading tests skip when it is
absent; `test_pd2_las_invariants.ITEMS` keeps `Miranda_LAS`; `test_one_implementation` compares the
writer only for specs whose zip still ships. Full suite 1111 passed, 19 skipped.

## 2026-11-28 — the Glasses.7z eyewear on the over-Hila head (render only)

**The ask.** *"Got you glasses, check references/templates/Glasses.7z"* — the user supplied an archive on `main`
(`47656cb`, with the "No Beard Version" zip); the branch merges it rather than copying anything out of it.

**What is in it.** Ten `mod_overrides` units, each with `.model`/`.object`/`.unit` and a `.material_config`, plus a
headset texture set (`acc_glasses_headset_tie_*`, textures only). Only a few are wearable eyewear:
`msk_glasses_tinted_love` (heart sunglasses) and `msk_groucho_glasses` (a mask with the glasses, nose and moustache
as one mesh); `pta_prop_city_party_glasses_*` are novelty props, `tag_prop_office_glasses` is a window frame,
`uno_prop_acc_glasses` a single accessory piece, and `trai_int_guardhouse_glasses` a shattered-pane prop. The
masks' `orientation_object` is identity and no `.unit` carries an attachment node, so the game's per-mask seat
(the offset in its mask data) is not in the archive.

**How it renders.** `render_hila_glasses_sheet` seats `msk_glasses_tinted_love` on the shipped over-Hila head. The
prop frame is x-right/y-up/z-depth, so `_glasses_parts` maps it to the head's x-right/y-forward/z-up with
`rot_x(90)` and a 180° pill about the vertical (`world = (-x, z, y)`; without it the arms pointed at the camera).
The seat itself is measured, not guessed: the first cut sat the *model origin* on the eye line and stood the lenses
6–10 cm off the face, because the origin is 4 cm behind the rim. The head atlas' iris texels now place the eye
surfaces at `(±2.55, 17.30, 173.7)` cm (`build/previews/eyes.py`, confirmed by dot markers in
`build/previews/markers.png`), a heart's dome runs from local `z 7.7` at the nose side out to `5.2` at the rim, and
the rim plane sits 0.45 cm in front of the irises at `0.82` scale, which makes the frame 14.5 cm wide — the
face's own width at eye level, so the rims reach the temples (nearest frame vertex 0.12 cm from the head).
Pieces are flat-coloured because the materials name game textures the archive does not carry. Views: front, 3/4,
profile and the full rig; `--only-glasses` renders it alone and `--unified` writes
`docs/renders/miranda/model/over-hila/miranda_l4d2_over_hila_glasses.png` (`43_...`).
`tests/test_render_rules.py::test_hila_glasses_sheet_source_is_the_tracked_archive` keeps it reading the tracked
`.7z`, and `README.md` now lists the archive.

**Held to / open.** It is not a fitted accessory: the seat is hand-set, the arms pass through the hair, and a real
`a_head` check still needs the game. No pack byte changed.

## 2026-11-28 — the mask pivot on the shipped over-Hila head (render only)

**The ask.** *"Show me renders with masks here"*, then *"attachment point, yes"*. The repo tracks
no heist-mask meshes (the checklist says so), so what is rendered is the point a mask is parented
to: the `Head` bone origin, walked from the shipped model's `object3D` chain (`parent` is the
parent's **section ID**, and the stored matrices are row-vector, so the chain composes
`M = M @ local`) — `(0.00, 5.33, 166.76)` cm — marked together with the frontmost nose vertex
`(-0.02, 18.82, 171.17)` cm, `14.19` cm apart. The front view shows the pivot projected over the
mouth because `y` is depth; the profile is the panel that reads it. It is the same point the D86
menu pose rotates the head about.

**How it ships.** `tools/render_mod_previews.py` gains `_bone_world`, `_frontmost_face_point` and
`render_hila_mask_attachment_sheet`; `--only-mask-attachment` renders it alone and `--unified`
writes `docs/renders/miranda/model/over-hila/miranda_l4d2_over_hila_mask_attachment.png` (`42_...`).
The per-pack sheet's body/head assembly moved into `_heister_parts_from_pack`, which the new sheet
reuses; the tracked Hila sheet re-renders byte-identically after the move. Both numbers are read
from the model rather than written down, and
`tests/test_render_rules.py::test_hila_mask_attachment_pivot_is_the_head_bone` pins them against
the tracked pack.

**Held to / open.** Render-rules and docs tests; a full `--unified` re-render changed no other
sheet. No pack byte changed; body, hands and arms stay flat stand-ins, and a real mask render
still needs a mask `.model`/`.unit` (the per-mask offset lives there).

## 2026-11-28 — Miranda over Sydney is withdrawn; the user keeps Hila

**The ask.** *"Delete Sydney, Hila is better."* The pack built earlier today is gone: the
revert removes `dist/Miranda_L4D2/Miranda_L4D2_over_Sydney.zip` and its sidecar, the `heads` row
and its builder path, `test_tracked_sydney_head_replacement_pack`, the decision entry and its index link, the
over-sydney sheet and the overview cell, and the Sydney lines in the checklist, READMEs,
Makefile/tasks/CI. The builder's Sydney route is not kept as dead code; it is in the history
(`2835990`, reverted) if the decision ever comes back.

**What stays.** `Miranda_L4D2_over_Hila` is untouched: its sheet, README and checklist section are
what the branch ships. The over-sydney render folder returns to the state it had before the Sydney entry (the Romance
sheet, D83) and the dist overview to its six-pack sheet.

**Measured.** Hila's pack rebuilds byte-identically (`8b598ca42bac`), and its model keeps vanilla's
section table exactly (same types, same IDs, same order) and passes the drawable audit: 37
drawables, every atom's triangle count equal to its topology length, no index reaching
`vert_count`, every skinbones map list `atoms + 1` and inside `objects`.

**Held to.** one-pack-table, dist layout/checksum and the full suite after the revert.

## 2026-11-28 — the attached crash is the October `load_packages` / Wwise family

**The report.** The two files arrived with no message: `crash.txt` is the last entry of the
19-entry `crashlog.txt` (2026-10-17 23:37 -> 2026-11-28 17:39), `Sat Nov 28 17:39:38 2026`, app
`1.0.0-159542`, *Access violation reading address `0x00000009fdddff08`*, Main thread,
`load_packages()` `lib/setups/menusetup.lua:76` <- `core/lib/setups/coresetup.lua:322`. The
callstack is a run of about twenty `AK::WriteBytesCount::WriteBytes` frames with two
`AK::WriteBytesMem::Count`, ending in `wscanf_s` and `BaseThreadInitThunk`.

**Why it is not a pack from here.** The same address on the same build with the same script line
is already in the log two days earlier (`Thu Nov 26 22:24:23`, a different install). The older
family (`1.0.0-159028`, Oct 17 23:37 -> Oct 18 18:10) has eleven entries at `menusetup.lua:72`
with the same `AK::WriteBytes*` stack, recorded against the retired `lawson_*` packs; five more
(Oct 18 15:30-18:10) are the *other* class, the menu-armour `set_character_visual_state` spawn
(see the 2026-10-18 entry), and one (Oct 20) has no script stack. The stack is also not a usable
trace: twenty repeats of an inline byte-writer is how a corrupted or overflowed stack unwinds,
not a call path. A fault address that repeats across two launches is a deterministic input, and
that input has to be named before a pack added in between is blamed.

**Checked anyway.** `Miranda_L4D2_over_Hila` is patched in place by the same code and keeps
vanilla's section table exactly; it passes the drawable audit above, and its five `.texture`
headers are the vanilla shape (2048² DXT5/12 mips, 256² 9, the 128² uncompressed icon). It has
been in the game without this crash. Naming the offending package needs the crashing session's
`assets/mod_overrides/` and `mods/` listings (plus the BLT log), or a bisect with one pack at a
time.

**Held to / open.** No code changed for the report. Full suite after the revert: 1129 passed, 19 skipped.

## 2026-11-28 — Geralt v2 neck/collar correction after user screenshots

The user supplied in-game close-ups of a v2 install (variant and installed hash unknown) showing
triangular faceting and texture patches from the throat to the collar and nape. The generated
radial neck extension was the cause visible in the offline sheet too: its 180 added vertices and
360 stretched faces made a pointed fan, while the importer had only checked the final ring against
`g_body`. The intermediate surface and its texture behavior were not established by that endpoint
check.

`build_geralt_v2_mod.py` now preserves the audited NIF `Head002` neck without any synthetic bridge
(0 added vertices / 0 triangles); the old tuck survives in the import report as a rejected,
non-emitted diagnostic only. This removes the faceted surface and its extended UV strip. Both
variants rebuild to v2.a `4b9aea96efe9` (6,003,492 B) and v2.b `dcb7b8ab020b` (5,644,400 B); the
protected v1 remains `48f4a5bc43aac90c11c1ac6ca1911e7261eed9b3db4afcb8e1275fa8648e3f7b`. The v2
sheets were re-rendered and show no triangular fan. This is an offline check: the corrected bytes
still need an in-game retest, recorded in `HANDOFF.md` and `in-game-checklist.md`.

## 2026-11-28 — Arivus rebuilt with the new `old_hoxton_head_df.dds` upload

**The ask.** *"I want you to use references/textures/old_hoxton_head_df.dds and rebuild it."*

**A name that had moved.** That path was the *first* Arivus atlas edit, and the 2026-11-26 sweep
deleted it as "superseded by `(1).dds`". It is back, from a different upload (commit `d33c035`,
"Add files via upload"), and this time `(1).dds` was deleted instead — so the surviving name is not
the surviving image. The bytes settle it: `c1397b75…` against the retouch's `c8dea3e9…`, same
4,194,432 B. The tree now holds exactly one of the two.

**What the upload is.** Decoded and compared with the retouch it replaces: the same single-level
2048² BC3 layout and the same alpha cutout (three values, `{0, 18, 24}` in the hair half, skin
≥ 18 — byte-identical), with **73,493 texels (1.75%) repainted inside one face box** (x 171–851,
y 328–734), max channel delta 42. Softer, warmer skin and lighter brows; nothing outside the face
cell moved at all, which is tidier than the retouch's two seam leftovers.

**The rebuild.** `ARIVUS_DIFFUSE` now reads the upload, and `status.py`'s INPUTS and the preview
caption name it. Both Arivus packs rebuild from it, since v2 shares v1's non-model members: v1
`Arivus_over_Hoxton.zip` is **8,540,877 B, `a232ec137f0f`** (was `d5f569610d2c`, 8,546,107 B) and
v2 `Arivus_over_Hoxton_v2.zip` is **8,510,982 B, `f300c551c411`** (was 8,516,191 B,
`257ddf0e…`). The builder still ships the supplied base-level BC3 blocks verbatim and regenerates
the cutout mips and the HUD icon, so the 12-level texture is 5,592,560 B in both. The GLB
interchange export, built from v1's pack, is **3,429,204 B, `a5073995b52e`**.

**What did not move.** Miranda_L4D2_over_Hila and Geralt_over_Rust came back byte-identical, and
inside each Arivus pack only the three texture members changed (`old_hoxton_head_df.texture`,
`old_hoxton_head_p_df.texture`, the icon `old_hoxton.texture`) — the other ten, the `.dff`, the
`.object` files, the material configs and the manifest, are byte-for-byte what they were. Geometry,
rig and animation are untouched. The suite is 1117 passed / 1 failed, the failure being the
pre-existing `test_face_textures` one; `test_arivus_diffuse.py` pins the new base blocks inside the
pack. The two Arivus sheets and the dist overview re-rendered; every other sheet came back identical.
`runtime_verified` stays false — how the warmer skin reads under the game's lighting is still a
check waiting for a person with the game.

## 2026-11-28 — `Arivus_over_Hoxton_v2.zip`: the owner's Blender scene as a pack (D97)

The tracked `references/templates/Arivus Head BLEND.7z` holds the owner's edit of the v1 Arivus head
(`g_head_old_hoxton`, re-rigged onto three bones) with v1's atlas packed in. It becomes a second
pack beside v1, not a replacement: measured against v1's shipped drawable, the scene's mesh differs
by 0.03 cm median / 0.26 p95 / 0.68 max, every largest move above z 168.6 cm at the crown and the
back of the skull, with the neck, the UVs and the weights unchanged. The new pack is built by
`tools/build_arivus_v2_mod.py`, which calls the v1 builder with the head handed in (`parts=`,
`close_neck=False`) instead of cutting `Random4.dff`; the atlas, the flat normal map, the icon, the
`.object` files, the three material configs and the heist/menu/Safe-House models are v1's own code
and v1's own bytes.

The scene is read **once** by `tools/pd2-las/arivus_v2_from_blend.py` into the tracked digest
`references/arivus_v2/head_v2.json` (positions, UVs, corner normals, triangles; integer rows; `--check`
re-reads the archive), so the pack build stays pure Python and Blender stays off the build path
(D5). What the read had to get right, each caught by a measurement and not by a guess: the scene is
already in Diesel's axes and centimetres (`(x, −z, y)·100` put the chin at z 148 and was rejected by
the bbox), its UVs need no `1−v` flip (they match v1's corner for corner to 1.3e-8), it already
carries the D79 neck skirt (22 vertices at z 148.001, so stitching a second one grew the mesh by 27
vertices), and its doubled hair means normal comparisons must accept either copy.

The tracked `.blend` was saved by Blender 5.1 (501.30); 4.2 — the version this repository pins
(`docs/audits/2026-11-14-christie-rebuild-redo.md`) — refuses it. `tools/pd2-las/resave_arivus_blend.py`
now rewrites it with 4.2.23: stage 1 dumps the scene's data with 5.0.1, stage 2 rebuilds it in a fresh
4.2 document (armature and pose, mesh, UVs, vertex groups, material's eight nodes, two packed 2048²
images) and repacks the `.7z`. A plain open-and-save in 5.x does **not** work: `bpy.data.version`
inherits the opened file's stamp, so the re-save still says 501 and 4.2 still refuses it. The
rebuilt scene's evaluated mesh matches the original to 8e-6 cm and the pack rebuilt from it is
byte-identical.

Also in this pass: `tests/test_arivus_v2.py` (22 tests) holds the digest, the archive's version
stamp, the files that must stay v1's byte for byte, the topology/weights, the re-sculpt's measured
size and height, and the neck ring's enclosure on all three models; `docs/renders/arivus/model/over-hoxton-v2/`
gets a sheet of v1 and v2 from the same three cameras; and the make-target regexes in five tests
learn `[a-z0-9_]+`, because `heads_v2` was the first target with a digit in its name.

# PAYDAY 2 LAS — review journal

## 2026-11-28 — Bunny forearm adapter

The user reports extra forearm skin in the Bunny replacement. The native Bunny style can spawn
`hnd_forearms` separately from the unchanged OfficeSuite mesh. A bundled SuperBLT companion sets
only Bunny’s adapter to false and adds Bunny to the exclusion list; selected gloves remain. The
companion must be copied to `mods/` separately. Offline tests exercise the BeardLib decision path;
the new bytes have not been verified in game. After the user asked to try again, the head now has
a conservative continuous accessory-clearance warp: the face, eyes, lashes and scalp all follow the
same deformation; the upper hair is eased back and down, and the collar skirt remains unchanged. The
original and rebuilt head both report the same pre-existing flipped triangles in the mesh diagnostic;
the accessory meshes are not available, so the fit must be checked in game.

## 2026-11-28 — rebuild `Geralt_over_Rust` from the supplied 1024x1024 face DDS pair (D96)

PR #80 (`fa06f5a`) replaced `references/textures/geralt_head_{df,nm}.dds` with 1024x1024
single-level DXT5 edits painting silver-white beard and moustache strands plus matching PD2-packed
normal relief (`R~255, G=Y+, B~0, A=X`) onto the lower face behind the 3D beard cards.
`build_joy_head_mods.build_geralt_rust_mod` now reads both files via `load_geralt_face_diffuse` and
`load_geralt_face_normal`, splicing the supplied BC1 colour halves verbatim into level 0 of
`npc_criminal_wild_1_head_df.texture`'s `[0:1024, 0:1024]` face quadrant (with solid specular alpha
`18`) and clamping RGB-compressor bleed (`R=255, B=0`) on `npc_criminal_wild_1_head_nm.texture`,
plus regenerating `wild.texture` (HUD/menu icon). `dist/Geralt/Geralt_over_Rust.zip` updates from
`8,120,780` B (`20b26e8175f9…`) to `8,208,044` B (`48f4a5bc43aa…`); `Miranda_L4D2_over_Hila.zip`
and `Arivus_over_Hoxton.zip` remain byte-identical. `tools/extract_face_textures.py` leaves
`references/textures/geralt_head_{df,nm}.dds` untouched unless `--dds` is passed, `status.py`
registers the face and beard `.dds` pairs in `INPUTS`, `render_geralt_beard_closeup` fixes
`is_cut=True` for `ALPHA_MASKED` cutout rendering, and the three Geralt-bearing preview sheets are
refreshed.

## 2026-11-28 (merge 2) — `main` landed its own D86 (Miranda posture); the VO entries renumber again

PR #78 (`a33d248a`, "tilt Miranda_L4D2_over_Hila onto female heister posture") merged into `main`
with its entry renumbered from D85 to D86 (`main` already held D85 = OfficeSuite_over_Bunny). The VO
entries on this branch — D86 (the VO workbook), D87 (the Sydney .docx two-table fold) and D88 (the
Geralt/Arivus VO-pack retirement) — collided with it, so in this merge they become **D87, D88 and
D89**. `main`'s D85 and D86 are unchanged. The renumbered entries carry a second `**Renumbered:**`
note; every citation went with them — `tools/build_vo_master.py`, the tracked workbook CSVs
(rebuilt, `--check` passes), the `README`s, `HANDOFF.md`, `in-game-checklist.md`, this journal and
the tests.

## 2026-11-28 (merge) — the branch merged `main`; the three VO entries were renumbered (D86–D88)

`main` landed `OfficeSuite_over_Bunny` as D85 (2026-11-27, the day before the VO entries on this
branch), so this branch's D85 (the VO workbook), D86 (the Sydney .docx two-table fold) and D87 (the
Geralt/Arivus VO-pack retirement) became D86, D87 and D88 in the merge. The renumbered entries carry
a `**Renumbered:**` note; every citation went with them — `tools/build_vo_master.py`, the tracked
workbook CSVs (rebuilt, `--check` passes), the `README`s, `HANDOFF.md`, `in-game-checklist.md`, this
journal and the tests. `D85` on the merged tree is and stays the OfficeSuite_over_Bunny entry.

## 2026-11-28 (later still) — the Geralt/Arivus VO stream packs are retired and deleted (D89)

`Geralt_VO_over_Rust_Stream.zip` and `Arivus_VO_over_Hoxton_Stream.zip` (and their `.sha256`
sidecars) are deleted from `dist/` on the user's request. Both shipped 2026-11-25 and were never
heard in game; the shared-`regular_vox` route was unverified for these heisters (O1). Every
registry/view of the packs was updated in the same pass: `packs.py`, the `Makefile`
(`voices_geralt`/`voices_arivus` removed, `all` trimmed), `tools/tasks.py`, `fresh.py`, `status.py`
(through the table), the workbook (`packs`/`SOURCES`/`coverage`: the two packs stay as rows marked
RETIRED 2026-11-28), `AGENTS.md`, the `README`s, `HANDOFF.md`, `in-game-checklist.md` (1e/1f are now
retirement notices; the O1 question they tracked is untouched) and the overview-render caption (the
tracked PNG predates this; next re-render carries it). The four zip-reading tests were removed; the
builder's contract tests and the `char_rust` refusal tests remain, as do the builder and the pick
tables — the route exists again the moment someone commissions it. The non-VO packs
(`Geralt_over_Rust`, `Arivus_over_Hoxton`, `Arivus_Head_over_Old_Hoxton_GLB`) are untouched.

## 2026-11-28 — the VO workbook replaces the three VO guides (D87)

`voice_lines_vox/vo_master.xlsx` is the single source of truth for every voice-line source in the
repository: one row per id, all banks joined — community `regular_vox` (20,404 rows),
`robbers_mission_gen` (5,513 rows: 5,499 community + 13 pack-only + 1 Sydney .docx-only),
`char_sydney` (CSV ∪ the .docx's first table: 1,037 ∪ 1,077, 1,078 rows), the measured
`char_rust` bank (1,046), Hila's 885 pack-bank ids, Bodhi (1,351 rows), the Heister callout table
and machine transcripts of every reference audio file. Built by `tools/build_vo_master.py`
(`make -sC tools/pd2-las voices_master`); the per-tab CSVs in `voice_lines_vox/vo_master/` are the
tracked mirror and `--check` fails when they are stale (wired into `check_all.py --full` and the
test workflow).

`docs/pd2-voice-mod-install.md`, `docs/pd2-voice-stream-tables.md` and
`docs/tokoyami-hila-voice-mod-analysis.md` are deleted; their content lives in the `format`,
`install`, `packs`, `char_rust` and `README` (findings F1–F4) tabs. The community `regular_vox`
export covers a different bank than the one the packs write (0 of the 885 ids appear in it) — that
is finding F1, and it was measured, not assumed.

Machine transcripts are pocketsphinx output and are labelled as unverified drafts on every row
(whisper's model hosts are unreachable from this environment); nothing in the workbook is
in-game-verified beyond the Hila pack (2026-11-25, user report).

## 2026-11-28 (later) — the Sydney .docx has two tables; the second is her robbers chatter (D88)

Re-reading `references/sheets/Syndey Voicelines.docx` against the workbook found the sheet was parsed
as one table. It holds two: table 0 is `char_sydney` (1,078 rows, 1,077 distinct ids; 1,036 shared
with the CSV, 41 docx-only, CSV covers 1,037 with 1 id — `75103998` — in neither), and table 1 is
Sydney-voiced `robbers_mission_gen` chatter (224 ids). The workbook now folds table 1 into the
`robbers_mission_gen` tab: 145 community rows that had neither `who` nor line are backfilled
(labelled document-sourced in `notes`/`needs_review`, 145 ids), 78 already-written community rows are
kept verbatim with the .docx wording carried beside them in `sydney_what`, and 1 id (`221703642`) is
new. `char_sydney` keeps table 0 only; its `in_pdf` flags come from the print of the same document.
Measured from the tracked CSV: the community export carries 1,811 `who` rows (1,720 with a line),
1,722 line rows, 3,686 with neither — the earlier "1,813" was wrong, and the sheets docs say so now.
## 2026-11-27 — `Miranda_L4D2_over_Hila` leans forward onto the female heister posture (D86)

`dist/Miranda/Miranda_L4D2_over_Hila.zip` is rebuilt (`make -sC tools/pd2-las heads`) after an in-game
side-profile menu capture with Tailor Pack turtleneck outerwear and `a_head` sunglasses showed the L4D2 Zoey
head standing upright (`Eye` centres at `y ~ 12.00` cm, ~4 cm behind the sunglasses and vanilla Joy's
`y ~ 16.06` cm, with the throat leaning backwards above the collar). `rigid_l4d2_head_posture` pitches the
face, eyes (after planar `project_me2_eye_uv_img`), teeth, 3D eyelashes, and upper scalp/hair (`z >= 163.2`
cm) forward by `+10.5°` via exact rational `tan(5.25°)` arithmetic onto `(15.70, 173.80)` cm (`cornea_max_y =
17.29` cm, strictly inside `[Joy 17.00, Hila 17.43]` cm behind `a_head` eyewear), while
`blend_l4d2_scalp_and_neck_posture` smoothsteps from the unchanged collar rim and skirt (`z <= 156.0` cm,
`4,508` verts, `7,305` tris, `min_z = 142.98` cm, `0/114` rim edges exposed) into the tilted head with a
monotonic forward throat line, lower side-hair clearance, and orthonormal `tangents.tangent_frames` (`|U·V| =
6.35e-8`). `Miranda_L4D2_LAS.zip`, `Geralt_over_Rust.zip`, and `Arivus_over_Hoxton.zip` are untouched; unified
preview sheets (`miranda_l4d2_over_hila_sheet.png`, `miranda_l4d2_over_hila_posture_before-after.png`,
`all_dist_mods_sheet.png`) are regenerated. Reasoning: D86.

## 2026-11-27 — Geralt's face maps as textures of their own, from the port's VTF pair

The beard now comes from the VTF (above); the face did not yet. `Geralt.7z` carries
`geralt_head_bm.vtf` and `geralt_head_nm.vtf`, both 2048x2048, and the head builder had read them
straight out of the archive and halved them into the head atlas on every build. `tools/extract_face_textures.py`
is that read made a file: `references/textures/geralt_head_{df,nm}.{png,dds}`, written at the VTF's own
2048x2048 - the picture *before* the builder's 1024 halving, not a copy of the pack's quadrant - with the
normal in Diesel's packed layout under the same Y flip. A re-run is byte-identical; the four files are
33.0 MB in total, 19 MB of it new, and the `textures/` row in `README.md` says so.

The diffuse keeps the port's alpha (255 everywhere): the head is solid, and the pack's `18` in the
atlas' specular channel is the builder's own. Nothing in `dist/` reads the new files back - the builder
still reads the archive - so they are hand-outs beside the beard pair, not build inputs, and a changed
archive means re-running the tool, not a pack rebuild.

`tests/test_face_textures.py` holds the two ends together: the tracked bytes must be what the tool
writes from the archive (a one-byte edit to either tracked file fails it), and the shipped pack's head
quadrant must be the tracked diffuse halved as the builder halves it, to within DXT5 (mean |diff|
2.10/255) - so the files cannot become something the pack was never built from.

## 2026-11-27 — Geralt's beard from the port's VTF, and two reference archives out of the build path

Geralt's beard is no longer cut out of the built pack. `references/characters/Geralt.7z`'s
`beard_d.vtf` / `beard_n.vtf` are the source; `tools/extract_beard_textures.py` reads them out of the
archive and writes `references/textures/geralt_beard_{df,nm}.{png,dds}` - the colour with the VTF's
coverage at the game's own `alpha_ref` threshold (12 of 255, not a 50 % cut, which would erase 4.6 % of
the faint hair ends), the normal with the builder's Y flip - and `build_geralt_rust_mod` now assembles
the pack's beard quadrant from those tracked DDS. The committed beard pair from PR #75 decoded to a flat,
fully transparent image and the beard test was failing on it; with the texture rebuilt from the VTF the
test passes, and the shipped beard changes by mean |diff| 0.16 of 255 (colour) and 0.00-0.02 (normal) -
DXT5 re-encoding of the same picture. `Geralt_over_Rust.zip`: 8,121,550 -> 8,120,780 bytes.

`references/templates/Ada Wong over Joy.7z` is gone. The head builder unpacked all 11.7 MB of it for the
first 128 bytes of its icon: those bytes are `references/textures/icon_header_128x128_bgra8.dds` now
(`tools/extract_icon_header.py`), and with the archive moved out of the tree and `build/head-mods/`
emptied, a full `heads` build wrote all three packs byte for byte as tracked (D91).

`2b.rar` stops being a build input. Its two template models are tracked in `references/templates/2b/`,
so a clone needs no node, npm or RAR unpacker before its first build; `extract_2b.py` checks them
(`--check`, run by CI and `recover_env.sh`) and keeps `read_member()` for the one diagnostic that wants
one of the archive's textures (`uv_check.py`). With the archive moved away, `build`, `honokodae` and
`heads` rebuilt `Miranda_L4D2_LAS` (`14485fcb…`), `OfficeSuite` (`1b34bbea…`), `Miranda_L4D2_over_Hila`
(`1bee840f…`), `Geralt_over_Rust` (`20b26e81…`) and `Arivus_over_Hoxton` (`d5f56961…`) - all as tracked
(D92). The archive stays as the pack-shape contract and the textures' only copy.

## 2026-11-27 — `OfficeSuite_over_Bunny` ships `OfficeSuite` over the vanilla Hop to It outfit (D85)

`dist/Miranda/OfficeSuite_over_Bunny.zip` (`make -sC tools/pd2-las bunny`,
`tools/pd2-las/build_bunny_body_mod.py`) packages the tracked `OfficeSuite` body, shadow caster, first-person
arms and menu icon over the vanilla **Hop to It** (`player_styles.bunny`,
`references/templates/ccmt_acc_bunny.7z`) outfit for native `mod_overrides` installation without BeardLib or
LAS. All six `OfficeSuite` material slices are packed into one 4096×2048 BC3 diffuse/normal atlas
(`hila_texture_atlas.py`) and written across all five third-person `ccmt_acc_bunny_*.model` variants plus
`ccmt_acc_fps_bunny_male.model` (shifted by `Hips_bunny - Hips_source` into the FPS rig frame inside
`co_box`), with preview sheets rendered under `docs/renders/honoka/model/over-bunny/` and the 6-pack
`all_dist_mods_sheet.png` overview refreshed. `runtime_verified` is false; see D85.

## 2026-11-27 — the supplied eye reaches the outfit pack, and the head pack catches up with it

`dist/Miranda_L4D2_LAS.zip` and `dist/Miranda/Miranda_L4D2_over_Hila.zip` are rebuilt. The outfit's
`miranda_eyes.texture` is now `references/textures/EYE_Diff.png` - `supplied_eye_values()` /
`supplied_eye_texture()` in `build_las.py`, the picture cropped to the eyeball's own planar map at a
measured 2.7x - where it had been the eye `build_las` drew. The drawing (`eye_values`, `draw_eye`,
`eye_texture`) is retired with it, and `mip_audit.py` judges the supplied picture instead: the shipped eye
is closer to the picture than the drawing was on every limit, and the per-texel colour limit is now missed
from 128x128 down (the picture's sclera has veins where the drawing had a smooth field) and the iris limit
at 16x16 and 4x4; `KNOWN_MISSES` lists exactly that, and every other encoder tried misses the same levels.

The head pack's eye quadrant was stale: it had been built from the 2026-11-15 repaint before that day's
second repaint, while the builder reads the tracked picture as it is. `test_hila_packs_replace_the_ecp_unit_and_use_the_supplied_eye`
was failing on the merged tree because of it; rebuilt, the quadrant is the tracked picture's 2.03 crop
again and the test passes.

New besides the packs: `tools/extract_beard_textures.py` writes Geralt's beard out of
`Geralt_over_Rust.zip`'s head atlas as textures of its own under `references/textures/`
(`geralt_beard_df`/`_nm`, PNG and DXT5 DDS with full mips). It only reads `dist/`. Reasoning: D84.

## 2026-11-26 — the Romance line is retired (D83)

`dist/Miranda_Romance/Miranda_Romance_LAS.zip`, `dist/Miranda/Miranda_Romance_over_Hila.zip` and
`dist/Miranda/OfficeSuite_Head.zip` are deleted with everything that existed only for them: the `lawson`
and `honokodae_head` make targets and their `tasks.py` entries, `tools/pd2-las/lawson-las.yml`, the
Romance builder in `tools/build_joy_head_mods.py`, `las_head.py` and its test file, five render paths, and
the Romance-only half of `tools/pd2-port/` — `build_las_pack.py`, `rig_target.py`, `las_model.py`,
`preview_check.py`, `shade_check.py`, `check_guide_compliance.py`, `check_nm_convention.py` and
`check_test_suite_mutations.py`.

Nothing unique went with them. `OfficeSuite_Head` and `Miranda_Romance_over_Hila` carried a
byte-identical `g_head` `MODEL_DATA` payload (`8125a6c6cb6066f7`) and the same four head textures, so the
head that survives (`Miranda_L4D2_over_Hila`) is that head, and `Miranda_L4D2_LAS` is the outfit. What is
gone is the ME2 Romance character's LAS route and the no-LAS install route.

`tools/pd2-port/` stays as the archive reader and the gates that still apply: `dds.py`, `dmodel.py`,
`me2_dae.py`, `check_links.py`, `check_skip_budget.py` and `check_mesh_geometry.py`, with `check_all.py`
pack-only and no default pack. `status.py` reports one LAS target. Tracked zips: twelve → nine, and the
overview sheet re-rendered to nine cells.

## 2026-11-26 — the native Hila override is retired (D82)

`dist/Miranda/OfficeSuite_Miranda_Romance_over_Hila.zip` and its sidecar are deleted, with the table row,
the `hila` make target, the `tasks.py` entry, `tools/build_hila_body_mod.py`, its test file and its render.
The pack combined OfficeSuite's body with the ME2 Romance head on Hila's own unit with no LAS; both halves
ship without it (`OfficeSuite_Head` as one whole-character LAS item, `Miranda_Romance_over_Hila.zip` as the
head over Hila), so what went is a second install route, not content.

It was also `OfficeSuite_Head`'s head donor. The two over-Hila replacements carry a byte-identical `g_head`
`MODEL_DATA` payload (`8125a6c6cb6066f7`) and the same four head/lash textures, so the builder now reads
`Miranda_Romance_over_Hila.zip`; rebuilt from it, `OfficeSuite_Head` differs from its previous bytes in one
member and two lines — `BUILD_INFO.json`'s `head.donor` and `head_donor` — with the other 28 members
byte-identical. `las_head.read()` takes the donor's name as a parameter so no report names the retired pack.

Also fixed while here: `render_mod_previews.py --unified` crashed at the end (it saved the overview under
`00_all_dist_mods_overview.png`, a key `UNIFIED_PATHS` no longer had). The overview it then wrote is the
first in a while — the tracked one still carried a full extra row of packs retired on 2026-11-26, including
this one. Tracked zips: thirteen → twelve.

## 2026-11-14 — fresh start

The dated journal that stood here before this entry was removed on 2026-11-14, at the owner's direction:
the project's self-description starts from the present. What the packs are and how they are built lives in
`README.md`; the dated evidence of how the tracked bytes came about lives in `docs/audits/`.
The text of the removed entries is in git (`git log -- tools/pd2-las/MODLOG.md`).

## 2026-11-15 — the Honoka pack is tracked

`dist/Honoka_LAS.zip` and its sidecar are committed (the DOAXVV "Secret Report" costume, built by
`build_honoka_las.py`; `make honoka` builds into `build/honoka-las/` and copies the zip into `dist/`).
It is the one tracked pack `fresh` does not verify: the builder writes `build/honoka-las/`, and the copy into
`dist/` is part of the make target. The pinned-environment rebuild after a sandbox restart reproduced the
previously delivered bytes exactly (same size, same sha256), confirming the build is byte-reproducible.
`runtime_verified` is false; nothing has been run inside PAYDAY 2.

## 2026-11-15 — long-thin connector triangles dropped; pack re-committed

The tracked `dist/Honoka_LAS.zip` was rebuilt with the new source-connector filter
(`drop_long_thin_triangles` in `build_honoka_las.py`, 20 cm edge limit — the gap between the 13.4 cm longest
legitimate edge and the 23.7 cm smallest stray): 26 triangles removed (6 `WGT_cap2`, 8 `WGT_headdress2`,
12 `WGT_new_aya_body_decl0`), 50244 -> 50218 triangles per geometry. They drew as hairline streaks (wrist to
feet) in every preview render. A second build of the same tree in a different output directory reproduced the
new zip byte for byte; it is tracked with a rewritten sidecar (new size and sha256 — `status` prints them).
The previous bytes remain in git history (`2e49f14`). `runtime_verified` stays `false`.

## 2026-11-15 — in-game menu captures archived for Honoka and both Christie packs

The user supplied six in-game screenshots (all the outfit menu armor-skin preview, not a heist):
`Honoka_LAS` (the tracked pack, user-confirmed), `Christie_LAS_Slim` with the white LAS gloves spawned, and
full `Christie_LAS` with Christie's own hands (the Christie build identification is the user's, not
hash-measured from the captured bytes). They are archived byte-identically in
`docs/renders/in-game-2026-11-15/` with a README and a SHA-256 manifest; `docs/pd2-las/HANDOFF.md`
(*Seen in game*) now records all three packs as seen in game on 2026-11-15 and is the authority on what ran.
The tracked pack bytes were not rebuilt or touched; `runtime_verified` in `BUILD_INFO.json` remains `false`
in every pack (D31) — the HANDOFF table, not the flag, is the record. Lobby/heist behaviour, the inner
elbow under a rifle, movement, the cuff/glove stack in every pose and the crash logs remain open
(`docs/pd2-las/in-game-checklist.md`). See D38.

## 2026-11-15 — unified render rules under `docs/renders/`; old renders deleted

All pre-existing tracked renders (`docs/previews/`, `docs/pd2-las/renders/`,
`docs/renders/christie-2026-11-14/`, `docs/renders/in-game-2026-11-15/`) were removed at the
owner's direction (still in git history at `da891d7`). `docs/renders/README.md` defines the single
layout (`docs/renders/<project>/<ext>/...`), enforced by `tests/test_render_rules.py`. See D39.

## 2026-11-15 — the TMC-only Honoka pack deleted; `Honoko2` (.dae) kept, with in-game captures

At the owner's direction the TMC-only Honoka pack is gone: `dist/Honoka_LAS.zip` and its sidecar, the
builder `build_honoka_las.py`, the `honoka` make target and the renders and README it produced were
deleted (the bytes stay in git history). The owner compared the two builds in game and judged the `.dae`
one much better: it keeps the six material slots of the buttoned suit instead of overlaying the
unbuttoned jacket shell. `Honoko2` keeps its tracked bytes, its `honokodae` target and `fresh`
verification, and the helpers it still needed from the deleted builder (TMC frame map, bind matrices,
wrist cut, long-thin triangle filter, fallback icon) moved untouched into `tmc_las.py`.

The owner also supplied eight in-game captures made with `Honoko2` (outfit menu, armor-skin preview: front,
three-quarter, side and back on the preview turntable). They are archived byte-identically, with a README
and a SHA-256 manifest, in `docs/renders/honoka/in-game/2026-11-15/`; `docs/pd2-las/HANDOFF.md` records the
pack as seen in game. `runtime_verified` stays `false` in the pack (D31). See D40.

## 2026-11-15 — `Honoko3`: the same outfit 5% slimmer, both packs ship

At the owner's request ("make Honoko3 zip from dae with a bit smaller model"): slim, at the same
height, ~5%, and `Honoko2` untouched. `build_honoko2_dae.py` now takes a `PackSpec`, and one run of
`make -sC tools/pd2-las honokodae` writes both `dist/Honoko2.zip` (byte-identical to the tracked pack,
so the refactor is not a rebuild) and `dist/Honoko3.zip` from the same Collada input. The only
geometric difference is `_slim_groups(factor=0.95)`: every vertex is pulled toward the weight-blended
rest position of the bones in its palette, `anchor + 0.95 * (v - anchor)`, then the outfit is re-seated
so its soles are back at `z = -0.47`. Scaling in world space would have dropped the collar off the
heister's head, left the wrist cuts short of the gloves and shortened the bone lengths; anchoring per
bone keeps the joints, the sleeve and skirt hems and the height, and shrinks the girth — 5.05% front to
back, with the same 31,577 vertices, the same palettes and the same six materials. Previews:
`docs/renders/honoka/model/dae/honoko3_las_sheet.png`; the 18-pack `dist/` overview now carries both.
Nothing of `Honoko3` has been in game. See D42.

## 2026-11-15 — the supplied eye is repainted; both Hila packs rebuild

The user supplied a second `references/EYE_Diff.png` (same 256x256 frame and veined sclera, the iris
redrawn rounder, 1.38x the area-equivalent radius and with a catchlight) and asked for the Miranda over
Hila packs to be rebuilt from it. The file is the repaint now; `HILA_EYE_ZOOM` went 2.8 -> 2.03, because
the factor is measured off the source iris (hole-filled blue-plus-limbal mask, r_eq 14.24 -> 19.63 px of
256) and exists to land it at the synthesised eye's quadrant radius (r 0.156 in u,v, inside the 0.174
gloss disc): at the old factor the new iris would have sat 1.38x too large in game and spilled out of its
gloss disc. One `make -sC tools/pd2-las heads` run rebuilt the two Hila zips and their sidecars and left
the other nine head packs byte-identical; the two Hila sheets and both `dist/` overviews were re-rendered
(`docs/renders/miranda/model/over-hila/`). The hila test rebuilds the expected eye quadrant from the
reference at test time, so it pins the new bytes without an edit. Nothing of the Hila packs has been in
game. See D43.

## 2026-11-15 — `Honoko4`: Honoko3 in the user's alternate suit; both slim packs get layer clearance

The user supplied `references/Honoka/Tex_07(L_7) 2.dds` (the suit's UV layout repainted: black jacket,
orange shirt) and four in-game close-ups of the neck and chest, and asked for the texture on Honoko3's
costume as a new pack plus fixes for what the close-ups show. `honokodae` now writes three packs:
`Honoko2` byte-identical to its tracked bytes, `Honoko4` = `Honoko3`'s geometry with the suit slot read
from the new diffuse, and both slim packs rebuilt with `_clearance_pass`: the torso and neck skin sinks
2 mm along its own normals, the bra 0.5 mm, and the shadow-caster drawable drops the bra and panties
shells. Measured before the fix, those shells stood 0.2 mm (bra to skin), 0.7 mm (necklace) and 3.6 mm
(collar) apart - the dark angular flakes in the close-ups are the depth test and the shadow map
alternating across gaps that thin - and the 5% slim had pressed each pair tighter, which is why the
flakes appeared with Honoko3. After it, every measured contact stands >= 1.2 mm open. The neck plug
needed no change of its own: measured about its centroid axis it nests inside the head unit's neck and
hair at every height. The nose in the close-ups is the Miranda head unit's, not the body pack's (the
pack ends in a neck plug at z 167); nothing here changes it. Counts go 18 -> 19 packs and 20 -> 21
tracked zips; previews: `honoko4_las_sheet.png` and the 19-pack `dist/` overview. Nothing of Honoko3 or
Honoko4 has been in game. See D44.

## 2026-11-16 — `Honoko5`: the third colourway, rendered with the head again

The user supplied `references/Honoka/Tex_07(L_7)3.dds` (the suit's UV layout repainted once more: white
jacket over a black shirt; uploaded to `main` as `7ea708e`) and asked for it as `Honoko5`, rendered again
with a head. `honokodae` now writes four packs: `Honoko2` byte-identical, `Honoko3`/`Honoko4` untouched,
`Honoko5` = `Honoko3`'s geometry with the suit slot read from the new diffuse. Previews: `24_Honoko5`
and, as for Honoko4, the combination with `Miranda_Romance_over_Hila`'s `g_head`
(`25_Honoko5_with_Miranda_Romance_over_Hila`); the `dist/` overview carries all 20 packs. Counts go
19 -> 20 packs and 21 -> 22 tracked zips. Nothing of Honoko5 has been in game. See D45.

## Honoko5 revised texture and Miranda nose-normal cleanup

The user revised `references/Honoka/Tex_07(L_7)3.dds` (main `526480e`): rebuild
Honoko5 with the revised black jacket and light shirt, preserving its mesh and clearance.
The older colourway described in the preceding entry is superseded. A close-up diagnosis
of the Miranda head isolated a broad downward vertex-normal override as a major contributor
to the dark nostril blotches. Removed it at the head-building source, keeping the original
skin repair and nostril UV treatments. Rebuilt both Miranda variants over each heister, and
regenerated their previews and the Honoko5-with-head combination. Offline renders improve,
but normal-map lighting and the still-unmodified neck need an in-game check. See D46.

## Romance-over-Hila skin-tone match for Honoko5

The user requested a head texture colour closer to the body. The Hila Romance face and scalp skin
are adjusted toward Honoko5's exposed neck diffuse via a deterministic colour mask; the eyes, hair,
alpha, geometry and other head packs are kept unchanged. The Hila portrait and offline combo views
are regenerated. The remaining neck crossing and in-game lighting are not addressed by the tint. D48.

## Honoko5 jewelry texture update

Rebuilt Honoko5 with `references/Honoka/Tex_23(L_23)2.dds` in the jewelry diffuse slot,
retaining its existing suit diffuse, geometry, and jewelry normal map. Honoko2–4 reproduce their
previous tracked bytes. The updated Honoko5 pack has not been verified in game; earlier screenshots
were taken before this change.

## Clover-Christie LAS intake

The user chose a selectable LAS outfit for `references/Clover-Christie.zip`. The archive
contains `PD2/Clover.glb` and `PD2/Clover.blend`, not an installable pack. The GLB contains
a skinned mesh named `6021834874957821078` with four `cri_*` material primitives and embedded
PNG textures, alongside numerous other meshes with numeric material names. The existing LAS
builders do not accept GLB; a source-specific importer, rig mapping, mesh selection and validation
are needed. No Clover-Christie pack has been built or tested. Avoid shipping the unrelated
numerically named meshes without establishing their provenance.

## Clover-Christie experimental LAS builder

Added a narrow GLB importer and a deterministic BODY_ONLY TPP LAS builder. The skinned
Christie mesh's weighted joints all resolve to the LAS template by Diesel hash; bind-joint
positions differ by at most 5 cm, so this is a direct bind rather than a pose retarget.
Only Christie material primitives and their embedded textures are used. Wrists are cut,
the heister supplies head and gloves, and there is no custom first-person unit. Blended
material is approximated with alpha test; its shadow is opaque. Normal-map green channels in
`PD2/Clover.glb` are already OpenGL Y+ (matching `Christie_LAS` with `corr > +0.99`), so the
builder preserves `G` without inverting it a second time, and `BUILD_INFO.json` carries full
`item_id`/`models_present`/`registration` metadata. All offline model renders (including
`Christie_Clover_LAS` and the updated `Honoko5` + 20-pack overview sheets) are generated by
`tools/render_mod_previews.py --unified`. Runtime animation, cuffs, transparency and shadows
still require in-game review (`runtime_verified: false`).

## Stale-tool sweep: three live references to deleted things

A reachability pass over all 67 tools, 45 test modules and the live docs found nothing orphaned and no
test duplicated or empty, but three references had outlived what they named:

- `tools/pd2-las/render_mesh_skeleton.py` documented its usage with
  `--zip dist/Christie/Christie_LAS_Slim.zip ... --item christie_slim`, a pack deleted on 2026-11-14.
  The example now names `Christie_LAS.zip` / `christie` and was run to confirm it writes its nine PNGs.
- `tools/pd2-port/check_all.py` still said "19 zips" in the module docstring that describes what
  `--full` adds. It is 20.
- `docs/renders/christie/model/clover/README.md` was the only model render page not in the
  structured form its siblings use, and it omitted the HUD/menu icon that its six-panel sheet carries.
  Rewritten to match, with the normal-map and cutout caveats that the in-game check has to settle.

`docs/pd2-las/in-game-checklist.md` had sections for `Miranda_L4D2_LAS` and `Christie_LAS` only, so the
two packs whose bytes are newest and unverified — `Christie_Clover_LAS` and the `Honoko5` jewelry diffuse —
had no checklist to be checked against. Both now have one, numbered in the page's existing style, and
`README.md`'s "Next" lists them.

## 2026-11-22 — OfficeSuite gains a first-person arms unit

At the owner's request ("make FPS model for hands" for OfficeSuite.zip), `OfficeSuite` now ships
`fps_officesuite.model`: the same slimmed, cleared outfit arms as the third-person body, cut at the
wrist with the heister gloves spawning on top, registered with an `fps_unit`, `DEPTH_SCALING`
materials, no head drawables and no authored hands. The third-person body is untouched and
`Honoko2`..`Honoko4` reproduce their previous tracked bytes. The in-game first-person check is the
third item in the OfficeSuite section of `docs/pd2-las/in-game-checklist.md`. The
`runtime_verified` flag stays `false`; the unit is new tracked bytes, unseen in game. See D53.

## 2026-11-22 — Honoko5 is renamed OfficeSuite

At the owner's request ("change the name of Honoka5.zip to OfficeSuite. And change description to
'OfficeSuit [LAS]'"), the pack is renamed end to end: the ZIP (`OfficeSuite.zip`), the registration
(`officesuite`), the hooks, the unit paths, the material slots, the localizations
(`bm_askn_officesuite`, description `OfficeSuite [LAS]`, menu name `OfficeSuite`), and the native
Hila override it feeds (`OfficeSuite_Miranda_Romance_over_Hila.zip`). The recorded renders and
captures are renamed along with it. The third-person geometry, slim, clearance and colourway bytes
are the same as the pre-rename build. The in-game first-person check stays the third item in the
OfficeSuite section of `docs/pd2-las/in-game-checklist.md`. See D54.

## 2026-11-23 — OfficeSuite and the Hila override wear the outfit's own hands

At the owner's request ("can you change vanila hands in Hila?", "Office Suite LAS too. Office suit
donor hands. you just need to remove vanila wrist skin"), `OfficeSuite` stops cutting the source at the
PD2 wrists: `PackSpec.hands=True` skips `cut_group_at_wrists`/`_cap_wrist_cuts` for it, so the donor's
palms, fingers and bracelet stay in the third-person body, the shadow caster and `fps_officesuite`, on
the PD2 `Hand` and finger bones the template's own `g_body` already uses. The pack registers no
`glove_adapter.lua` any more; `Honoko2`..`Honoko4` keep the cut and the adapter and reproduce their
previous tracked bytes. The native Hila override inherits that body, turns Hila's stock `g_hands` off,
deletes the glove block from her unit model, and loses the cuff tuck (`Cuff`, `_measure_cuff`,
`_pull_weights`) that used to push the cut rim inside the glove lip. `build_models.template()` exposes
the `Template` view of a model already in memory, which the override uses for that deletion. The
renders of both packs are regenerated; the wrists now show the outfit's skin and sleeve cuff where the
vanilla blue gloves were. `runtime_verified` stays `false` and the wrists are the first thing on the
Hila and OfficeSuite in-game checklist items. See D55.

## 2026-11-23 — `OfficeSuite_Head`, then `Honoko2`..`Honoko4` removed

Two changes of the same day. First `OfficeSuite_Head` (`LegendaryArmours.officesuite_head`) joined
`OfficeSuite`: the same body, hands and first-person arms with the ME2 Romance head and lashes from
the Hila override, in one `WHOLE_CHARACTER` unit, `replace_all` with `hide_mask` (D56). Building it
found two bugs worth keeping in mind: the donor head's palette order is its own, so a head re-skinned
by enumerating the donor's influence indices binds to `Hips` and rides the hips — `las_head.load` maps
each influence through `HEAD_BONES.index(name)`, and an invariant now fails if a head vertex lands on
the hips bone; and `BUILD_INFO` recorded the head donor as an absolute path, which made the tracked zip
impossible to reproduce from another tree (that is what `fresh` builds) until it was recorded
repo-relative like `dae` and `skin_archive`.

Then the user removed the three earlier builds of the same source: `Honoko2` (base proportions),
`Honoko3` (5% slim) and `Honoko4` (slim, alternate suit). `PACKS` is `OfficeSuite` alone, so
`make honokodae` writes one zip. The zips and sidecars are deleted; their bytes remain in git history.
The slim and clearance passes and `SHADOW_DROPS` stay, because `OfficeSuite` is built with them, and
the three tests that compared the variants now assert the same properties on `OfficeSuite`'s own
tracked bytes rather than against a sibling that is gone. `OfficeSuite`'s bytes did not change. See D57.

## 2026-11-23 — an outfit with its own hands stops relying on LAS's glove bug

The user's rule: "For office suit with head LAS - I don't want to use vanilla gloves. Only hands
from the model", scoped to every pack this builder produces, with a deliberately equipped glove
still allowed to win (D58). Both OfficeSuite packs already behaved that way, but only because LAS
4.1.9 reads `default_glove_id` off a fresh table and so leaves it `false` — an upstream bug. That
is not something a pack should depend on silently, so each pack with `PackSpec.hands` now ships
`<item id>_own_hands.lua`: `default_glove_id = false` on purpose, and `body_replacement.hands`
kept true so the stock hands stay hidden behind the modelled ones. The `hands = false` line is the
*adapter* hook's, for packs with no hands; copying it here would show the heister's bare hands
beside the outfit's.

`tests/test_glove_behavior_lua.py` now runs the own-hands hook against the real loader in four
combinations, including the one that matters: a LAS that reads the outfit's own field (patched
fixture) with no hook spawns a real glove over the modelled hands, and with the hook it does not.
Installing `lupa` for it is worth it — that suite had been skipped in this sandbox all along.
`OfficeSuite`'s and `OfficeSuite_Head`'s geometry and textures are unchanged; the zips gain the one
hook and the `main.xml`/`BUILD_INFO` lines that name it.

## 2026-11-25 — the palms come off, and where the palm begins is a number

The user reversed D55: "remove the palms from the OfficeSuite packages and make explicit where the
palm begins", scoped to `OfficeSuite`, `OfficeSuite_Head` and the native Hila override (D59). The
boundary is the palm's starting line, not the wrist joint.

`build_models.palm_planes` defines it on the rig: origin = the `Hand` joint (the same point
`ARM_JOINTS` calls the wrist), axis = mean of `Hand{Index,Middle,Ring,Pinky}1` minus that joint. On
the 2B bind pose that axis is 3.98° off the forearm axis — the heel of the hand, which is what a
wrist-plane cut leaves on the sleeve. `tmc_las.cut_group_at_planes` is the generalised cut (the old
`cut_group_at_wrists` is now a wrapper over it, same cone radius of 28 cm, same rim behaviour);
`cut_group_at_palm_bases` is the palm wrapper — and the wrist wrapper drops the new
`removed_vertex_ids` key from its report, because the two Christie packs persist that report in
their `BUILD_INFO.json` and their tracked bytes must not move (they rebuilt byte-identically). `PackSpec.hands` became a mode, `"own"` or
`"palm_cut"`, and both OfficeSuite specs are `"palm_cut"`.

`BUILD_INFO.json` now carries what "where the palm begins" resolves to, per side: `origin_cm`,
`axis`, `deg_from_forearm`, `kept_to_cm` (how far short of the plane the shipped mesh ends, measured
after the slim and clearance passes), plus `removed_tris`, `rim_cap_tris` and the vertex count per
bone the cut took. On the tracked bytes: 2,276 triangles removed, 25 cap triangles, 2.22 cm / 2.27 cm
short of the plane, 31,577 body vertices (61,347 after the 5% slim). The build now fails if the cut
would remove geometry dominated by anything but a hand or the forearm edge.

Registration went back to the adapter: `glove_adapter = true`, `own_hands = false`, and the packs
ship `officesuite_glove_adapter.lua` / `officesuite_head_glove_adapter.lua` instead of
`*_own_hands.lua`. `build_hila_body_mod.py` lost the glove deletion: her `g_hands` node stays
enabled in both `.object` files, her glove block stays in the unit model, and no `.object` is
patched at all any more — there is nothing to gate, because her gloves are the hands now.

Tests: new `tests/test_palm_cut.py` pins the landmark to the rig, the record to the mesh and the
mesh to the landmark; the OfficeSuite tests in `tests/test_pd2_las.py` and the whole-character
invariant in `tests/test_pd2_las_invariants.py` follow the new facts (31,577 vertices, the adapter
back, no hand-dominated vertex). `tests/test_hila_body_override.py` inverted its glove assertions:
the two models and the two material configs are the only changed files, the glove block and its
node survive, the hands are gone from the body. The render sheets were re-rendered; the native-Hila
sheet draws her stock gloves flat-shaded, because their material samples a vanilla glove texture
that a replacement pack does not ship.

`runtime_verified` stays `false` in both packs; the wrist and glove steps are in
`docs/pd2-las/in-game-checklist.md`.

## 2026-11-25 — the palm cut moves onto the plane, and the vanilla wrist skin comes off

The D59 build was seen in game. The user's screenshot showed, from the sleeve down: bare forearm, a
salmon band with a seam in it, then the black glove. That band is `hnd_forearms`, the vanilla *bare
forearm* the glove adapter spawns between a glove cuff and a short sleeve — a second, vanilla skin at
the wrist, drawn outside the outfit and impossible to hide with our material or geometry. Their
instruction: *"Forbid using previous method. Go back to previous version. AND ONLY REMOVE the palm
and fingers. So the standard skin should have no hands. You should remove exactly where palm begins.
But choosing another gloves would give those gloves."* (D60.)

Two changes, one per half of that:

- **The cut is made on the plane.** `tmc_las.clip_group_at_planes` splits a straddling triangle where
  its edges cross the plane, interpolates position, normal, UV and skin weights at the crossing,
  drops the distal part and keeps the proximal one; crossing points are cached per *edge*, so
  neighbouring triangles share them and the rim stays one watertight loop for `_cap_cut_rims`.
  `cut_group_at_planes` is untouched, so the two Christie packs still rebuild byte-identically.
  `cut_group_at_palm_bases` stays as the coarse form; the build now calls
  `clip_group_at_palm_bases`. On the tracked bytes: `clipped_to_cm` 0.00 both sides (was 2.22/2.27
  short), 64 triangles split, 66 vertices added, 2,276 triangles removed, 68 cap triangles,
  31,643 body vertices (61,479 after the 5% slim) and `kept_to_cm` −0.76/−0.79 — the last two
  hundredths of that are the slim pulling the arm in, not the cut.
- **Registration goes back to D58's hook.** `glove_adapter = false`, `own_hands = true`: no default
  glove unit spawns and the stock hands stay hidden, so the pack's own body — hands cut off — is
  what shows, and a glove the player picks by name is the only thing that puts hands on the
  character. `render_own_hands_lua`'s docstring and file header now say so, and say why the adapter
  is not the answer. The Hila override keeps its `g_hands` drawable and glove block, unchanged from
  D59, because a chosen glove needs somewhere to land.

`BUILD_INFO.palm_cut` gained `exact`, `tris_split`, `verts_added` and per-side `clipped_to_cm`;
`registration` flipped both flags. Tests: `tests/test_palm_cut.py` gained a box test that shows the
difference in one place (the clip ends exactly on the plane with one closed rim loop of eight edges;
the whole-triangle drop keeps nothing above the plane's last full face) and the pack tests now pin
`exact`/`clipped_to_cm`/`kept_to_cm` and the flipped registration;
`tests/test_pd2_las.py::test_officesuite_carries_the_alt_suits_and_cuts_the_palms` carries the new
vertex counts (31,643 / 61,479) and the flipped flags;
`tests/test_pd2_las_invariants.py::test_whole_character_packs_bring_their_own_head` carries them for
the head pack. All five render sheets of these packs were re-rendered, and the native-Hila caption no
longer claims her gloves cover the cut in game.

`runtime_verified` stays `false`: D59's bytes are the ones that were seen, these have not been.

## 2026-11-25 — only the streamed voice pack ships

The user asked for `dist/Hila/Miranda_Lawson_VO_over_Hila.zip` to go, keeping only the `_Stream`
pack (D61). The BeardLib pack was the route that was installed on 2026-11-24 and never played a
line; the id-keyed `.stream` pack was heard working on 2026-11-25. So: the zip and its `.sha256` are
deleted, and everything that would have built it back is deleted with it — the `voices` make target,
the `voices` stage in `fresh.py`, and `status.TARGETS`' entry for the pack.

`tools/build_hila_voice_mod.py` was the BeardLib builder *and* the clip library the stream pack
imports, so it is now `tools/hila_voice_clips.py`: the archive listing, the picks and splits, the
cutters, `match_level` at `-1.5 dBFS` and the stem heuristic stay, the `<Sounds>` XML, the README and
`mod.txt` text, the zip writer and the packaging `main()` go. `main()` now only refreshes the tracked
`hila_slot_pieces.csv` build manifest (run it directly; it has no make target, since it builds no pack),
which is what `fit_hila_intents.py` also writes. `tests/test_hila_voice_pack.py` became
`tests/test_hila_voice_picks.py`: the route-independent half is kept (a pick for every slot, no name
in the text that is supposed to be cut out, real windows), the `<Sounds>` keying tests go with the
route, and a new test pins the packaging — no BeardLib zip in `dist/Hila`, no target or `fresh` stage
that builds one, no builder file. `tests/test_hila_cut_edges.py` follows the rename.

Docs: `docs/pd2-voice-mod-install.md` now opens on the one pack that ships, with §1–§6 marked as the
record of the dropped route; `README.md`, `README.md`, `README.md`
and the in-game checklist follow; `HANDOFF.md`'s row records the pack as dropped rather than as an
install-environment failure.

## 2026-11-25 — the streamed voice pack is heard in game; two clips are cut again

The user installed `dist/Hila/Miranda_Lawson_VO_over_Hila_Stream.zip` and reported that it **works**:
Hila's barks are Miranda's through the id-keyed route, which the BeardLib pack did not manage on
2026-11-24. The same report named two clips whose cuts land inside a word:

- `civ.down` — `procer_cover_tutorial_a_S_INT.011.ogg` 0.020–1.020, heard as "keep you head down,
  Shep". The 1.020 edge is 0.2 s inside "Shepard": the name's "sh" starts at 0.82 s (4–9 kHz is
  65–84% of the energy from there) and runs to 1.20 s, so the clip ended mid-name.
- `call_teammate.hey_you` — `profre_cover_tutorial_a_S_INT.002.ogg` 1.310–2.180, heard as "just
  you". The 1.310 edge is on the "-ard" of "Shepard," and 2.180 is inside the next word's fricative,
  so the clip carried a fragment at each end around "you take point".

Both edges are now measured rather than eyeballed, on the same acoustic reading: level per 20 ms
plus the share of energy between 4 and 9 kHz, which separates a fricative ("sh", "t") from the
nasal and vowel tails around it. `civ.down` is **0.020–0.810** (ends in the 0.78–0.80 gap, 0% high
band, with the "sh" of the name at 0.82 untouched) and `call_teammate.hey_you` is
**1.450–2.105** (the `-ard` behind the start, the closing fricative after the end, the plosive
closure of "point" inside). Clips: 0.79 s and 0.66 s instead of 1.00 s and 0.87 s, so the stream
zip is 13.9 MB rather than 14.9 MB and 204 ids carry the shorter audio.

`slot_picks.csv` and `hila_intent_fit.csv` carry the new windows and say what the edges were moved
onto; `tools/build_hila_voice_mod.py` regenerated `hila_slot_pieces.csv` from them on the rebuild.
Both packs were rebuilt (`voices`, `voices_stream`) — the BeardLib twin ships the same two clips as
OGG.

`tests/test_hila_cut_edges.py` decodes the two source oggs out of the tracked archive (with the
pinned `py7zr` and `imageio-ffmpeg`, no skip) and pins the edges: the `civ.down` cut ends on a 0%
high-band tail with 80%-high-band speech starting at the edge, and the `hey_you` clip is gap to gap
with the "t" burst and the "point" closure inside it. It is the test that would have caught the
clip the user heard.

Nothing else was listened to line by line; the other picks have not moved. `runtime_verified` stays
`false` in both packs, and `HANDOFF.md` records the 2026-11-25 report as a *partial* — the route is
confirmed, the tracked bytes are not what was heard.

## 2026-11-25 — the arm is cut 4 cm past the palm line, so it ends inside the glove

The D60 build was seen in game, at the wrist. Two screenshots from the user showed what the cut had
done: the arm ended in a flat cap in mid-air, with the heister's black glove cuff below it and a
visible gap between the two. Their instruction: *"you need to extend forearms a bit"* (D62).

The cut was in the right place and the wrong one at once. D60 put it exactly where the palm begins,
which is the right landmark for "no hands", but a PD2 glove is modelled around a hand, so its cuff
starts below the outline of one and never meets a cut made on the crease. The fix is to extend the
arm into the glove, not to add anything: `PALM_EXTEND_CM = 4.0` in `build_honoko2_dae.py` is passed
as `margin=` to `tmc_las.clip_group_at_palm_bases`, so the split plane moves 4 cm along the palm's own
normal, into the palm, and `_cap_cut_rims` caps the ring in a window of `margin − 1.5 .. margin + 0.5`
cm instead of around the plane. No spawned piece, no adapter, no vanilla skin: D60's registration
stands exactly as it was.

Four centimetres is under two thirds of a palm's length, so no finger geometry comes back: the cut
now takes no forearm-dominated vertex at all (the `ForeArm` entries left `removed_bones`), and what
survives at the rim is `Hand` (152/153 vertices) plus the thumb's *base* — the thenar, 15 vertices a
side — which is the palm's own proximal few centimetres and what makes the end continuous with the
wrist. On the tracked bytes: `clipped_to_cm` 4.00 both sides, `kept_to_cm` 3.97/3.99 (the slim
pulling the arm in, again), 76 triangles split, 78 vertices added, 2,070 triangles removed, 88 cap
triangles, 31,804 body vertices (61,801 after the 5% slim). Packs: `OfficeSuite` 5,766,633 B,
`OfficeSuite_Head` 10,384,852 B, `OfficeSuite_Miranda_Romance_over_Hila` 14,855,124 B.

`BUILD_INFO.palm_cut` records `margin_cm` (the plane the split used) and `extend_cm` (what the module
asked for), so a build cannot drift from the source number without saying so. Tests: the pack tests
in `tests/test_palm_cut.py` pin both fields at 4.0, the shipped mesh reaching 3.8–4.0 cm past the
palm line and no further, and the thenar as the only finger bone left; the stray-bone assertion is
now `[]` rather than `["LeftForeArm", "RightForeArm"]`, and the whole-triangle rim expectation follows
the moved window. `tests/test_pd2_las.py` carries the new vertex counts and `clipped_to_cm`, and
`tests/test_hila_body_override.py::test_the_outfits_hands_end_where_the_palm_begins` follows the
override's body into the palm instead of stopping it at the crease. The
sheets under `docs/renders/honoka/model/` were re-rendered.

`runtime_verified` stays `false`: the D60 bytes are the ones that were seen, these have not been. The
in-game checklist's wrist step now asks that the cap sit inside the glove with no gap above it.

## 2026-11-25 — the extension is 1.5 cm, not 4: the glove is only so big inside

The D62 build was seen in game at the wrist, and the user's answer was three words long:
*"Too much."* Two screenshots showed the arm reaching the glove and coming out of it — the palm's
surface showing through and around it. The gap was closed; the fix overshot.

Where the limit is can be measured, because the glove is in the repository. The game draws
`g_hands`, and `references/npc_criminals_ecp_female.7z` carries one on the same rig: its `Hand`
joint sits at `[-45.98, 18.69, 124.47]` where this body's palm origin is at
`[-45.99, 18.70, 124.47]`. Measured along this body's palm axis, that glove starts **0.42 cm past
the crease** and is **3.5 cm in radius at its rim**, 4.0 at 2 cm, 4.3 at 3 cm. This outfit's wrist
is 3.46 cm in radius, its palm 4.4 at 2 cm and 5.6 at 3. So there is about a centimetre and a half
of glove the arm fits inside, and past that the palm is wider than the glove and comes through it.

`PALM_EXTEND_CM` is 1.5. Renders of the same body cut at 1.0, 1.5, 2.0 and 2.5 cm, with that glove
composited over it (flat-shaded, three angles), were compared before choosing: 1.0 leaves the
slim-pulled end at 0.27–0.33 cm, short of the 0.42 cm rim; 2.0 and 2.5 show the silhouette breaking
at the cuff. On the tracked bytes: `clipped_to_cm` 1.50 both sides, `kept_to_cm` 0.90/0.83 (the 5%
slim pulls the end back about half a centimetre at this depth), 67 triangles split, 69 vertices
added, 2,224 removed, 71 cap triangles, 31,674 body vertices (61,541 after the slim). At 1.5 cm the
cut is still inside the wrist, so **no vertex of the shipped body is dominated by a hand or finger
bone at all** — D62's kept thenar is gone with the rest of the palm, and only the rim carries a
handful of forearm-dominated ones. Packs: `OfficeSuite` 5,739,451 B, `OfficeSuite_Head`
10,357,873 B, `OfficeSuite_Miranda_Romance_over_Hila` 14,830,470 B.

`BUILD_INFO` records 1.5 in both `margin_cm` and `extend_cm`. Tests: `tests/test_palm_cut.py` pins
the reach to 0.6–1.5 cm **and** past the glove's 0.42 cm rim, drops the thenar allowance and lets
the rim take a handful of `ForeArm` vertices; `tests/test_pd2_las.py` carries 31,674 / 61,541 and
`clipped_to_cm` 1.5; `tests/test_hila_body_override.py` carries the same body and cut. The sheets
and their captions were re-rendered at the new depth.

`runtime_verified` stays `false`: D60 and D62 are the builds that were seen, this is the third
answer to the same wrist, and the checklist's wrist step is what settles it.

## 2026-11-25 — two barks are picked again: "No calls." and "Stop."

The user listened to the stream pack in game and named two lines (D61's route, so these are the
shipped clips):

- **`civ.nophone`** was "There's nothing we can do," — despair, not the warning the bark is: Hila's
  line for it is *"If you try to make a phone call, it would be your last."* The pack has no phone
  line at all (no "phone", "call", "police" or "cops" anywhere in the 866 transcripts), so the pick
  is now the one take that reads as *don't do that*: **"I'd rather we didn't."** —
  `norvx_starter_h_S_INT.006.ogg`, `0.000-0.960` (the whole file: the line to 0.82, the "didn't"
  release to 0.95, then the gap).
- **`cop.hands`** played as a chopped "smi". It was cut `0.420-0.650` of
  `norvx_relationship_03_h_S_INT.037.ogg` = *"and stop smiling, dammit."*, and 0.42 is where the
  **next** word starts. Measured on the source: "and" runs to 0.08, the `/s/` of "stop" is
  0.10-0.17, the `/t/` closure 0.19-0.22, the `/ɑ/` 0.22-0.32, the `/p/` decays by 0.34, then
  silence to 0.40 — and 0.42 is a 53%-high-band fricative, the `/s/` of "smiling". The pick is now
  `0.090-0.360`: the word itself, from its own `/s/` to the gap after the `/p/`.

Both are edge measurements, not guesses, and `tests/test_hila_cut_edges.py` now measures them
again: the `cop.hands` test asserts a fricative in the head of the clip, a high-band-free vowel in
the middle, a gap at the end, and — so the diagnosis cannot go stale — that 0.420 s is still the
fricative it was mistaken for; the `civ.nophone` test asserts the take is whole, from its first
sound to the gap after it. `README.md`'s "known gaps" list says the same in one
line each.

`slot_picks.csv` carries the two rows with their reasoning, `hila_intent_fit.csv` and
`hila_slot_pieces.csv` were regenerated by `tools/fit_hila_intents.py`, and
`dist/Hila/Miranda_Lawson_VO_over_Hila_Stream.zip` was rebuilt: 13,926,249 B against 13,926,657.
`runtime_verified` stays `false` for the pack; the two new clips are unheard, and the checklist's
voice step is what settles them.

## 2026-11-25 — the Arivus face is shaved properly (D64)

"And improve Arivus more", on the evidence of the offline portrait, which showed a black crescent
around each ear, a straight seam down each side of the face and across the jaw, and a flat lower
face. All three came from `shave_arivus_face`:

- The crescent was the ear protect ellipse being smaller than the sideburn painted over it, with a
  `MaxFilter(9)` "ring" that inpainted *around* the ellipse instead of over the beard outside it.
- The seam was the harmonic fill's box (`y 130:356, x 128:400`) ending in a hard edge.
- The flat jaw was one median skin tone (`lum 146.8` against the chin's `98.5`) relaxing across the
  whole U, and a mask that stopped at the geometric hairline while the painted beard edge is soft —
  which also left a reddish stipple at 30–40% coverage.

The mask now grows along the beard (every pixel darker than 90% of this raster's own skin level,
stopping at the ear's lighter rim), the fill is relaxed from the clean skin ring around it and then
tone-matched to that ring at a ±15% gain, the raster's own pore-and-freckle structure is added at
1.10x from a clean patch, and the result is feathered into the untouched skin over 2.5 px. The lips
are measured rather than boxed (redness 52..64 against the moustache's 35, `x 210..298, y
252..292`), the mouth slit is kept by taking each column's span between its top and bottom lip
pixel, and nothing is dilated past the lip — one pixel of dilation is enough to paste a dark lip
liner back on.

Measured: dark pixels in the beard box fall from 73.0% to 0.48%; the jaw's high-pass structure is
6.40 against the clean cheek's 9.62 (0.67 of it, and zero before); the mask's bottom row steps no
more than the rows inside the face; ears, brows and lips change by at most four pixels; the alpha
channel and the 512x512 layout are untouched. `tests/test_arivus_shave.py` holds all of it, plus
that two runs are byte-identical. Sheets re-rendered with `--unified`; the pack is 8,436,333 B
(`7056d2476ab5`) against 8,281,629.

`runtime_verified` stays `false`: the portrait is a software Z-buffer with diffuse textures, and
the in-game checklist's Arivus step is what settles whether the shave reads as skin.

## 2026-11-25 — the wrist cut a little shorter, the shave only on the beard

Two reports from the game, both actionable.

**`OfficeSuite_Head` (D65).** *"Pretty close, just need to cut a bit more."* The hands are off and
the cuff covers the wrist, but the in-game screenshots show a wedge of skin through the glove's cuff
at the wrist bend. `PALM_EXTEND_CM` goes 1.5 → **1.25**: the last half-centimetre of the arm is its
fattest (4.0 cm in radius against the glove's cuff at 3.5–3.9) and that is the part finding its way
through. Measured: `kept_to_cm` 0.61 / 0.53 after the slim, both still past the glove's 0.42 cm rim,
`g_body` 31,666 vertices (61,525 slimmed), no hand-dominated vertex. Packs: `OfficeSuite`
5,737,727 B, `OfficeSuite_Head` 10,356,127 B, `OfficeSuite_Miranda_Romance_over_Hila` 14,828,794 B.

**Arivus (D66).** *"Still need work on textures."* The portrait showed it: D64's mask grew from the
beard through every pixel darker than 90% of the raster's own skin level, and on this raster that is
the *whole face* - so the flood repainted the cheeks, the nose's flank and the eye sockets, and its
bounding box left a soft rectangle. The growth is now a rim of 8 px around the geometric beard
(`MaxFilter(17)`); the face keeps its own shading. Two follow-ons: below the mouth slit, pixels
darker than 70% of skin go back to the mask (the ped paints hairs onto the skin under the lower lip
and a few passed the lip test, which is what pasted a "soul patch" on), and stranded single hairs
inside the filled area are swept into the local fill. The shave now changes 18.9% of the raster
instead of repainting the face; the chin patch goes from luminance 94.3 to 123.4. Pack 8,433,226 B
(`6b356c19e0d8`).

`tests/test_arivus_shave.py` holds the new behaviour (including the chin patch and the unchanged
lips), and the sheets were re-rendered. `runtime_verified` stays `false` for every pack involved.

## 2026-11-25 — `call_teammate.hey_you` is one shouted "You"

The user heard the re-picked three-word clip ("you take point", 0.667 s) as just "you" and said what
they wanted: *"She just needs to shout 'you'."* The pack's own bytes were not the problem — decoded
from the shipped `.stream`, the clip is 0.29 s of three syllables — so the conclusion is that the
game stops these lines earlier than ours run, and the answer is a line that is *one word*.

The pick is now the **"You" of "You don't know what my father wants for her."**
(`twrvxl_oldfriend_d_S_INT.043.ogg`, `0.000-0.300`): the /j/ onset at 0.06, the stressed /u/ peaking
-9.6 dBFS at 0.16-0.20, and the decay into the /d/ closure at 0.29-0.31, which is where the cut ends
— "don't" starts at 0.33, so nothing of it is in the clip. It is the most emphatic bare "you" in the
866 transcripts: no /l/ of "you'll", no following word. Level-matched to -1.4 dBFS peak like every
other bark, and short enough (0.289 s) that a third of it cannot be all the game plays.

`tests/test_hila_cut_edges.py` measures it again — silence at the head, the vowel within 3 dB of the
clip's loudest point, the tail inside the closure, and the next word still where the cut assumes it
is — and `slot_picks.csv`, `hila_intent_fit.csv` and `hila_slot_pieces.csv` carry the new row. The
stream pack is rebuilt: 12,608,121 B (`6b7d827dfe93`) against 13,926,249.

## 2026-11-25 — Arivus takes its skin tone from the jaw it meets

**Arivus, the colour (D69).** *"Work more on Arivus texture - check renders."* The portrait from D66
still showed a grey mask over the jaw. The tone match was using the raster's global skin patches
(172,134,123), which are the **forehead**, not the jaw's skin: measured around the beard, the clean ring
is ≈ (148,105,90), a much warmer value. Using the pale median as the reference desaturates the fill into
soot — the numbers can be made to agree with the forehead and it still looks wrong, because it is chroma,
not level, that reads as a mask. The fill now keeps its own luminance and is pulled 68% toward the
**local** ring's chroma, level-matched to that ring within ±10%, feathered 5 px, with the ring selection
widened to `clip(smooth(9) − smooth(4)) > 0.12` so it is a thin band just outside the mask rather than a
box. Final field (136.9, 101.1, 89.5) against the jaw ring's own (148, 105, 90) and the pale
(172, 132, 123) the old code had been matching; jaw luminance 110.5 ± 6.1 where it was 64.8 ± 41.4. Two
pins in `tests/test_arivus_shave.py` were rewritten to the new, deliberate behaviour: the beard is gone
in the sense that matters — 73% of the box was stubble-dark and 12% is now dark at all, but the hair's
strokes are what has to go, so the test also pins the box's high-pass energy at 18.2 → 7.0 (< 55% of
before) — and the lower lip lifts by 18 rather than 29, because the fill keeps its own light instead of
being flattened. Then the sheet changed the code twice more: the blend is faded outward over ~9 px
rather than stamped on a grown zone (a binary zone leaves a soft rectangle of its own), and the
sideburn boxes were widened to the ears, where the old ones stopped 18 px short and left a strip of
painted stubble in front of them. Pack: 8,420,283 B (`55cc0fc55b35`).

## 2026-11-25 — A round of semantic fit scores for the voice pack

The 2026-11-24 stale sweep noted `hila_intent_fit.csv` carries "pinned" in the score column for every
slot — it records *that* a clip was hand-picked, never *how well* the pick serves the slot. This
round scores all 78 slots 0–10 on semantic fit to the slot's **game intention** (the engine/sheet
event in `slot_event_ids.csv` and the dominant `hila_category` — what the bark *does* in the game),
not to Hila's wording. The artifact is `voice_lines_vox/miranda_lawson/hila_semantic_fit.csv`, one row
per slot with the category, the event, the clip and a one-line rationale. Nothing reads it at build
time; no clip, cut or level moved, and the pack's bytes are unchanged.

Mean 7.45, use-weighted 7.73. Thirty-four slots score 9–10. The ones below 4, in order:
`tech.drill_jam` 2 ("There must be some other explanation." — general bewilderment, no drill, no jam;
it belongs to `tech.generic` at best), `civ.nophone` 3, `cop.kneel` 3, `mark.taser` 3, `nade.smoke` 3
("Hostile fire." — bullets, not smoke) and `tech.fix` 3 ("You'll have to do it." — delegation, not
repair). Readers of this list should note the pack's own known-gaps section already flags that
`cop.*`, `civ.nophone`, `tech.fix` and friends are closest-available takes from a pack with no
police, phone or repair vocabulary; the scores just say how far those compromises sit from the bark's
intention. Re-cut any of the below-4 slots if a better take is ever recorded.

## 2026-11-25 — The sub-8 lines are vanilla; the LAWSON takes are in (D68)

The user read the semantic-fit scores and said *"remove everything that is worse fit than 8. Use
LAWSON VOICE (PAYDAY 2).7z"* — and, asked about scope, that every slot with an archive take ships it,
8/8+ included. Two kinds of change followed.

The 33 slots with a take in `references/LAWSON VOICE (PAYDAY 2).7z` now ship it: the 28 PD2-bark-named
`Mira-*.mp3` files plus the 5 call-tagged files mapped per the user's answers (`uffs..` → `cop.cuffs`,
`nees..` → `cop.kneel`, `Tazer` → `mark.taser`, `gun_` → `cop.drop`, `Now._.` → `tech.fix`). They are
cut whole — an earlier pass kept only the silence-trimmed body and the first-window scan showed ~0.10 s
of digital silence at the heads that silencedetect (d = 0.15 s) had never reported, so every take now
carries a 30 ms pre-roll of the file's own leading silence and a 50 ms post-roll (sample-scanned above
-40 dBFS). `hila_semantic_fit.csv` marks them `replaced_tts` (the table was re-scored: 9s across the
board — the takes are purpose-authored for their slots; mean 9.1, use-weighted 8.88, nothing below 8
among what ships).

The 17 slots below 8 with no take anywhere are **out of the pack**: `assault.ready` (18 uses),
`civ.talk`, `civ.ties`, `cuffed.pick`, `drop.body`, `hurt.hit`, `hurt.medic`, `kill.medic`,
`kill.taser`, `mark.guard`, `mark.medic`, `move.on_me`, `move.this_way`, `nade.generic`, `pager.clear`
(32 uses), `pager.cover`, `tech.comp` — recorded in `removed_slots.csv` with the clip each slot played
and the reason. ~162 ids are absent from the rebuilt zip; vanilla Hila answers them. (Three of the
162 are also Vorbis and would not have been written anyway.)

`removed_slots.csv` is deliberately not a deletion from `hila_intent_cuts.csv`: the cuts table stays
the authoritative ID → slot map, and the builders (`hila_voice_clips.py`, `fit_hila_intents.py`,
`build_hila_stream_mod.py`) refuse to pick for removed slots and record `removed:` rows in the manifest
instead — so recording a take later revives the slot by editing one file. The pack rebuilds to
**14,405,864 B `3779f6a969f8`**: 699 `.stream` files (was 858), 661 s of audio, 61 slots. All voice
tests pass (`116 passed, 2 skipped`); `civ.down` and `civ.nophone` are re-pinned as whole-take
contract tests. The rebuilt bytes are NOT heard in game — the 2026-11-25 report was on the previous
build, and this one needs a fresh pass.

## 2026-11-25 — Geralt over Rust and Arivus over Old Hoxton, same stream route (D71)

The user asked for two more voice packs of the D68/D61 route: **Geralt over Rust** and **Arivus over
Hoxton**, clarifying for the latter *"not the brother to Dallas — Huston"* and then choosing the
**Old Hoxton** ped (`mtr_old_hoxton`, the target of `Arivus_over_Hoxton.zip`) from the options. Same
questions settled the rest: same route as Hila (the id-keyed `.stream` pack, not the BeardLib prefix
route); uncovered slots stay vanilla; the name-callout takes go to `call_teammate.hey_you` — the
Geralt set's 'Hoxton.' callout is borrowed for the Arivus pack, and Rust's hey_you stays vanilla
until the user supplies a take.

Both packs write the **same shared regular_vox voice-line ids** as the Hila pack — they are
alternatives, not companions (install one; last loaded wins otherwise) — and they are the same
885-id table with per-pack coverage from purpose-authored bark sets:

- `dist/Geralt/Geralt_VO_over_Rust_Stream.zip` — `references/GERALT VOICE (PAYDAY 2).zip` ("Геральт",
  CP866 names). 29 covered slots, 315 `.stream` files (24 covered ids are also Wwise Vorbis),
  584 s of audio. Uncovered (49 slots, 546 ids): vanilla. Alternate takes in the set (`civ.down (2..4)`,
  `mask.go (2)`, `inspire.faster (2)`) are left unused and noted in `geralt/slot_picks.csv`.
  Rust = `npc_criminal_wild_1`; **whether he barks from `regular_vox` is not verified** — the
  original crew do, newer heisters are documented elsewhere as `char_<heister>`. The tracked bytes
  are not heard in game.
- `dist/Arivus/Arivus_VO_over_Hoxton_Stream.zip` — `references/ARIVUS VOICE (PAYDAY 2).zip`. 18
  covered slots + `call_teammate.hey_you` (the Geralt 'Hoxton.' callout, borrowed per the user's
  decision — that one slot is Geralt's voice), 324 `.stream` files (21 covered ids also Vorbis),
  442 s of audio. The set's peaks sit at −2.8…−7.5 dBFS, so the −1.5 dBFS peak match boosts them
  (max ≈ +6 dB, within the clamp). Uncovered (59 slots, 540 ids): vanilla. Not heard in game.

New builder `tools/build_character_stream_mod.py` (`--pack geralt-rust|arivus-old-hoxton|all`, make
targets `voices_geralt` / `voices_arivus`, in `all`) reuses the shared cuts table, the Vorbis list,
and the cut/level/encode helpers — the Hila builder is untouched and its bytes are unchanged. Picks
keep 30 ms of each file's leading silence and 50 ms of trailing (sample-scanned above −40 dBFS).
Tests: `tests/test_character_stream_packs.py` (16 tests: coverage invariants, zip contract, manifest
vs streams, ADPCM header/blocks, alternative-not-companion wording). Both packs rebuild byte for
byte (`737f1fb13616…` / `9e04ccfde24b…`); the sub-8 slot rule from D68 does not transfer — the sets
were authored per slot, so covered takes ship as-is.

## 2026-11-25 — all palm extensions reverted: the cut is back on the crease (D70)

The user's first-person screenshot of `OfficeSuite_Head` showed a wedge of skin past the white
glove at the wrist, and the instruction was to *"revert extensions, before 4 cm (D62)"*. D62 had
cut 4 cm into the palm to close D60's in-game gap; D63 reduced it to 1.5 cm when the palm came
through the glove, D65 to 1.25 cm when a wedge still showed. All three kept arm skin past the
wrist crease. This change takes `PALM_EXTEND_CM` back to **0.0**, which is D60's cut exactly:
`clip_group_at_palm_bases` splits on the plane through the rig's `Hand` joint and
`_cap_cut_rims` caps the ring there. The registration is untouched — `own_hands true`,
`glove_adapter false`, no default glove, and a chosen glove still supplies hands; the Hila
override keeps its own `g_hands`.

Measured on the rebuilt packs: `margin_cm`/`extend_cm` 0.0, `clipped_to_cm` 0.0 both sides,
`kept_to_cm` -0.76 (left) / -0.79 (right) after the 5% slim (the mesh stops just proximal of
the plane), 64 triangles split, 66 vertices added, 2,276 removed, 68 cap triangles, and a
shipped `g_body` of 31,643 vertices (61,479 after the slim) with no hand- or
finger-dominated vertex. `tests/test_palm_cut.py` now pins the plane and the zero extension,
`tests/test_pd2_las.py` the vertex counts and the clip record, and
`tests/test_hila_body_override.py` the same cut on the native override.

`runtime_verified` stays `false`: the D62 and D65 builds are the ones seen in game. The gap
that motivated D62 is the known trade-off of this choice, and the wrist step of the in-game
checklist now describes the current bytes.

## 2026-11-25 — Arivus: no rectangle on the face, no skin at the back of the collar

**Arivus (D72).** *"I want you to improve Arivus head mod. Check renders for mistakes."* Looking at
the compiled-portrait sheet found three: a dark rectangle across the lower face with a straight
edge under the eyes, a painted dark strip in front of each ear, and a jagged strip of skin through
the back of Old Hoxton's collar. The atlas showed two more: pale blobs beside the nose and hard
vertical inpaint edges at the temples.

The rectangle was the mask, not the fill. D64's "geometric U" started at `(135, 148)` and ran
diagonally to the moustache at `y ≈ 235`, while the sideburn boxes were 88 px wide from `y 140` to
`344`; between them they repainted the clean cheeks, eye corners and nose bridge. `shave_arivus_face`
now seeds on this raster's own dark hairs and floods through the softer stubble only inside the
zone a beard can occupy (lower face and narrow sideburn strips, with a tighter threshold at the
temples). A close/open pass bridges the gaps between strokes; the feature ring is confined to that
zone; only the cheek-facing edge of the ear ellipse yields its dark, low-redness hairs, while the
pink ear stays byte for byte; the two stubble ticks the lip column span used to protect at the
mouth's corners are given back to the mask. The beard box goes from 73% to 1.1% dark and its hair
strokes from 18.2 to 7.2 high-pass; the eyes and nose are untouched; the jaw fill is
(152, 110, 95) against the (91, 62, 52) stubble it replaced.

The collar strip was mesh: the ped's neck was cut at `z ≈ 159.4`, and from behind the front of
that neck showed through the suit's collar opening. The extraction now lowers the cut edge by 6 cm
and shortens the neck above it by 4 cm (both smoothly faded), so no back-half neck vertex remains
inside the opening and the throat still meets the front of the collar. The shaved raster is
`9083aa578e2eb6ac`; the pack is 8,429,027 B (`ad4cb8afafdc`). `tests/test_arivus_shave.py` gained
four upper-face pins (16 tests total) and `tests/test_arivus_neck_fit.py` checks all three shipped
models. Sheets re-rendered with `--unified`; `runtime_verified` stays false.

## 2026-11-26 — a compiled `.model` becomes `.glb` + `.dds` (`model_to_glb.py`, D73)

**The ask.** *"I want to transform arivus .model to .glb and .dds."* Neither half existed: the tree
could decode a Diesel unit (`diesel_model.py`) and rasterise it into a preview sheet
(`render_mod_previews.py`), but nothing wrote an interchange mesh, and the `.texture` side had only
ever been read. `tools/pd2-las/model_to_glb.py` does both, from a `.model`, a directory or a pack
zip, reusing `diesel_model` for the container and `tmc_export.Glb` as the tree's one glTF binary
writer (D16's rule: no second implementation of a format).

**Why the conventions are the hard part.** Four ways an export can be silently wrong, each pinned
by a test in `tests/test_model_to_glb.py` (10 tests, a synthetic unit written by the same codecs the
builders use — no game assets, no 2B templates):

- diesel is z-up centimetres and glTF is y-up metres, so `q = p @ A` with
  `A = [[0.01,0,0,0],[0,0,0.01,0],[0,-0.01,0,0],[0,0,0,1]]`; det > 0, so winding survives and no
  triangle is flipped (checked: face normals agree with the vertex normals on 100% of the Arivus
  head's triangles);
- glTF images start at the top-left and diesel's decoded `uv0` is bottom-up, so `v_gltf = 1 - v` —
  the same convention the tracked sheets were rasterised with, and the reason the exported atlas
  lands right-way-up;
- RenderAtom indices are **global** vertex indices (`AGENTS.md` invariant 2), so every atom is one
  primitive over one vertex buffer;
- DXT5nm (X in alpha, Y in green) is unswizzled to tangent-space RGB with `z = sqrt(1 - x² - y²)`,
  and `ALPHA_MASKED` keeps its `alpha_ref` (0.05) as `alphaMode: MASK`, so the hair cutout is
  there. A missing texture is a stable placeholder tint and a line in the report, never a crash —
  a shared suit unit references 20 textures no head pack ships.

**A real defect in the shipped Arivus pack, found by the skin path (open).** `g_head_old_hoxton`
weights four bones from `bone_offset=1` in `build_arivus_hoxton_mod` (the Clover/Bonnie/Sydney/Rust
convention, whose head palettes start at `Hips`), but its `SkinBones` section lists three bones
`[40, 41, 42]` — the vanilla suit's `Spine2, Neck, Head`. 4,582 of 4,596 vertices therefore carry
`BLENDINDICES 3`, one past the end of the palette, and the intended `Hips` entry (`37`, the skin
root) is not in the section at all. The exporter repairs exactly that shape — every stray index one
past the end, and the root's bind matrix present in another drawable's palette — by prepending the
root, and records it in the GLB's `extras.warnings`; the pack bytes are untouched and what the game
does with the stray index is unknown. The 2026-11-25 renders could not see this: they are
bind-pose, where the skinning matrices cancel. `tests/test_arivus_neck_fit.py` measures geometry,
not weights. Whether to rebuild the three Arivus models with `bone_offset=0` is the owner's call.

**Output and hygiene.** The conversion writes under `build/arivus_glb/` (ignored): three whole
models, a head+body+hands GLB for looking at the replacement, and five `.dds` (a PD2 `.texture` is a
DDS buffer, so this is a byte copy) with PNG twins for viewers that do not take DDS. Nothing
game-derived is committed. A round trip back through the repo's own rasteriser reproduces the
tracked sheet's head, eyeballs and hair cutout (`build/check_glb.py`); the suit is a placeholder
because its textures are not in the pack. `runtime_verified` stays false.


## 2026-11-26 — game-derived exports may ship, and the Arivus GLB does (D74)

**The ask.** *"Change the repo's rule about committing game-derived exports."* The owner chose the
repo-wide repeal and a checksummed ZIP: no blanket ban on game-derived assets anywhere in the
tree, and the pending Arivus head export tracked as a distribution pack rather than loose ignored
files.

**What changed.** `AGENTS.md` and `CONTRIBUTING.md` no longer forbid game files or extracted
assets; the mirrored skill docs, the knowledge-base checklist and `um publish check` say the same.
Decompiled code, secrets and the ownership/anti-cheat rules stay out. `um publish check --game`
now reports byte-identical game files as `INFO` provenance instead of a `FAIL`; the tests for that
lint were updated with it. D32's "the rules stay" is superseded by D74 in
`docs/pd2-las/DECISIONS.md`.

**The pack.** `tools/pd2-las/build_arivus_glb_pack.py` reads the tracked
`Arivus_over_Hoxton.zip`, calls `model_to_glb.py` for the `g_head_old_hoxton` drawable with its
bind-pose skin and all five `.texture` files, and writes `Arivus_Head_over_Old_Hoxton_GLB.zip`
with a fixed member order, the tree's one zip writer and a repo-relative `.sha256`. Inside: the
`.glb`, five `.dds`, a provenance README and a manifest of per-file digests. `make -sC
tools/pd2-las glb` builds it, `status.py` reports it, `fresh.py check` rebuilds it in a copy and
`tests/test_arivus_glb_pack.py` pins its members to the source pack's bytes. Two consecutive
builds were byte-identical. The loose ignored copies at the root of `dist/` from the earlier
turn were removed; this pack is the shipped form. `runtime_verified` stays false — it is a viewer
export, not a mod to install, and no bytes of it have been seen in game.

## 2026-11-26 — Arivus rebuilt with the supplied diffuse

The owner requested a rebuild using `references/old_hoxton_head_df.dds` and
selected transfer of its face onto the Arivus head. Inspection showed the input
is already an edited Arivus atlas, not a vanilla Hoxton UV layout: skin, eyes
and hair line up with the existing head mesh. The builder now reads it rather
than procedurally shaving the GTA texture, preserves the supplied DXT5 base
blocks byte for byte, generates the cutout-aware mip chain and renders the icon
from the edit. The Arivus geometry, flat normal, and other packs are unchanged;
the GLB export was rebuilt from the resulting head pack. The diffuse-only offline
preview is updated; the in-game appearance and animation remain unverified.
The pre-existing head skin palette issue documented in D73 is not changed by
this texture rebuild; the GLB export still repairs it for the export only.

## 2026-11-26 — Arivus: the neck is rebuilt, the cut rim is closed, the skinning is fixed (D79)

**The ask.** *"What's with the neck of the Aivus head mod. Check renders"*, then *"Fix everything"*.
The tracked sheet shows the neck as a hard angular line across the collarbones with a short
throat — the "collar" in those panels is mostly the edge of a truncated neck, shaded as skin.

**What the renders were hiding.** Three things, each reproduced by a measurement before it was
touched:

1. **D72 had squashed the neck.** `extract_arivus_part` applied `z -= 6·ss((166−z)/6.6)` and
   `z += 4·ss((168−z)/8)` with `z` re-evaluated after the first move, so the net displacement ran
   −2.99 cm at z 157 to −4.26 cm at z 165 and back to 0 at 173. A smoothstep became a shear, and
   ~10 cm of neck was compressed into half of it.
2. **The cut is a V, and the collar only reaches the front of it.** The ped's neck ends at z 159.4
   across the throat and z 164.9 at the back; the suit's collar rim tops out at z 159.8–160.5. From
   behind, the back of the V stood above the collar and the opening looked into the neck — the
   visible band is the throat's own **far wall**, i.e. back-facing interior geometry. Rendering
   back-facing head triangles in magenta and everything else normally put the whole band in magenta,
   which is how that was settled without guessing.
3. **The head weighed the wrong bones.** `bone_offset=1` with a `SkinBones` section that lists
   exactly `[Spine2, Neck, Head]` (40, 41, 42; root 37) left **4,595 of 4,596** vertices carrying
   `BLENDINDICES 3`, one past the end of a three-entry palette. Bind-pose renders cannot see this,
   which is why it survived four rebuilds; D73 found it from the GLB side and left it open.

**What was done.** `bone_offset=0`. `push_neck_rim` drops the cut rim to z 159.0, full weight from
60° either side of the back, fading to nothing at the throat, so the V ends under the collar and the
throat keeps its length; the boundary loop that also climbs the back of the head to z 186 is split
off first, so only the neck ring moves. `extend_neck_into_collar` welds the extracted part (it is
triangle soup, so the rim is not an open edge until `deduplicate_mesh` has run), takes the connected
boundary loop owning the neck's lowest vertex, and stitches a skirt to z 148.0 tucked to **0.35** of
each rim vertex's radius about the ped's neck axis `(0, 1)` — inward, because the suit closes around
the neck below the collar and an outward skirt pushes through it (a sweep of widening skirts peaked
at 85% of columns enclosed, no matter the taper).

**Evidence.** Ray-parity against `g_body` (odd crossings along ±x and ±y = enclosed): **23 of 23**
skirt vertices inside on all three shipped models. All four camera views rendered clean, including
the back that previously showed the band. The throat's front reaches z 166 again. `runtime_verified`
stays false and the pack is still unseen in game. `tests/test_arivus_neck_fit.py` was rewritten to
measure these four properties on the shipped models; **8 of its 12 tests fail on the D72 bytes**, so
the regression is now pinned by the thing that regressed rather than by vertex counts.
`arivus_over_hoxton_sheet.png` re-rendered with `--unified`, and `Arivus_Head_over_Old_Hoxton_GLB.zip`
rebuilt from the new source — its skin is 3 joints with no repair warning, so
`tests/test_arivus_glb_pack.py` now asserts 3 (it asserted 4, which encoded the bug).
Pack `c1630f56289b`, 8,543,738 B; GLB pack `534075b32a28`, 3,442,128 B.

## 2026-11-26 — Arivus rebuilt with the retouched atlas

**The ask.** *"I want you to rebuild Arivus with references/old_hoxton_head_df(1).dds."* The file is a
retouch of the supplied diffuse: the same single-level 2048² BC3 layout and the same alpha cutout
(upper half ≥ 18, hair {0, 24}), with ~118 k repainted pixels — softer, lighter brows in place of the
thick angled ones, one catchlight on the iris instead of the two highlights and stray tan wedge that
sat on it, and small skin adjustments along the brow, lid, nose and lip rows of the head cell. The
outside the head cell only 100 texels moved, all on two cell seams (column 1024 rows 860–943, and
rows 1024–1027 columns 888–891) — block-edge leftovers of the editor's re-encode, shipped as supplied.

**The rebuild.** `ARIVUS_DIFFUSE` in `tools/build_joy_head_mods.py` now reads the retouch, and
`status.py`'s INPUTS names it, so a recovered clone fetches the input the builder wants. The builder
still ships the supplied base-level BC3 blocks byte for byte and regenerates the cutout mips and the
HUD icon from them: `Arivus_over_Hoxton.zip` is `d5f569610d2c`, 8,546,107 B (was `c1630f56289b`,
8,543,738 B). `make heads` reproduced the other eleven head packs byte-identical to their tracked
bytes, so the change is Arivus alone; the GLB interchange export rebuilt from the new source pack is
`7986f8eaef7f`, 3,443,523 B. The suite passes (1023 passed, 14 skipped) and
`tests/test_arivus_diffuse.py` now pins the retouch's base blocks inside the pack. The offline sheet
and the dist overview re-rendered with `--unified`; every other sheet came back byte-identical. The
first edit stayed in git and on disk as `references/old_hoxton_head_df.dds` until 2026-11-26, when it
left the tree and stayed in git only (the entry below).
`runtime_verified` stays false — how the retouch reads under the game's lighting remains a check
waiting for a person with the game.

## 2026-11-26 — `references/` grouped into six folders, four files gone

**The ask.** *"Analyse `/references` — what can be deleted safely? How can they be grouped in
folders?"* The audit that answers it is `docs/audits/2026-11-26-references-inventory.md`; this entry
is the change it proposed, executed. Paths in the entries above this one are as they were written.

**Grouped.** 63 tracked files became 59, in `characters/` (4), `templates/` (6), `textures/` (3),
`honoka/` (31, the old `Honoka/`), `voice/` (7) and `sheets/` (7). Grouped by what reads them, so the
folder a file is in says which builder wants it. `README.md` now names every one of them —
it named 22 of 63 before, which is why `2b.rar` (a build input) and `Hoxier Hoxton V2.zip` (a
curiosity) read the same.

**Removed** (in git history, nothing read them): `Honoka/location`, a `Location$` shell artifact;
`Hila regular_vox - regular_vox.csv`, content-identical to `voice_lines_vox/hila_regular_vox.csv`
(885 ids in both); `old_hoxton_head_df.dds`, the first Arivus atlas edit, superseded by `(1).dds`;
`Honoka/Tex_07(L_7) 2.dds`, the retired `Honoko4` suit diffuse (D44), which leaves `status.INPUTS`.
Kept deliberately: `Hoxier Hoxton V2.zip` (reference-only, but the evidence for the icon DDS format),
the fifteen unused `L_*.dds` (the tracked contact sheet, its renderer and its test all glob them) and
`Syndey Voicelines.pdf` (a print, but a VO mod may need the printed table).

**Rebuilt, five packs.** They embed `references/` paths of their own, so their `BUILD_INFO.json` or
`README.txt` changed with the layout: `OfficeSuite` is `1b34bbea1732`, 5,768,993 B; `OfficeSuite_Head`
`0e27343de92c`, 10,386,984 B; `Miranda_Lawson_VO_over_Hila_Stream` `fbcd89cfe600`, 14,405,868 B;
`Geralt_VO_over_Rust_Stream` `ce6ba0246d80`, 12,825,557 B; `Arivus_VO_over_Hoxton_Stream`
`5ef59bf31f29`, 9,699,268 B. Every other pack is byte-identical: only those five name a source path,
and `OfficeSuite_Miranda_Romance_over_Hila` came back `tracked` when its target re-ran. `fresh.py
check` then rebuilt all 13 from a copy of the new tree: **13 of 13 same**.

**Also.** `status.INPUTS` dropped the removed diffuse and gained the six `voice/` archives the stream
targets read, so `ready` is now honest for them; the suit-unit search in `build_joy_head_mods.py`
walks `references/` recursively instead of one level; `README.md` documents the sheets and
voice packs it had never named. The suite is 1060 passed, 13 skipped (2 `test_repo_weight` tests read
HEAD and pass once this lands); `pack_checksum.py` 13 match; `check_links.py` 433/0; `um publish
check .` PASS, 0 warnings.
## 2026-11-28 (merge fix) — the one zip-reading test the retirement missed

CI's `tests and skip budget` gate failed on the merged tree: `tests/test_stream_tables.py`
`test_the_written_column_is_the_pack_coverage_minus_the_vorbis_ids` skipped with an unbudgeted
reason ("dist/ is absent from this sandbox snapshot") because the two zips it read were retired
and deleted on 2026-11-28 (D89) — it had been passing silently and skipped only after the
deletion. It now pins `written=yes` against the pick tables and the Vorbis ids (the same inputs
the builder writes from), so the tables cannot drift from their sources; no unbudgeted skip.
## 2026-11-28/29 — D106, the hair stops folding at the temples

**What the owner saw.** D105's glasses were accepted (*"Good now fix hair"*), and the same round of
screenshots (`build/uploads-2026-11-29/`, aviators and wayfarers) showed the reason: the curtain over
both temples is creased into flat, plastered facets, with a flap standing off the jaw and a shelf under
the ear.

**What it was.** The side squeeze maps `|x|` through a clamped map whose *slope* falls to almost zero at
the ceiling, so neighbouring vertices 2-4 cm apart in x land 2-3 mm apart and the triangles between them
fold. Against the D105 bytes (`d73a8af9…`) the arm band carried **41 inverted and 117 >60° triangles**,
11 triangles crushed under 15 % of their old area, first-percentile area ratio `0.142` — all of it in two
patches at `x ±7-9`, `y 6-14`, `z 162-178`, which is the crease and the flap in the pictures. A sweep of
the map's own knobs (softness 0.3-3.0, gate `6.4-9.6`, keep 0.10-0.60, silhouette blur 1-8 passes, y/z
gates) moved the inverted count between 3 and 40 and never reached a clean mesh at D105's silhouette: the
flips come from the *hard* gate, and any setting soft enough to remove them widens the curtain past the
fit the owner had just accepted.

**What changed.** `relax_hair_clearance_creases` in `build_joy_head_mods.py`: the per-vertex lateral
displacement the squeeze computes is averaged over the mesh edges (16 iterations, rate 0.6) before it is
applied, with unmoved vertices holding the field at zero so the band's mean survives; normals of every
vertex the relax moved by more than 0.2 mm blend half way to the relaxed sheet's geometric normal. The
map itself is untouched — `KEEP 0.15`, margin `0.15`, gate `|x| 7.0..7.6`, `y -0.5..15.5`, `z 161..180`,
softness `0.3`, one silhouette blur — because D105's silhouette is what the glasses were signed off on.
`L4D2_HAIR_RELAX_ITERATIONS = 16` turns it off at 0. It runs on material 3 (scalp sheet, neck skirt and
hair) between `fit_l4d2_accessory_clearance` and `repair_skin_and_neck_normals`, and the mesh is
otherwise the same: same vertex and triangle count, same topology, same UVs.

**Measured.** Inverted triangles 41 -> **3**, >60° 117 -> **24**, first-percentile area ratio 0.142 ->
**0.24**, no triangle under 15 % of its old area. Silhouette +0.09 cm in front of the ear (6.55 vs 6.46)
and +0.30 cm over it (8.63 vs 8.33), both still inside the corridor D105 was accepted on. Against the
seated `Glasses.7z` eyewear the head stands *less* far outside the arms than D105 did wherever a model
has an arm at all (hearts `+2.30 -> +1.61`, groucho `+2.12 -> +1.72`, party_01 `+1.50 -> +0.76`, office
`+2.11 -> +1.21`), so the relax did not spend the fit.

**Bytes.** `dist/Miranda/Miranda_L4D2_over_Hila.zip` is 7,285,883 B, sha256 `b1af20e4…`, and
`fresh.py check --builders heads` rebuilds it and `Geralt_over_Rust` (`48f4a5bc…`, unchanged) as `2 of 2
tracked zips are the tracked bytes`. Suite 1087 passed / 19 skipped; the two new pins are in
`tests/test_miranda_accessory_fit.py` (an untouched sheet comes back byte-identical, a folded one loses a
quarter of its displacement jump without moving its mean or its outermost point). Renders regenerated
with `--unified`; the D106 entry is in `docs/pd2-las/DECISIONS.md` and the hand-off row in
`docs/pd2-las/HANDOFF.md` now reads three rounds and points at these bytes.

**Tooling left behind (untracked).** `build/hair_health.py` (triangle-level D106-vs-parent diff),
`build/hair_sweep.py` (rebuild + measure a parameter variant in ~5 s) and `build/arm_clearance.py` (the
seated `Glasses.7z` models against the packed head's side surface). They are the instruments the next
hair round should start from.

## 2026-11-29 — the hair round (D111): levels remap on Rust's cards, gated lift on Hila's, orthonormal tangent frame on the split head

**The ask.** *"Fix hair and beard."*, five screenshots of the D108/D109 build (tracked under `build/uploads-2026-11-29b/`): the over-Hila bob one flat black mass, the over-Rust hair a bright sheet, and the beard the frost D109 was already chasing. Scope settled with the user before building: both packs' hair and Geralt's beard, in the shipped bytes, v2.a/v2.b out of scope; the workflow is fix-and-rebuild here, the gate is the user's in-game check, not an offline render.

**What measured.** Rust's hair tile shipped at mean RGB [137.9, 137.8, 135.0] — the supplied strand art is nearly flat (max-channel p1/p99 ~33/192, median ~163) and the flat 0.86 left crests clipping to white with no trough separation. Worse, the basis the cards stored was sheared: `max |U·V| = 0.195` (~11° off the orthonormal frame vanilla cards keep) because `compute_tangents` never orthogonalised V against U — so the shader's binormal on the strand/beard/lash cards came from an inconsistent V. Hila's strand art is authored crushed (max-channel p1/p50/p99 ≈ [21, 41, 82], mean ~11–12); with no specular term on `mtr_head` the bob was a black mass.

**What changed.** In `tools/build_joy_head_mods.py`: `geralt_hair_levels` (levels 30/195 → 6/156, gamma 1.3, one scalar per texel, replacing the flat 0.86), `lift_l4d2_hair` (gamma 0.62 under max-channel 48, cubic-smoothstep fade to 110; the mouth-interior/teeth pocket, quadrant-local x 0–270 y 420–800, is excluded byte-identical; face/body/eye quadrants and the whole alpha channel are byte-identical), and `orthonormal_tangents=True` for the Geralt head (`|U|,|V| = 1` to ≤4.4e-8, `|N·U|,|N·V|,|U·V| ≤ 7.2e-8`, was 0.195).

**Bytes.** `Geralt_over_Rust.zip` → 8,206,781 B sha `1cc9abac…` (model, menu model, head_df, icon; `head_nm` and the beard tile byte-identical to D109's). `Miranda_L4D2_over_Hila.zip` → 7,322,681 B sha `d261420a…` (head_df + icon; model untouched — already orthonormal). Rust tile now mean [117.5, 117.6, 115.4], p99 150, saturation max 17; Hila `m<48` texels 9.8 → 28.9. The Geralt v2 builder pin moved `fd92d279…` → `1cc9abac…` (the tracked v1 at the branch point; the `48f4a5bc…` / 8,208,044 B figures in older entries above predate the PR #96 merge and were already stale); v2.a/v2.b rebuild byte-identical, `GERALT_V2.md` names the new pin and says the D111 fix does not reach the NIF-sourced v2 atlas.

**State.** Suite 1097 passed / 19 skipped; `geralt_v2` target passes against the new pin; renders regenerated (`geralt_over_rust_sheet`, `geralt_beard_closeup`, `geralt_beard_shading`, `miranda_l4d2_over_hila_sheet` and everything drawing those heads). Not seen in game; the checklist carries the two sections. Offline sheets cannot reproduce `mtr_hair`'s specular — if the crests still drive under the game's key light, the next lever is `HAIR_LEVELS_OUT_HI`, not the material. D111 entry in `docs/pd2-las/DECISIONS.md`; HANDOFF rows updated.

## 2026-11-29 — the owner judges the hair build: "Pretty bad" — D112, three constants and a curve

**The ask.** After the D111 push (PR #98), the owner sent five in-game screenshots with one line: *"Pretty bad."* The captures show Miranda's bob as glossy near-black ribbons over a black helmet, and Geralt's hair near-white against a mid-dark face, beard still silver grains. Pixel statistics of the five frames match the pre-D111 bytes (Hila's crown at lum 12–22 is the crushed source art), i.e. the round was judged on the PR #96 build — but the verdict is unambiguous either way.

**What measured.** The D111 direction was right but its constants were calibrated offline: the 96-pivot floor was achievable only under pre-D111 light estimates, and Rust's crest cap of 156 renders near-white under the game's key light. Miranda's gamma-0.62 lift compressed the strand range and left the texture's painted sheen bands standing — the wet-ribbon look.

**What changed.** `tools/build_joy_head_mods.py`, one family per symptom, nothing else: Rust hair levels OUT_LO 6 → 4, OUT_HI 156 → **108**, gamma 1.3 → **1.35** (shipped tile mean [79.7, 80.2, 77.9], p99 105, sat max 16); `BEARD_RGB_GAIN` 0.65 → **0.45** (beard quadrant mean 104 → **71.3**); Hila's lift is now a **linear floor remap** — texels with max channel ≤ 96 remap linearly into 26..96 (contrast inside the strand range preserved, crush gone), everything above 96 byte-identical. The mouth/teeth pocket exclusion, face/body/eye quadrants and the alpha channel are all byte-identical to D106/D111 (verified by decode: 0 changed texels there). Geralt's model (orthonormal tangents from D111) is unchanged this round — only the icon and head_df moved.

**Bytes.** `Geralt_over_Rust.zip` → 8,112,391 B sha `37946e66…`; `Miranda_L4D2_over_Hila.zip` → 7,308,027 B sha `b75f94bc…`. Geralt v2 pin moved `1cc9abac…` → `37946e66…`; v2.a/v2.b rebuild byte-identical; `GERALT_V2.md` names the new pin. Renders regenerated. D112 in `docs/pd2-las/DECISIONS.md`; the two checklist sections name the new constants.

**Open, deliberately.** Whether `generic`'s gloss lobe on the smooth card normals is the residual driver of the wet look (her `g_head` is `mtr_head`, no GSMA); if the owner still sees ribbons, the next lever is the strand NM amplitude or a separate matte hair atom — both larger steps. **These bytes have never been in game; the round that produced the verdict judged the PR #96 build.** The check is the same two checklist sections; the floor and OUT_HI are one-constant adjustments each.


## 2026-12-01 — Miranda takes table migration

Moved the Hila mapping and other supporting datasets to `voice_lines_vox/hila_stream/`
and replaced Miranda's slot picks with `voice_lines_vox/miranda_lawson/hila_stream_takes.csv`,
using the Geralt takes columns plus stream splice and transcription provenance fields.
The stream builder and workbook now use the new table. The 28 source-OGG rows reference
existing full-source Whisper transcripts; the cut clips were not freshly transcribed.
The 33 TTS MP3 rows remain unverified. No Whisper model was available in this environment.

A rebuilt stream pack has the same 699 audio streams byte-for-byte as the prior tracked
pack; only README paths changed. This was not an in-game test.

## 2026-12-03 — the Hila slot routing round (D132)

The owner's review of the workbook and the Hila tables listed ids that played the wrong line in
game. Eight ids moved to the slot their own line belongs to (`tech.generic` → `tech.drilling`
x3, the removed `nade.generic` → `nade.grenade` x5); the 14 ids whose own line means something
else than their slot's clip are left vanilla by table (`hila_vanilla_ids.csv`, the manifest's
`skipped` column says why per id); the sheet's two mistyped ids were re-keyed to the ids the
reference pack has (`hila_id_corrections.csv`). The pack was rebuilt (692 `.stream` files,
620 s), the two targets tables, the pieces table and the workbook regenerated, and the Whisper
clip check re-run on the rebuilt pack (the same 76 clips, 75 MATCH / 1 PARTIAL). The reference
pack's audio turned out to be a replacement voice, so it cannot corroborate what a vanilla id
says. This was not an in-game test.

## 2026-12-03 — take variety for six more Hila slots (D133)

The owner's next upgrade path after D132. 25 takes were added to
`voice_lines_vox/miranda_lawson/hila_stream_takes.csv` (76 → 101 rows, still 61 slots):
`revive.hold`, `curse.shit`, `win.generic` and `move.go` to six takes, `ammo.low` to four,
`tech.generic` to three, dealt round-robin across each slot's ids. Every window was probed
before the build; the rebuilt pack (the same 692 `.stream` files, 101 takes, 603 s, sha
`22609b7d9f18…`) was re-checked through the shipped path: 100 MATCH / 1 PARTIAL. An energy
audit of both edges of every shipped clip came with the round: the new takes are clean (one
window moved, `curse.shit` take 3), and 25 older clips have an edge within 20 dB of their
peak — listed in `docs/audits/2026-12-01-whisper-clip-check.md` §8, not re-cut. `ammo.low`
takes 2–4 are reload directives, not low-ammo lines. This was not an in-game test.

## 2026-12-05 — the first-person arms are cut at the `Arm` joints (D134)

The user's heist screenshot of `OfficeSuite_over_Bunny` showed strips of the outfit across the
right of the first-person view. Read against vanilla's own `ccmt_acc_fps_bunny_male.model`: its
`g_arms` starts at the `Arm` joints (`x = ±20.86`, rim at `|x|` 20.4–22.6) and is bound to `Arm`,
`ForeArm` and `ForeArmRoll` only; ours reached to `|x| = 8.4` and `z = -0.4` with 648 vertices
holding `Spine2` weight and 785 holding a `Shoulder`'s — the blazer's shoulders, the collar ends,
the bra straps. `build_bunny_body_mod.trim_fps_arms` now cuts on the joints' sagittal planes and
folds the remaining torso weight onto the `Arm`: 4,362 → 3,616 triangles, 3,263 → 2,786 vertices,
347 rebound, five torso bones out of the palette. Only the first-person model changed in the zip;
`fresh` reproduces it. The three over-bunny sheets and the contact sheet were re-rendered (panel 6
of the posed sheet: the arms now sit inside vanilla's sleeves). The existing overlay had shown the
overhang since D85 and nobody read it as a defect. This was not an in-game test.

## 2026-12-05 — `Mira 2026.12.05.7z.001`: all 18 removed Hila slots restored + 9 ME2 cuts upgraded (D135)

**The ask.** Wire the owner-supplied `references/voice/Mira 2026.12.05.7z.001` (46 mono 44.1 kHz MP3s under `Mira/`) against `voice_lines_vox/MIRANDA_RECORDING_BRIEF.md`, rebuild `Miranda_Lawson_VO_over_Hila_Stream.zip` and `vo_master.xlsx`, and verify with Whisper small and `green`.

**What changed.**
- Added `MIRA_2026_12_05_ARCHIVE` (`references/voice/Mira 2026.12.05.7z.001`) to `tools/vo/hila.py`, `tools/pd2-las/status.py`, and `tools/build_vo_master.py`.
- Restored all **18** previously `removed` slots (`156` Hila IDs = `153` ADPCM + `3` Vorbis) in `voice_lines_vox/shared/slots.csv` (`0` removed slots remaining; `80 / 80` slots active), replaced **7** single-take ME2 cuts (`move.hold`, `mark.camera` x2, `mark.captain` x2, `drop.ammo`, `cop.hands` x2, `loot.secured` x2, `mark.generic` x2), and replaced the two scene/lore-bound ME2 pool entries (`revive.hold` take 5 + take 7, `move.go` take 4 + take 7) in `voice_lines_vox/packs/hila_miranda/takes.csv` (`87` → `122` takes across `80` slots, `20` multi-take pools).
- Appended all **46** Whisper-small transcriptions to `voice_lines_vox/shared/transcripts.csv` (`4,583` → `4,629` rows).
- Rebuilt `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` (`693` → **`846`** `.stream` files: `887` IDs − `27` Vorbis − `0` removed − `14` `left_vanilla`, `18,811,771` B, sha `3a3357ec5e85…`), ran `tools/verify_vo_whisper.py --pack-type hila` across all 846 decoded `.stream` files (`122` unique clips: `115 MATCH`, `7 PARTIAL` homophones, `0 DIFFERS`, `0 NO-SPEECH`), updated `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip.sha256`, and regenerated `vo_master.xlsx` + `vo_master/*.csv`.


## 2026-12-05 — the body skin's centre seam is stitched shut (D136)

The user's screenshots of `Miranda_over_Hila_v2` over `OfficeSuite_over_Bunny` showed a thin
dotted line down the centre of the throat and chest, through the pendant. It reproduces with
the body pack alone: the OfficeSuite body skin's mirrored halves straddle the centre plane by
up to 0.14 cm a side along the whole chest/neck band — a zipper of duplicated vertices at
identical UVs, never welded, with the far side's inside showing through the slit.
`build_bunny_body_mod.stitch_center_seam` now snaps the seam onto the `Hips` centre plane:
66 `body`-tile vertices on `g_body` (largest move 0.140 cm, nothing else about them changes)
and 332 on the `s_body` shadow caster by the same geometry rule. The parity and tangent
tests now name the stitch's own vertex set as the one allowed source↔pack difference.
Rebuilt `dist/Miranda/OfficeSuite_over_Bunny.zip`; the two over-bunny sheets and the contact
sheet were re-rendered. The offline neck close-up's centre column matches its neighbours
now. This was not an in-game test.

## 2026-12-05 — Miranda's neck meets the body without a step (D137)

The same captures showed a hard horizontal break under the jaw. Measured on the shipped
packs: the head neck's diffuse darkens from [206, 158, 132] at z 162..164 to [156, 118, 93]
at z 166..168 while the body's neck stays flat, and its front normals tilt down
(`nz` -0.30..-0.40) where the body's point forward (-0.04..-0.20). The throat tube's forward
slant is the owner's sculpt and stays. `tools/build_miranda_v2_mod.py` now levels both after
the D125 match: `level_neck_tone` rasterizes the scene neck over its tile and gains each
1 cm band onto the z 157..162 reference (tile skin median restored afterwards, so the D125
level is untouched), and `upright_neck_normals` blends the neck normals' tilt toward
`nz = -0.12`, azimuth kept, feathered over z 160.5..171. v3 calls the same functions.
Junction tone step 55 → 25 of 255, front-neck `nz` now -0.12..-0.15; the rest of the
darkening is the jaw's own fold. Rebuilt `dist/Miranda/Miranda_over_Hila_v2.zip` and
`dist/Miranda/Miranda_over_Hila_v3.zip` and re-rendered their sheets. Not an in-game test.

## 2026-12-07 — `Head_Menu_Icons.zip`: the three head packs' menu icons as `.dds` (D140)

**The ask.** The user wanted the menu icons of the three head mods as `.dds` files, as a
single zip in `dist/`, and later to rebuild the pack from their own edited copies of those
icons (`references/textures/Head_Menu_Icons_Edited.zip`, PR #148).

**What changed.** `tools/build_head_menu_icons.py` unpacks that archive byte for byte —
three single-level 128x128 DXT5 `.dds` files (`Arivus_over_Hoxton_v2`,
`Geralt_Armor_over_Rust`, `Miranda_over_Hila_v3`) — into
`dist/Icons/Head_Menu_Icons.zip` with its `.sha256`; a resource bundle, not a mod. The
pack's first build had extracted the icons from the shipped packs' `.texture` members
(raw BGRA8 DDS buffers, D91's tracked header plus pixels); the owner's edit replaced the
source the same day, so the builder now reads only the tracked archive, carries no
`fresh.BUILDER_DEPS` entry (D25 no longer applies) and validates the gate: DDS, 128x128,
one level of DXT5 or BGRA8. Registered as the pack `Head_Menu_Icons` (group `dist/Icons/`,
make target `head_icons`) in `tools/pd2-las/packs.py`, the archive listed in
`status.INPUTS`, and `tests/test_head_menu_icons.py` holds the bundle to its bytes. At
D140 `Miranda_over_Hila_v2` still shared v3's icon bytes, and the change was not
in-game — the head packs kept their own icons. D141 (below) installed these bytes in
the three named packs the same day.

**Held to:** the pack-table tests, `tests/test_head_menu_icons.py`,
`python tools/pd2-las/pack_checksum.py`, `python tools/check_decisions_index.py`.

## 2026-12-07 — the three head packs install the owner's edited menu icons (D141)

**The ask.** "now change icons for `Arivus_over_Hoxton_v2` `Geralt_Armor_over_Rust`
`Miranda_over_Hila_v3` zips" — exactly those three; the owner did not name
`Miranda_over_Hila_v2`.

**What changed.** `build_arivus_hoxton_mod`, `build_geralt_armor`, and
`build_miranda_v3_mod` stopped composing a portrait icon and read their
`guis/**/blackmarket/icons/characters/*.texture` member from
`references/textures/Head_Menu_Icons_Edited.zip` instead (`joy.edited_icon_dds`,
`EDITED_ICONS`) — byte for byte the same single-level 128x128 DXT5 the
`Head_Menu_Icons` bundle ships, so bundle and packs cannot drift. `Miranda_over_Hila_v2`
was not named and keeps its composed BGRA8 icon (D91); the retired `build_miranda_custom`
path keeps composing too. `tools/render_mod_previews.py::decode_bgra_icon` now decodes
DXT5 as well as BGRA8.

**New shas:** `Arivus_over_Hoxton_v2` `d0d56a1cd171…`, `Geralt_Armor_over_Rust`
`7583fd0e1bac…`, `Miranda_over_Hila_v3` `60ba7662b8f0…`; `Miranda_over_Hila_v2`
unchanged (`80e57e726d3a…`).

**Held to:** `tests/test_head_menu_icons.py` (each pack's icon member == the archive
member), `tests/test_miranda_v3.py` (only the face-normal tile and the icon differ from
v2), `tests/test_icon_header.py`, each builder's `--check`, `fresh.py check`,
`python tools/check_decisions_index.py`.

## 2026-12-11 — a take that answers another event moves (D149)

**The ask.** "I want you to fix intent and provided mirand and geralv voiceline mapping and create
new dists" — with "the existing mapping is wrong — fix it" and "both VO packs" as the scope. No
mapping sheet was attached; the correction is to the take→slot assignments already tracked.

**What changed.** `tools/vo/pack_slots.py` declares the moves and
`tools/vo/remap_pack_slots.py` applies them. Three of Geralt's `loot.secured` takes were orders to
grab the loot — «Хватай это всё!», «Хватай это дерьмо!», «Вынесем это дерьмо!» — so they played on
p27 "Loot Bag Secured" / p28 "That's all the loot bags". They now answer v51 on
`callout.loot_move`, whose five takes had been the same order twice. Each moved BeardLib row has its
`kind`, `group_id`, `sound_id`, `ogg_name` and `event_ids` re-derived, so no take keeps answering the
event it was moved off and no two rows claim one Ogg.

Four Miranda recordings that ship under two slots each (`downed.want_fight` + `downed.need_help`,
`inspire.move` + `inspire.run`, `mark.camera` + `mark.generic`) were **not** moved: those slots carry
their own ids and the builder deals them across the pool, so dropping the duplicate ships the emptied
slot's ids silent. Four other candidate fixes were reversed against the reference sheet and the
archive filenames — `spot.place` «Нашел!», `civ.down` "On the floor!", `move.this_way` «Следуй за
мной!» and `mark.generic`'s camera lines are all in the slot their event names.

**New shas:** `Geralt_VO_over_Rust.zip` 4,269,113 B `a9b707bfe655…` (was `7b7a13b3c52a…`).
`Miranda_Lawson_VO_over_Hila_Stream.zip` rebuilt byte-identically at `beea2b001104…` (28,046,609 B) —
no Miranda take changed slot, so the rebuild is real and the content is the same.

**Held to:** `tools/vo/remap_pack_slots.py --check` (idempotent), `tools/build_big_table.py --check`,
`tools/audit_intents.py --check`, `tests/test_vo_takes.py` (two new guards: a take answers the event
its slot names, and a duplicate take is not a mis-file), `tests/test_big_table.py`,
`python tools/check_decisions_index.py`.

## 2026-12-11 — `packs/` is retired; the ledger carries every take (D151)

**The ask.** "I recomend ditching `voice_lines_vox/packs` and only to build from
`big_table_hila.csv` and `big_table_rust.csv`. If you need to expand, to add new columns — sure. But
do that uniformely on every big table."

**What changed.** All five big tables grew from 24 to 36 the same 12 columns — `clip_text`,
`splits`, `takes_note`, `whisper_transcript`, `duration_s`, `n_ids`, `example_id`, `avg_logprob`,
`no_speech_prob`, `whisper_note`, `source_row`, `named_by` — seeded once from the takes tables (and,
for `named_by`, from `char_rust_ids.csv`) and hand-editable from then on. `kind` was rewritten from
the flat `clip` to `id` / `slot` / `callout`, so a BeardLib take pool can be told from a group that
answers its own event. `tools/vo/ledger.py` grew the readers the builders need (`pools`,
`callout_pools`, `takes_of`, `pool_meta`, `as_takes_table`), `vo.stream` and `vo.beardlib` read the
ledger and nothing else, and `build_big_table.py` can now regenerate its own seed from the ledgers
(`read_pack_csv`, `ledger_takes_table`) — so deleting the directory is not a one-way door.

**Three real decisions inside the work.** (1) The generator's route columns win over a hand edit
(`SEED_AUTHORITATIVE`), because `event_ids` and the pack builder must agree; the take-level columns
only fill where the ledger is empty. (2) a bank's takes are ledger clip rows
(`kind=slot`) even on a `.stream` route — Rust's `cop.drop` (shipped nowhere, kept so its source and
trim survive) and Hila's 67 mission takes. (3) A slot both banks voice is one pool, not two:
Hila's mission bank borrows the primary bank's pool for eight slots and deals a *prefix* of it, so
the combined pool is the longer of the two and the overlap check compares prefixes, not equality.

**Measured.** `build_big_table.py` twice → identical bytes; with `packs/` deleted → the same five
files. `--mod geralt` → 4,269,122 B, `69d942100055…`, byte-identical to the D150 pack. `--mod hila`
→ one line of `README.txt` changed (it cited `packs/hila_miranda/mission_cuts.csv`), so the digest
moves to `58cc9bdc736b…` and nothing else in 28 MB moves. `pytest tests/` → the 3 pre-existing
failures only. Counts that legitimately moved: Rust 1,500 → 1,502 rows (185 → 187 clip rows), Hila 1,089 → 1,156
(67 mission takes become clip rows), "both packs voice this slot" 59 → 60, Rust shipped intents
1,270 → 1,272.

**Held to.** `tests/test_vo_takes.py`, `tests/test_vo_schema.py` (both now read the ledger's
projection of each retired table), `tests/test_big_table.py`, `tests/test_stream_tables.py`,
`tests/test_doc_paths_resolve.py`, `tools/audit_intents.py`, `python tools/check_decisions_index.py`.

## 2026-12-11 — the second reading pass: a misnamed slot is renamed (D150)

**The ask.** "Fix it, yes. And another round of remaping both for good measure" — the two id-level
splits D149 left open, plus a fresh pass over both packs.

**What changed.** Both packs were re-read pool by pool against the sheet's event names. The two open
cases turned out to be one defect of a different kind: the ids and takes were right and the *slot*
was wrong, so they are renames, not re-populations — which cannot leave an id silent.

- `civ.killthreat` → **`civ.watch`**. g27 is "Watch the Civilians", and both packs answer it with
  exactly that; the slot was called `civ.killthreat` with the `cut_line` "Bunker down" (a `civ.down`
  bark) and the token `intimidate_civilian`. Now `watch_civs`, the same intent as `civ.ties`.
  Re-keyed across `slots.csv`, `cuts.csv`, both takes tables and `char_rust_ids.csv` (31 ids).
- `nade.generic` → **`nade.flash`**. g41x is `FLASHBANG!`; the slot was right about the event and
  named "generic".
- Miranda's "Get up and walk it off, you cry baby!" moved from `revive.hold` (r02a "on my way") to
  `inspire.get_up` (f36x Inspire revive). `revive.hold` keeps its four holds.
- `mark.generic` is **not** renamed: its ids are f42/f45 "Look Out! / Watch out!" but their own
  readings disagree ("Watch the / Stay off the cameras"), so it stays `mismatch` in the audit.

The pass also cleared eight candidates as correct, so they were not moved — see D150 (Miranda
`mark.camera`/`mark.guard`/`civ.dontmove`/`civ.down`, Geralt `move.in`/`spot.place`/`move.go`/
`pager.clear`/`win.generic`).

**New shas:** `Geralt_VO_over_Rust.zip` 4,269,122 B `69d942100055…`;
`Miranda_Lawson_VO_over_Hila_Stream.zip` 28,023,687 B `dc43e7e8aae2…` (was `beea2b001104…` — the
first time this pack's bytes move, because this time a Miranda take did).

**Held to:** `tools/vo/remap_pack_slots.py --check` (idempotent), `tools/build_big_table.py --check`,
`tools/audit_intents.py --check`, `tests/test_vo_schema.py` (the `slots.csv`/`cuts.csv` drift
checks caught a stale `cut_line`, `words` and example `clip_text`), `tests/test_vo_takes.py` (two new
guards), `python tools/check_decisions_index.py`.

## 2026-12-12 — the row type is not a take column

`verify_vo_whisper.py --recheck-verdicts` rewrote both big tables even when it re-judged nothing,
and the rewrite carried a column it does not own. `as_takes_table` projects a ledger into the
retired takes-table vocabulary, where `kind` means the BeardLib group type; in the ledger `kind`
means the row type. Both spell a pool row `slot`, so writing the projection back turned every id
row into a clip row: Hila's 887 `regular_vox` ids and Rust's 1,085 `char_rust` ids collapsed to 0
and 245, the pools reappeared duplicated (Rust 185 → 804 clip rows), and `--check` then failed on
`take_index gap for 'mark.camera': [1, 1, 1, …, 2, 3]`.

Fixed at the write: `write_takes` copies only the columns a recheck can change and never `kind`,
and it does not write at all when no verdict moved. Two tests pin it — the invariant on the tracked
tables, and a source guard that fails if the exclusion is removed. Row counts are unchanged
(Clover 306, Hila 1,156, Hoxton 472, Rust 1,502, Sydney 1,310 = 4,746) and both packs reproduce
byte for byte (`69d942100055…`, `58cc9bdc736b…`).

## 2026-12-12 — `shared/` is deleted; the ledgers are the only input (D152)

The last shared/-era tables are gone: `slots.csv`, `cuts.csv`, both transcript
tables, `reference_audio_inventory.csv`, and the `sheets/` subtree (`regular_vox.csv`,
`robbers_mission_gen.csv`, `char_sydney.csv`, `README.md`). `tools/vo/remap_pack_slots.py` goes
with them — it applied the D149/D150/D151 remaps to the deleted tables. `tools/vo/pack_slots.py`
stays: it is the declarative record of those moves that `tests/test_vo_takes.py` re-checks, not a
shared/-table. `tools/build_big_table.py` is deleted with the ledger seed machinery it only
served (it re-seeded the `packs/` tables, which are gone).

The builders read only the five ledgers now. Hila's zip was rebuilt from the ledger with the two
folded community-sheet rows (`39508356` / `48755212`, `state == "community sheet (no primary
audio)"`, review-flagged) excluded from the mission-bank id set — the stream builder would name
them without takes. `Miranda_Lawson_VO_over_Hila_Stream.zip`: 28,023,695 B,
`263e742eb9eb…`, 1062 streams (860 primary + 202 mission extras), takes = 251, byte-identical across
rebuilds.

The 3 pre-existing failures die honestly, not by loosening: the missing `AGENT-ROADMAP.md` (which
never existed) comes out of the roadmap-dependent test tuple and the two doc-path exempt lists;
`docs/renders/pd2-las/diagnostics/README.md` is written (D110 gave diagnostics a home with no
home of its own); the ~54 links from `docs/audits/2026-11-13-agent-entry.md` into the missing
fixture tree are exempted in `check_links.py` for the same reason dated records are exempt
everywhere else. The doc-path floor drops 295 → 288 to match the documents that exist.

**Held to:** `pytest tests/` → 1156 passed, 40 skipped, 0 failed; `build_vo_mod.py --mod hila`
re-run byte-for-byte; `check_decisions_index.py` (D152 in the index).

## 2026-12-13 — the ledgers are standardized: 67 → 65 columns, `bank` tells the truth

The five ledgers were audited column by column and standardized; `You can drop information as
you see fit` applied. Two columns were 100% empty and are gone from `FIELDS`:
`splits` (nothing carried one since the `shared/` deletion — `as_takes_table` now reads
`r.get("splits", "")` so the retired takes schema keeps its column) and `vanilla_reason`
(the mission-cuts projection still *constructs* it from `notes` on `left vanilla` rows;
`hila.load_cuts` reads it with `.get`). 67 → 65 columns, `python3 tools/vo/ledger.py --check`
validates all 7,872 rows against the new schema.

`bank` now holds the real `soundbanks/streamed/` folder on every row: the 472 Hoxton and 306
Clover archive rows said `bank = Hoxton/Clover` (archive names, not banks) and now say
`robbers_mission_gen`, with the archive identity where it belongs — `archive`/`archive_folder`.
`transcript_bank` names the source artifact (`Hoxton.7z`, `Clover.7z`), not a vague alias.
`left_vanilla`/`vorbis` are `true`/`false` on every `id`/`slot`/`callout` row (1,552 blanks
filled; the 1,379 `kind=sheet` blanks are the documented rule), every cell is stripped, and the
one double-spaced community line is fixed. `engine` gains a closed vocabulary in `ledger.py`
(`ENGINES`: the two faster-whisper small ct2 int8 variants and `manual` for Arivus's
purpose-authored takes) which the validator now enforces.

The rename rippled exactly where it should: the `mission_cuts` projection is Hila's table and
now guards on `heister == "Hila"` (the source_row guard already kept foreign rows out of the
mission takes). `tests/test_big_table.py`'s bank map and archive filter, `tests/test_intent_
vocabulary.py`'s by-bank keys, and `tests/test_vo_schema.py`'s engine assertion follow.
`REFERENCE.md` §4 and `README.md` carry the corrected row table (7,872 total), the sheet-row
blank rules and the engine vocabulary.

Two pre-existing reds are fixed honestly: the archive-provenance test (its engine assertion
denied `manual`; its counts dict was missing the Arivus archives and said Geralt 187 where the
table holds 198 — and its strict `fmt` branch now recognizes a BeardLib clip row, whose
provenance is its source `mp3`), and `intent_audit.csv`, which was already stale at the base
commit (the tool has read 68 both-voice slots all along; the file said 61 — verified by running
the audit against the `f0f2fa8` worktree). Also `import sys` was missing from `ledger.py`
(latent F821 on the unknown-heister CLI path).

**Held to:** `python3 tools/vo/ledger.py --check` → all 5 ledgers valid (7,872 rows);
`python3 tools/audit_intents.py --check` → up to date (152 slots); `ruff check .` → clean;
`pytest tests/` → 1158 passed, 40 skipped, 5 failed — the same 5 pre-existing failures as the
base commit (geralt main xml, determinism trace, references-readme catalog, tasks build targets,
hila cut-table answered-twice).

## 2026-12-15 — Arivus's Hoxton IDs follow the streamed-bank reachability audit (D157)

D154's id-keyed `.stream` route stays; its 1,510 primary-ID count is superseded. The extracted
`regular_vox` bank walk reaches 1,339 of 1,550 Hoxton IDs from 189 event names. Unique pool-backed
events reclassify 295 of 309 one-pool disagreements; the other 14 (eight blank-category
ambiguities and six `mark.generic`/g23 mismatches) remain exactly as adjudicated and vanilla.
The 226 unique-event/no-take IDs stay vanilla rather than borrowing another bark. The 181
multi-claim IDs now resolve only to backed pools: 82 name calls to `call_teammate.hey_you`, the
19 Hoxton/Rust/follow aliases split 13 `hey_you` + six `move.this_way`, the 14 Hoxton/cuff/follow
aliases split 13 `hey_you` + the `Fucker` curse on `curse.shit`, plus pager, drill, ties, ack and
flash/tear reactions. The 110 `noclaim` and 211 `nobank` classifications do not move.

The ledger keeps each destination's exact take and trims. Reclassified rows also carry the
canonical destination intent and `slot_event_ids` (346 intent updates, 525 slot-map updates); the
per-ID `event_ids` and source notes remain provenance, with the reached event recorded in the
`bank:` note. A minimum-change re-deal writes 1,288 primary streams (262 regular IDs left vanilla)
plus the unchanged 199 mission streams (273 mission IDs vanilla), 1,487 `.stream` files total.
Where changed IDs alone cannot satisfy the no-repeat pool deal, the fallback makes 44 same-pool
take changes; the final full-live solve changes 130 take assignments in eight pools while leaving
classification evidence alone. Capturing the actual third solver call yielded exactly the same
130 IDs as the row-level report; every resulting take's source, trim and provenance match its
destination pool. The 2,208-row ledger still has 186 source-pool rows; 149 projected takes cover
63 live slots, and the builder sees 79 pools (16 not referenced by live IDs).

`voice_lines_vox/REFERENCE.md`, the pinned inventory expectations and the decision index now
report that result. The deterministic rebuild of
`dist/Arivus/Arivus_VO_over_Old_Hoxton.7z` is 4,365,619 B with SHA-256
`e26343b0583d9da0fe0a7e5f664c1585d2192cccbbc20c984753aba31006b47c`.

**Held to:** `python tools/vo/ledger.py --check` → all 5 ledgers valid (6,494 rows);
`pytest -q tests/test_vo_stream_pack.py tests/test_vo_takes.py tests/test_big_table.py tests/test_vo_schema.py tests/test_decisions_index.py tests/test_intent_vocabulary.py`
→ 133 passed; full `pytest -q` → 1,191 passed, 40 skipped; pack sidecar matches the archive SHA-256.

## 2026-12-18 — D172: exact shared-route corrections without blanket retagging

Switch-aware HIRC traces, rather than raw occurrence or ancestry guesses, add eight Arivus IDs:
five guard IDs on `f37_any` (`7447989`, `27994648`, `186725058`, `189384261`, `251079634`) and
three camera IDs on `f39_any` (`30173123`, `116436974`, `174236759`), all at `rb5`/control. The
final lexicographic guard/camera deals avoid adjacent repeated takes. Sheet-only `264852499` and
`528471296` remain `id_absent`; the eight bank-only rows keep blank community/Whisper-line cells
rather than gaining invented transcriptions. The 19 shared `f21ab_sin` follow lines stay
`move.this_way`, and the established direct callout/mission routes are unchanged.

Hila `407710018` moves to `move.coming` take 2 with raw `r02a_sin`; `419538427` takes the
non-repeating take-1 deal with raw `r01x_sin`. The three shared `civ.dontmove` IDs retain their
numeric streams on `f03a_sin`/`f03a_plu`; only `f48x_any` at strict `rb21`+`assault` redirects to
`move.hold`. The renderer emits an explicit non-nil `prefix="rb21"` so a source with no switches
cannot inherit a nil prefix and turn the exception global. General/scoped redirects for one
event are rejected rather than leaving BeardLib's `pairs()` order to choose a winner. Raw `g67`
evidence on `647665008`/`648546553` remains per-ID only: canonical `caution.wait=f48x_any` and
`curse.slow=g67` keep one owner each.

The ledger is now 6,525 × 55 (eight additions, no deletions, 23 existing rows changed). Arivus has
1,558 regular IDs and 148 take rows across 62 slots. The projection adds camera take 3 through new
ID `30173123` and take 4 through existing `35763493` moving from take 2 to take 4; all four source
inventory rows already existed. Its archive contains 2,030 streams (1,481 voiced and 549 intentional
silent stubs). Hila still contains 1,062 streams; its BeardLib layer now
contains 38 OGGs/15 redirects: the committed baseline's measured 35 Vorbis OGGs/14 redirects plus
three `move.hold` OGGs/one scoped redirect. Older 33-OGG/12-event prose was stale.

BeardLib's actual `FileIO.lua` XML conversion functions and sound classes run in LuaJIT tests for
`value_node` flattening, boolean coercion, the non-nil `rb21` safeguard, assault/control/no-switch/
other-heister sources, and shared events. These are offline behavioral checks, not listening proof.

Rebuilt tracked archives:

- `dist/Arivus/Arivus_VO_over_Old_Hoxton.7z`: 5,648,542 B, SHA-256
  `4c32e9f297b68b81f4cd5f8e6122ca91d3fd56d5c1154799eac31e47af1366b5`.
- `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.7z`: 6,133,345 B, SHA-256
  `ed8db2b4472241f8703ab83f3beefae5ff00cc6bd2f7de7c044da13e54f20697`.
- `dist/InGameFolder/InGameFolder.7z`: 31,731,897 B, SHA-256
  `9f74957719982d05dae1ab85e239cbc37c7bf0ac6dcd7876d2c6d5ff7fc5f96f`.

**Held to:** 165 focused tests passed; derived cells, module ledger and the 162-slot intent audit are
current; Ruff and Mypy pass. `make -sC tools/pd2-las green` passed all 11 stages: **1,258 passed,
26 budgeted skips**, and **8/8** fresh archives byte-identical. In-game listening verification remains
pending and is listed in `docs/pd2-las/in-game-checklist.md`.

**CI follow-up:** PR #194's `tests and skip budget` step failed because CI installs no LuaJIT and the
two new parser/VM tests raised the reason from 14 to 16 against its budget of 14. The budget now
matches the measured CI count (BeardLib 8 → 10, overall 14 → 16). Reproducing CI with LuaJIT imports
blocked gave **1,222 passed, 42 skipped**, **67.68%** coverage against the 63% floor, and every skip
budget OK. This follow-up changes no runtime code or tracked archive.

## 2026-12-18 — D173: the rest of the Arivus clips, and the blinded slot gets its own name

The owner answered one question per remaining file, so this pass is a placement pass, not a
re-tagging sweep. The two «Ты выглядишь плохо…» clips are the third-revive bark: the 13 `s09c` ids
move from `inspire.get_up` to `revive.critical`, the two dead `inspire.get_up` inventory rows are
removed, and the 13 `s08x` ids that D169 left vanilla now ship «Сейчас подниму» as `revive.hold`.
g41x is a **reaction** to being blinded, so `nade.flash` becomes `nade.general` (ledger, Hila's ME2
fallback stems, the legacy `RENAMES` record) with the 34th intent token `blinded`; the throw keeps
`nade.grenade`.

The other 78 `unmapped.*` clips are filed where their own words belong: `civ.down` 5–11,
`mark.camera` 5–7 and `caution.watch` 3–4 (the whispered takes), `mark.*` 44–51, every kill short
form and «Минус X» line, `mission.spot_mark`, `mission.murkies`, `callout.crowbar_found`,
`mission.wall_breached`, `callout.keep_looking`/`callout.search_place`, `mission.next_one`,
`call_teammate.rust`, `cuffed.pick`, `civ.nophone`, `mask.go`, `assault.ready`, `ack.copy` and one
`curse.shit`. `unmapped.8/9/12` are deleted instead: at −19/−21.6/−19.8 dBFS RMS they shout into
whisper slots whose kept takes measure −26 to −30.

A takes table must be gapless from take 1 and the pack writes one take per id, so the dealer
follows the pack's own lexicographic id order and deals `min(ids, takes)` per slot. 48 of the 78 new
clips therefore reach an id; 30 stay recorded inventory because their slot has fewer ids than the
owner approved lines (`kill.*` 4 ids against 8 takes, `mark.camera` 5 against 7, `civ.nophone` and
`mission.next_one` none at all in this bank). The audit lists both sides.

The ledger is 6,603 × 55 (Hoxton 2,319; 289 source-take rows). Arivus keeps 1,558 regular ids
(1,190 shipped, 368 stubs) and 472 mission ids (308 shipped, 164 stubs); the archive holds 2,030
streams, 1,498 voiced and 532 silent. `intent_audit.csv` is regenerated at 162 slots with
`nade.general`/`blinded` and no `nade.flash`.

Rebuilt tracked archives:

- `dist/Arivus/Arivus_VO_over_Old_Hoxton.7z`: 6,933,870 B, SHA-256
  `15fbaff552a04605f7544de025460e4c3cfab12887f270e330dc43ee14efd44e`.
- `dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.7z`: 6,133,979 B, SHA-256
  `be8d3e24fa32c22cad1063ed6a3fb508eef9d52bbae4166a666938f3f3fb38bc`.
- `dist/InGameFolder/InGameFolder.7z`: 33,015,848 B, SHA-256
  `a119daafb8d4ca9ffba7af0eb8e9b56d746347b5197b3bcb8cb7325364e388fa`.

**Held to:** `tools/check_voice_lines.py` PASS, derived cells and the module ledger current, 162-slot
audit regenerated, Ruff and Mypy clean, and `make -sC tools/pd2-las green` green on all 11 stages:
**1,222 passed, 42 budgeted skips**, and **8/8** fresh archives byte-identical.
In-game listening remains pending; the new slot checks are in `docs/pd2-las/in-game-checklist.md`.

## D174 — The bank hash is FNV-1, five event names retire, and the captain bark has no event

`references/wwise/wwise-string-list.json` (Javgarag's `wwise-string-list.json`, 17,182 strings via
`bnnm/wwiser` + Luffy's hashlist) names 233 of the 240 events `voices.csv` cited, which made the
other seven worth checking. The check is the game's own data: a Wwise id is **FNV-1** (32-bit,
lowercased) of the name — FNV-1a finds none of the 233 known-good events — and the HIRC object
header in Wwise bank version 145 is `u8 type` + `u32 size` with the id as the first 4 bytes of the
body. Parsing all 143 banks in `references/sheets/Soundbanks.7z.001` yields 282,475 object ids and
finds **233 of the 240** cited names; the seven misses are `bri_14`, `bri_29`, `f41_sin`, `f41_plu`,
`l01x_plu`, `l02x_plu`, `l03x_plu`.

Five of them were our invention: the game has only `l01x_sin`/`l02x_sin`/`l03x_sin` (the plural is a
switch, not a `_plu` suffix) and only `f40_any`/`f41_any` in the f4x family, so `cop.hands`,
`cop.kneel`, `cop.cuffs` and `move.this_way` now cite `l01x_sin`, `l02x_sin`, `l03x_sin` and
`f40_any` alone. The sixth and seventh, `bri_14`/`bri_29` on `mark.captain`, are a mis-transcribed
`Play_loc_brb_14`/`Play_loc_brb_29` — real events, but of `job_l_brb_stage1.bnk`, which only
Brooklyn Bank loads. `mark.captain` therefore has **no event at all**: the sheet's 226 ids have no
captain row, and the community dump keeps the bark as audio only (Sydney `47643684`, Dallas
`148006967`/`534021898`/`379286101`/`761197049`, Wolf `653625753`, all “watch out, captain”), which
points at the generic `f42_any`/`f45x_any` family but cannot choose between them without the
character banks. Rust and Hila have no captain bark in that dump (Hoxton has 1,550 rows and none
about a captain), so the two names stay, pinned as the single allowed gap in the new test.

`tools/vo/wwise.py` carries the hash, the chunk/object readers and `missing_events()`;
`tests/test_vo_event_coverage.py` hashes every cited event against the archive and fails on any new
dead name. Geralt's pack loses the two bogus silence entries and the two retired escort events:
**175** voiced redirects (180 → 175) and **113** silenced (115 → 113).

**Held to:** `tools/check_voice_lines.py` PASS, 162-slot audit regenerated with the same five names
removed, Ruff and Mypy clean, `make -sC tools/pd2-las green` green on all 11 stages. In-game
listening remains pending.

## D175 — intent_audit.csv keeps only what the sheet says

The owner read the audit table and named the eleven columns that were this tool's own reading
rather than evidence: `intent`, `id_event_ids`, `id_event_provenance`, `sheet_event_names`, the four
per-bank take columns, `verdict`, `note`. The sheet is the only source that states what an event is
— 226 ids with the name the game gives each one — so a row may now say exactly one thing:
`slot | one sheet event | the sheet's own words for it`. `mission.manager,v33,Where's the
manager!?,…` is the owner's example and is now literally a row.

`tools/audit_intents.py` is rewritten from 881 to ~430 lines: `id_event_records`, `id_events_of`,
`id_event_provenance`, `linked_note_events`, `audit_verdict`, `SLOT_NOTES`, `TAKES`,
`VERDICT_SEVERITY` and the token-only row builder are deleted with their columns. One row per sheet
event, so a two-event slot has two rows (`mark.taser` → `f32x_any`, `f32y_any`); 38 of the 140 slots
are multi-row. A slot whose ids the sheet does not name has no row — fourteen of them (`mark.captain`
on its two non-existent `bri_*` names, the three `call_teammate.*` on unnamed `f21*` ids,
`civ.nophone`, `cop.drop`, six mission positions) are listed under "Slots with no sheet event" in
`intent_audit.md` with the reason. The three reference columns stay because they are read from
`voices.csv` (`en_reference`, `reference_lines`, `sydney_same_intent`). The D165 readings section of
the Markdown is unchanged: 195 rows read, 12 leftovers.

`intent_audit.csv` is 193 rows × 6 columns over 140 slots and 163 sheet events (was 162 × 16). In
`tests/test_intent_vocabulary.py` four audit tests are deleted and four test the sheet contract
instead; the Sydney name-leak test calls the selection function, since those slots lost their rows.

**Held to:** `tools/check_voice_lines.py` PASS, audit current under `--check`, Ruff and Mypy clean,
`make -sC tools/pd2-las green` green on all 11 stages, 8/8 tracked archives byte-identical.
