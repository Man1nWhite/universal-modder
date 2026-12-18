"""Miranda Lawson's voice over Hila: takes, heuristics, renderers, intent vocabulary.

Everything in this module is Hila's own: the heart of her five-bank ledger, her
Vorbis ids, the slots left vanilla for her, the ME-scene stem heuristics that guess a
clip for a slot nobody picked, and the README/mod.txt/main.xml text of her pack. The
`.stream` backend in `vo.stream` does the cutting and packaging from `CONFIG`
without knowing whose voice it is. The five ledgers are the only tracked VO table:
the earlier `shared/cuts.csv`, `shared/slots.csv`, `shared/transcripts.csv`,
`shared/source_transcripts.csv` and `shared/sheets/` were retired and removed in the ledger
migration; the cut/slot/provenance columns are carried on every ledger row.
"""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]

from . import ledger
from .config import ExtraStreamBank, StreamEventRedirect, StreamMod
from .takes import parse_splits

#: purpose-authored Mira takes for individual slots (TTS); slot-keyed by file name.
#: The five recording archives were unpacked into this one folder and deleted
#: on 2026-12-13 (one folder per character; the builds read the loose files).
MIRA_DIR = ROOT / "references/voice/Miranda"
#: auxiliary mission-callout bank (`robbers_mission_gen`, 202 Hila-exclusive IDs). D151: `packs/`
#: is gone; the ledger carries both banks' takes, told apart by their `bank` column
LEDGER = ROOT / "voice_lines_vox/voices.csv"
#: the leftover `hila_slot_pieces.csv` write target (build scratch; nothing tracked)
PIECES = ROOT / "build/vo/hila_slot_pieces.csv"
BARK_MIN = 0.28
BARK_MAX = 1.35
HEAD_CUT = 0.95

#: The player is not Shepard and PAYDAY 2 does not use Mass Effect's thermal clips,
#: so no replacement clip may contain a name/rank address or "thermal clip(s)".
NAMES = re.compile(r"\b(shepard|commander|commando)\b", re.I)
LORE_TERMS = re.compile(r"\bthermal clips?\b", re.I)
FORBIDDEN = re.compile(r"\b(?:shepard|commander|commando|thermal clips?)\b", re.I)

INSTALL = "Miranda Lawson VO over Hila Stream"
BANK = "soundbanks/streamed/regular_vox"
DEFAULT_OUT = ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.7z"
ZIP_DATE = (2026, 11, 25, 0, 0, 0)

