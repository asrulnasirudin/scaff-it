#!/usr/bin/env python3
"""Record which AI assistant worked here last, and notice a missed handoff.

  python .agent/session.py check "YOUR TOOL"     before changing anything; reads only
  python .agent/session.py start "YOUR TOOL"     once the owner agrees to continue
  python .agent/session.py save "YOUR TOOL"      a task is finished and CHECKPOINT.md is up to date
  python .agent/session.py handoff "YOUR TOOL"   the very last step before another session or assistant

Use the tool's everyday name, such as Codex. The record is .agent/session.json, which stays on
this computer and out of Git. It holds names, times and file fingerprints, never file contents.
Exit code 1 from check means: tell the owner first. Standard library only.
"""
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORD = ROOT / ".agent" / "session.json"
CHECKPOINT = ".agent/CHECKPOINT.md"
STATES = ("working", "saved", "handed off")
WHOLE = 20 * 1024 * 1024                                      # larger files are compared by size and time


def fingerprint(path):
    try:
        info = path.lstat()
        if path.is_symlink():
            return "link:" + os.readlink(path)
        if not path.is_file():
            return None
        if info.st_size > WHOLE:
            return f"{info.st_size}:{info.st_mtime_ns}"
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return None


def files():
    """Fingerprints of every file Git would keep, and whether Git could list them."""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                             capture_output=True, check=True).stdout.decode("utf-8", "surrogateescape")
        names, listed = {n for n in out.split("\0") if n}, True
    except (OSError, subprocess.CalledProcessError):
        names, listed = set(), False
    names = (names | {CHECKPOINT}) - {".agent/session.json", ".agent/session.json.tmp"}
    found = {n: fingerprint(ROOT / n) for n in sorted(names)}
    return {n: mark for n, mark in found.items() if mark}, listed


def load():
    """The last record, None when there is none, or False when it cannot be read."""
    try:
        saved = json.loads(RECORD.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return False
    good = (isinstance(saved, dict) and saved.get("state") in STATES and isinstance(saved.get("files"), dict)
            and all(isinstance(saved.get(k), str) for k in ("assistant", "when")))
    return saved if good else False


def write(name, state, now, listed):
    record = {"assistant": name, "state": state, "when": datetime.now().strftime("%Y-%m-%d %H:%M"),
              "git": listed, "files": now}
    temporary = RECORD.with_name("session.json.tmp")
    temporary.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    os.replace(temporary, RECORD)


def changed(saved, now):
    old = saved["files"]
    return sorted(n for n in old.keys() | now.keys() if old.get(n) != now.get(n))


def comparable(saved, listed):
    return bool(saved.get("git")) and listed


def check(name):
    saved = load()
    if saved is None:
        print("No earlier session is recorded on this computer. Compare .agent/CHECKPOINT.md with the files and Git.")
        return 0
    if saved is False:
        print("CHECK WITH THE OWNER: .agent/session.json cannot be read, so the last session is unknown.\n"
              "Compare .agent/CHECKPOINT.md with the files and Git. The start command writes a new record.")
        return 1
    now, listed = files()
    names, state = changed(saved, now), saved["state"]
    known = comparable(saved, listed)
    who = "an earlier session of " + name if saved["assistant"].casefold() == name.casefold() else saved["assistant"]
    print(f"Last here: {saved['assistant']}, {state}, {saved['when']}.")
    if state != "working" and not names:
        if not known:
            print("Git is not available, so changes to other files cannot be seen. Compare them with the checkpoint.")
        elif state == "handed off":
            print("The handoff is complete and no files have changed since. Continue from .agent/CHECKPOINT.md.")
        else:
            print("There was no handoff, but the last task was saved and no files have changed since. "
                  "Continue from .agent/CHECKPOINT.md.")
        return 0
    if state == "working":
        print(f"MISSED HANDOFF: {who} started work and did not save or hand off. It may also still be open.")
    elif state == "saved":
        print(f"MISSED HANDOFF: files changed after {who} last saved.")
    else:
        print("CHANGED SINCE THE HANDOFF: someone edited files afterwards.")
    if names:
        print("Changed since that record:")
        for item in names[:20]:
            print("  " + item.encode("ascii", "backslashreplace").decode())
        if len(names) > 20:
            print(f"  and {len(names) - 20} more")
    elif known:
        print("No files have changed since it started.")
    if not known:
        print("Git is not available, so other changed files cannot be listed.")
    print("Before changing anything: ask the owner whether the other assistant is closed, compare these files with\n"
          ".agent/CHECKPOINT.md, say what looks finished and unfinished, and wait for the owner to confirm.")
    return 1


def finish(name, state):
    saved, (now, listed) = load(), files()
    if CHECKPOINT not in now:
        print(f"Stopped: {CHECKPOINT} is missing. Write it first.")
        return 1
    names = changed(saved, now) if saved else []
    if names and comparable(saved, listed) and CHECKPOINT not in names:
        print(f"Stopped: {len(names)} file(s) changed, but {CHECKPOINT} was not updated. Update it, then run this again.")
        return 1
    write(name, state, now, listed)
    print(f"Recorded: {name}, {state}." + (" Change nothing more in this session." if state == "handed off" else ""))
    return 0


def main(args):
    if len(args) != 2 or args[0] not in ("check", "start", "save", "handoff") or not args[1].strip():
        print(__doc__)
        return 2
    command, name = args[0], " ".join(args[1].split())[:60]
    if command == "check":
        return check(name)
    if command == "start":
        write(name, "working", *files())
        print(f"Recorded: {name} is working here.")
        return 0
    return finish(name, "saved" if command == "save" else "handed off")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
