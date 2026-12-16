# Project story dependency sync

[Operations #173](https://github.com/phongtrieungo/project-crystal-1/issues/173) extends the [Phase 03 workflow from #100](https://github.com/phongtrieungo/project-crystal-1/issues/100) at `b5385af550001181021a062140d6609eae4befe2`. The [workflow](../../.github/workflows/phase03-dependencies.yml) keeps its filename, credential and concurrency group so existing dispatches keep working.

| Project scope | Direct parent issues | Views |
|---|---|---|
| Campaign | [#25](https://github.com/phongtrieungo/project-crystal-1/issues/25) | [Phase 03](https://github.com/users/phongtrieungo/projects/9/views/3) |
| Platform and release | [#26](https://github.com/phongtrieungo/project-crystal-1/issues/26) | [Phase 04](https://github.com/users/phongtrieungo/projects/9/views/4) |
| Original assets | #120 through #131 | [A01–A12 view index](https://github.com/phongtrieungo/project-crystal-1/wiki/Asset-production) |

The [script](../../tools/phase03_dependencies.py) reads open and completed stories in these 14 views. New direct children enter scope when added to the Project. Parent cards, unrelated items and review issues outside the views stay unchanged. Edit native issue relationships to change dependencies. For example, #117 lists #169 under **Depends on** and #169 lists #117 under **Required by**. Removing the relationship updates both sides. An empty set displays an em dash.

## Operation

Scheduled runs are requested at minutes 13 and 43 of each hour. GitHub may delay them. Manual and scheduled jobs share a concurrency group. Only the main branch of this repository can run the write job. Pull requests exercise synthetic tests without Project credentials.

1. Store a dedicated, expiring classic token with the `project` scope in the repository Actions secret `PHASE03_PROJECT_TOKEN`. All views belong to the same private Project. Keep credentials out of issue bodies, logs and local files. See [GitHub Project authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions).
2. After merge, run `gh workflow run phase03-dependencies.yml --ref main` or wait for the schedule. Verify the **sync** job succeeded and checked 14 views. Compare the story count to the current Project and record the run URL and revision on #173. The original local fallback covers only Phase 03.
3. On failure check token expiry, Project access and the view filters. All views must pass validation before writes begin. An empty view, changed parent filter, missing field, duplicate item, private dependency or incomplete connection stops the plan. If a view was deliberately recreated, review its new ID and update the mapping before retrying. A failed mutation can leave partial updates. Rerun to reconcile remaining differences. Verify read-back before relying on the columns.

## Verification

From the repository root with Python 3 and authenticated GitHub CLI, run these checks.

```sh
python3 -m unittest discover -s tests -p test_phase03_dependencies.py -v
python3 tools/phase03_dependencies.py --all-views
```

The second command is read-only and exits 1 on differences or error. Add `--apply` to reconcile and verify changed cells. Omitting `--all-views` preserves the original Phase 03 CLI scope.

The original comparison visited only parent #25 in a synthetic 14-view fixture. The expanded scope detected three stale cells, fixed them, removed two obsolete references after deleting one edge and wrote zero on repeat. A wrong filter in A12 prevented all writes. On macOS ARM64 the live comparison checked 63 stories across 14 views with zero differences. Live counts change as stories enter or leave the Project. Hosted writes still need the dedicated credential and a successful main run.
