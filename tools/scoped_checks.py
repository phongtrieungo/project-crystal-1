"""Plan checks for a committed diff. Use --run REPORT to execute in a clean checkout."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "specs/workflow"))
from mode import minimum

MODES = ("Fast", "Standard", "Strict")
# Stable identifiers map to trusted commands and, where available, completion evidence.
CHECKS = {
    "diff": (["git", "diff", "--check", "{base}", "HEAD"], None),
    "OPT-01": (["python3", "-B", "specs/workflow/check.py"], r"OPT-01 CLI: .* passed"),
    "OPT-02": (["python3", "-B", "tests/test_issue_start.py"], r"(?s)^Ran [1-9]\d* tests? .*^OK$"),
    "OPT-03": (["python3", "-B", "tests/test_draft_pr.py"], r"(?s)^Ran [1-9]\d* tests? .*^OK$"),
    "OPT-04": (["python3", "-B", "tests/test_scoped_checks.py"], r"(?s)^Ran [1-9]\d* tests? .*^OK$"),
    "OPT-05": (["python3", "-B", "tests/test_handoff.py"], r"(?s)^Ran [1-9]\d* tests? .*^OK$"),
    "OPT-06": (["python3", "-B", "tests/test_workflow_metrics.py"], r"(?s)^Ran [1-9]\d* tests? .*^OK$"),
    "sync": (["python3", "-B", "-m", "unittest", "discover", "-s", "tests",
              "-p", "test_phase03_dependencies.py"], r"(?s)^Ran [1-9]\d* tests? .*^OK$"),
    "field": (["python3", "-B", "tests/chapter-01/verify_field.py"], r"Both profiles passed"),
    "GW-02": (["python3", "-B", "tests/godot-workflow/verify_scene.py",
               "--godot", "$GODOT"], r"^GW-02: scene passed$"),
    "phase01": (["make", "phase01-check"], r"^IMPORT-01 adapter passed"),
    "phase02": (["make", "phase02-integrated-check"], r"^PH2-P10: adapter passed"),
    "phase03": (["make", "phase03-travel-check", "phase03-progression-check"],
                r"(?s)27 passages and 6 denials matched.*V10 reloads passed"),
}
WORKFLOW = {"OPT-01", "OPT-02", "OPT-03", "OPT-04", "OPT-05", "OPT-06", "sync"}
PRESENTATION = {"field", "GW-02"}


def select(paths, requested, required):
    selected = {"diff", *required}
    areas = set()
    for path in paths:
        if path.startswith("specs/workflow/") or path in {
            "tools/workflow_metrics.py", "tests/test_workflow_metrics.py",
            "tools/handoff.py", "tests/test_handoff.py",
            "tools/draft_pr.py", "tests/test_draft_pr.py",
            "tools/issue_start.py", "tools/scoped_checks.py", "tools/phase03_dependencies.py",
            "tests/test_issue_start.py", "tests/test_scoped_checks.py", "tests/test_phase03_dependencies.py",
        }:
            areas.add("workflow")
            selected.update(WORKFLOW)
        elif path.startswith(("frontend/chapter/", "tests/godot-workflow/", "tests/chapter-01/")):
            areas.add("presentation")
            selected.update(PRESENTATION)
        elif path == "README.md" or (path.startswith("docs/") and path.endswith(".md")):
            areas.add("docs")
        else:
            areas.add("unknown")
    mode = max(minimum(areas), requested, key=MODES.index)
    if mode == "Strict":
        selected.update(CHECKS)
    elif mode == "Standard":
        selected.add("OPT-01")
    return mode, [key for key in CHECKS if key in selected], not areas or "unknown" in areas


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, check=True)
    return os.fsdecode(result.stdout).rstrip("\n")


def clean():
    return not git("status", "--porcelain", "--untracked-files=normal")


def diagnostic(output):
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    line = next((s for s in lines if re.search(
        r"(?i)\b(?:fail(?:ed|ure)?|error|\w+error|fatal|expected|missing|mismatch)\b", s)),
        next(iter(lines), "no diagnostic"))
    if re.search(r"(?i)token|password|secret|authorization|bearer|api[_-]?key|gh[pousr]_|github_pat_", line):
        return "[redacted credential]"
    line = re.sub(r"(?i)\S+\.(?:nes|zip|sav|state)\b", "[private file]", line)
    line = re.sub(r"(?:[A-Za-z]:\\|/|~[/\\])\S+", "[path]", line)
    return "".join(c for c in line if c.isprintable())[:240]


def execute(key, base, skip):
    command, marker = CHECKS[key]
    command = [base if arg == "{base}" else arg for arg in command]
    row = dict(id=key, command=command, status="skipped", exit=None)
    if skip:
        return dict(row, diagnostic="explicitly skipped")
    if "$GODOT" in command and not os.getenv("GODOT"):
        return dict(row, diagnostic="GODOT unset")
    argv = [os.environ["GODOT"] if arg == "$GODOT" else arg for arg in command]
    if argv[0] == "python3":
        argv[0] = sys.executable
    try:
        process = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, errors="replace", timeout=600)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(row, status="incomplete", diagnostic=type(exc).__name__)
    output = process.stdout
    row["output_bytes"] = len(output.encode("utf-8"))
    row["exit"] = process.returncode
    if process.returncode:
        return dict(row, status="failed", diagnostic=diagnostic(output))
    if re.search(r"(?im)\bskipped\b|^skip\b|^Ran 0 tests", output):
        return dict(row, diagnostic="subprocess reported skipped or empty checks")
    if marker and not re.search(marker, output, re.MULTILINE):
        return dict(row, status="incomplete", diagnostic="missing completion evidence")
    return dict(row, status="passed")


def selection_line(mode, keys):
    return " ".join([mode, *keys])


def result_line(verdict, rows):
    return f"{verdict}: {sum(r['status'] == 'passed' for r in rows)}/{len(rows)} checks passed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--mode", choices=MODES, default="Fast", help="minimum requested mode")
    parser.add_argument("--require", choices=CHECKS, action="append", default=[])
    parser.add_argument("--skip", choices=CHECKS, action="append", default=[])
    parser.add_argument("--run", type=Path, metavar="REPORT")
    args = parser.parse_args()
    if git("rev-parse", "--show-prefix"):
        parser.error("run from the repository root")
    head = git("rev-parse", "HEAD")
    base = git("rev-parse", "--verify", "--end-of-options", args.base + "^{commit}")
    if git("merge-base", base, head) != base:
        parser.error("base is not an ancestor of HEAD")
    paths = git("diff", "--name-only", "--no-renames", "-z", base, head).split("\0")
    mode, keys, gap = select([p for p in paths if p], args.mode, args.require)
    if set(args.skip) - set(keys):
        parser.error("cannot skip an unselected check")
    print(selection_line(mode, keys))
    if gap:
        print("Unmapped or empty scope requires manual review")
    if not args.run:
        for key in keys:
            print(key, " ".join(CHECKS[key][0]).replace("{base}", base))
        print("Plan only. No checks executed.")
        return 0
    if args.run.resolve().is_relative_to(Path.cwd()) or args.run.exists():
        parser.error("choose a new report outside the checkout")
    if not clean():
        parser.error("run requires a clean checkout")
    rows = [execute(key, base, key in args.skip) for key in keys]
    stable = clean() and git("rev-parse", "HEAD") == head
    failure = next((row for row in rows if row["status"] == "failed"), None)
    incomplete = gap or not stable or any(r["status"] != "passed" for r in rows)
    verdict = "failed" if failure else "incomplete" if incomplete else "passed"
    report = dict(version="scoped-checks/1", revision=head, base=base, mode=mode,
                  platform=platform.system(), machine=platform.machine(), python=platform.python_version(),
                  required=keys, unmapped=gap, stable=stable, results=rows, verdict=verdict)
    with args.run.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    for row in rows:
        if row["status"] != "passed":
            print(row["id"], row["status"], row["exit"], row["diagnostic"])
    print(result_line(verdict, rows))
    if failure:
        code = failure["exit"]
        return code if code > 0 else 128 - code
    return 2 if incomplete else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Cannot verify checkout or write evidence ({type(exc).__name__})")
