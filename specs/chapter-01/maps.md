# The Fading Light · Map atlas v1

[CH01-02 #195](https://github.com/phongtrieungo/project-crystal-1/issues/195) · [Story and playtests](README.md) · [Shared manifest](maps.json) · [Planning evidence](../../docs/knowledge/chapter-01.md#map-verification)

From the repository root, run the following with Python 3 and open [the generated atlas](#reading-the-atlas) locally.

```sh
python3 -B specs/chapter-01/check.py --case CH01-02 --self-test
python3 -B specs/chapter-01/preview.py
open build/chapter-01/atlas.html
```

## Reading the atlas

Select a map or show all eleven. Expand **Follow the route** for the order of visits and walking distances. North is up. Hover a tile for its coordinates. White circles mark arrivals. The red line joins cardinal steps on each map. Repeated visits can overlap. Only the named crossings move the party between maps. The atlas contains no debug travel or game code.

| Map IDs | Size in tiles | Spatial intent |
|---|---|---|
| `ford` | 31 × 21 | Start at (15,11) facing north toward the lantern. The north street leads to the gate, the southern pier to the ferry. Hall and outfitter face the square. The inn and two houses face lanes back to the river. |
| `hall`, `shop`, `inn`, `west`, `east` | 11 × 9 each | Enter from the south. Sen grants the pass. Reach the merchant around the counter. Rest with the host. The boatman in Bell House explains the distress bell and the lamplighter in Lamp House explains the window lights. |
| `wood` | 27 × 23 | The prowler guards the narrow approach to the fork. Turn west for the cache, east for the barrier or northwest across the stream to the high path. Follow the flood mark to the cave mouth. |
| `upper` | 23 × 17 | Floor 1. Enter from the south. The left alcove holds the chest. The reflection leads east to stairs. The separate southeast door becomes the return from the Warden. |
| `lower` | 23 × 17 | Floor 2. Circle the pool either way. Both mirrors must point to the north seal. Light the etched lines as each locks in place. |
| `vault` | 15 × 13 | Floor 2 chamber. Enter from the south. Keep the Warden's warning ring clear of the four pillars. The west passage rejoins floor 1 after victory. |
| `road` | 15 × 9 | Arrive west of the signpost. Stay retains the return route. Confirm departure to complete B07. Resume beside the sign on safe ground at (11,4). No ship transition. |

## Collision and arrival contract

All coordinates are integer tile indices, zero-based from the northwest, east +x and south +y. Out of bounds is solid. Use one logical party footprint with followers drawn along previous steps. Never require four adjacent free cells. Fixed points occupy one cell. Static structures occupy the exact union of their marked cells.

| Token | Meaning | Interaction |
|---|---|---|
| `.` `,` `=` | Path or floor, grass, planks | Walkable. No automatic event on arrival. |
| `T` `#` `~` `B` | Tree, stone, water, structure or furniture | Solid. Geometry and camera changes cannot expand or shrink these footprints. |
| `D` | Door, gate, stairs or passage | Solid threshold. From its designated arrival tile face the threshold and confirm to cross. |
| `N` `L` `C` `M` `S` | NPC, landmark, container, mirror, sign | Solid. Inspect from a cardinal neighbor. Cache and chest have separate persistent IDs. |
| `!` | Encounter | `wood.prowler` triggers on entry. Flee returns to the previous safe tile. Once resolved the tile is traversable. `vault.warden` stays solid and challenges on adjacent confirmation. |

The pack is `fading-light@1`. The start and completed resume fields use `[map, x, y]`. Use the map key and point key for stable identities. Each link has two endpoints encoded as `[map, thresholdX, thresholdY, arrivalX, arrivalY]`. Use `map.link` as the arrival ID, for example `upper.return`. A successful crossing places the leader on the other endpoint's arrival facing away from its threshold. Never retrigger the door on spawn. Reject a locked crossing without consuming a tick, moving the party or changing RNG, inventory or flags.

| Link requirement | Both directions unlock when | Denial cue |
|---|---|---|
| open | Always | None |
| pass | Sen gives the forest pass | Visit Sen in Keeper's Hall. |
| mirrors | Both mirrors are aligned | Follow the unlit line to the remaining mirror. |
| victory | The Warden falls | The passage opens from the Warden's chamber. |
| restored | Sen receives the lens and restores the lantern | Before victory, find the lens in Echo Cave. After victory, take the lens to Sen. |

Recompute availability from the saved flags. Consuming the lens never locks the shortcut. The Warden chamber also retains its normal stairs route via the mirror room. Arrival safety and available exits must be checked again after save restoration by CH01-05.

## Camera and production handoff

For a W × H grid, tile centers are (x + 0.5, y + 0.5). Use the closed ground rectangle [0,W] × [0,H]. Start the [orthographic trial](../../docs/art-direction/hd-2d.md) at 45° yaw and 40° elevation. Project the visible ground footprint onto each map axis. For half-extent r and axis length n, clamp the follow center to [r,n − r] if 2r ≤ n. Otherwise center at n/2 and pad outside the map with noninteractive scenery. Snap the camera to the new map on transition. Fade foreground roofs and tree crowns if they cover a leader or target. Preserve collision underneath.

- [CH01-04 #197](https://github.com/phongtrieungo/project-crystal-1/issues/197) dresses the footprints and supplies visibility evidence for doors, flood marks, mirrors, the warning ring and the dark and restored waterfront at gameplay zoom.
- [CH01-05 #198](https://github.com/phongtrieungo/project-crystal-1/issues/198) owns core movement, exit dispatch and field restore. Test both directions at every threshold, wrong-side activation, collision rejection and restored flags via the public interface. Compare against the same manifest before and after dressing under [ADR-007](../../docs/adr/README.md#adr-007--tile-to-3d-conversion).
