# FF1-recomp Apple Silicon build audit

**Work issue:** [#1](https://github.com/phongtrieungo/project-crystal-1/issues/1). **Phase:** 0. **Disposition:** Partial evidence for review. The stock build probe failed and reference-dependent checks are blocked. The maintainers can use this evidence in [ADR-001](../../docs/adr/README.md) once the remaining [audit criteria](plan.md) are reviewed.

- Fork: [elripalda/ff1-recomp](https://github.com/elripalda/ff1-recomp), checked out clean at [`0363a853f594625bbb5832f355f6f422e72f05f5`](https://github.com/elripalda/ff1-recomp/tree/0363a853f594625bbb5832f355f6f422e72f05f5).
- Parent: [dr-pepper-408/ff1-recomp](https://github.com/dr-pepper-408/ff1-recomp), whose HEAD resolved to the same SHA during this audit.
- Environment: `arm64` macOS 27.2.1 (26B131), SDK 27.2, Apple Clang 21.0.0 (clang-2100.4.1.1), CMake 3.31.10 with Unix Makefiles. The dependency probe used the candidate's stock configuration. The bundled SDL DLL is Windows x86-64 PE32+.

| Probe | Expected | Actual |
|---|---|---|
| Stock build | Configure and link all targets for ARM64 | **Fail.** Configure passed. The aggregate build exited 2. Apple Clang rejected `-static-libgcc` on the SDL frontend and the shared core. The SDL target also references the Windows import library and DLL in its build definition. |
| SDL-free tools | Produce native executables | **Pass.** `file` reported Mach-O arm64 for `ff1-tests`, `ff1-screenshots` and `ff1-dump-rom`. `otool -L` reported only `libSystem.B.dylib` for each. The linker warned that it reduced `__DATA,__common` alignment. |
| Narrow core build probe | Link the core after removing its explicit GCC linker option in a disposable checkout | **Pass.** `ff1core.dylib` was Mach-O arm64. Its install name was `@rpath/ff1core.dylib`, its only external library was `libSystem.B.dylib`, and `codesign --verify` passed. This verifies linking. Headless execution and semantic access belong to [#2](https://github.com/phongtrieungo/project-crystal-1/issues/2). |
| ROM-independent test path | Check SHA-1 and reject missing, wrong-size and wrong-content inputs | **Pass.** CTest reported 1/1, and the executable reported 5 checks and 0 failures. Exactly one reference test branch explicitly skipped. Gameplay test groups were bypassed. |
| Synthetic invalid file | Reject a correctly sized image with invalid contents | **Pass.** `ff1-dump-rom` rejected 262,144 zero bytes with the unsupported-version diagnostic and exit 1. |
| Supported image and full suite | Validate both accepted input forms and exercise gameplay/scene checks | **Blocked.** No supported image was present in the project or private audit paths checked. The screenshot executable exited 1 at its input prerequisite. No progression checkpoints were executed. |

The upstream test source identifies party creation, overworld movement, battle formations and commands, throne room interaction, and transitions among town, menu, battle and overworld scenes as scripted coverage. The gameplay suite also lists saves, RNG, battle rules, equipment, magic and level-up checks. Treat these as inventory until the suite runs with a privately supplied, supported reference. [Logic tests](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/tests/test_main.c) · [Scene tests](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/tests/screenshots.c)

## Reproduce the build and synthetic checks

From a private, clean checkout of the pinned SHA, with CMake 3.31.10 on PATH:

```sh
cmake -S . -B build-audit -DCMAKE_OSX_ARCHITECTURES=arm64
cmake --build build-audit --parallel 6 -- -k
file build-audit/ff1-{tests,screenshots,dump-rom}
otool -L build-audit/ff1-{tests,screenshots,dump-rom}
FF1_ROM="$PWD/build-audit/missing-reference.nes" ctest --test-dir build-audit -V
dd if=/dev/zero of=build-audit/synthetic-invalid.nes bs=262144 count=1
build-audit/ff1-dump-rom build-audit/synthetic-invalid.nes build-audit/invalid-out.txt
FF1_ROM="$PWD/build-audit/missing-reference.nes" build-audit/ff1-screenshots build-audit/screens
```

For the core-only comparison, remove only `target_link_options(ff1core PRIVATE -static-libgcc)` in a disposable checkout, configure with the same architecture in `build-core-probe`, and build target `ff1core`. Inspect the resulting library with `file`, `otool -L` and `codesign --verify`. No source patch or build artifact is included in this delivery.

The Phase 0 maintainer owns access to the supported private reference. After one is available, the audit assignee can run CTest and the scene executable with an absolute `FF1_ROM` path and record actual counts and progression checkpoints. Preserve the stock build failure as evidence and track any proposed macOS build changes separately. Keep the work issue open until its remaining criteria are resolved.
