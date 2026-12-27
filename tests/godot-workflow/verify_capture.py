"""GW-11 local reference and graphical regression check. Never replace a capture."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from verify_scene import PIN, ROOT, stage

POINTS = [("walk", "ford", 1, 32), ("door", "ford", 11, 124), ("hall", "hall", 12, 136)]
LIMIT = 92  # Under 0.01% of 1280x720, with no changes near party anchors.


def digest(directory):
    stamp = hashlib.sha256()
    for name in ["route.json", *(f"{p}-{label}.png" for p in (1, 2) for label, *_ in POINTS)]:
        stamp.update(hashlib.sha256((directory / name).read_bytes()).digest())
    return stamp.hexdigest()


def render(run, godot, game, directory, reference, mode):
    directory.mkdir(mode=0o700)
    rows = []
    for profile in (1, 2):
        output = run(godot, "--path", game, "--resolution", "1280x720", "--fixed-fps", "60",
                     "--rendering-method", "gl_compatibility", "--audio-driver", "Dummy",
                     "--", str(profile), directory, reference or "-", mode)
        frames = [json.loads(s[6:]) for s in output.splitlines() if s.startswith("GW-11 ")]
        if len(frames) != len(POINTS):
            raise SystemExit("Incomplete capture")
        for row, point in zip(frames, POINTS):
            if ((row["label"], row["map"], row["tick"], row["frame"]) != point
                    or row["profile"] != profile or row["renderer"] != "gl_compatibility"
                    or row["size"] != "(1280, 720)" or len(row["anchors"]) != 4
                    or any(not (42 <= x <= 1238 and 126 <= y <= 712) for x, y in row["anchors"])
                    or (row["label"] == "hall" and row["event"] != 3)):
                raise SystemExit(f"Unexpected route or framing at {point}")
        rows.extend(frames)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    (directory / "route.json").write_text(json.dumps(dict(revision=revision, engine=PIN, rows=rows)))
    return rows


def compare(original, candidate):
    failures = []
    for before, after in zip(original, candidate, strict=True):
        if before != {**after, "changes": []}:
            raise SystemExit("Route, camera, anchors or environment changed")
        total, party = after["changes"]
        print(after["profile"], after["label"], "changed", total, "party", party)
        if total > LIMIT or party:
            failures.append((after["profile"], after["label"], party > 0))
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--approved", help="Reviewed reference SHA-256")
    args = parser.parse_args()
    output = args.output.resolve()
    ref = args.reference.resolve() if args.reference else None
    if ROOT in output.parents or (ref and ROOT in ref.parents) or output.exists():
        parser.error("Use a new output directory outside the checkout")
    if bool(ref) != bool(args.approved) or (ref and digest(ref) != args.approved):
        parser.error("Require the reviewed reference and matching digest")
    godot = args.godot.resolve()
    with tempfile.TemporaryDirectory(prefix="gw11-") as tmp:
        game, run = stage(godot, Path(tmp), "capture.gd")
        if not ref:
            render(run, godot, game, output, None, "clean")
            print("Inspect before approving", digest(output))
            return
        baseline = json.loads((ref / "route.json").read_text())
        if baseline["engine"] != PIN:
            raise SystemExit("Engine mismatch")
        output.mkdir(mode=0o700)
        for mode in ("clip", "clean"):
            rows = render(run, godot, game, output / mode, ref, mode)
            failures = compare(baseline["rows"], rows)
            expected = [(1, "door", True), (2, "door", True)] if mode == "clip" else []
            if failures != expected:
                raise SystemExit(f"{mode} unexpected mismatches {failures}")
        if digest(ref) != args.approved:
            raise SystemExit("Reference changed during comparison")
        print("GW-11 rejected clipping and matched both corrected routes")


if __name__ == "__main__":
    main()
