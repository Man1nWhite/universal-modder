"""What keeps the tracked bytes independent of the machine that builds them.

One test, at least, for each place that was fixed on 2026-11-12
(docs/audits/2026-11-12-cpu-independence.md): each fails when the old behaviour
is put back.
"""
from __future__ import annotations

import os
import platform
import runpy
import subprocess
import sys
import zipfile
from pathlib import Path
import sys as _dist_sys
_dist_sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "pd2-las"))
from dist_paths import dist_path  # noqa: E402

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools" / "pd2-las"))

import build_las  # noqa: E402
import determinism  # noqa: E402
import diesel_model as dm  # noqa: E402
import fresh  # noqa: E402
import status  # noqa: E402
import tangents  # noqa: E402

LAS_PACKS = (("Miranda_LAS", "miranda"),)

#: an eight-vertex box in every first-person model, copied from fps_2b.model as it is
TEMPLATE_BOX = 777890663

#: The L4D2 outfit build the head packs and this module used to read (its LAS pack is retired, D104).
#: The L4D2 LAS route itself was retired on 2026-11-29: the outfit can no longer be built.
OUTFIT = REPO / "build" / "pd2-las" / "Miranda_LAS.zip"


# ------------------------------------------------------------------ rounding


def test_what_is_drawn_is_cut_off_below_a_nudged_boundary_and_stops_at_it():
    values = np.array([199.6, 199.4, 200.0, 199.9995, 199.99999999999997, -3.0, 300.0])
    assert determinism.floor8(values, "x").tolist() == [199, 199, 200, 200, 200, 0, 255]
    boundary = 8.0 - determinism.NUDGE
    for value in (boundary, boundary + 4e-10, boundary - 4e-10):
        with pytest.raises(determinism.TooClose):
            determinism.floor8(np.array([1.0, value]), "x")
    assert determinism.floor8(np.array([boundary + 3e-9, boundary - 3e-9]), "x").tolist() == [8, 7]
    assert determinism.floor8(np.array([boundary]), "x", check=False).tolist() == [8]
    with pytest.raises(determinism.TooClose):
        determinism.floor8(np.array([np.nan]), "x")
    assert determinism.MARGIN == 1e-9 and determinism.NUDGE == 2.0 ** -10


def test_a_mean_is_rounded_to_the_nearest_and_a_half_goes_up_on_every_machine():
    assert determinism.rounded(np.array([2.5, 3.5, 3.4, 3.6]), "x").tolist() == [3.0, 4.0, 3.0, 4.0]
    # 8.5 as one math library leaves it and as another does: the same whole number, and no stop
    assert determinism.rounded(np.array([8.5, 8.5 - 5e-15, 8.5 + 5e-15]), "x").tolist() == [9.0, 9.0, 9.0]
    assert np.rint(np.array([8.5 - 5e-15, 8.5, 8.5 + 5e-15])).tolist() == [8.0, 8.0, 9.0]       # what numpy's own rounding does
    boundary = 7.5 - determinism.SHIFT
    for value in (boundary, boundary + 4e-10, boundary - 4e-10):
        with pytest.raises(determinism.TooClose):
            determinism.rounded(np.array([1.0, value]), "x")
    assert determinism.rounded(np.array([boundary + 3e-9, boundary - 3e-9]), "x").tolist() == [8.0, 7.0]
    dark = np.zeros((2, 2, 4), dtype=np.uint8)
    dark[..., :3] = [[[5, 5, 5], [5, 5, 5]], [[6, 6, 6], [6, 6, 6]]]
    assert build_las.mip_levels(dark)[1][0, 0].tolist() == [6, 6, 6, 0]
    assert determinism.above(np.array([0.0, 0.5, 1.0]), 0.02, "x").tolist() == [False, True, True]
    with pytest.raises(determinism.TooClose):
        determinism.above(np.array([0.0, 0.02 + 5e-10]), 0.02, "x")
    assert determinism.SHIFT == 2.0 ** -25


@pytest.mark.skip(reason="the L4D2 LAS route was retired on 2026-11-29: the eye picture input "
                          "(references/textures/EYE_Diff.png) was deleted; the test kept for the record")
