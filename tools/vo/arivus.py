"""Arivus (White) Russian voice over Old Hoxton: the id-keyed `.stream` route.

Everything in this module is Arivus's own: his takes live in the ledger's Hoxton
rows (both banks), his source folder, and the README / mod.txt / main.xml text of
his pack. The `.stream` backend in `vo.stream` does the cutting and packaging
from `CONFIG` without knowing whose voice it is — the same route `hila.py` uses:
one RIFF IMA ADPCM file per voice-line id under `soundbanks/streamed/`, no
event table, no BeardLib requirement (his ledger carries no Wwise Vorbis ids, so
there is no hybrid fallback to render).

The 186 clip rows in `voice_lines_vox/big_table_hoxton.csv` are the take pool the
ids deal round-robin; the `drop.body` stealth shout and the `mapped, no take`
slots stay vanilla (see `pack_slots.EXCLUSIONS` and `stream.load_removed`).
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from . import ledger  # noqa: E402
from .config import ExtraStreamBank, StreamMod  # noqa: E402

#: the purpose-authored takes, loose under references/voice/Arivus (the recording
#: archives were unpacked here and deleted on 2026-12-13; one folder per character)
SOURCE_DIR = ROOT / "references/voice/Arivus"
LEDGER = ROOT / "voice_lines_vox/big_table_hoxton.csv"
DEFAULT_OUT = ROOT / "dist/Arivus/Arivus_VO_over_Old_Hoxton.zip"

INSTALL = "Arivus VO over Old Hoxton"
BANK = "soundbanks/streamed/regular_vox"
ZIP_DATE = (2020, 1, 1, 0, 0, 0)


def load_ids() -> list[tuple[str, str, str]]:
    """(id, slot, also_slots) per `regular_vox` id — the backend reader.

    One implementation: this is `vo.stream.load_ids` on Arivus's config, so the
    module and the builder cannot read the table differently.
    """
    from . import stream as stream_mod
    return stream_mod.load_ids(CONFIG)


def load_vorbis_ids() -> dict[str, str]:
    """The ids the vanilla bank streams as Wwise Vorbis (none of Arivus's ship one)."""
    from . import stream as stream_mod
    return stream_mod.load_vorbis_ids(CONFIG)


def load_vanilla_ids() -> dict[str, str]:
    """Ids the pack leaves vanilla although their slot ships: id -> the reason."""
    from . import stream as stream_mod
    return stream_mod.load_vanilla_ids(CONFIG)


def load_removed() -> dict[str, dict]:
    """Slots the pack maps but answers with no take (`mapped, no take` rows)."""
    from . import stream as stream_mod
    return stream_mod.load_removed(CONFIG)


def load_picks() -> dict[str, list[dict]]:
    """Arivus's take pools as slot -> takes, read from the ledger."""
    from . import stream as stream_mod
    return stream_mod.load_picks(CONFIG)


def readme(n_files: int, n_ids: int, n_vorbis: int, seconds: float, n_removed: int,
           n_vanilla: int) -> str:
    """The README.txt inside the zip.

    Every count comes from the ledger: the primary bank's written/vanilla split off
    its id rows, the mission bank's off its own rows (shipped vs left vanilla vs the
    community reference ids no pack ships).
    """
    rows = ledger.read_ledger(CONFIG.ledger_csv)
    mission = [r for r in rows
               if r["bank"] == ledger.bank_of(CONFIG.extra_banks[0].bank)
               and r["kind"] == "id"]
    mis_shipped = [r for r in mission if r["state"] in ledger.SHIPPING_STATES]
    mis_written = len(mis_shipped)
    mis_vanilla = sum(1 for r in mission if r["state"] == "left vanilla (unwritten)")
    mis_reference = len(mission) - mis_written - mis_vanilla
    mis_slots = len({r["category"] for r in mis_shipped})
    n_slots = len({r["category"] for r in rows
                   if r["bank"] == ledger.bank_of(CONFIG.bank) and r["category"]
                   and r["kind"] == "id" and r["state"] in ledger.SHIPPING_STATES})
    n_unclassified = sum(1 for r in rows
                         if r["bank"] == ledger.bank_of(CONFIG.bank) and r["kind"] == "id"
                         and not r["category"].strip())
    return f"""{INSTALL}

WHAT IT IS
Old Hoxton's voice lines, replaced by Arivus (White) Russian clips, one game
file per line: this pack writes {n_files} files into soundbanks/streamed/regular_vox/
under Old Hoxton's own voice-line ids and {mis_written} files into
soundbanks/streamed/robbers_mission_gen/. The game plays a line by its id, so the
clip answers that line whether it comes from a bark event, a heist script or a
teammate callout - no event table to keep up to date.

REQUIRES
A working copy of PAYDAY 2 with SuperBLT (or any BLT build): the .stream file
replacements work with SuperBLT alone. BeardLib is not needed - none of the
ids in this pack's table are streamed by the vanilla game as Wwise Vorbis.

INSTALL
  1. Close PAYDAY 2.
  2. Copy the whole folder "{INSTALL}" into
       ...\\\\Steam\\\\steamapps\\\\common\\\\PAYDAY 2\\\\mods\\\\
     Final check: PAYDAY 2\\\\mods\\\\{INSTALL}\\\\main.xml must exist.
     Do not nest it twice (mods\\\\{INSTALL}\\\\{INSTALL}\\\\main.xml is wrong).
  3. Start the game and play a heist as Old Hoxton (or with Old Hoxton as an AI
     teammate). His barks are Arivus's now; the heist-scripted story lines he
     speaks as an NPC are not touched - those are not heister voice lines.

UNINSTALL
Delete this folder, or untick it in the main-menu Mods list.

HOW IT REPLACES LINES
Every heister voice line is soundbanks/streamed/regular_vox/<id>.stream - RIFF
IMA ADPCM, 44.1 kHz mono, 64 samples per 36-byte block. Replacing the file under
that id replaces the line, which is how voice packs have always been made.
The clips are cut from the source mp3s and encoded to ADPCM (measured 30 dB SNR
against the ogg source, i.e. transparent for speech at this bitrate).

WHAT IS NOT IN HERE
  * {n_removed} ids answer slots the pack maps but ships no take for
    (mark.generic, tech.generic, callout.exit - `voice_lines_vox/big_table_hoxton.csv`):
    those slots stay vanilla Hoxton, and {n_slots} `regular_vox` slots ship Arivus takes.
  * {n_vanilla} ids of the {n_ids} in this pack's table are left vanilla on purpose:
    the drop.body stealth shout (the owner's standing exclusion - no shout on a
    stealth slot). A further {n_unclassified} unclassified ledger rows name no slot at
    all and ship nothing either.
  * `robbers_mission_gen` (the mission-callout bank): {mis_written} ids are replaced
    under `soundbanks/streamed/robbers_mission_gen/` across {mis_slots} slots the
    primary bank also voices; {mis_vanilla} uncovered ids remain vanilla Hoxton, and
    {mis_reference} community reference rows ship nothing (`big_table_hoxton.csv`).
  * The 184 recorded take rows of the pool the ids deal are provenance, not a
    second pack: the ids carry the deal.

IF NOTHING CHANGES
Check that the folder is in mods/ and not nested, that Old Hoxton is the heister
you hear (rb5), and that no other Old Hoxton voice pack is installed. A second
pack writing the same ids wins or loses by load order. The old BeardLib
(`prefix="rb5"` Ogg) pack of this same folder name must be removed first: two
packs answering the same lines is a conflict, not a merge.

CONTENTS
  main.xml                                  mod marker (BLT; no hooks, no scripts)
  mod.txt                                   BLT mod-list metadata
  soundbanks/streamed/regular_vox/          {n_files} .stream files, {seconds:.0f}s of audio in all
  soundbanks/streamed/robbers_mission_gen/  {mis_written} .stream files (of {len(mission)} mission-bank ids; {mis_vanilla} vanilla, {mis_reference} reference)
  arivus_stream_map.csv                     regular_vox id -> slot -> source clip (build manifest)
  arivus_mission_stream_map.csv             robbers_mission_gen id -> slot -> source clip (build manifest)

Source takes: references/voice/Arivus/ — the recording batches unpacked into one
  folder per character (the archives were deleted 2026-12-13)
Mapping: the per-id ledger voice_lines_vox/big_table_hoxton.csv (the pack's build
  input; the BeardLib `prefix="rb5"` route was retired when this pack moved to
  the id-keyed .stream route)
Nothing outside this folder is touched: music, radio, other heisters and all
vanilla files stay as they are.
"""


def mod_txt() -> str:
    return (
        "{\n"
        f"\t\"name\" : \"{INSTALL}\",\n"
        "\t\"description\" : \"Replaces Old Hoxton's heister voice lines with Arivus "
        "Russian clips across regular_vox and robbers_mission_gen (.stream, SuperBLT only).\",\n"
        "\t\"author\" : \"universal-modder\",\n"
        "\t\"version\" : \"1.0\",\n"
        "\t\"priority\" : 0\n"
        "}\n"
    )


def main_xml() -> str:
    """A mod folder BLT loads. The soundbanks are overrides, so there is nothing to configure."""
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<mod name="{INSTALL}" version="1.0">\n'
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
    install=INSTALL,
    bank=BANK,
    id_column="arivus_id",
    manifest_name="arivus_stream_map.csv",
    zip_date=ZIP_DATE,
    target_peak_dbfs=-0.5,
    removed_note="removed: no take ships for this slot",
    vanilla_note="left vanilla",
    render_readme=readme,
    render_mod_txt=mod_txt,
    render_main_xml=main_xml,
    extra_banks=(
        ExtraStreamBank(
            bank="soundbanks/streamed/robbers_mission_gen",
            manifest_name="arivus_mission_stream_map.csv",
        ),
    ),
    language="ru",
)
