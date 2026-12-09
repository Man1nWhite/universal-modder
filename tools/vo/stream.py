"""The id-keyed `.stream` route: one Wwise IMA file per voice-line id.

This is the route the game itself uses: every heister line is a file
``soundbanks/streamed/<bank>/<id>.stream`` and the game plays it by id, so
writing a file with our audio under the heister's id replaces that one line —
no event table, no BeardLib, no Lua.

The clips come from the mod's takes table, which decides each slot's source —
a member of one of the mod's 7z archives — and the sub-ranges it keeps; they
are encoded as IMA ADPCM in Wwise's RIFF container by
``tools/pd2-las/wwise_ima.py``. One file per id, dealt round-robin across a
slot's takes so a repeated bark varies instead of replaying one clip. Three
kinds of id are left vanilla: the ones the vanilla bank streams as Wwise Vorbis
(only a Wwise encoder could write those), the ids of removed slots, and the ids
whose own line means something else than their slot's clip.

Everything mod-specific arrives in the config: table paths, archives, the bank
folder, the manifest name, the pack text. This module takes no mod branches.
"""
from __future__ import annotations

import csv
import hashlib
import io
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax import saxutils

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
import wwise_ima  # noqa: E402

from . import clips, geralt
from . import takes as takes_mod
from .config import ExtraStreamBank, StreamMod


def _table_name(cfg: StreamMod, optional: Path | None, fallback: Path) -> str:
    """The configured sidecar's name, or the table used when that option is absent."""
    return (optional or fallback).name


def load_cuts(cfg: StreamMod) -> list[dict]:
    """The raw voice-line id -> slot rows, in table order."""
    with cfg.cuts_csv.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_ids(cfg: StreamMod) -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per voice-line id, in id order.

    Two ids may answer two slots in the table; a file can only hold one line,
    so the first row wins and the other slots are recorded in the manifest.
    """
    rows = load_cuts(cfg)
    if not rows:
        raise SystemExit(f"no rows in {cfg.cuts_csv}")
    chosen: dict[str, tuple[str, list[str]]] = {}
    for r in rows:
        line_id, slot = r[cfg.csv_id_column].strip(), r["slot"].strip()
        if not line_id.isdigit():
            raise SystemExit(f"not a numeric voice-line id: {line_id!r}")
        if not slot:
            raise SystemExit(f"voice-line id {line_id} names no slot")
        if line_id in chosen:
            if slot not in chosen[line_id][1]:
                chosen[line_id][1].append(slot)
            continue
        chosen[line_id] = (slot, [])
    return [(line_id, slot, "|".join(also)) for line_id, (slot, also) in sorted(chosen.items())]


def load_vorbis_ids(cfg: StreamMod) -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis: not ours to write in ADPCM."""
    if cfg.vorbis_csv is not None:
        if not cfg.vorbis_csv.is_file():
            raise SystemExit(f"missing {cfg.vorbis_csv} (the ids an ADPCM .stream cannot replace)")
        with cfg.vorbis_csv.open(newline="", encoding="utf-8") as f:
            return {r[cfg.csv_id_column].strip(): (r.get("note") or "").strip() for r in csv.DictReader(f)}
    return {
        r[cfg.csv_id_column].strip(): (r.get("vorbis_note") or "").strip()
        for r in load_cuts(cfg)
        if (r.get("vorbis") or "").strip().lower() in ("true", "yes", "1")
    }


def load_removed(cfg: StreamMod) -> dict[str, dict]:
    """Slots the pack does not answer, left for the vanilla line (missing file: none)."""
    out: dict[str, dict] = {}
    if cfg.removed_csv is not None:
        if not cfg.removed_csv.is_file():
            return out
        with cfg.removed_csv.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("slot"):
                    out[r["slot"]] = r
        return out
    if not cfg.slots_csv.is_file():
        return out
    with cfg.slots_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("slot") and (r.get("status") or "").strip() == "removed":
                out[r["slot"]] = {**r, "reason": r.get("removed_reason", ""), "date": r.get("removed_date", "")}
    return out


