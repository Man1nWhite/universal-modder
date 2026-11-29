"""Read the No Beard archive's `geralt_head.nif`: the seven skinned head/hair shapes and their maps.

The archive (`references/geralt-v2/No_Beard_Version/No Beard Version-88913-1.zip`) ships a Skyrim head replacement:
one Gamebryo NIF, the five DDS maps it names, and an armour row that swaps a Skyrim head for
Geralt's. Nothing else in the repository reads a NIF; this module is the only reader, and it exists
because the pack is built from the archive's own geometry rather than from a second-hand export.

What the file is, measured (and pinned by `tests/test_geralt_nobeard.py`):

- header `Gamebryo File Format, Version 20.2.0.7`, Niftools 3ds Max 3.7.3, 56 blocks over 9 types;
- seven `NiTriShape`s: `Head002` (face, ears, neck and the back of the skull), `Inner Eye` (the eye
  sockets' inner liner), `Eye Balls`, `Eye Lash 1`, `Eye Lash 2`, `Short Pony Tail`, `Long Pony Tail`.
  The archive's "No Beard" edit is the absence of the `Short Beard` drawable a beard version carries:
  the same names minus that one;
- every shape is skinned to a two-bone palette, `NPC Spine2 [Spn2]` and `NPC Head [Head]` for the
  face, `NPC Head [Head]` alone for the rest;
- arrays are inline in `NiTriShapeData` (no `.bsa` read), 16-bit triangle indices, tangents present;
- vertex coordinates are in the NIF's model-space units, Z up, and the crown of the head is at z
131.37. The build does not apply a guessed inch conversion: it fits the eye-ball envelope to the
existing Rust `g_head` eye atlas, then records the uniform scale and translation with the measured
residuals. Every NiNode/NiTriShape local transform is retained so a future source revision cannot
silently change the coordinate frame.

The reader follows `nif.xml`'s field order for exactly this version and user version (20.2.0.7, user
version 12, user version 2 83) and refuses anything else rather than guess: a mis-read NIF silently
produces a head with the wrong UVs, which is the kind of fault nobody notices until in game.
"""
from __future__ import annotations

import struct
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


class NifError(ValueError):
    """A file this reader will not guess about."""


#: The one version stamp read: `Gamebryo File Format, Version 20.2.0.7`, little-endian.
VERSION = 0x14020007
#: The user version ("User Version") and Bethesda's "User Version 2" this reader's field order is
#: pinned to. Both change which fields exist, so a different pair is refused.
USER_VERSION = 12
USER_VERSION_2 = 83


@dataclass
class NifShape:
    """One `NiTriShape`: its name, arrays, UVs, the maps it names and the bones it is skinned to."""

    name: str
    vertices: np.ndarray            # (n, 3) float64, the file's own model-space units
    normals: np.ndarray             # (n, 3) float64, unit length
    uv: np.ndarray                  # (n, 2) float64, the file's own convention (see `uv_to_diesel`)
    triangles: np.ndarray           # (t, 3) int32, indices into the arrays above
    bones: tuple[str, ...] = ()     # skin palette, node names
    textures: dict[str, str] = field(default_factory=dict)   # slot -> the path the NIF names
    alpha: dict | None = None       # `NiAlphaProperty` flags/threshold, when the shape has one
    shader: dict = field(default_factory=dict)   # opacity, glossiness, specular strength
    block_index: int = -1
    translation: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation: tuple[float, ...] = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    scale: float = 1.0

    @property
    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        return self.vertices.min(axis=0), self.vertices.max(axis=0)

    def uv_to_diesel(self, atlas: tuple[float, float, float, float]) -> np.ndarray:
        """Map one vertex per NIF UV into a Diesel atlas cell.

        `atlas` is `(u_off, u_scale, v_off, v_scale)` in the atlas' top-down image space. Skyrim's
        UV origin is the top-left; this NIF repeats some maps on integer tiles, and its base head
        tile has v in `[-1, 0]`. Taking the fractional part of both coordinates handles both cases:
        `u_img = u mod 1`, `v_img = v mod 1` (so `-0.995` maps to `0.005`). Diesel stores
        `v = 1 - v_img` (the repo's standing convention). This pointwise helper does not split
        triangles that cross a tile boundary; the Geralt v2 mesh builder clips those polygons
        before using the same mapping, so interpolation never stretches across the whole cell.
        """
        u_off, u_scale, v_off, v_scale = atlas
        uv_img = self.uv - np.floor(self.uv)
        u = u_off + u_scale * uv_img[:, 0]
        v_img = uv_img[:, 1]
        return np.column_stack([u, 1.0 - (v_off + v_scale * v_img)])


