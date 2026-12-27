"""CH01-05 public ABI, original staged field snapshots and offline packaged replay."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from field_maps import generate, SPEC

WORLD = json.loads((SPEC / "maps.json").read_text())
DIR = [(0,-1), (1,0), (0,1), (-1,0)]
OFFLINE = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]


def require(ok, message):
    if not ok:
        raise RuntimeError(str(message))


def compile_bridge(tmp):
    generate(tmp)
    lib = tmp / "field.dylib"
    subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wpedantic",
                    "-Icore/include", "-I"+str(tmp), "-fPIC", "-dynamiclib" if sys.platform=="darwin" else "-shared",
                    "core/src/crystal_field.c", "frontend/extension/field_bridge.c", "-o", lib],
                   cwd=ROOT, check=True)
    dispatch = ctypes.CDLL(str(lib)).crystal_frontend_dispatch_line
    dispatch.argtypes = [ctypes.c_char_p]
    dispatch.restype = ctypes.c_char_p
    return lambda line: json.loads(dispatch(line.encode()))


def field(key, x, y, facing, flags, profile=1):
    # Independent little-endian fixture for checkpoints beyond pending encounters.
    index = ("ford","hall","shop","inn","west","east","wood","upper","lower","vault","road").index(key)
    return b"FLD1\1\0\0\0" + bytes([profile,index,flags,facing]) + bytes(4) + bytes([x,y])*4 + (100).to_bytes(8,"little")


def native(call):
    def load(blob, profile=1):
        return call(f"load {profile} {blob.hex()}")
    def rejected(row, prior, code):
        require((row["status"], row["event"], row["bytes"]) == (code,0,prior["bytes"]), row)

    for profile in (1,2):
        first = call(f"start {profile}")
        require(first["trail"] == [[15,11],[15,12],[15,13],[15,14]], first)
        before = call("step 0 0")
        rejected(call("step 0 0"), before, 16)  # the tower lantern
        for bad in (bytes(260), bytes(300), bytes(32), field("ford",15,11,0,0,profile)[:-1]):
            rejected(load(bad, profile), before, 12 if len(bad) == 32 else 10)
        rejected(load(field("ford",15,11,0,0,3-profile),profile),before,13)
        for key,x,y,flags in (("ford",15,9,0),("wood",13,12,1),("road",1,4,31),
                              ("vault",7,11,3),("hall",5,8,0)):
            rejected(load(field(key,x,y,0,flags,profile),profile),before,10)
        rejected(load(field("ford",15,11,0,0,profile).replace(b"FLD1\1",b"FLD1\2"),profile),before,11)
        wall = load(field("ford",7,7,0,0,profile),profile)
        require(not wall["status"],wall)
        rejected(call("step 0 0"),wall,16)
        mirror = load(field("lower",4,6,3,3,profile),profile)
        require(not mirror["status"],mirror)
        aligned = call("step 2 0")
        require(aligned["event"]==5 and aligned["flags"]==7,aligned)
        rejected(call("step 2 0"),aligned,28)
        for name, link in WORLD["links"].items():
            a,b = link["ends"]
            for src,dst in ((a,b),(b,a)):
                key,x,y,ax,ay = src
                face = DIR.index((x-ax,y-ay))
                state = load(field(key,ax,ay,face,63,profile),profile)
                require(state["status"] == 0, state)
                rejected(call(f"step 0 {face}"),state,16)
                next_map,tx,ty,nx,ny = dst
                out = call("step 2 0")
                facing = DIR.index((nx-tx,ny-ty))
                want = bytearray(field(next_map,nx,ny,facing,63,profile))
                want[24] = 101
                require((out["status"],out["event"],out["bytes"]) == (0,3,want.hex()),(name,out))
                require(load(want,profile)["bytes"] == out["bytes"],name)
                if name in ("gate","return","seal","barrier") and src==a:
                    flags = {"gate":0,"return":15,"seal":7,"barrier":31}[name]
                    locked = load(field(key,ax,ay,face,flags,profile),profile)
                    require(not locked["status"],locked)
                    rejected(call("step 2 0"),locked,30 if name=="gate" else 23)
        wrong = load(field("upper",20,3,0,3,profile),profile)
        require(not wrong["status"], wrong)
        rejected(call("step 2 0"),wrong,17)
        load(field("wood",13,17,0,1,profile),profile)
        encounter = call("step 0 0")
        require(encounter["event"]==6 and encounter["contact"]==1,encounter)
        rejected(call("step 0 0"),encounter,6)
        rejected(load(bytes.fromhex(encounter["bytes"]),profile),encounter,10)
        require(call("step 3 0")["event"]==7,"retreat")
    print("Both profiles passed 22 directed exits, gates, collision, facing, contact and incompatible saves")


def launch(app, root, steps, capture="", *, cast=False):
    (root/"input.json").write_text(json.dumps(dict(steps=steps,capture=bool(capture),cast=cast)))
    out = root/"output.json"
    out.unlink(missing_ok=True)
    mode = ["--resolution","1280x720"] if capture else ["--headless"]
    # Allow 40 animated steps (160 ms each) on high-refresh displays.
    run = subprocess.run(OFFLINE+[str(app),*mode,"--audio-driver","Dummy","--quit-after","2400"],
                         env=dict(os.environ,CRYSTAL_FIELD_TEST=str(root)),
                         text=True,capture_output=True,timeout=50)
    require(not run.returncode and out.exists() and "ERROR:" not in run.stderr,
            (run.returncode, out.exists(), run.stderr))
    if capture:
        target = ROOT/"build/chapter-01/captures"
        target.mkdir(parents=True,exist_ok=True)
        (root/"field.png").replace(target/(capture+".png"))
    rows = json.loads(out.read_text())
    require(len(rows)==len(steps),"missing input")
    return rows


def desktop(app, call, tmp):
    from verify_journey import pack  # The app saves a journey around the field.
    # Follow the west lane and approach the hall from the south.
    enter = ["k3"]*2 + ["k0"]*2 + ["k3"]*5 + ["k0"]*2 + ["k4"]
    talk = ["k0"]*3 + ["k4","t2"]
    leave = ["k2"]*3 + ["k4"]
    north = ["k2"]*2 + ["k1"]*6 + ["k0"]*8 + ["k1","t0","k4"]
    path = enter + talk + leave + north
    native_rows = []
    call("start 1")
    for key in path:
        d = int(key[1])
        row = call("step 2 0" if d==4 else f"step {int(key[0]=='t')} {d}")
        require(row["status"]==0,(key,row))
        native_rows.append([0,row["event"],row["bytes"],row["map"],row["facing"]])
    require(row["map"]=="wood" and row["flags"]==1,row)
    direct = launch(app,tmp,path,"forest")
    require([r[:5] for r in direct]==native_rows,"packaged and native traces differ")
    require(len(set(tuple(r[5:]) for r in direct if r[3]=="ford"))>1,"camera never followed")
    part = launch(app,tmp,enter+talk+["k6"],"hall")
    require(part[-1][:3]==[0,0,native_rows[len(part)-2][2]],"save changed state")
    slot = tmp/"fading-light-v2-1.field"
    saved = slot.read_bytes()
    require(saved[:8]==b"FLIGHT02" and saved[8:40]==hashlib.sha256(saved[40:]).digest(),"digest")
    (tmp/(slot.name+".tmp")).write_bytes(b"interrupted")
    resumed = launch(app,tmp,["k7"]+leave+north+["k6"])
    require(resumed[0]==part[-1] and part[:-1]+resumed[1:-1]==direct,"restart divergence")
    require(slot.read_bytes()!=saved and Path(str(slot)+".previous").read_bytes()==saved,"backup")
    slot.write_bytes(saved[:-1])
    recovery = launch(app,tmp,["k7","k6"])
    require(recovery==[part[-1],part[-1]] and slot.read_bytes()==saved,"previous-good recovery")
    Path(str(slot)+".damaged").unlink()
    slot.unlink()
    Path(str(slot)+".previous").write_bytes(saved)
    foreign = b"CRYSTAL1"+bytes(292)
    slot.write_bytes(foreign)
    checks = launch(app,tmp,["k7","k6","k9","k6","k8","k7"])
    require([r[0] for r in checks]==[10,10,0,0,0,10] and slot.read_bytes()==foreign,"foreign overwritten")
    require(launch(app,tmp,["k9","k7"])[1][:3]==checks[3][:3],"Enhanced resume")
    # Stage a closed road with the lens but without Sen's hand-in.
    blob = field("wood",25,12,1,31)
    whole = pack(blob)
    slot.write_bytes(b"FLIGHT02"+hashlib.sha256(whole).digest()+whole)
    closed = launch(app,tmp,["k7","k4"])
    require(closed[0][:3]==[0,0,blob.hex()] and closed[1][:3]==[23,0,blob.hex()],"road bypass")
    contact = launch(app,tmp,path+["k0"]*5+["k6","k5"])
    require([r[:2] for r in contact[-3:]]==[[0,6],[10,0],[0,7]],"contact save")
    launch(app,tmp,["k3"]*3,"village")
    print(len(path),"packaged inputs, identical restored suffix and camera, SHA-256",
          hashlib.sha256(bytes.fromhex(direct[-1][2])).hexdigest())
    print("Offline fresh-process saves, damaged primary, interrupted write, two profiles and prototype isolation passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app",type=Path)
    args = parser.parse_args()
    print(subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),flush=True)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        bridge = compile_bridge(root)
        native(bridge)
        if args.app:
            desktop(args.app.resolve(),bridge,root)
