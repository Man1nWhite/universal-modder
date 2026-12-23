"""The id-keyed `.stream` route: one Wwise IMA file per voice-line id.

This is the route the game itself uses: every heister line is a file
``soundbanks/streamed/<bank>/<id>.stream`` and the game plays it by id, so
writing a file with our audio under the heister's id replaces that one line —
no event table, no BeardLib, no Lua.

`voices.csv` carries one row per ``id x event``: the id's clip/state are row
invariants (the ledger enforces that), the manifest gets one line per row with
that row's event and its take's position in that event's pool, and the
``.stream`` blob is written once per id because it does not vary with the row
that asked for it. `tools/pd2-las/wwise_ima.py` encodes each unique clip into
RIFF IMA ADPCM once. Vorbis-hybrid fallback pools and scoped redirects (when
configured) are named by event — one ``<sound>``/``<random>`` pool per event —
and read `event_ids` and the take pool (`ledger.pools`) straight from
`voices.csv`.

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
from .config import ExtraStreamBank, StreamMod


def _ledger_rows(cfg: StreamMod) -> list[dict]:
    """The mod's ledger rows for the bank this pack writes, in id order."""
    return [r for r in ledger.rows_of(cfg) if r["bank"] == ledger.bank_of(cfg.bank)]


def _id_rows(cfg: StreamMod) -> dict[str, list[dict]]:
    """``stream_id -> [rows...]`` — one row per ``id x event``, file order."""
    index: dict[str, list[dict]] = {}
    for r in sorted((row for row in _ledger_rows(cfg) if row["kind"] == "id"),
                    key=lambda r: r["stream_id"]):
        index.setdefault(r["stream_id"].strip(), []).append(r)
    if not index:
        raise SystemExit(f"no {cfg.bank} id rows in {cfg.ledger_csv.name}")
    for line_id, rs in index.items():
        if not line_id.isdigit():
            raise SystemExit(f"not a numeric voice-line id: {line_id!r}")
        # One id, one clip: the ledger asserts the state/clip invariants, and
        # this loop depends on them (the blob is written once per id).
        for col in ("state", "source_file", "t_start", "t_end", "kind"):
            if len({r[col] for r in rs}) != 1:
                raise SystemExit(
                    f"{cfg.ledger_csv.name}: id {line_id} claims {col}="
                    f"{sorted({r[col] for r in rs})} — one id, one {col}")
    return index


def load_ids(cfg: StreamMod) -> list[tuple[str, str, str]]:
    """(id, events, "") per distinct voice-line id, in id order.

    ``events`` is the id's claim (``|``-joined, file order): an id with no
    event claim still ships by its numeric id; it simply belongs to no event
    pool.
    """
    index = _id_rows(cfg)
    return [(line_id,
             "|".join(dict.fromkeys(_manifest_events(r) for r in rs)),
             "")
            for line_id, rs in index.items()]


