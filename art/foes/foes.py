"""A06-S01 opponents for the first fights. Original still designs with size tiers and anchors.

Coordinates are source pixels: x runs right, y runs up from the ground line. Foes face right,
toward the party. A hovering foe keeps its pivot on the ground below it.
"""
from math import cos, pi, sin

from art.roles.heroes import INK, Study

# Frame side in source pixels per size tier. Every pivot is the bottom center.
TIERS = {"small": 48, "medium": 64, "large": 128}
PAD = 64
# shadow, middle, light
HIDE = ("2a2148", "4d3b74", "8268a4")
BELLY = ("8a6f86", "cdb3a4", "f2e2c4")
STRAW = ("8c6430", "d6a94c", "f7dd8c")
CATTAIL = ("43202a", "7c3b2c", "b9683c")
BLADE = ("4d6b3a", "93a94c", "d6d67c")
MOTH = ("9a6440", "e3bd74", "fbedb8")
MOTHDARK = ("5c3440", "9c5a48", "cf8a58")
SILT = ("2e3a5c", "55688e", "8fa6bd")
SILTDARK = ("222548", "3a4470", "566596")
FUR = ("7f7590", "bdb2c0", "f0e8e4")
BRONZE = ("4a2a35", "8c5636", "d39a4e")
BRASS = ("7a4631", "c98a3f", "f8d67c")
PATINA = ("1f5a5c", "3f9488", "8fd0ae")
IRON = ("2a2744", "4b4c70", "7f88a6")
HOLLOW = ("14122c", "1d1a3c", "28305a")
WATER = ("1c6f8c", "42b8c4", "b8f4ea")
SHARD = ("e08a3a", "ffd766", "fffbe0")
CORAL = ("a5304a", "f0586a", "ffb49c")


class Still:
    """Study shades mirrored poses. A foe only needs its left-lit side."""
    view, near_right, phase, step, bob, twist, sway, blink = "side", False, None, 0, 0, 0, 0, False


def curve(points, steps=5):
    """Closed Catmull-Rom outline through the points."""
    out, n = [], len(points)
    for i in range(n):
        a, b, c, d = (points[(i+j-1) % n] for j in range(4))
        for s in range(steps):
            t = s/steps
            out.append(tuple(0.5*(2*q + (r-p)*t + (2*p-5*q+4*r-w)*t*t + (3*q-p-3*r+w)*t**3)
                             for p, q, r, w in zip(a, b, c, d)))
    return out


class Beast(Study):
    """Draws on a canvas wider than its frame, so a part that leaves the frame is caught, not clipped."""
    def __init__(self, side, k=1):
        self.side, self.zoom = side, k
        self.w = self.h = side + 2*PAD
        super().__init__(Still())

    def at(self, x, y):
        return x*self.zoom + PAD, PAD + self.side-1 - y*self.zoom

    def framed(self, name):
        rows = self.finish().rows
        inside = range(PAD, PAD+self.side)
        if any(c != "." for y, row in enumerate(rows) for x, c in enumerate(row) if x not in inside or y not in inside):
            raise ValueError(f"{name} is cropped by its {self.side} pixel frame")
        return [row[PAD:-PAD] for row in rows[PAD:-PAD]]

    def blob(self, points, ramp, **how):
        self.part(curve(points), ramp, **how)

    def strand(self, points, wide, narrow, ramp, **how):
        """Tapered ribbon along a path."""
        left, right, n = [], [], len(points)
        for i, (x, y) in enumerate(points):
            (a, b), (c, d) = points[max(0, i-1)], points[min(n-1, i+1)]
            size = max(1e-6, ((c-a)**2 + (d-b)**2)**0.5)
            r = (wide + (narrow-wide)*i/(n-1))/2
            left.append((x-(d-b)/size*r, y+(c-a)/size*r))
            right.append((x+(d-b)/size*r, y-(c-a)/size*r))
        self.part(left + right[::-1], ramp, **how)

    def ellipse(self, x, y, rx, ry, ramp, **how):
        self.part([(x+rx*cos(i*pi/10), y+ry*sin(i*pi/10)) for i in range(20)], ramp, **how)

    def px(self, color, x, y, width=1, height=1):
        """Pixels by their lower left corner."""
        k = self.zoom
        width, height = max(1, round(width*k)), max(1, round(height*k))
        self.dot(color, round(x*k)+PAD, PAD + self.side-1 - round(y*k) - (height-1), width, height)


