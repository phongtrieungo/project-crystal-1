# Development roadmap

| Phase | Deliverable | Exit decision |
|---|---|---|
| 0 · Technical discovery | Pinned candidate inventory, ARM64 tests, headless state trace, provenance review and browser experiment | Maintainer records adopt, selectively refactor and retest, or defer. Resolve frontend separately. |
| 1 · Core proof | Synthetic command/replay harness, local content import and one semantic world/battle trace | Demonstrate repeatability, recovery and an engine-independent test. |
| 2 · Cornelia prototype | Four-character party through the bridge, one HD-2D town and battle, save/load and a tested enhancement | Pass the [prototype acceptance route](../backlog/prototype.md). |
| 3 · Campaign coverage | Extend maps, vehicles, classes, spell charges, equipment, encounters and quest flags region by region | Accepted the [Tideway prototype](knowledge/phase-03-proof.md) through the ending on Apple Silicon. Reference parity remains unresolved. |
| 4 · Platform and release | Device-specific controls/storage, quality profiles, accessibility, original/licensed assets and distribution review | Claim support only for tested builds. Publish engine, tools and cleared content with notices. |

Sequence work by evidence. Re-estimate after the core decision and after measuring the cost of producing the first complete HD-2D environment.

## Chapter production

[Chapter 01 · The Fading Light](../specs/chapter-01/README.md) uses the Phase 03 prototype as a behavioral baseline. The [12 chapter stories](https://github.com/users/phongtrieungo/projects/9/views/17) draw on the original asset work. Test the village, forest combat, cave and complete journey on Apple Silicon. The maintainer records the chapter decision on [#193](https://github.com/phongtrieungo/project-crystal-1/issues/193). Phase 04 retains platform and distribution decisions.
