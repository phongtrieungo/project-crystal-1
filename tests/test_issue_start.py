"""Offline OPT-02 tests with real disposable Git branches and synthetic GitHub data."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import issue_start as cli

sync = cli.sync


def connection(*entries):
    return dict(totalCount=len(entries), nodes=list(entries), pageInfo={"hasNextPage": False})


def link(number):
    return dict(number=number, state="CLOSED", stateReason="COMPLETED",
                repository=dict(nameWithOwner=sync.REPO, isPrivate=False))


class Start(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        # Replace only the network read and URL. All branch operations use real Git.
        subprocess.run(["git", "init", "-q", "-b", "main"], check=True)
        git = cli.git
        git("-c", "user.name=Test", "-c", "user.email=test@example.org",
            "commit", "-q", "--allow-empty", "--no-gpg-sign", "-m", "base")
        self.base = git("rev-parse", "HEAD")
        git("update-ref", "refs/remotes/origin/main", self.base)
        self.remote = ""
        self.switches = []

        def local(*args):
            if args[:2] == ("remote", "get-url"):
                return "https://github.com/" + sync.REPO
            if args[0] == "ls-remote":
                return self.remote
            if args[0] == "switch":
                self.switches.append(args)
            return git(*args)

        self.start_patch(patch.object(cli, "git", local))
        self.writes = []
        self.issue = dict(id="issue", number=9, title="New! Test", updatedAt="now",
                          state="OPEN", viewerCanLabel=True, issueType=dict(name="Task"),
                          milestone=dict(number=1, state="OPEN"), assignees=connection(dict(login="test")),
                          labels=connection(dict(name="task"), dict(name="area: workflow")),
                          blockedBy=connection(link(2)), blocking=connection(link(5), link(3)),
                          projectItems=connection())
        self.data = dict(node=dict(id=sync.PROJECT, viewerCanUpdate=True),
                         repository=dict(issue=self.issue, label=dict(id="ready"),
                                         ref=dict(target=dict(oid=self.base))))
        self.fail = self.ignore = None
        self.start_patch(patch.object(sync, "graphql", self.github))
        self.output = StringIO()
        context = redirect_stdout(self.output)
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)

    def start_patch(self, mock):
        mock.start()
        self.addCleanup(mock.stop)

    def github(self, query, **args):
        if query == cli.QUERY:
            self.assertEqual(args, dict(number=9, project=sync.PROJECT))
            return self.data
        self.writes.append(query)
        if query == self.fail:
            raise RuntimeError("Project access denied")
        if query == self.ignore:
            return {}
        request = args["input"]
        if query == cli.ADD:
            self.assertEqual(request, dict(projectId=sync.PROJECT, contentId="issue"))
            self.item = dict(id="item", project=dict(id=sync.PROJECT))
            self.issue["projectItems"] = connection(self.item)
            return dict(addProjectV2ItemById=dict(item=self.item))
        if query == cli.LABEL:
            self.assertEqual(request, dict(labelableId="issue", labelIds=["ready"]))
            self.issue["labels"] = connection(*self.issue["labels"]["nodes"], dict(name=cli.READY))
            return {}
        self.assertEqual(query, sync.WRITE)
        self.assertEqual(request["itemId"], "item")
        self.assertEqual(request["projectId"], sync.PROJECT)
        if request["fieldId"] == cli.STATUS:
            self.assertEqual(request["value"], dict(singleSelectOptionId=cli.PROGRESS))
            self.item["status"] = dict(name="In Progress")
        else:
            key = next(k for k, (_, field) in sync.FIELDS.items() if field == request["fieldId"])
            self.item[key] = request["value"]
        return {}

    def preview(self):
        cli.run(9)
        return self.output.getvalue().split()[-1]

    def test_repeat(self):
        token = self.preview()
        self.assertEqual(token, self.preview())
        self.assertEqual((self.writes, self.switches), ([], []))
        self.assertEqual(cli.git("branch", "--show-current"), "main")
        cli.run(9, token)
        self.assertEqual(cli.git("branch", "--show-current"), "codex/9-new-test")
        self.assertEqual(cli.git("rev-parse", "HEAD"), self.base)
        self.assertEqual(self.item["blockedBy"]["text"], "#2")
        self.assertEqual(self.item["blocking"]["text"], "#3, #5")
        cli.run(9, self.preview())
        self.assertEqual(self.writes, [cli.ADD, sync.WRITE, sync.WRITE, sync.WRITE, cli.LABEL])
        self.assertEqual(len(self.switches), 1)

    def test_blocked(self):
        token = self.preview()
        self.issue["blockedBy"]["nodes"][0]["state"] = "OPEN"
        error = StringIO()
        with redirect_stderr(error), patch.object(sys, "argv", ["issue_start.py", "9", "--apply", token]):
            self.assertEqual(cli.main(), 1)
        self.assertEqual(error.getvalue().splitlines()[0], "Stopped: Unresolved prerequisite")
        self.assertFalse(self.switches or self.writes)

    def test_stale(self):
        token = self.preview()
        self.issue["updatedAt"] = "later"
        with self.assertRaisesRegex(RuntimeError, "Stale preview"):
            cli.run(9, token)
        self.data["repository"]["ref"]["target"]["oid"] = "other"
        with self.assertRaisesRegex(RuntimeError, "Stale origin/main"):
            cli.run(9, token)
        self.assertFalse(self.switches or self.writes)

    def test_partial_retry(self):
        self.fail = sync.WRITE
        with self.assertRaisesRegex(RuntimeError, "access denied"):
            cli.run(9, self.preview())
        self.assertFalse(self.switches)
        self.fail = None
        cli.run(9, self.preview())
        self.assertEqual(self.writes.count(cli.ADD), 1)

    def test_readback(self):
        self.ignore = cli.LABEL
        with self.assertRaisesRegex(RuntimeError, "Readback mismatch"):
            cli.run(9, self.preview())
        self.assertFalse(self.switches)

    def test_permissions(self):
        self.data["node"]["viewerCanUpdate"] = False
        with self.assertRaisesRegex(RuntimeError, "Project write permission"):
            self.preview()
        self.assertFalse(self.writes or self.switches)

    def test_metadata(self):
        self.issue["milestone"] = None
        with self.assertRaisesRegex(RuntimeError, "milestone"):
            self.preview()
        self.assertFalse(self.writes or self.switches)

    def test_unsafe(self):
        token = self.preview()
        Path("local").write_text("keep")
        with self.assertRaisesRegex(RuntimeError, "Unsafe switch"):
            cli.run(9, token)
        self.assertFalse(self.writes or self.switches)

    def test_remote_resume(self):
        cli.git("remote", "add", "origin", ".")
        cli.git("update-ref", "refs/remotes/origin/codex/9-existing", self.base)
        self.remote = self.base + "\trefs/heads/codex/9-existing"
        cli.run(9, self.preview())
        self.assertEqual(cli.git("branch", "--show-current"), "codex/9-existing")

    def test_resume(self):
        cli.git("branch", "codex/9-old-title")
        cli.run(9, self.preview())
        self.assertEqual(cli.git("branch", "--show-current"), "codex/9-old-title")
        self.remote = self.base + "\trefs/heads/codex/9-conflict"
        with self.assertRaisesRegex(RuntimeError, "Multiple issue branches"):
            self.preview()


if __name__ == "__main__":
    unittest.main()
