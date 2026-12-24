"""One job, one implementation.

Three jobs used to be done by more than one piece of code under tools/ and were
merged on 2026-11-12 (docs/audits/2026-11-12-tool-merge.md). Each test here
fails when a second copy, or the difference between the copies, comes back.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LAS, PORT = REPO / "tools" / "pd2-las", REPO / "tools" / "pd2-port"
for directory in (PORT, LAS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import diesel_model  # noqa: E402
import dmodel  # noqa: E402
import extract_2b  # noqa: E402
import sevenzip_pack  # noqa: E402
from dist_paths import dist_path  # noqa: E402

SEED = 0x9E3779B97F4A7C13      # the constant the idstring hash starts from


def _tools() -> list:
    return sorted((REPO / "tools").rglob("*.py"))


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _integers(path: Path) -> set:
    return {node.value for node in ast.walk(_tree(path))
            if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool)}


def _defines(path: Path, name: str) -> bool:
    return any(isinstance(node, ast.FunctionDef) and node.name == name for node in ast.walk(_tree(path)))


# ---------------------------------------------------------------- .model
def test_the_idstring_hash_is_written_once():
    """`dmodel` carried its own port of Hash64.cs next to the one in `diesel_model`.

    The two gave the same value for every name in every model of the tracked packs
    and of the 2B templates, and for 20,000 random byte strings. A second copy
    is a second place to get it wrong, and the first sign would be a pack whose
    objects the game cannot find.
    """
    holders = [path.relative_to(REPO).as_posix() for path in _tools() if SEED in _integers(path)]
    assert holders == ["tools/pd2-las/diesel_model.py"], holders
    assert dmodel.hash64 is diesel_model.hash64
    assert dmodel.hash_str("g_body") == diesel_model.hash64(b"g_body")


def test_the_hash_is_the_one_the_tracked_models_were_named_with():
    """A model lists its names, and its objects carry the hashes of those names."""
    for name, floor in (("2b.model", 200), ("fps_2b.model", 90)):
        model = diesel_model.ModelFile.read((extract_2b.TEMPLATES / name).read_bytes())
        listed = {diesel_model.hash64(text) for section in model.by_type(diesel_model.CUSTOM_HASHLIST)
                  for text in diesel_model.decode_custom_hashlist(section.payload)["names"]}
        carried = [diesel_model.decode_object3d(section.payload)["name_hash"] for section in model.by_type(diesel_model.OBJECT3D)]
        assert sum(1 for value in carried if value in listed) >= floor, name


def test_the_tag_numbers_are_written_once():
    """The 13 section kinds both readers know have one number each, in `diesel_model.TAG_NAMES`."""
    shared = set(diesel_model.TAG_NAMES)
    assert len(shared) == 13 and len(dmodel.TAGS) == 20
    assert all(dmodel.TAGS[number] == name for number, name in diesel_model.TAG_NAMES.items())
    assert not shared & _integers(PORT / "dmodel.py"), "dmodel.py spells a tag number that diesel_model.TAG_NAMES has"
    assert dmodel.TAGS_INV["geometry"] == diesel_model.GEOMETRY


def test_the_reader_of_the_port_has_no_inverse_of_its_own():
    """`dmodel.minv` was `me2_dae.minv` a second time, and nothing called it (`me2_dae.py` is retired too, D120)."""
    assert not hasattr(dmodel, "minv")
    assert [path.name for path in sorted(PORT.glob("*.py")) if _defines(path, "minv")] == []


# ---------------------------------------------------------------- the files that register a pack
WRITERS = [
    LAS / "las_outfit_pack.py",
    LAS / "build_honoko2_dae.py",
    LAS / "build_bunny_body_mod.py",
    REPO / "tools" / "build_joy_head_mods.py",
    REPO / "tools" / "build_xps_head_mods.py",
]


def _strings(path: Path) -> str:
    """Every string in the code of a file, docstrings left out."""
    tree = _tree(path)
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body
            and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    return "\n".join(node.value for node in ast.walk(tree)
                     if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs)


def _pack(name: str) -> dict:
    with sevenzip_pack.Archive(dist_path(REPO, f"{name}.7z")) as z:
        return {info.filename: z.read(info) for info in z.infolist()}


def test_the_registration_files_have_one_writer():
    """main.xml, the hook, the strings, the unit file and the glove adapter are written in one place.

    las_outfit_pack.py, build_honoko2_dae.py, build_joy_head_mods.py, build_bunny_body_mod.py
    and build_xps_head_mods.py all route through las_outfit_pack.py for LAS registration XML/Lua
    and the one deterministic archive writer, `sevenzip_pack.sevenzip_bytes`.
    """
    marks = {'<Hooks directory="hooks">': "main.xml", "LegendaryArmours = LegendaryArmours or {}": "the hook",
             "bm_menu_": "the strings", '<unit type="dah" slot="1">': "the unit file", "_GloveAdapter": "the glove adapter"}
    for mark, what in marks.items():
        assert [path.name for path in WRITERS if mark in _strings(path)] == ["las_outfit_pack.py"], what
    zippers = [path.name for path in WRITERS
               if any(isinstance(node, ast.Attribute) and node.attr == "ZipInfo" for node in ast.walk(_tree(path)))]
    assert zippers == [], zippers
    # the archive writer itself is one module, and every tool that writes a pack goes through it
    assert (REPO / "tools/pd2-las/sevenzip_pack.py").is_file()
    # resave_arivus_blend.py is the one other 7z writer: it rewrites the tracked Blender
    # template in `references/templates/`, a source archive, not a distribution pack.
    REFERENCE_WRITERS = {"resave_arivus_blend.py"}
    bypass = []
    for path in _tools():
        if path.name == "sevenzip_pack.py" or path.name in REFERENCE_WRITERS:
            continue
        text = path.read_text(encoding="utf-8")
        if "SevenZipFile(" in text and re.search(r"SevenZipFile\([^)]*mode\s*=\s*[\"']w", text):
            bypass.append(path.name)
    assert not bypass, f"tools write a 7z directly instead of via sevenzip_pack: {bypass}"
    # the five pack writers write no archive themselves: each goes through
    # sevenzip_pack directly or through build_joy_head_mods.write_deterministic_zip
    for path in WRITERS:
        text = path.read_text(encoding="utf-8")
        writes_zip = re.search(r"zipfile\.ZipFile\([^)]*[\"']w", text)
        assert not writes_zip, f"{path.name} writes a zip itself"
        assert ("sevenzip_pack" in text or "write_deterministic_zip" in text
                or "las_outfit_pack" in text), path.name


def test_that_writer_gives_each_tracked_pack_its_files():
    """Every model pack in dist/ is written byte-for-byte by `sevenzip_pack.sevenzip_bytes`."""
    import build_honoko2_dae
    import las_outfit_pack as writer

    for spec in build_honoko2_dae.PACKS:
        told = build_honoko2_dae.registration(spec)
        assert f'name="{spec.pack_dir}"' in writer.main_xml(told)
        assert spec.item_id in writer.hook_lua(told)
        assert spec.display_name in writer.localization(told)
        if told.glove_adapter:
            assert spec.item_id in writer.render_glove_adapter_lua(told.item_id, told.display_name)
    for name in ("OfficeSuite_over_Bunny", "Arivus_over_Hoxton_v2",
                 "Geralt of Rivia_over_Rust", "Miranda Lawson_over_Hila"):
        assert sevenzip_pack.sevenzip_bytes(_pack(name).items()) == dist_path(REPO, f"{name}.7z").read_bytes(), name


def test_the_flag_follows_whether_the_pack_has_a_head():
    """`replace_all` makes LAS replace the heister's head as well; `replace_body` leaves it."""
    import build_honoko2_dae
    import las_outfit_pack as writer

    assert set(writer.WHOLE_CHARACTER) ^ set(writer.BODY_ONLY) == {"replace_all", "replace_body"}
    for spec in build_honoko2_dae.PACKS:
        told = build_honoko2_dae.registration(spec)
        assert told.flags is writer.BODY_ONLY


# ---------------------------------------------------------------- the environment
def test_one_script_makes_the_environment_and_the_pins_are_written_once():
    """`bootstrap.sh` made the same venv as `recover_env.sh`, and four files wrote the two pins.

    After the venv part of either script, every package both installed had the
    same version. What only bootstrap.sh added, lupa and sourcepp, is
    `recover_env.sh --extras`; what it did after that (build four packs, run the
    suite, lint) are the Makefile's `all`, `fresh` and `test` and CI's lint step.
    """
    scripts = sorted(path.relative_to(REPO).as_posix() for path in (REPO / "tools").rglob("*.sh")
                     if "-m venv" in path.read_text(encoding="utf-8"))
    assert scripts == ["tools/pd2-las/recover_env.sh"], scripts
    assert not (LAS / "bootstrap.sh").exists()
    pinned = re.compile(r"\b(pillow|numpy)==")
    places = [*(REPO / "tools").rglob("*.sh"), *LAS.glob("*.txt"), *(REPO / ".github" / "workflows").glob("*.yml")]
    writers = sorted(path.relative_to(REPO).as_posix() for path in places if pinned.search(path.read_text(encoding="utf-8")))
    assert writers == ["tools/pd2-las/pins.txt"], writers
