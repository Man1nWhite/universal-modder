"""The takes-table contract, for every VO mod's table (Option 5).

Every takes table starts with the same 18 core columns — 10 authoring columns
(`slot, kind, take_index, source_file, t_start, t_end, splits, cut_line,
clip_text, note`) plus 8 shipped-clip Whisper verification columns (`n_ids,
example_id, duration_s, whisper_transcript, avg_logprob, no_speech_prob,
verdict, whisper_note`) — and BeardLib packs extend it with the 5 routing
columns (`prefix, sound_id, group_id, ogg_name, event_ids`). A slot may carry
several takes (`take_index` 1..N, gapless, in row order); the builders cycle
them for variety. These tests read the tracked CSVs without ffmpeg or py7zr:
the schema, the counts, the windows, and each mod's joins.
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

#: per-mod takes-table facts the suite pins (rows / slots / multi-take pools)
EXPECT = {
    # The 2026-12-18 owner pass files every remaining Arivus clip into its slot. A slot only
    # deals as many takes as it has ids (a takes table must be gapless from 1), so the pools
    # pinned here are the *dealt* takes: the extra inventory rows stay recorded in the ledger
    # and show up in `intent_audit.csv`, not in this projection of the id rows.
    "arivus": {"rows": 188, "slots": 63,
               "pools": {
                   "ack.copy": 8, "ammo.low": 3, "assault.incoming": 2, "assault.ready": 3,
                   "assault.retreat": 2, "call_teammate.hey_you": 2, "call_teammate.rust": 4,
                   "caution.watch": 4, "civ.dontmove": 4, "civ.down": 11, "civ.talk": 2,
                   "civ.ties": 2, "cop.hands": 10, "cop.kneel": 3, "cuffed.pick": 4,
                   "curse.shit": 2, "downed.need_help": 2, "drop.ammo": 3, "drop.medic": 2,
                   "inspire.faster": 2, "inspire.move": 2, "inspire.run": 3, "kill.cloaker": 4,
                   "kill.dozer": 4, "kill.medic": 4, "kill.shield": 4, "kill.sniper": 4,
                   "kill.taser": 4, "mark.camera": 5, "mark.cloaker": 3, "mark.dozer": 5,
                   "mark.guard": 2, "mark.medic": 4, "mark.shield": 3, "mark.sniper": 2,
                   "mark.taser": 4, "mark.turret": 4, "mask.go": 3, "move.down": 2,
                   "move.generic": 2, "move.hold": 2, "move.in": 2, "move.left": 2,
                   "move.right": 2, "move.this_way": 2, "move.up": 2, "pager.clear": 4,
                   "revive.critical": 2, "revive.hold": 2, "revived.thanks": 3,
                   "spot.place": 5, "tech.drill_jam": 2, "tech.generic": 3, "win.generic": 3,
               }},
    "hila": {"rows": 195, "slots": 85,
             "pools": {"ack.copy": 3, "ammo.low": 2,
                       "kill.cloaker": 2, "kill.dozer": 4, "kill.shield": 2, "kill.sniper": 2,
                       "call_teammate.rust": 2, "civ.dontmove": 2,
                       "assault.ready": 2, "assault.retreat": 5,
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
                       "win.generic": 3}},
    "geralt": {"rows": 196, "slots": 67,
               "pools": {
                   "assault.incoming": 3, "assault.ready": 2, "assault.retreat": 2,
                   "civ.dontmove": 5, "civ.down": 3, "civ.watch": 3,
                   "cop.cuffs": 2, "cop.drop": 2, "cop.hands": 3,
                   "curse.shit": 5, "inspire.faster": 2, "kill.cloaker": 5,
                   "kill.dozer": 7, "kill.medic": 6, "kill.shield": 3,
                   "kill.sniper": 4, "kill.taser": 5,
                   "mark.camera": 3, "mark.guard": 3, "mask.go": 4,
                   "move.generic": 2, "move.go": 2, "move.hold": 2, "move.in": 2,
                   "move.left": 2, "move.right": 2, "move.up": 2,
                   "pager.clear": 5, "spot.generic": 2, "spot.place": 2, "tech.comp": 2,
                   "tech.drilling": 2, "tech.fix": 2, "win.generic": 4,
               }},

}


def _columns_and_rows(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_every_mod_reads_its_takes_off_the_voice_table(mod):
    """D164: `packs/` and the per-heister ledgers are retired, so `takes_csv` names the table."""
    cfg = CONFIGS[mod]
    assert cfg.takes_csv == cfg.ledger_csv
    assert cfg.takes_csv.name == "voices.csv"
    assert cfg.heister == {"geralt": "Rust", "arivus": "Hoxton"}.get(mod, "Hila")
    columns, rows = _columns_and_rows(cfg.takes_csv)
    assert columns == ledger.FIELDS
    assert any(r["heister"] == cfg.heister for r in rows), "the table carries this heister"


def test_hila_and_geralt_project_onto_their_route_schemas():
    """Hila projects onto the 18-col core stream schema; Geralt onto the 23-col BeardLib one."""
    assert list(takes.load_takes(hila.CONFIG.takes_csv).rows[0])[:len(takes.CORE_SCHEMA)] \
        == takes.CORE_SCHEMA
    geralt_rows = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True).rows
    assert list(geralt_rows[0])[:len(takes.BEARDLIB_SCHEMA)] == takes.BEARDLIB_SCHEMA


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_row_slot_and_pool_counts(mod):
    # every recorded take, including the BeardLib ones no event reaches (`cop.drop`)
    table = takes.load_takes(CONFIGS[mod].takes_csv,
                             bank="char_rust" if mod == "geralt" else None,
                             heister=CONFIGS[mod].heister)
    want = EXPECT[mod]
    assert len(table.rows) == want["rows"]
    assert len(table.by_slot) == want["slots"]
    assert sum(len(v) for v in table.by_slot.values()) + len(table.callouts) == want["rows"]
    pools = {slot: len(v) for slot, v in table.by_slot.items() if len(v) > 1}
    assert pools == want["pools"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_take_index_is_gapless_per_slot_in_row_order(mod):
    """`load_takes` raises on a gap, so a loaded table proves it; the take dicts
    still have to join back to their rows (source, window, wording)."""
    table = takes.load_takes(CONFIGS[mod].takes_csv, beardlib=(mod == "geralt"))
    for row in table.rows:
        if row["kind"] != "slot":
            continue
        take = table.by_slot[row["slot"]][int(row["take_index"]) - 1]
        assert take["source_file"] == row["source_file"]
        assert take["t_start"] == row["t_start"] and take["t_end"] == row["t_end"]


@pytest.mark.parametrize("mod", sorted(CONFIGS))
def test_a_take_window_is_a_positive_window(mod):
    """A take is either one window, or `splits` phrases spliced in that order.

    A spliced take leaves `t_start`/`t_end` empty: the window is the span its
    splits cover, which is what the builders cut. Both forms have to be real.
    """
    table = takes.load_takes(CONFIGS[mod].takes_csv, beardlib=(mod == "geralt"))
    for row in table.rows:
        slot = row["slot"]
        ranges = takes.parse_splits(row.get("splits") or "")
        if ranges:
            assert len(ranges) > 1, slot
            assert all(0.0 <= a < b for a, b in ranges), slot
            assert ranges == sorted(ranges), slot
            start, end = ranges[0][0], ranges[-1][1]
        else:
            start, end = float(row["t_start"]), float(row["t_end"])
            assert 0.0 <= start < end, slot
        assert 0.0 <= start < end, slot


def test_hila_rows_join_the_shared_event_table():
    """Hila's core takes table carries no BeardLib routing and every slot resolves in the ledger."""
    events = takes.load_slot_events()
    picks = hila.load_picks()
    rows = takes.load_takes(hila.CONFIG.takes_csv).rows
    assert not takes.load_takes(hila.CONFIG.takes_csv).callouts
    for row in rows:
        assert row["kind"] == "slot"
        # Membership resolves the slot in slots.csv; an empty event list (the
        # 2026-12-10 phrase-matrix retirements) still joins — event routing is
        # the Geralt pack's concern, not this table's.
        assert row["slot"] in events, row["slot"]
        if takes.parse_splits(row["splits"]):
            assert row["t_start"] == "" and row["t_end"] == ""
        # a bark, not a speech: what is heard stays under six seconds
        heard = (sum(b - a for a, b in takes.parse_splits(row["splits"]))
                 if takes.parse_splits(row["splits"])
                 else float(row["t_end"]) - float(row["t_start"]))
        assert heard < 6.0, row["slot"]
    assert sum(len(v) for v in picks.values()) == len(rows)


