# GW-11 · Lantern Ford visual regression

[Issue #226](https://github.com/phongtrieungo/project-crystal-1/issues/226) · [Workflow contract](../../specs/godot-workflow/README.md) · [Chapter field](chapter-01-field.md) · [Composition](godot-composition.md)

Base `0449d8d794a044afde6bfd5e1c4b9d6c15f9bcce`. The PR linked from #226 identifies the candidate, reviewer, local reference digest and results. This exercise compares the same revision twice. It uses the original prototype art and a synthetic command sequence. It sets no permanent visual standard.

## Prepare and approve a reference

Run in a clean checkout on a graphical Apple Silicon Mac with Python 3, Apple command line tools and GODOT pointing to the official 4.6.1.stable.official.14d19694e editor. Keep the window unobstructed. The [runner](../../tests/godot-workflow/verify_capture.py) reuses GW-02 staging and the real field bridge. Headless import and logic checks cannot supply these frames.

```sh
git rev-parse HEAD
sw_vers -productVersion
"$GODOT" --version
work=$(mktemp -d /private/tmp/gw11.XXXXXXXX) || exit 1
python3 -B tests/godot-workflow/verify_capture.py --godot "$GODOT" --output "$work/ref"
```

Inspect the six PNGs and route.json locally. Check the profile, party outlines, doorway prompt, interior arrival and HUD margins. Record any follower overlap. A reviewer may accept the first set for this repeatability exercise only. Record reviewer, revision, environment, scope, tolerance and the printed SHA-256 before comparison. For a lasting reference or intentional visual change, ask the maintainer to approve a separate candidate after reviewing old and new frames. Keep prior evidence intact. Never refresh a failed comparison in place.

## Repeat and challenge

Set APPROVED to the reviewed digest and REPORT to the decision JSON from the PR.

```sh
python3 -B tests/godot-workflow/verify_capture.py --godot "$GODOT" --output "$work/run" \
  --reference "$work/ref" --approved "$APPROVED"
python3 -B specs/godot-workflow/check.py --case GW-11 "$REPORT"
```

Expect both commands to exit 0. The report checker compares decisions only. Omitting approval with a reference or changing its digest must exit 2 before launching. Keep the same Mac, OS, engine and display settings. The digest pins file contents. It cannot authenticate the reviewer.

The [graphical scene](../../tests/godot-workflow/capture.gd) uses Compatibility, 1280×720, the field’s orthographic camera (size 10.8, 45° yaw, 40° elevation) and fixed 1/60 s updates. Disable live keys. Warm 30 frames, move WWNNWWWWWNN with eight updates per step, settle six frames and interact north. Capture after draw at presentation frames 32, 124 and 136 (ticks 1, 11 and 12). Compare the exact camera transform at each point, four rounded projected actor origins, map, profile, state bytes, event, renderer and device. These origins do not measure individual sole pixels.

Count a pixel if any 8-bit RGB channel differs by more than two levels. Allow at most 92 such pixels across the image and zero in the union of 84×134 party rectangles extending 42 pixels left and 126 up from each anchor. These conservative limits apply only to this fixture. Treat changed conditions as incomparable. Do not widen limits after a failure.

The negative control crops the leader to the top thirteen sprite rows at the warmed doorway. Both profiles must fail there inside the party area even though anchors match. The runner requires a fresh uncropped repeat to pass at all six points. Investigate the first mismatch using the corresponding local images. Keep images and state private, outside Git and uploads. Delete this run’s disposable directory after review. No player slots or installed assets are needed.

## Coverage matrix

| Scenario | Evidence in this fixture | Remaining check |
|---|---|---|
| Village terrain and motion | Rendered mid-step and settled lane | Slopes, borders and continuous motion |
| Water | Incidental canal in the village | Reflections, animation and shoreline traversal |
| Lighting | Fixed field and Hall lighting | Day/night, fog and dynamic shadows |
| Interaction | Door prompt and Hall entry event 3 | NPC dialogue, return and other doors |
| Cave | Uncovered | Occlusion and low-light navigation |
| Battle | Uncovered | Actor order, effects and readability |
| Menu | Field HUD only | Modal focus, text growth and input isolation |
| Resize | One fixed viewport | Aspect changes, scaling and live resize |

For another route define fresh checkpoint IDs, fixtures, semantic oracles, framing and tolerances before recording. Keep [offline package checks](godot-testing.md) separate. This workflow adds no new playable Mac scenario.
