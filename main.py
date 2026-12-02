#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — procedural kitten illustration.

Draws ONE picture of a tiny ginger kitten peeking out of a teacup,
reaching up toward a butterfly, using only the Python standard library.
No network, no external images, no fonts: every pixel is computed here
with a hand-rolled PNG writer (zlib + struct, both stdlib).

The program is fully deterministic: run it twice and /output/entry.png
is byte-identical both times.

Scene: warm cream room, soft morning light, a cream teacup with a coral
stripe on a saucer, and a wide-eyed ginger kitten inside it, paws over
the rim, gazing up at a little butterfly. Big eyes, soft shapes, warm
palette — cuteness that reads in the first second.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")


# ---------------------------------------------------------------- PNG writer
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(path, rgb, w, h):
    """Write an RGB bytearray as a PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = color
        for i in range(0, w * h * 3, 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i], self.px[i + 1], self.px[i + 2] = color
            else:
                a = alpha
                self.px[i] = int(self.px[i] * (1 - a) + color[0] * a)
                self.px[i + 1] = int(self.px[i + 1] * (1 - a) + color[1] * a)
                self.px[i + 2] = int(self.px[i + 2] * (1 - a) + color[2] * a)

    def vgrad(self, top, bottom):
        """Vertical gradient over the whole canvas."""
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(int(top[k] * (1 - t) + bottom[k] * t) for k in range(3))
            base = y * self.w * 3
            for x in range(self.w):
                i = base + x * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        x0 = max(0, int(cx - rx))
        x1 = min(self.w - 1, int(cx + rx) + 1)
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry) + 1)
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            xa = max(x0, int(cx - dx))
            xb = min(x1, int(cx + dx))
            for x in range(xa, xb + 1):
                self.set(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        y0 = max(0, int(y0))
        y1 = min(self.h - 1, int(y1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.set(x, y, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        """Scanline fill of a simple polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    t = (y - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.ceil(xs[k])))
                xb = min(self.w - 1, int(math.floor(xs[k + 1])))
                for x in range(xa, xb + 1):
                    self.set(x, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        self.circle(x0 + r, y0 + r, r, color, alpha)
        self.circle(x1 - r, y0 + r, r, color, alpha)
        self.circle(x0 + r, y1 - r, r, color, alpha)
        self.circle(x1 - r, y1 - r, r, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * 1.5))
        r = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        steps = max(4, int(abs(a1 - a0) * r))
        prev = None
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p


# ------------------------------------------------------------------ palette
CREAM_TOP = (255, 244, 224)
CREAM_BOT = (255, 222, 178)
HALO = (255, 232, 196)
TABLE = (238, 183, 128)
TABLE_DARK = (226, 164, 104)
CUP = (255, 251, 242)
CUP_SHADE = (243, 228, 205)
CORAL = (240, 120, 96)
CORAL_DARK = (214, 96, 74)
GINGER = (245, 165, 74)
GINGER_DARK = (226, 138, 44)
GINGER_LIGHT = (253, 214, 160)
CREAM_FUR = (255, 240, 214)
PINK = (247, 168, 184)
PINK_DARK = (232, 122, 138)
BROWN = (122, 74, 40)
INK = (58, 38, 28)
AMBER = (232, 134, 46)
WHITE = (255, 255, 255)
BUTTERFLY_A = (244, 140, 160)
BUTTERFLY_B = (178, 140, 220)
LEAF = (150, 196, 120)


def draw_background(cv):
    cv.vgrad(CREAM_TOP, CREAM_BOT)
    # Soft morning-light halo behind the kitten.
    cv.circle(512, 470, 340, HALO, alpha=0.55)
    cv.circle(512, 470, 300, HALO, alpha=0.45)
    # Sunbeams: two faint diagonal light bands.
    cv.polygon([(60, 0), (300, 0), (120, 1024), (0, 1024)], (255, 250, 225), alpha=0.18)
    cv.polygon([(420, 0), (560, 0), (420, 1024), (300, 1024)], (255, 250, 225), alpha=0.12)
    # Tabletop.
    cv.rect(0, 830, 1024, 1024, TABLE)
    cv.rect(0, 830, 1024, 842, TABLE_DARK)
    # A couple of soft floor dots / petals for warmth.
    cv.circle(150, 920, 10, CORAL, alpha=0.35)
    cv.circle(880, 950, 12, BUTTERFLY_B, alpha=0.30)
    cv.circle(920, 890, 7, CORAL, alpha=0.35)