# Filename stems that actually sound like the slot (ME2/3 scene), not spreadsheet hints.
# Shorter combat/tutorial/warning barks beat romance/debrief speeches.
INTENT_STEMS: dict[str, tuple[str, ...]] = {
    "ack.copy": ("norvx_starter", "procer_cover_tutorial"),
    "ammo.low": ("endgm2_warnings", "endgm2_leaderbarks", "horcr1_spaceport", "cspcr2_escape"),
    "assault.incoming": ("endgm2_warnings", "endgm2_leaderbarks", "horcr1_collector", "cspcr2_platform"),
    "assault.ready": ("endgm2_warnings", "endgm2_leaderbarks", "procer_cover_tutorial"),
    "assault.retreat": ("horcr1_collector_retreat", "endgm2_warnings", "cspcr2_escape"),
    "call_teammate.hey_you": ("norvx_starter", "pronor_illusive", "procer_cover_tutorial"),
    "caution.wait": ("procer_cover_tutorial", "endgm2_warnings", "norvx_starter"),
    "caution.watch": ("endgm2_warnings", "procer_cover_tutorial", "horcr1_ash"),
    "civ.dontmove": ("procer_vixen_briefing", "procer_vixen_intro", "bchlml_fatherfinal"),
    "civ.down": ("procer_vixen_briefing", "procer_vixen_intro"),
    "civ.watch": ("procer_vixen_briefing", "bchlml_fatherfinal", "endgm2_boss"),
    "civ.nophone": ("procer_vixen_briefing", "procer_vixen_intro"),
    "civ.talk": ("procer_vixen_briefing", "prscva", "bchlml_fatherfinal"),
    "civ.ties": ("procer_vixen_briefing", "procer_cover_tutorial"),
    "cop.cuffs": ("procer_vixen_intro", "procer_vixen_briefing", "bchlml_fatherfinal"),
    "cop.drop": ("procer_vixen_intro", "procer_vixen_briefing", "endgm2_boss"),
    "cop.hands": ("procer_vixen_intro", "procer_vixen_briefing"),
    "cop.kneel": ("procer_vixen_intro", "procer_vixen_briefing"),
    "cuffed.pick": ("twrvxl_aboutaboy", "bchlml_village", "horcr1"),
    "curse.shit": ("endgm2_warnings", "horcr1_spaceport", "endgm1_warship", "cspcr2_escape"),
    "curse.slow": ("endgm2_warnings", "procer_cover_tutorial", "endgm2_leaderbarks"),
    "downed.need_help": ("horcr1_collector", "horcr1_spaceport", "endgm2_warnings", "bchlml_village"),
    "downed.want_fight": ("horcr1_boss", "endgm2_boss", "endgm2_warnings"),
    "drop.ammo": ("endgm2_warnings", "endgm2_leaderbarks", "cspcr2_escape"),
    "drop.body": ("cspcr2_bodies", "cspcr2_coffin", "endgm2_warnings"),
    "drop.fak": ("norvx_relationship", "endgm2_team", "horcr1_professor"),
    "drop.medic": ("norvx_relationship", "endgm2_team", "horcr1_spaceport"),
    "hurt.hit": ("horcr1_spaceport", "endgm2_warnings", "horcr1_professor"),
    "hurt.medic": ("horcr1_spaceport", "endgm2_warnings", "norvx_relationship"),
    "inspire.faster": ("procer_cover_tutorial", "endgm2_leaderbarks", "norvx_starter"),
    "inspire.get_up": ("endgm2_team", "norvx_relationship", "endgm2_warnings"),
    "inspire.move": ("procer_cover_tutorial", "norvx_starter", "endgm2_leaderbarks"),
    "inspire.run": ("procer_cover_tutorial", "endgm2_warnings", "cspcr2_escape"),
    "kill.cloaker": ("endgm2_boss", "endgm2_leaderbarks", "jnkkga", "horcr1_collector"),
    "kill.dozer": ("endgm2_boss", "endgm2_leaderbarks", "horcr1_collector"),
    "kill.medic": ("endgm2_boss", "endgm2_leaderbarks", "endgm2_warnings"),
    "kill.shield": ("endgm2_boss", "cspcr2_escape", "endgm2_leaderbarks"),
    "kill.sniper": ("endgm2_boss", "endgm2_leaderbarks", "horcr1_collector"),
    "kill.taser": ("profre_mech", "endgm2_boss", "endgm2_leaderbarks"),
    "loot.secured": ("endgm2_teamc_success", "n7_hench", "cspcr2_escape"),
    "mark.camera": ("endgm2_warnings", "procer_cover_tutorial", "cithub_avina"),
    "mark.captain": ("endgm2_leaderbarks", "endgm1_warship", "endgm2_boss"),
    "mark.cloaker": ("endgm2_warnings", "endgm2_leaderbarks", "jnkkga"),
    "mark.dozer": ("endgm2_warnings", "endgm2_leaderbarks", "endgm2_boss"),
    "mark.generic": ("endgm2_warnings", "procer_cover_tutorial", "endgm2_leaderbarks"),
    "mark.guard": ("endgm2_warnings", "procer_cover_tutorial", "horcr1_ash"),
    "mark.medic": ("endgm2_warnings", "endgm2_leaderbarks"),
    "mark.shield": ("endgm2_warnings", "cspcr2_platform", "endgm2_leaderbarks"),
    "mark.sniper": ("endgm2_warnings", "endgm2_leaderbarks", "horcr1_collector"),
    "mark.taser": ("profre_mech", "endgm2_warnings", "endgm2_leaderbarks"),
    "mark.turret": ("endgm2_warnings", "norcvc_conflict", "profre_spaceport"),
    "mask.go": ("pronor_illusive", "norvx_starter", "n7_hench"),
    "move.coming": ("norvx_starter", "procer_cover_tutorial"),
    "move.down": ("procer_cover_tutorial",),
    "move.follow": ("norvx_starter", "procer_cover_tutorial", "pronor"),
    "move.generic": ("norvx_starter", "procer_cover_tutorial"),
    "move.go": ("procer_cover_tutorial", "cspcr2_escape", "norvx_starter"),
    "move.hold": ("procer_cover_tutorial", "endgm2_warnings", "norvx_starter"),
    "move.in": ("norvx_starter", "procer_cover_tutorial"),
    "move.left": ("procer_cover_tutorial",),
    "move.on_me": ("norvx_starter", "procer_cover_tutorial"),
    "move.over_there": ("norvx_starter", "procer_cover_tutorial"),
    "move.right": ("procer_cover_tutorial",),
    "move.this_way": ("norvx_starter", "procer_cover_tutorial"),
    "move.up": ("procer_cover_tutorial",),
    "move.wrong_way": ("procer_cover_tutorial", "endgm2_warnings"),
    "nade.general": ("endgm2_warnings", "endgm2_boss", "endgm2_leaderbarks"),
    "nade.grenade": ("endgm2_boss", "endgm2_warnings"),
    "nade.smoke": ("endgm2_warnings", "omghub", "horcr1_husks"),
    "nade.tear": ("endgm2_warnings", "horcr1_husks", "horcr1_ash"),
    "pager.clear": ("twrvxl_main_contact", "cithub_avina", "norvx_starter"),
    "pager.cover": ("twrvxl_main_contact", "norvx_relationship", "cithub"),
    "revive.critical": ("norvx_relationship", "endgm2_team"),
    "revive.hold": ("norvx_relationship", "endgm2_team"),
    "revived.thanks": ("norvx_loyalty", "norvx_relationship", "endgm2_team"),
    "spot.generic": ("norvx_starter", "procer_cover_tutorial", "cithub"),
    "spot.place": ("cithub", "norvx_starter", "pronor"),
    "tech.comp": ("gthgtl", "cithub_avina", "twrvxl_main_contact"),
    "tech.drill_jam": ("twrvxl_main_contact", "gthgtl", "horcr1_professor"),
    "tech.drilling": ("twrvxl_main_contact", "procer_cover_tutorial", "gthgtl"),
    "tech.fix": ("twrvxl_oldfriend", "twrvxl_main_contact", "gthgtl"),
    "tech.generic": ("twrvxl_main_contact", "gthgtl", "cithub_avina"),
    "win.generic": ("endgm2_teamc_success", "n7_hench", "endgm2_longwalk"),
}


