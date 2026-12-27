"""A02-S04 stage 1 · check the hero studies and render them in the dressed village."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests/godot-workflow")]
import verify_scene
from art.roles import heroes, roster


def mask(rows):
    """Occupied pixels relative to the sole center, so frames of any size compare."""
    h, w = len(rows), len(rows[0])
    return {(x-w//2, h-y) for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."}


def current():
    result = []
    source = {a["id"]: a["source"] for a in roster.sources()["assets"]}
    for role in heroes.HEROES:
        rows = [["."]*32 for _ in range(48)]
        for x, y, w, _, color in source[f"role.{role}.base"]:
            rows[y][x:x+w] = [color]*w
        result.append(rows)
    return result


def closest(cast):
    """Smallest silhouette difference between any two heroes, as a share of their union."""
    return min(len(a ^ b) / len(a | b) for a, b in combinations(map(mask, cast), 2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path)
    parser.add_argument("--captures", type=Path, default=ROOT / "build/heroes")
    args = parser.parse_args()
    baseline = closest(current())
    print(f"current closest pair {baseline:.1%}")
    studies = {s: [draw(s) for draw in heroes.HEROES.values()] for s in heroes.STYLES}
    for style, cast in studies.items():
        w, h = heroes.STYLES[style][:2]
        for name, study in zip(heroes.HEROES, cast):
            assert len(study.rows) == h and {len(r) for r in study.rows} == {w}, (style, name)
            sole = [x for x, c in enumerate(study.rows[-1]) if c != "."]
            assert sole and min(sole) < w/2 < max(sole), (style, name, "sole off pivot")
        gap = closest([study.rows for study in cast])
        assert gap > baseline, (style, gap)
        digest = hashlib.sha256(b"".join(map(heroes.pixels, cast))).hexdigest()
        print(f"{style} {w}x{h} closest pair {gap:.1%} sha256 {digest}")
    if not args.godot:
        return
    verify_scene.__file__ = __file__  # Stage this folder's scene script.
    with tempfile.TemporaryDirectory(prefix="heroes-") as tmp:
        game, run = verify_scene.stage(args.godot.resolve(), Path(tmp), "heroes_trial.gd")
        sheets = {"current": {}}
        for style, cast in studies.items():
            sheets[style] = dict(zip("wh", heroes.STYLES[style][:2]))
            for i, study in enumerate(cast):
                (game / f"{style}-{i}.rgba").write_bytes(heroes.pixels(study))
        (game / "heroes.json").write_text(json.dumps(sheets))
        target = args.captures.resolve()
        target.mkdir(parents=True, exist_ok=True)
        print(run(args.godot.resolve(), "--path", game, "--resolution", "1280x720", "--audio-driver", "Dummy",
                  "--quit-after", "2000", "--", target).splitlines()[-1])


if __name__ == "__main__":
    main()
