# Architecture decision records

Accepted design records specify constraints. Proposed records require evidence and a maintainer decision. Supersede a record with a dated successor when its assumptions change.

## ADR-001 · Reuse FF1-recomp conditionally

**Proposed.** Avoid unnecessary reimplementation. Review every mandatory probe in the [audit plan](../../research/upstream_audit/plan.md). Record the exact commit and disposition before pinning any code.

### Phase 01 recommendation for maintainer disposition

**Pending decision.** [Phase 0 card #22](https://github.com/phongtrieungo/project-crystal-1/issues/22) records four completed audits. [Specification review #28](https://github.com/phongtrieungo/project-crystal-1/issues/28) accepted the [Phase 01 contract](../../specs/phase-01/README.md) at `e7af6d5310d7f50940953060dd13f6ad6ecbac35`. Neither records core adoption. [Work issue #29](https://github.com/phongtrieungo/project-crystal-1/issues/29) owns the disposition.

**Recommendation.** Defer reuse of [FF1-recomp at the audited revision](https://github.com/elripalda/ff1-recomp/tree/0363a853f594625bbb5832f355f6f422e72f05f5) and authorize an independently authored native core for [#30](https://github.com/phongtrieungo/project-crystal-1/issues/30). Its source of behavior is the merged Phase 01 contract and its original synthetic corridor. The first assignment covers the versioned public C ABI, lifecycle, command, tick, snapshot, ordered events and thin headless adapter. Verify ABI-01, a separately compiled public-header client, version rejection, ownership, empty second drain and renderer-free linkage. Replay, persistence and import retain their separate assignments and dependencies. This proof establishes no NES parity, private import result or platform support. ADR-002 and ADR-011 retain their existing status.

| Reviewed evidence at the pinned revision | Consequence for the decision |
|---|---|
| [#1 native build](../../research/upstream_audit/apple-silicon-build.md) found 468 logic and 43 scene checks passing with the private reference on ARM64. Apple Clang rejected the stock aggregate link. The SDL-free shared core linked after a local flag change. | A native proof is plausible. Stock native build reproducibility remains open. |
| [#2 replay](../../research/upstream_audit/headless-replay.md) matched 2,786 sampled rows across fresh runs and an explicitly reseeded restore. Stock SRAM restored zero RNG counters and diverged at the checkpoint. Semantic reads used internal symbols and inferred events. | Require a public semantic ABI and explicit deterministic state, including RNG and transient encounter state. The experiment did not verify a complete gameplay checkpoint. |
| [#3 browser](../../research/upstream_audit/browser-feasibility.md) matched 24 synthetic native/Wasm steps. Chrome restored a synthetic checkpoint through the Godot JavaScript bridge. | Web GDExtension and gameplay persistence remain unverified. No frontend decision is needed here. |
| [#4 provenance](../../research/upstream_audit/source-provenance.md) matched 98 SDL files to the official MinGW archive. A synthetic release ZIP omitted the port's root MIT notice. The exact disassembly revision and basis for redistributing selected port files remain unknown. | The verified SDL origin applies only to that bundle. A linker fix or a restored notice would leave port lineage unresolved. |

**Reuse boundary.** Under the recommended path, copy no candidate code, tests, generated headers, tables, layouts, assets or packaging routines. Use Project Crystal specifications and cleared synthetic fixtures. Keep reference checkouts, ROMs, decoded data, saves, screenshots and raw traces outside the repository and distributable packages.

**Alternatives.** To pursue candidate reuse, first obtain the exact source lineage and a reviewed path allowlist with a redistribution basis and notices. Isolate the native build, public ABI and checkpoint corrections, rerun the failed probes on the exact revised source, and verify the release inventory before reconsidering adoption. Immediate adoption lacks that evidence. Deferring both paths leaves #30 blocked.

**Handoff.** The maintainer records the selected path on #29 and reconciles #22. Keep #30 blocked until a reviewed ADR permits its scope. Record the decision link and reviewed revision on [phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23). Any future upstream reuse requires its own recorded disposition.

## ADR-002 · Godot as frontend

**Proposed.** Open-source, hybrid 2D/3D engine. Demonstrate a sprite in a lit 3D scene, semantic event delivery and an actual browser export on the candidate engine. Compare an SDL frontend if the bridge blocks a target.

## ADR-003 · Versioned C ABI

**Accepted design.** Isolate frontend from upstream internals. Version structure sizes, ownership and error codes. A headless harness and the frontend must consume the same interface.

## ADR-004 · External ROM ingestion

**Accepted design.** Do not bundle copyrighted content. Validate a user-supplied supported revision locally. Exercise the rejection path with a synthetic invalid input and inspect the distributable package.

## ADR-005 · Semantic state interface

**Accepted design.** Avoid framebuffer-driven game logic. Expose actors, map coordinates, battle targets and event IDs. Demonstrate the UI with a snapshot and an event trace.

## ADR-006 · Deterministic core execution

**Accepted design.** Regression and parity testing. Drive fixed ticks with recorded commands and RNG state. Repeated runs must yield identical canonical hashes.

## ADR-007 · Tile-to-3D conversion

**Accepted design.** Preserve map topology while upgrading visuals. Convert classified tiles into meshes. Verify doorway, collision and encounter coordinates before and after visual overrides.

## ADR-008 · Separate classic and enhanced rules

**Accepted design.** Control intentional gameplay differences. Store a versioned profile in saves and replays. Pair each enhancement test with a Classic reference case.

## ADR-009 · Monorepo with pinned dependencies

**Accepted design.** Simplify agent coordination. Pin accepted source revisions, licenses and tool versions together. A clean checkout must reproduce synthetic tests.

## ADR-010 · Desktop-first delivery

**Accepted design.** Reduce initial platform complexity. Deliver the first playable slice on desktop. Track mobile lifecycle, touch and browser storage from discovery.

## ADR-011 · Early WASM feasibility gate

**Proposed.** Prevent late browser incompatibility. Compare native and browser outputs for the same fixture. Record extension packaging constraints separately from standalone WASM results.

## ADR-012 · Versioned save format

**Accepted design.** Maintain compatibility across releases. Version serialized fields explicitly. Exercise migration, truncated input, interrupted writes and backup restoration.

## ADR-013 · External content packs

**Accepted design.** Enable original content and mods. Resolve stable IDs through versioned manifests. Validate dependencies and reject incompatible packs before loading a campaign.

## ADR-014 · Synthetic CI fixtures

**Accepted design.** Avoid copyrighted material in CI. Public CI uses original or generated assets. Run ROM parity privately and publish only reviewed results.

## ADR-015 · MIT for original project code

**Proposed, legal review.** Compatible with reported upstream license. Inventory original and third-party files, obligations and notices before choosing a license. Record separate dispositions for code and assets.

## ADR-016 · No renderer-owned gameplay state

**Accepted design.** Single source of truth. Presentation submits intents and animates resolved events. Changing animation speed must preserve battle outcomes.

## ADR-017 · Typed GDScript frontend

**Proposed.** Reduce language and export complexity. Prototype typed bindings, errors and export paths on desktop and browser. Revisit language choice if either export fails.

## ADR-018 · No network-dependent gameplay

**Accepted design.** Offline-first operation. After initial installation and local import, complete the slice, save and reload with network disabled.
