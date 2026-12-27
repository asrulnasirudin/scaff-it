"""Web app projects, the security baseline, the security audit workflow and the hardening extra."""
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
CODE = ("app", "web_app", "website", "extension", "game", "tool", "generic")
BASELINE = "Treat everything from outside the program"
WEB = "check on the server, for every request"


def choices(category="web_app", features=(), stack=(), ai=("codex",), platform="web"):
    picks = {"category": [category], "platform": [platform], "state": ["new"], "distribution": ["none"], "ai": list(ai),
             "feature": list(features), "stack": list(stack), "target": ["blender"] if category == "extension" else []}
    return Choices(name="Demo", folder="Demo", picks=picks, git=False)


class WebAndSecurity(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def files(self, *args, **kw):
        return resolve(choices(*args, **kw), CATALOG, self.tmp).files

    def wizard(self, category, platform="web"):
        w = Wizard("new", CATALOG)
        w.set_pick("category", [category])
        w.set_pick("platform", [platform])
        return w

    def test_web_app_asks_about_data_accounts_and_hosting(self):
        files = self.files()
        design = files["docs/developer/web-app.md"]
        for heading in ("## Accounts and permissions", "## Data", "## Running it"):
            self.assertIn(heading, design)
        self.assertNotIn("TO CONFIRM", design.split("\n## ")[0])
        self.assertIn("'docs/developer/web-app.md'", files[".agent/check.py"])
        self.assertIn("Never use real customer data", files["AGENTS.md"])
        w = self.wizard("web_app")
        self.assertEqual(w.defaults("platform"), ["web"])
        self.assertIn("other_technology", [o.id for o in w.options("stack")])

    def test_baseline_reaches_every_software_project_and_no_other(self):
        for category in CODE:
            self.assertIn(BASELINE, self.files(category)["AGENTS.md"], category)
        for category in ("creative", "teaching", "writing", "graphics", "cad"):
            self.assertNotIn(BASELINE, self.files(category)["AGENTS.md"], category)
        for category in CODE:
            check = self.assertIn if category in ("web_app", "website") else self.assertNotIn
            check(WEB, self.files(category)["AGENTS.md"], category)

    def test_automatic_rules_are_not_shown_as_choices(self):
        res = resolve(choices(), CATALOG, self.tmp)
        self.assertNotIn("security_baseline", res.descriptor["features"])
        self.assertNotIn("Security baseline", res.files["START-HERE.md"])
        self.assertNotIn("security_baseline", [o.id for o in self.wizard("web_app").options("feature")])

    def test_hardening_is_recommended_where_other_people_use_the_result(self):
        for category in ("app", "web_app", "website"):
            self.assertIn("security_hardening", self.wizard(category).defaults("feature"), category)
        w = self.wizard("tool", "windows")
        self.assertNotIn("security_hardening", w.defaults("feature"))
        self.assertIn("security_hardening", [o.id for o in w.options("feature")])
        self.assertNotIn("security_hardening", [o.id for o in self.wizard("writing").options("feature")])
        with self.assertRaises(ResolveError):
            resolve(choices("writing", ["security_hardening"]), CATALOG, self.tmp)

    def test_hardening_adds_a_plan_checklist_and_policy(self):
        files = self.files(features=["security_hardening"])
        plan = files["docs/developer/security.md"]
        for number in range(1, 11):
            self.assertIn(f"| A{number:02d} ", plan)
        for path in ("docs/developer/security.md", "SECURITY.md"):
            self.assertIn(f"'{path}'", files[".agent/check.py"])
            self.assertNotIn("TO CONFIRM", files[path].split("\n## ")[0])
        self.assertIn("## If something goes wrong", files["docs/developer/launch-checklist.md"])
        for path in ("docs/developer/security.md", "AGENTS.md"):
            self.assertIn("hack-proof", files[path])

    def test_update_alerts_follow_the_technology(self):
        for stack, names in (("python", ["pip"]), ("node_typescript", ["npm"]), (None, [])):
            text = self.files(features=["security_hardening"], stack=[stack] if stack else [])[".github/dependabot.yml"]
            found = [line.split('"')[1] for line in text.splitlines() if "package-ecosystem:" in line]
            self.assertEqual(found, [*names, "github-actions"])
            self.assertNotIn("@@", text)
        text = self.files("app", ["security_hardening"], ["tauri"], platform="windows")[".github/dependabot.yml"]
        self.assertIn('- package-ecosystem: "cargo"\n    directory: "/src-tauri"\n    schedule:\n', text)

    def test_audit_workflow_reports_without_changing_code(self):
        skill = self.files()[".agents/skills/security-audit/SKILL.md"]
        for rule in ("Do not change code", "Never test a live system", "never its value", ".agent/reviews/",
                     "different AI tool"):
            self.assertIn(rule, skill)

    def test_projects_without_an_ai_tool_can_be_hardened(self):
        files = self.files(features=["security_hardening"], ai=())
        self.assertIn("docs/developer/security.md", files)
        self.assertNotIn(".agent/reviews/", files["AGENTS.md"])

    def test_an_earlier_project_gets_the_rules_through_update(self):
        res = resolve(choices(), CATALOG, self.tmp)
        apply(res)
        self.assertEqual(update.plan(res.root).changes, 0)
        self.assertIn("docs/developer/security.md", update.plan(res.root, features="security_hardening").add)


if __name__ == "__main__":
    unittest.main()
