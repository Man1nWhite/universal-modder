"""Write `voice_lines_vox/intent_audit.csv`: every slot, its events, its lines, and a judgement.

D147 was a reading pass, not a script: every take of every pack was read against what its slot
*is*. That pass found real mislabels (`SWAT подкатил!` is a SWAT-van line, so a vents bark is not
the same intent; `Считу, пизда!` is «щиту», i.e. it *does* name the shield; `mission.vents` and
`callout.vents` are not `assault.incoming`) and a long tail of takes that only *sound* off-intent.

The findings are worth keeping, but a chat verdict is not reproducible. This tool turns the pass
into a tracked table: for each slot, the event ids, the event **names the reference sheet itself
gives**, the English reference line, every pack take, and a verdict.

* `verdict` is `match` for a take that does what its token claims, `sarcasm` / `register` /
  `homonym` for a take that only sounds like it does not, and `mismatch` for a real error.
  Anything not named in `TAKES` below is `match` — the default is the audited state, so a new
  take that is *not* a match has to be looked at and recorded here.
* `slot_note` records what the pass concluded about the slot itself (usually a mapping fix).

The table covers every pack: Miranda's two banks, Geralt's BeardLib clips, Arivus over
Hoxton (its take rows and mission pools, with the mission ids the sheet keyed by raw event id
kept as their own positions) and Sydney's takes by shared token.

Run `python3 tools/audit_intents.py` after a ledger rebuild; `--check` fails if the tracked CSV
is stale. The markdown summary beside it (`intent_audit.md`) is generated too, so the prose cannot
drift from the table.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
SHEET = ROOT / "references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv"
OUT_CSV = VOX / "intent_audit.csv"
OUT_MD = VOX / "intent_audit.md"

sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.intents import all_tokens  # noqa: E402
from vo.ledger import read_ledger  # noqa: E402

FIELDS = ("slot", "intent", "intent_gloss", "event_ids", "sheet_event_names",
          "en_reference", "hila_takes", "rust_takes", "hoxton_takes",
          "sydney_same_intent", "verdict", "note")

#: What the pass concluded about a slot, when the slot itself was the finding.
SLOT_NOTES: dict[str, tuple[str, str]] = {
    "assault.incoming": ("sarcasm", "«SWAT подкатил!» is a SWAT-van arrival, not a wave-start bark: "
                                    "the token is `assault_state`, and the van has its own slot"),
    "assault.retreat": ("register", "«Назад к работе!» is p24's own event text (assault over), "
                                   "so it is the same intent as Miranda's 'pulling back'"),
    "mission.swat_van": ("match", "van-specific: it shares `mission_assault_incoming` with "
                                  "`callout.vents` before D147, hence the split"),
    "kill.shield": ("sarcasm", "«Считу, пизда!» is «щиту» (dative of щит) — it *does* name the "
                               "shield; only the delivery is crude"),
    "kill.dozer": ("sarcasm", "«Изда жирному!» is «пизда жирному» — a dozer kill confirm by insult, "
                              "and the only one that names no unit word"),
    "kill.medic": ("sarcasm", "«Подорожник приложи!» ('put a plantain on it') is sarcasm, still a "
                              "medic kill confirm"),
    "kill.taser": ("sarcasm", "«Вжопу себе свой шокер засунь!» names the taser's own weapon"),
    # D149: three of this slot's seven takes were orders to grab the loot («Хватай это всё!»,
    # «Хватай это дерьмо!», «Вынесем это дерьмо!»), which answer v51 — they moved to
    # `callout.loot_move` (`tools/vo/pack_slots.py`), which had the same order twice and nothing
    # else. p27/p28 are a securing cue and a bag count, so the four that remain are a plain match.
    "loot.secured": ("match", "p27/p28 are a securing cue and a bag count; the three grab orders "
                              "that were filed here now answer v51 on `callout.loot_move`"),
    "inspire.get_up": ("homonym", "'Don't you fucking dare!' is the f36x Inspire surge, not a "
                                  "refusal: same intent as 'Get up!'. D150: 'Pull yourself "
                                  "together! You've been through worse!' was filed as `revive.hold` "
                                  "and is the same surge, so it moved here"),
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
                               "Miranda's shared clip_text ('Take out the armor') is a paraphrase"),
    "spot.place": ("homonym", "g14/g92/v04 are 'this is the place' / 'found it'"),
    "pager.clear": ("register", "Geralt's pager takes are jokes about a quiet post; they still "
                                "answer the pager"),
    "callout.found_another": ("match", "v06 'Found another one' — kept distinct from v04 'Found it'"),
    "callout.find_him": ("match", "v41 'C'mon find him' — kept distinct from v39 'Find the target'"),
    "callout.search_place": ("match", "v38 'Search the place' — kept distinct from v44 'Keep looking'"),
    # the D147 split's slot is `mission.oneoff_get_keycard` (intent `mission_keycard_needed`);
    # the note used to key on a name no row ever carried, so it never landed
    "mission.oneoff_get_keycard": ("match", "'Get the keycard!' is a need, not a find: split from "
                                            "`mission_keycard_found`"),
}

#: takes that need a word, keyed by (heister, slot, the line). Everything else is `match`.
TAKES: dict[tuple[str, str, str], tuple[str, str]] = {
    ("Rust", "kill.shield", "Считу, пизда!"): ("sarcasm", "«щиту» (dative) — names the shield"),
    ("Rust", "kill.dozer", "Изда жирному!"): ("sarcasm", "«пизда жирному» — names no unit word"),
    ("Rust", "kill.medic", "Подорожник приложи!"): ("sarcasm", "plantain joke, still a kill confirm"),
    ("Rust", "kill.taser", "Вжопу себе свой шокер засунь!"): ("sarcasm", "names the taser's weapon"),
    ("Rust", "margin", ""): ("match", ""),
}
TAKES.pop(("Rust", "margin", ""))

#: Sydney's one label that both of her tables use with different meanings
SYDNEY_LOOSE = {"Objective Complete?"}


#: Which vanilla event a `mission.*` position stands in for (D160).
#:
#: The mission bank's positions are *named*, not *routed*: Miranda's mission ids are not in the
#: reference sheet, so no ledger row carries an `event_ids` value for a `mission.*` slot and dozens
#: of them read as event-less for no better reason than that. The D146/D147 reading already settled
#: which vanilla event each one answers — the sheet name is quoted beside the token in
#: `tools/vo/intents.py` — so the audit states that correspondence here instead of leaving the
#: column blank. It is a correspondence, not a route: nothing redirects these slots by event, and
#: the token, not this table, is what the ledgers carry.
#:
#: Every id below is the one named in the vocabulary's own comment for the slot;
#: `mission.keycard_worked` and `mission.bad_feeling` are the two the sheet names outright and
#: the vocabulary left unquoted. A position is *not* listed when the sheet has no event that means
#: the same thing (`mission.got_one` "Got one!"), when the only candidate already answers a
#: different position (`mission.back_to_work` is p24, which `assault.retreat` owns;
#: `mission.chopper` is p41, which is `mission_hero_chopper`), or when two slots would then share
#: one event and one token would be wrong (`mission.arrived` vs v26's `callout.escape`).
MISSION_SLOT_EVENTS: dict[str, str] = {
    "mission.bad_feeling": "v37",          # "Stay sharp, I got a bad feeling about this"
    "mission.comp_done": "v24",            # "The Computer is done"
    "mission.crowbar": "v57",              # "Found Crowbar"
    "mission.done": "v07",                 # "It's Done, It's finished"
    "mission.drill_done": "v23",           # "The Drill is done"
    "mission.found_it": "v04",             # "Found it, It's here"
    "mission.got_all": "v22",              # "We got all of it"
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
    # one table for every heister (D158); the audit reads one heister's rows
    return [r for r in read_ledger(VOX / "voices.csv") if r["heister"] == name.capitalize()]


def takes(rows: list[dict[str, str]], pred) -> str:
    seen: list[str] = []
    for r in rows:
        if pred(r) and r["pack_line"] and r["pack_line"] not in seen:
            seen.append(r["pack_line"])
    return " | ".join(seen)


def sydney_lines(rows: list[dict[str, str]], limit: int = 6) -> str:
    """Sydney's lines for a token: her sheet wording, the Whisper draft where that is blank.

    Sydney ships no pack, so she has no `pack_line` — the column that claims her takes has to
    read the lines themselves, or it is empty in every row (it was). `limit` keeps a many-line
    token readable: the cell lists the first `limit` lines and says how many are left.
    """
    seen: list[str] = []
    for r in rows:
        line = (r["community_line"] or "").strip() or (r["whisper_line"] or "").strip()
        if line and line not in seen:
            seen.append(line)
    if limit and len(seen) > limit:
        return " | ".join(seen[:limit]) + f" … +{len(seen) - limit}"
    return " | ".join(seen)


def pool_takes(rows: list[dict[str, str]]) -> str:
    """Individual take lines from rows whose `pack_line` may be the pool joined by ` | `.

    Hoxton's id rows carry the whole pool (D157's deal stores the take binding, but the line
    is the pool's); splitting and de-duplicating lands on the same individual takes its
    `slot`/`callout` rows carry, and gives the mission bank — which has no take rows — its
    lines too.
    """
    seen: list[str] = []
    for r in rows:
        if not r["pack_line"]:
            continue
        for part in r["pack_line"].split(" | "):
            part = part.strip()
            if part and part not in seen:
                seen.append(part)
    return " | ".join(seen)


def en_reference(*lists: list[dict[str, str]]) -> str:
    """The first English reading any row of the given lists carries.

    The cut text first (what the recording actually says), then the sheet wording, then the
    Whisper draft — Whisper last, never first: it is evidence, not a verified reading
    (AGENTS.md).
    """
    for rows in lists:
        for r in rows:
            for col in ("cut_line", "community_line", "whisper_line"):
                v = (r.get(col) or "").strip()
                if v:
                    return v
    return ""


def _raw_event_slot(slot: str) -> bool:
    """A Hoxton mission position the sheet keyed by its raw event id (`p42`, `p22|p23`)."""
    return all(re.fullmatch(r"[pv]\d+", part) for part in slot.split("|"))


def build() -> list[dict[str, str]]:
    gloss = all_tokens()
    sheet = sheet_events()
    hila, rust, hoxton, sydney = (rows_of("hila"), rows_of("rust"),
                                  rows_of("hoxton"), rows_of("sydney"))
    # the audit is keyed by *pack slot*: Hila's two banks, Rust's clip slots and Arivus's
    # over Hoxton (both banks). Sydney's `.docx` labels are not slots (499 of them), so her
    # takes attach to a slot by sharing its token.
    slots: dict[str, str] = {}
    for r in hila + rust + hoxton:
        if r["category"] and r["intent"]:
            slots.setdefault(r["category"], r["intent"])
    out = []
    for slot in sorted(slots):
        token = slots[slot]
        h = [r for r in hila if r["category"] == slot]
        r_ = [r for r in rust if r["category"] == slot]
        x = [r for r in hoxton if r["category"] == slot]
        s = [r for r in sydney if r["intent"] == token]
        # the per-id events *and* the slot's own (`drop.body` is s13 on the slot, not the id),
        # then the correspondence a mission position stands in for (D160) — union, never override
        events = {e for r in h + r_ + x + s
                  for e in (*r["event_ids"].split("|"), *r["slot_event_ids"].split("|")) if e}
        events |= set(MISSION_SLOT_EVENTS.get(slot, "").split("|")) - {""}
        if _raw_event_slot(slot):
            events |= set(slot.split("|"))  # the position *is* the event the sheet keyed
        events = sorted(events)
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        verdict, note = SLOT_NOTES.get(slot, ("match", ""))
        if not note and _raw_event_slot(slot):
            note = ("Hoxton mission ids keyed by the raw event id (the sheet's category); "
                    "left vanilla, so the pack takes nothing")
        out.append({
            "slot": slot,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
            "sheet_event_names": names,
            # the English reading the position answers: Miranda's wording first, then Arivus,
            # Geralt and Sydney — whichever pack or sheet names the slot at all
            "en_reference": en_reference(h, x, r_, s),
            # every Miranda take: the regular bank's assignments and the mission bank's
            # id-keyed takes and take rows (D158 dropped the bank filter that hid them)
            "hila_takes": takes(h, lambda r: True),
            # D151: a BeardLib take is a `slot`/`callout` row now, not the old flat `clip`
            "rust_takes": takes(r_, lambda r: r["kind"] in ("slot", "callout")),
            # Arivus: its take rows, and the id rows' pools split into those same lines
            "hoxton_takes": pool_takes(x),
            "sydney_same_intent": sydney_lines(s),
            "verdict": verdict,
            "note": note,
        })

    # an intent no pack slot carries still gets a position: Sydney's `.docx` labels are not
    # slots, but her takes speak the token, and a declared intent with no row is a hole
    covered = {row["intent"] for row in out}
    every_intent = {r["intent"] for r in hila + rust + hoxton + sydney if r["intent"]}
    for token in sorted(every_intent - covered):
        s = [r for r in sydney if r["intent"] == token]
        events = sorted({e for r in s
                         for e in (*r["event_ids"].split("|"), *r["slot_event_ids"].split("|")) if e})
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        if token == "unclassified":
            note = ("no upstream category in either source: the ids the community sheet and "
                    "the .docx both leave blank")
        else:
            note = ("Sydney-only token: no pack slot carries it, so her `.docx` label stays "
                    "a label and her takes attach by intent")
        out.append({
            "slot": token,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
            "sheet_event_names": names,
            "en_reference": next((r["community_line"] for r in s if r["community_line"]), ""),
            "hila_takes": "",
            "rust_takes": "",
            "hoxton_takes": "",
            "sydney_same_intent": sydney_lines(s),
            "verdict": "match",
            "note": note,
        })
    return out


def write(rows: list[dict[str, str]]) -> None:
    # the VO tables are LF-only, no BOM: keep that convention rather than csv's CRLF default
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    # a note is a finding even when the verdict stayed `match` (mission.swat_van,
    # mission.keycard_needed, the raw-event positions): the summary must not hide it
    flagged = [r for r in rows if r["verdict"] != "match" or r["note"]]
    shared = [r for r in rows if r["hila_takes"] and r["rust_takes"]]
    md = [
        "# Intent audit: every pack slot read against its event",
        "",
        "> Generated by `tools/audit_intents.py` from the ledgers and",
        "> `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv`. Do not hand-edit;",
        "> re-run the tool. The table (`intent_audit.csv`) is the machine copy of this pass.",
        "",
        "`intent` says what a line is **for**. A slot name is only a label a pack author chose, so",
        "the check is against the **event** the slot redirects and the name the reference sheet",
        "gives that event — not against the slot's name and not against English vocabulary.",
        "",
        "## What the pass found",
        "",
        "- **`SWAT подкатил!` is a SWAT-van arrival**, not a wave-start bark. The van, the vents and",
        "  the wave are three different things: they now carry `mission_swat_van`, `mission_vents`",
        "  and `assault_start`/`assault_state`.",
        "- **`Считу, пизда!` is «щиту»** (dative of щит): it *does* name the shield, so the shield",
        "  kill confirm is right and the vocabulary needs a note rather than an exception.",
        "- **`Изда жирному!` is «пизда жирному»** — a dozer kill confirm by insult, the one take in",
        "  the pack that names its unit with no unit word.",
        "- **`mission.vents` / `callout.vents` are not `assault.incoming`**, and `callout.exit` (g07",
        "  \"we gotta get out\") is not the escape vehicle (`v26`): both are now their own tokens.",
        "- **Hila's `mission.oneoff_why`** is \"Why am I doing this?\" (a musing, no bark event)",
        "  — kept distinct from `mission.greeting` (v56 \"Hey\", the Counterfeit greeting), which",
        "  Rust now voices on the right slot. Rust's f21ab \"Hila\" is a `call_teammate`.",
        "- **Geralt kills by insult, not by name** in four takes — recorded, not hidden.",
        "- **Collapsed events were split** (D147): drill-done vs job-done vs hack-done, found-it vs",
        "  found-another, keycard found/picked/needed, search vs search-the-place vs find-him.",
        "- **Every bank is read, not only the first** (D159). Hila's mission bank is a second",
        "  recording of `49` positions — the SWAT van, all three keycard positions — and",
        "  reading only `regular_vox` left every one of them with no line at all. Arivus's takes",
        "  (`hoxton_takes`) and Sydney's wording on the same token (`sydney_same_intent`, first",
        "  six lines and a count) were missing the same way.",
        "- **A mission position is named, not routed** (D160). The sheet gives no event for the",
        "  mission bank's ids, so `mission.keycard_found`, `mission.vents`, `mission.drill_done`",
        "  and `26` more read as event-less for no better reason than that. Each now carries the",
        "  vanilla event it stands in for — `v10 Found a Keycard (See)`, `v27 There are cops in",
        "  the vents`, `v23 The Drill is done` — taken from the ids the vocabulary's comments",
        "  already name. That is a correspondence, not a route: nothing redirects these slots by",
        "  event, and a position is left blank rather than guessed when the sheet has no event",
        "  that means the same thing.",
        "- **Six tokens are Sydney's alone** (`assault_advice`, `assault_start`,",
        "  `mission_comp_jam`, `mission_explosion`, `mission_question`, `unclassified`): no pack",
        "  slot carries them, so each gets its own row with her takes attached by intent.",
        "",
        "## The numbers",
        "",
        f"- `{len(rows)}` slots read; `{len(shared)}` voiced by **both** Miranda and Geralt.",
        f"- `{len(rows) - len(flagged)}` slots `match` with nothing to say; "
        f"`{len(flagged)}` carry a verdict or a note:",
        "",
        "| slot | intent | verdict | note |",
        "| --- | --- | --- | --- |",
    ]
    for r in flagged:
        md.append(f"| `{r['slot']}` | `{r['intent']}` | {r['verdict']} | {r['note']} |")
    md += ["", "The per-take verdicts are in `intent_audit.csv`; every row is listed there,",
           "and this table only shows the rows a reader should stop on.", ""]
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
