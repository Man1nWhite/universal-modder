#!/usr/bin/env python3
"""Audit the provenance manifests for every imported pack source.

    .venv/bin/python tools/check_pack_sources.py
    .venv/bin/python tools/check_pack_sources.py references/geralt-v2/No_Beard_Version/SOURCE.txt
    .venv/bin/python tools/check_pack_sources.py --update-sources --force

The read-only audit hashes the source archive and every extracted ZIP/BSA path. Rehashing
is an explicit edit and therefore refuses to run without ``--force``. One PASS line covers
all manifests; any malformed, truncated, incomplete, or stale table exits nonzero.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))

from pack_sources import (  # noqa: E402
    SourceManifestError,
    parse_source,
    source_manifests,
    update_source,
    verify_source,
)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sources", nargs="*", type=Path,
                    help="SOURCE.txt paths (default: every one under references/)")
    ap.add_argument("--update-sources", action="store_true",
                    help="re-hash the named source archives and rewrite their MANIFEST/DROPPED tables")
    ap.add_argument("--force", action="store_true",
                    help="required when --update-sources changes tracked source manifests")
    args = ap.parse_args(argv)
    if args.update_sources and not args.force:
        print("ERROR: --update-sources edits tracked SOURCE.txt files; rerun with --force", file=sys.stderr)
        return 2

    paths = sorted(args.sources) if args.sources else source_manifests(ROOT / "references")
    if not paths:
        print("ERROR: no SOURCE.txt manifests found under references/", file=sys.stderr)
        return 1

    errors = []
    total_files = total_dirs = total_entries = 0
    for path in paths:
        if not path.is_absolute():
            path = ROOT / path
        try:
            source = update_source(path) if args.update_sources else parse_source(path)
            files, dirs = verify_source(source)
        except (OSError, SourceManifestError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        total_files += files
        total_dirs += dirs
        total_entries += len(source.dropped)

    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: pack-source audit — {len(paths)} manifest(s), {total_files} files, "
          f"{total_dirs} directory entries, {total_entries} DROPPED rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