@dataclass(frozen=True)
class NifNode:
    """One NiNode with its local transform and child block indices."""

    block_index: int
    name: str
    translation: tuple[float, float, float]
    rotation: tuple[float, ...]
    scale: float
    children: tuple[int, ...]


@dataclass
class Nif:
    """A read NIF: its version stamps, scene nodes and every `NiTriShape`."""

    version: int
    user_version: int
    user_version_2: int
    num_blocks: int
    shapes: list[NifShape]
    nodes: list[NifNode] = field(default_factory=list)

    @property
    def names(self) -> list[str]:
        return [s.name for s in self.shapes]

    def shape(self, name: str) -> NifShape:
        for shape in self.shapes:
            if shape.name == name:
                return shape
        raise NifError(f"no NiTriShape named {name!r}; the file has {', '.join(map(repr, self.names))}")


class _Reader:
    """Absolute-offset little-endian reader over the whole file, with the header's string table."""

    def __init__(self, data: bytes, at: int, strings: list[str]):
        self.data = data
        self.at = at
        self.strings = strings

    def take(self, n: int, what: str = "bytes") -> bytes:
        end = self.at + n
        if end > len(self.data):
            raise NifError(f"truncated at {self.at}: {what} needs {n} bytes, "
                           f"{len(self.data) - self.at} left")
        out = self.data[self.at:end]
        self.at = end
        return out

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return struct.unpack_from("<H", self.take(2))[0]

    def u32(self) -> int:
        return struct.unpack_from("<I", self.take(4))[0]

    def i32(self) -> int:
        return struct.unpack_from("<i", self.take(4))[0]

    def f32(self) -> float:
        return struct.unpack_from("<f", self.take(4))[0]

    def floats(self, count: int) -> np.ndarray:
        return np.frombuffer(self.take(4 * count), dtype="<f4").astype(np.float64)

    def boolean(self) -> bool:
        return self.u8() != 0

    def string(self) -> str:
        """`string` at 20.1.0.3 and later is a `StringOffset`: a `uint32` index into the table.

        `0xFFFFFFFF` is "no string" — the empty `Name` on a shader property or a shape — and is
        read as empty rather than as an index past the table.
        """
        index = self.u32()
        if index == 0xFFFFFFFF:
            return ""
        if index >= len(self.strings):
            raise NifError(f"string index {index} past the table's {len(self.strings)}")
        return self.strings[index]

    def sized(self) -> str:
        """`SizedString`: a `uint32` length and the text (the header's own strings)."""
        length = self.u32()
        if length > 0x1000:
            raise NifError(f"sized string claims {length} bytes at {self.at - 4}")
        return self.take(length, "sized string").split(b"\x00")[0].decode("latin-1")

    def ref(self) -> int:
        """`Ref`: -1 for none, otherwise a block index."""
        return self.i32()

    def array_end(self, count: int, what: str) -> int:
        if not 0 <= count <= 1 << 22:
            raise NifError(f"{what} count {count} is not credible")
        return count


def _short(r: _Reader) -> str:
    """`ShortString`: one length byte and the text."""
    length = r.u8()
    return r.take(length, "short string").split(b"\x00")[0].decode("latin-1")