def cattail(p, x, y, tx, ty):
    p.strand([(x, y), ((x+tx)/2-1, (y+ty)/2), (tx, ty)], 2.2, 1.6, BLADE, seam=False)
    dx, dy = tx-x, ty-y
    n = (dx*dx + dy*dy)**0.5
    ux, uy = dx/n, dy/n
    p.limb((tx-ux*9, ty-uy*9), (tx-ux, ty-uy), 5, 4.6, CATTAIL)
    p.strand([(tx-ux, ty-uy), (tx+ux*3, ty+uy*3)], 1.4, 1, STRAW, seam=False)


def reed_prowler(p):
    """A crouched marsh hunter. Its mane is a stand of cattails until it moves."""
    far = (HIDE[0], HIDE[0], HIDE[1])
    p.strand([(15, 20), (7, 19), (5, 12), (6, 6), (11, 5)], 8, 3, HIDE)
    p.strand([(20, 17), (24, 9), (21, 2)], 8, 5, far)
    p.part([(18, 0), (28, 0), (27, 4), (19, 4)], far)
    p.strand([(39, 18), (46, 10), (45, 2)], 7, 5, far)
    p.part([(42, 0), (53, 0), (50, 4), (43, 4)], far)
    for x, y, tx, ty in ((14, 26, 2, 41), (25, 28, 19, 54), (37, 27, 37, 50)):
        p.strand([(x, y), ((x+tx)/2-2, (y+ty)/2), (tx, ty)], 5, 1, BLADE)
    cattail(p, 17, 26, 8, 50)
    cattail(p, 33, 28, 31, 58)
    p.blob([(8, 20), (12, 29), (22, 30), (34, 27), (45, 27), (48, 19), (41, 12), (28, 12), (14, 11)], HIDE, light=0.35, dark=0.8)
    p.blob([(20, 13), (31, 16), (43, 16), (45, 12), (34, 9), (23, 9)], BELLY, seam=False)
    for x, y, tx, ty in ((12, 25, 4, 33), (21, 28, 14, 40), (30, 28, 27, 43), (38, 27, 42, 40)):
        p.strand([(x, y-3), ((x+tx)/2-1, (y+ty)/2), (tx, ty)], 8, 1, STRAW)
    cattail(p, 25, 26, 20, 57)
    # Haunch and planted legs in front.
    p.blob([(7, 21), (12, 27), (21, 23), (21, 13), (13, 9), (6, 12)], HIDE)
    p.strand([(12, 13), (7, 8), (11, 2)], 8, 5, HIDE)
    p.part([(8, 0), (21, 0), (19, 4), (9, 4)], HIDE)
    p.strand([(37, 19), (34, 10), (35, 2)], 9, 6, HIDE)
    p.part([(32, 0), (45, 0), (42, 4), (32, 4)], HIDE)
    for x in (17, 20, 41, 44):
        p.px(BELLY[2], x, 1, 2)
    # A long flat pike snout, open, with the eye set high.
    p.blob([(40, 17), (49, 13), (61, 12), (60, 9), (49, 8), (40, 11)], BELLY)
    p.part([(46, 18), (60, 17), (60, 12), (47, 13)], CORAL, seam=False)
    p.blob([(35, 22), (38, 30), (46, 32), (51, 26), (57, 22), (61, 21), (60, 17), (50, 17), (39, 15)], HIDE, light=0.4, dark=0.88)
    p.strand([(47, 21), (55, 19), (60, 18)], 2.4, 1.6, (HIDE[1], HIDE[2], HIDE[2]), seam=False)
    for x in (49, 52, 55, 58):
        p.px("fff6e6", x, 15, 1, 2)
    for x in (51, 54, 57, 60):
        p.px("fff6e6", x, 12, 1, 2)
    p.px(INK, 42, 23, 6, 5)
    p.px(STRAW[2], 43, 24, 4, 3)
    p.px(CORAL[0], 45, 24, 1, 3)
    p.strand([(40, 30), (46, 30), (50, 26)], 3.4, 2, HIDE)
    p.px(INK, 59, 20)
    p.strand([(39, 28), (34, 34), (29, 35)], 7, 1.5, STRAW)


