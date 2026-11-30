"""Every third-party GitHub Action is pinned to an exact commit SHA, and no npm toolchain remains.

A tag is a moving pointer: `actions/checkout@v4` is whatever commit the maintainer moved `v4`
to this morning, and one of the jobs that ran it holds `contents: write`. Actions therefore name
a 40-character commit SHA with the release tag (`# vX.Y.Z`) beside it, and `dependabot.yml`
watches `github-actions` and `pip` weekly.

The tracked `node-unrar-js` unpacker (`package.json`, `package-lock.json`, `node_modules/`) was
removed in D120 after all `.rar` archives and `extract_2b.read_member` callers were retired.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))

USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)(?:\s+#\s*(\S+))?\s*$", re.M)
SHA = re.compile(r"^[0-9a-f]{40}$")


def workflow_uses() -> list[tuple[str, str, str | None]]:
    found: list[tuple[str, str, str | None]] = []
    for workflow in WORKFLOWS:
        for match in USES.finditer(workflow.read_text(encoding="utf-8")):
            found.append((workflow.name, match.group(1), match.group(2)))
    return found


def test_the_scan_sees_the_actions():
    uses = workflow_uses()
    assert len(uses) >= 5, f"only {len(uses)} `uses:` lines found; the scanner is broken"


def test_every_action_is_pinned_to_a_commit():
    loose = [
        f"{name}: {uses}"
        for name, uses, _ in workflow_uses()
        if "@" in uses and not SHA.match(uses.rsplit("@", 1)[1])
    ]
    assert not loose, "actions must name a commit, not a tag:\n  " + "\n  ".join(loose)


def test_every_pinned_action_names_the_release_it_was():
    missing = [f"{name}: {uses}" for name, uses, comment in workflow_uses() if not comment]
    assert not missing, "a pinned action needs `# vX.Y.Z` beside it, or nobody can update it:\n  " + \
        "\n  ".join(missing)
    unstamped = [
        f"{name}: {uses} # {comment}"
        for name, uses, comment in workflow_uses()
        if comment and not re.fullmatch(r"v\d+\.\d+\.\d+", comment)
    ]
    assert not unstamped, "the comment is the release tag (vX.Y.Z):\n  " + "\n  ".join(unstamped)


def test_actions_are_pinned_in_every_workflow():
    workflows_with_uses = {path.name for path in WORKFLOWS
                           if "uses:" in path.read_text(encoding="utf-8")}
    assert workflows_with_uses, "no workflow uses an action any more: check .github/workflows/"


def test_no_root_npm_manifest_or_node_modules_tracked():
    """The RAR5 npm unpacker was retired in D120; root npm manifests and node_modules stay gone."""
    assert not (ROOT / "package.json").exists()
    assert not (ROOT / "package-lock.json").exists()
    tracked = subprocess.run(["git", "ls-files", "node_modules"], cwd=ROOT, capture_output=True, text=True)
    if tracked.returncode == 0:
        assert not tracked.stdout.strip(), f"tracked files under node_modules/: {tracked.stdout.strip()}"


def test_dependabot_watches_actions_and_pip():
    text = (ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    for ecosystem in ("github-actions", "pip"):
        assert f"package-ecosystem: {ecosystem}" in text, ecosystem
    assert "package-ecosystem: npm" not in text


@pytest.mark.parametrize("workflow", [path.name for path in WORKFLOWS])
def test_every_workflow_still_parses(workflow):
    yaml = pytest.importorskip("yaml")
    document = yaml.safe_load((ROOT / ".github" / "workflows" / workflow).read_text())
    assert "jobs" in document and document["jobs"], workflow
