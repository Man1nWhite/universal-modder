"""Line readings (D165): what a take *does* when upstream hands us no category.

D161 made `intent` total and said `unclassified` where no category exists. That was honest for the
cell but it left 207 rows whose English line is perfectly readable — `Here's one!`, `Shit's stuck.`,
`Get stuffed, you arseholes!`, `We're through!` — saying only "upstream is silent". The owner read
those lines and asked for the purpose to be recorded (D165), so this module is the reading:

* one rule per token: the lines it covers and **why** they are read that way. The evidence is the
  line itself plus, where one exists, the reference sheet's own event wording (the sheet names
  `g90 Taunt`, `p31 Cops are stealing our loot`, `g20 Jump Down`, `v44 Keep looking`, …);
* a leftover needs a **reason**, not silence: a garbled line, a one-word question with no object, a
  "use this" that never names the thing. Those stay `unclassified` and their reason is written down
  here, printed in `intent_audit.md`, and enforced by `tests/test_intent_vocabulary.py`.

Two rules keep the reading from becoming a claim it cannot support:

1. **A reading never invents a category.** `category` says which slot a take sits in; a line read
   from its English text says nothing about that, so `category` stays blank and only `intent` is
   written. `tools/fill_unclassified.py` is the only writer.
2. **A reading is a whole-line match.** `normalize()` folds case, whitespace and punctuation and
   nothing else: no substrings, no keywords. `Hurry up.` is read, `Can you bloody hurry up?` is a
   separate line because it is a separate recording.

`taunt` and `celebrate` were added to the vocabulary by this pass (D165; `found_item` was added
alongside them and retired in D166 in favor of `mission_got_one` and `mission_found_another`). The
rest of the readings reuse the tokens the table already had — `curse` for a shout at a setback,
`objective_tech` for jammed hardware, `mission_entered` for `We're through!`, and so on.
"""
from __future__ import annotations

import re

