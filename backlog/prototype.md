# Cornelia vertical slice

Target the opening 15–30 minutes. All items are planned. Phase 0 may use disposable probes when authorized. Feature work depends on a recorded architecture disposition and separate implementation scope.

| ID | Depends on | Work item | Acceptance evidence |
|---|---|---|---|
| P00 | Discovery assignment | Execute candidate audit and decide core and frontend independently | Completed probe matrix, revision, trade-offs and ADR dispositions. |
| P01 | P00 | Establish headless command, save and replay contracts | Synthetic seeded trace repeats across two runs and a restore. |
| P02 | P01 | Import local supported data into versioned semantic content | Supported revision loads. Wrong revision returns a diagnostic. Public package contains only cleared fixtures. |
| P03 | P01, P02 | Create four party members from the six original classes | Names, starting stats, resources and order survive a save/load. |
| P04 | P02, P03 | Walk Cornelia, enter buildings, talk, shop and equip | Collision, transitions and interaction agree with the core. Purchase updates funds and equipment exactly once. |
| P05 | P03, P04 | Resolve an overworld encounter | Physical attack, spell charge, item, flee attempt, turn order, victory and rewards have reproducible cases. |
| P06 | P04, P05 | Enter Chaos Shrine, defeat Garland and resolve rescue | Boss outcome advances the correct flags. Returning to the castle opens the bridge once. |
| P07 | P01, P06 | Save in the field, restore and cross the bridge | Party, flags, inventory, RNG and rules version survive restart. Crossing completes the route. |
| P08 | P04, P05 | Dress town and battle in original HD-2D placeholders | Camera keeps doors and targets visible. Switching quality profiles preserves collision and combat results. |
| P09 | P05 | Implement first versioned enhancement, physical auto-retarget | Seeded fallen-target case matches reference in Classic and selects a valid target in Enhanced. |
| P10 | P07, P08, P09 | Run desktop acceptance and browser feasibility regression | Record build/device, replay, save recovery, accessibility and performance results. File remaining target gaps. |

**Acceptance route.** Start with an empty profile, import locally, create a party, shop and equip in Cornelia, finish an encounter, enter Chaos Shrine, defeat Garland, return to the castle, save, quit, reload and cross the repaired bridge. Verify quest rewards cannot repeat. Play the same battle from the same seed in Classic and Enhanced and account for each difference. Record the run offline after import. Campaign completion, final art and six-platform release belong to later milestones.
