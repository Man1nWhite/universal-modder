"""The BeardLib `<Sounds>` route: OGG takes plus event redirects, vanilla elsewhere.

Each take ships as a trimmed mono 44.1 kHz Ogg Vorbis clip under `voicelines/`;
`main.xml` declares the `<sound>` entries, `<random>` pools for multi-take
groups, and `<redirect>` entries that point the heister's bark events at them
(only that heister: every redirect carries the mod's `prefix`). Lines the
table does not cover stay vanilla — there are no silent stubs. A Lua
hook ships beside the pack fixing BeardLib 5.2.0's `<Sounds>` lifecycle bugs
with modern SuperBLT.

Everything mod-specific arrives in the config: the ledger, the source
folder of loose take files, the pack text. This module takes no mod
branches.
"""
from __future__ import annotations

import csv
import io
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
import sevenzip_pack  # noqa: E402
from pack_checksum import write_pack_checksum  # noqa: E402

from . import clips, ledger
from .config import BeardlibMod

SAMPLE_RATE = 44100
MIN_GAIN_DB = -9.0
MAX_GAIN_DB = 12.0
GAIN_THRESHOLD_DB = 0.2
FADE_SECONDS = 0.005


def take_dicts(cfg: BeardlibMod) -> list[dict[str, str]]:
    """The BeardLib takes of the table: one dict per (event, clip), named event-keyed (D184).

    The same list `build()` packs and `render_main_xml()` turns into `main.xml`, so a test
    can assert the shipped XML without cutting a byte of audio. Each dict carries
    `kind/take_index/source_file/t_start/t_end/splits/cut_line/clip_text/prefix/
    sound_id/ogg_name/event_ids/intent_gloss`; `event_ids` is the one event the take
    answers and `take_index` its 1-based position in that event's pool.
    """
    sheet = ledger.sheet_events()
    ledger_clips = [r for r in ledger.rows_of(cfg)
                    if ledger.route_of(r) == "beardlib" and r["kind"] in ("slot", "callout")]
    if not ledger_clips:
        raise SystemExit(f"no beardlib rows in {cfg.ledger_csv.name}")
    names = ledger.beardlib_names(ledger_clips)
    takes = []
    seen_specs: set[tuple] = set()
    for clip in ledger_clips:
        ev = (clip.get("event_ids") or "").strip()
        if not clip.get("source_file"):
            raise SystemExit(f"{cfg.ledger_csv.name}: clip {ev!r} take "
                             f"{clip['take_index']!r} names no source")
        if not ev or "|" in ev:
            raise SystemExit(f"{cfg.ledger_csv.name}: a BeardLib take must name exactly one "
                             f"event (one row per event, D184), got {ev!r}")
        spec = (clip["source_file"], clip["t_start"], clip["t_end"])
        if (clip["heister"], ev, spec) in seen_specs:
            continue  # one sound per distinct clip in the event pool
        seen_specs.add((clip["heister"], ev, spec))
        sound_id, ogg_name, pos = names[(clip["heister"], ev, spec)]
        takes.append({
            "kind": clip["kind"],
            "take_index": pos,
            "source_file": clip["source_file"],
            "t_start": clip["t_start"],
            "t_end": clip["t_end"],
            "splits": clip.get("splits", ""),
            "cut_line": clip["cut_line"],
            "clip_text": clip.get("clip_text", ""),
            "prefix": clip["prefix"],
            "sound_id": sound_id,
            "ogg_name": ogg_name,
            "event_ids": ev,
            "intent_gloss": ledger.gloss_for(clip, sheet),
        })
    return takes


