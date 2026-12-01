"""`Miranda_over_Hila_v3.zip`: v2 with the supplied face normal map only."""
from __future__ import annotations

import subprocess
import sys
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las"), str(ROOT / "tools" / "pd2-port")]

import build_miranda_v2_mod as bmv2  # noqa: E402
import dds  # noqa: E402
import xps_head_atlas as atlas  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

PACK_V2 = dist_path(ROOT, "Miranda_over_Hila_v2.zip")
PACK_V3 = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
FACE_NORMAL = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"
PREFIX_V3 = "Miranda over Hila v3"
HILA_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
STEM = "npc_criminal_ecp_female"
NORMAL_MEMBER = f"{HILA_DIR}/{STEM}_head_nm.texture"


@lru_cache(maxsize=2)
def _members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


def _mip0(payload: bytes) -> np.ndarray:
    size = 2048
    nbytes = (size // 4) * (size // 4) * 16
    assert payload[:4] == b"DDS " and payload[84:88] == b"DXT5"
    return dds.decode_dxt5(payload[128:128 + nbytes], size, size)


def test_pack_is_registered_and_matches_its_sidecar():
    assert PACK_V3.is_file(), f"{PACK_V3.relative_to(ROOT)} is missing"
    verify_checksum(PACK_V3, ROOT)
    assert make_target(PACK_V3.stem) == "miranda_v3"

    with zipfile.ZipFile(PACK_V3) as zf:
        assert all(name.startswith(f"{PREFIX_V3}/") for name in zf.namelist())
        assert len(zf.namelist()) == 9


def test_v3_reuses_v2_everywhere_except_the_normal_atlas():
    v2, v3 = _members(PACK_V2), _members(PACK_V3)
    assert set(v3) == set(v2)
    changed = {name for name in v2 if v2[name] != v3[name]}
    assert changed == {NORMAL_MEMBER}


def test_face_normal_tile_uses_the_supplied_map_with_the_pd2_swizzle():
    assert bmv2.FACE_NORMAL_V3 == FACE_NORMAL
    with Image.open(FACE_NORMAL) as source:
        source_map = atlas.fit_image(source, (1024, 1024))
    expected = dds.pd2_normal_channels(source_map, invert_y=True)

    actual = _mip0(_members(PACK_V3)[NORMAL_MEMBER])[:1024, :1024]
    v2_face = _mip0(_members(PACK_V2)[NORMAL_MEMBER])[:1024, :1024]

    # DXT5 quantization is small relative to the differences from the archived XPS map.
    green_error = np.abs(actual[:, :, 1].astype(np.int16) - expected[:, :, 1].astype(np.int16))
    x_error = np.abs(actual[:, :, 3].astype(np.int16) - expected[:, :, 3].astype(np.int16))
    old_green_error = np.abs(v2_face[:, :, 1].astype(np.int16) - expected[:, :, 1].astype(np.int16))
    old_x_error = np.abs(v2_face[:, :, 3].astype(np.int16) - expected[:, :, 3].astype(np.int16))

    assert np.all(actual[:, :, 0] == 255)  # DXT5nm's unused red channel
    assert np.all(actual[:, :, 2] == 0)    # DXT5nm's unused blue channel
    assert float(green_error.mean()) < 1.2
    assert float(x_error.mean()) < 0.2
    assert float(old_green_error.mean()) > 4.0 * float(green_error.mean())
    assert float(old_x_error.mean()) > 4.0 * float(x_error.mean())


def test_v3_builder_reproduces_the_pack():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_miranda_v3_mod.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
