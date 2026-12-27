"""Exercise the coordinator's capability table with manually classified GW-10 requests."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"
OWNER = "project-crystal-game-dev"
PLAN = json.loads((ROOT / "specs/godot-workflow/plan.json").read_text())["stories"]
SCENE, ART, TEST, MOTION, DESIGN, UI, PERF, AUDIO = (
    PLAN[f"GW-{n:02}"]["skill"] for n in range(2, 10)
)


def check_trace(trace, expected, gaps, reported):
    if not trace or trace[0] != OWNER or trace[-1] != "project review":
        raise ValueError("workflow bypass")
    if len(trace) != len(set(trace)):
        raise ValueError("recursive or repeated load")
    if set(trace[1:-1]) != set(expected):
        raise ValueError("wrong specialists")
    if set(reported) != set(gaps):
        raise ValueError("unsupported coverage")


class Routing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (SKILLS / OWNER / "SKILL.md").read_text()
        rows = re.findall(r"^\| `([a-z]+)` \| \[([a-z0-9-]+)\]\(\.\./\2/SKILL.md\)", text, re.M)
        cls.routes = dict(rows)
        if len(rows) != 8 or len(cls.routes) != 8:
            raise ValueError("expected eight distinct capability rows")

    def exercise(self, request, expected, absent=()):
        selected = dict.fromkeys(self.routes[key] for key in request.split())
        available = [name for name in selected if name not in absent and
                     (SKILLS / name / "SKILL.md").is_file()]
        check_trace([OWNER, *available, "project review"], expected, absent,
                    selected.keys() - set(available))

    def test_01_priority(self):
        for key, name in zip(("scene", "art", "test"), (SCENE, ART, TEST)):
            self.exercise(key, [name])

    def test_02_party(self):
        self.exercise("scene motion test", [SCENE, TEST], [MOTION])
        self.exercise("scene motion test", [SCENE, MOTION, TEST])

    def test_03_battle(self):
        self.exercise("motion art test motion", [MOTION, ART, TEST])

    def test_04_mixed(self):
        self.exercise("art ui test", [ART, UI, TEST])

    def test_05_docs(self):
        self.exercise("", [])

    def test_06_remaining(self):
        for key, name in zip(("design", "performance", "audio"), (DESIGN, PERF, AUDIO)):
            self.exercise(key, [name])

    def test_07_rejections(self):
        for trace, expected, gaps, reason in [
            ([SCENE], [SCENE], [], "workflow bypass"),
            ([OWNER, MOTION, OWNER, "project review"], [MOTION], [], "recursive"),
            ([OWNER, *self.routes.values(), "project review"], [ART, UI, TEST], [], "wrong"),
            ([OWNER, *self.routes.values(), "project review"], [], [], "wrong"),
            ([OWNER, SCENE, TEST, "project review"], [SCENE, TEST], [MOTION], "unsupported"),
        ]:
            with self.assertRaisesRegex(ValueError, reason):
                check_trace(trace, expected, gaps, [])


if __name__ == "__main__":
    unittest.main()
