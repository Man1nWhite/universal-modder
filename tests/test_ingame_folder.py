"""The two root-install ZIPs must be a lossless split of the tracked packs."""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
from build_ingame_folder import ASSETS, FOREARM_PREFIX, FOREARM_TARGET, MODS, OUT_ASSETS, OUT_VO  # noqa: E402
from dist_paths import dist_path  # noqa: E402


def _members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        files = [item for item in archive.infolist() if not item.is_dir()]
        assert len(files) == len({item.filename for item in files}), f"duplicate members in {path}"
        return {item.filename: hashlib.sha256(archive.read(item)).digest() for item in files}


def test_root_install_archives_are_complete_and_below_github_limit():
    expected_assets: dict[str, bytes] = {}
    expected_vo: dict[str, bytes] = {}
    for names, prefix, expected in (
        (ASSETS, "assets/mod_overrides/", expected_assets),
        (MODS, "mods/", expected_vo),
    ):
        for pack in names:
            for name, digest in _members(dist_path(ROOT, f"{pack}.zip")).items():
                if name.startswith(FOREARM_PREFIX):
                    target, destination = FOREARM_TARGET + name[len(FOREARM_PREFIX):], expected_assets
                else:
                    target, destination = prefix + name, expected
                assert target not in destination, f"duplicate destination: {target}"
                destination[target] = digest

    assert _members(OUT_ASSETS) == expected_assets
    assert _members(OUT_VO) == expected_vo
    assert not set(expected_assets).intersection(expected_vo)
    assert all(path.startswith(("assets/mod_overrides/", FOREARM_TARGET)) for path in expected_assets)
    assert all(path.startswith("mods/") for path in expected_vo)
    assert not any(path.startswith("mods/Arivus VO over Old Hoxton/") for path in expected_vo)
    assert OUT_ASSETS.stat().st_size < 100_000_000
    assert OUT_VO.stat().st_size < 100_000_000
