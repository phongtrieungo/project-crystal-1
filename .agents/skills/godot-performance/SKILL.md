---
name: godot-performance
description: Profile Project Crystal Godot frame pacing, rendering cost, memory growth, startup and map transitions on Apple Silicon. Use for repeatable baseline comparisons and regression diagnosis. Leave changes to quality, dependencies and budgets for separate approval.
---

# Diagnose a performance change

Follow the [project workflow](../project-crystal-game-dev/SKILL.md) and [testing boundaries](../godot-game-testing/SKILL.md). State one question, the suspected workload and the evidence that would disprove the hypothesis. Start with the [GW-08 paired probe](../../../docs/knowledge/godot-performance.md) for Lantern Ford. Use a playable build of the affected scenario for release decisions.

## Match the comparison

- Pin baseline and candidate commits. Record the physical Mac, chip, RAM, OS, power mode, display refresh, window and render resolution, VSync, frame cap, renderer, Godot and template versions, build type and profiler settings. Compare on the same device under similar thermal and background load. Keep the game visible. Avoid concurrent builds and captures.
- Fix the map, camera transform and projection, effects, profile, save or seed, party, ordered inputs and expected final state. Compare Classic and Enhanced separately. Use original public fixtures. Verify event and state parity before interpreting a speedup.
- Choose a warm-up, measurement interval, frame count and repeat count before collecting samples. Separate first visits from revisits. Alternate baseline and candidate order when investigating a change. Record outliers and interruptions. Repeat noisy pairs. Reject comparisons that silently change conditions or rely on average FPS alone.

## Localize the cost

| Question | Collect and check |
|---|---|
| Which frames stall? | Keep ordered frame intervals in ms and report count, p50, p95, p99 and worst spikes by workload. Annotate input, camera motion and transitions. Separate CPU submission, GPU work and presentation waits. A post-draw interval alone cannot identify the bottleneck. |
| What is being drawn? | At the same camera compare draw calls, primitives, visible objects and material changes. Inspect script and rendering profiler timelines around the same spike. Isolate one variable such as render scale or shadow count in an authorized experiment. Confirm the suspected cost moves with it. |
| Is memory retained? | Track process resident memory, engine allocations and graphics counters separately. Avoid adding overlapping unified-memory counters. Sample before, at peak and after return to the same settled scene. Repeat entry and exit, inspect live nodes, orphans, textures and cache ownership. A single delta cannot establish a leak. |
| Where does loading stall? | Mark launch, first draw and first accepted input separately. For a door, mark command, resource load, scene rebuild, first destination draw and regained control. Compare cold, warm and preloaded paths separately. Inspect synchronous loads and shader warm-up before proposing a fix. |

Use [Godot scene development](../godot-game-dev/SKILL.md) for resource lifetime and native dispatch. Keep gameplay ticks, RNG and event order independent of render speed. Confirm findings with instrumentation disabled when practical.

## Recommend a decision

Report raw evidence location, exact commands, differences per pair, uncertainty and untested scenes. Distinguish a measurement from a diagnosis. Compare the [product targets](../../../docs/product/specification.md) only under their stated conditions. Require repeatable measurements on representative hardware, matched visual and input checks, a rollback path and maintainer approval before adopting thresholds or lowering quality. Never turn this fixture's sample counts or injected faults into frame budgets.
