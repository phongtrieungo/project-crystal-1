"""Exercise a real fresh-process restore and previous-good checkpoint recovery."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from check_replay import CASES, compare


def run(adapter, steps, *flags):
    request = {"version": 1, "steps": [{"op": s["op"], "args": s["args"]} for s in steps]}
    result = subprocess.run([adapter, *flags], input=json.dumps(request), capture_output=True,
                            text=True, timeout=60)
    if result.returncode != 0:
        raise ValueError(f"adapter exited {result.returncode}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def check_suffix(adapter, trace, save):
    uninterrupted = run(adapter, trace, "--trace")
    restored = run(adapter, save, "--trace")
    # The restored boundary has no new events. Past events were already drained.
    suffix = uninterrupted[-2:]
    suffix[0] = {**suffix[0], "events": []}
    compare(suffix, restored[4:], case="SAVE-01")
    print("SAVE-01: restored primary matches TRACE-01 hashes at ticks 3 and 4; tick 4 events match")


def check_backup(adapter, steps):
    steps = [*steps[:4], {"op": "save", "args": {"slot": "A"}}]
    with tempfile.TemporaryDirectory(prefix="crystal-corrupt-primary-") as directory:
        path = Path(directory)
        flags = ("--slot-dir", directory)
        if run(adapter, steps, *flags)[-1] != "saved":
            raise ValueError("backup check could not commit the newest checkpoint")
        primary = path / "A.checkpoint"
        corrupt = bytearray(primary.read_bytes())
        corrupt[-1] ^= 1
        primary.write_bytes(corrupt)
        restore = [{"op": "restore", "args": {"slot": "A"}}]
        expected = steps[1]["expect"]["snapshot"]
        if run(adapter, restore, *flags) != [expected]:
            raise ValueError("corrupt primary did not recover the previous-good checkpoint")
        # The recovery read leaves the corrupt primary untouched for diagnosis.
        if primary.read_bytes() != corrupt:
            raise ValueError("restore unexpectedly changed the persisted primary")
    print("SAVE-03: corrupt committed primary recovered previous-good tick 1 in a fresh process")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adapter")
    args = parser.parse_args()
    try:
        cases = json.loads(CASES.read_text())["cases"]
        check_suffix(args.adapter, cases["TRACE-01"], cases["SAVE-01"])
        check_backup(args.adapter, cases["SAVE-03"])
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
