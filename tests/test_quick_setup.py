"""Quick setup, and the novel, script and mobile app types with iPhone and iPad."""
import json
import subprocess
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import guide, update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import layers_of, load_catalog  # noqa: E402
from scaffolder.resolve import Choices, resolve  # noqa: E402
from scaffolder.tooling import window  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()


def choices(category, platform="windows", stack=()):
    return Choices(name="Demo", folder="Demo", git=False, picks={
        "category": [category], "platform": [platform], "state": ["new"], "distribution": ["none"], "ai": ["codex"],
        "stack": list(stack), "feature": []})


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()


class Quick(Tmp):
    def wizard(self, category):
        w = Wizard("new", CATALOG, quick=True)
        w.name, w.parent = "Demo", str(self.tmp)
        w.group = guide.groups_of(CATALOG[f"category:{category}"])[0]
        w.answer("category", [category])
        return w

    def test_every_type_reaches_a_valid_plan_in_a_few_questions(self):
        for layer in layers_of(CATALOG, "category"):
            with self.subTest(layer.id):
                w = self.wizard(layer.id)
                answers = {"platform": ["android" if layer.id == "mobile_app" else "windows"], "target": ["blender"],
                           "ai": ["codex"]}
                while (page := w.next_unanswered()):
                    w.answer(page, answers[page])
                self.assertLessEqual(len(w.questions()), 7)
                plan = w.plan()
                self.assertTrue(plan.ok, plan.problems)

    def test_only_what_cannot_be_guessed_is_asked(self):
        for category, extra in (("novel", []), ("website", []), ("web_app", []), ("cad", []), ("app", ["platform"]),
                                ("mobile_app", ["platform"]), ("extension", ["target"]), ("game", ["target", "platform"])):
            asked = [p for p in self.wizard(category).questions() if p not in ("project", "group", "category", "ai", "review")]
            self.assertEqual(asked, extra, category)

    def test_suggestions_are_the_usual_ones_and_privacy_stays_on(self):
        w = self.wizard("web_app")
        w.answer("ai", ["claude_code"])
        self.assertIsNone(w.next_unanswered())
        self.assertEqual((w.picks["platform"], w.picks["privacy"], w.picks["versioning"], w.picks["guide"]),
                         (["web"], ["unsure"], ["semantic"], ["none"]))
        self.assertLessEqual({"agent_guardrails", "security_hardening"}, set(w.picks["feature"]))
        w.answer("ai", [])
        self.assertNotIn("agent_guardrails", w.picks["feature"], "suggestions follow the answers")
        w = self.wizard("novel")
        self.assertEqual((w.picks["stack"], len(w.picks["platform"])), (["no_code"], 1))

    def test_a_changed_answer_is_kept_and_new_needs_are_asked(self):
        w = self.wizard("web_app")
        w.answer("ai", ["codex"])
        w.answer("versioning", ["calendar"])
        w.answer("feature", [])
        w.answer("category", ["app"])
        self.assertEqual((w.picks["versioning"], w.picks["feature"]), (["calendar"], []))
        self.assertEqual(w.next_unanswered(), "platform", "a suggested place is asked once it matters")
        w.answer("stack", ["other_technology"])
        self.assertIn("technology", w.questions())

    def test_command_line(self):
        r = subprocess.run([sys.executable, str(ROOT / "new_project.py"), "Demo", "--quick", "--category", "novel", "--ai",
                            "codex", "--out", str(self.tmp), "--no-git", "--yes"], capture_output=True, text=True, input="")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("QUESTION", r.stdout)
        d = json.loads((self.tmp / "Demo/.project.json").read_text(encoding="utf-8"))
        self.assertEqual((d["stack"], d["versioning"], d["features"]["agent_guardrails"]), (["no_code"], {"system": "simple"}, True))