def load_cuts():
    """Hila's per-id sheet record, projected from the ledger.

    The ledger is the only tracked table: `shared/cuts.csv` was retired and removed. This reads the
    `regular_vox` id rows and projects the columns the fits and tests need:
    `id`, the slot an id answers, and the spoken-line record.
    """
    rows = ledger.rows_of(CONFIG)
    out = []
    for r in rows:
        if r["bank"] != ledger.bank_of(CONFIG.bank) or r["kind"] != "id":
            continue
        speech, phrase, _note = ledger.sheet_parts(r["sheet_text"])
        out.append({
            "id": r["stream_id"],
            "sheet_id": r["sheet_id"],
            "hila_speech": speech,
            "hila_category": phrase,
            "intent": r["intent"],
            "slot": r["category"],
            "cut_line": r["cut_line"],
            "words": str(len(r["cut_line"].split())),
            "overlap_with_original": r["overlap_with_original"],
            "vorbis": r["vorbis"],
            "vorbis_note": ledger.folded(r, "vorbis"),
            "left_vanilla": r["left_vanilla"],
            "vanilla_reason": r.get("vanilla_reason", ""),
            "correction_evidence": ledger.folded(r, "correction"),
        })
    return out


def load_picks(rows: list[dict[str, str]] | None = None) -> dict[str, list[dict]]:
    """Hila's takes as slot -> takes, read from the ledger; every row is a slot take.

    D151: the takes table is gone, the ledger is the only input. `rows` lets a caller pass the
    subset it already read (a test, or `manifest_rows`), otherwise the whole ledger is read.
    """
    rows = ledger.rows_of(CONFIG) if rows is None else rows
    by_slot = ledger.pools([r for r in rows if r["bank"] == ledger.bank_of(CONFIG.bank)])
    for slot, take_list in by_slot.items():
        for row in take_list:
            for col in ("cut_line", "clip_text"):
                if FORBIDDEN.search(row.get(col) or ""):
                    raise ValueError(
                        f"forbidden phrase in Miranda take {slot!r} ({col}): {row.get(col)!r}"
                    )
    return by_slot


