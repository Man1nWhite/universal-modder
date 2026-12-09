# Documentation staleness and redundancy sweep — 2026-12-09

## Scope and method

The ask was "check every docs for redundancy and stale". This page records what was read, what was
wrong, what was corrected and what was deliberately left as it is.

**What counts as a live document here.** The repository's own scanner
(`tests/test_doc_paths_resolve.py`) defines the set: every tracked `*.md` **except** the dated record
trees, which are exempt because a record that is rewritten stops being a record —
`docs/audits/`, `docs/renders/`, `docs/pd2-las/{DECISIONS,HANDOFF,AGENT-ROADMAP}.md`, both
`MODLOG.md`s, `knowledge/`, `tests/` and the three skill bundles. That leaves **36 live files**, which
is the set this sweep read end to end:

- the seven root and `.github` files (`AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `GEMINI.md`,
  `NOTICE.md`, `SECURITY.md`, `.github/pull_request_template.md`), `docs/README.md` and `docs/ci.md`;
- the four `docs/pd2-las/` guides (`ADD-A-PACK.md`, `MISSION_VO_ROUTE.md`, `honoka-tmc-format.md`,
  `in-game-checklist.md`);
- the eight example documents and the OpenCode plugin README;
- `references/README.md`, the three `tools/` READMEs and `tools/pd2-port/STATUS.md`;
- the six `voice_lines_vox/` documents and `voice_lines_vox/shared/sheets/README.md`.

**How each number was checked.** Not against another document: against the thing that owns it.
`make -sC tools/pd2-las status` (sizes and digests), the zips in `dist/` (`zipfile` namelists and CRCs),
the tracked CSVs (`csv.DictReader` row counts and distinct values), `tools/pd2-las/packs.py`,
`tools/pd2-las/fresh.py check`, the `Mira 20261205 3.7z` archive itself, the live GitHub API for the
ruleset the CI page describes, and each generator's own `--check`. This is the repository's stated rule:
take sizes, hashes and counts from the tool that prints them, never from prose.

## Corrected: stale

The VO line of work has rebuilt its pack five times in three weeks, and four documents restate its
totals by hand. That is where every stale number in the tree was.

| Document | Said | Truth | Owner of the fact |
|---|---|---|---|
| `voice_lines_vox/README.md` | pack = `1,006` `.stream` (D138-era) | `1,062` = `860` `regular_vox` + `202` `robbers_mission_gen` | the zip |
| `voice_lines_vox/README.md` | `56` of `202` mission ids still `left_vanilla` | `0`; D139 closed all `202` | `packs/hila_miranda/mission_cuts.csv` |
| `voice_lines_vox/README.md` | coverage line: `849` `.stream`, "`80 / 80` slots" | `860` + `202`; `85 / 85` slots | `shared/slots.csv`, `shared/cuts.csv` |
| `voice_lines_vox/README.md` | `transcripts.csv` = `4,741` rows | `4,772` | `shared/transcripts.csv` |
| `voice_lines_vox/README.md` | `42` round-robin take pools | `41` | `packs/hila_miranda/takes.csv` |
| `voice_lines_vox/REFERENCE_ANALYSIS.md` | `transcripts.csv` = `4,629` rows, no batch 3 or 4 | `4,772` | `shared/transcripts.csv` |
| `voice_lines_vox/REFERENCE_ANALYSIS.md` | Rust map: `75 / 80`, "5 slots are legitimately empty" | `75 / 85`, `10` slots have no Rust line | `packs/rust_geralt/char_rust_ids.csv` |
| `docs/pd2-las/in-game-checklist.md` §1d | "`58` slots play purpose-authored takes", "`14` `left_vanilla`" | `85 / 85`; `0` left vanilla | `shared/cuts.csv`, `mission_cuts.csv` |
| `docs/pd2-las/in-game-checklist.md` §4 | bark clips "0.22–1.95 s" | `0.60–3.96 s` regular, `≤ 13.44 s` mission | `packs/hila_miranda/{takes,mission_takes}.csv` |
| `docs/pd2-las/HANDOFF.md` (VO row) | last `hey_you` change was the single shouted "You" (D67) | the 2-take "Hey!" pool (D138), after the D142 revert | `DECISIONS.md` D67/D138/D142 |
| `voice_lines_vox/MIRANDA_RECORDING_BRIEF.md` | zip sizes `27,732,776` and `26,020,986` B | `27,721,769` B; both numbers pre-date the D142 revert | `make -sC tools/pd2-las status` |
| `voice_lines_vox/MIRANDA_RECORDING_BRIEF.md` | D138 block read as current: "`146/202` wired, `56` pending" | D139 closed them; the block is now marked superseded | `DECISIONS.md` D138/D139 |
| `docs/renders/overview/model/README.md` | listed `4` packs; no v3; v1 "lives on as the GLB intermediate" | `8` tracked packs, v3 named, v1 builds only a gitignored regression intermediate | `packs.py`, `status` |
| `references/README.md` | "six tracked packs" | eight | `packs.py` |
| `references/README.md` | folder sizes 19 / 55 / 4.2 MB and "218 MiB" voice | 24 / 58 / 30 MB and 231 MB | `du` over tracked files |
| `references/README.md` | no `Mira 20261205 3.7z` row | the batch-4 archive is tracked and ships 30 takes | `references/voice/` |
| `references/README.md` | XPS Miranda zip feeds `build_miranda_v2_mod.py` | v2 reads `Miranda.blend`; the zip feeds only the v1 regression intermediate | `build_miranda_v2_mod.py` |
| `README.md` (root) | "~73 MB dist, ~174 MB references, ~30 MB renders", `.git` ~284 MB | 80 MB / 364 MB / 13 MB, `.git` 428 MB | `du`, `git ls-files` |
| `README.md` (root) | 5 packs named in the intro, 4 in the `dist/` bullet | 8 tracked packs | `packs.py` |
| `tools/README.md` | pack list omitted `Miranda_over_Hila_v3` | listed | `packs.py` |
| `tools/geralt_miranda_crossref.py` | "`71` near a `mission.*` clip, `159` near nothing" | `104` grouped / `126` ungrouped | `GERALT_MISSION_SHEET.md` |
| `tools/geralt_mission_sheet.py` | docstring "127 of the 230" | `126` | the sheet it prints |
| `voice_lines_vox/shared/sheets/README.md` | the community sheets leave "the D76 dedicated-bank map empty" | it has `1,085` rows across `75` of `85` slots | `packs/rust_geralt/char_rust_ids.csv` |
| `docs/pd2-las/MISSION_VO_ROUTE.md` | "~196 `.stream` files" for Geralt's mission bank | the sheet counts takes, which is fewer than ids; the page now defers to the sheet | `GERALT_MISSION_SHEET.md` |
| `docs/renders/README.md` | "the two head-only XPS packs" get sheets; no word on v3 | `Geralt` + `Miranda_v2` only; v3 explained | `render_mod_previews.py` |
| `docs/README.md` (generated) | guides blurb read as if `MISSION_VO_ROUTE.md` had moved to the workbook | it is still in `docs/pd2-las/` | `tools/gen_docs_index.py` |
| `docs/pd2-las/ADD-A-PACK.md` | new packs go in `dist/<group>/` — "`Miranda`, `Geralt`, `Arivus`" | `dist/Icons/` has existed since D140 | `tools/pd2-las/packs.py` |

## Corrected: redundant

Duplication in prose is only a problem when it drifts, and the table above is what drift looks like.
Rather than re-word the same facts in more places, four of them were reduced to one owner:

- **The mission-bank overlap** (`104` grouped / `126` ungrouped) is now stated only in
  `GERALT_MISSION_SHEET.md`. `GERALT_MIRANDA_CROSSREF.md` and the generator that writes it point at
  the sheet instead of carrying a second, older pair.
- **The mission-bank write count** (`202 robbers_mission_gen`) is owned by `vo_master/packs.csv`;
  `voice_lines_vox/README.md` and `MIRANDA_RECORDING_BRIEF.md` no longer restate a live count of it.
- **The `hey_you` call routing** is stated once in `voice_lines_vox/README.md`, with the id counts
  deferred to `shared/cuts.csv`.
- **`MIRANDA_RECORDING_BRIEF.md`** is hand-written history with no generator; the line that links it
  now says so, so its "callouts to supply" heading is not read as a queue. Its status paragraphs are
  ordered newest-first and the older ones say which build they describe.

Two of those four are now enforced. `tests/test_doc_paths_resolve.py` grew two `SINGLE_OWNER` rows
(`104 lines group cleanly`, `202 robbers_mission_gen`); both would have failed before this sweep.

## Checked and deliberately left

- **`skills/` × 3** (`.agents/skills/`, `.claude/skills/`, `skills/`): byte-identical on purpose,
  because Windows clones turn symlinks into text files. `CONTRIBUTING.md` documents the refresh and
  `tests/test_um.py` fails while they differ.
- **Repeated headings across the knowledge base** ("## Verification", "## Open questions"): that is
  `knowledge/TEMPLATE.md` doing its job across 247 notes.
- **The six `voice_lines_vox/` documents** overlap by design: the two Geralt sheets share a `slot` key,
  the brief and the sheet cover different questions, and the generated ones are guarded by `--check`
  and by the brief/sheet band rule already in `SINGLE_OWNER`. Only the counts were wrong.
- **`tools/pd2-las/MODLOG.md`'s "8 slots have no `char_rust` id"** reads like a second copy of the
  "10 unmapped slots" fact and is not: the 8 are the *recording sheet's* 56 slots that Rust has no line
  for (48 + 8 = 56), while the 10 are all 85 slots (5 original + 5 D138 Hila sub-slots). Measured both
  ways before leaving it.
- **`tools/pd2-port/STATUS.md`** is a dated record of a retired port and reads in the past tense
  throughout; its "corrected on" sections are the record, not instructions.
- **The eight example READMEs** describe finished, self-contained examples; nothing in them points at
  a file, command or version this tree has changed.
- **`GEMINI.md`** is a one-line `@AGENTS.md` include, `NOTICE.md` and `SECURITY.md` describe licences
  and reporting channels rather than the build, and `docs/ci.md` was verified against the live API: the
  ruleset `main: required checks` (id 28219531) is active with no required status checks, exactly as
  written.

## Notes that are not defects

- The fork's plugin manifests and skill text still point at the upstream `rehan-remade/universal-modder`
  (install URLs, marketplace metadata). That is the published identity of the fork's plugin, not a stale
  path: `README.md` and `AGENTS.md` state the fork relationship at the top.
- `docs/pd2-las/HANDOFF.md` keeps its own record of what was seen in game. It is exempt by design, but
  one row was still corrected above because it contradicted the *current* pack in a way that changes
  what a person should test next; the dated framing of the page is unchanged.

## Verification

Run after the edits, on this checkout:

- `python -m pytest -q tests` → 1,212 passed, 40 skipped (all skips in the existing budget; the skip
  budget check reports 40 across 8 reasons).
- `ruff check .` clean; `mypy` clean (25 source files).
- All eight `--check` runners pass: `gen_docs_index.py`, `build_vo_master.py`,
  `geralt_rust_record_brief.py`, `geralt_miranda_crossref.py`, `geralt_recording_sheet.py`,
  `geralt_mission_sheet.py`, `pd2-port/check_links.py` (431 files, this page included, 0 broken
  links), `check_decisions_index.py`.
- `tools/pd2-las/pack_checksum.py` verifies all 8 tracked zips; `tools/pd2-las/fresh.py check` rebuilds
  all 8 and reports "8 of 8 tracked zips are the tracked bytes after a fresh build".
- `make -sC tools/pd2-las green`: 16 of 16 stages.
- `um kb check --index` passes (247 notes); `um publish check .` passes (1,180 files, 0 warnings).

On the pull request, `test`, `packs`, `changes` and `smoke (windows-latest)` pass. `smoke
(macos-latest)` did not run: GitHub could not acquire a hosted macOS runner ("The job was not acquired
by Runner of type hosted") on all three attempts, the same infrastructure failure that hit the two
`main` runs before this one. Nothing in this change touches macOS-specific code — it is Markdown, two generator scripts'
prose and two test assertions — so that job is left for a later run rather than treated as a result.

No builder logic changed and no pack byte moved. This sweep corrects prose; the in-game checklist still
needs a person with the game, and nothing here is an in-game acceptance test.
