"""`voice_lines_vox/voices.csv` is the one voice table, and its derived cells may not drift.

Since D164 the table is the only voice file: one row per (bank, id) or per take, every kept
heister in one file, carrying the take, the route, the BeardLib names and the words. Five of its
columns are *derived* (`key`, `line`, `en`, `status`, `source`) plus the terse `review` tags —
`tools/build_voices_db.py` recomputes them from the row itself. These tests pin what keeps it
readable and honest:

* the derived cells are exactly what the generator computes (a hand edit fails, not just a stale
  file), and the `--check` gate agrees;
* it covers every row once, under a unique `key`, with the per-heister counts the packs carry;
* `status` is a closed normalization of the row's own `state`, and the counts agree;
* `line`/`en` are never blank, `review` only carries declared tags, and `source` names one file.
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
from vo.ledger import ALL_HEISTERS, DERIVED, FIELDS  # noqa: E402

#: the per-heister row counts the table holds (id / slot / callout)
EXPECTED_ROWS = {
    "Clover": (306, 0, 0),
    "Hila": (1089, 67, 0),
    "Hoxton": (2030, 160, 51),
    "Rust": (1315, 139, 58),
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


def test_every_row_appears_once_under_a_unique_key():
    rows = _rows()
    assert len(rows) == 6525
    assert len({r["key"] for r in rows}) == len(rows), "a key names two rows"
    for heister in ALL_HEISTERS:
        mine = Counter(r["kind"] for r in rows if r["heister"] == heister)
        assert tuple(mine[kind] for kind in ("id", "slot", "callout")) == EXPECTED_ROWS[heister], heister
    # a key is the numeric id on an id row and the row's own identity on a take row
    for row in rows:
        if row["kind"] == "id":
            assert row["key"].isdigit(), row["key"]
            assert row["key"] == str(int(row["key"])), f"an id key keeps no leading zero: {row['key']}"
        else:
            assert row["key"] == ":".join((row["heister"], row["bank"], row["kind"],
                                           row["category"], row["key"].rsplit(":", 1)[1])), row["key"]


def test_status_is_a_closed_normalization_of_the_states():
    """Thirteen `state` values become nine statuses; every state maps, and the counts agree."""
    rows = _rows()
    assert set(db.STATUS) == {r["state"] for r in rows}, "a row's state has no status"
    assert sorted(set(db.STATUS.values())) == sorted({
        "shipped_stream", "shipped_beardlib", "shipped_hybrid", "reference", "vanilla",
        "mapped_no_take", "recorded", "event_less", "recorded_unshipped"})
    assert Counter(r["status"] for r in rows) == Counter(db.STATUS[r["state"]] for r in rows)
    assert Counter(r["status"] for r in rows).most_common() == [
        ("shipped_stream", 2543), ("reference", 1616), ("shipped_beardlib", 1042), ("vanilla", 775),
        ("recorded", 278), ("mapped_no_take", 229), ("shipped_hybrid", 27), ("event_less", 12),
        ("recorded_unshipped", 3)]
    # a shipping status names a route, and only a shipping status does
    for row in rows:
        if row["status"].startswith("shipped_"):
            assert row["route"] in {"stream", "beardlib", "hybrid"}, row["key"]
        else:
            assert row["route"] == "", row["key"]


def test_the_columns_are_the_schema_and_the_words_are_never_missing():
    rows = _rows()
    assert tuple(rows[0]) == tuple(FIELDS), "the header is not the schema's column list"
    assert len(FIELDS) == 55
    for row in rows:
        assert row["line"].strip(), f"{row['key']} says nothing"
        assert row["en"].strip(), f"{row['key']} has no English reading"
        assert any("\n" in value for value in row.values()) is False, row["key"]


def test_the_words_that_play_follow_the_status():
    """`line` is the pack's words when the row ships and the English reading when it does not."""
    ships = 0
    for row in _rows():
        if row["kind"] != "id":
            continue
        if row["status"] in db.PLAYS:
            ships += 1
            assert row["line"] == (row["pack_line"] or row["clip_text"]), row["key"]
        else:
            assert row["line"] == row["en"], row["key"]
    # every id that ships (the BeardLib clip rows are takes, not ids) plus nothing else
    assert ships == 2543 + 848 + 27, "the ids that play their own words"


def test_review_tags_are_the_declared_set_and_read_as_tags():
    rows = _rows()
    tags = Counter()
    for row in rows:
        if not row["review"]:
            continue
        parts = row["review"].split(",")
        assert parts == sorted(parts), f"{row['key']} tags are not sorted"
        for tag in parts:
            assert tag in db.TAGS, f"{row['key']}: undeclared tag {tag!r}"
            assert " " not in tag, f"a tag is one word: {tag!r}"
            tags[tag] += 1
    assert len(db.TAGS) == 25   # D165 added `read_from_line` and `not_read`
    # the three biggest flags, and the three rarest, straight off the table
    assert tags["source_conflict"] == 981
    assert tags["events_never_fire"] == 577
    assert tags["mission_not_built"] == 394
    assert tags["sheet_id_fix"] == 2
    assert tags["sheet_summary_only"] == 1
    assert tags["docx_mislabeled"] == 1
    # every row D165/D166 read now says `read_from_line` (195) or `not_read` (12), and the old
    # "ambiguous"/"unclassified upstream" prose that named the flags is gone
    assert tags["read_from_line"] == 195
    assert tags["not_read"] == 12
    assert tags["id_absent"] == 288
    assert tags["ear_check"] == 129
    # D170 added two explicit bank-absence reviews; the other three computer rows
    # retain their existing review state.
    assert sum(1 for row in rows if not row["review"]) == 3474


