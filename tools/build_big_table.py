#!/usr/bin/env python3
"""Build the per-heister ledgers: one file per kept heister, one row per (bank, id).

    python tools/build_big_table.py            # rebuild the five ledger files
    python tools/build_big_table.py --check    # exit 1 if any tracked file is out of date

The ledgers are the **build input** for the two VO packs (D144/D145): `tools/vo/ledger.py`
reads them back, `vo.stream` and `vo.beardlib` turn them into `.stream` files and
`main.xml` redirects. So every row states, for one voice-line id:

* what plays (`take_index`, `mp3`, `t_start`/`t_end`, `pack_line`) or that the vanilla line
  does (`state`), with the reason in `notes`;
* how it ships (`route`: `stream`, `beardlib`, `hybrid`, or blank) and the BeardLib names
  (`prefix`, `sound_id`, `group_id`, `ogg_name`) plus the `event_ids` those redirect;
* which clip it is (`category` = the slot, `cut_line`, `intent`), and the source
  `source_file` a `.stream` build cuts from.

One row per (bank, id) — a heister's file carries more than one bank:

* **Hila** — `regular_vox` (887 ids, `shared/cuts.csv`) + `robbers_mission_gen`
  (202 ids, `packs/hila_miranda/mission_cuts.csv`).
* **Rust** — `char_rust` (1,085 ids, `packs/rust_geralt/char_rust_ids.csv`) +
  `robbers_mission_gen` (230 ids, the inventory; no takes, so they stay vanilla).
* **Sydney** — `char_sydney` (1,078 ids) + `robbers_mission_gen` (232 ids; the .docx's
  second table names 224 of them).
* **Hoxton / Clover** — 472 + 306 archive WAVs, one bank each.

The per-id take deal is computed here, exactly as `vo.stream` deals it (sorted ids, a
slot's takes cycling, only a written id consuming one): the ledger states the assignment,
the builder applies it. `tests/test_big_table_vs_packs.py` checks the tracked packs against
these rows, so the two cannot drift.

Take-level metadata that a rig owns (Whisper verdicts, splits, notes) stays in
`packs/*/takes.csv`; the ledger carries what a build needs, not the verification record.

Every machine transcript in `shared/transcripts.csv` was produced locally with Whisper small
(`faster-whisper`, CTranslate2 int8). The community sheets are community-sourced: wrong, stale
and duplicated rows exist; the ledger reports what the source says, not what the audio proves.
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
sys.path.insert(0, str(HERE))

from vo import hila as hila_vo  # noqa: E402
from vo.intents import (all_tokens, MISSION_INTENTS, mission_token,  # noqa: E402
                        token_for_sydney_category, token_for_sydney_mission_category)
from vo.ledger import FIELDS  # noqa: E402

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
MIRANDA_MISSION_CUTS = V / "packs" / "hila_miranda" / "mission_cuts.csv"
MIRANDA_MISSION_TAKES = V / "packs" / "hila_miranda" / "mission_takes.csv"
SYDNEY_DOCX = ROOT / "references" / "sheets" / "Syndey Voicelines.docx"

RUST_ARCHIVE = "Rust-20261204T164847Z-1-001.7z"
HILA_ARCHIVE = "Hila-20261204T164856Z-1-001.7z"
SYDNEY_ARCHIVE = "sydney-20261204T164843Z-1-001.7z"

#: the BeardLib namespaces the two BeardLib packs write (stream.py/geralt.py's rules)
MIRA_NS = "mira"        # StreamMod.beardlib_sound_prefix
MIRA_PREFIX = "rb21"    # StreamMod.beardlib_vorbis_prefix
GERALT_NS = "geralt"    # sound_id/group_id namespace (takes.csv)
GERALT_PREFIX = "rb16"  # BeardlibMod.prefix

HOXTON_CLOVER_EAR_VERIFIED = {("Hoxton", "52105353"), ("Hoxton", "58117371")}
HOXTON_CLOVER_SHEET_SUMMARIES = {("Clover", "87311280")}

#: the .docx's char_sydney table mislabels one id; the CSV matches the primary audio
SYDNEY_DOCX_ERRATA = {
    "74746923": "docx mislabeled with 75103998 (\"Crikey, get a move on, then!\"); CSV matches primary audio",
}

#: ids where the .docx and the community CSV disagree on which heister Sydney is calling.
#: "Bonnie" and "Bodhi" are both real PD2 heisters, so guessing wrong mislabels a callout;
#: the note says which source each spelling came from and what the audio draft heard.
SYDNEY_NAME_DISAGREEMENTS = {
    "66760172": "docx says \"Bonnie\", the community CSV says \"Bodhi\" and the Whisper draft hears "
                "\"Hey, Bodhi!\"; the docx spelling is kept (as everywhere else) and the id needs ear review",
    "610889584": "docx says \"Bonnie\", the community CSV says \"Bodhi\" and the Whisper draft hears "
                 "\"Hey Bodhi!\"; the docx spelling is kept (as everywhere else) and the id needs ear review",
    "301565555": "docx and Whisper draft say \"Bonnie\", the community CSV says \"Bodhi\"; the two "
                 "agreeing sources are kept",
    "180275842": "docx says \"Bonnie\", the community CSV says \"Bodhi\" and the Whisper draft has no "
                 "transcript; the docx spelling is kept as the majority reading, unconfirmed by audio",
}

#: Sydney ids whose category cell is empty in both sources; marked so "unclassified upstream"
#: cannot be mistaken for "not classified yet"
SYDNEY_UNCATEGORISED = "category empty in the .docx and in the community CSV (unclassified upstream)"

#: Sydney's `robbers_mission_gen` labels that are the same slot `shared/slots.csv` already
#: names (the pack reuses those 8 slots), so her mission rows inherit the shared intent
SYDNEY_MISSION_SLOTS = {
    "confirmation": "ack.copy",
    "faster": "inspire.faster",
    "objectives secured": "loot.secured",
    "all items secure": "loot.secured",
    "drill jammed": "tech.drill_jam",
    "computer stopped": "tech.comp",
    "call teammate": "call_teammate.hey_you",
    "intimidate civilian": "civ.down",
    "heist complete": "win.generic",
}

#: one ledger file per kept heister (the combined big_table.csv is retired)
HEISTER_FILES = {
    "Clover": "big_table_clover.csv",
    "Hila": "big_table_hila.csv",
    "Hoxton": "big_table_hoxton.csv",
    "Rust": "big_table_rust.csv",
    "Sydney": "big_table_sydney.csv",
}

BLANK = {f: "" for f in FIELDS}


def row(heister: str, stream_id: str, bank: str, **kw: str) -> dict[str, str]:
    """One ledger row: the blanks filled, the schema enforced."""
    out = dict(BLANK, heister=heister, kind="id", stream_id=stream_id, bank=bank)
    unknown = set(kw) - set(FIELDS)
    if unknown:
        raise SystemExit(f"ledger row names unknown columns: {sorted(unknown)}")
    out.update(kw)
    return out


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def by_slot(path: Path) -> dict[str, list[dict[str, str]]]:
    """A takes table as slot -> takes in take_index order."""
    out: dict[str, list[dict[str, str]]] = {}
    for r in read_csv(path):
        if r.get("slot"):
            out.setdefault(r["slot"], []).append(r)
    for slot, takes in out.items():
        takes.sort(key=lambda t: int(t["take_index"]))
        got = [int(t["take_index"]) for t in takes]
        if got != list(range(1, len(takes) + 1)):
            raise SystemExit(f"{path.name}: take_index gap for {slot!r}: {got}")
    return out


def transcripts_by_id() -> dict[tuple[str, str, str], dict[str, str]]:
    out: dict[tuple[str, str, str], dict[str, str]] = {}
    for r in read_csv(TRANSCRIPTS):
        if r.get("id"):
            out[(r["source_archive"], r["bank"], r["id"])] = r
    return out


def deal(ids: list[str], pool_size: int) -> dict[str, int]:
    """id -> take_index: a pool cycling over the ids, only a written id consuming one.

    The order is the id files' own lexicographic sort (what `vo.stream.load_ids` walks and
    what the shipped manifests were dealt in), so the ledger states the assignment the pack
    already ships rather than re-dealing it.
    """
    if not pool_size:
        return {}
    return {id_: i % pool_size + 1 for i, id_ in enumerate(sorted(ids))}


def sydney_documents() -> dict[tuple[int, str], dict[str, tuple[str, str]]]:
    """Both .docx tables: (table index, id) -> (line, category). Table 1 is the id bank,
    table 2 Sydney's `robbers_mission_gen` mission chatter."""
    from docx import Document
    tables: dict[tuple[int, str], dict[str, tuple[str, str]]] = {}
    for i, table in enumerate(Document(SYDNEY_DOCX).tables):
        seen: dict[str, tuple[str, str]] = {}
        for r in table.rows:
            cells = [re.sub(r"\s+", " ", c.text).strip() for c in r.cells]
            if cells and cells[0].isdigit():
                seen[cells[0]] = (cells[1] if len(cells) > 1 else "",
                                  cells[2] if len(cells) > 2 else "")
        tables[(i, "docx")] = seen
    return tables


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
    geralt_takes = by_slot(GERALT_TAKES)
    miranda_takes = by_slot(MIRANDA_TAKES)
    miranda_mission_takes = by_slot(MIRANDA_MISSION_TAKES)
    char_rust_ids = read_csv(GERALT_IDS)
    community_sydney = {r["id"]: r for r in read_csv(SHEETS / "char_sydney.csv")}
    syd_docx = sydney_documents()
    vanilla = hila_vo.load_vanilla_ids()
    cut_intent: dict[str, str] = {}
    for r in read_csv(CUTS):
        cut_intent.setdefault(r["slot"], r["intent"].strip())

    rows: list[dict[str, str]] = []

    # --- Hila: regular_vox (the .stream pack's primary bank) -------------------
    # The deal is computed here; `vo.stream` applies it. `also_slots` is empty on every
    # row (no id answers two slots), which the takes/cuts tables assert.
    hila_ids = sorted(cuts, key=int)
    hila_pool = {slot: miranda_takes.get(slot, []) for slot in slots}
    hila_deal: dict[str, int] = {}
    for slot, takes in hila_pool.items():
        ids_here = [i for i in hila_ids if cuts[i]["slot"] == slot and i not in vanilla]
        hila_deal.update({i: t for i, t in deal(ids_here, len(takes)).items()})

    for id_ in hila_ids:
        cut = cuts[id_]
        slot = cut.get("slot", "")
        takes = hila_pool.get(slot, [])
        take_no = hila_deal.get(id_)
        assigned = takes[take_no - 1] if take_no else None
        vorbis = (cut.get("vorbis") or "").strip().lower() in ("true", "yes", "1")
        left_vanilla = (cut.get("left_vanilla") or "").strip().lower() in ("true", "yes", "1")
        notes: list[str] = []
        route = ""
        if id_ in vanilla:
            state = "left vanilla (unwritten)"
            notes.append(vanilla[id_])
        elif left_vanilla:
            state = "left vanilla (unwritten)"
            notes.append((cut.get("vanilla_reason") or "").strip())
        elif vorbis:
            state = "fallback (Vorbis hybrid; no ADPCM .stream)"
            route = "hybrid"
            notes.append("vanilla bank streams this id as Wwise Vorbis: an ADPCM .stream "
                         "cannot replace it, the BeardLib fallback does")
        else:
            state = "shipped (.stream)"
            route = "stream"
        if slot in miranda_takes and not takes:
            raise SystemExit(f"Hila slot {slot} ships nothing: {MIRANDA_TAKES.name} has no take")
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
        group_id = sound_id = ogg_name = ""
        if route == "hybrid" and takes:
            group_id = f"{MIRA_NS}_{slot.replace('.', '_')}"
            sound_id = group_id if len(takes) == 1 else f"{group_id}_{take_no}"
            ogg_name = f"{sound_id}.ogg"
        rows.append(row(
            "Hila", id_, "regular_vox",
            category=slot,
            intent=cut.get("intent", ""),
            cut_line=(assigned or {}).get("cut_line", ""),
            community_line=cut.get("hila_speech", ""),
            whisper_line=(tok.get((HILA_ARCHIVE, "char_hila", id_)) or {}).get("transcript", ""),
            pack_line=(assigned or {}).get("clip_text", ""),
            state=state,
            route=route,
            event_ids=("|".join(e for e in slots[slot]["event_ids"].split("|")
                                if e and e != "s32x_sin") if route == "hybrid" else ""),
            prefix=MIRA_PREFIX if route == "hybrid" else "",
            take_index=str(take_no) if take_no else "",
            source_file=(takes[take_no - 1]["source_file"] if take_no else ""),
            sound_id=sound_id,
            group_id=group_id,
            ogg_name=ogg_name,
            mp3=(assigned or {}).get("source_file", ""),
            t_start=(assigned or {}).get("t_start", ""),
            t_end=(assigned or {}).get("t_end", ""),
            verdict=(assigned or {}).get("verdict", ""),
            notes="; ".join(n for n in notes if n),
        ))

    # --- Hila: robbers_mission_gen (the pack's auxiliary .stream bank) --------
    mission_cuts = read_csv(MIRANDA_MISSION_CUTS)
    mission_ids = [r["id"] for r in mission_cuts]
    for m in mission_cuts:
        pool = miranda_mission_takes.get(m["slot"]) or miranda_takes.get(m["slot"], [])
        left_vanilla = (m.get("left_vanilla") or "").strip().lower() in ("true", "yes", "1")
        rows.append(row(
            "Hila", m["id"], "robbers_mission_gen",
            category=m["slot"],
            intent=(cut_intent.get(m["slot"]) or mission_token(m["slot"])),
            cut_line=m.get("cut_line", ""),
            community_line=m.get("hila_speech", ""),
            whisper_line=(tok.get((HILA_ARCHIVE, "robbers_mission_gen", m["id"])) or {}).get("transcript", ""),
            state="left vanilla (unwritten)" if left_vanilla else "shipped (.stream, mission bank)",
            route="" if left_vanilla else ("stream" if pool else ""),
            notes=(m.get("vanilla_reason") or "") if left_vanilla else "",
        ))
    # the mission deal, in the same sorted-id order the builder walks
    for m_slot in sorted({m["slot"] for m in mission_cuts}):
        pool = miranda_mission_takes.get(m_slot) or miranda_takes.get(m_slot, [])
        ids_here = [r["id"] for r in mission_cuts
                    if r["slot"] == m_slot
                    and (r.get("left_vanilla") or "").strip().lower() not in ("true", "yes", "1")]
        for id_, take_no in deal(ids_here, len(pool)).items():
            r = next(x for x in rows if x["heister"] == "Hila"
                     and x["stream_id"] == id_ and x["bank"] == "robbers_mission_gen")
            take = pool[take_no - 1]
            r.update(take_index=str(take_no), source_file=take["source_file"],
                     mp3=take["source_file"], t_start=take["t_start"], t_end=take["t_end"],
                     cut_line=take.get("cut_line", r["cut_line"]),
                     pack_line=take.get("clip_text", ""))

    # --- Rust: char_rust (BeardLib bank) -------------------------------------
    rust_pool: dict[str, list[dict[str, str]]] = {}
    for take in read_csv(GERALT_TAKES):
        rust_pool.setdefault(take["slot"], []).append(take)
    for slot in rust_pool:
        rust_pool[slot].sort(key=lambda t: int(t["take_index"]))
    ids_by_slot: dict[str, list[str]] = {}
    for entry in char_rust_ids:
        ids_by_slot.setdefault(entry["slot"], []).append(entry["id"])
    for entry in char_rust_ids:
        id_, slot = entry["id"], entry["slot"]
        sem = slots.get(slot, {})
        takes = rust_pool.get(slot, [])
        routable = [t for t in takes if (t.get("event_ids") or "").strip()]
        event = (sem.get("event_ids") or "").strip()
        notes: list[str] = []
        take: dict[str, str] | None = None
        if routable:
            state, route = "shipped (BeardLib)", "beardlib"
            # every id of the group holds the same pool: the <random> is what picks a take
            take = routable[0]
        elif takes:
            state, route = "event-less (unshipped)", ""
            notes.append((sem.get("event_note", "") or "no event").rstrip("."))
        elif event:
            state, route = "mapped, no take (vanilla audio)", ""
            notes.append(f"slot {slot} has event(s) {event} but no recorded take ships, "
                         "so this id plays vanilla Rust")
        else:
            state, route = "event-less (unshipped)", ""
            notes.append((sem.get("event_note", "") or "no event").rstrip("."))
        rows.append(row(
            "Rust", id_, "char_rust",
            category=slot,
            intent=(cut_intent.get(slot) or mission_token(slot)),
            whisper_line=(tok.get((RUST_ARCHIVE, "char_rust", id_)) or {}).get("transcript", ""),
            pack_line=" | ".join(t["clip_text"] for t in routable),
            state=state,
            route=route,
            event_ids="|".join(take["event_ids"].split("|") if take else []),
            prefix=take["prefix"] if take else "",
            take_index=take["take_index"] if take else "",
            source_file=take["source_file"] if take else "",
            sound_id=take["sound_id"] if take else "",
            group_id=take["group_id"] if take else "",
            ogg_name=take["ogg_name"] if take else "",
            mp3="; ".join(t["source_file"] for t in takes),
            t_start="; ".join(t["t_start"] for t in takes),
            t_end="; ".join(t["t_end"] for t in takes),
            verdict="; ".join(t["verdict"] for t in takes),
            notes="; ".join(n for n in notes if n),
        ))

    # --- Rust: robbers_mission_gen (no takes: every id stays vanilla) --------
    for (character, id_), inv_row in inv.items():
        if character != "Rust" or inv_row["archive_folder"] != "robbers_mission_gen":
            continue
        rows.append(row(
            "Rust", id_, "robbers_mission_gen",
            whisper_line=(tok.get((RUST_ARCHIVE, "robbers_mission_gen", id_)) or {}).get("transcript", ""),
            state="left vanilla (unwritten)",
            notes="no mission take recorded: MISSION_VO_ROUTE scopes the route, not a build",
        ))

    # --- Sydney: char_sydney (no pack) --------------------------------------
    ids = set(community_sydney) | set(syd_docx[(0, "docx")]) | {
        r["id"] for r in inv.values()
        if r["character"] == "Sydney" and r["archive_folder"] == "char_sydney"
    }
    for id_ in sorted(ids, key=int):
        csv_r = community_sydney.get(id_)
        doc_r = syd_docx[(0, "docx")].get(id_)
        if id_ in SYDNEY_DOCX_ERRATA and csv_r:
            what = csv_r["what"]
            category = csv_r["note"] or (doc_r[1] if doc_r else "")
        else:
            what = (doc_r[0] if doc_r else "") or (csv_r["what"] if csv_r else "")
            category = (doc_r[1] if doc_r else "") or (csv_r["note"] if csv_r else "")
        notes = []
        if csv_r:
            if csv_r["note"]:
                notes.append(csv_r["note"])
            if csv_r.get("needs_review") in ("true", "yes"):
                notes.append("needs_review")
        if id_ in SYDNEY_DOCX_ERRATA:
            notes.append(SYDNEY_DOCX_ERRATA[id_])
        if id_ in SYDNEY_NAME_DISAGREEMENTS:
            notes.append(SYDNEY_NAME_DISAGREEMENTS[id_])
        if not category:
            notes.append(SYDNEY_UNCATEGORISED)
        if id_ not in syd_docx[(0, "docx")]:
            notes.append("not in the .docx")
        rows.append(row(
            "Sydney", id_, "char_sydney",
            category=category,
            intent=(token_for_sydney_category(category) or
                    ("" if category.strip() else "unclassified")),
            community_line=what,
            whisper_line=(tok.get((SYDNEY_ARCHIVE, "char_sydney", id_)) or {}).get("transcript", ""),
            state="reference bank (no pack)",
            notes="; ".join(notes),
        ))

    # --- Sydney: robbers_mission_gen (documented, no pack) -------------------
    mission_docx = syd_docx[(1, "docx")]
    mission_csv = {r["id"]: r for r in read_csv(SHEETS / "robbers_mission_gen.csv")
                   if r["who"] == "Sydney"}
    mission_inv = {id_ for (character, id_), r in inv.items()
                   if character == "Sydney" and r["archive_folder"] == "robbers_mission_gen"}
    for id_ in sorted(mission_inv | set(mission_docx), key=int):
        doc_r = mission_docx.get(id_)
        csv_r = mission_csv.get(id_)
        notes = []
        if id_ not in mission_docx:
            notes.append("not in the .docx's second table")
        if csv_r and csv_r.get("note") and (doc_r[1] if doc_r else "") and csv_r["note"] != doc_r[1]:
            notes.append(f"the community CSV calls this {csv_r['note']}")
        # the community CSV's `note` is sometimes a provenance remark ("upstream sheet typo
        # who=Syndey fixed"), not a category: the .docx's second table is the label source
        csv_note = (csv_r["note"] if csv_r else "").strip()
        if csv_note and (len(csv_note.split()) > 6 or csv_note.lower().startswith("upstream sheet")):
            notes.append(f"community CSV note: {csv_note}")
            csv_note = ""
        mission_cat = (doc_r[1] if doc_r else "") or csv_note
        if not mission_cat:
            notes.append("category empty in the .docx's second table and in the community CSV "
                         "(unclassified upstream)")
        mission_slot = SYDNEY_MISSION_SLOTS.get(mission_cat.strip().lower(), "")
        rows.append(row(
            "Sydney", id_, "robbers_mission_gen",
            category=mission_cat,
            intent=(cut_intent.get(mission_slot)
                    or token_for_sydney_mission_category(mission_cat)
                    or token_for_sydney_category(mission_cat)
                    or ("" if mission_cat.strip() else "unclassified")),
            community_line=(doc_r[0] if doc_r else "") or (csv_r["what"] if csv_r else ""),
            whisper_line=(tok.get((SYDNEY_ARCHIVE, "robbers_mission_gen", id_)) or {}).get("transcript", ""),
            state="reference bank (no pack)",
            notes="; ".join(notes),
        ))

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
        rows.append(row(
            character, id_, character,
            community_line=label,
            whisper_line=(audio or {}).get("transcript", ""),
            state="reference bank (no pack)",
            notes="; ".join(notes),
        ))

    # --- Rust: one clip row per BeardLib group no numeric id reaches -----------
    # A BeardLib pack ships clips grouped by event; a callout group (callout.*, mission.*,
    # call_teammate.hila) has no numeric id, so the id rows above cannot name its clip.
    # Each clip is a row with kind=clip and a blank stream_id.
    for take in read_csv(GERALT_TAKES):
        if not (take.get("event_ids") or "").strip():
            continue
        rows.append(row(
            "Rust", "", "char_rust",
            kind="clip",
            category=take["slot"],
            # a call by name is a `call_teammate`: `call_teammate.hila` shares event f21ab_sin
            # with Hila's own "say her name" bark, which the shared table has no id for
            intent=(cut_intent.get(take["slot"]) or mission_token(take["slot"])
                    or ("call_teammate" if take["slot"].startswith("call_teammate.")
                        else "")),
            pack_line=take.get("clip_text", ""),
            state="shipped (BeardLib)",
            route="beardlib",
            event_ids=take["event_ids"],
            prefix=take["prefix"],
            take_index=take["take_index"],
            source_file=take["source_file"],
            sound_id=take["sound_id"],
            group_id=take["group_id"],
            ogg_name=take["ogg_name"],
            mp3=take["source_file"],
            t_start=take["t_start"],
            t_end=take["t_end"],
            verdict=take["verdict"],
            notes=("no numeric id reaches this bark event" if not any(
                x["group_id"] == take["group_id"] for x in rows)
                else ""),
        ))

    # numeric id order, with the clip rows (no id) after each heister's id rows
    # the vocabulary is closed (D146): an unknown token is a bug, not a new intent
    known = set(all_tokens())
    unknown = sorted({r["intent"] for r in rows if r["intent"]} - known)
    if unknown:
        raise SystemExit("intent token(s) not in tools/vo/intents.py: " + ", ".join(unknown))

    rows.sort(key=lambda r: (r["heister"], r["kind"] != "clip",
                             int(r["stream_id"]) if r["stream_id"] else 0))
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
        banks = {}
        for r in rows:
            banks[r["bank"]] = banks.get(r["bank"], 0) + 1
        print(f"big_table: up to date ({len(rows)} rows: "
              + ", ".join(f"{h} {n}" for h, n in per.items()) + ")")
        print("            banks: " + ", ".join(f"{b} {n}" for b, n in sorted(banks.items())))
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
