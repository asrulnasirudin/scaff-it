"""How it will be built: unlisted technologies, projects without programming, and options that fit."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
NEW = ROOT / "new_project.py"
REF = "stack:other_technology"
DOC = "docs/developer/technology.md"


def choices(category="app", platform="windows", stack=("other_technology",), name="Unity 6 with C#"):
    picks = {"category": [category], "platform": [platform], "state": ["new"], "distribution": ["none"],
             "ai": ["codex"], "feature": [], "stack": list(stack)}
    return Choices(name="Demo", folder="Demo", picks=picks, names={REF: name}, git=False)


def offered(category, platform):
    w = Wizard("new", CATALOG)
    w.set_pick("category", [category])
    w.set_pick("platform", [platform])
    return w, [o.id for o in w.options("stack")]


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def cli(self, category, *args, stdin=""):
        return subprocess.run([sys.executable, str(NEW), "Demo", "--category", category, "--platform", "windows",
                               "--ai", "codex", "--distribution", "none", "--features", "none", "--description", "x",
                               "--no-git", "--yes", "--out", str(self.tmp), *args],
                              input=stdin, capture_output=True, text=True, encoding="utf-8")

    def descriptor(self):
        return json.loads((self.tmp / "Demo" / ".project.json").read_text(encoding="utf-8"))


class OtherTechnology(Tmp):
    def test_typed_name_reaches_the_documents_and_rules(self):
        res = resolve(choices(), CATALOG, self.tmp)
        self.assertEqual(res.descriptor["stack"], ["other_technology"])
        self.assertEqual(res.descriptor["stack_names"], {"other_technology": "Unity 6 with C#"})
        self.assertIn("# Technology: Unity 6 with C#", res.files[DOC])
        for path in ("AGENTS.md", "PROJECT_SPEC.md", "START-HERE.md"):
            self.assertIn("Unity 6 with C#", res.files[path])
        self.assertIn("Never guess a function, setting, package or command", res.files["AGENTS.md"])
        self.assertIn(f"'{DOC}'", res.files[".agent/check.py"])
        self.assertNotIn("TO CONFIRM", res.files[DOC].split("\n## ")[0])
        self.assertNotIn("stack_names", resolve(choices(stack=("python",)), CATALOG, self.tmp).descriptor)

    def test_a_name_is_required(self):
        with self.assertRaises(ResolveError) as caught:
            resolve(choices(name=" "), CATALOG, self.tmp)
        self.assertIn("needs a name", str(caught.exception))

    def test_every_kind_of_project_can_use_it_and_it_comes_last(self):
        for layer in CATALOG.values():
            if layer.kind == "category":
                self.assertEqual(offered(layer.id, "windows")[1][-1], "other_technology", layer.id)

    def test_command_line_takes_or_asks_for_the_name(self):
        r = self.cli("app", "--stack", "other_technology=Next.js 16")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(self.descriptor()["stack_names"], {"other_technology": "Next.js 16"})

    def test_command_line_asks_for_a_missing_name(self):
        r = self.cli("app", "--stack", "other_technology", stdin="Flutter\n")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(self.descriptor()["stack_names"], {"other_technology": "Flutter"})

    def test_update_keeps_the_typed_name(self):
        res = resolve(choices(), CATALOG, self.tmp)
        apply(res)
        result = update.plan(res.root)
        self.assertEqual((result.changes, result.descriptor, result.edited), (0, "", []))


class OptionsThatFit(Tmp):
    def test_no_programming_is_the_default_for_creative_and_teaching(self):
        for category in ("creative", "teaching"):
            w, found = offered(category, "windows")
            self.assertIn("no_code", found)
            self.assertEqual(w.defaults("stack"), ["no_code"])
        self.assertNotIn("no_code", offered("app", "windows")[1])
        text = resolve(choices("creative", stack=("no_code",)), CATALOG, self.tmp).files["AGENTS.md"]
        self.assertIn("This project needs no programming", text)
        with self.assertRaises(ResolveError):
            resolve(choices("creative", stack=("no_code", "python")), CATALOG, self.tmp)

    def test_desktop_tools_are_not_offered_where_they_do_not_run(self):
        self.assertTrue({"electron", "tauri"} <= set(offered("app", "windows")[1]))
        self.assertFalse({"electron", "tauri"} & set(offered("app", "web")[1]))
        android = offered("app", "android")[1]
        self.assertNotIn("electron", android)
        self.assertIn("tauri", android)

    def test_existing_projects_with_a_poor_match_still_update(self):
        res = resolve(choices(platform="web", stack=("electron",)), CATALOG, self.tmp)
        apply(res)
        self.assertEqual(update.plan(res.root).changes, 0)

    def test_undecided_is_recommended_only_for_generic(self):
        self.assertTrue(offered("generic", "windows")[0].suggest_undecided())
        self.assertFalse(offered("app", "windows")[0].suggest_undecided())
        r = self.cli("generic", stdin="\n")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("0) Undecided  (recommended)", r.stdout)
        self.assertEqual(self.descriptor()["stack"], [])


class BuildOptionsWindow(unittest.TestCase):
    def test_window_asks_for_the_technology_and_marks_recommendations(self):
        import tkinter
        try:
            root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"no display: {exc}")
        root.withdraw()
        self.addCleanup(lambda: root.winfo_exists() and root.destroy())
        from scaffolder.tooling.window import SetupWindow
        app = SetupWindow(root, CATALOG)

        def pick(label):
            app.choose([o.label for o in app.shown].index(label))
            app.go_next()

        def recommended():
            return [o.label for o in app.shown if o.recommended]
        with tempfile.TemporaryDirectory() as folder:
            pick("Full setup")
            app.first_field.variable.set("Demo")
            app._typed("parent", folder)
            app.go_next()
            pick("Creative visuals and audio")
            pick("Other creative work")
            pick("Windows")
            self.assertEqual(recommended(), ["No programming needed"])
            app.go_back()
            app.go_back()
            app.go_back()
            pick("Not sure yet")
            app.go_next()
            self.assertEqual((app.page, recommended()), ("stack", ["Undecided"]))
            pick("Other technology")
            self.assertEqual(app.page, "technology")
            app.go_next()
            self.assertEqual(app.page, "technology", "a name is required")
            app.first_field.variable.set("Laravel 13")
            app.go_next()
            pick("Codex")
            pick("Not sure yet")
            pick("Semantic Versioning (1.4.2)")
            pick("No user guide")
            pick("No extras")
            app.go_next()
            self.assertEqual(app.page, "review")
            row = next(c for c in app.cards if c["title"] == "How it will be built")
            self.assertEqual(row["value"], "Laravel 13")
            self.assertTrue(app.plan.ok, app.plan.problems)


if __name__ == "__main__":
    unittest.main()
