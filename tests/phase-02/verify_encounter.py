"""Verify seeded PH2-P05 encounters and emit exact-revision JSON evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import struct
import sys
import tempfile

from verify_town import CASES, CORE, ROOT, record, require, step, worker, write_legacy_slot

CASE = "PH2-P05"


def write_town_checkpoint(slots):
    """Construct an original P04 V3 checkpoint after equipping and leaving the shop."""
    write_legacy_slot(slots)
    payload = bytearray((slots / "camp.checkpoint").read_bytes()[40:])
    # V3, Lantern Ford, Classic, seed 7, tick 8, keeper tile, zero draws, four
    # members, four coins and one tonic. The equipment tail puts a blade in slot 0.
    struct.pack_into("<10I", payload, 0, 3, 2, 1, 7, 8, 2, 0, 4, 4, 1)
    payload += struct.pack("<7I", 0, 0, 0, 1, 0, 0, 0)
    (slots / "town.checkpoint").write_bytes(b"CRYSTAL1" + hashlib.sha256(payload).digest() + payload)


def with_saves(rows, offset=0, prefix="tick"):
    return [command for index, (op, args, _) in enumerate(rows, offset)
            for command in (step(op, **args), step("save", slot=f"{prefix}{index}"))]


def state_hash(slots, name):
    payload = (slots / f"{name}.checkpoint").read_bytes()[40:]
    require((len(payload), payload[0]), (300, 7), "current canonical payload")
    return hashlib.sha256(payload).hexdigest()


def verify_trace(adapter, root):
    rows = json.loads(CASES.read_text(encoding="utf-8"))["segments"]["encounter"]
    expected = [row[2] for row in rows]
    after_cast = next(index for index, row in enumerate(rows) if row[0] == "cast") + 1
    after_wisp_failure = len(rows) - 2
    traces = []
    for attempt in range(2):
        directory = root / str(attempt)
        slots = directory / "lantern-ford-v1"
        write_town_checkpoint(slots)
        output = worker(adapter, directory, [
            step("import", source="lantern-ford-source@1"), step("network", mode="denied"),
            step("restore", slot="town"), *with_saves(rows),
        ])
        require(output[2]["code"], "ok", "P04 V3 disk restore")
        require(output[3::2], expected, "ordered encounter transcript")
        hashes = [state_hash(slots, f"tick{i}") for i in range(len(rows))]
        tick_at_entry = next(i for i, row in enumerate(rows) if row[0] == "attack")
        for rejected in (tick_at_entry, tick_at_entry + 1):
            require(hashes[rejected], hashes[rejected - 1], "rejected command canonical state")

        resumed = worker(adapter, directory, [
            step("restore", slot=f"tick{after_cast - 1}"),
            *with_saves(rows[after_cast:], offset=after_cast, prefix="resume"),
        ], offline=True)
        require(resumed[0]["code"], "ok", "fresh-process battle restore")
        require(resumed[1::2], expected[after_cast:], "restored seeded event suffix")
        require([state_hash(slots, f"resume{i}") for i in range(after_cast, len(rows))],
                hashes[after_cast:], "restored seeded state hashes")

        checks = worker(adapter, directory, [
            step("restore", slot=f"tick{after_wisp_failure - 1}"),
            step("cast", actor="Neri", target="wisp"),
            step("use_item", actor="Neri", item="tonic", target="Ira"),
            step("save", slot="rejected_resources"),
            step("flee", actor="Neri"), step("move", direction="east"),
            step("move", direction="west"), step("inspect", groups=["battle", "resources"]),
        ], offline=True)
        require([row["code"] for row in checks[:5]],
                ["ok", "no_charges", "item_unavailable", "ok", "ok"], "resource rejection")
        require(state_hash(slots, "rejected_resources"), hashes[after_wisp_failure - 1],
                "rejected resources preserve canonical state")
        require([row["events"] for row in checks[4:7]],
                [[{"fled": True}], [{"moved": "trail:2,0"}], [{"moved": "trail:1,0"}]],
                "cleared encounters stay cleared")
        require(checks[-1]["state"]["resources"]["coins"], 7, "mote reward persists once")
        traces.append(hashes)
    require(traces[0], traces[1], "independent seeded state hashes")
    print(f"{len(rows)} checkpoints matched across independent runs and restored suffix matched")
    print("V3 migration, rejected intent atomicity and persisted encounter clearing passed")


def check_rng_fault(checks, built, mutant):
    mutant.mkdir()
    for name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(built / name, mutant)
    source = CORE.read_text(encoding="utf-8")
    boundary = "if (find_battle_target(core, command->target) < 0) {"
    if source.count(boundary) != 1:
        raise RuntimeError("could not locate invalid-target rejection for fault injection")
    modified = mutant / "crystal_rejected_target_draw.c"
    modified.write_text(source.replace(boundary, boundary + "\n            ++core->party.rng_draws;"),
                        encoding="utf-8")
    suffix, shared = (".dylib", "-dynamiclib") if sys.platform == "darwin" else (".so", "-shared")
    record(checks, "build native invalid-target RNG regression", [
        "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
        str(mutant / ("libcrystal_core" + suffix)), str(modified),
    ])
    command = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]
    record(checks, "invalid target RNG regression is detected", command + [str(mutant / "party-adapter")],
           expected_exit=1, predicate=lambda run: (
               run.stderr.startswith(f"{CASE}: run 1: step 32 (inspect):") and '"rng":1' in run.stderr
           ))
    record(checks, "unmodified rejection preserves RNG", command + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-adapter", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="crystal-verify-encounter-") as directory:
        root = Path(directory)
        if args.trace_adapter is not None:
            verify_trace(args.trace_adapter, root)
            return 0

        checks = []
        evidence = {"schema": 1, "issue": 60, "scenarios": [CASE], "checks": checks,
                    "platform": platform.platform(), "architecture": platform.machine(),
                    "python": sys.version.split()[0], "fixture": "Original Lantern Ford v1 / Classic@1",
                    "coverage_limits": ["native original fixture and local checkpoints",
                                        "quest, Enhanced targeting, frontend and private parity follow separately"]}
        try:
            evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
            evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
            record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
                   predicate=lambda run: not run.stdout)
            built = root / "native"
            record(checks, "native party, town and seeded encounter contracts", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}", "phase02-encounter-check",
            ], predicate=lambda run: all(f"{case}: adapter passed" in run.stdout
                                        for case in ("PH2-P03", "PH2-P04", CASE)))
            record(checks, "seeded trace, compatible saves and restored battle suffix", [
                sys.executable, str(Path(__file__).resolve()), "--trace-adapter", str(built / "party-adapter"),
            ], predicate=lambda run: "persisted encounter clearing passed" in run.stdout)
            check_rng_fault(checks, built, root / "mutant")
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
