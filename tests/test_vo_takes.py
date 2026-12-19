"""The takes-table contract, for every VO mod's projection.

Every takes table projection starts with the same 13 core columns — 9 authoring columns
(`pool_key, kind, take_index, source_file, t_start, t_end, splits, cut_line,
clip_text`) plus 4 shipped-clip Whisper columns (`duration_s,
whisper_transcript, avg_logprob, no_speech_prob`) — and BeardLib packs extend it with the 5 routing
columns (`prefix, sound_id, group_id, ogg_name, event_ids`). A pool may carry
several takes (`take_index` 1..N, gapless, in row order); the builders cycle
them for variety.
"""
from __future__ import annotations

import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import geralt, hila, ledger, takes  # noqa: E402
from vo.mods import CONFIGS  # noqa: E402

#: a Wwise event name: lowercase, no spaces, may carry a `_sin`/`_plu`/`_any` suffix
EVENT_NAME = re.compile(r"[a-z][a-z0-9_]*")

#: per-mod takes-table facts the suite pins (rows / pools / multi-take pools)
EXPECT = {
    "arivus": {
        "rows": 191,
        "pools_count": 64,
        "pools": {
            "a01x_any|p01": 3, "d01x_sin|d02x_sin": 2, "d05": 3, "dsp_radio_checking_1": 4,
            "f03a_sin|f03a_plu|f02x_sin|f02x_plu|f02b_sin": 11, "f03b_any": 4,
            "f11a_sin|f11c_sin|f11b_sin|f11l_sin|f11m_sin|f11d_sin|f11n_sin|f11o_sin|f11p_sin|f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11w_sin|f11x_sin|f11y_sin|f11z_sin|f11ac_sin|f11aa_sin|f11ab_sin|f11e_plu": 2,
            "f13a_sin|f13c_sin|f13b_sin|f13l_sin|f13m_sin|f13d_sin|f13n_sin|f13o_sin|f13p_sin|f13q_sin|f13r_sin|f13s_sin|f13t_sin|f13u_sin|f13v_sin|f13w_sin|f13x_sin|f13y_sin|f13z_sin|f13ac_sin|f13aa_sin|f13ab_sin": 4,
            "f21w_sin": 4, "f30x_any|f30y_any": 5, "f31x_any|f31y_any": 3,
            "f32x_any|f32y_any": 4, "f33x_any|f33y_any": 3, "f34x_any|f34y_any": 2,
            "f37_any": 2, "f38_any": 2, "f39_any": 5, "f40_any": 2, "f44x_any": 4, "f46x_any": 2,
            "f47x_any": 4, "g01|g06|g20": 2, "g02|g05": 2, "g03": 2, "g04": 2, "g08": 2,
            "g09": 3, "g10": 4, "g12|g19": 2, "g14|g92|v04": 5, "g16": 2, "g18": 2,
            "g24|v08": 3, "g26|s32x_sin|g27": 2, "g27": 2, "g29|g60": 2, "g30x_any": 4,
            "g31x_any": 4, "g32x_any": 4, "g33x_any": 4, "g35x_any": 4, "g36x_any": 4,
            "g50|p23": 3, "g81x_plu": 3, "l01x_sin": 10, "l02x_sin": 3, "p06|r01x_sin": 8,
            "p14|p16": 2, "p22|g70|p05": 2, "p24|g51": 2, "r02a_sin": 2, "s01x_plu": 3,
            "s02x_plu": 2, "s05x_sin|s05b_sin": 3, "s09c": 2, "whistling_attention|f41_any": 2,
        },
    },
    "hila": {
        "rows": 200,
        "pools_count": 87,
        "pools": {
            "bri_14|bri_29": 2, "d03_plu|d04_plu": 2, "d05": 2, "dsp_radio_checking_1": 2,
            "f03a_sin|f03a_plu|f02x_sin|f02x_plu|f02b_sin": 5, "f03b_any": 2,
            "f21d_sin": 3, "f21w_sin": 2, "f30x_any|f30y_any": 7, "f31x_any|f31y_any": 5,
            "f32x_any|f32y_any": 5, "f33x_any|f33y_any": 5, "f34x_any|f34y_any": 5,
            "f36x_any": 3, "f38_any": 2, "f39_any": 2, "f46x_any": 2,
            "f47x_any": 2, "g01|g06|g20": 2, "g02|g05": 3, "g03": 2, "g04": 2, "g10": 3,
            "g11": 3, "g12|g19": 2, "g13|g17": 6, "g14|g92|v04": 3, "g15": 2, "g16": 4,
            "g18": 4, "g21": 3, "g24|v08": 3, "g25": 2, "g26|s32x_sin": 3, "g29|g60": 2,
            "g30x_any": 4, "g31x_any": 2, "g32x_any": 4, "g33x_any": 2, "g35x_any": 2,
            "g36x_any": 3, "g41x_any": 2, "g43": 4, "g50|p23": 2, "g80x_plu": 2,
            "g81x_plu": 2, "g90": 2, "l01x_sin": 2, "p06|r01x_sin": 3, "p19": 5, "p24|g51": 5,
            "p27": 2, "r02a_sin": 4, "s05x_sin|s05b_sin": 3, "s07x_sin": 2, "v32": 4,
            "whistling_attention|f41_any": 2,
        },
    },
    "geralt": {
        "rows": 200,
        "pools_count": 66,
        "pools": {
            "geralt_assault_incoming": 3, "geralt_assault_ready": 2, "geralt_assault_retreat": 2,
            "geralt_civ_dontmove": 5, "geralt_civ_down": 4, "geralt_civ_watch": 4,
            "geralt_cop_cuffs": 2, "geralt_cop_hands": 5, "geralt_curse_shit": 5,
            "geralt_inspire_faster": 2, "geralt_inspire_move": 2, "geralt_kill_cloaker": 5,
            "geralt_kill_dozer": 7, "geralt_kill_medic": 6, "geralt_kill_shield": 3,
            "geralt_kill_sniper": 4, "geralt_kill_taser": 5, "geralt_mark_camera": 3,
            "geralt_mark_guard": 3, "geralt_mask_go": 4, "geralt_move_generic": 2,
            "geralt_move_go": 2, "geralt_move_hold": 2, "geralt_move_in": 2,
            "geralt_move_left": 2, "geralt_move_right": 2, "geralt_move_up": 2,
            "geralt_pager_clear": 5, "geralt_spot_generic": 2, "geralt_spot_place": 3,
            "geralt_tech_comp": 2, "geralt_tech_drilling": 2, "geralt_tech_fix": 2,
            "geralt_win_generic": 4,
        },
    },
}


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


