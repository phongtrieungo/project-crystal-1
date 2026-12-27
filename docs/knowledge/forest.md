# A03-S02 · Forest and mountain trial

[Issue #141](https://github.com/phongtrieungo/project-crystal-1/issues/141) · [Natural environments #122](https://github.com/phongtrieungo/project-crystal-1/issues/122) · [Asset contract](../../specs/assets/README.md)

## Sources

Codex for Project Crystal authored the [indexed scenery, palettes and placement](../../art/terrain/forest.py), [synthetic route and sockets](../../tests/assets/forest-grid.json), [Godot replay](../../tests/assets/forest_trial.gd) and [verifier](../../tests/assets/verify_forest.py). The shapes and colors are original. The only reused art is the project's [Ranger](role-designs.md) and [ground](ground.md). No external media, extracted data, new tools or distribution clearance. Keep generated packs and captures outside Git.

The [offline exporter](asset-pack.md) builds three variants each of tree (64×80), bush (32×24), rock (36×28) and mountain (112×100), plus a fixed bell (20×36). Two palettes yield 26 bottom-centered sprites. Use nearest sampling at 32 pixels per unit, 45° yaw and 40° elevation. Anchor each billboard to the midpoint of the ground mesh diagonal. Draw increasing X + Z toward the viewer, with actors last at equal depth.

Reserve solid sockets before selecting art. Check foreground bounds against the bell and every Ranger stop. Try a bush when a tree would obscure either. Reject an unsafe socket if no choice fits. Use the first four SHA-256 bytes of `grove/1/seed/kind/x/z` as a big-endian index modulo the variant count. No gameplay state or random stream enters the selection.

## Reproduction

Use Python 3.15.2 and set GODOT to the Godot 4.6.1.stable.official.14d19694e executable on Apple Silicon. Use a temporary directory outside the checkout. The verifier prints its output path.

```sh
python3 -B tests/assets/verify_forest.py --godot "$GODOT"
python3 -B tests/assets/verify_ground.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A03-S02 tests/assets/forest-report.json
python3 -B tests/assets/verify_pack.py
python3 -B tests/chapter-01/verify_field.py
```

Expect exit 0. The report checks metadata only. An unknown origin must exit 1. Compare each seed twice, including four final PNGs per run on the same Compatibility renderer. Check all 288 collision marks and 448 directed edges against the authored map. Walk 18 stops by day and night at 1× and 2×. Compare every opaque Ranger and bell pixel with a tolerance of five levels per RGB channel for dark sRGB rounding as in [A01-S02](asset-scale.md).

| SHA-256 input | Digest |
| --- | --- |
| Grove source | `0cd8e3b3d5a836e622082fd0b324e357a0906999f9a7fd82f6397abafa8722d6` |
| Grove pack v1 | `f7d6ea0061d28eb6de9900ee8bd9c24e8f284432e2c6e69c47c4aad26c375b48` |
| Layout 17 | `e9c012cbf1f355b03865b27522202dfc2a982e58780095b97abd3ad366a45546` |
| Layout 73 | `ba0a6e930a10ad9f09e9b79dd657f1330d28bb72adaf022011109f88f787c741` |

## Regressions

Force an alder at (15,4) before each replay. The first frame loses 275 bell pixels at 1× and 1100 at 2×. Remove the forced canopy and retain low foliage there. The bell stays at (14,3) and is reachable from (13,3). Ten substitutions retain all 58 solid sockets. The corrected replay must lose zero actor or bell pixels.

This trial checks static stops and projected metadata. It leaves moving followers, other angles, continuous motion, input, actual bell activation and Chapter 01 integration unverified. The separate native field test covers gameplay rules.
