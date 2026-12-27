"""The versioning question, the rules it adds, and the tool that keeps the version correct everywhere."""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import adoption, update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, ResolveError, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
TODAY = date.today()
OK, BROKEN = f'"{sys.executable}" -c "pass"', f'"{sys.executable}" -c "raise SystemExit(3)"'


def choices(system="semantic", name="", ai=("codex",), category="app", state="new"):
    return Choices(name="Demo", folder="Demo", git=False, names={"versioning:own": name} if name else {}, picks={
        "category": [category], "platform": ["windows"], "state": [state], "distribution": ["none"], "ai": list(ai),
        "feature": [], "versioning": [system] if system else []})


class Tmp(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()

    def make(self, *args, **kw):
        res = resolve(choices(*args, **kw), CATALOG, self.tmp)
        apply(res)
        self.root = res.root
        return res

    def tool(self, *args, code=0):
        r = subprocess.run([sys.executable, ".agent/version.py", *args], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout

    def text(self, path):
        return (self.root / path).read_bytes().decode("utf-8")

    def note(self, entry="- Something new"):
        path = self.root / "CHANGELOG.md"
        path.write_bytes(self.text("CHANGELOG.md").replace("## [Unreleased]", f"## [Unreleased]\n\n### Added\n\n{entry}", 1).encode())

    def shows(self, version):
        self.assertEqual(self.text("VERSION").strip(), version)
        self.assertIn(f"\nVersion: {version}\n", self.text("README.md").replace("\r\n", "\n"))


class Tool(Tmp):
    def test_a_successful_build_updates_every_place(self):
        self.make()
        self.shows("0.0.0")
        self.note()
        out = self.tool("build", "minor", OK)
        self.assertIn("0.0.0 -> 0.1.0", out)
        self.shows("0.1.0")
        log = self.text("CHANGELOG.md")
        self.assertIn(f"## [Unreleased]\n\n## [0.1.0] - {TODAY.isoformat()}\n\n### Added\n\n- Something new\n", log)
        self.note("- A fix")
        self.tool("build", "patch", OK)
        self.shows("0.1.1")
        log = self.text("CHANGELOG.md")
        self.assertLess(log.index("[0.1.1]"), log.index("[0.1.0]"))
        self.tool()

    def test_a_failed_build_keeps_the_old_version(self):
        self.make()
        self.note()
        before = {p: self.text(p) for p in ("VERSION", "README.md", "CHANGELOG.md")}
        out = self.tool("build", "minor", BROKEN, code=1)
        self.assertIn("exit code 3", out)
        self.assertEqual(before, {p: self.text(p) for p in before})
        self.assertFalse((self.root / ".agent/version-pending.json").exists())

    def test_the_build_sees_the_new_version(self):
        self.make()
        self.note()
        self.tool("build", "minor", f'"{sys.executable}" -c "open(\'made.txt\', \'w\').write(open(\'VERSION\').read())"')
        self.assertEqual(self.text("made.txt").strip(), "0.1.0")

    def test_a_rebuild_without_changes_is_refused(self):
        self.make()
        self.assertIn("Nothing is listed under Unreleased", self.tool("build", "patch", OK, code=1))
        self.shows("0.0.0")

    def test_builds_made_by_hand(self):
        self.make("simple")
        self.note()
        self.tool("bump")
        self.shows("1")
        self.assertIn("not finished", self.tool(code=1))
        self.assertIn("not finished", self.tool("bump", code=1))
        self.tool("cancel")
        self.shows("0")
        self.tool("bump")
        self.tool("record")
        self.assertIn("## [1] - ", self.text("CHANGELOG.md"))
        self.tool("record", code=1)

    def test_other_files_are_tracked_and_disagreement_is_found(self):
        self.make("semantic_build")
        app = self.root / "app.gradle"
        app.write_bytes(b'versionCode = 0\r\nversionName = "0.0.0"\r\n')
        self.tool("track", "app.gradle", "versionCode = {build}")
        self.tool("track", "app.gradle", 'versionName = "{number}"')
        self.tool("track", "app.gradle", "missing {version}", code=1)
        self.tool("track", "../outside.txt", "{version}", code=1)
        self.note()
        self.tool("build", "minor", OK)
        self.assertEqual(app.read_bytes(), b'versionCode = 1\r\nversionName = "0.1.0"\r\n')
        self.note()
        self.tool("build", "build", OK)
        self.shows("0.1.0+2")
        app.write_bytes(app.read_bytes().replace(b"0.1.0", b"9.9.9"))
        self.assertIn("FAIL  app.gradle", self.tool(code=1))
        self.note()
        self.assertIn("Correct them first", self.tool("build", "patch", OK, code=1))
        self.shows("0.1.0+2")

    def test_calendar_and_own_systems(self):
        self.make("calendar", category="website")
        for count in (1, 2):
            self.note()
            self.tool("build", OK)
            self.shows(f"{TODAY.year}.{TODAY.month}.{count}")
        self.tool("set", "2020.5.7")
        self.note()
        self.tool("build", OK, code=1)                        # that number is already used
        self.root.rename(self.tmp / "First")
        self.make("own", "Rev A, Rev B, Rev C")
        self.shows("none")
        self.assertIn("Rev A, Rev B, Rev C", self.text("docs/developer/versioning.md"))
        self.note()
        self.tool("build", OK, code=1)
        self.tool("build", "Rev A", OK)
        self.shows("Rev A")
        self.note()
        self.tool("build", "Rev A", OK, code=1)

    def test_wrong_use_explains_itself(self):
        self.make()
        self.note()
        self.assertIn("patch, minor, major", self.tool("build", "huge", OK, code=1))
        self.assertIn("Example: 1.4.2", self.tool("set", "v2", code=1))
        self.tool("nonsense", code=2)


class Setup(Tmp):
    def test_each_system_is_explained_to_agents_and_checked(self):
        for system in ("semantic", "semantic_build", "calendar", "simple"):
            files = resolve(choices(system), CATALOG, self.tmp).files
            for path in ("AGENTS.md", "docs/developer/versioning.md", "CHANGELOG.md", "README.md"):
                self.assertNotIn("@@", files[path], f"{system} {path}")
            self.assertIn("Every successful build gets a new version", files["AGENTS.md"])
            self.assertIn("python .agent/version.py build", files["AGENTS.md"])
            self.assertIn("python .agent/version.py", files[".agent/verify.py"])
            self.assertEqual(json.loads(files[".project.json"])["versioning"], {"system": system})

    def test_without_version_numbers_or_an_ai_tool(self):
        files = resolve(choices("none"), CATALOG, self.tmp).files
        self.assertFalse({"VERSION", ".agent/version.py", "docs/developer/versioning.md"} & set(files))
        self.assertIn("does not use version numbers", files["AGENTS.md"])
        self.assertNotIn("semver", files["CHANGELOG.md"])
        files = resolve(choices(ai=()), CATALOG, self.tmp).files
        self.assertIn("VERSION", files)
        self.assertNotIn(".agent/version.py", files)
        self.assertNotIn("version.py", files["AGENTS.md"])

    def test_only_one_system_and_an_own_system_needs_words(self):
        c = choices()
        c.picks["versioning"] = ["semantic", "simple"]
        for bad in (c, choices("own")):
            with self.assertRaises(ResolveError):
                resolve(bad, CATALOG, self.tmp)

    def test_each_kind_of_project_gets_a_fitting_suggestion(self):
        for category, platform, expected in (("app", "windows", "semantic"), ("app", "android", "semantic_build"),
                                             ("website", "web", "calendar"), ("video", "windows", "simple"),
                                             ("generic", "windows", "semantic")):
            w = Wizard("new", CATALOG)
            w.set_pick("category", [category])
            w.set_pick("platform", [platform])
            self.assertEqual((w.defaults("versioning"), w.picks["versioning"]), ([expected], [expected]))
        w.answer("versioning", ["own"])
        self.assertIn("version_system", w.questions())
        w.answer("category", ["app"])
        self.assertEqual(w.picks["versioning"], ["own"], "an answer given by a person is kept")

    def test_projects_that_already_have_a_version_are_not_given_a_new_one(self):
        catalog = adoption.existing_catalog(CATALOG)
        files = resolve(choices(state="existing"), catalog, self.tmp).files
        self.assertNotIn("VERSION", files)
        self.assertEqual(files[".agent/version-files.json"].strip(), "[]")
        # An older Scaff It project: nothing changes until its owner chooses a system.
        res = self.make(None)
        self.assertNotIn("versioning", res.descriptor)
        self.assertIn("Semantic Versioning", res.files["AGENTS.md"])
        self.assertEqual(update.plan(self.root).changes, 0)
        update.apply(update.plan(self.root, versioning="own=Rev A, Rev B"))
        self.assertEqual(json.loads(self.text(".project.json"))["versioning"], {"system": "own", "name": "Rev A, Rev B"})
        self.assertFalse((self.root / "VERSION").exists())
        self.assertNotIn("Version:", self.text("README.md"))
        self.assertIn("No version is recorded yet", self.tool())
        self.note()
        self.assertIn("Ask the owner", self.tool("build", "Rev C", OK, code=1))
        self.tool("set", "Rev B")
        self.tool("build", "Rev C", OK)
        self.assertEqual(self.text("VERSION").strip(), "Rev C")
        result = update.plan(self.root)
        self.assertEqual((result.add, "VERSION" in result.edited), ({}, False))

    def test_updating_keeps_the_version_agents_reached(self):
        self.make()
        self.note()
        self.tool("build", "minor", OK)
        update.apply(update.plan(self.root))
        self.shows("0.1.0")

    def test_command_line_takes_a_system_with_commas_and_defaults_without_an_answer(self):
        base = [sys.executable, str(ROOT / "new_project.py"), "Demo", "--category", "app", "--platform", "windows", "--stack",
                "none", "--ai", "codex", "--distribution", "none", "--features", "none", "--no-git", "--description", "x",
                "--yes"]
        for n, (extra, expected) in enumerate((([], {"system": "semantic"}),
                                               (["--versioning", "own=Rev A, Rev B"], {"system": "own", "name": "Rev A, Rev B"}))):
            parent = self.tmp / str(n)
            parent.mkdir()
            r = subprocess.run([*base, "--out", str(parent), *extra], capture_output=True, text=True, input="")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(json.loads((parent / "Demo/.project.json").read_text(encoding="utf-8"))["versioning"], expected)


if __name__ == "__main__":
    unittest.main()
