"""The texture side of an addon: every material resolved, and every VTF decoded.

`inspect_gma.py` reports a model's geometry and rig. This covers the failure
mode that costs the most time after that: a bodygroup whose material is missing,
or a VTF that parses but decodes to black. Tests here build small archives of
each kind and pin the answers, including the two things a naive resolver gets
wrong — `EyeRefract` materials name their colour map `$iris`, and a compiled
MDL always names a `phy` "material" that is not drawable.
"""
from __future__ import annotations

import json
import struct
import sys
import zipfile
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "pd2-las"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))

import inspect_textures as itx  # noqa: E402
from test_gma import build_gma  # noqa: E402


# --------------------------------------------------------------------- VTF

#: bytes per pixel for the uncompressed VTF formats the fixture can build.
_BPP_BYTES = {0: 4, 12: 4, 16: 4, 2: 3, 3: 3, 6: 2, 5: 1, 8: 1}


def _vtf(width=8, height=8, mips=4, fmt=12, depth=1) -> bytes:
    """A minimal VTF 7.4 holding one uncompressed BGRA8888 mip chain.

    DXT would be more realistic but needs a block encoder; the header layout and
    resource-table position are what the reader is being tested on, and
    uncompressed mips let the expected pixels be stated exactly.

    Two things a strict reader needs that a lenient scan does not, both measured
    against `sourcepp` rather than assumed:

    * **`numResources` at 0x44.** The 7.3+ resource table is a count, then that
      many 8-byte entries, then a zero-tag terminator. Writing the IMAGE entry
      with the count left at 0 makes `sourcepp` read the header, find no
      resources and hand back **zero bytes**, while this tree's own reader scans
      entries until the zero tag and never noticed.
    * **Smallest mip first.** VTF stores the chain from the smallest mip up to
      the largest (`vtf.py` slices in file order and reverses for DDS). Writing
      it largest-first still decodes to an 8x8 image in both readers, but a
      *scrambled* one: row 0's red ramp comes out `[155, 186, 217, 0, 31, ...]`
      instead of `[0, 31, 62, ...]`. Two readers agreeing on a wrong file is not
      agreement about the format, so the mip loop below counts up in size.
    """
    header_size = 96            # 80-byte header + IMAGE entry + zero-tag terminator
    data = bytearray(header_size)
    data[0:4] = b"VTF\x00"
    struct.pack_into("<II", data, 4, 7, 4)          # version 7.4
    struct.pack_into("<I", data, 12, header_size)
    struct.pack_into("<HH", data, 16, width, height)
    struct.pack_into("<I", data, 20, 0x0004)        # flags: 8-bit alpha
    struct.pack_into("<HH", data, 24, 1, 0)         # frames, first frame
    struct.pack_into("<f", data, 48, 1.0)           # bumpmap scale
    struct.pack_into("<I", data, 52, fmt)           # 12 = BGRA8888 by default
    data[56] = mips
    struct.pack_into("<I", data, 57, 0xFFFFFFFF)    # low-res format: none
    data[61] = data[62] = 0                          # low-res size: none
    struct.pack_into("<H", data, 63, depth)          # depth (7.3+)
    struct.pack_into("<I", data, 68, 1)             # numResources (7.3+)
    # resource dictionary: one IMAGE entry (tag 0x30) pointing past the header,
    # then the zero-tag terminator that closes the table
    data[80:83] = (0x30).to_bytes(3, "little")
    data[83] = 0
    struct.pack_into("<I", data, 84, header_size)
    bpp = _BPP_BYTES[fmt]
    # smallest mip first: level `mips - 1` is 1x1, level 0 is the full image
    for level in reversed(range(mips)):
        w, h = max(1, width >> level), max(1, height >> level)
        for _y in range(h):
            for x in range(w):
                # B, G, R, A - a recognisable ramp in R so a decode is provable
                data += bytes((0, 0, (x * 31) % 256, 255))[:bpp]
    return bytes(data)


def _png(data: bytes) -> bytes:
    import vtf as vtfmod

    return vtfmod.to_png(vtfmod.parse_vtf(data))


def test_the_fixture_vtf_decodes_to_a_png():
    png = _png(_vtf())
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_a_truncated_vtf_is_reported_not_crashed():
    broken = _vtf()[:-16]
    report = itx._decodes(broken)
    assert report is False


