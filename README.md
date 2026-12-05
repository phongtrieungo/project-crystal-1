# Project Crystal

Project Crystal is a planned open-source, non-commercial JRPG remaster engine. The original NES Final Fantasy I supplies the behavioral reference. Four-member parties, spell charges and story-driven exploration carry into an HD-2D world with configurable enhanced rules. The working title and distribution license are provisional.

The [technical baseline](docs/knowledge/technical-concept.md) records discovery results for FF1-recomp and Godot 4. Check the [architecture decisions](docs/adr/README.md) for adoption status and the [Phase 01 card](https://github.com/phongtrieungo/project-crystal-1/issues/23) for current work. The first playable milestone runs from party creation through Cornelia, Garland and the bridge. Desktop leads delivery, with Android, iOS and Web included in the architecture from discovery.

| Question | Project document |
|---|---|
| What should players experience? | [Product specification](docs/product/specification.md) · [HD-2D art direction](docs/art-direction/hd-2d.md) |
| How do the pieces fit? | [System and repository design](docs/architecture/system-design.md) · [Decision records 001–018](docs/adr/README.md) |
| How does discovery start? | [macOS setup](docs/setup/macos.md) · [FF1-recomp audit](research/upstream_audit/plan.md) |
| How do we establish original behavior? | [Reverse-engineering workflow](research/reverse-engineering/workflow.md) · [Behavior specification template](specs/behavior-template.md) |
| What constitutes evidence? | [Testing strategy](docs/testing.md) |
| What ships first? | [Development roadmap](docs/development-roadmap.md) · [Prototype backlog](backlog/prototype.md) |
| What has been implemented and reviewed? | [Knowledge base](docs/knowledge/README.md) · [technical-concept](docs/knowledge/technical-concept.md) · [Three-gate delivery review](docs/knowledge/review.md) |
| How should agents work here? | [Agent instructions](AGENTS.md) · [Phase workflow and next assignment](docs/knowledge/review.md#phase-work-from-planning-to-handoff) · [GitHub tracking](docs/knowledge/tracking.md) |

Public deliverables are engine code, tools, specifications and cleared assets. A player supplies any supported game data locally. Public naming, licensing and third-party provenance require review before distribution.