def load_vanilla_ids(cfg: StreamMod) -> dict[str, str]:
    """Ids the pack leaves vanilla although their slot ships: id -> the reason.

    A slot answers every id routed to it with one clip, so an id whose own line
    means something else than that clip (a keyword collision, say) would play a
    wrong line; the table names those ids and the vanilla line plays instead.
    """
    out: dict[str, str] = {}
    if cfg.vanilla_csv is not None:
        if not cfg.vanilla_csv.is_file():
            return out
        with cfg.vanilla_csv.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                line_id = r[cfg.csv_id_column].strip()
                if line_id in out:
                    raise SystemExit(f"{_table_name(cfg, cfg.vanilla_csv, cfg.cuts_csv)} names {line_id} twice")
                out[line_id] = (r.get("reason") or "").strip()
        return out
    for r in load_cuts(cfg):
        if (r.get("left_vanilla") or "").strip().lower() in ("true", "yes", "1"):
            line_id = r[cfg.csv_id_column].strip()
            if line_id in out:
                raise SystemExit(f"{cfg.cuts_csv.name} names {line_id} as left_vanilla twice")
            out[line_id] = (r.get("vanilla_reason") or "").strip()
    return out


def load_picks(cfg: StreamMod) -> dict[str, list[dict]]:
    """The mod's takes table as slot -> takes; a callout row cannot key an id."""
    table = takes_mod.load_takes(cfg.takes_csv)
    if table.callouts:
        bad = table.callouts[0]["slot"]
        raise ValueError(f"invalid {cfg.name} take: {bad!r}")
    return table.by_slot


def cut_clip(cfg: StreamMod, slot: str, pick: dict, by_base: dict[str, str],
             extracted: dict[str, Path], work: Path, ff: str,
             normalize: bool = True) -> tuple[Path, float, float]:
    """The slot's clip as an ogg, cut and level-matched from its curated pick."""
    base = Path(pick["source_file"]).name
    path = by_base.get(base)
    src = extracted.get(path) if path else None
    if src is None:
        raise SystemExit(f"{slot}: {base} is not in the archive")
    ranges = takes_mod.parse_splits(pick.get("splits", ""))
    if ranges:
        dest = work / f"{Path(base).stem}_cut{len(ranges)}.ogg"
        clips.cut_ogg_ranges(src, ranges, dest, ff)
        start, end = ranges[0][0], ranges[-1][1]
    else:
        start, end = float(pick["t_start"]), float(pick["t_end"])
        if end <= start:
            raise SystemExit(f"{slot}: {cfg.takes_csv.name} has no usable range for {path}")
        dest = work / f"{Path(base).stem}_p{start:.2f}-{end:.2f}.ogg"
        clips.cut_ogg(src, start, end, dest, ff)
    if normalize:
        clips.match_level(dest, ff, target_dbfs=cfg.target_peak_dbfs)
    return dest, start, end


def _rewrite_deal_cols(csv_path: Path, deal_map: dict[tuple[str, str], list[str]]) -> None:
    """Update `n_ids` and `example_id` in `csv_path` only when a row's deal actually changed."""
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    if "n_ids" not in fieldnames or "example_id" not in fieldnames:
        return
    changed = False
    for r in rows:
        if r.get("kind") != "slot":
            continue
        assigned = deal_map.get((r["slot"], r["take_index"]), [])
        n_str = str(len(assigned))
        ex_str = assigned[0] if assigned else ""
        if r["n_ids"] != n_str or r["example_id"] != ex_str:
            r["n_ids"] = n_str
            r["example_id"] = ex_str
            changed = True
    if changed:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        csv_path.write_text(buf.getvalue(), encoding="utf-8")


