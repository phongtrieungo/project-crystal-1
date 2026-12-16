"""Check Phase 04 report coverage and consistency. Evidence still needs review."""

import argparse
import json
from pathlib import Path
import re
import sys

TARGETS = dict(zip(("PH4-T01", "PH4-T02", "PH4-T03", "PH4-T04", "PH4-T05", "PH4-T06"),
                   ("macOS", "Windows", "Linux", "Android", "iOS", "Web")))
SHARED = ("PH4-S02", "PH4-S03", "PH4-S04", "PH4-S05", "PH4-S06")
RELEASE = ("PH4-R01", "PH4-R02", "PH4-R03")
CASES = (*SHARED, *TARGETS, *RELEASE)
CHECKS = ("install", "controls", "storage", "offline", "replay", "accessibility", "performance")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(report, case=None):
    require(isinstance(report, dict) and type(report.get("version")) is int
            and report["version"] == 1, "expected report version 1")
    sha = report.get("revision")
    require(isinstance(sha, str) and re.fullmatch("[0-9a-f]{40}", sha), "invalid revision")
    rows = report.get("cases")
    require(isinstance(rows, dict) and set(rows) <= set(CASES), "unknown or missing cases")
    if case in RELEASE:
        needed = (*SHARED, *TARGETS, *RELEASE[:RELEASE.index(case) + 1])
    else:
        needed = (case,) if case else CASES
    qualified = []
    for key in needed:
        row = rows.get(key)
        require(isinstance(row, dict), f"{key}: missing evidence")
        require(row.get("revision") == sha, f"{key}: revision mismatch")
        require(isinstance(row.get("evidence"), str) and row["evidence"].strip(),
                f"{key}: missing evidence reference")
        if key not in TARGETS:
            require(row.get("status") == "pass", f"{key}: unresolved gate")
            continue
        require(row.get("target") == TARGETS[key], f"{key}: wrong target")
        if row.get("status") == "excluded":
            for field in ("reason", "owner"):
                require(isinstance(row.get(field), str) and row[field].strip(),
                        f"{key}: missing exclusion {field}")
            continue
        require(row.get("status") == "pass", f"{key}: unresolved target")
        for field in ("device", "build"):
            require(isinstance(row.get(field), str) and row[field].strip(), f"{key}: missing {field}")
        for check in CHECKS:
            require(row.get(check) is True, f"{key}: {check} failed or missing")
        qualified.append(TARGETS[key])
    if "PH4-R02" in needed:
        require(qualified, "PH4-R02: no qualifying target")
        require(rows["PH4-R02"].get("supported") == qualified, "PH4-R02: support list mismatch")
    return qualified


def self_test(report):
    validate(report)
    for key in CASES:
        rows = report["cases"].copy()
        del rows[key]
        reject({**report, "cases": rows}, f"{key}: missing evidence")
    for key, change, reason in (
        ("PH4-T01", {"storage": False}, "storage failed or missing"),
        ("PH4-T02", {"owner": ""}, "missing exclusion owner"),
        ("PH4-R01", {"revision": "b" * 40}, "revision mismatch"),
        ("PH4-R02", {"supported": ["Web"]}, "support list mismatch"),
    ):
        rows = report["cases"].copy()
        rows[key] = {**rows[key], **change}
        reject({**report, "cases": rows}, f"{key}: {reason}")
    print("PH4-S01 passed with synthetic evidence only")


def reject(report, expected):
    try:
        validate(report)
    except ValueError as exc:
        if str(exc) == expected:
            return
        raise
    raise ValueError(f"missed failure: {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("report", nargs="?", type=Path)
    args = parser.parse_args()
    if args.self_test == bool(args.report) or (args.self_test and args.case):
        parser.error("choose --self-test or a report with optional --case")
    try:
        path = args.report or Path(__file__).with_name("synthetic.json")
        report = json.loads(path.read_text(encoding="utf-8"))
        if args.self_test:
            self_test(report)
        else:
            targets = validate(report, args.case)
            print("Report consistent. Passing target rows:", ", ".join(targets) or "none")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
