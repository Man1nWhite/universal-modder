"""The per-heister ledgers are the build input: one row per (bank, id), one line per pack.

`voice_lines_vox/big_table_<heister>.csv` is the one tracked ledger per kept heister:
read back here by the pack builders (`vo.stream`, `vo.beardlib`). It answers,
for every voice-line id in every bank a pack touches, three questions:

* **what plays** — the take that id deals (`take_index` + `source_file` + `t_start`/`t_end`),
  or that it stays vanilla (`state`), and why;
* **how it ships** — the route (`route`: `stream` = id-keyed Wwise file,
  `beardlib` = Ogg + event redirect, `hybrid` = BeardLib fallback for a Vorbis id,
  blank = nothing ships) plus the BeardLib names (`prefix`, `sound_id`, `group_id`,
  `ogg_name`) and the `event_ids` the group redirects;
* **which clip it is** — `intent` + `cut_line` + `category` (the slot), and for a
  `.stream` id the source `source_file` from the takes table.

The ledger is deliberately flat and denormalized, and is the **only** build input: the
take-level metadata a rig needs (the source wording, its ASR evidence, the trim window)
is carried here too, so nothing reads a takes or cut table to build a
pack. The five ledgers replaced the per-take `shared/` tables in 2026-12; `shared/` is removed
and nothing reads it. The community-sheet rows (`kind=sheet`: no audio, no take, no slot —
the line and the note) moved out of the ledgers into the side file
`references/sheets/community_inventory.csv`, one row per kept sheet line.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

FIELDS = [
    # --- identity: what the row is ---
    "heister", "kind", "bank", "stream_id", "category", "intent",
    # --- the words: what is said (left of the fold, the read) ---
    "pack_line", "cut_line", "whisper_line", "community_line", "clip_text", "whisper_transcript",
    # --- shipping/binding: where the line goes ---
    "state", "route", "event_ids", "prefix", "sound_id", "group_id", "ogg_name",
    "take_index", "left_vanilla", "vorbis",
    # --- decisions: why it is so ---
    "notes", "takes_note", "whisper_note",
    # --- provenance: where the record came from ---
    "ref", "engine", "transcript_bank", "whisper_draft_note", "fmt",
    "sheet_id", "sheet_text", "named_by", "source_row", "slot_event_ids",
    # --- files + numbers: the evidence, deliberately far right ---
    "source_file", "t_start", "t_end", "duration_s", "verdict",
    "avg_logprob", "no_speech_prob", "audio_duration_s", "rate_hz",
    "uncompressed_bytes", "overlap_with_original", "n_ids", "example_id", "member_path",
]

#: the community-sheet rows moved out of the ledgers into this side file (one row per
#: kept sheet line): `references/sheets/community_inventory.csv`
SHEET_FIELDS = ["heister", "bank", "stream_id", "community_line", "sheet_note",
                "sheet_needs_review"]


def folded(row: dict[str, str], label: str) -> str:
    """The `<label>: <value>` segment a dropped column left behind in `notes`.

    The cuts-era columns (`rationale`, `event_note`, `vorbis_note`, `correction_evidence`,
    `sheet_needs_review`) were folded into `notes` as labelled ` | `-separated segments;
    this reads one back (empty when the row never had it).
    """
    prefix = f"{label}: "
    for part in (row.get("notes") or "").split(" | "):
        if part.startswith(prefix):
            return part[len(prefix):]
    return ""


def sheet_parts(text: str) -> tuple[str, str, str]:
    """Split a `sheet_text` cell into (speech, category, note).

    The cell joins the non-empty of the three with ` | ` in that fixed order. The data
    keeps the invariant this relies on: a row either carries speech+category together
    (Hila's per-id sheet record) or the note alone (a one-line sheet citation) — never a
    mix of speech and note without the category.
    """
    parts = (text or "").split(" | ")
    if len(parts) == 1:
        return "", "", parts[0]
    speech = parts[0]
    category = parts[1]
    note = parts[2] if len(parts) > 2 else ""
    return speech, category, note

#: `kind=id` — one row per voice-line id, the unit a `.stream` build writes and the unit a
#: BeardLib pack covers by group. `kind=slot`/`callout` — one row per BeardLib take, for the
#: groups a pack ships that no numeric id reaches (Rust's direct callouts): `stream_id` is
#: blank. See D151 for the slot/callout rename of the pre-2026-12 `clip` kind.
#: (`kind=sheet` rows left the ledgers for `references/sheets/community_inventory.csv`.)
KINDS = {"id", "slot", "callout"}

#: `state` values that mean the id ships the pack's audio (route says how)
SHIPPING_STATES = {
    "shipped (.stream)": "stream",
    "shipped (BeardLib)": "beardlib",
    "fallback (Vorbis hybrid; no ADPCM .stream)": "hybrid",
    "shipped (.stream, mission bank)": "stream",
}

#: every `state` value the ledgers use (closed set: a new state must be declared here)
VALID_STATES = {
    "",
    "reference bank (no pack)",
    "shipped (.stream)",
    "shipped (BeardLib)",
    "mapped, no take (vanilla audio)",
    "left vanilla (unwritten)",
    "shipped (.stream, mission bank)",
    "recorded (id-keyed bank; the ids carry it)",
    "fallback (Vorbis hybrid; no ADPCM .stream)",
    "event-less (unshipped)",
    "recorded (no event, unshipped)",
    "recorded (stream take pool)",
}

VALID_ROUTES = {"", "stream", "beardlib", "hybrid"}
VALID_BOOL = {"true", "false"}

#: `engine` — who produced the row's transcript (closed set: `manual` = the Arivus pack's
#: purpose-authored takes, whose text is the pack's own rather than an ASR draft)
ENGINES = ("faster-whisper small (ct2 int8, en)",
           "faster-whisper small (ct2 int8, ru)",
           "manual")

#: per-take Whisper verdict tokens (a pooled row joins several with '; ')
VALID_VERDICTS = {
    "MATCH", "CONTAINS", "HOMOPHONE", "PARTIAL",
    "DIFFERS", "NO-SPEECH", "TRANSCRIBED-INTENT", "TRANSCRIBED-NEW",
}

#: the five kept heisters, one ledger each
ALL_HEISTERS = ("Clover", "Hila", "Hoxton", "Rust", "Sydney")


def bank_of(bank: str) -> str:
    """The ledger's `bank` value for a config bank: the last folder (`.../regular_vox`)."""
    return bank.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


#: the heisters whose takes a rig owns (`big_table_<heister>.csv`); the others are references only
PACK_HEISTERS = ("Hila", "Hoxton", "Rust")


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


def ledger_path_for(heister: str, ledger_dir: Path) -> Path:
    """The ledger file for one heister (case-insensitive name)."""
    return ledger_dir / f"big_table_{heister.lower()}.csv"


def read_heister(heister: str, ledger_dir: Path) -> list[dict[str, str]]:
    """One heister's ledger rows."""
    return read_ledger(ledger_path_for(heister, ledger_dir))


def read_all(ledger_dir: Path) -> dict[str, list[dict[str, str]]]:
    """Every tracked ledger, keyed by heister."""
    out: dict[str, list[dict[str, str]]] = {"Hila": [], "Rust": []}
    for heister in out:
        out[heister] = read_ledger(ledger_dir / f"big_table_{heister.lower()}.csv")
    return out


def read_all_ledgers(ledger_dir: Path) -> dict[str, list[dict[str, str]]]:
    """All five kept-heister ledgers, keyed by heister."""
    return {h: read_heister(h, ledger_dir) for h in ALL_HEISTERS}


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
             if r.get("bank") == bank and r["kind"] in ("slot", "callout")
             and r.get("state") != "recorded (stream take pool)"]
    id_rows = [r for r in rows
               if r.get("bank") == bank and r["kind"] == "id" and r.get("take_index")]
    # A BeardLib pack's takes are its shipped clip rows. An id-keyed pack instead
    # carries the exact take deal on each id row; retained clip rows are inventory.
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
        # the shipped mission ids — Hila's table; no other heister's ledger feeds this
        # projection (the community-sheet rows live in references/sheets/)
        return [{"id": r["stream_id"], "hila_speech": r["community_line"],
                 "slot": r["category"], "cut_line": r["cut_line"],
                 "left_vanilla": ("true" if r["state"] == "left vanilla (unwritten)" else "false"),
                 "vanilla_reason": (r["notes"] if r["state"] == "left vanilla (unwritten)"
                                    else "")}
                for r in rows
                if r["heister"] == "Hila" and r["bank"] == "robbers_mission_gen"
                and r["stream_id"]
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
            "source_file": r["source_file"], "t_start": r["t_start"],
            "t_end": r["t_end"], "splits": r.get("splits", ""), "cut_line": r["cut_line"],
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
        if not r.get("source_file"):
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
            "source_file": r["source_file"],
            # the source the build cuts from
            "source_ogg": r["source_file"],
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
    """The `kind == slot/callout` rows' pools: BeardLib groups no numeric id reaches."""
    return pools([r for r in rows if r.get("kind") in ("slot", "callout")])


# ---------------------------------------------------------------------------
# Validation (quality/processing gate)
# ---------------------------------------------------------------------------

def _is_float(s: str) -> bool:
    try:
        float(s)
        return True
    except (TypeError, ValueError):
        return False


def _is_int(s: str) -> bool:
    try:
        int(s)
        return True
    except (TypeError, ValueError):
        return False


def _split_pooled(s: str) -> list[str]:
    """A '; '-joined pooled field -> parts (single value -> one-item list)."""
    return s.split("; ") if "; " in s else [s]


def validate_rows(rows: list[dict[str, str]], *, name: str = "") -> list[str]:
    """Row-level invariants for a ledger. Returns a list of error strings (empty = ok)."""
    errs: list[str] = []
    label = f"{name}: " if name else ""
    seen_ids: set[tuple[str, str]] = set()

    for i, r in enumerate(rows, 2):  # 1 = header
        where = f"{label}row {i} (bank={r.get('bank','?')}, kind={r.get('kind','?')}, id={r.get('stream_id','?')}, cat={r.get('category','?')})"

        # unknown columns / missing columns
        extra = set(r.keys()) - set(FIELDS) - {None}
        missing = set(FIELDS) - set(r.keys())
        if extra:
            errs.append(f"{where}: unexpected columns {sorted(extra)}")
        if missing:
            errs.append(f"{where}: missing columns {sorted(missing)}")
        if None in r:
            errs.append(f"{where}: extra unnamed columns")

        kind = r.get("kind", "")
        if kind not in KINDS:
            errs.append(f"{where}: unknown kind {kind!r}")
            continue

        state = r.get("state", "")
        route = r.get("route", "")
        if state not in VALID_STATES:
            errs.append(f"{where}: unknown state {state!r}")
        if route not in VALID_ROUTES:
            errs.append(f"{where}: unknown route {route!r}")

        # route/state consistency
        expected_route = SHIPPING_STATES.get(state, "")
        if expected_route and route != expected_route:
            errs.append(f"{where}: state {state!r} requires route {expected_route!r}, got {route!r}")
        if route and not expected_route:
            errs.append(f"{where}: route {route!r} but state {state!r} is not a shipping state")
        if not route and expected_route:
            errs.append(f"{where}: shipping state {state!r} but route is empty")

        # id/stream_id shape
        sid = r.get("stream_id", "")
        if kind == "id":
            if not sid.isdigit():
                errs.append(f"{where}: kind=id requires numeric stream_id")
            else:
                key = (r.get("bank", ""), sid)
                if key in seen_ids:
                    errs.append(f"{where}: duplicate (bank, stream_id) {key!r}")
                seen_ids.add(key)
        else:  # slot/callout
            if sid:
                errs.append(f"{where}: kind={kind} must not have stream_id")

        # booleans
        for col in ("vorbis", "left_vanilla"):
            v = r.get(col, "")
            if v and v not in VALID_BOOL:
                errs.append(f"{where}: {col} must be true/false, got {v!r}")

        # transcript engine
        eng = r.get("engine", "")
        if eng and eng not in ENGINES:
            errs.append(f"{where}: unknown engine {eng!r}")

        # verdict(s)
        verdict = r.get("verdict", "")
        if verdict:
            parts = _split_pooled(verdict)
            bad = [p for p in parts if p not in VALID_VERDICTS]
            if bad:
                errs.append(f"{where}: invalid verdict token(s) {bad!r}")

        # take_index
        ti = r.get("take_index", "")
        if ti and (not ti.isdigit() or int(ti) < 1):
            errs.append(f"{where}: take_index must be a positive integer, got {ti!r}")

        # t_start/t_end
        ts, te = r.get("t_start", ""), r.get("t_end", "")
        if bool(ts) != bool(te):
            errs.append(f"{where}: t_start/t_end must be both set or both empty")
        if ts and te:
            ts_parts, te_parts = _split_pooled(ts), _split_pooled(te)
            if not all(_is_float(x) for x in ts_parts):
                errs.append(f"{where}: non-numeric t_start {ts!r}")
            if not all(_is_float(x) for x in te_parts):
                errs.append(f"{where}: non-numeric t_end {te!r}")
            if len(ts_parts) != len(te_parts):
                errs.append(f"{where}: t_start/t_end part count mismatch")
            else:
                for a, b in zip(ts_parts, te_parts):
                    if _is_float(a) and _is_float(b) and float(a) >= float(b):
                        errs.append(f"{where}: t_start >= t_end ({a} >= {b})")

        # pooled-field consistency (the id rows that pooled t_start/t_end/verdict are
        # single-valued since the take mirrors moved to the take rows)
        pooled_cols = {"verdict": _split_pooled(verdict) if verdict else [],
                       "t_start": _split_pooled(ts) if ts else [],
                       "t_end": _split_pooled(te) if te else []}
        pooled_counts = {k: len(v) for k, v in pooled_cols.items() if ";" in ("; ".join(v)) and len(v) > 1}
        if pooled_counts:
            # when any is pooled, all present pooled fields must agree on count
            counts = set(pooled_counts.values())
            if len(counts) > 1:
                detail = ", ".join(f"{k}={n}" for k, n in sorted(pooled_counts.items()))
                errs.append(f"{where}: pooled field part counts disagree: {detail}")
            else:
                n = next(iter(counts))
                for k, parts in pooled_cols.items():
                    if parts and len(parts) != n:
                        errs.append(f"{where}: {k} has {len(parts)} part(s) but pooled fields have {n}")

        # kind-specific invariants
        if kind in ("slot", "callout"):
            if not r.get("category"):
                errs.append(f"{where}: kind={kind} must have category")
            if not r.get("take_index"):
                errs.append(f"{where}: kind={kind} must have take_index")
            if not r.get("source_file"):
                errs.append(f"{where}: kind={kind} must have source_file")

        if kind == "id" and state in SHIPPING_STATES:
            if not r.get("category"):
                errs.append(f"{where}: shipped id row must have category")
            if not r.get("intent"):
                errs.append(f"{where}: shipped id row must have intent")
            if not r.get("take_index"):
                errs.append(f"{where}: shipped id row must have take_index")
            if not r.get("source_file"):
                errs.append(f"{where}: shipped id row must have source_file")
            if not r.get("pack_line"):
                errs.append(f"{where}: shipped id row must have pack_line")

        # one token per row (D161): `intent` is a total column, never an empty cell. A row with no
        # upstream category — Clover's, Arivus's and Geralt's mission-bank ids, Arivus's eight
        # ambiguous lines, Sydney's unmapped labels — carries `unclassified`, the vocabulary's own
        # token for "upstream gives no category at all", so a blank never has to be read as
        # "not decided yet".
        if not (r.get("intent") or "").strip():
            errs.append(f"{where}: every row carries an intent (`unclassified` when no category)")
        elif r["intent"].strip() == "unclassified" and (r.get("category") or "").strip():
            errs.append(f"{where}: `unclassified` is the no-category token, but this row has "
                        f"category {r['category']!r}")

        # numeric fields (when present)
        for col in ("n_ids", "uncompressed_bytes", "rate_hz"):
            v = r.get(col, "")
            if v and (not v.lstrip("-").isdigit()):
                errs.append(f"{where}: {col} must be integer, got {v!r}")
        for col in ("duration_s", "avg_logprob", "no_speech_prob", "audio_duration_s", "overlap_with_original"):
            v = r.get(col, "")
            if v and not _is_float(v):
                errs.append(f"{where}: {col} must be numeric, got {v!r}")
        # no_speech_prob range when present
        nsp = r.get("no_speech_prob", "")
        if nsp and _is_float(nsp):
            fv = float(nsp)
            if not (0.0 <= fv <= 1.0):
                errs.append(f"{where}: no_speech_prob out of range: {nsp!r}")

        # overlap range when present
        ov = r.get("overlap_with_original", "")
        if ov and _is_float(ov):
            fv = float(ov)
            if not (0.0 <= fv <= 1.0):
                errs.append(f"{where}: overlap_with_original out of range: {ov!r}")

        # whitespace hygiene
        for col, v in r.items():
            if v is None:
                continue
            if v != v.strip():
                errs.append(f"{where}: {col} has leading/trailing whitespace")
            if "\t" in v or "\r" in v or "\n" in v:
                errs.append(f"{where}: {col} contains tab/CR/LF")

    return errs


def validate_ledger(path: Path) -> list[str]:
    """Read and validate one ledger file."""
    try:
        rows = read_ledger(path)
    except SystemExit as e:
        return [str(e)]
    errs = validate_rows(rows, name=path.name)
    # file-level checks
    with path.open("rb") as f:
        raw = f.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        errs.append(f"{path.name}: UTF-8 BOM")
    if b"\r" in raw:
        errs.append(f"{path.name}: contains CR/CRLF line endings")
    if raw and not raw.endswith(b"\n"):
        errs.append(f"{path.name}: missing trailing newline")
    return errs


def validate_all(ledger_dir: Path, *, heisters: tuple[str, ...] = ALL_HEISTERS) -> dict[str, list[str]]:
    """Validate all ledgers; returns {filename: [errors]} for files with errors."""
    problems: dict[str, list[str]] = {}
    for h in heisters:
        path = ledger_path_for(h, ledger_dir)
        errs = validate_ledger(path)
        if errs:
            problems[path.name] = errs
    return problems


def _cli(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="Validate voice_lines_vox ledgers.")
    p.add_argument("--check", action="store_true", help="validate all ledgers (default action)")
    p.add_argument("--dir", type=Path, default=Path("voice_lines_vox"),
                   help="ledger directory (default: voice_lines_vox)")
    p.add_argument("--heister", action="append", choices=[h.lower() for h in ALL_HEISTERS],
                   help="validate only this heister (repeatable)")
    args = p.parse_args(argv)
    heisters = tuple(h.capitalize() for h in args.heister) if args.heister else ALL_HEISTERS
    # normalize capitalization to match ALL_HEISTERS
    norm = []
    for h in heisters:
        match = next((a for a in ALL_HEISTERS if a.lower() == h.lower()), None)
        if match is None:
            print(f"unknown heister: {h}", file=sys.stderr)
            return 2
        norm.append(match)
    heisters = tuple(norm)

    total_rows = 0
    problems = {}
    for h in heisters:
        path = ledger_path_for(h, args.dir)
        try:
            rows = read_ledger(path)
        except SystemExit as exc:
            problems[path.name] = [str(exc)]
            print(f"FAIL  {path.name}: {exc}")
            continue
        errs = validate_rows(rows, name=path.name)
        # file-level checks
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errs.append(f"{path.name}: UTF-8 BOM")
        if b"\r" in raw:
            errs.append(f"{path.name}: contains CR/CRLF line endings")
        if raw and not raw.endswith(b"\n"):
            errs.append(f"{path.name}: missing trailing newline")
        total_rows += len(rows)
        if errs:
            problems[path.name] = errs
            print(f"FAIL  {path.name}: {len(errs)} error(s)")
            for err in errs[:20]:
                print(f"  - {err}")
            if len(errs) > 20:
                print(f"  ... and {len(errs) - 20} more")
        else:
            print(f"OK    {path.name} ({len(rows)} rows)")

    if problems:
        print(f"\n{len(problems)} file(s) failed validation ({total_rows} rows checked).")
        return 1
    print(f"\nAll {len(heisters)} ledgers valid ({total_rows} rows).")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
