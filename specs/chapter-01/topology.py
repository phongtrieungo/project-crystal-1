"""CH01-02 planning geometry. Coordinates are (column, row), north is up."""
from collections import deque
from copy import deepcopy
import json
from pathlib import Path

# Independent expectations from the chapter beats, including the two return paths.
LINKS = {
    **{room: ("ford", room, "open") for room in ("hall", "shop", "inn", "west", "east")},
    "gate": ("ford", "wood", "pass"),
    "mouth": ("wood", "upper", "open"),
    "stairs": ("upper", "lower", "open"),
    "seal": ("lower", "vault", "mirrors"),
    "return": ("vault", "upper", "victory"),
    "barrier": ("wood", "road", "restored"),
}
POINTS = {
    "ford": {"lantern": "L", "ferry": "L"}, "hall": {"sen": "N"},
    "shop": {"merchant": "N"}, "inn": {"host": "N"},
    "west": {"boatman": "N"}, "east": {"lamplighter": "N"},
    "wood": {"cache": "C", "fork": "L", "flood_mark": "L", "prowler": "!"},
    "upper": {"chest": "C", "reflection": "L"}, "lower": {"left": "M", "right": "M"},
    "vault": {"warden": "!"}, "road": {"sign": "S"},
}
FLOOR = ".,="


def require(test, message):
    if not test:
        raise ValueError(message)


def coords(values, length, label):
    require(len(values) == length and all(type(v) is int for v in values), label + " coordinates")
    return tuple(values)


def adjacent(pos):
    x, y = pos
    return ((x, y-1), (x+1, y), (x, y+1), (x-1, y))


def flood(floor, start):
    parents = {start: None}
    queue = deque([start])
    while queue:
        pos = queue.popleft()
        for step in adjacent(pos):
            if step in floor and step not in parents:
                parents[step] = pos
                queue.append(step)
    return parents


def validate(world):
    maps, links = world["maps"], world["links"]
    require(world["pack"] == "fading-light@1" and world["version"] == 1, "map version")
    require(maps.keys() == POINTS.keys(), "map inventory")
    require(links.keys() == LINKS.keys(), "exit inventory")
    require(world["start"][0] == "ford", "wrong opening map")
    floors, doors = {}, set()
    anchors = {k: {} for k in maps}
    for key, area in maps.items():
        grid = area["grid"]
        require(grid and grid[0] and all(len(row) == len(grid[0]) for row in grid), key + " grid")
        tiles = {(x, y): ch for y, row in enumerate(grid) for x, ch in enumerate(row)}
        require(set(tiles.values()) <= set(FLOOR + "T#~BDNCLM!S"), key + " unknown tile")
        doors.update((key, pos) for pos, ch in tiles.items() if ch == "D")
        points = {name: coords(xy, 2, name) for name, xy in area["points"].items()}
        require(points.keys() == POINTS[key].keys(), key + " point IDs")
        require({pos: ch for pos, ch in tiles.items() if ch in "NCLM!S"} ==
                {pos: POINTS[key][name] for name, pos in points.items()}
                and len(set(points.values())) == len(points), key + " point placement")
        floor = floors[key] = {pos for pos, ch in tiles.items() if ch in FLOOR}
        if key == "wood":
            floor.add(points["prowler"])  # traversable only after resolving the encounter
        for name, pos in points.items():
            require(any(p in floor for p in adjacent(pos)), key + " inaccessible " + name)
    for name, (src, dst, gate) in LINKS.items():
        link = links[name]
        require(link["requires"] == gate, name + " requires " + gate)
        require([end[0] for end in link["ends"]] == [src, dst], name + " wrong endpoints")
        for key, x, y, ax, ay in link["ends"]:
            coords([x, y, ax, ay], 4, name)
            door, spawn = (x, y), (ax, ay)
            require((key, door) in doors, f"{name} {key} unmarked or duplicate door")
            doors.remove((key, door))
            require(spawn in adjacent(door) and spawn in floors[key] and
                    maps[key]["grid"][ay][ax] in FLOOR, f"{name} {key} unsafe arrival {spawn}")
            anchors[key][name] = spawn
    require(not doors, f"unlinked doors {doors}")
    start = coords(world["start"][1:], 2, "opening")
    require(start in floors["ford"], "unsafe opening")
    require(world["resume"][0] == "road", "wrong completion map")
    resume = coords(world["resume"][1:], 2, "completion")
    require(resume in floors["road"] and resume in adjacent(maps["road"]["points"]["sign"]),
            "unsafe completed save")
    for key, floor in floors.items():
        origin = start if key == "ford" else next(iter(anchors[key].values()))
        reached = flood(floor, origin)
        for name, pos in anchors[key].items():
            require(pos in reached, f"{name} {key} unreachable return tile {pos}")
        require(set(reached) == floor, key + " disconnected walkable tiles")
    before = floors["wood"] - {tuple(maps["wood"]["points"]["prowler"])}
    require(anchors["wood"]["mouth"] not in flood(before, anchors["wood"]["gate"]),
            "prowler bypass")
    stages(world, anchors)
    return floors, anchors


