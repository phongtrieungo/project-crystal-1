# Windward checkpoint and beacon

[Work #92](https://github.com/phongtrieungo/project-crystal-1/issues/92) · [Phase #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [PH3-C04](../../specs/phase-03/README.md)

After the [spire victory](windward-summit.md), save slot 1 before opening the gate. The [adapter](../../tests/phase-03/campaign_adapter.py) waits for the saving worker to exit. A fresh worker receives the storage directory and remaining commands. It validates the persisted Windward manifest, loads the slot and discards the temporary handle’s initial arrival. Saving and restoring emit no gameplay events.

The restored challenge returns `cleared`. The gate requires the seal and advances the party to the beacon, emitting `arrived` then `ending` on tick 11 of this route. Another gate attempt returns `finished` without changing the tick, rewards, draws or queue.

## Compatibility and recovery

The [public ABI](../../core/include/crystal_core.h) writes the existing [248-byte V8 layout](windward-passage.md) only at the drained, cleared spire through `crystal_write_spire_checkpoint`. This is Windward's first supported checkpoint. Earlier V8 replay bytes are eligible only if they validate as a cleared spire. V9 battle traces cannot be restored. Corridor V1 and Lantern Ford V2–V7 keep their own readers. There is no cross-pack migration.

The core rebuilds a temporary instance, validates identity, profile, roster, resources, counters and quest state, then compares the complete encoding before replacement. The [POSIX store](../../storage/checkpoint_store.py) checks the envelope and SHA-256, stages writes and retains a previous copy. Missing, truncated or invalid state can fall back to that copy. An incompatible schema, pack or profile is rejected explicitly. Failed loads leave the active handle unchanged.

## Local verification

Use a clean tracked checkout on Apple Silicon macOS with Python 3, Make and C99. The original synthetic fixture is `windward@1`, Classic@1, seed 7.

```sh
make phase03-beacon-check
python3 -B tests/phase-03/verify_beacon.py
make phase03-summit-check phase03-training-check phase03-passage-check phase01-check phase02-integrated-check
```

The previous adapter at `cc046d65da130317e148604b4c93c86869b684e7` exited 1 on an unsupported command. The [verifier](../../tests/phase-03/verify_beacon.py) compiles a temporary core that loses the seal after restore. The oracle exits 1 at run 1, step 19 (restart), expecting true and receiving false. The intact adapter passes all 22 steps twice, exit 0.

Under macOS network denial the verifier checks distinct worker IDs, compares full hashes and ordered events against the uninterrupted route at 0 and 10 ms delays, and checks recovery using a different seed. It also exercises a real V7 round trip and both cross-pack rejection directions. See #92 for exact candidate evidence. Enhanced targeting, desktop integration and private parity remain separate.
