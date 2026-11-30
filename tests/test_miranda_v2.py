"""`Miranda_Custom_over_Hila_v2`: the owner's Blender-scene head over Hila, and its digest.

Two layers, like `tests/test_arivus_v2.py`:

* the tracked digest `references/miranda_v2/head.json` — that it still describes
  `references/characters/Miranda.blend` (its sha256 is checked on read, so a stale digest
  fails here rather than in a pack nobody rebuilt), and what it is against the accepted XPS
  source: the head is the same head, and only the hair below the jaw has moved.
* the shipped zip through the codec — Hila's unit with her `g_head` replaced, two atoms on
  one material group, three weights summing to one, atoms inside their own vertex blocks, a
  doubled masked atom, head-only bounds, and every file the XPS pack does not draw through
  byte-identical to it (the `.object`s, both material configs and both atlases).

Neither layer needs Blender: the digest is the scene, quantised, and `head_digest.read`
refuses one whose scene hash has moved. Geometry is compared by position, not by UV: the
atlas repeats UVs across mirror islands (11,493 distinct keys for 13,075 hair vertices), so a
UV key can name two different vertices. The packed model stores positions as float32, so the
tolerance is a hundredth of a centimetre, well under a millimetre on screen.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "pd2-las"))
sys.path.insert(0, str(REPO / "tools" / "pd2-port"))

import diesel_model as dm  # noqa: E402
import head_digest  # noqa: E402
import xps_head_plans as plans  # noqa: E402

DIGEST = REPO / "references" / "miranda_v2" / "head.json"
PACK = REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila_v2.zip"
XPS_PACK = REPO / "dist" / "Miranda" / "Miranda_Custom_over_Hila.zip"
UNIT = "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female/npc_criminal_ecp_female"
UNIT_DIR = UNIT.rsplit("/", 1)[0]

HEAD = 0
HAIR = 1


@pytest.fixture(scope="module")
def digest() -> head_digest.HeadDigest:
    return head_digest.read(DIGEST)


@pytest.fixture(scope="module")
def plan_mesh():
    """The XPS plan's merged mesh and the per-triangle cutout flags the builder splits by."""
    mesh, _images, parts, _scale, _translation = plans.build_parts(plans.MIRANDA_CUSTOM)
    cut = np.concatenate([np.full(len(part.tris), part.cutout) for part in parts])
    triangles = np.vstack([np.asarray(part.tris, np.int64) + base for part, base in zip(
        parts, np.cumsum([0] + [len(part.positions) for part in parts[:-1]]))])
    return {
        "positions": np.asarray(mesh["verts"], np.float64),
        "uv": np.asarray(mesh["uvs"], np.float64),
        "cutout": cut,
        "triangles": triangles,
    }


def _used(triangles: np.ndarray, material: np.ndarray, wanted: int) -> np.ndarray:
    """The vertex indices one material's triangles draw."""
    return np.unique(triangles[material == wanted].ravel())


# --- the digest ---------------------------------------------------------------------------

def test_the_digest_still_describes_the_blend_it_names(digest):
    document = digest.document
    assert document["format"] == head_digest.FORMAT
    assert document["source"]["path"] == "references/characters/Miranda.blend"
    assert (REPO / document["source"]["path"]).is_file()
    assert digest.positions.shape == (document["counts"]["vertices"], 3)
    assert len(digest.triangles) == document["counts"]["triangles"]
    # the scene's two material slots, in the order its triangles index them
    assert document["materials"] == ["mtr_head", "mtr_hair"]
    counts = document["counts"]["triangles_per_material"]
    assert counts["0"] + counts["1"] == document["counts"]["triangles"]
    assert (digest.triangle_material == HEAD).sum() == counts["0"]
    # the counts the accepted XPS head carries, so a different scene cannot pass silently
    assert len(_used(digest.triangles, digest.triangle_material, HEAD)) == 10275
    assert len(_used(digest.triangles, digest.triangle_material, HAIR)) == 13075
    normals = np.linalg.norm(digest.normals, axis=1)
    assert np.abs(normals - 1.0).max() <= 1e-3


def _coverage(theirs: np.ndarray, ours: np.ndarray, tolerance: float = 0.01) -> float:
    """The share of `ours` with a `theirs` vertex within tolerance, on a grid hash.

    Position equality, not UV pairing: the atlas repeats UVs across mirror islands (11,493
    distinct keys for 13,075 hair vertices), so a UV key can name two different vertices.
    """
    grid: dict[tuple[int, int, int], list[int]] = {}
    for j, point in enumerate(theirs):
        grid.setdefault((int(np.floor(point[0] / tolerance)), int(np.floor(point[1] / tolerance)),
                         int(np.floor(point[2] / tolerance))), []).append(j)
    found = 0
    for point in ours:
        cell = (int(np.floor(point[0] / tolerance)), int(np.floor(point[1] / tolerance)),
                int(np.floor(point[2] / tolerance)))
        hit = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in grid.get((cell[0] + dx, cell[1] + dy, cell[2] + dz), ()):
                        if float(np.linalg.norm(point - theirs[j])) <= tolerance:
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    break
            if hit:
                break
        found += hit
    return found / len(ours)


