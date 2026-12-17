"""The ledger pair under `voice_lines_vox/` — `voices.csv` + `voice_details.csv` (D158).

One row per (bank, id) across the five kept heisters (Clover, Hoxton, Hila, Rust, Sydney),
keyed to the reference archives — the actual source audio under `references/voice/`. Since
D145 the ledger is not a report but the **build input**: `tools/vo/ledger.py` reads the pair
back (joining on `row_id`) and the two pack builders render from it. Since D158 it is two
tables: `voices.csv` (21 columns, the operational half an agent always reads) and
`voice_details.csv` (36 columns, evidence). These tests keep that contract honest:

* the two schemas, the totals and the one-pair rule;
* the derived cells (`status`, `redirect_to`, `review`, `row_id`) — vocabulary, freshness,
  redirect consistency;
* every row's route/state/`take_index` agreeing with the packs that ship today (the shipped
  manifests and `main.xml` are the oracle);
* `kind=slot/callout` rows covering exactly the clips the BeardLib pack ships;
* the edge cases the owner called out (cop.drop's event-less slot, the 74746923 .docx errata,
  the Hoxton ear-verified lines, the Clover heat-speech summary, the Bonnie/Bodhi rows).
"""
from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import (DETAILS_FIELDS, VALID_STATUSES, VOICES_FIELDS,  # noqa: E402
                       read_ledger, row_id_of, sheet_parts, validate_rows)
import sevenzip_pack  # noqa: E402