def load_vorbis_ids(cfg: StreamMod) -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis: not ours to write in ADPCM."""
    out = {}
    for r in _ledger_rows(cfg):
        if ledger.route_of(r) == "hybrid":
            out[r["stream_id"]] = "vorbis id"
    return out


def load_removed(cfg: StreamMod) -> dict[str, dict]:
    """Pools the pack does not answer, left for the vanilla line (none in the ledger)."""
    return {}


def load_vanilla_ids(cfg: StreamMod) -> dict[str, str]:
    """Ids the pack leaves vanilla: id -> the reason.

    An id claims many events but speaks with one voice: every row of the id
    carries the same state (``_id_rows`` asserts it), so a repeated id here
    is the same truth, not a second one.
    """
    out: dict[str, str] = {}
    for r in _ledger_rows(cfg):
        if r["kind"] == "id" and r["state"] == "left vanilla (unwritten)":
            out[r["stream_id"].strip()] = "no replacement take"
    return out


def load_picks(cfg: StreamMod) -> dict[str, list[dict]]:
    """This bank's take pools, keyed by event (`ledger.pools`).

    Every take row participates — ``id``, ``slot`` and ``callout`` — because
    that is the pool ``voices.csv``'s ``take_index`` was numbered against
    (``tools/vo/explode_events.py`` counted all kinds into one event pool),
    so a manifest line's position is the CSV's own number.
    """
    return ledger.pools(_ledger_rows(cfg))


def asserted_take(row: dict) -> int:
    """The take index the ledger asserts for this id (1-based, into the pool)."""
    cell = (row.get("take_index") or "").strip()
    if not cell:
        raise SystemExit(f"{row['stream_id']}: the ledger says it ships but names no take")
    return int(cell)


def _take_for_row(row: dict, takes: list[dict]) -> dict:
    """The pool take matching this id's asserted clip, else the id row itself.

    Event pools merge every legacy line pool answering the same event(s), so the
    legacy take_index no longer addresses the pool reliably; the clip spec
    (source + trim window) does. A spec absent from the pool (blank-event ids)
    falls back to the row's own asserted clip.
    """
    spec = _clip_spec(row)
    for take in takes:
        if _clip_spec(take) == spec:
            return take
    if takes:
        raise SystemExit(
            f"{row.get('stream_id', '?')}: asserted clip {spec!r} is not in its event pool"
        )
    return row


def _pool_position(takes: list[dict], take: dict) -> int | None:
    """1-based position of `take`'s clip in its event pool (manifest numbering)."""
    spec = _clip_spec(take)
    for i, t in enumerate(takes, 1):
        if _clip_spec(t) == spec:
            return i
    return None


def cut_clip(cfg: StreamMod, label: str, pick: dict,
             extracted: dict[str, Path], work: Path, ff: str,
             normalize: bool = True) -> tuple[Path, float, float]:
    """The clip as an ogg, cut and level-matched from its curated pick."""
    base = Path(pick["source_file"]).name
    src = extracted.get(base)
    if src is None:
        raise SystemExit(f"{label}: {base} is not in {cfg.source_dir}")
    ranges = ledger.parse_splits(pick.get("splits", ""))
    if ranges:
        dest = work / f"{Path(base).stem}_cut{len(ranges)}.ogg"
        clips.cut_ogg_ranges(src, ranges, dest, ff)
        start, end = ranges[0][0], ranges[-1][1]
    else:
        start, end = float(pick["t_start"]), float(pick["t_end"])
        if end <= start:
            raise SystemExit(f"{label}: {cfg.ledger_csv.name} has no usable range for {base}")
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


def _clip_spec(pick: dict) -> tuple[str, str, str, str]:
    return (
        pick.get("source_file") or pick.get("source_ogg") or "",
        pick.get("t_start") or "",
        pick.get("t_end") or "",
        pick.get("splits") or "",
    )


def _manifest_events(row: dict[str, str]) -> str:
    return (row.get("event_ids") or "").strip()


