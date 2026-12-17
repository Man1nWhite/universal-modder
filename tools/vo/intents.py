"""The intent vocabulary: one closed list of what a line is *for*, for every ledger.

`intent` used to exist only on Hila's rows (a 27-token list declared nowhere) and only for the
`regular_vox` bank. Since D146 it is one controlled vocabulary that every ledger row carries:

* **Hila** — from the ledger's `intent` (the slot's token) for `regular_vox`, and one
  `mission_*` token per `mission.*` slot for the `robbers_mission_gen` bank (whose slots have no
  shared-slot parent).
* **Rust** — the same token as the shared slot its `char_rust` ids map to. Rust records nothing
  of its own; that is the point (it is a re-voice of the same barks).
* **Sydney** — a per-category mapping (`SYDNEY_CATEGORY_INTENTS`) from her free-text `.docx`
  labels (`Follow (C)`, `Sniper (C)`, `Inspire?`, `Upstairs Direction`, …) to the same tokens.
  Slots a pack ships but Sydney does not cover keep her label unmapped and blank.
* **Hoxton / Clover** — no categories upstream, so *the line itself* is read (D165): a token from
  `tools/vo/readings.py` when the English says what the take does, else `unclassified` with the
  reason. (`unclassified` was the answer to every such row from D161 until that pass.)

The list is closed on purpose: `tests/test_intent_vocabulary.py` and `tests/test_intent_readings.py`
pin it, so a new slot cannot quietly invent a 35th spelling, and a new reading cannot invent a token.
"""
from __future__ import annotations

#: token -> what a line with this intent is doing. The key is what lands in the ledger.
INTENTS: dict[str, str] = {
    "acknowledge": "Confirming an order (\"Copy that.\")",
    "assault_advice": "Advice or a taunt inside an assault wave",
    "assault_end": "The assault wave is over — pull back, back to work",
    "assault_start": "The assault wave is starting — get ready, they are coming",
    "assault_state": "An assault wave when the take does not say which end",
    "call_teammate": "Calling a teammate by name or a generic \"hey, you\"",
    "caution": "Warn of danger nearby, or to hold back",
    "celebrate": "A cheer at a kill, a save or a lucky break — not the heist-end line",
    "cuffed_help": "Asking for help while handcuffed",
    "curse": "Frustration at a setback",
    "deploy_equip": "Dropping or deploying equipment",
    "downed_help": "Asking for a revive or backup while down, or telling the crew what to do",
    "found_item": "Announcing one of the objective items the crew was sent to find "
                  "(`Here's one`) — the v05/v06 find family, neither take claimed",
    "inspire": "Urging the crew on — move, hurry, or keep fighting",
    "inspire_revive": "The Inspire surge on a downed teammate: get up, or hold on",
    "intimidate_civilian": "Ordering civilians to stay down, move or talk",
    "intimidate_cop": "Ordering a cop to surrender or kneel",
    "killed_special": "Confirming a special unit is dead",
    "low_ammo": "Announcing low or empty ammunition",
    "low_health": "Reacting to being hurt, or asking for a medic bag",
    "mark_special": "Spotting a special unit, guard, camera or turret — a shout, not the camera feed",
    "mask_up": "The mask-on line at heist start",
    "objective_tech": "Reporting on objective hardware — drill, hack or computer: mounted, jammed, fixed or done",
    "pager": "Talking down a pager",
    "pickup": "Securing or announcing loot",
    "revived": "Thanks after being revived",
    "reviving": "Actually reviving a teammate",
    "spot_comment": "A comment about a place or thing seen",
    "squad_move": "Directing the crew's movement",
    "taunt": "Gloating at the enemy or the crew's luck — the sheet's `g90 Taunt`, which only "
             "fires once the heist is loud",
    "throwable": "Throwing or announcing a grenade",
    "victory": "A heist-end line",
    "watch_civs": "Watching or managing civilians",
    "unclassified": "No category upstream and the line itself cannot be read — the reason is in "
                    "`notes` (not \"we have not decided\")",
}

