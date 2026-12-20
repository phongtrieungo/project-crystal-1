# A02-S02 · Party and town movement

[Story #138](https://github.com/phongtrieungo/project-crystal-1/issues/138) · [Approved designs](role-designs.md) · [Pixel guide](../art-direction/hd-2d.md#original-art-guide--a01-s02) · [Pack format](asset-pack.md)

## Sources

Codex authored the [indexed strips](../../art/roles/walk.py) for Project Crystal using [the original role drawings](../../art/roles/roster.py) merged at `1cd9e55edf1a005333d37674375e08431992405d`. Reuse the six base and six promoted palettes. The three additional townspeople have distinct silhouettes and palettes. The keeper wears a peaked cap and beard, the vendor has a bun and an apron, and the villager wears a straw hat with a crossbody bag. These roles supply reusable art for later casting.

All frames use deterministic integer drawing operations. No random seed, external art, private media or downloaded dependencies. Source review covers original local test use. Keep exports, captures and temporary replay data outside Git. A12 owns distribution review.

## Clip layout

Open `walk.pack` with the A01 loader. Look up `walk.<role>.base`, `walk.<role>.promoted`, `walk.keeper.town`, `walk.vendor.town` or `walk.villager.town`. Each 256×192 RGBA atlas has four rows ordered south, west, north and east. Map core NESW to rows 2, 3, 0, 1. Read frame metadata in row-major order. Every cell is 32×48 with the source pivot at (16,48). Use nearest sampling.

| Zero-based columns | Use | Cadence |
|---|---|---|
| 0–1 | Rest, then blink or dip | 1440 and 120 ms |
| 2–5 | Contact, pass, opposite contact, pass | 80 ms each, one cycle per 320 ms trial step |
| 6–7 | Shoulder lead on the old facing and settle on the new one | 60 ms each per quarter turn |

The long idle hold keeps blinks occasional. The short preview sheet sequence compresses the hold for inspection. A reversal passes through one adjacent facing. Use the committed destination and trail for each step. Infer follower headings from each position delta and retain the last heading on a stationary tile. At a map change snap the party to the native landing and facing. The sorted depth key in the trial is eight times the rounded foot y plus a fixed party priority. The leader wins equal-depth ties. This ordering affects drawing only.

## Reproduce and inspect

Use Apple command line tools, Python 3 and the [pinned Godot editor](tideway-desktop.md#build-and-play-offline). Run from the repository root.

```sh
python3 -B tests/assets/verify_walk.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A02-S02 tests/assets/walk-report.json
make phase02-party-check
python3 -B tests/chapter-01/verify_field.py
```

The [verifier](../../tests/assets/verify_walk.py) prints a temporary directory. Without --godot it checks the pack and native inputs only. With the editor it runs the [Godot Compatibility replay](../../tests/assets/walk_trial.gd). Inspect cast-00 through cast-47 for all fifteen actors at 3×. A plus sign marks promoted art. Inspect step-000 through step-285 at 1× for the first order. The trial uses a simplified inspection scene with a depth marker on the west lane. It does not alter Lantern Ford.

## Checks and limits

The native [field bridge](../../frontend/extension/field_bridge.c) supplies both profiles’ tile paths. Start at (15,11), move two tiles each west, south, east and north, stop, turn south, step south and reverse north. Follow the [hall approach](chapter-01-field.md#try-the-movement-route), cross to (5,7), walk two tiles and stop. The core has no stop command. The replay holds its last snapshot. Both profiles must return the same locations and headings.

- The verifier removes the east row of the keeper and changes the first pivot to (16,47) independently. It requires the missing-direction and pivot errors before accepting the intact pack. Check every cell for sole contact, every facing for eight different exposures and all twelve south idle frames against their A02-S01 bytes.
- Replay Warden, Spark, Ranger, Medic and their reverse order. Also replay promoted Lanternist, Skiffhand, Medic, Spark. Each uses 1× and 2× playback. Compare the six observed position and facing sequences with the native route, including door arrival. At 40 ms display samples the anchor may deviate by at most 0.71 display pixels from interpolation due to pixel rounding. Check 5,148 anchors and inspect actual sign pixels before and after the depth change. All six runs passed. The speed control changes display sampling only.
- Profile inspection showed Spark’s rod touching the face. Raising the flash and moving the grip forward separated them. The local trial uses mirrored side poses, so asymmetric gear swaps sides. Revisit handedness for equipment-specific actions. The feet test checks bottom contact and projected anchors, not biomechanical foot locking.

Tested on macOS 27.2.1 ARM64, Apple M3 Pro, Python 3.15.2, crystal-assets/1 and Godot 4.6.1.stable.official.14d19694e Compatibility. See #138 for the candidate revision. Walk source SHA-256 `f234d780b47f6ba6556ce610543ee8ba193b67a955e12c9d8836bea0f98a6d72`. Pack SHA-256 `44bc0c3f01ae5d1be40edbb69fb4840a63552034ee18f754eb035a501f0d9b1f`. Per-atlas hashes are in the manifest. The metadata checker only verifies coverage. [#196](https://github.com/phongtrieungo/project-crystal-1/issues/196) owns Chapter 01 casting, interaction poses, reduced motion and live integration. Battle animation belongs to #139.
