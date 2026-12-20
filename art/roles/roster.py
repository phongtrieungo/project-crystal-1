"""A02-S01 editable indexed pixel sources. Coordinates are on the 32×48 field grid."""
from itertools import groupby

# Keys: outline, boot, metal, bright metal, gold, glint, scarf, leather, white.
COMMON = dict(zip("kbsSg*rlw", "211d38 462c42 617695 b2d9de ffb747 fff9c8 b93446 a4593e fff1d7".split()))
# Per-role keys: cloth shadow, midtone, light, hair shade, hair light, skin, skin shadow.
# Anchors mark one occupied equipment pixel for the base and promotion respectively.
ROLES = {
    "warden": ("582942 b93446 ff7250 462c42 874238 e79459 b95743", (6, 33), (6, 33)),
    "spark": ("502359 a03676 fb6486 8c342b ff9940 ffd599 e88759", (26, 29), (26, 29)),
    "ranger": ("103d45 187565 81c756 613533 c46337 b96e4e 813d38", (5, 31), (5, 31)),
    "medic": ("265d69 46ac9d a3eac8 422c50 805077 ffc796 e28061", (25, 33), (25, 33)),
    "skiffhand": ("27366b 2865ac 65c6ea 38213b 724055 d78353 984639", (6, 30), (6, 30)),
    "lanternist": ("352657 6043a5 b08bf0 325273 7acdd1 f2b88b b45c55", (26, 31), (26, 31)),
}


class Grid:
    def __init__(self):
        self.rows = [["."] * 32 for _ in range(48)]

    def fill(self, c, x, y, width=1, height=1):
        if not (1 <= x <= 31-width and 1 <= y <= 47-height):
            raise ValueError((c, x, y, width, height))
        for row in self.rows[y:y+height]:
            row[x:x+width] = [c] * width

    def oval(self, c, x, y, rx, ry):
        for j in range(-ry, ry+1):
            i = rx
            while (2*i)**2 * ry**2 + (2*j)**2 * rx**2 > (2*rx+1)**2 * ry**2:
                i -= 1
            self.fill(c, x-i, y+j, i*2+1)

    def stamp(self, x, y, pattern):
        for j, row in enumerate(pattern.split()):
            for i, c in enumerate(row):
                if c != ".":
                    self.fill(c, x+i, y+j)

    def layers(self, colors):
        for y, row in enumerate(self.rows):
            x = 0
            for c, run in groupby(row):
                length = len(list(run))
                if c != ".":
                    yield [x, y, length, 1, colors[c]+"ff"]
                x += length


