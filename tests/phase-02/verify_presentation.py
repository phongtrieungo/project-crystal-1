"""Verify PH2-P08 HD-2D presentation through Godot 4.6.1 and emit JSON evidence."""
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

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
GODOT_PIN = "4.6.1.stable.official.14d19694e"
CASE = "PH2-P08"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def record(checks, name, argv, *, cwd=ROOT, expected_exit=0, predicate=None):
    cmd = [str(a) for a in argv]
    run = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=90)
    passed = run.returncode == expected_exit and (predicate is None or predicate(run))
    checks.append({
        "name": name,
        "command": cmd,
        "expected_exit": expected_exit,
        "actual_exit": run.returncode,
        "passed": passed,
    })
    if not passed:
        raise RuntimeError(
            f"{name}: expected exit {expected_exit}, got {run.returncode}\n"
            f"stdout: {run.stdout[-600:]}\nstderr: {run.stderr[-600:]}"
        )
    return run


def stage_frontend(godot: Path, work: Path, iface_dir: Path, dylib: Path, *, gd_override=None):
    project_dir = work / "godot"
    project_dir.mkdir(parents=True, exist_ok=True)
    for name in ("project.godot", "crystal_frontend.gdextension", "main.tscn", "tile_map.json", "main.gd"):
        shutil.copy2(FRONTEND / "godot" / name, project_dir / name)
    if gd_override is not None:
        (project_dir / "main.gd").write_text(gd_override, encoding="utf-8")
    shutil.copy2(dylib, project_dir / "libcrystal_frontend.dylib")

    shutil.copy2(ROOT / "tools/local_import.py", work / "local_import.py")
    adapter = work / "presentation-adapter"
    shutil.copy2(ROOT / "tests/phase-02/presentation_adapter.py", adapter)
    adapter.chmod(0o755)
    (work / "runtime_config.json").write_text(
        json.dumps({"godot": str(godot), "project_dir": str(project_dir)}),
        encoding="utf-8",
    )
    return project_dir, adapter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True, type=Path, help="Path to pinned Godot 4.6.1 executable")
    parser.add_argument("--capture-dir", type=Path, help="Optional directory to retain rendered PNG captures")
    args = parser.parse_args()
    godot = args.godot.resolve()

    with tempfile.TemporaryDirectory(prefix="crystal-verify-p08-") as tmp:
        root = Path(tmp)
        checks = []
        evidence = {
            "schema": 1,
            "issue": 63,
            "scenarios": [CASE],
            "checks": checks,
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "python": sys.version.split()[0],
            "fixture": "Original Lantern Ford v1 / Classic@1",
            "coverage_limits": [
                "macOS ARM64 Godot 4.6.1 Compatibility renderer with typed GDScript and thin C GDExtension",
                "original procedural HD-2D placeholder town and battle views",
                "final art, notarized release packaging, non-macOS targets and browser saves remain separate",
            ],
        }
        try:
            evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"]).stdout.strip()
            evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).stdout.splitlines()[0]
            evidence["godot"] = record(
                checks, "godot version", [godot, "--version"],
                predicate=lambda r: r.stdout.strip() == GODOT_PIN,
            ).stdout.strip()

            iface_dir = root / "iface"
            iface_dir.mkdir()
            record(
                checks, "dump gdextension interface",
                [godot, "--headless", "--log-file", iface_dir / "dump.log",
                 "--dump-gdextension-interface", "--dump-extension-api", "--quit"],
                cwd=iface_dir,
            )
            api_meta = json.loads((iface_dir / "extension_api.json").read_text(encoding="utf-8"))
            sizes = next(e["sizes"] for e in api_meta["builtin_class_sizes"] if e["build_configuration"] == "float_64")
            if {e["name"]: e["size"] for e in sizes if e["name"] in {"String", "StringName"}} != {"String": 8, "StringName": 8}:
                raise RuntimeError("Godot float_64 String/StringName ABI size mismatch")

            dylib = root / "libcrystal_frontend.dylib"
            record(checks, "compile native gdextension", [
                "cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-cast-function-type-mismatch",
                "-I" + str(ROOT / "core/include"), "-I" + str(iface_dir),
                "-dynamiclib", "-o", dylib,
                ROOT / "core/src/crystal_core.c",
                FRONTEND / "extension/crystal_bridge.c",
                FRONTEND / "extension/crystal_gdextension.c",
            ])

            intact_work = root / "intact"
            project_dir, adapter = stage_frontend(godot, intact_work, iface_dir, dylib)
            record(checks, "bounded editor scan", [
                godot, "--headless", "--log-file", intact_work / "scan.log",
                "--path", project_dir, "--editor", "--quit-after", "120",
            ])

            # Negative test: inject renderer-dependent battle mutation under reduced motion
            source_gd = (FRONTEND / "godot/main.gd").read_text(encoding="utf-8")
            anchor = 'return bridge_call("battle %d %d %d" % [kind, actor_slot, target_id])'
            if source_gd.count(anchor) != 1:
                raise RuntimeError("could not locate battle dispatch anchor for negative fault injection")
            mutated_gd = source_gd.replace(
                anchor,
                'if motion_mode == "reduced":\n\t\treturn bridge_call("inspect")\n\t' + anchor,
            )
            mutant_work = root / "mutant"
            mutant_project, mutant_adapter = stage_frontend(godot, mutant_work, iface_dir, dylib, gd_override=mutated_gd)
            shutil.copytree(project_dir / ".godot", mutant_project / ".godot")
            oracle_cmd = [sys.executable, str(ROOT / "specs/phase-02/check.py"), "--case", CASE, "--"]
            record(
                checks, "renderer-dependent battle regression is detected",
                oracle_cmd + [mutant_adapter],
                expected_exit=1,
                predicate=lambda r: r.stderr.startswith(f"{CASE}: run 1: step 29 (attack):"),
            )

            # Intact oracle check: runs 2 fresh processes through Godot + GDExtension + CrystalCore
            record(
                checks, "intact PH2-P08 oracle passes both visual settings",
                oracle_cmd + [adapter],
                predicate=lambda r: f"{CASE}: adapter passed" in r.stdout,
            )

            # Rendered Compatibility showcase: keyboard input, daylight/night, standard/reduced, text scale, captures
            cap_dir = args.capture_dir.resolve() if args.capture_dir else (root / "captures")
            cap_dir.mkdir(parents=True, exist_ok=True)
            showcase = record(
                checks, "rendered Compatibility town and battle showcase",
                [
                    godot, "--log-file", intact_work / "showcase.log",
                    "--path", project_dir,
                    "--resolution", "1280x720", "--position", "30,30",
                    "--quit-after", "600",
                    "--", "--scripted-showcase", "--capture-dir", cap_dir,
                ],
                predicate=lambda r: "SHOWCASE_TRACE " in r.stdout and "OpenGL API" in (r.stdout + r.stderr),
            )
            combined = showcase.stdout + showcase.stderr
            renderer_match = re.search(r"OpenGL API[^\n]+", combined)
            evidence["desktop_renderer"] = renderer_match.group() if renderer_match else "unknown"
            trace_line = next(line for line in showcase.stdout.splitlines() if line.startswith("SHOWCASE_TRACE "))
            trace = json.loads(trace_line.removeprefix("SHOWCASE_TRACE "))
            expected_actions = [
                ("init", "town:0,0", 0, "", 0),
                ("move:east", "town:1,0", 0, "", 0),
                ("move:east", "shop:0,0", 0, "", 0),
                ("move:north", "shop:0,0", 16, "", 0),
                ("move:west", "town:1,0", 0, "", 0),
                ("move:south", "trail:0,0", 0, "", 0),
                ("move:east", "trail:1,0", 0, "mote", 10),
                ("attack:Ira:mote", "trail:1,0", 0, "mote", 6),
            ]
            actual_actions = [
                (row["action"], row["place"], row["status"], row["battle_target"], row["battle_hp"])
                for row in trace
            ]
            if actual_actions != expected_actions:
                raise RuntimeError(f"showcase keyboard trace mismatch: {actual_actions!r}")
            evidence["showcase_steps"] = len(trace)

            capture_names = (
                "town_daylight_standard.png",
                "town_night_standard.png",
                "town_daylight_reduced.png",
                "battle_daylight_standard.png",
                "battle_night_reduced.png",
            )
            captures = {}
            for name in capture_names:
                path = cap_dir / name
                if not path.is_file() or path.stat().st_size < 1024:
                    raise RuntimeError(f"missing or empty capture {name}")
                captures[name] = {"bytes": path.stat().st_size, "sha256": digest(path)}
            evidence["captures"] = captures
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as err:
            evidence.update(passed=False, failure=str(err))
        else:
            evidence["passed"] = True

        print(json.dumps(evidence, indent=2))
        return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
