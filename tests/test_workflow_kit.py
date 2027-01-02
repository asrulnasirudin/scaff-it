"""Workflow kit: verify command, shared workflows, more AI tools, CI and AI-feature extras, --update."""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import guide, update  # noqa: E402
from scaffolder.apply import ApplyError, apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402

CATALOG = load_catalog()
NEW = ROOT / "new_project.py"
SKILLS = ("start-session", "build-task", "checkpoint", "handoff", "spec-interview", "security-audit")


def choices(ai=("codex",), features=(), stack=()):
    picks = {"category": ["tool"], "platform": ["windows"], "state": ["new"], "distribution": ["none"],
             "ai": list(ai), "feature": list(features), "stack": list(stack)}
    c = Choices(name="Demo", folder="Demo", picks=picks, versions={})
    c.git = False
    return c


def cli(*args):
    return subprocess.run([sys.executable, str(NEW), *args], capture_output=True, text=True, encoding="utf-8")


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def create(self, **kw):
        res = resolve(choices(**kw), CATALOG, self.tmp)
        apply(res)
        return res.root


class BuildTask(Tmp):
    def test_every_ai_tool_gets_the_same_workflow(self):
        res = resolve(choices(ai=["claude_code", "codex", "antigravity", "github_copilot", "cursor", "windsurf"]), CATALOG, self.tmp)
        shared = res.files[".agents/skills/build-task/SKILL.md"]
        for path in (".claude/skills/build-task/SKILL.md", ".github/prompts/build-task.prompt.md",
                     ".cursor/commands/build-task.md", ".windsurf/workflows/build-task.md"):
            self.assertEqual(res.files[path], shared)
        self.assertIn("build-task workflow", res.files["AGENTS.md"])

    def test_it_limits_repairs_and_keeps_approval_rules(self):
        skill = resolve(choices(), CATALOG, self.tmp).files[".agents/skills/build-task/SKILL.md"]
        for rule in ("does not widen it", "After three failed attempts", "Never make a check pass by weakening",
                     "Keep files you did not create", "what was **not** checked", "checkpoint workflow"):
            self.assertIn(rule, skill)

    def test_projects_without_an_ai_tool_do_not_mention_it(self):
        res = resolve(choices(ai=()), CATALOG, self.tmp)
        self.assertFalse([path for path, text in res.files.items() if "build-task" in path + text])

    def test_update_adds_it_to_an_earlier_project(self):
        project = self.create()
        rel = ".agents/skills/build-task/SKILL.md"
        (project / rel).unlink()
        d = json.loads((project / ".project.json").read_text(encoding="utf-8"))
        d["scaffold"]["managed_files"] = [m for m in d["scaffold"]["managed_files"] if m["path"] != rel]
        (project / ".project.json").write_text(json.dumps(d), encoding="utf-8")
        result = update.plan(project)
        self.assertIn(rel, result.add)
        update.apply(result)
        self.assertTrue((project / rel).is_file())


