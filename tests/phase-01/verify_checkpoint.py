"""Run the native #32 definition of done on macOS and emit JSON evidence."""
import json
from pathlib import Path
import platform
import shutil
import sys
import tempfile

from verification import DARWIN_LIBRARIES, ROOT, dependencies, record


def check_rng_regression(checks, good, mutant):
    mutant.mkdir()
    for name in ("headless-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(good / name, mutant)
    core = (ROOT / "core/src/crystal_core.c").read_text()
    apply = "    core->state = state;"
    if core.count(apply) != 1:
        raise RuntimeError("could not locate the checkpoint commit for RNG fault injection")
    source = mutant / "crystal_restore_with_reset_rng.c"
    source.write_text(core.replace(apply, "    state.rng = 0;\n" + apply, 1))
    record(checks, "build with deliberate restore RNG regression", [
        "cc", "-std=c99", "-Icore/include", "-dynamiclib", "-o",
        str(mutant / "libcrystal_core.dylib"), str(source),
    ])
    script = [sys.executable, "tests/phase-01/check_checkpoint.py"]
    record(checks, "restore RNG reset is detected", script + [str(mutant / "headless-adapter")],
           expected_exit=1, predicate=lambda run: run.stderr.startswith("SAVE-01 tick 3 state_hash:"))
    record(checks, "corrected restore and backup recovery", script + [str(good / "headless-adapter")],
           predicate=lambda run: all(marker in run.stdout for marker in (
               "restored primary matches TRACE-01 hashes at ticks 3 and 4",
               "corrupt committed primary recovered previous-good tick 1",
           )))


def main():
    checks = []
    evidence = {
        "schema": 1, "issue": 32, "checks": checks,
        "scenarios": ["ABI-01", "TRACE-01", "SAVE-01", "SAVE-02", "SAVE-03"],
        "fixture": "original synthetic corridor-v1 / classic@1",
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": sys.version.split()[0],
        "coverage_limits": ["local filesystem on macOS", "simulated write interruption",
                            "import and private evidence are outside this assignment"],
    }
    try:
        evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
        with tempfile.TemporaryDirectory(prefix="crystal-verify-checkpoint-") as temp:
            good = Path(temp) / "native"
            record(checks, "fresh native build and checkpoint scenarios", [
                "make", f"BUILD_DIR={good}", "CC=cc", f"PYTHON={sys.executable}", "phase01-check",
            ], predicate=lambda run: all(marker in run.stdout for marker in (
                "public C ABI client passed", "ABI-01 adapter passed", "TRACE-01 adapter passed",
                "SAVE-01 adapter passed", "SAVE-02 adapter passed", "SAVE-03 adapter passed",
                "restored primary matches TRACE-01 hashes at ticks 3 and 4",
                "corrupt committed primary recovered previous-good tick 1",
            )))
            check_rng_regression(checks, good, Path(temp) / "mutant")
            for name in ("libcrystal_core.dylib", "abi-client"):
                record(checks, f"native linkage for {name}", ["otool", "-L", str(good / name)],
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