def load_splits():
    """source_file -> phrase windows, from the ledger's `splits` column.

    `source_transcripts.csv` is retired; the ledger carries the same phrase windows on the
    take rows that produced them (a take with `splits` splices its pieces rather than one
    window). Rows without `splits` are treated as one piece by the caller.
    """
    out = {}
    for r in ledger.rows_of(CONFIG):
        splits = (r.get("splits") or "").strip()
        if not splits:
            continue
        base = Path(r.get("source_file") or "").name
        if not base:
            continue
        phrases = []
        for bit in splits.split("|"):
            if "-" not in bit:
                continue
            a, b = bit.split("-", 1)
            try:
                phrases.append((float(a), float(b)))
            except ValueError:
                continue
        if phrases:
            out[base] = phrases
    return out


def load_ids() -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per `regular_vox` id — the backend reader (D145).

    One implementation: this is `vo.stream.load_ids` on Hila's config, so the module
    and the builder cannot read the table differently.
    """
    from . import stream as stream_mod
    return stream_mod.load_ids(CONFIG)


def load_vorbis_ids() -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis: not ours to write in ADPCM."""
    from . import stream as stream_mod
    return stream_mod.load_vorbis_ids(CONFIG)


def load_vanilla_ids() -> dict[str, str]:
    """ids the pack leaves vanilla although their slot ships: id -> the reason."""
    from . import stream as stream_mod
    return stream_mod.load_vanilla_ids(CONFIG)


def load_removed() -> dict[str, dict]:
    """Slots the pack does not answer (the ledger carries none)."""
    from . import stream as stream_mod
    return stream_mod.load_removed(CONFIG)


def tokens_from_hint(hint: str):
    parts = []
    for chunk in hint.replace(",", " ").replace("/", " ").split():
        t = chunk.strip().strip(".*")
        if len(t) >= 4:
            parts.append(t.lower())
    return parts


def pick_file_for_slot(slot: str, hint: str, oggs, used: set[str]) -> str:
    """Return archive path of a short ogg matching hint tokens, else next unused short file."""
    toks = tokens_from_hint(hint)
    candidates = []
    for size, base, path in oggs:
        b = base.lower()
        if toks and any(t in b for t in toks):
            candidates.append((size, path))
    if not candidates:
        candidates = [(size, path) for size, _b, path in oggs]
    # prefer unused, then smaller
    unused = [c for c in candidates if c[1] not in used]
    pool = unused or candidates
    pool.sort()
    return pool[0][1]


def bark_score(start: float, end: float, phrase_index: int) -> float:
    d = end - start
    if d < BARK_MIN:
        return 9.0
    if d > BARK_MAX:
        # still usable if we will head-cut; worse than a natural bark
        return 2.0 + d + phrase_index * 0.05
    # prefer ~0.7s command, first phrase of a longer line
    return abs(d - 0.7) + phrase_index * 0.08


def expand_pieces(archive_path: str, splits: dict):
    """Only first phrase, or a head-cut of a long first phrase. No mid-speech tails."""
    base = Path(archive_path).name
    phrases = splits.get(base)
    if not phrases:
        return [(archive_path, 0, 0.0, None)]
    a, b = phrases[0]
    d = b - a
    if d > BARK_MAX:
        return [(archive_path, 0, a, a + min(HEAD_CUT, d))]
    return [(archive_path, 0, a, b)]


def stem_rank(slot: str, filename: str) -> int:
    stems = INTENT_STEMS.get(slot) or ()
    fn = filename.lower()
    for i, stem in enumerate(stems):
        if stem in fn:
            return i
    return 99


