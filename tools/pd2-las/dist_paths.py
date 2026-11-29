"""Paths of shipped packs; ZIP filenames are independent of their internal mod folders.

`tools/pd2-las/packs.py` is the table this reads: pack name → `dist/` folder. `dist/` groups a
pack by what it replaces - the Miranda family in `Miranda/` (the DOAXVV `OfficeSuite` body, the
head over Hila and the voice swap), and `Geralt/` and `Arivus/` for those two characters. The two
LAS outfits this used to hold are retired (D103, D104); their builds are intermediates under
`build/`, not packs, so no name here routes to them.
A retired pack is not in the table, so asking for one raises instead of quietly naming a
folder that does not exist; `_RENAMED` still maps the builder names older than the packs
(when there are any).
"""
from pathlib import Path

from packs import GROUPS

#: builder names older than the pack names, still honoured by the builders that write them.
#: Empty since the L4D2 outfit became a build intermediate (D104).
_RENAMED: dict[str, str] = {}

#: longest prefix first
_GROUPS = (
    ("Miranda_L4D2_over_Hila", "Miranda"),
    ("Miranda_Lawson_VO", "Miranda"),
    ("OfficeSuite", "Miranda"),
    ("Miranda_Custom", "Miranda"),
    ("Geralt_Armor", "Geralt"),
    ("Geralt_", "Geralt"),
    ("Arivus_", "Arivus"),
)


def dist_path(root: Path, name: str) -> Path:
    """Locate a pack or sidecar by basename, including legacy builder names."""
    suffix = ".sha256" if name.endswith(".sha256") else ""
    base = name.removesuffix(suffix) if suffix else name
    base = _RENAMED.get(base, base)
    if base in GROUPS:
        return root / "dist" / GROUPS[base] / (base + suffix)
    for prefix, group in _GROUPS:
        if base.startswith(prefix):
            return root / "dist" / group / (base + suffix)
    raise ValueError(f"Unknown distribution pack: {name}")
