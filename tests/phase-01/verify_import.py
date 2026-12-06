"""Run the #33 machine-verifiable definition of done and emit JSON evidence."""
import io
import json
from pathlib import Path
import platform
import shutil
import sys
import tarfile
import tempfile

from verification import DARWIN_LIBRARIES, dependencies, record


def write_boolean_schema_archive(source, destination):
    with tarfile.open(source, "r") as archive, tarfile.open(destination, "w") as mutated:
        for entry in archive.getmembers():
            with archive.extractfile(entry) as stream:
                data = stream.read()
            if entry.name == "manifest.json":
                manifest = json.loads(data)
                manifest["schema"] = True
                data = json.dumps(manifest).encode("utf-8")
                entry.size = len(data)
            mutated.addfile(entry, io.BytesIO(data))


def main():
    checks = []
    evidence = {
        "schema": 1, "issue": 33, "scenarios": ["ABI-01", "TRACE-01", "SAVE-01", "SAVE-02",
                                             "SAVE-03", "IMPORT-01"],
        "fixture": "original synthetic crystal-test-pack-v1", "platform": platform.platform(),
        "architecture": platform.machine(), "python": sys.version.split()[0], "checks": checks,
        "coverage_limits": ["private supported-revision acceptance blocked",
                            "socket-disabled CLI, not a host network isolation test",
                            "integrated pack-to-core phase acceptance belongs to #34"],
    }
    try:
        evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
        with tempfile.TemporaryDirectory(prefix="crystal-verify-import-") as temp:
            out = Path(temp)
            record(checks, "fresh native build, oracle and public archive", [
                "make", f"BUILD_DIR={out}", "CC=cc", f"PYTHON={sys.executable}",
                "phase01-check", "phase01-package",
            ], predicate=lambda run: all(
                f"{case} adapter passed" in run.stdout for case in evidence["scenarios"]
            ))
            archive = out / "phase01-tools.tar"
            package_check = [sys.executable, "tests/phase-01/check_import.py"]
            blocked = out / "unapproved-tools.tar"
            shutil.copyfile(archive, blocked)
            # Add an original test marker to prove the audit rejects unlisted members.
            unexpected = tarfile.TarInfo("test-only-unlisted.fixture")
            data = b"unlisted test marker"
            unexpected.size = len(data)
            with tarfile.open(blocked, "a") as package:
                package.addfile(unexpected, io.BytesIO(data))
            record(checks, "unlisted archive member is rejected", [*package_check, str(blocked)],
                   expected_exit=1, predicate=lambda run: run.stderr.strip() ==
                   "package allowlist mismatch: unexpected=['test-only-unlisted.fixture'], missing=[]")
            invalid_schema = out / "boolean-schema.tar"
            write_boolean_schema_archive(archive, invalid_schema)
            record(checks, "boolean archive schema is rejected", [*package_check, str(invalid_schema)],
                   expected_exit=1,
                   predicate=lambda run: run.stderr.strip() == "public archive schema must be integer 1")
            record(checks, "clean archive, offline load and immutability", [*package_check, str(archive)],
                   predicate=lambda run: all(message in run.stdout for message in (
                       "manifest and cleared allowlist match all archive bytes",
                       "cleared manifest loaded offline", "invalid persisted manifest was rejected",
                   )))
            record(checks, "native core linkage", ["otool", "-L", str(out / "libcrystal_core.dylib")],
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
