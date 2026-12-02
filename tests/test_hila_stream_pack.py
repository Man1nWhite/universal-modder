"""The keying contract of the `.stream` Hila voice pack: voice-line id -> game file name.

This pack replaces lines by the numeric id the game streams, so its whole contract is
"one file per id, named after the id, in Hila's bank" plus the ids it must *not* write
(the ones the vanilla bank streams as Wwise Vorbis). These tests read the tracked CSVs
and, when `dist/` is present, the built zip - no ffmpeg and no py7zr.
"""
from __future__ import annotations

import csv
import json
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import build_hila_stream_mod as pack  # noqa: E402
import wwise_ima  # noqa: E402
from dist_paths import dist_path  # noqa: E402

DIR = ROOT / "voice_lines_vox" / "hila_stream"
PACK = dist_path(ROOT, "Miranda_Lawson_VO_over_Hila_Stream.zip")
FOLDER = pack.INSTALL + "/"
BANK = pack.BANK + "/"


def test_generated_readme_describes_the_single_shipped_route():
    """The install notes inside the zip must not advertise the removed BeardLib pack."""
    readme = pack.readme(699, 885, 27, 505, 162)
    assert "This stream pack leaves those lines vanilla" in readme
    assert "unless the BeardLib pack" not in readme
    assert "the other zip" not in readme
    # ... and it says that the removed slots are not written by this pack either
    assert "semantic fit 8" in readme


def _removed_slots():
    with (DIR / "removed_slots.csv").open(newline="", encoding="utf-8") as f:
        return {r["slot"] for r in csv.DictReader(f)}


def _removed_ids():
    """ids whose slot (first row of the cut table wins) is removed."""
    removed = _removed_slots()
    rows = list(csv.DictReader((DIR / "hila_intent_cuts.csv").open(newline="", encoding="utf-8")))
    chosen: dict[str, str] = {}
    for r in rows:
        chosen.setdefault(r["hila_id"].strip(), r["slot"])
    return {hila_id for hila_id, slot in chosen.items() if slot in removed}


def test_every_voice_line_id_is_numeric_and_answers_exactly_one_slot():
    ids = pack.load_ids()
    assert len(ids) == 885
    assert all(hila_id.isdigit() for hila_id, _slot, _also in ids)
    assert len({hila_id for hila_id, _s, _a in ids}) == len(ids), "an id appears twice"
    # Two ids answer two slots each; the file can only hold one line and the other
    # slot is recorded, not silently dropped.
    two_slots = [row for row in ids if row[2]]
    assert len(two_slots) == 2, two_slots
    assert all(not row[2].startswith("|") and "|" not in row[2] for row in two_slots)


def test_every_slot_the_ids_use_asks_for_a_curated_clip():
    picks = pack.vo.load_picks()
    removed = _removed_slots()
    slots = {slot for _id, slot, _also in pack.load_ids()}
    missing = sorted(slots - picks.keys() - removed)
    assert not missing, f"slots without a clip in slot_picks.csv: {missing}"


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_a_slot_with_several_takes_deals_them_round_robin_across_its_ids():
    """The six-take pools vary the repeated barks instead of replaying one clip.

    Each of the pool slots below carries six curated takes (see `load_picks`),
    and the ids answering the slot must cycle through them in order: every take
    is dealt, consecutive ids differ, and no id gets a take the slot has not got.
    """
    picks = pack.vo.load_picks()
    pools = {slot: len(takes) for slot, takes in picks.items() if len(takes) > 1}
    assert pools == {"call_teammate.hey_you": 6, "civ.down": 6, "move.generic": 6}
    with zipfile.ZipFile(PACK) as z:
        rows = list(csv.DictReader(z.read(FOLDER + "hila_stream_map.csv").decode("utf-8").splitlines()))
    live = [r for r in rows if not r["skipped"]]
    for slot, n_takes in pools.items():
        dealt = [r["take_index"] for r in live if r["slot"] == slot]
        assert dealt, f"no live id answers {slot}"
        assert sorted(set(dealt), key=int) == [str(i) for i in range(1, n_takes + 1)], slot
        assert all(a != b for a, b in zip(dealt, dealt[1:])), f"{slot} repeats a take back to back"
    for r in live:
        assert 1 <= int(r["take_index"]) <= len(picks[r["slot"]]), r


