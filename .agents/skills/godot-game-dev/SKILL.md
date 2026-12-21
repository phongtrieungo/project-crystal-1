---
name: godot-game-dev
description: Build, debug or review Project Crystal Godot 4.6.1 scenes and typed GDScript at the native field boundary. Use for scene ownership, lifecycle, signals, input or snapshot integration. Skip for pure core logic, art production or story planning.
---

# Godot scene development for Project Crystal

Use this specialist within the [project workflow](../project-crystal-game-dev/SKILL.md). Leave issue coordination and the single PR review to that workflow. Work from the repository root. Follow the assigned scenario and [ADRs 002, 003, 016 and 017](../../../docs/adr/README.md). The Chapter 01 target is Godot 4.6.1 Compatibility on Apple Silicon with typed GDScript and the thin C extension.

## Find the scene that actually runs

Check [the staging tool](../../../tools/build_tideway.py) before editing a scene. The Chapter build stages scripts from several directories, generates field maps and changes the script on the staged main scene to `field.gd`. Opening the base project alone can show an earlier prototype. Keep changes in the owning sources. Verify that any new resource reaches the staged project. Never patch a temporary copy or edit generated maps to change collision.

Keep the controller responsible for one input path and one native session. Give disposable map geometry, actor visuals and HUD nodes explicit lifetimes. For example, [field.gd](../../../frontend/chapter/field.gd) replaces the island in `rebuild()` while the field controller survives. Remove an obsolete subtree before queuing it for deletion if the replacement must be active immediately. Avoid stale references in arrays, callbacks and deferred work.

Use a parent for tree lifetime. When saving a composed scene, set the appropriate ancestor as `owner` for children that must be serialized. Runtime-only children can stay unowned. Share immutable resources. Duplicate a material before per-instance changes and check nested resources if mutable data is still shared. Test a second instance for leakage.

## Trace a single field command

1. Start at `_unhandled_key_input` in [field.gd](../../../frontend/chapter/field.gd). Respect consumed UI input, key release, echo suppression, held-key repeat and focus loss. Avoid handling the same press through both a signal and a polling loop.
2. Follow `command(op: int, d: int)` into `dispatch(line: String) -> Dictionary`. At the dynamic boundary, narrow Variant values and validate the response shape before using new fields. Treat errors and rejected commands explicitly. Keep typed callbacks and typed scene state outside that boundary.
3. Inspect [field_bridge.c](../../../frontend/extension/field_bridge.c) and the [public ABI](../../../core/include/crystal_field.h). C decides collision, contact, RNG, turns, rewards and restore validity. Reject a GDScript tile precheck that suppresses a native command, a local random roll for gameplay or a second dispatch from an animation callback. Send the intent once and consume the returned result.
4. Present each snapshot and its event in command order, including failures. For this ABI each successful step yields one event. Read status before announcing success. Use `sync_field`, `spot` and the HUD for display. Keep camera smoothing, movement interpolation and playback speed independent of core ticks. Preserve profile identity and [isolated field saves](../../../docs/knowledge/chapter-01-field.md).

For a concrete trace, start profile 1 or 2 at Lantern Ford. One Up press sends `step 0 0`. Expect tick 1, event 1, leader tile (15, 10) and scene target (15.5, 0, 10.5). The next Up hits the tower. Expect status 16, event 0, unchanged canonical bytes and blocked feedback. Derive other expectations from the assigned scenario.

## Diagnose a repeat after re-entry

Count listeners, emitted intents, native results and view updates separately. A second callback can belong to a detached but still live node. Reproduce with an old instance kept alive, a replacement, and removal and re-addition of that same replacement. Exercise input again while all listeners are detached.

For a publisher that outlives the listener, assign the source and a stable callable before entry. Pair subscription with cleanup as in the [tested Listener](../../../tests/godot-workflow/scene.gd).

```gdscript
var source: Signal
var receive: Callable

func _enter_tree() -> void:
    if not source.is_connected(receive):
        source.connect(receive)

func _exit_tree() -> void:
    if source.is_connected(receive):
        source.disconnect(receive)
```

Keep the exact callable when binding arguments or using a lambda. Disconnect the prior source before replacing it. Guard against a freed publisher if its lifetime is shorter. Use `_ready` for first-time child setup. It normally runs only once per instance, so cleanup on exit combined with setup only in `_ready` can leave the reattached node silent. Do not restart the native session merely to reconnect signals.

## Verify the affected path

For a Chapter 01 field or lifecycle change, use the [native check](../../../tests/chapter-01/verify_field.py) and the [GW-02 exercise](../../../docs/knowledge/godot-scene.md) as applicable.

```sh
python3 -B tests/chapter-01/verify_field.py
python3 -B tests/godot-workflow/verify_scene.py --godot "$GODOT"
```

Inspect the first divergent layer. For a missing bridge, verify the pinned editor, generated interface, ARM64 library and extension registration before debugging the parser. For a wrong event, compare the same command with the native result. For correct events with a wrong view, inspect node lifetime, snapshot order, transforms and redraw.

Record the first failing case, corrected replay, exact revision, environment, tested profiles and gaps. Headless tests exercise logic. Use the [field handoff](../../../docs/knowledge/chapter-01-field.md) for a packaged route when required. Reserve visual claims for rendered inspection.
