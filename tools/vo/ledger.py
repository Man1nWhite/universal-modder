"""The voice-line tables are the build input: two files, one row each, joined by `row_id`.

`voice_lines_vox/voices.csv` is the operational table an agent (or a builder) always
reads: identity, decisions and the words, in 20 columns ordered so the first eight
answer *what is this line, what is it for, what happens to it* before anything technical.
`voice_lines_vox/voice_details.csv` holds the technical evidence — the original `state`,
audio properties, Whisper diagnostics, provenance, the original notes — and never
changes the interpretation of `voices.csv` without a flag in it. Both files carry the
same rows in the same order; `row_id` (the last column of each) is the join key and is
derived from the row's own content.

`read_ledger()` joins the two files back into one flat row per record — the `FIELDS`
shape the pack builders (`vo.stream`, `vo.beardlib`) have always consumed — so the
builders answer, for every voice-line id in every bank a pack touches, three questions:

* **what plays** — the take that id deals (`take_index` + `source_file` + `t_start`/`t_end`),
  or that it stays vanilla (`state`), and why;
* **how it ships** — the route (`route`: `stream` = id-keyed Wwise file,
  `beardlib` = Ogg + event redirect, `hybrid` = BeardLib fallback for a Vorbis id,
  blank = nothing ships) plus the BeardLib names (`prefix`, `sound_id`, `group_id`,
  `ogg_name`) and the `event_ids` the group redirects;
* **which clip it is** — `intent` + `cut_line` + `category` (the slot), and for a
  `.stream` id the source `source_file` from the takes table.

Three columns on `voices.csv` are *derived* from the row's own data by
`derive_agent_fields()` and validated on every check: `status` (the controlled
replacement vocabulary), `redirect_to` (the slot a `redirect` row is covered through,
confirmed against the shipped rows' `event_ids`) and `review` (a terse, actionable
flag; the unabridged notes stay in `voice_details.csv`). Re-derive after editing
`state`, `notes`, the lines or the routing with `python3 tools/vo/ledger.py --refresh`.

History: the five per-heister `big_table_<heister>.csv` ledgers (49 columns each,
D145/D151) were split into these two tables for agent consumption (D158); the
`shared/` tables they replaced are removed, and the community-sheet rows
(`kind=sheet`) live in `references/sheets/community_inventory.csv`.
"""
from __future__ import annotations

import csv
import difflib
import re
import sys
from pathlib import Path

#: the joined row shape `read_ledger()` returns: every data column of both tables (the
#: three identity columns appear once). The three derived `voices.csv` cells and
#: `row_id` ride along as extra keys; `FIELDS` itself is the builders' 49-column contract.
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

#: `voices.csv` — the operational half: 1–8 identity and decisions, 9–12 dialogue and
#: audio, 13–20 technical implementation, then `row_id` (the join key, last in both files).
VOICES_FIELDS = [
    "heister", "bank", "stream_id", "intent", "category", "status", "redirect_to",
    "review", "community_line", "whisper_line", "pack_line", "audio_duration_s",
    "route", "prefix", "group_id", "sound_id", "take_index", "ogg_name",
    "slot_event_ids", "event_ids", "row_id",
]

#: `voice_details.csv` — the evidence half, grouped identity / original state / audio /
#: ASR / provenance / documentation / original notes / segmentation / extra transcripts /
#: validation, then `row_id`. Never read it to decide what a line *is*.
DETAILS_FIELDS = [
    "heister", "bank", "stream_id", "kind",
    "state", "left_vanilla", "vorbis",
    "fmt", "rate_hz", "uncompressed_bytes", "member_path",
    "engine", "transcript_bank", "avg_logprob", "no_speech_prob", "whisper_draft_note",
    "ref", "source_file", "source_row", "named_by",
    "sheet_id", "sheet_text",
    "notes", "takes_note", "whisper_note",
    "t_start", "t_end", "duration_s", "cut_line",
    "clip_text", "whisper_transcript",
    "verdict", "overlap_with_original", "n_ids", "example_id",
    "row_id",
]

VOICES_NAME = "voices.csv"
DETAILS_NAME = "voice_details.csv"

#: the joined-row keys that are not columns of `FIELDS`: three derived `voices.csv`
#: cells plus the join key both tables carry
DERIVED_FIELDS = ("status", "redirect_to", "review", "row_id")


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

