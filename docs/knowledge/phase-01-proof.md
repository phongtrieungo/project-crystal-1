# Phase 01 headless proof evidence

[Work issue #34](https://github.com/phongtrieungo/project-crystal-1/issues/34) · [Phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23) · [Executable contract](../../specs/phase-01/README.md)

Compatibility baseline `a419f336b5786c54e288552643e3d6f261065637`. The independently authored Phase 01 core is the target under ADR-001. The public workflow uses only the original synthetic fixtures. The maintainer owns the phase exit disposition.

## Public machine-verifiable definition of done

On a clean macOS ARM64 checkout, run:

```sh
python3 tests/phase-01/verify_phase01.py > /tmp/crystal-phase01-public-evidence.json
```

| Required check | Observable result |
|---|---|
| Clean native build | The separate C client verifies ABI version, handle ownership, event drain and checkpoint validation. The Mach-O core and client are ARM64 and link only the expected core and system libraries. |
| Executable contract | ABI-01, TRACE-01, SAVE-01, SAVE-02, SAVE-03 and IMPORT-01 each pass against the real adapter. |
| Canonical replay | Fresh runs with 0 and 10 ms pacing match the canonical hashes and ordered events at ticks 0–4. The restored suffix matches at ticks 3 and 4, and newly emitted events match at tick 4. |
| Restore negative and correction | The disposable native build that resets restored RNG fails at SAVE-01 tick 3 `state_hash`. The original build passes the suffix check and recovers a corrupt primary from the previous-good copy. |
| Public package | The actual archive inventory and per-file hashes match the cleared allowlist. Archives with an unlisted member or a boolean schema version fail. |
| Pack-to-core | The packaged importer publishes the synthetic manifest. A fresh adapter process with sockets denied loads it after the original file is removed. It resolves the validated pack key to the registered C ABI fixture. A tampered manifest fails before core creation. The valid manifest produces the independent TRACE-01 hashes and events. |

When enabled, [GitHub Actions](../../.github/workflows/phase01.yml) runs the command on macOS ARM64 and uploads the JSON report. The workflow checks out the exact PR head, or the pushed revision on main. The report records compiler, environment, revision, commands, expected and actual exits, output and coverage limits. A nonzero aggregate exit fails the CI job. Link the local report or applicable CI run in the PR review comment.

## Private acceptance and limits

[#33’s publicly approved redacted outcome](https://github.com/phongtrieungo/project-crystal-1/issues/33#issuecomment-7461342156) documents private import, offline load and wrong-input rejection at the prior merged baseline. Use [the local private acceptance command](local-content-import.md#private-original-content-acceptance) again at the exit candidate revision. Keep its inputs, decoded files and detailed evidence outside both CI and the repository. Record a maintainer-approved sanitized result in the PR review comment.

The checks cover the synthetic native proof and its tested macOS filesystem. The integration denies sockets inside the process. It does not test a disconnected host. The v1 checkpoint has no prior supported format to migrate. These checks establish no NES behavior or frontend/platform adoption.
