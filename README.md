# Project Crystal

Project Crystal is a non-commercial JRPG engine in development. It pairs a deterministic C core with an HD-2D presentation. The original NES *Final Fantasy I* is a behavioral reference for four-member parties, spell charges and exploration. The public prototype uses original characters, locations and test data.

[Wiki](https://github.com/phongtrieungo/project-crystal-1/wiki) · [Roadmap](docs/development-roadmap.md) · [Milestones](https://github.com/phongtrieungo/project-crystal-1/milestones) · [Active work for Project members](https://github.com/users/phongtrieungo/projects/9/views/2)

## Play Chapter 01 · The Fading Light

**Available now on Apple Silicon Macs.** Name your party of four, hear the last ferry ring and explore Lantern Ford. Find Sen in the teal-roofed Keeper’s Hall, visit the outfitter and the inn, then take the forest pass through the north gate to Reedwood. Allow about five minutes. The first prowler stops the party. Press **Esc** to step back. Combat and the ferry rescue are still in development. Enemy art is temporary.

From the repository root, use Python 3, Apple command line tools, the official Godot 4.6.1 stable editor and its matching macOS export template. Replace the two paths below with your local paths. No ROM is required.

```sh
export GODOT=/path/to/Godot.app/Contents/MacOS/Godot
export TEMPLATE=/path/to/templates/macos.zip
python3 -B tools/build_tideway.py --chapter --godot "$GODOT" --template "$TEMPLATE"
open build/chapter-01/FadingLight.app
```

Walk with **WASD** or the **arrow keys**. Walk into a door or person to face it, then press **E**. **Tab** opens the party menu with equipment and saves. **F5** saves at once and **R** toggles reduced motion. The gold diamond marks the leader. Classic and Enhanced have separate saves. Older chapter saves upgrade when you continue. Prototype saves stay separate.

[Playtest walkthrough](https://github.com/phongtrieungo/project-crystal-1/wiki/Chapter-01) · [Rules, saves and checks](docs/knowledge/chapter-01-village.md) · [Chapter progress](https://github.com/phongtrieungo/project-crystal-1/issues/193)

## Where Chapter 01 is heading

The last ferry is somewhere beyond the bend. Four travelers set out to bring back the light. As the campaign unfolds, their choices will test how much of their future they can change. The full storyline is still in planning.

[Campaign overview](https://github.com/phongtrieungo/project-crystal-1/wiki/Campaign-Narrative) · [Narrative milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/23) · [Design stories](https://github.com/users/phongtrieungo/projects/9/views/21)

Lantern Ford will pair expressive pixel characters with layered terrain, lantern light and textured 3D buildings. Classic will use random encounters in ordinary danger zones. Enhanced will let players spot and avoid roaming enemies. Both keep the scripted prowler and Warden encounters, with a short transition into turn-based battles that match the surroundings.

The current Mac playtest still ends at the prowler. Early Windows x86-64 and Android ARM64 trials are planned once the chapter route is playable. Neither platform has been qualified.

[Four design decisions](specs/chapter-01/design-decisions.md) · [Design tracker #229](https://github.com/phongtrieungo/project-crystal-1/issues/229) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/19)

### Enhanced Combat planning

Choose Guard on your turn, use Cover to protect an ally or cast Reflect against eligible spells. Optional timed reactions will let players Deflect a strike or land a Perfect Guard, with Counterattack available in qualifying situations. The plan keeps Chapter 01 beatable without timed inputs and preserves Classic rules. These defenses are still in design.

[Combat plan](specs/chapter-01/enhanced-combat.md) · [Milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/22) · [Design stories](https://github.com/users/phongtrieungo/projects/9/views/20)

## Preview character movement

The [animation preview](https://github.com/phongtrieungo/project-crystal-1/wiki/Asset-production#preview-character-movement) shows all six classes, their promoted looks and three townspeople walking, turning and idling in four directions. The playable chapter uses newer [hero and resident designs](docs/knowledge/hero-designs.md) drawn from each character's story.

On Apple Silicon, use the same Godot editor and command line tools as above. The preview needs no export template. From the repository root run

```sh
python3 -B tests/assets/verify_walk.py --godot "$GODOT"
```

The first output line gives the temporary folder. Inspect `cast-00.png` through `cast-47.png` for the full cast and `step-000.png` through `step-285.png` for a party crossing the village and entering Keeper’s Hall. These are numbered frames from a separate Godot scene.

[Heroes](docs/knowledge/hero-designs.md) · [Class designs](docs/knowledge/role-designs.md) · [Frame layout and timing](docs/knowledge/field-motion.md) · [Offline asset packs](docs/knowledge/asset-pack.md)

## Earlier prototypes

**Phase 03 is complete.** The [Tideway Mac playtest](docs/knowledge/tideway-desktop.md) connects 15 regions from Lantern Ford to Dawn Beacon. Build the local Apple Silicon app to play Classic or Enhanced offline with field saves. See the [accepted campaign evidence](docs/knowledge/phase-03-proof.md) and [completed stories](https://github.com/users/phongtrieungo/projects/9/views/3).

The accepted [Lantern Ford prototype](docs/knowledge/phase-02-proof.md) runs on Apple Silicon macOS. Form a party, shop and equip, fight a seeded encounter, unlock a crossing, then save, restart and cross offline. The Godot 4.6.1 prototype shows the town and battle. The [browser experiment](docs/knowledge/frontend-feasibility.md) covers a small integration test. Release support for each platform still needs verification.

## Run the native checks

From the repository root on Apple Silicon macOS, use a C99 compiler, Make and Python 3. These checks use synthetic fixtures and need neither a ROM nor Godot.

```sh
make phase01-check
make phase02-integrated-check
python3 -B tests/chapter-01/verify_field.py
```

The first command checks the public interface, replay, recovery and import. The second exercises the opening route through `PH2-P10`. The Chapter 01 check uses staged saves to test all 22 directed crossings across 11 maps in both profiles, including areas beyond the playable route. For the separate rendered scene check (`PH2-P08`), see the [pinned Godot instructions](docs/knowledge/phase-02-proof.md#public-machine-verifiable-definition-of-done).

## Current work

| Track | Scope | Follow progress |
|---|---|---|
| Chapter 01 · The Fading Light | [Story and maps](specs/chapter-01/README.md) and [field movement](https://github.com/phongtrieungo/project-crystal-1/pull/208) are merged. The [village playtest](https://github.com/phongtrieungo/project-crystal-1/issues/199) is [playable](docs/knowledge/chapter-01-village.md) with party setup, shopping, rest and saves. Fights come next. | [Chapter #193](https://github.com/phongtrieungo/project-crystal-1/issues/193) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/17) |
| A01–A12 · Original assets | A01 and A03–A05 are complete. A02 has delivered character designs, field animation and [battle actions](docs/knowledge/battle-actions.md) for the four Chapter 01 heroes. Promoted looks and two classes remain in [#301](https://github.com/phongtrieungo/project-crystal-1/issues/301). A06 has its first four [opponent designs](docs/knowledge/foe-designs.md). Their animation is next. See the [12-phase contract](specs/assets/README.md). | [Asset roadmap](https://github.com/phongtrieungo/project-crystal-1/wiki/Asset-production) · [Characters #121](https://github.com/phongtrieungo/project-crystal-1/issues/121) |
| Phase 04 · Platforms and release | The [release contract](https://github.com/phongtrieungo/project-crystal-1/pull/104) covers six target environments, accessibility, storage, performance and distribution. | [Release #26](https://github.com/phongtrieungo/project-crystal-1/issues/26) · [Project view](https://github.com/users/phongtrieungo/projects/9/views/4) |

[A12 clearance](https://github.com/phongtrieungo/project-crystal-1/issues/169) feeds [packaging](https://github.com/phongtrieungo/project-crystal-1/issues/117). The [release decision](https://github.com/phongtrieungo/project-crystal-1/issues/118) uses the completed [campaign verification](https://github.com/phongtrieungo/project-crystal-1/issues/99). Project views require access. Public issue pages list the same work and its dependencies.

## Contributor guide

| Goal | Start here |
|---|---|
| Understand gameplay and art | [Product specification](docs/product/specification.md) · [HD-2D direction](docs/art-direction/hd-2d.md) · [Prototype backlog](backlog/prototype.md) |
| Check the design and its limits | [System design](docs/architecture/system-design.md) · [Architecture decisions](docs/adr/README.md) · [Technical evidence](docs/knowledge/technical-concept.md) |
| Investigate reference behavior | [macOS discovery setup](docs/setup/macos.md) · [Upstream audit](research/upstream_audit/plan.md) · [Research workflow](research/reverse-engineering/workflow.md) · [Behavior template](specs/behavior-template.md) |
| Pick up and verify a story | [Agent instructions](AGENTS.md) · [Tracking](docs/knowledge/tracking.md) · [Testing](docs/testing.md) · [Review gates](docs/knowledge/review.md) · [Knowledge base](docs/knowledge/README.md) |

Keep ROMs, extracted media, private traces and saves outside the repository. Create original art and audio and document their sources. Public deliverables are limited to engine code, tools, specifications and cleared content. The working title and distribution license remain provisional.
