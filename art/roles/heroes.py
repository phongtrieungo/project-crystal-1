"""A02-S04 editable field cast. Four heroes and five residents on a 40×60 grid.

Shapes use a body space where the sole is 0 and the crown is 100. Side views face left.
East mirrors a side view drawn with the gear moved to the other hand, so nothing swaps hands.
"""
from math import cos, pi, sin, sqrt

from art.roles.roster import Grid

W, H = 40, 60
DIRECTIONS = ("south", "west", "north", "east")
# Idle, blink, eight walk exposures over two tiles, planted quarter-turn lead and settle.
TIMES = (1440, 120) + (50,)*8 + (60, 60)
COLUMNS = len(TIMES)
INK = "211d38"
CROWN, HEAD, WIDE = 50, 1.40, 1.14
# shadow, middle, light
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
LINEN = ("6d5a5e", "b49a86", "e6d3b0")
ROSE = ("8c2f4c", "d1495b", "ff8a70")
GLASS = ("3b93a6", "7be0e0", "f2ffff")
LAMP = ("d9762f", "ffd35c", "fff9c8")
SKIN = {"ira": ("9c4b38", "cf7d4c", "eda66c"), "neri": ("d9855f", "f7bd8c", "ffdcae"),
        "toma": ("6e3a34", "9d5b42", "c07d54"), "vale": ("c98a78", "f0bd9b", "ffe0c0")}


class Pose:
    """One exposure. phase runs once per full stride, bob lifts the body, sway trails the cloth."""
    def __init__(self, view, column, near_right=False):
        self.view, self.near_right = view, near_right
        self.blink = column == 1
        self.phase = (column-2)/8 if 2 <= column < 10 else None
        turning, settling = column == 10, column == 11
        if self.phase is None:
            self.step, self.bob, self.sway = 0, -1 if settling else 0, -2 if turning else 0
        else:
            self.step = cos(2*pi*self.phase)
            self.bob = (0, -1, 0, 1)[(column-2) % 4]  # Contact, down, pass, up.
            wave = sin(2*pi*(2*self.phase-0.2))
            self.sway = 1.5+1.6*wave if view == "side" else 1.8*sin(2*pi*(self.phase-0.1))
        self.twist = 2.5 if turning else 0


