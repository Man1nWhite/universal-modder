"""Write `voice_lines_vox/intent_audit.csv` from the reference sheet's events.

The sheet is the authority for `event_ids` and `intent_gloss`. It lists vanilla event ids with
the name the game gives each one (`v33 - Where's the manager!?`). The audit no longer emits a
`slot` column: a row contains one sheet event, the sheet's own words for it, and reference
evidence read from `voices.csv`.

Slots are used only to collect reference evidence, not emitted in the audit. Ledger slot maps,
including `MISSION_SLOT_EVENTS` and `TOKEN_EVENTS`, are legacy evidence locators: they never
override the sheet's event ids or glosses. A pack slot's events are the canonical
`slot_event_ids` its take rows carry (`canonical_events_of`), never the raw numeric-ID links those
rows also keep.

Everything this table used to carry beyond that is gone (D175): `intent`, `id_event_ids`,
`id_event_provenance`, `sheet_event_names`, the four pack-take columns, `verdict` and `note` were
this tool's own reading of the ledgers — judgements and bookkeeping, not anything the sheet or the
game says. The findings they encoded are history in `docs/pd2-las/DECISIONS.md` (D147, D149, D159,
D160, D163, D165, D166, D170); the table itself now says only what the sheet says.

* one row per distinct sheet event; when several ledger slots share an event, their evidence is
  combined rather than emitting duplicate event ids;
* `event_ids` and `intent_gloss` come directly from the sheet, with the gloss verbatim;
* `en_reference` is an English line a pack records, `reference_lines` is non-pack evidence
  (left-vanilla community wording) and `sydney_same_intent` is Sydney's line on the same token —
  all three read from `voices.csv`, not written by hand;
* a slot whose events are not in the sheet contributes no audit row.

Run `python3 tools/audit_intents.py` after a ledger rebuild; `--check` fails if either tracked
output is stale.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
SHEET = ROOT / "references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv"
OUT_CSV = VOX / "intent_audit.csv"
OUT_MD = VOX / "intent_audit.md"

sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import readings as line_readings  # noqa: E402
from vo.hila import CONFIG as HILA_CONFIG  # noqa: E402
from vo.intents import SYDNEY_CALL_NAMES, normalize_sydney_category, all_tokens  # noqa: E402
from vo.ledger import read_heister, read_ledger, voices_path  # noqa: E402

FIELDS = ("event_ids", "intent_gloss", "en_reference", "reference_lines",
          "sydney_same_intent")

#: a Hoxton category that is an event id rather than a slot name (`p42`, `v05`, `p22|p23`)
EVENT_CATEGORY = re.compile(r"^[a-z]+\d+(?:\|[a-z]+\d+)*$")

#: Legacy mission-slot to event locators, used only to find reference rows in `voices.csv`.
#: They are not audit routing authority: `sheet_events()` alone supplies every emitted id and
#: gloss. The historical D160/D166 correspondence remains documentation, not an override for the
#: user-linked reference sheet.
MISSION_SLOT_EVENTS: dict[str, str] = {
    "mission.arrived": "v20",              # "It's here, It has Arrived"
    "mission.bad_feeling": "v37",          # "Stay sharp, I got a bad feeling about this"
    "mission.comp_done": "v24",            # "The Computer is done"
    "mission.crowbar": "v57",              # "Found Crowbar"
    "mission.done": "v07",                 # "It's Done, It's finished"
    "mission.drill_done": "v23",           # "The Drill is done"
    "mission.found_it": "v04",             # "Found it, It's here"
    "mission.got_all": "p28|v22",          # "That's all the loot bags" / "We got all of it"
    "mission.got_one": "v05",              # "Found one, Got one"
    "mission.grab_loot": "v51",            # "Let's get this loot moving"
    "mission.greeting": "v56",             # "Hey (Counterfiet Greeting)"
    "mission.im_on_it": "v01",             # "Okay, On it!"
    "mission.keycard_found": "v10",        # "Found a Keycard (See)"
    "mission.keycard_worked": "p30|v12",   # "Using a keycard!" / "BEEP BEEP MOTHERFUCKER"
    "mission.manager": "v33",              # "Where's the manager!?"
    "mission.murkies": "v50",              # "Murkies!"
    "mission.next_one": "v09",             # "C'mon onto the next objective"
    "mission.one_bag": "p27",              # "Loot Bag Secured"
    "mission.oneoff_bain": "v35",          # "Bain!?"
    "mission.oneoff_enough": "v47",        # "Is that enough?"
    "mission.oneoff_fwb_speech": "v34",    # "LISTEN UP THIS IS A ROBBERY (Heat Speech)"
    "mission.open_it": "v15|v16",          # "Get this Motherfucking door open" / "Let's open this door"
    "mission.search_find": "v44",          # "Keep looking"
    "mission.smell": "v53",                # "This place smells bad"
    "mission.spot_mark": "v28",            # "Spotted the mark"
    "mission.stealing_loot": "p31",        # "Cops are stealing our loot"
    "mission.vents": "v27",                # "There are cops in the vents"
    "mission.wall_breached": "v14",        # "Knock Knock, We make our own doors (Blow C4)"
    "mission.were_in": "v03",              # "We're in, We're Through"
    "mission.what_now": "v36",             # "Fuck! Now what?"
}

#: Legacy token-only evidence locators. Like the mission map above, these never define an audit
#: event id or gloss; the reference sheet remains authoritative for both.
TOKEN_EVENTS: dict[str, str] = {
    "mission_comp_jam": "d03_plu|d04_plu",                     # Computer Jammed (and again)
    "mission_drill_jam": "d01x_sin|d02x_sin|d03_sin|d04_sin",  # Drill / Thermal Lance Jammed
}

#: Sydney's fine `.docx` labels that identify one unit, including her upstream spellings.
SYDNEY_UNIT_ALIASES: dict[str, tuple[str, ...]] = {
    "camera": ("camera", "camea"),
    "cloaker": ("cloaker", "clocker"),
    "captain": ("captain",),
    "dozer": ("dozer", "bulldozer"),
    "guard": ("guard",),
    "medic": ("medic",),
    "shield": ("shield", "shied"),
    "sniper": ("sniper",),
    "taser": ("taser",),
    "turret": ("turret", "swat turret"),
}

#: Sydney's throwable labels are already fine-grained; do not copy all `throwable` lines to every
#: nade slot merely because they share the broad token.
SYDNEY_THROWABLE_STEMS: dict[str, set[str]] = {
    "nade.general": {"flashbang"},
    "nade.grenade": {"grenade"},
    "nade.smoke": {"smoke bomb", "smoke grenade"},
    "nade.tear": {"tear gas", "teargas"},
}


def sheet_events() -> dict[str, str]:
    """Event id -> the name the reference sheet gives it."""
    out: dict[str, str] = {}
    with SHEET.open(newline="", encoding="utf-8") as f:
        for row in list(csv.reader(f))[4:]:
            for cell in row:
                m = re.match(r"\s*([a-z][a-z0-9_]*)\s+-\s+(.*)", cell)
                if m:
                    out.setdefault(m.group(1), m.group(2).strip())
    return out


def rows_of(name: str) -> list[dict[str, str]]:
    """One heister's rows of the one voice table, in slot/take order (D164)."""
    rows = read_heister(name, VOX)
    return sorted(rows, key=lambda r: (r["bank"], r["category"], int(r["take_index"] or 0),
                                       r["kind"], int(r["stream_id"] or 0)))