def feeler(p, points, ramp, down=False):
    """Comb antenna."""
    p.strand(points, 2, 1.4, ramp, seam=False)
    for (x, y), (tx, ty) in zip(points, points[1:]):
        for t in (0.35, 0.85):
            p.px(ramp[1], round(x+(tx-x)*t), round(y+(ty-y)*t) + (-3 if down else 1), 1, 3)


def reed_moth(p):
    """Tall sail wings that taper into reed blades. It rides above the grass."""
    dull = (MOTHDARK[0], MOTHDARK[0], MOTHDARK[1])
    p.blob([(33, 36), (34, 50), (41, 60), (48, 58), (48, 48), (42, 38)], dull)
    for x, y, mx, my in ((3, 13, 16, 24), (11, 8, 21, 21), (20, 7, 26, 20)):
        p.strand([(31, 37), (mx, my), (x, y)], 11, 1.4, STRAW)
        p.strand([(30, 34), (mx, my), (x+2, y+3)], 2, 1, MOTHDARK, seam=False)
    # Forewing with a hooked tip, a dark margin and one eye spot.
    p.blob([(35, 35), (33, 50), (26, 60), (12, 61), (3, 59), (5, 53), (3, 45), (10, 39), (21, 33)], MOTHDARK, light=0.2, dark=0.8)
    p.blob([(34, 36), (31, 49), (24, 57), (13, 60), (8, 57), (9, 51), (8, 46), (14, 41), (23, 35)], MOTH, light=0.4, dark=0.84, seam=False)
    for x, y in ((12, 57), (12, 48), (17, 42)):
        p.strand([(33, 38), ((33+x)/2, (38+y)/2+1), (x, y)], 1.6, 1, (MOTH[0],)*3, seam=False)
    p.disc(20, 51, 5.4, MOTHDARK, seam=False)
    p.disc(20, 51, 3.2, STRAW, seam=False)
    p.px(INK, 19, 50, 2, 2)
    # Furred body, curled under.
    p.blob([(29, 32), (27, 23), (31, 15), (37, 14), (38, 22), (39, 31)], MOTH, light=0.3, dark=0.7)
    for y in (27, 23, 19):
        p.px(MOTHDARK[1], 29, y, 9, 2)
    for x, y in ((38, 27), (42, 28)):
        p.strand([(x, y), (x+5, y-5), (x+3, y-10)], 2.6, 1.4, MOTHDARK)
    p.blob([(27, 34), (30, 42), (39, 43), (45, 37), (41, 30), (32, 28)], FUR)
    p.blob([(41, 32), (40, 40), (46, 43), (51, 39), (50, 32), (46, 30)], MOTH, light=0.36)
    p.px(INK, 45, 34, 5, 6)
    p.px(CORAL[1], 46, 35, 3, 4)
    p.px("fff6e6", 46, 38)
    feeler(p, [(47, 41), (52, 48), (59, 50)], MOTHDARK)
    feeler(p, [(49, 39), (56, 41), (61, 38)], MOTHDARK)


