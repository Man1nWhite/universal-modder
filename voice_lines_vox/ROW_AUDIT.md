# Row audit (2026-12-04)

## Scope and result

A structural pass read all **67,241 data rows in 25 CSV files**, including the 4,087-row primary
reference inventory. Every row parsed with the expected number of columns. This number includes
mirrors and generated rows; it is not a count of unique voice lines. The zero-row Rust ID template
was checked as a header-only file. Run `python tools/audit_voice_rows.py` to reproduce the CSV
shape and workbook comparison (requires `openpyxl`). A passing result is **not** proof that any
line's text, meaning, ID, speaker, audio or game event is correct.

The 15 workbook sheets were also compared cell-by-cell, including headers and empty cells, to their
corresponding CSV files: zero differing rows. The `transcripts` and `miranda_transcripts` sheets
were compared with their source CSVs under `shared/` and `packs/`; the other 13 were compared to
`vo_master/*.csv`. This only establishes that these copies agree. The generator's `--check` also
reports that its CSV outputs are current; it does not check the workbook or the new audio inventory.
`tests/test_vo_schema.py` passes all 32 tests, checking additional schema and relationship rules;
it does not establish semantic accuracy.

## Audio integrity and outstanding verification

`py7zr` `testzip()` returned no bad member for each of the four concatenated reference archives.
That checks archive data/available CRCs, not whether the WAVs contain the expected speech or
whether their IDs map to a particular in-game event. The [reference analysis](REFERENCE_ANALYSIS.md)
records the archive folder and ID comparisons, including the Rust discrepancy. The old transcripts
are machine-generated from replacement packs and **do not verify these recordings**.

**The requested semantic verification of every row is not complete.** No reference audio was
listened to or transcribed in this audit. Many rows concern other speakers, replacement takes,
pack metadata, or historical statements and have no corresponding recording in the four designated
archives. Existing workbook text may repeat historical claims that the reference analysis now
qualifies. Agreement between a CSV and workbook, or an ID-only join, cannot verify those claims.
A full verification needs per-recording transcription/listening, evidence for rows outside these
archives, and separate verification of game-event and bank routing. Findings should be recorded with
source and confidence rather than treating unverified entries as correct.
