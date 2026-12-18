# Phase 03 campaign progression contract v1

[Planning task #86](https://github.com/phongtrieungo/project-crystal-1/issues/86) defines these checkpoints for [Phase 03 #25](https://github.com/phongtrieungo/project-crystal-1/issues/25). The [roadmap](../../docs/development-roadmap.md) requires regional coverage through the ending. Windward is an original, small public example of that path. Its ending establishes only the fixture boundary. Phase exit also requires the region inventory and independent evidence below.

**Completed on 2026-12-18.** The maintainer accepted the original [Tideway campaign](tideway.md) through Dawn Beacon on Apple Silicon macOS. The [exit record](../../docs/knowledge/phase-03-proof.md) covers the five Windward controls, 46 Tideway cases, offline play and recovery. Exact NES parity and release support remain outside this acceptance.

## Windward rules

Start each profile in a clean offline session with seed 7 and pack `windward@1`. Use the four named members in [Lantern Ford](../phase-02/README.md) order with starter classes, no equipped items, zero coins and one rod in the bag. These are independent starting conditions. No conversion from a Lantern Ford save is implied.

| ID | Checkpoint and prerequisite | Expected behavior and regression to catch |
|---|---|---|
| PH3-C01 | Quay to Spire | Sailing needs the skiff. Claim it once at the quay. Sailing retains ownership and lands at the spire. The gate stays locked without a seal. Reject duplicate acquisition and early entry. |
| PH3-C02 | Spire training after C01 | Only a conductor can equip the rod. Promote Neri from spark while preserving her one charge. Equip transfers the rod from the bag. Casting spends that charge. An exhausted cast preserves turn and RNG. |
| PH3-C03 | Spire challenge after C02 | Classic loses one turn on a fallen target. Victory grants one seal and five coins together. Repeating the challenge cannot pay again. |
| PH3-C04 | Beacon after C03 | Save at the spire, terminate the game process, restore slot 1 offline in a fresh process and retry the challenge. A lost seal or repeat reward fails. Opening the gate moves to the beacon and emits the ending exactly once. |
| PH3-C05 | Repeat C04 in both profiles | The same fallen-target intent redirects once in Enhanced and ends combat one command earlier. Both saves retain their own profile and converge on the same resources, draw count and ending. Reject a Classic redirect or a second Enhanced hit. |

The spire challenge uses two passive targets with HP [0, 8] in index order. Only Neri and Ira act, alternating from Neri. Wait passes without a draw. A cast deals three plus one for the equipped rod. Ira's attack deals four. Promoted Neri has power three plus one from the rod. Each successful hit draws once using the [Phase 02 counter rule](../phase-02/README.md), with fixed damage independent of the value. Clamp HP to zero. Clear active HP and turn on victory.

The paired rule is physical auto-retarget under [ADR-008](../../docs/adr/README.md#adr-008--separate-classic-and-enhanced-rules). At draw count one, Ira selects index 0. Classic@1 emits a miss without drawing. Neri then selects index 1. Enhanced@1 redirects Ira to index 1, the first living target. Its redirect precedes the hit. The differing turn, event sequence and victory timing follow from this one rule. Apply no other profile difference.

## Executable interface

Run from the repository root with Python 3 and the standard library.

```sh
python3 specs/phase-03/check.py --self-test
python3 -B specs/phase-03/test_checker.py
python3 specs/phase-03/check.py --case PH3-C04 -- /absolute/path/to/campaign-adapter
```

The first two commands check the oracle and its process protocol. The last exercises the delivered beacon route. Use these targets to build and check individual scenarios.

| Scenario | Command | Additional evidence |
|---|---|---|
| PH3-C01 | `make phase03-passage-check` | [Offline replay and early sailing](../../docs/knowledge/windward-passage.md) |
| PH3-C02 | `make phase03-training-check` | [Charges and equipment](../../docs/knowledge/windward-training.md) |
| PH3-C03 | `make phase03-summit-check` | [Repeated rewards and ordered events](../../docs/knowledge/windward-summit.md) |
| PH3-C04 | `make phase03-beacon-check` | [Offline restart, recovery and ending](../../docs/knowledge/windward-beacon.md) |
| PH3-C05 | `make phase03-profiles-check` | [Paired endings and slot isolation](../../docs/knowledge/windward-profiles.md) |

Repeat `--case` to select multiple scenarios or omit it for all five Windward cases with an adapter. The default self-test includes Tideway. Each case runs twice in separate adapter processes with a 60 second limit per run. A failure, timeout, invalid JSON, missing or extra row, or unequal projection exits nonzero. Report the first mismatching step with its one-based index.

[Cases](cases.json) concatenate ordered segments. Each row specifies operation, arguments, result code, ordered event IDs and changed snapshot fields. Start supplies all fields. Other omitted fields retain their previous values. The checker expands the hand-authored deltas before comparison. For example, the first rejected sail must still report the complete quay state.

- Read one UTF-8 JSON object on stdin with integer `version` 1 and a `steps` array of objects with `op` and `args`. Only the checker reads the expected results.
- Write one JSON array on stdout. Return exactly `code`, `events` and full `state` for each operation. Object key order is immaterial. Array order and JSON types matter. Use stderr for diagnostics.
- Project the current profile, place, skiff ownership, Neri's class and charges, rod location, enemy HP array and active actor (both null outside battle), cumulative draw count, seal, party coins and completion flag. Use the exact keys and values in the start rows. Storage operations emit no gameplay events.
- The adapter drives the public boundary and isolates storage per start. The core owns transitions, collision, RNG, rewards and ordered events. Drain once per operation and verify a second drain is empty. Rejections preserve state, tick, RNG and queue. Presentation only sends intents and consumes semantic outputs.

## Evidence beyond the projection

Follow the [testing strategy](../../docs/testing.md), [ADRs](../../docs/adr/README.md) and [phase workflow](../../docs/knowledge/review.md#phase-work-from-planning-to-handoff). Review and merge this contract before assigning implementation. At triage link each ID to a work issue, pin the contract revision and record blockers. Scope the following evidence separately.

1. **Core and storage.** Run against the delivered adapter, inspect its wiring and compare full canonical hashes and events across repeated runs, changed pacing and uninterrupted versus restored suffixes. Verify process replacement with only persistent files retained. Test incompatible pack/profile rejection without mutation, truncation, interrupted writes, backup recovery and explicit prior-schema handling. Retain [Phase 01](../phase-01/README.md) and [Phase 02](../phase-02/README.md) checks including V7 and PH2-P09. No save format or dependency changes here.
2. **Regional coverage.** Before phase exit the campaign owner must inventory every intended region and transition from opening to ending. Assign stable behavior IDs and versioned inputs and expectations for entry, map gates, vehicles, classes, charges, equipment, encounters, flags and exit. Extend the executable cases for uncovered paths. Require a connected offline desktop playthrough and restored checkpoints at each regional boundary on one revision. Report gaps and unsupported targets.
3. **Private comparison.** The maintainer owns authorized reference observations using the [behavior template](../behavior-template.md). Match revision, starting state, RNG and commands per checkpoint. Compare Classic first. Investigate mismatches before claiming parity. For each intentional change link the decision, rule version and paired test with the first differing event and downstream effects. Keep source material and traces outside Git. Publish only reviewed IDs, hashes and counts. Missing observations remain blocked.
