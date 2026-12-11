"""Takes that were filed under the wrong slot, and the slot they belong to.

A Miranda/Geralt take row is keyed by the slot it answers. When the recording is for a *different*
bark than the row claims, the row is wrong even though its audio and transcript are fine — the fix
is a move, not a re-record.

Every entry was decided against two pieces of ground truth, in this order:

1. **The English event the destination slot answers**, from
   `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv` (through `shared/slots.csv`'s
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

Some rows are duplicates of another slot's recording (`downed.want_fight` and `downed.need_help`
both ship `Mira-downed.need_help.mp3`). Those are *not* moves: the slot carries its own ids, and
`tools/build_big_table.py` deals those ids across the pool, so dropping the duplicate leaves ids
with no take and the builder ships them silent. They are recorded in `intent_audit.csv` instead.
"""
from __future__ import annotations

#: takes table -> slot -> (intent token, English cut_line, event ids) for a destination slot that is
#: *not* a shared slot. Used for BeardLib callout groups, which have no `shared/slots.csv` row.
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
