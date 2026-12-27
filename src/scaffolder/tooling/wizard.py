"""Logic behind the setup window, kept free of widgets so it can be tested without a display.

The window only collects answers; planning, writing and checking reuse the same functions as the
text menu (resolve, classify_target, apply, adoption, update), so the safety behaviour is shared.
"""
import copy
import io
import stat
from argparse import Namespace
from dataclasses import dataclass, field
from pathlib import Path

from .. import adoption, gitops, guide, safety, update
from ..apply import apply, classify_target, render_tree, verify
from ..intake import Intake, quick_kinds, this_computer
from ..layers import is_recommended, layers_of, load_catalog
from ..resolve import Choices, ResolveError, clean_label, clean_text, default_folder, resolve

ORDER = ("category", "platform", "target", "stack", "state", "ai", "distribution", "privacy", "versioning", "guide", "guide_when",
         "guide_style", "feature")
MODES = ("new", "existing", "update")
HOOKS_DIR = ".githooks"
ASKED = ("category", "target", "platform", "stack", "ai", "privacy", "versioning", "guide", "guide_details", "feature")   # in order
NAMED = {"target": "program", "stack": "technology", "versioning": "version_system",
         "guide_style": "guide_words"}                          # the page that asks for an unlisted choice's name
PARTS = {"guide_details": ("guide_when", "guide_style")}     # a page that answers two questions
OPTIONAL = ("privacy", "versioning", "guide", "guide_when", "guide_style")    # follow the suggestion until answered
BRAND = {"brand_name": "name", "brand_credit": "credit", "brand_contact": "contact", "brand_colours": "colours"}


@dataclass
class Plan:
    """What would happen, for the review page. Nothing has been written."""
    rows: list = field(default_factory=list)       # (heading, label, meaning)
    files: list = field(default_factory=list)      # paths to create or change
    kept: list = field(default_factory=list)       # existing paths left alone
    tree: str = ""
    notes: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    detail: object = None                          # Resolved, AdditionPlan or UpdatePlan

    @property
    def ok(self):
        return not self.problems


@dataclass
class Outcome:
    root: Path
    messages: list
    first_session: list
    created: bool = True


