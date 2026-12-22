"""`voice_lines_vox/voices.csv` is the one voice table, and its derived cells may not drift.

Since D164 the table is the only voice file; since D184 it is one row per event claim —
every kept heister in one file, each row carrying its take, the state and the words. One of
its columns is *derived* (`intent_gloss`) — `tools/build_voices_db.py` recomputes it from the
row itself — and everything the slimmed schema no longer stores (the words that play, the
Vorbis flag, the BeardLib names, the trim length, the source locator) is a pure function of
these columns via `vo.ledger` helpers. These tests pin what keeps it readable and honest:

* the derived cells are exactly what the generator computes, and the `--check` gate agrees;
* it covers every row once, with the per-heister counts the packs carry;
* every `state` maps cleanly to a shipping route via `ledger.route_of`;
* `en` is never blank and `ledger.source_of` names one file.
"""
from __future__ import annotations

import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
CSV = VOX / "voices.csv"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import build_voices_db as db  # noqa: E402
from vo.ledger import (  # noqa: E402
    ALL_HEISTERS,
    DERIVED,
    FIELDS,
    PLAYS_STATES,
    SHIPPING_STATES,
    VALID_STATES,
    line_of,
    merge_id_rows,
    route_of,
    row_label,
    source_of,
    voice_dirs,
)

#: the per-heister row counts the table holds (id / slot / callout), one row per event
EXPECTED_ROWS = {
    "Clover": (306, 0, 0),
    "Hila": (2139, 68, 0),
    "Hoxton": (5433, 510, 80),
    "Rust": (4296, 249, 68),
    "Sydney": (1310, 0, 0),
}


def _rows() -> list[dict[str, str]]:
    with CSV.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_the_derived_cells_are_generated_not_hand_edited():
    """Every derived cell equals what the generator computes from the row, cell for cell."""
    rows = _rows()
    assert [tuple(r[f] for f in DERIVED) for r in rows] == \
        [tuple(r[f] for f in DERIVED) for r in db.refresh(rows)], \
        "a derived cell in voices.csv is not what tools/build_voices_db.py computes"
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "build_voices_db.py"), "--check"],
                          capture_output=True, text=True, cwd=ROOT)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "up to date" in done.stdout


def test_every_row_appears_once_with_expected_counts():
    rows = _rows()
    assert len(rows) == 14459
    id_keys = [(r["heister"], r["bank"], r["stream_id"], r["event_ids"]) for r in rows
               if r["kind"] == "id"]
    assert len(id_keys) == len(set(id_keys)), "a (heister, bank, stream_id, event_ids) names two rows"
    # One row per event (D184): the natural key of a clip row is the event it answers
    # plus the legacy (cut_line, take_index) it keeps.
    clip_keys = [(r["heister"], r["bank"], r["kind"], r["event_ids"], r["cut_line"], r["take_index"])
                 for r in rows if r["kind"] != "id"]
    dupes = {k for k in clip_keys if clip_keys.count(k) > 1}
    assert dupes == set(), dupes
    for heister in ALL_HEISTERS:
        mine = Counter(r["kind"] for r in rows if r["heister"] == heister)
        assert tuple(mine[kind] for kind in ("id", "slot", "callout")) == EXPECTED_ROWS[heister], heister
    for row in rows:
        if row["kind"] == "id":
            assert row["stream_id"].isdigit(), row["stream_id"]
            assert row["stream_id"] == str(int(row["stream_id"])), row["stream_id"]


def test_states_and_routes_are_closed_and_consistent():
    """Every state is declared, and `route_of` derives the shipping route exclusively from state."""
    rows = _rows()
    assert {r["state"] for r in rows} <= VALID_STATES
    counts = Counter(r["state"] for r in rows)
    assert counts.most_common() == [
        ("shipped (.stream)", 6141),
        ("shipped (BeardLib)", 3756),
        ("reference bank (no pack)", 1616),
        ("shipped (.stream, mission bank)", 808),
        ("mapped, no take (vanilla audio)", 774),
        ("left vanilla (unwritten)", 621),
        ("recorded (stream take pool)", 590),
        ("fallback (Vorbis hybrid; no ADPCM .stream)", 76),
        ("recorded (id-keyed bank; the ids carry it)", 68),
        ("event-less (unshipped)", 9),
    ]
    for row in rows:
        if row["state"] in SHIPPING_STATES:
            assert route_of(row) in {"stream", "beardlib", "hybrid"}, row_label(row)
        else:
            assert route_of(row) == "", row_label(row)


def test_the_columns_are_the_schema_and_the_words_are_never_missing():
    rows = _rows()
    assert tuple(rows[0]) == tuple(FIELDS), "the header is not the schema's column list"
    assert len(FIELDS) == 22
    for row in rows:
        assert line_of(row).strip(), f"{row_label(row)} says nothing"
        assert row["en"].strip(), f"{row_label(row)} has no English reading"
        assert any("\n" in value for value in row.values()) is False, row_label(row)


