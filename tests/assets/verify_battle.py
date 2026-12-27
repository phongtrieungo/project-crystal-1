"""A02-S03 · drive the battle sheets from the PH2-P05 seeded fight. --play opens it in a window."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"tests/godot-workflow"), str(ROOT/"tests/chapter-01"), str(ROOT/"tests/phase-02")]
import verify_scene
from verify_encounter import CASES, state_hash, step, with_saves, worker, write_town_checkpoint
from verify_field import field, require
from art.roles import battle
from tools.build_tideway import stage_battle

SAY = {"cast": "{actor} casts. {n} damage.", "attack": "{actor} attacks. {n} damage.",
       "use_item": "{actor} gives {target} a tonic.", "flee": "{actor} looks for a way out."}


def native(tmp):
    """Run the fixture to its first victory and keep the state hash after every command."""
    subprocess.run(["make", "-s", f"BUILD_DIR={tmp}/native", "CC=cc", f"PYTHON={sys.executable}",
                    f"{tmp}/native/party-adapter"], cwd=ROOT, check=True, capture_output=True)
    rows = json.loads(CASES.read_text())["segments"]["encounter"]
    last = next(i for i, r in enumerate(rows) if any("victory" in e for e in r[2]["events"]))
    rows = rows[:last+1]
    work = tmp/"fight"
    write_town_checkpoint(work/"lantern-ford-v1")
    out = worker(tmp/"native/party-adapter", work, [step("import", source="lantern-ford-source@1"),
                 step("network", mode="denied"), step("restore", slot="town"), *with_saves(rows)])
    require(out[3::2] == [r[2] for r in rows], "native transcript differs from the contract")
    return rows, [state_hash(work/"lantern-ford-v1", f"tick{i}") for i in range(len(rows))]


def script(rows):
    steps = []
    for i, (op, args, reply) in enumerate(rows):
        if op == "inspect" or reply["code"] != "ok" or op == "move" and i == 0:
            continue
        events = [dict(e) for e in reply["events"] if "moved" not in e]
        number = next((v[1] for e in events for k, v in e.items() if k in ("hit", "spell_hit")), 0)
        text = SAY.get(op, "Something stirs in the reeds.").format(
            actor=args.get("actor", ""), target=args.get("target", ""), n=number)
        for event in events:
            if "victory" in event:
                event["text"] = "Victory!"
        steps.append(dict(index=i, actor=args.get("actor", ""), text=text, events=events))
    return steps


# The core has no enemy turn yet. These synthetic cues only exercise the remaining poses.
EXTRA = [dict(index=100+i, actor=n, text="", events=[{"hurt": n}, {"down": n}])
         for i, n in enumerate(("Ira", "Neri", "Toma", "Vale"))]
EXTRA += [dict(index=110+i, actor=n, text="", events=[{kind: ["mote", 1, 1]}])
          for i, (n, kind) in enumerate((n, k) for n in ("Ira", "Neri", "Toma", "Vale") for k in ("hit", "spell_hit"))]


def check_sheets(tmp):
    sheets = {name: list(battle.frames(name)) for name in battle.DRAW}
    count = sum(len(c["ms"]) for c in battle.CLIPS.values())
    for name, cells in sheets.items():
        require(len(cells) == count, name)
        for i, (clip, rows) in enumerate(cells):
            require(any(c != "." for c in rows[-1]), f"{name} {clip} {i} leaves the ground")
            # Only the dark outline may touch a side of the frame.
            for edge in (0, battle.SIZE-1):
                require(all(r[edge] in (".", battle.INK) for r in rows), f"{name} {clip} {i} is cropped")
        for clip in battle.CLIPS:
            strip = [str(rows) for c, rows in cells if c == clip]
            require(len(set(strip)) == len(strip), f"{name} {clip} repeats an exposure")
    source = battle.sources()
    source["assets"][2]["frames"].pop()
    try:
        stage_battle(tmp, source)
    except ValueError as error:
        print("Rejected", error)
    else:
        raise RuntimeError("accepted a missing exposure")
    digest = hashlib.sha256(repr(sheets).encode()).hexdigest()
    print(f"{len(sheets)} heroes, {count*len(sheets)} battle frames, sha256 {digest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--play", action="store_true", help="Watch the fight and try each pose")
    args = parser.parse_args()
    godot = args.godot.resolve()
    verify_scene.__file__ = __file__
    with tempfile.TemporaryDirectory(prefix="battle-") as directory:
        tmp = Path(directory)
        if not args.play:
            check_sheets(tmp)
        rows, hashes = native(tmp)
        original = verify_scene.stage_scenery
        verify_scene.stage_scenery = lambda game: (original(game), stage_battle(game))
        (tmp/"scene").mkdir()
        game, _ = verify_scene.stage(godot, tmp/"scene", "battle_trial.gd")
        fight = dict(field=field("wood", 13, 20, 0, 1).hex(), steps=script(rows), extra=EXTRA)

        def launch(data, *extra, mode=("--headless",), limit=80):
            (game/"fight.json").write_text(json.dumps(data))
            return subprocess.run([godot, "--path", game, *mode, "--audio-driver", "Dummy", *extra],
                                  capture_output=True, text=True, timeout=limit)

        if args.play:
            (game/"fight.json").write_text(json.dumps(fight))
            subprocess.run([godot, "--path", game, "--resolution", "1280x720", "--", "--play"], check=True)
            return
        folder = "-"
        mode = ("--headless",)
        if args.captures:
            target = args.captures.resolve()
            target.mkdir(parents=True, exist_ok=True)
            for old in target.glob("*.png"):
                old.unlink()
            folder, mode = str(target), ("--resolution", "1280x720", "--disable-vsync")
        run = launch(fight, "--quit-after", "30000", "--", folder, mode=mode)
        require(run.returncode == 0 and "ERROR" not in run.stderr, run.stderr[:2000])
        result = json.loads(next(s[8:] for s in run.stdout.splitlines() if s.startswith("A02-S03 ")))
        want = [[s["index"], k, None] for s in fight["steps"]+EXTRA for e in s["events"] for k in e if k != "text"]
        for name, log in result["logs"].items():
            require([[int(r[0]), r[1], None] for r in log] == want, (name, "event order"))
            require(log == result["logs"]["full"], (name, "different clips"))
        require(result["requests"] == 0, "playback sent a command")
        acts = [(r[1], r[2]) for r in result["logs"]["full"] if r[2] and r[0] < 100]
        require(acts == [("spell_hit", "cast"), ("item_used", "cast"), ("hit", "attack"), ("hit", "attack"),
                         ("victory", "victory")], acts)
        print(len(want), "events matched at full motion, reduced motion and skipped. No command was sent.")

        # The same fight replayed after playback ends on the same turn, RNG and rewards.
        again = tmp/"again"
        again.mkdir()
        require(native(again)[1] == hashes, "native state changed")
        print("Core state after every command is unchanged", hashes[-1])
        bad = json.loads(json.dumps(fight))
        bad["steps"][1]["events"] = [{"dance": ["mote"]}]
        run = launch(bad, "--quit-after", "4000", "--", "-")
        require(run.returncode == 1 and "unmapped battle event dance" in run.stderr and "A02-S03 {" not in run.stdout,
                "accepted an unmapped event")
        print("Rejected an unmapped battle event")
    print("A02-S03: battle actions passed")


if __name__ == "__main__":
    main()
