# Phase 03 campaign verification

[PH3-V02 #99](https://github.com/phongtrieungo/project-crystal-1/issues/99) links the tested revision, results and PR review. The maintainer records the decision on [Phase 03 #25](https://github.com/phongtrieungo/project-crystal-1/issues/25). The [campaign contract](../../specs/phase-03/README.md) and [regional inventory](../../specs/phase-03/tideway.md) define the expected behavior.

## Reproduce the candidate

Use a clean tracked checkout on Apple Silicon macOS with the [desktop prerequisites](tideway-desktop.md#build-and-play-offline), including the matching Godot 4.6.1 editor and export template. From the repository root run

```sh
python3 -B tests/phase-03/verify_phase03.py --godot "$GODOT" --template "$TEMPLATE" > /tmp/phase03.json
```

Require exit 0 and `passed: true`. The local report records the Git revision, platform, Python version, commands, exits, output and diagnostics. Its output directory under `build/` holds the fresh adapter, app, captures and journey data. Keep local logs and captures outside Git. Publish the candidate SHA, sanitized results and limits in the PR.

| Check | Evidence required |
|---|---|
| Inventory | Five Windward controls plus 15 regions, 27 passages and four connected Tideway journeys. Each case passes twice in fresh adapter processes. Compare IDs and step counts to the expanded specification. Removing PH3-G13 from a copy must exit 1 with `missing result PH3-G13`. The intact results must pass. |
| Core and storage | [Travel](tideway-travel.md) and [progression](tideway-progression.md) check rejection, recovery, independent V10/V11 hashes and uninterrupted versus restored play at 0 and 10 ms pacing. Step 120 distinguishes Classic's miss from Enhanced's redirected hit under [ADR-008](../adr/README.md#adr-008--separate-classic-and-enhanced-rules). |
| Offline desktop | [Packaged playtest](tideway-desktop.md#verification) covers both profiles with and without the shrine. Compare rendered controls and separate headless process restores in both settings. The test driver requests a draw for each capture so a skipped window repaint cannot stall the capture wait. Each `journeys` entry records operation, status, full state SHA-256 and ordered semantic events for every step. Expect 562 rows and 152 process replacements per setting. |
| Regressions | Run the [Phase 01 proof](phase-01-proof.md) and [Phase 02 proof](phase-02-proof.md) including Godot presentation on the same revision. Preserve V7 and profile rejection. |
| Comparison | Reconcile the [PH3-V01 register](tideway-comparison.md) on this revision. All 46 original-only IDs are inapplicable to exact NES parity. PV-M01 and PV-M02 remain limited prior observations. The maintainer owns unresolved reference combat, RNG, persistence and progression alignment. |

This verifies original fixtures on the local Apple Silicon prototype. Automated keyboard and controller input leaves physical devices for manual testing. Platform and release work still owns other exports, distribution signing and performance qualification. No gameplay, save schema, dependency or ADR changes follow from this check.
