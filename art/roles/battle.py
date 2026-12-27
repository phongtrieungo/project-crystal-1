"""A02-S03 battle actions for the four Chapter 01 heroes on the approved 64×64 grid.

Heroes face left toward the enemy. A stance sets the hip, feet, hands and gear angle. Knees
and elbows are solved, so every action keeps the field proportions, clothes and gear hand.
"""
from math import cos, pi, radians, sin, sqrt

from art.roles.heroes import (
    BOOT, COPPER, GLASS, GOLD, GREEN, INDIGO, INK, KNIT, LAMP, LINEN, NAVY, OLIVE, PLUM, RED, ROSE,
    SILVER, SKIN, STEEL, TEAL, UMBER, WOOD, WIDE, Study, hatch, ira_head, neri_head, quiver, toma_head, vale_head)

SIZE = 64
# Exposure times in ms, the contact exposure that meets a hit or effect, and whether it repeats.
CLIPS = {
    "ready": dict(ms=(220, 180, 220, 180), contact=None, loop=True),
    "attack": dict(ms=(130, 110, 70, 80, 120, 140), contact=2, loop=False),
    "cast": dict(ms=(150, 170, 90, 180, 150), contact=2, loop=False),
    "hurt": dict(ms=(80, 130, 120), contact=0, loop=False),
    "fallen": dict(ms=(120, 130, 120, 600), contact=3, loop=False),
    "victory": dict(ms=(200, 160, 260, 160), contact=None, loop=True),
}
COLUMNS = max(len(c["ms"]) for c in CLIPS.values())
GLOW = ("ffce68", "ffe9a6", "fffbe6")


class Stance:
    """Body-space targets. Forward is negative u. aim turns gear: 0 forward, 90 up, 180 back."""
    view, near_right, phase, step, bob, twist = "side", False, None, 0, 0, 0

    def __init__(self, lean=0, drop=5, near=(11, 0, 0), far=(-12, 0, 0), hand=(-4, 54), off=(-14, 58),
                 aim=60, sway=0, blink=False, turn=0, slide=0, spark=0):
        self.lean, self.drop, self.near, self.far = lean, drop, near, far
        self.hand, self.off, self.aim, self.sway = hand, off, aim, sway
        self.blink, self.turn, self.slide, self.spark = blink, turn, slide, spark


