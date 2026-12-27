"""A02-S04 stage 1 · front studies of the four heroes in three directions.

Each hero has separate proportions, stance and clothes. Shapes use a body space where the
sole is 0 and the crown is 100, so one design can be compared at more than one frame size.
"""
from art.roles.roster import Grid

INK = "211d38"
# frame, crown height in pixels, head scale, width scale, flourish scale
STYLES = {
    "grounded": (32, 48, 43, 1.12, 1.00, 0.95),
    "storybook": (40, 60, 56, 1.00, 1.00, 1.00),
    "bold": (40, 60, 50, 1.40, 1.14, 1.22),
}
# shadow, middle, light
SKIN = {"ira": ("9c4b38", "cf7d4c", "eda66c"), "neri": ("d9855f", "f7bd8c", "ffdcae"),
        "toma": ("6e3a34", "9d5b42", "c07d54"), "vale": ("c98a78", "f0bd9b", "ffe0c0")}
RED = ("7c2338", "c23a40", "f0694c")
NAVY = ("1f2a4d", "2f4675", "4a6b9c")
KNIT = ("a88b78", "e0c9a2", "fff1d2")
BOOT = ("3a2436", "643a3a", "90553f")
GOLD = ("a8602f", "f0a63c", "ffe08a")
STEEL = ("4d5c80", "8fa9bd", "dcecee")
PLUM = ("4a2452", "7d3a74", "b35e92")
COPPER = ("8f3427", "d9632c", "ffa347")
GREEN = ("1b4a42", "2f7d55", "79b356")
OLIVE = ("3f4032", "66694a", "929464")
WOOD = ("5a3030", "95573a", "cf8a4f")
UMBER = ("33222f", "55333a", "7c4c40")
TEAL = ("173f5e", "23768a", "55b9b0")
SILVER = ("77659c", "bda6cf", "f3e4f2")
INDIGO = ("292450", "443d7c", "6d64a8")


class Study(Grid):
    def __init__(self, style, size=1.0, lean=0.0):
        self.w, self.h, crown, self.head, self.wide, self.flair = STYLES[style]
        self.k = crown * size / 100
        self.style, self.lean = style, lean
        self.rows = [["."] * self.w for _ in range(self.h)]

    def at(self, u, v):
        """Body space to pixels. Lean shifts the upper body over planted feet."""
        shift = self.lean * max(0, v-10) / 90
        return self.w/2 + (u*self.wide + shift)*self.k, self.h-1 - v*self.k

    def dot(self, c, x, y, width=1, height=1):
        for j in range(int(y), int(y)+height):
            for i in range(int(x), int(x)+width):
                if 1 <= i < self.w-1 and 1 <= j < self.h-1:
                    self.rows[j][i] = c

    def raw(self, points, ramp, light=0.27, dark=0.66, seam=True):
        """Fill a polygon with a left-lit ramp. A seam separates it from what lies behind."""
        mask = set()
        for y in range(1, self.h-1):
            hits = []
            for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
                if (y0 <= y+0.5) != (y1 <= y+0.5):
                    hits.append(x0 + (y+0.5-y0)*(x1-x0)/(y1-y0))
            hits.sort()
            for a, b in zip(hits[::2], hits[1::2]):
                row = [x for x in range(1, self.w-1) if a <= x+0.5 < b]
                mask.update((x, y) for x in row)
                for n, x in enumerate(row):
                    t = (n+0.5)/len(row)
                    self.rows[y][x] = ramp[2 if t < light else 0 if t > dark else 1]
        if seam:
            edge = "".join(f"{int(int(ramp[0][i:i+2], 16)*0.62):02x}" for i in (0, 2, 4))
            for x, y in mask:
                for i, j in ((x-1, y), (x+1, y), (x, y+1)):
                    if (i, j) not in mask and 0 < i < self.w-1 and 0 < j < self.h-1 and self.rows[j][i] != ".":
                        self.rows[j][i] = edge
        return mask

    def part(self, points, ramp, **how):
        return self.raw([self.at(*p) for p in points], ramp, **how)

    def limb(self, a, b, wide, narrow, ramp, **how):
        (x0, y0), (x1, y1) = a, b
        n = ((x1-x0)**2 + (y1-y0)**2) ** 0.5
        i, j = (y1-y0)/n/2, -(x1-x0)/n/2
        return self.part([(x0-i*wide, y0-j*wide), (x0+i*wide, y0+j*wide),
                          (x1+i*narrow, y1+j*narrow), (x1-i*narrow, y1-j*narrow)], ramp, **how)

    def skull(self, u, chin):
        """Return head-space mapping. (0,0) is the chin, (±10, 21) spans the head."""
        cx, cy = self.at(u, chin)
        s = self.k * self.head
        return lambda a, b: (cx + a*s, cy - b*s)

    def face(self, to, skin, eye="2a2140", brow=None, look=-1, smile=False):
        self.raw([to(*p) for p in ((-8, 17), (8, 17), (8.6, 8), (5, 1), (-4, 0), (-8.6, 7))], skin, light=0.35, dark=0.8)
        big = self.k*self.head > 0.52
        cx, y = to(0, 9.4)
        gap = 3 if big else 2
        for side in (-1, 1):
            x = round(cx + side*gap + look*0.6 - 0.5)
            self.dot(eye, x, y, 1, 2)
            if self.style == "bold":
                self.dot("fff6e6", x+(1 if side < 0 else -1), y, 1, 1)
            if brow:
                self.dot(brow, x-(1 if side < 0 else 0), y-2, 2)
        if smile:
            self.dot(skin[0], round(cx+look*0.6-1), y+4, 2)

    def finish(self):
        body = [(x, y) for y, row in enumerate(self.rows) for x, c in enumerate(row) if c != "."]
        for x, y in body:
            for i, j in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if 0 <= i < self.w and 0 <= j < self.h-0 and self.rows[j][i] == ".":
                    self.rows[j][i] = INK
        return self