def test_the_eye_is_the_same_picture_on_every_machine():
    """The LAS eye is the supplied picture resampled: whole numbers, one Pillow call, no drawn values.

    It used to be drawn here (`eye_values`/`draw_eye`), and its values sat close
    enough to a rounding boundary that the bytes depended on the machine's math
    library. The pack wears `references/textures/EYE_Diff.png` now (2026-11-27):
    a crop of the picture through one `resize`, into a uint8 array, so there is
    nothing left to round. What is pinned here is that the sampling is still that
    picture - the same bytes twice, the picture's own centre, its iris where the
    gloss says it is - and that the gloss is the three whole values it names.
    """
    from PIL import Image

    eye = build_las.supplied_eye_values()
    assert eye.dtype == np.uint8 and eye.shape == (build_las.EYE_SIZE, build_las.EYE_SIZE, 4)
    assert sorted(np.unique(eye[..., 3]).tolist()) == sorted(build_las.EYE_GLOSS)
    assert np.array_equal(build_las.supplied_eye_values(), eye)          # no cache, no randomness
    # the picture's centre is its pupil, and the eye's centre is that pupil at gloss 4
    picture = np.asarray(Image.open(build_las.EYE_DIFFUSE).convert("RGB"))
    assert picture[picture.shape[0] // 2, picture.shape[1] // 2].tolist() == [2, 2, 3]
    assert eye[256, 256].tolist() == [2, 2, 3, 4]
    # the gloss bands follow the picture's iris: 10 on the iris, 8 outside it
    side = build_las.EYE_SIZE
    centre = (np.arange(side) + 0.5) / side - 0.5
    radius = np.hypot(centre[None, :], centre[:, None])
    iris = eye[..., 3][(radius > 0.15) & (radius < 0.19)]
    sclera = eye[..., 3][radius > 0.30]
    assert set(np.unique(iris).tolist()) == {10} and set(np.unique(sclera).tolist()) == {8}


def _function(path: str, name: str) -> str:
    text = (REPO / path).read_text(encoding="utf-8")
    start = text.index(f"\ndef {name}(")
    return text[start:text.index("\ndef ", start + 1)]


def test_what_the_build_draws_is_float64_and_cut_off_with_the_margin():
    """The paint functions: no float32, no hypot, no power for a square, and every cut through determinism."""
    drawn = {"tools/pd2-las/build_las.py": {"eye_weights": (), "repaint_face": ("floor8(", "above(")},
             "tools/build_joy_head_mods.py": {"build_crisp_miranda_eye_texture": ("determinism.floor8(",),
                                              "shade_nostril_cavities": ("determinism.floor8(",)}}
    for path, functions in drawn.items():
        for name, needs in functions.items():
            source = _function(path, name)
            for old in ("float32", "np.hypot", "** 2", "** 4"):
                assert old not in source, f"{name} in {path}: {old} is back"
            for call in needs:
                assert call in source, f"{name} in {path} does not round with {call}"
    # the casts that are left are of whole numbers: gloss chosen by a comparison
    assert _function("tools/build_joy_head_mods.py", "build_crisp_miranda_eye_texture").count(".astype(np.uint8)") == 1
    assert _function("tools/build_joy_head_mods.py", "shade_nostril_cavities").count(".astype(np.uint8)") == 1
    assert ".astype(np.uint8)" not in _function("tools/pd2-las/build_las.py", "repaint_face")


def test_the_repaint_paints_the_sockets_and_the_lash_lines_and_nothing_else():
    flat = np.full((1024, 1024, 4), 200, dtype=np.uint8)
    flat[..., 3] = 30
    painted = build_las.repaint_face(flat)
    moved = (painted[..., :3] != flat[..., :3]).any(axis=2)
    assert 0.004 < moved.mean() < 0.03, moved.mean()                  # the sockets and the lash lines
    assert not moved[:200].any() and not moved[600:900].any()         # nowhere else
    assert int(painted[..., :3][moved].max()) <= 199
    assert set(np.unique(painted[..., 3]).tolist()) == {2, 4, 30}


# ------------------------------------------------------------ tangent frames


def _mesh(mirrored: bool):
    verts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (2, 0.5, 0), (5, 5, 0), (6, 5, 0), (5, 6, 0)]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if mirrored:
        uvs = [(1.0 - u, v) for u, v in uvs]
    uvs.append(((uvs[1][0] + uvs[2][0]) / 2, (uvs[1][1] + uvs[2][1]) / 2))     # on the line 1-2: no UV area
    uvs += [(0.25, 0.25)] * 3                                               # an island on one point of the texture
    return verts, [(0, 0, 1)] * 8, uvs, [(0, 1, 2), (0, 2, 3), (1, 4, 2), (5, 6, 7)]


