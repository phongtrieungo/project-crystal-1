"""Run the native replay definition of done on macOS and emit JSON evidence."""
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FAULT = "TRACE-01 tick 2 events[0].kind: expected 'moved', got 'battle_started'"
DARWIN_LIBRARIES = {"@rpath/libcrystal_core.dylib", "/usr/lib/libSystem.B.dylib"}


def record(checks, name, command, expected_exit=0, predicate=lambda run: True):
    check = {"name": name, "command": command, "expected_exit": expected_exit}
    checks.append(check)
    try:
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as error:
        check.update(exit=None, stdout="", stderr=str(error), passed=False)
        raise RuntimeError(f"{name} could not run") from error
    check.update(exit=run.returncode, stdout=run.stdout, stderr=run.stderr,
                 passed=run.returncode == expected_exit and predicate(run))
    if not check["passed"]:
        raise RuntimeError(f"{name} failed")
    return run.stdout.strip()


def dependencies(output):
    return {line.strip().split(" (", 1)[0] for line in output.splitlines()[1:]}


def main():
    checks = []
    evidence = {
        "schema": 1,
        "issue": 31,
        "scenarios": ["ABI-01", "TRACE-01"],
        "fixture": "original synthetic corridor-v1 / classic@1",
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": sys.version.split()[0],
        "checks": checks,
        "coverage_limits": ["checkpoint restore", "import", "private or cross-platform evidence"],
    }

    try:
        evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
        with tempfile.TemporaryDirectory(prefix="crystal-verify-replay-") as temp:
            out = Path(temp)
            adapter = str(out / "headless-adapter")
            record(checks, "native client and contract", [
                "make", f"BUILD_DIR={out}", "CC=cc", f"PYTHON={sys.executable}", "phase01-check"
            ], predicate=lambda run: all(marker in run.stdout for marker in (
                "public C ABI client passed", "ABI-01 adapter passed", "TRACE-01 adapter passed",
                "canonical hashes and ordered events match at 5 ticks (0 and 10 ms pacing)",
            )))
            replay = [sys.executable, "tests/phase-01/check_replay.py"]
            record(checks, "reordered event is detected", replay + ["--reverse-events-at", "2", adapter],
                   expected_exit=1, predicate=lambda run: run.stderr.strip() == FAULT)
            record(checks, "unmodified replay after fault", replay + [adapter])
            for name in ("libcrystal_core.dylib", "abi-client"):
                record(checks, f"native linkage for {name}", ["otool", "-L", str(out / name)],
                       predicate=lambda run: dependencies(run.stdout) == DARWIN_LIBRARIES)
        record(checks, "tracked files unchanged", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        record(checks, "same revision after verification", ["git", "rev-parse", "HEAD"],
               predicate=lambda run: run.stdout.strip() == evidence["revision"])
    except RuntimeError as error:
        evidence.update(passed=False, failure=str(error))
    else:
        evidence["passed"] = True

    print(json.dumps(evidence, indent=2))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
