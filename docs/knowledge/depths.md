# Dim dungeon route · A05-S03

[#148](https://github.com/phongtrieungo/project-crystal-1/issues/148) follows the Chapter 01 lower gallery through both mirrors and the seal to first contact in the vault. The ruin treatment is local to this [asset trial](../../specs/assets/README.md).

## Sources

Codex for Project Crystal authored the [surfaces, light pools and glyphs](../../art/cave/depths.gd), [render checks](../../tests/assets/depths_trial.gd) and [route](../../tests/assets/verify_depths.py) on `e47a90b5da528990dbc3dc4f39ac5f6243f92607`. The [cave](cave.md) supplies the wall kit, camera, original Warden, [staging](../../tests/assets/verify_cave.py) and [visibility test](../../tests/assets/cave_trial.gd). The [sanctuary](sanctuary.md) supplies the broken pillars. Source review found only original project inputs and public synthetic fixtures. No external media, reference extraction, new dependency or publication. Tile coordinates and replay index drive texture patterns and embers without RNG.

The original field grid and C bridge own collision, mirror flags, restore and the exit. Lava and water dress existing solid basin cells. FLD1 has no environmental damage rule. A fixed two-point heat notice accompanies the blocked approach at (6,8) in the fixture only. It exercises event display and ordering without changing HP or saves.

## Reproduction

Use Python 3.15.2, Apple clang 21.0.0, macOS 27.3.1 (26C91), arm64 M3 Pro. Set GODOT to 4.6.1.stable.official.14d19694e and TMPDIR outside Git. Compatibility used OpenGL 4.1 Metal 91.7. Raw images remain local.

```sh
python3 -B specs/assets/check.py --case A05-S03 tests/assets/depths-report.json
python3 -B tests/assets/verify_depths.py --godot "$GODOT"
python3 -B tests/assets/verify_depths.py --godot "$GODOT" --preview low
```

The timed Classic preview also accepts `day`, `dim` or `reduced`. The automated comparison uses both profiles, 1× and 2× at 32 pixels per unit and the 45°/40° orthographic camera. Reduced removes basin lights and moving embers. Low also removes the torch and local light pools. These presets belong to the trial.

Each run starts at (11,15) with flags 3 and compares 69 native snapshots including both blocked bank moves, left mirror restore, right mirror, blocked seal step, confirmed crossing and vault contact. All 552 frames per profile retained the leader. Nine checkpoints per run compare the full glyph foreground and background using luminance alone (≥0.8 and ≤0.2). Look for a warning triangle, waves, a doorway arrow, a mirror diamond and crossed blades. Three samples along each tested bank must reach 0.75.

| SHA-256 | Input or observation |
| --- | --- |
| `95a9c8827232136957ffa1e342a59ac36bbd3a3f1a2e392b74650d854805195c` | depths.gd |
| `71dbd149fc2d2b5a1050d38c0eb1acca4a5a96f729fd45fee620e087669a6631` | depths_trial.gd |
| `bc5dfa9de6ac23fc8502ccb9befd205f96a1dc35877865046ea5da4037fcb726` | verify_depths.py |
| `0e58cf0d3e2b99f7e18aed549951ed1524a3eeeef5e9728438d5791a89174e8d` | Classic replay |
| `0a865190f1f23a166f14ccd7f86a55d2591d84356994089391927e44956ae5e4` | Enhanced replay |
| `4b272f0bb4f9f1b432cd2bdc276e6218dabda3d693417bb46556631cf9ffc8ad` | 74 PNGs per profile on this host |

Each ordered replay hashes newline-terminated `hex bytes/event/status/shown damage` rows. Each profile retained its own digest across all eight views. Captures hash concatenated binary SHA-256 digests in filename order.

## Regressions

With effects disabled, hiding only the boundary strip left the warning legible but failed the bank samples at both scales. Restoring the dark strip and bright dashes passed. Earlier the hazard marker overlapped the strip and the eastern mirror clipped three actor pixels at 1×. Moving the marker toward the basin and narrowing the pedestal fixed those checks. Parenting the unused inherited arch removed a shutdown leak.

This samples one route at tile stops. Human recognition, follower overlap, actual hazard damage, packaged integration, sustained performance and other hardware remain open.
