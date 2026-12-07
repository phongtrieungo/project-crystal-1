"""Run the public Phase 01 exit checks on a clean macOS ARM64 revision."""
import json
from pathlib import Path
import platform
import sys
import tempfile

from verification import DARWIN_LIBRARIES, dependencies, record
from verify_checkpoint import check_rng_regression
from verify_import import check_package

CASES = ("ABI-01", "TRACE-01", "SAVE-01", "SAVE-02", "SAVE-03", "IMPORT-01")


def all_cases_passed(run):
    rows = run.stdout.splitlines()
    return (all(rows.count(f"{case} adapter passed") == 1 for case in CASES) and
            all(marker in run.stdout for marker in (
                "public C ABI client passed",
                "canonical hashes and ordered events match at 5 ticks",
                "restored primary matches TRACE-01 hashes at ticks 3 and 4",
                "corrupt committed primary recovered previous-good tick 1",
            )))


def main():
    checks = []
    evidence = {
        "schema": 1,
        "issue": 34,
        "scenarios": CASES,
        "fixture": "original synthetic corridor-v1 / classic@1 and crystal-test-pack-v1",
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": sys.version.split()[0],
        "checks": checks,
        "coverage_limits": ["macOS ARM64 native", "socket denial in the integration process",
                            "private acceptance recorded separately", "no prior checkpoint schema"],
    }
    try:
        evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        if sys.platform != "darwin" or platform.machine() != "arm64":
            raise RuntimeError("the public Phase 01 exit runner requires native macOS ARM64")
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]

        with tempfile.TemporaryDirectory(prefix="crystal-verify-phase01-") as directory:
            root = Path(directory)
            built = root / "native"
            record(checks, "clean native build, six scenarios and cleared archive", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}",
                "phase01-check", "phase01-package",
            ], predicate=all_cases_passed)
            for name in ("libcrystal_core.dylib", "abi-client"):
                artifact = str(built / name)
                record(checks, f"ARM64 artifact {name}", ["file", artifact],
                       predicate=lambda run: "Mach-O 64-bit" in run.stdout and "arm64" in run.stdout)
                record(checks, f"native linkage {name}", ["otool", "-L", artifact],
                       predicate=lambda run: dependencies(run.stdout) == DARWIN_LIBRARIES)
            check_rng_regression(checks, built, root / "rng-mutant")
            check_package(checks, built)
            record(checks, "imported pack drives the native core offline", [
                sys.executable, "tests/phase-01/check_pack_core.py",
                str(built / "headless-adapter"), str(built / "phase01-tools.tar"),
            ], predicate=lambda run: all(marker in run.stdout for marker in (
                "tampered manifest rejected before native creation",
                "imported manifest drove TRACE-01 at ticks 0–4 with sockets denied",
            )))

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