def read(path: Path | str | bytes) -> Nif:
    """Read a NIF: a path, or the file's bytes to read it straight out of an archive."""
    data = path if isinstance(path, (bytes, bytearray)) else Path(path).read_bytes()
    data = bytes(data)
    if not data.startswith(b"Gamebryo File Format, Version "):
        raise NifError("not a Gamebryo/NIF file: the header line is missing")
    newline = data.index(b"\n")
    version = int.from_bytes(data[newline + 1:newline + 5], "little")
    if version != VERSION:
        raise NifError(f"NIF version {version:#010x}: only 20.2.0.7 ({VERSION:#010x}) is read")
    at = newline + 5
    endian = data[at]
    at += 1
    if endian != 1:
        raise NifError(f"endianness {endian}: only little-endian (1) is read")

    r = _Reader(data, at, [])
    user_version = r.u32()
    num_blocks = r.u32()
    user_version_2 = r.u32()
    if (user_version, user_version_2) != (USER_VERSION, USER_VERSION_2):
        raise NifError(f"user versions {user_version}/{user_version_2}: only "
                       f"{USER_VERSION}/{USER_VERSION_2} is read")
    _short(r)                     # ExportInfo.creator
    _short(r)                     # ExportInfo.export info 1
    _short(r)                     # ExportInfo.export info 2

    num_types = r.u16()
    types = [r.sized() for _ in range(num_types)]
    block_types = [r.u16() for _ in range(num_blocks)]
    block_sizes = [r.u32() for _ in range(num_blocks)]
    num_strings = r.u32()
    r.u32()                       # max string length
    r.strings = [r.sized() for _ in range(num_strings)]
    r.u32()                       # unknown int 2
    body = r.at
    if any(t >= num_types for t in block_types):
        raise NifError("a block names a type index past the type list")

    starts, cursor = [], body
    for size in block_sizes:
        starts.append(cursor)
        cursor += size
    if cursor > len(data):
        raise NifError("the block table's sizes run past the end of the file")

    shapes: list[NifShape] = []
    nodes: list[NifNode] = []
    for index, (tid, size, start) in enumerate(zip(block_types, block_sizes, starts)):
        kind = types[tid]
        reader = _Reader(data, start, r.strings)
        if kind == "NiTriShape":
            shape = _read_shape(reader, types, block_types, starts, r.strings)
            shape.block_index = index
            shapes.append(shape)
        elif kind == "NiNode":
            nodes.append(_read_node(reader, index))
        # every other block is left unread: its length is in the table
        if reader.at > start + size:
            raise NifError(f"block {index} ({kind}) read {reader.at - start} bytes, "
                           f"the table says {size}")
    return Nif(version=version, user_version=user_version, user_version_2=user_version_2,
               num_blocks=num_blocks, shapes=shapes, nodes=nodes)


#: The name a `NiObjectNET` carries is a `string` (a `uint` length or an index into the header's
#: table); anything else is the first field of the transform, which only happens when the name is
#: empty. These two readers use it to tell "no name" from "no more fields".


def _objectnet(r: _Reader) -> tuple[str, tuple[float, float, float], tuple[float, ...], float]:
    """`NiAVObject`: name, extra-data list, controller, flags, local transform and collision.

    Measured on this file and pinned by its block table: the 80-byte base every `NiNode` without
    children has, the 352-byte `Scene Root` (80 + 68 child refs), and the 97-byte `NiTriShape`
    (72 + its five geometry fields) only add up one way. `Unknown Short 1` is present because the
    file's user version is 11 or later and its user version 2 is past 26.
    """
    name = r.string()
    for _ in range(r.array_end(r.u32(), "extra data")):
        r.ref()
    r.ref()                       # controller
    r.u16()                       # flags
    r.u16()                       # unknown short 1
    translation = tuple(float(v) for v in r.floats(3))
    rotation = tuple(float(v) for v in r.floats(9))  # row-major 3x3
    scale = r.f32()
    r.ref()                       # collision object
    return name, translation, rotation, scale


