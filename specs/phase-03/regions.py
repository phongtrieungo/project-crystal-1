"""Check the Tideway inventory and compile its authored paths for check.py."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
BOUNDARY = [["save", {"slot": 1}, "ok", [], {}], ["restart", {"slot": 1}, "ok", [], {}]]
PROFILES = {"Classic@1": "summit", "Enhanced@1": "redirect"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(data):
    require(data["version"] == 1 and data["pack"] == "tideway@1", "unsupported regional pack")
    places, exits = data["regions"], data["exits"]
    for prefix, count, entries in (("G", 15, places), ("T", 27, exits)):
        ids = {f"{prefix}{i:02}" for i in range(1, count + 1)}
        require(ids == entries.keys(), f"inventory mismatch {sorted(ids ^ entries.keys())}")

    # Ignore locks for connectivity. Each concrete route must also witness legal entry.
    for reverse in (False, True):
        reached = {"G15" if reverse else "G01"}
        while True:
            before = len(reached)
            for name, edge in exits.items():
                require(len(edge) == 5 and edge[4], f"{name} missing expected outcome")
                src, dst = edge[:2]
                require(src in places and dst in places, f"{name} unknown endpoint")
                if reverse:
                    src, dst = dst, src
                if src in reached:
                    reached.add(dst)
            if len(reached) == before:
                break
        missing = sorted(places.keys() - reached)
        require(not missing, f"{'cannot reach ending from' if reverse else 'unreachable'} {missing}")

    for name, (src, dst, mode, gate, delta) in exits.items():
        require(mode in ("walk", "sail"), f"{name} invalid movement")
        require(delta == {"place": dst, "xy": places[dst][1]}, f"{name} wrong arrival")
        require(gate is None or gate in data["start"], f"{name} unknown gate")
    require(set(data["denials"]) == {"T01", "T07", "T13", "T19", "T25", "T27"},
            "incomplete gate inventory")
    for key, code in data["denials"].items():
        require(code and code == f"{exits[key][3]}_required", f"{key} invalid denial")
    for name, rows in data["actions"].items():
        require(rows, f"{name} missing expected outcome")
        for row in rows:
            require(len(row) == 5 and row[2] and isinstance(row[3], list)
                    and isinstance(row[4], dict), f"{name} missing expected outcome")


def compile_cases(data, windward):
    inventory(data)
    cases, segments = {}, {"boundary": BOUNDARY}
    segments.update(data["actions"])
    for key in ("training", "summit", "redirect"):
        segments[key] = windward["segments"][key]

    owner = {"return_harbor": "G04", "return_spire": "G14",
             "training": "G14", "summit": "G14", "redirect": "G14"}
    for number, profile in enumerate(PROFILES, 1):
        for optional in (False, True):
            scenario = f"PH3-A{number + 2 * optional:02}"
            state = dict(data["start"], profile=profile)
            args = {"pack": data["pack"], "profile": profile, "seed": 7}
            segments[profile] = [["start", args, "ok", ["arrived"], state.copy()]]
            path = [profile, "boundary"]
            route = data["route"].copy()
            if optional:
                require("T26" in route, f"{scenario} missing T26")
                index = route.index("T26") + 1
                route[index:index] = data["detour"]
            listed = {key for key in route if key.startswith("T")}
            required = set(data["exits"])
            if not optional:
                required -= {"T21", "T22", "T23", "T24"}
            require(listed == required, f"{scenario} exit mismatch {sorted(required ^ listed)}")
            denied = set()
            endings = 0
            for token in route:
                place = state["place"]
                require(not state["ended"], f"{scenario} after ending")
                if token.startswith(("T", "!")):
                    key = token.lstrip("!")
                    src, _, mode, gate, delta = data["exits"][key]
                    require(place == src and state["xy"] == data["regions"][src][1],
                            f"{key} wrong departure from {place}")
                    blocked = token.startswith("!")
                    require(blocked == bool(gate and not state[gate]), f"{key} gate mismatch")
                    if mode == "sail" and not blocked:
                        require(state["skiff"], f"{key} missing skiff")
                    event = "sailed" if mode == "sail" else "walked"
                    outcome = ([data["denials"][key], [], {}] if blocked
                               else ["ok", [event, "arrived"], delta])
                    segments[token] = [[mode, {"exit": key}, *outcome]]
                    if blocked:
                        denied.add(key)
                    # R02 can load a named entry without implementing earlier rewards.
                    if profile == "Classic@1" and token + "-entry" not in segments:
                        entry = token + "-entry"
                        segments[entry] = [["start", dict(args, fixture=token), "ok",
                                            ["arrived"], state.copy()]]
                        cases.setdefault("PH3-" + key, []).extend([entry, token, "boundary"])
                else:
                    if token == "victory":
                        token = PROFILES[profile]
                    require(place == owner.get(token, token), f"{token} wrong region {place}")
                require(segments.get(token), f"{token} missing expected outcome")
                path.append(token)
                for _, _, code, events, delta in segments[token]:
                    require(not delta.keys() - state.keys(), f"{token} unknown state field")
                    require(code == "ok" or not (events or delta), f"{token} changed on rejection")
                    state.update(delta)
                    endings += events.count("ending")
                if token.startswith("T"):
                    path.append("boundary")
                if optional and profile == "Classic@1":
                    cases.setdefault("PH3-" + state["place"], path.copy())
                    if token.startswith("G") or token == "summit":
                        cases["PH3-" + place] = path.copy()

            require(denied == data["denials"].keys(),
                    f"{scenario} incomplete gate probes")
            require(state["place"] == "G15" and state["ended"] and endings == 1,
                    f"{scenario} G15 missing unique ending")
            require(state["blessing"] == optional and state["coins"] == (7 if optional else 5)
                    and state["draws"] == 2 and state["charges"] == 0 and state["seal"],
                    f"{scenario} wrong ending resources")
            cases[scenario] = path
    return {"version": 1, "cases": cases, "segments": segments}


def load(windward, path=ROOT / "regions.json"):
    return compile_cases(json.loads(path.read_text(encoding="utf-8")), windward)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=ROOT / "regions.json")
    try:
        spec = load(json.loads((ROOT / "cases.json").read_text()), parser.parse_args().inventory)
    except (KeyError, TypeError, ValueError, IndexError) as error:
        sys.exit(f"coverage: {error}")
    print(f"Tideway coverage passed ({len(spec['cases'])} cases, 15 regions, 27 exits, 4 endings)")
