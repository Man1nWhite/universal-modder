"""``voice_src/`` mirrors the three VO packs' source archives member-for-member.

The extraction (`tools/extract_voice_src.py`) exists so a take can be pruned with `git rm`
instead of by editing an archive: delete the file, then drop its ledger row and repack. This
test is what makes the deletion a decision — it fails while the archive still holds a file
`voice_src/` lost (or while `voice_src/` carries a file no archive member matches) and names
the path, so nothing disappears quietly.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]

from extract_voice_src import ARCHIVES, AUDIO, DEST, VOICE, list_audio, stem  # noqa: E402

#: every audio member across the mapped archives; bumps when an archive gains a take
TOTAL = 770


def test_voice_src_mirrors_its_archives():
    checked = 0
    for char, archives in ARCHIVES.items():
        for name, encoding in archives:
            members = list_audio(VOICE / name, encoding)
            assert members, f"{name}: no audio members"
            root = DEST / char / stem(name)
            present = {p.relative_to(root).as_posix() for p in root.rglob("*")
                       if p.is_file() and p.suffix.lower() in AUDIO}
            missing = sorted(set(members) - present)
            assert not missing, (
                f"{char}/{stem(name)}: voice_src lost {len(missing)} file(s) the archive still "
                f"holds — prune references/voice/{name} and the ledger row too, or restore "
                f"voice_src: {missing[:5]}")
            extra = sorted(present - set(members))
            assert not extra, (
                f"{char}/{stem(name)}: voice_src holds files no archive member matches — "
                f"re-extract or add them to the archive: {extra[:5]}")
            checked += len(members)
    assert checked == TOTAL, f"the mapped archives now carry {checked} audio files, not {TOTAL}"
