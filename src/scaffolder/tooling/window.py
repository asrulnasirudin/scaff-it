"""Guided setup window for people new to AI coding assistants.

Each page asks one kind of question, explains every option in plain words, and shows what a choice
will do to the project. Nothing is written until the review page is accepted.
"""
import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .. import guide
from ..apply import ApplyError
from ..layers import ROOT, load_catalog
from ..resolve import default_folder
from ..theme import BURGUNDY, CREAM, GOLD, INK, RED
from .wizard import Wizard

PANEL = "#E6DCBE"
MUTED = "#5C4A3C"
ERROR = "#8A1C2C"
FONT = "Segoe UI"
WRAP = 540

PAGES = {
    "new": ("welcome", "project", "making", "building", "ai", "extras", "review", "done"),
    "existing": ("welcome", "project", "making", "building", "ai", "extras", "review", "done"),
    "update": ("welcome", "project", "review", "done"),
}
TITLES = {"welcome": "Welcome", "project": "Your project", "making": "What you are making",
          "building": "How it will be built", "ai": "AI coding tools", "extras": "Extras and safety",
          "review": "Check your choices", "done": "Ready"}
HELP = {
    "welcome": "Scaff It prepares a project folder so AI coding assistants understand your project from the "
               "first message: what it is, where files go, how to check their work and what is off-limits.\n\n"
               "Nothing is installed or uploaded, and nothing is written until you confirm on the last page.",
    "project": "The name becomes the folder name and appears in the project documents. A one-sentence "
               "description helps your AI assistant; you can change it later.",
    "making": "Choose the closest match. It decides which planning documents and questions your project "
              "starts with. If nothing fits, choose Generic / undecided.",
    "building": "If you are not sure, keep Undecided. Your AI assistant can help you choose later, and "
                "nothing is installed now.",
    "ai": "Choose the assistants you will use. Scaff It writes instructions they read automatically; it does "
          "not install, sign in to or connect them. Every assistant also reads the shared AGENTS.md.",
    "extras": "Extras add folders, guidance and safety checks. Recommended ones are already ticked. "
              "More options covers how you will share the project and change history.",
    "review": "This is everything that will happen. Go Back to change any answer. Nothing has been written yet.",
    "done": "Your project is ready. START-HERE.md in the project folder repeats these steps and explains each "
            "choice you made.",
}
TERMS = {
    "welcome": ("ai_assistant", "agents_md"),
    "project": ("project_spec",),
    "making": ("platform", "host_application"),
    "building": ("stack",),
    "ai": ("ai_assistant", "agents_md", "workflow"),
    "extras": ("secret", "private_data", "git", "commit", "branch", "github", "pull_request", "distribution", "evals"),
    "review": ("agents_md", "project_spec"),
    "done": ("ai_assistant", "project_spec", "workflow", "prompt_injection"),
}
MODE_TEXT = {
    "new": ("Create a new project (recommended)",
            "Start a fresh project folder with instructions for your AI tools, a project description to fill in "
            "and safety rules."),
    "existing": ("Add Scaff It to an existing project",
                 "Add the missing instruction files and folders to a project you already have. Existing files are "
                 "never changed."),
    "update": ("Update a project made with Scaff It",
               "Add files from newer versions of Scaff It and refresh the ones you have not edited."),
}


def _sharp_text():
    """Ask Windows to render at the screen's real resolution instead of blurry scaling."""
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


