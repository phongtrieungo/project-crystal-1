"""A01-S02 rendered comparison. Keep all generated media outside the checkout."""
import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

SOURCE = Path(__file__).with_name("style_trial.gd").resolve()
PIN = "4.6.1.stable.official.14d19694e"


def render(editor, project, folder, bad=False):
    folder.mkdir()
    command = [editor, "--path", project, "--rendering-method", "gl_compatibility",
               "--audio-driver", "Dummy", "--resolution", "640x360",
               "--script", SOURCE.name, "--", folder]
    if bad:
        command.append("--drift")
    run = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=90)
    print(run.stdout, end="", flush=True)
    messages = (["FAIL foot pivot drift at 1x: 0.5", "FAIL foot pivot drift at 2x: 1.0 "]
                if bad else ["A01-S02: 933840 pixel checks, 0 failures"])
    if (run.returncode != int(bad) or "ERROR:" in run.stdout
            or any(message not in run.stdout for message in messages)):
        raise SystemExit(f"Unexpected renderer result in {folder}")
    hashes = []
    for angle in (35, 40, 45):
        for mode in ("standard", "reduced"):
            for scale in (1, 2):
                name = f"{angle}-{mode}-{scale}x.png"
                digest = hashlib.sha256((folder / name).read_bytes()).hexdigest()
                hashes.append(f"{digest}  {name}\n")
    manifest = "".join(hashes).encode()
    (folder / "SHA256SUMS").write_bytes(manifest)
    return hashlib.sha256(manifest).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True, type=Path)
    args = parser.parse_args()
    editor = args.godot.resolve()
    if subprocess.check_output([editor, "--version"], text=True).strip() != PIN:
        raise SystemExit(f"Use Godot {PIN}")
    output = Path(tempfile.mkdtemp(prefix="crystal-style-")).resolve()
    print(f"Captures {output}", flush=True)
    if SOURCE.parents[2] in output.parents:
        raise SystemExit("Set TMPDIR outside the repository")
    with tempfile.TemporaryDirectory() as directory:
        project = Path(directory)
        (project / "project.godot").write_text("config_version=5\n")
        shutil.copy2(SOURCE, project)
        render(editor, project, output / "drift", bad=True)
        good = render(editor, project, output / "corrected")
        if render(editor, project, output / "repeat") != good:
            raise SystemExit("Repeated render changed")
    print("Corrected and repeated SHA256SUMS match", good)


if __name__ == "__main__":
    main()