def _radius(theirs: np.ndarray, ours: np.ndarray, z: float, band: float = 1.5) -> tuple[float, float]:
    """90th-percentile radius in XY of each cloud's vertices within `band` of `z`."""
    def p90(points):
        keep = np.abs(points[:, 2] - z) <= band
        assert keep.any(), f"no vertices at z {z}"
        return float(np.percentile(np.linalg.norm(points[keep][:, :2], axis=1), 90))
    return p90(theirs), p90(ours)


def test_only_the_hair_moved_against_the_xps_source(digest, plan_mesh):
    """The scene re-opens the D118 head; the edit is the hair, which is now left out.

    Against the XPS plan's own merged mesh (before its builder runs): the hair agrees with
    the source at the crown and sits centimetres further out below the jaw, the opposite of
    what the plan's `break_hair_at_collar` does to the cards. The head is *not* compared to
    the plan here — the accepted pack carries that builder's collar blend on its neck as
    well, and the digest is the accepted head, which the pack test below measures.
    """
    hair_ids = _used(digest.triangles, digest.triangle_material, HAIR)
    plan_hair = plan_mesh["positions"][np.unique(plan_mesh["triangles"][plan_mesh["cutout"]].ravel())]
    ours = digest.positions[hair_ids]

    for z, least in ((155.0, 3.0), (160.0, 2.0), (165.0, 1.0)):
        source_r, ours_r = _radius(plan_hair, ours, z)
        assert ours_r - source_r >= least, f"z {z}: {source_r:.2f} -> {ours_r:.2f} cm"
    for z in (175.0, 180.0, 185.0):
        source_r, ours_r = _radius(plan_hair, ours, z)
        assert abs(ours_r - source_r) <= 0.5, f"z {z}: the crown moved ({source_r:.2f} -> {ours_r:.2f})"

    # the shape a render and a build log see: wider than the source, its lowest tip lifted
    assert ours[:, 0].min() <= -17.0 and ours[:, 0].max() >= 16.5
    assert ours[:, 2].min() >= 148.0
    assert ours[:, 2].max() >= 189.0
    assert plan_hair[:, 0].min() > ours[:, 0].min()
    assert plan_hair[:, 0].max() < ours[:, 0].max()


# --- the pack -----------------------------------------------------------------------------