def test_geralt_takes_cover_the_source_folder_and_join_slot_events():
    cfg = geralt.CONFIG
    table = takes.load_takes(cfg.takes_csv, bank="char_rust")
    # the recording archive was unpacked into one folder per character (2026-12-13)
    assert cfg.source_dir.name == "Geralt" and cfg.source_dir.is_dir()
    assert len(table.rows) == 196

    archive_mp3s = {p.name for p in cfg.source_dir.glob("*.mp3")}
    assert len(archive_mp3s) == 188
    table_sources = {r["source_file"] for r in table.rows}
    # every referenced source is a real file of the folder
    assert table_sources <= archive_mp3s
    # five files of the folder are not referenced by `char_rust`: the four `unmapped.*`
    # files (incl. `unmapped.1.Прочь.mp3` archived in D169) and the SWAT
    # take — it ships from the mission bank's `mission.swat_van` row.
    assert archive_mp3s - table_sources == {
        "unmapped.2.Наконец-то!-Нашел.mp3",
        "unmapped.3.Живо-на-землю,-блять.mp3",
        "unmapped.4.А-ты-чё-уставился-На-землю,-я-сказал.mp3",
        "unmapped.1.Прочь.mp3",
        "mission.swat_van.1.SWAT-подкатил.mp3",
    }
    # source files intentionally reused across slots (alias/redirect coverage reuse);
    # each keeps one name, taken from its first citing row (2026-12-14 rename)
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
    assert all("references/voice/Geralt" in r["note"] for r in table.rows)
    assert all("GERALT VOICE (PAYDAY 2).zip" not in r["note"] for r in table.rows)
    # (the session dates left the filenames in the 2026-12-14 rename: the names now read
    # <slot>.<take_index>.<text>, so a "-2026-" count no longer means anything)

    slot_events = takes.load_slot_events()
    # D149: three «Хватай это…» orders moved from `loot.secured` to `callout.loot_move` as
    # BeardLib callout groups (the event v51 they answer is a group, not a numeric id)
    slot_rows = [r for r in table.rows if r["kind"] == "slot"]
    # D169 dropped move.go.1.Прочь!.mp3 (139 -> 138 char_rust slot rows)
    assert len(slot_rows) == 138
    assert len({r["slot"] for r in slot_rows}) == 67
    # D168 moved the three 'all bags' takes to `mission.got_all` (p28|v22) callout (+3 rows, +1 group)
    assert len(table.callouts) == 58
    assert len({r["slot"] for r in table.callouts}) == 31

    by_intent: dict[str, list[dict]] = {}
    for r in table.rows:
        by_intent.setdefault(r["slot"], []).append(r)
        assert r["prefix"] == cfg.prefix
        evs = [e for e in r["event_ids"].split("|") if e]
        # An empty event_ids is a 2026-12-10 phrase-matrix retirement (cop.drop,
        # civ.nophone): the row keeps its v2 source for provenance, and
        # load_takes(beardlib=True) excludes it from the pack, so it ships no
        # redirect at all.
        for ev in evs:
            assert EVENT_NAME.fullmatch(ev), f"invalid event name {ev!r}"
            assert not ev.isdigit()

    # Every shared slot uses its canonical redirect list straight from slots.csv —
    # since the 2026-12-10 phrase matrix f40_any is canonical on move.this_way, so
    # no Geralt-local alias is needed. The f21* and f38_any squad-follow events stay
    # untouched. Direct callouts use a separate event group and cannot shadow
    # another route.
    # D169: eight safe events promoted out of geralt.SILENCE_EVENTS onto matching voiced
    # Rust pools (Hila/Hoxton stay on their canonical `slot_event_ids` for id-keyed `.stream`s).
    geralt_extra = {
        "downed.need_help": ["p45"],
        "kill.dozer": ["g30"],
        "mark.turret": ["v45"],
        "move.go": ["p12", "p13", "p15"],
        "tech.drill_jam": ["d03_sin"],
        "tech.generic": ["v52"],
    }
    group_events = set()
    for slot in {r["slot"] for r in slot_rows}:
        primary = by_intent[slot][0]
        assert primary["take_index"] == "1"
        if not primary["event_ids"]:
            # phrase-matrix retirement (cop.drop, civ.nophone) or an EXCLUSIONS take
            # (the drop.body shout): the pool keeps its rows, ships no redirect
            continue
        expected_events = slot_events[slot] + [
            e for e in geralt_extra.get(slot, []) if e not in slot_events[slot]
        ]
        assert primary["event_ids"] == "|".join(expected_events)
        assert {r["event_ids"] for r in by_intent[slot]} == {primary["event_ids"]}
        group_events.add(("slot", slot, primary["event_ids"]))
    for slot, rows in by_intent.items():
        if rows[0]["kind"] == "callout":
            assert len({r["event_ids"] for r in rows}) == 1, slot
            group_events.add(("callout", slot, rows[0]["event_ids"]))
    redirected = {}
    for _kind, slot, event_ids in group_events:
        for ev in event_ids.split("|"):
            if not ev:
                continue  # retired slot rows carry no event
            assert ev not in redirected, f"duplicate redirect {ev!r}: {redirected.get(ev)} / {slot}"
            redirected[ev] = slot
    # The excluded drop.body shout still has no s13 redirect; the borrowed
    # surrender line answers l02x_sin; g51 joined assault.retreat (bank-proven
    # event, 2026-12-14).
    # D168: v22 moved into Geralt's new `mission.got_all` (p28|v22) callout (+1 redirected event).
    # D169: 8 events promoted from geralt.SILENCE_EVENTS onto matching voiced pools (+8 -> 180).
    # D174: `l01x_plu`/`l02x_plu`/`l03x_plu`/`f41_sin`/`f41_plu` retired — no shipped bank holds
    # any of them (FNV-1 of each name is absent from all 143 banks), so 180 -> 175.
    assert len(redirected) == 175
    assert redirected["l02x_sin"] == "cop.kneel"
    for retired in ("l01x_plu", "l02x_plu", "l03x_plu", "f41_sin", "f41_plu"):
        assert retired not in redirected
    assert redirected["g51"] == "assault.retreat"
    for slot, evs in geralt_extra.items():
        for ev in evs:
            assert redirected[ev] == slot

    # Keep every recorded variation for the six named-special opponents.
    assert {slot: len(table.by_slot[slot]) for slot in
            ("kill.cloaker", "kill.dozer", "kill.medic", "kill.shield", "kill.sniper", "kill.taser")} == {
                "kill.cloaker": 5, "kill.dozer": 7, "kill.medic": 6,
                "kill.shield": 3, "kill.sniper": 4, "kill.taser": 5,
            }

    # Character-specific summon callouts (PlayerStandard voice_type == "come").
    assert by_intent["call_teammate.hila"][0]["event_ids"] == "f21ab_sin"
    assert by_intent["call_teammate.hoxton"][0]["event_ids"] == "f21d_sin"


