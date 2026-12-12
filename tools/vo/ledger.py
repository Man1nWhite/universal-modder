"""The per-heister ledgers are the build input: one row per (bank, id), one line per pack.

`voice_lines_vox/big_table_<heister>.csv` is the one tracked ledger per kept heister:
read back here by the pack builders (`vo.stream`, `vo.beardlib`). It answers,
for every voice-line id in every bank a pack touches, three questions:

* **what plays** — the take that id deals (`take_index` + `mp3` + `t_start`/`t_end`),
  or that it stays vanilla (`state`), and why;
* **how it ships** — the route (`route`: `stream` = id-keyed Wwise file,
  `beardlib` = Ogg + event redirect, `hybrid` = BeardLib fallback for a Vorbis id,
  blank = nothing ships) plus the BeardLib names (`prefix`, `sound_id`, `group_id`,
  `ogg_name`) and the `event_ids` the group redirects;
* **which clip it is** — `intent` + `cut_line` + `category` (the slot), and for a
  `.stream` id the source `source_file` from the takes table.

The ledger is deliberately flat and denormalized, and is the **only** build input: the
take-level metadata a rig needs (the source wording, its ASR evidence, the trim window and
the phrase `splits`) is carried here too, so nothing reads a takes or cut table to build a
pack. The five ledgers replaced the per-take `shared/` tables in 2026-12; `shared/` is removed
and nothing reads it. The columns that came from those tables are
marked in the schema comment below; the ids no pack ships take the `kind=sheet` row
(no audio, no take, no slot — the line and the note), with the sheet's note and
`sheet_needs_review` carried (and never a separate `shared/sheets/`).
"""
from __future__ import annotations

import csv
from pathlib import Path

FIELDS = [
    # --- identity/review (the original 36, unchanged in order) ---
    "heister", "kind", "stream_id", "category", "intent", "cut_line", "community_line",
    "whisper_line", "pack_line", "bank", "state", "route", "event_ids", "prefix", "take_index",
    "source_file", "sound_id", "group_id", "ogg_name", "mp3", "t_start", "t_end", "verdict",
    "notes",
    "clip_text", "splits", "takes_note", "whisper_transcript", "duration_s", "n_ids",
    "example_id", "avg_logprob", "no_speech_prob", "whisper_note", "source_row",
    "named_by",
    # --- cuts.csv (Hila's per-id sheet record) ---
    "sheet_id", "sheet_speech", "sheet_category", "words", "overlap_with_original",
    "vorbis", "vorbis_note", "left_vanilla", "vanilla_reason", "correction_evidence",
    # --- slots.csv (the slot table: the canonical/semantic record per slot) ---
    # NOTE: the history columns old_source_file/old_t_start/old_t_end/old_clip_text/
    # removed_reason/removed_date were pruned — they were always empty once no slot
    # carries status=="removed", so they carried no information (see test_vo_schema).
    "slot_category", "slot_event_ids", "slot_clip_text", "uses", "event_note", "score",
    "rationale", "status",
    # --- reference_audio_inventory.csv + transcripts.csv (audio provenance, per PCM/MP3 row) ---
    "archive", "archive_folder", "member_path", "uncompressed_bytes",
    "fmt", "rate_hz", "channels", "audio_duration_s", "engine",
    "transcript_bank", "whisper_draft_note",
    # --- sheets (community sheet record: carried on the kind=sheet row only) ---
    "sheet_note", "sheet_needs_review",
]

#: `kind=id` — one row per voice-line id, the unit a `.stream` build writes and the unit a
#: BeardLib pack covers by group. `kind=sheet` — a community-sheet row whose id no pack ships
#: (kept for reference, never built from): `stream_id` is the id, everything else is blank.
#: `kind=slot`/`callout` — one row per BeardLib take, for the
#: groups a pack ships that no numeric id reaches (Rust's direct callouts): `stream_id` is
#: blank. See D151 for the slot/callout rename of the pre-2026-12 `clip` kind.
KINDS = {"id", "slot", "callout", "sheet"}

#: `state` values that mean the id ships the pack's audio (route says how)
SHIPPING_STATES = {
    "shipped (.stream)": "stream",
    "shipped (BeardLib)": "beardlib",
    "fallback (Vorbis hybrid; no ADPCM .stream)": "hybrid",
    "shipped (.stream, mission bank)": "stream",
}


def bank_of(bank: str) -> str:
    """The ledger's `bank` value for a config bank: the last folder (`.../regular_vox`)."""
    return bank.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


#: the heisters whose takes a rig owns (`big_table_<heister>.csv`); the others are references only
PACK_HEISTERS = ("Hila", "Rust")


