"""Guided setup window for people new to AI coding assistants.

One question per screen: the question, help and buttons stay on the left, the answers are cards on the
right. Next is grey until the question is answered. Nothing is written until the review is accepted.
"""
import os
import subprocess
import sys
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .. import guide
from ..apply import ApplyError
from ..layers import ROOT, load_catalog
from ..resolve import default_folder
from .look import BG, CARD, FAINT, GREEN, LINE, MUTED, PANEL, TEXT, TINT, WARN, Look, Paragraph, Still, Wrapped, steady
from .wizard import ASKED, NAMED, PARTS, Wizard

# page: (step name, question, help, what to do when it is not answered)
PAGES = {
    "welcome": ("Welcome", "What would you like to do?", "Get a project folder your AI assistants can work from. "
                "Nothing is written until you confirm.", "Choose where to start."),
    "project": ("Your project", "What is your project called?", "The name becomes the folder name and appears in "
                "the project documents.", ""),
    "group": ("What you are making", "What kind of project are you planning?", "Choose the closest match. If it covers "
              "several kinds, you choose the exact one next.", "Choose what you are planning."),
    "category": ("What you are making", "Which kind is it?", "Choose the closest match. It decides which planning "
                 "documents your project starts with.", "Choose the closest match."),
    "target": ("Host program", "Which program does it run inside?", "Your project can work as part of another "
               "program. Choose the one it belongs to.", "Choose a program."),
    "program": ("Host program name", "What is the program called?", "Scaff It has no built-in knowledge of this program, so "
                "your AI assistant will ask for its official documentation and work from that.", ""),
    "platform": ("Where people will use it", "Where will people use it?", "Choose every place that applies. Not sure? "
                 "Choose the one you use yourself.", "Choose at least one place."),
    "stack": ("How it will be built", "How will it be built?", "Only options that suit your earlier answers appear "
              "here. Nothing is installed now.", "Choose one. Undecided is fine."),
    "technology": ("Technology name", "What will you build with?", "Scaff It has no built-in rules for this technology, "
                   "so your AI assistant will ask for its official documentation and work from that.", ""),
    "ai": ("AI coding tools", "Which AI coding tools will you use?", "Choose every one you will use. Scaff It writes "
           "instructions for them; it does not install them.", "Choose a tool, or None yet."),
    "privacy": ("Information about people", "Will it handle information about people?", "Such as customers, members or "
                "visitors. If so, privacy laws such as PDPA may apply, and you get documents to prepare for them.",
                "Choose the closest answer, or Not sure yet."),
    "versioning": ("Version numbers", "How should versions be numbered?", "After every successful build, your AI assistant "
                   "raises the version and updates it in the project and its documents.", "Choose one."),
    "version_system": ("Your version system", "How does your system work?", "Your AI assistant follows this. It asks you "
                       "when the next version is not obvious.", ""),
    "guide": ("User guide", "Would you like a user guide?", "Your AI assistant writes it for the people who will use your "
              "project, once there is a build to describe.", "Choose a kind of guide, or No user guide."),
    "guide_details": ("Guide details", "When should it be updated, and how should it sound?", "Choose one answer in each "
                      "part. Your AI assistant chooses the design.", "Choose when to update it, and a style."),
    "guide_words": ("Your guide style", "How should the guide sound?", "Your AI assistant follows this when it writes "
                    "the guide.", ""),
    "branding": ("Credits and branding", "Who is making this?", "Optional. Your AI assistant shows this in places such as "
                 "the README, an About screen and the user guide. It becomes public if you publish the project.", ""),
    "feature": ("Extras", "Would you like any extras?", "Choose any that help, or No extras.",
                "Choose an extra, or No extras."),
    "review": ("Check your choices", "Ready to create your project?", "Nothing has been written yet. Open a row to see "
               "what it means, or to change it.", "Fix the problem shown on the right first."),
    "distribution": ("Sharing", "How will you share it?", "This only adds guidance. Nothing is built or published.",
                     "Choose one."),
    "history": ("Change history", "How should changes be tracked?", "Git saves a history of changes on your computer, "
                "so you can go back if something breaks. If Git is not installed, this is skipped.", "Choose one."),
    "snapshot": ("First snapshot", "Save a first snapshot?", "A snapshot (a commit) records your new project before "
                 "you change anything.", "Choose one."),
    "done": ("Ready", "Your project is ready", "Follow these steps to start your first session. START-HERE.md in the "
             "project folder repeats them.", ""),
}
MODE_PAGES = {                                                # wording that differs from a new project
    ("existing", "project"): ("Your project", "Which project is it?", "Choose the folder that holds your project. "
                              "Existing files are never changed.", ""),
    ("update", "project"): ("Your project", "Which project is it?", "Choose a project folder that was set up with "
                            "Scaff It. It has a .project.json file.", ""),
    ("existing", "review"): ("Check your choices", "Ready to add the files?", PAGES["review"][2], PAGES["review"][3]),
    ("update", "review"): ("Check the changes", "Ready to update your project?", "Nothing has been written yet. Files "
                           "you have edited are kept as they are.", PAGES["review"][3]),
    ("update", "done"): ("Ready", "Your project is up to date", "You can carry on where you left off.", ""),
}
QUICK_REVIEW = "Nothing has been written yet. Rows you were not asked about use a suggested answer. Open a row to change it."
TERMS = {
    "project": ("project_spec",),
    "target": ("host_application",),
    "program": ("host_application",),
    "platform": ("platform",),
    "stack": ("stack",),
    "technology": ("stack",),
    "ai": ("ai_assistant", "agents_md", "workflow"),
    "privacy": ("personal_data", "pdpa"),
    "versioning": ("version", "build"),
    "version_system": ("version", "build"),
    "guide": ("build",),
    "guide_details": ("build",),
    "branding": ("branding",),
    "feature": ("secret", "private_data", "eula", "github", "pull_request", "evals"),
    "distribution": ("distribution",),
    "history": ("git", "commit", "branch"),
    "snapshot": ("git", "commit"),
    "review": ("agents_md", "project_spec"),
    "done": ("ai_assistant", "workflow", "prompt_injection"),
}
MODE_TEXT = {
    "quick": ("Quick setup",
              "A new project in a few questions. Scaff It uses its suggested answers for the rest, and you can change any "
              "of them before anything is created."),
    "new": ("Full setup",
            "A new project where you answer every question yourself, such as version numbers, a user guide, extras and "
            "credits."),
    "existing": ("Add Scaff It to an existing project",
                 "Add the missing instruction files and folders to a project you already have. Existing files are "
                 "never changed."),
    "update": ("Update a project made with Scaff It",
               "Add files from newer versions of Scaff It and refresh the ones you have not edited."),
}
NONE_TEXT = {                                                 # an explicit card for "nothing", so every question is answered
    "target": ("None of these", "It does not run inside one of these programs.", "No host program is recorded."),
    "stack": ("Undecided", "Decide the languages and tools later, with your AI assistant's help.",
              "Nothing technology-specific is set up."),
    "ai": ("None yet", "You can add a tool later with Scaff It's update.", "The shared AGENTS.md is still created."),
    "feature": ("No extras", "Keep the project folder simple.", "Nothing extra is added."),
}
PART_TITLES = {"guide_when": "When to update it", "guide_style": "Tone and style"}
MANY = ("target", "platform", "ai", "feature")
DETOURS = ("distribution", "history", "snapshot")            # sensible defaults, changed only from the review
BENEFITS = (("An organised project folder", "A clear place for files, plans and progress."),
            ("One plan for every AI assistant", "Switch tools and keep the same project notes."),
            ("A first message, ready to send", "Your assistant then asks about your idea."))
