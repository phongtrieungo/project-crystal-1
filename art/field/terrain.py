"""CH01-04 · paint the outdoor field grids with the A03 ground motifs.

A tile depends only on its own cell and eight neighbors. Grass overgrows the edge of a
path and a bank overhangs water, always inside the receiving cell. No cell changes kind.
"""
from hashlib import sha256
from math import sin, tau

from art.terrain.ground import PALETTE, SIZE, surface

PAD = 12  # Cells of noninteractive scenery beyond each edge of the map.
OUTDOOR = {"ford": "p", "wood": "e", "road": "e"}  # Path material per map.
AROUND = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
RAMP = {m: [bytes.fromhex(c) for c in PALETTE[m][0].split()] for m in PALETTE}
DUSK = (0.60, 0.62, 0.86)


def token(grid, x, y):
    """Repeat the border outward so the view never ends at the last solid row."""
    cx, cy = min(max(x, 0), len(grid[0])-1), min(max(y, 0), len(grid)-1)
    mark = grid[cy][cx]
    return "." if mark == "D" and (cx, cy) != (x, y) else mark


def material(grid, x, y, path):
    mark = token(grid, x, y)
    if mark in "~=":
        return "w"
    if mark in ".D!":
        return path
    if mark in "LCMS":
        near = [token(grid, x+dx, y+dy) for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0))]
        return "w" if "=" in near else path if "." in near else "g"
    return "g"


def gap(dx, dy, x, y):
    """Pixels from an interior point to the neighboring cell in that direction."""
    u = x+1 if dx < 0 else SIZE-x if dx else 0
    v = y+1 if dy < 0 else SIZE-y if dy else 0
    return (u*u + v*v) ** 0.5


def paint(near, variant):
    """RGBA. Alpha 0 is land. Other codes follow the A03-S03 water masks."""
    own = near[4]
    over = [o for o, m in zip(AROUND, near) if m != own and (own == "w" or m == "g") and own != "g"]
    pixels = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            d = min((gap(*o, x, y) for o in over), default=99)
            t = (x+y) / SIZE * tau
            edge = 5 + 1.6*sin(t) + 1.1*sin(3*t)
            tone, alpha = surface(own, x, y), 0
            m = own
            if own == "w":
                alpha = 192
                if d < edge - 2:
                    m, tone, alpha = "s", 0 if d < 2 else 1, 0
                elif d < edge:
                    m, tone, alpha = "w", 3, 128
                elif d < edge + 6:
                    tone = 2
            elif d < edge - 1:
                m, tone = "g", surface("g", x, y)
            elif d < edge:
                m, tone = "g", 0
            elif d < edge + 1.5:
                tone = 0
            if own == "g" and variant and 4 < x < 27 and 4 < y < 27:
                # Sparse clumps and wildflowers stay clear of the shared border.
                u, v = (x + variant*7) % 13, (y + variant*5) % 11
                if v in (3, 4, 5) and u in (3, 5, 7) and (x//13 + y//11 + variant) % 3 == 0:
                    tone = 3 if v == 3 else 0
                    if v == 3 and variant == 3:
                        m, tone = "s", 3
            pixels += RAMP[m][tone] + bytes([alpha])
    return bytes(pixels)


def dim(tile):
    """The water shader is unlit, so its dusk color is baked. Land takes scene light."""
    out = bytearray(tile)
    for i in range(0, len(out), 4):
        if out[i+3]:
            out[i:i+3] = bytes(int(c*k) for c, k in zip(out[i:i+3], DUSK))
    return bytes(out)


def compose(maps):
    """Unique tiles, then one padded row-major index grid per outdoor map."""
    tiles, index, layout = [], {}, {}
    for key, path in OUTDOOR.items():
        grid = maps[key]["grid"]
        rows = []
        for y in range(-PAD, len(grid)+PAD):
            row = []
            for x in range(-PAD, len(grid[0])+PAD):
                near = tuple(material(grid, x+dx, y+dy, path) for dx, dy in AROUND)
                pick = sha256(f"field/1/{key}/{x}/{y}".encode()).digest()[0] % 8
                variant = pick if near[4] == "g" and pick < 4 else 0
                if (near, variant) not in index:
                    index[near, variant] = len(tiles)
                    tiles.append(paint(near, variant))
                row.append(index[near, variant])
            rows.append(row)
        layout[key] = rows
    return tiles, layout
