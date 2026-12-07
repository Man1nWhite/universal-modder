"""`dist/Icons/Head_Menu_Icons.zip` is the three head packs' menu icons, byte for byte (D140).

The bundle is a resource, not a mod: three standalone 128x128 uncompressed BGRA8
DDS files, one per head pack, each exactly the `.texture` member the pack installs
as its blackmarket character-menu icon. `tools/build_head_menu_icons.py` reads
them out of the shipped packs (D25: a pack built from another pack is rebuilt with
it — `fresh.BUILDER_DEPS` runs the bundle after `heads_v2`, `xps_heads` and
`miranda_v3`, because a fresh tree omits every tracked zip), and this test holds
the bundle to those bytes without rebuilding anything.
"""
from __future__ import annotations

import struct
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools" / "pd2-las")]

import build_head_menu_icons as builder  # noqa: E402
import fresh  # noqa: E402
import las_outfit_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target  # noqa: E402

PACK = dist_path(REPO, "Head_Menu_Icons.zip")
HEADER = REPO / "references" / "textures" / "icon_header_128x128_bgra8.dds"


def _members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as zf:
        return {info.filename: zf.read(info) for info in zf.infolist() if not info.is_dir()}


def test_every_icon_in_the_bundle_is_the_one_the_pack_ships():
    """Three `.dds` files, and each is its pack's icon member unchanged."""
    files = _members(PACK)
    assert sorted(files) == sorted(name for _, _, name in builder.ICONS)
    for pack, member, name in builder.ICONS:
        with zipfile.ZipFile(dist_path(REPO, f"{pack}.zip")) as zf:
            matches = [n for n in zf.namelist() if n.endswith(member)]
            assert len(matches) == 1, (pack, matches)
            shipped = zf.read(matches[0])
        assert files[name] == shipped, name
        # a standalone DDS: the tracked icon header, one 128x128 BGRA8 level, no mips (D91)
        assert files[name][:128] == HEADER.read_bytes(), name
        assert struct.unpack_from("<II", files[name], 12) == (128, 128), name
        assert len(files[name]) == builder.ICON_BYTES, name


def test_the_bundle_is_what_the_builder_writes():
    """The builder's own bytes, so a rebuild cannot move the tracked zip (D9)."""
    entries = sorted((name, builder.icon_from(pack, member)) for pack, member, name in builder.ICONS)
    assert las_outfit_pack.zip_bytes(entries) == PACK.read_bytes()
    verify_checksum(PACK, REPO)


def test_the_builder_runs_after_the_packs_it_reads():
    """A fresh tree omits every tracked zip, so `head_icons` waits for its three sources (D25)."""
    assert fresh.BUILDERS["head_icons"] == ["tools/build_head_menu_icons.py"]
    assert set(fresh.BUILDER_DEPS["head_icons"]) == {target(pack) for pack, _, _ in builder.ICONS}
    assert set(fresh.BUILDER_DEPS["head_icons"]) == {"heads_v2", "xps_heads", "miranda_v3"}
