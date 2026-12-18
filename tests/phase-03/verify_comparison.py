"""PH3-V01. Check the public disposition against the compiled campaign inventory."""

import json
from pathlib import Path
import sys

SPEC = Path(__file__).resolve().parents[2] / "specs/phase-03"
sys.path.insert(0, str(SPEC))
import regions


def reconcile(record, cases):
    if record.keys() != {"pack", "original_only"} or record["pack"] != "tideway@1":
        raise ValueError("unexpected disposition or pack")
    groups = record["original_only"]
    categories = {"regions": "G", "exits": "T", "journeys": "A"}
    if groups.keys() != categories.keys():
        raise ValueError("unexpected disposition groups")
    remaining = {"PV-TW1-" + case.removeprefix("PH3-") for case in cases}
    for group, prefix in categories.items():
        for key in groups[group]:
            if key not in remaining or not key.startswith("PV-TW1-" + prefix):
                raise ValueError(f"unexpected, misplaced or duplicate ID {key}")
            remaining.remove(key)
    if remaining:
        raise ValueError(f"missing disposition {min(remaining)}")


def main():
    cases = regions.load(json.loads((SPEC / "cases.json").read_text()))["cases"]
    record = json.loads((SPEC / "comparison.json").read_text())
    reconcile(record, cases)
    for change, key in (("omit", "PV-TW1-T26"), ("duplicate", "PV-TW1-G01"),
                        ("foreign", "PV-TW1-A05")):
        broken = json.loads(json.dumps(record))["original_only"]
        if change == "omit":
            broken["exits"].remove(key)
        elif change == "duplicate":
            broken["regions"].append(key)
        else:
            broken["journeys"].append(key)
        try:
            reconcile({**record, "original_only": broken}, cases)
        except ValueError as error:
            if key not in str(error):
                raise
            print(f"{change} detected: {error}")
        else:
            raise ValueError(f"missed {change} of {key}")
    reconcile(record, cases)
    print(json.dumps({"inapplicable": len(cases), "exact_matches_claimed": 0,
                      "missing_dispositions": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
