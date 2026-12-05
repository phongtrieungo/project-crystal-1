# Project knowledge base

Use this register when scoping work and when a change enters review. Search the affected behavior, component, platform and ADR across this directory, the specifications, and open issues and pull requests. Follow the evidence to the exact revision before relying on a claim.

| Area | Established fact | Evidence and limits |
|---|---|---|
| Planning baseline | The repository contains the product plan, ADRs, architecture, verification strategy and prototype backlog. | [Planning commit](https://github.com/phongtrieungo/project-crystal-1/commit/43df0d6e63a7e8e35dc4322728fe71feedd95824). This establishes documentation only. |
| Game implementation | At the planning baseline there are no implemented gameplay features or verified platform builds. | [Repository tree at baseline](https://github.com/phongtrieungo/project-crystal-1/tree/43df0d6e63a7e8e35dc4322728fe71feedd95824). The [backlog](../../backlog/prototype.md) describes future work. |
| Technical discovery | The FF1-recomp and Godot decisions are pending. Four agent issues define the initial probes. | [Audit criteria](../../research/upstream_audit/plan.md), [ADRs](../adr/README.md), [native build](https://github.com/phongtrieungo/project-crystal-1/issues/1), [replay](https://github.com/phongtrieungo/project-crystal-1/issues/2), [browser](https://github.com/phongtrieungo/project-crystal-1/issues/3), [provenance](https://github.com/phongtrieungo/project-crystal-1/issues/4). |
| Delivery review | Three gates govern acceptance of a delivery. Probe results and roadmap decisions have their own dispositions. | [Workflow record and browser audit example](delivery-review.md). |
| Candidate Apple Silicon build | At the audited revision, the stock aggregate build fails. The SDL-free test tools build, and the core links with a one-line local build adjustment. | [Build evidence for issue #1](../../research/upstream_audit/apple-silicon-build.md). The reference run passed 468 logic checks and 43 scripted scene checks. |
| Candidate headless replay | The ARM64 probe repeated a sampled headless map and battle trace with explicitly equal RNG state. Native SRAM restore did not restore that state. | [Headless replay evidence for issue #2](../../research/upstream_audit/headless-replay.md). The probe uses candidate internals and one route. |
| Candidate browser feasibility | The pinned SDL-free source set linked to Wasm. Chrome matched a native synthetic trace, and a Godot Web export restored a synthetic checkpoint through the JavaScript bridge. | [Browser evidence for issue #3](../../research/upstream_audit/browser-feasibility.md). GDExtension, content ingress and gameplay saves remain unverified. |

## Recording a result

Give each new result a durable file in this directory named for its subsystem and behavior. Add a row above linking to it. Keep the entry in the delivery PR so reviewers see the evidence beside the change. A draft on a branch becomes current only after review and merge. For a discovery-only task, link the report and record the tested candidate revision. An observation can be accepted with a failed experimental result.

| Required field | Record |
|---|---|
| Claim and scope | One observable behavior or finding, its limits, affected rules profile, platform and version. Identify it as implementation, research or process. |
| Traceability | Work issue, review issue, PR or tested commit, owning specification, ADR and roadmap phase. |
| Verification | Test or command, input or cleared fixture, expected and actual result, evidence link, skips and open questions. |
| Compatibility | Earlier records consulted, preserved behavior, intentional changes, migration or retest required. |
| History | Link a superseded record to its successor in both directions. Keep the old evidence available. |

If sources disagree, record both references and the contested field in the review issue. Check the actual revision, reproduce the observation, then correct the record or propose a change to the owning spec or ADR. Keep proposed behavior out of the current register until resolved. Use the [three-gate procedure](review.md) for the decision.