#: the controlled `status` vocabulary on `voices.csv` (D158): one word for the
#: operational truth of a row, so an agent never parses a rationale to learn it
VALID_STATUSES = {"reference", "shipped", "redirect", "missing_take", "no_event",
                  "vanilla", "pending", "unknown"}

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


#: the heisters whose takes a rig owns (their rows live in `voices.csv`); the others are
#: references only
PACK_HEISTERS = ("Hila", "Hoxton", "Rust")


def voices_path(ledger_dir: Path) -> Path:
    """The operational table in a ledger directory (its details half sits beside it)."""
    return ledger_dir / VOICES_NAME


def row_id_of(row: dict[str, str]) -> str:
    """The content-derived join key both tables carry as their last column.

    `kind=id` rows are keyed by their stream id; a `slot`/`callout` take row has no
    stream id, so it is keyed by the take it is. Stable under row reordering and
    under edits to any other column.
    """
    kind = row.get("kind") or "id"
    base = f"{kind}:{row.get('heister', '')}:{row.get('bank', '')}"
    if kind == "id":
        return f"{base}:{row.get('stream_id', '')}"
    return f"{base}:{row.get('category', '')}:{row.get('take_index', '')}"


def _asr_norm(text: str) -> str:
    """Case/punctuation-folded text for comparing a community line to a Whisper draft."""
    t = re.sub(r"\([^)]*\)", " ", text or "")
    t = t.lower().replace("'", "").replace("\u2019", "")
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _trim_words(value: str, limit: int = 30) -> str:
    """A line quoted inside `review`: surrounding punctuation off, hard length cap."""
    v = (value or "").strip().strip(".,!?;:\u2026").strip()
    return v if len(v) <= limit else v[: limit - 1] + "\u2026"


def derive_review(row: dict[str, str]) -> str:
    """The terse, actionable `review` cell for one row (D158).

    Only problems an agent must not miss become tags; the unabridged rationale stays
    in `voice_details.csv`'s `notes`. Empty when there is nothing actionable.
    """
    notes = row.get("notes") or ""
    tags: list[str] = []

    # name spelled two ways upstream (docx vs community CSV) — one flag, not two
    docx_name = re.search(r'docx says "([^"]+)"', notes)
    csv_name = re.search(r'community CSV says "([^"]+)"', notes)
    name_conflict = docx_name is not None and csv_name is not None
    if docx_name and csv_name:
        tags.append(f"name_conflict: {docx_name.group(1)} vs {csv_name.group(1)}; listen to audio")

    m = re.search(r"docx mislabeled with (\d+)", notes)
    if m:
        tags.append(f"docx_id_mismatch: {m.group(1)}; audio checked")

    m = re.search(r'upstream sheet had "([^"]+)"', notes)
    if m:
        old = _trim_words(m.group(1), 20)
        line = (row.get("community_line") or "").strip() or (row.get("whisper_line") or "").strip()
        first = line.split()[0] if line.split() else ""
        tail = "; audio checked" if re.search(r"primary audio|confirmed in primary", notes) \
            else "; listen"
        tags.append(f"upstream_typo: {old} \u2192 {_trim_words(first, 20)}{tail}"
                    if first else f"upstream_typo: {old}{tail}")

    if row.get("intent") == "unclassified" or "unclassified upstream" in notes:
        tags.append("unclassified: missing upstream category")

    if "ambiguous" in notes and "vanilla line" in notes:
        tags.append("ambiguous: vanilla line unclassifiable")

    # a rationale that cites a Miranda artifact on a take the row itself records as Geralt's
    if re.search(r"Mira-[\w.]+\.mp3", notes) and "references/voice/Geralt" in (row.get("takes_note") or ""):
        tags.append("provenance_conflict: Mira rationale vs Geralt take")

    # community sheet vs Whisper draft disagree on the words (a name conflict already
    # flagged above is the same disagreement — do not say it twice)
    if not name_conflict:
        community, whisper = (row.get("community_line") or "").strip(), (row.get("whisper_line") or "").strip()
        if community and whisper:
            a, b = _asr_norm(community), _asr_norm(whisper)
            if a and b and a != b and difflib.SequenceMatcher(None, a, b).ratio() < 0.85:
                tags.append(f"asr_conflict: {_trim_words(whisper)} vs {_trim_words(community)}")

    m = re.search(r"sheet id (\d+): the sheet lists", notes)
    if "the sheet lacks" in notes:
        tags.append("sheet_conflict: id missing from sheet")
    elif m:
        tags.append(f"sheet_conflict: sheet lists {m.group(1)} twice")

    return "; ".join(tags)


