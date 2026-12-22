"""Compare matched workflow counts, or replay public fixtures using a Strict report."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import scoped_checks as checks

STAGES = ("reads", "administration", "implementation", "tests", "review")
GATES = ("scope", "verification", "handoff")
# Merge, issue, PR, documentation fixture, review comment ID and UTF-8 body size.
SOURCES = (
    ("ef867a5073422abcb6e7597b9d8bc1154830d653", 265, 271, "issue-start", 7917371280, 1529),
    ("fd48138c42ef0ba8cab3020e14e210530886d28d", 266, 272, "scoped-checks", 7917978076, 1445),
    ("1d66289ba6bb099126b9b21e6fe0b562bde40c26", 268, 274, "handoff", 7918423213, 1769),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reduction(before, after):
    require(before > 0, "zero baseline")
    return round(100 * (before - after) / before, 2)


def compare(samples):
    """Keep native units separate. Never average percentages across tasks."""
    require(samples["version"] == "workflow-counts/1", "unsupported version")
    unit = samples["unit"]
    require(unit in ("tokens", "utf8_bytes"), "unknown unit")
    groups = {mode: [] for mode in checks.MODES}
    seen = set()
    for pair in samples["pairs"]:
        left, right = pair["baseline"], pair["optimized"]
        for key in ("workload", "mode", "source", "revision", "checks"):
            require(left[key] and left[key] == right[key], "mismatched " + key)
        require(all(isinstance(left[k], str) for k in ("mode", "workload", "revision", "source")),
                "invalid sample metadata")
        mode = left["mode"]
        identity = (mode, left["workload"])
        require(mode in groups and identity not in seen, "invalid or duplicate workload")
        seen.add(identity)
        require(re.fullmatch("[a-f0-9]{40}", left["revision"]), "invalid revision")
        for run in (left, right):
            require(run["unit"] == unit, "mixed units")
            require(run["gates"] == dict.fromkeys(GATES, "pass"), "quality gate failed")
            require(isinstance(run["checks"], list) and all(isinstance(k, str) and k for k in run["checks"])
                    and len(set(run["checks"])) == len(run["checks"]), "invalid checks")
            require(run["passed"] == run["checks"], "missing or failed checks")
            counts = run["counts"]
            require(set(counts) == set(STAGES), "missing stage")
            require(all(type(n) is int and n >= 0 for n in [*counts.values(), run["rework"]]),
                    "invalid count")
            require(sum(counts.values()) > 0, "zero workload denominator")
        groups[mode].append((left, right))
    results = {}
    for mode, pairs in groups.items():
        require(pairs, "missing mode " + mode)
        totals = [{key: sum(pair[i]["counts"][key] for pair in pairs) for key in STAGES}
                  for i in (0, 1)]
        before, after = (sum(row.values()) for row in totals)
        changes = [reduction(sum(a["counts"].values()), sum(b["counts"].values())) for a, b in pairs]
        results[mode] = dict(
            pairs=len(pairs), baseline=totals[0], optimized=totals[1],
            reduction_pct=reduction(before, after),
            pair_range_pct=[min(changes), max(changes)],
            regressions=[k for k in STAGES if totals[1][k] > totals[0][k]],
            rework=[sum(pair[i]["rework"] for pair in pairs) for i in (0, 1)],
            accepted_per_100k_units=[round(100000 * len(pairs) / n, 3) for n in (before, after)],
        )
    return dict(unit=unit, modes=results)


def focused_review(guide):
    """Only for workflow tasks outside Phase 01 with no playable changes."""
    start = guide.index("### When to suggest a Mac playtest")
    end = guide.index("### Triage and start the next assigned issue", start)
    return guide[:start] + guide[end:]


def size(value):
    return len(value.encode("utf-8"))


def replay(report):
    """Project the same captured command output into both displays. No raw logs."""
    head = checks.git("rev-parse", "HEAD")
    require(report["version"] == "scoped-checks/1" and report["revision"] == head
            and report["mode"] == "Strict" and report["verdict"] == "passed"
            and report["stable"] is True and report["unmapped"] is False, "need stable Strict report")
    rows = report["results"]
    require([r["id"] for r in rows] == report["required"] == list(checks.CHECKS)
            and all(r["status"] == "passed" and r["exit"] == 0
                    and type(r["output_bytes"]) is int and r["output_bytes"] >= 0 for r in rows),
            "missing check evidence")
    for row in rows:
        expected = [report["base"] if arg == "{base}" else arg for arg in checks.CHECKS[row["id"]][0]]
        require(row["command"] == expected, "unexpected command")
    sizes = {r["id"]: r["output_bytes"] for r in rows}
    pairs = []
    for revision, issue, pr, doc, comment, review_bytes in SOURCES:
        guide = checks.git("show", revision + ":docs/knowledge/review.md")
        focused = focused_review(guide)
        require(guide.split("## Review gates")[-1] == focused.split("## Review gates")[-1]
                and "## Review gates" in focused, "lost review gates")
        metadata = dict(issue=issue, pr=pr, project="Project Crystal", milestone=24,
                        head=revision, labels=["task", "area: workflow", "documentation"])
        compact = json.dumps(metadata, separators=(",", ":"))
        require(json.loads(compact) == metadata, "lost tracking fields")
        for mode in checks.MODES:
            paths = [f"docs/knowledge/{doc}.md"] if mode == "Fast" else []
            patch = checks.git("diff", "--no-ext-diff", "--no-color", revision + "^", revision, "--", *paths)
            require(patch, "empty fixture")
            paths = paths or checks.git("diff", "--name-only", revision + "^", revision).splitlines()
            selected, keys, gap = checks.select(paths, mode, [])
            require(not gap and selected == mode, "fixture scope drift")
            outcome = [dict(status="passed") for _ in keys]
            summary = checks.selection_line(mode, keys) + "\n" + checks.result_line("passed", outcome) + "\n"
            source = f"{head}/pull/{pr}#issuecomment-{comment}"
            common = dict(unit="utf8_bytes", mode=mode, workload=f"PR-{pr}-{mode}",
                          revision=revision, source=source, checks=keys, passed=keys,
                          gates=dict.fromkeys(GATES, "pass"), rework=0)

            def sample(reads, admin, tests):
                return dict(common, counts=dict(reads=size(reads), administration=size(admin),
                            implementation=size(patch), tests=tests, review=review_bytes))
            pairs.append(dict(
                baseline=sample(guide, json.dumps(metadata, indent=2), sum(sizes[k] for k in keys)),
                optimized=sample(focused, compact, size(summary))))
    return dict(version="workflow-counts/1", unit="utf8_bytes", pairs=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("context", "compare", "replay"))
    parser.add_argument("input", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "context":
        print(focused_review(Path("docs/knowledge/review.md").read_text()))
        return
    require(args.input, "provide a counts file or Strict report")
    data = json.loads(args.input.read_text())
    if args.action == "replay":
        data = replay(data)
        compare(data)
        print(json.dumps(data, indent=2))
    else:
        print(json.dumps(compare(data), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Invalid measurement: {error}")
