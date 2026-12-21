"""`voice_lines_vox/voices.csv` is the one voice table and the only build input (D164).

One row per (bank, id) or per take, every kept heister in one file — it answers, for every
voice-line id in every bank a pack touches, three questions:

* **what plays** — the take that id deals (`take_index` + `source_file` + `t_start`/`t_end`),
  or that it stays vanilla (`state`);
* **how it ships** — `state` (which implies stream, BeardLib, or hybrid Vorbis fallback) plus the
  BeardLib binding (`prefix`, `group_id`) and the `event_ids` the group redirects;
* **which clip it is** — `cut_line`, `event_ids`, `group_id`, and for a
  `.stream` id the `source_file` from the takes folder.

`intent_gloss` is *derived*: `tools/build_voices_db.py` recomputes it (`--check` fails on a stale
cell), so no one types it by hand. Everything the schema no longer stores is a pure function of
these columns and lives here as a helper: `line_of` (the words that play), `is_vorbis` (the
hybrid-fallback flag), `duration_of` (the trim length), `sound_id_of`/`ogg_name_of`/
`beardlib_names` (the BeardLib `<sound>` and Ogg names), and `source_of` (the one audio file).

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
    # --- the words: what is said (the merged English reading first, then the sources) ---
    "en", "pack_line", "cut_line", "community_line", "clip_text",
    "whisper_transcript",
    # --- shipping/binding: where the line goes ---
    "state", "event_ids", "intent_gloss",
    "prefix", "group_id", "take_index",
    # --- provenance: where the record came from ---
    "ref",
    # --- files + numbers: the evidence, deliberately far right ---
    "source_file", "t_start", "t_end",
    "avg_logprob", "no_speech_prob", "audio_duration_s",
]

#: the cells `tools/build_voices_db.py` derives; a stale one fails its `--check` (D164)
DERIVED = ("intent_gloss",)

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
    """Sheet glosses matching the row's `event_ids`, joined by ` | `."""
    ev_cell = (row.get("event_ids") or "").strip()
    seen = list(dict.fromkeys(sheet[e] for e in ev_cell.split("|") if e and e in sheet))
    return " | ".join(seen)


def bank_of(bank: str) -> str:
    """The ledger's `bank` value for a config bank: the last folder (`.../regular_vox`)."""
    return bank.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def voices_path(ledger_dir: Path) -> Path:
    """The voice table in a directory."""
    return ledger_dir / VOICES_NAME


def event_key(row: dict[str, str]) -> str:
    """The row's routing key: its `event_ids` cell, normalized (order-preserving dedupe).

    Mapping is by event id only: rows that answer the same bank event(s) form one
    group, whatever editorial line (`cut_line`) or sound group (`group_id`) they
    carry. Rows with no event claim (direct/scripted lines, unshipped inventory)
    key to ``""`` and ship by their numeric id alone.
    """
    seen: list[str] = []
    for ev in (row.get("event_ids") or "").split("|"):
        ev = ev.strip()
        if ev and ev not in seen:
            seen.append(ev)
    return "|".join(seen)


def pool_key(row: dict[str, str]) -> str:
    """Canonical grouping key for a take pool: the event id(s) only.

    Deliberately *not* `cut_line` or `group_id`: pooling by editorial line let a
    take curated for one moment answer a different event that happened to share
    the line's pool label. Grouping by `event_ids` keeps every take inside the
    event(s) it actually answers. `group_id` remains only BeardLib sound naming.
    """
    return event_key(row)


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


#: take pools whose BeardLib names always carry the `_<take_index>` suffix even as a single
#: recording — a naming choice of the shipped Geralt pack (`voicelines/mission_swat_van_1.ogg`).
#: The shipped-pack tests pin these names against the tracked bytes, so this set is the one
#: place a derived name may deviate from the single-take convention, and only to match them.
INDEXED_SINGLETONS = frozenset({"geralt_mission_swat_van"})


def line_of(row: dict[str, str]) -> str:
    """The words that play: the pack's line when the row ships or is recorded, else `en`."""
    take_line = (row.get("pack_line") or row.get("clip_text") or "").strip()
    if row.get("state") in PLAYS_STATES and take_line:
        return take_line
    return row.get("en", "")


def is_vorbis(row: dict[str, str]) -> bool:
    """True when the vanilla bank streams the id as Wwise Vorbis (the hybrid fallback rows)."""
    return route_of(row) == "hybrid"


def duration_of(row: dict[str, str]) -> str:
    """The trimmed seconds the row's take window covers (`t_end - t_start`), 3 decimals."""
    ts, te = (row.get("t_start") or "").strip(), (row.get("t_end") or "").strip()
    if not (ts and te):
        return ""
    return f"{float(te) - float(ts):.3f}"


