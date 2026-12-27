# Echo Cave trial · A05-S01

[#146](https://github.com/phongtrieungo/project-crystal-1/issues/146) builds a separate presentation of the Chapter 01 Reedwood entrance and upper gallery. Follow the [original art guide](../art-direction/hd-2d.md#original-art-guide--a01-s02) and [asset contract](../../specs/assets/README.md). The native field owns movement, exits, flags and restore in both profiles.

## Sources

Codex for Project Crystal authored the [meshes and textures](../../art/cave/echo.gd), [scene](../../tests/assets/cave_trial.gd) and [native replay](../../tests/assets/verify_cave.py) on baseline `34d3977d8f00e9b1d3600437624d1c465153738f`. Original procedural work uses the project's [Warden](field-motion.md), field grids and synthetic checkpoint. Inventory review found no external art, reference data or new dependency. Keep generated captures and libraries outside Git. No publication clearance is implied.

Each grid cell spans one unit at 32 pixels per unit. Nearest sampling, an orthographic 45° yaw and 40° elevation keep the 32×48 billboard aligned. Crags use the two neighboring sides and diagonal at each vertex for inside and outside bevels. Height and tint vary by coordinate modulo 37 with no random stream. Four quarter-cell treads on rows 11 and 7 each climb 1/8 unit per tread heading north. The inside mask retains a gold threshold. Only the exterior shows the arch.

## Reproduction

On macOS 27.3.1 (26C91), arm64 M3 Pro, Python 3.15.2, Apple clang 21.0.0, set GODOT to the 4.6.1.stable.official.14d19694e executable. Use Compatibility (OpenGL 4.1 Metal 91.7) and a temporary directory outside Git.

```sh
python3 -B specs/assets/check.py --case A05-S01 tests/assets/cave-report.json
python3 -B tests/assets/verify_cave.py --godot "$GODOT"
python3 -B tests/assets/verify_cave.py --godot "$GODOT" --play
```

Append `--enhanced` to play the second profile. Press Enter facing north at Reedwood (19,1), then tap arrows from (11,15) north 5, west 6, north 6, east 14 and north 2. Reverse the route and confirm south to return. Shift + arrow faces, Z changes zoom and R restarts. The trial uses flags 3 in memory and never opens player saves.

Each profile matched 70 native snapshots including a byte-exact restore at (11,10). Before and after replay, Reedwood had 190 walkable cells and 295 shared edges, the gallery 156 and 238. The harness checks floor bounds, tread alignment and riser height. Gallery crags include 24 inside and 24 outside corners. The two scales cover 668 frames per profile including four walk poses and idle. Ten 960×720 PNGs per profile produced identical aggregate hashes here. Hash the concatenated binary SHA-256 digests in filename order. Other renderers may vary.

| SHA-256 | Input or output |
| --- | --- |
| `936487d0d1ba46b056132db6707ad3788c02f356dae5d6ef7f2a12bc8649fc5d` | echo.gd |
| `38863d54c76530d5d9d5b6f09eeb96597bd17d2a4ea7e4a39a7fdc68a7c7efdf` | cave_trial.gd |
| `8d601393370e903ef984fda30bb1788e69a0a8f2f40129e8a4e96d2d42064e74` | verify_cave.py |
| `883ee6de69eb6287c78b78294227d8c3383769562222c213a2dd619be5c6bd26` | captures per profile |

## Regressions

With the wall cutaway disabled at (11,10), 331 opaque samples at 1× and 1,333 at 2× differed by more than five RGB levels in at least one channel. Lowering foreground walls alone still let the rear wall intersect the moving billboard. Moving it 0.95 units toward the orthographic camera preserves screen position. Together these changes reduced mismatches to zero across the sampled route. The first edge check also compared opposite ends of adjacent staircases. It now compares matching treads east to west and adjoining ends north to south.

Coverage is limited to one leader and route. Other encounters and props use simple markers. Follower overlap, low light, human playtesting, packaged builds and integration into Chapter 01 remain open.