def _members(zip_path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(zip_path) as zf:
        return {name.split("/", 1)[1]: zf.read(name) for name in zf.namelist()}


def _head(model_bytes: bytes):
    mf = dm.ModelFile.read(model_bytes)
    for section in mf.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if md.get("name_hash") != dm.hash64("g_head"):
            continue
        pg = dm.decode_passthroughgp(mf.by_id(md["passthroughgp"]).payload)
        geometry = dm.decode_geometry(mf.by_id(pg["geometry"]).payload)
        topology = dm.decode_topology(mf.by_id(pg["topology"]).payload)
        return mf, md, geometry, topology
    raise AssertionError("no g_head drawable")


def _atom_arrays(zip_path: Path, atom: int):
    """`(uv, positions)` of one atom of the shipped `g_head`."""
    _mf, md, geometry, _topology = _head(_members(zip_path)[f"{UNIT}.model"])
    span = md["atoms"][atom]
    block = slice(span["base_vertex"], span["base_vertex"] + span["slice_len"])
    return (np.asarray(geometry["uv0"], np.float64)[block],
            np.asarray(geometry["verts"], np.float64)[block],
            np.asarray(geometry["normals"], np.float64)[block])


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_pack_differs_from_the_xps_pack_only_in_geometry_and_icon():
    """The unit's XML, both material configs and both atlases are the accepted build's bytes."""
    ours, theirs = _members(PACK), _members(XPS_PACK)
    assert set(ours) == set(theirs)
    same = {name for name in ours if ours[name] == theirs[name]}
    assert same == {
        f"{UNIT}.object",
        f"{UNIT}_menu.object",
        f"{UNIT_DIR}/mtr_criminal_ecp_female.material_config",
        f"{UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config",
        f"{UNIT}_head_df.texture",
        f"{UNIT}_head_nm.texture",
    }
    assert set(ours) - same == {
        f"{UNIT}.model",
        f"{UNIT}_menu.model",
        "guis/dlcs/ecp/textures/pd2/blackmarket/icons/characters/ecp_female.texture",
    }, sorted(set(ours) - same)


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_shipped_head_is_one_head_with_the_digests_hair(digest):
    """Two atoms on one group, the digest's hair in the masked one, doubled as the cards need."""
    members = _members(PACK)
    assert len(members) == 9, sorted(members)   # 2 models, 2 objects, 2 configs, 2 maps, 1 icon
    for member in (f"{UNIT}.model", f"{UNIT}_menu.model"):
        mf, md, geometry, topology = _head(members[member])
        atoms = md["atoms"]
        assert len(atoms) == 2
        assert [atom["material_id"] for atom in atoms] == [0, 1]
        group = dm.decode_material_group(mf.by_id(md["matgroup"]).payload)
        names = {dm.decode_material(mf.by_id(i).payload)["name_hash"] for i in group["material_ids"]}
        assert names == {dm.hash64("mtr_head"), dm.hash64("mtr_hair")}
        # one-sided cards in the scene, doubled in the pack
        assert atoms[HAIR]["tri_count"] == 2 * digest.document["counts"]["triangles_per_material"]["1"]

        indices = np.asarray(topology["indices"], np.int64).reshape(-1, 3)
        cursor = 0
        for atom in atoms:
            block = indices[cursor:cursor + atom["tri_count"]]
            assert block.min() >= atom["base_vertex"]
            assert block.max() < atom["base_vertex"] + atom["slice_len"]
            cursor += atom["tri_count"]
        assert cursor == len(indices)

        verts = np.asarray(geometry["verts"], np.float64)
        hair = slice(atoms[HAIR]["base_vertex"],
                     atoms[HAIR]["base_vertex"] + atoms[HAIR]["slice_len"])
        assert verts[hair, 0].min() <= -17.0 and verts[hair, 0].max() >= 16.5
        assert verts[hair, 2].min() >= 148.0

    hair_ids = _used(digest.triangles, digest.triangle_material, HAIR)
    _packed_uv, packed_verts, _normals = _atom_arrays(PACK, HAIR)
    # the pack stores positions as float32; the digest's 1e-5 cm survives it inside 0.01 cm
    assert _coverage(digest.positions[hair_ids], packed_verts) >= 0.999
    assert _coverage(packed_verts, digest.positions[hair_ids]) >= 0.999


@pytest.mark.skipif(not XPS_PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_digest_head_is_the_accepted_packs_head(digest):
    """The scene's opaque half is `Miranda_Custom_over_Hila`'s atom 0, vertex for vertex.

    That is what makes this a hair edit rather than a second head: the two packs' faces are
    the same coordinates, and `test_only_the_hair_moved_against_the_xps_source` above says
    where the geometry does differ. The accepted pack is the reference, not the plan: its
    builder's collar blend reaches the neck as well, and the scene carries that.
    """
    _uv, accepted, _normals = _atom_arrays(XPS_PACK, HEAD)
    head_ids = _used(digest.triangles, digest.triangle_material, HEAD)
    assert _coverage(accepted, digest.positions[head_ids]) >= 0.999
    assert _coverage(digest.positions[head_ids], accepted) >= 0.999


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_head_atom_is_the_accepted_heads_and_the_pack_is_head_only():
    """The opaque half is the D118 head within float32 storage; the pack reaches no further."""
    _uv, ours_verts, _ = _atom_arrays(PACK, HEAD)
    _uv, theirs_verts, _ = _atom_arrays(XPS_PACK, HEAD)
    assert _coverage(theirs_verts, ours_verts) >= 0.999
    assert _coverage(ours_verts, theirs_verts) >= 0.999

    all_verts = np.asarray(_head(_members(PACK)[f"{UNIT}.model"])[2]["verts"], np.float64)
    assert all_verts[:, 2].min() > 140.0, "the pack reaches below the neck"
    assert all_verts[:, 2].max() > 184.0, "the pack does not reach the crown"


@pytest.mark.skipif(not PACK.is_file(), reason="dist/ is absent from this sandbox snapshot")
def test_the_head_has_three_weights_that_sum_to_one_and_orthonormal_tangents():
    _mf, _md, geometry, _topology = _head(_members(PACK)[f"{UNIT}.model"])
    weights = np.asarray(geometry["blendweights"], np.float64)
    assert weights.shape[1] == 3
    assert np.allclose(weights.sum(axis=1), 1.0, atol=1e-5)
    assert weights.min() >= 0.0

    normals = np.asarray(geometry["normals"], np.float64)
    u = np.asarray(geometry["uvdir_u"], np.float64)
    v = np.asarray(geometry["uvdir_v"], np.float64)
    assert np.abs((u * v).sum(axis=1)).max() <= 0.02
    assert np.abs((normals * u).sum(axis=1)).max() <= 0.02
    assert np.abs((normals * v).sum(axis=1)).max() <= 0.02
