"""Write `voice_lines_vox/intent_audit.csv`: every slot, its events, its lines, and a judgement.

D147 was a reading pass, not a script: every take of every pack was read against what its slot
*is*. That pass found real mislabels (`SWAT подкатил!` is a SWAT-van line, so a vents bark is not
the same intent; `Считу, пизда!` is «щиту», i.e. it *does* name the shield; `mission.vents` and
`callout.vents` are not `assault.incoming`) and a long tail of takes that only *sound* off-intent.

The findings are worth keeping, but a chat verdict is not reproducible. This tool turns the pass
into a tracked table: for each slot, the event ids, the event **names the reference sheet itself
gives**, the English reference line, every pack take, and a verdict.

* one column of lines per bank that voices the slot (`hila_takes`, `hila_mission_takes`,
  `hoxton_takes` for Arivus, `rust_takes`, `sydney_same_intent`), because a position that only a
  second bank reaches is still a position: reading one column left the 41 mission positions, the
  79 Arivus positions and every Sydney row blank (D159);
* `event_ids` contains canonical slot/take-route events and explicit mission stand-ins. Raw
  numeric-ID `event_ids` are **not** unioned into it: D157 deliberately retains those source links
  even when they belong to another slot or are marked `never fire`. They are preserved separately
  in `id_event_ids`, with `id_event_provenance` stating row status (`shipped-id`, `reference`,
  `recorded-id`, `unshipped`), review/source labels (`id-absent`, `ear-check`, `slot-map`,
  `event-category`, `linked-note`/`linked-note-partial`), and `never-fire` only for IDs named by
  an explicit linked note. A shipped ID is evidence about that row, not proof that the event fires
  in game.
* `verdict` aggregates the slot finding and the actual per-take exceptions in `TAKES` below:
  `match`, `sarcasm` / `register` / `homonym` for a take that only sounds off-intent, and
  `mismatch` for a real error. Every `TAKES` key must match a displayed take or generation fails.
* `reference_lines` holds non-pack reference evidence on token-only rows; left-vanilla and
  reference-bank lines are never presented as shipped pack takes. Sydney's fine labels are used
  for unit kills/marks and throwable types; other broad comparisons remain token-level reference,
  not slot-route evidence.

Run `python3 tools/audit_intents.py` after a ledger rebuild; `--check` fails if either tracked
output is stale. The markdown summary beside it (`intent_audit.md`) is generated too, so the prose
cannot drift from the table.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
SHEET = ROOT / "references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv"
OUT_CSV = VOX / "intent_audit.csv"
OUT_MD = VOX / "intent_audit.md"

sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import readings as line_readings  # noqa: E402
from vo.hila import CONFIG as HILA_CONFIG  # noqa: E402
from vo.intents import SYDNEY_CALL_NAMES, all_tokens, normalize_sydney_category  # noqa: E402
from vo.ledger import read_heister, read_ledger, voices_path  # noqa: E402

FIELDS = ("slot", "intent", "intent_gloss", "event_ids", "id_event_ids", "id_event_provenance",
          "sheet_event_names", "en_reference",
          # one column per bank that voices the slot: Miranda's two Hila banks, Arivus over
          # Hoxton, Geralt over Rust. Token-only reference evidence is not mislabeled as a pack
          # take; Sydney's column is a reference comparison, not a route.
          "hila_takes", "hila_mission_takes", "hoxton_takes", "rust_takes", "reference_lines",
          "sydney_same_intent", "verdict", "note")

#: a Hoxton category that is an event id rather than a slot name (`p42`, `v05`, `p22|p23`)
EVENT_CATEGORY = re.compile(r"^[a-z]+\d+(?:\|[a-z]+\d+)*$")

#: What the pass concluded about a slot, when the slot itself was the finding.
SLOT_NOTES: dict[str, tuple[str, str]] = {
    "assault.ready": ("match", "g50/p23 are 'Get ready for action'; the pack slot keeps the "
                               "broad `assault_state` token. Sydney's finer `assault_start` token "
                               "is a separate token-only position, not a reason to retoken these "
                               "rows. Unrelated numeric-ID links remain in `id_event_ids`"),
    "assault.incoming": ("match", "p22/g70/p05 are wave-start / police-arrival barks and keep "
                                  "the pack's broad `assault_state` token; p34/p39/p40 and other "
                                  "per-ID links are raw provenance. Geralt's «SWAT подкатил!» and "
                                  "Arivus's «SWAT приехал!» (both SWAT-van arrivals) sit on "
                                  "`mission.swat_van` (p42)"),
    "assault.retreat": ("register", "«Назад к работе!» is p24's own event text (assault over), "
                                   "so it is the same intent as Miranda's 'pulling back'; canonical "
                                   "events are p24|g51 (`assault_end`), while g24/v08 remain raw "
                                   "ID provenance"),
    "mission.swat_van": ("match", "van-specific: it shares `mission_assault_incoming` with "
                                  "`callout.vents` before D147, hence the split"),
    "kill.shield": ("sarcasm", "«Считу, пизда!» is «щиту» (dative of щит) — it *does* name the "
                               "shield; only the delivery is crude"),
    "kill.dozer": ("sarcasm", "«Изда жирному!» is «пизда жирному» — a dozer kill confirm by insult; "
                              "Miranda's 'Fat ass is down!' is the English counterpart (neither names "
                              "the unit word)"),
    "kill.medic": ("sarcasm", "«Подорожник приложи!» ('put a plantain on it') is sarcasm, still a "
                              "medic kill confirm; g36x_any is 'Medic Killed', while f47x_any "
                              "('There's a Medic!') is mark.medic ID provenance"),
    "kill.sniper": ("match", "g35x_any is 'Sniper Killed'; f34x_any/f34y_any ('Spot Sniper' / "
                             "'Oh Shit Sniper!') belong to mark.sniper and remain only as raw ID "
                             "provenance here"),
    "mark.sniper": ("match", "f34x_any/f34y_any are the sniper-spotting events; g35x_any is "
                             "kill.sniper and p43 is raw mission-ID provenance, not canonical "
                             "mark.sniper evidence"),
    "kill.taser": ("sarcasm", "«В жопу себе свой шокер засунь!» names the taser's own weapon"),
    # D149/D168: three grab orders moved to `callout.loot_move` (v51), and p28 ("all bags")
    # moved off `loot.secured` (p27, single bag) onto `mission.got_all` (p28|v22).
    "loot.secured": ("match", "p27 confirms one secured bag; the three grab orders answer v51 "
                              "on `callout.loot_move` and the 'all bags' takes answer p28|v22 "
                              "on `mission.got_all`. Some ID rows retain p27|p28 as source "
                              "provenance, but p28 is not a canonical loot.secured event"),
    "inspire.get_up": ("homonym", "'Don't you fucking dare!' is the f36x Inspire surge, not a "
                                  "refusal: same intent as 'Get up!'. Miranda's 'Pull yourself "
                                  "together! You've been through worse!' sits on `revive.critical` "
                                  "(her `inspire.get_up` #3 is 'Get up and walk it off, you cry "
                                  "baby!'). Arivus's «Ты выглядишь плохо, ещё раз не выживешь!» "
                                  "is an `s09c` last-down warning, shipped only on his `s09c` ids "
                                  "(his `f36x_any` Inspire ids stay vanilla). That intentional "
                                  "numeric-ID exception stays visible in `id_event_ids`, separately "
                                  "from canonical f36x_any"),
    "downed.want_fight": ("register", "s05a_sin is 'come heal me'; «Давай! Делай, что нужно!» asks "
                                      "for the same thing in Geralt's register"),
    "caution.wait": ("match", "647665008 and 648546553 have g67 as their direct HIRC parent, "
                              "retained as raw per-ID evidence. The canonical f48x_any slot map stays "
                              "unchanged because g67 already belongs to curse.slow"),
    "move.coming": ("match", "p19 remains the canonical shared map. Exclusive ID 407710018 keeps "
                             "r02a_sin as raw per-ID evidence and uses the alternate 'On my way!' "
                             "take for the game's revive response; 419538427's equivalent alternate "
                             "delivery keeps the expanded pool's deal free of adjacent repeats"),
    "civ.dontmove": ("match", "f03b_any remains the canonical pool label. IDs 35750267, 157308488 "
                              "and 230563670 retain their numeric takes on f03a_sin/f03a_plu; only "
                              "their shared f48x_any assault event uses the strict rb21+assault "
                              "move.hold redirect. Their raw event cells record all three exact routes"),
    "move.hold": ("homonym", "'Hold on!' is 'hang tight' (g16 Keep Defending), not a revive. "
                             "f48x_any is a separate strict rb21+assault BeardLib exception; g16, "
                             "f48x_any control and every other heister keep their numeric routes"),
    # D150 renames. The ids and takes already answered the right event in both of these; the slot
    # name, `cut_line` and token were taken from a neighbouring bark and were what was wrong.
    "cop.kneel": ("register", "l02x orders a cop to kneel; no dedicated Geralt kneel take exists, "
                                 "so the pack reuses his cop.hands surrender threat «Сдавайся или пристрелю!» "
                                 "(Surrender or I'll shoot) rather than playing vanilla Rust"),
    "civ.watch": ("match", "g27 is 'Watch the Civilians' (was named `civ.killthreat` with the "
                           "`cut_line` 'Bunker down', a `civ.down` bark); the token is `watch_civs`, "
                           "the same intent as `civ.ties`"),
    "nade.general": ("match", "owner 2026-12-18: `nade.flash` was still the wrong name. g41x_any is "
                              "the FLASHBANG *reaction* (`Blinded!`, `Я ослеп!`), not the shout for "
                              "throwing one, so the slot is `nade.general` — a generic reaction bark. "
                              "The throw keeps its own slot (`nade.grenade`, g43). g42x_any is "
                              "TEARGAS and remains raw ID provenance on shared-sequence rows, not a "
                              "second flash event"),
    "nade.grenade": ("match", "g43 is 'Grenade! (Throwing)'; mask, Inspire, curse and other "
                              "numeric-ID links are raw provenance, not grenade events"),
    "nade.smoke": ("match", "g40x_any is 'SMOKE!'; g41x_any is FLASHBANG and the other per-ID "
                            "links are raw provenance"),
    "callout.computer_done": ("match", "v24 is 'The Computer is done'; p08/p09 are computer-jam "
                                       "events. IDs 14838561 and 132611538 have sheet-supported "
                                       "slot_event_ids=v24 metadata with their legacy per-ID cells "
                                       "retained as provenance; the direct take rows independently "
                                       "supply the canonical v24 route. ID 199619767 remains p08|p09 "
                                       "and flagged for review: its community row is blank, no raw ID occurrence "
                                       "was found in the extracted v145 banks, and only its stored "
                                       "Whisper draft supports computer-done. ID 238171104 also has "
                                       "a blank sheet row/no raw occurrence and remains id_absent; "
                                       "336667434 has a raw occurrence but retains d01x_sin|d02x_sin "
                                       "as never-fire provenance; raw scans are not semantic HIRC verification"),
    "mark.generic": ("mismatch", "f42/f45 are generic 'look out' shouts, and both ids say so "
                                 "(Miranda's are 'Watch the cameras' / 'Stay off the cameras', and "
                                 "Geralt has no take for the four ids - they play vanilla). The "
                                 "token `mark_special` is truthful; the slot is misnamed upstream "
                                 "as 'Camera'. Not renamed: the ids' own readings disagree. The "
                                 "six documented g23 bank-mismatch exceptions remain in raw "
                                 "`id_event_ids`, not in canonical f42_any|f45x_any"),
    "mark.dozer": ("register", "the sheet's f30x is 'Spot BullDozer' / 'Oh Shit BullDozer!' — "
                               "Miranda's shared cut_line ('Take out the armor') is a paraphrase; "
                               "her takes say 'Dozer!' / 'It's Dozer!' / 'Dozer spotted!'"),
    "spot.place": ("homonym", "g14/g92/v04 are 'this is the place' / 'found it'; v32 remains "
                              "raw mission-ID slot-map provenance, not a canonical route"),
    "pager.clear": ("register", "Geralt's pager takes are jokes about a quiet post; they still "
                                "answer the pager"),
    "callout.found_another": ("match", "v06 'Found another one' — kept distinct from v04 'Found it'"),
    "callout.find_him": ("match", "v41 'C'mon find him' — kept distinct from v39 'Find the target'"),
    "callout.search_place": ("match", "v38 'Search the place' — kept distinct from v44 'Keep looking'"),
    # the D147 split's slot is `mission.oneoff_get_keycard`; keyed on `mission.keycard_needed` the
    # note named a slot no row carries, so it never landed in the table
    "mission.oneoff_get_keycard": ("match", "'Get the keycard!' is a need, not a find: split from "
                                            "`mission_keycard_found`"),
}

#: takes that need a word, keyed by (heister, slot, the line). Everything else is `match`.
TAKES: dict[tuple[str, str, str], tuple[str, str]] = {
    ("Hila", "kill.dozer", "Fat ass is down!"): ("sarcasm", "dozer kill confirm by insult — names no unit word"),
    ("Rust", "kill.shield", "Считу, пизда!"): ("sarcasm", "«щиту» (dative) — names the shield"),
    ("Rust", "kill.dozer", "Изда жирному!"): ("sarcasm", "«пизда жирному» — names no unit word"),
    ("Rust", "kill.medic", "Подорожник приложи!"): ("sarcasm", "plantain joke, still a kill confirm"),
    ("Rust", "kill.taser", "В жопу себе свой шокер засунь!"): ("sarcasm", "names the taser's weapon"),
}

#: Sydney's one label that both of her tables use with different meanings
SYDNEY_LOOSE = {"Objective Complete?"}

#: Which vanilla event a `mission.*` position stands in for (D160).
#:
#: Miranda's mission-bank IDs are dealt by numeric ID, not by this correspondence table. Their
#: blank event cells therefore do not define a shared route. The D146/D147 reading settled which
#: vanilla event each position answers — the sheet name is quoted beside the token in
#: `tools/vo/intents.py` — so the audit states that correspondence here instead of leaving the
#: column blank. It is not a redirect: a separate, explicit take row (including a Rust direct
#: callout or a Hoxton `mission.*` callout) can still supply a real route through
#: `canonical_events_of`, and that route remains distinct from mission-bank ID provenance.
#:
#: Every id below is the one named in the vocabulary's own comment for the slot, and
#: `test_the_audit_reads_every_bank_that_voices_a_position` pins the ones the user cited (the SWAT
#: van, all three keycard positions, the vents). `mission.keycard_worked` and `mission.bad_feeling`
#: are the two the sheet names outright and the vocabulary left unquoted. A position is *not*
#: listed when the sheet has no event that means the same thing (or the only candidate already
#: answers a different position: `mission.back_to_work` is p24, which `assault.retreat` owns;
#: `mission.chopper` is p41, which is `mission_hero_chopper`; `mission.oneoff_get_keycard` is a
#: need against v11's pickup).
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
    "mission.keycard_worked": "p30|v12",   # "Using a keycard!" / "BEEP BEEP MOTHERFUCKER (use Keycard)"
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
    "mission.wall_breached": "v14",        # "Knock Knock, We make our own doors (Blow mission C4)"
    "mission.were_in": "v03",              # "We're in, We're Through"
    "mission.what_now": "v36",             # "Fuck! Now what?"
}

#: Which vanilla event(s) a token-only position stands in for (D166).
#: Unlike `MISSION_SLOT_EVENTS`, these rows are not `mission.*` pack slots — no pack slot carries
#: the token — and their sheet events may also sit under a coarser regular slot (`tech.*`, intent
#: `objective_tech`). Correspondence only, never a route.
TOKEN_EVENTS: dict[str, str] = {
    "mission_comp_jam": "d03_plu|d04_plu",                     # Computer Jammed (and again)
    "mission_drill_jam": "d01x_sin|d02x_sin|d03_sin|d04_sin",  # Drill / Thermal Lance Jammed (and again)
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
    """One heister's rows of the one voice table, in slot/take order (D164).

    The table is ordered by bank, kind and numeric id — which is what a reader wants and not what
    this pass wants: it reads a slot's takes in play order, and it shows "the first six lines" of a
    bank. Sorting here keeps that independent of how the table happens to be ordered.
    """
    rows = read_heister(name, VOX)
    return sorted(rows, key=lambda r: (r["bank"], r["category"], int(r["take_index"] or 0),
                                       r["kind"], int(r["stream_id"] or 0)))


def takes(rows: list[dict[str, str]], pred, column: str = "pack_line", limit: int = 0) -> str:
    """The distinct lines `pred` picks out of `rows`, joined by ` | `.

    `column` is what holds the line: `pack_line` for a bank that ships a take. A reference bank
    has no pack line at all (Sydney ships nothing), so her lines come from the community sheet
    wording, falling back to the Whisper draft of her own audio. `limit` keeps a many-take
    reference bank readable: the cell lists the first `limit` lines and says how many are left.
    """
    seen: list[str] = []
    for r in rows:
        line = (r[column] or r["whisper_line"]).strip()
        if pred(r) and line and line not in seen:
            seen.append(line)
    if limit and len(seen) > limit:
        return " | ".join(seen[:limit]) + f" … +{len(seen) - limit}"
    return " | ".join(seen)


def english(rows: list[dict[str, str]]) -> str:
    """The first English reference line any of `rows` carries.

    `cut_line` is a take's curated text and the sheet wording is the reference; the Whisper draft and
    the derived `line` are the last resorts, so a token whose takes are id rows (a line-read
    token such as `taunt`, D165) still names its line instead of leaving the cell blank.
    """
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

    Hila and Rust's non-mission `slot_event_ids` are the cross-heister slot map.
    Rust's take rows additionally carry the actual BeardLib redirects in `event_ids`.
    Arivus is id-keyed: its ID rows can retain source events or every ID reusing a
    clip, so its take rows supply the canonical map, falling back to `event_ids`
    only for direct callouts with no separate slot field. Mission-bank ID rows never
    define a shared slot's events (D162). There is deliberately no ID-only fallback:
    an exceptional Hoxton ID slot map is provenance, not an automatic redirect.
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
            # These are the actual `<redirect>` IDs, including D169's local extras.
            out |= event_set(r["event_ids"])
        else:
            out |= event_set(r["slot_event_ids"]) or event_set(r["event_ids"])

    # Do not mix a blank direct-callout row's raw event cell into a populated
    # canonical map merely because another take row has one.
    hoxton_maps = set().union(*(event_set(r["slot_event_ids"]) for r in hoxton_takes)) \
        if hoxton_takes else set()
    if hoxton_maps:
        out |= hoxton_maps
    elif hoxton_takes:
        out |= set().union(*(event_set(r["event_ids"]) for r in hoxton_takes))

    return out


EVENT_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
LINKED_NOTE = re.compile(r"\(linked:\s*([^)]*)\)")


def _note_clause(notes: str, start: int, end: int) -> str:
    """The semicolon/pipe-delimited note clause containing one parsed note.

    Bank and linked checks can occur in the same ledger cell. Restricting the
    never-fire test to this clause prevents one check from labeling another.
    """
    left = max(notes.rfind(";", 0, start), notes.rfind(" | ", 0, start))
    right = [pos for pos in (notes.find(";", end), notes.find(" | ", end)) if pos >= 0]
    return notes[left + 1:min(right) if right else len(notes)]


def linked_note_events(row: dict[str, str]) -> tuple[set[str], bool, set[str]]:
    """Return linked events, truncation state, and events explicitly marked never-fire.

    The bank notes are evidence, not a second routing table. A few old notes say
    `+13 more`; their readable prefix is retained with a `linked-note-partial`
    label rather than silently inventing the missing IDs. `(bank: ...)` notes are
    deliberately not parsed as linked events.
    """
    events: set[str] = set()
    never_fire: set[str] = set()
    partial = False
    notes = row.get("notes", "")
    for match in LINKED_NOTE.finditer(notes):
        clause_never_fire = "never fire" in _note_clause(notes, match.start(), match.end())
        for value in match.group(1).split("|"):
            value = value.strip()
            if not value:
                continue
            if not EVENT_NAME.fullmatch(value):
                partial = True
                continue
            events.add(value)
            if clause_never_fire:
                never_fire.add(value)
    return events, partial, never_fire


def id_event_records(rows: list[dict[str, str]], canonical: set[str] | frozenset[str] = frozenset(),
                     *, include_categories: bool = False) -> dict[str, set[str]]:
    """Raw ID evidence -> provenance labels, without promoting it to a slot route.

    Structured per-ID `event_ids` are retained. Noncanonical ID `slot_event_ids`
    are retained with `slot-map`, which preserves intentional exceptions such as
    Hoxton's inspire wiring. Event-keyed categories are included only for token-only
    rows, where they are reference evidence rather than a competing pack slot.
    `never-fire` belongs only to IDs in the row's explicit `linked:` note; it must
    not be copied onto every event on that row.
    """
    records: dict[str, set[str]] = defaultdict(set)
    canonical = set(canonical)
    for r in rows:
        if r["kind"] != "id":
            continue
        status = r.get("status", "")
        state = r.get("state", "")
        if status.startswith("shipped_") or state.startswith(("shipped", "fallback")):
            row_status = "shipped-id"
        elif status == "reference" or state == "reference bank (no pack)":
            row_status = "reference"
        elif status == "recorded":
            row_status = "recorded-id"
        else:
            row_status = "unshipped"
        labels = {row_status}
        review = set((r.get("review", "") or "").split(","))
        if "id_absent" in review:
            labels.add("id-absent")
        if "ear_check" in review:
            labels.add("ear-check")
        linked, partial, never_fire = linked_note_events(r)
        linked_labels = labels | {"linked-note-partial" if partial else "linked-note"}

        def mark_linked(event: str) -> None:
            records[event].update(linked_labels)
            if event in never_fire:
                records[event].add("never-fire")

        for event in event_set(r["event_ids"]):
            records[event].update(labels)
            if event in linked:
                mark_linked(event)
        for event in event_set(r["slot_event_ids"]) - canonical:
            records[event].update(labels | {"slot-map"})
            if event in linked:
                mark_linked(event)
        if include_categories and EVENT_CATEGORY.fullmatch(r.get("category", "")):
            for event in event_set(r["category"]):
                records[event].update(labels | {"event-category"})
                if event in linked:
                    mark_linked(event)
        for event in linked:
            mark_linked(event)
    return records


def id_events_of(rows: list[dict[str, str]], canonical: set[str] | frozenset[str] = frozenset(),
                 *, include_categories: bool = False) -> list[str]:
    """The raw/reference IDs retained beside, not merged into, canonical events."""
    return sorted(id_event_records(rows, canonical, include_categories=include_categories))


def id_event_provenance(rows: list[dict[str, str]],
                        canonical: set[str] | frozenset[str] = frozenset(),
                        *, include_categories: bool = False) -> str:
    """Row-status and source labels for each raw ID event; not a claim that it fires."""
    records = id_event_records(rows, canonical, include_categories=include_categories)
    return "; ".join(f"{event}={'+'.join(sorted(records[event]))}"
                     for event in sorted(records))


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


def sydney_rows_for_slot(slot: str, token: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Sydney reference rows for a slot, using a fine label whenever one is unambiguous.

    Other families intentionally fall back to the broad token: the column is named
    `sydney_same_intent`, not `sydney_same_slot`, and the generated documentation says that such
    cells are comparisons rather than route evidence. Named calls and generic `hey_you` are not
    interchangeable, so a name-specific slot gets only that name and generic gets no named calls.
    """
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


