"""ModWorkshop upload text for the two renamed head packs stays clean, accurate, and in sync."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "pd2-las" / "MODWORKSHOP.md"
GERALT_TXT = ROOT / "docs" / "pd2-las" / "modworkshop" / "geralt-of-rivia-over-rust.txt"
MIRANDA_TXT = ROOT / "docs" / "pd2-las" / "modworkshop" / "miranda-lawson-over-hila.txt"

FORBIDDEN_JARGON = (
    "D113", "D124", "D125", "D126", "D137", "D141", "D156",
    "make -sC", ".sha256", "g_head", "mtr_hair", "pd2_normal_channels",
    "invert_y", "PCF-compressed", "1.17x", "build_ingame_folder.py",
    "Legendary Armour Skins", "Miranda_Custom_over_Hila", "Miranda_over_Hila_v2",
    "Geralt_Armor_over_Rust", "Miranda_over_Hila_v3",
    "Geralt Armor over Rust", "Miranda over Hila v3",
    "accepted, done", "installed hashes", "the owner's Blender",
    "OfficeSuite_over_Bunny", "Geralt_VO_over_Rust", "Miranda_Lawson_VO",
    "Known Issues", "Known Limitations", "Credits", "Permissions", "Disclaimer",
)


def _fenced_blocks(text: str) -> list[str]:
    return [m.strip() for m in re.findall(r"```text\n(.*?)\n```", text, re.S)]


def test_modworkshop_doc_matches_plain_text_files():
    doc_text = DOC.read_text(encoding="utf-8")
    blocks = _fenced_blocks(doc_text)
    assert blocks == [
        GERALT_TXT.read_text(encoding="utf-8").strip(),
        MIRANDA_TXT.read_text(encoding="utf-8").strip(),
    ]


def _overview_first_sentence(text: str) -> str:
    after_heading = text.split("\nOverview\n", 1)[1].lstrip()
    return after_heading.split(".", 1)[0].lower()


def test_geralt_modworkshop_text_has_approved_sections_only():
    text = GERALT_TXT.read_text(encoding="utf-8")
    assert text.startswith("Title: Geralt of Rivia Head over Rust\n")
    assert "head only" in _overview_first_sentence(text)
    assert "BlackMarket portrait icon" in text
    assert "Safe House" in text and "chill" in text
    assert "No SuperBLT or BeardLib required" in text
    assert "Conflicts with any other mod that replaces Rust's head" in text
    assert "Geralt of Rivia_over_Rust.7z" in text
    assert r"Extract the Geralt of Rivia over Rust folder into PAYDAY 2\assets\mod_overrides\." in text
    for phrase in FORBIDDEN_JARGON:
        assert phrase not in text, phrase


def test_miranda_modworkshop_text_has_approved_sections_only():
    text = MIRANDA_TXT.read_text(encoding="utf-8")
    assert text.startswith("Title: Miranda Lawson Head over Hila\n")
    assert "head only" in _overview_first_sentence(text)
    assert "BlackMarket portrait icon" in text
    assert "H3H3 Character Pack (Hila)" in text
    assert "units/pd2_dlc_ecp/characters/npc_criminals_ecp_female/" in text
    assert "No SuperBLT or BeardLib required" in text
    assert "Conflicts with any other mod that replaces Hila's head or hair" in text
    assert "Miranda Lawson_over_Hila.7z" in text
    assert r"Extract the Miranda Lawson over Hila folder into PAYDAY 2\assets\mod_overrides\." in text
    for phrase in FORBIDDEN_JARGON:
        assert phrase not in text, phrase
