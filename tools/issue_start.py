"""Preview one approved Project Crystal issue start. See docs/knowledge/issue-start.md."""

import argparse
import hashlib
import json
import re
import subprocess
import sys

import phase03_dependencies as sync

READY = "ready for implementation"
STATUS = "PVTSSF_lAHOAHTLtM4Bt7JPzhsCG6Y"
PROGRESS = "47fc9ee4"
QUERY = """
query($number:Int!, $project:ID!) {
  node(id:$project) { ... on ProjectV2 { id viewerCanUpdate } }
  repository(owner:"phongtrieungo", name:"project-crystal-1") {
    ref(qualifiedName:"refs/heads/main") { target { oid } }
    label(name:"ready for implementation") { id }
    issue(number:$number) {
      id number title updatedAt state viewerCanLabel
      issueType { name }
      milestone { number title state }
      assignees(first:100) { totalCount nodes { login } }
      labels(first:100) { totalCount nodes { name } }
      blockedBy(first:100) { RELATION }
      blocking(first:100) { RELATION }
      projectItems(first:100) {
        totalCount nodes {
          id isArchived project { id }
          status:fieldValueByName(name:"Status") {
            ... on ProjectV2ItemFieldSingleSelectValue { name }
          }
          blockedBy:fieldValueByName(name:"Depends on") {
            ... on ProjectV2ItemFieldTextValue { text }
          }
          blocking:fieldValueByName(name:"Required by") {
            ... on ProjectV2ItemFieldTextValue { text }
          }
        }
      }
    }
  }
}
""".replace("RELATION", """
  totalCount pageInfo { hasNextPage endCursor }
  nodes { number state stateReason repository { nameWithOwner isPrivate } }
""")
ADD = """mutation($input:AddProjectV2ItemByIdInput!) {
  addProjectV2ItemById(input:$input) { item { id } }
}"""
LABEL = """mutation($input:AddLabelsToLabelableInput!) {
  addLabelsToLabelable(input:$input) { clientMutationId }
}"""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def git(*args):
    result = subprocess.run(["git", "--no-optional-locks", *args], text=True,
                            capture_output=True, timeout=60)
    require(not result.returncode, f"git {args[0]} failed. Check checkout and origin.")
    return result.stdout.strip()


def branch_plan(issue, base):
    origin = git("remote", "get-url", "origin").removesuffix(".git")
    require(origin in ("https://github.com/" + sync.REPO, "git@github.com:" + sync.REPO),
            "Unexpected origin")
    require(git("rev-parse", "refs/remotes/origin/main") == base,
            "Stale origin/main. Fetch origin and preview again.")
    prefix = f"codex/{issue['number']}-"
    local = git("for-each-ref", "--format=%(refname:short)", "refs/heads/" + prefix + "*")
    remote = git("ls-remote", "--heads", "origin", "refs/heads/" + prefix + "*")
    heads = {ref.removeprefix("refs/heads/"): sha for sha, ref in
             (line.split() for line in remote.splitlines())}
    names = set(local.splitlines()) | heads.keys()
    require(len(names) <= 1, "Multiple issue branches. Resolve manually.")
    slug = re.sub("[^a-z0-9]+", "-", issue["title"].lower()).strip("-") or "issue"
    name = next(iter(names), prefix + slug)
    current = git("branch", "--show-current")
    require(current, "Detached HEAD")
    action = []
    tip = base
    if name in local.splitlines():
        tip = git("rev-parse", "refs/heads/" + name)
        if name in heads:
            git("merge-base", "--is-ancestor", heads[name], tip)
        if current != name:
            action = ["switch", name]
    elif name in heads:
        tip = heads[name]
        require(git("rev-parse", "refs/remotes/origin/" + name) == tip,
                "Stale remote branch. Fetch origin.")
        action = ["switch", "--track", "origin/" + name]
    else:
        action = ["switch", "-c", name, base]
    if action:
        action.insert(1, "--no-overwrite-ignore")
        require(not git("status", "--porcelain", "--untracked-files=normal"),
                "Unsafe switch with local changes or untracked files")
        require("branch refs/heads/" + name not in git("worktree", "list", "--porcelain").splitlines(),
                "Issue branch already in another worktree")
    return dict(name=name, base=base, current=current, head=git("rev-parse", "HEAD"),
                tip=tip, remote=heads, action=action)


