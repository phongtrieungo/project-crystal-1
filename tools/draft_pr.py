"""Preview a tracked draft and a reviewer-supplied verdict for a pushed issue branch."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import issue_start as start
from issue_start import nodes, require, sync
import scoped_checks as checks

PULLS = """
query($branch:String!) {
  repository(owner:"phongtrieungo", name:"project-crystal-1") {
    pullRequests(first:100,headRefName:$branch) {
      totalCount nodes {
        id number url state isDraft body headRefOid baseRefOid baseRefName
        headRepository { nameWithOwner }
        labels(first:100) { totalCount nodes { name } }
        assignees(first:100) { totalCount nodes { login } }
        milestone { number }
        projectItems(first:100) { totalCount nodes { isArchived project { id } } }
        comments(first:100) { totalCount nodes { body url } }
      }
    }
  }
}
"""
GATES = ("Scope and conflicts", "Verification", "Workflow and handoff")
PASS, CHANGES = "Pass", "Changes requested"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def text(value):
    require(isinstance(value, str) and value.strip(), "Missing evidence or review text")
    return value.strip()


def evidence(report, head, base, paths):
    require(report["version"] == "scoped-checks/1" and report["stable"] is True,
            "Missing stable OPT-04 evidence")
    require(report["revision"] == head and report["base"] == base, "Stale head or base")
    mode = report["mode"]
    required = report["required"]
    require(mode in checks.MODES and isinstance(required, list)
            and all(isinstance(key, str) for key in required), "Invalid report scope")
    expected, keys, gap = checks.select(paths, mode, required)
    require(mode == expected and required == keys and report["unmapped"] is gap,
            "Report does not cover the diff")
    rows = report["results"]
    require([row["id"] for row in rows] == keys, "Missing or duplicate results")
    lines = []
    for row in rows:
        key = row["id"]
        command = [base if a == "{base}" else a for a in checks.CHECKS[key][0]]
        require(row["command"] == command, "Unexpected check command")
        code = row["exit"]
        status = row["status"]
        require(type(code) is int and ((status == "passed" and code == 0)
                or (status == "failed" and code != 0)), "Missing, skipped or inconsistent evidence")
        detail = ""
        if status == "failed":
            diagnostic = text(row["diagnostic"])
            require(diagnostic == checks.diagnostic(diagnostic), "Unsanitized diagnostic")
            detail = " · " + diagnostic
        lines.append(f"- {key} · {status} (exit {code}){detail}")
    failed = any(row["status"] == "failed" for row in rows)
    require(not gap and report["verdict"] == ("failed" if failed else "passed"),
            "Unmapped or inconsistent report")
    env = f"{text(report['platform'])} {text(report['machine'])} · Python {text(report['python'])}"
    return f"{mode} · {env}\n\n" + "\n".join(lines), failed


def player_review(notes, paths, head, mode):
    """Validate reviewer-supplied Gate 2 findings without inferring quality from test exits."""
    scene = any(path.startswith("frontend/chapter/") for path in paths)
    if "player" not in notes:
        if scene or "no_player_effect" in notes:
            return "**No player effect** — " + text(notes.get("no_player_effect")), False
        return "", False

    player = notes["player"]
    require(isinstance(player, dict) and "no_player_effect" not in notes,
            "Supply one player impact assessment")
    require(player.get("revision") == head, "Stale player evidence")
    integration = player.get("integration", False)
    require(type(integration) is bool and (not integration or mode == "Strict"),
            "Integration needs a fresh Strict run")
    mac = player.get("mac")
    require(mac in ("Recommend", "Defer"), "Supply Mac disposition")
    findings = player.get("findings")
    keys = ["animation", "clipping", "readability", "input", "navigation", "pacing",
            "feedback", "rendered"]
    if integration or mac == "Recommend" or (isinstance(findings, dict) and "package" in findings):
        keys.append("package")
    require(isinstance(findings, dict) and set(findings) == set(keys),
            "Supply every applicable assessment, including packaged evidence when required")
    lines = ["**Player experience** — " + text(player.get("route"))]
    failed = False
    for key in keys:
        row = findings[key]
        require(isinstance(row, list) and len(row) == 2 and
                row[0] in ("Pass", "Fail", "Missing", "N/A"), f"Invalid {key} assessment")
        status, detail = row
        require(status != "N/A" or key != "package", "Package evidence required")
        if key in ("rendered", "package") and mac == "Recommend":
            require(status == "Pass", "Mac recommendation needs rendered and packaged evidence")
        failed |= status in ("Fail", "Missing")
        lines.append(f"- {key.capitalize()} — {status}. {text(detail)}")
    require(any(row[0] != "N/A" for row in findings.values()), "Explain no player effect instead")
    require(not failed or mac == "Defer", "Defer playtesting until findings are resolved")
    lines.append(f"\n**Mac playtest** — {mac}. {text(player.get('reason'))}")
    return "\n".join(lines), failed


def render(issue, report, notes, paths, base, head):
    summary, failed = evidence(report, head, base, paths)
    require(notes["revision"] == head, "Stale review notes")
    assessment, player_failed = player_review(notes, paths, head, report["mode"])
    if assessment:
        assessment = "\n\n" + assessment
    gates = notes["gates"]
    require(len(gates) == 3 and all(g["decision"] in (PASS, CHANGES) for g in gates),
            "Supply three gate decisions")
    passed = all(g["decision"] == PASS for g in gates)
    require(notes["verdict"] == (PASS if passed else CHANGES), "Contradictory verdict")
    require(not (failed or player_failed) or gates[1]["decision"] == CHANGES, "Failing verification cannot pass")
    findings = "\n".join(f"{i}. {name} — {gate['decision']}. {text(gate['reason'])}"
                         for i, (name, gate) in enumerate(zip(GATES, gates), 1))
    number = issue["number"]
    milestone = issue["milestone"]["number"]
    link = f"https://github.com/{sync.REPO}/milestone/{milestone}"
    action = "Closes" if passed else "Refs"
    # Only project the validated fields. Never copy arbitrary report extensions or logs.
    commands = "\n".join(" ".join(row["command"]) for row in report["results"])
    body = f"""## Work and delivery
{action} #{number} · [Milestone]({link})

