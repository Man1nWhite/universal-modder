#!/usr/bin/env python3
"""Build `Miranda_over_Hila_v3.zip`: v2 with the supplied Miranda face normal map.

    make -sC tools/pd2-las miranda_v3       # writes dist/Miranda/Miranda_over_Hila_v3.zip
    .venv/bin/python tools/build_miranda_v3_mod.py --check   # fail if bytes move

The Blender-sculpted mesh, skin-matched diffuse atlas, icon, Hila unit files, and all
non-face normal tiles are shared with the accepted v2 build. Only the face tile of
`_head_nm.texture` is sourced from `references/textures/HMF_HED_PROMiranda_Face_Norm.png`.
The supplied map goes through the same vertical flip, resize, DirectX green inversion,
DXT5nm swizzle, and BC3 encoding as the archive's source normal map.
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import build_miranda_v2_mod as base

PACK = base.PACK_V3


def build(out_path: Path = PACK) -> Path:
    """Write the v3 pack using the shared Blender-mesh / Hila packer."""
    return base.build_v3(out_path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--check",
        action="store_true",
        help="rebuild into a temp dir and compare with the tracked bytes, writing nothing to dist/",
    )
    args = ap.parse_args(argv)
    base.determinism.enter(__file__)
    if not args.check:
        build()
        return 0
    before = PACK.read_bytes()
    with tempfile.TemporaryDirectory(prefix="miranda_v3_check_") as td:
        rebuilt = build(Path(td) / PACK.name)
        after = rebuilt.read_bytes()
    if before != after:
        print(f"{PACK.name}: rebuilt bytes differ from the tracked ones")
        return 1
    print(f"{PACK.name}: rebuild reproduced the tracked bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
