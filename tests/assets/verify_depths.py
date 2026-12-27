"""A05-S03 · a native seal crossing with an independent synthetic damage track."""
import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from verify_cave import ROOT, PIN, WORLD, asset_pack, compile_bridge, field, require, stage


def route(call, profile):
    call(f"start {profile}")
    trace = []

    def record(command, event, status=0, label="", damage=0):
        row = call(command)
        require((row["event"], row["status"]) == (event, status), (command, row))
        if status:
            require(row["bytes"] == trace[-1]["row"]["bytes"], row)
        trace.append(dict(command=command, row=row, label=label, damage=damage))
        return row

    def walk(path):
        for step in path:
            record(f"step 0 {'NESW'.index(step)}", 1)

    start = field("lower", 11, 15, 0, 3, profile)
    record(f"load {profile} "+start.hex(), 0, label="entrance")
    walk("NNN"+"W"*7+"NNN"+"EE")
    record("step 0 1", 0, 16, "pool")
    walk("N")
    # Fixed presentation fixture at the bank. No HP or save rule in FLD1.
    record("step 0 1", 0, 16, "lava", damage=2)
    walk("WWNN")
    record("step 1 3", 2, label="mirror")
    left = record("step 2 0", 5)
    require(left["flags"] == 7, left)
    restored = record(f"load {profile} "+left["bytes"], 0, label="restored")
    require(restored["bytes"] == left["bytes"], restored)
    walk("NNN"+"E"*14+"SSS")
    record("step 1 1", 2)
    right = record("step 2 0", 5, label="right")
    require(right["flags"] == 15, right)
    walk("NNN"+"W"*7+"NN")
    record("step 0 0", 0, 16, "seal")
    arrival = record("step 2 0", 3, label="ruin")
    require(arrival["map"] == "vault" and arrival["trail"][0] == [7,11], arrival)
    walk("N"*6)
    end = record("step 2 0", 6, label="contact")
    require(end["contact"] and end["trail"][0] == [7,5], end)
    replay = "".join(f'{s["row"]["bytes"]}/{s["row"]["event"]}/{s["row"]["status"]}/{s["damage"]}\n'
                     for s in trace)
    digest = hashlib.sha256(replay.encode()).hexdigest()
    print(profile, len(trace), "steps", digest)
    return dict(profile=profile, trace=trace, digest=digest,
                grids={k: WORLD["maps"][k]["grid"] for k in ("lower","vault")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--preview", choices=["dim","reduced","low","day"])
    args = parser.parse_args()
    editor = args.godot.resolve()
    require(subprocess.check_output([editor,"--version"], text=True).strip() == PIN, PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-depths-")).resolve()
    require(ROOT not in work.parents, "use TMPDIR outside Git")
    print(work, flush=True)
    call = compile_bridge(work)
    game = stage(work, editor)
    for filename in ("depths.gd","sanctuary.gd"):
        shutil.copy2(ROOT/"art/cave"/filename,game)
    shutil.copy2(Path(__file__).with_name("cave_trial.gd"),game)
    shutil.copy2(Path(__file__).with_name("depths_trial.gd"),game/"main.gd")
    command = [editor,"--path",game,"--audio-driver","Dummy"]
    for profile in (1,2):
        data = route(call, profile)
        (game/"scene.json").write_bytes(asset_pack.canonical(data))
        if args.preview:
            subprocess.run(command+["--",args.preview],check=True,cwd=work)
            return
        result = subprocess.run(command+["--quit-after","2200"],cwd=work,timeout=150,
                                capture_output=True,text=True)
        log = result.stdout+result.stderr
        print(log[:350], [line for line in log.splitlines() if line.startswith('ERROR:')][:16])
        require(not result.returncode and "ERROR:" not in log and "leaked" not in log
                and "A05-S03 passed 8" in log,"depths replay failed")
        files = sorted(game.glob("*.png"))
        require(len(files) == 8*9+2,len(files))
        print(profile,"captures",hashlib.sha256(b"".join(
            hashlib.sha256(f.read_bytes()).digest() for f in files)).hexdigest())
        target = work/str(profile)
        target.mkdir()
        for path in files:
            path.rename(target/path.name)


if __name__ == "__main__":
    main()