VERDICT_SEVERITY = {"match": 0, "homonym": 1, "register": 1, "sarcasm": 1, "mismatch": 2}


def audit_verdict(slot: str, hila: list[dict[str, str]], hoxton: list[dict[str, str]],
                  rust: list[dict[str, str]], used: set[tuple[str, str, str]]) -> tuple[str, str]:
    """Aggregate the slot finding and the exceptions on the takes actually displayed.

    Identical wording repeated across numeric IDs is one finding; distinct heisters and distinct
    takes remain distinct. A more severe take finding raises the row verdict, while a slot-level
    finding such as `mark.generic`'s `mismatch` is never diluted by an ordinary take.
    """
    verdict, slot_note = SLOT_NOTES.get(slot, ("match", ""))
    findings: set[tuple[str, str, str, str]] = set()
    groups = (
        ("Hila", hila, lambda r: r["bank"] in {"regular_vox", "robbers_mission_gen"}),
        ("Hoxton", hoxton, lambda r: r["kind"] in {"slot", "callout"}),
        ("Rust", rust, lambda r: r["kind"] in {"slot", "callout"}),
    )
    for heister, rows, pred in groups:
        for r in rows:
            if not pred(r):
                continue
            line = (r["pack_line"] or r["whisper_line"]).strip()
            key = (heister, slot, line)
            if key not in TAKES:
                continue
            used.add(key)
            take_verdict, take_note = TAKES[key]
            findings.add((heister, line, take_verdict, take_note))
    notes = [slot_note] if slot_note else []
    for heister, line, take_verdict, take_note in sorted(findings):
        if VERDICT_SEVERITY[take_verdict] > VERDICT_SEVERITY[verdict]:
            verdict = take_verdict
        finding = f"{heister} take {line!r} [{take_verdict}]"
        notes.append(f"{finding}: {take_note}" if take_note else finding)
    return verdict, "; ".join(notes)


