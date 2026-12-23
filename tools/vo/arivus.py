"""Arivus (White) Russian voice over Old Hoxton: paths and stream-pack text.

The Arivus voice uses the same id-keyed Wwise `.stream` route as Miranda over
Hila. The Hoxton ledger assigns each numeric voice-line id to a curated Arivus
take; this module supplies the paths and install text to the generic stream
backend, plus `rb5`-scoped BeardLib event redirects for events a numeric file
cannot serve:

* `VORBIS_EVENTS`: Old Hoxton has takes for these, but the shipped banks stream
  some or all of his ids there as Wwise Vorbis (`0x40001`), so an ADPCM `.stream`
  under such an id is silent in game. The list is pinned to the banks by
  `tests/test_vo_beardlib_pack.py`;
* `f21w_sin` / `f21ab_sin` (calling Rust / Hila over): the same defect, but the
  redirect plays only the name takes;
* `g92` (picking up a Gage package): its only two ids are shared with `r01x_sin`,
  the affirmative reply, so the file cannot fit both events.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]

from .config import ExtraStreamBank, StreamEventRedirect, StreamMod  # noqa: E402

SOURCE_DIR = ROOT / "references/voice/Arivus"
LEDGER = ROOT / "voice_lines_vox/voices.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.7z"

INSTALL = "Arivus VO over Old Hoxton"
BANK = "soundbanks/streamed/regular_vox"
ZIP_DATE = (2026, 12, 14, 0, 0, 0)

#: The voice is on both sides of the camera, or only heard from other players' view
#: (`third`) / the local player's (`first`): a redirect must not add a line where the
#: bank has none, nor replace a side whose `.stream` files already play.
ANY, THIRD, FIRST = ("rb5",), ("rb5", "third"), ("rb5", "first")
MISSION_BANK = "robbers_mission_gen"
_TEAMMATES = ("a", "aa", "ab", "ac", "b", "c", "d", "l", "m", "n", "o", "p", "q", "r", "s",
              "t", "u", "v", "w", "x", "y", "z")

#: (event, take-pool bank, switches): every voiced Hoxton event with a silent Vorbis side.
VORBIS_EVENTS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("d02x_sin", "", ANY),
    *((f"f13{who}_sin", "", ANY) for who in _TEAMMATES),
    # w and ab have name takes of their own: see NAMED_REDIRECTS
    *((f"f21{who}_sin", "", ANY) for who in _TEAMMATES if who not in ("w", "ab")),
    *((event, "", ANY) for event in ("f30x_any", "f31x_any", "f32x_any", "f33x_any", "f34x_any",
                                     "g26", "g27", "g80x_plu", "g81x_plu")),
    *((event, "", THIRD) for event in ("g40x_any", "g50", "g70", "s09c")),
    *((event, MISSION_BANK, THIRD) for event in ("p05", "p22", "p23")),
    *((event, MISSION_BANK, ANY) for event in (
        "p47", "v01", "v03", "v04", "v06", "v07", "v08", "v10", "v11", "v15", "v16", "v18",
        "v22", "v23", "v24", "v25", "v26", "v27", "v28", "v32", "v33", "v35", "v38", "v41",
        "v44", "v47", "v50", "v51", "v52", "v53", "v57")),
    ("v45", MISSION_BANK, FIRST),
)

#: event -> the `group_id` of the only takes that fit it
NAMED_REDIRECTS = (
    ("f21ab_sin", "arivus_call_miranda"),
    ("f21w_sin", "arivus_call_geralt"),
    ("g92", "arivus_gage_found"),
)


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float,
           n_removed: int, n_vanilla: int) -> str:
    """Install/build notes for the pure id-keyed stream pack."""
    from . import ledger
    mission_rows = [
        r for r in ledger.read_ledger(LEDGER)
        if r["heister"] == "Hoxton" and r["bank"] == "robbers_mission_gen" and r["kind"] == "id"
    ]
    # one row per id x event: count the ids, not the rows
    mission_ids = len({r["stream_id"] for r in mission_rows})
    mission_written = len({r["stream_id"] for r in mission_rows
                           if r["state"] == "shipped (.stream, mission bank)"})
    mission_silent = mission_ids - mission_written
    total_silent = n_vanilla + n_removed + mission_silent
    return f"""{INSTALL}

WHAT IT IS
Replaces Old Hoxton's (`rb5`) supported Russian voice lines with purpose-authored
Arivus (White) recordings and silences every unvoiced ID with a tiny (~46 ms)
deterministic silent Wwise IMA ADPCM `.stream` stub (D168) so vanilla English
Hoxton never leaks through. The pack writes {n_ids} `.stream` files into
`soundbanks/streamed/regular_vox/` ({n_files} voiced + {n_vanilla + n_removed} silent)
and {mission_ids} into `soundbanks/streamed/robbers_mission_gen/` ({mission_written} voiced
+ {mission_silent} silent). Each file is named for the game's numeric voice-line ID.

