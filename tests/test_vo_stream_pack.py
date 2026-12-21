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
            'a01x_any': 3, 'd03_plu': 2, 'd05': 2,
            'dsp_radio_checking_1|fri_dsp_radio_checking_1|mex_dsp_radio_checking_1': 3,
            'f02b_sin': 3, 'f02x_plu|f02x_sin': 7, 'f03a_plu|f03a_sin': 5,
            'f03a_plu|f03a_sin|f48x_any': 2, 'f03a_sin': 5, 'f03b_any': 5, 'f13a_sin|f21a_sin': 2,
            'f13aa_sin|f21aa_sin': 2, 'f13ac_sin|f21ac_sin': 2, 'f13b_sin|f21b_sin': 2,
            'f13c_sin|f21c_sin': 2, 'f13d_sin|f21d_sin': 3, 'f13l_sin|f21l_sin': 2,
            'f13m_sin|f21m_sin': 2, 'f13n_sin|f21n_sin': 2, 'f13o_sin|f21o_sin': 2,
            'f13p_sin|f21p_sin': 2, 'f13q_sin|f21q_sin': 2, 'f13r_sin|f21r_sin': 2,
            'f13s_sin|f21s_sin': 2, 'f13t_sin|f21t_sin': 2, 'f13u_sin|f21u_sin': 2,
            'f13v_sin|f21v_sin': 2, 'f13w_sin|f21w_sin': 2, 'f13x_sin|f21x_sin': 2,
            'f13y_sin|f21y_sin': 2,
            'f21a_sin|f21aa_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin|f38_any': 4,
            'f21l_sin': 2, 'f21m_sin': 2, 'f21r_sin': 2, 'f30x_any': 5, 'f30x_any|f30y_any': 4,
            'f31x_any': 3, 'f31x_any|f31y_any': 3, 'f32x_any': 3, 'f32x_any|f32y_any': 3,
            'f33x_any': 2, 'f33x_any|f33y_any': 3, 'f34x_any': 3, 'f34x_any|f34y_any': 3,
            'f36x_any': 3, 'f36x_any|f41_any|f43_any': 3, 'f39_any': 2, 'f40_any|g18': 2,
            'f45x_any': 2, 'f46x_any': 2, 'f47x_any': 2, 'g01': 2, 'g02': 3, 'g03': 2, 'g04': 2,
            'g05': 3, 'g06': 4, 'g07': 3, 'g09': 5, 'g10': 3, 'g11': 3, 'g13': 3, 'g14': 3,
            'g15': 3, 'g17': 5, 'g19': 2, 'g20': 2, 'g21': 3, 'g24': 3, 'g25': 2, 'g26': 3,
            'g29': 2, 'g30|g30x_any': 4, 'g31x_any': 2, 'g32x_any': 4, 'g33x_any': 2,
            'g35x_any': 2, 'g36x_any': 3, 'g41x_any': 2, 'g43': 4, 'g50': 2, 'g51': 5, 'g60': 3,
            'g67': 3, 'g80x_plu': 4, 'g81x_plu': 2, 'g90': 2, 'g92': 2, 'l01x_sin': 3,
            'l02x_sin': 2, 'r01x_sin': 4, 'r01x_sin|r03x_sin': 3, 'r02a_sin': 7, 's05a_sin': 3,
            's05b_sin': 3, 's05x_sin': 3, 's08x_sin': 5, 's09a': 5, 's09b|s09c': 6, 's09c': 2,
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
            'a01x_any': 3, 'd01x_sin': 2, 'd02x_sin': 2, 'd05': 3, 'dsp_radio_checking_1': 4,
            'dsp_radio_checking_1|fri_dsp_radio_checking_1|mex_dsp_radio_checking_1': 4,
            'f02b_sin': 9, 'f02x_plu': 8, 'f02x_sin': 9, 'f02x_sin|f03a_plu|f03a_sin': 6,
            'f03a_plu': 7, 'f03a_sin': 10, 'f03b_any': 4,
            'f11a_sin|f11aa_sin|f11ab_sin|f11ac_sin|f11b_sin|f11c_sin|f11d_sin|f11e_plu|f11l_sin|f11m_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11w_sin|f11x_sin|f11y_sin|f11z_sin': 2,
            'f11a_sin|f11b_sin|f11c_sin|f11e_plu|f11l_sin|f11t_sin|f11u_sin|f11v_sin|f11w_sin': 2,
            'f11w_sin': 2,
            'f13a_sin|f13aa_sin|f13ab_sin|f13ac_sin|f13b_sin|f13c_sin|f13d_sin|f13l_sin|f13m_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13w_sin|f13x_sin|f13y_sin|f13z_sin': 4,
            'f13a_sin|f13c_sin|f13b_sin|f13l_sin|f13m_sin|f13d_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13w_sin|f13x_sin|f13y_sin|f13z_sin|f13ac_sin|f13aa_sin|f13ab_sin': 4,
            'f13a_sin|f21a_sin': 2, 'f13b_sin|f21b_sin': 2, 'f13c_sin|f21c_sin': 2,
            'f13d_sin|f13l_sin': 2, 'f13d_sin|f13l_sin|f21d_sin|f21l_sin': 2,
            'f13m_sin|f21m_sin': 2, 'f13n_sin|f21n_sin': 2, 'f13o_sin|f21o_sin': 2,
            'f13p_sin|f21p_sin': 2, 'f13q_sin|f21q_sin': 2, 'f13r_sin|f21r_sin': 2,
            'f13s_sin|f21s_sin': 2,
            'f21a_sin|f21aa_sin|f21ab_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin': 2,
            'f21w_sin': 4, 'f30x_any': 4, 'f30x_any|f30y_any': 5, 'f31x_any': 3,
            'f31x_any|f31y_any': 3, 'f32x_any': 4, 'f32x_any|f32y_any': 4, 'f33x_any': 3,
            'f33x_any|f33y_any': 3, 'f34x_any': 2, 'f34x_any|f34y_any': 2, 'f34y_any': 2,
            'f37_any': 2, 'f38_any': 2, 'f39_any': 7, 'f40_any': 2, 'f40_any|p20': 2,
            'f44x_any': 4, 'f46x_any': 2, 'f47x_any': 4, 'g01': 2, 'g02': 2, 'g03': 2, 'g04': 2,
            'g05': 2, 'g06': 2, 'g08': 2, 'g09': 3, 'g10': 4, 'g12': 2, 'g14': 4, 'g14|g92|v04': 5,
            'g16': 2, 'g18': 2, 'g19': 2, 'g22': 2, 'g24': 3, 'g26': 2, 'g27': 2, 'g29|g60': 2,
            'g30|g30x_any': 4, 'g31x_any': 8, 'g32x_any': 7, 'g33x_any': 8, 'g35x_any': 4,
            'g36x_any': 4, 'g50': 3, 'g51': 2, 'g67': 3, 'g70': 2, 'g81x_plu': 3,
            'g92|r01x_sin|r03x_sin': 2, 'l01x_sin': 10, 'l02x_sin': 3, 'p06|r01x_sin': 12,
            'p14|p16': 2, 'p22|g70|p05': 2, 'r01x_sin': 5, 'r02a_sin': 2, 's01x_plu': 3,
            's02x_plu': 2, 's05x_sin': 3, 's09c': 2,
            'whistling_attention|f41_any|f38_any|f21a_sin|f21c_sin|f21b_sin|f21d_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21x_sin|f21y_sin|f21z_sin|f21ac_sin|f21aa_sin': 6,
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