def build(cfg: BeardlibMod, *, out: Path | None = None) -> dict:
    """Build the mod's BeardLib pack and write its `.sha256` sidecar; returns stats."""
    determinism.enter(__file__)
    if not cfg.source_dir.is_dir():
        raise SystemExit(f"missing source directory {cfg.source_dir}")
    ff = clips.ffmpeg_bin()
    sheet = ledger.sheet_events()
    takes = take_dicts(cfg)

    files_to_pack: dict[str, bytes] = {}
    manifest_rows: list[list[str]] = [
        [
            "event_ids",
            "intent_gloss",
            "kind",
            "take_index",
            "sound_id",
            "ogg_path",
            "source_mp3",
            "t_start",
            "t_end",
            "duration_s",
            "gain_db",
            "cut_line",
            "prefix",
        ]
    ]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for idx, row in enumerate(takes):
            mp3_name = row["source_file"]
            src = cfg.source_dir / Path(mp3_name).name
            if not src.is_file():
                raise SystemExit(f"source {mp3_name!r} missing from {cfg.source_dir}")
            mp3_path = tmp / f"src_{idx:02d}{Path(mp3_name).suffix or '.mp3'}"
            mp3_path.write_bytes(src.read_bytes())

            t_start = float(row["t_start"])
            t_end = float(row["t_end"])
            pcm_bytes, dur_s, gain_db = clips.trim_normalize_pcm(
                mp3_path, t_start, t_end, ff, rate=SAMPLE_RATE,
                target_dbfs=cfg.target_peak_dbfs, min_gain_db=MIN_GAIN_DB,
                max_gain_db=MAX_GAIN_DB, threshold_db=GAIN_THRESHOLD_DB, fade_s=FADE_SECONDS,
                afilter=getattr(cfg, "afilter", ""))

            ogg_path = tmp / row["ogg_name"]
            ogg_bytes = clips.encode_vorbis_deterministic(pcm_bytes, ogg_path, ff, rate=SAMPLE_RATE)
            rel_ogg = f"voicelines/{row['ogg_name']}"
            files_to_pack[f"{cfg.mod_folder}/{rel_ogg}"] = ogg_bytes

            manifest_rows.append(
                [
                    row["event_ids"],
                    row["intent_gloss"],
                    row["kind"],
                    row["take_index"],
                    row["sound_id"],
                    rel_ogg,
                    mp3_name,
                    f"{t_start:.3f}",
                    f"{t_end:.3f}",
                    f"{dur_s:.3f}",
                    f"{gain_db:+.2f}",
                    row["cut_line"],
                    row["prefix"],
                ]
            )

        silence_events = tuple(sorted(set(cfg.silence_events)))
        silence_sid = ""
        silence_ogg_name = ""
        if silence_events:
            silence_sid = cfg.silence_sound_id or f"{cfg.name}_silence"
            silence_ogg_name = "silence.ogg"
            silence_path = tmp / silence_ogg_name
            silence_bytes = clips.encode_vorbis_deterministic(
                bytes(cfg.silence_frames * 2), silence_path, ff, rate=SAMPLE_RATE,
            )
            rel_silence = f"voicelines/{silence_ogg_name}"
            files_to_pack[f"{cfg.mod_folder}/{rel_silence}"] = silence_bytes
            sil_dur = cfg.silence_frames / SAMPLE_RATE
            sil_gloss = " | ".join(
                dict.fromkeys(sheet[e] for e in silence_events if e in sheet)
            )
            manifest_rows.append(
                [
                    "|".join(silence_events),
                    sil_gloss,
                    "silence",
                    "1",
                    silence_sid,
                    rel_silence,
                    "",
                    "0.000",
                    f"{sil_dur:.3f}",
                    f"{sil_dur:.3f}",
                    "+0.00",
                    "(silence)",
                    cfg.prefix,
                ]
            )

    if silence_events:
        main_xml = cfg.render_main_xml(
            takes,
            silence_sound_id=silence_sid,
            silence_ogg=silence_ogg_name,
            silence_events=silence_events,
        )
    else:
        main_xml = cfg.render_main_xml(takes)
    num_clips = len(takes)
    num_pool_groups = len({r["event_ids"] for r in takes if r["kind"] == "slot"})
    num_groups = len({r["event_ids"] for r in takes})
    num_events = len({ev for r in takes for ev in r["event_ids"].split("|") if ev})
    num_silence_events = len(silence_events)

    csv_buf = io.StringIO()
    csv.writer(csv_buf, lineterminator="\n").writerows(manifest_rows)

    files_to_pack[f"{cfg.mod_folder}/main.xml"] = main_xml.encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/mod.txt"] = cfg.render_mod_txt(
        num_clips, num_groups, num_events).encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/README.txt"] = cfg.render_readme(
        num_clips, num_pool_groups, num_events).encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/{cfg.manifest_name}"] = csv_buf.getvalue().encode("utf-8")
    files_to_pack[f"{cfg.mod_folder}/hooks/beardlib_sound_fix.lua"] = cfg.render_lua().encode("utf-8")

    out_zip = out or cfg.out_zip
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    out_zip.write_bytes(sevenzip_pack.sevenzip_bytes(
        ((arcname, files_to_pack[arcname]) for arcname in sorted(files_to_pack)), stamp=cfg.zip_epoch))

    write_pack_checksum(out_zip, ROOT)
    sil_msg = f" + {num_silence_events} silenced via {silence_ogg_name}" if num_silence_events else ""
    print(
        f"wrote {out_zip} ({out_zip.stat().st_size:,} bytes: {num_clips} OGG clips, "
        f"{num_pool_groups} pool groups + {num_groups - num_pool_groups} callouts, "
        f"{num_events} redirected events{sil_msg} on {cfg.prefix})"
    )
    return {
        "out": out_zip,
        "clips": num_clips,
        "groups": num_groups,
        "pool_groups": num_pool_groups,
        "events": num_events,
        "silence_events": num_silence_events,
        "bytes": out_zip.stat().st_size,
    }
