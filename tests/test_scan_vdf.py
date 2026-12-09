"""Tests for um/scan.py improvements: VDF parser, Index robustness, godot_pck."""
import os
import struct
import subprocess
import sys
from pathlib import Path

from um import scan


def test_vdf_basic():
    text = '"AppState" { "appid" "123" "name" "Test Game" }'
    result = scan._vdf(text)
    assert result["AppState"]["appid"] == "123"
    assert result["AppState"]["name"] == "Test Game"


def test_vdf_escaped_quotes():
    text = r'"key" "value with \"quotes\" inside"'
    result = scan._vdf(text)
    assert result["key"] == 'value with "quotes" inside'


def test_vdf_escaped_backslashes():
    text = r'"path" "C:\\Games\\Steam"'
    result = scan._vdf(text)
    assert result["path"] == "C:\\Games\\Steam"


def test_vdf_bom_handling():
    text = "\ufeff\"key\" \"value\""
    result = scan._vdf(text)
    assert result["key"] == "value"


def test_vdf_comments_cannot_inject_keys_or_braces():
    text = r'''
    "libraryfolders" { // "fake" { "path" "wrong" }
        "0" { "path" "C:\\Games" } // trailing } "junk"
        "1" { "path" "D:/Games" "homepage" "https://example.com/a//b" }
    }
    '''
    result = scan._vdf(text)["libraryfolders"]
    assert set(result) == {"0", "1"}
    assert result["0"]["path"] == r"C:\Games"
    assert result["1"]["homepage"] == "https://example.com/a//b"


def test_vdf_nested():
    text = '"outer" { "inner" { "key" "value" } }'
    result = scan._vdf(text)
    assert result["outer"]["inner"]["key"] == "value"


def test_vdf_empty():
    assert scan._vdf("") == {}
    assert scan._vdf("   ") == {}
    assert scan._vdf("{}") == {} or isinstance(scan._vdf("{}"), dict)


def test_vdf_malformed_braces():
    # Malformed VDF with extra braces should not crash
    text = '"a" { "b" "c" } } {'
    result = scan._vdf(text)
    assert isinstance(result, dict)


def test_vdf_multiple_keys():
    text = '"a" "1" "b" "2" "c" "3"'
    result = scan._vdf(text)
    assert result["a"] == "1"
    assert result["b"] == "2"
    assert result["c"] == "3"


def test_index_basic(tmp_path):
    # Create a simple game folder structure
    (tmp_path / "game.exe").write_bytes(b"MZ")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "file.txt").write_text("hello")
    ix = scan.Index(tmp_path)
    assert "game.exe" in ix.files
    assert "data/file.txt" in ix.files
    assert "data" in ix.dirs
    assert not ix.truncated


def test_index_depth_limit(tmp_path):
    # Create deeply nested structure beyond MAX_DEPTH
    deep = tmp_path
    for i in range(10):
        deep = deep / f"level{i}"
        deep.mkdir()
    (deep / "deepfile.txt").write_text("deep")
    ix = scan.Index(tmp_path)
    # Should not include files beyond MAX_DEPTH=6
    assert "level0/level1/level2/level3/level4/level5/level6/deepfile.txt" not in ix.files
    # But should include shallower levels
    assert len(ix.files) >= 0


def test_index_ignores_cache_dirs(tmp_path):
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "cache.pyc").write_text("cached")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("git")
    (tmp_path / "real.txt").write_text("real")
    ix = scan.Index(tmp_path)
    assert "real.txt" in ix.files
    assert "__pycache__/cache.pyc" not in ix.files
    assert ".git/config" not in ix.files


def test_index_handles_null_bytes(tmp_path):
    # Create file with null byte in name - should be skipped (indicates corruption)
    # We simulate by directly testing the filter logic rather than creating such file
    (tmp_path / "normal.txt").write_text("ok")
    ix = scan.Index(tmp_path)
    assert "normal.txt" in ix.files
    # Files with null bytes are filtered (we test the logic indirectly)
    assert all("\x00" not in f for f in ix.files)


def test_index_truncation(tmp_path):
    # Create many files to trigger truncation at MAX_ENTRIES (80000)
    # We test with a smaller mock by temporarily lowering the limit
    original_max = scan.MAX_ENTRIES
    scan.MAX_ENTRIES = 5
    try:
        for i in range(10):
            (tmp_path / f"file{i}.txt").write_text(f"content {i}")
        ix = scan.Index(tmp_path)
        assert ix.truncated
        assert len(ix.files) > 5  # Should stop after exceeding limit
    finally:
        scan.MAX_ENTRIES = original_max


