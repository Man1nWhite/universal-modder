"""The one table of distribution packs: name, `dist/` folder, make target and builder.

Every other place that knew a pack — `dist_paths._GROUPS`, `status.TARGETS`,
`fresh.BUILDERS`, `tools/tasks.py`, the `Makefile`, the test literals — said the same
thing in its own words, so adding or retiring a pack meant six edits and the ones that
were missed only failed somewhere else. This is the table they are checked against
(`tests/test_one_pack_table.py`): edit here first, then the view that disagrees fails.

A pack is one `<name>.zip` in `dist/<group>/` with a `<name>.zip.sha256` beside it. Its
`builder` is the argv after the interpreter, run from the repository root; several packs
may share one builder.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pack:
    """Where a pack lives and what rebuilds it."""

    name: str                    # <name>.zip in dist/
    group: str                   # dist/<group>/
    make: str                    # make -sC tools/pd2-las <make>
    builder: tuple[str, ...]     # argv after the interpreter, from the repo root
    what: str                    # one line for `status`, the README and the runbook

    @property
    def rel(self) -> str:
        return f"dist/{self.group}/{self.name}.zip"


PACKS: dict[str, Pack] = {
    pack.name: pack
    for pack in (
        Pack("OfficeSuite_over_Bunny", "Miranda", "bunny",
             ("tools/pd2-las/build_bunny_body_mod.py",),
             "the vanilla Hop to It (bunny) outfit replaced by the OfficeSuite body and FPS arms"),
        Pack("Geralt_Armor_over_Rust", "Geralt", "xps_heads",
             ("tools/build_xps_head_mods.py",),
             "Rust's head replaced by the head of the XPS Geralt armour set (head only)"),
        Pack("Miranda_over_Hila_v2", "Miranda", "miranda_v2",
             ("tools/build_miranda_v2_mod.py",),
             "the owner's v2 Miranda head, from Miranda.blend, over Hila (sculpted hair draped outside the collar)"),
        Pack("Miranda_over_Hila_v3", "Miranda", "miranda_v3",
             ("tools/build_miranda_v3_mod.py",),
             "v2 Miranda head over Hila with HMF_HED_PROMiranda_Face_Norm.png face normals"),
        Pack("Arivus_over_Hoxton_v2", "Arivus", "heads_v2",
             ("tools/build_arivus_v2_mod.py",),
             "the owner's v2 Arivus head, from the tracked Blender scene, over Old Hoxton"),
        Pack("Miranda_Lawson_VO_over_Hila_Stream", "Miranda", "voices_stream",
             ("tools/build_vo_mod.py", "--mod", "hila"),
             "Miranda's voice lines as one id-keyed Wwise .stream per Hila slot"),
        Pack("Arivus_VO_over_Old_Hoxton", "Arivus", "voices_arivus",
             ("tools/build_vo_mod.py", "--mod", "arivus"),
             "Arivus Russian voice over Old Hoxton via native id-keyed Wwise .stream files in regular_vox and robbers_mission_gen; no BeardLib required"),
        Pack("Geralt_VO_over_Rust", "Geralt", "voices_geralt",
             ("tools/build_vo_mod.py", "--mod", "geralt"),
             "Geralt's 196 shipped v2 Ogg Vorbis takes over Rust (prefix rb16) via BeardLib <Sounds> + XAudio lifecycle fix"),
        Pack("Head_Menu_Icons", "Icons", "head_icons",
             ("tools/build_head_menu_icons.py",),
             "the owner-edited blackmarket menu icons of the three head packs, unpacked as standalone 128x128 .dds files"),
        Pack("InGameFolder_Assets", "InGameFolder", "ingame_folder",
             ("tools/build_ingame_folder.py",),
             "the root-install asset bundle: four mod_overrides replacements plus the OfficeSuite Bunny Forearm Fix under mods/"),
        Pack("InGameFolder_VO", "InGameFolder", "ingame_folder",
             ("tools/build_ingame_folder.py",),
             "the root-install voice bundle: Arivus, Geralt and Miranda VO packs under mods/; extract beside InGameFolder_Assets"),
    )
}

#: name -> `dist/` folder, for `dist_paths.dist_path`
GROUPS: dict[str, str] = {pack.name: pack.group for pack in PACKS.values()}

#: make target -> the name `fresh.py check --builders NAME` knows it by, where it differs
#: (fresh.py grew the builder names before the Makefile did; renaming its CLI would break
#: the recorded commands in docs and the tests that pass these names). Empty since the LAS
#: outfit stopped being a shipped pack (D104): every remaining target is named after itself.
FRESH_NAMES: dict[str, str] = {}

#: name -> make target, for `status.TARGETS`
TARGETS: dict[str, str] = {pack.name: pack.make for pack in PACKS.values()}


def builders() -> dict[str, tuple[str, ...]]:
    """make target -> the argv that writes its packs (one builder may write several)."""
    out: dict[str, tuple[str, ...]] = {}
    for pack in PACKS.values():
        seen = out.setdefault(pack.make, pack.builder)
        if seen != pack.builder:
            raise SystemExit(
                f"packs.py: {pack.make} is claimed by two builders: {seen} and {pack.builder}"
            )
    return out


def packs_for(make: str) -> list[str]:
    return [pack.name for pack in PACKS.values() if pack.make == make]
