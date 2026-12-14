"""Takes that were filed under the wrong slot, and the slot they belong to.

A Miranda/Geralt take row is keyed by the slot it answers. When the recording is for a *different*
bark than the row claims, the row is wrong even though its audio and transcript are fine — the fix
is a move, not a re-record.

Every entry was decided against two pieces of ground truth, in this order:

1. **The English event the destination slot answers**, from
   `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv` (through the ledger's
   `event_ids`). `spot.place` is g14 "This is the place" / g92 "Found it (Gage Package)" / v04
   "Found it, It's here", so Geralt's «Нашел!» *does* belong there; `civ.down` is f03a "Stay Down!",
   so Miranda's "On the floor!" *does* belong there.
2. **The pool the take sits in.** A line is wrong when it is the odd one out of its own pool:
   Geralt's `loot.secured` holds four "secured / that's all" lines (p27 "Loot Bag Secured", p28
   "That's all the loot bags") and three orders to grab it, «Хватай это всё!» / «Хватай это дерьмо!»
   / «Вынесем это дерьмо!», which answer v51 "Let's get this loot moving" — `callout.loot_move`.

The archive filename is *not* authority. It records what a take was recorded *for*, and several
takes were recorded under a working name that no longer matches where they were filed — Geralt's
`move.this_way` take is named `move.generic.mp3` but says «Следуй за мной!» ("follow me"), which is
exactly f21a. Judging by filename would move correct takes.

A **misnamed slot** is a different finding with a different fix: the ids and the takes both describe
the right event, but the slot's `cut_line`, `token` and name were taken from a neighbouring bark.
`RENAMES` re-keys the slot in every table at once, so nothing is left behind and no id goes silent.

Some rows are duplicates of another slot's recording (`downed.want_fight` and `downed.need_help`
both ship `Mira-downed.need_help.mp3`). Those are *not* moves: the slot carries its own ids, and
The pack deals those ids across the pool, so dropping the duplicate leaves ids
with no take and the builder ships them silent. They are recorded in `intent_audit.csv` instead.
"""
from __future__ import annotations

#: takes table -> slot -> (intent token, English cut_line, event ids) for a destination slot that is
#: *not* a shared slot. Used for BeardLib callout groups, which have no shared-slot ledger row.
PACK_SLOT_INTENTS: dict[str, dict[str, tuple[str, str, str]]] = {
    "hila_miranda": {},
    "rust_geralt": {
        # v51 lives on `callout.loot_move`; listed here only so a move can restate it
        "callout.loot_move": ("mission_loot_move", "Let's get this loot moving.", "v51"),
    },
}

#: takes table -> the takes that move slot, as (slot, source_file) -> new slot.
#: Keyed by `source_file`, never `take_index`: a move renumbers its slot, so an index key would
#: match a different take on the second run.
MOVES: dict[str, dict[tuple[str, str], str]] = {
    "hila_miranda": {},
    "rust_geralt": {
        # "Grab this shit!" is an order to move the loot, not a confirmation that a bag is secured.
        # Shipped as `loot.secured` it plays p27/p28 ("Loot Bag Secured") with the wrong content.
        ("loot.secured", "Геральт-2026-12-10-00-07-[Calling-out-confident]-Хватай-это-всё!.mp3"): "callout.loot_move",
        ("loot.secured", "Геральт-2026-12-10-00-08-[Calling-out-confident]-Хватай-это-дерьмо!.mp3"): "callout.loot_move",
        ("loot.secured", "Геральт-2026-12-10-00-13-[Calling-out-confident]-Вынесем-это-дерьмо!.mp3"): "callout.loot_move",
    },
}


#: uses table -> old slot -> (new slot, slot `cut_line`, token). A misnamed slot is renamed rather
#: than re-populated: the ids and takes already answer the right event, so a rename leaves no id
#: without a take. `token` is `""` when the slot's own ledger rows keep their token.
RENAMES: dict[str, dict[str, tuple[str, str, str]]] = {
    "hila_miranda": {
        # g27 on the sheet is "Watch the Civilians", and both packs answer it with a line about
        # watching the civilians — but the slot was called "Bunker down", i.e. a `civ.down` bark
        "civ.killthreat": ("civ.watch", "Watch the civilians.", "watch_civs"),
        # g41x on the sheet is FLASHBANG; the slot answered it correctly and was called "generic"
        "nade.generic": ("nade.flash", "Flashbang!", ""),
    },
    "rust_geralt": {
        "civ.killthreat": ("civ.watch", "Watch the civilians.", "watch_civs"),
        "nade.generic": ("nade.flash", "Flashbang!", ""),
    },
}

