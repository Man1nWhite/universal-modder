"""`voice_lines_vox/voices.csv` is the one voice table and the only build input (D164).

One row per (bank, id) or per take, every kept heister in one file — it answers, for every
voice-line id in every bank a pack touches, three questions:

* **what plays** — the take that id deals (`take_index` + `source_file` + `t_start`/`t_end`),
  or that it stays vanilla (`state`);
* **how it ships** — `state` (which implies stream, BeardLib, or hybrid Vorbis fallback) plus the
  BeardLib names (`prefix`, `sound_id`, `group_id`, `ogg_name`) and the `event_ids` /
  `slot_event_ids` the group redirects;
* **which clip it is** — `cut_line`, `event_ids`, `slot_event_ids`, `group_id`, and for a
  `.stream` id the `source_file` from the takes folder.

`line`, `en`, and `source` are *derived*: `tools/build_voices_db.py` recomputes them (`--check`
fails on a stale cell), so no one types them by hand.

The five per-heister `big_table_*.csv` files this replaces are deleted (D164). The table is
deliberately flat and denormalized: the take-level metadata a rig needs (the source wording, its
ASR evidence, the trim window) is carried here too, so nothing reads a takes or cut table to build
a pack. The community-sheet rows (`kind=sheet`: no audio, no take) live apart in
`references/sheets/community_inventory.csv`.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

FIELDS = [
    # --- identity: what the row is ---
    "heister", "kind", "bank", "stream_id",
    # --- the words: what is said (derived readings first, then sources) ---
    "line", "en", "pack_line", "cut_line", "whisper_line", "community_line", "clip_text",
    "whisper_transcript",
    # --- shipping/binding: where the line goes ---
    "state", "event_ids", "slot_event_ids",
    "prefix", "sound_id", "group_id", "ogg_name", "take_index", "vorbis",
    # --- provenance: where the record came from ---
    "ref", "fmt",
    # --- files + numbers: the evidence, deliberately far right ---
    "source_file", "t_start", "t_end", "duration_s",
    "avg_logprob", "no_speech_prob", "audio_duration_s",
    # --- the derived source locator ---
    "source",
]

#: the cells `tools/build_voices_db.py` derives; a stale one fails its `--check` (D164)
DERIVED = ("line", "en", "source")

#: the one table's name and the name the pre-D164 per-heister files had
VOICES_NAME = "voices.csv"

#: canonical PAYDAY 2 sheet listing vanilla event ids and glosses
SHEET_PATH = Path(__file__).resolve().parents[2] / (
    "references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv"
)

#: `kind=id` — one row per voice-line id, the unit a `.stream` build writes and the unit a
#: BeardLib pack covers by group. `kind=slot`/`callout` — one row per BeardLib/pool take, for the
#: groups a pack ships that no numeric id reaches (Rust's direct callouts) or source take inventory:
#: `stream_id` is blank.
KINDS = {"id", "slot", "callout"}

#: `state` values that mean the id ships the pack's audio (route is derived from `state`)
SHIPPING_STATES = {
    "shipped (.stream)": "stream",
    "shipped (BeardLib)": "beardlib",
    "fallback (Vorbis hybrid; no ADPCM .stream)": "hybrid",
    "shipped (.stream, mission bank)": "stream",
}

#: `state` values whose own pack/take line is what plays (so `line` prefers `pack_line`/`clip_text`)
PLAYS_STATES = set(SHIPPING_STATES) | {
    "recorded (stream take pool)",
    "recorded (id-keyed bank; the ids carry it)",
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

VALID_BOOL = {"true", "false"}

#: the five kept heisters, in table order
ALL_HEISTERS = ("Clover", "Hila", "Hoxton", "Rust", "Sydney")

#: which heister's rows a bank holds: only the mission bank is shared, and it is read for Hila
HEISTER_OF_BANK = {"regular_vox": "Hila", "robbers_mission_gen": "Hila",
                   "char_rust": "Rust", "char_rust_ids": "Rust", "mission_cuts": "Hila"}


def sheet_events(path: Path | None = None) -> dict[str, str]:
    """Event id -> the gloss the reference sheet gives it."""
    target = path or SHEET_PATH
    out: dict[str, str] = {}
    with target.open(newline="", encoding="utf-8") as f:
        for row in list(csv.reader(f))[4:]:
            for cell in row:
                m = re.match(r"\s*([a-z][a-z0-9_]*)\s+-\s+(.*)", cell)
                if m:
                    out.setdefault(m.group(1), m.group(2).strip())
    return out


def event_set(value: str) -> set[str]:
    """The non-empty event ids in one pipe-separated cell."""
    return {e for e in (value or "").split("|") if e}


def gloss_for(row: dict[str, str], sheet: dict[str, str]) -> str:
    """Sheet glosses matching the row's `event_ids` (or `slot_event_ids`), joined by ` | `."""
    ev_cell = (row.get("event_ids") or "").strip() or (row.get("slot_event_ids") or "").strip()
    seen = list(dict.fromkeys(sheet[e] for e in ev_cell.split("|") if e and e in sheet))
    return " | ".join(seen)


