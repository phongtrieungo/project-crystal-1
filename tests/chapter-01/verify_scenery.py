"""CH01-04 · compare dressed maps with their tokens and count pixels scenery hides."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/godot-workflow"), str(ROOT)]
import verify_scene
from art.field import terrain

GROUPS = ("ford", "wood,road", "hall,shop,inn,west,east,vault", "upper,lower")
FAULTS = ("ford", "shop", "upper")  # One building, one furnished room and one cave.
WORLD = json.loads((ROOT / "specs/chapter-01/maps.json").read_text())["maps"]
WALK = set(".,=!")


def require(ok, message):
    if not ok:
        raise SystemExit(f"CH01-04: {message}")


def painted():
    """Every terrain cell keeps its token's material at the center, day and dusk alike."""
    tiles, layout = terrain.compose(WORLD)
    for key, rows in layout.items():
        grid = WORLD[key]["grid"]
        for y, row in enumerate(grid):
            for x, mark in enumerate(row):
                wet = tiles[rows[y+terrain.PAD][x+terrain.PAD]][4*(16*32+16)+3] > 0
                expected = mark in "~=" or (key, x, y) == ("ford", 15, 19)
                require(wet == expected, f"{key} terrain differs at {(x, y)}")
    require(terrain.compose(WORLD) == (tiles, layout), "terrain is not repeatable")
    print(len(tiles), "terrain tiles match the grids")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--captures", type=Path, help="Also write dark and restored views here")
    args = parser.parse_args()
    godot = args.godot.resolve()
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), flush=True)
    painted()
    verify_scene.__file__ = __file__  # Stage this folder's scene script.
    with tempfile.TemporaryDirectory(prefix="ch0104-") as tmp:
        game, _ = verify_scene.stage(godot, Path(tmp), "scenery.gd")

        def scene(mode, value):
            run = subprocess.run([godot, "--path", game, "--resolution", "1280x720", "--disable-vsync",
                                  "--rendering-method", "gl_compatibility", "--audio-driver", "Dummy",
                                  "--quit-after", "60000", "--", mode, value],
                                 capture_output=True, text=True, timeout=110)
            require("ERROR" not in run.stderr, run.stderr[:2000])
            lines = [s for s in run.stdout.splitlines() if s.startswith("CH01-04")]
            return run.returncode, "\n".join(lines)

        jobs = [("check", g) for g in GROUPS] + [("fault", f) for f in FAULTS]
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda job: scene(*job), jobs))
        seen = {}
        for (mode, maps), (code, log) in zip(jobs, results):
            if mode == "fault":
                hidden = int(re.search(r"failures (\d+)", log)[1])
                require(code == 1 and hidden > 0 and " party " in log, f"missed occlusion in {maps}\n{log}")
                print("Rejected", hidden, maps, "tiles with the cutaway disabled")
                continue
            print(log)
            require(code == 0 and "failures 0" in log, f"{maps} exited {code}")
            seen.update(re.findall(r"CH01-04 (\w+) tiles (\d+)", log))
        # Loads refuse only the closed prowler tile, which is traversable with these flags.
        want = {k: str(sum(c in WALK for row in m["grid"] for c in row)) for k, m in WORLD.items()}
        want["vault"] = str(int(want["vault"]) - 1)  # The Warden stays solid.
        require(seen == want, f"incomplete coverage {seen} != {want}")
        if args.captures:
            target = args.captures.resolve()
            target.mkdir(parents=True, exist_ok=True)
            require(scene("shots", str(target))[0] == 0, "captures failed")
            print("Captures", len(list(target.glob("*.png"))))
    print("CH01-04: scenery passed")


if __name__ == "__main__":
    main()