def test_hila_and_geralt_project_onto_their_route_schemas():
    assert list(takes.load_takes(hila.CONFIG.takes_csv).rows[0])[:len(takes.CORE_SCHEMA)] \
        == takes.CORE_SCHEMA
    geralt_rows = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True).rows
    assert list(geralt_rows[0])[:len(takes.BEARDLIB_SCHEMA)] == takes.BEARDLIB_SCHEMA


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_row_pool_and_take_counts(mod):
    table = takes.load_takes(CONFIGS[mod].takes_csv,
                             bank="char_rust" if mod == "geralt" else None,
                             heister=CONFIGS[mod].heister)
    want = EXPECT[mod]
    assert len(table.rows) == want["rows"]
    assert len(table.by_pool) == want["pools_count"]
    assert sum(len(v) for v in table.by_pool.values()) + len(table.callouts) == want["rows"]
    pools = {pk: len(v) for pk, v in table.by_pool.items() if len(v) > 1}
    assert pools == want["pools"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_take_index_is_gapless_per_pool_in_row_order(mod):
    table = takes.load_takes(CONFIGS[mod].takes_csv, beardlib=(mod == "geralt"))
    for row in table.rows:
        if row["kind"] != "slot":
            continue
        take = table.by_pool[row["pool_key"]][int(row["take_index"]) - 1]
        assert take["source_file"] == row["source_file"]
        assert take["t_start"] == row["t_start"] and take["t_end"] == row["t_end"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_a_take_window_is_a_positive_window(mod):
    table = takes.load_takes(CONFIGS[mod].takes_csv, beardlib=(mod == "geralt"))
    for row in table.rows:
        pk = row["pool_key"]
        ranges = takes.parse_splits(row.get("splits") or "")
        if ranges:
            assert len(ranges) > 1, pk
            assert all(0.0 <= a < b for a, b in ranges), pk
            assert ranges == sorted(ranges), pk
            start, end = ranges[0][0], ranges[-1][1]
        else:
            start, end = float(row["t_start"]), float(row["t_end"])
            assert 0.0 <= start < end, pk
        assert 0.0 <= start < end, pk


def test_hila_rows_join_the_shared_event_table():
    events = takes.load_pool_events()
    picks = hila.load_picks()
    rows = takes.load_takes(hila.CONFIG.takes_csv).rows
    assert not takes.load_takes(hila.CONFIG.takes_csv).callouts
    for row in rows:
        assert row["kind"] == "slot"
        assert row["pool_key"] in events, row["pool_key"]
        if takes.parse_splits(row["splits"]):
            assert row["t_start"] == "" and row["t_end"] == ""
        heard = (sum(b - a for a, b in takes.parse_splits(row["splits"]))
                 if takes.parse_splits(row["splits"])
                 else float(row["t_end"]) - float(row["t_start"]))
        assert heard < 6.0, row["pool_key"]
    assert sum(len(v) for v in picks.values()) == len(rows)


def test_geralt_takes_cover_the_source_folder_and_join_pool_events():
    cfg = geralt.CONFIG
    table = takes.load_takes(cfg.takes_csv, bank="char_rust")
    assert cfg.source_dir.name == "Geralt" and cfg.source_dir.is_dir()
    assert len(table.rows) == 200

    archive_mp3s = {p.name for p in cfg.source_dir.glob("*.mp3")}
    assert len(archive_mp3s) == 188
    table_sources = {r["source_file"] for r in table.rows}
    assert table_sources <= archive_mp3s
    assert archive_mp3s - table_sources == {
        "mission.swat_van.1.SWAT-подкатил.mp3",
    }
    reused = {src for src, n in __import__("collections").Counter(r["source_file"] for r in table.rows).items() if n > 1}
    assert reused == {
        "caution.watch.1.Осторожно.mp3",
        "cop.hands.3.Сдавайся-или-пристрелю.mp3",
        "civ.dontmove.1.ЛЕЖАТЬ.mp3",
        "downed.want_fight.1.Давай!-Делай,-что-нужно.mp3",
        "inspire.run.1.Давай-же.mp3",
        "move.go.1.Давай-дальше.mp3",
        "move.go.2.Давай-дальше.mp3",
        "move.this_way.1.Следуй-за-мной.mp3",
        "spot.place.1.Здесь.mp3",
        "spot.place.2.Нашел.mp3",
    }

    slot_rows = [r for r in table.rows if r["kind"] == "slot"]
    assert len(slot_rows) == 142
    assert len({r["group_id"] for r in slot_rows}) == 66
    assert len(table.callouts) == 58
    assert len({r["group_id"] for r in table.callouts}) == 31

    by_group: dict[str, list[dict]] = {}
    for r in table.rows:
        by_group.setdefault(r["group_id"], []).append(r)
        assert r["prefix"] == cfg.prefix
        evs = [e for e in r["event_ids"].split("|") if e]
        for ev in evs:
            assert EVENT_NAME.fullmatch(ev), f"invalid event name {ev!r}"
            assert not ev.isdigit()

    geralt_extra = {
        "geralt_downed_need_help": ["p45"],
        "geralt_kill_dozer": ["g30"],
        "geralt_mark_turret": ["v45"],
        "geralt_move_go": ["p12", "p13", "p15"],
        "geralt_tech_drill_jam": ["d03_sin"],
        "geralt_tech_generic": ["v52"],
    }
    pool_events = takes.load_pool_events()
    event_to_shared = {tuple(v): v for v in pool_events.values() if v}
    group_events = set()
    for gid in {r["group_id"] for r in slot_rows}:
        primary = by_group[gid][0]
        assert primary["take_index"] == "1"
        if not primary["event_ids"]:
            continue
        assert {r["event_ids"] for r in by_group[gid]} == {primary["event_ids"]}
        group_events.add(("slot", gid, primary["event_ids"]))
    for gid, rows in by_group.items():
        if rows[0]["kind"] == "callout":
            assert len({r["event_ids"] for r in rows}) == 1, gid
            group_events.add(("callout", gid, rows[0]["event_ids"]))
    assert event_to_shared
    redirected = {}
    for _kind, gid, event_ids in group_events:
        for ev in event_ids.split("|"):
            if not ev:
                continue
            assert ev not in redirected, f"duplicate redirect {ev!r}: {redirected.get(ev)} / {gid}"
            redirected[ev] = gid
    assert len(redirected) == 176
    assert redirected["l02x_sin"] == "geralt_cop_kneel"
    for retired in ("l01x_plu", "l02x_plu", "l03x_plu", "f41_sin", "f41_plu"):
        assert retired not in redirected
    assert redirected["g51"] == "geralt_assault_retreat"
    for gid, evs in geralt_extra.items():
        for ev in evs:
            assert redirected[ev] == gid

    assert {gid: len(table.by_pool[gid]) for gid in
            ("geralt_kill_cloaker", "geralt_kill_dozer", "geralt_kill_medic",
             "geralt_kill_shield", "geralt_kill_sniper", "geralt_kill_taser")} == {
                 "geralt_kill_cloaker": 5, "geralt_kill_dozer": 7, "geralt_kill_medic": 6,
                 "geralt_kill_shield": 3, "geralt_kill_sniper": 4, "geralt_kill_taser": 5,
             }

    assert by_group["geralt_call_teammate_hila"][0]["event_ids"] == "f21ab_sin"
    assert by_group["geralt_call_teammate_hoxton"][0]["event_ids"] == "f21d_sin"


def test_hila_whisper_report_is_recorded_per_take():
    picks = hila.load_picks()
    assert sum(len(v) for v in picks.values()) == EXPECT["hila"]["rows"]
    for pk, takes_ in picks.items():
        for take_index, row in enumerate(takes_, 1):
            key = (pk, str(take_index))
            heard = row["whisper_transcript"]
            assert not row["clip_text"].startswith("(Mira TTS take"), key
            homophones = {
                ("f44x_any", "1"): "Turret! Dead ahead!",
                ("f21d_sin", "1"): "Arivus!",
                ("l03x_sin", "1"): "Cuffs! Now!",
                ("g33x_any", "1"): "Cloaker neutralized!",
                ("g30x_any", "1"): "Dozer neutralized!",
                ("g32x_any", "1"): "Taser down!",
                ("g32x_any", "2"): "Taser down!",
                ("g32x_any", "3"): "Taser down!",
                ("f33x_any|f33y_any", "1"): "It's Cloaker!",
                ("f30x_any|f30y_any", "1"): "Dozer spotted!",
                ("f37_any", "1"): "Guard, over there!",
                ("v32", "3"): "Last chance!",
                ("f33x_any|f33y_any", "2"): "It's Cloaker!",
                ("f33x_any|f33y_any", "3"): "It's Cloaker!",
                ("f33x_any|f33y_any", "4"): "Cloaker spotted!",
                ("f33x_any|f33y_any", "5"): "Cloaker spotted!",
                ("f30x_any|f30y_any", "2"): "Dozer!",
                ("f30x_any|f30y_any", "3"): "Dozer!",
                ("f30x_any|f30y_any", "4"): "Dozer spotted!",
                ("f30x_any|f30y_any", "5"): "Dozer spotted!",
                ("f30x_any|f30y_any", "6"): "It's Dozer!",
                ("f30x_any|f30y_any", "7"): "It's Dozer!",
                ("f31x_any|f31y_any", "4"): "Shield!",
                ("f31x_any|f31y_any", "5"): "Shield!",
                ("f34x_any|f34y_any", "4"): "Sniper! Be careful!",
                ("f32x_any|f32y_any", "2"): "TASER!",
                ("f32x_any|f32y_any", "3"): "TASER!",
                ("f32x_any|f32y_any", "4"): "Taser spotted!",
                ("f32x_any|f32y_any", "5"): "Taser spotted!",
                ("f21d_sin", "3"): "Arivus!",
                ("f21w_sin", "2"): "Geralt!",
                ("g33x_any", "2"): "Eat my ass, Cloaker!",
                ("g30x_any", "3"): "Fat ass is down!",
                ("g30x_any", "4"): "You said you were tough. So why are you on the floor, Dozer?",
                ("g35x_any", "2"): "The sniper is fucked!",
                ("g32x_any", "4"): "One less Taser!",
            }
            assert row["clip_text"] == homophones.get(key, heard), key

    mission_table = takes.load_takes(hila.CONFIG.ledger_csv, bank="robbers_mission_gen")
    assert len(mission_table.rows) == 68
    assert len(mission_table.by_pool) == 41
    mis_homophones = {
        ("It's here.", "1"): "Our ride's here!",
        ("Chopper!", "2"): "Chopper!",
        ("Bain?!", "1"): "Bain!",
        ("Listen up, this is a robbery.", "1"): (
            "Listen up! This is a robbery! We'll harm no one! We're after the bank's money, "
            "not yours! Your money is insured by the federal government! You're not gonna "
            "lose a dime, you hear? Don't try to be a hero!"),
        ("Get the keycard!", "1"): "Get the keycard!",
        ("Got the keycard.", "1"): "Got the keycard!",
        ("Keycard worked.", "1"): "Keycard worked!",
        ("Next objective.", "1"): "On to the next one!",
        ("Stop them, they're taking our loot!", "1"): "Stop them! They're taking our loot!",
    }
    for pk, takes_ in mission_table.by_pool.items():
        for take_index, row in enumerate(takes_, 1):
            key = (pk, str(take_index))
            assert row["clip_text"] == mis_homophones.get(key, row["whisper_transcript"]), key


def test_the_event_table_has_one_row_per_pool():
    pools = list(takes.load_pool_events())
    assert len(pools) == len(set(pools))


def test_direct_callouts_survive_blank_maps_without_mission_id_aliases():
    pools = takes.load_pool_events()
    assert pools["v24"] == ["v24"]
    assert pools["g22|v07|v23"] == ["g22", "v07", "v23"]
    assert pools["p32"] == ["p32"]
    assert pools["f21ab_sin"] == ["f21ab_sin"]
    assert pools["No calls."] == [] and pools["Don't."] == []
    assert [pk for pk, events in pools.items() if "v23" in events] == ["g22|v07|v23"]


def test_pool_event_loader_prefers_the_authoritative_take_map(tmp_path):
    def row(heister, kind="id", slot_events="", event_ids="", source_file="", cut_line=""):
        result = {field: "" for field in ledger.FIELDS}
        result.update(heister=heister, bank="regular_vox", kind=kind,
                      slot_event_ids=slot_events, event_ids=event_ids,
                      source_file=source_file, cut_line=cut_line)
        return result

    rows = [
        row("Hila", cut_line="shared.empty"),
        row("Hoxton", slot_events="g99", event_ids="g99", cut_line="shared.empty"),
        row("Hoxton", "slot", "g98", "g98", cut_line="shared.empty"),
        row("Hoxton", "callout", "v23", "v23", source_file="mission.drill_done.1.mp3"),
        row("Hoxton", "callout", "", "v57", source_file="callout.direct.1.mp3"),
        row("Hoxton", slot_events="v57", event_ids="g23"),
        row("Hila", cut_line="No calls."),
        row("Hoxton", slot_events="g27", event_ids="g27", cut_line="No calls."),
    ]
    path = tmp_path / "voices.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ledger.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    loaded = takes.load_pool_events(path)
    assert loaded["shared.empty"] == []
    assert loaded["No calls."] == []
    assert "v23" not in loaded
    assert loaded["v57"] == ["v57"]


def test_an_event_name_is_claimed_by_one_pool_only():
    allowed = {
        ("g26|s32x_sin|g27", "g27"),
        ("g26|s32x_sin", "g26|s32x_sin|g27"),
        ("g26|s32x_sin", "g27"),
    }
    seen = {}
    for pk, ids in takes.load_pool_events().items():
        for ev in ids:
            if ev in seen:
                first, second = seen[ev], pk
                assert tuple(sorted((first, second))) in allowed, \
                    f"{ev} claimed by {first} and {second}"
                continue
            seen[ev] = pk
    assert seen


def test_event_ids_are_wwise_event_names_not_voice_line_ids():
    cuts = hila.load_cuts()
    hila_ids = {r["id"] for r in cuts}
    ids = [ev for evs in takes.load_pool_events().values() for ev in evs]
    assert ids
    assert [ev for ev in ids if not EVENT_NAME.fullmatch(ev)] == []
    assert [ev for ev in ids if ev.isdigit()] == []
    assert [ev for ev in ids if ev in hila_ids] == []


def test_geralt_drill_events_follow_their_game_phase():
    table = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True)
    by_group: dict[str, list[dict]] = {}
    for row in table.rows:
        by_group.setdefault(row["group_id"], []).append(row)

    assert {r["event_ids"] for r in by_group["geralt_tech_drilling"]} == {"g21"}
    assert {r["event_ids"] for r in by_group["geralt_tech_fix"]} == {"d04_sin"}
    assert {r["event_ids"] for r in by_group["geralt_callout_done"]} == {"g22|v07|v23"}

    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    assert redirects["g21"] == ("geralt_tech_drilling", "rb16")
    assert redirects["d04_sin"] == ("geralt_tech_fix", "rb16")
    assert redirects["g22"] == ("geralt_callout_done", "rb16")
    assert redirects["v07"] == ("geralt_callout_done", "rb16")
    assert redirects["v23"] == ("geralt_callout_done", "rb16")


def test_rust_direct_callouts_keep_their_beardlib_routes():
    table = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True)
    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    expected = {
        "geralt_callout_breach": ("v14",),
        "geralt_callout_find_target": ("v39",),
        "geralt_callout_key_pickup": ("v11",),
        "geralt_callout_next_objective": ("v09",),
        "geralt_mission_got_all": ("p28", "v22"),
        "geralt_mission_greeting": ("v56",),
        "geralt_mission_murkies": ("v50",),
    }
    shared = takes.load_pool_events()
    for group, events in expected.items():
        rows = [r for r in table.rows if r["group_id"] == group]
        assert rows and all(tuple(r["event_ids"].split("|")) == events for r in rows)
        assert all(redirects[event] == (group, "rb16") for event in events)
        assert group not in shared


