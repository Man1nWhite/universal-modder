#!/usr/bin/env python3
"""Build the audited No Beard NIF as two Geralt-over-Rust hairstyle variants.

    make -sC tools/pd2-las geralt_v2

The builder never writes or rebuilds ``Geralt_over_Rust.zip``. It verifies the pinned v1
archive, reads Rust's ``g_head`` and ``g_body`` as measured placement references, then writes
``Geralt_over_Rust_v2.a.zip`` (Long Pony Tail) and ``Geralt_over_Rust_v2.b.zip`` (Short Pony
Tail), each with a SHA-256 sidecar. Install only one variant. In each pack, only the two
Wild-unit models, the two head textures, and the HUD icon may differ from v1; every other
member must remain byte-identical.

The build first refreshes ``build/geralt_import/geralt_head_import.json`` and its shape/DDS
sidecars from the tracked source archive. Those ignored files are an audit trail, not pack
inputs; the archive SHA, BSA, NIF, section pointers, vertex channels, fit, atlas cells,
material parameters, and deliberately dropped paths are all checked before writing.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-port"))

import determinism  # noqa: E402
import diesel_model as dm  # noqa: E402
import tangents  # noqa: E402
import geralt_archive as ga  # noqa: E402
import geralt_import as gi  # noqa: E402
import build_joy_head_mods as v1  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from pack_sources import SourceManifestError, parse_source, verify_source  # noqa: E402

BASE_V1 = ROOT / "dist/Geralt/Geralt_over_Rust.zip"
V1_SHA256 = "48f4a5bc43aac90c11c1ac6ca1911e7261eed9b3db4afcb8e1275fa8648e3f7b"
VARIANTS = {
    "a": {
        "label": "v2.a",
        "hair_shape": "Long Pony Tail",
        "omitted_hair_shape": "Short Pony Tail",
        "output": ROOT / "dist/Geralt/Geralt_over_Rust_v2.a.zip",
    },
    "b": {
        "label": "v2.b",
        "hair_shape": "Short Pony Tail",
        "omitted_hair_shape": "Long Pony Tail",
        "output": ROOT / "dist/Geralt/Geralt_over_Rust_v2.b.zip",
    },
}
ATLAS_SIZE = 2048
ATLAS_ALPHA_OPAQUE = 18
ATLAS_ALPHA_CUTOUT = 24
ATLAS_CELL_GUTTER_PIXELS = 2


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _edge_audit(triangles: np.ndarray) -> tuple[dict[tuple[int, int], int], set[tuple[int, int]]]:
    """Count undirected edge incidence and two-face orientation conflicts."""
    incidence: dict[tuple[int, int], int] = {}
    direction: dict[tuple[int, int], int] = {}
    for tri in np.asarray(triangles, dtype=np.int64):
        for first, second in ((int(tri[0]), int(tri[1])),
                              (int(tri[1]), int(tri[2])),
                              (int(tri[2]), int(tri[0]))):
            key = (min(first, second), max(first, second))
            incidence[key] = incidence.get(key, 0) + 1
            direction[key] = direction.get(key, 0) + (1 if first < second else -1)
    conflicts = {edge for edge, count in incidence.items()
                 if count == 2 and direction[edge] != 0}
    return incidence, conflicts


def _deduplicate_mesh_precise(vertices: np.ndarray, normals: np.ndarray, uvs: np.ndarray,
                              triangles: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Weld only sub-micrometre-identical corners; coarse v1 welding collapses clipped slivers."""
    p = np.asarray(vertices, dtype=np.float32)
    n = np.asarray(normals, dtype=np.float32)
    uv = np.asarray(uvs, dtype=np.float32)
    t = np.asarray(triangles, dtype=np.int32)
    key = np.hstack([
        np.round(p.astype(np.float64) * 1e6).astype(np.int64),
        np.round(n.astype(np.float64) * 1e6).astype(np.int64),
        np.round(uv.astype(np.float64) * 1e7).astype(np.int64),
    ])
    _, first_idx, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first_idx)
    remap = np.empty_like(order)
    remap[order] = np.arange(len(order))
    keep = first_idx[order]
    return p[keep], n[keep], uv[keep], remap[inverse[t]].astype(np.int32)


def _safe_output_path(path: Path) -> Path:
    """Constrain output to dist/Geralt and refuse any alias of the v1 ZIP or sidecar."""
    if not path.is_absolute():
        path = ROOT / path
    path = path.resolve()
    base = BASE_V1.resolve()
    if path.suffix.lower() != ".zip":
        raise SourceManifestError(f"v2 output must have a .zip extension: {path}")
    if not path.is_relative_to(ROOT.resolve() / "dist" / "Geralt"):
        raise SourceManifestError(f"v2 output must stay in dist/Geralt/: {path}")
    if path == base or (path.exists() and BASE_V1.exists() and os.path.samefile(path, BASE_V1)):
        raise SourceManifestError("refusing to write v2 over the protected Geralt_over_Rust.zip v1 baseline")
    output_sidecar = Path(str(path) + ".sha256")
    base_sidecar = Path(str(BASE_V1) + ".sha256")
    if (output_sidecar.resolve() == base_sidecar.resolve()
            or (output_sidecar.exists() and base_sidecar.exists()
                and os.path.samefile(output_sidecar, base_sidecar))):
        raise SourceManifestError("refusing to overwrite the protected v1 SHA-256 sidecar")
    return path


def _npz_shape(root: Path, record: dict) -> dict[str, np.ndarray]:
    path = (ROOT / record["array_sidecar"]).resolve()
    if not path.is_relative_to(root.resolve()):
        raise SourceManifestError(f"shape sidecar escapes import directory: {path}")
    try:
        payload = path.read_bytes()
    except OSError as exc:
        raise SourceManifestError(f"missing shape sidecar {path}: {exc}") from exc
    digest = _sha256(payload)
    if digest != record["array_sha256"]:
        raise SourceManifestError(f"{record['name']} sidecar sha256 is {digest}, "
                                  f"manifest says {record['array_sha256']}")
    try:
        with np.load(io.BytesIO(payload), allow_pickle=False) as archive:
            arrays = {key: np.asarray(archive[key]).copy()
                      for key in ("vertices", "normals", "uv", "triangles")}
    except (ValueError, KeyError, OSError) as exc:
        raise SourceManifestError(f"cannot read {path}: {exc}") from exc
    vertices, normals, uv, triangles = (arrays[k] for k in ("vertices", "normals", "uv", "triangles"))
    if vertices.shape != (record["vertices"], 3) or normals.shape != vertices.shape:
        raise SourceManifestError(f"{record['name']} sidecar vertex/normal dimensions disagree with import JSON")
    if uv.shape != (len(vertices), 2) or triangles.shape != (record["triangles"], 3):
        raise SourceManifestError(f"{record['name']} sidecar UV/topology dimensions disagree with import JSON")
    if triangles.size and (int(triangles.min()) < 0 or int(triangles.max()) >= len(vertices)):
        raise SourceManifestError(f"{record['name']} triangle index is outside its vertex arrays")
    if not all(np.isfinite(arr).all() for arr in arrays.values()):
        raise SourceManifestError(f"{record['name']} sidecar contains NaN or infinity")
    return arrays


