---
name: godot-hd2d-art
description: Compose or review Project Crystal HD-2D village views in Godot Compatibility. Use for camera framing, pixel alignment, lighting, shaders, shadows and occlusion. Leave sprite authoring, animation timing and scene lifecycle to their owners.
---

# Review a village view

Follow the [project workflow](../project-crystal-game-dev/SKILL.md) and [art guide](../../../docs/art-direction/hd-2d.md). Work from the repository root. Use the original gate trial for calibration. For a Chapter scene, identify the [staged field](../../../tools/build_tideway.py) and check the [map contract](../../../specs/chapter-01/maps.md) separately. Keep terrain, collision, triggers and actor positions from the core intact.

## Lock the comparison

- Fix the orthographic camera at 45° yaw and 40° elevation. Set its vertical size to the source viewport height divided by 32. Double viewport dimensions for 2× while holding camera and world framing fixed. Expect a foreshortened ground tile.
- Map a 32×32 tile to one world unit. Use a 32×48 camera-facing Sprite3D with soles at (16,48), nearest sampling, `pixel_size = 1.0 / 32.0`, alpha cut discard and depth testing. Start with the [trial material and offsets](../../../tests/assets/style_trial.gd).
- Project the tile foot to display coordinates. Compare the rendered bottom center against `round(projected / scale) * scale`. Apply the rounding delta to the sprite offset in source pixels, reversing screen Y. A one-source-pixel error becomes two display pixels at 2×. Check the actual sole edge too.
- Hold the pose and camera fixed while switching day to night. Start unshaded with fog, bloom and depth blur off. Preserve the dark ink contour and warm night rim. Keep the brightest accents on interaction cues. Compare with contact shadows disabled.

## Isolate the loss of readability

Inspect the gate opening, both posts, cap, facing cue and feet at actual size. Reject a hidden hero even when the projected pivot passes. If a roof crosses the silhouette, shorten the visual overhang or cut away the obstructing face, then check adjacent approach tiles and foreground walls for unintended visibility. Keep depth testing on. For clipping confined to a contact shadow, test the trial’s 0.06-unit view-ray bias and recheck walls.

For a proposed light or shader, compare one change at a time against the unshaded pass in Compatibility. Keep sprite UVs on the source grid. If a tint merges ink into the doorway or softens the rim, isolate it to the surroundings and retest with the effect disabled. Preserve an intelligible fallback. Record unsupported effects and avoid relying on a different renderer’s result.

## Make the decision

Run the [GW-03 comparison](../../../docs/knowledge/godot-composition.md) on a graphical Apple Silicon desktop. Require both scales by day and night. Request missing views if only daylight is available. Reject the [GW-03 roof and two-pixel drift case](../../../specs/godot-workflow/scenarios.json) on either defect. Record the first failure, correction, repeated result, camera, renderer and remaining limits. Separate observed captures from hypothetical cases. Return findings to the project reviewer. Static sheets cannot establish movement, gameplay parity or packaged performance.
