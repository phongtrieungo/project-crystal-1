# EC-02 · Guard

[Issue #237](https://github.com/phongtrieungo/project-crystal-1/issues/237) · [Combat contract](defense-contract.md) · [Cases](guard-cases.json)

**Accepted design under `enhanced-defense@1` · 2026-12-28.** Enhanced only. Nothing here is implemented. Baseline `038e8a1f9fe5ea2d08468fb7d199bc5fb4e5320c`. Owner: the maintainer, phongtrieungo.

## The command

On a hero's turn the player picks Guard. It needs no target, charge or item and draws no RNG. The turn passes to the next hero. Classic rejects the command and changes nothing.

Guard starts at once and ends at the first of these.

- That hero's next turn starts, even if the hero then loses the turn.
- The hero falls. Revival does not bring Guard back.
- The battle ends or is retried.

Being hit, missing a prompt, healing and another hero's failed escape do not end it. Choosing Guard every turn is allowed.

**Why the next turn.** Every hero gets one full round of cover wherever enemies act in the turn order. That order is still open in [#200](https://github.com/phongtrieungo/project-crystal-1/issues/200). If Guard ended with the round, a hero who acts after the enemy would guard against nothing.

## The arithmetic

For each hit, subtract armor, then lose half of what remains, rounded up. In integers this is `(damage + 1) / 2`.

| Damage after armor | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Guarded loss | 0 | 1 | 1 | 2 | 2 | 3 | 3 | 4 | 10 |

- **Minimum.** Guard alone never turns a hit into zero. Only armor or a successful press can. #200 decides whether armor may.
- **Repeated hits.** Each hit rounds alone. Three 3-point hits cost 6 and not 5.
- **One reduction.** Guard applies once per hit. A successful press replaces it and never adds to it.
- **Damage it covers.** `strike`, `heavy`, `area`, `bolt` and `hex` from the [action matrix](defense-contract.md#action-matrix).
- **Damage it ignores.** `lingering` and `followup`.
- **Status.** Guard halves the damage of a hit but does not block a status the hit carries. Chapter 01 has no status effects yet. EC-03 decides whether a perfect press blocks one.

## What this asks of enemy design

Damage in this chapter is small, so rounding matters. These are requests to the owners, not rules.

| Finding | Owner |
|---|---|
| Guard does nothing against 1-point hits. Do not build a guarded lesson from them. | EC-07, #200 |
| Even damage shows a clean half. Use 4 or 6 where the game teaches Guard. | EC-07, EC-11 |
| Guard spends one hero's turn. If the player cannot tell who will be hit, three guards in four are wasted. Show the target or a whole-party warning before the party acts. | EC-07 |
| Guarding forever heals nobody and defeats nobody. It is safe from softlocks but should not beat attacking. | EC-11 |

## Names on screen

The command is **Guard**. The shop item keeps its full name, **Reed guard**, and its effect always reads **Armor**. [#204](https://github.com/phongtrieungo/project-crystal-1/issues/204) owns the final menu text.

## Walkthroughs

**Pass · G01.** Ira has 12 HP and guards. Neri, Toma and Vale attack. The enemy strikes Ira for 7. The player presses too late, and Guard still holds. Ira loses 4 and has 8. Ira's next turn starts, Guard ends and Ira attacks. The same strike now costs 7 and leaves 1.

| Moment | Classic, Ira attacks both turns | Enhanced, Ira guards first |
|---|---:|---:|
| After the first strike | 5 HP | 8 HP |
| After the second strike | Fallen | 1 HP |
| Ira's attacks before the second strike | 2 | 1 |

Guard bought survival for the price of one attack.

**Fail · G02 with Guard ending at the end of the round.** The enemy acts between Neri and Toma. Toma then guards. If Guard ends with the round, the enemy's next 6-point strike costs 6, and Toma falls from 4 HP. The rule above costs 3 and leaves 1. Reject the round-based version as G-R3.

[The cases](guard-cases.json) hold twelve single hits, five turn traces and seven results a future checker must reject. Expected values were worked out by hand. `check.py` does not read this file.

## Maintainer decision

The maintainer accepted these on 2026-12-28.

- Half damage, rounded up, on each hit.
- Cover until the hero's next turn starts.
- Status effects get through Guard.

## Limits

This is a design record. The enemy damage above is illustrative and no fight has been played. EC-10 owns how an active Guard appears in state and replay. EC-11 owns balance.