class Study(Grid):
    w, h = W, H

    def __init__(self, pose, size=1.0, lean=0.0):
        self.k = CROWN * size / 100
        self.pose, self.lean = pose, lean - (pose.twist if pose.view != "back" else -pose.twist)
        if pose.phase is not None and pose.view != "side":
            self.lean += 1.6*sin(2*pi*pose.phase)  # Shift weight over the planted foot.
        self.rows = [["."] * self.w for _ in range(self.h)]

    def at(self, u, v):
        shift = self.lean * max(0, v-10) / 90
        lift = self.pose.bob if v > 26 else 0
        return self.w/2 + (u*WIDE + shift)*self.k, self.h-1 - v*self.k - lift

    def dot(self, c, x, y, width=1, height=1):
        for j in range(int(y), int(y)+height):
            for i in range(int(x), int(x)+width):
                if 1 <= i < self.w-1 and 1 <= j < self.h-1:
                    self.rows[j][i] = c

    def raw(self, points, ramp, light=0.27, dark=0.66, seam=True, soft=False):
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
                    # Mirrored views keep the same light side.
                    if self.pose.near_right and self.pose.view == "side":
                        t = 1-t
                    self.rows[y][x] = ramp[2 if t < light else 0 if t > dark else 1]
        if seam:
            # Locks of hair part softly. Cloth and gear separate with a darker line.
            fade = 1.0 if soft else 0.62
            edge = "".join(f"{int(int(ramp[0][i:i+2], 16)*fade):02x}" for i in (0, 2, 4))
            for x, y in mask:
                for i, j in ((x-1, y), (x+1, y), (x, y+1)):
                    if (i, j) not in mask and 0 < i < self.w-1 and 0 < j < self.h-1 and self.rows[j][i] != ".":
                        self.rows[j][i] = edge

    def part(self, points, ramp, **how):
        self.raw([self.at(*p) for p in points], ramp, **how)

    def limb(self, a, b, wide, narrow, ramp, **how):
        (x0, y0), (x1, y1) = a, b
        n = ((x1-x0)**2 + (y1-y0)**2) ** 0.5
        i, j = (y1-y0)/n/2, -(x1-x0)/n/2
        self.part([(x0-i*wide, y0-j*wide), (x0+i*wide, y0+j*wide),
                   (x1+i*narrow, y1+j*narrow), (x1-i*narrow, y1-j*narrow)], ramp, **how)

    def disc(self, u, v, r, ramp, **how):
        ring = ((1, .4), (.4, 1), (-.4, 1), (-1, .4), (-1, -.4), (-.4, -1), (.4, -1), (1, -.4))
        self.part([(u+r*c, v+r*s) for c, s in ring], ramp, **how)

    def skull(self, u, chin):
        """Head space. (0,0) is the chin and the crown is near 22."""
        cx, cy = self.at(u, chin)
        s = self.k * HEAD
        return lambda a, b: (cx + a*s, cy - b*s)

    def shape(self, to, points, ramp, **how):
        self.raw([to(*q) for q in points], ramp, **how)

    def locks(self, to, ramp, *each):
        """Tapered strands. Each is root x, root y, tip x, tip y, width and an optional bend."""
        for x0, y0, x1, y1, wide, *bend in each:
            bow = bend[0] if bend else 0
            n = max(1e-6, sqrt((x1-x0)**2 + (y1-y0)**2))
            i, j = (y1-y0)/n, -(x1-x0)/n
            mx, my = (x0+x1)/2 + i*bow, (y0+y1)/2 + j*bow
            self.shape(to, ((x0-i*wide/2, y0-j*wide/2), (x0+i*wide/2, y0+j*wide/2), (mx+i*wide*0.42, my+j*wide*0.42),
                            (x1+i*0.5, y1+j*0.5), (x1-i*0.5, y1-j*0.5), (mx-i*wide*0.42, my-j*wide*0.42)), ramp, light=0.36, dark=0.8, soft=True)

    def eye(self, x, y, iris, skin, outer):
        """Two by three pixels: lash, pupil beside iris, then a lighter lower iris."""
        if self.pose.blink:
            self.dot(INK, x, y+2, 2)
            return
        self.dot(INK, x, y, 2)
        self.dot(INK, x + (0 if outer < 0 else 1), y+1)
        self.dot(iris[0], x + (1 if outer < 0 else 0), y+1)
        self.dot(iris[1], x, y+2, 2)

    def brow(self, x, y, tint, outer, mood):
        """mood lifts or drops the outer pixel: firm -1, level 0, soft 1."""
        inner = x + (1 if outer < 0 else 0)
        edge = x + (-1 if outer < 0 else 2)
        self.dot(tint, min(x, inner), y, 2)
        self.dot(tint, edge, y + mood)

    def face(self, to, skin, iris=("5a3a2c", "9a6a45"), brow=None, look=0, mood=0, mouth="flat", blush=None):
        self.shape(to, ((-8, 17), (8, 17), (8.6, 8), (5, 1), (-4, 0), (-8.6, 7)), skin, light=0.3, dark=0.84)
        cx, y = to(0, 9.8)
        cx, y = round(cx + look), int(y)
        for outer, x in ((-1, cx-4), (1, cx+1)):
            self.eye(x, y-1, iris, skin, outer)
            if brow:
                self.brow(x, y-3, brow, outer, mood)
            if blush:
                self.dot(blush, x + (-1 if outer < 0 else 1), y+2, 2)
        if mouth == "smile":
            self.dot(skin[0], cx-1, y+4, 2)
            self.dot(skin[0], cx+1, y+3)
        elif mouth == "grin":
            self.dot(INK, cx-1, y+4, 3)
            self.dot("fff6e6", cx, y+4, 1)
        elif mouth:
            self.dot(skin[0], cx-1, y+4, 2)

    def cheek(self, to, skin, iris=("5a3a2c", "9a6a45"), brow=None, mood=0, mouth="flat", blush=None):
        """Head in profile, facing left."""
        self.shape(to, ((-7, 17), (5, 18), (8, 12), (6, 3), (0, 0), (-5.6, 0.6), (-7, 4), (-9.4, 7.4), (-7.6, 10)), skin,
                   light=0.4, dark=0.84)
        x, y = to(-5.6, 9.8)
        x, y = round(x), int(y)
        self.eye(x, y-1, iris, skin, 1)
        if brow:
            self.dot(brow, x-1, y-3, 3)
            self.dot(brow, x+2, y-3+mood)
        if blush:
            self.dot(blush, x+1, y+2, 2)
        if mouth:
            self.dot(skin[0], x, y+4, 2)

    def legs(self, hip, foot, cloth, leather, top, cuff=None, wide=9, thigh=10):
        """Planted feet at rest. Walking bends each knee and rolls the boot off the ground."""
        phase, view = self.pose.phase, self.pose.view
        if view == "side":
            for near in (0, 1):
                dull = cloth if near else (cloth[0],)*2 + (cloth[1],)
                hide = leather if near else (leather[0],)*2 + (leather[1],)
                if phase is None:
                    u = 1.5 if near else -1.5
                    self.limb((0, 52), (u*0.92, top-2), thigh+1, thigh-1, dull)
                    self.boot(u, 0, hide, top, cuff, wide, -4.5)
                    continue
                t = (phase + (0 if near else 0.5)) % 1
                reach = 14
                if t < 0.5:
                    x, y, tip = -reach + t*4*reach, 0, 0
                    if t > 0.36:
                        y, tip = (t-0.36)*28, 3.5  # Roll from heel to toe.
                else:
                    x, y, tip = reach*cos(2*pi*(t-0.5)), 6.5*sin(2*pi*(t-0.5)), 1.5 if t < 0.8 else -1.5
                self.stride(x, y, tip, dull, hide, top, cuff, wide, thigh)
        else:
            order = (-1, 1) if self.pose.step >= 0 else (1, -1)
            for side in order:
                base = 0
                if phase is not None:
                    t = (phase + (0 if side < 0 else 0.5)) % 1
                    base = 8*sin(2*pi*(t-0.5)) if t > 0.5 else 0
                self.limb((side*hip, 52), (side*(foot-base*0.12), top+base-2), thigh, thigh-1.5, cloth)
                self.boot(side*(foot-base*0.12), base, leather, top, cuff, wide,
                          (-3 if side < 0 else 1) if view == "front" else 0)

    def stride(self, x, y, tip, cloth, leather, top, cuff, wide, thigh):
        """Solve the knee for an ankle at x, y with the knee bending forward."""
        hx, hy, ax, ay = 0, 50, x, y+6
        dx, dy = ax-hx, ay-hy
        far = min(sqrt(dx*dx + dy*dy), 45)
        upper, lower = 22.6, 22.6
        along = (upper**2 - lower**2 + far**2) / (2*far)
        out = sqrt(max(0, upper**2 - along**2))
        kx, ky = hx + dx/far*along + dy/far*out, hy + dy/far*along - dx/far*out
        self.limb((hx, hy+3), (kx, ky), thigh+1, thigh-1.5, cloth)
        self.limb((kx, ky+2), (ax, ay), thigh-1.5, wide-2, cloth)
        # The boot shaft follows the shin.
        part = min(1, max(0.25, (top-6)/lower))
        sx, sy = ax + (kx-ax)*part, ay + (ky-ay)*part
        self.limb((sx, sy), (ax, ay-1), wide, wide-1, leather)
        self.part([(ax-wide/2, ay+1), (ax+wide/2, ay+1+tip*0.5), (ax+wide/2, y+tip*0.8), (ax-wide/2-4.5, y-tip*0.6),
                   (ax-wide/2-4.5, y+4.5-tip*0.6)], leather)
        if cuff:
            n = sqrt((kx-ax)**2 + (ky-ay)**2)
            ux, uy = (kx-ax)/n*2.4, (ky-ay)/n*2.4
            self.limb((sx-ux, sy-uy), (sx+ux, sy+uy), wide+3, wide+3, cuff)

    def boot(self, u, base, ramp, top, cuff, wide, toe):
        a, b = u-wide/2, u+wide/2
        self.part([(a, top+base), (b, top+base), (b+max(0, toe), base), (a+min(0, toe), base),
                   (a+min(0, toe), base+5), (a, base+8)], ramp)
        if cuff:
            self.part([(a-1.5, top+base+2.5), (b+1.5, top+base+2.5), (b+1.5, top+base-2.5), (a-1.5, top+base-2.5)], cuff)

    def finish(self):
        body = [(x, y) for y, row in enumerate(self.rows) for x, c in enumerate(row) if c != "."]
        for x, y in body:
            for i, j in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if 0 <= i < self.w and 0 <= j < self.h and self.rows[j][i] == ".":
                    self.rows[j][i] = INK
        if self.pose.near_right:
            self.rows = [row[::-1] for row in self.rows]
        return self


def hatch(p, u, v, r, back=False):
    p.disc(u, v, r, STEEL)
    p.disc(u, v, r*0.74, WOOD)
    if back:
        p.limb((u-r*0.6, v), (u+r*0.6, v), 4, 4, UMBER)
    else:
        p.part([(u-4, v+1), (u+4, v+1), (u+2, v-5), (u-2, v-5)], KNIT, seam=False)
        p.part([(u-1, v+8), (u+1, v+8), (u+1, v+1), (u-1, v+1)], KNIT, seam=False)


NERI_FACE = dict(iris=("1f6a62", "4fc7a8"), brow="9c3b28", mood=1, blush="f39a78")
IRA_HAIR = ("2c1c2e", "543038", "8a4c3e")
TOMA_HAIR = ("241828", "43283a", "6e4048")
STUBBLE = ("4a2a30", "6a3b38", "7d4a40")


