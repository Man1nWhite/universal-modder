"""Old data is not evidence: the retired slot vocabulary may not reappear anywhere.

`AGENTS.md` answers VO questions from the tables — `voice_lines_vox/voices.csv`, `make -sC
tools/pd2-las status`, `green` — because comments, pull-request bodies and git history keep
repeating names the table no longer has. The table now keys every pool by its cut line and every
group by its `geralt_*` / `mira_*` id; the dotted pool names below were the vocabulary of the
slot map that routing replaced, and the two `bri_*` names were cleared from `event_ids` because
no shipped bank holds them.

This suite scans every tracked text file for those names and fails while one is quoted, so the
next agent reads the table instead of searching history. The list lives only here: explaining a
decision by naming a retired pool is exactly what this stops.
"""

from __future__ import annotations

import csv
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: the retired vocabulary: every pool name the slot map used, plus the two event names no
#: shipped bank held (cleared from `voices.csv` with their glosses).
RETIRED: frozenset[str] = frozenset(
    """ack.copy ammo.low assault.incoming assault.ready assault.retreat
    call_teammate.hey_you call_teammate.hila call_teammate.hoxton call_teammate.rust
    callout.computer_done caution.wait caution.watch civ.dontmove civ.down civ.nophone
    civ.talk civ.ties civ.watch cop.cuffs cop.drop cop.hands cop.kneel cuffed.pick
    curse.shit curse.slow downed.need_help downed.want_fight drop.ammo drop.body drop.fak
    drop.medic hurt.hit hurt.medic inspire.faster inspire.get_up inspire.move inspire.run
    kill.cloaker kill.dozer kill.medic kill.shield kill.sniper kill.taser loot.secured
    mark.camera mark.captain mark.cloaker mark.dozer mark.generic mark.guard mark.medic
    mark.shield mark.sniper mark.taser mark.turret mask.go mission.swat_van move.coming
    move.down move.follow move.generic move.go move.hold move.in move.left move.on_me
    move.over_there move.right move.this_way move.up move.wrong_way nade.general
    nade.grenade nade.smoke nade.tear pager.clear pager.cover revive.critical revive.hold
    revived.thanks spot.generic spot.place tech.comp tech.drill_jam tech.drilling tech.fix
    tech.generic win.generic bri_14 bri_29""".split()
)

#: the pattern every scan uses: a retired name as its own word, not inside a longer one
PATTERN = re.compile(
    r"(?<![\w.])(" + "|".join(re.escape(name) for name in sorted(RETIRED, key=len, reverse=True)) + r")(?![\w])"
)

#: payloads the vocabulary cannot live in
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ogg", ".mp3", ".wav", ".flac", ".7z", ".001",
    ".zip", ".blend", ".glb", ".dae", ".model", ".bnk", ".pyc", ".dll", ".exe", ".so", ".ps",
    ".ttf", ".woff", ".jar", ".class", ".pack", ".dat", ".bin",
}

#: this file holds the list on purpose; everything else is scanned
SELF = Path(__file__).resolve().relative_to(REPO).as_posix()


def _tracked() -> list[str]:
    """Tracked plus new-unignored text files, the same set `test_agent_docs` reads."""
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO, capture_output=True, check=True,
    ).stdout.decode().split("\0")
    return sorted(rel for rel in out if rel and (REPO / rel).exists())


def _read(rel: str) -> str | None:
    path = REPO / rel
    if path.suffix.lower() in BINARY_SUFFIXES:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def test_no_retired_name_is_quoted_in_a_tracked_file():
    """A comment, a doc or a test that names a retired pool sends the next agent to history."""
    offenders = []
    for rel in _tracked():
        if rel == SELF:
            continue
        text = _read(rel)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            hit = PATTERN.search(line)
            if hit:
                offenders.append(f"{rel}:{number}: {hit.group(1)}  {line.strip()[:120]}")
    assert not offenders, (
        "retired slot vocabulary quoted outside this test — read `voice_lines_vox/voices.csv` "
        "for the live pool (cut line) and group (`geralt_*` / `mira_*`) names:\n  "
        + "\n  ".join(offenders)
    )


def test_the_table_cites_no_retired_name():
    """The routing columns of the one VO table hold live names only."""
    path = REPO / "voice_lines_vox" / "voices.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    offenders = []
    for number, row in enumerate(rows, 2):
        for column in ("event_ids", "intent_gloss", "cut_line", "group_id"):
            hit = PATTERN.search(row.get(column) or "")
            if hit:
                offenders.append(f"row {number} {column}: {hit.group(1)}")
    assert not offenders, (
        "voices.csv carries a retired name; the table is the source of truth, so fix the row:\n  "
        + "\n  ".join(offenders)
    )


def test_the_list_is_the_whole_vocabulary():
    """The ban list cannot quietly shrink: every name the retired map knew is still here."""
    assert len(RETIRED) == 90, f"RETIRED has {len(RETIRED)} names, expected 90"
    assert {"mark.captain", "bri_14", "bri_29", "move.up", "move.right", "tech.generic",
            "move.generic", "assault.ready", "tech.comp", "move.this_way",
            "cop.hands", "cop.drop", "cop.cuffs"} <= RETIRED
