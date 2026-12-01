#!/usr/bin/env python3
"""Build Miranda over Hila v3: v2 with the supplied face normal map.

Install the ZIP folder in PAYDAY 2/assets/mod_overrides, replacing v2 rather
than installing both. Rebuild with `make -sC tools/pd2-las miranda_v3`.
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import build_miranda_v2_mod as v2
import determinism
from dist_paths import dist_path

ROOT = Path(__file__).resolve().parent.parent
PACK = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
PREFIX = "Miranda over Hila v3"
FACE_NORMAL = ROOT / "references/textures/HMF_HED_PROMiranda_Face_Norm.png"


def build(out_path: Path = PACK) -> Path:
    return v2.build(out_path, prefix=PREFIX, face_normal=FACE_NORMAL)


def main() -> int:
    determinism.enter(__file__)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="rebuild and compare with the shipped ZIP")
    args = ap.parse_args()
    if not args.check:
        build()
        return 0
    with tempfile.TemporaryDirectory(prefix="miranda_v3_check_") as td:
        rebuilt = build(Path(td) / PACK.name)
        if rebuilt.read_bytes() != PACK.read_bytes():
            print(f"{PACK.name}: rebuilt bytes differ from the tracked ones")
            return 1
    print(f"{PACK.name}: rebuild reproduced the tracked bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
