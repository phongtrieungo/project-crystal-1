"""A04-S03 · stage a local playable town or compare keyboard runs with native Lantern Ford."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from art.roles import walk
from art.terrain import forest, water
from tools import asset_pack
from tools.build_tideway import PIN


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def stage(editor, work):
    game = work / "game"
    game.mkdir()
    src = ROOT / "frontend"
    for name in ("main.tscn","project.godot","crystal_frontend.gdextension"):
        shutil.copy2(src/"godot"/name, game)
    project = game/"project.godot"
    project.write_text(project.read_text().replace("1280","960")
                       .replace("Lantern Ford HD-2D","Lantern Ford · Bridge trial"))
    for name in ("exteriors","interiors","town","route"):
        shutil.copy2(ROOT/f"art/town/{name}.gd",game)
    shutil.copy2(Path(__file__).with_name("town_trial.gd"),game)
    shutil.copy2(ROOT/"art/terrain/water.gdshader",game)
    (game/"currents.rgba").write_bytes(water.currents())
    room = json.loads((ROOT/"specs/chapter-01/maps.json").read_text())["maps"]["west"]
    (game/"room.json").write_bytes(asset_pack.canonical(room))
    for entry in walk.sources()["assets"]:
        if entry["id"] in ("walk.warden.base","walk.keeper.town","walk.vendor.town"):
            (game/(entry["id"].split(".")[1]+".rgba")).write_bytes(asset_pack.sprite(entry))
    for entry in forest.sources()["assets"]:
        if entry["id"].split(".")[1] in ("tree","bush"):
            (game/(entry["id"][6:]+".rgba")).write_bytes(asset_pack.sprite(entry))
    subprocess.run([editor,"--headless","--dump-gdextension-interface","--quit"],cwd=work,
                   check=True,timeout=60,stdout=subprocess.DEVNULL)
    lib = game/"libcrystal_frontend.dylib"
    subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-Wno-cast-function-type-mismatch",
                    "-Icore/include","-I"+str(work),"-dynamiclib","core/src/crystal_core.c",
                    "frontend/extension/crystal_bridge.c","frontend/extension/crystal_gdextension.c",
                    "-o",lib],cwd=ROOT,check=True)
    cache = game/".godot"
    cache.mkdir()
    (cache/"extension_list.cfg").write_text("res://crystal_frontend.gdextension\n")
    return game, lib


def reference(lib, profile):
    native = ctypes.CDLL(str(lib))
    dispatch = native.crystal_frontend_dispatch_line
    dispatch.argtypes = [ctypes.c_char_p]
    dispatch.restype = ctypes.c_char_p
    trace = []

    def send(key, command, status=0):
        row = json.loads(dispatch(command.encode()))
        require(row["status"] == status, (key,command,row))
        trace.append(dict(key=key,command=command,row=row,snapshot=json.loads(dispatch(b"inspect"))))
        return row

    send("",f"reset 7 {profile}")
    row = send("","create_party Ira:1,Neri:2,Toma:3,Vale:4")

    def move(sequence):
        nonlocal row
        for key in sequence:
            row = send(key,"move "+str("NESW".index(key)+1))
            while row["battle"]["target_hp"]:
                battle = row["battle"]
                row = send("A",f"battle 1 {battle['active_slot']} {battle['target']}")
                require(len(trace) < 80,"battle did not end")

    move("EE")
    require(row["place"] == 3,"house")
    send("A","interact 2")
    move("WSEEE")
    require(row["place"] == 7 and not row["quest"]["crossing_open"], "locked approach")
    denied = send("S","move 3",23)
    require(denied == dict(row,status=23,events=[]),"locked state changed")
    move("WWNSWN")
    require(row["place"] == 2 and row["quest"]["guardian_defeated"],"guardian")
    reward = send("A","interact 1")
    repeat = send("A","interact 1")
    require(reward["coins"] == row["coins"]+9 == repeat["coins"] and
            reward["quest"] == repeat["quest"] and repeat["quest"]["crossing_open"], "reward")
    move("SEEES")
    events = [e for step in trace for e in step["row"]["events"]]
    require(row["place"] == 9 and row["quest"]["crossed"] and
            sum(e[0] == 15 for e in events) == sum(e[0] == 16 for e in events) == 1 and
            sum(e[0] == 13 and e[2] == 9 for e in events) == 1, events)
    native.crystal_frontend_destroy()
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--play", action="store_true")
    parser.add_argument("--enhanced", action="store_true")
    args = parser.parse_args()
    editor = args.godot.resolve()
    require(subprocess.check_output([editor,"--version"],text=True).strip() == PIN,PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-route-")).resolve()
    require(ROOT not in work.parents, "use TMPDIR outside Git")
    print(work)
    game, lib = stage(editor,work)
    project = game/"main.tscn"
    script = "route.gd" if args.play else "town_trial.gd"
    project.write_text(project.read_text().replace("main.gd",script))
    subprocess.run([editor,"--headless","--path",game,"--script",script,"--check-only"],cwd=work,check=True,timeout=30)
    cmd = [editor,"--path",game,"--audio-driver","Dummy"]
    if args.play:
        subprocess.run(cmd+["--"]+(["--enhanced"] if args.enhanced else []),cwd=work,check=True)
        return
    for profile in (1,2):
        steps = reference(lib,profile)
        (game/"steps.json").write_bytes(asset_pack.canonical(steps))
        replay = cmd+["--fixed-fps","60","--quit-after","2400","--"]
        if profile == 2:
            replay.append("--enhanced")
        run = subprocess.run(replay,cwd=work,timeout=120,
                             capture_output=True,text=True)
        output = run.stdout+run.stderr
        print(output)
        require(run.returncode == 0 and "ERROR:" not in output and "leaked" not in output and
                "Route observations 66 responses 62" in output, "Godot replay failed")
        require(all(f"{light} rejected false open bridge" in output for light in ("day","night")),
                "missing mismatch check")
        for light in ("day","night"):
            files = sorted(game.glob(light+"-*.png"))
            require(len(files) == 15, "missing captures")
            digest = sha256(b"".join(sha256(f.read_bytes()).digest() for f in files)).hexdigest()
            print(profile,light,len(files),digest)
            destination = work / f"{profile}-{light}"
            destination.mkdir()
            for path in files:
                path.rename(destination / path.name)
    print("A04-S03 passed")


if __name__ == "__main__":
    main()