def _clip_polygon(poly: list[np.ndarray], uv_axis: int, boundary: float, keep_greater: bool) -> list[np.ndarray]:
    """Sutherland-Hodgman clip a triangle attribute polygon at one UV tile edge."""
    if not poly:
        return []
    uv_column = 6 + uv_axis

    def inside(point: np.ndarray) -> bool:
        return point[uv_column] >= boundary - 1e-10 if keep_greater else point[uv_column] <= boundary + 1e-10

    out: list[np.ndarray] = []
    previous = poly[-1]
    previous_inside = inside(previous)
    for current in poly:
        current_inside = inside(current)
        if current_inside != previous_inside:
            denominator = current[uv_column] - previous[uv_column]
            if abs(float(denominator)) > 1e-15:
                amount = (boundary - previous[uv_column]) / denominator
                intersection = previous + amount * (current - previous)
                intersection[uv_column] = boundary
                out.append(intersection)
        if current_inside:
            out.append(current.copy())
        previous, previous_inside = current, current_inside
    return out


def _tile_range(values: np.ndarray) -> range:
    low, high = float(values.min()), float(values.max())
    start = math.floor(low + 1e-10)
    end = math.floor(high - 1e-10) if high - low > 1e-10 else start
    if end < start:
        end = start
    if end - start > 8:
        raise SourceManifestError(f"one NIF triangle spans {end - start + 1} UV tiles")
    return range(start, end + 1)


def _mapped_uv(tile_uv: np.ndarray, cell: list[float]) -> np.ndarray:
    """Map local source image UVs to a top-down atlas cell, with a two-pixel gutter."""
    u_off, u_scale, v_off, v_scale = (float(value) for value in cell)
    cell_width, cell_height = u_scale * ATLAS_SIZE, v_scale * ATLAS_SIZE
    if min(cell_width, cell_height) <= 2 * ATLAS_CELL_GUTTER_PIXELS:
        raise SourceManifestError(f"atlas cell is too small for a {ATLAS_CELL_GUTTER_PIXELS}px gutter: {cell}")
    inset_u = ATLAS_CELL_GUTTER_PIXELS / cell_width
    inset_v = ATLAS_CELL_GUTTER_PIXELS / cell_height
    local_u = inset_u + np.clip(tile_uv[:, 0], 0.0, 1.0) * (1.0 - 2.0 * inset_u)
    local_v = inset_v + np.clip(tile_uv[:, 1], 0.0, 1.0) * (1.0 - 2.0 * inset_v)
    return np.column_stack([u_off + u_scale * local_u,
                            1.0 - (v_off + v_scale * local_v)])


def _split_shape(shape: dict[str, np.ndarray], cell: list[float], name: str
                 ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, int]]:
    """Clip every triangle at integer UV tile boundaries and map each patch into its atlas cell."""
    source_p = np.asarray(shape["vertices"], dtype=np.float64)
    source_n = np.asarray(shape["normals"], dtype=np.float64)
    source_uv = np.asarray(shape["uv"], dtype=np.float64)
    triangles = np.asarray(shape["triangles"], dtype=np.int64)
    out_p: list[np.ndarray] = []
    out_n: list[np.ndarray] = []
    out_uv: list[np.ndarray] = []
    out_triangles: list[tuple[int, int, int]] = []
    split_triangle_count = 0
    clipped_polygon_count = 0
    discarded_degenerate_triangles = 0

    for tri in triangles:
        attrs = np.column_stack([source_p[tri], source_n[tri], source_uv[tri]])
        tile_u, tile_v = np.floor(source_uv[tri]).astype(np.int64).T
        if np.all(tile_u == tile_u[0]) and np.all(tile_v == tile_v[0]):
            patches = [(attrs, int(tile_u[0]), int(tile_v[0]))]
        else:
            split_triangle_count += 1
            patches = []
            for iu in _tile_range(source_uv[tri, 0]):
                for iv in _tile_range(source_uv[tri, 1]):
                    poly = [row.copy() for row in attrs]
                    poly = _clip_polygon(poly, 0, float(iu), True)
                    poly = _clip_polygon(poly, 0, float(iu + 1), False)
                    poly = _clip_polygon(poly, 1, float(iv), True)
                    poly = _clip_polygon(poly, 1, float(iv + 1), False)
                    if len(poly) < 3:
                        continue
                    # Preserve valid 3D triangles even when their UV polygon has zero area;
                    # `_split_shape` filters degenerate geometry after triangulation below.
                    patches.append((np.asarray(poly), iu, iv))
            clipped_polygon_count += len(patches)

        for polygon, iu, iv in patches:
            local_uv = polygon[:, 6:8] - np.array([iu, iv], dtype=np.float64)
            mapped = _mapped_uv(local_uv, cell)
            polygon_p = polygon[:, 0:3]
            polygon_n = polygon[:, 3:6]
            for index in range(1, len(polygon) - 1):
                corners = (0, index, index + 1)
                tri_p = polygon_p[list(corners)]
                tri_n = polygon_n[list(corners)]
                tri_uv = mapped[list(corners)]
                tri_p_f32 = np.asarray(tri_p, dtype=np.float32)
                face_vector = np.cross(
                    tri_p_f32[1].astype(np.float64) - tri_p_f32[0].astype(np.float64),
                    tri_p_f32[2].astype(np.float64) - tri_p_f32[0].astype(np.float64),
                )
                if float(np.linalg.norm(face_vector)) <= 1e-8:
                    discarded_degenerate_triangles += 1
                    continue
                base = len(out_p)
                out_p.extend(tri_p_f32)
                out_n.extend(tri_n)
                out_uv.extend(tri_uv)
                out_triangles.append((base, base + 1, base + 2))

    if not out_triangles:
        raise SourceManifestError(f"{name}: UV clipping discarded every source triangle")
    positions = np.asarray(out_p, dtype=np.float32)
    normals = np.asarray(out_n, dtype=np.float32)
    normal_lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    if np.any(normal_lengths < 1e-8):
        raise SourceManifestError(f"{name}: UV clipping produced a zero-length vertex normal")
    normals /= normal_lengths
    uvs = np.asarray(out_uv, dtype=np.float32)
    tris = np.asarray(out_triangles, dtype=np.int32)
    face_vectors = np.cross(
        positions[tris[:, 1]].astype(np.float64) - positions[tris[:, 0]].astype(np.float64),
        positions[tris[:, 2]].astype(np.float64) - positions[tris[:, 0]].astype(np.float64),
    )
    face_lengths = np.linalg.norm(face_vectors, axis=1)
    if np.any(face_lengths <= 1e-8):
        raise SourceManifestError(f"{name}: float32 geometry contains a degenerate clipped triangle")
    face_normals = face_vectors / face_lengths[:, None]
    normal_alignment = np.einsum("ij,ij->i", face_normals, normals[tris].sum(axis=1))
    repair_faces = normal_alignment <= 0.0
    if np.any(repair_faces):
        normals[tris[repair_faces].ravel()] = np.repeat(face_normals[repair_faces], 3, axis=0).astype(np.float32)
    normal_alignment = np.einsum("ij,ij->i", face_normals, normals[tris].sum(axis=1))
    if np.any(normal_alignment <= 0.0):
        raise SourceManifestError(f"{name}: geometric normals still disagree after local repair")
    cell_u, cell_us, cell_v, cell_vs = (float(value) for value in cell)
    gutter = ATLAS_CELL_GUTTER_PIXELS / ATLAS_SIZE
    uv_min = np.array([cell_u + gutter, 1.0 - cell_v - cell_vs + gutter])
    uv_max = np.array([cell_u + cell_us - gutter, 1.0 - cell_v - gutter])
    if (np.any(uvs < uv_min - 1e-6) or np.any(uvs > uv_max + 1e-6)):
        raise SourceManifestError(f"{name}: clipped UVs escaped atlas cell/gutter bounds")
    face_cosine = normal_alignment / np.maximum(np.linalg.norm(normals[tris].sum(axis=1), axis=1), 1e-8)
    return positions, normals, uvs, tris, {
        "source_triangles": int(len(triangles)),
        "split_triangles": int(split_triangle_count),
        "clipped_patches": int(clipped_polygon_count),
        "post_clip_triangles": int(len(tris)),
        "discarded_degenerate_triangles": int(discarded_degenerate_triangles),
        "normal_repairs": int(repair_faces.sum()),
        "min_face_normal_cosine": float(face_cosine.min()),
        "uv_bounds": {"min": uvs.min(axis=0).tolist(), "max": uvs.max(axis=0).tolist()},
        "uv_cell_bounds": {"min": uv_min.tolist(), "max": uv_max.tolist()},
    }


