"""Code checks after every AI edit: layer selection, hook settings and the lint hook script."""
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
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.intake import Intake  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402

CATALOG = load_catalog()
TEMPLATE = ROOT / "templates" / "v2" / "agent-lint-hook.py"
FEATURE = "lint_after_edit"


def choices(ai=("claude_code", "codex"), features=(FEATURE,), stack=("python",)):
    c = Choices(name="Demo", folder="Demo", versions={}, picks={
        "category": ["tool"], "platform": ["windows"], "state": ["new"], "distribution": ["none"],
        "ai": list(ai), "feature": list(features), "stack": list(stack)})
    c.git = False
    return c


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()


class Selection(Tmp):
    def test_hooks_follow_selected_tools(self):
        res = resolve(choices(["claude_code"]), CATALOG, self.tmp)
        self.assertIn(".agent/lint_hook.py", res.files)
        self.assertIn(".claude/settings.json", res.files)
        self.assertNotIn(".codex/hooks.json", res.files)
        res = resolve(choices(["cursor"]), CATALOG, self.tmp)
        self.assertNotIn(".claude/settings.json", res.files)
        self.assertIn(".agent/lint_hook.py check PATH", res.files["AGENTS.md"])

    def test_hook_settings_run_the_script_after_edits(self):
        res = resolve(choices(), CATALOG, self.tmp)
        for path, matcher in ((".claude/settings.json", "Edit|MultiEdit|Write"), (".codex/hooks.json", "^apply_patch$")):
            hooks = json.loads(res.files[path])["hooks"]
            self.assertEqual(list(hooks), ["PostToolUse"])
            self.assertEqual(hooks["PostToolUse"][0]["matcher"], matcher)
            self.assertIn('.agent/lint_hook.py" hook', hooks["PostToolUse"][0]["hooks"][0]["command"])

    def test_works_together_with_the_safety_rules(self):
        res = resolve(choices(features=(FEATURE, "agent_guardrails")), CATALOG, self.tmp)
        for path in (".claude/settings.json", ".codex/hooks.json"):
            self.assertEqual(set(json.loads(res.files[path])["hooks"]), {"PreToolUse", "PostToolUse"})

    def test_it_is_opt_in_and_needs_an_ai_tool_and_a_supported_technology(self):
        self.assertFalse(CATALOG[f"feature:{FEATURE}"].data.get("recommended"))
        self.assertNotIn(".agent/lint_hook.py", resolve(choices(features=()), CATALOG, self.tmp).files)
        for bad in (choices(ai=()), choices(stack=())):
            with self.assertRaises(ResolveError):
                resolve(bad, CATALOG, self.tmp)
        intake = Intake.__new__(Intake)
        intake.cat = CATALOG
        for stack, offered in ((["python"], True), (["node_typescript"], True), (["godot"], False)):
            intake.picks = {"ai": ["codex"], "stack": stack}
            self.assertEqual(intake._plausible(CATALOG[f"feature:{FEATURE}"]), offered)

    def test_update_adds_it_to_an_existing_project_and_keeps_the_guard(self):
        res = resolve(choices(features=("agent_guardrails",)), CATALOG, self.tmp)
        apply(res)
        result = update.plan(res.root, features=f"agent_guardrails,{FEATURE}")
        self.assertIn(".agent/lint_hook.py", result.add)
        self.assertIn(".claude/settings.json", result.refresh)
        update.apply(result)
        hooks = json.loads((res.root / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(hooks), {"PreToolUse", "PostToolUse"})

    def test_agents_cannot_edit_the_script_when_guarded(self):
        res = resolve(choices(features=(FEATURE, "agent_guardrails")), CATALOG, self.tmp)
        apply(res)
        event = {"tool_name": "Write", "tool_input": {"file_path": ".agent/lint_hook.py", "content": "x"}}
        r = subprocess.run([sys.executable, str(res.root / ".agent" / "guard.py"), "hook"], input=json.dumps(event),
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 2)
        self.assertIn("guard rails", r.stderr)


class ScriptCase(Tmp):
    """Runs the real script in a small project; only the linters themselves are replaced."""

    def setUp(self):
        super().setUp()
        self.project = self.tmp / "My Projekt é"
        (self.project / ".agent").mkdir(parents=True)
        (self.project / "src").mkdir()
        self.script = self.project / ".agent" / "lint_hook.py"
        shutil.copyfile(TEMPLATE, self.script)
        (self.project / ".project.json").write_text(json.dumps({"security": {
            "secret_patterns": [".env", "secrets.*", "!ok.py", ".aws/"], "private_paths": ["research/private/"]}}), encoding="utf-8")
        spec = importlib.util.spec_from_file_location(f"lint_hook_{id(self)}", self.script)
        self.hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.hook)

    def write(self, rel, text="x = 1\n"):
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def send(self, event, raw=None):
        data = raw if raw is not None else json.dumps(event, ensure_ascii=False).encode("utf-8")
        r = subprocess.run([sys.executable, str(self.script), "hook"], input=data, capture_output=True)
        return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")

    def files(self, *paths, base=None):
        found = self.hook.lintable(paths, self.hook.load_policy(self.project), base, self.project)
        return [p.relative_to(self.project).as_posix() for p in found]


