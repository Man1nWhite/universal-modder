#!/usr/bin/env python3
"""Build `Miranda_over_Hila_v3.zip`: v2's head and the owner's supplied face normal.

    make -sC tools/pd2-las miranda_v3       # writes dist/Miranda/Miranda_over_Hila_v3.zip
    .venv/bin/python tools/build_miranda_v3_mod.py --check   # ... and fails if bytes move

What v3 is: `Miranda_over_Hila_v2` — the owner's Blender-sculpted head
(`references/miranda_v2/head_v2.json`), the D125 skin-tone match and the
neck/collar hair clearance — with one shipped map replaced. `MIRANDA_CUSTOM`'s
face tile takes `references/textures/HMF_HED_PROMiranda_Face_Norm.png` (PR #113)
in place of the scene's own map of that name, so the face carries the owner's
re-derived relief: clean eyelids, nostrils and lips, no stray relief bumps under
the left eye or beside the nose, and X/Y gradients recoordinated around the mouth.

Why a third name and not a v2 rebuild: v2 was accepted in game (D126) and its
bytes are the record of what was seen. `build_miranda_v2_mod.SCENE_PLAN` pins v2
to the scene's own normal maps, so v2's zip stays what it was; v3 reuses v2's
builder with `HeadPlan.normal_overrides` naming the supplied map, so geometry,
skin weights, materials, icon and cutout alpha are the shared v2 code path, not
a copy of it.
"""
from __future__ import annotations

import argparse
import dataclasses
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

import build_miranda_v2_mod as bmv2  # noqa: E402
import determinism  # noqa: E402
from dist_paths import dist_path  # noqa: E402

PACK = dist_path(ROOT, "Miranda_over_Hila_v3.zip")
PREFIX = "Miranda over Hila v3"
#: The one map v3 changes against v2 (PR #113, uploaded 2026-12-01).
FACE_NORMAL = "references/textures/HMF_HED_PROMiranda_Face_Norm.png"
#: v2's accepted plan, with the face tile's normal map swapped for the supplied one.
PLAN = dataclasses.replace(
    bmv2.SCENE_PLAN,
    normal_overrides={**bmv2.SCENE_PLAN.normal_overrides, "face": (FACE_NORMAL, None)},
)


def build(out_path: Path = PACK) -> Path:
    determinism.enter(__file__)
    original_prefix = bmv2.PREFIX
    bmv2.PREFIX = PREFIX
    try:
        return bmv2.build(out_path, plan=PLAN)
    finally:
        bmv2.PREFIX = original_prefix


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--check",
        action="store_true",
        help="rebuild into a temp dir and compare with the tracked bytes, writing nothing to dist/",
    )
    args = ap.parse_args(argv)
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