ABOUT_WHY = ("Working with AI often means explaining the same project again in every new session or tool. Scaff It was "
             "built to keep the plan, decisions and progress in one project folder, so every assistant can start from "
             "the same information.")
ABOUT_HELPS = (("Start organised.", "Get folders, documents and instructions suited to your kind of project."),
               ("Stay in control.", "See every file before it is created. Setup keeps the files you already have."),
               ("Build with a clear plan.", "Your assistant asks about your idea before it writes code."))
CREDIT, LICENCE = "Kriio Works, 2026", "Open source, MIT licence"


@dataclass
class Option:
    """One answer card. An empty id means "none"."""
    id: str
    label: str
    description: str
    effect: str = ""
    recommended: bool = False
    heading: str = ""                                         # shown above the first card of a part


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
        self.start = None                                     # the first card chosen: a mode, or "quick"
        self.mode = None                                      # chosen on the first screen
        self.wizard = Wizard("new", self.catalog)
        self.page, self.draft, self.plan, self.outcome = "welcome", None, None, None
        self.changing, self.open, self.popup = False, None, None
        self.before = None                                    # every answer as it was before a change
        self.cards, self.preview = [], None
        ttk.Style(self.root).theme_use("clam")
        self.look = Look(self.root)
        self.still = Still(self.root)
        self.px, self.f, self.images = self.look.px, self.look.f, self.look.images
        self._frame()
        self.show("welcome")

    # ---- frame ----------------------------------------------------------
    def _frame(self):
        p, r = self.px, self.root
        r.title("Scaff It")
        r.iconphoto(True, self.images["icon"])
        wide, tall, least_wide, least_tall = self.sizes(r.winfo_screenwidth(), r.winfo_screenheight())
        r.geometry(f"{wide}x{tall}")
        r.minsize(least_wide, least_tall)
        r.configure(background=BG)
        panel = ttk.Frame(r, style="Panel.TFrame")
        panel.pack(fill="both", expand=True, padx=p(16), pady=p(16))
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(0, weight=1)
        panel.bind("<Configure>", lambda e: self._adapt(e.width))
        self.left = tk.Frame(panel, background=PANEL, width=p(320))
        self.left.grid(row=0, column=0, sticky="ns", padx=(p(40), p(48)), pady=p(40))
        self.left.pack_propagate(False)
        self.left.bind("<Configure>", lambda e: self._fit_benefits(e.height))
        self.holder = tk.Frame(panel, background=PANEL)
        self.holder.grid(row=0, column=1, sticky="nsew", padx=(0, p(24)), pady=p(40))
        self.view = tk.Canvas(self.holder, background=PANEL, highlightthickness=0, bd=0, takefocus=0)
        self.bar = ttk.Scrollbar(self.holder, orient="vertical", style="Slim.Vertical.TScrollbar",
                                 command=self.view.yview, takefocus=0)
        self.view.pack(fill="both", expand=True, padx=(0, p(16)))      # the bar sits in this gap
        self.view.configure(yscrollcommand=self._scrolled)
        self.right = tk.Frame(self.view, background=PANEL)
        item = self.view.create_window(0, 0, window=self.right, anchor="nw")
        self.view.bind("<Configure>", lambda e: self.view.itemconfigure(item, width=e.width))
        self.right.bind("<Configure>", lambda e: self.view.configure(scrollregion=(0, 0, e.width, e.height)))
        r.bind_all("<MouseWheel>", self._wheel)

    def sizes(self, screen_wide: int, screen_tall: int) -> tuple:
        """Starting and smallest window size, never larger than the screen has room for."""
        p, room = self.px, (screen_wide - self.px(16), screen_tall - self.px(88))     # taskbar and title bar
        return min(p(1000), room[0]), min(p(720), room[1]), min(p(880), room[0]), min(p(580), room[1])

    def _adapt(self, width):
        """Keep lines readable in a wide window: cap the content width and centre it."""
        p = self.px
        spare = max(0, width - p(1160)) // 2
        self.left.grid_configure(padx=(p(40) + spare, p(48)))
        self.holder.grid_configure(padx=(0, p(24) + spare))

    def _fit_benefits(self, height):
        """Leave out the benefits when a very short window has no room for them."""
        if self.page == "welcome" and self.gain.winfo_exists():
            if height < self.px(440):
                self.gain.pack_forget()
            elif not self.gain.winfo_manager():
                self.gain.pack(fill="x", pady=(self.px(12), 0))

    def fits(self) -> bool:
        return self.right.winfo_height() <= self.view.winfo_height()

    def _wheel(self, event):
        if self.view.winfo_exists() and not self.fits() and not self._popup_open():
            self.view.yview_scroll(int(-event.delta / 120), "units")

    def _scrolled(self, first, last):
        self.bar.set(first, last)
        if float(first) <= 0 and float(last) >= 1:
            self.bar.place_forget()
        else:
            self.bar.place(relx=1, x=0, y=0, anchor="ne", width=self.px(6), relheight=1)
            self.bar.lift()

    def _reveal(self, box):
        """Scroll just enough to show a card, or a link inside one."""
        self.root.update_idletasks()
        if not box.winfo_exists():
            return
        top, high = box.winfo_rooty() - self.right.winfo_rooty(), box.winfo_height()
        tall, seen, start = self.right.winfo_height(), self.view.winfo_height(), self.view.canvasy(0)
        if tall <= seen:
            return
        if top < start or high > seen:
            self.view.yview_moveto(top / tall)
        elif top + high > start + seen:
            self.view.yview_moveto((top + high - seen) / tall)

    # ---- small pieces ---------------------------------------------------
    def _label(self, parent, text, font, colour, back=PANEL, **more):
        return tk.Label(parent, text=text, font=self.f[font], foreground=colour, background=back, bd=0, padx=0, pady=0,
                        **more)

    def _words(self, parent, text, font="body", colour=MUTED, back=PANEL, leading=22, gap=0, lead=""):
        """A wrapped paragraph, optionally starting with a stronger phrase."""
        runs = ([(lead, self.f["strong"], TEXT)] if lead else []) + [(text, self.f[font], colour)]
        block = Paragraph(parent, runs, self.px(leading), back)
        block.pack(fill="x", pady=(self.px(gap), 0))
        return block

    def _link(self, parent, text, command, back=PANEL):
        return ttk.Button(parent, text=text, style=f"Link{back[1:]}.TButton", command=command, cursor="hand2")

    def _links(self, parent, links, back, gap=8):
        row = tk.Frame(parent, background=back)
        row.pack(fill="x", pady=(self.px(gap), 0))
        for text, command in links:
            link = self._link(row, text, command, back)
            link.pack(side="left", padx=(0, self.px(12)))
            link.bind("<FocusIn>", lambda e, w=link: self._reveal(w))

    # ---- screens --------------------------------------------------------
    def words_for(self, page: str) -> tuple:
        words = MODE_PAGES.get((self.mode, page), PAGES[page])
        return (*words[:2], QUICK_REVIEW, words[3]) if page == "review" and self.wizard.quick else words

    @steady
    def show(self, page: str) -> None:
        p = self.px
        self.page, self.open, self.preview, self.cards = page, None, None, []
        self.draft = self._saved(page)
        for child in self.left.winfo_children() + self.right.winfo_children():
            child.destroy()
        self.view.yview_moveto(0)
        name, question, text, _ = self.words_for(page)
        top = tk.Frame(self.left, background=PANEL)
        top.pack(fill="x")
        self.about = ttk.Button(top, text="About", style="Small.TButton", command=self.show_about)
        self.about.pack(side="right")
        tk.Label(top, image=self.images["mark"], background=PANEL, bd=0).pack(side="left", padx=(0, p(8)), pady=(p(2), 0))
        steps = self.wizard.questions()
        step = f"Step {steps.index(page) + 1} of {len(steps)}" if page in steps else name
        self.step_label = self._label(top, step, "step", MUTED)
        self.step_label.pack(side="left")
        Paragraph(self.left, [(question, self.f["question"], TEXT)], p(42), PANEL, balance=True).pack(
            fill="x", pady=(p(10), 0))
        self.help_text = self._words(self.left, text, "help", leading=24, gap=16)
        self._terms(page, text)
        self._buttons(page)
        getattr(self, f"_page_{page}", self._page_options)()
        self.paint_next()
        self.view.focus_set()                                 # Tab then goes to the first answer
        if page in ("project", "branding", *NAMED.values()):
            self.first_field.focus_set()

    def _terms(self, page, text):
        """Links that swap the help text for a plain explanation, and back."""
        keys, p = [k for k in TERMS.get(page, ()) if k in self.glossary], self.px
        self.term = None

        def explain(key):
            self.term = None if self.term == key else key
            if self.term:
                label, meaning = self.glossary[key]
                self.help_text.change([(label + ":", self.f["strong"], TEXT), (meaning.replace("`", ""), self.f["body"], MUTED)])
            else:
                self.help_text.change([(text, self.f["help"], MUTED)])

        row, room = None, 0
        for key in keys:
            label = self.glossary[key][0]
            size = self.f["link"].measure(label) + p(20)
            if row is None or size > room:
                gap = p(20) if row is None else p(4)
                row, room = tk.Frame(self.left, background=PANEL), p(320)
                row.pack(fill="x", pady=(gap, 0))
            self._link(row, label, lambda k=key: explain(k)).pack(side="left", padx=(0, p(12)))
            room -= size
        self.explain_term = explain

    def _buttons(self, page):
        nav, p = tk.Frame(self.left, background=PANEL), self.px
        nav.pack(side="bottom", fill="x")
        self.back_button = None
        to_group = self.changing and page == "category"
        if page not in ("welcome", "done"):
            self.back_button = ttk.Button(nav, text="Cancel" if self.changing and not to_group else "Back", style="Plain.TButton",
                                          command=self.go_back)
            self.back_button.pack(side="left")
        self.next_button = ttk.Button(nav, text=self._next_text(), style="Grey.TButton", command=self.go_next)
        self.next_button.pack(side="right")                   # always the same place
        self.status = self._label(self.left, "", "strong", WARN, wraplength=p(320), justify="left")
        self.status.pack(side="bottom", anchor="w", pady=(0, p(12)))

    def _next_text(self):
        if self.page == "review":
            return {"new": "Create project", "existing": "Add files", "update": "Apply update"}[self.mode]
        return "Close" if self.page == "done" else "Save change" if self.changing else (
            "Skip for now" if self.page == "branding" and not self.wizard.brand() else "Next")

    # ---- answers --------------------------------------------------------
    def options(self) -> list:
        """The answer cards for the current question."""
        w, page = self.wizard, self.page
        if page == "welcome":
            return [Option(m, label, text, recommended=m == "quick") for m, (label, text) in MODE_TEXT.items()]
        if page == "history":
            flows = [Option(name, name.replace("_", " ").capitalize(), text, recommended=name == "simple")
                     for name, text in guide.WORKFLOW_GUIDANCE.items()]
            return flows + [Option("", "No change history", "No change history is kept. You can add Git later.")]
        if page == "snapshot":
            return [Option("no", "Not now", "You can save the first snapshot yourself later."),
                    Option("yes", "Save a first snapshot", "Saves the new files as the first commit, only if the "
                           "safety check finds no secrets.")]
        if page == "group":
            return [Option(g.id, g.label, g.description + (f" Next you choose: {', '.join(t.label for t in g.types)}."
                                                           if len(g.types) > 1 else ""),
                           guide.explanation(g.types[0]).replace("`", "") if len(g.types) == 1 else "")
                    for g in w.groups()]
        if page in PARTS:
            return [Option(f"{part}:{o.id}", o.label, o.data.get("description", ""), "", o.id in w.defaults(part),
                           "" if n else PART_TITLES[part])
                    for part in PARTS[page] for n, o in enumerate(w.options(part))]
        likely = w.defaults(page) if page in ("category", "platform", "stack", "versioning", "feature") else []
        found = [Option(o.id, o.label, o.data.get("description", ""), guide.explanation(o).replace("`", ""),
                        bool(o.data.get("recommended")) or o.id in likely) for o in (w.types() if page == "category" else w.options(page))]
        if page in NONE_TEXT and not (page == "target" and w.target_required()):
            none = Option("", *NONE_TEXT[page], recommended=page == "stack" and w.suggest_undecided())
            found = [none, *found] if page == "stack" else [*found, none]
        return found

    def _saved(self, page):
        """The answer already given for a page as a list of ids, or None."""
        w = self.wizard
        if page == "welcome":
            return [self.start] if self.start else None
        if page == "group":
            return [w.group] if w.group else None
        if page == "category":                                # still shown after a look at the broad kinds
            return [t.id for t in w.types() if t.id in w.picks.get(page, [])] or None
        suggested = page not in w.questions()                 # Quick setup answered it; the review shows that answer
        if page in PARTS:
            return [f"{part}:{i}" for part in PARTS[page] if suggested or part in w.answered
                    for i in w.picks.get(part, [])] or None
        if page in ASKED:
            picked = list(w.picks.get(page, []))
            if page in w.answered:
                return picked or [""]
            return (picked or ([""] if page in NONE_TEXT else None)) if suggested else None
        return {"distribution": list(w.picks.get("distribution", [])), "history": [w.workflow if w.git else ""],
                "snapshot": ["yes" if w.first_commit else "no"]}.get(page)

    def _save(self):
        """Record the current screen's answer."""
        w, page, picked = self.wizard, self.page, self.draft or []
        if page == "welcome":
            self.start, mode = picked[0], "new" if picked[0] == "quick" else picked[0]
            if mode != self.mode:
                self.mode, self.plan = mode, None
                self.wizard = Wizard(mode, self.catalog)
            w = self.wizard
            w.quick = self.start == "quick"
            if w.quick and w.picks.get("category"):
                w.suggest_rest()
        elif page == "group":
            w.set_group(picked[0])
        elif page in ASKED:
            w.answer(page, [i for i in picked if i])
        elif page == "distribution":
            w.set_pick(page, picked)
        elif page == "history":
            w.git = bool(picked[0])
            w.workflow = picked[0] or "simple"
            w.first_commit = w.first_commit and w.git
        elif page == "snapshot":
            w.first_commit = picked[0] == "yes"

    def problem(self) -> str | None:
        """Why Next cannot continue yet, or None when the screen is answered."""
        if self.page == "project":
            return self.wizard.details_problem()
        if self.page in NAMED.values():
            return self.wizard.name_problem(self.page)
        if self.page == "branding":
            return self.wizard.brand_problem()
        if self.page in PARTS:
            done = {i.partition(":")[0] for i in self.draft or []}
            return None if done == set(PARTS[self.page]) else self.words_for(self.page)[3]
        if self.page == "review":
            return None if self.plan is not None and self.plan.ok else self.words_for("review")[3]
        if self.page == "done" or self.draft:
            return None
        return self.words_for(self.page)[3]

    def paint_next(self) -> None:
        ready = self.problem() is None
        self.next_button.configure(style="Green.TButton" if ready else "Grey.TButton", text=self._next_text())
        if ready:
            self.say("")

    def say(self, text: str, colour: str = WARN) -> None:
        self.status.configure(text=text, foreground=colour)

    # ---- navigation -----------------------------------------------------
    def go_next(self) -> None:
        problem = self.problem()
        if problem:
            self.say(problem)
            return
        if self.page == "done":
            self.root.destroy()
        elif self.page == "review":
            self._create()
        else:
            self._save()
            if self.changing:
                self._go(self.wizard.next_unanswered() or "review")
            else:
                steps = self.wizard.questions()
                self._go(steps[0] if self.page == "welcome" else steps[steps.index(self.page) + 1])

    def go_back(self) -> None:
        if self.changing and self.page == "category":
            self._go("group")
            return
        if self.changing:                                     # put every answer back as it was
            self.wizard.restore(self.before)
            self._go("review")
            return
        if self.page not in ("project", "review") and self.problem() is None:
            self._save()
        steps = ["welcome", *self.wizard.questions()]
        if self.page in steps[1:]:
            self._go(steps[steps.index(self.page) - 1])

    def change(self, page: str) -> None:
        """Open one question from the review; it returns there afterwards."""
        self.changing, self.before = True, self.wizard.remember()
        self._go(page)

    def _go(self, page):
        if page == "review":
            self.changing = False
            self.plan = self.wizard.plan()
        self.show(page)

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
        self.show("done")

    def report_error(self, title, text):
        messagebox.showerror(title, text, parent=self.root)

    # ---- cards ----------------------------------------------------------
    def _card(self, title, body, number="", act=None, chosen=None, tag="", value=None):
        """Add a card. `body(frame, colour)` fills it when open; `act` runs on a click, or it opens."""
        p, n = self.px, len(self.cards)
        box = ttk.Frame(self.right, style="Card.TFrame", takefocus=1, cursor="hand2")
        box.pack(fill="x", pady=(p(8) if self.right.winfo_children()[0] is not box else 0, 0))
        head = tk.Frame(box, background=CARD, height=p(44))
        head.pack(fill="x", padx=(p(14), p(8)), pady=p(4))
        head.pack_propagate(value is not None)                # a long answer makes its row taller
        toggle = tk.Label(head, image=self.images["plus" + CARD], background=CARD, bd=0, width=p(40), height=p(44))
        toggle.pack(side="right")                             # first, so a long title never pushes it
        parts, mark = [head], None
        if number:
            mark = self._label(head, number, "body", FAINT, CARD, compound="center")
            mark.place(x=p(12), rely=.5, anchor="center")
            parts.append(mark)
        if value is None:
            name = self._label(head, title, "title", TEXT, CARD)
            name.pack(side="left", padx=(p(38 if number else 2), 0))
            if tag:
                note = self._label(head, tag, "small", GREEN, CARD)
                note.pack(side="left", padx=(p(8), 0))
                parts.append(note)
        else:
            slot = tk.Frame(head, background=CARD, width=p(168), height=p(44))
            slot.pack(side="left", padx=(p(2), p(8)))
            slot.pack_propagate(False)
            name = self._label(slot, title, "body", MUTED, CARD)
            name.pack(side="left", fill="y")
            answer = Wrapped(head, value, self.f["title"], TEXT, CARD)
            answer.pack(side="left", fill="both", expand=True, pady=p(10))
            parts += [slot, answer]
        parts.append(name)
        card = {"box": box, "parts": parts + [toggle], "mark": mark, "number": number, "toggle": toggle, "title": title,
                "value": value, "make": body, "chosen": chosen or (lambda: False), "body": None}
        self.cards.append(card)

        def press(event=None):
            act() if act else self.expand(n)
        for widget in [box] + parts:
            widget.bind("<Button-1>", press)
        toggle.bind("<Button-1>", lambda e: self.expand(n))
        box.bind("<space>", press)
        box.bind("<Return>", press)
        box.bind("<Right>", lambda e: self.expand(n))
        for key, step in (("<Down>", 1), ("<Up>", -1)):
            box.bind(key, lambda e, d=step: self.cards[(n + d) % len(self.cards)]["box"].focus_set())
        box.bind("<Enter>", lambda e: box.state(["active"]))
        box.bind("<Leave>", lambda e: box.state(["!active"]))

        def focused(event):
            box.state(["focus"])
            if box.focus_get() is box:                        # not when a link inside it was clicked
                self._reveal(box)
        box.bind("<FocusIn>", focused)
        box.bind("<FocusOut>", lambda e: box.state(["!focus"]))
        return card

    def expand(self, n: int) -> None:
        """Open or close a card's details without choosing it."""
        self.open = None if self.open == n else n
        self.repaint()

    @steady
    def repaint(self) -> None:
        p = self.px
        for n, card in enumerate(self.cards):
            on = card["chosen"]()
            back = TINT if on else CARD
            card["box"].state(["selected" if on else "!selected"])
            for part in card["parts"]:
                part.configure(background=back)
            if card["mark"] is not None:
                card["mark"].configure(image=self.images["tick"] if on else "", text="" if on else card["number"])
            card["toggle"].configure(image=self.images[("minus" if self.open == n else "plus") + back])
            if card["body"] is not None:
                card["body"].destroy()
                card["body"] = None
            if self.open == n:
                side = p(52 if card["number"] else 16)
                card["body"] = tk.Frame(card["box"], background=back)
                card["body"].pack(fill="x", padx=(side, p(52)), pady=(0, p(16)))
                card["make"](card["body"], back)
        self.paint_next()
        if self.open is not None:
            self._reveal(self.cards[self.open]["box"])

    def choose(self, n: int) -> None:
        """Choose card n. "None" and single answers replace the others; choosing again clears a multiple answer."""
        ident, picked = self.shown[n].id, list(self.draft or [])
        if self.page in PARTS:                                # one answer in each part
            part = ident.partition(":")[0]
            self.draft = [i for i in picked if not i.startswith(part + ":")] + [ident]
        elif self.page not in MANY:
            self.draft = [ident]
        elif ident in picked:
            self.draft = [i for i in picked if i != ident]
        elif not ident:
            self.draft = [""]
        else:
            wanted = {i for i in picked if i} | {ident}
            self.draft = [o.id for o in self.shown if o.id in wanted]
        self.open = n if ident in self.draft else None
        self.repaint()

    def _page_options(self):
        self.shown = self.options()
        for n, option in enumerate(self.shown):
            if option.heading:
                self._label(self.right, option.heading, "title", TEXT).pack(anchor="w", pady=(self.px(20) if n else 0, self.px(4)))

            def body(frame, back, o=option):
                self._words(frame, o.description, back=back)
                if o.effect and o.effect != o.description:
                    self._words(frame, o.effect, back=back, gap=8, lead="In your project:")
            self._card(option.label, body, f"{n + 1:02d}", lambda i=n: self.choose(i),
                       lambda i=option.id: i in (self.draft or []), "Recommended" if option.recommended else "")
        if self.page == "guide_details":
            self._field("Language", "Optional. You can also decide later with your assistant.", "guide_language")
        self.repaint()

    # ---- pages ----------------------------------------------------------
    def _page_welcome(self):
        p = self.px
        self.gain = tk.Frame(self.left, background=PANEL)
        for title, note in BENEFITS:
            row = tk.Frame(self.gain, background=PANEL)
            row.pack(fill="x", pady=(p(12), 0))
            tk.Label(row, image=self.images["gold"], background=PANEL, bd=0).pack(
                side="left", anchor="n", padx=(0, p(12)), pady=(p(7), 0))
            words = tk.Frame(row, background=PANEL)
            words.pack(side="left", fill="x", expand=True)
            self._words(words, title, "title", TEXT)
            self._words(words, note, leading=20)
        self._fit_benefits(self.left.winfo_height())          # after the buttons, so they always keep their room
        self._page_options()
        self._words(self.right, "Need code checks, a changelog or every option?", gap=24)
        self._links(self.right, [("Open the text menu", self.open_text_menu)], PANEL, 2)

    def _page_project(self):
        w = self.wizard
        if w.mode == "new":
            self.first_field = self._field("Project name", "Letters, numbers and spaces work best.", "name", first=True)
            self._field("One-sentence description", "Optional. What it is and who it is for.", "description")
            self._field("Where to create it", "A new folder is made here.", "parent", browse=True)
            self.preview = self._words(self.right, "", gap=16)
            self._update_preview()
            return
        self.first_field = self._field("Project folder", "The folder that holds your project.", "project", True, True)
        if w.mode == "existing":
            self._field("Project name", "Optional. Leave empty to use the folder name.", "name")
            self._field("One-sentence description", "Optional. What it is and who it is for.", "description")

    def _page_program(self):
        self.first_field = self._field("Program name", "The full name, as its maker writes it.", "host_name", first=True)
        self._field("Version", "Optional. Usually shown in the program's About screen.", "host_version")

    def _page_technology(self):
        self.first_field = self._field("Technology name", "Add the version if you know it, such as Unity 6 with C#.",
                                       "tech_name", first=True)

    def _page_version_system(self):
        self.first_field = self._field("Your version system", "A few words, such as: Rev A, Rev B, Rev C.",
                                       "version_name", first=True)

    def _page_guide_words(self):
        self.first_field = self._field("Your style", "A few words, such as: playful, short, for teenagers.", "guide_words",
                                       first=True)

    def _page_branding(self):
        self.first_field = self._field("Creator or company name", "Leave everything empty to skip this.", "brand_name",
                                       first=True)
        self._field("Copyright or credit line", "Optional. Left empty, it becomes © year and name.", "brand_credit")
        self._field("Website or contact", "Optional. Use only details that may become public.", "brand_contact")
        self._field("Brand colours", "Optional. Names or codes, such as dark green #16803C.", "brand_colours")
        self._words(self.right, "Have a logo? Put the file in the project's branding folder after setup.", gap=24)

    def _field(self, title, note, attr, browse=False, first=False):
        p, var = self.px, tk.StringVar(master=self.root, value=getattr(self.wizard, attr))
        var.trace_add("write", lambda *a: self._typed(attr, var.get()))
        self._label(self.right, title, "title", TEXT).pack(anchor="w", pady=(0 if first else p(24), 0))
        self._label(self.right, note, "body", MUTED).pack(anchor="w", pady=(p(2), p(8)))
        row = tk.Frame(self.right, background=PANEL)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=var, style="Field.TEntry", font=self.f["help"])
        entry.variable = var                                  # keep it alive with the field
        entry.bind("<Return>", lambda e: self.go_next())

        def pick():
            chosen = filedialog.askdirectory(parent=self.root, initialdir=var.get() or str(Path.home()),
                                             title=title, mustexist=True)
            if chosen:
                var.set(str(Path(chosen)))
        if browse:
            ttk.Button(row, text="Browse", style="Plain.TButton", command=pick).pack(side="right", padx=(p(8), 0))
        entry.pack(side="left", fill="x", expand=True)
        if browse:
            entry.lower(row.winfo_children()[1])              # Tab reaches the field before its button
        return entry

    def _typed(self, attr, value):
        setattr(self.wizard, attr, value)
        self._update_preview()
        self.paint_next()

    def _update_preview(self):
        if self.preview is not None:
            folder = self.wizard.project_folder() if self.wizard.name.strip() else None
            self.preview.change([("Your project folder will be:", self.f["strong"], TEXT),
                                 (str(folder), self.f["body"], MUTED)] if folder else
                                [(f"The folder name comes from the project name, such as {default_folder('My Project')}.",
                                  self.f["body"], MUTED)])

    def _row(self, title, value, lines=(), links=()):
        """A review row: what was chosen, what it means and how to change it."""
        def body(frame, back):
            for n, (lead, text) in enumerate(lines):
                self._words(frame, text.replace("`", ""), back=back, gap=8 if n else 0, lead=lead)
            if links:
                self._links(frame, [(label, lambda q=page: self.change(q)) for label, page in links], back)
        return self._card(title, body, value=value)

    def _page_review(self):
        plan, w = self.plan, self.wizard
        for n, problem in enumerate(plan.problems):
            self._words(self.right, problem, "strong", WARN, gap=8 if n else 0)
        if plan.problems:
            tk.Frame(self.right, background=PANEL, height=self.px(8)).pack()
        if plan.notes:
            self._row("Good to know", f"{len(plan.notes)} note{'s' if len(plan.notes) > 1 else ''}",
                      [("", note.removeprefix("Note: ")) for note in plan.notes])
        folder = w.project_folder()
        self._row("Your project", w.name.strip() or folder.name, [("Folder:", str(folder))], [("Change", "project")])
        for page in w.all_questions():
            if page == "group":
                self._answer_row("category", PAGES[page][0], [("Change", page)])
            elif page in PARTS:
                for part in PARTS[page]:
                    words = NAMED.get(part) if w.unlisted(part) else None
                    self._answer_row(part, guide.KIND_TITLES[part], [("Change", page)] + (
                        [("Change what you typed", words)] if words else []))
            elif page == "branding":
                brand = w.brand()
                lines = [("", "The name, credit line and contact go in docs/developer/branding.md, and the credit line in "
                          "README.md.")] if brand else [("", "No name or credit is added. You can do this later.")]
                self._row(PAGES[page][0], brand.get("name", "Not added"), lines, [("Change", page)])
            elif page in ASKED and page != "category":
                named = page in NAMED and w.unlisted(page)
                self._answer_row(page, PAGES[page][0], [("Change", page)] + (
                    [("Change what you typed", NAMED[page])] if named else []))
        if self.mode != "update":
            self._answer_row("distribution", PAGES["distribution"][0], [("Change", "distribution")])
        if self.mode == "new":
            rows = [(label, meaning) for heading, label, meaning in guide.choice_summary([], git=w.git, workflow=w.workflow)]
            snapshot = [("First snapshot:", "saved after the project is created." if w.first_commit else "not saved.")]
            self._row("Change history", rows[0][0], [("", rows[0][1])] + (snapshot if w.git else []),
                      [("Change", "history")] + ([("Change first snapshot", "snapshot")] if w.git else []))
        if plan.ok:
            self._files_row(plan)
        if plan.notes or self.mode == "update":
            self.open = 0 if plan.notes else len(self.cards) - 1
        self.repaint()

    def _answer_row(self, page, title, links):
        layers = [self.catalog[f"{page}:{i}"] for i in self.wizard.picks.get(page, [])
                  if f"{page}:{i}" in self.catalog]
        if layers:
            names = [self.wizard.typed_label(page) or layer.label if layer.data.get("ask_name") else layer.label
                     for layer in layers]
            lines = [(name + ":" if len(layers) > 1 else "", guide.explanation(layer))
                     for name, layer in zip(names, layers)]
        else:
            label, _, effect = NONE_TEXT.get(page, ("None", "", "Nothing is set up for this."))
            names, lines = [label], [("", effect)]
        value, language = ", ".join(names), self.wizard.language() if page == "guide_style" else ""
        if language:
            value += f", in {language}"
            lines.append(("Language:", language))
        self._row(title, value, lines, links)

    def _files_row(self, plan):
        text = plan.tree or "\n".join(plan.files)
        if plan.kept and self.mode == "existing":
            text += "\n\nKept as they are:\n" + "\n".join(plan.kept)

        def body(frame, back):
            box = tk.Text(frame, height=text.count("\n") + 1, width=20, wrap="char", background=back, foreground=MUTED,
                          relief="flat", bd=0, highlightthickness=0, font=("Consolas", -self.px(13)), takefocus=0)
            box.insert("1.0", text)
            box.configure(state="disabled")
            box.pack(fill="x")
        title = {"new": "Files to create", "existing": "Files to add", "update": "Changes"}[self.mode]
        self._card(title, body, value=f"{len(plan.files)} file{'' if len(plan.files) == 1 else 's'}")

    def _page_done(self):
        outcome = self.outcome
        start = outcome.root / "START-HERE.md"

        def made(frame, back):
            for n, message in enumerate(outcome.messages):
                self._words(frame, message, back=back, gap=8 if n else 0)
            links = [("Open project folder", lambda: self.open_path(outcome.root))]
            if start.is_file():
                links.append(("Open START-HERE.md", lambda: self.open_path(start)))
            self._links(frame, links, back)

        def tools(frame, back):
            steps = outcome.first_session or [("Any AI assistant", guide.NO_AI_FIRST_SESSION)]
            for n, (label, text) in enumerate(steps):
                self._words(frame, text.replace("`", ""), back=back, gap=8 if n else 0, lead=label + ":")

        def message(frame, back):
            self._words(frame, "The assistant will interview you about your project and write the answers into the "
                        "project documents.", back=back)
            self._words(frame, guide.STARTER_PROMPT, colour=TEXT, back=back, gap=8)
            self._links(frame, [("Copy message", self.copy_prompt)], back)

        def answers(frame, back):
            self._words(frame, "You can stop and continue later. Building starts once every TODO and TO CONFIRM in the "
                        "documents START-HERE.md lists is answered. Ask for one small step at a time, and ask it to "
                        "check its work.", back=back)
        def switching(frame, back):
            self._words(frame, "After every finished task the assistant saves a checkpoint. A handoff is only for "
                        "changing to another assistant or a new session.", back=back)
            for n, step in enumerate(guide.SWITCH_STEPS):
                self._words(frame, step, back=back, gap=8, lead=f"{n + 1}.")
            for words, name in ((guide.HANDOFF_PROMPT, "Copy first message"), (guide.RESUME_PROMPT, "Copy second message")):
                self._words(frame, words, colour=TEXT, back=back, gap=12)
                self._links(frame, [(name, lambda words=words: self.copy_prompt(words))], back)
            self._words(frame, "Forgot? Send the second message anyway. The new assistant checks for a missed handoff and "
                        "asks you before it continues.", back=back, gap=12)
        verb = {"new": "Project folder created", "existing": "Files added", "update": "Project updated"}[self.mode]
        self._card(verb, made, "\u2713", chosen=lambda: True)
        if self.mode != "update":
            for n, (title, body) in enumerate((("Open the project in your AI tool", tools),
                                               ("Send the first message", message), ("Answer its questions", answers))):
                self._card(title, body, f"{n + 1:02d}")
        if (outcome.root / ".agent" / "session.py").is_file():
            self._card("Switching assistants later?", switching, f"{len(self.cards):02d}")
        self.open = 0
        self.repaint()

    # ---- About ----------------------------------------------------------
    def _popup_open(self):
        return self.popup is not None and self.popup.winfo_exists()

    def show_about(self) -> None:
        """Small window about the product. The setup window waits behind it and keeps every answer."""
        if self._popup_open():
            return
        p, r, wide = self.px, self.root, self.px(400)
        box = self.popup = tk.Toplevel(r, background=PANEL)
        box.withdraw()
        box.title("About Scaff It")
        box.resizable(False, False)
        body = tk.Frame(box, background=PANEL)
        body.pack(padx=p(32), pady=p(28))
        tk.Frame(body, background=PANEL, width=wide, height=1).pack()
        self._words(body, "Why Scaff It was built", "heading", TEXT, leading=28)
        self._words(body, ABOUT_WHY, gap=8)
        self._words(body, "How it helps", "title", TEXT, gap=20)
        for title, note in ABOUT_HELPS:
            self._words(body, note, gap=8, lead=title)
        tk.Frame(body, background=LINE, height=max(1, p(1))).pack(fill="x", pady=(p(20), p(16)))
        foot = tk.Frame(body, background=PANEL)
        foot.pack(fill="x")
        words = tk.Frame(foot, background=PANEL)
        words.pack(side="left")
        self._label(words, CREDIT, "step", TEXT).pack(anchor="w")
        self._label(words, LICENCE, "small", MUTED).pack(anchor="w", pady=(p(2), 0))

        def close(event=None):
            box.grab_release()
            box.destroy()
            self.about.focus_set()

        shut = self.popup_close = ttk.Button(foot, text="Close", style="Plain.TButton", command=close)
        shut.pack(side="right")
        shut.bind("<Return>", close)
        box.bind("<Escape>", close)
        box.protocol("WM_DELETE_WINDOW", close)
        for text in body.winfo_children():                    # settle the wrapped height before placing it
            if isinstance(text, Paragraph):
                text.flow(wide)
        box.update_idletasks()
        if not r.winfo_viewable():                            # hidden window (tests): nothing to place or focus
            return
        width, height = box.winfo_reqwidth(), box.winfo_reqheight()
        x = r.winfo_rootx() + (r.winfo_width() - width) // 2
        y = r.winfo_rooty() + (r.winfo_height() - height) // 2
        box.geometry(f"+{max(0, min(x, r.winfo_screenwidth() - width))}"
                     f"+{max(0, min(y, r.winfo_screenheight() - height - p(80)))}")
        box.transient(r)
        box.deiconify()
        box.wait_visibility()
        box.grab_set()
        box.lift()
        shut.focus_force()                                    # Windows can leave a new window without the keyboard

        def settle():
            if box.winfo_exists() and box.focus_displayof() is None:
                shut.focus_force()
        box.after(60, settle)

    # ---- actions --------------------------------------------------------
    def copy_prompt(self, words=guide.STARTER_PROMPT):
        self.root.clipboard_clear()
        self.root.clipboard_append(words)
        self.say("Message copied. Paste it into your AI tool.", GREEN)

    def open_path(self, path):
        if hasattr(os, "startfile"):
            os.startfile(str(path))
        else:
            self.say(f"Open this in your file manager: {path}")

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
