"""A04-S01 · compare modular building thresholds with the Chapter 01 field ABI."""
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
sys.path[:0] = [str(ROOT), str(ROOT / "tests/chapter-01")]
from verify_field import compile_bridge, field, require, WORLD
from art.roles import roster
from tools import asset_pack
from tools.build_tideway import PIN

# These are test skins. No castle or new warp is added to the story.
BUILDINGS = {"house": ("west", 5, 4), "shop": ("shop", 7, 4),
             "inn": ("inn", 5, 4), "castle": ("hall", 7, 5)}


def native(call):
    plans = []
    for style, (link, width, depth) in BUILDINGS.items():
        outside, inside = WORLD["links"][link]["ends"]
        _, x, z, _, _ = outside
        footprint = [[i,j] for i in range(x-width//2, x+width//2+1) for j in range(z-depth+1,z+1)]
        for profile in (1, 2):
            require(call(f"start {profile}")["status"] == 0, profile)
            for i,j in footprint:
                invalid = call(f"load {profile} "+field("ford",i,j,0,0,profile).hex())
                require(invalid["status"] == 10, (style,i,j,invalid))
            for src, dst, face in ((outside,inside,0),(inside,outside,2)):
                key, tx, tz, ax, az = src
                require(WORLD["maps"][key]["grid"][tz][tx] == "D", src)
                blob = field(key,ax,az,face,0,profile).hex()
                before = call(f"load {profile} {blob}")
                require(before["status"] == 0 and before["trail"][0] == [ax,az], before)
                denied = call(f"step 0 {face}")
                require((denied["status"], denied["bytes"]) == (16,blob), denied)
                crossed = call("step 2 0")
                require((crossed["status"], crossed["event"], crossed["map"], crossed["trail"][0])
                        == (0,3,dst[0],dst[3:]), crossed)
        plans.append(dict(style=style,width=width,depth=depth,ends=[outside,inside],solid=footprint))
    return plans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    editor = parser.parse_args().godot.resolve()
    require(subprocess.check_output([editor,"--version"], text=True).strip() == PIN, PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-exteriors-")).resolve()
    require(ROOT not in work.parents, "use TMPDIR outside Git")
    print(work)
    plans = native(compile_bridge(work))
    print("Two profiles, 16 directed approaches,", sum(len(p["solid"]) for p in plans), "solid cells")
    name = "role.ranger.base"
    actor = next(row for row in roster.sources()["assets"] if row["id"] == name)
    data = dict(plans=plans, corners=["g"*12]*12, art={name: dict(size=actor["size"],
                rgba=b64encode(asset_pack.sprite(actor)).decode())})
    (work / "scene.json").write_bytes(asset_pack.canonical(data))
    (work / "project.godot").write_text("config_version=5\n")
    for script in ("ground_trial.gd","forest_trial.gd","exteriors_trial.gd"):
        shutil.copy2(Path(__file__).with_name(script), work)
    shutil.copy2(ROOT / "art/town/exteriors.gd", work)
    run = subprocess.run([editor, "--path", work, "--rendering-method", "gl_compatibility",
                          "--audio-driver", "Dummy", "--resolution", "640x360",
                          "--script", "exteriors_trial.gd"], cwd=work, timeout=100,
                         text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(run.stdout)
    require(run.returncode == 0 and "ERROR:" not in run.stdout and "leaked" not in run.stdout and
            "A04-S01 observations complete" in run.stdout, "Godot trial failed")
    for label in ("day","dusk"):
        for scale in (1,2):
            images = [work / f"{style}-{label}-{scale}x-{side}.png" for style in BUILDINGS
                      for side in ("street","inside")]
            hashes = [sha256(path.read_bytes()).digest() for path in images]
            require(len(set(hashes[::2])) == 4, "missing exterior variation")
            require(all(a != b for a,b in zip(hashes[::2], hashes[1::2])), "missing cutaway")
            print(label,scale,sha256(b"".join(hashes)).hexdigest())
    print("A04-S01 passed")


if __name__ == "__main__":
    main()
