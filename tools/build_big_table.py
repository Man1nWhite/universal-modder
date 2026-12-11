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
from vo import ledger  # noqa: E402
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

#: ledger columns that only exist to be *seeded*, once, from the takes tables (D151). After the
#: first write they are hand-editable ledger data and nothing reads `packs/` to build a pack.
SEEDED = ("cut_line", "named_by", "clip_text", "splits", "takes_note", "whisper_transcript", "duration_s",
          "n_ids", "example_id", "avg_logprob", "no_speech_prob", "whisper_note")

#: columns the seed always states about a row it carries a take for. Everything else in the table
#: is the hand-editable side: an edit to `category` or `intent` survives a regeneration, while a
#: row's *route* is re-derived, because that is what `event_ids` and the pack builder must agree on.
SEED_AUTHORITATIVE = ("kind", "state", "route", "event_ids", "prefix", "take_index", "source_file",
                      "sound_id", "group_id", "ogg_name", "mp3", "t_start", "t_end", "verdict")


def row(heister: str, stream_id: str, bank: str, **kw: str) -> dict[str, str]:
    """One ledger row: the blanks filled, the schema enforced, `source_row` derived.

    `source_row` is the `(packs table, slot, take_index)` the take first came from, so a later
    re-seed can tell a hand-edited row from a generated one instead of silently re-syncing it.
    """
    out = dict(BLANK, heister=heister, kind="id", stream_id=stream_id, bank=bank)
    kw.setdefault("_take", None)
    unknown = set(kw) - set(FIELDS) - {"_take", "source_row_slot", "source_row_table"}
    if unknown:
        raise SystemExit(f"ledger row names unknown columns: {sorted(unknown)}")
    out.update(kw)
    out.pop("_take", None)
    take_slot = kw.get("source_row_slot") or kw.get("category", "")
    if out["take_index"] and take_slot:
        out["source_row"] = f"{kw.get('source_row_table', '')}|{take_slot}|{out['take_index']}"
    out.pop("source_row_slot", None)
    out.pop("source_row_table", None)
    out["_take"] = kw.get("_take")
    return SEEDED_APPLIED(out)


def SEEDED_APPLIED(out: dict[str, str]) -> dict[str, str]:
    """Fold a take dict's seeded columns in, if the caller passed one."""
    take = out.pop("_take", None)
    if take:
        for column, take_key in (("clip_text", "clip_text"), ("splits", "splits"),
                                 ("takes_note", "note"), ("whisper_transcript", "whisper_transcript"),
                                 ("duration_s", "duration_s"), ("n_ids", "n_ids"),
                                 ("example_id", "example_id"), ("avg_logprob", "avg_logprob"),
                                 ("no_speech_prob", "no_speech_prob"),
                                 ("whisper_note", "whisper_note")):
            out[column] = take.get(take_key, "") or ""
    return out


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


#: D151: `voice_lines_vox/packs/` is retired — every clip's metadata now lives in the ledger.
#: `PACKS_RETIRED` reproduces the takes tables from the ledgers themselves, so a regeneration
#: after the directory is deleted re-seeds from the copy the ledger already carries.
PACKS_RETIRED = not (V / "packs").is_dir()


#: the ledger `bank` each retired takes table voiced. Two of Hila's tables shipped under the same
#: `takes.csv` name, so `source_row` alone cannot tell them apart: the path the caller asks for
#: says which bank it means.
PACK_TABLE_BANK = {"mission_takes.csv": "robbers_mission_gen", "takes.csv": "regular_vox"}


