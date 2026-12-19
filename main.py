import math
import os
import struct
import zlib

# Night Shift Operator: a retro-futuristic mission patch, drawn with
# nothing but the standard library so the grader image needs no extras.
# One bold emblem that must read at sleeve-patch size: a robot operator
# silhouetted against a striped retro sun, inside a stitched cream ring,
# with crisp block lettering on a red ribbon. High contrast first:
# deep navy ground, cream ring, orange/red sun, teal eyes.

W = H = 1024
NAVY = (11, 16, 38)
INK = (16, 20, 43)
CREAM = (244, 233, 216)
ORANGE = (255, 122, 41)
RED = (230, 59, 46)
GOLD = (255, 197, 61)
TEAL = (46, 196, 182)
SKY = (27, 36, 79)

px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0 or not (0 <= y < H):
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def disc(cx, cy, r, c, clip=None):
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        x0, x1 = cx - dx, cx + dx
        if clip:
            ccx, ccy, cr = clip
            ddy = y - ccy
            if abs(ddy) > cr:
                continue
            cdx = math.sqrt(cr * cr - ddy * ddy)
            x0, x1 = max(x0, ccx - cdx), min(x1, ccx + cdx)
        span(y, x0, x1, c)


def ring(cx, cy, r0, r1, c):
    for y in range(int(cy - r1), int(cy + r1) + 1):
        dy = y - cy
        if abs(dy) > r1:
            continue
        dx1 = math.sqrt(r1 * r1 - dy * dy)
        if abs(dy) < r0:
            dx0 = math.sqrt(r0 * r0 - dy * dy)
            span(y, cx - dx1, cx - dx0, c)
            span(y, cx + dx0, cx + dx1, c)
        else:
            span(y, cx - dx1, cx + dx1, c)


def rect(x0, y0, x1, y1, c, clip=None):
    x0, x1 = round(x0), round(x1)
    for y in range(round(y0), round(y1) + 1):
        a, b = x0, x1
        if clip:
            ccx, ccy, cr = clip
            dy = y - ccy
            if abs(dy) > cr:
                continue
            dx = math.sqrt(cr * cr - dy * dy)
            a, b = max(a, ccx - dx), min(b, ccx + dx)
        span(y, a, b, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        disc(cx, cy, r, c)


def poly(pts, c, clip=None):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            if ay == by:
                continue
            if min(ay, by) <= y < max(ay, by):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            a, b = xs[i], xs[i + 1]
            if clip:
                ccx, ccy, cr = clip
                dy = y - ccy
                if abs(dy) > cr:
                    a = b = -1
                else:
                    dx = math.sqrt(cr * cr - dy * dy)
                    a, b = max(a, ccx - dx), min(b, ccx + dx)
            span(y, a, b, c)


def thick_line(ax, ay, bx, by, w, c, clip=None):
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy) or 1
    ux, uy = -dy / n * w / 2, dx / n * w / 2
    poly([(ax + ux, ay + uy), (bx + ux, by + uy),
          (bx - ux, by - uy), (ax - ux, ay - uy)], c, clip)
    disc(ax, ay, w / 2, c, clip)
    disc(bx, by, w / 2, c, clip)


# 5x7 block glyphs, rows top to bottom.
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    "-": "00000 00000 00000 01110 00000 00000 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(s, cx, y, scale, c, tracking=2):
    w = len(s) * (5 + tracking) * scale - tracking * scale
    x = cx - w / 2
    for ch in s:
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    rect(x + rx * scale, y + ry * scale,
                         x + (rx + 1) * scale - 1, y + (ry + 1) * scale - 1, c)
        x += (5 + tracking) * scale
    return w


def arc_text(s, cx, cy, radius, scale, c, center_angle, flip=False):
    # Block glyphs set along a circular arc, patch-style. Each glyph
    # pixel is a fat disc so neighbouring pixels merge into bold strokes.
    step = (5 + 2.2) * scale / radius
    start = center_angle - step * (len(s) - 1) / 2
    for i, ch in enumerate(s):
        a = start + i * step * (-1 if flip else 1)
        if flip:
            a = center_angle + step * (len(s) - 1) / 2 - i * step
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit != "1":
                    continue
                # Local glyph coords: u along arc, v radial (out is up).
                u = (rx - 2) * scale
                v = (3 - ry) * scale
                if flip:
                    u, v = -u, -v
                ang = a + u / radius
                rr = radius + v
                disc(cx + rr * math.cos(ang), cy + rr * math.sin(ang),
                     scale * 0.72, c)


def star(cx, cy, r, c):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], c)


CX = CY = 512
INNER = (CX, CY, 428)

# Ground and scattered stars (deterministic LCG, same every run).
rect(0, 0, W - 1, H - 1, NAVY)
seed = 20261217
for _ in range(240):
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    x = seed % W
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    y = seed % H
    r = 1 + (seed >> 8) % 3
    disc(x, y, r, (120, 135, 190))