def test_hila_whisper_report_is_recorded_per_take():
    """Every take carries its in-table Whisper verification columns and source transcript cleanly.

    `tools/verify_vo_whisper.py` decoded every `.stream` in the tracked pack and
    wrote Whisper small verification columns directly onto the ledger's `regular_vox` rows
    (D151; since D164 the verdicts live in `voice_lines_vox/voices.csv`).
    """
    # `source_transcripts.csv` was deleted with the shared tables (the 866 rows were provenance-only,
    # 0 active since D138); the verdict + transcript now live on the ledger's regular_vox rows.
    picks = hila.load_picks()
    assert sum(len(v) for v in picks.values()) == EXPECT["hila"]["rows"]
    for slot, takes_ in picks.items():
        for take_index, row in enumerate(takes_, 1):
            key = (slot, str(take_index))
            # DIFFERS hearing spelled out in whisper_note (Mira 2026-12-10.7z)
            # HOMOPHONE (D148) is a MATCH whose only difference is a known mishearing
            assert row["verdict"] in {"MATCH", "PARTIAL", "HOMOPHONE"}, key
            heard = row["whisper_transcript"]
            # The Mira takes were transcribed for the first time by the clip
            # check, so clip_text is the transcript (mark.turret and
            # call_teammate.hoxton#1 excepted: Whisper spells the homophones
            # TORRENT / Arribus, while the audio is "Turret! Dead ahead!" / "Arivus!").
            assert not row["clip_text"].startswith("(Mira TTS take"), key
            homophones = {
                ("mark.turret", "1"): "Turret! Dead ahead!",
                ("call_teammate.hoxton", "1"): "Arivus!",
                ("cop.cuffs", "1"): "Cuffs! Now!",
                ("kill.cloaker", "1"): "Cloaker neutralized!",
                ("kill.dozer", "1"): "Dozer neutralized!",
                ("kill.taser", "1"): "Taser down!",
                ("kill.taser", "2"): "Taser down!",
                ("kill.taser", "3"): "Taser down!",
                ("mark.cloaker", "1"): "It's Cloaker!",
                ("mark.dozer", "1"): "Dozer spotted!",
                ("mark.guard", "1"): "Guard, over there!",
                ("spot.generic", "3"): "Last chance!",
                # D141 fresh takes (Mira 2026-12-10.7z): clip_text is the line
                # the source file is named for; Whisper's rendering is kept in
                # whisper_transcript.
                ("mark.cloaker", "2"): "It's Cloaker!",
                ("mark.cloaker", "3"): "It's Cloaker!",
                ("mark.cloaker", "4"): "Cloaker spotted!",
                ("mark.cloaker", "5"): "Cloaker spotted!",
                ("mark.dozer", "2"): "Dozer!",
                ("mark.dozer", "3"): "Dozer!",
                ("mark.dozer", "4"): "Dozer spotted!",
                ("mark.dozer", "5"): "Dozer spotted!",
                ("mark.dozer", "6"): "It's Dozer!",
                ("mark.dozer", "7"): "It's Dozer!",
                ("mark.shield", "4"): "Shield!",
                ("mark.shield", "5"): "Shield!",
                ("mark.sniper", "4"): "Sniper! Be careful!",
                ("mark.taser", "2"): "TASER!",
                ("mark.taser", "3"): "TASER!",
                ("mark.taser", "4"): "Taser spotted!",
                ("mark.taser", "5"): "Taser spotted!",
                # Lawson_voice_bit_of_extra.zip takes: clip_text keeps intended casing/words;
                # decoded ADPCM .stream Whisper transcript is preserved in whisper_transcript.
                ("call_teammate.hoxton", "3"): "Arivus!",
                ("call_teammate.rust", "2"): "Geralt!",
                ("kill.cloaker", "2"): "Eat my ass, Cloaker!",
                ("kill.dozer", "3"): "Fat ass is down!",
                ("kill.dozer", "4"): "You said you were tough. So why are you on the floor, Dozer?",
                ("kill.sniper", "2"): "The sniper is fucked!",
                ("kill.taser", "4"): "One less Taser!",
            }
            assert row["clip_text"] == homophones.get(key, heard), key

    mission_table = takes.load_takes(hila.CONFIG.ledger_csv, bank="robbers_mission_gen")
    assert len(mission_table.rows) == 67
    assert len(mission_table.by_slot) == 41
    mis_homophones = {
        ("mission.arrived", "1"): "Our ride's here!",
        ("mission.chopper", "2"): "Chopper!",
        ("mission.oneoff_bain", "1"): "Bain!",
        ("mission.oneoff_fwb_speech", "1"): (
            "Listen up! This is a robbery! We'll harm no one! We're after the bank's money, "
            "not yours! Your money is insured by the federal government! You're not gonna "
            "lose a dime, you hear? Don't try to be a hero!"),
        ("mission.oneoff_get_keycard", "1"): "Get the keycard!",
        ("mission.keycard_found", "1"): "Got the keycard!",
        ("mission.keycard_worked", "1"): "Keycard worked!",
        ("mission.next_one", "1"): "On to the next one!",
        ("mission.stealing_loot", "1"): "Stop them! They're taking our loot!",
    }
    for slot, takes_ in mission_table.by_slot.items():
        for take_index, row in enumerate(takes_, 1):
            key = (slot, str(take_index))
            # HOMOPHONE (D148) is a MATCH whose only difference is a known mishearing
            assert row["verdict"] in {"MATCH", "PARTIAL", "HOMOPHONE"}, key
            assert row["clip_text"] == mis_homophones.get(key, row["whisper_transcript"]), key


