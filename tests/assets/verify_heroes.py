"""A02-S04 · check the field cast for identity, footing, motion and gear side."""
import argparse
import hashlib
from itertools import combinations
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from art.roles import heroes, roster

N = heroes.COLUMNS
OLD = {"ira": "warden", "neri": "spark", "toma": "ranger", "vale": "medic"}


def require(ok, message):
    if not ok:
        raise SystemExit(f"A02-S04: {message}")


def mask(rows):
    """Occupied pixels relative to the sole center, so frames of any size compare."""
    h, w = len(rows), len(rows[0])
    return {(x-w//2, h-y) for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."}


def previous():
    source = {a["id"]: a["source"] for a in roster.sources()["assets"]}
    for role in OLD.values():
        rows = [["."]*32 for _ in range(48)]
        for x, y, w, _, color in source[f"role.{role}.base"]:
            rows[y][x:x+w] = [color]*w
        yield rows


def closest(cast):
    """Smallest silhouette difference between any two, as a share of their union."""
    return min(len(a ^ b) / len(a | b) for a, b in combinations(map(mask, cast), 2))


def check(cast):
    for key, cells in cast.items():
        require(len(cells) == 4*N, f"{key} has {len(cells)} frames")
        for i, rows in enumerate(cells):
            where = f"{key} {heroes.DIRECTIONS[i//N]} {i%N}"
            require(len(rows) == heroes.H and all(len(r) == heroes.W for r in rows), where + " size")
            sole = [x for x, c in enumerate(rows[-1]) if c != "."]
            require(sole, where + " has no sole")
            mid = heroes.W // 2
            if 2 <= i % N < 10:
                # A lifted boot leaves one planted foot within a stride of the pivot.
                require(min(abs(x-mid) for x in sole) <= 7, where + " planted foot off pivot")
            else:
                require(min(sole) <= mid+1 and max(sole) >= mid-2, where + " sole off pivot")
        for d in range(4):
            strip = [str(rows) for rows in cells[d*N:d*N+N]]
            # Backs show no eyes, so the north blink repeats its rest pose.
            repeats = 1 if d == 2 else 0
            require(len(set(strip)) == N - repeats, f"{key} {heroes.DIRECTIONS[d]} repeats exposures")
            require(strip[2] != strip[6], f"{key} {heroes.DIRECTIONS[d]} never changes feet")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    cast = {key: list(heroes.frames(draw)) for key, draw in heroes.CAST.items()}
    check(cast)
    before = closest(previous())
    for d, facing in enumerate(heroes.DIRECTIONS):
        gap = closest([cast["hero." + name][d*N] for name in heroes.HEROES])
        print(f"heroes {facing} closest pair {gap:.1%}")
        require(gap > before, f"{facing} heroes are no more distinct than {before:.1%}")
    # East is not a flipped west. Ira's hatch covers the body only on the near side.
    for name in heroes.HEROES:
        west, east = cast["hero." + name][N], cast["hero." + name][3*N]
        require([row[::-1] for row in west] != east, f"{name} swaps hands when turning")
    # Negative control: a dropped sole row must be caught.
    broken = {"hero.ira": [[list(r) for r in rows] for rows in cast["hero.ira"]]}
    broken["hero.ira"][N+5][-1] = ["."]*heroes.W
    try:
        check(broken)
    except SystemExit as error:
        print("Rejected", error)
    else:
        raise SystemExit("A02-S04: accepted a floating walk frame")
    digest = hashlib.sha256(repr(cast).encode()).hexdigest()
    print(f"A02-S04: {len(cast)} actors, {4*N*len(cast)} frames passed, previous closest pair {before:.1%}, sha256 {digest}")


if __name__ == "__main__":
    main()