def takes(rows: list[dict[str, str]], column: str = "pack_line", limit: int = 0) -> str:
    """The distinct lines `rows` carry in `column`, joined by ` | `."""
    seen: list[str] = []
    for r in rows:
        line = (r[column] or r["whisper_line"]).strip()
        if line and line not in seen:
            seen.append(line)
    if limit and len(seen) > limit:
        return " | ".join(seen[:limit]) + f" … +{len(seen) - limit}"
    return " | ".join(seen)


def english(rows: list[dict[str, str]]) -> str:
    """The first English reference line any of `rows` carries."""
    for column in ("cut_line", "community_line", "whisper_line", "line"):
        for r in rows:
            if r[column]:
                return r[column]
    return ""


def event_set(value: str) -> set[str]:
    """The non-empty event ids in one pipe-separated cell."""
    return {e for e in (value or "").split("|") if e}


def canonical_events_of(rows: list[dict[str, str]]) -> set[str]:
    """Canonical slot/take-route events, deliberately excluding numeric-ID source links.

    Hila and Rust's non-mission `slot_event_ids` are the cross-heister slot map. Rust's take rows
    additionally carry the actual BeardLib redirects in `event_ids`. Arivus is id-keyed: its take
    rows supply the canonical map, falling back to `event_ids` only for direct callouts with no
    separate slot field. Mission-bank ID rows never define a shared slot's events (D162).
    """
    out: set[str] = set()
    hoxton_takes = [r for r in rows if r["heister"] == "Hoxton"
                    and r["kind"] in {"slot", "callout"}]
    for r in rows:
        heister, kind = r["heister"], r["kind"]
        if kind == "id" and r["bank"] == "robbers_mission_gen":
            continue
        if heister in {"Hila", "Rust"}:
            out |= event_set(r["slot_event_ids"])
        if kind not in {"slot", "callout"} or heister == "Hoxton":
            continue
        if heister == "Rust":
            out |= event_set(r["event_ids"])
        else:
            out |= event_set(r["slot_event_ids"]) or event_set(r["event_ids"])
    hoxton_maps = set().union(*(event_set(r["slot_event_ids"]) for r in hoxton_takes)) \
        if hoxton_takes else set()
    if hoxton_maps:
        out |= hoxton_maps
    elif hoxton_takes:
        out |= set().union(*(event_set(r["event_ids"]) for r in hoxton_takes))
    return out


