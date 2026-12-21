"""Offline GW-01 plan validation and comparison of recorded workflow decisions."""

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
VERSION = "godot-workflow/1"
# Independent inventory from #215. Never derive requirements from a candidate plan.
# issue, direct blocker issues, specialist (if any), required scenario topics
CONTRACT = {
    "GW-01": (216, (), None, "contract"),
    "GW-02": (217, (216,), "godot-game-dev", "scene"),
    "GW-03": (218, (216,), "godot-hd2d-art", "composition"),
    "GW-04": (219, (216,), "godot-game-testing", "evidence"),
    "GW-05": (220, (217, 218), "godot-animation", "motion"),
    "GW-06": (221, (216,), "jrpg-game-design", "route"),
    "GW-07": (222, (217,), "godot-ui-ux", "focus"),
    "GW-08": (223, (219,), "godot-performance", "profile"),
    "GW-09": (224, (217,), "godot-audio", "audio"),
    "GW-10": (225, (217, 218, 219), None, "party battle mixed docs"),
    "GW-11": (226, (218, 219), None, "capture"),
    "GW-12": (227, (219, 221, 225, 226), None, "review checks"),
    "GW-13": (228, (220, 222, 223, 224, 227), None, "exit"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate key: {key}")
        obj[key] = value
    return obj


def keys(obj, expected, label):
    require(isinstance(obj, dict), f"{label}: expected object")
    diff = set(expected) ^ obj.keys()
    if diff:
        name = min(diff)
        problem = "unexpected" if name in obj else "missing"
        raise ValueError(f"{label}: {problem} {name}")


def load(path, fields):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    keys(data, {"version", *fields}, path.name)
    require(data["version"] == VERSION, f"{path.name}: wrong version")
    return data


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def check_plan(path):
    stories = load(path, ["stories"])["stories"]
    keys(stories, CONTRACT, "stories")
    for code, (issue, _, skill, _) in CONTRACT.items():
        row = stories[code]
        fields = {"issue", "owner", "requires"}
        if skill:
            fields.add("skill")
        keys(row, fields, code)
        require(row.get("skill") == skill, f"{code}: expected skill {skill}")
        require(type(row["issue"]) is int and row["issue"] == issue, f"{code}: expected #{issue}")
        require(nonempty(row["owner"]), f"{code}: missing owner")
        deps = row["requires"]
        require(isinstance(deps, list) and all(nonempty(d) and d in stories for d in deps),
                f"{code}: invalid blocker")
        require(len(deps) == len(set(deps)), f"{code}: duplicate blocker")

    def visit(code, path):
        if code in path:
            raise ValueError("circular blocker: " + " -> ".join((*path, code)))
        if code not in done:
            for dep in stories[code]["requires"]:
                visit(dep, (*path, code))
            done.add(code)

    done = set()
    for code in CONTRACT:
        visit(code, ())
    for code, (_, blockers, _, _) in CONTRACT.items():
        actual = {stories[dep]["issue"] for dep in stories[code]["requires"]}
        require(actual == set(blockers), f"{code}: expected blockers {sorted(blockers)}")
    if path != ROOT / "plan.json":
        reference = load(ROOT / "plan.json", ["stories"])["stories"]
        for code, row in stories.items():
            require(row["owner"] == reference[code]["owner"],
                    f"{code}: owner differs from reference")
    return stories


def scenarios(path):
    cases = load(path, ["cases"])["cases"]
    required = {f"{code}/{topic}" for code, (_, _, _, topics) in CONTRACT.items()
                for topic in topics.split()}
    keys(cases, required, "scenarios")
    seen = set()
    for name, pair in cases.items():
        keys(pair, {"accept", "reject"}, name)
        for expected, text in pair.items():
            require(nonempty(text), f"{name}/{expected}: empty input")
            normalized = " ".join(text.split()).casefold()
            require(normalized not in seen, f"{name}/{expected}: repeated input")
            seen.add(normalized)
    if path != ROOT / "scenarios.json":
        reference = load(ROOT / "scenarios.json", ["cases"])["cases"]
        for name, pair in cases.items():
            require(pair == reference[name], f"{name}: inputs differ from reference")
    return cases


def compare(path, cases, scope):
    report = load(path, ["revision", "environment", "results"])
    revision = report["revision"]
    require(nonempty(revision) and re.fullmatch("[0-9a-f]{40}", revision),
            "report: expected full revision")
    require(nonempty(report["environment"]), "report: missing environment")
    results = report["results"]
    expected = {f"{name}/{decision}": decision for name, pair in cases.items()
                if scope is None or name.startswith(scope + "/") for decision in pair}
    keys(results, expected, "results")
    for name, decision in expected.items():
        row = results[name]
        keys(row, {"decision", "evidence"}, name)
        require(row["decision"] == decision, f"{name}: expected {decision}")
        require(nonempty(row["evidence"]), f"{name}: missing evidence")
    print(f"{scope or 'All stories'}: {len(expected)} decisions match at {revision}. "
          "Inspect evidence separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--plan", action="store_true")
    modes.add_argument("--case", choices=CONTRACT)
    modes.add_argument("--all", action="store_true")
    parser.add_argument("--manifest", type=Path, default=ROOT / "plan.json")
    parser.add_argument("--scenarios", type=Path, default=ROOT / "scenarios.json")
    parser.add_argument("report", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        stories = check_plan(args.manifest)
        cases = scenarios(args.scenarios)
        if args.plan or (args.case == "GW-01" and args.report is None):
            require(args.report is None, "--plan does not evaluate reports")
            links = sum(len(row["requires"]) for row in stories.values())
            skills = sum("skill" in row for row in stories.values())
            print(f"GW-01: {len(stories)} stories, {links} dependencies, {skills} skills, "
                  f"{len(cases)} scenario pairs. Plan only.")
        else:
            require(args.report is not None, "decision report required")
            compare(args.report, cases, args.case)
    except (OSError, ValueError) as error:
        print(f"GW: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