def _hands(normals, u, v) -> list[int]:
    return [int(round(float(np.dot(np.cross(n, a), b)))) for n, a, b in zip(normals, u, v)]


def test_a_vertex_without_uv_area_takes_its_handedness_from_a_rule():
    seen = {}
    for mirrored in (False, True):
        verts, normals, uvs, faces = _mesh(mirrored)
        u, v, ruled = tangents.tangent_frames(verts, normals, uvs, faces, details=True)
        hands = _hands(normals, u, v)
        assert ruled == [4, 5, 6, 7]
        assert hands[4] == hands[1] == hands[2] == hands[0], hands          # taken from the corners it shares a triangle with
        assert hands[5:] == [int(tangents.UNMIRRORED)] * 3, hands           # nobody to take it from
        seen[mirrored] = hands[0]
        # the same from float64 values that round to these float32 values (each nudged by its own amount: the
        # last bits of a working value), and from the triangles in another order
        rng = np.random.default_rng(3)
        nudged = lambda rows: [tuple(x * (1 + 1e-10 * rng.uniform(-1, 1)) for x in row) for row in rows]      # noqa: E731
        assert tangents.tangent_frames(nudged(verts), nudged(normals), nudged(uvs), faces) == (u, v)
        assert tangents.tangent_frames(verts, normals, uvs, faces[::-1]) == (u, v)
    assert seen == {False: -seen[True], True: seen[True]} and seen[False] == int(tangents.UNMIRRORED)


def _geometries(data: bytes):
    model = dm.ModelFile.read(data)
    by_id = {section.id: section for section in model.sections}
    uses: dict = {}
    for section in model.sections:
        if section.type == dm.PASSTHROUGH_GP:
            gp = dm.decode_passthroughgp(section.payload)
            indices = dm.decode_topology(by_id[gp["topology"]].payload)["indices"]
            uses.setdefault(gp["geometry"], []).append(list(zip(indices[0::3], indices[1::3], indices[2::3])))
    for geometry, face_lists in uses.items():
        yield geometry, dm.decode_geometry(by_id[geometry].payload), face_lists


@pytest.mark.skipif(not OUTFIT.is_file(),
                    reason="the L4D2 outfit is a build intermediate: the L4D2 LAS route was retired on 2026-11-29 and the outfit can no longer be built")
def test_tangent_frames_in_the_tracked_models_follow_from_the_file():
    """Every U and V direction of the four tracked Miranda models, bit for bit, from the positions, normals and UVs beside it.

    That is what makes them independent of the machine: this test computes them
    again on whatever CPU runs it. Before 2026-11-12 they came from the float64
    values of the build, and 1,484 of them had a sign that rounding had chosen.
    """
    checked = ruled = 0
    for pack, unit in LAS_PACKS:
        with zipfile.ZipFile(OUTFIT if pack == "Miranda_LAS" else dist_path(REPO, f"{pack}.zip")) as z:
            for name in (f"{unit}.model", f"fps_{unit}.model"):
                for geometry, geo, face_lists in _geometries(z.read(f"{pack}/assets/units/{unit}/skins/{unit}/{name}")):
                    if not geo["uvdir_u"]:
                        continue
                    if geometry == TEMPLATE_BOX:                  # not made here: byte for byte the 2B template's
                        assert geo["vert_count"] == 8
                        continue
                    stored = [np.asarray(geo[key], np.float32).tobytes() for key in ("uvdir_u", "uvdir_v")]
                    for faces in face_lists:
                        u, v, by_rule = tangents.tangent_frames(geo["verts"], geo["normals"], geo["uv0"], faces, details=True)
                        if [np.asarray(u, np.float32).tobytes(), np.asarray(v, np.float32).tobytes()] == stored:
                            break
                    else:
                        raise AssertionError(f"{pack} {name} geometry {geometry}: the frames do not follow from the file")
                    checked += 1
                    ruled += len(by_rule)
    assert checked == 5 and ruled >= 88, (checked, ruled)  # measured on the Miranda_LAS models 2026-11-26


# ------------------------------------------------------------- the code path