def silt_moth(p):
    """A low, heavy cloak of river mud. It droops where the reed moth stands tall."""
    p.blob([(43, 36), (52, 45), (61, 46), (60, 36), (59, 22), (53, 14), (49, 20), (43, 25)], SILTDARK)
    p.blob([(38, 37), (27, 47), (14, 50), (3, 46), (4, 37), (6, 25), (10, 13), (16, 19), (22, 11), (28, 19), (35, 24)], SILT, light=0.3, dark=0.78)
    p.blob([(35, 36), (25, 43), (14, 46), (5, 45), (7, 38), (19, 38), (30, 32)], SILTDARK, seam=False)
    for x, y in ((11, 20), (22, 18)):
        p.strand([(34, 31), ((34+x)/2, (31+y)/2+1), (x, y)], 1.6, 1, (SILT[0],)*3, seam=False)
    p.ellipse(16, 32, 5.6, 4.6, FUR)
    p.ellipse(16, 32, 3, 2.6, HOLLOW, seam=False)
    p.ellipse(56, 33, 3, 4, FUR, seam=False)
    p.ellipse(56, 33, 1.6, 2.2, HOLLOW, seam=False)
    for x, y, n in ((7, 22, 7), (17, 18, 5), (56, 19, 6)):
        p.strand([(x, y+3), (x, y-n)], 3.6, 2, SILT)
    # A thick striped body under a heavy collar.
    p.blob([(32, 30), (34, 17), (40, 11), (46, 17), (47, 30)], SILT, light=0.36)
    for y in (25, 20, 15):
        p.px(FUR[1], 35, y, 10 if y > 15 else 8, 2)
    p.blob([(27, 34), (31, 43), (45, 43), (52, 35), (47, 28), (40, 25), (32, 28)], FUR, light=0.4)
    for x in (33, 39, 45):
        p.strand([(x, 32), (x+0.5, 26)], 4, 1, FUR)
    p.blob([(36, 39), (39, 46), (48, 46), (51, 39), (46, 33), (40, 33)], SILTDARK, light=0.4)
    p.part([(39, 42), (44, 39), (44, 36), (40, 37)], WATER, seam=False)
    p.part([(50, 42), (46, 39), (46, 36), (49, 37)], WATER, seam=False)
    p.px(INK, 42, 37, 2, 2)
    p.px(INK, 46, 37, 2, 2)
    feeler(p, [(41, 45), (36, 51), (29, 53)], SILTDARK)
    feeler(p, [(47, 45), (51, 52), (57, 54)], SILTDARK)


# Seven steps across a turned bronze surface, lit from the left.
TURNED = ("8c5636", "d39a4e", "f3cf7c", "d39a4e", "a86a3c", "7c4532", "57303a")
RAISED = ("b57838", "f8d67c", "fff0b4", "f8d67c", "d79a47", "a2633a", "713f38")


def bell(p, cx, profile, bands, sag):
    """A turned shell. profile lists height and half width. bands and the lip curve toward the viewer."""
    low, high = profile[0][0], profile[-1][0]
    for row in range(int(low-sag), int(high)+1):
        for x in range(1, p.side-1):
            for (y0, a), (y1, b) in zip(profile, profile[1:]):
                half = a + (b-a)*(min(max(row, low), high)-y0)/(y1-y0)
                if y0 <= max(row, low) <= y1:
                    break
            t = (x+0.5-cx)/half
            if abs(t) >= 1:
                continue
            level = row + sag*(1-t*t)**0.5
            if level < low:
                continue
            tone = min(6, int((t+1)*3.5))
            ramp = RAISED if any(m <= level < n for m, n in bands) else TURNED
            edge = any(m-1 <= level < m for m, n in bands)
            p.px("4a2a35" if edge else ramp[tone], x, row)


