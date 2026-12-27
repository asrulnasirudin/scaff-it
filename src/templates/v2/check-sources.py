#!/usr/bin/env python3
"""Check that every citation in the text has a complete source that a person has verified.

Run:  python sources/check_sources.py
      python sources/check_sources.py --verify SOURCE-ID   (for a person, in a terminal)

Reads .md, .txt, .tex, .rst, .qmd and .docx files in the manuscript folder. Uses no internet and only
the standard library. Exit code 1 if anything fails. It cannot judge whether a source is reliable or
supports the sentence that cites it; a person must read it.
"""
import argparse
import hashlib
import html
import json
import re
import sys
import tomllib
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST, VERIFIED = ROOT / "sources" / "sources.toml", ROOT / "sources" / "verified.json"
TEXT_FILES = {".md", ".txt", ".tex", ".rst", ".qmd"}
UNREADABLE = {".doc", ".odt", ".rtf", ".pdf", ".pages"}
REQUIRED = ("title", "authors", "year", "quote", "where")
KEY = r"[A-Za-z0-9][\w:.-]*"
BRACKET = re.compile(r"\[([^\[\]]*@[^\[\]]*)\]")
CITED = re.compile(rf"(?<![\w.])@({KEY})")
LATEX = re.compile(r"\\(?:[A-Za-z]*cite[A-Za-z]*)\*?(?:\[[^\]]*\]){0,2}\{([^}]*)\}")
DATA = re.compile(r"\[data:\s*([^\]]+?)\s*\]", re.I)
NEEDED = re.compile(r"\[(?:source|citation) needed\]", re.I)
QUOTED = re.compile(r"\u201c([^\u201c\u201d]+)\u201d|\"([^\"]+)\"|``(.+?)''", re.S)
NUMBER = re.compile(r"\d\s?(?:%|\\%|per ?cent\b)|\b[pPnN]\s*[=<>]\s*\.?\d")
TYPED = re.compile(r"\(\s*[A-Z][^()\[\]]{1,80}?,?\s(?:19|20)\d{2}[a-z]?\s*(?:[,;:][^()]*)?\)|\bet al\.")
LINK = re.compile(r"\b10\.\d{4,9}/\S+|https?://\S+")
DOI = re.compile(r"^10\.\d{4,9}/\S+$")
EMPTY = {"", "todo", "unknown", "n/a", "none", "?", "tbc", "to confirm", "exact title", "10.xxxx/xxxxx", "https://..."}


def manuscript():
    """The text folder named in .project.json, or manuscript/."""
    try:
        data = json.loads((ROOT / ".project.json").read_text(encoding="utf-8"))
        return ROOT / data["layout"]["roles"]["source"]["path"]
    except (OSError, ValueError, KeyError, TypeError):
        return ROOT / "manuscript"


def docx_text(path):
    """Paragraphs of a Word file, with footnotes and endnotes."""
    parts = []
    with zipfile.ZipFile(path) as z:
        for name in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml"):
            if name in z.namelist():
                for block in z.read(name).decode("utf-8", "replace").split("</w:p>"):
                    parts.append(html.unescape("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", block))))
    return "\n\n".join(parts)


def passages(folder):
    """([(file, paragraph)], [problems], [files that cannot be read])."""
    found, problems, skipped = [], [], []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        kind, rel = path.suffix.lower(), path.relative_to(ROOT).as_posix()
        if path.name.startswith(("~$", ".")):
            continue
        try:
            if kind == ".docx":
                text = docx_text(path)
            elif kind in TEXT_FILES:
                text = path.read_text(encoding="utf-8-sig")
            else:
                if kind in UNREADABLE:
                    skipped.append(rel)
                continue
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            problems.append(f"{rel}: cannot be read ({exc})")
            continue
        found += [(rel, " ".join(part.split())) for part in re.split(r"\n\s*\n", text) if part.strip()]
    return found, problems, skipped


def citations(text):
    keys = [k.rstrip(".:-") for group in BRACKET.findall(text) for k in CITED.findall(group)]
    for group in LATEX.findall(text):
        keys += [k.strip() for k in group.split(",") if k.strip()]
    return list(dict.fromkeys(keys))


