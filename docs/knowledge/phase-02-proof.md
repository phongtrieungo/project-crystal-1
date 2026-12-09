# Phase 02 integrated offline proof evidence

[Work issue #65](https://github.com/phongtrieungo/project-crystal-1/issues/65) · [Phase card #24](https://github.com/phongtrieungo/project-crystal-1/issues/24) · [Executable contract](../../specs/phase-02/README.md)

Delivers the machine-verifiable integrated verification for the Phase 02 Lantern Ford opening slice (`PH2-P03`–`PH2-P10`) on Apple Silicon macOS under ADR-002, ADR-008, ADR-010, ADR-011, ADR-012, ADR-014, ADR-017 and ADR-018. The maintainer owns the Phase 02 exit disposition.

## Public machine-verifiable definition of done

Run the CI-safe native suite on a clean checkout:

```sh
python3 tests/phase-02/verify_phase02.py > /tmp/crystal-phase02-native-evidence.json
```

Run the complete desktop + performance suite on an Apple Silicon host with pinned Godot `4.6.1.stable.official.14d19694e`:

```sh
python3 tests/phase-02/verify_phase02.py --godot /path/to/Godot > /tmp/crystal-phase02-desktop-evidence.json
```

| Required check | Observable result |
|---|---|
| Phase 01 regression baseline | `make phase01-check` passes `abi-client`, `ABI-01`, `TRACE-01`, `SAVE-01`–`SAVE-03`, `IMPORT-01`, canonical replay and checkpoint recovery. |
| Native Phase 02 contract | `make phase02-integrated-check` passes `party-client` and `PH2-P03`, `PH2-P04`, `PH2-P05`, `PH2-P06`, `PH2-P07`, `PH2-P09` and `PH2-P10` against the delivered native adapter. |
| Offline replay, restore and pacing | `PH2-P10` rejects `unknown-source` (`unknown_revision`), rejects unloaded pack (`missing_pack`), imports `lantern-ford-source@1` -> `lantern-ford@1`, denies socket access, completes party/town/encounter/quest/field save, rejects a truncated copy, restores in a fresh offline process, and completes the crossing with identical V7 SHA-256 state hashes and ordered events at 0 and 10 ms host pacing. |
| Cleared inventory and provenance | Required cleared repository files exist and `git ls-files` contains zero tracked ROMs or binary archives (`.nes`, `.sfc`, `.smc`, `.rom`, `.sav`, `.zip`). |
| `PH2-P10` negative and corrected controls | Admitting `unknown-source` fails at `PH2-P10: run 1: step 2 (import):`. Omitting `CRYSTAL_CROSSED` fails at `PH2-P10: run 1: step 71 (move):`. The intact build passes `PH2-P10`. |
| Desktop HD-2D presentation (`PH2-P08`) | `verify_presentation.py` passes all 9 checks on Godot `4.6.1.stable.official.14d19694e` (`OpenGL API 4.1 Metal - 91.7 - Compatibility`), including the reduced-motion battle fault check (`step 29 (attack)`), two-process `PH2-P08` parity across `standard/full` and `low/reduced`, keyboard controls, scalable HUD text (`1.0x`/`1.25x`/`1.5x`), and 5 rendered 1280×720 daylight/night readability captures. |
| Desktop performance telemetry | Measured on macOS 27.2.1 ARM64 (Apple M3 Pro) at 1280×720 Compatibility: full 8-step showcase completed in ~1.23 s wall-clock (0.93 s engine uptime, meeting the `< 5 s` initial load target), with peak RSS ~241 MiB (Godot static memory peak ~32.9 MiB, meeting the `< 1 GB` memory target). |
| Browser feasibility regression | Recorded from [frontend feasibility](frontend-feasibility.md) (`cbc5ce723642074598ac2c25d2bf5d24ff1a7b4e`): Chrome JavaScript/Wasm bridge matches the 6-row semantic probe under ADR-011 while remaining experimental. |

[GitHub Actions](../../.github/workflows/phase02.yml) runs `verify_party.py`, `verify_town.py`, `verify_encounter.py`, `verify_quest.py`, `verify_field.py`, `verify_targeting.py` and `verify_phase02.py` on macOS ARM64 and uploads every JSON evidence report.

## Coverage limits and separate gaps

- **Sustained frame rate:** The scripted desktop showcase exits in under 1 second, so sustained 60 FPS at 1080p and 120 FPS checks remain separate from the automated showcase telemetry.
- **Browser gaps:** Web GDExtension, gameplay checkpoint persistence across browser reload, non-Chrome browsers and mobile WebGL remain unverified and separate under ADR-011.
- **Platform and release scope:** Windows, Linux, Android, iOS, final art, notarized desktop release packaging and private upstream Classic ROM parity remain outside Phase 02.
