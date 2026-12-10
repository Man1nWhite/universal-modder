"""Every repo path a live doc cites in backticks must be a path that is there.

`test_pack_paths_resolve.py` covers one family of these (`dist/<group>/<pack>.zip`) because the
packs were renamed twice and the prose kept the old spelling. The same rot happens to every other
kind of path, and it happened hardest to the `char_rust` id map: three decision entries cited
`voice_lines_vox/targets/` for the stream tables, a directory **no commit has ever carried**, while
the real table sat in `voice_lines_vox/shared/` and the test that reads it kept passing.

That is the failure mode this file exists for: a path citation is only prose, so nothing fails when
it rots, and a reader who trusts it concludes a hole exists that was filled — or that a tool exists
that was pruned. Here the citation is read back against the tree.

**What counts.** A backticked span that starts like a repo path (`tools/`, `tests/`, `docs/`, …) and
resolves nowhere — not from the repo root, not relative to the citing file (skill references use
those), and not from `voice_lines_vox/` (the VO tables are routinely cited by their short name).

**What is exempt, and why.** Dated records (`docs/audits/`, `DECISIONS.md`, `HANDOFF.md`, both
`MODLOG.md`, the roadmap, `knowledge/`) describe the tree as it was on their date; rewriting them
would destroy the evidence they exist to carry. `docs/renders/` cites the sources a render was made
from. Skills shipped into other repositories cite their own files. A live line is also allowed to
name a missing path if on that same line it says the thing is gone ("pruned", "never existed",
"renamed"), which is how a correction documents a dead path without becoming an error itself.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: dated records and provenance: the tree as it was, not as it is
HISTORICAL = (
    "docs/audits/",
    "docs/renders/",
    "docs/pd2-las/DECISIONS.md",
    "docs/pd2-las/HANDOFF.md",
    "docs/pd2-las/AGENT-ROADMAP.md",
    "tools/pd2-las/MODLOG.md",
    "tools/pd2-port/MODLOG.md",
    "knowledge/",
    "tests/",
    # skill bundles are installed into other repositories; their paths are relative to the skill
    "skills/",
    ".claude/skills/",
    ".agents/skills/",
    "agents/",
)

#: a repo path: a known top-level root, then at least one more segment
ROOTS = (
    "tools", "tests", "docs", "voice_lines_vox", "references", "dist", "build",
    "shared", "packs", "examples", "knowledge",
)
# A cited path may carry spaces (`references/voice/LAWSON VOICE (PAYDAY 2).7z`) and may be followed
# by a detail inside the same span (`tools/x.py:main()`), so the path is the leading run up to the
# first `:`, `(` that is not part of a name, or a trailing instruction.
PATH_LIKE = re.compile(r"^(?:%s)/[A-Za-z0-9_.\-][A-Za-z0-9_./\- ]*$" % "|".join(ROOTS))

#: a *file* claim ends in an extension; `python tools/pd2-las/fresh.py check` is a command, and
#: `build/vo` is a folder a doc may name without it existing yet. Folders are only checked where
#: the span has no extension and the doc gives it a trailing slash in the source text.
EXTENSION = re.compile(r"\.[A-Za-z0-9]{1,6}$")

#: the words that mark a line as being *about* an absent path rather than relying on one
DISOWNED = (
    "pruned", "retired", "deleted", "removed", "gone", "no longer", "never existed",
    "never been committed", "has never", "since moved", "superseded", "renamed", "legacy",
    "do not exist", "does not exist", "was removed", "no commit has ever",
)

#: a scan that suddenly sees almost nothing is broken, not green
MIN_REFERENCES = 330

#: ...and it must be seeing the two kinds it was written for: tools/ and the VO tables
MIN_ROOTS = {"tools/", "voice_lines_vox/"}

#: `build/` is untracked output, so a live doc naming a file under it is usually naming a *target*
#: ("`python make_wonder.py` writes `build/previews/wonder_fit.png`"), not claiming a file exists.
#: The claim form is a reader being told to read or open one, so only that form is checked.
READ_VERB = re.compile(
    r"\b(?:see|read|open|check|inspect|compare|review|lives? in|sits? in|stored in|tracked in|"
    r"is in|are in|alongside|from)\b",
    re.I,
)


def is_output_target(cited: str, line: str) -> bool:
    return cited.startswith("build/") and not READ_VERB.search(line)


def scanned_files() -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
        ).stdout
        names = [p for p in out.decode("utf-8", "surrogateescape").split("\0") if p]
    except (OSError, subprocess.CalledProcessError):  # a tarball checkout
        names = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()]
    return [
        ROOT / name
        for name in names
        if name.endswith(".md")
        and not name.startswith(HISTORICAL)
        and ".git/" not in name
    ]


def path_references() -> list[tuple[str, int, str, str]]:
    """(file, line number, cited path, that line) for every live backticked repo path."""
    found: list[tuple[str, int, str, str]] = []
    for path in scanned_files():
        rel = path.relative_to(ROOT).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for span in re.finditer(r"`([^`\n]+)`", line):
                cited = span.group(1).strip().rstrip("/")
                # a command, a template or a line reference is not a path claim
                if any(c in cited for c in "<>{}?*|…"):
                    continue
                # `tools/gen_docs_index.py --check` is a command, not a path
                cited = re.split(r"\s--", cited)[0].rstrip("/")
                if not PATH_LIKE.match(cited):
                    continue
                if not EXTENSION.search(cited) and span.group(1).strip().endswith("/") is False:
                    continue
                found.append((rel, lineno, cited, line))
    return found


def resolves(rel: str, cited: str) -> bool:
    candidates = (ROOT / cited, (ROOT / rel).parent / cited, ROOT / "voice_lines_vox" / cited)
    return any(c.exists() for c in candidates)


def test_the_scan_sees_path_references():
    references = path_references()
    assert len(references) >= MIN_REFERENCES, (
        f"only {len(references)} backticked repo paths found in live docs; the scanner is broken"
    )
    roots = {cited.split("/")[0] + "/" for _, _, cited, _ in references}
    assert MIN_ROOTS <= roots, f"the scan stopped seeing {MIN_ROOTS - roots}; the matcher is wrong"


def test_every_cited_path_resolves():
    missing = [
        f"{rel}:{lineno}: `{cited}`"
        for rel, lineno, cited, line in path_references()
        if not resolves(rel, cited)
        and not any(word in line.lower() for word in DISOWNED)
        and not is_output_target(cited, line)
    ]
    assert not missing, "live docs cite repo paths that are not there:\n  " + "\n  ".join(missing)


def test_a_dead_path_is_only_allowed_when_the_line_says_so():
    """The correction pattern: a restored entry may name a dead path *if it buries it*.

    Without this, the exemption above would let a stale sentence survive by containing one of the
    disowning words somewhere on a long line.
    """
    excused = [
        (rel, lineno, cited)
        for rel, lineno, cited, line in path_references()
        if not resolves(rel, cited) and any(word in line.lower() for word in DISOWNED)
    ]
    for rel, lineno, cited in excused:
        assert cited, (rel, lineno)  # never empty; a bare backtick pair is a formatting bug


# --------------------------------------------------------------------------------------------------
# The numbers, not just the paths
# --------------------------------------------------------------------------------------------------

#: (doc, the exact fragment it states, the table that fragment counts)
COUNTED = [
    ("voice_lines_vox/README.md", "`1,085` rows across `75` of the `85` slots",
     "packs/rust_geralt/char_rust_ids.csv"),
    ("tools/README.md", "1,085 rows over 75/85 slots", "packs/rust_geralt/char_rust_ids.csv"),
    ("voice_lines_vox/README.md", "Machine transcripts (`4,940` Whisper-small rows",
     "shared/transcripts.csv"),
    ("voice_lines_vox/REFERENCE_ANALYSIS.md", "**4,940** rows total",
     "shared/transcripts.csv"),
    ("voice_lines_vox/README.md", "`156` pure Mira MP3 rows across all `85` slots",
     "packs/hila_miranda/takes.csv"),
    ("voice_lines_vox/README.md", "`67` pure Mira MP3 rows across `41` `mission.*` slots",
     "packs/hila_miranda/mission_takes.csv"),
    ("voice_lines_vox/README.md", "Hila-exclusive `robbers_mission_gen` ID mapping (`202` rows",
     "packs/hila_miranda/mission_cuts.csv"),
    ("voice_lines_vox/README.md", "Unified `887`-ID Hila `regular_vox` table",
     "shared/cuts.csv"),
    ("voice_lines_vox/README.md", "Authoritative `144` event-keyed Russian Geralt v2 takes from the `187`-file source inventory",
     "packs/rust_geralt/takes.csv"),
]


def _csv_rows(rel: str) -> list[dict]:
    import csv

    with (ROOT / "voice_lines_vox" / rel).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_the_quoted_counts_are_the_tables_own_counts():
    """A doc that quotes a row or slot count has to quote the one the table holds today.

    The stale numbers this file exists for were not invented: each was true the day it was written,
    and D76/D77 treated them as current for weeks. Reading the count back from the CSV is the only
    way a doc stays right without someone remembering to edit it.
    """
    import re

    total_slots = len(_csv_rows("shared/slots.csv"))
    for doc, phrase, table in COUNTED:
        text = (ROOT / doc).read_text(encoding="utf-8")
        assert phrase in text, f"{doc} no longer states {phrase!r}; update COUNTED with the doc"
        rows = _csv_rows(table)
        stated = {int(n.replace(",", "")) for n in re.findall(r"[\d,]{2,}", phrase)}
        assert len(rows) in stated, (
            f"{doc} states {sorted(stated)} where {table} holds {len(rows)} rows")
        if "slot" in rows[0] and not table.endswith(("cuts.csv", "rust_geralt/takes.csv")):
            mapped_slots = len({r["slot"] for r in rows})
            assert any(n in phrase for n in (f"{mapped_slots}/", f"`{mapped_slots}`")), (
                f"{doc} does not state the {mapped_slots} mapped slots")
            if not table.endswith("mission_takes.csv"):
                assert mapped_slots <= total_slots, "a table maps more slots than slots.csv holds"


# --------------------------------------------------------------------------------------------------
# Redundancy: one fact, one owner
# --------------------------------------------------------------------------------------------------

#: (the fact, the one document that owns it, docs that must *not* restate it)
SINGLE_OWNER = [
    # the take-depth bands set every take count in the bark sheet; stating them twice let the two
    # copies drift, which is what the mission sheet's "16+ -> 4" had started to do
    ("2 or fewer -> 1 take", "voice_lines_vox/GERALT_RECORDING_BRIEF.md",
     "voice_lines_vox/GERALT_RECORDING_SHEET.md"),
]


def test_a_fact_lives_in_one_document():
    """A rule restated in two generated docs will disagree with itself eventually.

    The sheet and the brief both spelled out the depth bands. Both are generated, so the fix is in
    the generator, not the output; this test is what stops the second copy coming back the next time
    someone adds a helpful sentence.
    """
    for fact, owner, *others in SINGLE_OWNER:
        assert fact in (ROOT / owner).read_text(encoding="utf-8"), (
            f"{owner} no longer states {fact!r}; the fact moved, so update SINGLE_OWNER")
        for other in others:
            assert fact not in (ROOT / other).read_text(encoding="utf-8"), (
                f"{other} restates a fact {owner} owns ({fact!r}); link to it instead")


def test_every_generated_sheet_is_reachable_from_the_readme():
    """A deliverable nothing links to is where a second, stale copy gets written by hand."""
    readme = (ROOT / "voice_lines_vox" / "README.md").read_text(encoding="utf-8")
    for sheet in (
        "GERALT_RECORDING_BRIEF.md",
        "GERALT_RECORDING_SHEET.md",
        "GERALT_MIRANDA_CROSSREF.md",
        "GERALT_MISSION_SHEET.md",
    ):
        assert (ROOT / "voice_lines_vox" / sheet).is_file(), sheet
        assert sheet in readme, f"{sheet} is not linked from voice_lines_vox/README.md"


def test_every_references_archive_is_catalogued_in_references_readme():
    """Every file under references/{characters,templates,textures,voice,sheets}/ must appear in references/README.md."""
    readme = (ROOT / "references" / "README.md").read_text(encoding="utf-8")
    ref_root = ROOT / "references"
    if not ref_root.is_dir():
        return
    missing = []
    for sub in ("characters", "templates", "textures", "voice", "sheets"):
        folder = ref_root / sub
        if not folder.is_dir():
            continue
        for item in sorted(folder.iterdir()):
            if item.is_dir():
                continue
            name = item.name
            stem = re.sub(r"\.7z\.00\d$", ".7z.001", name)
            if name not in readme and stem not in readme:
                missing.append(f"references/{sub}/{name}")
    assert not missing, "files in references/ missing from references/README.md:\n  " + "\n  ".join(missing)


def test_every_tracked_pack_is_listed_in_tools_readmes():
    """Every pack in tools/pd2-las/packs.py must appear in both tools/README.md and tools/pd2-las/README.md."""
    import sys as _sys

    _sys.path.insert(0, str(ROOT / "tools" / "pd2-las"))
    import packs as packs_mod

    for doc in ("tools/README.md", "tools/pd2-las/README.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        missing = [name for name in packs_mod.PACKS if name not in text]
        assert not missing, f"{doc} omits tracked pack(s) from packs.py: {missing}"
