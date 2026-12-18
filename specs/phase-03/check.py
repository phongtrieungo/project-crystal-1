"""Compare full campaign projections against hand-authored transition deltas."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

import regions


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def expand(spec, name):
    steps, expected = [], []
    state = {}
    for segment in spec["cases"][name]:
        for op, args, code, events, changes in spec["segments"][segment]:
            if op == "start":
                state = {}
            elif changes.keys() - state.keys():
                raise ValueError(f"unknown fields in {segment}")
            if code != "ok" and (events or changes):
                raise ValueError(f"rejection changes state or events in {segment}")
            state = {**state, **changes}
            steps.append({"op": op, "args": args})
            expected.append({"code": code, "events": events, "state": state})
    return {"version": spec["version"], "steps": steps}, expected


def compare(request, expected, rows):
    if not isinstance(rows, list):
        raise ValueError("expected an array")
    for i, (step, want) in enumerate(zip(request["steps"], expected)):
        got = rows[i] if i < len(rows) else None
        if wire(got) != wire(want):
            raise ValueError(f"step {i+1} ({step['op']}): expected {wire(want)}, received {wire(got)}")
    if len(rows) != len(expected):
        raise ValueError(f"unexpected results after step {len(expected)}")


def self_test(request, expected):
    rows = json.loads(wire(expected))
    compare(request, expected, rows)
    for i, row in enumerate(rows):
        for field in ("code", "events", "state"):
            broken = rows.copy()
            broken[i] = {**row, field: None}
            try:
                compare(request, expected, broken)
            except ValueError as error:
                if str(error).startswith(f"step {i+1} ("):
                    continue
                raise
            raise ValueError(f"missed mutation of {field} at step {i+1}")


def main():
    spec = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    try:
        regional = regions.load(spec)
    except (KeyError, TypeError, ValueError, IndexError) as error:
        parser.error(f"coverage: {error}")
    available = [*spec["cases"], *regional["cases"]]
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--case", action="append", choices=available)
    selection.add_argument("--suite", choices=("travel", "regional", "all"))
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("adapter", nargs="*")
    args = parser.parse_args()
    if bool(args.adapter) == args.self_test:
        parser.error("choose --self-test or an adapter command after --")
    if wire(spec["version"]) != "1":
        parser.error("unsupported version")
    selected = args.case or (available if args.self_test else spec["cases"])
    if args.suite == "all":
        selected = available
    elif args.suite in ("travel", "regional"):
        selected = [key for key in regional["cases"]
                    if args.suite == "regional" or key.startswith("PH3-T")]
    for name in selected:
        context = name
        try:
            request, expected = expand(regional if name in regional["cases"] else spec, name)
            if args.self_test:
                self_test(request, expected)
            else:
                for run in (1, 2):
                    context = f"{name} run {run}"
                    result = subprocess.run(args.adapter, input=wire(request), text=True,
                                            capture_output=True, timeout=60)
                    if result.returncode:
                        raise ValueError(f"adapter exited {result.returncode}: {result.stderr.strip()}")
                    compare(request, expected, json.loads(result.stdout))
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            print(f"{context}: {error}", file=sys.stderr)
            return 1
        mode = "self-test" if args.self_test else "adapter"
        print(f"{name} {mode} passed ({len(expected)} steps)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
