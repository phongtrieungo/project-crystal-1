# Tideway comparison disposition

[PH3-V01 #98](https://github.com/phongtrieungo/project-crystal-1/issues/98) · [Phase 03 #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [Behavior record](../../specs/behavior-template.md) · [Testing strategy](../testing.md)

The maintainer classified original-only scenarios as inapplicable to exact NES parity and asked to track shared mechanics separately. The [R01 inventory](../../specs/phase-03/tideway.md) defines a new pack with its own locations, goals, party, commands and ending. The IDs below have no one-to-one reference checkpoint. This decision covers only the listed IDs.

| Original-only group | IDs | Count | Reason |
|---|---|---:|---|
| Regions | PV-TW1-G01–G15 | 15 | Authored entry tiles, party interactions and rewards |
| Passages | PV-TW1-T01–T27 | 27 | Authored map connections, skiff ownership and access flags |
| Journeys | PV-TW1-A01–A04 | 4 | Direct and shrine routes through the Tideway ending |

All 46 have an explicit disposition. Zero exact matches are claimed. The five Windward cases remain synthetic controls outside this denominator. Keep all 51 public tests. An unmapped future ID needs review and cannot inherit an exemption.

## Shared mechanics

| ID | Scope | Evidence and limit |
|---|---|---|
| PV-M01 | Leave and return | 12 private directional trials and 26 Classic reciprocal traversals. The comparison covers displacement and return to the origin only. No corresponding map layouts, encounter rates or tick schedules established. |
| PV-M02 | Repeat and resume | Two fresh private runs and one restored suffix, with a changed-input control and a corrected replay. Emulator snapshots cover machine state. [V10 field saves](tideway-travel.md) have independent restore tests. No cartridge save or RNG equivalence claimed. |
| PV-M03 | Fallen physical target | [ADR-008](../adr/README.md#adr-008--separate-classic-and-enhanced-rules), [paired campaign test](../../tests/phase-03/verify_progression.py) and [Windward comparison](windward-profiles.md). Reference battle alignment remains unresolved. |
| PV-M04 | Class, equipment, charges, vehicles and quest gates | [Regional progression](tideway-progression.md) and [travel](tideway-travel.md) establish internal expectations. Reference observations with equivalent preconditions remain unresolved. |

Compare Classic first. At step 120 in A01/A02 and A03/A04, Ira chooses fallen index zero. Classic@1 emits a miss without a draw. Enhanced@1 redirects once to the living guard, hits and wins. Classic takes one additional attack. Both finish at two draws with the same seal and resources. This is the documented intentional profile difference. It does not establish the reference game's outcome.

The maintainer owns the restricted handoff with the pinned revision, commands, starting state, input schedule, confidence and first divergence. Preserve the [private evidence boundary](../../specs/phase-03/README.md#evidence-beyond-the-projection). Keep unmatched mechanics open until a corresponding reference observation exists.

## Phase exit check

From the root, run `python3 -B tests/phase-03/verify_comparison.py`. It checks the [explicit list](../../specs/phase-03/comparison.json) against the compiled regional scenarios. Omitting T26, duplicating G01 and adding A05 must each identify the offending ID. The restored list must pass. This public check validates accounting only. [#99](https://github.com/phongtrieungo/project-crystal-1/issues/99) must report inapplicable IDs separately from passes, retain the shared-mechanic limits and rerun the public suites on its own candidate. The maintainer decides phase acceptance.
