"""A03-S03 · render the river mouth in isolation and check the presentation contract."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from art.terrain import water
from tools.build_tideway import PIN


def require(ok, message):
    if not ok:
        raise ValueError(message)


def eligibility(grid):
    return {(x, y, nx, ny) for y, row in enumerate(grid) for x, mark in enumerate(row)
            if mark == "~" for nx, ny in ((x+1,y), (x-1,y), (x,y+1), (x,y-1))
            if 0 <= nx < len(row) and 0 <= ny < len(grid) and grid[ny][nx] == "L"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    editor = parser.parse_args().godot.resolve()
    require(subprocess.check_output([editor, "--version"], text=True).strip() == PIN, PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-water-")).resolve()
    require(ROOT not in work.parents, "use TMPDIR outside Git")
    print(work)
    for path in (Path(__file__).with_name("water_trial.gd"), Path(__file__).with_name("water-grid.json"),
                 ROOT / "art/terrain/water.gdshader"):
        shutil.copy2(path, work)
    (work / "project.godot").write_text("config_version=5\n")
    expected = json.loads((work / "water-grid.json").read_text())
    require(eligibility(expected) == {(10,9,11,9), (12,9,11,9), (11,10,11,9)}, "fixture drift")
    delta = water.delta()
    for y, row in enumerate(expected):
        for x, mark in enumerate(row):
            mask = delta[((32*y+16)*water.WIDTH+32*x+16)*4+3]
            require(bool(mask) == (mark == "~"), f"water disagrees with fixture at {(x,y)}")
    for name, pixels in (("delta", delta), ("currents", water.currents())):
        (work / (name+".rgba")).write_bytes(pixels)
        print(name, sha256(pixels).hexdigest())
    run = subprocess.run([editor, "--path", work, "--rendering-method", "gl_compatibility",
                          "--audio-driver", "Dummy", "--resolution", "832x544",
                          "--script", "water_trial.gd"], cwd=work, timeout=90,
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (work / "run.log").write_text(run.stdout)
    samples = {"full": [], "low": []}
    for line in run.stdout.splitlines():
        if line.startswith("intervals "):
            _, label, data = line.split(" ", 2)
            samples[label].extend(json.loads(data))
        else:
            print(line)
    require(run.returncode == 0 and "ERROR:" not in run.stdout
            and "A03-S03 observations complete" in run.stdout, "Godot failed")
    for label, intervals in samples.items():
        require(len(intervals) == 256 and min(intervals) > 0, "missing timings")
        ordered = sorted(intervals)
        print(label, "p50/p95/p99/max ms", [ordered[ceil(p*len(ordered))-1]/1000
                                             for p in (.5,.95,.99,1)])
        actual = json.loads((work / (label+".json")).read_text())
        require(actual == expected and eligibility(actual) == eligibility(expected), "changed landing")
        frames = [sha256((work / f"{label}-{i:02d}.png").read_bytes()).digest() for i in range(32)]
        require(len(set(frames)) == (8 if label == "low" else 16), "wrong cadence")
        reference = [frames[(i//4)*4] if label == "low" else frames[i%16] for i in range(32)]
        require(frames == reference, "uneven holds or cycle mismatch")
        print(label, "cycle", sha256(b"".join(frames)).hexdigest())
    print("A03-S03 passed")


if __name__ == "__main__":
    main()
