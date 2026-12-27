"""A03-S01 · original indexed ground, clockwise NW NE SE SW corner materials."""
from functools import lru_cache
from itertools import groupby, product

# shadow, base, light, accent. Reserve the brightest gold for interactions.
PALETTE = {
    "g": ("548456 79a852 99ba57 bcd36d", "334962 405c68 4a7071 62847e"),
    "e": ("b5784c dcac72 ebbe80 f3d695", "353951 46506b 565d78 646f8a"),
    "p": ("91715e c0a58b d9c3a2 edd4ab", "33334d 515974 69718a 8890a1"),
    "c": ("563e4a 886052 ac7958 d79a62", "22253e 363451 484764 5d6481"),
    "s": ("cc965e edc47e f5d795 ffe5ae", "44455e 616580 707b99 8996ac"),
    "w": ("196981 26859b 49b1af 98dbcb", "1b304e 224264 315d7a 658ba0"),
}
# One transition per cell. Separate unrelated surfaces with a full vertex row.
BANDS = ("ge", "ep", "gc", "gs", "sw")
SIZE = 32


def keys():
    yield from (m * 4 for m in PALETTE)
    for band in BANDS:
        for corners in product(band, repeat=4):
            if len(set(corners)) == 2:
                yield "".join(corners)


def tile_id(key, night):
    return "ground." + key + (".night" if night else ".day")


def layout(vertices, available, night):
    """Resolve a rectangular vertex lattice before handing anything to Godot."""
    if len(vertices) < 2 or len(vertices[0]) < 2 or len(set(map(len, vertices))) != 1:
        raise ValueError("invalid terrain lattice")
    rows = []
    for y, (a, b) in enumerate(zip(vertices, vertices[1:])):
        row = []
        for x in range(len(a) - 1):
            key = tile_id(a[x:x+2] + b[x:x+2][::-1], night)
            if key not in available:
                raise ValueError(f"missing {key} at ({x},{y})")
            row.append(key)
        rows.append(row)
    return rows


@lru_cache(maxsize=6*SIZE*SIZE)
def surface(m, x, y):
    """Hand-set motifs repeat on a 31-pixel period including the shared edge."""
    u, v = x % 31, y % 31
    if m == "g":
        for a, b in ((3, 8), (19, 4), (12, 22), (25, 16)):
            dx, dy = u - a, v - b
            if (dx, dy) in ((0, 0), (1, 1), (2, -1), (2, 0), (4, 0)):
                return 3 if dy < 0 else 2
            if dy == 2 and 0 <= dx <= 3:
                return 0
        if (u-6)**2 + 2*(v-28)**2 < 12:
            return 2
    elif m == "c":
        # Angular rock facets. Wrap distances to continue across repeated cliffs.
        stones = ((4, 4), (20, 7), (11, 15), (27, 21), (9, 28))
        def facet(center):
            dx = (u-center[0]+15) % 31 - 15
            dy = (v-center[1]+15) % 31 - 15
            return (max(2*abs(dx), 3*abs(dy), abs(dx)+2*abs(dy)), dx, dy)
        first, second = sorted(map(facet, stones))[:2]
        distance, dx, dy = first
        if second[0] - distance <= 1:
            return 0
        if dy < -2 and second[0] - distance <= 5:
            return 3
        return 1 if dy > 2 or dx > 5 else 2
    elif m == "p":
        h = 8
        line = v % h
        side = (u + 7*(v // h)) % 16
        if line == 0 or side == 0 or (line == 1 and side == 1):
            return 0
        if line == 1 or side == 1:
            return 3
        return 1 if (v // h + u // 16) % 3 == 0 or line >= h-2 else 2
    elif m == "w":
        if (u + 3*v//5) % 17 < 6 and v in (5, 19):
            return 2
        if v in (8, 22) and 12 <= u <= 18:
            return 0
    else:
        for a, b in ((4, 7), (17, 5), (11, 18), (23, 25), (6, 28)):
            if u in (a, a+1) and v in (b, b+1):
                return 2 if v == b else 0
        if m == "s" and (u-23)**2 + (v-12)**2 <= 3:
            return 3
    return 1


def layers(key, night):
    colors = {m: PALETTE[m][night].split() for m in key}
    band = next((b for b in BANDS if set(key) == set(b)), None)
    if band:
        a, b = band
        nw, ne, se, sw = (int(k == b) for k in key)

    def pixel(x, y):
        if not band:
            return colors[key[0]][surface(key[0], x, y)]
        # Integer bilinear field. The ripple vanishes on all four boundaries.
        weight = ((31-y)*((31-x)*nw + x*ne) + y*((31-x)*sw + x*se))
        weight += min(x, y, 31-x, 31-y) * ((x//3 + y//2) % 5 - 2) * 3
        if band == "sw":
            if 410 <= weight < 480:
                return colors[a][0]  # wet sand
            if 480 <= weight < 544:
                return colors[b][3]  # foam
            if 544 <= weight < 680:
                return colors[b][2]
        elif band == "gc" and 400 <= weight < 740:
            # Three broken ledges from the foot of the slope to its rim.
            if weight < 465:
                return colors[a][0]
            if weight < 620:
                return colors[b][0 if ((x % 31)//4 + (y % 31)//3) % 4 == 0 else 1]
            return colors[b][3 if weight > 690 else 2]
        elif 432 <= weight < 493:
            return colors[a][0]
        elif 493 <= weight < 537:
            return colors[b][3]
        m = a if weight < 480 else b
        return colors[m][surface(m, x, y)]

    for y in range(SIZE):
        x = 0
        for color, run in groupby(pixel(x, y) for x in range(SIZE)):
            length = sum(1 for _ in run)
            yield [x, y, length, 1, color + "ff"]
            x += length


def sources():
    assets = [dict(id=tile_id(k, night), kind="sprite", requires=[], size=[32, 32],
                   frames=[dict(rect=[0, 0, 32, 32], pivot=[16, 16], ms=1)],
                   source=list(layers(k, night)))
              for k in keys() for night in (False, True)]
    return dict(version=1, pack="ground", revision=1, assets=assets,
                provenance=dict(origin="project-original", creator="Codex for Project Crystal",
                                rights="original terrain study",
                                inventory="docs/knowledge/ground.md#sources"))