def pick_piece_for_slot(slot, hint, oggs, splits, used_keys):
    """Prefer short first-phrases from the intent's ME scene, not spreadsheet lore hints."""
    pool = []
    for size, base, path in oggs:
        rank = stem_rank(slot, base)
        if rank == 99:
            continue
        for piece in expand_pieces(path, splits):
            _p, idx, a, b = piece
            key = (_p, idx, round(a, 3), round(b, 3) if b is not None else None)
            if key in used_keys:
                continue
            dur = 0.7 if b is None else (b - a)
            # short is good; wrong scene is not
            sc = rank * 3.0 + abs(dur - 0.55) + (0.4 if dur > 1.0 else 0)
            pool.append((sc, dur, key, piece))
    if not pool:
        # reuse a same-scene bark rather than a random other conversation
        for size, base, path in oggs:
            if stem_rank(slot, base) == 99:
                continue
            for piece in expand_pieces(path, splits):
                a, b = piece[2], piece[3]
                dur = 0.7 if b is None else (b - a)
                key = (piece[0], piece[1], round(a, 3), round(b, 3) if b is not None else None)
                pool.append((30 + abs(dur - 0.55), dur, key, piece))
    if not pool:
        # fallback: original hint tokens, first phrase only
        toks = tokens_from_hint(hint)
        for size, base, path in oggs:
            if toks and not any(t in base.lower() for t in toks):
                continue
            for piece in expand_pieces(path, splits):
                key = (piece[0], piece[1], piece[2], piece[3])
                if key in used_keys:
                    continue
                a, b = piece[2], piece[3]
                dur = 0.7 if b is None else (b - a)
                pool.append((10 + abs(dur - 0.55), dur, key, piece))
    if not pool:
        for size, base, path in oggs:
            piece = expand_pieces(path, splits)[0]
            key = (piece[0], piece[1], piece[2], piece[3])
            if key in used_keys:
                continue
            pool.append((20, 0.7, key, piece))
            break
    pool.sort()
    sc, _d, key, piece = pool[0]
    used_keys.add(key)
    return piece, sc


