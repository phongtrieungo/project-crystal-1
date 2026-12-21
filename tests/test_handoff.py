"""OPT-05 fresh-process tests. Git is real and gh reads only a synthetic local fixture."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
REPO = "phongtrieungo/project-crystal-1"


class Handoff(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org",
             "-c", "commit.gpgsign=false", *args], cwd=self.repo, text=True).strip()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "codex/7-docs")
        self.git("commit", "-qm", "base", "--allow-empty")
        self.base = self.git("rev-parse", "HEAD")
        (self.repo / "README.md").write_text("Synthetic fixture\n")
        self.git("add", "README.md")
        self.git("commit", "-qm", "candidate")
        self.report = self.root / "checks.json"
        self.file = self.root / "handoff.json"
        subprocess.run([sys.executable, "-B", TOOLS / "scoped_checks.py", "--base",
                        self.base, "--run", self.report], cwd=self.repo, check=True, capture_output=True)
        self.dep = dict(number=5, state="CLOSED", stateReason="COMPLETED",
                        repository=dict(nameWithOwner=REPO, isPrivate=False))
        self.issue = dict(number=7, state="OPEN", updatedAt="2026-12-21T12:00:00Z",
                          blockedBy=dict(totalCount=1, nodes=[self.dep]))
        self.live = dict(isPrivate=False, remote=None, issue=self.issue, ref=dict(target=dict(oid=self.base)))
        gh = self.root / "gh"
        gh.write_text("""#!/usr/bin/env python3
import json, pathlib, sys
request = json.load(sys.stdin)
assert request['variables'] == {'number': 7, 'branch': 'refs/heads/codex/7-docs'}
assert 'blockedBy' in request['query'] and 'mutation' not in request['query']
print(pathlib.Path(__file__).with_name('response').read_text())
""")
        gh.chmod(0o700)
        self.options = ["--scope", "docs", "--decisions", "ADR-014", "--gaps", "review",
                        "--next-owner", "reviewer", "--next-action", "review"]

    def call(self, operation, error=None):
        (self.root / "response").write_text(json.dumps({"data": {"repository": self.live}}))
        cmd = [sys.executable, "-B", TOOLS / "handoff.py", operation, "7", self.report, self.file]
        if operation == "save":
            cmd.extend(self.options)
        result = subprocess.run(cmd, cwd=self.repo, text=True, capture_output=True,
                                env=dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"]))
        self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
        if error:
            self.assertIn(error, result.stderr)
            self.assertEqual(result.stdout, "")
        return result.stdout

    def test_round_trip(self):
        self.call("save")
        record = json.loads(self.call("resume"))
        self.assertEqual(record, json.loads(self.file.read_text()))
        self.assertEqual(record["base"], self.base)
        self.assertEqual(record["head"], self.git("rev-parse", "HEAD"))
        self.assertEqual(record["prerequisites"], [5])
        self.assertEqual(record["exits"], {"diff": 0})
        self.assertEqual(record["context"], dict(scope=["docs"], decisions=["ADR-014"],
                         gaps=["review"], next_owner="reviewer", next_action="review"))
        self.assertIn("https://github.com/" + REPO + "/issues/7", record["links"])
        self.assertFalse(self.file.stat().st_mode & 0o077)
        self.call("save", "FileExistsError")

    def test_changed_head(self):
        self.call("save")
        self.git("commit", "-qm", "later", "--allow-empty")
        self.call("resume", "Stale head or base")

    def test_remote_head(self):
        self.call("save")
        self.live["remote"] = dict(target=dict(oid="f" * 40))
        self.call("resume", "Remote head differs")

    def test_issue_changed(self):
        self.call("save")
        self.issue["updatedAt"] = "2026-12-21T13:00:00Z"
        self.call("resume", "Stale handoff")

    def test_live_baseline(self):
        self.call("save")
        self.live["ref"]["target"]["oid"] = self.git("rev-parse", "HEAD")
        self.call("resume", "Stale head or base")

    def test_reopened_or_replaced(self):
        self.call("save")
        self.dep["state"] = "OPEN"
        self.call("resume", "Live prerequisite unresolved")
        self.dep.update(state="CLOSED", number=6)
        self.call("resume", "Prerequisites changed")

    def test_unavailable_or_incomplete(self):
        self.call("save")
        self.issue["blockedBy"]["totalCount"] = 2
        self.call("resume", "Incomplete GitHub connection")
        self.issue["blockedBy"]["totalCount"] = 1
        self.dep["repository"]["isPrivate"] = True
        self.call("resume", "Unsupported dependency")

    def test_missing_evidence(self):
        self.call("save")
        report = json.loads(self.report.read_text())
        self.report.unlink()
        self.call("resume", "FileNotFoundError")
        self.report.write_text(json.dumps(dict(report, results=[])))
        self.call("resume", "Missing or duplicate results")
        self.report.write_text(json.dumps(dict(report, platform="other")))
        self.call("resume", "Stale handoff")

    def test_private_content(self):
        hidden = "token=sample /Users/test/private.nes raw logs"
        report = json.loads(self.report.read_text())
        report.update(platform=hidden, logs=hidden)
        self.issue.update(body=hidden, title=hidden)
        self.report.write_text(json.dumps(report))
        self.call("save")
        self.assertNotRegex(self.file.read_text() + self.call("resume"), "sample|Users|private|logs")
        record = json.loads(self.file.read_text())
        record["context"]["scope"] = [hidden]
        self.file.write_text(json.dumps(record))
        self.call("resume", "documented context")

    def test_failed_checks(self):
        report = json.loads(self.report.read_text())
        report["verdict"] = "failed"
        report["results"][0].update(status="failed", exit=17, diagnostic="synthetic error")
        self.report.write_text(json.dumps(report))
        self.call("save", "Record the tests gap")
        self.options[self.options.index("review")] = "tests"
        self.call("save")
        record = json.loads(self.call("resume"))
        self.assertEqual(record["verdict"], "failed")
        self.assertEqual(record["exits"], {"diff": 17})
        self.assertNotIn("synthetic error", self.file.read_text())


if __name__ == "__main__":
    unittest.main()
