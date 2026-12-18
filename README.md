# Project Crystal

Project Crystal is a non-commercial JRPG engine in development. It pairs a deterministic C core with an HD-2D presentation. The original NES *Final Fantasy I* is a behavioral reference for four-member parties, spell charges and exploration. The public prototype uses original characters, locations and test data.

[Wiki](https://github.com/phongtrieungo/project-crystal-1/wiki) · [Roadmap](docs/development-roadmap.md) · [Milestones](https://github.com/phongtrieungo/project-crystal-1/milestones) · [Active work for Project members](https://github.com/users/phongtrieungo/projects/9/views/2)

## What works today

**Phase 03 is complete.** The [Tideway Mac playtest](docs/knowledge/tideway-desktop.md) connects 15 regions from Lantern Ford to Dawn Beacon. Build the local Apple Silicon app to play Classic or Enhanced offline with field saves. See the [accepted campaign evidence](docs/knowledge/phase-03-proof.md) and [completed stories](https://github.com/users/phongtrieungo/projects/9/views/3).

The accepted [Lantern Ford prototype](docs/knowledge/phase-02-proof.md) runs on Apple Silicon macOS. Form a party, shop and equip, fight a seeded encounter, unlock a crossing, then save, restart and cross offline. The Godot 4.6.1 prototype shows the town and battle. The [browser experiment](docs/knowledge/frontend-feasibility.md) covers a small integration test. Release support for each platform still needs verification.

## Run the native checks

From the repository root on Apple Silicon macOS, use a C99 compiler, Make and Python 3. These checks use synthetic fixtures and need neither a ROM nor Godot.

```sh
make phase01-check
make phase02-integrated-check
```

The first command checks the public interface, replay, recovery and import. The second exercises the opening route through `PH2-P10`. For the separate rendered scene check (`PH2-P08`), see the [pinned Godot instructions](docs/knowledge/phase-02-proof.md#public-machine-verifiable-definition-of-done).

## Current work

| Track | Scope | Follow progress |
|---|---|---|
| Chapter 01 · The Fading Light | [Story and game design](specs/chapter-01/README.md) for a walkable village, forest and two-floor cave. First playtest target is Lantern Ford. | [Chapter #193](https://github.com/phongtrieungo/project-crystal-1/issues/193) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/17) |
| A01–A12 · Original assets | 36 stories cover style, characters, environments, effects, interface, music, integration and rights review. The [planning contract](https://github.com/phongtrieungo/project-crystal-1/pull/133) defines how to check the evidence. | [Asset roadmap](https://github.com/phongtrieungo/project-crystal-1/wiki/Asset-production) · [Start at A01](https://github.com/phongtrieungo/project-crystal-1/issues/120) |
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