def test_the_event_table_has_one_row_per_slot():
    slots = list(takes.load_slot_events())
    assert len(slots) == len(set(slots)), "a slot appears twice; the later row would win"


def test_direct_callouts_survive_blank_maps_without_mission_id_aliases():
    """A blank first row is not a route, and a mission ID is not a shared slot map."""
    slots = takes.load_slot_events()
    assert slots["callout.computer_done"] == ["v24"]
    assert slots["callout.done"] == ["g22", "v07", "v23"]
    assert slots["callout.backup"] == ["p32"]
    assert slots["call_teammate.hila"] == ["f21ab_sin"]
    assert slots["civ.nophone"] == [] and slots["cop.drop"] == []
    assert not [slot for slot in slots if slot.startswith("mission.")]
    assert [slot for slot, events in slots.items() if "v23" in events] == ["callout.done"]


def test_slot_event_loader_prefers_the_authoritative_take_map(tmp_path):
    """Synthetic rows pin the source precedence independently of today's ledger order."""
    def row(heister, category, kind="id", slot_events="", event_ids=""):
        result = {field: "" for field in ledger.FIELDS}
        result.update(heister=heister, bank="regular_vox", category=category, kind=kind,
                      slot_event_ids=slot_events, event_ids=event_ids)
        return result

    rows = [
        # Hila's deliberately empty shared map wins over every Hoxton alias.
        row("Hila", "shared.empty"),
        row("Hoxton", "shared.empty", slot_events="g99", event_ids="g99"),
        row("Hoxton", "shared.empty", "slot", "g98", "g98"),
        # Hoxton-only mission positions are not shared bark redirects.
        row("Hoxton", "mission.drill_done", "callout", "v23", "v23"),
        # A later populated take map beats an earlier raw per-ID event cell.
        row("Hoxton", "callout.computer_done", "callout", "", "p08|p09"),
        row("Hoxton", "callout.computer_done", "callout", "v24", "v24"),
        # With no populated take map, the direct take route beats an ID alias.
        row("Hoxton", "callout.direct", "callout", "", "v57"),
        row("Hoxton", "callout.direct", slot_events="g23", event_ids="g23"),
        row("Hila", "civ.nophone"),
        row("Hoxton", "civ.nophone", slot_events="g27", event_ids="g27"),
    ]
    path = tmp_path / "voices.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ledger.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    loaded = takes.load_slot_events(path)
    assert loaded["shared.empty"] == []
    assert loaded["civ.nophone"] == []
    assert "mission.drill_done" not in loaded
    assert loaded["callout.computer_done"] == ["v24"]
    assert loaded["callout.direct"] == ["v57"]


