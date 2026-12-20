"""A02-S02 indexed field poses. Emit whole directional strips through A01-S03."""
from . import roster

TOWN = {
    "keeper": "274059 32667c 94d3bf 65627a dddaca f4bb8c be7256",
    "vendor": "643557 b74d55 f09f4d 4a2944 984253 bc724c 824339",
    "villager": "385139 649548 f7cc65 67472e c07732 f7c58b c37550",
}
DIRECTIONS = ("south", "west", "north", "east")
# Idle, blink, four walk exposures, planted quarter-turn lead and settle.
TIMES = (1440, 120, 80, 80, 80, 80, 60, 60)


def townsfolk(p, role):
    f, o = p.fill, p.oval
    if role == "keeper":
        o("a", 15, 10, 10, 5)
        f("m", 6, 9, 19, 4)
        f("g", 5, 12, 21, 2)
        p.stamp(13, 7, "..g.. .g*g. gg*gg .g*g. ..g..")
        f("H", 9, 20, 12, 3)
        p.stamp(11, 21, "HHHhhhHHH .HHHHHHH. ..HHHHH.. ...HHH...")
        f("g", 14, 27, 3, 4)
    elif role == "vendor":
        o("h", 15, 6, 5, 4)
        f("g", 11, 6, 9, 2)
        f("v", 6, 11, 19, 3)
        f("w", 11, 27, 10, 10)
        f("m", 12, 32, 8, 4)
        f("g", 14, 32, 3)
    else:
        o("v", 15, 10, 8, 6)
        f("m", 7, 10, 17, 2)
        f("l", 3, 13, 26, 2)
        f("g", 3, 12, 26)
        p.stamp(19, 8, "r.r .r. rgr")
        for i in range(11):
            f("l", 10+i, 25+i, 2)
        f("b", 18, 32, 6, 6)
        f("g", 19, 33, 4)


