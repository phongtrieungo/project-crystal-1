---
name: godot-animation
description: Plan, debug or review Project Crystal party movement and event-driven battle animation in Godot. Use for atlas frames, pivots, turns, follower spacing, gear mirroring, playback speed and interrupted actions. Leave camera composition, production art and combat rules to their owners.
---

# Animate from committed events

Follow the [project workflow](../project-crystal-game-dev/SKILL.md). Use the [scene boundary](../godot-game-dev/SKILL.md) for typed GDScript and [HD-2D guide](../godot-hd2d-art/SKILL.md) for projection. Keep an ordered queue of semantic events separate from the currently playing pose. C owns position, turns, targeting, damage, charges, RNG and rewards. Use elapsed presentation time to select frames. Never dispatch a gameplay command from a frame, timer or animation completion.

## Party movement · #138

Use the [field motion contract](../../../docs/knowledge/field-motion.md) and [walk trial](../../../tests/assets/walk_trial.gd). Resolve the role and promotion tier before playing. Validate the 256×192 atlas as eight columns by four rows of 32×48 cells with nearest sampling and a (16,48) sole pivot. Core north, east, south, west map to rows 2, 3, 0, 1. Reject an absent direction or shifted pivot before playback.

- Rest on column 0 for 1,440 ms and blink on 1 for 120 ms. For a committed step, interpolate the old foot to the new one over columns 2–5 at 80 ms each. At rest hold the last snapshot. A blocked move never invents displacement.
- For a quarter turn use 6 on the old row and 7 on the new row for 60 ms each. A reversal passes through an adjacent facing. Preserve facing on stationary followers. Take each follower’s endpoints from its own successive trail entries. Allow shared tiles during reversal and at doors. Snap everyone to the native landing on map change and discard the previous interpolation.
- Sort by foot depth and give the leader priority on ties. Check the sign crossing in the trial. Its 40×30 display spacing is specific to that camera. Keep the approved one-unit world tile.
- The current west profile mirrors the whole east frame. Check the rod, grip, sleeve and face together. A handed weapon or readable emblem may need a separate side drawing. Keep the anchor fixed and avoid a second flip in Godot.

## Battle actions · #139

Treat the [battle atlas story](https://github.com/phongtrieungo/project-crystal-1/issues/139) as pending. Plan 64×64 cells around (32,64). Map semantic actors and targets to ready, attack, cast, impact, incapacitated and victory clips. Reject an unmapped action in validation. In a running view, log missing art, preserve the event and reconcile to the current snapshot. A weapon trail may move inside the frame while the root stays planted.

For the [training fixture](../../../tests/phase-03/verify_training.py), charge spent identifies the caster, hit identifies the target, and wait belongs to the next actor. Preserve order even within one tick. On interruption, invalidate the old completion callback, stop its clip and keep pending events. Consume each once, then select the pose from the latest snapshot. A delayed completion must never override incapacitation or allow another turn. When skipping motion, shorten the visual hold while consuming the same queue.

## Verify

Run the [GW-05 comparison](../../../docs/knowledge/godot-animation.md) and use the [testing skill](../godot-game-testing/SKILL.md) to separate native, headless and rendered claims. Compare ordered payloads and canonical state within each profile at 1× and 2×. Reject missing, duplicate or reordered events even when the final hash matches. Report the first divergent command, actor, tick, speed, expected and actual cue, revision, environment and remaining visual gaps.
