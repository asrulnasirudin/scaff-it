"""Credits and branding, the user guide questions, and the social media type."""
import json
import subprocess
import sys
import tempfile
import tkinter as tk
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402
from scaffolder.tooling import window  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
BRAND = {"name": "Kedai Kopi", "contact": "hello_us@example.com", "colours": "dark green #16803C"}


def choices(category="app", guide=None, when=None, style=None, **more):
    picks = {"category": [category], "platform": ["windows"], "state": ["new"], "distribution": ["none"], "ai": ["codex"],
             "feature": [], "versioning": ["semantic"]}
    picks.update({k: [v] for k, v in (("guide", guide), ("guide_when", when), ("guide_style", style)) if v})
    return Choices(name="Demo", folder="Demo", git=False, picks=picks, **more)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def files(self, *args, **kw):
        return resolve(choices(*args, **kw), CATALOG, self.tmp).files


class Branding(Tmp):
    def test_details_reach_the_documents(self):
        files = self.files(brand=BRAND)
        credit = f"© {date.today().year} Kedai Kopi"
        doc = files["docs/developer/branding.md"]
        for text in (credit, "hello_us@example.com", "dark green #16803C"):
            self.assertIn(text, doc)
        self.assertNotIn("@@", doc)
        self.assertTrue(files["README.md"].endswith(f"\n\n{credit}\n"))
        self.assertIn("docs/developer/branding.md", files["AGENTS.md"])
        self.assertIn("branding/.gitkeep", files)
        self.assertEqual(json.loads(files[".project.json"])["branding"], {**BRAND, "credit": credit})

    def test_nothing_is_added_without_a_name(self):
        files = self.files()
        self.assertNotIn("docs/developer/branding.md", files)
        self.assertTrue(files["README.md"].endswith("`CHANGELOG.md`\n"))
        self.assertNotIn("branding", json.loads(files[".project.json"]))
        with self.assertRaises(ResolveError):
            self.files(brand={"contact": "example.com"})

    def test_typed_text_cannot_add_markup_or_tokens(self):
        files = self.files(brand={"name": "A\n# Heading `x` @@NAME@@", "credit": "Me <b>"})
        self.assertIn("- Made by: A # Heading x @NAME@\n", files["docs/developer/branding.md"])
        self.assertIn("- Credit line: Me b\n", files["docs/developer/branding.md"])


class UserGuide(Tmp):
    def test_each_format_time_and_style_gives_its_own_rule(self):
        seen = set()
        for guide, when, style in (("web", "changes", "friendly"), ("pdf", "every_build", "technical"),
                                   ("both", "on_request", "step_by_step"), ("pdf", "changes", "professional")):
            files = self.files(guide=guide, when=when, style=style)
            agents = files["AGENTS.md"]
            self.assertNotIn("@@", agents)
            self.assertEqual(("guide.pdf" in agents, "guide.html" in agents), (guide != "web", guide != "pdf"))
            self.assertIn("docs/user/guide.md", files)
            self.assertIn("Never describe a feature", agents)
            self.assertEqual(json.loads(files[".project.json"])["user_guide"], {"format": guide, "when": when, "style": style})
            seen.add(agents)
        self.assertEqual(len(seen), 4)

    def test_own_style_language_and_defaults(self):
        c = choices(guide="web", style="own", names={"guide_style:own": "playful, short"}, guide_language="Malay")
        files = resolve(c, CATALOG, self.tmp).files
        self.assertIn("the owner described: playful, short.", files["AGENTS.md"])
        self.assertIn("Language of the user guide: Malay.", files["AGENTS.md"])
        self.assertEqual(json.loads(files[".project.json"])["user_guide"],
                         {"format": "web", "when": "changes", "style": "own", "style_name": "playful, short", "language": "Malay"})
        with self.assertRaises(ResolveError):
            self.files(guide="web", style="own")

    def test_no_guide(self):
        files = self.files(guide="none")
        self.assertNotIn("docs/user/guide.md", files)
        self.assertNotIn("user guide", files["AGENTS.md"].lower())
        with self.assertRaises(ResolveError):
            self.files(guide="none", style="friendly")

    def test_only_offered_for_things_people_operate(self):
        for category, asked in (("app", True), ("website", True), ("game", True), ("video", False), ("writing", False),
                                ("social_media", False)):
            w = Wizard("new", CATALOG)
            w.set_pick("category", [category])
            self.assertEqual("guide" in w.questions(), asked, category)

    def test_the_details_page_follows_the_format(self):
        w = Wizard("new", CATALOG)
        w.answer("category", ["app"])
        self.assertNotIn("guide_details", w.questions())
        w.answer("guide", ["pdf"])
        self.assertIn("guide_details", w.questions())
        self.assertFalse(w.is_answered("guide_details"))
        w.answer("guide_details", ["guide_when:every_build", "guide_style:own"])
        self.assertTrue(w.is_answered("guide_details"))
        questions = w.questions()
        self.assertEqual(questions[questions.index("guide_details") + 1], "guide_words")
        w.answer("guide", ["none"])
        self.assertEqual((w.picks["guide_when"], w.picks["guide_style"]), ([], []))
        self.assertNotIn("guide_words", w.questions())
        w.answer("guide", ["web"])
        self.assertFalse(w.is_answered("guide_details"), "asked again")


