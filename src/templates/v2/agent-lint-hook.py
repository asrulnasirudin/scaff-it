#!/usr/bin/env python3
"""Lint after edit: checks the files an AI tool has just changed and reports problems back to it.

AI tools call it after an edit:     python .agent/lint_hook.py hook   (tool call JSON on stdin)
Try a file yourself:                python .agent/lint_hook.py check PATH

Python files are checked with Ruff, from .venv-lint, .venv or this computer. JavaScript and
TypeScript files are checked with the ESLint installed in this project's node_modules.
Exit code 2 means problems were found; they are listed on stderr, which AI tools show to the agent.
Anything else exits 0: a missing, slow or broken linter never gets in the way of the work.

It never fixes, installs or downloads anything. It skips secret files, private data folders and
files outside the project. ESLint runs the project's eslint.config file, which is code, so use
this only in projects you trust. Standard library only.
"""
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTHON = {".py", ".pyi"}
SCRIPT = {".js", ".cjs", ".mjs", ".jsx", ".ts", ".cts", ".mts", ".tsx"}
TIMEOUT = 25  # seconds for each linter; the AI tools stop the whole hook after 60
MAX_LINES = 40
MAX_CHARS = 6000
PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update) File: (.+)$|^\*\*\* Move to: (.+)$", re.M)


def load_policy(root=ROOT):
    try:
        security = json.loads((root / ".project.json").read_text(encoding="utf-8")).get("security", {})
    except (OSError, ValueError, AttributeError):
        security = {}
    return {"secret": [p for p in security.get("secret_patterns", []) if not p.startswith("!")],
            "private": [p.strip("/") for p in security.get("private_paths", [])]}


def is_off_limits(rel, policy):
    """True for secret files (gitignore-style patterns) and private data folders."""
    rel = rel.casefold()
    parts = rel.split("/")
    for pattern in (p.casefold() for p in policy["secret"]):
        if pattern.endswith("/"):
            hit = any(fnmatch.fnmatchcase(part, pattern.rstrip("/")) for part in parts[:-1])
        elif "/" in pattern.strip("/"):
            hit = fnmatch.fnmatchcase(rel, pattern.strip("/"))
        else:
            hit = fnmatch.fnmatchcase(parts[-1], pattern)
        if hit:
            return True
    return any(rel == p or rel.startswith(p + "/") for p in (p.casefold() for p in policy["private"]))


def edited_paths(event):
    """Paths named by one edit, as sent by an AI tool's post-tool hook."""
    data = event.get("tool_input")
    if not isinstance(data, dict):
        return []
    if event.get("tool_name") == "apply_patch":
        return [(a or b).strip() for a, b in PATCH_FILE.findall(str(data.get("command") or ""))]
    path = data.get("file_path")
    return [path] if isinstance(path, str) else []


def lintable(paths, policy, base=None, root=ROOT):
    """Existing project files worth checking, without duplicates, secrets or private data."""
    found = []
    for path in paths:
        try:
            real = (Path(base or root) / path).resolve()
            rel = real.relative_to(root).as_posix()
            usable = real.is_file()
        except (OSError, ValueError):
            continue
        if usable and real.suffix.lower() in PYTHON | SCRIPT and real not in found and not is_off_limits(rel, policy):
            found.append(real)
    return found


def on_computer(name, root=ROOT):
    """A program installed on this computer; never one lying in the project folder."""
    found = shutil.which(name)
    if not found or root in Path(found).resolve().parents:
        return None
    return found


def ruff_command(root=ROOT):
    folder, name = ("Scripts", "ruff.exe") if os.name == "nt" else ("bin", "ruff")
    places = [root / ".venv-lint" / folder / name, root / ".venv" / folder / name,
              Path(sysconfig.get_path("scripts")) / name]
    ruff = next((str(p) for p in places if p.is_file()), None) or on_computer("ruff", root)
    # --no-fix: a project's Ruff settings may turn fixes on. --force-exclude: keep its exclusions.
    return [ruff, "check", "--no-fix", "--no-cache", "--force-exclude", "--output-format", "concise",
            "--"] if ruff else None


