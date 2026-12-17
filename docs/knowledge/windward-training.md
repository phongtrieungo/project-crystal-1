# Windward spire training

[Work #90](https://github.com/phongtrieungo/project-crystal-1/issues/90) · [Phase #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [PH3-C02 contract](../../specs/phase-03/README.md)

After the [passage](windward-passage.md), the public core promotes Neri in slot 1 from spark to conductor. She keeps one charge and gains base power three. The single rod moves from the bag to Neri and adds one power. Casting deals three damage without the rod and four with it. Only Neri and Ira alternate. Toma and Vale retain their starting state.

The [ABI](../../core/include/crystal_core.h) uses Windward command IDs 9–11 for promotion, equipment and challenge. The battle interface takes the active party slot and a zero-based target index. A cast emits charge spent (slot, remaining charges) followed by hit (target, damage). Waiting emits the actor slot without consuming a draw.

V8 remains available outside combat. Active battles require the 272-byte V9 replay layout. After the schema word changes to 9, the V8 fields are followed by six little-endian 32-bit values for actor slot, target count, and two ordered ID/HP pairs. A V8 request during battle returns incompatible schema. See [spire checkpoints](windward-beacon.md) for V8 restore eligibility.

## Local verification

Use a clean tracked checkout with Make, C99 and Python 3. The fixture is original synthetic Windward v1, Classic@1, seed 7.

```sh
make phase03-training-check phase03-passage-check phase01-check phase02-integrated-check
python3 -B tests/phase-03/verify_training.py
python3 -B tests/phase-03/verify_passage.py
```

At baseline `3bf182747bab58c96fb2ab783bf43b63751f7c01` the C02 adapter exited 1 with invalid campaign command. The [training verifier](../../tests/phase-03/verify_training.py) removes the charge debit in a temporary build. Run 1 fails at step 11 (cast) with one charge instead of zero, exit 1. The intact adapter passes 13 steps in two fresh processes, exit 0.

On macOS ARM64 the verifier runs the intact route under network denial. It compares ordered event payloads and independently encoded whole-party state hashes at 0 and 10 ms delays. It checks duplicate equipment, invalid targets, exhausted casts and rejection without tick, turn or inventory changes. The JSON report includes the candidate revision and commands. See #90 for handoff evidence. Victory, rewards, saves, Enhanced behavior and private comparisons remain separate.