def stages(world, anchors):
    """Flood reachable maps from the square at each persistent quest boundary."""
    expected = {"ford", "hall", "shop", "inn", "west", "east"}
    flags, traversed = set(), set()
    for condition, unlocked in (("open", set()), ("pass", {"wood", "upper", "lower"}),
                                ("mirrors", {"vault"}), ("victory", set()), ("restored", {"road"})):
        flags.add(condition)
        expected.update(unlocked)
        seen = {"ford"}
        queue = deque(["ford"])
        while queue:
            key = queue.popleft()
            for name in anchors[key]:
                link = world["links"][name]
                if link["requires"] not in flags:
                    continue
                a, b = link["ends"]
                target = b if a[0] == key else a
                dest = target[0]
                require(anchors[dest][name] == tuple(target[3:]), name + " wrong destination")
                traversed.add((key, name))
                if dest not in seen:
                    seen.add(dest)
                    queue.append(dest)
        require(seen == expected, f"{condition} unexpected reachability {sorted(seen ^ expected)}")
    require(len(traversed) == 2 * len(LINKS), "missing directed exit")


def journey(world, floors, anchors, order=("left", "right")):
    """Trace a continuous path. Every change of map uses a declared threshold."""
    key, x, y = world["start"]
    pos = (x, y)
    flags = {"open"}
    legs = []

    def walk(goal, label):
        nonlocal pos
        parents = flood(floors[key], pos)
        require(goal in parents, f"{key} cannot reach {label}")
        path = [goal]
        while path[-1] != pos:
            path.append(parents[path[-1]])
        legs.append((key, label, path[::-1]))
        pos = goal

    def visit(name):
        target = tuple(world["maps"][key]["points"][name])
        walk(next(p for p in adjacent(target) if p in floors[key]), name)

    def cross(name):
        nonlocal key, pos
        require(world["links"][name]["requires"] in flags, name + " locked")
        walk(anchors[key][name], name)
        a, b = world["links"][name]["ends"]
        key = b[0] if key == a[0] else a[0]
        pos = anchors[key][name]

    cross("hall")
    visit("sen")
    flags.add("pass")
    cross("hall")
    cross("gate")
    walk(tuple(world["maps"]["wood"]["points"]["prowler"]), "prowler")
    cross("mouth")
    cross("stairs")
    for mirror in order:
        visit(mirror)
        flags.add(mirror)
    if {"left", "right"} <= flags:
        flags.add("mirrors")
    cross("seal")
    visit("warden")
    flags.add("victory")
    cross("return")
    cross("mouth")
    cross("gate")
    cross("hall")
    visit("sen")
    flags.add("restored")
    cross("hall")
    cross("gate")
    cross("barrier")
    walk(tuple(world["resume"][1:]), "sign")
    return legs


def self_test(world):
    for fault, expected in (("island", "hall ford unreachable return tile"),
                            ("door", "stairs lower unsafe arrival"),
                            ("shortcut", "return requires victory"),
                            ("road", "barrier requires restored")):
        bad = deepcopy(world)
        if fault == "island":
            grid = bad["maps"]["ford"]["grid"]
            for x, y in adjacent((8, 7)):
                if grid[y][x] != "D":
                    grid[y] = grid[y][:x] + "#" + grid[y][x+1:]
        elif fault == "door":
            bad["links"]["stairs"]["ends"][1][4] = 16
        else:
            bad["links"]["return" if fault == "shortcut" else "barrier"]["requires"] = "open"
        try:
            validate(bad)
        except ValueError as error:
            require(expected in str(error), f"wrong diagnostic {error}")
            print("Rejected", error)
        else:
            raise ValueError("missed " + fault)


def check(test=False):
    world = json.loads(Path(__file__).with_name("maps.json").read_text())
    if test:
        self_test(world)
    floors, anchors = validate(world)
    legs = journey(world, floors, anchors)
    journey(world, floors, anchors, ("right", "left"))
    print(f"CH01-02: {len(floors)} maps, {len(LINKS)*2} directed exits, "
          f"{sum(len(path)-1 for _, _, path in legs)} walking steps, both mirror orders")
    return world, legs
