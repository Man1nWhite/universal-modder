#!/usr/bin/env python3
"""Assemble the root-install bundle: one `.7z` to extract into the PAYDAY 2 root.

`InGameFolder.7z` holds the content of every tracked pack — the four asset packs
under `assets/mod_overrides/`, the three voice packs under `mods/`, and the
OfficeSuite Bunny Forearm Fix lifted to `mods/` per its own install instructions
(`mod.txt` hooks SuperBLT, its README says to copy the folder into `mods/`).
Inputs are the tracked constituent `.7z` archives; `packio` writes every entry
with a pinned mtime at LZMA2 preset 9, so unchanged inputs rebuild the bundle
byte-identically.

The two-archive split that GitHub's per-file size limit once forced was retired
the same day the repo moved every pack to `.7z` (MODLOG): a single archive only
ships while it stays under GitHub's hard per-file limit.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
import packio  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import write_pack_checksum  # noqa: E402

ASSETS = (
    "Arivus_over_Hoxton_v2",
    "Geralt_Armor_over_Rust",
    "Miranda_over_Hila_v3",
    "OfficeSuite_over_Bunny",
)
MODS = (
    "Arivus_VO_over_Old_Hoxton",
    "Geralt_VO_over_Rust",
    "Miranda_Lawson_VO_over_Hila_Stream",
)
FOREARM_PREFIX = "OfficeSuite over Bunny/OfficeSuite Bunny Forearm Fix/"
FOREARM_TARGET = "mods/OfficeSuite Bunny Forearm Fix/"
OUT_DIR = ROOT / "dist" / "InGameFolder"
OUT = OUT_DIR / "InGameFolder.7z"


def _entries(packs: tuple[str, ...], prefix: str, *, move_forearm: bool = False) -> list[tuple[str, bytes]]:
    """One pack family's members under `prefix`, with the forearm fix relocated."""
    entries: list[tuple[str, bytes]] = []
    moved: list[tuple[str, bytes]] = []
    for pack_name in packs:
        members = packio.read_archive(dist_path(ROOT, f"{pack_name}.7z"))
        for name, data in members.items():
            if move_forearm and name.startswith(FOREARM_PREFIX):
                moved.append((FOREARM_TARGET + name[len(FOREARM_PREFIX):], data))
                continue
            entries.append((prefix + name, data))
    entries.extend(moved)
    return entries


def build() -> int:
    determinism.enter(__file__)
    entries = _entries(ASSETS, "assets/mod_overrides/", move_forearm=True)
    entries += _entries(MODS, "mods/")
    packio.write_archive(OUT, entries)
    write_pack_checksum(OUT, ROOT)
    print(f"{OUT.relative_to(ROOT)}: {len(entries)} entries, {OUT.stat().st_size} bytes (+.sha256)")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
