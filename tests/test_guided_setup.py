"""Beginner guidance: profile explanations, START-HERE.md, the setup window's logic and the window itself."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import guide  # noqa: E402
from scaffolder.layers import LayerError, _load_one, load_catalog  # noqa: E402
from scaffolder.resolve import Choices, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()


def choices(ai=("claude_code",), features=(), git=False):
    picks = {"category": ["app"], "platform": ["windows"], "state": ["new"], "distribution": ["none"],
             "ai": list(ai), "feature": list(features)}
    c = Choices(name="Demo", folder="Demo", picks=picks, versions={})
    c.git = git
    return c


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()


class ProfileExplanations(unittest.TestCase):
    def test_every_visible_choice_explains_what_it_does(self):
        for ref, layer in CATALOG.items():
            if layer.hidden or layer.kind == "base":
                continue
            self.assertTrue(layer.data.get("description"), f"{ref} needs a description")
            self.assertTrue(layer.data.get("chosen"), f"{ref} needs 'chosen': what the choice does to the project")

    def test_every_ai_tool_says_how_to_open_the_project(self):
        for layer in CATALOG.values():
            if layer.kind == "ai" and not layer.hidden:
                self.assertTrue(layer.data.get("first_session"), f"{layer.ref} needs 'first_session'")

    def test_explanation_keys_are_validated(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "feature" / "bad.toml"
            path.parent.mkdir()
            path.write_text('id = "bad"\nkind = "feature"\nlabel = "Bad"\nversion = "1"\nprofile_format = 1\n'
                            'recommended = "yes"\n', encoding="utf-8")
            with self.assertRaises(LayerError):
                _load_one(path, "feature")

    def test_glossary_covers_the_terms_the_window_offers(self):
        from scaffolder.tooling.window import TERMS
        glossary = guide.load_glossary()
        self.assertGreaterEqual(len(glossary), 15)
        for page, keys in TERMS.items():
            for key in keys:
                self.assertIn(key, glossary, f"{page} offers '{key}', which the glossary lacks")


class StartHere(Tmp):
    def test_new_projects_explain_each_choice_and_the_first_session(self):
        res = resolve(choices(features=("user_testing",), git=True), CATALOG, self.tmp)
        text = res.files["START-HERE.md"]
        self.assertIn("**AI coding tools: Claude Code.**", text)
        self.assertIn(CATALOG["ai:claude_code"].data["chosen"], text)
        self.assertIn(CATALOG["feature:user_testing"].data["chosen"], text)
        self.assertIn("**Change history: Git (simple).**", text)
        self.assertIn(CATALOG["ai:claude_code"].data["first_session"], text)
        self.assertIn(guide.STARTER_PROMPT, text)
        self.assertIn("`python .agent/verify.py` runs them all", text)
        self.assertIn("**Git:**", text)
        self.assertNotIn("@@", text)
        self.assertIn("START-HERE.md", res.files["README.md"])

    def test_recommended_extras_that_were_skipped_are_named(self):
        text = resolve(choices(), CATALOG, self.tmp).files["START-HERE.md"]
        self.assertIn("Recommended, but not chosen", text)
        self.assertIn("**Enforced AI safety rules:**", text)
        self.assertIn("**Security hardening:**", text)
        chosen = resolve(choices(features=("agent_guardrails", "security_hardening")), CATALOG, self.tmp).files["START-HERE.md"]
        self.assertNotIn("Recommended, but not chosen", chosen)

    def test_projects_without_ai_tools_get_general_guidance(self):
        text = resolve(choices(ai=()), CATALOG, self.tmp).files["START-HERE.md"]
        self.assertIn(guide.NO_AI_FIRST_SESSION, text)
        self.assertNotIn(".agent/CHECKPOINT.md", text)
        self.assertNotIn("**Enforced AI safety rules:**", text)  # its requirement (an AI tool) is not met

    def test_starting_point_is_not_repeated_in_the_summary(self):
        rows = guide.choice_summary(resolve(choices(), CATALOG, self.tmp).layers)
        self.assertNotIn("Starting point", [heading for heading, _, _ in rows])


class WizardLogic(Tmp):
    def wizard(self, mode="new"):
        w = Wizard(mode, CATALOG)
        w.name, w.parent = "Recipe Finder", str(self.tmp)
        return w

    def test_recommended_extras_start_selected(self):
        self.assertEqual(self.wizard().picks["feature"], ["agent_guardrails"])

    def test_later_answers_that_become_impossible_are_dropped(self):
        w = self.wizard()
        w.set_pick("category", ["app"])
        w.set_pick("platform", ["windows"])
        w.set_pick("stack", ["winui3"])
        w.set_pick("ai", ["claude_code"])
        w.set_pick("category", ["website"])
        self.assertEqual(w.picks["stack"], [])
        w.set_pick("ai", [])
        self.assertNotIn("agent_guardrails", w.picks["feature"])

    def test_skipping_ai_tools_drops_extras_that_need_one(self):
        w = self.wizard()
        w.set_pick("category", ["tool"])
        w.set_pick("platform", ["windows"])
        self.assertIn("agent_guardrails", w.picks["feature"])
        plan = w.plan()  # the AI page was never answered
        self.assertTrue(plan.ok, plan.problems)
        self.assertNotIn("agent_guardrails", w.picks["feature"])

    def test_questions_follow_the_answers_and_ask_again_when_one_stops_fitting(self):
        w = self.wizard()
        self.assertEqual(w.next_unanswered(), "group")
        for kind, ids in (("category", ["app"]), ("platform", ["windows"]), ("stack", ["winui3"]), ("ai", []),
                          ("privacy", ["none"]), ("versioning", ["semantic"]), ("guide", ["none"]), ("feature", [])):
            w.answer(kind, ids)
        self.assertIsNone(w.next_unanswered())
        self.assertNotIn("target", w.questions())
        w.answer("category", ["extension"])
        self.assertEqual(w.next_unanswered(), "target")
        w.answer("target", ["blender"])
        self.assertEqual(w.next_unanswered(), "stack")
        self.assertEqual(Wizard("update", CATALOG).questions(), ["project", "review"])

    def test_host_program_is_asked_only_when_it_applies(self):
        w = self.wizard()
        w.set_pick("category", ["app"])
        self.assertFalse(w.show_targets())
        w.set_pick("category", ["extension"])
        self.assertTrue(w.show_targets() and w.target_required())
        self.assertIn("program", w.choice_problem("target"))

    def test_project_page_problems_are_plain(self):
        w = Wizard("new", CATALOG)
        self.assertEqual(w.details_problem(), "Give the project a name.")
        u = Wizard("update", CATALOG)
        u.project = str(self.tmp)
        self.assertIn("not set up with Scaff It", u.details_problem())

    def test_plan_then_create_a_new_project(self):
        w = self.wizard()
        w.set_pick("category", ["app"])
        w.set_pick("platform", ["windows"])
        w.set_pick("ai", ["codex"])
        w.git = False
        plan = w.plan()
        self.assertTrue(plan.ok, plan.problems)
        self.assertIn("START-HERE.md", plan.files)
        self.assertFalse((self.tmp / "Recipe-Finder").exists(), "planning must not write")
        outcome = w.create(plan)
        self.assertTrue((outcome.root / "START-HERE.md").is_file())
        self.assertEqual([label for label, _ in outcome.first_session], ["Codex"])
        self.assertIn("Nothing was installed", outcome.messages[-1])

    def test_an_occupied_folder_is_refused_before_writing(self):
        (self.tmp / "Recipe-Finder").mkdir()
        (self.tmp / "Recipe-Finder" / "notes.txt").write_text("mine", encoding="utf-8")
        w = self.wizard()
        w.set_pick("category", ["app"])
        w.set_pick("platform", ["windows"])
        plan = w.plan()
        self.assertFalse(plan.ok)
        with self.assertRaises(ValueError):
            w.create(plan)
        self.assertEqual(sorted(p.name for p in (self.tmp / "Recipe-Finder").iterdir()), ["notes.txt"])

    def test_existing_projects_keep_their_files(self):
        project = self.tmp / "Mine"
        project.mkdir()
        (project / "README.md").write_text("my readme\n", encoding="utf-8")
        w = Wizard("existing", CATALOG)
        w.project = str(project)
        w.set_pick("category", ["tool"])
        w.set_pick("platform", ["windows"])
        w.set_pick("ai", ["claude_code"])
        plan = w.plan()
        self.assertTrue(plan.ok, plan.problems)
        self.assertIn("README.md", plan.kept)
        w.create(plan)
        self.assertEqual((project / "README.md").read_text(encoding="utf-8"), "my readme\n")
        self.assertTrue((project / "START-HERE.md").is_file())

    def test_update_mode_previews_then_applies(self):
        w = self.wizard()
        w.set_pick("category", ["app"])
        w.set_pick("platform", ["windows"])
        w.set_pick("ai", ["claude_code"])
        w.git = False
        root = w.create(w.plan()).root
        (root / "START-HERE.md").unlink()
        descriptor = json.loads((root / ".project.json").read_text(encoding="utf-8"))
        descriptor["scaffold"]["managed_files"] = [m for m in descriptor["scaffold"]["managed_files"]
                                                   if m["path"] != "START-HERE.md"]
        (root / ".project.json").write_text(json.dumps(descriptor), encoding="utf-8")
        u = Wizard("update", CATALOG)
        u.project = str(root)
        plan = u.plan()
        self.assertIn("START-HERE.md", plan.files)
        u.create(plan)
        self.assertTrue((root / "START-HERE.md").is_file())


class SetupWindowRun(Tmp):
    """Drive the real window without showing it; skipped where no display is available."""

    def setUp(self):
        super().setUp()
        import tkinter
        try:
            self.tk = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"no display: {exc}")
        self.tk.withdraw()
        self.addCleanup(lambda: self.tk.winfo_exists() and self.tk.destroy())
        from scaffolder.tooling.window import SetupWindow
        self.app = SetupWindow(self.tk, CATALOG)
        self.errors = []
        self.app.report_error = lambda title, text: self.errors.append(text)

    def pick(self, *labels):
        """Answer the current question by its card titles, then go on."""
        for label in labels:
            self.app.choose([o.label for o in self.app.shown].index(label))
        self.app.go_next()

    def green(self):
        return self.app.next_button.cget("style") == "Green.TButton"

    def start_new(self, name="Window Demo"):
        self.pick("Full setup")
        self.app.first_field.variable.set(name)
        self.app._typed("parent", str(self.tmp))
        self.app.go_next()

    def to_review(self):
        self.start_new()
        self.pick("Applications")
        self.pick("Command-line tool or library")
        self.pick("Windows")
        self.pick("Undecided")
        self.pick("Claude Code")
        self.pick("Semantic Versioning (1.4.2)")
        self.pick("No user guide")
        self.pick("Enforced AI safety rules")
        self.assertEqual((self.app.page, self.app.next_button.cget("text")), ("branding", "Skip for now"))
        self.app.go_next()
        self.assertEqual(self.app.page, "review")

    def row(self, title):
        return next(c for c in self.app.cards if c["title"] == title)

    def test_every_page_needs_an_answer_and_a_project_is_created(self):
        app = self.app
        self.assertEqual(app.page, "welcome")
        self.assertFalse(self.green(), "nothing is chosen in advance")
        app.go_next()
        self.assertEqual(app.page, "welcome")
        self.pick("Full setup")
        self.assertEqual((app.page, self.green()), ("project", False))
        app.go_next()
        self.assertEqual(app.page, "project", "a name is required")
        self.assertIn("name", app.status.cget("text"))
        app._typed("parent", str(self.tmp))
        app.first_field.variable.set("Window Demo")
        self.assertTrue(self.green())
        self.assertIn("Window-Demo", app.preview.text())
        app.go_next()
        for page, answer in (("group", "Applications"), ("category", "Command-line tool or library"), ("platform", "Windows"),
                             ("stack", "Undecided"), ("ai", "Claude Code"),
                             ("versioning", "Semantic Versioning (1.4.2)"), ("guide", "No user guide"),
                             ("feature", "No extras")):
            self.assertEqual((app.page, self.green()), (page, False))
            app.go_next()
            self.assertEqual(app.page, page, f"{page} needs an answer")
            self.assertTrue(app.status.cget("text"))
            self.pick(answer)
        app.go_next()                                         # credits are optional
        self.assertEqual((app.page, self.green()), ("review", True))
        self.assertEqual(app.next_button.cget("text"), "Create project")
        self.assertFalse((self.tmp / "Window-Demo").exists(), "nothing is written before the review is accepted")
        for n in range(len(app.cards)):
            app.expand(n)
        app.wizard.git = False
        app.plan = app.wizard.plan()
        app.go_next()
        self.assertEqual(self.errors, [])
        self.assertEqual(app.page, "done")
        self.assertTrue((self.tmp / "Window-Demo" / "START-HERE.md").is_file())
        for n in range(1, len(app.cards)):
            app.expand(n)
        app.copy_prompt()
        self.assertEqual(self.tk.clipboard_get(), guide.STARTER_PROMPT)

    def test_open_card_explains_the_choice_without_choosing_it(self):
        from scaffolder.tooling.look import Paragraph
        self.start_new()
        self.pick("Website")
        self.pick("Web browser")
        self.pick("Undecided")
        app = self.app
        app.expand([o.label for o in app.shown].index("Claude Code"))
        text = " ".join(w.text() for w in app.cards[app.open]["body"].winfo_children() if isinstance(w, Paragraph))
        self.assertIn("CLAUDE.md", text)
        self.assertFalse(app.draft)
        self.assertFalse(self.green())

    def test_none_and_real_answers_exclude_each_other(self):
        self.start_new()
        self.pick("Website")
        self.pick("Web browser")
        self.pick("Undecided")
        app, labels = self.app, [o.label for o in self.app.shown]
        app.choose(labels.index("Codex"))
        app.choose(labels.index("Claude Code"))
        self.assertEqual(sorted(app.draft), ["claude_code", "codex"])
        app.choose(labels.index("None yet"))
        self.assertEqual(app.draft, [""])
        app.choose(labels.index("Codex"))
        self.assertEqual(app.draft, ["codex"])
        app.choose(labels.index("Codex"))
        self.assertFalse(self.green())

    def test_back_keeps_answers(self):
        self.start_new()
        self.pick("Website")
        self.app.go_back()
        self.assertEqual((self.app.page, self.app.draft), ("group", ["web"]))
        self.app.go_back()
        self.assertEqual(self.app.first_field.get(), "Window Demo")

    def test_changing_an_answer_returns_to_the_review(self):
        app = self.app
        self.to_review()
        app.change("ai")
        app.go_back()
        self.assertEqual(app.page, "review", "cancel leaves the answer alone")
        app.change("ai")
        self.pick("Codex")
        self.assertEqual(app.page, "review")
        self.assertIn("Codex", self.row("AI coding tools")["value"])
        app.change("group")
        self.pick("Applications")
        self.assertEqual((app.page, app.draft), ("category", ["tool"]), "the type is asked again, with the old answer")
        self.pick("Extension / plugin for a host application")
        self.assertEqual(app.page, "target", "a new question that applies is asked first")
        self.assertEqual(app.back_button.cget("text"), "Cancel")
        self.pick("Blender")
        self.assertEqual(app.page, "privacy", "tools are not asked about people, extensions are")
        self.pick("No")
        self.assertEqual(app.page, "review")

    def test_cancel_puts_every_answer_back_even_halfway_through_a_change(self):
        app = self.app
        self.to_review()
        before = app.wizard.remember()
        app.change("stack")
        self.pick("Other technology")
        self.assertEqual((app.page, app.back_button.cget("text")), ("technology", "Cancel"))
        app.go_back()
        self.assertEqual((app.page, app.wizard.remember()), ("review", before))
        app.change("group")
        self.pick("Applications")
        self.pick("Extension / plugin for a host application")
        app.go_back()
        self.assertEqual((app.page, app.wizard.remember()), ("review", before))
        app.change("project")
        app.first_field.variable.set("")
        app.go_back()
        self.assertEqual(self.row("Your project")["value"], "Window Demo")
        self.assertTrue(app.plan.ok, app.plan.problems)

    def test_the_review_shows_long_answers_in_full_and_the_guide_language(self):
        from scaffolder.tooling.look import Wrapped
        app = self.app
        self.to_review()
        app.wizard.answer("guide", ["web"])
        app.wizard.answer("guide_details", ["guide_when:changes", "guide_style:friendly"])
        app.wizard.guide_language = "Malay"
        app._go("review")
        self.assertEqual(self.row("Guide style")["value"], "Friendly, in Malay")
        label = next(part for part in self.row("Extras")["parts"] if isinstance(part, Wrapped))
        self.assertEqual(label.cget("text"), self.row("Extras")["value"])
        alone = Wrapped(self.tk, "Enforced AI safety rules, Terms and licence", app.f["title"], "black", "white")
        self.tk.update_idletasks()
        one_line = alone.winfo_reqheight()
        alone.fit(120)
        self.tk.update_idletasks()
        self.assertGreater(alone.winfo_reqheight(), one_line)

    def test_messages_agree_about_the_first_snapshot(self):
        from unittest.mock import patch
        from scaffolder import gitops
        if not gitops.available():
            self.skipTest("Git is not installed")
        self.to_review()
        res = self.app.plan.detail
        for wanted in (False, True):
            folder = self.tmp / str(wanted)
            folder.mkdir()
            res.root, res.choices.first_commit = folder, wanted
            with patch.object(gitops, "first_commit", return_value=(True, "First commit created.")), \
                    patch.object(gitops, "use_hooks_dir", return_value=(True, "")), patch.object(Path, "chmod"), \
                    patch.object(Path, "stat"):
                text = " ".join(self.app.wizard._git(res))
            self.assertEqual(("No commit was made" in text, "First commit created" in text), (not wanted, wanted))

    def test_focusing_a_link_does_not_scroll_its_whole_card(self):
        from unittest.mock import patch
        app = self.app
        self.to_review()
        box = app.cards[1]["box"]
        with patch.object(app, "_reveal") as reveal:
            with patch.object(type(box), "focus_get", return_value=None):
                box.event_generate("<FocusIn>")
            reveal.assert_not_called()
            with patch.object(type(box), "focus_get", return_value=box):
                box.event_generate("<FocusIn>")
            reveal.assert_called_once_with(box)

    def test_sharing_and_history_are_changed_from_the_review(self):
        app = self.app
        self.to_review()
        self.assertEqual(self.row("Change history")["value"], "Git (simple)")
        app.change("snapshot")
        self.pick("Save a first snapshot")
        self.assertTrue(app.plan.detail.choices.first_commit)
        app.change("history")
        self.pick("No change history")
        self.assertEqual(self.row("Change history")["value"], "No Git")
        self.assertFalse(app.plan.detail.choices.git or app.plan.detail.choices.first_commit)
        app.change("distribution")
        self.pick("Installer")
        self.assertEqual(self.row("Sharing")["value"], "Installer")

    def test_an_occupied_folder_keeps_create_grey(self):
        (self.tmp / "Window-Demo").mkdir()
        (self.tmp / "Window-Demo" / "notes.txt").write_text("mine", encoding="utf-8")
        self.to_review()
        self.assertFalse(self.green())
        self.app.go_next()
        self.assertEqual(self.app.page, "review")
        self.assertEqual([p.name for p in (self.tmp / "Window-Demo").iterdir()], ["notes.txt"])

    def test_adding_to_an_existing_project_then_updating_it(self):
        app, project = self.app, self.tmp / "Mine"
        project.mkdir()
        (project / "README.md").write_text("my readme\n", encoding="utf-8")
        self.pick("Add Scaff It to an existing project")
        app.first_field.variable.set(str(project))
        app.go_next()
        self.pick("Website")
        self.pick("Web browser")
        self.pick("Undecided")
        self.pick("None yet")
        self.pick("Not sure yet")
        self.pick("Calendar versions (2026.12.1)")
        self.pick("No user guide")
        self.pick("No extras")
        app.go_next()
        self.assertEqual(app.next_button.cget("text"), "Add files")
        app.go_next()
        self.assertEqual((app.page, self.errors), ("done", []))
        self.assertEqual((project / "README.md").read_text(encoding="utf-8"), "my readme\n")
        app.mode, app.start, app.page, app.draft = None, None, "welcome", None
        app.show("welcome")
        self.pick("Update a project made with Scaff It")
        self.assertEqual(app.wizard.questions(), ["project", "review"])
        app.first_field.variable.set(str(self.tmp))
        self.assertFalse(self.green(), "only projects made with Scaff It can be updated")
        app.first_field.variable.set(str(project))
        app.go_next()
        self.assertEqual(app.next_button.cget("text"), "Apply update")
        app.go_next()
        self.assertEqual((app.page, self.errors), ("done", []))

    def test_terms_swap_the_help_text_and_back(self):
        self.pick("Full setup")
        before = self.app.help_text.text()
        self.app.explain_term("project_spec")
        self.assertIn(guide.load_glossary()["project_spec"][1].replace("`", ""), self.app.help_text.text())
        self.app.explain_term("project_spec")
        self.assertEqual(self.app.help_text.text(), before)

    @unittest.skipUnless(sys.platform == "win32", "the still picture is Windows only")
    def test_screen_changes_happen_behind_a_picture_that_always_goes_away(self):
        still = self.app.still
        self.tk.deiconify()
        self.tk.update()
        with still:
            self.assertTrue(still.cover.winfo_viewable())
            self.app.show("welcome")                          # a nested change keeps the same picture
            self.assertTrue(still.cover.winfo_viewable())
        self.assertFalse(still.cover.winfo_viewable())
        with self.assertRaises(ValueError):
            with still:
                raise ValueError("a failure must not leave the window covered")
        self.assertFalse(still.cover.winfo_viewable())
        self.assertEqual(still.depth, 0)

    def test_about_names_the_maker_and_closes(self):
        self.app.show_about()
        self.assertTrue(self.app._popup_open())
        self.app.popup_close.invoke()
        self.assertFalse(self.app._popup_open())

    def test_window_never_opens_larger_than_the_screen(self):
        px = self.app.px
        for wide, tall in ((960, 540), (1366, 768), (2560, 1440)):
            sizes = self.app.sizes(px(wide), px(tall))
            self.assertTrue(sizes[0] <= px(wide) and sizes[1] < px(tall) and sizes[2] <= sizes[0] and sizes[3] <= sizes[1])


if __name__ == "__main__":
    unittest.main()
