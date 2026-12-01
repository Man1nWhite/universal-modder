"""`Miranda_over_Hila_v3.zip`: v2's accepted head with the owner's supplied face normal.

The pack is `Miranda_over_Hila_v2` rebuilt through `HeadPlan.normal_overrides`, so the
contract is an identity and a difference:

* **the identity** — geometry, skinning, materials, icon and diffuse atlas are v2's
  bytes, because the same builder and the same scene digest produce them. Every
  member except the normal atlas must be byte-identical to `Miranda_over_Hila_v2.zip`,
  and v2 itself must still rebuild to its own tracked bytes (the face override is
  named by this pack, not in the plan v2's builder uses);
* **the difference** — only the `face` tile of the normal atlas moves, it moves to the
  supplied map's X (alpha) and Y (green), the six other tiles keep v2's bytes, the
  conversion is the pack-wide one (`X -> alpha`, `Y` inverted, red white, blue black),
  and the map the source scene carries is genuinely not what ships (a re-encode would
  pass an equality test against the scene and say nothing).
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "tools"),
    str(ROOT / "tools" / "pd2-las"),
    str(ROOT / "tools" / "pd2-port"),
]

import build_miranda_v3_mod as bmv3  # noqa: E402
import build_xps_head_mods as bxps  # noqa: E402
import dds  # noqa: E402
import xps_head_atlas as atlas  # noqa: E402
import xps_head_plans as plans  # noqa: E402
from dist_paths import dist_path  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from status import target as make_target  # noqa: E402

V2 = dist_path(ROOT, "Miranda_over_Hila_v2.zip")
V3 = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
SUPPLIED = ROOT / bmv3.FACE_NORMAL
PREFIX = "Miranda over Hila v3"
HILA_DIR = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female"
STEM = "npc_criminal_ecp_female"
EXPECTED_FILES = {
    "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture",
    f"{HILA_DIR}/{STEM}.model",
    f"{HILA_DIR}/{STEM}_menu.model",
    f"{HILA_DIR}/{STEM}.object",
    f"{HILA_DIR}/{STEM}_menu.object",
    f"{HILA_DIR}/mtr_criminal_ecp_female.material_config",
    f"{HILA_DIR}/mtr_criminal_ecp_female_cc.material_config",
    f"{HILA_DIR}/{STEM}_head_df.texture",
    f"{HILA_DIR}/{STEM}_head_nm.texture",
}
NM_TILES = tuple(atlas.HEAD_TILES)


def _members(pack: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(pack) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


@lru_cache(maxsize=1)
def _v2() -> dict[str, bytes]:
    return _members(V2)


@lru_cache(maxsize=1)
def _v3() -> dict[str, bytes]:
    return _members(V3)


def _normal_mip0(pack_members: dict[str, bytes]) -> np.ndarray:
    data = pack_members[f"{HILA_DIR}/{STEM}_head_nm.texture"]
    assert data[:4] == b"DDS "
    return dds.decode_dxt5(data[128:128 + 512 * 512 * 16], 2048, 2048)


def _tile(nm: np.ndarray, name: str) -> np.ndarray:
    t = atlas.HEAD_TILES[name]
    return nm[t.y:t.y + t.h, t.x:t.x + t.w]


def test_pack_is_tracked_and_matches_sidecar():
    assert V3.is_file(), f"{V3.relative_to(ROOT)} is missing"
    verify_checksum(V3, ROOT)
    assert make_target(V3.stem) == "miranda_v3"


def test_zip_inventory_is_the_v2_layout_under_the_v3_prefix():
    files = _v3()
    assert set(files) == EXPECTED_FILES
    with zipfile.ZipFile(V3) as zf:
        assert all(name.startswith(f"{PREFIX}/") for name in zf.namelist())


def test_only_the_normal_atlas_moved_against_v2():
    """`"make v3"` is v2's head: every member but `_head_nm.texture` is v2's bytes."""
    v2, v3 = _v2(), _v3()
    assert set(v2) == set(v3)
    moved = sorted(rel for rel in v2 if v2[rel] != v3[rel])
    assert moved == [f"{HILA_DIR}/{STEM}_head_nm.texture"], moved
    assert len(v3[moved[0]]) == len(v2[moved[0]])


def test_only_the_face_tile_of_the_normal_atlas_moved():
    nm2, nm3 = _normal_mip0(_v2()), _normal_mip0(_v3())
    for name in NM_TILES:
        a, b = _tile(nm2, name), _tile(nm3, name)
        changed = int((a != b).any(axis=2).sum())
        if name == "face":
            assert changed > 500_000, f"face tile barely moved: {changed} texels"
        else:
            assert changed == 0, f"{name} tile moved: {changed} texels"


def test_the_shipped_face_normal_is_the_supplied_map_in_the_pd2_packing():
    from PIL import Image

    with Image.open(SUPPLIED) as im:
        source = np.asarray(im.convert("RGBA"), np.uint8)
    assert source.shape == (512, 512, 4)
    expected = atlas.fit_image(Image.fromarray(source), (1024, 1024))
    expected = dds.pd2_normal_channels(expected, invert_y=True)

    face = _tile(_normal_mip0(_v3()), "face")
    # BC3 keeps the channels: red stays white, blue stays black, and the kept X/Y
    # gradients track the supplied map. Measured on the shipped bytes: X is off by
    # 0.11 of a level on average and Y by 0.89 (the green channel's 6-bit colour
    # endpoints); the 1.5 tolerance is the codec, not slack, and a map that was not
    # read through the override misses it by whole levels.
    assert set(np.unique(face[..., 0]).tolist()) == {255}
    assert set(np.unique(face[..., 2]).tolist()) == {0}
    assert float(np.abs(face[..., 3].astype(int) - expected[..., 3].astype(int)).mean()) <= 1.5
    assert float(np.abs(face[..., 1].astype(int) - expected[..., 1].astype(int)).mean()) <= 1.5
    # ... and it is the supplied map's relief, not the source scene's under the same name.
    scene_face = bxps._normal_atlas(bmv3.bmv2.SCENE_PLAN, {})
    scene_face = _tile(scene_face, "face")
    assert float(np.abs(face[..., 3].astype(int) - scene_face[..., 3].astype(int)).mean()) >= 2.0


def test_v2_keeps_the_scene_plan_and_v3_names_one_override():
    """The supplied map is v3's, not the plan's: v2's builder pins the scene's own slots."""
    plan = plans.MIRANDA_CUSTOM
    assert plan.normal_overrides.get("face") == (bmv3.FACE_NORMAL, None)
    assert bmv3.bmv2.SCENE_PLAN.normal_overrides == {}
    assert bmv3.PLAN.normal_overrides == {"face": (bmv3.FACE_NORMAL, None)}
    assert bmv3.PLAN.parts == plan.parts and bmv3.PLAN.card_art == plan.card_art


def test_the_override_is_read_and_a_missing_one_is_an_error():
    read = bxps._normal_override_image(plans.MIRANDA_CUSTOM, "face")
    assert read is not None and read.shape == (512, 512, 4)
    assert bxps._normal_override_image(plans.MIRANDA_CUSTOM, "hair") is None

    import dataclasses

    missing = dataclasses.replace(
        plans.MIRANDA_CUSTOM, normal_overrides={"face": ("references/textures/not_here.png", None)}
    )
    with pytest.raises(FileNotFoundError):
        bxps._normal_override_image(missing, "face")


def test_v2_and_v3_still_rebuild_to_their_tracked_bytes():
    import subprocess

    for script in (ROOT / "tools" / "build_miranda_v2_mod.py", ROOT / "tools" / "build_miranda_v3_mod.py"):
        proc = subprocess.run([sys.executable, str(script), "--check"], cwd=ROOT,
                              capture_output=True, text=True)
        assert proc.returncode == 0, proc.stdout + proc.stderr


def test_the_supplied_png_is_pinned_by_digest():
    """A different upload changes the shipped relief, so the file is pinned, not just named."""
    assert len(SUPPLIED.read_bytes()) == 302531
    assert hashlib.sha256(SUPPLIED.read_bytes()).hexdigest() == (
        "c55ce9a9202eb961a661186ec10c46bc6b65090a8ba3ae1ac1e8d6b74e3bb1fb"
    )
