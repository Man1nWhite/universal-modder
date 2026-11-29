#!/usr/bin/env python3
"""List the tracked provenance records and exactly what each imported archive contributes.

    .venv/bin/python tools/list_pack_sources.py
    .venv/bin/python tools/list_pack_sources.py --details

Run ``tools/check_pack_sources.py`` to verify hashes; this command is an inventory view.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

from pack_sources import SourceManifestError, parse_source, source_manifests  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sources", nargs="*", type=Path, help="SOURCE.txt paths")
    ap.add_argument("--details", action="store_true", help="also list extracted and deliberately dropped paths")
    args = ap.parse_args(argv)
    paths = sorted(args.sources) if args.sources else source_manifests(ROOT / "references")
    if not paths:
        print("no SOURCE.txt manifests under references/")
        return 0
    for path in paths:
        if not path.is_absolute():
            path = ROOT / path
        try:
            source = parse_source(path)
        except (OSError, SourceManifestError) as exc:
            print(f"ERROR: {path}: {exc}", file=sys.stderr)
            return 1
        files = sum(row.kind == "FILE" for row in source.manifest)
        dirs = len(source.manifest) - files
        print(f"{source.mod}: {source.fields['URL']}")
        print(f"  archive: {source.fields['ARCHIVE']}  sha256 {source.fields['ARCHIVE_SHA256']}")
        print(f"  extracted: {files} files + {dirs} directory entries; "
              f"{len(source.dropped)} paths recorded in DROPPED")
        print(f"  missing source references: {len(source.missing)}")
        if args.details:
            for item in source.manifest:
                print(f"  {item.disposition:9s} {item.kind:4s} {item.path}  sha256 {item.sha256}")
            for item in source.missing:
                print(f"  MISSING   {item[0]} — {item[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
