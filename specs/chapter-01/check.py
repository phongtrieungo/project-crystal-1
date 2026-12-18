"""Validate the CH01-01 design records. No game runtime or network required."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
IDS = [f"CH01-{n:02}" for n in range(1, 13)]
PLAYTESTS = ["PT-01", "PT-02", "PT-03", "PT-04"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(plan):
    require(plan["version"] == 1 and plan["pack"] == "fading-light@1", "unknown chapter")
    cases = plan["cases"]
    for key in IDS:
        require(key in cases, f"missing scenario {key}")
    require(set(cases) == set(IDS), "unexpected scenario")
    known = {99, 138, 139, 141, 145, 146, 150, 151, 160, 163}
    for key, issue in zip(IDS, range(194, 206)):
        case = cases[key]
        require(case["issue"] == issue and case["title"].strip(), f"{key} issue or title")
        deps = case["requires"]
        require(deps and deps == sorted(set(deps)) and set(deps) <= known,
                f"{key} invalid, duplicate or forward dependency")
        require(len(case["checks"]) == 2 and all(c.strip() for c in case["checks"]),
                f"{key} missing observations")
        known.add(issue)
    # Every chapter assignment must feed the final playtest, directly or transitively.
    reachable = {205}
    for key in reversed(IDS):
        case = cases[key]
        require(case["issue"] in reachable, f"{key} disconnected from CH01-12")
        reachable.update(case["requires"])
    tests = plan["playtests"]
    for key in PLAYTESTS:
        require(tests.get(key), f"missing checkpoint {key}")
    require(set(tests) == set(PLAYTESTS), "unexpected checkpoint")
    require(sorted(s for group in tests.values() for s in group) == IDS[1:],
            "each delivery needs one primary playtest")
    for key, owner in zip(PLAYTESTS, ("CH01-06", "CH01-11", "CH01-08", "CH01-12")):
        require(owner in tests[key], f"{key} missing {owner}")


def quest(trace):
    """Check milestone outcomes, excluding movement, battle math and non-quest income."""
    require(trace["columns"] == ["action", "event", "lens_count", "road_open", "reward_coins", "complete"],
            "unknown quest columns")
    permit = won = restored = complete = False
    mirrors = set()
    coverage = set()
    for step, row in enumerate(trace["steps"], 1):
        action, event, lens, road, reward, ended = row
        where = f"CH01-01 step {step} ({action})"
        if action == "talk":
            if not permit:
                permit, want = True, "pass_received"
            elif not won:
                want = "directions"
            elif not restored:
                restored, want = True, "restored"
            else:
                want = "greeting"
        elif action in ("left", "right"):
            require(permit, where + " missing forest pass")
            want = "unchanged" if action in mirrors else "aligned"
            mirrors.add(action)
        elif action in ("win", "lose"):
            if len(mirrors) < 2:
                want = "blocked"
            elif won:
                want = "cleared"
            elif action == "lose":
                want = "defeat"
            else:
                won, want = True, "lens_received"
        elif action == "stay":
            want = "unchanged"
        elif action == "depart":
            if not restored:
                want = "blocked"
                if won:
                    coverage.add("blocked_with_lens")
            elif complete:
                want = "finished"
            else:
                complete, want = True, "completed"
        else:
            raise ValueError(where + " unknown action")
        for field, got, expected in (
            ("event", event, want), ("lens", lens, int(won and not restored)),
            ("road", road, restored), ("reward", reward, 9 if restored else 0),
            ("complete", ended, complete),
        ):
            require(type(got) is type(expected) and got == expected,
                    f"{where} {field} expected {expected}, got {got}")
        coverage.add(want)
    for outcome in ("defeat", "cleared", "blocked_with_lens", "greeting", "finished"):
        require(outcome in coverage, f"CH01-01 missing {outcome}")


def self_test(plan, trace):
    for field, expected in (("road_open", "step 9 (win) road"), ("reward_coins", "step 13 (talk) reward"),
                            ("PT-03", "missing checkpoint PT-03"), ("dependency", "CH01-02 invalid")):
        bad, journey = deepcopy(plan), deepcopy(trace)
        if field == "PT-03":
            del bad["playtests"][field]
        elif field == "dependency":
            bad["cases"]["CH01-02"]["requires"] = [205]
        else:
            index, value = (8, True) if field == "road_open" else (12, 18)
            journey["steps"][index][journey["columns"].index(field)] = value
        try:
            inventory(bad)
            quest(journey)
        except ValueError as error:
            require(expected in str(error), f"unexpected diagnostic {error}")
            print("Rejected", error)
        else:
            raise ValueError(f"missed {field}")
    reverse = deepcopy(trace)
    for row in reverse["steps"]:
        row[0] = {"left": "right", "right": "left"}.get(row[0], row[0])
    quest(reverse)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=IDS)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    plan = json.loads((ROOT / "cases.json").read_text())
    trace = json.loads((ROOT / "quest.json").read_text())
    if args.self_test:
        self_test(plan, trace)
    inventory(plan)
    quest(trace)
    if args.case in (None, "CH01-02"):
        import topology
        topology.check(args.self_test)
    for key in [args.case] if args.case else IDS:
        print(key, plan["cases"][key]["title"])
    print("Planning checks passed. Gameplay untested.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
        sys.exit(f"Chapter 01 check failed: {exc}")
