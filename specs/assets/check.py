"""Validate original asset evidence references without reading any media."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent


def read(path, key):
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or type(data.get("version")) is not int
            or data["version"] != 1 or not isinstance(data.get(key), dict)):
        raise ValueError(f"expected version 1 with {key}")
    return data[key]


def dependencies(cases, target):
    ordered = []
    visiting = set()

    def visit(key):
        if key in visiting or key not in cases:
            raise ValueError(f"invalid dependency: {key}")
        if key not in ordered:
            visiting.add(key)
            for parent in cases[key]["requires"]:
                visit(parent)
            visiting.remove(key)
            ordered.append(key)

    visit(target)
    return ordered


def validate(cases, target, records):
    if records.keys() - cases.keys():
        raise ValueError("unknown scenario in report")
    for key in dependencies(cases, target):
        row = records.get(key)
        if not isinstance(row, dict):
            raise ValueError(f"{key}: missing record")
        if row.get("origin") not in ("project-original", "project-generated"):
            raise ValueError(f"{key}: invalid origin")
        # Generated art names its record. Hand-drawn art has none.
        named = isinstance(row.get("generation"), str) and bool(row["generation"].strip())
        if named != (row["origin"] == "project-generated"):
            raise ValueError(f"{key}: origin and generation record disagree")
        for field in ("author", "sources", "rights", "evidence", "negative"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"{key}: missing {field}")
        if row.get("result") != "pass":
            raise ValueError(f"{key}: unresolved result")


def self_test(cases):
    example = read(ROOT / "example.json", "records")["A01-S01"]
    records = dict.fromkeys(cases, example)
    for key in cases:
        validate(cases, key, records)
        validate(cases, key, {**records, key: {**example, "origin": "project-generated", "generation": "record.json"}})
        for row, diagnostic in (
            (None, "missing record"),
            ({**example, "origin": "unknown"}, "invalid origin"),
            ({**example, "origin": "project-generated"}, "origin and generation record disagree"),
            ({**example, "generation": "record.json"}, "origin and generation record disagree"),
            ({**example, "sources": ""}, "missing sources"),
            ({**example, "result": "pending"}, "unresolved result"),
        ):
            try:
                validate(cases, "A12-S03", {**records, key: row})
            except ValueError as error:
                if str(error) == f"{key}: {diagnostic}":
                    continue
                raise
            raise ValueError(f"{key}: missed {diagnostic}")


def main():
    cases = read(ROOT / "cases.json", "cases")
    keys = {f"A{p:02}-S{s:02}" for p in range(1, 13) for s in range(1, 4)}
    if cases.keys() != keys or set(dependencies(cases, "A12-S03")) != keys:
        raise ValueError("incomplete production graph")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=cases)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("report", type=Path, nargs="?")
    args = parser.parse_args()
    if args.self_test and not (args.report or args.case):
        self_test(cases)
        print("36 synthetic scenarios passed, 216 invalid records rejected")
    elif args.report and not args.self_test:
        validate(cases, args.case or "A12-S03", read(args.report, "records"))
        print("Evidence references present. Inspect the underlying evidence separately.")
    else:
        parser.error("use --self-test or a report with optional --case")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