def draw_butterfly(cv):
    # Little butterfly the kitten is gazing up at (upper right).
    bx, by = 770, 235
    # Wing flutter: two upper wings, two lower wings.
    cv.ellipse(bx - 42, by - 26, 46, 30, BUTTERFLY_A)
    cv.ellipse(bx + 42, by - 26, 46, 30, BUTTERFLY_A)
    cv.ellipse(bx - 32, by + 26, 30, 20, BUTTERFLY_B)
    cv.ellipse(bx + 32, by + 26, 30, 20, BUTTERFLY_B)
    # Wing spots.
    cv.circle(bx - 46, by - 28, 11, WHITE, alpha=0.85)
    cv.circle(bx + 46, by - 28, 11, WHITE, alpha=0.85)
    cv.circle(bx - 30, by + 26, 7, WHITE, alpha=0.7)
    cv.circle(bx + 30, by + 26, 7, WHITE, alpha=0.7)
    # Body + antennae.
    cv.ellipse(bx, by, 7, 26, INK)
    cv.arc(bx - 4, by - 22, 16, math.pi * 1.05, math.pi * 1.45, 3, INK)
    cv.arc(bx + 4, by - 22, 16, math.pi * 1.55, math.pi * 1.95, 3, INK)
    cv.circle(bx - 14, by - 36, 4, INK)
    cv.circle(bx + 14, by - 36, 4, INK)
    # Motion sparkles around it.
    cv.circle(bx - 105, by - 55, 5, CORAL, alpha=0.8)
    cv.circle(bx + 100, by + 60, 5, CORAL, alpha=0.8)
    cv.circle(bx + 115, by - 40, 4, BUTTERFLY_B, alpha=0.8)


def draw_saucer_and_cup(cv):
    # Saucer.
    cv.ellipse(512, 892, 268, 52, CUP_SHADE)
    cv.ellipse(512, 884, 268, 52, CUP)
    cv.ellipse(512, 884, 210, 38, CUP_SHADE, alpha=0.6)
    # Cup handle (right side): ring drawn as thick arc.
    cv.arc(724, 700, 62, -math.pi * 0.45, math.pi * 0.45, 26, CUP_SHADE)
    cv.arc(724, 700, 62, -math.pi * 0.45, math.pi * 0.45, 18, CUP)
    # Cup body: tapered sides, rounded bottom.
    cv.polygon([(308, 596), (716, 596), (676, 852), (348, 852)], CUP)
    cv.ellipse(512, 852, 164, 34, CUP)
    cv.ellipse(512, 596, 204, 46, CUP)
    # Soft shading on the cup's right side.
    cv.polygon([(640, 596), (716, 596), (676, 852), (612, 852)], CUP_SHADE, alpha=0.55)
    # Coral stripe + polka dots around the cup.
    cv.polygon([(316, 690), (708, 690), (700, 726), (324, 726)], CORAL)
    cv.circle(400, 708, 9, WHITE, alpha=0.9)
    cv.circle(512, 708, 9, WHITE, alpha=0.9)
    cv.circle(624, 708, 9, WHITE, alpha=0.9)
    cv.circle(452, 780, 8, CORAL, alpha=0.75)
    cv.circle(572, 780, 8, CORAL, alpha=0.75)
    # Rim highlight (drawn again after the kitten so the rim reads in front
    # of the chest but behind the paws).
    cv.ellipse(512, 596, 204, 46, CUP_SHADE, alpha=0.35)


def draw_tail(cv):
    # Ginger tail curling out of the cup on the left, with darker rings.
    pts = []
    for s in range(41):
        t = s / 40
        x = 330 - 58 * t - 26 * math.sin(t * math.pi * 0.9)
        y = 640 + 150 * t - 30 * math.sin(t * math.pi)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 34, GINGER)
    for k, tt in enumerate((0.25, 0.55, 0.85)):
        i = int(tt * (len(pts) - 1))
        cv.circle(pts[i][0], pts[i][1], 17, GINGER_DARK, alpha=0.85)
        cv.circle(pts[i][0], pts[i][1], 17, GINGER, alpha=0.0)  # keep ring edge soft
    cv.circle(pts[-1][0], pts[-1][1], 17, GINGER_LIGHT)


def draw_ear(cv, cx, cy, mirror):
    # Pointy ear standing up on its own side of the head: a tall triangle
    # with a pink inner triangle. Left ear tips up-left, right up-right.
    s = -1 if mirror else 1
    tip = (cx - 62 * s, cy - 165)
    outer = [(cx - 72 * s, cy - 30), (cx + 58 * s, cy - 58), tip]
    cv.polygon(outer, GINGER_DARK)
    inner = [(cx - 44 * s, cy - 42), (cx + 34 * s, cy - 58), (cx - 48 * s, cy - 128)]
    cv.polygon(inner, PINK)


def draw_eye(cv, cx, cy):
    # Huge round kitten eye: white rim, amber iris, tall pupil, sparkles.
    cv.ellipse(cx, cy, 46, 52, WHITE)
    cv.ellipse(cx, cy, 46, 52, INK, alpha=0.0)  # (kept for symmetry of layers)
    cv.circle(cx, cy + 2, 36, AMBER)
    cv.ellipse(cx, cy + 2, 13, 30, INK)
    cv.circle(cx - 13, cy - 14, 11, WHITE)
    cv.circle(cx + 12, cy + 14, 5, WHITE, alpha=0.9)
    # Upper lash line: a soft dark arc over the top of the eye.
    cv.arc(cx, cy - 2, 46, math.pi * 1.15, math.pi * 1.85, 5, INK, alpha=0.85)


