"""Read the No Beard archive's DDS maps for the Geralt v2 texture atlas.

The archive is a mixed-format source: `geralt_head_bm-2.dds`, the head normal/gloss maps,
and the eye maps are DXT1; `hair_d.dds` and `eyelashes.dds` are DXT5 cutouts; `beard_n.dds`
and `beard_d.dds` are DXT5. The v2 builder decodes the maps into measured atlas cells,
then writes the repo's DXT5 PAYDAY 2 `.texture` format with a complete mip chain. It does
not ship these source DDS files as a byte-for-byte replacement pack.
"""
from __future__ import annotations

import io
import struct

import numpy as np
from PIL import Image

import dds_encode


class DdsError(ValueError):
    """A DDS this module will not guess about."""


def read_dds(data: bytes) -> dict:
    """Header fields of a `DDS ` file, and where its payload starts."""
    if not data.startswith(b"DDS "):
        raise DdsError("not a DDS file")
    height, width, pitch, depth, mips = struct.unpack_from("<5I", data, 12)
    pf_flags, fourcc = struct.unpack_from("<I4s", data, 80)
    if not pf_flags & 0x4:
        raise DdsError("uncompressed DDS: the archive's maps are DXT1")
    return {"width": width, "height": height, "mips": max(1, mips),
            "fourcc": fourcc, "payload": 128}


def dds_pixels(data: bytes) -> np.ndarray:
    """Decode DDS mip 0 through Pillow as an RGBA uint8 array, without writing a scratch file."""
    header = read_dds(data)
    if header["fourcc"] not in (b"DXT1", b"DXT3", b"DXT5"):
        raise DdsError(f"{header['fourcc']!r}: only BC1/BC2/BC3 maps are read")
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            rgba = np.asarray(image.convert("RGBA"), dtype=np.uint8).copy()
    except Exception as exc:
        raise DdsError(f"Pillow cannot decode mip 0: {exc}") from exc
    if rgba.shape != (header["height"], header["width"], 4):
        raise DdsError(f"decoded image is {rgba.shape}, header says "
                       f"{header['width']}x{header['height']}")
    return rgba


def bc1_levels(data: bytes) -> list[tuple[np.ndarray, int, int]]:
    """Every mip level of a DXT1 DDS as `(blocks, width, height)`; blocks are `(h/4, w/4, 8)`."""
    header = read_dds(data)
    if header["fourcc"] != b"DXT1":
        raise DdsError(f"{header['fourcc']!r}: only DXT1 is read as source art")
    at = header["payload"]
    out = []
    width, height = header["width"], header["height"]
    for _ in range(header["mips"]):
        bw, bh = (width + 3) // 4, (height + 3) // 4
        need = bw * bh * 8
        if at + need > len(data):
            raise DdsError(f"mip chain ends at {at + need}, the file has {len(data)}")
        out.append((np.frombuffer(data[at:at + need], dtype=np.uint8).reshape(bh, bw, 8), width, height))
        at += need
        width, height = max(1, width // 2), max(1, height // 2)
    return out


def bc1_to_rgba(blocks: np.ndarray) -> np.ndarray:
    """Decode `(bh, bw, 8)` BC1 blocks to `(bh*4, bw*4, 3)` uint8 RGB, MS's own codebook."""
    bh, bw = blocks.shape[:2]
    raw = blocks.astype(np.int32)
    c0 = raw[..., 0] | (raw[..., 1] << 8)
    c1 = raw[..., 2] | (raw[..., 3] << 8)
    idx = raw[..., 4:8]
    def unpack565(v: np.ndarray) -> np.ndarray:
        r = (v >> 11) & 0x1F
        g = (v >> 5) & 0x3F
        b = v & 0x1F
        return np.stack([(r * 255 + 15) // 31, (g * 255 + 31) // 63, (b * 255 + 15) // 31], axis=-1).astype(np.float64)
    p0 = unpack565(c0)
    p1 = unpack565(c1)
    palette = np.stack([p0, p1, (2 * p0 + p1) / 3.0, (p0 + 2 * p1) / 3.0], axis=-2)    # (bh, bw, 4, 3)
    # reorder the 2-bit codes back to raster order inside the block
    codes = np.zeros((bh, bw, 16), dtype=np.int32)
    for i in range(16):
        byte = i // 4
        shift = (i % 4) * 2
        codes[..., i] = (idx[..., byte] >> shift) & 0x3
    picked = np.take_along_axis(palette, codes[..., None], axis=2).reshape(bh, bw, 4, 4, 3)
    return picked.transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 3).round().astype(np.uint8)


def _alpha_block(alpha: np.ndarray) -> np.ndarray:
    """An 8-byte BC3 alpha half from a `(4, 4)` uint8 block (the same layout `dds_encode` writes)."""
    return np.frombuffer(dds_encode._dxt5_alpha_encode(alpha), dtype=np.uint8)
