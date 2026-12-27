"""Handoffs: the session record, the missed-handoff check and the guidance around them."""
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
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, resolve  # noqa: E402
from scaffolder.tooling import window  # noqa: E402

CATALOG = load_catalog()


def choices(ai=("codex", "claude_code")):
    return Choices(name="Demo", folder="Demo", git=False, picks={
        "category": ["tool"], "platform": ["windows"], "stack": ["python"], "state": ["new"], "ai": list(ai),
        "distribution": ["none"], "feature": []})


class Record(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        res = resolve(choices(), CATALOG, Path(t.name).resolve())
        apply(res)
        self.root = res.root

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c",
                        "core.hooksPath=", *args], cwd=self.root, check=True, capture_output=True)

    def run_it(self, command, name, code=0):
        r = subprocess.run([sys.executable, ".agent/session.py", command, name], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def edit(self, rel="src/app.py", text="print('hi')\n"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def checkpoint(self, text="done"):
        self.edit(".agent/CHECKPOINT.md", f"# Checkpoint\n{text}\n")

    def test_clean_handoff_survives_a_commit(self):
        self.git("init")
        self.assertIn("No earlier session", self.run_it("check", "Codex"))
        self.run_it("start", "Codex")
        self.edit()
        self.checkpoint()
        self.assertIn("handed off", self.run_it("handoff", "Codex"))
        self.git("add", "-A")
        self.git("commit", "-m", "work")
        self.assertIn("handoff is complete", self.run_it("check", "Claude Code"))
        tracked = subprocess.run(["git", "ls-files"], cwd=self.root, capture_output=True, text=True).stdout
        self.assertNotIn("session.json", tracked)
        self.assertIn(".agent/session.py", tracked)

    def test_missed_handoff_names_the_changed_files_and_changes_nothing(self):
        self.git("init")
        self.run_it("start", "Codex")
        self.edit()
        before = (self.root / ".agent/session.json").read_bytes()
        out = self.run_it("check", "Claude Code", 1)
        for expected in ("MISSED HANDOFF: Codex", "src/app.py", "ask the owner"):
            self.assertIn(expected, out)
        self.assertIn("an earlier session of codex", self.run_it("check", "codex", 1))
        self.assertEqual((self.root / ".agent/session.json").read_bytes(), before)

    def test_saved_work_needs_no_handoff_until_files_change(self):
        self.git("init")
        self.run_it("start", "Codex")
        self.edit()
        self.checkpoint()
        self.run_it("save", "Codex")
        self.assertIn("last task was saved", self.run_it("check", "Claude Code"))
        (self.root / "src/app.py").unlink()
        self.assertIn("files changed after Codex last saved", self.run_it("check", "Claude Code", 1))

    def test_changes_after_a_handoff_are_reported(self):
        self.git("init")
        self.run_it("handoff", "Codex")
        self.edit("README.md", "changed\n")
        self.assertIn("CHANGED SINCE THE HANDOFF", self.run_it("check", "Claude Code", 1))

    def test_an_outdated_checkpoint_cannot_be_handed_off(self):
        self.git("init")
        self.run_it("start", "Codex")
        self.edit()
        for command in ("save", "handoff"):
            self.assertIn("was not updated", self.run_it(command, "Codex", 1))
        self.checkpoint()
        self.run_it("handoff", "Codex")

    def test_without_git_it_says_what_it_cannot_see(self):
        self.run_it("start", "Codex")
        self.assertIn("Git is not available", self.run_it("check", "Claude Code", 1))
        self.checkpoint()
        self.run_it("handoff", "Codex")
        self.assertIn("Git is not available", self.run_it("check", "Claude Code"))

    def test_damaged_record_and_wrong_use(self):
        for text in ("{", "[]", '{"state": "working"}'):
            (self.root / ".agent/session.json").write_text(text, encoding="utf-8")
            self.assertIn("cannot be read", self.run_it("check", "Codex", 1))
        self.run_it("finish", "Codex", 2)
        self.run_it("start", " ", 2)
        self.run_it("start", "Codex")
        self.assertEqual(json.loads((self.root / ".agent/session.json").read_text(encoding="utf-8"))["assistant"], "Codex")


class Guidance(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name).resolve()

    def test_rules_and_workflows_agree(self):
        files = resolve(choices(), CATALOG, self.tmp).files
        for rule in ("after every finished, checked task", "only when the owner is about to switch", "session.py check"):
            self.assertIn(rule, files["AGENTS.md"])
        for folder in (".agents/skills", ".claude/skills"):
            for name, command in (("start-session", "check"), ("start-session", "start"), ("checkpoint", "save"), ("handoff", "handoff")):
                self.assertIn(f"session.py {command} ", files[f"{folder}/{name}/SKILL.md"])
        for prompt in (guide.HANDOFF_PROMPT, guide.RESUME_PROMPT):
            self.assertIn(prompt, files["START-HERE.md"])
        self.assertIn("- Handoff: not needed yet", files[".agent/CHECKPOINT.md"])
        plain = resolve(choices(ai=()), CATALOG, self.tmp).files
        self.assertNotIn(".agent/session.py", plain)
        self.assertNotIn("session.py", plain["AGENTS.md"])

    def test_older_projects_gain_the_check_on_update(self):
        res = resolve(choices(), CATALOG, self.tmp)
        apply(res)
        self.assertEqual(update.plan(res.root).changes, 0)
        # An older project never had these files, so its record does not list them.
        record = res.root / ".project.json"
        data = json.loads(record.read_text(encoding="utf-8"))
        NEW = (".agent/session.py", ".agent/.gitignore")
        data["scaffold"]["managed_files"] = [f for f in data["scaffold"]["managed_files"] if f["path"] not in NEW]
        record.write_text(json.dumps(data, indent=2), encoding="utf-8")
        for rel in NEW:
            (res.root / rel).unlink()
        self.assertLessEqual(set(NEW), set(update.plan(res.root).add))

    def test_last_screen_explains_switching_only_with_an_ai_tool(self):
        from scaffolder.tooling.wizard import Outcome
        for ai, shown in (("codex",), True), ((), False):
            try:
                root = tk.Tk()
            except tk.TclError as exc:
                self.skipTest(f"no display: {exc}")
            root.withdraw()
            self.addCleanup(root.destroy)
            res = resolve(choices(ai), CATALOG, self.tmp / str(shown))
            res.root.parent.mkdir()
            apply(res)
            app = window.SetupWindow(root, CATALOG)
            app.mode, app.outcome = "new", Outcome(res.root, ["Created"], [])
            app.show("done")
            titles = [c["title"] for c in app.cards]
            self.assertEqual("Switching assistants later?" in titles, shown)
            if shown:
                app.expand(titles.index("Switching assistants later?"))
                app.copy_prompt(guide.HANDOFF_PROMPT)
                self.assertEqual(root.clipboard_get(), guide.HANDOFF_PROMPT)


if __name__ == "__main__":
    unittest.main()
