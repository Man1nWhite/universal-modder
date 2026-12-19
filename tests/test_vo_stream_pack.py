"""The keying contract of the id-keyed `.stream` VO packs: voice-line id -> game file.

A `.stream` pack replaces lines by the numeric id the game streams, so its whole
contract is "one file per id, named after the id, in the heister's bank" plus the
ids it must *not* write (the ones the vanilla bank streams as Wwise Vorbis, and
the left-vanilla ids). These tests read the tracked CSVs and, when `dist/` is
present, the built `.7z`.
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

EXPECT = {
    "hila": {
        "ids": 887,
        "two_slot": 0,
        "vorbis": 76,
        "removed_ids": 0,
        "vanilla_ids": 0,
        "streams": 811,
        "extra_streams": 205,
        "pools": {
            "Camera.": 2, "Captain.": 2, "Careful.": 3, "Clean work.": 3,
            "Cloaker down.": 2, "Cloaker.": 5, "Computer jammed.": 2, "Copy that.": 3,
            "Damn it.": 2, "Do not move.": 2, "Down.": 2, "Down. Now.": 5, "Dozer down.": 4,
            "Faster.": 4, "Flashbang!": 2, "Get ready.": 2, "Go.": 6, "Grenade.": 4,
            "Hang tight.": 4, "Hey, you.": 2, "Hoxton.": 3, "I am hit.": 2,
            "I can take on the whole squad.": 2, "I have you.": 4, "Left.": 2,
            "Low ammo.": 2, "Medic down.": 3, "Medic.": 2, "Need a medic bag.": 2,
            "Nothing here. All clear.": 2, "On me.": 2, "On my way.": 5, "On your feet.": 3,
            "Over there.": 2, "Right.": 2, "Rust.": 2, "Secured.": 2, "Shield down.": 2,
            "Shield.": 5, "Sniper down.": 2, "Sniper.": 5, "Something is wrong.": 2,
            "Stop.": 2, "Straight ahead.": 2, "Take out the armor": 7, "Talk.": 2,
            "Taser down.": 4, "Taser.": 5, "Thank you.": 3, "There.": 4,
            "They are pulling back.": 5, "This is it.": 3, "Tie them.": 3, "Up.": 3,
            "We can cut through": 3, "Wrong way.": 3,
        },
    },
    "arivus": {
        "ids": 1566,
        "two_slot": 0,
        "vorbis": 0,
        "removed_ids": 0,
        "vanilla_ids": 342,
        "streams": 1224,
        "extra_streams": 470,
        "silent_streams": 476,
        "pools": {
            "All clear.": 4, "Ammo here.": 3, "Camera.": 2, "Camera. Careful.": 5,
            "Cloaker down.": 8, "Cloaker!": 3, "Cops incoming.": 2, "Copy that.": 11,
            "Damn it.": 2, "Don't move.": 4, "Down!": 2, "Dozer down.": 6, "Dozer!": 5,
            "Drill jammed.": 2, "Drop the weapon!": 2, "Drop your weapon!": 2, "Faster!": 2,
            "Found it.": 3, "Geralt!": 4, "Get down!": 11, "Get up!": 2, "Guard.": 2,
            "Hands up!": 4, "Help me with these cuffs!": 4, "Hey!": 2, "I need help!": 2,
            "Inside!": 2, "It's here.": 2, "Left!": 2, "Medic bag here.": 2, "Medic down.": 4,
            "Medic!": 4, "Move!": 2, "Need ammo!": 2, "Needs fixing!": 2, "Nicely done!": 3,
            "On your knees!": 3, "Right!": 2, "Run!": 3, "Shield down.": 8, "Shield!": 3,
            "Sniper down.": 4, "Sniper!": 2, "Stay with me.": 2, "Straight ahead!": 2,
            "Surrender!": 2, "Talk. Now.": 2, "Taser down.": 7, "Taser!": 4, "Thank you.": 3,
            "They are pulling back.": 2, "They're coming!": 2, "This way.": 2, "Tie them.": 2,
            "Turret!": 4, "Up!": 2, "Watch out.": 4, "Watch the civilians.": 2,
        },
    },
}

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
                            and ledger.route_of(r) == "stream"})
        assert id_sets[0] and id_sets[1]
        assert not id_sets[0] & id_sets[1], (bank, id_sets[0] & id_sets[1])


def _removed_pools(cfg):
    return set(stream.load_removed(cfg))


def _ledger_pools(cfg):
    """The non-vanilla pool keys answered by numeric IDs in the primary bank."""
    vanilla = set(stream.load_vanilla_ids(cfg))
    return {pk for line_id, pk, _a in stream.load_ids(cfg)
            if pk and line_id not in vanilla}


def _removed_ids(cfg):
    return set()


def _vanilla_ids(cfg):
    return set(stream.load_vanilla_ids(cfg))


def _pack_rows(cfg, name):
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        return list(csv.DictReader(
            z.read(f"{cfg.install}/{name}").decode("utf-8").splitlines()))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_voice_line_id_is_numeric_and_answers_one_pool(mod):
    cfg = CONFIGS[mod]
    ids = stream.load_ids(cfg)
    assert len(ids) == EXPECT[mod]["ids"]
    assert all(line_id.isdigit() for line_id, _pk, _also in ids)
    assert len({line_id for line_id, _s, _a in ids}) == len(ids), "an id appears twice"
    two_slots = [row for row in ids if row[2]]
    assert len(two_slots) == EXPECT[mod]["two_slot"], two_slots


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_live_id_pool_has_a_take_pool(mod):
    cfg = CONFIGS[mod]
    pool_keys = _ledger_pools(cfg)
    picks = stream.load_picks(cfg)
    assert pool_keys and pool_keys <= picks.keys(), sorted(pool_keys - picks.keys())
    if mod == "hila":
        assert pool_keys <= set(takes.load_pool_events())


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_pool_has_a_curated_pick_or_is_removed(mod):
    cfg = CONFIGS[mod]
    picks = stream.load_picks(cfg)
    removed = stream.load_removed(cfg)
    cuts = _ledger_pools(cfg)
    assert cuts <= set(picks) | set(removed), sorted(cuts - (set(picks) | set(removed)))
    if mod == "hila":
        assert cuts == set(picks) | set(removed)
    assert not (set(picks) & set(removed))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_pool_the_ids_use_asks_for_a_curated_clip(mod):
    cfg = CONFIGS[mod]
    picks = stream.load_picks(cfg)
    removed = _removed_pools(cfg)
    pool_keys = _ledger_pools(cfg)
    missing = sorted(pool_keys - picks.keys() - removed)
    assert not missing, f"pools without a clip in {cfg.takes_csv.name}: {missing}"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_a_pool_with_several_takes_deals_them_round_robin_across_its_ids(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    picks = stream.load_picks(cfg)
    live_pools = _ledger_pools(cfg)
    pools = {pk: len(t) for pk, t in picks.items()
             if len(t) > 1 and pk in live_pools}
    assert pools == EXPECT[mod]["pools"]
    rows = _pack_rows(cfg, cfg.manifest_name)
    manifest_by_id = {r[cfg.id_column]: r for r in rows}
    all_ids = stream.load_ids(cfg)
    vanilla_ids = stream.load_vanilla_ids(cfg)
    removed_pools = set(stream.load_removed(cfg))
    vorbis_ids = stream.load_vorbis_ids(cfg)
    vorbis_pools = {pk for line_id, pk, _a in all_ids if line_id in vorbis_ids}
    pool_of_id = {line_id: pk for line_id, pk, _a in all_ids}
    for pk, n_takes in pools.items():
        expected_ids = {line_id for line_id, id_pk, _also in all_ids
                        if id_pk == pk and line_id not in vanilla_ids
                        and id_pk not in removed_pools}
        pool_rows = [r for r in rows if r[cfg.id_column] in expected_ids and r["take_index"]]
        dealt = [r["take_index"] for r in pool_rows]
        assert dealt, f"no id answers {pk}"
        assert {r[cfg.id_column] for r in pool_rows} == expected_ids, pk
        assert all(a != b for a, b in zip(dealt, dealt[1:])), f"{pk} repeats a take back to back"
        if pk in vorbis_pools:
            assert sorted(set(dealt), key=int) == [
                str(i) for i in range(1, min(n_takes, len(pool_rows)) + 1)], pk
        else:
            assert sorted(set(dealt), key=int) == [
                str(i) for i in range(1, min(n_takes, len(pool_rows)) + 1)], pk
    for r in rows:
        if r["take_index"]:
            pk = pool_of_id[r[cfg.id_column]]
            assert 1 <= int(r["take_index"]) <= len(picks[pk]), r
    assert len(manifest_by_id) == EXPECT[mod]["ids"]


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_ids_an_adpcm_file_cannot_replace_are_known_and_inside_the_table(mod):
    cfg = CONFIGS[mod]
    vorbis = stream.load_vorbis_ids(cfg)
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    assert len(vorbis) == EXPECT[mod]["vorbis"]
    assert set(vorbis) <= ids, sorted(set(vorbis) - ids)
    assert all(note == "vorbis id" for note in vorbis.values())


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_removed_pools_ids_are_left_vanilla(mod):
    cfg = CONFIGS[mod]
    assert len(_removed_ids(cfg)) == EXPECT[mod]["removed_ids"]
    assert all(line_id.isdigit() for line_id in _removed_ids(cfg))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_ids_left_vanilla_although_their_pool_ships_are_known(mod):
    cfg = CONFIGS[mod]
    vanilla = stream.load_vanilla_ids(cfg)
    assert len(vanilla) == EXPECT[mod]["vanilla_ids"]
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    assert set(vanilla) <= ids, sorted(set(vanilla) - ids)
    assert not (set(vanilla) & set(stream.load_vorbis_ids(cfg)))
    assert not (set(vanilla) & _removed_ids(cfg))
    assert all(reason == "no replacement take" for reason in vanilla.values())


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
        assert all(n.endswith(".stream") for n in streams)
        assert len(streams) == len(ids) - len(vorbis)
        assert len(ids - vorbis - removed_ids - vanilla_ids) == EXPECT[mod]["streams"]
    else:
        assert {Path(n).stem for n in streams} == ids - vorbis - removed_ids - vanilla_ids
        assert all(n.endswith(".stream") for n in streams)
        skipped = vorbis | removed_ids | vanilla_ids
        assert len(streams) == len(ids) - len(skipped)
        assert len(streams) == EXPECT[mod]["streams"]


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_removed_ids_are_recorded_in_the_manifest_with_the_reason(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    removed = _removed_pools(cfg)
    rows = _pack_rows(cfg, cfg.manifest_name)
    pool_of = {line_id: pk for line_id, pk, _a in stream.load_ids(cfg)}
    removed_rows = [r for r in rows if pool_of[r[cfg.id_column]] in removed]
    assert len(removed_rows) == EXPECT[mod]["removed_ids"]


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
            assert r["skipped"] == f"silenced: {cfg.vanilla_note}: no replacement take", r
            assert r["cut_line"] == "(silence)"
            assert r["frames"] == str(cfg.silence_frames) and int(r["stream_bytes"]) > 0, r
        else:
            assert r["skipped"] == f"{cfg.vanilla_note}: no replacement take", r
            assert r["stream_bytes"] == "0" and r["frames"] == "0", r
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
    sheet = ledger.sheet_events()
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        rows = list(csv.DictReader(
            z.read(f"{cfg.install}/{cfg.manifest_name}").decode("utf-8").splitlines()))
        folder = f"{cfg.install}/{cfg.bank}"
        streams = {Path(n).stem: len(z.read(n)) for n in z.namelist()
                   if n.startswith(folder) and n.endswith(".stream")}
    assert list(rows[0]) == [
        cfg.id_column, "event_ids", "intent_gloss", "take_index", "cut_line",
        "source_ogg", "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped",
    ]
    assert [r[cfg.id_column] for r in rows] == [i for i, _s, _a in stream.load_ids(cfg)]
    for row in rows:
        written = row[cfg.id_column] in streams
        expect_written = (not row["skipped"]) or (cfg.silence_unvoiced and row["skipped"].startswith("silenced:"))
        assert written == expect_written, row
        if written:
            assert streams[row[cfg.id_column]] == int(row["stream_bytes"]), row
            assert int(row["frames"]) % wwise_ima.FRAMES == 0, row
        for ev in row["event_ids"].split("|"):
            if ev and ev in sheet:
                assert sheet[ev] in row["intent_gloss"], row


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
    assert len(rows) == 205
    assert len(streams) == 205
    for row in rows:
        written = row[cfg.id_column] in streams
        assert written == (not row["skipped"]), row
        if written:
            assert streams[row[cfg.id_column]] == int(row["stream_bytes"]), row
    mis_rows = [r for r in ledger.rows_of(cfg) if r["bank"] == Path(eb.bank).name]
    mis_picks = ledger.pools(mis_rows)
    pool_of = {r["stream_id"]: ledger.pool_key(r) for r in mis_rows if r["kind"] == "id"}
    live = [r for r in rows if not r["skipped"]]
    for pk, take_list in mis_picks.items():
        if len(take_list) > 1:
            dealt = [r["take_index"] for r in live if pool_of[r[cfg.id_column]] == pk]
            assert sorted(set(dealt), key=int) == [str(i) for i in range(1, len(take_list) + 1)], pk
            assert all(a != b for a, b in zip(dealt, dealt[1:])), f"{pk} repeats back to back"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_a_source_dir_that_is_not_a_directory_is_refused_before_any_work(mod, tmp_path):
    missing = tmp_path / "no-such-folder"
    with pytest.raises(SystemExit, match="not a directory"):
        vo_mod.main(["--mod", mod, "--source-dir", str(missing)])
    a_file = tmp_path / "actually-a-file.txt"
    a_file.write_text("not a folder", encoding="utf-8")
    with pytest.raises(SystemExit, match="not a directory"):
        vo_mod.main(["--mod", mod, "--source-dir", str(a_file)])


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_mod_loaders_agree_with_the_backend_loaders(mod):
    cfg = CONFIGS[mod]
    module = MODULES[mod]
    assert module.load_ids() == stream.load_ids(cfg)
    assert module.load_vorbis_ids() == stream.load_vorbis_ids(cfg)
    assert module.load_removed() == stream.load_removed(cfg)
    assert module.load_vanilla_ids() == stream.load_vanilla_ids(cfg)
    assert module.load_picks() == stream.load_picks(cfg)


def test_the_source_dir_lookup_is_sorted_so_a_basename_collision_is_stable(tmp_path):
    for name in ("z-last", "a-first"):
        sub = tmp_path / name
        sub.mkdir()
        (sub / "clip.ogg").write_bytes(name.encode())
    assert clips.available_by_name(tmp_path)["clip.ogg"].parent.name == "z-last"
    other = tmp_path / "reversed"
    for name in ("a-first", "z-last"):
        sub = other / name
        sub.mkdir(parents=True)
        (sub / "clip.ogg").write_bytes(name.encode())
    assert clips.available_by_name(other)["clip.ogg"].parent.name == "z-last"


def test_hila_generated_readme_describes_the_single_shipped_route():
    readme = hila.readme(860, 887, 27, 1006, 0, 0)
    assert "This stream pack leaves those lines vanilla on the .stream layer" in readme
    assert "BeardLib 5.x (with SuperBLT XAudio) is\noptional" in readme
    assert "unless the BeardLib pack" not in readme
    assert "the other zip" not in readme
    assert "0 ids are left unwritten by removal rule" in readme
    assert "voices.csv" in readme
    assert "0 ids in `regular_vox` are left vanilla on purpose" in readme
    assert "robbers_mission_gen" in readme
    assert hila.CONFIG.language == "en"
    if hila.CONFIG.beardlib_vorbis_prefix:
        assert hila.CONFIG.beardlib_vorbis_prefix in readme
        assert "BeardLib" in hila.mod_txt()
    for extra in hila.CONFIG.extra_banks:
        assert extra.bank in readme and extra.manifest_name in readme


def _minimal_stream_cfg(tmp_path, ledger_rows=None):
    from vo.ledger import FIELDS
    ledger_csv = tmp_path / "voices.csv"
    row = dict.fromkeys(FIELDS, "")
    row.update(heister="Hila", kind="id", stream_id="1", event_ids="g18", bank="test",
               state="shipped (.stream)", take_index="1",
               source_file="clip.ogg")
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
    from vo.ledger import FIELDS
    cfg = _minimal_stream_cfg(tmp_path)
    rows = stream.load_ids(cfg)
    assert rows == [("1", "g18", "")]
    blank = dict.fromkeys(FIELDS, "")
    blank.update(heister="Hila", kind="id", stream_id="2", event_ids="g18", bank="test",
                 state="shipped (.stream)")
    cfg2 = _minimal_stream_cfg(tmp_path, ledger_rows=[blank])
    assert stream.load_ids(cfg2) == [("2", "g18", "")]


def test_a_ledger_row_that_ships_names_its_take(tmp_path):
    from vo.ledger import FIELDS
    blank = dict.fromkeys(FIELDS, "")
    blank.update(heister="Hila", kind="id", stream_id="2", event_ids="g18", bank="test",
                 state="shipped (.stream)")
    with pytest.raises(SystemExit, match="names no take"):
        stream.asserted_take(blank)


def test_a_ledger_with_a_foreign_schema_is_rejected(tmp_path):
    cfg = _minimal_stream_cfg(tmp_path, ledger_rows=[])
    bad = tmp_path / "voices.csv"
    bad.write_text("heister,stream_id\nHila,1\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="header is not the voice schema"):
        stream.load_ids(replace(cfg, ledger_csv=bad))


def test_source_dir_can_supply_every_clip_without_the_reference_archives(monkeypatch, tmp_path):
    import numpy as np

    cfg = _minimal_stream_cfg(tmp_path)
    source = tmp_path / "source"
    source.mkdir()
    (source / "clip.ogg").write_bytes(b"already extracted")
    pick = {"source_ogg": "nested/clip.ogg", "t_start": "0", "t_end": "1", "cut_line": "hello"}
    monkeypatch.setattr(stream, "load_picks", lambda c: {"g18": [pick]})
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
    monkeypatch.setattr(stream, "load_picks", lambda c: {"g18": [pick]})
    monkeypatch.setattr(clips, "ffmpeg_bin", lambda: "ffmpeg")
    with pytest.raises(SystemExit, match="source clips not found.*clip.ogg"):
        stream.build(cfg, source_dir=source)


def test_hila_picks_and_removed_tables_name_no_rank():
    for take_list in hila.load_picks().values():
        for row in take_list:
            for column in ("cut_line", "clip_text"):
                assert not NAME_ADDRESS.search(row.get(column) or ""), (row["pool_key"], column)
                assert not LORE_TERMS.search(row.get(column) or ""), (row["pool_key"], column)
    for pk, row in hila.load_removed().items():
        for column in ("cut_line",):
            assert not NAME_ADDRESS.search(row.get(column) or ""), (pk, column)
            assert not LORE_TERMS.search(row.get(column) or ""), (pk, column)


def test_hila_rejects_forbidden_phrases_in_takes():
    from vo.ledger import FIELDS

    row = dict.fromkeys(FIELDS, "")
    row.update(heister="Hila", kind="id", stream_id="1", event_ids="g81x_plu",
               bank="regular_vox", state="shipped (.stream)", take_index="1",
               source_file="fake.ogg", clip_text="Load up a thermal clip!")
    with pytest.raises(ValueError, match="forbidden phrase"):
        hila.load_picks([row])


def test_only_the_stream_pack_ships():
    from dist_paths import dist_path

    with pytest.raises(ValueError):
        dist_path(ROOT, f"{BEARDLIB}.zip")

    makefile = (ROOT / "tools" / "pd2-las" / "Makefile").read_text(encoding="utf-8")
    assert "build_hila_voice_mod.py" not in makefile
    assert f"dist/Hila/{BEARDLIB}" not in makefile
    fresh = (ROOT / "tools" / "pd2-las" / "fresh.py").read_text(encoding="utf-8")
    assert "build_hila_voice_mod.py" not in fresh
    assert not (ROOT / "tools" / "build_hila_voice_mod.py").exists()


def test_the_pieces_manifest_matches_the_picks_deterministically():
    oggs = [(p.stat().st_size, p.name, p.name)
            for p in sorted(hila.CONFIG.source_dir.glob("*.mp3"))]
    rows = hila.manifest_rows(hila.load_cuts(), hila.load_picks(), oggs, hila.load_splits())
    assert len(rows) == 1 + sum(len(v) for v in hila.load_picks().values())
    assert rows == hila.manifest_rows(hila.load_cuts(), hila.load_picks(), oggs, hila.load_splits())


def test_manifest_rows_resolves_an_unpicked_pool_with_and_without_splits():
    rows = [{"pool_key": "probe_pool", "cut_line": "probe line"}]
    oggs = [(100, "me1_probe.ogg", "archive/me1_probe.ogg")]
    header = ["pool_key", "take_index", "cut_line", "source_ogg", "piece", "t_start", "t_end",
              "duration_s", "splits"]

    out = hila.manifest_rows(rows, {}, oggs, {})
    assert out[0] == header and len(out) == 2
    assert out[1][0] == "probe_pool"
    assert out[1][1] == 1
    assert out[1][5] == "0.000"
    assert out[1][6] == ""
    assert out[1][7] == "0.000"

    out2 = hila.manifest_rows(rows, {}, oggs, {"me1_probe.ogg": [(0.5, 1.2)]})
    assert out2[0] == header and len(out2) == 2
    assert out2[1][6] == "1.200"
    assert out2[1][7] == "0.700"


def test_hila_watch_civilians_vorbis_lines_redirect_the_event_that_plays_them():
    cfg = CONFIGS["hila"]
    lines = {r["stream_id"]: r for r in ledger.rows_of(cfg)
             if r["stream_id"] in {"180008979", "395725229"}}
    assert set(lines) == {"180008979", "395725229"}
    for row in lines.values():
        assert ledger.route_of(row) == "hybrid" and row["vorbis"] == "true"
        assert row["group_id"] == "mira_civ_watch"
        assert row["event_ids"] == "g27" and row["source_file"].startswith("civ.watch.")
    with sevenzip_pack.Archive(cfg.out_zip) as z:
        prefix = f"{cfg.install}/"
        root = ET.fromstring(z.read(prefix + "main.xml"))
        redirects = {(r.get("id"), r.get("to"), r.get("prefix"))
                     for r in root.findall("./Sounds/redirect")}
        assert ("g27", "mira_civ_watch", "rb21") in redirects
        assert ("g26", "mira_civ_ties", "rb21") in redirects
        assert ("g51", "mira_assault_retreat", "rb21") not in redirects
        assert prefix + "voicelines/mira_civ_watch.ogg" in z.namelist()
        assert prefix + "voicelines/mira_civ_ties_1.ogg" in z.namelist()
        for line_id in lines:
            assert prefix + f"{cfg.bank}/{line_id}.stream" not in z.namelist()


def test_hybrid_beardlib_fallback_and_scoped_redirects_in_hila_pack():
    cfg = CONFIGS["hila"]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    vorbis = set(stream.load_vorbis_ids(cfg))
    vorbis_pools = sorted({pk for line_id, pk, _a in stream.load_ids(cfg) if line_id in vorbis})
    assert vorbis_pools == [
        "Camera.",
        "Cloaker.",
        "Cops incoming.",
        "Get ready.",
        "I can take on the whole squad.",
        "Low ammo.",
        "Shield.",
        "Sniper.",
        "Take out the armor",
        "Taser.",
        "Tie them.",
        "Watch the civilians.",
        "What's taking so long?",
    ]
    hybrid_groups = {
        r["group_id"]: ledger.pool_key(r)
        for r in ledger.rows_of(cfg)
        if ledger.route_of(r) == "hybrid" and r["group_id"]
    }
    assert set(hybrid_groups) == {
        "mira_ammo_low", "mira_anticipation", "mira_assault_incoming", "mira_assault_ready",
        "mira_civ_ties", "mira_civ_watch", "mira_mark_camera_stealth", "mira_mark_cloaker",
        "mira_mark_dozer", "mira_mark_shield", "mira_mark_sniper", "mira_mark_taser", "mira_taunt",
    }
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
        fallback_map = dict(hybrid_groups)
        for redir in cfg.beardlib_event_redirects:
            fallback_map[redir.group_id] = redir.target_events
        assert len(sounds) == sum(len(picks[sev]) for sev in fallback_map.values())
        for sid, rel in sounds.items():
            assert sid and sid.startswith("mira_")
            ogg_member = f"{cfg.install}/voicelines/{rel}"
            assert ogg_member in names
            assert z.read(ogg_member)[:4] == b"OggS"
        groups = {el.get("id"): el for el in sounds_el.findall("random")}
        assert set(groups) == {gid for gid, sev in fallback_map.items() if len(picks[sev]) > 1}
        for gid, rnd in groups.items():
            n_takes = len(picks[fallback_map[gid]])
            assert [c.get("id") for c in rnd.findall("sound")] == [
                f"{gid}_{i}" for i in range(1, n_takes + 1)
            ], gid
        redirect_els = sounds_el.findall("redirect")
        redirects = [(el.get("id"), el.get("to"), el.get("prefix")) for el in redirect_els]
        regular = [el for el in redirect_els if el.get("prefix") and not el.get("prefixes_strict")]
        scoped = [el for el in redirect_els if el.get("prefixes_strict")]
        assert len(redirects) == 14
        assert len(regular) == 13 and len(scoped) == 1
        assert all(el.get("prefix") == "rb21" for el in regular)
        assert all(el.get("to") in sounds or el.get("to") in groups for el in redirect_els)
        assert len({el.get("id") for el in redirect_els}) == 14
        assert {"g27", "g90", "g50"} <= {el.get("id") for el in regular}
        assert "s32x_sin" not in {el.get("id") for el in redirect_els}
        geralt_ids = {r["sound_id"] for r in ledger.rows_of(CONFIGS["geralt"])
                      if r["kind"] in {"slot", "callout"} and r["sound_id"]}
        assert not (set(sounds) & geralt_ids)


def test_arivus_adds_only_the_eight_bank_verified_guard_and_camera_ids():
    cfg = CONFIGS["arivus"]
    expected = {
        "7447989": ("2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "27994648": ("2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "186725058": ("2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "189384261": ("2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "251079634": ("2", "f37_any", "mark.guard.2.Охрана.mp3"),
        "30173123": ("1", "f39_any", "mark.camera.3.Осторожно.-Камера.mp3"),
        "116436974": ("1", "f39_any", "mark.camera.1.Камера.mp3"),
        "174236759": ("2", "f39_any", "mark.camera.2.Камера.mp3"),
    }
    rows = {r["stream_id"]: r for r in ledger.rows_of(cfg)
            if r["bank"] == "regular_vox" and r["kind"] == "id"}
    assert set(expected) <= set(rows)
    for line_id, (take, event, source) in expected.items():
        row = rows[line_id]
        assert (row["take_index"], row["event_ids"], row["source_file"]) == (take, event, source)
        assert ledger.route_of(row) == "stream"
        assert row["state"] == "shipped (.stream)"
    if cfg.out_zip.is_file():
        manifest = {r[cfg.id_column]: r for r in _pack_rows(cfg, cfg.manifest_name)}
        with sevenzip_pack.Archive(cfg.out_zip) as z:
            names = set(z.namelist())
        for line_id, (take, _event, source) in expected.items():
            assert f"{cfg.install}/{cfg.bank}/{line_id}.stream" in names
            assert manifest[line_id]["take_index"] == take
            assert manifest[line_id]["source_ogg"] == source


def test_hila_response_wait_and_shared_civilian_routes_are_id_scoped():
    cfg = CONFIGS["hila"]
    rows = {r["stream_id"]: r for r in ledger.rows_of(cfg)
            if r["bank"] == "regular_vox" and r["kind"] == "id"}
    response = rows["407710018"]
    assert response["take_index"] == "2"
    assert response["source_file"] == "move.coming.2.On-my-way.mp3"
    assert response["event_ids"] == "r02a_sin"
    assert ledger.pool_key(response) == "On my way."
    assert response["community_line"] == "Just stay calm."
    alternate = rows["419538427"]
    assert alternate["take_index"] == "1" and alternate["event_ids"] == "r01x_sin"
    for line_id in ("647665008", "648546553"):
        row = rows[line_id]
        assert row["take_index"] == "1"
        assert row["source_file"] == "caution.wait.1.Wait-for-it.mp3"
        assert row["event_ids"] == "g67"
        assert ledger.pool_key(row) == "Wait."
    shared = {
        "35750267": ("2", "civ.dontmove.2.Nobody-moves,-nobody-dies.mp3"),
        "157308488": ("2", "civ.dontmove.2.Nobody-moves,-nobody-dies.mp3"),
        "230563670": ("1", "civ.dontmove.1.DON'T-FUCKING-MOVE.mp3"),
    }
    for line_id, (take, source) in shared.items():
        row = rows[line_id]
        assert (row["take_index"], row["source_file"]) == (take, source)
        assert set(row["event_ids"].split("|")) == {"f03a_sin", "f03a_plu", "f48x_any"}
        assert ledger.pool_key(row) == "Do not move."
    control = rows["378357184"]
    assert (control["take_index"], control["source_file"]) == ("3", "move.hold.3.Hold-on.mp3")
    assert control["event_ids"] == "f48x_any"
    assert ledger.pool_key(control) == "Hang tight."


def test_hila_f48x_redirect_requires_rb21_and_assault_without_retagging_shared_streams():
    cfg = CONFIGS["hila"]
    assert [(r.event, r.target_events, r.group_id, r.prefixes) for r in cfg.beardlib_event_redirects] == [
        ("f48x_any", "Hang tight.", "mira_move_hold", ("rb21", "assault")),
    ]
    pools = takes.load_pool_events()
    claiming = {ev: sorted(pk for pk, evs in pools.items() if ev in evs)
                for ev in ("g16", "f48x_any", "g67")}
    assert claiming["g16"] == ["Hold here.", "Hold position."]
    assert claiming["f48x_any"] == ["Do not move.", "Hang tight.", "Wait."]
    assert claiming["g67"] == ["Cops incoming.", "Get ready.", "Wait.",
                               "What's taking so long?"]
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
    assert redirect.get("prefixes_strict") == "true" and redirect.get("prefix") == "rb21"
    assert [el.get("value") for el in redirect.findall("./prefixes/value_node")] == ["rb21", "assault"]
    assert not [el for el in root.findall("./Sounds/redirect")
                if el.get("id") in {"f03a_sin", "f03a_plu"}]
    group = root.find("./Sounds/random[@id='mira_move_hold']")
    assert group is not None
    assert [el.get("id") for el in group.findall("sound")] == [
        "mira_move_hold_1", "mira_move_hold_2", "mira_move_hold_3", "mira_move_hold_4",
    ]
    for take in (1, 2, 3, 4):
        assert f"{cfg.install}/voicelines/mira_move_hold_{take}.ogg" in names
    for line_id in ("35750267", "157308488", "230563670", "378357184"):
        member = f"{cfg.install}/{cfg.bank}/{line_id}.stream"
        assert member in names
        assert not manifest[line_id]["skipped"]


def test_arivus_f21ab_follow_lines_are_not_blanket_retagged_as_named_calls():
    cfg = CONFIGS["arivus"]
    follow_ids = {
        "2620068", "1782828", "19371893", "25562705", "236512", "28337680", "283555",
        "32339927", "15336978", "38382499", "31546519", "41499291", "31876325", "28495002",
        "1164531", "67390034", "64388200", "11669749", "12220358",
    }
    rows = [r for r in ledger.rows_of(cfg) if r["stream_id"] in follow_ids]
    assert len(rows) == 19
    mega = ("f21a_sin|f21aa_sin|f21ab_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|"
            "f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|"
            "f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin")
    assert all(r["event_ids"] == mega for r in rows)
    assert all(r["event_ids"] != "f21ab_sin" for r in rows)
