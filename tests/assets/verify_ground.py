"""A03-S01 · test packed borders, then inspect a staged Godot render."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from art.terrain import ground
from tools import asset_pack
from tools.build_tideway import PIN

GRID = json.loads(Path(__file__).with_name("ground-grid.json").read_text())


def check_edges(blobs):
    # Every edge with the same oriented endpoint materials must be interchangeable.
    edges = {}
    for name, rgba in blobs.items():
        _, key, light = name.split(".")
        if len(rgba) != 4096 or rgba[3::4] != b"\xff" * 1024:
            raise ValueError(f"{name}: tile coverage")
        nw, ne, se, sw = key
        for axis, pair, start, stride in (("x", nw+ne, 0, 4), ("x", sw+se, 3968, 4),
                                           ("z", nw+sw, 0, 128), ("z", ne+se, 124, 128)):
            edge = b"".join(rgba[i:i+4] for i in range(start, start+32*stride, stride))
            if edge != edges.setdefault((axis, pair, light), edge):
                raise ValueError(f"{name}: seam on {axis} {pair}")
    if len(edges) != 64:
        raise ValueError("incomplete border inventory")


def check_grid(rows):
    for y, line in enumerate(GRID["collision"]):
        for x, mark in enumerate(line):
            if rows[y][x] != mark:
                raise ValueError(f"collision changed at ({x},{y})")
    if rows != GRID["collision"]:
        raise ValueError("collision dimensions changed")


def challenge(blobs):
    broken = blobs.copy()
    del broken["ground.swww.day"]
    seam = blobs.copy()
    tile = "ground.gggg.day"
    seam[tile] = bytes([blobs[tile][0] ^ 1]) + blobs[tile][1:]
    for run, expected in (
        (lambda: ground.layout(GRID["corners"], broken, False), "missing ground.swww.day at (16,12)"),
        (lambda: check_edges(seam), "ground.gggg.day: seam on x gg"),
        (lambda: check_grid(["#" + "."*17] + GRID["collision"][1:]), "collision changed at (0,0)"),
    ):
        try:
            run()
        except ValueError as error:
            if str(error) != expected:
                raise
            print("Rejected", error)
        else:
            raise AssertionError(expected)


def render(editor, work, layouts, blobs):
    if subprocess.check_output([editor, "--version"], text=True).strip() != PIN:
        raise ValueError(PIN)
    (work / "project.godot").write_text("config_version=5\n")
    shutil.copy2(Path(__file__).with_name("ground_trial.gd"), work)
    textures = {k: b64encode(v).decode() for k, v in blobs.items()}
    (work / "scene.json").write_text(json.dumps(dict(GRID, layouts=layouts, textures=textures)))
    output = subprocess.run([editor, "--path", work, "--rendering-method", "gl_compatibility",
                             "--audio-driver", "Dummy", "--resolution", "640x360",
                             "--script", "ground_trial.gd"], cwd=work, timeout=90,
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(output.stdout)
    if output.returncode or "ERROR:" in output.stdout:
        raise RuntimeError("Godot trial failed")
    for name in ("day", "night"):
        check_grid(json.loads((work / f"{name}.json").read_text()))
        for scale in (1, 2):
            png = work / f"{name}-{scale}x.png"
            print(png.name, sha256(png.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path)
    parser.add_argument("--omit-corner", action="store_true")
    args = parser.parse_args()
    work = Path(tempfile.mkdtemp(prefix="crystal-ground-")).resolve()
    if ROOT in work.parents:
        raise SystemExit("Use TMPDIR outside Git")
    print(work, flush=True)
    pack = work / "ground.pack"
    pack.write_bytes(asset_pack.compile_pack(ground.sources()))
    manifest, blobs = asset_pack.load(pack)
    if args.omit_corner:
        del blobs["ground.swww.day"]
        try:
            ground.layout(GRID["corners"], blobs, False)
        except ValueError as error:
            raise SystemExit(str(error))
        raise AssertionError("accepted missing corner")
    check_edges(blobs)
    challenge(blobs)
    if len(blobs) != 152 or pack.read_bytes() != asset_pack.compile_pack(ground.sources()):
        raise ValueError("unstable or incomplete terrain pack")
    layouts = {light: ground.layout(GRID["corners"], blobs, light == "night")
               for light in ("day", "night")}
    print("152 tiles, 608 borders. Source", manifest["sourceHash"])
    print("Pack", sha256(pack.read_bytes()).hexdigest())
    cells = [key.split(".")[1] for row in layouts["day"] for key in row]
    if (len(cells) != 288 or cells.count("ssww") < 2
            or sum(set(key) == {"g", "c"} for key in cells) != 20):
        raise ValueError("fixture lost repeated edges or slopes")
    if args.godot:
        render(args.godot.resolve(), work, layouts, blobs)


if __name__ == "__main__":
    main()
