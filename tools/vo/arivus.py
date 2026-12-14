"""Arivus (White) Russian voice over Old Hoxton: id-keyed `.stream` route.

This mod is built the same way as Miranda over Hila (`tools/vo/hila.py`): one Wwise
IMA ADPCM `.stream` file per Old Hoxton voice-line id, written into
`soundbanks/streamed/regular_vox/` (and `robbers_mission_gen/`) under Hoxton's own
ids, so the game plays Arivus's Russian clips by id with no event table, no BeardLib
event redirects and no Lua. The take pools live in the ledger (`big_table_hoxton.csv`):
each `kind=slot`/`callout` row carries a source recording (loose under `references/voice/Arivus/`)
and its trim window, and each `kind=id` row names the slot (`category`) and the take
(`take_index`) it deals. The `.stream` backend in `vo.stream` does the cutting and
packaging from `CONFIG` without knowing whose voice it is.

Old Hoxton's vanilla bank streams no ids as Wwise Vorbis (every Hoxton id row is
`vorbis=false`), so there is no hybrid `<Sounds>` Ogg Vorbis fallback — the `.stream`
files stand alone, like Hila's 860 non-hybrid ids.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from . import ledger
from .config import ExtraStreamBank, StreamMod

#: the purpose-authored takes, loose under references/voice/Arivus (the recording
#: archives were unpacked here and deleted on 2026-12-13; one folder per character)
SOURCE_DIR = ROOT / "references/voice/Arivus"
LEDGER = ROOT / "voice_lines_vox/big_table_hoxton.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.zip"

MOD_FOLDER = "Arivus VO over Old Hoxton Stream"
MOD_NAME = "Arivus VO over Old Hoxton Stream"
BANK = "soundbanks/streamed/regular_vox"
ZIP_DATE = (2026, 12, 13, 0, 0, 0)


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float, n_removed: int,
           n_vanilla: int) -> str:
    """The README.txt inside the zip (counts come from the ledger, like Hila's)."""
    rows = ledger.read_ledger(CONFIG.ledger_csv)
    mission = [r for r in rows
               if r["bank"] == ledger.bank_of(CONFIG.extra_banks[0].bank)
               and r["kind"] == "id"]
    mis_written = sum(1 for r in mission if r["state"] != "left vanilla (unwritten)")
    mis_vanilla = len(mission) - mis_written
    return f"""\
{MOD_NAME}

WHAT IT IS
Old Hoxton's (rb5) voice lines, replaced by Arivus (White) Russian clips, one game
file per line: this pack writes {n_files} Wwise IMA ADPCM `.stream` files into
soundbanks/streamed/regular_vox/ under Hoxton's own voice-line ids, and
{mis_written} files into soundbanks/streamed/robbers_mission_gen/ (the auxiliary
objective-callout bank). The game plays a line by its id, so the clip answers that
line whether it comes from a bark event, a heist script or a teammate callout - no
event table to keep up to date.

REQUIRES
A working copy of PAYDAY 2 with SuperBLT (or any BLT build): the .stream file
replacements work with SuperBLT alone. No BeardLib and no Lua are required (unlike
the BeardLib <Sounds> VO packs) - this is the route the game itself uses.

INSTALL
  1. Close PAYDAY 2.
  2. Copy the whole folder "{MOD_FOLDER}" into
       .../Steam/steamapps/common/PAYDAY 2/mods/
     Final check: PAYDAY 2/mods/{MOD_FOLDER}/main.xml must exist.
     Do not nest it twice (mods/{MOD_FOLDER}/{MOD_FOLDER}/main.xml is wrong).
  3. Start the game and play a heist as Old Hoxton (or with Old Hoxton as an AI /
     co-op teammate). His barks are Arivus's now.

UNINSTALL
Delete this folder, or untick it in the main-menu Mods list.

HOW IT REPLACES LINES
Every heister voice line is soundbanks/streamed/regular_vox/<id>.stream - RIFF
IMA ADPCM, 44.1 kHz mono, 64 samples per 36-byte block. Replacing the file under
that id replaces the line, which is how voice packs have always been made. The clips
are cut from the source MP3/WAV recordings and encoded to ADPCM.

WHAT IS NOT IN HERE
  * {n_vanilla} of the {n_ids} ids in this pack's table are left vanilla on purpose
    (uncovered Hoxton lines / drop-body stealth shouts / the lines that could not be
    classified); they remain vanilla Hoxton audio.
  * {n_removed} ids answer removed slots.
  * {n_vorbis} ids need a Wwise Vorbis fallback: Hoxton's vanilla bank has none, so no hybrid
    <Sounds> Ogg Vorbis fallback (unlike Miranda over Hila): every shippable id is
    a .stream file.

IF NOTHING CHANGES
Check that the folder is in mods/ and not nested, that Hoxton is the heister you
hear (rb5), and that no other Hoxton voice pack is installed. A second pack writing
the same ids wins or loses by load order.

CONTENTS
  main.xml                                  mod marker (BLT loads the folder; nothing to configure)
  mod.txt                                   BLT mod-list metadata
  soundbanks/streamed/regular_vox/          {n_files} .stream files, {seconds:.0f}s of audio in all
  soundbanks/streamed/robbers_mission_gen/  {mis_written} .stream files (of {len(mission)} mission-callout ids; {mis_vanilla} vanilla)
  arivus_stream_map.csv                     regular_vox id -> slot -> source clip (build manifest)
  arivus_mission_stream_map.csv             robbers_mission_gen id -> slot -> source clip (build manifest)

Source takes: references/voice/Arivus/ - the Arivus (White) Russian recording
  batches, unpacked into one folder per character; the archives were deleted 2026-12-13
Mapping: the per-id ledger voice_lines_vox/big_table_hoxton.csv
Nothing outside this folder is touched: music, radio, other heisters and all
vanilla files stay as they are.
"""


def mod_txt() -> str:
    return (
        "{\n"
        f'\t"name" : "{MOD_NAME}",\n'
        "\t\"description\" : \"Replaces Old Hoxton's (rb5) heister voice lines with "
        "Arivus (White) Russian clips across regular_vox and robbers_mission_gen "
        "(.stream Wwise IMA ADPCM, no BeardLib).\",\n"
        '\t"author" : "universal-modder",\n'
        '\t"version" : "1.0",\n'
        '\t"priority" : 0\n'
        "}\n"
    )


def main_xml() -> str:
    """A mod folder BLT loads. The soundbanks are overrides, so there is nothing to configure."""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mod name="{MOD_NAME}" version="1.0">\n'
        "  <!-- The soundbanks/ directory is the whole mod: BLT serves the files, the\n"
        "       game reads them by voice-line id. No hooks, no scripts. -->\n"
        "</mod>\n"
    )


CONFIG = StreamMod(
    name="arivus",
    ledger_csv=LEDGER,
    takes_csv=LEDGER,  # D151: derived — the ledger is the only takes input
    out_zip=DEFAULT_OUT,
    source_dir=SOURCE_DIR,
    install=MOD_FOLDER,
    bank=BANK,
    id_column="hoxton_id",
    manifest_name="arivus_stream_map.csv",
    zip_date=ZIP_DATE,
    target_peak_dbfs=-1.5,
    removed_note="removed: semantic fit < 8 (no Arivus take)",
    vanilla_note="left vanilla",
    render_readme=readme,
    render_mod_txt=mod_txt,
    render_main_xml=main_xml,
    beardlib_vorbis_prefix=None,  # no Vorbis ids for Old Hoxton: pure .stream route
    beardlib_sound_prefix="",
    beardlib_skip_events=(),
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="arivus_mission_stream_map.csv",
        ),
    ),
    language="ru",
)