def boots(p, feet, ramp, top=24, cuff=None, wide=9):
    for u, toe in feet:
        p.part([(u-wide/2, top), (u+wide/2, top), (u+wide/2, 0), (u-wide/2+toe, 0), (u-wide/2+toe, 5), (u-wide/2, 8)], ramp)
        if cuff:
            p.part([(u-wide/2-1.5, top+3), (u+wide/2+1.5, top+3), (u+wide/2+1.5, top-2), (u-wide/2-1.5, top-2)], cuff)


def ira(style):
    """Ferry hand. Planted, square and wide. Oilskin, mooring rope and a hatch for a shield."""
    p = Study(style, 0.95)
    f = p.flair
    # Oilskin skirt behind braced legs.
    p.part([(-15, 56), (15, 56), (22*f, 20), (11, 17), (0, 26), (-11, 17), (-22*f, 20)], (RED[0], RED[0], RED[1]))
    for side in (-1, 1):
        p.limb((side*7, 50), (side*11, 20), 12, 10, NAVY)
    boots(p, ((-11, -4), (12, 1)), BOOT, 19, KNIT, 10)
    # Knit jersey under an open sleeveless coat.
    p.part([(-13, 77), (13, 77), (12, 48), (-12, 48)], KNIT)
    p.part([(-18, 78), (-7, 79), (-9, 60), (-10, 36), (-19*f, 32), (-15, 56)], RED)
    p.part([(18, 78), (7, 79), (8, 60), (10, 36), (19*f, 32), (15, 56)], RED, light=0.1, dark=0.45)
    p.part([(-13, 51), (13, 51), (13, 46), (-13, 46)], BOOT)
    # Rolled sleeves and heavy forearms.
    p.limb((18, 75), (23, 57), 11, 10, KNIT)
    p.limb((23, 58), (21, 43), 8, 7, SKIN["ira"])
    p.limb((-18, 75), (-23, 58), 11, 10, KNIT)
    p.limb((-9, 78), (13, 52), 6, 6, GOLD)
    p.limb((-5, 78), (15, 56), 2, 2, (GOLD[0],)*3, seam=False)
    # Painted ferry hatch on the near arm.
    r = 14*f
    disc = [(-21+r*c, 47+r*s) for c, s in ((1, .4), (.4, 1), (-.4, 1), (-1, .4), (-1, -.4), (-.4, -1), (.4, -1), (1, -.4))]
    p.part(disc, STEEL)
    p.part([(-21+(a+21)*0.74, 47+(b-47)*0.74) for a, b in disc], WOOD)
    p.part([(-25, 48), (-17, 48), (-19, 42), (-23, 42)], KNIT, seam=False)
    p.part([(-22, 55), (-20, 55), (-20, 48), (-22, 48)], KNIT, seam=False)
    # Short boarding blade.
    p.limb((22, 44), (28, 18), 5, 3, STEEL)
    p.limb((17, 45), (27, 42), 4, 4, GOLD)
    to = p.skull(-1, 78)
    p.part([(-10, 82), (9, 82), (7, 73), (0, 69), (-8, 73)], RED)
    p.face(to, SKIN["ira"], brow="3a2230", smile=True)
    # Cropped, wind-pushed hair and a broad jaw shadow.
    hair = ("2c1c2e", "543038", "8a4c3e")
    p.raw([to(*q) for q in ((-9, 13), (-10, 19), (-5, 24), (3, 25), (10, 22), (9.5, 11), (7, 16), (2, 17), (-3, 15.5))], hair)
    p.raw([to(*q) for q in ((-9.6, 17.5), (9.6, 17.5), (9.6, 15), (-9.6, 15))], RED)
    p.raw([to(*q) for q in ((9, 17), (15*f, 14), (13*f, 11), (9, 14))], RED)
    return p.finish()


