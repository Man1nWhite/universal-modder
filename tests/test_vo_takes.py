"""What the takes look like off the one voice table — one row per event (D184).

`voice_lines_vox/voices.csv` is the takes input, `heister, bank, kind, stream_id,
event_ids, take_index, source_file, t_start, t_end` the rows that matter here. There is
no takes projection and no `group_id`: a pool is one event, a take is one clip answering
it, and the take numbering is the pool's canonical clip order. The pins below are the
suite's map of that world: per-mod pool sizes, the homophone transcripts, the clips key
events deal, and the excluded wrong-moment recordings.
"""
from __future__ import annotations

import csv
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from vo import beardlib, geralt, hila, ledger, takes  # noqa: E402
from vo.mods import CONFIGS  # noqa: E402

#: a Wwise event name: lowercase letters, digits and underscores, no spaces —
#: may carry a `_sin`/`_plu`/`_any` state suffix
EVENT_NAME = re.compile(r"[a-z0-9_]+")

#: per-mod pool facts the suite pins: rows feeding the pools, distinct clips (takes),
#: and every multi-take pool as event -> clip count. One row per event means a clip
#: cited under several events lands in each event's pool; pool sizes count distinct clips.
EXPECT = {
    "arivus": {
        "rows": 5943, "takes": 730, "pools_count": 210,
        "pools": {
            'a01x_any': 3, 'd01x_sin': 2, 'd02x_sin': 2, 'd05': 3,
            'dsp_radio_checking_1': 4, 'f02b_sin': 11, 'f02x_plu': 11, 'f02x_sin': 11,
            'f03a_plu': 11, 'f03a_sin': 12, 'f03b_any': 4, 'f11a_sin': 2,
            'f11aa_sin': 2, 'f11ab_sin': 2, 'f11ac_sin': 2, 'f11b_sin': 2,
            'f11c_sin': 2, 'f11d_sin': 2, 'f11e_plu': 2, 'f11l_sin': 2,
            'f11m_sin': 2, 'f11n_sin': 2, 'f11o_sin': 2, 'f11p_sin': 2,
            'f11q_sin': 2, 'f11r_sin': 2, 'f11s_sin': 2, 'f11t_sin': 2,
            'f11u_sin': 2, 'f11v_sin': 2, 'f11w_sin': 4, 'f11x_sin': 2,
            'f11y_sin': 2, 'f11z_sin': 2, 'f13a_sin': 6, 'f13aa_sin': 4,
            'f13ab_sin': 4, 'f13ac_sin': 4, 'f13b_sin': 6, 'f13c_sin': 6,
            'f13d_sin': 6, 'f13l_sin': 6, 'f13m_sin': 6, 'f13n_sin': 6,
            'f13o_sin': 6, 'f13p_sin': 6, 'f13q_sin': 6, 'f13r_sin': 6,
            'f13s_sin': 6, 'f13t_sin': 4, 'f13u_sin': 4, 'f13v_sin': 4,
            'f13w_sin': 4, 'f13x_sin': 4, 'f13y_sin': 4, 'f13z_sin': 4,
            'f21a_sin': 4, 'f21aa_sin': 4, 'f21ab_sin': 3, 'f21ac_sin': 4,
            'f21b_sin': 4, 'f21c_sin': 4, 'f21d_sin': 4, 'f21l_sin': 4,
            'f21m_sin': 4, 'f21n_sin': 4, 'f21o_sin': 4, 'f21p_sin': 4,
            'f21q_sin': 4, 'f21r_sin': 4, 'f21s_sin': 4, 'f21t_sin': 4,
            'f21u_sin': 4, 'f21v_sin': 4, 'f21w_sin': 6, 'f21x_sin': 4,
            'f21y_sin': 4, 'f21z_sin': 4, 'f30x_any': 5, 'f30y_any': 5,
            'f31x_any': 3, 'f31y_any': 3, 'f32x_any': 4, 'f32y_any': 4,
            'f33x_any': 3, 'f33y_any': 3, 'f34x_any': 2, 'f34y_any': 2,
            'f37_any': 2, 'f38_any': 4, 'f39_any': 7, 'f40_any': 2,
            'f41_any': 4, 'f44x_any': 4, 'f46x_any': 2, 'f47x_any': 4,
            'fri_dsp_radio_checking_1': 4, 'g01': 2, 'g02': 2, 'g03': 2,
            'g04': 2, 'g05': 2, 'g06': 2, 'g08': 2,
            'g09': 3, 'g10': 4, 'g12': 2, 'g14': 5,
            'g16': 2, 'g18': 2, 'g19': 2, 'g20': 2,
            'g22': 3, 'g24': 3, 'g26': 2, 'g27': 2,
            'g29': 2, 'g30': 4, 'g30x_any': 6, 'g31x_any': 8,
            'g32x_any': 7, 'g33x_any': 8, 'g35x_any': 4, 'g36x_any': 4,
            'g50': 3, 'g51': 2, 'g60': 2, 'g67': 3,
            'g70': 2, 'g81x_plu': 3, 'g92': 7, 'l01x_sin': 10,
            'l02x_sin': 3, 'mex_dsp_radio_checking_1': 4, 'p01': 3, 'p05': 2,
            'p06': 12, 'p08': 5, 'p09': 5, 'p14': 2,
            'p16': 2, 'p19': 7, 'p20': 2, 'p21': 5,
            'p22': 7, 'p23': 7, 'p24': 2, 'p25': 2,
            'p28': 3, 'p31': 2, 'p32': 2, 'p41': 2,
            'p42': 2, 'p43': 2, 'p45': 2, 'r01x_sin': 12,
            'r02a_sin': 2, 'r03x_sin': 2, 's01x_plu': 3, 's02x_plu': 2,
            's05b_sin': 3, 's05x_sin': 3, 's07x_sin': 2, 's08x_sin': 2,
            's09c': 2, 'v01': 10, 'v03': 2, 'v04': 5,
            'v06': 4, 'v07': 4, 'v08': 7, 'v10': 3,
            'v11': 3, 'v22': 3, 'v23': 3, 'v24': 2,
            'v25': 4, 'v26': 2, 'v28': 2, 'v32': 2,
            'v38': 2, 'v41': 2, 'v44': 2, 'v45': 4,
            'v50': 2, 'v51': 2, 'v53': 3, 'v57': 3,
            'whistling_attention': 4,
        },
    },
    "geralt": {
        "rows": 307, "takes": 307, "pools_count": 150,
        "pools": {
            'a01x_any': 4, 'd03_plu': 2, 'd04_plu': 2, 'dsp_radio_checking_1': 5,
            'f02b_sin': 7, 'f02x_plu': 7, 'f02x_sin': 7, 'f03a_plu': 7,
            'f03a_sin': 7, 'f21ab_sin': 2, 'f21d_sin': 2, 'f37_any': 3,
            'f39_any': 3, 'g02': 2, 'g03': 2, 'g04': 2,
            'g05': 2, 'g08': 2, 'g12': 2, 'g13': 2,
            'g14': 3, 'g16': 2, 'g17': 2, 'g18': 2,
            'g19': 2, 'g21': 2, 'g22': 2, 'g24': 4,
            'g27': 4, 'g29': 5, 'g30': 7, 'g30x_any': 7,
            'g31x_any': 3, 'g32x_any': 5, 'g33x_any': 5, 'g35x_any': 4,
            'g36x_any': 6, 'g51': 2, 'g60': 5, 'g70': 3,
            'g92': 3, 'l01x_sin': 3, 'l02x_sin': 2, 'l03x_sin': 2,
            'p01': 4, 'p05': 3, 'p12': 2, 'p13': 2,
            'p15': 2, 'p22': 3, 'p24': 2, 'p28': 3,
            'p32': 3, 'v01': 4, 'v03': 2, 'v04': 3,
            'v07': 2, 'v08': 4, 'v09': 3, 'v10': 2,
            'v14': 2, 'v15': 2, 'v16': 2, 'v22': 3,
            'v23': 2, 'v27': 2, 'v32': 2, 'v38': 2,
            'v50': 3, 'v51': 5, 'v57': 2,
        },
    },
    "hila": {
        "rows": 2207, "takes": 631, "pools_count": 225,
        "pools": {
            'a01x_any': 3, 'd01x_sin': 2, 'd02x_sin': 2, 'd03_plu': 2,
            'd05': 3, 'dsp_radio_checking_1': 3, 'f02b_sin': 3, 'f02x_plu': 7,
            'f02x_sin': 7, 'f03a_plu': 7, 'f03a_sin': 9, 'f03b_any': 5,
            'f13a_sin': 3, 'f13aa_sin': 3, 'f13ac_sin': 3, 'f13b_sin': 3,
            'f13c_sin': 3, 'f13d_sin': 4, 'f13l_sin': 3, 'f13m_sin': 3,
            'f13n_sin': 3, 'f13o_sin': 3, 'f13p_sin': 3, 'f13q_sin': 3,
            'f13r_sin': 3, 'f13s_sin': 3, 'f13t_sin': 3, 'f13u_sin': 3,
            'f13v_sin': 3, 'f13w_sin': 3, 'f13x_sin': 3, 'f13y_sin': 3,
            'f21a_sin': 6, 'f21aa_sin': 6, 'f21ac_sin': 6, 'f21b_sin': 6,
            'f21c_sin': 6, 'f21d_sin': 7, 'f21l_sin': 6, 'f21m_sin': 6,
            'f21n_sin': 6, 'f21o_sin': 6, 'f21p_sin': 6, 'f21q_sin': 6,
            'f21r_sin': 6, 'f21s_sin': 6, 'f21t_sin': 6, 'f21u_sin': 6,
            'f21v_sin': 6, 'f21w_sin': 6, 'f21x_sin': 6, 'f21y_sin': 6,
            'f21z_sin': 4, 'f30x_any': 7, 'f30y_any': 4, 'f31x_any': 5,
            'f31y_any': 3, 'f32x_any': 5, 'f32y_any': 3, 'f33x_any': 5,
            'f33y_any': 3, 'f34x_any': 5, 'f34y_any': 3, 'f36x_any': 3,
            'f38_any': 4, 'f39_any': 2, 'f40_any': 2, 'f41_any': 3,
            'f43_any': 3, 'f45x_any': 2, 'f46x_any': 2, 'f47x_any': 2,
            'f48x_any': 3, 'fri_dsp_radio_checking_1': 3, 'g01': 2, 'g02': 3,
            'g03': 2, 'g04': 2, 'g05': 3, 'g06': 4,
            'g07': 3, 'g09': 5, 'g10': 3, 'g11': 3,
            'g13': 3, 'g14': 3, 'g15': 3, 'g17': 5,
            'g18': 2, 'g19': 2, 'g20': 2, 'g21': 3,
            'g24': 3, 'g25': 2, 'g26': 3, 'g29': 2,
            'g30': 4, 'g30x_any': 4, 'g31x_any': 2, 'g32x_any': 4,
            'g33x_any': 2, 'g35x_any': 2, 'g36x_any': 3, 'g41x_any': 2,
            'g43': 4, 'g50': 2, 'g51': 5, 'g60': 3,
            'g67': 3, 'g80x_plu': 4, 'g81x_plu': 2, 'g90': 2,
            'g92': 2, 'l01x_sin': 3, 'l02x_sin': 2, 'mex_dsp_radio_checking_1': 3,
            'p27': 3, 'p28': 2, 'p32': 3, 'p41': 2,
            'r01x_sin': 5, 'r02a_sin': 11, 'r03x_sin': 3, 's05a_sin': 3,
            's05b_sin': 3, 's05x_sin': 3, 's08x_sin': 5, 's09a': 5,
            's09b': 6, 's09c': 7, 'v01': 6, 'v03': 3,
            'v04': 5, 'v05': 2, 'v06': 2, 'v07': 2,
            'v08': 2, 'v09': 3, 'v11': 2, 'v12': 5,
            'v14': 3, 'v15': 2, 'v16': 3, 'v20': 3,
            'v21': 2, 'v23': 2, 'v24': 2, 'v26': 2,
            'v32': 2, 'v46': 3, 'v52': 2, 'v53': 2,
            'v54': 2, 'v55': 3, 'v56': 2, 'v58': 2,
        },
    },
}


