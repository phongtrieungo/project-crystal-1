# Windward passage

[Work #89](https://github.com/phongtrieungo/project-crystal-1/issues/89) · [Campaign #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [PH3-C01 contract](../../specs/phase-03/README.md)

The [adapter](../../tests/phase-03/campaign_adapter.py) imports the original synthetic marker `windward-source@1` through LocalPacks in a fresh temporary directory. It validates the pack before replacing a live handle. The [public ABI](../../core/include/crystal_core.h) selects fixture 3 with Classic@1. The core owns the starting party, inventory, command guards and events. Place IDs are local to the fixture.

At seed 7 the party arrives at the quay on tick 0. One claim advances to tick 1. Sailing retains the skiff and emits sailed then arrived on tick 2. Early sailing, a duplicate claim and opening the sealed gate leave the bytes and event queue unchanged. No draws occur.

V8 serializes 248 bytes at a drained command boundary. The 232-byte party layout carries the Windward fixture and schema, followed by little-endian 32-bit skiff ownership, rod count in bag, seal and completion fields. This supports replay comparison only. Checkpoint work belongs to [#92](https://github.com/phongtrieungo/project-crystal-1/issues/92). Existing Lantern Ford saves keep their schemas.

## Reproduce

On macOS ARM64 with Apple clang 21 and Python 3.15, use a clean tracked checkout.

```sh
make phase03-passage-check
python3 -B tests/phase-03/verify_passage.py
make phase01-check phase02-integrated-check
```

At baseline `c0f153b05c227665bcbe93d814c6ec831caa54a0`, creating fixture 3 returned unsupported fixture (3). The [verifier](../../tests/phase-03/verify_passage.py) also compiles a temporary copy without the skiff guard. The oracle exits 1 at run 1, step 2 (sail), reporting ok where skiff_required was expected. The intact client and two fresh six-step runs exit 0 under macOS network denial. A native socket control checks enforcement. Outside macOS the verifier skips OS network denial.

The report includes the revision, toolchain, diagnostics and independent SHA-256 comparisons of the complete states at 0 and 10 ms delays. It checks event payloads, empty second drains, unknown and foreign packs, and restart isolation. See the linked work issue for candidate evidence. Promotion, combat, restoration, desktop playthrough and private comparison remain outside this result.
