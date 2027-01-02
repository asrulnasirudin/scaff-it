"""Enforced AI safety rules: guard script, tool adapters, auto_when layers and the commit hook."""
import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder.apply import apply  # noqa: E402
from scaffolder.intake import Intake  # noqa: E402
from scaffolder.layers import LayerError, _load_one, load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402

CATALOG = load_catalog()
NEW = ROOT / "new_project.py"
GUARD_TEMPLATE = ROOT / "templates" / "v2" / "agent-guard.py"


def choices(ai, features=("agent_guardrails",)):
    picks = {"category": ["tool"], "platform": ["windows"], "state": ["new"], "distribution": ["none"],
             "ai": list(ai), "feature": list(features)}
    c = Choices(name="Demo", folder="Demo", picks=picks, versions={})
    c.git = False
    return c


def load_guard(project):
    spec = importlib.util.spec_from_file_location(f"guard_{id(project)}", project / ".agent" / "guard.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()


class AdapterSelection(Tmp):
    def test_adapters_follow_selected_tools(self):
        res = resolve(choices(["claude_code", "codex"]), CATALOG, self.tmp)
        refs = {layer.ref for layer in res.layers}
        self.assertTrue({"ai:claude_code_guard", "ai:codex_guard"} <= refs)
        self.assertNotIn("ai:antigravity_guard", refs)
        self.assertTrue({"ai:claude_code_guard", "ai:codex_guard"} <= res.implied)
        for path in (".agent/guard.py", ".githooks/pre-commit", ".claude/settings.json",
                     ".codex/hooks.json", ".codex/rules/default.rules"):
            self.assertIn(path, res.files)
        self.assertEqual(res.descriptor["development"]["ai"], ["claude_code", "codex"])

    def test_no_feature_means_no_guard_files(self):
        res = resolve(choices(["claude_code", "codex"], features=()), CATALOG, self.tmp)
        self.assertFalse([p for p in res.files if p.startswith((".codex/", ".githooks/"))])
        self.assertNotIn(".claude/settings.json", res.files)
        self.assertNotIn(".agent/guard.py", res.files)

    def test_feature_requires_an_ai_tool(self):
        with self.assertRaises(ResolveError) as caught:
            resolve(choices([]), CATALOG, self.tmp)
        self.assertIn("Enforced AI safety rules", str(caught.exception))

    def test_feature_is_offered_only_with_an_ai_tool(self):
        feature = CATALOG["feature:agent_guardrails"]
        intake = Intake.__new__(Intake)
        intake.cat = CATALOG
        intake.picks = {"ai": []}
        self.assertFalse(intake._plausible(feature))
        intake.picks = {"ai": ["codex"]}
        self.assertTrue(intake._plausible(feature))

    def test_antigravity_is_advisory_and_says_so(self):
        res = resolve(choices(["antigravity"]), CATALOG, self.tmp)
        self.assertIn("ai:antigravity_guard", {layer.ref for layer in res.layers})
        self.assertIn("cannot enforce", res.files["AGENTS.md"])
        self.assertTrue(any("Antigravity" in w for w in res.warnings))

    def test_hook_settings_are_valid_and_call_the_guard(self):
        res = resolve(choices(["claude_code", "codex"]), CATALOG, self.tmp)
        claude = json.loads(res.files[".claude/settings.json"])
        codex = json.loads(res.files[".codex/hooks.json"])
        for settings in (claude, codex):
            command = settings["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
            self.assertIn(".agent/guard.py", command)
            self.assertNotIn("git ", command)
        self.assertIn("Bash(git push:*)", claude["permissions"]["ask"])
        self.assertIn('pattern = ["git", "push"], decision = "prompt"', res.files[".codex/rules/default.rules"])

    def test_descriptor_records_secret_exceptions(self):
        res = resolve(choices(["codex"]), CATALOG, self.tmp)
        security = res.descriptor["security"]
        self.assertIn(".env.example", security["secret_exceptions"])
        self.assertNotIn("!.env.example", security["secret_patterns"])

    def test_auto_when_must_be_a_list_of_refs(self):
        bad = self.tmp / "ai"
        bad.mkdir()
        (bad / "x.toml").write_text('id = "x"\nkind = "ai"\nlabel = "X"\nversion = "1"\nprofile_format = 1\n'
                                    'auto_when = "feature:agent_guardrails"\n', encoding="utf-8")
        with self.assertRaises(LayerError):
            _load_one(bad / "x.toml", "ai")


def shells():
    """Shells Codex may run hooks with: PowerShell on Windows, sh elsewhere (Git Bash stands in for it)."""
    if os.name != "nt":
        return [[shutil.which("sh"), "-c"]]
    git = shutil.which("git")
    bash = [folder / "bin" / "bash.exe" for folder in Path(git).resolve().parents] if git else []
    return [["powershell.exe", "-NoProfile", "-Command"]] + [[str(b), "-c"] for b in bash if b.is_file()][:1]


class CodexCommands(Tmp):
    """Codex gives hooks no project path, so the commands must find it, also without Git."""

    def setUp(self):
        super().setUp()
        picked = choices(["codex"], ("agent_guardrails", "lint_after_edit"))
        picked.picks["stack"] = ["python"]
        res = resolve(picked, CATALOG, self.tmp)
        apply(res)
        self.project = res.root
        hooks = json.loads(res.files[".codex/hooks.json"])["hooks"]
        self.guard, self.lint = (hooks[name][0]["hooks"][0]["command"] for name in ("PreToolUse", "PostToolUse"))

    def send(self, shell, command, path, cwd):
        event = {"tool_name": "apply_patch", "cwd": str(cwd),
                 "tool_input": {"command": f"*** Begin Patch\n*** Add File: {path}\n+x\n*** End Patch"}}
        env = {**os.environ, "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]}
        return subprocess.run([*shell, command], input=json.dumps(event), cwd=cwd, env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")

    def check(self, cwd):
        for shell in shells():
            with self.subTest(shell=shell[0]):
                r = self.send(shell, self.guard, "notes.txt", cwd)
                self.assertEqual((r.returncode, r.stderr), (0, ""))
                r = self.send(shell, self.guard, ".env", cwd)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("Blocked by the project guard", r.stderr)
                r = self.send(shell, self.lint, "notes.txt", cwd)
                self.assertEqual((r.returncode, r.stderr), (0, ""))

    def test_without_git_and_with_misleading_module_names(self):
        (self.project / "runpy.py").write_text("raise SystemExit('project file used')\n", encoding="utf-8")
        self.check(self.project)

    def test_from_a_subfolder_inside_another_repository(self):
        (self.tmp / ".git").mkdir()
        self.check(self.project / "src")

    def test_missing_scripts(self):
        for name in ("guard.py", "lint_hook.py"):
            (self.project / ".agent" / name).unlink()
        shell = shells()[0]
        r = self.send(shell, self.guard, "notes.txt", self.project)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("is missing", r.stderr)
        self.assertEqual(self.send(shell, self.lint, "notes.txt", self.project).returncode, 0)


class GuardDecisions(Tmp):
    def setUp(self):
        super().setUp()
        res = resolve(choices(["claude_code", "codex"]), CATALOG, self.tmp)
        apply(res)
        self.project = res.root
        self.guard = load_guard(self.project)
        self.policy = self.guard.load_policy(self.project)

    def decide(self, tool, **tool_input):
        return self.guard.decide({"tool_name": tool, "tool_input": tool_input}, self.policy, self.project)

    def test_secret_files_are_denied_for_every_tool_shape(self):
        self.assertTrue(self.decide("Read", file_path=str(self.project / ".env")))
        self.assertTrue(self.decide("read_file", file_path="config/.env.production"))
        self.assertTrue(self.decide("Write", file_path="certs/site.pem", content="x"))
        self.assertTrue(self.decide("Bash", command="cat .env | head"))
        self.assertTrue(self.decide("Bash", command=["bash", "-lc", "type .env"]))
        self.assertTrue(self.decide("apply_patch", command="*** Begin Patch\n*** Add File: deploy.key\n+x\n*** End Patch"))

    def test_ordinary_work_is_allowed(self):
        self.assertIsNone(self.decide("Read", file_path=".env.example"))
        self.assertIsNone(self.decide("Read", file_path="src/app.py"))
        self.assertIsNone(self.decide("Edit", file_path="src/app.py", old_string="a", new_string="b"))
        self.assertIsNone(self.decide("Bash", command="python -m unittest -v"))
        self.assertIsNone(self.decide("apply_patch", command="*** Begin Patch\n*** Update File: src/a.py\n*** End Patch"))

    def test_guard_rails_cannot_be_edited_by_agents_but_can_be_read(self):
        self.assertTrue(self.decide("Edit", file_path=".agent/guard.py", old_string="a", new_string="b"))
        self.assertTrue(self.decide("Write", file_path=".claude/settings.json", content="{}"))
        self.assertTrue(self.decide("apply_patch", command="*** Begin Patch\n*** Delete File: .githooks/pre-commit\n*** End Patch"))
        self.assertIsNone(self.decide("Read", file_path=".agent/guard.py"))

    def test_protected_paths_from_descriptor_are_enforced(self):
        descriptor = json.loads((self.project / ".project.json").read_text(encoding="utf-8"))
        descriptor["layout"]["protected_paths"] = ["vendor/"]
        (self.project / ".project.json").write_text(json.dumps(descriptor), encoding="utf-8")
        policy = self.guard.load_policy(self.project)
        event = {"tool_name": "Write", "tool_input": {"file_path": "vendor/lib.py", "content": "x"}}
        self.assertIn("protected path", self.guard.decide(event, policy, self.project))
        event = {"tool_name": "Read", "tool_input": {"file_path": "vendor/lib.py"}}
        self.assertIsNone(self.guard.decide(event, policy, self.project))

    def test_hook_protocol_exit_codes(self):
        guard = self.project / ".agent" / "guard.py"
        run = lambda data: subprocess.run([sys.executable, str(guard), "hook"], input=data,
                                          capture_output=True, text=True, encoding="utf-8")
        denied = run(json.dumps({"tool_name": "Read", "tool_input": {"file_path": ".env"}}))
        self.assertEqual(denied.returncode, 2)
        self.assertIn("secret pattern", denied.stderr)
        self.assertNotIn("=", denied.stdout)
        self.assertEqual(run(json.dumps({"tool_name": "Read", "tool_input": {"file_path": "README.md"}})).returncode, 0)
        self.assertEqual(run("not json").returncode, 0)

    def test_guard_is_standard_library_and_network_free(self):
        allowed = {"fnmatch", "json", "re", "shlex", "sys", "pathlib"}
        tree = ast.parse(GUARD_TEMPLATE.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module]
            else:
                continue
            for name in names:
                self.assertIn(name.split(".")[0], allowed)


@unittest.skipUnless(shutil.which("git"), "Git is not installed")
class CommitHook(Tmp):
    def test_new_repository_uses_tracked_hooks(self):
        r = subprocess.run([sys.executable, str(NEW), "Hooked", "--out", str(self.tmp), "--category", "tool",
                            "--platform", "windows", "--stack", "none", "--ai", "codex", "--distribution", "none",
                            "--features", "agent_guardrails", "--git", "--yes", "--no-install-tools"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        project = self.tmp / "Hooked"
        hooks_path = subprocess.run(["git", "config", "--local", "core.hooksPath"], cwd=project,
                                    capture_output=True, text=True).stdout.strip()
        self.assertEqual(hooks_path, ".githooks")
        hook = (project / ".githooks" / "pre-commit").read_bytes()
        self.assertTrue(hook.startswith(b"#!/bin/sh\n"))
        self.assertNotIn(b"\r\n", hook)
        self.assertIn("eol=lf", (project / ".githooks" / ".gitattributes").read_text(encoding="utf-8"))

    def test_without_the_feature_git_hooks_are_untouched(self):
        r = subprocess.run([sys.executable, str(NEW), "Plain", "--out", str(self.tmp), "--category", "tool",
                            "--platform", "windows", "--stack", "none", "--ai", "codex", "--distribution", "none",
                            "--features", "none", "--git", "--yes", "--no-install-tools"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        hooks_path = subprocess.run(["git", "config", "--local", "core.hooksPath"], cwd=self.tmp / "Plain",
                                    capture_output=True, text=True).stdout.strip()
        self.assertEqual(hooks_path, "")


if __name__ == "__main__":
    unittest.main()