{len(NAMED_REDIRECTS) + len(VORBIS_EVENTS)} events play through BeardLib instead, for Old Hoxton (`rb5`) only:
  * calling Rust over  (`f21w_sin`)  -> "Геральт!"
  * calling Hila over  (`f21ab_sin`) -> "Миранда!"
  * picking up a Gage package (`g92`) -> "Нашёл!" / "Нашли!"
  * calling the other heisters over, asking for help with handcuffs, enemy
    spotting, smoke, assault warnings, asking for ammo or a medic bag, cable
    ties, civilians, a jammed drill, and the heist callouts (`v..`): the game
    streams these lines as Wwise Vorbis, so a numeric file would be silent

REQUIRES
SuperBLT (or another BLT build that loads soundbank stream overrides), and
BeardLib 5.x for the events above. Without BeardLib the `.stream` files still
play, but most of those events are silent and a Gage package gets the generic
"Да." / "Ага." reply.

INSTALL
  1. Close PAYDAY 2.
  2. Copy the whole `{INSTALL}` folder into `PAYDAY 2/mods/`
     (not `assets/mod_overrides/`), replacing any older copy.
  3. Start the game and play as Old Hoxton, or with him as an AI/co-op teammate.

COVERAGE
  * {n_files} of {n_ids} regular-voice IDs have Arivus audio assigned.
  * {mission_written} of {mission_ids} `robbers_mission_gen` IDs use curated
    Arivus takes.
  * {total_silent} IDs ({n_vanilla + n_removed} regular + {mission_silent} mission) have
    no assigned take (including unvoiced events such as `g13|g17` pending a dedicated
    recording) and ship a deterministic 2,048-frame (~46.4 ms) silent `.stream` stub
    instead of vanilla audio.

The shipped clips are cut from `references/voice/Arivus/` and encoded as mono,
44.1 kHz Wwise IMA ADPCM. The Hoxton ledger is the build input and records the
per-ID take assignment and trim window. The regular-voice manifest is
`hoxton_stream_map.csv`; the mission-bank manifest is `hoxton_mission_stream_map.csv`.

UNINSTALL
Delete `{INSTALL}` from `PAYDAY 2/mods/`.

BUILD
`python3 tools/build_vo_mod.py --mod arivus`
"""


def mod_txt() -> str:
    return (
        "{\n"
        f'  "name": "{INSTALL}",\n'
        '  "description": "Arivus (White) Russian voice replacement for Old Hoxton; '
        'numeric-id Wwise .stream files + BeardLib event redirects.",\n'
        '  "author": "universal-modder",\n'
        '  "version": "1.2.0",\n'
        '  "blt_version": 2\n'
        "}\n"
    )


def main_xml() -> str:
    """Plain BLT marker; the backend writes the shipped `main.xml` with the redirects."""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mod name="{escape(INSTALL)}" version="1.0">\n'
        "  <!-- The soundbanks/ folders replace voice lines by numeric ID. -->\n"
        "</mod>\n"
    )


def load_ids():
    from . import stream
    return stream.load_ids(CONFIG)


def load_vorbis_ids():
    from . import stream
    return stream.load_vorbis_ids(CONFIG)


def load_vanilla_ids():
    from . import stream
    return stream.load_vanilla_ids(CONFIG)


def load_removed():
    from . import stream
    return stream.load_removed(CONFIG)


def load_picks():
    from . import stream
    return stream.load_picks(CONFIG)


CONFIG = StreamMod(
    name="arivus",
    heister="Hoxton",
    ledger_csv=LEDGER,
    takes_csv=LEDGER,
    out_zip=DEFAULT_OUT,
    source_dir=SOURCE_DIR,
    install=INSTALL,
    bank=BANK,
    id_column="hoxton_id",
    manifest_name="hoxton_stream_map.csv",
    zip_date=ZIP_DATE,
    target_peak_dbfs=-1.5,
    removed_note="removed: no assigned Arivus take",
    vanilla_note="left vanilla",
    render_readme=readme,
    render_mod_txt=mod_txt,
    render_main_xml=main_xml,
    beardlib_vorbis_prefix="rb5",
    beardlib_sound_prefix="arivus",
    beardlib_event_redirects=tuple(
        StreamEventRedirect(event=event, target_events="", group_id=group,
                            prefixes=("rb5",), target_group=group)
        for event, group in NAMED_REDIRECTS
    ) + tuple(
        StreamEventRedirect(event=event, target_events=event, group_id="",
                            prefixes=prefixes, bank=bank)
        for event, bank, prefixes in VORBIS_EVENTS
    ),
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="hoxton_mission_stream_map.csv",
        ),
    ),
    language="ru",
    silence_unvoiced=True,
)
