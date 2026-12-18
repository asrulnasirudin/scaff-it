"""Logic behind the setup window, kept free of widgets so it can be tested without a display.

The window only collects answers; planning, writing and checking reuse the same functions as the
text menu (resolve, classify_target, apply, adoption, update), so the safety behaviour is shared.
"""
import io
import stat
from argparse import Namespace
from dataclasses import dataclass, field
from pathlib import Path

from .. import adoption, gitops, guide, safety, update
from ..apply import apply, classify_target, render_tree, verify
from ..intake import Intake
from ..layers import layers_of, load_catalog
from ..resolve import Choices, ResolveError, default_folder, resolve

ORDER = ("category", "platform", "target", "stack", "state", "ai", "distribution", "feature")
MODES = ("new", "existing", "update")
HOOKS_DIR = ".githooks"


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
    def __init__(self, mode="new", catalog=None):
        if mode not in MODES:
            raise ValueError(f"Unknown mode {mode!r}")
        self.mode = mode
        base = catalog or load_catalog()
        self.catalog = adoption.existing_catalog(base) if mode == "existing" else base
        self.name, self.description, self.parent, self.folder = "", "", str(Path.home()), ""
        self.project = ""                                   # existing/update: the project folder
        self.picks = {"state": ["existing" if mode == "existing" else "new"]}
        self.git, self.workflow, self.first_commit = mode == "new", "simple", False
        self._intake = Intake(Namespace(**{k: None for k in (
            "category", "platform", "target", "stack", "state", "ai", "distribution")}), self.catalog)
        for kind in ("distribution", "feature"):
            self.picks[kind] = self.defaults(kind)

    # ---- options ------------------------------------------------------
    def _earlier(self, kind):
        return {k: v for k, v in self.picks.items() if ORDER.index(k) < ORDER.index(kind)}

    def options(self, kind):
        """Visible, compatible options for a kind, given the earlier answers."""
        self._intake.picks = self._earlier(kind)
        return [o for o in layers_of(self.catalog, kind) if self._intake._plausible(o)]

    def defaults(self, kind):
        options = self.options(kind)
        if kind == "feature":
            return [o.id for o in options if o.data.get("recommended")]
        self._intake.picks = self._earlier(kind)
        return self._intake._defaults(kind, options)

    def target_required(self):
        return any(r.startswith("target:") for i in self.picks.get("category", [])
                   for r in self.catalog[f"category:{i}"].data.get("requires", []))

    def show_targets(self):
        return bool(self.picks.get("category")) and bool(self.options("target"))

    def set_pick(self, kind, ids):
        """Record an answer and drop later answers it made impossible."""
        self.picks[kind] = list(ids)
        for later in ORDER[ORDER.index(kind) + 1:]:
            if later not in self.picks:
                continue
            allowed = {o.id for o in self.options(later)}
            kept = [i for i in self.picks[later] if i in allowed]
            if later in ("distribution",) and not kept:
                kept = self.defaults(later)
            self.picks[later] = kept

    def confirm(self, kind):
        """Record the answer shown on a page, even an empty one, so later choices are checked against it."""
        self.set_pick(kind, self.picks.get(kind, []))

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
        if kind == "target" and self.target_required() and not self.picks.get("target"):
            return "This kind of project runs inside another program; choose which one."
        return None

    def choices(self):
        picks = {k: list(v) for k, v in self.picks.items() if k in ORDER}
        if self.mode == "existing":
            folder = self.project_folder()
            name = self.name.strip() or folder.name
            return Choices(name=name, folder=folder.name, picks=picks, versions={}, git=False,
                           description=self.description.strip()), str(folder.parent)
        name = self.name.strip()
        return (Choices(name=name, folder=self.folder or default_folder(name), picks=picks, versions={},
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
        ok, message = gitops.init(res.root)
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
