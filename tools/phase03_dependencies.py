"""Reconcile the two Phase 03 Project text fields using authenticated gh."""

import argparse
import json
import subprocess
import sys

REPO = "phongtrieungo/project-crystal-1"
PROJECT = "PVT_kwHOAHTLtM4Bt7JP"
VIEW = "PVTV_lAHOAHTLtM4Bt7JPzgNCEq8"
FILTER = f"parent-issue:{REPO}#25"
FIELDS = {
    "blockedBy": ("Depends on", "PVTF_lAHOAHTLtM4Bt7JPzhuDQBs"),
    "blocking": ("Required by", "PVTF_lAHOAHTLtM4Bt7JPzhuDQBw"),
}

RELATIONS = """
  totalCount pageInfo { hasNextPage endCursor }
  nodes { number repository { nameWithOwner isPrivate } }
"""
READ = """
query($project: ID!, $view: ID!, $filter: String!, $after: String) {
  view: node(id: $view) {
    ... on ProjectV2View {
      project { id } filter
      fields(first: 100) { nodes { ... on ProjectV2Field { id name dataType } } }
    }
  }
  node(id: $project) {
    ... on ProjectV2 {
      items(first: 40, after: $after, query: $filter) {
        totalCount pageInfo { hasNextPage endCursor }
        nodes {
          id
          depends: fieldValueByName(name: "Depends on") { ... on ProjectV2ItemFieldTextValue { text } }
          required: fieldValueByName(name: "Required by") { ... on ProjectV2ItemFieldTextValue { text } }
          content {
            ... on Issue {
              id parent { number repository { nameWithOwner } } repository { nameWithOwner }
              blockedBy(first: 100) { RELATIONS }
              blocking(first: 100) { RELATIONS }
            }
          }
        }
      }
    }
  }
}
""".replace("RELATIONS", RELATIONS)

WRITE = """
mutation($input: UpdateProjectV2ItemFieldValueInput!) {
  updateProjectV2ItemFieldValue(input: $input) { projectV2Item { id } }
}
"""


def graphql(query, **variables):
    result = subprocess.run(
        ["gh", "api", "graphql", "--input", "-"],
        input=json.dumps({"query": query, "variables": variables}),
        capture_output=True, text=True, timeout=60,
    )
    # Do not send raw API responses or private issue metadata to public logs.
    if result.returncode:
        raise RuntimeError("GitHub request failed. Check authentication, Project access and API limits.")
    response = json.loads(result.stdout)
    if response.get("errors") or not response.get("data"):
        raise RuntimeError("Incomplete GraphQL response")
    return response["data"]


def pages(first, fetch):
    count = first["totalCount"]
    rows = []
    seen = set()
    page = first
    while True:
        if page["totalCount"] != count or any(row is None for row in page["nodes"]):
            raise RuntimeError("Inconsistent GitHub page")
        rows.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
        if not cursor or cursor in seen:
            raise RuntimeError("Invalid pagination cursor")
        seen.add(cursor)
        page = fetch(cursor)
    if len(rows) != count:
        raise RuntimeError("Incomplete GitHub connection")
    return rows


def read_page(after=None):
    data = graphql(READ, project=PROJECT, view=VIEW, filter=FILTER, after=after)
    view = data["view"]
    fields = {(f.get("name"), f.get("id")) for f in view["fields"]["nodes"]
              if f.get("dataType") == "TEXT"}
    if (view["project"]["id"] != PROJECT or view["filter"] != FILTER
            or not fields.issuperset(FIELDS.values())):
        raise RuntimeError("Phase 03 view or dependency fields changed")
    return data["node"]["items"]


def references(issue, relation):
    def more(cursor):
        query = """
        query($id: ID!, $after: String!) {
          node(id: $id) { ... on Issue { LINK(first: 100, after: $after) { RELATIONS } } }
        }
        """.replace("LINK", relation).replace("RELATIONS", RELATIONS)
        return graphql(query, id=issue["id"], after=cursor)["node"][relation]

    nodes = pages(issue[relation], more)
    refs = set()
    for node in nodes:
        repo = node["repository"]
        if repo["isPrivate"] is not False:
            raise RuntimeError("Private dependency encountered. Check access before syncing.")
        refs.add((repo["nameWithOwner"], node["number"]))
    if len(refs) != len(nodes):
        raise RuntimeError("Duplicate dependency in API results")
    return ", ".join(f"{'' if repo == REPO else repo}#{number}"
                     for repo, number in sorted(refs)) or "—"


def plan():
    rows = pages(read_page(), read_page)
    if not rows or len({row["id"] for row in rows}) != len(rows):
        raise RuntimeError("Empty or duplicate Project results")
    changes = []
    for row in rows:
        issue = row["content"]
        if (issue["repository"]["nameWithOwner"] != REPO
                or issue["parent"]["repository"]["nameWithOwner"] != REPO
                or issue["parent"]["number"] != 25):
            raise RuntimeError("Item outside Phase 03")
        for relation, column in (("blockedBy", "depends"), ("blocking", "required")):
            value = references(issue, relation)
            if row[column] is None or row[column]["text"] != value:
                changes.append({"projectId": PROJECT, "itemId": row["id"],
                                "fieldId": FIELDS[relation][1], "value": {"text": value}})
    return len(rows), changes


def sync(apply):
    count, changes = plan()
    print(f"Checked {count} stories. {len(changes)} cells differ.")
    if not apply:
        return int(bool(changes))
    for change in changes:
        result = graphql(WRITE, input=change)["updateProjectV2ItemFieldValue"]
        if result["projectV2Item"]["id"] != change["itemId"]:
            raise RuntimeError("Unexpected mutation result")
    if changes and plan()[1]:
        raise RuntimeError("Read-back differs. Recheck dependencies and retry.")
    print(f"Verified sync. Updated {len(changes)} cells.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write differences and verify")
    try:
        sys.exit(sync(parser.parse_args().apply))
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc) if isinstance(exc, RuntimeError) else "GitHub sync failed. Check API response and CLI.")
