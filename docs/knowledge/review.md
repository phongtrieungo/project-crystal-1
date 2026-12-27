# Reviewing a delivery

Add every issue and PR, including drafts, to [Project Crystal](https://github.com/users/phongtrieungo/projects/9) and verify the [tracking fields](tracking.md). Keep phase outcomes on roadmap cards and assignments on work issues.

Review each PR in a single comment with test results and a verdict for the exact head revision. Do not create a separate review issue. Existing reviews retain their history. For work delivered without a PR, record the results and verdict on the original work issue.

## Phase work from planning to handoff

1. **Establish the contract.** Read the live phase card, milestone, backlog acceptance criteria, applicable ADRs and [technical baseline](technical-concept.md#feature-compatibility-check) at the latest `origin/main`. Search existing specifications, issues and PRs. Reuse the owning specification. If a phase lacks executable acceptance criteria, prepare them in a planning PR before splitting implementation work. Define each boundary and its owner, domain invariants, versioned machine-readable inputs and expected results, stable scenario IDs and a command that fails on a mismatch. Derive expected results from the specification independently of the implementation. Identify the synthetic and private checks separately.
2. **Triage the whole phase.** Map each exit criterion to a new or existing work issue. For each issue record the backlog ID, baseline SHA, affected findings and ADRs, specification revision, scenario IDs, command, expected result and exclusions. Include required checks outside the oracle. Set the parent phase card, milestone, Project fields and actual dependency links under the [tracking workflow](tracking.md). Record whether the scope is ready for assignment or blocked, with the outstanding decision or evidence and its owner. Issues may be scoped against a proposed specification while its review remains an explicit blocker.
3. **Pick up authorized work.** Read the live blockers and merged specification before starting an assigned implementation issue. Check that the recorded ADR permits the planned approach. A closed discovery issue or a Project status alone cannot supply that decision. If blocked, record what would unblock the issue and leave implementation pending. Otherwise follow [Starting issue work](#starting-issue-work).
4. **Verify the delivery.** Apply the [machine-verifiable definition of done](#machine-verifiable-definition-of-done) to the delivered component. Record a failing case and its corrected outcome, exact SHA, commands, environment and fixture provenance. Run the additional checks assigned to the issue. A checker self-test verifies the checker alone. If actual and expected behavior disagree, reproduce the difference and fix the implementation or seek review of a justified contract change. Keep missing private evidence visible and publish only sanitized outcomes.
5. **Hand off reviewed evidence.** Link the proposed knowledge entry and post the [three-gate review](#review-gates) on the PR. After merge, link the verified claim and final revision on the issue. Update dependencies and the phase card with remaining gaps and the next eligible work. For phase exit, run the full definition of done at one candidate revision. The maintainer records the phase disposition.

### When to suggest a Mac playtest

At a gameplay, art or presentation handoff, check whether the Mac build offers a new experience worth playing. Revisit this when separate changes come together. Recommend a playtest to the maintainer in chat once the same build meets both conditions.

- **A complete scenario.** Launch the packaged app on Apple Silicon. Using normal controls, follow a goal communicated in the game, make a meaningful choice or overcome an obstacle, and reach a visible result. Confirm the player can continue or restart. For example, take a request from the Keeper, win the encounter, unlock the crossing and walk across. A headless pass or a scripted first attack alone leaves the outcome unverified.
- **Readable, cohesive graphics.** Inspect the actual route and its key interactions at normal window size against the [art direction](../art-direction/hd-2d.md). Characters, destinations, obstacles, active actors, targets and outcomes should be easy to distinguish. Check HUD contrast, camera occlusion and motion in the relevant lighting and settings. Rough assets are fine where they support the intended look and feedback. Wait if missing art or debug displays obscure what the player should do.

Record the build revision, route, observed outcome and visual evidence in the existing PR review comment. If either condition is missing, note the specific gap and the next opportunity to check it. Keep this recommendation separate from the technical verdict. A core change can pass review while the playable route is still under construction.

When ready, lead the handoff with **Worth playtesting on Mac**. Link the tested app or provide its launch command, describe what changed, give the starting point, controls, goal, expected finish and estimated time, and ask one focused feedback question. Flag known rough edges. Keep machine paths in the local handoff and use sanitized evidence on GitHub. Suggest the same route again only after a meaningful change or a fix to a reported problem.

### Finding the next Phase 01 assignment

Start at [phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23) for live status and use the [Phase 01 contract](../../specs/phase-01/README.md) for expected behavior. Check [specification review #28](https://github.com/phongtrieungo/project-crystal-1/issues/28) and the [current ADR-001 disposition](../adr/README.md#adr-001--reuse-ff1-recomp-conditionally), recorded in [#40](https://github.com/phongtrieungo/project-crystal-1/issues/40). Start with [the headless API in #30](https://github.com/phongtrieungo/project-crystal-1/issues/30) once the disposition is on main. Follow the linked dependencies through replay, checkpoint recovery and import to [phase verification #34](https://github.com/phongtrieungo/project-crystal-1/issues/34). Check the live issues again on each handoff.

### Triage and start the next assigned issue

1. Check the live issue, its GitHub dependency links, and the latest `origin/main`. Verify that the dependency's delivery is on main, the merged contract and ADR permit the scope, and any separate inputs for the assigned scenarios are available. Check open issues and PRs for overlap. Record the baseline SHA, compatibility findings, scenario IDs, verification commands and exclusions on the issue.
2. If the issue is blocked, record the missing decision or evidence and its owner. If it is ready, apply `ready for implementation`. Move its Project card to **In Progress** when implementation starts. The label records the triage result. Project status records execution.
3. Start from the issue branch described below. Reuse existing behavior that already meets the scenario and implement the remaining acceptance criteria. Run the [machine-verifiable definition of done](#machine-verifiable-definition-of-done), then open a PR with the exact revision, evidence and proposed knowledge entry. Post the test results and verdict in a [PR comment](#review-gates).
4. After merge, verify the result on main, remove `ready for implementation`, and record the completed delivery and next eligible assignment on the phase card. Triage that next issue again against the new baseline when it is assigned.

## Machine-verifiable definition of done

At triage, turn each in-scope acceptance criterion into a check with a fixture, the command or normal user entry point, and an observable expected result. Use the existing adapter, native client or other delivered interface. Derive the expectation from the owning specification. Cover a realistic regression that would make the check fail and keep private acceptance separate.

Before review, run the scoped checks against a clean candidate revision. Make the runnable check exit nonzero when any required assertion fails. For a negative test, assert the expected failure code and first useful diagnostic, then rerun the unmodified path. A compile, a checker self-test and a manual observation can supplement this evidence. Identify which behavior each actually verifies.

Link the report in the PR and its review comment. Record the exact revision, environment, scenario IDs, fixture provenance, commands, expected and actual results, exit codes, and sanitized stdout and stderr or a durable artifact. Mark skipped or blocked checks explicitly. At Gate 2, the reviewer checks that the evidence matches the candidate and the acceptance criteria, and reruns or inspects it. A successful run supplies evidence for review.

For example, [#31 canonical replay](canonical-replay.md#machine-verifiable-definition-of-done) builds the native library and client in a temporary directory, drives the adapter with the original synthetic fixture, checks a replay divergence and emits JSON evidence. For the next issue, use the same pattern with its own scoped scenarios and negative case. This follows PStack’s practice of exercising the delivered interface and retaining reproducible evidence. [PStack verification guidance](https://github.com/Cloeille/pstack/blob/main/docs/guide/06-verify-and-ship.md#verify-the-feature-in-the-running-app)

## Starting issue work

1. Read the current GitHub issue title and number, then fetch `origin`. Before editing, create a dedicated branch from the latest `origin/main`.
2. Name the branch `codex/<issue-number>-<title-slug>`. Use lowercase letters and digits from the title, replace runs of spaces and punctuation with a single hyphen, and trim leading or trailing hyphens. Use `issue` for an empty slug. For example, issue #3 uses `codex/3-test-browser-feasibility-for-the-core-and-godot-frontend`.
3. If a branch or pull request already exists for that issue, resume its branch. Keep the branch name if the issue title changes. Link the source issue in the pull request when handing off the work.

For feature work, check the latest [technical-concept](technical-concept.md#feature-compatibility-check) and record the comparison on the work issue before editing.

## Review gates

The submitter links the work issue, phase card, candidate PR or exact revision, and affected knowledge entries. Describe the proposed knowledge change and its scope. For the first change in an area, name the areas and terms searched and link the nearest baseline. Link each work issue back to the PR comment. Existing Phase 0 issues enter this process when their reports are ready.

For discovery, record the review verdict, each probe's outcome and the maintainer's roadmap decision separately. If an accepted report leaves a work issue's acceptance criteria unmet, keep that work issue open with the blocker and next owner. See the [browser audit example](delivery-review.md).

| Gate | Reviewer's question | Evidence required to pass |
|---|---|---|
| 1 · Scope and conflicts | Does the delivery answer its work issue and respect existing behavior and decisions? | Match the phase, acceptance criteria, applicable specs and ADRs. Verify the feature’s technical-concept comparison against the current baseline. Identify overlapping work, changed contracts and regressions. Resolve conflicts or obtain a recorded decision for an intentional change. |
| 2 · Verification | Does evidence at the candidate revision support every claimed result? | Reproduce or inspect relevant checks against the testing strategy. Record expected and actual results, tested platforms and gaps. Check fixture provenance. An audit reporting a blocked experiment can pass as a truthful report when its agreed deliverable is met. Platform support or adoption still requires its own evidence. |
| 3 · Workflow and handoff | Can a future contributor determine what changed, why, and what comes next? | Review the proposed knowledge entry and any technical-concept changes against the verified scope. Check links to work and evidence, superseded entries, dependent issues, and any necessary ADR or roadmap update. Record who owns remaining work. Phase closure and adoption stay with the maintainer. |

Review the gates in order and post one comment on the PR for each reviewed revision. Include the actual test results and an explicit verdict. Use `gh pr comment "$PR_URL" --body-file "$REVIEW_FILE"` or the PR conversation. Verify the posted comment and retain its permalink. The maintainer can review on a solo project.

For observable changes, apply the [player-facing assessment and local check selection](godot-review.md) inside Gate 2. Include visual quality and gameplay experience in the same PR comment. Explain exclusions.

```markdown
### Review of <full head SHA> by <reviewer>

**Test results**
- <command or check> on <environment> — <expected and actual result, exit status>
- <failed, skipped or blocked checks, impact and evidence link>

**Player experience** — <animation, clipping, readability, input response, navigation, pacing and feedback, or explain why unaffected>

**Mac playtest** — <For player-facing work, recommend or defer with the route, evidence and reason.>

**Review gates**
1. Scope and conflicts — <pass or changes requested, reason>
2. Verification — <pass or changes requested, reason>
3. Workflow and handoff — <pass or changes requested, reason>

**Verdict** — <Pass or Changes requested>. <Required fixes or remaining limits>
```

A pass requires all three gates and evidence for every required check. Record local results when CI is disabled. Identify any missing required evidence and request changes. After a fix or head change, verify the new revision, rerun affected checks and post an updated comment. Refresh the conflict check if main advances in the affected area.

Apply `ready to merge` only under the [tracking rules](tracking.md#review-status-labels). Verify the current head and required checks before merging. After merge, clear the PR label, confirm the entry and evidence on main, and link the final revision and review comment from the work issue. For a verified technical-concept entry, link the claim and apply `technical-concept accepted`. Update the phase card with the result or outstanding blockers.
