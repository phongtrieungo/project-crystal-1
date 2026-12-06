# Canonical replay for the synthetic headless core

[Work issue #31](https://github.com/phongtrieungo/project-crystal-1/issues/31) · [Phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23) · [Phase 01 contract](../../specs/phase-01/README.md) · [Native ABI baseline](headless-command-state.md)

P01 compatibility baseline `5a6319864b54d199e7a95e217a69297da2b326e2`. The corridor and Classic@1 fixture come from the original Phase 01 spec. The ABI, commands, events and normal JSON adapter contract from #30 remain compatible. Canonical export adds a read-only operation under ADR-005, ADR-006 and ADR-008.

## Canonical state v1

[crystal_write_canonical_state](../../core/include/crystal_core.h) writes eight unsigned 32-bit little-endian words into a 32-byte caller buffer. The format version is independent of the native ABI version. It includes all logical simulation state at the initial boundary and after a completed, drained tick.

| Word | Field |
|---|---|
| 0 | Canonical layout version (1) |
| 1 | Content identity (1 for corridor-v1) |
| 2 | Rules profile and version (1 for classic@1) |
| 3 | Simulation tick |
| 4 | World position x |
| 5 | Mode (1 for world, 2 for battle) |
| 6 | RNG counter |
| 7 | Current target HP |

The API returns busy while a command or events are queued and leaves the destination unchanged. Those queues are empty at the supported capture boundary. The layout omits in-process padding, pointers, stale event storage and host time. It defines no restore or migration API. The trace adapter hashes the bytes with SHA-256 and records each event kind and its tick in ABI order.

## Verification

From the repository root, run `make phase01-check`. It builds the native client, runs the existing ABI-01 and TRACE-01 oracle against the shared library, and runs replay verification. The replay checker derives expected bytes independently using the reviewed scenario projections and the layout above. Only fixture commands go to the adapter. It compares the hashes and event sequences from two fresh processes, with no deliberate delay in the first process and a 10 ms host delay between dispatch and step in the second.

On Apple Silicon with Apple Clang 21.0.0 and Python 3.15.2, the client and both oracle cases passed. All five canonical hashes and event lists matched, including the initial state at tick 0. The client verified the byte layout and failure with a wrong size, a queued command or unread events. The fixture and verification require no ROM or graphics.

To reproduce an event-order failure, run `python3 tests/phase-01/check_replay.py --reverse-events-at 2 build/phase-01/headless-adapter`. Reversing only the paced run's two events at tick 2 exits 1 and reports `TRACE-01 tick 2 events[0].kind: expected 'moved', got 'battle_started'`. The same command without the fault passes. The delivery PR linked from #31 identifies the exact tested revision and review.

#32 owns checkpoint recovery and replay across restart. #33 owns import, and #34 reviews full phase and private evidence.

## Machine-verifiable definition of done

On macOS, run the checks from a clean tracked revision and save the JSON report outside the checkout:

```sh
python3 tests/phase-01/verify_replay.py > /tmp/crystal-replay-evidence.json
```

Success requires all of the following:

| Check | Expected result |
|---|---|
| Fresh build, public client and executable contract | Native ABI client, ABI-01 and TRACE-01 pass against artifacts rebuilt into an empty temporary directory. |
| Canonical replay | Five hashes match the independent oracle, and the same hashes and ordered events appear in both fresh runs. |
| Event reorder | Tick 2 exits 1 with the expected first field difference. The unmodified replay then exits 0. |
| Native dependencies | The core and separate client have the expected Mach-O dependency lists. |
| Revision and evidence | The tracked tree stays clean at the same revision. The JSON contains each command, expected and actual exit, stdout and stderr and an aggregate `passed` field. The build directory is cleaned up and the report remains. |

The runner exits 1 if a required check fails. Link the report or its sanitized evidence to the PR and delivery review. The report covers the synthetic macOS replay path. The separate future save and import criteria still apply.
