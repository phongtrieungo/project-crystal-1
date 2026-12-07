# Lantern Ford party creation and restore

Scope for [P03 · #58](https://github.com/phongtrieungo/project-crystal-1/issues/58) under [Phase 02](https://github.com/phongtrieungo/project-crystal-1/issues/24). The [opening-slice contract](../../specs/phase-02/README.md) owns the fixture, class stats and PH2-P03 expected results. The ABI and checkpoint formats below are the native implementation boundary. Town, commerce, combat, frontend and private parity checks have separate assignments.

## Native boundary

Load the approved original `lantern-ford@1` manifest and create a `CRYSTAL_LANTERN_FORD_V1` handle with Classic@1. The content identity selects the versioned class catalog. A party submission has four ordered slots. Slot order gives each party member a stable identity within that party. Names are nonempty UTF-8 and fit in 31 bytes plus a terminator. Each class has a stable numeric identity and the core provides its starting stats. The caller passes class and name only.

The additive dispatch call validates all four members before queueing the command and copies caller-owned data. The next fixed step publishes the party and initial resources together and emits one `CRYSTAL_PARTY_CREATED` event. Failed dispatch leaves the party, tick and event queue unchanged. The read-only party snapshot reports ordered members, resources, town entry position, rules profile and RNG draw count. See [the public header](../../core/include/crystal_core.h) for fixed-size structures and status codes.

## Checkpoint format

P03 introduced the 232-byte Lantern Ford canonical payload version 2. See the [town checkpoint entry](town-interactions.md#save-compatibility) for the current writer and V2 compatibility. Integers are unsigned 32-bit little-endian. The first ten words are schema, fixture, profile, seed, tick, place, RNG draw count, member count, coins and tonic count. Four records follow in slot order. Each contains the 32-byte zero-padded UTF-8 name followed by class ID, HP, power and charges. Empty slots contain zero bytes. The core validates the complete payload before applying it.

The local POSIX store reuses the checksummed envelope, atomic publication and previous-good slot from Phase 01. Keep Lantern Ford and Corridor in separate slot namespaces. Existing Corridor v1 payloads still use the 32-byte layout and round-trip byte for byte. A cross-fixture restore returns incompatible content. The core ABI version and fixed Phase 01 structures remain supported under ADR-003 and ADR-012.

## Verify the delivery

Run `make phase02-party-check` for the public-header client and the scoped adapter oracle. The adapter imports the original literal source locally, enables socket denial in the worker, saves to disk and exits the worker before restoring in a new process. The native client checks invalid member atomicity, command ownership, event drain, malformed restore rejection and both directions of fixture compatibility.

Run `python3 tests/phase-02/verify_party.py` on a clean revision for machine-readable evidence. The verification builds a temporary altered native library whose restore swaps the first two slots. PH2-P03 must reject it at step 12. The unmodified build must then pass the same oracle. Run `python3 tests/phase-01/verify_phase01.py` on macOS ARM64 for the independent Phase 01 regression. The Phase 02 workflow attaches the exact-revision JSON report. Record the PR and delivery-review verdicts on #58.