class SetupWindow:
    def __init__(self, root=None, catalog=None):
        if root is None:
            _sharp_text()
        self.root = root or tk.Tk()
        self.catalog = catalog or load_catalog()
        self.glossary = guide.load_glossary()
        self.mode = tk.StringVar(master=self.root, value="new")
        self.wizard = Wizard("new", self.catalog)
        self.index, self.plan, self.outcome, self.more = 0, None, None, False
        self._style()
        self._layout()
        self.render()

    # ---- frame ----------------------------------------------------------
    def _style(self):
        self.root.title("Scaff It")
        self.scale = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
        self.wrap = self.px(WRAP)
        self.root.geometry(f"{self.px(1000)}x{self.px(720)}")
        self.root.minsize(self.px(840), self.px(580))
        self.root.configure(background=CREAM)
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".", background=CREAM, foreground=INK, font=(FONT, 10))
        s.configure("TFrame", background=CREAM)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("Header.TFrame", background=BURGUNDY)
        s.configure("TLabel", background=CREAM, foreground=INK)
        s.configure("Muted.TLabel", foreground=MUTED, font=(FONT, 9))
        s.configure("Title.TLabel", font=(FONT, 16, "bold"))
        s.configure("Section.TLabel", foreground=BURGUNDY, font=(FONT, 11, "bold"))
        s.configure("Error.TLabel", foreground=ERROR)
        s.configure("Header.TLabel", background=BURGUNDY, foreground=CREAM, font=(FONT, 13, "bold"))
        s.configure("HeaderStep.TLabel", background=BURGUNDY, foreground=GOLD, font=(FONT, 10))
        s.configure("Panel.TLabel", background=PANEL)
        s.configure("PanelTitle.TLabel", background=PANEL, foreground=BURGUNDY, font=(FONT, 11, "bold"))
        s.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED, font=(FONT, 9, "bold"))
        s.configure("Term.TLabel", background=PANEL, foreground=RED, font=(FONT, 9, "underline"))
        for widget in ("TRadiobutton", "TCheckbutton"):
            s.configure(widget, background=CREAM, font=(FONT, 10, "bold"), indicatorsize=self.px(13))
            s.map(widget, background=[("active", CREAM)])
        s.configure("TButton", padding=(14, 6))
        s.configure("Accent.TButton", background=RED, foreground=CREAM, padding=(16, 6), font=(FONT, 10, "bold"))
        s.map("Accent.TButton", background=[("disabled", "#B9A9A0"), ("active", BURGUNDY)])

    def px(self, size):
        return int(size * self.scale)

    def _layout(self):
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(20, 12))
        header.pack(fill="x")
        ttk.Label(header, text="Scaff It", style="Header.TLabel").pack(side="left")
        self.step_label = ttk.Label(header, style="HeaderStep.TLabel")
        self.step_label.pack(side="right")

        footer = ttk.Frame(self.root, padding=(20, 10))
        footer.pack(side="bottom", fill="x")
        self.status = ttk.Label(footer, style="Error.TLabel", wraplength=self.px(520))
        self.status.pack(side="left")
        self.next_button = ttk.Button(footer, style="Accent.TButton", command=self.go_next)
        self.next_button.pack(side="right")
        self.back_button = ttk.Button(footer, text="Back", command=self.go_back)
        self.back_button.pack(side="right", padx=8)

        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True)
        side = ttk.Frame(body, style="Panel.TFrame", padding=16, width=self.px(300))
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        self.side_title = ttk.Label(side, style="PanelTitle.TLabel", wraplength=self.px(268))
        self.side_title.pack(anchor="w")
        self.side_text = ttk.Label(side, style="Panel.TLabel", wraplength=self.px(268), justify="left")
        self.side_text.pack(anchor="w", pady=(6, 0))
        self.side_effect_title = ttk.Label(side, style="PanelMuted.TLabel")
        self.side_effect_title.pack(anchor="w", pady=(14, 0))
        self.side_effect = ttk.Label(side, style="Panel.TLabel", wraplength=self.px(268), justify="left")
        self.side_effect.pack(anchor="w", pady=(4, 0))
        self.side_terms = ttk.Frame(side, style="Panel.TFrame")
        self.side_terms.pack(side="bottom", fill="x")

        holder = ttk.Frame(body)
        holder.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(holder, background=CREAM, highlightthickness=0)
        bar = ttk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = ttk.Frame(self.canvas, padding=(28, 20))
        self._window = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._window, width=e.width))
        self.root.bind_all("<MouseWheel>", self._scroll)

    def _scroll(self, event):
        if self.canvas.winfo_exists() and self.content.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    # ---- navigation -----------------------------------------------------
    @property
    def pages(self):
        return PAGES[self.mode.get()]

    @property
    def page(self):
        return self.pages[self.index]

    def render(self):
        for child in self.content.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)
        page = self.page
        total = len(self.pages) - 2
        step = f"Step {self.index} of {total}: {TITLES[page]}" if 0 < self.index <= total else TITLES[page]
        self.step_label.configure(text=step)
        self.status.configure(text="")
        ttk.Label(self.content, text=self._heading(page), style="Title.TLabel", wraplength=self.wrap).pack(anchor="w")
        getattr(self, f"_page_{page}")()
        self._help(page)
        self.back_button.configure(state="normal" if 0 < self.index < len(self.pages) - 1 else "disabled")
        self.next_button.configure(text=self._next_text(), state="normal")
        if page == "review" and self.plan is not None and not self.plan.ok:
            self.next_button.configure(state="disabled")

    def _heading(self, page):
        if page == "done":
            return "Your project is ready" if self.mode.get() != "update" else "Your project is up to date"
        if page == "review":
            return "Check your choices before anything is written"
        return {"welcome": "Set up your project. Start building.", "project": "Tell us about your project",
                "making": "What are you making?", "building": "How will it be built?",
                "ai": "Which AI coding tools will you use?", "extras": "Extras and safety"}[page]

    def _next_text(self):
        if self.page == "review":
            return {"new": "Create project", "existing": "Add files", "update": "Apply update"}[self.mode.get()]
        return "Close" if self.page == "done" else "Next"

    def go_next(self):
        page = self.page
        if page == "done":
            self.root.destroy()
            return
        if page == "review":
            self._create()
            return
        problem = self._check(page)
        if problem:
            self.status.configure(text=problem)
            return
        for kind in {"making": ("category", "target", "platform"), "building": ("stack",), "ai": ("ai",)}.get(page, ()):
            self.wizard.confirm(kind)
        self.index += 1
        if self.page == "review":
            self.plan = self.wizard.plan()
        self.render()

    def go_back(self):
        if self.index > 0:
            self.index -= 1
            self.render()

    def _check(self, page):
        w = self.wizard
        if page == "project":
            return w.details_problem()
        if page == "making":
            return (w.choice_problem("category") or (w.choice_problem("target") if w.show_targets() else None)
                    or w.choice_problem("platform"))
        return None

    def _create(self):
        try:
            self.outcome = self.wizard.create(self.plan)
        except ApplyError as exc:
            written = len(exc.journal.files) if exc.journal else 0
            self.report_error("Setup stopped", f"{exc.cause}\n\n{written} file(s) were written before it stopped. "
                              "Nothing outside the project folder was touched. Running setup again keeps "
                              "identical files and adds the missing ones.")
            return
        except (OSError, ValueError) as exc:
            self.report_error("Setup stopped", str(exc))
            return
        self.index = len(self.pages) - 1
        self.render()

    def report_error(self, title, text):
        messagebox.showerror(title, text, parent=self.root)

    # ---- side panel -----------------------------------------------------
    def _help(self, page):
        self._explain(TITLES[page], HELP[page])
        for child in self.side_terms.winfo_children():
            child.destroy()
        terms = [t for t in TERMS.get(page, ()) if t in self.glossary]
        if not terms:
            return
        ttk.Label(self.side_terms, text="WHAT'S THIS?", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 4))
        row = ttk.Frame(self.side_terms, style="Panel.TFrame")
        row.pack(anchor="w", fill="x")
        for n, key in enumerate(terms):
            label, text = self.glossary[key]
            link = ttk.Label(row, text=label, style="Term.TLabel", cursor="hand2")
            link.grid(row=n // 2, column=n % 2, sticky="w", padx=(0, 12), pady=1)
            link.bind("<Button-1>", lambda e, l=label, t=text: self._explain(l, t))

    def _explain(self, title, text, effect=""):
        self.side_title.configure(text=title)
        self.side_text.configure(text=text)
        self.side_effect_title.configure(text="WHAT IT DOES TO YOUR PROJECT" if effect else "")
        self.side_effect.configure(text=effect)

    def _explain_layer(self, kind, ident):
        label, description, meaning = self.wizard.explain(kind, ident)
        effect = meaning.replace("`", "") if meaning and meaning != description else ""
        self._explain(label, description, effect)

    # ---- building blocks ------------------------------------------------
    def _text(self, parent, text, style="TLabel", pady=(0, 0)):
        label = ttk.Label(parent, text=text, style=style, wraplength=self.wrap, justify="left")
        label.pack(anchor="w", pady=pady)
        return label

    def _section(self, text, note=""):
        self._text(self.content, text, "Section.TLabel", pady=(18, 2))
        if note:
            self._text(self.content, note, "Muted.TLabel")

    def _hover(self, widgets, callback):
        for widget in widgets:
            widget.bind("<Enter>", lambda e: callback(), add="+")

    def _option(self, parent, widget_factory, title, description, explain):
        box = ttk.Frame(parent)
        box.pack(anchor="w", fill="x", pady=(6, 0))
        widget = widget_factory(box, title)
        widget.pack(anchor="w")
        desc = ttk.Label(box, text=description, style="Muted.TLabel", wraplength=self.wrap - self.px(30), justify="left")
        desc.pack(anchor="w", padx=(24, 0))
        self._hover((box, widget, desc), explain)
        return widget

    def _single(self, kind, options, current, none_label=None, none_text=""):
        var = tk.StringVar(master=self.root, value=current)

        def changed():
            self.wizard.set_pick(kind, [var.get()] if var.get() else [])
            if var.get():
                self._explain_layer(kind, var.get())
            if kind == "category":
                self.render()

        if none_label:
            self._option(self.content, lambda p, t: ttk.Radiobutton(p, text=t, value="", variable=var, command=changed),
                         none_label, none_text, lambda: self._explain(none_label, none_text))
        for o in options:
            title = o.label + ("  (Recommended)" if o.id in self.wizard.defaults(kind) and kind != "distribution" else "")
            self._option(self.content, lambda p, t, i=o.id: ttk.Radiobutton(p, text=t, value=i, variable=var,
                                                                             command=changed),
                         title, o.data.get("description", ""), lambda i=o.id: self._explain_layer(kind, i))
        return var

    def _multi(self, kind, options):
        chosen = set(self.wizard.picks.get(kind, []))
        variables = {}

        def changed(ident):
            ids = [o.id for o in options if variables[o.id].get()]
            self.wizard.set_pick(kind, ids)
            self._explain_layer(kind, ident)

        for o in options:
            variables[o.id] = tk.BooleanVar(master=self.root, value=o.id in chosen)
            title = o.label + ("  (Recommended)" if o.data.get("recommended") else "")
            self._option(self.content,
                         lambda p, t, i=o.id: ttk.Checkbutton(p, text=t, variable=variables[i],
                                                              command=lambda: changed(i)),
                         title, o.data.get("description", ""), lambda i=o.id: self._explain_layer(kind, i))
        return variables

    # ---- pages ----------------------------------------------------------
    def _page_welcome(self):
        self._text(self.content, "Scaff It gets a project folder ready for working with AI coding assistants, "
                   "such as Claude Code, Codex or Cursor. It explains each choice as you go, and at the end it "
                   "shows you how to start your first session.", pady=(8, 4))
        self._section("What would you like to do?")
        for mode, (title, text) in MODE_TEXT.items():
            self._option(self.content,
                         lambda p, t, m=mode: ttk.Radiobutton(p, text=t, value=m, variable=self.mode,
                                                              command=self._mode_changed),
                         title, text, lambda t=title, x=text: self._explain(t, x))
        self._section("Other tools", "Set up code checks, keep a changelog, or use every option in the text menu.")
        ttk.Button(self.content, text="Open the text menu", command=self.open_text_menu).pack(anchor="w", pady=(6, 0))

    def _mode_changed(self):
        self.wizard = Wizard(self.mode.get(), self.catalog)
        self.plan = None

    def _page_project(self):
        w = self.wizard
        if w.mode == "new":
            self._field("Project name", w.name, lambda v: self._set("name", v),
                        "For example: Recipe Finder. Letters, numbers and spaces work best.")
            self._field("One-sentence description (optional)", w.description, lambda v: self._set("description", v),
                        "What it is and who it is for, such as: An app that suggests recipes from what is in my fridge.")
            self._folder_field("Where to create it", w.parent, lambda v: self._set("parent", v))
            self.preview_label = self._text(self.content, "", "Muted.TLabel", pady=(10, 0))
            self._update_preview()
        else:
            note = ("The folder that holds your project." if w.mode == "existing"
                    else "A project folder that was set up with Scaff It (it has a .project.json file).")
            self._folder_field("Project folder", w.project, lambda v: self._set("project", v), note)
            if w.mode == "existing":
                self._field("Project name (optional)", w.name, lambda v: self._set("name", v),
                            "Leave empty to use the folder name.")
                self._field("One-sentence description (optional)", w.description,
                            lambda v: self._set("description", v), "What it is and who it is for.")

    def _set(self, attr, value):
        setattr(self.wizard, attr, value)
        if self.wizard.mode == "new" and attr in ("name", "parent"):
            self._update_preview()

    def _update_preview(self):
        folder = self.wizard.project_folder() if self.wizard.name.strip() else None
        if getattr(self, "preview_label", None) is not None and self.preview_label.winfo_exists():
            self.preview_label.configure(text=f"Your project folder will be: {folder}" if folder else
                                         f"The folder name comes from the project name, such as {default_folder('My Project')}.")

    def _field(self, label, value, on_change, note=""):
        self._section(label, note)
        var = tk.StringVar(master=self.root, value=value)
        var.trace_add("write", lambda *a: on_change(var.get()))
        entry = ttk.Entry(self.content, textvariable=var, width=60)
        entry.pack(anchor="w", pady=(4, 0))
        return entry

    def _folder_field(self, label, value, on_change, note=""):
        self._section(label, note)
        row = ttk.Frame(self.content)
        row.pack(anchor="w", fill="x", pady=(4, 0))
        var = tk.StringVar(master=self.root, value=value)
        var.trace_add("write", lambda *a: on_change(var.get()))
        ttk.Entry(row, textvariable=var, width=52).pack(side="left")

        def browse():
            chosen = filedialog.askdirectory(parent=self.root, initialdir=var.get() or str(Path.home()),
                                             title=label, mustexist=True)
            if chosen:
                var.set(str(Path(chosen)))

        ttk.Button(row, text="Browse...", command=browse).pack(side="left", padx=8)

    def _page_making(self):
        w = self.wizard
        self._section("Kind of project")
        current = (w.picks.get("category") or [""])[0]
        self._single("category", w.options("category"), current)
        if w.show_targets():
            note = ("Required: choose the program it runs inside." if w.target_required()
                    else "Only if your project runs inside one of these programs.")
            self._section("Host program", note)
            self._multi("target", w.options("target"))
        self._section("Where people will use it", "Tick every place that applies. Not sure yet? Tick the one you use yourself.")
        self._multi("platform", w.options("platform"))

    def _page_building(self):
        w = self.wizard
        options = w.options("stack")
        current = (w.picks.get("stack") or w.defaults("stack") or [""])[0]
        if current and not w.picks.get("stack"):
            w.set_pick("stack", [current])
        self._section("Technology stack", "Only options that suit your earlier answers are shown.")
        self._single("stack", options, current, "Undecided (recommended if you are not sure)",
                     "Decide the languages and tools later, with your AI assistant's help. Nothing "
                     "technology-specific is set up.")

    def _page_ai(self):
        self._section("AI coding tools", "Tick the ones you will use. Not sure? Tick the one you have installed; "
                      "you can add more later with Scaff It's update.")
        self._multi("ai", self.wizard.options("ai"))

    def _page_extras(self):
        w = self.wizard
        w.set_pick("feature", [f for f in w.picks.get("feature", []) if f in {o.id for o in w.options("feature")}])
        self._section("Extras", "Each one is optional.")
        self._multi("feature", w.options("feature"))
        toggle = ttk.Button(self.content, text=("Hide more options" if self.more else "More options..."),
                            command=self._toggle_more)
        toggle.pack(anchor="w", pady=(18, 0))
        if not self.more:
            return
        self._section("How you will share it", "This only adds guidance; nothing is built or published.")
        self._single("distribution", w.options("distribution"), (w.picks.get("distribution") or ["none"])[0])
        if w.mode != "new":
            return
        self._section("Change history (Git)")
        git = tk.BooleanVar(master=self.root, value=w.git)
        first = tk.BooleanVar(master=self.root, value=w.first_commit)
        self._option(self.content, lambda p, t: ttk.Checkbutton(
                         p, text=t, variable=git, command=lambda: setattr(w, "git", git.get())),
                     "Keep a change history with Git (recommended)",
                     "Git saves a history of changes on your computer so you can go back if something breaks. "
                     "If Git is not installed, this step is skipped.",
                     lambda: self._explain(*self.glossary.get("git", ("Git", ""))))
        self._option(self.content, lambda p, t: ttk.Checkbutton(
                         p, text=t, variable=first, command=lambda: setattr(w, "first_commit", first.get())),
                     "Save a first snapshot after creating the project",
                     "Saves the new files as the first commit, only if the safety check finds no secrets.",
                     lambda: self._explain(*self.glossary.get("commit", ("Commit", ""))))
        self._section("How work is organised")
        flow = tk.StringVar(master=self.root, value=w.workflow)
        for name, text in guide.WORKFLOW_GUIDANCE.items():
            title = name.replace("_", " ").capitalize() + ("  (Recommended)" if name == "simple" else "")
            self._option(self.content, lambda p, t, n=name: ttk.Radiobutton(
                             p, text=t, value=n, variable=flow, command=lambda: setattr(w, "workflow", flow.get())),
                         title, text, lambda t=title, x=text: self._explain(t, x))

    def _toggle_more(self):
        self.more = not self.more
        self.render()

    def _page_review(self):
        plan = self.plan
        if plan is None:
            return
        for problem in plan.problems:
            self._text(self.content, problem, "Error.TLabel", pady=(8, 0))
        if plan.rows:
            self._section("What you chose, and what it means")
            previous = None
            for heading, label, meaning in plan.rows:
                box = ttk.Frame(self.content)
                box.pack(anchor="w", fill="x", pady=(12 if heading != previous else 4, 0))
                if heading != previous:
                    ttk.Label(box, text=heading.upper(), style="Muted.TLabel").pack(anchor="w")
                previous = heading
                ttk.Label(box, text=label, font=(FONT, 10, "bold")).pack(anchor="w")
                ttk.Label(box, text=meaning.replace("`", ""), wraplength=self.wrap, justify="left").pack(anchor="w")
        if plan.notes:
            self._section("Good to know")
            for note in plan.notes:
                self._text(self.content, "- " + note.replace("`", ""), pady=(2, 0))
        if plan.ok:
            what = {"new": "Files to create", "existing": "Files to add", "update": "Changes"}[self.mode.get()]
            self._section(f"{what} ({len(plan.files)})", "Each file is explained in START-HERE.md and AGENTS.md "
                          "once the project exists." if self.mode.get() != "update" else "")
            text = plan.tree or "\n".join(plan.files)
            if plan.kept and self.mode.get() == "existing":
                text += "\n\nKept as they are:\n" + "\n".join(plan.kept)
            box = tk.Text(self.content, height=min(18, text.count("\n") + 2), width=70, wrap="none",
                          background=PANEL, foreground=INK, relief="flat", font=("Consolas", 9))
            box.insert("1.0", text)
            box.configure(state="disabled")
            box.pack(anchor="w", pady=(6, 0))

    def _page_done(self):
        outcome = self.outcome
        for message in outcome.messages:
            self._text(self.content, message, pady=(6, 0))
        buttons = ttk.Frame(self.content)
        buttons.pack(anchor="w", pady=(14, 0))
        ttk.Button(buttons, text="Open project folder", command=lambda: self.open_path(outcome.root)).pack(side="left")
        start = outcome.root / "START-HERE.md"
        if start.is_file():
            ttk.Button(buttons, text="Open START-HERE.md", command=lambda: self.open_path(start)).pack(side="left", padx=8)
        if self.mode.get() == "update":
            return
        self._section("Your first session with an AI assistant")
        steps = outcome.first_session or [("Any AI assistant", guide.NO_AI_FIRST_SESSION)]
        self._text(self.content, "1. Open the project in your AI tool:", pady=(6, 0))
        for label, text in steps:
            line = ttk.Label(self.content, text=f"{label}: {text.replace('`', '')}", style="Muted.TLabel",
                             wraplength=self.wrap - self.px(24), justify="left")
            line.pack(anchor="w", padx=(self.px(20), 0), pady=(2, 0))
        self._text(self.content, "2. Send this message. The assistant will interview you about your project "
                   "and write the answers into PROJECT_SPEC.md:", pady=(10, 0))
        prompt = tk.Text(self.content, height=4, width=70, wrap="word", background=PANEL, foreground=INK,
                         relief="flat", font=(FONT, 10))
        prompt.insert("1.0", guide.STARTER_PROMPT)
        prompt.configure(state="disabled")
        prompt.pack(anchor="w", pady=(6, 0))
        ttk.Button(self.content, text="Copy message", command=self.copy_prompt).pack(anchor="w", pady=(6, 0))
        self._text(self.content, "3. Answer its questions. Building starts once PROJECT_SPEC.md has no TO CONFIRM "
                   "left. Ask for one small step at a time, and ask it to check its work.", pady=(10, 0))

    # ---- actions --------------------------------------------------------
    def copy_prompt(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(guide.STARTER_PROMPT)
        self.status.configure(text="Message copied. Paste it into your AI tool.")

    def open_path(self, path):
        if hasattr(os, "startfile"):
            os.startfile(str(path))
        else:
            self.status.configure(text=f"Open this in your file manager: {path}")

    def open_text_menu(self):
        """Start the full text menu in its own console window."""
        if getattr(sys, "frozen", False):
            command = [sys.executable, "--menu"]
        else:
            command = [sys.executable, str(ROOT / "project_scaffolder.py")]
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        subprocess.Popen(command, creationflags=flags)


def main():
    app = SetupWindow()
    app.root.mainloop()
