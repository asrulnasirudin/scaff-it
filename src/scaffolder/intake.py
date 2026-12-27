"""INTAKE: turn flags and menu answers into Choices. Menus are generated from the layer catalog.

Every step can be answered by a command-line option or interactively, and can be asked again
later (Modify/Back in the preview). Each answer remembers where it came from:
user (typed or passed), default (accepted a default), inferred, detected.
"""
import shutil
import sys
import textwrap

from .guide import WORKFLOW_GUIDANCE, grouped
from .layers import is_recommended, layers_of, requirement_met
from .resolve import BRAND_KEYS, Choices, clean_label, default_folder, git_workflows
from .theme import paint

STEPS = ("name", "location", "description", "category", "platform", "target", "stack", "state",
         "ai", "distribution", "privacy", "versioning", "guide", "guide_when", "guide_style", "features", "branding", "git")
KIND_STEPS = {"category": "category", "platform": "platform", "target": "target", "stack": "stack",
              "state": "state", "ai": "ai", "distribution": "distribution", "privacy": "privacy", "versioning": "versioning",
              "guide": "guide", "guide_when": "guide_when", "guide_style": "guide_style"}
# Newer than the other questions: commands written before they existed get the default.
NEWER = ("privacy", "versioning", "guide", "guide_when", "guide_style")
MULTI = {"platform", "target", "stack", "ai"}
TITLES = {"category": "Project category", "platform": "Platform(s)", "target": "Host application(s)",
          "stack": "Technology stack", "state": "Project state", "ai": "AI coding tools",
          "distribution": "Distribution (how it is delivered)", "privacy": "Information about people", "versioning": "Version numbers",
          "guide": "User guide", "guide_when": "When to update the user guide", "guide_style": "User guide style",
          "branding": "Credits and branding"}
NONE_WORD = {"stack": "undecided", "target": "none", "ai": "none", "platform": "none"}
GUIDANCE = {
    "name": "What would you like to call this project? Its folder name is based on this answer.",
    "location": "The parent folder is where the new project folder will be created.",
    "description": "Describe what you are making in one short sentence, or leave it blank for now.",
    "category": "What kind of project are you making? Choose the closest match.",
    "platform": "Where will people use the finished project? You can choose more than one.",
    "target": "A host application is another program your project runs inside. A standalone project can use none.",
    "stack": "A technology stack is the set of languages and tools used to build your project. If you are unsure, choose undecided; nothing is installed here.",
    "state": "This creation workflow starts a new project. To add missing scaffolding to an existing project, choose that option in the main launcher.",
    "ai": "Which coding assistants will you use? This adds project instructions for them. You can choose more than one, or none.",
    "distribution": "How do you expect to share the finished project? This records the plan; it does not build or publish anything.",
    "privacy": "Will your project handle information about people, such as customers or visitors? If so, privacy laws such as PDPA may apply, and the documents to prepare for them are added.",
    "versioning": "How should versions be numbered? AI assistants raise the version after every successful build and update it in the project and its documents.",
    "guide": "Should your AI assistant write a guide for the people who use the product?",
    "guide_when": "When should the user guide be updated?",
    "guide_style": "How should the user guide sound?",
    "branding": "Who made this? The name and credit line appear in the README, user guide and other places. Anything you type here becomes public if you publish the project.",
    "features": "Optional folders and guidance for working files, private settings, or feedback from testers.",
    "git": "Choose whether to keep local change history, how work is organized, and whether to save a first snapshot.",
}
NONE_GUIDANCE = {
    "stack": "Decide the languages and tools later; no technology-specific setup is chosen.",
    "target": "This project does not run inside another program.",
    "ai": "Do not add instructions for a particular coding assistant.",
    "platform": "Leave the intended devices or operating systems unspecified for now.",
}


NAME_GUIDANCE = {
    "target": "Type the program's full name, as its maker writes it.",
    "stack": "Type what you will build with. Add the version if you know it.",
    "versioning": "Describe your version system in a few words, such as: Rev A, Rev B, Rev C.",
    "guide_style": "Describe the tone and style in a few words, such as: playful, short, for teenagers.",
}


class IntakeError(Exception):
    pass


def _ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        raise IntakeError(f"No answer available for: {prompt.strip()} (pass it as a command-line option)")


def _ask_optional(prompt, default=""):
    """Ask, but quietly use the default when no input is available (non-interactive runs)."""
    try:
        return input(prompt).strip()
    except EOFError:
        return default


