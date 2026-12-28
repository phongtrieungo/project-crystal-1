# Project knowledge base

Use this register when scoping work and when a change enters review. Search the affected behavior, component, platform and ADR across this directory, the specifications, and open issues and pull requests. Follow the evidence to the exact revision before relying on a claim.

| Area | Established fact | Evidence and limits |
|---|---|---|
| Workflow measurement | OPT-06 compares matched stage counts and separates display bytes from token data. | [Replay method and limits](workflow-metrics.md) |
| Session handoff | OPT-05 refreshes the live issue and checks the original scoped evidence before reuse. | [Local context and limits](handoff.md) |
| Draft delivery | OPT-03 validates a tested revision and separates draft and comment publication. | [Local workflow and retry limits](draft-pr.md) |
| Scoped checks | OPT-04 selects local checks for a committed diff. | [Commands and coverage limits](scoped-checks.md) |
| Issue startup | OPT-02 previews one story and verifies opt-in tracking and branch changes. | [Offline tests and live preview limits](issue-start.md) |
| Workflow modes | OPT-01 selects the highest risk across declared areas. | [Local checks and limits](workflow-modes.md) |
| Planning baseline | The repository contains the product plan, ADRs, architecture, verification strategy and prototype backlog. | [Planning commit](https://github.com/phongtrieungo/project-crystal-1/commit/43df0d6e63a7e8e35dc4322728fe71feedd95824). This establishes documentation only. |
| Game implementation | At the planning baseline there are no implemented gameplay features or verified platform builds. | [Repository tree at baseline](https://github.com/phongtrieungo/project-crystal-1/tree/43df0d6e63a7e8e35dc4322728fe71feedd95824). The [backlog](../../backlog/prototype.md) describes future work. |
| Technical discovery | The FF1-recomp and Godot decisions are pending. Four agent issues define the initial probes. | [Audit criteria](../../research/upstream_audit/plan.md), [ADRs](../adr/README.md), [native build](https://github.com/phongtrieungo/project-crystal-1/issues/1), [replay](https://github.com/phongtrieungo/project-crystal-1/issues/2), [browser](https://github.com/phongtrieungo/project-crystal-1/issues/3), [provenance](https://github.com/phongtrieungo/project-crystal-1/issues/4). |
| Delivery review | One PR comment records test results and the verdict across all three gates. Probe results and roadmap decisions have their own dispositions. | [Workflow record and browser audit example](delivery-review.md). |
| Godot workflow planning | GW-01 checks story dependencies and synthetic decisions. Specialist delivery remains separate. | [Planning checks](godot-workflow.md) |
| Godot scene development | GW-02 exercises listener cleanup, ordered field events and native collision feedback in both profiles. | [Scene test and limits](godot-scene.md) |
| Original terrain | A03-S01 terrain IDs, shared edges and synthetic collision checks | [Ground and shoreline](ground.md) |
| Forest scenery | A03-S02 seeded variations, depth and interaction visibility | [Forest and mountain trial](forest.md) |
| River and coast | A03-S03 flow, landing visibility and reduced motion | [Water trial](water.md) |
| Building exteriors | A04-S01 grid, entrance alignment and roof cutaways | [Exterior kit](exteriors.md) |
| Furnished interiors | A04-S02 room paths, service IDs and separate shop replay | [Interior kit](interiors.md) |
| Playable town | A04-S03 merchant house, keeper reward and river crossing | [Bridge trial](town-route.md) |
| Echo Cave | A05-S01 entrance, stepped passage and Warden visibility | [Cave trial](cave.md) |
| Dungeon props | A05-S02 ruin, temple and restored chest appearances | [Sanctuary trial](sanctuary.md) |
| Dim dungeon route | A05-S03 lava, underground water, bank markers and seal crossing | [Depths replay](depths.md) |
| Dressed chapter maps | CH01-04 terrain, buildings, caves, flag states and party visibility on all eleven field maps | [Chapter 01 field](chapter-01-field.md#ch01-04--dressed-maps) |
| Generated art | A02-S06 origin label, generation record and license reading. No picture is approved. | [Rule and checks](../../specs/assets/generated-art.md) |
| Hero and resident designs | A02-S04 identities, four facings and motion at 40×60 | [Heroes and residents](hero-designs.md) |
| Battle actions | A02-S03 poses for the four Chapter 01 heroes driven by a seeded core fight | [Battle actions](battle-actions.md) |
| Opponents | A06-S01 still designs, three size tiers, ground pivots and target anchors | [Opponents](foe-designs.md) |
| Defensive combat | EC-01 accepted design for hit types, resolution order, limits and paired examples. Nothing is implemented. | [Contract and open questions](../../specs/chapter-01/defense-contract.md) · [Guard](../../specs/chapter-01/guard.md) |
| Playable village | CH01-06 party setup, outfitter, inn, conversations and upgraded saves from New Game to the forest | [Village rules and playtest](chapter-01-village.md) |
| Godot village composition | GW-03 checks gate visibility and sole alignment at two scales by day and night. | [Comparison and limits](godot-composition.md) |
| Godot testing | GW-04 separates native checks, graphical walk trials and packaged field comparisons. | [Commands and coverage](godot-testing.md) |
| Godot animation | GW-05 checks mirrored walks and interrupted cue playback against native battle traces. | [Two-speed comparison](godot-animation.md) |
| JRPG design | GW-06 follows the forest pass from denial through retry and Reedwood entry. | [Route review](jrpg-design.md) |
| Godot UI and UX | GW-07 checks keyboard focus, price fit and modal isolation in two sizes. | [Shop comparison](godot-ui.md) |
| Godot performance | GW-08 separates frame intervals, memory deltas and first-draw timings. | [Matched Lantern Ford runs](godot-performance.md) |
| Godot audio | GW-09 checks village cues and muted parity in a synthetic pack. | [Listening recipe](godot-audio.md) |
| Godot routing | GW-10 keeps issue ownership with the coordinator and selects specialists by acceptance claim. | [Four routing examples](godot-routing.md) |
| Godot capture | GW-11 repeats a village walk, doorway and Hall arrival with a clipped leader control. | [Capture recipe and matrix](godot-capture.md) |
| Godot review | GW-12 adds player experience findings within Gate 2. | [Applicability, local checks and comment](godot-review.md) |
| Godot workflow exit | GW-13 combines fresh specialist checks and all 34 decisions at one revision. | [Prior reviews, evidence and disposition](godot-exit.md) |
| Roadmap navigation | Public phase cards and milestones link the same stories as the private Project views. GitHub issue relationships record prerequisites. | [Asset phase index](https://github.com/phongtrieungo/project-crystal-1/wiki/Asset-production) · [Tracking workflow](tracking.md) · [Documentation work #170](https://github.com/phongtrieungo/project-crystal-1/issues/170). The index describes planned work. See the linked evidence for delivery status. |

Read [technical-concept](technical-concept.md) for verified technical findings and the feature compatibility check.

## Recording a result

Give each new result a durable file in this directory named for its subsystem and behavior. Link technical findings and implementations from [technical-concept](technical-concept.md). Add process records to the table above. Keep the entry in the delivery PR so reviewers see the evidence beside the change. A draft on a branch becomes current only after review and merge. For a discovery-only task, link the report and record the tested candidate revision. An observation can be accepted with a failed experimental result.

| Required field | Record |
|---|---|
| Claim and scope | One observable behavior or finding, its limits, affected rules profile, platform and version. Identify it as implementation, research or process. |
| Traceability | Work issue, PR review comment, PR or tested commit, owning specification, ADR and roadmap phase. |
| Verification | Test or command, input or cleared fixture, expected and actual result, evidence link, skips and open questions. |
| Compatibility | Earlier records consulted, preserved behavior, intentional changes, migration or retest required. |
| History | Link a superseded record to its successor in both directions. Keep the old evidence available. |

If sources disagree, record both references and the contested field in the PR review comment. Check the actual revision, reproduce the observation, then correct the record or propose a change to the owning spec or ADR. Keep proposed behavior out of the current register until resolved. Use the [three-gate procedure](review.md) for the decision.
