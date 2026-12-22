"""GW-05 interrupted animation probe using the public Windward training trace."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests/phase-03")]
from art.roles import walk
from verify_training import training_trace, require

PIN = "4.6.1.stable.official.14d19694e"


def replay(editor, project, speed, events, inject):
    (project / "events.json").write_text(json.dumps(events))
    result = project / "result.json"
    result.unlink(missing_ok=True)
    cmd = [editor, "--headless", "--path", project, "--script", "motion.gd",
           "--quit-after", "120", "--", str(speed)]
    if inject:
        cmd.append("--drop-last")
    run = subprocess.run(cmd, text=True, capture_output=True, timeout=30)
    require(run.returncode == 0 and "ERROR:" not in run.stderr and result.exists(),
            run.stdout + run.stderr)
    elapsed, playing, x, y, shown = json.loads(result.read_text())
    require(elapsed == 80 * speed and not playing, f"interrupt failed at {elapsed} ms")
    require((x, y) == (0, 0), "action pivot drift")
    if shown != events:
        raise SystemExit(f"GW-05 {speed}x interrupted events: expected {events}, got {shown}")


def verify(editor, project, inject):
    require(subprocess.check_output([editor, "--version"], text=True).strip() == PIN, PIN)
    (project / "project.godot").write_text("config_version=5\n")
    shutil.copy2(Path(__file__).with_name("motion.gd"), project)
    adapter = project / "native/campaign-adapter"
    subprocess.run(["make", "-s", f"BUILD_DIR={adapter.parent}", adapter], cwd=ROOT, check=True)
    spec = json.loads((ROOT / "specs/phase-03/cases.json").read_text())
    steps = [{"op": op, "args": args} for segment in spec["cases"]["PH3-C02"]
             for op, args, *_ in spec["segments"][segment]]
    for profile, name in enumerate(("Classic@1", "Enhanced@1"), 1):
        steps[0]["args"]["profile"] = name
        hashes, batches = training_trace(profile)
        for speed in (1, 2):
            run = subprocess.run([adapter, "--trace"], text=True, capture_output=True,
                                 input=json.dumps({"version": 1, "steps": steps}), timeout=30)
            require(run.returncode == 0, run.stderr)
            rows = json.loads(run.stdout)
            require([row["sha256"] for row in rows] == hashes, f"{name} native state drift")
            require([row["semantic"] for row in rows] == batches, f"{name} native event drift")
            cues = [event for row in rows for event in row["semantic"] if event[1] >= 6]
            replay(editor, project, speed, cues, inject)
            print(name, f"{speed}x", cues, hashes[-1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--drop-last", action="store_true")
    args = parser.parse_args()
    for role in walk.roster.ROLES:
        for promoted in (False, True):
            for col in range(8):
                east = walk.pose(role, promoted, "east", col).rows
                west = walk.pose(role, promoted, "west", col).rows
                require(west == [row[::-1] for row in east], f"mirror {role} {promoted} {col}")
    with tempfile.TemporaryDirectory(prefix="gw05-") as tmp:
        verify(args.godot.resolve(), Path(tmp), args.drop_last)
