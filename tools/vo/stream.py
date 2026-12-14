"""The id-keyed `.stream` route: one Wwise IMA file per voice-line id.

This is the route the game itself uses: every heister line is a file
``soundbanks/streamed/<bank>/<id>.stream`` and the game plays it by id, so
writing a file with our audio under the heister's id replaces that one line —
no event table, no BeardLib, no Lua.

The clips come from the mod's takes table, which decides each slot's source —
a file in the mod's source folder — and the sub-ranges it keeps; they
are encoded as IMA ADPCM in Wwise's RIFF container by
``tools/pd2-las/wwise_ima.py``. One file per id, dealt round-robin across a
slot's takes so a repeated bark varies instead of replaying one clip. Three
kinds of id are left vanilla: the ones the vanilla bank streams as Wwise Vorbis
(only a Wwise encoder could write those), the ids of removed slots, and the ids
whose own line means something else than their slot's clip.

Everything mod-specific arrives in the config: table paths, the source folder,
the bank folder, the manifest name, the pack text. This module takes no mod
branches.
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

from . import clips, geralt, ledger
from . import takes as takes_mod
from .config import ExtraStreamBank, StreamMod


def _ledger_rows(cfg: StreamMod) -> list[dict]:
    """The mod's ledger rows for the bank this pack writes, in id order.

    The ledger is the build input (D145): it states, per id, the take that id plays
    and whether it ships at all. Nothing here re-derives the deal.
    """
    return [r for r in ledger.read_ledger(cfg.ledger_csv)
            if r["bank"] == ledger.bank_of(cfg.bank)]


def load_ids(cfg: StreamMod) -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per voice-line id, in the ledger's id order."""
    rows = [r for r in _ledger_rows(cfg) if r.get("kind") == "id"]
    if not rows:
        raise SystemExit(f"no {cfg.bank} id rows in {cfg.ledger_csv.name}")
    out: list[tuple[str, str, str]] = []
    for r in sorted(rows, key=lambda r: r["stream_id"]):
        line_id, slot = r["stream_id"].strip(), r["category"].strip()
        if not line_id.isdigit():
            raise SystemExit(f"not a numeric voice-line id: {line_id!r}")
        # some vanilla/reference rows have no slot; the builder skips them via state
        out.append((line_id, slot, ""))
    return out


def load_vorbis_ids(cfg: StreamMod) -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis: not ours to write in ADPCM."""
    out = {}
    for r in _ledger_rows(cfg):
        if ledger.route_of(r) == "hybrid":
            out[r["stream_id"]] = r["notes"]
    return out


def load_removed(cfg: StreamMod) -> dict[str, dict]:
    """Slots the pack does not answer, left for the vanilla line (none in the ledger)."""
    return {}


#: id-row states that are not shipped as a .stream file (kept in the ledger for
#: reference / coverage accounting but skipped by the builder).
_SKIP_STATES = {
    "left vanilla (unwritten)",
    "mapped, no take (vanilla audio)",
    "event-less (unshipped)",
    "reference bank (no pack)",
    "recorded (no event, unshipped)",
}


def load_vanilla_ids(cfg: StreamMod) -> dict[str, str]:
    """Ids the pack leaves vanilla (unshipped): id -> the reason."""
    out: dict[str, str] = {}
    for r in _ledger_rows(cfg):
        if r["state"] in _SKIP_STATES:
            line_id = r["stream_id"]
            if not line_id:
                continue
            if line_id in out:
                raise SystemExit(f"{cfg.ledger_csv.name} names {line_id} as vanilla/skip twice")
            out[line_id] = r["notes"] or r["state"] or "left vanilla"
    return out


def load_picks(cfg: StreamMod) -> dict[str, list[dict]]:
    """This bank's take pools, read from the ledger (D151: nothing reads `packs/` to build)."""
    return ledger.pools(_ledger_rows(cfg))


def asserted_take(row: dict) -> int:
    """The take index the ledger asserts for this id (1-based, into the slot's pool)."""
    cell = (row.get("take_index") or "").strip()
    if not cell:
        raise SystemExit(f"{row['stream_id']}: the ledger says it ships but names no take")
    return int(cell)


