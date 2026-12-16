"""Offline Project API fixtures for the Phase 03 sync."""

import unittest
from unittest.mock import patch

from tools import phase03_dependencies as sync


def page(nodes, cursor=None, count=None):
    return {"totalCount": len(nodes) if count is None else count, "nodes": nodes,
            "pageInfo": {"hasNextPage": bool(cursor), "endCursor": cursor}}


def link(number, repo=sync.REPO):
    return {"number": number, "repository": {"nameWithOwner": repo, "isPrivate": False}}


def story(number, before=(), after=()):
    return {
        "id": f"item{number}", "depends": {"text": "—"}, "required": {"text": "—"},
        "content": {**link(number), "id": f"issue{number}", "parent": link(25),
                    "blockedBy": page([link(n) for n in before]),
                    "blocking": page([link(n) for n in after])},
    }


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.rows = [story(86, after=[94, 89]), story(89, before=[86]), story(94, before=[86])]
        self.view = {
            "project": {"id": sync.PROJECT}, "filter": sync.FILTER,
            "fields": {"nodes": [{"name": name, "id": field, "dataType": "TEXT"}
                                 for name, field in sync.FIELDS.values()]},
        }
        self.writes = []
        mock = patch.object(sync, "graphql", side_effect=self.api)
        self.addCleanup(mock.stop)
        mock.start()

    def api(self, query, **variables):
        if query == sync.READ:
            self.assertEqual(variables["filter"], sync.FILTER)
            rows = (page(self.rows[:1], "next", 3) if not variables["after"]
                    else page(self.rows[1:], count=3))
            return {"view": self.view, "node": {"items": rows}}
        self.assertEqual(query, sync.WRITE)
        change = variables["input"]
        self.assertEqual(change["projectId"], sync.PROJECT)
        row = next(r for r in self.rows if r["id"] == change["itemId"])
        col = {sync.FIELDS["blockedBy"][1]: "depends", sync.FIELDS["blocking"][1]: "required"}
        row[col[change["fieldId"]]] = change["value"]
        self.writes.append(change)
        return {"updateProjectV2ItemFieldValue": {"projectV2Item": {"id": row["id"]}}}

    def test_add_remove_and_repeat(self):
        self.rows[1]["depends"] = None
        self.assertEqual(sync.sync(False), 1)
        self.assertFalse(self.writes)
        self.assertEqual(sync.sync(True), 0)
        self.assertEqual(self.rows[0]["required"]["text"], "#89, #94")
        self.assertEqual(self.rows[1]["depends"]["text"], "#86")
        self.assertEqual(len(self.writes), 3)
        self.rows[0]["content"]["blocking"] = page([link(94)])
        self.rows[1]["content"]["blockedBy"] = page([])
        self.assertEqual(sync.sync(True), 0)
        self.assertEqual(self.rows[0]["required"]["text"], "#94")
        self.assertEqual(self.rows[1]["depends"]["text"], "—")
        self.assertEqual(sync.sync(True), 0)
        self.assertEqual(len(self.writes), 5)

    def test_dependency_pages_and_public_external_reference(self):
        issue = self.rows[0]["content"]
        issue["blocking"] = page([link(100)], "more", 3)
        with patch.object(sync, "graphql", return_value={
            "node": {"blocking": page([link(9), link(4, "sample/public")], count=3)}
        }) as request:
            self.assertEqual(sync.references(issue, "blocking"), "#9, #100, sample/public#4")
            self.assertEqual(request.call_args.kwargs["after"], "more")

    def test_incomplete_or_private_last_row_aborts_before_writing(self):
        private = link(77)
        private["repository"]["isPrivate"] = True
        for bad in (page([], count=1), page([None]), page([private]), page([link(3), link(3)])):
            self.rows[-1]["content"]["blocking"] = bad
            with self.assertRaises(RuntimeError):
                sync.sync(True)
        self.assertFalse(self.writes)

    def test_scope_and_fields(self):
        self.rows[-1]["content"]["parent"] = link(26)
        with self.assertRaisesRegex(RuntimeError, "outside"):
            sync.sync(True)
        self.view["fields"]["nodes"].pop()
        with self.assertRaisesRegex(RuntimeError, "fields changed"):
            sync.sync(True)
        self.assertFalse(self.writes)

    def test_readback_must_confirm_change(self):
        with patch.object(sync, "graphql", return_value={
            "updateProjectV2ItemFieldValue": {"projectV2Item": {"id": "item86"}}
        }), patch.object(sync, "plan", return_value=(1, [{"itemId": "item86"}])):
            with self.assertRaisesRegex(RuntimeError, "Read-back"):
                sync.sync(True)
