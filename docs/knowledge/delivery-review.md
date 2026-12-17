# Delivery review workflow record

**Scope.** This process applies to repository deliveries across phases. Review verdicts establish what a particular delivery can claim. The maintenance owner records platform and dependency decisions against the relevant ADR and roadmap criteria. [Review procedure](review.md) · [Validation issue #5](https://github.com/phongtrieungo/project-crystal-1/issues/5)

**Evidence.** The planning tree at `43df0d6` contains documentation. The initial procedure and GitHub review template entered the repository in `807e847`. Issue #5 records the revision and verdicts for the workflow validation. This record covers documentation and issue handling.

## Worked example using browser audit #3

The example uses a hypothetical report where the standalone WASM trace matches native output and the Godot Web export is blocked by an unavailable matching export template. [Browser audit assignment](https://github.com/phongtrieungo/project-crystal-1/issues/3)

| Gate | What the reviewer records |
|---|---|
| 1 · Scope and conflicts | Check Phase 0, ADR-002, ADR-011, and the audit's two browser probes. Confirm the report treats standalone WASM and the integrated export as distinct checks. |
| 2 · Verification | Verify the standalone result against traces from the pinned candidate and the recorded tool and browser versions. Require evidence for the export blocker. The supported claim covers the observed standalone run. Record the integrated probe as blocked and integrated support as unverified. |
| 3 · Workflow and handoff | Record the bounded finding in the knowledge base. Link the report, probe evidence and the work issue and PR. Keep #3 open if its integrated acceptance criteria are unmet, and name an owner to obtain the matching template and rerun input, save and reload. Leave the Godot decision pending on the Phase 0 card. |

In the PR comment, report the standalone test result and blocked export, then give the verdict for the agreed scope. A required but unverified export calls for changes. The blocked probe continues under the work issue, and adoption follows the audit disposition. [Audit plan](../../research/upstream_audit/plan.md) · [ADRs](../adr/README.md)
