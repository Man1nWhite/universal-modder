"""Managed extraction caches are derived inputs, not sources of truth."""
from __future__ import annotations

import hashlib
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path[:0] = [str(TOOLS / "pd2-las"), str(TOOLS)]

import archive_cache  # noqa: E402
import build_joy_head_mods as heads  # noqa: E402
import build_models as bm  # noqa: E402
import extract_2b  # noqa: E402


def test_a_tracked_template_that_is_not_the_archives_bytes_is_refused(tmp_path, monkeypatch):
    """The two 2B models are tracked (D92); a checkout whose copy was edited is not trusted.

    `require_templates` used to fight a stale extraction cache. There is no extraction any
    more, so what it guards is the tracked file itself: a byte that is not the archive's
    model is a repair, not a template, and `extract_2b --check` says so.
    """
    templates = tmp_path / "2b"
    templates.mkdir()
    for name in extract_2b.TEMPLATE_FILES:
        (templates / name).write_bytes(b"model")
    monkeypatch.setattr(extract_2b, "TEMPLATES", templates)
    monkeypatch.setattr(extract_2b, "SHA256", {name: hashlib.sha256(b"model").hexdigest()
                                               for name in extract_2b.TEMPLATE_FILES})
    assert extract_2b.ready(templates)
    assert bm.require_templates(templates) == templates

    (templates / "2b.model").write_bytes(b"edited payload")
    assert not extract_2b.ready(templates)
    assert "2b.model" in extract_2b.describe(templates)
    with pytest.raises(SystemExit, match="not the archive's bytes"):
        bm.require_templates(templates)
    assert extract_2b.main(["--check"]) == 1     # the default path is still the tracked one


def test_the_tracked_models_are_what_the_archive_holds():
    """The tracked 2b.model / fps_2b.model hash to the values extract_2b records for them.

    The 2B reference archive (2b.rar) was deleted for good with the LAS chain
    (D115/D117); the two template models are tracked again, so this verifies them
    on every run rather than skipping whenever the archive is absent.
    """
    assert extract_2b.ready(), extract_2b.describe()
    for name, digest in extract_2b.SHA256.items():
        assert extract_2b.sha256_file(extract_2b.TEMPLATES / name) == digest, name


def test_incomplete_extraction_does_not_replace_a_cache(tmp_path):
    archive = tmp_path / "archive"
    archive.write_bytes(b"input")
    cache = tmp_path / "cache"
    archive_cache.refresh(archive, cache, lambda p: (p / "model").write_bytes(b"old"), ["model"])
    assert archive_cache.current(archive, cache)
    archive.write_bytes(b"input changed")
    with pytest.raises(ValueError, match="did not contain: model"):
        archive_cache.refresh(archive, cache, lambda p: (p / "unrelated").touch(), ["model"])
    assert (cache / "model").read_bytes() == b"old"
    assert not archive_cache.current(archive, cache)


def test_concurrent_refreshes_extract_once_and_publish_one_complete_tree(tmp_path):
    archive = tmp_path / "archive"
    archive.write_bytes(b"input")
    cache = tmp_path / "cache"
    start = threading.Barrier(2)
    calls = []
    calls_lock = threading.Lock()

    def unpack(output):
        with calls_lock:
            calls.append(output)
        time.sleep(0.05)  # overlap the old check/extract/replace window
        (output / "model").write_bytes(b"model")
        (output / "texture").write_bytes(b"texture")

    def refresh():
        start.wait(timeout=5)
        archive_cache.refresh(archive, cache, unpack, ["model"])

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: refresh(), range(2)))
    assert len(calls) == 1, "the second builder must recheck under the publication lock"
    assert archive_cache.current(archive, cache)
    assert (cache / "texture").read_bytes() == b"texture"


def test_a_new_required_file_refreshes_an_otherwise_current_cache(tmp_path):
    archive = tmp_path / "archive"
    archive.write_bytes(b"input")
    cache = tmp_path / "cache"
    archive_cache.refresh(archive, cache, lambda p: (p / "model").write_bytes(b"model"), ["model"])
    assert archive_cache.current(archive, cache)
    def unpack(output):
        (output / "model").write_bytes(b"model")
        (output / "extra").write_bytes(b"extra")

    archive_cache.refresh(archive, cache, unpack, ["model", "extra"])
    assert (cache / "extra").read_bytes() == b"extra"


def test_head_cache_replaces_stale_textures_and_removed_members(tmp_path, monkeypatch):
    monkeypatch.setattr(heads, "ROOT", tmp_path)
    refs = tmp_path / "references" / "templates"
    refs.mkdir(parents=True)
    archive = refs / "npc_criminals_suit_1.zip"
    cache = tmp_path / "cache"
    prefix = f"units/payday2/characters/{heads.SUIT_UNIT_STEM}/"

    def source(color, old=False):
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr(prefix + f"{heads.SUIT_UNIT_STEM}.model", b"model")
            z.writestr(prefix + "diffuse.texture", color)
            if old:
                z.writestr(prefix + "old.texture", b"removed")

    source(b"blue", old=True)
    unit_dir = heads.ensure_suit_reference(cache)
    assert (unit_dir / "diffuse.texture").read_bytes() == b"blue"
    assert (unit_dir / "old.texture").is_file()
    (unit_dir / "diffuse.texture").write_bytes(b"stale")
    unit_dir = heads.ensure_suit_reference(cache)
    assert (unit_dir / "diffuse.texture").read_bytes() == b"blue"
    source(b"red")
    unit_dir = heads.ensure_suit_reference(cache)
    assert (unit_dir / "diffuse.texture").read_bytes() == b"red"
    assert not (unit_dir / "old.texture").exists()