def bank_of(bank: str) -> str:
    """The ledger's `bank` value for a config bank: the last folder (`.../regular_vox`)."""
    return bank.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def voices_path(ledger_dir: Path) -> Path:
    """The voice table in a directory."""
    return ledger_dir / VOICES_NAME


def pool_key(row: dict[str, str]) -> str:
    """Canonical grouping key for a take pool derived solely from id/event/line columns."""
    if row.get("heister") == "Rust" and (row.get("group_id") or "").strip():
        return row["group_id"].strip()
    if row.get("heister") == "Hila" or row.get("bank") == "robbers_mission_gen":
        return (
            (row.get("slot_event_ids") or "").strip()
            or (row.get("cut_line") or "").strip()
            or (row.get("event_ids") or "").strip()
        )
    return (
        (row.get("slot_event_ids") or "").strip()
        or (row.get("event_ids") or "").strip()
        or (row.get("cut_line") or "").strip()
    )


def row_label(row: dict[str, str]) -> str:
    """Human-readable identifier for diagnostics when a row has no `key` column."""
    if row.get("kind") == "id" and (row.get("stream_id") or "").strip():
        return row["stream_id"].strip()
    return ":".join((
        row.get("heister", ""),
        row.get("bank", ""),
        row.get("kind", ""),
        pool_key(row),
        row.get("take_index", ""),
    ))


