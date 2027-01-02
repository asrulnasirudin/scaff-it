#!/usr/bin/env python3
"""AI tool guard: one rule checker shared by every AI coding tool's hooks.

AI tools call it before a tool runs:     python .agent/guard.py hook   (tool call JSON on stdin)
Try a path yourself:                     python .agent/guard.py check PATH [--write]

It denies:
  - reading or changing files that match the secret patterns in .project.json ("security")
  - reading or changing private data folders (people's personal details, "security.private_paths")
  - shell commands that name such a file or folder
  - shell commands that download code and run it straight away (curl ... | sh and similar)
  - changes under protected paths (.project.json "layout.protected_paths")
  - changes to the guard itself, AI tool hook settings and MCP server settings (the owner makes those)

A denial exits with code 2 and gives the reason on stderr; AI tools show it to the agent.
Anything else exits 0. Input it cannot understand is allowed (with a note on stderr), so a tool
update cannot lock you out. This is a guard rail, not a sandbox: a determined shell command can
still reach a file. The Git pre-commit hook and the safety check remain the final safeguard.
Standard library only; it reads .project.json and makes no network calls or changes.
"""
import fnmatch
import json
import re
import shlex
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
GUARDED = [".agent/guard.py", ".agent/lint_hook.py", ".githooks", ".claude/settings.json", ".codex", ".cursorignore",
           ".mcp.json", ".cursor/mcp.json", ".vscode/mcp.json", ".github/CODEOWNERS"]
DOWNLOAD = r"\b(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)\b"
# Shells run whatever they receive; python/node only when reading a script from stdin
# (no arguments, or "-"), so "curl URL | python -m json.tool" stays allowed.
RUNNER = (r"(?:(?:sh|bash|zsh|dash|pwsh|powershell|iex|invoke-expression)\b"
          r"|(?:python3?|py|node)(?=\s*(?:$|-(?:\s|$)|[|;&)\"'])))")
DOWNLOAD_AND_RUN = re.compile(
    DOWNLOAD + r"[^|;&]*\|\s*(?:sudo\s+)?" + RUNNER + "|"  # curl URL | sh
    + r"\b" + RUNNER + r"\s+(?:-c\s+)?[\"']?\$\(\s*" + DOWNLOAD  # sh -c "$(curl URL)"
    + r"|\biex\b[^|;&]*" + DOWNLOAD,  # iex (irm URL)
    re.IGNORECASE)
READ_TOOLS = {"read", "read_file", "read_many_files", "notebookread", "view"}
WRITE_TOOLS = {"write", "edit", "multiedit", "notebookedit", "write_file", "replace", "create", "str_replace"}
SHELL_TOOLS = {"bash", "shell", "run_shell_command", "powershell", "terminal"}
PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$", re.M)
PATH_KEYS = ("file_path", "path", "notebook_path", "absolute_path", "target_file")


