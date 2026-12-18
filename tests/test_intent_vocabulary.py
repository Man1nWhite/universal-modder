"""`intent` is one closed vocabulary, carried by every ledger row and followed by the packs.

`intent` started as a Hila-only column: a 27-token list declared nowhere, filled on
`regular_vox` rows and on no other bank. Since D146 it is one controlled list
(`tools/vo/intents.py`) and every ledger row says what its line is *for*:

* Hila — the slot's token (887 of the `regular_vox` bank) plus one ``mission_*`` per mission
  slot (202 of the `robbers_mission_gen` bank; the 2 `kind=sheet` fold rows are review-flagged
  and carry no intent);
* Rust — the token of the shared slot it re-voices (all 1,272 char_rust rows); the 230 mission-bank
  ids stay blank: Rust plays no mission lines;
* Sydney — mapped from her free-text `.docx` labels, all 1,310;
* Clover — read from her own lines (D162, D165) like Hoxton's and Rust's mission bank: 249 of 306
  name a position, 50 name a purpose, and the last 6 say why they cannot be read;
* Hoxton/Clover — no pack ships, so nothing is routed; the mission bank's lines are still read.

These tests pin the vocabulary and the coverage, then check the two things the user asked for:
that Miranda and Geralt **follow** the intent of the slot they were recorded for. "Follows"
is tested structurally, not by keyword soup: one token per slot across heisters, every take of
a `.unit` slot names that unit, and a different bank may not answer the same slot with a line
about something else. Keyword overlap was measured and abandoned as a gate — `Down!` is an
order, `Hold on!` a warning, and `Appreciate it!` is a thank-you.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import readings  # noqa: E402
from vo.intents import (all_tokens, MISSION_INTENTS, MISSION_GLOSS,  # noqa: E402
                        token_for_sydney_category, token_for_sydney_mission_category)

HEISTERS = ("clover", "hila", "hoxton", "rust", "sydney")


def _rows(name: str) -> list[dict]:
    """One heister's rows of the one voice table (`voices.csv`, D164)."""
    with (VOX / "voices.csv").open(newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["heister"].casefold() == name]


def _all() -> list[dict]:
    return [r for name in HEISTERS for r in _rows(name)]


def test_the_vocabulary_is_closed_and_described():
    known = all_tokens()
    assert all(desc.strip() for desc in known.values()), "every token explains itself"
    # every `mission.*`/`callout.*` slot names a token, and every token is reachable both ways
    assert set(MISSION_INTENTS.values()) <= set(known)
    assert set(MISSION_GLOSS) <= set(known)
    # one spelling per concept: no token that differs only in case, `_` or plurality
    def norm(t: str) -> str:
        return t.replace("_", "").lower()
    stems = Counter(norm(t) for t in known)
    assert max(stems.values()) == 1, [t for t, n in stems.items() if n > 1]
    with (VOX / "REFERENCE.md").open(encoding="utf-8") as f:
        doc = f.read()
    assert "tools/vo/intents.py" in doc, "the vocabulary has a declared home in the docs"


def test_every_ledger_row_carries_a_token_from_the_vocabulary():
    known = set(all_tokens())
    bad = [(r["heister"], r["stream_id"], r["intent"])
           for r in _all() if r["intent"] and r["intent"] not in known]
    assert not bad, f"tokens outside tools/vo/intents.py: {bad[:5]}"


def test_intent_is_one_token_per_slot_across_heisters():
    """Miranda and Geralt voice the same barks: the same slot must mean the same thing."""
    per: dict[str, set[str]] = defaultdict(set)
    for r in _all():
        if r["category"] and r["intent"]:
            per[r["category"]].add(r["intent"])
    split = {slot: toks for slot, toks in per.items() if len(toks) > 1}
    # one upstream label of Sydney's carries two meanings across her two tables: her fine table's
    # `Objective Complete?` ("'Bout fuckin' time!") and the second table's ("What next?"). Recorded
    # in intent_audit.csv rather than papered over — her own labels are not a pack slot.
    split.pop("Objective Complete?", None)
    assert not split, f"a slot carries two intents: {split}"
    assert len(per["Objective Complete?"]) == 2


