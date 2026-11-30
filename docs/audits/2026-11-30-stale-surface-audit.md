# Repository stale-surface audit — 2026-11-30

## Scope and method

Reviewed tools, CLI modules, tests, live documentation, agent definitions, skill copies,
plugin/configuration manifests, and distribution inventory. Searched retired tool/pack names,
examined local imports and callers, checked Markdown link paths and document indexes, and
inspected tests with no direct assertions. Ran the repository's complete `green` gate,
including clean-copy pack rebuilds. This is a point-in-time audit, not a claim that static
reference searches prove every tool useful or every test comprehensive.

## Confirmed stale text corrected

- `tools/pd2-las/preview_textured.py`: replaced deleted rendering callers with current callers.
- `tools/pd2-las/wrist_compare.py`: removed a convention pointer to deleted `pose_preview`.
- `tools/pd2-las/dds_encode.py`: removed deleted `build_las.py` as a current build example.
- `tools/pd2-las/las_outfit_pack.py`: replaced deleted `las_pack.py` callers with the current
  OfficeSuite intermediate builder and the caller-supplied registration contract.
- `tools/pd2-las/segment_fit.py`: removed a deleted overlay command and replaced the removed
  `2b.rar` archive path with the tracked template model path.
- `tools/pd2-las/source_model.py`: removed a deleted diagnostic/archive usage example from
  the all-bodygroups reader's docstring; retained the format rationale.
- `tools/fit_hila_intents.py`: explained stable CSV ordering without pointing to the deleted
  BeardLib voice builder.
- `tools/pd2-las/recover_env.sh`: corrected the comment claiming the CLI still supports Python
  3.10; `pyproject.toml` requires 3.11 or newer.
- `tests/test_glove_behavior_lua.py`: identified Christie packs as historical examples of the
  synthetic no-hands registration contract, not currently shipped packs.
- `tests/test_wrist_twist.py`: replaced a retired Hila-override explanation with the current
  OfficeSuite body-intermediate contract.

Only comments/docstrings changed in these files; no behavior or distribution bytes changed.

## Investigated and intentionally retained

- No tool was demonstrated to be dead. Modules with no direct Python import include CLI,
  Makefile, CI, Blender and standalone entry points; absence of an import is not grounds
  for deletion. The CLI dynamically loads its command groups.
- Historical references in decision logs, journals, audits, the port's dated status, and
  explicitly retired sections remain valid records. In particular the port README describes
  its removed normal-map checker in a retirement section, not as a current command.
- `build_vo_master.py` explicitly records that installation documentation moved into the VO
  workbook. Its deleted-document references are provenance, not live instructions.
- Retired pack names in layout/inventory tests assert that those packs stay removed. Their
  presence is useful regression coverage.
- `build/honoko2/dist/OfficeSuite.zip` remains an actual intermediate used by the Bunny
  builder and comparison tests; it is not a stale distribution path.
- Fuzz tests without direct assertions delegate to `_check`, which raises when corrupt input
  is accepted. They are not vacuous tests.
- The agent files in `agents/` have named front matter and describe plugin-discovered workers.
  A Markdown inbound-link search alone does not make them orphaned or safe to delete.
- Skill trees match across `skills/`, `.agents/skills/` and `.claude/skills/`.
- All tracked packs match the central pack table and their checksums.
- A preliminary heading scan flagged two HANDOFF fragments. Inspection found the matching
  headings still present; that scan did not implement GitHub punctuation/inline-code slug
  rules reliably. No anchor defect is asserted. The repository link gate validates paths,
  not fragments, so fragment validation remains a coverage limitation.

## Validation

The complete repository gate passed before the prose cleanup: lint, scoped types, CLI help,
Markdown link paths, generated docs index, VO workbook freshness, knowledge base, shipping
rules, pytest, skip budget, distribution checksums and clean-copy reproducibility. Every
tracked pack reproduced exactly. The suite's skips were within the existing budget, not new
skips introduced to make the audit pass. Optional Lua/source-reader and build-intermediate
checks remain environment-dependent; green is not an in-game acceptance test.

After cleanup, all stages of `make -sC tools/pd2-las green` passed again, including the full
suite and exact clean-copy rebuilds. The shipping check reported one non-failing warning:
an absolute sandbox path in generated `build/fresh/tree/build/honoko2/officesuite/officesuite_report.json`.
This is ignored clean-rebuild output, not a tracked source or release change. Use `green` for
live counts and results. The generated `docs/README.md` index includes this audit. No tests or
tools were deleted and no packs were rebuilt in place for this cleanup.
