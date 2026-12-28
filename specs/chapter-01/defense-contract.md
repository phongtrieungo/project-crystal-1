# EC-01 · Defensive combat contract

[Issue #236](https://github.com/phongtrieungo/project-crystal-1/issues/236) · [Combat plan](enhanced-combat.md) · [Machine-readable matrix and examples](defense-contract.json) · [Chapter contract](README.md)

**Accepted design `enhanced-defense@1` · 2026-12-28.** It covers the Enhanced profile in `fading-light@1`. Nothing here is implemented. Baseline `e016c8965769613a091cb5cb393adf2629b76992`. Owner: the maintainer, phongtrieungo.

## Fixed rules and tunable values

Changing a fixed rule needs a new contract version. A tunable value can change through its owning story.

| Fixed | Source |
|---|---|
| Classic gains no defensive command, prompt or reaction. | Approved plan, ADR-008 |
| Every authored fight can be won with all prompts off, no spell charge, no consumable and no particular class. | Approved plan |
| A missed response never removes protection already selected. | Approved plan |
| A reflected spell or a counter is final. Nothing answers it. | Approved plan |
| The C core resolves everything. Godot sends intents and shows events. | ADR-016 |
| At most one reduction, one redirect and one response apply to a hit. | Accepted here |
| Defenses and responses never draw RNG. | Accepted here |

| Tunable | Starting value | Owner |
|---|---|---|
| Guard | Half damage, rounded up. See the [Guard design](guard.md). | EC-02 |
| Perfect Guard bonus | +1 damage on that hero's next physical attack. It does not stack and ends with the battle. | EC-03 |
| Reflect cost | One spell charge and the turn | EC-04 |
| Counter damage | Half the hero's base power, rounded up | EC-05 |
| Response windows | Not set | EC-03, EC-07, EC-09 |

## Action matrix

Each hostile action declares one hit type. **Yes** means the defense can apply.

| Hit type | Guard | Perfect Guard | Deflect | Reflect | Cover |
|---|---|---|---|---|---|
| `strike` · marked physical hit on one target | Yes | Yes | Yes | No | Yes |
| `heavy` · physical hit that warns it cannot be deflected | Yes | Yes | No | No | Yes |
| `area` · any hit on the whole party, such as the Warden's wave | Yes | No | No | No | No |
| `bolt` · reflectable magic on one target | Yes | No | No | Yes | No |
| `hex` · other magic on one target | Yes | No | No | No | No |
| `lingering` · damage from a status | No | No | No | No | No |
| `followup` · a reflected spell or a counter | No | No | No | No | No |

Healing and friendly magic are not hostile actions, so no defense touches them.

| Defense | Cost | Lasts | If it cannot apply |
|---|---|---|---|
| Guard | The turn | Until the hero's next turn starts | Full damage |
| Perfect Guard | Nothing beyond Guard | One hit | Guard still halves the hit |
| Deflect | Nothing. The hero must not be guarding. | One hit | Full damage |
| Reflect | The turn and one charge | One reflected spell, or until the user's next turn starts | Full damage, reduced by the target's own Guard |
| Cover | The turn | Until the protector's next turn starts | The original target is hit |
| Counterattack | Nothing | One per hostile action | No counter |

One prompt has one meaning. It is Perfect Guard for a guarding hero and Deflect for anyone else, so the two cannot stack. A counter follows a successful Deflect or Perfect Guard. It also follows a covered hit the protector survives, which gives untimed play a way to counter.

## Resolution order

1. **Declare.** Fix the actor, action, targets, hit types and damage. Pay the cost and make the action's normal draw.
2. **Redirect.** Cover moves a hit to one conscious protector, the first in party order. Reflect turns a `bolt` into a `followup` on its caster for the same damage. No hit type allows both.
3. **Open.** Offer a prompt only if the final target can answer this hit.
4. **Respond.** Accept the first response or a timeout. Ignore later ones.
5. **Reduce.** Subtract armor first. Then a success makes the hit zero. Otherwise Guard halves it. Use one result only.
6. **Apply.** Stop at zero HP. Drop remaining hits on a defeated target. A reflected spell whose caster is gone ends without damage.
7. **Counter.** After the last hit, one conscious qualifying hero may counter a living attacker.
8. **Settle.** Check defeat and victory once. Pay once.

**Bounded.** An action has at most three hits per target. Redirecting or reflecting replaces a hit. A counter adds one. The whole action therefore never exceeds its declared hits plus one.

**Stacking.** Repeating a defense restarts it. When a covered hero is also guarding, the protector takes the hit and the hero's Guard is unused. The protector cannot be guarding, because Cover was their turn.

**Invalid commands** such as Reflect without a charge, or Cover on a fallen ally, change no state, turn or draw. This matches the [seeded encounter rule](../../docs/knowledge/seeded-encounters.md).

## Paired examples

The [JSON](defense-contract.json) holds all thirteen. The Classic column is the same hit on a hero who has no defense to choose. Damage of 20 only shows the arithmetic, because Chapter 01 heroes have 8 to 12 HP.

| Example | Classic loses | Enhanced loses |
|---|---:|---:|
| X02 · Guard against 20 | 20 | 10 |
| X03 · Guard against 7, response late | 7 | 4 |
| X04 · Guard and armor 1 against 6 | 5 | 3 |
| X05 · Deflect a 6-point strike, Toma counters | 6 | 0, attacker loses 2 |
| X06 · Press during a heavy 6 without Guard | 6 | 6, no prompt was offered |
| X08 · Three 2-point hits, the second response early | 6 | 2, attacker loses 2 once |
| X09 · Guard against a 6-point wave, perfect press | 6 | 3, no prompt was offered |
| X10 · Reflect a 5-point bolt at a caster who also has Reflect | 5 | 0, caster loses 5 |
| X12 · Ira covers a 6-point strike without a press | 6 | 0, Ira loses 6 and the attacker 2 |

Every row makes the same draw in both profiles.

## Walkthroughs

**Pass · the Warden's wave with prompts off.** Ira, Neri, Toma and Vale start at 12, 8, 10 and 9 HP. The Warden rings its warning. All four choose Guard. A 6-point `area` hit costs each 3 and leaves 9, 5, 7 and 6. Nobody pressed anything, spent a charge or used a tonic.

**Fail · a wave that expects perfect play.** Raise it to 20. Guard still costs 10, so Neri, Toma and Vale fall and Ira has 2 HP. A tuning note says a perfect press would avoid it. Reject it as R06. `area` offers no prompt, and the untimed party is finished. Correct the damage, not the prompt.

R01 to R07 in the JSON list the other results a checker must reject.

## For the future checker

The JSON is input for a later executable scenario. A checker should resolve each example from the matrix and limits, compare the listed losses and reject R01 to R07. Expected values were worked out from these rules by hand. No checker for them is in the repository, and `check.py` does not read this file. [EC-10](https://github.com/phongtrieungo/project-crystal-1/issues/245) must also decide how the rule version is stored. Existing `Enhanced@1` saves and replays must not silently change meaning.

## Maintainer decisions

The maintainer accepted both on 2026-12-28.

1. **Guard is Enhanced only.** Classic keeps its existing commands. The [chapter contract](README.md#first-playable-balance-targets) now says so. Tune the Classic wave so ordinary commands can win. Two unanswered 6-point waves would defeat the whole starting party there.
2. **The fixed rules, matrix and order above stand.** No timed press can cancel an `area` hit, so the Warden's wave stays a decision about turns.

The tunable values are starting points. Their owners still review them.

## Open questions

| Question | Owner |
|---|---|
| Vale has no spell charges and Neri has one. The plan suggests that Medic casts Reflect. | EC-06 |
| Deflect is free. If it beats Guard too often, timed players leave untimed ones behind. | EC-03, EC-11 |
| The reed guard shows armor 1. This contract sets only its place in the order. Its amount and minimum damage are open. | [#200](https://github.com/phongtrieungo/project-crystal-1/issues/200) |
| The Guard command and the reed guard share a name in menus. | EC-02, [#204](https://github.com/phongtrieungo/project-crystal-1/issues/204) |
| Which enemies can hold Reflect. | EC-04 |

## Limits

This is a design record. No fight has been played with these numbers, and EC-11 owns the balance verdict.
