"""Verify PH2-P10 integrated offline Phase 02 slice and emit exact-revision JSON evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

from verify_encounter import state_hash
from verify_town import CASES, CORE, record, require, step, worker

ROOT = Path(__file__).resolve().parents[2]
CASE = "PH2-P10"
DISALLOWED_EXTENSIONS = {".nes", ".sfc", ".smc", ".rom", ".sav", ".zip"}


def run_with_restarts(adapter, directory, rows, delay_ms=0):
    segment = []
    outputs = []
    offline = False
    for row in [*rows, None]:
        op = row[0] if row is not None else None
        if op not in (None, "restart"):
            segment.append(step(op, **row[1]))
            continue
        if segment:
            outputs.extend(worker(adapter, directory, segment, offline=offline, delay_ms=delay_ms))
            offline |= any(item["op"] == "network" for item in segment)
            segment.clear()
        if op == "restart":
            outputs.append({"code": "ok", "events": []})
    return outputs


def verify_integrated_route(adapter, root):
    contract = json.loads(CASES.read_text(encoding="utf-8"))
    segments = contract["segments"]
    prefix_names = ("route_setup", "party", "town", "encounter", "quest", "field_save")
    prefix = [row for name in prefix_names for row in segments[name]]
    restore_rows = segments["field_restore"]
    cross_rows = segments["cross"]
    traces = []

    for delay_ms in (0, 10):
        directory = root / str(delay_ms)
        slots = directory / "lantern-ford-v1"
        first_out = run_with_restarts(adapter, directory, prefix, delay_ms=delay_ms)
        require(first_out, [row[2] for row in prefix], "offline route through field save")
        field_hash = state_hash(slots, "field")

        # Truncated copy rejected without mutating live state, then fresh-process restore and crossing.
        pre_restart = worker(adapter, directory, [
            step("restore", slot="field"),
            step(restore_rows[0][0], **restore_rows[0][1]),
            step(restore_rows[1][0], **restore_rows[1][1]),
            step("save", slot="after_truncated"),
        ], offline=True, delay_ms=delay_ms)
        require(pre_restart[1:3], [restore_rows[0][2], restore_rows[1][2]], "truncated copy preserves field")
        require(state_hash(slots, "after_truncated"), field_hash, "truncated copy hash unchanged")

        resumed = worker(adapter, directory, [
            step("restore", slot="field"),
            step(restore_rows[4][0], **restore_rows[4][1]),
            *[step(op, **args) for op, args, _ in cross_rows],
            step("save", slot="crossed"),
        ], offline=True, delay_ms=10 - delay_ms)
        require(resumed[1:4], [restore_rows[4][2], *[row[2] for row in cross_rows]],
                "fresh-process restored crossing suffix")
        crossed_hash = state_hash(slots, "crossed")
        traces.append((field_hash, crossed_hash, resumed[2:4]))

    require(traces[0], traces[1], "integrated offline route hashes and events at 0 and 10 ms pacing")
    print("PH2-P10 offline import, restore, crossing and 0/10 ms pacing passed")


def check_cleared_inventory(checks):
    required = ("README.md", "docs/adr/README.md", "tools/fixtures/phase-01/cleared-revision-v1.fixture",
                "specs/phase-02/cases.json", "docs/knowledge/frontend-feasibility.md")
    missing = [path for path in required if not (ROOT / path).is_file()]
    if missing:
        raise RuntimeError(f"missing required cleared files: {missing}")
    tracked = record(checks, "cleared tracked inventory check", ["git", "ls-files"])
    bad = [line for line in tracked.splitlines() if Path(line).suffix.lower() in DISALLOWED_EXTENSIONS]
    if bad:
        raise RuntimeError(f"disallowed binary or ROM extensions tracked in repository: {bad}")
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in required}


def check_p10_faults(checks, built, root):
    suffix, shared = (".dylib", "-dynamiclib") if sys.platform == "darwin" else (".so", "-shared")
    command = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]

    # Fault 1: incorrect import admits unknown-source instead of rejecting it.
    import_mutant = root / "wrong_import"
    import_mutant.mkdir(parents=True)
    for name in ("party-adapter", "checkpoint_store.py", "libcrystal_core" + suffix):
        shutil.copy2(built / name, import_mutant)
    importer_src = (built / "local_import.py").read_text(encoding="utf-8")
    anchor = '            if pack is None:\n                raise ImportFailure("unsupported_revision")'
    if importer_src.count(anchor) != 1:
        raise RuntimeError("could not locate synthetic unsupported_revision guard for fault injection")
    (import_mutant / "local_import.py").write_text(
        importer_src.replace(
            anchor,
            '            if pack is None:\n                pack = next(k for k in SYNTHETIC_PACKS if k != LANTERN_PACK)',
            1,
        ),
        encoding="utf-8",
    )
    record(checks, "incorrect import regression is detected",
           command + [str(import_mutant / "party-adapter")],
           expected_exit=1,
           predicate=lambda run: run.stderr.startswith(f"{CASE}: run 1: step 2 (import):"))

    # Fault 2: broken crossing fails to emit CRYSTAL_CROSSED.
    cross_mutant = root / "broken_crossing"
    cross_mutant.mkdir(parents=True)
    for name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(built / name, cross_mutant)
    core_src = CORE.read_text(encoding="utf-8")
    cross_anchor = "            emit_data(core, CRYSTAL_CROSSED, 0, 1);"
    if core_src.count(cross_anchor) != 1:
        raise RuntimeError("could not locate CRYSTAL_CROSSED emission for fault injection")
    modified = cross_mutant / "crystal_broken_crossing.c"
    modified.write_text(core_src.replace(cross_anchor, "            /* fault: omit CRYSTAL_CROSSED */", 1),
                        encoding="utf-8")
    record(checks, "build native broken_crossing mutant", [
        "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
        str(cross_mutant / ("libcrystal_core" + suffix)), str(modified),
    ])
    record(checks, "broken crossing regression is detected",
           command + [str(cross_mutant / "party-adapter")],
           expected_exit=1,
           predicate=lambda run: f"{CASE}: run 1: step " in run.stderr and "(move):" in run.stderr)

    record(checks, "intact integrated route passes PH2-P10",
           command + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def check_desktop_and_performance(checks, godot: Path, root: Path, capture_dir):
    # 1. Run the full PH2-P08 presentation verifier.
    pres_cmd = [sys.executable, str(ROOT / "tests/phase-02/verify_presentation.py"), "--godot", str(godot)]
    if capture_dir is not None:
        pres_cmd.extend(["--capture-dir", str(capture_dir)])
    pres_out = record(checks, "desktop HD-2D presentation verification (PH2-P08)", pres_cmd,
                      predicate=lambda run: '"passed": true' in run.stdout)
    pres_data = json.loads(pres_out)

    # 2. Measure desktop runtime telemetry (FPS, memory, startup time) in a rendered Compatibility window.
    iface_dir = root / "desktop_iface"
    iface_dir.mkdir()
    dump_argv = [
        str(godot), "--headless", "--log-file", str(iface_dir / "dump.log"),
        "--dump-gdextension-interface", "--dump-extension-api", "--quit",
    ]
    dump_run = subprocess.run(dump_argv, cwd=iface_dir, text=True, capture_output=True, timeout=60)
    checks.append({
        "name": "dump gdextension interface for perf check",
        "command": dump_argv,
        "expected_exit": 0,
        "exit": dump_run.returncode,
        "stdout": "",
        "stderr": dump_run.stderr[-300:],
        "passed": dump_run.returncode == 0,
    })
    if dump_run.returncode != 0:
        raise RuntimeError(f"dump gdextension interface failed: {dump_run.stderr[-300:]}")
    dylib = root / "libcrystal_frontend_perf.dylib"
    record(checks, "compile gdextension for perf check", [
        "cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-cast-function-type-mismatch",
        "-I" + str(ROOT / "core/include"), "-I" + str(iface_dir),
        "-dynamiclib", "-o", str(dylib),
        str(ROOT / "core/src/crystal_core.c"),
        str(ROOT / "frontend/extension/crystal_bridge.c"),
        str(ROOT / "frontend/extension/crystal_gdextension.c"),
    ])
    proj_dir = root / "perf_godot"
    proj_dir.mkdir()
    for name in ("project.godot", "crystal_frontend.gdextension", "main.tscn", "tile_map.json", "main.gd"):
        shutil.copy2(ROOT / "frontend/godot" / name, proj_dir / name)
    shutil.copy2(dylib, proj_dir / "libcrystal_frontend.dylib")
    record(checks, "bounded editor scan for perf check", [
        str(godot), "--headless", "--log-file", str(root / "perf_scan.log"),
        "--path", str(proj_dir), "--editor", "--quit-after", "120",
    ])
    t0 = time.monotonic()
    perf_argv = [
        "/usr/bin/time", "-l", str(godot),
        "--log-file", str(root / "perf_run.log"),
        "--path", str(proj_dir),
        "--resolution", "1280x720", "--position", "30,30",
        "--quit-after", "600",
        "--", "--scripted-showcase",
    ]
    run = subprocess.run(perf_argv, cwd=ROOT, text=True, capture_output=True, timeout=90)
    wall_ms = round((time.monotonic() - t0) * 1000.0, 1)
    if run.returncode != 0 or "SHOWCASE_METRICS " not in run.stdout:
        raise RuntimeError(f"desktop perf showcase failed (exit {run.returncode}): {run.stderr[-400:]}")
    metrics_line = next(line for line in run.stdout.splitlines() if line.startswith("SHOWCASE_METRICS "))
    metrics = json.loads(metrics_line.removeprefix("SHOWCASE_METRICS "))
    rss_match = re.search(r"(\d+)\s+maximum resident set size", run.stderr)
    max_rss_bytes = int(rss_match.group(1)) if rss_match else None
    metrics["wall_ms"] = wall_ms
    metrics["max_rss_bytes"] = max_rss_bytes
    metrics["meets_memory_target_lt_1gb"] = (max_rss_bytes is not None and max_rss_bytes < 1024 ** 3)
    metrics["meets_load_target_lt_5s"] = (wall_ms < 5000.0)
    checks.append({
        "name": "desktop Compatibility performance telemetry",
        "command": perf_argv,
        "expected_exit": 0,
        "exit": run.returncode,
        "stdout": metrics_line + "\n",
        "stderr": f"max_rss_bytes={max_rss_bytes} wall_ms={wall_ms}\n",
        "passed": metrics["meets_memory_target_lt_1gb"] and metrics["meets_load_target_lt_5s"],
    })
    if not (metrics["meets_memory_target_lt_1gb"] and metrics["meets_load_target_lt_5s"]):
        raise RuntimeError(f"desktop performance target missed: {metrics}")
    return {"presentation": pres_data, "performance": metrics}


def load_browser_feasibility():
    probe = ROOT / "research/frontend_probe/results.json"
    if not probe.is_file():
        return {"status": "missing", "gaps": ["frontend probe results not found"]}
    data = json.loads(probe.read_text(encoding="utf-8"))
    return {
        "status": "experimental_js_wasm_bridge",
        "probe_revision": data.get("revision"),
        "passed": data.get("passed"),
        "gaps": [
            "Web GDExtension not enabled (uses experimental JavaScript/Wasm bridge under ADR-011)",
            "Gameplay checkpoint persistence across browser reload remains separate",
            "Non-Chrome browsers and mobile WebGL remain untested",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integrated-adapter", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--godot", type=Path, help="Optional pinned Godot 4.6.1 executable for desktop checks")
    parser.add_argument("--capture-dir", type=Path, help="Optional directory to retain desktop PNG captures")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="crystal-verify-phase02-") as directory:
        root = Path(directory)
        if args.integrated_adapter is not None:
            verify_integrated_route(args.integrated_adapter, root)
            return 0

        checks = []
        evidence = {
            "schema": 1,
            "issue": 65,
            "scenarios": ["PH2-P03", "PH2-P04", "PH2-P05", "PH2-P06", "PH2-P07", "PH2-P09", CASE],
            "checks": checks,
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "python": sys.version.split()[0],
            "fixture": "Original Lantern Ford v1 / Classic@1 & Enhanced@1",
            "browser_feasibility": load_browser_feasibility(),
            "coverage_limits": [
                "Original Lantern Ford v1 synthetic fixtures and local POSIX saves",
                "Desktop verification scoped to macOS ARM64 with pinned Godot 4.6.1 Compatibility renderer",
                "Windows, Linux, mobile, notarized release packaging, final art and browser gameplay saves remain separate",
            ],
        }
        try:
            evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
            evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
            record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
                   predicate=lambda run: not run.stdout)

            built_p1 = root / "phase01"
            record(checks, "Phase 01 regression baseline", [
                "make", f"BUILD_DIR={built_p1}", "CC=cc", f"PYTHON={sys.executable}", "phase01-check",
            ], predicate=lambda run: "IMPORT-01 adapter passed" in run.stdout)

            built_p2 = root / "phase02"
            record(checks, "native Phase 02 integrated suite (PH2-P03..P07, P09, P10)", [
                "make", f"BUILD_DIR={built_p2}", "CC=cc", f"PYTHON={sys.executable}", "phase02-integrated-check",
            ], predicate=lambda run: (
                all(f"PH2-P{n:02}: adapter passed" in run.stdout for n in (3, 4, 5, 6, 7, 9, 10))
            ))

            record(checks, "PH2-P10 offline replay, restore and 0/10 ms pacing", [
                sys.executable, str(Path(__file__).resolve()), "--integrated-adapter",
                str(built_p2 / "party-adapter"),
            ], predicate=lambda run: "0/10 ms pacing passed" in run.stdout)

            evidence["cleared_inventory"] = check_cleared_inventory(checks)
            check_p10_faults(checks, built_p2, root / "mutants")

            if args.godot is not None:
                evidence["scenarios"].append("PH2-P08")
                evidence["desktop"] = check_desktop_and_performance(
                    checks, args.godot.resolve(), root, args.capture_dir,
                )
            else:
                evidence["desktop"] = {"skipped": "pass --godot /path/to/Godot for desktop PH2-P08 and perf checks"}

            record(checks, "tracked files unchanged", ["git", "status", "--porcelain", "-uno"],
                   predicate=lambda run: not run.stdout)
        except RuntimeError as error:
            evidence.update(passed=False, failure=str(error))
        else:
            evidence["passed"] = True
        print(json.dumps(evidence, indent=2))
        return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
