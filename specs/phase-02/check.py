"""Compare independent Phase 02 adapter runs with the opening-slice contract."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

CASES = Path(__file__).with_name("cases.json")


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def verify(actual, expected, steps):
    if not isinstance(actual, list) or len(actual) != len(expected):
        raise ValueError(f"expected {len(expected)} results")
    for index, (got, want) in enumerate(zip(actual, expected)):
        if wire(got) != wire(want):
            raise ValueError(
                f"step {index + 1} ({steps[index][0]}): "
                f"expected {wire(want)}, received {wire(got)}"
            )


def self_test(expected, steps):
    verify(json.loads(wire(expected)), expected, steps)
    for index, row in enumerate(expected):
        changed = expected.copy()
        changed[index] = {**row, "code": "injected_failure"}
        try:
            verify(changed, expected, steps)
        except ValueError as error:
            if str(error).startswith(f"step {index + 1} ("):
                continue
            raise
        raise ValueError("missed changed result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--case", action="append")
    parser.add_argument("adapter", nargs="*")
    args = parser.parse_args()
    if bool(args.adapter) == args.self_test:
        parser.error("choose --self-test or an adapter command after --")

    spec = json.loads(CASES.read_text(encoding="utf-8"))
    if type(spec["version"]) is not int or spec["version"] != 1:
        parser.error("unsupported contract")
    names = args.case or spec["cases"]
    for name in names:
        if name not in spec["cases"]:
            parser.error(f"unknown scenario {name}")

    for name in names:
        segments = spec["cases"][name]
        steps = [row for segment in segments for row in spec["segments"][segment]]
        expected = [result for _, _, result in steps]
        request = {
            "version": spec["version"],
            "steps": [{"op": op, "args": params} for op, params, _ in steps],
        }
        try:
            if args.self_test:
                self_test(expected, steps)
            else:
                for run in (1, 2):
                    result = subprocess.run(
                        args.adapter, input=wire(request), text=True,
                        capture_output=True, timeout=60,
                    )
                    if result.returncode:
                        raise ValueError(f"run {run}: adapter exited {result.returncode}: {result.stderr.strip()}")
                    try:
                        verify(json.loads(result.stdout), expected, steps)
                    except ValueError as error:
                        raise ValueError(f"run {run}: {error}") from error
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            print(f"{name}: {error}", file=sys.stderr)
            return 1
        print(f"{name}: {'oracle self-test passed' if args.self_test else 'adapter passed'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