class Types(Tmp):
    def test_novel_and_script_keep_the_author_in_charge(self):
        for category, documents, rules in (
                ("novel", ("docs/developer/story-plan.md", "docs/developer/story-bible.md", "characters/00-template.md"),
                 ("Never rewrite, shorten or smooth over", "named living author", "how much", "publisher")),
                ("script", ("docs/developer/script-plan.md", "docs/developer/scene-list.md", "characters/00-template.md"),
                 ("Never overwrite a draft", "never adapt someone's work", "Label running time as an estimate"))):
            files = resolve(choices(category, stack=["no_code"]), CATALOG, self.tmp).files
            text = files["AGENTS.md"] + files["PROJECT_SPEC.md"] + files["START-HERE.md"]
            for path in documents:
                self.assertIn(path, files)
            for rule in rules:
                self.assertIn(rule.lower(), (text + files[documents[0]]).lower(), rule)
            self.assertIn(documents[0], files[".agent/check.py"])
            self.assertNotIn("TO CONFIRM", files[documents[0]].split("\n## ")[0])
            self.assertNotIn("docs/developer/data-inventory.md", files)

    def test_mobile_app_offers_phones_only(self):
        w = Wizard("new", CATALOG)
        w.answer("category", ["mobile_app"])
        self.assertEqual({o.id for o in w.options("platform")}, {"android", "ios"})
        self.assertLessEqual({"guide", "privacy"}, set(w.questions()))
        w.answer("platform", ["android"])
        self.assertIn("android_kotlin", {o.id for o in w.options("stack")})
        self.assertEqual(w.picks["versioning"], ["semantic_build"])
        w.answer("platform", ["ios"])
        found = {o.id for o in w.options("stack")}
        self.assertIn("other_technology", found)
        self.assertFalse({"android_kotlin", "electron", "winui3"} & found)
        w.answer("category", ["app"])
        self.assertIn("windows", {o.id for o in w.options("platform")})

    def test_iphone_rules_and_signing_files(self):
        files = resolve(choices("mobile_app", "ios"), CATALOG, self.tmp).files
        self.assertIn("needs Xcode on a Mac", files["AGENTS.md"])
        self.assertIn("*.mobileprovision", files[".gitignore"])
        self.assertIn("docs/developer/store-checklist.md", files)
        self.assertIn("Never build database queries", files["AGENTS.md"], "the security rules apply to phone apps")

    def test_new_types_update_cleanly_and_older_android_apps_still_work(self):
        for category, platform, stack in (("novel", "windows", []), ("script", "windows", []), ("mobile_app", "ios", []),
                                          ("app", "android", ["android_kotlin"])):
            c = choices(category, platform, stack)
            c.folder = category
            res = resolve(c, CATALOG, self.tmp)
            apply(res)
            self.assertEqual(update.plan(res.root).changes, 0)


class QuickWindow(Tmp):
    def setUp(self):
        super().setUp()
        try:
            self.tk = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"no display: {exc}")
        self.tk.withdraw()
        self.addCleanup(lambda: self.tk.winfo_exists() and self.tk.destroy())
        self.app = window.SetupWindow(self.tk, CATALOG)

    def pick(self, label):
        self.app.choose([o.label for o in self.app.shown].index(label))
        self.app.go_next()

    def test_quick_setup_in_five_steps_with_every_answer_changeable(self):
        app = self.app
        self.assertEqual([o.label for o in app.shown if o.recommended], ["Quick setup"])
        self.pick("Quick setup")
        app.first_field.variable.set("Demo")
        app._typed("parent", str(self.tmp))
        app.go_next()
        for label in ("Applications", "Web app", "Codex"):
            self.pick(label)
        self.assertEqual(app.page, "review")
        self.assertTrue(app.plan.ok, app.plan.problems)
        self.assertIn("suggested answer", app.help_text.text())
        rows = {c["title"]: c["value"] for c in app.cards}
        self.assertEqual((rows["Where people will use it"], rows["How it will be built"], rows["Information about people"],
                          rows["User guide"], rows["Credits and branding"]),
                         ("Web browser", "Undecided", "Not sure yet", "No user guide", "Not added"))
        for page, shown in (("stack", [""]), ("privacy", ["unsure"]), ("platform", ["web"])):
            app.change(page)
            self.assertEqual(app.draft, shown, "the suggested answer in the review is marked")
            app.go_back()
        app.change("guide")
        self.pick("PDF")
        self.assertEqual(app.page, "review")
        rows = {c["title"]: c["value"] for c in app.cards}
        self.assertEqual((rows["User guide"], rows["Guide style"]), ("PDF", "Friendly"))
        app.change("branding")
        app.first_field.variable.set("Kedai Kopi")
        app.go_next()
        self.assertEqual(app.page, "review")
        app.wizard.git = False
        app.plan = app.wizard.plan()
        app.go_next()
        self.assertEqual(app.page, "done")
        self.assertTrue((self.tmp / "Demo/docs/developer/branding.md").is_file())

    def test_switching_to_full_setup_keeps_what_was_typed_and_asks_the_rest(self):
        app = self.app
        self.pick("Quick setup")
        app.first_field.variable.set("Demo")
        app._typed("parent", str(self.tmp))
        app.go_next()
        self.pick("Website")
        self.assertEqual(app.page, "ai")
        app.go_back()
        app.go_back()
        app.go_back()
        self.assertEqual((app.page, app.draft), ("welcome", ["quick"]))
        self.pick("Full setup")
        self.assertEqual(app.first_field.get(), "Demo")
        app.go_next()
        self.pick("Website")
        self.assertEqual((app.page, app.draft), ("platform", None), "a suggestion is not an answer")


if __name__ == "__main__":
    unittest.main()
