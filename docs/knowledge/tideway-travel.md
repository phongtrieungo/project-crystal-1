# Tideway travel and regional checkpoints

[PH3-R02 #95](https://github.com/phongtrieungo/project-crystal-1/issues/95) · [Campaign #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [Tideway v1 contract](../../specs/phase-03/tideway.md)

The [public ABI](../../core/include/crystal_core.h) starts Tideway at G01. The [adapter](../../tests/phase-03/campaign_adapter.py) uses the original local pack manifest and separate synthetic departures for T01–T27 and the six locked approaches. It never reads oracle outcomes. A fixture selects a region and acquired flags at tick zero. The core owns the tile table, movement mode, access checks, skiff acquisition, party and events. After draining arrival, dispatch travel using the numeric exit ID and walk or sail. A successful step emits the movement with exit and destination followed by arrival. Failed movement leaves the tick, queue, RNG and party unchanged.

## Checkpoint boundary

At drained field boundaries the V10 payload contains the 232-byte party layout with schema 10 and fixture 4, followed by seven little-endian 32-bit words. They hold skiff ownership, rods in bag, seal, completion, x, y and the region flags defined in the header. The 260-byte V3 town payload has the same length. Restore distinguishes them by schema and validates content and profile before replacing live state. Tideway reconstructs a temporary field session from the region and flags and requires exact byte agreement, including the roster, coordinates and ownership. Slot 1 uses a separate directory for each Tideway profile. V1–V9 retain their previous handling. There is no conversion between packs.

The travel fixtures cover the standard party before the spire and the cleared party after victory. [#96](https://github.com/phongtrieungo/project-crystal-1/issues/96) owns continuous play from G01, intermediate training and battle states, story actions and the ending. Preserve these V10 checkpoints when extending progression. Desktop controls and the Mac graphics assessment belong to #97. Private comparisons belong to #98.

## Reproduction

Baseline `d2d6ca749a967077bab0d498f2097bb04f260a56` failed PH3-T01 run 1 with `unknown_pack`. From a clean tracked revision on macOS arm64 with Python 3, Make and C99, run

```sh
make phase03-travel-check
python3 -B tests/phase-03/verify_travel.py
make phase01-check phase02-integrated-check
make phase03-passage-check phase03-training-check phase03-summit-check phase03-beacon-check phase03-profiles-check
```

The [verifier](../../tests/phase-03/verify_travel.py) builds temporary native faults. Bypassing the lens must fail T13 at step 2 (walk). Losing the skiff during restore must fail T09 at step 4 (restart). The original build must pass all 27 travel cases and C01/C04 twice under macOS network denial. It compares canonical hashes and ordered semantic payloads across replacement at 0 ms and uninterrupted travel at 10 ms, including an additional command on each path. It also checks skiff acquisition, blocked actions, malformed payloads, profile separation, interrupted replacement and backup recovery. The JSON report records commands, exact revision, environment and diagnostics. See #95 for candidate results.
