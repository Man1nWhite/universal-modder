"""The PAYDAY 2 root-install archive contains all expected packs."""
from __future__ import annotations

from pathlib import Path

import packio

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist" / "InGameFolder"
PACK = BUNDLE / "InGameFolder.7z"


def _names(path: Path) -> set[str]:
    assert path.is_file(), f"{path} is missing"
    # a full read: py7zr raises on a corrupt member the way testzip() did
    members = packio.read_archive(path)
    assert len(set(members)) == len(members), f"duplicate members in {path.name}"
    return set(members)


def test_the_bundle_is_under_github_single_file_limit():
    github_file_limit = 100_000_000
    assert PACK.stat().st_size < github_file_limit


def test_the_bundle_holds_four_mod_overrides_packs_and_the_forearm_fix():
    names = _names(PACK)
    for folder in (
        "Arivus over Hoxton v2",
        "Geralt Armor over Rust",
        "Miranda over Hila v3",
        "OfficeSuite over Bunny",
    ):
        assert any(name.startswith(f"assets/mod_overrides/{folder}/") for name in names)
    assert "mods/OfficeSuite Bunny Forearm Fix/mod.txt" in names


def test_the_bundle_holds_all_three_vo_mods_under_mods():
    names = _names(PACK)
    for folder in (
        "Arivus VO over Old Hoxton",
        "Geralt VO over Rust",
        "Miranda Lawson VO over Hila Stream",
    ):
        assert f"mods/{folder}/mod.txt" in names
    # everything outside assets/ is a mod: the forearm fix plus the three VO packs
    assert all(name.startswith(("assets/mod_overrides/", "mods/")) for name in names)