def manifest_rows(rows, picks, oggs, splits) -> list[list[str]]:
    """The `hila_slot_pieces.csv` body: one row per take, the pick it resolves to.

    Columns match what `fit` writes, because fitting can also regenerate this file:
    slot, take index, cut line, source ogg, piece index, window, duration and the
    phrase splits. A slot without a curated pick falls back to the same heuristic
    the builders use (as take 1).
    """
    slot_piece = {}
    slot_file = {}
    used: set[str] = set()
    removed = load_removed()
    picks = {s: p for s, p in picks.items() if s not in removed}
    by_base = {base: path for _size, base, path in oggs}
    for slot in sorted(picks):
        for take_index, pk in enumerate(picks[slot], 1):
            base = pk["source_ogg"]
            path = by_base.get(base)
            if path is None:
                print(f"WARN pick source not in archive: {slot} take {take_index} -> {base}")
                continue
            ranges = parse_splits(pk.get("splits", ""))
            if ranges:
                slot_piece[(slot, take_index)] = (path, 0, ranges[0][0], ranges[-1][1])
            else:
                slot_piece[(slot, take_index)] = (path, 0, float(pk["t_start"]), float(pk["t_end"]))
            slot_file[slot] = path
            used.add(path)
    for row in rows:
        slot = row["slot"]
        if slot in removed or slot in slot_file:
            continue
        (path, idx, a, b), _score = pick_piece_for_slot(slot, "", oggs, splits, used)
        slot_piece[(slot, 1)] = (path, idx, a, b)
        slot_file[slot] = path
    # one row per take: the cut table is per voice-line id, and several ids answer
    # the same slot; the first row's cut line is the one the slot's clips are cut for
    cut_line: dict[str, str] = {}
    for row in rows:
        cut_line.setdefault(row["slot"], row["cut_line"])
    out = [["slot", "take_index", "cut_line", "source_ogg", "piece", "t_start", "t_end",
            "duration_s", "splits"]]
    for slot, take_index in sorted(slot_piece):
        path, idx, a, b = slot_piece[(slot, take_index)]
        cut = cut_line.get(slot, "")
        takes = picks.get(slot) or []
        pk = takes[take_index - 1] if take_index - 1 < len(takes) else None
        if pk and pk.get("cut_line"):
            cut = pk["cut_line"]
        # a spliced pick is as long as its pieces, not as long as the span it covers
        ranges = parse_splits(pk.get("splits", "")) if pk else []
        # b is None for an unsplit whole-file piece: no measured window, so no duration
        heard = sum(e - s_ for s_, e in ranges) if ranges else (b - a if b is not None else 0.0)
        b_str = f"{b:.3f}" if b is not None else ""
        out.append([slot, take_index, cut, Path(path).name, idx, f"{a:.3f}", b_str,
                    f"{heard:.3f}", pk.get("splits", "") if pk else ""])
    return out


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float, n_removed: int,
           n_vanilla: int) -> str:
    """The README.txt inside the zip.

    D151: every count here comes from the ledger, not from `packs/` — the mission bank's
    written/vanilla split off its own rows, the Vorbis fallback off the `hybrid` route.
    """
    from . import ledger as _ledger
    from . import takes as _takes

    rows = _ledger.rows_of(CONFIG)
    # the mission bank's *ids*: its clip rows (D151) are its takes, not ids. The ledger's
    # kind=sheet rows (community sheets whose ids no pack ships) are facts, never ids, so
    # the counts here come from the shipped ids only.
    mission = [r for r in rows
               if r["bank"] == _ledger.bank_of(CONFIG.extra_banks[0].bank)
               and r["kind"] == "id"] if CONFIG.extra_banks else []
    mis_written = sum(1 for r in mission if r["state"] != "left vanilla (unwritten)")
    mis_vanilla = len(mission) - mis_written
    mis_ids = sum(1 for r in mission
                  if r["state"] != "left vanilla (unwritten)" and r["category"].startswith("mission."))
    mis_slots = len({r["category"] for r in mission
                     if r["state"] != "left vanilla (unwritten)" and r["category"].startswith("mission.")})
    # the written ids whose slot is a shared `regular_vox` one, not a `mission.*` slot
    reuse_ids = mis_written - mis_ids
    n_slots = len({r["category"] for r in rows
                   if r["bank"] == _ledger.bank_of(CONFIG.bank) and r["category"]})
    # Use the same primary-bank pools and canonical slot map as stream.build(); mission rows that
    # reuse a slot must not add phantom OGGs or events to this README.
    primary = [r for r in rows if r["bank"] == _ledger.bank_of(CONFIG.bank)]
    pools = _ledger.pools(primary)
    hybrid_ids = {r["stream_id"] for r in primary if _ledger.route_of(r) == "hybrid"}
    vorbis_slots = {r["category"] for r in primary if r["kind"] == "id"
                    and r["stream_id"] in hybrid_ids and r["category"] in pools}
    scoped = CONFIG.beardlib_event_redirects
    fallback_slots = vorbis_slots | {redirect.slot for redirect in scoped}
    n_ogg = sum(len(pools[slot]) for slot in fallback_slots)
    skip_events = set(CONFIG.beardlib_skip_events)
    slot_events = _takes.load_slot_events()
    vorbis_events = {event for slot in vorbis_slots for event in slot_events.get(slot, ())
                     if event not in skip_events}
    n_redirects = len(vorbis_events) + len(scoped)
    return f"""{INSTALL}

WHAT IT IS
Hila's voice lines, replaced by Miranda Lawson clips, one game file per line:
this pack writes {n_files} files into soundbanks/streamed/regular_vox/ under
Hila's own voice-line ids and {mis_written} files into
soundbanks/streamed/robbers_mission_gen/. The game plays a line by its id, so
the clip answers that line whether it comes from a bark event, a heist script
or a teammate callout - no event table to keep up to date.

REQUIRES
A working copy of PAYDAY 2 with SuperBLT (or any BLT build): the .stream file
replacements work with SuperBLT alone. BeardLib 5.x (with SuperBLT XAudio) is
optional and activates the bundled <Sounds prefix="rb21"> Ogg Vorbis fallback
for the {n_vorbis} Wwise Vorbis ids that cannot be written as ADPCM .stream files,
plus the strict rb21+assault f48x_any hold redirect. Without BeardLib, that one
scoped assault correction is not active; the numeric .stream routes still play.

INSTALL
  1. Close PAYDAY 2.
  2. Copy the whole folder "{INSTALL}" into
       ...\\\\Steam\\\\steamapps\\\\common\\\\PAYDAY 2\\\\mods\\\\
     Final check: PAYDAY 2\\\\mods\\\\{INSTALL}\\\\main.xml must exist.
     Do not nest it twice (mods\\\\{INSTALL}\\\\{INSTALL}\\\\main.xml is wrong).
  3. Start the game and play a heist with Hila (as your heister, or as an AI
     teammate). Her barks are Miranda's now; the heist-scripted story lines she
     speaks as an NPC are not touched - those are not heister voice lines.

UNINSTALL
Delete this folder, or untick it in the main-menu Mods list.

HOW IT REPLACES LINES
Every heister voice line is soundbanks/streamed/regular_vox/<id>.stream - RIFF
IMA ADPCM, 44.1 kHz mono, 64 samples per 36-byte block. Replacing the file under
that id replaces the line, which is how voice packs have always been made.
The clips are cut from the source oggs and encoded to ADPCM (measured 30 dB SNR
against the ogg source, i.e. transparent for speech at this bitrate).

WHAT IS NOT IN HERE
  * {n_vorbis} of the {n_ids} ids in this pack's table are streamed by the vanilla game as Wwise
    Vorbis, and only the Wwise encoder can write that. Those ids are left out on
    purpose: an ADPCM file under a Vorbis id is not the audio the bank expects.
    This stream pack leaves those lines vanilla on the .stream layer; when
    BeardLib 5.x (with SuperBLT XAudio) is installed, the bundled hybrid
    <Sounds prefix="rb21"> fallback (voicelines/*.ogg + hooks/beardlib_sound_fix.lua)
    intercepts those {len(vorbis_slots)} Vorbis slots' {len(vorbis_events)} bark events with matching Ogg Vorbis takes.
    A separate strict rb21+assault redirect sends f48x_any to move.hold without changing
    f03a_sin/f03a_plu, f48x_any control, or any other heister's numeric .stream route.
    Without BeardLib, all {n_files} .stream files still play normally, but that scoped
    assault exception is not active.
  * {n_removed} ids answer removed slots (`voice_lines_vox/voices.csv`): all {n_slots}
    `regular_vox` slots now carry purpose-authored Mira MP3 takes (0 ME2 OGGs active).
  * {n_vanilla} ids in `regular_vox` are left vanilla on purpose (`voice_lines_vox/voices.csv`).
  * `robbers_mission_gen` (auxiliary objective-callout bank, 202 Hila-exclusive ids):
    {mis_written} ids are replaced under `soundbanks/streamed/robbers_mission_gen/` ({mis_ids} via
    {mis_slots} mission-specific slots + {reuse_ids} reusing 8 `regular_vox` slots), and
    {mis_vanilla} uncovered ids remain vanilla Hila (`voice_lines_vox/voices.csv`).

IF NOTHING CHANGES
Check that the folder is in mods/ and not nested, that Hila is the heister you
hear (rb21), and that no other Hila voice pack is installed. A second pack
writing the same ids wins or loses by load order.
The 27 Vorbis ids and the scoped f48x_any assault correction need BeardLib to read
this folder's main.xml: installing the folder under assets\\mod_overrides\\ serves
the .stream files but never registers the <Sounds prefix="rb21"> fallback, so those
{len(vorbis_slots)} Vorbis slots stay vanilla Hila and f48x_any keeps its direct routes. The
fallback lives in mods\\ only - check the main-menu Mods list for a tick next to
"Miranda Lawson VO over Hila Stream", and watch the log for BeardLib's
"Incoming sound check:" lines when a mark or the assault-over bark plays.

CONTENTS
  main.xml                                  mod marker + BeardLib Vorbis fallback and strict scoped redirects
  mod.txt                                   BLT mod-list metadata
  hooks/beardlib_sound_fix.lua              idempotent BeardLib 5.2.0 XAudio lifecycle fix (coexists with Geralt pack)
  voicelines/                               {n_ogg} Ogg Vorbis takes for {len(fallback_slots)} fallback slots ({n_redirects} bark events)
  soundbanks/streamed/regular_vox/          {n_files} .stream files, {seconds:.0f}s of audio in all
  soundbanks/streamed/robbers_mission_gen/  {mis_written} .stream files (of 202 Hila-exclusive mission-callout ids; {mis_vanilla} vanilla)
  hila_stream_map.csv                       regular_vox id -> slot -> source clip (build manifest)
  hila_mission_stream_map.csv               robbers_mission_gen id -> slot -> source clip (build manifest)

Source takes: references/voice/Miranda/ — the five recording batches
  (LAWSON, the three 2026-12-05 Mira batches and 2026-12-10) unpacked into one
  folder per character; the archives were deleted 2026-12-13
  (the 866-ME2-ogg provenance archive was deleted 2026-12-11; 0 active ME2 OGGs were shipped)
Mapping: the one voice table voice_lines_vox/voices.csv (D164)
Nothing outside this folder is touched: music, radio, other heisters and all
vanilla files stay as they are.
"""