def load_policy(root=ROOT):
    try:
        data = json.loads((root / ".project.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    security, layout = data.get("security", {}), data.get("layout", {})
    return {"secret": list(security.get("secret_patterns", [".env", ".env.*", "*.pem", "*.key"])),
            "allowed": list(security.get("secret_exceptions", [".env.example"])),
            "protected": [p.rstrip("/") for p in layout.get("protected_paths", [])],
            "private": [p.rstrip("/") for p in security.get("private_paths", [])]}


def relative(path, root=ROOT):
    """Project-relative POSIX path, or None when the path is outside the project."""
    text = str(path).strip().strip("\"'")
    if not text:
        return None
    p = Path(text)
    if not p.is_absolute():
        p = root / p
    try:
        rel = Path(*p.parts).resolve(strict=False).relative_to(root.resolve())
    except (ValueError, OSError):
        return None
    return PurePosixPath(rel.as_posix()).as_posix()


def _matches(name, pattern):
    return fnmatch.fnmatch(name.casefold(), pattern.casefold())


def is_secret(path, policy):
    """Secret patterns match a file name (gitignore style); 'dir/' patterns match a folder."""
    parts = [p for p in str(path).replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts:
        return False
    name = parts[-1]
    if any(_matches(name, a.lstrip("!")) for a in policy["allowed"]):
        return False
    for pattern in policy["secret"]:
        if pattern.startswith("!"):
            continue
        if pattern.endswith("/"):
            if any(_matches(part, pattern.rstrip("/")) for part in parts[:-1]):
                return True
        elif "/" in pattern.strip("/"):
            if fnmatch.fnmatch("/".join(parts).casefold(), pattern.strip("/").casefold()):
                return True
        elif _matches(name, pattern):
            return True
    return False


def _under(rel, prefixes):
    return next((p for p in prefixes if rel == p or rel.startswith(p + "/")), None)


def check_path(path, write, policy, root=ROOT):
    """Reason to deny access to one path, or None."""
    if is_secret(path, policy):
        return f"'{path}' matches a secret pattern; agents never read or change secret files."
    rel = relative(path, root)
    if rel is not None and _under(rel, policy.get("private", [])):
        return f"'{rel}' is private data about people; agents never read, quote or change it."
    if rel is None or not write:
        return None
    hit = _under(rel, GUARDED)
    if hit:
        return f"'{rel}' is part of the AI guard rails; ask the owner to make this change."
    hit = _under(rel, policy["protected"])
    if hit:
        return f"'{rel}' is under the protected path '{hit}'; edit it only with the owner's approval."
    return None


def _shell_words(command):
    if isinstance(command, list):
        return [str(c) for c in command]
    try:
        return shlex.split(str(command), posix=True)
    except ValueError:
        return str(command).split()


def check_command(command, policy, root=ROOT):
    """Reason to deny a shell command that names a secret file or private folder, or runs downloaded code."""
    text = " ".join(command) if isinstance(command, list) else str(command)
    if DOWNLOAD_AND_RUN.search(text):
        return "the command downloads code and runs it straight away; ask the owner to review and run it."
    for word in _shell_words(command):
        for token in re.split(r"[;&|<>()=,\s]+", word):
            token = token.strip("\"'`")
            if not token or token.startswith("-"):
                continue
            if is_secret(token, policy):
                return f"the command names '{token}', which matches a secret pattern."
            rel = relative(token, root) if ("/" in token or "\\" in token) else None
            if rel is not None and _under(rel, policy.get("private", [])):
                return f"the command names '{token}', which is private data about people."
    return None


def decide(event, policy, root=ROOT):
    """Reason to deny one tool call (as sent by an AI tool's pre-tool hook), or None."""
    name = str(event.get("tool_name") or event.get("toolName") or "")
    data = event.get("tool_input") or event.get("toolInput") or {}
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            data = {"command": data}
    if not isinstance(data, dict):
        return None
    key = name.casefold().rsplit("__", 1)[-1]
    command = data.get("command") or data.get("cmd") or data.get("input")
    patch_text = command if isinstance(command, str) and command.lstrip().startswith("*** Begin Patch") else None
    if key == "apply_patch" or patch_text:
        for match in PATCH_FILE.finditer(str(patch_text or command or data.get("patch", ""))):
            reason = check_path((match.group(1) or match.group(2)).strip(), True, policy, root)
            if reason:
                return reason
        return None
    paths = [data[k] for k in PATH_KEYS if isinstance(data.get(k), str)]
    paths += [p for p in data.get("paths", []) if isinstance(p, str)] if isinstance(data.get("paths"), list) else []
    write = key in WRITE_TOOLS or any(k in data for k in ("content", "new_string", "edits", "new_source"))
    if key in READ_TOOLS or write or (paths and key not in SHELL_TOOLS):
        for path in paths:
            reason = check_path(path, write, policy, root)
            if reason:
                return reason
    if command is not None and (key in SHELL_TOOLS or not paths):
        return check_command(command, policy, root)
    return None


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    policy = load_policy()
    if args[:1] == ["check"] and len(args) >= 2:
        reason = check_path(args[1], "--write" in args[2:], policy)
        print(f"DENY  {reason}" if reason else f"ALLOW {args[1]}")
        return 2 if reason else 0
    if args[:1] != ["hook"]:
        print(__doc__.strip(), file=sys.stderr)
        return 0
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        print("guard: could not read the tool call; allowed.", file=sys.stderr)
        return 0
    reason = decide(event, policy) if isinstance(event, dict) else None
    if reason:
        print(f"Blocked by the project guard (.agent/guard.py): {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