def read_ledger(path: Path) -> list[dict[str, str]]:
    """The voice table, as rows (every heister). The header is checked against `FIELDS`."""
    if not path.is_file():
        raise SystemExit(f"missing voice table {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        rows = list(reader)
    if header != FIELDS:
        raise SystemExit(f"{path.name}: header is not the voice schema.\n"
                         f"  have {header}\n  want {FIELDS}")
    if not rows:
        raise SystemExit(f"{path.name} has no rows")
    return rows


def read_heister(heister: str, ledger_dir: Path) -> list[dict[str, str]]:
    """One heister's rows of the voice table (case-insensitive name)."""
    rows = read_ledger(voices_path(ledger_dir))
    want = heister.casefold()
    mine = [r for r in rows if r["heister"].casefold() == want]
    if not mine:
        raise SystemExit(f"{VOICES_NAME} has no {heister} rows")
    return mine


def rows_of(cfg) -> list[dict[str, str]]:
    """The rows a mod config builds from: the table filtered to the config's heister."""
    return read_heister(cfg.heister, Path(cfg.ledger_csv).parent)


def write_ledger(path: Path, rows: list[dict[str, str]]) -> None:
    """Re-emit the table in `FIELDS` order — the one writer, so the header can never drift."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({f: r.get(f, "") for f in FIELDS})


def write_heister(heister: str, rows: list[dict[str, str]], ledger_dir: Path) -> None:
    """Replace one heister's rows in the table, keeping every other heister's."""
    path = voices_path(ledger_dir)
    want = heister.casefold()
    other = [r for r in read_ledger(path) if r["heister"].casefold() != want]
    write_ledger(path, other + rows)


def route_of(row: dict[str, str]) -> str:
    """The shipping route implied by the row's `state` (stream, beardlib, hybrid, or empty)."""
    return SHIPPING_STATES.get(row.get("state", ""), "")


def first(rows: list[dict[str, str]], **match: str) -> dict[str, str] | None:
    for r in rows:
        if all(r.get(k, "") == v for k, v in match.items()):
            return r
    return None


#: the columns each projected takes table carries, in order
TAKES_FIELDS = {
    "regular_vox": [
        "pool_key", "kind", "take_index", "source_file", "t_start", "t_end", "splits", "cut_line",
        "clip_text", "duration_s", "whisper_transcript",
        "avg_logprob", "no_speech_prob"],
    "robbers_mission_gen": [
        "pool_key", "kind", "take_index", "source_file", "t_start", "t_end", "splits", "cut_line",
        "clip_text", "duration_s", "whisper_transcript",
        "avg_logprob", "no_speech_prob"],
    "char_rust": [
        "pool_key", "kind", "take_index", "source_file", "t_start", "t_end", "splits", "cut_line",
        "clip_text", "duration_s", "whisper_transcript",
        "avg_logprob", "no_speech_prob",
        "prefix", "sound_id", "group_id", "ogg_name", "event_ids"],
}
TAKES_FIELDS["char_rust_ids"] = ["pool_key", "id"]
TAKES_FIELDS["mission_cuts"] = ["id", "hila_speech", "pool_key", "cut_line"]


def as_takes_table(rows: list[dict[str, str]], bank: str,
                   *, heister: str | None = None) -> list[dict[str, str]]:
    """One bank's rows in the projected takes-table shape; `heister` defaults to the bank's owner.

    D151 dropped `packs/`; this projection keeps consumers and schema checks working off `voices.csv`.
    """
    owner = heister or HEISTER_OF_BANK.get(bank)
    if owner:
        rows = [r for r in rows if r["heister"] == owner]
    clips = [r for r in rows
             if r.get("bank") == bank and r["kind"] in ("slot", "callout")
             and r.get("state") != "recorded (stream take pool)"]
    id_rows = [r for r in rows
               if r.get("bank") == bank and r["kind"] == "id" and r.get("take_index")]
    projected = clips or id_rows
    if bank == "robbers_mission_gen":
        projected = [r for r in rows
                     if r.get("bank") == bank and r.get("take_index")
                     and r["state"] == "recorded (id-keyed bank; the ids carry it)"]
    if bank == "char_rust_ids":
        return [{"pool_key": pool_key(r), "id": r["stream_id"]}
                for r in rows if r["bank"] == "char_rust" and r["stream_id"]]
    if bank == "mission_cuts":
        return [{"id": r["stream_id"], "hila_speech": r["community_line"],
                 "pool_key": pool_key(r), "cut_line": r["cut_line"]}
                for r in rows
                if r["heister"] == "Hila" and r["bank"] == "robbers_mission_gen"
                and r["stream_id"]
                and r["kind"] == "id"]
    out: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for r in projected:
        pk = pool_key(r)
        kind = r["kind"] if r["kind"] in ("slot", "callout") else "slot"
        if (pk, r["take_index"], kind) in seen:
            continue
        seen.add((pk, r["take_index"], kind))
        out.append({
            "pool_key": pk, "kind": kind, "take_index": r["take_index"],
            "source_file": r["source_file"], "t_start": r["t_start"],
            "t_end": r["t_end"], "splits": r.get("splits", ""), "cut_line": r["cut_line"],
            "clip_text": r["clip_text"], "duration_s": r["duration_s"],
            "whisper_transcript": r["whisper_transcript"], "avg_logprob": r["avg_logprob"],
            "no_speech_prob": r["no_speech_prob"], "prefix": r["prefix"],
            "sound_id": r["sound_id"], "group_id": r["group_id"], "ogg_name": r["ogg_name"],
            "event_ids": r["event_ids"],
        })
    out.sort(key=lambda r: (r["pool_key"], int(r["take_index"] or 0), r["kind"]))
    return out


def takes_of(rows: list[dict[str, str]], key: str) -> list[dict[str, str]]:
    """One pool's takes, in `take_index` order, as the builders' take dicts."""
    out = []
    seen: set[str] = set()
    for r in rows:
        if pool_key(r) != key or not r.get("take_index"):
            continue
        if not r.get("source_file"):
            continue
        if r["take_index"] in seen:
            continue
        seen.add(r["take_index"])
        out.append({
            "pool_key": key,
            "take_index": r["take_index"],
            "source_file": r["source_file"],
            "source_ogg": r["source_file"],
            "t_start": r.get("t_start", ""),
            "t_end": r.get("t_end", ""),
            "splits": r.get("splits", ""),
            "cut_line": r.get("cut_line", ""),
            "clip_text": r.get("clip_text", ""),
            "duration_s": r.get("duration_s", ""),
            "whisper_transcript": r.get("whisper_transcript", ""),
        })
    out.sort(key=lambda t: int(t["take_index"]))
    return out


def pools(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    """pool_key -> takes, for every pool the given rows voice."""
    out: dict[str, list[dict[str, str]]] = {}
    for r in rows:
        pk = pool_key(r)
        if pk and r.get("take_index"):
            out.setdefault(pk, [])
    for pk in out:
        out[pk] = takes_of(rows, pk)
    for pk, takes in out.items():
        got = [int(t["take_index"]) for t in takes]
        if got != list(range(1, len(takes) + 1)):
            raise SystemExit(f"ledger: take_index gap for {pk!r}: {got}")
    return out


# ---------------------------------------------------------------------------
# Validation (quality/processing gate)
# ---------------------------------------------------------------------------

def _is_float(s: str) -> bool:
    try:
        float(s)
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
        where = (f"{label}row {i} (bank={r.get('bank','?')}, kind={r.get('kind','?')}, "
                 f"id={r.get('stream_id','?')}, pool={pool_key(r)})")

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
        if state not in VALID_STATES:
            errs.append(f"{where}: unknown state {state!r}")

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
        v = r.get("vorbis", "")
        if v and v not in VALID_BOOL:
            errs.append(f"{where}: vorbis must be true/false, got {v!r}")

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

        # kind-specific invariants
        if kind in ("slot", "callout"):
            if not pool_key(r):
                errs.append(f"{where}: kind={kind} must identify its group/event/line")
            if not r.get("take_index"):
                errs.append(f"{where}: kind={kind} must have take_index")
            if not r.get("source_file"):
                errs.append(f"{where}: kind={kind} must have source_file")

        if kind == "id" and state in SHIPPING_STATES:
            if not r.get("take_index"):
                errs.append(f"{where}: shipped id row must have take_index")
            if not r.get("source_file"):
                errs.append(f"{where}: shipped id row must have source_file")
            if not r.get("pack_line"):
                errs.append(f"{where}: shipped id row must have pack_line")
            if state == "shipped (BeardLib)":
                for col in ("prefix", "sound_id", "group_id", "ogg_name"):
                    if not r.get(col):
                        errs.append(f"{where}: BeardLib shipped id must have {col}")
            elif state == "fallback (Vorbis hybrid; no ADPCM .stream)":
                if not r.get("group_id") or not r.get("slot_event_ids") or r.get("vorbis") != "true":
                    errs.append(f"{where}: hybrid fallback id must have group_id, slot_event_ids, vorbis=true")

        # numeric fields (when present)
        for col in ("duration_s", "avg_logprob", "no_speech_prob", "audio_duration_s"):
            val = r.get(col, "")
            if val and not _is_float(val):
                errs.append(f"{where}: {col} must be numeric, got {val!r}")
        nsp = r.get("no_speech_prob", "")
        if nsp and _is_float(nsp):
            fv = float(nsp)
            if not (0.0 <= fv <= 1.0):
                errs.append(f"{where}: no_speech_prob out of range: {nsp!r}")

        # whitespace hygiene
        for col, val in r.items():
            if val is None:
                continue
            if val != val.strip():
                errs.append(f"{where}: {col} has leading/trailing whitespace")
            if "\t" in val or "\r" in val or "\n" in val:
                errs.append(f"{where}: {col} contains tab/CR/LF")

    return errs


def validate_ledger(path: Path) -> list[str]:
    """Read and validate the voice table."""
    try:
        rows = read_ledger(path)
    except SystemExit as e:
        return [str(e)]
    errs = validate_rows(rows, name=path.name)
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
    """Validate the table; returns {filename: [errors]} when it has any."""
    path = voices_path(ledger_dir)
    errs = validate_ledger(path)
    return {path.name: errs} if errs else {}


def _cli(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="Validate voice_lines_vox/voices.csv.")
    p.add_argument("--check", action="store_true", help="validate the table (default action)")
    p.add_argument("--dir", type=Path, default=Path("voice_lines_vox"),
                   help="voice table directory (default: voice_lines_vox)")
    args = p.parse_args(argv)
    path = voices_path(args.dir)
    try:
        rows = read_ledger(path)
    except SystemExit as exc:
        print(f"FAIL  {path.name}: {exc}", file=sys.stderr)
        return 1
    errs = validate_ledger(path)
    if errs:
        print(f"FAIL  {path.name}: {len(errs)} error(s)")
        for err in errs[:40]:
            print(f"  - {err}")
        if len(errs) > 40:
            print(f"  ... and {len(errs) - 40} more")
        return 1
    per = {h: sum(1 for r in rows if r["heister"] == h) for h in ALL_HEISTERS}
    print("OK    " + path.name + f" ({len(rows)} rows: "
          + ", ".join(f"{h} {n}" for h, n in per.items()) + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
