"""A02-S02 offline walk strip, native field replay and Godot render checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests/chapter-01")]
from art.roles import roster, walk
from tools import asset_pack
from verify_field import compile_bridge, require

PIN = "4.6.1.stable.official.14d19694e"
ORDERS = [
    ["warden.base", "spark.base", "ranger.base", "medic.base"],
    ["medic.base", "ranger.base", "spark.base", "warden.base"],
    ["lanternist.promoted", "skiffhand.promoted", "medic.promoted", "spark.promoted"],
]
DIR = [(0,-1), (1,0), (0,1), (-1,0)]


def inspect(manifest, pixels):
    originals = {row["id"][5:]: asset_pack.sprite(row) for row in roster.sources()["assets"]}
    ids = set(originals) | {"keeper.town", "vendor.town", "villager.town"}
    require(set(pixels) == {"walk."+key for key in ids}, "cast IDs")
    for entry in manifest["assets"]:
        key = entry["id"]
        require(entry["size"] == [256,192], key)
        frames = entry["frames"]
        data = pixels[key]
        for row, facing in enumerate(("south", "west", "north", "east")):
            strip = frames[row*8:row*8+8]
            require(len(strip) == 8, f"{key}: missing {facing}")
            seen = set()
            for col, frame in enumerate(strip):
                x, y = 32*col, 48*row
                require(frame["rect"] == [x,y,32,48], f"{key}: frame bounds")
                require(frame["pivot"] == [16,48], f"{key}: pivot drift")
                require(frame["ms"] == (1440,120,80,80,80,80,60,60)[col], f"{key}: timing")
                tile = b"".join(data[4*i:4*i+128] for i in range(y*256+x,(y+48)*256+x,256))
                require(any(tile[-125::4]), f"{key}: missing sole")
                if not row and not col and key[5:] in originals:
                    require(tile == originals[key[5:]], f"{key}: changed seed")
                seen.add(tile)
            require(len(seen) == 8, f"{key}: repeated pose {facing}")


def faults(manifest, blobs):
    first = manifest["assets"][0]
    frames = first["frames"]
    for bad, message in [(frames[:-8], "missing east"),
                         ([dict(frames[0], pivot=[16,47])] + frames[1:], "pivot drift")]:
        changed = dict(manifest, assets=[dict(first, frames=bad)] + manifest["assets"][1:])
        try:
            inspect(changed, blobs)
        except RuntimeError as error:
            require(str(error) == first["id"]+": "+message, str(error))
            print("Rejected", error)
        else:
            raise AssertionError(message)


def journey(call, profile):
    # Square, idle, turn back, retrace a step, then use the west lane to the hall.
    commands = list("WWSSEENN") + ["stop","turn","S","N"]
    commands += list("WWNNWWWWWNN") + ["door","N","N","stop"]
    state = call(f"start {profile}")
    history = []
    faces = [0]*4
    for op in ["start"] + commands:
        old = state
        if op == "turn":
            state = call("step 1 2")
        elif op == "door":
            state = call("step 2 0")
        elif len(op) == 1:
            state = call(f"step 0 {'NESW'.index(op)}")
        require(state["status"] == 0, (op, state))
        if op == "door":
            require(state["map"] == "hall" and state["trail"] == [[5,7]]*4, "landing")
            faces = [0]*4
        else:
            for i, (a, b) in enumerate(zip(old["trail"], state["trail"])):
                if a != b:
                    faces[i] = DIR.index((b[0]-a[0], b[1]-a[1]))
        if len(op) == 1:
            require(state["facing"] == "NESW".index(op) == faces[0], "leader direction")
        faces[0] = state["facing"]
        history.append(dict(op=op, trail=state["trail"], faces=list(faces), zone=state["map"]))
    require(history[8]["trail"][0] == [15,11] and history[9]["trail"] == history[8]["trail"],
            "square or stop")
    require(history[10]["faces"][0] == 2 and history[12]["trail"][0] == [15,11], "reversal")
    return history


def render(editor, out, history):
    editor = editor.resolve()
    require(subprocess.check_output([editor, "--version"], text=True).strip() == PIN, PIN)
    (out / "trial.json").write_text(json.dumps(dict(orders=ORDERS, history=history)))
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        (project / "project.godot").write_text("config_version=5\n")
        shutil.copy2(Path(__file__).with_name("walk_trial.gd"), project)
        result = subprocess.run([editor, "--path", project, "--rendering-method", "gl_compatibility",
                                 "--audio-driver", "Dummy", "--resolution", "640x360",
                                 "--script", "walk_trial.gd", "--", out],
                                text=True, capture_output=True, timeout=120)
        require(not result.returncode and "ERROR:" not in result.stderr, result.stdout+result.stderr)
    runs = json.loads((out / "runs.json").read_text())
    expected = [[event["zone"],event["trail"],event["faces"]] for event in history]
    require(len(runs) == 2*len(ORDERS), "missing playback")
    for run in runs:
        require(run == expected, "rendered tile or facing trace diverged")
    require("6 replays, 5148 anchor checks, 286 saved steps" in result.stdout, "sample count")
    for prefix, count in [("cast", 48), ("step", 286)]:
        require(len(list(out.glob(prefix+"-*.png"))) == count, prefix+" capture count")
    print(result.stdout.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path)
    args = parser.parse_args()
    out = Path(tempfile.mkdtemp(prefix="crystal-walk-")).resolve()
    require(ROOT not in out.parents, "set TMPDIR outside Git")
    print(out, flush=True)
    source = out / "walk.json"
    pack = out / "walk.pack"
    source.write_text(json.dumps(walk.sources(), sort_keys=True))
    asset_pack.build(source, pack)
    manifest, blobs = asset_pack.load(pack)
    faults(manifest, blobs)
    inspect(manifest, blobs)
    with tempfile.TemporaryDirectory() as tmp:
        call = compile_bridge(Path(tmp))
        history = journey(call, 1)
        require(history == journey(call, 2), "field profiles diverged")
    print("480 poses, two profiles", sha256(pack.read_bytes()).hexdigest(), flush=True)
    if args.godot:
        render(args.godot, out, history)


if __name__ == "__main__":
    main()
