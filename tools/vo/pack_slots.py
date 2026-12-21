"""Takes that were re-grouped by event, and historical exclusions.

A Miranda/Geralt take row is keyed by its take pool (`pool_key`: Rust's `group_id`, else the
line's `cut_line`).
Every entry was decided against two pieces of ground truth, in this order:

1. **The English event the destination group answers**, from
   `references/sheets/Payday 2 Voiceline IDs - Heister Voice IDs.csv` (through the ledger's
   `event_ids`).
2. **The pool the take sits in.** A line is wrong when it is the odd one out of its own pool:
   Geralt's `p27` pool (`geralt_loot_secured`) holds "secured" lines while three orders to grab
   it («Хватай это всё!» / «Хватай это дерьмо!» / «Вынесем это дерьмо!») answer `v51`
   ("Let's get this loot moving", `geralt_callout_loot_move`).

Exclusions mark takes whose row stays in the ledger for provenance without any `event_ids`,
so `beardlib.build()` skips them and the event stays vanilla (e.g. `мешки-тут.1.mp3`
shouting at a stealth `s13` event).
"""
from __future__ import annotations

#: table -> group_id -> (English cut_line, event ids) for callout groups not in shared pools.
CALLOUT_POOLS: dict[str, dict[str, tuple[str, str]]] = {
    "hila_miranda": {},
    "rust_geralt": {
        "geralt_callout_loot_move": ("Let's get this loot moving.", "v51"),
    },
}

#: table -> (group_id, source_file) -> destination group_id.
MOVES: dict[str, dict[tuple[str, str], str]] = {
    "hila_miranda": {},
    "rust_geralt": {
        ("geralt_loot_secured", "хватай-это-всё.1.mp3"): "geralt_callout_loot_move",
        ("geralt_loot_secured", "хватай-это-дерьмо.1.mp3"): "geralt_callout_loot_move",
        ("geralt_loot_secured", "вынесем-это-дерьмо.1.mp3"): "geralt_callout_loot_move",
        ("geralt_callout_keep_looking", "ни-хуя-не-вижу.1.mp3"): "geralt_callout_flashbang",
    },
}

#: table -> (group_id, source_file) -> why the take ships nowhere from that group.
#: The row stays in the ledger event-less (the file may still ship from another group);
#: a group left with no takes keeps its events vanilla-silenced via `SILENCE_EVENTS`.
EXCLUSIONS: dict[str, dict[tuple[str, str], str]] = {
    "rust_geralt": {
        ("geralt_inspire_move", "прочь.1.mp3"):
            "«Прочь!» (away!) on the p14|p16 order to move; the pool keeps «Давай же!»",
        ("geralt_assault_ready", "давай-дальше.1.mp3"):
            "keep-moving line (ships in geralt_move_go) on g50|p23 get-ready; no get-ready take exists",
        ("geralt_assault_ready", "давай-дальше.2.mp3"):
            "keep-moving line (ships in geralt_move_go) on g50|p23 get-ready; no get-ready take exists",
        ("geralt_downed_need_help", "давай-делай-что-нужно.1.mp3"):
            "pep talk on the f11* help-up calls; the take ships in geralt_downed_want_fight "
            "(s05a), the moment it fits, and no help-up take exists",
        ("geralt_drop_body", "мешки-тут.1.mp3"):
            "loud shout on the stealth-adjacent s13 bodybag event",
        ("geralt_callout_open_door", "дверь-заперта.1.mp3"):
            "announces a locked door on the v15|v16 open-the-door order",
        ("geralt_civ_dontmove", "сейчас-тут-все-пизды-получат.1.mp3"):
            "assault threat on f03b_any (\"And don't move!\"); the fitting «ЛЕЖАТЬ!» take ships instead",
        ("geralt_cop_hands", "сдавайся-или-пристрелю.1.mp3"):
            "kneel-stage (l02x_sin) line; the take ships in geralt_cop_kneel",
        ("geralt_tech_fix", "с-дрелью-нужно-что-то-сделать.1.mp3"):
            "names the drill on d04_sin (thermal lance jammed); the generic repair take ships",
    },
}

#: heister -> pool keys recorded for the mission-callout batch (D179). Their takes sit in
#: the shared tables as kept inventory, but their `event_ids` claims never route a shared
#: pool — the routes belong to `robbers_mission_gen`. The batch used to be identified by the
#: take files' `mission.*` name slots; D181 renamed the files to `<slug>.<take>.<ext>` and
#: moved the fact here, where it is data instead of filename archaeology.
MISSION_POOLS: dict[str, frozenset[str]] = {
    "Hoxton": frozenset({
        "That's all of it.", "We got everything!", "Chopper!", "SWAT van!",
        "On to the next one!", "Take them out!", "The drill is done!", "Murkies here!",
    }),
    "Rust": frozenset({
        "geralt_mission_got_all", "geralt_mission_greeting", "geralt_mission_murkies",
        "geralt_mission_swat_van",
    }),
}


def _is_callout_group(group_id: str) -> bool:
    return group_id.startswith(("geralt_callout_", "geralt_mission_", "geralt_call_teammate_"))


def renumber(rows: list[dict[str, str]], groups: set[str]) -> None:
    """Make `take_index` 1..N per group in row order (BeardLib names derive from it)."""
    seen: dict[str, int] = {}
    for row in rows:
        gid = row.get("group_id") or row.get("pool_key", "")
        if gid not in groups:
            continue
        n = seen[gid] = seen.get(gid, 0) + 1
        row["take_index"] = str(n)


def apply_moves(table: str, rows: list[dict[str, str]], pool_events: dict[str, list[str]] | dict[str, dict[str, str]]) -> int:
    """Move the rows in `MOVES[table]` to their destination group, then renumber both sides."""
    moves = MOVES.get(table, {})
    moved = 0
    for row in rows:
        gid = row.get("group_id") or row.get("pool_key", "")
        dest = moves.get((gid, row["source_file"]))
        if not dest or gid == dest:
            continue
        if dest in CALLOUT_POOLS.get(table, {}):
            cut_line, event_ids = CALLOUT_POOLS[table][dest]
        else:
            raise SystemExit(f"{table}: move targets {dest!r}, which is not declared in CALLOUT_POOLS")
        row["group_id"] = dest
        row["pool_key"] = dest
        row["cut_line"] = cut_line
        row["event_ids"] = event_ids
        row["kind"] = "callout" if _is_callout_group(dest) else "slot"
        moved += 1
    if moved:
        touched = set(moves.values()) | {g for (g, _f) in moves}
        renumber(rows, touched)
    return moved
