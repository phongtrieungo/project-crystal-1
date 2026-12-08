"""Verify PH2-P04 and capture exact-revision JSON evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase-01"))
from verification import ROOT, record

CASE = "PH2-P04"
CASES = ROOT / "specs/phase-02/cases.json"
CORE = ROOT / "core/src/crystal_core.c"


def step(op, **args):
    return {"op": op, "args": args}


def write_legacy_slot(directory):
    """Write the documented P03 payload and envelope independently of the writer."""
    payload = struct.pack("<10I", 2, 2, 1, 7, 1, 1, 0, 4, 10, 1)
    party = [(b"Ira", 1, 12, 4, 0), (b"Neri", 2, 8, 2, 1),
             (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)]
    payload += b"".join(struct.pack("<32s4I", *member) for member in party)
    directory.mkdir(parents=True)
    (directory / "camp.checkpoint").write_bytes(b"CRYSTAL1" + hashlib.sha256(payload).digest() + payload)


def worker(adapter, directory, steps, *, offline=False, delay_ms=0):
    argv = [str(adapter), "--worker", str(directory)]
    if offline:
        argv.append("--offline")
    if delay_ms:
        argv.extend(("--tick-delay-ms", str(delay_ms)))
    result = subprocess.run(argv, input=json.dumps({"version": 1, "steps": steps}),
                            capture_output=True, text=True, timeout=30, check=True)
    return json.loads(result.stdout)


def require(actual, expected, description):
    if actual != expected:
        raise RuntimeError(f"{description}: expected {expected!r}, received {actual!r}")


def check_persistence(adapter, root):
    contract = json.loads(CASES.read_text(encoding="utf-8"))
    town = contract["segments"]["town"]
    captures = {0: "before_wall", 1: "after_wall", 5: "before_keeper", 6: "after_keeper",
                7: "before_purchase", 8: "after_purchase"}
    replays = []
    for attempt in range(2):
        directory = root / str(attempt)
        slots = directory / "lantern-ford-v1"
        write_legacy_slot(slots)
        steps = [step("import", source="lantern-ford-source@1"), step("network", mode="denied"),
                 step("restore", slot="camp"),
                 step("inspect", groups=["party", "resources", "place", "rng", "profile"])]
        town_offsets = []
        for index, (op, args, _) in enumerate(town[:-1]):  # Save inside the open shop.
            if index in captures:
                steps.append(step("save", slot=captures[index]))
            town_offsets.append(len(steps))
            steps.append(step(op, **args))
        steps.append(step("save", slot="camp"))  # The committed V2 becomes the previous-good slot.
        output = worker(adapter, directory, steps)
        require(output[2], {"code": "ok", "events": []}, "P03 V2 disk restore")
        require(output[3], contract["segments"]["party"][-1][2], "migrated party snapshot")
        require([output[i] for i in town_offsets], [row[2] for row in town[:-1]], "town transcript")

        def checkpoint(name):
            return (slots / f"{name}.checkpoint").read_bytes()

        for before, after in (("before_wall", "after_wall"), ("before_keeper", "after_keeper"),
                              ("before_purchase", "after_purchase")):
            require(checkpoint(before), checkpoint(after), f"rejected command changed canonical state ({before})")
        saved = checkpoint("camp")
        require((len(saved), struct.unpack_from("<I", saved, 40)[0]), (328, 6), "current envelope format")
        require((slots / "camp.previous").read_bytes()[40:44], struct.pack("<I", 2), "V2 previous-good slot")

        restored = worker(adapter, directory, [
            step("restore", slot="camp"), step("inspect", groups=["resources"]),
            step("buy", item="reed_blade"), step("equip", actor="Ira", item="reed_blade"),
            step("save", slot="restored"), step("move", direction="west"),
            step("buy", item="reed_blade"),
        ], offline=True)
        require(restored[1], town[-2][2], "fresh-process equipment and inventory restore")
        require([row["code"] for row in restored],
                ["ok", "ok", "insufficient_funds", "item_unavailable", "ok", "ok", "unreachable"],
                "restored shop context and duplicate or unreachable transactions")
        require(checkpoint("restored"), saved, "fresh-process town canonical replay")

        (slots / "camp.checkpoint").write_bytes(b"corrupt")
        backup = worker(adapter, directory, [
            step("restore", slot="camp"),
            step("inspect", groups=["party", "resources", "place", "rng", "profile"]),
        ], offline=True)
        require(backup[1], contract["segments"]["party"][-1][2], "previous-good V2 disk recovery")
        replays.append(saved)
    require(replays[0], replays[1], "independent process checkpoint bytes")
    print("V2 migration, rejected-command atomicity, town replay and previous-good recovery passed")


def check_purchase_regression(checks, built, mutant):
    mutant.mkdir()
    for name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(built / name, mutant)
    source = CORE.read_text(encoding="utf-8")
    rejection = "            return CRYSTAL_INSUFFICIENT_FUNDS;"
    if source.count(rejection) != 1:
        raise RuntimeError("could not locate the purchase rejection for fault injection")
    modified = mutant / "crystal_rejected_purchase_charges_coin.c"
    modified.write_text(source.replace(rejection, "            --core->party.coins;\n" + rejection),
                        encoding="utf-8")
    suffix, shared = (".dylib", "-dynamiclib") if sys.platform == "darwin" else (".so", "-shared")
    record(checks, "build native rejected purchase coin deduction", [
        "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
        str(mutant / ("libcrystal_core" + suffix)), str(modified),
    ])
    command = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]
    record(checks, "reject a balance mutation on failed purchase", command + [str(mutant / "party-adapter")],
           expected_exit=1, predicate=lambda run: (
               run.stderr.startswith(f"{CASE}: run 1: step 21 (inspect):") and '"coins":9' in run.stderr
           ))
    record(checks, "unmodified purchase rejection preserves balance", command + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--persistence-adapter", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.persistence_adapter is not None:
        with tempfile.TemporaryDirectory(prefix="crystal-town-persistence-") as directory:
            check_persistence(args.persistence_adapter, Path(directory))
        return 0

    checks = []
    evidence = {"schema": 1, "issue": 59, "scenarios": [CASE],
                "fixture": "Original Lantern Ford v1 / Classic@1", "platform": platform.platform(),
                "architecture": platform.machine(), "python": sys.version.split()[0], "checks": checks}
    try:
        evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        with tempfile.TemporaryDirectory(prefix="crystal-verify-town-") as directory:
            root = Path(directory)
            built = root / "native"
            record(checks, "native party and town contracts", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}", "phase02-town-check",
            ], predicate=lambda run: all(f"{case}: adapter passed" in run.stdout for case in ("PH2-P03", CASE)))
            record(checks, "V2 migration, atomic rejection and deterministic town restore", [
                sys.executable, str(Path(__file__).resolve()), "--persistence-adapter", str(built / "party-adapter"),
            ], predicate=lambda run: "town replay and previous-good recovery passed" in run.stdout)
            check_purchase_regression(checks, built, root / "mutant")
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
