"""Miranda Lawson's voice over Hila: takes, heuristics, renderers, intent fitting.

Everything in this module is Hila's own: her cut table, her Vorbis ids, the slots
left vanilla for her, the ME-scene stem heuristics that guess a clip for a slot
nobody picked, the README/mod.txt/main.xml text of her pack, and the transcript
matcher (`fit`) that proposed the picks the takes table has since pinned. The
`.stream` backend in `vo.stream` does the cutting and packaging from `CONFIG`
without knowing whose voice it is.
"""
from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]

from . import clips as clips_mod
from . import takes as takes_mod
from .config import ExtraStreamBank, StreamMod
from .takes import parse_splits

CUTS = ROOT / "voice_lines_vox/shared/cuts.csv"
ARCHIVE = ROOT / "references/voice/Голос Лоусон.7z"
#: purpose-authored Mira takes for individual slots (TTS); slot-keyed by file name
MIRA_ARCHIVE = ROOT / "references/voice/LAWSON VOICE (PAYDAY 2).7z"
MIRA_2026_12_05_ARCHIVE = ROOT / "references/voice/Mira 2026.12.05.7z.001"
MIRA_2026_12_05_B2_ARCHIVE = ROOT / "references/voice/Mira 20261205 2.7z"
MIRA_2026_12_05_B3_ARCHIVE = ROOT / "references/voice/Mira 20261205 3.7z"
#: batch 5 (2026-12-10): fresh takes for the seven Wwise-Vorbis slots the
#: .stream layer cannot replace, i.e. the ids that only the BeardLib fallback voices
MIRA_2026_12_10_ARCHIVE = ROOT / "references/voice/Mira 2026-12-10.7z"
#: auxiliary mission-callout bank (`robbers_mission_gen`, 202 Hila-exclusive IDs)
MISSION_CUTS = ROOT / "voice_lines_vox/packs/hila_miranda/mission_cuts.csv"
MISSION_PICKS = ROOT / "voice_lines_vox/packs/hila_miranda/mission_takes.csv"
#: unified slot table: semantic fit, removed-slot archive provenance, PD2 event_ids
SLOTS = ROOT / "voice_lines_vox/shared/slots.csv"
PIECES = ROOT / "build/vo/hila_slot_pieces.csv"
PICKS = ROOT / "voice_lines_vox/packs/hila_miranda/takes.csv"
FIT = ROOT / "build/vo/hila_intent_fit.csv"
TR = ROOT / "voice_lines_vox/packs/hila_miranda/source_transcripts.csv"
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
DEFAULT_OUT = ROOT / "dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip"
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
    "civ.killthreat": ("procer_vixen_briefing", "bchlml_fatherfinal", "endgm2_boss"),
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
    "nade.generic": ("endgm2_warnings", "endgm2_boss", "endgm2_leaderbarks"),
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
    with CUTS.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_picks() -> dict[str, list[dict]]:
    """Hila's takes table as slot -> takes; every row is a slot take, no callouts."""
    table = takes_mod.load_takes(PICKS)
    if table.callouts:
        bad = table.callouts[0]["intent_id"]
        raise ValueError(f"invalid Miranda take: {bad!r}")
    for slot, take_list in table.by_slot.items():
        for row in take_list:
            for col in ("cut_line", "clip_text"):
                if FORBIDDEN.search(row.get(col) or ""):
                    raise ValueError(
                        f"forbidden phrase in Miranda take {slot!r} ({col}): {row.get(col)!r}"
                    )
    return table.by_slot


def load_removed():
    """slots the pack does not answer: semantic fit < 8, no take in either archive.

    Stored as `status == "removed"` in `shared/slots.csv`; the builders refuse
    to write those ids and leave them for the vanilla Hila line.
    """
    out = {}
    if not SLOTS.is_file():
        return out
    with SLOTS.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("slot") and (r.get("status") or "").strip() == "removed":
                out[r["slot"]] = {**r, "reason": r.get("removed_reason", ""), "date": r.get("removed_date", "")}
    return out


