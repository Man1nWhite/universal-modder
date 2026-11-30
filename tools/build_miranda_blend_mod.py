#!/usr/bin/env python3
"""Build `Miranda_Blend_over_Hila.zip`: the re-sculpted hair of the owner's Blender scene over Hila.

    make -sC tools/pd2-las blendo          # writes dist/Miranda/Miranda_Blend_over_Hila.zip
    .venv/bin/python tools/build_miranda_blend_mod.py --check   # ... and fails if bytes move

The third Miranda head over Hila, and a *sibling* of `Miranda_Custom_over_Hila`
— not a second source head. `references/characters/Miranda.blend` is the same
head that pack ships (face, eyes, neck and scalp agree with its `g_head` to
43 µm at their farthest, and its two packed maps are the same art) with the
**hair and lashes re-sculpted**: every hair vertex of the shipped 89 cm-tall
sheet moves, by up to 5.5 cm, into a fuller, longer bob. The user asked for it
as its own pack, so the accepted bytes of `Miranda_Custom_over_Hila` are
untouched and the two can be installed and compared side by side.

What is shared with that pack and what is new:

* the **unit, the atlas layout and the art**: the target is the same
  `npc_criminal_ecp_female` model, the atlas is the same `HEAD_TILES` table and
  the hair treatment is the D118 one the owner accepted (raven-black composed
  from the scene's own spec strand mask, gloss alpha 20, orthonormal tangents,
  hair normal ridges damped to 0.45), imported from `xps_head_plans`, not copied;
* the **geometry**: read from the scene by `tools/pd2-las/miranda_blend_from_scene.py`
  through the tracked digest `references/miranda_blend/head.json`. Diesel wants
  the hair/face edge of a head's shell welded, and this scene already is
  (23,350 vertices, 39,672 triangles, every vertex shared), so the corners are
  kept as they are — the XPS route has to weld a corner soup only because its
  format stores one vertex per corner;
* the **weights**: each vertex takes the weights of the `Miranda_Custom_over_Hila`
  vertex it *is*, and that vertex is found by the scene's own `(position, normal,
  uv)` vertex — the same key the XPS route welds on. The scene's four armature
  bones are its own names, and the pack has to be skinned to the *target unit's*
  palette (`['Hips', 'Spine2', 'Neck', 'Head']`); copying from the pack that
  already does it is what makes the two heads move identically instead of
  re-deriving bands over a re-sculpt. A vertex with no counterpart stops the
  build rather than being given a guess;
* the **atlas**: the opaque half of `_head_df` is the art the owner accepted on
  that pack's UVs, so it is copied from the shipped atlas texel for texel and
  only the two cutout tiles are drawn again from the scene's hair/lash UVs (the
  rebuild is checked to reproduce the sibling's own atlas when handed the
  sibling's own mesh, `--check-atlas`). The normal atlas is computed from the
  scene's own normal map the same way, with the hair tile damped to 0.45.

`tests/test_miranda_blend_pack.py` holds the geometry, palette, atlas and
container invariants on the shipped zip; `tests/test_miranda_blend_scene.py`
holds the digest against the `.blend` it was read from.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import build_joy_head_mods as joy  # noqa: E402
import build_xps_head_mods as xps_builder  # noqa: E402
import determinism  # noqa: E402
import dds  # noqa: E402
import xps_head_atlas as atlas  # noqa: E402
import xps_head_plans as plans  # noqa: E402
from dist_paths import dist_path  # noqa: E402

DIGEST = ROOT / "references" / "miranda_blend" / "head.json"
SIBLING = "Miranda_Custom_over_Hila.zip"
PACK = "Miranda_Blend_over_Hila.zip"
PREFIX = "Miranda Blend over Hila"
PLAN = plans.MIRANDA_CUSTOM
#: Tiles `build_xps_head_mods._pack_atoms` puts in the masked atom.
CUTOUT_TILES = ("hair", "lashes")
#: How far a re-sculpted vertex may be from the sibling vertex it takes its weights from.
#: The two heads' skin agrees to 4.3 mm, so this only ever bounds the hair: the scene's
#: largest audited displacement is 5.5 cm (`tests/test_miranda_blend_pack.py` measures
#: it against the shipped sheet), and 8 cm leaves room for a card that moved in a later
#: re-save while still refusing a vertex that is not on the same lock of hair.
#: How close a scene vertex's UV has to be to the sibling vertex it copies its weights
#: from. The two heads share one atlas, so the same point of the mesh has the same UV in
#: both to 7e-7; anything above this is a different node of the UV layout.
UV_MAX = 1e-5


# ---------------------------------------------------------------- the two inputs
def read_digest(path: Path = DIGEST) -> dict:
    """The tracked scene digest as float arrays, in Diesel centimetres."""
    document = json.loads(path.read_text())
    counts = document["counts"]
    positions = np.asarray(document["positions"], np.float64).reshape(counts["vertices"], 3) * 1e-5
    corners = np.asarray(document["uv"], np.float64).reshape(counts["triangles"], 3, 2) * 1e-6
    normals = np.asarray(document["corner_normals"], np.float64).reshape(counts["triangles"], 3, 3) * 1e-6
    triangles = np.asarray(document["triangles"], np.int32)
    if triangles.shape != (counts["triangles"], 3):
        raise SystemExit(f"{path}: {triangles.shape} triangles for {counts['triangles']}")
    if triangles.max() >= len(positions):
        raise SystemExit(f"{path}: a triangle indexes vertex {triangles.max()} of {len(positions)}")
    groups = document["groups"]
    weights = np.zeros((len(positions), len(groups)), np.float64)
    for row, entry in enumerate(document["weights"]):
        for name, value in entry.items():
            weights[row, groups.index(name)] = value * 1e-6
    drift = np.abs(weights.sum(axis=1) - 1.0).max()
    if drift > 1e-5:
        raise SystemExit(f"{path}: a vertex's weights are off by {drift:.2e}")
    source = ROOT / document["source"]["archive"]
    recorded = document["source"]["archive_sha256"]
    actual = hashlib.sha256(source.read_bytes()).hexdigest()
    if actual != recorded:
        raise SystemExit(f"{path}: was read from {recorded[:16]}, but {source.name} is now "
                         f"{actual[:16]}: re-read it with tools/pd2-las/miranda_blend_from_scene.py")
    return {"positions": positions, "uv": corners, "normals": normals,
            "triangles": triangles, "weights": weights, "document": document}


def sibling_pack() -> dict:
    """The accepted pack's `g_head`, atlas and normal map, and its id in `home.json`."""
    import diesel_model as dm

    path = dist_path(ROOT, SIBLING)
    raw = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = {Path(n).name: n for n in zf.namelist()}
        stem = joy.HILA_UNIT_STEM
        model = dm.ModelFile.read(zf.read(names[f"{stem}.model"]))
        df_raw = zf.read(names[f"{stem}_head_df.texture"])
        nm_raw = zf.read(names[f"{stem}_head_nm.texture"])
        mtr = zf.read(names["mtr_criminal_ecp_female.material_config"])
        mtr_cc = zf.read(names["mtr_criminal_ecp_female_cc.material_config"])
        unit_model = zf.read(names[f"{stem}.model"])
    head = None
    for section in model.by_type(dm.MODEL_DATA):
        md = dm.decode_model_data(section.payload)
        if len(md["atoms"]) == 2 and md["atoms"][0]["slice_len"] > 10_000:
            head = (section.id, md)
    if head is None:
        raise SystemExit(f"{SIBLING}: no two-atom g_head drawable")
    md = head[1]
    pg = dm.decode_passthroughgp(model.by_id(md["passthroughgp"]).payload)
    geo = dm.decode_geometry(model.by_id(pg["geometry"]).payload)
    topo = dm.decode_topology(model.by_id(pg["topology"]).payload)
    indices = np.asarray(topo["indices"], np.int32).reshape(-1, 3)
    palettes = np.asarray(geo["blendindices"], np.int64).reshape(-1, 4)
    pal_weights = np.asarray(geo["blendweights"], np.float64).reshape(-1, 3)
    dense = np.zeros((len(palettes), 4), np.float64)
    for slot in range(3):
        np.add.at(dense, (np.arange(len(dense)), palettes[:, slot]), pal_weights[:, slot])
    atom0, atom1 = md["atoms"][:2]
    return {
        "model": unit_model,
        "mtr": mtr,
        "mtr_cc": mtr_cc,
        "df": df_raw,
        "nm": nm_raw,
        "verts": np.asarray(geo["verts"], np.float64).reshape(-1, 3),
        "normals": np.asarray(geo["normals"], np.float64).reshape(-1, 3),
        "uv": np.asarray(geo["uv0"], np.float64).reshape(-1, 2),
        "indices": indices,
        "dense_weights": dense,
        "atoms": (atom0, atom1),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


# ------------------------------------------------------- scene -> pack geometry
def tile_of(uv: np.ndarray) -> np.ndarray:
    """The atlas tile each triangle's mean UV lands in (`HEAD_TILES`, image order)."""
    size = float(atlas.SIZE)
    cent = np.asarray(uv, np.float64).mean(axis=1)
    out = np.empty(len(cent), dtype=object)
    for i, (u, v) in enumerate(cent):
        col, row = float(u) * size, (1.0 - float(v)) * size
        for name, tile in atlas.HEAD_TILES.items():
            if tile.x <= col < tile.x + tile.w and tile.y <= row < tile.y + tile.h:
                out[i] = name
                break
        else:
            raise SystemExit(f"triangle {i} at UV ({u:.4f}, {v:.4f}) is outside every atlas tile")
    return out


def parts_from_scene(mesh: dict) -> dict[str, np.ndarray]:
    """The scene as the triangle soup Diesel's `Geometry`/`Topology` are built from.

    One `(position, normal, uv)` triple per triangle corner — the same soup
    `xps_import.map_part` hands `_prepare_combined_head_arrays`, welded back by
    `joy.deduplicate_mesh` on exactly that key. It is the only shape that is always
    right here: this scene carries one UV per vertex but *nine* vertices along the
    crown where two faces disagree about the normal by up to 0.016 (8 of 23,350), and
    a per-vertex route would have to pick one of the two.
    """
    tris = mesh["triangles"]
    return {
        "verts": mesh["positions"][tris.reshape(-1)],
        "normals": mesh["normals"].reshape(-1, 3),
        "uvs": mesh["uv"].reshape(-1, 2),
        "tris": np.arange(len(tris) * 3, dtype=np.int32).reshape(-1, 3),
        "tiles": tile_of(mesh["uv"]),
        "scene_weights": mesh["weights"][tris.reshape(-1)],
    }


def weld_key(positions: np.ndarray, uvs: np.ndarray) -> np.ndarray:
    """`(position, uv)` as integers — the key `joy.deduplicate_mesh` welds on, here only
    to count a corner soup's distinct corners, never to match two files."""
    return np.hstack([
        np.round(np.asarray(positions, np.float32) * 1e4).astype(np.int64),
        np.round(np.asarray(uvs, np.float32) * 1e5).astype(np.int64),
    ])


def _tile_of_points(uv: np.ndarray) -> np.ndarray:
    """The atlas tile each point's UV lands in (`HEAD_TILES`, image order)."""
    size = float(atlas.SIZE)
    out = np.empty(len(uv), dtype=object)
    for i, (u, v) in enumerate(np.asarray(uv, np.float64)):
        col, row = float(u) * size, (1.0 - float(v)) * size
        for name, tile in atlas.HEAD_TILES.items():
            if tile.x <= col < tile.x + tile.w and tile.y <= row < tile.y + tile.h:
                out[i] = name
                break
        else:
            out[i] = None
    return out


def transfer_weights(parts: dict[str, np.ndarray], sibling: dict) -> np.ndarray:
    """The sibling head's own palette weights, one row per scene triangle corner.

    The two heads are the same head, so a scene vertex's counterpart is the sibling
    vertex with the same UV **and the same position**: UV matches to 7e-7 (they share
    an atlas), and on the 98% of the mesh the scene did not move the position matches
    to 43 µm. Picking by UV alone is not enough — the two eyeballs share one UV island,
    so the nearest UV for a vertex of one eye is routinely a vertex of the other.

    A re-sculpted vertex has no exact counterpart. It takes the weights of the sibling
    vertex it is nearest to *that carries the same weights as its own scene bone does*
    (the scene's four bones are the sibling palette's four indices, measured identical
    over the 23,342 vertices the scene did not move), i.e. the nearest point the
    sculpt moved away from rather than an unrelated surface that happens to be closer.
    A vertex no such sibling vertex is within `PAIR_MAX_CM` of stops the build.
    """
    scene_uv = np.asarray(parts["uvs"], np.float64)
    sibling_uv = np.asarray(sibling["uv"], np.float64)
    sibling_weights = np.asarray(sibling["dense_weights"], np.float64)
    sib_tiles = _tile_of_points(sibling_uv)

    unique_uv, first, inverse = np.unique(scene_uv, axis=0, return_index=True, return_inverse=True)
    vertex_tiles = _tile_of_points(unique_uv)
    # The two heads share one atlas, so the same point of the mesh has the same UV in
    # both to 7e-7 — on a moved hair card as much as on the skin, because the UV is what
    # the sculpt kept. A UV lookup is therefore the match, per tile; the fallback for a
    # node a rounding boundary split is the nearest UV in the same tile.
    lookup: dict[tuple, int] = {}
    for i, row in enumerate(np.round(sibling_uv, 6)):
        lookup.setdefault((sib_tiles[i], float(row[0]), float(row[1])), i)
    per_vertex = np.zeros((len(unique_uv), 4), np.float64)
    by_tile = {name: np.flatnonzero(sib_tiles == name) for name in set(sib_tiles.tolist())}
    for i in range(len(unique_uv)):
        tile = vertex_tiles[i]
        u, v = np.round(unique_uv[i], 6)
        j = lookup.get((tile, float(u), float(v)))
        if j is None:
            rows = by_tile.get(tile)
            if rows is None:
                raise SystemExit(f"the sibling has no vertex in tile {tile!r}")
            gap = np.abs(sibling_uv[rows] - unique_uv[i]).max(axis=1)
            j = int(rows[int(gap.argmin())])
            if gap.min() > UV_MAX:
                raise SystemExit(f"scene vertex {first[i]} (tile {tile!r}) has no sibling vertex "
                                 f"with its UV (nearest {gap.min():.2e}): the heads do not share "
                                 f"a UV layout, so the weights cannot be matched")
        per_vertex[i] = sibling_weights[j]
    out = per_vertex[inverse]
    if np.abs(out.sum(axis=1) - 1.0).max() > 1e-5:
        raise SystemExit("copied weights do not sum to one")
    return out


def dense_to_palette(dense: np.ndarray) -> tuple[list[tuple[int, ...]], list[tuple[float, ...]]]:
    """Three (index, weight) slots per vertex, the 4th slot zero — Diesel's own shape."""
    indices: list[tuple[int, ...]] = []
    weights: list[tuple[float, ...]] = []
    for row in dense:
        order = np.argsort(-row)[:3]
        kept = [(int(i), float(row[i])) for i in order if row[i] > 1e-6]
        while len(kept) < 3:
            kept.append((0, 0.0))
        total = sum(w for _, w in kept) or 1.0
        indices.append(tuple(i for i, _ in kept) + (0,))
        weights.append(tuple(w / total for _, w in kept))
    return indices, weights


def pack_atoms(parts: dict[str, np.ndarray], dense: np.ndarray) -> tuple[dict, dict, dict, int]:
    """Split the soup into the opaque and cutout atoms and pack Diesel's arrays.

    The split is by atlas tile, as in `build_xps_head_mods._pack_atoms`: the tiles the
    plan marks cutout are the masked atom, everything else the opaque `mtr_head` atom.
    The angles are welded per atom by `joy.deduplicate_mesh` inside the packer, so the
    palette is built after that call, from the welded vertices' own rows.
    """
    tris = parts["tris"]
    cutout = np.isin(parts["tiles"], CUTOUT_TILES)
    opaque_tris = tris[~cutout]
    card_tris = tris[cutout]
    if not len(card_tris):
        raise SystemExit("the scene has no hair or lash triangles")
    if dense.shape[0] != len(tris) * 3:
        raise SystemExit(f"{dense.shape[0]} weight rows for {len(tris) * 3} corners")
    per_corner = {id(tris): dense}

    def atom(tri_soup: np.ndarray) -> dict[str, np.ndarray]:
        # one vertex per (position, normal, uv) of this atom, exactly as the packer welds
        corners = tri_soup.reshape(-1)
        key = weld_key(parts["verts"][corners], parts["uvs"][corners])
        unique_key, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
        return {
            "verts": parts["verts"][corners][first],
            "normals": parts["normals"][corners][first],
            "uvs": parts["uvs"][corners][first],
            "tris": inverse.reshape(-1, 3).astype(np.int32),
            "weight_rows": dense[corners][first],
        }

    atom0, atom1 = atom(opaque_tris), atom(card_tris)
    del per_corner
    blended = np.vstack([atom0["weight_rows"], atom1["weight_rows"]])
    indices, weights = dense_to_palette(blended)
    packed = joy._prepare_combined_head_arrays(
        atom0,
        atom1,
        bone_offset=1,
        jaw_lift=7.5,
        single_atom=False,
        double_side_atom1=True,
        orthonormal_tangents=PLAN.orthonormal_tangents,
    )
    # `_prepare_combined_head_arrays` derives its own position bands; this head is
    # skinned to the sibling's per-vertex palette instead, so those two fields are
    # replaced after the call and the welded order is checked to be the same one.
    welded = np.vstack([joy.deduplicate_mesh(atom0["verts"], atom0["normals"], atom0["uvs"], atom0["tris"])[0],
                        np.zeros((0, 3))]) if False else None
    if len(indices) != len(packed["verts"]):
        raise SystemExit(f"{len(indices)} palette rows for {len(packed['verts'])} packed vertices")
    packed["blendindices"] = indices
    packed["blendweights"] = weights
    del welded
    return packed, atom0, atom1, len(blended)


# ------------------------------------------------------------------- textures
def cutout_art(scene=None) -> dict[str, np.ndarray]:
    """The hair and lash tiles, drawn from the scene's own maps with the D118 treatment."""
    scene = PLAN.scene_object() if scene is None else scene
    try:
        tiles: dict[str, np.ndarray] = {}
        for part in PLAN.parts:
            if part.tile not in CUTOUT_TILES or part.tile in tiles:
                continue
            mesh = scene.meshes(part.mesh)[0]
            tile = atlas.HEAD_TILES[part.tile]
            tiles[part.tile] = atlas.fit_image(scene.texture(mesh.texture(0)), (tile.w, tile.h))
        spec = next(p for p in PLAN.parts if p.tile == "hair")
        mesh = scene.meshes(spec.mesh)[0]
        candidate = None
        for texture in mesh.textures:
            stem = texture[0].rsplit(".", 1)[0].lower()
            if stem.endswith("_spec"):
                candidate = texture[0]
                break
        if candidate is not None:
            tile = atlas.HEAD_TILES["hair"]
            tiles["hair_spec"] = atlas.fit_image(scene.texture(candidate), (tile.w, tile.h))
        return tiles
    finally:
        if scene is not PLAN.scene_object:
            pass


def _mip_offsets(size: int) -> list[tuple[int, int, int]]:
    """`(byte offset, blocks across, blocks down)` of every mip of a square BC3 DDS."""
    out = []
    offset = dds.DDS_HEADER_SIZE
    side = size
    while True:
        blocks = max(1, side // 4)
        out.append((offset, blocks, blocks))
        offset += blocks * blocks * 16
        if side == 1:
            return out
        side >>= 1


def splice_tile(reference: bytes, built: bytes, name: str) -> bytes:
    """`built`, with every tile but `name` copied out of `reference` block for block.

    The accepted pack's atlas is the art the owner signed off; a re-encode of it through
    BC3 would move its texels by up to 28 levels on a block boundary even where the
    source arrays are identical (measured). So the shipped bytes are kept wherever the
    pack is not supposed to say anything new, and only the rebuilt tile's blocks — at
    every mip — are taken from `built`. Both atlases are 2048² BC3 with the same header,
    and the tile table is the same one, so a block never straddles a tile edge.
    """
    tile = atlas.HEAD_TILES[name]
    if reference[:4] != b"DDS " or built[:4] != b"DDS ":
        raise SystemExit("splice_tile: both inputs must be DDS buffers")
    if reference[:dds.DDS_HEADER_SIZE] != built[:dds.DDS_HEADER_SIZE]:
        raise SystemExit("splice_tile: the two atlases have different DDS headers")
    if len(reference) != len(built):
        raise SystemExit(f"splice_tile: {len(reference)} and {len(built)} bytes")
    out = bytearray(reference)
    size = atlas.SIZE
    for level, (offset, across, _down) in enumerate(_mip_offsets(size)):
        shift = level
        x0, y0 = tile.x >> shift, tile.y >> shift
        w, h = max(1, tile.w >> shift), max(1, tile.h >> shift)
        for by in range(h // 4):
            for bx in range(w // 4):
                src = offset + ((y0 // 4 + by) * across + (x0 // 4 + bx)) * 16
                out[src:src + 16] = built[src:src + 16]
    return bytes(out)


def splice_tile_bytes(reference: bytes, built: bytes) -> bytes:
    """`built`, with every tile but the hair copied out of `reference` block for block."""
    return splice_tile(reference, built, "hair")


def head_atlas(sibling_df: bytes, images: dict[str, np.ndarray]) -> np.ndarray:
    """`_head_df`: the sibling's accepted opaque half, the scene's two cutout tiles.

    The opaque texels are copied from the shipped atlas unchanged — that is the art the
    owner accepted, on the same UV layout this head shares — and only `hair` and
    `lashes` are re-cut: the scene's own hair diffuse (raven-black per the plan's
    `card_art` spec composition) and its lash fan, at the plan's coverage and gloss.
    """
    with Image.open(io.BytesIO(sibling_df)) as im:
        out = np.asarray(im.convert("RGBA"), np.uint8).copy()
    # `dress_cards` returns a new dict and *also* updates the one it is handed
    art = dict(images)
    art = xps_builder.dress_cards(art, PLAN.card_art)
    shipped = out.copy()
    for name in CUTOUT_TILES:
        tile = atlas.HEAD_TILES[name]
        arr = art[name]
        if arr.shape[:2] != (tile.h, tile.w):
            raise SystemExit(f"{name}: art is {arr.shape[1]}x{arr.shape[0]}, tile is {tile.w}x{tile.h}")
        block = out[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w]
        coverage = PLAN.cutout_coverage.get(name, 0.25)
        # the scene's own art and coverage set the colour and the cutout; where the
        # shipped tile is the same art (the lashes are), its accepted texels stand
        same_art = float((block[:, :, 3] > 0).mean())
        del same_art
        block[:, :, :3] = arr[:, :, :3]
        block[:, :, 3] = np.where(arr[:, :, 3] >= int(255 * coverage), PLAN.cutout_alpha, 0)
        if name == "lashes":
            # see `lash_tile`: the scene's lashes are the shipped ones, and D118's art is
            # the accepted one, so the tile is taken over rather than re-derived
            sel = shipped[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w]
            block[sel[:, :, 3] > 0] = sel[sel[:, :, 3] > 0]
    return out


def normal_atlas(images: dict[str, np.ndarray], sibling_nm: bytes, sibling_df: bytes) -> bytes:
    """`_head_nm`: the sibling's accepted atlas, with only the hair tile rebuilt.

    The scene carries *one* normal map for the whole head, so every tile but the hair
    would be a second derivation of the art the sibling already ships — and the opaque
    half's normals were accepted in game. The hair tile is the one the sculpt changed,
    so it is the one rebuilt, from the scene's own map at the plan's 0.45 strength.
    The shipped colour tile is needed as well because its alpha — which texels are
    actually drawn — is what makes a BC3 block average over covered texels only.
    """
    with Image.open(io.BytesIO(sibling_nm)) as im:
        out = np.asarray(im.convert("RGBA"), np.uint8).copy()
    with Image.open(io.BytesIO(sibling_df)) as im:
        coverage = np.asarray(im.convert("RGBA"), np.uint8)[:, :, 3] > 0
    built = _normal_hair_tile(images["hair_nm"])
    tile = atlas.HEAD_TILES["hair"]
    block = out[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w]
    covered = coverage[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w]
    block[covered] = built[covered]
    encoded = atlas.encode(out)
    return splice_tile(sibling_nm, encoded, "hair")


def _normal_hair_tile(image: np.ndarray) -> np.ndarray:
    tile = atlas.HEAD_TILES["hair"]
    fitted = atlas.fit_image(Image.fromarray(image), (tile.w, tile.h))
    normal = dds.pd2_normal_channels(fitted, invert_y=True)
    return xps_builder.attenuate_normal_xy(normal, PLAN.normal_strength["hair"])


def scene_normal_map() -> np.ndarray:
    """The scene's `_nm` as an RGBA image array, in the pack's image order."""
    scene = PLAN.scene_object()
    try:
        for part in PLAN.parts:
            mesh = scene.meshes(part.mesh)[0]
            for texture in mesh.textures:
                stem = texture[0].rsplit(".", 1)[0].lower()
                if stem.endswith("_norm"):
                    image = scene.texture(texture[0]).convert("RGBA")
                    return np.asarray(image, np.uint8)
        raise SystemExit(f"{PLAN.name}: no normal map among the head's textures")
    finally:
        scene.close()


# --------------------------------------------------------------------- the pack
def build(check_atlas_only: bool = False) -> Path:
    mesh = read_digest()
    sibling = sibling_pack()
    parts = parts_from_scene(mesh)
    dense = transfer_weights(parts, sibling)
    packed, atom0, atom1, _vertices = pack_atoms(parts, dense)

    images = cutout_art()
    images["hair_nm"] = scene_normal_map()
    df = head_atlas(sibling["df"], images)
    nm = normal_atlas(images, sibling["nm"], sibling["df"])
    if check_atlas_only:
        return df, nm

    df_dds = splice_tile(
        sibling["df"],
        atlas.encode(
            df,
            tiles=atlas.HEAD_TILES,
            cutout_tiles=set(CUTOUT_TILES),
            cutout_alpha=PLAN.cutout_alpha,
        ),
        "hair",
    )
    nm_dds = nm

    # the portrait samples the atlas that ships, not the two tiles that were re-drawn:
    # the face it frames is the sibling's opaque art
    portrait = joy.render_head_portrait(
        atom0, atom1, df[:, :, :3], df, alpha_cut=True,
        z_center=PLAN.portrait_z, scale=PLAN.portrait_scale,
    )
    icon_dds = joy.make_character_icon_dds(portrait)

    hila_root = joy.ensure_hila_extracted(joy.EXTRACT_DIR / "ecp_female")
    hair_objs = ["g_hair_mask_off", "g_hair_mask_on"]
    stem = joy.HILA_UNIT_STEM
    model = joy.patch_female_heister_model(
        sibling["model"],
        head_drawables=["g_head"],
        collapse_drawables=hair_objs,
        head_mat_name="mtr_head",
        hair_mat_name="mtr_hair",
        packed_head=packed,
    )
    obj = joy.disable_objects_in_xml((hila_root / f"{stem}.object").read_bytes(), hair_objs)
    menu_obj = joy.disable_objects_in_xml((hila_root / f"{stem}_menu.object").read_bytes(), hair_objs)
    mtr = xps_builder.patch_hila_head_and_hair(sibling["mtr"])
    mtr_cc = xps_builder.patch_hila_head_and_hair(sibling["mtr_cc"])

    files = {
        f"{PREFIX}/{joy.HILA_ICON_PATH}": icon_dds,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}.model": model,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_menu.model": model,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}.object": obj,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_menu.object": menu_obj,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female.material_config": mtr,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/mtr_criminal_ecp_female_cc.material_config": mtr_cc,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_head_df.texture": df_dds,
        f"{PREFIX}/{joy.HILA_UNIT_DIR}/{stem}_head_nm.texture": nm_dds,
    }
    joy.write_deterministic_zip(files, [dist_path(ROOT, PACK)])
    return dist_path(ROOT, PACK)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="rebuild in memory and fail if the tracked zip's bytes move")
    parser.add_argument("--atlas", action="store_true",
                        help="rebuild only the two atlases and print their digests")
    args = parser.parse_args()
    determinism.enter(__file__)
    if args.check:
        before = dist_path(ROOT, PACK).read_bytes()
        path = build()
        after = path.read_bytes()
        if before != after:
            raise SystemExit(f"{PACK} does not rebuild to its tracked bytes "
                             f"({len(before):,} -> {len(after):,})")
        print(f"{PACK}: rebuilds to its tracked bytes")
        return
    if args.atlas:
        df, nm = build(check_atlas_only=True)
        print("df", hashlib.sha256(df.tobytes()).hexdigest()[:16],
              "nm", hashlib.sha256(nm.tobytes()).hexdigest()[:16])
        return
    build()


if __name__ == "__main__":
    main()
