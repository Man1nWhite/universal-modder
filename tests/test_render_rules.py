"""Unified rules for tracked renders under `docs/renders/<project>/<ext>/...`.

Enforces `docs/renders/README.md`:
- `docs/renders/` is the single tracked home for renders and in-game captures;
- legacy tracked render directories (`docs/previews/`, `docs/pd2-las/renders/`) stay gone;
- no tracked image lives elsewhere under `docs/` (other than `docs/media/` branding assets);
- every tracked file under `docs/renders/` (except `docs/renders/README.md`) sits inside
  `<project>/<ext>/...`, with lowercase naming, batch `README.md`, and `manifest.json` for `in-game/`.
"""

from __future__ import annotations

import ast
import importlib
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RENDERS = REPO / "docs" / "renders"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga", ".tif", ".tiff"}
RENDER_OUTPUT_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
ALLOWED_SOURCE_EXTS = {
    "model", "mdl", "smd", "obj", "tmc", "dae", "glb", "gltf", "fbx", "nif",
    "texture", "dds", "vtf", "tga", "in-game",
    # tool-written ad-hoc renders; the only folder allowed to hold a tool's scratch output inside the
    # render tree, because there is no scratch destination any more (D110)
    "diagnostics",
}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^20\d{2}-\d{2}-\d{2}$")


