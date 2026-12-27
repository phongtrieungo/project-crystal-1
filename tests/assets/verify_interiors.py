"""A04-S02 · native room visits, Godot service controls and separate PH2-P04 replay."""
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
from verify_field import compile_bridge, field, require, WORLD, DIR
from art.roles import walk
from tools import asset_pack
from tools.build_tideway import PIN

# Approach the merchant around the east end of the solid counter.
ROUTES = {"west": ("boatman", "NNN", 0), "inn": ("host", "WNNNN", 3),
          "shop": ("merchant", "EENNNNNW", 3)}
SIZES = (16, 24)


def visits(call, intents=None):
    plans = []
    for key, (point, route, face) in ROUTES.items():
        outside, inside = WORLD["links"][key]["ends"]
        room = WORLD["maps"][key]
        path = []
        for profile in (1, 2):
            call(f"start {profile}")
            state = call(f"load {profile} "+field("ford", *outside[3:], 0, 0, profile).hex())
            require(state["status"] == 0, state)
            for size in SIZES:
                state = call("step 2 0")
                require((state["event"], state["map"], state["trail"][0]) == (3,key,inside[3:]), state)
                trace = [inside[3:]]
                for step in route:
                    state = call(f"step 0 {'NESW'.index(step)}")
                    require(state["event"] == 1, state)
                    trace.append(state["trail"][0])
                require(not path or path == trace, trace)
                path = trace
                x,y = path[-1]
                require(room["points"][point] == [x+DIR[face][0],y+DIR[face][1]], point)
                state = call(f"step 1 {face}")
                # Current field has no service dispatcher. Hold its canonical state.
                if intents is not None:
                    service, leave = intents[str(size)][key]
                    require(service == key+"."+point and leave == key+"."+key, (service,leave))
                denied = call("step 2 0")
                require((denied["status"],denied["bytes"]) == (17,state["bytes"]), denied)
                for step, expected in zip(reversed(route), reversed(path[:-1]), strict=True):
                    state = call(f"step 0 {'SWNE'.index(step)}")
                    require(state["event"] == 1 and state["trail"][0] == expected, state)
                call("step 1 2")
                state = call("step 2 0")
                require((state["event"],state["map"],state["trail"][0]) == (3,"ford",outside[3:]), state)
                call("step 1 0")
        plans.append(dict(key=key,room=room,end=inside,path=path,face=face,point=key+"."+point))
    return plans


def commerce(work, intents):
    cases = json.loads((ROOT / "specs/phase-02/cases.json").read_text())["segments"]
    town = cases["town"]
    adapter = work / "native/party-adapter"
    subprocess.run(["make","-s",f"BUILD_DIR={adapter.parent}",adapter],cwd=ROOT,check=True)
    for size in SIZES:
        # The merchant intent maps to the existing PH2-P04 vendor interaction.
        target = {"shop.merchant": "vendor"}[intents[str(size)]["shop"][0]]
        require(town[6][:2] == ["interact", {"target": target}], "vendor mapping")
        for profile in ("Classic@1","Enhanced@1"):
            # Use the GW-07 vendor and item in a separate town session. Leave,
            # reopen, inspect, retry a now unaffordable item, inspect again.
            route = cases["setup"] + cases["party"] + town[:11]
            steps = [dict(op=op,args=args) for op,args,_ in route]
            steps[0]["args"]["profile"] = profile
            for index in (13,4,6,10,9,10):
                op, args, _ = town[index]
                steps.append(dict(op=op,args=args))
            run = subprocess.run([adapter],input=json.dumps(dict(version=1,steps=steps)),
                                 capture_output=True,text=True,check=True,timeout=60)
            rows = json.loads(run.stdout)
            require(rows[-11:] == [town[i][2] for i in (6,7,8,9,10,13,4,6,10,7,10)],rows[-11:])
            print(profile,size,"revisit kept 4 coins, one tonic and one reed blade")


def actors():
    result = {}
    for entry in walk.sources()["assets"]:
        role = entry["id"].split(".")[1]
        if role not in walk.TOWN and entry["id"] != "walk.ranger.base":
            continue
        pixels = asset_pack.sprite(entry)
        # Use the south-facing NPC portraits and native approach directions.
        for face in ((0,3) if role == "ranger" else (2,)):
            offset = walk.DIRECTIONS.index(("north","east","south","west")[face])*48
            raw = b"".join(pixels[y*1024:y*1024+128] for y in range(offset,offset+48))
            name = f"leader{face}" if role == "ranger" else role
            result[name] = dict(size=[32,48],rgba=b64encode(raw).decode())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    editor = parser.parse_args().godot.resolve()
    require(subprocess.check_output([editor,"--version"],text=True).strip() == PIN,PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-interiors-")).resolve()
    require(ROOT not in work.parents,"use TMPDIR outside Git")
    print(work)
    call = compile_bridge(work)
    plans = visits(call)
    data = dict(plans=plans,art=actors(),corners=["g"*12]*12,sizes=SIZES)
    (work / "scene.json").write_bytes(asset_pack.canonical(data))
    (work / "project.godot").write_text("config_version=5\n")
    for script in ("ground_trial.gd","forest_trial.gd","interiors_trial.gd"):
        shutil.copy2(Path(__file__).with_name(script),work)
    for script in ("exteriors.gd","interiors.gd"):
        shutil.copy2(ROOT / "art/town" / script,work)
    run = subprocess.run([editor,"--path",work,"--rendering-method","gl_compatibility",
                          "--audio-driver","Dummy","--resolution","768x480","--script","interiors_trial.gd"],
                         cwd=work,timeout=75,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    print(run.stdout)
    require(run.returncode == 0 and "ERROR:" not in run.stdout and "leaked" not in run.stdout, "Godot")
    intents = json.loads((work / "intents.json").read_text())
    require(visits(call,intents) == plans,"keyboard replay diverged")
    commerce(work,intents)
    for size in SIZES:
        frames = [sha256((work/f"{key}-{size}.png").read_bytes()).digest() for key in ROUTES]
        print(size,sha256(b"".join(frames)).hexdigest())
    print("A04-S02 passed")


if __name__ == "__main__":
    main()
