---
name: project-crystal-game-dev
description: Plan and triage Project Crystal phase work, develop and test game features, and review technical discoveries and deliveries. Use for gameplay, HD-2D presentation, saves, input, platform checks, and delivery review in the Project Crystal repository.
---

# Project Crystal game development

Work from the repository root. Read `AGENTS.md` and [the knowledge register](../../../docs/knowledge/README.md), then follow the links relevant to the assignment. For GitHub work, read the live issue and related pull requests. Follow the [issue branch workflow](../../../docs/knowledge/review.md#starting-issue-work) before editing. Branch from the latest `origin/main` for a new issue and reuse its existing branch when resuming.

When creating a GitHub issue or PR, follow the [tracking workflow](../../../docs/knowledge/tracking.md). Add every issue and PR, including drafts, to Project Crystal and verify membership. Populate and verify the actual GitHub type where supported, milestone, category and area labels, known ownership, and links. Use the issue and PR templates for acceptance criteria and evidence.

For phase work, use the [phase workflow](../../../docs/knowledge/review.md#phase-work-from-planning-to-handoff) to locate the executable contract, triage dependencies and verify the assigned scenarios. For Phase 01, start with the [assignment sequence](../../../docs/knowledge/review.md#finding-the-next-phase-01-assignment).

At player-facing handoffs, check the [Mac playtest criteria](../../../docs/knowledge/review.md#when-to-suggest-a-mac-playtest). Record the assessment in the PR comment and proactively suggest a playtest in chat when the packaged route and graphics are ready.

## Choose the path for the issue

- **Technical discovery.** Read the [upstream audit plan](../../../research/upstream_audit/plan.md) and [ADRs](../../../docs/adr/README.md). Pin the candidate revision for the experiment and record commands, versions, expected and actual results, and blockers. Treat FF1-recomp and Godot as candidates while their ADRs are proposed. A standalone browser probe and a frontend export support different claims.
- **Game rules and persistent state.** Start from the [product specification](../../../docs/product/specification.md), [system design](../../../docs/architecture/system-design.md), and the applicable [backlog item](../../../backlog/prototype.md). Define the command, state transition and emitted events. Keep rules, RNG, collision and quest state in the core. Check determinism and save compatibility where the change affects either. Specify a rules-profile change explicitly and test the baseline and changed behavior.
- **HD-2D presentation and input.** Read the [art direction](../../../docs/art-direction/hd-2d.md) and the relevant architecture section. Map player input to core commands and render semantic snapshots and events. Check that camera, animation pace and quality settings preserve simulation outcomes. Verify the input methods and readability settings affected by the issue.
- **Delivery review.** Inspect the candidate revision and the linked work issue, knowledge entry and evidence. Use the [three-gate procedure](../../../docs/knowledge/review.md#review-gates). Post one PR comment with the tested revision, actual test results, evidence, all three gate findings and an overall verdict of Pass or Changes requested. Do not create a separate review issue. Recheck affected gates after a correction and comment on the new revision.

Use original content and synthetic fixtures for game features and public tests. Build new characters, dialogue, maps and art for playable examples. Follow the [testing strategy](../../../docs/testing.md) for affected behavior, and report the exact revision, checks run and any missing coverage. Keep a proposed knowledge entry with the change and link it to the work issue, PR review comment and evidence. Record only verified findings as current knowledge after review and merge.
