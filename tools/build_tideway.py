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
    """Embed the original A02-S04 field sheets as a resource-only script constant."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from art.roles import heroes
    from tools import asset_pack

    party = ["hero." + name for name in heroes.HEROES]
    townsfolk = {name: "folk." + name for name in heroes.FOLK}
    w, h, n = heroes.W, heroes.H, heroes.COLUMNS
    wanted = set(party) | set(townsfolk.values())
    source = heroes.sources() if source is None else source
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
        if item["size"] != [w*n, h*4] or len(item["frames"]) > n*4:
            raise ValueError(f"{key}: invalid atlas")
        for i in range(n*4):
            x, y = i % n * w, i // n * h
            expected = dict(rect=[x, y, w, h], pivot=[w//2, h], ms=heroes.TIMES[i % n])
            foot = 4 * ((y + h - 1) * w * n + x)
            if (i >= len(item["frames"]) or item["frames"][i] != expected
                    or not any(pixels[key][foot+3:foot+4*w:4])):
                raise ValueError(f"{key}: missing frame {i}")
        sheets[key] = dict(sha256=item["sha256"],
                           rgba=base64.b64encode(zlib.compress(pixels[key])).decode())
    data = dict(cell=[w, h], columns=n, party=party, townsfolk=townsfolk, sheets=sheets, sourceHash=manifest["sourceHash"])
    (game / "field_cast.gd").write_text("extends RefCounted\nconst DATA = " + json.dumps(data) + "\n")


def stage_battle(game, source=None):
    """Embed the A02-S03 battle sheets with their clip timing for the battle presenter."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from art.roles import battle
    from tools import asset_pack

    source = battle.sources() if source is None else source
    side, columns = battle.SIZE, battle.COLUMNS
    expected = [dict(rect=[c*side, r*side, side, side], pivot=[side//2, side], ms=ms)
                for r, clip in enumerate(battle.CLIPS.values()) for c, ms in enumerate(clip["ms"])]
    if {item["id"] for item in source["assets"]} != {"battle." + name for name in battle.DRAW}:
        raise ValueError("incomplete battle cast")
    with tempfile.TemporaryDirectory() as tmp:
        pack = Path(tmp) / "battle.pack"
        pack.write_bytes(asset_pack.compile_pack(source))
        manifest, pixels = asset_pack.load(pack)
    sheets = {}
    for item in manifest["assets"]:
        for i, frame in enumerate(expected):
            if i >= len(item["frames"]) or item["frames"][i] != frame:
                raise ValueError(f"{item['id']}: missing frame {i}")
            x, y = frame["rect"][:2]
            foot = 4 * ((y + side - 1) * side * columns + x)
            if not any(pixels[item["id"]][foot+3:foot+4*side:4]):
                raise ValueError(f"{item['id']}: frame {i} leaves the ground")
        sheets[item["id"]] = dict(sha256=item["sha256"],
                                  rgba=base64.b64encode(zlib.compress(pixels[item["id"]])).decode())
    data = dict(cell=side, columns=columns, clips=battle.CLIPS, sheets=sheets, sourceHash=manifest["sourceHash"])
    text = json.dumps(data)
    (game / "battle_cast.gd").write_text("extends RefCounted\nconst DATA = " + text + "\n")
    shutil.copy2(ROOT / "frontend/battle/battle_actor.gd", game)


def stage_foes(game, source=None):
    """Embed the A06-S01 opponents and target marker after checking tiers, footing and anchors."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from art.foes import foes
    from tools import asset_pack

    source = foes.sources() if source is None else source
    sides = {"foe." + name: foes.TIERS[foe["tier"]] for name, foe in foes.FOES.items()} | {"mark.target": 24}
    if {item["id"] for item in source["assets"]} != set(sides):
        raise ValueError("incomplete opponents")
    with tempfile.TemporaryDirectory() as tmp:
        pack = Path(tmp) / "foes.pack"
        pack.write_bytes(asset_pack.compile_pack(source))
        manifest, pixels = asset_pack.load(pack)
    sheets, info = {}, {}
    for item in manifest["assets"]:
        key, side = item["id"], sides[item["id"]]
        if item["size"] != [side, side] or item["frames"] != [dict(rect=[0, 0, side, side], pivot=[side//2, side], ms=1000)]:
            raise ValueError(f"{key}: frame does not match its size tier")
        solid = [[pixels[key][4*(y*side+x)+3] > 0 for x in range(side)] for y in range(side)]
        if key != "mark.target":
            foe = foes.FOES[key[4:]]
            air = next(y for y, row in enumerate(reversed(solid)) if any(row))
            if foe["stance"] == "grounded" and air or foe["stance"] == "hovering" and air < foes.CLEARANCE:
                raise ValueError(f"{key}: {foe['stance']} foe has {air} pixels of air")
            left, tip = side//2 + foe["mark"][0] - 12, foe["mark"][1]
            if any(any(row[max(0, left):left+24]) for row in solid[:max(0, side-tip)]) or not 0 <= left <= side-24:
                raise ValueError(f"{key}: marker covers its own foe")
            info[key[4:]] = {k: v for k, v in foe.items() if k not in ("draw", "zoom")} | dict(side=side)
        sheets[key] = dict(side=side, solid=sum(map(sum, solid)), sha256=item["sha256"],
                           rgba=base64.b64encode(zlib.compress(pixels[key])).decode())
    data = dict(foes=info, sheets=sheets, sourceHash=manifest["sourceHash"])
    (game / "foe_cast.gd").write_text("extends RefCounted\nconst DATA = " + json.dumps(data) + "\n")
    shutil.copy2(ROOT / "frontend/battle/battle_foe.gd", game)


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
        core = ("crystal_field.c", "crystal_journey.c") if chapter else ("crystal_core.c",)
        bridge = "journey_bridge.c" if chapter else "tideway_bridge.c"
        if chapter:
            from field_maps import generate
            generate(work)
            stage_cast(game)
            stage_scenery(game)
            shutil.copy2(work / "field_maps.gd", game)
            for script in (src / "chapter").glob("*.gd"):
                shutil.copy2(script, game)
        run("cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-cast-function-type-mismatch",
            "-I" + str(ROOT / "core/include"), "-I.", "-dynamiclib", *(ROOT / "core/src" / name for name in core),
            src / "extension" / bridge, src / "extension/crystal_gdextension.c",
            "-o", game / "libcrystal_frontend.dylib")
        for name in ("main.gd", "main.tscn", "crystal_frontend.gdextension", "project.godot"):
            shutil.copy2(src / "godot" / name, game / name)
        for script in (src / "tideway").glob("*.gd"):
            shutil.copy2(script, game / script.name)
        scene = game / "main.tscn"
        entry = "journey.gd" if chapter else "tideway.gd"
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
