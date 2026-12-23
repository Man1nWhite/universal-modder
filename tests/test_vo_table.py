"""`voice_lines_vox/voices.csv`: the one voice table under `voice_lines_vox/` (D164).

One row per (bank, id) or per take, across the five kept heisters (Clover, Hoxton, Hila, Rust,
Sydney), keyed to the reference archives and loose source takes under `references/voice/`.
Since D145 the table is not a report but the **build input**: `tools/vo/ledger.py` reads it back
and the two pack builders render from it. These tests keep that contract honest:

* the schema, the per-heister totals and the one-file rule;
* every row's state/route/`take_index` agreeing with the packs that ship today;
* `kind=slot`/`callout` rows covering exactly the clips the BeardLib pack ships.
"""
from __future__ import annotations

import csv
import io
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import FIELDS, beardlib_names, event_key, pool_key, pools, route_of  # noqa: E402
import sevenzip_pack  # noqa: E402

EXPECTED = {"Clover": 306, "Hila": 2207, "Hoxton": 6023, "Rust": 4295, "Sydney": 2126}
VOICES = VOX / "voices.csv"
BANK_ONLY_ARIVUS_IDS = frozenset({
    "7447989", "27994648", "186725058", "189384261", "251079634",
    "30173123", "116436974", "174236759",
})
BANKS = {
    "Clover": {"robbers_mission_gen"},
    "Hoxton": {"robbers_mission_gen", "regular_vox"},
    "Hila": {"regular_vox", "robbers_mission_gen"},
    "Rust": {"char_rust", "robbers_mission_gen"},
    "Sydney": {"char_sydney", "robbers_mission_gen"},
}


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _rows() -> list[dict]:
    return _read_csv(VOICES)


def _hila() -> list[dict]:
    return [r for r in _rows() if r["heister"] == "Hila"]


def _rust() -> list[dict]:
    return [r for r in _rows() if r["heister"] == "Rust"]


def test_schema_totals_and_kinds():
    with VOICES.open(newline="", encoding="utf-8") as f:
        assert list(csv.DictReader(f).fieldnames or []) == FIELDS
    rows = _rows()
    assert len(rows) == sum(EXPECTED.values()) == 14957
    for heister, n in EXPECTED.items():
        rs = [r for r in rows if r["heister"] == heister]
        assert len(rs) == n, f"{heister}: {len(rs)} != {n}"
        assert {r["bank"] for r in rs} == BANKS[heister], heister
    # one row per id x event: the id key is (bank, id, event)
    keys = [(r["bank"], r["stream_id"], r["event_ids"]) for r in rows if r["kind"] == "id"]
    assert len(keys) == len(set(keys))
    assert all(r["stream_id"].isdigit() for r in rows if r["kind"] == "id")
    beardlib_kinds = {"slot", "callout"}
    assert all(not r["stream_id"] for r in rows if r["kind"] in beardlib_kinds)
    assert {r["kind"] for r in rows} == {"id", "slot", "callout"}
    assert any(c["kind"] == "slot" for c in rows if c["heister"] == "Rust")
    assert any(c["kind"] == "callout" for c in rows if c["heister"] == "Rust")
    assert {(r["heister"], r["bank"]) for r in rows if r["kind"] in beardlib_kinds} == {
        ("Rust", "char_rust"), ("Rust", "robbers_mission_gen"),
        ("Hila", "robbers_mission_gen"), ("Hoxton", "regular_vox")}


def test_one_table_and_no_per_heister_ledgers():
    assert {p.name for p in VOX.glob("*.csv")} == {"voices.csv", "intent_audit.csv"}
    assert list(VOX.glob("big_table*.csv")) == []


def test_pools_and_lines_match_the_source_tables():
    """Event-keyed routing: every row's pool identity is exactly its event id(s)."""
    ledger_rows = _rows()
    char_rust_ids = {r["stream_id"] for r in ledger_rows if r["bank"] == "char_rust" and r["stream_id"]}

    for r in ledger_rows:
        assert pool_key(r) == event_key(r), r
        if r["kind"] in {"slot", "callout"}:
            continue
        if r["heister"] == "Hila" and r["bank"] == "regular_vox":
            assert r["community_line"].strip(), r
            assert r["cut_line"].strip(), r
        elif r["heister"] == "Hila":
            assert r["cut_line"].strip(), r
        elif r["heister"] == "Rust" and r["bank"] == "char_rust":
            if r["state"] == "left vanilla (unwritten)":
                continue
            assert r["stream_id"] in char_rust_ids, r


