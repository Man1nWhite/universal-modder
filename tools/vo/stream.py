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
import io
import sys
import tempfile
from pathlib import Path
from xml.sax import saxutils

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
import sevenzip_pack  # noqa: E402
import wwise_ima  # noqa: E402

from . import clips, geralt, ledger
from . import takes as takes_mod
from .config import ExtraStreamBank, StreamMod


def _ledger_rows(cfg: StreamMod) -> list[dict]:
    """The mod's ledger rows for the bank this pack writes, in id order.

    The ledger is the build input (D145): it states, per id, the take that id plays
    and whether it ships at all. Nothing here re-derives the deal.
    """
    return [r for r in ledger.rows_of(cfg) if r["bank"] == ledger.bank_of(cfg.bank)]


def load_ids(cfg: StreamMod) -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per voice-line id, in the ledger's id order."""
    rows = _ledger_rows(cfg)
    if not rows:
        raise SystemExit(f"no {cfg.bank} rows in {cfg.ledger_csv.name}")
    out: list[tuple[str, str, str]] = []
    for r in sorted((row for row in rows if row["kind"] == "id"),
                    key=lambda r: r["stream_id"]):
        line_id, slot = r["stream_id"].strip(), r["category"].strip()
        if not line_id.isdigit():
            raise SystemExit(f"not a numeric voice-line id: {line_id!r}")
        # A genuinely unclassified line may still be explicitly left vanilla. It
        # has no pool/slot, but is retained in the manifest as an ID-level decision.
        if not slot and r["state"] != "left vanilla (unwritten)":
            raise SystemExit(f"voice-line id {line_id} names no slot")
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


def load_vanilla_ids(cfg: StreamMod) -> dict[str, str]:
    """Ids the pack leaves vanilla although their slot ships: id -> the reason."""
    out: dict[str, str] = {}
    for r in _ledger_rows(cfg):
        if r["state"] == "left vanilla (unwritten)":
            line_id = r["stream_id"]
            if line_id in out:
                raise SystemExit(f"{cfg.ledger_csv.name} names {line_id} as left_vanilla twice")
            out[line_id] = r["notes"] or "left vanilla"
    return out