def test_the_words_that_play_follow_the_state():
    """`line_of` is the pack's words when the row ships and the English reading when it does not."""
    ships = 0
    for row in _rows():
        if row["kind"] != "id":
            continue
        if row["state"] in PLAYS_STATES:
            ships += 1
            assert line_of(row) == (row["pack_line"] or row["clip_text"]), row_label(row)
        else:
            assert line_of(row) == row["en"], row_label(row)
    assert ships == 10473, "the ids that play their own words"


def test_computer_done_rows_keep_recorded_id_events():
    rows = _rows()
    by_id = merge_id_rows([row for row in rows if row["heister"] == "Hoxton" and row["kind"] == "id"])
    # one row per event (D184): an id's full claim lives on its merged row
    assert by_id[("robbers_mission_gen", "14838561")]["event_ids"] == "p08|p09"
    assert by_id[("robbers_mission_gen", "199619767")]["event_ids"] == "p08|p09"
    assert "slot_event_ids" not in by_id[("robbers_mission_gen", "14838561")]


def test_source_names_the_one_file_the_row_comes_from():
    rows = _rows()
    dirs = voice_dirs(rows)
    by_heister = Counter()
    for row in rows:
        source = source_of(row, dirs.get(row["heister"], ""))
        if not source:
            by_heister[row["heister"]] += 1
            continue
        if source.startswith("references/voice/"):
            assert source.count("/") == 3, source
            assert Path(source).suffix in {".mp3", ".ogg", ".wav"}, source
        else:
            archive, _, member = source.partition(":")
            assert archive.endswith(".7z") and member.endswith(".english.wav"), source
    assert by_heister == {"Hoxton": 413, "Rust": 4}
    assert sum(1 for r in rows
               if source_of(r, dirs.get(r["heister"], "")).startswith("references/voice/")) == 11448


def test_a_reader_lands_on_the_right_row_for_each_heister():
    """Spot checks: one row per pack route, plus the reference banks and the unvoiced id."""
    rows = _rows()
    dirs = voice_dirs(rows)
    by_id = {(r["heister"], r["stream_id"]): r
             for r in merge_id_rows([r for r in rows if r["kind"] == "id"]).values()}
    hila = by_id[("Hila", "712675")]
    assert (hila["heister"], hila["state"], route_of(hila)) == (
        "Hila", "shipped (.stream)", "stream")
    assert line_of(hila) == "I need backup!"
    assert source_of(hila, dirs["Hila"]) == \
        "references/voice/Miranda/i-need-backup.1.mp3"
    arivus = by_id[("Hoxton", "102707996")]
    assert (arivus["bank"], arivus["state"], source_of(arivus, dirs["Hoxton"])) == (
        "robbers_mission_gen", "shipped (.stream, mission bank)",
        "references/voice/Arivus/вражеская-турель.1.mp3")
    rust = by_id[("Rust", "88797")]
    assert (rust["state"], route_of(rust), rust["event_ids"]) == (
        "shipped (BeardLib)", "beardlib", "a01x_any")
    assert line_of(rust).startswith("Очередной контракт.") and rust["en"] == "Let's fucking do this."
    sydney = by_id[("Sydney", "92286")]
    assert (sydney["heister"], sydney["state"], route_of(sydney)) == (
        "Sydney", "reference bank (no pack)", "")
    assert source_of(sydney) == "Sydney.7z:92286.english.wav"
    clover = by_id[("Clover", "87311280")]
    assert line_of(clover).strip(), line_of(clover)
    vanilla = by_id[("Hoxton", "118168214")]
    assert (vanilla["state"], source_of(vanilla)) == ("left vanilla (unwritten)", "")
    take = next(r for r in rows
                if r["heister"] == "Rust" and r["bank"] == "char_rust"
                and r["kind"] == "slot" and r["event_ids"] == "a01x_any"
                and r["take_index"] == "2")
    assert (take["kind"], line_of(take)) == ("slot", "Бойня сама себя не устроит.")


def test_intent_glosses_use_id_events_only():
    """The gloss uses recorded event claims only, without the retired slot mapping."""
    rows = _rows()
    row = merge_id_rows([r for r in rows if r['kind'] == 'id'])[('robbers_mission_gen', '14838561')]
    assert row['intent_gloss'] == ('p08: Computer is Jammed (d03_plu is better) | '
                                   'p09: Computer Jammed Again (d04_plu is better)')
    assert 'slot_event_ids' not in row
    assert 'slot_intent_gloss' not in row
    assert db._intent_gloss('missing_event|missing_event', {}) == 'missing_event: [not in reference sheet]'
    assert db._intent_gloss('', {}) == ''


def test_intent_gloss_is_derived_from_sheet_not_manually_typed():
    rows = _rows()
    row = merge_id_rows([r for r in rows if r['kind'] == 'id'])[('robbers_mission_gen', '14838561')]
    row['intent_gloss'] = 'wrong'
    assert db.refresh([row])[0]['intent_gloss'].startswith('p08: Computer is Jammed')