def _tracked_under(rel_root: str) -> list[Path]:
    git = shutil.which("git")
    root = REPO / rel_root
    if git and (REPO / ".git").exists():
        out = subprocess.run(
            [git, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", rel_root],
            cwd=REPO, capture_output=True, check=True,
        ).stdout.decode().split("\0")
        return [REPO / p for p in out if p and (REPO / p).is_file()]
    if not root.exists():
        return []
    return sorted(p for p in root.rglob("*") if p.is_file())


def validate_render_tree(renders_root: Path, files: list[Path] | None = None) -> list[str]:
    """Return a list of rule violations for files inside `renders_root`."""
    errors: list[str] = []
    if not (renders_root / "README.md").is_file():
        errors.append("missing docs/renders/README.md")
    if files is None:
        files = sorted(p for p in renders_root.rglob("*") if p.is_file())

    image_dirs: dict[Path, list[Path]] = {}
    for path in files:
        rel = path.relative_to(renders_root)
        parts = rel.parts
        if rel.as_posix() == "README.md":
            continue
        if len(parts) < 3:
            errors.append(f"{rel.as_posix()}: must live under <project>/<ext>/... (at least 3 path parts)")
            continue
        project, ext = parts[0], parts[1]
        if DATE_RE.match(project) or not SLUG_RE.match(project):
            errors.append(f"{rel.as_posix()}: invalid <project> folder {project!r} (lowercase slug, no date)")
        if ext not in ALLOWED_SOURCE_EXTS:
            errors.append(
                f"{rel.as_posix()}: invalid <ext> folder {ext!r} "
                f"(expected one of {sorted(ALLOWED_SOURCE_EXTS)})"
            )
        if path.suffix.lower() in IMAGE_EXTS:
            if path.suffix.lower() not in RENDER_OUTPUT_EXTS:
                errors.append(f"{rel.as_posix()}: unsupported render output extension {path.suffix!r}")
            if path.name != path.name.lower():
                errors.append(f"{rel.as_posix()}: render filename must be lowercase")
            image_dirs.setdefault(path.parent, []).append(path)

    for folder in sorted(image_dirs):
        rel_dir = folder.relative_to(renders_root)
        if not (folder / "README.md").is_file():
            errors.append(f"{rel_dir.as_posix()}/: missing batch README.md")
        if rel_dir.parts[1] == "in-game" and not (folder / "manifest.json").is_file():
            errors.append(f"{rel_dir.as_posix()}/: in-game capture batch missing manifest.json")
    return errors


def test_unified_render_rules_and_layout():
    assert (RENDERS / "README.md").is_file()
    readme_text = (RENDERS / "README.md").read_text(encoding="utf-8")
    for token in ("<project>", "<ext>", "in-game/", "README.md", "manifest.json"):
        assert token in readme_text, f"docs/renders/README.md missing {token!r}"

    for retired in ("docs/previews", "docs/pd2-las/renders", "docs/audits/2026-11-09-neck-arm"):
        assert not (REPO / retired).exists(), f"retired render folder still exists: {retired}"

    stray_docs_images = [
        p.relative_to(REPO).as_posix()
        for p in _tracked_under("docs")
        if p.suffix.lower() in IMAGE_EXTS
        and p.relative_to(REPO).parts[:2] not in {("docs", "renders"), ("docs", "media")}
    ]
    assert not stray_docs_images, f"tracked images under docs/ outside docs/renders/ and docs/media/: {stray_docs_images}"

    violations = validate_render_tree(RENDERS, _tracked_under("docs/renders"))
    assert not violations, "docs/renders/ layout violations:\n  " + "\n  ".join(violations)


RENDER_TOOLS = (
    "tools/render_mod_previews.py",
    "tools/xps_head_preview.py",
    "tools/pd2-las/render_honoka.py",
    "tools/pd2-las/uv_check.py",
    "tools/pd2-las/render_mesh_skeleton.py",
    "tools/pd2-las/elbow_before_after.py",
)

RETIRED_DESTINATIONS = (
    "build/previews", "build/pd2-las/renders", "build/pd2-las/previews", "build/honoka-renders",
    "docs/previews", "docs/pd2-las/renders",
)


def test_every_render_tool_writes_into_docs_renders() -> None:
    """A render destination under `build/` is a render nobody can see (D110).

    `build/` is untracked and does not survive a workspace restore, so a sheet written there is
    invisible in the diff and gone after a restore. Every render tool therefore writes into
    `docs/renders/`, and the retired destinations stay retired.
    """
    for rel in RENDER_TOOLS:
        source = (REPO / rel).read_text(encoding="utf-8")
        for retired in RETIRED_DESTINATIONS:
            assert retired not in source, f"{rel} still names the retired destination {retired}"
        assert "docs" in source, f"{rel} does not write into docs/renders"
        assert 'default=REPO / "build"' not in source, rel
        assert 'default=HERE.parents[1] / "build"' not in source, rel


def test_the_sheet_renderers_default_to_the_tracked_tree() -> None:
    previews = (REPO / "tools" / "render_mod_previews.py").read_text(encoding="utf-8")
    assert 'out_dir = args.out or ROOT / "docs" / "renders"' in previews
    # `build/` may still be *read* — the retired LAS outfits are build intermediates now (D103,
    # D104), and the renderer builds them on demand from `build/*/dist/`. What a renderer may not
    # do is write a render there, so every `build` path it names must be a pack tree, not a sheet.
    build_paths = [line.strip() for line in previews.splitlines() if 'ROOT / "build"' in line]
    assert build_paths, "expected the retired packs to be built on demand"
    for line in build_paths:
        assert any(tree in line for tree in ('"dist"', "build_models", "build_honoko2")), line
    assert "--unified" in previews  # kept, as a no-op, for old invocations

    honoka = (REPO / "tools" / "pd2-las" / "render_honoka.py").read_text(encoding="utf-8")
    assert 'root = args.out or REPO / "docs" / "renders" / "honoka"' in honoka
    assert 'REPO / "build"' not in honoka


def test_the_policy_is_written_down_and_has_a_home_for_tool_output() -> None:
    """D110: the README says `build/` is not a render destination, and diagnostics has a home."""
    readme = (RENDERS / "README.md").read_text(encoding="utf-8")
    assert "`build/` is not a render destination" in readme
    assert "diagnostics/" in readme
    assert (RENDERS / "pd2-las" / "diagnostics" / "README.md").is_file(), (
        "tool output needs a batch README to be rule-compliant"
    )


def test_no_tracked_document_sends_renders_to_build() -> None:
    """The instruction is gone from the docs too, not only from the code.

    `DECISIONS.md` is exempt: it is the record that *names* the retired destinations to explain why
    they are retired, and a record that cannot quote history is not a record.
    """
    record = REPO / "docs" / "pd2-las" / "DECISIONS.md"
    offenders = []
    for path in sorted((REPO / "docs").rglob("*.md")) + [REPO / "tools" / "README.md"]:
        if path == record:
            continue
        text = path.read_text(encoding="utf-8")
        for retired in RETIRED_DESTINATIONS[:3]:
            if retired + "/" in text:
                offenders.append(f"{path.relative_to(REPO).as_posix()}: {retired}/")
    assert not offenders, offenders


def test_validate_render_tree_catches_invalid_and_accepts_valid(tmp_path):
    root = tmp_path / "renders"
    root.mkdir()
    (root / "README.md").write_text("# Renders\n", encoding="utf-8")

    # valid offline model batch + valid in-game batch
    model_dir = root / "christie" / "model" / "base"
    model_dir.mkdir(parents=True)
    (model_dir / "README.md").write_text("# Christie\n", encoding="utf-8")
    (model_dir / "christie_body_front.png").write_bytes(b"png")

    ingame_dir = root / "honoka" / "in-game" / "2026-11-15"
    ingame_dir.mkdir(parents=True)
    (ingame_dir / "README.md").write_text("# Honoka\n", encoding="utf-8")
    (ingame_dir / "manifest.json").write_text("{}\n", encoding="utf-8")
    (ingame_dir / "honoka_menu_front.png").write_bytes(b"png")

    assert validate_render_tree(root) == []

    # invalid cases: loose file, missing ext, combined ext, date as project, uppercase file, missing manifest
    (root / "loose.png").write_bytes(b"x")
    (root / "christie" / "missing_ext.png").write_bytes(b"x")
    bad_ext = root / "christie" / "mdl-vvd-vtx"
    bad_ext.mkdir(parents=True)
    (bad_ext / "README.md").write_text("# bad\n", encoding="utf-8")
    (bad_ext / "Christie_Front.png").write_bytes(b"x")
    bad_proj = root / "2026-11-15" / "model"
    bad_proj.mkdir(parents=True)
    (bad_proj / "a_front.png").write_bytes(b"x")
    bad_ingame = root / "christie" / "in-game" / "menu"
    bad_ingame.mkdir(parents=True)
    (bad_ingame / "README.md").write_text("# missing manifest\n", encoding="utf-8")
    (bad_ingame / "shot_front.png").write_bytes(b"x")

    errors = "\n".join(validate_render_tree(root))
    assert "loose.png" in errors
    assert "missing_ext.png" in errors
    assert "mdl-vvd-vtx" in errors
    assert "Christie_Front.png" in errors
    assert "2026-11-15" in errors
    assert "manifest.json" in errors
    assert "missing batch README.md" in errors


def test_new_ingame_capture_manifests_match_images():
    """Every in-game capture batch's manifest.json matches the archived PNGs' dimensions, sizes, and SHA-256."""
    import hashlib
    import json
    from PIL import Image

    manifests = sorted(RENDERS.rglob("manifest.json"))
    assert len(manifests) >= 3, manifests
    for manifest_path in manifests:
        directory = manifest_path.parent
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest.get("screenshots") or manifest.get("captures") or manifest.get("files")
        assert entries, f"{manifest_path}: no capture entries"
        for shot in entries:
            fname = shot.get("file") or shot.get("archived") or shot.get("name")
            data = (directory / fname).read_bytes()
            assert len(data) == shot["bytes"], fname
            assert hashlib.sha256(data).hexdigest() == shot["sha256"], fname
            with Image.open(directory / fname) as image:
                if "width" in shot and "height" in shot:
                    assert image.size == (shot["width"], shot["height"]), fname


def _import(name: str):
    """Import a render tool by name, with `tools/` and `tools/pd2-las/` on the path."""
    import sys

    for entry in (str(REPO / "tools" / "pd2-las"), str(REPO / "tools")):
        if entry not in sys.path:
            sys.path.insert(0, entry)
    return importlib.import_module(name)


def _unmapped_model_renders(paths: list[Path], root: Path, mapped: set[str]) -> set[str]:
    renders = set()
    for path in paths:
        rel = path.relative_to(root)
        if len(rel.parts) >= 3 and rel.parts[1] == "model" and rel.suffix.lower() in RENDER_OUTPUT_EXTS:
            renders.add(rel.as_posix())
    return renders - mapped


#: renders of the packs retired on 2026-11-26 (Christie, Busty, the four overwritten
#: heisters) plus the 6x2 overview they were on: kept as provenance, not regenerated
ARCHIVED_RENDERS = (
    "christie/",
    "miranda/model/busty/",
    "miranda/model/over-joy/",
    "miranda/model/over-clover/",
    "miranda/model/over-bonnie/",
    "miranda/model/over-sydney/",
    "overview/model/all_miranda_mods_sheet.png",
)


def test_every_tracked_model_render_sheet_belongs_to_render_mod_previews():
    """Check exact unified paths relative to docs/renders, not absolute paths.

    A sheet the tool no longer renders may stay in `docs/renders/` only if it is one of the
    archived ones: a render of a pack that still ships and is not in UNIFIED_PATHS means
    somebody added a pack without teaching the tool to render it.
    """
    script = REPO / "tools" / "render_mod_previews.py"
    assignments = ast.parse(script.read_text(encoding="utf-8")).body
    mapping = next(ast.literal_eval(node.value) for node in assignments if isinstance(node, ast.Assign)
                   and any(isinstance(name, ast.Name) and name.id == "UNIFIED_PATHS" for name in node.targets))
    assert not (REPO / "tools" / "render_clover_honoko.py").exists()
    paths = _tracked_under("docs/renders")
    assert any(path.relative_to(RENDERS).parts[1:2] == ("model",) for path in paths)
    # the XPS head fit renders are written by their own tool, which declares its map (D113)
    mapped = set(mapping.values()) | _import("xps_head_preview").render_paths()
    unmapped = {path for path in _unmapped_model_renders(paths, RENDERS, mapped)
                if not path.startswith(ARCHIVED_RENDERS)}
    assert not unmapped, sorted(unmapped)


def test_hila_mask_attachment_pivot_is_the_head_bone():
    """The mask-pivot sheet's two points come from the shipped model, not literals."""
    import sys
    import zipfile

    import numpy as np

    sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools" / "pd2-las")]
    import diesel_model as dm
    import render_mod_previews as previews
    from dist_paths import dist_path

    with zipfile.ZipFile(dist_path(REPO, "Miranda_L4D2_over_Hila.zip")) as zf:
        prefix = zf.namelist()[0].split("/")[0]
        mf = dm.ModelFile.read(zf.read(f"{prefix}/{previews.HILA_MASK_UNIT}npc_criminal_ecp_female.model"))

    pivot = previews._bone_world(mf, "Head")
    face = previews._frontmost_face_point(mf)
    assert np.round(pivot, 2).tolist() == [-0.0, 5.33, 166.76]
    # D105 lifted the head group 1.25 cm on the neck: the bone pivot stays put (the
    # accessory rides it) while the nose tip moves up with the head.
    assert np.round(face, 2).tolist() == [-0.01, 19.39, 171.03]
    assert round(float(np.linalg.norm(face - pivot)), 2) == 14.69
    assert (RENDERS / "miranda/model/over-hila/miranda_l4d2_over_hila_mask_attachment.png").is_file()


def test_hila_glasses_sheet_source_is_the_tracked_archive():
    """The glasses sheet must come from the tracked `.7z`, not from a loose copy."""
    import sys

    import py7zr

    sys.path[:0] = [str(REPO / "tools"), str(REPO / "tools" / "pd2-las")]
    import render_mod_previews as previews

    archive = REPO / previews.GLASSES_ARCHIVE
    assert archive.is_file()
    with py7zr.SevenZipFile(archive) as bundle:
        assert f"Glasses/{previews.GLASSES_EYEWEAR}.model" in set(bundle.getnames())
    assert (RENDERS / "miranda/model/over-hila/miranda_l4d2_over_hila_glasses.png").is_file()

    # the seat is derived from the eyes, so keep it: the rim plane must sit just in front of them
    import build_joy_head_mods as heads

    # D105: the illustration's eye points follow the head raise, or the frame sits low again.
    assert previews.GLASSES_EYES_LIFT == heads.L4D2_HEAD_RAISE_CM
    eye_y = previews.GLASSES_EYES[0][1]
    rim_plane = previews.GLASSES_OFFSET[1] + previews.GLASSES_RIM_Z * previews.GLASSES_SCALE
    assert 0.2 <= rim_plane - eye_y <= 0.8, rim_plane - eye_y
    assert abs(previews.GLASSES_OFFSET[2] - previews.GLASSES_EYES[0][2]) < 1.0


def test_orphan_model_render_is_detected_from_an_absolute_path(tmp_path):
    paths = [tmp_path / "demo/model/orphan.png", tmp_path / "demo/in-game/capture.png"]
    assert _unmapped_model_renders(paths, tmp_path, {"demo/model/other.png"}) == {"demo/model/orphan.png"}