class Fighter(Study):
    w, h = SIZE, SIZE

    def __init__(self, stance, size):
        super().__init__(stance, size)
        self.s, self.planted = stance, False
        self.cos, self.sin = cos(radians(stance.turn)), sin(radians(stance.turn))

    def at(self, u, v):
        s = self.s
        if not self.planted:
            u += s.lean * max(0, v-44) / 34
            if v > 26:
                v -= s.drop
        # A fall rotates the whole body around the heels, then rests it on its back.
        u, v = u*self.cos + v*self.sin, v*self.cos - u*self.sin + 13*self.sin
        return self.w/2 + (u*WIDE + s.slide)*self.k, self.h-1 - v*self.k

    def skull(self, u, chin):
        cx, cy = self.at(u, chin)
        k = self.k * 1.40
        return lambda a, b: (cx + (a*self.cos + b*self.sin)*k, cy - (b*self.cos - a*self.sin)*k)

    def stand(self, cloth, leather, top, cuff=None, wide=9, thigh=10):
        """Far leg first, both solved from the lowered hip."""
        self.planted = True
        for near, (x, y, tip) in ((0, self.s.far), (1, self.s.near)):
            hip = (2 if near else -2, 50-self.s.drop)
            self.bend(hip, x, y, tip, cloth if near else (cloth[0],)*2 + (cloth[1],),
                      leather if near else (leather[0],)*2 + (leather[1],), top, cuff, wide, thigh)
        self.planted = False

    def bend(self, hip, x, y, tip, cloth, leather, top, cuff, wide, thigh):
        (hx, hy), ax, ay = hip, x, y+6
        dx, dy = ax-hx, ay-hy
        far = max(4, min(sqrt(dx*dx + dy*dy), 45))
        out = sqrt(max(0, 22.6**2 - (far/2)**2))
        kx, ky = hx + dx/2 + dy/far*out, hy + dy/2 - dx/far*out
        self.limb((hx, hy+3), (kx, ky), thigh+1, thigh-1.5, cloth)
        self.limb((kx, ky+2), (ax, ay), thigh-1.5, wide-2, cloth)
        part = min(1, max(0.25, (top-6)/22.6))
        sx, sy = ax + (kx-ax)*part, ay + (ky-ay)*part
        self.limb((sx, sy), (ax, ay-1), wide, wide-1, leather)
        self.part([(ax-wide/2, ay+1), (ax+wide/2, ay+1+tip*0.5), (ax+wide/2, y+tip*0.8), (ax-wide/2-4.5, y-tip*0.6),
                   (ax-wide/2-4.5, y+4.5-tip*0.6)], leather)
        if cuff:
            n = max(1, sqrt((kx-ax)**2 + (ky-ay)**2))
            ux, uy = (kx-ax)/n*2.4, (ky-ay)/n*2.4
            self.limb((sx-ux, sy-uy), (sx+ux, sy+uy), wide+3, wide+3, cuff)

    def reach(self, shoulder, hand, sleeve, skin, wide=9, bare=0.45):
        """Two-part arm with the elbow behind and below. bare is the uncovered share of the forearm."""
        (sx, sy), (hx, hy) = shoulder, hand
        dx, dy = hx-sx, hy-sy
        far = max(3, min(sqrt(dx*dx + dy*dy), 33))
        dx, dy = dx*far/max(3, sqrt(dx*dx+dy*dy)), dy*far/max(3, sqrt(dx*dx+dy*dy))
        out = sqrt(max(0, 17**2 - (far/2)**2))
        side = -1 if dx < 0 else 1
        ex, ey = sx + dx/2 - side*dy/far*out*-1, sy + dy/2 + side*dx/far*out*-1
        gx, gy = sx+dx, sy+dy
        self.limb((sx, sy), (ex, ey), wide, wide-1, sleeve)
        self.limb((ex, ey), (gx, gy), wide-1.5, wide-3, skin)
        if bare < 1:
            self.limb((ex, ey), (ex+(gx-ex)*(1-bare), ey+(gy-ey)*(1-bare)), wide, wide-0.5, sleeve)
        self.disc(gx, gy, 3.4, skin)
        return gx, gy

    def ray(self, hand, aim, back, ahead):
        """Two points on a line of gear through the hand."""
        du, dv = -cos(radians(aim)), sin(radians(aim))
        return (hand[0]-du*back, hand[1]-dv*back), (hand[0]+du*ahead, hand[1]+dv*ahead)

    def star(self, u, v, r):
        """A small four-point light. Its shape reads without color."""
        self.part([(u, v+r), (u+r*0.28, v+r*0.28), (u+r, v), (u+r*0.28, v-r*0.28), (u, v-r),
                   (u-r*0.28, v-r*0.28), (u-r, v), (u-r*0.28, v+r*0.28)], GLOW, seam=False)

    def arc(self, u, v, r, start, stop, ramp, wide=5):
        """Tapered sweep left by a fast strike."""
        outer, inner = [], []
        for i in range(9):
            t = i/8
            a = radians(start + (stop-start)*t)
            outer.append((u-cos(a)*r, v+sin(a)*r))
            inner.append((u-cos(a)*(r-wide*sin(pi*(0.12+t*0.8))), v+sin(a)*(r-wide*sin(pi*(0.12+t*0.8)))))
        self.part(outer + inner[::-1], ramp, seam=False)


def tonic(p, hand):
    u, v = hand
    p.part([(u-4, v+4), (u+4, v+4), (u+5, v+13), (u-5, v+13)], ROSE)
    p.part([(u-2, v+13), (u+2, v+13), (u+2, v+18), (u-2, v+18)], GLASS)
    if p.s.spark:
        p.star(u, v+26, 4+3*p.s.spark)


def blade(p, hand, aim):
    p.limb(*p.ray(hand, aim, -2, 33), 5, 2.6, STEEL)
    a, b = p.ray(hand, aim+90, 5, 5)
    du, dv = -cos(radians(aim))*2.5, sin(radians(aim))*2.5
    p.limb((a[0]+du, a[1]+dv), (b[0]+du, b[1]+dv), 4, 4, GOLD)


