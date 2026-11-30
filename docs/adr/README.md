# Architecture decision records

Accepted design records specify constraints. Proposed records require evidence and a maintainer decision. Supersede a record with a dated successor when its assumptions change.

## ADR-001 · Reuse FF1-recomp conditionally

**Proposed.** Avoid unnecessary reimplementation. Review every mandatory probe in the [audit plan](../../research/upstream_audit/plan.md). Record the exact commit and disposition before pinning any code.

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