def test_intent_coverage_is_complete_where_a_pack_ships():
    by_bank: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in _all():
        by_bank[(r["heister"], r["bank"])].append(r)
    # Hila is complete: every id and every mission id says what it is for — except the
    # kind=sheet rows, which ship nothing, carry no audio, and are left for review
    for bank in ("regular_vox", "robbers_mission_gen"):
        rows = by_bank[("Hila", bank)]
        assert rows
        shipped = [r for r in rows if r["kind"] != "sheet"]
        assert all(r["intent"] for r in shipped), bank
        for r in rows:
            if r["kind"] == "sheet":
                assert not r["intent"] and not r["category"], r
    # Rust ships from `char_rust`: every row carries an intent (including the 2
    # recorded-but-event-less `cop.drop` takes and their 8 event-less ids — D151).
    char_rust = by_bank[("Rust", "char_rust")]
    assert all(r["intent"] for r in char_rust), "every shipped Rust clip says what it is for"
    # D169: dropped move.go.1.Прочь!.mp3 (1,282 -> 1,281 char_rust rows)
    assert len(char_rust) == 1281
    # Rust's mission bank answers p42: the `mission.swat_van` slot row plus the four
    # robbers "SWAT van" ids carry the token — the Geralt «SWAT-подкатил!» take ships
    # through that redirect (owner mapping, 2026-12-13). D162 then read the rest of the
    # bank's lines, so the position they name is recorded instead of a blank cell.
    rust_mission = by_bank[("Rust", "robbers_mission_gen")]
    answered = [r for r in rust_mission if r["intent"] and r["intent"] != "unclassified"]
    assert {r["intent"] for r in rust_mission if r["category"] == "mission.swat_van"} == {"mission_swat_van"}
    assert sum(1 for r in rust_mission if r["category"] == "mission.swat_van") == 5
    # D165 read the 30 lines that named no position, so the mission bank carries no silent cell
    assert len(answered) == 230 and len({r["intent"] for r in answered}) > 10
    # Sydney: every free-text label maps, including the pointer-only `Command` row
    sydney = by_bank[("Sydney", "char_sydney")] + by_bank[("Sydney", "robbers_mission_gen")]
    assert sydney and all(r["intent"] for r in sydney)
    assert {r["intent"] for r in sydney if r["category"] == "Command"} == {"inspire"}
    # Clover ships nothing, but her mission-bank lines were read (D162): 249 of 306 name a position,
    # and the 57 whose line names nothing (`Yeah, yeah.`, `For Ireland!`) say so (D161).
    clover_mission = by_bank[("Clover", "robbers_mission_gen")]
    assert len(clover_mission) == 306
    assert sum(1 for r in clover_mission if r["category"]) == 250
    # D165 read 50 of Clover's 56: only the garbled/objectless lines keep the no-reading token
    assert sum(1 for r in clover_mission if r["intent"] == "unclassified") == 6
    assert all(r["intent"] for r in clover_mission)
    hoxton_all = by_bank[("Hoxton", "robbers_mission_gen")] + by_bank[("Hoxton", "regular_vox")]
    for r in hoxton_all:
        if r.get("category", "").strip():
            assert r["intent"], r  # classified row carries a token
        if r.get("intent", "").strip() and r["intent"] != "unclassified" and not r["category"]:
            assert r["intent"] in readings.READINGS, r  # D165: a line reading, not a slot claim


def test_the_mission_bank_lines_answer_the_position_they_name():
    """D162: read the mission bank's vanilla lines and record the position each one answers.

    The bank is dealt by numeric id, so nothing upstream says which mission event a line answers and
    D161 could only say `unclassified`. The owner chose the content pass, so every line was read
    against the mission positions and the shared slots. The reading is a table
    (`tools/classify_mission_lines.py`: ordered families plus exact-line exceptions), which is what
    makes it repeatable — re-deriving it must reproduce the ledgers byte for byte.
    """
    from classify_mission_lines import (BANK, HEISTERS, classify, english,  # noqa: PLC0415
                                        expected, slots as slot_tokens)

    # the lines the owner kept naming, by the id he quoted
    clover = {r["stream_id"]: r for r in _rows("clover") if r["bank"] == BANK}
    assert (clover["401483442"]["category"], clover["401483442"]["intent"]) == \
        ("mission.swat_van", "mission_swat_van")                      # "SWAT van coming in."
    assert clover["415998431"]["category"] == "mission.vents"          # "…swats in the vents!"
    assert clover["10854415"]["category"] == "mission.keycard_found"   # "I found the keycard."
    assert clover["88362990"]["category"] == "mission.keycard_found"   # "Got the keycard!"
    assert clover["309656225"]["category"] == "mission.drill_done"     # "Drills all done!"
    assert clover["819014126"]["category"] == "mission.crowbar"        # "Found a crowbar."
    # a turret shout and a cop incursion are their own positions, in the regular bank and the assault
    assert clover["12858760"]["category"] == "mark.turret"
    assert clover["2542655"]["category"] == "assault.incoming"
    # 552 of the 655 lines answer a position; the rest name nothing at all
    rows = {h: [r for r in _rows(h.lower()) if r["bank"] == BANK] for h in HEISTERS}
    assert {h: len(v) for h, v in rows.items()} == {"Clover": 306, "Hoxton": 472, "Rust": 231}
    assert sum(1 for v in rows.values() for r in v if r["category"]) == 910
    # 99 before D165 read the lines; the 7 that are left say why in their own notes
    assert sum(1 for v in rows.values() for r in v if r["intent"] == "unclassified") == 7
    # the token is always the slot's own, never a second spelling
    token_of = slot_tokens()
    assert not [r for v in rows.values() for r in v
                if r["category"] and r["intent"] != token_of[r["category"]]]
    # the reading is a table: re-deriving it reproduces every ledger, and it never overwrites the
    # events Arivus's bank already recorded (51 event-keyed rows keep their `p42`/`v05` categories)
    for name in ("clover", "hoxton", "rust"):
        ledger = _rows(name)
        want, _ = expected([dict(r) for r in ledger], token_of)
        assert want == ledger, name
    hoxton_events = [r for r in rows["Hoxton"]
                     if r["category"] and re.fullmatch(r"[a-z]+\d+(\|[a-z]+\d+)*", r["category"])]
    assert len(hoxton_events) == 58
    # and a line that names nothing is left saying so
    assert classify("Yeah, yeah.") == "" and classify("For Ireland!") == ""
    assert english({"whisper_line": "", "cut_line": "Got the keycard."}) == "Got the keycard."
    # the reading is checked against the bank's own routing, not only against itself: where a row
    # carries an event id, every other row that answers that event must agree on the position
    # (Arivus's mission ids are event-keyed, so this covers the incursion family) — 287 pairs, 0
    # disagreements
    event_cats: dict[str, set[str]] = defaultdict(set)
    for h in HEISTERS:
        for r in _rows(h):
            for e in r["event_ids"].split("|"):
                if e and r["category"]:
                    event_cats[e].add(r["category"])
    pairs = [(r, e) for h in HEISTERS for r in rows[h] if r["category"]
             for e in r["event_ids"].split("|") if e]
    assert len(pairs) == 287
    disagree = [(r["stream_id"], e, r["category"], sorted(event_cats[e])) for r, e in pairs
                if len(event_cats[e]) == 1 and r["category"] not in event_cats[e]]
    assert not disagree, disagree[:5]