def test_an_event_name_is_claimed_by_one_slot_only():
    """One event answers one slot, with one bank-proven exception.

    `g27` answers `civ.watch` (its sheet slot: "Watch the civilians.") and also
    `civ.ties`: ids 180008979 / 395725229 ("Make sure they behave.") hang under
    g27 in the regular_vox HIRC (depth-6, 2026-12-14), so Hila's hybrid fallback
    must redirect g27 too. A redirect is keyed by event, so any *new* multi-claim
    has to be reviewed here — and the builders still raise on a duplicate.
    """
    allowed = {("civ.ties", "civ.watch")}
    seen = {}
    for slot, ids in takes.load_slot_events().items():
        for ev in ids:
            if ev in seen:
                first, second = seen[ev], slot
                assert tuple(sorted((first, second))) in allowed, \
                    f"{ev} claimed by {first} and {second}"
                continue
            seen[ev] = slot
    assert seen


def test_event_ids_are_wwise_event_names_not_voice_line_ids():
    """The shipped bug: `<sound id="712675">` never matches, because PD2 posts `g18`."""
    cuts = hila.load_cuts()
    hila_ids = {r["id"] for r in cuts}
    ids = [ev for evs in takes.load_slot_events().values() for ev in evs]
    assert ids
    assert [ev for ev in ids if not EVENT_NAME.fullmatch(ev)] == []
    assert [ev for ev in ids if ev.isdigit()] == [], "numeric ids are .stream file names"
    assert [ev for ev in ids if ev in hila_ids] == []


def test_geralt_drill_events_follow_their_game_phase():
    """Completion events must not replay a bark telling the crew to repair or drill."""
    table = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True)
    by_slot: dict[str, list[dict]] = {}
    for row in table.rows:
        by_slot.setdefault(row["slot"], []).append(row)

    assert {r["event_ids"] for r in by_slot["tech.drilling"]} == {"g21"}
    assert {r["event_ids"] for r in by_slot["tech.fix"]} == {"d04_sin"}
    assert {r["event_ids"] for r in by_slot["callout.done"]} == {"g22|v07|v23"}

    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    assert redirects["g21"] == ("geralt_tech_drilling", "rb16")
    assert redirects["d04_sin"] == ("geralt_tech_fix", "rb16")
    assert redirects["g22"] == ("geralt_callout_done", "rb16")
    assert redirects["v07"] == ("geralt_callout_done", "rb16")
    assert redirects["v23"] == ("geralt_callout_done", "rb16")


