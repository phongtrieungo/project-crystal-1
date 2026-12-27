"""A03-S02 · compare two seeded grove layouts and their Godot projections."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

from verify_ground import GRID, ROOT, PIN, asset_pack, ground
from art.roles import roster
from art.terrain import forest

PLAN = json.loads(Path(__file__).with_name("forest-grid.json").read_text())
SEEDS = (17, 73)
LIGHTS = ("day", "night")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def paths(rows):
    """All legal directed cardinal edges, independent of the decoration inventory."""
    open_cells = {(x,y) for y, row in enumerate(rows) for x, mark in enumerate(row) if mark == "."}
    return {(a, b) for a in open_cells for b in open_cells
            if abs(a[0]-b[0])+abs(a[1]-b[1]) == 1}


def collision():
    # The synthetic map reserves sockets before seed selection.
    rows = list(map(list, GRID["collision"]))
    sites = [tuple(p) for cells in PLAN["sites"].values() for p in cells]
    target = tuple(PLAN["target"])
    require(len(set(sites)) == len(sites) and target not in sites, "duplicate socket")
    for x,y in sites + [target]:
        rows[y][x] = "#"
    route = list(map(tuple, PLAN["route"]))
    require(set(zip(route, route[1:])) <= paths(rows), "blocked path")
    require(abs(route[-1][0]-target[0])+abs(route[-1][1]-target[1]) == 1, "unreachable bell")
    return list(map("".join, rows))


def pack(work, name, sources):
    path = work / (name+".pack")
    path.write_bytes(asset_pack.compile_pack(sources))
    manifest, blobs = asset_pack.load(path)
    print(name, manifest["sourceHash"], sha256(path.read_bytes()).hexdigest())
    return {item["id"]: dict(size=item["size"], rgba=b64encode(blobs[item["id"]]).decode())
            for item in manifest["assets"]}


def scene(work):
    terrain = pack(work, "ground", ground.sources())
    art = pack(work, "grove", forest.sources())
    art["role.ranger.base"] = pack(work, "roles", roster.sources())["role.ranger.base"]
    layouts = {light: ground.layout(GRID["corners"], terrain, light == "night") for light in LIGHTS}
    return dict(corners=GRID["corners"], collision=collision(), layouts=layouts, art=art,
                route=PLAN["route"], target=PLAN["target"], intruder=[15,4],
                textures={key: data["rgba"] for key, data in terrain.items()})


def render(editor, project, data):
    project.mkdir()
    for script in ("ground_trial.gd", "forest_trial.gd"):
        shutil.copy2(Path(__file__).with_name(script), project)
    (project / "project.godot").write_text("config_version=5\n")
    (project / "scene.json").write_bytes(asset_pack.canonical(data))
    run = subprocess.run([editor, "--path", project, "--rendering-method", "gl_compatibility",
                          "--audio-driver", "Dummy", "--resolution", "640x360",
                          "--script", "forest_trial.gd"], cwd=project, timeout=100,
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(run.stdout)
    require(run.returncode == 0 and "ERROR:" not in run.stdout, "Godot trial failed")
    hashes = {}
    for light in LIGHTS:
        actual = json.loads((project / f"{light}.json").read_text())
        require(actual == data["collision"] and paths(actual) == paths(data["collision"]), "changed graph")
        for scale in (1, 2):
            require(f"{light} {scale}x visible steps 18" in run.stdout, "missing observation")
            path = project / f"{light}-{scale}x.png"
            hashes[path.name] = sha256(path.read_bytes()).hexdigest()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    editor = parser.parse_args().godot.resolve()
    require(subprocess.check_output([editor, "--version"], text=True).strip() == PIN, PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-forest-")).resolve()
    require(ROOT not in work.parents, "use TMPDIR outside Git")
    print(work)
    data = scene(work)
    print("Directed edges", len(paths(data["collision"])))
    results = {}
    for seed in SEEDS:
        for index in range(2):
            state = random.getstate()
            items = forest.place(seed, **PLAN)
            require(random.getstate() == state, "global RNG consumed")
            require(all(data["collision"][p["z"]][p["x"]] == "#" for p in items), "blocked path")
            require([(p["x"], p["z"]) for p in items] == sorted(
                (tuple(cell) for cells in PLAN["sites"].values() for cell in cells),
                key=lambda cell: (sum(cell), cell[0])), "socket or depth order changed")
            require(any([p["x"], p["z"]] == data["intruder"] and p["key"].startswith("grove.bush.")
                        for p in items), "unpruned canopy")
            require({p["key"].split(".")[1] for p in items} == {"tree","bush","rock","mountain"},
                    "missing scenery")
            digest = sha256(asset_pack.canonical(items)).hexdigest()
            print("Layout", seed, len(items), digest)
            hashes = render(editor, work / f"{seed}-{index}", dict(data, items=items))
            require(results.setdefault(seed, (digest, hashes)) == (digest, hashes), "unstable repeat")
        print("Frames", seed, hashes)
    a, b = results.values()
    require(a[0] != b[0] and all(a[1][k] != b[1][k] for k in a[1]), "seed has no visible effect")
    print("A03-S02 passed")


if __name__ == "__main__":
    main()