def mod_txt() -> str:
    return (
        "{\n"
        f"\t\"name\" : \"{INSTALL}\",\n"
        "\t\"description\" : \"Replaces Hila's heister voice lines with Miranda Lawson "
        "clips across regular_vox and robbers_mission_gen (.stream + optional BeardLib Vorbis fallback).\",\n"
        "\t\"author\" : \"universal-modder\",\n"
        "\t\"version\" : \"1.0\",\n"
        "\t\"priority\" : 0\n"
        "}\n"
    )


def main_xml() -> str:
    """A mod folder BLT loads. The soundbanks are overrides, so there is nothing to configure."""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mod name="{escape(INSTALL)}" version="1.0">\n'
        "  <!-- The soundbanks/ directory is the whole mod: BLT serves the files, the\n"
        "       game reads them by voice-line id. No hooks, no scripts. -->\n"
        "</mod>\n"
    )


def refresh_pieces(out: Path | None = None) -> int:
    """Refresh `hila_slot_pieces.csv`: the plan the builders cut from (nothing packaged).

    No ffmpeg and no cutting. A slot without a curated pick falls back to the
    same heuristic the manifest uses (as take 1).
    """
    dest = out or PIECES
    oggs = [(p.stat().st_size, p.name, p.name)
            for p in sorted(MIRA_DIR.glob("*.mp3"))]
    rows = manifest_rows(load_cuts(), load_picks(), oggs, load_splits())
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(buf.getvalue(), encoding="utf-8")
    print(f"wrote {dest} ({len(rows) - 1} slots)")
    return 0


