"""Black-box checks of the public GW CLI with temporary synthetic inputs."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "fixture.json"
        self.plan = json.loads((ROOT / "plan.json").read_text())
        self.inputs = json.loads((ROOT / "scenarios.json").read_text())

    def write(self, data):
        self.path.write_text(json.dumps(data))
        return self.path

    def run_cli(self, *args, error=None):
        result = subprocess.run([sys.executable, "-B", ROOT / "check.py", *args],
                                cwd=self.path.parent, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
        if error:
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr.strip(), "GW: " + error)
        else:
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_plan(self):
        output = self.run_cli("--plan")
        self.assertIn("13 stories, 23 dependencies, 8 skills, 17 scenario pairs", output)
        self.assertEqual(output, self.run_cli("--case", "GW-01"))

    def test_missing_skill(self):
        del self.plan["stories"]["GW-05"]["skill"]
        self.run_cli("--plan", "--manifest", self.write(self.plan), error="GW-05: missing skill")

    def test_cycle(self):
        self.plan["stories"]["GW-01"]["requires"] = ["GW-02"]
        self.run_cli("--plan", "--manifest", self.write(self.plan),
                     error="circular blocker: GW-01 -> GW-02 -> GW-01")

    def test_acyclic_but_wrong(self):
        self.plan["stories"]["GW-03"]["requires"] = ["GW-02"]
        self.run_cli("--plan", "--manifest", self.write(self.plan),
                     error="GW-03: expected blockers [216]")

    def test_missing_negative(self):
        del self.inputs["cases"]["GW-12/checks"]["reject"]
        self.run_cli("--plan", "--scenarios", self.write(self.inputs),
                     error="GW-12/checks: missing reject")

    def test_opposing_decisions_on_same_input(self):
        pair = self.inputs["cases"]["GW-11/capture"]
        pair["reject"] = pair["accept"]
        self.run_cli("--plan", "--scenarios", self.write(self.inputs),
                     error="GW-11/capture/reject: repeated input")

    def test_changed_owner(self):
        self.plan["stories"]["GW-04"]["owner"] = "Unknown"
        self.run_cli("--plan", "--manifest", self.write(self.plan),
                     error="GW-04: owner differs from reference")

    def test_swapped_inputs(self):
        pair = self.inputs["cases"]["GW-12/review"]
        pair["accept"], pair["reject"] = pair["reject"], pair["accept"]
        self.run_cli("--plan", "--scenarios", self.write(self.inputs),
                     error="GW-12/review: inputs differ from reference")

    def test_duplicate_keys(self):
        self.path.write_text('{"stories": {}, "stories": {}}')
        self.run_cli("--plan", "--manifest", self.path, error="duplicate key: stories")

    def test_no_delivery_by_default(self):
        self.run_cli("--all", error="decision report required")
        self.run_cli("--case", "GW-02", error="decision report required")

    def report(self, scope=""):
        # Exercise the comparison protocol only. No specialist is invoked.
        return {"version": "godot-workflow/1", "revision": "a" * 40,
                "environment": "synthetic CLI test",
                "results": {f"{key}/{decision}": {"decision": decision, "evidence": "test row"}
                            for key in self.inputs["cases"] if key.startswith(scope)
                            for decision in ("accept", "reject")}}

    def test_false_pass_and_correction(self):
        report = self.report("GW-12/")
        row = report["results"]["GW-12/review/reject"]
        row["decision"] = "accept"
        self.run_cli("--case", "GW-12", self.write(report),
                     error="GW-12/review/reject: expected reject")
        row["decision"] = "reject"
        self.assertIn("4 decisions match", self.run_cli("--case", "GW-12", self.write(report)))

    def test_full_scope_and_evidence(self):
        report = self.report()
        self.assertIn("34 decisions match", self.run_cli("--all", self.write(report)))
        key = "GW-04/evidence/accept"
        report["results"][key]["evidence"] = " "
        self.run_cli("--all", self.write(report), error=key + ": missing evidence")
        del report["results"][key]
        self.run_cli("--all", self.write(report), error="results: missing " + key)


if __name__ == "__main__":
    unittest.main()