def _sync_takes_deal_columns(
    cfg: StreamMod,
    ids: list[tuple[str, str, str]],
    vorbis: dict[str, str],
    picks: dict[str, list[dict]],
    remove_slots: set[str],
    vanilla: dict[str, str],
    extra_loaded: list[tuple[ExtraStreamBank, list[dict], dict[str, list[dict]], dict[str, str]]],
) -> None:
    """Keep cached `n_ids` and `example_id` in takes CSVs synced with the canonical round-robin deal."""
    dealt: dict[str, int] = {}
    primary_map: dict[tuple[str, str], list[str]] = {}
    for line_id, slot, _also in ids:
        takes = picks.get(slot) or []
        if not takes or slot in remove_slots or line_id in vanilla:
            continue
        t_idx = dealt.get(slot, 0) % len(takes) + 1
        dealt[slot] = dealt.get(slot, 0) + 1
        if line_id not in vorbis:
            primary_map.setdefault((slot, str(t_idx)), []).append(line_id)
    _rewrite_deal_cols(cfg.takes_csv, primary_map)

    for eb, eb_rows, eb_picks, eb_vanilla in extra_loaded:
        eb_dealt: dict[str, int] = {}
        eb_map: dict[tuple[str, str], list[str]] = {}
        for r in eb_rows:
            eid = r[cfg.csv_id_column].strip()
            slot = r["slot"].strip()
            if eid in eb_vanilla:
                continue
            slot_takes = eb_picks.get(slot) or picks.get(slot) or []
            if not slot_takes:
                continue
            t_idx = eb_dealt.get(slot, 0) % len(slot_takes) + 1
            eb_dealt[slot] = eb_dealt.get(slot, 0) + 1
            if slot in eb_picks:
                eb_map.setdefault((slot, str(t_idx)), []).append(eid)
        _rewrite_deal_cols(eb.takes_csv, eb_map)


def write_zip(out: Path, files: dict[str, bytes], zip_date: tuple) -> tuple[int, str]:
    """The pack plus its `.sha256` sidecar: sorted names, one pinned date, level 9."""
    out.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name)
            info.date_time = zip_date
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, files[name])
    data = buf.getvalue()
    out.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    try:
        name = out.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        name = out.name
    out.with_suffix(out.suffix + ".sha256").write_text(sha + "  " + name + "\n", encoding="utf-8")
    return len(data), sha