def test_geralt_hostage_pools_include_all_recorded_takes():
    table = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True)
    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}

    assert redirects["f40_any"] == ("geralt_move_this_way", "rb16")
    assert redirects["f38_any"] == ("geralt_move_on_me", "rb16")
    for event in ("f21a_sin", "f21c_sin", "f21b_sin", "f21l_sin", "f21m_sin",
                  "f21n_sin", "f21o_sin", "f21p_sin", "f21q_sin", "f21r_sin",
                  "f21s_sin", "f21t_sin", "f21u_sin", "f21v_sin", "f21x_sin",
                  "f21y_sin", "f21z_sin", "f21ac_sin", "f21aa_sin"):
        assert redirects[event] == ("geralt_move_follow", "rb16")
    assert redirects["f41_any"] == ("geralt_call_teammate_hey_you", "rb16")

    assert "geralt_cop_drop" not in table.by_pool
    assert "geralt_civ_nophone" not in table.by_pool
    threat_groups = {
        "geralt_civ_dontmove": ("f03b_any",),
        "geralt_civ_down": ("f03a_sin", "f03a_plu", "f02x_sin", "f02x_plu", "f02b_sin"),
        "geralt_civ_watch": ("g27",),
    }
    for group_id, events in threat_groups.items():
        rows = table.by_pool[group_id]
        for event in events:
            assert redirects[event] == (group_id, "rb16")
        pool = root.find(f"./Sounds/random[@id='{group_id}']")
        assert pool is not None, group_id
        assert [node.attrib["id"] for node in pool.findall("sound")] == [
            row["sound_id"] for row in rows
        ], group_id


