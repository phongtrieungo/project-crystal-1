"""Verify PH2-P06 and emit exact-revision JSON evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import struct
import sys
import tempfile

from verify_encounter import state_hash, with_saves, write_town_checkpoint
from verify_town import CASES, CORE, record, require, step, worker

CASE = "PH2-P06"


def write_encounter_checkpoint(slots):
    """Build the pre-quest P05 V4 payload independently of the native writer."""
    write_town_checkpoint(slots)
    payload = bytearray((slots / "town.checkpoint").read_bytes()[40:])
    # V4, Lantern Ford, Classic, seed 7, tick 18, trail x=1, six draws,
    # four members, seven coins, zero tonics. Neri has spent the spell charge.
    struct.pack_into("<10I", payload, 0, 4, 2, 1, 7, 18, 5, 6, 4, 7, 0)
    struct.pack_into("<I", payload, 40 + 48 + 44, 0)
    # Both trail encounters cleared, Mote rewarded, no active battle.
    payload += struct.pack("<5I", 7, 0, 0, 0, 0)
    (slots / "encounter.checkpoint").write_bytes(b"CRYSTAL1" + hashlib.sha256(payload).digest() + payload)


def verify_progression(adapter, directory):
    slots = directory / "lantern-ford-v1"
    write_encounter_checkpoint(slots)
    rows = json.loads(CASES.read_text(encoding="utf-8"))["segments"]["quest"]
    locked = next(i for i, row in enumerate(rows) if row[2]["code"] == "crossing_locked")
    defeated = next(i for i, row in enumerate(rows) if {"guardian_defeated": True} in row[2]["events"])
    opened = next(i for i, row in enumerate(rows) if {"crossing_open": True} in row[2]["events"])
    prefix = [step("import", source="lantern-ford-source@1"), step("network", mode="denied"),
              step("restore", slot="encounter")]
    completed = worker(adapter, directory, [*prefix, *with_saves(rows)])
    expected = [row[2] for row in rows]
    require(completed[2]["code"], "ok", "P05 V4 disk restore")
    require(completed[3::2], expected, "ordered quest transcript")
    hashes = [state_hash(slots, f"tick{i}") for i in range(len(rows))]
    require(hashes[locked], hashes[locked - 1], "locked movement preserves full state")

    still_locked = worker(adapter, directory, [
        step("restore", slot=f"tick{defeated}"), step("move", direction="south"),
        step("move", direction="east"), step("move", direction="east"),
        step("move", direction="south"), step("inspect", groups=["flags", "resources"]),
    ], offline=True)
    require(still_locked[-2], expected[locked], "crossing before keeper remains locked")
    require(still_locked[-1]["state"], {
        "flags": {"guardian_defeated": True, "crossing_open": False, "quest_rewarded": False, "crossed": False},
        "resources": {"coins": 7, "items": {}, "equipment": {"Ira": "reed_blade"}},
    }, "guardian victory advances only the defeat flag")

    for index in (defeated, opened):
        resumed = worker(adapter, directory, [
            step("restore", slot=f"tick{index}"),
            *with_saves(rows[index + 1:], offset=index + 1, prefix=f"resume{index}_"),
        ], offline=True)
        require(resumed[0]["code"], "ok", "restore quest checkpoint in a fresh worker")
        require(resumed[1::2], expected[index + 1:], "restored quest event suffix")
        require([state_hash(slots, f"resume{index}_{i}") for i in range(index + 1, len(rows))],
                hashes[index + 1:], "restored quest state hashes")

    lookout = worker(adapter, directory, [
        step("restore", slot=f"tick{defeated}"), step("move", direction="south"),
        step("move", direction="north"), step("inspect", groups=["battle", "flags"]),
    ], offline=True)
    require(lookout[2]["events"], [{"moved": "lookout:0,0"}], "defeated guardian does not respawn")
    require(lookout[3]["state"]["battle"], None, "revisited lookout is peaceful")

    fled = worker(adapter, directory, [
        step("restore", slot=f"tick{defeated - 1}"), step("flee", actor="Ira"),
        step("flee", actor="Neri"), step("inspect", groups=["flags", "place"]),
        step("move", direction="north"),
    ], offline=True)
    require(fled[1]["events"], [{"fled": False}], "guardian first flee draw")
    require(fled[2]["events"], [{"fled": True}], "guardian second flee draw")
    require(fled[3]["state"], {"flags": expected[locked + 1]["state"]["flags"], "place": "trail:1,0"},
            "flee preserves the locked quest")
    require(fled[4], expected[defeated - 1], "guardian remains available after flee")
    print("V4 migration and V5 quest suffixes passed before and after reward")
    print("Locked crossing, guardian retreat, no respawn and one-time reward passed")


def check_duplicate_reward(checks, built, mutant):
    mutant.mkdir()
    for name in ("party-adapter", "checkpoint_store.py", "local_import.py"):
        shutil.copy2(built / name, mutant)
    source = CORE.read_text(encoding="utf-8")
    guard = "event.event.kind == CRYSTAL_DIALOGUE && core->quest_stage == QUEST_GUARDIAN_DEFEATED)"
    if source.count(guard) != 1:
        raise RuntimeError("could not locate the keeper reward guard for fault injection")
    modified = mutant / "crystal_duplicate_quest_reward.c"
    modified.write_text(source.replace(guard,
        "event.event.kind == CRYSTAL_DIALOGUE && core->quest_stage >= QUEST_GUARDIAN_DEFEATED)"),
        encoding="utf-8")
    suffix, shared = (".dylib", "-dynamiclib") if sys.platform == "darwin" else (".so", "-shared")
    record(checks, "build native duplicate keeper reward fault", [
        "cc", "-std=c99", "-fPIC", shared, "-Icore/include", "-o",
        str(mutant / ("libcrystal_core" + suffix)), str(modified),
    ])
    command = [sys.executable, "specs/phase-02/check.py", "--case", CASE, "--"]
    record(checks, "duplicate quest reward is detected", command + [str(mutant / "party-adapter")],
           expected_exit=1, predicate=lambda run: (
               run.stderr.startswith(f"{CASE}: run 1: step 56 (interact):")
               and '"coins_awarded":9' in run.stderr and '"crossing_open":true' in run.stderr
           ))
    record(checks, "unmodified keeper interaction grants the reward once",
           command + [str(built / "party-adapter")],
           predicate=lambda run: f"{CASE}: adapter passed" in run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quest-adapter", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="crystal-verify-quest-") as directory:
        root = Path(directory)
        if args.quest_adapter is not None:
            verify_progression(args.quest_adapter, root)
            return 0

        checks = []
        evidence = {"schema": 1, "issue": 61, "scenarios": [CASE], "checks": checks,
                    "platform": platform.platform(), "architecture": platform.machine(),
                    "python": sys.version.split()[0], "fixture": "Original Lantern Ford v1 / Classic@1",
                    "coverage_limits": ["native quest and local checkpoints",
                                        "field crossing completion and presentation follow separately"]}
        try:
            evidence["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
            evidence["compiler"] = record(checks, "compiler version", ["cc", "--version"]).splitlines()[0]
            record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
                   predicate=lambda run: not run.stdout)
            built = root / "native"
            record(checks, "native party, town, encounter and quest contracts", [
                "make", f"BUILD_DIR={built}", "CC=cc", f"PYTHON={sys.executable}", "phase02-quest-check",
            ], predicate=lambda run: all(f"{case}: adapter passed" in run.stdout
                                        for case in ("PH2-P03", "PH2-P04", "PH2-P05", CASE)))
            record(checks, "V4 migration and V5 quest stage replay", [
                sys.executable, str(Path(__file__).resolve()), "--quest-adapter", str(built / "party-adapter"),
            ], predicate=lambda run: "one-time reward passed" in run.stdout)
            check_duplicate_reward(checks, built, root / "mutant")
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