def build(cfg: StreamMod, *, out: Path | None = None, normalize: bool = True,
          include_vorbis_ids: bool = False, source_dir: Path | None = None,
          sync_deal_cols: bool = False) -> dict:
    """Build the mod's `.stream` pack; returns the pack stats."""
    # fail before any decoding work: a typo in --source-dir used to be discovered
    # only after the picks were resolved, as an empty `available` mapping that
    # silently fell back to unpacking the archive
    if source_dir is not None and not source_dir.is_dir():
        raise SystemExit(f"--source-dir is not a directory: {source_dir}")
    determinism.enter(__file__)
    archives = [archive for archive, _suffix in cfg.archives if archive.is_file()]
    missing_archives = [archive for archive, _suffix in cfg.archives if not archive.is_file()]
    if missing_archives and source_dir is None:
        raise SystemExit(f"missing {missing_archives[0]}")
    if archives:
        clips.import_py7zr()
    ff = clips.ffmpeg_bin()

    ids = load_ids(cfg)
    vorbis = load_vorbis_ids(cfg)
    picks = load_picks(cfg)
    removed = load_removed(cfg)
    vanilla = load_vanilla_ids(cfg)
    remove_slots = set(removed)
    slots = {slot for _id, slot, _also in ids}
    unpicked = sorted(slots - picks.keys() - remove_slots)
    if unpicked:
        raise SystemExit(f"slots without a clip in {cfg.takes_csv.name}: " + ", ".join(unpicked))
    unknown = sorted(vorbis.keys() - {line_id for line_id, _s, _a in ids})
    if unknown:
        raise SystemExit(f"{_table_name(cfg, cfg.vorbis_csv, cfg.cuts_csv)} names ids that are not in the cuts table: "
                         + ", ".join(unknown))
    slot_of = {line_id: slot for line_id, slot, _also in ids}
    unknown_vanilla = sorted(vanilla.keys() - slot_of.keys())
    if unknown_vanilla:
        raise SystemExit(f"{_table_name(cfg, cfg.vanilla_csv, cfg.cuts_csv)} names ids that are not in the cuts table: "
                         + ", ".join(unknown_vanilla))
    # a vanilla id under a removed slot, or a Vorbis id, is already vanilla: the table would
    # claim a decision the pack makes anyway
    redundant = sorted(line_id for line_id in vanilla
                       if line_id in vorbis or slot_of[line_id] in remove_slots)
    if redundant:
        raise SystemExit(f"{_table_name(cfg, cfg.vanilla_csv, cfg.cuts_csv)} names ids the pack already leaves vanilla: "
                         + ", ".join(redundant))
    silent = sorted(line_id for line_id, reason in vanilla.items() if not reason)
    if silent:
        raise SystemExit(f"{_table_name(cfg, cfg.vanilla_csv, cfg.cuts_csv)} leaves ids without a reason: " + ", ".join(silent))

    # Load any auxiliary stream banks (e.g. robbers_mission_gen) and verify their slots/takes.
    extra_loaded: list[tuple[ExtraStreamBank, list[dict], dict[str, list[dict]], dict[str, str]]] = []
    for eb in cfg.extra_banks:
        with eb.cuts_csv.open(newline="", encoding="utf-8") as f:
            eb_rows = list(csv.DictReader(f))
        if not eb_rows:
            raise SystemExit(f"no rows in {eb.cuts_csv}")
        seen_eb: set[str] = set()
        eb_vanilla: dict[str, str] = {}
        for r in eb_rows:
            eid = r[cfg.csv_id_column].strip()
            if not eid.isdigit() or eid in seen_eb:
                raise SystemExit(f"{eb.cuts_csv.name}: invalid or duplicate id {eid!r}")
            seen_eb.add(eid)
            if (r.get("left_vanilla") or "").strip().lower() in ("true", "yes", "1"):
                reason = (r.get("vanilla_reason") or "").strip()
                if not reason:
                    raise SystemExit(f"{eb.cuts_csv.name}: left_vanilla id {eid} has no reason")
                eb_vanilla[eid] = reason
        eb_table = takes_mod.load_takes(eb.takes_csv)
        if eb_table.callouts:
            raise ValueError(f"invalid {eb.takes_csv.name} take: {eb_table.callouts[0]['slot']!r}")
        eb_picks = eb_table.by_slot
        overlap_slots = sorted(set(eb_picks) & set(picks))
        if overlap_slots:
            raise SystemExit(f"{eb.takes_csv.name} duplicates primary slots: {', '.join(overlap_slots)}")
        eb_live_slots = {r["slot"].strip() for r in eb_rows if r[cfg.csv_id_column].strip() not in eb_vanilla}
        eb_unpicked = sorted(eb_live_slots - eb_picks.keys() - (picks.keys() - remove_slots))
        if eb_unpicked:
            raise SystemExit(f"{eb.cuts_csv.name} slots without takes: {', '.join(eb_unpicked)}")
        extra_loaded.append((eb, sorted(eb_rows, key=lambda r: r[cfg.csv_id_column].strip()), eb_picks, eb_vanilla))

    # The context manager cleans the scratch tree deterministically, even on error;
    # a bare TemporaryDirectory() leaked it until interpreter shutdown.
    with tempfile.TemporaryDirectory(prefix=f"{cfg.name}_stream_") as work:
        stage = Path(work)
        live = {slot: p for slot, p in picks.items() if slot not in remove_slots}
        all_extra_takes = {slot: t for _eb, _rows, eb_picks, _van in extra_loaded for slot, t in eb_picks.items()}
        members = []
        for archive, suffix in cfg.archives:
            if archive in archives:
                members += clips.list_7z_members(archive, suffix)
        by_base = {base: path for _size, base, path in members}
        available = clips.available_by_name(source_dir) if source_dir is not None else {}
        source_bases = {Path(p["source_ogg"]).name
                        for pool in (live, all_extra_takes)
                        for takes in pool.values() for p in takes}
        unknown = sorted(source_bases - by_base.keys() - available.keys())
        if unknown:
            raise SystemExit("source clips not found in the archives or --source-dir: " + ", ".join(unknown))
        # With --source-dir an absent archive is fine when every wanted clip is
        # already extracted. Map those basenames directly instead of demanding
        # the archive merely to learn its member paths.
        for base in source_bases - by_base.keys():
            by_base[base] = base
        wanted = {by_base[base] for base in source_bases}
        # --source-dir: prefer already-extracted files (matched by basename) and only
        # unpack the remaining wanted members from the archives.
        extracted: dict[str, Path] = {}
        remaining = set(wanted)
        if source_dir is not None:
            for member in sorted(wanted):
                local = available.get(Path(member).name)
                if local is not None:
                    extracted[member] = local
                    remaining.discard(member)
        if remaining:
            if not archives:
                raise SystemExit(f"missing {missing_archives[0]} for clips not present in --source-dir: "
                                 + ", ".join(sorted(remaining)))
            extracted.update(clips.extract_selected(remaining, stage / "src", archives))

        clip = {}
        pcm_by_key: dict[tuple[str, int], bytes] = {}
        vorbis_slots = sorted({
            slot for line_id, slot, _also in ids
            if line_id in vorbis and slot not in remove_slots and slot in live
        }) if cfg.beardlib_vorbis_prefix and not include_vorbis_ids else []
        vorbis_slot_set = set(vorbis_slots)
        combined_live = {**live, **all_extra_takes}
        for slot in sorted(combined_live):
            for take_number, take in enumerate(combined_live[slot], 1):
                dest, start, end = cut_clip(cfg, f"{slot} take {take_number}", take, by_base,
                                            extracted, stage, ff, normalize=normalize)
                pcm = clips.pcm_mono(dest, ff, rate=wwise_ima.SAMPLE_RATE)
                if slot in vorbis_slot_set:
                    pcm_by_key[(slot, take_number)] = pcm.tobytes()
                blob = wwise_ima.encode(pcm, 1)
                channels, rate, data = wwise_ima.read(blob)
                assert channels == 1 and rate == wwise_ima.SAMPLE_RATE
                clip[(slot, take_number)] = (blob, start, end, pcm.shape[0] / wwise_ima.SAMPLE_RATE,
                                            pcm.shape[0] // wwise_ima.FRAMES * wwise_ima.FRAMES)

        install = cfg.install + "/"
        files = {
            install + "mod.txt": cfg.render_mod_txt().encode("utf-8"),
        }
        if vorbis_slots and cfg.beardlib_vorbis_prefix:
            slot_events = takes_mod.load_slot_events(cfg.slots_csv)
            skip_ev = set(cfg.beardlib_skip_events)
            ns = cfg.beardlib_sound_prefix or cfg.name
            xml_lines = [
                f'<mod name={saxutils.quoteattr(cfg.install)} min_lib_ver="3.38" '
                'core_class="hooks/beardlib_sound_fix.lua">',
                '\t<Hooks directory="hooks">',
                '\t\t<hook source_file="lib/setups/setup" file="beardlib_sound_fix.lua"/>',
                "\t</Hooks>",
                '\t<Sounds directory="voicelines">',
            ]
            seen_redirects: set[tuple[str, str]] = set()
            for slot in vorbis_slots:
                events = [ev for ev in slot_events.get(slot, ()) if ev not in skip_ev]
                if not events:
                    continue
                slug = slot.replace(".", "_")
                group_id = f"{ns}_{slug}"
                slot_takes = live[slot]
                sound_ids: list[str] = []
                for take_index in range(1, len(slot_takes) + 1):
                    sid = group_id if len(slot_takes) == 1 else f"{group_id}_{take_index}"
                    ogg_name = f"{sid}.ogg"
                    ogg_path = stage / ogg_name
                    ogg_bytes = clips.encode_vorbis_deterministic(
                        pcm_by_key[(slot, take_index)], ogg_path, ff, rate=wwise_ima.SAMPLE_RATE,
                    )
                    files[f"{install}voicelines/{ogg_name}"] = ogg_bytes
                    xml_lines.append(
                        f'\t\t<sound id={saxutils.quoteattr(sid)} path={saxutils.quoteattr(ogg_name)}/>'
                    )
                    sound_ids.append(sid)
                if len(sound_ids) > 1:
                    xml_lines.append(f'\t\t<random id={saxutils.quoteattr(group_id)}>')
                    for sid in sound_ids:
                        xml_lines.append(f'\t\t\t<sound id={saxutils.quoteattr(sid)}/>')
                    xml_lines.append("\t\t</random>")
                for ev in events:
                    rkey = (ev, cfg.beardlib_vorbis_prefix)
                    if rkey in seen_redirects:
                        raise ValueError(f"duplicate hybrid redirect {rkey!r}")
                    seen_redirects.add(rkey)
                    xml_lines.append(
                        f'\t\t<redirect id={saxutils.quoteattr(ev)} '
                        f'to={saxutils.quoteattr(group_id)} '
                        f'prefix={saxutils.quoteattr(cfg.beardlib_vorbis_prefix)}/>'
                    )
            xml_lines.extend(["\t</Sounds>", "</mod>"])
            files[install + "main.xml"] = ("\n".join(xml_lines) + "\n").encode("utf-8")
            files[install + "hooks/beardlib_sound_fix.lua"] = geralt.render_sound_fix_lua().encode("utf-8")
        else:
            files[install + "main.xml"] = cfg.render_main_xml().encode("utf-8")
        manifest = io.StringIO()
        w = csv.writer(manifest, lineterminator="\n")
        w.writerow([cfg.id_column, "slot", "take_index", "also_slots", "cut_line", "source_ogg",
                    "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
        seconds = 0.0
        removed_ids = 0
        vanilla_ids = 0
        # A slot's takes cycle across its ids in id order, so a repeated bark varies
        # instead of replaying one clip; the ids are sorted, so the deal is stable.
        # An id that is not written takes no take: only a written id consumes one.
        dealt: dict[str, int] = {}
        for line_id, slot, also in ids:
            takes = live.get(slot) or picks.get(slot) or []
            written = slot not in remove_slots and line_id not in vanilla
            assigned_take: int | str = dealt.get(slot, 0) % len(takes) + 1 if takes and written else ""
            if takes and written:
                dealt[slot] = dealt.get(slot, 0) + 1
            if slot in remove_slots:
                removed_ids += 1
                skipped = cfg.removed_note
                start, end = 0.0, 0.0
                clip_s, frames, blob = 0.0, 0, b""
            elif line_id in vanilla:
                vanilla_ids += 1
                skipped = f"{cfg.vanilla_note}: {vanilla[line_id]}"
                start, end = 0.0, 0.0
                clip_s, frames, blob = 0.0, 0, b""
            elif line_id in vorbis and not include_vorbis_ids:
                assert isinstance(assigned_take, int)
                blob, start, end, clip_s, frames = clip[(slot, assigned_take)]
                skipped = "vorbis id left vanilla"
            else:
                assert isinstance(assigned_take, int)
                blob, start, end, clip_s, frames = clip[(slot, assigned_take)]
                skipped = ""
            if not skipped:
                files[f"{install}{cfg.bank}/{line_id}.stream"] = blob
                seconds += clip_s
            src_pick = takes[assigned_take - 1] if takes and isinstance(assigned_take, int) else {}
            w.writerow([line_id, slot, assigned_take, also, src_pick.get("cut_line", ""),
                        src_pick.get("source_ogg", ""), f"{start:.3f}", f"{end:.3f}",
                        f"{clip_s:.3f}", frames, len(blob), skipped])
        files[install + cfg.manifest_name] = manifest.getvalue().encode("utf-8")
        n_primary_files = sum(1 for name in files if name.startswith(f"{install}{cfg.bank}/") and name.endswith(".stream"))
        extra_stats: list[dict] = []
        extra_seconds = 0.0
        for eb, eb_rows, eb_picks, eb_vanilla in extra_loaded:
            em = io.StringIO()
            ew = csv.writer(em, lineterminator="\n")
            ew.writerow([cfg.id_column, "slot", "take_index", "also_slots", "cut_line", "source_ogg",
                         "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
            eb_dealt: dict[str, int] = {}
            eb_written = 0
            eb_sec = 0.0
            for r in eb_rows:
                eid = r[cfg.csv_id_column].strip()
                slot = r["slot"].strip()
                if eid in eb_vanilla:
                    skipped = f"{cfg.vanilla_note}: {eb_vanilla[eid]}"
                    ew.writerow([eid, slot, "", "", "", "", "0.000", "0.000", "0.000", 0, 0, skipped])
                    continue
                slot_takes = eb_picks.get(slot) or live[slot]
                t_idx = eb_dealt.get(slot, 0) % len(slot_takes) + 1
                eb_dealt[slot] = eb_dealt.get(slot, 0) + 1
                blob, start, end, clip_s, frames = clip[(slot, t_idx)]
                files[f"{install}{eb.bank}/{eid}.stream"] = blob
                eb_written += 1
                eb_sec += clip_s
                src_pick = slot_takes[t_idx - 1]
                ew.writerow([eid, slot, t_idx, "", src_pick.get("cut_line", ""),
                             src_pick.get("source_ogg", ""), f"{start:.3f}", f"{end:.3f}",
                             f"{clip_s:.3f}", frames, len(blob), ""])
            files[install + eb.manifest_name] = em.getvalue().encode("utf-8")
            extra_seconds += eb_sec
            extra_stats.append({
                "bank": eb.bank,
                "streams": eb_written,
                "ids": len(eb_rows),
                "vanilla": len(eb_vanilla),
                "audio_s": eb_sec,
            })

        n_files = sum(1 for name in files if name.endswith(".stream"))
        files[install + "README.txt"] = cfg.render_readme(
            n_primary_files, len(ids), len(vorbis), seconds, removed_ids, vanilla_ids).encode("utf-8")

        out_zip = out or cfg.out_zip
        size, sha = write_zip(out_zip, files, cfg.zip_date)
        if sync_deal_cols:
            _sync_takes_deal_columns(cfg, ids, vorbis, picks, remove_slots, vanilla, extra_loaded)
        extra_msg = ""
        if extra_stats:
            bits = [f"{Path(s['bank']).name}={s['streams']}/{s['ids']}" for s in extra_stats]
            extra_msg = " extra=(" + ", ".join(bits) + ")"
        print(f"wrote {out_zip} ({size} bytes) sha256={sha[:12]}… streams={n_files} "
              f"(primary={n_primary_files}/{len(ids)}{extra_msg}) takes={len(clip)} "
              f"removed={removed_ids} vanilla={vanilla_ids} audio={seconds + extra_seconds:.0f}s")
        return {"out": out_zip, "bytes": size, "sha": sha, "streams": n_files,
                "primary_streams": n_primary_files, "extra_banks": extra_stats,
                "ids": len(ids), "takes": len(clip), "removed": removed_ids,
                "vanilla": vanilla_ids, "audio_s": seconds + extra_seconds}
