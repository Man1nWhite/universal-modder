#!/usr/bin/env python3
"""Import the restarted Russian Geralt VO archive into the BeardLib takes table.

The numbered, descriptive takes in the archive are assigned to the closest
existing PAYDAY 2 bark intent; the event-tagged takes use their named intent.
Multiple takes for an intent are retained as a BeardLib <random> pool. This is
an editorial routing pass, not a transcript: rows remain UNVERIFIED until ASR
or listening verifies their words.

    python tools/import_geralt_v2.py [--no-measure]
"""
from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "references/voice/Geralt-Over-Rust VO v2.zip"
OUTPUT = ROOT / "voice_lines_vox/packs/rust_geralt/takes.csv"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
from vo import clips, takes  # noqa: E402

# First 93 entries are author-named command / mission takes, not native bark
# slot files. Route them by their filename intent to existing, plausible PAYDAY
# events. Multiple lines for one event become randomized takes rather than being
# dropped. Index is the stable archive order (the source ZIP is an input).
NARRATIVE_SLOT = {
    1: "mark.camera", 2: "mark.camera", 3: "mark.guard", 4: "mark.camera",
    5: "mark.guard", 6: "mark.guard", 7: "civ.killthreat", 8: "tech.drilling",
    9: "inspire.get_up", 10: "cop.hands", 11: "caution.watch", 12: "move.hold",
    13: "mark.generic", 14: "civ.dontmove", 15: "move.go", 16: "move.right",
    17: "move.right", 18: "move.left", 19: "move.left", 20: "move.up",
    21: "move.up", 22: "move.go", 23: "move.up", 24: "move.up",
    25: "revive.critical", 26: "spot.generic", 27: "hurt.medic", 28: "drop.fak",
    29: "spot.place", 30: "cop.cuffs", 31: "tech.comp", 32: "tech.comp",
    33: "tech.comp", 34: "tech.comp", 35: "tech.fix", 36: "tech.drilling",
    37: "tech.drilling", 38: "curse.shit", 39: "spot.place", 40: "spot.place",
    41: "spot.place", 42: "spot.place", 43: "spot.place", 44: "spot.place",
    45: "win.generic", 46: "win.generic", 47: "assault.incoming",
    48: "assault.incoming", 49: "assault.incoming", 50: "tech.generic",
    51: "tech.fix", 52: "move.in", 53: "call_teammate.hey_you",
    54: "tech.drilling", 55: "tech.fix", 56: "tech.drilling",
    57: "tech.fix", 58: "tech.fix", 59: "loot.secured", 60: "spot.place",
    61: "loot.secured", 62: "loot.secured", 63: "loot.secured",
    64: "move.coming", 65: "tech.fix", 66: "tech.fix", 67: "move.go",
    68: "move.go", 69: "move.go", 70: "win.generic", 71: "curse.shit",
    72: "tech.drilling", 73: "loot.secured", 74: "move.coming",
    75: "inspire.run", 76: "loot.secured", 77: "spot.place", 78: "spot.place",
    79: "spot.place", 80: "curse.shit", 81: "move.hold", 82: "assault.ready",
    83: "assault.ready", 84: "tech.drilling", 85: "loot.secured", 86: "move.in",
    87: "tech.drilling", 88: "win.generic", 89: "spot.place", 90: "cop.drop",
    91: "inspire.run", 92: "inspire.run", 93: "assault.incoming",
}

SPECIAL = {
    # Calls use Rust's actual playerstandard/attention event ids. The generic
    # filename explicitly excludes the two named characters in this archive.
    "call_teammate.hey_you": ("call_teammate.hey_you", "whistling_attention|f41_any", "slot"),
    "Hila": ("call_teammate.hila", "f21ab_sin", "callout"),
    "Hoxton": ("call_teammate.hoxton", "f21d_sin", "callout"),
    # These two source labels are mission-specific, but this BeardLib route can
    # only replace posted bark events. Keep them playable in a broad matching
    # mission-intent event pool rather than silently omitting either recording.
    "mission.murkies": ("assault.incoming", None, "slot"),
    "mission.oneoff_why": ("curse.shit", None, "slot"),
}


def run_ffmpeg_probe(path: Path, ff: str) -> tuple[float, float, float]:
    """Return (trimmed start, end, full duration) using a conservative silence gate."""
    proc = subprocess.run(
        [ff, "-hide_banner", "-i", str(path), "-af", "silencedetect=noise=-48dB:d=0.05",
         "-f", "null", "-"], capture_output=True, text=True,
    )
    text = proc.stderr
    duration_match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
    if not duration_match:
        raise RuntimeError(f"could not read duration for {path.name}: {text[-500:]}")
    h, m, s = duration_match.groups()
    duration = int(h) * 3600 + int(m) * 60 + float(s)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", text)]
    start = ends[0] if starts and starts[0] < 0.02 and ends else 0.0
    end = starts[-1] if starts and starts[-1] > start else duration
    # Include a tiny amount around onsets to avoid clipping fricatives/plosives.
    start = max(0.0, start - 0.025)
    end = min(duration, end + 0.025)
    if end - start < 0.10:
        start, end = 0.0, duration
    return start, end, duration


