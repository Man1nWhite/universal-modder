"""V3 replaces only Miranda v2's face normal map, not her geometry or other art."""
import io
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/pd2-port"))
sys.path.insert(0, str(ROOT / "tools/pd2-las"))
import xps_head_atlas as atlas  # noqa: E402

V2 = ROOT / "dist/Miranda/Miranda_over_Hila_v2.zip"
V3 = ROOT / "dist/Miranda/Miranda_over_Hila_v3.zip"
NORMAL = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female/npc_criminal_ecp_female_head_nm.texture"
SOURCE = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"


def members(path):
    with zipfile.ZipFile(path) as z:
        return {name.split("/", 1)[1]: z.read(name) for name in z.namelist()}


def test_only_normal_texture_changes():
    before, after = members(V2), members(V3)
    assert before.keys() == after.keys()
    assert {name for name in before if before[name] != after[name]} == {NORMAL}
    with Image.open(io.BytesIO(before[NORMAL])) as im:
        old = np.asarray(im.convert("RGBA"))
    with Image.open(io.BytesIO(after[NORMAL])) as im:
        new = np.asarray(im.convert("RGBA"))
    t = atlas.HEAD_TILES["face"]
    assert t.x == t.y == 0
    assert np.array_equal(old[t.h:, :], new[t.h:, :])
    assert np.array_equal(old[:t.h, t.w:], new[:t.h, t.w:])
    assert np.mean(np.abs(old[:t.h, :t.w].astype(float) - new[:t.h, :t.w])) > 0.5


def test_face_tile_uses_supplied_normal_with_diesel_swizzle():
    data = members(V3)[NORMAL]
    with Image.open(io.BytesIO(data)) as im:
        actual = np.asarray(im.convert("RGBA"))[:1024, :1024]
    with Image.open(SOURCE) as im:
        original = atlas.fit_image(im, (1024, 1024))
    # PD2 DXT5nm: X in alpha, DirectX Y inverted in green. Allow BC3 loss.
    for target, expected in ((actual[:, :, 3], original[:, :, 0]),
                             (actual[:, :, 1], 255 - original[:, :, 1])):
        err = np.abs(target.astype(np.int16) - expected.astype(np.int16))
        assert err.mean() < 4
    assert data[:4] == b"DDS " and int.from_bytes(data[28:32], "little") == 12


def test_v3_rebuild_matches():
    proc = subprocess.run([sys.executable, str(ROOT / "tools/build_miranda_v3_mod.py"), "--check"],
                          cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
