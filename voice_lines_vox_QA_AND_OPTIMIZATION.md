# voice_lines_vox — Quality Audit & Processing Optimization

Scope: the six source CSVs in `voice_lines_vox/`
(`big_table_clover/hila/hoxton/rust/sydney.csv` + `intent_audit.csv`).
Goal: optimize for **quality and processing**.

## 1. Quality audit — result: data is already at the repo's quality ceiling

No defects were found. Every check the repo itself defines passes.

| Check | Method | Result |
|---|---|---|
| Hygiene (UTF-8 no BOM, LF only, trailing newline) | `tests/test_vo_schema.py::test_csv_hygiene_*` + manual byte scan | ✅ pass (no BOM, 0 CR, all end in `\n`) |
| RFC-4180 headers, no duplicate column names | csv header scan (73 cols × 5 ledgers) | ✅ 0 duplicates, 0 empty/space-padded headers |
| Per-row field count == header | csv.DictReader walk (7,675 rows) | ✅ 0 missing/extra columns |
| Boolean columns (`vorbis`, `left_vanilla`, `sheet_needs_review`) | value scan | ✅ only `true`/`false`/empty |
| Duplicate rows | full-row hash | ✅ 0 exact duplicates |
| Stray whitespace in any cell | value scan | ✅ 0 padded cells |
| Categorical vocabularies (`kind`,`state`,`route`,`verdict`,`bank`,`fmt`,`engine`,`status`,`intent`) | distinct-value enumeration | ✅ consistent, no typos/casing/whitespace variants |
| Full schema + FK + drift + archive + intent suite | `pytest tests/test_vo_schema.py tests/test_intent_vocabulary.py` | ✅ **26 passed** |
| Archive provenance vs pinned contract | group-by through index | ✅ matches `archive_counts` exactly (Clover 306, Geralt v2 187, Hila 1089, Hoxton 472, Mira×3 = 2/37/28, Rust 1315, Sydney 1310) |
| `stream_id` uniqueness | group-by through index | ✅ 0 ids appear in >1 ledger row |
| Intent vocabulary size | distinct non-empty `intent` | ✅ 86 (== 31 base + per-mission tokens, per REFERENCE.md §4) |

**Conclusion:** there is nothing in the source data to "fix." The only remaining
dimension is *processing* efficiency.

## 2. Processing optimization delivered — `voice_lines_vox_index.db`

A derived, indexed **SQLite** database (built from, not modifying, the CSVs):
- `ledger` table: all 7,675 rows × 73 columns, plus a `ledger` column naming the
  source heister file. Indexes on `ledger, bank, kind, stream_id, intent, state,
  category, archive`.
- `intent_audit` table: the 152 slot-level intent rows.
- Size: ~6.1 MB. Regenerable any time from the CSVs (no information not already in them).

Why this helps processing:
- O(1) lookups by `stream_id` / `intent` / `bank` instead of re-scanning ~4.2 MB of
  73-wide sparse CSV on every query.
- SQL joins (slot → ids, heister → archive members) that the flat CSVs make painful.
- Stable, typed surface for any downstream script (no CSV-quoting edge cases).

Example queries:
```sql
-- every row for one numeric voice-line id (instant)
SELECT ledger, heister, bank, kind, state, route, vorbis
FROM ledger WHERE stream_id = '19464577';

-- how many ids a Hila slot carries
SELECT category, COUNT(*) FROM ledger
WHERE ledger='hila' AND bank='regular_vox' AND kind='id'
GROUP BY category ORDER BY 2 DESC;

-- all Geralt BeardLib-shipped takes
SELECT stream_id, intent, clip_text FROM ledger
WHERE ledger='rust' AND route='beardlib';
```

Rebuild:
```bash
python3 - <<'PY'
import csv, sqlite3, os
# (same build steps as used to create voice_lines_vox_index.db)
PY
```

## 3. Residual processing gaps (content, not defects — for the next pass)

These are *coverage* items the data honestly reports; optimizing them means recording
more takes / listening, not data repair:

| Gap | Where | Count | Note |
|---|---|---:|---|
| Unclassified Sydney intents | `big_table_sydney.csv` `intent='unclassified'` | 100 | Sydney is document-sourced; these lack a token (R4) |
| Rust ids mapped but no recorded take (play vanilla) | `big_table_rust.csv` `state='mapped, no take (vanilla audio)'` | 237 | await recordings (O1) |
| Rust event-less / mission left-vanilla | `big_table_rust.csv` | 8 + 230 | `cop.drop` + mission bank out of scope |
| `sheet_needs_review = true` | clover 3, hila 2, hoxton 2 | 7 | owner-flagged community-sheet lines to ear-check |

## 4. Artifacts

- `voice_lines_vox_index.db` — the processing-optimized index (new, derived).
- This file — QA + optimization report.
- Source CSVs: **untouched** (still pass all 26 tests byte-for-byte).
