# Tideway connected progression

[PH3-R03 #96](https://github.com/phongtrieungo/project-crystal-1/issues/96) · [Phase 03 #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [Regional contract](../../specs/phase-03/tideway.md) · [Travel and V10 layout](tideway-travel.md)

The connected cases use one original Tideway v1 opening at seed 7. Each exit supplies the next entry. No staged departure or prior pack is required. The core checks the local interaction, grants each flag once and retains the skiff across returns. Prayer adds two coins once. Lighting the beacon requires arrival through the sealed gate. A second light command returns finished without advancing a tick.

## Profile comparison

Both routes share the [Windward encounter rules](../../specs/phase-03/README.md#windward-rules). An unpromoted equip attempt fails. Promotion preserves one charge. Equipping the rod increases power and casting spends that charge. Step 118 rejects an exhausted cast without taking the turn. Under [ADR-008](../adr/README.md#adr-008--separate-classic-and-enhanced-rules), step 120 first differs when Ira attacks fallen index zero. Classic@1 misses without drawing. Neri wins on the following attack. Enhanced@1 redirects once to index one before hitting and winning. The single seal and five coins survive a return to the spire.

| Route | Steps | Fresh-process restores | Final coins |
|---|---:|---:|---:|
| PH3-A01 Classic direct | 134 | 36 | 5 |
| PH3-A02 Enhanced direct | 133 | 36 | 5 |
| PH3-A03 Classic with shrine | 148 | 40 | 7 |
| PH3-A04 Enhanced with shrine | 147 | 40 | 7 |

Both profiles finish with two draws and no remaining charge. Profile and tick remain part of the canonical hash. V10 field checkpoints retain their layout, including existing staged saves. Restore now validates variable training, rod, charge, draw and completion fields. During combat V11 uses the regional layout with schema 11 and appends six little-endian 32-bit words for actor, target count and two ID/HP pairs. It is replay-only. Saving remains restricted to field boundaries.

## Verification

Baseline `fce0e465831d0ae99e2369f97c3da49135c5e4c2` failed PH3-G01 run 1 with invalid campaign command. Run from a clean tracked revision with Python 3, Make and a C99 compiler.

```sh
make phase03-progression-check
python3 -B tests/phase-03/verify_progression.py
make phase01-check phase02-integrated-check phase03-travel-check
```

The [verifier](../../tests/phase-03/verify_progression.py) checks a temporary duplicate reward fault at PH3-G13 run 1 step 133, then exercises the intact adapter twice per case with network access denied on macOS. It compares independent canonical hashes and ordered events at 0 and 10 ms pacing across every restored suffix. Additional field reloads cover training, single-use rewards and completion. The JSON report records revision, platform, compiler, commands, diagnostics and hashes. See #96 for candidate evidence. Desktop rendering and controls (#97), authorized private comparisons (#98) and phase verification (#99) remain separate.
