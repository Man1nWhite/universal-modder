#!/usr/bin/env python3
"""Assemble the PAYDAY 2 root-install bundle as one deterministic `.7z`.

`ingame_folder` writes one archive to extract into the PAYDAY 2 root:

  InGameFolder.7z  assets/mod_overrides/ replacements + the Bunny fix and the
                   three voice packs under mods/

Inputs are the tracked constituent pack `.7z` files; every member is replayed
under its root-relative path with the one fixed timestamp, so both outputs
rebuild byte-identically. `.7z` holds the whole bundle in ~30 MB, under GitHub's
100 MB per-file limit.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
import sevenzip_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import write_pack_checksum  # noqa: E402

ASSETS = (
    "Arivus_over_Hoxton_v2",
    "Geralt of Rivia_over_Rust",
    "Miranda Lawson_over_Hila",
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


def _collect(packs: tuple[str, ...], prefix: str, *, move_forearm: bool = False) -> list[tuple[str, bytes]]:
    """Every member of the named packs under `prefix`, the forearm fix moved to `mods/`."""
    entries: list[tuple[str, bytes]] = []
    moved: list[tuple[str, bytes]] = []
    for pack_name in packs:
        with sevenzip_pack.Archive(dist_path(ROOT, f"{pack_name}.7z")) as src:
            for info in src.infolist():
                if info.is_directory:
                    continue
                data = src.read(info)
                if move_forearm and info.filename.startswith(FOREARM_PREFIX):
                    moved.append((FOREARM_TARGET + info.filename[len(FOREARM_PREFIX):], data))
                else:
                    entries.append((prefix + info.filename, data))
    return entries + moved


def build() -> int:
    determinism.enter(__file__)
    entries = _collect(ASSETS, "assets/mod_overrides/", move_forearm=True)
    entries += _collect(MODS, "mods/")
    entries.sort(key=lambda item: item[0])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".7z.tmp")
    tmp.write_bytes(sevenzip_pack.sevenzip_bytes(entries))
    tmp.replace(OUT)
    write_pack_checksum(OUT, ROOT)
    print(f"{OUT.relative_to(ROOT)}: {len(entries)} entries, {OUT.stat().st_size} bytes (+.sha256)")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