def bun(p, to, x):
    p.shape(to, ((x-5, 23), (x-6.5, 27), (x-3, 31.5), (x+3, 31.5), (x+6.5, 27), (x+5, 23)), COPPER, soft=True)
    p.locks(to, COPPER, (x+2, 29, x+9, 32, 4), (x-3, 28, x-9, 29, 3.5), (x-3, 30, x+4, 25, 3, 1))


def ira_head(p, to, s):
    """Ira in profile, shared by the field and battle sheets."""
    p.part([(-10, 82), (8, 82), (7, 74), (-6, 71)], RED)
    p.cheek(to, SKIN["ira"], iris=("6b3a22", "f0b45c"), brow="33202c", mood=-1)
    p.shape(to, ((-7, 16), (-6, 21), (0, 23), (6, 22), (9.5, 17), (9, 8), (5.5, 5), (4.5, 11), (2, 16)), IRA_HAIR)
    p.shape(to, ((8, 17.5), (15+s, 16+s), (17+s, 11+s), (8, 14.5)), RED)
    p.shape(to, ((-8.6, 17.8), (9.6, 17.8), (9.6, 15.4), (-8.6, 15.4)), RED)
    p.locks(to, IRA_HAIR, (5, 20, 13, 23, 8, 1), (0, 20, 6, 27, 9, 1), (-4, 20, -4, 26.5, 8, 1), (6, 14, 8, 6, 4))


def neri_head(p, to):
    """Neri in profile, shared by the field and battle sheets."""
    p.part([(-8, 79), (7, 80), (8, 74), (-7, 72)], KNIT)
    p.cheek(to, SKIN["neri"], **NERI_FACE)
    bun(p, to, 5)
    p.shape(to, ((-7.6, 16), (-7, 21), (-2, 24.5), (5, 24), (10.5, 18), (10, 9), (6, 5), (4, 11), (0, 15)), COPPER)
    p.locks(to, COPPER, (-4, 19, -9.5, 13, 5, 1), (0, 19, -4, 12, 5, 1), (4, 18, 3, 7, 5, -1), (7, 14, 9, 1, 6, -1))
    p.shape(to, ((-3, 22), (10, 19.5), (10, 17.8), (-3, 20)), UMBER, seam=False)
    p.shape(to, ((-9, 23), (-3, 23.6), (-3, 19), (-9, 18.6)), GLASS)


def toma_head(p, to):
    """Toma in profile, shared by the field and battle sheets."""
    p.cheek(to, SKIN["toma"], iris=("55602a", "c2cc6a"), brow="2f1b28", mood=1, mouth=None)
    p.shape(to, ((-6.5, 4), (3, 4), (1, 0), (-6, 0.6)), STUBBLE, seam=False)
    p.shape(to, ((-7, 16), (-6, 21), (0, 23), (6, 22), (10, 17), (9.4, 8), (6, 5), (4.6, 11), (1, 15.5)), TOMA_HAIR)
    p.locks(to, TOMA_HAIR, (6, 13, 10, 5, 6, -1), (6, 18, 13, 17, 7), (3, 20, 9, 25.5, 8), (-1, 20, -5, 26.5, 9, 1), (-2, 18, -13, 20, 8, 1), (2, 18, -6, 14.4, 6, 1))
    p.part([(-14, 81), (6, 84), (10, 77), (6, 70), (-9, 70), (-15, 75)], GREEN)
    p.part([(-13, 77), (8, 79), (8, 77), (-13, 75)], (GREEN[0],)*3, seam=False)


def vale_head(p, to):
    """Vale in profile, shared by the field and battle sheets."""
    p.cheek(to, SKIN["vale"], iris=("35408c", "8290e6"), brow="8a78ac", mood=1, blush="efa595")
    p.shape(to, ((-7, 17), (-5, 21.5), (0, 23.5), (6, 22), (9.6, 16), (9, 6), (6, 2), (5, 9), (2, 14)), SILVER)
    p.shape(to, ((2.6, 11), (5.4, 11), (5, 6.6), (3, 6.6)), SKIN["vale"])
    p.locks(to, SILVER, (-4, 20, -8.8, 13, 4, 1), (-2, 21, 5, 11.6, 5, -2), (4, 20, 8, 3, 5, -2))