def test_rust_direct_callouts_keep_their_beardlib_routes():
    """Direct Rust callout rows are not shared regular-bank slot aliases."""
    table = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True)
    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}
    expected = {
        "callout.breach": (("v14",), "geralt_callout_breach"),
        "callout.find_target": (("v39",), "geralt_callout_find_target"),
        "callout.key_pickup": (("v11",), "geralt_callout_key_pickup"),
        "callout.next_objective": (("v09",), "geralt_callout_next_objective"),
        "mission.got_all": (("p28", "v22"), "geralt_mission_got_all"),
        "mission.greeting": (("v56",), "geralt_mission_greeting"),
        "mission.murkies": (("v50",), "geralt_mission_murkies"),
    }
    shared = takes.load_slot_events()
    for slot, (events, group) in expected.items():
        rows = [r for r in table.rows if r["slot"] == slot]
        assert rows and all(tuple(r["event_ids"].split("|")) == events for r in rows)
        assert all(redirects[event] == (group, "rb16") for event in events)
        assert slot not in shared  # the BeardLib builder reads these rows directly


def test_geralt_hostage_pools_include_all_recorded_takes():
    """Escort/follow calls route through their canonical move slots; the whistle stays separate."""
    table = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True)
    root = ET.fromstring(geralt.render_main_xml(table.rows))
    redirects = {node.attrib["id"]: (node.attrib["to"], node.attrib["prefix"])
                 for node in root.findall("./Sounds/redirect")}

    # f40_any is the civilian escort_keep/escort_go "Get Moving!" event; D174 retired the
    # f41_sin/f41_plu names it used to share the pool with (they are not Wwise events in any
    # shipped bank). f38_any is move.on_me and the f21* events are move.follow — each routed
    # through its own canonical slot.
    for event in ("f40_any",):
        assert redirects[event] == ("geralt_move_this_way", "rb16")
    assert redirects["f38_any"] == ("geralt_move_on_me", "rb16")
    for event in ("f21a_sin", "f21c_sin", "f21b_sin", "f21l_sin", "f21m_sin",
                  "f21n_sin", "f21o_sin", "f21p_sin", "f21q_sin", "f21r_sin",
                  "f21s_sin", "f21t_sin", "f21u_sin", "f21v_sin", "f21x_sin",
                  "f21y_sin", "f21z_sin", "f21ac_sin", "f21aa_sin"):
        assert redirects[event] == ("geralt_move_follow", "rb16")
    # Same event family, different suffix/context: the generic whistle call remains separate.
    assert redirects["f41_any"] == ("geralt_call_teammate_hey_you", "rb16")

    # 2026-12-10 phrase matrix: each event sits on the pool whose reference texts
    # match the sheet phrase. cop.drop / civ.nophone keep their takes but carry no
    # event, so the beardlib table has no group for them at all.
    assert "cop.drop" not in table.by_slot
    assert "civ.nophone" not in table.by_slot
    threat_slots = {
        "civ.dontmove": ("f03b_any",),
        "civ.down": ("f03a_sin", "f03a_plu", "f02x_sin", "f02x_plu", "f02b_sin"),
        "civ.watch": ("g27",),
    }
    for slot, events in threat_slots.items():
        rows = table.by_slot[slot]
        group_id = rows[0]["group_id"]
        for event in events:
            assert redirects[event] == (group_id, "rb16")
        pool = root.find(f"./Sounds/random[@id='{group_id}']")
        assert pool is not None, slot
        assert [node.attrib["id"] for node in pool.findall("sound")] == [
            row["sound_id"] for row in rows
        ], slot


def test_the_clover_call_is_the_generic_hey_you_not_a_named_callout():
    """The user's 2026-12-08 ask (D142): Clover is called with "Hey, you.", not by name.

    The 8 `Call Clover` ids used to answer a `call_teammate.clover` slot with two purpose-authored
    `Lira!` takes (D139). That slot is withdrawn: the ids are back in the generic call slot, no
    slot or take carries the name, the `Lira!` sources ship nowhere, and `f21n_sin` is a
    `move.follow` come-code again, so the matcher cannot propose a name call either.
    """
    assert "call_teammate.clover" not in takes.load_slot_events()
    clover = [r for r in hila.load_cuts() if "Clover" in r["hila_speech"]]
    assert len(clover) == 8
    assert {r["slot"] for r in clover} == {"call_teammate.hey_you"}
    assert {r["cut_line"] for r in clover} == {"Hey, you."}
    picks = hila.load_picks()
    assert "call_teammate.clover" not in picks
    assert not [r for r in picks["call_teammate.hey_you"] if "Lira" in (r["clip_text"] or "")]
    assert "call_teammate.clover" not in {r["slot"] for r in hila.load_cuts()}
    assert "f21n_sin" in takes.load_slot_events()["move.follow"]


