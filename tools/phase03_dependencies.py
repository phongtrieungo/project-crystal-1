"""Reconcile Project Crystal story dependency fields using authenticated gh."""

import argparse
import json
import subprocess
import sys

REPO = "phongtrieungo/project-crystal-1"
PROJECT = "PVT_kwHOAHTLtM4Bt7JP"
# Story parent issue → pinned Project view. The filter must also match at runtime.
VIEWS = {
    25: "PVTV_lAHOAHTLtM4Bt7JPzgNCEq8",
    26: "PVTV_lAHOAHTLtM4Bt7JPzgNCGiE",
    120: "PVTV_lAHOAHTLtM4Bt7JPzgNCG8U",
    121: "PVTV_lAHOAHTLtM4Bt7JPzgNCG8Y",
    122: "PVTV_lAHOAHTLtM4Bt7JPzgNCG8c",
    123: "PVTV_lAHOAHTLtM4Bt7JPzgNCG8k",
    124: "PVTV_lAHOAHTLtM4Bt7JPzgNCG8o",
    125: "PVTV_lAHOAHTLtM4Bt7JPzgNCG8s",
    126: "PVTV_lAHOAHTLtM4Bt7JPzgNCG80",
    127: "PVTV_lAHOAHTLtM4Bt7JPzgNCG84",
    128: "PVTV_lAHOAHTLtM4Bt7JPzgNCG88",
    129: "PVTV_lAHOAHTLtM4Bt7JPzgNCG9E",
    130: "PVTV_lAHOAHTLtM4Bt7JPzgNCG9I",
    131: "PVTV_lAHOAHTLtM4Bt7JPzgNCG9M",
}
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
      fields(first: 100) {
        totalCount pageInfo { hasNextPage }
        nodes { ... on ProjectV2Field { id name dataType } }
      }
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


def read_page(parent, after=None):
    expected = f"parent-issue:{REPO}#{parent}"
    data = graphql(READ, project=PROJECT, view=VIEWS[parent], filter=expected, after=after)
    view = data["view"]
    if not view or view["project"]["id"] != PROJECT or view["filter"] != expected:
        raise RuntimeError(f"Missing or changed view for parent #{parent}")
    visible = view["fields"]
    if visible["pageInfo"]["hasNextPage"] or len(visible["nodes"]) != visible["totalCount"]:
        raise RuntimeError(f"Incomplete field list for parent #{parent}")
    fields = {(f.get("name"), f.get("id")) for f in visible["nodes"]
              if f.get("dataType") == "TEXT"}
    if not fields.issuperset(FIELDS.values()):
        raise RuntimeError(f"Dependency fields changed for parent #{parent}")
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


def plan_view(parent, seen):
    rows = pages(read_page(parent), lambda cursor: read_page(parent, cursor))
    if not rows:
        raise RuntimeError(f"Empty Project results for parent #{parent}")
    changes = []
    for row in rows:
        if row["id"] in seen:
            raise RuntimeError(f"Duplicate Project item for parent #{parent}")
        seen.add(row["id"])
        issue = row["content"]
        if (issue["repository"]["nameWithOwner"] != REPO
                or issue["parent"]["repository"]["nameWithOwner"] != REPO
                or issue["parent"]["number"] != parent):
            raise RuntimeError(f"Item outside expected parent #{parent}")
        for relation, column in (("blockedBy", "depends"), ("blocking", "required")):
            value = references(issue, relation)
            if row[column] is None or row[column]["text"] != value:
                changes.append({"projectId": PROJECT, "itemId": row["id"],
                                "fieldId": FIELDS[relation][1], "value": {"text": value}})
    return changes


def plan(parents):
    # Validate the whole scope before issuing the first mutation.
    seen = set()
    changes = []
    for parent in parents:
        changes.extend(plan_view(parent, seen))
    return seen, changes


def sync(apply, all_views=False):
    parents = tuple(VIEWS) if all_views else (25,)
    items, changes = plan(parents)
    print(f"Views checked: {len(parents)}. Stories: {len(items)}. Changed cells: {len(changes)}.")
    if not apply:
        return int(bool(changes))
    for change in changes:
        result = graphql(WRITE, input=change)["updateProjectV2ItemFieldValue"]
        if result["projectV2Item"]["id"] != change["itemId"]:
            raise RuntimeError("Unexpected mutation result")
    if changes:
        current, remaining = plan(parents)
        if current != items or remaining:
            raise RuntimeError("Read-back differs. Recheck dependencies and retry.")
    print(f"Verified sync. Updated {len(changes)} cells.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write differences and verify")
    parser.add_argument("--all-views", action="store_true",
                        help="include Phase 04 and A01–A12 alongside Phase 03")
    args = parser.parse_args()
    try:
        sys.exit(sync(args.apply, args.all_views))
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        sys.exit(str(exc) if isinstance(exc, RuntimeError) else "GitHub sync failed. Check API response and CLI.")
