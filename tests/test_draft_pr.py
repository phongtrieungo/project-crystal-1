"""OPT-03 exercises with synthetic OPT-04 reports and an in-memory GitHub."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import draft_pr as cli

HEAD = "a" * 40
BASE = "b" * 40


def connection(*rows):
    return dict(nodes=list(rows), totalCount=len(rows))


class Delivery(unittest.TestCase):
    def setUp(self):
        self.issue = dict(number=7, title="Story", labels=connection(
            dict(name="task"), dict(name="area: workflow"), dict(name=cli.start.READY)),
            assignees=connection(dict(login="owner")), milestone=dict(number=4, title="Plan"))
        self.branch = dict(head=HEAD, base=BASE, name="codex/7-story", action=[],
                           remote={"codex/7-story": HEAD})
        self.report = dict(version="scoped-checks/1", stable=True, base=BASE, revision=HEAD,
                           mode="Fast", platform="Darwin", machine="arm64", python="3",
                           unmapped=False, required=["diff"], verdict="passed", results=[
                               dict(id="diff", status="passed", exit=0,
                                    command=["git", "diff", "--check", BASE, "HEAD"])])
        self.notes = dict(revision=HEAD, reviewer="Reviewer", evidence="Fixture results",
                          changes="Update docs", handoff="Docs only", verdict=cli.PASS,
                          gates=[dict(decision=cli.PASS, reason=x) for x in ("Scope", "Tests", "Links")])
        self.pulls = []
        self.writes = []
        self.lost = False
        self.patch(cli.start, "inspect_issue", return_value=("token", self.branch, "id", "item", None, {}))
        self.patch(cli.start, "git", return_value="")
        self.patch(cli.checks, "git", return_value="README.md\0")
        self.patch(cli.sync, "graphql", side_effect=self.graphql)
        self.patch(cli.subprocess, "run", side_effect=self.create)

    def patch(self, obj, name, **options):
        mock = patch.object(obj, name, **options)
        mock.start()
        self.addCleanup(mock.stop)

    def graphql(self, query, **args):
        if query == cli.start.QUERY:
            return dict(repository=dict(issue=self.issue))
        if query == cli.PULLS:
            return dict(repository=dict(pullRequests=connection(*self.pulls)))
        self.assertIn("addComment(", query)
        self.assertEqual(args["input"]["subjectId"], "PR")
        self.writes.append("comment")
        self.pulls[0]["comments"] = connection(*self.pulls[0]["comments"]["nodes"],
                                               dict(body=args["input"]["body"], url="review"))
        if self.lost:
            raise RuntimeError("Lost response")

    def create(self, args, **kwargs):
        self.assertEqual(args[:3], ["gh", "pr", "create"])
        self.assertIn("--draft", args)
        self.assertIn("Project Crystal", args)
        self.assertNotIn(cli.start.READY, args)
        self.assertIn("owner", args)
        self.assertIn("Plan", args)
        self.writes.append("draft")
        self.pulls.append(dict(self.issue, id="PR", state="OPEN", isDraft=True, baseRefName="main",
                               headRepository=dict(nameWithOwner=cli.sync.REPO), headRefOid=HEAD,
                               baseRefOid=BASE, url="pull", body=kwargs["input"], comments=connection(),
                               labels=connection(dict(name="task"), dict(name="area: workflow")),
                               projectItems=connection(dict(isArchived=False, project=dict(id=cli.sync.PROJECT)))))
        if self.lost:
            raise RuntimeError("Lost response")

    def invoke(self, comment=False, token=None):
        out = StringIO()
        with redirect_stdout(out):
            cli.run(7, self.report, self.notes, token, comment)
        return out.getvalue()

    def publish(self, comment=False):
        preview = self.invoke(comment)
        self.assertIn("Preview only", preview)
        token = preview.split()[-1]
        self.invoke(comment, token)
        return token

    def test_two_explicit_actions_and_retries(self):
        self.assertIn("Closes #7", self.invoke())
        self.assertFalse(self.writes)
        token = self.publish()
        self.invoke(token=token)
        preview = self.invoke(True)
        for gate in cli.GATES:
            self.assertIn(gate, preview)
        self.assertIn("Verdict — Pass", preview)
        self.assertEqual(self.writes, ["draft"])
        with self.assertRaisesRegex(RuntimeError, "Stale preview"):
            self.invoke(True, token)
        comment_token = self.publish(True)
        self.invoke(True, comment_token)
        self.assertEqual(self.writes, ["draft", "comment"])

    def scene(self, integration=False):
        cli.checks.git.return_value = "frontend/chapter/field.gd\0"
        mode, keys, gap = cli.checks.select(["frontend/chapter/field.gd"],
                                             "Strict" if integration else "Fast", [])
        self.assertFalse(gap)
        self.assertEqual(set(keys), set(cli.checks.CHECKS) if integration else
                         {"diff", "OPT-01", "field", "GW-02"})
        self.report.update(mode=mode, required=keys, results=[
            dict(id=k, status="passed", exit=0,
                 command=[BASE if s == "{base}" else s for s in cli.checks.CHECKS[k][0]])
            for k in keys])
        self.notes.update(changes="Move door prompt", evidence="Synthetic Hall fixture",
                          handoff="Recheck at integration")
        player = self.notes["player"] = dict(
            revision=HEAD, route="Ford to Hall, both profiles",
            mac="Defer", reason="No packaged route yet",
            findings={key: ["Pass", observation] for key, observation in [
                ("animation", "Step settles before use"), ("clipping", "Leader clears roof"),
                ("readability", "Door label fits"), ("input", "One interaction per press"),
                ("navigation", "Exit reachable"), ("pacing", "No duplicate wait"),
                ("feedback", "Hall title replaces prompt"),
                ("rendered", "verify_capture.py matched six frames")]})
        return player

    def test_docs_only(self):
        self.notes["evidence"] = "Checked local links"
        self.publish()
        comment = self.invoke(True)
        self.assertIn("Checked local links", comment)
        self.assertIn("git diff --check", comment)
        self.assertNotIn("verify_scene.py", comment)
        self.assertNotIn("Player experience", comment)

    def test_mac_recommendation(self):
        player = self.scene()
        player.update(mac="Recommend", reason="Offline goal, interaction and restart verified")
        with self.assertRaises(RuntimeError):
            self.invoke()
        player["findings"]["package"] = ["Pass", "Packaged Hall and restart checked"]
        self.assertIn("Recommend", self.invoke())
        for key in ("rendered", "package"):
            with patch.dict(player["findings"], {key: ["N/A", "Skipped"]}), self.assertRaises(RuntimeError):
                self.invoke()

    def test_player_comment(self):
        player = self.scene()
        self.publish()
        preview = self.invoke(True)
        for snippet in [HEAD, "Mac playtest", "Defer", "verify_field.py", "verify_scene.py",
                        *[detail for _, detail in player["findings"].values()]]:
            self.assertIn(snippet, preview)
        self.publish(True)
        self.assertEqual(self.writes, ["draft", "comment"])

    def test_scene_failures(self):
        player = self.scene()
        for key in ("clipping", "input"):
            with self.subTest(key=key), patch.dict(player["findings"], {key: ["Fail", "Regression"]}):
                with self.assertRaisesRegex(RuntimeError, "cannot pass"):
                    self.invoke()
        player["findings"]["input"] = ["Missing", "No controls tested"]
        self.notes["verdict"] = self.notes["gates"][1]["decision"] = cli.CHANGES
        self.assertIn("Refs #7", self.invoke())
        self.assertEqual(self.writes, [])

    def test_scene_freshness_and_scope(self):
        player = self.scene()
        for key, value in (("revision", BASE), ("mac", ""), ("findings", {})):
            with patch.dict(player, {key: value}), self.assertRaises(RuntimeError):
                self.invoke()
        del self.notes["player"]
        with self.assertRaises(RuntimeError):
            self.invoke()
        self.notes["no_player_effect"] = "Only a test driver changed"
        self.assertIn("Only a test driver changed", self.invoke())
        self.assertEqual(self.writes, [])

    def test_integration_evidence(self):
        player = self.scene()
        player["integration"] = True
        with self.assertRaises(RuntimeError):
            self.invoke()
        player = self.scene(integration=True)
        player["integration"] = True
        with self.assertRaises(RuntimeError):
            self.invoke()
        player["findings"]["package"] = ["Pass", "verify_field.py --app matched offline"]
        self.assertIn("matched offline", self.invoke())

    def test_lost_response(self):
        self.lost = True
        for comment in (False, True):
            token = self.invoke(comment).split()[-1]
            with self.assertRaisesRegex(RuntimeError, "Lost response"):
                self.invoke(comment, token)
            self.invoke(comment, token)
        self.assertEqual(self.writes, ["draft", "comment"])

    def test_failure_details(self):
        self.report["results"][0].update(status="failed", exit=17, diagnostic="error: first [path]")
        self.report["verdict"] = "failed"
        with self.assertRaisesRegex(RuntimeError, "cannot pass"):
            self.invoke()
        self.notes["verdict"] = self.notes["gates"][1]["decision"] = cli.CHANGES
        self.assertIn("Refs #7", self.invoke())
        self.publish()
        preview = self.invoke(True)
        self.assertIn("exit 17", preview)
        self.assertIn("error: first [path]", preview)
        self.assertIn("Verdict — Changes requested", preview)

    def test_stale(self):
        token = self.invoke().split()[-1]
        for key in ("revision", "base"):
            with patch.dict(self.report, {key: "c" * 40}):
                with self.assertRaisesRegex(RuntimeError, "Stale head or base"):
                    self.invoke(token=token)
        self.notes["changes"] = "Changed after preview"
        with self.assertRaisesRegex(RuntimeError, "Stale preview"):
            self.invoke(token=token)
        self.assertFalse(self.writes)

    def test_missing_evidence(self):
        for change in (dict(results=[]), dict(results=[dict(self.report["results"][0], status="skipped")]),
                       dict(required=[], results=[]), dict(stable=False), dict(verdict="failed")):
            with patch.dict(self.report, change), self.assertRaises(RuntimeError):
                self.invoke(token="unreviewed")
        self.assertFalse(self.writes)

    def test_missing_verdict_or_conflicting_gate(self):
        for change in (dict(gates=[]), dict(verdict=cli.CHANGES), dict(evidence=" ")):
            with patch.dict(self.notes, change), self.assertRaises(RuntimeError):
                self.invoke()
        self.assertFalse(self.writes)

    def test_missing_tracking_or_stale_remote(self):
        self.branch["remote"].clear()
        with self.assertRaisesRegex(RuntimeError, "Push"):
            self.invoke()
        self.assertFalse(self.writes)

    def test_pr_head_and_existing_comment(self):
        self.publish()
        token = self.invoke(True).split()[-1]
        with patch.dict(self.pulls[0], headRefOid="old"), self.assertRaisesRegex(RuntimeError, "head"):
            self.invoke(True, token)
        self.pulls[0]["comments"] = connection(dict(body="Manual review " + HEAD, url="link"))
        with self.assertRaisesRegex(RuntimeError, "manual review"):
            self.invoke(True, token)
        self.assertEqual(self.writes, ["draft"])

    def test_diff_cannot_be_underreported(self):
        with patch.object(cli.checks, "git", return_value="tools/draft_pr.py\0"):
            with self.assertRaisesRegex(RuntimeError, "does not cover"):
                self.invoke()
        self.assertFalse(self.writes)

    def test_next_head(self):
        self.publish()
        self.publish(True)
        prior = self.pulls[0]["comments"]["nodes"][0]
        head = "d" * 40
        self.report["revision"] = self.notes["revision"] = self.branch["head"] = head
        self.branch["remote"][self.branch["name"]] = head
        self.pulls[0]["headRefOid"] = head
        with self.assertRaisesRegex(RuntimeError, "Reconcile"):
            self.invoke(True)
        self.pulls[0]["body"] = self.pulls[0]["body"].replace(HEAD, head)
        self.publish(True)
        self.assertIn(HEAD, prior["body"])
        self.assertEqual(self.writes, ["draft", "comment", "comment"])

    def test_partial_metadata(self):
        self.publish()
        self.pulls[0]["projectItems"] = connection()
        with self.assertRaisesRegex(RuntimeError, "Repair PR tracking"):
            self.invoke(True)
        self.assertEqual(self.writes, ["draft"])


if __name__ == "__main__":
    unittest.main()