def rear(p, role, up):
    f = p.fill
    # Hide the face, visor and collar. Keep the identifying headgear and braids.
    hood = role in ("ranger", "lanternist")
    shade, light = ("a", "m") if hood else ("h", "H")
    if role == "warden":
        shade, light = "s", "S"
    p.oval(shade, 15, 17, 8, 6)
    f(shade, 8, 14, 15, 7)
    for x in (9, 13, 17):
        f(light, x, 15, 2, 3+(x-9)//4)
    f("a", 10, 22, 12, 3)
    f("v", 10, 22, 12)
    f("m", 10, 25, 12, 10)
    f("a", 18, 25, 4, 10)
    f("b", 10, 32, 12, 2)
    if up:
        f("a", 9, 25, 14, 14)
        f("m", 11, 26, 5, 12)
        f("g", 9, 37, 14)
        p.stamp(13, 27, "..gg.. .g**g. g*gg*g .g**g. ..gg..")
    else:
        p.stamp(12, 25, "bbbbbbbb bllllllb bggggggb bllggllb bllllllb bbbbbbbb")
    p.rows = [row[::-1] for row in p.rows]


def profile(p, role, up, swing, blink):
    f = p.fill
    # East-facing near arm, compressed shoulder and forward cheek. The far eye is hidden.
    for y in range(14, 23):
        f("h", 7, y, 14, 1)
    p.oval("u", 20, 18, 6, 5)
    f("t", 18, 15, 8, 6)
    f("t", 24, 18, 3, 2)
    f("h", 20, 14, 5)
    f("k", 22, 17, 3 if blink else 2, 1 if blink else 3)
    if not blink:
        f("*", 23, 17)
    hood = role in ("ranger", "lanternist")
    shade, light = ("a", "m") if hood else ("h", "H")
    if role == "warden":
        shade, light = "s", "S"
    f(shade, 8, 14, 10, 9)
    f(light, 9, 14, 3, 6)
    f(shade, 16, 13, 4, 4)
    if role == "spark":
        # Pull the rod forward to leave daylight between it and the face.
        for y in range(10, 27):
            p.rows[y][26:31] = ["."]*5
        f("b", 29, 12, 2, 28)
        f("g", 29, 12, 1, 27)
        f("g", 26, 28, 4, 2)
        p.stamp(27, 6 if up else 8, "..** .**g **g. gggg ..*g .gg.")
        if up:
            f("*", 27, 4, 1, 3)
            f("g", 30, 4, 1, 4)
    if role == "keeper":
        f("H", 18, 20, 8, 3)
    if role == "medic":
        f("h", 7, 18, 4, 10)
        f("g", 7, 26, 4)
    f("a", 10, 24, 10, 12)
    x = 13+swing
    p.oval("k", x, 30, 4, 5)
    p.oval("m", x, 29, 3, 4)
    f("v", x-2, 26, 4, 2)
    f("g" if up else "v", x-3, 31, 7, 2)
    f("u", x-2, 33, 5, 3)
    f("t", x-1, 33, 4, 2)


def stride(p, side, phase):
    # Draw the far leg first. Contact, passing, opposite contact, passing.
    # Both passing poses keep one flat sole, with the other boot lifted.
    for y in range(42, 47):
        p.rows[y][9:24] = ["."]*15
    for leg in (0, 1):
        t = (phase + 2*leg) % 4
        lift = (0, 0, 0, 3)[t] if side else (0, 1, 3, 0)[t]
        dx = (-5, 0, 5, -1)[t] if side else (-1, 0, 1, 0)[t]
        x = (12 if side else 9 + 8*leg) + dx
        for j in range(6-lift):
            hip = 12 if side else 9+8*leg
            pos = hip + (x-hip)*(j+1)//(6-lift)
            p.fill("b", pos, 41+j, 6)
        p.fill("l" if not side or leg else "a", x, 42-lift, 6, 3)
        p.fill("g" if leg else "s", x, 42-lift, 5)
        p.fill("b", x, 45-lift, 8 if side else 7, 2)
        p.fill("l", x+4, 45-lift, 3)


def pose(role, up, facing, index):
    p = roster.Grid()
    roster.body(p, role, up)
    side = facing in ("west", "east")
    phase = index-2
    walking = 0 <= phase < 4
    if side:
        # Replace the front shoulder with the nearer, swinging sleeve before
        # drawing the equipment. Leave the other arm visible beyond the chest.
        for y in range(23, 37):
            p.rows[y][3:10] = (["a"]*7 if up else ["."]*6+["a"])
    elif walking:
        # Alternate the free arm with the stepping leg. Held props keep their grip.
        for x, t in ((7, phase), (24, (phase+2)%4)):
            if t == 0:
                p.fill("v", x-2, 29, 5, 3)
                p.fill("t", x-1, 32, 3, 2)
            if t == 2:
                p.fill("m", x-2, 32, 5, 3)
                p.fill("t", x-1, 35, 3, 2)
    roster.face(p, role)
    if role in TOWN:
        townsfolk(p, role)
    else:
        roster.LOOKS[role](p, up)
    blink = index == 1
    if side:
        profile(p, role, up, (-3, 0, 3, 0)[phase] if walking else 0, blink)
    elif facing == "north":
        rear(p, role, up)
    elif blink:
        for x in (10, 18):
            p.fill("t", x, 16, 2, 3)
            p.fill("k", x, 18, 2)
    if walking:
        stride(p, side, phase)
    if blink or (walking and phase % 2 == 0) or index == 6:
        # Lower the upper body during weight transfer, never the floor contact.
        p.rows[2:38] = p.rows[1:37]
        p.rows[1] = ["."]*32
    if index in (6, 7):
        # Keep the feet planted and rotate the shoulder line into the new facing.
        for y in range(12, 33):
            row = p.rows[y]
            if index == 6:
                p.rows[y] = [".", "."] + row[1:30] + ["."]
            else:
                p.rows[y] = ["."] + row[2:31] + [".", "."]
    if facing == "west":
        p.rows = [row[::-1] for row in p.rows]
    for y, row in enumerate(p.rows):
        for x, c in enumerate(row):
            if c in (".", "k"):
                continue
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                if p.rows[y+dy][x+dx] == ".":
                    p.rows[y+dy][x+dx] = "k"
    return p


def sources():
    entries = []
    for role in [*roster.ROLES, *TOWN]:
        palette = TOWN[role] if role in TOWN else roster.ROLES[role][0]
        colors = dict(roster.COMMON, **dict(zip("amvhHtu", palette.split())))
        for tier in (("town",) if role in TOWN else ("base", "promoted")):
            frames, layers = [], []
            for row, facing in enumerate(DIRECTIONS):
                for column, ms in enumerate(TIMES):
                    image = pose(role, tier == "promoted", facing, column)
                    x, y = 32*column, 48*row
                    frames.append(dict(rect=[x, y, 32, 48], pivot=[16, 48], ms=ms))
                    for u, v, w, h, rgba in image.layers(colors):
                        layers.append([x+u, y+v, w, h, rgba])
            entries.append(dict(id=f"walk.{role}.{tier}", kind="sprite", requires=[],
                                size=[256, 192], frames=frames, source=layers))
    return dict(version=1, pack="lantern-walk", revision=1, assets=entries,
                provenance=dict(origin="project-original", creator="Codex for Project Crystal",
                                rights="original movement trial", inventory="docs/knowledge/field-motion.md#sources"))
