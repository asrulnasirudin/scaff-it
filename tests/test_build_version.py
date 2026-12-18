"""The portable build labels itself from CHANGELOG.md rather than a hard-coded version."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_windows  # noqa: E402

HEAD = "# Changelog\n\n## [Unreleased]\n\n"
OLD = "## [0.1.0] - 2026-11-04\n\n### Added\n\n- First release.\n"


class BuildVersion(unittest.TestCase):
    def version(self, text, commit="abc1234"):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "CHANGELOG.md").write_text(text, encoding="utf-8")
            with patch.object(build_windows.subprocess, "run") as run:
                run.return_value.stdout = commit + "\n"
                return build_windows.build_version(root)

    def test_released_version_when_nothing_is_pending(self):
        self.assertEqual(self.version(HEAD + OLD), "0.1.0")

    def test_pending_changes_mark_a_development_build(self):
        self.assertEqual(self.version(HEAD + "### Added\n\n- Window.\n\n" + OLD), "0.1.0+dev.abc1234")

    def test_newest_release_wins(self):
        text = HEAD + "## [0.2.0] - 2026-12-20\n\n### Added\n\n- Window.\n\n" + OLD
        self.assertEqual(self.version(text), "0.2.0")


if __name__ == "__main__":
    unittest.main()
