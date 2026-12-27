"""A05-S01 · native Echo Cave route and isolated Godot render check."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"tests/chapter-01")]
from verify_field import WORLD, compile_bridge, field, require
from art.roles import walk
from tools import asset_pack
from tools.build_tideway import PIN

PATH = "N"*5 + "W"*6 + "N"*6 + "E"*14 + "NN"
MAPS = ("wood","upper")


def oracle(call, profile):
    call(f"start {profile}")
    walkable = {}
    for key in MAPS:
        allowed = []
        for z, row in enumerate(WORLD["maps"][key]["grid"]):
            for x, mark in enumerate(row):
                blob = field(key,x,z,0,3,profile)
                status = call(f"test {profile} "+blob.hex())["status"]
                require(status == (0 if mark in ".,=!" else 10), (key,x,z,status))
                if not status:
                    allowed.append([x,z])
        walkable[key] = allowed

    trace = []
    def record(command, event):
        row = call(command)
        require((row["status"],row["event"],row["flags"]) == (0,event,3),row)
        trace.append(dict(command=command,row=row))
        return row

    start = field("wood",19,1,0,3,profile)
    record(f"load {profile} "+start.hex(),0)
    entered = record("step 2 0",3)
    require(entered["map"] == "upper" and entered["trail"][0] == [11,15],entered)
    for i, direction in enumerate(PATH):
        row = record(f"step 0 {'NESW'.index(direction)}",1)
        if i == 4:
            restored = record(f"load {profile} "+row["bytes"],0)
            require(restored["bytes"] == row["bytes"],restored)
    require(row["trail"][0] == [19,2],row)
    for direction in reversed(PATH):
        record(f"step 0 {'SWNE'.index(direction)}",1)
    returned = record("step 2 0",3)
    require(returned["map"] == "wood" and returned["trail"][0] == [19,1],returned)
    print(profile, "walkable", {k:len(v) for k,v in walkable.items()}, "states",len(trace))
    return dict(trace=trace,walkable=walkable)


def stage(work, editor):
    game = work/"game"
    game.mkdir()
    for name in ("main.tscn","project.godot","crystal_frontend.gdextension"):
        shutil.copy2(ROOT/"frontend/godot"/name,game)
    project = game/"project.godot"
    project.write_text(project.read_text().replace("1280","960").replace("Lantern Ford HD-2D","Echo Cave"))
    shutil.copy2(ROOT/"art/cave/echo.gd",game)
    actor = next(row for row in walk.sources()["assets"] if row["id"] == "walk.warden.base")
    (game/"actor.rgba").write_bytes(asset_pack.sprite(actor))
    subprocess.run([editor,"--headless","--dump-gdextension-interface","--quit"],cwd=work,
                   check=True,timeout=60,stdout=subprocess.DEVNULL)
    subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-Wno-cast-function-type-mismatch",
                    "-Icore/include","-I"+str(work),"-dynamiclib","core/src/crystal_field.c",
                    "frontend/extension/field_bridge.c","frontend/extension/crystal_gdextension.c",
                    "-o",game/"libcrystal_frontend.dylib"],cwd=ROOT,check=True)
    (game/".godot").mkdir()
    (game/".godot/extension_list.cfg").write_text("res://crystal_frontend.gdextension\n")
    return game


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--play",action="store_true")
    parser.add_argument("--enhanced",action="store_true")
    args = parser.parse_args()
    editor = args.godot.resolve()
    require(subprocess.check_output([editor,"--version"],text=True).strip() == PIN,PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-cave-")).resolve()
    require(ROOT not in work.parents,"use TMPDIR outside Git")
    print(work,flush=True)
    call = compile_bridge(work)
    game = stage(work,editor)
    shutil.copy2(Path(__file__).with_name("cave_trial.gd"),game/"main.gd")
    subprocess.run([editor,"--headless","--path",game,"--script","main.gd","--check-only"],
                   cwd=work,check=True,timeout=30)
    cmd = [editor,"--path",game,"--audio-driver","Dummy"]
    for profile in ([2 if args.enhanced else 1] if args.play else [1,2]):
        data = oracle(call,profile)
        data.update(profile=profile,grids={k:WORLD["maps"][k]["grid"] for k in MAPS})
        (game/"scene.json").write_bytes(asset_pack.canonical(data))
        if args.play:
            subprocess.run(cmd+["--","--play"],cwd=work,check=True)
            return
        run = subprocess.run(cmd+["--quit-after","3000"],cwd=work,capture_output=True,text=True,timeout=120)
        log = run.stdout+run.stderr
        print(log[:1800])
        require(run.returncode == 0 and "ERROR:" not in log and "leaked" not in log and
                "A05-S01 complete 668" in log,"cave trial failed")
        files = sorted(game.glob("*.png"))
        require(len(files) == 10,"missing captures")
        print(profile,"captures",sha256(b"".join(sha256(f.read_bytes()).digest() for f in files)).hexdigest())
        out = work/str(profile)
        out.mkdir()
        for path in files:
            path.rename(out/path.name)
    print("A05-S01 passed")


if __name__ == "__main__":
    main()
