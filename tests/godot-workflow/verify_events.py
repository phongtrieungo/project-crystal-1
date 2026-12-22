"""GW-04: compare a successful move and a wall rejection in both exported profiles."""
import argparse
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/chapter-01"))
from verify_field import compile_bridge, launch, require


def check_profile(app, call, profile, inject):
    call(f"start {profile}")
    expected = [call("step 0 0") for _ in range(2)]
    require([(r["status"], r["event"]) for r in expected] == [(0, 1), (16, 0)],
            "native fixture must walk north then hit the tower")
    require(expected[0]["bytes"] == expected[1]["bytes"], "blocked step changed state")
    with tempfile.TemporaryDirectory() as directory:
        # k8 and k9 select Classic and Enhanced. k0 presses and releases Up.
        rows = launch(app, Path(directory), [f"k{7 + profile}", "k0", "k0"])
    if inject and profile == 2:
        rows[1][1] = 0  # Drop only the walk event in the in-memory observation.
    for step, (native, actual) in enumerate(zip(expected, rows[1:], strict=True), 1):
        for index, field in enumerate(("status", "event", "bytes", "map", "facing")):
            if actual[index] != native[field]:
                raise SystemExit(f"GW-04 profile {profile} Up {step} {field}: "
                                 f"expected {native[field]}, got {actual[index]}")
    print(f"GW-04 profile {profile}: walk and blocked step matched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", required=True, type=Path)
    parser.add_argument("--inject-mismatch", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        bridge = compile_bridge(Path(directory))
        for profile in (1, 2):
            check_profile(args.app.resolve(), bridge, profile, args.inject_mismatch)
