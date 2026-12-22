# GW-06 · Finding the way out of Lantern Ford

[Issue #221](https://github.com/phongtrieungo/project-crystal-1/issues/221) · [Design skill](../../.agents/skills/jrpg-game-design/SKILL.md) · [B01–B03](../../specs/chapter-01/README.md) · [Map coordinates](../../specs/chapter-01/maps.json) · [GW-06 contract](../../specs/godot-workflow/scenarios.json)

Baseline `cab59df66252845b1493922ec9fb0096dd9a42f0`. See the PR linked from #221 for the tested revision and report. Run from the repository root with Python 3 and a C compiler. Set REPORT to the saved PR JSON.

```sh
python3 -B tests/godot-workflow/verify_route.py --lose-pass
python3 -B tests/godot-workflow/verify_route.py
python3 -B specs/godot-workflow/check.py --case GW-06 "$REPORT"
```

## Route review

The [native probe](../../tests/godot-workflow/verify_route.py) drives the original [field bridge](../../frontend/extension/field_bridge.c) from fresh Classic and Enhanced starts. The cue column comes from [HUD priority](../../frontend/chapter/field_hud.gd) and [notice handling](../../frontend/chapter/field.gd). No human session or rendered legibility test was conducted.

| Decision | Native replay | Cue found in source |
|---|---|---|
| B01 → B02. Find the Keeper to help the ferry | Start at (15,11) with no pass. The direct route approaches the Hall at (8,7). | The normal Ford hint names Sen, Keeper’s Hall and the teal roof. The opening bell and window lights are story intent. |
| Try the north gate first | From (15,1), face north and confirm. Status 30, event 0. State bytes stay unchanged. | The threshold prompt names Reedwood. Denial replaces it with “Visit Sen in Keeper’s Hall”. |
| Seek Sen in the Hall | Return to (8,7), enter and walk north three tiles. At (5,4) face south and confirm. Status 17, event 0. State stays intact. | “Nothing to use here” overrides “Face Sen and press E.” Turning clears the notice. |
| Correct the facing and retry | Face north and confirm. Event 4 sets the pass flag. Repeating returns 17 without a second grant. | “Forest pass received” confirms the reward. The ordinary Hall hint directs the party south. |
| Return to the gate | Leave the Hall, face north at the gate and confirm. Event 3 leads to Reedwood (13,21) with the pass. | The zone name changes. The landing prompt takes precedence over the high-path hint until the party moves away. |
| B03 boundary | Walk north four tiles and attempt a fifth. Contact 6, retreat 7 and renewed contact 6 preserve a retry from (13,17). | The encounter prompt offers Esc. Combat, rewards and victory remain outside the probe. |

## Failure and correction

The synthetic fault suppresses future confirmations aimed at Sen after the failed interaction. It leaves doors and movement alone. With no other pass source the direct route still works but the retry fails at input 39, expecting status/event 0/4 and receiving 17/0. Require exit 1 at that checkpoint. This simulates a softlock for review. The shipped field did not exhibit it.

Remove the fault and rerun. Both profiles reach Reedwood in 40 direct or 63 detour inputs, including a duplicate reward check in each. The extra 23 commands include turns and retries. They measure effort on these paths only. Require exit 0. The report checker independently compares two decisions and should exit 0.

## Proposed playtest

The gate gives a destination but leaves the prerequisite implicit. Test the proposed denial “You need a forest pass. Ask Sen in Keeper’s Hall under the teal roof.” Keep the gate and pass rules unchanged. During [PT-01](../../specs/chapter-01/README.md), ask first-time players what they need and where they will go before giving help. Compare unprompted returns, repeated denials and time to the Hall with the current cue. No improvement has been measured.

Ask the maintainer to approve story or dialogue revisions. Refer alternate pass sources, balance and rewards to core review. Reaching Reedwood completes this sample only. PT-01 also requires village dressing and services. Chapter completion requires departure toward Kite Harbor.
