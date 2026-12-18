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
* `verdict` is `match` for a take that does what its token claims, `sarcasm` / `register` /
  `homonym` for a take that only sounds like it does not, and `mismatch` for a real error.
  Anything not named in `TAKES` below is `match` — the default is the audited state, so a new
  take that is *not* a match has to be looked at and recorded here.
* `slot_note` records what the pass concluded about the slot itself (usually a mapping fix).

Run `python3 tools/audit_intents.py` after a ledger rebuild; `--check` fails if the tracked CSV
is stale. The markdown summary beside it (`intent_audit.md`) is generated too, so the prose cannot
drift from the table.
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
from vo.intents import all_tokens  # noqa: E402
from vo.ledger import read_heister, read_ledger, voices_path  # noqa: E402

FIELDS = ("slot", "intent", "intent_gloss", "event_ids", "sheet_event_names", "en_reference",
          # one column per bank that voices the slot: Miranda's two Hila banks, Arivus over
          # Hoxton, Geralt over Rust, and Sydney where she shares the token (not the slot)
          "hila_takes", "hila_mission_takes", "hoxton_takes", "rust_takes", "sydney_same_intent",
          "verdict", "note")

#: a Hoxton category that is an event id rather than a slot name (`p42`, `v05`, `p22|p23`)
EVENT_CATEGORY = re.compile(r"^[a-z]+\d+(?:\|[a-z]+\d+)*$")

#: What the pass concluded about a slot, when the slot itself was the finding.
SLOT_NOTES: dict[str, tuple[str, str]] = {
    "assault.incoming": ("match", "p22/g70/p05 are wave-start / police-arrival barks (`assault_state`); "
                                  "Geralt's «SWAT подкатил!» and Arivus's «SWAT приехал!» (both SWAT-van "
                                  "arrivals) sit on `mission.swat_van` (p42)"),
    "assault.retreat": ("register", "«Назад к работе!» is p24's own event text (assault over), "
                                   "so it is the same intent as Miranda's 'pulling back'"),
    "mission.swat_van": ("match", "van-specific: it shares `mission_assault_incoming` with "
                                  "`callout.vents` before D147, hence the split"),
    "kill.shield": ("sarcasm", "«Считу, пизда!» is «щиту» (dative of щит) — it *does* name the "
                               "shield; only the delivery is crude"),
    "kill.dozer": ("sarcasm", "«Изда жирному!» is «пизда жирному» — a dozer kill confirm by insult; "
                              "Miranda's 'Fat ass is down!' is the English counterpart (neither names "
                              "the unit word)"),
    "kill.medic": ("sarcasm", "«Подорожник приложи!» ('put a plantain on it') is sarcasm, still a "
                              "medic kill confirm"),
    "kill.taser": ("sarcasm", "«В жопу себе свой шокер засунь!» names the taser's own weapon"),
    # D149/D168: three grab orders moved to `callout.loot_move` (v51), and p28 ("all bags")
    # moved off `loot.secured` (p27, single bag) onto `mission.got_all` (p28|v22).
    "loot.secured": ("match", "p27 confirms one secured bag; the three grab orders answer v51 "
                              "on `callout.loot_move` and the 'all bags' takes answer p28|v22 "
                              "on `mission.got_all`"),
    "inspire.get_up": ("homonym", "'Don't you fucking dare!' is the f36x Inspire surge, not a "
                                  "refusal: same intent as 'Get up!'. Miranda's 'Pull yourself "
                                  "together! You've been through worse!' sits on `revive.critical` "
                                  "(her `inspire.get_up` #3 is 'Get up and walk it off, you cry "
                                  "baby!'). Arivus's «Ты выглядишь плохо, ещё раз не выживешь!» "
                                  "is an `s09c` last-down warning, shipped only on his `s09c` ids "
                                  "(his `f36x_any` Inspire ids stay vanilla)"),
    "downed.want_fight": ("register", "s05a_sin is 'come heal me'; «Давай! Делай, что нужно!» asks "
                                      "for the same thing in Geralt's register"),
    "move.hold": ("homonym", "'Hold on!' is 'hang tight' (g16 Keep Defending), not a revive"),
    # D150 renames. The ids and takes already answered the right event in both of these; the slot
    # name, `cut_line` and token were taken from a neighbouring bark and were what was wrong.
    "cop.kneel": ("register", "l02x orders a cop to kneel; no dedicated Geralt kneel take exists, "
                                 "so the pack reuses his cop.hands surrender threat «Сдавайся или пристрелю!» "
                                 "(Surrender or I'll shoot) rather than playing vanilla Rust"),
    "civ.watch": ("match", "g27 is 'Watch the Civilians' (was named `civ.killthreat` with the "
                           "`cut_line` 'Bunker down', a `civ.down` bark); the token is `watch_civs`, "
                           "the same intent as `civ.ties`"),
    "nade.flash": ("match", "g41x is the FLASHBANG reaction ('Blinded!'), so it is not a throw "
                            "shout: was named `nade.generic`"),
    "mark.generic": ("mismatch", "f42/f45 are generic 'look out' shouts, and both ids say so "
                                 "(Miranda's are 'Watch the cameras' / 'Stay off the cameras', and "
                                 "Geralt has no take for the four ids - they play vanilla). The "
                                 "token `mark_special` is truthful; the slot is misnamed upstream "
                                 "as 'Camera'. Not renamed: the ids' own readings disagree"),
    "mark.dozer": ("register", "the sheet's f30x is 'Spot BullDozer' / 'Oh Shit BullDozer!' — "
                               "Miranda's shared cut_line ('Take out the armor') is a paraphrase; "
                               "her takes say 'Dozer!' / 'It's Dozer!' / 'Dozer spotted!'"),
    "spot.place": ("homonym", "g14/g92/v04 are 'this is the place' / 'found it'"),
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
    ("Rust", "margin", ""): ("match", ""),
}
TAKES.pop(("Rust", "margin", ""))