def _edge_direction(triangles: np.ndarray, edge_a: int, edge_b: int) -> tuple[int, int] | None:
    """The oriented direction of a boundary edge in the one adjacent source triangle."""
    key = (min(edge_a, edge_b), max(edge_a, edge_b))
    found = None
    for a, b, c in triangles:
        for first, second in ((int(a), int(b)), (int(b), int(c)), (int(c), int(a))):
            if (min(first, second), max(first, second)) == key:
                if found is not None:
                    raise SourceManifestError(f"neck edge {key} has more than one adjacent triangle")
                found = (first, second)
    if found is None:
        raise SourceManifestError(f"neck edge {key} has no adjacent triangle")
    return found


def _add_neck_skirt(head: dict[str, np.ndarray], body_model: dict, fit: dict,
                    neck: dict) -> tuple[dict[str, np.ndarray], dict]:
    """Extrude the source's 60-edge neck boundary to a measured, body-enclosed end ring."""
    source_p = np.asarray(head["vertices"], dtype=np.float64)
    source_n = np.asarray(head["normals"], dtype=np.float64)
    source_uv = np.asarray(head["uv"], dtype=np.float64)
    source_t = np.asarray(head["triangles"], dtype=np.int64)
    source_ring = [int(index) for index in neck["source_loop"]]
    if len(source_ring) != 60:
        raise SourceManifestError(f"neck skirt requires the audited 60-vertex source loop, got {len(source_ring)}")

    config = neck["body_skirt"]
    if config["body_drawable"] != "g_body" or config["bottom_ring_vertex_count"] != len(source_ring):
        raise SourceManifestError("neck-skirt import contract does not match this source ring/body")
    scale = float(fit["scale"])
    translation = np.asarray(fit["translation"], dtype=np.float64)
    mapped_ring = source_p[source_ring] * scale + translation
    axis_xy = np.asarray(config["axis_xy_cm"], dtype=np.float64)
    tuck = float(config["radial_scale"])
    bottom_z = float(config["bottom_z_cm"])
    bottom_ring = np.column_stack([
        axis_xy + (mapped_ring[:, :2] - axis_xy) * tuck,
        np.full(len(source_ring), bottom_z, dtype=np.float64),
    ])
    body_vertices = np.asarray(body_model["geometry"]["verts"], dtype=np.float64)
    body_triangles = np.asarray(body_model["triangles"], dtype=np.int64)
    inside = gi._ray_parity_inside(bottom_ring, body_vertices, body_triangles)
    if int(inside.sum()) != len(bottom_ring):
        raise SourceManifestError(f"neck-skirt end ring is not inside Rust g_body: "
                                  f"{int(inside.sum())}/{len(bottom_ring)} vertices")
    distances = gi._point_surface_distances(bottom_ring, body_vertices, body_triangles)
    if (float(distances.max()) > 3.0
            or abs(float(np.percentile(distances, 95)) - float(config["bottom_ring_surface_distance_cm"]["p95"])) > 0.05):
        raise SourceManifestError("neck-skirt end ring no longer matches the audited g_body surface distances")

    source_uv_ring = source_uv[source_ring]
    source_v_tiles = np.floor(source_uv_ring[:, 1]).astype(np.int64)
    if not np.all(source_v_tiles == -1):
        raise SourceManifestError("neck UV extension expects the measured source V=-1 tile")
    bottom_v = float(config["bottom_uv_image_v_fraction"]) - 1.0
    if not -1.0 < bottom_v < 0.0:
        raise SourceManifestError(f"neck skirt UV row {bottom_v} is outside the source V=-1 tile")

    source_count = len(source_p)
    new_vertices = []
    new_normals = []
    new_uvs = []
    level_indices = [np.asarray(source_ring, dtype=np.int64)]
    fractions = [float(value) for value in config["intermediate_fractions"]] + [1.0]
    for fraction in fractions:
        radial_scale = 1.0 + (tuck - 1.0) * fraction
        positions = np.column_stack([
            axis_xy + (mapped_ring[:, :2] - axis_xy) * radial_scale,
            mapped_ring[:, 2] + fraction * (bottom_z - mapped_ring[:, 2]),
        ])
        v = source_uv_ring[:, 1] + fraction * (bottom_v - source_uv_ring[:, 1])
        uv = np.column_stack([source_uv_ring[:, 0], v])
        start = source_count + sum(len(items) for items in new_vertices)
        level_indices.append(np.arange(start, start + len(source_ring), dtype=np.int64))
        new_vertices.append(positions)
        new_normals.append(np.zeros((len(source_ring), 3), dtype=np.float64))
        new_uvs.append(uv)

    skirt_triangles = []
    for index, a in enumerate(source_ring):
        next_index = (index + 1) % len(source_ring)
        b = source_ring[next_index]
        edge_direction = _edge_direction(source_t, a, b)
        for level in range(len(level_indices) - 1):
            top_a, top_b = int(level_indices[level][index]), int(level_indices[level][next_index])
            bottom_a = int(level_indices[level + 1][index])
            bottom_b = int(level_indices[level + 1][next_index])
            if edge_direction == (a, b):
                pair = [(top_b, top_a, bottom_a), (top_b, bottom_a, bottom_b)]
            elif edge_direction == (b, a):
                pair = [(top_a, top_b, bottom_b), (top_a, bottom_b, bottom_a)]
            else:
                raise SourceManifestError(f"neck boundary edge {a}-{b} has invalid winding")
            skirt_triangles.extend(pair)

    vertices = np.vstack([source_p, *new_vertices]).astype(np.float32)
    normals = np.vstack([source_n, *new_normals]).astype(np.float32)
    uvs = np.vstack([source_uv, *new_uvs]).astype(np.float32)
    triangles = np.vstack([source_t, np.asarray(skirt_triangles, dtype=np.int64)]).astype(np.int32)
    if len(set(source_ring)) != len(source_ring):
        raise SourceManifestError("neck-skirt boundary loop repeats a source vertex")
    source_edges, source_orientation_conflicts = _edge_audit(source_t)
    combined_edges, combined_orientation_conflicts = _edge_audit(triangles)
    ring_edges = {tuple(sorted((int(a), int(b))))
                  for a, b in zip(source_ring, source_ring[1:] + source_ring[:1])}
    bottom_ring = [int(index) for index in level_indices[-1]]
    bottom_edges = {tuple(sorted((a, b)))
                    for a, b in zip(bottom_ring, bottom_ring[1:] + bottom_ring[:1])}
    source_boundary = {edge for edge, count in source_edges.items() if count == 1}
    combined_boundary = {edge for edge, count in combined_edges.items() if count == 1}
    source_nonmanifold = {edge for edge, count in source_edges.items() if count > 2}
    combined_nonmanifold = {edge for edge, count in combined_edges.items() if count > 2}
    new_edges = {edge for edge in combined_edges if edge[0] >= source_count or edge[1] >= source_count}
    if any(combined_edges[edge] != (1 if edge in bottom_edges else 2) for edge in new_edges):
        raise SourceManifestError("neck skirt has an open/non-manifold edge away from its bottom ring")
    if not ring_edges.issubset(source_boundary) or any(combined_edges.get(edge) != 2 for edge in ring_edges):
        raise SourceManifestError("neck skirt did not close every source boundary edge at the head seam")
    if (source_boundary - ring_edges) != (combined_boundary - bottom_edges):
        raise SourceManifestError("neck-skirt boundary audit found an unexpected open edge")
    if source_nonmanifold != combined_nonmanifold:
        raise SourceManifestError("neck skirt introduced or removed a non-manifold source edge")
    if source_orientation_conflicts != combined_orientation_conflicts:
        raise SourceManifestError("neck skirt introduced a two-face orientation conflict")
    if any(edge in combined_orientation_conflicts for edge in new_edges):
        raise SourceManifestError("neck skirt has an interior edge with inconsistent face winding")
    skirt_edge_directions: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for tri in np.asarray(skirt_triangles, dtype=np.int64):
        for first, second in ((int(tri[0]), int(tri[1])),
                              (int(tri[1]), int(tri[2])),
                              (int(tri[2]), int(tri[0]))):
            skirt_edge_directions.setdefault((min(first, second), max(first, second)), []).append((first, second))
    for a, b in zip(source_ring, source_ring[1:] + source_ring[:1]):
        source_direction = _edge_direction(source_t, int(a), int(b))
        skirt_directions = skirt_edge_directions.get((min(int(a), int(b)), max(int(a), int(b))), [])
        if len(skirt_directions) != 1 or skirt_directions[0] != source_direction[::-1]:
            raise SourceManifestError(f"neck-skirt seam edge {a}-{b} is not oppositely wound")

    world_vertices = vertices.astype(np.float64)
    world_vertices[:source_count] = world_vertices[:source_count] * scale + translation
    face_vectors = np.cross(
        world_vertices[triangles[:, 1]] - world_vertices[triangles[:, 0]],
        world_vertices[triangles[:, 2]] - world_vertices[triangles[:, 0]],
    )
    valid_faces = np.linalg.norm(face_vectors, axis=1) > 1e-10
    normal_sums = np.zeros_like(world_vertices)
    for corner in range(3):
        np.add.at(normal_sums, triangles[valid_faces, corner], face_vectors[valid_faces])
    corrected_vertices = np.unique(np.concatenate([
        np.asarray(source_ring, dtype=np.int64),
        np.arange(source_count, len(vertices), dtype=np.int64),
    ]))
    correction_lengths = np.linalg.norm(normal_sums[corrected_vertices], axis=1, keepdims=True)
    if np.any(correction_lengths < 1e-10):
        raise SourceManifestError("neck-skirt normal reconstruction found a zero-area vertex fan")
    normals[corrected_vertices] = (normal_sums[corrected_vertices]
                                   / correction_lengths).astype(np.float32)

    ring_checks = []
    for fraction, ring_indices in zip([0.0, *fractions], level_indices):
        points = world_vertices[ring_indices]
        ring_inside = gi._ray_parity_inside(points, body_vertices, body_triangles)
        ring_distances = gi._point_surface_distances(points, body_vertices, body_triangles)
        ring_checks.append({
            "fraction": float(fraction),
            "inside_count": int(ring_inside.sum()),
            "vertex_count": int(len(points)),
            "surface_distance_cm": {
                "min": float(ring_distances.min()),
                "median": float(np.median(ring_distances)),
                "p95": float(np.percentile(ring_distances, 95)),
                "max": float(ring_distances.max()),
            },
        })
    if ring_checks[-1]["inside_count"] != len(bottom_ring):
        raise SourceManifestError("neck-skirt final ring failed the 4-ray g_body containment audit")

    return {"vertices": vertices, "normals": normals, "uv": uvs, "triangles": triangles}, {
        "added_vertices": int(sum(len(items) for items in new_vertices)),
        "added_triangles": int(len(skirt_triangles)),
        "normal_corrected_vertices": int(len(corrected_vertices)),
        "source_ring_vertices": source_ring,
        "intermediate_fractions": fractions[:-1],
        "end_ring_inside_body_count": int(inside.sum()),
        "end_ring_vertex_count": int(len(bottom_ring)),
        "end_ring_surface_distance_cm": {
            "min": float(distances.min()), "median": float(np.median(distances)),
            "p95": float(np.percentile(distances, 95)), "max": float(distances.max()),
        },
        "bottom_z_cm": bottom_z,
        "radial_scale": tuck,
        "axis_xy_cm": axis_xy.tolist(),
        "source_to_v1_ring_rms_cm": neck["alignment"]["rms_distance_cm"],
        "source_to_v1_ring_p95_cm": neck["alignment"]["p95_distance_cm"],
        "source_to_v1_ring_max_cm": neck["alignment"]["max_distance_cm"],
        "containment_method": "four-ray parity against v1 g_body",
        "ring_checks": ring_checks,
        "top_seam_closed_edges": len(ring_edges),
        "bottom_boundary_edges": len(bottom_edges),
        "source_boundary_edges": len(source_boundary),
        "combined_boundary_edges": len(combined_boundary),
        "source_nonmanifold_edges": len(source_nonmanifold),
        "combined_nonmanifold_edges": len(combined_nonmanifold),
        "source_orientation_conflicts": len(source_orientation_conflicts),
        "combined_orientation_conflicts": len(combined_orientation_conflicts),
        "new_skirt_edges": {
            "two_face": sum(combined_edges[edge] == 2 for edge in new_edges),
            "bottom_boundary": sum(combined_edges[edge] == 1 for edge in new_edges),
            "nonmanifold": sum(combined_edges[edge] > 2 for edge in new_edges),
            "orientation_conflicts": len(combined_orientation_conflicts & new_edges),
        },
    }