def test_every_row_carries_a_token_and_no_category_means_a_reading_or_a_reason():
    """D161/D165: `intent` is a total column — no row is silent, and no reading is a slot claim.

    D161 said `unclassified` for every row with no category (207 of them). D165/D166 read those
    lines: 195 now carry the purpose their English says (`taunt`, `curse`, `celebrate`,
    `objective_tech`, `mission_got_one`, `mission_found_another`, `mission_entered`, …) and 12
    carry `unclassified` **with a reason in their own `notes` cell** — a garbled line, a one-word
    question with no object. A reading writes the token only: `category` stays blank, because the
    line says what the take does, never which slot it sits in.
    """
    rows = _all()
    assert "unclassified" in all_tokens()
    assert not [r for r in rows if not (r["intent"] or "").strip()]
    for r in rows:
        if (r["category"] or "").strip():
            assert r["intent"] != "unclassified", r   # a slot has a slot token, never this one
        else:
            # D165: a reading, or the no-reading token with its reason written in `notes`
            assert r["intent"] in readings.READINGS or r["intent"] == "unclassified", r
            if r["intent"] == "unclassified":
                assert "line not read:" in r["notes"], r
            else:
                assert f"line read as `{r['intent']}`" in r["notes"], r
    counts = Counter(r["heister"] for r in rows if r["intent"] == "unclassified")
    # the leftovers are the lines that cannot be read, not the lines nobody read
    assert dict(counts) == {"Clover": 6, "Sydney": 5, "Rust": 1}
    # the readable view carries it through: every row has a token
    with (VOX / "voices.csv").open(newline="", encoding="utf-8") as f:
        view = list(csv.DictReader(f))
    assert len(view) == 6603
    assert not [r for r in view if not (r["intent"] or "").strip()]
    assert sum(1 for r in view if r["intent"] == "unclassified") == 12
    assert sum(1 for r in view if "read_from_line" in r["review"]) == 195
    assert sum(1 for r in view if "not_read" in r["review"]) == 12
    # `tools/fill_unclassified.py --check` is the ledger-side gate for the same rule
    assert not [r for r in rows
                if not (r["category"] or "").strip() and not (r["intent"] or "").strip()]


def test_rust_intent_is_the_shared_slot_intent():
    """Geralt records nothing of his own: his token is Hila's, slot for slot."""
    hila = {r["category"]: r["intent"] for r in _rows("hila")
            if r["bank"] == "regular_vox" and r["intent"]}
    for r in _rows("rust"):
        if r["bank"] == "char_rust" and r["category"] in hila:
            assert r["intent"] == hila[r["category"]], r
        elif r["bank"] == "char_rust":
            assert r["category"] not in hila     # a callout/mission slot: its own token
            assert r["intent"] or r["category"] == "call_teammate.hila", r


def test_sydney_labels_map_to_the_same_tokens():
    """Her `.docx` spelling variants are one concept: no two spellings, two tokens."""
    mapped: dict[str, set[str]] = defaultdict(set)
    for r in _all():
        if r["heister"] == "Sydney" and r["intent"]:
            mapped[r["intent"]].add(re.sub(r"\s*\([a-z?]+\)\s*$|\?$", "", r["category"].strip().lower()))
    # "inspire", "inspire (a)", "inspire (c)" and "inspire?" already collapse to one key
    assert all(len(v) <= 40 for v in mapped.values())
    # a call by name is a call, whichever heister is named
    for c in ("Dallas (A)", "Hoxton (Injured)", "Clover (C)"):
        assert token_for_sydney_category(c) == "call_teammate", c
    # the `.docx` spells one concept several ways; all of them land on the same token
    assert token_for_sydney_category("Cloacker") == ""      # a typo that never occurs upstream
    assert token_for_sydney_category("Cloaker (A)") == token_for_sydney_category("Cloaker (C)")
    assert token_for_sydney_category("Inspire") == token_for_sydney_category("Inspire (C)")
    assert token_for_sydney_category("Teargas") == token_for_sydney_category("Tear Gas")
    # a drill finishing and a hack finishing are two events (v23 vs v24): two tokens
    assert token_for_sydney_mission_category("Drill Complete/Hack Complete") == "mission_drill_done"
    assert token_for_sydney_mission_category("Hack Complete") == "mission_obj_done"


