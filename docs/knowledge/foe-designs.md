# A06-S01 · Opponents and size tiers

[Issue #149](https://github.com/phongtrieungo/project-crystal-1/issues/149) · [Story](../../specs/chapter-01/README.md) · [Battle actions](battle-actions.md) · [Asset contract](../../specs/assets/README.md)

Baseline `00a2cd7910342f31642332f7c281c19ba45d98be`. This covers one still design per opponent for the first fights. Actions belong to [#150](https://github.com/phongtrieungo/project-crystal-1/issues/150) and boss staging to [#151](https://github.com/phongtrieungo/project-crystal-1/issues/151). The chapter app keeps its placeholders until [#200](https://github.com/phongtrieungo/project-crystal-1/issues/200).

## Look at them

Use a graphical Apple Silicon Mac, Apple command line tools and the pinned editor in GODOT.

```sh
python3 -B tests/assets/verify_foes.py --godot "$GODOT" --play
```

Left and Right choose a target. Enter moves between Reedwood, a crowded Reedwood and the Warden's chamber. Esc quits.

## Designs

| Opponent | Core or map name | Tier and stance | Signature shape | Colors |
|---|---|---|---|---|
| Reed prowler | `reed_prowler`, map point `prowler` | Medium, grounded | Low hunter with a mane of cattails and a long pike jaw | Violet hide, straw and rust |
| Reed moth | `reed_moth` | Small, hovering | Tall sail wing with an eye spot and reed-blade tails | Straw and brown |
| Silt moth | `silt_moth` | Small, hovering | Wide low cloak of wings that drips silt, thick white collar | River slate and white |
| Resonant Warden | `resonant_warden`, map point `warden` | Large, grounded | Flooded bronze bell on legs, one fist and a clapper | Bronze, patina, lit water and gold lens pieces |

The Warden's broken side shows the lens pieces it guards, so the player sees the goal of the fight. No opponent uses the target gold as its main color. The Warden is the exception to watch, because its brass sits closest to it.

`reed_prowler` and `resonant_warden` are proposed names. The core knows only the two moths today.

## Size and anchors

| Tier | Frame | Ground pivot | Use |
|---|---:|---|---|
| Small | 48×48 | (24,48) | Smaller than any hero |
| Medium | 64×64 | (32,64) | The approved battle frame |
| Large | 128×128 | (64,128) | About twice a hero's height |

The maintainer accepted the 48 and 128 pixel frames on 2026-12-28 in [#303](https://github.com/phongtrieungo/project-crystal-1/pull/303). Heroes keep 64×64. [#305](https://github.com/phongtrieungo/project-crystal-1/issues/305) decides whether the opponents are redrawn in the new cast style.

- The pivot is always on the ground. A hovering foe keeps at least five pixels of air above its shadow.
- Each foe has its own marker anchor above its outline and its own ground ring width. The 24×24 arrow and the ring appear together, so shape and position tell the target as well as color.
- Marker tips must be at least 24 source pixels apart, one arrow width, and the whole arrow must stay on screen.
- The [presenter](../../frontend/battle/battle_foe.gd) holds no bridge and sends no command. The core owns which targets exist and which one is chosen.

## Sources

Claude for Project Crystal authored the [shapes, palettes and anchors](../../art/foes/foes.py). They reuse the drawing helpers from the original [hero cast](../../art/roles/heroes.py). Everything is deterministic drawing code. No image input, external art, random seed or new dependency. The designs do not copy another game's creatures. A12 owns distribution clearance.

## Reproduce

```sh
python3 -B tests/assets/verify_foes.py --godot "$GODOT" --captures build/foes
python3 -B specs/assets/check.py --case A06-S01 tests/assets/foe-report.json
```

The first command opens small windows for about 20 seconds. The second checks metadata only. Keep captures local.

## Checks and limits

The repository names no minimum window. The checks use 1×, one screen pixel per source pixel, as the smallest approved scale, and 3× for the 1280×720 window. Each of three formations is rendered at both. The trial hides one thing at a time and compares the pictures.

| Measured | Required | Lowest seen |
|---|---:|---:|
| Share of a foe left uncovered | 85% | 96% |
| Foe edge that stands out from what is behind it | 85% | 88%, Warden against dark trees |
| Marker drawn | 97% | 99% |
| Marker edge that stands out | 85% | 86%, over dark trees |

An edge stands out when a color within three pixels of it differs from the background by at least 0.25 in RGB distance. The two moths have the closest outlines and still differ by 45%.

- **Required failures.** The Warden in a 96-pixel frame is rejected as cropped. Two moths sharing one spot are rejected for overlapping anchors. A marker that leaves the screen and a grass-colored prowler are rejected too.
- **Found on the way.** The drawing helper clipped shapes at the frame edge without a warning, and three of the first drafts were cropped by a pixel or two. Opponents now draw on a wider canvas and fail instead. The first moths were as large as the heroes. The Warden's first marker ran off the top of the screen.
- The formations are a stress test. They do not set an encounter or decide [DD-03](../../specs/chapter-01/design-decisions.md#dd-03--from-field-to-battle-and-back). In the crowded Reedwood view trees cover most of the prowler's ground ring and part of Vale's legs, so a real arena needs more open ground.
- The numbers cannot measure appeal. Motion, effects, sound, more family members and phone-sized screens are not covered.