def ira(p, clip):
    s, w = p.s, p.s.sway
    skin = SKIN["ira"]
    p.part([(-6, 56), (9, 60), (22+w*2, 24), (12+w, 18), (0, 26)], (RED[0], RED[0], RED[1]))
    p.reach((-8, 73), s.off, KNIT, skin, 10)
    p.stand(NAVY, BOOT, 19, KNIT, 11, 12)
    p.part([(-10, 78), (8, 78), (10, 50), (-10, 48)], KNIT)
    p.part([(-3, 79), (11, 78), (13, 54), (20+w*2, 28), (8+w, 25), (1, 36), (-3, 54)], RED)
    p.part([(-10, 52), (11, 52), (11, 47), (-10, 47)], BOOT)
    p.limb((9, 76), (-9, 54), 5.5, 5.5, GOLD)
    ira_head(p, p.skull(-2, 78), w)
    hatch(p, s.off[0]-2, s.off[1], 15.5)
    if clip == "cast":
        hand = p.reach((4, 74), s.hand, KNIT, skin, 10)
        tonic(p, hand)
        return
    hand = p.reach((4, 74), s.hand, KNIT, skin, 10)
    blade(p, hand, s.aim)
    if s.spark:
        p.arc(-6, 58, 36, 78, 4, ("8fa9bd", "dcecee", "ffffff"), 7)


def neri(p, clip):
    s, w = p.s, p.s.sway
    skin = SKIN["neri"]
    to = p.skull(-2, 77)
    p.shape(to, ((2, 20), (11+w, 18), (15+w, 10), (13+w, 0), (3, -4), (0, 4)), COPPER)
    p.locks(to, COPPER, (10, 17, 19+w, 9, 8, -2), (10, 11, 20+w, 1, 8, -2), (8, 5, 18+w, -7, 8, -2), (5, 2, 11+w, -11, 7, -1))
    p.reach((-7, 72), s.off, (PLUM[0], PLUM[0], PLUM[1]), skin, 11, 0.12)
    p.stand(UMBER, BOOT, 17, GOLD, 9, 8)
    p.part([(-9, 76), (9, 77), (14, 46), (23+w*2, 22), (10+w, 18), (0, 23), (-12+w, 20), (-11, 46)], PLUM)
    p.part([(-10, 74), (-4, 75), (-5, 26), (-11+w, 26), (-11, 46)], KNIT)
    p.part([(-11, 63), (-3, 63), (-3, 47), (-11, 47)], ("a4502c", "e58a38", "ffc661"))
    p.part([(-9, 60), (-5, 60), (-5, 51), (-9, 51)], GLASS)
    neri_head(p, to)
    # The pole swings through both hands. Its lantern leads.
    tail, tip = p.ray(s.hand, s.aim, 46, 52)
    p.limb(tail, tip, 3.4, 3.4, WOOD)
    p.disc(*tip, 7.5, GOLD)
    p.disc(*tip, 5.6, LAMP)
    if s.spark:
        p.star(tip[0], tip[1], 9+7*s.spark)
        for a in (20, 140, 250):
            p.star(tip[0]+cos(radians(a))*20*s.spark, tip[1]+sin(radians(a))*18*s.spark, 4)
    p.reach((3, 73), s.hand, PLUM, skin, 12, 0.12)


