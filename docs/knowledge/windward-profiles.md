# Windward paired endings

[Work #93](https://github.com/phongtrieungo/project-crystal-1/issues/93) · [Phase #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [PH3-C05](../../specs/phase-03/README.md) · [ADR-008](../adr/README.md#adr-008--separate-classic-and-enhanced-rules)

The core shares the physical targeting rule with [Lantern Ford](enhanced-targeting.md). The original Windward v1 scenarios start independently at seed 7. Apart from the profile identifier, both routes match through Neri's wait on tick 8. Ira then selects fallen index 0 with one draw consumed, four HP on index 1 and no charges left.

| Observation | Classic@1 | Enhanced@1 |
|---|---|---|
| First different event, tick 9 | Step 15 emits miss. No draw. Neri acts next. | Step 37 emits retargeted from 0 to 1, then one hit for four. |
| Victory | Neri attacks index 1 at step 16, tick 10. | Ira wins on the redirected attack at step 37, tick 9. |
| Resources | Draw two, five coins and the seal arrive on tick 10. | The same draw and reward arrive one tick earlier. |
| Cleared challenge, save, restart, cleared retry | Steps 17–20 preserve tick 10. | Steps 38–41 preserve tick 9. |
| Gate and repeated gate | Steps 21–22 reach the beacon on tick 11. | Steps 42–43 reach it on tick 10. |

Both victories clear the turn and targets and emit hit, victory, seal awarded and coins awarded in order. Both endings emit arrived then ending once, then return finished on retry. The party, health, equipment, charges, inventory, coins, seal, skiff, draw count and completion agree. The final hashes differ because the profile and tick remain part of the canonical bytes. Living targets, spell validation and waits retain the same behavior.

## Storage and verification

The [adapter](../../tests/phase-03/campaign_adapter.py) selects the requested profile on each new worker. Slot 1 keeps its original Classic path under `slots`. Enhanced uses `slots-enhanced-v1` under the same storage root. Both use the [existing V8 checkpoint](windward-beacon.md). A foreign profile returns incompatible profile before replacement, even with a valid backup.

Run on a clean tracked checkout with Python 3, Make and a C99 compiler.

```sh
make phase03-profiles-check
python3 -B tests/phase-03/verify_profiles.py
python3 -B tests/phase-02/verify_targeting.py
```

At baseline `8a5db5c5198e96f9f88442066bdfd001d6156fac`, the paired route exited 1 with invalid profile or seed. The [verifier](../../tests/phase-03/verify_profiles.py) separately enables Classic redirection and injects a duplicate Enhanced hit event. The latter test expands only the temporary event buffers to expose the sixth event safely. The oracle exits 1 at the first differing attack, step 15 and step 37 respectively. The intact 43-step scenario passes twice, exit 0.

On macOS the intact pair runs under network denial. The verifier compares independent full-state SHA-256 hashes and ordered events at 0 and 10 ms delays, verifies four distinct workers per pair and checks uninterrupted play against restored play. A shared-root test checks both slot files and both directions of cross-profile rejection. The JSON report includes revision, toolchain, commands and diagnostics. See #93 for the candidate evidence. This synthetic result leaves regional coverage, desktop play and private reference comparison open.
