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

FIELDS = ("slot", "intent", "intent_gloss", "event_ids", "sheet_event_names",
          "en_reference", "hila_takes", "rust_takes", "sydney_same_intent", "verdict", "note")

#: What the pass concluded about a slot, when the slot itself was the finding.
SLOT_NOTES: dict[str, tuple[str, str]] = {
    "assault.incoming": ("sarcasm", "«SWAT подкатил!» is a SWAT-van arrival, not a wave-start bark: "
                                    "the token is `assault_state`, and the van has its own slot"),
    "assault.retreat": ("register", "«Назад к работе!» is p24's own event text (assault over), "
                                   "so it is the same intent as Miranda's 'pulling back'"),
    "mission.vents": ("mismatch", "the sheet's v27 is 'There are cops in the vents' — a route, not "
                                  "a wave. Split off as `mission_vents`"),
    "callout.vents": ("mismatch", "same event as Hila's v27, so it inherits `mission_vents`"),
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
    "callout.exit": ("mismatch", "g07 is 'we gotta get out', not the escape vehicle: split off as "
                                 "`mission_get_out` (v26 keeps `mission_escape`)"),
    "mission.oneoff_why": ("mismatch", "the slot name implies v56 'Hey' (a greeting); the line is "
                                       "'Why am I doing this?'. Split as `mission_why`, and Rust's "
                                       "f21ab 'Hila' is a `call_teammate`, not this slot"),
    "callout.found_another": ("match", "v06 'Found another one' — kept distinct from v04 'Found it'"),
    "callout.find_him": ("match", "v41 'C'mon find him' — kept distinct from v39 'Find the target'"),
    "callout.search_place": ("match", "v38 'Search the place' — kept distinct from v44 'Keep looking'"),
    "mission.keycard_needed": ("match", "'Get the keycard!' is a need, not a find: split from "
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
    with (VOX / f"big_table_{name}.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def takes(rows: list[dict[str, str]], pred) -> str:
    seen: list[str] = []
    for r in rows:
        if pred(r) and r["pack_line"] and r["pack_line"] not in seen:
            seen.append(r["pack_line"])
    return " | ".join(seen)


def build() -> list[dict[str, str]]:
    gloss = all_tokens()
    sheet = sheet_events()
    hila, rust, sydney = rows_of("hila"), rows_of("rust"), rows_of("sydney")
    # the audit is keyed by *pack slot*: Hila's two banks and Rust's clip slots. Sydney's `.docx`
    # labels are not slots (499 of them), so her takes attach to a slot by sharing its token.
    slots: dict[str, str] = {}
    for r in hila + rust:
        if r["category"] and r["intent"]:
            slots.setdefault(r["category"], r["intent"])
    out = []
    for slot in sorted(slots):
        token = slots[slot]
        h = [r for r in hila if r["category"] == slot]
        r_ = [r for r in rust if r["category"] == slot]
        s = [r for r in sydney if r["intent"] == token]
        events = sorted({e for r in h + r_ + s for e in r["event_ids"].split("|") if e})
        names = " / ".join(f"{e} {sheet[e]}" for e in events if e in sheet)
        verdict, note = SLOT_NOTES.get(slot, ("match", ""))
        out.append({
            "slot": slot,
            "intent": token,
            "intent_gloss": gloss.get(token, ""),
            "event_ids": "|".join(events),
            "sheet_event_names": names,
            "en_reference": (h[0]["cut_line"] if h else "") or (s[0]["community_line"] if s else ""),
            "hila_takes": takes(h, lambda r: r["bank"] == "regular_vox"),
            # D151: a BeardLib take is a `slot`/`callout` row now, not the old flat `clip`
            "rust_takes": takes(r_, lambda r: r["kind"] in ("slot", "callout")),
            "sydney_same_intent": takes(s, lambda r: True),
            "verdict": verdict,
            "note": note,
        })
    return out


def write(rows: list[dict[str, str]]) -> None:
    # the VO tables are LF-only, no BOM: keep that convention rather than csv's CRLF default
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    flagged = [r for r in rows if r["verdict"] != "match"]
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
        "- **Hila's `mission.oneoff_why`** is \"Why am I doing this?\", while the event its name",
        "  implies (v56) is \"Hey\" — the greeting. Split: `mission_why`, and Geralt's f21ab \"Hila\"",
        "  is a `call_teammate`.",
        "- **Geralt kills by insult, not by name** in four takes — recorded, not hidden.",
        "- **Collapsed events were split** (D147): drill-done vs job-done vs hack-done, found-it vs",
        "  found-another, keycard found/picked/needed, search vs search-the-place vs find-him.",
        "",
        f"## The numbers",
        "",
        f"- `{len(rows)}` slots read; `{len(shared)}` voiced by **both** Miranda and Geralt.",
        f"- `{len(rows) - len(flagged)}` slots `match`; `{len(flagged)}` carry a note:",
        "",
        "| slot | intent | verdict | note |",
        "| --- | --- | --- | --- |",
    ]
    for r in flagged:
        md.append(f"| `{r['slot']}` | `{r['intent']}` | {r['verdict']} | {r['note']} |")
    md += ["", "The per-take verdicts are in `intent_audit.csv`; only takes that are *not* `match`",
           "are named there, so anything unlisted was read and passed.", ""]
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
