"""The keying contract of the id-keyed `.stream` VO packs: voice-line id -> game file.

A `.stream` pack replaces lines by the numeric id the game streams, so its whole
contract is "one file per id, named after the id, in the heister's bank" plus the
ids it must *not* write (the ones the vanilla bank streams as Wwise Vorbis, and
the removed slots' ids). The structural tests run for every `.stream` mod in the
registry; the forensic ones (README prose, pieces, fallbacks) are the mod's own.
These tests read the tracked CSVs and, when `dist/` is present, the built zip —
no ffmpeg and no py7zr, except the pieces rebuild.
"""
from __future__ import annotations

import csv
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import build_vo_mod as vo_mod  # noqa: E402
import wwise_ima  # noqa: E402
from vo import clips, hila, stream, takes  # noqa: E402
from vo.config import StreamMod  # noqa: E402
from vo.mods import CONFIGS, MODULES  # noqa: E402

STREAM_MODS = sorted(n for n, c in CONFIGS.items() if isinstance(c, StreamMod))

#: per-mod `.stream` facts the suite pins (ids / vorbis / removed / vanilla / shipped files / pools)
EXPECT = {
    "hila": {
        "ids": 887,
        "two_slot": 0,
        "vorbis": 27,
        "removed_ids": 157,
        "vanilla_ids": 14,
        "streams": 692,
        "pools": {"ammo.low": 4, "call_teammate.hey_you": 6, "civ.down": 6, "curse.shit": 6,
                  "move.generic": 6, "move.go": 6, "revive.hold": 6, "tech.generic": 3,
                  "win.generic": 6},
    },
}

DIR = ROOT / "voice_lines_vox" / "hila_stream"
NAME_ADDRESS = re.compile(r"\b(shepard|commander|commando)\b", re.I)
BEARDLIB = "Miranda_Lawson_VO_over_Hila"


def _removed_slots(cfg):
    with cfg.removed_csv.open(newline="", encoding="utf-8") as f:
        return {r["slot"] for r in csv.DictReader(f)}


def _removed_ids(cfg):
    """ids whose slot (first row of the cut table wins) is removed."""
    removed = _removed_slots(cfg)
    with cfg.cuts_csv.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    chosen: dict[str, str] = {}
    for r in rows:
        chosen.setdefault(r[cfg.id_column].strip(), r["slot"])
    return {line_id for line_id, slot in chosen.items() if slot in removed}


def _vanilla_ids(cfg):
    """ids the pack leaves vanilla although their slot ships."""
    return set(stream.load_vanilla_ids(cfg))


