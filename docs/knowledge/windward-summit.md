# Windward summit

[Work #91](https://github.com/phongtrieungo/project-crystal-1/issues/91) · [Phase #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [PH3-C03 contract](../../specs/phase-03/README.md)

After [training](windward-training.md), Neri waits on tick 8. Ira's Classic attack on fallen index 0 spends tick 9 without drawing. Neri's four damage on index 1 uses draw two on tick 10. The core clears both targets and the active turn, sets the seal and adds five coins in that step. The seal guards against another challenge. A repeat returns `cleared` without events or state changes.

The [public ABI](../../core/include/crystal_core.h) emits hit, victory, seal awarded and coins awarded in order. A lethal spell also emits charge spent first. Both polling interfaces share the same five-event queue. An undersized buffer reports the required count and consumes nothing. Replay keeps the V9 battle and V8 world layouts.

## Local verification

Use a clean tracked checkout with a C99 compiler, Make and Python 3. The original Windward v1 fixture uses Classic@1 and seed 7.

```sh
make phase03-summit-check phase03-training-check phase03-passage-check
python3 -B tests/phase-03/verify_summit.py
make phase01-check phase02-integrated-check
```

On baseline `d9011da5df6273a13c8f54df7e3a68afd42ed3d5` the adapter exited 1 with invalid campaign command. The [verifier](../../tests/phase-03/verify_summit.py) builds a temporary copy that pays again despite returning cleared. The first mismatch is run 1, step 17 (challenge), ten coins instead of five, exit 1. The intact scenario passes 17 steps twice, exit 0.

On macOS the intact checks run under network denial. The report includes commands, diagnostics, revision, environment and SHA-256 hashes. Independent full-state and ordered event comparisons cover 0 and 10 ms delays. An alternative finish checks Ira's damage, Neri's lethal spell, short-buffer retry and two repeat attempts. See #91 for linked evidence. See [checkpoint restoration and the beacon](windward-beacon.md) for #92. Enhanced targeting belongs to #93. No private parity claim follows.
