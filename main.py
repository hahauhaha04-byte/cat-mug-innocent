"""The Cat Clearly Did Not Knock Over That Mug.

Draws one square 1024x1024 PNG with nothing but the standard library:
a very innocent orange tabby sitting bolt upright beside a tipped-over
red mug, coffee still spreading, one incriminating paw print in it.
Rendered at 2x and box-downsampled for smooth edges.
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = 1024 * SS          # working canvas, downsampled to 1024
OUT = 1024

# palette (r, g, b)
CREAM_TOP = (253, 243, 222)
CREAM_BOT = (250, 222, 190)
TABLE = (196, 138, 92)
TABLE_DARK = (172, 116, 72)
SHADOW = (214, 178, 138)
FUR = (244, 150, 62)
FUR_DARK = (214, 108, 38)
FUR_LIGHT = (255, 205, 140)
CHEST = (255, 240, 216)
PINK = (250, 160, 165)
NOSE = (238, 110, 125)
INK = (52, 38, 34)
WHITE = (255, 255, 255)
MUG = (214, 48, 49)
MUG_DARK = (168, 32, 38)
MUG_LIGHT = (240, 96, 90)
COFFEE = (84, 46, 26)
COFFEE_LIGHT = (122, 74, 42)
HALO = (252, 209, 84)

buf = bytearray(W * W * 3)


_color_cache = {}


def put(x, y, color):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        packed = _color_cache.get(color)
        if packed is None:
            packed = _color_cache[color] = bytes(color)
        buf[i:i + 3] = packed


def s(v):
    return v * SS


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cx, cy, rx, ry = s(cx), s(cy), s(rx), s(ry)
    cosr, sinr = math.cos(rot), math.sin(rot)
    reach = int(max(rx, ry)) + 2
    for y in range(int(cy) - reach, int(cy) + reach + 1):
        for x in range(int(cx) - reach, int(cx) + reach + 1):
            dx, dy = x - cx, y - cy
            u = (dx * cosr + dy * sinr) / rx
            v = (-dx * sinr + dy * cosr) / ry
            if u * u + v * v <= 1.0:
                put(x, y, color)


def ring(cx, cy, rx, ry, thick, color, rot=0.0, a0=0.0, a1=math.tau):
    steps = max(24, int(max(rx, ry) * 2))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x = cx + rx * math.cos(a) * math.cos(rot) - ry * math.sin(a) * math.sin(rot)
        y = cy + rx * math.cos(a) * math.sin(rot) + ry * math.sin(a) * math.cos(rot)
        ellipse(x, y, thick, thick, color)


def polygon(points, color):
    pts = [(s(x), s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                put(x, y, color)


def line(x1, y1, x2, y2, thick, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick, thick, color)


def curve(points, thick, color):
    """Smooth thick polyline through points (Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for j in range(41):
            t = j / 40
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            ellipse(x, y, thick, thick, color)


def rounded_rect(x, y, w, h, r, color):
    polygon([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
             (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, color)


def background():
    for y in range(W):
        t = y / W
        color = tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                      for i in range(3))
        row = bytes(color) * W
        buf[y * W * 3:(y + 1) * W * 3] = row
    # soft sun disc behind the cat, like a halo of innocence
    ellipse(400, 400, 330, 330, (252, 231, 196))
    ellipse(400, 400, 300, 300, (253, 238, 210))
    # table
    polygon([(0, 740), (1024, 740), (1024, 1024), (0, 1024)], TABLE)
    polygon([(0, 740), (1024, 740), (1024, 762), (0, 762)], TABLE_DARK)
    for x in (90, 330, 590, 850):
        line(x, 800, x - 60, 1024, 3, TABLE_DARK)


def spill_and_mug():
    # spreading coffee puddle
    ellipse(800, 880, 215, 62, COFFEE)
    ellipse(660, 905, 150, 44, COFFEE)
    ellipse(905, 845, 120, 40, COFFEE)
    ellipse(560, 935, 90, 26, COFFEE)
    ellipse(790, 868, 150, 34, COFFEE_LIGHT)
    ellipse(690, 895, 80, 18, COFFEE_LIGHT)
    # drips
    for x, y, r in ((505, 905, 13), (960, 920, 16), (880, 955, 11), (620, 960, 9)):
        ellipse(x, y, r, r * 0.55, COFFEE)
    # incriminating paw print in the coffee
    ellipse(770, 922, 22, 16, CREAM_BOT)
    for dx, dy in ((-24, -20), (-8, -27), (9, -27), (24, -19)):
        ellipse(770 + dx, 922 + dy, 9, 11, CREAM_BOT)

    # tipped mug on its side, mouth facing left toward the cat
    # handle peeking up behind
    ring(918, 722, 56, 68, 16, MUG_DARK, rot=0.5, a0=-2.4, a1=0.9)
    # body: a lying cylinder
    polygon([(712, 682), (918, 716), (918, 848), (712, 864)], MUG)
    ellipse(918, 782, 36, 66, MUG_DARK)          # base
    ellipse(918, 782, 23, 50, MUG)               # base inset
    polygon([(728, 696), (902, 728), (902, 766), (728, 750)], MUG_LIGHT)
    # white stripe
    polygon([(798, 706), (840, 712), (840, 852), (798, 856)], WHITE)
    # open mouth with coffee still in it
    ellipse(714, 773, 44, 92, MUG_DARK)
    ellipse(714, 773, 33, 79, COFFEE)
    ellipse(707, 740, 17, 34, COFFEE_LIGHT)
    # steam: the coffee was fresh, the crime is recent
    curve([(760, 640), (735, 600), (765, 565), (745, 525)], 7, WHITE)
    curve([(845, 650), (820, 610), (850, 575), (830, 535)], 7, WHITE)
    # last drip leaving the lip
    ellipse(682, 866, 11, 17, COFFEE)


def cat():
    ellipse(400, 905, 250, 48, SHADOW)
    # sitting body: a dignified pear
    ellipse(400, 700, 205, 235, FUR)
    polygon([(215, 640), (585, 640), (640, 920), (160, 920)], FUR)
    ellipse(400, 905, 240, 55, FUR)
    ellipse(400, 745, 128, 175, CHEST)            # cream chest
    # haunches
    ellipse(225, 835, 88, 105, FUR)
    ellipse(575, 835, 88, 105, FUR)
    # body stripes
    for x, y, rot in ((228, 700, 0.5), (218, 770, 0.4),
                      (572, 700, -0.5), (582, 770, -0.4)):
        ellipse(x, y, 14, 42, FUR_DARK, rot=rot)
    # front legs, pressed neatly together like a choirboy
    rounded_rect(338, 720, 52, 185, 26, FUR)
    rounded_rect(410, 720, 52, 185, 26, FUR)
    ellipse(364, 912, 40, 24, FUR_LIGHT)          # paws
    ellipse(436, 912, 40, 24, FUR_LIGHT)
    for x in (350, 364, 378, 422, 436, 450):
        line(x, 900, x, 922, 3, FUR_DARK)
    # hind paws splayed at the sides
    ellipse(205, 918, 62, 30, FUR_LIGHT, rot=0.25)
    ellipse(595, 918, 62, 30, FUR_LIGHT, rot=-0.25)

    # tail curled around the front, tip suspiciously near the spill
    curve([(590, 860), (665, 905), (610, 955), (470, 965), (360, 950)],
          30, FUR)
    for x, y in ((640, 895), (585, 940), (490, 958)):
        ellipse(x, y, 13, 26, FUR_DARK, rot=0.7)
    ellipse(352, 948, 30, 24, FUR_LIGHT)          # tail tip

    # ears
    polygon([(255, 300), (285, 130), (390, 235)], FUR)
    polygon([(545, 300), (515, 130), (410, 235)], FUR)
    polygon([(282, 272), (298, 175), (362, 235)], PINK)
    polygon([(518, 272), (502, 175), (438, 235)], PINK)

    # head
    ellipse(400, 385, 215, 185, FUR)
    ellipse(400, 455, 150, 105, FUR_LIGHT)        # muzzle glow
    # forehead stripes
    for x, h in ((345, 52), (400, 64), (455, 52)):
        ellipse(x, 238, 13, h, FUR_DARK)
    # cheek stripes
    for x, y, rot in ((215, 420, 1.2), (228, 470, 1.0),
                      (585, 420, -1.2), (572, 470, -1.0)):
        ellipse(x, y, 12, 38, FUR_DARK, rot=rot)

    # enormous innocent eyes, staring straight at the viewer
    for cx in (322, 478):
        ellipse(cx, 385, 52, 62, WHITE)
        ellipse(cx, 392, 34, 46, (70, 140, 90))   # green iris
        ellipse(cx, 395, 19, 32, INK)             # pupil
        ellipse(cx - 13, 368, 13, 13, WHITE)      # sparkle
        ellipse(cx + 14, 415, 7, 7, WHITE)
        ring(cx, 385, 52, 62, 5, INK, a0=math.pi * 1.05, a1=math.pi * 1.95)
    # raised worried brows: who, me?
    curve([(272, 300), (322, 278), (372, 298)], 7, FUR_DARK)
    curve([(428, 298), (478, 278), (528, 300)], 7, FUR_DARK)

    # blush
    ellipse(262, 478, 34, 18, PINK)
    ellipse(538, 478, 34, 18, PINK)

    # nose and tiny w mouth
    polygon([(378, 462), (422, 462), (400, 488)], NOSE)
    curve([(400, 488), (400, 502), (378, 512), (362, 500)], 5, INK)
    curve([(400, 488), (400, 502), (422, 512), (438, 500)], 5, INK)

    # whiskers, perfectly still
    for x1, y1, x2, y2 in ((300, 470, 150, 445), (300, 492, 155, 500),
                           (305, 512, 180, 552), (500, 470, 650, 445),
                           (500, 492, 645, 500), (495, 512, 620, 552)):
        line(x1, y1, x2, y2, 4, WHITE)

    # halo, slightly tilted, definitely earned
    ring(400, 105, 95, 26, 11, HALO, rot=-0.08)


def sparkles():
    for cx, cy, r in ((120, 180, 22), (905, 240, 26), (845, 130, 16),
                      (150, 560, 15), (940, 520, 18)):
        polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
                 (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                 (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
                 (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], HALO)


def downsample():
    out = bytearray(OUT * OUT * 3)
    for y in range(OUT):
        for x in range(OUT):
            i = (y * OUT + x) * 3
            for c in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3 + c
                    for dx in range(SS):
                        total += buf[base + dx * 3]
                out[i + c] = total // (SS * SS)
    return out


def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    for y in range(OUT):
        raw.append(0)
        raw += pixels[y * OUT * 3:(y + 1) * OUT * 3]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    if len(png) > 1024 * 1024:
        raise ValueError("entry.png exceeds the 1 MiB limit")
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    background()
    spill_and_mug()
    cat()
    sparkles()
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(output_dir, exist_ok=True)
    write_png(os.path.join(output_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
