# Headless checkpoint restore and recovery

[Work issue #32](https://github.com/phongtrieungo/project-crystal-1/issues/32) · [Phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23) · [Phase 01 contract](../../specs/phase-01/README.md) · [Canonical replay baseline](canonical-replay.md)

P01 compatibility baseline `ab2de2c7d183985e6d0b204c9c163c2497482954`. ADR-006, ADR-008 and ADR-012 apply to the original corridor and Classic@1 fixtures. Upstream SRAM evidence remains separate.

## Format and boundaries

The [public C ABI](../../core/include/crystal_core.h) restores the 32-byte canonical v1 payload on a drained tick boundary. The payload includes version, content and profile identities, simulation tick, position, mode, RNG counter and encounter HP. Restore validates into a temporary snapshot, then replaces live state only on success. A wrong size or invalid state is distinct from a schema, content or profile mismatch. A pending command or unread events returns busy. No events are emitted by a successful restore.

The [POSIX slot store](../../storage/checkpoint_store.py) wraps the payload in an eight-byte `CRYSTAL1` magic field and its 32-byte SHA-256 digest. The digest checks file integrity. The store serializes slot access using file locks. It stages and syncs a write in the slot directory, retains the prior intact primary as `.previous`, and atomically replaces the primary. Missing or corrupt primary bytes can fall back to the intact previous copy. An incompatible schema or identity is reported directly. Fault injection before primary replacement leaves the committed slot usable. File and directory sync calls are exercised on the tested local filesystem. The fault simulates the specified boundary rather than a physical power loss.

When a scenario contains `restart`, the driver ends the current worker and runs the next segment in a new process. Each worker owns and releases its handles. The slot directory is the only persisted game state shared between segments. The restart itself produces no trace row. A restored boundary produces a canonical hash with an empty list of newly emitted events.

## Machine-verifiable definition of done

From a clean tracked revision on macOS, run:

```sh
python3 tests/phase-01/verify_checkpoint.py > /tmp/crystal-checkpoint-evidence.json
```

| Required check | Observable evidence |
|---|---|
| Public ABI client and adapter | A fresh native build passes ABI-01, TRACE-01 and SAVE-01 through SAVE-03. Truncated and incompatible copies leave the live battle intact. |
| Restored suffix | A fresh-process restore matches canonical hashes at ticks 3 and 4 and new events at tick 4. |
| Negative RNG case | A disposable native build resets RNG after validating a checkpoint. The unchanged checker exits 1 at SAVE-01 tick 3 `state_hash`. The product build passes. |
| Previous-good recovery | An interrupted write preserves committed state. A separately corrupted primary recovers tick 1 from a previous-good slot in a fresh process. |
| Evidence | The report records the exact clean revision, fixture, environment, commands, exits, outputs and native dependencies. |

This is the first supported checkpoint layout, so no prior save migration fixture applies. Synthetic local checkpoint verification is scoped to Apple Silicon. #33 and #34 own import, private evidence and end-to-end phase acceptance.
