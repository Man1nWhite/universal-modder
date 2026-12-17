#!/usr/bin/env python3
"""Write the per-character ``.stream`` id tables for the VO mods: Rust and Old Hoxton first.

What this answers, and what it does not: the game plays a heister line by streaming
``soundbanks/streamed/<bank>/<id>.stream``, and Wwise keeps no name for the audio, only the
numeric id. So a **stream table** is ``intent slot -> bank folder -> the voice-line ids that
slot's file must be written under`` — one table per heister. The slot -> *bark event* table
(``slot_event_ids.csv``) is a different thing: it names what the game posts, not which file
the game reads, and keying a pack on it is the route that failed silently in game (D61).

One bank exists for a heister, and it is not interchangeable:

* **shared** — ``regular_vox``. The original crew bark from it, so every pack that writes it
  replaces those lines for *everyone* on the bank. The repo's VO packs are all this kind, and
  they write the same shared ids.

Rust's *heister* barks may stream from ``char_rust`` instead — the measured 1,085 ``char_rust``
ids in ``voice_lines_vox/voices.csv``'s ``char_rust`` id rows (D76) are that folder's,
and the two banks can not be derived from each other (Wwise strips every name). Whether Rust
plays his heister barks from ``regular_vox`` or from ``char_rust`` is the open question of D71,
and this script does not guess it.

Nothing here builds audio or touches `dist/`: the output is a text table derived from the
tracked CSVs, so it does not enter the numeric code path `determinism.enter` guards.

    python tools/build_stream_tables.py                          # the shared table

Output (writes on demand under build/vo/, untracked):

    build/vo/rust_shared_regular_vox.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo import hila  # noqa: E402  (load_ids, load_vorbis_ids, the shared ids)

SHARED = "regular_vox"
SHARED_OUT = ROOT / "build" / "vo"

#: The heister with an active VO pack. `voice` is the Wwise `robber` switch value (the
#: speaker switch, not a file name — see the bank-module rules in voice_lines_vox/REFERENCE.md);
#: `model` is the unit the head packs target; `bank` is the dedicated folder (`char_rust`,
#: measured but not written by any pack).
TARGETS = {
    "rust": {
        "heister": "Rust",
        "model": "npc_criminal_wild_1",
        "voice": "rb16",
        "bank": "char_rust",
        "pack": "Geralt_VO_over_Rust.7z",
        # D151: `packs/` is retired; the ledger's `char_rust` rows are the takes
        # (D158: `voices.csv` holds every heister; `char_rust` is Rust's alone)
        "picks": "voice_lines_vox/voices.csv",
        "dedicated": "the primary Rust reference archive ships `char_rust` (1085 ids), but whether his heister "
                     "barks stream from it or from the shared bank is not documented anywhere",
    },
}

HEADER = ["slot", "bank", "id", "vanilla_kind", "written", "target", "model",
          "dedicated_bank", "note"]


#: the (bank, heister) a `--picks` table names, when it is the ledger rather than a
#: takes table — `voices.csv` spans heisters, so the pair (not the bank alone) scopes it
PICKS_BANK = {"voice_lines_vox/voices.csv": ("char_rust", "Rust")}


def load_picks(rel: str) -> set[str]:
    path = ROOT / rel
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
    if fields[:1] == ["heister"]:
        # D151: a ledger — this bank's rows that name a take, which is what "picked"
        # means; D158: read it joined, because `kind` lives in the details half
        from vo import ledger as ledger_mod
        bank_heister = PICKS_BANK.get(rel)
        if bank_heister is None:
            raise SystemExit(f"{rel}: no (bank, heister) mapping for this ledger path")
        bank, heister = bank_heister
        rows = ledger_mod.read_ledger(path)
        return {r["category"].strip() for r in rows
                if r.get("bank") == bank and r.get("heister") == heister
                and r.get("category")
                and r.get("take_index") and r["kind"] in ("id", "slot", "callout")}
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if rows and "slot" in rows[0]:
        return {r["slot"].strip() for r in rows if r.get("slot") and r.get("kind", "slot") == "slot"}
    return {r["intent_id"].strip() for r in rows if r.get("intent_id") and r.get("kind", "slot") == "slot"}


def write_shared(target: str) -> Path:
    cfg = TARGETS[target]
    picks = load_picks(cfg["picks"])
    vorbis = hila.load_vorbis_ids()
    rows = []
    for hila_id, slot, also in hila.load_ids():
        if hila_id in vorbis:
            note = "the vanilla bank streams this id as Wwise Vorbis; an ADPCM pack cannot write it"
            written = "false"
        elif slot in picks:
            note = f"covered by the {cfg['heister']} takes (pack retired 2026-11-28, D89)"
            written = "true"
        else:
            note = f"no take for this slot in the {cfg['heister']} set; left vanilla"
            written = "false"
        if also:
            note += f"; the id also answers {also}"
        rows.append({
            "slot": slot,
            "bank": SHARED,
            "id": hila_id,
            "vanilla_kind": "vorbis" if hila_id in vorbis else "adpcm",
            "written": written,
            "target": cfg["heister"],
            "model": cfg["model"],
            "dedicated_bank": cfg["bank"],
            "note": note,
        })
    path = SHARED_OUT / f"{target.replace('-', '_')}_shared_{SHARED}.csv"
    _write(path, rows)
    return path


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", choices=sorted(TARGETS), action="append",
                    help="repeatable; default: every target")
    args = ap.parse_args(argv)
    for target in args.target or sorted(TARGETS):
        print(write_shared(target).relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