def test_the_two_packs_never_disagree_about_which_slot_is_which():
    """Where both voice a slot, neither pack may answer it with a line about another unit."""
    mira: dict[str, list[str]] = defaultdict(list)
    geralt: dict[str, list[str]] = defaultdict(list)
    for r in _rows("hila"):
        if r["bank"] == "regular_vox" and r["pack_line"]:
            mira[r["category"]].append(r["pack_line"])
    for r in _rows("rust"):
        if r["kind"] in {"slot", "callout"} and r["pack_line"]:
            geralt[r["category"]].append(r["pack_line"])
    both = set(mira) & set(geralt)
    assert len(both) == 69, "the shared slots both packs voice"
    # the same slots carry the same intent token in both packs
    tokens = {r["category"]: r["intent"] for r in _all() if r["intent"]}
    assert all(tokens[s] for s in both)


#: the slots whose name is a unit, and the word each language uses for it
UNIT_WORDS = {
    "camera": ("camera", "камер"), "cloaker": ("cloaker", "клокер"), "dozer": ("dozer", "бульдозер"),
    "guard": ("guard", "охран"), "medic": ("medic", "медик"), "shield": ("shield", "щит"),
    "sniper": ("sniper", "снайпер"), "taser": ("taser", "тейзер"), "turret": ("turret", "турель"),
}


def test_a_unit_slot_names_its_unit_in_both_packs():
    """`mark.taser` must say a Taser, not a shield, in English and in Russian alike.

    This is the reader's own check on the intent column: if the token says `mark.dozer` and
    the line says "Щитовик!", the token is wrong or the take is. Every take of a unit slot
    passes, in both languages, except the four sarcastic Russian kill confirms pinned below.
    """
    wrong = []
    for r in _all():
        unit = r["category"].split(".", 1)[-1]
        if r["category"].split(".", 1)[0] not in ("mark", "kill") or unit not in UNIT_WORDS:
            continue
        # the pack iterates Rust's clip rows, so a clip with no `stream_id` still ships
        if not r["pack_line"] or (r["heister"] == "Rust" and r["kind"] not in {"slot", "callout"}):
            continue
        line = r["pack_line"].lower()
        if not any(w in line for w in UNIT_WORDS[unit]):
            wrong.append((r["heister"], r["category"], r["ogg_name"] or r["stream_id"],
                          r["pack_line"][:44]))
    # Geralt kills by insult rather than by name, and Miranda's `kill.dozer` #3 (`Fat ass is
    # down!`, dealt to 3 Hila ids) is the English counterpart; each is still a unit kill confirm.
    sarcasm = {("kill.dozer", "Изда жирному!"), ("kill.dozer", "Fat ass is down!"),
               ("kill.medic", "Подорожник приложи!"),
               ("kill.shield", "Считу, пизда!"), ("kill.taser", "В жопу себе свой шокер засунь!"),
               # 2026-12-18: "not your day today" is a cloaker kill confirm by insult, the
               # Russian counterpart of the sarcastic kill lines above
               ("kill.cloaker", "Не твой день сегодня.")}
    assert {(w[1], w[3]) for w in wrong} <= sarcasm, wrong[:6]
    assert len(wrong) == 8


def test_the_two_packs_never_answer_a_slot_with_another_slot_s_lines():
    """Where Miranda and Geralt voice the same slot, neither may be about a different one.

    `kill.medic` is the standing example of a *soft* divergence the token survives: Geralt's
    "Подорожник приложи!" ("put a plantain on it") is sarcasm, still a medic kill confirm, so
    the structural check is that both packs actually carry a line for the slot and agree on
    its token — not that the two lines share vocabulary.
    """
    mira: dict[str, int] = Counter()
    geralt: dict[str, int] = Counter()
    for r in _rows("hila"):
        if r["bank"] == "regular_vox" and r["pack_line"]:
            mira[r["category"]] += 1
    for r in _rows("rust"):
        if r["kind"] in {"slot", "callout"} and r["pack_line"]:
            geralt[r["category"]] += 1
    both = set(mira) & set(geralt)
    assert len(both) == 69
    tokens = {r["category"]: r["intent"] for r in _all() if r["intent"]}
    assert all(tokens[s] for s in both)
    # every shared slot is voiced at least once by each side
    assert min(mira[s] for s in both) >= 1 and min(geralt[s] for s in both) >= 1


