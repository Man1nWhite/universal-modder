#!/usr/bin/env python3
"""One-call state of the PAYDAY 2 packs: the environment and every tracked pack.

    make -sC tools/pd2-las status            # one JSON object on stdout
    python3 tools/pd2-las/status.py          # the same; needs no venv
    python3 tools/pd2-las/status.py bunny    # only the packs a make target builds, or the packs named
    python3 tools/pd2-las/status.py --sha256 # sha256 in full (default: the first 12 digits)

Read-only and stdlib-only, so it runs before the venv exists. It prints what
an agent otherwise spends its first calls finding out, and what the documents
used to quote and get wrong:

- ``ready``: are the required inputs, pinned environment, and intact ZIP pairs
  present? ``hint`` suggests what to do if not. Use ``fresh`` to prove a rebuild.
- ``env``:   is there a ``.venv`` with the pinned versions of ``pins.txt``,
  are the source archives there, and how many tracked files are missing from
  the checkout (a restarted sandbox deletes ``dist/`` and ``build/``).
- ``packs``: per pack in ``dist/`` its size, its sha256, the make target that
  rebuilds it, and ``is``:
    ``tracked``  the zip is byte for byte what git tracks (``ok`` where there is no git to ask)
    ``changed``  the pair matches locally but is new or differs from HEAD
    ``broken``   the zip does not equal its ``.sha256``
    ``missing``  the zip or its ``.sha256`` is not there
  Every builder writes the ``.sha256`` itself, so only the
  comparison with the commit says that a rebuild reproduced the tracked bytes.
- ``next``:  the command to run now.

Whether a pack was seen in game is not in a zip: docs/pd2-las/HANDOFF.md.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import packs  # noqa: E402
from pack_checksum import read_checksum, sha256_file, sidecar_path  # noqa: E402

#: archives and inputs the builders read (repo-relative)
INPUTS = (
    "references/characters/Geralt armor set.zip",
    "references/characters/Miranda Lawson Custom Outfit.zip",
    "references/textures/Miranda_Eyes_Diff.zip",
    "references/textures/old_hoxton_head_df.dds",
    "references/templates/npc_criminals_suit_1.7z",
    "references/templates/npc_criminals_ecp_female.7z",
    "references/templates/ccmt_acc_bunny.7z",
    # the head packs' icon header (D91); the owner-edited menu icons the bundle unpacks (D140)
    # and the three edited head packs install byte for byte (D141)
    "references/textures/icon_header_128x128_bgra8.dds",   # the head packs' icon header
    "references/textures/Head_Menu_Icons_Edited.zip",
    "references/templates/Heister - FPS Gloves in TPS 2.zip",
    # Arivus_over_Hoxton_v2: the owner's scene, and the digest the builder actually reads
    "references/templates/Arivus Head BLEND.7z",
    "references/arivus_v2/head_v2.json",
    # Miranda_over_Hila_v2: the owner's Blender scene, and the digest the builder reads
    "references/characters/Miranda.blend",
    "references/miranda_v2/head_v2.json",
    "references/honoka/Honoka_DOAXVV_Secret_Reportout.dae",
    "references/honoka/Tex_07(L_7)3.dds",
    "references/honoka/Tex_23(L_23)2.dds",
    # bunny chain: the 2B template rigs, the Honoka source archive, and the ten
    # garment maps OfficeSuite does not override (D117 restored all of these)
    "references/templates/2b/2b.model",
    "references/templates/2b/fps_2b.model",
    "references/templates/Outfit for Honoka-109-1-1-1628020933.zip",
    "references/honoka/L_3.dds",
    "references/honoka/L_4.dds",
    "references/honoka/L_8.dds",
    "references/honoka/L_14.dds",
    "references/honoka/L_15.dds",
    "references/honoka/L_17.dds",
    "references/honoka/L_18.dds",
    "references/honoka/L_20.dds",
    "references/honoka/L_21.dds",
    "references/honoka/L_24.dds",
    # the stream targets: the clips the two VO routes cut from
    "references/voice/LAWSON VOICE (PAYDAY 2).7z",
    "references/voice/Mira 2026.12.05.7z.001",
    "references/voice/Mira 20261205 2.7z",
    "references/voice/ARIVUS VOICE (PAYDAY 2).zip",
    "references/voice/Arivus 2026.12.12.7z",
    "references/voice/Arivus 2026.12.12 2.7z",
    "references/voice/Geralt-Over-Rust VO v2.zip",
)

#: pack -> make target, from the one table (`packs.py`)
TARGETS = dict(packs.TARGETS)

MAKE = "make -sC tools/pd2-las"
ENV = f"{MAKE} env"
GREEN = f"{MAKE} green"
#: the packages whose versions decide the bytes of the built zips
PINNED = ("pillow", "numpy", "imageio-ffmpeg", "py7zr")
#: tracked directories a restarted sandbox comes back without
WIPED = ("dist",)


def target(name: str) -> str | None:
    return TARGETS.get(name)


def pack_paths(include_head: bool = False) -> dict[str, str]:
    """Discover both halves of each pack, including pairs missing from disk.

    Discovery is the index and the worktree. HEAD is consulted only when `include_head`
    asks for it, because the two callers want different things: the inventory behind the
    tests and `pack_names()` must drop a pack in the same commit that `git rm`s it (a
    staged deletion used to leave every pack-walking test red until it was committed),
    while `collect()` passes `include_head=True` so `make status` still names a pair the
    worktree has lost as `missing` instead of quietly forgetting it — including during a
    staged deletion, until the commit drops it from HEAD too.
    """
    paths = set(git("ls-files", "-z", "--", "dist") or [])
    paths |= {p.relative_to(REPO).as_posix() for p in (REPO / "dist").rglob("*") if p.is_file()}
    if include_head:
        # kept in full on purpose: a pair whose deletion is staged is still named here, so
        # `make status` reports the loss instead of forgetting it (see the two staged-deletion
        # tests). The entries drop out on their own in the commit that removes them.
        paths |= set(git("ls-tree", "-rz", "--name-only", "HEAD", "--", "dist") or [])
    zips = {rel.removesuffix(".sha256") for rel in paths if rel.endswith((".zip", ".zip.sha256"))}
    packs = {Path(rel).stem: rel for rel in sorted(zips)}
    return {name: packs[name] for name in [*TARGETS, *sorted(packs.keys() - TARGETS.keys())] if name in packs}


def pack_names() -> list[str]:
    return list(pack_paths())


def pins() -> dict[str, str]:
    """The pinned versions, from pins.txt - the one place they are written."""
    text = (HERE / "pins.txt").read_text(encoding="utf-8")
    return {name: version for name, version in
            re.findall(r"\b(%s)==([0-9][0-9A-Za-z.]*)" % "|".join(PINNED), text)}


def venv_versions() -> dict[str, str]:
    """Installed versions of the pinned packages, read from the venv's metadata."""
    found: dict[str, str] = {}
    for site in list((REPO / ".venv").glob("lib/python*/site-packages")) + [
            REPO / ".venv" / "Lib" / "site-packages"]:
        for info in site.glob("*.dist-info"):
            # rpartition: a hyphenated distribution name (foo-bar-1.0.dist-info)
            # must split at the last hyphen, not the first.
            name, _, version = info.name[:-len(".dist-info")].rpartition("-")
            name = name.lower().replace("_", "-")   # dist-info spells imageio_ffmpeg
            if name in PINNED:
                found[name] = version
    return found


