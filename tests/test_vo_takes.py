"""The take-pool contract of `voice_lines_vox/voices.csv`, for every VO mod.

The table holds **one row per ``take x event``**: a pool is one event, its
takes are the unique clip specs claiming it (numbered 1..N gapless by
`vo.ledger.pools`, which is what `take_index` records). The counts, window
and Whisper pins below read through a test-local projection that keeps one
representative row per ``(pool, kind, spec)`` — preferring Whisper evidence —
so "takes per pool" stays the readable unit the retired takes table printed.
"""
from __future__ import annotations

import csv
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import geralt, hila, ledger  # noqa: E402
from vo.mods import CONFIGS  # noqa: E402

#: a Wwise event name: lowercase, no spaces, may carry a `_sin`/`_plu`/`_any` suffix
EVENT_NAME = re.compile(r"[a-z][a-z0-9_]*")


def _read_rows() -> list[dict[str, str]]:
    return ledger.read_ledger(ROOT / "voice_lines_vox" / "voices.csv")


def _pool_events() -> dict[str, list[str]]:
    """pool_key -> the events its `regular_vox` rows claim (one row per event)."""
    out: dict[str, list[str]] = {}
    for r in _read_rows():
        if r["bank"] != "regular_vox":
            continue
        pk = ledger.pool_key(r)
        if not pk:
            continue
        bucket = out.setdefault(pk, [])
        for ev in (r["event_ids"] or "").split("|"):
            if ev and ev not in bucket:
                bucket.append(ev)
    return out


def _projection(heister: str, bank: str, *, beardlib: bool = False,
                mission: bool = False) -> list[dict[str, str]]:
    """The bank's deduped take rows — the lens the counts pin.

    Clip rows (`slot`/`callout` outside the stream take pool) compete as
    representatives, else the id rows carrying a take; `id` rows project as
    `kind="slot"` (a stream id's take is the slot it answers). One row per
    ``(pool, kind, clip spec)``, preferring the row with Whisper evidence,
    `pool_key` attached. `beardlib` keeps only event-claiming rows (what a
    `<Sounds>` pack ships); `mission` pools clips and ids together (D181).
    """
    rows = [r for r in _read_rows()
            if r["heister"] == heister and r["bank"] == bank]
    clips = [r for r in rows
             if r["kind"] in ("slot", "callout")
             and r.get("state") != "recorded (stream take pool)"]
    id_rows = [r for r in rows
               if r["kind"] == "id" and (r.get("take_index") or "").strip()]
    projected = clips + id_rows if mission else clips or id_rows
    if beardlib:
        projected = [r for r in projected if (r.get("event_ids") or "").strip()]

    def kind_of(row: dict[str, str]) -> str:
        return row["kind"] if row["kind"] in ("slot", "callout") else "slot"

    best: dict[tuple, tuple[tuple, str, dict]] = {}
    for encounter, r in enumerate(projected):
        pk = ledger.pool_key(r)
        if not pk:
            continue
        spec = (pk, kind_of(r), r["source_file"], r["t_start"], r["t_end"],
                r.get("splits", ""))
        whisper = r.get("whisper_transcript") or ""
        rank = (0 if whisper and whisper == (r.get("clip_text") or "") else
                1 if whisper else 2,
                int(r.get("take_index") or 0), encounter)
        if spec not in best or rank < best[spec][0]:
            best[spec] = (rank, pk, r)
    out: list[dict[str, str]] = []
    for _rank, pk, r in sorted(
            best.values(), key=lambda b: (b[1], kind_of(b[2]),
                                          int(b[2].get("take_index") or 0),
                                          b[0][2])):
        rr = dict(r)
        rr["pool_key"] = pk
        if rr["kind"] not in ("slot", "callout"):
            rr["kind"] = "slot"
        out.append(rr)
    if beardlib:
        names = ledger.beardlib_names(out)
        for rr in out:
            sound_id, ogg_name = names[
                (rr["heister"], rr["pool_key"], (rr.get("take_index") or "").strip())]
            rr["sound_id"] = sound_id
            rr["ogg_name"] = ogg_name
    return out


class _Takes:
    """The projection as the retired takes table shaped it: rows, by_pool, callouts."""

    def __init__(self, rows: list[dict[str, str]]):
        self.rows = rows
        self.callouts = [r for r in rows if r["kind"] == "callout"]
        self.by_pool: dict[str, list[dict[str, str]]] = defaultdict(list)
        for r in rows:
            if r["kind"] != "callout":
                self.by_pool[r["pool_key"]].append(r)
        for pk in self.by_pool:
            self.by_pool[pk].sort(key=lambda r: (int(r.get("take_index") or 0),
                                                 r["source_file"]))


def _takes(mod: str) -> _Takes:
    cfg = CONFIGS[mod]
    bank = "char_rust" if mod == "geralt" else "regular_vox"
    return _Takes(_projection(cfg.heister, bank, beardlib=(mod == "geralt")))