def toma(p, clip):
    s, w = p.s, p.s.sway
    skin = SKIN["toma"]
    quiver(p, 6, 1)
    p.part([(4, 81), (14, 77), (27+w, 68+w), (35+w, 50+w*2), (27+w, 51+w), (17, 63), (6, 70)], GREEN)
    p.reach((-7, 74), s.off, (LINEN[0], LINEN[0], LINEN[1]), skin, 8)
    p.stand(OLIVE, UMBER, 18, None, 8.5, 8.5)
    p.part([(-8, 78), (8, 79), (9, 50), (-8, 48)], LINEN)
    p.part([(-9, 71), (-1, 71), (4, 50), (3+w*.5, 34), (-11+w*.5, 34), (-10, 50)], WOOD)
    p.part([(-9, 53), (9, 52), (9, 47), (-9, 48)], UMBER)
    p.limb((6, 50), (8+w*.4, 32), 2.8, 2.8, KNIT)
    p.part([(3+w*.4, 35), (13+w*.4, 35), (13+w*.4, 29), (3+w*.4, 29)], STEEL)
    toma_head(p, p.skull(-5, 80))
    # A tall bow in the off hand. The string follows the near hand while drawn.
    x, y = s.off
    drawn = clip == "attack" and s.spark < 0
    tilt = s.aim
    ends = [p.ray((x+4, y), tilt+90, 0, 27)[1], p.ray((x+4, y), tilt-90, 0, 27)[1]]
    pull = s.hand if drawn else ((ends[0][0]+ends[1][0])/2, (ends[0][1]+ends[1][1])/2)
    for end in ends:
        p.limb(end, pull, 1.7, 1.7, (KNIT[2],)*3, seam=False)
        p.limb((x-2, y), end, 4.4, 2.6, WOOD)
    if clip == "cast":
        tonic(p, p.reach((3, 75), s.hand, LINEN, skin, 8.5))
        return
    if drawn:
        a, b = p.ray((x, y), tilt, 0, 11)
        p.limb(s.hand, b, 2, 2, KNIT)
        p.part([(b[0]-5, b[1]), (b[0]+1, b[1]+3), (b[0]+1, b[1]-3)], STEEL)
    p.reach((3, 75), s.hand, LINEN, skin, 8.5)
    if s.spark > 0:
        p.limb((x-9, y), (x-25, y), 2, 3.4, ("8fa9bd", "dcecee", "ffffff"), seam=False)


def vale(p, clip):
    s, w = p.s, p.s.sway
    skin = SKIN["vale"]
    to = p.skull(-1, 79)
    p.part([(0, 78), (12, 74), (22+w, 42), (28+w*2, 12), (12+w, 8), (3, 32)], (TEAL[0], TEAL[0], TEAL[1]))
    p.stand(INDIGO, UMBER, 21, SILVER, 8, 8)
    p.part([(-8, 78), (7, 79), (7, 58), (12+w, 36), (-9+w*.5, 34), (-8, 56)], INDIGO)
    p.part([(-8, 60), (7, 58), (7, 53), (-8, 55)], ROSE)
    p.part([(3, 47), (14, 47), (15, 34), (2, 34)], KNIT)
    p.part([(6, 43), (11, 43), (11, 38), (6, 38)], ROSE, seam=False)
    p.locks(to, SILVER, (7, 14, 13+w, -20, 8, -2), (4, 12, 8+w, -24, 7, -2))
    p.shape(to, ((4, -12), (14+w, -11), (14+w, -14.5), (4, -15.5)), GOLD)
    vale_head(p, to)
    # The lute rides across the body with its neck toward the enemy.
    body, neck = p.ray((-4, 56), s.aim, 0, 34)
    p.limb(body, neck, 4, 3.2, UMBER)
    head = p.ray(neck, s.aim+28, 0, 7)[1]
    p.limb(neck, head, 5, 4, WOOD)
    p.disc(3, 53, 11.5, WOOD)
    p.disc(1, 54, 4, UMBER, seam=False)
    p.reach((-7, 74), s.off, INDIGO, skin, 7.5)
    hand = p.reach((3, 74), s.hand, INDIGO, skin, 8.5)
    if clip == "cast" and s.spark:
        p.star(hand[0], hand[1]+13, 7+6*s.spark)
        for a in (30, 150, 270):
            p.star(hand[0]+cos(radians(a))*17*s.spark, hand[1]+13+sin(radians(a))*15*s.spark, 4)
    elif clip == "attack" and s.spark:
        for i in range(int(s.spark)):
            p.arc(-14, 58, 20+i*11, 52, -52, ("6d64a8", "8de1cc", "f3e4f2"), 4.5)


SIZES = {"ira": 0.95, "neri": 0.82, "toma": 0.97, "vale": 0.95}
DRAW = {"ira": ira, "neri": neri, "toma": toma, "vale": vale}
# Resting guard for each person: hand, off hand and gear angle.
GUARD = {"ira": ((4, 48), (-17, 57), 38), "neri": ((-7, 52), (-13, 63), 74),
         "toma": ((-5, 52), (-19, 58), 4), "vale": ((2, 50), (-21, 66), 24)}


