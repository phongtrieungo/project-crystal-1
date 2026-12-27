# A02-S04 · Heroes and residents

[Issue #298](https://github.com/phongtrieungo/project-crystal-1/issues/298) · [Story roles](../../specs/chapter-01/README.md) · [Field integration](chapter-01-field.md#ch01-03--field-actors) · [Earlier class designs](role-designs.md)

The maintainer found the first field sprites generic. They shared one body, face and front pose. On 2026-12-27 the maintainer compared three directions in the dressed village and chose **Bold**. It uses a 40×60 frame, larger heads and one exaggerated shape per hero.

## Designs

Design the person first. Show the class through gear.

| Hero | Life outside the class | Build and stance | Signature shape | Gear |
|---|---|---|---|---|
| Ira, Warden | Ferry hand | Broad, planted | Red oilskin and trailing headband | Ferry hatch as a shield, short blade, mooring rope |
| Neri, Spark | Keeper's apprentice | Smallest, leaning forward | Wild copper hair and an oversized coat | Lamplighter's pole, goggles, cracked lens |
| Toma, Ranger | Carpenter | Tallest, slight stoop | Long green scarf | Bow, quiver, work apron, hammer |
| Vale, Medic | Traveling musician | Slender, weight on one hip | One-shoulder teal cloak and long pale hair | Lute, healer's satchel |

| Resident | Reads as |
|---|---|
| Sen | White-bearded Keeper with a lamp badge and keys |
| Merchant | Stout, high bun, cream apron and purse |
| Innkeeper | Bald and round, moustache, towel over one shoulder |
| Boatman | Yellow storm hat, grey beard, rope |
| Lamplighter | Slight, straw hat, short amber cape, lantern |

## Sheet layout

Each 480×240 sheet has four rows in south, west, north and east order and twelve columns. Column 0 rests, 1 blinks, 2 to 9 walk, 10 leads a turn and 11 settles. Cells are 40×60 with the sole pivot at (20,60) and 32 pixels per world unit. Side views are drawn twice so shields, poles and cloaks stay on the correct side. East is never a flipped west.

## Faces, hair and walking

The maintainer's first playtest found the faces, hair and walking unnatural across the whole cast.

| Problem in the first build | Correction |
|---|---|
| White dots at the inner eye corners read as startled and cross-eyed | Two by three pixel eyes with a lash, pupil and colored iris. Brows and mouths differ per person. |
| Hair filled as one shape read as a cap, hood or chimney | Separate tapered locks with a soft parting line |
| Four exposures with straight legs, and a full two-step stride on every 160 ms tile | Eight exposures with bending knees and a rolling boot. One step per 200 ms tile, alternating feet. |
| A 290 ms wait after the first held step caused a hitch | The first repeat now follows at the walking pace |
| Gathered members trailed off to one side 0.46 units apart | They stand right, left and far right of the leader, 0.62 units apart |

## Sources

Claude for Project Crystal authored the [indexed shapes, palettes and poses](../../art/roles/heroes.py). Everything is deterministic drawing code in a normalized body space. No image input, external art, reference sprite, random seed or new dependency. The designs do not copy another game's characters. A12 owns distribution clearance.

## Reproduce

```sh
python3 -B tests/assets/verify_heroes.py
python3 -B tests/chapter-01/verify_scenery.py --godot "$GODOT" --captures build/chapter-01/scenery
python3 -B tests/chapter-01/verify_cast.py --app build/chapter-01/FadingLight.app/Contents/MacOS/FadingLight
```

The first command checks 432 frames for size, footing, changing exposures and gear side. It rejects a walk frame with no sole. It also requires every facing to separate the four heroes better than the earlier designs, whose closest front pair differed by 17.8 percent of their combined silhouette. That number cannot measure appeal. The maintainer's playtest does.

## Limits

- Promoted looks, the Skiffhand and the Lanternist are not in Chapter 01. They keep their 32×48 [A02-S01](role-designs.md) designs and need this treatment before they appear beside these heroes.
- Battle poses belong to [#139](https://github.com/phongtrieungo/project-crystal-1/issues/139) and should start from these bodies.
- The tallest heroes are close to door height on screen. Gathered members overlap on a shared tile until the party moves.