def _yes_no(prompt, default, out):
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        try:
            text = input(prompt + suffix).strip().lower()
        except EOFError:
            return default, "default"
        if not text:
            return default, "default"
        if text in ("y", "yes"):
            return True, "user"
        if text in ("n", "no"):
            return False, "user"
        print("Please answer y or n.", file=out)


def quick_kinds(catalog, picks) -> set:
    """What Quick setup asks: the type, the AI tools, and whatever the type says cannot be guessed."""
    return {"category", "ai"} | {k for i in picks.get("category", []) if f"category:{i}" in catalog
                                 for k in catalog[f"category:{i}"].data.get("quick_asks", [])}


def this_computer(options) -> list:
    """The option for the computer this runs on, when nothing better is known."""
    return [o.id for o in options if o.data.get("system") and sys.platform.startswith(o.data["system"])][:1]


def _truthy(text):
    return text.strip().lower() in ("y", "yes", "true", "1", "on")


class Intake:
    def __init__(self, args, catalog, out=None):
        self.a, self.cat, self.out = args, catalog, out or sys.stdout
        self.name = self.folder = self.parent = None
        self.description = ""
        self.picks, self.versions, self.names, self.sources = {}, {}, {}, {}
        self.git, self.git_workflow, self.first_commit = True, "simple", False
        self.brand, self.guide_language = {}, ""
        self.quick = bool(getattr(args, "quick", False))      # ask only the essentials, once
        self.flags = {"category": args.category, "platform": args.platform, "target": args.target,
                      "stack": args.stack, "state": args.state, "ai": args.ai,
                      "distribution": args.distribution, **{kind: getattr(args, kind, None) for kind in NEWER}}

    def _paragraph(self, text: str, indent: int = 2) -> None:
        width = max(20, min(88, shutil.get_terminal_size(fallback=(88, 24)).columns - 2))
        padding = " " * indent
        print(textwrap.fill(text, width=width, initial_indent=padding,
                            subsequent_indent=padding), file=self.out)

    def _heading(self, title: str, step: str | None = None) -> None:
        width = max(20, min(88, shutil.get_terminal_size(fallback=(88, 24)).columns - 2))
        print("\n\n" + "=" * width, file=self.out)
        if step is not None and not self.quick:
            self._paragraph(f"QUESTION {STEPS.index(step) + 1} OF {len(STEPS)}", indent=0)
        print(paint(textwrap.fill(title, width=width), out=self.out), file=self.out)
        print("=" * width + "\n", file=self.out)

    def _option(self, label: str, description: str) -> None:
        print(file=self.out)
        self._paragraph(label)
        if description:
            self._paragraph(description, indent=5)

    # ---- running -------------------------------------------------------
    def run(self):
        for step in STEPS:
            self.ask(step, use_flags=True)
        self.quick = False                                    # answers changed later are asked in full

    def ask(self, step, use_flags=False):
        if step in KIND_STEPS:
            self._step_kind(step, use_flags)
        else:
            getattr(self, f"_step_{step}")(use_flags)

    def result(self):
        return (Choices(name=self.name.strip(), folder=self.folder, picks=self.picks, versions=self.versions,
                        names=self.names,
                        sources=dict(self.sources), git=self.git, git_workflow=self.git_workflow,
                        first_commit=self.first_commit, description=self.description, brand=dict(self.brand),
                        guide_language=self.guide_language if self.picks.get("guide_style") else ""), self.parent)

    def summary(self):
        """Current answers, for the Modify menu."""
        labels = lambda kind: ", ".join(self.picks.get(kind, [])) or "(none)"
        return {
            "name": self.name, "location": self.parent, "description": self.description or "(none)",
            "category": labels("category"), "platform": labels("platform"), "target": self._named("target") or "(none)",
            "stack": self._named("stack") or "undecided",
            "state": labels("state"), "ai": labels("ai"), "distribution": labels("distribution"),
            "privacy": labels("privacy"), "versioning": self._named("versioning") or "(none)",
            "guide": labels("guide"), "guide_when": labels("guide_when"),
            "guide_style": self._named("guide_style") or "(none)",
            "branding": self.brand.get("name") or "(none)",
            "features": labels("feature"),
            "git": (f"yes, {self.git_workflow}" + (", first commit" if self.first_commit else "")) if self.git else "no",
        }

    def _named(self, kind):
        return ", ".join(self.names.get(f"{kind}:{i}", i) for i in self.picks.get(kind, []))

    # ---- simple steps --------------------------------------------------
    def _step_name(self, use_flags):
        if use_flags and self.a.name:
            self.name, self.sources["name"] = self.a.name, "user"
        else:
            self._heading("Project name", "name")
            self._paragraph(GUIDANCE["name"])
            self.name, self.sources["name"] = _ask("\nProject name: "), "user"
        if not self.name.strip():
            raise IntakeError("A project name is required.")
        if use_flags and self.a.folder:
            self.folder, self.sources["folder"] = self.a.folder, "user"
        else:
            self.folder, self.sources["folder"] = default_folder(self.name), "default"

    def _step_location(self, use_flags):
        if use_flags and self.a.out is not None:
            self.parent = self.a.out
        else:
            self._heading("Project location", "location")
            self._paragraph(GUIDANCE["location"])
            self._paragraph("Press Enter to use the current folder.")
            self.parent = _ask("\nParent folder: ") or "."
        self.sources["location"] = "user"

    def _step_description(self, use_flags):
        if use_flags and self.a.description is not None:
            self.description = self.a.description
            self.sources["description"] = "user"
        elif self.quick:
            self.sources["description"] = "default"
        else:
            self._heading("Project description", "description")
            self._paragraph(GUIDANCE["description"])
            self.description = _ask_optional("\nDescription (Enter to skip): ")
            self.sources["description"] = "user" if self.description else "default"

    # ---- menu steps ----------------------------------------------------
    def _plausible(self, layer):
        refs = {f"{k}:{i}" for k, ids in self.picks.items() for i in ids}
        asked = set(self.picks)
        for chosen in self._selected():                       # a type may offer only some options of a kind
            offered = [r for r in chosen.data.get("offers", []) if r.startswith(layer.kind + ":")]
            if offered and layer.ref not in offered:
                return False
        # "suits" only hides poor matches here; unlike "requires" it never rejects a project that has one.
        for req in layer.data.get("requires", []) + layer.data.get("suits", []):
            undecided = any(x.split(":")[0] not in asked for x in req.split("|"))
            if not undecided and not requirement_met(req, refs):
                return False
        for con in layer.data.get("conflicts", []):
            for alt in con.split("|"):
                kind, _, ident = alt.partition(":")
                if kind in asked and (any(r.startswith(kind + ":") for r in refs) if ident == "*" else alt in refs):
                    return False
        return True

    def _selected(self):
        return [self.cat[ref] for k, ids in self.picks.items() for i in ids if (ref := f"{k}:{i}") in self.cat]

    def _defaults(self, kind, options):
        ids = [o.id for o in options]
        rec = []
        for layer in self._selected():                        # unknown ids are reported later, by resolve
            for r in layer.data.get("recommends", []):
                rk, _, ri = r.partition(":")
                if rk == kind and ri in ids and ri not in rec:
                    rec.append(ri)
        if rec:
            return rec if kind in MULTI else rec[:1]
        flagged = [o.id for o in options if o.data.get("default")]
        return flagged[:1] if flagged else []

    def _parse(self, text, options, multi):
        by_id = {o.id: o.id for o in options}
        result = []
        for tok in [t.strip() for t in text.replace(" ", ",").split(",") if t.strip()]:
            if multi and tok.lower() in ("0", "none", "undecided"):
                return []
            if tok.isdigit() and 1 <= int(tok) <= len(options):
                ident = options[int(tok) - 1].id
            elif tok.lower() in by_id:
                ident = tok.lower()
            else:
                raise IntakeError(f"'{tok}' is not one of the choices.")
            if ident not in result:
                result.append(ident)
        if not multi and len(result) != 1:
            raise IntakeError("Choose exactly one.")
        return result

    def _from_flag(self, kind, flag):
        if kind == "target":
            ids = []
            for tok in flag.split(","):
                tok = tok.strip()
                if not tok or tok.lower() == "none":
                    continue
                ident, _, ver = tok.partition("@")
                ident, _, name = (part.strip() for part in ident.partition("="))
                ids.append(ident.lower())
                if name:
                    self.names[f"target:{ident.lower()}"] = name
                if ver:
                    self.versions[f"target:{ident.lower()}"] = ver
            return ids
        if kind in MULTI and flag.strip().lower() in ("none", "undecided"):
            return []
        ids = []
        parts = [flag] if kind in NEWER else flag.split(",")          # a described system may hold commas
        for tok in filter(None, (t.strip() for t in parts)):
            ident, _, name = (part.strip() for part in tok.partition("="))
            ids.append(ident.lower())
            if name:
                self.names[f"{kind}:{ident.lower()}"] = name
        return ids

    def _step_kind(self, kind, use_flags):
        flag = self.flags[kind] if use_flags else None
        if flag is not None:
            self.picks[kind], self.sources[kind] = self._from_flag(kind, flag), "user"
        else:
            self._menu_step(kind)
        for ident in self.picks[kind]:
            layer = self.cat.get(f"{kind}:{ident}")
            if layer and layer.data.get("ask_name"):
                if flag is None:                              # chosen again: ask again
                    self.names.pop(layer.ref, None)
                    self.versions.pop(layer.ref, None)
                self._ask_name(layer)
        if kind == "guide_style" and self.picks[kind]:
            given = getattr(self.a, "guide_language", None) if use_flags else None
            self.guide_language = given if given is not None else "" if self.quick else _ask_optional(
                "\nLanguage of the guide (Enter to decide later): ")
        if kind == "target":
            for ident in self.picks.get("target", []):
                ref = f"target:{ident}"
                layer = self.cat.get(ref)
                if layer and layer.data.get("ask_version") and ref not in self.versions:
                    self._heading(f"{self.names.get(ref, layer.label)}: version")
                    self._paragraph("Use the version number shown in the program's About screen. Leave it blank if you do not know it.")
                    self.versions[ref] = _ask_optional(
                        "\nVersion (e.g. 5.2; Enter to skip): ")

    def _ask_name(self, layer):
        """Ask what an unlisted choice stands for."""
        if self.names.get(layer.ref):
            return
        self._heading(f"{layer.label}: name")
        self._paragraph(NAME_GUIDANCE[layer.kind])
        while not self.names.get(layer.ref):
            self.names[layer.ref] = clean_label(_ask("\nName: "))
            if not self.names[layer.ref]:
                print("Please type a name.", file=self.out)

    def _menu_step(self, kind):
        out = self.out
        options = [l for l in layers_of(self.cat, kind) if self._plausible(l)]
        headings = {}
        if kind == "category":                                # show types under their broad kind
            groups = grouped(options)
            options = []
            for g in groups:                                  # a type in two groups is listed once
                new = [t for t in g.types if t not in options]
                if new:
                    headings[new[0].id] = g.label
                options += new
        multi = kind in MULTI
        defaults = self._defaults(kind, options)
        needs_target = kind == "target" and any(
            r.startswith("target:") for i in self.picks.get("category", [])
            for r in self.cat[f"category:{i}"].data.get("requires", []))
        if not options:
            self.picks[kind], self.sources[kind] = [], "default"
            return
        if len(options) == 1 and not multi and defaults:
            self.picks[kind], self.sources[kind] = [options[0].id], "default"
            return
        if self.quick and kind not in quick_kinds(self.cat, self.picks):
            self.picks[kind] = defaults or (this_computer(options) if kind == "platform" else [])
            self.sources[kind] = "default"
            return
        self._heading(TITLES[kind], kind)
        self._paragraph(GUIDANCE[kind])
        for n, o in enumerate(options, 1):
            mark = "  (default)" if o.id in defaults else ""
            if o.id in headings:
                print("\n" + paint(headings[o.id].upper(), out=out), file=out)
            self._option(f"{n}) {o.label} [{o.id}]{mark}", o.data.get("description", ""))
        none_word = NONE_WORD.get(kind, "none")
        if multi and not needs_target:
            advised = kind == "stack" and any(
                self.cat[f"category:{i}"].data.get("suggest_undecided") for i in self.picks.get("category", []))
            self._option(f"0) {none_word.capitalize()}" + ("  (recommended)" if advised else ""), NONE_GUIDANCE[kind])
        print(file=out)
        if defaults:
            default_names = ", ".join(o.label for o in options if o.id in defaults)
            self._paragraph(f"Press Enter to keep: {default_names}.")
        elif multi:
            if needs_target:
                self._paragraph("Choose at least one program; this project needs a host application.")
            else:
                self._paragraph(f"Press Enter for {none_word}.")
        else:
            self._paragraph("Choose one option; there is no default.")
        hint = ("numbers or ids, comma-separated; Enter = " + ("default" if defaults else none_word)) if multi \
            else "number or id; Enter = default"
        hint = hint.replace("ids", "names in brackets").replace("id;", "name in brackets;")
        if needs_target and not defaults:
            hint = "numbers or names in brackets, comma-separated; at least one required"
        elif not multi and not defaults:
            hint = "number or name in brackets"
        self._paragraph(f"Choose by {hint}.")
        prompt = "\nYour choice: "
        while True:
            text = _ask_optional(prompt) if kind in NEWER and defaults else _ask(prompt)
            if not text:
                if not multi and not defaults:
                    print("Please choose one.", file=out)
                    continue
                chosen, src = list(defaults), ("default" if defaults else "user")
            else:
                try:
                    chosen, src = self._parse(text, options, multi), "user"
                except IntakeError as e:
                    print(e, file=out)
                    continue
            if needs_target and not chosen:
                print("Please choose a host application.", file=out)
                continue
            self.picks[kind], self.sources[kind] = chosen, src
            return

    # ---- features and git ---------------------------------------------
    def _step_features(self, use_flags):
        options = [o for o in layers_of(self.cat, "feature") if self._plausible(o)]
        if not options:
            self.picks["feature"], self.sources["features"] = [], "default"
            return
        flag = self.a.features if use_flags else None
        if flag is not None:
            ids = [] if flag.strip().lower() == "none" else [t.strip().lower() for t in flag.split(",") if t.strip()]
            self.picks["feature"], self.sources["features"] = ids, "user"
            return
        if self.quick:
            self.picks["feature"] = [o.id for o in options if is_recommended(o, self._selected())]
            self.sources["features"] = "default"
            return
        chosen, src = [], "default"
        self._heading("Optional extras", "features")
        self._paragraph("Each extra is optional. Yes adds it; No leaves it out. Press Enter for No.")
        for number, o in enumerate(options, 1):
            mark = " (recommended)" if is_recommended(o, self._selected()) else ""
            self._heading(f"OPTIONAL EXTRA {number} OF {len(options)}: {o.label}{mark}")
            self._paragraph(o.data.get("description", ""))
            ans, how = _yes_no("\nInclude this extra?", False, self.out)
            if ans:
                chosen.append(o.id)
            if how == "user":
                src = "user"
        self.picks["feature"], self.sources["features"] = chosen, src

    def _step_branding(self, use_flags):
        flags = {key: getattr(self.a, f"brand_{key}", None) for key in BRAND_KEYS}
        if use_flags and any(value is not None for value in flags.values()):
            self.brand, self.sources["branding"] = {k: v for k, v in flags.items() if v}, "user"
            return
        if self.quick:
            self.sources["branding"] = "default"
            return
        self._heading("Credits and branding", "branding")
        self._paragraph(GUIDANCE["branding"])
        self.brand = {"name": _ask_optional("\nCreator or company name (Enter to skip): ")}
        self.sources["branding"] = "user" if self.brand["name"] else "default"
        if not self.brand["name"]:
            self.brand = {}
            return
        for key, prompt in (("credit", "Copyright or credit line (Enter for the usual one): "),
                            ("contact", "Website or contact (Enter to skip): "),
                            ("colours", "Brand colours (Enter to skip): ")):
            self.brand[key] = _ask_optional("\n" + prompt)

    def _step_git(self, use_flags):
        a = self.a
        if use_flags and a.no_git:
            self.git, self.sources["git"] = False, "user"
        elif use_flags and (a.git_workflow or a.first_commit or a.git):
            self.git, self.sources["git"] = True, "user"
        elif self.quick:
            self.git, self.sources["git"] = True, "default"
        else:
            self._heading("Git: local change history", "git")
            self._paragraph("Git keeps a history of changes on your computer. Yes prepares that history; No leaves Git out. Neither choice uploads your project.")
            self.git, self.sources["git"] = _yes_no("\nSet up Git?", True, self.out)
        workflows = git_workflows()
        if use_flags and a.git_workflow:
            self.git_workflow, self.sources["git_workflow"] = a.git_workflow, "user"
        elif self.git and not self.quick:
            self._heading("Git workflow")
            self._paragraph("How should future work be organized? This records instructions; it does not create branches or extra working folders.")
            for n, w in enumerate(workflows, 1):
                self._option(f"{n}) {w}" + ("  (default)" if w == "simple" else ""), WORKFLOW_GUIDANCE.get(w, ""))
            self._paragraph("Choose a number or name. Press Enter for simple.")
            text = _ask_optional("\nYour choice: ")
            if not text:
                self.git_workflow, self.sources["git_workflow"] = "simple", "default"
            else:
                pick = workflows[int(text) - 1] if text.isdigit() and 1 <= int(text) <= len(workflows) else text.lower()
                self.git_workflow, self.sources["git_workflow"] = pick, "user"
        else:
            self.git_workflow, self.sources["git_workflow"] = "simple", "default"
        if use_flags and a.first_commit:
            self.first_commit, self.sources["first_commit"] = True, "user"
        elif self.git and not self.quick:
            self._heading("Git: first saved snapshot")
            self._paragraph("A commit is a saved snapshot in Git history. Yes saves the generated files after checking them; No lets you review and save later. Enter means No.")
            self.first_commit, self.sources["first_commit"] = _yes_no(
                "\nSave the first snapshot now?", False, self.out)
        else:
            self.first_commit, self.sources["first_commit"] = False, "default"