def neri(style):
    """Keeper's apprentice. Small, quick, in a coat made for someone else."""
    p = Study(style, 0.82, lean=-3)
    f = p.flair
    # Lamplighter pole, taller than its owner.
    p.limb((25, 2), (22, 112), 3.4, 3.4, WOOD)
    p.part([(22, 118), (31, 116), (32, 108), (28, 108), (27, 112), (22, 113)], GOLD)
    p.part([(25, 107), (34, 107), (36, 92), (23, 92)], ("d9762f", "ffd35c", "fff9c8"))
    p.part([(24, 109), (35, 109), (33, 106), (26, 106)], GOLD)
    p.part([(23, 93), (36, 93), (35, 90), (24, 90)], GOLD)
    for side in (-1, 1):
        p.limb((side*4, 40), (side*6, 10), 7, 6, UMBER)
    boots(p, ((-6, -3), (7, 1)), BOOT, 17, GOLD, 9)
    # Loose hair is the largest shape she has. It falls behind the coat.
    to = p.skull(-1, 77)
    g = f
    p.raw([to(*q) for q in ((-9, 20), (-16*g, 17), (-14*g, 10), (-19*g, 4), (-13*g, 1), (-16*g, -7), (-8, -9), (8, -9), (17*g, -6), (13*g, 1), (18*g, 5), (14*g, 10), (16*g, 17), (9, 22))], COPPER, light=0.2)
    # Hem at the shins, sleeves past the hands.
    p.part([(-12, 76), (12, 76), (17, 44), (22*f, 20), (13, 17), (4, 25), (-3, 19), (-13, 23), (-19*f, 18), (-16, 44)], PLUM)
    p.part([(-4, 76), (5, 76), (6, 48), (3, 28), (-2, 26), (-4, 48)], KNIT)
    p.part([(-5, 64), (6, 64), (6, 46), (-5, 46)], ("a4502c", "e58a38", "ffc661"))
    p.limb((-13, 74), (-21, 47), 10, 14*f, PLUM)
    p.part([(-28*f+2, 50), (-15, 46), (-16, 41), (-27*f+2, 44)], GOLD)
    p.limb((13, 74), (23, 54), 10, 13*f, PLUM)
    p.part([(18, 57), (29, 56), (29, 50), (18, 51)], GOLD)
    p.limb((20, 50), (26, 50), 5, 5, SKIN["neri"])
    # A cracked lens on a cord, kept in sight.
    p.part([(-3, 60), (3, 60), (4, 55), (0, 51), (-4, 55)], ("3b93a6", "7be0e0", "f2ffff"))
    p.part([(-7, 80), (7, 80), (9, 74), (0, 70), (-9, 74)], KNIT)
    p.face(to, SKIN["neri"], brow="8f3427", smile=True)
    p.raw([to(*q) for q in ((-10, 10), (-11, 19), (-5, 26), (4, 27), (11, 21), (10, 9), (7, 15), (3, 13), (-1, 16.5), (-5, 13), (-8, 15))], COPPER)
    p.raw([to(*q) for q in ((2, 25), (7, 33*g), (13*g, 32*g), (15*g, 26), (8, 22))], COPPER)
    for a in (-6, 2):
        p.raw([to(*q) for q in ((a-0.5, 22.5), (a+5.5, 22.5), (a+5.5, 17.5), (a-0.5, 17.5))], ("a8602f", "7be0e0", "ffe08a"), light=0.3, dark=0.72)
    return p.finish()


