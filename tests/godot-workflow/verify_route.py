"""GW-06: compare the direct Lantern Ford route with a denied gate and retry."""
import argparse
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "chapter-01"))
from verify_field import compile_bridge, require


def route(call, profile, detour, lose_pass):
    state = call(f"start {profile}")
    require(state["profile"] == profile and state["flags"] == 0, "fresh party required")
    inputs = 0
    unavailable = False

    def step(action, direction, event, status=0):
        nonlocal state, inputs
        inputs += 1
        before = state["bytes"]
        x, y = state["trail"][0]
        dx, dy = ((0, -1), (1, 0), (0, 1), (-1, 0))[state["facing"]]
        if unavailable and action == 2 and state["map"] == "hall" and (x+dx, y+dy) == (5, 3):
            # Synthetic broken interaction layer. Only Sen becomes unavailable.
            state = dict(state, status=17, event=0)
        else:
            state = call(f"step {action} {direction}")
        if (state["status"], state["event"]) != (status, event):
            raise SystemExit(f"profile {profile} input {inputs} {state['map']} {state['trail'][0]} "
                             f"expected status/event {status}/{event}, "
                             f"got {state['status']}/{state['event']}")
        if status:
            require(state["bytes"] == before, f"rejection mutated state at input {inputs}")

    def walk(path):
        for direction in path:
            step(0, "NESW".index(direction), 1)

    def at(zone, x, y, flags):
        require((state["map"], state["trail"][0], state["flags"]) == (zone, [x, y], flags),
                f"wrong {zone} checkpoint at input {inputs}")

    at("ford", 15, 11, 0)
    if detour:
        walk("W" + "N"*10 + "E")
        step(1, 0, 2)
        at("ford", 15, 1, 0)
        step(2, 0, 0, 30)
        walk("W" + "S"*8 + "W"*6 + "NN")
    else:
        walk("WWNNWWWWWNN")
    at("ford", 8, 7, 0)
    step(2, 0, 3)
    walk("NNN")
    at("hall", 5, 4, 0)
    if detour:
        step(1, 2, 2)
        step(2, 0, 0, 17)
        unavailable = lose_pass
        step(1, 0, 2)
    step(2, 0, 4)
    at("hall", 5, 4, 1)
    step(2, 0, 0, 17)  # No second pass.
    walk("SSS")
    step(2, 0, 3)
    at("ford", 8, 7, 1)
    walk("SS" + "E"*6 + "N"*8 + "E")
    step(1, 0, 2)
    step(2, 0, 3)
    at("wood", 13, 21, 1)
    print(f"profile {profile} {'retry' if detour else 'direct'}: Reedwood in {inputs} inputs")
    walk("NNNN")
    step(0, 0, 6)
    step(3, 0, 7)
    at("wood", 13, 17, 1)
    require(not state["contact"], "retreat did not clear contact")
    step(0, 0, 6)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lose-pass", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        bridge = compile_bridge(Path(directory))
        for profile in (1, 2):
            route(bridge, profile, False, False)
            route(bridge, profile, True, args.lose_pass)
