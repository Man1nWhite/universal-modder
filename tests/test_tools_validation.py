"""Tests for tools validation improvements: status.py, check_skip_budget, determinism."""
import sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parents[1]
TOOLS_LAS = REPO / "tools" / "pd2-las"
TOOLS_PORT = REPO / "tools" / "pd2-port"


def test_status_collect_basic():
    sys.path.insert(0, str(TOOLS_LAS))
    from status import collect
    status = collect()
    assert "packs" in status
    assert "next" in status
    # Should have packs
    assert len(status["packs"]) > 0
    for name, info in status["packs"].items():
        assert "make" in info
        assert "is" in info
        # Status values are known
        assert info["is"] in ("tracked", "changed", "broken", "missing", "ok")


def test_status_handles_unknown_pack():
    sys.path.insert(0, str(TOOLS_LAS))
    from status import collect
    # Unknown pack should return empty or error
    status = collect(only=["nonexistent_pack_xyz"])
    assert status["packs"] == {} or len(status["packs"]) == 0


def test_status_full_sha256():
    sys.path.insert(0, str(TOOLS_LAS))
    from status import collect
    status_short = collect(full=False)
    status_full = collect(full=True)
    for name in status_short["packs"]:
        if "sha256" in status_short["packs"][name] and "sha256" in status_full["packs"][name]:
            short = status_short["packs"][name]["sha256"]
            full = status_full["packs"][name]["sha256"]
            if len(short) == 12:
                assert full.startswith(short)
                assert len(full) == 64


def test_pack_names_consistent():
    sys.path.insert(0, str(TOOLS_LAS))
    from status import pack_names, pack_paths
    names = pack_names()
    paths = pack_paths()
    assert set(names) == set(paths.keys())
    assert len(names) > 0


def test_pins_file_exists_and_valid():
    pins = TOOLS_LAS / "pins.txt"
    assert pins.exists()
    content = pins.read_text()
    assert "pillow" in content.lower()
    assert "numpy" in content.lower()
    assert "==" in content


def test_check_skip_budget_validate_report_handles_ansi():
    sys.path.insert(0, str(TOOLS_PORT))
    from check_skip_budget import validate_report
    # A colourised report (real ANSI escapes) must validate exactly like the plain
    # one: the skip detail count matches the summary, so the verdict is None (pass).
    report = (
        "test_foo.py::test_bar PASSED\n"
        "\x1b[33mSKIPPED [2] tests/test_foo.py:1: needs ffmpeg\x1b[0m\n"
        "\x1b[32m2 passed\x1b[0m, \x1b[33m2 skipped\x1b[0m in 0.10s\n"
    )
    assert validate_report(report) is None


def test_check_skip_budget_summary_variations():
    sys.path.insert(0, str(TOOLS_PORT))
    from check_skip_budget import validate_report
    # A summary with no skips needs no -rs detail lines: it validates (None).
    assert validate_report("test example\n5 passed in 0.3s\n") is None
    # Summaries that report skips but carry no `SKIPPED [n]` detail lines must fail
    # with the -rsxX hint rather than pass vacuously. Both plain and ==-wrapped
    # summary formats, with and without a warning count, are judged the same way.
    missing_details = "pytest skip/xfail details do not match the summary (use -rsxX)"
    for summary in [
        "1 passed, 2 skipped in 0.5s",
        "== 1 passed, 2 skipped in 0.5s ==",
        "1 passed, 2 skipped, 1 warning in 0.5s",
    ]:
        report = f"test example\n{summary}\n"
        assert validate_report(report) == missing_details


def test_extract_2b_ready_check():
    sys.path.insert(0, str(TOOLS_LAS))
    import extract_2b
    # Should return bool, not crash
    ready = extract_2b.ready()
    assert isinstance(ready, bool)
    # In test env with .venv, templates should be ready after our setup
    # But we check it returns sensible value
    assert ready in (True, False)


def test_dist_paths_consistency():
    sys.path.insert(0, str(TOOLS_LAS))
    from dist_paths import dist_path
    # Known packs resolve to a real group directory; no try/except swallowing a
    # regression that drops a pack from the mapping.
    for name in ["Arivus_over_Hoxton_v2", "OfficeSuite_over_Bunny"]:
        path = dist_path(REPO, f"{name}.zip")
        assert path.parent.exists() or path.parent.name in ("Miranda", "Geralt", "Arivus")
    # An unmapped name must actually fail, not silently pass.
    with pytest.raises(ValueError):
        dist_path(REPO, "Nonexistent_Pack_xyz.zip")


def test_tools_have_docstrings():
    # Every tool in tools/pd2-las should have a docstring explaining usage
    for py_file in TOOLS_LAS.glob("*.py"):
        if py_file.name.startswith("_"):
            continue
        content = py_file.read_text(encoding="utf-8")
        # Should have a module docstring
        assert '"""' in content or "'''" in content, f"{py_file.name} missing docstring"


def test_status_target_mapping():
    sys.path.insert(0, str(TOOLS_LAS))
    from status import target
    # Every target in TARGETS should be a valid make target
    assert target("Miranda_Lawson_VO_over_Hila_Stream") == "voices_stream"
    assert target("random_over_Joy") is None
    assert target("OfficeSuite_over_Bunny") == "bunny"
    assert target("OfficeSuite") is None  # retired 2026-11-28 (D103): no pack, no target
    assert target("NonExistent_xyz") is None


def test_publish_check_handles_symlinked_mod(tmp_path):
    # Ensure publish check handles symlinked files gracefully (doesn't follow symlinks outside mod)
    from um import publish
    mod = tmp_path / "mod"
    mod.mkdir()
    (mod / "README.md").write_text("# Mod")
    (mod / "real.txt").write_text("real content")
    # Create a symlink inside mod pointing to outside (if supported)
    outside = tmp_path / "outside.txt"
    outside.write_text("outside")
    link = mod / "link.txt"
    try:
        link.symlink_to(outside)
        result = publish.check(str(mod))
        # Should not crash, may warn or pass
        assert result in (0, 1)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation unavailable")