def read_ledger(path: Path) -> list[dict[str, str]]:
    """One ledger file, as rows. The header is checked against `FIELDS`."""
    if not path.is_file():
        raise SystemExit(f"missing ledger {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        rows = list(reader)
    if header != FIELDS:
        raise SystemExit(f"{path.name}: header is not the ledger schema.\n"
                         f"  have {header}\n  want {FIELDS}")
    if not rows:
        raise SystemExit(f"{path.name} has no rows")
    return rows


def write_ledger(path: Path, rows: list[dict[str, str]]) -> None:
    """Re-emit a ledger in `FIELDS` order — the one writer, so the header can never drift."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({f: r.get(f, "") for f in FIELDS})


def read_all(ledger_dir: Path) -> dict[str, list[dict[str, str]]]:
    """Every tracked ledger, keyed by heister."""
    out: dict[str, list[dict[str, str]]] = {"Hila": [], "Rust": []}
    for heister in out:
        out[heister] = read_ledger(ledger_dir / f"big_table_{heister.lower()}.csv")
    return out


def route_of(row: dict[str, str]) -> str:
    """The route cell if it is set, else the one its `state` implies."""
    if row.get("route"):
        return row["route"]
    return SHIPPING_STATES.get(row.get("state", ""), "")


def by_slot(rows: list[dict[str, str]], slot: str) -> list[dict[str, str]]:
    return [r for r in rows if r["category"] == slot]


def first(rows: list[dict[str, str]], **match: str) -> dict[str, str] | None:
    for r in rows:
        if all(r.get(k, "") == v for k, v in match.items()):
            return r
    return None


#: the columns each retired `packs/` table carried, in order (what a reader of that table saw)
TAKES_FIELDS = {
    "regular_vox": [
        "slot", "kind", "take_index", "source_file", "t_start", "t_end", "splits", "cut_line",
        "clip_text", "note", "n_ids", "example_id", "duration_s", "whisper_transcript",
        "avg_logprob", "no_speech_prob", "verdict", "whisper_note"],
    "robbers_mission_gen": [
        "slot", "kind", "take_index", "source_file", "t_start", "t_end", "splits", "cut_line",
        "clip_text", "note", "n_ids", "example_id", "duration_s", "whisper_transcript",
        "avg_logprob", "no_speech_prob", "verdict", "whisper_note"],
    "char_rust": [
        "slot", "kind", "take_index", "source_file", "t_start", "t_end", "splits", "cut_line",
        "clip_text", "note", "n_ids", "example_id", "duration_s", "whisper_transcript",
        "avg_logprob", "no_speech_prob", "verdict", "whisper_note",
        "prefix", "sound_id", "group_id", "ogg_name", "event_ids"],
}
TAKES_FIELDS["char_rust_ids"] = ["slot", "id", "named_by"]
TAKES_FIELDS["mission_cuts"] = [
    "id", "hila_speech", "slot", "cut_line", "left_vanilla", "vanilla_reason"]


def as_takes_table(rows: list[dict[str, str]], bank: str) -> list[dict[str, str]]:
    """The ledger's rows for one bank, in the retired takes-table shape.

    D151 dropped `packs/`; this is the projection that keeps the older tooling (the Whisper
    verifier, the schema tests, the mapper) working off the ledger instead.

    * A BeardLib bank's takes *are* its clip rows (`kind` `slot`/`callout`), one row per take.
      Its id rows only restate the take the group deals, with `;`-joined pools, so they are
      skipped.
    * An id-keyed bank projects its id rows, one per (slot, take).
    * The mission bank also voices eight shared slots out of the primary bank's pool; those are
      the primary table's rows, not the mission table's, so they are left out here (they are the
      rows that carry no `source_row`, i.e. no mission take of their own).
    """
    clips = [r for r in rows
             if r.get("bank") == bank and r["kind"] in ("slot", "callout")]
    id_rows = [r for r in rows
               if r.get("bank") == bank and r["kind"] == "id" and r.get("take_index")]
    projected = clips or id_rows
    if bank == "robbers_mission_gen":
        # the mission bank's pool is its `mission_takes` rows again: the clip rows say what ships,
        # the id rows that borrowed a primary-bank pool carry no take of their own
        projected = [r for r in rows
                     if r.get("bank") == bank and r.get("take_index")
                     and (r.get("source_row") or "").split("|")[0] == "mission_takes.csv"]
    if bank == "char_rust_ids":
        return [{"slot": r["category"], "id": r["stream_id"], "named_by": r["named_by"]}
                for r in rows if r["bank"] == "char_rust" and r["stream_id"]]
    if bank == "mission_cuts":
        # the shipped mission ids — the kind=sheet rows ship nothing and stay in the ledger
        return [{"id": r["stream_id"], "hila_speech": r["community_line"],
                 "slot": r["category"], "cut_line": r["cut_line"],
                 "left_vanilla": ("true" if r["state"] == "left vanilla (unwritten)" else "false"),
                 "vanilla_reason": (r["notes"] if r["state"] == "left vanilla (unwritten)"
                                    else "")}
                for r in rows
                if r["bank"] == "robbers_mission_gen" and r["stream_id"]
                and r["kind"] == "id"]
    out: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for r in projected:
        kind = r["kind"] if r["kind"] in ("slot", "callout") else "slot"
        if (r["category"], r["take_index"], kind) in seen:
            continue
        seen.add((r["category"], r["take_index"], kind))
        out.append({
            "slot": r["category"], "kind": kind, "take_index": r["take_index"],
            "source_file": r["source_file"] or r["mp3"], "t_start": r["t_start"],
            "t_end": r["t_end"], "splits": r["splits"], "cut_line": r["cut_line"],
            "clip_text": r["clip_text"], "note": r["takes_note"],
            "n_ids": r["n_ids"], "example_id": r["example_id"], "duration_s": r["duration_s"],
            "whisper_transcript": r["whisper_transcript"], "avg_logprob": r["avg_logprob"],
            "no_speech_prob": r["no_speech_prob"], "verdict": r["verdict"],
            "whisper_note": r["whisper_note"], "prefix": r["prefix"],
            "sound_id": r["sound_id"], "group_id": r["group_id"], "ogg_name": r["ogg_name"],
            "event_ids": r["event_ids"],
        })
    return out


def pack_takes(table_path: Path) -> dict[str, list[dict[str, str]]]:
    """A takes table as slot -> takes in `take_index` order (the metadata the ledger omits)."""
    with table_path.open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("slot")]
    out: dict[str, list[dict[str, str]]] = {}
    for r in rows:
        out.setdefault(r["slot"], []).append(r)
    for slot, takes in out.items():
        takes.sort(key=lambda t: int(t["take_index"]))
        if [int(t["take_index"]) for t in takes] != list(range(1, len(takes) + 1)):
            raise SystemExit(f"{table_path.name}: take_index gap for {slot!r}")
    return out


# ---------------------------------------------------------------------------
# D151: the ledger carries the take-level metadata, so nothing reads `packs/`
# ---------------------------------------------------------------------------

#: the first take of a pool states `takes_note` (a BeardLib clip row states its own), so the
#: pool meta a builder needs is taken from `source_row == "<table>|<slot>|1"`
def pool_meta(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    """slot -> its take-1 row, which carries the pool-level columns (`takes_note`, `n_ids`, ...)."""
    out: dict[str, dict[str, str]] = {}
    for r in rows:
        if r.get("take_index") and r["take_index"] == "1" and r.get("category"):
            out.setdefault(r["category"], r)
    return out


def takes_of(rows: list[dict[str, str]], slot: str) -> list[dict[str, str]]:
    """One slot's takes, in `take_index` order, as the builders' take dicts.

    The keys are the ones the old `packs/*/takes.csv` rows carried, so a builder's call site does
    not change: `source_file`, `t_start`, `t_end`, `splits`, `clip_text`, `note`, `verdict` and the
    Whisper evidence columns that were only ever recorded, never built from.
    """
    out = []
    seen: set[str] = set()
    for r in rows:
        if r.get("category") != slot or not r.get("take_index"):
            continue
        if not (r.get("source_file") or r.get("mp3")):
            # an id row can name its slot's take number without the ledger recording the clip on
            # *that* bank: Hila's mission bank falls back to the main bank's pool for the 8 slots
            # it does not voice itself, and names their takes in `take_index` only
            continue
        if r["take_index"] in seen:
            continue  # an id row repeats its slot's take; one row per take is the pool
        seen.add(r["take_index"])
        out.append({
            "slot": slot,
            "take_index": r["take_index"],
            "source_file": r.get("source_file", "") or r.get("mp3", ""),
            # the source the build cuts from (`mp3` is the takes table's own column name for it)
            "source_ogg": r.get("mp3", "") or r.get("source_file", ""),
            "t_start": r.get("t_start", ""),
            "t_end": r.get("t_end", ""),
            "splits": r.get("splits", ""),
            "cut_line": r.get("cut_line", ""),
            "clip_text": r.get("clip_text", ""),
            "note": r.get("takes_note", ""),
            "verdict": r.get("verdict", ""),
            "duration_s": r.get("duration_s", ""),
            "n_ids": r.get("n_ids", ""),
            "whisper_transcript": r.get("whisper_transcript", ""),
            "whisper_note": r.get("whisper_note", ""),
        })
    out.sort(key=lambda t: int(t["take_index"]))
    return out


def pools(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """slot -> takes, for every slot the given rows voice (a builder's `by_slot`).

    A clip row and an id row can both name the same take (Hila's mission bank keeps a clip row per
    take next to the ids that deal them), so a slot's pool is deduped on `take_index` — the ledger
    says the same thing twice and that is not a second take.
    """
    out: dict[str, list[dict[str, str]]] = {}
    for r in rows:
        if r.get("category") and r.get("take_index"):
            out.setdefault(r["category"], [])
    for slot in out:
        out[slot] = takes_of(rows, slot)
    for slot, takes in out.items():
        got = [int(t["take_index"]) for t in takes]
        if got != list(range(1, len(takes) + 1)):
            raise SystemExit(f"ledger: take_index gap for {slot!r}: {got}")
    return out


def callout_pools(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """The `kind == "clip"` rows' pools: a BeardLib group no numeric id reaches."""
    return pools([r for r in rows if r.get("kind") == "clip"])