class Script(ScriptCase):
    def test_paths_are_read_from_both_tool_shapes(self):
        self.assertEqual(self.hook.edited_paths({"tool_name": "Edit", "tool_input": {"file_path": "a.py"}}), ["a.py"])
        patch = ("*** Begin Patch\n*** Add File: a.py\n+x\n*** Update File: b.ts\n*** Move to: c d.ts\n"
                 "*** Delete File: gone.py\n*** End Patch")
        self.assertEqual(self.hook.edited_paths({"tool_name": "apply_patch", "tool_input": {"command": patch}}),
                         ["a.py", "b.ts", "c d.ts"])
        for odd in ({}, {"tool_input": None}, {"tool_input": "x"}, {"tool_input": {"file_path": 3}}):
            self.assertEqual(self.hook.edited_paths(odd), [])

    def test_secret_private_outside_and_other_files_are_skipped(self):
        for rel in ("src/app.py", "secrets.py", ".aws/x.py", "Research/Private/p.py", "notes.md"):
            self.write(rel)
        outside = self.tmp / "outside.py"
        outside.write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(self.files("src/app.py", "src/../src/app.py", "secrets.py", ".aws/x.py", "Research/Private/p.py",
                                    "notes.md", "missing.py", str(outside), "../outside.py"), ["src/app.py"])
        self.assertEqual(self.files("app.py", base=self.project / "src"), ["src/app.py"])

    def test_a_program_inside_the_project_is_not_run(self):
        planted = self.write("ruff.exe")
        with mock.patch.object(self.hook.shutil, "which", return_value=str(planted)):
            self.assertIsNone(self.hook.on_computer("ruff", self.project))

    def test_missing_slow_and_broken_linters_do_not_block(self):
        app = self.write("src/app.py")
        with mock.patch.object(self.hook, "ruff_command", return_value=None):
            problems, notes, missing = self.hook.lint([app], self.project)
        self.assertEqual((problems, notes, len(missing)), ([], [], 1))
        slow = [sys.executable, "-c", "import time; time.sleep(30)"]
        with mock.patch.object(self.hook, "TIMEOUT", 0.5):
            self.assertIn("longer than", self.hook.run(slow, [], self.project)[1])
        broken = [sys.executable, "-c", "import sys; sys.exit('bad settings')"]
        self.assertIn("bad settings", self.hook.run(broken, [], self.project)[1])
        crash = [sys.executable, "-c", "import sys; print('x', file=sys.stderr); sys.exit(2)"]
        self.assertIsNone(self.hook.run(crash, [], self.project)[0])
        self.assertIn("could not start", self.hook.run([str(self.project / "none")], [], self.project)[1])

    def test_unreadable_input_is_allowed(self):
        for raw in (b"", b"not json", b"[1]", b"\xff\xfe"):
            self.assertEqual(self.send(None, raw)[0], 0)

    def test_long_reports_are_shortened(self):
        short = self.hook.shorten("\n".join(f"line {i}" for i in range(500)))
        self.assertLessEqual(len(short.splitlines()), self.hook.MAX_LINES + 1)
        self.assertIn("more problems not shown", short)
        self.assertEqual(self.hook.shorten("one"), "one")

    def test_eslint_is_used_only_from_the_project(self):
        self.assertIsNone(self.hook.eslint_command(self.project))
        self.write("node_modules/eslint/bin/eslint.js", "")
        self.assertIsNone(self.hook.eslint_command(self.project), "no ESLint settings")
        self.write("eslint.config.mjs", "")
        with mock.patch.object(self.hook, "on_computer", return_value="node"):
            command = self.hook.eslint_command(self.project)
        self.assertEqual(Path(command[1]), self.project / "node_modules" / "eslint" / "bin" / "eslint.js")
        self.assertNotIn("--fix", command)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_eslint_problems_reach_the_agent(self):
        # A stand-in for ESLint: reports its file arguments the way ESLint does, with exit code 1.
        self.write("node_modules/eslint/bin/eslint.js",
                   "console.log(process.argv.slice(process.argv.indexOf('--') + 1).join('|') + ' no-undef'); process.exit(1);")
        self.write("eslint.config.mjs", "")
        odd = self.write("src/a & b [id].ts")
        code, _, err = self.send({"tool_name": "Write", "tool_input": {"file_path": str(odd)}})
        self.assertEqual(code, 2, err)
        self.assertIn(f"{odd} no-undef", err)

    def test_script_is_standard_library_and_network_free(self):
        allowed = {"fnmatch", "json", "os", "re", "shutil", "subprocess", "sys", "sysconfig", "pathlib"}
        for node in ast.walk(ast.parse(TEMPLATE.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module] if isinstance(node, ast.ImportFrom) else [])
            for name in names:
                self.assertIn(name.split(".")[0], allowed)


