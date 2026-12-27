# CH01-06 · Playable Lantern Ford

[Issue #199](https://github.com/phongtrieungo/project-crystal-1/issues/199) · [Chapter design](../../specs/chapter-01/README.md) · [Field contract](chapter-01-field.md) · [Heroes](hero-designs.md)

Baseline `4094459978f1ef7799ceda4e8020077cd5e02043`. This delivers PT-01, from New Game to the forest gate. Fights, music and final interface art belong to later stories.

## Play it

Build and open the app with the [Mac tools](chapter-01-field.md#try-the-movement-route). Allow about five minutes.

1. Choose New Game. Rename or reorder the heroes, then Begin. Esc skips the opening.
2. Walk with the arrows or WASD. Walking into a door or person turns the party toward it. E talks or uses.
3. Find Sen under the teal roof and take the pass. Visit the outfitter, the inn and both houses in any order.
4. Tab opens the party menu to wear or remove a reed guard, save, load or return to the title. F5 saves at once.
5. Take the north gate to Reedwood. The first prowler still ends the route. Esc steps back.

The bottom panel always shows the current goal or what E will do.

## Rules

The [journey ABI](../../core/include/crystal_journey.h) wraps the unchanged 32-byte field state. C owns every value below. The screens send one intent and redraw from the reply.

| Rule | Result |
|---|---|
| Party | Four fixed people and classes. Ira is the Warden, Neri the Spark, Toma the Ranger and Vale the Medic. Names of up to 23 UTF-8 bytes and the order belong to the player. The screen allows 12 letters. |
| Start | 12 coins and one tonic |
| Outfitter | Reed guard 6 coins, tonic 3 coins, while facing the merchant. A purchase the party cannot afford changes nothing. |
| Reed guard | One per hero. It shows armor 1. Its effect on damage belongs to [#200](https://github.com/phongtrieungo/project-crystal-1/issues/200). |
| Inn | 2 coins, or free with zero or one coin, while facing the host. Restores health and spell charges. A rested party is not charged. |
| Conversation | Sen gives the pass once. Later talks, residents and landmarks answer without changing the party or flags. |

Each accepted command advances one tick. A rejected command leaves every byte unchanged.

The maintainer approved fixed classes, automatic save upgrades and the free rest for a rested party on 2026-12-27. Fixed classes replace the earlier proposal to choose starting roles, because the art is drawn per person.

## Saves

The canonical 160 bytes hold `FLJ1`, little-endian uint32 schema 1, the 32 field bytes, uint32 coins, one byte each for tonics and spare guards, two zero bytes and four 28-byte members. A member holds hero, guard, health, charges and a zero-padded 24-byte name. Restore rejects repeated heroes, invalid names, impossible health or charges, and goods worth more than the opening purse. A story that pays coins must extend that last rule with a new schema.

`user://fading-light-v2-<profile>.field` holds `FLIGHT02`, a SHA-256 digest and those bytes, with the [existing backup and recovery steps](chapter-01-field.md#runtime-contract). When no version 2 file exists, a valid `fading-light-v1` save upgrades in memory. It keeps its place and progress and gains the default party, 12 coins and a tonic. The old file is never rewritten. A damaged version 2 file does not fall back to an older version 1 save. The title says that it could not be read.

## Reproduce

```sh
python3 -B specs/chapter-01/check.py --case CH01-06
python3 -B tests/chapter-01/verify_journey.py
python3 -B tools/build_tideway.py --chapter --godot "$GODOT" --template "$TEMPLATE"
python3 -B tests/chapter-01/verify_village.py --app build/chapter-01/FadingLight.app/Contents/MacOS/FadingLight
```

The first command checks planning only. The native test covers both profiles, prices, denied purchases, equipment, rest, repeat conversation, 17 rejected saves and the upgrade. It must reject a build that empties the purse on a denied purchase.

The packaged test denies networking and sends real key events from the title screen. Each profile renames and reorders the party, watches the opening, meets Sen twice, buys and wears a guard, is refused a second one, visits the inn and Bell House, looks at the beacon, enters Reedwood, saves and returns. Every step must match a separate native session byte for byte. Fresh launches then resume both saves, pay for a rest, rest for free and upgrade an old save. Captures go to build/chapter-01/village. Keep them local.

## Limits

- Screens draw their own text and focus. Controller, mouse, larger text, screen readers and other window sizes are untested.
- A scripted route cannot show that a new player finds the way without help. That needs a person.
- Nothing can hurt the party yet, so paid rest is reachable only from a prepared save.
- Selling, tonic use, the cache, the chest and handing the lens to Sen are not implemented.
