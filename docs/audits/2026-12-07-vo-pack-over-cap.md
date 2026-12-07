# The Hila VO pack is past the 25 MB cap, and it stays in git

- **Date:** 2026-12-07.
- **Found by:** `tests/test_repo_weight.py::test_no_committed_file_or_archive_set_is_over_the_cap`,
  failing on `main` since the merge of PR #146 (D139, 2026-12-05): the `test` job of the `test`
  workflow has been red at "tests and skip budget" on every push to `main` and on the nightly
  schedule since, and would fail on every pull request until this was decided.

## What happened

`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` is the id-keyed Wwise IMA ADPCM `.stream`
bundle for Hila's voice lines. D135 restored all 18 removed slots and D139 wired the
`Mira 20261205 3.7z` archive, and the rebuilt zip crossed the repository's per-file cap: it is
27,732,776 bytes (26.4 MiB) against `CAP = 25 << 20`. Every other committed file — packs, source
archives, renders — is under the cap, so this single zip is the only offender, and it is in HEAD,
which is what the test reads.

## Why allowlisted rather than moved

- **It is the deliverable (D9).** Built packs are tracked in git byte for byte, verified by
  `python tools/pd2-las/pack_checksum.py` from the tree and rebuilt against their sidecars by
  `fresh.py check`. A copy living only in a release asset or in Git LFS would leave both gates
  unable to see it, and would break the "clone and verify" contract the pack suite is written for.
- **Splitting it would break the install contract.** The pack installs as one zip extracted into
  `PAYDAY 2\assets\mod_overrides\`; a multi-volume split is one deliverable by this test's own
  rule and would only move the total.
- **The cap itself is right and stays.** It exists to stop the *next* accidental 60 MB landing in
  every clone; the VO pack crossing it is a known, named growth of a tracked deliverable, decided
  here rather than discovered by a reader of `git ls-tree`.

## Decision

`dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip` joins `ALLOWED` in
[`tests/test_repo_weight.py`](../../tests/test_repo_weight.py) with the reason beside it, so the
test guards every other file and names this one as a decision. If the pack is split, retired, or
moved out of the tree, the entry goes stale and `test_the_allowlist_names_files_that_exist` fails
until it is removed with them.
