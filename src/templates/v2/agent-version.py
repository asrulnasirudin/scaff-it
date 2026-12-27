#!/usr/bin/env python3
"""Keep one version number correct everywhere. Run:  python .agent/version.py

  (no arguments)              show the version and check that every place agrees
  build [NEXT] "COMMAND"      raise the version, run the build, and record it; undone if the build fails
  bump [NEXT]                 raise the version for a build made by hand; then use record or cancel
  record                      the build worked: add the dated CHANGELOG.md entry
  cancel                      the build failed: put the old version back
  set VERSION                 record the version a project already had, or correct a wrong one
  track PATH "TEXT {version}" also update this text in PATH; {number} and {build} are the parts of 1.4.2+57

NEXT depends on the version system in .project.json: patch, minor or major (semantic); the same or
build (semantic_build); nothing (calendar, simple); or the next version itself (own).
Standard library only. Installs, uploads and commits nothing.
"""
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION, CHANGELOG = ROOT / "VERSION", ROOT / "CHANGELOG.md"
PLACES, PENDING = ROOT / ".agent" / "version-files.json", ROOT / ".agent" / "version-pending.json"
KINDS = {"semantic": ("patch", "minor", "major"), "semantic_build": ("build", "patch", "minor", "major")}
NUMBER = r"(?:0|[1-9][0-9]*)"
SHAPES = {"semantic": rf"{NUMBER}\.{NUMBER}\.{NUMBER}", "semantic_build": rf"{NUMBER}\.{NUMBER}\.{NUMBER}\+{NUMBER}",
          "calendar": rf"{NUMBER}\.{NUMBER}\.{NUMBER}", "simple": NUMBER, "own": r"[^\s\[\]{}](?:[^\r\n\[\]{}]{0,38}[^\s\[\]{}])?"}
EXAMPLES = {"semantic": "1.4.2", "semantic_build": "1.4.2+57", "calendar": "2026.12.1", "simple": "3", "own": "Rev B"}


class VersionError(Exception):
    """Nothing was changed; the message says what to do."""


def system():
    try:
        name = json.loads((ROOT / ".project.json").read_text(encoding="utf-8"))["versioning"]["system"]
    except (OSError, ValueError, KeyError, TypeError):
        name = None
    if name not in SHAPES:
        raise VersionError(".project.json does not name a version system this tool knows.")
    return name


def current():
    try:
        return VERSION.read_text(encoding="utf-8").strip() or None
    except FileNotFoundError:
        return None


def read(path):
    try:
        return path.read_bytes().decode("utf-8")              # bytes keep the file's own line endings
    except FileNotFoundError:
        raise VersionError(f"{path.relative_to(ROOT).as_posix()} is missing.") from None
    except UnicodeDecodeError:
        raise VersionError(f"{path.relative_to(ROOT).as_posix()} is not a plain text file.") from None


def write(path, text):
    path.write_bytes(text.encode("utf-8"))


def check_shape(name, version):
    if not re.fullmatch(SHAPES[name], version):
        raise VersionError(f"'{version}' does not fit this project's version system. Example: {EXAMPLES[name]}")