class VerifyCommand(Tmp):
    def load(self, project):
        spec = importlib.util.spec_from_file_location(f"verify_{id(project)}", project / ".agent" / "verify.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_stack_check_commands_are_rendered(self):
        res = resolve(choices(stack=["python"]), CATALOG, self.tmp)
        self.assertIn("COMMANDS = ['python -m ruff check .', 'python -m unittest discover -s tests']",
                      res.files[".agent/verify.py"])
        self.assertIn("python .agent/verify.py", res.files["AGENTS.md"])
        res = resolve(choices(stack=[]), CATALOG, self.tmp)
        self.assertIn("COMMANDS = []", res.files[".agent/verify.py"])

    def test_results_distinguish_pass_fail_and_missing_tools(self):
        verify = self.load(self.create())
        self.assertEqual(verify.run("python -c pass")[0], "PASS")
        self.assertEqual(verify.run("python -c exit(3)")[0], "FAIL")
        self.assertEqual(verify.run("python -m no_such_module_for_scaff_it")[0], "SKIP")
        self.assertEqual(verify.run("no-such-command-for-scaff-it --version")[0], "SKIP")
        # An empty test folder runs nothing; that must not count as a pass.
        self.assertEqual(verify.run("python -m unittest discover -s tests")[0], "SKIP")

    def test_new_project_reports_the_unfinished_spec(self):
        project = self.create()
        r = subprocess.run([sys.executable, str(project / ".agent" / "verify.py")], capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAIL  readiness", r.stdout)
        self.assertIn("PASS  safety", r.stdout)


class Workflows(Tmp):
    def test_shared_workflows_go_to_every_tool_location(self):
        res = resolve(choices(ai=["claude_code", "codex", "github_copilot", "cursor", "windsurf"]), CATALOG, self.tmp)
        for skill in SKILLS:
            shared = res.files[f".agents/skills/{skill}/SKILL.md"]
            self.assertTrue(shared.startswith(f"---\nname: {skill}\ndescription: "))
            for path in (f".claude/skills/{skill}/SKILL.md", f".github/prompts/{skill}.prompt.md",
                         f".cursor/commands/{skill}.md", f".windsurf/workflows/{skill}.md"):
                self.assertEqual(res.files[path], shared, path)
        self.assertIn("AGENTS.md", res.files[".github/copilot-instructions.md"])

    def test_tool_files_follow_the_selected_tools(self):
        res = resolve(choices(ai=["codex"]), CATALOG, self.tmp)
        self.assertIn(".agents/skills/checkpoint/SKILL.md", res.files)
        self.assertFalse([p for p in res.files if p.startswith((".claude/", ".github/", ".cursor/", ".windsurf/"))])
        res = resolve(choices(ai=[]), CATALOG, self.tmp)
        self.assertFalse([p for p in res.files if p.startswith((".agents/", ".agent/"))])

    def test_cursor_guard_hides_secret_patterns(self):
        res = resolve(choices(ai=["cursor"], features=["agent_guardrails"]), CATALOG, self.tmp)
        ignore = res.files[".cursorignore"].splitlines()
        self.assertIn(".env", ignore)
        self.assertIn("!.env.example", ignore)
        self.assertIn("ai:cursor_guard", res.implied)
        res = resolve(choices(ai=["github_copilot", "windsurf"], features=["agent_guardrails"]), CATALOG, self.tmp)
        self.assertIn("content exclusion", " ".join(res.warnings))

    def test_interview_covers_every_document_the_readiness_check_requires(self):
        expected = {"app": "docs/developer/architecture.md", "creative": "docs/developer/style-guide.md",
                    "game": "design/gdd.md", "teaching": "modules/learning-objectives.md",
                    "website": "docs/developer/sitemap.md"}
        for category, document in expected.items():
            with self.subTest(category=category):
                c = choices(features=["ai_features"])
                c.picks["category"] = [category]
                c.picks["platform"] = ["web" if category == "website" else "windows"]
                res = resolve(c, CATALOG, self.tmp)
                for required in ("PROJECT_SPEC.md", document, "docs/developer/ai-features.md",
                                 "docs/developer/ai-threat-model.md"):
                    self.assertIn(f"'{required}'", res.files[".agent/check.py"])
                    for guidance in (".agents/skills/spec-interview/SKILL.md", ".agents/skills/start-session/SKILL.md",
                                     "START-HERE.md", "AGENTS.md"):
                        self.assertIn(f"`{required}`", res.files[guidance], guidance)
                    # An introduction that names the marker would keep the check failing after every answer.
                    introduction = res.files[required].split("\n## ")[0]
                    self.assertNotIn("TO CONFIRM", introduction, required)
                    self.assertNotIn("TODO", introduction, required)

    def test_interview_only_names_documents_the_project_has(self):
        skill = resolve(choices(), CATALOG, self.tmp).files[".agents/skills/spec-interview/SKILL.md"]
        self.assertIn("in this order: `PROJECT_SPEC.md`.", skill)
        self.assertIn("one question at a time", skill)

    def test_command_line_ends_with_the_interview_message(self):
        flags = ("--category", "tool", "--platform", "windows", "--stack", "none", "--ai", "codex",
                 "--distribution", "none", "--features", "none", "--yes")
        r = cli("Demo", *flags, "--no-git", "--out", str(self.tmp))
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn(f"\n{guide.STARTER_PROMPT}\n", r.stdout)
        legacy = self.tmp / "Legacy"
        legacy.mkdir()
        r = cli("--scaffold-existing", str(legacy), *flags)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn(f"\n{guide.STARTER_PROMPT}\n", r.stdout)

    def test_start_here_explains_switching_assistants(self):
        text = resolve(choices(), CATALOG, self.tmp).files["START-HERE.md"]
        for expected in ("## Switching to another assistant", "Run the handoff workflow",
                         "Run the start-session workflow", "in this same project folder", "Forgot to hand off", "Only when you switch"):
            self.assertIn(expected, text)
        self.assertNotIn("@@", text)
        c = choices()
        c.git, c.git_workflow = True, "parallel_agents"
        self.assertIn("the working folder that holds the unfinished task",
                      resolve(c, CATALOG, self.tmp).files["START-HERE.md"])
        # Without an AI tool there are no handoff workflows to point to.
        self.assertNotIn("Switching to another assistant",
                         resolve(choices(ai=[]), CATALOG, self.tmp).files["START-HERE.md"])

    def test_agents_give_build_paths_and_preview_visual_changes(self):
        for ai in (["codex"], []):
            text = resolve(choices(ai=ai), CATALOG, self.tmp).files["AGENTS.md"]
            self.assertIn("latest build or file to open", text)
            self.assertIn("show the owner a preview", text)

    def test_spec_and_plan_ask_for_acceptance_criteria(self):
        res = resolve(choices(), CATALOG, self.tmp)
        self.assertIn("Acceptance criteria for the first usable version", res.files["PROJECT_SPEC.md"])
        self.assertIn("meets the acceptance criteria", res.files[".agent/PLANS.md"])


class Extras(Tmp):
    def test_ci_workflow_runs_verify_and_needs_an_ai_tool(self):
        res = resolve(choices(features=["ci_checks"]), CATALOG, self.tmp)
        workflow = res.files[".github/workflows/checks.yml"]
        self.assertIn("run: python .agent/verify.py", workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertNotIn("@@", workflow)
        with self.assertRaises(ResolveError):
            resolve(choices(ai=[], features=["ci_checks"]), CATALOG, self.tmp)

    def test_ai_features_add_prompts_evals_and_private_settings(self):
        res = resolve(choices(features=["ai_features"]), CATALOG, self.tmp)
        for path in ("prompts/README.md", "evals/README.md", "docs/developer/ai-features.md",
                     "docs/developer/configuration.md"):
            self.assertIn(path, res.files)
        self.assertTrue(res.descriptor["features"]["sensitive_config"])
        self.assertIn("docs/developer/ai-features.md", res.files[".agent/check.py"])
        self.assertIn("monthly cost limit", res.files["PROJECT_SPEC.md"])
        self.assertIn("`.agent/DECISIONS.md`", res.files["AGENTS.md"])


class Update(Tmp):
    def descriptor(self, project):
        return json.loads((project / ".project.json").read_text(encoding="utf-8"))

    def record(self, project, rel, text):
        """Make the project look as if an older template had produced `text` for rel."""
        (project / rel).write_text(text, encoding="utf-8", newline="\n")
        d = self.descriptor(project)
        for item in d["scaffold"]["managed_files"]:
            if item["path"] == rel:
                item["sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        (project / ".project.json").write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8")

    def test_fresh_project_is_up_to_date(self):
        project = self.create()
        result = update.plan(project)
        self.assertEqual((result.changes, result.descriptor, result.edited), (0, "", []))

    def test_unedited_old_files_are_refreshed_and_edits_are_kept(self):
        project = self.create()
        self.record(project, ".agent/check.py", "# old version\n")
        (project / "AGENTS.md").write_text("my own instructions\n", encoding="utf-8")
        (project / ".agent" / "verify.py").unlink()
        d = self.descriptor(project)
        d["scaffold"]["managed_files"] = [m for m in d["scaffold"]["managed_files"]
                                          if m["path"] != ".agent/verify.py"]
        (project / ".project.json").write_text(json.dumps(d), encoding="utf-8")
        result = update.plan(project)
        self.assertIn(".agent/check.py", result.refresh)
        self.assertIn(".agent/verify.py", result.add)
        self.assertEqual(result.edited, ["AGENTS.md"])
        update.apply(result)
        self.assertNotIn("# old version", (project / ".agent" / "check.py").read_text(encoding="utf-8"))
        self.assertEqual((project / "AGENTS.md").read_text(encoding="utf-8"), "my own instructions\n")
        again = update.plan(project)
        self.assertEqual((again.changes, again.descriptor), (0, ""))

    def test_deleted_files_are_not_restored_and_nothing_is_removed(self):
        project = self.create()
        (project / ".agent" / "PLANS.md").unlink()
        result = update.plan(project)
        self.assertEqual(result.deleted, [".agent/PLANS.md"])
        self.assertNotIn(".agent/PLANS.md", result.add)

    def test_crlf_checkouts_count_as_unedited_and_keep_their_line_endings(self):
        project = self.create()
        self.record(project, "README.md", "old readme\n")
        path = project / "README.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        result = update.plan(project)
        self.assertIn("README.md", result.refresh)
        update.apply(result)
        data = path.read_bytes()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertNotIn(b"old readme", data)

    def test_choices_can_be_extended_and_dates_are_kept(self):
        project = self.create()
        created = self.descriptor(project)["scaffold"]["created"]
        result = update.plan(project, ai="codex,claude_code", features="agent_guardrails")
        self.assertIn(".claude/settings.json", result.add)
        self.assertIn(".agent/guard.py", result.add)
        update.apply(result)
        d = self.descriptor(project)
        self.assertEqual(d["development"]["ai"], ["codex", "claude_code"])
        self.assertEqual(d["scaffold"]["created"], created)
        self.assertIn(".claude/settings.json", {m["path"] for m in d["scaffold"]["managed_files"]})

    def test_owner_settings_in_the_descriptor_survive(self):
        project = self.create()
        d = self.descriptor(project)
        d["layout"]["protected_paths"] = ["vendor/"]
        (project / ".project.json").write_text(json.dumps(d), encoding="utf-8")
        update.apply(update.plan(project, features="ci_checks"))
        self.assertEqual(self.descriptor(project)["layout"]["protected_paths"], ["vendor/"])

    def test_changes_after_preview_stop_the_update(self):
        project = self.create()
        self.record(project, ".agent/check.py", "# old version\n")
        result = update.plan(project)
        (project / ".agent" / "check.py").write_text("# edited meanwhile\n", encoding="utf-8")
        with self.assertRaises(ApplyError):
            update.apply(result)
        self.assertEqual((project / ".agent" / "check.py").read_text(encoding="utf-8"), "# edited meanwhile\n")

    def test_folders_without_a_descriptor_are_refused(self):
        with self.assertRaises(update.UpdateError):
            update.plan(self.tmp)

    def test_existing_project_setup_can_be_updated(self):
        project = self.tmp / "Legacy"
        project.mkdir()
        (project / "README.md").write_text("existing readme\n", encoding="utf-8")
        r = cli("--scaffold-existing", str(project), "--category", "tool", "--platform", "windows",
                "--stack", "none", "--ai", "codex", "--distribution", "none", "--features", "none", "--yes")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        result = update.plan(project)
        self.assertEqual(result.changes, 0)
        self.assertIn("README.md", result.edited)

    def test_cli_dry_run_writes_nothing(self):
        project = self.create()
        self.record(project, ".agent/check.py", "# old version\n")
        r = cli("--update", str(project), "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Refresh", r.stdout)
        self.assertEqual((project / ".agent" / "check.py").read_text(encoding="utf-8"), "# old version\n")
        self.assertNotEqual(cli("--update", str(project), "--first-commit").returncode, 0)


if __name__ == "__main__":
    unittest.main()
