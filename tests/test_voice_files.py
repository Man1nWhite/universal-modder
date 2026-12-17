"""Every take the ledgers name is a loose file of its character's folder.

The ten take archives were unpacked into `references/voice/<Char>/` — one folder per
character — and deleted (2026-12-13); the builds read the files directly. A ledger row that
names a source the folder no longer holds is a stale citation: the pack build would fail on
it, so the test fails first. The five reference split archives (Rust/Sydney/Hila/Hoxton/Clover)
are not takes and stay archived.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
VOICE = ROOT / "references" / "voice"

#: heister ledger -> the character folder its take sources live in
FOLDERS = {
    "rust": "Geralt",
    "hila": "Miranda",
    "hoxton": "Arivus",
}

#: the unpacked sets, one folder per character (pinned by the extraction census)
FILE_COUNTS = {"Geralt": 189, "Miranda": 253, "Arivus": 294}


def _rows(heister: str) -> list[dict[str, str]]:
    """The named heister's rows of the joined ledger (D158: one table holds every heister)."""
    from vo import ledger as ledger_mod

    return [r for r in ledger_mod.read_ledger(VOX / "voices.csv")
            if r["heister"] == heister.capitalize()]


def test_every_ledger_source_file_is_a_folder_member():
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
