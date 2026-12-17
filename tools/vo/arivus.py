"""Arivus (White) Russian voice over Old Hoxton: paths and stream-pack text.

The Arivus voice uses the same id-keyed Wwise `.stream` route as Miranda over
Hila. The Hoxton ledger assigns each numeric voice-line id to a curated Arivus
take; this module supplies only the paths and install text to the generic stream
backend.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]

from .config import ExtraStreamBank, StreamMod  # noqa: E402

SOURCE_DIR = ROOT / "references/voice/Arivus"
#: D158: one table for every heister; the mod reads only `heister="Hoxton"` rows
LEDGER = ROOT / "voice_lines_vox/voices.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.7z"

INSTALL = "Arivus VO over Old Hoxton"
BANK = "soundbanks/streamed/regular_vox"
ZIP_DATE = (2026, 12, 14, 0, 0, 0)


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float,
           n_removed: int, n_vanilla: int) -> str:
    """Install/build notes for the pure id-keyed stream pack."""
    mission_ids = 472
    mission_written = 199
    mission_vanilla = mission_ids - mission_written
    return f"""{INSTALL}

WHAT IT IS
Replaces Old Hoxton's (`rb5`) supported Russian voice lines with purpose-authored
Arivus (White) recordings. The pack writes {n_files} Wwise IMA ADPCM `.stream`
files into `soundbanks/streamed/regular_vox/` and {mission_written} into
`soundbanks/streamed/robbers_mission_gen/`. Each file is named for the game's
numeric voice-line ID; no event redirects or audio hooks are used.

REQUIRES
SuperBLT (or another BLT build that loads soundbank stream overrides). BeardLib
is not required.

INSTALL
  1. Close PAYDAY 2.
  2. Copy the whole `{INSTALL}` folder into `PAYDAY 2/mods/`.
  3. Start the game and play as Old Hoxton, or with him as an AI/co-op teammate.

COVERAGE
  * {n_files} of {n_ids} regular-voice IDs have Arivus audio assigned.
  * {mission_written} of {mission_ids} `robbers_mission_gen` IDs use the same
    curated slot takes; {mission_vanilla} mission-bank IDs stay vanilla.
  * {n_vanilla} regular-voice IDs stay vanilla because they are unclassified,
    have no assigned take, or are intentionally excluded from replacement.
  * {n_removed} IDs answer removed slots; no slots are removed by this pack.
  * {n_vorbis} IDs are marked as Wwise Vorbis and left to the vanilla bank.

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
        'numeric-id Wwise .stream files, no BeardLib required.",\n'
        '  "author": "universal-modder",\n'
        '  "version": "1.0.0",\n'
        '  "blt_version": 2\n'
        "}\n"
    )


def main_xml() -> str:
    """BLT mod marker; the stream soundbanks are the complete runtime payload."""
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
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="hoxton_mission_stream_map.csv",
        ),
    ),
    language="ru",
)