def ira(pose):
    """Ferry hand. Planted, square and wide. Oilskin, mooring rope and a hatch for a shield."""
    p, s, a = Study(pose, 0.95), pose.sway, pose.step*3
    skin, hair = SKIN["ira"], ("2c1c2e", "543038", "8a4c3e")
    if pose.view == "side":
        if not pose.near_right:
            hatch(p, -13, 50, 15)
        else:
            p.limb((-6-a, 46), (-14-a, 22), 5, 3, STEEL)
        p.part([(-6, 56), (9, 60), (21+s*2, 21), (12+s, 16), (0, 24)], (RED[0], RED[0], RED[1]))
        p.legs(7, 11, NAVY, BOOT, 19, KNIT, 11, 12)
        p.part([(-10, 78), (8, 78), (10, 50), (-10, 48)], KNIT)
        p.part([(-3, 79), (11, 78), (13, 54), (19+s*2, 26), (8+s, 23), (1, 34), (-3, 54)], RED)
        p.part([(-10, 52), (11, 52), (11, 47), (-10, 47)], BOOT)
        p.limb((9, 76), (-9, 54), 5.5, 5.5, GOLD)
        if pose.near_right:
            p.limb((3, 74), (-1-a, 56), 11, 10, KNIT)
            hatch(p, -4-a, 47, 15.5)
        else:
            p.limb((2+a, 46), (10+a*2, 20), 5, 3, STEEL)
            p.limb((3, 74), (4+a, 57), 11, 10, KNIT)
            p.limb((4+a, 58), (0+a*1.4, 44), 8, 7, skin)
            p.limb((-3+a*1.4, 45), (5+a*1.4, 45), 4, 4, GOLD)
        to = p.skull(-2, 78)
        ira_head(p, to, s)
        return p.finish()
    front = pose.view == "front"
    p.part([(-15, 56), (15, 56), (25+s, 20), (12+s, 17), (0, 26), (-12+s, 17), (-25+s, 20)], (RED[0], RED[0], RED[1]))
    if not front:
        hatch(p, 22, 48+a, 15, True)
        p.limb((-22, 44-a), (-28, 18-a), 5, 3, STEEL)
    p.legs(7, 11, NAVY, BOOT, 19, KNIT, 10, 12)
    if front:
        p.part([(-13, 77), (13, 77), (12, 48), (-12, 48)], KNIT)
        p.part([(-18, 78), (-7, 79), (-9, 60), (-10, 36), (-21+s, 32), (-15, 56)], RED)
        p.part([(18, 78), (7, 79), (8, 60), (10, 36), (21+s, 32), (15, 56)], RED, light=0.1, dark=0.45)
        p.part([(-13, 51), (13, 51), (13, 46), (-13, 46)], BOOT)
    else:
        p.part([(-18, 79), (18, 79), (15, 55), (23+s, 28), (3+s, 26), (0, 40), (-3+s, 26), (-23+s, 28), (-15, 55)], RED)
        p.part([(-14, 53), (14, 53), (14, 48), (-14, 48)], BOOT)
    sword, shield = (1, -1) if front else (-1, 1)
    p.limb((sword*18, 75), (sword*23, 57-a), 11, 10, KNIT)
    p.limb((sword*23, 58-a), (sword*21, 43-a), 8, 7, skin)
    p.limb((shield*18, 75), (shield*23, 58+a), 11, 10, KNIT)
    p.limb((-9*sword, 78), (13*sword, 52), 6, 6, GOLD)
    if front:
        hatch(p, -21, 47+a, 17)
        p.limb((22, 44-a), (28, 18-a), 5, 3, STEEL)
        p.limb((17, 45-a), (27, 42-a), 4, 4, GOLD)
        to = p.skull(-1, 78)
        p.part([(-10, 82), (9, 82), (7, 73), (0, 69), (-8, 73)], RED)
        p.face(to, skin, iris=("6b3a22", "f0b45c"), brow="33202c", mood=-1, mouth="smile")
        p.shape(to, ((-9, 15), (-8, 21), (-3, 23), (4, 23), (9, 20), (9.4, 15)), hair)
        p.locks(to, hair, (-8.4, 17, -8.8, 8, 3), (8.4, 17, 8.8, 8, 3))
        p.shape(to, ((9, 17.5), (17+s, 16), (15+s, 11), (9, 14.5)), RED)
        p.shape(to, ((-9.6, 17.8), (9.6, 17.8), (9.6, 15.4), (-9.6, 15.4)), RED)
        p.locks(to, hair, (6, 19, 13, 22, 8, 1), (2, 20, 8, 27, 9, 1), (-3, 20, 0, 27.5, 9, 1), (-6, 19, -9, 24, 7, 1))
    else:
        to = p.skull(1, 78)
        p.shape(to, ((-6, 6), (6, 6), (6, -1), (-6, -1)), skin)
        p.shape(to, ((-9.5, 9), (-9.5, 19), (-4, 23), (4, 23), (9.5, 19), (9.5, 9), (5, 6), (-5, 6)), hair)
        p.locks(to, hair, (-6, 9, -7, 3, 5), (-1, 9, -1, 2, 5), (4, 9, 5, 3, 5))
        p.shape(to, ((-10, 16.6), (10, 16.6), (10, 14), (-10, 14)), RED)
        p.locks(to, hair, (-6, 18, -12, 22, 8), (-2, 20, -7, 27, 9), (2, 20, 0, 27.5, 9), (6, 19, 9, 24, 7))
        p.locks(to, RED, (0, 15, -4+s, 5, 3.5), (1, 15, 5+s, 4, 3.5))
        p.part([(-10, 81), (10, 81), (8, 76), (-8, 76)], RED)
    return p.finish()


def pole(p, u, a):
    p.limb((u+1, 2), (u-2, 110), 3.4, 3.4, WOOD)
    p.part([(u-2, 116), (u+7, 114), (u+8, 107), (u+4, 106), (u+3, 110), (u-2, 111)], GOLD)
    p.part([(u+2, 105), (u+11, 105), (u+13, 90), (u, 90)], LAMP)
    p.part([(u+1, 107), (u+12, 107), (u+10, 104), (u+3, 104)], GOLD)
    p.part([(u, 91), (u+13, 91), (u+12, 88), (u+1, 88)], GOLD)


def neri(pose):
    """Keeper's apprentice. Small, quick, in a coat made for someone else."""
    p, s, a = Study(pose, 0.82, lean=-3 if pose.view != "back" else 3), pose.sway, pose.step*3
    skin, vest = SKIN["neri"], ("a4502c", "e58a38", "ffc661")
    if pose.view == "side":
        if pose.near_right:
            pole(p, -23-a, a)
        p.legs(4, 6, UMBER, BOOT, 17, GOLD, 9, 8)
        to = p.skull(-2, 77)
        p.shape(to, ((2, 20), (11+s, 18), (15+s, 10), (13+s, 0), (3, -4), (0, 4)), COPPER)
        p.locks(to, COPPER, (10, 17, 19+s, 9, 8, -2), (10, 11, 20+s, 1, 8, -2), (8, 5, 18+s, -7, 8, -2), (5, 2, 11+s, -11, 7, -1))
        p.part([(-9, 76), (9, 77), (14, 46), (23+s*2, 20), (10+s, 16), (0, 21), (-12+s, 18), (-11, 46)], PLUM)
        p.part([(-10, 74), (-4, 75), (-5, 24), (-11+s, 24), (-11, 46)], KNIT)
        p.part([(-11, 63), (-3, 63), (-3, 47), (-11, 47)], vest)
        p.part([(-9, 60), (-5, 60), (-5, 51), (-9, 51)], GLASS)
        reach = -10 if not pose.near_right else -2
        if not pose.near_right:
            pole(p, -18+a, a)
        p.limb((3, 73), (reach+a, 51), 11, 15, PLUM)
        p.part([(reach-8+a, 53), (reach+7+a, 52), (reach+7+a, 46), (reach-8+a, 46)], GOLD)
        p.limb((reach-7+a, 46), (reach+1+a, 45), 5, 5, skin)
        neri_head(p, to)
        return p.finish()
    front = pose.view == "front"
    if front:
        pole(p, 25, a)
    else:
        pole(p, -31, a)
    p.legs(4, 6.5, UMBER, BOOT, 17, GOLD, 9, 8)
    to = p.skull(-1 if front else 1, 77)

    def mane():
        p.shape(to, ((-9, 20), (-13, 14), (-13, 3), (-8, -6), (8, -6), (13, 3), (13, 14), (9, 20)), COPPER)
        for side in (-1, 1):
            p.locks(to, COPPER, (side*9, 18, side*18+s, 13, 7, side*2), (side*11, 12, side*20+s, 4, 8, side*2),
                    (side*10, 5, side*18+s, -5, 8, side*2), (side*7, 0, side*10+s, -11, 7, side))
    if front:
        mane()
    p.part([(-12, 76), (12, 76), (17, 44), (25+s, 20), (14+s, 17), (4+s, 25), (-3+s, 19), (-14+s, 23), (-22+s, 18), (-16, 44)], PLUM)
    if front:
        p.part([(-4, 76), (5, 76), (6, 48), (3+s, 28), (-2+s, 26), (-4, 48)], KNIT)
        p.part([(-5, 64), (6, 64), (6, 46), (-5, 46)], vest)
    else:
        p.part([(-1+s, 40), (1+s, 40), (3+s, 18), (-2+s, 18)], (PLUM[0],)*3, seam=False)
        p.part([(-9, 56), (9, 56), (9, 52), (-9, 52)], GOLD)
    grip, free = (1, -1) if front else (-1, 1)
    p.limb((free*13, 74), (free*23, 47+a), 10, 16, PLUM)
    p.part([(free*31, 50+a), (free*15, 46+a), (free*16, 41+a), (free*30, 44+a)], GOLD)
    p.limb((grip*13, 74), (grip*23, 54), 10, 15, PLUM)
    p.part([(grip*17, 57), (grip*30, 56), (grip*30, 50), (grip*17, 51)], GOLD)
    p.limb((grip*20, 49), (grip*27, 49), 5, 5, skin)
    if front:
        p.part([(-3, 60), (3, 60), (4, 55), (0, 51), (-4, 55)], GLASS)
        p.part([(-7, 80), (7, 80), (9, 74), (0, 70), (-9, 74)], KNIT)
        p.face(to, skin, mouth="smile", **NERI_FACE)
        bun(p, to, 3)
        p.shape(to, ((-9.4, 15), (-8.6, 21), (-3, 24.5), (4, 24.5), (9, 21), (9.4, 15)), COPPER)
        p.locks(to, COPPER, (-6, 19, -10.5, 7, 5, 1), (-3, 19, -6.4, 12.4, 5, 1), (0.5, 19, -1.6, 13, 5), (4, 19, 4, 12.6, 5, -1), (7, 19, 10.5, 6, 5, -1))
        p.shape(to, ((-10, 20.6), (10, 20.6), (10, 18.8), (-10, 18.8)), UMBER, seam=False)
        for x in (-6, 1):
            p.shape(to, ((x-.5, 23), (x+5.5, 23), (x+5.5, 18), (x-.5, 18)), GOLD, seam=False)
            p.shape(to, ((x+.8, 22), (x+4.4, 22), (x+4.4, 19), (x+.8, 19)), GLASS, seam=False)
    else:
        mane()
        p.shape(to, ((-10, 12), (-9.6, 20), (-4, 24.5), (4, 24.5), (9.6, 20), (10, 12)), COPPER, soft=True)
        p.locks(to, COPPER, (-6, 13, -9+s, -5, 7, 1), (6, 13, 9+s, -5, 7, -1), (-2, 13, -3+s, -8, 7, 1), (3, 13, 3+s, -7, 7, -1))
        p.shape(to, ((-10, 18.6), (10, 18.6), (10, 16.6), (-10, 16.6)), UMBER, seam=False)
        bun(p, to, -2)
    return p.finish()


