# technical-concept

Use this section to check proposed features against Project Crystal's current technical state. It indexes reviewed implementation and discovery evidence, along with the decisions that constrain new work. Follow the linked report or ADR for the full details and exact revision.

## Current technical evidence

| Area | Verified result | Limit to carry into new work |
|---|---|---|
| Apple Silicon | The candidate's SDL-free tools built on ARM64. With the supported reference, 468 logic checks and 43 scripted scene checks passed. A local adjustment let the shared core link. | The stock aggregate build still fails on Apple Clang. A feature that needs native support must state which configuration it uses. [Build audit](../../research/upstream_audit/apple-silicon-build.md) |
| Headless state and events | The candidate ran a sampled map transition and battle headlessly. The audit read semantic fields through internal symbols. | The probe's fields and inferred events have no stable public contract. Core state remains authoritative and presentation consumes commands, snapshots and events under ADR-003, ADR-005 and ADR-016. [Headless audit](../../research/upstream_audit/headless-replay.md) |
| Replay and checkpoints | Two fresh runs and a restore with explicitly restored RNG matched across 2,786 sampled steps. | The candidate's native SRAM omits RNG and transient state. Save or replay features must account for required state and compatibility under ADR-006 and ADR-012. [Replay evidence](../../research/upstream_audit/headless-replay.md) |
| Web and Godot | The source set linked to Wasm. Chrome matched 24 native synthetic steps. Godot Web called the Wasm module through the JavaScript bridge and restored a synthetic checkpoint after reload. | Web GDExtension, real content loading, gameplay save restoration and broader browser support remain unverified. [Browser audit](../../research/upstream_audit/browser-feasibility.md) |
| Source and asset provenance | **PROV-001** matches all 98 vendored SDL paths to the official MinGW archive. **PROV-002** reproduces a missing root MIT notice in a synthetic release ZIP. | Disassembly lineage and reuse clearance remain unresolved. Recheck after changes to the pinned source, vendor package or release routine. [Provenance audit](../../research/upstream_audit/source-provenance.md) |
| Project Crystal native ABI | The independently authored corridor fixture exposes state and ordered events through the public C ABI. ABI-01 and TRACE-01 pass on Apple Silicon. | Results cover the scoped synthetic adapter and native client. Save, import and full replay verification have later assignments. [Headless command and state boundary](headless-command-state.md) |
| Project Crystal canonical replay | TRACE-01 matched independently derived SHA-256 state hashes and ordered events at five ticks in fresh processes with 0 and 10 ms host pacing on Apple Silicon. | The canonical format covers drained ticks of the synthetic fixture. Checkpoint restore and private behavior have separate criteria. [Canonical replay](canonical-replay.md) |
| Project Crystal checkpoint recovery | SAVE-01 through SAVE-03 pass on Apple Silicon. The fresh-process restored suffix matches TRACE-01, and a corrupt primary recovers the previous-good slot. | Verification covers the original synthetic fixture and local POSIX storage. Private import and broader platform acceptance are separate. [Headless checkpoint](headless-checkpoint.md) |
| Project Crystal local import | IMPORT-01 passes with the original synthetic revision. Unknown bytes preserve published packs, and the packaged local loader validates the manifest with socket access denied. | The public candidate package was checked against its cleared fixture inventory. The private approval and offline-verification path is tested with generated originals. Actual private input and pack-to-core acceptance remain separate. [Local content import](local-content-import.md) |
| Project Crystal Phase 01 proof | A clean macOS ARM64 verification run drives all six public cases, tests restore and package faults, and exercises the core from the offline imported synthetic pack. | Public and private evidence have separate records. The maintainer owns phase acceptance. [Phase 01 evidence](phase-01-proof.md) |
| Project Crystal party creation | The original Lantern Ford fixture creates and restores an ordered party through the public ABI. PH2-P03 exercises the fresh-process route. | Scoped to Classic@1 starting state, local POSIX checkpoints and the original fixture. Corridor v1 remains byte-compatible. [Party creation evidence](party-creation.md) |
| Project Crystal town interactions | PH2-P04 drives original Lantern Ford navigation, dialogue, purchase and equip through the public native ABI. Rejected commands preserve canonical state, and local V3 saves restore the commerce state and accept P03 V2 saves. | Scoped to the original town and its Classic@1 rules. Encounter resolution and presentation have separate evidence. [Town interaction evidence](town-interactions.md) |

## Decisions and coverage

The maintainer deferred FF1-recomp reuse and authorized an independently authored Phase 01 core from the reviewed synthetic contract. [ADR-001](../adr/README.md#adr-001--reuse-ff1-recomp-conditionally) and [#40](https://github.com/phongtrieungo/project-crystal-1/issues/40) record the scope that permits #30. [#37](https://github.com/phongtrieungo/project-crystal-1/issues/37) tracks provenance for any future upstream reuse. Godot and Web integration remain separate under ADR-002 and ADR-011. The entries above cover reviewed discovery and the scoped native ABI delivery. Add later implementation evidence as its deliveries merge. [Architecture decisions](../adr/README.md) · [Provenance audit issue #4](https://github.com/phongtrieungo/project-crystal-1/issues/4)

## Feature compatibility check

Before creating a feature issue or starting an existing one, read this section at the latest `origin/main`. Check the affected behavior, data or API contracts, rules profiles, saves and target platforms against the relevant evidence and ADRs.

In the work issue, record the baseline revision and relevant links, the expected effect on existing behavior, and the checks that will verify compatibility. If no entry applies, name the areas checked and link the nearest specification or ADR. Resolve contradictions before relying on the proposed behavior. For an intentional change, link the owning decision and cover the transition in the acceptance criteria.

At Gate 1, the reviewer verifies that comparison against the current baseline. At Gate 3, update this section in the delivery PR when the change establishes a new technical fact or supersedes an existing one. Link to the reviewed result and boundary rather than reproducing raw evidence. [Delivery review](review.md) · [Recording knowledge](README.md#recording-a-result)

## Phase-specific contracts

For Phase 01 issue triage and implementation, use the [executable architecture specification](../../specs/phase-01/README.md) for expected behavior, scenario IDs and machine-verifiable completion criteria. The scenarios do not establish implementation evidence.

For Phase 02, use the [opening-slice contract](../../specs/phase-02/README.md) to scope P03–P10, apply the paired rules-profile checks and identify required native, frontend and private evidence. The synthetic fixture defines acceptance expectations for the prototype.