def stances(name, clip):
    hand, off, aim = GUARD[name]
    X = lambda **k: Stance(**{**dict(hand=hand, off=off, aim=aim), **k})
    if clip == "ready":
        return [X(drop=d, sway=w, blink=b, hand=(hand[0], hand[1]+h)) for d, w, b, h in
                ((5, 0, False, 0), (6.5, 1, False, 1), (7, 1.5, False, 1), (6, 0.5, False, 0))]
    if clip == "hurt":
        back = dict(hand=(hand[0]+6, hand[1]+4), off=(off[0]+8, off[1]+4), blink=True)
        return [X(lean=13, drop=4, slide=5, near=(15, 0, 2), far=(-9, 4, -2), sway=-4, aim=aim+18, **back),
                X(lean=9, drop=8, slide=6, near=(15, 0, 0), far=(-9, 0, 0), sway=-2, aim=aim+10, **back),
                X(lean=3, drop=7, slide=2, near=(13, 0, 0), far=(-11, 0, 0), sway=1)]
    if clip == "fallen":
        loose = dict(hand=(6, 44), off=(-12, 46), blink=True)
        return [X(lean=6, drop=14, slide=4, near=(15, 0, 3), far=(-8, 0, 0), sway=-2, **loose),
                X(lean=9, drop=23, slide=6, near=(17, 0, 4), far=(-6, 0, 0), sway=-3, aim=aim+20, **loose),
                X(lean=8, drop=16, slide=-34 if name == "toma" else -30, turn=46, near=(8, 2, 0), far=(-8, 3, 0), sway=-2, aim=aim+30, **loose),
                X(drop=4, slide={"toma": -59, "ira": -58}.get(name, -57), turn=88, near=(3, 0, 0), far=(-7, 0, 0), hand=(-9, 46), off=(-11, 58), aim=80, blink=True)]
    if name == "ira":
        if clip == "attack":
            return [X(lean=6, drop=8, hand=(17, 66), aim=112, sway=-2, slide=3), X(lean=9, drop=9, hand=(14, 84), aim=132, sway=-3, slide=4),
                    X(lean=-14, drop=11, slide=11, hand=(-19, 62), off=(-6, 50), aim=4, sway=5, spark=1, far=(-20, 0, 0), near=(15, 0, 4)),
                    X(lean=-13, drop=12, slide=11, hand=(-17, 46), off=(-6, 50), aim=-28, sway=4, far=(-20, 0, 0), near=(15, 0, 4)),
                    X(lean=-5, drop=8, slide=5, hand=(-4, 46), aim=10, sway=1), X(drop=6)]
        if clip == "cast":
            return [X(hand=(2, 56)), X(lean=2, hand=(15, 74), sway=1), X(lean=3, drop=6, hand=(17, 92), sway=-2, spark=1),
                    X(lean=3, drop=6, hand=(17, 91), sway=-1, spark=.5), X(hand=(3, 62))]
        return [X(drop=2, hand=(16, 86), aim=84, sway=w, near=(8, 0, 0), far=(-8, 0, 0), blink=b) for w, b in ((0, False), (1.5, False), (2, True), (1, False))]
    if name == "neri":
        if clip == "attack":
            return [X(lean=5, drop=8, hand=(3, 62), off=(1, 74), aim=104, sway=-2), X(lean=9, drop=9, slide=3, hand=(8, 68), off=(4, 80), aim=122, sway=-4),
                    X(lean=-13, drop=11, slide=15, hand=(-9, 56), off=(-20, 56), aim=2, sway=6, spark=1, far=(-19, 0, 0), near=(14, 0, 4)),
                    X(lean=-12, drop=12, slide=15, hand=(-8, 50), off=(-20, 48), aim=-10, sway=4, spark=.4, far=(-19, 0, 0), near=(14, 0, 4)),
                    X(lean=-4, drop=8, slide=7, aim=40, sway=1), X(drop=6)]
        if clip == "cast":
            return [X(drop=8, lean=-3, aim=80), X(drop=9, lean=-4, aim=88, sway=2, spark=.35), X(drop=1, lean=3, hand=(-14, 64), off=(-17, 76), aim=88, sway=-4, spark=1.1),
                    X(drop=2, lean=3, hand=(-14, 63), off=(-17, 75), aim=88, sway=-3, spark=.8), X(aim=84, sway=1)]
        return [X(drop=d, hand=(-16, 60), off=(-17, 74), aim=86, sway=w, near=(7, 0, 0), far=(-6, 0, 0), blink=b, spark=k) for d, w, b, k in ((2, 0, False, .2), (0, 2, False, .5), (0, 3, True, .5), (1, 1, False, .2))]
    if name == "toma":
        if clip == "attack":
            return [X(lean=1, drop=6, hand=(-15, 66), off=(-22, 70), spark=-1), X(lean=4, drop=7, hand=(5, 72), off=(-25, 72), aim=0, sway=-1, spark=-1),
                    X(lean=6, drop=7, hand=(13, 74), off=(-25, 72), aim=0, sway=-4, spark=1), X(lean=5, drop=7, hand=(12, 72), off=(-24, 71), aim=6, sway=-2),
                    X(lean=2, drop=6, hand=(4, 60), off=(-21, 64), sway=1), X(drop=6)]
        if clip == "cast":
            return [X(hand=(2, 56)), X(lean=2, hand=(15, 74), sway=1), X(lean=2, drop=7, hand=(17, 90), aim=0, sway=-2, spark=1),
                    X(lean=2, drop=7, hand=(17, 89), aim=0, sway=-1, spark=.5), X(hand=(3, 62))]
        return [X(drop=2, hand=(9, 52), off=(-27, 82), aim=22, sway=w, near=(8, 0, 0), far=(-8, 0, 0), blink=b) for w, b in ((0, False), (2, False), (3, True), (1, False))]
    if clip == "attack":
        return [X(lean=4, drop=7, hand=(4, 60), aim=30, sway=-1), X(lean=7, drop=8, hand=(9, 82), aim=36, sway=-3),
                X(lean=-8, drop=9, slide=4, hand=(0, 45), aim=12, sway=5, spark=2, far=(-17, 0, 0), near=(13, 0, 3)),
                X(lean=-7, drop=9, slide=4, hand=(2, 44), aim=12, sway=3, spark=3, far=(-17, 0, 0), near=(13, 0, 3)), X(lean=-2, drop=7, aim=18, sway=1), X(drop=6)]
    if clip == "cast":
        return [X(hand=(2, 60)), X(lean=2, hand=(14, 74), sway=1, spark=.3), X(lean=2, drop=5, hand=(17, 90), sway=-4, spark=1),
                X(lean=2, drop=5, hand=(17, 89), sway=-3, spark=.7), X(hand=(3, 64), sway=1)]
    # Vale plays the party out, rocking back with one heel lifted.
    return [X(lean=l, drop=d, hand=(1+h, 46+h), off=(-15, 78), aim=50, sway=w, near=(8, 0, 0), far=(-10, f, -2), blink=True)
            for l, d, w, h, f in ((4, 3, 0, 0, 0), (8, 2, 3, 6, 6), (10, 2, 4, 0, 9), (6, 3, 1, 6, 4))]