def bow(p, side):
    p.limb((side*20, 93), (side*28, 70), 3.2, 3.8, WOOD)
    p.limb((side*28, 70), (side*20, 44), 3.8, 3.2, WOOD)


def quiver(p, u, lean):
    p.part([(u, 78), (u+8*lean, 96), (u+13*lean, 93), (u+6*lean, 74)], UMBER)
    for x in (6, 10):
        p.limb((u+x*lean, 94), (u+(x+3)*lean, 102), 2.8, 4, KNIT)


def toma(pose):
    """Carpenter. Tall and narrow with a stoop, long legs and one very long scarf."""
    p, s, a = Study(pose, 1.0, lean=-4 if pose.view != "back" else 4), pose.sway*1.3, pose.step*3
    skin, hair = SKIN["toma"], ("241828", "43283a", "6e4048")
    beard = ("4a2a30", "6a3b38", "7d4a40")
    if pose.view == "side":
        p.limb((8, 96), (18, 72), 3.4, 4, WOOD)
        p.limb((18, 72), (12, 42), 4, 3.4, WOOD)
        quiver(p, 6, 1)
        p.part([(4, 81), (14, 77), (27+s, 68+s), (35+s, 50+s*2), (27+s, 51+s), (17, 63), (6, 70)], GREEN)
        p.legs(5, 7.5, OLIVE, UMBER, 18, None, 8.5, 8.5)
        p.part([(-8, 78), (8, 79), (9, 50), (-8, 48)], LINEN)
        p.part([(-9, 71), (-1, 71), (4, 50), (3+s*.5, 32), (-11+s*.5, 32), (-10, 50)], WOOD)
        p.part([(-9, 53), (9, 52), (9, 47), (-9, 48)], UMBER)
        if not pose.near_right:
            p.limb((5, 50), (7+a*.5, 30), 2.8, 2.8, KNIT)
            p.part([(2+a*.5, 33), (12+a*.5, 33), (12+a*.5, 27), (2+a*.5, 27)], STEEL)
        p.limb((2, 75), (3+a, 60), 8, 7.5, LINEN)
        p.limb((3+a, 61), (-3+a*1.6, 45), 6, 6, skin)
        to = p.skull(-5, 80)
        toma_head(p, to)
        return p.finish()
    front = pose.view == "front"
    if front:
        bow(p, -1)
        quiver(p, 9, 1)
    tail = [(6, 80), (16, 74), (28+s, 63), (35+s, 45+s), (27+s, 47+s), (20, 58), (10, 68)]
    p.part(tail if front else [(-x, y) for x, y in tail], GREEN)
    p.legs(4.5, 8, OLIVE, UMBER, 18, None, 8, 8.5)
    p.part([(-11, 78), (11, 78), (9, 50), (-9, 50)], LINEN)
    if front:
        p.part([(-7, 70), (7, 70), (9, 48), (10+s*.4, 32), (-9+s*.4, 34), (-9, 48)], WOOD)
    else:
        p.limb((-8, 77), (7, 54), 3, 3, WOOD)
        p.limb((8, 77), (-7, 54), 3, 3, WOOD)
        p.part([(-9, 49), (9, 49), (9+s*.4, 37), (-9+s*.4, 37)], OLIVE)
    p.part([(-11, 53), (11, 50), (11, 46), (-11, 49)], UMBER)
    hip = 1 if front else -1
    p.part([(hip*8, 48), (hip*15, 48), (hip*15, 36), (hip*9, 36)], UMBER)
    p.limb((hip*13, 51), (hip*14+a*.4, 30), 2.4, 2.4, KNIT)
    p.part([(hip*14-4.5+a*.4, 33), (hip*14+4.5+a*.4, 33), (hip*14+4.5+a*.4, 27.5), (hip*14-4.5+a*.4, 27.5)], STEEL)
    for side in (-1, 1):
        lift = -side*a*hip
        p.limb((side*11, 76), (side*17, 60+lift), 7.5, 7, LINEN)
        p.limb((side*17, 61+lift), (side*15, 44+lift), 5.8, 5.5, skin)
    if front:
        to = p.skull(-3, 80)
        p.face(to, skin, iris=("55602a", "c2cc6a"), brow="2f1b28", mood=1)
        p.shape(to, ((-6, 3.6), (6.4, 3.6), (4.6, 0), (-4, 0)), beard, seam=False)
        p.shape(to, ((-9, 15), (-8, 21), (-3, 23.5), (4, 23.5), (9, 20), (9.6, 13), (8, 15)), hair)
        p.locks(to, hair, (8.6, 17, 9, 7.6, 3.4), (-8.6, 17, -9, 8.6, 3), (6, 19, 12.5, 21, 7), (3, 20, 5, 26.5, 9), (-2, 20, -8, 26, 9, 1),
                (-3, 18, -14, 19, 8, 1), (5, 20, -3.4, 14.4, 7, 2))
        p.part([(-14, 82), (9, 83), (13, 77), (8, 71), (-6, 69), (-15, 75)], GREEN)
        p.part([(-12, 78), (9, 79), (9, 77), (-12, 76)], (GREEN[0],)*3, seam=False)
    else:
        quiver(p, -8, -1)
        bow(p, 1)
        to = p.skull(3, 80)
        p.shape(to, ((-6, 7), (6, 7), (6, 0), (-6, 0)), skin)
        p.shape(to, ((-9.4, 9), (-9.6, 18), (-4, 23), (4, 23.5), (9.4, 19), (9.4, 9), (5, 6), (-5, 6)), hair)
        p.locks(to, hair, (-6, 10, -7, 2.6, 5), (-1, 10, -1, 2, 5), (4, 10, 5, 3, 5), (-6, 18, -12, 20, 7), (-3, 19, -5, 26.5, 9), (2, 19, 8, 26, 9), (5, 17, 14, 19, 8))
        p.part([(-9, 83), (14, 82), (15, 75), (6, 70), (-8, 71), (-13, 77)], GREEN)
        p.part([(-9, 79), (13, 78), (13, 76), (-9, 77)], (GREEN[0],)*3, seam=False)
    return p.finish()


