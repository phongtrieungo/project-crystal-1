"""Verify PH2-P03 at one clean revision and emit JSON evidence."""
import json
from pathlib import Path
import platform
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase-01"))
from verification import ROOT, record

CASE = "PH2-P03"
CORE = ROOT / "core/src/crystal_core.c"


def check_restore_order(checks, built, mutant):
    mutant.mkdir()
    for name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(built / name, mutant)
    source = CORE.read_text(encoding="utf-8")
    commit = "    core->party = party;"
    if source.count(commit) != 1:
        raise RuntimeError("could not locate the party checkpoint commit for order fault injection")
    modified = mutant / "crystal_restore_with_reordered_party.c"
    modified.write_text(source.replace(commit, """\
    CrystalPartyMember first = party.members[0];
    party.members[0] = party.members[1];
    party.members[1] = first;
""" + commit), encoding="utf-8")
    suffix = ".dylib" if sys.platform == "darwin" else ".so"
    shared = "-dynamiclib" if sys.platform == "darwin" else "-shared"
    record(checks, "build native restore with swapped party slots", [
        "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
        str(mutant / ("libcrystal_core" + suffix)), str(modified),
    ])
    oracle = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]
    record(checks, "restored slot reorder is detected", oracle + [str(mutant / "party-adapter")],
           expected_exit=1, predicate=lambda run: (
               run.stderr.startswith(f"{CASE}: run 1: step 12 (inspect):")
               and 'received {"code":"ok","events":[],"state":{"party":[["Neri","spark"' in run.stderr
           ))
    record(checks, "unmodified restore retains slot order", oracle + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def main():
    checks = []
    evidence = {
        "schema": 1,
        "issue": 58,
        "scenarios": [CASE],
        "fixture": "Original Lantern Ford v1 / Classic@1 with literal lantern-ford-source@1",
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "architecture": platform.machine(),
        "checks": checks,
        "coverage_limits": ["native party ABI and local POSIX saves",
                            "socket denial in the integration worker",
                            "town, combat, frontend and private parity are outside scope"],
    }
    try:
        evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
        with tempfile.TemporaryDirectory(prefix="crystal-verify-party-") as directory:
            root = Path(directory)
            built = root / "native"
            record(checks, "native party ABI, checkpoint compatibility and scoped oracle", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}", "phase02-party-check",
            ], predicate=lambda run: all(marker in run.stdout for marker in (
                "public party ABI, failed restore atomicity and Corridor v1 compatibility passed",
                f"{CASE}: adapter passed",
            )))
            check_restore_order(checks, built, root / "mutant")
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
