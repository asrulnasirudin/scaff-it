"""Writing and research projects: the source list, the citation check and verification by a person."""
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(ROOT))

from scaffolder import guide, update  # noqa: E402
from scaffolder.apply import apply  # noqa: E402
from scaffolder.layers import load_catalog  # noqa: E402
from scaffolder.resolve import Choices, resolve  # noqa: E402
from scaffolder.tooling.wizard import Wizard  # noqa: E402

CATALOG = load_catalog()
SOURCE = '''[[source]]
id = "lee-2024"
title = "Sleep and memory"
authors = "Lee, A."
year = 2024
doi = "10.1234/abcd.5"
quote = ["Participants who slept longer remembered more words on the next day."]
where = "p. 12"
'''


class Terminal(io.StringIO):
    def isatty(self):
        return True


class Writing(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = Path(self._t.name).resolve()
        picks = {"category": ["writing"], "platform": ["windows"], "state": ["new"], "distribution": ["none"],
                 "ai": ["codex"], "feature": ["agent_guardrails"], "stack": ["no_code"]}
        self.res = resolve(Choices(name="Paper", folder="Paper", picks=picks, git=False), CATALOG, self.tmp)
        apply(self.res)
        self.project = self.res.root
        spec = importlib.util.spec_from_file_location(f"check_{id(self)}", self.project / "sources" / "check_sources.py")
        self.tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.tool)

    def write(self, text, name="intro.md", sources=SOURCE):
        (self.project / "manuscript" / name).write_text(text, encoding="utf-8")
        (self.project / "sources" / "sources.toml").write_text(sources, encoding="utf-8")

    def check(self):
        fails, warns, _ = self.tool.check()
        return "\n".join(fails), "\n".join(warns)

    def verify(self, *answers, key="lee-2024"):
        out = Terminal()
        with mock.patch.object(sys, "stdin", Terminal()), contextlib.redirect_stdout(out), \
                mock.patch("builtins.input", side_effect=list(answers)):
            return self.tool.verify(key), out.getvalue()

    def verified(self):
        self.assertEqual(self.verify("yes", "yes", "yes", "yes", "AN")[0], 0)

    # ---- project ---------------------------------------------------------
    def test_project_has_the_rules_and_runs_the_check(self):
        agents = self.res.files["AGENTS.md"]
        for rule in ("Never invent or guess a source", "What you remember is not a source", "[source needed]",
                     "Never verify a source yourself"):
            self.assertIn(rule, agents)
        self.assertIn("python sources/check_sources.py", self.res.files[".agent/verify.py"])
        self.assertIn("'docs/developer/research-plan.md'", self.res.files[".agent/check.py"])
        self.assertNotIn("TO CONFIRM", self.res.files["docs/developer/research-plan.md"].split("\n## ")[0])
        self.assertEqual(update.plan(self.project).changes, 0)
        self.assertIn("writing", [t.id for g in guide.grouped(Wizard("new", CATALOG).options("category"))
                                  if g.id == "academic" for t in g.types])

    def test_guard_protects_verification_raw_data_and_private_data(self):
        def decide(tool, **given):
            event = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given, "cwd": str(self.project)}
            r = subprocess.run([sys.executable, str(self.project / ".agent" / "guard.py"), "hook"], input=json.dumps(event),
                               capture_output=True, text=True, encoding="utf-8", cwd=self.project)
            return r.returncode, r.stderr
        for path in ("sources/verified.json", "sources/check_sources.py", "data/raw/survey.csv"):
            code, reason = decide("Write", file_path=path, content="x")
            self.assertEqual(code, 2, path)
            self.assertIn("protected path", reason)
        self.assertEqual(decide("Read", file_path="local/private-data/people.csv")[0], 2)
        self.assertEqual(decide("Write", file_path="sources/sources.toml", content="x"), (0, ""))
        self.assertEqual(decide("Read", file_path="sources/verified.json"), (0, ""))

    # ---- invented or unverified sources ----------------------------------
    def test_an_invented_citation_fails(self):
        self.write("Sleep helps memory [@garcia-2021].")
        self.assertIn("cites 'garcia-2021', which is not in sources/sources.toml", self.check()[0])

    def test_a_source_must_be_verified_and_verified_again_after_a_change(self):
        self.write("Sleep helps memory [@lee-2024, p. 12].")
        self.assertIn("'lee-2024' has not been verified by a person", self.check()[0])
        self.verified()
        self.assertEqual(self.check(), ("", ""))
        self.write("Sleep helps memory [@lee-2024, p. 12].", sources=SOURCE.replace("p. 12", "p. 13"))
        self.assertIn("changed after it was verified", self.check()[0])

    def test_editing_the_record_by_hand_with_a_wrong_entry_fails(self):
        self.write("Sleep helps memory [@lee-2024].")
        (self.project / "sources" / "verified.json").write_text('{"lee-2024": {"by": "AN"}}', encoding="utf-8")
        self.assertIn("changed after it was verified", self.check()[0])

    def test_verification_needs_a_terminal_and_every_yes(self):
        self.write("Sleep helps memory [@lee-2024].")
        r = subprocess.run([sys.executable, "sources/check_sources.py", "--verify", "lee-2024"], cwd=self.project,
                           input="yes\n" * 5, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("must be done by a person", r.stdout)
        code, out = self.verify("yes", "yes", "no")
        self.assertEqual(code, 1)
        self.assertIn("https://doi.org/10.1234/abcd.5", out)
        self.assertIn("Sleep helps memory", out, "the person sees where the source is used")
        self.assertIn("has not been verified", self.check()[0])

    def test_incomplete_sources_fail(self):
        for old, new, message in (('doi = "10.1234/abcd.5"\n', "", "needs a doi, url or file"),
                                  ("10.1234/abcd.5", "abcd", "doi should look like"),
                                  ('where = "p. 12"', 'where = "TODO"', "has no where"),
                                  ('title = "Sleep and memory"\n', "", "has no title")):
            with self.subTest(message):
                self.write("Sleep helps memory [@lee-2024].", sources=SOURCE.replace(old, new))
                self.assertIn(message, self.check()[0])
                self.assertEqual(self.verify("yes", "yes", "yes", "yes", "AN")[0], 1)

    def test_damaged_or_repeated_entries_fail(self):
        self.write("Text.", sources=SOURCE + SOURCE)
        self.assertIn("listed twice", self.check()[0])
        self.write("Text.", sources="[[source]\n")
        self.assertIn("cannot be read", self.check()[0])

    # ---- claims, quotations and numbers ----------------------------------
    def test_source_needed_markers_fail(self):
        self.write("Most people sleep badly [source needed].")
        self.assertIn("still needs a source", self.check()[0])

    def test_quotations_must_match_the_recorded_words(self):
        self.write("They write that \u201cparticipants who slept longer ... more words on the next day\u201d [@lee-2024].")
        self.verified()
        self.assertEqual(self.check()[0], "")
        self.write("They write that \u201csleep doubles memory in every single adult\u201d [@lee-2024].")
        self.assertIn("quotation differs", self.check()[0])

    def test_numbers_typed_references_and_missing_data_are_reported(self):
        self.write("Memory rose by 45%.\n\nThis is known (Garcia, 2021).\n\nA text with \"five or more words quoted here\".\n\n"
                   "We found 12% [data: data/processed/none.csv].")
        fails, warns = self.check()
        self.assertIn("data file 'data/processed/none.csv' does not exist", fails)
        for expected in ("number without a source", "reference typed by hand", "quotation without a source"):
            self.assertIn(expected, warns)
        (self.project / "data" / "processed" / "none.csv").write_text("a\n", encoding="utf-8")
        self.assertEqual(self.check()[0], "")

    def test_data_files_must_be_inside_the_project(self):
        (self.tmp / "outside.csv").write_text("a\n", encoding="utf-8")
        self.write("We found 12% [data: ../outside.csv].")
        self.assertIn("does not exist", self.check()[0])

    def test_a_text_without_any_citation_is_reported(self):
        self.write("Sleep is good for everyone.")
        self.assertIn("does not cite any source", self.check()[1])

    # ---- file types ------------------------------------------------------
    def test_word_and_latex_files_are_read(self):
        body = ('<w:p><w:r><w:t>Sleep helps </w:t></w:r><w:r><w:t xml:space="preserve">memory [@fake-</w:t></w:r>'
                "<w:r><w:t>2020].</w:t></w:r></w:p>")
        self.write("As shown \\citep[p.~2]{lee-2024,made-up}.", "ch1.tex")
        with zipfile.ZipFile(self.project / "manuscript" / "ch2.docx", "w") as z:
            z.writestr("word/document.xml", f"<w:document><w:body>{body}</w:body></w:document>")
        (self.project / "manuscript" / "old.pdf").write_bytes(b"%PDF")
        fails, warns = self.check()
        for key in ("fake-2020", "made-up"):
            self.assertIn(f"cites '{key}'", fails)
        self.assertIn("old.pdf: this file type is not checked", warns)

    def test_email_addresses_are_not_citations(self):
        self.assertEqual(self.tool.citations("Write to [me@example.org] or [see @lee-2024; @kim-2020]."),
                         ["lee-2024", "kim-2020"])

    def test_verify_reports_the_failure(self):
        self.write("Sleep helps memory [@garcia-2021].")
        r = subprocess.run([sys.executable, ".agent/verify.py"], cwd=self.project, capture_output=True, text=True,
                           encoding="utf-8")
        self.assertIn("FAIL  python sources/check_sources.py", r.stdout)
        self.assertIn("garcia-2021", r.stdout)


if __name__ == "__main__":
    unittest.main()
