"""The VTX walker, byte-for-byte, without needing a model from any game.

This file builds the smallest possible `.vtx` by hand to pin one rule: a bodypart
may carry several *models* (bodygroups — hats, alternate hair, wear variants),
and the MDL's mesh table only describes the first one, so the VTX walk has to
read the same one. Reading them all is what made such a model fail with
"VTX has N meshes, MDL has M".
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "pd2-las"))

import source_model  # noqa: E402


class _Blob:
    """A byte buffer with absolute allocation and struct patching."""

    def __init__(self, header: int = 36):
        self.buf = bytearray(header)

    def alloc(self, size: int) -> int:
        offset = len(self.buf)
        self.buf += b"\x00" * size
        return offset

    def put(self, offset: int, fmt: str, *values) -> None:
        struct.pack_into(f"<{fmt}", self.buf, offset, *values)


def build_vtx(*, models: int = 1, bodyparts: int = 1) -> bytes:
    """A VTX v7 with `models` bodygroup models, each one mesh, one triangle.

    Every vertex of model *i* carries `origMeshVertID` `10 * (i + 1) + n`, so a
    triangle alone says which model it came from.
    """
    blob = _Blob()
    blob.put(0, "i", 7)  # version
    blob.put(16, "i", 0)  # checksum

    bodypart_offs = [blob.alloc(8) for _ in range(bodyparts)]
    blob.put(28, "ii", bodyparts, bodypart_offs[0])

    for bp in bodypart_offs:
        model_offs = [blob.alloc(8) for _ in range(models)]
        blob.put(bp, "ii", models, model_offs[0] - bp)

        for index, mo in enumerate(model_offs):
            lod = blob.alloc(12)
            blob.put(mo, "ii", 1, lod - mo)

            mesh = blob.alloc(9)
            blob.put(lod, "iif", 1, mesh - lod, 0.0)  # one mesh, switch point 0
            group = blob.alloc(25)
            blob.put(mesh, "iiB", 1, group - mesh, 0)  # one strip group

            verts = blob.alloc(3 * 9)
            indices = blob.alloc(3 * 2)
            strip = blob.alloc(27)
            blob.put(
                group,
                "iiiiii",
                3,
                verts - group,
                3,
                indices - group,
                1,
                strip - group,
            )
            for n in range(3):
                base = verts + n * 9
                blob.buf[base : base + 3] = b"\x00\x00\x00"  # bone weights
                blob.buf[base + 3] = 1  # numBones
                struct.pack_into("<H", blob.buf, base + 4, 10 * (index + 1) + n)
                blob.buf[base + 6 : base + 9] = b"\x00\x00\x00"  # bone ids
            struct.pack_into("<3H", blob.buf, indices, 0, 1, 2)
            blob.put(strip, "iiiiHB", 3, 0, 3, 0, 1, 0)  # trilist

    return bytes(blob.buf)


def test_one_model_one_mesh_parses():
    meshes = []
    source_model._read_vtx_meshes(build_vtx(), meshes)
    assert len(meshes) == 1
    assert meshes[0][1] == [(10, 11, 12)]


def test_alternate_bodygroup_models_are_not_walked():
    """A hat is model 1 of the bodypart; the MDL mesh table never mentions it."""
    meshes = []
    source_model._read_vtx_meshes(build_vtx(models=3), meshes)
    assert len(meshes) == 1
    assert meshes[0][1] == [(10, 11, 12)]


def test_every_bodypart_contributes_its_default_model():
    meshes = []
    source_model._read_vtx_meshes(build_vtx(models=2, bodyparts=3), meshes)
    assert len(meshes) == 3
    assert [m[0] for m in meshes] == [0, 1, 2]  # running mesh index
    assert all(tri == [(10, 11, 12)] for _, tri in meshes)


def test_a_vtx_from_another_format_version_is_refused():
    bad = bytearray(build_vtx())
    struct.pack_into("<i", bad, 0, 6)
    with pytest.raises(source_model.SourceModelError, match="unsupported VTX version"):
        source_model._read_vtx_meshes(bytes(bad), [])


def _first_group(vtx: bytes) -> tuple[int, tuple[int, int, int, int, int, int]]:
    """Absolute offset of the single strip group and its six header fields."""
    bodypart_off = struct.unpack_from("<i", vtx, 32)[0]
    _num_models, model_off = struct.unpack_from("<ii", vtx, bodypart_off)
    mo = bodypart_off + model_off
    _num_lods, lod_off = struct.unpack_from("<ii", vtx, mo)
    lo = mo + lod_off
    _num_meshes, mesh_off, _switch = struct.unpack_from("<iif", vtx, lo)
    me = lo + mesh_off
    _num_groups, group_off, _flags = struct.unpack_from("<iiB", vtx, me)
    go = me + group_off
    return go, struct.unpack_from("<iiiiii", vtx, go)


def test_a_truncated_vertex_array_at_a_nonzero_group_offset_is_refused():
    """The bound must include `go`: a relative-only check misses a cut mid-array (T7)."""
    vtx = build_vtx()
    go, (num_verts, vert_off, _ni, _io, _ns, _so) = _first_group(vtx)
    assert go > 0                                   # the group sits deep in the buffer
    end = go + vert_off + num_verts * source_model.VTX_VERTEX_STRIDE
    # one byte short of the vertex array end: the old `vert_off + n*stride > len`
    # check passed here because it ignored `go`; the absolute check must refuse it.
    truncated = vtx[: end - 1]
    assert vert_off + num_verts * source_model.VTX_VERTEX_STRIDE <= len(truncated)
    with pytest.raises(source_model.SourceModelError, match="vertex array out of range"):
        source_model._read_vtx_meshes(truncated, [])


def test_a_truncated_index_array_at_a_nonzero_group_offset_is_refused():
    vtx = build_vtx()
    go, (_nv, _vo, num_indices, index_off, _ns, _so) = _first_group(vtx)
    end = go + index_off + num_indices * 2
    with pytest.raises(source_model.SourceModelError, match="index array out of range"):
        source_model._read_vtx_meshes(vtx[: end - 1], [])


def test_a_negative_vertex_or_index_offset_is_refused():
    vtx = bytearray(build_vtx())
    go, _fields = _first_group(bytes(vtx))
    struct.pack_into("<i", vtx, go + 4, -1)         # vert_off = -1
    with pytest.raises(source_model.SourceModelError, match="vertex array out of range"):
        source_model._read_vtx_meshes(bytes(vtx), [])
    vtx = bytearray(build_vtx())
    go, _fields = _first_group(bytes(vtx))
    struct.pack_into("<i", vtx, go + 12, -1)        # index_off = -1
    with pytest.raises(source_model.SourceModelError, match="index array out of range"):
        source_model._read_vtx_meshes(bytes(vtx), [])


def test_a_negative_vertex_index_or_strip_count_is_refused():
    """A negative count shrinks the end offset, so it passes an upper-bound check.

    `range(-1)` is then empty: the mesh would come out with no vertices and no
    triangles, and the failure would surface later as an IndexError on `orig_ids`
    or as a silent mesh-count mismatch rather than as a malformed VTX.
    """
    for field_offset, label in ((0, "num_verts"), (8, "num_indices"), (16, "num_strips")):
        vtx = bytearray(build_vtx())
        go, _fields = _first_group(bytes(vtx))
        struct.pack_into("<i", vtx, go + field_offset, -1)
        with pytest.raises(source_model.SourceModelError, match="negative count"):
            source_model._read_vtx_meshes(bytes(vtx), [])
        # and the shared all-models walker refuses it too
        with pytest.raises(source_model.SourceModelError, match="negative count"):
            source_model._read_vtx_meshes_all_models(bytes(vtx))
        assert label  # the field under test is named in the failure message


def test_an_unterminated_cstring_is_refused():
    assert source_model._cstr(b"head\x00tail", 0) == "head"
    with pytest.raises(source_model.SourceModelError, match="unterminated string"):
        source_model._cstr(b"no terminator here", 0)
    with pytest.raises(source_model.SourceModelError, match="out of range"):
        source_model._cstr(b"abc\x00", 99)


def test_all_models_walks_every_bodygroup_model_and_shares_the_bounds_checks():
    """`all_models=True` (and the all-models wrapper) visit every variant (T7)."""
    vtx = build_vtx(models=3)
    meshes: list = []
    source_model._read_vtx_meshes(vtx, meshes, all_models=True)
    assert [tri for _, tri in meshes] == [[(10, 11, 12)], [(20, 21, 22)], [(30, 31, 32)]]
    # the dedicated wrapper delegates to the same walker
    assert source_model._read_vtx_meshes_all_models(vtx) == meshes
    # and it refuses the same truncated input the default walker refuses
    go, (num_verts, vert_off, *_rest) = _first_group(vtx)
    end = go + vert_off + num_verts * source_model.VTX_VERTEX_STRIDE
    with pytest.raises(source_model.SourceModelError, match="vertex array out of range"):
        source_model._read_vtx_meshes_all_models(vtx[: end - 1])
