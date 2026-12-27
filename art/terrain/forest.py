"""A03-S02 · hand-drawn indexed scenery and deterministic presentation choices."""
from hashlib import sha256
from math import cos, radians, sin, sqrt

from art.roles.roster import Grid

# One shared index map for daylight and moonlight. Uppercase is sunward.
PALETTES = (
    "211d38 523936 935538 cb8852 12434b 176053 218167 55a654 a9c852 "
    "904437 cf642d f9ac40 393451 63566a 967b78 c49d87 e6c4a2 ffb747 fff9c8",
    "161931 30253c 53405b 886075 14233c 18354c 205268 327a83 69a698 "
    "532e50 844058 d27954 24213f 373656 51597e 727da1 b4bfd0 ffb747 fff9c8",
)
INDEX = "ktbBdfgGLrROihsSHyw"
SIZES = {"tree": (64, 80), "bush": (32, 24), "rock": (36, 28),
         "mountain": (112, 100), "bell": (20, 36)}
VARIANTS = {
    "tree": ("alder", "fir", "copper"),
    "bush": ("berry", "juniper", "rust"),
    "rock": ("slate", "flint", "shale"),
    "mountain": ("ridge", "saddle", "spur"),
    "bell": ("post",),
}


class Canvas(Grid):
    def __init__(self, width, height):
        self.rows = [["."] * width for _ in range(height)]

    def fill(self, c, x, y, width=1, height=1):
        if not (0 <= x <= len(self.rows[0])-width and 0 <= y <= len(self.rows)-height):
            raise ValueError((c, x, y, width, height))
        for row in self.rows[y:y+height]:
            row[x:x+width] = [c]*width

    def outline(self):
        for y, row in enumerate(self.rows):
            for x, c in enumerate(row):
                if c != ".":
                    continue
                for i, j in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)):
                    if (0 <= i < len(row) and 0 <= j < len(self.rows)
                            and self.rows[j][i] not in ".k"):
                        row[x] = "k"
                        break


