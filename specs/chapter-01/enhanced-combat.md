# Enhanced Combat · Reactive defense and tactical abilities

[Tracker #235](https://github.com/phongtrieungo/project-crystal-1/issues/235) · [Milestone](https://github.com/phongtrieungo/project-crystal-1/milestone/22) · [All eleven stories](https://github.com/users/phongtrieungo/projects/9/views/20) · [Chapter contract](README.md) · [Battle staging](design-decisions.md#dd-03--from-field-to-battle-and-back)

The maintainer approved the design direction. This plan leaves the playable build, existing combat fixtures and save formats unchanged. EC-01 through EC-11 are design assignments. The percentages, timing boundaries, costs, class specialties and progression below are candidates for review.

## Player choice

Classic keeps its existing commands and outcomes. Enhanced adds defensive turn choices and optional reactions during enemy attacks. A player must be able to complete the chapter without a timed press, a specific class or a particular spell. Turning off reaction prompts must leave meaningful defensive turns. Missed reactions never cancel protection already selected.

The accepted [EC-01 contract](defense-contract.md) sets the hit types, order and limits for these defenses.

| Defense | Player decision | Candidate outcome and failure case |
|---|---|---|
| Guard | Spend a turn defending | Halve eligible incoming damage while active. A 20-point hit costs 10 HP even if a reaction is missed. Set rounding, expiry and status rules before implementation. |
| Deflect | React to a marked physical strike | Negate eligible damage on success. An early, late or absent input falls back to ordinary resolution. |
| Perfect Guard | Time an input while guarding | Negate eligible damage and grant one small bonus. Never combine it with Deflect on the same hit. |
| Reflect | Spend a spell charge to protect a target | Return eligible hostile magic to its caster once. A second reflector cannot send it back. Specify immunity, missing casters and area spells. |
| Cover | Choose an ally to protect | One eligible protector takes the hit before mitigation. An unavailable protector leaves the original target in place. |
| Counterattack | Qualify through a passive ability or a successful defense | Permit at most one retaliation per initiating action. A counter cannot trigger another counter. |

For review, trace each action from the original target through interception, eligibility, reaction, mitigation and any retaliation. Resolve each hit once. Test simultaneous protectors, repeated inputs, reflected damage, multi-hit attacks and defeated actors. Decide the precise order and exceptions in EC-01 through EC-05. No reaction grants a second turn reward or duplicates XP, loot or quest flags.

## Teaching route

| Place | Lesson | Untimed alternative |
|---|---|---|
| Lantern Ford | Explain Guard with a safe example before departure. | Select Guard from the command menu. |
| Reedwood | The prowler signals a physical strike. Introduce Deflect and Counterattack. | Guard, heal or attack normally. Keep the authored first encounter and its one-time reward. |
| Echo Cave | Preview a spell that can be reflected. Show a distinct cue for ineligible magic. | Use ordinary mitigation and recovery. Preserve spell charges for later if desired. |
| Resonant Warden | Combine physical and magic warnings with an unmistakable warning for attacks that cannot be deflected. | Allow a full turn-based victory. Keep the mirror gate, lens, shortcut and retry rules. |

Use the [existing role keys](../../docs/knowledge/role-designs.md). EC-06 should compare these suggested specialties with party composition and promoted forms before approving unlocks. Warden can cover allies and counter with a shield, Ranger can evade and parry, Skiffhand can retaliate after a physical hit, Lanternist can deflect magic, Medic can cast Reflect and barriers, and Spark can absorb or counter elemental attacks. The class registry stays unchanged.

## Input and presentation

Show the attacker, intended target, eligible response and impact cue. Distinguish an unavailable response from a missed input. Pair shapes or text with animation and optional sound. Test muted audio, reduced motion and high-contrast display. Keep outcomes legible when camera movement and particles are off.

Plan equivalent keyboard, controller and touch intents. Offer untimed play, wider windows and optional automatic defense. Define input buffering, pause, focus loss, held controls and the precedence of automatic and manual responses. A single opportunity accepts at most one response. Do not shorten a player's effective window when battle playback accelerates.

## Determinism and recovery

Under [ADR-006, ADR-008, ADR-012 and ADR-016](../../docs/adr/README.md), the C core owns action identity, eligibility, resource payment, damage, RNG and rewards. Godot displays ordered events and submits intents. Record the profile, rules version, opportunity, actor, chosen assistance policy and normalized response or timeout. Rendering frames and animation callbacks cannot determine success.

Compare identical normalized inputs at 30 and 60 FPS and at 1×, 2× and 4× playback. Require matching resolved events, state, RNG and rewards within each profile. Compare Classic against its own unchanged baseline. Check early, boundary, late, missing, stale and duplicate responses. Retry restores the entire pre-encounter state without a pending input or payout. Keep profile-specific field saves isolated. No mid-battle save support or migration is implied.

## Design reviews

| Story | Deliverable | Direct prerequisites |
|---|---|---|
| [EC-01](https://github.com/phongtrieungo/project-crystal-1/issues/236) | Versioned rule matrix, balance questions and maintainer disposition | No story blocker |
| [EC-02](https://github.com/phongtrieungo/project-crystal-1/issues/237) | Guard arithmetic, lifetime and stacking examples | EC-01 |
| [EC-03](https://github.com/phongtrieungo/project-crystal-1/issues/238) | Deflect and Perfect Guard input boundaries | EC-02 |
| [EC-04](https://github.com/phongtrieungo/project-crystal-1/issues/239) | Reflect eligibility, spell costs and loop prevention | EC-01 |
| [EC-05](https://github.com/phongtrieungo/project-crystal-1/issues/240) | Cover priority and bounded Counterattack | EC-03, EC-04 |
| [EC-06](https://github.com/phongtrieungo/project-crystal-1/issues/241) | Six class roles, tradeoffs and fallbacks | EC-05 |
| [EC-07](https://github.com/phongtrieungo/project-crystal-1/issues/242) | Enemy warnings and reaction timing | EC-03, EC-04 |
| [EC-08](https://github.com/phongtrieungo/project-crystal-1/issues/243) | Animation, effects and sound storyboards | EC-05, EC-07 |
| [EC-09](https://github.com/phongtrieungo/project-crystal-1/issues/244) | Difficulty, accessibility and touch controls | EC-07 |
| [EC-10](https://github.com/phongtrieungo/project-crystal-1/issues/245) | Core boundary, replay, retry and save cases | EC-05, EC-09 |
| [EC-11](https://github.com/phongtrieungo/project-crystal-1/issues/246) | Balance scenarios, unresolved risks and maintainer verdict | EC-06, EC-08, EC-10 |

For each story, require one passing and one failing walkthrough with expected results independent of the game. EC-11 compares Classic, untimed Enhanced, assisted and timed play at a single specification revision. Record expected HP, charges, turns, XP, payouts and recovery. Record open questions and owners before requesting the maintainer's disposition.

EC-11 is a planning prerequisite for [Reedwood combat #200](https://github.com/phongtrieungo/project-crystal-1/issues/200). The [existing inventory](cases.json) retains its three technical prerequisites. The chapter checker only verifies earlier planning fixtures. Before implementing any new rules, separately assign and review executable scenarios, profile compatibility and any required API or save version changes.
