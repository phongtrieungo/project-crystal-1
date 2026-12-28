# Architecture decision records

Accepted design records specify constraints. Proposed records require evidence and a maintainer decision. Supersede a record with a dated successor when its assumptions change.

## ADR-001 · Reuse FF1-recomp conditionally

### Maintainer disposition · 2026-12-06

**Defer FF1-recomp reuse and proceed with an independently authored Phase 01 core.** This supersedes the 2026-12-05 disposition below for Phase 01. The confirmed scope and evidence requirements are recorded in [#40](https://github.com/phongtrieungo/project-crystal-1/issues/40). [Clearance issue #37](https://github.com/phongtrieungo/project-crystal-1/issues/37) remains relevant to any future proposal to reuse the upstream code. The unresolved lineage does not block this independent implementation.

Implement [#30](https://github.com/phongtrieungo/project-crystal-1/issues/30) from Project Crystal's [reviewed Phase 01 contract](../../specs/phase-01/README.md) and its original synthetic rules. The scope is the native renderer-free public C ABI, lifecycle, commands, fixed ticks, snapshots, ordered events and thin headless adapter. Verify ABI-01, a separately compiled public-header client, unsupported-version rejection before handle creation, documented ownership, an empty second event drain and native link dependencies.

Write original code and use cleared synthetic fixtures. Exclude FF1-recomp source and tests, disassembly-derived code and layouts, extracted content and upstream assets. Keep replay, checkpoints, import and phase exit on their linked assignments and use their existing acceptance criteria. The synthetic proof provides evidence for the architecture boundary. Private import and game behavior require separate evidence. Godot and Web integration remain separate decisions under ADR-002 and ADR-011.

### Superseded disposition · 2026-12-05

The following records the earlier candidate investigation, merged in [PR #35](https://github.com/phongtrieungo/project-crystal-1/pull/35). Its clearance conditions apply if the maintainer revisits upstream reuse.

**Maintainer disposition, 2026-12-05. Refactor and retest after file-level clearance.** Keep [#30](https://github.com/phongtrieungo/project-crystal-1/issues/30) blocked. Use [elripalda/ff1-recomp at `0363a853f594625bbb5832f355f6f422e72f05f5`](https://github.com/elripalda/ff1-recomp/tree/0363a853f594625bbb5832f355f6f422e72f05f5) as the candidate for this investigation. No production dependency, redistribution or independent replacement core is authorized. Godot and Web integration remain separate decisions under ADR-002 and ADR-011.

[Phase 0 card #22](https://github.com/phongtrieungo/project-crystal-1/issues/22) collected the four audits. [Specification review #28](https://github.com/phongtrieungo/project-crystal-1/issues/28) accepted the [Phase 01 contract](../../specs/phase-01/README.md) at `e7af6d5310d7f50940953060dd13f6ad6ecbac35`. [Issue #29](https://github.com/phongtrieungo/project-crystal-1/issues/29) records the maintainer’s choice to investigate retaining the tested core. An independently authored synthetic core could exercise the contract but would leave the candidate’s suitability unresolved. The maintainer selected the candidate investigation first.

| Reviewed evidence at the pinned revision | Consequence for the decision |
|---|---|
| [#1 native build](../../research/upstream_audit/apple-silicon-build.md) found 468 logic and 43 scene checks passing with the private reference on ARM64. Apple Clang rejected the stock aggregate link. The SDL-free shared core linked after a local flag change. | A native proof is plausible. Stock native build reproducibility remains open. |
| [#2 replay](../../research/upstream_audit/headless-replay.md) matched 2,786 sampled rows across fresh runs and an explicitly reseeded restore. Stock SRAM restored zero RNG counters and diverged at the checkpoint. Semantic reads used internal symbols and inferred events. | Require a public semantic ABI and explicit deterministic state, including RNG and transient encounter state. The experiment did not verify a complete gameplay checkpoint. |
| [#3 browser](../../research/upstream_audit/browser-feasibility.md) matched 24 synthetic native/Wasm steps. Chrome restored a synthetic checkpoint through the Godot JavaScript bridge. | Web GDExtension and gameplay persistence remain unverified. No frontend decision is needed here. |
| [#4 provenance](../../research/upstream_audit/source-provenance.md) matched 98 SDL files to the official MinGW archive. A synthetic release ZIP omitted the port's root MIT notice. The exact disassembly revision and basis for redistributing selected port files remain unknown. | The verified SDL origin applies only to that bundle. A linker fix or a restored notice would leave port lineage unresolved. |

**Conditions for reconsideration**

1. The maintainer obtains the exact disassembly repository and input revision and documents a redistribution basis for each proposed source or test path. Inventory generated headers, layouts, hardcoded values, third-party components and notices. Exclude every uncleared path. Keep ROMs, decoded tables, screenshots, saves, raw traces and reference checkouts outside the repository. Public tests use cleared synthetic fixtures only. If an essential file remains uncleared, stop before reuse and return to the maintainer.
2. Once the maintainer approves a path allowlist, scope a separate disposable refactor to the SDL-free native build, the public semantic ABI and deterministic checkpoints. Preserve the upstream pin and record the exact patch revision. Repeat a clean ARM64 core build and inspect linked dependencies. Exercise ABI-01 with a public-header client. Repeat the fresh-process replay and mid-battle restore with RNG and transient state serialized, recording the first divergence for a deliberately broken restore and matching per-tick state and events for the correction. Report the stock aggregate build separately.
3. Verify the actual distributable manifest against the cleared allowlist and all required notices, including the root MIT notice where applicable. Record commands, environment, revisions, fixture provenance and sanitized outcomes in a delivery review. The maintainer then decides whether a specific reviewed revision and path set permit #30. A passing experiment alone changes no permission.

The [Phase 01 card](https://github.com/phongtrieungo/project-crystal-1/issues/23) retains its executable acceptance criteria. This disposition supplies no adapter, phase acceptance or private import evidence.

## ADR-002 · Godot as frontend

**Accepted for the Phase 02 macOS ARM64 prototype · 2026-12-09.** The maintainer selected Godot `4.6.1.stable.official.14d19694e` with the Compatibility renderer, typed GDScript under ADR-017 and a thin ARM64 C GDExtension. The extension uses the public C ABI. The Crystal core owns collision, combat, RNG and quest state. The frontend sends intents and consumes snapshots and ordered semantic events.

The original scene kept the doorway, keeper and battle target visible in lit and dim captures. The packaged app reproduced all six core rows on Apple Silicon using the official universal host template with an ARM64 extension. Use the bounded editor scan for this pinned prototype when the import-only command fails. Packaged release support, notarization and other target platforms require separate evidence. Evaluate SDL if the adopted path blocks a required target. [Frontend feasibility](../knowledge/frontend-feasibility.md) · [Maintainer disposition #57](https://github.com/phongtrieungo/project-crystal-1/issues/57)

**Phase 03 Apple Silicon prototype extension · 2026-12-18.** The maintainer approved continuing the pinned 4.6.1 Compatibility frontend and thin public-ABI extension for [Tideway #97](https://github.com/phongtrieungo/project-crystal-1/issues/97). The local Mac playtest covers this route only. Release packaging, final assets and other platforms remain separate.

**Chapter 01 · 2026-12-18.** Continue Godot 4.6.1 Compatibility with the thin native extension for Chapter 01 on Apple Silicon. This local target carries no release or other platform approval. [Maintainer approval #198](https://github.com/phongtrieungo/project-crystal-1/issues/198) · [Field contract](../knowledge/chapter-01-field.md)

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

**Original campaign direction · 2026-12-20.** The maintainer approved [DD-02 and DD-03](../../specs/chapter-01/design-decisions.md#dd-02--ordinary-encounters-and-story-gates). Classic uses random ordinary encounters and Enhanced uses visible enemies. Both keep scripted gates. The core resolves contact, turns and rewards. Field and battle cameras consume those events. Review paired fixtures and save compatibility before changing behavior.

## ADR-009 · Monorepo with pinned dependencies

**Accepted design.** Simplify agent coordination. Pin accepted source revisions, licenses and tool versions together. A clean checkout must reproduce synthetic tests.

## ADR-010 · Desktop-first delivery

**Accepted design.** Reduce initial platform complexity. Deliver the first playable slice on desktop. Track mobile lifecycle, touch and browser storage from discovery.

**Planning scope · 2026-12-20.** The maintainer approved [early Windows and Android validation planning](../../specs/chapter-01/design-decisions.md#dd-04--early-portability-rehearsal) after the Mac route. Target toolchain approval, trials and release qualification remain outstanding.

## ADR-011 · Early WASM feasibility gate

**Experimental for Phase 02 · 2026-12-09.** Keep the Godot 4.6.1 no-thread Compatibility Web export with JavaScriptBridge and a separately compiled Crystal Wasm module as a feasibility path. On the tested Chrome configuration, the actual export reproduced the same six semantic rows as native desktop. Browser gameplay checkpoint persistence, broader browser support and Web GDExtension packaging require their own verification. [Frontend feasibility](../knowledge/frontend-feasibility.md) · [Earlier Web audit](../../research/upstream_audit/browser-feasibility.md)

## ADR-012 · Versioned save format

**Accepted design.** Maintain compatibility across releases. Version serialized fields explicitly. Exercise migration, truncated input, interrupted writes and backup restoration.

**Chapter 01 · 2026-12-18.** Keep versioned `fading-light@1` field saves separate for Classic and Enhanced. Reject prototype files without migration or replacement. [Maintainer approval #198](https://github.com/phongtrieungo/project-crystal-1/issues/198) · [Field contract](../knowledge/chapter-01-field.md)

**Chapter 01 journey · 2026-12-27.** Save the party, purse and equipment in a versioned journey around the field state. Upgrade a valid field v1 save on load and leave its file in place. [Maintainer approval #199](https://github.com/phongtrieungo/project-crystal-1/issues/199) · [Save contract](../knowledge/chapter-01-village.md#saves)

## ADR-013 · External content packs

**Accepted design.** Enable original content and mods. Resolve stable IDs through versioned manifests. Validate dependencies and reject incompatible packs before loading a campaign.

## ADR-014 · Synthetic CI fixtures

**Accepted design.** Avoid copyrighted material in CI. Public CI uses original or generated assets. Run ROM parity privately and publish only reviewed results.

## ADR-015 · MIT for original project code

**Proposed, legal review.** Compatible with reported upstream license. Inventory original and third-party files, obligations and notices before choosing a license. Record separate dispositions for code and assets.

## ADR-016 · No renderer-owned gameplay state

**Accepted design.** Single source of truth. Presentation submits intents and animates resolved events. Changing animation speed must preserve battle outcomes.

**Enhanced Combat design scope.** Apply this boundary to [reactive defense](../../specs/chapter-01/enhanced-combat.md#determinism-and-recovery). Godot submits normalized intents and presents cues. The C core resolves eligibility, timing, damage and retaliation. Replay must preserve outcomes across frame rates and animation speeds. No ABI or save changes have been approved.

## ADR-017 · Typed GDScript frontend

**Accepted for the Phase 02 macOS ARM64 prototype · 2026-12-09.** Use typed GDScript for input mapping, presentation state and the frontend calls into the native extension. Keep authoritative gameplay in the C core under ADR-003 and ADR-016. Use the original Lantern Ford views and PH2-P08 to verify this separation. The Web script integration stays within ADR-011's experimental scope. [Frontend feasibility](../knowledge/frontend-feasibility.md) · [Presentation #63](https://github.com/phongtrieungo/project-crystal-1/issues/63)

**Phase 03 Apple Silicon prototype extension · 2026-12-18.** The same maintainer decision on [#97](https://github.com/phongtrieungo/project-crystal-1/issues/97) extends typed GDScript to Tideway input, UI and local slot handling. The C core validates restores and commands. Compare [desktop traces](../knowledge/tideway-desktop.md) with the headless adapter.

**Chapter 01 · 2026-12-18.** Use typed GDScript for input, display and local file handling. Keep collision, transitions, ordered events and restore validation in C behind the thin public bridge. [Maintainer approval #198](https://github.com/phongtrieungo/project-crystal-1/issues/198) · [Field contract](../knowledge/chapter-01-field.md)

## ADR-018 · No network-dependent gameplay

**Accepted design.** Offline-first operation. After initial installation and local import, complete the slice, save and reload with network disabled.

## ADR-019 · Recorded generated art

**Proposed · 2026-12-28.** Allow PixelLab art for characters and opponents beside project-drawn sources. The committed PNG and its generation record become the source. Label it `project-generated` and never `project-original`. The maintainer approved the plan behind this. Merging [#304](https://github.com/phongtrieungo/project-crystal-1/issues/304) accepts the rule, and [#305](https://github.com/phongtrieungo/project-crystal-1/issues/305) then decides whether the style replaces the current cast.

The trade is a livelier cast for less control. Pictures cannot be regenerated exactly, edits need the PNG, and copyright protection and public redistribution remain open. The game never calls the service. [Rule, record format and license reading](../../specs/assets/generated-art.md)