def _plain_env(**extra) -> dict:
    env = {key: value for key, value in os.environ.items() if key not in determinism.CODE_PATH and key != "PD2_CODEPATH"}
    return {**env, **extra}


# Romance is the DODB pipeline and deliberately has no code-path guard.
ENTRY_POINTS = list(dict.fromkeys(cmd[0] for tgt, cmd in fresh.BUILDERS.items() if tgt != "lawson"))
ENTRY_POINTS.append("tools/pd2-las/build_las.py")  # also a standalone scaffold tool


@pytest.mark.parametrize("entry_point", ENTRY_POINTS)
def test_every_builder_enters_the_declared_code_path(entry_point, monkeypatch):
    class Entered(Exception):
        pass

    def entered(script):
        assert Path(script).resolve() == REPO / entry_point
        raise Entered

    script = REPO / entry_point
    monkeypatch.syspath_prepend(str(script.parent))
    monkeypatch.setattr(sys, "argv", [str(script)])
    monkeypatch.setattr(determinism, "enter", entered)
    with pytest.raises(Entered):
        runpy.run_path(str(script), run_name="__main__")


def test_code_path_definition():
    assert determinism.CODE_PATH == {
        "OPENBLAS_CORETYPE": "Nehalem", "OPENBLAS_NUM_THREADS": "1",
        "NPY_DISABLE_CPU_FEATURES": "X86_V3 X86_V4 AVX512_ICL AVX512_SPR", "GLIBC_TUNABLES": "glibc.cpu.hwcaps=-AVX2,-FMA"}


def test_the_declared_code_path_is_what_gets_loaded():
    """Started with nothing set, determinism.py starts again with the code path and reports what was loaded."""
    if platform.machine() != "x86_64" or not sys.platform.startswith("linux"):
        pytest.skip("declared code path requires x86-64 Linux")
    script = str(REPO / "tools" / "pd2-las" / "determinism.py")
    declared = subprocess.run([sys.executable, script], env=_plain_env(), capture_output=True, text=True)
    assert declared.returncode == 0, declared.stderr
    assert "dispatching to X86_V2;" in declared.stdout and "OpenBLAS Nehalem kernels on 1 thread(s)" in declared.stdout
    free = subprocess.run([sys.executable, script], env=_plain_env(PD2_CODEPATH="free"), capture_output=True, text=True)
    assert free.returncode == 0 and "left to the machine" in free.stderr
    # a process that loaded other kernels is told so: that is what stops a builder
    probe = "import sys; sys.path.insert(0, sys.argv[1]); import determinism; print(determinism.loaded())"
    other = subprocess.run([sys.executable, "-c", probe, str(REPO / "tools" / "pd2-las")], capture_output=True, text=True,
                           env=_plain_env(OPENBLAS_CORETYPE="Prescott", OPENBLAS_NUM_THREADS="2"))
    assert other.returncode == 0 and ("OpenBLAS runs its" in other.stdout or "numpy dispatches to" in other.stdout), other.stdout


# ------------------------------------------------------------ the instruments


def test_two_traces_are_compared_by_function(tmp_path):
    first = ["C a.f#1 11 22 1 a:3", "R a.f#1 33 44 2", "R a.g#1 55 66 3", "S a.f 1 77 88 1 10", "S a.g 1 99 aa 3 10"]
    (tmp_path / "one.log").write_text("\n".join(first) + "\n")
    (tmp_path / "same.log").write_text("\n".join(first) + "\n")
    assert fresh.compare_traces(tmp_path / "one.log", tmp_path / "same.log") == ["the two traces are the same"]
    other = [first[0], "R a.f#1 3x 44 2", "R a.g#1 5x 6x 3", "S a.f 1 7x 88 1 10", "S a.g 1 9x ax 3 10"]
    (tmp_path / "other.log").write_text("\n".join(other) + "\n")
    lines = fresh.compare_traces(tmp_path / "one.log", tmp_path / "other.log")
    assert lines[0].startswith("first value that differs: return of a.f#1 (float64 only)")
    assert lines[1:] == ["exact: return of a.g#1"]
    assert {Path(path).stem for path in fresh.tracked_zips()} == set(status.pack_names())
    assert list(fresh.BUILDERS) == [
        "bunny", "voices_stream", "heads_v2", "voices_geralt", "xps_heads", "glb"]
