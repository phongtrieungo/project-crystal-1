# Lantern Ford seeded encounters

[P05 · #60](https://github.com/phongtrieungo/project-crystal-1/issues/60) adds the original Classic@1 trail encounters under [PH2-P05](../../specs/phase-02/README.md). The scenario contract owns encounter HP, draw inputs, item and spell behavior and expected events. The lookout quest, targeting profile changes and presentation have separate assignments.

## Native behavior

Entering an uncleared encounter tile emits movement before the encounter starts. The core validates the active party slot, target and resources before scheduling a tick. Attacks, spells and flee attempts consume one draw each. A tonic consumes one item and preserves the draw count. Equipment contributes one point of physical power and the party snapshot retains base power. The core rotates accepted turns in party order. Mote victory publishes hit, victory and three coins in that order. Successful flee returns to the previous tile. Victory and successful flee both clear the corresponding encounter for the route.

The public C ABI supplies the battle snapshot and the ordered semantic events. Victory can publish three events. Allocate `CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK` buffers for the new path. The Corridor ABI and its maximum of two events remain supported. See the [public header](../../core/include/crystal_core.h) for the intent and event fields.

## Checkpoint compatibility

P05 introduced the 280-byte Lantern Ford V4 canonical payload. See the [quest checkpoint entry](quest-progression.md#checkpoint-compatibility) for the current writer and V4 compatibility. Its first 260 bytes use the [P04 layout](town-interactions.md#save-compatibility) with schema word 4. Five little-endian words follow for encounter flags, active target ID and HP, active party slot and retreat place. The flag bits 1, 2 and 4 track Mote cleared, Wisp cleared and Mote reward issued. When inactive, all four remaining words are zero. The party prefix carries seed, draw count, current HP, spell charges, consumables and coins. The restore path validates content, profile, encounter and party state before applying it.

The P05 slot store wrote V4 and read V2/V3. Native V2 and V3 writes are still available while state fits the older format. The Corridor V1 format is unchanged.

## Verification

Run `make phase02-encounter-check` for PH2-P03 through PH2-P05 against the native adapter. Run `python3 tests/phase-02/verify_encounter.py` from a clean revision for a JSON report. The runner restores an independently authored P04 V3 checkpoint, compares 16 complete state hashes and ordered results across two seeded runs, and compares the suffix after a fresh-process battle restore. Invalid turns, targets, empty charges and empty item inventory preserve state. The runner also checks one-time reward and that cleared encounters stay cleared.

A deliberately modified library advances RNG on an invalid target. The oracle reports an incorrect draw count at step 32, and the intact build passes. The seed-7 trace includes both Wisp flee attempts. At counters 4 and 5, the published draw formula yields 1 and 0. The downstream fixture states reflect the additional draw.