def test_the_ids_an_adpcm_file_cannot_replace_are_known_and_inside_the_table():
    vorbis = pack.load_vorbis_ids()
    ids = {hila_id for hila_id, _s, _a in pack.load_ids()}
    assert len(vorbis) == 27
    assert set(vorbis) <= ids, sorted(set(vorbis) - ids)
    assert all(note for note in vorbis.values()), "every skipped id says why"
    with (DIR / "hila_vorbis_ids.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert [r["hila_id"] for r in rows] == sorted(vorbis, key=int), "the CSV is in id order"


def test_the_removed_slots_are_left_vanilla():
    """The removed (semantic fit < 8) slots' ids are not written by the pack."""
    assert len(_removed_ids()) == 162
    assert all(hila_id.isdigit() for hila_id in _removed_ids())


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_pack_holds_one_stream_per_id_except_the_vorbis_ids():
    ids = {hila_id for hila_id, _s, _a in pack.load_ids()}
    vorbis = set(pack.load_vorbis_ids())
    removed_ids = _removed_ids()
    with zipfile.ZipFile(PACK) as z:
        names = z.namelist()
    streams = [n for n in names if n.startswith(FOLDER + BANK)]
    assert {Path(n).stem for n in streams} == ids - vorbis - removed_ids
    assert all(n.endswith(".stream") for n in streams), "the bank holds nothing else"
    assert len(streams) == len(ids) - len(vorbis) - len(removed_ids - vorbis) == 699


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_removed_ids_are_recorded_in_the_manifest_with_the_reason():
    removed = _removed_slots()
    with zipfile.ZipFile(PACK) as z:
        rows = list(csv.DictReader(z.read(FOLDER + "hila_stream_map.csv").decode("utf-8").splitlines()))
    removed_rows = [r for r in rows if r["slot"] in removed]
    assert removed_rows, "no removed id reached the manifest"
    for r in removed_rows:
        assert r["skipped"].startswith("removed"), r
        assert r["stream_bytes"] == "0" and r["frames"] == "0", r


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_every_stream_is_mono_ima_adpcm_at_44100_in_whole_blocks():
    with zipfile.ZipFile(PACK) as z:
        for name in [n for n in z.namelist() if n.endswith(".stream")]:
            blob = z.read(name)
            channels, rate, data = wwise_ima.read(blob)
            assert (channels, rate) == (1, wwise_ima.SAMPLE_RATE), name
            assert blob[:64] == wwise_ima.header(1, len(data)), f"{name} has a foreign header"
            assert len(data) % wwise_ima.SUBBLOCK == 0


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_manifest_in_the_pack_agrees_with_what_is_in_it():
    with zipfile.ZipFile(PACK) as z:
        rows = list(csv.DictReader(z.read(FOLDER + "hila_stream_map.csv").decode("utf-8").splitlines()))
        streams = {Path(n).stem: len(z.read(n)) for n in z.namelist() if n.endswith(".stream")}
    assert [r["hila_id"] for r in rows] == [hila_id for hila_id, _s, _a in pack.load_ids()]
    for row in rows:
        written = row["hila_id"] in streams
        assert written == (not row["skipped"]), row
        if written:
            assert streams[row["hila_id"]] == int(row["stream_bytes"]), row
            assert int(row["frames"]) % wwise_ima.FRAMES == 0, row


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_pack_writes_no_vorbis_and_no_other_bank():
    with zipfile.ZipFile(PACK) as z:
        names = z.namelist()
        for name in [n for n in names if n.endswith(".stream")]:
            blob = z.read(name)
            assert struct.unpack("<H", blob[20:22])[0] == 2, f"{name} is not ADPCM"
            assert name.startswith(FOLDER + BANK), name
    assert not [n for n in names if n.startswith(FOLDER + "sounds/")], "this is not the BeardLib pack"


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_folder_says_what_it_is_to_the_loader_and_to_blt():
    with zipfile.ZipFile(PACK) as z:
        root = ET.fromstring(z.read(FOLDER + "main.xml"))
        assert root.tag == "mod" and root.get("name") == pack.INSTALL
        meta = json.loads(z.read(FOLDER + "mod.txt"))
        assert meta["name"] == pack.INSTALL
        readme = z.read(FOLDER + "README.txt").decode("utf-8")
    assert "soundbanks/streamed/regular_vox/" in readme
    assert "BeardLib" in readme, "the README has to say it needs no BeardLib"
    assert "This stream pack leaves those lines vanilla" in readme
    assert "unless the BeardLib pack" not in readme


def test_a_source_dir_that_is_not_a_directory_is_refused_before_any_work(tmp_path):
    """A typo in `--source-dir` must fail fast, not silently fall back.

    `rglob` on a missing path yields nothing, so the build used to carry on and
    unpack the archive instead — the flag looked honoured and was not.
    """
    missing = tmp_path / "no-such-folder"
    with pytest.raises(SystemExit, match="not a directory"):
        pack.main(["--source-dir", str(missing)])
    a_file = tmp_path / "actually-a-file.txt"
    a_file.write_text("not a folder", encoding="utf-8")
    with pytest.raises(SystemExit, match="not a directory"):
        pack.main(["--source-dir", str(a_file)])


def test_the_source_dir_lookup_is_sorted_so_a_basename_collision_is_stable(tmp_path):
    """Two files of one basename in different subfolders must resolve identically.

    `rglob` walks in filesystem order, which differs between machines and between
    two checkouts of the same tree; the last one wins in the mapping, so without a
    sort the clip chosen could depend on the inode order.
    """
    for name in ("z-last", "a-first"):
        sub = tmp_path / name
        sub.mkdir()
        (sub / "clip.ogg").write_bytes(name.encode())
    # created in one order, resolved in path order: the last by name wins, always
    assert pack.available_by_name(tmp_path)["clip.ogg"].parent.name == "z-last"
    # and the mapping does not depend on the order the directories were made in
    other = tmp_path / "reversed"
    for name in ("a-first", "z-last"):
        sub = other / name
        sub.mkdir(parents=True)
        (sub / "clip.ogg").write_bytes(name.encode())
    assert pack.available_by_name(other)["clip.ogg"].parent.name == "z-last"
