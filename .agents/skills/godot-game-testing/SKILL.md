---
name: godot-game-testing
description: Verify Project Crystal Chapter 01 field, rendered walk and offline Mac export claims. Use for replay evidence, profile divergence, event order or isolated save recovery. Leave visual composition, performance profiling and game design to their owners.
---

# Verify the evidence for each claim

Follow the [project workflow](../project-crystal-game-dev/SKILL.md). Start from a clean checkout of the exact candidate. Work from the repository root with public synthetic inputs. Use the [GW-04 recipe](../../../docs/knowledge/godot-testing.md) for commands, tool pins, fixture provenance and cleanup. Run only the layers the claim requires. A full GW-04 comparison needs all of them.

## Identify what actually ran

| Evidence | Supported claim | Boundary |
|---|---|---|
| [Field verifier](../../../tests/chapter-01/verify_field.py) without `--app` | Native C bridge in Classic and Enhanced, directed exits, gates, contact, collision and invalid loads | No scene, filesystem recovery or export |
| [Walk verifier](../../../tests/assets/verify_walk.py) without `--godot` | Original strip validation and equal native zone, trail and facing histories for both profiles | No rendered frames, ordered event comparison or package |
| [Scene exercise](../../../tests/godot-workflow/verify_scene.py) | Headless Godot listener teardown, press and release through the field handler and native responses | No rendered output or OS keyboard coverage |
| Walk verifier with `--godot` | Compatibility renders one shared history after both profiles agree. Check six runs, 5,148 anchors, 48 cast and 286 step captures | Standalone trial. Playback speed differs from pixel scale. No proof of sprites in the shipped field |
| Field verifier with `--app` | Network-denied exported processes, Classic route compared with C, restart and recovery, Enhanced save and reload | Enhanced has separate save coverage. Do not extend the full route claim to it |
| [Event probe](../../../tests/godot-workflow/verify_events.py) | Offline packaged walk and blocked step compared with C in both profiles | Two inputs per profile, headless |

## Challenge the result

1. Record the SHA, platform, compiler, Python, editor version, renderer and export template provenance. Check that the exported executable was built from this same checkout. A successful build alone proves no replay. Treat a missing template or graphical desktop as a gap for the corresponding claim.
2. Require the executed command, exit status and completion evidence. Reject a walk pack hash alone as rendered or packaged proof. Inspect fresh captures for visual claims using the [composition skill](../godot-hd2d-art/SKILL.md). Never approve a new baseline to hide a difference.
3. Compare each profile with its own native run from the same start and ordered inputs. Compare status, event, canonical bytes, map and facing at each step before checking camera or animation. A lost event fails even when final bytes agree. For a blocked second Up expect status 16, event 0 and unchanged bytes. A walk trial stop holds the last snapshot.
4. Stop at the first divergence. Report the smallest input prefix, profile, step, expected and observed field, command, exit and affected layer. If C agrees but presentation differs, trace dispatch with [Godot scene development](../godot-game-dev/SKILL.md). Repeat the unchanged fixture after correction. Keep failed evidence and state which claims remain untested.
5. Preserve the temporary save boundary. Use the verifier’s fresh processes and test directories. Never point the damage or recovery cases at player data. Return results and coverage limits to the project reviewer.