def clean_label(name: str) -> str:
    stem = Path(name).stem
    if stem.startswith("Геральт-"):
        stem = stem[len("Геральт-"):]
    stem = re.sub(r"\d{4}-\d\d-\d\d-\d\d-\d\d-\[.*?\]-", " — ", stem)
    stem = stem.replace("-", " ").replace("_", " ")
    return stem.strip()


def safe_id(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return value or "take"


def build() -> int:
    if not SOURCE.is_file():
        raise SystemExit(f"missing source archive: {SOURCE}")
    events = takes.load_slot_events()
    # The descriptive rows map only to intents present in the established shared
    # contract. Extra mission clips use one of those same routed intents.
    with (ROOT / "voice_lines_vox/shared/slots.csv").open(encoding="utf-8", newline="") as f:
        metadata = {r["slot"]: r for r in csv.DictReader(f)}

    ff = clips.ffmpeg_bin()
    with zipfile.ZipFile(SOURCE, metadata_encoding="cp866") as archive, tempfile.TemporaryDirectory() as td:
        names = [n for n in archive.namelist() if n.lower().endswith(".mp3")]
        named_rows: list[dict[str, str]] = []
        by_slot: dict[str, int] = defaultdict(int)
        for number, source_name in enumerate(names, 1):
            basename = Path(source_name).name
            if number <= 93:
                slot = NARRATIVE_SLOT[number]
                kind = "slot"
                event_ids = "|".join(events[slot])
            else:
                source_tag = basename
                if source_tag.startswith("Геральт-"):
                    source_tag = source_tag[len("Геральт-"):]
                source_tag = re.sub(r" \(\d+\)(?=\.mp3$)", "", source_tag, flags=re.I)
                source_tag = re.sub(r"\.mp3$", "", source_tag, flags=re.I)
                special_key = next((k for k in SPECIAL if source_tag == k or source_tag.startswith(k + " ")), None)
                if special_key:
                    slot, fixed_events, kind = SPECIAL[special_key]
                    event_ids = fixed_events if fixed_events is not None else "|".join(events[slot])
                else:
                    slot = source_tag
                    kind = "slot"
                    if slot not in events or slot not in metadata:
                        raise ValueError(f"archive event take has no known PAYDAY event mapping: {basename}")
                    event_ids = "|".join(events[slot])

            callout_lines = {
                "call_teammate.hila": "Call Hila.",
                "call_teammate.hoxton": "Call Hoxton.",
            }
            if slot not in metadata and slot not in callout_lines:
                raise ValueError(f"unmapped target slot {slot!r} for {basename}")
            by_slot[slot] += 1
            take_index = by_slot[slot]
            item = archive.read(source_name)
            path = Path(td) / f"{number:03}.mp3"
            path.write_bytes(item)
            start, end, _duration = run_ffmpeg_probe(path, ff)

            intent = safe_id(slot.replace(".", "_"))
            sound = f"geralt_{intent}_{take_index:03}"
            label = clean_label(basename)
            if number <= 93:
                # Filename text is a helpful take label, not a verified transcript.
                clip_text = label.split(" — ", 1)[-1]
                note = f"New v2 archive take {number:03}; filename-derived label only; ASR/listening verification pending."
            else:
                clip_text = f"не расшифровано: {slot} · дубль {take_index}"
                note = f"New v2 archive event take; Russian audio retained; ASR/listening verification pending. Source: {basename}"
            row = {
                "slot": slot,
                "kind": kind,
                "take_index": str(take_index),
                "source_file": basename,
                "t_start": f"{start:.3f}",
                "t_end": f"{end:.3f}",
                "splits": "",
                "cut_line": metadata[slot]["cut_line"] if slot in metadata else callout_lines[slot],
                "clip_text": clip_text,
                "note": note,
                "n_ids": "1",
                "example_id": sound + ".ogg",
                "duration_s": f"{max(0.1, end - start):.3f}",
                "whisper_transcript": "",
                "avg_logprob": "",
                "no_speech_prob": "",
                "verdict": "UNVERIFIED",
                "whisper_note": "ASR transcripts and listening checks are not claimed; filename is only a routing hint.",
                "prefix": "rb16",
                "sound_id": sound,
                "group_id": f"geralt_{intent}",
                "ogg_name": sound + ".ogg",
                "event_ids": event_ids,
            }
            named_rows.append(row)

    if len(names) != 187:
        raise ValueError(f"expected all 187 source MP3s; found {len(names)}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=takes.BEARDLIB_SCHEMA, lineterminator="\n")
        writer.writeheader()
        writer.writerows(named_rows)
    print(f"wrote {OUTPUT.relative_to(ROOT)}: {len(named_rows)} takes, "
          f"{len(by_slot)} playback intents, all source MP3s accounted for")
    return len(named_rows)


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
