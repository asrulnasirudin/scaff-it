"""Improving an existing system, and redesigning or rebuilding one."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import adoption, update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
CURRENT, CHANGE, REDESIGN = (f"docs/developer/{n}.md" for n in ("current-system", "change-plan", "redesign-plan"))


def choices(*features, state="new", category="app", folder="Demo"):
    picks = {"category": [category], "platform": ["windows"], "state": [state], "distribution": ["none"],
             "ai": ["codex"], "feature": list(features), "stack": []}
    return Choices(name="Demo", folder=folder, picks=picks, git=False)


class ExistingGoals(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()
        self.project = self.tmp / "Mine"
        self.project.mkdir()
        (self.project / "app.py").write_text("print('old')\n", encoding="utf-8")
        (self.project / ".gitignore").write_text("*.log\n", encoding="utf-8")

    def wizard(self, mode="existing", features=None):
        w = Wizard(mode, CATALOG)
        w.name, w.parent, w.project = "Demo", str(self.tmp), str(self.project)
        for kind, ids in (("category", ["app"]), ("platform", ["windows"]), ("stack", []), ("ai", ["codex"])):
            w.answer(kind, ids)
        if features is not None:
            w.answer("feature", features)
        return w

    def test_improving_is_offered_and_recommended_only_for_existing_projects(self):
        self.assertIn("improve_existing", self.wizard().defaults("feature"))
        new = [o.id for o in self.wizard("new").options("feature")]
        self.assertNotIn("improve_existing", new)
        self.assertIn("redesign", new)
        self.assertNotIn("redesign", self.wizard("new").defaults("feature"))
        with self.assertRaises(ResolveError):
            resolve(choices("improve_existing"), CATALOG, self.tmp)
        self.assertNotIn("Improve what already exists", resolve(choices(), CATALOG, self.tmp).files["START-HERE.md"])

    def test_improving_adds_documents_and_leaves_the_project_alone(self):
        w = self.wizard(features=["improve_existing"])
        plan = w.plan()
        self.assertTrue(plan.ok, plan.problems)
        w.create(plan)
        self.assertEqual((self.project / "app.py").read_text(encoding="utf-8"), "print('old')\n")
        self.assertEqual((self.project / ".gitignore").read_text(encoding="utf-8"), "*.log\n")
        agents = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        for rule in ("record the result as the baseline", "Never test on the live system", "one small change at a time"):
            self.assertIn(rule.lower(), agents.lower())
        check = (self.project / ".agent" / "check.py").read_text(encoding="utf-8")
        for doc in (CURRENT, CHANGE):
            self.assertIn(f"'{doc}'", check)
            self.assertNotIn("TO CONFIRM", (self.project / doc).read_text(encoding="utf-8").split("\n## ")[0])
        self.assertFalse((self.project / REDESIGN).exists())
        self.assertEqual(update.plan(self.project).changes, 0)

    def test_redesign_covers_rights_and_protects_the_original(self):
        for category in ("app", "website", "game", "tool", "creative"):
            res = resolve(choices("redesign", category=category), CATALOG, self.tmp)
            self.assertIn("## Rights", res.files[REDESIGN], category)
        self.assertIn("local/original-system", res.descriptor["layout"]["protected_paths"])
        for rule in ("Keep, Change or Drop", "If the rights are unclear, stop", "Never get around a login"):
            self.assertIn(rule, res.files["AGENTS.md"])
        self.assertNotIn("TO CONFIRM", res.files[REDESIGN].split("\n## ")[0])
        self.assertIn("/local/*", res.files[".gitignore"])

    def test_the_guard_keeps_the_original_unchanged_but_readable(self):
        res = resolve(choices("redesign", "agent_guardrails"), CATALOG, self.tmp)
        apply(res)

        def code(tool, **given):
            event = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given, "cwd": str(res.root)}
            return subprocess.run([sys.executable, str(res.root / ".agent" / "guard.py"), "hook"], cwd=res.root,
                                  input=json.dumps(event), capture_output=True, text=True, encoding="utf-8").returncode
        self.assertEqual(code("Write", file_path="local/original-system/app.py", content="x"), 2)
        self.assertEqual(code("Read", file_path="local/original-system/app.py"), 0)

    def test_both_can_be_chosen_together(self):
        res = resolve(choices("improve_existing", "redesign", state="existing", folder="Mine"),
                      adoption.existing_catalog(CATALOG), self.tmp)
        self.assertTrue({CURRENT, CHANGE, REDESIGN} <= set(res.files))
        self.assertEqual(res.files[".agent/check.py"].count(f"'{CURRENT}'"), 1)

    def test_an_earlier_project_can_add_the_redesign_extra(self):
        res = resolve(choices(), CATALOG, self.tmp)
        apply(res)
        result = update.plan(res.root, features="redesign")
        self.assertTrue({CURRENT, REDESIGN} <= set(result.add))

    def test_the_interview_looks_before_it_asks(self):
        skill = resolve(choices("redesign"), CATALOG, self.tmp).files[".agents/skills/spec-interview/SKILL.md"]
        self.assertIn("look there before asking", skill)
        for doc in (CURRENT, REDESIGN):
            self.assertIn(f"`{doc}`", skill)


if __name__ == "__main__":
    unittest.main()