def places():
    try:
        found = json.loads(PLACES.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except ValueError as exc:
        raise VersionError(f".agent/version-files.json is not valid JSON ({exc}).") from None
    if not isinstance(found, list) or not all(isinstance(p, dict) and isinstance(p.get("path"), str)
                                              and isinstance(p.get("text"), str) for p in found):
        raise VersionError('.agent/version-files.json must be a list of {"path": ..., "text": ...} entries.')
    return found


def inside(rel):
    path = (ROOT / rel).resolve()
    if ROOT not in path.parents:
        raise VersionError(f"{rel} is outside this project.")
    return path


def shown(text, version):
    """The text as it appears in the file for this version."""
    number, _, build = version.partition("+")
    if "{build}" in text and not build:
        raise VersionError(f"'{text}' needs a build number, but the version is {version}.")
    return text.replace("{version}", version).replace("{number}", number).replace("{build}", build)


def problems(version):
    found = []
    for place in places():
        try:
            wanted = shown(place["text"], version)
            count = read(inside(place["path"])).count(wanted)
            if count != 1:
                found.append(f"{place['path']}: expected '{wanted}' once, found it {count} times")
        except VersionError as exc:
            found.append(str(exc))
    return found


def change(old, new):
    """Write the new version everywhere, or nowhere."""
    if old is not None and (found := problems(old)):
        raise VersionError("These places do not show the current version. Correct them first:\n  " + "\n  ".join(found))
    texts = {}
    for place in places() if old is not None else []:
        path = inside(place["path"])
        text = texts.get(path) or read(path)
        texts[path] = text.replace(shown(place["text"], old), shown(place["text"], new))
    for path, text in texts.items():
        write(path, text)
    write(VERSION, new + "\n")


def following(name, version, wanted):
    """The next version for this system."""
    if name == "own":
        if not wanted:
            raise VersionError("Give the next version itself, such as \"Rev B\".")
        check_shape(name, wanted)
        return wanted
    if name in KINDS and wanted not in KINDS[name]:
        raise VersionError(f"Say what changed: {', '.join(KINDS[name])}.")
    if name not in KINDS and wanted:
        raise VersionError("This version system works out the next number itself; leave it out.")
    check_shape(name, version)
    if name == "simple":
        return str(int(version) + 1)
    numbers = [int(n) for n in re.split(r"[.+]", version)]
    if name == "calendar":
        today = date.today()
        if tuple(numbers[:2]) > (today.year, today.month):
            raise VersionError(f"{version} is later than today's date. Check the computer's clock.")
        count = numbers[2] + 1 if numbers[:2] == [today.year, today.month] else 1
        return f"{today.year}.{today.month}.{count}"
    major, minor, patch = numbers[:3]
    base = {"major": (major + 1, 0, 0), "minor": (major, minor + 1, 0), "patch": (major, minor, patch + 1),
            "build": (major, minor, patch)}[wanted]
    return ".".join(map(str, base)) + (f"+{numbers[3] + 1}" if name == "semantic_build" else "")


def changelog(version):
    """CHANGELOG.md with the Unreleased entries moved under this version."""
    text = read(CHANGELOG)
    heads = list(re.finditer(r"^## [^\r\n]+", text, re.MULTILINE))
    if not heads or heads[0].group().strip() != "## [Unreleased]":
        raise VersionError("CHANGELOG.md needs '## [Unreleased]' as its first section.")
    if any(h.group().startswith(f"## [{version}]") for h in heads):
        raise VersionError(f"CHANGELOG.md already has version {version}; a version is never used twice.")
    start, end = heads[0].end(), heads[1].start() if len(heads) > 1 else len(text)
    links = re.search(r"^\[[^\]\r\n]+\]:[ \t]+\S", text[start:end], re.MULTILINE)
    end = start + links.start() if links else end             # links at the bottom belong to the whole file
    entries = text[start:end].strip("\r\n")
    if not re.search(r"^[-*] \S", entries, re.MULTILINE):
        raise VersionError("Nothing is listed under Unreleased in CHANGELOG.md. Write down what changed first. "
                           "A rebuild without changes keeps its version: run the build command on its own.")
    line = "\r\n" if "\r\n" in text else "\n"
    rest = text[end:]
    return (text[:start] + line * 2 + f"## [{version}] - {date.today().isoformat()}" + line * 2 + entries + line
            + (line + rest if rest else ""))


def pending():
    try:
        saved = json.loads(PENDING.read_text(encoding="utf-8"))
        return saved["from"], saved["to"]
    except FileNotFoundError:
        return None
    except (ValueError, KeyError, TypeError):
        raise VersionError(".agent/version-pending.json is damaged. Check VERSION by hand, then delete it.") from None


def bump(wanted):
    name, old = system(), current()
    if pending():
        raise VersionError("An earlier build was not finished. Run record if it worked, or cancel if it did not.")
    if old is None:
        raise VersionError("No version is recorded yet. Ask the owner for the current one, then run: set VERSION")
    new = following(name, old, wanted)
    if new == old:
        raise VersionError(f"The version is already {old}.")
    changelog(new)                                            # stop now if it cannot be recorded later
    if found := problems(old):
        raise VersionError("These places do not show the current version. Correct them first:\n  " + "\n  ".join(found))
    write(PENDING, json.dumps({"from": old, "to": new}) + "\n")
    change(old, new)
    print(f"Version: {old} -> {new}")
    return old, new


def record():
    if not pending():
        raise VersionError("No build is waiting. Start one with build or bump.")
    new = pending()[1]
    if current() != new:
        raise VersionError(f"VERSION no longer says {new}. Check it by hand.")
    write(CHANGELOG, changelog(new))
    PENDING.unlink()
    print(f"Recorded {new} in CHANGELOG.md. Tell the owner this version and the full path of the build.")


def cancel():
    if not pending():
        raise VersionError("No build is waiting.")
    old, new = pending()
    if current() != old:
        change(new, old)
    PENDING.unlink()
    print(f"The version is {old} again.")


def build(wanted, command):
    bump(wanted)
    try:
        code = subprocess.run(command, shell=True, cwd=ROOT).returncode
    except (OSError, KeyboardInterrupt) as exc:
        print(f"The build stopped: {type(exc).__name__}")
        code = 1
    if code:
        print(f"The build failed (exit code {code}).")
        cancel()
        return 1
    record()
    return 0


def set_version(version):
    check_shape(system(), version)
    if pending():
        raise VersionError("A build is waiting. Run record or cancel first.")
    old = current()
    change(old, version)
    print(f"Version: {old or 'not recorded'} -> {version}")


def track(rel, text):
    version = current()
    if version is None:
        raise VersionError("Record the current version first: set VERSION")
    if not re.search(r"\{(version|number|build)\}", text):
        raise VersionError("The text must contain {version}, such as: Version: {version}")
    path, wanted = inside(rel), shown(text, version)
    rel = path.relative_to(ROOT).as_posix()
    if (count := read(path).count(wanted)) != 1:
        raise VersionError(f"{rel} must contain '{wanted}' exactly once; found it {count} times.")
    entry, saved = {"path": rel, "text": text}, places()
    if entry not in saved:
        write(PLACES, json.dumps(saved + [entry], indent=2, ensure_ascii=False) + "\n")
    print(f"{rel} will be updated with the version.")


def show():
    name, version = system(), current()
    if version is None:
        print("No version is recorded yet. Ask the owner for the current one, then run: set VERSION")
        return 0
    print(f"Version {version} ({name})")
    found = problems(version)
    for line in found:
        print(f"FAIL  {line}")
    if waiting := pending():
        print(f"FAIL  the build of {waiting[1]} was not finished. Run record if it worked, or cancel if it did not.")
    return 1 if found or waiting else 0


def main(args):
    try:
        command, *rest = args or ["show"]
        if command == "build" and len(rest) in (1, 2):
            return build(rest[0] if len(rest) == 2 else None, rest[-1])
        actions = {("show", 0): show, ("record", 0): record, ("cancel", 0): cancel, ("bump", 0): lambda: bump(None),
                   ("bump", 1): bump, ("set", 1): set_version, ("track", 2): track}
        action = actions.get((command, len(rest)))
        if action is None:
            print(__doc__)
            return 2
        result = action(*rest)
        return result if isinstance(result, int) else 0
    except VersionError as exc:
        print(f"Stopped: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