def git(*args: str, root: Path | None = None) -> list[str] | None:
    """Paths git prints for this checkout, or None where it is not the top of a git work tree.

    Handles detached HEAD, missing git binary, and non-UTF8 paths via surrogateescape.
    Returns None when git is unavailable or the checkout is not a work tree. `root`
    names another checkout; callers that get their REPO monkeypatched to a fixture pass it.
    """
    base = REPO if root is None else Path(root)
    exe = shutil.which("git")
    if not exe:
        return None
    try:
        top = subprocess.run([exe, "-C", str(base), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
        if top.returncode != 0:
            return None
        try:
            resolved = Path(top.stdout.strip()).resolve()
        except (OSError, ValueError):
            return None
        if resolved != base.resolve():
            return None
        out = subprocess.run([exe, "-C", str(base), *args], capture_output=True, check=True, timeout=10).stdout
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    return [raw.decode("utf-8", "surrogateescape") for raw in out.split(b"\0") if raw]


def head_paths(*pathspec: str, root: Path | None = None) -> list[str] | None:
    """`git ls-tree HEAD` for `pathspec`, minus whatever is staged for deletion.

    A staged deletion is the checkout's own statement that a path is on its way out:
    until it is committed, HEAD still lists it, and any inventory built from HEAD would
    owe a file that no longer exists. Filtering on `git diff --cached --diff-filter=D`
    keeps an inventory consistent while a removal is in flight; post-commit the filter
    is empty and this is exactly `ls-tree`. `root` names another checkout; callers that
    get their REPO monkeypatched to a fixture pass it.
    """
    head = git("ls-tree", "-rz", "--name-only", "HEAD", "--", *pathspec, root=root)
    if head is None:
        return None
    staged = git("diff", "--cached", "-z", "--name-only", "--diff-filter=D", "HEAD", "--", *pathspec, root=root)
    if staged:
        gone = set(staged)
        head = [path for path in head if path not in gone]
    return head


def pack_status(name: str, rel: str, committed: set[str] | None,
                differs: set[str], full: bool = False) -> dict:
    path = REPO / rel
    out = {"is": "missing", "make": target(name)}
    if not (path.is_file() and sidecar_path(path).is_file()):
        return out
    digest = sha256_file(path)
    try:
        matches = read_checksum(path, REPO) == digest
    except (OSError, ValueError):
        matches = False
    pair = {rel, rel + ".sha256"}
    if not matches:
        state = "broken"
    elif committed is None:
        state = "ok"
    else:
        state = "tracked" if pair <= committed and not pair & differs else "changed"
    return {"is": state, "bytes": path.stat().st_size, "sha256": digest if full else digest[:12], "make": target(name)}


def collect(only: list[str] | None = None, full: bool = False) -> dict:
    head = git("ls-tree", "-rz", "--name-only", "HEAD", "--", "dist")
    changed = git("diff", "-z", "--name-only", "HEAD", "--", "dist")
    committed = None if head is None or changed is None else set(head)
    differs = set(changed or ())
    packs = {name: pack_status(name, rel, committed, differs, full)
             for name, rel in pack_paths(include_head=True).items()
             if not only or name in only or target(name) in only}
    states = {pack["is"] for pack in packs.values()}

    hint = "git status --short dist" if states & {"missing", "broken"} else None
    status: dict[str, object]
    if only:
        status = {"packs": packs}
    else:
        want, have = pins(), venv_versions()
        venv = any((REPO / ".venv" / sub).is_file() for sub in ("bin/python", "Scripts/python.exe"))
        gone = git("ls-files", "-z", "--deleted", "--", *WIPED, "references")
        env: dict[str, object] = {"venv": venv, "pins_ok": venv and all(have.get(k) == v for k, v in want.items()),
               "inputs": all((REPO / rel).is_file() for rel in INPUTS),
               "tracked_files_missing": len(gone or [])}
        if venv and not env["pins_ok"]:
            env.update(pinned=want, installed=have)
        if not all(env[key] for key in ("pins_ok", "inputs")) or env["tracked_files_missing"]:
            hint = ENV
        status = {"ready": hint is None, "hint": hint, "env": env, "packs": packs}
    if "changed" in states and not hint:
        status["note"] = ("changed: new bytes, not committed. Meant: commit the zip with its .sha256. "
                          "Not meant: git checkout -- dist")
    status["next"] = hint or GREEN
    return status


def render(status: dict) -> str:
    """Valid JSON, one line per section and per pack: short enough to read whole."""
    lines = []
    for key, value in status.items():
        if key == "packs":
            rows = ",\n".join(f"  {json.dumps(name)}: {json.dumps(pack)}"
                              for name, pack in value.items())
            lines.append(f' "packs": {{\n{rows}\n }}')
        else:
            lines.append(f" {json.dumps(key)}: {json.dumps(value)}")
    return "{\n" + ",\n".join(lines) + "\n}"


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    full = "--sha256" in args
    only = [arg for arg in args if arg != "--sha256"]
    known = set(pack_paths(include_head=True)) | set(TARGETS.values())
    if set(only) - known:
        print(f"status.py: not a pack or a make target that builds one: {sorted(set(only) - known)}", file=sys.stderr)
        return 2
    status = collect(only or None, full)
    if only and not status["packs"]:
        print(f"status.py: no distribution ZIPs recorded for {', '.join(only)}", file=sys.stderr)
        return 2
    print(render(status))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
