# Campaign checker evidence

Proposed planning record for [#86](https://github.com/phongtrieungo/project-crystal-1/issues/86) under [#25](https://github.com/phongtrieungo/project-crystal-1/issues/25). The [Windward v1 contract](../../specs/phase-03/README.md) adds synthetic acceptance criteria after the [Phase 02 proof](phase-02-proof.md) at `972b2bc5b02986db7b6913172dd2e66839b9d3d4`. The [ADRs](../adr/README.md) on determinism, profiles, persistence and synthetic CI remain unchanged.

On macOS 27.2.1 ARM64 with Python 3.15.2, run from the root.

| Command | Expected and observed |
|---|---|
| `python3 specs/phase-03/check.py --self-test` | Exit 0. PH3-C01 through PH3-C05 compare 6, 13, 17, 22 and 43 rows respectively. Replacing each code, event list or snapshot with null separately fails at the changed step. |
| `python3 -B specs/phase-03/test_checker.py` | Exit 0. A temporary stub loses the seal only on the second run. The checker exits 1 at `PH3-C04 run 2: step 19 (restart)` with true expected and false received. Restoring the field gives exit 0 across both runs. |
| `python3 specs/phase-02/check.py --self-test` | Exit 0 across all eight previous checker cases. |

These checks exercise the comparator and transport using hand-authored data. They do not run the core, prove real persistence, establish regional coverage or verify private parity. See the linked work issue for candidate and review tracking.

## Tideway checker

[PH3-R01 #94](https://github.com/phongtrieungo/project-crystal-1/issues/94) extends the [public inventory](../../specs/phase-03/tideway.md) from baseline `83a4e09962d2f359047a7e5593071eb3d16afe14`. The original Tideway fixtures use the existing Windward combat expectations and independent regional state. No production dependency, ADR, profile or save format changes.

Local results on macOS 27.2.1 arm64, Python 3.15.2, from the repository root:

- `python3 specs/phase-03/regions.py` exits 0 with 15 regions, 27 exits and four successful route witnesses.
- `python3 specs/phase-03/check.py --self-test` exits 0 for 51 cases. A01–A04 have 134, 133, 148 and 147 steps. Enhanced saves one attack in each pair.
- `python3 -B specs/phase-03/test_checker.py` exits 0. Temporary mutations exit 1 at missing T26, unreachable G15, absent T07 and G15 outcomes, unmet T25, missing G15 completion and absent T22. Restoring the inventory exits 0. A canned adapter losing the skiff fails on PH3-T09 run 2 step 4 (restart). The existing lost seal fails on PH3-C04 run 2 step 19. Clean responses pass twice.

The issue links the tested commit and PR review. Gameplay, compatibility of real checkpoints, desktop controls and private observations remain with #95–#99 after contract review and merge.
