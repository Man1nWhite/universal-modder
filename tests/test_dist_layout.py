"""The public archive names and character folders are independent of the installable roots."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
from status import pack_names  # noqa: E402
from dist_paths import dist_path  # noqa: E402


def test_character_folders_and_retired_pack_names():
    dist = ROOT / 'dist'
    names = set(pack_names())
    expected_folders = {dist_path(ROOT, f"{name}.7z").parent.name for name in names}
    assert {p.name for p in dist.iterdir() if p.is_dir()} == expected_folders
    assert {path.stem for path in dist.rglob('*.7z')} == names
    # the retired packs have no folder any more: asking dist_path for one is an error
    with pytest.raises(ValueError):
        dist_path(ROOT, 'Christie_LAS.zip')
    # every name that used to live in dist/Miranda_L4D2/ is unknown now that the group is gone
    for gone in ('Miranda_L4D2_over_Joy.zip', 'Miranda_L4D2_Busty_LAS.zip',
                 'Miranda_L4D2_over_Hila.zip', 'Miranda_Custom_over_Hila.zip',
                 'Miranda_Custom_over_Hila_GLB.zip', 'Geralt_over_Rust.zip',
                 'Geralt_over_Rust_v2.a.zip', 'Geralt_over_Rust_v2.b.zip'):
        with pytest.raises(ValueError):
            dist_path(ROOT, gone)
    # the L4D2 outfit is a build intermediate, not a pack: no folder, no name (D104)
    with pytest.raises(ValueError):
        dist_path(ROOT, 'Miranda_L4D2_LAS.zip')
    with pytest.raises(ValueError):
        dist_path(ROOT, 'Miranda_LAS.zip')  # the builder's own name for it, gone too
    assert not list(dist.glob('*.zip')) and not list(dist.glob('*.7z'))


def test_character_archives_live_in_references():
    refs = ROOT / 'references'
    for name in ('characters/Geralt armor set.zip',
                 'characters/Miranda Lawson Custom Outfit.zip',
                 'textures/Miranda_Eyes_Diff.zip',
                 'templates/Arivus Head BLEND.7z', 'templates/npc_criminals_suit_1.7z',
                 'templates/ccmt_acc_bunny.7z'):
        assert (refs / name).is_file()
    # the take archives were unpacked into one folder per character (2026-12-13)
    for name in ('voice/Geralt', 'voice/Miranda', 'voice/Arivus'):
        assert (refs / name).is_dir()
    assert not (ROOT / 'models').exists()