# Patch body: cream merrowed ring, stitched dashes, navy field.
disc(CX, CY, 478, CREAM)
disc(CX, CY, 462, RED)
disc(CX, CY, 440, CREAM)
disc(CX, CY, 428, SKY)
for i in range(72):
    a = i * math.tau / 72
    x = CX + 451 * math.cos(a)
    y = CY + 451 * math.sin(a)
    disc(x, y, 4, INK)

# Banded night sky inside the field, screen-print style: deep at the
# crown, warming toward the horizon where the sun sits.
for i, c in enumerate([(19, 26, 62), (23, 32, 74), (27, 36, 79),
                       (34, 42, 88), (43, 46, 94), (54, 48, 96)]):
    rect(84, 84 + i * 74, 940, 84 + (i + 1) * 74, c, clip=INNER)
# Halftone dot fade in the upper corners.
for gy in range(130, 330, 26):
    for gx in range(130, 894, 26):
        d = math.hypot(gx - CX, gy - CY)
        if 330 < d < 420:
            disc(gx, gy, 3, (86, 100, 160), clip=INNER)

# Retro poster rays fanning from behind the head, low contrast so
# the emblem and lettering stay on top.
for i in range(24):
    if i % 2:
        continue
    a0 = i * math.tau / 24
    a1 = a0 + math.tau / 24
    poly([(512, 560),
          (512 + 460 * math.cos(a0), 560 + 460 * math.sin(a0)),
          (512 + 460 * math.cos(a1), 560 + 460 * math.sin(a1))],
         (40, 50, 102), clip=INNER)

# Striped retro sun behind the operator, clipped to the field.
bands = [GOLD, ORANGE, ORANGE, RED, RED, (178, 44, 66)]
for i, c in enumerate(bands):
    y0 = 300 + i * 62
    rect(CX - 330, y0, CX + 330, y0 + 44, c, clip=(CX, 560, 318))

# Orbit swoosh sweeping behind the operator, clipped to the field.
prev = None
for i in range(81):
    t = i / 80 * math.tau
    x = CX + 392 * math.cos(t)
    y = 560 + 150 * math.sin(t) - 60 * math.cos(t)
    if prev:
        thick_line(prev[0], prev[1], x, y, 7, TEAL, clip=INNER)
    prev = (x, y)
disc(884, 486, 13, GOLD, clip=INNER)
disc(140, 634, 10, CREAM, clip=INNER)

# Crescent moon upper left, ringed planet upper right. Both sit
# low and outboard, clear of the arc lettering's end letters.
prev = None
for i in range(33):
    t = 1.9 + i / 32 * 3.6
    x = 198 + 30 * math.cos(t)
    y = 472 + 30 * math.sin(t)
    if prev:
        thick_line(prev[0], prev[1], x, y, 22, GOLD, clip=INNER)
    prev = (x, y)
# Three gold service stars under the arc lettering, left and right.
for sx in (196, 828):
    star(sx, 512, 15, GOLD)
disc(832, 578, 20, TEAL, clip=INNER)
for t in range(-30, 31):
    x = 832 + t * 1.25
    y = 578 + t * 0.34
    disc(x, y, 5, CREAM, clip=INNER)
star(268, 452, 18, CREAM)
star(756, 452, 15, GOLD)
star(700, 180, 13, CREAM)
star(330, 168, 12, TEAL)

# City skyline silhouette along the base, windows lit for the shift,
# behind the operator so the emblem stays the focal point.
seed = 424242
bx = 108
while bx < 880:
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    bw = 44 + seed % 40
    bh = 54 + (seed >> 6) % 74
    rect(bx, 852 - bh, bx + bw, 852, (13, 18, 46), clip=INNER)
    for wy in range(852 - bh + 12, 838, 18):
        for wx in range(bx + 8, bx + bw - 6, 16):
            seed = (seed * 1103515245 + 12345) % (2 ** 31)
            if seed % 3:
                rect(wx, wy, wx + 6, wy + 8, GOLD, clip=INNER)
    bx += bw + 6

# The operator: ink silhouette, cream keyline, teal eyes.
# Shoulders and chest first, then the head over them.
poly([(330, 880), (400, 742), (624, 742), (694, 880)], INK, clip=INNER)
thick_line(400, 742, 330, 880, 10, CREAM, clip=INNER)
thick_line(624, 742, 694, 880, 10, CREAM, clip=INNER)
rect(478, 700, 546, 756, INK)
rrect(372, 400, 652, 712, 88, CREAM)
rrect(386, 414, 638, 698, 76, INK)
# Antenna and ear pods.
thick_line(512, 404, 512, 318, 14, CREAM)
disc(512, 302, 26, RED)
disc(512, 302, 12, GOLD)
disc(372, 556, 34, ORANGE)
disc(652, 556, 34, ORANGE)
disc(372, 556, 16, INK)
disc(652, 556, 16, INK)
# Face: lit screen panel, brow bar, glowing eyes, grille, bolts.
rrect(416, 462, 608, 688, 44, (18, 44, 66))
rect(430, 496, 594, 512, TEAL)
disc(460, 558, 43, CREAM)
disc(564, 558, 43, CREAM)
disc(460, 558, 26, TEAL)
disc(564, 558, 26, TEAL)
disc(460, 558, 11, INK)
disc(564, 558, 11, INK)
disc(450, 546, 8, CREAM)
disc(554, 546, 8, CREAM)
star(468, 572, 7, CREAM)
star(572, 572, 7, CREAM)
for i in range(5):
    x = 466 + i * 23
    rect(x, 626, x + 10, 664, CREAM)