#: takes table -> source files whose row moves on its own, as (slot, source_file) -> (new slot,
#: slot cut_line, token). For a single take filed under a neighbouring bark in the same pool family;
#: unlike `RENAMES` the slot it leaves keeps its other takes.
SINGLE_MOVES: dict[str, dict[tuple[str, str], tuple[str, str, str]]] = {
    "hila_miranda": {
        # g09 ``Hurry`` takes the by-name call, not the Inspire revive surge (f36x): "Pull yourself
        # together! You've been through worse!" is urging a *downed* teammate on their feet
        ("revive.hold", "Mira-revive.hold.mp3"): (
            "inspire.get_up", "On your feet.", "inspire_revive"),
    },
    "rust_geralt": {},
}


#: takes table -> (slot, source_file) -> why the take ships nowhere. The old exclusions: a take
#: whose words do not belong where it was filed (the свинопасс line lives only in the superseded
#: `GERALT VOICE (PAYDAY 2).zip` and has no ledger row at all), and a take that SHOUTS at a
#: stealth slot — marking cameras/guards, placing bodybags — where the game expects a whisper.
#: Excluded rows keep their row for provenance but lose `event_ids`, so `load_takes(beardlib=True)`
#: drops them and the pack ships vanilla for that event instead.
EXCLUSIONS: dict[str, dict[tuple[str, str], str]] = {
    "rust_geralt": {
        ("drop.body", "Геральт-2026-12-09-23-49-[Calling-out]-Мешки-тут!.mp3"):
            "shout at stealth: drop.body (s13) left vanilla",
    },
    "arivus_hoxton": {
        ("drop.body", "Arivus-White-2026-12-12-12-29-[calling-out-concentrated]мешки-здесь.mp3"):
            "shout at stealth: drop.body (s13) left vanilla",
        ("drop.body", "Arivus-White-2026-12-12-12-29-[calling-out-concentrated]мешки-здесь(1).mp3"):
            "shout at stealth: drop.body (s13) left vanilla",
    },
}


def _stem(slot: str) -> str:
    return slot.replace(".", "_")


#: slots whose rows are BeardLib callout groups (no numeric id reaches them) rather than takes the
#: shared table deals across ids
def _is_callout(slot: str) -> bool:
    return slot.startswith(("callout.", "mission.", "call_teammate."))


def _namespace(rows: list[dict[str, str]], slot: str) -> str:
    """The `geralt_` / `mira_` prefix this pack already uses for `slot`'s sound ids."""
    for row in rows:
        if row["slot"] == slot and row.get("sound_id"):
            return row["sound_id"].split("_", 1)[0]
    for row in rows:
        if row.get("sound_id"):
            return row["sound_id"].split("_", 1)[0]
    return "vo"


def renumber(rows: list[dict[str, str]], slots: set[str]) -> None:
    """Make `take_index` 1..N per slot in row order, and re-derive every routing column from it.

    A BeardLib row's `sound_id` / `group_id` / `ogg_name` encode the slot and take number, and a
    BeardLib group is routed by its `event_ids`. So after a row joins or leaves a slot both sides
    must be rewritten, or two rows claim one Ogg and the moved take keeps answering the event it
    was moved *off*.
    """
    seen: dict[str, int] = {}
    for row in rows:
        slot = row["slot"]
        if slot not in slots:
            continue
        n = seen[slot] = seen.get(slot, 0) + 1
        row["take_index"] = str(n)
        if row["kind"] != "callout" or not row.get("group_id"):
            continue
        group = f"{_namespace(rows, slot)}_{_stem(slot)}"
        row["group_id"] = group
        row["sound_id"] = f"{group}_{n}"
        row["ogg_name"] = f"{_stem(slot)}_{n}.ogg"


