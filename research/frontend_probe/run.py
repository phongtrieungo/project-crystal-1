"""Run the disposable #57 native and Web Godot probe in an empty work directory."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess

PROBE = Path(__file__).resolve().parent
ROOT = PROBE.parents[1]
ENGINE = "4.6.1.stable.official.14d19694e"
TEMPLATE_SHA256 = "565e7f86067175b76e953223c5dc84179709e2417b1aece8d6cfcca8baa91bc6"
MAC_TEMPLATE_SHA256 = "a6d51d2b650091ab7073c15e9e6faf01c0e972648edb2e99952735c6befae00e"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(work, steps, name, argv, *, cwd=ROOT, expected=0, contains=None):
    args = [str(value) for value in argv]
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=90)
    output = result.stdout + result.stderr
    log = work / f"{name}.txt"
    log.write_text(output, encoding="utf-8")
    passed = result.returncode == expected and (contains is None or contains in output)
    steps.append({"name": name, "command": args, "directory": str(cwd),
                  "expected_exit": expected, "actual_exit": result.returncode, "passed": passed})
    if not passed:
        raise RuntimeError(f"{name}: expected exit {expected}, got {result.returncode}. See {log}")
    return output


def last_trace(output):
    traces = [row.removeprefix("TRACE ") for row in output.splitlines() if row.startswith("TRACE ")]
    return json.loads(traces[-1]) if traces else []


def verify_macos_package(args, work, steps, desktop, expected):
    if digest(args.mac_template) != MAC_TEMPLATE_SHA256:
        raise RuntimeError("macOS export template does not match the tested member")
    project = desktop / "project.godot"
    with project.open("a", encoding="utf-8") as stream:
        stream.write("textures/vram_compression/import_etc2_astc=true\n")
    preset = (PROBE / "macos_export.cfg").read_text(encoding="utf-8")
    preset += f'custom_template/release="{args.mac_template}"\n'
    path = desktop / "export_presets.cfg"
    archive = work / "CrystalProbe.zip"
    command = [args.godot, "--headless", "--path", desktop,
               "--log-file", work / "macos-export.log", "--export-release", "macOS", archive]
    path.write_text(preset + 'binary_format/architecture="arm64"\n', encoding="utf-8")
    run(work, steps, "macos-arm64-only-export", command,
        expected=1, contains='Requested template binary "godot_macos_release.arm64" not found')
    path.write_text(preset + 'binary_format/architecture="universal"\n', encoding="utf-8")
    run(work, steps, "macos-universal-host-export", command)
    destination = work / "unpacked"
    run(work, steps, "macos-unpack", ["ditto", "-x", "-k", archive, destination])
    bundle = destination / "Crystal Phase 02 Probe.app"
    run(work, steps, "macos-signature", ["codesign", "--verify", "--deep", "--strict", bundle])
    run(work, steps, "macos-extension-architecture",
        ["lipo", "-archs", bundle / "Contents/Frameworks/libcrystal_probe.dylib"], contains="arm64")
    captures = work / "packaged-captures"
    captures.mkdir()
    output = run(work, steps, "macos-packaged-runtime", [
        bundle / "Contents/MacOS/Crystal Phase 02 Probe", "--resolution", "800x520", "--position", "30,30",
        "--log-file", work / "packaged.log", "--quit-after", 600, "--",
        "--scripted", "--capture-dir", captures,
    ])
    if last_trace(output) != expected or not (captures / "lit.png").is_file():
        raise RuntimeError("packaged app did not produce the expected native trace and rendered capture")
    return {"trace_rows": len(expected), "archive_bytes": archive.stat().st_size,
            "template_sha256": MAC_TEMPLATE_SHA256, "arm64_lit_sha256": digest(captures / "lit.png")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot", "emcc", "web-template", "chrome", "work"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--mac-template", type=Path, help="official matching templates/macos.zip")
    args = parser.parse_args()
    for name, path in vars(args).items():
        if path is not None:
            setattr(args, name, path.resolve())
    work = args.work
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        parser.error("--work must be empty")
    steps = []
    report = {"schema": 1, "issue": 57, "platform": platform.platform(), "steps": steps}
    try:
        report["revision"] = run(work, steps, "revision", ["git", "rev-parse", "HEAD"]).strip()
        report["godot"] = run(work, steps, "godot-version", [args.godot, "--version"]).strip()
        report["emcc"] = run(work, steps, "emcc-version", [args.emcc, "--version"]).splitlines()[0]
        report["compiler"] = run(work, steps, "cc-version", ["cc", "--version"]).splitlines()[0]
        report["web_template_sha256"] = digest(args.web_template)
        if report["godot"] != ENGINE or report["web_template_sha256"] != TEMPLATE_SHA256:
            raise RuntimeError("Godot executable version or web template hash differs from the audit pin")

        def engine(name, command, *, cwd=ROOT, expected=0, contains=None):
            return run(work, steps, name, [args.godot, "--log-file", work / f"{name}.log", *command],
                       cwd=cwd, expected=expected, contains=contains)

        engine("dump-interface", ["--headless", "--dump-gdextension-interface", "--dump-extension-api", "--quit"],
               cwd=work)
        metadata = json.loads((work / "extension_api.json").read_text(encoding="utf-8"))
        sizes = next(entry["sizes"] for entry in metadata["builtin_class_sizes"]
                     if entry["build_configuration"] == "float_64")
        if {entry["name"]: entry["size"] for entry in sizes if entry["name"] in {"String", "StringName"}} != {
            "String": 8, "StringName": 8
        }:
            raise RuntimeError("pinned native Godot String ABI differs from the probe assumptions")

        desktop, web, site, captures = [work / name for name in ("desktop", "web", "site", "captures")]
        for directory in (desktop, web, site, captures):
            directory.mkdir()
        for directory in (desktop, web):
            for name in ("project.godot", "probe.tscn", "probe.gd"):
                shutil.copy2(PROBE / "godot" / name, directory)
        shutil.copy2(PROBE / "godot/crystal.gdextension", desktop)
        shutil.copy2(PROBE / "web_bridge.js", site / "bridge.js")

        core = ROOT / "core/src/crystal_core.c"
        include = "-I" + str(ROOT / "core/include")
        engine_sources = [core, PROBE / "bridge.c"]
        run(work, steps, "compile-native", [
            "cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-cast-function-type-mismatch",
            include, "-I" + str(work), "-dynamiclib", "-o", desktop / "libcrystal_probe.dylib",
            *engine_sources, PROBE / "native_extension.c",
        ])
        engine("desktop-editor-scan", ["--headless", "--path", desktop, "--editor", "--quit-after", 120])
        engine("missing-native-library", ["--headless", "--path", web, "--quit-after", 240, "--", "--scripted"],
               expected=1, contains="Semantic bridge response invalid")
        native = engine("desktop-rendered", [
            "--path", desktop, "--resolution", "800x520", "--position", "30,30",
            "--quit-after", 600, "--", "--scripted", "--capture-dir", captures,
        ])
        native_trace = last_trace(native)
        expected = json.loads((PROBE / "expected.json").read_text(encoding="utf-8"))
        if native_trace != expected or "OpenGL API" not in native:
            raise RuntimeError("rendered desktop trace or renderer differs from the expected probe")
        report["desktop_renderer"] = re.search(r"OpenGL API[^\n]+", native).group()
        for name in ("entry.png", "lit.png", "dim.png"):
            if not (captures / name).is_file():
                raise RuntimeError(f"missing desktop capture {name}")
        report["desktop_trace_rows"] = len(native_trace)
        if args.mac_template is not None:
            report["macos_package"] = verify_macos_package(args, work, steps, desktop, expected)

        run(work, steps, "compile-wasm", [
            args.emcc, "-O2", include, *engine_sources, "--no-entry", "-sMODULARIZE=1",
            "-sEXPORT_NAME=createCrystalModule", "-sENVIRONMENT=web",
            '-sEXPORTED_FUNCTIONS=["_probe_exchange"]', '-sEXPORTED_RUNTIME_METHODS=["ccall"]',
            "-o", site / "core.js",
        ])
        preset = (PROBE / "godot/export_presets.cfg").read_text(encoding="utf-8")
        (web / "export_presets.cfg").write_text(preset + f'custom_template/release="{args.web_template}"\n',
                                                encoding="utf-8")
        engine("web-import", ["--headless", "--path", web, "--editor", "--import"])
        engine("web-export", ["--headless", "--path", web, "--export-release", "Web", site / "index.html"])
        browser = ["node", PROBE / "run-browser.mjs", site, args.chrome, work]
        run(work, steps, "wrong-browser-intent", [*browser, "--negative"],
            expected=1, contains="semantic mismatch at row 3")
        output = run(work, steps, "browser-replay", browser, contains="matched all six independent rows")
        browser_trace = json.loads((work / "browser-trace.json").read_text(encoding="utf-8"))
        if browser_trace != native_trace:
            raise RuntimeError("browser trace differs from rendered desktop")
        report["browser"] = output.splitlines()[0]
        report["browser_trace_rows"] = len(browser_trace)
        report["wasm_bytes"] = {name: (site / name).stat().st_size for name in ("core.wasm", "index.wasm")}
        report["captures"] = {name: digest(captures / name) for name in ("entry.png", "lit.png", "dim.png")}
        report["captures"]["browser.png"] = digest(work / "browser.png")
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        report["failure"] = str(exc)
    report["passed"] = "failure" not in report
    (work / "evidence.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
