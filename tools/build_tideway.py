"""Stage and export Tideway or Chapter 01 for Apple Silicon using pinned Godot."""
import argparse
import base64
import json
import sys
import zlib
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PIN = "4.6.1.stable.official.14d19694e"
SCENERY = ("town/exteriors.gd", "town/interiors.gd", "cave/echo.gd", "cave/depths.gd",
           "cave/sanctuary.gd", "terrain/water.gdshader")


def stage_cast(game, source=None):
    """Embed the original A02 field sheets as a resource-only script constant."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from art.roles import walk
    from tools import asset_pack

    party = ["walk." + role + ".base" for role in ("warden", "spark", "ranger", "medic")]
    townsfolk = {name: "walk." + role + ".town" for name, role in (
        ("sen", "keeper"), ("merchant", "vendor"), ("host", "villager"),
        ("boatman", "villager"), ("lamplighter", "villager"))}
    wanted = set(party) | set(townsfolk.values())
    source = walk.sources() if source is None else source
    selected = [item for item in source["assets"] if item["id"] in wanted]
    if {item["id"] for item in selected} != wanted:
        raise ValueError("incomplete Chapter 01 cast")
    with tempfile.TemporaryDirectory() as tmp:
        pack = Path(tmp) / "cast.pack"
        pack.write_bytes(asset_pack.compile_pack(dict(source, assets=selected)))
        manifest, pixels = asset_pack.load(pack)
    sheets = {}
    for item in manifest["assets"]:
        key = item["id"]
        if item["size"] != [256, 192] or len(item["frames"]) > 32:
            raise ValueError(f"{key}: invalid atlas")
        for i in range(32):
            x, y = i % 8 * 32, i // 8 * 48
            expected = dict(rect=[x, y, 32, 48], pivot=[16, 48], ms=walk.TIMES[i % 8])
            foot = 4 * ((y + 47) * 256 + x)
            if (i >= len(item["frames"]) or item["frames"][i] != expected
                    or not any(pixels[key][foot+3:foot+128:4])):
                raise ValueError(f"{key}: missing frame {i}")
        sheets[key] = dict(sha256=item["sha256"],
                           rgba=base64.b64encode(zlib.compress(pixels[key])).decode())
    data = dict(party=party, townsfolk=townsfolk, sheets=sheets, sourceHash=manifest["sourceHash"])
    (game / "field_cast.gd").write_text("extends RefCounted\nconst DATA = " + json.dumps(data) + "\n")


def stage_scenery(game):
    """Embed the outdoor terrain and grove sheets, then copy the original scene modules."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from art.field import terrain
    from art.terrain import forest, water
    from tools import asset_pack

    def packed(data):
        return base64.b64encode(zlib.compress(data, 9)).decode()

    maps = json.loads((ROOT / "specs/chapter-01/maps.json").read_text())["maps"]
    tiles, layout = terrain.compose(maps)
    grove = {kind: [f"grove.{kind}.{name}.day" for name in forest.VARIANTS[kind]]
             for kind in ("tree", "bush")}
    source = forest.sources()
    wanted = {key for keys in grove.values() for key in keys}
    selected = [item for item in source["assets"] if item["id"] in wanted]
    if {item["id"] for item in selected} != wanted:
        raise ValueError("incomplete Chapter 01 grove")
    with tempfile.TemporaryDirectory() as tmp:
        pack = Path(tmp) / "grove.pack"
        pack.write_bytes(asset_pack.compile_pack(dict(source, assets=selected)))
        manifest, pixels = asset_pack.load(pack)
    data = dict(pad=terrain.PAD, count=len(tiles), layout=layout, grove=grove,
                day=packed(b"".join(tiles)), dusk=packed(b"".join(map(terrain.dim, tiles))),
                currents=base64.b64encode(water.currents()).decode(), sourceHash=manifest["sourceHash"],
                sprites={item["id"]: dict(size=item["size"], sha256=item["sha256"],
                                          rgba=packed(pixels[item["id"]])) for item in manifest["assets"]})
    (game / "field_terrain.gd").write_text("extends RefCounted\nconst DATA = " + json.dumps(data) + "\n")
    for name in SCENERY:
        shutil.copy2(ROOT / "art" / name, game)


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
            stage_cast(game)
            stage_scenery(game)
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
