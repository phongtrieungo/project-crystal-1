# Working in Project Crystal

Read the [project index](README.md), the applicable decision records and the backlog item's acceptance criteria. Inspect the worktree and any closer directory instructions first. Preserve user changes and link to the canonical specification when another document needs it.

Use the [workflow modes](specs/workflow/README.md) to limit extra reading to the affected areas. Use the highest applicable mode and keep required checks in every mode.

Keep planning assignments scoped to specifications, workflow and issue triage. Start discovery or implementation when the maintainer assigns that work and its prerequisites are met. Planning alone does not authorize dependency adoption, production code, tool installation or asset generation. A completed experiment supplies evidence; only a recorded disposition changes an ADR.

For authorized research, identify the input revision, cite the routine or observation, capture the smallest reproducible case and mark confidence. Distinguish upstream claims, observed behavior and intentional enhancements. Use the behavior template to hand results to a core or test contributor. For implementation, tie each change to a backlog ID, put rules in the core, and demonstrate one failing case and the corrected outcome. Presentation contributors consume semantic events. Reviewers verify fixture provenance, determinism, target platforms and profile compatibility.

Keep ROMs, extracted tables, images, dialogue, save states, raw traces and reference checkouts outside the repository. Use synthetic fixtures in public tests. Record commands, revision, environment, results and unresolved failures in handoffs. Update the owning specification and ADR if evidence changes a decision.

Before drafting or implementing a feature issue, complete the [technical-concept compatibility check](docs/knowledge/technical-concept.md#feature-compatibility-check). Record the baseline revision, affected entries and verification in the issue. Consult the [knowledge base](docs/knowledge/README.md) and related open work for other changes. Review the [three gates](docs/knowledge/review.md#review-gates) in one comment on the PR. Include the tested revision, test results, evidence and overall verdict. Do not create a separate review issue.

Before editing files for a GitHub issue, follow the [issue branch workflow](docs/knowledge/review.md#starting-issue-work). Create a dedicated branch from the latest `origin/main` for a new issue, or resume its existing branch.

Add every issue and PR, including drafts, to [Project Crystal](https://github.com/users/phongtrieungo/projects/9). Apply and verify the [tracking fields](docs/knowledge/tracking.md) before handing it off.

For Project Crystal gameplay, presentation, technical discovery or delivery review, use the [project development skill](.agents/skills/project-crystal-game-dev/SKILL.md).

At gameplay, art and frontend handoffs, apply the [Mac playtest guidance](docs/knowledge/review.md#when-to-suggest-a-mac-playtest). Tell the maintainer when a visually coherent scenario is worth playing and how to try it.

For phase planning, triage, implementation and handoff, follow the [phase workflow](docs/knowledge/review.md#phase-work-from-planning-to-handoff). For Phase 01 work, follow the [executable architecture specification](specs/phase-01/README.md). Cite affected scenario IDs in the issue and run the scoped oracle against the delivered adapter before claiming completion.
