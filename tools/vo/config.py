"""One config per VO mod: everything a backend needs, nothing it must guess.

A mod is a voice over a heister: Hila's lines replaced by Miranda and Old Hoxton's
lines replaced by Arivus (the id-keyed Wwise `.stream` route), or Rust's barks
replaced by Geralt (the BeardLib `<Sounds>` route). A future mod is a new config here
plus its ledger and sources — the backends take no mod-specific branches.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class ExtraStreamBank:
    """An auxiliary id-keyed `.stream` bank bundled in the same `StreamMod` pack."""

    bank: str           # soundbanks/... folder; its basename is the ledger's `bank` value
    manifest_name: str  # in-pack build manifest for this auxiliary bank


@dataclass(frozen=True)
class StreamEventRedirect:
    """One event redirect scoped by every Wwise switch value in `prefixes`.

    BeardLib calls these values prefixes even when they come from different switch groups. Strict
    matching lets a shared event change for one heister/state without retagging numeric IDs that
    other events also use. `target_events` names the event pool (`ledger.pool_key`) whose takes
    play, or `target_group` names a ledger `group_id` whose rows' clips play when the wanted
    takes span several events (event keying cannot name that union). `group_id` names the
    `<random>` / `<sound>` prefix in `main.xml`. `bank` picks an auxiliary bank's pool of
    `target_events` (an `ExtraStreamBank` basename); blank means the mod's main bank.

    Only switches set on the sound source can match: `robber` (`rb5`) and `int_ext`
    (`first` / `third`). `wave_flag` (assault / control) is a global `SoundDevice` state in
    the game's Lua, which BeardLib does not record.
    """

    event: str
    target_events: str
    group_id: str
    prefixes: tuple[str, ...]
    target_group: str = ""
    bank: str = ""


@dataclass(frozen=True)
class StreamMod:
    """A mod on the id-keyed `.stream` route: one Wwise IMA file per voice-line id."""

    name: str                    # the --mod value
    heister: str                 # whose rows of the one voice table this mod builds (D164)
    ledger_csv: Path             # the voice table: the build input (tools/vo/ledger.py)
    takes_csv: Path              # DERIVED from `ledger_csv` (D151); kept so callers can name it
    out_zip: Path                # the tracked pack
    source_dir: Path             # the take files the pack cuts from, loose under references/voice/
    install: str                 # mod folder name inside the zip
    bank: str                    # soundbanks/... folder the ids are written under
    id_column: str               # the shipped manifest's voice-line id column
    manifest_name: str           # the in-pack build manifest
    zip_date: tuple[int, ...]    # pinned ZipInfo date for byte-stable packs
    target_peak_dbfs: float      # bark-to-bark level match target
    removed_note: str            # the manifest's `skipped` cell for removed ids
    vanilla_note: str            # the manifest's `skipped` cell prefix for vanilla ids
    render_readme: Callable      # (n_files, n_ids, n_vorbis, seconds, n_removed, n_vanilla) -> str
    render_mod_txt: Callable     # () -> str
    render_main_xml: Callable    # () -> str
    csv_id_column: str = "id"        # standardized id column in the ledger's sources
    beardlib_vorbis_prefix: str | None = None   # e.g. "rb21": hybrid <Sounds> fallback for Vorbis pools
    beardlib_sound_prefix: str = ""             # sound_id/ogg namespace prefix (avoids cross-pack collisions)
    beardlib_skip_events: tuple[str, ...] = ()  # event_ids excluded from hybrid <redirect> (e.g. s32x_sin)
    beardlib_event_redirects: tuple[StreamEventRedirect, ...] = ()  # strict switch-scoped exceptions
    extra_banks: tuple[ExtraStreamBank, ...] = ()  # auxiliary `.stream` banks (e.g. robbers_mission_gen)
    language: str = "en"                        # spoken language of the mod's takes for Whisper ASR
    silence_unvoiced: bool = False              # emit tiny silent `.stream` stubs for unvoiced IDs (D168)
    silence_frames: int = 2048                  # mono 44.1 kHz frames per silent stub (multiple of 64)


@dataclass(frozen=True)
class BeardlibMod:
    """A mod on the BeardLib `<Sounds>` route: OGG takes + event redirects."""

    name: str                    # the --mod value
    heister: str                 # whose rows of the one voice table this mod builds (D164)
    ledger_csv: Path             # the voice table: the build input (tools/vo/ledger.py)
    takes_csv: Path              # DERIVED from `ledger_csv` (D151); kept so callers can name it
    out_zip: Path                # the tracked pack
    source_dir: Path             # the purpose-authored take files, loose under references/voice/
    mod_folder: str              # mod folder name inside the zip
    mod_name: str                # BeardLib mod name
    prefix: str                  # the heister's Wwise voice switch (`rb16` = Rust)
    manifest_name: str           # the in-pack build manifest
    zip_epoch: tuple[int, ...]   # pinned ZipInfo date for byte-stable packs
    target_peak_dbfs: float      # take-to-take level match target
    render_main_xml: Callable    # (takes, **silence) -> str
    render_mod_txt: Callable     # (num_clips, num_groups, num_events) -> str
    render_readme: Callable      # (num_clips, num_groups, num_events) -> str
    render_lua: Callable         # () -> the XAudio lifecycle fix hook
    language: str = "en"         # spoken language of the mod's takes for Whisper ASR
    afilter: str = ""            # optional ffmpeg -af filter before peak normalization (e.g. compressor)
    silence_events: tuple[str, ...] = ()        # safe unvoiced event_ids redirected to `silence.ogg` (D168)
    silence_sound_id: str = ""                  # `<sound id="...">` for the shared silent OGG
    silence_frames: int = 2048                  # mono 44.1 kHz frames for `silence.ogg`