def eslint_command(root=ROOT):
    script = root / "node_modules" / "eslint" / "bin" / "eslint.js"
    if not script.is_file() or not any(root.glob("eslint.config.*")):
        return None
    # Start ESLint through node, not its .cmd file: cmd.exe would interpret characters in file names.
    node = on_computer("node", root)
    return [node, str(script), "--no-color", "--no-warn-ignored", "--"] if node else None


def run(command, files, root=ROOT):
    """Return (problems, note); at most one of them is set."""
    env = {k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "CLICOLOR_FORCE")}
    try:
        done = subprocess.run(command + [str(f) for f in files], cwd=root, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, f"took longer than {TIMEOUT} seconds"
    except OSError as exc:
        return None, f"could not start ({exc})"
    if done.returncode == 0:
        return None, None
    if done.returncode == 1 and done.stdout.strip():
        return done.stdout.strip(), None
    detail = (done.stderr.strip() or done.stdout.strip() or f"exit code {done.returncode}").splitlines()
    line = next((text for text in detail if "error" in text.casefold()), detail[0]).strip()
    return None, f"could not check the files ({line[:200]})"


def shorten(text):
    lines = text.splitlines()
    short = "\n".join(lines[:MAX_LINES])[:MAX_CHARS]
    return short if short == "\n".join(lines) else short + "\n... more problems not shown."


def lint(files, root=ROOT):
    """Return (problems, notes, missing) for the given files."""
    problems, notes, missing = [], [], []
    for name, suffixes, find in (("Ruff", PYTHON, ruff_command), ("ESLint", SCRIPT, eslint_command)):
        chosen = [f for f in files if f.suffix.lower() in suffixes]
        if not chosen:
            continue
        command = find(root)
        if command is None:
            missing.append(f"{name} is not set up for this project, so the edit was not checked.")
            continue
        found, note = run(command, chosen, root)
        if found:
            problems.append(f"{name}:\n{shorten(found)}")
        if note:
            notes.append(f"{name} {note}, so the edit was not checked.")
    return problems, notes, missing


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if args[:1] == ["check"] and len(args) == 2:
        files = lintable([args[1]], load_policy(), Path.cwd())
        if not files:
            print(f"SKIP  {args[1]}: not a Python, JavaScript or TypeScript file that may be checked here.")
            return 0
        problems, notes, missing = lint(files)
        for line in notes + missing:
            print(f"SKIP  {line}")
        for text in problems:
            print(text)
        if not problems + notes + missing:
            print(f"OK    {args[1]} (no problems, or excluded by the lint settings)")
        return 2 if problems else 0
    if args != ["hook"]:
        print(__doc__.strip(), file=sys.stderr)
        return 0
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace") or "{}")
    except ValueError:
        event = None
    if not isinstance(event, dict):
        print("lint: could not read the tool call; skipped.", file=sys.stderr)
        return 0
    base = event.get("cwd") if isinstance(event.get("cwd"), str) else None
    problems, notes, missing = lint(lintable(edited_paths(event), load_policy(), base))
    if problems:
        # Codex shows this instead of the edit's own result, so say first that the edit worked.
        print("The edit was saved. The project's code checks (.agent/lint_hook.py) found problems in the edited files.\n"
              "Fix those your change caused, in the code: do not add disable comments or change the lint settings.\n"
              "If you are part-way through a change, finish it first. Mention older problems instead of fixing them.\n\n"
              + "\n\n".join(problems + notes), file=sys.stderr)
        return 2
    if notes:
        print(json.dumps({"systemMessage": "Code checks after edit: " + " ".join(notes)}))
    elif missing:
        print("lint: " + " ".join(missing), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