def leaves(p, x, y, radius, colors):
    low, mid, high, tip = colors
    p.oval(low, x, y, radius, radius*3//4)
    p.oval(mid, x-1, y-2, radius-1, radius*3//5)
    for dx, dy in ((-4, 0), (2, -3), (5, 1), (-1, 2)):
        u, v = x+dx*radius//8, y+dy*radius//8
        p.oval(high, u, v-2, radius//3, radius//4)
        p.fill(tip, u-2, v-3-radius//5, 3)
        p.fill(mid, u+1, v-1, 2)


def draw(p, kind, variant):
    colors = ("fgGL", "dfgG", "trRO")[variant]
    if kind == "tree":
        p.oval("d", 32, 75, 20, 3)
        p.fill("t", 27, 35, 10, 44)
        p.fill("b", 28, 48, 5, 29)
        p.fill("B", 28, 54, 2, 17)
        for step in range(8):
            p.fill("t", 27-step, 71+step, 10+2*step)
            p.fill("b", 28-step, 71+step, 4)
            p.fill("t", 16+2*step, 47+step, 5, 3)
        if variant == 1:
            for top, radius in ((35, 27), (20, 23), (3, 17)):
                for dy in range(30):
                    span = 1 + dy*radius//30
                    for dx in range(-span, span+1):
                        fringe = abs(dx)//4 % 3
                        c = "d" if dy > 24 else ("f" if dx > 0 else "g")
                        if dx < 0 and (dy + dx//3) % 9 < 2:
                            c = "G"
                        p.fill(c, 32+dx, top+dy+fringe)
        else:
            for x, y, r in ((32, 41, 21), (15, 39, 13), (47, 36, 14),
                            (30, 46, 12), (19, 24, 13), (41, 21, 15), (29, 14, 13)):
                leaves(p, x, y + (x % 5 if variant else 0), r, colors)
    elif kind == "bush":
        for x, y, r in ((16, 11, 9), (8, 16, 6), (23, 15, 7), (15, 18, 5)):
            leaves(p, x, y, r, colors)
        for x, y in ((8, 10), (18, 15), (22, 9)):
            p.fill("O" if variant != 2 else "L", x, y, 2, 2)
    elif kind == "bell":
        p.fill("t", 8, 3, 4, 32)
        p.fill("B", 8, 4, 1, 30)
        p.stamp(1, 2, """
        .......yyy........
        ......yywyy.......
        .....yyyyyyy......
        ..BBBBBBBBBBBBBB..
        ..tttttttttttttt..
        .......kkk........
        ......yyyyy.......
        .....ywwyyyy......
        .....ywwyyyy......
        .....ywwyyyy......
        ....yywyyyyyy.....
        ...yyyyyyyyyyy....
        ...BBBBBBBBBBB....
        .......yy.........
        """)
    else:
        # Broken ridgelines with sunlit left facets and stepped scree.
        mountain = kind == "mountain"
        peaks = (((52, 6, 50), (24, 49, 22), (86, 41, 24)),
                 ((71, 8, 37), (36, 24, 34), (62, 60, 28)),
                 ((38, 14, 35), (78, 30, 31), (51, 51, 24)))
        for cx, top, width in peaks[variant]:
            bottom = 98 if mountain else 26
            if not mountain:
                cx, top, width = cx*3//10+1, top//5+4, max(4, width*3//10)
            for y in range(top, bottom+1):
                dy = y-top
                span = 1 + width*dy//(bottom-top)
                if not mountain:
                    span = min(width, width//3 + dy)
                ridge = cx + (dy//5 % 3 - 1) * span//5
                for x in range(cx-span, cx+span+1):
                    lift = max(0, abs(x-cx)*3//width - max(0, dy-6)//6)
                    c = ("S" if x < ridge else "h")
                    if x < ridge - span//2:
                        c = "s"
                    if x > ridge + span//2 or y > bottom-3:
                        c = "i"
                    if (dy + x//3) % 13 < 2 and x < ridge:
                        c = "h"
                    if mountain and dy < 17 + x//4 % 3 * 4:
                        c = "H" if x < ridge else "s"
                    p.fill(c, x, y-lift)


def sources():
    entries = []
    for kind, (w, h) in SIZES.items():
        for variant, name in enumerate(VARIANTS[kind]):
            p = Canvas(w, h)
            draw(p, kind, variant)
            p.outline()
            for light, palette in zip(("day", "night"), PALETTES):
                colors = dict(zip(INDEX, palette.split(), strict=True))
                entries.append(dict(id=f"grove.{kind}.{name}.{light}", requires=[], kind="sprite",
                                    size=[w,h], frames=[dict(rect=[0,0,w,h], pivot=[w//2,h], ms=1)],
                                    source=list(p.layers(colors))))
    return dict(version=1, pack="grove", revision=1, assets=entries,
                provenance=dict(origin="project-original", creator="Codex for Project Crystal",
                                rights="original static scenery", inventory="docs/knowledge/forest.md#sources"))


def blocks(site, kind, cell, protected_width):
    """Conservative screen rectangles at the approved 45°/40° orthographic view."""
    dx, dz = site[0]-cell[0], site[1]-cell[1]
    if dx+dz < 0:
        return False
    right = (dx-dz)*32/sqrt(2)
    down = (dx+dz)*32*sin(radians(40))/sqrt(2)
    if kind == "mountain":
        down -= 16*cos(radians(40))  # Bound the highest cliff socket.
    width, height = SIZES[kind]
    # Allow two source pixels for rounding and closely spaced outlines.
    return abs(right) < (width+protected_width)/2+2 and down-height < 2


def place(seed, sites, route, target):
    """Only select variants on authored solid sockets. Never change a map cell."""
    protected = [(target, SIZES["bell"][0])] + [(cell, 32) for cell in route]
    result = []
    for requested, cells in sites.items():
        for x, z in cells:
            # Keep every solid socket visible, substituting low foliage if necessary.
            choices = ("tree", "bush") if requested == "tree" else (requested,)
            for kind in choices:
                if not any(blocks((x, z), kind, cell, width) for cell, width in protected):
                    break
            else:
                raise ValueError(f"unsafe {requested} socket at {(x, z)}")
            # Coordinate-local entropy leaves adjacent choices independent.
            tag = f"grove/1/{seed}/{kind}/{x}/{z}".encode("ascii")
            choice = int.from_bytes(sha256(tag).digest()[:4], "big")
            variants = VARIANTS[kind]
            result.append(dict(x=x, z=z, key=f"grove.{kind}.{variants[choice % len(variants)]}"))
    return sorted(result, key=lambda item: (item["x"]+item["z"], item["x"]))