def test_the_sheet_rows_carry_only_the_sheet_record():
    side = ROOT / "references" / "sheets" / "community_inventory.csv"
    with side.open(newline="", encoding="utf-8") as f:
        sheet_rows = list(csv.DictReader(f))
    assert len(sheet_rows) == 1379
    assert {r["heister"] for r in sheet_rows} == {"Clover", "Hila"}
    assert sum(1 for r in sheet_rows if r["heister"] == "Clover") == 1377
    assert sum(1 for r in sheet_rows if r["heister"] == "Hila") == 2
    for r in sheet_rows:
        assert r["stream_id"].isdigit(), r
        assert r["bank"] in {"regular_vox", "robbers_mission_gen"}, r
        assert r["sheet_needs_review"] in {"true", "false"}, r
        assert r["community_line"].strip(), r
    assert not [r for r in _rows() if r["kind"] == "sheet"]


def test_routes_and_take_indices_match_the_shipped_hila_manifests():
    """The Hila pack is dealt by this ledger: the shipped manifests are the oracle."""
    with sevenzip_pack.Archive(ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.7z") as zf:
        def manifest(name: str) -> dict[tuple[str, str], dict]:
            # one manifest row per id x event
            text = zf.read(f"Miranda Lawson VO over Hila Stream/{name}").decode("utf-8")
            return {(r["hila_id"], r["event_ids"]): r
                    for r in csv.DictReader(io.StringIO(text))}
        regular = manifest("hila_stream_map.csv")
        mission = manifest("hila_mission_stream_map.csv")
        xml = zf.read("Miranda Lawson VO over Hila Stream/main.xml").decode("utf-8")

    rows = [r for r in _hila() if r["kind"] == "id"]
    # row counts are per id x event; the pack deals distinct ids
    assert len({r["stream_id"] for r in rows
                if r["state"] == "shipped (.stream)"}) == 811
    assert sum(1 for r in rows if route_of(r) == "hybrid") == 76
    pools_by_bank = {
        bank: pools([r for r in _hila() if r["bank"] == bank])
        for bank in ("regular_vox", "robbers_mission_gen")
    }

    def _manifest_take(row: dict[str, str]) -> str:
        """Manifest numbering: event-pool position of the asserted clip."""
        takes_ = pools_by_bank[row["bank"]].get(pool_key(row)) or []
        spec = (row["source_file"], row["t_start"], row["t_end"], row.get("splits", ""))
        for i, t in enumerate(takes_, 1):
            if (t.get("source_file") or t.get("source_ogg") or "",
                    t["t_start"], t["t_end"], t.get("splits", "")) == spec:
                return str(i)
        return row["take_index"]  # event-less rows keep their asserted index

    for r in rows:
        key = (r["stream_id"], r["event_ids"])
        m = regular[key] if r["bank"] == "regular_vox" else mission[key]
        if m["take_index"]:
            assert _manifest_take(r) == m["take_index"], r
        else:
            assert r["take_index"] == "", r
        assert r["source_file"] == m["source_ogg"], r
        assert r["t_start"] == m["t_start"] and r["t_end"] == m["t_end"], r
        if route_of(r) == "stream":
            assert not m["skipped"], r
        if route_of(r) == "hybrid":
            assert m["skipped"] == "vorbis id left vanilla", r
            assert f'<redirect id="{r["event_ids"]}"' in xml, r
            # event-named pools: the redirect points at the event, not the group
            assert f'to="{r["event_ids"]}" prefix="rb21"' in xml, r
    fallback = [r for r in rows if route_of(r) == "hybrid"]
    assert {r["group_id"] for r in fallback} == {
        "mira_ammo_low", "mira_anticipation", "mira_assault_incoming", "mira_assault_ready",
        "mira_civ_ties", "mira_civ_watch", "mira_mark_camera_stealth",
        "mira_mark_cloaker", "mira_mark_dozer", "mira_mark_shield",
        "mira_mark_sniper", "mira_mark_taser", "mira_taunt"}


def test_hoxton_arivus_rows_use_the_id_keyed_stream_route():
    rows = [r for r in _rows() if r["heister"] == "Hoxton"]
    regular = [r for r in rows if r["bank"] == "regular_vox"]
    regular_ids = [r for r in regular if r["kind"] == "id"]
    mission = [r for r in rows if r["bank"] == "robbers_mission_gen" and r["kind"] == "id"]
    pool_rows = [r for r in regular if r["kind"] in {"slot", "callout"}]

    # one row per id x event: id-level facts count distinct ids
    assert len({r["stream_id"] for r in regular_ids}) == 1566
    shipped = [r for r in regular_ids if r["state"] == "shipped (.stream)"]
    vanilla = [r for r in regular_ids if r["state"] == "left vanilla (unwritten)"]
    assert len({r["stream_id"] for r in shipped}) == 1224
    assert len({r["stream_id"] for r in vanilla}) == 342
    assert all(route_of(r) == "stream" and r["take_index"] for r in shipped)
    assert all(r["source_file"] and r["t_start"] and r["t_end"] for r in shipped)
    assert all(not route_of(r) and not r["take_index"] for r in vanilla)
    assert len(pool_rows) == 590
    assert all(r["state"] == "recorded (stream take pool)" and not route_of(r)
               for r in pool_rows)

    mission_shipped = [r for r in mission if r["state"] == "shipped (.stream, mission bank)"]
    mission_vanilla = [r for r in mission if r["state"] == "left vanilla (unwritten)"]
    assert len({r["stream_id"] for r in mission}) == 604
    assert len({r["stream_id"] for r in mission_shipped}) == 470
    assert len({r["stream_id"] for r in mission_vanilla}) == 134
    assert all(route_of(r) == "stream" and r["source_file"] and r["t_start"] and r["t_end"]
               for r in mission_shipped)
    assert all(not route_of(r) and not r["take_index"] for r in mission_vanilla)
    assert all(not r["prefix"] for r in rows)
    # only the recorded takes the three rb5 event redirects play carry a group
    tagged = [(r["kind"], r["event_ids"], r["group_id"], r["source_file"])
              for r in rows if r["group_id"]]
    assert sorted(tagged) == [
        ("slot", "f21ab_sin", "arivus_call_miranda", "миранда.1.mp3"),
        ("slot", "f21w_sin", "arivus_call_geralt", "геральт.1.mp3"),
        ("slot", "f21w_sin", "arivus_call_geralt", "геральт.2.mp3"),
        ("slot", "f21w_sin", "arivus_call_geralt", "геральт.3.mp3"),
        ("slot", "f21w_sin", "arivus_call_geralt", "геральт.4.mp3"),
        ("slot", "g92", "arivus_gage_found", "нашли.1.mp3"),
        ("slot", "g92", "arivus_gage_found", "нашли.2.mp3"),
        ("slot", "g92", "arivus_gage_found", "нашёл.1.mp3"),
    ]


def test_hoxton_preserves_blank_and_g23_bank_mismatch_adjudications():
    ids = {r["stream_id"]: r for r in _rows()
           if r["heister"] == "Hoxton" and r["bank"] == "regular_vox" and r["kind"] == "id"}
    # the id answers g17 but ships nothing: the adjudication was never about its (absent) take
    assert ids["156284016"]["event_ids"] == "g17" and ids["156284016"]["state"] == "left vanilla (unwritten)"
    promoted = {
        "101759875": "g51", "111001935": "g24", "154429687": "f03a_sin",
        "220377451": "f03a_sin", "362945805": "g24",
        "368561768": "g50", "97615609": "g50", "421242775": "g16",
        "519575314": "a01x_any", "590360786": "g43", "750784848": "g50",
        "83109057": "g43", "87838968": "g50", "876239921": "f03a_sin",
    }
    for line_id, want_ev in promoted.items():
        row = ids[line_id]
        assert row["event_ids"] == want_ev and row["state"] == "shipped (.stream)", row
        assert route_of(row) == "stream" and row["take_index"] and row["source_file"], row


def test_hoxton_multi_event_aliases_keep_their_pool_backed_source_classes():
    ids = {r["stream_id"]: r for r in _rows()
           if r["heister"] == "Hoxton" and r["bank"] == "regular_vox" and r["kind"] == "id"}
    follow_name_calls = {
        "11669749", "12220358", "1782828", "236512", "19371893", "28337680",
        "283555", "31546519", "32339927", "38382499", "41499291", "64388200",
        "67390034",
    }
    come_with_me = {"1164531", "15336978", "25562705", "2620068", "28495002", "31876325"}
    named_calls = {
        "104016206", "1255800", "144619498", "230387244", "2347806", "275699038",
        "31445723", "38060295", "394662236", "49833669", "54638662", "629696759",
        "79022201",
    }
    # one row per id x event now: the cells are single events, so the claim is
    # the per-id set of them
    rows_by_id: dict[str, list[dict]] = {}
    for r in _rows():
        if r["heister"] == "Hoxton" and r["bank"] == "regular_vox" and r["kind"] == "id":
            rows_by_id.setdefault(r["stream_id"], []).append(r)

    def _events_of(line_id: str) -> set[str]:
        return {e for r in rows_by_id[line_id] for e in r["event_ids"].split("|") if e}

    named_extra = named_calls | {"36972299", "656129944"}
    named_sets = {tuple(sorted(_events_of(i))) for i in named_extra}
    # the named-call route claims its own four events; one line carries the single-event form
    assert named_sets == {
        ("f13d_sin", "f13l_sin", "f21d_sin", "f21l_sin"),
        ("f13q_sin",),
    }, named_sets
    for line_id in named_extra:
        assert ids[line_id]["state"] == "shipped (.stream)" and ids[line_id]["take_index"], ids[line_id]
    follow_mega = {"f21a_sin", "f21aa_sin", "f21ab_sin", "f21ac_sin", "f21b_sin", "f21c_sin",
                   "f21d_sin", "f21l_sin", "f21m_sin", "f21n_sin", "f21o_sin", "f21p_sin",
                   "f21q_sin", "f21r_sin", "f21s_sin", "f21t_sin", "f21u_sin", "f21v_sin",
                   "f21w_sin", "f21x_sin", "f21y_sin", "f21z_sin"}
    for line_id in follow_name_calls | come_with_me:
        assert _events_of(line_id) == follow_mega, line_id
        assert ids[line_id]["state"] == "shipped (.stream)" and ids[line_id]["take_index"], ids[line_id]


def test_routes_names_and_events_match_the_shipped_geralt_main_xml():
    with sevenzip_pack.Archive(ROOT / "dist/Geralt/Geralt_VO_over_Rust.7z") as zf:
        xml = zf.read("Geralt VO over Rust/main.xml").decode("utf-8")
        oggs = {n.rsplit("/", 1)[-1] for n in zf.namelist() if n.endswith(".ogg")}

    rows = _rust()
    clips = [r for r in rows if r["kind"] in {"slot", "callout"}]
    shipped = [r for r in clips if route_of(r)]
    # names derive from the shipped clips only: event-less excluded takes ship no Ogg
    # and must not suffix-count their event (single-take pools stay unsuffixed).
    names = beardlib_names(shipped)

    def name_of(r: dict) -> tuple[str, str]:
        return names[(r["heister"], event_key(r), (r["take_index"] or "").strip())]

    assert len(clips) == 317
    assert len(shipped) == 308
    assert {name_of(r)[1] for r in shipped} | {"silence.ogg"} == oggs
    assert len({name_of(r)[0] for r in shipped}) == 308
    assert len({r["group_id"] for r in shipped}) == 96
    root = ET.fromstring(xml)
    sounds = {el.get("id"): el.get("path") for el in root.find("Sounds").findall("sound")}
    redirects = {el.get("id"): el.get("to")
                 for el in root.find("Sounds").findall("redirect")}
    # every shipped clip is a <sound> carrying its Ogg path, and its event
    # redirects into the event-named pool (the XML ids are events, not groups)
    for r in shipped:
        sid, ogg = name_of(r)
        assert sounds.get(sid) == ogg, sid
        ev = event_key(r)
        assert redirects.get(ev) == ev, ev
    # every beardlib id row belongs to a shipping group on the same prefix, and
    # its event is answered by the pack — voiced or silenced — except the two
    # dsp variants the table has always left falling through (the old pack's
    # 288 redirects never named them either).
    shipped_groups = {r["group_id"] for r in shipped}
    group_prefix = {r["group_id"]: r["prefix"] for r in shipped}
    answered = set(redirects)
    unanswered: set[str] = set()
    for r in rows:
        if r["kind"] != "id" or route_of(r) != "beardlib":
            continue
        assert r["group_id"] in shipped_groups, r["stream_id"]
        assert r["prefix"] == group_prefix[r["group_id"]], r["stream_id"]
        ev = event_key(r)
        if ev not in answered:
            unanswered.add(ev)
    assert unanswered == {"fri_dsp_radio_checking_1", "mex_dsp_radio_checking_1"}


def test_kind_is_the_ledger_row_type_and_never_comes_back_from_a_projection():
    for heister, bank in (("Hila", "regular_vox"), ("Rust", "char_rust")):
        rows = [r for r in _rows() if r["heister"] == heister and r["bank"] == bank]
        id_rows = [r for r in rows if r["stream_id"]]
        assert all(r["kind"] == "id" for r in id_rows), heister
        assert all(r["stream_id"] for r in rows if r["kind"] == "id"), heister
        assert all(not r["stream_id"] and r["take_index"]
                   for r in rows if r["kind"] in ("slot", "callout")), heister