#: The mission/callout slot -> token table (D146): Hila's `robbers_mission_gen` bank and Rust's
#: direct callout groups. A slot that is a shared `regular_vox` slot takes that slot's token
#: instead, which it resolves from the ledger's own `intent` column.
MISSION_INTENTS: dict[str, str] = {
    # Hila's `robbers_mission_gen` slots. One token per distinct event meaning (D147): a slot
    # name is a label the pack author chose, the event ids and the English reference line say
    # what the bark *is*. The ledger carries the event ids and noise.
    "mission.arrived": "mission_arrived",            # escape vehicle arrived, "Our ride's here!"
    "mission.back_to_work": "mission_back_to_work",  # assault over, "Focus on the objective!"
    "mission.bad_feeling": "mission_bad_feeling",    # "I don't like this."
    "mission.call_if_need": "mission_call_if_need",  # "Give me a shout if you need me."
    "mission.chopper": "mission_chopper",            # "Chopper!"
    "mission.comp_done": "mission_obj_done",         # v24 "The Computer is done"
    "mission.crowbar": "mission_crowbar",            # v57 "Found Crowbar"
    "mission.done": "mission_done",                  # v07 "It's Done, It's finished"
    "mission.drill_done": "mission_drill_done",      # v23 "The Drill is done"
    "mission.engage": "mission_engage",              # "Take him down!"
    "mission.found_another": "mission_found_another",  # v06 "Found another one"
    "mission.found_it": "mission_found_it",          # v04 "Found it, It's here"
    "mission.got_all": "mission_loot_all",           # v22 "We got all of it"
    "mission.got_one": "mission_got_one",            # "Got one!"
    "mission.grab_loot": "mission_loot_move",        # v51 "Let's get this loot moving"
    "mission.greeting": "mission_greeting",          # v56 "Hey" (Counterfeit greeting)
    "mission.im_on_it": "mission_on_it",             # v01 "Okay, On it!"
    "mission.keycard_found": "mission_keycard_found",     # v10 "Found a Keycard (See)"
    "mission.keycard_worked": "mission_keycard_worked",   # "Keycard worked!"
    "mission.keycard_needed": "mission_keycard_needed",   # "Get the keycard!"
    "mission.manager": "mission_manager",            # v33 "Where's the manager!?"
    "mission.murkies": "mission_murkies",            # v50 "Murkies!"
    "mission.next_one": "mission_next_obj",          # v09 "C'mon onto the next objective"
    "mission.one_bag": "mission_loot_one",           # p27 "Loot Bag Secured"
    "mission.one_more": "mission_loot_more",         # "One more!"
    "mission.oneoff_bain": "mission_bain",           # v35 "Bain!?"
    "mission.oneoff_cleared": "mission_cleared",     # "That's it! Let's clear them out!"
    "mission.oneoff_enough": "mission_enough",       # v47 "Is that enough?"
    "mission.oneoff_get_keycard": "mission_keycard_needed",  # "Get the keycard!"
    "mission.oneoff_why": "mission_why",             # "Why am I doing this?" — a musing, not v56's greeting
    "mission.oneoff_fwb_speech": "mission_speech",   # v34 the heat speech
    "mission.open_it": "mission_open",               # v15/v16 "open this door"
    "mission.search_find": "mission_search",         # v44 "Keep looking"
    "mission.smell": "mission_smell",                # v53 "This place smells bad"
    "mission.spot_mark": "mission_spot_mark",        # v28 "Spotted the mark"
    "mission.stand_back": "mission_caution",         # "Cover your ears!"
    "mission.stealing_loot": "mission_loot_stolen",  # p31 "Cops are stealing our loot"
    "mission.swat_van": "mission_swat_van",          # "SWAT VAN!"
    "mission.vents": "mission_vents",                # v27 "There are cops in the vents"
    "mission.wait_watch": "mission_wait",            # "You go ahead, I'll keep watch."
    "mission.wall_breached": "mission_breach",       # v14 "We make our own doors"
    "mission.were_in": "mission_entered",            # v03 "We're in, We're Through"
    "mission.what_now": "mission_what_now",          # v36 "Fuck! Now what?"
    # Rust's direct callouts, keyed to the event they redirect. Same rules: the event decides,
    # and a Rust callout reusing Hila's event takes Hila's token.
    "callout.backup": "mission_backup",              # p32 "case the place, I'll wait here"
    "callout.bain": "mission_bain",                  # v35
    "callout.breach": "mission_breach",              # v14
    "callout.computer_done": "mission_obj_done",     # v24
    "callout.crowbar_found": "mission_crowbar",      # v57
    "callout.done": "mission_done",                  # v07 (it also covers g22, v23)
    "callout.door_opened": "mission_entered",        # v03
    "callout.enough": "mission_enough",              # v47
    "callout.escape": "mission_escape",              # v26 "There's our ride, there's our escape"
    "callout.exit": "mission_get_out",               # g07 "We gotta get out" (not a vehicle)
    "callout.find_him": "mission_find_him",          # v41 "C'mon find him"
    "callout.find_target": "mission_find_target",    # v39 "Find the mark, find the target"
    "callout.found_another": "mission_found_another",  # v06
    "callout.keep_looking": "mission_search",        # v44
    "callout.key_found": "mission_keycard_found",    # v10
    "callout.key_pickup": "mission_keycard_pickup",  # v11 "I got the Keycard (Pickup)"
    "callout.loot_move": "mission_loot_move",        # v51
    "callout.loot_stolen": "mission_loot_stolen",    # p31
    "callout.manager": "mission_manager",            # v33
    "callout.next_objective": "mission_next_obj",    # v09
    "callout.on_it": "mission_on_it",                # v01
    "callout.open_door": "mission_open",             # v15/v16
    "callout.search_place": "mission_search_place",  # v38 "Search the place"
    "callout.smell": "mission_smell",                # v53
    "callout.vents": "mission_vents",                # v27
}