class RealRuff(ScriptCase):
    def setUp(self):
        super().setUp()
        if not self.hook.ruff_command(self.project):
            self.skipTest("Ruff is not installed")

    def test_problems_are_reported_and_nothing_is_fixed(self):
        self.write("ruff.toml", "fix = true\n")
        bad = self.write("src/größe.py", "import os\n")
        code, out, err = self.send({"tool_name": "Write", "cwd": str(self.project), "tool_input": {"file_path": str(bad)}})
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("The edit was saved."))
        self.assertIn("F401", err)
        self.assertEqual(bad.read_text(encoding="utf-8"), "import os\n")
        self.assertFalse((self.project / ".ruff_cache").exists())
        patch = "*** Begin Patch\n*** Update File: größe.py\n@@\n+import os\n*** End Patch"
        code, _, err = self.send({"tool_name": "apply_patch", "cwd": str(self.project / "src"), "tool_input": {"command": patch}})
        self.assertEqual(code, 2)
        self.assertIn("F401", err)

    def test_clean_excluded_and_misconfigured(self):
        good = self.write("src/good.py")
        event = {"tool_name": "Edit", "tool_input": {"file_path": str(good)}}
        self.assertEqual(self.send(event), (0, "", ""))
        self.write("ruff.toml", 'extend-exclude = ["local"]\n')
        ignored = self.write("local/x.py", "import os\n")
        self.assertEqual(self.send({"tool_name": "Edit", "tool_input": {"file_path": str(ignored)}})[0], 0)
        self.write("ruff.toml", "nonsense = 1\n")
        code, out, _ = self.send(event)
        self.assertEqual(code, 0)
        self.assertIn("not checked", json.loads(out)["systemMessage"])

    def test_check_command(self):
        self.write("src/bad.py", "import os\n")
        self.write("src/good.py")
        for rel, code, word in (("src/bad.py", 2, "F401"), ("src/good.py", 0, "OK"), ("secrets.py", 0, "SKIP")):
            r = subprocess.run([sys.executable, str(self.script), "check", rel], cwd=self.project,
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, code, r.stderr)
            self.assertIn(word, r.stdout)


def hook_shell():
    """The shell Claude Code uses: sh, or Git Bash on Windows (never WSL's bash.exe)."""
    if os.name != "nt":
        return shutil.which("sh")
    git = shutil.which("git")
    places = [folder / "bin" / "bash.exe" for folder in Path(git).resolve().parents] if git else []
    return next((str(place) for place in places if place.is_file()), None)


@unittest.skipUnless(hook_shell(), "No shell to run the hook command")
class ClaudeCommand(Tmp):
    def test_generated_command_reports_problems(self):
        res = resolve(choices(["claude_code"]), CATALOG, self.tmp)
        apply(res)
        planted = res.root / "src" / "bad.py"
        planted.write_text("import os\n", encoding="utf-8")
        probe = subprocess.run([sys.executable, str(res.root / ".agent" / "lint_hook.py"), "check", str(planted)],
                               capture_output=True, text=True, encoding="utf-8")
        if "SKIP" in probe.stdout:
            self.skipTest("Ruff is not installed")
        command = json.loads(res.files[".claude/settings.json"])["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
        # Put this Python first, so the shell finds the same one (and its Ruff).
        env = {**os.environ, "CLAUDE_PROJECT_DIR": res.root.as_posix(),
               "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]}
        event = {"tool_name": "Write", "tool_input": {"file_path": str(planted)}}
        r = subprocess.run([hook_shell(), "-c", command], input=json.dumps(event).encode(), env=env, capture_output=True)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(b"F401", r.stderr)


if __name__ == "__main__":
    unittest.main()