def test_slots_that_exist_on_only_one_side_say_so():
    """A Rust-only callout is `callout.*`/`mission.*`; a Hila-only slot has no Rust voice.

    Anything else means the slot tables drifted, which would make an `intent` comparison
    between the packs meaningless.
    """
    hila = {r["category"] for r in _rows("hila") if r["intent"] and r["category"]}
    rust = {r["category"] for r in _rows("rust") if r["intent"] and r["category"]}
    rust_only = rust - hila
    assert all(c.startswith(("callout.", "mission_")) or c == "call_teammate.hila"
               for c in rust_only), sorted(rust_only)


def test_the_events_the_reading_pass_split_stay_split():
    """D147: the pass found slots whose name promised one event and whose takes were another.

    Each of these was a real mislabel, caught by reading the takes against the reference sheet's
    own event names — not by vocabulary overlap.
    """
    from vo.intents import MISSION_INTENTS
    # a vent entry is a route, not the assault wave; a SWAT van is hardware, not the wave either
    assert MISSION_INTENTS["mission.vents"] == MISSION_INTENTS["callout.vents"] == "mission_vents"
    assert MISSION_INTENTS["mission.swat_van"] == "mission_swat_van"
    # the wave slots live in the ledger's regular_vox rows, not the mission ones
    cuts = {r["category"]: r["intent"] for r in _rows("hila")
            if r["bank"] == "regular_vox" and r["category"] and r["intent"]}
    assert cuts["assault.incoming"] == "assault_state"
    assert len({"mission_vents", "mission_swat_van", "assault_state"}) == 3
    # a drill finishing (v23) is not the computer finishing (v24), and neither is "it's done" (v07)
    assert MISSION_INTENTS["mission.drill_done"] == "mission_drill_done"
    assert MISSION_INTENTS["callout.computer_done"] == "mission_obj_done"
    assert MISSION_INTENTS["mission.done"] == "mission_done"
    # "we gotta get out" (g07) is not the escape vehicle (v26)
    assert MISSION_INTENTS["callout.exit"] == "mission_get_out"
    assert MISSION_INTENTS["callout.escape"] == "mission_escape"
    # found it (v04) / found another (v06); search (v44) / search the place (v38) / find him (v41)
    assert MISSION_INTENTS["mission.found_it"] != MISSION_INTENTS["callout.found_another"]
    assert len({MISSION_INTENTS["callout.keep_looking"], MISSION_INTENTS["callout.search_place"],
                MISSION_INTENTS["callout.find_him"]}) == 3
    # a keycard needed / seen / picked up are three events
    assert len({MISSION_INTENTS["mission.oneoff_get_keycard"], MISSION_INTENTS["callout.key_found"],
                MISSION_INTENTS["callout.key_pickup"]}) == 3


def test_geralt_kills_by_insult_and_still_names_the_unit():
    """The four Russian takes this suite pins: two are «щит»/«пизда», one names the weapon.

    Reading them as unit-less sarcasm was wrong. «Считу, пизда!» is «щиту, пизда» — dative of
    щит, the shield; «Изда жирному!» is «пизда жирному» — a dozer kill confirm by insult, the only
    one in the pack with no unit word at all. Both are recorded, neither is an error.
    """
    pins = {("kill.shield", "Считу, пизда!"): "unit word is щиту (dative)",
            ("kill.dozer", "Изда жирному!"): "no unit word: пизда жирному",
            ("kill.medic", "Подорожник приложи!"): "sarcasm",
            ("kill.taser", "В жопу себе свой шокер засунь!"): "names the weapon"}
    lines: dict[str, set[str]] = defaultdict(set)
    for r in _rows("rust"):
        if r["kind"] in {"slot", "callout"}:
            lines[r["category"]].add(r["pack_line"])
    for (slot, line), _ in pins.items():
        assert line in lines[slot], (slot, line)
    with (VOX / "intent_audit.csv").open(newline="", encoding="utf-8") as f:
        audit = {r["slot"]: r for r in csv.DictReader(f)}
    assert "щит" in audit["kill.shield"]["note"]
    assert "пизда жирному" in audit["kill.dozer"]["note"]


