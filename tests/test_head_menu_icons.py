"""The owner's edited menu icons (`references/textures/Head_Menu_Icons_Edited.zip`) are what the
three edited head packs install, byte for byte (D141).

The `Head_Menu_Icons` bundle pack was retired in D156: it was a resource bundle with no
install of its own once the three head packs shipped the same bytes, and the archive is
still the source of truth they read. This test holds each pack's menu icon member to its
archive member without a rebuild.
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools" / "pd2-las")]

import sevenzip_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402

SOURCE = REPO / "references" / "textures" / "Head_Menu_Icons_Edited.zip"
NAMES: tuple[str, ...] = (
    "Arivus_over_Hoxton_v2.dds",
    "Geralt of Rivia_over_Rust.dds",
    "Miranda Lawson_over_Hila.dds",
)
#: 128-byte DDS header + one 128x128 level: DXT5 is one byte per pixel, BGRA8 four
WANTED = {b"DXT5": 128 + 128 * 128, None: 128 + 128 * 128 * 4}


def validated(name: str, icon: bytes) -> bytes:
    """The icon back, or stop: a single-level 128x128 DDS the packs can carry."""
    if len(icon) < 128 or icon[:4] != b"DDS " or struct.unpack_from("<I", icon, 4)[0] != 124:
        raise SystemExit(f"{name}: not a DDS file")
    height, width = struct.unpack_from("<II", icon, 12)
    if (width, height) != (128, 128):
        raise SystemExit(f"{name}: {width}x{height}, expected 128x128")
    fourcc = icon[84:88] if icon[84:88] != bytes(4) else None
    if fourcc not in WANTED:
        raise SystemExit(f"{name}: unsupported pixel format {fourcc!r}")
    if len(icon) != WANTED[fourcc]:
        raise SystemExit(f"{name}: {len(icon)} bytes, expected {WANTED[fourcc]}")
    return icon


def _members(path: Path) -> dict[str, bytes]:
    with sevenzip_pack.Archive(path) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def test_the_reference_archive_holds_the_three_validated_icons():
    """The archive is the source of truth, and the gate on it: DDS, 128x128, one level."""
    assert SOURCE.is_file(), f"{SOURCE} is missing"
    with zipfile.ZipFile(SOURCE) as zf:
        members = {name: zf.read(name) for name in zf.namelist() if not name.endswith("/")}
    assert sorted(members) == sorted(NAMES)
    for name in NAMES:
        assert validated(name, members[name]) == members[name]


def test_the_validation_stops_at_anything_that_is_not_a_menu_icon():
    with zipfile.ZipFile(SOURCE) as zf:
        good = zf.read(NAMES[0])
    assert validated("ok.dds", good) == good
    with pytest.raises(SystemExit, match="not a DDS"):
        validated("bad.dds", b"PNG " + bytes(200))
    with pytest.raises(SystemExit, match="64x64"):
        validated("bad.dds", good[:12] + struct.pack("<II", 64, 64) + good[20:])
    with pytest.raises(SystemExit, match="bytes"):
        validated("bad.dds", good[:-1])                          # payload short of its format


def test_every_edited_head_pack_installs_the_edited_icon():
    """D141: Arivus, Geralt, and Miranda v3 ship the owner's icon byte for byte."""
    with zipfile.ZipFile(SOURCE) as zf:
        source = {name: zf.read(name) for name in NAMES}
    packs = {
        "Arivus_over_Hoxton_v2": dist_path(REPO, "Arivus_over_Hoxton_v2.7z"),
        "Geralt of Rivia_over_Rust": dist_path(REPO, "Geralt of Rivia_over_Rust.7z"),
        "Miranda Lawson_over_Hila": dist_path(REPO, "Miranda Lawson_over_Hila.7z"),
    }
    for name, path in packs.items():
        assert path.is_file(), f"{path} is missing"
        icons = [
            data
            for member, data in _members(path).items()
            if member.endswith(".texture") and "icons/characters" in member
        ]
        assert len(icons) == 1, f"{name} should have exactly one menu icon"
        assert icons[0] == source[f"{name}.dds"], f"{name} does not install the edited icon"
