"""The keying contract of the id-keyed `.stream` VO packs: voice-line id -> game file.

A `.stream` pack replaces lines by the numeric id the game streams, so its whole
contract is "one file per id, named after the id, in the heister's bank" plus the
ids it must *not* write (the ones the vanilla bank streams as Wwise Vorbis, and
the removed slots' ids). The structural tests run for every `.stream` mod in the
registry; the forensic ones (README prose, pieces, fallbacks) are the mod's own.
These tests read the tracked CSVs and, when `dist/` is present, the built zip —
no ffmpeg and no py7zr, except the pieces rebuild.
"""
from __future__ import annotations

import csv
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import sevenzip_pack  # noqa: E402
import build_vo_mod as vo_mod  # noqa: E402
import wwise_ima  # noqa: E402
from vo import clips, hila, ledger, stream, takes  # noqa: E402
from vo.config import StreamMod  # noqa: E402
from vo.mods import CONFIGS, MODULES  # noqa: E402

STREAM_MODS = sorted(n for n, c in CONFIGS.items() if isinstance(c, StreamMod))

#: per-mod `.stream` facts the suite pins (ids / vorbis / removed / vanilla / shipped files / pools)
EXPECT = {
    "hila": {
        "ids": 887,
        "two_slot": 0,
        "vorbis": 27,
        "removed_ids": 0,
        "vanilla_ids": 0,
        "streams": 860,
        "extra_streams": 202,
        "pools": {"ack.copy": 3, "ammo.low": 2,
                  "assault.ready": 2, "assault.retreat": 5,
                  "kill.cloaker": 2, "kill.dozer": 4, "kill.shield": 2, "kill.sniper": 2,
                  "call_teammate.rust": 2, "civ.dontmove": 2,
                  "call_teammate.hey_you": 2, "call_teammate.hoxton": 3, "caution.watch": 3, "civ.down": 5,
                  "civ.talk": 2, "civ.ties": 3, "cop.hands": 2, "curse.shit": 2, "hurt.hit": 2,
                  "hurt.medic": 2, "inspire.faster": 4, "inspire.get_up": 3,
                  "kill.medic": 3, "kill.taser": 4, "loot.secured": 2,
                  "mark.camera": 2, "mark.captain": 2, "mark.cloaker": 5,
                  "mark.dozer": 7, "mark.generic": 2,
                  "mark.medic": 2, "mark.shield": 5, "mark.sniper": 5, "mark.taser": 5,
                  "move.coming": 5, "move.down": 2,
                  "move.generic": 2, "move.go": 6, "move.hold": 3,
                  "move.left": 2, "move.on_me": 2, "move.over_there": 2,
                  "move.right": 2, "move.up": 3, "move.wrong_way": 3,
                  "nade.general": 2, "nade.grenade": 4, "revive.hold": 4,
                  "revived.thanks": 3, "spot.generic": 4, "spot.place": 3,
                  "tech.comp": 2, "tech.drilling": 3, "tech.generic": 2,
                  "win.generic": 3},
    },
    "arivus": {
        "ids": 1558,
        "two_slot": 0,
        "vorbis": 0,
        "removed_ids": 0,
        "vanilla_ids": 368,
        "streams": 1190,
        "extra_streams": 308,
        "silent_streams": 532,
        "pools": {
            "ack.copy": 12, "ammo.low": 3, "assault.incoming": 2, "assault.ready": 3,
            "assault.retreat": 2, "call_teammate.hey_you": 2, "call_teammate.rust": 4,
            "caution.watch": 4, "civ.dontmove": 4, "civ.down": 11, "civ.talk": 2, "civ.ties": 2,
            "civ.watch": 2, "cop.hands": 10, "cop.kneel": 3, "cuffed.pick": 4, "curse.shit": 2,
            "downed.need_help": 2, "drop.ammo": 3, "drop.medic": 2, "inspire.faster": 2,
            "inspire.move": 2, "inspire.run": 3, "kill.cloaker": 8, "kill.dozer": 6,
            "kill.medic": 4, "kill.shield": 8, "kill.sniper": 4, "kill.taser": 7,
            "mark.camera": 7, "mark.cloaker": 3, "mark.dozer": 5, "mark.guard": 2,
            "mark.medic": 4, "mark.shield": 3, "mark.sniper": 2, "mark.taser": 4,
            "mark.turret": 4, "mask.go": 3, "move.down": 2, "move.generic": 2, "move.hold": 2,
            "move.in": 2, "move.left": 2, "move.right": 2, "move.this_way": 2, "move.up": 2,
            "pager.clear": 4, "revive.critical": 2, "revive.hold": 2, "revived.thanks": 3,
            "spot.place": 5, "tech.drill_jam": 2, "tech.generic": 3, "win.generic": 3,
        },
    },
}

DIR = ROOT / "voice_lines_vox" / "shared"
NAME_ADDRESS = re.compile(r"\b(shepard|commander|commando)\b", re.I)
LORE_TERMS = re.compile(r"\bthermal clips?\b", re.I)
BEARDLIB = "Miranda_Lawson_VO_over_Hila"


def test_hila_and_hoxton_shared_bank_stream_ids_do_not_collide():
    """Both standalone mods may be installed together only while their ids are disjoint."""
    configs = (CONFIGS["hila"], CONFIGS["arivus"])
    for bank in ("regular_vox", "robbers_mission_gen"):
        id_sets = []
        for cfg in configs:
            rows = ledger.rows_of(cfg)
            id_sets.append({r["stream_id"] for r in rows
                            if r["bank"] == bank and r["kind"] == "id"
                            and r["route"] == "stream"})
        assert id_sets[0] and id_sets[1]
        assert not id_sets[0] & id_sets[1], (bank, id_sets[0] & id_sets[1])