class LaterChanges(Tmp):
    def test_update_keeps_and_adds_them(self):
        res = resolve(choices(), CATALOG, self.tmp)
        apply(res)
        self.assertEqual(update.plan(res.root).changes, 0)
        update.apply(update.plan(res.root, more={"guide": "web", "guide_style": "own=short, warm", "guide_language": "English",
                                                 "brand_name": "Kedai Kopi"}))
        d = json.loads((res.root / ".project.json").read_text(encoding="utf-8"))
        self.assertEqual(d["user_guide"], {"format": "web", "when": "changes", "style": "own", "style_name": "short, warm",
                                           "language": "English"})
        self.assertEqual(d["branding"]["name"], "Kedai Kopi")
        self.assertTrue((res.root / "docs/developer/branding.md").is_file())
        again = update.plan(res.root)
        self.assertEqual((again.changes, again.descriptor), (0, ""))
        off = update.plan(res.root, more={"guide": "none"})
        self.assertIn("docs/user/guide.md", off.retired)

    def test_command_line(self):
        r = subprocess.run([sys.executable, str(ROOT / "new_project.py"), "Demo", "--category", "app", "--platform", "windows",
                            "--stack", "none", "--ai", "codex", "--distribution", "none", "--features", "none", "--no-git",
                            "--description", "x", "--yes", "--out", str(self.tmp), "--guide", "both", "--guide-style",
                            "own=calm, clear", "--brand-name", "Kedai Kopi"], capture_output=True, text=True, input="")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        d = json.loads((self.tmp / "Demo/.project.json").read_text(encoding="utf-8"))
        self.assertEqual((d["user_guide"]["style_name"], d["user_guide"]["when"]), ("calm, clear", "changes"))
        self.assertEqual(d["branding"]["name"], "Kedai Kopi")


class SocialMedia(Tmp):
    def test_folders_documents_and_rules(self):
        c = choices("social_media")
        c.picks["stack"] = ["no_code"]
        res = resolve(c, CATALOG, self.tmp)
        for path in ("docs/developer/content-strategy.md", "docs/developer/content-calendar.md", "posts/00-template/post.md",
                     "community/reply-guide.md", "reports/00-template.md", "docs/developer/asset-licences.md"):
            self.assertIn(path, res.files)
        agents = res.files["AGENTS.md"]
        for rule in ("Never post, schedule, reply", "account passwords", "Never invent reviews"):
            self.assertIn(rule, agents)
        self.assertIn("docs/developer/content-strategy.md", res.files["START-HERE.md"])
        self.assertIn("/local/*", res.files[".gitignore"])
        w = Wizard("new", CATALOG)
        w.set_pick("category", ["social_media"])
        self.assertEqual((w.group, w.picks["versioning"], w.defaults("stack")), ("visuals", ["none"], ["no_code"]))


class Window(Tmp):
    def setUp(self):
        super().setUp()
        try:
            self.tk = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"no display: {exc}")
        self.tk.withdraw()
        self.addCleanup(self.tk.destroy)
        self.app = window.SetupWindow(self.tk)

    def pick(self, label):
        self.app.choose([o.label for o in self.app.shown].index(label))

    def test_guide_details_and_branding_pages(self):
        app = self.app
        self.pick("Full setup")
        app.go_next()
        app.first_field.variable.set("Demo")
        app._typed("parent", str(self.tmp))
        app.go_next()
        for label in ("Applications", "Computer or multi-device app", "Windows", "Undecided", "Codex", "Not sure yet", "Semantic Versioning (1.4.2)", "PDF"):
            self.pick(label)
            app.go_next()
        self.assertEqual(app.page, "guide_details")
        self.pick("After every successful build")
        app.go_next()
        self.assertEqual(app.page, "guide_details", "both parts need an answer")
        self.pick("Friendly")
        self.pick("My own style")
        self.assertEqual(app.draft, ["guide_when:every_build", "guide_style:own"])
        app.go_next()
        self.assertEqual(app.page, "guide_words")
        app.go_next()
        self.assertEqual(app.page, "guide_words", "a description is required")
        app.first_field.variable.set("playful")
        app.go_next()
        self.pick("No extras")
        app.go_next()
        self.assertEqual((app.page, app.next_button.cget("text")), ("branding", "Skip for now"))
        app._typed("brand_contact", "example.com")
        app.go_next()
        self.assertEqual(app.page, "branding", "a contact without a name is not enough")
        app.first_field.variable.set("Kedai Kopi")
        self.assertEqual(app.next_button.cget("text"), "Next")
        app.go_next()
        self.assertEqual(app.page, "review")
        self.assertTrue(app.plan.ok, app.plan.problems)
        rows = {c["title"]: c["value"] for c in app.cards}
        self.assertEqual((rows["User guide"], rows["When to update the guide"], rows["Guide style"], rows["Credits and branding"]),
                         ("PDF", "After every successful build", "playful", "Kedai Kopi"))
        app.change("guide")
        self.pick("No user guide")
        app.go_next()
        self.assertEqual(app.page, "review")
        self.assertNotIn("Guide style", [c["title"] for c in app.cards])


if __name__ == "__main__":
    unittest.main()
