"""OPT-04 synthetic changes and real CLI subprocesses in disposable repositories."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import scoped_checks as runner


class Scope(unittest.TestCase):
    def test_docs_and_mandatory(self):
        self.assertEqual(runner.select(["docs/a.md"], "Fast", ["field", "field"]),
                         ("Fast", ["diff", "field"], False))

    def test_presentation(self):
        self.assertEqual(runner.select(["frontend/chapter/field.gd"], "Fast", []),
                         ("Standard", ["diff", "OPT-01", "field", "GW-02"], False))

    def test_mixed(self):
        paths = ["README.md", "frontend/chapter/field_hud.gd", "specs/workflow/check.py"]
        expected = ("Standard", ["diff", "OPT-01", "OPT-02", "OPT-03", "OPT-04", "OPT-05", "OPT-06", "sync", "field", "GW-02"], False)
        self.assertEqual(runner.select(paths, "Fast", []), expected)
        self.assertEqual(runner.select(paths[::-1], "Fast", []), expected)

    def test_unknown_and_empty(self):
        for paths in ([], ["docs/a.md", "new/feature"], ["tools/issue_start.py.bak"]):
            self.assertEqual(runner.select(paths, "Fast", []), ("Strict", list(runner.CHECKS), True))

    def test_mode_floor(self):
        self.assertEqual(runner.select(["README.md"], "Strict", []),
                         ("Strict", list(runner.CHECKS), False))

    def test_redaction(self):
        self.assertEqual(runner.diagnostic("error: token=secretvalue"), "[redacted credential]")
        self.assertEqual(runner.diagnostic("error: private.nes"), "error: [private file]")
        self.assertLessEqual(len(runner.diagnostic("x" * 400)), 240)


class Delivery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.repo.mkdir()
        self.report = self.repo.parent / "report.json"
        self.git("init", "-q")
        self.git("commit", "--allow-empty", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org",
             "-c", "commit.gpgsign=false", *args], cwd=self.repo, text=True).strip()

    def commit(self, path, value):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value + "\n")
        self.git("add", path)
        self.git("commit", "-qm", "fixture")

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "tools/scoped_checks.py"),
                               "--base", self.base, *args], cwd=self.repo,
                              text=True, capture_output=True)

    def exercise(self, code, *args):
        result = self.invoke("--run", str(self.report), *args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        data = json.loads(self.report.read_text())
        self.assertEqual(data["revision"], self.git("rev-parse", "HEAD"))
        self.assertEqual(data["required"], [r["id"] for r in data["results"]])
        return result.stdout, data

    def test_failure_and_corrected_run(self):
        path = "tests/chapter-01/verify_field.py"
        self.commit(path, "print('setup')\nprint('error: first /Users/test/private')\n"
                    "print('error: later token=hidden')\nraise SystemExit(17)")
        args = ("--skip", "OPT-01", "--skip", "GW-02")
        output, data = self.exercise(17, *args)
        self.assertEqual(data["verdict"], "failed")
        field = data["results"][2]
        self.assertEqual(field["exit"], 17)
        self.assertEqual(field["diagnostic"], "error: first [path]")
        self.assertNotRegex(output + self.report.read_text(), "private|hidden|later")
        self.report = self.repo.parent / "corrected.json"
        self.commit(path, "print('Both profiles passed')")
        _, data = self.exercise(2, *args)
        self.assertEqual(data["results"][2]["status"], "passed")
        self.assertEqual(data["verdict"], "incomplete")

    def test_nested_skip_or_absent_evidence(self):
        for i, text in enumerate(("OK (skipped=1)", "Ran 0 tests", "OK")):
            self.report = self.repo.parent / f"{i}.json"
            self.commit("tests/test_issue_start.py", f"print({text!r})")
            _, data = self.exercise(2, "--skip", "OPT-01", "--skip", "OPT-03", "--skip", "OPT-04", "--skip", "OPT-05", "--skip", "OPT-06", "--skip", "sync")
            self.assertEqual(data["results"][2]["status"], "incomplete" if i == 2 else "skipped")

    def test_preview_skip_and_pass(self):
        self.commit("README.md", "Clean")
        result = self.invoke("--require", "field")
        self.assertIn("Fast diff field", result.stdout)
        self.assertFalse(self.report.exists())
        _, data = self.exercise(2, "--require", "field", "--skip", "field")
        self.assertEqual(data["verdict"], "incomplete")
        self.assertIsNone(data["results"][1]["exit"])
        self.report = self.repo.parent / "pass.json"
        _, data = self.exercise(0)
        self.assertEqual(data["verdict"], "passed")
        self.assertNotEqual(self.invoke("--run", str(self.report)).returncode, 0)

    def test_dirty_checkout(self):
        self.commit("README.md", "Clean")
        (self.repo / "README.md").write_text("uncommitted")
        result = self.invoke("--run", str(self.report))
        self.assertIn("clean checkout", result.stderr)
        self.assertFalse(self.report.exists())


if __name__ == "__main__":
    unittest.main()
