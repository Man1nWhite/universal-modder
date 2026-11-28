"""Geralt v2 hairstyle separation and build-time geometry/texture contracts."""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "tools" / "pd2-las"),
    str(ROOT / "tools"),
    str(ROOT / "tools" / "pd2-port"),
]

import build_geralt_v2_mod as geralt_v2  # noqa: E402
import geralt_import  # noqa: E402
import geralt_archive  # noqa: E402
import build_joy_head_mods as v1  # noqa: E402
from pack_checksum import verify_checksum  # noqa: E402
from pack_sources import SourceManifestError  # noqa: E402


@pytest.fixture(scope="module")
def mesh_inputs():
    """Build the import contract and its measured Rust body reference once for this module."""
    import_path = geralt_import.build_import(force=True)
    document = json.loads(import_path.read_text(encoding="utf-8"))
    shapes = {
        record["name"]: geralt_v2._npz_shape(ROOT / "build/geralt_import", record)
        for record in document["shapes"]
    }
    model_member = (f"Geralt over Rust/{v1.WILD_UNIT_DIR}/"
                   "npc_criminal_wild_1.model")
    with zipfile.ZipFile(geralt_v2.BASE_V1) as archive:
        model_file, _pointers, _head = geralt_import._g_head_contract(archive.read(model_member))
        body = geralt_import._drawable_contract(model_file, "g_body")
    return document, shapes, body


def test_variant_names_and_hair_mapping_are_explicit():
    assert geralt_v2.VARIANTS["a"]["label"] == "v2.a"
    assert geralt_v2.VARIANTS["a"]["hair_shape"] == "Long Pony Tail"
    assert geralt_v2.VARIANTS["a"]["omitted_hair_shape"] == "Short Pony Tail"
    assert geralt_v2.VARIANTS["b"]["label"] == "v2.b"
    assert geralt_v2.VARIANTS["b"]["hair_shape"] == "Short Pony Tail"
    assert geralt_v2.VARIANTS["b"]["omitted_hair_shape"] == "Long Pony Tail"


def test_composed_mesh_variant_and_quality_contract(mesh_inputs):
    document, shapes, body = mesh_inputs
    expected_profiles = {
        variant["label"]: {
            "hair_shape": variant["hair_shape"],
            "omitted_hair_shape": variant["omitted_hair_shape"],
        }
        for variant in geralt_v2.VARIANTS.values()
    }
    assert document["pack_variants"] == expected_profiles

    for variant, contract in geralt_v2.VARIANTS.items():
        packed, stats = geralt_v2._compose_mesh(document, shapes, body, variant)
        assert stats["selected_hair"] == contract["hair_shape"]
        assert stats["omitted_shapes"] == [contract["omitted_hair_shape"]]
        assert contract["hair_shape"] in stats["per_shape"]
        assert contract["omitted_hair_shape"] not in stats["per_shape"]

        # The UV clipping path must retain both ponytail atlases while discarding only
        # zero-area clip slivers; every output triangle and normal is audited afterwards.
        hair = stats["per_shape"][contract["hair_shape"]]
        assert hair["source_triangles"] > 1_000
        assert hair["split_triangles"] > 0
        assert hair["clipped_patches"] > hair["split_triangles"]
        assert hair["uv_bounds"]["min"][0] >= hair["uv_cell_bounds"]["min"][0] - 1e-6
        assert hair["uv_bounds"]["max"][1] <= hair["uv_cell_bounds"]["max"][1] + 1e-6

        mesh = stats["mesh_validation"]
        assert mesh["degenerate_triangles"] == 0
        assert mesh["nonpositive_normal_faces"] == 0
        assert mesh["minimum_face_normal_cosine"] > 0.0
        assert mesh["discarded_degenerate_triangles"] >= 0
        assert 0 <= mesh["uv_domain"][0] < mesh["uv_domain"][1] <= 1.0

        vertices = np.asarray(packed["verts"], dtype=np.float64)
        normals = np.asarray(packed["normals"], dtype=np.float64)
        uvs = np.asarray(packed["uv0"], dtype=np.float64)
        triangles = np.asarray(packed["indices"], dtype=np.int64).reshape(-1, 3)
        face_vectors = np.cross(vertices[triangles[:, 1]] - vertices[triangles[:, 0]],
                                vertices[triangles[:, 2]] - vertices[triangles[:, 0]])
        face_lengths = np.linalg.norm(face_vectors, axis=1)
        assert np.all(face_lengths > 1e-8)
        normal_lengths = np.linalg.norm(normals, axis=1)
        assert np.allclose(normal_lengths, 1.0, atol=1e-3)
        face_cosine = np.einsum(
            "ij,ij->i", face_vectors / face_lengths[:, None], normals[triangles].sum(axis=1)
        )
        assert np.all(face_cosine > 0.0)
        assert np.all((uvs >= -1e-6) & (uvs <= 1.0 + 1e-6))

        weights = np.asarray(packed["blendweights"], dtype=np.float64)
        blend_indices = np.asarray(packed["blendindices"], dtype=np.int64)
        assert blend_indices.shape == (len(vertices), 4)
        assert np.all((blend_indices >= 0) & (blend_indices < 6))
        assert np.all(weights >= -1e-7)
        assert np.allclose(weights.sum(axis=1), 1.0, atol=1e-6, rtol=0.0)
        assert stats["skin_weight_validation"]["max_sum_error"] <= 1e-6

        skirt = stats["neck_skirt"]
        assert skirt["added_vertices"] == 180
        assert skirt["added_triangles"] == 360
        assert skirt["top_seam_closed_edges"] == 60
        assert skirt["bottom_boundary_edges"] == 60
        assert skirt["source_boundary_edges"] == skirt["combined_boundary_edges"]
        assert skirt["source_nonmanifold_edges"] == skirt["combined_nonmanifold_edges"]
        assert skirt["source_orientation_conflicts"] == skirt["combined_orientation_conflicts"]
        assert skirt["new_skirt_edges"] == {
            "two_face": 480,
            "bottom_boundary": 60,
            "nonmanifold": 0,
            "orientation_conflicts": 0,
        }
        ring_checks = skirt["ring_checks"]
        assert [ring["inside_count"] for ring in ring_checks] == [12, 24, 30, 60]
        assert all(ring["vertex_count"] == 60 for ring in ring_checks)
        assert ring_checks[-1]["inside_count"] == ring_checks[-1]["vertex_count"]


