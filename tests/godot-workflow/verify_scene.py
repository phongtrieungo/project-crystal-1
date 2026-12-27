"""Run GW-02 against the Chapter 01 scene and C bridge without exporting a game."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from build_tideway import PIN, stage_cast, stage_scenery
from field_maps import generate


def stage(godot, work, script):
    env = os.environ.copy()
    env.pop("CRYSTAL_FIELD_TEST", None)

    def run(*args, expected=0):
        proc = subprocess.run(args, cwd=work, env=env, text=True, capture_output=True, timeout=90)
        if proc.returncode != expected or "ERROR:" in proc.stderr:
            raise SystemExit(f"{args[0]} exited {proc.returncode}\n{proc.stdout}{proc.stderr}")
        return proc.stdout.strip()

    if run(godot, "--version") != PIN:
        raise SystemExit(f"Expected Godot {PIN}")
    game = work / "game"
    game.mkdir()
    src = ROOT / "frontend"
    run(godot, "--headless", "--dump-gdextension-interface", "--quit")
    generate(work)
    stage_cast(game)
    stage_scenery(game)
    shutil.copy2(work / "field_maps.gd", game)
    for folder in ("chapter", "tideway"):
        for path in (src / folder).glob("*.gd"):
            shutil.copy2(path, game)
    for name in ("project.godot", "crystal_frontend.gdextension", "main.gd"):
        shutil.copy2(src / "godot" / name, game)
    scene = (src / "godot/main.tscn").read_text()
    (game / "main.tscn").write_text(scene.replace("main.gd", script))
    shutil.copy2(Path(__file__).with_name(script), game)
    run("cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-cast-function-type-mismatch",
        "-I" + str(ROOT / "core/include"), "-I.", "-dynamiclib", ROOT / "core/src/crystal_field.c",
        ROOT / "core/src/crystal_journey.c", src / "extension/journey_bridge.c", src / "extension/crystal_gdextension.c",
        "-o", game / "libcrystal_frontend.dylib")
    cmd = (godot, "--headless", "--path", game)
    run(*cmd, "--editor", "--quit-after", "120")
    return game, run


def verify(godot, work):
    game, run = stage(godot, work, "scene.gd")
    cmd = (godot, "--headless", "--path", game)
    for fault, code, expected in [(True, 1, "GW-02: expected one intent, got 2"),
                                  (False, 0, "GW-02: scene passed")]:
        output = run(*cmd, "--", "--leak" if fault else "--clean", expected=code)
        if expected not in output.splitlines():
            raise SystemExit(f"Missing {expected}\n{output}")
        print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    with tempfile.TemporaryDirectory(prefix="gw02-") as tmp:
        verify(parser.parse_args().godot.resolve(), Path(tmp))
