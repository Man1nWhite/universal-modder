#!/usr/bin/env python3
"""Build `Head_Menu_Icons.zip`: the three head packs' blackmarket menu icons as standalone DDS files (D140).

    make -sC tools/pd2-las head_icons          # writes dist/Icons/Head_Menu_Icons.zip
    python tools/build_head_menu_icons.py       # the same, no make needed

Each head pack installs one character icon in the blackmarket menu as a
`guis/**/blackmarket/icons/characters/*.texture` member, and that member is a
raw DDS buffer: the tracked 128x128 uncompressed BGRA8 header
(`references/textures/icon_header_128x128_bgra8.dds`, D91) appended to one
level of pixels, with no container of its own. This pack unpacks those three
members as `<pack name>.dds` files for reuse outside the packs — a resource
bundle, not a mod, so it installs nothing.

Built from the shipped packs rather than from their inputs (D25: a pack built
from another pack is rebuilt with it): `fresh.py` omits every tracked zip from
the scratch tree, so `fresh.BUILDER_DEPS` runs this after `heads_v2`,
`xps_heads` and `miranda_v3`. `tests/test_head_menu_icons.py` holds the bundle
to their bytes without a rebuild.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                       # the repository root: this file lives in tools/
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import determinism  # noqa: E402
import las_outfit_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import write_pack_checksum  # noqa: E402

#: the pack this writes: `dist/Icons/Head_Menu_Icons.zip`
PACK = "Head_Menu_Icons"
#: (source pack, the icon `.texture` member inside it, the name the .dds ships under)
ICONS: tuple[tuple[str, str, str], ...] = (
    ("Arivus_over_Hoxton_v2",
     "guis/textures/pd2/blackmarket/icons/characters/old_hoxton.texture",
     "Arivus_over_Hoxton_v2.dds"),
    ("Miranda_over_Hila_v3",   # v2 ships the same icon bytes; v3 is the current pack
     "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture",
     "Miranda_over_Hila_v3.dds"),
    ("Geralt_Armor_over_Rust",
     "guis/dlcs/wild/textures/pd2/blackmarket/icons/characters/wild.texture",
     "Geralt_Armor_over_Rust.dds"),
)
#: the header every head pack's icon carries (128 bytes; D91)
ICON_HEADER = ROOT / "references/textures/icon_header_128x128_bgra8.dds"
#: the header plus 128*128 BGRA8 pixels, no mip chain
ICON_BYTES = 128 + 128 * 128 * 4


def icon_from(pack: str, member: str) -> bytes:
    """One head pack's icon member as a standalone DDS, validated against the tracked header."""
    with zipfile.ZipFile(dist_path(ROOT, f"{pack}.zip")) as zf:
        names = [name for name in zf.namelist() if name.endswith(member)]
        if len(names) != 1:
            raise SystemExit(f"{pack}: expected exactly one {member}, found {len(names)}")
        icon = zf.read(names[0])
    if len(icon) != ICON_BYTES or icon[:128] != ICON_HEADER.read_bytes():
        raise SystemExit(f"{pack}: {member} is {len(icon)} bytes, not a 128x128 BGRA8 icon")
    return icon


def main() -> int:
    determinism.enter(__file__)
    files = {name: icon_from(pack, member) for pack, member, name in ICONS}
    raw = las_outfit_pack.zip_bytes((name, files[name]) for name in sorted(files))
    out = dist_path(ROOT, f"{PACK}.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    sha = write_pack_checksum(out, ROOT)
    print(f"Wrote {out} ({len(raw):,} bytes, sha256={sha[:16]}\u2026)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
