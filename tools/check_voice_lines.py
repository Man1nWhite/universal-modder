#!/usr/bin/env python3
"""One-command quality gate for voice_lines_vox/.

Runs the structural ledger validator, the intent-token check, the mission-line reading, the two
generated-table freshness checks (the intent audit and the readable voice database) and, when pytest
is installed, the VO pytest suite. Exits non-zero on any failure.

    python3 tools/check_voice_lines.py
    python3 tools/check_voice_lines.py --no-pytest   # ledgers + generated tables only
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOX = ROOT / "voice_lines_vox"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "pd2-las")]

from vo.ledger import ALL_HEISTERS, read_ledger, validate_rows  # noqa: E402


def check_ledgers() -> int:
    total_rows = 0
    problems = 0
    for h in ALL_HEISTERS:
        path = VOX / f"big_table_{h.lower()}.csv"
        try:
            rows = read_ledger(path)
        except SystemExit as e:
            print(f"FAIL  {path.name}: {e}")
            problems += 1
            continue
        errs = validate_rows(rows, name=path.name)
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errs.append("UTF-8 BOM")
        if b"\r" in raw:
            errs.append("contains CR/CRLF line endings")
        if raw and not raw.endswith(b"\n"):
            errs.append("missing trailing newline")
        total_rows += len(rows)
        if errs:
            problems += 1
            print(f"FAIL  {path.name}: {len(errs)} error(s)")
            for e in errs[:20]:
                print(f"  - {e}")
            if len(errs) > 20:
                print(f"  ... and {len(errs) - 20} more")
        else:
            print(f"OK    {path.name} ({len(rows)} rows)")
    if problems:
        print(f"ledger validation: {problems} file(s) failed ({total_rows} rows checked)")
        return 1
    print(f"ledger validation: {len(ALL_HEISTERS)} files OK ({total_rows} rows)")
    return 0


def check_mission_lines() -> int:
    """The mission bank's lines still answer the positions the reading gives them (D162)."""
    cmd = [sys.executable, str(ROOT / "tools" / "classify_mission_lines.py"), "--check"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        print(f"OK    mission lines ({out or 'the ledgers match the reading'})")
        return 0
    print(f"FAIL  mission lines (exit {proc.returncode})")
    if out:
        for line in out.splitlines()[:20]:
            print(f"  {line}")
    return 1


def check_intent_audit() -> int:
    cmd = [sys.executable, str(ROOT / "tools" / "audit_intents.py"), "--check"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        print(f"OK    intent_audit ({out or 'up to date'})")
        return 0
    print(f"FAIL  intent_audit (exit {proc.returncode})")
    if out:
        for line in out.splitlines()[:20]:
            print(f"  {line}")
    return 1


def check_intent_tokens() -> int:
    """Every ledger row carries a token; a row with no category carries `unclassified` (D161)."""
    cmd = [sys.executable, str(ROOT / "tools" / "fill_unclassified.py"), "--check"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        print(f"OK    intent tokens ({out or 'every row carries a token'})")
        return 0
    print(f"FAIL  intent tokens (exit {proc.returncode})")
    if out:
        for line in out.splitlines()[:20]:
            print(f"  {line}")
    return 1


def check_voices_db() -> int:
    cmd = [sys.executable, str(ROOT / "tools" / "build_voices_db.py"), "--check"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        print(f"OK    voices ({out or 'up to date'})")
        return 0
    print(f"FAIL  voices (exit {proc.returncode})")
    if out:
        for line in out.splitlines()[:20]:
            print(f"  {line}")
    return 1


def check_pytest(pytest_args: list[str]) -> int:
    cmd = [sys.executable, "-m", "pytest", "tests/test_big_table.py",
           "tests/test_intent_vocabulary.py", "tests/test_vo_schema.py",
           "tests/test_voices_db.py", *pytest_args]
    print(f"run   {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--no-pytest", action="store_true", help="skip the VO pytest suite")
    args = p.parse_args(argv)

    rc = 0
    print("== ledger validation ==")
    rc |= check_ledgers()
    print("\n== intent tokens ==")
    rc |= check_intent_tokens()
    print("\n== mission lines ==")
    rc |= check_mission_lines()
    print("\n== intent audit ==")
    rc |= check_intent_audit()
    print("\n== voice database ==")
    rc |= check_voices_db()

    if args.no_pytest:
        print("\n== pytest ==\nskip  (--no-pytest)")
    else:
        probe = subprocess.run([sys.executable, "-m", "pytest", "--version"],
                               cwd=str(ROOT), capture_output=True, text=True)
        if probe.returncode == 0:
            print("\n== pytest ==")
            rc |= check_pytest([])
        else:
            print("\n== pytest ==\nskip  (pytest not installed)")

    print("\n== result ==")
    if rc == 0:
        print("PASS  voice_lines_vox quality checks")
    else:
        print("FAIL  voice_lines_vox quality checks")
    return 1 if rc else 0


if __name__ == "__main__":
    raise SystemExit(main())
