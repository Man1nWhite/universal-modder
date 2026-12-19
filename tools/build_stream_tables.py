#!/usr/bin/env python3
"""Write the per-character ``.stream`` id tables for the VO mods: Rust and Old Hoxton first.

What this answers, and what it does not: the game plays a heister line by streaming
``soundbanks/streamed/<bank>/<id>.stream``, and Wwise keeps no name for the audio, only the
numeric id. So a **stream table** is ``slot_event_ids -> bank folder -> the voice-line ids
those events cover`` — one table per heister.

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

from vo import hila  # noqa: E402
from vo.ledger import event_set  # noqa: E402

SHARED = "regular_vox"
SHARED_OUT = ROOT / "build" / "vo"

TARGETS = {
    "rust": {
        "heister": "Rust",
        "model": "npc_criminal_wild_1",
        "voice": "rb16",
        "bank": "char_rust",
        "pack": "Geralt_VO_over_Rust.7z",
        "picks": "voice_lines_vox/voices.csv",
        "picks_bank": "char_rust",
        "dedicated": "the primary Rust reference archive ships `char_rust` (1085 ids), but whether his heister "
                     "barks stream from it or from the shared bank is not documented anywhere",
    },
}

HEADER = ["slot_event_ids", "bank", "id", "vanilla_kind", "written", "target", "model",
          "dedicated_bank", "note"]


def load_picks(rel: str, bank: str | None = None) -> set[str]:
    """The Wwise event ids covered by takes in `rel` for `bank`."""
    path = ROOT / rel
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fields = reader.fieldnames or []
    if fields[:1] == ["heister"]:
        out: set[str] = set()
        for r in rows:
            if r.get("bank") == bank and r.get("take_index") and r["kind"] in ("id", "slot", "callout"):
                out |= event_set(r.get("event_ids", "")) | event_set(r.get("slot_event_ids", ""))
        return out
    out = set()
    for r in rows:
        if r.get("kind", "slot") == "slot":
            out |= event_set(r.get("event_ids", "")) | event_set(r.get("slot_event_ids", ""))
    return out


def write_shared(target: str) -> Path:
    cfg = TARGETS[target]
    picks = load_picks(cfg["picks"], cfg.get("picks_bank"))
    vorbis = hila.load_vorbis_ids()
    rows = []
    for hila_id, pool_key, also in hila.load_ids():
        sev = pool_key if event_set(pool_key) else ""
        covered = bool(event_set(sev) & picks)
        if hila_id in vorbis:
            note = "the vanilla bank streams this id as Wwise Vorbis; an ADPCM pack cannot write it"
            written = "false"
        elif covered:
            note = f"covered by the {cfg['heister']} takes (pack retired 2026-11-28, D89)"
            written = "true"
        else:
            note = f"no take for these events in the {cfg['heister']} set; left vanilla"
            written = "false"
        if also:
            note += f"; the id also answers {also}"
        rows.append({
            "slot_event_ids": sev,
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
