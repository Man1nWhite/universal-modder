"""Geometry-level guardrails for Miranda's measured accessory fit (D100)."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_joy_head_mods as heads  # noqa: E402


def test_clearance_warp_preserves_collar_and_moves_upper_head_together():
    # Duplicate positions stand for a face/scalp seam; both must stay welded.
    p = np.array([[1., 10., 156.], [3., 17., 174.], [3., 17., 174.],
                  [0., 18., 186.]], dtype=np.float64)
    n = np.tile([0., 1., 0.], (len(p), 1))
    result, normals = heads.fit_l4d2_accessory_clearance(p, n)
    np.testing.assert_array_equal(result[0], p[0])
    np.testing.assert_array_equal(result[1], result[2])
    assert 0.35 < p[1, 1] - result[1, 1] < 0.45
    assert p[3, 1] - result[3, 1] > 1.0
    assert 0.7 < p[3, 2] - result[3, 2] < 0.8
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-6)


def test_warp_normals_match_the_inverse_transpose_of_local_surface():
    # Independently differentiate the position warp, at the neck and crown ramps.
    for point in ([2., 11., 161.], [3., 17., 174.], [2., 16., 181.5], [10.5, 12., 173.]):
        p = np.array([point], dtype=np.float64)
        normal = np.array([[0.3, 0.4, 0.866025403784]])
        _, transformed = heads.fit_l4d2_accessory_clearance(p, normal)
        eps = 0.01  # outputs are float32
        columns = []
        for axis in range(3):
            step = np.zeros((1, 3)); step[0, axis] = eps
            plus, _ = heads.fit_l4d2_accessory_clearance(p + step, normal)
            minus, _ = heads.fit_l4d2_accessory_clearance(p - step, normal)
            columns.append((plus[0] - minus[0]) / (2 * eps))
        jacobian = np.column_stack(columns)
        expected = np.linalg.solve(jacobian.T, normal[0])
        expected /= np.linalg.norm(expected)
        np.testing.assert_allclose(transformed[0], expected, atol=0.001)


def test_face_front_tuck_clamps_to_hila_envelope_but_never_moves_the_face_shell():
    # The brow sat 0.3-0.9 cm in front of vanilla Hila's forehead, where the
    # eyewear frames were authored to sit: it is clamped to her envelope + 5 mm.
    # The face shell ends at |x| 6.68; past the tuck corridor only the base
    # setback may act on it (a stretched temple skin pokes through the hair).
    p = np.array([[1.5, 18.3, 176.5], [6.68, 8.91, 172.41]], dtype=np.float64)
    n = np.tile([0.0, 1.0, 0.0], (len(p), 1))
    result, _ = heads.fit_l4d2_accessory_clearance(p, n)
    assert 17.55 < result[0, 1] < 17.85, f"brow clamped to {result[0, 1]:.2f}"
    assert abs(result[0, 0] - 0.96 * 1.5) < 1e-3, "x sees only the base -4%"
    assert abs(result[1, 0] - 0.96 * 6.68) < 1e-3, "face shell was x-warped"
    assert abs(result[1, 1] - (8.91 - 0.35 - 0.03 * (8.91 - 15.70))) < 1e-3


def test_side_squeeze_holds_the_curtain_against_hilas_own_silhouette():
    # D105: Hila's own silhouette is what the eyewear arms were authored around -
    # 9.11 cm over the ear and 6.7-7.6 cm in front of it - so the head may not be
    # wider than that anywhere the arm rides. Miranda's curtain stood at 11.75.
    p = np.array([[11.75, 12.0, 173.0], [10.6, 4.0, 171.0], [9.05, 3.0, 172.0],
                  [6.4, 16.8, 177.0]], dtype=np.float64)
    n = np.tile([0.0, 1.0, 0.0], (len(p), 1))
    result, _ = heads.fit_l4d2_accessory_clearance(p, n)
    assert 6.3 < abs(result[0, 0]) < 7.9, f"temple curtain at {abs(result[0, 0]):.2f}"
    assert 8.2 < abs(result[1, 0]) < 9.6, f"ear curtain at {abs(result[1, 0]):.2f}"
    assert 6.5 < abs(result[2, 0]) < 9.0, "a surface past her profile moves in, but only to it"
    assert abs(result[3, 0] - 0.96 * 6.4) < 1e-3, "fringe edge below the gate was moved"


def test_raise_lifts_the_eye_line_onto_hilas_and_leaves_the_crown_alone():
    # D105: Hila's lashes span z 173.53-175.45 and Miranda's sat 1.23 cm lower, so
    # the head group rises 1.25 cm on the neck; the lift fades out by the crown so
    # the D86 hat clearance stays where it was validated.
    p = np.array([[0.0, 16.0, 150.0], [3.5, 17.2, 173.8], [2.0, 17.0, 184.0],
                  [1.0, 16.0, 188.0]], dtype=np.float64)
    n = np.tile([0.0, 0.0, 1.0], (len(p), 1))
    result, normals = heads.raise_l4d2_head_on_neck(p, n)
    np.testing.assert_allclose(result[0, 2], 151.25, atol=1e-4)
    np.testing.assert_allclose(result[1, 2], 175.05, atol=1e-4)
    np.testing.assert_allclose(result[2, 2], 184.0, atol=1e-4)
    np.testing.assert_allclose(result[3, 2], 188.0, atol=1e-4)
    np.testing.assert_allclose(result[:, :2], p[:, :2])
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-6)


def test_eye_bundle_rides_the_base_setback_only():
    # Eyeballs, teeth and lashes skip the envelope clamps: clamping a lash to
    # the same sheet as the tucked lid sinks it into the lid.
    p = np.array([[4.07, 17.65, 174.24]], dtype=np.float64)
    n = np.tile([0.0, 1.0, 0.0], (len(p), 1))
    base, _ = heads.fit_l4d2_accessory_clearance(p, n, fit_envelope=False)
    fitted, _ = heads.fit_l4d2_accessory_clearance(p, n)
    assert abs((p[0, 1] - base[0, 1]) - (0.35 + 0.03 * (17.65 - 15.70))) < 1e-3
    assert abs(base[0, 0] - 0.96 * 4.07) < 1e-3
    assert fitted[0, 1] < base[0, 1] - 0.1, "the lash point must differ from the tucked one"


def _hair_sheet(spike: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A 6x6 patch of hair sheet, 10 cm out at the temple, plus one pulled-in vertex."""
    ys, zs = np.meshgrid(np.linspace(6.0, 11.0, 6), np.linspace(166.0, 171.0, 6))
    before = np.column_stack([np.full(ys.size, 10.0), ys.ravel(), zs.ravel()])
    after = before.copy()
    after[14, 0] -= spike
    after[::7, 0] -= 0.1
    tris = []
    for r in range(5):
        for c in range(5):
            i = r * 6 + c
            tris.append([i, i + 1, i + 6])
            tris.append([i + 1, i + 7, i + 6])
    n = np.tile([1.0, 0.0, 0.0], (len(before), 1))
    return before, after, np.asarray(tris, dtype=np.int32), n