def derive_agent_fields(rows: list[dict[str, str]]) -> None:
    """Fill `status`, `redirect_to` and `review` on every row, in place (D158).

    `status` comes from the row's own `state` plus, for a mapped id with no take,
    whether the shipped rows' `event_ids` actually cover its slot events — the
    routing configuration, not the prose. `redirect_to` names the slot whose shipped
    audio covers the row: the slot the notes record as reused when one ships, else
    the covering slot itself. Re-run after any edit to `state`, `notes`, the lines
    or the event routing (`python3 tools/vo/ledger.py --refresh`).
    """
    shipped_events: list[tuple[str, str, frozenset[str]]] = []
    shipped_cats: dict[str, set[str]] = {}
    shipped_id_takes: set[tuple[str, str, str]] = set()
    cat_id_states: dict[tuple[str, str], set[str]] = {}
    for r in rows:
        heister, state = r.get("heister", ""), r.get("state", "")
        category = r.get("category", "")
        if state in SHIPPING_STATES:
            if category:
                shipped_cats.setdefault(heister, set()).add(category)
            evs = frozenset(e for e in (r.get("event_ids") or "").split("|") if e)
            if evs:
                shipped_events.append((heister, category, evs))
            if r.get("kind") == "id" and r.get("take_index"):
                shipped_id_takes.add((heister, category, r["take_index"]))
        if r.get("kind") == "id" and category:
            cat_id_states.setdefault((heister, category), set()).add(state)

    for r in rows:
        state, category = r.get("state", ""), r.get("category", "")
        heister = r.get("heister", "")
        status, redirect = "unknown", ""
        if state in SHIPPING_STATES:
            status = "shipped"
        elif state == "reference bank (no pack)":
            status = "reference"
        elif state == "left vanilla (unwritten)":
            status = "vanilla"
        elif state in ("event-less (unshipped)", "recorded (no event, unshipped)"):
            status = "no_event"
        elif state == "mapped, no take (vanilla audio)":
            need = {e for e in (r.get("slot_event_ids") or "").split("|") if e}
            covering = {cat for sh, cat, sev in shipped_events
                        if sh == heister and need and need <= sev}
            if covering:
                status = "redirect"
                reuse = re.search(r"reuse of ([a-z0-9_.]+)", r.get("notes") or "")
                if reuse and reuse.group(1) in shipped_cats.get(heister, set()):
                    redirect = reuse.group(1)
                elif category in covering:
                    redirect = category
                else:
                    redirect = sorted(covering)[0]
            else:
                status = "missing_take"
        elif state in ("recorded (id-keyed bank; the ids carry it)",
                       "recorded (stream take pool)"):
            # a recorded take ships exactly when a shipped id deals it; otherwise the
            # slot's id rows say whether the non-shipment is a decision or a gap
            if (heister, category, r.get("take_index", "")) in shipped_id_takes:
                status = "shipped"
            else:
                id_states = cat_id_states.get((heister, category), set())
                status = ("vanilla" if id_states and id_states <= {"left vanilla (unwritten)"}
                          else "pending")
        r["status"], r["redirect_to"] = status, redirect
        r["review"] = derive_review(r)


