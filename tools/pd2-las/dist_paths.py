"""Paths of shipped packs; archive filenames are independent of their internal mod folders.

`tools/pd2-las/packs.py` is the table this reads: pack name → `dist/` folder. `dist/` groups a
pack by what it replaces - the Miranda family in `Miranda/` (the DOAXVV `OfficeSuite` body, the
head over Hila and the voice swap), and `Geralt/` and `Arivus/` for those two characters. The
retired packs are not in the table, so asking for one raises instead of quietly naming a
folder that does not exist; `_RENAMED` still maps the builder names older than the packs
(when there are any).
"""
from pathlib import Path

from packs import GROUPS

#: builder names older than the pack names, still honoured by the builders that write them.
#: Empty since the L4D2 outfit became a build intermediate (D104).
_RENAMED: dict[str, str] = {}


def dist_path(root: Path, name: str) -> Path:
    """Locate a pack or sidecar by basename, including legacy builder names."""
    suffix = ".sha256" if name.endswith(".sha256") else ""
    base = name.removesuffix(suffix) if suffix else name
    base = _RENAMED.get(base, base)
    stem = base
    for ext in (".7z", ".zip"):
        if stem.endswith(ext):
            stem = stem[: -len(ext)]
            break
    if stem in GROUPS:
        return root / "dist" / GROUPS[stem] / (base + suffix)
    raise ValueError(f"Unknown distribution pack: {name}")