def frames(name):
    """Every exposure by clip, drawn once."""
    for clip in CLIPS:
        for stance in stances(name, clip):
            fighter = Fighter(stance, SIZES[name])
            DRAW[name](fighter, clip)
            rows = fighter.finish().rows
            # A tumbling body still rests its lowest point on the ground line.
            while not any(c != "." for c in rows[-1]):
                rows = [["."]*SIZE] + rows[:-1]
            yield clip, rows


def sources():
    assets = []
    for name in DRAW:
        runs, cells, places = [], [], {clip: 0 for clip in CLIPS}
        for clip, rows in frames(name):
            column, row = places[clip], list(CLIPS).index(clip)
            places[clip] += 1
            ox, oy = column*SIZE, row*SIZE
            cells.append(dict(rect=[ox, oy, SIZE, SIZE], pivot=[SIZE//2, SIZE], ms=CLIPS[clip]["ms"][column]))
            for y, line in enumerate(rows):
                x = 0
                while x < SIZE:
                    end = x
                    while end < SIZE and line[end] == line[x]:
                        end += 1
                    if line[x] != ".":
                        runs.append([ox+x, oy+y, end-x, 1, line[x] + "ff"])
                    x = end
        assets.append(dict(id=f"battle.{name}", kind="sprite", requires=[], size=[SIZE*COLUMNS, SIZE*len(CLIPS)],
                           frames=cells, source=runs))
    return dict(version=1, pack="battle-cast", revision=1, assets=assets,
                provenance=dict(origin="project-original", creator="Claude for Project Crystal",
                                rights="original character animation",
                                inventory="docs/knowledge/battle-actions.md#sources"))