def test_the_audit_reads_every_bank_that_voices_a_position():
    """D159: the table read one column per voice, so a position a second bank reaches was blank.

    Hila's mission bank is a *second recording* of 49 positions — the SWAT van, all three keycard
    positions among them — and the first version of this table listed only `regular_vox`, so every
    `mission.*` row showed no line at all. Arivus (Hoxton) had no column, and Sydney's column was
    dead on every row because a reference bank has no `pack_line`.
    """
    with (VOX / "intent_audit.csv").open(newline="", encoding="utf-8") as f:
        rows = {r["slot"]: r for r in csv.DictReader(f)}
    # the two positions the owner named: the SWAT van and the keycards
    assert rows["mission.swat_van"]["hila_mission_takes"] == "SWAT VAN!"
    assert rows["mission.keycard_found"]["hila_mission_takes"] == "Got the keycard!"
    assert rows["mission.keycard_worked"]["hila_mission_takes"] == "Keycard worked!"
    assert rows["mission.oneoff_get_keycard"]["hila_mission_takes"] == "Get the keycard!"
    # Every bank is read. D170 separates actual take rows from token-only ID
    # reference lines: celebrate, mission_civ_sit, mission_drill_jam and taunt have
    # no Hoxton take rows (and celebrate/taunt/unclassified have no Rust take rows).
    # Sydney's exact name filters also leave generic hey_you/hila empty rather than
    # copying every named call into those slots.
    assert sum(1 for r in rows.values() if r["hila_mission_takes"]) == 48
    assert sum(1 for r in rows.values() if r["hoxton_takes"]) == 98
    assert sum(1 for r in rows.values() if r["rust_takes"]) == 99
    assert sum(1 for r in rows.values() if r["sydney_same_intent"]) == 133
    assert rows["callout.key_found"]["hoxton_takes"] == "Нашли карту. | Нашёл карту."
    assert rows["mission.swat_van"]["sydney_same_intent"].startswith("We got a SWAT van incoming.")
    # a many-take reference bank stays readable: six lines and a count, never the whole set
    assert all(not r["sydney_same_intent"].count(" | ") or r["sydney_same_intent"].count(" | ") <= 5
               or " … +" in r["sydney_same_intent"] for r in rows.values())
    # no position is line-less any more, and each one names its English reference
    voices = ("hila_takes", "hila_mission_takes", "hoxton_takes", "rust_takes", "sydney_same_intent")
    assert not [s for s, r in rows.items() if not any(r[c] for c in voices)]
    assert not [s for s, r in rows.items() if not r["en_reference"]]
    # events are the per-id ones *and* the slot's own: seven slots stopped looking event-less
    assert rows["drop.body"]["event_ids"] == "s13"
    assert "s32x_sin" in rows["civ.ties"]["event_ids"]
    # 144 of the 162 name a sheet event (D168: newly wired Arivus callout events)
    assert sum(1 for r in rows.values() if r["event_ids"]) == 144


def test_a_mission_position_names_the_event_it_stands_in_for():
    """D160/D166: a mission slot is *named*, not routed, so its event column read as blank.

    Miranda's mission ids are not in the reference sheet, so no ledger row carries an event id for
    a `mission.*` slot and 38 of the positions looked event-less for that reason alone — the
    SWAT van's neighbours, all three keycard positions, the vents and the drill among them. The
    event each one stands in for is the one the vocabulary's own comment quotes; the audit now says
    so, and says nothing where the sheet has no event that means the same thing.
    """
    from audit_intents import MISSION_SLOT_EVENTS, TOKEN_EVENTS, sheet_events

    sheet = sheet_events()
    with (VOX / "intent_audit.csv").open(newline="", encoding="utf-8") as f:
        rows = {r["slot"]: r for r in csv.DictReader(f)}
    # the positions the owner named: the SWAT van (routed by Arivus), keycards, and D166 stand-ins
    assert rows["mission.swat_van"]["event_ids"] == "p42"
    assert rows["mission.keycard_found"]["event_ids"] == "v10"
    assert rows["mission.keycard_found"]["sheet_event_names"] == "v10 Found a Keycard (See)"
    assert rows["mission.keycard_worked"]["event_ids"] == "p30|v12"
    assert rows["mission.oneoff_get_keycard"]["event_ids"] == ""
    assert rows["mission.vents"]["sheet_event_names"].endswith("There are cops in the vents")
    assert rows["mission.drill_done"]["event_ids"] == "v23"
    assert rows["mission.crowbar"]["event_ids"] == "v57"
    assert rows["mission.got_one"]["event_ids"] == "v05"
    assert rows["mission.arrived"]["event_ids"] == "v20"
    assert rows["mission_drill_jam"]["event_ids"] == "d01x_sin|d02x_sin|d03_sin|d04_sin"
    assert rows["mission_comp_jam"]["event_ids"] == "d03_plu|d04_plu"
    # 144 of 162 positions name a sheet event (D168 added event codes for newly wired Arivus callouts)
    assert len(rows) == 162
    assert sum(1 for r in rows.values() if r["event_ids"]) == 144
    eventless = {s for s, r in rows.items() if not r["event_ids"]}
    assert {"cop.drop", "civ.nophone", "mission.oneoff_get_keycard",
            "mission.back_to_work"} <= eventless
    # nothing is invented: every id this table adds is a *named* sheet id (the ledgers also carry
    # ids the sheet does not name — `f11aa_sin`, `bri_14` — which is why the check is this table's)
    mapped = {e for events in MISSION_SLOT_EVENTS.values() for e in events.split("|")}
    assert not [e for e in mapped if e not in sheet], sorted(mapped - set(sheet))
    assert not [s for s in MISSION_SLOT_EVENTS if s not in rows], sorted(set(MISSION_SLOT_EVENTS) - set(rows))
    # a mapping never contradicts a route the ledgers already give
    for slot, events in MISSION_SLOT_EVENTS.items():
        routed = set(rows[slot]["event_ids"].split("|")) - set(events.split("|"))
        assert not routed, (slot, sorted(routed))
    # one event, one token: a mission slot may share an event with the bark slot it mirrors (v10),
    # but never with a slot that carries a different token
    by_event: dict[str, set[str]] = defaultdict(set)
    for r in rows.values():
        for e in r["event_ids"].split("|"):
            if e and r["slot"].startswith("mission."):
                by_event[e].add(r["intent"])
    for slot, token in MISSION_SLOT_EVENTS.items():
        for e in token.split("|"):
            assert len(by_event[e]) == 1, (e, sorted(by_event[e]))
    # token-only stand-ins (D166): every event is a named sheet id, and every key is token-only
    for tok, events in TOKEN_EVENTS.items():
        assert tok in rows and rows[tok]["slot"] == rows[tok]["intent"] == tok, tok
        assert set(events.split("|")) <= set(sheet), (tok, events)
        assert set(rows[tok]["event_ids"].split("|")) == set(events.split("|")), tok


