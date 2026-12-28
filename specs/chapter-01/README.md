# Chapter 01 · The Fading Light

[Chapter #193](https://github.com/phongtrieungo/project-crystal-1/issues/193) · [Design #194](https://github.com/phongtrieungo/project-crystal-1/issues/194) · [Milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/19) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/17)

**Writer spoilers · approved narrative revision.** The [campaign brief](../campaign-narrative/README.md) expands the Warden’s motive and the ending. The original rescue, chapter boundary and rewards remain in place. The letter, lights and ledger are planned story beats.

**Story approved · 2026-12-18.** The maintainer approved the ferry rescue, return of the lens and second bell pointing to Kite Harbor. The game design below is a proposal for playtesting. A first-time player should be able to guide four adventurers through one original 30–60 minute chapter offline on Apple Silicon. The first playtest ends at the forest gate. The chapter ends when the player takes the newly opened road toward Kite Harbor. Boarding a ship belongs to Chapter 02.

The [approved design direction](design-decisions.md) covers the village, ordinary encounters, battle staging and early platform trials. Keep the authored prowler and Warden triggers below in both profiles.

[Enhanced Combat](enhanced-combat.md) adds a design review before CH01-07. Resolve EC-11 before starting #200. The proposed optional reactions preserve the untimed route, shared story gates and Classic profile. Current executable cases are unchanged.

## The promise to the player

At dusk, every household in Lantern Ford lights a lamp in its window. A tower lens gathers those tiny lights into a beam that guides the last ferry home. Tonight the windows are bright and the tower is dark. From the river comes a distress bell. The player can see its reflection moving downstream.

The bell gives the party a reason to hurry. There is no hidden timer. A player who explores, rests or learns the combat system can still save the ferry.

### Party and stakes

Use Ira, Neri, Toma and Vale as default names. Party setup confirms the four members, their names and their order. Classes are fixed per person since the [2026-12-27 decision](../../docs/knowledge/chapter-01-village.md#rules). Key dialogue follows character identity through reordering and uses the player's chosen names. No puzzle requires a particular class or an unspent spell.

| Character | What they want | What they do |
|---|---|---|
| Ira, a ferry hand | Get the last boat home | Recognizes the bell and calls the party together |
| Neri, the Keeper's apprentice | Repair the light she was trusted to tend | Releases the clamps on a cracked lens and follows its echo to the cave |
| Toma, a carpenter | Keep the village dry through the flood | Spots the flood line and identifies a safe ledge |
| Vale, a traveling musician | Find the source of a second bell | Hears the difference between the guardian's warning and its attack |
| Keeper Sen | Bring every passenger ashore | Issues the forest pass, mounts the returned lens and opens the road |

## Scenes and player actions

The lines below are original writing cues for the chapter. The stable IDs let dialogue, objectives and tests refer to the same moments. Store localized text outside simulation state. Each scene can be skipped without losing its objective or granting a second reward.

| Beat | Minutes | Player action and visible result | Dialogue cue |
|---|---:|---|---|
| B01 · Last ferry | 2–4 | Start a party. Watch the tower fail, then take control in the square facing the dark lantern. A rope of lit windows leads to the hall. | Ira — “Three rings. That's the last ferry. They can't see the bend.” |
| B02 · The empty frame | 5–10 | Visit Sen. The villagers blame a thief. Neri saw the lens pulled into the millrace. Take the pass. Prepare at the shop or inn, then show the pass at the north gate. | Neri — “I opened the clamps. Something pulled it right out of my hands. Listen. The pieces are still singing.” |
| B03 · A path above water | 5–10 | Follow flood marks through Reedwood. Fight a reed prowler, or flee and approach again. Explore the side trail for supplies. The high path leads to Echo Cave. | Toma — “See the reeds caught in that branch? Stay above it.” |
| B04 · Echo Cave | 6–12 | Explore the upper gallery. A lantern reflection marks the stairs. Take the optional chest detour, descend and aim two fixed mirrors to reveal the passage to the guardian. | Vale — “The first note comes from the river. The second comes from behind that wall.” |
| B05 · The bell keeper | 5–10 | Defeat the Resonant Warden, a flooded bronze shell guarding the fragments. Its cracked plates fall open around a newly fused lens. Hear the [Warden’s warning](../campaign-narrative/README.md#the-wardens-last-words). The party doubts it. Take the lens automatically and use the return passage. | Neri — “It was holding the pieces together.” |
| B06 · A hundred lights | 5–9 | Put the lens in Sen's hands. The hundred reflections meet in the lens and the beam sweeps the bend. The ferry answers with one long ring. Passengers disembark and the road barrier lifts. After the celebration a passenger delivers a thirty-year-old letter predicting the party’s victory. | Sen — “There. Count them with me. Every last one.” |
| B07 · The distant answer | 2–5 | Return to the Reedwood fork. Take the east road. After the second bell the dark tower across the bay lights, then others follow. Cut to Sen closing a book of the party’s names. One is crossed out. Save the completed chapter and offer Continue or Title. | Vale — “That last bell wasn't ours. It came from Kite Harbor.” |

If the player has bounced off a locked road, the restored light should make the change legible from the same camera angle. Continuing a completed game returns to the safe side of the signpost with the road open, the ferry docked and the chapter complete. It cannot replay the reward or start Chapter 02.

## World and systems

[CH01-02](https://github.com/phongtrieungo/project-crystal-1/issues/195) defines [tile coordinates, collision, camera bounds and the interactive atlas](maps.md). Each connection below is walkable in both directions, except the final chapter boundary. Arrival tiles must be clear of doors and encounter triggers. The cave return shortcut opens after victory and must also be usable after reload.

| Area | Required route and interactions |
|---|---|
| Lantern Ford | Square ↔ Keeper's Hall, outfitter, inn, two houses and north gate. One resident explains the ferry bell. Another hints that the lantern needs the whole village. Show a dark and restored waterfront. |
| Reedwood | Gate ↔ fork ↔ high path ↔ cave mouth. West spur leads to optional supplies. East spur ends at the barrier and harbor signpost. A denied exit names the next objective. |
| Echo Cave | Upper gallery ↔ chest alcove and stairs ↔ lower mirror room ↔ Warden chamber. Each mirror locks into alignment on interaction, in either order. Both persist. Show an etched line and a light beam for each. No reset trap. |
| Harbor road | At the signpost offer “Leave for Kite Harbor” or “Stay”. Staying leaves free exploration available. Completion needs explicit departure. |

### First playable balance targets

These are tuning proposals for CH01-06 through CH01-08. Review the combat tables and seeded examples before implementation. Do not change existing prototype formulas.

- **Preparation.** Start with 12 coins and one tonic. Offer a 6-coin reed guard, a 3-coin tonic and a 2-coin inn rest that restores HP and charges. Preview equipment effects. Permit resting for free at zero or one coin. Do not charge a party that is already rested. A failed purchase changes nothing. No purchase is mandatory.
- **Reedwood.** The first prowler actively attacks. A win grants 4 coins and 10 party XP once for that encounter. At 10 XP the party advances to level two. A successful flee returns to the prior safe tile with no payout. Keep a path back to town. The optional west cache and cave chest each hold one tonic with independent claim flags.
- **Warden.** Alternate a light hit, a ringing warning and a heavy wave. Show the warning as an expanding ring and a text cue for one full party response. In Enhanced, Guard reduces the wave. Classic has no Guard, so tune its wave for ordinary commands. Healing, ordinary strikes and spells remain useful. A basic party must be able to win without a consumable or a spell. The Warden grants the lens once. No random drop gates the story.
- **Recovery.** Offer a field save before the Warden. Defeat offers retry from the pre-encounter snapshot or load from a valid field slot. Retry restores party, items, XP, RNG and flags together. Do not overwrite a good slot on defeat. Completion must survive restart. If writing fails, retain the last valid slot and offer retry before leaving.

## Quest contract

Use an independent original pack, ID `fading-light@1`. Never import progress implicitly from the [Tideway prototype](../phase-03/tideway.md). Its single-tile travel, early skiff and lens interactions remain regression fixtures. Keep chapter slots isolated by pack and profile. Use [field schema v1 and the rejection tests](../../docs/knowledge/chapter-01-field.md) under ADR-012.

| Core milestone | Prerequisite | First committed result | Repeat or denied action |
|---|---|---|---|
| Pass | Talk to Sen in the hall | Pass and forest access | Repeat directions only |
| Mirrors | Reach the lower room via the forest | Set left or right independently | No second alignment event |
| Guardian | Both mirrors aligned, win the fight | Defeated flag, one lens and shortcut | Loss leaves all three unset. No second encounter reward |
| Restoration | Return to Sen carrying the lens | Consume lens, restore tower, dock ferry, open road and award 9 coins atomically | No lens gives directions. After restoration greet only |
| Completion | Confirm departure at the open road | Mark chapter complete once | Stay, blocked or already completed leaves progress unchanged |

The core owns position, actor turns, RNG, quest state, rewards and ordered events. The frontend sends intents and shows snapshots. Keep the Classic miss and Enhanced retarget behavior under [ADR-008](../../docs/adr/README.md#adr-008--separate-classic-and-enhanced-rules). The maintainer approved Godot 4.6.1 Compatibility, typed GDScript and the thin C bridge on Apple Silicon under [ADR-002 and ADR-017](../../docs/adr/README.md). The [asset contract](../assets/README.md) governs original sources and provenance. No external assets, private reference input, release target or dependency adoption is required for planning.

## Production handoffs

| Owner | Inputs and outputs |
|---|---|
| CH01-02 and CH01-05 | Supply one shared map manifest with stable map, exit, NPC, chest and spawn IDs. Use plain collision geometry until art arrives. Test movement and save recovery independently of scene dressing. |
| CH01-03 and CH01-04 | Use A02 movement [#138](https://github.com/phongtrieungo/project-crystal-1/issues/138), forest #141, town #145 and cave #146. Provide four-direction party and NPC sheets, walkable sets, a ferry, a barrier, two mirror states and dark and lit lantern variants. |
| CH01-06 through CH01-09 | Wire Sen's interactions, commerce, encounter rules and scenes to core events. A02 battle #139 and A06 enemies #150 and #151 supply the party, prowler and Warden animations. The Warden needs distinguishable idle, warning, strike and cracked poses. |
| CH01-10 and CH01-11 | Use A10 #163 and A09 #160. Contrast three short distress rings with a sustained safe-arrival bell. Pair both with captions. Repeat the distress rhythm from the east at B07. Provide visible turn, charge, objective, save and reward states. |
| CH01-12 | Gather build, save, input, timing and provenance evidence across all four playtests. Record failures and retest the corrected revision. |

## Mac playtests and ownership

| Build | Stories | What a player should be able to demonstrate |
|---|---|---|
| PT-01 | 02–06 | Walk the dressed village, enter and leave buildings, find Sen, buy and equip, rest, save and return to an open forest gate. Is the route clear without an overlay? |
| PT-02 | 07 and 11 after village integration | Leave the outfitter, fight in Reedwood, gain a level and resume after quitting. Can the player explain the enemy's turn and the cost of a spell? |
| PT-03 | 08 | Navigate both cave floors, collect treasure, align the mirrors, survive the Warden and return with the lens. Can the player anticipate the wave without audio? |
| PT-04 | 09, 10 and 12 after UI integration | Start fresh, restore the lantern, see the rescued passengers, choose departure and resume a completed save. Does the second bell explain where to go next even when the player skips the final scenes? |

PT numbers identify review points. Contributors can build the cave while interface work proceeds. For each checkpoint record the packaged revision, hardware, controls, normal and reduced-motion captures, observed result and friction. For PT-04 time a first-time player without coaching. Record missed objectives and deviations from the duration target. Check both rules profiles, offline restarts, interrupted saves, rejection of incompatible data and prior phase regressions. The maintainer decides acceptance on #193.

## Planning checks

[Scenarios](cases.json) identify the issue, prerequisites and observable check for each assignment. The [checker](check.py) validates the planning inventory, dependency order, playtest coverage and a synthetic quest trace. Run from the repository root with Python 3.

```sh
python3 -B specs/chapter-01/check.py
python3 -B specs/chapter-01/check.py --case CH01-01
python3 -B specs/chapter-01/check.py --self-test
```

The [quest trace](quest.json) models milestone actions at their interaction points, excluding travel and combat math. Each row projects the outcome after the action. The reward column counts only coins awarded by Sen. A win before both mirrors represents a denied attempt to start the fight. The checker also exercises the opposite mirror order.

The scoped command validates shared invariants and prints the selected assignment. The self-test must reject broken copies before accepting the original. Runtime acceptance still needs the delivered core and packaged game. Before starting each implementation story, pin the approved revision, define the relevant adapter commands and expected observations, then run the negative and corrected cases on that build.
