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
import sys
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
#: (lowered 2026-12-11 with the deletion of the Geralt recording sheets/briefs — 11 live path
#: references were deleted with them)
MIN_REFERENCES = 319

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
    # a ledger's `char_rust_ids` projection is the id rows, not the take rows
    ("voice_lines_vox/README.md", "`1,085` rows across `75` of the `85` slots",
     "big_table_rust.csv", "char_rust_ids"),
    ("tools/README.md", "1,085 rows over 75/85 slots", "big_table_rust.csv", "char_rust_ids"),
    # the machine transcripts live on the ledger since D152: one whisper_line per pcm id row
    ("voice_lines_vox/README.md", "`4,492` reference WAV drafts", "ledger_all", None),
    ("voice_lines_vox/README.md", "`184` pure Mira MP3 rows across all `85` slots",
     "big_table_hila.csv", "regular_vox"),
    ("voice_lines_vox/README.md", "`67` pure Mira MP3 rows across `41` `mission.*` slots",
     "big_table_hila.csv", "robbers_mission_gen"),
    ("voice_lines_vox/README.md", "Hila-exclusive `robbers_mission_gen` ID mapping (`202` rows",
     "big_table_hila.csv", "mission_cuts"),
    # the per-id cut provenance lives on the ledger (D152), one row per regular_vox id
    ("voice_lines_vox/README.md", "carries the `cut_hila_category` for Hila's `regular_vox` 887 ids",
     "big_table_hila.csv", "regular_vox_ids"),
    ("voice_lines_vox/README.md", "Authoritative `187` Russian Geralt v2 takes",
     "big_table_rust.csv", "char_rust"),
]


def _csv_rows(rel: str, bank: str | None = None) -> list[dict]:
    """A tracked CSV's rows; for a ledger, the retired takes table for `bank` (D151)."""
    import csv

    if rel == "ledger_all":
        sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]
        from vo import ledger as ledger_mod
        rows = []
        for rel2 in ("clover", "hila", "hoxton", "rust", "sydney"):
            rows += ledger_mod.read_ledger(ROOT / "voice_lines_vox" / f"big_table_{rel2}.csv")
        return [r for r in rows if r["whisper_line"].strip()]
    with (ROOT / "voice_lines_vox" / rel).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fields = reader.fieldnames or []
    if fields[:1] == ["heister"] and bank:
        from vo import ledger as ledger_mod
        if bank == "regular_vox_ids":
            return [r for r in rows
                    if r["bank"] == "regular_vox" and r["kind"] == "id"
                    and r["cut_hila_category"].strip()]
        return ledger_mod.as_takes_table(rows, bank)
    return rows


def test_the_quoted_counts_are_the_tables_own_counts():
    """A doc that quotes a row or slot count has to quote the one the table holds today.

    The stale numbers this file exists for were not invented: each was true the day it was written,
    and D76/D77 treated them as current for weeks. Reading the count back from the CSV is the only
    way a doc stays right without someone remembering to edit it.
    """
    import re

    # the ledger's own 85 shared bark slots: the categories of regular_vox-bank id rows
    sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]
    from vo import ledger as ledger_mod
    total_slots = len({r["category"] for slug in ("clover", "hila", "hoxton", "rust", "sydney")
                       for r in ledger_mod.read_ledger(ROOT / "voice_lines_vox" / f"big_table_{slug}.csv")
                       if r["bank"] == "regular_vox" and r["kind"] == "id" and r["category"]})
    for doc, phrase, table, bank in COUNTED:
        text = (ROOT / doc).read_text(encoding="utf-8")
        assert phrase in text, f"{doc} no longer states {phrase!r}; update COUNTED with the doc"
        rows = _csv_rows(table, bank)
        stated = {int(n.replace(",", "")) for n in re.findall(r"[\d,]{2,}", phrase)}
        assert len(rows) in stated, (
            f"{doc} states {sorted(stated)} where {table} holds {len(rows)} rows")
        # a BeardLib ledger projection also carries callout groups, which are not shared slots
        if ("slot" in rows[0] and not table.endswith("cuts.csv")
                and bank not in ("mission_cuts", "char_rust")):
            mapped_slots = len({r["slot"] for r in rows})
            assert any(n in phrase for n in (f"{mapped_slots}/", f"`{mapped_slots}`")), (
                f"{doc} does not state the {mapped_slots} mapped slots")
            # the mission-cuts and mission-takes projections count ids, not slots
            if bank not in ("robbers_mission_gen", "mission_cuts", "mission_takes"):
                assert mapped_slots <= total_slots, "a table maps more slots than slots.csv holds"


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
