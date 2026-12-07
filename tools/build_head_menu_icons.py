#!/usr/bin/env python3
"""Build `Head_Menu_Icons.zip`: the owner-edited menu icons of the three head packs, as .dds (D140).

    make -sC tools/pd2-las head_icons          # writes dist/Icons/Head_Menu_Icons.zip
    python tools/build_head_menu_icons.py       # the same, no make needed

Each head pack installs one blackmarket character-menu icon, and
`references/textures/Head_Menu_Icons_Edited.zip` — the owner's edited copies of
those three icons, as standalone `.dds` files — is this pack's source: the bundle
unpacks its members byte for byte. It is a resource zip, not a mod, so it installs
nothing; the head packs keep shipping their own in-game icons.

The archive is a tracked input, not another pack's output, so the builder is
independent of `heads_v2`, `xps_heads` and `miranda_v3` (no `fresh.BUILDER_DEPS`
entry — D25 does not apply) and runs anywhere `references/` is present.
`tests/test_head_menu_icons.py` holds the bundle to the archive's bytes.
"""
from __future__ import annotations

import struct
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
#: the owner-edited icons this pack unpacks (PR #148)
SOURCE = ROOT / "references/textures/Head_Menu_Icons_Edited.zip"
#: the three menu icons, in the names the bundle ships them under
NAMES: tuple[str, ...] = (
    "Arivus_over_Hoxton_v2.dds",
    "Geralt_Armor_over_Rust.dds",
    "Miranda_over_Hila_v3.dds",
)
#: 128-byte DDS header + one 128x128 level: DXT5 is one byte per pixel (16 B per 4x4
#: block), BGRA8 four
WANTED = {b"DXT5": 128 + 128 * 128, None: 128 + 128 * 128 * 4}


def validated(name: str, icon: bytes) -> bytes:
    """The icon back, or stop: a single-level 128x128 DDS this bundle can carry.

    The packs' own icons are uncompressed BGRA8 under the tracked header (D91);
    the owner's edits re-export as DXT5. Both are valid menu-icon DDS files, so
    the bundle accepts either shape and nothing else.
    """
    if len(icon) < 128 or icon[:4] != b"DDS " or struct.unpack_from("<I", icon, 4)[0] != 124:
        raise SystemExit(f"{name}: not a DDS file")
    height, width = struct.unpack_from("<II", icon, 12)
    if (width, height) != (128, 128):
        raise SystemExit(f"{name}: {width}x{height}, expected the 128x128 menu-icon size")
    pf_flags, fourcc, bits = struct.unpack_from("<I4sI", icon, 80)
    if fourcc == b"DXT5":
        want = WANTED[b"DXT5"]
    elif pf_flags & 0x40 and bits == 32:          # DPF_RGB: the packs' own BGRA8 shape
        want = WANTED[None]
    else:
        raise SystemExit(f"{name}: unexpected pixel format (fourcc={fourcc!r}, {bits} bpp)")
    if len(icon) != want:
        raise SystemExit(f"{name}: {len(icon)} bytes, a {width}x{height} level of this format is {want}")
    return icon


def main() -> int:
    determinism.enter(__file__)
    with zipfile.ZipFile(SOURCE) as source:
        listed = set(source.namelist())
        if missing := [name for name in NAMES if name not in listed]:
            raise SystemExit(f"{SOURCE}: missing {', '.join(missing)}")
        files = {name: validated(name, source.read(name)) for name in NAMES}
    raw = las_outfit_pack.zip_bytes((name, files[name]) for name in sorted(files))
    out = dist_path(ROOT, f"{PACK}.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    sha = write_pack_checksum(out, ROOT)
    print(f"Wrote {out} ({len(raw):,} bytes, sha256={sha[:16]}\u2026)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
