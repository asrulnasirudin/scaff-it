"""Broad kinds of project, and the graphics, UI/UX design, video, music, 3D, CAD and simulation types."""
import io
import json
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock
import sys

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import guide, update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.intake import Intake  # noqa: E402
from scaffolder.layers import layers_of, load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
TYPES = layers_of(CATALOG, "category")
MUST_FILL = {"graphics": ("docs/developer/design-brief.md",),
             "ui_design": ("docs/developer/user-flows.md", "docs/developer/design-system.md"),
             "video": ("docs/developer/video-brief.md",),
             "music": ("docs/developer/music-brief.md",),
             "model_3d": ("docs/developer/model-spec.md",), "cad": ("docs/developer/design-requirements.md",),
             "simulation": ("docs/developer/simulation-plan.md",)}


def choices(category, stack=()):
    return Choices(name="Demo", folder="Demo", git=False, picks={
        "category": [category], "platform": ["windows"], "state": ["new"], "distribution": ["none"], "ai": ["codex"],
        "feature": [], "stack": list(stack), "target": []})


class Grouping(unittest.TestCase):
    def test_every_type_is_offered_and_not_sure_comes_last(self):
        groups = guide.grouped(TYPES)
        self.assertEqual({t.id for g in groups for t in g.types}, {t.id for t in TYPES})
        self.assertEqual([g.id for g in groups], list(guide.GROUPS), "every group is used, and no type is misplaced")
        self.assertEqual({t.id for t in TYPES if len(guide.groups_of(t)) > 1}, {"social_media", "creative", "teaching"})
        for ident in ("visuals", "stories"):
            types = next(g for g in groups if g.id == ident).types
            self.assertEqual(types[-1].id, "creative", "the catch-all closes its group")
        self.assertLessEqual(len(groups), 7, "the first list fits without scrolling")

    def test_a_group_with_one_type_needs_no_second_question(self):
        w = Wizard("new", CATALOG)
        self.assertIn("category", w.questions())
        w.set_group("web")
        self.assertNotIn("category", w.questions())
        self.assertEqual((w.picks["category"], w.next_unanswered()), (["website"], "project"))
        w.name, w.parent = "Demo", tempfile.gettempdir()
        self.assertEqual(w.next_unanswered(), "platform")
        w.set_group("visuals")
        self.assertEqual(w.next_unanswered(), "category", "changing the group asks for the type")
        w.answer("category", ["graphics"])
        self.assertEqual((w.group, w.next_unanswered()), ("visuals", "platform"))

    def test_a_type_in_two_groups_keeps_the_one_it_was_chosen_from(self):
        w = Wizard("new", CATALOG)
        w.set_group("stories")
        w.answer("category", ["social_media"])
        self.assertEqual(w.group, "stories")

    def test_the_text_menu_shows_types_under_their_group_once(self):
        out = io.StringIO()
        intake = Intake(Namespace(**{k: None for k in ("category", "platform", "target", "stack", "state", "ai",
                                                       "distribution")}), CATALOG, out)
        with mock.patch("builtins.input", return_value="ui_design"):
            intake.ask("category")
        text = out.getvalue()
        places = [text.index(s) for s in ("CREATIVE VISUALS AND AUDIO", "[ui_design]", "CREATIVE WRITING", "[novel]",
                                          "APPLICATIONS\n", "[game]", "[website]", "[writing]", "[cad]", "[generic]")]
        self.assertEqual(places, sorted(places))
        self.assertEqual((intake.picks["category"], text.count("[social_media]")), (["ui_design"], 1))


