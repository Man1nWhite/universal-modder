"""One config per VO mod: everything a backend needs, nothing it must guess.

A mod is a voice over a heister: Hila's lines replaced by Miranda (the id-keyed
Wwise `.stream` route) or Rust's barks replaced by Geralt (the BeardLib `<Sounds>`
route). A future mod is a new config here plus its takes table and sources — the
backends take no mod-specific branches.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class ExtraStreamBank:
    """An auxiliary id-keyed `.stream` bank bundled in the same `StreamMod` pack."""

    bank: str           # soundbanks/... folder the auxiliary ids are written under
    cuts_csv: Path      # id -> slot table (`id, hila_speech, slot, cut_line, left_vanilla, vanilla_reason`)
    takes_csv: Path     # extra slot takes in CORE_SCHEMA (slots absent here fall back to parent takes_csv)
    manifest_name: str  # in-pack build manifest for this auxiliary bank


@dataclass(frozen=True)
class StreamMod:
    """A mod on the id-keyed `.stream` route: one Wwise IMA file per voice-line id."""

    name: str                    # the --mod value
    takes_csv: Path              # the mod's takes table (includes Whisper verification columns)
    out_zip: Path                # the tracked pack
    cuts_csv: Path               # voice-line id -> slot table (also carries vorbis/vanilla flags)
    slots_csv: Path              # slot metadata (semantic fit, removed slots, event_ids)
    pieces_csv: Path             # per-take build record (scratch/on-demand, not tracked)
    fit_csv: Path                # per-slot fit record (scratch/on-demand, not tracked)
    transcripts_csv: Path        # corrected full-source transcripts + silencedetect phrase windows
    archives: tuple[tuple[Path, str], ...]  # (7z archive, member suffix) clip sources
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
    fit_fn: Callable[[], int] | None = None  # the intent-fitting step, if the mod has one
    csv_id_column: str = "id"        # standardized id column in the working cuts_csv
    vorbis_csv: Path | None = None   # optional legacy sidecar; else read from cuts_csv
    removed_csv: Path | None = None  # optional legacy sidecar; else read from slots_csv
    vanilla_csv: Path | None = None  # optional legacy sidecar; else read from cuts_csv
    beardlib_vorbis_prefix: str | None = None   # e.g. "rb21": hybrid <Sounds> fallback for Vorbis slots
    beardlib_sound_prefix: str = ""             # sound_id/ogg namespace prefix (avoids cross-pack collisions)
    beardlib_skip_events: tuple[str, ...] = ()  # event_ids excluded from hybrid <redirect> (e.g. s32x_sin)
    extra_banks: tuple[ExtraStreamBank, ...] = ()  # auxiliary `.stream` banks (e.g. robbers_mission_gen)
    language: str = "en"                        # spoken language of the mod's takes for Whisper ASR


@dataclass(frozen=True)
class BeardlibMod:
    """A mod on the BeardLib `<Sounds>` route: OGG takes + event redirects."""

    name: str                    # the --mod value
    takes_csv: Path              # the mod's takes table (includes Whisper verification columns)
    out_zip: Path                # the tracked pack
    source_zip: Path             # the purpose-authored takes archive
    zip_encoding: str            # the archive's filename encoding (Geralt's is cp866)
    mod_folder: str              # mod folder name inside the zip
    mod_name: str                # BeardLib mod name
    prefix: str                  # the heister's Wwise voice switch (`rb16` = Rust)
    manifest_name: str           # the in-pack build manifest
    zip_epoch: tuple[int, ...]   # pinned ZipInfo date for byte-stable packs
    target_peak_dbfs: float      # take-to-take level match target
    render_main_xml: Callable    # (takes) -> str
    render_mod_txt: Callable     # (num_clips, num_intents, num_events) -> str
    render_readme: Callable      # (num_clips, num_slots, num_events) -> str
    render_lua: Callable         # () -> the XAudio lifecycle fix hook
    language: str = "en"         # spoken language of the mod's takes for Whisper ASR
