# Chapter 01 design direction

[Tracker #229](https://github.com/phongtrieungo/project-crystal-1/issues/229) · [Milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/21) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/19)

The maintainer approved these directions on 2026-12-20. The four stories cover design reviews after [Godot workflow acceptance](https://github.com/phongtrieungo/project-crystal-1/issues/228). They leave the [chapter contract](README.md), [map triggers](maps.md), evidence fixtures and playable build unchanged. Before changing behavior, assign the work separately and review versioned scenarios, expected results and failure checks.

## DD-01 · Lantern Ford at dusk

[Art review #230](https://github.com/phongtrieungo/project-crystal-1/issues/230) builds on the [approved art guide](../../docs/art-direction/hd-2d.md). Keep original expressive pixel characters on textured low-poly terrain. Use the layered elevations and compact building silhouettes of tactical RPGs to make routes legible. Keep free exploration and party-based combat.

Frame the dark beacon against the sky. Lead the eye from the square to Keeper’s Hall with lit windows, then downhill to the ferry by reflected lantern light. Timber roofs, stone steps and overlapping docks give the village depth. Use warm light against cool water, contact shadows and restrained atmospheric effects. Both profiles share the art. Create original designs, layouts, textures and animations.

Review a proposed composition at 1× and 2× with the approved 45° yaw, 40° elevation, 32×32 ground tiles and 32×48 walkers. Trace the hero’s feet, doors, stairs and shoreline with foreground roofs and reduced effects. Reject any design that hides an exit, relies solely on color or changes collision to fit the art.

## DD-02 · Ordinary encounters and story gates

[Encounter review #231](https://github.com/phongtrieungo/project-crystal-1/issues/231) owns the paired rule design. For ordinary encounters, Classic uses random checks on eligible exploration steps. Enhanced uses visible enemies with readable detection and a chance to avoid contact. This supersedes the proposed Enhanced frequency slider. Neither profile promises exact reference parity.

| Situation | Expected design outcome |
|---|---|
| Cross an ordinary danger zone | Compare a seeded Classic route with an Enhanced detour around a patrol. Avoiding contact in Enhanced produces no hidden random battle. |
| Approach an active enemy | Specify warning, detection, pursuit, contact and disengagement. Distinguish passive, territorial, aggressive and patrol behaviors. Give ambushers a readable cue. Review rear approaches and initiative separately before assigning bonuses. |
| Enter Reedwood or face the Warden | In both profiles keep the authored prowler on entry and the adjacent Warden challenge after mirror alignment. Protect each trigger from simultaneous ordinary encounters. Preserve the first level and lens rewards. |
| Flee, retry or reload | Return fleeing players to the safe tile without payment or an immediate forced loop. Restore RNG, inventory, party and flags together on retry. Define ordinary respawn conditions and save compatibility. Never revive a defeated story boss or duplicate a reward. |

The C core owns encounter state and outcomes. Define detection ranges, pursuit limits, step checks, cooldowns and persistence in paired fixtures before implementation. Keep existing profile IDs and save validation intact. Any schema change needs a separate version and migration decision.

## DD-03 · From field to battle and back

[Battle review #232](https://github.com/phongtrieungo/project-crystal-1/issues/232) combines DD-01 and DD-02. Storyboard the prowler in Reedwood and the Warden in Echo Cave. Show the warning, lock field input, stage four heroes, move the camera into an environment-matched arena, then hand control to the turn-based battle menu. Carry recognizable landmarks, lighting and sound across the cut.

Trace victory, flee, defeat and retry through ordered core events. Return to the correct location and restore focus once. Compare the normal transition with reduced motion and accelerated playback. Reject double input, a second payout, lost cues or any change in resolved turns, RNG or flags. The camera never decides combat timing.

Use the [Enhanced Combat plan](enhanced-combat.md) when reviewing DD-03. Show the reaction cue and fallback without requiring a timed press. Camera movement cannot decide whether a defense succeeds.

## DD-04 · Early portability rehearsal

[Platform plan #233](https://github.com/phongtrieungo/project-crystal-1/issues/233) uses the DD-03 route as a common workload. Plan the trial now. Run it only after a playable Mac chapter route, target-specific authorization under [#106](https://github.com/phongtrieungo/project-crystal-1/issues/106) and a separate assignment. Build and package the native core and thin extension for each target architecture. Test an installed game offline.

| Candidate | Proposed checks and targets |
|---|---|
| Windows x86-64 | Clean installation, native DLL loading, keyboard and controller navigation, window scaling, local save and restart. Target 60 FPS at 1080p. |
| Android ARM64 | Packaged ARM64 shared library, landscape touch controls, controller, readable UI, suspend, resume, process death and offline restore. Target stable 30 FPS minimum and 60 preferred. Reduce lights, shadows and particles while preserving cues. |

For both, name the device, OS, toolchain, build revision, renderer, resolution and measurement window. Compare the village, encounter, return and restored state against the same Mac inputs for each profile. Report missing binaries, divergence, frame pacing, memory and recovery failures separately. These are design targets. [Phase 04](../phase-04/README.md) retains release qualification under PH4-T02 and PH4-T04.

## Review and handoff

Record the reviewed revision, a passing and a failing walkthrough per decision, remaining questions and owner. Run the existing planning checks described in each issue. They cover earlier inventories and fixtures only. Human review evaluates these designs. Production changes, new tools, builds and distribution require separate authorization.
