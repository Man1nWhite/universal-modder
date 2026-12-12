"""The BeardLib `<Sounds>` route: OGG takes plus event redirects, vanilla elsewhere.

Each take ships as a trimmed mono 44.1 kHz Ogg Vorbis clip under `voicelines/`;
`main.xml` declares the `<sound>` entries, `<random>` pools for multi-take
slots, and `<redirect>` entries that point the heister's bark events at them
(only that heister: every redirect carries the mod's `prefix`). Lines the
takes table does not cover stay vanilla — there are no silent stubs. A Lua
hook ships beside the pack fixing BeardLib 5.2.0's `<Sounds>` lifecycle bugs
with modern SuperBLT (see the mod's renderer for the four bugs).

Everything mod-specific arrives in the config: the takes table, the source
archive and its filename encoding, the pack text. This module takes no mod
branches.
"""
from __future__ import annotations

import csv
import io
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
from pack_checksum import write_pack_checksum  # noqa: E402

from . import clips, ledger
from .config import BeardlibMod

SAMPLE_RATE = 44100
MIN_GAIN_DB = -9.0
MAX_GAIN_DB = 12.0
GAIN_THRESHOLD_DB = 0.2
FADE_SECONDS = 0.005


def build(cfg: BeardlibMod, *, out: Path | None = None) -> dict:
    """Build the mod's BeardLib pack and write its `.sha256` sidecar; returns stats."""
    determinism.enter(__file__)
    archives = [cfg.source_zip, *getattr(cfg, 'extra_source_archives', ())]
    for arc in archives:
        if not arc.is_file():
            raise SystemExit(f"missing source archive {arc}")
    ff = clips.ffmpeg_bin()
    # The ledger is the build input, and since D151 it carries the clip metadata too: its
    # `beardlib` rows are one per clip and name the Ogg, the sound/group ids, the prefix, the
    # events to redirect AND the source/trim/splits a build needs. Nothing else is consulted.
    ledger_clips = [r for r in ledger.read_ledger(cfg.ledger_csv)
                    if ledger.route_of(r) == "beardlib" and r["kind"] in ("slot", "callout")]
    if not ledger_clips:
        raise SystemExit(f"no beardlib rows in {cfg.ledger_csv.name}")
    takes = []
    for clip in ledger_clips:
        if not (clip.get("mp3") or clip.get("source_file")):
            raise SystemExit(f"{cfg.ledger_csv.name}: clip {clip['sound_id']!r} names no source")
        takes.append({
            "slot": clip["category"],
            "kind": clip["kind"],
            "take_index": clip["take_index"],
            "source_file": clip["mp3"] or clip["source_file"],
            "t_start": clip["t_start"],
            "t_end": clip["t_end"],
            "splits": clip.get("splits", ""),
            "cut_line": clip["cut_line"],
            "clip_text": clip.get("clip_text", ""),
            "note": clip.get("takes_note", ""),
            "prefix": clip["prefix"],
            "sound_id": clip["sound_id"],
            "group_id": clip["group_id"],
            "ogg_name": clip["ogg_name"],
            "event_ids": "|".join(e for e in clip["event_ids"].split("|") if e),
        })

    files_to_pack: dict[str, bytes] = {}
    manifest_rows: list[list[str]] = [
        [
            "intent_id",
            "kind",
            "take_index",
            "sound_id",
            "group_id",
            "ogg_path",
            "source_mp3",
            "t_start",
            "t_end",
            "duration_s",
            "gain_db",
            "cut_line",
            "event_ids",
            "prefix",
        ]
    ]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # Resolve source files from all archives by basename (later archives win).
        source_blobs: dict[str, bytes] = {}
        for arc in archives:
            suf = arc.suffix.lower()
            if suf == '.zip':
                with zipfile.ZipFile(arc, "r", metadata_encoding=cfg.zip_encoding) as z:
                    for name in z.namelist():
                        if name.endswith('/'):
                            continue
                        source_blobs[Path(name).name] = z.read(name)
            elif suf == '.7z':
                py7zr = clips.import_py7zr()
                with py7zr.SevenZipFile(arc, 'r') as z7:
                    names = [e.filename for e in z7.list() if not e.is_directory]
                    with tempfile.TemporaryDirectory() as td2:
                        z7.extract(targets=names, path=td2)
                        for name in names:
                            p = Path(td2) / name
                            if p.is_file():
                                source_blobs[Path(name).name] = p.read_bytes()
            else:
                raise SystemExit(f"unsupported source archive format: {arc}")

        for idx, row in enumerate(takes):
            mp3_name = row["source_file"]
            if mp3_name not in source_blobs:
                raise SystemExit(f"source {mp3_name!r} missing from {', '.join(str(a) for a in archives)}")
            mp3_path = tmp / f"src_{idx:02d}{Path(mp3_name).suffix or '.mp3'}"
            mp3_path.write_bytes(source_blobs[mp3_name])

            t_start = float(row["t_start"])
            t_end = float(row["t_end"])
            pcm_bytes, dur_s, gain_db = clips.trim_normalize_pcm(
                mp3_path, t_start, t_end, ff, rate=SAMPLE_RATE,
                target_dbfs=cfg.target_peak_dbfs, min_gain_db=MIN_GAIN_DB,
                max_gain_db=MAX_GAIN_DB, threshold_db=GAIN_THRESHOLD_DB, fade_s=FADE_SECONDS,
                afilter=getattr(cfg, 'afilter', ''))

            ogg_path = tmp / row["ogg_name"]
            ogg_bytes = clips.encode_vorbis_deterministic(pcm_bytes, ogg_path, ff, rate=SAMPLE_RATE)
            rel_ogg = f"voicelines/{row['ogg_name']}"
            files_to_pack[f"{cfg.mod_folder}/{rel_ogg}"] = ogg_bytes

            manifest_rows.append(
                [
                    row["slot"],
                    row["kind"],
                    row["take_index"],
                    row["sound_id"],
                    row["group_id"],
                    rel_ogg,
                    mp3_name,
                    f"{t_start:.3f}",
                    f"{t_end:.3f}",
                    f"{dur_s:.3f}",
                    f"{gain_db:+.2f}",
                    row["cut_line"],
                    row["event_ids"],
                    row["prefix"],
                ]
            )

    main_xml = cfg.render_main_xml(takes)
    num_clips = len(takes)
    num_slots = len({r["slot"] for r in takes if r["kind"] == "slot"})
    num_intents = len({r["slot"] for r in takes})
    num_events = len({ev for r in takes for ev in r["event_ids"].split("|") if ev})

    csv_buf = io.StringIO()
    csv.writer(csv_buf, lineterminator="\n").writerows(manifest_rows)

    files_to_pack[f"{cfg.mod_folder}/main.xml"] = main_xml.encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/mod.txt"] = cfg.render_mod_txt(
        num_clips, num_intents, num_events).encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/README.txt"] = cfg.render_readme(
        num_clips, num_slots, num_events).encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/{cfg.manifest_name}"] = csv_buf.getvalue().encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/hooks/beardlib_sound_fix.lua"] = cfg.render_lua().encode("utf-8")

    out_zip = out or cfg.out_zip
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname in sorted(files_to_pack):
            info = zipfile.ZipInfo(arcname, date_time=cfg.zip_epoch)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, files_to_pack[arcname])

    write_pack_checksum(out_zip, ROOT)
    print(
        f"wrote {out_zip} ({out_zip.stat().st_size:,} bytes: {num_clips} OGG clips, "
        f"{num_slots} slots + {num_intents - num_slots} callouts, "
        f"{num_events} redirected events on {cfg.prefix})"
    )
    return {
        "out": out_zip,
        "clips": num_clips,
        "slots": num_slots,
        "intents": num_intents,
        "events": num_events,
        "bytes": out_zip.stat().st_size,
    }
