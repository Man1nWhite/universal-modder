"""`dist/Icons/Head_Menu_Icons.7z` is the owner-edited menu icons, byte for byte (D140).

The bundle is a resource, not a mod: three standalone 128x128 DDS files, one per
head pack, unpacked byte for byte from `references/textures/Head_Menu_Icons_Edited.7z`
(the owner's edits, PR #148). `tools/build_head_menu_icons.py` reads only that
tracked archive — no other pack's output, so no `fresh.BUILDER_DEPS` entry — and
this test holds the bundle to its bytes without a rebuild. Since D141 Arivus, Geralt,
and Miranda v3 install these same bytes in-game; the bundle is their source of truth
(and the reusable copy for anything outside the packs).
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path
if str(Path(__file__).resolve().parents[2] / "tools") not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import packio  # noqa: E402

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools" / "pd2-las")]

import build_head_menu_icons as builder  # noqa: E402
import fresh  # noqa: E402
import las_outfit_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402

PACK = dist_path(REPO, "Head_Menu_Icons.7z")


def _members(path: Path) -> dict[str, bytes]:
    with packio.open(path) as zf:
        return {info.filename: zf.read(info) for info in zf.infolist() if not info.is_dir()}


def test_the_bundle_is_the_reference_archive_unpacked():
    """Three `.dds` files, each exactly the member of the owner's edited archive."""
    source, bundle = _members(builder.SOURCE), _members(PACK)
    assert sorted(bundle) == sorted(builder.NAMES)
    for name in builder.NAMES:
        assert name in source, f"{builder.SOURCE} lost {name}"
        assert bundle[name] == source[name], name
        # and it is a shape the builder's own validation accepts
        assert builder.validated(name, bundle[name]) == bundle[name]


def test_the_bundle_is_what_the_builder_writes():
    """The builder's own bytes, so a rebuild cannot move the tracked zip (D9)."""
    source = _members(builder.SOURCE)
    entries = sorted((name, builder.validated(name, source[name])) for name in builder.NAMES)
    assert packio.archive_bytes(entries) == PACK.read_bytes()
    verify_checksum(PACK, REPO)


def test_every_edited_head_pack_installs_the_edited_icon():
    """D141: Arivus, Geralt, and Miranda v3 ship the owner's icon byte for byte."""
    source = _members(builder.SOURCE)
    packs = {
        "Arivus_over_Hoxton_v2": dist_path(REPO, "Arivus_over_Hoxton_v2.7z"),
        "Geralt_Armor_over_Rust": dist_path(REPO, "Geralt_Armor_over_Rust.7z"),
        "Miranda_over_Hila_v3": dist_path(REPO, "Miranda_over_Hila_v3.7z"),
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


def test_the_builder_reads_only_the_tracked_reference():
    """The archive is an input, not another pack's output: no fresh dependency (D25 does not apply)."""
    assert fresh.BUILDERS["head_icons"] == ["tools/build_head_menu_icons.py"]
    assert "head_icons" not in fresh.BUILDER_DEPS
    assert builder.SOURCE == REPO / "references/textures/Head_Menu_Icons_Edited.7z"
    assert builder.SOURCE.is_file()


def test_validation_stops_at_anything_that_is_not_a_menu_icon():
    """The gate on the reference: DDS, 128x128, one level of DXT5 or BGRA8."""
    import struct

    good = _members(builder.SOURCE)[builder.NAMES[0]]
    assert builder.validated("ok.dds", good) == good
    with pytest.raises(SystemExit, match="not a DDS"):
        builder.validated("bad.dds", b"PNG " + bytes(200))
    with pytest.raises(SystemExit, match="64x64"):
        builder.validated("bad.dds", good[:12] + struct.pack("<II", 64, 64) + good[20:])
    with pytest.raises(SystemExit, match="bytes"):
        builder.validated("bad.dds", good[:-1])                          # payload short of its format