#: token -> (why a line in this group is read this way, the exact English lines)
READINGS: dict[str, tuple[str, tuple[str, ...]]] = {
    "taunt": (
        "addressed at the enemy or the crew — goading, insult, bravado. The reference sheet has the "
        "event for it: `g90 - Taunt (Only when Heist has gone Loud, otherwise blank)`",
        (
            "Payday, pay fucking bastard day!",
            "Let's have a kailey, people.",
            "Let's have a kelly people!",
            "Let's have a hooly!",
            "Ha ha, get on the dance floor, lads, they're playing my song.",
            "Oh, look at all that, making me all buttery.",
            "Get me on the late show, I got a great story to tell!",
            "Right! Get your steel out, lads!",
            "The others turn it up to 11 coppers, but I'm your number 13.",
            "YAAAHHHHH!",
            "For Ireland!",
            "For freedom!",
            "Glad I didn't have to pick that one in the middle of a fire fight.",
            "Ha, let's see what you got then.",
            "Let's see what you got then.",
            "For me, the action is the juice.",
            "Feels almost dishonest.",
            "I'm in it for Plan B.",
            "Fuck keycards when you can blow shit up.",
            "Let's make this a ripper of a day.",
            "You ready for some fun or what?",
            "Show me what the hype's all about!",
            "I'll show you how we Aussies do things!",
            "I'm gonna enjoy tearing these cops to shreds.",
            "I enjoy killing, that's a simple truth of the matter.",
            "I'll show you the definition of chaos.",
            "I'll show you why you made the right choice by letting me join the gang.",
            "About to kill me some fascist pigs.",
            "My story doesn't end today. It's barely begun.",
            "This is what I live for!",
            "Haa! This is what I live for!",
            "I'll fucking burn down the place.",
            "No wacking furries, we got this!",
            "No walking furries!",
            "Bring it!",
            "Fuckin' cock-suckers, bring it then!",
            "Come on then, you fucking tosses.",
            "Die, you dipshit!",
            "Get stuffed! No one can stop us!",
            "Get stuffed, you arseholes!",
            "Let's show those fuckwits who they're messing with.",
            "Time we make an example of these fuckwits, don't mess with us.",
            "Stuff him good!",
            "Give it to him!",
            "Ha, take that.",
            "Banks banks banks",
            "And they score",
            "Hah hah, this isn't your day is it sunshine",
            "Lets be avenue, fellas!",
            "Yeah I bet today didn't turn out quite as you expect it eh",
            "Relax, this is a walk in the park",
            "What a rocket!",
            "White, the twat's out!",
            "We left those knobheads dry.",
            "That's right, motherfuckers.",
            "Boo ya, motherfuckers!",
            "Booyah, motherfuckers!",
            "Time to blow shit up!",
        ),
    ),
    "celebrate": (
        "a shout of triumph at the crew's own success with nobody addressed — a kill, a save, a "
        "lucky break. `victory` is the heist-end line, so a mid-heist cheer needed its own token",
        (
            "YES! FUCKING YES!",
            "FUCKING YEAH!",
            "Yes, yes!",
            "Yes, yeah.",
            "Yeah, yeah.",
            "Praise the Lord!",
            "Hallelujah.",
            "Kaboom!",
            "All too easy.",
            "And it's that easy!",
            "Fuckin' easy.",
            "This makes shit easy.",
            "Well, bugger me, this is easy.",
            "Fucking hell, these things make it too easy!",
            "Well, bugger me, that's bloody nice.",
            "Bloody free pass!",
            "Haha, would you look at that!",
            "Ha ha ha! Fuckin' look at that!",
            "Ha ha ha, fuck yes!",
            "That's what I'm talking about!",
        ),
    ),
    "curse": (
        "frustration, pain or fear at a setback — the token's own gloss, and the sheet's `g29 FUCK!` "
        "and `g60 SHIT!` are the events behind it",
        (
            "Aw, what a fucking shambles.",
            "Tired to fuck, lads.",
            "Oh, come on!",
            "Ah, come on.",
            "Ah, we're not, come on now!",
            "Christ, it's like watching Shide Troy!",
            "Crikey, this is boring.",
            "Shite, I'm fucking shitting bricks over here.",
            "SHIT, I'm fucking shitting bricks over here!",
            "Son of a bitch!",
            "Ah, shit!",
            "Fuck me!",
            "Ah, fuck!",
            "FUCKIN' HELL!",
            "Oh, fuck!",
            "Shit!",
            "Oh, shit!",
            "What?! You hurt fuckin' tool?!",
            "You toss it, could you have warned us?",
        ),
    ),
    "caution": (
        "a warning that danger is near or about to go off — the token's gloss, and the sheet's "
        "`f42_any Look Out!` / `f45x_any Watch out!` events",
        (
            "Careful!",
            "Careful now!",
            "Oh, long arm of the law is reaching for us.",
            "Shit's about to blow.",
        ),
    ),
    "objective_tech": (
        "reporting on the objective hardware — the token covers drill, hack and computer "
        "\"mounted, jammed, fixed or done\", and these lines say jammed (`d01x_sin`, `d03_plu`)",
        (
            "It's in!",
            "Stuck! Fuck!",
            "Fuckers stuck!",
            "Fuck is stuck!",
            "Shit's stuck.",
            "Fuck, it's stuck.",
            "Can't move the fucker.",
        ),
    ),
    "inspire": (
        "urging the crew on — hurry, keep going: the sheet's `g09 Hurry` / `g18 Move (Inspire go "
        "faster)` are the same job",
        (
            "We're doing great, keep it up!",
            "Hurry up.",
            "Hurry, hurry!",
            "Bloody hell, hurry up!",
            "Can you bloody hurry up?",
            "Can someone make the shit go faster?",
            "Chop fucking chop, you malignant little shite!",
            "Just get it done!",
            "Give it all ya got!",
            "Come on!",
        ),
    ),
    "squad_move": (
        "directing the crew's movement — `jump` is the sheet's `g20 - Jump Down`, `Who's watching "
        "the flanks?` cites `p26 - Cover their flanks` (D166), and the rest are the `g13 Let's Go` "
        "family",
        (
            "jump",
            "Let's go lads.",
            "Let's fucking go.",
            "Let's just fucking go.",
            "Let's fuckin' go!",
            "Onward! Come on, lads!",
            "Go on ahead.",
            "Who's watching the flanks?",
        ),
    ),
    "mission_engage": (
        "an order to open fire on something — the sheet's `g23 - Shoot em!`; `mission.engage` is the "
        "position for it, and none of these ids carries that slot",
        (
            "Fire at it.",
            "Just shoot the fucking thing.",
            "Fucking shoot it down.",
            "Keep shooting!",
        ),
    ),
    "acknowledge": (
        "confirming an order — `ack.copy` / `Confirmation` are the slots that say it",
        (
            "Will do!",
            "Got it.",
            "On it.",
            "I hear ya.",
            "We're on it.",
            "We'll take care of it.",
        ),
    ),
    "mission_got_one": (
        "announcing one of the objective items found — the sheet's `v05 Found one, Got one`, "
        "matching `mission.got_one` (D166; split from retired `found_item`)",
        ("Here's one!",),
    ),
    "mission_found_another": (
        "announcing another objective item found — the sheet's `v06 Found another one, Found one "
        "more`, matching `callout.found_another` (D166; split from retired `found_item`)",
        ("Here's another.",),
    ),
    "mission_arrived": (
        "an objective or escape vehicle arriving — the sheet's `v20 It's here, It has Arrived`, "
        "matching `mission.arrived` (D166; moved from `caution`)",
        ("Here it comes!",),
    ),
    "mission_explosion": (
        "warning of an imminent objective blast — matching Sydney's `Objective Explosion` line "
        "of the same wording (D166; moved from `caution`)",
        ("This is gonna blow!",),
    ),
    "assault_end": (
        "the wave is over — \"pushed them back\" is what `p24 Alright, back to work (Police assault "
        "over)` says in the same breath, and `assault.retreat` is the slot",
        ("We pushed them back",),
    ),
    "mission_get_out": (
        "`Get out.` is the escape order — `callout.exit` / `g07 We gotta get out`",
        ("Get out.",),
    ),
    "mission_loot_move": (
        "an order to grab the loot — the sheet's `v51` family, `mission.grab_loot` / "
        "`callout.loot_move`",
        (
            "Grab a bag and go.",
            "Grab a fuckin' bag and move it!",
            "Fuck no, take it all.",
        ),
    ),
    "mission_loot_stolen": (
        "the sheet's own `p31 - Cops are stealing our loot`, and `mission.stealing_loot` is its "
        "position",
        ("Fuckin' cops are takin' our bags.",),
    ),
    "mission_search": (
        "`v44 Keep looking` / `callout.keep_looking` is the position the line answers",
        ("Keep fuckin' looking.",),
    ),
    "mission_cleared": (
        "`mission.oneoff_cleared` — the area is clear after a fight",
        ("All of them dead!",),
    ),
    "mission_entered": (
        "`v03 - We're in, We're Through`: the line is the event's own text",
        ("We're through!",),
    ),
    "mission_what_now": (
        "asking what happens now — the sheet's `v36 - Fuck! Now what?`",
        (
            "What fucking now?",
            "So what the fuck do we do now then?",
            "And now, bloody what?",
            "Yeah, and what now?",
        ),
    ),
    "mission_next_obj": (
        "asking for the next objective — `v09 C'mon onto the next objective`",
        (
            "What are we up to next?",
            "Keep going, what's next?",
        ),
    ),
    "mission_bain": (
        "calling Bain — `callout.bain` / `v35 - Bain!?`",
        ("Bain!",),
    ),
    "mission_enough": (
        "asking whether the crew has enough — `callout.enough`",
        ("Have we got enough?",),
    ),
    "spot_comment": (
        "a bare point at something seen (\"There!\", \"What's that?\"). `spot_comment` is the "
        "generic spot; the specific targets (`There he is`, `There it is`) are mission positions "
        "and no such id carries one",
        (
            "There!",
            "What's that?",
        ),
    ),
    "downed_help": (
        "asking for a hand while down — `downed.need_help`",
        ("Gimme a bloody hand here!",),
    ),
}