def test_the_clover_call_is_the_generic_hey_you_not_a_named_callout():
    clover = [r for r in hila.load_cuts() if "Clover" in r["hila_speech"]]
    assert len(clover) == 8
    assert {r["slot_event_ids"] for r in clover} == {"whistling_attention|f41_any"}
    assert {r["cut_line"] for r in clover} == {"Hey, you."}
    picks = hila.load_picks()
    assert not [r for r in picks["whistling_attention|f41_any"] if "Lira" in (r["clip_text"] or "")]
    assert "f21n_sin" in takes.load_pool_events()[
        "f21a_sin|f21c_sin|f21b_sin|f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|"
        "f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21x_sin|f21y_sin|f21z_sin|f21ac_sin|f21aa_sin"
    ]


def test_a_take_answers_the_event_its_group_names_not_only_its_pool():
    from vo.pack_slots import MOVES, apply_moves  # noqa: E402

    rows = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True).rows
    confirmed = {r["clip_text"] for r in rows if r["group_id"] == "geralt_loot_secured"}
    assert confirmed == {"Доставлено!"}
    got_all = {r["clip_text"] for r in rows if r["group_id"] == "geralt_mission_got_all"}
    assert got_all == {"Это всё!", "Это все сумки!"}
    moved = {r["clip_text"] for r in rows if r["group_id"] == "geralt_callout_loot_move"}
    assert {"Хватай это всё!", "Хватай это дерьмо!", "Вынесем это дерьмо!"} <= moved

    for row in rows:
        if row["group_id"] in ("geralt_loot_secured", "geralt_mission_got_all", "geralt_callout_loot_move"):
            expected = {
                "geralt_callout_loot_move": "v51",
                "geralt_loot_secured": "p27",
                "geralt_mission_got_all": "p28|v22",
            }[row["group_id"]]
            assert row["event_ids"] == expected, row["source_file"]
            assert row["kind"] == ("slot" if row["group_id"] == "geralt_loot_secured" else "callout")

    live = {(r["group_id"], r["source_file"]) for r in rows}
    for (group_id, source), dest in MOVES["rust_geralt"].items():
        assert (group_id, source) in live or (dest, source) in live, (
            f"declared move names a recording in neither group: {source}"
        )
    assert apply_moves("rust_geralt", [dict(r) for r in rows], takes.load_pool_events()) == 0


