#!/usr/bin/env python3
"""Read XNALara/XPS binary models — the format both 2026-11-29 head sources ship in.

Two archives under `references/characters/` carry a head this repository now builds
a pack from, and neither is a format anything here could read before:

* `Geralt armor set.zip` — the Witcher 3 Nilfgaardian armour set, XPS XNAaraL,
  version 2.15 (tangents on disk, four bone weights per vertex).
* `Miranda Lawson Custom Outfit.zip` — Mass Effect 2's Miranda in a custom outfit,
  XPS XNAaraL, version 3.15 (no tangents, a per-vertex weight count in front of the
  indices).

Both are Generic_Item v2 files. The container is documented in GLLara
(`Documentation/XNALara Model File Format.md`); this module reads the subset those two
files use — header, bones, meshes, vertices, faces — and refuses anything else instead of
guessing:

    magic          uint32  323232
    major, minor   uint16, uint16
    tool           string  "XNAaraL"
    unknown_count  uint32  # of u32 that follow the three strings
    three strings  (machine, user, file-->file paths)
    u32 * unknown_count
    bone_count     uint32
    bones          string name, uint16 parent, float3 default position (model space)
    mesh_count     uint32
    meshes         string name, uint32 uv_layers, uint32 textures,
                   textures (string file, uint32 uv_layer),
                   uint32 vertex_count, vertices, uint32 element_count, uint32 elements[]

and a vertex is

    float3 position, float3 normal, uint8 rgba, float2 uv * uv_layers,
    [float4 tangent * uv_layers]        # only when minor <= 12 and major <= 2
    [uint16 weight_count]               # only when major >= 3
    uint16 bone_index[n], float bone_weight[n]    (n = weight_count or 4)

A string is a length prefix (7 bits per byte, low byte first, top bit continues) and
then that many bytes of UTF-8; there is no terminator. Positions are centimetres in the
scene's own Y-up convention, *not* PAYDAY 2's; the builder that places a head into a
heister unit is the one that converts (`tools/build_xps_head_mods.py`).

`python tools/pd2-las/xps.py <file.xps>` prints what the file holds, which is how a new
source is inspected before a builder is pointed at it.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

MAGIC = 323232
#: bones per vertex when the file does not carry a count (major < 3)
FIXED_WEIGHT_COUNT = 4


class XpsFormatError(ValueError):
    """The bytes are not the Generic_Item v2 subset this reader understands."""


def _varint(data: bytes, offset: int) -> tuple[int, int]:
    """A string length: 7 bits per byte, low byte first, the top bit meaning 'more'."""
    value = shift = 0
    while True:
        if offset >= len(data):
            raise XpsFormatError("a string length ran past the end of the file")
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
        shift += 7


def _string(data: bytes, offset: int) -> tuple[str, int]:
    length, offset = _varint(data, offset)
    end = offset + length
    if end > len(data):
        raise XpsFormatError("a string ran past the end of the file")
    return data[offset:end].decode("utf-8", "replace"), end


def parse_render_group(name: str) -> int:
    """The XPS render group encoded in a mesh name, or -1.

    XPS writes every mesh as `<index>_<mesh name>_<shader group>_<uv layers>_<...>`
    (e.g. `40_geralt head_0.1_16_16`): the field before the two trailing integers is
    the mesh group, which picks the shader and says which texture slot is which —
    `0.x` opaque, `1` generic, `2` metal, `3` face, `5` multilayer (hair). The two
    sources here name their slots `_d01`/`_n01`/`_s01`, but the group is the only
    statement about *alpha and metalness* the file makes, so the reader keeps it.
    """
    parts = name.rsplit("_", 3)
    if len(parts) != 4:
        return -1
    try:
        return int(float(parts[1]))
    except ValueError:
        return -1


@dataclass
class XpsMesh:
    """One mesh of the scene: its own vertex buffer, its own faces, its own textures."""

    name: str
    render_group: int               # the trailing `_<group>_` in the name (XPS mesh group)
    textures: list[tuple[str, int]]
    positions: np.ndarray       # (n, 3) float32, centimetres, the scene's Y-up space
    normals: np.ndarray         # (n, 3) float32, the same space
    colors: np.ndarray          # (n, 4) uint8
    uv: np.ndarray              # (n, uv_layers, 2) float32, top-left origin (v down)
    bone_index: np.ndarray      # (n, max_weights) uint16, 0 where unused
    bone_weight: np.ndarray     # (n, max_weights) float32, 0 where unused
    weight_count: np.ndarray    # (n,) uint16
    triangles: np.ndarray       # (t, 3) uint32, indices into this mesh's vertices

    @property
    def uv_layers(self) -> int:
        return int(self.uv.shape[1])

    def slot(self, suffix: str) -> str:
        """The texture whose file name ends in `suffix` (`_d01`, `_n01`, ...), else ""."""
        for name, _ in self.textures:
            stem = name.rsplit(".", 1)[0].lower()
            if stem.endswith(suffix):
                return name
        return ""

    def texture(self, index: int = 0) -> str:
        return self.textures[index][0] if len(self.textures) > index else ""

    def summary(self) -> str:
        low = self.positions.min(axis=0)
        high = self.positions.max(axis=0)
        return (
            f"{self.name[:44]:46s} v={len(self.positions):6d} tris={len(self.triangles):6d} "
            f"grp={self.render_group} w<={int(self.weight_count.max(initial=0))} "
            f"x[{low[0]:.2f},{high[0]:.2f}] y[{low[1]:.2f},{high[1]:.2f}] z[{low[2]:.2f},{high[2]:.2f}] "
            f"tex={[name for name, _ in self.textures][:3]}"
        )


@dataclass
class XpsModel:
    """A whole XPS scene: the header we read, the skeleton, the meshes."""

    version: tuple[int, int]
    tool: str
    bones: list[dict] = field(default_factory=list)     # name, parent, position
    meshes: list[XpsMesh] = field(default_factory=list)
    bytes_read: int = 0
    size: int = 0

    @property
    def has_tangents(self) -> bool:
        """Whether a vertex carries `uv_layers` float4 tangents.

        XPS dropped them in 2.13: both tracked sources are `*.15`, and their vertex
        strides say so (Geralt 60 B = position, normal, colour, UV, four indices and
        four weights; Miranda 62 B = the same plus the two-byte weight count).
        """
        major, minor = self.version
        return (major, minor) <= (2, 12)

    @property
    def variable_weights(self) -> bool:
        return self.version[0] >= 3


def read_bytes(data: bytes) -> XpsModel:
    """Parse one XPS file. Raises `XpsFormatError` on anything outside the documented subset."""
    offset = 0

    def take(fmt: str):
        nonlocal offset
        size = struct.calcsize("<" + fmt)
        if offset + size > len(data):
            raise XpsFormatError(f"ran past the end of the file reading {fmt!r}")
        values = struct.unpack_from("<" + fmt, data, offset)
        offset += size
        return values

    magic, = take("I")
    if magic != MAGIC:
        raise XpsFormatError(
            f"magic {magic:#x} is not Generic_Item v2 ({MAGIC}); a bare XNALara .mesh is not supported"
        )
    major, minor = take("HH")
    tool, offset = _string(data, offset)
    unknown_count, = take("I")
    for _ in range(3):
        _, offset = _string(data, offset)
    # `unknown_count` settings dwords follow the three strings: the game's saved
    # settings and default pose. No builder here reads them, and skipping them by
    # count keeps a file that puts more than three strings in the header readable.
    take(f"{unknown_count}I")

    bone_count, = take("I")
    bones = []
    for _ in range(bone_count):
        name, offset = _string(data, offset)
        parent, = take("h")
        position = take("3f")
        bones.append({"name": name, "parent": int(parent), "position": position})

    has_tangents = (major, minor) <= (2, 12)
    variable_weights = major >= 3

    mesh_count, = take("I")
    meshes = []
    for _ in range(mesh_count):
        name, offset = _string(data, offset)
        uv_layers, texture_count = take("II")
        textures = []
        for _ in range(texture_count):
            texture, offset = _string(data, offset)
            uv_layer, = take("I")
            textures.append((texture, int(uv_layer)))
        if uv_layers == 0:
            raise XpsFormatError(f"{name!r} has no UV layer")
        vertex_count, = take("I")

        # The fixed-stride layout (a skeleton, four weights, no per-vertex count,
        # no tangents — Geralt's v2.15 path) decodes in one structured `frombuffer`
        # instead of a Python loop per vertex. The values are the same little-endian
        # floats/ints the loop read, so the arrays are bit-identical; the NaN/zero
        # normal repair below runs on them in the same order. The general case
        # (variable weights, tangents, or no skeleton) keeps the loop.
        if bone_count and not variable_weights and not has_tangents:
            vertex_dtype = np.dtype([
                ("position", "<f4", 3),
                ("normal", "<f4", 3),
                ("color", "u1", 4),
                ("uv", "<f4", (uv_layers, 2)),
                ("bone_index", "<u2", FIXED_WEIGHT_COUNT),
                ("bone_weight", "<f4", FIXED_WEIGHT_COUNT),
            ])
            stride = vertex_dtype.itemsize
            if offset + vertex_count * stride > len(data):
                raise XpsFormatError(f"{name!r}: vertex buffer ran past the end of the file")
            rows = np.frombuffer(data, vertex_dtype, count=vertex_count, offset=offset)
            offset += vertex_count * stride
            positions = rows["position"].copy()
            normals = rows["normal"].copy()
            colors = rows["color"].copy()
            uv = rows["uv"].copy()
            counts = np.full(vertex_count, FIXED_WEIGHT_COUNT, np.uint16)
            bone_index = rows["bone_index"].copy()
            bone_weight = rows["bone_weight"].copy()
            index_columns = None
        else:
            positions = np.empty((vertex_count, 3), np.float32)
            normals = np.empty((vertex_count, 3), np.float32)
            colors = np.empty((vertex_count, 4), np.uint8)
            uv = np.empty((vertex_count, uv_layers, 2), np.float32)
            counts = np.zeros(vertex_count, np.uint16)
            index_columns, weight_columns = [], []
            for v in range(vertex_count):
                positions[v] = take("3f")
                normals[v] = take("3f")
                colors[v] = take("4B")
                for layer in range(uv_layers):
                    uv[v, layer] = take("2f")
                if has_tangents:
                    take(f"{4 * uv_layers}f")
                if bone_count:
                    if variable_weights:
                        count, = take("H")
                        counts[v] = count
                        index_columns.append(take(f"{count}H"))
                        weight_columns.append(take(f"{count}f"))
                    else:
                        counts[v] = FIXED_WEIGHT_COUNT
                        index_columns.append(take(f"{FIXED_WEIGHT_COUNT}H"))
                        weight_columns.append(take(f"{FIXED_WEIGHT_COUNT}f"))
        # A few authored normals are (NaN, NaN, NaN) — Geralt's hair 03 carries
        # six such vertices. They are repaired once here, at the edge of the file
        # format, so every consumer gets a usable normal: fall back to the vertex's
        # own direction from the head's centre, then to straight up.
        finite = np.isfinite(normals).all(axis=1)
        if not finite.all():
            centre = positions[np.isfinite(positions).all(axis=1)].mean(axis=0)
            fallback = positions - centre
            fallback /= np.maximum(np.linalg.norm(fallback, axis=1, keepdims=True), 1e-9)
            fallback[~np.isfinite(fallback).all(axis=1)] = (0.0, 1.0, 0.0)
            normals[~finite] = fallback[~finite]
        zero = np.linalg.norm(normals, axis=1) < 1e-6
        if zero.any():
            normals[zero] = (0.0, 1.0, 0.0)

        # The field counts *faces*; the array after it holds three vertex indices
        # per face, so it is three times as long (Geralt mesh 0: 5592 faces /
        # 16776 corners, which is what lands the next mesh name exactly on its
        # varint). XNALara's notes call this "numElements"; XPS writes triangles.
        face_count, = take("I")
        corner_count = 3 * face_count
        if offset + 4 * corner_count > len(data):
            raise XpsFormatError(f"{name!r}: {face_count} faces ran past the end of the file")
        triangles = np.frombuffer(
            data, np.uint32, count=corner_count, offset=offset
        ).reshape(-1, 3).astype(np.int64).copy()
        offset += 4 * corner_count

        if index_columns is not None:
            width = max((len(row) for row in index_columns), default=0) if bone_count else 0
            bone_index = np.zeros((vertex_count, max(width, 1)), np.uint16)
            bone_weight = np.zeros((vertex_count, max(width, 1)), np.float32)
            for v, (indices, weights) in enumerate(zip(index_columns, weight_columns)):
                bone_index[v, : len(indices)] = indices
                bone_weight[v, : len(weights)] = weights
        if not bone_count:
            counts = np.zeros(vertex_count, np.uint16)

        if len(triangles) and int(triangles.max()) >= vertex_count:
            raise XpsFormatError(
                f"{name!r}: an element indexes vertex {int(triangles.max())} of {vertex_count}"
            )
        meshes.append(
            XpsMesh(name, parse_render_group(name), textures, positions, normals, colors, uv,
                    bone_index, bone_weight, counts, triangles)
        )

    model = XpsModel((major, minor), tool, bones, meshes, bytes_read=offset, size=len(data))
    trailing = len(data) - offset
    if trailing < 0:
        raise XpsFormatError("the mesh stream overran the file")
    # The format carries trailing data after the last mesh (a pose/settings block the
    # game does not need); it is reported, never parsed.
    model.trailing = trailing  # type: ignore[attr-defined]
    return model


def read(path: str | Path) -> XpsModel:
    return read_bytes(Path(path).read_bytes())


def main() -> None:
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: xps.py <file.xps>")
    model = read(sys.argv[1])
    print(
        f"version {model.version[0]}.{model.version[1]} tool={model.tool!r} "
        f"bones={len(model.bones)} meshes={len(model.meshes)} "
        f"tangents={model.has_tangents} variable_weights={model.variable_weights} "
        f"consumed={model.bytes_read}/{model.size}"
    )
    for index, bone in enumerate(model.bones[:12]):
        print(f"  bone {index:3d} {bone['name']!r} parent={bone['parent']}")
    if len(model.bones) > 12:
        print(f"  ... {len(model.bones) - 12} more bones")
    for mesh in model.meshes:
        print(" ", mesh.summary())


if __name__ == "__main__":
    main()