def lute(p, x):
    p.limb((x*10, 66), (x*27, 104), 4, 3.4, UMBER)
    p.part([(x*24, 104), (x*31, 101), (x*34, 109), (x*27, 112)], WOOD)
    p.part([(x*6, 76), (x*19, 73), (x*26, 58), (x*22, 44), (x*10, 43), (x*4, 58)], WOOD)


def vale(pose):
    """Traveling musician. Hip-shot and long-lined, with a one-shoulder cloak and a lute."""
    p, s, a = Study(pose, 0.95, lean=3 if pose.view == "front" else -3), pose.sway*1.3, pose.step*3
    skin = SKIN["vale"]
    if pose.view == "side":
        if not pose.near_right:
            # The cloak hangs from the far shoulder and shows behind the body.
            p.part([(0, 78), (12, 74), (22+s, 40), (27+s*2, 10), (12+s, 5), (3, 30)], (TEAL[0], TEAL[0], TEAL[1]))
        p.limb((6, 60), (17, 106), 4, 3.6, UMBER)
        p.part([(13, 106), (20, 104), (22, 112), (15, 113)], WOOD)
        p.part([(4, 76), (14, 75), (20, 60), (16, 46), (6, 44)], WOOD)
        p.legs(4, 6, INDIGO, UMBER, 21, SILVER, 8, 8)
        p.part([(-8, 78), (7, 79), (7, 58), (12+s, 34), (-9+s*.5, 32), (-8, 56)], INDIGO)
        p.part([(-8, 60), (7, 58), (7, 53), (-8, 55)], ROSE)
        to = p.skull(-1, 79)
        if pose.near_right:
            p.part([(-9, 79), (9, 80), (15, 60), (23+s, 34), (27+s*2, 10), (8+s, 6), (-7+s, 11), (-9, 40)], TEAL)
            p.part([(-9, 78), (-6, 78), (-5, 40), (-4+s, 11), (-8+s, 11), (-10, 40)], KNIT, seam=False)
            p.part([(-9, 81), (-3, 81), (-3, 75), (-9, 75)], GOLD)
        else:
            p.limb((5, 58), (9, 45), 4, 4, KNIT)
            p.part([(2+a*.4, 46), (14+a*.4, 46), (15+a*.4, 32), (1+a*.4, 32)], KNIT)
            p.part([(5+a*.4, 42), (11+a*.4, 42), (11+a*.4, 36), (5+a*.4, 36)], ROSE, seam=False)
            p.limb((1, 75), (1+a, 59), 8, 8, INDIGO)
            p.limb((1+a, 60), (-6+a*1.6, 46), 6, 5, skin)
        p.locks(to, SILVER, (7, 14, 13+s, -20, 8, -2), (4, 12, 8+s, -24, 7, -2))
        p.shape(to, ((4, -12), (14+s, -11), (14+s, -14.5), (4, -15.5)), GOLD)
        vale_head(p, to)
        return p.finish()
    front = pose.view == "front"
    if front:
        lute(p, 1)
        p.part([(-8, 80), (-19, 74), (-25+s, 46), (-32+s*2, 10), (-18+s, 5), (-4+s, 12), (2, 40), (2, 78)], (TEAL[0], TEAL[0], TEAL[1]))
    p.legs(4, 5.5, INDIGO, UMBER, 21, SILVER, 7.5, 8)
    p.part([(-9, 78), (11, 78), (8, 58), (13+s*.5, 41), (9+s, 33), (-5+s, 33), (-9, 42), (-6, 58)], INDIGO)
    if front:
        p.part([(-7, 60), (9, 58), (9, 54), (-7, 56)], ROSE)
        p.limb((7, 57), (13+s*.5, 34), 4.5, 6, ROSE)
        p.limb((11, 76), (19, 60-a), 7, 7, INDIGO)
        p.limb((19, 61-a), (13, 49-a), 6, 5, skin)
        p.part([(9, 45), (20, 45), (21, 32), (8, 32)], KNIT)
        p.part([(12, 41), (17, 41), (17, 36), (12, 36)], ROSE, seam=False)
        p.part([(-13, 80), (6, 80), (2, 66), (-6, 40), (-10+s, 14), (-25+s*2, 12), (-24+s, 44), (-19, 72)], TEAL)
        p.part([(4, 79), (7, 79), (3, 64), (-4, 40), (-8+s, 14), (-11+s, 14), (-7, 40), (0, 64)], KNIT, seam=False)
        p.part([(3, 81), (9, 81), (9, 75), (3, 75)], GOLD)
        to = p.skull(0, 79)
        p.shape(to, ((-7, 18), (-9, 9), (-7, 3), (7, 2), (10, 8), (9, 19)), (SILVER[0],)*2 + (SILVER[1],), seam=False)
        p.face(to, skin, iris=("35408c", "8290e6"), brow="8a78ac", mood=1, blush="efa595", mouth="smile")
        # Part the hair above one brow and tuck the short side behind the ear.
        p.shape(to, ((-8.6, 16), (-7.6, 20.5), (-3, 23.6), (3, 23.6), (8, 20.5), (9, 16), (5, 18.5), (-2, 20.5), (-6, 17)), SILVER)
        p.locks(to, SILVER, (-3, 21, -9.8, 11, 5, 1.5), (-7.6, 13, -9.4, 2, 3.4, 1), (-1, 22, 7.4, 14.6, 5, -2), (6, 19, 10.4, 6, 5, -1.5),
                (8.4, 10, 15+s, -20, 7, -2.5), (7.4, 5, 10+s, -25, 6, -2))
        p.shape(to, ((7, -11), (17+s, -10), (17+s, -13.5), (7, -14.5)), GOLD)
    else:
        p.limb((-11, 76), (-19, 60+a), 7, 7, INDIGO)
        p.limb((-19, 61+a), (-14, 48+a), 6, 5, skin)
        p.part([(-20, 45), (-9, 45), (-8, 32), (-21, 32)], KNIT)
        p.part([(-7, 80), (13, 80), (20, 72), (25+s, 44), (30+s*2, 10), (17+s, 5), (2+s, 11), (-6+s, 15), (-3, 44)], TEAL)
        p.part([(8+s*.5, 50), (10+s*.5, 50), (15+s, 10), (12+s, 10)], (TEAL[0],)*3, seam=False)
        lute(p, -1)
        to = p.skull(0, 79)
        p.shape(to, ((-8.6, 9), (-9.4, 16), (-6, 21.5), (0, 23.8), (6, 21.5), (9.4, 16), (8.6, 7), (6, -2), (-6, -2)), SILVER)
        p.locks(to, SILVER, (-5, 14, -8+s, -20, 7, 2), (5, 14, 5+s, -22, 7, -2), (-2, 16, -3+s, -29, 6, 1), (2, 16, 1+s, -26, 6, -1))
        p.shape(to, ((-7+s*.7, -14), (6+s*.7, -14), (6+s*.7, -18), (-7+s*.7, -18)), GOLD)
    return p.finish()