def slugify(text: str) -> str:
    """The take-file slug of a line (D181): lowercase, whitespace to `-`, punctuation
    dropped, native script kept — a clip whose text is «Следуй за мной!» becomes
    `следуй-за-мной.1.mp3`. The name is `<slugify(clip_text)>.<take>.<ext>`, so this
    function is the whole naming rule and `tests/test_voice_files.py` pins it.
    """
    out = []
    for ch in (text or "").strip().lower():
        if ch.isalnum() or ch == "-":
            out.append(ch)
        elif ch.isspace() or ch == "_":
            out.append("-")
    slug = re.sub(r"-{2,}", "-", "".join(out)).strip("-")
    if not slug:
        raise SystemExit(f"slugify: no slug left of {text!r}")
    return slug


def sound_id_of(row: dict[str, str], pool_takes: int) -> str:
    """The BeardLib `<sound>` name of the row's take.

    A pool's name is its `group_id`, suffixed `_<take_index>` when the pool holds several
    takes (or is a pinned `INDEXED_SINGLETONS` pool); a single-recording bark pool drops
    the index (`geralt_move_follow`, not `geralt_move_follow_1`).
    """
    gid, ti = (row.get("group_id") or "").strip(), (row.get("take_index") or "").strip()
    if not gid or not ti:
        return ""
    return f"{gid}_{ti}" if pool_takes > 1 or gid in INDEXED_SINGLETONS else gid


def ogg_name_of(sound_id: str) -> str:
    """The `voicelines/` Ogg name of a take: its sound id without the `geralt_` voice prefix."""
    return sound_id.removeprefix("geralt_") + ".ogg" if sound_id else ""


def beardlib_names(rows: list[dict[str, str]]) -> dict[tuple[str, str, str], tuple[str, str]]:
    """(heister, group_id, take_index) -> (sound_id, ogg_name) for every named take in `rows`."""
    takes: dict[tuple[str, str], set[str]] = {}
    for r in rows:
        gid, ti = (r.get("group_id") or "").strip(), (r.get("take_index") or "").strip()
        if gid and ti:
            takes.setdefault((r.get("heister", ""), gid), set()).add(ti)
    out: dict[tuple[str, str, str], tuple[str, str]] = {}
    for r in rows:
        gid, ti = (r.get("group_id") or "").strip(), (r.get("take_index") or "").strip()
        if not (gid and ti):
            continue
        sid = sound_id_of(r, len(takes[(r.get("heister", ""), gid)]))
        out[(r.get("heister", ""), gid, ti)] = (sid, ogg_name_of(sid))
    return out


def voice_dirs(rows: list[dict[str, str]]) -> dict[str, str]:
    """heister -> the `references/voice/<Char>` folder its take files live in."""
    out: dict[str, str] = {}
    for r in rows:
        if (r.get("source_file") or "") and (r.get("ref") or "").startswith("references/voice/"):
            out.setdefault(r.get("heister", ""), r["ref"])
    return out