def test_a_duplicate_take_is_not_a_mis_file_and_must_not_be_dropped():
    rows = takes.load_takes(hila.CONFIG.takes_csv).rows
    by_source: dict[str, set[str]] = {}
    for row in rows:
        by_source.setdefault(row["source_file"], set()).add(row["pool_key"])
    shared = {src: pools for src, pools in by_source.items() if len(pools) > 1}
    assert len(shared) == 7
    assert {frozenset(v) for v in shared.values()} == {
        frozenset({
            "f11a_sin|f11c_sin|f11b_sin|f11l_sin|f11m_sin|f11d_sin|f11n_sin|f11o_sin|f11p_sin|"
            "f11q_sin|f11r_sin|f11s_sin|f11t_sin|f11u_sin|f11v_sin|f11w_sin|f11x_sin|f11y_sin|"
            "f11z_sin|f11ac_sin|f11aa_sin|f11ab_sin|f11e_plu",
            "s05a_sin",
        }),
        frozenset({"p14|p16", "g09"}),
        frozenset({"f39_any", "g25"}),
        frozenset({"g50|p23", "g90"}),
        frozenset({"p22|g70|p05", "g90"}),
        frozenset({"g67", "i01x_any"}),
    }


def test_g27_and_g41x_keep_sheet_backed_cut_lines():
    pool_events = takes.load_pool_events()
    assert pool_events["g26|s32x_sin|g27"] == ["g26", "s32x_sin", "g27"]
    assert pool_events["g41x_any"] == ["g41x_any"]

    rows = ledger.read_ledger(ROOT / "voice_lines_vox/voices.csv")
    rust_by_gid = {r["group_id"]: r["cut_line"] for r in rows
                   if r["heister"] == "Rust" and r["group_id"] and r["cut_line"]}
    hila_by_sev = {r["slot_event_ids"]: r["cut_line"] for r in rows
                   if r["heister"] == "Hila" and r["bank"] == "regular_vox" and r["cut_line"]}
    assert rust_by_gid["geralt_civ_watch"] == "Watch the civilians."
    assert hila_by_sev["g41x_any"] == "Flashbang!"


