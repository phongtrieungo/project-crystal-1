"""Stage and export Tideway or Chapter 01 for Apple Silicon using pinned Godot."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PIN = "4.6.1.stable.official.14d19694e"


def build(godot, template, output, chapter=False):
    name_app = "FadingLight" if chapter else "Tideway"
    version = subprocess.check_output([godot, "--version"], text=True).strip()
    if version != PIN:
        raise RuntimeError(f"expected {PIN}, got {version}")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="crystal-tideway-") as tmp:
        work = Path(tmp)
        game = work / "game"
        game.mkdir()
        def run(*args):
            subprocess.run(args, cwd=work, check=True, timeout=150)
        run(godot, "--headless", "--dump-gdextension-interface", "--quit")
        src = ROOT / "frontend"
        core = "crystal_field.c" if chapter else "crystal_core.c"
        bridge = "field_bridge.c" if chapter else "tideway_bridge.c"
        if chapter:
            from field_maps import generate
            generate(work)
            shutil.copy2(work / "field_maps.gd", game)
            for script in (src / "chapter").glob("*.gd"):
                shutil.copy2(script, game)
        run("cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-cast-function-type-mismatch",
            "-I" + str(ROOT / "core/include"), "-I.", "-dynamiclib", ROOT / "core/src" / core,
            src / "extension" / bridge, src / "extension/crystal_gdextension.c",
            "-o", game / "libcrystal_frontend.dylib")
        for name in ("main.gd", "main.tscn", "crystal_frontend.gdextension", "project.godot"):
            shutil.copy2(src / "godot" / name, game / name)
        for script in (src / "tideway").glob("*.gd"):
            shutil.copy2(script, game / script.name)
        scene = game / "main.tscn"
        entry = "field.gd" if chapter else "tideway.gd"
        scene.write_text(scene.read_text().replace("main.gd", entry)
                         .replace("LanternFordPresentation", name_app))
        project = game / "project.godot"
        project.write_text(project.read_text().replace("Project Crystal · Lantern Ford HD-2D", name_app)
                           + "\ntextures/vram_compression/import_etc2_astc=true\n")
        (game / "export_presets.cfg").write_text(f"""[preset.0]
name="macOS"
platform="macOS"
runnable=true
export_filter="all_resources"
include_filter=""
exclude_filter=""
[preset.0.options]
application/bundle_identifier="org.projectcrystal.{name_app.lower()}"
application/short_version="0.1"
application/version="0.1"
codesign/codesign=1
custom_template/release="{template}"
binary_format/architecture="universal"
""")
        run(godot, "--headless", "--path", game, "--editor", "--quit-after", "120")
        archive = output / (name_app + ".zip")
        run(godot, "--headless", "--path", game, "--export-release", "macOS", archive)
        run("ditto", "-x", "-k", archive, output)
        run("codesign", "--verify", "--deep", output / (name_app + ".app"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True, type=Path)
    parser.add_argument("--template", required=True, type=Path)
    parser.add_argument("--chapter", action="store_true", help="Export the Chapter 01 field build")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    target = args.output or ROOT / ("build/chapter-01" if args.chapter else "build/tideway")
    build(args.godot.resolve(), args.template.resolve(strict=True), target.resolve(), args.chapter)
