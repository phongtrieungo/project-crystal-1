# Reviewing a delivery

The human-facing [Project](https://github.com/users/phongtrieungo/projects/9) owns phase outcomes. Repository work issues own agent assignments. Open a repository **Delivery review** issue when an implementation, audit report or process change has evidence ready for review. One review can cover a coherent delivery across multiple work issues. Search for an existing review of the same delivery first and reuse it for revisions.

Use the [tracking workflow](tracking.md) when publishing the work issue, PR and delivery review. Carry the milestone and relevant labels through the handoff.

## Starting issue work

1. Read the current GitHub issue title and number, then fetch `origin`. Before editing, create a dedicated branch from the latest `origin/main`.
2. Name the branch `codex/<issue-number>-<title-slug>`. Use lowercase letters and digits from the title, replace runs of spaces and punctuation with a single hyphen, and trim leading or trailing hyphens. Use `issue` for an empty slug. For example, issue #3 uses `codex/3-test-browser-feasibility-for-the-core-and-godot-frontend`.
3. If a branch or pull request already exists for that issue, resume its branch. Keep the branch name if the issue title changes. Link the source issue in the pull request when handing off the work.

For feature work, check the latest [technical-concept](technical-concept.md#feature-compatibility-check) and record the comparison on the work issue before editing.

## Review gates

The submitter links the work issue, phase card, candidate PR or exact revision, and affected knowledge entries. Describe the proposed knowledge change and its scope. For the first change in an area, name the areas and terms searched and link the nearest baseline. Link each work issue back to the review. Existing Phase 0 issues enter this process when their reports are ready.

For discovery, record the review verdict, each probe's outcome and the maintainer's roadmap decision separately. If an accepted report leaves a work issue's acceptance criteria unmet, keep that work issue open with the blocker and next owner. See the [browser audit example](delivery-review.md).

| Gate | Reviewer's question | Evidence required to pass |
|---|---|---|
| 1 · Scope and conflicts | Does the delivery answer its work issue and respect existing behavior and decisions? | Match the phase, acceptance criteria, applicable specs and ADRs. Verify the feature’s technical-concept comparison against the current baseline. Identify overlapping work, changed contracts and regressions. Resolve conflicts or obtain a recorded decision for an intentional change. |
| 2 · Verification | Does evidence at the candidate revision support every claimed result? | Reproduce or inspect relevant checks against the testing strategy. Record expected and actual results, tested platforms and gaps. Check fixture provenance. An audit reporting a blocked experiment can pass as a truthful report when its agreed deliverable is met. Platform support or adoption still requires its own evidence. |
| 3 · Workflow and handoff | Can a future contributor determine what changed, why, and what comes next? | Review the proposed knowledge entry and any technical-concept changes against the verified scope. Check links to work and evidence, superseded entries, dependent issues, and any necessary ADR or roadmap update. Record who owns remaining work. Phase closure and adoption stay with the maintainer. |

Review gates in order. Record each verdict in an issue comment with gate number, pass or changes requested, reviewer, exact revision, evidence link and reasoning. A reviewer checks the submitter's evidence. The maintainer can act as reviewer on a solo project. The checklist summarizes those comments. An unchecked or failed gate keeps the review open. Link the correction, request a new review, and repeat any gates affected by the change. If main advances in the affected area, refresh the conflict check before acceptance.

After all three pass, apply `ready to merge` under the [tracking rules](tracking.md#review-status-labels). Verify the current head and required checks before merging. After merge, clear the PR label, confirm the entry and evidence on main, link the final revision in the review and close it. If the work produced a verified technical-concept entry, link it on the work issue and apply `technical-concept accepted`. Update the work issue and human phase card with the result or outstanding blockers. These gates and labels are managed manually.