def _spec_of(take: dict) -> tuple[str, str, str, str]:
    return (take.get("source_file") or take.get("source_ogg") or "",
            take.get("t_start") or "", take.get("t_end") or "",
            take.get("splits") or "")


def _pool_position(takes_: list[dict], spec: tuple[str, str, str, str]) -> int:
    for i, t in enumerate(takes_, 1):
        if _spec_of(t) == spec:
            return i
    raise AssertionError(f"spec {spec!r} not in pool")


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_id_ships_its_ledger_asserted_clip_at_its_event_pool_position(mod):
    """Manifest fidelity: each shipped id's clip is the one its ledger row asserts,
    numbered by position in the event pool. (Back-to-back alternation in file
    order is not a play property - the engine picks variant ids per event - so
    authored repeats ship as authored; the old counter-dealing hid them.)"""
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
    asserted = {r["stream_id"]: r for r in ledger.rows_of(cfg)
                if r["bank"] == ledger.bank_of(cfg.bank) and r["kind"] == "id"}
    for pk, n_takes in pools.items():
        expected_ids = {line_id for line_id, id_pk, _also in all_ids
                        if id_pk == pk and line_id not in vanilla_ids
                        and id_pk not in removed_pools}
        pool_rows = [r for r in rows if r[cfg.id_column] in expected_ids and r["take_index"]]
        assert pool_rows, f"no id answers {pk}"
        assert {r[cfg.id_column] for r in pool_rows} == expected_ids, pk
        for r in pool_rows:
            lrow = asserted[r[cfg.id_column]]
            assert r["source_ogg"] == lrow["source_file"], r[cfg.id_column]
            assert int(r["take_index"]) == _pool_position(picks[pk], _spec_of(lrow)), r[cfg.id_column]
    for r in rows:
        if r["take_index"]:
            pk = pool_of_id[r[cfg.id_column]]
            if pk:  # event-less ids keep their asserted index; no pool to bound it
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
    mis_by_id = {r["stream_id"]: r for r in mis_rows if r["kind"] == "id"}
    live = [r for r in rows if not r["skipped"]]
    for pk, take_list in mis_picks.items():
        if len(take_list) > 1:
            dealt = [r for r in live if pool_of[r[cfg.id_column]] == pk]
            assert sorted({r["take_index"] for r in dealt}, key=int) == \
                [str(i) for i in range(1, len(take_list) + 1)], pk
            for r in dealt:
                lrow = mis_by_id[r[cfg.id_column]]
                assert r["source_ogg"] == lrow["source_file"], r[cfg.id_column]
                assert int(r["take_index"]) == _pool_position(take_list, _spec_of(lrow)), r[cfg.id_column]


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
               source_file="clip.ogg", t_start="0", t_end="1")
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
    pick = {"source_ogg": "nested/clip.ogg", "source_file": "clip.ogg", "t_start": "0", "t_end": "1", "cut_line": "hello"}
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
    pick = {"source_ogg": "nested/clip.ogg", "source_file": "clip.ogg", "t_start": "0", "t_end": "1", "cut_line": "hello"}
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
        assert ledger.route_of(row) == "hybrid" and ledger.is_vorbis(row)
        assert row["group_id"] == "mira_civ_watch"
        assert row["event_ids"] == "g27" \
            and row["source_file"] == "stop-staring-at-my-tits-and-hit-the-fucking-ground.1.mp3"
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
        "f30x_any",
        "f31x_any",
        "f32x_any",
        "f33x_any",
        "f34x_any",
        "g25",
        "g26",
        "g27",
        "g50",
        "g70",
        "g81x_plu",
        "g90",
        "i01x_any",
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

        def _spec(take):
            return (take.get("source_file") or take.get("source_ogg") or "",
                    take.get("t_start") or "", take.get("t_end") or "",
                    take.get("splits") or "")

        # Builder semantics: a hybrid group's takes are the deduped union of
        # its event pools; a scoped redirect's are its target group's rows.
        group_events: dict[str, set[str]] = {}
        for r in ledger.rows_of(cfg):
            if ledger.route_of(r) == "hybrid" and r["group_id"] and ledger.pool_key(r):
                group_events.setdefault(r["group_id"], set()).add(ledger.pool_key(r))
        take_counts: dict[str, int] = {
            gid: len({_spec(t) for sev in sevs for t in picks.get(sev, [])})
            for gid, sevs in group_events.items()
        }
        for redir in cfg.beardlib_event_redirects:
            grows = [r for r in ledger.rows_of(cfg)
                     if (r.get("group_id") or "").strip() == redir.target_group and r.get("source_file")]
            take_counts[redir.group_id] = len({_spec(r) for r in grows})
        assert len(sounds) == sum(take_counts.values())
        for sid, rel in sounds.items():
            assert sid and sid.startswith("mira_")
            ogg_member = f"{cfg.install}/voicelines/{rel}"
            assert ogg_member in names
            assert z.read(ogg_member)[:4] == b"OggS"
        groups = {el.get("id"): el for el in sounds_el.findall("random")}
        assert set(groups) == {gid for gid, n in take_counts.items() if n > 1}
        for gid, rnd in groups.items():
            n_takes = take_counts[gid]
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
        geralt_rows = [r for r in ledger.rows_of(CONFIGS["geralt"])
                       if r["kind"] in {"slot", "callout"}]
        geralt_ids = {sid for sid, _ogg in ledger.beardlib_names(geralt_rows).values()}
        assert not (set(sounds) & geralt_ids)


