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
        chosen = resolve(choices(features=("agent_guardrails",)), CATALOG, self.tmp).files["START-HERE.md"]
        self.assertNotIn("Recommended, but not chosen", chosen)

    def test_projects_without_ai_tools_get_general_guidance(self):
        text = resolve(choices(ai=()), CATALOG, self.tmp).files["START-HERE.md"]
        self.assertIn(guide.NO_AI_FIRST_SESSION, text)
        self.assertNotIn(".agent/CHECKPOINT.md", text)
        self.assertNotIn("Recommended, but not chosen", text)  # its requirement (an AI tool) is not met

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

    def test_every_page_renders_and_a_project_is_created(self):
        app = self.app
        app.go_next()
        self.assertEqual(app.page, "project")
        app.go_next()
        self.assertEqual(app.page, "project", "a name is required")
        self.assertIn("name", app.status.cget("text"))
        app.wizard.name, app.wizard.parent = "Window Demo", str(self.tmp)
        app.go_next()
        app.go_next()
        self.assertEqual(app.page, "making", "a category is required")
        app.wizard.set_pick("category", ["tool"])
        app.go_next()
        self.assertEqual(app.page, "making", "a platform is required")
        self.assertIn("place", app.status.cget("text"))
        app.wizard.set_pick("platform", ["windows"])
        for expected in ("building", "ai", "extras"):
            app.go_next()
            self.assertEqual(app.page, expected)
        app.more = True
        app.render()
        app.go_next()
        self.assertEqual(app.page, "review")
        self.assertEqual(app.next_button.cget("text"), "Create project")
        app.go_next()
        self.assertEqual(self.errors, [])
        self.assertEqual(app.page, "done")
        self.assertTrue((self.tmp / "Window-Demo" / "START-HERE.md").is_file())
        app.copy_prompt()
        self.assertEqual(self.tk.clipboard_get(), guide.STARTER_PROMPT)

    def test_side_panel_explains_the_hovered_choice(self):
        self.app._explain_layer("ai", "claude_code")
        self.assertEqual(self.app.side_title.cget("text"), "Claude Code")
        self.assertIn("CLAUDE.md", self.app.side_effect.cget("text"))

    def test_update_mode_has_fewer_pages(self):
        self.app.mode.set("update")
        self.app._mode_changed()
        self.assertEqual(self.app.pages, ("welcome", "project", "review", "done"))


if __name__ == "__main__":
    unittest.main()