def _read_node(r: _Reader, block_index: int) -> NifNode:
    """`NiNode`: `NiAVObject`, then its child and effect references."""
    name, translation, rotation, scale = _objectnet(r)
    children = tuple(r.ref() for _ in range(r.array_end(r.u32(), "children")))
    for _ in range(r.array_end(r.u32(), "effects")):
        r.ref()
    return NifNode(block_index, name, translation, rotation, float(scale), children)


def _read_shape(r: _Reader, types: list[str], block_types: list[int], starts: list[int],
                strings: list[str]) -> NifShape:
    """`NiTriShape`: `NiAVObject`, the geometry refs, two `BS Properties`, then its data block."""
    name, translation, rotation, scale = _objectnet(r)
    data_ref = r.ref()
    skin_ref = r.ref()
    num_materials = r.array_end(r.u32(), "materials")
    for _ in range(num_materials):
        r.string()                # material name
    for _ in range(num_materials):
        r.i32()                   # material extra data
    if r.i32() not in (0, -1):    # active material: an int, 0 here
        raise NifError(f"{name}: active material is not 0 or -1")
    r.boolean()                   # dirty flag
    property_refs = [r.ref() for _ in range(2)]

    if data_ref < 0:
        raise NifError(f"{name}: NiTriShape without NiTriShapeData (arrays in a .bsa are not read)")
    if types[block_types[data_ref]] != "NiTriShapeData":
        raise NifError(f"{name}: data block is {types[block_types[data_ref]]}, not NiTriShapeData")
    shape = _read_shape_data(_Reader(r.data, starts[data_ref], strings), name)
    shader = _shader(r, property_refs, types, block_types, starts, strings)
    if shader is None:
        raise NifError(f"{name}: no BSLightingShaderProperty")
    shape.textures, shader_fields = shader
    shape.alpha = _alpha(r, property_refs, types, block_types, starts, strings)
    shape.shader = shader_fields
    shape.translation = translation
    shape.rotation = rotation
    shape.scale = float(scale)
    if skin_ref >= 0:
        shape.bones = _bones(r, skin_ref, types, block_types, starts, strings)
    return shape