def test_the_inspire_surge_take_is_not_a_revive_hold():
    rows = takes.load_takes(hila.CONFIG.takes_csv).rows
    surge = [r["clip_text"] for r in rows if r["pool_key"] == "f36x_any"]
    assert "Get up and walk it off, you cry baby!" in surge
    holds = [r["clip_text"] for r in rows if r["pool_key"] == "r02a_sin"]
    assert not any("Pull yourself together" in t for t in holds)
    assert len(holds) == 4


def test_the_old_exclusions_hold_no_stealth_shouts_and_no_svinopass():
    from vo.pack_slots import EXCLUSIONS

    ledgers = {"rust_geralt": geralt.CONFIG.takes_csv,
               "arivus_hoxton": CONFIGS["arivus"].takes_csv}
    for table, entries in EXCLUSIONS.items():
        with ledgers[table].open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        for (group_id, source), _reason in entries.items():
            hits = [r for r in rows if r["source_file"] == source]
            assert hits, f"{table}: excluded recording missing from the ledger: {source}"
            for r in hits:
                assert r["group_id"] == group_id, (source, r["group_id"])
                assert r["event_ids"] == "", source
                assert r["state"] in {"left vanilla (unwritten)",
                                      "recorded (stream take pool)",
                                      "event-less (unshipped)",
                                      "recorded (no event, unshipped)"}, (source, r["state"])
                assert not ledger.route_of(r), source

    text = (ROOT / "voice_lines_vox" / "voices.csv").read_text(encoding="utf-8-sig").lower()
    assert "свинопас" not in text, "voices.csv carries the свинопасс line"
    assert "geralt voice (payday 2)" not in text, \
        "voices.csv sources the superseded GERALT VOICE archive"


