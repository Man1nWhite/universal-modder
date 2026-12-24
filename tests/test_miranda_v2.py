"""`tools/build_miranda_v2_mod.py`: the owner's Blender-sculpted Miranda head library (D124, D125, D137).

The `Miranda_over_Hila_v2` pack was retired in D156 once `Miranda Lawson_over_Hila` (the same
head with the owner's face-normal tile, D137) superseded it; the module stays as the
library v3 builds from. It reads the tracked mesh digest `references/miranda_v2/head_v2.json`
(extracted from `references/characters/Miranda.blend`) and carries the passes v3 applies:

* **the source** — the tracked digest matches `references/characters/Miranda.blend` sha256
  and counts (`23,350` verts, `19,496` opaque `mtr_head` tris, `20,176` single-sided
  `mtr_hair` tris);
* **`upright_neck_normals` / `level_neck_tone`** — the D137 junction fixes, unit-tested
  here: the throat normals' downward tilt is levelled in the neck tile, and the neck
  diffuse's darkening toward the jaw is flattened against its own z 157..162 reference
  without moving the tile's median or its alpha.

The shipped pack's geometry, container, material-group, atlas, skinning and GLB
invariants live in `tests/test_miranda_v3.py`, on the pack that ships them.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_miranda_v2_mod as bmv2  # noqa: E402
import xps_head_atlas as xa  # noqa: E402

MESH = ROOT / "references/miranda_v2/head_v2.json"
BLEND = ROOT / "references/characters/Miranda.blend"


def test_the_module_is_a_library_not_a_pack_builder():
    """D156 retired the v2 pack: the module no longer declares a pack, a CLI or a build."""
    assert not hasattr(bmv2, "PACK")
    assert not hasattr(bmv2, "main")
    assert not hasattr(bmv2, "build")


def test_digest_matches_blend_and_counts():
    doc = json.loads(MESH.read_text(encoding="utf-8"))
    assert doc["source"]["blend"] == "references/characters/Miranda.blend"
    assert doc["source"]["blend_sha256"] == hashlib.sha256(BLEND.read_bytes()).hexdigest()
    assert doc["counts"] == {
        "vertices": 23350,
        "triangles": 39672,
        "atom0_triangles": 19496,
        "atom1_triangles": 20176,
    }
    mesh = bmv2.read_mesh()
    assert mesh["positions"].shape == (23350, 3)
    assert mesh["normals"].shape == (23350, 3)
    assert mesh["uv"].shape == (39672, 3, 2)
    z = mesh["positions"][:, 2]
    assert 147.5 <= z.min() <= 149.0 and 188.5 <= z.max() <= 190.5


def test_scene_atoms_split_opaque_and_cutout_meshes():
    mesh = bmv2.read_mesh()
    atom0, atom1 = bmv2.scene_atoms(mesh)
    assert len(atom0["tris"]) == 19496 and len(atom1["tris"]) == 20176
    assert len(atom0["verts"]) == 10275 and len(atom1["verts"]) == 13075


def test_upright_neck_normals_levels_only_the_tilt():
    tile = xa.HEAD_TILES["neck"]
    neck_uv = ((tile.x + tile.w / 2) / 2048.0, 1.0 - (tile.y + tile.h / 2) / 2048.0)
    atom0 = {
        "verts": np.array(
            [[0.0, 10.0, 165.0], [0.0, 10.0, 165.0], [0.0, 10.0, 155.0]], np.float32
        ),
        "normals": np.array(
            [[0.0, 0.6, -0.8], [0.0, 0.6, -0.8], [0.0, 0.6, -0.8]], np.float32
        ),
        "uvs": np.array([neck_uv, (0.1, 0.1), neck_uv], np.float32),
        "tris": np.array([[0, 1, 2]], np.int32),
    }
    out = bmv2.upright_neck_normals(atom0)
    n = np.asarray(out["normals"], np.float64)
    # in the band and in the tile: tilt levelled toward -0.12, azimuth kept
    assert -0.35 < float(n[0, 2]) < -0.10 and float(n[0, 1]) > 0.9 and float(n[0, 0]) == 0.0
    # outside the neck tile, and below the band inside it: untouched
    assert np.allclose(n[1], [0.0, 0.6, -0.8]) and np.allclose(n[2], [0.0, 0.6, -0.8])
    assert np.array_equal(np.asarray(out["verts"]), np.asarray(atom0["verts"]))


def test_level_neck_tone_flattens_the_gradient_and_keeps_the_level():
    from types import SimpleNamespace

    tile = xa.HEAD_TILES["neck"]
    img = np.zeros((tile.h, tile.w, 4), np.uint8)
    img[:, :, 3] = 255
    rows = np.arange(tile.h, dtype=np.float64)
    # an island down the tile's middle, skin darkening steadily upward
    grad = 210.0 - (tile.h - rows) * 0.18
    img[:, 100:400, 0] = np.clip(grad, 0, 255).astype(np.uint8)[:, None]
    img[:, 100:400, 1] = np.clip(grad * 0.76, 0, 255).astype(np.uint8)[:, None]
    img[:, 100:400, 2] = np.clip(grad * 0.63, 0, 255).astype(np.uint8)[:, None]

    def px_uv(px: float, py: float) -> tuple[float, float]:
        return ((tile.x + px) / 2048.0, 1.0 - (tile.y + py) / 2048.0)

    # quad over the island: z 156 at the bright (low) edge, z 170 at the dark edge
    corners = [(100.0, 400.0, 156.0), (400.0, 400.0, 156.0),
               (400.0, 100.0, 170.0), (100.0, 100.0, 170.0)]
    part = SimpleNamespace(
        tile="neck",
        positions=np.array([[0.0, 0.0, c[2]] for c in corners], np.float64),
        uvs=np.array([px_uv(c[0], c[1]) for c in corners], np.float64),
        tris=np.array([[0, 1, 2], [0, 2, 3]], np.int64),
    )
    skin = (img[:, :, 0] > 120) & (img[:, :, 0] - img[:, :, 2] > 30)
    median_before = np.median(img[skin, :3].astype(np.float64), axis=0)

    out = bmv2.level_neck_tone({"neck": img}, [part])
    levelled = np.asarray(out["neck"], np.float64)
    median_after = np.median(levelled[skin, :3], axis=0)
    assert np.all(np.abs(median_after - median_before) <= 3.0), (median_before, median_after)
    low = levelled[380:400, 200, 0]    # z ~157 texels
    high = levelled[110:130, 200, 0]   # z ~169 texels
    assert float(np.median(high)) >= float(np.median(low)) - 30.0, (np.median(low), np.median(high))
    # alpha untouched, input not mutated
    assert int(np.asarray(out["neck"])[:, :, 3].min()) == 255
    assert int(img[120, 200, 0]) < 180
