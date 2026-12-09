"""Verify PH2-P09 Enhanced targeting and emit exact-revision JSON evidence."""
import argparse
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from verify_encounter import state_hash
from verify_town import CASES, CORE, record, require, step

CASE = "PH2-P09"


def run_worker(adapter, directory, steps, offline=False, delay_ms=0, profile="Classic@1"):
    argv = [sys.executable, str(adapter), "--worker", str(directory),
            "--tick-delay-ms", str(delay_ms), "--profile", profile]
    if offline:
        argv.append("--offline")
    run = subprocess.run(argv, input=json.dumps({"version": 1, "steps": steps}),
                         capture_output=True, text=True, timeout=30)
    if run.returncode:
        raise RuntimeError(f"worker exited {run.returncode}: {run.stderr.strip()}")
    return json.loads(run.stdout)


def verify_targeting_isolation(adapter, root):
    segments = json.loads(CASES.read_text(encoding="utf-8"))["segments"]
    expected_classic_hit = segments["targeting_classic"][0][2]
    expected_classic_restored = segments["targeting_classic"][-1][2]
    expected_enhanced_hit = segments["targeting_enhanced"][0][2]
    expected_enhanced_restored = segments["targeting_enhanced"][-1][2]
    ok = {"code": "ok", "events": []}
    mismatch = {"code": "incompatible_profile", "events": []}
    hashes = []

    for delay_ms in (0, 10):
        directory = root / str(delay_ms)
        slots = directory / "lantern-ford-v1"
        classic = run_worker(adapter, directory, [
            step("reset", seed=7, profile="Classic@1"),
            step("import", source="lantern-ford-source@1"),
            step("network", mode="denied"),
            step("load", pack="lantern-ford@1", entry="fallen_target"),
            step("attack", actor="Ira", target="reed_moth"),
            step("save", slot="classic_targeting"),
        ], delay_ms=delay_ms, profile="Classic@1")
        require(classic[4], expected_classic_hit, "Classic@1 fallen-target miss")

        enhanced = run_worker(adapter, directory, [
            step("reset", seed=7, profile="Enhanced@1"),
            step("network", mode="denied"),
            step("load", pack="lantern-ford@1", entry="fallen_target"),
            step("attack", actor="Ira", target="reed_moth"),
            step("save", slot="enhanced_targeting"),
        ], delay_ms=delay_ms, profile="Enhanced@1")
        require(enhanced[3], expected_enhanced_hit, "Enhanced@1 single redirect and hit")

        # Cross-profile restore must fail with incompatible_profile and leave state intact.
        classic_resume = run_worker(adapter, directory, [
            step("restore", slot="classic_targeting"),
            step("inspect", groups=["profile", "battle", "rng"]),
            step("restore", slot="enhanced_targeting"),
            step("inspect", groups=["profile", "battle", "rng"]),
            step("save", slot="classic_after_reject"),
        ], offline=True, delay_ms=10 - delay_ms, profile="Classic@1")
        require(classic_resume[:4], [ok, expected_classic_restored, mismatch, expected_classic_restored],
                "Classic@1 restore and Enhanced@1 cross-profile rejection")

        enhanced_resume = run_worker(adapter, directory, [
            step("restore", slot="enhanced_targeting"),
            step("inspect", groups=["profile", "battle", "rng"]),
            step("restore", slot="classic_targeting"),
            step("inspect", groups=["profile", "battle", "rng"]),
            step("save", slot="enhanced_after_reject"),
        ], offline=True, delay_ms=10 - delay_ms, profile="Enhanced@1")
        require(enhanced_resume[:4], [ok, expected_enhanced_restored, mismatch, expected_enhanced_restored],
                "Enhanced@1 restore and Classic@1 cross-profile rejection")

        c_hash = state_hash(slots, "classic_targeting")
        e_hash = state_hash(slots, "enhanced_targeting")
        require(state_hash(slots, "classic_after_reject"), c_hash, "rejected Enhanced@1 restore preserves Classic@1")
        require(state_hash(slots, "enhanced_after_reject"), e_hash, "rejected Classic@1 restore preserves Enhanced@1")
        if c_hash == e_hash:
            raise RuntimeError("Classic@1 and Enhanced@1 canonical state hashes must differ")
        hashes.append((c_hash, e_hash))

    require(hashes[0], hashes[1], "targeting state hashes at 0 and 10 ms pacing")
    print("Classic@1 and Enhanced@1 targeting, cross-profile rejection and 0/10 ms pacing passed")


def check_targeting_faults(checks, built, root):
    source = CORE.read_text(encoding="utf-8")
    guard = "if (core->profile == CRYSTAL_ENHANCED_V1) {"
    if source.count(guard) != 1:
        raise RuntimeError("could not locate the Enhanced@1 redirect guard for fault injection")
    suffix, shared = (".dylib", "-dynamiclib") if sys.platform == "darwin" else (".so", "-shared")
    command = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]

    for name, replacement, label, expected_step in (
        ("classic_redirect", "if (1) {", "Classic@1 redirecting is detected", "step 6 (attack):"),
        ("enhanced_miss", "if (0) {", "Enhanced@1 hitting fallen target is detected", "step 17 (attack):"),
    ):
        mutant = root / name
        mutant.mkdir(parents=True)
        for file_name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
            shutil.copy2(built / file_name, mutant)
        modified = mutant / f"crystal_{name}.c"
        modified.write_text(source.replace(guard, replacement, 1), encoding="utf-8")
        record(checks, f"build native {name} mutant", [
            "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
            str(mutant / ("libcrystal_core" + suffix)), str(modified),
        ])
        record(checks, label, command + [str(mutant / "party-adapter")],
               expected_exit=1, predicate=lambda run, step_text=expected_step: (
                   run.stderr.startswith(f"{CASE}: run 1: {step_text}")
               ))

    record(checks, "intact targeting pair passes PH2-P09", command + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targeting-adapter", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="crystal-verify-targeting-") as directory:
        root = Path(directory)
        if args.targeting_adapter is not None:
            verify_targeting_isolation(args.targeting_adapter, root)
            return 0

        checks = []
        evidence = {"schema": 1, "issue": 64, "scenarios": [CASE], "checks": checks,
                    "platform": platform.platform(), "architecture": platform.machine(),
                    "python": sys.version.split()[0],
                    "fixture": "Original Lantern Ford v1 fallen_target / Classic@1 vs Enhanced@1",
                    "coverage_limits": ["synthetic Lantern Ford v1 profile comparison and V7 save isolation",
                                        "private upstream Classic parity requires a separate ROM observation"]}
        try:
            evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
            evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
            record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
                   predicate=lambda run: not run.stdout)
            built = root / "native"
            record(checks, "native opening slice through PH2-P09 targeting", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}", "phase02-targeting-check",
            ], predicate=lambda run: (
                all(f"PH2-P{number:02}: adapter passed" in run.stdout for number in range(3, 8))
                and f"{CASE}: adapter passed" in run.stdout
            ))
            record(checks, "profile isolation, cross-profile rejection and pacing", [
                sys.executable, str(Path(__file__).resolve()), "--targeting-adapter", str(built / "party-adapter"),
            ], predicate=lambda run: "cross-profile rejection and 0/10 ms pacing passed" in run.stdout)
            check_targeting_faults(checks, built, root / "mutants")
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
