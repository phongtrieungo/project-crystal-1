"""Save or resume compact public context for one open Project Crystal issue."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from draft_pr import evidence
import scoped_checks as checks
from issue_start import git, nodes, require, sync

ROOT = "https://github.com/" + sync.REPO
QUERY = """
query($number:Int!, $branch:String!) {
  repository(owner:"phongtrieungo", name:"project-crystal-1") {
    isPrivate
    ref(qualifiedName:"refs/heads/main") { target { oid } }
    remote: ref(qualifiedName:$branch) { target { oid } }
    issue(number:$number) {
      number state updatedAt
      blockedBy(first:100) {
        totalCount nodes { number state stateReason repository { nameWithOwner isPrivate } }
      }
    }
  }
}
"""
CHOICES = {
    "scope": ("docs", "workflow", "skill", "art", "presentation", "gameplay", "combat",
              "saves", "architecture", "abi", "rules", "dependencies", "platform"),
    "decisions": tuple(f"ADR-{n:03}" for n in range(1, 19)) + ("no-adr-change",),
    "gaps": ("none", "review", "tests", "playtest", "platform", "measurement", "approval", "merge"),
    "next_owner": ("maintainer", "reviewer", "contributor", "assignee"),
    "next_action": ("triage", "implement", "verify", "review", "playtest", "decide", "merge"),
}


def context(notes):
    require(set(notes) == set(CHOICES), "Invalid context fields")
    for key, choices in CHOICES.items():
        values = notes[key]
        if key.startswith("next_"):
            values = [values]
        require(isinstance(values, list) and 0 < len(values) <= len(choices)
                and all(value in choices for value in values) and len(set(values)) == len(values),
                "Use only documented context identifiers")
    require("none" not in notes["gaps"] or len(notes["gaps"]) == 1, "Conflicting gaps")
    return notes


def snapshot(number, report_path, notes):
    context(notes)
    require(number > 0 and not git("rev-parse", "--show-prefix"), "Use the checkout root")
    branch = git("branch", "--show-current")
    require(branch.startswith(f"codex/{number}-"), "Wrong issue branch")
    require(not git("status", "--porcelain"), "Use a clean checkout")
    head = git("rev-parse", "HEAD")
    repo = sync.graphql(QUERY, number=number, branch="refs/heads/" + branch)["repository"]
    require(repo["remote"] is None or repo["remote"]["target"]["oid"] == head,
            "Remote head differs. Reconcile the branch before resuming.")
    issue = repo["issue"]
    require(repo["isPrivate"] is False and issue and issue["number"] == number
            and issue["state"] == "OPEN", "Expected a public open issue")
    require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", issue["updatedAt"]),
            "Invalid issue timestamp")
    base = repo["ref"]["target"]["oid"]
    require(re.fullmatch("[0-9a-f]{40}", base), "Invalid live baseline")
    git("merge-base", "--is-ancestor", base, head)
    blockers = []
    for row in nodes(issue["blockedBy"]):
        require(row["repository"] == {"nameWithOwner": sync.REPO, "isPrivate": False}
                and type(row["number"]) is int, "Unsupported dependency")
        require(row["state"] == "CLOSED" and row["stateReason"] == "COMPLETED",
                "Live prerequisite unresolved. Repeat triage.")
        blockers.append(row["number"])
    raw = report_path.read_bytes()
    report = json.loads(raw)
    paths = checks.git("diff", "--name-only", "--no-renames", "-z", base, head)
    evidence(report, head, base, [p for p in paths.split("\0") if p])
    require(report["verdict"] != "failed" or "tests" in notes["gaps"], "Record the tests gap")
    require(git("rev-parse", "HEAD") == head and not git("status", "--porcelain"),
            "Checkout changed during verification")
    return {
        "version": "handoff/1", "issue": number, "base": base, "head": head,
        "issue_updated": issue["updatedAt"], "prerequisites": sorted(blockers),
        "context": notes, "mode": report["mode"], "verdict": report["verdict"],
        "exits": {row["id"]: row["exit"] for row in report["results"]},
        "report_sha256": hashlib.sha256(raw).hexdigest(),
        "links": [f"{ROOT}/issues/{number}", f"{ROOT}/compare/{base}...{head}",
                  f"{ROOT}/blob/{base}/docs/adr/README.md",
                  f"{ROOT}/blob/{head}/specs/workflow/README.md"],
    }


def transfer(args):
    path = args.file
    require(not path.resolve().is_relative_to(Path.cwd()), "Keep handoffs outside the checkout")
    if args.operation == "save":
        notes = {key: getattr(args, key) for key in CHOICES}
        record = snapshot(args.issue, args.report, notes)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
            json.dump(record, stream, indent=2)
            stream.write("\n")
        print(f"Saved handoff/1 for #{args.issue}")
    else:
        saved = json.loads(path.read_bytes())
        require(saved["version"] == "handoff/1" and saved["issue"] == args.issue,
                "Wrong handoff version or issue")
        current = snapshot(args.issue, args.report, saved["context"])
        require(current["prerequisites"] == saved["prerequisites"], "Prerequisites changed. Repeat triage.")
        require(current == saved, "Stale handoff or evidence. Repeat triage and verification.")
        print(json.dumps(current, separators=(",", ":")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="operation", required=True)
    for operation in ("save", "resume"):
        sub = actions.add_parser(operation)
        sub.add_argument("issue", type=int)
        sub.add_argument("report", type=Path)
        sub.add_argument("file", type=Path)
        if operation == "save":
            for key, choices in CHOICES.items():
                sub.add_argument("--" + key.replace("_", "-"), choices=choices, required=True,
                                 nargs=None if key.startswith("next_") else "+")
    try:
        transfer(parser.parse_args())
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        reason = str(error) if isinstance(error, RuntimeError) else type(error).__name__
        print("Handoff invalid:", reason, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
