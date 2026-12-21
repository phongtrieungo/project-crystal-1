# Campaign Narrative · Fate, Secrets and Consequences

**Writer reference. Spoilers for The Fading Light.** [Tracker #248](https://github.com/phongtrieungo/project-crystal-1/issues/248) · [Milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/23) · [Stories and dependencies](https://github.com/users/phongtrieungo/projects/9/views/21)

## The promise

Four people save a ferry. A letter written thirty years earlier says they would. If someone could describe their victory before they were born or before they met, what could they still choose?

The rescue matters even if the prediction is true. Give the passengers time to find their families. Let Ira count the last person onto the quay. A later revelation must never undo that victory. Carry the question of fate through decisions about whom to trust, which promises to keep and what people owe one another when the consequences reach another shore.

## Approved story direction

The beacon guides ships and can transmit an ancient signal beneath the sea. The Resonant Warden has spent three centuries keeping the second function silent. Ordinary navigation remained possible during that time. When the lens cracked, the Warden deliberately took it out of service to protect the village from what lies below. The party restores the beacon to save the ferry and unknowingly restores the signal too.

The following staging connects that direction to the [existing seven chapter beats](../chapter-01/README.md#scenes-and-player-actions). The mechanics of the signal and the cause of the lens fracture remain open to ND-02.

| Beat | What happens | What the audience can infer |
|---|---|---|
| B01 | Three distress rings carry from the river. The tower is dark. | The last boat cannot see the bend. There is no hidden countdown. |
| B02 | Neri admits releasing the cracked lens from its clamps. Before she could lift it free, something pulled it into the millrace. She heard the fragments singing. The village blames a thief. | Neri blames herself. Neither she nor Sen confirms who took the lens. |
| B03 | Toma reads the flood marks and leads the party above the water. | Amid the practical work of crossing, allow a small moment of friendship. The prowler still guards the fork. |
| B04 | Vale hears a reply from behind the stone. The two mirrors open the way. | A sound that first seems to be an echo has a source. The optional chest holds no required clue. |
| B05 | Defeated, the Warden opens its plates around the fused lens. It speaks before it collapses. The party takes its warning for a last attempt to stop the rescue. | The Warden was keeping something quiet. Its motive can be reconsidered without revealing what sleeps below. |
| B06 | Sen mounts the lens. The ferry sounds one long ring and docks safely. After the reunion, a passenger hands one hero a sealed letter dated thirty years earlier. It names that hero and describes tonight’s victory over the Warden. | Someone anticipated this particular evening. The letter gives no explanation. It is a narrative prop, with no new inventory slot or quest gate. |
| B07 | On the east road, three answering rings come from Kite Harbor. The dark tower across the bay lights. A second light appears farther out, then another. Cut back to Sen closing a book containing the four heroes’ names. One is crossed out. | The player sees the book. The party sees the lights and hears the bell. None of them has seen Sen’s page. |

### The Warden’s last words

> “I have kept this light silent for three hundred years.”
>
> “Why do you insist on waking them?”

Let the sound fall away before the return trip. Later, give the ferry its full moment of celebration before the letter changes the mood. End on the closed book. Preserve the east-road objective and the existing Continue or Title choice. Provide captions and accessible descriptions for the bells, successive lights and struck name without revealing an identity still reserved for design.

## Questions for the writers

| Thread | Established | Decision still needed |
|---|---|---|
| The letter | A rescued passenger delivers a decades-old prediction to a party member. | Who wrote it, how did it survive, why this recipient and what detail could disprove it? |
| The ledger | Sen has all four names and one is crossed out. | Which name, who drew the line and what does it mean? Do not assume death, betrayal or a link to the recipient. |
| The signal | The Warden deliberately suppressed it. The restored beacon awakens a network. | Who built it, what is listening and what did the Warden fear? |
| The ending | Decisions must matter even when events appear foretold. | Which decision tests that promise, who pays the cost and how will earlier choices change the resolution? |

Track facts separately for player, party, witnesses and factions. Use stable character identities for Ira, Neri, Toma and Vale, with player-chosen names for display. Reordering, changing roles or using duplicate names must never redirect the letter or change whose name is marked. Decide intended recipients during design, before writing localized lines.

## Routes and consequences

Chapter 01 still ends at the east road. Sailing belongs to Chapter 02. Explore the following alternatives after departure as candidates for ND-07, subject to map review.

| Possible path | Distinct discovery | Shared obligation |
|---|---|---|
| Kite Harbor and the royal navy | An official record of the lights and a faction with a reason to keep it quiet | The player learns where the next signal came from. |
| A damaged bridge, hidden passage and lost settlement | A witness remembers a different history of the network. | A player who skips the harbor investigation can still locate the next signal. |

The Sunken Road is a possible meeting point. Preserve one consequence beyond it, such as which witness will speak when the party returns. A fishing village can reward curiosity with context. Every required clue needs a path for players who miss it. Rejoining routes must preserve earlier choices without granting the same unique reward twice. These ideas do not add exits, alter the [Tideway prototype](../phase-03/tideway.md) or authorize skipping a vehicle gate.

## Review and handoff

Use the story register below to record a passing and a failing walkthrough at one revision. A fact available only in Sen’s private scene cannot drive the party’s next objective. A player who skips every optional scene must still know to head toward Kite Harbor. Check both profiles, renamed parties, muted audio, cutscene skips, retries and a completed save resumed on the safe side of the signpost.

Keep the existing single lens, shortcut, nine-coin restoration, rescued passengers and chapter completion intact. The C core owns persistent facts and rewards. Godot presents ordered events and localized text. Changes to flags, maps, saves or replay require a separate assignment and versioned, independently reviewed cases under the [architecture decisions](../../docs/adr/README.md). Current planning checks cannot establish narrative quality or runtime delivery.

## Story register

| Story | Design review | Direct prerequisites |
|---|---|---|
| [ND-01](https://github.com/phongtrieungo/project-crystal-1/issues/249) | Establish the central mystery and campaign ending | None |
| [ND-02](https://github.com/phongtrieungo/project-crystal-1/issues/250) | Reconcile world history and ancient civilizations | ND-01 |
| [ND-03](https://github.com/phongtrieungo/project-crystal-1/issues/251) | Develop the four protagonists and their personal arcs | ND-01 |
| [ND-04](https://github.com/phongtrieungo/project-crystal-1/issues/252) | Develop factions and antagonist motivations | ND-02, ND-03 |
| [ND-05](https://github.com/phongtrieungo/project-crystal-1/issues/253) | Map the chapter-by-chapter narrative | ND-04 |
| [ND-06](https://github.com/phongtrieungo/project-crystal-1/issues/254) | Plan twists, foreshadowing and payoffs | ND-05 |
| [ND-07](https://github.com/phongtrieungo/project-crystal-1/issues/255) | Design unexpected routes and optional discoveries | ND-05 |
| [ND-08](https://github.com/phongtrieungo/project-crystal-1/issues/256) | Define choices and persistent consequences | ND-06, ND-07 |
| [ND-09](https://github.com/phongtrieungo/project-crystal-1/issues/257) | Establish dialogue, humor and emotional pacing | ND-03, ND-06 |
| [ND-10](https://github.com/phongtrieungo/project-crystal-1/issues/258) | Refine The Fading Light and its ending | ND-08, ND-09 |
| [ND-11](https://github.com/phongtrieungo/project-crystal-1/issues/259) | Verify continuity and record the narrative disposition | ND-10 |

ND-11 records continuity gaps, owners and the maintainer’s disposition. Approval of this outline leaves the eleven reviews open. Coordinate the final chapter handoff with [#201](https://github.com/phongtrieungo/project-crystal-1/issues/201) and [#202](https://github.com/phongtrieungo/project-crystal-1/issues/202).