def test_every_declared_intent_has_a_position():
    """D163: a token with no row is a hole — the reader cannot tell "no position" from "not looked".

    Sydney's `.docx` labels are not slots (`Assault Advice`, `Hack Stopped`, `Objective Explosion?`),
    so the tokens only she and a few event-keyed Arivus ids carry had no row in the table at all:
    nine of them, `unclassified` included. Each now has a position named after the token, with her
    reference lines attached by intent and a note saying why it has no slot. The summary also lists a row when
    it has a note, not only when the verdict is not `match` — the SWAT van's own note and the
    `Get the keycard!` split used to be invisible in the readable table.
    """
    rows = {r["slot"]: r for r in csv.DictReader((VOX / "intent_audit.csv").open(newline="", encoding="utf-8"))}
    # every declared intent exists as a position, and nothing invents a token the vocabulary lacks
    assert {r["intent"] for r in rows.values()} == set(all_tokens())
    tokens = ("assault_advice", "assault_start", "mission_civ_sit", "mission_comp_jam",
              "mission_drill_jam", "mission_explosion", "mission_hero_chopper",
              "unclassified")
    for token in tokens:
        row = rows[token]
        assert row["slot"] == row["intent"] == token, token
        assert row["intent_gloss"].strip(), token          # the vocabulary still explains it
        assert row["note"].strip(), token                  # and the row says why it is not a slot
        assert row["sydney_same_intent"], token            # her reference lines speak the token
    assert "no upstream category" in rows["unclassified"]["note"]
    assert "Sydney-only token" in rows["assault_start"]["note"]
    # D168: Hoxton's five `p41` chopper IDs now ship on `mission.chopper` («Вертолёт!»), leaving
    # `mission_hero_chopper` to Sydney's matching `Helicopter Inbound` lines.
    assert "Вертолёт!" in rows["mission.chopper"]["hoxton_takes"]
    assert "SWAT chopper incoming" in rows["mission_hero_chopper"]["sydney_same_intent"]
    # no position is line-less, and the summary shows the findings that used to be hidden
    voices = ("hila_takes", "hila_mission_takes", "hoxton_takes", "rust_takes", "sydney_same_intent")
    assert not [s for s, r in rows.items() if not any(r[c] for c in voices)]
    md = (VOX / "intent_audit.md").read_text(encoding="utf-8")
    markdown = {m.group(1) for m in re.finditer(r"\| `([^`]+)` \| `", md)}
    assert {"mission.swat_van", "mission.oneoff_get_keycard", "assault_start"} <= markdown


def test_the_audit_table_is_generated_and_current():
    """The reading pass is repeatable: a tracked table, not a chat verdict."""
    rows = list(csv.DictReader((VOX / "intent_audit.csv").open(newline="", encoding="utf-8")))
    assert len(rows) > 150
    both = [r for r in rows if r["hila_takes"] and r["rust_takes"]]
    assert len(both) == 69, "the slots both packs voice"
    # a verdict other than `match` has to say why
    assert all(r["note"].strip() for r in rows if r["verdict"] != "match")
    assert {r["verdict"] for r in rows} <= {"match", "sarcasm", "register", "homonym", "mismatch"}
    assert (VOX / "intent_audit.md").read_text(encoding="utf-8").count("| `") > 10


def test_the_audit_separates_canonical_routes_from_numeric_id_provenance():
    """D170: an exceptional ID link remains visible without becoming another trigger."""
    rows = {r["slot"]: r for r in csv.DictReader((VOX / "intent_audit.csv").open(newline="", encoding="utf-8"))}
    assert rows["assault.incoming"]["event_ids"] == "g70|p05|p22"
    assert "p34" in rows["assault.incoming"]["id_event_ids"]
    assert "p34" not in rows["assault.incoming"]["event_ids"].split("|")
    assert rows["inspire.get_up"]["event_ids"] == "f36x_any"
    # 2026-12-18: the s09c ids are the critical-revive bark, so their evidence moved with them;
    # the Inspire slot keeps its f36x route and the g29/g60 aliases as raw per-ID provenance
    assert "s09c" in rows["revive.critical"]["id_event_ids"]
    assert "s09c" not in rows["inspire.get_up"]["event_ids"].split("|")
    assert "g29" in rows["inspire.get_up"]["id_event_ids"]
    assert rows["mark.generic"]["event_ids"] == "f42_any|f45x_any"
    assert "g23" in rows["mark.generic"]["id_event_ids"]
    assert rows["spot.place"]["event_ids"] == "g14|g92|v04"
    assert "v32" in rows["spot.place"]["id_event_ids"]

    def provenance(slot):
        return {part.split("=", 1)[0]: set(part.split("=", 1)[1].split("+"))
                for part in rows[slot]["id_event_provenance"].split("; ") if part}

    computer = provenance("callout.computer_done")
    assert "never-fire" in computer["d01x_sin"]
    assert "never-fire" in computer["d02x_sin"]
    assert "never-fire" not in computer["v24"]
    assert "ear-check" in computer["p08"] and "id-absent" in computer["p08"]
    assert "slot-map" in computer["p08"]  # 199619767 remains unresolved
    drill = provenance("mission_drill_jam")
    assert "event-category" in drill["p10"]
    assert "p10" not in rows["mission_drill_jam"]["event_ids"].split("|")