def apply_renames(table: str, rows: list[dict[str, str]], slots_csv: list[dict[str, str]],
                  cuts_csv: list[dict[str, str]]) -> int:
    """Re-key a misnamed slot in `slots.csv`, `cuts.csv` and the takes rows, in place.

    Returns how many rows changed. Idempotent: the old name is simply absent on a second run.
    """
    renamed = 0
    for old, (new, cut_line, token) in RENAMES.get(table, {}).items():
        for row in slots_csv:
            if row["slot"] == old:
                row["slot"] = new
                row["cut_line"] = cut_line
                row["event_note"] = (row.get("event_note") or "").replace(old, new)
                renamed += 1
        for row in cuts_csv:
            if row["slot"] == old:
                row["slot"] = new
                row["cut_line"] = cut_line
                if "words" in row:  # the word count is derived from the cut_line
                    row["words"] = str(len(cut_line.split()))
                if token:
                    row["intent"] = token
                renamed += 1
        for row in rows:
            if row["slot"] == old:
                row["slot"] = new
                row["cut_line"] = cut_line
                if "rationale" in row:
                    row["rationale"] = (row["rationale"] or "").replace(
                        f"for {old}", f"for {new}").replace(
                        f"pool for {old}", f"pool for {new}")
                renamed += 1
    return renamed


def refresh_slot_example(slot: str, rows: list[dict[str, str]],
                         slots_csv: list[dict[str, str]]) -> None:
    """Point the slot's example line (`clip_text`) at a take that is actually still in the pool.

    `uses` is deliberately not touched: it is the count of ids answering the slot, not the pool.
    """
    pool = [r for r in rows if r["slot"] == slot]
    for row in slots_csv:
        if row["slot"] == slot and pool and row.get("clip_text"):
            row["clip_text"] = pool[0]["clip_text"]


def apply_single_moves(table: str, rows: list[dict[str, str]],
                       slots_csv: list[dict[str, str]]) -> int:
    """Move one take to a slot of its own family, carrying that slot's `cut_line` and events."""
    moves = SINGLE_MOVES.get(table, {})
    slots = {r["slot"]: r for r in slots_csv}
    moved = 0
    for row in rows:
        target = moves.get((row["slot"], row["source_file"]))
        if not target or row["slot"] == target[0]:
            continue
        new, cut_line, _token = target
        row["slot"] = new
        row["cut_line"] = cut_line
        if new in slots:
            row["event_ids"] = slots[new]["event_ids"]
        moved += 1
    if moved:
        touched = {t[0] for t in moves.values()} | {s for (s, _f) in moves}
        renumber(rows, touched)
        for slot in touched:
            refresh_slot_example(slot, rows, slots_csv)
    return moved


def apply_moves(table: str, rows: list[dict[str, str]], shared_slots: dict[str, dict[str, str]]) -> int:
    """Move the rows in `MOVES[table]` to their destination slot, then renumber both sides.

    Returns how many rows moved. Idempotent: a row already in its destination slot is left alone,
    so a second run moves nothing.
    """
    moves = MOVES.get(table, {})
    moved = 0
    for row in rows:
        dest = moves.get((row["slot"], row["source_file"]))
        if not dest or row["slot"] == dest:
            continue
        if dest in shared_slots:
            cut_line = shared_slots[dest]["cut_line"]
            event_ids = shared_slots[dest]["event_ids"]
        elif dest in PACK_SLOT_INTENTS.get(table, {}):
            _intent, cut_line, event_ids = PACK_SLOT_INTENTS[table][dest]
        else:
            raise SystemExit(f"{table}: move targets {dest!r}, which is neither a shared slot nor "
                             f"declared in PACK_SLOT_INTENTS")
        row["slot"] = dest
        row["cut_line"] = cut_line
        row["event_ids"] = event_ids
        # a callout group is routed by its event, and carries `kind` so the ledger builds it as a
        # clip row instead of an id row
        row["kind"] = "callout" if _is_callout(dest) else "slot"
        moved += 1
    if moved:
        # a move renumbers the slot it left as well as the slot it joined, or the slot it left is
        # left with a gap (2,3,4,5 -> 2,3,4,5 minus one)
        touched = {d for d in moves.values()} | {s for (s, _f) in moves}
        renumber(rows, touched)
        # rows stay where they are: the table is ordered by source archive, not by slot, so
        # re-sorting it would reorder every block and bury three real moves in churn. `take_index`
        # is renumbered in row order, which is the order `takes.load_takes` reads a pool in.
    return moved
