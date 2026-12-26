#!/usr/bin/env python3
"""Wordless Standoff: robot vacuum vs one stubborn sock.

Pure standard-library rasteriser (math, os, struct, zlib only), so it
runs in a plain python image with no third-party packages, no network
and no files read from the repository. The scene is drawn with opaque
span fills at twice the final size, box-downsampled for anti-aliasing,
and encoded as a 1024x1024 PNG written to /output/entry.png
(MAKEFUN_OUTPUT_DIR may redirect the directory for local testing).
No text, letters or numbers appear anywhere in the picture.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                 # supersampling factor
N = W * SS             # internal canvas is N x N
MAX_BYTES = 1024 * 1024


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """Opaque RGB canvas; all coordinates are in 1024-space."""

    def __init__(self, bg):
        self.buf = bytearray(bytes(bg) * (N * N))
        self._patterns = {}

    # -- low level -----------------------------------------------------
    def _span(self, y, x0, x1, col):
        """Fill internal pixels [x0, x1) on row y with colour col."""
        if y < 0 or y >= N:
            return
        x0 = max(0, x0)
        x1 = min(N, x1)
        if x1 <= x0:
            return
        key = (col, x1 - x0)
        pat = self._patterns.get(key)
        if pat is None:
            pat = bytes(col) * (x1 - x0)
            if len(self._patterns) < 4096:
                self._patterns[key] = pat
        start = (y * N + x0) * 3
        self.buf[start:start + len(pat)] = pat

    # -- primitives ----------------------------------------------------
    def rect(self, x0, y0, x1, y1, col):
        ya, yb = int(round(y0 * SS)), int(round(y1 * SS))
        xa, xb = int(round(x0 * SS)), int(round(x1 * SS))
        for y in range(ya, yb):
            self._span(y, xa, xb, col)

    def ellipse(self, cx, cy, rx, ry, col):
        ya = int(math.ceil((cy - ry) * SS))
        yb = int(math.floor((cy + ry) * SS))
        for y in range(ya, yb + 1):
            dy = ((y + 0.5) / SS - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._span(y, int(round((cx - dx) * SS)),
                       int(round((cx + dx) * SS)), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def poly(self, pts, col):
        """Scanline polygon fill (even-odd), points in 1024-space."""
        sp = [(x * SS, y * SS) for x, y in pts]
        ya = max(0, int(math.floor(min(p[1] for p in sp))))
        yb = min(N - 1, int(math.ceil(max(p[1] for p in sp))))
        edges = []
        for i in range(len(sp)):
            x0, y0 = sp[i]
            x1, y1 = sp[(i + 1) % len(sp)]
            if y0 != y1:
                edges.append((x0, y0, x1, y1))
        for y in range(ya, yb + 1):
            yc = y + 0.5
            xs = []
            for x0, y0, x1, y1 in edges:
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(round(xs[i])), int(round(xs[i + 1])), col)

    def ellipse_poly(self, cx, cy, rx, ry, col, angle=0.0, steps=56):
        """Ellipse as a polygon, optionally rotated (degrees)."""
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(steps):
            t = 2.0 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.poly(pts, col)

    def rrect(self, x0, y0, x1, y1, rad, col):
        rad = min(rad, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
        pts = []
        for cx, cy, a0 in ((x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0),
                           (x0 + rad, y1 - rad, 90), (x0 + rad, y0 + rad, 180)):
            for i in range(7):
                t = math.radians(a0 + i * 15)
                pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
        self.poly(pts, col)

    def line(self, pts, col, width=4):
        """Thick polyline with round joints and caps."""
        r = width / 2.0
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / length * r, dx / length * r
            self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                       (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col)
        for x, y in pts:
            self.circle(x, y, r, col)

    def arc(self, cx, cy, rx, ry, a0, a1, col, width=4):
        """Elliptical arc; angles in degrees, 0 = east, clockwise."""
        steps = max(8, int(abs(a1 - a0) / 4))
        pts = []
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.line(pts, col, width)

    def sector(self, cx, cy, rx, ry, a0, a1, col):
        steps = max(8, int(abs(a1 - a0) / 4))
        pts = [(cx, cy)]
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.poly(pts, col)


def rot(pts, cx, cy, angle):
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa,
             cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


# ----------------------------------------------------------------------
# Shared props
# ----------------------------------------------------------------------
def cowboy_hat(c, cx, cy, w, angle, crown, band):
    """Cowboy hat, brim width w, tilted by angle degrees."""
    h = w * 0.5
    # curled brim: flat side tips swept up, then the main brim
    c.ellipse_poly(cx, cy, w / 2, h * 0.32, lerp(crown, (0, 0, 0), 0.16),
                   angle=angle)
    for side in (-1, 1):
        tip = rot([(cx + side * w * 0.44, cy - h * 0.10)], cx, cy, angle)[0]
        c.ellipse_poly(tip[0], tip[1], w * 0.13, h * 0.17, crown,
                       angle=angle + side * 34)
    c.ellipse_poly(cx, cy, w * 0.40, h * 0.26,
                   lerp(crown, (255, 232, 196), 0.20), angle=angle)
    # low crown with a pinched, dented top (not a top hat)
    crown_pts = [(cx - w * 0.27, cy + 2), (cx - w * 0.22, cy - h * 0.72),
                 (cx - w * 0.13, cy - h * 0.86), (cx, cy - h * 0.74),
                 (cx + w * 0.13, cy - h * 0.86), (cx + w * 0.22, cy - h * 0.72),
                 (cx + w * 0.27, cy + 2)]
    c.poly(rot(crown_pts, cx, cy, angle), crown)
    shade = [(cx + w * 0.10, cy - h * 0.80), (cx + w * 0.22, cy - h * 0.72),
             (cx + w * 0.27, cy + 2), (cx + w * 0.12, cy + 2)]
    c.poly(rot(shade, cx, cy, angle), lerp(crown, (0, 0, 0), 0.14))
    # band and a plain round badge (no lettering)
    band_pts = [(cx - w * 0.255, cy - h * 0.20), (cx + w * 0.255, cy - h * 0.20),
                (cx + w * 0.26, cy + 2), (cx - w * 0.26, cy + 2)]
    c.poly(rot(band_pts, cx, cy, angle), band)
    badge = rot([(cx, cy - h * 0.09)], cx, cy, angle)[0]
    c.circle(badge[0], badge[1], w * 0.055, (250, 206, 110))
    c.circle(badge[0], badge[1], w * 0.028, (196, 140, 52))


def dust_puff(c, cx, cy, r, col=(240, 226, 202)):
    for dx, dy, rr in ((0, 0, r), (-r * 0.72, r * 0.28, r * 0.68),
                       (r * 0.72, r * 0.22, r * 0.72),
                       (-r * 0.30, -r * 0.42, r * 0.58),
                       (r * 0.36, -r * 0.36, r * 0.52)):
        c.circle(cx + dx, cy + dy, rr, col)


def sweat_drop(c, cx, cy, s=16):
    c.poly([(cx, cy - s), (cx + s * 0.62, cy + s * 0.55),
            (cx - s * 0.62, cy + s * 0.55)], (140, 206, 240))
    c.circle(cx, cy + s * 0.42, s * 0.58, (140, 206, 240))
    c.circle(cx - s * 0.2, cy + s * 0.3, s * 0.18, (228, 246, 255))


def star_spark(c, cx, cy, r, col=(255, 214, 90)):
    pts = []
    for i in range(8):
        t = math.radians(i * 45 - 90)
        rr = r if i % 2 == 0 else r * 0.34
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    c.poly(pts, col)
    c.circle(cx, cy, r * 0.16, (255, 244, 200))


# ----------------------------------------------------------------------
# Room: warm living room at high noon
# ----------------------------------------------------------------------
def draw_room(c):
    top, bottom = (248, 226, 186), (233, 186, 132)
    for y in range(0, 600, 6):
        c.rect(0, y, W, y + 6, lerp(top, bottom, y / 600))
    for x in range(40, W, 92):                      # wallpaper stripes
        c.rect(x, 0, x + 24, 600, (250, 232, 196))
    c.rect(0, 566, W, 604, (250, 238, 216))         # baseboard
    c.rect(0, 566, W, 574, (214, 176, 130))
    c.line([(0, 604), (W, 604)], (150, 100, 60), 3)

    # wooden floor
    for i, y in enumerate(range(604, H, 52)):
        c.rect(0, y, W, y + 52,
               lerp((170, 108, 62), (126, 72, 38), (y - 604) / 420))
        c.line([(0, y), (W, y)], (96, 54, 28), 3)
        for x in range((i % 2) * 170, W, 340):
            c.line([(x, y), (x, y + 52)], (112, 66, 34), 3)

    # window, upper left, blazing noon sun
    c.rrect(56, 56, 316, 356, 14, (146, 96, 54))
    for y in range(76, 336, 6):
        c.rect(76, y, 296, y + 6,
               lerp((255, 238, 176), (255, 198, 98), (y - 76) / 260))
    c.circle(226, 146, 64, (255, 244, 192))
    c.circle(226, 146, 46, (255, 252, 228))
    c.poly([(76, 336), (76, 292), (140, 292), (140, 268), (196, 268),
            (196, 306), (252, 306), (252, 282), (296, 282), (296, 336)],
           (232, 162, 96))
    c.line([(186, 76), (186, 336)], (146, 96, 54), 9)
    c.line([(76, 206), (296, 206)], (146, 96, 54), 9)
    for x0, flip in ((56, 1), (316, -1)):           # curtains
        for i in range(4):
            xx = x0 + flip * i * 13
            c.poly([(xx, 48), (xx + flip * 30, 48), (xx + flip * 18, 372),
                    (xx - flip * 4, 372)],
                   (176, 74, 62) if i % 2 else (198, 94, 76))
    c.line([(40, 48), (332, 48)], (120, 76, 42), 8)

    # wall clock, both hands straight up: high noon, ticks only
    cx, cy, r = 512, 148, 74
    c.circle(cx + 6, cy + 9, r, (206, 162, 112))
    c.circle(cx, cy, r, (120, 74, 40))
    c.circle(cx, cy, r - 10, (255, 248, 230))
    for i in range(12):
        t = math.radians(i * 30)
        big = i % 3 == 0
        r1 = r - (30 if big else 24)
        c.line([(cx + r1 * math.sin(t), cy - r1 * math.cos(t)),
                (cx + (r - 16) * math.sin(t), cy - (r - 16) * math.cos(t))],
               (90, 58, 34), 6 if big else 3)
    c.line([(cx, cy), (cx, cy - 44)], (60, 38, 24), 10)
    c.line([(cx, cy), (cx, cy - 58)], (60, 38, 24), 6)
    c.circle(cx, cy, 8, (176, 74, 62))

    # framed desert picture, right wall (pure shapes)
    c.rrect(724, 84, 956, 268, 8, (120, 74, 40))
    c.rect(740, 100, 940, 252, (250, 206, 140))
    c.circle(880, 148, 26, (255, 240, 190))
    c.poly([(740, 252), (800, 178), (856, 252)], (196, 116, 70))
    c.poly([(820, 252), (884, 196), (940, 252)], (172, 92, 58))
    c.rrect(764, 196, 782, 240, 9, (74, 130, 84))
    c.rrect(748, 208, 766, 224, 8, (74, 130, 84))
    c.rrect(780, 202, 796, 220, 8, (74, 130, 84))


def draw_furniture(c):
    # sofa across the back, low so the rivals own the frame
    c.rrect(120, 452, 904, 640, 42, (44, 104, 110))
    c.rrect(120, 452, 904, 540, 42, (56, 124, 130))
    for x in (196, 408, 620):
        c.rrect(x, 486, x + 168, 566, 26, (66, 138, 142))
    c.rrect(168, 500, 252, 584, 20, (226, 158, 74))
    c.rrect(772, 500, 856, 584, 20, (196, 92, 74))
    c.circle(210, 542, 10, (176, 116, 48))
    c.circle(814, 542, 10, (160, 70, 56))
    c.rrect(92, 508, 196, 648, 34, (40, 96, 102))
    c.rrect(828, 508, 932, 648, 34, (40, 96, 102))
    c.rect(150, 640, 176, 668, (90, 56, 32))
    c.rect(848, 640, 874, 668, (90, 56, 32))

    # floor lamp, left
    c.line([(66, 640), (66, 400)], (110, 72, 40), 9)
    c.ellipse(66, 644, 38, 12, (110, 72, 40))
    c.poly([(24, 404), (108, 404), (88, 322), (44, 322)], (250, 206, 130))
    c.ellipse(66, 404, 42, 12, (255, 226, 160))

    # potted cactus, right, for the western mood
    c.poly([(936, 640), (1004, 640), (992, 566), (948, 566)], (186, 96, 60))
    c.rect(940, 552, 1000, 574, (206, 116, 72))
    c.rrect(954, 408, 986, 560, 16, (66, 140, 86))
    c.rrect(920, 452, 952, 486, 14, (66, 140, 86))
    c.rrect(920, 420, 944, 470, 12, (74, 152, 94))
    c.rrect(988, 470, 1016, 500, 13, (66, 140, 86))
    c.rrect(994, 436, 1016, 486, 11, (74, 152, 94))
    for x, y in ((962, 440), (978, 478), (962, 516), (932, 442), (1004, 462)):
        c.circle(x, y, 4, (240, 248, 220))
    c.circle(970, 400, 12, (240, 130, 150))
    c.circle(970, 400, 5, (255, 214, 110))


# ----------------------------------------------------------------------
# The rug: the arena
# ----------------------------------------------------------------------
def draw_rug(c):
    cx, cy = 512, 792
    c.ellipse(cx, cy + 14, 478, 208, (96, 56, 30))
    for rx, ry, col in ((472, 214, (122, 44, 44)), (452, 200, (226, 196, 150)),
                        (434, 188, (166, 58, 52)), (398, 166, (44, 104, 110)),
                        (382, 156, (190, 72, 58)), (330, 128, (178, 66, 54))):
        c.ellipse(cx, cy, rx, ry, col)
    for i in range(28):                             # diamonds on teal band
        t = math.radians(i * 360 / 28)
        x, y = cx + 390 * math.cos(t), cy + 161 * math.sin(t)
        c.poly([(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)],
               (240, 214, 160))
    for row, yy in enumerate(range(-96, 110, 48)):  # inner field pattern
        for xx in range(-300, 320, 76):
            x = cx + xx + (38 if row % 2 else 0)
            y = cy + yy
            if ((x - cx) / 322) ** 2 + ((y - cy) / 122) ** 2 < 0.92:
                s = 13
                c.poly([(x, y - 8), (x + s, y), (x, y + 8), (x - s, y)],
                       (196, 96, 78))
    for x in range(96, 940, 26):                    # front fringe
        t = (x - cx) / 472
        if abs(t) < 0.98:
            y = cy + 214 * math.sqrt(1 - t * t)
            c.line([(x, y - 4), (x - 4, y + 26)], (238, 220, 182), 5)
    for i in range(40):                             # scuffed duel circle
        a0, a1 = math.radians(i * 9), math.radians(i * 9 + 5.5)
        c.line([(cx + 356 * math.cos(a0), cy + 138 * math.sin(a0)),
                (cx + 356 * math.cos(a1), cy + 138 * math.sin(a1))],
               (250, 228, 186), 6)


# ----------------------------------------------------------------------
# Rival one: the robot vacuum, gunslinger of the rug
# ----------------------------------------------------------------------
def draw_vacuum(c):
    cx, cy = 318, 736
    # long dramatic shadow raking toward the viewer, kept on the rug
    c.poly([(cx - 150, cy + 74), (cx + 150, cy + 74), (cx + 236, cy + 208),
            (cx - 12, cy + 218)], (158, 76, 56))
    c.ellipse(cx + 2, cy + 90, 198, 38, (116, 48, 38))
    dust_puff(c, cx - 212, cy + 66, 34)
    dust_puff(c, cx - 262, cy + 84, 26, (232, 216, 192))
    dust_puff(c, cx - 168, cy + 92, 24, (236, 220, 196))

    # round body in three-quarter view
    c.ellipse(cx, cy + 4, 196, 100, (38, 44, 54))
    c.ellipse(cx, cy - 12, 196, 100, (52, 62, 76))
    c.ellipse(cx, cy - 29, 184, 95, (236, 240, 244))
    c.arc(cx, cy - 29, 184, 95, 0, 360, (120, 132, 146), 4)
    c.ellipse(cx - 45, cy - 85, 105, 33, (252, 253, 254))
    c.arc(cx, cy - 6, 190, 98, 18, 162, (244, 130, 44), 13)     # rim stripe
    c.arc(cx, cy + 4, 188, 92, -42, 54, (30, 36, 46), 26)       # bumper
    c.arc(cx, cy + 4, 196, 100, -42, 54, (244, 130, 44), 7)
    for ang in (-24, -6, 12, 30):                               # sensors
        t = math.radians(ang)
        x, y = cx + 178 * math.cos(t), cy + 4 + 92 * math.sin(t)
        c.circle(x, y, 7, (120, 220, 240))
        c.circle(x - 2, y - 2, 2.5, (255, 255, 255))

    # lidar turret wearing the tilted cowboy hat
    tx, ty = cx - 58, cy - 108
    c.ellipse(tx, ty + 7, 56, 23, (52, 62, 76))
    c.rrect(tx - 50, ty - 44, tx + 50, ty + 8, 16, (66, 78, 94))
    c.rect(tx - 50, ty - 30, tx + 50, ty - 16, (244, 130, 44))
    c.circle(tx + 30, ty - 23, 7, (255, 90, 70))
    cowboy_hat(c, tx + 2, ty - 38, 224, -9, (150, 98, 54), (120, 44, 44))

    for dx, col in ((66, (244, 130, 44)), (104, (120, 220, 240))):
        c.ellipse(cx + dx, cy - 79, 17, 13, col)
        c.arc(cx + dx, cy - 79, 17, 13, 0, 360, (120, 132, 146), 3)
    # dust-bin window with a captured dust bunny inside
    c.rrect(cx - 150, cy - 66, cx - 58, cy - 18, 14, (196, 220, 232))
    c.circle(cx - 112, cy - 40, 17, (150, 146, 150))
    c.circle(cx - 94, cy - 34, 13, (168, 162, 166))
    c.circle(cx - 118, cy - 44, 3.5, (40, 36, 40))
    c.circle(cx - 102, cy - 44, 3.5, (40, 36, 40))

    # face: narrowed gunslinger glare aimed at the sock
    fx, fy = cx + 96, cy - 30
    for dx in (-44, 30):
        c.ellipse(fx + dx, fy, 30, 26, (255, 255, 255))
        c.arc(fx + dx, fy, 30, 26, 0, 360, (38, 44, 54), 5)
        c.circle(fx + dx + 15, fy + 3, 13, (30, 30, 36))
        c.circle(fx + dx + 19, fy - 2, 4.5, (255, 255, 255))
    c.line([(fx - 78, fy - 44), (fx - 14, fy - 20)], (30, 30, 36), 13)
    c.line([(fx + 66, fy - 46), (fx + 4, fy - 20)], (30, 30, 36), 13)
    c.rrect(fx - 52, fy + 40, fx + 58, fy + 76, 14, (38, 44, 54))  # grille
    for i in range(5):
        x = fx - 40 + i * 22
        c.line([(x, fy + 44), (x, fy + 72)], (210, 220, 228), 5)
    c.line([(fx - 50, fy + 58), (fx + 56, fy + 58)], (210, 220, 228), 5)

    # side brush drawn like a gunslinger's hand, fingers fanned at the sock
    bx, by = cx + 188, cy + 62
    c.ellipse(bx + 22, by + 6, 72, 38, (248, 224, 172))
    for i in range(9):
        t = math.radians(-64 + i * 17)
        reach = 96 if i in (3, 4) else 82     # longest bristles point right
        x1, y1 = bx + reach * math.cos(t), by + 52 * math.sin(t) + 10
        c.line([(bx, by), (x1, y1)], (244, 150, 44), 11)
        c.line([(bx, by), (x1, y1)], (255, 205, 105), 5)
        c.circle(x1, y1, 7, (255, 214, 120))
    c.circle(bx, by, 20, (244, 130, 44))
    c.arc(bx, by, 20, 20, 0, 360, (160, 76, 24), 5)
    c.circle(bx, by, 8, (255, 226, 170))
    for rr, a0, a1 in ((104, -52, 26), (124, -40, 14)):
        c.arc(bx, by, rr, rr * 0.62, a0, a1, (255, 240, 210), 6)
    dust_puff(c, bx + 96, by + 26, 22)
    dust_puff(c, bx + 140, by + 44, 16, (236, 220, 196))

    # wheels braced for the charge
    for wx in (cx - 97, cx + 119):
        c.ellipse(wx, cy + 100, 31, 22, (26, 28, 34))
        c.ellipse(wx, cy + 100, 15, 12, (90, 100, 114))

    for dx, dy in ((-196, -60), (-208, -6), (150, -118)):  # rage tremble
        c.line([(cx + dx, cy + dy), (cx + dx - 22, cy + dy - 14)],
               (90, 58, 34), 6)
        c.line([(cx + dx, cy + dy + 22), (cx + dx - 24, cy + dy + 30)],
               (90, 58, 34), 6)
    sweat_drop(c, cx + 178, cy - 92, 17)


# ----------------------------------------------------------------------
# Rival two: one stubborn sock, standing its ground
# ----------------------------------------------------------------------
def draw_sock(c):
    # Whole sock drawn around a pivot, then leaned back defiantly.
    px, py, lean = 748, 650, 6
    cream, cream_d = (250, 240, 222), (226, 206, 178)
    red, teal, edge = (196, 60, 54), (44, 120, 128), (128, 96, 66)
    ox, oy = 0, -260            # cuff top centre, relative to pivot

    def P(pts):
        return rot([(px + x, py + y) for x, y in pts], px, py, lean)

    def pt(x, y):
        return rot([(px + x, py + y)], px, py, lean)[0]

    # long shadow and heel scrape marks (unleaned, on the rug)
    c.poly([(680, 856), (800, 856), (874, 962), (752, 972)], (158, 76, 56))
    c.ellipse(730, 869, 118, 31, (116, 48, 38))
    for i in range(3):
        c.arc(678, 856 + i * 15, 82, 28, 8, 74, (250, 228, 186), 6)
    dust_puff(c, 640, 846, 20)
    dust_puff(c, 806, 852, 24, (236, 220, 196))

    # body: cuff, narrow leg, heel bulge, long foot, toe jutting left
    body = [(ox - 56, oy), (ox + 56, oy), (ox + 52, oy + 236),
            (ox + 64, oy + 306), (ox + 62, oy + 362), (ox + 34, oy + 396),
            (ox - 40, oy + 406), (ox - 118, oy + 404), (ox - 166, oy + 392),
            (ox - 182, oy + 362), (ox - 172, oy + 332), (ox - 128, oy + 314),
            (ox - 84, oy + 300), (ox - 54, oy + 278), (ox - 54, oy + 150)]
    c.poly(P(body), cream)
    outline = P(body + [body[0]])
    c.line(outline, edge, 7)
    c.line(P([(ox - 54, oy + 282), (ox - 84, oy + 302),
              (ox - 128, oy + 316), (ox - 170, oy + 334)]), edge, 6)
    c.poly(P([(ox + 30, oy + 6), (ox + 56, oy), (ox + 52, oy + 236),
              (ox + 62, oy + 330), (ox + 38, oy + 392), (ox + 10, oy + 398),
              (ox + 22, oy + 240)]), (238, 222, 198))          # side shade
    heel = pt(ox + 42, oy + 346)
    c.ellipse_poly(heel[0], heel[1], 34, 44, cream_d, angle=lean)
    # red toe cap, rounded like a boot tip
    c.poly(P([(ox - 166, oy + 392), (ox - 182, oy + 362), (ox - 172, oy + 332),
              (ox - 140, oy + 318), (ox - 116, oy + 314), (ox - 110, oy + 404),
              (ox - 118, oy + 404)]), red)
    c.line(P([(ox - 116, oy + 314), (ox - 110, oy + 404)]), (146, 40, 36), 5)
    c.line(P([(ox - 166, oy + 392), (ox - 182, oy + 362),
              (ox - 172, oy + 332)]), edge, 6)
    # cuff stripes and ribbing
    for yy, col in ((42, red), (66, teal), (90, red)):
        c.poly(P([(ox - 56, oy + yy), (ox + 56, oy + yy),
                  (ox + 56, oy + yy + 17), (ox - 56, oy + yy + 17)]), col)
    for x in range(ox - 46, ox + 50, 14):
        c.line(P([(x, oy + 114), (x, oy + 132)]), (214, 192, 160), 4)
    for yy in range(oy + 216, oy + 300, 26):                    # knit rows
        for x in range(ox - 44, ox + 48, 22):
            c.line(P([(x, yy), (x + 9, yy + 9), (x + 18, yy)]),
                   (222, 200, 168), 3)
    # stitched patch on the foot
    patch = [(ox - 102, oy + 334), (ox - 56, oy + 334),
             (ox - 56, oy + 376), (ox - 102, oy + 376)]
    c.poly(P(patch), (240, 196, 110))
    c.line(P(patch + [patch[0]]), (176, 130, 60), 4)
    for x in range(ox - 97, ox - 60, 12):
        c.line(P([(x, oy + 340), (x + 6, oy + 347)]), (146, 96, 40), 3)
        c.line(P([(x, oy + 370), (x + 6, oy + 363)]), (146, 96, 40), 3)

    # yarn arms akimbo: elbows out, fists on hips
    for side in (-1, 1):
        arm = [(ox + side * 58, oy + 196), (ox + side * 128, oy + 252),
               (ox + side * 62, oy + 300)]
        c.line(P(arm), cream_d, 26)
        c.line(P(arm), cream, 17)
        fist = pt(ox + side * 62, oy + 300)
        c.circle(fist[0], fist[1], 21, cream)
        c.arc(fist[0], fist[1], 21, 21, 0, 360, (146, 118, 88), 5)

    # face: half-lidded, smirking, one brow raised
    fx, fy = ox - 6, oy + 168
    for dx in (-34, 30):
        eye = pt(fx + dx, fy)
        c.ellipse_poly(eye[0], eye[1], 24, 23, (255, 255, 255), angle=lean)
        c.arc(eye[0], eye[1], 24, 23, 0, 360, (90, 66, 44), 5)
        pupil = pt(fx + dx - 13, fy + 1)
        c.circle(pupil[0], pupil[1], 11, (36, 30, 28))
        glint = pt(fx + dx - 16, fy - 3)
        c.circle(glint[0], glint[1], 4, (255, 255, 255))
        lid = pt(fx + dx, fy - 3)                               # heavy lid
        c.sector(lid[0], lid[1], 25, 23, 180, 360, cream)
        c.line(P([(fx + dx - 25, fy - 4), (fx + dx + 25, fy - 8)]),
               (90, 66, 44), 6)
    c.line(P([(fx - 58, fy - 40), (fx - 12, fy - 30)]), (90, 66, 44), 10)
    brow = pt(fx + 32, fy - 38)
    c.arc(brow[0], brow[1], 28, 20, 195, 330, (90, 66, 44), 10)
    smirk = pt(fx - 3, fy + 51)
    c.arc(smirk[0], smirk[1], 37, 25, 15, 150, (90, 66, 44), 8)
    cheek = pt(fx + 44, fy + 44)
    c.circle(cheek[0], cheek[1], 15, (246, 196, 168))
    cheek = pt(fx - 56, fy + 40)
    c.circle(cheek[0], cheek[1], 12, (248, 206, 180))
    # loose thread curling off the cuff like a cowlick
    curl = pt(ox + 63, oy - 11)
    c.arc(curl[0], curl[1], 33, 33, 90, 300, red, 6)
    tip = pt(ox + 92, oy - 18)
    c.circle(tip[0], tip[1], 7, red)

    # tiny cowboy hat, far too small, worn with total confidence
    hat = pt(ox - 14, oy + 2)
    cowboy_hat(c, hat[0], hat[1], 186, lean + 13, (128, 80, 44), teal)

    sweat_drop(c, 858, 512, 15)
    for x, y in ((856, 640), (866, 716)):                       # tremble
        c.line([(x, y), (x + 26, y - 12)], (90, 58, 34), 6)
        c.line([(x, y + 24), (x + 28, y + 34)], (90, 58, 34), 6)


# ----------------------------------------------------------------------
# Middle of the arena: tension and a tumbleweed dust bunny
# ----------------------------------------------------------------------
def draw_tension(c):
    for i in range(9):                              # dotted sight lines
        c.circle(496 + i * 21, 692 - i * 7 + (10 if i % 2 else -10), 5,
                 (90, 58, 34))
    star_spark(c, 578, 624, 34)
    star_spark(c, 508, 578, 20, (255, 230, 150))
    star_spark(c, 646, 584, 17, (255, 230, 150))

    cx, cy, r = 548, 902, 33                        # dust-bunny tumbleweed
    c.ellipse(cx + 13, cy + r + 2, r + 13, 14, (104, 40, 32))
    for dx, dy, rr, col in ((0, 0, r, (168, 160, 158)),
                            (-26, 12, 26, (150, 142, 142)),
                            (26, 10, 27, (182, 174, 170)),
                            (-8, -24, 25, (192, 184, 180)),
                            (18, -18, 21, (158, 150, 150))):
        c.circle(cx + dx, cy + dy, rr, col)
    for i in range(14):                             # lint strands
        t = math.radians(i * 47 % 360)
        c.line([(cx + 18 * math.cos(t), cy + 18 * math.sin(t)),
                (cx + (r + 12) * math.cos(t + 0.4),
                 cy + (r + 8) * math.sin(t + 0.4))], (206, 198, 194), 4)
    c.circle(cx - 13, cy - 4, 6.5, (36, 32, 32))    # startled face
    c.circle(cx + 13, cy - 4, 6.5, (36, 32, 32))
    c.circle(cx - 15, cy - 7, 2.2, (255, 255, 255))
    c.circle(cx + 11, cy - 7, 2.2, (255, 255, 255))
    c.ellipse(cx, cy + 18, 7, 8, (70, 52, 48))
    for rr in (58, 76):                             # motion arcs
        c.arc(cx - 34, cy, rr, rr * 0.7, 130, 232, (255, 240, 210), 6)
    dust_puff(c, cx - 84, cy + 30, 16, (236, 220, 196))

    for i, (x, y) in enumerate(((240, 430), (360, 500), (470, 420),
                                (600, 470), (700, 400), (300, 590),
                                (640, 560), (430, 560), (770, 480),
                                (180, 520))):       # dust motes in the light
        c.circle(x, y, 4 + (i % 3) * 2, (255, 240, 200))


def render():
    c = Canvas((243, 217, 176))
    draw_room(c)
    draw_furniture(c)
    draw_rug(c)
    draw_vacuum(c)
    draw_sock(c)
    draw_tension(c)
    return c.buf


# ----------------------------------------------------------------------
# Downsample + PNG encoding, standard library only
# ----------------------------------------------------------------------
_MASKS = {}


def _avg_bytes(a, b):
    """Element-wise average of two equal-length bytes objects.

    Big-int addition does the work in C: shifting right by one and
    masking off the bit that crosses each byte boundary, then adding,
    averages every byte at once (within one unit, plenty for AA).
    """
    n = len(a)
    mask = _MASKS.get(n)
    if mask is None:
        mask = _MASKS[n] = int.from_bytes(b"\x7f" * n, "big")
    total = ((int.from_bytes(a, "big") >> 1) & mask) + \
            ((int.from_bytes(b, "big") >> 1) & mask)
    return total.to_bytes(n, "big")


def downsample(buf):
    """Box-downsample the N x N RGB buffer to W x H scanlines."""
    rows = []
    stride = N * 3
    for y in range(H):
        top = buf[(2 * y) * stride:(2 * y + 1) * stride]
        bot = buf[(2 * y + 1) * stride:(2 * y + 2) * stride]
        out = bytearray(W * 3)
        for ch in range(3):
            t = top[ch::3]
            b = bot[ch::3]
            horiz_t = _avg_bytes(t[0::2], t[1::2])
            horiz_b = _avg_bytes(b[0::2], b[1::2])
            out[ch::3] = _avg_bytes(horiz_t, horiz_b)
        rows.append(b"\x00" + bytes(out))
    return b"".join(rows)


def png_bytes(raw):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(downsample(render()))
    if len(data) > MAX_BYTES:
        raise SystemExit("entry.png too large: %d bytes" % len(data))
    final = os.path.join(out_dir, "entry.png")
    with open(final, "wb") as fh:
        fh.write(data)
    os.chmod(final, 0o644)
    print("wrote %s (%d bytes, %dx%d)" % (final, len(data), W, H))


if __name__ == "__main__":
    main()
