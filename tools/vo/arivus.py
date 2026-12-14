"""Arivus (White) Russian voice over Old Hoxton on the native `.stream` route.

The per-id Hoxton ledger and loose Arivus source takes are the only build inputs.
This mirrors Miranda over Hila: Wwise IMA `.stream` files replace lines by ID,
with the mission bank included and uncovered lines left vanilla.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from .config import ExtraStreamBank, StreamMod  # noqa: E402

SOURCE_DIR = ROOT / "references/voice/Arivus"
LEDGER = ROOT / "voice_lines_vox/big_table_hoxton.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.zip"

INSTALL = "Arivus VO over Old Hoxton"
BANK = "soundbanks/streamed/regular_vox"
ZIP_DATE = (2020, 1, 1, 0, 0, 0)


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float,
           n_removed: int, n_vanilla: int) -> str:
    return f"""Arivus VO over Old Hoxton - PAYDAY 2 Voice Pack
================================================

Replaces Old Hoxton's (`rb5`) supported voice-line IDs with Arivus (White)
Russian takes using the game's native Wwise `.stream` route. No BeardLib or
Lua is required. Uncovered and intentionally unaddressable lines stay vanilla.

Install
-------
Extract this folder into `PAYDAY 2/mods/` so that
`PAYDAY 2/mods/{INSTALL}/soundbanks/streamed/regular_vox/` exists. SuperBLT is
required to serve the mod files. Do not install an older BeardLib version of
this pack at the same time.

Coverage
--------
  - {n_files} regular_vox streams written from {n_ids} Hoxton IDs ({seconds:.0f}s total audio).
  - 199 of 472 `robbers_mission_gen` IDs written from the Hoxton mission bank.
  - {n_vanilla} regular_vox IDs and 273 mission-bank IDs remain vanilla: ambiguous,
    unmapped, or otherwise not supported by the recorded take set.
  - {n_removed} removed slots and {n_vorbis} Wwise Vorbis IDs are present in this ledger.
  - 10 recorded event groups have no corresponding numeric ID, and two
    event-less `drop.body` takes are intentionally unshipped; those lines remain vanilla.

The game plays a `.stream` file by its numeric ID. There are no event redirects
or heister-switch scoping: this pack replaces only the explicit IDs in the two
shared banks, as listed in the maps inside the folder. If the game reuses one of
those numeric IDs for another speaker, that reuse will hear the replacement too.

Uninstall
---------
Delete `{INSTALL}` from `PAYDAY 2/mods/`.

Build
-----
`python3 tools/build_vo_mod.py --mod arivus` (requires `references/voice/Arivus/`).
"""


def mod_txt() -> str:
    return json.dumps({
        "name": INSTALL,
        "description": "Arivus (White) Russian voice replacement for Old Hoxton using native id-keyed Wwise .stream files.",
        "author": "universal-modder",
        "version": "1.0.0",
        "blt_version": 2,
        "priority": 0,
    }, ensure_ascii=False, indent=2) + "\n"


def main_xml() -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mod name="{INSTALL}" version="1.0">\n'
        "  <!-- Native soundbank overrides; BLT serves the files and the game reads them by ID. -->\n"
        "</mod>\n"
    )


def load_ids():
    """Expose the same convenience loader as the other stream mod modules."""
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
    ledger_csv=LEDGER,
    takes_csv=LEDGER,
    out_zip=DEFAULT_OUT,
    source_dir=SOURCE_DIR,
    install=INSTALL,
    bank=BANK,
    id_column="hoxton_id",
    manifest_name="arivus_hoxton_stream_map.csv",
    zip_date=ZIP_DATE,
    target_peak_dbfs=-0.5,
    removed_note="removed slot (no supported Hoxton ID)",
    vanilla_note="left vanilla",
    render_readme=readme,
    render_mod_txt=mod_txt,
    render_main_xml=main_xml,
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="arivus_hoxton_mission_stream_map.csv",
        ),
    ),
    language="ru",
)
