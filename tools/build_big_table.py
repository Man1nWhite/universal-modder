#!/usr/bin/env python3
"""Build the per-heister ledgers, one file per kept heister.

    python tools/build_big_table.py            # rebuild the five ledger files
    python tools/build_big_table.py --check    # exit 1 if any tracked file is out of date

One row per (heister x stream ID) across the five kept heisters (Clover, Hoxton, Hila, Rust,
Sydney), keyed to the **reference archives** — the actual source audio under `references/voice/`:

* **Hila** — 887 ids from `shared/cuts.csv` (char_hila). The assigned take per id comes from the
  Miranda pack manifest (`hila_stream_map.csv` inside the tracked zip) and the take details from
  `packs/hila_miranda/takes.csv`.
* **Rust** — 1,085 ids from `packs/rust_geralt/char_rust_ids.csv` (char_rust). The shared-slot takes
  come from `packs/rust_geralt/takes.csv`.
* **Sydney** — 1,078 ids (community CSV + Rich's .docx table; the two are resolved with the
  documented errata). No pack ships for Sydney: the take columns stay blank.
* **Hoxton / Clover** — 472 + 306 archive WAVs. The community line is the community mission-sheet
  label where one matches; the machine draft is the Whisper transcript.

Mission routing (`packs/hila_miranda/mission_cuts.csv`, `mission_takes.csv`, the robbers_mission_gen
banks) is deliberately **not** in this table.

Every machine transcript in `shared/transcripts.csv` was produced locally with Whisper small
(`faster-whisper`, CTranslate2 int8). The community sheets are community-sourced: wrong, stale and
duplicated rows exist; the big table reports what the source says, not what the audio proves.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "pd2-las"))

from vo import hila as hila_vo  # noqa: E402

V = ROOT / "voice_lines_vox"
SHARED = V / "shared"
SHEETS = SHARED / "sheets"
TRANSCRIPTS = SHARED / "transcripts.csv"
INVENTORY = SHARED / "reference_audio_inventory.csv"
SLOTS = SHARED / "slots.csv"
CUTS = SHARED / "cuts.csv"
GERALT_TAKES = V / "packs" / "rust_geralt" / "takes.csv"
GERALT_IDS = V / "packs" / "rust_geralt" / "char_rust_ids.csv"
MIRANDA_TAKES = V / "packs" / "hila_miranda" / "takes.csv"
MIRANDA_ZIP = ROOT / "dist" / "Miranda" / "Miranda_Lawson_VO_over_Hila_Stream.zip"
MIRANDA_MANIFEST = "Miranda Lawson VO over Hila Stream/hila_stream_map.csv"
SYDNEY_DOCX = ROOT / "references" / "sheets" / "Syndey Voicelines.docx"

RUST_ARCHIVE = "Rust-20261204T164847Z-1-001.7z"
HILA_ARCHIVE = "Hila-20261204T164856Z-1-001.7z"
SYDNEY_ARCHIVE = "sydney-20261204T164843Z-1-001.7z"

HOXTON_CLOVER_EAR_VERIFIED = {("Hoxton", "52105353"), ("Hoxton", "58117371")}
HOXTON_CLOVER_SHEET_SUMMARIES = {("Clover", "87311280")}

#: the .docx's char_sydney table mislabels one id; the CSV matches the primary audio
SYDNEY_DOCX_ERRATA = {
    "74746923": "docx mislabeled with 75103998 (\"Crikey, get a move on, then!\"); CSV matches primary audio",
}

FIELDS = ["heister", "stream_id", "category", "intent", "community_line", "whisper_line",
          "pack_line", "bank", "state", "mp3", "take_index", "t_start", "t_end", "verdict", "notes"]

#: one ledger file per kept heister (the combined big_table.csv is retired)
HEISTER_FILES = {
    "Clover": "big_table_clover.csv",
    "Hila": "big_table_hila.csv",
    "Hoxton": "big_table_hoxton.csv",
    "Rust": "big_table_rust.csv",
    "Sydney": "big_table_sydney.csv",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def transcripts_by_id() -> dict[tuple[str, str, str], dict[str, str]]:
    out: dict[tuple[str, str, str], dict[str, str]] = {}
    for r in read_csv(TRANSCRIPTS):
        if r.get("id"):
            out[(r["source_archive"], r["bank"], r["id"])] = r
    return out


def sydney_documents() -> tuple[dict[str, tuple[str, str]], set[str]]:
    from docx import Document
    syd_docx: dict[str, tuple[str, str]] = {}
    d = Document(SYDNEY_DOCX)
    for i, table in enumerate(d.tables):
        if i != 0:
            continue  # the second table is Sydney-voiced mission chatter; not part of the id bank
        for row in table.rows:
            cells = [re.sub(r"\s+", " ", c.text).strip() for c in row.cells]
            if cells and cells[0].isdigit():
                syd_docx[cells[0]] = (cells[1] if len(cells) > 1 else "",
                                      cells[2] if len(cells) > 2 else "")
    # The retired PDF was only a print of these two DOCX tables; no separate PDF parse is required.
    return syd_docx, set(syd_docx)


def load_hila_manifest() -> dict[str, dict[str, str]]:
    """Per-id assigned take for the Hila pack, from its in-pack build manifest."""
    with zipfile.ZipFile(MIRANDA_ZIP) as zf:
        text = zf.read(MIRANDA_MANIFEST).decode("utf-8")
    return {r["hila_id"]: r for r in csv.DictReader(io.StringIO(text))}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if any tracked per-heister ledger is out of date")
    args = ap.parse_args()

    inv = {(r["character"], r["id"]): r for r in read_csv(INVENTORY)}
    cuts = {r["id"]: r for r in read_csv(CUTS)}
    slots = {r["slot"]: r for r in read_csv(SLOTS)}
    tok = transcripts_by_id()
    community_hoxton_clover = {
        r["id"]: r["what"] for r in read_csv(SHEETS / "robbers_mission_gen.csv")
        if r["who"] in ("Hoxton", "Clover")
    }
    geralt_takes_by_slot: dict[str, list[dict[str, str]]] = {}
    for r in read_csv(GERALT_TAKES):
        geralt_takes_by_slot.setdefault(r["slot"], []).append(r)
    miranda_takes_by_slot: dict[str, list[dict[str, str]]] = {}
    for r in read_csv(MIRANDA_TAKES):
        miranda_takes_by_slot.setdefault(r["slot"], []).append(r)
    miranda_manifest = load_hila_manifest()
    char_rust_ids = read_csv(GERALT_IDS)
    community_sydney = {r["id"]: r for r in read_csv(SHEETS / "char_sydney.csv")}
    syd_docx, _ = sydney_documents()
    vanilla = hila_vo.load_vanilla_ids()

    rows: list[dict[str, str]] = []

    # --- Hila (regular_vox bank, char_hila archive) --------------------------
    for id_, cut in cuts.items():
        slot = cut.get("slot", "")
        manifest = miranda_manifest.get(id_, {})
        assigned_idx = manifest.get("take_index", "")
        skipped = (manifest.get("skipped") or "").strip()
        takes = miranda_takes_by_slot.get(slot, [])
        assigned = next((t for t in takes if t.get("take_index") == assigned_idx), None)
        vorbis = (cut.get("vorbis") or "").strip().lower() in ("true", "yes", "1")
        notes: list[str] = []
        if skipped == "":
            state = "shipped (.stream)"
        elif skipped.startswith("left vanilla"):
            state = "left vanilla (unwritten)"
            notes.append(vanilla.get(id_, ""))
        elif skipped.startswith("removed"):
            state = "removed (unwritten)"
            notes.append(slots[slot].get("removed_reason", ""))
        elif skipped == "vorbis id left vanilla":
            state = "fallback (Vorbis hybrid; no ADPCM .stream)"
        else:
            state = f"skipped ({skipped})"
        if not (slots.get(slot) or {}).get("event_ids", "").strip():
            notes.append((slots[slot].get("event_note", "") or "event-less slot").rstrip("."))
        if cut.get("sheet_id"):
            correction = cut["sheet_id"].strip()
            ev = (cut.get("correction_evidence") or "").strip()
            notes.append(f"sheet id {correction}" + (f": {ev.rstrip('.')}" if ev else ""))
        if vorbis:
            vorbis_note = (cut.get("vorbis_note") or "").strip()
            if vorbis_note:
                notes.append(vorbis_note.rstrip("."))
        rows.append({
            "heister": "Hila",
            "stream_id": id_,
            "category": slot,
            "intent": cut.get("intent", ""),
            "community_line": cut.get("hila_speech", ""),
            "whisper_line": (tok.get((HILA_ARCHIVE, "char_hila", id_)) or {}).get("transcript", ""),
            "pack_line": (assigned or {}).get("clip_text", ""),
            "bank": "regular_vox",
            "state": state,
            "mp3": manifest.get("source_ogg", ""),
            "take_index": assigned_idx,
            "t_start": manifest.get("t_start", ""),
            "t_end": manifest.get("t_end", ""),
            "verdict": (assigned or {}).get("verdict", ""),
            "notes": "; ".join(n for n in notes if n),
        })

    # --- Rust (char_rust bank, Geralt BeardLib pack) --------------------------
    for entry in char_rust_ids:
        id_, slot = entry["id"], entry["slot"]
        sem = slots.get(slot, {})
        takes = geralt_takes_by_slot.get(slot, [])
        event = (sem.get("event_ids") or "").strip()
        notes: list[str] = []
        if event:
            state = "shipped (BeardLib)"
        else:
            state = "event-less (unshipped)"
            notes.append((sem.get("event_note", "") or "no event").rstrip("."))
        rows.append({
            "heister": "Rust",
            "stream_id": id_,
            "category": slot,
            "intent": "",
            "community_line": "",
            "whisper_line": (tok.get((RUST_ARCHIVE, "char_rust", id_)) or {}).get("transcript", ""),
            "pack_line": sem.get("clip_text", ""),
            "bank": "char_rust",
            "state": state,
            "mp3": "; ".join(t["source_file"] for t in takes),
            "take_index": "; ".join(t["take_index"] for t in takes),
            "t_start": "; ".join(t["t_start"] for t in takes),
            "t_end": "; ".join(t["t_end"] for t in takes),
            "verdict": "; ".join(t["verdict"] for t in takes),
            "notes": "; ".join(notes),
        })

    # --- Sydney (char_sydney bank; no pack) -----------------------------------
    ids = set(community_sydney) | set(syd_docx) | {
        r["id"] for r in inv.values()
        if r["character"] == "Sydney" and r["archive_folder"] == "char_sydney"
    }
    for id_ in sorted(ids, key=int):
        csv_r = community_sydney.get(id_)
        doc_r = syd_docx.get(id_)
        if id_ in SYDNEY_DOCX_ERRATA and csv_r:
            what = csv_r["what"]
            category = csv_r["note"] or (doc_r[1] if doc_r else "")
        else:
            what = (doc_r[0] if doc_r else "") or (csv_r["what"] if csv_r else "")
            category = (doc_r[1] if doc_r else "") or (csv_r["note"] if csv_r else "")
        t_syd = tok.get((SYDNEY_ARCHIVE, "char_sydney", id_))
        notes = []
        if csv_r:
            if csv_r["note"]:
                notes.append(csv_r["note"])
            if csv_r.get("needs_review") in ("true", "yes"):
                notes.append("needs_review")
        if id_ in SYDNEY_DOCX_ERRATA:
            notes.append(SYDNEY_DOCX_ERRATA[id_])
        if id_ not in syd_docx:
            notes.append("not in the .docx")
        rows.append({
            "heister": "Sydney",
            "stream_id": id_,
            "category": category,
            "intent": "",
            "community_line": what,
            "whisper_line": (t_syd or {}).get("transcript", ""),
            "pack_line": "",
            "bank": "char_sydney",
            "state": "reference bank (no pack)",
            "mp3": "",
            "take_index": "",
            "t_start": "",
            "t_end": "",
            "verdict": "",
            "notes": "; ".join(notes),
        })

    # --- Hoxton / Clover (reference archives; no pack) --------------------------
    for (character, id_), inv_row in sorted(inv.items(), key=lambda kv: (kv[0][0], int(kv[0][1]))):
        if character not in ("Hoxton", "Clover"):
            continue
        audio = tok.get((inv_row["archive"], inv_row["archive_folder"], id_))
        label = community_hoxton_clover.get(id_, "")
        ear_verified = (character, id_) in HOXTON_CLOVER_EAR_VERIFIED
        sheet_summary = (character, id_) in HOXTON_CLOVER_SHEET_SUMMARIES
        notes = []
        if ear_verified:
            notes.append("ear-verified (owner, 2026-12-05)")
        elif sheet_summary:
            notes.append("sheet is only a heat-speech summary; Whisper draft needs ear review")
        elif not label and audio and float(audio["duration_s"]) < 0.6:
            notes.append("sub-second clip without community line: check by ear")
        rows.append({
            "heister": character,
            "stream_id": id_,
            "category": "",
            "intent": "",
            "community_line": label,
            "whisper_line": (audio or {}).get("transcript", ""),
            "pack_line": "",
            "bank": character,
            "state": "reference bank (no pack)",
            "mp3": "",
            "take_index": "",
            "t_start": "",
            "t_end": "",
            "verdict": "",
            "notes": "; ".join(notes),
        })

    rows.sort(key=lambda r: (r["heister"], int(r["stream_id"])))
    by_heister: dict[str, list[dict[str, str]]] = {}
    for r in rows:
        by_heister.setdefault(r["heister"], []).append(r)

    def render(heister: str) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(FIELDS)
        for r in by_heister.get(heister, []):
            w.writerow([r[f] for f in FIELDS])
        return buf.getvalue()

    stale: list[str] = []
    for heister, filename in HEISTER_FILES.items():
        out = V / filename
        if not out.exists():
            stale.append(f"{filename} missing")
        elif out.read_text(encoding="utf-8") != render(heister):
            stale.append(f"{filename} out of date")
    if (V / "big_table.csv").exists():
        stale.append("big_table.csv is the retired combined ledger — delete it (one file per heister now)")

    if args.check:
        for problem in stale:
            print(f"{problem} — run `python tools/build_big_table.py`")
        if stale:
            print("big_table --check FAILED")
            return 1
        per = {h: len(by_heister.get(h, [])) for h in HEISTER_FILES}
        print(f"big_table: up to date ({len(rows)} rows: "
              + ", ".join(f"{h} {n}" for h, n in per.items()) + ")")
        return 0

    retired = (V / "big_table.csv").exists()
    for heister, filename in HEISTER_FILES.items():
        (V / filename).write_text(render(heister), encoding="utf-8")
    per = {h: len(by_heister.get(h, [])) for h in HEISTER_FILES}
    print(f"wrote {len(HEISTER_FILES)} per-heister ledgers "
          + f"({len(rows)} rows: " + ", ".join(f"{h} {n}" for h, n in per.items()) + ")")
    if retired:
        print("note: voice_lines_vox/big_table.csv is the retired combined ledger — delete it "
              "(one file per heister now)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
