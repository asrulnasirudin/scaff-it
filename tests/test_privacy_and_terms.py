"""The question about information on people, and the Terms and licence extra."""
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
from scaffolder.resolve import Choices, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
DOCS = {f"docs/developer/{name}.md" for name in ("data-inventory", "privacy-checklist", "privacy-notice")}


def choices(privacy=None, category="web_app", features=()):
    picks = {"category": [category], "platform": ["web"], "state": ["new"], "distribution": ["none"], "ai": ["codex"],
             "feature": list(features), "versioning": ["semantic"]}
    if privacy:
        picks["privacy"] = [privacy]
    return Choices(name="Demo", folder="Demo", git=False, picks=picks)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def files(self, *args, **kw):
        return resolve(choices(*args, **kw), CATALOG, self.tmp).files


class Privacy(Tmp):
    def test_yes_and_not_sure_add_the_documents_and_rules(self):
        for answer in ("basic", "sensitive", "unsure"):
            files = self.files(answer)
            self.assertLessEqual(DOCS, set(files), answer)
            self.assertIn("Never say the product complies", files["AGENTS.md"])
            self.assertIn("docs/developer/data-inventory.md", files["START-HERE.md"])
            self.assertEqual(json.loads(files[".project.json"])["privacy"], {"personal_data": answer})
            self.assertEqual("handles sensitive details" in files["AGENTS.md"], answer == "sensitive")

    def test_no_adds_only_a_warning(self):
        files = self.files("none")
        self.assertFalse(DOCS & set(files))
        self.assertIn("not meant to handle information about people", files["AGENTS.md"])

    def test_legal_texts_are_marked_as_drafts(self):
        files = self.files("basic", features=["legal_terms"])
        for path in ("docs/developer/privacy-notice.md", "docs/developer/terms-draft.md"):
            self.assertIn("**Draft: not legal advice.**", files[path])
        checklist = files["docs/developer/privacy-checklist.md"]
        self.assertIn("does not prove that", checklist)
        for site in ("www.pdp.gov.my", "www.pdpc.gov.sg", "www.pdpc.or.th", "ico.org.uk"):
            self.assertIn(site, checklist)

    def test_asked_only_where_it_applies_and_not_sure_is_the_default(self):
        for category, asked in (("app", True), ("web_app", True), ("website", True), ("game", True), ("extension", True),
                                ("generic", True), ("tool", False), ("video", False), ("writing", False)):
            w = Wizard("new", CATALOG)
            w.set_pick("category", [category])
            self.assertEqual("privacy" in w.questions(), asked, category)
            self.assertEqual(w.picks["privacy"], ["unsure"] if asked else [], category)
            self.assertFalse(asked and w.is_answered("privacy"), "a person must answer it")

    def test_sensitive_details_recommend_security_hardening_for_games(self):
        w = Wizard("new", CATALOG)
        w.answer("category", ["game"])
        self.assertNotIn("security_hardening", w.defaults("feature"))
        w.answer("privacy", ["sensitive"])
        self.assertIn("security_hardening", w.defaults("feature"))

    def test_older_projects_change_only_when_asked(self):
        res = resolve(choices(), CATALOG, self.tmp)
        apply(res)
        self.assertNotIn("privacy", res.descriptor)
        self.assertEqual(update.plan(res.root).changes, 0)
        update.apply(update.plan(res.root, more={"privacy": "basic"}))
        self.assertTrue(all((res.root / path).is_file() for path in DOCS))
        again = update.plan(res.root)
        self.assertEqual((again.changes, again.descriptor), (0, ""))

    def test_command_line(self):
        for n, (extra, expected) in enumerate((([], "unsure"), (["--privacy", "none"], "none"))):
            parent = self.tmp / str(n)
            parent.mkdir()
            r = subprocess.run([sys.executable, str(ROOT / "new_project.py"), "Demo", "--category", "app", "--platform",
                                "windows", "--stack", "none", "--ai", "codex", "--distribution", "none", "--features",
                                "none", "--no-git", "--description", "x", "--yes", "--out", str(parent), *extra],
                               capture_output=True, text=True, input="")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            d = json.loads((parent / "Demo/.project.json").read_text(encoding="utf-8"))
            self.assertEqual(d["privacy"], {"personal_data": expected})


class Terms(Tmp):
    def test_the_extra_adds_an_outline_and_a_licence_list(self):
        files = self.files("none", features=["legal_terms"])
        self.assertIn("docs/developer/third-party-licences.md", files)
        self.assertIn("Never add code or files that have no clear licence", files["AGENTS.md"])
        self.assertNotIn("LICENSE", files, "the owner chooses the licence")
        self.assertNotIn("docs/developer/terms-draft.md", self.files("none"))


if __name__ == "__main__":
    unittest.main()