def load_sources():
    """({id: entry}, [problems])."""
    try:
        entries = tomllib.loads(LIST.read_text(encoding="utf-8-sig")).get("source", [])
    except (OSError, ValueError) as exc:
        return {}, [f"sources/sources.toml cannot be read: {exc}"]
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return {}, ["sources/sources.toml: write each source as its own [[source]] block"]
    found, problems = {}, []
    for number, entry in enumerate(entries, 1):
        key = str(entry.get("id", "")).strip()
        if not re.fullmatch(KEY, key):
            problems.append(f"source number {number} needs an id made of letters, numbers and hyphens")
        elif key in found:
            problems.append(f"source '{key}' is listed twice")
        else:
            found[key] = entry
    return found, problems


def load_verified():
    try:
        data = json.loads(VERIFIED.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, []
    except (OSError, ValueError) as exc:
        return {}, [f"sources/verified.json cannot be read: {exc}"]
    return (data, []) if isinstance(data, dict) else ({}, ["sources/verified.json must be a JSON object"])


def fingerprint(entry):
    """Changes when any part of the entry changes, so an edited source must be verified again."""
    return hashlib.sha256(json.dumps(entry, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8")).hexdigest()


def quotes(entry):
    value = entry.get("quote", [])
    return [str(q) for q in (value if isinstance(value, list) else [value])]


def blank(value):
    if isinstance(value, list):
        return not value or any(blank(v) for v in value)
    return str(value if value is not None else "").strip().lower().rstrip(".") in EMPTY


def entry_problems(key, entry):
    out = [f"source '{key}' has no {name}" for name in REQUIRED if blank(entry.get(name))]
    if all(blank(entry.get(name)) for name in ("doi", "url", "file")):
        out.append(f"source '{key}' needs a doi, url or file, so a person can open it")
    if not blank(entry.get("doi")) and not DOI.match(str(entry["doi"]).strip()):
        out.append(f"source '{key}': the doi should look like 10.1234/abcd")
    if not blank(entry.get("url")) and not re.match(r"https?://\S+$", str(entry["url"]).strip()):
        out.append(f"source '{key}': the url should start with https://")
    return out


def plain(text):
    text = text.lower().replace("\u2019", "'").replace("\u2018", "'").replace("\u2013", "-").replace("\u2014", "-")
    return " ".join(re.sub(r"[^\w\s'-]", " ", text).split())


def quote_recorded(quoted, entries):
    """Whether each part of a quotation (split at ... or [changes]) is in the recorded words."""
    recorded = [plain(q) for e in entries for q in quotes(e)]
    parts = [plain(p) for p in re.split(r"\.\.\.|\u2026|\[[^\]]*\]", quoted)]
    return all(any(p in r for r in recorded) for p in parts if p)


def short(text, size=90):
    return text if len(text) <= size else text[:size].rstrip() + "..."


def check():
    """(failures, warnings, number of cited sources)."""
    folder = manuscript()
    if not folder.is_dir():
        return [f"the text folder {folder.relative_to(ROOT).as_posix()}/ does not exist"], [], 0
    sources, fails = load_sources()
    verified, problems = load_verified()
    texts, unreadable, skipped = passages(folder)
    fails += problems + unreadable
    warns = [f"{rel}: this file type is not checked; keep the text as .docx, .md or .tex" for rel in skipped]
    cited = {}
    for rel, text in texts:
        keys, files = citations(text), DATA.findall(text)
        for key in keys:
            cited.setdefault(key, rel)
        if NEEDED.search(text):
            fails.append(f"{rel}: a claim still needs a source: {short(text)}")
        for name in files:
            target = (ROOT / name).resolve()
            if not target.is_relative_to(ROOT) or not target.is_file():
                fails.append(f"{rel}: data file '{name}' does not exist")
        known = [sources[k] for k in keys if k in sources]
        bare = LATEX.sub(" ", BRACKET.sub(" ", text))
        for groups in QUOTED.findall(bare):
            quoted = next(g for g in groups if g)
            if len(quoted.split()) < 5 or files:
                continue
            if not keys:
                warns.append(f"{rel}: quotation without a source: {short(quoted)}")
            elif known and not quote_recorded(quoted, known):
                fails.append(f"{rel}: quotation differs from the words recorded for its source: {short(quoted)}")
        if not keys and not files:
            if NUMBER.search(bare):
                warns.append(f"{rel}: number without a source or data file: {short(text)}")
        if TYPED.search(bare) or LINK.search(bare):
            warns.append(f"{rel}: reference typed by hand; cite the source list instead: {short(text)}")
    if texts and not cited and not any(DATA.search(text) for _, text in texts):
        warns.append("the text does not cite any source or data file")
    for key, rel in cited.items():
        if key not in sources:
            fails.append(f"{rel}: cites '{key}', which is not in sources/sources.toml")
            continue
        entry, record = sources[key], verified.get(key)
        fails += entry_problems(key, entry)
        if not isinstance(record, dict) or not record.get("by"):
            fails.append(f"source '{key}' has not been verified by a person")
        elif record.get("entry") != fingerprint(entry):
            fails.append(f"source '{key}' changed after it was verified; a person must verify it again")
    for key, entry in sources.items():
        name = entry.get("file")
        if not blank(name) and not (ROOT / str(name)).is_file():
            warns.append(f"source '{key}': the file {name} is not on this computer")
        if key not in cited:
            warns.append(f"source '{key}' is not cited in the text")
    return list(dict.fromkeys(fails)), list(dict.fromkeys(warns)), len(cited)


def yes(question):
    return input(f"{question} [yes/no]: ").strip().lower() in ("y", "yes")


def verify(key):
    """Let a person confirm one source. Needs a real terminal, so scripts and AI tools cannot answer."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Verification must be done by a person in a terminal window.")
        return 1
    sources, problems = load_sources()
    if key not in sources:
        print("\n".join(problems) or f"There is no source '{key}' in sources/sources.toml.")
        return 1
    entry = sources[key]
    problems = entry_problems(key, entry)
    if problems:
        print("Complete the entry first:\n- " + "\n- ".join(problems))
        return 1
    print(f"\nSOURCE {key}")
    for name, value in entry.items():
        for part in (value if isinstance(value, list) else [value]):
            print(f"  {name + ':':<14}{part}")
    if not blank(entry.get("doi")):
        print(f"  {'open:':<14}https://doi.org/{str(entry['doi']).strip()}")
    folder = manuscript()
    using = [(rel, text) for rel, text in (passages(folder)[0] if folder.is_dir() else []) if key in citations(text)]
    print("\nWHERE THE TEXT USES IT")
    print("\n".join(f"  {rel}: {text}" for rel, text in using) or "  Not cited yet.")
    print("\nOpen the source yourself before answering.")
    for question in ("Did you open the source and see it with your own eyes?",
                     "Do the title, authors and year match it exactly?",
                     "Are the quoted words really there, at the place given?",
                     *(["Does it support every passage shown above?"] if using else [])):
        if not yes(question):
            print("Not verified. Correct or remove the source, then try again.")
            return 1
    name = input("Your name or initials: ").strip()
    if not name:
        print("Not verified: a name is needed.")
        return 1
    verified, problems = load_verified()
    if problems:
        print(problems[0])
        return 1
    verified[key] = {"by": name, "date": date.today().isoformat(), "entry": fingerprint(entry)}
    VERIFIED.write_text(json.dumps(verified, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Verified '{key}'.")
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--verify", metavar="SOURCE-ID", help="confirm a source you have opened yourself (needs a person)")
    args = parser.parse_args()
    if args.verify:
        return verify(args.verify)
    fails, warns, count = check()
    for text in warns:
        print(f"WARN  {text}")
    for text in fails:
        print(f"FAIL  {text}")
    print(f"\n{count} cited source(s), {len(fails)} failure(s), {len(warns)} warning(s).")
    if not fails:
        print("A pass means the sources are recorded and verified, not that every claim is true.")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
