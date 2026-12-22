"""Miranda Lawson's voice over Hila: takes, cut pools, renderers.

Everything in this module is Hila's own: the heart of her two-bank ledger, her
Vorbis ids, the pools left vanilla for her, and the README/mod.txt/main.xml text of her
pack. The `.stream` backend in `vo.stream` does the cutting and packaging from `CONFIG`
without knowing whose voice it is. `voice_lines_vox/voices.csv` is the one tracked VO
table; every pool is keyed by its cut line (D179), and the words a row carries come
from that table, never from a name kept beside it here.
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
from .ledger import parse_splits

#: purpose-authored Mira takes (TTS); one file per take, named from its clip text.
#: The five recording archives were unpacked into this one folder and deleted
#: on 2026-12-13 (one folder per character; the builds read the loose files).
MIRA_DIR = ROOT / "references/voice/Miranda"
#: auxiliary mission-callout bank (`robbers_mission_gen`, 202 Hila-exclusive IDs). D151: `packs/`
#: is gone; the ledger carries both banks' takes, told apart by their `bank` column
LEDGER = ROOT / "voice_lines_vox/voices.csv"
#: the leftover `hila_slot_pieces.csv` write target (build scratch; nothing tracked)
PIECES = ROOT / "build/vo/hila_slot_pieces.csv"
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



def load_cuts():
    """Hila's per-id sheet record, projected from the ledger.

    This reads the `regular_vox` id rows and projects the columns the manifest and tests need:
    `id`, `pool_key`, `event_ids`, `hila_speech` (`community_line`), `cut_line`,
    `words`, and `vorbis` (derived from `state`: the hybrid-fallback rows).
    The table is one row per ``id x event``; this projection is per id, so an
    id's rows join into one record with its events (file order).
    """
    rows = ledger.rows_of(CONFIG)
    index: dict[str, dict] = {}
    for r in rows:
        if r["bank"] != ledger.bank_of(CONFIG.bank) or r["kind"] != "id":
            continue
        line_id = r["stream_id"]
        rec = index.get(line_id)
        if rec is None:
            index[line_id] = {
                "id": line_id,
                "hila_speech": r["community_line"],
                "pool_key": ledger.pool_key(r),
                "event_ids": r["event_ids"],
                "cut_line": r["cut_line"],
                "words": str(len(r["cut_line"].split())),
                "vorbis": "true" if ledger.is_vorbis(r) else "false",
            }
        else:
            joined = "|".join(dict.fromkeys(
                e for e in f"{rec['event_ids']}|{r['event_ids']}".split("|") if e))
            rec["event_ids"] = joined
            rec["pool_key"] = joined
    return list(index.values())


def load_picks(rows: list[dict[str, str]] | None = None) -> dict[str, list[dict]]:
    """Hila's takes as pool_key -> takes, read from the ledger."""
    rows = ledger.rows_of(CONFIG) if rows is None else rows
    by_pool = ledger.pools([r for r in rows if r["bank"] == ledger.bank_of(CONFIG.bank)])
    for pk, take_list in by_pool.items():
        for row in take_list:
            for col in ("cut_line", "clip_text"):
                if FORBIDDEN.search(row.get(col) or ""):
                    raise ValueError(
                        f"forbidden phrase in Miranda take {pk!r} ({col}): {row.get(col)!r}"
                    )
    return by_pool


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


