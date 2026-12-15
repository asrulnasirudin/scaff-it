#!/usr/bin/env python3
"""Run every project check in order and print one summary. Run:  python .agent/verify.py

Runs the project's check commands (from AGENTS.md), then the readiness check and the
repository safety check. A check whose tool is not installed is reported as SKIP with a
hint, never as a pass. Exit code 1 if any check fails. Installs nothing; standard library only.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMANDS = ['python -m ruff check .', 'python -m unittest discover -s tests']
MISSING = ("No module named", "is not recognized as", "command not found")
NO_TESTS = ("Ran 0 tests", "NO TESTS RAN", "no tests ran")


def run(command):
    words = command.split()
    if words and words[0] in ("python", "python3"):
        # Use this interpreter, so the checks run with the same Python as this script.
        args, shell = [sys.executable] + words[1:], False
    else:
        args, shell = command, True
    try:
        result = subprocess.run(args, shell=shell, cwd=ROOT, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
    except OSError as exc:
        return "SKIP", str(exc)
    output = (result.stdout + result.stderr).strip()
    if any(m in output[-400:] for m in NO_TESTS):
        return "SKIP", "no tests yet; a check with nothing to run has not passed"
    if result.returncode == 0:
        return "PASS", output
    if result.returncode in (127, 9009) or any(m in output[-400:] for m in MISSING):
        return "SKIP", "tool not installed; see the commented install command in AGENTS.md"
    return "FAIL", output


def main():
    steps = [(c, c) for c in COMMANDS]
    steps += [("readiness", "python .agent/check.py"), ("safety", "python .agent/safety_check.py")]
    results = []
    for label, command in steps:
        status, output = run(command)
        results.append((status, label))
        print(f"{status:<5} {label}")
        if status != "PASS" and output:
            print("      " + "\n      ".join(output.splitlines()[-15:]))
    failed = [label for status, label in results if status == "FAIL"]
    skipped = [label for status, label in results if status == "SKIP"]
    print(f"\n{len(results) - len(failed) - len(skipped)} passed, {len(failed)} failed, {len(skipped)} skipped.")
    if skipped:
        print("Skipped checks did not run; do not report them as passing.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
