# A03-S01 · Ground and shoreline

[Issue #140](https://github.com/phongtrieungo/project-crystal-1/issues/140) · [Natural environments #122](https://github.com/phongtrieungo/project-crystal-1/issues/122) · [Original asset contract](../../specs/assets/README.md) · [Art guide](../art-direction/hd-2d.md#original-art-guide--a01-s02)

## Sources

Codex authored the [indexed textures and corner rules](../../art/terrain/ground.py), [synthetic lattice](../../tests/assets/ground-grid.json), [Godot mesh trial](../../tests/assets/ground_trial.gd) and [verifier](../../tests/assets/verify_ground.py) for Project Crystal. Original integer motifs, palette pairs and geometry use the approved ground and water colors. No external imagery, models, extracted data, random seeds or new dependencies. Existing [A01 exporter](asset-pack.md) and pinned Godot only. Keep generated packs and images local. Distribution remains outside this review.

## Choosing a tile

Use vertex materials g (grass), e (earth), p (paving), c (cliff), s (sand) and w (static water). Read northwest, northeast, southeast and southwest in order. For example, ground.swww.day puts sand only at the northwest corner. The suffix selects day or night. Keep collision separate even when a neighboring surface looks traversable.

Each cell allows one material or a pair from grass–earth, earth–paving, grass–cliff, grass–sand or sand–water. Insert an intermediate vertex row for other transitions. Resolve the complete lattice with layout before drawing. Six solids and fourteen combinations per pair give 76 IDs per lighting state. A bilinear field with an interior ripple selects banks and edges. Endpoints share a 31-pixel period across the 32×32 cells. Compare borders in increasing world X or Z without reversal.

The 18×16 fixture uses 46 day patterns and their night equivalents. Each cell spans one world unit. Cliff vertices rise half a unit, forming 20 sloped cells and seven level cliff cells. Two triangles share a northwest to southeast diagonal. Keep the camera at 45° yaw and 40° elevation. The nearest-sampled unshaded trial doubles viewport dimensions without changing framing.

## Reproduction

From a clean checkout on an Apple Silicon graphical desktop, set GODOT to 4.6.1.stable.official.14d19694e. Use Python 3 and a temporary directory outside Git. Run the second command twice and compare the printed hashes.

```sh
python3 -B tests/assets/verify_ground.py --omit-corner
python3 -B tests/assets/verify_ground.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A03-S01 tests/assets/ground-report.json
python3 -B tests/assets/verify_pack.py
python3 -B tests/chapter-01/verify_field.py
```

Expect exit 1 for the omission and zero for each corrected check. The report checker validates references only. Inspect the four PNGs for continuous foam, cliff lips, path turns and repeated shores. Compare all 608 packed edges and check opaque interior coverage excluding a 1.5 display pixel perimeter. Read collision marks back from mesh centers in world coordinates and compare all 288 cells against the independent source rows at both light settings. This tests metadata placement. Native collision is checked separately. No gameplay map, animated water, player visibility or package integration claim.

## Regressions

- Removing ground.swww.day must fail at zero-based (16,12). A changed grass edge and a flipped collision mark at (0,0) must also fail.
- A first render with separate cell translations left a transparent pixel at (324,637) at 2×. Baking world positions into vertices closed the crack. The projected coverage check samples 187454 pixels at 1× and 754078 at 2× per palette.
- Cliff accents initially differed on the Z edge of ground.ccgc.day. Wrapping the ledge detail at both endpoints restored shared borders.

The selected source SHA-256 is `4f2ed68cbc6c91d2bba995f71ce32323c97c051bb50821d49f646a529d6e2bbd`. The compiled ground revision 1 SHA-256 is `0818aa3d7a914f47cab97ada88e9035d797c77b999b1f8a1dfa9ba9eee91a6a5`. See the review linked from #140 for the tested revision, render digests and observations.
