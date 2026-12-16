# GitHub issue and pull request tracking

The creating agent sets the GitHub fields as part of publishing. Gather the roadmap milestone, source issue, matching labels and dependencies from the live repository. Search for an existing item before opening another one. Use the templates for the body and set the actual sidebar fields through GitHub CLI, the GitHub API, or the UI.

| Field | Work issue | Pull request | Delivery review issue |
|---|---|---|---|
| Type or classification | Set GitHub Type to **Feature** for new behavior, **Bug** for defects, or **Task** for discovery and maintenance. | Apply the work category label below. | Set GitHub Type to **Task** and apply `delivery review`. |
| Milestone | Use the existing delivery phase. Use **Project operations** for cross-phase maintenance. | Inherit the work issue's milestone. For work requested directly, use the phase that owns delivery or Project operations. | Inherit the reviewed delivery's milestone. |
| Labels | Apply a work category and the affected areas. | Carry over relevant category and area labels. Add `documentation` or `accessibility` when the diff warrants them. | Apply relevant category and area labels from the reviewed work. |
| Ownership | Set an assignee when the owner is known and authorized. Record confirmed dependencies in GitHub. | Set the known owner and request review from a designated reviewer. | Use the designated review owner when known. |
| Links | Include the roadmap card or milestone, backlog/specification, related work and compatibility evidence. | Link the work issue, any existing delivery review, and test evidence. | Link work issues, PR, exact revision and technical evidence. |

Add a scheduled work issue to the Project when it needs its own status, and link it from the matching phase card when relevant. Link the PR and delivery review from that issue. Add these to the Project as separate items when their status needs to be tracked separately. Keep phase outcomes on the roadmap cards.

## Labels

- Reuse `enhancement` for features, `bug` for fixes, `discovery` for technical probes, and `maintenance` for upkeep. Use `task` for other engineering work.
- Use `delivery review` on three-gate review issues.
- Apply the smallest relevant set of `area: core`, `area: presentation`, `area: saves`, `area: platform`, `area: web`, `area: provenance`, and `area: workflow`.
- Use existing supplemental labels such as `documentation` and `accessibility` when applicable. Reuse an existing label before creating one for a recurring area the current set cannot describe.

### Implementation readiness

Apply `ready for implementation` to a work issue after its [triage check](review.md#triage-and-start-the-next-assigned-issue) confirms that the merged contract, ADR, dependencies and inputs permit the work. Set its Project status to **In Progress** when implementation starts. Remove the label when the issue becomes blocked again or closes.

### Review status labels

| Label | Where | Apply when |
|---|---|---|
| `ready to merge` | Open, non-draft PR | All three gate verdicts pass for the current head and relevant baseline, and required GitHub checks pass. Link the review on the PR. Clear the label when the head changes, the relevant baseline changes, a review is withdrawn, or the PR closes. |
| `technical-concept accepted` | Work issue | The verified result is on main and linked from technical-concept. Link the claim and final revision on the issue. The label applies to that evidence. The issue can remain open for unmet criteria, and dependency adoption still requires the maintainer's decision. |

Apply these labels at review and publication. Keep the gate verdicts and the merged knowledge entries as the evidence. A status label on its own does not authorize a merge or establish a verified claim. Follow the [review procedure](review.md#review-gates) when either status changes.

## Publish and verify

Write an issue body with the outcome, scope, dependencies, and observable acceptance criteria. Include technical-concept evidence for features and reproduction details for bugs. A PR body should state the change, why it was needed, the exact test results and any remaining risks. Use `Refs #N` while work is partial or its closure depends on the delivery review. Use a closing keyword only when merging is meant to close that issue.

Pass `--type` to `gh issue create` or `gh issue edit`. Pass the exact `--milestone` name and applicable `--label` values to `gh issue create` or `gh pr create`. Use a body file for the filled-in template. After creation, read the issue or PR back and confirm type where supported, milestone, labels, links and any ownership or Project fields you set. If creation succeeded with partial metadata, edit that item in place. [GitHub Project](https://github.com/users/phongtrieungo/projects/9) · [Milestones](https://github.com/phongtrieungo/project-crystal-1/milestones) · [Review procedure](review.md)

See [Project dependency sync for Phase 03, Phase 04 and A01–A12](phase03-dependencies.md) for the Project columns, hosted schedule, credential setup and cutover checks.
