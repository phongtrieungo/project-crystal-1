# GW-10 · Selecting specialists

[Issue #225](https://github.com/phongtrieungo/project-crystal-1/issues/225) · [Coordinator](../../.agents/skills/project-crystal-game-dev/SKILL.md#route-by-the-requested-outcome) · [Scenario pairs](../../specs/godot-workflow/scenarios.json)

Baseline `dfe1fb6fea047a51f99025494ef49ad47e8d3251`. The PR linked from #225 records the tested revision, environment and report. These are read-only assignment examples. The coordinator retains triage, compatibility, tracking and the three-gate PR review throughout.

## Walkthrough

First verify the three P0 capabilities separately. Scene lifecycle selects godot-game-dev, composition selects godot-hd2d-art and rendered evidence selects godot-game-testing. Then read each request and identify the claims before consulting the table.

| Request | Selected capabilities and limits | Reject |
|---|---|---|
| [#196](https://github.com/phongtrieungo/project-crystal-1/issues/196) party integration with motion specialist unavailable | Scene integrates the actors. Testing checks rendered facing, feet and silhouettes at both motion settings. Record missing godot-animation and leave pose timing and missing-frame review with the animator. When available add motion once. | Crediting an absent animator |
| [#139](https://github.com/phongtrieungo/project-crystal-1/issues/139) battle atlas | Motion checks clips and pivots. Art checks scale and gear anchors. Testing compares seeded order, turns and RNG at both speeds. Return evidence to the coordinator. | Re-entering the coordinator to load motion again or bypassing review |
| Adjust lighting so the menu stays legible | Art checks light and contrast, UI checks focus visibility and testing verifies the rendered result. No scene wiring, progression, combat or audio work. | Loading every specialist or changing rules |
| Repair a broken documentation link | Coordinator checks the local target and anchor. No specialist or export. | Requiring a device build or all eight skills |

For an optional fallback exercise, assume sprite-pipeline and game-ui-frontend are unavailable. Report the missing helpers if requested. Keep the approved art guide and native Godot UI checks. No source preparation or general UI review can be credited to those helpers.

## Reproduce

Run from a clean checkout with Python 3. Set REPORT to the external JSON from the PR.

```sh
python3 -B tests/godot-workflow/verify_routing.py -v
python3 -B specs/godot-workflow/check.py --case GW-10 "$REPORT"
```

Expect seven tests and eight matching decisions, both exit 0. The [fixture](../../tests/godot-workflow/verify_routing.py) maps manually classified requests through the actual coordinator links, checks local availability and compares against GW-01 ownership. It simulates missing animation without removing files. Injected traces must fail on workflow bypass, recursion, excessive loading and unreported gaps. The original coordinator had no capability table. Adding the table and allowing digits in the fixture’s skill names restored all eight mappings.

The fixture checks selections and synthetic traces. It cannot observe automatic agent invocation, judge the classification or establish gameplay quality. Review the walkthrough separately. GW-13 must recheck all eight specialists and their evidence together at the exit revision. No Mac playtest is due for this workflow change.