def toma(style):
    """Carpenter. Tall and narrow with a stoop, long legs and one very long scarf."""
    p = Study(style, 0.97 if style != "bold" else 1.0, lean=-4)
    f = p.flair
    # Bow slung behind, reaching past both shoulders.
    p.limb((-20, 93), (-25*f, 70), 3.2, 3.6, WOOD)
    p.limb((-25*f, 70), (-20, 44), 3.6, 3.2, WOOD)
    p.part([(9, 80), (17, 96), (22, 93), (14, 76)], UMBER)
    for a in (15, 19):
        p.limb((a, 94), (a+3, 102), 2.6, 4, KNIT)
    # Scarf tail lifts away from the body.
    p.part([(6, 80), (16, 74), (25*f, 62), (31*f, 44), (24*f, 47), (20, 58), (10, 68)], GREEN)
    p.limb((5, 54), (8, 22), 8.5, 7, OLIVE)
    p.limb((-4, 54), (-7, 22), 8.5, 7, OLIVE)
    boots(p, ((-8, -4), (9, 2)), UMBER, 18, None, 8)
    p.part([(-11, 78), (11, 78), (9, 50), (-9, 50)], ("6d5a5e", "b49a86", "e6d3b0"))
    # Work apron and a belt that sags on one hip.
    p.part([(-7, 70), (7, 70), (9, 48), (10, 32), (-9, 34), (-9, 48)], WOOD)
    p.part([(-11, 53), (11, 50), (11, 46), (-11, 49)], UMBER)
    p.part([(8, 48), (15, 48), (15, 36), (9, 36)], UMBER)
    p.limb((13, 51), (14, 30), 2.4, 2.4, KNIT)
    p.part([(9.5, 33), (18.5, 33), (18.5, 27.5), (9.5, 27.5)], STEEL)
    p.limb((11, 76), (17, 60), 7.5, 7, ("6d5a5e", "b49a86", "e6d3b0"))
    p.limb((17, 61), (13, 47), 5.5, 5, SKIN["toma"])
    p.limb((-11, 76), (-17, 59), 7.5, 7, ("6d5a5e", "b49a86", "e6d3b0"))
    p.limb((-17, 60), (-16, 42), 5.5, 5.5, SKIN["toma"])
    p.limb((-18, 50), (-14, 50), 4, 4, UMBER)
    to = p.skull(-3, 80)
    p.face(to, SKIN["toma"], brow="2f1b28")
    # Stubble, then short swept hair.
    p.raw([to(*q) for q in ((-6, 3.6), (6.4, 3.6), (4.6, 0), (-4, 0))], ("4a2a30", "6a3b38", "7d4a40"), seam=False)
    p.raw([to(*q) for q in ((-9, 12), (-11, 17), (-14*f, 20), (-8, 22), (-9, 25), (-2, 23.5), (4, 25), (9, 22), (10.5, 17), (9.5, 9), (7.5, 14), (1, 17), (-6, 15))], ("241828", "43283a", "6e4048"))
    p.part([(-14, 82), (9, 83), (13, 77), (8, 71), (-6, 69), (-15, 75)], GREEN)
    p.part([(-12, 78), (9, 79), (9, 77), (-12, 76)], (GREEN[0],)*3, seam=False)
    return p.finish()