def nodes(connection):
    rows = connection["nodes"]
    require(len(rows) == connection["totalCount"] and all(rows), "Incomplete GitHub connection")
    return rows


def preview(number):
    return inspect_issue(number, sync.graphql(QUERY, number=number, project=sync.PROJECT))


def inspect_issue(number, data):
    repo = data["repository"]
    require(data["node"] and data["node"]["id"] == sync.PROJECT, "Project access missing")
    issue = repo["issue"]
    require(issue and issue["state"] == "OPEN" and issue["number"] == number,
            "Expected an open work issue")
    labels = {row["name"] for row in nodes(issue["labels"])}
    categories = {"Feature": {"enhancement"}, "Bug": {"bug"},
                  "Task": {"task", "maintenance", "discovery"}}
    kind = (issue["issueType"] or {}).get("name")
    require(labels & categories.get(kind, set()) and any(x.startswith("area: ") for x in labels)
            and issue["assignees"]["nodes"] and issue["milestone"]
            and issue["milestone"]["state"] == "OPEN", "Check type, category, area, owner and milestone")
    require(all(x["state"] == "CLOSED" and x["stateReason"] == "COMPLETED"
                for x in nodes(issue["blockedBy"])), "Unresolved prerequisite")
    items = [x for x in nodes(issue["projectItems"]) if x["project"]["id"] == sync.PROJECT]
    require(len(items) <= 1, "Duplicate Project items")
    item = items[0] if items else {}
    require(not item.get("isArchived"), "Archived Project item")
    fields = {}
    status = (item.get("status") or {}).get("name")
    require(status in (None, "Todo", "In Progress"), "Unexpected Project status")
    if status != "In Progress":
        fields["Status"] = (STATUS, {"singleSelectOptionId": PROGRESS})
    for key, (name, field) in sync.FIELDS.items():
        nodes(issue[key])
        value = sync.references(issue, key)
        if (item.get(key) or {}).get("text") != value:
            fields[name] = (field, {"text": value})
    base = repo["ref"]["target"]["oid"]
    branch = branch_plan(issue, base)
    label = READY not in labels
    require(not label or (issue["viewerCanLabel"] and repo["label"]),
            "Missing label permission or label")
    require(not fields or data["node"]["viewerCanUpdate"], "Missing Project write permission")
    token = hashlib.sha256(json.dumps([data, branch], sort_keys=True).encode()).hexdigest()
    return token, branch, issue["id"], item.get("id"), repo["label"]["id"] if label else None, fields


def run(number, apply=None):
    token, branch, issue, item, label, fields = preview(number)
    changes = ([] if item else ["add to Project"]) + ([READY] if label else [])
    changes += [name + "=" + value.get("text", "In Progress") for name, (_, value) in fields.items()]
    if branch["action"]:
        changes.append(" ".join(branch["action"]))
    print(f"main {branch['base']}")
    print(f"#{number} {branch['name']} · " + (", ".join(changes) or "up to date"))
    if apply is None:
        print("Preview only. After triage use --apply", token)
        return
    require(token == apply, "Stale preview. Review a new preview.")
    if not changes:
        return
    if not item:
        result = sync.graphql(ADD, input=dict(projectId=sync.PROJECT, contentId=issue))
        item = result["addProjectV2ItemById"]["item"]["id"]
    for field, value in fields.values():
        sync.graphql(sync.WRITE, input=dict(projectId=sync.PROJECT, itemId=item,
                                            fieldId=field, value=value))
    if label:
        sync.graphql(LABEL, input=dict(labelableId=issue, labelIds=[label]))
    _, after, _, membership, missing, pending = preview(number)
    require(after == branch and membership == item and not missing and not pending,
            "Readback mismatch. Review partial changes.")
    if branch["action"]:
        git(*branch["action"])
        require(git("branch", "--show-current") == branch["name"]
                and git("rev-parse", "HEAD") == branch["tip"], "Branch readback mismatch")
    print("Verified issue, Project and branch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", type=int)
    parser.add_argument("--apply", metavar="PREVIEW_DIGEST")
    args = parser.parse_args()
    try:
        run(args.number, args.apply)
    except (RuntimeError, OSError, subprocess.TimeoutExpired, KeyError, TypeError, ValueError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        if args.apply is not None:
            print("Changes may be partial. Check permissions and preview again.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