def body(p, role, up):
    f, o = p.fill, p.oval
    robe = role in ("medic", "lanternist")
    broad = role in ("warden", "skiffhand")
    if up:
        # Split mantle with a stitched hem.
        for dy in range(17):
            half = min(13, 7 + dy//2)
            f("a", 16-half, 24+dy, 2*half+1)
            f("g", 16-half, 24+dy)
            f("g", 16+half, 24+dy)
        f("k", 13, 38, 7, 3)
    for x in (9, 17):
        p.stamp(x, 37, """kaaaak kaaaak kbbbbl klgggl klllbl
                        klbbbl klbbbl lllbbbl bbbbbbb bbbbbbb""")
    f("k", 9, 22, 14, 15)
    for i in range(14):
        width = 6 + (i//3 if robe else i//6)
        f("a", 16-width, 24+i, width*2)
        f("m", 16-width, 24+i, width+2)
        f("v", 16-width, 24+i, 2)
    if robe:
        for i in range(4):
            f("a", 6-i//2, 38+i, 20+i)
            f("m", 7-i//2, 38+i, 10)
        f("g" if up else "v", 6, 40, 20)
        f("w", 14, 26, 4, 15)
        f("g", 15, 38, 2, 2)
    else:
        f("k", 9, 32, 14, 3)
        f("l", 9, 32, 14)
        f("g", 14, 32, 4, 3)
        f("*", 15, 32, 2)
        f("b", 15, 33, 2)
    for x in (7, 24):
        o("k", x, 30, 3, 5)
        o("a", x, 30, 2, 4)
        o("m", x-1, 29, 1, 3)
        f("g" if up else "v", x-2, 32, 5)
        f("u", x-1, 33, 3, 3)
        f("t", x-1, 33, 2, 2)
        if broad or up:
            o("k", x, 26, 4 if broad else 3, 3)
            o("s" if broad else "m", x, 26, 3, 2)
            f("S" if broad else "v", x-2, 24, 4)
            f("g" if up else "a", x-3, 27, 7)
    f("a", 10, 22, 12, 4)
    f("v", 10, 23, 11, 2)
    p.stamp(14, 24, ".gg. g**g .gg. .aa.")
    if up:
        p.stamp(14, 28, "g..g .gg. .**. .gg.")


def face(p, role):
    f, o = p.fill, p.oval
    o("h", 15, 16, 9, 8)
    o("u", 15, 17, 8, 6)
    o("t", 15, 17, 7, 5)
    for x in (10, 18):
        f("u", x-1, 19, 4)
        f("k", x, 16, 2, 3)
        f("*", x, 16)
        f("h", x-1, 14, 4)
    f("u", 14, 20, 2)
    f("h", 7, 12, 3, 6)
    f("h", 21, 12, 3, 6)
    f("H", 7, 13, 1, 3)
    if role != "warden":
        for i in range(4):
            f("h", 9+i, 10+i, 11-i*2, 2)
            f("H", 10+i, 10+i, 3)


def warden(p, up):
    f, o = p.fill, p.oval
    if up:
        p.stamp(9, 1, """......rrr... .r..rrvvrr.. rvr.rvvrrr.r
                         rrvrrvrrr.rv .rrvrvrrrvvr ..rrrvrrrvrr ...rrrrrrrr""")
    o("s", 15, 11, 10, 5)
    f("S", 8, 9, 6, 3)
    f("s", 6, 11, 19, 3)
    f("g" if up else "S", 6, 12, 19, 2)
    f("k", 6, 14, 19)
    for x in (6, 22):
        f("s", x, 14, 3, 8)
        f("S", x, 15, 1, 5)
    p.stamp(13, 6, ".ggg. .g*g. .g*g. .g*g. g***g .ggg. ..g.")
    f("s", 11, 26, 10, 6)
    p.stamp(12, 26, "SS....SS .SS..SS. ..SggS.. ...gg...")
    # Iron kite shield and short reed blade.
    f("S", 27, 14 if up else 21, 3, 17 if up else 10)
    f("*", 28, 14 if up else 21, 1, 16 if up else 9)
    f("g", 25, 30, 6, 2)
    f("k", 1, 26, 12, 11)
    for i in range(6):
        f("k", 1+i, 36+i, 12-2*i)
    for i in range(13):
        taper = max(0, i-8)
        f("g" if up else "S", 2+taper, 27+i, 10-2*taper)
        if taper < 3:
            f("a", 3+taper, 28+i, 8-2*taper)
    p.stamp(4, 29, "..vv.. .v**v. v*gg*v .vggv. ..gg.. ..gg..")
    if up:
        # Pearl steel cheek guards, bright breastplate and a white shield field.
        f("w", 11, 26, 10, 5)
        p.stamp(13, 26, "g....g .g..g. ..rr.. ..rr..")
        for x in (6, 22):
            f("*", x, 16, 2, 6)
        f("S", 3, 28, 8, 8)
        p.stamp(4, 28, "..rr.. .rvvr. rv**vr .rvvr. ..rr.. ..rr.. ..rr..")
        for x in (2, 6, 10):
            f("g", x, 24, 2, 3)
            f("*", x, 24)


def spark(p, up):
    f, o = p.fill, p.oval
    for x in (7, 22):
        o("h", x, 10, 5, 5)
        o("H", x-1, 9, 3, 3)
        f("g", x-2, 7, 4)
        f("*", x-2, 7, 2)
    f("g", 10, 10, 10)
    f("*", 14, 9, 2, 3)
    if up:
        p.stamp(11, 1, """....*.... ...*g*... ...*g*... g..ggg..g
                          gg.ggg.gg .gg***gg. .ggg*ggg. ..ggggg..""")
        for y in (25, 30, 35):
            p.stamp(1, y, "v... gvv. .g*v ..gv")
    f("b", 26, 18, 2, 23)
    f("g", 26, 20, 1, 20)
    p.stamp(23, 10 if up else 15, """.....** ....**g ...**g ..**g. .**gggg
                                     gggg**g ...**g ...*g ..*g .gg""")
    if up:
        f("g", 23, 18, 7)
        f("g", 29, 11, 1, 8)
        f("g", 23, 12, 1, 6)
        f("*", 29, 10, 2, 2)
    f("v", 25, 28, 4, 3)


def ranger(p, up):
    f = p.fill
    for i in range(9):
        f("a", 7+i, 13-i, 19-i, 2)
        f("m", 8+i, 12-i, 14-i, 2)
        f("v", 9+i, 12-i, 4)
    p.stamp(20, 2, ".....ggg ....g**g ...g**g ..g**g .g*g ggg")
    f("a", 10, 20, 11, 4)
    f("m", 10, 20, 9, 2)
    for i in range(11):
        f("l", 20-i, 25+i, 2, 1)
    for i in range(25):
        x = 1+(i-12)**2//23
        f("l", x, i+16, 2)
        f("g", x, i+16)
        f("S", 8, i+16)
    f("b", 2, 26, 2, 5)
    f("g", 3, 31, 6)
    if up:
        for i in range(5):
            f("v", 10+i*2, 12-i, 8)
            f("g", 11+i*2, 12-i, 2)
        f("v", 10, 20, 11, 2)
        for x, y in [(25, 11), (28, 8)]:
            f("l", x, y+3, 1, 17)
            p.stamp(x-1, y, "r.r rvr .v. .g.")
        for i in range(7):
            f("v", 24, 31+i, 7-i)
        p.stamp(2, 15, "**gg .g*g ..gg")


def medic(p, up):
    f, o = p.fill, p.oval
    for x in (6, 23):
        for i in range(4):
            o("h", x+i%2, 18+i*3, 2, 2)
            f("H", x+i%2-1, 17+i*3, 2)
        f("g", x-1, 29, 4)
    o("S", 15, 10, 11, 5)
    o("w", 14, 9, 10, 4)
    f("m", 6, 12, 19, 2)
    p.stamp(12, 6, "..rr.. rrvvrr .rvvr. ..rr..")
    if up:
        for x, y in [(5, 6), (9, 3), (15, 2), (21, 3), (25, 6)]:
            p.stamp(x-2, y-1, ".ww. w**w wggw .vw.")
        f("w", 11, 26, 9, 14)
        f("g", 14, 26, 2, 13)
        f("a", 12, 32, 7, 2)
        f("w", 1, 27, 4, 10)
        f("g", 1, 36, 4)
    p.stamp(21, 27, """...ll... ..SSSS.. ...SS... ..S**S.. .S*wwwS.
                       S*wwwwwS S*rrrrrS S*rvvrrS SrrrrrrS .SrrrSS. ..SSSS..""")
    if up:
        p.stamp(24, 20, "....vv .v.vmv .vvmm. ..mm.. ..m... ..m...")


def skiffhand(p, up):
    f, o = p.fill, p.oval
    f("v", 9, 23, 14, 2)
    for y in (26, 29, 36):
        f("w", 11, y, 10)
    f("r", 14, 24, 3, 6)
    if up:
        for i in range(7):
            f("a", 3+i, 6+i, 26-2*i)
            f("g", 4+i, 6+i, 24-2*i)
        o("a", 15, 8, 8, 5)
        f("m", 6, 11, 20, 2)
        p.stamp(13, 5, ".ggg. ..g.. ggggg ..g.. g.g.g .ggg.")
    else:
        o("m", 15, 10, 9, 4)
        f("v", 9, 8, 8, 2)
        f("w", 6, 12, 19, 2)
        p.stamp(24, 12, ".rr.. rvr.. .rvrr ..rrr ...rr")
    # A paddle, angled outward.
    for i in range(25):
        f("l", 3+i//5, 18+i, 2)
        f("g", 3+i//5, 18+i)
    f("u", 5, 29, 4, 3)
    p.stamp(1, 8, "lll.. lggl. lggl. lgggl lgggl lgggl lgggl lgggl .lggl .lll. ..l..")
    if up:
        p.stamp(24, 30, "gg.g.g. .ggggg. ..ggg.. ...g... g..g..g gg.g.gg .ggggg. ..ggg..")


def crescent(p):
    """Ceremonial veil and suspended beads, clear of the ground."""
    f = p.fill
    for i in range(10):
        for x in (2+i, 29-i):
            f("a", x, 5+i//2, 1, 2+i//2)
            f("g", x, 5+i//2)
    for x in (2, 29):
        f("g", x, 7, 1, 8)
        f("*", x-1, 14, 3, 3)
        f("g", x, 17, 1, 2)


def lanternist(p, up):
    f = p.fill
    for i in range(8):
        f("a", 6+i, 13-i, 19-2*i, 2)
        f("m", 7+i, 12-i, 16-2*i, 2)
        f("v", 8+i, 12-i, 2)
    for i in range(10):
        f("m", 6-i//4, 14+i, 3)
        f("v", 6-i//4, 14+i)
        f("a", 22+i//4, 14+i, 3)
    if up:
        crescent(p)
        p.stamp(11, 1, "..g...g.. .gg...gg. .gg.*.gg. ..gg*gg.. ...ggg... ....g....")
        for i in range(8):
            f("v", 4-i//3, 19+i, 3)
            f("v", 24+i//3, 19+i, 3)
    f("g", 14, 10, 3, 2)
    f("*", 15, 9, 1, 4)
    for i in range(10):
        f("v", 10+i//2, 26+i)
        f("g", 20-i//2, 26+i)
    f("g", 25, 25, 4)
    f("g", 27, 25, 1, 6)
    p.stamp(23, 29, "...gg... .gggggg. gggggggg b*gggg*b b******b b**ww**b b**ww**b b******b gggggggg ..bggb.. ...gg...")
    if up:
        f("*", 26, 40, 2, 4)
        f("g", 25, 42, 4, 2)


LOOKS = dict(warden=warden, spark=spark, ranger=ranger, medic=medic,
             skiffhand=skiffhand, lanternist=lanternist)


def sources():
    assets = []
    for role, (palette, _, _) in ROLES.items():
        colors = dict(COMMON, **dict(zip("amvhHtu", palette.split())))
        for tier in ("base", "promoted"):
            up = tier == "promoted"
            p = Grid()
            body(p, role, up)
            face(p, role)
            LOOKS[role](p, up)
            for y, row in enumerate(p.rows):
                for x, c in enumerate(row):
                    if c in (".", "k"):
                        continue
                    for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        if p.rows[y+dy][x+dx] == ".":
                            p.rows[y+dy][x+dx] = "k"
            assets.append(dict(id=f"role.{role}.{tier}", kind="sprite", requires=[],
                               size=[32, 48], frames=[dict(rect=[0, 0, 32, 48],
                                                          pivot=[16, 48], ms=200)],
                               source=list(p.layers(colors))))
    return dict(version=1, pack="lantern-roles", revision=1,
                provenance=dict(origin="project-original", creator="Codex for Project Crystal",
                                rights="original design trial only",
                                inventory="docs/knowledge/role-designs.md#sources"),
                assets=assets)
