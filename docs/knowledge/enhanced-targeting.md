# Lantern Ford versioned Enhanced targeting

[P09 · #64](https://github.com/phongtrieungo/project-crystal-1/issues/64) delivers the versioned `Enhanced@1` physical targeting rule for fallen targets alongside the unchanged `Classic@1` baseline under [PH2-P09](../../specs/phase-02/README.md) and ADR-006, ADR-008 and ADR-012.

## Core and checkpoint behavior

`crystal_create` accepts `CRYSTAL_ENHANCED_V1` (`2`) in addition to `CRYSTAL_CLASSIC_V1` (`1`) for `CRYSTAL_LANTERN_FORD_V1`, while `CRYSTAL_CORRIDOR_V1` remains restricted to `CRYSTAL_CLASSIC_V1`. `crystal_enter_fixture_entry` initializes the `fallen_target` entry (`CRYSTAL_ENTRY_FALLEN_TARGET_V1`) on a fresh Lantern Ford core with the standard party (Ira without equipment, Neri, Toma, Vale) directly in a seeded two-target battle (`reed_moth` at 0 HP and `silt_moth` at 7 HP).

When a physical attack targets a fallen enemy (`hp == 0`):

- **`Classic@1`:** Emits `CRYSTAL_MISS` (`subject = reed_moth`, `value = CRYSTAL_MISS_FALLEN_V1`), does not draw RNG, and advances the active turn once (Ira to Neri).
- **`Enhanced@1`:** Scans active battle targets in fixture order for the first living target, emits `CRYSTAL_RETARGETED` (`subject = reed_moth`, `value = silt_moth`), draws RNG once, resolves the physical attack once (`CRYSTAL_HIT` for 4 damage, leaving `silt_moth` at 3 HP), and advances the active turn once. If no target is living, it emits `CRYSTAL_MISS` with no redirect or RNG draw and advances the turn once.

`crystal_get_battle_targets` exposes the multi-target battle snapshot (`CrystalBattleTargetsSnapshot`, 32 bytes) without changing `CrystalBattleSnapshot` (20 bytes). The V7 canonical payload (`CRYSTAL_TARGETING_STATE_SIZE`, 300 bytes) extends the 288-byte [P07 V6 layout](field-checkpoint.md#core-and-checkpoint-behavior) with schema word 7 and three little-endian 32-bit words (`battle_target_count`, second target ID and second target HP). V2–V6 saves remain readable and writable whenever the current state fits those schemas, and `crystal_restore_checkpoint` rejects cross-profile restores (`Classic@1` vs `Enhanced@1`) with `CRYSTAL_INCOMPATIBLE_PROFILE` while leaving live state intact.

## Verification

Run `make phase02-targeting-check` for `PH2-P03` through `PH2-P07` and `PH2-P09` against the native adapter. Run `python3 tests/phase-02/verify_targeting.py` from a clean revision for JSON evidence. The verifier confirms:

1. `PH2-P03`–`PH2-P07` and `PH2-P09` pass through the native adapter with offline socket denial.
2. `Classic@1` and `Enhanced@1` fresh-process restores preserve profile identity, targets, turn and RNG, reject cross-profile checkpoints without mutating live state, and match canonical SHA-256 state hashes at 0 and 10 ms pacing.
3. Fault injection confirms `specs/phase-02/check.py --case PH2-P09` exits `1` both when `Classic@1` redirects (`step 6 (attack)`) and when `Enhanced@1` misses the fallen target (`step 17 (attack)`).

Coverage is scoped to the synthetic Lantern Ford v1 `fallen_target` comparison and local POSIX saves. Private upstream Classic parity requires a separate reviewed ROM observation.
