# A02-S01 · Lantern Ford role designs

[Work #137](https://github.com/phongtrieungo/project-crystal-1/issues/137) · [Class catalog](../../specs/phase-02/README.md) · [Approved grid](../art-direction/hd-2d.md#original-art-guide--a01-s02) · [Asset contract](../../specs/assets/README.md)

## Design references

Each role has a base and a promoted front pose. Look up `role.<key>.base` or `role.<key>.promoted` in the [local pack](asset-pack.md). These are presentation keys. Only Spark has an existing [Conductor transition](../../specs/phase-03/README.md) in the campaign fixture. No class, promotion rule, equipment effect, character name or party order changes here.

Use 32×48 frames. The eye line is y=16, the chin reaches y=23 and the body and boots use the lower half. Both shoes end at row 47. Keep the pivot on the boundary (16,48). Preserve the full grid for animation, including headroom. The 200 ms single-frame hold is packaging metadata. Animation timing belongs to #138.

Gear coordinates below refer to occupied pixels measured from the top left in both poses. Each portrait reference uses the upper 32×26 crop of the matching frame with the eyes centered near (15,17). Retain the listed head feature and shoulder cue when redrawing the portrait. The crops guide later illustration.

| Role key | Base silhouette and equipment anchor | Promoted change | Portrait reference | Cloth shadow / middle / light |
|---|---|---|---|---|
| warden | Round steel helm, kite shield (6,33) and short blade | Split plume, raised blade, bright breastplate and crenellated shield | Gold brow bar and steel cheek guards | 582942 / B93446 / FF7250 |
| spark | Twin coils of hair and lightning staff (26,29) | Conductor crest, raised fork and stepped sleeve | Copper coils and bright central jewel | 502359 / A03676 / FB6486 |
| ranger | Swept cap, scarf and curved bow (5,31) | Bright diagonal hatband, tall quiver and leaf cuff | Keep the feather and low scarf in frame | 103D45 / 187565 / 81C756 |
| medic | Round cap, paired braids and tonic (25,33) | Flower crown, pale apron and sprig on bottle | Rounded cap and woven braid ties | 265D69 / 46AC9D / A3EAC8 |
| skiffhand | Tied cap, striped shirt and paddle grip (6,30) | Wide captain’s hat, gold insignia and hip anchor | Paddle blade beside the cheek and red neckerchief | 27366B / 2865AC / 65C6EA |
| lanternist | Pointed hood, full robe and hanging light (26,31) | Crescent veil, suspended beads and long lantern tassel | Forehead diamond framed by the hood | 352657 / 6043A5 / B08BF0 |

## Sources

Codex authored the [indexed drawing instructions](../../art/roles/roster.py) for Project Crystal. Grid stamps, integer shapes, common ink, role palettes, gear and coordinates are editable there. No external art, image inputs, reference data, downloaded packs or random seed. The original test-use inventory is shared across the twelve frames. Source inspection covers this design trial. A12 owns distribution clearance. Keep editable exports and PNG sheets outside Git.

From the repository root set GODOT to the [pinned editor executable](tideway-desktop.md#build-and-play-offline). Run

```sh
python3 -B tests/assets/verify_roles.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A02-S01 tests/assets/roles-report.json
make phase02-party-check
```

The [verifier](../../tests/assets/verify_roles.py) uses the A01 exporter and loader twice. It prints a temporary output directory containing roles.json, roles.pack and SHA256SUMS. With Godot, the [inspection tool](../../tests/assets/role_sheet.gd) also renders six labeled sheets. Inspect color, value and mask at 1× before zooming to 3×. Light panels come first, then dark panels. The warm rim is added outside the frame for dark previews only, without moving the sole or changing the packed alpha. Pure masks omit that rim. The metadata checker verifies references only.

## Verification and corrections

Baseline `3f8f56fb58522caa061c2ed9186ccdc994438227`. See #137 for the tested revision. Apple M3 Pro, macOS 27.2.1 ARM64, Python 3.15.2, crystal-assets/1, Godot 4.6.1.stable.official.14d19694e Compatibility.

For each of 66 pairs, flag a shape difference below 12% of the occupied union or fewer than 8% of shared pixels differing by at least 32 luma levels. These are local regression thresholds for this sheet. They supplement visual inspection and do not establish player recognition. Verify each gear point is occupied and compare the pivot and both bottom-row shoe spans against fixed coordinates.

- The first Lanternist pair differed by only 9.24% without color. Adding the crescent veil and hanging beads separated the profiles. Omitting that layer reproduces the failure. A second negative control raises the promoted Warden one pixel and fails at the sole check.
- The first overlapping-value checks flagged the Warden, Medic and Ranger pairs. Brighter armor, a pale apron and a high-contrast hatband and scarf corrected those cases without moving the feet.
- The corrected pack passed all 66 comparisons. The closest masks were promoted Medic and Spark at 12.87% difference. Look for the flower peaks and low bottle versus round twin coils and high staff. Their shared pixels differed in value by the required amount at 58.51% of positions. The closest value pair was the two Lanternists at 12.60%. Their hanging beads and hood outline remain visible at native scale.
- Two builds produced identical pack bytes. Editable roster SHA-256 `3c4bd0da635a91407373363335e6711122c8b06ab16e8ff360532820e3305bcc`. Pack SHA-256 `3f2555669a2485c67120860c014b0e6bfd275644c520c25c2de13eef02fc5dbb`. The manifest stores per-frame hashes.

No live roster, walk cycle, battle motion, final portrait or map occlusion claim. Check four-direction movement in #138, combat in #139 and the assembled village in #199.
