---
name: godot-audio
description: Design or review Project Crystal Godot music, ambience, event effects and offline sound packs. Use for bus routing, repeated scene cues, loop seams, mute and pause behavior or visual equivalents for critical sounds.
---

# Check a field mix

Follow the [project workflow](../project-crystal-game-dev/SKILL.md). Identify the route, core event, audible response and visible equivalent. Use the [GW-09 field exercise](../../../docs/knowledge/godot-audio.md) for a synthetic example. Follow [A10](../../../specs/assets/README.md) for separately assigned production work. Document original synthesis or composition and source revision. Exclude reference recordings and external samples.

## Map the event once

- Use typed GDScript and the existing C bridge. Consume ordered committed events. Never advance rules, objectives, timers or RNG from playback, animation or a finished callback.
- Give each music or ambience loop one owner. Keep it across compatible maps or fade the old voice out and stop it. Cancel stale fades on rapid returns. Connect scene listeners once and disconnect on exit. Suppress redraw and restore echoes without dropping legitimate repeated events.
- Route Music, Ambience and SFX separately to Master. Verify bus names and sends, isolate each bus, then check the sum for clipping and masked warnings. Limit simultaneous effects deliberately. Keep UI feedback independent if it must work during pause.
- Save the playhead or pause streams when pausing the field. Resume once without replaying entry cues. Test pause during a fade and re-entry while muted. Restore user gains on unmute without flushing a backlog of effects.
- Drive text, icons or telegraphs from the same event regardless of bus state or file availability. Verify muted and sound-on command, event and state parity per profile. Confirm legibility in a rendered run before claiming it.

## Listen and package

Listen through several loop boundaries, rapid exits and two returns. Check the cue count, relative levels, clicks, silence, clipped tails and fade continuity. Record output path and whether this was a captured mix or a physical device. Report missing listening evidence explicitly.

Check imported resources and dynamically named files in the actual export preset. Use case-exact paths. Launch offline away from source and caches and replay from a clean profile. Remove one cue in a disposable pack to prove detection and check the visible fallback independently. Distinguish a mounted test pack from an exported game. Use [Godot testing](../godot-game-testing/SKILL.md) for package or save claims. Record revision, engine, device, cases, first failure, fix and remaining gaps. Keep raw mixes local.