def test_a_take_answers_the_event_its_slot_names_not_only_its_pool():
    """D149: a line filed under a slot whose event it does not answer is moved, not documented.

    `loot.secured` is p27 "Loot Bag Secured" / p28 "That's all the loot bags", so it may confirm a
    bag; ordering the crew to grab one answers v51 and belongs to `callout.loot_move`. The three
    «Хватай это…» takes used to ship as p27/p28 confirmations, so a secured-bag event played
    "Grab this shit!".
    """
    from vo.pack_slots import MOVES, apply_moves  # noqa: E402

    rows = takes.load_takes(geralt.CONFIG.takes_csv, beardlib=True).rows
    confirmed = {r["clip_text"] for r in rows if r["slot"] == "loot.secured"}
    assert confirmed == {"Доставлено!"}
    got_all = {r["clip_text"] for r in rows if r["slot"] == "mission.got_all"}
    assert got_all == {"Это всё!", "Это все сумки!"}
    moved = {r["clip_text"] for r in rows if r["slot"] == "callout.loot_move"}
    assert {"Хватай это всё!", "Хватай это дерьмо!", "Вынесем это дерьмо!"} <= moved

    # a BeardLib callout row is routed by its own event, and a move must re-derive that plus the
    # sound id / ogg name, or the take keeps answering the event it was moved off
    for row in rows:
        if row["slot"] in ("loot.secured", "mission.got_all", "callout.loot_move"):
            expected = {
                "callout.loot_move": "v51",
                "loot.secured": "p27",
                "mission.got_all": "p28|v22",
            }[row["slot"]]
            assert row["event_ids"] == expected, row["source_file"]
            assert row["kind"] == ("slot" if row["slot"] == "loot.secured" else "callout")

    # the remap is idempotent, and every declared move names a real row
    live = {(r["slot"], r["source_file"]) for r in rows}
    slot_events = takes.load_slot_events()
    for (slot, source), dest in MOVES["rust_geralt"].items():
        # applied or not, the recording has to exist on exactly one of the two sides
        assert (slot, source) in live or (dest, source) in live, \
            f"declared move names a recording that is in neither slot: {source}"
        assert dest in slot_events or dest.startswith(("callout.", "mission."))
    assert apply_moves("rust_geralt", [dict(r) for r in rows], slot_events) == 0


def test_a_duplicate_take_is_not_a_mis_file_and_must_not_be_dropped():
    """D149: four Miranda recordings ship under two slots each, on purpose.

    They look like mis-files, but each of those slots carries its own ids and the builder deals
    them across the pool. Dropping the duplicate was tried: the emptied slot emitted id rows with
    no take and the builder shipped those ids silent. So the duplicate stays, and the audit says so.
    """
    rows = takes.load_takes(hila.CONFIG.takes_csv).rows
    by_source: dict[str, set[str]] = {}
    for row in rows:
        by_source.setdefault(row["source_file"], set()).add(row["slot"])
    shared = {src: slots for src, slots in by_source.items() if len(slots) > 1}
    assert len(shared) == 4
    assert {frozenset(v) for v in shared.values()} == {
        frozenset({"downed.need_help", "downed.want_fight"}),
        frozenset({"inspire.move", "inspire.run"}),
        frozenset({"mark.camera", "mark.generic"}),
    }