def ensure_take_coverage(used: set[tuple[str, str, str]]) -> None:
    """Fail generation when a per-take exception is dead code or its wording has drifted."""
    missing = sorted(set(TAKES) - used)
    if missing:
        raise ValueError(f"TAKES entries match no displayed take: {missing}")


def build() -> list[dict[str, str]]:
    gloss = all_tokens()
    sheet = sheet_events()
    hila, hoxton, rust, sydney = (rows_of("hila"), rows_of("hoxton"), rows_of("rust"),
                                  rows_of("sydney"))
    # the audit is keyed by *pack slot*: Hila's two banks, Arivus's Hoxton slots and Rust's clip
    # slots. Hoxton's event-keyed categories (`p42`, `v05`) are events, not slot names, and all 21
    # of them are vanilla — they add no position the table does not already have. Sydney's `.docx`
    # labels are not slots (499 of them), so her takes attach to a slot by sharing its token.
    slots: dict[str, str] = {}
    for r in hila + hoxton + rust:
        if r["category"] and r["intent"] and not EVENT_CATEGORY.match(r["category"]):
            slot = r["category"]
            slots.setdefault(slot, r["intent"])
    out = []
    used_takes: set[tuple[str, str, str]] = set()
    for slot in sorted(slots):
        token = slots[slot]
        h = [r for r in hila if r["category"] == slot]
        hx = [r for r in hoxton if r["category"] == slot]
        r_ = [r for r in rust if r["category"] == slot]
        s = sydney_rows_for_slot(slot, token, sydney)
        # Canonical route/correspondence is separate from raw numeric-ID provenance (D157/D170).
        canonical = canonical_events_of(h + hx + r_)
        # Hila's declarative strict-switch exceptions are real pack routes, but are deliberately
        # not folded into the shared numeric-ID slot map used by takes.load_slot_events().
        canonical |= {redirect.event for redirect in HILA_CONFIG.beardlib_event_redirects
                      if redirect.slot == slot}
        events = sorted(canonical | event_set(MISSION_SLOT_EVENTS.get(slot, "")))
        raw_rows = h + hx + r_ + s
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        verdict, note = audit_verdict(slot, h, hx, r_, used_takes)
        out.append({
            "slot": slot,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
            "id_event_ids": "|".join(id_events_of(raw_rows, canonical)),
            "id_event_provenance": id_event_provenance(raw_rows, canonical),
            "sheet_event_names": names,
            # the English reference, from whichever pack names the slot first
            "en_reference": english(h) or english(hx) or english(r_) or english(s),
            "hila_takes": takes(h, lambda r: r["bank"] == "regular_vox"),
            # Hila's mission bank is a second recording of 41 mission slots plus 8 shared ones:
            # reading only `regular_vox` left every `mission.*` position — the SWAT van, all
            # three keycard positions — with no line at all (D159).
            "hila_mission_takes": takes(h, lambda r: r["bank"] == "robbers_mission_gen"),
            # Arivus over Hoxton: its takes are the clip rows, one per take, not the id rows'
            # multi-take pools (3 slots quote a neighbouring slot's take in that pool)
            "hoxton_takes": takes(hx, lambda r: r["kind"] in ("slot", "callout")),
            # D151: a BeardLib take is a `slot`/`callout` row now, not the old flat `clip`
            "rust_takes": takes(r_, lambda r: r["kind"] in ("slot", "callout")),
            "reference_lines": "",
            # Fine Sydney labels filter unit/throwable families; other cells are explicitly broad
            # same-token reference, not evidence that her label is this pack slot.
            "sydney_same_intent": takes(s, lambda r: True, column="community_line", limit=6),
            "verdict": verdict,
            "note": note,
        })
    ensure_take_coverage(used_takes)

    # A declared intent with no position is a hole a reader cannot see (D163). Sydney's `.docx`
    # labels are not slots — `Assault Advice`, `Hack Stopped`, `Objective Explosion?` — so the
    # tokens only she speaks had no row at all; each gets one, named after the token, with her
    # reference lines attached by intent. `unclassified` is the same thing for "no category anywhere".
    # the token-only notes count rows in the *whole* table, Clover included: the audit's four bank
    # lists above do not carry her (she ships nothing), but a line-read token's evidence is her
    # mission-bank lines as much as anyone's
    everything = read_ledger(voices_path(VOX))
    covered = {row["intent"] for row in out}
    carried = {r["intent"] for r in hila + hoxton + rust + sydney if r["intent"]}
    for token in sorted(carried - covered):
        s_ = [r for r in sydney if r["intent"] == token]
        other = [r for r in hila + hoxton + rust if r["intent"] == token]
        carry = [r for r in everything if r["intent"] == token]
        # No pack slot carries a token-only row. Keep non-Sydney reference/line-read evidence in
        # its own column rather than presenting left-vanilla IDs as Arivus/Geralt/Miranda takes.
        reference = [r for r in carry if r["heister"] != "Sydney" and r["kind"] == "id"
                     and not r.get("status", "").startswith("shipped_")]
        canonical = event_set(TOKEN_EVENTS.get(token, ""))
        events = sorted(canonical)
        # Token-only rows have no pack take column. Keep all their ID/reference
        # evidence (including Clover and event-keyed categories) out of the pack
        # columns and label it explicitly as provenance instead.
        raw_rows = carry
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        sydney_labels = sorted({(r["category"] or "").strip() for r in s_} - {""})
        other_labels = sorted({(r["category"] or "").strip() for r in other} - {""})
        labels = sorted(set(sydney_labels + other_labels))
        if token == "unclassified":
            n_syd = sum(1 for r in carry if r["heister"] == "Sydney")
            note = ("no upstream category at all, and the line itself is not readable: the ids the "
                    f"community sheet and the `.docx` both leave blank ({n_syd} Sydney rows, "
                    f"{len(carry) - n_syd} elsewhere); every row's own `notes` cell gives the reason "
                    "(D165)")
        elif token in line_readings.READINGS and not labels:
            note = ("line-read token (D165): no pack slot carries it — the reference rows' own "
                    f"English lines say what they do ({len(carry)} rows, `tools/vo/readings.py`)")
        else:
            extra = ""
            if token in line_readings.READINGS:
                n_read = sum(1 for r in carry if not (r["category"] or "").strip())
                extra = f" (plus {n_read} line-read row{'s' if n_read != 1 else ''}, `tools/vo/readings.py`)"
            if sydney_labels and not other_labels:
                shown = ", ".join(f"`{c}`" for c in sydney_labels[:3])
                note = (f"Sydney-only token: no pack slot carries it — her `.docx` label"
                        f"{'s' if len(sydney_labels) > 1 else ''} {shown} say it, so her reference "
                        f"lines attach by intent, not as pack takes{extra}")
            else:
                parts = ["no pack slot carries it"]
                if other_labels:
                    shown = ", ".join(f"`{c}`" for c in other_labels[:3])
                    parts.append(f"reference/event-keyed categories {shown}")
                if sydney_labels:
                    shown = ", ".join(f"`{c}`" for c in sydney_labels[:3])
                    parts.append(f"Sydney `.docx` label{'s' if len(sydney_labels) > 1 else ''} {shown}")
                parts.append("lines attach by intent, not as pack-slot evidence")
                note = "; ".join(parts) + extra
        out.append({
            "slot": token,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
            "id_event_ids": "|".join(id_events_of(raw_rows, canonical, include_categories=True)),
            "id_event_provenance": id_event_provenance(raw_rows, canonical, include_categories=True),
            "sheet_event_names": names,
            "en_reference": english(s_) or english(reference) or english(other),
            "hila_takes": "",
            "hila_mission_takes": "",
            "hoxton_takes": "",
            "rust_takes": "",
            "reference_lines": takes(reference, lambda r: True, column="community_line", limit=6),
            "sydney_same_intent": takes(s_, lambda r: True, column="community_line", limit=6),
            "verdict": "match",
            "note": note,
        })
    out.sort(key=lambda r: r["slot"])
    return out


