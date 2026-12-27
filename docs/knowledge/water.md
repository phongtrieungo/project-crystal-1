# A03-S03 · River and coast

[Issue #142](https://github.com/phongtrieungo/project-crystal-1/issues/142) · [Natural environments #122](https://github.com/phongtrieungo/project-crystal-1/issues/122) · [Asset contract](../../specs/assets/README.md)

## Sources

Codex for Project Crystal authored the [bank, bridge, pier and current masks](../../art/terrain/water.py), [Compatibility shader](../../art/terrain/water.gdshader), [synthetic travel grid](../../tests/assets/water-grid.json), [Godot replay](../../tests/assets/water_trial.gd) and [verifier](../../tests/assets/verify_water.py). Original geometry, formulas and colors follow the [art guide](../art-direction/hd-2d.md). No random seed, extracted data, outside assets or new dependencies. Keep raw images, masks and timing logs local. This review covers internal use only.

Map a shared 512×448 texture onto 16×14 cells with 32 pixels per unit. Alpha codes 0, 64, 128, 192 and 255 identify fixed art, shadow, surf, river or mouth, and sea respectively. They never control travel. The shader samples a wrapping 32×32 ripple mask in connected UV space. The full setting moves two pixels per presentation tick with optional cross-current sky glints. Reduced advances four pixels every fourth tick, lowers contrast and skips the glint sample. The glints approximate reflected light. No mirrored geometry or screen capture is required.

## Reproduction

Set GODOT to the Godot 4.6.1.stable.official.14d19694e executable on a graphical Apple Silicon Mac. Run with Python 3.15.2 and TMPDIR outside the checkout.

```sh
python3 -B tests/assets/verify_water.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A03-S03 tests/assets/water-report.json
make phase03-travel-check
```

Expect exit 0. The checker covers references only. An unknown origin must exit 1. The native travel test separately checks the core. The synthetic trial compares all 224 cell centers with independently authored tags. Read tags back from mesh positions and compare approaches from (10,9), (12,9) and (11,10) to L at (11,9) after disabling reflections. The bridge and pier are marked = and water is ~.

Inspect the printed output directory. Compare the 32 PNGs per setting at 45° yaw, 40° elevation. Full repeats 16 phases twice. Reduced holds eight phases for four ticks each. For each setting hash the concatenated binary SHA-256 digests of the 32 ordered PNGs. Compare on the same renderer.

| Input | SHA-256 |
| --- | --- |
| Delta RGBA | `254cfcc7b50d759be1b3eb504c5f47a85070839113c4e4da6cca95d65f7a7419` |
| Current RGBA | `8ae84c15326ff26e2182ae198b39b81f3472e5d103584e03857c9bf874dafa54` |
| Full cycle | `597ea25bcad83ee951305f86f33b9f0fac13745c9005241790f587f65e6badd2` |
| Reduced cycle | `4f3c4c0f3c21ad5264362fbf5e8bd4b3c50d0c79db5e32f7c66a4aa1611e5701` |

After captures, measure full, reduced, reduced, full at 832×544 with VSync off. Discard 32 warm-up frames and retain 128 consecutive post-draw intervals per block in run.log. The nearest-rank summary covers 256 intervals per mode. These uncapped editor measurements include CPU and presentation waits. They cannot establish a GPU speedup, a frame budget or packaged performance.

## Regressions

- Offset one sea tile at (8,9) by a phase. An overhead source-scale scan of the central 32-pixel strip detects 70 incorrect ripple samples. Restore the shared shader and require zero differences through the stream, shadow, mouth and sea at every distinct phase. Compare first and wrap frames exactly.
- The first reduced-mode probe missed shaded crests because red rose by only five levels. Green rose by eleven at the same point and clears the six-level threshold. The phase error remains detectable.
- Cover the landing cell. Gold samples fall to zero. Restore the original map and verify 125 samples in the projected marker area throughout both cycles. The pier extends inland to the approach path.

Scope ends at this fixed daylight fixture. Other angles, night, vehicle motion, actual boarding and integration with Chapter 01 remain outside this trial.
