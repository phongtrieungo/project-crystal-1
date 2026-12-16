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
    rows[18]["state"]["seal"] = False
print(json.dumps(rows))
"""


class Transport(unittest.TestCase):
    def test_lost_seal(self):
        root = Path(__file__).resolve().parent
        spec = json.loads((root / "cases.json").read_text())
        request, rows = check.expand(spec, "PH3-C04")
        self.assertEqual(request["steps"][18]["op"], "restart")
        self.assertTrue(rows[18]["state"]["seal"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "response.json"
            for mode, status in (("fault", 1), ("clean", 0)):
                path.write_text(json.dumps({"request": request, "rows": rows, "calls": 0}))
                result = subprocess.run(
                    [sys.executable, str(root / "check.py"), "--case", "PH3-C04", "--",
                     sys.executable, "-c", STUB, str(path), mode],
                    text=True, capture_output=True, timeout=20,
                )
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertEqual(json.loads(path.read_text())["calls"], 2)
                if status:
                    self.assertTrue(result.stderr.startswith("PH3-C04 run 2: step 19 (restart):"))
                    self.assertIn('"seal":false', result.stderr)
                else:
                    self.assertEqual(result.stderr, "")
                print(mode, result.returncode, (result.stderr or result.stdout).strip())


if __name__ == "__main__":
    unittest.main()