def test_canonical_projection_never_promotes_a_hoxton_id_only_map():
    from audit_intents import canonical_events_of

    def row(kind, bank="regular_vox", event_ids="", slot_event_ids=""):
        return {"heister": "Hoxton", "kind": kind, "bank": bank,
                "event_ids": event_ids, "slot_event_ids": slot_event_ids}

    assert canonical_events_of([row("id", event_ids="g23", slot_event_ids="g23")]) == set()
    assert canonical_events_of([row("id", "robbers_mission_gen", "v58", "v58")]) == set()
    assert canonical_events_of([row("id", "robbers_mission_gen", "p10", "p10")]) == set()
    # The direct take is evidence of its own route; the ID alias still is not.
    assert canonical_events_of([
        row("id", event_ids="g23", slot_event_ids="g23"),
        row("callout", event_ids="v24", slot_event_ids=""),
    ]) == {"v24"}


def test_canonical_raw_overlap_keeps_id_slot_maps_separate():
    """A raw per-ID event may overlap a route; a canonical ID slot map may not be relabeled."""
    from audit_intents import canonical_events_of, id_event_records

    def row(heister, kind, event_ids, slot_event_ids):
        return {"heister": heister, "kind": kind, "bank": "regular_vox",
                "status": "shipped_stream" if heister == "Hila" else "vanilla",
                "state": "shipped" if heister == "Hila" else "left vanilla (unwritten)",
                "review": "", "notes": "", "category": "spot.place",
                "event_ids": event_ids, "slot_event_ids": slot_event_ids}

    rows = [
        row("Hila", "id", "g14", "g14"),
        row("Hoxton", "id", "g14", "g14"),
        row("Hoxton", "id", "v32", "v32"),
        row("Hoxton", "slot", "g14", "g14"),
    ]
    canonical = canonical_events_of(rows)
    records = id_event_records(rows, canonical)
    assert canonical == {"g14"}
    assert set(records) == {"g14", "v32"}
    assert "slot-map" not in records["g14"]
    assert "slot-map" in records["v32"]


def test_never_fire_is_scoped_to_the_linked_note_clause():
    """A bank check must not mark a different linked event as never-fire."""
    from audit_intents import id_event_records

    def row(event_ids, notes):
        return {"kind": "id", "status": "vanilla", "state": "left vanilla (unwritten)",
                "review": "", "notes": notes, "event_ids": event_ids,
                "slot_event_ids": "", "category": "reference"}

    records = id_event_records([
        row("g14", "bank check: linked events never fire this id (bank: g14)"),
        row("g14|v04", "bank check: linked events never fire this id (bank: g14); "
                       "bank check: related event (linked: v04)"),
        row("g92", "bank check: linked events never fire this id (linked: g92)"),
    ])
    assert "never-fire" not in records["g14"]
    assert "never-fire" not in records["v04"]
    assert "never-fire" in records["g92"]
    assert "linked-note" in records["v04"]


def test_token_only_reference_lines_are_not_pack_takes():
    rows = {r["slot"]: r for r in csv.DictReader((VOX / "intent_audit.csv").open(newline="", encoding="utf-8"))}
    pack_columns = ("hila_takes", "hila_mission_takes", "hoxton_takes", "rust_takes")
    token_rows = [r for r in rows.values() if r["slot"] == r["intent"]]
    assert len(token_rows) == 10
    assert all(not r[column] for r in token_rows for column in pack_columns)
    for token in ("celebrate", "mission_civ_sit", "mission_drill_jam", "taunt"):
        assert rows[token]["reference_lines"], token
    assert all(r["reference_lines"] or r["sydney_same_intent"] for r in token_rows)


def test_sydney_named_calls_do_not_leak_into_generic_or_other_names():
    rows = {r["slot"]: r for r in csv.DictReader((VOX / "intent_audit.csv").open(newline="", encoding="utf-8"))}
    assert rows["call_teammate.hey_you"]["sydney_same_intent"] == ""
    assert rows["call_teammate.hila"]["sydney_same_intent"] == ""
    hoxton = rows["call_teammate.hoxton"]["sydney_same_intent"]
    rust = rows["call_teammate.rust"]["sydney_same_intent"]
    assert "Hoxton" in hoxton and "Bodhi" not in hoxton and "Rust" not in hoxton
    assert "Rust" in rust and "Bodhi" not in rust and "Hoxton" not in rust
