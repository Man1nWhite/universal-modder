"""Every take a voice-table row names is a loose file of its character's folder.

The ten take archives were unpacked into `references/voice/<Char>/` — one folder per
character — and deleted (2026-12-13); the builds read the files directly. A table row that
names a source the folder no longer holds is a stale citation: the pack build would fail on
it, so the test fails first. The five reference split archives (Rust/Sydney/Hila/Hoxton/Clover)
are not takes and stay archived.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
VOICE = ROOT / "references" / "voice"

#: heister -> the character folder its take sources live in
FOLDERS = {
    "rust": "Geralt",
    "hila": "Miranda",
    "hoxton": "Arivus",
}

#: the unpacked sets, one folder per character (pinned by the extraction census).
#: Arivus lost its three loud stealth clips (the camera/guard shouts `unmapped.8/9/12`) on
#: 2026-12-18 — the owner kept the whispered takes and deleted the shouts (292 -> 289).
FILE_COUNTS = {"Geralt": 188, "Miranda": 263, "Arivus": 289}


def _rows(heister: str) -> list[dict[str, str]]:
    """One heister's rows of the one voice table (`voices.csv`, D164)."""
    with (VOX / "voices.csv").open(newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["heister"].casefold() == heister]


def test_every_table_source_file_is_a_folder_member():
    """A take row's `source_file` exists in the character folder it is built from."""
    for heister, folder in FOLDERS.items():
        files = {p.name for p in (VOICE / folder).iterdir() if p.is_file()}
        sources = {r["source_file"] for r in _rows(heister) if r["source_file"]}
        assert sources <= files, (heister, sorted(sources - files))


def test_the_folders_are_flat_and_hold_the_unpacked_sets():
    """One flat folder per character, exactly the census the unpack recorded."""
    for folder, want in FILE_COUNTS.items():
        entries = list((VOICE / folder).iterdir())
        assert entries and all(p.is_file() for p in entries), folder
        assert len(entries) == want, folder


def test_take_rows_cite_the_folder_not_a_deleted_archive():
    """`ref` on an mp3 take row is the folder; the reference WAV archives stay archived."""
    for heister, folder in FOLDERS.items():
        want = f"references/voice/{folder}"
        for r in _rows(heister):
            if r["fmt"] == "mp3":
                assert r["ref"] == want, (heister, r["stream_id"], r["ref"])
