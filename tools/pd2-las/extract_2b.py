#!/usr/bin/env python3
"""The 2B reference pack (`references/templates/2b.rar`) and the two models cut out of it.

The 2B archive was a working Legendary Armour Skins pack: it defined the pack shape and
supplied the 136-bone Diesel `.model` skeleton every builder in `tools/pd2-las/` skinned
onto. The models (`references/templates/2b/2b.model`, `fps_2b.model`) and the archive
were removed from the tree on 2026-11-29 with the LAS outfit route; git history keeps
them (`tools/pd2-las/README.md` says where). A builder that wants the 2B skeleton is
gone with the route — nothing here restores the models. This module stays because the
suite's skip wording and the remaining error messages come from it:

    references/templates/2b/2b.model        the third-person template (deleted 2026-11-29)
    references/templates/2b/fps_2b.model    the first-person template (deleted 2026-11-29)

Stdlib only, so it also runs before the venv exists.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
#: the archive path; absent since the LAS route was retired. `read_member` is the only reader left,
#: for diagnostics that still name it.
RAR = REPO / "references" / "templates" / "2b.rar"
#: where the tracked template models lived; absent since 2026-11-29
TEMPLATES = REPO / "references" / "templates" / "2b"
#: where a hand unpack of the whole archive goes (gitignored): unit folder, for the
#: diagnostics that want the 2B textures or the `ss.model` sidecar beside the models
OUT = REPO / "build" / "pd2-las" / "2b"
UNIT = Path("2B - LAS") / "assets" / "units" / "2b" / "skins" / "2b"
TEMPLATE_FILES = ("2b.model", "fps_2b.model")
#: the models' sha256, as cut from the archive; a file that does not hash to this is not the archive's model
SHA256 = {
    "2b.model": "f2d09f97b2075a802b6b43f5673a42f398e40abfce8b83e2bdf0cb48fd4cbaba",
    "fps_2b.model": "7de45adb192221a9c1961ebdd9e43fdb05c5fc313010942f1bcc7cf21d7b6313",
}
#: honoured by the diagnostics that want the whole unpacked unit (textures, sidecar)
ENV = "PD2_2B_TEMPLATES"
#: the command that recovered a checkout's missing models; kept for the error text only
RECOVER = "bash tools/pd2-las/recover_env.sh"
#: one wording for "the templates are not there": skip reasons, errors, hints
MISSING = (f"2B template models were removed from {TEMPLATES.relative_to(REPO).as_posix()} on 2026-11-29 "
           f"(git history keeps them; a builder wants --templates DIR instead)")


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


#: the node script that writes one member out of the archive; kept inside the checkout so
#: `require("node-unrar-js")` finds the repo's own `node_modules/` (package.json)
_JS = """\
const { createExtractorFromFile } = require("node-unrar-js");
(async () => {
  // argv[0] is node and argv[1] is this script: the archive is argv[2], the target argv[3],
  // the member's suffix argv[4]
  const ex = await createExtractorFromFile({ filepath: process.argv[2], targetPath: process.argv[3] });
  const wanted = [];
  for (const h of ex.getFileList().fileHeaders) {
    if (h.name.replace(/\\\\/g, "/").endsWith(process.argv[4])) wanted.push(h.name);
  }
  if (!wanted.length) throw new Error(process.argv[4] + " is not in the archive");
  const out = ex.extract({ files: wanted });
  for (const written of out.files) console.log(written.fileHeader.name);   // lazy: this writes it
})().catch((e) => { console.error(String(e)); process.exit(1); });
"""


def read_member(suffix: str) -> bytes:
    """One file out of `references/templates/2b.rar`, by the end of its path.

    The pack's textures, its `ss.model` sidecar and its manifest lived in the archive until
    2026-11-29; a diagnostics run against them needs the archive from git history. RAR5 needs
    an unpacker, so this goes
    through node-unrar-js in the repo's `node_modules/`; the scratch folder is under
    `build/`, inside the checkout, because `require()` resolves from the script's own folder.
    """
    if not RAR.is_file():
        raise FileNotFoundError(f"{shown(RAR)} is not in the tree")
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node is needed to read a member out of the RAR5 archive (node-unrar-js)")
    build = REPO / "build"
    build.mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="2b-member-", dir=build))
    script = scratch / "extract_2b_member.js"
    script.write_text(_JS, encoding="utf-8")
    subprocess.run([node, str(script), str(RAR), str(scratch), suffix], check=True,
                   capture_output=True, cwd=REPO)
    found = sorted(p for p in scratch.rglob("*") if p.is_file() and p != script)
    if not found:
        raise FileNotFoundError(f"{suffix} was not written out of {shown(RAR)}")
    return found[0].read_bytes()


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