class Wizard:
    def __init__(self, mode="new", catalog=None, quick=False):
        if mode not in MODES:
            raise ValueError(f"Unknown mode {mode!r}")
        self.mode = mode
        self.quick = quick                                  # ask only the essentials; suggest the rest
        base = catalog or load_catalog()
        self.catalog = adoption.existing_catalog(base) if mode == "existing" else base
        self.name, self.description, self.parent, self.folder = "", "", str(Path.home()), ""
        self.host_name, self.host_version = "", ""          # a host program that is not listed
        self.tech_name = ""                                 # a technology that is not listed
        self.version_name = ""                              # the person's own version system
        self.guide_words = self.guide_language = ""         # the person's own guide style, and its language
        self.brand_name = self.brand_credit = self.brand_contact = self.brand_colours = ""
        self.project = ""                                   # existing/update: the project folder
        self.picks = {"state": ["existing" if mode == "existing" else "new"]}
        self.git, self.workflow, self.first_commit = mode == "new", "simple", False
        self.group = None                                   # the broad kind of project, asked before the type
        self.answered = set()                               # kinds the person has answered, even with "none"
        self._intake = Intake(Namespace(**{k: None for k in (
            "category", "platform", "target", "stack", "state", "ai", "distribution", *OPTIONAL)}), self.catalog)
        for kind in ("distribution", *OPTIONAL, "feature"):
            self.picks[kind] = self.defaults(kind)

    # ---- undoing a change ----------------------------------------------
    def remember(self) -> dict:
        """A copy of every answer, for restore()."""
        return copy.deepcopy({k: v for k, v in vars(self).items() if k not in ("catalog", "_intake")})

    def restore(self, answers: dict) -> None:
        vars(self).update(copy.deepcopy(answers))

    # ---- options ------------------------------------------------------
    def _earlier(self, kind):
        return {k: v for k, v in self.picks.items() if ORDER.index(k) < ORDER.index(kind)}

    def options(self, kind):
        """Visible, compatible options for a kind, given the earlier answers."""
        self._intake.picks = self._earlier(kind)
        return [o for o in layers_of(self.catalog, kind) if self._intake._plausible(o)]

    def groups(self) -> list:
        """Broad kinds of project, each with the types in it."""
        return guide.grouped(self.options("category"))

    def types(self) -> list:
        """The project types in the chosen broad kind."""
        return next((g.types for g in self.groups() if g.id == self.group), [])

    def set_group(self, ident: str) -> None:
        """Record the broad kind. A kind with one type answers the next question too; otherwise it is asked."""
        self.group = ident
        types = self.types()
        if len(types) == 1:
            self.answer("category", [types[0].id])
        else:
            self.answered.discard("category")

    def defaults(self, kind):
        options = self.options(kind)
        self._intake.picks = self._earlier(kind)
        if kind == "feature":
            return [o.id for o in options if is_recommended(o, self._intake._selected())]
        return self._intake._defaults(kind, options)

    def target_required(self):
        return any(r.startswith("target:") for i in self.picks.get("category", [])
                   for r in self.catalog[f"category:{i}"].data.get("requires", []))

    def show_targets(self):
        return bool(self.picks.get("category")) and bool(self.options("target"))

    def unlisted(self, kind: str) -> str | None:
        """The chosen option of this kind that needs a typed name, if any."""
        refs = (f"{kind}:{i}" for i in self.picks.get(kind, []))
        return next((r for r in refs if self.catalog[r].data.get("ask_name")), None)

    def name_problem(self, page: str) -> str | None:
        """Plain reason a page that asks for a typed name cannot continue, or None."""
        if page == "program":
            return None if clean_label(self.host_name) else "Type the program's name."
        if page == "version_system":
            return None if clean_label(self.version_name) else "Describe your version system."
        if page == "guide_words":
            return None if clean_label(self.guide_words) else "Describe the style you want."
        return None if clean_label(self.tech_name) else "Type what you will build with."

    def brand(self) -> dict:
        return {key: value for attr, key in BRAND.items() if (value := clean_text(getattr(self, attr)))}

    def brand_problem(self) -> str | None:
        """Plain reason the credits page cannot continue, or None. Leaving everything empty skips it."""
        brand = self.brand()
        return "Type a creator or company name, or clear the other boxes." if brand and "name" not in brand else None

    def typed_label(self, kind: str) -> str:
        typed = {"target": (self.host_name, self.host_version), "versioning": (self.version_name,),
                 "guide_style": (self.guide_words,)}.get(
            kind, (self.tech_name,))
        return " ".join(filter(None, map(clean_label, typed)))

    def language(self) -> str:
        """The language typed for the user guide, when there is a guide."""
        return clean_text(self.guide_language) if self.picks.get("guide_style") else ""

    def suggest_undecided(self) -> bool:
        """Whether leaving the technology open is the best answer for this kind of project."""
        return any(self.catalog[f"category:{i}"].data.get("suggest_undecided") for i in self.picks.get("category", []))

    def set_pick(self, kind, ids):
        """Record an answer and drop later answers it made impossible."""
        self.picks[kind] = list(ids)
        if kind == "category" and ids:
            fitting = [g.id for g in self.groups() if ids[0] in [t.id for t in g.types]]
            if self.group not in fitting:                   # a type can be in more than one group
                self.group = fitting[0] if fitting else None
        for later in ORDER[ORDER.index(kind) + 1:]:
            if later not in self.picks:
                continue
            allowed = {o.id for o in self.options(later)}
            kept = [i for i in self.picks[later] if i in allowed]
            if self.picks[later] and not kept:
                self.answered.discard(later)                # the answer no longer applies: ask again
            if later == "distribution" and not kept or later in OPTIONAL and later not in self.answered:
                kept = self.defaults(later)
            self.picks[later] = kept

    def answer(self, kind: str, ids: list) -> None:
        """Record a person's answer. An empty list means they chose "none" or "undecided"."""
        for part in PARTS.get(kind, ()):                      # ids on a shared page say which question they answer
            self.answer(part, [i.partition(":")[2] for i in ids if i.startswith(part + ":")])
        if kind not in PARTS:
            self.set_pick(kind, ids)
            self.answered.add(kind)
        if self.quick:
            self.suggest_rest()

    def suggest_rest(self) -> None:
        """Quick setup: give every question that is not asked its suggested answer."""
        asked = quick_kinds(self.catalog, self.picks)
        for kind in ORDER:
            if kind != "state" and kind not in asked and kind not in self.answered:
                self.picks[kind] = self.defaults(kind) or (this_computer(self.options(kind)) if kind == "platform" else [])

    def is_answered(self, page: str) -> bool:
        return all(kind in self.answered for kind in PARTS.get(page, (page,)))

    def questions(self) -> list:
        """The questions to ask, in order, ending with the review. Quick setup leaves most of them out."""
        pages = self.all_questions()
        if self.quick and self.mode != "update":
            asked = quick_kinds(self.catalog, self.picks) | {"project", "group", "review", *NAMED.values()}
            return [page for page in pages if page in asked]
        return pages

    def all_questions(self) -> list:
        """Every question that applies to the answers so far, asked or not."""
        if self.mode == "update":
            return ["project", "review"]
        kinds = [k for k in ASKED if (k != "target" or self.show_targets()) and (k not in ("guide", "privacy") or self.options(k))
                 and (k not in PARTS or all(self.options(part) for part in PARTS[k]))]
        for kind, page in NAMED.items():
            asked_on = next((shared for shared, parts in PARTS.items() if kind in parts), kind)
            if asked_on in kinds and self.unlisted(kind):
                kinds.insert(kinds.index(asked_on) + 1, page)
        if self.group and len(self.types()) == 1:
            kinds.remove("category")
        kinds.insert(0, "group")
        return ["project", *kinds, "branding", "review"]

    def next_unanswered(self) -> str | None:
        """The first question that still needs an answer, or None when the review can be shown."""
        for page in self.questions():
            if page == "project" and self.details_problem():
                return page
            if page == "group" and self.group is None:
                return page
            if page in NAMED.values() and self.name_problem(page):
                return page
            if page == "branding" and self.brand_problem():
                return page
            if page in ASKED and (not self.is_answered(page) or self.choice_problem(page)):
                return page
        return None

    def normalize(self):
        """Drop any answer that earlier answers make impossible, in question order."""
        for kind in ORDER:
            if kind in self.picks:
                allowed = {o.id for o in self.options(kind)}
                self.picks[kind] = [i for i in self.picks[kind] if i in allowed]

    def explain(self, kind, ident):
        layer = self.catalog[f"{kind}:{ident}"]
        return layer.label, layer.data.get("description", ""), guide.explanation(layer)

    # ---- project details -----------------------------------------------
    def project_folder(self):
        if self.mode == "new":
            folder = self.folder or default_folder(self.name or "")
            return Path(self.parent or ".").expanduser() / folder if folder else None
        return Path(self.project).expanduser() if self.project else None

    def details_problem(self):
        """Plain reason the project page cannot continue, or None."""
        if self.mode == "new":
            if not self.name.strip():
                return "Give the project a name."
            if not Path(self.parent or "").expanduser().is_dir():
                return "Choose a location that exists."
            return None
        folder = self.project_folder()
        if folder is None or not folder.is_dir():
            return "Choose an existing project folder."
        if self.mode == "update" and not (folder / ".project.json").is_file():
            return "This folder was not set up with Scaff It (it has no .project.json). Use 'Add Scaff It to an existing project' instead."
        return None

    def choice_problem(self, kind):
        if kind == "category" and not self.picks.get("category"):
            return "Choose what you are making."
        if kind == "platform" and not self.picks.get("platform"):
            return "Choose at least one place people will use your project."
        if kind == "versioning" and not self.picks.get("versioning"):
            return "Choose how versions are numbered."
        if kind == "privacy" and not self.picks.get("privacy"):
            return "Choose the closest answer, or Not sure yet."
        if kind == "guide" and not self.picks.get("guide"):
            return "Choose a kind of guide, or No user guide."
        if kind in PARTS and not all(self.picks.get(part) for part in PARTS[kind]):
            return "Choose when to update the guide, and a style."
        if kind == "target" and self.target_required() and not self.picks.get("target"):
            return "This kind of project runs inside another program; choose which one."
        return None

    def choices(self):
        picks = {k: list(v) for k, v in self.picks.items() if k in ORDER}
        host, tech, own, style = (self.unlisted(kind) for kind in NAMED)
        typed = {"names": {ref: name for ref, name in ((host, self.host_name), (tech, self.tech_name),
                                                       (own, self.version_name), (style, self.guide_words)) if ref},
                 "brand": self.brand(), "guide_language": self.language(),
                 "versions": {host: self.host_version} if host else {}}
        if self.mode == "existing":
            folder = self.project_folder()
            name = self.name.strip() or folder.name
            return Choices(name=name, folder=folder.name, picks=picks, **typed, git=False,
                           description=self.description.strip()), str(folder.parent)
        name = self.name.strip()
        return (Choices(name=name, folder=self.folder or default_folder(name), picks=picks, **typed,
                        git=self.git, git_workflow=self.workflow, first_commit=self.git and self.first_commit,
                        description=self.description.strip()), self.parent)

    # ---- review --------------------------------------------------------
    def plan(self):
        try:
            if self.mode == "update":
                return self._plan_update()
            for kind in ("category", "platform", "stack", "ai"):
                self.picks.setdefault(kind, [])
            self.normalize()
            choices, parent = self.choices()
            res = resolve(choices, self.catalog, parent)
        except ResolveError as exc:
            return Plan(problems=list(exc.problems))
        except (update.UpdateError, OSError, ValueError) as exc:
            return Plan(problems=[str(exc)])
        rows = guide.choice_summary(res.layers, res.implied, choices.git if self.mode == "new" else None,
                                    choices.git_workflow)
        notes = [w for w in res.warnings]
        if self.mode == "existing":
            try:
                additions = adoption.plan(res)
            except ValueError as exc:
                return Plan(rows=rows, problems=[str(exc)])
            notes.append("Only missing files are added. Existing files, folders and Git settings are left as they are.")
            return Plan(rows, sorted(additions.files), additions.preserved, "", notes, [], additions)
        state, details = classify_target(res)
        if state == "conflict":
            return Plan(rows, problems=["The project folder already has other files in it, so nothing will be "
                                        "written there. Choose another name or location."] + details[:5])
        if state == "resumable":
            notes.append("The folder already has some of these files from an earlier attempt; they are kept.")
        return Plan(rows, sorted(res.files), [], render_tree(res), notes, [], res)

    def _plan_update(self):
        result = update.plan(self.project_folder())
        text = io.StringIO()
        update.preview(result, out=text)
        files = sorted(result.add) + sorted(result.refresh)
        notes = ["Files you have edited are kept as they are; nothing is deleted."]
        if not result.changes and not result.descriptor:
            notes = ["This project is already up to date. Nothing will change."]
        return Plan([], files, list(result.edited), text.getvalue().strip(), notes, [], result)

    # ---- create --------------------------------------------------------
    def create(self, plan):
        """Write the plan. Raises ApplyError (with what was written) or ValueError on failure."""
        if not plan.ok:
            raise ValueError("This plan has problems; go back and change your answers.")
        if self.mode == "update":
            update.apply(plan.detail)
            root = plan.detail.root
            messages = [f"Updated {root}: {len(plan.detail.add)} added, {len(plan.detail.refresh)} refreshed. "
                        "Files you edited were kept."]
            messages += self._hook_note(plan.detail.add)
            return Outcome(root, messages, [], created=False)
        if self.mode == "existing":
            adoption.apply(plan.detail)
            root = plan.detail.resolved.root
            messages = [f"Added {len(plan.detail.files)} file(s) to {root}. Existing files were not changed."]
            messages += self._hook_note(plan.detail.files)
            return Outcome(root, messages, guide.first_session_steps(plan.detail.resolved.layers))
        res = plan.detail
        apply(res)
        bad = verify(res)
        if bad:
            raise ValueError("The written files do not match the plan: " + "; ".join(bad[:3]))
        messages = [f"Created {res.root} with {len(res.files)} files."]
        if res.choices.git:
            messages += self._git(res)
        messages.append("Nothing was installed, uploaded or sent anywhere.")
        return Outcome(res.root, messages, guide.first_session_steps(res.layers))

    def _hook_note(self, files):
        if any(p.startswith(HOOKS_DIR + "/") for p in files):
            return [f"To turn on the commit check, run this in the project folder: git config core.hooksPath {HOOKS_DIR}"]
        return []

    def _git(self, res):
        ok, message = gitops.init(res.root, commit_follows=res.choices.first_commit)
        messages = [message]
        if not ok:
            return messages
        findings, _ = safety.scan(res.root)
        safe = not [f for f in findings if f[0] == "FAIL"]
        if res.choices.first_commit:
            messages.append(gitops.first_commit(res.root)[1] if safe
                            else "The first snapshot was not saved because the safety check found a problem.")
        hooks = sorted(p for p in res.files if p.startswith(HOOKS_DIR + "/") and not p.rsplit("/", 1)[-1].startswith("."))
        if hooks:
            for rel in hooks:
                path = res.root / rel
                path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            messages.append(gitops.use_hooks_dir(res.root, HOOKS_DIR)[1])
        return messages