def pick_piece_for_slot(pool_key, hint, oggs, splits, used_keys):
    """Pick a short first phrase for a pool nobody curated: hint tokens, else any piece.

    Pools are keyed by their cut line, so no scene ranking applies here; the choice is
    deterministic and the manifest records which file it resolved to.
    """
    pool = []
    toks = tokens_from_hint(hint)
    for _size, base, path in oggs:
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
        for _size, _base, path in oggs:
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

    Columns: pool_key, take index, cut line, source ogg, piece index, window, duration
    and the phrase splits.
    """
    pool_piece = {}
    pool_file = {}
    used: set[str] = set()
    removed = load_removed()
    picks = {k: p for k, p in picks.items() if k not in removed}
    by_base = {base: path for _size, base, path in oggs}
    for pk in sorted(picks):
        for take_index, pk_row in enumerate(picks[pk], 1):
            base = pk_row["source_ogg"]
            path = by_base.get(base)
            if path is None:
                print(f"WARN pick source not in archive: {pk} take {take_index} -> {base}")
                continue
            ranges = parse_splits(pk_row.get("splits", ""))
            if ranges:
                pool_piece[(pk, take_index)] = (path, 0, ranges[0][0], ranges[-1][1])
            else:
                pool_piece[(pk, take_index)] = (path, 0, float(pk_row["t_start"]), float(pk_row["t_end"]))
            pool_file[pk] = path
            used.add(path)
    for row in rows:
        pk = row["pool_key"]
        if not pk or pk in removed:
            continue  # event-less ids ship by number alone; they have no piece row
        # A per-id claim joins its events; the real pools are those events.
        for ev in pk.split("|"):
            if ev in removed or ev in pool_file:
                continue
            (path, idx, a, b), _score = pick_piece_for_slot(ev, "", oggs, splits, used)
            pool_piece[(ev, 1)] = (path, idx, a, b)
            pool_file[ev] = path
    cut_line: dict[str, str] = {}
    for row in rows:
        cut_line.setdefault(row["pool_key"], row["cut_line"])
    out = [["pool_key", "take_index", "cut_line", "source_ogg", "piece", "t_start", "t_end",
            "duration_s", "splits"]]
    for pk, take_index in sorted(pool_piece):
        path, idx, a, b = pool_piece[(pk, take_index)]
        cut = cut_line.get(pk, "")
        takes = picks.get(pk) or []
        pk_row = takes[take_index - 1] if take_index - 1 < len(takes) else None
        if pk_row and pk_row.get("cut_line"):
            cut = pk_row["cut_line"]
        ranges = parse_splits(pk_row.get("splits", "")) if pk_row else []
        heard = sum(e - s_ for s_, e in ranges) if ranges else (b - a if b is not None else 0.0)
        b_str = f"{b:.3f}" if b is not None else ""
        out.append([pk, take_index, cut, Path(path).name, idx, f"{a:.3f}", b_str,
                    f"{heard:.3f}", pk_row.get("splits", "") if pk_row else ""])
    return out


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float, n_removed: int,
           n_vanilla: int) -> str:
    """The README.txt inside the zip, derived directly from `voices.csv`."""
    from . import ledger as _ledger

    rows = _ledger.rows_of(CONFIG)
    primary = [r for r in rows if r["bank"] == _ledger.bank_of(CONFIG.bank)]
    n_pools = len({_ledger.pool_key(r) for r in primary if _ledger.pool_key(r)})
    pools = _ledger.pools(primary)
    mission = [r for r in rows
               if r["bank"] == _ledger.bank_of(CONFIG.extra_banks[0].bank)
               and r["kind"] == "id"] if CONFIG.extra_banks else []
    mis_written = sum(1 for r in mission if r["state"] != "left vanilla (unwritten)")
    mis_vanilla = len(mission) - mis_written
    regular_pools = set(pools)
    mis_ids = sum(1 for r in mission
                  if r["state"] != "left vanilla (unwritten)"
                  and _ledger.pool_key(r) not in regular_pools)
    mis_pools = len({_ledger.pool_key(r) for r in mission
                     if r["state"] != "left vanilla (unwritten)"
                     and _ledger.pool_key(r) not in regular_pools})
    reuse_ids = mis_written - mis_ids
    reuse_pools = len({_ledger.pool_key(r) for r in mission
                       if r["state"] != "left vanilla (unwritten)"
                       and _ledger.pool_key(r) in regular_pools})
    hybrid_rows = [r for r in primary
                   if r["kind"] == "id" and _ledger.route_of(r) == "hybrid"]
    vorbis_groups = sorted({r["group_id"] for r in hybrid_rows if r["group_id"]})
    scoped = CONFIG.beardlib_event_redirects
    fallback_keys = list(vorbis_groups) + [r.group_id for r in scoped]
    # OGG count mirrors the builder: per hybrid group, the deduped union of the
    # event pools its rows answer; per scoped redirect, its resolved takes.
    n_ogg = 0
    for gid in vorbis_groups:
        ev_keys = {_ledger.pool_key(r) for r in hybrid_rows if r["group_id"] == gid}
        specs = {(t["source_file"], t["t_start"], t["t_end"], t.get("splits", ""))
                 for k in ev_keys for t in pools.get(k, [])}
        n_ogg += len(specs)
    for redir in scoped:
        if redir.target_group:
            n_ogg += len({(r["source_file"], r["t_start"], r["t_end"], r.get("splits", ""))
                          for r in primary
                          if r["group_id"] == redir.target_group and r["source_file"]})
        elif redir.target_events in pools:
            n_ogg += len(pools[redir.target_events])
    skip_events = set(CONFIG.beardlib_skip_events)
    vorbis_events = {
        ev for r in hybrid_rows for ev in r["event_ids"].split("|")
        if ev and ev not in skip_events
    }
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
    intercepts those {len(vorbis_groups)} Vorbis groups' {len(vorbis_events)} bark events with matching Ogg Vorbis takes.
    A separate strict rb21+assault redirect sends f48x_any to mira_move_hold (hold-position takes) without
    changing f03a_sin/f03a_plu, f48x_any control, or any other heister's numeric .stream route.
    Without BeardLib, all {n_files} .stream files still play normally, but that scoped
    assault exception is not active.
  * {n_removed} ids are left unwritten by removal rule (`voice_lines_vox/voices.csv`): all {n_pools}
    `regular_vox` take pools carry purpose-authored Mira MP3 takes (0 ME2 OGGs active).
  * {n_vanilla} ids in `regular_vox` are left vanilla on purpose (`voice_lines_vox/voices.csv`).
  * `robbers_mission_gen` (auxiliary objective-callout bank, {len(mission)} Hila-exclusive ids):
    {mis_written} ids are replaced under `soundbanks/streamed/robbers_mission_gen/` ({mis_ids} across
    {mis_pools} mission-specific pools + {reuse_ids} reusing {reuse_pools} `regular_vox` pools), and
    {mis_vanilla} uncovered ids remain vanilla Hila (`voice_lines_vox/voices.csv`).

IF NOTHING CHANGES
Check that the folder is in mods/ and not nested, that Hila is the heister you
hear (rb21), and that no other Hila voice pack is installed. A second pack
writing the same ids wins or loses by load order.
The {n_vorbis} Vorbis ids and the scoped f48x_any assault correction need BeardLib to read
this folder's main.xml: installing the folder under assets\\mod_overrides\\ serves
the .stream files but never registers the <Sounds prefix="rb21"> fallback, so those
{len(vorbis_groups)} Vorbis groups stay vanilla Hila and f48x_any keeps its direct routes. The
fallback lives in mods\\ only - check the main-menu Mods list for a tick next to
"Miranda Lawson VO over Hila Stream", and watch the log for BeardLib's
"Incoming sound check:" lines when a mark or the assault-over bark plays.

CONTENTS
  main.xml                                  mod marker + BeardLib Vorbis fallback and strict scoped redirects
  mod.txt                                   BLT mod-list metadata
  hooks/beardlib_sound_fix.lua              idempotent BeardLib 5.2.0 XAudio lifecycle fix (coexists with Geralt pack)
  voicelines/                               {n_ogg} Ogg Vorbis takes for {len(fallback_keys)} fallback groups ({n_redirects} bark events)
  soundbanks/streamed/regular_vox/          {n_files} .stream files, {seconds:.0f}s of audio in all
  soundbanks/streamed/robbers_mission_gen/  {mis_written} .stream files (of {len(mission)} Hila-exclusive mission-callout ids; {mis_vanilla} vanilla)
  hila_stream_map.csv                       regular_vox id -> event_ids -> intent_gloss -> source clip (build manifest)
  hila_mission_stream_map.csv               robbers_mission_gen id -> event_ids -> intent_gloss -> source clip (build manifest)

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

    No ffmpeg and no cutting. A pool without a curated take falls back to the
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
        StreamEventRedirect(event="f48x_any", target_events="", group_id="mira_move_hold",
                            prefixes=("rb21", "assault"), target_group="mira_move_hold"),
    ),
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="hila_mission_stream_map.csv",
        ),
    ),
)
