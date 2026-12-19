"""Every event the ledger routes on must exist in a shipped Wwise bank (D174).

A BeardLib `<Sounds>` redirect matches a posted event *name*, and the engine
resolves that name to the FNV-1 hash of the string; if no bank holds the id,
the redirect is dead weight and the take never plays. This suite hashes every
event cited by `voice_lines_vox/voices.csv` and looks the ids up in the 143
banks of `references/sheets/Soundbanks.7z.001` — 282,475 HIRC objects.

The configured slot vocabulary itself is outside the banks' reach: `cop.drop`,
`civ.nophone` and friends carry no event on purpose (event-less slots), and
those rows are simply not cited. `PENDING_CAPTAIN_EVENTS` is the one open item:
`mark.captain` has no live event at all (D174), so its rows point at two names
that are deliberately allowed to stay missing until the real `char_*.bnk` banks
name the bark — any *other* missing name fails this test.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import wwise  # noqa: E402

LEDGER = ROOT / "voice_lines_vox" / "voices.csv"
ARCHIVE = ROOT / "references" / "sheets" / "Soundbanks.7z.001"
NAME_LIST = ROOT / "references" / "wwise" / "wwise-string-list.json"
SHEET = ROOT / "references" / "sheets" / "Payday 2 Voiceline IDs - Heister Voice IDs.csv"

#: D174 open item — `mark.captain` (11 rows, Hila/Hoxton/Arivus) cites two names that
#: exist in no shipped bank. They stay until the game's own `char_hila.bnk`/`char_rust.bnk`
#: can name the captain bark; the community "bridge codewords" rationale does not hold.
PENDING_CAPTAIN_EVENTS = {"bri_14", "bri_29"}


def _rows() -> list[dict[str, str]]:
    with LEDGER.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture(scope="module")
def shipped_ids(tmp_path_factory) -> set[int]:
    if not ARCHIVE.is_file():
        pytest.skip(f"missing {ARCHIVE.relative_to(ROOT)}")
    pytest.importorskip("py7zr", reason="reading the bank archive needs py7zr")
    return wwise.shipped_object_ids(ARCHIVE, tmp_path_factory.mktemp("soundbanks"))


def test_fnv1_is_the_hash_the_banks_use(shipped_ids):
    """FNV-1 lands on a real object; FNV-1a lands on nothing (the D174 coin-flip)."""
    def fnv1a(name: str) -> int:
        h = wwise.FNV_OFFSET
        for byte in name.lower().encode():
            h = (h ^ byte) * wwise.FNV_PRIME & 0xFFFFFFFF
        return h

    for name in ("f39_any", "g41x_any", "s09c", "v27", "l01x_sin"):
        assert wwise.fnv1(name) in shipped_ids, name
        assert fnv1a(name) not in shipped_ids, name


def test_every_cited_event_exists_in_a_shipped_bank(shipped_ids):
    cited = wwise.cited_events(_rows())
    missing = wwise.missing_events(cited, shipped_ids)
    assert missing == PENDING_CAPTAIN_EVENTS, sorted(missing)
    assert len(cited) == 280  # D179 dropped the slot-only associations (s32x_sin, dsp_stop_all)


def test_the_retired_plural_events_are_gone(shipped_ids):
    """D174 retired five names that look plausible but are absent from every bank."""
    retired = ("f41_sin", "f41_plu", "l01x_plu", "l02x_plu", "l03x_plu")
    for name in retired:
        assert wwise.fnv1(name) not in shipped_ids, name
        assert name not in wwise.cited_events(_rows()), name
    # …while their real siblings are live events the engine can post.
    for name in ("f40_any", "f41_any", "l01x_sin", "l02x_sin", "l03x_sin"):
        assert wwise.fnv1(name) in shipped_ids, name


def test_the_vendored_name_list_covers_the_sheet_events():
    """The community name list (`wwnames.txt` via wwiser) is a cross-check, not authority."""
    names = set(json.loads(NAME_LIST.read_text(encoding="utf-8")))
    assert len(names) == 17182
    sheet = SHEET.read_text(encoding="utf-8")
    for event in ("f30x_any", "f39_any", "g41x_any", "s09c", "v27"):
        assert event in names and event in sheet, event
    # 71 of the 17,182 strings are `_any` bark events; none of the five retired names is one.
    barks = {n for n in names if n.endswith("_any")}
    assert len(barks) == 71
    assert not {"f41_sin", "f41_plu", "l01x_plu", "l02x_plu", "l03x_plu"} & names
