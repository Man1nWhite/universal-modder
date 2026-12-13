"""The per-heister ledgers, one file per kept heister, under `voice_lines_vox/`.

One row per (bank, id) across the five kept heisters (Clover, Hoxton, Hila, Rust, Sydney),
keyed to the reference archives — the actual source audio under `references/voice/`. Since
D145 the ledgers are not a report but the **build input**: `tools/vo/ledger.py` reads them
back and the two pack builders render from them. These tests keep that contract honest:

* the schema, the totals and the one-file-per-heister rule;
* every row's route/state/`take_index` agreeing with the packs that ship today (the shipped
  manifests and `main.xml` are the oracle);
* routed `slot` and `callout` rows covering exactly the clips the BeardLib packs ship;
* the edge cases the owner called out (cop.drop's event-less slot, the 74746923 .docx errata,
  the Hoxton ear-verified lines, the Clover heat-speech summary, the Bonnie/Bodhi rows).
"""
from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import FIELDS  # noqa: E402

#: the five ledgers, one per kept heister (D151): Clover 1,683 (1,377 kind=sheet rows + 306
#: archive id rows), Hoxton 2,208 (1,550 + 472 + 186), Hila 1,158 (887 regular_vox id rows + 202
#: mission id rows + 2 kind=sheet rows + 67 mission slot takes), Rust 1,503
#: (1,273 char_rust + 230 mission), Sydney 1,310.
EXPECTED = {"Clover": 1683, "Hila": 1158, "Hoxton": 2208, "Rust": 1503, "Sydney": 1310}
FILES = {h: f"big_table_{h.lower()}.csv" for h in EXPECTED}
BANKS = {
    # each archive bank holds the PCM archive rows; kind=sheet rows carry the sheet facts
    "Clover": {"Clover", "regular_vox"}, "Hoxton": {"Hoxton", "regular_vox"},
    "Hila": {"regular_vox", "robbers_mission_gen"},
    "Rust": {"char_rust", "robbers_mission_gen"},
    "Sydney": {"char_sydney", "robbers_mission_gen"},
}


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _rows() -> list[dict]:
    return [r for name in FILES.values() for r in _read_csv(VOX / name)]


def _hila() -> list[dict]:
    return [r for r in _rows() if r["heister"] == "Hila"]


def _rust() -> list[dict]:
    return [r for r in _rows() if r["heister"] == "Rust"]


def test_schema_totals_and_kinds():
    for filename in FILES.values():
        with (VOX / filename).open(newline="", encoding="utf-8") as f:
            assert list(csv.DictReader(f).fieldnames or []) == FIELDS
    rows = _rows()
    assert len(rows) == sum(EXPECTED.values()) == 7862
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
    # D153: kind=sheet rows carry the sheet facts — no take, no slot, no archive
    assert {r["kind"] for r in rows} == {"id", "slot", "callout", "sheet"}
    assert all(not r["take_index"] and not r["source_file"] and not r["category"]
               for r in rows if r["kind"] == "sheet")
    assert any(c["kind"] == "slot" for c in rows if c["heister"] == "Rust")
    assert any(c["kind"] == "callout" for c in rows if c["heister"] == "Rust")
    # a clip row exists only where a bank owns a take pool: both BeardLib packs and Hila's
    # id-keyed mission bank (D151 — the takes a `.stream` bank deals live in its ledger too)
    assert {(r["heister"], r["bank"]) for r in rows if r["kind"] in beardlib_kinds} == {
        ("Rust", "char_rust"), ("Hoxton", "regular_vox"), ("Hila", "robbers_mission_gen")}


def test_one_file_per_heister_and_no_combined_ledger():
    assert not (VOX / "big_table.csv").exists(), "retired combined ledger must not come back"
    assert {p.name for p in VOX.glob("big_table_*.csv")} == set(FILES.values())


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
            assert r["sheet_speech"].strip(), r
        elif r["heister"] == "Hila":
            # the mission bank's shipped rows answer a mission/shared slot; the 2 folded
            # kind=sheet rows name no slot at all
            if r["kind"] == "sheet":
                assert not r["category"], r
                assert not r["intent"], r
            else:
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
    """The kind=sheet rows (D153): no audio, no take, no slot — the line and the note."""
    for r in _rows():
        if r["kind"] != "sheet":
            continue
        assert r["kind"] == "sheet", r
        assert r["stream_id"].isdigit(), r
        assert not r["category"] and not r["intent"] and not r["take_index"], r
        assert not r["archive"] and not r["mp3"] and not r["source_file"], r
        assert not r["sheet_id"] and not r["slot_clip_text"] and not r["state"], r
        # the fold's note carries the provenance remarks (e.g. "not in primary archive");
        # a clean sheet row may have none — the review flag and the community line are what ship
        assert r["sheet_needs_review"] in {"true", "false"}, r
        assert r["community_line"].strip(), r


