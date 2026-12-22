"""Synthetic OPT-06 arithmetic and evidence guards. No token telemetry required."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import workflow_metrics as metrics


def fixtures():
    pairs = []
    for mode in metrics.checks.MODES:
        left = dict(unit="tokens", mode=mode, workload="synthetic", revision="a" * 40,
                    source="synthetic arithmetic", checks=["diff"], passed=["diff"],
                    gates=dict.fromkeys(metrics.GATES, "pass"), rework=1,
                    counts=dict.fromkeys(metrics.STAGES, 20))
        right = copy.deepcopy(left)
        right["counts"]["reads"] = 0
        right["rework"] = 0
        pairs.append(dict(baseline=left, optimized=right))
    return dict(version="workflow-counts/1", unit="tokens", pairs=pairs)


class Metrics(unittest.TestCase):
    def test_cli_zero_then_corrected(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "counts.json"

            def run(data):
                path.write_text(json.dumps(data))
                return subprocess.run([sys.executable, "-B", TOOLS / "workflow_metrics.py",
                                       "compare", path], text=True, capture_output=True)

            bad = fixtures()
            bad["pairs"][0]["baseline"]["counts"] = dict.fromkeys(metrics.STAGES, 0)
            result = run(bad)
            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertEqual(result.stderr.strip(), "Invalid measurement: zero workload denominator")
            result = run(fixtures())
            self.assertEqual(result.returncode, 0, result.stderr)
            for group in json.loads(result.stdout)["modes"].values():
                self.assertEqual(group["reduction_pct"], 20)
                self.assertEqual(group["accepted_per_100k_units"], [1000, 1250])
                self.assertEqual(group["rework"], [1, 0])

    def test_mismatched_inputs(self):
        for key, value in (("mode", "Fast"), ("source", "elsewhere"), ("workload", "unrelated"),
                           ("revision", "b" * 40), ("checks", ["other"]), ("unit", "utf8_bytes"),
                           ("passed", []), ("gates", {}), ("rework", -1)):
            data = fixtures()
            data["pairs"][1]["optimized"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                metrics.compare(data)

    def test_missing_or_duplicate(self):
        for change in ("duplicate", "stage", "mode"):
            data = fixtures()
            if change == "duplicate":
                data["pairs"].append(data["pairs"][0])
            elif change == "stage":
                del data["pairs"][0]["optimized"]["counts"]["tests"]
            else:
                data["pairs"].pop()
            with self.assertRaises(ValueError):
                metrics.compare(data)

    def test_bad_counts(self):
        for n in (-1, True, 1.5, "10"):
            data = fixtures()
            data["pairs"][0]["baseline"]["counts"]["reads"] = n
            with self.assertRaises(ValueError):
                metrics.compare(data)

    def test_weighted_regression(self):
        data = fixtures()
        pair = copy.deepcopy(data["pairs"][0])
        for row in pair.values():
            row["workload"] = "larger"
            row["counts"]["implementation"] += 100
        pair["optimized"]["counts"]["tests"] += 60
        data["pairs"].append(pair)
        fast = metrics.compare(data)["modes"]["Fast"]
        self.assertEqual(fast["pair_range_pct"], [-20, 20])
        self.assertEqual(fast["reduction_pct"], -6.67)
        self.assertEqual(fast["regressions"], ["tests"])

    def test_replay_requires_full_report(self):
        with self.assertRaisesRegex(ValueError, "Strict report"):
            metrics.replay(dict(version="old"))

    def test_context_preserves_gates(self):
        guide = Path("docs/knowledge/review.md").read_text()
        focused = metrics.focused_review(guide)
        self.assertIn("### Triage and start", focused)
        self.assertEqual(guide.split("## Review gates")[1], focused.split("## Review gates")[1])
        self.assertNotIn("### Finding the next Phase 01", focused)


if __name__ == "__main__":
    unittest.main()