def read_ledger(path: Path) -> list[dict[str, str]]:
    """`voices.csv` joined with its `voice_details.csv` into `FIELDS`-shaped rows.

    The join is `row_id` (the last column of both files); a row whose halves disagree
    on identity, or a file that is missing/stale beside the other, is an error — the
    two tables are one table split for reading, never two datasets.
    """
    if not path.is_file():
        raise SystemExit(f"missing ledger {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        voices = list(reader)
    if header != VOICES_FIELDS:
        raise SystemExit(f"{path.name}: header is not the ledger schema.\n"
                         f"  have {header}\n  want {VOICES_FIELDS}")
    if not voices:
        raise SystemExit(f"{path.name} has no rows")
    details_path = path.with_name(DETAILS_NAME)
    if not details_path.is_file():
        raise SystemExit(f"{path.name}: missing {DETAILS_NAME} beside it "
                         f"(the details half of the ledger)")
    with details_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        dheader = list(reader.fieldnames or [])
        details = list(reader)
    if dheader != DETAILS_FIELDS:
        raise SystemExit(f"{details_path.name}: header is not the ledger schema.\n"
                         f"  have {dheader}\n  want {DETAILS_FIELDS}")
    if len(details) != len(voices):
        raise SystemExit(f"{path.name}: {len(voices)} rows but "
                         f"{details_path.name} has {len(details)}")
    by_id: dict[str, dict[str, str]] = {}
    for d in details:
        rid = d.get("row_id", "")
        if not rid or rid in by_id:
            raise SystemExit(f"{details_path.name}: missing or duplicate row_id {rid!r}")
        by_id[rid] = d
    out: list[dict[str, str]] = []
    for v in voices:
        rid = v.get("row_id", "")
        detail: dict[str, str] | None = by_id.get(rid) if rid else None
        if detail is None:
            raise SystemExit(f"{path.name}: row_id {rid!r} has no {DETAILS_NAME} row")
        for field in ("heister", "bank", "stream_id"):
            if v.get(field, "") != detail.get(field, ""):
                raise SystemExit(f"{path.name}: row {rid}: {field} disagrees "
                                 f"between the two tables")
        by_id.pop(rid)
        out.append({**detail, **v})
    if by_id:
        raise SystemExit(f"{details_path.name}: row_id {next(iter(by_id))!r} "
                         f"has no {path.name} row")
    return out


def write_ledger(path: Path, rows: list[dict[str, str]]) -> None:
    """Split rows into `voices.csv` and `voice_details.csv` — the one writer.

    `row_id` is recomputed from every row's content (it is a key, not data); the
    derived `status`/`redirect_to`/`review` cells are written as they stand, so a
    `--refresh` (or a test) is what re-derives them.
    """
    details_path = path.with_name(DETAILS_NAME)

    def _emit(target: Path, fields: list[str]) -> None:
        with target.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n",
                               extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({field: (row_id_of(r) if field == "row_id"
                                    else r.get(field, ""))
                            for field in fields})

    _emit(path, VOICES_FIELDS)
    _emit(details_path, DETAILS_FIELDS)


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


def as_takes_table(rows: list[dict[str, str]], bank: str, *,
                   heister: str | None = None) -> list[dict[str, str]]:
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

    `heister` scopes the projection: `voice_lines_vox/voices.csv` holds every heister and
    two heisters share a `bank` (`regular_vox`, `robbers_mission_gen`), so a caller that
    means one pack's rows must say which.
    """
    if heister is not None:
        rows = [r for r in rows if r.get("heister") == heister]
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

        # unknown columns / missing columns (the derived cells + row_id ride along)
        extra = set(r.keys()) - set(FIELDS) - set(DERIVED_FIELDS) - {None}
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

        # the agent-facing cells: closed vocabulary, key matches the row, and a
        # redirect is exactly a row with a target
        if "status" in r:
            status = r.get("status", "")
            if status not in VALID_STATUSES:
                errs.append(f"{where}: unknown status {status!r}")
            redirect = r.get("redirect_to", "")
            if (status == "redirect") != bool(redirect):
                errs.append(f"{where}: status {status!r} and redirect_to {redirect!r} disagree")
        if "row_id" in r:
            rid = r.get("row_id", "")
            if not rid:
                errs.append(f"{where}: empty row_id")
            elif rid != row_id_of(r):
                errs.append(f"{where}: row_id {rid!r} is not this row's key "
                            f"({row_id_of(r)!r})")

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

        # one token per row (D161): `intent` is a total column, never an empty cell. A row with no
        # upstream category — Clover's, Arivus's and Geralt's mission-bank ids, Arivus's ambiguous
        # lines, Sydney's unmapped labels — carries `unclassified`, the vocabulary's own token for
        # "upstream gives no category at all", so a blank never has to be read as "not decided yet".
        if not (r.get("intent") or "").strip():
            errs.append(f"{where}: every row carries an intent (`unclassified` when no category)")
        elif r["intent"].strip() == "unclassified" and (r.get("category") or "").strip():
            errs.append(f"{where}: `unclassified` is the no-category token, but this row has "
                        f"category {r['category']!r}")
            if not r.get("take_index"):
                errs.append(f"{where}: shipped id row must have take_index")
            if not r.get("source_file"):
                errs.append(f"{where}: shipped id row must have source_file")
            if not r.get("pack_line"):
                errs.append(f"{where}: shipped id row must have pack_line")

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

    # the derived cells must be what the derivation says today (D158): editing
    # `state`/`notes`/the lines/routing without `python3 tools/vo/ledger.py --refresh`
    # leaves a stale `status`/`redirect_to`/`review` and fails here
    if rows and "status" in rows[0]:
        expected = [{**r} for r in rows]
        derive_agent_fields(expected)
        for i, (got, want) in enumerate(zip(rows, expected), 2):  # 1 = header
            stale = [col for col in ("status", "redirect_to", "review")
                     if got.get(col, "") != want[col]]
            if stale:
                where = (f"{label}row {i} (bank={got.get('bank','?')}, "
                         f"id={got.get('stream_id','?')}, cat={got.get('category','?')})")
                detail = ", ".join(f"{c}: {got.get(c,'')!r} != {want[c]!r}" for c in stale)
                errs.append(f"{where}: stale derived cell(s) — run "
                            f"`python3 tools/vo/ledger.py --refresh` ({detail})")

    return errs


def file_hygiene(path: Path, errs: list[str]) -> None:
    """UTF-8, LF-only, trailing newline — the plain-text contract of both tables."""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        errs.append(f"{path.name}: UTF-8 BOM")
    if b"\r" in raw:
        errs.append(f"{path.name}: contains CR/CRLF line endings")
    if raw and not raw.endswith(b"\n"):
        errs.append(f"{path.name}: missing trailing newline")


def validate_ledger(path: Path) -> list[str]:
    """Read and validate the ledger (both tables of it)."""
    try:
        rows = read_ledger(path)
    except SystemExit as e:
        return [str(e)]
    errs = validate_rows(rows, name=path.name)
    file_hygiene(path, errs)
    details_path = path.with_name(DETAILS_NAME)
    if details_path.is_file():
        file_hygiene(details_path, errs)
    return errs


def validate_all(ledger_dir: Path, *, heisters: tuple[str, ...] = ALL_HEISTERS) -> dict[str, list[str]]:
    """Validate the ledger in a directory; returns {filename: [errors]} for failures.

    `heisters` is accepted for call-site symmetry and ignored: the tables are one
    pair of files now (D158), not one per heister.
    """
    path = voices_path(ledger_dir)
    errs = validate_ledger(path)
    return {path.name: errs} if errs else {}


def _cli(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="Validate (or re-derive) the voice_lines_vox tables.")
    p.add_argument("--check", action="store_true", help="validate both tables (default action)")
    p.add_argument("--refresh", action="store_true",
                   help="re-derive status/redirect_to/review from the rows and rewrite")
    p.add_argument("--dir", type=Path, default=Path("voice_lines_vox"),
                   help="ledger directory (default: voice_lines_vox)")
    args = p.parse_args(argv)
    path = voices_path(args.dir)

    if args.refresh:
        try:
            rows = read_ledger(path)
        except SystemExit as exc:
            print(f"FAIL  {exc}", file=sys.stderr)
            return 1
        derive_agent_fields(rows)
        write_ledger(path, rows)
        print(f"re-derived status/redirect_to/review for {len(rows)} rows in {path.name}")
        return 0

    try:
        rows = read_ledger(path)
    except SystemExit as exc:
        print(f"FAIL  {path.name}: {exc}")
        return 1
    errs = validate_rows(rows, name=path.name)
    file_hygiene(path, errs)
    details_path = path.with_name(DETAILS_NAME)
    if details_path.is_file():
        file_hygiene(details_path, errs)
    if errs:
        print(f"FAIL  {path.name}: {len(errs)} error(s)")
        for err in errs[:20]:
            print(f"  - {err}")
        if len(errs) > 20:
            print(f"  ... and {len(errs) - 20} more")
        return 1
    print(f"OK    {path.name} + {details_path.name} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