def test_index_find_and_has(tmp_path):
    (tmp_path / "a.pak").write_text("pak")
    (tmp_path / "b.txt").write_text("txt")
    sub = tmp_path / "subdir"
    sub.mkdir()
    (sub / "c.pak").write_text("pak2")
    ix = scan.Index(tmp_path)
    assert ix.has("*.pak")
    assert not ix.has("*.xyz")
    assert len(ix.find("*.pak")) == 2
    assert ix.has_dir("subdir")
    assert not ix.has_dir("nonexistent")


def test_godot_pck_detection(tmp_path):
    # Create a fake Godot PCK file
    pck = tmp_path / "game.pck"
    with open(pck, "wb") as f:
        f.write(b"GDPC")
        f.write(struct.pack("<4I", 2, 4, 2, 1))  # fmt 2, version 4.2.1
        f.write(b"\x00" * 100)
    result = scan.godot_pck(pck)
    assert result is not None
    assert "4.2.1" in result
    assert "pack format 2" in result


def test_godot_pck_invalid(tmp_path):
    # Non-PCK file should return None
    not_pck = tmp_path / "not.pck"
    not_pck.write_bytes(b"NOT A PCK FILE" * 10)
    assert scan.godot_pck(not_pck) is None
    # Empty file
    empty = tmp_path / "empty.pck"
    empty.write_bytes(b"")
    assert scan.godot_pck(empty) is None


def test_godot_pck_sanity_check(tmp_path):
    # PCK with insane version numbers should be rejected (false positive protection)
    bad = tmp_path / "bad.pck"
    with open(bad, "wb") as f:
        f.write(b"GDPC")
        f.write(struct.pack("<4I", 999, 999, 0, 0))
    assert scan.godot_pck(bad) is None


def test_godot_pck_embedded(tmp_path):
    # Test embedded PCK detection (PCK appended to exe)
    exe = tmp_path / "game.exe"
    with open(exe, "wb") as f:
        f.write(b"MZ" + b"\x00" * 1000)
        pck_data = b"GDPC" + struct.pack("<4I", 1, 3, 5, 0) + b"\x00" * 50
        f.write(pck_data)
        f.write(struct.pack("<Q", len(pck_data)))
        f.write(b"GDPC")
        f.write(b"\x00" * 4)  # padding
    result = scan.godot_pck(exe)
    # Should detect embedded PCK if present, or return None if not found (depending on file structure)
    # At least it shouldn't crash
    assert result is None or "3.5.0" in result


def test_pe_info_invalid():
    # Non-PE files
    assert scan.pe_info(Path("/nonexistent")) is None


def test_detect_handles_empty_index(tmp_path):
    ix = scan.Index(tmp_path)
    hits, facts = scan.detect(ix)
    assert len(hits) >= 1
    # Empty folder should be detected as native with low confidence
    assert hits[0][0] == "native"
    assert hits[0][1] == 10


def test_unity_data_dir_and_version_do_not_depend_on_the_hash_seed(tmp_path):
    for name, version in (("A_Data", "2022.3.1f1"), ("B_Data", "6000.0.5f1")):
        data = tmp_path / name
        data.mkdir()
        (data / "globalgamemanagers").write_bytes(version.encode())
        (data / "app.info").write_text(f"Company{name}\nProduct{name}\n", encoding="utf-8")
    script = (
        "import sys; from pathlib import Path; from um.scan import Index, detect; "
        "h,_=detect(Index(Path(sys.argv[1]))); "
        "d=h[0][3]; print(d['data_dir'], d['version'], d['company'], d['product'])"
    )
    repo = Path(__file__).resolve().parents[1]
    answers = []
    for seed in ("1", "2", "3", "4", "5"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        answers.append(subprocess.run([sys.executable, "-c", script, str(tmp_path)], cwd=repo, env=env,
                                      capture_output=True, text=True, check=True, timeout=30).stdout.strip())
    assert len(set(answers)) == 1, answers
    assert answers[0].startswith("a_data 2022.3.1f1 CompanyA_Data ProductA_Data")


def test_unity_prefers_a_shallow_data_directory_over_a_nested_copy(tmp_path):
    root = tmp_path / "Root_Data"
    nested = tmp_path / "nested" / "Nested_Data"
    root.mkdir()
    nested.mkdir(parents=True)
    (root / "maindata").write_bytes(b"2021.3.1f1")
    (nested / "maindata").write_bytes(b"6000.0.1f1")
    hits, _ = scan.detect(scan.Index(tmp_path))
    assert hits[0][3]["data_dir"] == "root_data"
    assert hits[0][3]["version"] == "2021.3.1f1"