def resonant_warden(p):
    """A flooded bronze bell that stands. The lens pieces glow through its broken side."""
    dull = (BRONZE[0], BRONZE[0], BRONZE[1])
    dim = (IRON[0], IRON[0], IRON[1])
    # Legs under the lip, then the far arm.
    for x, ramp, trim in ((72, dim, dull), (40, IRON, BRONZE)):
        p.part([(x, 26), (x+17, 26), (x+17, 8), (x, 8)], ramp)
        p.part([(x-3, 9), (x+20, 9), (x+24, 0), (x-4, 0)], trim)
    p.strand([(88, 90), (108, 84), (117, 64), (114, 44)], 13, 11, dim)
    p.blob([(103, 46), (109, 54), (121, 53), (126, 43), (123, 30), (113, 25), (104, 32)], dull)
    for y in (33, 38, 43):
        p.strand([(112, y+1), (124, y)], 2.4, 2.4, dim)
    # Yoke and crown loop.
    p.ellipse(64, 117, 10, 9, BRASS)
    p.ellipse(64, 117, 4.6, 4.4, HOLLOW)
    p.part([(47, 113), (81, 113), (84, 104), (44, 104)], IRON)
    for x in (51, 75):
        p.disc(x, 108, 2.6, BRASS)
    bell(p, 64, ((25, 48), (30, 46), (38, 39), (50, 34), (66, 31.5), (84, 30), (94, 27), (101, 21), (106, 13)),
         ((25, 31), (42, 46), (88, 92)), 7)
    # Face: a slit under a heavy brow, set in the shoulder of the bell.
    p.part([(48, 89), (88, 88), (88, 78), (68, 74), (48, 79)], HOLLOW)
    p.strand([(44, 92), (68, 88), (93, 91)], 6, 6, BRASS)
    for x in (58, 77):
        p.px(WATER[1], x, 79, 6, 5)
        p.px(WATER[2], x+1, 80, 4, 3)
        p.px("fffbe6", x+2, 81, 2, 1)
    # Broken side: dark hollow, a waterline and the fused pieces.
    p.part([(56, 69), (66, 65), (74, 70), (88, 62), (84, 52), (92, 41), (81, 36), (73, 24), (64, 33), (53, 36), (58, 48), (49, 57)], HOLLOW)
    p.part([(56, 46), (86, 48), (91, 41), (81, 37), (73, 26), (64, 34), (54, 37)], WATER, seam=False)
    p.part([(56, 47), (87, 49), (87, 47), (56, 45)], (WATER[2],)*3, seam=False)
    p.part([(70, 67), (78, 55), (73, 40), (65, 47), (63, 58)], SHARD)
    p.part([(82, 60), (85, 52), (80, 45), (77, 54)], SHARD)
    p.part([(59, 60), (62, 51), (57, 45), (55, 53)], SHARD)
    p.px("ffffff", 69, 58, 1, 5)
    # Plates bent outward at the break, and hairline cracks.
    for plate in ([(56, 69), (49, 57), (42, 62), (47, 72)], [(88, 62), (84, 52), (94, 50), (95, 61)], [(53, 36), (64, 33), (60, 25), (48, 28)]):
        p.part(plate, BRASS)
    for line in ([(66, 65), (64, 71), (67, 75)], [(49, 57), (42, 53), (40, 47)], [(92, 41), (97, 37), (98, 32)]):
        p.strand(line, 1.6, 1, (BRONZE[0],)*3, seam=False)
    # Corrosion runs down from the bands.
    for x, y, n in ((37, 80, 13), (41, 79, 7), (90, 78, 6), (93, 79, 12), (52, 104, 8), (76, 104, 6),
                    (30, 38, 7), (34, 37, 11), (47, 35, 6), (97, 37, 9), (56, 21, 4), (101, 22, 4)):
        p.strand([(x, y), (x, y-n*0.6), (x, y-n)], 4.4, 1.6, PATINA, seam=False)
    # Near arm: riveted shoulder, iron forearm and the clapper it swings.
    p.strand([(35, 87), (17, 82), (9, 65), (14, 49)], 14, 12, IRON)
    p.blob([(22, 85), (27, 97), (39, 98), (45, 88), (39, 78), (27, 77)], BRASS)
    p.disc(34, 88, 2.4, IRON)
    p.part([(2, 66), (17, 69), (19, 61), (3, 58)], BRASS)
    p.blob([(6, 46), (9, 54), (20, 55), (25, 46), (21, 38), (10, 38)], BRONZE)
    p.strand([(16, 41), (17, 30)], 6, 6, IRON)
    p.blob([(6, 21), (11, 31), (24, 31), (29, 21), (26, 8), (18, 3), (9, 8)], IRON, light=0.3)
    p.part([(5, 21), (30, 21), (29, 15), (6, 15)], BRASS)
    # River weed on the lip and water running from the break.
    for x, y, n in ((36, 23, 12), (62, 18, 9), (95, 23, 13)):
        p.strand([(x, y+3), (x-2, y-n*0.5), (x+1, y-n)], 4, 1.4, PATINA)
    for x, y, n in ((73, 27, 17), (81, 37, 9)):
        p.strand([(x, y+2), (x, y-n)], 3, 2, WATER, seam=False)