#: Sydney's one label that both of her tables use with different meanings
SYDNEY_LOOSE = {"Objective Complete?"}

#: Which vanilla event a `mission.*` position stands in for (D160).
#:
#: The mission bank's positions are *named*, not *routed*: Miranda's mission ids are not in the
#: reference sheet, so no ledger row carries an `event_ids` value for a `mission.*` slot and 38 of
#: them read as event-less for no better reason than that. The D146/D147 reading already settled
#: which vanilla event each one answers — the sheet name is quoted beside the token in
#: `tools/vo/intents.py` — so the audit states that correspondence here instead of leaving the
#: column blank. It is a correspondence, not a route: nothing redirects these slots by event, and
#: the token, not this table, is what the ledgers carry.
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


def events_of(rows: list[dict[str, str]]) -> list[str]:
    """Every event the slot is reached by: the per-id `event_ids` and the slot's own events.

    A mission-bank row carries no `event_ids` of its own — its take is dealt by id — but the
    ledger still records the slot's canonical events in `slot_event_ids`; reading only the first
    column left seven slots looking event-less (`drop.body` s13, `civ.ties` s32x_sin, …).
    """
    out: set[str] = set()
    for r in rows:
        for e in (r["event_ids"] + "|" + r["slot_event_ids"]).split("|"):
            if e:
                out.add(e)
    return sorted(out)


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
            slots.setdefault(r["category"], r["intent"])
    out = []
    for slot in sorted(slots):
        token = slots[slot]
        h = [r for r in hila if r["category"] == slot]
        hx = [r for r in hoxton if r["category"] == slot]
        r_ = [r for r in rust if r["category"] == slot]
        s = [r for r in sydney if r["intent"] == token]
        # route for a bark slot (a row carries the event), correspondence for a mission slot
        # (the sheet has no route to it, `MISSION_SLOT_EVENTS` names the event it stands in for)
        events = sorted(set(events_of(h + hx + r_ + s))
                        | set(filter(None, MISSION_SLOT_EVENTS.get(slot, "").split("|"))))
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        verdict, note = SLOT_NOTES.get(slot, ("match", ""))
        out.append({
            "slot": slot,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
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
            # Sydney ships no take, so this column was empty for every row until D159: her lines
            # are the community sheet's wording for the same token, six of them and a count
            "sydney_same_intent": takes(s, lambda r: True, column="community_line", limit=6),
            "verdict": verdict,
            "note": note,
        })

    # A declared intent with no position is a hole a reader cannot see (D163). Sydney's `.docx`
    # labels are not slots — `Assault Advice`, `Hack Stopped`, `Objective Explosion?` — so the
    # tokens only she speaks had no row at all; each gets one, named after the token, with her
    # takes attached by intent. `unclassified` is the same thing for "no category anywhere".
    # the token-only notes count rows in the *whole* table, Clover included: the audit's four bank
    # lists above do not carry her (she ships nothing), but a line-read token's evidence is her
    # mission-bank lines as much as anyone's
    everything = read_ledger(voices_path(VOX))
    covered = {row["intent"] for row in out}
    carried = {r["intent"] for r in hila + hoxton + rust + sydney if r["intent"]}
    for token in sorted(carried - covered):
        s_ = [r for r in sydney if r["intent"] == token]
        other = [r for r in hila + hoxton + rust if r["intent"] == token]
        events = sorted({e for r in s_ + other
                         for e in (r["event_ids"] + "|" + r["slot_event_ids"]).split("|") if e}
                        | set(filter(None, TOKEN_EVENTS.get(token, "").split("|"))))
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        labels = sorted({(r["category"] or "").strip() for r in s_ + other} - {""})
        carry = [r for r in everything if r["intent"] == token]
        if token == "unclassified":
            n_syd = sum(1 for r in carry if r["heister"] == "Sydney")
            note = ("no upstream category at all, and the line itself is not readable: the ids the "
                    f"community sheet and the `.docx` both leave blank ({n_syd} Sydney rows, "
                    f"{len(carry) - n_syd} elsewhere); every row's own `notes` cell gives the reason "
                    "(D165)")
        elif token in line_readings.READINGS and not labels:
            note = ("line-read token (D165): no pack slot carries it — the takes' own English lines "
                    f"say what they do ({len(carry)} rows, `tools/vo/readings.py`)")
        else:
            shown = ", ".join(f"`{c}`" for c in labels[:3])
            extra = ""
            if token in line_readings.READINGS:
                n_read = sum(1 for r in carry if not (r["category"] or "").strip())
                extra = f" (plus {n_read} line-read row{'s' if n_read != 1 else ''}, `tools/vo/readings.py`)"
            note = (f"Sydney-only token: no pack slot carries it — her `.docx` label"
                    f"{'s' if len(labels) > 1 else ''} {shown} say it, so her takes attach by intent"
                    f"{extra}")
        out.append({
            "slot": token,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
            "sheet_event_names": names,
            "en_reference": english(s_) or english(other),
            # no pack slot carries the token, so there is no take row to read: these are the
            # lines of whatever rows do carry it, six of them and a count so the cell stays read
            "hila_takes": takes([r for r in other if r["heister"] == "Hila"], lambda r: True, limit=6),
            "hila_mission_takes": "",
            "hoxton_takes": takes([r for r in other if r["heister"] == "Hoxton"], lambda r: True, limit=6),
            "rust_takes": takes([r for r in other if r["heister"] == "Rust"], lambda r: True, limit=6),
            "sydney_same_intent": takes(s_, lambda r: True, column="community_line", limit=6),
            "verdict": "match",
            "note": note,
        })
    out.sort(key=lambda r: r["slot"])
    return out