def test_phrase_and_bank_evidence_keep_their_destination_event_pool():
    with CONFIGS["arivus"].takes_csv.open(newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f)
                if r["kind"] == "id" and r["heister"] == "Hoxton" and r["bank"] == "regular_vox"]
    by_stream = {r["stream_id"]: r for r in rows}
    phrase_rows = [r for r in rows
                   if r["slot_event_ids"] in {"g13|g17", "g09", "p14|p16"}
                   and r["whisper_line"] in {"Time to go", "Time to go!", "Hurry",
                                             "Move", "Move it", "Move it!"}]
    assert len(phrase_rows) == 5, sorted(r["stream_id"] for r in phrase_rows)
    for r in phrase_rows:
        want = {
            "Time to go": "g13|g17",
            "Time to go!": "g13|g17",
            "Hurry": "g09",
            "Move": "p14|p16",
            "Move it": "p14|p16",
            "Move it!": "p14|p16",
        }[r["whisper_line"]]
        want_ev = "g17" if want == "g13|g17" else want
        assert (r["slot_event_ids"], r["event_ids"]) == (want, want_ev), r["stream_id"]
        if r["slot_event_ids"] == "g13|g17":
            assert ledger.route_of(r) == "" and r["state"] == "left vanilla (unwritten)"
        else:
            assert ledger.route_of(r) == "stream"
        assert not r["sound_id"] and not r["group_id"] and not r["ogg_name"]

    bank_refiles = {
        "110232256": "f40_any",
        "374392642": "f40_any",
        "60087369": "f40_any",
        "62193481": "f40_any",
        "249376513": "g18",
        "297105486": "g18",
        "362703986": "g18",
        "672427020": "g18",
    }
    for line_id, bank_event in bank_refiles.items():
        row = by_stream[line_id]
        assert row["slot_event_ids"] == bank_event and row["state"] == "shipped (.stream)", row
        assert ledger.route_of(row) == "stream" and row["take_index"] and row["source_file"], row