#: normalized line -> why it stays `unclassified`. The reason is the point: a reader must be able
#: to see that the leftover was read and rejected, not skipped.
LEFTOVER: dict[str, str] = {
    "Fecating's here!": "garbled in Whisper and in the sheet (`Fecating` names nothing): no read",
    "Hiding.": "one word with no context: a stealth cue and a bot line would read the same",
    "Towers?": "a one-word question about a place; the sniper slots are `mark_special` and this "
               "line names no unit",
    "The bastard lot fucking grand.": "garbled: no parseable meaning in Whisper or the sheet",
    "Case to joint.": "\"case the joint\" is scouting; the vocabulary has no scouting token",
    "Now you go off on your own.": "a split-up order or a complaint about one: either read guesses",
    "Skip the bullshit using this.": "\"use this\" never names the item, so it is not a "
                                     "deploy/keycard throw we can name",
    "Get ready!": "a readiness order with no wave evidence: `assault_start` would claim a wave",
    "Who's got some?": "a question with no object (some of what: ammo, bags, bodies?)",
    "How much more? I've got some bullets to dish out.": "asks how much longer: `mission_enough` is "
                                                         "about loot and `mission_wait` about waiting",
    "Don't buddy, slow down, next!": "garbled (`don't buddy`): the order it gives cannot be read",
    "Hey, stop that depth ship before he gets away!": "garbled (`depth ship`): the target cannot be "
                                                      "read",
}

_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00b4": "'"})


def normalize(text: str) -> str:
    """Fold case, quotes, punctuation and whitespace; nothing else."""
    text = (text or "").translate(_QUOTES).lower()
    text = re.sub(r"[^a-z0-9' ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _flatten() -> dict[str, str]:
    out: dict[str, str] = {}
    for token, (_why, lines) in READINGS.items():
        for line in lines:
            key = normalize(line)
            if key in out:
                raise ValueError(f"line read twice: {line!r} ({out[key]}, {token})")
            out[key] = token
    for line in LEFTOVER:
        key = normalize(line)
        if key in out:
            raise ValueError(f"line is both read and left over: {line!r}")
    return out


#: normalized English line -> intent token, built from `READINGS` (and checked for collisions at
#: import: a duplicate would silently read a line twice)
LINES: dict[str, str] = _flatten()

#: normalized line -> why it is not read
REASONS: dict[str, str] = {normalize(line): why for line, why in LEFTOVER.items()}


def token_for(*texts: str) -> str:
    """The reading for the first of `texts` that is in the table, else ``\"\"``."""
    for text in texts:
        token = LINES.get(normalize(text), "")
        if token:
            return token
    return ""


def reason_for(*texts: str) -> str:
    """The recorded reason for the first of `texts` that is in `LEFTOVER`, else ``\"\"``."""
    for text in texts:
        why = REASONS.get(normalize(text), "")
        if why:
            return why
    return ""


def why(token: str) -> str:
    """The evidence note for a token's reading."""
    return READINGS[token][0] if token in READINGS else ""


def lines_of(token: str) -> tuple[str, ...]:
    return READINGS[token][1] if token in READINGS else ()
