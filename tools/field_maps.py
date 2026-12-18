"""Compile the reviewed CH01-02 topology for both native and desktop consumers."""
import json
from pathlib import Path
import sys

SPEC = Path(__file__).resolve().parents[1] / "specs/chapter-01"
sys.path.insert(0, str(SPEC))
import topology

# Serialized map numbers are stable even when JSON keys are reordered.
MAPS = ("ford", "hall", "shop", "inn", "west", "east", "wood", "upper", "lower", "vault", "road")
GATES = {"open": 0, "pass": 1, "mirrors": 12, "victory": 16, "restored": 32}


def generate(output):
    world = json.loads((SPEC / "maps.json").read_text())
    floors, anchors = topology.validate(world)
    maps = world["maps"]
    lines = ["/* Generated from maps.json */"]
    for i, name in enumerate(MAPS):
        lines.append(f"#define MAP_{name.upper()} {i}")
    lines.append("static const FieldMap maps[] = {")
    for key in MAPS:
        rows = maps[key]["grid"]
        tiles = json.dumps("".join(rows))
        lines.append(f'    {{"{key}", {len(rows[0])}, {len(rows)}, {tiles}}},')
    lines.append("};")
    start = world["start"]
    lines.append(f"static const Cell start = {{{start[1]}, {start[2]}}};")
    approach = topology.flood(floors["wood"] - {tuple(maps["wood"]["points"]["prowler"])},
                              anchors["wood"]["gate"])
    lines.append("static const Cell approach[] = {" +
                 ",".join(f"{{{x},{y}}}" for x, y in sorted(approach)) + "};")
    lines.append("static const Portal portals[] = {")
    for link in world["links"].values():
        ends = []
        for key, x, y, ax, ay in link["ends"]:
            ends.append(f"{{MAP_{key.upper()}, {{{x},{y}}}, {{{ax},{ay}}}}}")
        lines.append("    {" + str(GATES[link["requires"]]) + ", {" + ", ".join(ends) + "}},")
    lines.append("};")
    for name, (x, y) in maps["lower"]["points"].items():
        lines.append(f"static const Cell mirror_{name} = {{{x}, {y}}};")
    (output / "field_maps.inc").write_text("\n".join(lines) + "\n")
    # A script constant survives Godot's resource-only export.
    (output / "field_maps.gd").write_text("extends RefCounted\nconst DATA = " +
                                          json.dumps(world, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
