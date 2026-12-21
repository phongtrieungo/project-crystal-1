# Godot workflow acceptance contract v1

[GW-01 #216](https://github.com/phongtrieungo/project-crystal-1/issues/216) · [Phase #215](https://github.com/phongtrieungo/project-crystal-1/issues/215) · [Milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/20) · [All stories](https://github.com/users/phongtrieungo/projects/9/views/18)

**Planning proposal.** GW-01 covers the contract and its local checks. Keep #216 open until the planning PR merges and the maintainer explicitly accepts that revision. Only then may separately assigned stories proceed, subject to their direct blockers. Passing the plan installs no skills and grants no platform, asset, tool or dependency approval.

## Authority and ownership

The [project skill](../../.agents/skills/project-crystal-game-dev/SKILL.md) remains the coordinator. The [review procedure](../../docs/knowledge/review.md), [ADRs](../../docs/adr/README.md) and owning specifications govern the work. Apply ADR-002, 003, 016 and 017 to Godot 4.6.1 Compatibility on Apple Silicon. Typed GDScript presents snapshots and ordered events through the thin native bridge. C owns collision, RNG, turns, rewards and restore validation. Preserve Classic and Enhanced behavior and isolated field saves.

[plan.json](plan.json) records accountable roles, issue numbers, specialist names and direct blockers. [scenarios.json](scenarios.json) records original synthetic inputs and expected decisions independent of future skill implementations. Both use version `godot-workflow/1`. Review the files together when scope changes. Version incompatible changes. The issue owner supplies evidence and the reviewer verifies it at a pinned revision.

| Story | Boundary and handoff |
|---|---|
| GW-01 | Compare the register with #215 and GitHub dependencies. Validate the contract through the public CLI and review the meaning of each pair. |
| GW-02 | Scene ownership, typed input, signal teardown and native intent dispatch. Leave game rules in C. |
| GW-03 | Camera, palette, pixel scale, lighting and occlusion under the [approved art guide](../../docs/art-direction/hd-2d.md). A general sprite workflow may assist with source preparation. It cannot set project scale or grant rights. |
| GW-04 | Distinguish [native and packaged field checks](../../docs/knowledge/chapter-01-field.md) from [rendered motion evidence](../../docs/knowledge/field-motion.md). Document exact commands, fixture provenance, tools and missing coverage. |
| GW-05 | Pose timing, pivots, spacing, mirrored gear and interruptions. Use GW-03 scale and GW-02 events. Check equal outcomes at different playback speeds. |
| GW-06 | Assess objectives, feedback, recovery and pacing against [Chapter 01](../chapter-01/README.md). Escalate proposed story and rules changes to their owners. |
| GW-07 | Own Godot focus, layout and input isolation. General UI guidance can inform hierarchy and contrast. It cannot replace native keyboard checks or change inventory. |
| GW-08 | Compare workload, device and build before diagnosing frame time or memory. Keep experimental findings separate from approved budgets. |
| GW-09 | Music, loops, cues, mixing and offline packaging. Include listening and muted checks. Sound cannot carry the only gameplay signal. |
| GW-10 | Select only relevant specialists. Record missing capabilities, limit claims and avoid recursive loading. Exercise #196, #139, mixed scene and docs-only requests as examples without starting them. |
| GW-11 | Reproduce a village-to-interior route with fixed inputs, time, viewport and camera. Record tolerance and baseline approval before comparison. Track terrain, cave, water, lighting, interaction, battle, menu and resize gaps. Keep captures local. |
| GW-12 | Select checks by affected inputs. Keep one PR comment with three gates and the Mac disposition. For player-facing changes assess visuals and gameplay within verification. Documentation takes scoped checks. Integration gets a fresh full run. |
| GW-13 | Recheck all eight specialists, routing and evidence at one revision. Record missing evidence, risks and the maintainer’s phase decision on #215. |

General sprite and UI guidance is optional. Browser and Phaser guidance applies only to separately assigned web work. No external skill is required to run GW-01. If a needed specialist is absent, continue independent checks and flag the unsupported claim. Do not substitute a headless run for a rendered inspection or an editor run for a packaged test.

## Local interface

Run from the repository root with Python 3 and its standard library. No network, Godot editor, ROM, package installation or Actions run is required.

```sh
python3 -B specs/godot-workflow/check.py --plan
python3 -B specs/godot-workflow/check.py --case GW-01
python3 -B specs/godot-workflow/test_check.py -v
```

The first two commands validate the full plan. Expect 13 stories, 23 edges, eight specialists and 17 pairs. Use `--manifest PATH` or `--scenarios PATH` to test candidate copies against the checked-in v1 files. The checker pins story membership, issue and skill mappings, direct dependencies and required topics. Candidate owner and scenario content must match the reference. Review the reference text itself manually. These checks neither query GitHub nor inspect installed skills.

## Future delivery reports

For each input, ask the relevant contributor to assess the described proposal or evidence. Record the observed decision before comparing with the key. An `accept` input describes sufficient handling of that narrow example. A `reject` input describes a defect that must be caught. A correct rejection passes the comparison. Do not generate observed decisions from the key.

Each pair has two result IDs formed from the case name and the expected branch. A scoped report must contain exactly the selected story’s results. This synthetic example illustrates the format for GW-02.

```json
{
  "version": "godot-workflow/1",
  "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "environment": "synthetic example only",
  "results": {
    "GW-02/scene/accept": {"decision": "accept", "evidence": "Example trace shows one dispatch after re-entry."},
    "GW-02/scene/reject": {"decision": "reject", "evidence": "Example trace shows two callbacks and frontend RNG."}
  }
}
```

```sh
python3 -B specs/godot-workflow/check.py --case GW-02 scene-report.json
python3 -B specs/godot-workflow/check.py --all full-report.json
```

Use the actual 40-character commit, environment and per-input evidence references in a real report. Use `--all` at GW-13 for all 34 decisions, including GW-01 and the exit review. A scoped GW-13 comparison covers just the exit pair. Missing delivery reports fail. The checker exits 0 on match, 1 on invalid data or mismatch and 2 on argument errors. It cannot authenticate evidence, observe play, judge aesthetics or confer acceptance. Review the referenced artifacts, commands, profiles, failure and correction, remaining gaps and PR verdict separately. Keep private inputs and raw captures outside Git.
