"""`voice_lines_vox/voices.csv` is the readable view of the five ledgers, and it may not drift.

The ledgers stay the build input (D158): one file per heister, 49 columns, one row per (bank, id).
`tools/build_voices_db.py` compacts them into one tracked table a person can browse — all five
heisters, one `key` per row, nine normalized statuses and a terse `review` column. These tests pin
the properties that make it readable and keep it a *view*:

* it is exactly what the generator builds (so a hand edit fails, not just a stale file);
* it covers every ledger row once, with no row invented;
* `status` is a closed normalization of the ledger's own `state` values, and the counts agree;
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
from vo.ledger import ALL_HEISTERS, read_all_ledgers  # noqa: E402

#: the per-heister row counts the ledgers hold (id / slot / callout)
EXPECTED_ROWS = {
    "Clover": (306, 0, 0),
    "Hila": (1089, 67, 0),
    "Hoxton": (2022, 164, 22),
    "Rust": (1315, 144, 55),
    "Sydney": (1310, 0, 0),
}


def _rows() -> list[dict[str, str]]:
    with CSV.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ledger_rows() -> list[dict[str, str]]:
    ledgers = read_all_ledgers(VOX)
    return [row for heister in ALL_HEISTERS for row in ledgers[heister]]


def test_the_table_is_generated_not_hand_edited():
    """The tracked file equals the generator's build, row for row and cell for cell."""
    assert _rows() == db.build(), "voices.csv is not what tools/build_voices_db.py builds"
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "build_voices_db.py"), "--check"],
                          capture_output=True, text=True, cwd=ROOT)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "up to date" in done.stdout


def test_every_ledger_row_appears_once_under_a_unique_key():
    rows = _rows()
    ledger = _ledger_rows()
    assert len(rows) == len(ledger) == 6494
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


def test_status_is_a_closed_normalization_of_the_ledger_states():
    """Thirteen `state` values become nine statuses; every state maps, and the counts agree."""
    assert set(db.STATUS) == {r["state"] for r in _ledger_rows()}, "a ledger state has no status"
    assert sorted(set(db.STATUS.values())) == sorted({
        "shipped_stream", "shipped_beardlib", "shipped_hybrid", "reference", "vanilla",
        "mapped_no_take", "recorded", "event_less", "recorded_unshipped"})
    rows = _rows()
    assert Counter(r["status"] for r in rows) == Counter(db.STATUS[r["state"]] for r in _ledger_rows())
    assert Counter(r["status"] for r in rows).most_common() == [
        ("shipped_stream", 2549), ("reference", 1616), ("shipped_beardlib", 1044), ("vanilla", 761),
        ("recorded", 253), ("mapped_no_take", 229), ("shipped_hybrid", 27), ("event_less", 12),
        ("recorded_unshipped", 3)]
    # a shipping status names a route, and only a shipping status does
    for row in rows:
        if row["status"].startswith("shipped_"):
            assert row["route"] in {"stream", "beardlib", "hybrid"}, row["key"]
        else:
            assert row["route"] == "", row["key"]


def test_the_columns_are_short_and_the_words_are_never_missing():
    rows = _rows()
    assert tuple(rows[0]) == db.FIELDS, "the header is not the generator's column list"
    assert len(db.FIELDS) == 14
    for row in rows:
        assert row["line"].strip(), f"{row['key']} says nothing"
        assert row["en"].strip(), f"{row['key']} has no English reading"
        assert any("\n" in value for value in row.values()) is False, row["key"]


def test_the_words_that_play_follow_the_status():
    """`line` is the pack's words when the row ships and the English reading when it does not."""
    ledgers = read_all_ledgers(VOX)
    index = {(r["heister"], r["kind"], r["stream_id"] or r["category"]): r
             for rows in ledgers.values() for r in rows if r["kind"] == "id"}
    ships = 0
    for row in _rows():
        if row["kind"] != "id":
            continue
        source = index[(row["heister"], row["kind"], row["key"])]
        if row["status"] in db.PLAYS:
            ships += 1
            assert row["line"] == (source["pack_line"] or source["clip_text"]), row["key"]
        else:
            assert row["line"] == row["en"], row["key"]
    # every id that ships (the BeardLib clip rows are takes, not ids) plus nothing else
    assert ships == 2549 + 848 + 27, "the ids that play their own words"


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
    assert len(db.TAGS) == 23
    # the three biggest flags, and the three rarest, straight off the ledgers
    assert tags["source_conflict"] == 983
    assert tags["events_never_fire"] == 722
    assert tags["mission_not_built"] == 499
    assert tags["sheet_id_fix"] == 2
    assert tags["sheet_summary_only"] == 1
    assert tags["docx_mislabeled"] == 1
    assert sum(1 for row in rows if not row["review"]) == 3365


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
    # only Hoxton's untouched vanilla ids have neither a take nor an extracted member
    assert by_heister == {"Hoxton": 262}
    assert sum(1 for r in rows if r["source"].startswith("references/voice/")) == 3880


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
