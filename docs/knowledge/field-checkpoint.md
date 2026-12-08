# Lantern Ford field checkpoint and crossing

[P07 · #62](https://github.com/phongtrieungo/project-crystal-1/issues/62) delivers the original Classic@1 field save, fresh-process restore and crossing under [PH2-P07](../../specs/phase-02/README.md).

## Core and checkpoint behavior

A south intent from the end of the trail checks the quest unlock in the core. The committed move emits movement to the far bank and then the crossed event. The far bank is the final tile in this fixture. Loading a completed crossing restores that tile and its crossed flag. Repeating the south intent there preserves state.

The V6 canonical payload is 288 bytes. Its first 284 bytes use the [P06 V5 layout](quest-progression.md#checkpoint-compatibility) with schema word 6. A little-endian 32-bit crossed flag follows. The flag agrees with the far-bank position, completed quest stage and cleared trail encounters. V5 fields load with crossed false. Native V2–V5 writes remain available while the current state fits those formats. Corridor V1 remains readable.

The adapter saves the full native payload to the checksummed POSIX slot store. The restarted worker reloads from that slot with the same socket-denial policy. The truncated-copy scenario passes a separate shortened copy of the validated payload into the native checkpoint loader. The deliberate rejection preserves live state and the committed slot. A normal restore can recover a previous-good slot when its primary is corrupt.

## Verification

Run `make phase02-field-check` for PH2-P03 through PH2-P07 against the native adapter. Run `python3 tests/phase-02/verify_field.py` from a clean revision for JSON evidence. The supplemental check starts from an independently authored P06 V5 field checkpoint and compares complete state hashes and ordered events across uninterrupted, restarted and previous-good recovery paths. It also verifies the completed state can be restored, an interrupted replacement preserves the committed field state, and changing host pacing between 0 and 10 ms preserves the suffix.

A deliberately altered library resets the draw count on restoring the field tile. The oracle must fail at PH2-P07 step 70 with the incorrect RNG count. The intact build must pass. The evidence covers the original headless route and local saves. Desktop and browser acceptance remain in P10.
