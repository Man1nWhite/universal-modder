"""Auxiliary reference catalog carried inside the per-heister big tables.

The catalog is stored as JSON in the reserved ``catalog_json`` cell on the first
Hila row. Keeping it in the same ledger files makes those files the sole tracked
voice-data inputs; readers never fall back to a parallel directory.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VOX = ROOT / "voice_lines_vox"
CATALOG_COLUMN = "catalog_json"
CATALOG_HEISTER = "hila"


def read_catalog() -> dict[str, list[dict[str, str]]]:
    path = VOX / "big_table_hila.csv"
    csv.field_size_limit(sys.maxsize)
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if CATALOG_COLUMN not in (reader.fieldnames or []):
            raise SystemExit(f"{path.name}: missing {CATALOG_COLUMN} catalog column")
        encoded = "".join(row.get(CATALOG_COLUMN, "") or "" for row in reader)
    if not encoded:
        raise SystemExit(f"{path.name}: embedded voice catalog is empty")
    data = json.loads(encoded)
    if not isinstance(data, dict) or not all(isinstance(v, list) for v in data.values()):
        raise SystemExit(f"{path.name}: malformed embedded voice catalog")
    return data


def table(name: str) -> list[dict[str, str]]:
    """Return a named catalog table (catalog dataset name)."""
    return read_catalog().get(name, [])


def store_catalog(data: dict[str, list[dict[str, str]]]) -> None:
    """Write catalog into the first Hila ledger row, preserving every other ledger value."""
    from . import ledger

    path = VOX / "big_table_hila.csv"
    rows = ledger.read_ledger(path, write=True)
    if not rows:
        raise SystemExit(f"{path.name}: cannot store catalog without ledger rows")
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    chunk_size = 100_000  # stay below Python csv's default per-field size limit
    chunks = [encoded[i:i + chunk_size] for i in range(0, len(encoded), chunk_size)]
    for row in rows:
        row[CATALOG_COLUMN] = ""
    if len(chunks) > len(rows):
        raise SystemExit(f"catalog needs {len(chunks)} rows, only {len(rows)} are available")
    for row, chunk in zip(rows, chunks):
        row[CATALOG_COLUMN] = chunk
    ledger.write_ledger(path, rows)
