# GW-13 · Godot workflow exit

[Issue #228](https://github.com/phongtrieungo/project-crystal-1/issues/228) · [Phase decision #215](https://github.com/phongtrieungo/project-crystal-1/issues/215) · [Acceptance contract](../../specs/godot-workflow/README.md)

Use a disposable checkout of one committed revision. Record HEAD, base, device, OS, tool versions and template hash. Run the [Strict suite](scoped-checks.md) against the base with the pinned editor. Use the original project fixtures and temporary slots only. Keep captures, audio, exports and reports outside the working tree.

## Recheck the coordinator and eight specialists

Follow the linked procedures at the candidate revision. Historical reviews establish what each story delivered. Collect fresh results for the exit review.

| Procedure | Evidence to inspect | Prior review |
|---|---|---|
| [GW-01](godot-workflow.md) | Match all 23 prerequisites and reject a missing skill. | [#261](https://github.com/phongtrieungo/project-crystal-1/pull/261#issuecomment-7916485391) |
| [GW-02](godot-scene.md) | Compare listener leaks with clean re-entry in both profiles. | [#262](https://github.com/phongtrieungo/project-crystal-1/pull/262#issuecomment-7916807774) |
| [GW-03](godot-composition.md) | Inspect day and night at both scales and challenge the foot anchor. | [#276](https://github.com/phongtrieungo/project-crystal-1/pull/276#issuecomment-7959860976) |
| [GW-04](godot-testing.md) | Separate native and rendered walks from offline Mac saves and event replay. Inject an event mismatch. | [#277](https://github.com/phongtrieungo/project-crystal-1/pull/277#issuecomment-7960202986) |
| [GW-05](godot-animation.md) | Interrupt at two speeds and detect a dropped event. | [#278](https://github.com/phongtrieungo/project-crystal-1/pull/278#issuecomment-7960485305) |
| [GW-06](jrpg-design.md) | Lose the pass, then verify recovery and a single grant. | [#279](https://github.com/phongtrieungo/project-crystal-1/pull/279#issuecomment-7960769431) |
| [GW-07](godot-ui.md) | Inspect small and large shop views and check focus and field isolation. | [#280](https://github.com/phongtrieungo/project-crystal-1/pull/280#issuecomment-7961045830) |
| [GW-08](godot-performance.md) | Compare matched warm samples in isolation. Reject unequal workloads. | [#281](https://github.com/phongtrieungo/project-crystal-1/pull/281#issuecomment-7961336896) |
| [GW-09](godot-audio.md) | Listen to captured loops and returns. Check mute parity and the missing bell. | [#282](https://github.com/phongtrieungo/project-crystal-1/pull/282#issuecomment-7974755928) |
| [GW-10](godot-routing.md) | Trace the four assignments, including missing capability and recursion. Leave #196 and #139 untouched. | [#283](https://github.com/phongtrieungo/project-crystal-1/pull/283#issuecomment-8109913387) |
| [GW-11](godot-capture.md) | Inspect six frames before approving a temporary reference. Repeat and detect a cropped leader. | [#284](https://github.com/phongtrieungo/project-crystal-1/pull/284#issuecomment-8110032776) |
| [GW-12](godot-review.md) | Exercise false passes and compare docs, scene and integration check selection. | [#285](https://github.com/phongtrieungo/project-crystal-1/pull/285#issuecomment-8110171052) |

## Challenge the report

Record decisions for both inputs of every [case](../../specs/godot-workflow/scenarios.json). Separate judgments about hypothetical failures from observed faults. Reference the actual runs in the PR, including the first divergence, recovery and uncovered surfaces. Run from the checkout root with REPORT pointing to the external JSON.

```sh
python3 -B specs/godot-workflow/check.py --plan
python3 -B specs/godot-workflow/test_check.py -v
python3 -B specs/godot-workflow/check.py --all "$REPORT"
```

Require 34 matches. In separate copies remove the package decision GW-04/evidence/accept and invert GW-13/exit/reject. Each must exit 1. Restore the full report and require exit 0. A match checks declared decisions only. Reject mixed revisions or unsupported claims during [review](godot-review.md) even if the checker passes.

Post one review with the three gates, verdict and Mac assessment. Link it from #228 and #215. Carry open risks and their owners onto #215. Require an explicit maintainer decision there and verify the merged tree before closing the phase.