#: mission tokens that no `mission.*`/`callout.*` slot names, because only Sydney's second table
#: reaches them: her labels split events Hila's slots lumped (`Drill Jammed Or Hack Stopped`,
#: `Objective Explosion`), and only she has a `helicopter inbound` label apart from `swat van`.
#: One token, one gloss, declared here so the vocabulary stays closed (D147).
MISSION_EXTRA: dict[str, str] = {
    "mission_civ_sit": "Order a civilian or the Taxman to sit / stay down",
    "mission_comp_jam": "The hack or computer has stopped",
    "mission_drill_jam": "The drill has jammed",
    "mission_explosion": "An objective explosion (C4, the Taxman limo)",
    "mission_hero_chopper": "An enemy helicopter inbound",
}

#: one gloss per mission token, so a reader can tell `mission_drill_done` from `mission_done`
MISSION_GLOSS: dict[str, str] = {
    "mission_arrived": "The escape vehicle / ride has arrived",
    "mission_back_to_work": "A wave is over — back to the objective",
    "mission_bad_feeling": "Dread before it starts (\"I don't like this\")",
    "mission_call_if_need": "Offering to be called if needed",
    "mission_chopper": "Announcing a chopper",
    "mission_obj_done": "The computer / hack finished",
    "mission_crowbar": "Found or obtained a crowbar",
    "mission_done": "The job, drill or objective is done",
    "mission_drill_done": "The drill finished",
    "mission_engage": "Ordering the crew to take a target down",
    "mission_found_another": "Found one more of something",
    "mission_found_it": "Found the objective, item or place",
    "mission_loot_all": "All the loot is secured",
    "mission_got_one": "Got one (loot or target)",
    "mission_loot_move": "Move the loot",
    "mission_greeting": "A greeting at a heist's start",
    "mission_on_it": "Acknowledging a mission order",
    "mission_keycard_found": "A keycard was found (seen)",
    "mission_keycard_worked": "A keycard was used successfully",
    "mission_keycard_needed": "A keycard is needed",
    "mission_keycard_pickup": "I picked the keycard up",
    "mission_manager": "Asking where the manager is",
    "mission_murkies": "Murkies / Murkywater mercenaries spotted",
    "mission_next_obj": "On to the next objective",
    "mission_loot_one": "One bag or item secured",
    "mission_loot_more": "Asking for one more bag",
    "mission_bain": "Calling Bain",
    "mission_why": "A one-off musing (\"Why am I doing this?\")",
    "mission_cleared": "The area is cleared",
    "mission_enough": "Asking whether it is enough",
    "mission_speech": "The heist's heat speech to the hostages",
    "mission_open": "Getting a door open",
    "mission_search": "Searching / keep looking",
    "mission_search_place": "Search the place",
    "mission_smell": "Commenting on a smell",
    "mission_spot_mark": "The mark / target is spotted",
    "mission_caution": "Stand back / cover your ears",
    "mission_loot_stolen": "Cops are stealing the loot",
    "mission_swat_van": "A SWAT van is inbound",
    "mission_vents": "Cops coming through the vents",
    "mission_wait": "Waiting, or keeping watch",
    "mission_breach": "Breaching a wall",
    "mission_entered": "We are in / through",
    "mission_what_now": "Asking what happens now",
    "mission_backup": "Waiting as backup",
    "mission_escape": "There is our ride / let's escape",
    "mission_get_out": "We have to get out",
    "mission_find_him": "Find him",
    "mission_find_target": "Find the mark / the target",
    "mission_question": "An open question bark with no slot of its own",
}

