"""Check workflow v1 planning records and the delivered OPT-01 CLI."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).parent
NEEDS = {1: [], 2: [1], 3: [2, 4], 4: [1], 5: [1], 6: [3, 5]}


def exercise(areas, expected, diagnostic=None):
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "mode.py"), *areas, "--expect", expected],
        text=True, capture_output=True, check=False,
    )
    want = (1, "", diagnostic + "\n") if diagnostic else (0, expected + "\n", "")
    actual = (result.returncode, result.stdout, result.stderr)
    if actual != want:
        sys.exit(f"OPT-01 {areas}: expected {want}, got {actual}")


def main():
    ids = [f"OPT-{i:02}" for i in NEEDS]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", nargs="?", choices=ids)
    args = parser.parse_args()
    plan = json.loads((ROOT / "scenarios.json").read_text())
    if plan.pop("version", None) != "workflow/1" or set(plan) != set(ids):
        sys.exit("wrong workflow version or story set")
    for i, key in enumerate(ids, 1):
        row = plan[key]
        if row.get("needs") != [f"OPT-{j:02}" for j in NEEDS[i]]:
            sys.exit(f"{key} prerequisite mismatch")
        if i > 1 and not all(isinstance(row.get(k), str) and row[k].strip()
                             for k in ("accept", "reject")):
            sys.exit(f"{key} missing expected outcome")
    print("workflow/1 plan only: 6 stories, 7 dependencies")
    if args.story in (None, "OPT-01"):
        row = plan["OPT-01"]
        if len(row["accept"]) != 12:
            sys.exit("OPT-01 incomplete mode matrix")
        for areas, mode in row["accept"]:
            exercise(areas, mode)
        exercise(*row["reject"])
        print("OPT-01 CLI: 12 selections passed, save downgrade rejected")


if __name__ == "__main__":
    main()