def test_dds_pitch_is_a_scanline_not_the_whole_image():
    """A DDS reader steps rows by dwPitchOrLinearSize; the image size is wrong."""
    import vtf as vtfmod

    dds = vtfmod.to_dds(vtfmod.parse_vtf(_vtf(16, 4, mips=3)))
    (pitch,) = struct.unpack_from("<I", dds, 20)
    assert pitch == 16 * 4  # 16 px x 4 B (BGRA8888)


def test_alpha_and_luminance_formats_get_their_own_pixel_format_flags():
    import vtf as vtfmod

    for fmt, expected in ((8, vtfmod.DDPF_ALPHA), (5, vtfmod.DDPF_LUMINANCE)):
        dds = vtfmod.to_dds(vtfmod.parse_vtf(_vtf(fmt=fmt)))
        (pf_flags,) = struct.unpack_from("<I", dds, 80)  # DDS_PIXELFORMAT.dwFlags
        assert pf_flags == expected, fmt


def test_bgrx_is_not_labelled_as_having_alpha():
    import vtf as vtfmod

    dds = vtfmod.to_dds(vtfmod.parse_vtf(_vtf(fmt=16)))
    (pf_flags,) = struct.unpack_from("<I", dds, 80)
    assert pf_flags & vtfmod.DDPF_ALPHAPIXELS == 0


def test_a_volumetric_vtf_is_refused_rather_than_half_converted():
    import vtf as vtfmod

    with pytest.raises(vtfmod.VtfError, match="volumetric"):
        vtfmod.parse_vtf(_vtf(depth=4))


def test_a_header_too_short_to_hold_depth_is_a_clean_error():
    import vtf as vtfmod

    with pytest.raises(vtfmod.VtfError, match="truncated VTF header"):
        vtfmod.parse_vtf(b"VTF\x00" + b"\x07\x00\x00\x00" + b"\x00" * 8)


# ------------------------------------------------------------------ VMT text

def test_basetexture_is_found_inside_a_patch_block():
    text = b'patch { insert { $baseTexture "models\\miranda\\miranda_body_color" } }'.decode()
    assert itx.parse_basetexture(text) == "models/miranda/miranda_body_color"


def test_an_eye_material_resolves_through_iris():
    text = 'EyeRefract\r\n{\r\n$Iris "models/miranda/miranda_eyes"\r\n}'
    assert itx.parse_basetexture(text) == "models/miranda/miranda_eyes"


def test_every_texture_reference_is_collected_but_engine_paths_are_dropped():
    text = (
        '$basetexture "models/x/body_color"\n'
        '$bumpmap "models/x/body_normal"\n'
        '$envmap "Engine/eye-reflection-cubemap-"\n'
    )
    refs = itx.parse_texture_refs(text)
    assert "models/x/body_color" in refs
    assert "models/x/body_normal" in refs
    assert not any("engine/" in r.lower() for r in refs)


# --------------------------------------------------------------- containers

def _container(tmp_path: Path, files: dict[str, bytes]):
    gma = build_gma(files, title="texture fixture")
    path = tmp_path / "fixture.gma"
    path.write_bytes(gma)
    return itx.open_container(path)


VMT_BODY = b'patch { insert { $baseTexture "models/x/body_color" } }'


def test_a_textured_material_resolves_to_its_vtf(tmp_path):
    c = _container(tmp_path, {
        "materials/models/x/body.vmt": VMT_BODY,
        "materials/models/x/body_color.vtf": _vtf(),
    })
    rep = itx.resolve_texture(c, "materials/models/x/body.vmt")
    assert rep.present and rep.decodes
    assert rep.vtf_path == "materials/models/x/body_color.vtf"
    assert (rep.width, rep.height) == (8, 8)


def test_a_missing_texture_is_absent_not_an_exception(tmp_path):
    c = _container(tmp_path, {"materials/models/x/body.vmt": VMT_BODY})
    rep = itx.resolve_texture(c, "materials/models/x/body.vmt")
    assert not rep.present
    assert rep.vtf_path is None


def test_a_vmt_without_any_texture_key_says_so(tmp_path):
    c = _container(tmp_path, {"materials/models/x/plain.vmt": b'"VertexLitGeneric" {}'})
    rep = itx.resolve_texture(c, "materials/models/x/plain.vmt")
    assert rep.basetexture is None
    assert rep.error == "no $basetexture"