def test_a_misnamed_slot_is_renamed_not_repopulated():
    """D150: three slots were named after a neighbouring bark while their ids were right.

    g27 on the reference sheet is "Watch the Civilians", and both packs answered it with a line
    about watching the civilians, but the slot was called `civ.killthreat` with the `cut_line`
    "Bunker down" (a `civ.down` bark) and the token `intimidate_civilian`. g41x is FLASHBANG and
    was called `nade.generic`. Renaming re-keys the ids and takes together, so nothing goes silent —
    unlike a take-level move into an emptied pool.
    """
    slot_events = takes.load_slot_events()
    assert "civ.killthreat" not in slot_events and "nade.generic" not in slot_events
    assert slot_events["civ.watch"] == ["g27"]
    assert slot_events["nade.general"] == ["g41x_any"]

    # the sheet names the event, so the slot's own `cut_line` has to agree with it
    slot_rows = {}
    with (ROOT / "voice_lines_vox/voices.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["heister"] == "Hila" and r["bank"] == "regular_vox" \
                    and r["category"] and r["cut_line"]:
                slot_rows.setdefault(r["category"], r)
    assert slot_rows["civ.watch"]["cut_line"] == "Watch the civilians."
    assert slot_rows["nade.general"]["cut_line"] == "Flashbang!"

    # both packs and the Rust id table were re-keyed together: no row is left on the old name
    for path in (hila.CONFIG.takes_csv, geralt.CONFIG.takes_csv):
        with path.open(newline="", encoding="utf-8") as f:
            names = {r.get("category") for r in csv.DictReader(f)}
        assert not names & {"civ.killthreat", "nade.generic"}, path.name

    # g27's intent is watching civilians, which is `civ.ties`' token, not a hostage order
    with (ROOT / "voice_lines_vox/voices.csv").open(newline="", encoding="utf-8") as f:
        tokens = {r["category"]: r["intent"] for r in csv.DictReader(f)
                  if r["heister"] == "Rust" and r["intent"]}
    assert tokens["civ.watch"] == tokens["civ.ties"] == "watch_civs"


def test_the_inspire_surge_take_is_not_a_revive_hold():
    """D150: `revive.hold` is r02a "on my way" (g09 comes through `inspire.run`).

    "Pull yourself together! You've been through worse!" urges a *downed* teammate up, which is the
    f36x Inspire surge, so it belongs with "Get up! Back in the fight!" on `inspire.get_up`.
    """
    rows = takes.load_takes(hila.CONFIG.takes_csv).rows
    surge = [r["clip_text"] for r in rows if r["slot"] == "inspire.get_up"]
    assert "Get up and walk it off, you cry baby!" in surge
    holds = [r["clip_text"] for r in rows if r["slot"] == "revive.hold"]
    assert not any("Pull yourself together" in t for t in holds)
    assert len(holds) == 4


def test_the_old_exclusions_hold_no_stealth_shouts_and_no_svinopass():
    """The owner's standing exclusions: no свинопасс take ships, no shout on a stealth slot.

    The superseded `GERALT VOICE (PAYDAY 2).zip` holds a `Геральт-civ.down.mp3` that transcribes
    to "А ну, свинопасы! Живо на землю!" — that archive feeds no ledger row, and no ledger may
    ever carry the word. The bodybag callouts «Мешки тут!» / «Мешки здесь!» are `[Calling-out]`
    takes filed on `drop.body` (s13), which fires while the crew is still in stealth: they are
    declared in `pack_slots.EXCLUSIONS`, their rows keep provenance, and they carry no
    `event_ids`, so `load_takes(beardlib=True)` drops them and the pack ships vanilla for s13.
    """
    from vo.pack_slots import EXCLUSIONS

    ledgers = {"rust_geralt": geralt.CONFIG.takes_csv,
               "arivus_hoxton": CONFIGS["arivus"].takes_csv}
    for table, entries in EXCLUSIONS.items():
        with ledgers[table].open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        for (slot, source), reason in entries.items():
            hits = [r for r in rows if r["source_file"] == source]
            assert hits, f"{table}: excluded recording missing from the ledger: {source}"
            for r in hits:
                assert r["category"] == slot, (source, r["category"])
                assert r["event_ids"] == "", source
                assert r["state"] in {"left vanilla (unwritten)",
                                      "recorded (stream take pool)",
                                      "event-less (unshipped)",
                                      "recorded (no event, unshipped)"}, (source, r["state"])
                assert not r["route"], source
                assert reason in r["notes"], source

    text = (ROOT / "voice_lines_vox" / "voices.csv").read_text(encoding="utf-8-sig").lower()
    assert "свинопас" not in text, "voices.csv carries the свинопасс line"
    assert "geralt voice (payday 2)" not in text, \
        "voices.csv sources the superseded GERALT VOICE archive"


def test_phrase_and_bank_evidence_keep_their_destination_slot():
    """The sheet phrase routes some IDs; the bank walk overrides eight conflicting aliases.

    The phrase matrix keeps `Time to go` on g13|g17 (`move.go`), `Hurry` on g09
    (`inspire.run`), and the bank-unreachable `Move`/`Move it` lines on p14|p16
    (`inspire.move`). Where the streamed bank instead links a phrase ID to g18 or f40_any,
    the unique reachable event wins: `inspire.faster` or `move.this_way`, respectively.
    Refiled rows also carry their destination slot's canonical `slot_event_ids` and intent;
    the per-ID `event_ids` and sheet note remain as source evidence.
    """
    with CONFIGS["arivus"].takes_csv.open(newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r["kind"] == "id" and r["heister"] == "Hoxton"]
    by_stream = {r["stream_id"]: r for r in rows}
    phrase_rows = [r for r in rows
                   if r["category"] in {"move.go", "inspire.run", "inspire.move"}
                   and r["whisper_line"] in {"Time to go", "Time to go!", "Hurry",
                                             "Move", "Move it", "Move it!"}]
    assert len(phrase_rows) == 7, sorted(r["stream_id"] for r in phrase_rows)
    for r in phrase_rows:
        want = {"Time to go": ("move.go", "g13|g17"),
                "Time to go!": ("move.go", "g13|g17"),
                "Hurry": ("inspire.run", "g09"),
                "Move": ("inspire.move", "p14|p16"),
                "Move it": ("inspire.move", "p14|p16"),
                "Move it!": ("inspire.move", "p14|p16"),
               }[r["whisper_line"]]
        assert (r["category"], r["event_ids"]) == want, r["stream_id"]
        assert r["slot_event_ids"] == want[1]
        # D168: `move.go` is archived/silenced pending a dedicated «Пошли» recording.
        if r["category"] == "move.go":
            assert r["route"] == "" and r["state"] == "left vanilla (unwritten)"
        else:
            assert r["route"] == "stream"
        assert not r["sound_id"] and not r["group_id"] and not r["ogg_name"]

    bank_refiles = {
        "110232256": ("move.this_way", "f40_any"),
        "374392642": ("move.this_way", "f40_any"),
        "60087369": ("move.this_way", "f40_any"),
        "62193481": ("move.this_way", "f40_any"),
        "249376513": ("inspire.faster", "g18"),
        "297105486": ("inspire.faster", "g18"),
        "362703986": ("inspire.faster", "g18"),
        "672427020": ("inspire.faster", "g18"),
    }
    destination_maps = {
        "move.this_way": "f40_any",
        "inspire.faster": "g18",
    }
    destination_intents = {"move.this_way": "squad_move", "inspire.faster": "inspire"}
    for line_id, (slot, bank_event) in bank_refiles.items():
        row = by_stream[line_id]
        assert row["category"] == slot and row["state"] == "shipped (.stream)", row
        assert row["intent"] == destination_intents[slot], row
        assert row["slot_event_ids"] == destination_maps[slot], row
        assert row["route"] == "stream" and row["take_index"] and row["source_file"], row
        assert f"bank: {bank_event}" in row["notes"], row