def draw_kitten(cv):
    # Ears first (behind the head).
    draw_ear(cv, 400, 400, mirror=False)
    draw_ear(cv, 624, 400, mirror=True)
    # Head: big soft ginger circle, slightly squashed.
    cv.ellipse(512, 470, 178, 162, GINGER)
    # Forehead tuft + stripes.
    cv.polygon([(470, 322), (512, 288), (554, 322)], GINGER_LIGHT)
    cv.thick_line(452, 330, 470, 372, 7, GINGER_DARK, alpha=0.8)
    cv.thick_line(512, 322, 512, 366, 7, GINGER_DARK, alpha=0.8)
    cv.thick_line(572, 330, 554, 372, 7, GINGER_DARK, alpha=0.8)
    # Cheek fur: lighter side patches.
    cv.ellipse(392, 540, 52, 44, GINGER_LIGHT, alpha=0.8)
    cv.ellipse(632, 540, 52, 44, GINGER_LIGHT, alpha=0.8)
    # White muzzle + chest peeking above the cup rim.
    cv.ellipse(512, 560, 92, 62, CREAM_FUR)
    cv.ellipse(512, 612, 118, 52, CREAM_FUR)
    # Blush.
    cv.ellipse(420, 528, 30, 18, PINK, alpha=0.55)
    cv.ellipse(604, 528, 30, 18, PINK, alpha=0.55)
    # Eyes — big, round, looking up at the butterfly.
    draw_eye(cv, 444, 448)
    draw_eye(cv, 580, 448)
    # Tiny pink nose (little heart shape from two circles + triangle).
    cv.circle(500, 516, 12, PINK_DARK)
    cv.circle(524, 516, 12, PINK_DARK)
    cv.polygon([(490, 516), (534, 516), (512, 540)], PINK_DARK)
    cv.circle(512, 512, 5, WHITE, alpha=0.7)
    # Mouth: small "w" under the nose.
    cv.arc(496, 540, 16, math.pi * 0.15, math.pi * 0.85, 4, BROWN)
    cv.arc(528, 540, 16, math.pi * 0.15, math.pi * 0.85, 4, BROWN)
    # Whiskers.
    for (x0, y0, x1, y1) in (
        (430, 530, 330, 508), (430, 548, 332, 546), (430, 564, 338, 584),
        (594, 530, 694, 508), (594, 548, 692, 546), (594, 564, 686, 584),
    ):
        cv.thick_line(x0, y0, x1, y1, 3, WHITE, alpha=0.9)


def draw_paws(cv):
    # Two little paws draped over the cup rim, with toe beans.
    for cx in (398, 626):
        cv.ellipse(cx, 606, 62, 40, GINGER)
        cv.ellipse(cx, 606, 62, 40, GINGER_LIGHT, alpha=0.0)
        cv.ellipse(cx, 616, 46, 26, CREAM_FUR)
        # Toe lines.
        cv.thick_line(cx - 18, 596, cx - 18, 626, 3, GINGER_DARK, alpha=0.7)
        cv.thick_line(cx + 18, 596, cx + 18, 626, 3, GINGER_DARK, alpha=0.7)
        # Pink toe beans.
        cv.circle(cx - 20, 622, 6, PINK, alpha=0.9)
        cv.circle(cx + 20, 622, 6, PINK, alpha=0.9)


def draw_sparkles(cv):
    # A few tiny hearts + stars floating around the kitten.
    for (hx, hy, s) in ((250, 300, 14), (830, 420, 12), (180, 520, 10)):
        cv.circle(hx - s // 2, hy - s // 3, s // 2, CORAL, alpha=0.85)
        cv.circle(hx + s // 2, hy - s // 3, s // 2, CORAL, alpha=0.85)
        cv.polygon([(hx - s, hy - s // 4), (hx + s, hy - s // 4), (hx, hy + s)], CORAL, alpha=0.85)
    for (sx, sy) in ((300, 180), (700, 130), (880, 300), (150, 380)):
        cv.circle(sx, sy, 4, CORAL, alpha=0.7)
        cv.circle(sx, sy, 9, CORAL, alpha=0.25)


def main():
    cv = Canvas(W, H, CREAM_TOP)
    draw_background(cv)
    draw_butterfly(cv)
    draw_tail(cv)
    draw_saucer_and_cup(cv)
    draw_kitten(cv)
    draw_paws(cv)
    draw_sparkles(cv)
    n = write_png(OUT, cv.px, W, H)
    print(f"wrote {OUT}: {W}x{H}, {n} bytes")


if __name__ == "__main__":
    main()
