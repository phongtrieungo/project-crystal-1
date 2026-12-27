# GW-12 · Reviewing player-facing changes

[Issue #227](https://github.com/phongtrieungo/project-crystal-1/issues/227) · [Review gates](review.md#review-gates) · [Workflow contract](../../specs/godot-workflow/README.md)

Use these assessments **inside Gate 2** when a player can see, hear, control or experience a change to a route, interaction, rule or outcome. Include changes to data and assets even when the scene file is unchanged. For editorial corrections, test-only fixtures and internal refactors with no player impact, state why the assessment is unnecessary. Keep one PR comment per tested revision. Leave Actions disabled.

## Select local evidence

Start with `python3 -B tools/scoped_checks.py --base origin/main` and the [execution procedure](scoped-checks.md). Run from a clean checkout. Record the exact HEAD and base, platform, profiles, engine, input revision and resulting evidence. The selector covers registered commands. Add required manual and graphical checks explicitly.

| Change | Minimum evidence |
|---|---|
| Markdown link only | `git diff --check origin/main HEAD` and open the affected links and anchors. No game launch. |
| Chapter field scene or input | Standard includes `python3 -B tests/chapter-01/verify_field.py` and `python3 -B tests/godot-workflow/verify_scene.py --godot "$GODOT"`. Rerun the affected [rendered route](godot-capture.md) and try the changed controls. Adapt the route when the village fixture misses the changed interaction. |
| Integration or phase exit | Fresh `--mode Strict` suite plus the owning phase checks, relevant rendered scenarios and [offline Mac build and packaged route](godot-testing.md) including `python3 -B tests/chapter-01/verify_field.py --app "$APP"`. At GW-13 include all eight specialists and the full decision report. |

Use the highest [required mode](../../specs/workflow/README.md) for mixed changes, including Strict for unknown scope. Never downgrade a required check. On a new head refresh the report and rerun affected checks. Recheck conflicts when main moves. Invalidate captures on scene, art, shader, import, HUD, camera, viewport, renderer, device, clock or input changes. Recheck native events and the rendered response when controls, rules or fixtures change. Rebuild for export, template or packaged dependency changes. Keep an approved reference for comparison only. A changed test environment needs a newly reviewed reference. Do not relabel prior results as current evidence.

## Assess a route

- **Visual quality.** Inspect a moving and stopped pose, interruption and reduced motion where relevant. Look for clipping at doors, overlap, hidden targets, illegible text and weak contrast at the affected sizes. Describe actual observations, including pre-existing defects. Use [art direction](../art-direction/hd-2d.md) and [motion evidence](field-motion.md).
- **Gameplay experience.** Trace a press, release and repeat through the visible response. Check focus, navigation, recovery, pacing, waits and feedback on success and failure. Can the player identify the next objective and understand the outcome? Separate a [scripted replay](jrpg-design.md) from observed play. For audio check muted feedback as well.
- For each finding give the expected result, observation and evidence or a specific reason it cannot apply. A failed or missing required check means Changes requested. Record the first failing input and retest the correction. A headless pass cannot establish rendered quality. Keep raw materials local.
- [Recommend or defer a Mac playtest](review.md#when-to-suggest-a-mac-playtest) separately from the verdict. Report the package, route and reason or the missing condition and next opportunity.

## Single comment example

Synthetic illustration only. Neither the revision nor the results below describe an actual build.

> **Review of aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa** · synthetic Apple Silicon fixture, Godot 4.6.1 Compatibility, both profiles
>
> **Tests** · `python3 -B tests/chapter-01/verify_field.py` exited 0. `python3 -B tests/godot-workflow/verify_scene.py --godot "$GODOT"` exited 1 after re-entry. Expected one intent and saw two. [Doorway comparison](godot-capture.md) showed a cropped leader in the candidate’s clean run.
>
> 1. **Scope and conflicts — Pass.** Door interaction only. No rules or save changes.
> 2. **Verification — Changes requested.** Walk animation settled and the prompt stayed readable. The roof clipped the leader. One press entered and immediately exited the Hall. Navigation failed, the second transition interrupted pacing and the destination feedback disappeared. Fix listener teardown and framing, then repeat the same route.
> 3. **Workflow and handoff — Pass.** Tracking and evidence linked. Scene owner has the failing input.
>
> **Mac playtest — Defer.** Retry the packaged Hall route after both fixes. **Verdict — Changes requested.**

## Reproduce the workflow test

Base `03e336feb2bc6b05d1e028a3033f50b8c6f5dab9`. Use Python 3 and the report JSON on the PR linked from #227. Run `python3 -B tests/test_draft_pr.py -v` and `python3 -B specs/godot-workflow/check.py --case GW-12 "$REPORT"`. Expect exit 0. The [offline tests](../../tests/test_draft_pr.py) use synthetic reports and an in-memory GitHub. Before the change separate clipping and input failures allowed a Pass preview. Both now block it. Check the successful scene comment, docs scope, stale revision and integration examples separately. The checker validates four decisions. Neither test authenticates screenshots or demonstrates a playable build.