#: the crew and NPCs Sydney can call by name; such a category means "call that teammate"
SYDNEY_CALL_NAMES = frozenset({
    "dallas", "chains", "wolf", "houston", "hoxton", "clover", "bonnie", "bodhi", "dragan",
    "sokol", "jacket", "jiro", "wick", "rust", "scarface", "jimmy",
})

#: Sydney's `.docx` category stems -> a token. Her labels are free text: `(A)`/`(C)`/`(?)`
#: suffixes, a trailing `?` when the labeler was unsure, typos (`Cloacker`, `Shied`, `Camea`,
#: `Amo Bag`), and two-way labels (`Civ Stay Down Or Cop Dominate`, `Inspire (A)/Taxman Move`).
#: `normalize_sydney_category` reduces a label to a stem before this table is consulted.
SYDNEY_CATEGORY_INTENTS: dict[str, str] = {
    "acknowledged": "acknowledge",
    "correct": "acknowledge",
    "ammo bag deployed": "deploy_equip",
    "amo bag deployed": "deploy_equip",
    "body bag case": "deploy_equip",
    "body bag case deployed": "deploy_equip",
    "body bag deployed": "deploy_equip",
    "bodybag case deployed": "deploy_equip",
    "first aid kit deployed": "deploy_equip",
    "medic bag": "deploy_equip",
    "medic bag deployed": "deploy_equip",
    "assault advice": "assault_advice",
    "assault wave end": "assault_end",
    "assault wave ending": "assault_end",
    "assault wave incoming": "assault_start",
    "assault wave starting": "assault_start",
    "heist goes loud": "assault_state",
    "helicopter incoming": "assault_state",
    "loud as fuck": "assault_state",
    "police arrival": "assault_state",
    "wave advice": "assault_advice",
    "cuffed": "cuffed_help",
    "broken drill": "objective_tech",
    "computer stopped": "mission_comp_jam",
    "drill in place": "objective_tech",
    "drill jammed": "mission_drill_jam",
    "hack stopped": "mission_comp_jam",
    "drill placed": "objective_tech",
    "interrogation objective": "objective_tech",
    "objective almost done": "objective_tech",
    "objective complete": "objective_tech",
    "timer": "objective_tech",
    "being revived": "reviving",
    "revive": "reviving",
    "reviving": "reviving",
    "downed": "downed_help",
    "civ down": "intimidate_civilian",
    "civ get down": "intimidate_civilian",
    "confirmation": "acknowledge",          # her ".docx" second table: "Okay." / "Will do."
    "civ stay down": "intimidate_civilian",
    "civilain get down": "intimidate_civilian",
    "civilian get down": "intimidate_civilian",
    "civilian stay down": "intimidate_civilian",
    "civlian get down": "intimidate_civilian",
    "intimidation": "intimidate_civilian",
    "stay": "intimidate_civilian",
    "dominate 1": "intimidate_cop",
    "dominate 2": "intimidate_cop",
    "dominate 3": "intimidate_cop",
    "taxman move": "intimidate_cop",
    "taxman threat": "intimidate_cop",
    "taxman threaten": "intimidate_cop",
    "threaten": "intimidate_cop",
    "faster": "inspire",
    "inspire": "inspire",
    "inspire speed boost": "inspire",
    "inspire move": "inspire",
    "bulldozer kill": "killed_special",
    "cloaker kill": "killed_special",
    "dozer kill": "killed_special",
    "medic kill": "killed_special",
    "shield kill": "killed_special",
    "sniper kill": "killed_special",
    "taser kill": "killed_special",
    "hurt": "low_health",
    "injured": "low_health",
    "out of ammo": "low_ammo",
    "bulldozer": "mark_special",
    "camera": "mark_special",
    "camea": "mark_special",
    "captain": "mark_special",
    "cloaker": "mark_special",
    "clocker": "mark_special",
    "guard": "mark_special",
    "guard marked": "mark_special",
    "medic": "mark_special",
    "shield": "mark_special",
    "shied": "mark_special",
    "sniper": "mark_special",
    "swat turret": "mark_special",
    "taser": "mark_special",
    "turret": "mark_special",
    "mask up": "mask_up",
    "gage package collected": "pickup",
    "gage package secured": "pickup",
    "one bag secured": "pickup",
    "pager": "pager",
    "called": "squad_move",
    "direction": "squad_move",
    "direction ahead": "squad_move",
    "direction down": "squad_move",
    "direction left": "squad_move",
    "direction right": "squad_move",
    "down": "squad_move",
    "down direction": "squad_move",
    "downstairs direction": "squad_move",
    "escape arrived": "squad_move",
    "escape available": "squad_move",
    "escape here": "mission_escape",
    "follow": "squad_move",
    "forward direction": "squad_move",
    "inside direction": "squad_move",
    "left direction": "squad_move",
    "jump down direction": "squad_move",
    "leave": "squad_move",
    "move": "squad_move",
    "outside direction": "squad_move",
    "right direction": "squad_move",
    "straight direction": "squad_move",
    "up direction": "squad_move",
    "upstairs direction": "squad_move",
    "wrong direction": "squad_move",
    "objective here": "mission_found_it",
    "flashbang": "throwable",
    "grenade": "throwable",
    "smoke bomb": "throwable",
    "smoke grenade": "throwable",
    "tear gas": "throwable",
    "teargas": "throwable",
    "caution": "caution",
    "stealth": "caution",
    "wait": "caution",
    "command": "inspire",
    "heist complete": "victory",
    "heist completed": "victory",
    "heist success": "victory",
    "stealth heist success": "victory",
    "civilian follow": "watch_civs",
    "control civs": "watch_civs",
    "entering civilian populated area": "watch_civs",
    "revived": "revived",
}

