"""Update a project this tool created: add new scaffold files and refresh unedited ones.

The descriptor (.project.json) records the original answers and a hash of every file the
scaffolder wrote. Re-rendering those answers with the current profiles shows what changed.
A file is replaced only while it still matches its recorded hash (nobody edited it); edited
or deleted files are reported and kept. Nothing is ever deleted. Line endings on disk are
preserved, and hashes compare text with LF line endings so Git's conversion is not an edit.
"""
import copy
import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import adoption, pathsafe
from .apply import ApplyError, Journal, sha
from .resolve import Choices, Resolved, resolve

DESCRIPTOR = ".project.json"


class UpdateError(Exception):
    """The folder is not a project this tool can update."""


@dataclass
class UpdatePlan:
    root: Path
    resolved: Resolved
    add: dict = field(default_factory=dict)        # path -> text: new in the current profiles
    refresh: dict = field(default_factory=dict)    # path -> text: unedited since setup, newer version
    edited: list = field(default_factory=list)     # changed by the owner; newer version not applied
    deleted: list = field(default_factory=list)    # removed by the owner; not restored
    retired: list = field(default_factory=list)    # no longer produced by the profiles; kept
    current: int = 0                               # already identical
    observed: dict = field(default_factory=dict)   # path -> disk hash seen at planning (None = missing)
    descriptor: str = ""                           # new .project.json text, or "" when unchanged

    @property
    def changes(self):
        return len(self.add) + len(self.refresh)


def disk_hash(path: Path) -> str | None:
    """SHA-256 of a file's text with LF line endings, or None when it is missing."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def read_descriptor(root: Path) -> dict:
    try:
        data = json.loads((root / DESCRIPTOR).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise UpdateError(f"{root} has no {DESCRIPTOR}; it was not set up by this tool. "
                          "Use --scaffold-existing to add the scaffold instead.")
    except ValueError as exc:
        raise UpdateError(f"{DESCRIPTOR} is not valid JSON ({exc}); fix or restore it first.")
    if not isinstance(data, dict) or "profiles" not in data or "scaffold" not in data:
        raise UpdateError(f"{DESCRIPTOR} does not describe a scaffolded project.")
    return data


def _ids(text: str | None) -> list | None:
    if text is None:
        return None
    return [] if text.strip().lower() in ("none", "undecided") else [t.strip().lower() for t in text.split(",") if t.strip()]


def choices_from(descriptor: dict, folder: str, ai: str | None = None, features: str | None = None,
                 versioning: str | None = None, more: dict | None = None) -> Choices:
    """Rebuild the setup answers; --ai, --features and --versioning replace the recorded choices.

    `more` holds other replacements: privacy, guide, guide_when, guide_style, guide_language and brand_* values.
    """
    picks = {}
    for layer in descriptor["profiles"].get("layers", []):
        if layer.get("implied") or layer["kind"] == "base":
            continue
        picks.setdefault(layer["kind"], []).append(layer["id"])
    for kind, override in (("ai", _ids(ai)), ("feature", _ids(features))):
        if override is not None:
            picks[kind] = override
    versions = {f"target:{t['id']}": t["version"] for t in descriptor.get("targets", []) if t.get("version")}
    names = {f"target:{t['id']}": t["name"] for t in descriptor.get("targets", []) if t.get("name")}
    names.update({f"stack:{i}": n for i, n in descriptor.get("stack_names", {}).items()})
    recorded = descriptor.get("versioning", {})
    if recorded.get("name"):
        names[f"versioning:{recorded['system']}"] = recorded["name"]
    more, guide = more or {}, descriptor.get("user_guide", {})
    if guide.get("style_name"):
        names[f"guide_style:{guide['style']}"] = guide["style_name"]
    for kind, value in (("versioning", versioning), *((k, more.get(k)) for k in ("privacy", "guide", "guide_when", "guide_style"))):
        if value is not None:
            ident, _, name = (part.strip() for part in value.partition("="))
            picks[kind] = [ident.lower()]
            if name:
                names[f"{kind}:{ident.lower()}"] = name
    if picks.get("guide") == ["none"]:
        picks.update(guide_when=[], guide_style=[])
    brand = {**descriptor.get("branding", {}),
             **{key.removeprefix("brand_"): value for key, value in more.items() if key.startswith("brand_")}}
    managed = {m["path"] for m in descriptor["scaffold"].get("managed_files", [])}
    git = descriptor.get("git", {})
    return Choices(name=descriptor.get("name") or folder, folder=folder, picks=picks, versions=versions, names=names,
                   sources=dict(descriptor.get("answer_source", {})),
                   git=bool(git.get("enabled", False)) and "workflow" in git,
                   git_workflow=git.get("workflow", "simple"), first_commit=False,
                   description=descriptor.get("description", ""),
                   brand=brand, guide_language=more.get("guide_language") or guide.get("language", ""),
                   has_version="VERSION" not in managed,
                   created=descriptor["scaffold"].get("created", ""))


def _merged_descriptor(old: dict, res: Resolved, records: dict) -> dict:
    """Keep the owner's settings; refresh profile choices and managed-file records."""
    new = copy.deepcopy(old)
    fresh = res.descriptor
    new["profiles"] = fresh["profiles"]
    new["development"] = fresh["development"]
    new["features"] = fresh["features"]
    for key in ("privacy", "versioning", "user_guide", "branding"):
        if key in fresh:
            new[key] = fresh[key]
    security = new.setdefault("security", {})
    for key, value in fresh["security"].items():
        if isinstance(value, list):
            security[key] = list(dict.fromkeys(list(security.get(key, [])) + value))
        else:
            security.setdefault(key, value)
    scaffold = new["scaffold"]
    scaffold["tool_version"] = fresh["scaffold"]["tool_version"]
    scaffold["managed_files"] = [records[p] for p in sorted(records)]
    return new


