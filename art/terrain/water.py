"""A03-S03 · original river delta, painted at 32 pixels per cell."""
from math import sin

WIDTH, HEIGHT = 512, 448
LANDING = (11, 9)


def grain(x, y):
    return ((x * 113 + y * 197 + x*y*47) ^ (x*23 + y*31)) % 251


def plank(x, y, width, length):
    """Pilings, rope rail and staggered boards in local coordinates."""
    if x < 0 or y < 0 or x >= width or y >= length:
        return None
    edge = min(y, length-y-1)
    post = abs((x+16) % 32-16)
    if post <= 3 and edge <= 7:
        return "392b3d" if post == 3 or edge in (0, 7) else ("ffdc88" if edge < 4 else "855039")
    if edge < 2:
        return None
    if edge in (2, 5) or x % 8 == 0:
        return "533448"
    if edge < 5 or x % 8 == 1:
        return "edb969"
    return "bc7045" if (x//8 + y//17) % 3 else "ce8c55"


def paint(x, y):
    # Alpha is a material mask, never a movement flag. Zero protects opaque props.
    mx, my = x-LANDING[0]*32-16, y-LANDING[1]*32-16
    diamond = abs(mx)+abs(my)
    if diamond <= 14:
        if diamond >= 11 or diamond < 5:
            return "211d38", 0
        return ("fff9c8" if my < 0 else "ffb747"), 0
    deck = plank(x-160, y-96, 193, 32) or plank(y-208, x-352, 113, 32)
    if deck:
        return deck, 0
    noise = grain(x, y)
    center = 256 + 10*sin(y/29)
    radius = 48 + 5*sin(y/15) + max(y-159, 0)**2/91
    coast = 270 + 11*sin(x/35) + 3*sin(x/9)
    bank = min(abs(x-center)-radius, coast-y) + 1.4*sin((x+y)/4)
    if bank >= 0:
        if bank < 2:
            return "a65f49", 0
        if bank < 24 + 4*sin((x-y)/13):
            return ("ffe4a1" if noise < 9 else "dcac72"), 0
        if bank < 29:
            return "6a8946", 0
        # A small, worn approach to the bridge and the pier.
        if abs(y-112+7*sin(x/24)) < 10 + noise%3 or (
                110 < y < 216 and abs(x-368+6*sin(y/17)) < 10 + noise%3):
            return ("d5a268" if noise < 18 else "e6bf7d"), 0
        tuft = grain(x//9, y//8)
        if tuft < 38 and y%8 in (4, 5, 6) and x%9 in (2, 5, 6):
            return ("bad65c" if y%8 == 4 else "52864d"), 0
        return ("a0bf53" if noise < 9 else "89ae51"), 0
    shadow = 113 <= y < 142 or (351 <= x < 389 and 224 <= y < 331)
    if shadow:
        return "195365", 64
    if bank > -3:
        return "fff1c5", 0
    if bank > -11:
        return "72d6c2", 128
    if y < 160:
        return ("37b1a2" if bank > -23 else "238b90"), 192
    if y < 271:
        return ("49bfae" if bank > -24 else "26859b"), 192
    depth = y-284 + 6*sin(x/22) + 4*sin(x/9)
    return ("36aeab" if depth < 22 else "26859b" if depth < 73 else "20577e"), 255


def delta():
    pixels = bytearray()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            rgb, mask = paint(x, y)
            pixels.extend(bytes.fromhex(rgb))
            pixels.append(mask)
    return bytes(pixels)


def currents():
    """Toroidal ripple and glint masks. Both wrap at the 32-pixel period."""
    pixels = bytearray(32*32*4)
    for n, (x, y, length) in enumerate(((1, 3, 9), (19, 8, 5), (8, 17, 6),
                                        (28, 24, 9), (16, 28, 3), (28, 14, 3))):
        for i in range(length):
            row = (y + int(i >= length//2)) % 32
            index = (32*row + (x+i) % 32)*4
            pixels[index:index+4] = bytes((255, 255 if n % 2 and i < 3 else 0, 0, 255))
    return bytes(pixels)
