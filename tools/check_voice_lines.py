#!/usr/bin/env python3
"""One-command quality gate for voice_lines_vox/.

Runs the structural ledger validator, the intent-token check, the mission-line reading, the
intent-audit freshness check and (when pytest is installed) the VO pytest suite. Exits
non-zero on any failure.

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

from vo.ledger import (DETAILS_NAME, file_hygiene, read_ledger,  # noqa: E402
                       validate_rows, voices_path)


def check_ledgers() -> int:
    path = voices_path(VOX)
    try:
        rows = read_ledger(path)
    except SystemExit as e:
        print(f"FAIL  {path.name}: {e}")
        return 1
    errs = validate_rows(rows, name=path.name)
    file_hygiene(path, errs)
    details = path.with_name(DETAILS_NAME)
    if details.is_file():
        file_hygiene(details, errs)
    if errs:
        print(f"FAIL  {path.name}: {len(errs)} error(s)")
        for e in errs[:20]:
            print(f"  - {e}")
        if len(errs) > 20:
            print(f"  ... and {len(errs) - 20} more")
        return 1
    print(f"OK    {path.name} + {DETAILS_NAME} ({len(rows)} rows)")
    return 0


def _stage(label: str, *argv: str) -> int:
    """Run one generated-table gate as a subprocess and report it on one line."""
    cmd = [sys.executable, str(ROOT / "tools" / argv[0]), *argv[1:]]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode == 0:
        print(f"OK    {label} ({out or 'up to date'})")
        return 0
    print(f"FAIL  {label} (exit {proc.returncode})")
    if out:
        for line in out.splitlines()[:20]:
            print(f"  {line}")
    return 1


def check_intent_audit() -> int:
    return _stage("intent_audit", "audit_intents.py", "--check")


def check_pytest(pytest_args: list[str]) -> int:
    cmd = [sys.executable, "-m", "pytest", "tests/test_vo_tables.py",
           "tests/test_intent_vocabulary.py", "tests/test_vo_schema.py", *pytest_args]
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
    rc |= _stage("intent tokens", "fill_unclassified.py", "--check")
    print("\n== mission lines ==")
    rc |= _stage("mission lines", "classify_mission_lines.py", "--check")
    print("\n== intent audit ==")
    rc |= check_intent_audit()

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