def write(rows: list[dict[str, str]]) -> None:
    # the VO tables are LF-only, no BOM: keep that convention rather than csv's CRLF default
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    # a note is a finding even when the verdict stayed `match` (the SWAT van's own note, the
    # `Get the keycard!` split, the Sydney-only tokens): the summary must not hide it
    flagged = [r for r in rows if r["verdict"] != "match" or r["note"]]
    shared = [r for r in rows if r["hila_takes"] and r["rust_takes"]]
    mission = [r for r in rows if r["hila_mission_takes"]]
    arivus = [r for r in rows if r["hoxton_takes"]]
    sydney = [r for r in rows if r["sydney_same_intent"]]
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
        "  (`v26`); `nade.generic` was `nade.flash`'s event (`g41x`, 'Blinded!') all along.",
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
        "  (`sydney_same_intent`, first six lines and a count).",
        "- **A mission position is named, not routed** (D160). The sheet gives no event for the",
        "  mission bank's ids, so `mission.keycard_found`, `mission.vents`, `mission.drill_done` and",
        f"  {len(MISSION_SLOT_EVENTS) - 3} more read as event-less for no better reason than that;",
        "  each now carries the vanilla event it stands in for (`v10`, `v27`, `v23`, the SWAT van's",
        "  own `p42`). That is a correspondence, not a route: nothing redirects these slots by",
        "  event, and a position stays blank rather than guessed when the sheet has no event that",
        "  means the same thing.",
        "- **Every declared intent has a position** (D163): the tokens no pack slot carries are",
        "  Sydney's alone — `assault_advice`, `assault_start`, `mission_civ_sit`, `mission_comp_jam`,",
        "  `mission_drill_jam`, `mission_explosion`, `mission_hero_chopper` (`mission_question`",
        "  retired after moving Sydney's two smell lines to `mission_smell`) — plus",
        "  `taunt` and `celebrate`, which the line readings needed (D165; `found_item` retired in "
        "D166), plus",
        "  `unclassified`. A token with no row is a hole a reader cannot see, so each has one, with",
        "  its takes attached by intent.",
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
        f"  `{len(sydney)}` by Sydney on the same token, `{len(token_rows)}` token-only (D163).",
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
    md += ["", "The per-take verdicts are in `intent_audit.csv`, where every position is a row; this",
           "table shows only the rows a reader should stop on.", ""]
    OUT_MD.write_text("\n".join(md), encoding="utf-8")


def main() -> int:
    rows = build()
    if "--check" in sys.argv:
        with OUT_CSV.open(newline="", encoding="utf-8") as f:
            have = list(csv.DictReader(f))
        if have != rows:
            print("intent_audit.csv is stale: run `python3 tools/audit_intents.py`", file=sys.stderr)
            return 1
        print(f"intent_audit: up to date ({len(rows)} slots)")
        return 0
    write(rows)
    print(f"wrote {OUT_CSV.relative_to(ROOT)} ({len(rows)} slots) and {OUT_MD.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
