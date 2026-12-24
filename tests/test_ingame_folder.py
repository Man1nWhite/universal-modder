"""The single PAYDAY 2 root-install archive contains every expected pack."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
import sevenzip_pack  # noqa: E402

BUNDLE = ROOT / "dist" / "InGameFolder"
PACK = BUNDLE / "InGameFolder.7z"


def _names(path: Path) -> set[str]:
    with sevenzip_pack.Archive(path) as archive:
        assert archive.testzip() is None
        names = list(archive.namelist())
        assert len(names) == len(set(names)), f"duplicate members in {path.name}"
        return set(names)


def test_bundle_is_under_github_single_file_limit():
    assert PACK.is_file(), f"missing {PACK}"
    assert PACK.stat().st_size < 100_000_000


def test_bundle_has_four_mod_overrides_packs_and_forearm_fix():
    names = _names(PACK)
    for folder in (
        "Arivus over Hoxton v2",
        "Geralt of Rivia over Rust",
        "Miranda Lawson over Hila",
        "OfficeSuite over Bunny",
    ):
        assert any(name.startswith(f"assets/mod_overrides/{folder}/") for name in names)
    assert "mods/OfficeSuite Bunny Forearm Fix/mod.txt" in names
    assert all(name.startswith(("assets/mod_overrides/", "mods/")) for name in names)


def test_bundle_has_all_three_voice_mods_under_mods():
    names = _names(PACK)
    for folder in (
        "Arivus VO over Old Hoxton",
        "Geralt VO over Rust",
        "Miranda Lawson VO over Hila Stream",
    ):
        assert f"mods/{folder}/mod.txt" in names
