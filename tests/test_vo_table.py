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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import (  # noqa: E402
    FIELDS, beardlib_names, event_key, merge_id_rows, pool_key, pools, route_of,
)
import sevenzip_pack  # noqa: E402

#: per-heister row counts (one row per event, D184)
EXPECTED = {"Clover": 306, "Hila": 2145, "Hoxton": 6128, "Rust": 2465, "Sydney": 1310}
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
    assert len(rows) == sum(EXPECTED.values()) == 12354
    for heister, n in EXPECTED.items():
        rs = [r for r in rows if r["heister"] == heister]
        assert len(rs) == n, f"{heister}: {len(rs)} != {n}"
        assert {r["bank"] for r in rs} == BANKS[heister], heister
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
        def manifest(name: str) -> dict[str, dict]:
            text = zf.read(f"Miranda Lawson VO over Hila Stream/{name}").decode("utf-8")
            return {r["hila_id"]: r for r in csv.DictReader(io.StringIO(text))}
        regular = manifest("hila_stream_map.csv")
        mission = manifest("hila_mission_stream_map.csv")
        xml = zf.read("Miranda Lawson VO over Hila Stream/main.xml").decode("utf-8")

    # one row per event (D184): the manifest row is the id's merged row
    rows = list(merge_id_rows([r for r in _hila() if r["kind"] == "id"], "hila").values())
    assert sum(1 for r in rows if r["state"] == "shipped (.stream)") == 811
    assert sum(1 for r in rows if route_of(r) == "hybrid") == 76
    pools_by_bank = {
        bank: pools([r for r in _hila() if r["bank"] == bank])
        for bank in ("regular_vox", "robbers_mission_gen")
    }

    def _manifest_take(row: dict[str, str]) -> str:
        """Manifest numbering: position of the asserted clip in the first event's pool."""
        first_pk = pool_key(row).split("|", 1)[0] if pool_key(row) else ""
        takes_ = pools_by_bank[row["bank"]].get(first_pk) or []
        spec = (row["source_file"], row["t_start"], row["t_end"], row.get("splits", ""))
        for i, t in enumerate(takes_, 1):
            if (t.get("source_file") or t.get("source_ogg") or "",
                    t["t_start"], t["t_end"], t.get("splits", "")) == spec:
                return str(i)
        return row["take_index"]  # event-less rows keep their asserted index

    for r in rows:
        m = regular[r["stream_id"]] if r["bank"] == "regular_vox" else mission[r["stream_id"]]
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
            for ev in (r["event_ids"] or "").split("|"):
                if ev:
                    # event-keyed fallback (D184): each event redirects to its own pool
                    assert f'<redirect id="{ev}" to="{ev}" prefix="rb21"' in xml, r
    fallback = [r for r in rows if route_of(r) == "hybrid"]
    assert {ev for r in fallback for ev in r["event_ids"].split("|") if ev} == {
        "f30x_any", "f31x_any", "f32x_any", "f33x_any", "f34x_any", "g25", "g26", "g27",
        "g50", "g70", "g81x_plu", "g90", "i01x_any"}


