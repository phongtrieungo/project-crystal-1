"""Exercise checker transport using a temporary response file, without a game."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import check


# Only the transport test has access to canned responses.
STUB = """
import json, sys
from pathlib import Path
request = json.load(sys.stdin)
path = Path(sys.argv[1])
fixture = json.loads(path.read_text())
if request != fixture["request"]:
    sys.exit("unexpected request")
fixture["calls"] += 1
path.write_text(json.dumps(fixture))
rows = fixture["rows"]
if fixture["calls"] == 2 and sys.argv[2] == "fault":
    rows[fixture["index"]]["state"][fixture["field"]] = False
print(json.dumps(rows))
"""


class Transport(unittest.TestCase):
    def test_lost_seal(self):
        self.check_restore("PH3-C04", 18, "seal")

    def test_lost_skiff(self):
        self.check_restore("PH3-T09", 3, "skiff")

    def check_restore(self, case, index, field):
        root = Path(__file__).resolve().parent
        spec = json.loads((root / "cases.json").read_text())
        if case.startswith("PH3-T"):
            spec = check.regions.load(spec)
        request, rows = check.expand(spec, case)
        self.assertEqual(request["steps"][index]["op"], "restart")
        self.assertTrue(rows[index]["state"][field])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "response.json"
            for mode, status in (("fault", 1), ("clean", 0)):
                path.write_text(json.dumps({"request": request, "rows": rows, "calls": 0,
                                                "index": index, "field": field}))
                result = subprocess.run(
                    [sys.executable, str(root / "check.py"), "--case", case, "--",
                     sys.executable, "-c", STUB, str(path), mode],
                    text=True, capture_output=True, timeout=20,
                )
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(json.loads(path.read_text())["calls"], 2)
                if status:
                    self.assertTrue(result.stderr.startswith(f"{case} run 2: step {index+1} (restart):"))
                    self.assertIn(f'"{field}":false', result.stderr)
                else:
                    self.assertEqual(result.stderr, "")
                print(mode, result.returncode, (result.stderr or result.stdout).strip())


class Coverage(unittest.TestCase):
    def test_broken_inventories(self):
        root = Path(__file__).resolve().parent
        for diagnostic, change in [
            ("T26", lambda d: d["exits"].pop("T26")),
            ("unreachable ['G15']", lambda d: d["exits"]["T27"].__setitem__(1, "G14")),
            ("T07 missing expected outcome", lambda d: d["exits"]["T07"].pop()),
            ("G15 missing expected outcome", lambda d: d["actions"]["G15"].clear()),
            ("T25 gate mismatch", lambda d: d["route"].remove("G11")),
            ("G15 missing unique ending", lambda d: d["route"].remove("G15")),
            ("T22", lambda d: d["detour"].remove("T22")),
            ("coverage passed", None),
        ]:
            with self.subTest(diagnostic=diagnostic), tempfile.TemporaryDirectory() as directory:
                data = json.loads((root / "regions.json").read_text())
                if change:
                    change(data)
                path = Path(directory) / "inventory.json"
                path.write_text(json.dumps(data))
                result = subprocess.run([sys.executable, str(root / "regions.py"),
                                         "--inventory", str(path)], capture_output=True, text=True)
                print(result.returncode, (result.stderr or result.stdout).strip())
                self.assertEqual(result.returncode, 1 if change else 0)
                self.assertIn(diagnostic, result.stderr or result.stdout)

    def test_regional_cases(self):
        root = Path(__file__).resolve().parent
        spec = check.regions.load(json.loads((root / "cases.json").read_text()))
        expected = {f"PH3-{prefix}{i:02}" for prefix, count in (("G", 15), ("T", 27), ("A", 4))
                    for i in range(1, count + 1)}
        self.assertEqual(expected, spec["cases"].keys())
        for case in expected:
            request, rows = check.expand(spec, case)
            self.assertTrue(rows, case)
            if case.startswith("PH3-A"):
                self.assertEqual(sum(step["op"] == "start" for step in request["steps"]), 1)
                self.assertEqual(rows[-1]["code"], "finished")
                for i, step in enumerate(request["steps"]):
                    if "arrived" in rows[i]["events"]:
                        self.assertEqual([s["op"] for s in request["steps"][i+1:i+3]],
                                         ["save", "restart"])
                        self.assertEqual(rows[i]["state"], rows[i+2]["state"])


if __name__ == "__main__":
    unittest.main()