def _transform_nif_shape(shape: dict[str, np.ndarray], fit: dict) -> dict[str, np.ndarray]:
    """Map a source NIF shape into the validated Rust bind-space eye fit."""
    rotation = np.asarray(fit["rotation"], dtype=np.float64).reshape(3, 3)
    if not np.allclose(rotation, np.eye(3), atol=1e-8):
        raise SourceManifestError("non-identity source rotation needs a normal-transform implementation")
    mapped = dict(shape)
    mapped["vertices"] = (np.asarray(shape["vertices"], dtype=np.float64)
                          * float(fit["scale"]) + np.asarray(fit["translation"], dtype=np.float64))
    return mapped


def _compose_mesh(import_doc: dict, source_shapes: dict[str, dict[str, np.ndarray]],
                  body_model: dict, variant: str) -> tuple[dict, dict]:
    """Create one hairstyle's atlas-mapped, welded g_head arrays and 3-weight palette."""
    if variant not in VARIANTS:
        raise SourceManifestError(f"unknown Geralt v2 variant {variant!r}")
    selected_hair = VARIANTS[variant]["hair_shape"]
    hair_shapes = {"Short Pony Tail", "Long Pony Tail"}
    if not hair_shapes.issubset(source_shapes) or selected_hair not in source_shapes:
        raise SourceManifestError("the import sidecars do not contain both audited ponytail variants")
    fit = import_doc["placement"]
    neck = import_doc["placement"]["neck_boundary_reference"]
    cells = import_doc["atlas"]["cells"]
    head_arrays, skirt_stats = _add_neck_skirt(source_shapes["Head002"], body_model, fit, neck)
    parts_p: list[np.ndarray] = []
    parts_n: list[np.ndarray] = []
    parts_uv: list[np.ndarray] = []
    parts_t: list[np.ndarray] = []
    shape_stats = {}
    vertex_offset = 0

    omitted_shapes = []
    for record in import_doc["shapes"]:
        name = record["name"]
        if name in hair_shapes and name != selected_hair:
            omitted_shapes.append(name)
            continue
        if name == "Head002":
            p, n, uv, tris, stats = _split_shape_frame_aware(
                head_arrays, len(source_shapes[name]["vertices"]), fit, cells[name]["uv"], name
            )
        else:
            mapped_shape = _transform_nif_shape(source_shapes[name], fit)
            p, n, uv, tris, stats = _split_shape(mapped_shape, cells[name]["uv"], name)
        if len(p) == 0 or len(tris) == 0:
            raise SourceManifestError(f"{name}: no geometry after atlas mapping")
        parts_p.append(p)
        parts_n.append(n)
        parts_uv.append(uv)
        parts_t.append(tris + vertex_offset)
        vertex_offset += len(p)
        shape_stats[name] = stats

    vertices = np.vstack(parts_p).astype(np.float32)
    normals = np.vstack(parts_n).astype(np.float32)
    uvs = np.vstack(parts_uv).astype(np.float32)
    triangles = np.vstack(parts_t).astype(np.int32)
    pre_weld_vertex_count = len(vertices)
    vertices, normals, uvs, triangles = _deduplicate_mesh_precise(vertices, normals, uvs, triangles)
    if len(vertices) >= 65_536:
        raise SourceManifestError(f"{len(vertices)} unique vertices exceed the u16 Diesel topology index limit")
    if triangles.size and (int(triangles.min()) < 0 or int(triangles.max()) >= len(vertices)):
        raise SourceManifestError("deduplicated topology references a vertex outside the geometry")
    face_vectors = np.cross(
        vertices[triangles[:, 1]].astype(np.float64) - vertices[triangles[:, 0]].astype(np.float64),
        vertices[triangles[:, 2]].astype(np.float64) - vertices[triangles[:, 0]].astype(np.float64),
    )
    face_lengths = np.linalg.norm(face_vectors, axis=1)
    if np.any(face_lengths <= 1e-8) or np.any(triangles[:, 0] == triangles[:, 1]) \
            or np.any(triangles[:, 1] == triangles[:, 2]) or np.any(triangles[:, 2] == triangles[:, 0]):
        raise SourceManifestError("precision-welded topology contains a degenerate triangle")
    normal_lengths = np.linalg.norm(normals, axis=1)
    if (not np.isfinite(vertices).all() or not np.isfinite(normals).all() or not np.isfinite(uvs).all()
            or np.any(normal_lengths < 0.999) or np.any(normal_lengths > 1.001)):
        raise SourceManifestError("final geometry has non-finite attributes or non-unit normals")
    if np.any(uvs < -1e-6) or np.any(uvs > 1.0 + 1e-6):
        raise SourceManifestError("final atlas UVs escape the normalized [0, 1] texture domain")
    face_normals = face_vectors / face_lengths[:, None]
    face_normal_sums = normals[triangles].sum(axis=1).astype(np.float64)
    face_normal_lengths = np.linalg.norm(face_normal_sums, axis=1)
    if np.any(face_normal_lengths < 1e-8):
        raise SourceManifestError("final geometry contains a triangle with cancelling vertex normals")
    face_cosines = np.einsum("ij,ij->i", face_normals, face_normal_sums / face_normal_lengths[:, None])
    if np.any(face_cosines <= 0.0):
        raise SourceManifestError("final geometry contains a nonpositive geometric-normal alignment")

    head_indices, head_weights = v1.compute_joy_head_weights(vertices, bone_offset=1, jaw_lift=7.5)
    # NIF eyes, lashes and ponytails have a one-bone Head palette. Keep those parts rigid on
    # the target Head; Head002 and its neck bridge use the continuous Spine2/Neck/Head fit.
    uv_image = np.column_stack([uvs[:, 0], 1.0 - uvs[:, 1]])
    eye_cell = ((uv_image[:, 0] >= 0.5) & (uv_image[:, 0] < 0.75)
                & (uv_image[:, 1] >= 0.25) & (uv_image[:, 1] < 0.5))
    lash_cell = ((uv_image[:, 0] >= 0.5) & (uv_image[:, 0] < 0.75)
                 & (uv_image[:, 1] >= 0.75) & (uv_image[:, 1] < 1.0))
    hair_cell = ((uv_image[:, 0] < 0.5) & (uv_image[:, 1] >= 0.5))
    rigid_head = eye_cell | lash_cell | hair_cell
    for index in np.nonzero(rigid_head)[0]:
        head_indices[index] = (3, 0, 0, 0)
        head_weights[index] = (1.0, 0.0, 0.0)
    head_indices = np.asarray(head_indices)
    head_weights = np.asarray(head_weights, dtype=np.float32)
    weight_sums = head_weights.sum(axis=1)
    if (head_indices.shape != (len(vertices), 4) or head_weights.shape != (len(vertices), 3)
            or int(head_indices.min()) < 0 or int(head_indices.max()) >= 6
            or not np.isfinite(head_weights).all() or np.any(head_weights < -1e-7)
            or not np.allclose(weight_sums, 1.0, atol=1e-6, rtol=0.0)):
        raise SourceManifestError("final Geralt skin weights do not fit Rust's six-bone g_head palette")
    tangent_u, tangent_v = tangents.tangent_frames(vertices, normals, uvs, triangles)
    tangent_u = np.asarray(tangent_u, dtype=np.float32)
    tangent_v = np.asarray(tangent_v, dtype=np.float32)
    if (tangent_u.shape != vertices.shape or tangent_v.shape != vertices.shape
            or not np.isfinite(tangent_u).all() or not np.isfinite(tangent_v).all()):
        raise SourceManifestError("final UV tangent frames have invalid dimensions or non-finite values")

    bounds_min = vertices.min(axis=0)
    bounds_max = vertices.max(axis=0)
    center = (bounds_min + bounds_max) * 0.5
    radius = float(np.linalg.norm(vertices.astype(np.float64) - center, axis=1).max())
    packed = {
        "verts": [tuple(float(v) for v in row) for row in vertices],
        "normals": [tuple(float(v) for v in row) for row in normals],
        "uv0": [tuple(float(v) for v in row) for row in uvs],
        "blendindices": [tuple(int(v) for v in row) for row in head_indices],
        "blendweights": [tuple(float(v) for v in row) for row in head_weights],
        "uvdir_u": [tuple(float(v) for v in row) for row in tangent_u],
        "uvdir_v": [tuple(float(v) for v in row) for row in tangent_v],
        "indices": [int(v) for tri in triangles for v in tri],
        "atoms": [{"base_vertex": 0, "tri_count": int(len(triangles)), "base_index": 0,
                   "slice_len": int(len(vertices)), "material_id": 0}],
        "bmin": tuple(float(v) for v in bounds_min),
        "bmax": tuple(float(v) for v in bounds_max),
        "radius": radius,
    }
    return packed, {"variant": VARIANTS[variant]["label"], "selected_hair": selected_hair,
                    "omitted_shapes": omitted_shapes, "per_shape": shape_stats,
        "neck_skirt": skirt_stats, "vertex_count": len(vertices),
        "pre_weld_vertex_count": int(pre_weld_vertex_count),
        "triangle_count": len(triangles),
        "rigid_head_vertices": int(rigid_head.sum()),
        "weighted_face_vertices": int((~rigid_head).sum()),
        "mesh_validation": {
            "degenerate_triangles": 0,
            "nonpositive_normal_faces": 0,
            "minimum_face_normal_cosine": float(face_cosines.min()),
            "normal_repairs": int(sum(item["normal_repairs"] for item in shape_stats.values())),
            "discarded_degenerate_triangles": int(sum(
                item["discarded_degenerate_triangles"] for item in shape_stats.values()
            )),
            "uv_domain": [float(uvs.min()), float(uvs.max())],
        },
        "skin_weight_validation": {
            "palette_bones": 6,
            "min_weight": float(head_weights.min()),
            "max_weight": float(head_weights.max()),
            "max_sum_error": float(np.max(np.abs(weight_sums - 1.0))),
            "max_blend_index": int(head_indices.max()),
        }}


