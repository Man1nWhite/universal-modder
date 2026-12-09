"""Generated output names and publish-time filename checks stay inside the chosen folder."""
from __future__ import annotations

import pytest

from um import common, publish


@pytest.mark.parametrize("name", ["../escape.png", "sub/escape.png", r"sub\escape.png", "/escape.png",
                                  r"C:\escape.png", "file:stream", "", ".", ".."])
def test_safe_component_rejects_paths_and_alternate_data_streams(name, capsys):
    with pytest.raises(SystemExit):
        common.safe_component(name)
    assert "file name" in capsys.readouterr().err


def test_safe_output_path_accepts_a_plain_name_and_refuses_a_symlink(tmp_path, capsys):
    out = tmp_path / "out"
    out.mkdir()
    assert common.safe_output_path(out, "sprite.png") == out / "sprite.png"
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"keep")
    try:
        (out / "sprite.png").symlink_to(outside)
    except OSError:
        pytest.skip("symlinks are not available to this user")
    with pytest.raises(SystemExit):
        common.safe_output_path(out, "sprite.png")
    assert "symlink" in capsys.readouterr().err
    assert outside.read_bytes() == b"keep"


@pytest.mark.parametrize("name", ["private.pem", "private.key", "cert.p12", "cert.pfx", ".env.production"])
def test_publish_fails_on_secret_bearing_filenames_even_with_harmless_contents(tmp_path, capsys, name):
    (tmp_path / "README.md").write_text("# Mod\n", encoding="utf-8")
    (tmp_path / name).write_text("not a secret", encoding="utf-8")
    assert publish.check(str(tmp_path)) == 1
    assert name in capsys.readouterr().out


def test_publish_does_not_lint_generated_build_trees(tmp_path, capsys):
    (tmp_path / "README.md").write_text("# Mod\n", encoding="utf-8")
    build = tmp_path / "build" / "review-venv"
    build.mkdir(parents=True)
    (build / "private.key").write_text("fixture", encoding="utf-8")
    assert publish.check(str(tmp_path)) == 0
    assert "FAIL" not in capsys.readouterr().out
