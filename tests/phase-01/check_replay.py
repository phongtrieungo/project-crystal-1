"""Verify TRACE-01 hashes and ordered events across fresh adapter processes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

CASES = Path(__file__).resolve().parents[2] / "specs/phase-01/cases.json"
CASE = "TRACE-01"
MODES = {"world": 1, "battle": 2}


def expected_trace(steps):
    trace = []
    for step in steps:
        expected = step["expect"]
        state = expected.get("snapshot", expected)
        tick = state["tick"]
        data = struct.pack("<8I", 1, 1, 1, tick, state["x"], MODES[state["mode"]],
                           state["rng"], state["target_hp"])
        trace.append({
            "tick": tick,
            "state_hash": hashlib.sha256(data).hexdigest(),
            "events": [{"kind": kind, "tick": tick} for kind in expected.get("events", [])],
        })
    return trace


def compare(expected, actual, case=CASE):
    def require(tick, field, wanted, seen):
        if wanted != seen:
            raise ValueError(f"{case} tick {tick} {field}: expected {wanted!r}, got {seen!r}")

    for want, got in zip(expected, actual):
        tick = want["tick"]
        require(tick, "tick", tick, got["tick"])
        require(tick, "state_hash", want["state_hash"], got["state_hash"])
        require(tick, "events.length", len(want["events"]), len(got["events"]))
        for index, (want_event, got_event) in enumerate(zip(want["events"], got["events"])):
            for field in ("kind", "tick"):
                require(tick, f"events[{index}].{field}", want_event[field], got_event[field])
    if len(expected) != len(actual):
        extra = expected if len(expected) > len(actual) else actual
        require(extra[min(len(expected), len(actual))]["tick"], "trace.length",
                len(expected), len(actual))


def run_adapter(adapter, request, delay_ms):
    run = subprocess.run([adapter, "--trace", "--tick-delay-ms", str(delay_ms)], input=request,
                         text=True, capture_output=True, timeout=60)
    if run.returncode:
        raise ValueError(f"adapter exited {run.returncode}: {run.stderr.strip()}")
    return json.loads(run.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reverse-events-at", type=int, metavar="TICK",
                        help="inject an event-order fault into the paced run")
    parser.add_argument("adapter")
    args = parser.parse_args()
    try:
        spec = json.loads(CASES.read_text())
        steps = spec["cases"][CASE]
        request = json.dumps({"version": spec["version"],
                              "steps": [{"op": step["op"], "args": step["args"]} for step in steps]})
        fast = run_adapter(args.adapter, request, 0)
        paced = run_adapter(args.adapter, request, 10)
        compare(expected_trace(steps), fast)
        if args.reverse_events_at is not None:
            row = next((row for row in paced if row["tick"] == args.reverse_events_at), None)
            if row is None or len(row["events"]) < 2:
                raise ValueError("fault injection requires a tick with at least two events")
            row["events"].reverse()
        compare(fast, paced)
    except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{CASE}: canonical hashes and ordered events match at {len(fast)} ticks (0 and 10 ms pacing)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