def test_the_engine_only_phy_material_is_not_a_missing_texture(tmp_path):
    """Every compiled MDL names `phy`; reporting it would cry wolf on all of them."""
    assert "phy" in itx._ENGINE_ONLY


def test_zip_with_one_gma_inside_is_opened_without_unpacking(tmp_path):
    gma = build_gma({"materials/models/x/body.vmt": VMT_BODY}, title="nested")
    zpath = tmp_path / "addon.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("addon.gma", gma)
        zf.writestr("readme.txt", "hi")
    c = itx.open_container(zpath)
    assert c.has("materials/models/x/body.vmt")
    assert c.read("materials/models/x/body.vmt") == VMT_BODY
    assert c.name.endswith("addon.gma")


# ------------------------------------------------- folder and wrapper layouts

def test_an_unpacked_addon_folder_is_a_container(tmp_path):
    """A GMod addon on disk is a folder, not only a `.gma`."""
    root = tmp_path / "addons" / "myaddon"
    (root / "materials/models/x").mkdir(parents=True)
    (root / "materials/models/x/body.vmt").write_bytes(VMT_BODY)
    (root / "materials/models/x/body_color.vtf").write_bytes(_vtf())
    container = itx.open_container(root)
    rep = itx.resolve_texture(container, "materials/models/x/body.vmt")
    assert rep.present and rep.decodes
    assert rep.vtf_path == "materials/models/x/body_color.vtf"


def test_a_content_root_is_not_mistaken_for_a_wrapper_folder(tmp_path):
    """`materials/` is where an addon lives, so it must not be stripped away."""
    (tmp_path / "materials/models").mkdir(parents=True)
    (tmp_path / "materials/models/body.vmt").write_bytes(VMT_BODY)
    container = itx.open_container(tmp_path)
    assert container.has("materials/models/body.vmt")


def test_a_zip_wrapping_the_addon_in_one_folder_still_resolves(tmp_path):
    """Zips of a folder addon nest every path one level too deep."""
    zpath = tmp_path / "addon.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("MyAddon/materials/models/x/body.vmt", VMT_BODY)
        zf.writestr("MyAddon/materials/models/x/body_color.vtf", _vtf())
    container = itx.open_container(zpath)
    assert container.has("materials/models/x/body.vmt")
    assert itx.resolve_texture(container, "materials/models/x/body.vmt").present is True


def test_addoninfo_names_what_the_addon_claims_to_be(tmp_path):
    (tmp_path / "addoninfo.txt").write_bytes(
        b'"AddonInfo"\n{\n\t"name"\t\t"Geralt"\n\t"type"\t\t"model"\n'
        b'\t"tags"\t\t"fun"\n\t"tags"\t\t"scenic"\n}\n'
    )
    assert itx.open_container(tmp_path).meta == {
        "name": "Geralt",
        "type": "model",
        "tags": ["fun", "scenic"],
    }


def test_the_legacy_valve_addoninfo_spelling_is_understood(tmp_path):
    """L4D2-era addons say AddonTitle/AddonDescription, not name/description."""
    (tmp_path / "addoninfo.txt").write_bytes(
        b'"AddonInfo"\n{\n\tAddonTitle "Geralt"\n\tAddonDescription "A model."\n'
        b'\tAddonAuthor "Frances"\n}\n'
    )
    meta = itx.open_container(tmp_path).meta
    assert (meta["name"], meta["description"]) == ("Geralt", "A model.")
    assert meta["author"] == "Frances"


def test_addon_json_is_read_when_there_is_no_addoninfo(tmp_path):
    (tmp_path / "addon.json").write_text(
        json.dumps({"title": "X", "type": "model", "tags": ["fun"]})
    )
    assert itx.open_container(tmp_path).meta == {
        "name": "X",
        "type": "model",
        "tags": ["fun"],
    }


def test_a_missing_png_decoder_is_not_reported_as_a_broken_texture(monkeypatch):
    """No Pillow means "not checked", never "this texture is bad"."""
    import vtf as vtfmod

    def no_pillow(_img):
        raise ImportError("No module named 'PIL'")

    monkeypatch.setattr(vtfmod, "to_png", no_pillow)
    assert itx._decodes(_vtf()) is None