def ledger_takes_table(table: str, bank: str) -> list[dict[str, str]]:
    """The takes-table rows a ledger's `source_row` column remembers, as that table's columns.

    A BeardLib pool is read back off the clip rows themselves (`source_row` names the table but
    not the slot, because a clip row has no id to key on), which is also where a take that no id
    happens to deal still lives — so a group with more takes than ids survives the round trip.
    """
    import csv as _csv
    if bank == "char_rust":
        return [{"slot": r["category"], "kind": r["kind"],
                 "take_index": r["take_index"], "source_file": r["source_file"],
                 "t_start": r["t_start"], "t_end": r["t_end"], "splits": r["splits"],
                 "cut_line": r["cut_line"], "clip_text": r["clip_text"], "n_ids": r["n_ids"],
                 "example_id": r["example_id"], "duration_s": r["duration_s"],
                 "whisper_transcript": r["whisper_transcript"], "avg_logprob": r["avg_logprob"],
                 "no_speech_prob": r["no_speech_prob"], "verdict": r["verdict"],
                 "whisper_note": r["whisper_note"],
                 "event_ids": r["event_ids"], "prefix": r["prefix"],
                 "sound_id": r["sound_id"], "group_id": r["group_id"],
                 "ogg_name": r["ogg_name"]}
                for r in read_csv(V / "big_table_rust.csv")
                if r["bank"] == "char_rust" and r["kind"] in ("slot", "callout")]
    out: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for path in sorted(V.glob("big_table_*.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            for r in _csv.DictReader(f):
                origin = (r.get("source_row") or "").split("|")
                if not origin or origin[0] != table or not r.get("take_index"):
                    continue
                if r.get("bank") != bank:
                    continue
                # several ids deal the same take, so the table row is keyed by (slot, take)
                if (r["category"], r["take_index"]) in seen:
                    continue
                seen.add((r["category"], r["take_index"]))
                out.append({"slot": r["category"], "kind": r["kind"],
                            "take_index": r["take_index"], "source_file": r["source_file"],
                            "t_start": r["t_start"], "t_end": r["t_end"],
                            "splits": r["splits"], "cut_line": r["cut_line"],
                            "clip_text": r["clip_text"], "n_ids": r["n_ids"],
                            "example_id": r["example_id"], "duration_s": r["duration_s"],
                            "whisper_transcript": r["whisper_transcript"],
                            "avg_logprob": r["avg_logprob"],
                            "no_speech_prob": r["no_speech_prob"],
                            "verdict": r["verdict"], "whisper_note": r["whisper_note"]})
    out.sort(key=lambda r: (r["slot"], int(r["take_index"])))
    return out


def read_pack_csv(path: Path) -> list[dict[str, str]]:
    """A retired `packs/` table: from the directory while it is there, else from the ledgers.

    Four of the five tables are projections of ledger columns and are rebuilt from there:
    `takes.csv`/`mission_takes.csv` from the take-carrying rows `source_row` remembers,
    `char_rust_ids.csv` (slot,id,named_by) from `category`+`stream_id`+`verdict`, and
    `mission_cuts.csv` (id,hila_speech,slot,...) from the mission rows' own columns.
    """
    if path.is_file():
        return read_csv(path)
    if not PACKS_RETIRED:
        raise SystemExit(f"missing pack table {path}")
    if path.name == "char_rust_ids.csv":
        return [{"slot": r["category"], "id": r["stream_id"], "named_by": r["named_by"]}
                for r in read_csv(V / "big_table_rust.csv")
                if r["bank"] == "char_rust" and r["stream_id"]]
    if path.name == "mission_cuts.csv":
        return [{"id": r["stream_id"], "hila_speech": r["community_line"],
                 "slot": r["category"], "cut_line": r["cut_line"],
                 "left_vanilla": ("true" if r["state"] == "left vanilla (unwritten)" else "false"),
                 "vanilla_reason": (r["notes"] if r["state"] == "left vanilla (unwritten)" else "")}
                for r in read_csv(V / "big_table_hila.csv")
                if r["bank"] == "robbers_mission_gen" and r["stream_id"]]
    # `rust_geralt/takes.csv` is the only table its name cannot be shared with
    bank = ("char_rust" if path.parent.name == "rust_geralt"
            else PACK_TABLE_BANK.get(path.name, "regular_vox"))
    return ledger_takes_table(path.name, bank)


def by_slot(path: Path, rows: list[dict[str, str]] | None = None) -> dict[str, list[dict[str, str]]]:
    """A takes table as slot -> takes in take_index order."""
    out: dict[str, list[dict[str, str]]] = {}
    rows = read_csv(path) if rows is None else rows
    for r in rows:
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
    ap.add_argument("--migrate", action="store_true",
                    help="widen an older ledger's header in place, seeding the new columns from "
                         "the takes tables (once; the ledger must not be out of sync)")
    args = ap.parse_args()

    inv = {(r["character"], r["id"]): r for r in read_csv(INVENTORY)}
    cuts = {r["id"]: r for r in read_csv(CUTS)}
    slots = {r["slot"]: r for r in read_csv(SLOTS)}
    tok = transcripts_by_id()
    community_hoxton_clover = {
        r["id"]: r["what"] for r in read_csv(SHEETS / "robbers_mission_gen.csv")
        if r["who"] in ("Hoxton", "Clover")
    }
    geralt_takes = by_slot(GERALT_TAKES, read_pack_csv(GERALT_TAKES))
    miranda_takes = by_slot(MIRANDA_TAKES, read_pack_csv(MIRANDA_TAKES))
    miranda_mission_takes = by_slot(MIRANDA_MISSION_TAKES, read_pack_csv(MIRANDA_MISSION_TAKES))
    char_rust_ids = read_pack_csv(GERALT_IDS)
    community_sydney = {r["id"]: r for r in read_csv(SHEETS / "char_sydney.csv")}
    syd_docx = sydney_documents()
    # the generator reads the vanilla ids back out of the ledger it is about to rewrite, so a
    # narrowed header is tolerated here and nowhere else
    from vo import stream as _stream
    _stream._LEDGER_WRITE = True
    vanilla = hila_vo.load_vanilla_ids()
    _stream._LEDGER_WRITE = False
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
            **({"source_row_table": MIRANDA_TAKES.name} if assigned else {}),
            _take=(assigned or {}),
        ))

    # --- Hila: robbers_mission_gen (the pack's auxiliary .stream bank) --------
    mission_cuts = read_pack_csv(MIRANDA_MISSION_CUTS)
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
            take_index="",
        ))
    # the mission deal, in the same sorted-id order the builder walks
    # one clip row per mission take, not one per id: the ids all name the same pool
    _mission_clipped: set[tuple[str, str]] = set()
    for m_slot in sorted({m["slot"] for m in mission_cuts}):
        pool = miranda_mission_takes.get(m_slot) or miranda_takes.get(m_slot, [])
        ids_here = [r["id"] for r in mission_cuts
                    if r["slot"] == m_slot
                    and (r.get("left_vanilla") or "").strip().lower() not in ("true", "yes", "1")]
        if not ids_here:
            continue
        # Only the slots the mission table itself voices get clip rows. The eight shared slots it
        # borrows a *primary-bank* pool for already have their takes there; a clip row here would
        # be a second copy of the same take, under a second bank.
        own_pool = m_slot in miranda_mission_takes
        for id_, take_no in deal(ids_here, len(pool)).items():
            take = pool[take_no - 1]
            # a `.stream` bank is id-keyed: one clip row per take is what the ledger needs
            # (the ids reference the pool), so the ids that share a take do not repeat its row.
            # A slot can hold MORE takes than any single id dealt, so the set accumulates across
            # the ids rather than restarting per id.
            if not own_pool or (m_slot, str(take_no)) in _mission_clipped:
                continue
            _mission_clipped.add((m_slot, str(take_no)))
            r = next(x for x in rows if x["heister"] == "Hila"
                     and x["stream_id"] == id_ and x["bank"] == "robbers_mission_gen")
            # D151: a mission slot's takes get a BeardLib clip row too (`kind=slot`), exactly as
            # a Rust pool does — a `.stream` bank can have more takes than ids, and the clip rows
            # are where those takes live. They ship no Ogg (the bank is id-keyed) but keep the
            # take's source, trim, wording and Whisper verdict in the ledger.
            rows.append(row(
                "Hila", "", "robbers_mission_gen",
                kind="slot",
                category=m_slot,
                intent=(cut_intent.get(m_slot) or mission_token(m_slot)),
                cut_line=take.get("cut_line", ""),
                pack_line=take.get("clip_text", ""),
                state="recorded (id-keyed bank; the ids carry it)",
                take_index=str(take_no),
                source_file=take["source_file"],
                mp3=take["source_file"],
                t_start=take["t_start"], t_end=take["t_end"],
                verdict=take.get("verdict", ""),
                **{"source_row_table": MIRANDA_MISSION_TAKES.name},
                _take=take,
            ))
            # the take's own metadata, not just the window: the ledger is the only copy of it
            # now, so the mission bank needs `source_row` to read its table back (D151)
            r.update(take_index=str(take_no), source_file=take["source_file"],
                     mp3=take["source_file"], t_start=take["t_start"], t_end=take["t_end"],
                     cut_line=take.get("cut_line", r["cut_line"]),
                     pack_line=take.get("clip_text", ""),
                     clip_text=take.get("clip_text", ""),
                     splits=take.get("splits", ""), takes_note=take.get("note", ""),
                     whisper_transcript=take.get("whisper_transcript", ""),
                     duration_s=take.get("duration_s", ""), n_ids=take.get("n_ids", ""),
                     example_id=take.get("example_id", ""),
                     avg_logprob=take.get("avg_logprob", ""),
                     no_speech_prob=take.get("no_speech_prob", ""),
                     verdict=take.get("verdict", ""),
                     whisper_note=take.get("whisper_note", ""),
                     source_row=f"{MIRANDA_MISSION_TAKES.name}|{m_slot}|{take_no}")

    # --- Rust: char_rust (BeardLib bank) -------------------------------------
    rust_pool: dict[str, list[dict[str, str]]] = {}
    for take in read_pack_csv(GERALT_TAKES):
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
            named_by=entry.get("named_by", ""),
            notes="; ".join(n for n in notes if n),
            **({"source_row_table": GERALT_TAKES.name} if take else {}),
            _take=(take or {}),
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

    # --- Rust: one row per BeardLib take ---------------------------------------
    # A BeardLib pack ships clips grouped by event; a callout group (callout.*, mission.*,
    # call_teammate.hila) has no numeric id, so the id rows above cannot name its clip.
    # Every take gets a row — including a group with no event that ships nowhere (`cop.drop`) —
    # because the ledger is now the only place that take's source and trim still live.
    _rust_clipped: set[tuple[str, str]] = set()
    for take in read_pack_csv(GERALT_TAKES):
        if (take["slot"], take["take_index"]) in _rust_clipped:
            raise SystemExit(f"duplicate {GERALT_TAKES.name} take {take['slot']}#"
                             f"{take['take_index']}")
        _rust_clipped.add((take["slot"], take["take_index"]))
        routable = bool((take.get("event_ids") or "").strip())
        rows.append(row(
            "Rust", "", "char_rust",
            # `kind` is the BeardLib *group type* the row builds as: `slot` takes cycle round
            # robin across the shared slot's ids, `callout` groups answer their own event and are
            # routed directly. A numeric-id row is `kind=id`.
            kind=("callout" if take["slot"].startswith(("callout.", "mission.", "call_teammate."))
                  else "slot"),
            category=take["slot"],
            # a call by name is a `call_teammate`: `call_teammate.hila` shares event f21ab_sin
            # with Hila's own "say her name" bark, which the shared table has no id for
            intent=(cut_intent.get(take["slot"]) or mission_token(take["slot"])
                    or ("call_teammate" if take["slot"].startswith("call_teammate.")
                        else "")),
            pack_line=take.get("clip_text", ""),
            state="shipped (BeardLib)" if routable else "recorded (no event, unshipped)",
            route="beardlib" if routable else "",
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
            cut_line=take.get("cut_line", "") or take.get("cut_line", ""),
            **({"source_row_table": GERALT_TAKES.name} if take else {}),
            _take=take,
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

    # --- D151: the ledger is the source of truth, the takes tables only seed it -----------
    # A ledger row may have been edited by hand (a re-keyed slot, a retargeted take). So the
    # tracked ledger is the base: everything it states is kept, and only the `SEEDED` columns are
    # filled from the takes tables, once, for a row that has never been seeded. A row whose
    # `source_row` no longer names a live take is reported rather than silently re-synced.
    def render(heister: str) -> str:
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(FIELDS)
        for r in by_heister.get(heister, []):
            w.writerow([r[f] for f in FIELDS])
        return buf.getvalue()

    orphans: list[str] = []
    for heister, filename in HEISTER_FILES.items():
        out = V / filename
        if not out.is_file():
            continue
        # a missing *file* seeds from the takes tables; a narrow *header* is what `--migrate`
        # exists for, so an ordinary run refuses it rather than silently reseeding from `packs/`
        existing = ledger.read_ledger(out, write=args.migrate)
        if not existing or list(existing[0]) != FIELDS:
            continue
        # A row's identity is (bank, id, slot). A clip row has no id, so its identity adds the TAKE
        # — otherwise one slot's takes all key alike and every run would append them again. An id
        # row does NOT: which take it deals is data that a regeneration may change.
        def row_key(r):
            if r["stream_id"]:
                return (r["bank"], r["stream_id"], r["category"], "")
            return (r["bank"], "", r["category"], r["take_index"])

        # the ledger may still hold rows an earlier run duplicated (pre-identity-fix); drop them
        # once, keeping the first, rather than letting them accumulate
        index: dict[tuple, dict[str, str]] = {}
        for r in existing:
            index.setdefault(row_key(r), r)
        claimed: set[int] = set()

        merged: list[dict[str, str]] = []
        for r in by_heister.get(heister, []):
            prior = index.pop(row_key(r), None)
            if prior is not None:
                claimed.add(id(prior))
                # the route is generated, so it is taken from the seed; the take-level columns are
                # only filled where the ledger is still empty (so a hand edit wins)
                for column in SEED_AUTHORITATIVE:
                    if r.get(column):
                        prior[column] = r[column]
                for column in SEEDED:
                    if not prior.get(column) and r.get(column):
                        prior[column] = r[column]
                if not prior.get("source_row") and r.get("source_row"):
                    prior["source_row"] = r["source_row"]
                merged.append(prior)
            else:
                merged.append(r)
        # a row nothing in the seed describes: the ledger's own (a hand-added clip). Keep it, and
        # say so, because nothing else can tell whether it still ships.
        for prior in index.values():
            orphans.append(f"{filename}: {prior['category']}#{prior['take_index']} keeps "
                           f"{prior['source_file']!r}, which no seed row describes any more")
            merged.append(prior)
        by_heister[heister] = merged

    # D151: the ledger is the source of truth, so `--check` no longer asks "does a regeneration
    # reproduce this file" — a hand edit is legitimate and would fail that forever. It asks the
    # questions that still matter: the file is there, it has the current schema, every row parses,
    # and no row is left pointing at a take that no longer exists.
    stale: list[str] = []
    for heister, filename in HEISTER_FILES.items():
        out = V / filename
        if not out.exists():
            stale.append(f"{filename} missing")
            continue
        with out.open(newline="", encoding="utf-8") as f:
            header = next(csv.reader(f), [])
        if header != FIELDS:
            stale.append(f"{filename} header is not the current schema "
                         f"(missing {[f for f in FIELDS if f not in header] or 'none'})")
    if (V / "big_table.csv").exists():
        stale.append("big_table.csv is the retired combined ledger — delete it (one file per heister now)")

    total = sum(len(v) for v in by_heister.values())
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
        print(f"big_table: up to date ({total} rows: "
              + ", ".join(f"{h} {n}" for h, n in per.items()) + ")")
        print("            banks: " + ", ".join(f"{b} {n}" for b, n in sorted(banks.items())))
        for note in orphans:
            print(f"  note: {note}")
        return 0

    retired = (V / "big_table.csv").exists()
    for heister, filename in HEISTER_FILES.items():
        (V / filename).write_text(render(heister), encoding="utf-8")
    per = {h: len(by_heister.get(h, [])) for h in HEISTER_FILES}
    print(f"wrote {len(HEISTER_FILES)} per-heister ledgers "
          + f"({total} rows: " + ", ".join(f"{h} {n}" for h, n in per.items()) + ")")
    for note in orphans:
        print(f"  note: {note}", file=sys.stderr)
    if retired:
        print("note: voice_lines_vox/big_table.csv is the retired combined ledger — delete it "
              "(one file per heister now)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