def source_of(row: dict[str, str], voice_dir: str = "") -> str:
    """The one file the row's audio comes from: its take, else its extracted archive member."""
    if row.get("source_file"):
        return f"{voice_dir}/{row['source_file']}" if voice_dir else row["source_file"]
    if (row.get("ref") or "").endswith(".7z") and row.get("stream_id"):
        return f"{row['ref']}:{row['stream_id']}.english.wav"
    return ""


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
        # Event-keyed: slot inventory rows carry no event claim of their own, so
        # their key is derived from the id rows carrying the same clip (below);
        # both row sets compete as spec representatives (slot rows are curated).
        projected = clips + id_rows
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
    # Event-keyed projection: dedupe by clip spec inside each event group and
    # renumber 1..N (legacy per-line take_index values collide across merged pools).
    # BeardLib sound names still look up by the row's original take_index. When
    # several rows carry the same spec, the representative prefers a row with
    # Whisper evidence (mission id rows vary in what they carry).
    def _kind_of(row: dict[str, str]) -> str:
        return row["kind"] if row["kind"] in ("slot", "callout") else "slot"

    # Clip spec -> event key, from the id rows that carry both (mission slot
    # inventory rows have no event claim of their own under event keying).
    spec_event: dict[tuple[str, str, str, str], str] = {}
    for r in rows:
        if r["kind"] == "id" and r.get("source_file") and pool_key(r):
            spec_event.setdefault(
                (r["source_file"], r["t_start"], r["t_end"], r.get("splits", "")),
                pool_key(r),
            )

    def _pk_of(row: dict[str, str]) -> str:
        return pool_key(row) or spec_event.get(
            (row["source_file"], row["t_start"], row["t_end"], row.get("splits", "")), "")

    best: dict[tuple[str, str, str, str, str, str], tuple[tuple[int, int, int], str, dict[str, str]]] = {}
    for encounter, r in enumerate(projected):
        pk = _pk_of(r)
        if not pk:
            continue
        spec = (pk, _kind_of(r), r["source_file"], r["t_start"], r["t_end"], r.get("splits", ""))
        whisper = r.get("whisper_transcript") or ""
        rank = (0 if whisper and whisper == (r.get("clip_text") or "") else
                1 if whisper else 2,
                int(r["take_index"] or 0), encounter)
        if spec not in best or rank < best[spec][0]:
            best[spec] = (rank, pk, r)
    representatives = sorted(
        best.values(),
        key=lambda b: (b[1], _kind_of(b[2]), b[0][1], b[0][2]),
    )
    out: list[dict[str, str]] = []
    counters: dict[tuple[str, str], int] = {}
    names = beardlib_names(rows)
    for _rank, pk, r in representatives:
        kind = _kind_of(r)
        counters[(pk, kind)] = counters.get((pk, kind), 0) + 1
        sound_id, ogg_name = names.get(
            (r["heister"], (r.get("group_id") or "").strip(), r["take_index"]), ("", ""))
        out.append({
            "pool_key": pk, "kind": kind, "take_index": str(counters[(pk, kind)]),
            "source_file": r["source_file"], "t_start": r["t_start"],
            "t_end": r["t_end"], "splits": r.get("splits", ""), "cut_line": r["cut_line"],
            "clip_text": r["clip_text"], "duration_s": duration_of(r),
            "whisper_transcript": r["whisper_transcript"], "avg_logprob": r["avg_logprob"],
            "no_speech_prob": r["no_speech_prob"], "prefix": r["prefix"],
            "sound_id": sound_id, "group_id": r["group_id"], "ogg_name": ogg_name,
            "event_ids": pk,
        })
    out.sort(key=lambda r: (r["pool_key"], int(r["take_index"] or 0), r["kind"]))
    return out


def takes_of(rows: list[dict[str, str]], key: str) -> list[dict[str, str]]:
    """One pool's takes, in `take_index` order, as the builders' take dicts."""
    # Event groups merge every legacy line pool that answers the same event(s),
    # so the rows' own take_index values (asserted per legacy pool) collide here.
    # Dedupe by the clip itself (source + trim window) and renumber 1..N in
    # (legacy take_index, encounter) order; builders match an id's asserted clip
    # spec inside its event pool instead of trusting the legacy index.
    candidates: list[tuple[int, int, dict[str, str]]] = []
    for encounter, r in enumerate(rows):
        if pool_key(r) != key or not r.get("take_index") or not r.get("source_file"):
            continue
        candidates.append((int(r["take_index"]), encounter, r))
    candidates.sort(key=lambda c: (c[0], c[1]))
    out = []
    seen_specs: set[tuple[str, str, str, str]] = set()
    for _old_index, _encounter, r in candidates:
        spec = (r["source_file"], r.get("t_start", ""), r.get("t_end", ""), r.get("splits", ""))
        if spec in seen_specs:
            continue
        seen_specs.add(spec)
        out.append({
            "pool_key": key,
            "take_index": str(len(out) + 1),
            "source_file": r["source_file"],
            "source_ogg": r["source_file"],
            "t_start": r.get("t_start", ""),
            "t_end": r.get("t_end", ""),
            "splits": r.get("splits", ""),
            "cut_line": r.get("cut_line", ""),
            "clip_text": r.get("clip_text", ""),
            "duration_s": duration_of(r),
            "whisper_transcript": r.get("whisper_transcript", ""),
        })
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

        # booleans and take_index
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
            # Event-id keying: only a shipped take must name its event(s). Recorded
            # inventory and event-less exclusions may carry no event claim.
            if state in SHIPPING_STATES and not pool_key(r):
                errs.append(f"{where}: kind={kind} shipped take must name its event_ids")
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
                for col in ("prefix", "group_id"):
                    if not r.get(col):
                        errs.append(f"{where}: BeardLib shipped id must have {col}")
            elif state == "fallback (Vorbis hybrid; no ADPCM .stream)":
                if not r.get("group_id"):
                    errs.append(f"{where}: hybrid fallback id must have group_id")

        # numeric fields (when present)
        for col in ("avg_logprob", "no_speech_prob", "audio_duration_s"):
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
