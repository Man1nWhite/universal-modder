"""Classify the mission bank's vanilla lines into the position each one answers (D162).

Clover's 306 `robbers_mission_gen` ids, Arivus's 123 and Geralt's 226 carry an English line and no
category: the bank is dealt by numeric id, so nothing upstream says which mission event a line
answers, and D161 could only say `unclassified`. The owner called that out twice — "many positions
are missing, like missions swat van lines or keycards" — and then chose the content pass, so this is
it: read each line and give it the position it answers, or leave it `unclassified` where the line
names nothing (`Yeah, yeah.`, `For Ireland!`, `Let's have a hooly!`).

The reading is a table, not a vibe:

* `EXCEPTIONS` — exact lines whose wording would fall into the wrong family by keyword
  (`It's open!` is the door announcing itself open, not an order to open it; `Consider it done.` is
  an acknowledgement, not a finished objective);
* `RULES` — ordered (pattern, slot) pairs, most specific first, each a family of lines that say the
  same thing. First match wins and an unmatched line keeps `unclassified`.

Only rows with no category are touched, and only to the token their slot already carries
(`MISSION_INTENTS` / the ledgers), so no token is invented and no take, id or `pack_line` moves.
`--check` re-derives the whole classification and fails when a ledger disagrees; `--report` prints
the coverage and every distinct line that stayed unclassified.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.intents import MISSION_INTENTS, all_tokens  # noqa: E402
from vo.ledger import read_ledger, write_ledger  # noqa: E402

BANK = "robbers_mission_gen"
HEISTERS = ("Clover", "Hoxton", "Rust")

#: exact English line -> slot. An empty slot means "deliberately left `unclassified`".
EXCEPTIONS: dict[str, str] = {
    "it's open!": "mission.were_in",         # the door reports itself open; Hila's were_in says it
    "it's open.": "mission.were_in",
    "boom, it's open.": "mission.were_in",
    "consider it done.": "mission.im_on_it",  # an acknowledgement, not a finished objective
    "i'll get it done.": "mission.im_on_it",
    "got it!": "mission.got_one",             # in this bank it is loot, not "understood"
    "got it.": "mission.got_one",
    "i got it.": "mission.got_one",
    "we got it!": "mission.got_all",
    "we got it.": "mission.got_all",
    "the bustards are in events!": "mission.vents",   # Whisper: "the bastards are in the vents!"
    "swat shopper incoming!": "mission.chopper",      # Whisper: "SWAT chopper"
    "swat shopper incoming.": "mission.chopper",
    "we got a swat fan coming.": "mission.swat_van",  # Whisper: "SWAT van"
    "where on it?": "mission.im_on_it",               # Whisper garble of "we're on it!"
    "they're coming through the wall!": "assault.incoming",
    "they're coming through the wall.": "assault.incoming",
    "it's at the drop!": "mission.one_bag",
    "it's in the vehicle!": "mission.one_bag",
    "package delivered!": "mission.one_bag",
    "delivered!": "mission.one_bag",
    "delivered.": "mission.one_bag",
    "it's delivered!": "mission.one_bag",
    "it's delivered.": "mission.one_bag",
    "it's secured!": "mission.one_bag",
    "it's secured.": "mission.one_bag",
    "secured!": "mission.one_bag",
    "another one!": "mission.found_it",
    "another one.": "mission.found_it",
    "got another one.": "mission.found_it",
    "here's a feckin' thing.": "mission.found_it",
    # the first pass caught these in the wrong family: the order of the wording, not the meaning
    "alright, i see the mark.": "mission.spot_mark",
    "alright, got him.": "mission.got_one",
    "right, get back.": "mission.stand_back",
    "right, where were we up to? oh, i...": "mission.what_now",
    "right! get your steel out, lads!": "",
    "shite, i'm fucking shitting bricks over here.": "",
    "marky's over here.": "mission.spot_mark",
    "got one more!": "mission.one_more",
    "got one more.": "mission.one_more",
    "check out the place, i'll wait here.": "mission.wait_watch",
    "boo ya, motherfuckers!": "",
    "booyah, motherfuckers!": "",
    "come on, find the mark.": "callout.find_target",
    "just find the mark!": "callout.find_target",
    "they're grabbing the bags! that's fucking out of order!": "mission.stealing_loot",
    "bunch of markey pricks!": "mission.engage",
    "fuck em all!": "mission.engage",
    "fuck me, markies!": "mission.engage",
    "bollocks to the silent side anyway.": "mission.wall_breached",
    "plan a was a lot of shite anyway!": "mission.wall_breached",
    "hold on to your bollocks, lads!": "mission.stand_back",
    "move your asses!": "move.generic",
    "come on, sit down.": "civ.down",
    "sit the fuck down!": "civ.down",
    "sit your fuckin' ass down.": "civ.down",
    "get your ass in the chair.": "civ.down",
    "find her!": "callout.find_him",                  # Whisper heard "Finder."
    "finder.": "callout.find_him",
    "find it, now!": "callout.find_him",
    "let's find this shit now.": "callout.find_him",
    "find him.": "callout.find_him",
    "come on, find him.": "callout.find_him",
    "let's find him.": "callout.find_him",
    "come on, find them.": "callout.find_him",
    "find that bastard!": "callout.find_him",
    "find that bastard.": "callout.find_him",
    "let's find that target.": "callout.find_target",
    "open up your swat!": "mission.open_it",          # Whisper garble of "open up, you twat"
    "open up your twat!": "mission.open_it",
    "there's our getaway.": "mission.arrived",
    "there's our ride.": "mission.arrived",
    "getting out this way!": "mission.arrived",
    "fuck this wall!": "mission.wall_breached",
    "right through the fuckin' wall.": "mission.wall_breached",
    "we don't need a fuckin' door.": "mission.wall_breached",
    "sometimes it's easier to make your own door!": "mission.wall_breached",
    "breached!": "mission.wall_breached",
    "clean the place.": "mission.oneoff_cleared",
    "that's all of them.": "mission.got_all",
    "that's all the bags.": "mission.got_all",
    "that's all bags, you fuckin' punks.": "mission.got_all",
    "that's all!": "mission.got_all",
    "that's all.": "mission.got_all",
    "that's it.": "mission.done",
    "all right, now back to the job.": "mission.back_to_work",
    "right, we're here to do a job.": "mission.back_to_work",
    "right, we're here to do a job. back to it.": "mission.back_to_work",
    "we're here to do a job.": "mission.back_to_work",
    "the cocksuckers are gone, but we still have a job to finish.": "mission.back_to_work",
    "we did good. let's get this shit done now.": "mission.back_to_work",
    "still got a job to do gang.": "mission.back_to_work",
    "keep at it, lads.": "mission.back_to_work",
    "get your fuckin' minds back in the game.": "mission.back_to_work",
    "don't lose your focus.": "mission.back_to_work",
    "don't get lazy, punks!": "mission.back_to_work",
    "keep going, motherfuckers.": "mission.back_to_work",
    "keep this shit goin'!": "mission.back_to_work",
    "don't stop, c'mon.": "mission.back_to_work",
    "we're gettin' shit done.": "mission.done",
    "that's how it's fuckin' done, fuckers.": "mission.done",
    "that's how we fuckin' do it!": "mission.done",
    "thank fuck that bastard's finished, now move!": "mission.done",
    "finally fucking done, come on!": "mission.done",
    "another one down!": "mission.got_one",
    "another one down.": "mission.got_one",
    "one down!": "mission.got_one",
    "one down.": "mission.got_one",
    "arrived.": "mission.arrived",
    "taxi for the payday gang!": "mission.arrived",
    "wheew, taxi for the payday gang.": "mission.arrived",
    "there! leg it!": "mission.arrived",
    "there! leggis!": "mission.arrived",
    "they're on the roof!": "assault.incoming",
    "they're on the roof.": "assault.incoming",
    "they're under the floors!": "assault.incoming",
    "jump!": "",
    "jump.": "",
    "jump": "",
    # chatter that names nothing: said, not a position
    "yeah, yeah.": "",
    "yes, yeah.": "",
    "yes, yes!": "",
    "yeah, yeah, what's next?": "mission.next_one",
    "for ireland!": "",
    "for freedom!": "",
    "let's have a hooly!": "",
    "let's have a kailey, people.": "",
    "let's have a kelly people!": "",
    "yaahhhhhh!": "",
    "fucking yeah!": "",
    "yes! fucking yes!": "",
    "hallelujah.": "",
    "praise the lord!": "",
    "fuck me!": "",
    "ah, fuck!": "",
    "ah, shit!": "",
    "son of a bitch!": "",
    "oh, come on!": "",
    "tired to fuck, lads.": "",
    "aw, what a fucking shambles.": "",
    "that's right, motherfuckers.": "",
    "feels almost dishonest.": "",
    "all too easy.": "",
    "fuckin' easy.": "",
    "and it's that easy!": "",
    "that's what i'm talking about!": "",
    "this makes shit easy.": "",
    "skip the bullshit using this.": "",
    "the bastard lot fucking grand.": "",
    "we left those knobheads dry.": "",
    "ha, let's see what you got then.": "",
    "oh, look at all that, making me all buttery.": "",
    "oh, long arm of the law is reaching for us.": "",
    "get me on the late show, i got a great story to tell!": "",
    "glad i didn't have to pick that one in the middle of a fire fight.": "",
    "for me, the action is the juice.": "",
    "the others turn it up to 11 coppers, but i'm your number 13.": "",
    "what a rocket!": "",
    "white, the twat's out!": "",
    "towers?": "",
    "hiding.": "",
    "stuck! fuck!": "",
    "shit's stuck.": "",
    "fuck, it's stuck.": "",
    "fuckers stuck!": "",
    "shit, i'm fucking shitting bricks over here!": "",
    "shite, i'm fucking shitting bricks over here!": "",
    "kaboom!": "",
    "this is gonna blow!": "",
    "shit's about to blow.": "",
    "time to blow shit up!": "",
    "now you go off on your own.": "",
    "let's fucking go.": "",
    "let's go lads.": "",
    "hurry up.": "",
    "onward! come on, lads!": "",
    "i hear ya!": "mission.im_on_it",
    "i hear ya.": "mission.im_on_it",
    "you handle it for now.": "mission.call_if_need",
    "let's finish what we came for.": "mission.next_one",
    "time to finish this shit.": "mission.next_one",
}

#: ordered (pattern, slot); most specific family first, first match wins
RULES: tuple[tuple[str, str, str], ...] = (
    # --- the objective hardware, the objects and the crew the line names -------------------
    (r"swipe, beep", "mission.keycard_worked", "«Swipe, beep, open» is a keycard being used"),
    (r"\bkeycards?\b|\bkey card\b", "mission.keycard_found", "seen or picked up: the found position"),
    (r"\bdrill", "mission.drill_done", "the drill finished (no jam line in this bank)"),
    (r"\bcomputer\b|\bhack\b", "mission.comp_done", "the computer finished"),
    (r"\bcrowbar\b", "mission.crowbar", "found a crowbar"),
    (r"\bvent(s|ilation)?\b", "mission.vents", "cops in the vents"),
    (r"swat van|swat fan", "mission.swat_van", "«SWAT fan» is Whisper for «SWAT van»"),
    (r"chopper|helicopter", "mission.chopper", "a chopper inbound"),
    (r"turret|torrit|turrit", "mark.turret", "a turret shout: the regular bank's mark"),
    (r"murk(y|ies)|\bmerky", "mission.murkies", "Murkies spotted"),
    (r"\bsmell|stink", "mission.smell", "the place stinks"),
    (r"\bmanager\b", "mission.manager", "asking where the manager is"),
    # --- the incursion family, before the breach family: «they're coming through the wall»
    #     is the cops, and «right through the fuckin' wall» is us -----------------------------
    (r"^they're (coming|climbing|crawling|on the roof|under the floors|there|grabbing)"
     r"|they're (coming|climbing|crawling) (in|up|down|through)",
     "assault.incoming", "cops in through a wall, floor, roof or window"),
    (r"coming (in|up|down) (from|through|the)|coming from the|on the outside|the facade",
     "assault.incoming", "the same incursion, said from the other side"),
    (r"cops just arrived|the pigs are here|the police are here|we got company|^incoming|here it comes"
     r"|almost here|the bastard's almost|the busted's almost", "assault.incoming",
     "the cops turning up"),
    (r"\bswat\b", "mission.swat_van", "the rest of the SWAT lines are the van"),
    # --- doors, walls, being inside --------------------------------------------------------
    (r"\bdoor\b|open this|open up|cracked open|get (it|the \w+) open", "mission.open_it", "get it open"),
    (r"breach|own door|plan b|loud way|so much for|through the (fuckin' )?wall|fuck this wall"
     r"|don't need a .*door", "mission.wall_breached", "C4, or the decision to use it"),
    (r"we're (in|inside|through)|^it's in\.|it's open|boom, it's open", "mission.were_in",
     "we are in / it is open"),
    # --- the objective finished, the next one, and the acknowledgement ---------------------
    (r"\bdone\b|finished|we're done|that's it|gettin' shit done|that's how", "mission.done",
     "the job, drill, hack or objective is done"),
    (r"found it|found (a|another|one)\b|finally found|here (it|'s|'s one|'s another)|it's here"
     r"|over (here|there)|there it is|another one",
     "mission.found_it", "found it / here it is"),
    (r"^got one|^we got one|^got them|^we got them|another one down|one down", "mission.got_one",
     "got one"),
    (r"all of (it|them)|that's all|the lot|got all|get all|got it all", "mission.got_all", "all of it"),
    (r"one more", "mission.one_more", "one more"),
    (r"grab (a|all|the)|carry this|get this (shit|stuff) moving|move it\b", "mission.grab_loot",
     "move the loot"),
    (r"taking our|stealing our|grabbing our|in our bags|in our shit|stop them", "mission.stealing_loot",
     "the cops are taking the loot"),
    (r"back to\b.*\b(work|job|business|task|grindstone)|get back to work|focus|back in the game"
     r"|job to do|still have a job", "mission.back_to_work", "a wave is over, back to the objective"),
    (r"\bnext\b|move on|finish what we came for", "mission.next_one", "on to the next objective"),
    (r"this is a robbery|listen up", "mission.oneoff_fwb_speech", "the heat speech"),
    (r"^(okay|alright|all right|right|will do|we'll do|we'll take care of it|on it|we're on it|i'm on it|consider it done"
     r"|i'll get it done|you got it|acknowledged|i hear ya)", "mission.im_on_it",
     "an acknowledgement"),
    # --- looking, spotting, ordering ------------------------------------------------------
    (r"keep \w* ?looking|search the place|check out the place|have a look|come on, look", "mission.search_find",
     "search the place / keep looking"),
    (r"\bmark\b|there he is|he's there|she's there|they're there|there they are|there she is",
     "mission.spot_mark", "the mark is spotted"),
    (r"^(come on then|kill|wipe|get him|fuck'em|fucking decimate|let's show them|boo)", "mission.engage",
     "an order to take them down"),
    (r"cover your ears|that was loud|ears are ringing|stand back|stay the fuck back|get back\b",
     "mission.stand_back", "stand back, cover your ears"),
    # --- the one-offs ---------------------------------------------------------------------
    (r"feeling about this", "mission.bad_feeling", "«I got a shitty feeling about this»"),
    (r"what (the fuck\w* )?(do we do )?(now|next)|now what|what were we doing|whatshit", "mission.what_now",
     "what now?"),
    (r"enough", "mission.oneoff_enough", "is that enough?"),
    (r"^bain", "mission.oneoff_bain", "calling Bain"),
    (r"clean the place", "mission.oneoff_cleared", "the area is cleared"),
    (r"^hey\.?$|how you doing", "mission.greeting", "a greeting"),
    (r"^(come on, )?find (him|her|them|that)|^(come on, )?find it", "callout.find_him", "an order to find him"),
    (r"find (the )?(mark|target)", "callout.find_target", "an order to find the mark"),
    (r"wait here|i'll wait|hang back|i'll be here|backup plan|watch things here", "mission.wait_watch",
     "waiting, keeping watch"),
    (r"if needed|if things (turn|fuck)|ready when|save you later|until you need me|count on me",
     "mission.call_if_need", "offering to be called"),
    (r"arrived|getaway|our ride|taxi for the payday|leg it|leggis", "mission.arrived",
     "the ride is here"),
)


def slots() -> dict[str, str]:
    """slot -> token, from every ledger row that already has both (the vocabulary's own answer)."""
    out: dict[str, str] = dict(MISSION_INTENTS)
    for h in ("Hila", "Hoxton", "Rust", "Sydney", "Clover"):
        for r in read_ledger(VOX / f"big_table_{h.lower()}.csv"):
            if (r["category"] or "").strip() and (r["intent"] or "").strip():
                out.setdefault(r["category"].strip(), r["intent"].strip())
    return out


def english(r: dict[str, str]) -> str:
    return (r["whisper_line"] or r["cut_line"] or "").strip()


def classify(line: str) -> str:
    """The slot this English line answers, or "" to keep `unclassified`."""
    key = line.strip().lower()
    if key in EXCEPTIONS:
        return EXCEPTIONS[key]
    for pattern, slot, _ in RULES:
        if re.search(pattern, key):
            return slot
    return ""


def expected(rows: list[dict[str, str]], token_of: dict[str, str]) -> tuple[list[dict[str, str]], dict[str, int]]:
    """The rows as they should be, plus the per-slot row counts."""
    counts: Counter[str] = Counter()
    out = []
    for r in rows:
        r = dict(r)
        if (r["bank"] == BANK and not (r["category"] or "").strip()
                and (r["intent"] or "").strip() in ("", "unclassified")):
            slot = classify(english(r))
            if slot:
                if slot not in token_of:
                    raise SystemExit(f"unknown slot {slot!r} for line {english(r)!r}")
                r["category"], r["intent"] = slot, token_of[slot]
                counts[slot] += 1
        out.append(r)
    return out, dict(counts)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    token_of = slots()
    bad = sorted({t for t in token_of.values() if t not in all_tokens()})
    if bad:
        print(f"unknown token(s) in the ledgers: {bad}", file=sys.stderr)
        return 2
    total = 0
    lines: dict[str, int] = defaultdict(int)
    for h in HEISTERS:
        path = VOX / f"big_table_{h.lower()}.csv"
        rows = read_ledger(path)
        want, counts = expected(rows, token_of)
        changed = sum(1 for a, b in zip(rows, want) if a["category"] != b["category"])
        total += changed
        if "--report" in args:
            left = [english(r) for r in want if r["bank"] == BANK and not r["category"]]
            for line in left:
                lines[line] += 1
            print(f"{h}: {changed} newly classified, {len(left)} rows still `unclassified`, "
                  f"{len({english(r) for r in want if r['bank'] == BANK and r['category']})} distinct "
                  "lines classified")
        if "--check" not in args and changed:
            write_ledger(path, want)
    if "--check" in args:
        if total:
            print(f"{total} mission-bank rows are not classified as the reading says: run "
                  "`python3 tools/classify_mission_lines.py`", file=sys.stderr)
            return 1
        print("mission lines: the ledgers match the reading")
        return 0
    if "--report" in args:
        print(f"\nstill `unclassified` ({sum(lines.values())} rows / {len(lines)} distinct lines):")
        for line, n in sorted(lines.items()):
            print(f"  {n}  {line[:96]}")
    print(f"classified {total} mission-bank rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
