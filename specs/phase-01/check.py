"""Run a headless adapter once per scenario. Only inputs cross the process boundary."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

CASES = Path(__file__).with_name("cases.json")


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def verify(actual, expected):
    if not isinstance(actual, list) or len(actual) != len(expected):
        raise ValueError("wrong result count")
    for i, (got, want) in enumerate(zip(actual, expected), 1):
        if wire(got) != wire(want):
            raise ValueError(f"step {i}: expected {wire(want)}, received {wire(got)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--case", action="append")
    parser.add_argument("adapter", nargs="*")
    args = parser.parse_args()
    if bool(args.adapter) == args.self_test:
        parser.error("choose --self-test or an adapter command")
    spec = json.loads(CASES.read_text())
    if spec["version"] != 1:
        raise ValueError("unsupported contract")
    for name in args.case or spec["cases"]:
        rows = spec["cases"][name]
        expected = [r["expect"] for r in rows]
        inputs = [{"op": r["op"], "args": r["args"]} for r in rows]
        if args.self_test:
            verify(json.loads(wire(expected)), expected)
            for i in range(len(rows)):
                changed = expected.copy()
                changed[i] = None
                try:
                    verify(changed, expected)
                except ValueError:
                    continue
                raise ValueError("missed changed result")
        else:
            for _ in range(2):
                r = subprocess.run(args.adapter, input=wire({"version": 1, "steps": inputs}),
                                   text=True, capture_output=True, check=True, timeout=60)
                try:
                    verify(json.loads(r.stdout), expected)
                except ValueError as exc:
                    sys.exit(f"{name}: {exc}")
        print(name, "oracle self-test passed" if args.self_test else "adapter passed")


if __name__ == "__main__":
    main()