# target is the name the core or map uses. mark is the icon anchor from the ground pivot and
# ring is the ground marker width, both in source pixels.
FOES = {
    "reed-prowler": dict(target="reed_prowler", family="reed", tier="medium", stance="grounded",
                         mark=(2, 65), ring=52, draw=reed_prowler),
    "reed-moth": dict(target="reed_moth", family="moth", tier="small", stance="hovering",
                      mark=(-2, 51), ring=30, zoom=0.75, draw=reed_moth),
    "silt-moth": dict(target="silt_moth", family="moth", tier="small", stance="hovering",
                      mark=(7, 47), ring=30, zoom=0.75, draw=silt_moth),
    "resonant-warden": dict(target="resonant_warden", family="bell", tier="large", stance="grounded",
                            mark=(0, 130), ring=92, draw=resonant_warden),
}
CLEARANCE = 5  # A hovering foe keeps at least this much air above its shadow.


def draw(name, side=None):
    beast = Beast(side or TIERS[FOES[name]["tier"]], FOES[name].get("zoom", 1))
    FOES[name]["draw"](beast)
    return beast.framed(name)


def icon():
    """24×24 target arrow. The notched shape reads without its color."""
    rows = [["."]*24 for _ in range(24)]
    for y in range(2, 22):
        half = 4 if y < 10 else 10-(y-10)*10/12
        for x in range(24):
            if abs(x-11.5) < half and not (y < 5 and abs(x-11.5) < 5-y):
                rows[y][x] = "fff9c8" if x-11.5 < -half*0.2 else "ffb747"
    for y, x in [(y, x) for y in range(24) for x in range(24) if rows[y][x] == "."]:
        if any(0 <= y+j < 24 and 0 <= x+i < 24 and rows[y+j][x+i] not in (".", INK) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            rows[y][x] = INK
    return rows


def runs(rows):
    out = []
    for y, line in enumerate(rows):
        x = 0
        while x < len(line):
            end = x
            while end < len(line) and line[end] == line[x]:
                end += 1
            if line[x] != ".":
                out.append([x, y, end-x, 1, line[x] + "ff"])
            x = end
    return out


def sources():
    pictures = [(f"foe.{name}", draw(name)) for name in FOES] + [("mark.target", icon())]
    assets = [dict(id=key, kind="sprite", requires=[], size=[len(rows)]*2, source=runs(rows),
                   frames=[dict(rect=[0, 0, len(rows), len(rows)], pivot=[len(rows)//2, len(rows)], ms=1000)])
              for key, rows in pictures]
    return dict(version=1, pack="foes", revision=1, assets=assets,
                provenance=dict(origin="project-original", creator="Claude for Project Crystal",
                                rights="original opponent designs", inventory="docs/knowledge/foe-designs.md#sources"))
