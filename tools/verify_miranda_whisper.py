#!/usr/bin/env python3
"""
Verify Miranda Lawson VO mod files against hila_stream_takes.csv using Whisper.

This script:
- Decodes Wwise IMA ADPCM .stream files from dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip
- Transcribes them with faster-whisper (offline model from pypi gympulse packages)
- Compares transcription to the expected clip_text/cut_line from voice_lines_vox/miranda_lawson/hila_stream_takes.csv
- Reports mismatches, empty transcriptions, and file integrity.

Usage:
    python tools/verify_miranda_whisper.py [--model-dir /tmp/whisper-base-faster] [--out report.csv]

The model dir is auto-built from pip packages gympulse_whisper_base_part* if missing.
"""
from __future__ import annotations
import csv, re, pathlib, sys, tempfile, zipfile, wave, subprocess, hashlib, argparse, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/pd2-las"))
import wwise_ima

PICKS = ROOT / "voice_lines_vox/miranda_lawson/hila_stream_takes.csv"
CUTS = ROOT / "voice_lines_vox/hila_stream/hila_intent_cuts.csv"
VORBIS = ROOT / "voice_lines_vox/hila_stream/hila_vorbis_ids.csv"
ZIP = ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip"
DEFAULT_MODEL = Path("/tmp/whisper-base-faster")

def load_picks():
    rows = list(csv.DictReader(PICKS.open(newline="", encoding="utf-8")))
    out = {}
    for r in rows:
        slot = r["intent_id"]
        out[slot] = r
    return out

def load_cuts():
    rows = list(csv.DictReader(CUTS.open(newline="", encoding="utf-8")))
    # map hila_id -> slot and cut_line
    id_to_slot = {}
    slot_to_ids = {}
    for r in rows:
        hila_id = r["hila_id"].strip()
        slot = r["slot"].strip()
        id_to_slot[hila_id] = (slot, r)
        slot_to_ids.setdefault(slot, []).append(hila_id)
    return id_to_slot, slot_to_ids

