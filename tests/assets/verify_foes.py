"""A06-S01 · measure the opponents and their target markers in rendered formations. --play opens them."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"tests/godot-workflow"), str(ROOT/"tests/chapter-01")]
import verify_scene
from verify_field import field, require
from art.foes import foes
from tools.build_tideway import stage_battle, stage_foes

WOOD, VAULT = field("wood", 13, 20, 0, 1).hex(), field("vault", 7, 11, 0, 15).hex()
SCENES = [dict(ground="wood", formation="patrol", field=WOOD), dict(ground="wood", formation="mixed", field=WOOD),
          dict(ground="vault", formation="mixed", field=VAULT)]
# One screen pixel per source pixel is the smallest approved scale. 720p shows three.
SIZES = {1: "426x240", 3: "1280x720"}
# Share of a foe left uncovered, and share of an edge that stands out from what is behind it.
# A few marker pixels can match the ink behind them, so 97 percent counts as fully drawn.
SEEN, EDGE = 0.85, 0.85


def check_designs(tmp):
    drawn = {name: foes.draw(name) for name in foes.FOES}
    for name, rows in drawn.items():
        require(len(rows) == foes.TIERS[foes.FOES[name]["tier"]], name)
    # Outline overlap ignores color. Moths share a family, so they are the closest pair to watch.
    shapes = {}
    for name, rows in drawn.items():
        if len(rows) < 128:
            shapes[name] = {(x-len(rows)//2, len(rows)-y) for y, row in enumerate(rows) for x, c in enumerate(row) if c != "."}
    pairs = {(a, b): 1 - len(shapes[a] & shapes[b])/len(shapes[a] | shapes[b]) for a in shapes for b in shapes if a < b}
    close = min(pairs, key=pairs.get)
    require(pairs[close] >= 0.25, (close, pairs[close]))
    print("Closest outlines", *close, f"differ by {pairs[close]:.1%}")
    # Every target is a name the core or the chapter map already uses.
    cases = json.loads((ROOT/"specs/phase-02/cases.json").read_text())["segments"]["targeting_setup"]
    known = {t for row in cases for t in row[2].get("state", {}).get("battle", {}).get("targets", {})}
    maps = json.loads((ROOT/"specs/chapter-01/maps.json").read_text())["maps"]
    require("prowler" in maps["wood"]["points"] and "warden" in maps["vault"]["points"], "missing map point")
    require({f["target"] for f in foes.FOES.values()} == known | {"reed_prowler", "resonant_warden"}, known)

    def rejects(action, text):
        try:
            action()
        except ValueError as error:
            require(text in str(error), error)
            print("Rejected", error)
        else:
            raise RuntimeError(f"accepted: {text}")

    rejects(lambda: foes.draw("resonant-warden", 96), "resonant-warden is cropped by its 96 pixel frame")
    small = foes.sources()
    warden = next(a for a in small["assets"] if a["id"] == "foe.resonant-warden")
    warden.update(size=[96, 96], source=[r for r in warden["source"] if r[0]+r[2] <= 96 and r[1] < 96],
                  frames=[dict(rect=[0, 0, 96, 96], pivot=[48, 96], ms=1000)])
    rejects(lambda: stage_foes(tmp, small), "foe.resonant-warden: frame does not match its size tier")
    print(len(drawn), "designs, sha256", hashlib.sha256(repr(drawn).encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--play", action="store_true", help="Look around the formations")
    args = parser.parse_args()
    godot = args.godot.resolve()
    verify_scene.__file__ = __file__
    with tempfile.TemporaryDirectory(prefix="foes-") as directory:
        tmp = Path(directory)
        if not args.play:
            check_designs(tmp)
        original = verify_scene.stage_scenery

        def scenery(game):
            original(game)
            stage_battle(game)
            stage_foes(game)
            shutil.copy2(Path(__file__).with_name("battle_trial.gd"), game)
        verify_scene.stage_scenery = scenery
        (tmp/"scene").mkdir()
        game, _ = verify_scene.stage(godot, tmp/"scene", "foe_trial.gd")

        def launch(scenes, mode, *extra):
            (game/"fight.json").write_text(json.dumps(dict(scenes=scenes)))
            return subprocess.run([godot, "--path", game, *mode, "--audio-driver", "Dummy", "--quit-after", "4000", "--", *extra],
                                  capture_output=True, text=True, timeout=60)

        if args.play:
            (game/"fight.json").write_text(json.dumps(dict(scenes=SCENES)))
            subprocess.run([godot, "--path", game, "--resolution", "1280x720", "--", "--play"], check=True)
            return
        folder = "-"
        if args.captures:
            target = args.captures.resolve()
            target.mkdir(parents=True, exist_ok=True)
            for old in target.glob("*.png"):
                old.unlink()
            folder = str(target)
        hidden = dict(SCENES[0], hidden="reed_prowler")

        def measure(scale, scene, folder):
            size = SIZES[scale]
            problems = []
            run = launch([scene], ("--resolution", size, "--disable-vsync"), folder)
            require(run.returncode == 0 and "ERROR" not in run.stderr, run.stdout[-600:]+run.stderr[:1500])
            result = json.loads(next(s[8:] for s in run.stdout.splitlines() if s.startswith("A06-S01 {")))
            require(result["scale"] == scale and result["size"] == [int(n) for n in size.split("x")], result)
            require(result["requests"] == 2, "the trial sent more than its start and load")
            for name, row in result["foes"].items():
                label = f"{scale}x {scene['ground']} {scene['formation']} {name}"
                print(label, " ".join(f"{k} {v:.2f}" for k, v in row.items()))
                if not (SEEN <= row["visible"] <= 1.001 and row["edge"] >= EDGE and 0.97 <= row["marker"] <= 1.001
                        and row["marker_edge"] >= EDGE and row["ring"] > 20):
                    problems.append(label)
            return problems

        problems = [p for scale in SIZES for scene in SCENES for p in measure(scale, scene, folder)]
        require(not problems, problems)
        require(measure(1, hidden, "-") == ["1x wood patrol reed_prowler"], "accepted a camouflaged foe")
        print("Rejected a camouflaged reed_prowler")
        high = {"resonant-warden": [-122, 32]}
        run = launch([dict(SCENES[2], spots=high)], ("--headless",), "-")
        require(run.returncode == 1 and "target marker leaves the screen: resonant_warden" in run.stdout, run.stdout+run.stderr)
        print("Rejected target marker leaves the screen: resonant_warden")
        spots = {"reed-moth": [-60, 20], "silt-moth": [-66, 26], "reed-prowler": [-140, 60]}
        run = launch([dict(SCENES[0], spots=spots)], ("--headless",), "-")
        require(run.returncode == 1 and "target anchors overlap: reed_moth and silt_moth" in run.stdout, run.stdout+run.stderr)
        print("Rejected", next(s for s in run.stdout.splitlines() if "FAILED" in s)[15:])
        run = launch([SCENES[0]], ("--headless",), "-")
        require(run.returncode == 0 and '"targets"' in run.stdout, run.stdout+run.stderr)
    print("A06-S01: opponents passed")


if __name__ == "__main__":
    main()