## Changes
{text(notes['changes'])}

## Verification
Tested `{head}` against `{base}`.

{summary}

{text(notes['evidence'])}{assessment}

```sh
{commands}
```

## Compatibility and handoff
{text(notes['handoff'])}"""
    comment = f"""### Review of `{head}` by {text(notes['reviewer'])}

**Test results** · {summary}

```sh
{commands}
```

{text(notes['evidence'])}{assessment}

**Review gates**
{findings}

**Verdict — {notes['verdict']}**. {text(notes['handoff'])}"""
    return body, comment


def tracking(number):
    data = sync.graphql(start.QUERY, number=number, project=sync.PROJECT)
    _, branch, _, item, label, fields = start.inspect_issue(number, data)
    require(item and not label and not fields and not branch["action"], "Finish OPT-02 tracking first")
    require(branch["remote"].get(branch["name"]) == branch["head"], "Push the tested head first")
    start.git("merge-base", "--is-ancestor", branch["base"], branch["head"])
    return data["repository"]["issue"], branch


def metadata(issue):
    labels = {x["name"] for x in nodes(issue["labels"])}
    labels -= {start.READY, "technical-concept accepted", "ready to merge"}
    owners = {x["login"] for x in nodes(issue["assignees"])}
    return sorted(labels), sorted(owners), issue["milestone"]["number"]


def existing(branch, issue):
    result = sync.graphql(PULLS, branch=branch["name"])
    pulls = nodes(result["repository"]["pullRequests"])
    if not pulls:
        return None
    require(len(pulls) == 1, "Ambiguous PR history")
    pr = pulls[0]
    require(pr["state"] == "OPEN" and pr["isDraft"] and pr["baseRefName"] == "main"
            and pr["headRepository"]["nameWithOwner"] == sync.REPO
            and pr["headRefOid"] == branch["head"] and pr["baseRefOid"] == branch["base"],
            "Unexpected draft, head or base")
    require(pr["milestone"] and metadata(pr) == metadata(issue) and any(
        x["project"]["id"] == sync.PROJECT and not x["isArchived"]
        for x in nodes(pr["projectItems"])), "Repair PR tracking before retrying")
    return pr


def create(issue, branch, body):
    labels, owners, _ = metadata(issue)
    args = ["gh", "pr", "create", "--repo", sync.REPO, "--draft", "--base", "main",
            "--head", branch["name"], "--title", issue["title"], "--body-file", "-",
            "--project", "Project Crystal", "--milestone", issue["milestone"]["title"]]
    for option, values in (("--label", labels), ("--assignee", owners)):
        for value in values:
            args.extend([option, value])
    subprocess.run(args, input=body, text=True, capture_output=True, check=True, timeout=120)


def run(number, report, notes, publish=None, comment_only=False):
    issue, branch = tracking(number)
    head, base = branch["head"], branch["base"]
    paths = checks.git("diff", "--name-only", "--no-renames", "-z", base, head).split("\0")
    body, comment = render(issue, report, notes, [p for p in paths if p], base, head)
    pr = existing(branch, issue)
    if pr:
        if pr["body"].strip() != body and publish is None:
            print(body)
        require(pr["body"].strip() == body, "Existing draft differs. Reconcile its body manually.")
        print(pr["url"])
    if comment_only:
        require(pr, "Publish the draft first")
        matches = [c for c in nodes(pr["comments"]) if head in c["body"]]
        if matches:
            require(len(matches) == 1 and matches[0]["body"].strip() == comment,
                    "Existing head comment requires manual review")
            print(matches[0]["url"])
            return
    elif pr:
        return
    target = pr["id"] if comment_only else branch["name"]
    payload = comment if comment_only else body
    token = digest(json.dumps([number, issue["title"], metadata(issue), target, base, head,
                               body, comment, comment_only], sort_keys=True))
    if publish is None:
        print(issue["title"], metadata(issue), target)
        print(payload)
        print("Preview only. After review append --publish", token)
        return
    require(token == publish, "Stale preview. Inspect again.")
    if comment_only:
        sync.graphql("""mutation($input:AddCommentInput!) {
            addComment(input:$input) { commentEdge { node { url } } }
        }""", input=dict(subjectId=target, body=comment))
    else:
        create(issue, branch, body)
    confirmed = existing(branch, issue)
    require(confirmed and confirmed["body"].strip() == body, "Draft readback failed")
    if comment_only:
        matches = [c for c in nodes(confirmed["comments"]) if head in c["body"]]
        require(len(matches) == 1 and matches[0]["body"].strip() == comment, "Comment readback failed")
        print(matches[0]["url"])
    else:
        print(confirmed["url"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int)
    parser.add_argument("report", type=Path)
    parser.add_argument("notes", type=Path)
    parser.add_argument("--comment", action="store_true", help="review comment instead of draft")
    parser.add_argument("--publish", metavar="PREVIEW_DIGEST")
    args = parser.parse_args()
    try:
        run(args.number, json.loads(args.report.read_text()), json.loads(args.notes.read_text()),
            args.publish, args.comment)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        print("Stopped:", str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