def test_hair_crease_relax_leaves_an_untouched_sheet_byte_alone():
    # No squeeze, no relax: the pass may not touch a sheet the warp never moved.
    before, _, tris, n = _hair_sheet(0.0)
    out, normals = heads.relax_hair_clearance_creases(before, before, n, tris)
    np.testing.assert_array_equal(out, before.astype(np.float32))
    np.testing.assert_array_equal(normals, n.astype(np.float32))


def test_hair_crease_relax_spreads_the_squeeze_instead_of_leaving_a_fold():
    # D106: the loudest D105 damage was a 2-3 cm pull on single vertices next to
    # neighbours that barely moved - the D105 pack shipped 41 inverted and 117
    # >60 deg triangles at the temples. Relaxing the displacement field has to cut
    # that jump without moving the sheet's mean or its outermost point further in.
    before, after, tris, n = _hair_sheet(2.0)
    disp = before[:, 0] - after[:, 0]
    out, normals = heads.relax_hair_clearance_creases(before, after, n, tris, iterations=16)
    relaxed = before[:, 0] - out[:, 0]
    assert np.abs(relaxed).max() < 0.75 * np.abs(disp).max(), "the fold survived the relax"
    assert relaxed.min() > disp.min() - 0.35, "the sheet was pulled further in than it was warped"
    assert abs(relaxed.sum() - disp.sum()) < 0.35 * len(disp), "the squeeze's mean moved"
    np.testing.assert_allclose(out[:, 1:], after[:, 1:], atol=1e-6)
    np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-6)
