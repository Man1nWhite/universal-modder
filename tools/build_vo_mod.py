#!/usr/bin/env python3
"""Build a VO mod pack: one builder, every voice.

A VO mod is a voice over a heister, built on one of two routes: the id-keyed
Wwise `.stream` route (one file per voice-line id, no event table) or the
BeardLib `<Sounds>` route (OGG takes plus event redirects, vanilla elsewhere).
`--mod` picks the voice; the backends build it from its config without
mod-specific branches. A new voice is a new mod module plus a registry entry —
see `tools/vo/mods.py`.

    python tools/build_vo_mod.py --mod hila              # dist/Miranda/Miranda_Lawson_VO_over_Hila_Stream.zip
    python tools/build_vo_mod.py --mod geralt             # dist/Geralt/Geralt_VO_over_Rust.zip
    python tools/build_vo_mod.py --mod hila --out build/hila_stream.zip
    python tools/build_vo_mod.py --mod hila --fit         # re-run Hila's intent fitting
    python tools/build_vo_mod.py --mod hila --pieces      # refresh hila_slot_pieces.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]
import determinism  # noqa: E402  (the pinned numeric code path every builder enters)
from vo import beardlib, mods, stream  # noqa: E402
from vo.config import BeardlibMod, StreamMod  # noqa: E402


def main(argv=None) -> int:
    determinism.enter(__file__)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mod", required=True, choices=sorted(mods.CONFIGS),
                   help="the voice to build")
    p.add_argument("--out", type=Path, default=None,
                   help="output zip path (default: the mod's tracked pack; "
                        "ignored by --fit and --pieces)")
    p.add_argument("--no-normalize", action="store_true",
                   help="skip per-clip level matching (.stream route only)")
    p.add_argument("--include-vorbis-ids", action="store_true",
                   help="write ADPCM even under the ids the vanilla bank streams as Vorbis "
                        "(.stream route only)")
    p.add_argument("--source-dir", type=Path, default=None,
                   help="optional already-extracted source folder; without it the archives "
                        "are unpacked into a temporary directory (.stream route only)")
    p.add_argument("--fit", action="store_true",
                   help="run the mod's intent-fitting step instead of building a pack")
    p.add_argument("--pieces", action="store_true",
                   help="refresh the mod's pieces table instead of building a pack")
    p.add_argument("--pieces-out", type=Path, default=None,
                   help="where --pieces writes (default: the mod's tracked pieces table)")
    args = p.parse_args(argv)
    if args.fit and args.pieces:
        p.error("pass only one of --fit and --pieces")
    cfg = mods.CONFIGS[args.mod]
    out = args.out or cfg.out_zip

    if args.fit:
        fit = getattr(cfg, "fit_fn", None)
        if fit is None:
            raise SystemExit(f"--mod {args.mod} has no intent-fitting step")
        fit()
        return 0
    if args.pieces:
        refresh = getattr(mods.MODULES[args.mod], "refresh_pieces", None)
        if refresh is None:
            raise SystemExit(f"--mod {args.mod} has no pieces table to refresh")
        return refresh(args.pieces_out)

    if isinstance(cfg, StreamMod):
        stream.build(cfg, out=out, normalize=not args.no_normalize,
                     include_vorbis_ids=args.include_vorbis_ids, source_dir=args.source_dir,
                     sync_deal_cols=(args.out is None and not args.include_vorbis_ids))
    elif isinstance(cfg, BeardlibMod):
        for flag in ("no_normalize", "include_vorbis_ids", "source_dir"):
            if getattr(args, flag):
                p.error(f"--{flag.replace('_', '-')} is .stream-route-only "
                        f"(not for --mod {args.mod})")
        beardlib.build(cfg, out=out)
    else:  # pragma: no cover - the registry only holds the two route configs
        raise SystemExit(f"--mod {args.mod} names no known route")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
