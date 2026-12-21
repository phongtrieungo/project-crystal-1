# Starting one approved issue locally

[OPT-02 #265](https://github.com/phongtrieungo/project-crystal-1/issues/265) · [Workflow v1](../../specs/workflow/README.md) · [Tracking](tracking.md)

Complete [triage](review.md#triage-and-start-the-next-assigned-issue) first. Confirm the assignment, merged prerequisites, ADRs and existing PRs. Record compatibility on the issue. From a Project Crystal checkout with authenticated GitHub CLI access, fetch origin and preview the selected open story.

```sh
git fetch origin
python3 -B tools/issue_start.py 265
```

Replace 265 with the assigned number. Compare the printed main revision with the triage baseline and inspect the proposed edits. The preview reads Git and GitHub without switching branches or writing tracking data. To opt in, append `--apply` and the printed digest to the Python command. This rechecks the snapshot. Repeat a fresh preview after any change.

- The tool checks type and category, area, open milestone and assignee. Confirm the specific owner and milestone yourself. It rejects incomplete results, private dependencies and prerequisites without a completed closure. A closure cannot establish ADR acceptance.
- Apply adds missing Project Crystal membership, sets In Progress, reconciles Depends on and Required by from GitHub and adds the readiness label. It changes only this story. It leaves native links, other rows and hosted workflows alone.
- The tool reads back tracking before switching branches. It resumes a unique local or fetched remote `codex/<number>-*` branch, including after a title change. Otherwise it creates the issue branch from the checked main SHA. It verifies the branch and tip. Resolve nonstandard PR branches, multiple matches, stale refs and unsafe switches manually. Use a clean checkout for switches. The current issue branch can be inspected with edits present.
- GitHub and Git writes are separate operations. On error inspect the live state, resolve permissions or conflicts and preview again. Completed edits are skipped. There is no automatic rollback, push, PR creation or merge.

## Evidence and limits

On macOS arm64 with Python 3.15.2 and Git 2.54, run from a clean candidate.

```sh
python3 -B specs/workflow/check.py OPT-02
python3 -B tests/test_issue_start.py
python3 -B -m unittest discover -s tests -p test_phase03_dependencies.py
```

The first command checks planning only. The [ten offline tests](../../tests/test_issue_start.py) use synthetic GraphQL responses and disposable Git repositories. An open prerequisite after preview must exit 1 with `Stopped: Unresolved prerequisite` before writes. With completed prerequisites, repeated previews leave state untouched and a second fresh apply performs no duplicate edits. The suite also checks partial access, readback, stale state, metadata, unsafe switches and branch reuse. The eight existing sync tests cover the shared dependency format. Live #265 was previewed only. No token savings or gameplay behavior are inferred.
