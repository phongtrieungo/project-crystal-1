# Browser and Godot feasibility audit

**Phase 0 · [Issue #3](https://github.com/phongtrieungo/project-crystal-1/issues/3).** Candidate [`0363a853f594625bbb5832f355f6f422e72f05f5`](https://github.com/elripalda/ff1-recomp/tree/0363a853f594625bbb5832f355f6f422e72f05f5), the same revision as the [Apple Silicon](apple-silicon-build.md) and [headless replay](headless-replay.md) audits. The probe uses two generated tables and a zero-filled invalid image. It requires no ROM, extracted data, or upstream runtime files.

## Standalone WebAssembly

**Pass for the synthetic trace.** Emscripten 4.0.21 linked the pinned SDL-free CMake core source set with its original GCC linker flag bypassed by the probe build. The module retains exports for the core lifecycle and the diagnostic. Chrome 158.0.8127.38 ran the diagnostic on Apple Silicon using a loopback HTTP origin. The 24 per-step RNG rows and the invalid-image result matched native Apple Clang 21.0.0 output. The trace includes a formation counter wrap and a synthetic invalid image rejected by the loader. The native text file SHA-256 including its terminating newline was `b05727c12dfb4f23e662b210250e7bc6117e3404dbb3b32c14f948d619ba6de5`. The browser assertion compares the complete text including every row and ignores the native trailing newline.

| Standalone artifact | Bytes |
|---|---:|
| Wasm module | 155,819 |
| Module JavaScript | 61,320 |

The synthetic run calls the candidate's RNG and input validation routines. It verifies compilation and browser linkage of the core source set and equality of the sampled routines. Gameplay lifecycle using a supported reference and browser parity of a full session remain unverified.

## Godot Web

**Pass for the JavaScript bridge and synthetic checkpoint.** Godot `4.6.1.stable.official.14d19694e` exported the GDScript probe using the matching official `web_nothreads_release.zip` template. The export ran in Compatibility mode with extension support and threads disabled. The page loaded the same Emscripten module, and GDScript called it through `JavaScriptBridge`. The loopback server supplied Wasm MIME types and did not require cross-origin isolation headers.

The browser sent A and B through Godot input. The resulting two-step digest was `9604`, matching the native trace. S wrote the synthetic command checkpoint through `FileAccess` to `user://`. After a page reload on the same origin and profile, Godot loaded and replayed the checkpoint to `ticks=2 digest=9604`. The final browser run reported zero runtime exceptions or console errors. The final export log contained no Godot errors. [Godot Web export guide](https://docs.godotengine.org/en/4.6/tutorials/export/exporting_for_web.html) · [JavaScriptBridge](https://docs.godotengine.org/en/4.6/tutorials/platform/web/javascript_bridge.html)

| Godot export artifact | Bytes |
|---|---:|
| Godot Wasm | 37,685,705 |
| Godot JavaScript | 315,759 |
| Godot project pack | 3,532 |

The bridge offers a browser integration path for the tested subset. Godot GDExtension dynamic linking, real content ingestion and live gameplay state restoration require separate evidence. The checkpoint uses an input log to reconstruct two synthetic steps. Issue #2 documents why native SRAM alone is insufficient for deterministic replay. The export measurement covers one macOS Chrome profile with software WebGL, and does not establish performance or persistence on Safari, mobile, or restricted storage origins. [Headless save audit](headless-replay.md)

## Other target constraints

| Target | Evidence and remaining work |
|---|---|
| macOS ARM64 | Native SDL-free tools and a core-only link adjustment passed. The stock aggregate linker failure remains documented in [issue #1](apple-silicon-build.md). |
| Windows x86-64 | The pinned build references the Windows SDL import library and DLL. Upstream describes a MinGW build. A fresh Windows build and runtime probe are pending. [Pinned upstream README](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/README.md) |
| Linux | Stock build references the same Windows artifacts. Verify a Linux toolchain, shared-library loading and packaging before claiming support. |
| Android | A device probe needs matching Android export tooling and a native library built for the target ABI. Verify packaging, storage and suspend/resume. [Godot Android export guide](https://docs.godotengine.org/en/4.6/tutorials/export/exporting_for_android.html) |
| iOS | A signed device probe needs macOS with Xcode, matching export templates and a target-specific integration build. Verify storage and suspend/resume on hardware. [Godot iOS export guide](https://docs.godotengine.org/en/4.6/tutorials/export/exporting_for_ios.html) |

The maintainer can use this result for [ADR-002 and ADR-011](../../docs/adr/README.md) when choosing whether to investigate the JS bridge or the Web GDExtension route. Both candidate decisions remain proposed.

## Reproduce

Use an external checkout of the pinned upstream SHA, Emscripten SDK 4.0.21 on PATH, Python 3, Node.js 22, the Godot 4.6.1 standard editor, the matching official release template and Chrome. The template is `templates/web_nothreads_release.zip` inside the [official export template archive](https://github.com/godotengine/godot-builds/releases/tag/4.6.1-stable). Its SHA-256 is `565e7f86067175b76e953223c5dc84179709e2417b1aece8d6cfcca8baa91bc6`. Set `CANDIDATE`, `GODOT`, `WEB_TEMPLATE` and `CHROME` to absolute paths. From the Project Crystal repository root:

```sh
WORK_DIR="$(mktemp -d)"
PROBE=research/upstream_audit/probes/web
python3 "$PROBE/build.py" "$CANDIDATE" "$WORK_DIR/site"
sh "$PROBE/export.sh" "$GODOT" "$WEB_TEMPLATE" "$WORK_DIR/site"
node "$PROBE/run-browser.mjs" "$WORK_DIR/site" "$WORK_DIR/native.txt" "$CHROME"
```

The runner serves the temporary output on loopback and uses a fresh temporary browser profile. Set `STANDALONE_ONLY=1` to run just the first assertion and skip Godot export. Build outputs and browser state stay outside the repository.