def markdown(rows: list[dict[str, str]]) -> str:
    """Render the companion summary from the same rows as the CSV."""
    # a note is a finding even when the verdict stayed `match` (the SWAT van's own note, the
    # `Get the keycard!` split, the Sydney-only tokens): the summary must not hide it
    flagged = [r for r in rows if r["verdict"] != "match" or r["note"]]
    shared = [r for r in rows if r["hila_takes"] and r["rust_takes"]]
    mission = [r for r in rows if r["hila_mission_takes"]]
    arivus = [r for r in rows if r["hoxton_takes"]]
    rust = [r for r in rows if r["rust_takes"]]
    sydney = [r for r in rows if r["sydney_same_intent"]]
    reference_rows = [r for r in rows if r["reference_lines"]]
    eventless = [r for r in rows if not r["event_ids"]]
    token_rows = [r for r in rows if r["slot"] == r["intent"]]  # the D163 token-only positions
    # D165: the rows with no slot at all — 194 read off their English line, 13 with a stated reason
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
        "# Intent audit: every pack slot read against its event",
        "",
        "> Generated by `tools/audit_intents.py` from `voice_lines_vox/voices.csv` and",
        "> `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv`. Do not hand-edit;",
        "> re-run the tool. The table (`intent_audit.csv`) is the machine copy of this pass.",
        "",
        "`intent` says what a line is **for**. A slot name is only a label a pack author chose, so",
        "the check is against the **event** the slot redirects and the name the reference sheet",
        "gives that event — not against the slot's name and not against English vocabulary.",
        "",
        "## What the pass found",
        "",
        "- **A slot is judged by its event, not its name.** `SWAT подкатил!` is a SWAT-van arrival",
        "  (`mission_swat_van`), not a wave start; `mission.vents`/`callout.vents` are not",
        "  `assault.incoming`; `callout.exit` (g07 \"we gotta get out\") is not the escape vehicle",
        "  (`v26`); `nade.generic` was `nade.flash`'s event (`g41x`, 'Blinded!') all along, and the",
        "  2026-12-18 pass renamed that slot again to `nade.general`: g41x is the blinded *reaction*,",
        "  never the shout for throwing one.",
        "- **Sound-alikes are noted, not \"corrected\".** `Считу, пизда!` is «щиту» (dative of щит),",
        "  so the shield kill confirm is right; `Изда жирному!` is «пизда жирному», a dozer kill by",
        "  insult — the one take naming its unit with no unit word — and Geralt kills by insult in",
        "  four takes. A take that only *sounds* off-intent carries `sarcasm`/`register`/`homonym`",
        "  and a reason rather than a rewrite.",
        "- **Collapsed events were split** (D147): drill-done vs job-done vs hack-done, found-it vs",
        "  found-another, keycard found/picked/needed, search vs search-the-place vs find-him.",
        "  **Every bank is read, not only the first** (D159): Hila's mission bank is a second",
        f"  recording of `{len(mission)}` positions, and reading only `regular_vox` left every one of",
        "  them with no line at all — as it did Arivus's Hoxton takes (`hoxton_takes`, one line per",
        "  take, not the id rows' pools) and Sydney's wording on the same token",
        "  (`sydney_same_intent`, first six lines and a count). Fine unit/throwable/exact-name",
        "  labels filter that reference column; broad token matches are comparisons, not routes.",
        "- **Reference lines are not pack takes** (D170). Token-only positions leave every pack-take",
        "  column empty and put non-pack evidence in `reference_lines`. Numeric-ID links stay in",
        "  `id_event_ids`/`id_event_provenance`, separate from canonical `event_ids`.",
        "- **A mission-bank ID is named, not routed by this table** (D160). The sheet gives no event",
        "  for the mission bank's ids, so `mission.keycard_found`, `mission.vents`, `mission.drill_done`",
        f"  and {len(MISSION_SLOT_EVENTS) - 3} more read as event-less for no better reason than that;",
        "  each now carries the vanilla event it stands in for (`v10`, `v27`, `v23`, the SWAT van's",
        "  own `p42`). That is a correspondence, not a redirect of the mission-bank IDs. A separate",
        "  explicit take row can still route an event (including Rust direct callouts and",
        "  Hoxton `mission.*` callouts); a position stays blank rather than guessed when the sheet",
        "  has no event that means the same thing.",
        "- **Every declared intent has a position** (D163): the tokens no pack slot carries include",
        "  Sydney-only labels and line-read/reference tokens — `assault_advice`, `assault_start`, `mission_civ_sit`, `mission_comp_jam`,",
        "  `mission_drill_jam`, `mission_explosion`, `mission_hero_chopper` (`mission_question`",
        "  retired after moving Sydney's two smell lines to `mission_smell`) — plus",
        "  `taunt` and `celebrate`, which the line readings needed (D165; `found_item` retired in "
        "D166), plus",
        "  `unclassified`. A token with no row is a hole a reader cannot see, so each has one, with",
        "  Sydney/reference lines attached by intent in reference columns, never as pack takes.",
        "",
        "## Lines read off the text (D165)",
        "",
        f"`intent` said `unclassified` for {len(read_rows) + len(left_rows)} rows: no slot upstream, so nothing said what the take",
        "was for. The English line says plenty — `Here's one!`, `Shit's stuck.`, `We're through!`,",
        "`Get stuffed, you arseholes!` — so each was read as a **whole line** against",
        "`tools/vo/readings.py`. A reading writes the token only: `category` stays blank, because the",
        "line says what the take *does*, never which slot it sits in. No substring matches, no",
        "keywords: `Hurry up.` is read and `Can you bloody hurry up?` is its own line.",
        "",
        f"- `{len(read_rows)}` rows carry a reading (`review` tag `read_from_line`), in",
        f"  `{len(read_by_token)}` tokens:",
        "",
        "| token | rows | why the line is read this way |",
        "| --- | --- | --- |",
    ] + [
        f"| `{token}` | {n} | {line_readings.why(token)} |"
        for token, n in sorted(read_by_token.items(), key=lambda kv: (-kv[1], kv[0]))
    ] + [
        "",
        f"- `{len(left_rows)}` rows stay `unclassified` (`review` tag `not_read`), and each says why",
        "  in its own `notes` cell — a garbled line, a one-word question with no object, a `use this`",
        "  that never names the thing. A leftover is read and rejected, not skipped:",
        "",
        "| the line | rows | why it stays `unclassified` |",
        "| --- | --- | --- |",
    ] + [
        f"| {line} | {n} | {left_reason.get(line, '')} |"
        for line, n in sorted(left_by_line.items(), key=lambda kv: (-kv[1], kv[0]))
    ] + [
        "",
        "## The numbers",
        "",
        f"- `{len(rows)}` positions read: `{len(shared)}` voiced by **both** Miranda and Geralt,",
        f"  `{len(mission)}` by Miranda's mission bank, `{len(arivus)}` by Arivus over Hoxton,",
        f"  `{len(rust)}` by Geralt over Rust, `{len(sydney)}` by Sydney on the same token,",
        f"  `{len(reference_rows)}` with token-only reference lines, `{len(token_rows)}` token-only (D163).",
        f"- `{len(rows) - len(eventless)}` name a sheet event, `{len(MISSION_SLOT_EVENTS)}` of them a",
        f"  mission position's stand-in (D160/D166) and `{len(TOKEN_EVENTS)}` a token-only stand-in",
        f"  (D166). `{len(eventless)}` carry none:",
        f"  `{sum(1 for r in eventless if r['slot'] == r['intent'])}` token-only, the positions",
        "  where the sheet has no event meaning the same thing (`mission.oneoff_get_keycard` against",
        "  v11's pickup, `mission.back_to_work` against p24's `assault.retreat`), and",
        "  `cop.drop`/`civ.nophone`, which are not in the sheet at all. Nothing",
        "  is invented to fill those.",
        f"- `{len(read_rows)}` of the table's {len(ledger):,} rows answer no slot at all and are read off their",
        f"  line; `{len(left_rows)}` say why they cannot be read (D165).",
        f"- `{len(rows) - len(flagged)}` slots `match` with nothing to add; `{len(flagged)}` carry a",
        "  verdict or a note:",
        "",
        "| slot | intent | verdict | note |",
        "| --- | --- | --- | --- |",
    ]
    for r in flagged:
        md.append(f"| `{r['slot']}` | `{r['intent']}` | {r['verdict']} | {r['note']} |")
    md += ["", "The per-take verdicts are aggregated into each row's `verdict` and `note` in",
           "`intent_audit.csv`, where every position is a row; this table shows only the rows a",
           "reader should stop on. `event_ids` are canonical slot routes or stated mission stand-ins;",
           "`id_event_ids` plus `id_event_provenance` retain raw numeric-ID links, review/source",
           "labels, and explicit never-fire exceptions without treating them as additional triggers.",
           "`reference_lines` is non-pack evidence for token-only rows; pack-take columns contain",
           "actual take rows only. Sydney's fine labels filter comparisons, not routes.", ""]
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
        print(f"intent_audit: up to date ({len(rows)} slots, CSV and Markdown)")
        return 0
    write(rows)
    print(f"wrote {OUT_CSV.relative_to(ROOT)} ({len(rows)} slots) and {OUT_MD.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