def test_sourcepp_agrees_on_a_valid_vtf():
    """Two independent decoders agreeing is the cheap proof either is right.

    Checking a real VTF 7.4 buffer also pins the important negative: the cross-check
    must return ``True`` here when ``sourcepp`` is installed, so a later change that
    breaks the optional import cannot silently turn into "disagrees" everywhere.

    The fixture is the hand-built uncompressed BGRA8888 ``_vtf()``. It used to return
    an empty image from sourcepp, which was read as "recent sourcepp dropped BGRA8888";
    the real cause was the fixture itself leaving ``numResources`` at 0 (see ``_vtf``).
    With the count, the terminator and the smallest-first mip order written, sourcepp
    decodes it and agrees down to the pixel. The ramp is asserted absolutely as well as
    against sourcepp, so two readers agreeing on a scrambled file cannot pass.
    """
    vtfpp = pytest.importorskip("sourcepp", reason="sourcepp is an optional extra").vtfpp
    import numpy as np
    from PIL import Image
    import io
    import vtf as vtfmod

    w = h = 8
    raw = _vtf(width=w, height=h)
    ours = vtfmod.parse_vtf(raw)
    assert itx._sourcepp_check(raw, ours) is True
    theirs = np.frombuffer(vtfpp.VTF(raw).get_image_data_as_rgba8888(0, 0, 0, 0),
                           dtype=np.uint8).reshape(h, w, 4)
    decoded = np.asarray(Image.open(io.BytesIO(vtfmod.to_png(ours))).convert("RGBA"))
    # uncompressed, so the agreement is exact, and the ramp is the one written
    ramp = np.array([(x * 31) % 256 for x in range(w)], dtype=np.uint8)
    assert np.array_equal(decoded[..., 0], np.tile(ramp, (h, 1)))
    assert np.array_equal(theirs, decoded)


def test_sourcepp_agrees_on_a_dxt5_vtf_it_wrote_itself():
    """The block-compressed half of the same cross-check, on a file sourcepp wrote.

    DXT5 is what the game's own textures use, so agreement there covers the block
    decoder rather than only the uncompressed path. Rounding leaves at most 1 per
    channel between two DXT decoders.
    """
    vtfpp = pytest.importorskip("sourcepp", reason="sourcepp is an optional extra").vtfpp
    import numpy as np
    from PIL import Image
    import io
    import vtf as vtfmod

    w = h = 8
    rgba = bytearray()
    for y in range(h):
        for x in range(w):
            rgba += bytes([(x * 31) % 256, (y * 31) % 256, 128, 255])
    writer = vtfpp.VTF.create_blank(vtfpp.ImageFormat.DXT5, w, h)
    assert writer.set_image(bytes(rgba), vtfpp.ImageFormat.RGBA8888, w, h,
                            vtfpp.ImageConversion.ResizeFilter.BOX)
    raw = writer.bake()

    ours = vtfmod.parse_vtf(raw)
    assert itx._sourcepp_check(raw, ours) is True
    # pixel-level agreement (DXT5 rounding leaves at most 1 per channel)
    theirs = np.frombuffer(vtfpp.VTF(raw).get_image_data_as_rgba8888(0, 0, 0, 0),
                           dtype=np.uint8).reshape(h, w, 4)
    decoded = np.asarray(Image.open(io.BytesIO(vtfmod.to_png(ours))).convert("RGBA"))
    assert int(np.abs(theirs.astype(int) - decoded.astype(int)).max()) <= 1


def test_sourcepp_cross_check_never_raises():
    """Absent, broken or disagreeing, the check reports rather than explodes."""
    import vtf as vtfmod

    raw = _vtf()
    assert itx._sourcepp_check(raw, vtfmod.parse_vtf(raw)) in (True, False, None)
    assert itx._sourcepp_check(b"not a vtf", vtfmod.parse_vtf(raw)) in (False, None)


def test_a_bad_archive_extension_is_refused(tmp_path):
    p = tmp_path / "addon.rar"
    p.write_bytes(b"Rar!")
    with pytest.raises(ValueError):
        itx.open_container(p)


def test_crc_of_the_fixture_archive_is_valid():
    """Guard the fixture builder itself: a bad CRC would make every test lie."""
    blob = build_gma({"a/x.vmt": VMT_BODY})
    assert zlib.crc32(VMT_BODY) & 0xFFFFFFFF == struct.unpack_from(
        "<I", blob, blob.index(b"a/x.vmt\0") + len("a/x.vmt\0") + 8
    )[0]