def _split_shape_frame_aware(shape: dict[str, np.ndarray], nif_vertex_count: int, fit: dict,
                             cell: list[float], name: str
                             ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, int]]:
    """Split a NIF-space shape with a small set of already-world-space bridge vertices."""
    # Delegate the clipping to `_split_shape` after explicitly transform-correcting all positions.
    p = np.asarray(shape["vertices"], dtype=np.float64).copy()
    p[:nif_vertex_count] = p[:nif_vertex_count] * float(fit["scale"]) + np.asarray(fit["translation"])
    mapped_shape = {**shape, "vertices": p}
    return _split_shape(mapped_shape, cell, name)


def _patch_model(model_bytes: bytes, packed: dict) -> bytes:
    """Patch only the `g_head` geometry, topology, and model-data payloads in one Rust model."""
    mf, pointers, target = gi._g_head_contract(model_bytes)
    section = pointers["section_pointers"]
    geometry_id = section["geometry"]
    topology_id = section["topology"]
    model_id = section["model_data"]
    updated = []
    for current in mf.sections:
        if current.id == geometry_id:
            geometry = dm.decode_geometry(current.payload)
            geometry.update({
                "vert_count": len(packed["verts"]),
                "verts": packed["verts"],
                "normals": packed["normals"],
                "uv0": packed["uv0"],
                "blendindices": packed["blendindices"],
                "blendweights": packed["blendweights"],
                "uvdir_v": packed["uvdir_v"],
                "uvdir_u": packed["uvdir_u"],
            })
            payload = dm.encode_geometry(geometry)
            check = dm.decode_geometry(payload)
            if len(check["verts"]) != len(packed["verts"]):
                raise SourceManifestError("encoded g_head geometry vertex count did not round-trip")
            updated.append(dm.Section(current.type, current.id, payload))
        elif current.id == topology_id:
            topology = dm.decode_topology(current.payload)
            topology["indices"] = packed["indices"]
            if len(topology["indices"]) != packed["atoms"][0]["tri_count"] * 3:
                raise SourceManifestError("g_head topology index count and atom triangle count disagree")
            payload = dm.encode_topology(topology)
            check = dm.decode_topology(payload)
            if check["indices"] != packed["indices"]:
                raise SourceManifestError("encoded g_head topology did not round-trip")
            updated.append(dm.Section(current.type, current.id, payload))
        elif current.id == model_id:
            model_data = dm.decode_model_data(current.payload)
            model_data["atoms"] = packed["atoms"]
            model_data["bounds_min"] = packed["bmin"]
            model_data["bounds_max"] = packed["bmax"]
            model_data["bounding_radius"] = packed["radius"]
            updated.append(dm.Section(current.type, current.id, dm.encode_model_data(model_data)))
        else:
            updated.append(current)
    result = dm.ModelFile(updated).write()
    # Re-resolve all g_head pointers and verify the model's palette is still Rust's six bones.
    _mf, _pointers, post = gi._g_head_contract(result)
    palette = post["skinbones"]["objects"]
    if palette != target["skinbones"]["objects"] or len(palette) != 6:
        raise SourceManifestError(f"g_head skin palette changed unexpectedly: {palette}")
    if len(post["geometry"]["verts"]) != len(packed["verts"]):
        raise SourceManifestError("patched g_head geometry did not decode at its new vertex count")
    if len(post["topology"]["indices"]) != len(packed["indices"]):
        raise SourceManifestError("patched g_head topology did not decode at its new index count")
    return result