def test_computer_done_rows_keep_their_primary_evidence_and_unresolved_id():
    """The direct v24 take route must not erase conflicting numeric-ID provenance."""
    rows = _rows()
    by_id = {row["stream_id"]: row for row in rows if row["heister"] == "Hoxton"}
    expected = {
        "14838561": ("p08|p09", "v24", "id_absent"),
        "132611538": ("p08|p09", "v24", ""),
        "199619767": ("p08|p09", "p08|p09", "ear_check,id_absent"),
        "238171104": ("v24", "v24", "id_absent"),
        "336667434": ("v24", "v24", "events_never_fire"),
    }
    for stream_id, (event_ids, slot_event_ids, review) in expected.items():
        row = by_id[stream_id]
        assert (row["category"], row["event_ids"], row["slot_event_ids"], row["review"]) == (
            "callout.computer_done", event_ids, slot_event_ids, review)
    assert "community sheet: Hoxton" in by_id["14838561"]["notes"]
    assert "community sheet: Hoxton" in by_id["132611538"]["notes"]
    assert "occurrence only, not a semantic HIRC verification" in by_id["132611538"]["notes"]
    assert "community sheet row is blank" in by_id["199619767"]["notes"]
    assert "legacy p08|p09 mapping retained pending primary evidence" in by_id["199619767"]["notes"]
    assert "community Sound-files sheet row is blank" in by_id["238171104"]["notes"]
    assert "community Sound-files sheet row is blank" in by_id["336667434"]["notes"]
    direct_takes = [row for row in rows if row["heister"] == "Hoxton"
                    and row["category"] == "callout.computer_done"
                    and row["kind"] == "callout"]
    assert direct_takes and all(row["event_ids"] == "v24" for row in direct_takes)


def test_source_names_the_one_file_the_row_comes_from():
    rows = _rows()
    by_heister = Counter()
    for row in rows:
        source = row["source"]
        if not source:
            by_heister[row["heister"]] += 1
            continue
        if source.startswith("references/voice/"):
            assert source.count("/") == 3, source           # references/voice/<Char>/<take>.mp3
            assert Path(source).suffix in {".mp3", ".ogg", ".wav"}, source
        else:
            archive, _, member = source.partition(":")
            assert archive.endswith(".7z") and member.endswith(".english.wav"), source
    # only Hoxton's unvoiced ids (silenced via stub at pack build, D168/D169) have neither
    assert by_heister == {"Hoxton": 381}
    assert sum(1 for r in rows if r["source"].startswith("references/voice/")) == 3897


def test_a_reader_lands_on_the_right_row_for_each_heister():
    """Spot checks: one row per pack route, plus the reference banks and the two flagged ids."""
    by_key = {r["key"]: r for r in _rows()}
    hila = by_key["712675"]                                     # Mira take over a Hila id
    assert (hila["heister"], hila["category"], hila["status"], hila["route"]) == (
        "Hila", "downed.need_help", "shipped_stream", "stream")
    assert hila["line"] == "I need backup!" and hila["verdict"] == "MATCH"
    assert hila["source"] == "references/voice/Miranda/downed.need_help.1.downed.need_help.mp3"
    arivus = by_key["102707996"]                                # Arivus take over a Hoxton mission id
    assert (arivus["bank"], arivus["status"], arivus["source"]) == (
        "robbers_mission_gen", "shipped_stream",
        "references/voice/Arivus/mark.turret.1.Вражеская-турель!.mp3")
    rust = by_key["88797"]                                      # Geralt over Rust, Russian pool
    assert (rust["status"], rust["route"], rust["intent"]) == ("shipped_beardlib", "beardlib", "mask_up")
    assert rust["line"].startswith("Очередной контракт.") and rust["en"] == "Let's fucking do this."
    assert rust["review"] == "source_conflict"
    sydney = by_key["92286"]                                    # a reference bank, no pack
    assert (sydney["heister"], sydney["status"], sydney["route"]) == ("Sydney", "reference", "")
    assert sydney["source"] == "Sydney.7z:92286.english.wav"
    clover = by_key["87311280"]
    assert clover["review"] == "ear_check,sheet_summary_only", clover["review"]
    vanilla = by_key["118168214"]                               # Hoxton, deliberately untouched
    assert (vanilla["status"], vanilla["source"], vanilla["review"]) == (
        "vanilla", "", "left_vanilla_intentional")
    take = by_key["Rust:char_rust:slot:mask.go:2"]
    assert (take["kind"], take["line"], take["verdict"]) == ("slot", "Бойня сама себя не устроит.", "MATCH")
