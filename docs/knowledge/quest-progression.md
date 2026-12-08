# Lantern Ford guardian and crossing unlock

[P06 · #61](https://github.com/phongtrieungo/project-crystal-1/issues/61) delivers the original Classic@1 guardian encounter and the return interaction under [PH2-P06](../../specs/phase-02/README.md). The fixture and events are original. The field checkpoint and crossing-completion route belong to P07.

## Core transitions

The lookout entrance starts the guardian through the same battle intents as the trail encounters. Victory emits hit, victory and guardian-defeated in order and leaves the crossing locked. A successful retreat returns to the previous tile with the guardian still available. After victory the guardian stays defeated on re-entry.

A return interaction with the keeper publishes the released dialogue, opens the crossing and adds nine coins on one committed tick. Further interactions publish the released dialogue and preserve the balance. Before the interaction, a crossing attempt returns the locked result and preserves tick, RNG, location, rewards and events. The public quest snapshot reports defeat, opening and reward flags. P07 establishes the crossed flag when reaching the far bank.

## Checkpoint compatibility

P06 introduced the 284-byte Lantern Ford V5 canonical payload. See the [field checkpoint entry](field-checkpoint.md#core-and-checkpoint-behavior) for the current writer and V5 compatibility. Its first 280 bytes use the [P05 layout](seeded-encounters.md#checkpoint-compatibility) with schema word 5. One little-endian 32-bit stage follows. Values 0, 1 and 2 represent locked, guardian defeated, and crossing open with the reward committed. Current snapshots derive their flags from that stage, so an open crossing and its issued reward persist together. Older Lantern Ford V2–V4 saves load at stage 0, and Corridor V1 remains readable. Native older writes are available while the current state fits their format.

## Verification

Run `make phase02-quest-check` for PH2-P03 through PH2-P06 against the native adapter. Run `python3 tests/phase-02/verify_quest.py` from a clean revision for JSON evidence. The supplemental check opens an independently authored P05 V4 checkpoint, verifies locked-command atomicity and compares the original event and state-hash suffixes after restarting before and after the keeper reward. It also covers leaving and returning to the lookout.

A deliberately altered native build authorizes the keeper reward a second time. The oracle must fail at PH2-P06 step 56 with the unexpected unlock and reward events. The intact build must pass the same scenario.
