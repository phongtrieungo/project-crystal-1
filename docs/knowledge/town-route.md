# A04-S03 · Lantern Ford bridge trial

[Issue #145](https://github.com/phongtrieungo/project-crystal-1/issues/145) · [Towns and buildings #123](https://github.com/phongtrieungo/project-crystal-1/issues/123) · [Asset contract](../../specs/assets/README.md)

## Play the local scene

Use Apple Silicon, Apple command line tools, Python 3.15.2 and the official Godot 4.6.1.stable.official.14d19694e executable. Set GODOT to its path. Keep TMPDIR outside Git. The launcher compiles a temporary GDExtension and starts a silent 960×720 Compatibility window. Add `--enhanced` for Enhanced@1.

```sh
python3 -B tests/assets/verify_town_route.py --godot "$GODOT" --play
```

Press once per action and wait for the next prompt. L changes lighting. R resets the trial. Close the window to leave.

1. From the west approach press Right twice. Greet the merchant with Enter in the furnished house. Left returns to the keeper.
2. Go Down, then Right three times. Press Enter when prompted to attack. Try Down at the bridge and check the locked message.
3. Go Left twice and Up to the guardian. Fight with Enter. Return Down, Left, Up. Talk to the keeper twice with Enter. Check that the second conversation leaves the balance unchanged.
4. Go Down, Right three times and Down across the river. Look for the far-bank message. Press R to restart.

The [Phase 02 native quest](../../specs/phase-02/README.md) owns moves, fights, coins and passage. Each key selects a native route edge or action. The merchant lives at the shop node. The other buildings are scenery. The town does not modify the Chapter 01 ferry dock, campaign progression or saves.

## Sources

Codex for Project Crystal authored the [street and bridge assembly](../../art/town/town.gd), [route controller](../../art/town/route.gd), [keyboard trial](../../tests/assets/town_trial.gd) and [native comparison](../../tests/assets/verify_town_route.py). The merchant house reuses the original west room layout for visual staging. The [interior](interiors.md), [exteriors](exteriors.md), [field sprites](field-motion.md), [vegetation](forest.md) and [river shader](water.md) all come from this project. Seed 7 belongs to the native fixture. Layout is fixed. No external art, extracted content, new dependencies or publication. Keep captures and binaries local.

## Reproduction

```sh
python3 -B tests/assets/verify_town_route.py --godot "$GODOT"
python3 -B tests/assets/verify_exteriors.py --godot "$GODOT"
python3 -B tests/assets/verify_interiors.py --godot "$GODOT"
python3 -B tests/phase-02/verify_quest.py
python3 -B specs/assets/check.py --case A04-S03 tests/assets/town-route-report.json
```

Expect exit 0. The last command checks metadata only. A report with unknown origin must exit 1. The first command runs both profiles at a fixed 60 Hz simulation step. For each profile compare both lighting variants to a separate direct native run through the same C transport. Compare every command, response, event list and post-animation snapshot. Inspect the printed output folder for the entrance, keeper, bridge and far bank. The camera uses 45° yaw and 40° elevation at 32 pixels per unit outdoors and 64 indoors.

## Regressions

- At the locked crossing, deliberately hide the barrier. Reject disagreement with native inspection, then attempt the crossing with the misleading view still present. Require status 23, unchanged native state and restoration of the barrier. Check red rail pixels at the locked and open approaches.
- Count exactly one unlock, one nine-coin reward and one crossing. The second keeper conversation preserves the open quest and balance. The party reaches the far bank with 22 coins.
- A lamp at (14,11) initially hid up to 472 leader pixels at Willow Bend. Move foreground props away from the walk, give the leader priority at the conversation points and snap the billboard to display pixels. Sample opaque leader pixels against the directional sheet during movement and at stops with the A01 five-level RGB tolerance.

This trial checks a single visible leader and keyboard events in the editor runtime. Party followers, free tile movement, a full battle presentation, hardware input, performance and a packaged campaign route are outside the verification.

## Digests

SHA-256 for the two scene sources. The PR records per-profile hashes over the concatenated binary SHA-256 digests of the 15 PNGs per lighting variant in filename order.

```text
b6cfe1b0d2deb8a4fa612607ff3c45f04915505398adcd697aaddcefe1d78772  art/town/town.gd
c1b5f29f54aa0860612fc51351ec2de286e48cb07106edce09de7a7cc3957210  art/town/route.gd
```