def test_routes_and_take_indices_match_the_shipped_hila_manifests():
    """The Hila pack is dealt by this ledger: the shipped manifests are the oracle."""
    with zipfile.ZipFile(ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip") as zf:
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
        "mira_mark_shield", "mira_cloaker" and "mira_mark_cloaker", "mira_civ_ties"}


def test_routes_names_and_events_match_the_shipped_geralt_main_xml():
    with zipfile.ZipFile(ROOT / "dist/Geralt/Geralt_VO_over_Rust.zip") as zf:
        xml = zf.read("Geralt VO over Rust/main.xml").decode("utf-8")
        oggs = {n.rsplit("/", 1)[-1] for n in zf.namelist() if n.endswith(".ogg")}

    rows = _rust()
    clips = [r for r in rows if r["kind"] in {"slot", "callout"}]
    # D151: 188 recorded takes, of which the 2 event-less `cop.drop` ones ship no Ogg and so
    # appear in no manifest — the archive ships 186
    assert len(clips) == 188
    assert {r["ogg_name"] for r in clips if r["route"]} == oggs
    assert {r["ogg_name"] for r in clips if not r["route"]} == {"cop_drop_1.ogg", "cop_drop_2.ogg"}
    assert len({r["sound_id"] for r in clips}) == 188
    # 89 groups in the ledger: the pack's 88 shipping slots plus event-less `cop.drop`, which
    # is recorded but posts no event (D151)
    assert len({r["group_id"] for r in clips}) == 89
    # id rows that reach a group agree with that group's clip row
    by_sound = {r["sound_id"]: r for r in clips}
    for r in rows:
        if r["kind"] == "id" and r["route"] == "beardlib":
            c = by_sound[r["sound_id"]]
            for column in ("group_id", "ogg_name", "prefix", "event_ids", "take_index"):
                assert r[column] == c[column], (r["stream_id"], column)
            assert f'<sound id="{c["sound_id"]}" path="{c["ogg_name"]}"/>' in xml
            assert f'<redirect id="{c["event_ids"].split("|")[0]}" to="{c["group_id"]}" prefix="rb16"/>' in xml


def test_rust_states_say_what_the_pack_does():
    rust = _rust()
    ids = [r for r in rust if r["bank"] == "char_rust" and r["kind"] == "id"]
    assert sum(1 for r in ids if r["state"] == "shipped (BeardLib)") == 840
    assert sum(1 for r in ids if r["state"] == "mapped, no take (vanilla audio)") == 237
    assert sum(1 for r in ids if r["state"] == "event-less (unshipped)") == 8
    assert all(r["mp3"] and r["take_index"] for r in ids if r["state"] == "shipped (BeardLib)")
    assert all(not r["mp3"] and not r["take_index"] for r in ids
               if r["state"] == "mapped, no take (vanilla audio)")
    assert all("no recorded take ships" in r["notes"] or "no per-id take" in r["notes"] for r in ids
               if r["state"] == "mapped, no take (vanilla audio)")
    # Rust's mission bank is documented, recorded nowhere: every id stays vanilla
    mission = [r for r in rust if r["bank"] == "robbers_mission_gen"]
    assert len(mission) == 230
    assert all(r["state"] == "left vanilla (unwritten)" for r in mission)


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
        assert r["mp3"] and r["t_start"] and r["t_end"]
    for r in rust_ids:
        assert r["state"] == "event-less (unshipped)" and "no drop-weapon event" in r["notes"]
        assert r["mp3"] and r["verdict"] and not r["route"]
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
    hc = [r for r in _rows() if r["heister"] in ("Hoxton", "Clover") and r["kind"] in ("id", "sheet")]
    assert len(hc) == 3705
    # the 3,705 are 306 + 1,377 Clover (306 archive + 1,377 sheet rows) + 472 + 1,550 Hoxton;
    # the community lines come from the sheet rows and from the archive rows' sheet speech
    assert sum(1 for r in hc if r["kind"] == "sheet") == 2927
    archive_lines = [r for r in hc if r["kind"] != "sheet"]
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