def _resize_rgba(image: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Deterministically resize RGBA to (width, height) with the pinned Pillow build."""
    im = Image.fromarray(np.asarray(image, dtype=np.uint8), "RGBA")
    if im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.uint8).copy()


def _source_dds(archive: zipfile.ZipFile, filename: str) -> np.ndarray:
    member = f"textures/actors/geralt/{filename}"
    try:
        data = archive.read(member)
    except KeyError as exc:
        raise SourceManifestError(f"required NIF texture is missing from ZIP: {member}") from exc
    return ga.dds_pixels(data)


def _make_atlases(archive: zipfile.ZipFile, import_doc: dict, variant: str
                  ) -> tuple[bytes, bytes, dict]:
    """Map source textures into v1's 2048-square resources for one selected hairstyle."""
    if variant not in VARIANTS:
        raise SourceManifestError(f"unknown Geralt v2 variant {variant!r}")
    selected_hair = VARIANTS[variant]["hair_shape"]
    head_diffuse = _source_dds(archive, "geralt_head_bm-2.dds")
    head_normal = _source_dds(archive, "geralt_head_nm.dds")
    head_mask = _source_dds(archive, "geralt_head_mm.dds")
    eyes_diffuse = _source_dds(archive, "eyes_bm.dds")
    eyes_normal = _source_dds(archive, "eyes_nm.dds")
    lashes_diffuse = _source_dds(archive, "eyelashes.dds")
    hair_diffuse = _source_dds(archive, "hair_d.dds")
    hair_normal = _source_dds(archive, "beard_n.dds")

    diffuse = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype=np.uint8)
    normal = np.empty_like(diffuse)
    normal[:, :] = np.array([255, 128, 0, 128], dtype=np.uint8)

    cells = import_doc["atlas"]["cells"]

    def rect(name: str) -> tuple[int, int, int, int]:
        u, us, v, vs = (float(x) for x in cells[name]["uv"])
        return (round(u * ATLAS_SIZE), round(v * ATLAS_SIZE),
                round((u + us) * ATLAS_SIZE), round((v + vs) * ATLAS_SIZE))

    def place_rgb(dst: np.ndarray, cell_name: str, image: np.ndarray, alpha: np.ndarray | int) -> None:
        x0, y0, x1, y1 = rect(cell_name)
        expected = (y1 - y0, x1 - x0)
        if image.shape[:2] != expected:
            image = _resize_rgba(image, (x1 - x0, y1 - y0))
        dst[y0:y1, x0:x1, :3] = image[:, :, :3]
        if isinstance(alpha, int):
            dst[y0:y1, x0:x1, 3] = alpha
        else:
            alpha = np.asarray(alpha, dtype=np.uint8)
            if alpha.shape != expected:
                alpha = np.asarray(Image.fromarray(alpha).resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS))
            dst[y0:y1, x0:x1, 3] = alpha

    # The upper-half mask is the source environment/gloss mask remapped into the
    # existing diffuse-alpha channel. Keep every face texel above alpha_ref=0.05.
    face = _resize_rgba(head_diffuse, (1024, 1024))
    mask_rgb = _resize_rgba(head_mask, (1024, 1024))[:, :, :3].astype(np.float32)
    mask_gray = mask_rgb.mean(axis=2)
    face_gloss = np.clip(np.floor(ATLAS_ALPHA_OPAQUE + mask_gray * (10.0 / 255.0) + 0.5),
                         ATLAS_ALPHA_OPAQUE, 32).astype(np.uint8)
    place_rgb(diffuse, "Head002", face, face_gloss)
    x0, y0, x1, y1 = rect("Head002")
    face_nm = _resize_rgba(head_normal, (x1 - x0, y1 - y0))
    face_nm_pd2 = v1.dds.pd2_normal_channels(face_nm, invert_y=True)
    normal[y0:y1, x0:x1] = face_nm_pd2

    eyes = _resize_rgba(eyes_diffuse, (512, 512))
    place_rgb(diffuse, "Eye Balls", eyes, 28)
    x0, y0, x1, y1 = rect("Eye Balls")
    eye_nm = _resize_rgba(eyes_normal, (x1 - x0, y1 - y0))
    normal[y0:y1, x0:x1] = v1.dds.pd2_normal_channels(eye_nm, invert_y=True)

    lashes = _resize_rgba(lashes_diffuse, (512, 512))
    lash_thresholds = (import_doc["material_parameters"]["Eye Lash 1"]["cutout_alpha_reference"],
                       import_doc["material_parameters"]["Eye Lash 2"]["cutout_alpha_reference"])
    if lash_thresholds[0] != lash_thresholds[1]:
        raise SourceManifestError(f"two lash cards declare different cutout thresholds: {lash_thresholds}")
    lashes[:, :, 3] = np.where(lashes[:, :, 3] >= int(lash_thresholds[0]),
                               ATLAS_ALPHA_CUTOUT, 0).astype(np.uint8)
    place_rgb(diffuse, "Eye Lash 1", lashes, lashes[:, :, 3])

    hair_size = (1024, 512)
    hair = _resize_rgba(hair_diffuse, hair_size)
    hair_nm = _resize_rgba(hair_normal, hair_size)
    hair_stats = {}
    threshold = import_doc["material_parameters"][selected_hair]["cutout_alpha_reference"]
    if threshold is None:
        raise SourceManifestError(f"{selected_hair} has no source alpha-test threshold")
    cutout = np.where(hair[:, :, 3] >= int(threshold), ATLAS_ALPHA_CUTOUT, 0).astype(np.uint8)
    place_rgb(diffuse, selected_hair, hair, cutout)
    x0, y0, x1, y1 = rect(selected_hair)
    hair_nm_pd2 = v1.dds.pd2_normal_channels(hair_nm, invert_y=True)
    normal[y0:y1, x0:x1] = hair_nm_pd2
    hair_stats[selected_hair] = {
        "threshold": int(threshold),
        "opaque_texels": int(np.count_nonzero(cutout)),
        "transparent_texels": int(cutout.size - np.count_nonzero(cutout)),
    }

    diffuse_dds = v1.encode_cutout_head_df_dds(diffuse)
    normal_dds = v1.encode_rgba_dds(normal)
    if len(diffuse_dds) != 5_592_560 or len(normal_dds) != 5_592_560:
        raise SourceManifestError(f"atlas DDS sizes differ from the 2048 DXT5 full-mip contract: "
                                  f"{len(diffuse_dds)}/{len(normal_dds)}")
    for label, data in (("diffuse", diffuse_dds), ("normal", normal_dds)):
        header = ga.read_dds(data)
        if (header["width"], header["height"], header["mips"], header["fourcc"]) != (
                ATLAS_SIZE, ATLAS_SIZE, 12, b"DXT5"):
            raise SourceManifestError(f"{label} atlas header violates the 2048 DXT5 12-mip contract: {header}")
    decoded_diffuse = ga.dds_pixels(diffuse_dds)
    selected_bounds = rect(selected_hair)
    omitted_hair = VARIANTS["b" if variant == "a" else "a"]["hair_shape"]
    omitted_bounds = rect(omitted_hair)
    x0, y0, x1, y1 = selected_bounds
    selected_alpha = decoded_diffuse[y0:y1, x0:x1, 3]
    ox0, oy0, ox1, oy1 = omitted_bounds
    omitted_alpha = decoded_diffuse[oy0:oy1, ox0:ox1, 3]
    if (not np.any(selected_alpha == 0) or not np.any(selected_alpha >= 8)
            or np.any(omitted_alpha != 0)):
        raise SourceManifestError(f"{selected_hair} atlas cutout failed decode/variant-isolation checks")
    if hair_stats[selected_hair]["opaque_texels"] == 0 or hair_stats[selected_hair]["transparent_texels"] == 0:
        raise SourceManifestError(f"{selected_hair} source cutout does not contain opaque and transparent texels")
    return diffuse_dds, normal_dds, {
        "size": [ATLAS_SIZE, ATLAS_SIZE],
        "format": "DXT5/BC3, 12 mip levels",
        "diffuse_sha256": _sha256(diffuse_dds),
        "normal_sha256": _sha256(normal_dds),
        "opaque_face_alpha_min": int(face_gloss.min()),
        "opaque_face_alpha_max": int(face_gloss.max()),
        "selected_hair": selected_hair,
        "hair_cutouts": hair_stats,
        "eyelash_cutout_texels": int(np.count_nonzero(lashes[:, :, 3])),
        "eyes_cell_bounds": list(rect("Eye Balls")),
        "face_cell_bounds": list(rect("Head002")),
    }


