"""GW-07 graphical modal and separate public PH2-P04 purchase replay."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from verify_scene import ROOT, stage


def purchase(adapter, profile, item):
    segments = json.loads((ROOT / "specs/phase-02/cases.json").read_text())["segments"]
    town = segments["town"]
    index = next(i for i, row in enumerate(town) if row[:2] == ["buy", {"item": item}])
    route = segments["setup"] + segments["party"] + town[:index+2]
    steps = [{"op": op, "args": args} for op, args, _ in route]
    steps[0]["args"]["profile"] = profile
    run = subprocess.run([adapter], input=json.dumps({"version": 1, "steps": steps}),
                         capture_output=True, text=True, timeout=60, check=True)
    rows = json.loads(run.stdout)
    if rows[-4:] != [row[2] for row in town[index-2:index+2]]:
        raise SystemExit(f"{profile} purchase mismatch {rows[-4:]}")
    print(profile, "rejection preserved 10 coins, purchase left 4 and one reed blade")


def verify(godot, work, captures=None):
    game, run = stage(godot, work, "shop.gd")
    adapter = work / "native/party-adapter"
    subprocess.run(["make", "-s", f"BUILD_DIR={adapter.parent}", adapter], cwd=ROOT, check=True)
    for width, height, broken in [(640, 360, True), (640, 360, False), (1280, 720, False)]:
        capture = work / f"shop-{width}-{'bad' if broken else 'good'}.png"
        output = run(godot, "--path", game, "--resolution", f"{width}x{height}",
                     "--audio-driver", "Dummy", "--quit-after", "300", "--", capture,
                     "--broken" if broken else "--clean", expected=int(broken))
        lines = [line for line in output.splitlines() if line.startswith("GW-07 ")]
        print(*lines, sep="\n", flush=True)
        if len(lines) != 3 or not capture.exists():
            raise SystemExit("missing shop evidence")
        if captures:
            shutil.copy2(capture, captures)
        faults = json.loads(lines[-1].removeprefix("GW-07 faults "))
        expected = ["clipped price", "field moved", "local deduction", "field changed"]
        if faults != (expected * 2 if broken else []):
            raise SystemExit("unexpected fault list")
        for n, profile in enumerate(("Classic@1", "Enhanced@1"), 1):
            prefix = f"GW-07 ({width}.0, {height}.0) profile {n} intents "
            intents = json.loads(lines[n-1].removeprefix(prefix))
            if intents != ["reed_blade"]:
                raise SystemExit("unexpected purchase intent")
            if not broken:
                purchase(adapter, profile, intents[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--captures", type=Path, help="new comparison directory outside Git")
    args = parser.parse_args()
    if args.captures:
        if args.captures.resolve().is_relative_to(ROOT):
            parser.error("keep captures outside the checkout")
        args.captures.mkdir()
    with tempfile.TemporaryDirectory(prefix="gw07-") as tmp:
        verify(args.godot.resolve(), Path(tmp), args.captures)