def load_picks(cfg: StreamMod) -> dict[str, list[dict]]:
    """This bank's take pools, read from its ledger rows (D151: no retired takes table).

    Stream-route ID rows state the deal. Retained `kind=slot`/`callout` rows can
    also carry additional takes that no ID happened to receive, so the pool reader
    merges and deduplicates those source-inventory rows by take index.
    """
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
    """The pack plus its `.sha256` sidecar: sorted names and one pinned date."""
    from pack_checksum import write_pack_checksum

    out.parent.mkdir(parents=True, exist_ok=True)
    data = sevenzip_pack.sevenzip_bytes(((name, files[name]) for name in sorted(files)), stamp=zip_date)
    out.write_bytes(data)
    sha = write_pack_checksum(out, ROOT)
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
    slots = {slot for line_id, slot, _also in ids if slot and line_id not in vanilla}
    unpicked = sorted(slots - picks.keys() - remove_slots)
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
    ledger_rows = ledger.rows_of(cfg)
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
            if r["state"] == "left vanilla (unwritten)":
                reason = (r.get("notes") or "").strip()
                if not reason:
                    raise SystemExit(f"{cfg.ledger_csv.name}: left-vanilla id {eid} has no reason")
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
        explicit_redirects = cfg.beardlib_event_redirects if (
            cfg.beardlib_vorbis_prefix and not include_vorbis_ids
        ) else ()
        if cfg.beardlib_event_redirects and not cfg.beardlib_vorbis_prefix:
            raise ValueError("scoped stream redirects require a BeardLib prefix")
        explicit_slots = {redirect.slot for redirect in explicit_redirects}
        unknown_redirect_slots = sorted(explicit_slots - live.keys())
        if unknown_redirect_slots:
            raise ValueError(f"scoped redirects name slots without takes: {unknown_redirect_slots}")
        if any(not redirect.prefixes for redirect in explicit_redirects):
            raise ValueError("a scoped stream redirect needs at least one switch value")
        redirect_slots = sorted(vorbis_slot_set | explicit_slots)
        redirect_slot_set = set(redirect_slots)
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
                if slot in redirect_slot_set:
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
        if redirect_slots and cfg.beardlib_vorbis_prefix:
            slot_events = takes_mod.load_slot_events()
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
            seen_redirects: set[tuple[str, tuple[str, ...]]] = set()
            explicit_events = {redirect.event for redirect in explicit_redirects}
            regular_events = {ev for slot in vorbis_slot_set for ev in slot_events.get(slot, ())
                              if ev not in skip_ev}
            overlap = explicit_events & regular_events
            if overlap:
                # BeardLib iterates redirects with pairs(), so a general and a scoped redirect for
                # one event would make the winner depend on hash order rather than specificity.
                raise ValueError(f"scoped and Vorbis redirects overlap for: {sorted(overlap)}")
            for slot in redirect_slots:
                events = [ev for ev in slot_events.get(slot, ()) if ev not in skip_ev] \
                    if slot in vorbis_slot_set else []
                if not events and slot not in explicit_slots:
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
                    regular_key = (ev, (cfg.beardlib_vorbis_prefix,))
                    if regular_key in seen_redirects:
                        raise ValueError(f"duplicate hybrid redirect {regular_key!r}")
                    seen_redirects.add(regular_key)
                    xml_lines.append(
                        f'\t\t<redirect id={saxutils.quoteattr(ev)} '
                        f'to={saxutils.quoteattr(group_id)} '
                        f'prefix={saxutils.quoteattr(cfg.beardlib_vorbis_prefix)}/>'
                    )
            for redirect in explicit_redirects:
                group_id = f"{ns}_{redirect.slot.replace('.', '_')}"
                scoped_key = (redirect.event, redirect.prefixes)
                if scoped_key in seen_redirects:
                    raise ValueError(f"duplicate scoped redirect {scoped_key!r}")
                seen_redirects.add(scoped_key)
                xml_lines.extend([
                    f'\t\t<redirect id={saxutils.quoteattr(redirect.event)} '
                    f'to={saxutils.quoteattr(group_id)} '
                    f'prefix={saxutils.quoteattr(cfg.beardlib_vorbis_prefix)} prefixes_strict="true">',
                    '\t\t\t<prefixes>',
                    *(f'\t\t\t\t<value_node value={saxutils.quoteattr(prefix)}/>'
                      for prefix in redirect.prefixes),
                    '\t\t\t</prefixes>',
                    '\t\t</redirect>',
                ])
            xml_lines.extend(["\t</Sounds>", "</mod>"])
            files[install + "main.xml"] = ("\n".join(xml_lines) + "\n").encode("utf-8")
            files[install + "hooks/beardlib_sound_fix.lua"] = geralt.render_sound_fix_lua().encode("utf-8")
        else:
            files[install + "main.xml"] = cfg.render_main_xml().encode("utf-8")
        manifest = io.StringIO()
        w = csv.writer(manifest, lineterminator="\n")
        silent_blob = b""
        silent_s = 0.0
        if cfg.silence_unvoiced:
            import numpy as np
            assert cfg.silence_frames > 0 and cfg.silence_frames % wwise_ima.FRAMES == 0
            silent_blob = wwise_ima.encode(np.zeros((cfg.silence_frames, 1), dtype=np.int16), 1)
            sch, srate, _sdata = wwise_ima.read(silent_blob)
            assert sch == 1 and srate == wwise_ima.SAMPLE_RATE
            silent_s = cfg.silence_frames / wwise_ima.SAMPLE_RATE

        w.writerow([cfg.id_column, "slot", "take_index", "also_slots", "cut_line", "source_ogg",
                    "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
        seconds = 0.0
        removed_ids = 0
        vanilla_ids = 0
        primary_silent = 0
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
                if cfg.silence_unvoiced:
                    skipped = f"silenced: {cfg.removed_note}"
                    start, end = 0.0, 0.0
                    clip_s, frames, blob = silent_s, cfg.silence_frames, silent_blob
                    files[f"{install}{cfg.bank}/{line_id}.stream"] = blob
                    primary_silent += 1
                else:
                    skipped = cfg.removed_note
                    start, end = 0.0, 0.0
                    clip_s, frames, blob = 0.0, 0, b""
            elif line_id in vanilla:
                vanilla_ids += 1
                if cfg.silence_unvoiced:
                    skipped = f"silenced: {cfg.vanilla_note}: {vanilla[line_id]}"
                    start, end = 0.0, 0.0
                    clip_s, frames, blob = silent_s, cfg.silence_frames, silent_blob
                    files[f"{install}{cfg.bank}/{line_id}.stream"] = blob
                    primary_silent += 1
                else:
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
            cut_label = "(silence)" if skipped.startswith("silenced:") else src_pick.get("cut_line", "")
            w.writerow([line_id, slot, assigned_take, also, cut_label,
                        src_pick.get("source_ogg", ""), f"{start:.3f}", f"{end:.3f}",
                        f"{clip_s:.3f}", frames, len(blob), skipped])
        files[install + cfg.manifest_name] = manifest.getvalue().encode("utf-8")
        n_primary_total = sum(1 for name in files if name.startswith(f"{install}{cfg.bank}/") and name.endswith(".stream"))
        n_primary_files = n_primary_total - primary_silent
        extra_stats: list[dict] = []
        extra_seconds = 0.0
        extra_silent = 0
        for eb, eb_rows, eb_picks, eb_vanilla in extra_loaded:
            em = io.StringIO()
            ew = csv.writer(em, lineterminator="\n")
            ew.writerow([cfg.id_column, "slot", "take_index", "also_slots", "cut_line", "source_ogg",
                         "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
            eb_written = 0
            eb_silent = 0
            eb_sec = 0.0
            for r in eb_rows:
                eid = r["stream_id"].strip()
                slot = r["category"].strip()
                if eid in eb_vanilla:
                    if cfg.silence_unvoiced:
                        files[f"{install}{eb.bank}/{eid}.stream"] = silent_blob
                        eb_silent += 1
                        ew.writerow([eid, slot, "", "", "(silence)", "", "0.000", "0.000",
                                     f"{silent_s:.3f}", cfg.silence_frames, len(silent_blob),
                                     f"silenced: {cfg.vanilla_note}: {eb_vanilla[eid]}"])
                    else:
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
            extra_silent += eb_silent
            extra_stats.append({
                "bank": eb.bank,
                "streams": eb_written,
                "silent_streams": eb_silent,
                "ids": len(eb_rows),
                "vanilla": len(eb_vanilla),
                "audio_s": eb_sec,
            })

        n_silent = primary_silent + extra_silent
        n_files = sum(1 for name in files if name.endswith(".stream")) - n_silent
        files[install + "README.txt"] = cfg.render_readme(
            n_primary_files, len(ids), len(vorbis), seconds, removed_ids, vanilla_ids).encode("utf-8")

        out_zip = out or cfg.out_zip
        size, sha = write_zip(out_zip, files, cfg.zip_date)
        extra_msg = ""
        if extra_stats:
            bits = [f"{Path(s['bank']).name}={s['streams']}/{s['ids']}" for s in extra_stats]
            extra_msg = " extra=(" + ", ".join(bits) + ")"
        sil_msg = f" silent={n_silent}" if n_silent else ""
        print(f"wrote {out_zip} ({size} bytes) sha256={sha[:12]}… streams={n_files} "
              f"(primary={n_primary_files}/{len(ids)}{extra_msg}){sil_msg} takes={len(clip)} "
              f"removed={removed_ids} vanilla={vanilla_ids} audio={seconds + extra_seconds:.0f}s")
        return {"out": out_zip, "bytes": size, "sha": sha, "streams": n_files,
                "silent_streams": n_silent, "primary_streams": n_primary_files,
                "primary_silent": primary_silent, "extra_banks": extra_stats,
                "ids": len(ids), "takes": len(clip), "removed": removed_ids,
                "vanilla": vanilla_ids, "audio_s": seconds + extra_seconds}