def build(cfg: StreamMod, *, out: Path | None = None, normalize: bool = True,
          include_vorbis_ids: bool = False, source_dir: Path | None = None) -> dict:
    """Build the mod's `.stream` pack; returns the pack stats."""
    source_dir = source_dir or cfg.source_dir
    if not source_dir.is_dir():
        raise SystemExit(f"source folder is not a directory: {source_dir}")
    determinism.enter(__file__)
    ff = clips.ffmpeg_bin()
    sheet = ledger.sheet_events()

    ids = load_ids(cfg)
    id_index = _id_rows(cfg)
    vorbis = load_vorbis_ids(cfg)
    picks = load_picks(cfg)
    removed = load_removed(cfg)
    vanilla = load_vanilla_ids(cfg)
    remove_keys = set(removed)
    # An id claims events, not pools: expand its joined claim before the
    # pool-exists check, which is per event.
    pool_keys = {ev for line_id, pk, _also in ids if line_id not in vanilla
                 for ev in pk.split("|") if ev}
    unpicked = sorted(pool_keys - picks.keys() - remove_keys)
    if unpicked:
        raise SystemExit(f"pools without a clip in {cfg.ledger_csv.name}: " + ", ".join(unpicked))
    unknown = sorted(vorbis.keys() - {line_id for line_id, _s, _a in ids})
    if unknown:
        raise SystemExit(f"{cfg.ledger_csv.name} names Vorbis ids the ledger does not carry: "
                         + ", ".join(unknown))
    pk_of = {line_id: pk for line_id, pk, _also in ids}
    unknown_vanilla = sorted(vanilla.keys() - pk_of.keys())
    if unknown_vanilla:
        raise SystemExit(f"{cfg.ledger_csv.name} names vanilla ids the ledger does not carry: "
                         + ", ".join(unknown_vanilla))
    redundant = sorted(line_id for line_id in vanilla
                       if line_id in vorbis or pk_of[line_id] in remove_keys)
    if redundant:
        raise SystemExit(f"{cfg.ledger_csv.name} marks ids as vanilla that are vanilla anyway: "
                         + ", ".join(redundant))
    silent = sorted(line_id for line_id, reason in vanilla.items() if not reason)
    if silent:
        raise SystemExit(f"{cfg.ledger_csv.name} leaves ids without a reason: " + ", ".join(silent))

    ledger_rows = ledger.rows_of(cfg)
    # One entry per id x event: the id's rows, in file order (the manifest
    # writes one line per row; the blob below is written once per id).
    asserted_rows = [r for rs in id_index.values() for r in rs]

    extra_loaded: list[tuple[ExtraStreamBank, list[dict], dict[str, str]]] = []
    for eb in cfg.extra_banks:
        eb_rows = [r for r in ledger_rows if r["bank"] == ledger.bank_of(eb.bank)
                   and r["kind"] == "id"]
        if not eb_rows:
            raise SystemExit(f"no {ledger.bank_of(eb.bank)} rows in {cfg.ledger_csv.name}")
        eb_by_id: dict[str, list[dict]] = {}
        for r in sorted(eb_rows, key=lambda r: (r["stream_id"], r["event_ids"])):
            eb_by_id.setdefault(r["stream_id"].strip(), []).append(r)
        eb_vanilla: dict[str, str] = {}
        for eid, rs in eb_by_id.items():
            if not eid.isdigit():
                raise SystemExit(
                    f"{cfg.ledger_csv.name}: invalid {ledger.bank_of(eb.bank)} id {eid!r}"
                )
            if len({r["state"] for r in rs}) != 1:
                raise SystemExit(
                    f"{cfg.ledger_csv.name}: {ledger.bank_of(eb.bank)} id {eid} claims "
                    f"states {sorted({r['state'] for r in rs})} — one id, one state")
            if rs[0]["state"] == "left vanilla (unwritten)":
                eb_vanilla[eid] = "no replacement take"
            elif any(not r.get("source_file") for r in rs):
                raise SystemExit(
                    f"{cfg.ledger_csv.name} names {ledger.bank_of(eb.bank)} id {eid} without a source clip"
                )
        extra_loaded.append((eb, sorted(eb_rows, key=lambda r: (r["stream_id"], r["event_ids"])), eb_vanilla))

    with tempfile.TemporaryDirectory(prefix=f"{cfg.name}_stream_") as work:
        stage = Path(work)
        live = {pk: p for pk, p in picks.items() if pk not in remove_keys}

        # Collect every unique clip window needed from primary pools and extra banks.
        specs_to_encode: dict[tuple[str, str, str, str], dict] = {}
        for pk in sorted(live):
            for take in live[pk]:
                spec = _clip_spec(take)
                if spec not in specs_to_encode:
                    specs_to_encode[spec] = {
                        "source_file": spec[0],
                        "t_start": spec[1],
                        "t_end": spec[2],
                        "splits": spec[3],
                        "label": pk,
                    }
        for eb, eb_rows, eb_vanilla in extra_loaded:
            for r in eb_rows:
                eid = r["stream_id"].strip()
                if eid in eb_vanilla:
                    continue
                spec = _clip_spec(r)
                if spec not in specs_to_encode:
                    specs_to_encode[spec] = {
                        "source_file": spec[0],
                        "t_start": spec[1],
                        "t_end": spec[2],
                        "splits": spec[3],
                        "label": f"{ledger.bank_of(eb.bank)}:{eid}",
                    }
        # Event-less primary ids ship by numeric id alone: their asserted clips
        # are in no pool, so collect them here like the extra-bank rows above.
        for r in asserted_rows:
            if ledger.pool_key(r) or not r.get("source_file"):
                continue
            if r["state"] == "left vanilla (unwritten)":
                continue
            spec = _clip_spec(r)
            if spec not in specs_to_encode:
                specs_to_encode[spec] = {
                    "source_file": spec[0],
                    "t_start": spec[1],
                    "t_end": spec[2],
                    "splits": spec[3],
                    "label": f"event-less:{r['stream_id']}",
                }

        # Determine which clips need Vorbis OGGs for hybrid fallback or scoped redirects.
        vorbis_groups: dict[str, tuple[list[dict], list[str]]] = {}
        scoped_takes: dict[int, list[dict]] = {}
        redirect_specs: set[tuple[str, str, str, str]] = set()
        explicit_redirects = cfg.beardlib_event_redirects if (
            cfg.beardlib_vorbis_prefix and not include_vorbis_ids
        ) else ()
        if cfg.beardlib_event_redirects and not cfg.beardlib_vorbis_prefix:
            raise ValueError("scoped stream redirects require a BeardLib prefix")
        if cfg.beardlib_vorbis_prefix and not include_vorbis_ids:
            # One pool per event, named by the event: the hybrid rows that
            # claim it are its takes (a stream twin's take belongs to the
            # .stream side, not to this pack's ogg).
            by_event: dict[str, list[dict]] = {}
            for r in asserted_rows:
                if ledger.route_of(r) != "hybrid":
                    continue
                ev = ledger.event_key(r)
                if ev:
                    by_event.setdefault(ev, []).append(r)
            skip_ev = set(cfg.beardlib_skip_events)
            for ev in sorted(by_event):
                if ev in skip_ev:
                    continue
                if ev not in live:
                    raise SystemExit(
                        f"hybrid event {ev!r} has no takes in {cfg.ledger_csv.name}")
                group_takes: list[dict] = []
                seen_group_specs: set[tuple[str, str, str, str]] = set()
                for take in by_event[ev]:
                    spec = _clip_spec(take)
                    if spec not in seen_group_specs:
                        seen_group_specs.add(spec)
                        group_takes.append(take)
                vorbis_groups[ev] = (group_takes, [ev])
                for take in group_takes:
                    redirect_specs.add(_clip_spec(take))
            for redirect in explicit_redirects:
                if not redirect.prefixes:
                    raise ValueError("a scoped stream redirect needs at least one switch value")
                if redirect.target_group:
                    # id rows and recorded take rows alike: a `slot` take can
                    # belong to the group with no id playing it («Миранда!»).
                    grows = [r for r in _ledger_rows(cfg)
                             if (r.get("group_id") or "").strip() == redirect.target_group
                             and r.get("source_file")]
                    grows.sort(key=lambda r: (int(r["take_index"] or 0), r["stream_id"]))
                    group_takes = []
                    seen_group_specs = set()
                    for r in grows:
                        spec = _clip_spec(r)
                        if spec in seen_group_specs:
                            continue
                        seen_group_specs.add(spec)
                        group_takes.append(dict(r))
                        if spec not in specs_to_encode:
                            specs_to_encode[spec] = {
                                "source_file": spec[0], "t_start": spec[1],
                                "t_end": spec[2], "splits": spec[3],
                                "label": f"{redirect.target_group}:{r['stream_id']}",
                            }
                    if not group_takes:
                        raise ValueError(
                            f"scoped redirect {redirect.event!r} names missing group {redirect.target_group!r}"
                        )
                    scoped_takes[id(redirect)] = group_takes
                    for take in group_takes:
                        redirect_specs.add(_clip_spec(take))
                else:
                    source_pools = live
                    if redirect.bank:
                        source_pools = ledger.pools(
                            [r for r in ledger_rows if r["bank"] == redirect.bank])
                    if redirect.target_events not in source_pools:
                        raise ValueError(
                            f"scoped redirect {redirect.event!r} names missing event pool {redirect.target_events!r}"
                        )
                    scoped_takes[id(redirect)] = source_pools[redirect.target_events]
                    for take in source_pools[redirect.target_events]:
                        redirect_specs.add(_clip_spec(take))

        available = clips.available_by_name(source_dir)
        source_bases = {Path(spec[0]).name for spec in specs_to_encode}
        unknown_sources = sorted(source_bases - available.keys())
        if unknown_sources:
            raise SystemExit(f"source clips not found in {source_dir}: " + ", ".join(unknown_sources))
        extracted = {base: available[base] for base in sorted(source_bases)}

        clip = {}
        pcm_by_key: dict[tuple[str, str, str, str], bytes] = {}
        for spec in sorted(specs_to_encode):
            entry = specs_to_encode[spec]
            dest, start, end = cut_clip(
                cfg, entry["label"], entry, extracted, stage, ff, normalize=normalize
            )
            pcm = clips.pcm_mono(dest, ff, rate=wwise_ima.SAMPLE_RATE)
            if spec in redirect_specs:
                pcm_by_key[spec] = pcm.tobytes()
            blob = wwise_ima.encode(pcm, 1)
            channels, rate, _data = wwise_ima.read(blob)
            assert channels == 1 and rate == wwise_ima.SAMPLE_RATE
            clip[spec] = (blob, start, end, pcm.shape[0] / wwise_ima.SAMPLE_RATE,
                          pcm.shape[0] // wwise_ima.FRAMES * wwise_ima.FRAMES)

        install = cfg.install + "/"
        files = {
            install + "mod.txt": cfg.render_mod_txt().encode("utf-8"),
        }
        if (vorbis_groups or explicit_redirects) and cfg.beardlib_vorbis_prefix:
            xml_lines = [
                f'<mod name={saxutils.quoteattr(cfg.install)} min_lib_ver="3.38" '
                'core_class="hooks/beardlib_sound_fix.lua">',
                '\t<Hooks directory="hooks">',
                '\t\t<hook source_file="lib/setups/setup" file="beardlib_sound_fix.lua"/>',
                "\t</Hooks>",
                # The pool ids are the events themselves: scoping lives on
                # the <Sounds prefix> below (BeardLib copies it down to every
                # child in SoundsModule:ReadSounds), so the same event name
                # in another pack with another prefix cannot collide.
                '\t<Sounds directory="voicelines" prefix='
                + saxutils.quoteattr(cfg.beardlib_vorbis_prefix) + '>',
            ]
            seen_redirects: set[tuple[str, tuple[str, ...]]] = set()
            explicit_events = {redirect.event for redirect in explicit_redirects}
            regular_events = {ev for _sev, events in vorbis_groups.values() for ev in events}
            overlap = explicit_events & regular_events
            if overlap:
                raise ValueError(f"scoped and Vorbis redirects overlap for: {sorted(overlap)}")

            for pool_id, (pool_takes, events) in sorted(vorbis_groups.items()):
                # pool_id is the event: one <sound> per take, one <random>
                # over them when the pool has several, one redirect per event
                # the pool answers.
                sound_ids: list[str] = []
                for take_index, take in enumerate(pool_takes, 1):
                    sid = pool_id if len(pool_takes) == 1 else f"{pool_id}_{take_index}"
                    ogg_name = f"{sid}.ogg"
                    ogg_path = stage / ogg_name
                    ogg_bytes = clips.encode_vorbis_deterministic(
                        pcm_by_key[_clip_spec(take)], ogg_path, ff, rate=wwise_ima.SAMPLE_RATE,
                    )
                    files[f"{install}voicelines/{ogg_name}"] = ogg_bytes
                    xml_lines.append(
                        f'\t\t<sound id={saxutils.quoteattr(sid)} path={saxutils.quoteattr(ogg_name)}/>'
                    )
                    sound_ids.append(sid)
                if len(sound_ids) > 1:
                    xml_lines.append(f'\t\t<random id={saxutils.quoteattr(pool_id)}>')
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
                        f'to={saxutils.quoteattr(pool_id)} '
                        f'prefix={saxutils.quoteattr(cfg.beardlib_vorbis_prefix)}/>'
                    )
            # Events with the same clips and the same switches share the pool of
            # the first of them: one set of OGGs, one redirect per event.
            shared_pools: dict[tuple, str] = {}
            for redirect in explicit_redirects:
                # The scoped pool is named by its event too (its takes come
                # from the target group above; the group_id never enters the
                # XML). The target-group selection happened in the collection
                # step — this loop only registers what it selected.
                pool_takes = scoped_takes[id(redirect)]
                ev = redirect.event
                sound_ids = []
                # The scoped pool must carry the redirect's strict prefixes on
                # its own <random>/<sound> too: an event-named pool id would
                # otherwise be reachable directly through the inherited
                # <Sounds prefix> (non-strict) and leak past the switch rule.
                def _strict_prefixes(indent: str) -> list[str]:
                    return [f"{indent}<prefixes>",
                            *(f"{indent}\t<value_node value={saxutils.quoteattr(prefix)}/>"
                              for prefix in redirect.prefixes),
                            f"{indent}</prefixes>"]
                pool_key = (redirect.prefixes, tuple(sorted(_clip_spec(t) for t in pool_takes)))
                target = shared_pools.setdefault(pool_key, ev)
                for take_index, take in enumerate(pool_takes if target == ev else (), 1):
                    sid = ev if len(pool_takes) == 1 else f"{ev}_{take_index}"
                    ogg_name = f"{sid}.ogg"
                    ogg_path = stage / ogg_name
                    ogg_bytes = clips.encode_vorbis_deterministic(
                        pcm_by_key[_clip_spec(take)], ogg_path, ff, rate=wwise_ima.SAMPLE_RATE,
                    )
                    files[f"{install}voicelines/{ogg_name}"] = ogg_bytes
                    if len(pool_takes) == 1:
                        xml_lines.append(
                            f'\t\t<sound id={saxutils.quoteattr(sid)} '
                            f'path={saxutils.quoteattr(ogg_name)} prefixes_strict="true">'
                        )
                        xml_lines.extend(_strict_prefixes("\t\t\t"))
                        xml_lines.append("\t\t</sound>")
                    else:
                        xml_lines.append(
                            f'\t\t<sound id={saxutils.quoteattr(sid)} path={saxutils.quoteattr(ogg_name)}/>'
                        )
                    sound_ids.append(sid)
                if len(sound_ids) > 1:
                    xml_lines.append(
                        f'\t\t<random id={saxutils.quoteattr(ev)} prefixes_strict="true">')
                    xml_lines.extend(_strict_prefixes("\t\t\t"))
                    for sid in sound_ids:
                        xml_lines.append(f'\t\t\t<sound id={saxutils.quoteattr(sid)}/>')
                    xml_lines.append("\t\t</random>")
                scoped_key = (redirect.event, redirect.prefixes)
                if scoped_key in seen_redirects:
                    raise ValueError(f"duplicate scoped redirect {scoped_key!r}")
                seen_redirects.add(scoped_key)
                xml_lines.extend([
                    f'\t\t<redirect id={saxutils.quoteattr(ev)} '
                    f'to={saxutils.quoteattr(target)} '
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

        w.writerow([cfg.id_column, "event_ids", "intent_gloss", "take_index", "cut_line",
                    "source_ogg", "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
        seconds = 0.0
        removed_ids = 0
        vanilla_ids = 0
        primary_silent = 0
        for line_id, pk, _also in ids:
            rows_for_id = id_index[line_id]
            primary = rows_for_id[0]
            written = pk not in remove_keys and line_id not in vanilla
            # Only ids that ship (or need their clip measured for a vorbis
            # skip) resolve a take; vanilla/removed ids may assert no clip at
            # all. The id's rows share one clip, so it resolves once, through
            # the primary row's own event pool.
            if written or line_id in vorbis:
                primary_takes = (live.get(primary["event_ids"])
                                 or picks.get(primary["event_ids"]) or [])
                src_pick = _take_for_row(primary, primary_takes)
            else:
                src_pick = {}
            if pk in remove_keys:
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
                blob, start, end, clip_s, frames = clip[_clip_spec(src_pick)]
                skipped = "vorbis id left vanilla"
            else:
                blob, start, end, clip_s, frames = clip[_clip_spec(src_pick)]
                skipped = ""
            if not skipped:
                files[f"{install}{cfg.bank}/{line_id}.stream"] = blob
                seconds += clip_s
            # One manifest line per id x event: each row carries its own
            # event and its take's position in that event's pool; rows in
            # the event-less pool keep their asserted index (no pool to
            # number).
            for row in rows_for_id:
                if written or line_id in vorbis:
                    row_takes = (live.get(row["event_ids"])
                                 or picks.get(row["event_ids"]) or [])
                    row_pick = _take_for_row(row, row_takes)
                    pos = _pool_position(row_takes, row_pick)
                    assigned_take: int | str = (
                        pos if pos is not None else asserted_take(row))
                else:
                    row_pick = {}
                    assigned_take = ""
                cut_label = (
                    "(silence)"
                    if skipped.startswith("silenced:")
                    else (row_pick.get("cut_line", "") if isinstance(assigned_take, int) else "")
                )
                src_ogg = (
                    (row_pick.get("source_ogg") or row_pick.get("source_file", ""))
                    if isinstance(assigned_take, int)
                    else ""
                )
                w.writerow([
                    line_id, _manifest_events(row), ledger.gloss_for(row, sheet),
                    assigned_take, cut_label, src_ogg,
                    f"{start:.3f}", f"{end:.3f}", f"{clip_s:.3f}", frames, len(blob), skipped,
                ])
        files[install + cfg.manifest_name] = manifest.getvalue().encode("utf-8")
        n_primary_total = sum(
            1 for name in files if name.startswith(f"{install}{cfg.bank}/") and name.endswith(".stream")
        )
        n_primary_files = n_primary_total - primary_silent

        extra_stats: list[dict] = []
        extra_seconds = 0.0
        extra_silent = 0
        for eb, eb_rows, eb_vanilla in extra_loaded:
            em = io.StringIO()
            ew = csv.writer(em, lineterminator="\n")
            ew.writerow([cfg.id_column, "event_ids", "intent_gloss", "take_index", "cut_line",
                         "source_ogg", "t_start", "t_end", "clip_s", "frames", "stream_bytes", "skipped"])
            eb_written = 0
            eb_silent = 0
            eb_sec = 0.0
            eb_picks = ledger.pools([r for r in ledger_rows
                                     if r["bank"] == ledger.bank_of(eb.bank)])
            seen_eb_ids: set[str] = set()
            for r in eb_rows:
                eid = r["stream_id"].strip()
                first_row = eid not in seen_eb_ids
                seen_eb_ids.add(eid)
                ev_cell = _manifest_events(r)
                gloss = ledger.gloss_for(r, sheet)
                # The manifest is one line per id x event; the blob and the
                # counters belong to the id, so they land on its first row.
                if eid in eb_vanilla:
                    if first_row and cfg.silence_unvoiced:
                        files[f"{install}{eb.bank}/{eid}.stream"] = silent_blob
                        eb_silent += 1
                    if cfg.silence_unvoiced:
                        ew.writerow([eid, ev_cell, gloss, "", "(silence)", "", "0.000", "0.000",
                                     f"{silent_s:.3f}", cfg.silence_frames, len(silent_blob),
                                     f"silenced: {cfg.vanilla_note}: {eb_vanilla[eid]}"])
                    else:
                        skipped = f"{cfg.vanilla_note}: {eb_vanilla[eid]}"
                        ew.writerow([eid, ev_cell, gloss, "", "", "", "0.000", "0.000", "0.000", 0, 0, skipped])
                    continue
                pos = _pool_position(eb_picks.get(ledger.pool_key(r)) or [], r)
                t_idx = pos if pos is not None else asserted_take(r)
                blob, start, end, clip_s, frames = clip[_clip_spec(r)]
                if first_row:
                    files[f"{install}{eb.bank}/{eid}.stream"] = blob
                    eb_written += 1
                    eb_sec += clip_s
                ew.writerow([eid, ev_cell, gloss, t_idx, r.get("cut_line", ""),
                             r.get("source_file", ""), f"{start:.3f}", f"{end:.3f}",
                             f"{clip_s:.3f}", frames, len(blob), ""])
            files[install + eb.manifest_name] = em.getvalue().encode("utf-8")
            extra_seconds += eb_sec
            extra_silent += eb_silent
            extra_stats.append({
                "bank": eb.bank,
                "streams": eb_written,
                "silent_streams": eb_silent,
                "ids": len(seen_eb_ids),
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
