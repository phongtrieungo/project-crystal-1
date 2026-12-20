# A01-S02 · Pixel scale and camera trial

[Issue #135](https://github.com/phongtrieungo/project-crystal-1/issues/135) · [Approved guide](../art-direction/hd-2d.md#original-art-guide--a01-s02) · [Asset contract](../../specs/assets/README.md) · [Chapter camera](../../specs/chapter-01/maps.md)

Baseline `9e4336047041fbc59ba31706f928836ad0e32c6c`. The PR linked from #135 records the exact trial revision. Apple M3 Pro, macOS 27.2.1 arm64, Python 3.15.2, Godot 4.6.1.stable.official.14d19694e Compatibility. This is a static visual test outside the game. Neither profile, the C core nor any shipped scene changes.

## Reproduction

Set GODOT to the editor executable as in [Mac setup](tideway-desktop.md#build-and-play-offline). Run on a graphical desktop from the repository root.

```sh
python3 -B tests/assets/verify_style.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A01-S02 tests/assets/scale-report.json
```

The [runner](../../tests/assets/verify_style.py) prints an external temporary directory. Each run writes 12 sheets plus SHA256SUMS. Inspect corrected/40-standard-1x.png and its 2x companion at actual size. Each row repeats back, right, front and left at the gate, shore and battle target. Day is above night. Compare the reduced sheets without contact shadows and both elevation extremes. Each 1104×192 source view renders separately before pairing the rows. The 2× run doubles the viewport and keeps world framing fixed.

## Source inventory and rights review

Codex authored the [editable GDScript fixtures](../../tests/assets/style_trial.gd) for Project Crystal on 2026-12-20. The figure function constructs a courier, scarf and lantern from rectangles. The border function builds the ink and night rim from adjacent opaque pixels. The marker and tile functions draw the cursor, sand and water. The arrange function builds the gate and contact shadows from primitives. Fixed arithmetic supplies every mark. No random seed, imports, external textures, reference art, ROM or downloaded media are used. Source inspection found no third-party art inputs. Captures stay outside Git. This review covers synthetic test use only. Distribution clearance remains with A12.

| SHA-256 input | Digest |
|---|---|
| style_trial.gd | `69ebec2296b6c0990a43a514fbff707e665f8b77e21400e5483dc527e3d881ca` |
| verify_style.py | `0e543ae9cef7d5e0419b596f7df594c227504176639de47a11a6e7ddaf3fae5a` |
| Corrected 40-standard-1x.png | `bc7b5674a8976a04a29e6e25049c9446030ab3cfdb849f14adc312c452c29551` |
| Corrected 40-standard-2x.png | `eb7745eeec2cc183eb174ef99fa99658fbf88674b9b5cc6a0e213d50cd3581b8` |
| Corrected SHA256SUMS for all 12 sheets | `24cee71f405953988db22e6e176706ebb09c6d6ef2f7bb50f22575b2290aedc4` |

## Failure and correction

The first depth trial let a contact shadow cut into the night rim at the soles. At 35° and 1×, pixel (45,95) showed shadow instead of cream. A 0.06-unit view-ray offset restored the edge while leaving the projected foot in place.

The runner also injects a half-source-pixel vertical error into the first walker. The renderer exits 1 at the pivot check, measuring 0.5 display pixels at 1× and 1 at 2×. Removing that error gives exit 0 twice. The checker compares the projected anchor with the snapped target within 0.01 display pixels, then compares every opaque actor and marker pixel with the corresponding texture sample, allowing five levels per RGB channel for renderer rounding. Both runs passed 933,840 comparisons each and produced identical sheet hashes. The count is specific to these silhouettes. Review changes to the fixture and expected count together.

The face and back panel remained distinct at 1×, the shoreline stayed visible beside the feet and the gold marker cleared the lantern. At 2× each checked source pixel covered a 2×2 block. The warm rim kept the dark coat distinct without relying on shadows. The metadata command exited 0 and only verifies record coverage. No dynamic lighting, animation, continuous camera motion, final maps, performance or other devices were tested. Check source-to-pack fidelity in #136, motion in #138 and dressed scenes in #197.