# Residents share construction, not costume. Each has a separate build, hat and prop.
FOLK = {
    "sen": dict(iris=("2f5f7a", "7ab4c4"), mood=1, size=0.93, bulk=1.05, lean=-5, coat=("1c2f4c", "2d5876", "5b93a0"), trim=GOLD, hem=14, shirt=KNIT,
                skin=("b8705a", "eeb088", "ffd2a8"), hair=("8b8799", "cfcbd2", "f7f3ea"), hat="cap", beard=True, prop="keys"),
    "merchant": dict(iris=("6a3a20", "eeb060"), mood=-1, size=0.89, bulk=1.25, lean=0, coat=("6b2f58", "a8456a", "dc7a72"), trim=GOLD, hem=20, shirt=("6b2f58", "a8456a", "dc7a72"),
                     skin=("6b3634", "965240", "bb7551"), hair=("241a2e", "45283f", "6c4153"), hat="bun", apron=KNIT, prop="purse"),
    "host": dict(iris=("3f5a34", "86a862"), mood=1, size=0.96, bulk=1.38, lean=2, coat=("2f5140", "4c7d52", "8bac63"), trim=("7a4a34", "b87a48", "e3ae6c"), hem=38, shirt=KNIT,
                 skin=("a55b46", "dc9166", "f7ba8a"), hair=("5b2c2a", "8d4833", "bd7044"), hat="bald", apron=LINEN, prop="towel"),
    "boatman": dict(iris=("2c4a6c", "6d9cc4"), mood=-1, size=1.0, bulk=1.22, lean=-3, coat=("23324f", "34557a", "5d86a3"), trim=STEEL, hem=30, shirt=("5d5a63", "8d8b8e", "bdbab2"),
                    skin=("7f4236", "b06a4a", "d48f63"), hair=("4b4650", "7a7680", "aba6a8"), hat="southwester", beard=True, prop="rope"),
    "lamplighter": dict(iris=("6a4a20", "f2cc62"), mood=0, size=0.92, bulk=0.9, lean=-2, coat=("6a4326", "b57a34", "ecb653"), trim=UMBER, hem=42, shirt=LINEN,
                        skin=("8a4b3a", "bd7850", "e09f6c"), hair=("2b1f33", "4c3147", "74505c"), hat="straw", prop="lantern"),
}


def lantern(p, u, v):
    p.limb((u, v+2), (u, v-3), 2.5, 2.5, UMBER)
    p.part([(u-6, v-3), (u+6, v-3), (u+7, v-19), (u-7, v-19)], LAMP)
    for y in (v-3, v-18):
        p.part([(u-7, y+2), (u+7, y+2), (u+7, y-2), (u-7, y-2)], UMBER)


def topper(p, to, f, s):
    """Hair and hat, in head space, for all three views."""
    view, hair, hat = p.pose.view, f["hair"], f["hat"]
    if view == "back":
        nape = -2 if hat in ("cap", "southwester") else 3
        p.shape(to, ((-9.5, 16), (9.5, 16), (9, 4), (5, nape), (-5, nape), (-9, 4)), f["skin"] if hat == "bald" else hair)
    elif view == "side":
        p.shape(to, ((3, 17), (10, 17), (10, 5), (5, 2), (4, 9)), hair)
    else:
        for a in (-1, 1):
            p.shape(to, ((a*7, 16), (a*10, 16), (a*9.6, 6), (a*7.6, 6)), hair)
    lead = -3 if view == "side" else 0
    if hat == "cap":
        p.shape(to, ((-10, 16), (-12, 21), (-6, 26), (6, 26), (12, 21), (10, 16)), f["coat"])
        p.shape(to, ((-11+lead, 17.5), (10, 17.5), (10, 14.5), (-11+lead, 14)), GOLD)
        if view == "front":
            p.shape(to, ((-3, 24), (3, 24), (2, 19), (-2, 19)), LAMP)
    elif hat == "bun":
        p.shape(to, ((-9.5, 13), (-10, 19), (-5, 24), (5, 24), (10, 19), (9.5, 13), (4, 17.5), (-4, 17.5)), hair)
        x = 5 if view == "side" else 0
        p.shape(to, ((x-6, 23), (x-6, 29), (x-2, 32), (x+3, 32), (x+6, 28), (x+5, 23)), hair)
        p.shape(to, ((x-6, 25), (x+6, 25), (x+6, 22.5), (x-6, 22.5)), GOLD)
    elif hat == "bald":
        p.shape(to, ((-8.5, 14), (-8, 20), (-3, 23.5), (4, 23.5), (8.5, 20), (9, 14)), f["skin"], seam=False)
        if view != "side":
            for a in (-1, 1):
                p.shape(to, ((a*7.5, 14), (a*11, 14), (a*10.5, 6), (a*8, 6)), hair)
    elif hat == "southwester":
        yellow = ("a06a24", "e8b23c", "ffe487")
        p.shape(to, ((-9, 16), (-9, 21), (-4, 26), (5, 26), (9.5, 21), (10, 16)), yellow)
        if view == "side":
            p.shape(to, ((-14, 17), (9, 18), (19+s, 7), (15+s, 4), (8, 13), (-14, 14)), yellow)
        else:
            p.shape(to, ((-10, 18), (10, 18), (16, 11), (10, 13.5), (-10, 13.5), (-16, 11)), yellow)
    else:
        straw = ("a8713a", "e8c069", "fff0ae")
        p.shape(to, ((-7, 17), (-6, 24), (6, 24), (7, 17)), straw)
        p.shape(to, ((-7, 19.5), (7, 19.5), (7, 16.5), (-7, 16.5)), ROSE)
        p.shape(to, ((-16, 17), (16, 17), (17, 14), (-17, 14)), straw)


