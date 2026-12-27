# Sanctuary trial · A05-S02

[#147](https://github.com/phongtrieungo/project-crystal-1/issues/147) uses two synthetic galleries to inspect dungeon props under the [art guide](../art-direction/hd-2d.md#original-art-guide--a01-s02). See the [asset contract](../../specs/assets/README.md) and [Echo Cave](cave.md) for the preceding route.

## Sources

Codex for Project Crystal designed the [room kit](../../art/cave/sanctuary.gd), [Godot comparison](../../tests/assets/sanctuary_trial.gd) and [profile driver](../../tests/assets/verify_sanctuary.py) on `ac2cc11b1ec3f7b29b7289683fe58750f00f1909`. Reviewed inputs are original geometry, coordinate-derived 32×32 stone textures, the project's field bridge and public synthetic records. No external media, extracted data, random seed or new dependency. Keep renders outside Git. This review covers internal project use only.

Broken masonry, moss, short pillars and rubble mark the ruin. Banners, gold capitals and a runner mark the temple. Each has two switches, a barred gate, a hinged chest and an altar. The gallery layout is illustrative. It adds no rooms or collision to Chapter 01.

| Input to the trial | Appearance |
| --- | --- |
| Lower room left and right mirror bits 4 and 8 | Each corresponding plate drops independently |
| Native confirm at (11,1) facing north | Status 23 keeps bars down. Exit event 3 to the vault raises them |
| Victory bit 16 | A small resting stone becomes a raised crystal with eight lights |
| Separate synthetic opened boolean | A latched lid swings upright, revealing an empty interior |

## Reproduction

Use macOS 27.3.1 (26C91), arm64 M3 Pro, Apple clang 21.0.0, Python 3.15.2 and GODOT pointing to 4.6.1.stable.official.14d19694e. Compatibility used OpenGL 4.1 Metal 91.7. Keep TMPDIR outside the checkout.

```sh
python3 -B specs/assets/check.py --case A05-S02 tests/assets/sanctuary-report.json
python3 -B tests/assets/verify_sanctuary.py --godot "$GODOT"
python3 -B tests/assets/verify_sanctuary.py --godot "$GODOT" --preview
```

Use Left and Right to cycle seven snapshots per room. The automated run checks both profiles separately. It confirms each mirror, rejects a repeat with status 28, and probes the gate under flags 3, 7, 11, 15 and 31. It reloads the field checkpoint and synthetic chest record after resetting the field. Only five booleans per snapshot reach the renderer. No extension, command callback, inventory or player save is supplied. The process checks that the native bridge class is absent. The driver verifies unchanged input and native bytes after rendering.

Each profile passed eight combinations of room, day/night and 1×/2×. The orthographic view uses 45° yaw, 40° elevation and 32 source pixels per unit. Five individual toggles must each change the rendered image. The named visible variants must match the independent expectation table. The first 960×720 framing cropped the rear wall. At 1024×864 the closed-room border checks pass at both scales.

| SHA-256 | Source or result |
| --- | --- |
| `7d601b7ce4ccdddd1196e384a0f2a153e1f854af7fd514329263f982e372816f` | sanctuary.gd |
| `f1d9cfee41c31a81e4a128f1819944743e52b9efda69cf8c2bd3fa92e3bab172` | verify_sanctuary.py |
| `e4e53a516f37c09245ffde9368a60317f3ea9368e31ba44fec6cb6d299fbb425` | sanctuary_trial.gd |
| `993a03170098e65a69d7b952455963ea799663b6e8f47b6f51a57db420009870` | Per profile, SHA-256 of concatenated binary digests of 32 PNGs in filename order on this host |

## Regressions

After showing the opened room, reset to closed and drop only the saved chest bit. The latched lid fails the expected empty-lid selection and changes the frame in all eight views. Replaying the intact snapshot selects the empty chest and exactly reproduces the prior opened frame in every view.

FLD1 has no chest bit. This tests visual restoration and isolation from rewards. Actual treasure grants, persistent chest state, traversal with actors, accessibility under reduced effects (#148), packaged play and other platforms remain unverified.