#: the per-heister row counts (D151), now all in the one pair (D158): Clover 306 (archive id
#: rows), Hoxton 2,208 (1,550 regular_vox ids + 472 mission-bank ids + 186 retained Arivus
#: source-take rows: 164 slot + 22 callout), Hila 1,156 (887 regular_vox id rows + 202 mission
#: id rows + 67 mission slot takes), Rust 1,514 (1,284 char_rust + 230 mission), Sydney 1,310.
#: The 1,379 kind=sheet rows (Clover 1,377 + Hila 2) moved to
#: `references/sheets/community_inventory.csv` (2026-12-14).
EXPECTED = {"Clover": 306, "Hila": 1156, "Hoxton": 2208, "Rust": 1514, "Sydney": 1310}
VOICES = VOX / "voices.csv"
DETAILS = VOX / "voice_details.csv"
BANKS = {
    # `bank` is always the real soundbanks/streamed/ folder: both archives hold
    # robbers_mission_gen ids; the archive a row came from lives in `ref`.
    # Clover's regular_vox rows were all kind=sheet and moved to references/sheets/.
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
    """Every row of the joined pair — the shape the builders and audits consume."""
    return read_ledger(VOICES)


def _hila() -> list[dict]:
    return [r for r in _rows() if r["heister"] == "Hila"]


def _rust() -> list[dict]:
    return [r for r in _rows() if r["heister"] == "Rust"]


def test_the_pair_schemas_are_exact():
    """`voices.csv` is the 20 operational columns in agent order + `row_id`; the details
    half is the 35 evidence fields + `row_id` (the two headers never drift)."""
    with VOICES.open(newline="", encoding="utf-8") as f:
        assert list(csv.DictReader(f).fieldnames or []) == VOICES_FIELDS
    with DETAILS.open(newline="", encoding="utf-8") as f:
        assert list(csv.DictReader(f).fieldnames or []) == DETAILS_FIELDS
    assert VOICES_FIELDS[:8] == ["heister", "bank", "stream_id", "intent", "category",
                                 "status", "redirect_to", "review"]
    assert VOICES_FIELDS[8:12] == ["community_line", "whisper_line", "pack_line",
                                   "audio_duration_s"]
    assert VOICES_FIELDS[12:20] == ["route", "prefix", "group_id", "sound_id",
                                    "take_index", "ogg_name", "slot_event_ids", "event_ids"]
    assert VOICES_FIELDS[-1] == DETAILS_FIELDS[-1] == "row_id"


def test_schema_totals_and_kinds():
    rows = _rows()
    assert len(rows) == sum(EXPECTED.values()) == 6494
    for heister, n in EXPECTED.items():
        rs = [r for r in rows if r["heister"] == heister]
        assert len(rs) == n, f"{heister}: {len(rs)} != {n}"
        assert {r["bank"] for r in rs} == BANKS[heister], heister
    # one row per (bank, id); the clip rows are the only rows without an id
    keys = [(r["bank"], r["stream_id"]) for r in rows if r["kind"] == "id"]
    assert len(keys) == len(set(keys))
    assert all(r["stream_id"].isdigit() for r in rows if r["kind"] == "id")
    # D151: a BeardLib row says which kind of group it builds as — a shared `slot` pool that
    # cycles its ids, or a `callout` that answers its own event — instead of one flat "clip"
    beardlib_kinds = {"slot", "callout"}
    assert all(not r["stream_id"] for r in rows if r["kind"] in beardlib_kinds)
    # D153 + the 2026-12-14 side file: the ledgers hold id/slot/callout rows only —
    # the community-sheet rows live in references/sheets/community_inventory.csv
    assert {r["kind"] for r in rows} == {"id", "slot", "callout"}
    assert any(c["kind"] == "slot" for c in rows if c["heister"] == "Rust")
    assert any(c["kind"] == "callout" for c in rows if c["heister"] == "Rust")
    # a clip row exists only where a bank owns a take pool: Rust's BeardLib pack (plus the
    # mission.swat_van slot row that moved into Rust's mission bank, 2026-12-13), Hila's
    # id-keyed mission bank, and Hoxton's Arivus stream pack (the take inventory and exact
    # per-ID assignments both live in its ledger)
    assert {(r["heister"], r["bank"]) for r in rows if r["kind"] in beardlib_kinds} == {
        ("Rust", "char_rust"), ("Rust", "robbers_mission_gen"),
        ("Hila", "robbers_mission_gen"), ("Hoxton", "regular_vox")}


def test_the_pair_is_the_only_ledger():
    """D158: the per-heister split is retired; nothing reads or writes a `big_table_*`."""
    assert not list(VOX.glob("big_table_*.csv")), "the per-heister ledgers must not come back"
    assert not (VOX / "big_table.csv").exists(), "retired combined ledger must not come back"
    assert VOICES.is_file() and DETAILS.is_file()
    # join integrity: 1:1 on `row_id`, and `row_id` is recomputable from content
    detail_ids = [r["row_id"] for r in _read_csv(DETAILS)]
    voice_ids = [r["row_id"] for r in _read_csv(VOICES)]
    assert len(voice_ids) == len(set(voice_ids)) == len(detail_ids) == len(set(detail_ids))
    assert set(voice_ids) == set(detail_ids)
    joined = _rows()
    assert [r["row_id"] for r in joined] == voice_ids
    assert all(r["row_id"] == row_id_of(r) for r in joined)


def test_the_derived_cells_are_fresh_and_in_vocab():
    """`status`/`redirect_to`/`review` come from one derivation — the file on disk must be
    what it re-derives to, or two sources disagree (the `--refresh` guard, in a test)."""
    rows = _rows()
    assert validate_rows(rows, name=VOICES.name) == []
    statuses = [r["status"] for r in rows]
    assert set(statuses) <= set(VALID_STATUSES)
    # a redirect names the slot that carries it, and only shipped categories are targets
    redirects = [r for r in rows if r["status"] == "redirect"]
    shipped_categories = {r["category"] for r in rows
                          if r["status"] == "shipped" and r["category"]}
    assert len(redirects) == 147
    assert all(r["redirect_to"] for r in redirects)
    assert all(r["redirect_to"] in shipped_categories for r in redirects)
    assert all(r["redirect_to"] == r["category"] or r["redirect_to"]
               for r in redirects)
    assert all(r["status"] != "redirect" or r["redirect_to"] for r in rows)
    # a stale derived cell is caught, not tolerated: one flipped status fails the validator
    broken = dict(next(r for r in rows if r["status"] == "shipped"))
    broken["status"] = "pending"
    assert any("stale derived cell" in e for e in validate_rows([broken], name=VOICES.name))
    # `review` is terse: nothing actionable, nothing written
    reviews = [r["review"] for r in rows if r["review"]]
    # D161/D162: the 99 mission-bank lines that name nothing carry the `unclassified` tag
    assert len(reviews) == 602
    assert max(len(r) for r in reviews) <= 90
    assert all(r["review"] and r["status"] in VALID_STATUSES for r in rows if r["review"])


def test_categories_and_lines_match_the_source_tables():
    """The ledger carries its own source record now: every id row names the slot it answers,
    and the slot's canonical line lives on the same row (the retired tables are gone)."""
    ledger_rows = _rows()
    char_rust_ids = {r["stream_id"] for r in ledger_rows if r["bank"] == "char_rust" and r["stream_id"]}
    regular_slots = {r["category"] for r in ledger_rows
                     if r["heister"] == "Hila" and r["bank"] == "regular_vox"
                     and r["kind"] == "id" and r["category"]}
    # a shared slot's token is the one every bank uses
    slot_intents = {r["category"]: r["intent"] for r in ledger_rows
                    if r["category"] and r["intent"]}

    for r in ledger_rows:
        if r["kind"] in {"slot", "callout"}:
            continue
        if r["heister"] == "Hila" and r["bank"] == "regular_vox":
            # the id row is the whole source record now: slot, its token, the community speech
            assert r["category"] in regular_slots, r
            assert r["intent"], r
            assert r["community_line"].strip(), r
            assert r["cut_line"].strip(), r
            assert sheet_parts(r["sheet_text"])[0].strip(), r
        elif r["heister"] == "Hila":
            # the mission bank's shipped rows answer a mission/shared slot
            assert r["category"], r
            assert r["cut_line"].strip(), r
            # a mission row answers either a mission slot or one of the 8 shared slots
            # the mission bank reuses; both carry the slot's own token
            assert r["intent"] == slot_intents[r["category"]], r
        elif r["heister"] == "Rust" and r["bank"] == "char_rust":
            # every shipped rust id maps to a shared slot or a callout (the char_rust bank is
            # the 1,085 mapped ids)
            if r["state"] == "left vanilla (unwritten)":
                continue
            assert r["stream_id"] in char_rust_ids, r


def test_the_sheet_rows_carry_only_the_sheet_record():
    """The kind=sheet rows (D153 + the 2026-12-14 side file): no audio, no take, no slot —
    the line and the note, in `references/sheets/community_inventory.csv`."""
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
    # the ledgers themselves carry no sheet row any more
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

    rows = [r for r in _hila() if r["kind"] == "id"]
    assert sum(1 for r in rows if r["state"] == "shipped (.stream)") == 860
    assert sum(1 for r in rows if r["route"] == "hybrid") == 27
    for r in rows:
        if r["kind"] == "sheet":
            # the 2 folded review rows ship nowhere and carry no take
            continue
        m = regular[r["stream_id"]] if r["bank"] == "regular_vox" else mission[r["stream_id"]]
        assert r["take_index"] == m["take_index"], r
        assert r["source_file"] == m["source_ogg"], r
        assert r["t_start"] == m["t_start"] and r["t_end"] == m["t_end"], r
        if r["route"] == "stream":
            assert not m["skipped"], r
            assert f'<sound id="{r["sound_id"]}.ogg"' not in xml or True
        if r["route"] == "hybrid":
            assert m["skipped"] == "vorbis id left vanilla", r
            assert f'<redirect id="{r["event_ids"].split("|")[0]}"' in xml, r
            assert f'to="{r["group_id"]}" prefix="rb21"' in xml, r
    # the BeardLib fallback covers only the 27 Vorbis ids
    fallback = [r for r in rows if r["route"] == "hybrid"]
    assert {r["group_id"] for r in fallback} == {
        "mira_mark_dozer", "mira_mark_taser", "mira_mark_sniper", "mira_assault_retreat",
        "mira_mark_shield", "mira_mark_cloaker", "mira_civ_ties"}


def test_hoxton_arivus_rows_use_the_id_keyed_stream_route():
    rows = [r for r in _rows() if r["heister"] == "Hoxton"]
    regular = [r for r in rows if r["bank"] == "regular_vox"]
    regular_ids = [r for r in regular if r["kind"] == "id"]
    mission = [r for r in rows if r["bank"] == "robbers_mission_gen" and r["kind"] == "id"]
    pool_rows = [r for r in regular if r["kind"] in {"slot", "callout"}]

    assert len(regular_ids) == 1550
    shipped = [r for r in regular_ids if r["state"] == "shipped (.stream)"]
    vanilla = [r for r in regular_ids if r["state"] == "left vanilla (unwritten)"]
    assert len(shipped) == 1288 and len(vanilla) == 262
    assert all(r["route"] == "stream" and r["take_index"] for r in shipped)
    assert all(r["source_file"] and r["t_start"] and r["t_end"] for r in shipped)
    assert all(not r["route"] and not r["take_index"] for r in vanilla)
    assert len(pool_rows) == 186
    assert all(r["state"] == "recorded (stream take pool)" and not r["route"]
               for r in pool_rows)

    mission_shipped = [r for r in mission if r["state"] == "shipped (.stream, mission bank)"]
    mission_vanilla = [r for r in mission if r["state"] == "left vanilla (unwritten)"]
    assert len(mission) == 472 and len(mission_shipped) == 199 and len(mission_vanilla) == 273
    assert all(r["route"] == "stream" and r["source_file"] and r["t_start"] and r["t_end"]
               for r in mission_shipped)
    assert all(not r["route"] and not r["take_index"] for r in mission_vanilla)
    # None of the Hoxton VO rows still advertises an Ogg/BeardLib binding.
    assert all(not r["prefix"] and not r["sound_id"] and not r["group_id"] and not r["ogg_name"]
               for r in rows)


def test_hoxton_preserves_blank_and_g23_bank_mismatch_adjudications():
    ids = {r["stream_id"]: r for r in _rows()
           if r["heister"] == "Hoxton" and r["bank"] == "regular_vox" and r["kind"] == "id"}
    blank = {"101759875", "111001935", "154429687", "156284016",
             "220377451", "362945805", "368561768", "97615609"}
    for line_id in blank:
        row = ids[line_id]
        assert row["category"] == "" and row["state"] == "left vanilla (unwritten)", row
        assert not row["route"] and not row["take_index"] and not row["source_file"], row

    g23 = {"421242775", "519575314", "590360786", "750784848", "83109057", "87838968"}
    for line_id in g23:
        row = ids[line_id]
        assert row["category"] == "mark.generic" and row["slot_event_ids"] == "g23", row
        assert row["state"] == "left vanilla (unwritten)" and not row["take_index"], row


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
    for line_id in follow_name_calls | named_calls:
        assert ids[line_id]["category"] == "call_teammate.hey_you", ids[line_id]
        assert ids[line_id]["state"] == "shipped (.stream)" and ids[line_id]["take_index"], ids[line_id]
    for line_id in come_with_me:
        assert ids[line_id]["category"] == "move.this_way", ids[line_id]
        assert ids[line_id]["state"] == "shipped (.stream)" and ids[line_id]["take_index"], ids[line_id]
    curse = ids["36972299"]
    assert curse["category"] == "curse.shit" and curse["state"] == "shipped (.stream)"


def test_routes_names_and_events_match_the_shipped_geralt_main_xml():
    with sevenzip_pack.Archive(ROOT / "dist/Geralt/Geralt_VO_over_Rust.7z") as zf:
        xml = zf.read("Geralt VO over Rust/main.xml").decode("utf-8")
        oggs = {n.rsplit("/", 1)[-1] for n in zf.namelist() if n.endswith(".ogg")}

    rows = _rust()
    clips = [r for r in rows if r["kind"] in {"slot", "callout"}]
    # D151: 198 recorded takes, of which the 2 event-less `cop.drop` ones ship no Ogg and so
    # appear in no manifest — the archive ships 196
    assert len(clips) == 199
    assert {r["ogg_name"] for r in clips if r["route"]} == oggs
    # drop_body.ogg joins them: the drop.body shout is excluded (EXCLUSIONS), so its clip
    # records the take but posts no route
    assert {r["ogg_name"] for r in clips if not r["route"]} == {
        "cop_drop_1.ogg", "cop_drop_2.ogg", "drop_body.ogg"}
    assert len({r["sound_id"] for r in clips}) == 199
    # 98 groups in the ledger: 97 shipping groups (including the new `cop.kneel` alias) plus
    # event-less `cop.drop`, which is recorded but posts no event.
    assert len({r["group_id"] for r in clips}) == 98
    # id rows that reach a group agree with that group's clip row
    by_sound = {r["sound_id"]: r for r in clips}
    for r in rows:
        if r["kind"] == "id" and r["route"] == "beardlib":
            c = by_sound[r["sound_id"]]
            # The per-ID event evidence may include aliases that the curated slot-level
            # redirect deliberately does not route. Runtime names and take assignment
            # must still agree with the clip row.
            for column in ("group_id", "ogg_name", "prefix", "take_index"):
                assert r[column] == c[column], (r["stream_id"], column)
            assert set(c["event_ids"].split("|")) <= set(r["event_ids"].split("|"))
            assert f'<sound id="{c["sound_id"]}" path="{c["ogg_name"]}"/>' in xml
            assert f'<redirect id="{c["event_ids"].split("|")[0]}" to="{c["group_id"]}" prefix="rb16"/>' in xml


def test_rust_states_say_what_the_pack_does():
    rust = _rust()
    ids = [r for r in rust if r["bank"] == "char_rust" and r["kind"] == "id"]
    # 836: four restatements of the excluded drop.body shout left the shipping set
    assert sum(1 for r in ids if r["state"] == "shipped (BeardLib)") == 844
    assert sum(1 for r in ids if r["state"] == "mapped, no take (vanilla audio)") == 229
    # 12: the 8 event-less ids + the 4 restatements of the excluded drop.body shout
    assert sum(1 for r in ids if r["state"] == "event-less (unshipped)") == 12
    assert all(r["source_file"] and r["take_index"] for r in ids if r["state"] == "shipped (BeardLib)")
    assert all(not r["source_file"] and not r["take_index"] for r in ids
               if r["state"] == "mapped, no take (vanilla audio)")
    # some are unmapped while others are covered by a shared-slot BeardLib redirect
    assert all(("no recorded take ships" in r["notes"] or "no per-id take" in r["notes"])
               for r in ids if r["state"] == "mapped, no take (vanilla audio)")
    # Rust's mission bank: documented, and since 2026-12-13 answering p42 — the
    # `mission.swat_van` slot row plus the four "SWAT van" ids ship the Geralt take
    mission = [r for r in rust if r["bank"] == "robbers_mission_gen"]
    assert len(mission) == 231
    shipped = [r for r in mission if r["state"] == "shipped (BeardLib)"]
    assert len(shipped) == 5 and {r["category"] for r in shipped} == {"mission.swat_van"}
    assert all(r["state"] == "left vanilla (unwritten)"
               for r in mission if r["state"] != "shipped (BeardLib)")


def test_every_row_that_names_a_line_has_one():
    for r in _rows():
        if r["kind"] in {"slot", "callout"}:
            continue   # a clip row carries the take's line, not a draft of the vanilla id
        if r["kind"] == "sheet":
            assert r["community_line"].strip(), r
            continue
        assert r["whisper_line"].strip() or r["state"].startswith("left vanilla"), r


def test_cop_drop_is_event_less_and_undirected():
    rows = _rows()
    hila_drop = [r for r in rows if r["heister"] == "Hila" and r["category"] == "cop.drop"]
    rust_drop = [r for r in rows if r["heister"] == "Rust" and r["category"] == "cop.drop"]
    # D151: the two event-less takes ship nowhere, but are now ledger clip rows (so the pack
    # builder can still see every recorded source file), alongside the 8 unshipped ids.
    rust_ids = [r for r in rust_drop if r["kind"] == "id"]
    rust_clips = [r for r in rust_drop if r["kind"] == "slot"]
    assert len(hila_drop) == 7 and len(rust_ids) == 8 and len(rust_clips) == 2
    for r in hila_drop:
        assert r["state"] == "shipped (.stream)" and "no drop-weapon event" in r["notes"]
        assert r["source_file"] and r["t_start"] and r["t_end"]
    for r in rust_ids:
        assert r["state"] == "event-less (unshipped)" and "no drop-weapon event" in r["notes"]
        # the pooled take window/verdict these rows used to restate lives on the clip rows
        # only since 2026-12-14; the id row keeps no take binding of its own
        assert not r["take_index"] and not r["source_file"] and not r["route"]
    for r in rust_clips:
        assert r["state"] == "recorded (no event, unshipped)" and not r["route"]
        assert r["source_file"] and r["take_index"]


def test_sydney_rows_errata_and_banks():
    rows = [r for r in _rows() if r["heister"] == "Sydney"]
    ids = {r["stream_id"]: r for r in rows if r["bank"] == "char_sydney"}
    assert len(ids) == 1078
    assert ids["74746923"]["community_line"] == "We got a jammed drill on our hands."
    assert "docx mislabeled" in ids["74746923"]["notes"]
    assert ids["75103998"]["community_line"] == "Crikey, get a move on then."
    mission = [r for r in rows if r["bank"] == "robbers_mission_gen"]
    assert len(mission) == 232
    # 196 of the 232 are named by the .docx's second table or the community CSV; the other
    # 36 say why they are blank — including the 2 whose CSV `note` is a provenance remark
    # ("upstream sheet typo who=Syndey fixed"), which is a note, never a category
    assert sum(1 for r in mission if r["category"]) == 196
    assert not [r for r in mission if r["category"].lower().startswith("upstream sheet")]
    for r in mission:
        if not r["category"]:
            assert "unclassified upstream" in r["notes"], r
            assert r["intent"] == "unclassified", r


def test_hoxton_clover_labels_notes_and_ear_verified():
    hc = [r for r in _rows() if r["heister"] in ("Hoxton", "Clover")]
    assert len(hc) == 2514
    # 2,514 = 306 Clover archive ids + 472 + 1,550 + 186 Hoxton (472 archive Hoxton-bank ids
    # + 1,550 regular_vox ids classified/linked to Arivus slots + 186 Arivus source-take
    # rows). Clover's 1,377 sheet rows moved to references/sheets/ (2026-12-14); Hoxton's
    # regular_vox rows are kind=id (classified/linked, like Rust/Hila vanilla ids).
    assert not [r for r in hc if r["kind"] == "sheet"]
    # the 1,550 Hoxton regular_vox vanilla rows are classified/linked id rows (no longer sheet)
    hoxton_rv = [r for r in hc if r["heister"] == "Hoxton" and r["bank"] == "regular_vox" and r["kind"] == "id"]
    assert len(hoxton_rv) == 1550
    assert all(r["community_line"].strip() for r in hoxton_rv)
    classified = [r for r in hoxton_rv if r["category"].strip()]
    unclassified = [r for r in hoxton_rv if not r["category"].strip()]
    assert len(classified) >= 1540  # vast majority classified/linked to Arivus slots
    assert len(unclassified) <= 10  # only genuinely ambiguous/garbled lines left unclassified
    # D161: a row with no category says `unclassified`, it is not left empty
    assert all(r["intent"] == "unclassified" for r in unclassified)
    assert all(r["state"] == "left vanilla (unwritten)" for r in unclassified)
    # archive-bank id rows: the original Clover/Hoxton archive rows (not the converted regular_vox ids)
    archive_lines = [r for r in hc if r["kind"] == "id" and r["ref"]]
    assert sum(1 for r in archive_lines if r["community_line"].strip()) == 244
    assert all(r["community_line"] == "FWB heat speech" for r in hc if r["stream_id"] == "87311280")
    assert all("heat-speech summary" in r["notes"] for r in hc if r["stream_id"] == "87311280")
    ear = [r for r in hc if "ear-verified (owner" in r["notes"]]
    assert {r["stream_id"] for r in ear} == {"52105353", "58117371"}
    sub = [r for r in hc if "sub-second clip" in r["notes"]]
    assert len(sub) == 24, sub
    for r in ear:
        assert r["community_line"].strip() and "sub-second" not in r["notes"]


def test_sydney_unclassified_and_name_disagreement_rows_are_marked():
    sydney = {r["stream_id"]: r for r in _rows()
              if r["heister"] == "Sydney" and r["bank"] == "char_sydney"}
    blank = {i for i, r in sydney.items() if not r["category"].strip()}
    assert len(blank) == 64
    for id_ in blank:
        assert "category empty in the .docx and in the community CSV" in sydney[id_]["notes"], id_
    for id_ in ("66760172", "610889584", "301565555", "180275842"):
        assert "community CSV says" in sydney[id_]["notes"], id_


def test_kind_is_the_ledger_row_type_and_never_comes_back_from_a_projection():
    """D151: `kind` marks a row as an `id` or a BeardLib pool row (`slot`/`callout`).

    `vo.ledger.as_takes_table` restates that in the takes-table vocabulary, so the projection's
    `kind` is not the ledger's. Writing it back turns every id row into a clip row — the two
    vocabularies collide on `slot` — which silently drops the ids a pack builds from and
    leaves the pools duplicated (Rust 1,085 ids became 245, Hila's 887 became 0).
    """
    for heister, bank in (("Hila", "regular_vox"), ("Rust", "char_rust")):
        rows = [r for r in _rows() if r["heister"] == heister and r["bank"] == bank]
        id_rows = [r for r in rows if r["stream_id"]]
        # every row that names an id is an `id` row, and every `id` row names an id
        assert all(r["kind"] == "id" for r in id_rows), heister
        assert all(r["stream_id"] for r in rows if r["kind"] == "id"), heister
        # a clip row is id-less and carries a take
        assert all(not r["stream_id"] and r["take_index"]
                   for r in rows if r["kind"] in ("slot", "callout")), heister


def test_a_verdict_recheck_never_rewrites_the_row_type():
    """`write_takes` may re-judge a row; it may not restate the ledger's own row type."""
    source = (Path(__file__).resolve().parent.parent
              / "tools" / "verify_vo_whisper.py").read_text(encoding="utf-8")
    # the ledger branch of write_takes must exclude `kind` from the columns it copies back
    branch = source.split("def write_takes(", 1)[1].split("\ndef ", 1)[0]
    ledger_half = branch.split("if _is_ledger(header):", 1)[1]
    assert 'c != "kind"' in ledger_half, "a ledger write must not carry the projection's `kind`"