#: Sydney's `.docx` second table (mission chatter) labels -> a token. These are longer, more
#: specific labels (`Objective Character Spotted`, `Drill Complete/Hack Complete`), and the
#: mapper strips `X/Y/Z` alternatives to the first reading before consulting this table.
SYDNEY_MISSION_INTENTS: dict[str, str] = {
    "all items secure": "mission_loot_all",
    "objective item obtained": "mission_loot_one",
    "gage package secure": "mission_loot_one",
    "bag secure": "mission_loot_one",
    "all items secured": "mission_loot_all",
    "bag secured": "mission_loot_one",
    "cops taking bags": "mission_loot_stolen",
    "crowbar obtained": "mission_crowbar",
    "door requires drill": "mission_open",
    "drill complete": "mission_drill_done",
    "drill finished": "mission_drill_done",
    "drill jammed": "mission_drill_jam",
    "hack stopped": "mission_comp_jam",
    "objective complete": "mission_obj_done",
    "gage package secured": "mission_loot_one",
    "greeting": "mission_greeting",
    "hack complete": "mission_obj_done",
    "heat speech": "mission_speech",
    "helicopter inbound": "mission_hero_chopper",
    "hack stopped or drill jammed": "mission_drill_jam",
    "idle during stealth": "mission_wait",
    "keycard obtained": "mission_keycard_found",
    "loot found": "mission_found_it",
    "loot located": "mission_found_it",
    "murkywater enemy located": "mission_murkies",
    "murkywater enemy spotted": "mission_murkies",
    "objective character located": "mission_spot_mark",
    "objective character spotted": "mission_spot_mark",
    "objective explosion": "mission_explosion",
    "objective item located": "mission_found_it",
    "objective located": "mission_found_it",
    "skydiving": "mission_entered",          # the jump into the heist: the entry moment
    "sitting taxman in chair": "mission_civ_sit",
    "swat van inbound": "mission_swat_van",
    "taxman limo stuck": "mission_engage",   # "Shoot it down." is an order, not a completion
    "use crowbar": "mission_open",
    "find objective": "mission_search",
    "find objective character": "mission_search",
    "find objective item": "mission_search",
    "wick hostages on bank job": "mission_question",  # "What is that smell?" (see mission.smell)
}