def test_built_zips_are_isolated_and_preserve_v1():
    v1_bytes = geralt_v2.BASE_V1.read_bytes()
    assert hashlib.sha256(v1_bytes).hexdigest() == geralt_v2.V1_SHA256
    required_members = {
        f"Geralt over Rust/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1.model",
        f"Geralt over Rust/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_menu.model",
        f"Geralt over Rust/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_head_df.texture",
        f"Geralt over Rust/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_head_nm.texture",
        f"Geralt over Rust/{v1.WILD_ICON_PATH}",
    }
    model_member = f"Geralt over Rust/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1.model"
    diffuse_member = f"Geralt over Rust/{v1.WILD_UNIT_DIR}/npc_criminal_wild_1_head_df.texture"
    long_cell = (0.0, 0.5, 0.75, 0.25)
    short_cell = (0.0, 0.5, 0.5, 0.25)

    with zipfile.ZipFile(geralt_v2.BASE_V1) as original:
        base_files = {name: original.read(name) for name in original.namelist()}
    for variant, contract in geralt_v2.VARIANTS.items():
        path = contract["output"]
        digest = verify_checksum(path, ROOT)
        assert digest == hashlib.sha256(path.read_bytes()).hexdigest()
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None
            assert set(archive.namelist()) == set(base_files)
            files = {name: archive.read(name) for name in archive.namelist()}
        changed = {name for name in files if files[name] != base_files[name]}
        assert changed == required_members

        with zipfile.ZipFile(path) as archive:
            _model, _pointers, head = geralt_import._g_head_contract(archive.read(model_member))
            geometry = head["geometry"]
            topology = head["topology"]
            vertices = np.asarray(geometry["verts"], dtype=np.float64)
            normals = np.asarray(geometry["normals"], dtype=np.float64)
            uvs = np.asarray(geometry["uv0"], dtype=np.float64)
            weights = np.asarray(geometry["blendweights"], dtype=np.float64)
            blend_indices = np.asarray(geometry["blendindices"], dtype=np.int64)
            triangles = np.asarray(topology["indices"], dtype=np.int64).reshape(-1, 3)
            face_vectors = np.cross(vertices[triangles[:, 1]] - vertices[triangles[:, 0]],
                                    vertices[triangles[:, 2]] - vertices[triangles[:, 0]])
            face_lengths = np.linalg.norm(face_vectors, axis=1)
            assert np.all(face_lengths > 1e-8)
            face_cosine = np.einsum(
                "ij,ij->i", face_vectors / face_lengths[:, None], normals[triangles].sum(axis=1)
            )
            assert np.all(face_cosine > 0.0)
            assert np.allclose(weights.sum(axis=1), 1.0, atol=1e-6, rtol=0.0)
            assert np.all((blend_indices >= 0) & (blend_indices < 6))

            # The selected hairstyle's UV cell has triangles; the mutually exclusive
            # hairstyle's cell has none. UVs are checked after the model codec round-trip.
            image_uv = np.column_stack([uvs[:, 0], 1.0 - uvs[:, 1]])
            hair_counts = {}
            for name, (u, us, v, vs) in (("Long Pony Tail", long_cell),
                                         ("Short Pony Tail", short_cell)):
                in_cell = ((image_uv[:, 0] >= u + 2 / 2048 - 1e-6)
                           & (image_uv[:, 0] <= u + us - 2 / 2048 + 1e-6)
                           & (image_uv[:, 1] >= v + 2 / 2048 - 1e-6)
                           & (image_uv[:, 1] <= v + vs - 2 / 2048 + 1e-6))
                hair_counts[name] = int(in_cell.sum())
            assert hair_counts[contract["hair_shape"]] > 0
            assert hair_counts[contract["omitted_hair_shape"]] == 0

            diffuse = geralt_archive.dds_pixels(archive.read(diffuse_member))
            selected_cell = long_cell if variant == "a" else short_cell
            omitted_cell = short_cell if variant == "a" else long_cell
            for cell, should_be_empty in ((selected_cell, False), (omitted_cell, True)):
                u, us, v, vs = cell
                x0, y0 = round(u * 2048), round(v * 2048)
                x1, y1 = round((u + us) * 2048), round((v + vs) * 2048)
                alpha = diffuse[y0:y1, x0:x1, 3]
                if should_be_empty:
                    assert np.all(alpha == 0)
                else:
                    assert np.any(alpha == 0) and np.any(alpha >= 8)


def test_protected_v1_cannot_be_selected_as_a_v2_output():
    with pytest.raises(SourceManifestError, match="protected"):
        geralt_v2._safe_output_path(geralt_v2.BASE_V1)
