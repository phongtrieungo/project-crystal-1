# GW-05 · Party movement and interrupted actions

[Issue #220](https://github.com/phongtrieungo/project-crystal-1/issues/220) · [Animation specialist](../../.agents/skills/godot-animation/SKILL.md) · [Workflow contract](../../specs/godot-workflow/README.md) · [Pixel guide](../art-direction/hd-2d.md)

Baseline `def2e0670ef541ce87df181954d23bffe220ad21`. See the PR linked from #220 for the tested revision and report. Use an Apple Silicon graphical desktop with Python 3, Apple command line tools and GODOT set to the official Godot 4.6.1.stable.official.14d19694e executable. Run from the checkout root.

## Reproduce

```sh
python3 -B tests/assets/verify_walk.py --godot "$GODOT"
python3 -B tests/godot-workflow/verify_motion.py --godot "$GODOT" --drop-last
python3 -B tests/godot-workflow/verify_motion.py --godot "$GODOT"
python3 -B specs/godot-workflow/check.py --case GW-05 "$REPORT"
```

Expect exits 0, 1, 0 and 0. Set REPORT to the external JSON from the PR. The last command checks recorded decisions only.

## Read the results

- [#138 walk trial](field-motion.md) uses original indexed strips and both profiles’ native paths. Require the missing east row and (16,47) pivot to fail before the intact 480 poses pass. Inspect the six Compatibility replays for equal trail and facing histories, including the stacked Hall landing. The verifier checks 5,148 interpolated anchors. Discard the printed temporary capture directory after review.
- [Motion probe](../../tests/godot-workflow/verify_motion.py) compares 96 mirrored side pairs across the six base and promoted heroes. This catches inconsistent whole-frame mirroring. It cannot decide whether an item should switch hands.
- For each speed and profile the probe builds on the public [Windward training sequence](../../specs/phase-03/cases.json) with seed 7. It checks all 13 C adapter state hashes and semantic batches against the [independently encoded training expectations](../../tests/phase-03/verify_training.py). Compare hashes within each profile because the profile ID is serialized.
- The [headless Godot probe](../../tests/godot-workflow/motion.gd) consumes the battle tail. It advances an empty 240 ms cast clip for 80 ms of display time, stopping at clip times 80 and 160 ms. The 64×64 frame is represented by geometry only. Its (32,64) pivot must project to the local origin. These are synthetic test timings.
- At tick 6 the charge and hit must stay ordered. At tick 7 the wait must follow. With the injected 2× fault the queue loses the final wait `[24,7,0,0]` after interruption. Require the specific interrupted-events diagnostic. Without injection both speeds retain all three payloads even after advancing the stopped player.

The native adapter finishes before Godot consumes the trace. The comparison covers independent replay and cue retention. Live callbacks into C, rendered battle poses, weapon handedness and packaged Chapter integration remain untested. [#139](https://github.com/phongtrieungo/project-crystal-1/issues/139) owns the battle atlas. [#196](https://github.com/phongtrieungo/project-crystal-1/issues/196) owns field integration.
