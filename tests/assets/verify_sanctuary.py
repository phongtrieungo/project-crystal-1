"""A05-S02 · isolate the renderer from the native field and replay appearances."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"tests/chapter-01")]
from verify_field import compile_bridge, field, require
from tools.build_tideway import PIN


def snapshots(call, profile):
    call(f"start {profile}")

    def restore(blob):
        row = call(f"load {profile} {blob}")
        require(row["status"] == 0 and row["bytes"] == blob, row)
        return row

    for x, facing, expected in [(4, 3, 7), (18, 1, 11)]:
        restore(field("lower", x, 6, facing, 3, profile).hex())
        row = call("step 2 0")
        require((row["event"], row["flags"]) == (5, expected), row)
        again = call("step 2 0")
        require(again["status"] == 28 and again["bytes"] == row["bytes"], again)

    # No chest bit exists in FLD1. Keep its synthetic snapshot separate.
    def project(blob, opened):
        row = restore(blob)
        flags = row["flags"]
        gate = call("step 2 0")
        if flags in (15, 31):
            require((gate["status"], gate["event"], gate["map"]) == (0, 3, "vault"), gate)
        else:
            require(gate["status"] == 23 and gate["bytes"] == blob, gate)
        return [bool(flags & 4), bool(flags & 8), gate["event"] == 3, opened, bool(flags & 16)]

    rows = {}
    for key, flags in [("closed", 3), ("west", 7), ("east", 11), ("clear", 15), ("lit", 31)]:
        blob = field("lower", 11, 1, 0, flags, profile).hex()
        rows[key] = project(blob, False)
    blob = field("lower", 11, 1, 0, 31, profile).hex()
    saved = json.dumps([blob, True])
    rows["opened"] = project(blob, True)
    restore(field("lower", 11, 1, 0, 3, profile).hex())
    rows["restored"] = project(*json.loads(saved))
    require(rows["restored"] == rows["opened"], rows)
    return rows, restore(blob)["bytes"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True, type=Path)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    editor = args.godot.resolve()
    require(subprocess.check_output([editor, "--version"], text=True).strip() == PIN, PIN)
    work = Path(tempfile.mkdtemp(prefix="crystal-sanctuary-")).resolve()
    require(ROOT not in work.parents, "Use TMPDIR outside Git")
    print(work, flush=True)
    call = compile_bridge(work)
    game = work/"game"
    game.mkdir()
    # No native extension, command channel, inventory or writable player save.
    for name in ("main.tscn", "project.godot"):
        shutil.copy2(ROOT/"frontend/godot"/name, game)
    project = game/"project.godot"
    project.write_text(project.read_text().replace("1280", "1024").replace("720", "864").replace("Lantern Ford HD-2D", "Sanctuary"))
    shutil.copy2(ROOT/"art/cave/sanctuary.gd", game)
    shutil.copy2(Path(__file__).with_name("sanctuary_trial.gd"), game/"main.gd")
    command = [editor, "--path", game, "--audio-driver", "Dummy"]
    previous = None
    for profile in (1, 2):
        rows, before = snapshots(call, profile)
        source = game/"states.json"
        original = json.dumps(rows)
        source.write_text(original)
        if args.preview:
            subprocess.run(command+["--", "--preview"], cwd=work, check=True)
            return
        run = subprocess.run(command+["--quit-after", "600"], cwd=work, capture_output=True,
                             text=True, timeout=90)
        log = run.stdout+run.stderr
        print(log[:1200])
        require(run.returncode == 0 and "ERROR:" not in log and "A05-S02 passed 8" in log, "render failed")
        current = call(f"test {profile} {before}")
        require(source.read_text() == original and current["status"] == 0 and current["bytes"] == before,
                "presentation changed state")
        files = sorted(game.glob("*.png"))
        require(len(files) == 32, len(files))
        digest = hashlib.sha256(b"".join(hashlib.sha256(f.read_bytes()).digest() for f in files)).hexdigest()
        print(profile, "captures", digest)
        require(previous in (None, digest), "profile mismatch")
        previous = digest
        out = work/str(profile)
        out.mkdir()
        for path in files:
            path.rename(out/path.name)


if __name__ == "__main__":
    main()
