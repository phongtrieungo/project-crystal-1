"""CH01-03 and A02-S04 · challenge the exact atlas exporter used by the offline field."""
from pathlib import Path
import argparse
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from art.roles import heroes
from tools.build_tideway import stage_cast
from verify_field import DIR, compile_bridge, launch, require


def check_source():
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory)
        source = heroes.sources()
        actor = next(a for a in source["assets"] if a["id"] == "folk.merchant")
        frame = actor["frames"].pop()
        try:
            stage_cast(target, source)
        except ValueError as error:
            if str(error) != "folk.merchant: missing frame 47":
                raise
            print("Rejected", error)
        else:
            raise AssertionError("missing east settle accepted")
        actor["frames"].append(frame)
        stage_cast(target, source)
        print("Cast compiled with all frames")


def replay(app, root, call, profile, reduced, route, label):
    state = call(f"start {profile}")
    keys = [f"k{7 + profile}"] + (["k10"] if reduced else [])
    expected = []
    faces = [0] * 4
    # Uppercase moves, lowercase turns, U uses the facing tile.
    for op in route:
        old = state
        d = "NESW".find(op.upper())
        if op == "U":
            command = "step 2 0"
            keys.append("k4")
        else:
            command = f"step {int(op.islower())} {d}"
            keys.append(("t" if op.islower() else "k") + str(d))
        state = call(command)
        require(state["status"] == 0, (label, op, state))
        if state["event"] == 3:
            faces = [state["facing"]] * 4
        else:
            for i, (a, b) in enumerate(zip(old["trail"], state["trail"])):
                if a != b:
                    faces[i] = DIR.index((b[0]-a[0], b[1]-a[1]))
            faces[0] = state["facing"]
        expected.append((state, faces.copy()))
    mode = "reduced" if reduced else "full"
    rows = launch(app, root, keys, f"{label}-{mode}" if profile == 1 else "", cast=True)
    if label == "sen" and profile == 1:
        for d in range(4):
            (root / f"turn-{d}.png").replace(
                ROOT / f"build/chapter-01/captures/facing-{mode}-{d}.png")
    party = ["hero_" + key for key in ("ira", "neri", "toma", "vale")]
    residents = {"hall":"sen", "shop":"merchant", "inn":"host",
                 "west":"boatman", "east":"lamplighter"}
    require(rows[0][-1][-1][0][1] == 25, "north idle blink")
    stride = 0
    for step, ((state, faces), row) in enumerate(zip(expected, rows[-len(route):], strict=True)):
        require(row[:5] == [state[k] for k in ("status","event","bytes","map","facing")],
                (mode, step, "native divergence"))
        poses = row[-1]
        if state["event"] == 3:
            stride = 0
        settled = poses[4]
        ids = party.copy()
        if state["map"] in residents:
            ids.append("folk_" + residents[state["map"]])
        require([p[0] for p in settled] == ids, (mode, step, settled))
        for i, face in enumerate(faces):
            _, frame, x, z, offset, scale = settled[i]
            cell = state["trail"][i]
            spread = (0, 0.62, -0.62, 1.24)[state["trail"][:i].count(cell)]
            require(abs(x-cell[0]-0.5-spread) < 0.001 and abs(z-cell[1]-0.5+spread) < 0.001
                    and offset == [0, 30] and scale == 1/32, (step, settled[i]))
            require(frame // 12 == [2,3,0,1][face], (mode, step, face, frame))
        if reduced:
            require(all(p == settled for p in poses) and all(a[1] % 12 == 0 for a in settled),
                    (mode, step, poses))
        elif state["event"] == 1:
            # Alternate feet on each tile. A snap or a new map restarts on the same foot.
            first = 2 if stride % 2 == 0 else 6
            require([p[0][1] % 12 for p in poses[:4]] == [first+n for n in range(4)], (mode, step, poses))
            stride += 1
        elif state["event"] == 2:
            require([poses[i][0][1] % 12 for i in (0, 2)] == [10,11], "turn")
    require(state["map"] == ("hall" if label == "sen" else label), "wrong resident")
    if label == "shop":
        require(settled[4][1] // 12 == 3, "merchant must face east")
    if label == "sen":
        require(state["event"] == 4 and settled[4][1] // 12 == 0, "Sen facing and pass")
    print(profile, mode, label, len(route), "inputs matched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path)
    args = parser.parse_args()
    check_source()
    if args.app:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            call = compile_bridge(root)
            for profile in (1, 2):
                for reduced in (False, True):
                    for label, route in (
                        ("sen", "WWSSEENNeswnWWNNWWWWWNNUNNNU"),
                        ("shop", "EENNEEEENNUEENNNNNW"),
                        ("inn", "WWWWWWWWSSSWWWnU"),
                        ("west", "SSSSSWWWWWnU"),
                        ("east", "EEEEEEESSSSEEEnU"),
                    ):
                        replay(args.app.resolve(), root, call, profile, reduced, route, label)