disc(424, 646, 8, GOLD)
disc(600, 646, 8, GOLD)
# Headset: band over the crown, mic boom to the grille. The operator
# is on comms all night; this is the detail that sells the job.
prev = None
for i in range(41):
    t = math.pi + i / 40 * math.pi
    x = 512 + 168 * math.cos(t)
    y = 556 + 178 * math.sin(t)
    if prev:
        thick_line(prev[0], prev[1], x, y, 20, ORANGE)
    prev = (x, y)
thick_line(652, 580, 612, 652, 13, ORANGE)
disc(604, 660, 17, RED)
disc(604, 660, 8, CREAM)

# Signal waves radiating from the antenna ball.
for r in (44, 70, 96):
    prev = None
    for i in range(25):
        t = 2.35 + i / 24 * 1.58
        x = 512 + r * math.cos(t)
        y = 302 + r * math.sin(t)
        if prev:
            thick_line(prev[0], prev[1], x, y, 6, TEAL, clip=INNER)
        prev = (x, y)
    prev = None
    for i in range(25):
        t = -0.79 + i / 24 * 1.58
        x = 512 + r * math.cos(t)
        y = 302 + r * math.sin(t)
        if prev:
            thick_line(prev[0], prev[1], x, y, 6, TEAL, clip=INNER)
        prev = (x, y)

# Twin console monitors flanking the shoulders, charts glowing.
for mx, flip in ((196, 1), (716, -1)):
    rrect(mx, 668, mx + 112, 752, 12, CREAM, )
    rrect(mx + 9, 677, mx + 103, 743, 8, INK)
    pts = [(mx + 18, 728), (mx + 40, 706), (mx + 58, 718),
           (mx + 78, 692), (mx + 94, 700)]
    for a, b in zip(pts, pts[1:]):
        thick_line(a[0], a[1], b[0], b[1], 6, TEAL)
    rect(mx + 46, 752, mx + 66, 776, CREAM)
    rect(mx + 28, 776, mx + 84, 786, CREAM)

# Coffee mug on the console: night-shift fuel, steam curling.
rrect(636, 776, 690, 826, 10, GOLD)
ring(698, 801, 13, 22, GOLD)
for sx in (652, 672):
    prev = None
    for i in range(17):
        y = 762 - i * 3.4
        x = sx + 7 * math.sin(i / 16 * math.tau)
        if prev:
            thick_line(prev[0], prev[1], x, y, 5, CREAM)
        prev = (x, y)

# Wall clock stuck at 03:00, the heart of the shift.
disc(216, 592, 52, CREAM)
disc(216, 592, 43, INK)
for i in range(12):
    a = i * math.tau / 12
    disc(216 + 35 * math.cos(a), 592 + 35 * math.sin(a), 3, GOLD)
thick_line(216, 592, 216, 562, 8, CREAM)
thick_line(216, 592, 242, 592, 8, RED)
disc(216, 592, 7, GOLD)

# Chest gauge and rank stripes, lifted clear of the ribbon so
# nothing is sliced by it.
disc(512, 798, 30, CREAM, clip=INNER)
disc(512, 798, 22, INK, clip=INNER)
thick_line(512, 798, 528, 782, 7, TEAL, clip=INNER)
disc(512, 798, 5, GOLD, clip=INNER)
for i, c in enumerate((GOLD, ORANGE, RED)):
    rect(428, 766 + i * 24, 472, 778 + i * 24, c, clip=INNER)
    rect(552, 766 + i * 24, 596, 778 + i * 24, c, clip=INNER)
# Status lights under the gauge, clear of the ribbon: the
# console is alive at 03:00.
for i, c in enumerate((TEAL, GOLD, RED)):
    disc(488 + i * 24, 824, 6, c, clip=INNER)

# Lettering: mission name arced inside the ring on a tighter
# arc than before, whose end letters stay high and clear of
# the moon, the planet, and the stitched ring.
arc_text("NIGHT SHIFT OPERATOR", CX, CY, 372, 7.2, CREAM, -math.pi / 2)
# Chest name tag, the operator's call sign.
rrect(404, 748, 486, 774, 8, CREAM)
text("OP-03", 445, 753, 2.2, INK, tracking=1)
poly([(212, 838), (812, 838), (772, 962), (252, 962)], RED)
poly([(212, 838), (252, 962), (300, 962), (272, 838)], (178, 44, 66))
poly([(812, 838), (772, 962), (724, 962), (752, 838)], (178, 44, 66))
# Ribbon stitching and a shooting star over the field.
for x in range(292, 740, 26):
    disc(x, 848, 3, GOLD)
text("WE KEEP WATCH", CX, 856, 6, CREAM, tracking=1)
text("EST 03:00", CX, 916, 5, GOLD, tracking=6)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out, exist_ok=True)
size = write_png(os.path.join(out, "entry.png"))
assert 0 < size <= 1048576, size
