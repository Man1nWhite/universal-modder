"""Wwise soundbank introspection: turn event *names* into the ids the banks hold.

PD2 names its Wwise objects with strings, but a `.bnk` stores only the FNV-1
(32-bit, lowercased) hash of a name — there is no name table inside the bank.
So "does this event exist?" is answered by hashing a name and looking for that
id among the HIRC objects of the game's shipped banks (D174).

Two facts this module pins, both measured against
`references/sheets/Soundbanks.7z.001` (143 banks, 282,475 HIRC objects):

* the hash is FNV-1, not FNV-1a — FNV-1a finds 0 of the 233 known-good events;
* the HIRC object header is `u8 type` + `u32 size`, and the object id is the
  first 4 bytes of the body (Wwise bank version 145 / PD2 update 248).

`cited_events()` walks the ledger columns that route audio, and
`missing_events()` reports the names that no shipped bank can play.
"""
from __future__ import annotations

import struct
from pathlib import Path

FNV_OFFSET = 2166136261
FNV_PRIME = 16777619

#: HIRC object types seen in PD2 banks (kept for readable diagnostics)
EVENT = 4
SOUND = 2
SWITCH_CONTAINER = 6


def fnv1(name: str) -> int:
    """The Wwise id of `name`: FNV-1, 32 bit, case-insensitive."""
    h = FNV_OFFSET
    for byte in name.lower().encode("utf-8"):
        h = (h * FNV_PRIME) & 0xFFFFFFFF
        h ^= byte
    return h


def sections(blob: bytes) -> dict[str, list[bytes]]:
    """Split a bank into its chunks (`BKHD`, `DIDX`, `DATA`, `HIRC`, ...)."""
    out: dict[str, list[bytes]] = {}
    pos = 0
    while pos + 8 <= len(blob):
        magic = blob[pos:pos + 4].decode("latin-1")
        size = struct.unpack_from("<I", blob, pos + 4)[0]
        out.setdefault(magic, []).append(blob[pos + 8:pos + 8 + size])
        pos += 8 + size
    return out


def objects(hirc: bytes) -> dict[int, tuple[int, bytes]]:
    """Map every HIRC object id to `(type, payload-without-the-id)`."""
    count = struct.unpack_from("<I", hirc, 0)[0]
    pos = 4
    out: dict[int, tuple[int, bytes]] = {}
    while pos + 5 <= len(hirc) and len(out) < count:
        kind = hirc[pos]
        size = struct.unpack_from("<I", hirc, pos + 1)[0]
        body = hirc[pos + 5:pos + 5 + size]
        if len(body) < 4:
            break
        out[struct.unpack_from("<I", body, 0)[0]] = (kind, body[4:])
        pos += 5 + size
    return out


def bank_object_ids(bank: Path) -> set[int]:
    """Every object id in one `.bnk` file."""
    chunk = sections(Path(bank).read_bytes())
    if "HIRC" not in chunk:
        return set()
    return set(objects(chunk["HIRC"][0]))


def shipped_object_ids(archive: Path, workdir: Path) -> set[int]:
    """Every object id in every bank inside a 7z archive (extracts to `workdir`)."""
    import py7zr  # local import: only the coverage test and the audit tool need it

    workdir = Path(workdir)
    banks = workdir / "Soundbanks"
    if not banks.is_dir() or not any(banks.glob("*.bnk")):
        with py7zr.SevenZipFile(archive) as z:
            z.extract(path=str(workdir), targets=[n for n in z.getnames() if n.endswith(".bnk")])
    ids: set[int] = set()
    for bank in sorted(banks.glob("*.bnk")):
        ids |= bank_object_ids(bank)
    return ids


def cited_events(rows: list[dict[str, str]], columns=("event_ids", "slot_event_ids")) -> set[str]:
    """Every Wwise event name the ledger routes audio on."""
    out: set[str] = set()
    for row in rows:
        for column in columns:
            for name in (row.get(column) or "").split("|"):
                name = name.strip()
                if name:
                    out.add(name)
    return out


def missing_events(names: set[str], ids: set[int]) -> set[str]:
    """The names that no shipped bank holds, i.e. events that can never fire."""
    return {name for name in names if fnv1(name) not in ids}