def _pack_rows(cfg, name):
    with zipfile.ZipFile(cfg.out_zip) as z:
        return list(csv.DictReader(
            z.read(f"{cfg.install}/{name}").decode("utf-8").splitlines()))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_voice_line_id_is_numeric_and_answers_exactly_one_slot(mod):
    cfg = CONFIGS[mod]
    ids = stream.load_ids(cfg)
    assert len(ids) == EXPECT[mod]["ids"]
    assert all(line_id.isdigit() for line_id, _slot, _also in ids)
    assert len({line_id for line_id, _s, _a in ids}) == len(ids), "an id appears twice"
    # An id that answers two slots in the table can only hold one line: the first row
    # wins and the other slot is recorded, not silently dropped. The sheet's two
    # repeated ids were corrected to the ids they really are (D132), so none is left.
    two_slots = [row for row in ids if row[2]]
    assert len(two_slots) == EXPECT[mod]["two_slot"], two_slots
    assert all(not row[2].startswith("|") and "|" not in row[2] for row in two_slots)


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_slot_in_the_cut_table_is_answered_by_an_event_and_nothing_is_answered_twice(mod):
    cfg = CONFIGS[mod]
    with cfg.cuts_csv.open(newline="", encoding="utf-8") as f:
        cuts = {r["slot"] for r in csv.DictReader(f)}
    events = set(takes.load_slot_events())
    assert cuts and cuts == events, (sorted(cuts - events), sorted(events - cuts))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_slot_has_a_curated_pick_or_is_removed(mod):
    """A pick is what the pack plays; the fallback heuristic is not allowed to decide.

    Removed slots are left vanilla on purpose, so they must not come back as
    picks, and the table records what they used to play.
    """
    cfg = CONFIGS[mod]
    picks = stream.load_picks(cfg)
    removed = stream.load_removed(cfg)
    with cfg.cuts_csv.open(newline="", encoding="utf-8") as f:
        cuts = {r["slot"] for r in csv.DictReader(f)}
    assert cuts == set(picks) | set(removed), sorted(cuts ^ (set(picks) | set(removed)))
    assert not (set(picks) & set(removed)), "a slot is both picked and removed"
    for slot, row in removed.items():
        assert row["reason"], slot


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_slot_the_ids_use_asks_for_a_curated_clip(mod):
    cfg = CONFIGS[mod]
    picks = stream.load_picks(cfg)
    removed = _removed_slots(cfg)
    slots = {slot for _id, slot, _also in stream.load_ids(cfg)}
    missing = sorted(slots - picks.keys() - removed)
    assert not missing, f"slots without a clip in {cfg.takes_csv.name}: {missing}"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_a_slot_with_several_takes_deals_them_round_robin_across_its_ids(mod):
    """The multi-take pools vary the repeated barks instead of replaying one clip.

    Each pool slot carries its curated takes (see `load_picks`), and the ids
    answering the slot must cycle through them in order: every take is dealt,
    consecutive ids differ, and no id gets a take the slot has not got.
    """
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    picks = stream.load_picks(cfg)
    pools = {slot: len(t) for slot, t in picks.items() if len(t) > 1}
    assert pools == EXPECT[mod]["pools"]
    rows = _pack_rows(cfg, cfg.manifest_name)
    live = [r for r in rows if not r["skipped"]]
    for slot, n_takes in pools.items():
        dealt = [r["take_index"] for r in live if r["slot"] == slot]
        assert dealt, f"no live id answers {slot}"
        assert sorted(set(dealt), key=int) == [str(i) for i in range(1, n_takes + 1)], slot
        assert all(a != b for a, b in zip(dealt, dealt[1:])), f"{slot} repeats a take back to back"
    for r in live:
        assert 1 <= int(r["take_index"]) <= len(picks[r["slot"]]), r


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_ids_an_adpcm_file_cannot_replace_are_known_and_inside_the_table(mod):
    cfg = CONFIGS[mod]
    vorbis = stream.load_vorbis_ids(cfg)
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    assert len(vorbis) == EXPECT[mod]["vorbis"]
    assert set(vorbis) <= ids, sorted(set(vorbis) - ids)
    assert all(note for note in vorbis.values()), "every skipped id says why"
    with cfg.vorbis_csv.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert [r[cfg.id_column] for r in rows] == sorted(vorbis, key=int), "the CSV is in id order"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_removed_slots_ids_are_left_vanilla(mod):
    """The removed slots' ids are not written by the pack."""
    cfg = CONFIGS[mod]
    assert len(_removed_ids(cfg)) == EXPECT[mod]["removed_ids"]
    assert all(line_id.isdigit() for line_id in _removed_ids(cfg))


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_ids_left_vanilla_although_their_slot_ships_are_known_and_say_why(mod):
    """A slot answers every id routed to it with one clip, so an id whose own line
    means something else than that clip would play a wrong line: those ids are
    named in the mod's vanilla table, with the reason, and the pack skips them.

    The table claims nothing the pack does not do: an id under a removed slot or a
    Vorbis id is vanilla already, and the cut table row it names is the row it
    describes (speech, category, slot, cut line).
    """
    cfg = CONFIGS[mod]
    vanilla = stream.load_vanilla_ids(cfg)
    assert len(vanilla) == EXPECT[mod]["vanilla_ids"]
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    assert set(vanilla) <= ids, sorted(set(vanilla) - ids)
    assert not (set(vanilla) & set(stream.load_vorbis_ids(cfg))), "a Vorbis id is vanilla already"
    assert not (set(vanilla) & _removed_ids(cfg)), "a removed slot's id is vanilla already"
    assert all(reason for reason in vanilla.values()), "every vanilla id says why"
    with cfg.vanilla_csv.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert [r[cfg.id_column] for r in rows] == sorted(vanilla, key=int), "the CSV is in id order"
    with cfg.cuts_csv.open(newline="", encoding="utf-8") as f:
        cuts = {r[cfg.id_column]: r for r in csv.DictReader(f)}
    # every column but the id, the reason and the date restates the cut table's row
    restated = [c for c in rows[0] if c not in (cfg.id_column, "reason", "date")]
    assert "slot" in restated and len(restated) >= 2, restated
    for r in rows:
        cut = cuts[r[cfg.id_column]]
        for column in restated:
            assert r[column] == cut[column], (r[cfg.id_column], column)


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_pack_holds_one_stream_per_id_except_the_vorbis_removed_and_vanilla_ids(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    ids = {line_id for line_id, _s, _a in stream.load_ids(cfg)}
    vorbis = set(stream.load_vorbis_ids(cfg))
    removed_ids = _removed_ids(cfg)
    vanilla_ids = _vanilla_ids(cfg)
    with zipfile.ZipFile(cfg.out_zip) as z:
        names = z.namelist()
    folder = f"{cfg.install}/{cfg.bank}"
    streams = [n for n in names if n.startswith(folder)]
    assert {Path(n).stem for n in streams} == ids - vorbis - removed_ids - vanilla_ids
    assert all(n.endswith(".stream") for n in streams), "the bank holds nothing else"
    skipped = vorbis | removed_ids | vanilla_ids
    assert len(streams) == len(ids) - len(skipped)
    assert len(streams) == EXPECT[mod]["streams"]


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_removed_ids_are_recorded_in_the_manifest_with_the_reason(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    removed = _removed_slots(cfg)
    rows = _pack_rows(cfg, cfg.manifest_name)
    removed_rows = [r for r in rows if r["slot"] in removed]
    assert removed_rows, "no removed id reached the manifest"
    for r in removed_rows:
        assert r["skipped"] == cfg.removed_note, r
        assert r["stream_bytes"] == "0" and r["frames"] == "0", r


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
        assert r["skipped"] == f"{cfg.vanilla_note}: {vanilla[r[cfg.id_column]]}", r
        assert r["stream_bytes"] == "0" and r["frames"] == "0", r
        # the id takes no take: the slot's round-robin only counts the ids it writes
        assert r["take_index"] == "" and r["source_ogg"] == "", r


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_every_stream_is_mono_ima_adpcm_at_44100_in_whole_blocks(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with zipfile.ZipFile(cfg.out_zip) as z:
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
    with zipfile.ZipFile(cfg.out_zip) as z:
        rows = list(csv.DictReader(
            z.read(f"{cfg.install}/{cfg.manifest_name}").decode("utf-8").splitlines()))
        streams = {Path(n).stem: len(z.read(n)) for n in z.namelist() if n.endswith(".stream")}
    assert [r[cfg.id_column] for r in rows] == [i for i, _s, _a in stream.load_ids(cfg)]
    for row in rows:
        written = row[cfg.id_column] in streams
        assert written == (not row["skipped"]), row
        if written:
            assert streams[row[cfg.id_column]] == int(row["stream_bytes"]), row
            assert int(row["frames"]) % wwise_ima.FRAMES == 0, row


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_pack_writes_no_vorbis_and_no_other_bank(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    folder = f"{cfg.install}/{cfg.bank}"
    with zipfile.ZipFile(cfg.out_zip) as z:
        names = z.namelist()
        for name in [n for n in names if n.endswith(".stream")]:
            blob = z.read(name)
            assert struct.unpack("<H", blob[20:22])[0] == 2, f"{name} is not ADPCM"
            assert name.startswith(folder), name
    assert not [n for n in names if n.startswith(f"{cfg.install}/sounds/")], \
        "this is not the BeardLib pack"


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_folder_says_what_it_is_to_the_loader_and_to_blt(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with zipfile.ZipFile(cfg.out_zip) as z:
        root = ET.fromstring(z.read(f"{cfg.install}/main.xml"))
        assert root.tag == "mod" and root.get("name") == cfg.install
        meta = json.loads(z.read(f"{cfg.install}/mod.txt"))
        assert meta["name"] == cfg.install


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_stream_pack_carries_its_own_map(mod):
    cfg = CONFIGS[mod]
    if not cfg.out_zip.is_file():
        pytest.skip("dist/ is absent from this sandbox snapshot")
    with zipfile.ZipFile(cfg.out_zip) as z:
        names = z.namelist()
    assert any(n.endswith(cfg.manifest_name) for n in names), names[:5]
    streams = [n for n in names if n.endswith(".stream")]
    assert len(streams) == EXPECT[mod]["streams"], len(streams)


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_a_source_dir_that_is_not_a_directory_is_refused_before_any_work(mod, tmp_path):
    """A typo in `--source-dir` must fail fast, not silently fall back.

    `rglob` on a missing path yields nothing, so the build used to carry on and
    unpack the archive instead — the flag looked honoured and was not.
    """
    missing = tmp_path / "no-such-folder"
    with pytest.raises(SystemExit, match="not a directory"):
        vo_mod.main(["--mod", mod, "--source-dir", str(missing)])
    a_file = tmp_path / "actually-a-file.txt"
    a_file.write_text("not a folder", encoding="utf-8")
    with pytest.raises(SystemExit, match="not a directory"):
        vo_mod.main(["--mod", mod, "--source-dir", str(a_file)])


@pytest.mark.parametrize("mod", STREAM_MODS)
def test_the_mod_loaders_agree_with_the_backend_loaders(mod):
    """The mod module mirrors the backend's table readers for direct use (the
    workbook, the sheet import, the stream tables); the two must read as one."""
    cfg = CONFIGS[mod]
    module = MODULES[mod]
    assert module.load_cuts() == stream.load_cuts(cfg)
    assert module.load_ids() == stream.load_ids(cfg)
    assert module.load_vorbis_ids() == stream.load_vorbis_ids(cfg)
    assert module.load_removed() == stream.load_removed(cfg)
    assert module.load_vanilla_ids() == stream.load_vanilla_ids(cfg)
    assert module.load_picks() == stream.load_picks(cfg)


def test_the_source_dir_lookup_is_sorted_so_a_basename_collision_is_stable(tmp_path):
    """Two files of one basename in different subfolders must resolve identically.

    `rglob` walks in filesystem order, which differs between machines and between
    two checkouts of the same tree; the last one wins in the mapping, so without a
    sort the clip chosen could depend on the inode order.
    """
    for name in ("z-last", "a-first"):
        sub = tmp_path / name
        sub.mkdir()
        (sub / "clip.ogg").write_bytes(name.encode())
    # created in one order, resolved in path order: the last by name wins, always
    assert clips.available_by_name(tmp_path)["clip.ogg"].parent.name == "z-last"
    # and the mapping does not depend on the order the directories were made in
    other = tmp_path / "reversed"
    for name in ("a-first", "z-last"):
        sub = other / name
        sub.mkdir(parents=True)
        (sub / "clip.ogg").write_bytes(name.encode())
    assert clips.available_by_name(other)["clip.ogg"].parent.name == "z-last"


def test_hila_generated_readme_describes_the_single_shipped_route():
    """The install notes inside the zip must not advertise the removed BeardLib pack."""
    readme = hila.readme(692, 887, 27, 505, 157, 14)
    assert "This stream pack leaves those lines vanilla" in readme
    assert "unless the BeardLib pack" not in readme
    assert "the other zip" not in readme
    # ... and it says that the removed slots are not written by this pack either
    assert "semantic fit 8" in readme
    # ... and that the ids left vanilla on purpose are not either
    assert "14 ids are left vanilla on purpose" in readme
    assert "hila_vanilla_ids.csv" in readme


def test_the_sheet_ids_and_the_cut_table_agree_once_the_corrections_are_applied():
    """The Hila sheet lists two ids twice; each second row is one id the sheet mistyped.

    `hila_regular_vox.csv` is the sheet's import and stays as the sheet has it. The
    two rows whose id cell repeats the row above are filed under the id they really
    are in `hila_id_corrections.csv` (D132), and every table keyed on the id — the
    cut table the packs are built from and the two per-id tables beside it — carries
    the corrected ids, so one id is one line everywhere.
    """
    corrections_csv = DIR / "hila_id_corrections.csv"
    with corrections_csv.open(newline="", encoding="utf-8") as f:
        corrections = list(csv.DictReader(f))
    with (ROOT / "voice_lines_vox" / "hila_regular_vox.csv").open(newline="", encoding="utf-8-sig") as f:
        sheet = list(csv.DictReader(f))
    with hila.CUTS.open(newline="", encoding="utf-8") as f:
        cuts = list(csv.DictReader(f))

    assert corrections, "the correction table is empty; the two sheet rows are unresolved"
    by_sheet_id: dict[str, list[dict]] = {}
    for r in sheet:
        by_sheet_id.setdefault(r["PD2 ID"], []).append(r)
    sheet_ids = set(by_sheet_id)
    for c in corrections:
        rows = by_sheet_id[c["sheet_id"]]
        assert len(rows) == 2, f"{c['sheet_id']} is not a repeated id in the sheet"
        # the row that is corrected is the one that repeats the id, and it says what the table says
        repeated = rows[1]
        assert (repeated["Speech"], repeated["Category"]) == (c["speech"], c["category"]), c
        assert c["corrected_id"] not in sheet_ids, "the corrected id is in the sheet already"
        assert c["evidence"] and c["date"], c
        # and the cut table files that line under the corrected id, once
        filed = [r for r in cuts if r["hila_id"] == c["corrected_id"]]
        assert len(filed) == 1, c
        assert (filed[0]["hila_speech"], filed[0]["hila_category"]) == (c["speech"], c["category"]), filed

    def corrected_id(row):
        for c in corrections:
            if (c["sheet_id"], c["speech"], c["category"]) == (row["PD2 ID"], row["Speech"], row["Category"]):
                return c["corrected_id"]
        return row["PD2 ID"]

    # every sheet row is one cut-table row once the corrections are applied
    corrected = [corrected_id(r) for r in sheet]
    assert len(corrected) == len(set(corrected)) == len(cuts), "an id is still repeated"
    assert set(corrected) == {r["hila_id"] for r in cuts}

    # the two per-id tables beside the cut table carry the same ids, one row each
    for name in ("hila_call_hey_you.csv", "hila_stream/hila_to_miranda_mapping.csv"):
        with (ROOT / "voice_lines_vox" / name).open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        column = "PD2 ID" if "PD2 ID" in rows[0] else "hila_id"
        ids = [r[column] for r in rows]
        assert len(ids) == len(set(ids)) == len(cuts), name
        assert set(ids) == set(corrected), name


def test_hila_picks_and_removed_tables_name_no_rank():
    # `note` may quote the name that was trimmed; only what is heard has to be clean
    for take_list in hila.load_picks().values():
        for row in take_list:
            for column in ("cut_line", "clip_text"):
                assert not NAME_ADDRESS.search(row.get(column) or ""), (row["slot"], column)
    for slot, row in hila.load_removed().items():
        for column in ("cut_line", "old_clip_text"):
            assert not NAME_ADDRESS.search(row.get(column) or ""), (slot, column)


def test_only_the_stream_pack_ships():
    """D61: the BeardLib `SoundsModule` pack is gone, and nothing builds it back."""
    from dist_paths import dist_path

    # D61 retired it; 2026-11-29 retired the last `dist/Hila` content, so dist_paths no longer
    # maps the name: if it ever comes back, dist_paths would have to grow the group first.
    with pytest.raises(ValueError):
        dist_path(ROOT, f"{BEARDLIB}.zip")

    makefile = (ROOT / "tools" / "pd2-las" / "Makefile").read_text(encoding="utf-8")
    assert "build_hila_voice_mod.py" not in makefile
    assert f"dist/Hila/{BEARDLIB}" not in makefile
    fresh = (ROOT / "tools" / "pd2-las" / "fresh.py").read_text(encoding="utf-8")
    assert "build_hila_voice_mod.py" not in fresh
    # and the builder that wrote it is gone rather than merely unused
    assert not (ROOT / "tools" / "build_hila_voice_mod.py").exists()


def test_the_tracked_pieces_manifest_is_what_the_picks_say():
    """`hila_slot_pieces.csv` is the build record; it must be the picks, rebuilt.

    Nothing ships it any more (D61), which is exactly why it has to be checkable:
    it is the only line-by-line record of which source window each slot is cut from.
    """
    import io

    if not hila.CONFIG.archives[0][0].is_file():
        pytest.skip("references/voice/Голос Лоусон.7z is absent from this sandbox snapshot")
    pytest.importorskip("py7zr", reason="the picks are resolved against the archive listing")
    oggs = []
    for member_archive, suffix in hila.CONFIG.archives:
        oggs += clips.list_7z_members(member_archive, suffix)
    rows = hila.manifest_rows(hila.load_cuts(), hila.load_picks(), oggs, hila.load_splits())
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    with (DIR / "hila_slot_pieces.csv").open(newline="", encoding="utf-8") as f:
        tracked = f.read()
    assert buf.getvalue() == tracked, \
        "hila_slot_pieces.csv is stale: run tools/build_vo_mod.py --mod hila --pieces"


def test_manifest_rows_resolves_an_unpicked_slot_with_and_without_splits():
    """The fallback pick is a (piece, score) pair and its window end may be None (T6).

    `manifest_rows` used to unpack five names from that 2-tuple (ValueError on any
    unpicked slot) and then subtract/format a None end (TypeError). Both forms —
    a whole-file piece (b=None) and a split phrase — must yield a valid CSV row.
    """
    rows = [{"slot": "probe_slot", "cut_line": "probe line"}]
    oggs = [(100, "me1_probe.ogg", "archive/me1_probe.ogg")]
    header = ["slot", "take_index", "cut_line", "source_ogg", "piece", "t_start", "t_end",
              "duration_s", "splits"]

    # no split entry: expand_pieces yields (path, 0, 0.0, None)
    out = hila.manifest_rows(rows, {}, oggs, {})
    assert out[0] == header and len(out) == 2
    assert out[1][0] == "probe_slot"
    assert out[1][1] == 1             # the fallback heuristic is the slot's take 1
    assert out[1][5] == "0.000"        # t_start
    assert out[1][6] == ""             # t_end empty when the window end is unknown
    assert out[1][7] == "0.000"        # heard duration falls back to 0.0

    # a split phrase: a real window end and a measured duration
    out2 = hila.manifest_rows(rows, {}, oggs, {"me1_probe.ogg": [(0.5, 1.2)]})
    assert out2[0] == header and len(out2) == 2
    assert out2[1][6] == "1.200"
    assert out2[1][7] == "0.700"
