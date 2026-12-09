"""Tests for `dist/Miranda/Miranda_over_Hila_v3.zip`."""
from __future__ import annotations

import io
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_miranda_v2_mod as bmv2  # noqa: E402
import xps_head_atlas as atlas_mod  # noqa: E402
from dist_paths import dist_path  # noqa: E402

V3_PACK = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
V2_PREFIX = "Miranda over Hila v2"
V3_PREFIX = "Miranda over Hila v3"
STEM = "npc_criminal_ecp_female"
HILA_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"


def _members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def test_check_is_clean() -> None:
    res = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_miranda_v3_mod.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr


def test_only_face_normal_tile_and_icon_differ_from_v2() -> None:
    """v2 intermediate vs shipped v3: the face-normal tile (D123) and the D141 menu icon.

    v3 installs the owner's edited icon (single-level 128x128 DXT5); the v2 intermediate
    composes its BGRA8 icon from the atlas. Every other member stays byte-identical.
    """
    v2 = {k.removeprefix(f"{V2_PREFIX}/"): v for k, v in _members(bmv2.ensure_miranda_v2()).items()}
    v3 = {k.removeprefix(f"{V3_PREFIX}/"): v for k, v in _members(V3_PACK).items()}
    assert set(v2) == set(v3)

    nm_key = f"{HILA_DIR}/{STEM}_head_nm.texture"
    icon_key = "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture"
    for key in v2:
        if key not in (nm_key, icon_key):
            assert v3[key] == v2[key], f"{key} should match v2"

    assert v3[icon_key] != v2[icon_key], "v3 ships the edited icon, v2 the composed one"
    assert v3[icon_key][:4] == b"DDS " and v3[icon_key][84:88] == b"DXT5"

    v2_nm = np.asarray(Image.open(io.BytesIO(v2[nm_key])).convert("RGBA"), np.uint8)
    v3_nm = np.asarray(Image.open(io.BytesIO(v3[nm_key])).convert("RGBA"), np.uint8)
    assert v2_nm.shape == v3_nm.shape

    face = atlas_mod.HEAD_TILES["face"]
    assert not np.array_equal(
        v3_nm[face.y:face.y + face.h, face.x:face.x + face.w],
        v2_nm[face.y:face.y + face.h, face.x:face.x + face.w],
    ), "face normal tile should differ from v2"

    for name, tile in atlas_mod.HEAD_TILES.items():
        if name == "face":
            continue
        assert np.array_equal(
            v3_nm[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w],
            v2_nm[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w],
        ), f"non-face normal tile {name!r} should match v2"
