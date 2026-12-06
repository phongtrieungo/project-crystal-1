# Native headless command and state boundary

[Work issue #30](https://github.com/phongtrieungo/project-crystal-1/issues/30) · [Phase 01 card](https://github.com/phongtrieungo/project-crystal-1/issues/23) · [Phase 01 contract](../../specs/phase-01/README.md) · [ADR-001, ADR-003, ADR-005, ADR-006 and ADR-016](../adr/README.md)

The C99 core implements the original corridor-v1 and classic@1 fixtures through the [public C header](../../core/include/crystal_core.h). ADR-001 authorizes independent implementation. The core owns command legality, ticks, the RNG counter, encounter state and the event queue. The JSON adapter uses Python's standard-library FFI to send commands and render snapshots and events from the same shared library loaded by the separate native client.

## ABI v1

All public fields are native-endian, fixed-width integers. The ABI uses a 32-bit signed result and 32-bit unsigned configuration, command, snapshot and event fields. Configuration, command, snapshot and event records are respectively 20, 8, 24 and 8 bytes. These are in-process structures. Save and replay serialization have separate acceptance criteria.

- Initialize the configuration with its v1 size and version. Provide an empty output slot to `crystal_create`. The function clears the slot before validation and publishes a handle only on success. The caller owns that handle and releases it with `crystal_destroy`. Destruction accepts null. A released handle must not be reused.
- Dispatch validates and copies one command. A rejection preserves state and queues no event. A pending command or unread events make additional dispatches return `CRYSTAL_BUSY`. Step consumes one pending command and advances one tick. Stepping an empty queue returns `CRYSTAL_NO_COMMAND`.
- Get a copy of state into an exact-size caller buffer. Poll ordered events into a caller buffer, with the event stride set to the v1 size. If capacity is insufficient, the call returns `CRYSTAL_BUFFER_TOO_SMALL`, writes the required count and preserves the queue. A successful poll drains the whole queue. A second poll returns zero events. Output copies remain owned by the caller and have no reference to core memory.
- Keep calls on each handle single-threaded. Handles are independent. Null inputs or wrong sizes return `CRYSTAL_INVALID_ARGUMENT` except for the documented null output probes. Unsupported ABI versions and fixture identities have distinct errors. Counter overflow is rejected before dispatch. Result and event constants are defined by the header.

## Verification and limits

The compatibility baseline is `d9f135ce2b3bfbf27d90aa3f45fe1d5a97991dae`. Earlier headless and Apple Silicon evidence describes the upstream probe. This change preserves the Phase 01 contract, with rules and fixtures sourced exclusively from that contract. No external game data is required.

On macOS ARM64 with Apple Clang 21.0.0 and Python 3.15.2:

| Check | Observed result |
|---|---|
| `make phase01-check` | Builds the v1 shared library and separately compiled C client with strict C99 warnings. ABI-01 and TRACE-01 pass through the adapter twice in fresh processes. The C client also verifies unsupported ABI rejection, ownership, empty second drain, short event buffers, independent handles and RNG overflow. |
| Fault injection | A disposable copy of the core with the world-attack legality guard removed failed ABI-01. It accepted an attack when the expected result was `invalid_command`, leaving a pending attack that blocked the next east dispatch. The unmodified core rejected the attack at tick zero and the next move succeeded. |
| `file build/phase-01/libcrystal_core.dylib build/phase-01/abi-client` and `otool -L` on both binaries | Both artifacts were ARM64 Mach-O. The client links to the core and libSystem. The core's sole external library is libSystem. The native client and adapter ran without a renderer. |

#31 owns canonical replay verification. #32 and #33 own checkpoint and import scenarios, and #34 owns full phase verification and private evidence. The Makefile includes a Unix shared-library path for Linux development, where it has yet to be verified. The exact delivery revision is the PR head linked from #30.