CONFIG = StreamMod(
    name="hila",
    heister="Hila",
    ledger_csv=LEDGER,
    takes_csv=LEDGER,  # D164: derived — the one voice table is the only takes input
    out_zip=DEFAULT_OUT,
    source_dir=MIRA_DIR,
    install=INSTALL,
    bank=BANK,
    id_column="hila_id",
    manifest_name="hila_stream_map.csv",
    zip_date=ZIP_DATE,
    target_peak_dbfs=-1.5,
    removed_note="removed: semantic fit < 8 (no take in LAWSON VOICE (PAYDAY 2).7z)",
    vanilla_note="left vanilla",
    render_readme=readme,
    render_mod_txt=mod_txt,
    render_main_xml=main_xml,
    beardlib_vorbis_prefix="rb21",
    beardlib_sound_prefix="mira",
    beardlib_skip_events=("s32x_sin",),
    # f48x_any shares three assault IDs with f03a_sin/f03a_plu. Redirect only Hila's assault
    # state to the hold pool; control and the shared numeric .stream files keep their direct routes.
    beardlib_event_redirects=(
        StreamEventRedirect(event="f48x_any", slot="move.hold", prefixes=("rb21", "assault")),
    ),
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="hila_mission_stream_map.csv",
        ),
    ),
)
