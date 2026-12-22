---
name: jrpg-game-design
description: Review Project Crystal JRPG chapter pacing, objectives, exploration, dialogue, encounter recovery and reward clarity. Use for route walkthroughs, softlock checks and playtest analysis. Leave story approval, balance changes, core implementation and UI production to their owners.
---

# Review a playable chapter beat

Work within the [project workflow](../project-crystal-game-dev/SKILL.md). Start with the assigned beat in [The Fading Light](../../../specs/chapter-01/README.md), the [map contract](../../../specs/chapter-01/maps.md) and the [campaign brief](../../../specs/campaign-narrative/README.md). Protect the ferry rescue and the second bell. The bell creates urgency without a deadline. Keep writer knowledge out of player-facing cues.

## Trace the player's decisions

Pick an entry state, a concrete goal and an observable endpoint. Record the profile, party, inventory or flags needed, and what a new player can know. At each choice write down the visible clue, likely action, actual response, recovery and next objective. Compare the intended route with a plausible mistake from the same start.

- **Exploration.** Give the player a landmark and a usable direction. Check the view after leaving a building and approaching a locked threshold from the wrong side. Verify that the interaction prompt helps the player turn or move into range.
- **Dialogue.** Identify what new information changes the next decision. Test skip, repeat and return after a detour. Check that the objective remains discoverable after a transient notice disappears. Keep character identity through party reordering.
- **Encounters.** Check warning, contact, retreat to safety, re-entry and a path back to town. Separate encounter contact from victory. Keep the authored prowler and Warden in scope only where delivered. Test recovery without requiring a specific class, consumable or unused spell.
- **Rewards.** Pair each grant with a visible consequence. Check a failed attempt leaves state intact, a valid retry grants once and repetition cannot duplicate it. Compare optional preparation with the minimum route. Escalate mandatory purchases or altered payouts.
- **Pacing.** Compare decisions, repeated interactions and backtracking between routes. Count commands separately from elapsed time. For a human test, record time to first purposeful move, wrong turns, requests for help and the player's description of the next goal. Treat the chapter's minute ranges as design targets.

## Decide and hand off

Try the [Lantern Ford comparison](../../../docs/knowledge/jrpg-design.md). If the gate stays locked, check whether Sen is reachable and can still grant the pass. A recoverable wrong turn can expose unclear feedback. Losing the sole progression source without an alternative is a softlock. Reject that route even if the direct path passes.

Label each finding as observed play, automated replay, source inspection, design intent or proposal. Use the [testing skill](../godot-game-testing/SKILL.md) for evidence boundaries. Report the smallest failing sequence, expected and actual cues, correction, retest and remaining uncertainty. Never infer comprehension from a passing script.

Send changes to gates, balance, drops, RNG, persistence or profile behavior to core review. Send story, motivation, dialogue and reveals to the maintainer. Route approved display changes to presentation. Keep proposed changes out of the accepted specification and implementation until assigned.