def _build_variant(import_doc: dict, source_zip: zipfile.ZipFile,
                   shape_arrays: dict[str, dict[str, np.ndarray]], base_bytes: bytes,
                   variant: str, output_path: Path) -> tuple[Path, dict, dict]:
    """Build and audit one mutually exclusive hairstyle pack against the pinned v1 ZIP."""
    if variant not in VARIANTS:
        raise SourceManifestError(f"unknown Geralt v2 variant {variant!r}")
    output_path = _safe_output_path(output_path)
    with zipfile.ZipFile(io.BytesIO(base_bytes)) as base_zip:
        names = [info.filename for info in base_zip.infolist()]
        if len(names) != len(set(names)):
            raise SourceManifestError("v1 pack contains duplicate member names")
        files = {name: base_zip.read(name) for name in names}

    prefix = "Geralt over Rust"
    model_member = f"{prefix}/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1.model"
    menu_model_member = f"{prefix}/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_menu.model"
    df_member = f"{prefix}/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_head_df.texture"
    nm_member = f"{prefix}/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_head_nm.texture"
    icon_member = f"{prefix}/{v1.WILD_ICON_PATH}"
    required_members = {model_member, menu_model_member, df_member, nm_member, icon_member}
    if required_members - files.keys():
        raise SourceManifestError(f"v1 pack is missing required members: {sorted(required_members - files.keys())}")

    base_mf, _pointers, _target_head = gi._g_head_contract(files[model_member])
    target_body = gi._drawable_contract(base_mf, "g_body")
    packed, geometry_stats = _compose_mesh(import_doc, shape_arrays, target_body, variant)
    model = _patch_model(files[model_member], packed)
    menu_model = _patch_model(files[menu_model_member], packed)
    df_dds, nm_dds, texture_stats = _make_atlases(source_zip, import_doc, variant)

    empty_mesh = {
        "verts": np.asarray([[0.0, 0.0, 0.0]], dtype=np.float32),
        "normals": np.asarray([[0.0, 0.0, 1.0]], dtype=np.float32),
        "uvs": np.asarray([[0.0, 0.0]], dtype=np.float32),
        "tris": np.empty((0, 3), dtype=np.int32),
    }
    mesh_for_icon = {
        "verts": np.asarray(packed["verts"], dtype=np.float32),
        "normals": np.asarray(packed["normals"], dtype=np.float32),
        "uvs": np.asarray(packed["uv0"], dtype=np.float32),
        "tris": np.asarray(packed["indices"], dtype=np.int32).reshape(-1, 3),
    }
    with Image.open(io.BytesIO(df_dds)) as diffuse_image:
        diffuse_pixels = np.asarray(diffuse_image.convert("RGBA"), dtype=np.uint8)
    portrait = v1.render_head_portrait(empty_mesh, mesh_for_icon, diffuse_pixels[:, :, :3],
                                       diffuse_pixels, alpha_cut=True)
    icon_dds = v1.make_character_icon_dds(portrait)

    files[model_member] = model
    files[menu_model_member] = menu_model
    files[df_member] = df_dds
    files[nm_member] = nm_dds
    files[icon_member] = icon_dds

    changed = []
    with zipfile.ZipFile(io.BytesIO(base_bytes)) as original:
        for name in sorted(files):
            if original.read(name) != files[name]:
                changed.append(name)
    if set(changed) != required_members:
        unexpected = sorted(set(changed) - required_members)
        missing = sorted(required_members - set(changed))
        raise SourceManifestError(f"{VARIANTS[variant]['label']} member audit failed; "
                                  f"unexpected={unexpected}, unchanged={missing}")

    v1.write_deterministic_zip(files, [output_path])
    with zipfile.ZipFile(output_path) as built_zip:
        bad_member = built_zip.testzip()
        if bad_member is not None:
            raise SourceManifestError(f"{output_path}: CRC failure in {bad_member}")
        if set(built_zip.namelist()) != set(files):
            raise SourceManifestError(f"{output_path}: member list differs from the v1 source")
    digest = verify_checksum(output_path, ROOT)
    if BASE_V1.read_bytes() != base_bytes:
        raise SourceManifestError("the protected v1 Geralt ZIP changed during the v2 build")
    mesh_audit = geometry_stats["mesh_validation"]
    weight_audit = geometry_stats["skin_weight_validation"]
    skirt_audit = geometry_stats["neck_skirt"]
    hair_audit = geometry_stats["per_shape"][geometry_stats["selected_hair"]]
    ring_counts = ",".join(f"{item['inside_count']}/{item['vertex_count']}"
                            for item in skirt_audit["ring_checks"])
    print(f"{VARIANTS[variant]['label']}: {VARIANTS[variant]['hair_shape']}; "
          f"{geometry_stats['vertex_count']:,} vertices, {geometry_stats['triangle_count']:,} triangles; "
          f"hair UV: {hair_audit['split_triangles']} split, "
          f"{hair_audit['discarded_degenerate_triangles']} zero-area slivers discarded")
    print(f"mesh audit: {mesh_audit['degenerate_triangles']} degenerate, "
          f"{mesh_audit['nonpositive_normal_faces']} nonpositive-normal faces, "
          f"min cosine {mesh_audit['minimum_face_normal_cosine']:.4f}, "
          f"{mesh_audit['normal_repairs']} local normal repairs; "
          f"weight-sum error {weight_audit['max_sum_error']:.1g}")
    print(f"skirt audit: ring containment {ring_counts} (four-ray parity); "
          f"seam {skirt_audit['top_seam_closed_edges']} closed, "
          f"bottom {skirt_audit['bottom_boundary_edges']} open; "
          f"source edges {skirt_audit['source_boundary_edges']} boundary/"
          f"{skirt_audit['source_nonmanifold_edges']} non-manifold/"
          f"{skirt_audit['source_orientation_conflicts']} orientation conflicts unchanged")
    print(f"texture: 2048 DXT5, 12 mips; hair threshold "
          f"{texture_stats['hair_cutouts'][texture_stats['selected_hair']]['threshold']}, "
          f"diffuse {texture_stats['diffuse_sha256'][:12]}, normal {texture_stats['normal_sha256'][:12]}; "
          f"changed {len(changed)} v1 members; sha256 {digest}")
    return output_path, geometry_stats, texture_stats