def sydney_rows_for_slot(slot: str, token: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Sydney reference rows for a slot, using a fine label whenever one is unambiguous."""
    candidates = [r for r in rows if r["intent"] == token]
    family, _, unit = slot.partition(".")
    aliases = SYDNEY_UNIT_ALIASES.get(unit, ())
    if family in {"kill", "mark"} and aliases:
        if family == "kill":
            allowed = {f"{alias} kill" for alias in aliases}
        else:
            allowed = set(aliases) | {f"{alias} marked" for alias in aliases}
        return [r for r in candidates if normalize_sydney_category(r["category"]) in allowed]
    if slot in SYDNEY_THROWABLE_STEMS:
        allowed = SYDNEY_THROWABLE_STEMS[slot]
        return [r for r in candidates if normalize_sydney_category(r["category"]) in allowed]
    if slot.startswith("call_teammate."):
        name = slot.rsplit(".", 1)[-1]
        if name not in SYDNEY_CALL_NAMES:
            return []
        return [r for r in candidates if normalize_sydney_category(r["category"]) == name]
    return candidates


def build() -> list[dict[str, str]]:
    """Build one row per sheet event, combining all of its reference evidence.

    Slots are only an internal way to find the ledger rows associated with an event. They are
    deliberately not keys in the output: the sheet supplies the event id and gloss, and an event
    shared by several ledger slots has one row containing the distinct evidence from all of them.
    """
    sheet = sheet_events()
    hila, hoxton, rust, sydney = (rows_of("hila"), rows_of("hoxton"), rows_of("rust"),
                                  rows_of("sydney"))
    slots: dict[str, str] = {}
    for r in hila + hoxton + rust:
        if r["category"] and r["intent"] and not EVENT_CATEGORY.match(r["category"]):
            slots.setdefault(r["category"], r["intent"])
    for token in TOKEN_EVENTS:
        slots.setdefault(token, token)

    english_refs: dict[str, list[str]] = {}
    references: dict[str, list[dict[str, str]]] = {}
    sydney_refs: dict[str, list[dict[str, str]]] = {}
    for slot in sorted(slots):
        token = slots[slot]
        h = [r for r in hila if r["category"] == slot]
        hx = [r for r in hoxton if r["category"] == slot]
        r_ = [r for r in rust if r["category"] == slot]
        s = sydney_rows_for_slot(slot, token, sydney)
        canonical = canonical_events_of(h + hx + r_)
        # Hila's declarative strict-switch exceptions are real pack routes.
        canonical |= {redirect.event for redirect in HILA_CONFIG.beardlib_event_redirects
                      if redirect.slot == slot}
        canonical |= event_set(MISSION_SLOT_EVENTS.get(slot, ""))
        canonical |= event_set(TOKEN_EVENTS.get(slot, ""))
        # The sheet filters the ids and supplies their glosses; ledger maps only locate evidence.
        events = sorted(e for e in canonical if e in sheet)
        if not events:
            continue
        reference = [r for r in h + hx + r_ if not (r["status"] or "").startswith("shipped_")]
        en_reference = english(h) or english(hx) or english(r_) or english(s)
        for event in events:
            english_refs.setdefault(event, [])
            if en_reference and en_reference not in english_refs[event]:
                english_refs[event].append(en_reference)
            references.setdefault(event, []).extend(reference)
            sydney_refs.setdefault(event, []).extend(s)

    out: list[dict[str, str]] = []
    for event in sorted(references):
        out.append({
            "event_ids": event,
            "intent_gloss": sheet[event],
            "en_reference": " | ".join(english_refs[event]),
            "reference_lines": takes(references[event], column="community_line", limit=6),
            "sydney_same_intent": takes(sydney_refs[event], column="community_line", limit=6),
        })
    return out


def markdown(rows: list[dict[str, str]]) -> str:
    """Render the companion summary from the same rows as the CSV."""
    ledger = read_ledger(voices_path(VOX))
    read_rows = [r for r in ledger if not r["category"].strip() and r["intent"] != "unclassified"]
    left_rows = [r for r in ledger if r["intent"] == "unclassified"]
    read_by_token = Counter(r["intent"] for r in read_rows)
    left_by_line: Counter[str] = Counter()
    left_reason: dict[str, str] = {}
    for r in left_rows:
        text = r["line"] or r["whisper_line"] or r["cut_line"] or r["community_line"]
        left_by_line[text] += 1
        left_reason[text] = line_readings.reason_for(text, r["whisper_line"], r["community_line"])
    md = [
        "# Intent audit: sheet events and reference evidence",
        "",
        "> Generated by `tools/audit_intents.py` from `voice_lines_vox/voices.csv` and",
        "> `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv`. Do not hand-edit;",
        "> re-run the tool. The table (`intent_audit.csv`) is the machine copy of this pass.",
        "",
        "The reference sheet is authoritative for `event_ids` and `intent_gloss`. Each row contains",
        "one sheet event and the sheet's own words for it; there is no `slot` column. For example,",
        "`v33` becomes `v33 | Where's the manager!?`. The older bookkeeping columns (`intent`,",
        "`id_event_ids`, `id_event_provenance`, `sheet_event_names`, the four pack-take columns,",
        "`verdict`, `note`) are gone (D175). Findings from the earlier slot-based reading remain in",
        "`docs/pd2-las/DECISIONS.md`.",
        "",
        f"- `{len(rows)}` rows; one row for each distinct sheet event in the audit.",
        "",
        "## The table",
        "",
        "| event | the sheet's words | English reference | reference line | Sydney |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        md.append(f"| `{r['event_ids']}` | {r['intent_gloss']} | "
                  f"{r['en_reference']} | {r['reference_lines']} | {r['sydney_same_intent']} |")
    md += [
        "",
        "`en_reference` is the line a pack records for the slot, `reference_lines` is non-pack",
        "evidence (left-vanilla community wording) and `sydney_same_intent` is Sydney's line on the",
        "same token. All three are read from `voices.csv`; none of them is a route and none is",
        "written by hand. Reference evidence is collected from ledger rows; legacy slot",
        "correspondences are not emitted as audit routes and never override the sheet.",
        "",
        "## Lines read off the text (D165)",
        "",
        f"`intent` said `unclassified` for {len(read_rows) + len(left_rows)} rows: no slot upstream,",
        "so nothing said what the take was for. The English line says plenty — `Here's one!`,",
        "`Shit's stuck.`, `We're through!`, `Get stuffed, you arseholes!` — so each was read as a",
        "**whole line** against `tools/vo/readings.py`. A reading writes the token only: `category`",
        "stays blank, because the line says what the take *does*, never which slot it sits in. No",
        "substring matches, no keywords: `Hurry up.` is read and `Can you bloody hurry up?` is its",
        "own line.",
        "",
        f"- `{len(read_rows)}` rows carry a reading (`review` tag `read_from_line`), in",
        f"  `{len(read_by_token)}` tokens:",
        "",
        "| token | rows | why the line is read this way |",
        "| --- | --- | --- |",
    ]
    md += [
        f"| `{token}` | {n} | {line_readings.why(token)} |"
        for token, n in sorted(read_by_token.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    md += [
        "",
        f"- `{len(left_rows)}` rows stay `unclassified` (`review` tag `not_read`), and each says",
        "  why in its own `notes` cell — a garbled line, a one-word question with no object, a",
        "  `use this` that never names the thing. A leftover is read and rejected, not skipped:",
        "",
        "| the line | rows | why it stays `unclassified` |",
        "| --- | --- | --- |",
    ]
    md += [
        f"| {line} | {n} | {left_reason.get(line, '')} |"
        for line, n in sorted(left_by_line.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    md += [
        "",
        "## The numbers",
        "",
        f"- `{len(rows)}` event rows; evidence from shared slots is combined without duplicate event ids.",
        f"- `{len(read_rows)}` of the table's {len(ledger):,} ledger rows answer no slot at all and",
        f"  are read off their line; `{len(left_rows)}` say why they cannot be read (D165).",
        f"- `{len(all_tokens())}` intent tokens stay the closed vocabulary of `tools/vo/intents.py`;",
        "  this table no longer prints them, because the sheet never named them.",
        "",
    ]
    return "\n".join(md)


def write(rows: list[dict[str, str]]) -> None:
    # the VO tables are LF-only, no BOM: keep that convention rather than csv's CRLF default
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    OUT_MD.write_text(markdown(rows), encoding="utf-8")


def main() -> int:
    rows = build()
    expected_md = markdown(rows)
    if "--check" in sys.argv:
        with OUT_CSV.open(newline="", encoding="utf-8") as f:
            have = list(csv.DictReader(f))
        stale = []
        if have != rows:
            stale.append(OUT_CSV.name)
        if not OUT_MD.exists() or OUT_MD.read_text(encoding="utf-8") != expected_md:
            stale.append(OUT_MD.name)
        if stale:
            print(f"intent audit is stale ({', '.join(stale)}): run "
                  "`python3 tools/audit_intents.py`", file=sys.stderr)
            return 1
        print(f"intent_audit: up to date ({len(rows)} rows, CSV and Markdown)")
        return 0
    write(rows)
    print(f"wrote {OUT_CSV.relative_to(ROOT)} ({len(rows)} rows) and {OUT_MD.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