#: stems that are a pointer to another row rather than an intent
SYDNEY_NOT_INTENTS = frozenset({"name"})


def normalize_sydney_category(category: str) -> str:
    """Reduce a free-text `.docx` category to a stem: no `(A)`/`(C)`/`(?)`, no `?`, no
    `X or Y` second clause, no `X/Y` second clause, no leading/trailing junk."""
    import re

    stem = category.strip().lower()
    stem = re.sub(r"\([a-z?]+\)", " ", stem)      # every parenthesised marker, anywhere
    stem = stem.replace("?", " ").replace("/", " ")
    stem = re.sub(r"\s+or\s+.*$", " ", stem)      # a two-way label: the first reading wins
    stem = re.sub(r"[^a-z0-9 ]", " ", stem)
    stem = re.sub(r"^cop ", "", stem)             # "Cop Dominate 2" -> "dominate 2"
    return re.sub(r"\s+", " ", stem).strip()


def token_for_sydney_category(category: str) -> str:
    """The token for one of Sydney's free-text `.docx` categories, or '' when unmapped."""
    stem = normalize_sydney_category(category)
    if not stem or stem in SYDNEY_NOT_INTENTS:
        return ""
    if stem in SYDNEY_CATEGORY_INTENTS:
        return SYDNEY_CATEGORY_INTENTS[stem]
    if stem in SYDNEY_CALL_NAMES:                  # "Hoxton (Injured)", "Clover (A)"
        return "call_teammate"
    # "watchdogs day 1 start reservoir dogs second day start": a heist-start note, not a label.
    # Her one line under it is "I'm getting a bad feeling about this." — `mission.bad_feeling`
    # ("I don't like this.") is the same bark; `mission.oneoff_fwb_speech` is the real speech.
    if "start" in stem.split() and ("day" in stem.split() or "speech" in stem.split()):
        return "mission_bad_feeling"
    # "inspire taxman move" / "civ stay down cop dominate": a slash clause whose second half
    # survived. Try the stem's leading words, longest first.
    words = stem.split()
    for take in range(len(words) - 1, 0, -1):
        head = " ".join(words[:take])
        if head in SYDNEY_CATEGORY_INTENTS:
            return SYDNEY_CATEGORY_INTENTS[head]
    return ""


def mission_token(slot: str) -> str:
    return MISSION_INTENTS.get(slot, "")


def all_tokens() -> dict[str, str]:
    """Every token the ledgers may use, with its gloss: the base list plus the two mission tables."""
    out = dict(INTENTS)
    out.update(MISSION_GLOSS)
    out.update(MISSION_EXTRA)
    for table in (MISSION_INTENTS, SYDNEY_MISSION_INTENTS):
        for token in table.values():
            out.setdefault(token, "")
    return out


def token_for_sydney_mission_category(label: str) -> str:
    """The token for one of Sydney's `.docx` second-table labels, or '' when unmapped."""
    stem = normalize_sydney_category(label)
    if not stem:
        return ""
    # the second table's own labels win: "Objective Item Obtained" there is a bag going in, while
    # the same words in the fine table are a "steal the item" bark
    if stem in SYDNEY_MISSION_INTENTS:
        return SYDNEY_MISSION_INTENTS[stem]
    if stem in SYDNEY_CATEGORY_INTENTS:
        return SYDNEY_CATEGORY_INTENTS[stem]
    if stem in SYDNEY_CALL_NAMES:
        return "call_teammate"
    words = stem.split()
    for table in (SYDNEY_MISSION_INTENTS, SYDNEY_CATEGORY_INTENTS):
        for take in range(len(words) - 1, 0, -1):
            head = " ".join(words[:take])
            if head in table:
                return table[head]
    return ""
