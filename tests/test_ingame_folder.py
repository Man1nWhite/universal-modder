"""The split PAYDAY 2 root-install archives contain all expected packs."""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist" / "InGameFolder"
ASSETS = BUNDLE / "InGameFolder_Assets.zip"
VO = BUNDLE / "InGameFolder_VO.zip"


def _names(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        names = set(archive.namelist())
        assert len(names) == len(archive.namelist()), f"duplicate members in {path.name}"
        return names


def test_split_bundles_are_under_github_single_file_limit():
    github_file_limit = 100_000_000
    assert ASSETS.stat().st_size < github_file_limit
    assert VO.stat().st_size < github_file_limit


def test_assets_bundle_has_four_mod_overrides_packs_and_forearm_fix():
    names = _names(ASSETS)
    for folder in (
        "Arivus over Hoxton v2",
        "Geralt Armor over Rust",
        "Miranda over Hila v3",
        "OfficeSuite over Bunny",
    ):
        assert any(name.startswith(f"assets/mod_overrides/{folder}/") for name in names)
    assert "mods/OfficeSuite Bunny Forearm Fix/mod.txt" in names
    assert all(name.startswith(("assets/mod_overrides/", "mods/")) for name in names)


def test_voice_bundle_has_all_three_mods_under_mods():
    names = _names(VO)
    for folder in (
        "Arivus VO over Old Hoxton",
        "Geralt VO over Rust",
        "Miranda Lawson VO over Hila Stream",
    ):
        assert f"mods/{folder}/mod.txt" in names
    assert all(name.startswith("mods/") for name in names)