class DesignTypes(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def test_core_documents_must_be_filled_in(self):
        for category, documents in MUST_FILL.items():
            files = resolve(choices(category), CATALOG, self.tmp).files
            self.assertEqual("docs/developer/asset-licences.md" in files, category not in ("cad", "simulation", "music"))
            for path in documents:
                self.assertIn(f"'{path}'", files[".agent/check.py"])
                self.assertIn("TO CONFIRM", files[path])
                self.assertNotIn("TO CONFIRM", files[path].split("\n## ")[0])

    def test_rules_cover_rights_honest_research_and_accessibility(self):
        graphics = resolve(choices("graphics"), CATALOG, self.tmp).files["AGENTS.md"]
        for rule in ("Finding it online is not permission", "named living artist", "never overwrite an approved one"):
            self.assertIn(rule, graphics)
        screens = resolve(choices("ui_design"), CATALOG, self.tmp).files["AGENTS.md"]
        for rule in ("Never invent user research", "WCAG 2.2 level AA", "trick people", "wait for approval"):
            self.assertIn(rule, screens)

    def guarded(self, category, blocked, allowed):
        """Create a project with the guard, and check what it lets AI file tools do."""
        c = choices(category)
        c.picks["feature"] = ["agent_guardrails"]
        res = resolve(c, CATALOG, self.tmp)
        apply(res)
        for tool, path, reason in (*blocked, *((*a, None) for a in allowed)):
            event = json.dumps({"tool_name": tool, "tool_input": {"file_path": path}, "cwd": str(res.root)})
            r = subprocess.run([sys.executable, ".agent/guard.py", "hook"], cwd=res.root, input=event, text=True,
                               capture_output=True)
            self.assertEqual(r.returncode, 2 if reason else 0, f"{tool} {path}: {r.stdout}{r.stderr}")
            self.assertIn(reason or "", r.stdout + r.stderr)
        return res

    def test_music_has_a_place_for_everything_and_protects_recordings(self):
        res = self.guarded("music", [("Edit", "local/raw/take1.wav", "protected path"),
                                     ("Read", "local/agreements/singer.pdf", "private data")],
                           [("Edit", "lyrics/night-drive.md"), ("Read", "local/raw/take1.wav")])
        for folder in ("lyrics", "notation", "references", "artwork", "local/sessions", "local/raw", "local/samples",
                       "local/stems", "local/mixes", "local/masters", "local/agreements"):
            self.assertTrue((res.root / folder).is_dir(), folder)
        self.assertIn("local/", res.files[".gitignore"])
        self.assertIn("Approved version", res.files["docs/developer/track-list.md"])
        self.assertIn("## Samples, loops, covers", res.files["docs/developer/credits-rights.md"])
        for rule in ("Never copy an existing melody", "Never invent credits", "Git does not save it", "If you cannot listen"):
            self.assertIn(rule, res.files["AGENTS.md"])

    def test_video_has_a_place_for_everything_and_keeps_footage_out_of_git(self):
        res = self.guarded("video", [("Edit", "local/raw/a-roll/s01.mov", "protected path"),
                                     ("Read", "local/releases/form.pdf", "private data")],
                           [("Edit", "script/v1.md"), ("Read", "local/raw/a-roll/s01.mov")])
        for folder in ("script", "storyboard", "references", "graphics", "subtitles", "project", "local/raw/a-roll",
                       "local/raw/b-roll", "local/raw/audio", "local/audio/voice-over", "local/audio/music",
                       "local/audio/sfx", "local/proxies", "local/exports", "local/releases"):
            self.assertTrue((res.root / folder).is_dir(), folder)
        self.assertIn("local/", res.files[".gitignore"])
        self.assertIn("| Scene | Shot | Kind |", res.files["docs/developer/shot-list.md"])
        for rule in ("Never clone a voice", "Git does not save it", "Never change, rename, move or delete anything in `local/raw/`"):
            self.assertIn(rule, res.files["AGENTS.md"])

    def test_engineering_rules_stop_guessing_and_leave_approval_to_people(self):
        cad = resolve(choices("cad"), CATALOG, self.tmp).files
        for rule in ("Never invent a dimension", "Never say a design is safe", "Never approve a release", "STL files do not"):
            self.assertIn(rule, cad["AGENTS.md"])
        self.assertIn("Only a person fills in the approval", cad["docs/developer/release-record.md"])
        simulation = resolve(choices("simulation"), CATALOG, self.tmp).files
        for rule in ("never describe a run that did not happen", "known answer", "random seed", "qualified person decides"):
            self.assertIn(rule, simulation["AGENTS.md"])
        self.assertIn("## Comparison with known results", simulation["docs/developer/validation.md"])
        self.assertIn("never estimated", resolve(choices("model_3d"), CATALOG, self.tmp).files["AGENTS.md"])

    def test_simulations_can_be_programmed_or_made_in_a_program(self):
        for stack in ("python", "no_code"):
            files = resolve(choices("simulation", [stack]), CATALOG, self.tmp).files
            self.assertIn("docs/developer/simulation-plan.md", files)
        w = Wizard("new", CATALOG)
        for category, expected in (("model_3d", ["no_code"]), ("cad", ["no_code"]), ("simulation", [])):
            w.set_pick("category", [category])
            w.set_pick("platform", ["windows"])
            self.assertEqual(w.defaults("stack"), expected)
            self.assertLessEqual({"no_code", "python", "other_technology"}, {o.id for o in w.options("stack")})
            self.assertFalse({"electron", "tauri", "static_html"} & {o.id for o in w.options("stack")})

    def test_building_options_fit_each_type(self):
        w = Wizard("new", CATALOG)
        w.set_pick("platform", ["web"])
        for category, expected in (("graphics", ["no_code"]), ("ui_design", [])):
            w.set_pick("category", [category])
            w.set_pick("platform", ["web"])
            found = [o.id for o in w.options("stack")]
            self.assertEqual(w.defaults("stack"), expected)
            self.assertIn("no_code", found)
            self.assertEqual("static_html" in found, category == "ui_design")
        self.assertIn("user_testing", w.defaults("feature"))
        with self.assertRaises(ResolveError):
            resolve(choices("ui_design", ["no_code", "static_html"]), CATALOG, self.tmp)

    def test_created_projects_update_cleanly(self):
        for category in MUST_FILL:
            c = choices(category)
            c.folder = category
            res = resolve(c, CATALOG, self.tmp)
            apply(res)
            self.assertEqual(update.plan(res.root).changes, 0)


class GroupWindow(unittest.TestCase):
    def setUp(self):
        import tkinter
        try:
            self.tk = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"no display: {exc}")
        self.tk.withdraw()
        self.addCleanup(lambda: self.tk.winfo_exists() and self.tk.destroy())
        from scaffolder.tooling.window import SetupWindow
        self.app = SetupWindow(self.tk, CATALOG)

    def pick(self, label):
        self.app.choose([o.label for o in self.app.shown].index(label))
        self.app.go_next()

    def test_group_then_type_and_changing_both_from_the_review(self):
        app = self.app
        with tempfile.TemporaryDirectory() as folder:
            self.pick("Full setup")
            app.first_field.variable.set("Demo")
            app._typed("parent", folder)
            app.go_next()
            self.pick("Website")
            self.assertEqual(app.page, "platform", "Website has one type, so no second question")
            app.go_back()
            self.assertEqual((app.page, app.draft), ("group", ["web"]))
            self.pick("Creative visuals and audio")
            self.assertEqual((app.page, app.draft), ("category", None))
            self.assertEqual([o.label for o in app.shown][-1], "Other creative work")
            self.pick("Graphics or illustration")
            for label in ("Windows", "No programming needed", "Codex", "Simple numbers (1, 2, 3)", "No extras"):
                self.pick(label)
            app.go_next()
            self.assertEqual(app.page, "review")
            titles = [c["title"] for c in app.cards]
            self.assertEqual(titles.count("What you are making"), 1)
            app.change("group")
            app.go_next()
            self.assertEqual((app.page, app.draft), ("category", ["graphics"]))
            app.go_back()
            self.assertEqual(app.page, "group", "a wrong group can be put right")
            self.pick("Website")
            self.assertNotEqual(app.page, "category")
            self.assertEqual(app.wizard.picks["category"], ["website"])


if __name__ == "__main__":
    unittest.main()
