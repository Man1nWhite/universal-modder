#!/usr/bin/env python3
"""The 2B reference models (`references/templates/2b/2b.model`, `fps_2b.model`) — the
136-bone Diesel `.model` skeleton the builders skin onto.

The archive they were cut from (`references/templates/2b.rar`, the `2B - LAS` pack) is
gone for good: it was the LAS route's registration and it was retired with it (D115). The
two template models are tracked directly since 2026-11-29 (D117) because the kept
`OfficeSuite_over_Bunny` chain rebuilds onto them:

    references/templates/2b/2b.model        the third-person template
    references/templates/2b/fps_2b.model    the first-person template

Stdlib only, so it also runs before the venv exists.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
#: the retired archive path; absent since D115 (kept as a path constant for presence checks)
RAR = REPO / "references" / "templates" / "2b.rar"
#: the two tracked template models (D117)
TEMPLATES = REPO / "references" / "templates" / "2b"
TEMPLATE_FILES = ("2b.model", "fps_2b.model")
#: the models' sha256, as cut from the archive; a file that does not hash to this is not the archive's model
SHA256 = {
    "2b.model": "f2d09f97b2075a802b6b43f5673a42f398e40abfce8b83e2bdf0cb48fd4cbaba",
    "fps_2b.model": "7de45adb192221a9c1961ebdd9e43fdb05c5fc313010942f1bcc7cf21d7b6313",
}
#: one wording for "the templates are not there": skip reasons, errors, hints
MISSING = (f"2B template models are not in {TEMPLATES.relative_to(REPO).as_posix()} "
           f"(tracked since D117; a checkout without them wants git history, or --templates DIR)")


def present(directory: Path | None = None) -> bool:
    """True when ``directory`` (default: TEMPLATES) holds both template models."""
    directory = TEMPLATES if directory is None else Path(directory)
    return all((directory / name).is_file() for name in TEMPLATE_FILES)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ready(directory: Path | None = None) -> bool:
    """The tracked models are there and are the archive's models, byte for byte."""
    directory = TEMPLATES if directory is None else Path(directory)
    if not present(directory):
        return False
    if Path(directory).resolve() != TEMPLATES.resolve():
        return True                     # an explicit override is the caller's business
    return all(sha256_file(directory / name) == SHA256[name] for name in TEMPLATE_FILES)


def shown(path: Path) -> str:
    """``path`` relative to the repo when it is inside it, for messages."""
    try:
        return path.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def describe(directory: Path | None = None) -> str:
    """The state of the tracked templates in one line, for `status` and error messages."""
    directory = TEMPLATES if directory is None else Path(directory)
    missing = [name for name in TEMPLATE_FILES if not (directory / name).is_file()]
    if missing:
        return f"missing: {', '.join(missing)}"
    stale = [name for name in TEMPLATE_FILES if sha256_file(directory / name) != SHA256[name]]
    if stale:
        return f"not the archive's bytes: {', '.join(stale)} (restore them from git)"
    return "ok"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="exit 1 when a tracked model is missing or is not the archive's bytes")
    args = parser.parse_args(argv)
    state = describe()
    if args.check and state != "ok":
        print(f"2B templates: {state}", file=sys.stderr)
        return 1
    print(f"2B templates ({shown(TEMPLATES)}): {state}")
    if not RAR.is_file():
        print(f"note: {shown(RAR)} is not in the tree; it is the pack shape's reference, not a build input",
              file=sys.stderr)
    return 0 if ready() else 1


if __name__ == "__main__":
    raise SystemExit(main())