def _read_shape_data(r: _Reader, name: str) -> NifShape:
    """`NiTriShapeData`: the arrays in the order a 20.2.0.7 file writes them.

    Both counts that `nif.xml` marks `calculated` are still in the file: `Has Triangles` is a real
    byte before the triangle list, and the `byte` `Num UV Sets` (the one `ver2="4.2.2.0"` ushort is
    a different field, absent here) sits before `Extra Vectors Flags`. Each of the three was found
    by reading a value that could not be anything else — a `Has Triangles` byte of 1 read as part
    of the point count turns a 11460-point list into a 2074-vertex index array that still looks
    like a mesh — so every count below is checked against an array of that length before it is
    trusted, and a mismatched count raises instead of producing a plausible wrong head.
    """
    if r.u32() != 0:              # `NiGeometryData`'s unknown int: always 0
        raise NifError(f"{name}: geometry data does not start with the unknown int's 0")
    num_vertices = r.u16()
    r.u8()                        # keep flags
    r.u8()                        # compress flags
    if not r.boolean():
        raise NifError(f"{name}: no vertex array")
    vertices = r.floats(3 * num_vertices).reshape(-1, 3)
    num_uv_sets = r.u8()
    extra_vectors = r.u8()        # bit 4 (0x10): tangents and bitangents follow the normals
    r.u32()                       # unknown int 2 (Skyrim)
    if not r.boolean():
        raise NifError(f"{name}: no normals")
    normals = r.floats(3 * num_vertices).reshape(-1, 3)
    if extra_vectors & 0x10:
        r.floats(3 * num_vertices)    # tangents
        r.floats(3 * num_vertices)    # bitangents
    r.floats(3)                   # bounding centre
    r.f32()                       # bounding radius
    if r.boolean():
        raise NifError(f"{name}: vertex colours are not read")
    uv = [r.floats(2 * num_vertices).reshape(-1, 2) for _ in range(num_uv_sets & 63)]
    r.u16()                       # consistency flags
    r.ref()                       # additional data
    num_triangles = r.u16()       # `NiTriBasedGeomData`'s count, before the point count
    num_triangle_points = r.u32()
    if num_triangle_points != 3 * num_triangles:
        raise NifError(f"{name}: {num_triangle_points} triangle points for {num_triangles} triangles")
    if not r.boolean():           # `Has Triangles`: a bool, not a fifth byte of the count
        raise NifError(f"{name}: no triangle list")
    triangles = np.frombuffer(r.take(6 * num_triangles, "triangles"),
                              dtype="<u2").astype(np.int32).reshape(-1, 3)
    if r.u16():                   # shared-normal match groups: none in this file
        raise NifError(f"{name}: match groups are not read")
    if not uv:
        raise NifError(f"{name}: no UV set")
    if len(normals) != num_vertices or len(uv[0]) != num_vertices:
        raise NifError(f"{name}: {num_vertices} vertices, {len(normals)} normals, {len(uv[0])} UVs")
    if triangles.size and (int(triangles.min()) < 0 or int(triangles.max()) >= num_vertices):
        raise NifError(f"{name}: a triangle indexes vertex {int(triangles.max())} "
                       f"of {num_vertices}")
    return NifShape(name=name, vertices=vertices, normals=normals, uv=uv[0],
                    triangles=triangles)


def _block(data: bytes, ref: int, types: list[str], block_types: list[int], starts: list[int],
           strings: list[str]) -> tuple[str, _Reader]:
    if not 0 <= ref < len(block_types):
        raise NifError(f"block ref {ref} of {len(block_types)}")
    return types[block_types[ref]], _Reader(data, starts[ref], strings)


def _property(r: _Reader, ref: int, kind_wanted: str, types: list[str], block_types: list[int],
              starts: list[int], strings: list[str]) -> "_Reader | None":
    if ref < 0:                   # -1: the shape has no such property
        return None
    kind, prop = _block(r.data, ref, types, block_types, starts, strings)
    return prop if kind == kind_wanted else None


def _shader(r: _Reader, refs: list[int], types: list[str], block_types: list[int],
            starts: list[int], strings: list[str]) -> tuple[dict[str, str], dict] | None:
    """`BSLightingShaderProperty` -> its texture-set paths and the fields worth carrying over.

    `BSLightingShaderProperty` inherits `NiProperty`, so it begins with `NiObjectNET`'s name and
    its extra-data list *before* the shader fields; reading the fields at offset 0 lands on the
    string index and the reader fails on a "string" that is really a float.
    """
    slots = ("diffuse", "normal", "glow", "detail", "environment", "environment_mask", "gloss")
    for ref in refs:
        prop = _property(r, ref, "BSLightingShaderProperty", types, block_types, starts, strings)
        if prop is None:
            continue
        shader_type = prop.u32()                      # Skyrim shader type, before the name
        prop.string()                                 # name (empty: -1)
        for _ in range(prop.array_end(prop.u32(), "extra data")):
            prop.ref()
        prop.ref()                                    # controller
        prop.u32()                                    # shader flags 1
        prop.u32()                                    # shader flags 2
        prop.floats(2)                                # uv offset
        prop.floats(2)                                # uv scale
        texture_set = prop.ref()
        prop.floats(3)                                # emissive colour
        prop.f32()                                    # emissive multiple
        prop.u32()                                    # clamp mode
        alpha = prop.f32()
        prop.f32()                                    # refraction strength
        glossiness = prop.f32()
        prop.floats(3)                                # specular colour
        specular = prop.f32()                         # specular strength
        prop.f32()                                    # lighting effect 1
        prop.f32()                                    # lighting effect 2
        if texture_set < 0:
            raise NifError("a shader property has no texture set")
        kind, ts = _block(r.data, texture_set, types, block_types, starts, strings)
        if kind != "BSShaderTextureSet":
            raise NifError(f"shader texture set is {kind}, not BSShaderTextureSet")
        textures: dict[str, str] = {}
        for slot in slots[:ts.u32()]:
            path = ts.sized().replace("\\", "/").lower()
            if path:
                textures[slot] = path
        return textures, {"type": shader_type, "alpha": alpha, "glossiness": glossiness,
                          "specular": specular}
    return None