def build_v2(*, variants: tuple[str, ...] = ("a", "b"),
             output_paths: dict[str, Path] | None = None) -> dict[str, Path]:
    """Build the requested v2.a/v2.b variants without touching the pinned v1 ZIP."""
    determinism.enter(__file__)
    variants = tuple(variants)
    if not variants or any(variant not in VARIANTS for variant in variants):
        raise SourceManifestError(f"variants must be a non-empty selection of {tuple(VARIANTS)}")
    if len(set(variants)) != len(variants):
        raise SourceManifestError(f"duplicate Geralt v2 variant requested: {variants}")
    output_paths = output_paths or {}
    if set(output_paths) - set(variants):
        raise SourceManifestError(f"output paths supplied for unrequested variants: {sorted(set(output_paths) - set(variants))}")
    targets = {variant: _safe_output_path(Path(output_paths.get(variant, VARIANTS[variant]["output"])))
               for variant in variants}
    if len(set(targets.values())) != len(targets):
        raise SourceManifestError("v2.a and v2.b must have distinct output paths")

    import_json_path = gi.build_import(force=True)
    import_doc = json.loads(import_json_path.read_text(encoding="utf-8"))
    expected_profiles = {
        VARIANTS[key]["label"]: {
            "hair_shape": VARIANTS[key]["hair_shape"],
            "omitted_hair_shape": VARIANTS[key]["omitted_hair_shape"],
        }
        for key in VARIANTS
    }
    if import_doc.get("pack_variants") != expected_profiles:
        raise SourceManifestError("import JSON hairstyle profiles do not match the v2.a/v2.b build contract")
    source = parse_source(gi.SOURCE_TXT)
    verify_source(source)
    if import_doc["source"]["archive_sha256"] != source.fields["ARCHIVE_SHA256"]:
        raise SourceManifestError("import JSON and source provenance manifest have different archive hashes")
    if not BASE_V1.is_file():
        raise SourceManifestError(f"v1 reference pack is missing: {BASE_V1}")
    base_bytes = BASE_V1.read_bytes()
    base_digest = _sha256(base_bytes)
    if base_digest != V1_SHA256:
        raise SourceManifestError(f"v1 pack sha256 is {base_digest}, expected pinned {V1_SHA256}; "
                                  "refusing to write a v2 pack against a changed v1 baseline")
    if import_doc["target"]["base_v1_sha256"] != base_digest:
        raise SourceManifestError("import JSON and on-disk v1 base have different SHA-256 digests")

    shape_arrays = {record["name"]: _npz_shape(ROOT / "build/geralt_import", record)
                    for record in import_doc["shapes"]}
    built: dict[str, Path] = {}
    with zipfile.ZipFile(source.archive) as source_zip:
        for variant in variants:
            path, _geometry_stats, _texture_stats = _build_variant(
                import_doc, source_zip, shape_arrays, base_bytes, variant, targets[variant]
            )
            built[variant] = path
    if _sha256(BASE_V1.read_bytes()) != V1_SHA256:
        raise SourceManifestError("the protected Geralt v1 ZIP no longer matches its pinned SHA-256")
    return built


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", choices=("all", *VARIANTS), default="all",
                    help="build both hairstyles (default), or only v2.a Long / v2.b Short")
    ap.add_argument("--out", type=Path,
                    help="override one selected variant's ZIP path; constrained to dist/Geralt/")
    args = ap.parse_args(argv)
    if args.out is not None and args.variant == "all":
        ap.error("--out requires --variant a or --variant b")
    variants = tuple(VARIANTS) if args.variant == "all" else (args.variant,)
    output_paths = {args.variant: args.out} if args.out is not None else None
    built = build_v2(variants=variants, output_paths=output_paths)
    for variant, path in built.items():
        print(f"built {VARIANTS[variant]['label']}: {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
