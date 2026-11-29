"""One 2048² head atlas built from hand-placed source tiles.

Every shipped head-over pack replaces the *same* two vanilla texture resources
(`..._head_df` and `..._head_nm`), so all of a head's maps have to live in one
2048² BC3 atlas each. The existing packs hard-code their layout as slice
assignments (`head_df_atlas[0:1024, 0:1024] = ...`); this module keeps the same
layout in a table of named tiles so two builders that assemble a head from
different numbers of XPS meshes can share it.

Tiles are given in image pixels with the origin at the top left, which is how
the arrays are sliced, and `HeadAtlasTile` converts to Diesel coordinates.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

import dds

SIZE = 2048
#: every tile sits on a 16-texel boundary so a BC3 block never crosses two tiles
GRID = 16


@dataclass(frozen=True)
class Tile:
    x: int
    y: int
    w: int
    h: int


#: The atlas every head pack of the 2026-11 generation uses. The top half is
#: opaque (the `mtr_head` atom), the bottom half is the cutout (`mtr_hair` /
#: `mtr_lashes`): `ALPHA_MASKED` reads the same atlas with an external ref, and a
#: merged atom cannot be both.
HEAD_TILES: dict[str, Tile] = {
    "face":   Tile(0, 0, 1024, 1024),
    "teeth":  Tile(1024, 0, 1024, 512),
    "eyes":   Tile(1024, 512, 512, 512),
    # The throat/neck shell has its own map in both sources and must not share a
    # tile with the scalp: the first mesh on a tile would hand its texture to
    # every later one, and a scalp map on a neck reads as a black collar.
    "neck":   Tile(1536, 512, 512, 512),
    "hair":   Tile(0, 1024, 1024, 1024),
    "lashes": Tile(1024, 1024, 512, 512),
    "scalp":  Tile(1536, 1024, 512, 512),
}

#: Neutral opaque texel for the normal atlas: flat up, no gloss.
NEUTRAL_NM = np.array([255, 128, 0, 128], np.uint8)


def check_tiles(tiles: dict[str, Tile]) -> None:
    """Fail loudly on overlaps and misalignment — a bad table is invisible until in game."""
    names = sorted(tiles)
    for i, a in enumerate(names):
        t = tiles[a]
        if not (0 <= t.x and 0 <= t.y and t.x + t.w <= SIZE and t.y + t.h <= SIZE):
            raise ValueError(f"tile {a!r} lies outside the {SIZE}² atlas")
        if t.x % GRID or t.y % GRID or t.w % GRID or t.h % GRID:
            raise ValueError(f"tile {a!r} is not aligned to the {GRID}-texel block grid")
        for b in names[i + 1:]:
            o = tiles[b]
            if (t.x < o.x + o.w and o.x < t.x + t.w
                    and t.y < o.y + o.h and o.y < t.y + t.h):
                raise ValueError(f"tiles {a!r} and {b!r} overlap")


def fit_image(img: Image.Image, size: tuple[int, int]) -> np.ndarray:
    """RGBA array in the tile's shape, stretched to fit and V-flipped to image order.

    XPS textures are stored bottom-up like the UVs they go with; the atlas
    slices are top-down, so one flip here and one negation of V at the very end
    keeps the two consistent.
    """
    w, h = size
    im = img.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if im.size != (w, h):
        im = im.resize((w, h), Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.uint8).copy()


def build(
    tiles: dict[str, Tile],
    images: dict[str, np.ndarray],
    *,
    normal: bool,
    cutout_tiles: set[str] = frozenset(),
    solid_alpha: int = 18,
    cutout_alpha: int = 255,
    cutout_coverage: float | dict[str, float] = 0.25,
) -> np.ndarray:
    """Compose the RGBA atlas from tile arrays (image order, tile-sized, RGBA).

    `cutout_coverage` is one threshold for every cutout tile, or a per-tile map.
    It is worth setting per tile: a hair sheet is a broad opaque mass where a low
    threshold costs nothing, while a lash fan is a spray of thin strands where a
    low threshold turns the gaps into card. Miranda's lashes measure 0.231
    coverage at 0.5 against vanilla Hila's own lash diffuse at 0.231 (>= 64 of
    255), which is why lashes are cut at 0.5 and hair at 0.25.
    """
    check_tiles(tiles)
    blank = NEUTRAL_NM.copy() if normal else np.zeros(4, np.uint8)
    out = np.empty((SIZE, SIZE, 4), np.uint8)
    out[:, :] = blank
    for name, tile in tiles.items():
        if name not in images:
            continue
        arr = images[name]
        if arr.shape[:2] != (tile.h, tile.w):
            raise ValueError(f"{name}: image is {arr.shape[1]}x{arr.shape[0]}, tile is {tile.w}x{tile.h}")
        out[tile.y:tile.y + tile.h, tile.x:tile.x + tile.w] = arr
    if normal:
        out[:, :, 0] = 255
        out[:, :, 2] = 0
        return out
    # The opaque half carries gloss in its alpha (<= 28, under the DXT5 test);
    # the cutout half carries coverage, which the masked material thresholds.
    for name in tiles:
        t = tiles[name]
        if name in cutout_tiles:
            sel = out[t.y:t.y + t.h, t.x:t.x + t.w]
            a = sel[:, :, 3]
            coverage = (cutout_coverage.get(name, 0.25) if isinstance(cutout_coverage, dict)
                        else cutout_coverage)
            sel[:, :, 3] = np.where(a >= int(255 * coverage), cutout_alpha, 0)
        else:
            out[t.y:t.y + t.h, t.x:t.x + t.w, 3] = np.minimum(
                out[t.y:t.y + t.h, t.x:t.x + t.w, 3], solid_alpha)
    return out


def encode(arr: np.ndarray) -> bytes:
    """2048² BC3 DDS with a full mip chain.

    The chain is a plain box filter, the same one every other head pack ships:
    `ALPHA_MASKED` thresholds the cutout half, so the half-covered texels a box
    filter produces in the hair tiles read as coverage, not as grey haze.
    """
    arr = np.ascontiguousarray(arr, np.uint8)
    if arr.shape != (SIZE, SIZE, 4):
        raise ValueError(f"expected a {SIZE}x{SIZE} RGBA atlas, got {arr.shape}")
    return dds.pack_dds(dds.mip_payloads_from_image(arr), SIZE)