def plan(root, ai: str | None = None, features: str | None = None, catalog: dict | None = None,
         versioning: str | None = None, more: dict | None = None) -> UpdatePlan:
    """Work out the update without writing anything."""
    from .layers import load_catalog

    root = Path(root).expanduser().absolute()
    if not root.is_dir():
        raise UpdateError("Choose an existing project folder.")
    link = pathsafe.linked_ancestor(root)
    if link is not None:
        raise UpdateError(f"{link} is a link or reparse point; choose the real project folder.")
    descriptor = read_descriptor(root)
    catalog = catalog or load_catalog()
    existing = descriptor.get("state") == "existing"
    if existing:
        catalog = adoption.existing_catalog(catalog)
    choices = choices_from(descriptor, root.name, ai, features, versioning, more)
    res = resolve(choices, catalog, root.parent)
    rendered = dict(res.files)
    rendered.pop(DESCRIPTOR, None)
    if existing:
        rendered = adoption.adapt_for_existing(rendered)
    recorded = {m["path"]: m for m in descriptor["scaffold"].get("managed_files", [])}
    records = dict(recorded)
    result = UpdatePlan(root, res)
    for rel, text in sorted(rendered.items()):
        target = root / rel
        if pathsafe.linked_ancestor(target) is not None:
            raise UpdateError(f"{rel}: link or reparse point in the project; review it manually.")
        if target.is_dir():
            raise UpdateError(f"{rel}: a folder is where a scaffold file belongs; review it manually.")
        on_disk = disk_hash(target)
        result.observed[rel] = on_disk
        record = {"path": rel, "template": res.template_of[rel], "sha256": sha(text)}
        if on_disk is None:
            if rel in recorded:
                result.deleted.append(rel)
            else:
                result.add[rel] = text
                records[rel] = record
        elif on_disk == record["sha256"]:
            result.current += 1
            records[rel] = record
        elif rel in recorded and on_disk == recorded[rel]["sha256"]:
            result.refresh[rel] = text
            records[rel] = record
        else:
            result.edited.append(rel)
    result.retired = sorted(p for p in recorded if p not in rendered and (root / p).is_file())
    merged = _merged_descriptor(descriptor, res, records)
    if merged != descriptor:
        merged["scaffold"]["updated"] = date.today().isoformat()
        result.descriptor = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    return result


def preview(result: UpdatePlan, out=None) -> None:
    p = lambda *a: print(*a, file=out)
    p(f"\nUPDATE: {result.root}")
    sections = (("Add (new in the current profiles)", sorted(result.add)),
                ("Refresh (unchanged since setup; a newer version is available)", sorted(result.refresh)),
                ("Keep (you edited it; the newer version is not applied)", result.edited),
                ("Keep deleted (you removed it; not restored)", result.deleted),
                ("Keep (no longer part of the profiles; nothing is deleted)", result.retired))
    for title, paths in sections:
        if paths:
            p(f"\n{title}:")
            for rel in paths:
                p(f"  {rel}")
    p(f"\n{result.current} file(s) already up to date.")
    if result.descriptor:
        p(f"{DESCRIPTOR} will record the current profiles and file versions; your other settings stay.")
    if not result.changes and not result.descriptor:
        p("Already up to date. Nothing to change.")


def apply(result: UpdatePlan) -> Journal:
    """Recheck each file, write additions and refreshes, then the descriptor. Raises ApplyError."""
    root, journal = result.root, Journal()
    try:
        for rel, seen in result.observed.items():
            if rel in result.add or rel in result.refresh:
                if disk_hash(root / rel) != seen:
                    raise ValueError(f"{rel}: changed after the preview; run the update again.")
        for rel in sorted(result.add):
            target = root / rel
            missing = [x for x in reversed(list(target.parents)) if root in x.parents and not x.exists()]
            target.parent.mkdir(parents=True, exist_ok=True)
            journal.dirs.extend(x.relative_to(root).as_posix() for x in missing)
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                journal.files.append((rel, sha(result.add[rel])))
                stream.write(result.add[rel])
        for rel in sorted(result.refresh):
            target = root / rel
            newline = "\r\n" if b"\r\n" in target.read_bytes() else "\n"
            with target.open("w", encoding="utf-8", newline=newline) as stream:
                journal.files.append((rel, sha(result.refresh[rel])))
                stream.write(result.refresh[rel])
        if result.descriptor:
            target = root / DESCRIPTOR
            newline = "\r\n" if b"\r\n" in target.read_bytes() else "\n"
            with target.open("w", encoding="utf-8", newline=newline) as stream:
                stream.write(result.descriptor)
        for rel, text in {**result.add, **result.refresh}.items():
            if disk_hash(root / rel) != sha(text):
                raise ValueError(f"{rel}: verification failed after the update.")
    except Exception as exc:  # noqa: BLE001 - report, never hide
        raise ApplyError(exc, journal) from exc
    return journal