def test_hoxton_arivus_rows_use_the_id_keyed_stream_route():
    rows = [r for r in _rows() if r["heister"] == "Hoxton"]
    # one row per event (D184): the id-level facts live on the merged rows
    merged = list(merge_id_rows([r for r in rows if r["kind"] == "id"], "hoxton").values())
    regular_ids = [r for r in merged if r["bank"] == "regular_vox"]
    mission = [r for r in merged if r["bank"] == "robbers_mission_gen"]
    pool_rows = [r for r in rows if r["bank"] == "regular_vox" and r["kind"] in {"slot", "callout"}]

    assert len(regular_ids) == 1566
    shipped = [r for r in regular_ids if r["state"] == "shipped (.stream)"]
    vanilla = [r for r in regular_ids if r["state"] == "left vanilla (unwritten)"]
    assert len(shipped) == 1224 and len(vanilla) == 342
    assert all(route_of(r) == "stream" and r["take_index"] for r in shipped)
    assert all(r["source_file"] and r["t_start"] and r["t_end"] for r in shipped)
    assert all(not route_of(r) and not r["take_index"] for r in vanilla)
    assert len(pool_rows) == 590
    assert all(r["state"] == "recorded (stream take pool)" and not route_of(r)
               for r in pool_rows)

    mission_shipped = [r for r in mission if r["state"] == "shipped (.stream, mission bank)"]
    mission_vanilla = [r for r in mission if r["state"] == "left vanilla (unwritten)"]
    assert len(mission) == 604 and len(mission_shipped) == 470 and len(mission_vanilla) == 134
    assert all(route_of(r) == "stream" and r["source_file"] and r["t_start"] and r["t_end"]
               for r in mission_shipped)
    assert all(not route_of(r) and not r["take_index"] for r in mission_vanilla)
    assert all(not r["prefix"] and "group_id" not in r for r in rows)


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
    ids = {r["stream_id"]: r
           for r in merge_id_rows([r for r in _rows()
                                  if r["heister"] == "Hoxton" and r["bank"] == "regular_vox"
                                  and r["kind"] == "id"], "hoxton").values()}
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
    named_cells = {ids[i]["event_ids"] for i in named_calls | {"36972299", "656129944"}}
    # the named-call route claims its own pair of events; one line carries the single-event
    # form — a merged row's claim is its split rows' events rejoined (D184)
    assert named_cells <= {"f13d_sin|f13l_sin|f21d_sin|f21l_sin", "f13q_sin"}, named_cells
    assert named_cells == {"f13d_sin|f13l_sin|f21d_sin|f21l_sin", "f13q_sin"}
    for line_id in named_calls | {"36972299", "656129944"}:
        assert ids[line_id]["state"] == "shipped (.stream)" and ids[line_id]["take_index"], ids[line_id]
    follow_mega = ("f21a_sin|f21aa_sin|f21ab_sin|f21ac_sin|f21b_sin|f21c_sin|f21d_sin|"
                   "f21l_sin|f21m_sin|f21n_sin|f21o_sin|f21p_sin|f21q_sin|f21r_sin|"
                   "f21s_sin|f21t_sin|f21u_sin|f21v_sin|f21w_sin|f21x_sin|f21y_sin|f21z_sin")
    for line_id in follow_name_calls | come_with_me:
        assert ids[line_id]["event_ids"] == follow_mega, ids[line_id]
        assert ids[line_id]["state"] == "shipped (.stream)" and ids[line_id]["take_index"], ids[line_id]


def test_routes_names_and_events_match_the_shipped_geralt_main_xml():
    with sevenzip_pack.Archive(ROOT / "dist/Geralt/Geralt_VO_over_Rust.7z") as zf:
        xml = zf.read("Geralt VO over Rust/main.xml").decode("utf-8")
        oggs = {n.rsplit("/", 1)[-1] for n in zf.namelist() if n.endswith(".ogg")}

    rows = _rust()
    clips = [r for r in rows if r["kind"] in {"slot", "callout"}]
    shipped = [r for r in clips if route_of(r)]
    # names derive from the shipped clips only: event-less excluded takes ship no Ogg
    # and must not count toward a pool (single-take pools stay unsuffixed). One row per
    # event (D184): the pool is the event and names are keyed (heister, event, clip).
    names = beardlib_names(shipped)

    def name_of(r: dict) -> tuple[str, str, str]:
        return names[(r["heister"], r["event_ids"],
                      (r["source_file"], r["t_start"], r["t_end"]))]

    assert len(clips) == 317
    assert len(shipped) == 308
    assert {name_of(r)[1] for r in shipped} | {"silence.ogg"} == oggs
    assert len({name_of(r)[0] for r in shipped}) == 308
    assert len({r["event_ids"] for r in shipped}) == 151
    by_take = {(r["source_file"], r["take_index"]): r for r in shipped}
    for r in rows:
        if r["kind"] == "id" and route_of(r) == "beardlib":
            # an id row asserts a shipped take: the clip of its source at its legacy
            # take position (group ids are gone; the pair names the take)
            c = by_take[(r["source_file"], r["take_index"])]
            assert r["prefix"] == c["prefix"], (r["stream_id"], "prefix")
            sid, ogg, _pos = name_of(c)
            assert f'<sound id="{sid}" path="{ogg}"/>' in xml
            assert f'<redirect id="{c["event_ids"]}" to="{c["event_ids"]}" prefix="rb16"/>' in xml


def test_kind_is_the_ledger_row_type_and_never_comes_back_from_a_projection():
    for heister, bank in (("Hila", "regular_vox"), ("Rust", "char_rust")):
        rows = [r for r in _rows() if r["heister"] == heister and r["bank"] == bank]
        id_rows = [r for r in rows if r["stream_id"]]
        assert all(r["kind"] == "id" for r in id_rows), heister
        assert all(r["stream_id"] for r in rows if r["kind"] == "id"), heister
        assert all(not r["stream_id"] and r["take_index"]
                   for r in rows if r["kind"] in ("slot", "callout")), heister
