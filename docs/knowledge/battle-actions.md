# A02-S03 · Battle actions

[Issue #139](https://github.com/phongtrieungo/project-crystal-1/issues/139) · [Heroes](hero-designs.md) · [Seeded encounter](seeded-encounters.md) · [Asset contract](../../specs/assets/README.md)

Baseline `a57af1c8c721df7480c8547f011a68b7dc69e853`. This covers Ira, Neri, Toma and Vale. Promoted looks, the Skiffhand and the Lanternist still use the older designs and moved to [#301](https://github.com/phongtrieungo/project-crystal-1/issues/301). The chapter app does not contain battles until [#200](https://github.com/phongtrieungo/project-crystal-1/issues/200).

## Watch it

Use a graphical Apple Silicon Mac, Apple command line tools and the pinned editor in GODOT.

```sh
python3 -B tests/assets/verify_battle.py --godot "$GODOT" --play
```

The party fights the PH2-P05 encounter in Reedwood. Then press 1 to 4 for a hero and A, C, H, F, V or X for attack, cast, hurt, fall, victory or ready. Enter replays the fight, R switches reduced motion and Esc quits. The enemy is still a placeholder. [Opponent designs](foe-designs.md) are separate until #150 animates them.

## Actions

| Action | Exposures | Contact | Ira | Neri | Toma | Vale |
|---|---:|---:|---|---|---|---|
| ready | 4, loops | | Hatch up, blade low | Pole in both hands | Bow at rest | Lute across the body |
| attack | 6 | 2 | Overhead cut | Lantern swung level | Draw and loose | Struck chord |
| cast | 5 | 2 | Raises a tonic | Raises the lantern | Raises a tonic | Raises an open hand |
| hurt | 3 | 0 | Rocks back with closed eyes | Same | Same | Same |
| fallen | 4, holds | 3 | Kneels, falls and lies still | Same | Same | Same |
| victory | 4, loops | | Lifts the blade | Lifts the lit lantern | Lifts the bow | Plays the lute |

Cast covers spells and items. Each hero has one 384×384 sheet with a row per action and up to six 64×64 cells. The sole pivot is (32,64) at 32 pixels per unit. Heroes face left toward the enemy, and gear stays in the same hand as in the field.

## Contract with the core

The [battle actor](../../frontend/battle/battle_actor.gd) holds no bridge and sends no command. A caller reads ordered core events and plays the mapped action.

- `hit` and `miss` play attack. `spell_hit` and `item_used` play cast. `victory` plays for everyone.
- `hurt` and `down` are reserved names. The core has no enemy turn yet.
- An event outside the map stops playback with an error. Never guess a pose.
- `contact` marks the exposure that meets a hit and `finished` marks the end. Each arrives once per action. Neither may resolve damage, a turn or a reward.
- `skip` jumps to the end and still sends both cues in order.
- Reduced motion holds one pose per action, without the step forward or the shake. The cues and their order do not change.

## Sources

Claude for Project Crystal authored the [action rig, poses and timing](../../art/roles/battle.py). It reuses the original [hero heads, clothes and palettes](../../art/roles/heroes.py). Knees and elbows are solved from hand and foot targets. No image input, external art, random seed or new dependency. A12 owns distribution clearance.

## Reproduce

```sh
python3 -B tests/assets/verify_battle.py --godot "$GODOT" --captures build/battle
python3 -B specs/assets/check.py --case A02-S03 tests/assets/battle-report.json
python3 -B tests/assets/verify_heroes.py
```

The second command checks metadata only. The third confirms that the field sheets are unchanged. Keep captures local.

## Checks and limits

- The native fight reproduces the PH2-P05 transcript through its first victory. Playback consumes the same events at full motion, reduced motion and skipped, sends no command, and leaves every per-command state hash unchanged on a second native run.
- All 104 frames touch the ground line, differ within their action and stay inside the cell. A missing exposure is rejected before staging.
- An unmapped `dance` event stops playback. This is the required failure.
- The first pass cropped blades and heads at the frame edge, hid faces behind raised arms and left a falling body in the air. The poses were moved inside the frame and now settle on the ground.
- The trial fixes one camera and one formation. Effects, sound, enemy actions, menus and the transition from the field are not covered. The formation is a preview and does not decide DD-03.