def _alpha(r: _Reader, refs: list[int], types: list[str], block_types: list[int],
           starts: list[int], strings: list[str]) -> dict | None:
    """`NiAlphaProperty`: the flags and the alpha-test threshold, as a name -> value dict."""
    for ref in refs:
        prop = _property(r, ref, "NiAlphaProperty", types, block_types, starts, strings)
        if prop is None:
            continue
        prop.string()                                 # name
        for _ in range(prop.array_end(prop.u32(), "extra data")):
            prop.ref()
        prop.ref()                                    # controller
        flags = prop.u16()
        threshold = prop.u8()
        return {"flags": flags, "threshold": threshold,
                "blend": bool(flags & 0x1), "test": bool(flags & 0x200)}
    return None


def _bones(r: _Reader, ref: int, types: list[str], block_types: list[int], starts: list[int],
           strings: list[str]) -> tuple[str, ...]:
    """`BSDismemberSkinInstance`'s `bones` array: the palette the shapes' weights index into."""
    kind, skin = _block(r.data, ref, types, block_types, starts, strings)
    if kind != "BSDismemberSkinInstance":
        raise NifError(f"skin is {kind}, not BSDismemberSkinInstance")
    skin.ref()                    # skin data
    skin.ref()                    # skin partition
    skin.ref()                    # skeleton root
    bone_refs = [skin.ref() for _ in range(skin.array_end(skin.u32(), "bones"))]
    for _ in range(skin.array_end(skin.u32(), "partitions")):
        skin.u16()                # partition flags
        skin.u16()                # body part
    names: list[str] = []
    for bone_ref in bone_refs:
        if bone_ref < 0:
            continue
        bone_kind, bone = _block(r.data, bone_ref, types, block_types, starts, strings)
        if bone_kind != "NiNode":
            raise NifError(f"bone {bone_ref} is {bone_kind}, not a NiNode")
        names.append(_objectnet(bone)[0])
    return tuple(names)


def read_archive_member(zip_path: Path | str, member: str) -> Nif:
    """Read a NIF out of a ZIP without unpacking the archive to disk."""
    with zipfile.ZipFile(zip_path) as zf:
        return read(zf.read(member))


#: The archive and the member this repository reads out of it.
ARCHIVE = "references/geralt-v2/No_Beard_Version/No Beard Version-88913-1.zip"
NIF_MEMBER = "meshes/tw3_armor/geralt/geralt_head.nif"
#: The drawables the archive ships, in block order. `Short Beard` is the one a beard build adds.
SHAPES = ("Head002", "Inner Eye", "Eye Balls", "Eye Lash 1", "Short Pony Tail", "Long Pony Tail",
          "Eye Lash 2")
#: The maps each drawable names, as the archive ships them (`textures/actors/geralt/<name>`).
TEXTURES = {
    "diffuse": "geralt_head_bm-2.dds",
    "normal": "geralt_head_nm.dds",
    "gloss": "geralt_head_mm.dds",
    "eyelashes": "eyelashes.dds",
    "eyes": "eyes_bm.dds",
    "hair": "hair_d.dds",
}
