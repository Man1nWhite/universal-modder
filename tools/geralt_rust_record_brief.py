#!/usr/bin/env python3
"""Write the Geralt-over-Rust **recording brief**: the table of what still has to be recorded.

The pack `Geralt_VO_over_Rust` ships 185 of the 187 Russian takes from the v2 archive:
135 shared-slot takes across 58 `kind=slot` groups (57 of which carry event redirects; the
event-less `cop.drop` takes ship nowhere) plus 52 direct-event takes across 30 groups
(117 unique event redirects, including Geralt's confirmed civilian-escort alias). All six named-special
kill pools are retained. Mapping is provisional;
listening and in-game verification remain open. The remaining shared slots are still visible in the brief.
This script joins the tracked tables and prints, per slot, what is missing and how long
the line should be — the shopping list a recording session works from:

    voice_lines_vox/shared/slots.csv                      slot -> PD2 bark event names
    voice_lines_vox/vo_master/heister_callouts.csv        event name -> what it means
    voice_lines_vox/vo_master/char_rust.csv               Rust's 1,085 char_rust lines
                                                          (Whisper-small transcripts, durations)
    voice_lines_vox/packs/rust_geralt/char_rust_ids.csv   which of those lines is in which slot
    voice_lines_vox/packs/rust_geralt/takes.csv           what already ships, and its length

It reads; it builds nothing into `dist/` and touches no audio. The output is one
document (`voice_lines_vox/GERALT_RECORDING_BRIEF.md`) plus the table itself as
a spreadsheet-openable CSV (`voice_lines_vox/geralt_recording_needs.csv`).

    python tools/geralt_rust_record_brief.py            # write both files
    python tools/geralt_rust_record_brief.py --check    # exit 1 if they are stale

Lengths: PAYDAY 2 stops a bark when its event ends, so a take much longer than
the vanilla lines it replaces is heard chopped. The "vanilla length" columns are
the 10th-90th percentile of the durations of the `char_rust` lines mapped to
that slot (Whisper/mp3 durations from `vo_master/char_rust.csv`), not a promise
that the game plays exactly those files.

The counts are **IDs, not recordings**: one new take fills every ID in its slot
on the BeardLib route, because the pack redirects the event, not the file.
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
SLOTS_CSV = VOX / "shared" / "slots.csv"
EVENTS_CSV = VOX / "vo_master" / "heister_callouts.csv"
RUST_LINES_CSV = VOX / "vo_master" / "char_rust.csv"
IDS_CSV = VOX / "packs" / "rust_geralt" / "char_rust_ids.csv"
TAKES_CSV = VOX / "packs" / "rust_geralt" / "takes.csv"
OUT_MD = VOX / "GERALT_RECORDING_BRIEF.md"
OUT_CSV = VOX / "geralt_recording_needs.csv"

CSV_FIELDS = [
    "priority", "status", "slot", "slot_uses", "rust_line_ids", "bark_events",
    "event_means", "candidates", "record_min", "record_recommended",
    "vanilla_distinct_lines", "alternatives_wanted", "alternate_lines",
    "vanilla_len_lo_s", "vanilla_len_hi_s", "vanilla_len_max_s",
    "already_recorded", "shipped_seconds", "cut_line", "suggested_geralt_line", "why",
    "retired",
]

#: The 18 teammate names Rust can call in vanilla. The v2 pack has one generic
#: direct-event take for `whistling_attention|f41_any`; it is not counted as proof that
#: the shared slot's 159 Rust IDs are covered by name. Keep the per-heister takes and
#: routing requirement open until that relationship is verified. Rust does not call himself.
NAMES = ["Bodhi", "Bonnie", "Chains", "Clover", "Dallas", "Dragan", "Houston",
         "Jacket", "Jimmy", "Jiro", "Sokol", "Sydney", "Tony", "Wick", "Wolf",
         "Ethan", "Sangres", "Duke"]

#: Geralt register per slot. The only hand-written column: how to say the line, not
#: a word-for-word translation of the vanilla one.
SUGGESTED = {
    # the vanilla `char_rust` line for the slot (one example) -> what Geralt would say
    "assault.ready": "“Get ready — here they come!” / “Let them come.” — an order to the crew, not a boast; Rust goes loud here",
    "curse.shit": "“Damn it.” — one burst, no follow-up; the vanilla lines are 1.0 s",
    "pager.clear": "“Nothing to report. All clear.” — a calm phone answer, not a shout",
    "inspire.get_up": "“Get up!” / “On your feet!” — shouted over gunfire",
    "hurt.hit": "“I'm hit!” / “That one hurt.”",
    "mark.turret": "“Turret!” — the vanilla lines all shout the word",
    "pager.cover": "“False alarm. All clear.” — the pager cover story, also calm",
    "move.go": "“Move out!” / “Let’s go!” — a shout, not a sentence",
    "nade.generic": "“Blinded!” / “My eyes!” — flashbang reaction",
    "downed.need_help": "“Help me!” / “I'm down!”",
    "revive.critical": "“Ещё раз упадёшь — и всё, конец.” — the slot warns the revived heister they cannot go down again (vanilla: “You can't go down again.” / “Next time you're finished.”), not a generic pickup line",
    "hurt.medic": "“I need a medic bag!”",
    "inspire.move": "“Move it!”",
    "cuffed.pick": "“Get me out of these cuffs!”",
    "move.this_way": "“This way.” / “With me!”",
    "move.generic": "“Straight ahead!” — the v2 “Следуй за мной!” take belongs to the hostage-escort `move.this_way` slot, not this vanilla g12/g19 direction event.",
    "move.up": "“Up.” / “Climb.” / “Get up there.”",
    "tech.generic": "“It's stuck.” / “Something's wrong.”",
    "civ.talk": "“Talk. Now.” — interrogation, not a question",
    "cop.cuffs": "“Cuffs. Now.”",
    "tech.fix": "“Fix it!” / “Someone fix this!”",
    "caution.watch": "“Careful.”",
    "cop.drop": "“Drop it.”",
    "cop.hands": "“Hands up!”",
    "cop.kneel": "“On your knees.”",
    "drop.medic": "“Medic bag here.”",
    "mark.camera": "“Camera.”",
    "mark.guard": "“Guard.”",
    "tech.drilling": "“Drilling.” / “Drill's up.”",
    "caution.wait": "“Wait.” / “Hold on.”",
    "curse.slow": "“Come on, hurry up.” — impatience, not an order",
    "drop.fak": "“First aid here.”",
    "spot.place": "“This is it.” / “Here it is.”",
    "civ.ties": "“Tie them up.”",
    "spot.generic": "“What’s that?” / “The hell was that?” — a reaction, not a spot; Rust's own lines here are “That's it.” / “Look who's here.”",
    "drop.body": "“Body bag here.”",
    "mark.generic": "“Cameras — stay off them.” / “Watch out!” — Rust's lines are all about cameras and the two event codes are generic Look Out!/Watch out!",
    "move.follow": "“Follow me.” — the vanilla lines are exactly this, 0.9 s",
    "move.in": "“Get in.” / “Inside.”",
    "move.left": "“Left.”",
    "tech.comp": "“Computer's jammed!” / “The computer's down.” — Rust states the fault",
    "move.right": "“Right.”",
    "downed.want_fight": "“Do what you have to.” — bitter, not a plea",
    "inspire.run": "“Run!”",
    "loot.secured": "“Secured!”",
    "move.hold": "“Hold.” / “Hold this position.”",
    "move.on_me": "“On me!” / “Right here!” — the only Rust line is “Right here!”, so both readings work",
    "call_teammate.hey_you": ("One name per take, the name alone: Bodhi, Bonnie, Chains, Clover, Dallas, "
                              "Dragan, Houston, Jacket, Jimmy, Jiro, Sokol, Sydney, Tony, Wick, Wolf, "
                              "Ethan, Sangres, Duke."),
    # slots with no `char_rust` line: BeardLib-only additions
    "ack.copy": "“Copy that.”",
    "civ.nophone": "“No calls.” — already shipped",
    "kill.medic": "“Medic down!”",
    "mark.captain": "“Captain!” — a heist guest, not a Rust line",
    "mark.medic": "“Medic!”",
    "move.coming": "“On my way.”",
    "move.down": "“Down.” / “Jump down.”",
    "move.over_there": "“There.” / “Over there.”",
    "move.wrong_way": "“Wrong way.”",
}

#: Which unrecorded slots come first. Tier 1 = the everyday combat barks.
TIER_1 = {
    "ack.copy", "assault.ready", "caution.wait", "caution.watch", "call_teammate.hey_you",
    "inspire.get_up", "inspire.move", "inspire.run", "loot.secured", "move.down",
    "move.follow", "move.go", "move.hold", "move.in", "move.left", "move.on_me",
    "move.over_there", "move.right", "move.this_way", "move.up", "move.wrong_way",
    "spot.generic", "spot.place", "move.coming",
}
#: Tier 2 = persuasion, medicine, specials: one take each, said clearly.
TIER_2 = {
    "civ.talk", "civ.ties", "cop.cuffs", "cop.drop", "cop.hands", "cop.kneel",
    "cuffed.pick", "downed.need_help", "downed.want_fight", "drop.body", "drop.fak",
    "drop.medic", "hurt.hit", "hurt.medic", "kill.medic", "mark.camera", "mark.captain",
    "mark.generic", "mark.guard", "mark.medic", "mark.turret", "nade.generic",
    "pager.clear", "pager.cover", "tech.comp", "tech.drilling", "tech.fix", "tech.generic",
    "curse.slow",
}

#: Recommended pools larger than one take: a repeated bark should not repeat one clip.
#: The depth for an *unfilled* slot is set by how many distinct lines vanilla Rust has
#: (`assault.ready` has 73; `loot.secured` has 2). These bands recommend variety for
#: future recordings; they do not describe the active v2 pack, which already supplies
#: multiple pools and all six named-special kill pools.
TAKE_DEPTH_BANDS = ((2, 1), (6, 2), (15, 3), (None, 4))   # (max distinct vanilla lines, takes)
#: Slot-specific overrides, keyed by slot: a pool that wants more depth than its count says.
EXTRA_TAKES = {"move.follow": 2}

#: A shipped take more than this multiple of the slot's 90th-percentile vanilla
#: length is flagged for a re-trim or re-record (heard chopped in game).
OVERLONG = 1.30

#: The extra takes when a slot wants more than one (`TAKE_DEPTH_BANDS` decides how many, by
#: how many distinct lines vanilla Rust has there). `SUGGESTED` stays the *first* take and the
#: reason; these are the alternates, and each one has to be a different line, not the same
#: words again — the point of a pool is that a repeated trigger does not repeat a clip. The
#: number is capped by the band: a 2-take slot uses rows 1-2, a 4-take slot all four.
ALTERNATES: dict[str, list[str]] = {
    "call_teammate.hoxton": ["“Hoxton!”", "“Hey, Hoxton!”"],
    "inspire.faster": ["“Faster!”", "“Hurry up!”"],
    "kill.cloaker": ["“Cloaker’s dead.”", "“Got the Cloaker.”", "“Piece of shit.”"],
    "loot.secured": ["“We got it.”"],
    # --- 4-take slots ---
    "assault.ready": ["“Let them come.”", "“Here they come — get ready!”", "“Move, they’re on us!”"],
    "move.generic": ["“Go straight.”", "“Straight on.”", "“This is the way.”"],
    "caution.watch": ["“Watch out.”", "“Careful — now.”"],
    "curse.shit": ["“Shit!”", "“This is not good.”", "“Bollocks.”"],
    "inspire.get_up": ["“On your feet!”", "“Up — now!”", "“Come on, get up!”"],
    "hurt.hit": ["“I’m hit!”", "“They got me!”", "“That one hurt.”"],
    "pager.clear": ["“Nothing to report.”", "“All clear here.”", "“Quiet, for now.”"],
    # --- 3-take slots ---
    "caution.wait": ["“Hold on.”"],
    "inspire.move": ["“Come on, move!”", "“Keep moving!”"],
    "move.go": ["“Go!”", "“Let’s go!”"],
    "move.this_way": ["“This way!”", "“Follow me!”"],
    "move.up": ["“Climb.”", "“Get up there.”"],
    "civ.talk": ["“Answer me.”", "“Start talking.”"],
    "cop.cuffs": ["“Cuffs — now.”", "“Put them on.”"],
    "cop.drop": ["“Drop it!”", "“Put it down.”"],
    "cop.hands": ["“Hands where I can see them!”", "“Hands up, now!”"],
    "cop.kneel": ["“Kneel.”", "“Get on your knees.”"],
    "cuffed.pick": ["“Someone get me out of these!”", "“I’m cuffed — a hand?”"],
    "downed.need_help": ["“I’m down!”", "“Help me up!”"],
    "drop.medic": ["“Medic bag down.”", "“Medic bag — here!”"],
    "hurt.medic": ["“Medic!”", "“Need a medic bag!”"],
    "mark.camera": ["“Camera, there.”", "“Watch the camera.”"],
    "mark.guard": ["“Guard!”", "“There’s a guard.”"],
    "mark.turret": ["“Got a turret!”", "“Turret, watch it!”"],
    "nade.generic": ["“My eyes!”", "“Can’t see a thing!”"],
    "pager.cover": ["“All clear.”", "“Just a false alarm.”"],
    "tech.drilling": ["“Drills up.”", "“We’re drilling.”"],
    "tech.fix": ["“Someone fix this!”", "“Get it working!”"],
    "tech.generic": ["“Something’s wrong.”", "“It won’t budge.”"],
    # --- 2-take slots ---
    "move.follow": ["“With me.”"],
    "move.in": ["“Inside.”"],
    "move.left": ["“To the left!”"],
    "move.right": ["“To the right!”"],
    "spot.generic": ["“The hell was that?”"],
    "spot.place": ["“Here it is.”"],
    "civ.ties": ["“Tie them up!”"],
    "curse.slow": ["“How long is this going to take?”"],
    "drop.body": ["“Body bag — here.”"],
    "drop.fak": ["“First aid — here.”"],
    "mark.generic": ["“Stay off the cameras.”"],
    "tech.comp": ["“The computer’s down.”"],
    "civ.down": ["“On the floor — now!”", "“Get down on the floor!”"],
}



def take_depth(distinct_lines: int) -> int:
    """Takes a slot wants, from how many different lines vanilla Rust has for it."""
    for limit, takes in TAKE_DEPTH_BANDS:
        if limit is None or distinct_lines <= limit:
            return takes
    return 1


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pctl(values: list[float], p: float) -> float:
    values = sorted(values)
    if not values:
        return 0.0
    return values[min(len(values) - 1, int(len(values) * p))]


def collect() -> dict:
    slots = {r["slot"]: r for r in read_csv(SLOTS_CSV)}
    meanings = {r["event"]: r["meaning"] for r in read_csv(EVENTS_CSV) if r["event"]}
    takes: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in read_csv(TAKES_CSV):
        takes[r["slot"]].append(r)
    ids = Counter(r["slot"] for r in read_csv(IDS_CSV))
    # the variety the replacement has to match: one slot can hold 73 different lines
    distinct: dict[str, set[str]] = defaultdict(set)
    for r in read_csv(RUST_LINES_CSV):
        if r["whisper_transcript"].strip():
            distinct[r["slot"]].add(r["whisper_transcript"].strip().lower())
    spans: dict[str, list[float]] = defaultdict(list)
    for r in read_csv(RUST_LINES_CSV):
        try:
            spans[r["slot"]].append(float(r["duration_s"]))
        except (TypeError, ValueError):
            spans[r["slot"]].append(0.0)

    rows = []
    for slot, meta in slots.items():
        events = [e for e in meta["event_ids"].split("|") if e]
        shipped = takes.get(slot, [])
        route_alias_from = ""
        route_alias_events: list[str] = []
        if not events:
            if not shipped:
                continue
            # Recorded, but no event maps here after the 2026-12-10 phrase matrix:
            # the pack ships no redirect for these takes (they keep their takes.csv
            # rows so every v2 source file stays referenced).
            span = [d for d in spans.get(slot, []) if d > 0]
            rows.append({
                "slot": slot, "status": "done", "priority": "—",
                "slot_uses": int(meta["uses"]), "rust_line_ids": ids.get(slot, 0),
                "bark_events": 0, "event_names": [], "event_means": "",
                "candidates": meta["hila_category"],
                "record_min": 0, "record_recommended": 0,
                "vanilla_len_lo_s": f"{pctl(span, 0.10):.2f}" if span else "",
                "vanilla_len_hi_s": f"{pctl(span, 0.90):.2f}" if span else "",
                "vanilla_len_max_s": f"{max(span):.2f}" if span else "",
                "cut_line": meta["cut_line"], "suggested": "",
                "distinct": distinct.get(slot, set()), "shipped": shipped,
                "overlong": [], "span": span,
                "route_alias_from": "", "route_alias_events": [],
                "retired": True,
            })
            continue
        # `call_teammate.hey_you` has a generic direct-event row for
        # `whistling_attention|f41_any`, but that is not verified as a substitute for the
        # shared slot's per-heister name calls. Keep it visible as a direct callout below;
        # it does not satisfy this shared-slot row. Other direct rows (notably the named
        # Hoxton call) remain attached to their mapped slot as currently documented.
        if slot == "call_teammate.hey_you":
            shipped = [t for t in shipped if t["kind"] == "slot"]
        span = [d for d in spans.get(slot, []) if d > 0]

        overlong = [t for t in shipped
                    if span and float(t["duration_s"]) > OVERLONG * pctl(span, 0.90)]
        if shipped:
            status = "overlong" if overlong else "done"
        elif ids.get(slot):
            status = "missing"
        elif slot == "call_teammate.rust":
            status = "skip"
        else:
            status = "addition"

        if status in {"done", "skip"}:
            minimum = recommended = 0
        elif status == "overlong":
            minimum = recommended = len(overlong)
        elif slot == "call_teammate.hey_you":
            minimum = recommended = len(NAMES)
        else:
            minimum = 1
            recommended = EXTRA_TAKES.get(slot) or take_depth(len(distinct.get(slot, ())))

        if status in {"done", "skip", "overlong"}:
            priority = "—"
        elif slot in TIER_2:
            priority = "2"
        else:
            priority = "1"

        rows.append({
            "slot": slot,
            "status": status,
            "priority": priority,
            "slot_uses": int(meta["uses"]),
            "rust_line_ids": ids.get(slot, 0),
            "bark_events": len(events),
            "event_names": events,
            "event_means": "; ".join(f"{e} = {meanings.get(e, '?')}" for e in events),
            "candidates": meta["hila_category"],
            "record_min": minimum,
            "record_recommended": recommended,
            "vanilla_len_lo_s": f"{pctl(span, 0.10):.2f}" if span else "",
            "vanilla_len_hi_s": f"{pctl(span, 0.90):.2f}" if span else "",
            "vanilla_len_max_s": f"{max(span):.2f}" if span else "",
            "cut_line": meta["cut_line"],
            "suggested": "" if route_alias_from else SUGGESTED.get(slot, ""),
            "distinct": distinct.get(slot, set()),
            "shipped": shipped,
            "overlong": overlong,
            "span": span,
            "route_alias_from": route_alias_from,
            "route_alias_events": route_alias_events,
        })

    # A take with no `slots.csv` row (the Hila call) is still a shipped callout.
    for slot, shipped in takes.items():
        if slot in slots:
            continue
        events = sorted({e for t in shipped for e in t["event_ids"].split("|") if e})
        rows.append({
            "slot": slot, "status": "done", "priority": "—", "slot_uses": len(shipped),
            "distinct": set(),
            "rust_line_ids": ids.get(slot, 0), "bark_events": len(events),
            "event_names": events,
            "event_means": "; ".join(f"{e} = {meanings.get(e, '?')}" for e in events),
            "candidates": "teammate callout", "record_min": 0, "record_recommended": 0,
            "vanilla_len_lo_s": "", "vanilla_len_hi_s": "", "vanilla_len_max_s": "",
            "cut_line": shipped[0]["cut_line"], "suggested": "", "shipped": shipped,
            "overlong": [], "span": [],
        })
    return {"rows": rows, "slots": slots, "meanings": meanings, "takes": takes}


def table_rows(data: dict) -> list[dict]:
    order = {"missing": 0, "addition": 1, "overlong": 2, "done": 3, "skip": 4}
    rows = []
    for row in data["rows"]:
        rows.append({
            "priority": row["priority"] if row["status"] in {"missing", "addition"} else "—",
            "status": row["status"],
            "slot": row["slot"],
            "slot_uses": str(row["slot_uses"]),
            "rust_line_ids": str(row["rust_line_ids"]),
            "bark_events": str(row["bark_events"]),
            "event_means": row["event_means"],
            "candidates": row["candidates"],
            "record_min": str(row["record_min"]),
            "record_recommended": str(row["record_recommended"]),
            "vanilla_distinct_lines": str(len(row["distinct"])),
            "alternatives_wanted": str(row["record_recommended"]),
            "alternate_lines": ("" if row.get("route_alias_from") else
                                " | ".join(ALTERNATES.get(row["slot"], []))),
            "vanilla_len_lo_s": row["vanilla_len_lo_s"],
            "vanilla_len_hi_s": row["vanilla_len_hi_s"],
            "vanilla_len_max_s": row["vanilla_len_max_s"],
            "already_recorded": "true" if row["status"] in {"done", "overlong"} else "false",
            "shipped_seconds": ", ".join(t["duration_s"] for t in row["shipped"]),
            "cut_line": row["cut_line"],
            "suggested_geralt_line": row["suggested"],
            "why": why(row),
            "retired": "true" if row.get("retired") else "",
            "_overlong": [t["duration_s"] for t in row["overlong"]],
        })
    rows.sort(key=lambda r: (order[r["status"]], {"1": 0, "2": 1}.get(r["priority"], 9),
                             r["slot"]))
    return rows


def why(row: dict) -> str:
    status = row["status"]
    if row.get("retired"):
        return ("recorded, but slots.csv maps no event to this slot after the 2026-12-10 "
                "phrase matrix; the pack ships no redirect for it (the takes keep their "
                "takes.csv rows so every v2 source file stays referenced)")
    if status == "missing":
        return (f"{row['rust_line_ids']} Rust line(s) in {row['bark_events']} event(s); "
                f"shipped {len(row['shipped'])} take(s) — none")
    if status == "addition":
        return ("no Rust line in char_rust, but the event fires on Rust: "
                "BeardLib-only addition, nothing to replace")
    if status == "skip":
        return "the player is Rust, and the game blanks a heister's call to himself"
    if status == "overlong":
        lo = row["vanilla_len_lo_s"] or "?"
        hi = row["vanilla_len_hi_s"] or "?"
        return (f"shipped, but {', '.join(t['duration_s'] for t in row['shipped'])} s against a "
                f"{lo}-{hi} s slot: re-trim or re-record for length")
    return "shipped"


def write_csv(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def render_markdown(rows: list[dict], data: dict) -> str:
    takes = data["takes"]
    todo = [r for r in rows if r["status"] in {"missing", "addition"}]
    redo = [r for r in rows if r["status"] == "overlong"]
    counts = Counter(r["status"] for r in rows)
    total = sum(int(r["record_min"]) for r in todo)
    wanted = sum(int(r["record_recommended"]) for r in todo)
    redo_count = sum(int(r["record_min"]) for r in redo)
    routed = {e for m in data["slots"].values() for e in m["event_ids"].split("|") if e}
    routed.update(e for group in takes.values() for row in group
                  for e in row["event_ids"].split("|") if e)
    unrouted = len([e for e in data["meanings"] if e not in routed])
    dedicated = len(data["slots"])
    from_slots = sum(len([e for e in m["event_ids"].split("|") if e]) for m in data["slots"].values())
    out: list[str] = []
    add = out.append

    add("# Geralt over Rust — what still needs recording\n")
    add("> Generated by `python tools/geralt_rust_record_brief.py`; do not hand-edit. "
        "The same rows, spreadsheet-ready: [`geralt_recording_needs.csv`](geralt_recording_needs.csv).\n")
    shared_covered = {r["slot"] for r in data["rows"]
                      if r["slot"] in data["slots"] and r["status"] in {"done", "overlong"}
                      and not r.get("retired")}
    callout_groups = {slot for slot, group in takes.items()
                      if group and group[0].get("kind") == "callout"}
    add(f"**Short answer:** Rust has `{dedicated}` shared slots in `shared/slots.csv` "
        f"(`{from_slots}` name-checked bark event codes); `{len(shared_covered)}` of those slots "
        f"have an active Geralt route. The v2 pack also carries "
        f"`{len(callout_groups)}` direct-event groups ({sum(1 for s in callout_groups if s.startswith('mission.'))} "
        f"event-level mission callouts; these do not replace numeric `robbers_mission_gen` IDs). "
        f"**`{len(todo)}` shared slots lack verified shared-slot coverage — `{total}` takes at minimum, "
        f"`{wanted}` recommended** (plus `{redo_count}` re-dos of shipped takes that are too long). "
        f"Of those `{len(todo)}`, `{counts['missing']}` have Rust lines mapped (recording them removes "
        f"that vanilla) and `{counts['addition']}` have no `char_rust` line at all, so they are "
        f"BeardLib-only additions (`<redirect prefix=\"rb16\"/>` reaches the event anyway) rather "
        f"than replacements. `call_teammate.rust` is deliberately left alone.\n")
    add("**IDs are not recordings.** A slot lists the `char_rust` voice-line IDs it answers "
        "(`char_rust_ids.csv`); one take fills every ID in its slot because the pack redirects the "
        "*event* per heister, not the file. For an unfilled slot, `Pool` / `Alternatives` recommends "
        "takes by how many **distinct** lines vanilla Rust has there (2 or fewer -> 1 take, 3–6 -> 2 takes, "
        "7–15 -> 3 takes, 16+ -> 4 takes). The active v2 table has 57 shared-slot groups with event "
        "redirects and 30 direct-event groups; this brief asks only for missing shared-slot coverage and "
        "length re-dos, not extra takes where the source already provides one. `call_teammate.hey_you` is deliberately "
        "unresolved: v2 has one generic direct-event take for `whistling_attention|f41_any`, while "
        "the shared slot maps 159 Rust IDs and the brief retains 18 name takes. Do not treat those "
        "routes as interchangeable until the event/name mapping is verified.\n")
    add("**Length is what keeps a take whole.** PAYDAY 2 stops a bark when its event ends, so "
        "record near the vanilla lengths in the table: the 10th–90th percentile of Rust's lines "
        "already mapped to that slot. Current v2 takes beyond the 1.30× length threshold are listed "
        "below; only those flagged takes are proposed for re-trim or re-record, while in-range pool "
        "members stay.\n")
    add("**How a delivery is wired:** put the takes in a numbered archive under `references/voice/`, "
        "add rows to `voice_lines_vox/packs/rust_geralt/takes.csv` (trim windows, Whisper columns, "
        "routing columns), then `make -sC tools/pd2-las voices_geralt` and "
        "`python tools/build_vo_master.py`; this table shrinks as rows gain takes. "
        "`make -sC tools/pd2-las green` must pass before the zips are committed.\n")

    add(f"## Tier 1 — record first: the everyday combat barks ({len([r for r in todo if r['priority'] == '1'])} slots)\n")
    add("| # | Slot | Rust IDs | Events | Pool | Record (vanilla lengths) | Suggested Geralt line |")
    add("|---|---|---:|---:|---:|---|---|")
    for i, r in enumerate([r for r in todo if r["priority"] == "1"], 1):
        lengths = (f"{r['vanilla_len_lo_s']}–{r['vanilla_len_hi_s']} s"
                   if r["vanilla_len_lo_s"] else "— (no Rust line)")
        add(f"| {i} | `{r['slot']}` | {r['rust_line_ids']} | {r['bark_events']} | "
            f"{r['record_recommended']} | {lengths} | {r['suggested_geralt_line']} |")
    add("")
    add("`call_teammate.hey_you` remains an open mapping question: the v2 table has a generic "
        "direct-event take for `whistling_attention|f41_any`, but it is not counted here as a "
        "substitute for the shared slot's 159 Rust IDs or its 18 per-heister name takes (" +
        ", ".join(NAMES) + "). Verify which events and heisters that direct row actually serves "
        "before changing the requirement; per-name calls also need routing to the right clip. "
        "The `move.*` set is one movement batch — record it together so the energy matches; "
        "`inspire.*` is the only set shouted *while other audio plays*, so give it the most headroom "
        "and the shortest words.\n")

    add(f"## Tier 2 — persuasion, medicine, specials ({len([r for r in todo if r['priority'] == '2'])} slots)\n")
    add("| # | Slot | Rust IDs | Events | Pool | Record (vanilla lengths) | Suggested Geralt line |")
    add("|---|---|---:|---:|---:|---|---|")
    for i, r in enumerate([r for r in todo if r["priority"] == "2"], 1):
        lengths = (f"{r['vanilla_len_lo_s']}–{r['vanilla_len_hi_s']} s"
                   if r["vanilla_len_lo_s"] else "— (no Rust line)")
        add(f"| {i} | `{r['slot']}` | {r['rust_line_ids']} | {r['bark_events']} | "
            f"{r['record_recommended']} | {lengths} | {r['suggested_geralt_line']} |")
    add("")
    add("`pager.clear` and `pager.cover` are the two long, calm lines (2–9 s): they are phone "
        "answers to a pager, not barks, so do not shout them. `downed.need_help` (23 event codes) "
        "and `cuffed.pick` (22) each pay off a single take many times over — but only if Rust has "
        "a mapped line in them, which he does (12 and 11 IDs). `mark.captain`, `mark.medic` and "
        "`kill.medic` have no Rust line in `char_rust`, so they are additions, not replacements.\n")

    add("## Shipped takes worth re-recording for length\n")
    add("| Slot | Shipped | Vanilla 10th–90th | Why |")
    add("|---|---|---|---|")
    for r in rows:
        if r["status"] != "overlong":
            continue
        add(f"| `{r['slot']}` | {r['shipped_seconds']} s | {r['vanilla_len_lo_s']}–{r['vanilla_len_hi_s']} s | "
            f"longer than the event it answers: chopped in game, re-trim or re-record |")
    add("")
    for r in redo:
        flagged = ", ".join(r["_overlong"])
        kept = len(r["_overlong"])
        shipped = r["shipped_seconds"].split(", ")
        if kept == len(shipped):
            add(f"- `{r['slot']}`: its only take is {flagged} s against a "
                f"{r['vanilla_len_lo_s']}–{r['vanilla_len_hi_s']} s slot, so it needs replacing.")
        else:
            add(f"- `{r['slot']}`: {kept} of {len(shipped)} takes are too long ({flagged} s against "
                f"a {r['vanilla_len_lo_s']}–{r['vanilla_len_hi_s']} s slot); the other "
                f"{len(shipped) - kept} stay, so only the flagged takes need replacing.")
    add("")

    add("## Already covered — do not record unless replacing a take\n")
    add("| Slot | Takes | Seconds | Event IDs |")
    add("|---|---:|---|---|")
    for r in rows:
        if r["status"] not in {"done"}:
            continue
        events = "|".join(sorted({e for t in takes.get(r["slot"], []) for e in t["event_ids"].split("|") if e}))
        add(f"| `{r['slot']}` | {len(takes.get(r['slot'], []))} | {r['shipped_seconds']} | {events} |")
    add("")

    add("## The callouts\n")
    add("`call_teammate.hila` → `f21ab_sin` (\"Hila.\") and `call_teammate.hoxton` → `f21d_sin` "
        "(\"Hoxton.\") are active direct-event takes. The v2 table also carries a generic "
        "`call_teammate.hey_you` take (\"Hey, you!\") for `whistling_attention|f41_any`; it does "
        "not record the 18 teammate names separately. That direct row is not counted as filling the "
        "shared `call_teammate.hey_you` slot: the shared map has 159 Rust IDs, and whether this "
        "generic callout serves those name events is unverified. A name-by-name split would need "
        "routing to the right clip, not just extra takes. The game blanks a call a heister makes "
        "to himself, which is why `call_teammate.rust` is skipped.\n")

    add("## Events the pack does not route yet\n")
    add(f"The community heister sheet names `{unrouted}` events that the active `shared/slots.csv` "
        "and direct callout rows do not route. A take alone does not reach one: it needs a slot or "
        "direct `takes.csv` row with the appropriate event ID first. These are not counted in the "
        "shared-slot totals above.\n")

    add("## Caveats\n")
    add("- The slot→event mapping (`shared/slots.csv`) is shared with the Hila pack and has not "
        "been independently validated for Rust (D71/D76). The BeardLib mechanism is verified in "
        "LuaJIT against BeardLib 5.2.0; the mapping is the open question, so treat `Event means` "
        "as intent, not proof.\n")
    add("- Some event labels are narrower than the code. `f41_any` is documented as a Sokol-only "
        "wake-up line yet is listed under `call_teammate.hey_you`; `move.hold`'s `g16` reads \"Keep "
        "Defending\" in the sheet; `f48x_any` is \"Stop, Halt, Wait\". Record the intent the slot "
        "names, not the sheet's wording.\n")
    add("- Whisper transcripts of Rust are machine drafts, not ear-verified lines. `char_rust` holds "
        "1,085 IDs across 75/85 slots; `Rust IDs` counts what was mapped to the slot.\n")
    add("- `f21ab_sin` (the Hila call) is also listed under `move.follow` in `shared/slots.csv`, "
        "but the shipped callout take already claims it; a new `move.follow` does not change that.\n")
    add("- `move.down`, `move.coming`, `move.over_there`, `move.wrong_way` and `ack.copy` are Hila's "
        "D138 sub-slots: Rust has no `char_rust` line mapped to them, so they are additions.\n")
    add("- Format for every new take: mono 44.1 kHz OGG, peak −1.0 dBFS, 5 ms fades; the trim "
        "windows and the −9/+12 dB gain bounds live in `tools/vo/beardlib.py`.\n")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the tracked files are stale")
    args = parser.parse_args(argv)
    data = collect()
    rows = table_rows(data)
    md = render_markdown(rows, data).encode("utf-8")
    table = write_csv(rows)
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, want in ((OUT_MD, md), (OUT_CSV, table))
                 if not p.is_file() or p.read_bytes() != want]
        if stale:
            print("stale: " + ", ".join(stale))
            return 1
        return 0
    OUT_MD.write_bytes(md)
    OUT_CSV.write_bytes(table)
    todo = [r for r in rows if r["status"] in {"missing", "addition"}]
    print(f"{len(rows)} slots: {len(todo)} without a take, "
          f"{sum(int(r['record_min']) for r in todo)} new recordings minimum")
    print(f"wrote {OUT_MD.relative_to(ROOT)} and {OUT_CSV.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
