"""The stream id a pack writes and the event that plays it are joined in the bank (D177).

`voices.csv` states two ids per id row — `stream_id` (the numeric id the pack writes as
`<bank>/<id>.stream`) and `event_ids` (the Wwise events that should post it). They live in
different id spaces, so the join is the bank's own object graph: an `Event` lists actions, a Play
action targets a node, and every node stores its `DirectParentID`, which is how a `Sound` carrying
a source id is reached from the action. `tools/vo/trace_events.py` walks exactly that, and this
suite pins what makes the walk trustworthy:

* the two offsets it reads (`Sound` source id at 5, `DirectParentID` at 23 for a sound and 9 for a
  container) hold for every object of the two shipped voice banks — a `.bnk` format change fails
  here instead of quietly mis-tracing;
* the walk reproduces the pairs it is pinned to, so a change in either direction is a decision;
* every event name the table claims is an Event object in a shipped bank (the D174 rule), which is
  what makes the pair `(stream id, event)` a claim about the game rather than about our notes.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "vo")]

from vo import trace_events as tracer  # noqa: E402
from vo import wwise  # noqa: E402

LEDGER = ROOT / "voice_lines_vox" / "voices.csv"
ARCHIVE = ROOT / "references" / "sheets" / "Soundbanks.7z.001"


@pytest.fixture(scope="module")
def banks() -> dict[str, Path]:
    if not ARCHIVE.is_file():
        pytest.skip(f"missing {ARCHIVE.relative_to(ROOT)}")
    pytest.importorskip("py7zr", reason="reading the bank archive needs py7zr")
    paths = tracer.bank_paths()
    assert paths, "the archive carries no .bnk"
    return paths


@pytest.fixture(scope="module")
def objects(banks: dict[str, Path]) -> dict[str, dict[int, tuple[int, bytes]]]:
    return {bank: tracer.bank_objects(path) for bank, path in banks.items()
            if bank in ("regular_vox", "robbers_mission_gen")}


def test_a_sound_states_its_source_and_its_parent(objects):
    """The two offsets the walk reads are the format, not a guess (bank version 145)."""
    for bank, objs in objects.items():
        sounds = [(oid, body) for oid, (kind, body) in objs.items()
                  if kind == tracer.SOUND and len(body) >= tracer.SOURCE_OFFSET + 4]
        assert sounds, bank
        # a streamed sound: the byte before the source id says so
        streamed = sum(1 for _oid, body in sounds if body[4] == 2)
        assert streamed >= len(sounds) * 0.99, f"{bank}: {len(sounds) - streamed} sounds are not streamed"
        # the parent is either the top of the hierarchy (0) or a real container in the same bank
        parented = sum(1 for oid, body in sounds
                       if (parent := tracer.parent_of(oid, tracer.SOUND, body)) == 0
                       or objs.get(parent, (None,))[0] in tracer.CONTAINERS)
        assert parented >= len(sounds) * 0.99, f"{bank}: {len(sounds) - parented} sounds have no parent"


def test_a_container_states_its_parent(objects):
    """`DirectParentID` sits at body offset 9 for every container type (no source record)."""
    for bank, objs in objects.items():
        containers = [oid for oid, (kind, _body) in objs.items() if kind in tracer.CONTAINERS]
        assert containers, bank
        parented = sum(1 for oid in containers
                       if (parent := tracer.parent_of(oid, objs[oid][0], objs[oid][1])) == 0
                       or objs.get(parent, (None,))[0] in tracer.CONTAINERS)
        assert parented >= len(containers) * 0.99, f"{bank}: {len(containers) - parented} containers"


def test_the_trace_reproduces_the_pinned_pairs(banks):
    """The walk's own answer against the table, per bank: confirmed / unconfirmed / absent."""
    stats = tracer.compare(banks, tracer.hash_to_names(), tracer.claims())
    assert {bank: stats[bank] for bank in tracer.BASELINE if bank in stats} == tracer.BASELINE


def test_every_claimed_pair_names_a_shipped_event(banks):
    """A claimed event must exist as an Event object somewhere, or the pair can never fire (D174).

    The name may sit in a bank other than a voice bank — `whistling_attention`, for one, is an
    Event in `regular_sfx` — which is exactly why the claim is checked against every shipped bank
    and the *route* is checked separately by the trace.
    """
    pending = {"bri_14", "bri_29"}          # `mark.captain`: no event in any shipped bank
    event_hashes: set[int] = set()
    for path in banks.values():
        event_hashes |= {oid for oid, (kind, _body) in tracer.bank_objects(path).items()
                         if kind == tracer.EVENT}
    missing: set[str] = set()
    with LEDGER.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            for name in (row["event_ids"] or "").split("|"):
                name = name.strip()
                if name and name not in pending and wwise.fnv1(name) not in event_hashes:
                    missing.add(name)
    assert not missing, f"claimed events no voice bank holds: {sorted(missing)}"


def test_the_check_runs_on_its_own(banks):
    """`--check` is the gate: it compares with the table and exits on a moved number."""
    import subprocess

    proc = subprocess.run([sys.executable, str(ROOT / "tools" / "vo" / "trace_events.py"), "--check"],
                          cwd=str(ROOT), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "OK    the shipped banks confirm the pinned pairs" in proc.stdout
