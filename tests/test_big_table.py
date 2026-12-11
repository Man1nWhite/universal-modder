"""The per-heister ledgers, one file per kept heister, under `voice_lines_vox/`.

One row per (heister × stream id) across the five kept heisters (Clover, Hoxton, Hila, Rust,
Sydney), keyed to the reference archives — the actual source audio under `references/voice/`.
This module keeps the ledgers honest: schema, totals, foreign keys, states and the edge
cases the owner called out (cop.drop's event-less slot, the 74746923 .docx errata, the
Hoxton ear-verified lines, the Clover heat-speech summary). Nothing here reads the workbook,
which is deleted 2026-12-11 in favor of these ledgers.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

FIELDS = ["heister", "stream_id", "category", "intent", "community_line", "whisper_line",
          "pack_line", "bank", "state", "mp3", "take_index", "t_start", "t_end", "verdict", "notes"]
EXPECTED = {"Clover": (306, "Clover"), "Hila": (887, "regular_vox"), "Hoxton": (472, "Hoxton"),
            "Rust": (1085, "char_rust"), "Sydney": (1078, "char_sydney")}
FILES = {h: f"big_table_{h.lower()}.csv" for h in EXPECTED}


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _rows() -> list[dict]:
    rows: list[dict] = []
    for filename in FILES.values():
        rows.extend(_read_csv(VOX / filename))
    return rows


def test_schema_and_totals():
    for filename in FILES.values():
        with (VOX / filename).open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            assert list(reader.fieldnames or []) == FIELDS
    rows = _rows()
    assert len(rows) == sum(n for n, _b in EXPECTED.values()) == 3828
    keys = [(r["heister"], r["stream_id"]) for r in rows]
    assert len(keys) == len(set(keys))
    for r in rows:
        assert r["stream_id"].isdigit(), r
    for heister, (n, bank) in EXPECTED.items():
        rs = [r for r in rows if r["heister"] == heister]
        assert len(rs) == n, f"{heister}: {len(rs)} != {n}"
        assert {r["bank"] for r in rs} == {bank}, heister


def test_one_file_per_heister_and_no_combined_ledger():
    # the combined big_table.csv is retired: one file per heister now
    assert not (VOX / "big_table.csv").exists(), "retired combined ledger must not come back"
    present = {p.name for p in VOX.glob("big_table_*.csv")}
    assert present == set(FILES.values()), sorted(present)


def test_categories_and_intent_match_the_source_tables():
    slots = {r["slot"]: r for r in _read_csv(VOX / "shared/slots.csv")}
    cuts = {r["id"]: r for r in _read_csv(VOX / "shared/cuts.csv")}
    char_rust_ids = {r["id"]: r for r in _read_csv(VOX / "packs/rust_geralt/char_rust_ids.csv")}
    miranda_takes = {(r["slot"], r["take_index"]): r for r in _read_csv(VOX / "packs/hila_miranda/takes.csv")}
    for r in _rows():
        if r["heister"] == "Hila":
            cut = cuts[r["stream_id"]]
            assert r["category"] == cut["slot"], r
            assert r["intent"] == cut["intent"], r
            assert r["community_line"] == cut["hila_speech"], r
            assert r["category"] in slots, r
            # the per-id pack line is the clip played for this id's assigned take (manifest)
            take = miranda_takes.get((r["category"], r["take_index"]))
            if take:
                assert r["pack_line"] == take["clip_text"], r
            assert slots[r["category"]]["clip_text"].strip(), r
        elif r["heister"] == "Rust":
            entry = char_rust_ids[r["stream_id"]]
            assert r["category"] == entry["slot"], r
            assert r["category"] in slots, r
            # Rust plays the shared slot's canonical bark via <random> takes
            assert slots[r["category"]]["clip_text"] == r["pack_line"], r


def test_states_match_the_shipped_pack():
    rows = _rows()
    hila = [r for r in rows if r["heister"] == "Hila"]
    shipped = [r for r in hila if r["state"] == "shipped (.stream)"]
    fallback = [r for r in hila if r["state"] == "fallback (Vorbis hybrid; no ADPCM .stream)"]
    assert len(shipped) == 860 and len(fallback) == 27, (len(shipped), len(fallback))
    assert all(r["mp3"] and r["take_index"] and r["t_start"] and r["t_end"] for r in shipped)
    assert all(r["mp3"] and r["take_index"] for r in fallback)

    rust = [r for r in rows if r["heister"] == "Rust"]
    assert sum(1 for r in rust if r["state"] == "shipped (BeardLib)") == 1077
    assert sum(1 for r in rust if r["state"] == "event-less (unshipped)") == 8
    sydney = [r for r in rows if r["heister"] == "Sydney"]
    assert all(r["state"] == "reference bank (no pack)" for r in sydney)
    assert all(not r["mp3"] and not r["take_index"] for r in sydney)
    assert all(r["state"] == "reference bank (no pack)" for r in rows if r["heister"] in ("Hoxton", "Clover"))


def test_every_whisper_line_is_nonempty():
    for r in _rows():
        assert r["whisper_line"].strip(), r


def test_cop_drop_is_event_less_and_undirected():
    rows = _rows()
    hila_drop = [r for r in rows if r["heister"] == "Hila" and r["category"] == "cop.drop"]
    rust_drop = [r for r in rows if r["heister"] == "Rust" and r["category"] == "cop.drop"]
    assert len(hila_drop) == 7, hila_drop
    assert len(rust_drop) == 8, rust_drop
    for r in hila_drop:
        assert r["state"] == "shipped (.stream)", r
        assert "no drop-weapon event" in r["notes"], r
        assert r["mp3"] and r["t_start"] and r["t_end"]
    for r in rust_drop:
        assert r["state"] == "event-less (unshipped)", r
        assert "no drop-weapon event" in r["notes"], r
        assert r["mp3"] and r["verdict"]


def test_sydney_rows_and_errata():
    rows = _rows()
    sydney = {r["stream_id"]: r for r in rows if r["heister"] == "Sydney"}
    assert len(sydney) == 1078
    assert sydney["74746923"]["community_line"] == "We got a jammed drill on our hands."
    assert "docx mislabeled" in sydney["74746923"]["notes"]
    # the workbook/account sheet for the docx-superseded ids
    for id_ in ("75103998",):
        assert sydney[id_]["community_line"] == "Crikey, get a move on then."


def test_hoxton_clover_labels_notes_and_ear_verified():
    rows = _rows()
    hc = [r for r in rows if r["heister"] in ("Hoxton", "Clover")]
    assert len(hc) == 778
    assert sum(1 for r in hc if r["community_line"].strip()) == 244
    assert all(r["community_line"] == "FWB heat speech" for r in hc if r["stream_id"] == "87311280")
    assert all("heat-speech summary" in r["notes"] for r in hc if r["stream_id"] == "87311280")
    ear = [r for r in hc if "ear-verified (owner" in r["notes"]]
    assert {r["stream_id"] for r in ear} == {"52105353", "58117371"}
    sub = [r for r in hc if "sub-second clip" in r["notes"]]
    assert len(sub) == 24, sub
    for r in ear:
        assert r["community_line"].strip() and "sub-second" not in r["notes"]
