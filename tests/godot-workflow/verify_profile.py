"""GW-08 paired graphical runs and independent synthetic negative controls."""
import argparse
import json
from math import ceil
from pathlib import Path
import tempfile

from verify_scene import ROOT, stage


def summary(row):
    frames = sorted(row["frames_us"])
    start, end = row["memory_bytes"]
    if (len(frames) != row["context"]["count"] or not frames or frames[0] <= 0
            or min(start, end) <= 0):
        raise ValueError("missing frame or memory evidence")
    times = [frames[ceil(len(frames) * p / 100) - 1] for p in (50, 95, 99)]
    return dict(p50_us=times[0], p95_us=times[1], p99_us=times[2], growth_bytes=end-start)


def compare(a, b):
    if a["context"] != b["context"] or a["arrival"] != b["arrival"]:
        raise ValueError("incomparable runs")
    left, right = summary(a), summary(b)
    return {k: right[k] - left[k] for k in left}


def controls():
    context = dict(device="A", renderer="compatibility", build="debug", camera="ford",
                   size="1280x720", warm=60, count=120, interval="frame", profile=1)
    a = dict(context=context, frames_us=[16000]*120, memory_bytes=[100, 100], arrival="hall")
    # Cold editor on another device versus warmed release, even with a matching FPS.
    cold = dict(a, context={**context, "warm": 0, "device": "B"}, average_fps=60)
    release = dict(a, context={**context, "build": "release"}, average_fps=60)
    try:
        compare(cold, release)
    except ValueError:
        pass
    else:
        raise SystemExit("accepted cold editor versus warmed release")
    for key in context:
        try:
            compare(a, dict(a, context={**context, key: None}))
        except ValueError:
            continue
        raise SystemExit(f"accepted mismatched {key}")
    try:
        compare(a, dict(a, frames_us=[], average_fps=60))
    except ValueError:
        pass
    else:
        raise SystemExit("accepted average FPS alone")
    slow = dict(a, frames_us=[16000]*108 + [40000]*12)
    if compare(a, slow) != dict(p50_us=0, p95_us=24000, p99_us=24000, growth_bytes=0):
        raise SystemExit("missed tail regression")
    growth = dict(a, memory_bytes=[100, 100 + 2**20])
    if compare(a, growth) != dict(p50_us=0, p95_us=0, p99_us=0, growth_bytes=2**20):
        raise SystemExit("confused memory with timing")
    if any(compare(a, a).values()):
        raise SystemExit("restored baseline changed")
    print("Synthetic: rejected mismatches and FPS-only input, detected +24 ms tail and separate +1 MiB")


def verify(godot, work):
    game, run = stage(godot, work, "profile.gd")
    records = []
    for profile in (1, 2):
        pair = []
        for _ in range(2):
            output = run(godot, "--path", game, "--resolution", "1280x720",
                         "--rendering-method", "gl_compatibility", "--audio-driver", "Dummy",
                         "--", str(profile))
            line, = [s for s in output.splitlines() if s.startswith("GW-08 ")]
            row = json.loads(line[6:])
            ctx = row["context"]
            if (ctx["profile"], ctx["renderer"], ctx["size"], ctx["warm"], ctx["count"]) != (
                    profile, "gl_compatibility", "(1280, 720)", 60, 120):
                raise SystemExit(f"unexpected workload {ctx}")
            if not pair:
                print(ctx, flush=True)
            print(summary(row), {k: row[k] for k in ("memory_bytes", "draws", "first_us", "hall_us")})
            pair.append(row)
        print("Repeat minus baseline", compare(*pair), flush=True)
        records.append(pair)
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True, type=Path)
    parser.add_argument("--samples", type=Path, help="new local JSON file outside Git")
    args = parser.parse_args()
    if args.samples and (args.samples.exists() or args.samples.resolve().is_relative_to(ROOT)):
        parser.error("choose a new samples file outside the repository")
    controls()
    with tempfile.TemporaryDirectory(prefix="gw08-") as tmp:
        records = verify(args.godot.resolve(), Path(tmp))
    if args.samples:
        with args.samples.open("x") as output:
            json.dump(records, output)