def test_arivus_adds_only_the_eight_bank_verified_guard_and_camera_ids():
    cfg = CONFIGS["arivus"]
    expected = {
        "7447989": ("2", "f37_any", "охрана.2.mp3"),
        "27994648": ("2", "f37_any", "охрана.2.mp3"),
        "186725058": ("2", "f37_any", "охрана.2.mp3"),
        "189384261": ("2", "f37_any", "охрана.2.mp3"),
        "251079634": ("2", "f37_any", "охрана.2.mp3"),
        "30173123": ("1", "f39_any", "осторожно-камера.1.mp3"),
        "116436974": ("1", "f39_any", "камера.1.mp3"),
        "174236759": ("2", "f39_any", "камера.2.mp3"),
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
        picks = stream.load_picks(cfg)
        with sevenzip_pack.Archive(cfg.out_zip) as z:
            names = set(z.namelist())
        for line_id, (take, _event, source) in expected.items():
            assert f"{cfg.install}/{cfg.bank}/{line_id}.stream" in names
            # Manifest numbers by event-pool position, which may differ from the
            # ledger row's legacy per-line take_index.
            pos = _pool_position(picks[ledger.pool_key(rows[line_id])], _spec_of(rows[line_id]))
            assert manifest[line_id]["take_index"] == str(pos), (line_id, take)
            assert manifest[line_id]["source_ogg"] == source


def test_hila_response_wait_and_shared_civilian_routes_are_id_scoped():
    cfg = CONFIGS["hila"]
    rows = {r["stream_id"]: r for r in ledger.rows_of(cfg)
            if r["bank"] == "regular_vox" and r["kind"] == "id"}
    response = rows["407710018"]
    assert response["take_index"] == "2"
    assert response["source_file"] == "on-my-way.2.mp3"
    assert response["event_ids"] == "r02a_sin"
    assert ledger.pool_key(response) == "r02a_sin"
    assert response["community_line"] == "Just stay calm."
    alternate = rows["419538427"]
    assert alternate["take_index"] == "1" and alternate["event_ids"] == "r01x_sin"
    for line_id in ("647665008", "648546553"):
        row = rows[line_id]
        assert row["take_index"] == "1"
        assert row["source_file"] == "wait-for-it.1.mp3"
        assert row["event_ids"] == "g67"
        assert ledger.pool_key(row) == "g67"
    shared = {
        "35750267": ("2", "nobody-moves-nobody-dies.1.mp3"),
        "157308488": ("2", "nobody-moves-nobody-dies.1.mp3"),
        "230563670": ("1", "dont-fucking-move.1.mp3"),
    }
    for line_id, (take, source) in shared.items():
        row = rows[line_id]
        assert (row["take_index"], row["source_file"]) == (take, source)
        assert set(row["event_ids"].split("|")) == {"f03a_sin", "f03a_plu", "f48x_any"}
        assert ledger.pool_key(row) == "f03a_plu|f03a_sin|f48x_any"
    control = rows["378357184"]
    assert (control["take_index"], control["source_file"]) == ("4", "hold-position.1.mp3")
    assert control["event_ids"] == "f48x_any"
    assert ledger.pool_key(control) == "f48x_any"


def test_hila_f48x_redirect_requires_rb21_and_assault_without_retagging_shared_streams():
    cfg = CONFIGS["hila"]
    assert [(r.event, r.target_events, r.group_id, r.target_group, r.prefixes)
            for r in cfg.beardlib_event_redirects] == [
        ("f48x_any", "", "mira_move_hold", "mira_move_hold", ("rb21", "assault")),
    ]
    pools = takes.load_pool_events()
    claiming = {ev: sorted(pk for pk, evs in pools.items() if ev in evs)
                for ev in ("g16", "f48x_any", "g67")}
    # Event-keyed pools: a pool is named by the full event set it answers.
    assert claiming["g16"] == ["g16"]
    assert claiming["f48x_any"] == ["f03a_plu|f03a_sin|f48x_any", "f48x_any"]
    assert claiming["g67"] == ["g67"]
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