#: per-mod take-pool facts the suite pins (rows / pools / multi-take pools)
EXPECT = {'arivus': {'pools': {'a01x_any': 3,
                      'd01x_sin': 2,
                      'd02x_sin': 2,
                      'd05': 3,
                      'dsp_radio_checking_1': 4,
                      'f02b_sin': 9,
                      'f02x_plu': 8,
                      'f02x_sin': 11,
                      'f03a_plu': 10,
                      'f03a_sin': 12,
                      'f03b_any': 4,
                      'f11a_sin': 2,
                      'f11aa_sin': 2,
                      'f11ab_sin': 2,
                      'f11ac_sin': 2,
                      'f11b_sin': 2,
                      'f11c_sin': 2,
                      'f11d_sin': 2,
                      'f11e_plu': 2,
                      'f11l_sin': 2,
                      'f11m_sin': 2,
                      'f11n_sin': 2,
                      'f11o_sin': 2,
                      'f11p_sin': 2,
                      'f11q_sin': 2,
                      'f11r_sin': 2,
                      'f11s_sin': 2,
                      'f11t_sin': 2,
                      'f11u_sin': 2,
                      'f11v_sin': 2,
                      'f11w_sin': 4,
                      'f11x_sin': 2,
                      'f11y_sin': 2,
                      'f11z_sin': 2,
                      'f13a_sin': 6,
                      'f13aa_sin': 4,
                      'f13ab_sin': 4,
                      'f13ac_sin': 4,
                      'f13b_sin': 6,
                      'f13c_sin': 6,
                      'f13d_sin': 6,
                      'f13l_sin': 6,
                      'f13m_sin': 6,
                      'f13n_sin': 6,
                      'f13o_sin': 6,
                      'f13p_sin': 6,
                      'f13q_sin': 6,
                      'f13r_sin': 6,
                      'f13s_sin': 6,
                      'f13t_sin': 4,
                      'f13u_sin': 4,
                      'f13v_sin': 4,
                      'f13w_sin': 4,
                      'f13x_sin': 4,
                      'f13y_sin': 4,
                      'f13z_sin': 4,
                      'f21a_sin': 4,
                      'f21aa_sin': 4,
                      'f21ab_sin': 2,
                      'f21ac_sin': 4,
                      'f21b_sin': 4,
                      'f21c_sin': 4,
                      'f21d_sin': 4,
                      'f21l_sin': 4,
                      'f21m_sin': 4,
                      'f21n_sin': 4,
                      'f21o_sin': 4,
                      'f21p_sin': 4,
                      'f21q_sin': 4,
                      'f21r_sin': 4,
                      'f21s_sin': 4,
                      'f21t_sin': 4,
                      'f21u_sin': 4,
                      'f21v_sin': 4,
                      'f21w_sin': 6,
                      'f21x_sin': 4,
                      'f21y_sin': 4,
                      'f21z_sin': 4,
                      'f30x_any': 5,
                      'f30y_any': 5,
                      'f31x_any': 3,
                      'f31y_any': 3,
                      'f32x_any': 4,
                      'f32y_any': 3,
                      'f33x_any': 3,
                      'f33y_any': 3,
                      'f34x_any': 2,
                      'f34y_any': 2,
                      'f37_any': 2,
                      'f38_any': 4,
                      'f39_any': 5,
                      'f40_any': 2,
                      'f41_any': 4,
                      'f44x_any': 4,
                      'f46x_any': 2,
                      'f47x_any': 4,
                      'fri_dsp_radio_checking_1': 4,
                      'g01': 2,
                      'g02': 2,
                      'g03': 2,
                      'g04': 2,
                      'g05': 2,
                      'g06': 2,
                      'g08': 2,
                      'g09': 3,
                      'g10': 3,
                      'g12': 2,
                      'g14': 5,
                      'g16': 2,
                      'g18': 2,
                      'g19': 2,
                      'g22': 2,
                      'g24': 3,
                      'g26': 2,
                      'g27': 2,
                      'g30': 4,
                      'g30x_any': 4,
                      'g31x_any': 4,
                      'g32x_any': 4,
                      'g33x_any': 4,
                      'g35x_any': 4,
                      'g36x_any': 4,
                      'g50': 3,
                      'g51': 2,
                      'g70': 2,
                      'g81x_plu': 3,
                      'g92': 4,
                      'l01x_sin': 10,
                      'l02x_sin': 3,
                      'mex_dsp_radio_checking_1': 4,
                      'p14': 2,
                      'p16': 2,
                      'p20': 2,
                      'r01x_sin': 8,
                      'r02a_sin': 2,
                      'r03x_sin': 2,
                      's01x_plu': 3,
                      's02x_plu': 2,
                      's05x_sin': 3,
                      's09c': 2,
                      'v04': 2,
                      'whistling_attention': 4},
            'pools_count': 157,
            'rows': 530},
 'geralt': {'pools': {'a01x_any': 4,
                      'd03_plu': 2,
                      'd04_plu': 2,
                      'dsp_radio_checking_1': 5,
                      'f02b_sin': 7,
                      'f02x_plu': 7,
                      'f02x_sin': 7,
                      'f03a_plu': 7,
                      'f03a_sin': 7,
                      'f37_any': 3,
                      'f39_any': 3,
                      'g02': 2,
                      'g03': 2,
                      'g04': 2,
                      'g05': 2,
                      'g08': 2,
                      'g12': 2,
                      'g13': 2,
                      'g14': 3,
                      'g16': 2,
                      'g17': 2,
                      'g18': 2,
                      'g19': 2,
                      'g21': 2,
                      'g24': 4,
                      'g27': 4,
                      'g29': 5,
                      'g30': 7,
                      'g30x_any': 7,
                      'g31x_any': 3,
                      'g32x_any': 5,
                      'g33x_any': 5,
                      'g35x_any': 4,
                      'g36x_any': 6,
                      'g51': 2,
                      'g60': 5,
                      'g70': 3,
                      'g92': 3,
                      'l01x_sin': 3,
                      'l02x_sin': 2,
                      'l03x_sin': 2,
                      'p01': 4,
                      'p05': 3,
                      'p12': 2,
                      'p13': 2,
                      'p15': 2,
                      'p22': 3,
                      'p24': 2,
                      'v04': 3,
                      'v08': 4,
                      'v32': 2},
            'pools_count': 113,
            'rows': 307},
 'hila': {'pools': {'a01x_any': 3,
                    'd01x_sin': 2,
                    'd02x_sin': 2,
                    'd03_plu': 2,
                    'd05': 3,
                    'dsp_radio_checking_1': 3,
                    'f02b_sin': 3,
                    'f02x_plu': 7,
                    'f02x_sin': 7,
                    'f03a_plu': 7,
                    'f03a_sin': 9,
                    'f03b_any': 5,
                    'f13a_sin': 3,
                    'f13aa_sin': 3,
                    'f13ac_sin': 3,
                    'f13b_sin': 3,
                    'f13c_sin': 3,
                    'f13d_sin': 4,
                    'f13l_sin': 3,
                    'f13m_sin': 3,
                    'f13n_sin': 3,
                    'f13o_sin': 3,
                    'f13p_sin': 3,
                    'f13q_sin': 3,
                    'f13r_sin': 3,
                    'f13s_sin': 3,
                    'f13t_sin': 3,
                    'f13u_sin': 3,
                    'f13v_sin': 3,
                    'f13w_sin': 3,
                    'f13x_sin': 3,
                    'f13y_sin': 3,
                    'f21a_sin': 6,
                    'f21aa_sin': 6,
                    'f21ac_sin': 6,
                    'f21b_sin': 6,
                    'f21c_sin': 6,
                    'f21d_sin': 7,
                    'f21l_sin': 6,
                    'f21m_sin': 6,
                    'f21n_sin': 6,
                    'f21o_sin': 6,
                    'f21p_sin': 6,
                    'f21q_sin': 6,
                    'f21r_sin': 6,
                    'f21s_sin': 6,
                    'f21t_sin': 6,
                    'f21u_sin': 6,
                    'f21v_sin': 6,
                    'f21w_sin': 6,
                    'f21x_sin': 6,
                    'f21y_sin': 6,
                    'f21z_sin': 4,
                    'f30x_any': 7,
                    'f30y_any': 4,
                    'f31x_any': 5,
                    'f31y_any': 3,
                    'f32x_any': 5,
                    'f32y_any': 3,
                    'f33x_any': 5,
                    'f33y_any': 3,
                    'f34x_any': 5,
                    'f34y_any': 3,
                    'f36x_any': 3,
                    'f38_any': 4,
                    'f39_any': 2,
                    'f40_any': 2,
                    'f41_any': 3,
                    'f43_any': 3,
                    'f45x_any': 2,
                    'f46x_any': 2,
                    'f47x_any': 2,
                    'f48x_any': 3,
                    'fri_dsp_radio_checking_1': 3,
                    'g01': 2,
                    'g02': 3,
                    'g03': 2,
                    'g04': 2,
                    'g05': 3,
                    'g06': 4,
                    'g07': 3,
                    'g09': 5,
                    'g10': 3,
                    'g11': 3,
                    'g13': 3,
                    'g14': 3,
                    'g15': 3,
                    'g17': 5,
                    'g18': 2,
                    'g19': 2,
                    'g20': 2,
                    'g21': 3,
                    'g24': 3,
                    'g25': 2,
                    'g26': 3,
                    'g29': 2,
                    'g30': 4,
                    'g30x_any': 4,
                    'g31x_any': 2,
                    'g32x_any': 4,
                    'g33x_any': 2,
                    'g35x_any': 2,
                    'g36x_any': 3,
                    'g41x_any': 2,
                    'g43': 4,
                    'g50': 2,
                    'g51': 5,
                    'g60': 3,
                    'g67': 3,
                    'g80x_plu': 4,
                    'g81x_plu': 2,
                    'g90': 2,
                    'g92': 2,
                    'l01x_sin': 3,
                    'l02x_sin': 2,
                    'mex_dsp_radio_checking_1': 3,
                    'r01x_sin': 5,
                    'r02a_sin': 11,
                    'r03x_sin': 3,
                    's05a_sin': 3,
                    's05b_sin': 3,
                    's05x_sin': 3,
                    's08x_sin': 5,
                    's09a': 5,
                    's09b': 6,
                    's09c': 7},
          'pools_count': 163,
          'rows': 520}}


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
    table = _takes(mod)
    want = EXPECT[mod]
    assert len(table.rows) == want["rows"]
    assert len(table.by_pool) == want["pools_count"]
    assert sum(len(v) for v in table.by_pool.values()) + len(table.callouts) == want["rows"]
    pools = {pk: len(v) for pk, v in table.by_pool.items() if len(v) > 1}
    assert pools == want["pools"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_take_index_addresses_the_event_pool(mod):
    """`take_index` is the row's position in its `(heister, bank, event)` pool."""
    cfg = CONFIGS[mod]
    bank = "char_rust" if mod == "geralt" else "regular_vox"
    rows = [r for r in _read_rows()
            if r["heister"] == cfg.heister and r["bank"] == bank]
    pools = ledger.pools(rows)
    checked = 0
    for r in rows:
        pk = ledger.pool_key(r)
        if not pk or not (r.get("take_index") or "").strip():
            continue
        take = pools[pk][int(r["take_index"]) - 1]
        assert (take["source_file"], take["t_start"], take["t_end"]) == \
            (r["source_file"], r["t_start"], r["t_end"]), (
            f"{mod}:{pk}#{r['take_index']} does not address its own clip")
        checked += 1
    assert checked, "the bank has take rows"


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_a_take_window_is_a_positive_window(mod):
    table = _takes(mod)
    for row in table.rows:
        pk = row["pool_key"]
        ranges = ledger.parse_splits(row.get("splits") or "")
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
    events = _pool_events()
    picks = hila.load_picks()
    table = _takes("hila")
    assert not table.callouts
    for row in table.rows:
        assert row["kind"] == "slot"
        assert row["pool_key"] in events, row["pool_key"]
        splits = row.get("splits") or ""
        if ledger.parse_splits(splits):
            assert row["t_start"] == "" and row["t_end"] == ""
        heard = (sum(b - a for a, b in ledger.parse_splits(splits))
                 if ledger.parse_splits(splits)
                 else float(row["t_end"]) - float(row["t_start"]))
        assert heard < 6.0, row["pool_key"]
    assert sum(len(v) for v in picks.values()) == len(table.rows)


def test_geralt_takes_cover_the_source_folder_and_join_pool_events():
    cfg = geralt.CONFIG
    table = _takes("geralt")
    assert cfg.source_dir.name == "Geralt" and cfg.source_dir.is_dir()
    # Event-keyed projection: only shipped (event-claiming) takes are projected;
    # the event-less excluded takes stay ledger-only inventory.
    assert len(table.rows) == 307

    archive_mp3s = {p.name for p in cfg.source_dir.glob("*.mp3")}
    assert len(archive_mp3s) == 188
    table_sources = {r["source_file"] for r in table.rows}
    assert table_sources <= archive_mp3s
    assert archive_mp3s - table_sources == {
        "swat-подкатил.1.mp3",
        "дверь-заперта.1.mp3",
        "мешки-тут.1.mp3",
        "прочь.1.mp3",
        "сейчас-тут-все-пизды-получат.1.mp3",
        "с-дрелью-нужно-что-то-сделать.1.mp3",
    }
    reused = {src for src, n in Counter(r["source_file"] for r in table.rows).items()
              if n > 1}
    # One recording may answer several events (the row set splits per event) and
    # several groups; all of it is kept, none of it dedropped as a mis-file.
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

    slot_rows = [r for r in table.rows if r["kind"] == "slot"]
    assert len(slot_rows) == 240
    assert len({r["group_id"] for r in slot_rows}) == 63
    assert len(table.callouts) == 67
    assert len({r["group_id"] for r in table.callouts}) == 32

    by_group: dict[str, list[dict]] = {}
    for r in table.rows:
        by_group.setdefault(r["group_id"], []).append(r)
        assert r["prefix"] == cfg.prefix
        evs = [e for e in r["event_ids"].split("|") if e]
        for ev in evs:
            assert EVENT_NAME.fullmatch(ev), f"invalid event name {ev!r}"
            assert not ev.isdigit()

    event_to_shared = {tuple(v): v for v in _pool_events().values() if v}
    redirected: dict[str, str] = {}
    for gid, grows in by_group.items():
        events = sorted({r["event_ids"] for r in grows})
        assert events, gid
        # every take of the group answers every event it claims: the row set
        # split per event carries the same clip specs in each event.
        spec_sets = {
            frozenset((r["source_file"], r["t_start"], r["t_end"])
                      for r in grows if r["event_ids"] == ev)
            for ev in events
        }
        assert len(spec_sets) == 1, (gid, events)
        for ev in events:
            assert ev not in redirected, \
                f"duplicate redirect {ev!r}: {redirected.get(ev)} / {gid}"
            redirected[ev] = gid
    assert event_to_shared
    assert len(redirected) == 150
    assert redirected["l02x_sin"] == "geralt_cop_kneel"
    for retired in ("l01x_plu", "l02x_plu", "l03x_plu", "f41_sin", "f41_plu"):
        assert retired not in redirected
    assert redirected["g51"] == "geralt_assault_retreat"
    geralt_extra = {
        "geralt_kill_dozer": ["g30"],
        "geralt_mark_turret": ["v45"],
        "geralt_move_go": ["p12", "p13", "p15"],
        "geralt_tech_drill_jam": ["d03_sin"],
        "geralt_tech_generic": ["v52"],
    }
    for gid, evs in geralt_extra.items():
        for ev in evs:
            assert redirected[ev] == gid

    # the kill pools keep their take counts (one clip spec per take; dozer
    # answers both g30 and g30x with its seven takes).
    assert {gid: len({(r["source_file"], r["t_start"], r["t_end"])
                      for r in table.rows if r["group_id"] == gid})
            for gid in ("geralt_kill_cloaker", "geralt_kill_dozer",
                        "geralt_kill_medic", "geralt_kill_shield",
                        "geralt_kill_sniper", "geralt_kill_taser")} == {
                "geralt_kill_cloaker": 5, "geralt_kill_dozer": 7,
                "geralt_kill_medic": 6, "geralt_kill_shield": 3,
                "geralt_kill_sniper": 4, "geralt_kill_taser": 5,
            }

    assert {r["event_ids"] for r in by_group["geralt_call_teammate_hila"]} == {"f21ab_sin"}
    assert {r["event_ids"] for r in by_group["geralt_call_teammate_hoxton"]} == {"f21d_sin"}


def test_hila_whisper_report_is_recorded_per_take():
    picks = hila.load_picks()
    assert sum(len(v) for v in picks.values()) == EXPECT["hila"]["rows"]
    homophones = {('f13d_sin', '2'): 'Arivus!',
 ('f13d_sin', '4'): 'Arivus!',
 ('f13w_sin', '3'): 'Geralt!',
 ('f21d_sin', '4'): 'Arivus!',
 ('f21d_sin', '7'): 'Arivus!',
 ('f21w_sin', '6'): 'Geralt!',
 ('f30x_any', '1'): 'Dozer spotted!',
 ('f30x_any', '2'): 'Dozer!',
 ('f30x_any', '3'): 'Dozer!',
 ('f30x_any', '4'): 'Dozer spotted!',
 ('f30x_any', '5'): 'Dozer spotted!',
 ('f30x_any', '6'): "It's Dozer!",
 ('f30x_any', '7'): "It's Dozer!",
 ('f30y_any', '1'): 'Dozer spotted!',
 ('f30y_any', '2'): 'Dozer!',
 ('f30y_any', '3'): 'Dozer spotted!',
 ('f30y_any', '4'): "It's Dozer!",
 ('f31x_any', '4'): 'Shield!',
 ('f31x_any', '5'): 'Shield!',
 ('f31y_any', '3'): 'Shield!',
 ('f32x_any', '2'): 'TASER!',
 ('f32x_any', '3'): 'TASER!',
 ('f32x_any', '4'): 'Taser spotted!',
 ('f32x_any', '5'): 'Taser spotted!',
 ('f32y_any', '2'): 'TASER!',
 ('f32y_any', '3'): 'Taser spotted!',
 ('f33x_any', '1'): "It's Cloaker!",
 ('f33x_any', '2'): "It's Cloaker!",
 ('f33x_any', '3'): "It's Cloaker!",
 ('f33x_any', '4'): 'Cloaker spotted!',
 ('f33x_any', '5'): 'Cloaker spotted!',
 ('f33y_any', '1'): "It's Cloaker!",
 ('f33y_any', '2'): 'Cloaker spotted!',
 ('f33y_any', '3'): 'Cloaker spotted!',
 ('f34x_any', '4'): 'Sniper! Be careful!',
 ('f37_any', '1'): 'Guard, over there!',
 ('f44x_any', '1'): 'Turret! Dead ahead!',
 ('g30', '1'): 'Dozer neutralized!',
 ('g30', '3'): 'Fat ass is down!',
 ('g30', '4'): 'You said you were tough. So why are you on the floor, Dozer?',
 ('g30x_any', '1'): 'Dozer neutralized!',
 ('g30x_any', '3'): 'Fat ass is down!',
 ('g30x_any', '4'): 'You said you were tough. So why are you on the floor, Dozer?',
 ('g32x_any', '1'): 'Taser down!',
 ('g32x_any', '2'): 'Taser down!',
 ('g32x_any', '3'): 'Taser down!',
 ('g32x_any', '4'): 'One less Taser!',
 ('g33x_any', '1'): 'Cloaker neutralized!',
 ('g33x_any', '2'): 'Eat my ass, Cloaker!',
 ('g35x_any', '2'): 'The sniper is fucked!',
 ('l03x_sin', '1'): 'Cuffs! Now!',
 ('s09c', '4'): 'Last chance!'}
    for pk, takes_ in picks.items():
        for take_index, row in enumerate(takes_, 1):
            key = (pk, str(take_index))
            heard = row["whisper_transcript"]
            assert not row["clip_text"].startswith("(Mira TTS take"), key
            assert row["clip_text"] == homophones.get(key, heard), key

    mission_rows = _projection("Hila", "robbers_mission_gen", mission=True)
    mission_table = _Takes(mission_rows)
    assert len(mission_table.rows) == 111
    assert len(mission_table.by_pool) == 62
    mis_homophones = {('p31', '1'): "Stop them! They're taking our loot!",
 ('p41', '2'): 'Chopper!',
 ('v09', '1'): 'On to the next one!',
 ('v11', '1'): 'Got the keycard!',
 ('v11', '2'): 'Get the keycard!',
 ('v12', '1'): 'Keycard worked!',
 ('v26', '1'): "Our ride's here!",
 ('v34', '1'): "Listen up! This is a robbery! We'll harm no one! We're after the bank's money, not "
               "yours! Your money is insured by the federal government! You're not gonna lose a "
               "dime, you hear? Don't try to be a hero!",
 ('v35', '1'): 'Bain!'}
    for pk, takes_ in mission_table.by_pool.items():
        for take_index, row in enumerate(takes_, 1):
            key = (pk, str(take_index))
            assert row["clip_text"] == mis_homophones.get(
                key, row["whisper_transcript"]), key


def test_every_pool_key_is_one_event():
    """One row per event: no pool key may carry a `|`-joined event set."""
    pools = list(_pool_events())
    assert pools and len(pools) == len(set(pools))
    assert not [pk for pk in pools if "|" in pk]


def test_direct_callouts_survive_blank_maps_without_mission_id_aliases():
    """D179: a callout keeps its own cut's claim on the sheet event; the mission
    bank never claims a shared pool, and an empty claim set is simply absent."""
    pools = _pool_events()
    assert pools["v24"] == ["v24"]
    assert pools["p32"] == ["p32"]
    assert pools["l01x_sin"] == ["l01x_sin"]
    assert pools["f03a_sin"] == ["f03a_sin"]
    assert any("f21ab_sin" in events for events in pools.values())
    assert not [pk for pk in pools if " " in pk]
    assert not [pk for pk in pools if pk.startswith("mission.")]
    mission = {r["stream_id"] for r in _read_rows()
               if r["bank"] == "robbers_mission_gen"}
    assert mission and pools.keys().isdisjoint(set())


def test_a_redirect_event_is_claimed_by_one_group_only():
    """D179: every live fallback event belongs to exactly one group, and the scoped
    g16 control family never claims a regular redirect (its id answers the event)."""
    all_rows = _read_rows()
    rows = [r for r in all_rows
            if r["heister"] == "Hila" and r["bank"] == "regular_vox"]
    skip = set(hila.CONFIG.beardlib_skip_events)
    claims: dict[str, str] = {}
    for row in rows:
        if ledger.route_of(row) != "hybrid" or not row["group_id"]:
            continue
        for ev in (row["event_ids"] or "").split("|"):
            if not ev or ev in skip:
                continue
            assert claims.setdefault(ev, row["group_id"]) == row["group_id"], \
                f"{ev} claimed by {claims.get(ev)} and {row['group_id']}"
    assert len(claims) == 13
    scoped = {ev for row in all_rows if row["group_id"] == "geralt_move_hold"
              for ev in (row["event_ids"] or "").split("|") if ev}
    # the control family's own event space never collides with a regular redirect
    assert scoped == {"g16"}
    assert claims.keys().isdisjoint(scoped)


def test_event_ids_are_wwise_event_names_not_voice_line_ids():
    cuts = hila.load_cuts()
    hila_ids = {r["id"] for r in cuts}
    ids = [ev for evs in _pool_events().values() for ev in evs]
    assert ids
    assert [ev for ev in ids if not EVENT_NAME.fullmatch(ev)] == []
    assert [ev for ev in ids if ev.isdigit()] == []
    assert [ev for ev in ids if ev in hila_ids] == []


def test_geralt_drill_events_follow_their_game_phase():
    table = _takes("geralt")
    by_group: dict[str, list[dict]] = {}
    for row in table.rows:
        by_group.setdefault(row["group_id"], []).append(row)

    assert {r["event_ids"] for r in by_group["geralt_tech_drilling"]} == {"g21"}
    assert {r["event_ids"] for r in by_group["geralt_tech_fix"]} == {"d04_sin"}
    assert {r["event_ids"] for r in by_group["geralt_callout_done"]} == {
        "g22", "v07", "v23"}

    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    # event-named pools: each event redirects to its own pool id
    assert redirects["g21"] == ("g21", "rb16")
    assert redirects["d04_sin"] == ("d04_sin", "rb16")
    assert redirects["g22"] == ("g22", "rb16")
    assert redirects["v07"] == ("v07", "rb16")
    assert redirects["v23"] == ("v23", "rb16")


def test_rust_direct_callouts_keep_their_beardlib_routes():
    table = _takes("geralt")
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
    shared = _pool_events()
    for group, events in expected.items():
        rows = [r for r in table.rows if r["group_id"] == group]
        assert rows and {r["event_ids"] for r in rows} == set(events)
        for event in events:
            assert redirects[event] == (event, "rb16")
        assert group not in shared


def test_geralt_hostage_pools_include_all_recorded_takes():
    table = _takes("geralt")
    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    by_group: dict[str, list[dict]] = defaultdict(list)
    for row in table.rows:
        by_group[row["group_id"]].append(row)

    # each event redirects to its own event-named pool, registered by the
    # group's rows for that event
    assert redirects["f40_any"] == ("f40_any", "rb16")
    assert redirects["f38_any"] == ("f38_any", "rb16")
    assert {r["event_ids"] for r in by_group["geralt_move_this_way"]} == {"f40_any"}
    assert {r["event_ids"] for r in by_group["geralt_move_on_me"]} == {"f38_any"}
    follow = {"f21a_sin", "f21c_sin", "f21b_sin", "f21l_sin", "f21m_sin",
              "f21n_sin", "f21o_sin", "f21p_sin", "f21q_sin", "f21r_sin",
              "f21s_sin", "f21t_sin", "f21u_sin", "f21v_sin", "f21x_sin",
              "f21y_sin", "f21z_sin", "f21ac_sin", "f21aa_sin"}
    for event in follow:
        assert redirects[event] == (event, "rb16")
    assert {r["event_ids"] for r in by_group["geralt_move_follow"]} == follow
    assert redirects["f41_any"] == ("f41_any", "rb16")
    assert redirects["whistling_attention"] == ("whistling_attention", "rb16")
    assert {r["event_ids"] for r in by_group["geralt_call_teammate_hey_you"]} == {
        "f41_any", "whistling_attention"}

    assert "geralt_cop_drop" not in {r["group_id"] for r in table.rows}
    assert "geralt_civ_nophone" not in {r["group_id"] for r in table.rows}
    threat_groups = {
        "geralt_civ_dontmove": ("f03b_any",),
        "geralt_civ_down": ("f03a_sin", "f03a_plu", "f02x_sin", "f02x_plu", "f02b_sin"),
        "geralt_civ_watch": ("g27",),
    }
    for group_id, events in threat_groups.items():
        group_rows = [r for r in by_group[group_id] if r["kind"] == "slot"]
        for event in events:
            assert redirects[event] == (event, "rb16")
            rows = [r for r in group_rows if r["event_ids"] == event]
            pool = root.find(f"./Sounds/random[@id='{event}']")
            if len(rows) == 1:
                # a single-take pool ships its one sound directly, with no <random>
                # (geralt_civ_dontmove keeps only the «ЛЕЖАТЬ!» take).
                assert pool is None, (group_id, event)
                assert root.find(
                    f"./Sounds/sound[@id='{rows[0]['sound_id']}']") is not None, (
                    group_id, event)
                continue
            assert pool is not None, (group_id, event)
            assert [node.attrib["id"] for node in pool.findall("sound")] == [
                row["sound_id"] for row in rows
            ], (group_id, event)


def test_the_clover_call_is_the_generic_hey_you_not_a_named_callout():
    clover = [r for r in hila.load_cuts() if "Clover" in r["hila_speech"]]
    assert len(clover) == 8
    assert {r["event_ids"] for r in clover} == {"f21n_sin", "f13n_sin|f21n_sin"}
    assert {r["cut_line"] for r in clover} == {"Hey, you."}
    picks = hila.load_picks()
    hey_pools = {ev for r in clover for ev in r["event_ids"].split("|")} & set(picks)
    assert not [r for pk in hey_pools for r in picks[pk] if "Lira" in (r["clip_text"] or "")]
    assert "f21n_sin" in _pool_events()["f21n_sin"]


def test_a_duplicate_take_is_not_a_mis_file_and_must_not_be_dropped():
    rows = _takes("hila").rows
    by_source: dict[str, set[str]] = {}
    for row in rows:
        by_source.setdefault(row["source_file"], set()).add(row["pool_key"])
    shared = {src: pools for src, pools in by_source.items() if len(pools) > 1}
    # One recording legitimately answers several events (the same moment under
    # several names), so shared sources are common — and kept.
    assert len(shared) == 82
    assert by_source["move-it.1.mp3"] == {"f40_any", "g09", "g18"}
    assert by_source["i-can-take-on-the-whole-squad.1.mp3"] == {"a01x_any", "g50", "g90"}
    assert by_source["well-lets-show-them-what-were-capable-of.1.mp3"] == {"g67", "g70", "g90"}


def test_g27_and_g41x_keep_sheet_backed_cut_lines():
    pool_events = _pool_events()
    assert pool_events["g26"] == ["g26"]
    assert pool_events["g27"] == ["g27"]
    assert pool_events["g41x_any"] == ["g41x_any"]

    rows = _read_rows()
    rust_by_gid = {r["group_id"]: r["cut_line"] for r in rows
                   if r["heister"] == "Rust" and r["group_id"] and r["cut_line"]}
    hila_by_event: dict[str, str] = {}
    for r in rows:
        if r["heister"] != "Hila" or r["bank"] != "regular_vox" or not r["cut_line"]:
            continue
        for ev in (r["event_ids"] or "").split("|"):
            if ev:
                hila_by_event.setdefault(ev, r["cut_line"])
    assert rust_by_gid["geralt_civ_watch"] == "Watch the civilians."
    assert hila_by_event["g41x_any"] == "Flashbang!"


def test_the_inspire_surge_take_is_not_a_revive_hold():
    rows = _takes("hila").rows
    surge = [r["clip_text"] for r in rows if r["cut_line"] == "On your feet."]
    assert "Get up and walk it off, you cry baby!" in surge
    assert any(r["pool_key"] == "f36x_any" for r in rows
               if r["cut_line"] == "On your feet.")
    holds = [r for r in rows if r["cut_line"] == "Hang tight."]
    assert not any("Pull yourself together" in r["clip_text"] for r in holds)
    # The §9 r02a fills bring their twin takes along; none is the revive hold.
    assert {r["clip_text"] for r in holds} == {"Hang tight!", "Hold on!", "Hold position."}
    assert len({r["source_file"] for r in holds}) == 4


def test_the_old_exclusions_hold_no_stealth_shouts_and_no_svinopass():
    """The retired EXCLUSIONS list's truth, as a table property: an excluded
    recording ships nowhere — its rows carry no event and no route."""
    rows = _read_rows()
    for r in rows:
        if r["state"] in {"event-less (unshipped)", "recorded (no event, unshipped)"}:
            assert not (r.get("event_ids") or "").strip(), r["source_file"]
            assert not ledger.route_of(r), r["source_file"]

    text = (ROOT / "voice_lines_vox" / "voices.csv").read_text(encoding="utf-8-sig").lower()
    assert "свинопас" not in text, "voices.csv carries the свинопасс line"
    assert "geralt voice (payday 2)" not in text, \
        "voices.csv sources the superseded GERALT VOICE archive"


def test_phrase_and_bank_evidence_keep_their_destination_event_pool():
    rows = [r for r in _read_rows()
            if r["kind"] == "id" and r["heister"] == "Hoxton"
            and r["bank"] == "regular_vox"]
    by_stream: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_stream[r["stream_id"]].append(r)
    phrase_rows = [r for r in rows
                   if r["event_ids"] in {"g17", "g09", "p14", "p16"}
                   and r["en"] in {"Time to go", "Time to go!", "Hurry",
                                   "Move", "Move it", "Move it!"}]
    # five ids: the two "Move" ids answer both p14 and p16 (their row set
    # split per event), the rest claim one event each.
    assert len({r["stream_id"] for r in phrase_rows}) == 5, \
        sorted({r["stream_id"] for r in phrase_rows})
    for line_id in sorted({r["stream_id"] for r in phrase_rows}):
        id_rows = by_stream[line_id]
        en = id_rows[0]["en"]
        events = {r["event_ids"] for r in id_rows}
        want = {
            "Time to go": {"g17"},
            "Time to go!": {"g17"},
            "Hurry": {"g09"},
            "Move": {"p14", "p16"},
            "Move it": {"p14", "p16"},
            "Move it!": {"p14", "p16"},
        }[en]
        assert events == want, line_id
        if events == {"g17"}:
            assert all(ledger.route_of(r) == "" and r["state"] == "left vanilla (unwritten)"
                       for r in id_rows), line_id
        else:
            assert all(ledger.route_of(r) == "stream" for r in id_rows), line_id
        assert all(not r["group_id"] and not r["prefix"] for r in id_rows), line_id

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
        rows_id = by_stream[line_id]
        assert {r["event_ids"] for r in rows_id} == {bank_event}, line_id
        assert all(r["state"] == "shipped (.stream)" for r in rows_id), line_id
        assert all(ledger.route_of(r) == "stream" and r["take_index"]
                   and r["source_file"] for r in rows_id), line_id