def vale(style):
    """Traveling musician. Hip-shot and long-lined, with a one-shoulder cloak and a lute."""
    p = Study(style, 0.95, lean=3)
    f = p.flair
    # Lute carried high behind the far shoulder.
    p.limb((10, 66), (27, 104), 4, 3.4, UMBER)
    p.part([(24, 104), (31, 101), (34, 109), (27, 112)], WOOD)
    p.part([(8, 74), (20, 71), (25*f, 58), (21*f, 45), (11, 44), (6, 58)], WOOD)
    # Cloak train on one side only.
    p.part([(-8, 80), (-19, 74), (-23*f, 46), (-27*f, 10), (-17, 5), (-4, 12), (2, 40), (2, 78)], (TEAL[0], TEAL[0], TEAL[1]))
    p.limb((6, 50), (9, 18), 8, 6.5, INDIGO)
    p.limb((-2, 50), (0, 18), 8, 6.5, INDIGO)
    boots(p, ((0, -4), (10, 2)), UMBER, 23, SILVER, 7.5)
    p.part([(-9, 78), (11, 78), (8, 58), (13, 41), (9, 33), (-5, 33), (-9, 42), (-6, 58)], INDIGO)
    p.part([(-7, 60), (9, 58), (9, 54), (-7, 56)], ("8c2f4c", "d1495b", "ff8a70"))
    p.limb((7, 57), (13, 34), 4.5, 6, ("8c2f4c", "d1495b", "ff8a70"))
    # Bare hand on the hip side, healer's satchel below it.
    p.limb((11, 76), (19, 60), 7, 7, INDIGO)
    p.limb((19, 61), (12, 49), 6, 5, SKIN["vale"])
    p.part([(9, 45), (20, 45), (21, 32), (8, 32)], KNIT)
    p.part([(12, 41), (17, 41), (17, 36), (12, 36)], ("8c2f4c", "d1495b", "ff8a70"), seam=False)
    # Front fall of the cloak with a pale lining.
    p.part([(-13, 80), (6, 80), (2, 66), (-6, 40), (-10, 14), (-21*f, 12), (-22*f, 44), (-19, 72)], TEAL)
    p.part([(4, 79), (7, 79), (3, 64), (-4, 40), (-8, 14), (-11, 14), (-7, 40), (0, 64)], KNIT, seam=False)
    p.part([(3, 81), (9, 81), (9, 75), (3, 75)], GOLD)
    to = p.skull(0, 79)
    # Long hair gathered over one shoulder.
    p.raw([to(*q) for q in ((-8, 18), (-10, 9), (-8.5, 2), (8, 1), (11, 8), (10, 19))], (SILVER[0],)*2 + (SILVER[1],), seam=False)
    p.face(to, SKIN["vale"], eye="2b3f7a", brow="8a84b4", look=1, smile=True)
    p.raw([to(*q) for q in ((-9.5, 5), (-10.5, 16), (-7, 22), (0, 24.5), (8, 22.5), (11, 16), (10.5, 4), (8.6, 4), (8, 11), (4.5, 16.5), (-1, 20), (-5.5, 16), (-7.6, 10), (-8, 5))], SILVER)
    p.raw([to(*q) for q in ((7, 10), (12, 9), (15*f, -4), (12*f, -18*f), (7, -21*f), (8, -8))], SILVER)
    p.raw([to(*q) for q in ((7, -11), (15*f, -10), (15*f, -13.5), (7, -14.5))], GOLD)
    return p.finish()


HEROES = {"warden": ira, "spark": neri, "ranger": toma, "medic": vale}


def layers(study):
    """Row runs in the A01 pack format."""
    for y, row in enumerate(study.rows):
        x = 0
        while x < len(row):
            end = x
            while end < len(row) and row[end] == row[x]:
                end += 1
            if row[x] != ".":
                yield [x, y, end-x, 1, row[x] + "ff"]
            x = end


def pixels(study):
    return b"".join(bytes(4) if c == "." else bytes.fromhex(c) + b"\xff" for row in study.rows for c in row)