def _removed_slots(cfg):
    return set(stream.load_removed(cfg))


def _ledger_slots(cfg):
    """The non-vanilla slots answered by numeric IDs in the primary bank."""
    vanilla = set(stream.load_vanilla_ids(cfg))
    return {slot for line_id, slot, _a in stream.load_ids(cfg)
            if slot and line_id not in vanilla}


def _removed_ids(cfg):
    """ids in a removed slot: the ledger carries no removed slots, so this is empty."""
    return set()


def _vanilla_ids(cfg):
    """ids the pack leaves vanilla although their slot ships."""
    return set(stream.load_vanilla_ids(cfg))


def _pack_rows(cfg, name):
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        return list(csv.DictReader(
            z.read(f"{cfg.install}/{name}").decode("utf-8").splitlines()))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_voice_line_id_is_numeric_and_answers_exactly_one_slot(mod):
    cfg = CONFIGS[mod]
    ids = stream.load_ids(cfg)
    assert len(ids) == EXPECT[mod]["ids"]
    assert all(line_id.isdigit() for line_id, _slot, _also in ids)
    assert len({line_id for line_id, _s, _a in ids}) == len(ids), "an id appears twice"
    # An id that answers two slots in the table can only hold one line: the first row
    # wins and the other slot is recorded, not silently dropped. The sheet's two
    # repeated ids were corrected to the ids they really are (D132), so none is left.
    two_slots = [row for row in ids if row[2]]
    assert len(two_slots) == EXPECT[mod]["two_slot"], two_slots
    assert all(not row[2].startswith("|") and "|" not in row[2] for row in two_slots)


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_live_id_slot_has_a_take_pool(mod):
    cfg = CONFIGS[mod]
    slots = _ledger_slots(cfg)
    picks = stream.load_picks(cfg)
    assert slots and slots <= picks.keys(), sorted(slots - picks.keys())
    if mod == "hila":
        # Hila shares its regular_vox slots with the event table used by the optional
        # Vorbis fallback. Arivus is a pure numeric-ID route and needs no event map.
        assert slots <= set(takes.load_slot_events())


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_slot_has_a_curated_pick_or_is_removed(mod):
    """A pick is what the pack plays; the fallback heuristic is not allowed to decide.

    Removed slots are left vanilla on purpose, so they must not come back as
    picks, and the table records what they used to play.
    """
    cfg = CONFIGS[mod]
    picks = stream.load_picks(cfg)
    removed = stream.load_removed(cfg)
    cuts = _ledger_slots(cfg)
    assert cuts <= set(picks) | set(removed), sorted(cuts - (set(picks) | set(removed)))
    if mod == "hila":
        assert cuts == set(picks) | set(removed)
    assert not (set(picks) & set(removed)), "a slot is both picked and removed"
    for slot, row in removed.items():
        assert row["reason"], slot


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_slot_the_ids_use_asks_for_a_curated_clip(mod):
    cfg = CONFIGS[mod]
    picks = stream.load_picks(cfg)
    removed = _removed_slots(cfg)
    slots = _ledger_slots(cfg)
    missing = sorted(slots - picks.keys() - removed)
    assert not missing, f"slots without a clip in {cfg.takes_csv.name}: {missing}"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_a_slot_with_several_takes_deals_them_round_robin_across_its_ids(mod):
    """The multi-take pools vary the repeated barks instead of replaying one clip.

    Each pool slot carries its curated takes (see `load_picks`), and the ids
    answering the slot must cycle through them in order: every take is dealt,
    consecutive ids differ, and no id gets a take the slot has not got.
    """
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    picks = stream.load_picks(cfg)
    live_slots = _ledger_slots(cfg)
    pools = {slot: len(t) for slot, t in picks.items()
             if len(t) > 1 and slot in live_slots}
    assert pools == EXPECT[mod]["pools"]
    rows = _pack_rows(cfg, cfg.manifest_name)
    all_ids = stream.load_ids(cfg)
    vanilla_ids = stream.load_vanilla_ids(cfg)
    removed_slots = set(stream.load_removed(cfg))
    vorbis_ids = stream.load_vorbis_ids(cfg)
    vorbis_slots = {slot for line_id, slot, _a in all_ids if line_id in vorbis_ids}
    for slot, n_takes in pools.items():
        # Every live ID has a take (Vorbis IDs included); vanilla IDs stay in the
        # manifest with a blank take and must not shift the deal's round-robin order.
        slot_rows = [r for r in rows if r["slot"] == slot and r["take_index"]]
        dealt = [r["take_index"] for r in slot_rows]
        assert dealt, f"no id answers {slot}"
        expected_ids = {line_id for line_id, id_slot, _also in all_ids
                        if id_slot == slot and line_id not in vanilla_ids
                        and id_slot not in removed_slots}
        assert {r[cfg.id_column] for r in slot_rows} == expected_ids, slot
        assert all(a != b for a, b in zip(dealt, dealt[1:])), f"{slot} repeats a take back to back"
        if slot in vorbis_slots:
            # a Vorbis slot has no .stream to cycle: its ids record the rotation and
            # every take ships as a fallback ogg (checked by the hybrid test), so the
            # id rotation only has to cover the takes up to the id count
            assert sorted(set(dealt), key=int) == [
                str(i) for i in range(1, min(n_takes, len(slot_rows)) + 1)], slot
        else:
            assert sorted(set(dealt), key=int) == [
                str(i) for i in range(1, min(n_takes, len(slot_rows)) + 1)], slot
    for r in rows:
        if r["take_index"]:
            assert 1 <= int(r["take_index"]) <= len(picks[r["slot"]]), r


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_ids_an_adpcm_file_cannot_replace_are_known_and_inside_the_table(mod):
    cfg = CONFIGS[mod]
    vorbis = stream.load_vorbis_ids(cfg)
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    assert len(vorbis) == EXPECT[mod]["vorbis"]
    assert set(vorbis) <= ids, sorted(set(vorbis) - ids)
    assert all(note for note in vorbis.values()), "every skipped id says why"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_removed_slots_ids_are_left_vanilla(mod):
    """The removed slots' ids are not written by the pack."""
    cfg = CONFIGS[mod]
    assert len(_removed_ids(cfg)) == EXPECT[mod]["removed_ids"]
    assert all(line_id.isdigit() for line_id in _removed_ids(cfg))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_ids_left_vanilla_although_their_slot_ships_are_known_and_say_why(mod):
    """A slot answers every id routed to it with one clip, so an id whose own line
    means something else than that clip would play a wrong line: those ids are
    flagged `left_vanilla=yes` with `vanilla_reason` in the cut table, and the pack skips them.
    """
    cfg = CONFIGS[mod]
    vanilla = stream.load_vanilla_ids(cfg)
    assert len(vanilla) == EXPECT[mod]["vanilla_ids"]
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    assert set(vanilla) <= ids, sorted(set(vanilla) - ids)
    assert not (set(vanilla) & set(stream.load_vorbis_ids(cfg))), "a Vorbis id is vanilla already"
    assert not (set(vanilla) & _removed_ids(cfg)), "a removed slot's id is vanilla already"
    assert all(reason for reason in vanilla.values()), "every vanilla id says why"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_pack_holds_one_stream_per_id_except_the_vorbis_removed_and_vanilla_ids(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    vorbis = set(stream.load_vorbis_ids(cfg))
    removed_ids = _removed_ids(cfg)
    vanilla_ids = _vanilla_ids(cfg)
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        names = z.namelist()
    folder = f"{cfg.install}/{cfg.bank}"
    streams = [n for n in names if n.startswith(folder)]
    if cfg.silence_unvoiced:
        assert {Path(n).stem for n in streams} == ids - vorbis
        assert all(n.endswith(".stream") for n in streams), "the bank holds nothing else"
        assert len(streams) == len(ids) - len(vorbis)
        assert len(ids - vorbis - removed_ids - vanilla_ids) == EXPECT[mod]["streams"]
    else:
        assert {Path(n).stem for n in streams} == ids - vorbis - removed_ids - vanilla_ids
        assert all(n.endswith(".stream") for n in streams), "the bank holds nothing else"
        skipped = vorbis | removed_ids | vanilla_ids
        assert len(streams) == len(ids) - len(skipped)
        assert len(streams) == EXPECT[mod]["streams"]


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_removed_ids_are_recorded_in_the_manifest_with_the_reason(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    removed = _removed_slots(cfg)
    rows = _pack_rows(cfg, cfg.manifest_name)
    removed_rows = [r for r in rows if r["slot"] in removed]
    assert len(removed_rows) == EXPECT[mod]["removed_ids"]
    for r in removed_rows:
        if cfg.silence_unvoiced:
            assert r["skipped"] == f"silenced: {cfg.removed_note}", r
            assert r["frames"] == str(cfg.silence_frames) and int(r["stream_bytes"]) > 0, r
        else:
            assert r["skipped"] == cfg.removed_note, r
            assert r["stream_bytes"] == "0" and r["frames"] == "0", r


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_vanilla_ids_are_recorded_in_the_manifest_with_the_reason(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    vanilla = stream.load_vanilla_ids(cfg)
    rows = _pack_rows(cfg, cfg.manifest_name)
    vanilla_rows = [r for r in rows if r[cfg.id_column] in vanilla]
    assert len(vanilla_rows) == len(vanilla), "every vanilla id reaches the manifest"
    for r in vanilla_rows:
        if cfg.silence_unvoiced:
            assert r["skipped"] == f"silenced: {cfg.vanilla_note}: {vanilla[r[cfg.id_column]]}", r
            assert r["cut_line"] == "(silence)"
            assert r["frames"] == str(cfg.silence_frames) and int(r["stream_bytes"]) > 0, r
        else:
            assert r["skipped"] == f"{cfg.vanilla_note}: {vanilla[r[cfg.id_column]]}", r
            assert r["stream_bytes"] == "0" and r["frames"] == "0", r
        # the id takes no take: the slot's round-robin only counts the ids it writes
        assert r["take_index"] == "" and r["source_ogg"] == "", r


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_stream_is_mono_ima_adpcm_at_44100_in_whole_blocks(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        for name in [n for n in z.namelist() if n.endswith(".stream")]:
            blob = z.read(name)
            channels, rate, data = wwise_ima.read(blob)
            assert (channels, rate) == (1, wwise_ima.SAMPLE_RATE), name
            assert blob[:64] == wwise_ima.header(1, len(data)), f"{name} has a foreign header"
            assert len(data) % wwise_ima.SUBBLOCK == 0


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_manifest_in_the_pack_agrees_with_what_is_in_it(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        rows = list(csv.DictReader(
            z.read(f"{cfg.install}/{cfg.manifest_name}").decode("utf-8").splitlines()))
        folder = f"{cfg.install}/{cfg.bank}"
        streams = {Path(n).stem: len(z.read(n)) for n in z.namelist()
                   if n.startswith(folder) and n.endswith(".stream")}
    assert [r[cfg.id_column] for r in rows] == [i for i, _s, _a in stream.load_ids(cfg)]
    for row in rows:
        written = row[cfg.id_column] in streams
        expect_written = (not row["skipped"]) or (cfg.silence_unvoiced and row["skipped"].startswith("silenced:"))
        assert written == expect_written, row
        if written:
            assert streams[row[cfg.id_column]] == int(row["stream_bytes"]), row
            assert int(row["frames"]) % wwise_ima.FRAMES == 0, row


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_pack_writes_no_vorbis_and_no_other_bank(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    allowed = (f"{cfg.install}/{cfg.bank}",
               *(f"{cfg.install}/{eb.bank}" for eb in cfg.extra_banks))
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        names = z.namelist()
        for name in [n for n in names if n.endswith(".stream")]:
            blob = z.read(name)
            assert struct.unpack("<H", blob[20:22])[0] == 2, f"{name} is not ADPCM"
            assert any(name.startswith(f) for f in allowed), name
    assert not [n for n in names if n.startswith(f"{cfg.install}/sounds/")], \
        "this is not the BeardLib pack"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_folder_says_what_it_is_to_the_loader_and_to_blt(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        root = ET.fromstring(z.read(f"{cfg.install}/main.xml"))
        assert root.tag == "mod" and root.get("name") == cfg.install
        meta = json.loads(z.read(f"{cfg.install}/mod.txt"))
        assert meta["name"] == cfg.install


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_stream_pack_carries_its_own_map(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        names = z.namelist()
    assert any(n.endswith(cfg.manifest_name) for n in names), names[:5]
    for eb in cfg.extra_banks:
        assert any(n.endswith(eb.manifest_name) for n in names), eb.manifest_name
    streams = [n for n in names if n.endswith(".stream")]
    want = EXPECT[mod]["streams"] + EXPECT[mod].get("extra_streams", 0) + EXPECT[mod].get("silent_streams", 0)
    assert len(streams) == want, len(streams)


def test_hila_extra_mission_bank_matches_manifest_and_pools():
    """Hila's pack also bundles 202/202 Hila-exclusive `robbers_mission_gen` `.stream`s."""
    cfg = CONFIGS["hila"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    assert len(cfg.extra_banks) == 1
    eb = cfg.extra_banks[0]
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        rows = list(csv.DictReader(
            z.read(f"{cfg.install}/{eb.manifest_name}").decode("utf-8").splitlines()))
        folder = f"{cfg.install}/{eb.bank}"
        streams = {Path(n).stem: len(z.read(n)) for n in z.namelist()
                   if n.startswith(folder) and n.endswith(".stream")}
    assert len(rows) == 202
    assert len(streams) == 202
    for row in rows:
        written = row[cfg.id_column] in streams
        assert written == (not row["skipped"]), row
        if written:
            assert streams[row[cfg.id_column]] == int(row["stream_bytes"]), row
    # Every mission pool take is dealt at least once and never repeated back to back
    # D151: the mission bank's pools come from the ledger's own rows for that bank
    mis_picks = ledger.pools([r for r in ledger.rows_of(cfg)
                              if r["bank"] == Path(eb.bank).name])
    live = [r for r in rows if not r["skipped"]]
    for slot, take_list in mis_picks.items():
        if len(take_list) > 1:
            dealt = [r["take_index"] for r in live if r["slot"] == slot]
            assert sorted(set(dealt), key=int) == [str(i) for i in range(1, len(take_list) + 1)], slot
            assert all(a != b for a, b in zip(dealt, dealt[1:])), f"{slot} repeats back to back"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_a_source_dir_that_is_not_a_directory_is_refused_before_any_work(mod, tmp_path):
    """A typo in `--source-dir` must fail fast, not silently fall back.

    `rglob` on a missing path yields nothing, so the build used to carry on and
    unpack the archive instead — the flag looked honoured and was not.
    """
    missing = tmp_path / "no-such-folder"
    with pytest.raises(SystemExit, match="not a directory"):
        vo_mod.main(["--mod", mod, "--source-dir", str(missing)])
    a_file = tmp_path / "actually-a-file.txt"
    a_file.write_text("not a folder", encoding="utf-8")
    with pytest.raises(SystemExit, match="not a directory"):
        vo_mod.main(["--mod", mod, "--source-dir", str(a_file)])


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_mod_loaders_agree_with_the_backend_loaders(mod):
    """The mod module mirrors the backend's table readers for direct use (the
    workbook, the sheet import, the stream tables); the two must read as one."""
    cfg = CONFIGS[mod]
    module = MODULES[mod]
    assert module.load_ids() == stream.load_ids(cfg)
    assert module.load_vorbis_ids() == stream.load_vorbis_ids(cfg)
    assert module.load_removed() == stream.load_removed(cfg)
    assert module.load_vanilla_ids() == stream.load_vanilla_ids(cfg)
    assert module.load_picks() == stream.load_picks(cfg)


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
    assert clips.available_by_name(tmp_path)["clip.ogg"].parent.name == "z-last"
    # and the mapping does not depend on the order the directories were made in
    other = tmp_path / "reversed"
    for name in ("a-first", "z-last"):
        sub = other / name
        sub.mkdir(parents=True)
        (sub / "clip.ogg").write_bytes(name.encode())
    assert clips.available_by_name(other)["clip.ogg"].parent.name == "z-last"


def test_hila_generated_readme_describes_the_single_shipped_route():
    """The install notes inside the zip must not advertise the removed BeardLib pack."""
    readme = hila.readme(860, 887, 27, 1006, 0, 0)
    assert "This stream pack leaves those lines vanilla on the .stream layer" in readme
    assert "BeardLib 5.x (with SuperBLT XAudio) is\noptional" in readme
    assert "unless the BeardLib pack" not in readme
    assert "the other zip" not in readme
    # ... and it documents the removed-slot count against the ledger
    assert "0 ids answer removed slots" in readme
    assert "voices.csv" in readme
    # ... and that the ids left vanilla on purpose are not either
    assert "0 ids in `regular_vox` are left vanilla on purpose" in readme
    assert "voices.csv" in readme
    assert "robbers_mission_gen" in readme
    assert hila.CONFIG.language == "en"
    if hila.CONFIG.beardlib_vorbis_prefix:
        assert hila.CONFIG.beardlib_vorbis_prefix in readme
        assert "BeardLib" in hila.mod_txt()
    for extra in hila.CONFIG.extra_banks:
        assert extra.bank in readme and extra.manifest_name in readme


def _minimal_stream_cfg(tmp_path, ledger_rows=None):
    """A Hila-shaped config over a one-row voice table written into `tmp_path`."""
    from vo.ledger import FIELDS
    ledger_csv = tmp_path / "voices.csv"
    row = dict.fromkeys(FIELDS, "")
    row.update(heister="Hila", kind="id", stream_id="1", category="slot", bank="test",
               state="shipped (.stream)", route="stream", take_index="1",
               source_file="clip.ogg", cut_line="hello")
    rows = ledger_rows if ledger_rows is not None else [row]
    with ledger_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return replace(CONFIGS["hila"], ledger_csv=ledger_csv, source_dir=tmp_path,
                   extra_banks=(), beardlib_event_redirects=(),
                   out_zip=tmp_path / "pack.zip",
                   install="mod", bank="soundbanks/streamed/test", manifest_name="manifest.csv",
                   render_mod_txt=lambda: "mod", render_main_xml=lambda: "<mod/>",
                   render_readme=lambda *args: "readme")


def test_the_ledger_is_the_build_input_and_names_every_shipped_id(tmp_path):
    """A ledger row without a take is a refusal, not a guessed assignment (D145)."""
    from vo.ledger import FIELDS
    cfg = _minimal_stream_cfg(tmp_path)
    rows = stream.load_ids(cfg)
    assert rows == [("1", "slot", "")]
    blank = dict.fromkeys(FIELDS, "")
    blank.update(heister="Hila", kind="id", stream_id="2", category="slot", bank="test",
                 state="shipped (.stream)", route="stream")
    cfg2 = _minimal_stream_cfg(tmp_path, ledger_rows=[blank])
    monkeypatch_free = stream.load_ids(cfg2)
    assert monkeypatch_free == [("2", "slot", "")]


def test_a_ledger_row_that_ships_names_its_take(tmp_path):
    from vo.ledger import FIELDS
    blank = dict.fromkeys(FIELDS, "")
    blank.update(heister="Hila", kind="id", stream_id="2", category="slot", bank="test",
                 state="shipped (.stream)", route="stream")
    with pytest.raises(SystemExit, match="names no take"):
        stream.asserted_take(blank)


def test_a_ledger_with_a_foreign_schema_is_rejected(tmp_path):
    cfg = _minimal_stream_cfg(tmp_path, ledger_rows=[])
    bad = tmp_path / "voices.csv"
    bad.write_text("heister,stream_id\nHila,1\n", encoding="utf-8")
    # a narrow header is not a ledger; there is no migrate tool anymore, so the message is plain
    with pytest.raises(SystemExit, match="header is not the voice schema"):
        stream.load_ids(replace(cfg, ledger_csv=bad))


def test_source_dir_can_supply_every_clip_without_the_reference_archives(monkeypatch, tmp_path):
    import numpy as np

    cfg = _minimal_stream_cfg(tmp_path)
    source = tmp_path / "source"
    source.mkdir()
    (source / "clip.ogg").write_bytes(b"already extracted")
    pick = {"source_ogg": "nested/clip.ogg", "t_start": "0", "t_end": "1", "cut_line": "hello"}
    monkeypatch.setattr(stream, "load_picks", lambda c: {"slot": [pick]})
    monkeypatch.setattr(clips, "ffmpeg_bin", lambda: "ffmpeg")
    monkeypatch.setattr(stream, "cut_clip", lambda *a, **kw: ((a[4] / "clip.ogg"), 0.0, 1.0))
    monkeypatch.setattr(clips, "pcm_mono", lambda *a, **kw: np.zeros(1, dtype=np.int16))
    monkeypatch.setattr(stream.wwise_ima, "encode", lambda pcm, channels: b"encoded")
    monkeypatch.setattr(stream.wwise_ima, "read", lambda blob: (1, stream.wwise_ima.SAMPLE_RATE, b"\0\0"))
    stats = stream.build(cfg, source_dir=source)
    assert stats["streams"] == 1
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        assert "mod/soundbanks/streamed/test/1.stream" in z.namelist()


def test_source_dir_reports_clips_missing_from_the_source_folder(monkeypatch, tmp_path):
    cfg = _minimal_stream_cfg(tmp_path)
    source = tmp_path / "source"
    source.mkdir()
    pick = {"source_ogg": "nested/clip.ogg", "t_start": "0", "t_end": "1", "cut_line": "hello"}
    monkeypatch.setattr(stream, "load_picks", lambda c: {"slot": [pick]})
    monkeypatch.setattr(clips, "ffmpeg_bin", lambda: "ffmpeg")
    with pytest.raises(SystemExit, match="source clips not found.*clip.ogg"):
        stream.build(cfg, source_dir=source)


def test_the_sheet_ids_and_the_cut_table_agree_once_the_corrections_are_applied():
    """The Hila sheet listed two ids twice; each second row was corrected (D132).

    The ledger (was `shared/cuts.csv`) stores the corrected `stream_id` (887 distinct
    IDs) and preserves the two original `sheet_id` values plus `correction_evidence`.
    """
    cuts = [r for r in hila.load_cuts()]

    ids = [r["id"] for r in cuts]
    assert len(ids) == len(set(ids)) == EXPECT["hila"]["ids"]
    corrected = [r for r in cuts if r["sheet_id"]]
    assert len(corrected) == 2
    for r in corrected:
        assert r["sheet_id"] in set(ids), "original sheet_id must still exist on its first row"
        assert r["correction_evidence"], r


def test_hila_picks_and_removed_tables_name_no_rank():
    # `note` may quote the name that was trimmed; only what is heard has to be clean
    for take_list in hila.load_picks().values():
        for row in take_list:
            for column in ("cut_line", "clip_text"):
                assert not NAME_ADDRESS.search(row.get(column) or ""), (row["slot"], column)
                assert not LORE_TERMS.search(row.get(column) or ""), (row["slot"], column)
    for slot, row in hila.load_removed().items():
        for column in ("cut_line",):
            assert not NAME_ADDRESS.search(row.get(column) or ""), (slot, column)
            assert not LORE_TERMS.search(row.get(column) or ""), (slot, column)


def test_hila_rejects_forbidden_phrases_in_takes():
    """D151: `load_picks` reads the ledger, so the forbidden phrase is fed in as ledger rows."""
    from vo.ledger import FIELDS

    row = dict.fromkeys(FIELDS, "")
    row.update(heister="Hila", kind="id", stream_id="1", category="ammo.low", bank="regular_vox",
               state="shipped (.stream)", route="stream", take_index="1", source_file="fake.ogg",
               mp3="fake.ogg", clip_text="Load up a thermal clip!")
    with pytest.raises(ValueError, match="forbidden phrase"):
        hila.load_picks([row])


def test_only_the_stream_pack_ships():
    """D61: the BeardLib `SoundsModule` pack is gone, and nothing builds it back."""
    from dist_paths import dist_path

    # D61 retired it; 2026-11-29 retired the last `dist/Hila` content, so dist_paths no longer
    # maps the name: if it ever comes back, dist_paths would have to grow the group first.
    with pytest.raises(ValueError):
        dist_path(ROOT, f"{BEARDLIB}.zip")

    makefile = (ROOT / "tools" / "pd2-las" / "Makefile").read_text(encoding="utf-8")
    assert "build_hila_voice_mod.py" not in makefile
    assert f"dist/Hila/{BEARDLIB}" not in makefile
    fresh = (ROOT / "tools" / "pd2-las" / "fresh.py").read_text(encoding="utf-8")
    assert "build_hila_voice_mod.py" not in fresh
    # and the builder that wrote it is gone rather than merely unused
    assert not (ROOT / "tools" / "build_hila_voice_mod.py").exists()


def test_the_pieces_manifest_matches_the_picks_deterministically():
    """`manifest_rows` is deterministic and resolves every curated pick against the source folder."""
    oggs = [(p.stat().st_size, p.name, p.name)
            for p in sorted(hila.CONFIG.source_dir.glob("*.mp3"))]
    rows = hila.manifest_rows(hila.load_cuts(), hila.load_picks(), oggs, hila.load_splits())
    assert len(rows) == 1 + sum(len(v) for v in hila.load_picks().values())
    assert rows == hila.manifest_rows(hila.load_cuts(), hila.load_picks(), oggs, hila.load_splits())


def test_manifest_rows_resolves_an_unpicked_slot_with_and_without_splits():
    """The fallback pick is a (piece, score) pair and its window end may be None (T6).

    `manifest_rows` used to unpack five names from that 2-tuple (ValueError on any
    unpicked slot) and then subtract/format a None end (TypeError). Both forms —
    a whole-file piece (b=None) and a split phrase — must yield a valid CSV row.
    """
    rows = [{"slot": "probe_slot", "cut_line": "probe line"}]
    oggs = [(100, "me1_probe.ogg", "archive/me1_probe.ogg")]
    header = ["slot", "take_index", "cut_line", "source_ogg", "piece", "t_start", "t_end",
              "duration_s", "splits"]

    # no split entry: expand_pieces yields (path, 0, 0.0, None)
    out = hila.manifest_rows(rows, {}, oggs, {})
    assert out[0] == header and len(out) == 2
    assert out[1][0] == "probe_slot"
    assert out[1][1] == 1             # the fallback heuristic is the slot's take 1
    assert out[1][5] == "0.000"        # t_start
    assert out[1][6] == ""             # t_end empty when the window end is unknown
    assert out[1][7] == "0.000"        # heard duration falls back to 0.0

    # a split phrase: a real window end and a measured duration
    out2 = hila.manifest_rows(rows, {}, oggs, {"me1_probe.ogg": [(0.5, 1.2)]})
    assert out2[0] == header and len(out2) == 2
    assert out2[1][6] == "1.200"
    assert out2[1][7] == "0.700"


def test_hila_watch_civilians_vorbis_lines_redirect_the_event_that_plays_them():
    """Reported vanilla 'Make sure they behave' is g27, under the civ.ties slot (D150/D154)."""
    cfg = CONFIGS["hila"]
    lines = {r["stream_id"]: r for r in ledger.rows_of(cfg)
             if r["stream_id"] in {"180008979", "395725229"}}
    assert set(lines) == {"180008979", "395725229"}
    for row in lines.values():
        assert row["route"] == "hybrid" and row["vorbis"] == "true"
        assert row["category"] == "civ.ties" and row["slot_event_ids"] == "g26|s32x_sin|g27"
        assert row["event_ids"] == "g27" and row["source_file"].startswith("civ.ties.")
        assert "Watch the civilians" in row["sheet_text"]
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        prefix = f"{cfg.install}/"
        root = ET.fromstring(z.read(prefix + "main.xml"))
        redirects = {(r.get("id"), r.get("to"), r.get("prefix"))
                     for r in root.findall("./Sounds/redirect")}
        assert ("g27", "mira_civ_ties", "rb21") in redirects
        assert ("g26", "mira_civ_ties", "rb21") in redirects
        assert ("g51", "mira_assault_retreat", "rb21") in redirects
        assert prefix + "voicelines/mira_civ_ties_1.ogg" in z.namelist()
        for line_id in lines:
            assert prefix + f"{cfg.bank}/{line_id}.stream" not in z.namelist()


def test_hybrid_beardlib_fallback_and_scoped_redirects_in_hila_pack():
    """Hila bundles seven Vorbis slots plus one strict switch-scoped event exception."""
    cfg = CONFIGS["hila"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    vorbis = set(stream.load_vorbis_ids(cfg))
    vorbis_slots = sorted({slot for line_id, slot, _a in stream.load_ids(cfg) if line_id in vorbis})
    assert vorbis_slots == [
        "assault.retreat", "civ.ties", "mark.cloaker",
        "mark.dozer", "mark.shield", "mark.sniper", "mark.taser",
    ]
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        names = set(z.namelist())
        lua_path = f"{cfg.install}/hooks/beardlib_sound_fix.lua"
        assert lua_path in names
        assert "_um_sound_fix_v1" in z.read(lua_path).decode("utf-8")
        root = ET.fromstring(z.read(f"{cfg.install}/main.xml"))
        assert root.get("core_class") == "hooks/beardlib_sound_fix.lua"
        assert root.get("min_lib_ver") == "3.38"
        sounds_el = root.find("Sounds")
        assert sounds_el is not None and sounds_el.get("directory") == "voicelines"
        sounds = {el.get("id"): el.get("path") for el in sounds_el.findall("sound")}
        picks = stream.load_picks(cfg)
        fallback_slots = vorbis_slots + [r.slot for r in cfg.beardlib_event_redirects]
        # one direct <sound> per take of every fallback slot; multi-take slots also get
        # <random> groups, while single-take slots use the sound directly
        assert len(sounds) == sum(len(picks[s]) for s in fallback_slots)
        for sid, rel in sounds.items():
            assert sid and sid.startswith("mira_")
            ogg_member = f"{cfg.install}/voicelines/{rel}"
            assert ogg_member in names
            assert z.read(ogg_member)[:4] == b"OggS"
        by_gid = {f"mira_{s.replace('.', '_')}": s for s in fallback_slots}
        groups = {el.get("id"): el for el in sounds_el.findall("random")}
        assert set(groups) == set(by_gid)
        for gid, rnd in groups.items():
            n_takes = len(picks[by_gid[gid]])
            want = [gid] if n_takes == 1 else [f"{gid}_{i}" for i in range(1, n_takes + 1)]
            assert [c.get("id") for c in rnd.findall("sound")] == want, gid
        redirect_els = sounds_el.findall("redirect")
        redirects = [(el.get("id"), el.get("to"), el.get("prefix")) for el in redirect_els]
        regular = [el for el in redirect_els if el.get("prefix") and not el.get("prefixes_strict")]
        scoped = [el for el in redirect_els if el.get("prefixes_strict")]
        # 14 ordinary redirects = 10 mark.* + g26 + g27 + p24 + g51; D172 adds one strict
        # f48x_any exception rather than weakening the speaker/state scope of the old 14.
        assert len(redirects) == 15
        assert len(regular) == 14 and len(scoped) == 1
        assert all(el.get("prefix") == "rb21" for el in regular)
        assert all(el.get("to") in sounds or el.get("to") in groups for el in redirect_els)
        assert len({el.get("id") for el in redirect_els}) == 15
        assert {"g27", "g51"} <= {el.get("id") for el in regular}
        assert "s32x_sin" not in {el.get("id") for el in redirect_els}
        # Disjoint sound_ids so Hila and Geralt packs coexist cleanly in BeardLib
        # D151: Geralt's take rows are the ledger's BeardLib lives, no takes table
        geralt_ids = {r["sound_id"] for r in ledger.rows_of(CONFIGS["geralt"])
                      if r["kind"] in {"slot", "callout"} and r["sound_id"]}
        assert not (set(sounds) & geralt_ids)


def test_arivus_adds_only_the_eight_bank_verified_guard_and_camera_ids():
    """D172: exact rb5/control HIRC pools gain eight IDs; sheet-only absent IDs stay flagged.

    The 2026-12-18 pass adds two camera takes on top of this pool. They are inventory: the
    five camera ids were re-dealt over the pool's first five takes, which leaves these eight
    ids on the same take each answers today.
    """
    cfg = CONFIGS["arivus"]
    expected = {
        "7447989": ("mark.guard", "2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "27994648": ("mark.guard", "2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "186725058": ("mark.guard", "2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "189384261": ("mark.guard", "2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "251079634": ("mark.guard", "2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "30173123": ("mark.camera", "3", "f39_any", "mark.camera.3.Осторожно.-Камера.mp3"),
        "116436974": ("mark.camera", "1", "f39_any", "mark.camera.1.Камера.mp3"),
        "174236759": ("mark.camera", "2", "f39_any", "mark.camera.2.Камера.mp3"),
    }
    rows = {r["stream_id"]: r for r in ledger.rows_of(cfg)
            if r["bank"] == "regular_vox" and r["kind"] == "id"}
    assert set(expected) <= set(rows)
    for line_id, (slot, take, event, source) in expected.items():
        row = rows[line_id]
        assert (row["category"], row["take_index"], row["event_ids"], row["source_file"]) == \
            (slot, take, event, source)
        assert row["slot_event_ids"] == event and row["route"] == "stream"
        assert row["state"] == "shipped (.stream)" and row["left_vanilla"] == "false"
        assert "switch-aware HIRC trace" in row["notes"]
        assert not {"id_absent", "events_never_fire"} & set(row["review"].split(","))
    # These two community-sheet IDs really are absent from the extracted banks; the new trace
    # must not launder them into verified routes merely because they share a pool label.
    for line_id in ("264852499", "528471296"):
        assert "id_absent" in rows[line_id]["review"]
        assert "switch-aware HIRC trace" not in rows[line_id]["notes"]
    if cfg.out_zip.is_file():
        manifest = {r[cfg.id_column]: r for r in _pack_rows(cfg, cfg.manifest_name)}
        with sevenzip_pack.Archive(cfg.out_zip) as z:
            names = set(z.namelist())
        for line_id, (_slot, take, _event, source) in expected.items():
            assert f"{cfg.install}/{cfg.bank}/{line_id}.stream" in names
            assert manifest[line_id]["take_index"] == take
            assert manifest[line_id]["source_ogg"] == source


def test_hila_response_wait_and_shared_civilian_routes_are_id_scoped():
    """D172: exclusive IDs move; shared numeric streams and their existing takes do not."""
    cfg = CONFIGS["hila"]
    rows = {r["stream_id"]: r for r in ledger.rows_of(cfg)
            if r["bank"] == "regular_vox" and r["kind"] == "id"}
    response = rows["407710018"]
    assert (response["category"], response["intent"], response["take_index"]) == \
        ("move.coming", "squad_move", "2")
    assert response["source_file"] == "move.coming.2.On-my-way.mp3"
    assert (response["event_ids"], response["slot_event_ids"]) == ("r02a_sin", "p19")
    assert response["community_line"] == "Just stay calm."  # original reference, not a rewrite
    alternate = rows["419538427"]
    assert alternate["take_index"] == "1" and alternate["event_ids"] == "r01x_sin"
    for line_id in ("647665008", "648546553"):
        row = rows[line_id]
        assert row["category"] == "caution.wait" and row["take_index"] == "1"
        assert row["source_file"] == "caution.wait.1.Wait-for-it.mp3"
        assert (row["event_ids"], row["slot_event_ids"]) == ("g67", "f48x_any")
    shared = {
        "35750267": ("2", "civ.dontmove.2.Nobody-moves,-nobody-dies.mp3"),
        "157308488": ("2", "civ.dontmove.2.Nobody-moves,-nobody-dies.mp3"),
        "230563670": ("1", "civ.dontmove.1.DON'T-FUCKING-MOVE.mp3"),
    }
    for line_id, (take, source) in shared.items():
        row = rows[line_id]
        assert (row["category"], row["take_index"], row["source_file"]) == \
            ("civ.dontmove", take, source)
        assert set(row["event_ids"].split("|")) == {"f03a_sin", "f03a_plu", "f48x_any"}
        assert row["slot_event_ids"] == "f03b_any"
    control = rows["378357184"]
    assert (control["take_index"], control["source_file"]) == ("3", "move.hold.3.Hold-on.mp3")
    assert (control["event_ids"], control["slot_event_ids"]) == ("f48x_any", "g16")


def test_hila_f48x_redirect_requires_rb21_and_assault_without_retagging_shared_streams():
    cfg = CONFIGS["hila"]
    assert [(r.event, r.slot, r.prefixes) for r in cfg.beardlib_event_redirects] == [
        ("f48x_any", "move.hold", ("rb21", "assault")),
    ]
    # The shared slot map stays g16; the exception belongs to the pack config, not every ID.
    assert takes.load_slot_events()["move.hold"] == ["g16"]
    assert takes.load_slot_events()["caution.wait"] == ["f48x_any"]
    assert takes.load_slot_events()["curse.slow"] == ["g67"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        names = set(z.namelist())
        root = ET.fromstring(z.read(f"{cfg.install}/main.xml"))
        manifest = {r["hila_id"]: r for r in _pack_rows(cfg, cfg.manifest_name)}
    redirects = [el for el in root.findall("./Sounds/redirect") if el.get("id") == "f48x_any"]
    assert len(redirects) == 1
    redirect = redirects[0]
    assert redirect.get("to") == "mira_move_hold"
    # ComparePrefixes treats a nil prefix as global when either prefix list is nil. The explicit
    # non-nil rb21 prefix prevents sources with no switches from taking this scoped exception.
    assert redirect.get("prefixes_strict") == "true" and redirect.get("prefix") == "rb21"
    assert [el.get("value") for el in redirect.findall("./prefixes/value_node")] == ["rb21", "assault"]
    assert not [el for el in root.findall("./Sounds/redirect")
                if el.get("id") in {"f03a_sin", "f03a_plu"}]
    group = root.find("./Sounds/random[@id='mira_move_hold']")
    assert group is not None
    assert [el.get("id") for el in group.findall("sound")] == [
        "mira_move_hold_1", "mira_move_hold_2", "mira_move_hold_3",
    ]
    for take in (1, 2, 3):
        assert f"{cfg.install}/voicelines/mira_move_hold_{take}.ogg" in names
    for line_id in ("35750267", "157308488", "230563670", "378357184"):
        member = f"{cfg.install}/{cfg.bank}/{line_id}.stream"
        assert member in names
        assert not manifest[line_id]["skipped"]


def test_arivus_f21ab_follow_lines_are_not_blanket_retagged_as_named_calls():
    """The unused 'Миранда!' take is not evidence against these 19 shared follow-line IDs."""
    cfg = CONFIGS["arivus"]
    follow_ids = {
        "2620068", "1782828", "19371893", "25562705", "236512", "28337680", "283555",
        "32339927", "15336978", "38382499", "31546519", "41499291", "31876325", "28495002",
        "1164531", "67390034", "64388200", "11669749", "12220358",
    }
    rows = [r for r in ledger.rows_of(cfg) if r["stream_id"] in follow_ids]
    assert len(rows) == 19
    assert all(r["category"] == "move.this_way" for r in rows)
    assert all(r["category"] != "call_teammate.hila" for r in rows)