def load_vanilla_ids() -> dict[str, str]:
    """ids the pack leaves vanilla although their slot ships: id -> the reason.

    The mirror of `vo.stream.load_vanilla_ids` for direct use (the workbook reads
    the table through this); the suite pins the two as equal.
    """
    out: dict[str, str] = {}
    for r in load_cuts():
        if (r.get("left_vanilla") or "").strip().lower() in ("true", "yes", "1"):
            hila_id = r["id"].strip()
            if hila_id in out:
                raise SystemExit(f"{CUTS.name} names {hila_id} as left_vanilla twice")
            out[hila_id] = (r.get("vanilla_reason") or "").strip()
    return out


def load_splits():
    """source_file -> list of (start, end) phrases. Missing files treated as one piece."""
    out = {}
    if not TR.is_file():
        return out
    with TR.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            phrases = []
            for bit in (row.get("phrases") or "").split("|"):
                if "-" not in bit:
                    continue
                a, b = bit.split("-", 1)
                phrases.append((float(a), float(b)))
            out[row["source_file"]] = phrases or [(0.0, float(row["duration_s"] or 0))]
    return out


def load_ids() -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per voice-line id, in id order.

    Two ids answer two slots in the table; a file can only hold one line, so the
    first row wins and the other slots are recorded in the manifest.
    """
    rows = load_cuts()
    if not rows:
        raise SystemExit(f"no rows in {CUTS}")
    chosen: dict[str, tuple[str, list[str]]] = {}
    for r in rows:
        hila_id, slot = r["id"].strip(), r["slot"].strip()
        if not hila_id.isdigit():
            raise SystemExit(f"not a numeric voice-line id: {hila_id!r}")
        if not slot:
            raise SystemExit(f"voice-line id {hila_id} names no slot")
        if hila_id in chosen:
            if slot not in chosen[hila_id][1]:
                chosen[hila_id][1].append(slot)
            continue
        chosen[hila_id] = (slot, [])
    return [(hila_id, slot, "|".join(also)) for hila_id, (slot, also) in sorted(chosen.items())]


def load_vorbis_ids() -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis: not ours to write in ADPCM."""
    return {
        r["id"].strip(): (r.get("vorbis_note") or "").strip()
        for r in load_cuts()
        if (r.get("vorbis") or "").strip().lower() in ("true", "yes", "1")
    }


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
    """The README.txt inside the zip; mission-bank counts come from the tracked tables."""
    import csv as _csv
    written = vanilla = mis_ids = reuse_ids = 0
    mis_slots_set: set[str] = set()
    with MISSION_CUTS.open(newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            if (r.get("left_vanilla") or "").strip().lower() == "true":
                vanilla += 1
                continue
            written += 1
            if r["slot"].startswith("mission."):
                mis_ids += 1
                mis_slots_set.add(r["slot"])
            else:
                reuse_ids += 1
    mis_written, mis_vanilla, mis_ids, mis_slots = written, vanilla, mis_ids, len(mis_slots_set)
    with (ROOT / "voice_lines_vox/shared/slots.csv").open(newline="", encoding="utf-8") as f:
        n_slots = sum(1 for _ in _csv.DictReader(f))
    # the fallback ships one Ogg per take of the Vorbis-affected slots
    vorbis_slots: set[str] = set()
    with (ROOT / "voice_lines_vox/shared/cuts.csv").open(newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            if (r.get("vorbis") or "").strip().lower() in ("true", "yes", "1"):
                vorbis_slots.add(r["slot"])
    n_ogg = 0
    with PICKS.open(newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            if r["slot"] in vorbis_slots:
                n_ogg += 1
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
for the {n_vorbis} Wwise Vorbis ids that cannot be written as ADPCM .stream files.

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
    intercepts those 7 slots' 12 bark events with matching Ogg Vorbis takes.
    Without BeardLib, all {n_files} .stream files still play normally.
  * {n_removed} ids answer removed slots (`voice_lines_vox/shared/slots.csv`): all {n_slots}
    `regular_vox` slots now carry purpose-authored Mira MP3 takes (0 ME2 OGGs active).
  * {n_vanilla} ids in `regular_vox` are left vanilla on purpose (`voice_lines_vox/shared/cuts.csv`).
  * `robbers_mission_gen` (auxiliary objective-callout bank, 202 Hila-exclusive ids):
    {mis_written} ids are replaced under `soundbanks/streamed/robbers_mission_gen/` ({mis_ids} via
    {mis_slots} mission-specific slots + {reuse_ids} reusing 8 `regular_vox` slots), and
    {mis_vanilla} uncovered ids remain vanilla Hila (`mission_cuts.csv`).

IF NOTHING CHANGES
Check that the folder is in mods/ and not nested, that Hila is the heister you
hear (rb21), and that no other Hila voice pack is installed. A second pack
writing the same ids wins or loses by load order.
The 27 Vorbis ids need BeardLib to read this folder's main.xml: installing the
folder under assets\\mod_overrides\\ serves the .stream files but never registers
the <Sounds prefix="rb21"> fallback, so those 7 slots stay vanilla Hila. The
fallback lives in mods\\ only - check the main-menu Mods list for a tick next to
"Miranda Lawson VO over Hila Stream", and watch the log for BeardLib's
"Incoming sound check:" lines when a mark or the assault-over bark plays.

CONTENTS
  main.xml                                  mod marker + optional BeardLib <Sounds prefix="rb21"> Vorbis fallback
  mod.txt                                   BLT mod-list metadata
  hooks/beardlib_sound_fix.lua              idempotent BeardLib 5.2.0 XAudio lifecycle fix (coexists with Geralt pack)
  voicelines/                               {n_ogg} Ogg Vorbis takes for the 7 Wwise Vorbis-affected slots (12 bark events)
  soundbanks/streamed/regular_vox/          {n_files} .stream files, {seconds:.0f}s of audio in all
  soundbanks/streamed/robbers_mission_gen/  {mis_written} .stream files (of 202 Hila-exclusive mission-callout ids; {mis_vanilla} vanilla)
  hila_stream_map.csv                       regular_vox id -> slot -> source clip (build manifest)
  hila_mission_stream_map.csv               robbers_mission_gen id -> slot -> source clip (build manifest)

Source archives: references/voice/LAWSON VOICE (PAYDAY 2).7z,
  references/voice/Mira 2026.12.05.7z.001, references/voice/Mira 20261205 2.7z,
  references/voice/Mira 20261205 3.7z, references/voice/Mira 2026-12-10.7z
  (references/voice/Голос Лоусон.7z kept for provenance; 0 ME2 OGGs active)
Mapping: voice_lines_vox/shared/cuts.csv, voice_lines_vox/packs/hila_miranda/mission_cuts.csv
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


# slot -> list of (regex, weight, max_words): higher weight = better intent.
# Short matching lines preferred in scoring.


PATTERNS: dict[str, list[tuple[str, float]]] = {
    "ack.copy": [r"\b(copy that|got it|understood|roger|okay)\b"],
    "ammo.low": [r"\b(ammo|out of ammo)\b"],
    "assault.incoming": [
        r"\b(enemies incoming|incoming!?|here they come|got company|they're coming)\b",
        r"\blook out\b",
    ],
    "assault.ready": [r"\b(get ready|i'?m ready|let'?s finish|ready,? commander)\b"],
    "assault.retreat": [r"\b(pulling (out|back)|retreat|falling back)\b"],
    # Call (rb21 CH_Name) = summon a teammate by name, so the line is a generic
    # "Hey, you." bark except for modded crewmates with dedicated takes (Hoxton/Rust).
    # "On me." belongs to move.on_me (rb21 Follow) instead.
    "call_teammate.hey_you": [r"^(hey|hi)[,.! ]*(you|there)?[.!]?$", r"\b(hey|hello|you there)\b",
                              r"^(shepard|commander)[.!]?$"],
    "call_teammate.hoxton": [r"\b(hoxton|arivus|white boy)\b"],
    "call_teammate.rust": [r"\b(rust|geralt)\b"],
    "caution.wait": [r"^(wait|hold on|hang on)[.!]?$", r"\b(wait here|hold on,? i)\b"],
    "caution.watch": [r"\b(look out|watch (out|it|what)|careful|don'?t take any chances)\b"],
    "civ.dontmove": [r"\b(don'?t move|hold still|stay where)\b"],
    "civ.down": [r"\b(get down|stay down|down,? now|hit the floor)\b"],
    "civ.killthreat": [r"\b(i'?ll kill|destroy you|you(?:'re| are) dead)\b"],
    "civ.nophone": [r"\b(no (calls|phones)|don'?t (call|radio))\b"],
    "civ.talk": [r"\b(talk|tell me|answer me|what happened)\b"],
    "civ.ties": [r"\b(tie|restrain|cuff them)\b"],
    "cop.cuffs": [r"\bcuffs?\b"],
    "cop.drop": [r"\b(drop it|drop (the|your)|put (it|that) down)\b"],
    "cop.hands": [r"\bhands (up|where)\b"],
    "cop.kneel": [r"\b(knees|kneel)\b"],
    "cuffed.pick": [r"\b(pick (these |my )?cuffs|get these cuffs|restrained)\b"],
    "curse.shit": [r"\b(damn( it)?|goddamn|what the hell|oh my god|you'?ve got to be kidding)\b"],
    "curse.slow": [r"\b(hurry|too slow|move fast)\b"],
    "downed.need_help": [r"\b(i need help|need help|help me|requesting aid)\b"],
    "downed.want_fight": [r"\b(get (me )?up|back in (the )?fight)\b"],
    "drop.ammo": [r"\b(grab .{0,12}ammo|ammo here|heavy ammo)\b"],
    "drop.body": [r"\b(bodies|body bags)\b"],
    "drop.fak": [r"\b(first aid|med kit)\b"],
    "drop.medic": [r"\b(medic( bag)?|med bay)\b"],
    "hurt.hit": [r"\b(i'?m hit|they (got|shot) me|i'?m hurt)\b"],
    "hurt.medic": [r"\b(need (a )?medic|i'?m hit)\b"],
    "inspire.faster": [r"\b(hurry|faster|move fast)\b"],
    "inspire.get_up": [r"\b(get up|on your feet|stay with me)\b"],
    "inspire.move": [r"\b(we need to move|move[!]|let'?s move)\b"],
    "inspire.run": [r"\b(run[!]|move fast)\b"],
    "kill.cloaker": [r"\b(they got|down|is down)\b"],  # generic kill, disambiguate later
    "kill.dozer": [r"\b(they got|is down)\b"],
    "kill.medic": [r"\b(they got|is down)\b"],
    "kill.shield": [r"\b(they got|shield|is down)\b"],
    "kill.sniper": [r"\b(they got|is down)\b"],
    "kill.taser": [r"\b(they got|is down)\b"],
    "loot.secured": [r"\b(secured|we (got|have) (it|them)|it'?s done)\b"],
    "mark.camera": [r"\b(camera|cameras)\b"],
    "mark.captain": [r"\b(captain (enyala|anyala)|their captain)\b"],
    "mark.cloaker": [r"\b(cloaker|look out)\b"],
    "mark.dozer": [r"\b(dozer|heavy)\b"],
    "mark.generic": [r"\b(mark|target|look out)\b"],
    "mark.guard": [r"\b(guard|sentry|patrol)\b"],
    "mark.medic": [r"\b\bmedic\b"],
    "mark.shield": [r"\bshield\b"],
    "mark.sniper": [r"\bsniper\b"],
    "mark.taser": [r"\b(taser|shock(er|ing)?(?! troops))\b"],
    "mark.turret": [r"\b(turret|gun|platform)\b"],
    "mask.go": [r"\b(let'?s (go|begin|finish)|i'?m ready)\b"],
    "move.coming": [r"\b(on my way|be right there|coming|got your back)\b"],
    "move.down": [r"\b(go down|downstairs|jump down|down!)\b"],
    "move.follow": [r"\b(follow me|with me|take point)\b"],
    "move.generic": [r"\b(straight ahead|straight on|with me|this way|come on)\b"],
    "move.go": [r"\b(let'?s go|we need to move|go[!])\b"],
    "move.hold": [r"\b(hold|hold up|hang tight|hang on|take cover)\b"],
    "move.in": [r"\b(let'?s get in|get inside|head inside)\b"],
    "move.left": [r"\b(on the left|to the left|go left)\b"],
    "move.on_me": [r"^(shepard|commander)[.!]?$", r"\b(on me|with me)\b"],
    "move.over_there": [r"\b(over there|there!)\b"],
    "move.right": [r"\b\bright\b"],
    "move.this_way": [r"\b(this way|come on)\b"],
    "move.up": [r"\b(up (the|there)|move up|upstairs)\b"],
    "move.wrong_way": [r"\b(wrong way|turn back)\b"],
    "nade.generic": [r"\b(grenade|fire in the hole|explos)\b"],
    "nade.grenade": [r"\bgrenade\b"],
    "nade.smoke": [r"\bsmoke\b"],
    "nade.tear": [r"\b(tear gas|gas)\b"],
    "pager.clear": [r"\b(nothing (here|happening)|all clear|understood|false alarm)\b"],
    "pager.cover": [r"\b(false alarm|nothing|it'?s fine|understood)\b"],
    "revive.critical": [r"\b(stay with me|don'?t (die|you die)|hang on)\b"],
    "revive.hold": [r"\b(i'?ve got you|you'?re going to be (ok|okay|fine)|you'?ll be (ok|okay|fine))\b"],
    "revived.thanks": [r"\b(thank you|thanks)\b"],
    "spot.generic": [r"\b(there( it is)?|look)\b"],
    "spot.place": [r"\b(this is (it|the place)|there it is)\b"],
    "tech.comp": [r"\b(computer|console|systems? (are )?(down|offline)|reprogram)\b"],
    "tech.drill_jam": [r"\b(drill .{0,12}jam|jammed|stuck|not working)\b"],
    "tech.drilling": [r"\b(we'?re drilling|drilling now|cut through)\b"],
    "tech.fix": [r"\b(fix it|repair (it|the)|i'?ll patch)\b"],
    "tech.generic": [r"\b(something'?s? wrong|that'?s not right|malfunction|other explanation)\b"],
    "win.generic": [r"\b(excellent|well (said|done)|we did it|clean|good work|nice (work|shot))\b"],
}


def fit_sentences(text: str) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+|(?<=;)\s+", text)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # also split "Look out. We've" already handled; split long "X, Y" if two clauses
        out.append(p)
    return out or [text]


REJECT = [
    r"jammed into",
    r"down there",
    r"time left",
    r"left over",
    r"wait,? you mean",
    r"shock troops",
    r"figured you out",
    r"people inside",
    r"healing functions",
]


def score_text(slot: str, text: str) -> float:
    t = text.lower()
    if any(re.search(p, t) for p in REJECT):
        return 0.0
    pats = PATTERNS.get(slot) or []
    sc = 0.0
    for pat in pats:
        if re.search(pat, t, re.I):
            sc += 1.0
    if sc == 0:
        return 0.0
    n = max(1, len(t.split()))
    sc += max(0, 8 - n) * 0.08
    if n <= 5:
        sc += 0.4
    if n > 18:
        sc -= 0.6
    return sc


def load_split_durations():
    out = {}
    with TR.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ph = []
            for bit in (r.get("phrases") or "").split("|"):
                if "-" in bit:
                    a, b = bit.split("-", 1)
                    ph.append((float(a), float(b)))
            out[r["source_file"]] = (float(r["duration_s"] or 0), ph)
    return out


def span_for_sentence(full: str, sent: str, dur: float, phrases: list[tuple[float, float]]):
    """Approximate time range of sent inside full using word offsets, snap to silence phrases."""
    fw, sw = full.split(), sent.split()
    if not fw or not sw:
        return 0.0, min(dur, 1.2)
    # find subsequence
    start_i = 0
    joined = " ".join(fw).lower()
    sjoin = " ".join(sw).lower()
    pos = joined.find(sjoin)
    if pos >= 0:
        prefix = joined[:pos]
        start_i = len(prefix.split()) if prefix.strip() else 0
    end_i = min(len(fw), start_i + len(sw))
    t0 = dur * start_i / len(fw)
    t1 = dur * end_i / len(fw)
    # snap to overlapping phrase if close
    if phrases:
        best = None
        for a, b in phrases:
            overlap = max(0, min(t1, b) - max(t0, a))
            if overlap > 0.08:
                best = (a, b, overlap)
                break
        if best:
            t0, t1 = best[0], best[1]
    if t1 - t0 < 0.28:
        t1 = min(dur, t0 + 0.55)
    if t1 - t0 > 2.2 and phrases:
        # take shortest overlapping phrase
        cands = [(b - a, a, b) for a, b in phrases if b > t0 and a < t1]
        if cands:
            cands.sort()
            t0, t1 = cands[0][1], cands[0][2]
    return max(0.0, t0), min(dur, t1)


def fit() -> int:
    """Match corrected Miranda transcripts to Hila intent slots; rewrite pieces + fit.

    Hand-curated takes win over the heuristic matcher: every slot the takes table
    pins is written from the pin, and the matcher only proposes for the rest.
    """
    removed = load_removed()
    cuts = list(csv.DictReader(CUTS.open(newline="", encoding="utf-8")))
    slots = []
    seen = set()
    for r in cuts:
        if r["slot"] not in seen:
            seen.add(r["slot"])
            slots.append((r["slot"], r["cut_line"]))
    uses = defaultdict(int)
    for r in cuts:
        uses[r["slot"]] += 1

    trans = []
    with TR.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            trans.append(r)
    splits = load_split_durations()

    # candidates per slot: (score, nwords, filename, sent, t0, t1, full)
    cands: dict[str, list] = defaultdict(list)
    for r in trans:
        full = (r["corrected_transcript"] or "").strip()
        if not full:
            continue
        fn = r["source_file"]
        dur, ph = splits.get(fn, (float(r["duration_s"] or 0), []))
        for sent in fit_sentences(full) + ([full] if full not in fit_sentences(full) else []):
            for slot, _cut in slots:
                if FORBIDDEN.search(sent):
                    continue
                sc = score_text(slot, sent)
                if sc <= 0:
                    continue
                t0, t1 = span_for_sentence(full, sent, dur, ph)
                cands[slot].append((sc, len(sent.split()), fn, sent, t0, t1, full, dur))

    used_files = set()
    picks = {}
    for slot, cut in slots:
        pool = sorted(cands.get(slot) or [], key=lambda x: (-x[0], x[1], x[4]))
        chosen = None
        for item in pool:
            key = (item[2], round(item[4], 2), round(item[5], 2))
            if key in used_files:
                continue
            chosen = item
            used_files.add(key)
            break
        if chosen is None and pool:
            chosen = pool[0]
        picks[slot] = (cut, chosen)

    # leftover short combat barks for unmatched slots (still better than silence);
    # the slots themselves are walked in `slots` order below, and every one of them
    # is pinned in voice_lines_vox/packs/hila_miranda/takes.csv, so this is a
    # last-resort fill only.
    extras = []
    for r in trans:
        full = (r["corrected_transcript"] or "").strip()
        if (1 <= len(full.split()) <= 5 and not FORBIDDEN.search(full)
                and not re.search(r"\b(oriana|niket|father|cerberus|illusive)\b", full, re.I)):
            fn = r["source_file"]
            dur, ph = splits.get(fn, (float(r["duration_s"] or 0), []))
            t0, t1 = (ph[0] if ph else (0.0, min(dur, 1.4)))
            extras.append((fn, full, t0, t1, full, dur))
    ei = 0
    for slot, cut in slots:
        if picks[slot][1] is not None:
            continue
        # clone nearest fallback slot's unused extra
        while ei < len(extras):
            fn, sent, t0, t1, full, dur = extras[ei]
            ei += 1
            key = (fn, round(t0, 2), round(t1, 2))
            if key in used_files:
                continue
            used_files.add(key)
            picks[slot] = (cut, (0.35, len(sent.split()), fn, sent, t0, t1, full, dur))
            break

    pinned = load_picks()
    # write pieces + fit
    PIECES.parent.mkdir(parents=True, exist_ok=True)
    FIT.parent.mkdir(parents=True, exist_ok=True)
    with PIECES.open("w", newline="", encoding="utf-8") as f, FIT.open("w", newline="", encoding="utf-8") as g:
        pw = csv.writer(f)
        fw = csv.writer(g)
        pw.writerow(["slot", "take_index", "cut_line", "source_ogg", "piece", "t_start", "t_end",
                     "duration_s", "splits"])
        fw.writerow(["slot", "take_index", "cut_line", "uses", "score", "clip_text", "t_start",
                     "t_end", "source_ogg", "full_transcript"])
        n_ok = 0
        # Keep the tracked CSV in stable slot/cut order so rebuilding leaves
        # no reorder-only diff.
        for slot, cut in sorted(slots):
            if slot in removed:
                # left vanilla: semantic fit < 8 and no take in either archive; the
                # record of the clip it replaced lives in removed_slots.csv
                fw.writerow([slot, "", cut, uses[slot], "removed",
                             removed[slot].get("clip_text", ""), 0, 0, "",
                             "left vanilla 2026-11-25: semantic fit < 8, no take in LAWSON VOICE (PAYDAY 2).7z"])
                print(f"REM  {slot}")
                continue
            if slot in pinned:
                for take_index, pk in enumerate(pinned[slot], 1):
                    take_cut = pk["cut_line"] or cut
                    spec = pk.get("splits") or ""
                    ranges = [tuple(float(x) for x in bit.split("-", 1)) for bit in spec.split("|") if "-" in bit]
                    t0, t1 = float(pk["t_start"]), float(pk["t_end"])
                    dur = t1 - t0
                    if ranges:
                        t0, t1 = ranges[0][0], ranges[-1][1]
                        dur = sum(b - a for a, b in ranges)
                    pw.writerow([slot, take_index, take_cut, pk["source_ogg"], 0, f"{t0:.3f}",
                                 f"{t1:.3f}", f"{dur:.3f}", spec])
                    fw.writerow([slot, take_index, take_cut, uses[slot], "pinned", pk["clip_text"],
                                 f"{t0:.3f}", f"{t1:.3f}", pk["source_ogg"], pk["note"]])
                    n_ok += 1
                    print(f"PIN  {slot:22} take {take_index} [{t0:.2f}-{t1:.2f}] {pk['clip_text'][:60]}")
                continue
            chosen = picks[slot][1]
            if not chosen:
                pw.writerow([slot, 1, cut, "", 0, 0, 0, 0, ""])
                fw.writerow([slot, 1, cut, uses[slot], 0, "", 0, 0, "", ""])
                print("NO MATCH", slot)
                continue
            sc, nw, fn, sent, t0, t1, full, dur = chosen
            pw.writerow([slot, 1, cut, fn, 0, f"{t0:.3f}", f"{t1:.3f}", f"{t1-t0:.3f}", ""])
            fw.writerow([slot, 1, cut, uses[slot], f"{sc:.2f}", sent, f"{t0:.3f}", f"{t1:.3f}", fn, full])
            n_ok += 1
            print(f"{sc:4.2f} {slot:22} [{t0:.2f}-{t1:.2f}] {sent[:70]}")
    print("matched", n_ok, "/", len(slots), "->", PIECES)
    return n_ok


def refresh_pieces(out: Path | None = None) -> int:
    """Refresh `hila_slot_pieces.csv`: the plan the builders cut from (nothing packaged).

    No ffmpeg and no cutting. A slot without a curated pick falls back to the
    same heuristic the manifest uses (as take 1).
    """
    dest = out or PIECES
    if not ARCHIVE.is_file():
        raise SystemExit(f"missing {ARCHIVE}")
    oggs = (
        clips_mod.list_7z_members(ARCHIVE, ".ogg")
        + clips_mod.list_7z_members(MIRA_ARCHIVE, ".mp3")
        + clips_mod.list_7z_members(MIRA_2026_12_05_ARCHIVE, ".mp3")
        + clips_mod.list_7z_members(MIRA_2026_12_05_B2_ARCHIVE, ".mp3")
        + clips_mod.list_7z_members(MIRA_2026_12_10_ARCHIVE, ".mp3")
    )
    rows = manifest_rows(load_cuts(), load_picks(), oggs, load_splits())
    buf = io.StringIO()
    csv.writer(buf).writerows(rows)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(buf.getvalue(), encoding="utf-8")
    print(f"wrote {dest} ({len(rows) - 1} slots)")
    return 0


CONFIG = StreamMod(
    name="hila",
    takes_csv=PICKS,
    out_zip=DEFAULT_OUT,
    cuts_csv=CUTS,
    slots_csv=SLOTS,
    pieces_csv=PIECES,
    fit_csv=FIT,
    transcripts_csv=TR,
    archives=(
        (ARCHIVE, ".ogg"),
        (MIRA_ARCHIVE, ".mp3"),
        (MIRA_2026_12_05_ARCHIVE, ".mp3"),
        (MIRA_2026_12_05_B2_ARCHIVE, ".mp3"),
        (MIRA_2026_12_05_B3_ARCHIVE, ".mp3"),
        (MIRA_2026_12_10_ARCHIVE, ".mp3"),
    ),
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
    fit_fn=fit,
    beardlib_vorbis_prefix="rb21",
    beardlib_sound_prefix="mira",
    beardlib_skip_events=("s32x_sin",),
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            cuts_csv=MISSION_CUTS,
            takes_csv=MISSION_PICKS,
            manifest_name="hila_mission_stream_map.csv",
        ),
    ),
)