def cut_clip(cfg: StreamMod, slot: str, pick: dict,
             extracted: dict[str, Path], work: Path, ff: str,
             normalize: bool = True) -> tuple[Path, float, float]:
    """The slot's clip as an ogg, cut and level-matched from its curated pick."""
    base = Path(pick["source_file"]).name
    src = extracted.get(base)
    if src is None:
        raise SystemExit(f"{slot}: {base} is not in {cfg.source_dir}")
    ranges = takes_mod.parse_splits(pick.get("splits", ""))
    if ranges:
        dest = work / f"{Path(base).stem}_cut{len(ranges)}.ogg"
        clips.cut_ogg_ranges(src, ranges, dest, ff)
        start, end = ranges[0][0], ranges[-1][1]
    else:
        start, end = float(pick["t_start"]), float(pick["t_end"])
        if end <= start:
            raise SystemExit(f"{slot}: {cfg.ledger_csv.name} has no usable range for {base}")
        dest = work / f"{Path(base).stem}_p{start:.2f}-{end:.2f}.ogg"
        clips.cut_ogg(src, start, end, dest, ff)
    if normalize:
        clips.match_level(dest, ff, target_dbfs=cfg.target_peak_dbfs)
    return dest, start, end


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
          include_vorbis_ids: bool = False, source_dir: Path | None = None) -> dict:
    """Build the mod's `.stream` pack; returns the pack stats."""
    # fail before any decoding work: a typo in the source folder used to be discovered
    # only after the picks were resolved, as an empty `available` mapping
    source_dir = source_dir or cfg.source_dir
    if not source_dir.is_dir():
        raise SystemExit(f"source folder is not a directory: {source_dir}")
    determinism.enter(__file__)
    ff = clips.ffmpeg_bin()

    ids = load_ids(cfg)
    vorbis = load_vorbis_ids(cfg)
    picks = load_picks(cfg)
    removed = load_removed(cfg)
    vanilla = load_vanilla_ids(cfg)
    remove_slots = set(removed)
    slots = {slot for _id, slot, _also in ids}
    shipped_slots = {slot for line_id, slot, _also in ids
                     if slot not in remove_slots and line_id not in vanilla}
    unpicked = sorted(shipped_slots - picks.keys())
    if unpicked:
        raise SystemExit(f"slots without a clip in {cfg.ledger_csv.name}: " + ", ".join(unpicked))
    unknown = sorted(vorbis.keys() - {line_id for line_id, _s, _a in ids})
    if unknown:
        raise SystemExit(f"{cfg.ledger_csv.name} names Vorbis ids the ledger does not carry: "
                         + ", ".join(unknown))
    slot_of = {line_id: slot for line_id, slot, _also in ids}
    unknown_vanilla = sorted(vanilla.keys() - slot_of.keys())
    if unknown_vanilla:
        raise SystemExit(f"{cfg.ledger_csv.name} names vanilla ids the ledger does not carry: "
                         + ", ".join(unknown_vanilla))
    # a vanilla id under a removed slot, or a Vorbis id, is already vanilla: the table would
    # claim a decision the pack makes anyway
    redundant = sorted(line_id for line_id in vanilla
                       if line_id in vorbis or slot_of[line_id] in remove_slots)
    if redundant:
        raise SystemExit(f"{cfg.ledger_csv.name} marks ids as vanilla that are vanilla anyway: "
                         + ", ".join(redundant))
    silent = sorted(line_id for line_id, reason in vanilla.items() if not reason)
    if silent:
        raise SystemExit(f"{cfg.ledger_csv.name} leaves ids without a reason: " + ", ".join(silent))

    # Auxiliary stream banks (e.g. robbers_mission_gen): ids, vanilla flags and the
    # per-id take all come from the ledger; only the take clips come from their table.
    ledger_rows = ledger.read_ledger(cfg.ledger_csv)
    extra_loaded: list[tuple[ExtraStreamBank, list[dict], dict[str, list[dict]], dict[str, str]]] = []
    for eb in cfg.extra_banks:
        # the bank's id rows; its clip rows (D151) are take data, not ids
        eb_rows = [r for r in ledger_rows if r["bank"] == ledger.bank_of(eb.bank)
                   # the ledger's kind=sheet rows (community sheets whose ids no pack ships)
                   # are facts, never ids, so they must not reach the builder
                   and r["kind"] == "id"]
        if not eb_rows:
            raise SystemExit(f"no {ledger.bank_of(eb.bank)} rows in {cfg.ledger_csv.name}")
        seen_eb: set[str] = set()
        eb_vanilla: dict[str, str] = {}
        for r in eb_rows:
            eid = r["stream_id"].strip()
            if not eid.isdigit() or eid in seen_eb:
                raise SystemExit(f"{cfg.ledger_csv.name}: invalid or duplicate {ledger.bank_of(eb.bank)} id {eid!r}")
            seen_eb.add(eid)
            if r["state"] in _SKIP_STATES:
                reason = (r.get("notes") or "").strip() or r["state"] or "vanilla"
                eb_vanilla[eid] = reason
        eb_picks = ledger.pools([r for r in ledger_rows
                                 if r["bank"] == ledger.bank_of(eb.bank)])
        # An auxiliary bank may name a slot the primary bank also voices: its ids then deal the
        # same pool (the mission bank's `ack.copy` and the main bank's are one pool). What it may
        # not do is claim a *different* pool under the same name, which would build two clips for
        # one slot and ship whichever won.
        # An auxiliary bank may voice a slot the primary bank also voices: it deals the same pool
        # to fewer ids, so its own rows are a PREFIX of the primary pool. What it may not do is
        # claim different clips under the same slot name, which would build one slot twice.
        def _clips(pool):
            return [(t["source_file"], t["t_start"], t["t_end"]) for t in pool]

        divergent = sorted(slot for slot in set(eb_picks) & set(picks)
                           if _clips(picks[slot])[:len(eb_picks[slot])] != _clips(eb_picks[slot]))
        if divergent:
            raise SystemExit(f"the {ledger.bank_of(eb.bank)} bank gives a different pool than the "
                             f"primary bank for: " + ", ".join(divergent))
        eb_live_slots = {r["category"].strip() for r in eb_rows if r["stream_id"] not in eb_vanilla}
        eb_unpicked = sorted(slot for slot in eb_live_slots
                             if slot not in eb_picks and slot not in picks)
        if eb_unpicked:
            raise SystemExit(f"{cfg.ledger_csv.name} names {ledger.bank_of(eb.bank)} slots without takes: "
                             + ", ".join(eb_unpicked))
        extra_loaded.append((eb, sorted(eb_rows, key=lambda r: r["stream_id"]), eb_picks, eb_vanilla))

    # The context manager cleans the scratch tree deterministically, even on error;
    # a bare TemporaryDirectory() leaked it until interpreter shutdown.
    with tempfile.TemporaryDirectory(prefix=f"{cfg.name}_stream_") as work:
        stage = Path(work)
        live = {slot: p for slot, p in picks.items() if slot not in remove_slots}
        all_extra_takes = {slot: t for _eb, _rows, eb_picks, _van in extra_loaded for slot, t in eb_picks.items()}
        available = clips.available_by_name(source_dir)
        source_bases = {Path(p["source_ogg"]).name
                        for pool in (live, all_extra_takes)
                        for takes in pool.values() for p in takes}
        unknown = sorted(source_bases - available.keys())
        if unknown:
            raise SystemExit(f"source clips not found in {source_dir}: " + ", ".join(unknown))
        extracted = {base: available[base] for base in sorted(source_bases)}

        clip = {}
        pcm_by_key: dict[tuple[str, int], bytes] = {}
        vorbis_slots = sorted({
            slot for line_id, slot, _also in ids
            if line_id in vorbis and slot not in remove_slots and slot in live
        }) if cfg.beardlib_vorbis_prefix and not include_vorbis_ids else []
        vorbis_slot_set = set(vorbis_slots)
        # an auxiliary bank's own pool wins for the slots it voices: its ids deal that pool, and
        # its rows are a prefix of the primary pool, so the longer of the two is the right size
        combined_live = dict(live)
        for slot, pool in all_extra_takes.items():
            if len(pool) >= len(combined_live.get(slot, [])):
                combined_live[slot] = pool
        for slot in sorted(combined_live):
            for take_number, take in enumerate(combined_live[slot], 1):
                dest, start, end = cut_clip(cfg, f"{slot} take {take_number}", take,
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

        # BeardLib Sounds layer: Vorbis-hybrid fallbacks (ADPCM can't represent these ids)
        # and/or event-only callout clip rows (no stream id, redirect-only). Both are optional
        # and ship as <Sounds> OGGs inside the same stream pack (the Hila pattern).
        callout_clips = [r for r in ledger_rows
                         if ledger.route_of(r) == "beardlib" and r.get("kind") in ("slot", "callout")
                         and r.get("source_file")]
        have_vorbis_layer = bool(vorbis_slots and cfg.beardlib_vorbis_prefix)
        have_callout_layer = bool(callout_clips)

        if have_vorbis_layer or have_callout_layer:
            xml_lines = [
                f'<mod name={saxutils.quoteattr(cfg.install)} min_lib_ver="3.38" '
                'core_class="hooks/beardlib_sound_fix.lua">',
                '\t<Hooks directory="hooks">',
                '\t\t<hook source_file="lib/setups/setup" file="beardlib_sound_fix.lua"/>',
                "\t</Hooks>",
                '\t<Sounds directory="voicelines">',
            ]
            seen_redirects: set[tuple[str, str]] = set()

            if have_vorbis_layer:
                slot_events = takes_mod.load_slot_events()
                skip_ev = set(cfg.beardlib_skip_events)
                ns = cfg.beardlib_sound_prefix or cfg.name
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

            if have_callout_layer:
                # Group callout/slot clip rows by group_id, preserving ledger order.
                groups: dict[str, list[dict]] = {}
                for r in callout_clips:
                    groups.setdefault(r["group_id"], []).append(r)
                for group_id, group_rows in groups.items():
                    sound_ids: list[str] = []
                    for row in group_rows:
                        mp3_name = row["source_file"]
                        src = source_dir / Path(mp3_name).name
                        if not src.is_file():
                            raise SystemExit(f"source {mp3_name!r} missing from {source_dir}")
                        t_start = float(row["t_start"])
                        t_end = float(row["t_end"])
                        pcm_bytes, _dur_s, _gain_db = clips.trim_normalize_pcm(
                            src, t_start, t_end, ff, rate=wwise_ima.SAMPLE_RATE,
                            target_dbfs=cfg.target_peak_dbfs, min_gain_db=-9.0,
                            max_gain_db=12.0, threshold_db=0.2, fade_s=0.005,
                            afilter=getattr(cfg, 'afilter', ''))
                        ogg_name = row["ogg_name"]
                        ogg_path = stage / ogg_name
                        ogg_bytes = clips.encode_vorbis_deterministic(pcm_bytes, ogg_path, ff, rate=wwise_ima.SAMPLE_RATE)
                        files[f"{install}voicelines/{ogg_name}"] = ogg_bytes
                        xml_lines.append(
                            f'\t\t<sound id={saxutils.quoteattr(row["sound_id"])} path={saxutils.quoteattr(ogg_name)}/>'
                        )
                        sound_ids.append(row["sound_id"])
                    if len(sound_ids) > 1:
                        xml_lines.append(f'\t\t<random id={saxutils.quoteattr(group_id)}>')
                        for sid in sound_ids:
                            xml_lines.append(f'\t\t\t<sound id={saxutils.quoteattr(sid)}/>')
                        xml_lines.append("\t\t</random>")
                    prefix = group_rows[0]["prefix"]
                    events = [e for e in (group_rows[0].get("event_ids") or "").split("|") if e]
                    for ev in events:
                        rkey = (ev, prefix)
                        if rkey in seen_redirects:
                            raise ValueError(f"duplicate redirect event {ev!r} for prefix {prefix!r}")
                        seen_redirects.add(rkey)
                        xml_lines.append(
                            f'\t\t<redirect id={saxutils.quoteattr(ev)} '
                            f'to={saxutils.quoteattr(group_id)} '
                            f'prefix={saxutils.quoteattr(prefix)}/>'
                        )

            xml_lines.extend(["\t</Sounds>", "</mod>"])
            files[install + "main.xml"] = ("\n".join(xml_lines) + "\n").encode("utf-8")
            # use the mod's own lua renderer if available, else fall back to geralt's generic one
            render_lua = getattr(cfg, 'render_lua', None) or geralt.render_sound_fix_lua
            files[install + "hooks/beardlib_sound_fix.lua"] = render_lua().encode("utf-8")
        else:
            files[install + "main.xml"] = cfg.render_main_xml().encode("utf-8")
        manifest = io.StringIO()
        w = csv.writer(manifest, lineterminator="\n")
        w.writerow([cfg.id_column, "slot", "take_index", "also_slots", "cut_line", "source_ogg",
                    "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
        seconds = 0.0
        removed_ids = 0
        vanilla_ids = 0
        # The per-id deal is the ledger's: it states the take each id plays (D145), so the
        # build applies an assignment instead of re-deriving one. An id that does not ship
        # names no take.
        asserted = {r["stream_id"]: r for r in ledger_rows if r["bank"] == ledger.bank_of(cfg.bank)}
        for line_id, slot, also in ids:
            takes = live.get(slot) or picks.get(slot) or []
            written = slot not in remove_slots and line_id not in vanilla
            assigned_take: int | str = asserted_take(asserted[line_id]) if written else ""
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
            eb_written = 0
            eb_sec = 0.0
            for r in eb_rows:
                eid = r["stream_id"].strip()
                slot = r["category"].strip()
                if eid in eb_vanilla:
                    skipped = f"{cfg.vanilla_note}: {eb_vanilla[eid]}"
                    ew.writerow([eid, slot, "", "", "", "", "0.000", "0.000", "0.000", 0, 0, skipped])
                    continue
                slot_takes = eb_picks.get(slot) or live[slot]
                t_idx = asserted_take(r)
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
