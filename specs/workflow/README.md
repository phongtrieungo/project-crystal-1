# Development Workflow Optimization v1

[Roadmap #263](https://github.com/phongtrieungo/project-crystal-1/issues/263) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/22)

## Start with the smallest relevant context

1. Inspect the worktree and applicable instructions. Read the project index, live assignment, blockers, relevant ADRs and owning acceptance criteria. Use the knowledge register to find the affected evidence. Check the current baseline and related open work. Follow [issue startup](../../docs/knowledge/review.md#starting-issue-work) before editing.
2. Name **all** affected areas by behavior, including contract changes in prose. Run the local guide below or use the table. A spelling correction is `docs`. A documented save format change is also `saves`. If unsure include `unknown`. This guide cannot infer omitted areas from a diff.
3. Follow only relevant links and applicable skills. Search headings and symbols before reading long files. Reuse findings at the same revision within the task. Refresh live state at handoff and recheck affected sources when the base, scope or instructions change. Escalate as soon as new risk appears.

```sh
python3 -B specs/workflow/mode.py docs
python3 -B specs/workflow/mode.py presentation art
python3 -B specs/workflow/mode.py docs saves --expect Strict
```

| Highest applicable mode | Areas | Additional context and evidence |
|---|---|---|
| Fast | docs, editorial skill corrections | Changed sections and referenced contracts. Check links, examples and affected assertions. |
| Standard | presentation, art, ordinary gameplay, skill behavior, workflow | Owning specification, affected interfaces and nearest regression evidence. Exercise the changed behavior and adjacent cases. |
| Strict | saves, combat, architecture, ABI, rules, dependencies, missing or unrecognized scope | Trace affected consumers and decisions. Check compatibility and failure recovery across affected profiles and targets. Resolve unknowns before implementation. |

Combine context across areas. Highest risk wins regardless of order. Use `skill` for behavior, `docs` for editorial corrections. Use `abi` for ABI changes. A small diff never justifies a lower mode. When a contract prescribes broader verification, run it in every mode.

**Every mode** retains [tracking](../../docs/knowledge/tracking.md), required skills, [compatibility](../../docs/knowledge/technical-concept.md#feature-compatibility-check), the [definition of done](../../docs/knowledge/review.md#machine-verifiable-definition-of-done) and [all three gates](../../docs/knowledge/review.md#review-gates). Keep one PR comment per tested head with results and verdict. Cite reusable evidence and summarize the first useful failure, correction and remaining gaps. Keep private inputs outside the repository. A mode grants no authorization and changes no ADR.

## Phase checks

Run `python3 -B specs/workflow/check.py` for all contracts or append one ID such as `OPT-01`. The [v1 scenarios](scenarios.json) give direct prerequisites and synthetic expectations. The checker verifies the plan and exercises the local mode interface for OPT-01. A later ID checks its plan only. Run the [OPT-02 CLI tests](../../docs/knowledge/issue-start.md#evidence-and-limits) separately. Its owner must add tests against the delivered interface before claiming implementation. No hosted jobs or private tests are required for the guide.

[Preview and run scoped checks](../../docs/knowledge/scoped-checks.md) for OPT-04. Always compare the selected commands with the issue.

Use the [OPT-03 delivery workflow](../../docs/knowledge/draft-pr.md) and run `python3 -B tests/test_draft_pr.py` for its synthetic publication cases.

For OPT-05, [save and resume a compact session](../../docs/knowledge/handoff.md). Run `python3 -B tests/test_handoff.py` to exercise recovery and invalidation.

For OPT-06, [replay the matched samples](../../docs/knowledge/workflow-metrics.md) and run `python3 -B tests/test_workflow_metrics.py`. For workflow-only tasks outside Phase 01, use `python3 -B tools/workflow_metrics.py context` for the applicable review sections.

| ID | Owner and boundary | Required delivery exercise |
|---|---|---|
| OPT-01 | [#264](https://github.com/phongtrieungo/project-crystal-1/issues/264) · context guide | Check individual, mixed and uncertain scope. Reject a lower expected mode. |
| OPT-02 | [#265](https://github.com/phongtrieungo/project-crystal-1/issues/265) · local tracking | Replay synthetic GitHub state, preview without writes, verify retries, blockers and partial permissions. |
| OPT-03 | [#267](https://github.com/phongtrieungo/project-crystal-1/issues/267) · PR preparation | Consume tracking and scoped reports. Test draft and comment deduplication, stale heads and explicit publication. |
| OPT-04 | [#266](https://github.com/phongtrieungo/project-crystal-1/issues/266) · test selection | Preserve mandatory checks, diagnostics and exit codes. Never report skipped checks as passed. |
| OPT-05 | [#268](https://github.com/phongtrieungo/project-crystal-1/issues/268) · session handoff | Resume a sanitized synthetic task and invalidate stale evidence or blockers. |
| OPT-06 | [#269](https://github.com/phongtrieungo/project-crystal-1/issues/269) · measurement | Compare matched runs by stage and mode. Report proxies separately, regressions and uncertainty. Seek maintainer disposition. |

OPT-02, OPT-04 and OPT-05 depend on this guide. OPT-03 needs tracking and test reports. OPT-06 needs PR preparation and handoffs. No savings have been measured.