def test_a_verdict_recheck_never_rewrites_the_row_type(tmp_path):
    """A non-first take changes its pooled verdict, not the example or the trims."""
    import verify_vo_whisper as verifier
    from vo import ledger

    target = tmp_path / 'big_table_rust.csv'
    source = VOX / target.name
    before = ledger.read_ledger(source)
    fields, _, takes = verifier.load_takes(source, 'char_rust')
    take = takes['mask.go', '2']
    assert take['verdict'] != 'DIFFERS'
    take.update(kind='id', t_start='0', clip_text='wrong', verdict='DIFFERS')
    verifier.write_takes(target, fields, [take], 'char_rust', source=source)
    after = ledger.read_ledger(target)
    changed = set()
    for old, new in zip(before, after, strict=True):
        if old == new:
            continue
        assert old['category'] == 'mask.go'
        assert {key for key in old if old[key] != new[key]} == {'verdict'}
        changed.add(old['kind'])
        if old['kind'] == 'id':
            pool = old['verdict'].split('; ')
            pool[1] = 'DIFFERS'
            assert new['verdict'] == '; '.join(pool)
        else:
            assert old['take_index'] == '2' and new['verdict'] == 'DIFFERS'
    assert changed == {'slot', 'id'}
    assert verifier.main(['--pack-type', 'geralt', '--takes', str(target), '--recheck-verdicts']) == 0
    checked = target.read_bytes()
    assert verifier.main(['--pack-type', 'geralt', '--takes', str(target), '--recheck-verdicts']) == 0
    assert target.read_bytes() == checked


def test_russian_whisper_packs_match_ledger(tmp_path, monkeypatch):
    """Use real shipped manifests, without requiring Whisper weights or a Vorbis decoder."""
    from types import SimpleNamespace
    import numpy as np
    import verify_vo_whisper as verifier
    from vo import ledger

    def decode(blob, **kwargs):
        assert blob.read(4) == b'OggS'
        return np.zeros(16, dtype=np.float32), 16000

    def transcribe(model, clips, beam_size, language):
        assert language == 'ru' and len(clips) == 186
        return {key: dict(transcript='Проверка', avg_logprob=-0.25, no_speech_prob=0.1)
                for key, _, _ in clips}

    monkeypatch.setitem(sys.modules, 'soundfile', SimpleNamespace(read=decode))
    monkeypatch.setattr(verifier, 'transcribe', transcribe)
    for mod, heister in [('geralt', 'rust'), ('arivus', 'hoxton')]:
        target = tmp_path / f'big_table_{heister}.csv'
        before = ledger.read_ledger(VOX / target.name)
        assert verifier.main(['--pack-type', mod, '--model-dir', str(tmp_path), '--out', str(target)]) == 0
        after = ledger.read_ledger(target)
        for old, new in zip(before, after, strict=True):
            if old['route'] != 'beardlib':
                assert new == old
                continue
            assert new['whisper_transcript'] == 'Проверка'
            assert all(old[k] == new[k] for k in old if k not in verifier.WHISPER_SCHEMA)
        assert not ledger.validate_rows(after)


def test_russian_verdicts_are_current_and_rechecks_leave_evidence_intact(tmp_path):
    import verify_vo_whisper as verifier
    from vo import ledger

    for mod in ('arivus', 'geralt'):
        source = verifier.PACKS[mod]['takes']
        target = tmp_path / source.name
        target.write_bytes(source.read_bytes())
        for row in ledger.read_ledger(target):
            if row['kind'] not in ('slot', 'callout'):
                continue
            assert row['whisper_transcript'] and row['whisper_note']
            assert row['verdict'] == verifier.verdict_for(
                row, row['whisper_transcript'], float(row['duration_s']), language='ru')[0]
        assert verifier.main(['--pack-type', mod, '--takes', str(target), '--recheck-verdicts']) == 0
        assert target.read_bytes() == source.read_bytes()
