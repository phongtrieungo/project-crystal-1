# Phase 01 headless core proof

Proposed acceptance contract for [#23](https://github.com/phongtrieungo/project-crystal-1/issues/23), [P01 and P02](../../backlog/prototype.md). The [technical baseline](../../docs/knowledge/technical-concept.md) describes measured behavior. This contract specifies what the next delivery must demonstrate. Its original toy rules exercise boundaries and make no claim about NES combat or a supported ROM revision. [ADR-001](../../docs/adr/README.md#adr-001--reuse-ff1-recomp-conditionally) keeps #30 blocked pending file-level clearance, bounded refactoring, retesting and a subsequent maintainer decision. No frontend choice is required for this proof.

## Domain invariants and boundaries

| Owner | Contract | Failure that must be observable |
|---|---|---|
| Core | Only accepted commands at fixed ticks advance world, combat or RNG. One step resolves one command and returns ordered semantic events once. Snapshots are read-only. | An illegal dispatch changes no state and queues no event. A second event drain is empty. |
| ABI adapter | A standalone native process uses the versioned public C ABI for lifecycle, command, tick, snapshot, events and serialization. Document fixed widths, sizes, ownership and errors. | Unsupported ABI version fails before a handle is published. Build and run with no renderer, SDL, Godot, graphics or network dependency. |
| Save and replay | Capture simulation tick, RNG, transient encounter state, rules profile/version, content identity and schema. Validate before replacing live state. Storage stages and atomically replaces a slot with previous-good recovery. | Reject wrong identities and corrupt input without mutation. Restart destroys all live handles. Recovery uses persisted bytes. |
| Importer | Validate an external local source revision before decoding. Translate into a versioned semantic pack with stable IDs. Only cleared fixtures may enter public tests and packages. | Unknown bytes leave the published pack set unchanged. A local accepted import remains usable offline. |
| Harness | Translate fixture intents through the same public API as future presentation. Record canonical state and ordered events after each tick. | For identical inputs, independent fresh processes and a restored suffix agree at every shared tick. A divergence reports case, tick and first differing field. |

## Executable acceptance scenarios

[cases.json](cases.json) is the version 1 machine-readable command and result contract. [check.py](check.py) compares the candidate’s stdout to independently authored expected results. Each request is one JSON object containing integer version 1 and an ordered steps array. Each step has an operation and its argument object. Return one array in request order, with exactly one result per operation. Object key order is immaterial. Array order, primitive types and field values are significant. Keep logs on stderr.

The synthetic corridor starts at x=0. Each east step moves one cell. Entering x=2 creates the two-HP dummy. Each attack advances the fixture RNG counter once and deals 1 + floor(counter-before-attack / 2) damage. Clamp HP at zero and return to world on victory. Restore must resume the saved counter even where a single damage value would coincide. The visible projection is tick, position, mode, RNG counter and target HP. Classic@1 is a fixture identity. No enhancement or real map is specified.

For IMPORT-01 use the literal UTF-8 bytes `crystal-test-pack-v1` (no newline) as the only accepted synthetic source and `unknown` for rejection. The adapter exercises a test revision catalog and the real import path. Keep synthetic and supported private revisions distinct. Start each scenario with empty storage. The restart operation launches a fresh core process sharing only its persisted slot. A fault argument instructs the test driver to corrupt a copy or interrupt a write at the stated boundary.

| Case | What distinguishes a pass |
|---|---|
| ABI-01 | Illegal world attack returns an error, leaves tick zero, then a valid move succeeds. |
| TRACE-01 | Each move, encounter, hit and victory has the specified snapshot and event order across two independent runs. |
| SAVE-01 | Restart in mid-battle resumes the same event and RNG suffix as TRACE-01. |
| SAVE-02 | Four bad restores preserve the active battle and its next attack. |
| SAVE-03 | An interrupted replacement recovers the prior committed world position after restart. |
| IMPORT-01 | Reject an unknown revision, import the cleared source and load its manifest offline. |

## Machine-verifiable definition of done

From the repository root, run `python3 specs/phase-01/check.py --self-test` for the specification alone. For a delivery run `python3 specs/phase-01/check.py -- /absolute/path/to/headless-adapter`. Use `--case SAVE-01` before the separator for scoped work. Nonzero status fails the check. The adapter must exercise the delivered implementation. It may neither read the oracle nor substitute expected responses. Review its wiring. The self-test checks the comparator only.

On a clean native build, public CI must run all six cases without skips, the ABI misuse/ownership and dependency checks, a byte-for-byte comparison of canonical full-state hashes per shared tick, and a comparison of the distributable manifest with its cleared allowlist. Run with a deliberately reset RNG and show the first failing restore tick before recording the passing run. Serialize canonical state in a documented versioned order without pointers, padding or render time. Save-load migrations need an executable fixture when a prior supported format exists.

Private acceptance requires a locally supplied supported revision to import and load offline, plus rejection of a wrong revision. Record revision identifier, command, environment, exit status and sanitized outcome. Missing private input stays blocked. Never publish private bytes, decoded data or raw traces. Link the exact tested SHA, fixture provenance, CI evidence, private outcome and coverage limits through the [three gates](../../docs/knowledge/review.md). Only reviewed results on main enter verified knowledge. The maintainer owns phase closure.
