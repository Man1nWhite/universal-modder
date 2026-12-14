#!/usr/bin/env python3
"""Assemble dist/InGameFolder/InGameFolder.zip: the drop-into-the-PAYDAY-2-root bundle.

One archive, two trees, so a fresh install is two copy steps instead of seven packs:

  assets/mod_overrides/   the four asset packs, each zip's own top folder exactly as
                          their READMEs install it (Arivus v2, Geralt armour, Miranda
                          v3, OfficeSuite over Bunny)
  mods/                   the Geralt and Miranda VO packs plus the OfficeSuite Bunny
                          Forearm Fix, which ships *inside* OfficeSuite_over_Bunny.zip;
                          an included note explains that the large Arivus stream pack
                          is installed separately from its own archive

Inputs are the six bundled pack zips, re-read rather than rebuilt, plus the Arivus
install note. Every source entry keeps
its source timestamp, attributes and compression, so the same inputs rebuild the
bundle byte-identically.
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

#: The asset packs, in bundle order (pack names from the one table; the ZIP stem of
#: every pack is its name, so `dist_paths` resolves each one).
ASSETS = ("Arivus_over_Hoxton_v2", "Geralt_Armor_over_Rust", "Miranda_over_Hila_v3",
          "OfficeSuite_over_Bunny")
#: The VO packs small enough to keep this convenience bundle under GitHub's file-size limit.
MODS = ("Geralt_VO_over_Rust", "Miranda_Lawson_VO_over_Hila_Stream")
ARIVUS_INSTALL_NOTE = """Arivus VO over Old Hoxton Stream is distributed as a separate archive because its
id-keyed voice bank is too large to fit in this convenience bundle.

Install dist/Arivus/Arivus_VO_over_Old_Hoxton_Stream.zip separately by extracting it
into the PAYDAY 2 root (the archive contains its own mods/ folder).
"""
#: Carried inside OfficeSuite_over_Bunny.zip; moved to mods/ per its own install
#: instructions (SuperBLT mod: hook on blackmarkettweakdata, script forearm_fix.lua).
FOREARM_PREFIX = "OfficeSuite over Bunny/OfficeSuite Bunny Forearm Fix/"
FOREARM_TARGET = "mods/OfficeSuite Bunny Forearm Fix/"

OUT = ROOT / "dist" / "InGameFolder" / "InGameFolder.zip"


def _entry(info: zipfile.ZipInfo, source: zipfile.ZipFile, name: str) -> tuple[zipfile.ZipInfo, bytes]:
    """Replay one source entry under `name`, keeping its timestamp and attributes."""
    new = zipfile.ZipInfo(name, date_time=info.date_time)
    new.compress_type = info.compress_type
    new.external_attr = info.external_attr
    new.internal_attr = info.internal_attr
    new.create_system = info.create_system
    new.comment = info.comment
    return new, source.read(info)


def build() -> int:
    determinism.enter(__file__)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".zip.tmp")
    moved: list[tuple[zipfile.ZipInfo, bytes]] = []
    written = 0
    with zipfile.ZipFile(tmp, "w") as dst:
        for prefix, group in (("assets/mod_overrides/", ASSETS), ("mods/", MODS)):
            for name in group:
                with zipfile.ZipFile(dist_path(ROOT, f"{name}.zip")) as src:
                    for info in src.infolist():
                        if info.is_dir():
                            continue
                        if info.filename.startswith(FOREARM_PREFIX):
                            moved.append(
                                _entry(
                                    info,
                                    src,
                                    FOREARM_TARGET + info.filename[len(FOREARM_PREFIX):],
                                )
                            )
                            continue
                        payload = _entry(info, src, prefix + info.filename)
                        dst.writestr(*payload)
                        written += 1
        for payload in moved:
            dst.writestr(*payload)
        note = zipfile.ZipInfo("mods/README_Arivus_VO.txt")
        note.compress_type = zipfile.ZIP_DEFLATED
        dst.writestr(note, ARIVUS_INSTALL_NOTE.encode("utf-8"))
        written += 1
    tmp.replace(OUT)
    write_pack_checksum(OUT, ROOT)
    print(f"{OUT.relative_to(ROOT)}: {written} entries, {OUT.stat().st_size} bytes (+.sha256)")
    return 0


if __name__ == "__main__":
    raise SystemExit(build())
