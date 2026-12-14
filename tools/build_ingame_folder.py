#!/usr/bin/env python3
"""Assemble the root-install bundles without a GitHub-over-limit ZIP.

The previous single archive grew past GitHub's 100 MB per-file limit when the
Arivus native `.stream` pack replaced its much smaller Ogg version. `ingame_folder`
now writes two complementary archives, each to extract into the PAYDAY 2 root:

  InGameFolder_Assets.zip  assets/mod_overrides/ replacements + the Bunny fix in mods/
  InGameFolder_VO.zip      the three voice packs under mods/

Together they install the same content as the retired one-archive bundle. Inputs
are the tracked constituent pack zips; source timestamps, attributes and
compression are kept so both outputs rebuild byte-identically.
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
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
OUT_ASSETS = OUT_DIR / "InGameFolder_Assets.zip"
OUT_VO = OUT_DIR / "InGameFolder_VO.zip"


def _entry(info: zipfile.ZipInfo, source: zipfile.ZipFile, name: str) -> tuple[zipfile.ZipInfo, bytes]:
    """Replay one source entry under `name`, keeping its timestamp and attributes."""
    new = zipfile.ZipInfo(name, date_time=info.date_time)
    new.compress_type = info.compress_type
    new.external_attr = info.external_attr
    new.internal_attr = info.internal_attr
    new.create_system = info.create_system
    new.comment = info.comment
    return new, source.read(info)


def _write_bundle(out: Path, packs: tuple[str, ...], prefix: str, *, move_forearm: bool = False) -> int:
    """Write one root-relative bundle from the named constituent packs."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".zip.tmp")
    moved: list[tuple[zipfile.ZipInfo, bytes]] = []
    written = 0
    with zipfile.ZipFile(tmp, "w") as dst:
        for pack_name in packs:
            with zipfile.ZipFile(dist_path(ROOT, f"{pack_name}.zip")) as src:
                for info in src.infolist():
                    if info.is_dir():
                        continue
                    if move_forearm and info.filename.startswith(FOREARM_PREFIX):
                        moved.append(_entry(
                            info, src,
                            FOREARM_TARGET + info.filename[len(FOREARM_PREFIX):],
                        ))
                        continue
                    dst.writestr(*_entry(info, src, prefix + info.filename))
                    written += 1
        for payload in moved:
            dst.writestr(*payload)
            written += 1
    tmp.replace(out)
    write_pack_checksum(out, ROOT)
    print(f"{out.relative_to(ROOT)}: {written} entries, {out.stat().st_size} bytes (+.sha256)")
    return written


def build() -> int:
    determinism.enter(__file__)
    _write_bundle(OUT_ASSETS, ASSETS, "assets/mod_overrides/", move_forearm=True)
    _write_bundle(OUT_VO, MODS, "mods/")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