def resident(name):
    f = FOLK[name]

    def draw(pose):
        view = pose.view
        p = Study(pose, f["size"], f["lean"] * (-1 if view == "back" else 1))
        b, s, a, hem = f["bulk"], pose.sway, pose.step*3, f["hem"]
        coat, trim, skin = f["coat"], f["trim"], f["skin"]
        # The prop belongs to the left hand.
        near = view != "side" or not pose.near_right
        hand = {"front": 20*b, "back": -20*b, "side": -7}[view]
        if f["prop"] == "lantern" and (view == "back" or not near):
            lantern(p, hand if view == "back" else -14, 40+a)
        p.legs(6*b, 7*b, NAVY if name == "boatman" else UMBER, BOOT, 16, None, 9, 9)
        if view == "side":
            p.part([(-9*b, 78), (9*b, 79), (12*b, 48), (15*b+s, hem), (-11*b+s, hem), (-12*b, 50)], coat)
            p.part([(-10*b, 76), (-4*b, 77), (-6*b, 52), (-7*b+s, hem+2), (-12*b+s, hem+2), (-12.5*b, 52)],
                   f.get("apron", f["shirt"]) if hem < 40 or "apron" in f else f["shirt"])
        else:
            p.part([(-14*b, 78), (14*b, 78), (13*b, 50), (17*b+s, hem), (-17*b+s, hem), (-13*b, 50)], coat)
            if view == "front":
                p.part([(-5*b, 78), (5*b, 78), (4*b, 52), (3*b+s, hem+2), (-3*b+s, hem+2), (-4*b, 52)], f["shirt"])
                if "apron" in f:
                    p.part([(-7*b, 70), (7*b, 70), (10*b, 50), (10*b+s, max(18, hem-10)), (-10*b+s, max(18, hem-10)), (-10*b, 50)], f["apron"])
            else:
                p.part([(-1+s, 44), (1+s, 44), (2+s, hem), (-2+s, hem)], (coat[0],)*3, seam=False)
        reach = 12*b if view == "side" else 13.5*b
        p.part([(-reach, 53), (reach, 53), (reach, 48.5), (-reach, 48.5)], trim)
        if name == "boatman":
            side = 1 if view != "back" else -1
            p.limb((-side*10*b, 78), (side*11*b, 53), 6, 6, GOLD)
        if name == "lamplighter":
            p.part([(-17, 79), (17, 79), (21+s, 58), (-21+s, 58)] if view != "side" else [(-10, 79), (12, 79), (17+s, 58), (-12+s, 58)], coat)
        arms = ((1, 0),) if view == "side" else ((-1, 1), (1, -1))
        for side, sign in arms:
            if view == "side":
                p.limb((2, 74), (3+a, 58), 9*b, 8*b, coat)
                p.limb((3+a, 59), (-5+a*1.6, 46), 7, 6, skin)
                p.limb((3+a, 58), (0+a*1.3, 52), 8.5*b, 8*b, coat)
            else:
                p.limb((side*14*b, 75), (side*20*b, 55+a*sign), 9*b, 8*b, coat)
                p.limb((side*20*b, 54+a*sign), (side*19*b, 46+a*sign), 6.5, 6, skin)
        if f["prop"] == "lantern" and view != "back" and near:
            lantern(p, hand+a, 42-a if view == "front" else 42)
        elif f["prop"] == "towel" and view != "side":
            x = 11*b if view == "front" else -11*b
            p.part([(x-5, 81), (x+5, 81), (x+5, 62), (x-5, 62)], ("b9a9a0", "eadfcb", "fffaf0"))
        elif f["prop"] == "keys" and view != "back":
            x = 7*b if view == "front" else -2
            p.limb((x, 49), (x+1, 40), 2.5, 2.5, GOLD)
            p.disc(x+1, 37, 4.5, GOLD)
        elif f["prop"] == "purse" and view != "back":
            p.disc(-12*b if view == "front" else 4, 43, 6, WOOD)
        chin = 78
        to = p.skull({"front": 0, "back": 0, "side": -2}[view], chin)
        p.part([(-9, 82), (9, 82), (10, 75), (-10, 75)], trim if name != "host" else f["shirt"])
        if view == "front":
            p.face(to, skin, brow=f["hair"][0 if not f.get("beard") else 1], iris=f["iris"], mood=f["mood"], mouth=None if f.get("beard") or name == "host" else "smile")
            if f.get("beard"):
                p.shape(to, ((-8.5, 6), (-3, 4.6), (3, 4.6), (8.5, 6), (6, -2), (-6, -2)), f["hair"])
                p.locks(to, f["hair"], (-5, 1, -5, -6, 5), (5, 1, 5, -6, 5), (0, 1, 0, -10, 6))
            if name == "host":
                p.shape(to, ((-6, 5.5), (6, 5.5), (7, 2.5), (0, 3.6), (-7, 2.5)), f["hair"])
        elif view == "side":
            p.cheek(to, skin, brow=f["hair"][0 if not f.get("beard") else 1], iris=f["iris"], mood=f["mood"], mouth=None if f.get("beard") or name == "host" else "smile")
            if f.get("beard"):
                p.shape(to, ((-8, 5), (5, 6), (3, -2), (-5, -8), (-8, -3)), f["hair"])
            if name == "host":
                p.shape(to, ((-9.5, 5.6), (-2, 5.6), (-3, 2.4), (-9, 2.4)), f["hair"])
        topper(p, to, f, s)
        return p.finish()
    return draw


HEROES = {"ira": ira, "neri": neri, "toma": toma, "vale": vale}
CAST = {**{f"hero.{k}": v for k, v in HEROES.items()}, **{f"folk.{k}": resident(k) for k in FOLK}}


def frames(draw):
    """Rows in south, west, north, east order with twelve exposures each."""
    for facing in DIRECTIONS:
        view = {"south": "front", "north": "back"}.get(facing, "side")
        for column in range(COLUMNS):
            yield draw(Pose(view, column, facing == "east")).rows


def sources():
    assets = []
    for key, draw in CAST.items():
        runs, cells = [], []
        for n, rows in enumerate(frames(draw)):
            ox, oy = n % COLUMNS * W, n // COLUMNS * H
            cells.append(dict(rect=[ox, oy, W, H], pivot=[W//2, H], ms=TIMES[n % COLUMNS]))
            for y, row in enumerate(rows):
                x = 0
                while x < W:
                    end = x
                    while end < W and row[end] == row[x]:
                        end += 1
                    if row[x] != ".":
                        runs.append([ox+x, oy+y, end-x, 1, row[x] + "ff"])
                    x = end
        assets.append(dict(id=key, kind="sprite", requires=[], size=[W*COLUMNS, H*4], frames=cells, source=runs))
    return dict(version=1, pack="field-cast", revision=1, assets=assets,
                provenance=dict(origin="project-original", creator="Claude for Project Crystal",
                                rights="original character designs",
                                inventory="docs/knowledge/hero-designs.md#sources"))
