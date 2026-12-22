# GW-03 · Village gate composition

[Issue #218](https://github.com/phongtrieungo/project-crystal-1/issues/218) · [Specialist](../../.agents/skills/godot-hd2d-art/SKILL.md) · [Contract](../../specs/godot-workflow/README.md) · [Original trial and rights](asset-scale.md)

Baseline `3ee842a86b2c9c927351d8bfe098a57889cb84ed`. See the PR review linked from #218 for the tested revision and report. Use the Apple Silicon Godot 4.6.1.stable.official.14d19694e editor on a graphical desktop. This run used Compatibility on Apple M3 Pro, macOS 27.3 and Python 3.15.2.

```sh
python3 -B tests/assets/verify_style.py --godot "$GODOT"
python3 -B specs/godot-workflow/check.py --case GW-03 "$REPORT"
```

Set GODOT to the editor executable and REPORT to the external JSON copied from the PR. The first command runs the [synthetic trial](../../tests/assets/style_trial.gd) and prints an external capture directory. The second checks the two recorded decisions. It cannot see the images.

## Comparison

Inspect the first four figures in corrected/40-standard-1x.png, 40-standard-2x.png and the corresponding reduced sheets at actual size. Read daylight above night. Hold yaw at 45° and elevation at 40°. Compare a 32×48 walker on a one-unit 32×32 tile against the [art guide](../art-direction/hd-2d.md).

- **Reject.** The runner adds half a source pixel to the first figure’s vertical offset. The sole missed by 0.5 display pixels at 1× and 1 at 2×. The negative run recorded 12,042 failures. Separately, the [written negative case](../../specs/godot-workflow/scenarios.json) describes two pixels at 2× and a roof hiding the hero at night. Either defect fails even with daylight approval. The injected test exercises drift only.
- **Accept.** Removing the extra offset restores the projected, source-rounded foot anchor. At both scales and both times of day the beam clears the cap, the posts frame the opening and the soles remain visible with and without contact shadows. The warm rim separates the back-facing figure from the cool floor. Each corrected run passed 933,840 pixel checks across all trial angles. Both manifests hashed to `24cee71f405953988db22e6e176706ebb09c6d6ef2f7bb50f22575b2290aedc4` locally.

The reference uses unshaded palette changes and simple shadow geometry. Compatibility permits small color rounding differences in this test (5/255 per channel). Review dynamic lights, shaders, moving occluders and complete [Chapter scenes](../../specs/chapter-01/README.md) separately. No profile, gameplay, save, packaged build or production asset changes.
