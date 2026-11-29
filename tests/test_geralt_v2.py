"""The Geralt v2 hairstyle pack builder: what is still checkable without its inputs.

The v2 packs and their sources (`references/geralt-v2/`, the No Beard NIF and its provenance
manifest, and the protected v1 `dist/Geralt/Geralt_over_Rust.zip`) were removed on 2026-11-29.
The builder (`tools/pd2-las/build_geralt_v2_mod.py`) is kept for the record but cannot run: its
inputs are gone. These two tests are the ones that need no inputs, so they still hold.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "tools" / "pd2-las"),
    str(ROOT / "tools"),
]

import build_geralt_v2_mod as geralt_v2  # noqa: E402
from pack_sources import SourceManifestError  # noqa: E402


def test_variant_names_and_hair_mapping_are_explicit():
    assert geralt_v2.VARIANTS["a"]["label"] == "v2.a"
    assert geralt_v2.VARIANTS["a"]["hair_shape"] == "Long Pony Tail"
    assert geralt_v2.VARIANTS["a"]["omitted_hair_shape"] == "Short Pony Tail"
    assert geralt_v2.VARIANTS["b"]["label"] == "v2.b"
    assert geralt_v2.VARIANTS["b"]["hair_shape"] == "Short Pony Tail"
    assert geralt_v2.VARIANTS["b"]["omitted_hair_shape"] == "Long Pony Tail"


def test_protected_v1_cannot_be_selected_as_a_v2_output():
    with pytest.raises(SourceManifestError, match="protected"):
        geralt_v2._safe_output_path(geralt_v2.BASE_V1)
