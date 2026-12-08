"""Verify PH2-P07 field recovery and emit exact-revision JSON evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import struct
import sys
import tempfile

from verify_encounter import state_hash
from verify_quest import write_encounter_checkpoint
from verify_town import CASES, CORE, record, require, step, worker

CASE = "PH2-P07"


def write_v5_field_checkpoint(slots):
    """Construct the completed P06 route's field state in its original save format."""
    write_encounter_checkpoint(slots)
    payload = bytearray((slots / "encounter.checkpoint").read_bytes()[40:])
    # V5, Lantern Ford, Classic, seed 7, tick 33, trail x=3, seven draws,
    # four members, 16 coins, zero tonics, and keeper reward stage 2.
    struct.pack_into("<10I", payload, 0, 5, 2, 1, 7, 33, 7, 7, 4, 16, 0)
    payload += struct.pack("<I", 2)
    (slots / "legacy_field.checkpoint").write_bytes(b"CRYSTAL1" + hashlib.sha256(payload).digest() + payload)


def verify_field_suffix(adapter, root):
    segments = json.loads(CASES.read_text(encoding="utf-8"))["segments"]
    cross = [step(op, **args) for op, args, _ in segments["cross"]]
    expected_cross = [row[2] for row in segments["cross"]]
    expected_field = segments["quest"][-1][2]
    ok = {"code": "ok", "events": []}
    rejected = {"code": "invalid_checkpoint", "events": []}
    traces = []

    for delay_ms in (0, 10):
        directory = root / str(delay_ms)
        slots = directory / "lantern-ford-v1"
        write_v5_field_checkpoint(slots)
        start = worker(adapter, directory, [
            step("import", source="lantern-ford-source@1"), step("network", mode="denied"),
            step("restore", slot="legacy_field"), cross[1],
            step("save", slot="field"), step("save", slot="field_control"),
            *cross, step("save", slot="continuous"),
            step("restore", slot="field", source="truncated_copy"), cross[1],
            step("save", slot="after_truncate"), step("save", slot="field", fault="before_replace"),
        ], delay_ms=delay_ms)
        require(start[2:4], [ok, expected_field], "legacy V5 field state")
        require(start[6:8], expected_cross, "uninterrupted crossing")
        require(start[9:11], [rejected, expected_cross[-1]], "truncated restore leaves crossed state")
        require(start[12]["code"], "interrupted", "staged replacement interruption")
        before = state_hash(slots, "field")
        after = state_hash(slots, "continuous")
        require(before, state_hash(slots, "field_control"), "interruption and fault preserve committed field")
        require(after, state_hash(slots, "after_truncate"), "truncation preserves full live state")

        resumed = worker(adapter, directory, [
            step("restore", slot="field"), cross[1], *cross,
            step("save", slot="resumed"),
            step("save", slot="field"),  # Promote the original field bytes to previous-good.
        ], offline=True, delay_ms=10 - delay_ms)
        require(resumed[:4], [ok, expected_field, *expected_cross], "fresh-process crossing suffix")
        require(after, state_hash(slots, "resumed"), "uninterrupted and restored full-state hashes")
        require((slots / "field.previous").read_bytes(), (slots / "field_control.checkpoint").read_bytes(),
                "previous-good field state")

        # A completed crossing can also be loaded. The terminal tile emits no
        # second crossing when the same south intent is repeated.
        completed = worker(adapter, directory, [
            step("restore", slot="field"), cross[1], cross[0], step("save", slot="terminal"),
        ], offline=True)
        require(completed[:3], [ok, expected_cross[-1], {"code": "blocked", "events": []}],
                "persisted crossing and rejected repeat")
        require(state_hash(slots, "terminal"), after, "repeat crossing preserves canonical state")

        (slots / "field.checkpoint").write_bytes(b"corrupt")
        recovered = worker(adapter, directory, [
            step("restore", slot="field"), cross[1], *cross, step("save", slot="recovered"),
        ], offline=True)
        require(recovered[:4], [ok, expected_field, *expected_cross], "backup recovery and crossing suffix")
        require(after, state_hash(slots, "recovered"), "backup crossing full-state hash")
        traces.append((before, start[6:8], after))

    require(traces[0], traces[1], "crossing state and events at 0 and 10 ms pacing")
    print("V5 field migration and V6 uninterrupted, restored and recovered crossing suffixes matched")
    print("Truncation, interrupted replacement, terminal restore and 0/10 ms pacing passed")


def check_restore_rng(checks, built, mutant):
    mutant.mkdir()
    for name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(built / name, mutant)
    source = CORE.read_text(encoding="utf-8")
    commit = "    core->party = party;"
    if source.count(commit) != 1:
        raise RuntimeError("could not locate the field restore commit for fault injection")
    modified = mutant / "crystal_field_rng_reset.c"
    modified.write_text(source.replace(commit,
        "    if (party.place == CRYSTAL_LANTERN_TRAIL_END_V1) {\n        party.rng_draws = 0;\n    }\n"
        + commit), encoding="utf-8")
    suffix, shared = (".dylib", "-dynamiclib") if sys.platform == "darwin" else (".so", "-shared")
    record(checks, "build native field restore RNG reset", [
        "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
        str(mutant / ("libcrystal_core" + suffix)), str(modified),
    ])
    command = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]
    record(checks, "restored field RNG regression is detected", command + [str(mutant / "party-adapter")],
           expected_exit=1, predicate=lambda run: (
               run.stderr.startswith(f"{CASE}: run 1: step 70 (inspect):") and '"rng":0' in run.stderr
           ))
    record(checks, "intact field restore preserves RNG", command + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--field-adapter", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="crystal-verify-field-") as directory:
        root = Path(directory)
        if args.field_adapter is not None:
            verify_field_suffix(args.field_adapter, root)
            return 0

        checks = []
        evidence = {"schema": 1, "issue": 62, "scenarios": [CASE], "checks": checks,
                    "platform": platform.platform(), "architecture": platform.machine(),
                    "python": sys.version.split()[0], "fixture": "Original Lantern Ford v1 / Classic@1",
                    "coverage_limits": ["native field saves and POSIX fault checks",
                                        "desktop and browser acceptance follow separately"]}
        try:
            evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
            evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
            record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
                   predicate=lambda run: not run.stdout)
            built = root / "native"
            record(checks, "native opening slice through the field crossing", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}", "phase02-field-check",
            ], predicate=lambda run: all(f"PH2-P{number:02}: adapter passed" in run.stdout
                                        for number in range(3, 8)))
            record(checks, "field save migration, replay and failure recovery", [
                sys.executable, str(Path(__file__).resolve()), "--field-adapter", str(built / "party-adapter"),
            ], predicate=lambda run: "terminal restore and 0/10 ms pacing passed" in run.stdout)
            check_restore_rng(checks, built, root / "mutant")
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