def _take_rows(mod: str) -> list[dict[str, str]]:
    """The rows the mod's pools are cut from: Rust's BeardLib takes; elsewhere every
    non-callout row (id and slot takes alike, one row per event)."""
    cfg = CONFIGS[mod]
    rows = ledger.rows_of(cfg)
    if mod == "geralt":
        return [r for r in rows if r["bank"] == "char_rust" and r["kind"] in ("slot", "callout")
                and ledger.route_of(r) == "beardlib"]
    return [r for r in rows if r["kind"] != "callout"]


def _columns_and_rows(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_every_mod_reads_its_takes_off_the_voice_table(mod):
    cfg = CONFIGS[mod]
    assert cfg.takes_csv == cfg.ledger_csv
    assert cfg.takes_csv.name == "voices.csv"
    assert cfg.heister == {"geralt": "Rust", "arivus": "Hoxton"}.get(mod, "Hila")
    columns, rows = _columns_and_rows(cfg.takes_csv)
    assert columns == ledger.FIELDS
    assert any(r["heister"] == cfg.heister for r in rows), "the table carries this heister"


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_row_pool_and_take_counts(mod):
    rows = _take_rows(mod)
    pools = ledger.pools(rows)
    want = EXPECT[mod]
    assert len(rows) == want["rows"]
    assert len(pools) == want["pools_count"]
    assert sum(len(v) for v in pools.values()) == want["takes"]
    multi = {pk: len(v) for pk, v in pools.items() if len(v) > 1}
    assert multi == want["pools"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_take_index_is_gapless_per_pool_in_row_order(mod):
    for pk, pool in ledger.pools(_take_rows(mod)).items():
        assert [t["take_index"] for t in pool] == [str(i) for i in range(1, len(pool) + 1)], pk
        specs = [(t["source_file"], t["t_start"], t["t_end"]) for t in pool]
        assert len(set(specs)) == len(specs), f"{pk}: duplicate clip in one pool"


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_a_take_window_is_a_positive_window(mod):
    for row in _take_rows(mod):
        start, end = row.get("t_start") or "", row.get("t_end") or ""
        assert bool(start) == bool(end), (row["event_ids"], start, end)
        if start:
            assert 0.0 <= float(start) < float(end), (row["event_ids"], start, end)
        else:
            # a whole-file assertion carries no window; only id rows may do that
            assert row["kind"] == "id", (row["event_ids"], row["kind"])


def test_hila_rows_join_the_shared_event_table():
    events = takes.load_pool_events()
    picks = hila.load_picks()
    rows = [r for r in ledger.rows_of(hila.CONFIG) if r["kind"] != "callout"]
    assert not [r for r in ledger.rows_of(hila.CONFIG) if r["kind"] == "callout"]
    for row in rows:
        assert row["kind"] in ("slot", "id")
        if not row["event_ids"] or row["bank"] != "regular_vox":
            continue  # event-less inventory and the mission bank assert nothing here
        assert row["event_ids"] in events, row["event_ids"]
        if row["t_end"]:
            heard = float(row["t_end"]) - float(row["t_start"])
            assert heard < 6.0, row["event_ids"]
    regular_rows = [r for r in rows if r["bank"] == "regular_vox"]
    assert sum(len(v) for v in picks.values()) == sum(
        len(v) for v in ledger.pools(regular_rows).values())


def test_geralt_takes_cover_the_source_folder_and_join_pool_events():
    cfg = geralt.CONFIG
    rows = _take_rows("geralt")
    assert cfg.source_dir.name == "Geralt" and cfg.source_dir.is_dir()
    # Event-keyed projection: only shipped (event-claiming) takes are projected;
    # the event-less excluded takes stay ledger-only inventory.
    assert len(rows) == 307

    archive_mp3s = {p.name for p in cfg.source_dir.glob("*.mp3")}
    assert len(archive_mp3s) == 188
    table_sources = {r["source_file"] for r in rows}
    assert table_sources <= archive_mp3s
    assert archive_mp3s - table_sources == {
        "swat-подкатил.1.mp3",
        "дверь-заперта.1.mp3",
        "мешки-тут.1.mp3",
        "прочь.1.mp3",
        "сейчас-тут-все-пизды-получат.1.mp3",
        "с-дрелью-нужно-что-то-сделать.1.mp3",
    }
    reused = {src for src, n in Counter(
        r["source_file"] for r in rows).items() if n > 1}
    # one row per event: a recording answering several events repeats per event —
    # 61 recordings speak more than one moment, and every one is kept
    assert len(reused) == 61
    assert {
        "осторожно.1.mp3",
        "давай-же.1.mp3",
        "давай-дальше.1.mp3",
        "давай-дальше.2.mp3",
        "следуй-за-мной.1.mp3",
        "здесь.1.mp3",
        "нашел.1.mp3",
        "лежать.1.mp3",
    } <= reused

    slot_rows = [r for r in rows if r["kind"] == "slot"]
    callout_rows = [r for r in rows if r["kind"] == "callout"]
    assert len({r["event_ids"] for r in slot_rows}) == 113
    assert len({r["event_ids"] for r in callout_rows}) == 37
    for r in rows:
        assert r["prefix"] == cfg.prefix
        ev = r["event_ids"]
        assert ev, r["source_file"]  # shipped takes name exactly one event (D184)
        assert EVENT_NAME.fullmatch(ev), f"invalid event name {ev!r}"
        assert not ev.isdigit()

    # every event deal is unique: one pool per event name, no leftovers
    redirected = {r["event_ids"] for r in rows}
    assert len(redirected) == 150
    assert "l02x_sin" in redirected
    for retired in ("l01x_plu", "l02x_plu", "l03x_plu", "f41_sin", "f41_plu"):
        assert retired not in redirected
    assert "g51" in redirected

    # the kill-crew pools keep every recorded take
    pools = ledger.pools(rows)
    assert {ev: len(pools[ev]) for ev in
            ("g30", "g30x_any", "g31x_any", "g32x_any", "g33x_any", "g35x_any", "g36x_any")} == {
                "g30": 7, "g30x_any": 7, "g31x_any": 3, "g32x_any": 5,
                "g33x_any": 5, "g35x_any": 4, "g36x_any": 6,
            }

    # teammate calls keep their named takes
    assert {r["clip_text"] for r in rows if r["event_ids"] == "f21ab_sin"} == {
        "Лоусон!", "Сисястая мамка!"}
    assert {r["clip_text"] for r in rows if r["event_ids"] == "f21d_sin"} == {
        "Аривус!", "Белый!"}


def test_hila_whisper_report_is_recorded_per_take():
    picks = hila.load_picks()
    assert sum(len(v) for v in picks.values()) == 520
    homophones = {
        ("f13d_sin", "2"): "Arivus!", ("f13d_sin", "4"): "Arivus!",
        ("f13w_sin", "3"): "Geralt!",
        ("f21d_sin", "4"): "Arivus!", ("f21d_sin", "7"): "Arivus!",
        ("f21w_sin", "6"): "Geralt!",
        ("f30x_any", "1"): "Dozer spotted!", ("f30x_any", "2"): "Dozer!",
        ("f30x_any", "3"): "Dozer!", ("f30x_any", "4"): "Dozer spotted!",
        ("f30x_any", "5"): "Dozer spotted!", ("f30x_any", "6"): "It's Dozer!",
        ("f30x_any", "7"): "It's Dozer!",
        ("f30y_any", "1"): "Dozer spotted!", ("f30y_any", "2"): "Dozer!",
        ("f30y_any", "3"): "Dozer spotted!", ("f30y_any", "4"): "It's Dozer!",
        ("f31x_any", "4"): "Shield!", ("f31x_any", "5"): "Shield!",
        ("f31y_any", "3"): "Shield!",
        ("f32x_any", "2"): "TASER!", ("f32x_any", "3"): "TASER!",
        ("f32x_any", "4"): "Taser spotted!", ("f32x_any", "5"): "Taser spotted!",
        ("f32y_any", "2"): "TASER!", ("f32y_any", "3"): "Taser spotted!",
        ("f33x_any", "1"): "It's Cloaker!", ("f33x_any", "2"): "It's Cloaker!",
        ("f33x_any", "3"): "It's Cloaker!", ("f33x_any", "4"): "Cloaker spotted!",
        ("f33x_any", "5"): "Cloaker spotted!",
        ("f33y_any", "1"): "It's Cloaker!", ("f33y_any", "2"): "Cloaker spotted!",
        ("f33y_any", "3"): "Cloaker spotted!",
        ("f34x_any", "4"): "Sniper! Be careful!",
        ("f37_any", "1"): "Guard, over there!",
        ("f44x_any", "1"): "Turret! Dead ahead!",
        ("g30", "1"): "Dozer neutralized!", ("g30", "3"): "Fat ass is down!",
        ("g30", "4"): "You said you were tough. So why are you on the floor, Dozer?",
        ("g30x_any", "1"): "Dozer neutralized!", ("g30x_any", "3"): "Fat ass is down!",
        ("g30x_any", "4"): "You said you were tough. So why are you on the floor, Dozer?",
        ("g32x_any", "1"): "Taser down!", ("g32x_any", "2"): "Taser down!",
        ("g32x_any", "3"): "Taser down!", ("g32x_any", "4"): "One less Taser!",
        ("g33x_any", "1"): "Cloaker neutralized!",
        ("g33x_any", "2"): "Eat my ass, Cloaker!",
        ("g35x_any", "2"): "The sniper is fucked!",
        ("l03x_sin", "1"): "Cuffs! Now!",
        ("s09c", "4"): "Last chance!",
    }
    for pk, takes_ in picks.items():
        for take_index, row in enumerate(takes_, 1):
            key = (pk, str(take_index))
            heard = row["whisper_transcript"]
            assert not row["clip_text"].startswith("(Mira TTS take"), key
            assert row["clip_text"] == homophones.get(key, heard), key

    mission_table = ledger.pools(
        [r for r in ledger.rows_of(hila.CONFIG)
         if r["bank"] == "robbers_mission_gen" and r["kind"] != "callout"])
    assert sum(len(v) for v in mission_table.values()) == 111
    assert len(mission_table) == 62
    mis_homophones = {
        ("p31", "1"): "Stop them! They're taking our loot!",
        ("p41", "2"): "Chopper!",
        ("v04", "1"): "Our ride's here!",
        ("v09", "1"): "On to the next one!",
        ("v10", "1"): "Got the keycard!",
        ("v11", "1"): "Got the keycard!", ("v11", "2"): "Get the keycard!",
        ("v12", "1"): "Keycard worked!",
        ("v26", "1"): "Our ride's here!",
        ("v34", "1"): "Listen up! This is a robbery! We'll harm no one! We're after the bank's "
                      "money, not yours! Your money is insured by the federal government! "
                      "You're not gonna lose a dime, you hear? Don't try to be a hero!",
        ("v35", "1"): "Bain!",
    }
    for pk, takes_ in mission_table.items():
        for take_index, row in enumerate(takes_, 1):
            key = (pk, str(take_index))
            assert row["clip_text"] == mis_homophones.get(key, row["whisper_transcript"]), key


def test_the_event_table_has_one_row_per_pool():
    pools = list(takes.load_pool_events())
    assert len(pools) == len(set(pools))


def test_direct_callouts_survive_blank_maps_without_mission_id_aliases():
    """D179: every `regular_vox` row's `event_ids` cell is a claim — a direct callout keeps
    its own cut's claim, mission-callout takes included; keys are event names (one row per
    event, D184), and an empty claim set is simply absent."""
    pools = takes.load_pool_events()
    # Event-keyed: keys are events; a direct callout keeps its claim.
    assert pools["v24"] == ["v24"]
    assert pools["p32"] == ["p32"]
    assert pools["l01x_sin"] == ["l01x_sin"]
    assert pools["f03a_sin"] == ["f03a_sin"]
    assert pools["v23"] == ["v23"]  # the mission-callout drill take claims its event too
    assert "f21ab_sin" in pools
    assert not [pk for pk in pools if " " in pk]
    assert not [pk for pk in pools if pk.startswith("mission.")]


def test_pool_event_loader_reads_only_the_trusted_event_claims(tmp_path):
    def row(heister, kind="id", event_ids="", source_file="", cut_line="",
            bank="regular_vox"):
        result = {field: "" for field in ledger.FIELDS}
        result.update(heister=heister, bank=bank, kind=kind,
                      event_ids=event_ids, source_file=source_file,
                      cut_line=cut_line)
        return result

    rows = [
        row("Hila", cut_line="shared.empty"),
        row("Hoxton", event_ids="g99", cut_line="shared.empty"),
        row("Hoxton", "slot", event_ids="g98", cut_line="shared.empty"),
        row("Hoxton", "callout", event_ids="v23",
            source_file="mission.drill_done.1.mp3", cut_line="The drill is done!"),
        row("Hoxton", "callout", event_ids="v57",
            source_file="callout.direct.1.mp3", cut_line="Direct callout."),
        row("Hoxton", event_ids="g23"),
        row("Hila", cut_line="No calls."),
        row("Hoxton", event_ids="g27", cut_line="No calls."),
        row("Hila", bank="robbers_mission_gen", event_ids="v99",
            cut_line="Mission only."),
    ]
    path = tmp_path / "voices.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ledger.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    loaded = takes.load_pool_events(path)
    assert loaded["g99"] == ["g99"]
    assert loaded["g98"] == ["g98"]
    assert loaded["v23"] == ["v23"]  # every regular_vox row's claim counts (events only)
    assert loaded["v57"] == ["v57"]  # a direct callout keeps its claim
    assert loaded["g23"] == ["g23"]  # a cut-less row pools under its trusted event
    assert loaded["g27"] == ["g27"]  # eventless rows claim nothing; the evented row does
    assert "v99" not in loaded         # the mission bank is not shared


def test_a_redirect_event_is_claimed_by_one_group_only():
    """D179/D184: every live fallback event maps to exactly one fallback pool — its own —
    and the scoped f48x_any family never claims a regular redirect (its ids answer the
    event directly; only the strict rb21+assault redirect reshapes it)."""
    all_rows = ledger.read_ledger(ROOT / "voice_lines_vox/voices.csv")
    rows = [r for r in all_rows
            if r["heister"] == "Hila" and r["bank"] == "regular_vox"]
    skip = set(hila.CONFIG.beardlib_skip_events)
    claims: dict[str, str] = {}
    for row in rows:
        if ledger.route_of(row) != "hybrid" or not row["event_ids"]:
            continue
        ev = row["event_ids"]
        assert "|" not in ev, ev  # one row per event
        if ev in skip:
            continue
        assert claims.setdefault(ev, ev) == ev, f"{ev} claimed twice"
    assert len(claims) == 13
    scoped = {redir.event for redir in hila.CONFIG.beardlib_event_redirects}
    # the scoped family's own event space never collides with a regular fallback
    assert scoped == {"f48x_any"}
    assert claims.keys().isdisjoint(scoped)


def test_event_ids_are_wwise_event_names_not_voice_line_ids():
    cuts = hila.load_cuts()
    hila_ids = {r["id"] for r in cuts}
    ids = [ev for evs in takes.load_pool_events().values() for ev in evs]
    assert ids
    assert [ev for ev in ids if not EVENT_NAME.fullmatch(ev)] == []
    assert [ev for ev in ids if ev.isdigit()] == []
    assert [ev for ev in ids if ev in hila_ids] == []


def test_geralt_drill_events_follow_their_game_phase():
    rows = _take_rows("geralt")
    assert {r["event_ids"] for r in rows
            if r["clip_text"] in ("Сверлим", "Сверлим!")} == {"g21"}
    assert {r["event_ids"] for r in rows
            if r["source_file"] == "отремонтируй.1.mp3"} == {"d04_sin"}
    done = {r["event_ids"] for r in rows if r["source_file"] in ("готово.1.mp3", "готово.2.mp3")}
    assert done == {"g22", "v07", "v23"}

    root = ET.fromstring(geralt.render_main_xml(beardlib.take_dicts(geralt.CONFIG)))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    # event-keyed pools (D184): each event redirects to its own pool
    assert redirects["g21"] == ("g21", "rb16")
    assert redirects["d04_sin"] == ("d04_sin", "rb16")
    assert redirects["g22"] == ("g22", "rb16")
    assert redirects["v07"] == ("v07", "rb16")
    assert redirects["v23"] == ("v23", "rb16")


def test_rust_direct_callouts_keep_their_beardlib_routes():
    root = ET.fromstring(geralt.render_main_xml(beardlib.take_dicts(geralt.CONFIG)))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    expected = {
        "v14": 2, "v39": 1, "v11": 1, "v09": 3,
        "p28": 3, "v22": 3, "v56": 1, "v50": 3,
    }
    for event, n_takes in expected.items():
        assert redirects[event] == (event, "rb16"), event
        pool = root.find(f"./Sounds/random[@id='{event}']")
        if n_takes == 1:
            assert pool is None, event
        else:
            assert len(pool.findall("sound")) == n_takes, event


def test_geralt_hostage_pools_include_all_recorded_takes():
    rows = _take_rows("geralt")
    root = ET.fromstring(geralt.render_main_xml(beardlib.take_dicts(geralt.CONFIG)))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}

    assert redirects["f40_any"] == ("f40_any", "rb16")
    assert redirects["f38_any"] == ("f38_any", "rb16")
    for event in ("f21a_sin", "f21c_sin", "f21b_sin", "f21l_sin", "f21m_sin",
                  "f21n_sin", "f21o_sin", "f21p_sin", "f21q_sin", "f21r_sin",
                  "f21s_sin", "f21t_sin", "f21u_sin", "f21v_sin", "f21x_sin",
                  "f21y_sin", "f21z_sin", "f21ac_sin", "f21aa_sin"):
        assert redirects[event] == (event, "rb16"), event
    assert redirects["f41_any"] == ("f41_any", "rb16")

    # event-less exclusions claim nothing and pool nowhere
    assert not [r for r in rows if r["source_file"] == "дверь-заперта.1.mp3"]
    assert not [r for r in rows if r["source_file"] == "мешки-тут.1.mp3"]
    threat_pools = {
        "f03b_any": ["лежать.1.mp3"],
        "f03a_sin": ["а-ну-лежать-быстро.1.mp3", "живо-на-землю-блять.1.mp3",
                     "лежать-блять.1.mp3", "лежать.1.mp3", "лежать.2.mp3",
                     "морды-в-пол-живо.1.mp3", "на-землю.1.mp3"],
        "g27": ["а-ты-чё-уставился-на-землю-я-сказал.1.mp3", "никому-не-вставать.1.mp3",
                "смотрите-за-гражданскими-чтобы-без-хуйни.1.mp3",
                "шевельнёшься-пристрелю-нахуй.1.mp3"],
    }
    for event, sources in threat_pools.items():
        assert redirects[event] == (event, "rb16")
        pool = root.find(f"./Sounds/random[@id='{event}']")
        if len(sources) == 1:
            # a single-take pool ships its one sound directly, with no <random> pool
            # (f03b_any keeps only the «ЛЕЖАТЬ!» take).
            assert pool is None, event
            assert root.find(f"./Sounds/sound[@id='{event}']") is not None, event
            continue
        assert pool is not None, event
        assert sorted(node.attrib["id"] for node in pool.findall("sound")) == sorted(
            f"{event}_{i}" for i in range(1, len(sources) + 1)
        ), event


def test_the_clover_call_is_the_generic_hey_you_not_a_named_callout():
    clover = [r for r in hila.load_cuts() if "Clover" in r["hila_speech"]]
    # one row per event (D184): the shared-claim rows split across their events
    assert len(clover) == 12
    assert {r["event_ids"] for r in clover} == {"f21n_sin", "f13n_sin"}
    assert {r["cut_line"] for r in clover} == {"Hey, you."}
    picks = hila.load_picks()
    hey_pools = {r["event_ids"] for r in clover} & set(picks)
    assert not [r for pk in hey_pools for r in picks[pk] if "Lira" in (r["clip_text"] or "")]
    assert "f21n_sin" in takes.load_pool_events()["f21n_sin"]


def test_a_take_answers_the_event_its_row_names():
    rows = _take_rows("geralt")
    assert {r["clip_text"] for r in rows if r["event_ids"] == "p27"} == {"Доставлено!"}
    assert {r["clip_text"] for r in rows if r["event_ids"] == "p28"} == {
        "Это всё!", "Это все сумки!"}
    assert {r["clip_text"] for r in rows if r["event_ids"] == "v22"} == {
        "Это всё!", "Это все сумки!"}
    moved = {r["clip_text"] for r in rows if r["event_ids"] == "v51"}
    assert {"Хватай это всё!", "Хватай это дерьмо!", "Вынесем это дерьмо!"} <= moved

    for row in rows:
        if row["event_ids"] in ("p27", "p28", "v22", "v51"):
            assert "|" not in row["event_ids"], row["source_file"]
            assert row["kind"] == ("slot" if row["event_ids"] == "p27" else "callout"), \
                (row["event_ids"], row["kind"])


def test_a_duplicate_take_is_not_a_mis_file_and_must_not_be_dropped():
    rows = [r for r in ledger.rows_of(hila.CONFIG) if r["kind"] != "callout"]
    by_source: dict[str, set[str]] = {}
    for row in rows:
        if row["source_file"]:
            by_source.setdefault(row["source_file"], set()).add(row["event_ids"])
    shared = {src: evs for src, evs in by_source.items() if len(evs) > 1}
    # one row per event: one recording legitimately answers several events
    # (aliases of the same moment), so shared sources are common — and kept.
    assert len(shared) == 156
    assert by_source["move-it.1.mp3"] == {"f40_any", "g18", "g09"}
    assert by_source["i-can-take-on-the-whole-squad.1.mp3"] == {"a01x_any", "g50", "g90"}
    assert by_source["well-lets-show-them-what-were-capable-of.1.mp3"] == {"g67", "g70", "g90"}


def test_g27_and_g41x_keep_sheet_backed_cut_lines():
    pool_events = takes.load_pool_events()
    assert pool_events["g26"] == ["g26"]
    assert pool_events["g27"] == ["g27"]
    assert pool_events["g41x_any"] == ["g41x_any"]

    rows = ledger.read_ledger(ROOT / "voice_lines_vox/voices.csv")
    rust_by_event = {r["event_ids"]: r["cut_line"] for r in rows
                     if r["heister"] == "Rust" and r["event_ids"] and r["cut_line"]}
    hila_by_event: dict[str, str] = {}
    for r in rows:
        if r["heister"] != "Hila" or r["bank"] != "regular_vox" or not r["cut_line"]:
            continue
        if r["event_ids"]:
            hila_by_event.setdefault(r["event_ids"], r["cut_line"])
    assert rust_by_event["g27"] == "Watch the civilians."
    assert hila_by_event["g41x_any"] == "Flashbang!"


def test_the_inspire_surge_take_is_not_a_revive_hold():
    rows = [r for r in ledger.rows_of(hila.CONFIG)
            if r["kind"] != "callout" and r["event_ids"]]
    surge = [r["clip_text"] for r in rows if r["cut_line"] == "On your feet."]
    assert "Get up and walk it off, you cry baby!" in surge
    assert any(r["event_ids"] == "f36x_any" for r in rows
               if r["cut_line"] == "On your feet.")
    holds = [r for r in rows if r["cut_line"] == "Hang tight."]
    assert not any("Pull yourself together" in r["clip_text"] for r in holds)
    # One distinct clip, projected once per event pool it answers.
    assert {r["clip_text"] for r in holds} == {"Hold position.", "Hold on!", "Hang tight!"}
    assert len({r["source_file"] for r in holds}) == 4


def test_the_old_exclusions_hold_no_stealth_shouts_and_no_svinopass():
    """Wrong-moment takes stay event-less rows: routing works off `event_ids` only, so a
    take with no claim ships nowhere (the recording may still ship under its own moment's
    events, e.g. «Давай дальше!» in the move-order pools)."""
    excluded = {
        # «Прочь!» (away!) on the move order; the pool keeps «Давай же!»
        "прочь.1.mp3": (1, []),
        # keep-moving line on get-ready; no get-ready take exists
        "давай-дальше.1.mp3": (1, ["g12", "g13", "g17", "g19", "p12", "p13", "p15"]),
        "давай-дальше.2.mp3": (1, ["g12", "g13", "g17", "g19", "p12", "p13", "p15"]),
        # pep talk on the help-up calls; it ships under the want-fight events
        "давай-делай-что-нужно.1.mp3": (1, ["s05a_sin"]),
        # loud shout on the stealth-adjacent bodybag event
        "мешки-тут.1.mp3": (1, []),
        # announces a locked door on the open-the-door order
        "дверь-заперта.1.mp3": (1, []),
        # assault threat on f03b_any ("And don't move!"); «ЛЕЖАТЬ!» ships instead
        "сейчас-тут-все-пизды-получат.1.mp3": (1, []),
        # kneel-stage (l02x_sin) line on the cop_hands call; it ships under l02x_sin
        "сдавайся-или-пристрелю.1.mp3": (1, ["l02x_sin"]),
        # names the drill on d04_sin (thermal lance jammed); the generic repair take ships
        "с-дрелью-нужно-что-то-сделать.1.mp3": (1, []),
    }
    with geralt.CONFIG.takes_csv.open(newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["heister"] == "Rust"]
    for source, (n_eventless, shipped_events) in excluded.items():
        hits = [r for r in rows if r["source_file"] == source]
        assert hits, f"excluded recording missing from the ledger: {source}"
        evless = [r for r in hits if not r["event_ids"]]
        assert len(evless) == n_eventless, source
        for r in evless:
            assert r["state"] in {"left vanilla (unwritten)",
                                  "recorded (stream take pool)",
                                  "event-less (unshipped)",
                                  "recorded (no event, unshipped)"}, (source, r["state"])
            assert not ledger.route_of(r), source
        assert sorted({r["event_ids"] for r in hits if r["event_ids"]}) == shipped_events, source

    text = (ROOT / "voice_lines_vox" / "voices.csv").read_text(encoding="utf-8-sig").lower()
    assert "свинопас" not in text, "voices.csv carries the свинопасс line"
    assert "geralt voice (payday 2)" not in text, \
        "voices.csv sources the superseded GERALT VOICE archive"


def test_phrase_and_bank_evidence_keep_their_destination_event_pool():
    with CONFIGS["arivus"].takes_csv.open(newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f)
                if r["kind"] == "id" and r["heister"] == "Hoxton" and r["bank"] == "regular_vox"]
    merged = ledger.merge_id_rows(rows)
    phrase_rows = [r for r in merged.values()
                   if r["event_ids"] in {"g17", "g09", "p14|p16"}
                   and r["en"] in {"Time to go", "Time to go!", "Hurry",
                                   "Move", "Move it", "Move it!"}]
    assert len(phrase_rows) == 5, sorted(r["stream_id"] for r in phrase_rows)
    for r in phrase_rows:
        want = {
            "Time to go": "g17",
            "Time to go!": "g17",
            "Hurry": "g09",
            "Move": "p14|p16",
            "Move it": "p14|p16",
            "Move it!": "p14|p16",
        }[r["en"]]
        assert r["event_ids"] == want, r["stream_id"]
        if r["event_ids"] == "g17":
            assert ledger.route_of(r) == "" and r["state"] == "left vanilla (unwritten)"
