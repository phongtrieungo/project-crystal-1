# A04-S01 · Modular exteriors

[Issue #143](https://github.com/phongtrieungo/project-crystal-1/issues/143) · [Towns and buildings #123](https://github.com/phongtrieungo/project-crystal-1/issues/123) · [Asset contract](../../specs/assets/README.md) · [Lantern Ford at dusk](../../specs/chapter-01/design-decisions.md#dd-01--lantern-ford-at-dusk)

## Sources

Codex for Project Crystal authored the [kit and pixel textures](../../art/town/exteriors.gd), [Godot trial](../../tests/assets/exteriors_trial.gd) and [native comparison](../../tests/assets/verify_exteriors.py). The kit generates timber, paving, masonry, plaster, shingle, window and crest patterns with integer formulas, no random seed. Scale each 32×32 texture to one BoxMesh face with nearest sampling. The trial reuses the project's [Ranger](role-designs.md), [billboard checks](forest.md), [field fixture](../../tests/chapter-01/verify_field.py) and [original map links](../../specs/chapter-01/maps.json). No external media, extracted content or new dependencies. Keep renders and the temporary native library outside Git. Internal trial only.

## Assembly

Place a fresh kit at the door cell center. Local +Z faces the street. One unit equals one cell. The door swings inward 90° around its left post. The sill remains fixed. Inside, remove the roof and near walls from view while retaining the far walls and floor. This cutaway only illustrates visibility. The actual interior has its own map and dimensions.

| Assembly | Exterior cells | Ford door | Reference link | Distinguishing feature |
| --- | --- | --- | --- | --- |
| House | 5×4 | (10,15) | west | Clay roof and house crest |
| Shop | 7×4 | (21,6) | shop | Striped awning and basket |
| Inn | 5×4 | (4,13) | inn | Chimney and moon |
| Castle entrance | 7×5 | (8,6) | hall | Paired towers and crown |

The castle is a test skin for the hall footprint. Keeper’s Hall and all campaign maps remain unchanged. Rendering does not authorize movement or activate doors.

## Reproduction

Use Python 3.15.2 and Apple clang on an Apple Silicon graphical desktop. Set GODOT to Godot 4.6.1.stable.official.14d19694e and TMPDIR outside the checkout.

```sh
python3 -B tests/assets/verify_exteriors.py --godot "$GODOT"
python3 -B tests/chapter-01/verify_field.py
python3 -B specs/assets/check.py --case A04-S01 tests/assets/exteriors-report.json
```

Expect exit 0. The metadata checker alone cannot validate geometry. An unknown origin must exit 1. With both profiles, verify that checkpoint placement fails on all 103 solid cells, walking into a door preserves native bytes and interaction reaches the opposite approach. Compare the mesh floor centers to the native footprint. Convert the sill top back to the door coordinates from each standing tile.

Inspect street.png and the 32 individual views in the printed directory. Use 45° yaw, 40° elevation, 32 pixels per unit at 1× and twice that at 2×. Hash the ordered binary SHA-256 digests of street then inside PNGs for each assembly in table order. Compare on the same renderer.

```text
kit bbe02a69e4850b01e8f6f726a12ecbce9f278fe28591b835e16ab91a07e596f4
day 1 191a8a7099c522c3c3c201c69ccfdb53fd00a363496bcbff28a10d3c62b1da03
day 2 a8166c7a70c09c871ee21fa3b3f65b8953018e82ea08612a3e6ecb9131c7dcfc
dusk 1 de24ea186ff06ac5c3b541c0cea6cde5c5ca04638702d7e5dd6fb7a89a431836
dusk 2 3e77c09412e6bd8c258f7b0cfa0a62e48d94d6da96e61b11e52ee1b1625f05f3
```

## Regressions

- Shift each sill +0.25 units along X. For the west house this puts the top center at (10.75,15.5) instead of (10.5,15.5). Reject the shift and restore the mesh. Check both approaches and verify the hinge stays fixed.
- With the facade present the inside Ranger must be occluded. After the cutaway every opaque Ranger pixel must match within the A01 five-level RGB allowance. The street side must also pass. The first shop awning hid 16 pixels at 1× and 65 at 2×. Raising and shortening it cleared both views. Side signs clear the eaves. A 3×2 UV scale corrects the cropped BoxMesh icons.
- This checks static endpoints. Furnishings, moving followers, transitions, full streets and packaged performance remain for later integration.