def normalize(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def ensure_model(model_dir: Path) -> Path:
    if (model_dir / "model.bin").is_file():
        return model_dir
    # try to build from pip packages
    import shutil
    part1 = Path("/usr/local/lib/python3.11/dist-packages/gympulse_whisper_base_part1/data/model.bin.part1")
    part2 = Path("/usr/local/lib/python3.11/dist-packages/gympulse_whisper_base_part2/data/model.bin.part2")
    if not part1.is_file() or not part2.is_file():
        # try to find via pip show location alternative python version
        import sysconfig
        for cand in [Path(p) / "gympulse_whisper_base_part1/data/model.bin.part1" for p in sys.path]:
            if cand.is_file():
                part1 = cand
                break
        for cand in [Path(p) / "gympulse_whisper_base_part2/data/model.bin.part2" for p in sys.path]:
            if cand.is_file():
                part2 = cand
                break
    if not part1.is_file():
        raise SystemExit("model missing: pip install gympulse-whisper-base-part1 part2")
    model_dir.mkdir(parents=True, exist_ok=True)
    src_cfg = part1.parent / "config.json"
    src_tok = part1.parent / "tokenizer.json"
    src_vocab = part1.parent / "vocabulary.txt"
    for f in [src_cfg, src_tok, src_vocab]:
        if f.is_file():
            shutil.copy(f, model_dir / f.name)
    with open(model_dir / "model.bin", "wb") as out:
        for p in [part1, part2]:
            with open(p, "rb") as f:
                out.write(f.read())
    print(f"built model at {model_dir} ({(model_dir/'model.bin').stat().st_size} bytes)", file=sys.stderr)
    return model_dir

def decode_stream_to_wav(stream_bytes: bytes, wav_path: Path):
    rate, audio = wwise_ima.decode_file(stream_bytes)
    # audio is (frames, channels) mono
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(audio.shape[1] if audio.ndim==2 else 1)
        w.setsampwidth(2)
        w.setframerate(rate)
        # ensure shape
        if audio.ndim == 1:
            audio = audio[:, None]
        w.writeframes(audio.astype("<i2").tobytes())
    return rate, audio

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    p.add_argument("--out", type=Path, default=Path("build/whisper_verification.csv"))
    p.add_argument("--full", action="store_true", help="transcribe all 699 ids, not just one per slot")
    p.add_argument("--sample", type=int, default=0, help="only test first N slots (0=all)")
    args = p.parse_args()

    model_dir = ensure_model(args.model_dir)
    from faster_whisper import WhisperModel
    print(f"loading whisper model from {model_dir}...", file=sys.stderr)
    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8")

    picks = load_picks()
    id_to_slot, slot_to_ids = load_cuts()

    # Load vorbis ids to know which ids are intentionally missing
    vorbis = set()
    if VORBIS.is_file():
        for r in csv.DictReader(VORBIS.open(encoding="utf-8")):
            vorbis.add(r["hila_id"].strip())

    # Enumerate zip contents
    if not ZIP.is_file():
        raise SystemExit(f"missing {ZIP}")
    with zipfile.ZipFile(ZIP) as z:
        namelist = [n for n in z.namelist() if n.endswith(".stream")]
        # map hila_id -> zip name
        id_to_zip = {}
        for n in namelist:
            stem = Path(n).stem  # id
            id_to_zip[stem] = n
        print(f"zip has {len(namelist)} streams, expected 699 (mod) vs cuts {len(id_to_slot)} rows", file=sys.stderr)

        # Determine which ids are in mod vs cuts
        shipped_ids = set(id_to_zip.keys())
        all_cuts_ids = set(id_to_slot.keys())
        missing_in_mod = sorted(all_cuts_ids - shipped_ids - vorbis)
        # The removed slots account for 159 ids, plus 27 vorbis, so missing should be 159 removed + 27 vorbis
        # Check removed list
        removed_path = ROOT / "voice_lines_vox/hila_stream/removed_slots.csv"
        removed_slots = set()
        if removed_path.is_file():
            for r in csv.DictReader(removed_path.open(encoding="utf-8")):
                if r.get("slot"):
                    removed_slots.add(r["slot"])
        # Count removed ids
        removed_ids = [hid for hid, (slot, _) in id_to_slot.items() if slot in removed_slots]
        print(f"vorbis ids: {len(vorbis)}, removed slots: {len(removed_slots)}, removed ids: {len(removed_ids)}", file=sys.stderr)
        print(f"shipped ids: {len(shipped_ids)}, all cuts ids: {len(all_cuts_ids)}, missing not vorbis/removed: {missing_in_mod[:10]}", file=sys.stderr)

        # Build list of tasks: for each slot that has a pick and is not removed, transcribe one representative
        # For --full, transcribe every shipped id
        tasks = []  # (hila_id, slot, pick_row, zip_name)
        for slot, pick in picks.items():
            if slot in removed_slots:
                continue
            ids = slot_to_ids.get(slot, [])
            shipped_for_slot = [hid for hid in ids if hid in shipped_ids]
            if not shipped_for_slot:
                print(f"WARNING: slot {slot} has pick but no shipped ids!", file=sys.stderr)
                continue
            if args.full:
                for hid in shipped_for_slot:
                    tasks.append((hid, slot, pick, id_to_zip[hid]))
            else:
                # one per slot, pick first
                hid = shipped_for_slot[0]
                tasks.append((hid, slot, pick, id_to_zip[hid]))
        if args.sample:
            tasks = tasks[:args.sample]
        print(f"will transcribe {len(tasks)} files ({'one per slot' if not args.full else 'all ids'})", file=sys.stderr)

        results = []
        with tempfile.TemporaryDirectory(prefix="miranda_verify_") as tmpdir:
            tmpdir = Path(tmpdir)
            for idx, (hila_id, slot, pick, zip_name) in enumerate(tasks):
                stream_bytes = z.read(zip_name)
                # decode and check header validity
                try:
                    channels, rate, data = wwise_ima.read(stream_bytes)
                except Exception as e:
                    print(f"FAIL {hila_id} {slot}: wwise read error {e}", file=sys.stderr)
                    continue
                # decode to wav
                wav_path = tmpdir / f"{hila_id}_{slot}.wav"
                rate, audio = decode_stream_to_wav(stream_bytes, wav_path)
                duration = audio.shape[0] / rate if len(audio) else 0
                peak = int(np.abs(audio).max()) if len(audio) else 0
                # Whisper transcribe
                # Use language en, beam_size 5, no VAD filter disabled for short clips
                # For very short clips (<0.4s) whisper may output nothing; we keep as is
                segments, info = model.transcribe(str(wav_path), language="en", beam_size=2, vad_filter=False, without_timestamps=True, condition_on_previous_text=False, temperature=0.0)
                whisper_text = " ".join(s.text.strip() for s in segments).strip()
                # Normalize comparison
                expected_cut = pick.get("cut_line", "").strip()
                expected_clip = pick.get("clip_text", "").strip()
                is_tts = expected_clip.startswith("(Mira TTS")
                # For TTS, clip_text is placeholder, compare to cut_line; for OGG, compare to clip_text
                compare_text = expected_cut if is_tts else expected_clip
                norm_whisper = normalize(whisper_text)
                norm_compare = normalize(compare_text)
                norm_cut = normalize(expected_cut)
                norm_clip = normalize(expected_clip)
                # Scoring: exact match vs normalized match
                exact = 1 if norm_whisper == norm_compare else 0
                cut_exact = 1 if norm_whisper == norm_cut else 0
                clip_exact = 1 if norm_whisper == norm_clip else 0
                # Token overlap against chosen compare_text
                def toks(s): return set(s.split()) if s else set()
                compare_tokens = toks(norm_compare)
                whisper_tokens = toks(norm_whisper)
                overlap = len(compare_tokens & whisper_tokens) / max(1, len(compare_tokens)) if compare_tokens else (1 if not whisper_tokens else 0)
                # Also compute overlap vs both for diagnostics
                clip_tokens = toks(norm_clip)
                cut_tokens = toks(norm_cut)
                overlap_clip = len(clip_tokens & whisper_tokens) / max(1, len(clip_tokens)) if clip_tokens else 0
                overlap_cut = len(cut_tokens & whisper_tokens) / max(1, len(cut_tokens)) if cut_tokens else 0
                # Status heuristic - short clips (<0.35s) often give EMPTY with whisper, not necessarily mod failure
                is_short = duration < 0.35
                if not whisper_text:
                    status = "EMPTY_SHORT" if is_short else "EMPTY"
                elif exact or cut_exact or clip_exact:
                    status = "PASS"
                elif overlap >= 0.66:
                    status = "PASS_PARTIAL"
                elif overlap >= 0.33:
                    status = "REVIEW"
                elif len(norm_whisper) < 2:
                    status = "EMPTY_SHORT"
                else:
                    status = "MISMATCH"

                results.append({
                    "hila_id": hila_id,
                    "slot": slot,
                    "zip_name": zip_name,
                    "hila_speech": id_to_slot[hila_id][1].get("hila_speech",""),
                    "expected_cut_line": expected_cut,
                    "expected_clip_text": expected_clip,
                    "source_mp3": pick.get("source_mp3",""),
                    "t_start": pick.get("t_start",""),
                    "t_end": pick.get("t_end",""),
                    "splits": pick.get("splits",""),
                    "verification_csv": pick.get("verification",""),
                    "duration_s": f"{duration:.3f}",
                    "peak": peak,
                    "size_bytes": len(stream_bytes),
                    "whisper_transcript": whisper_text,
                    "whisper_language": info.language,
                    "whisper_lang_prob": f"{info.language_probability:.2f}",
                    "norm_whisper": norm_whisper,
                    "norm_clip": norm_clip,
                    "norm_cut": norm_cut,
                    "norm_compare": norm_compare,
                    "is_tts": is_tts,
                    "compare_text": compare_text,
                    "exact": exact,
                    "overlap": f"{overlap:.2f}",
                    "overlap_clip": f"{overlap_clip:.2f}",
                    "overlap_cut": f"{overlap_cut:.2f}",
                    "status": status,
                })
                print(f"[{idx+1}/{len(tasks)}] {slot} ({hila_id}) dur={duration:.3f}s peak={peak} whisper={whisper_text!r} expected={expected_clip!r} -> {status}", file=sys.stderr)

    # Write CSV report
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["hila_id","slot","hila_speech","expected_cut_line","expected_clip_text","is_tts","compare_text","source_mp3","t_start","t_end","splits","verification_csv","duration_s","peak","size_bytes","whisper_transcript","whisper_language","whisper_lang_prob","norm_whisper","norm_clip","norm_cut","norm_compare","exact","overlap","overlap_clip","overlap_cut","status","zip_name"]
    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in results:
            w.writerow(r)
    print(f"wrote {args.out} with {len(results)} rows", file=sys.stderr)

    # Summary
    from collections import Counter
    cnt = Counter(r["status"] for r in results)
    print("\n=== SUMMARY ===", file=sys.stderr)
    for k, v in cnt.items():
        print(f" {k}: {v}", file=sys.stderr)
    # Also check for critical failures: MISMATCH with high confidence
    mism = [r for r in results if r["status"] in ("MISMATCH","EMPTY")]
    if mism:
        print("\nMISMATCH/EMPTY details:", file=sys.stderr)
        for r in mism:
            print(f" {r['slot']} id={r['hila_id']} whisper={r['whisper_transcript']!r} expected={r['expected_clip_text']!r} norm_whisper={r['norm_whisper']!r}", file=sys.stderr)
    return 0

if __name__ == "__main__":
    sys.exit(main())
