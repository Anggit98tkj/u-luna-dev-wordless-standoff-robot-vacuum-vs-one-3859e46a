#!/usr/bin/env python3
"""Wordless Standoff: robot vacuum vs one stubborn sock.

Draws a single 1024x1024 wordless visual comedy scene with Pillow:
a round robot vacuum and one lone sock locked in a western duel at
high noon on a living room rug. No text, letters or numbers appear
anywhere in the picture. Fully deterministic and offline.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

W = H = 1024
S = 2  # supersampling factor for smooth edges
MAX_BYTES = 1024 * 1024


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), (243, 217, 176))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    # -- primitive helpers (coordinates in 1024 space) -----------------
    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.ellipse(box(x0, y0, x1, y1), fill=fill, outline=outline,
                       width=max(1, int(sc(width))))

    def circle(self, cx, cy, r, **kw):
        self.ellipse(cx - r, cy - r, cx + r, cy + r, **kw)

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.rectangle(box(x0, y0, x1, y1), fill=fill, outline=outline,
                         width=max(1, int(sc(width))))

    def rrect(self, x0, y0, x1, y1, rad, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(box(x0, y0, x1, y1), radius=sc(rad),
                                 fill=fill, outline=outline,
                                 width=max(1, int(sc(width))))

    def poly(self, seq, fill=None, outline=None, width=1):
        self.d.polygon(pts(seq), fill=fill, outline=outline,
                       width=max(1, int(sc(width))))

    def line(self, seq, fill, width=3, joint="curve"):
        self.d.line(pts(seq), fill=fill, width=max(1, int(sc(width))),
                    joint=joint)

    def arc(self, x0, y0, x1, y1, a0, a1, fill, width=3):
        self.d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill,
                   width=max(1, int(sc(width))))

    def pieslice(self, x0, y0, x1, y1, a0, a1, fill=None, outline=None, width=1):
        self.d.pieslice(box(x0, y0, x1, y1), a0, a1, fill=fill,
                        outline=outline, width=max(1, int(sc(width))))

    def paste_rotated(self, layer, cx, cy, angle):
        """Paste an RGBA layer (drawn at supersample scale) rotated."""
        rot = layer.rotate(angle, resample=Image.BICUBIC, expand=True)
        self.img.paste(rot, (int(sc(cx) - rot.width / 2),
                             int(sc(cy) - rot.height / 2)), rot)
        self.d = ImageDraw.Draw(self.img, "RGBA")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ----------------------------------------------------------------------
# Background: warm living room at high noon
# ----------------------------------------------------------------------
def draw_room(c):
    # Wall gradient
    top, bottom = (247, 224, 183), (232, 183, 128)
    for y in range(0, 600, 4):
        c.rect(0, y, W, y + 4, fill=lerp(top, bottom, y / 600))
    # Subtle wallpaper stripes
    for x in range(40, W, 92):
        c.rect(x, 0, x + 26, 600, fill=(255, 240, 210, 46))
    # Baseboard
    c.rect(0, 566, W, 604, fill=(250, 238, 216))
    c.rect(0, 566, W, 574, fill=(214, 176, 130))
    c.line([(0, 604), (W, 604)], (150, 100, 60), 3)

    # Wooden floor with planks in perspective
    c.rect(0, 604, W, H, fill=(154, 94, 52))
    for i, y in enumerate(range(604, H, 52)):
        shade = lerp((168, 106, 60), (128, 74, 40), (y - 604) / 420)
        c.rect(0, y, W, y + 52, fill=shade)
        c.line([(0, y), (W, y)], (96, 54, 28), 3)
        for x in range((i % 2) * 170, W, 340):
            c.line([(x, y), (x, y + 52)], (110, 64, 34), 3)
    # Floor sheen
    c.poly([(0, 604), (W, 604), (W, 700), (0, 760)], fill=(255, 220, 170, 36))

    # Window, upper left, blazing noon sun
    c.rrect(56, 56, 316, 356, 14, fill=(255, 246, 220), outline=(146, 96, 54), width=10)
    c.rect(76, 76, 296, 336, fill=(255, 214, 120))
    for y in range(76, 336, 4):
        c.rect(76, y, 296, y + 4, fill=lerp((255, 236, 170), (255, 196, 96), (y - 76) / 260))
    c.circle(226, 146, 46, fill=(255, 252, 226))
    c.circle(226, 146, 62, fill=(255, 244, 190, 90))
    # distant rooftops silhouette (no words, just shapes)
    c.poly([(76, 336), (76, 292), (140, 292), (140, 268), (196, 268),
            (196, 306), (252, 306), (252, 282), (296, 282), (296, 336)],
           fill=(226, 150, 84, 160))
    c.line([(186, 76), (186, 336)], (146, 96, 54), 9)
    c.line([(76, 206), (296, 206)], (146, 96, 54), 9)
    # Curtains
    for x0, flip in ((56, 1), (316, -1)):
        for i in range(4):
            xx = x0 + flip * i * 13
            c.poly([(xx, 48), (xx + flip * 30, 48), (xx + flip * 18, 372),
                    (xx - flip * 4, 372)], fill=(176, 74, 62) if i % 2 else (196, 92, 74))
    c.line([(40, 48), (332, 48)], (120, 76, 42), 8)

    # Light shaft raking across the room onto the rug
    shaft = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shaft)
    sd.polygon(pts([(110, 340), (300, 340), (760, 940), (330, 980)]),
               fill=(255, 226, 150, 52))
    sd.polygon(pts([(150, 340), (250, 340), (620, 930), (420, 950)]),
               fill=(255, 236, 180, 46))
    shaft = shaft.filter(ImageFilter.GaussianBlur(sc(14)))
    c.img.paste(Image.alpha_composite(c.img.convert("RGBA"), shaft).convert("RGB"), (0, 0))
    c.d = ImageDraw.Draw(c.img, "RGBA")

    # Wall clock: both hands straight up, high noon. Ticks only.
    cx, cy, r = 512, 148, 74
    c.circle(cx + 5, cy + 8, r, fill=(0, 0, 0, 46))
    c.circle(cx, cy, r, fill=(120, 74, 40))
    c.circle(cx, cy, r - 10, fill=(255, 248, 230))
    for i in range(12):
        a = math.radians(i * 30)
        big = i % 3 == 0
        r1 = r - (30 if big else 24)
        c.line([(cx + r1 * math.sin(a), cy - r1 * math.cos(a)),
                (cx + (r - 16) * math.sin(a), cy - (r - 16) * math.cos(a))],
               (90, 58, 34), 6 if big else 3)
    c.line([(cx, cy), (cx, cy - 44)], (60, 38, 24), 10)
    c.line([(cx, cy), (cx, cy - 58)], (60, 38, 24), 6)
    c.circle(cx, cy, 8, fill=(176, 74, 62))

    # Framed desert picture, right wall (pure shapes)
    c.rrect(724, 84, 956, 268, 8, fill=(120, 74, 40))
    c.rect(740, 100, 940, 252, fill=(250, 206, 140))
    c.circle(880, 148, 26, fill=(255, 240, 190))
    c.poly([(740, 252), (800, 178), (856, 252)], fill=(196, 116, 70))
    c.poly([(820, 252), (884, 196), (940, 252)], fill=(172, 92, 58))
    # tiny cactus in the painting
    c.rrect(764, 196, 782, 240, 9, fill=(74, 130, 84))
    c.rrect(748, 208, 766, 224, 8, fill=(74, 130, 84))
    c.rrect(780, 202, 796, 220, 8, fill=(74, 130, 84))


def draw_furniture(c):
    # Sofa across the back, low so the rivals own the frame
    c.rrect(120, 452, 904, 640, 42, fill=(44, 104, 110))
    c.rrect(120, 452, 904, 540, 42, fill=(54, 122, 128))
    for x in (300, 512, 724):
        c.line([(x, 470), (x, 620)], (34, 84, 90), 6)
    for x in (196, 408, 620):
        c.rrect(x, 486, x + 168, 566, 26, fill=(64, 136, 140))
    # throw pillows
    c.rrect(168, 500, 252, 584, 20, fill=(226, 158, 74))
    c.rrect(772, 500, 856, 584, 20, fill=(196, 92, 74))
    c.circle(210, 542, 10, fill=(176, 116, 48))
    c.circle(814, 542, 10, fill=(160, 70, 56))
    # arms and feet
    c.rrect(92, 508, 196, 648, 34, fill=(40, 96, 102))
    c.rrect(828, 508, 932, 648, 34, fill=(40, 96, 102))
    c.rect(150, 640, 176, 668, fill=(90, 56, 32))
    c.rect(848, 640, 874, 668, fill=(90, 56, 32))

    # Floor lamp, left
    c.line([(66, 640), (66, 400)], (110, 72, 40), 9)
    c.ellipse(28, 632, 104, 656, fill=(110, 72, 40))
    c.poly([(24, 404), (108, 404), (88, 322), (44, 322)], fill=(250, 206, 130),
           outline=(196, 146, 80), width=4)
    c.ellipse(24, 392, 108, 416, fill=(255, 226, 160))

    # Potted plant, right: a cactus, obviously, for the western mood
    c.poly([(936, 640), (1004, 640), (992, 566), (948, 566)], fill=(186, 96, 60))
    c.rect(940, 552, 1000, 574, fill=(206, 116, 72))
    c.rrect(954, 408, 986, 560, 16, fill=(66, 140, 86))
    c.rrect(920, 452, 952, 486, 14, fill=(66, 140, 86))
    c.rrect(920, 420, 944, 470, 12, fill=(74, 152, 94))
    c.rrect(988, 470, 1016, 500, 13, fill=(66, 140, 86))
    c.rrect(994, 436, 1016, 486, 11, fill=(74, 152, 94))
    for x, y in ((962, 440), (978, 478), (962, 516), (932, 442), (1004, 462)):
        c.circle(x, y, 4, fill=(240, 248, 220))
    c.circle(970, 400, 12, fill=(240, 130, 150))
    c.circle(970, 400, 5, fill=(255, 214, 110))


# ----------------------------------------------------------------------
# The rug: the arena
# ----------------------------------------------------------------------
def draw_rug(c):
    cx, cy = 512, 792
    # soft shadow under rug
    c.ellipse(cx - 478, cy - 196, cx + 478, cy + 222, fill=(0, 0, 0, 60))
    layers = [
        (472, 214, (122, 44, 44)),
        (452, 200, (226, 196, 150)),
        (434, 188, (166, 58, 52)),
        (398, 166, (44, 104, 110)),
        (382, 156, (190, 72, 58)),
        (330, 128, (176, 64, 54)),
    ]
    for rx, ry, col in layers:
        c.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, fill=col)
    # diamond pattern on the teal band
    for i in range(28):
        a = math.radians(i * 360 / 28)
        x, y = cx + 390 * math.cos(a), cy + 161 * math.sin(a)
        s = 11
        c.poly([(x, y - s), (x + s, y), (x, y + s), (x - s, y)],
               fill=(240, 214, 160))
    # inner field pattern: small diamonds, flattened by perspective
    for row, yy in enumerate(range(-96, 110, 48)):
        for xx in range(-300, 320, 76):
            x = cx + xx + (38 if row % 2 else 0)
            y = cy + yy
            if ((x - cx) / 322) ** 2 + ((y - cy) / 122) ** 2 < 0.92:
                c.poly([(x, y - 10), (x + 16, y), (x, y + 10), (x - 16, y)],
                       outline=(226, 150, 110, 150), width=3)
    # fringe at the front edge
    for x in range(96, 940, 26):
        t = (x - cx) / 472
        if abs(t) < 0.98:
            y = cy + 214 * math.sqrt(1 - t * t)
            c.line([(x, y - 4), (x - 4, y + 26)], (238, 220, 182), 5)
    # the duel circle, scuffed into the pile
    for i in range(40):
        a0 = math.radians(i * 9)
        a1 = math.radians(i * 9 + 5.5)
        x0, y0 = cx + 356 * math.cos(a0), cy + 138 * math.sin(a0)
        x1, y1 = cx + 356 * math.cos(a1), cy + 138 * math.sin(a1)
        c.line([(x0, y0), (x1, y1)], (250, 228, 186, 170), 6)


# ----------------------------------------------------------------------
# Shared bits
# ----------------------------------------------------------------------
def cowboy_hat(c, cx, cy, w, tilt_color=(150, 98, 54), band=(120, 44, 44)):
    """A cowboy hat centred at (cx, cy), brim width w. Drawn flat;
    callers place it on a head. Slight upward curl at the sides."""
    h = w * 0.52
    # brim shadow then brim with curled edges
    c.ellipse(cx - w / 2, cy - h * 0.30, cx + w / 2, cy + h * 0.34,
              fill=(0, 0, 0, 50))
    c.pieslice(cx - w / 2, cy - h * 0.62, cx + w / 2, cy + h * 0.62,
               0, 360, fill=tilt_color)
    c.ellipse(cx - w / 2, cy - h * 0.34, cx + w / 2, cy + h * 0.34,
              fill=tilt_color)
    c.ellipse(cx - w * 0.40, cy - h * 0.26, cx + w * 0.40, cy + h * 0.26,
              fill=lerp(tilt_color, (255, 230, 190), 0.18))
    # curled side tips
    c.ellipse(cx - w / 2 - 4, cy - h * 0.52, cx - w * 0.30, cy + h * 0.10,
              fill=tilt_color)
    c.ellipse(cx + w * 0.30, cy - h * 0.52, cx + w / 2 + 4, cy + h * 0.10,
              fill=tilt_color)
    # crown
    c.poly([(cx - w * 0.27, cy + 2), (cx - w * 0.20, cy - h * 0.92),
            (cx + w * 0.20, cy - h * 0.92), (cx + w * 0.27, cy + 2)],
           fill=lerp(tilt_color, (255, 235, 200), 0.10))
    c.ellipse(cx - w * 0.20, cy - h * 1.04, cx + w * 0.20, cy - h * 0.80,
              fill=lerp(tilt_color, (0, 0, 0), 0.10))
    # hat band and a plain round badge (no lettering)
    c.poly([(cx - w * 0.265, cy - h * 0.16), (cx + w * 0.265, cy - h * 0.16),
            (cx + w * 0.27, cy + 2), (cx - w * 0.27, cy + 2)], fill=band)
    c.circle(cx, cy - h * 0.07, w * 0.055, fill=(250, 206, 110),
             outline=(180, 130, 50), width=3)


def dust_puff(c, cx, cy, r, alpha=150):
    for dx, dy, rr in ((0, 0, r), (-r * 0.7, r * 0.25, r * 0.7),
                       (r * 0.7, r * 0.2, r * 0.75), (-r * 0.3, -r * 0.4, r * 0.6),
                       (r * 0.35, -r * 0.35, r * 0.55)):
        c.circle(cx + dx, cy + dy, rr, fill=(238, 224, 200, alpha))


def sweat_drop(c, cx, cy, s=16, flip=1):
    c.poly([(cx, cy - s), (cx + s * 0.62 * flip, cy + s * 0.55),
            (cx - s * 0.62 * flip, cy + s * 0.55)], fill=(140, 206, 240))
    c.circle(cx, cy + s * 0.42, s * 0.58, fill=(140, 206, 240))
    c.circle(cx - s * 0.2, cy + s * 0.3, s * 0.18, fill=(225, 245, 255))


def star_spark(c, cx, cy, r, col=(255, 214, 90)):
    pts_ = []
    for i in range(8):
        a = math.radians(i * 45 - 90)
        rr = r if i % 2 == 0 else r * 0.34
        pts_.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(pts_, fill=col, outline=(214, 150, 40), width=3)


# ----------------------------------------------------------------------
# Rival one: the robot vacuum, gunslinger of the rug
# ----------------------------------------------------------------------
def draw_vacuum(c):
    cx, cy = 318, 736          # body centre
    # long dramatic shadow raking toward the viewer
    c.poly([(cx - 170, cy + 70), (cx + 180, cy + 70), (cx + 300, cy + 240),
            (cx - 60, cy + 252)], fill=(60, 26, 16, 66))
    c.ellipse(cx - 196, cy + 52, cx + 200, cy + 128, fill=(40, 18, 10, 90))

    # rear dust puffs from its dramatic entrance
    dust_puff(c, cx - 212, cy + 66, 34, 130)
    dust_puff(c, cx - 262, cy + 84, 26, 100)
    dust_puff(c, cx - 168, cy + 92, 24, 110)

    # main round body, seen in three-quarter view
    c.ellipse(cx - 196, cy - 96, cx + 196, cy + 104, fill=(38, 44, 54))
    c.ellipse(cx - 196, cy - 112, cx + 196, cy + 88, fill=(52, 62, 76))
    c.ellipse(cx - 184, cy - 124, cx + 184, cy + 66, fill=(236, 240, 244))
    c.ellipse(cx - 184, cy - 124, cx + 184, cy + 66,
              outline=(120, 132, 146), width=4)
    # glossy top sheen
    c.ellipse(cx - 150, cy - 118, cx + 60, cy - 52, fill=(255, 255, 255, 120))
    # orange racing stripe around the rim
    c.arc(cx - 190, cy - 104, cx + 190, cy + 92, 18, 162,
          fill=(244, 130, 44), width=13)
    # front bumper band, squared toward the sock
    c.arc(cx - 188, cy - 88, cx + 188, cy + 96, -42, 54,
          fill=(30, 36, 46), width=26)
    c.arc(cx - 196, cy - 96, cx + 196, cy + 104, -42, 54,
          fill=(244, 130, 44), width=7)
    # bumper sensor dots
    for ang in (-24, -6, 12, 30):
        a = math.radians(ang)
        x = cx + 178 * math.cos(a)
        y = cy + 4 + 92 * math.sin(a)
        c.circle(x, y, 7, fill=(120, 220, 240))
        c.circle(x - 2, y - 2, 2.5, fill=(255, 255, 255))

    # lidar turret wearing the cowboy hat, tilted with attitude
    tx, ty = cx - 58, cy - 108
    c.ellipse(tx - 56, ty - 16, tx + 56, ty + 30, fill=(52, 62, 76))
    c.rrect(tx - 50, ty - 44, tx + 50, ty + 8, 16, fill=(66, 78, 94))
    c.rect(tx - 50, ty - 30, tx + 50, ty - 16, fill=(244, 130, 44))
    c.circle(tx + 30, ty - 23, 7, fill=(255, 90, 70))   # glowing sensor eye
    hat = Image.new("RGBA", (int(sc(300)), int(sc(220))), (0, 0, 0, 0))
    hc = Canvas.__new__(Canvas)
    hc.img, hc.d = hat, ImageDraw.Draw(hat, "RGBA")
    cowboy_hat(hc, 150, 132, 224)
    c.paste_rotated(hat, tx + 2, ty - 38, 9)

    # control buttons on top
    for dx, col in ((66, (244, 130, 44)), (104, (120, 220, 240))):
        c.ellipse(cx + dx - 17, cy - 92, cx + dx + 17, cy - 66, fill=col,
                  outline=(120, 132, 146), width=3)
    # dust bin window with a captured dust bunny inside
    c.rrect(cx - 150, cy - 66, cx - 58, cy - 18, 14, fill=(190, 214, 226, 210),
            outline=(120, 132, 146), width=4)
    c.circle(cx - 112, cy - 40, 17, fill=(150, 146, 150))
    c.circle(cx - 94, cy - 34, 13, fill=(168, 162, 166))
    c.circle(cx - 118, cy - 44, 3.5, fill=(40, 36, 40))
    c.circle(cx - 102, cy - 44, 3.5, fill=(40, 36, 40))

    # ---- face: narrowed gunslinger glare aimed at the sock
    fx, fy = cx + 96, cy - 30
    for dx in (-44, 30):
        c.ellipse(fx + dx - 30, fy - 26, fx + dx + 30, fy + 26, fill=(255, 255, 255),
                  outline=(38, 44, 54), width=5)
        c.circle(fx + dx + 15, fy + 3, 13, fill=(30, 30, 36))   # pupil locked right
        c.circle(fx + dx + 19, fy - 2, 4.5, fill=(255, 255, 255))
    # heavy slanted brows
    c.line([(fx - 78, fy - 44), (fx - 14, fy - 20)], (30, 30, 36), 13)
    c.line([(fx + 66, fy - 46), (fx + 4, fy - 20)], (30, 30, 36), 13)
    # grimacing grille mouth with gritted teeth
    c.rrect(fx - 52, fy + 40, fx + 58, fy + 76, 14, fill=(38, 44, 54))
    for i in range(5):
        x = fx - 40 + i * 22
        c.line([(x, fy + 44), (x, fy + 72)], (210, 220, 228), 5)
    c.line([(fx - 50, fy + 58), (fx + 56, fy + 58)], (210, 220, 228), 5)

    # ---- the side brush, drawn like a gunslinger's hand
    bx, by = cx + 188, cy + 62
    # spin blur disc
    c.ellipse(bx - 66, by - 40, bx + 92, by + 46, fill=(250, 226, 170, 110))
    for i in range(11):
        a = math.radians(-78 + i * 19)
        x1 = bx + 88 * math.cos(a)
        y1 = by + 54 * math.sin(a) + 10
        # bristle fingers, the longest pointing straight at the sock
        c.line([(bx, by), (x1, y1)], (244, 150, 44), 11)
        c.line([(bx, by), (x1, y1)], (255, 205, 105), 5)
        c.circle(x1, y1, 7, fill=(255, 214, 120))
    c.circle(bx, by, 20, fill=(244, 130, 44), outline=(160, 76, 24), width=5)
    c.circle(bx, by, 8, fill=(255, 226, 170))
    # motion arcs around the brush
    for r_, a0, a1 in ((104, -52, 26), (124, -40, 14)):
        c.arc(bx - r_, by - r_ * 0.62, bx + r_, by + r_ * 0.62, a0, a1,
              fill=(255, 240, 210, 190), width=6)
    # dust kicked up by the brush
    dust_puff(c, bx + 96, by + 26, 22, 140)
    dust_puff(c, bx + 140, by + 44, 16, 110)

    # wheels peeking out, braced for the charge
    c.ellipse(cx - 128, cy + 78, cx - 66, cy + 122, fill=(26, 28, 34))
    c.ellipse(cx + 88, cy + 80, cx + 150, cy + 124, fill=(26, 28, 34))
    c.ellipse(cx - 112, cy + 88, cx - 82, cy + 112, fill=(90, 100, 114))
    c.ellipse(cx + 104, cy + 90, cx + 134, cy + 114, fill=(90, 100, 114))

    # trembling-with-rage lines and one nervous sweat drop
    for dx, dy in ((-196, -60), (-208, -6), (150, -118)):
        c.line([(cx + dx, cy + dy), (cx + dx - 22, cy + dy - 14)],
               (90, 58, 34, 200), 6)
        c.line([(cx + dx, cy + dy + 22), (cx + dx - 24, cy + dy + 30)],
               (90, 58, 34, 200), 6)
    sweat_drop(c, cx + 178, cy - 92, 17)


# ----------------------------------------------------------------------
# Rival two: one stubborn sock, standing its ground
# ----------------------------------------------------------------------
def draw_sock(c):
    # The sock stands upright on its heel, toe jutting left like a boot,
    # leaning back a touch, arms akimbo, utterly unimpressed.
    layer = Image.new("RGBA", (int(sc(480)), int(sc(680))), (0, 0, 0, 0))
    s = Canvas.__new__(Canvas)
    s.img, s.d = layer, ImageDraw.Draw(layer, "RGBA")
    ox, oy = 240, 150   # top centre of the cuff inside the layer

    cream, cream_d = (250, 240, 222), (226, 206, 178)
    red, teal = (196, 60, 54), (44, 120, 128)
    edge = (128, 96, 66)

    # body silhouette: cuff, narrow leg, heel bulge, long foot, toe left
    body = [(ox - 56, oy), (ox + 56, oy), (ox + 52, oy + 236),
            (ox + 64, oy + 306), (ox + 62, oy + 362), (ox + 34, oy + 396),
            (ox - 40, oy + 406), (ox - 118, oy + 404), (ox - 166, oy + 392),
            (ox - 182, oy + 362), (ox - 172, oy + 332), (ox - 128, oy + 314),
            (ox - 84, oy + 300), (ox - 54, oy + 278), (ox - 54, oy + 150)]
    s.poly(body, fill=cream, outline=edge, width=7)
    # ankle crease and the sloping top edge of the foot, so the L reads
    s.line([(ox - 54, oy + 282), (ox - 84, oy + 302), (ox - 128, oy + 316),
            (ox - 170, oy + 334)], edge, 6)
    # soft shading along the foot so it rounds away from the leg
    s.poly([(ox - 84, oy + 306), (ox - 128, oy + 320), (ox - 168, oy + 338),
            (ox - 160, oy + 368), (ox - 90, oy + 356), (ox - 58, oy + 330)],
           fill=(0, 0, 0, 22))
    s.arc(ox - 66, oy + 258, ox + 30, oy + 330, 100, 215, fill=(196, 168, 132), width=5)
    # sole line under the foot
    s.line([(ox - 168, oy + 384), (ox - 60, oy + 398), (ox + 34, oy + 392)],
           (196, 168, 132), 5)
    # soft shading down the right side and under the foot
    s.poly([(ox + 30, oy + 6), (ox + 62, oy), (ox + 58, oy + 250),
            (ox + 66, oy + 330), (ox + 40, oy + 392), (ox + 8, oy + 400),
            (ox + 22, oy + 240)], fill=(0, 0, 0, 26))
    s.poly([(ox - 156, oy + 368), (ox - 128, oy + 396), (ox - 30, oy + 404),
            (ox + 40, oy + 392), (ox + 30, oy + 372), (ox - 90, oy + 380)],
           fill=(0, 0, 0, 30))
    # heel patch
    s.pieslice(ox + 6, oy + 300, ox + 78, oy + 392, -70, 110, fill=cream_d)
    # toe cap in red, rounded like a boot tip
    s.poly([(ox - 166, oy + 392), (ox - 182, oy + 362), (ox - 172, oy + 332),
            (ox - 140, oy + 318), (ox - 116, oy + 314), (ox - 110, oy + 404),
            (ox - 118, oy + 404)], fill=red)
    s.line([(ox - 116, oy + 314), (ox - 110, oy + 404)], (146, 40, 36), 5)
    s.line([(ox - 166, oy + 392), (ox - 182, oy + 362), (ox - 172, oy + 332)],
           edge, 6)
    # cuff stripes, low enough to peek out under the tiny hat
    for i, (yy, col) in enumerate(((42, red), (66, teal), (90, red))):
        s.rect(ox - 56, oy + yy, ox + 56, oy + yy + 17, fill=col)
    s.line([(ox - 56, oy + 2), (ox + 56, oy + 2)], edge, 6)
    # ribbing on the cuff
    for x in range(ox - 46, ox + 50, 14):
        s.line([(x, oy + 112), (x, oy + 130)], (214, 192, 160), 4)
    # knitted stitch rows on the leg
    for yy in range(oy + 150, oy + 300, 26):
        for x in range(ox - 44, ox + 48, 22):
            s.line([(x, yy), (x + 9, yy + 9), (x + 18, yy)], (222, 200, 168), 3)
    # a stitched patch, proof of a long stubborn life
    s.rrect(ox - 102, oy + 334, ox - 56, oy + 376, 8, fill=(240, 196, 110),
            outline=(176, 130, 60), width=4)
    for x in range(ox - 97, ox - 60, 12):
        s.line([(x, oy + 340), (x + 6, oy + 347)], (146, 96, 40), 3)
        s.line([(x, oy + 370), (x + 6, oy + 363)], (146, 96, 40), 3)

    # yarn arms akimbo: elbows out, fists on hips
    for side in (-1, 1):
        shoulder = (ox + side * 58, oy + 196)
        elbow = (ox + side * 128, oy + 252)
        fist = (ox + side * 62, oy + 300)
        s.line([shoulder, elbow, fist], cream_d, 26)
        s.line([shoulder, elbow, fist], cream, 17)
        s.circle(fist[0], fist[1], 21, fill=cream, outline=(146, 118, 88), width=5)
        for k in (-1, 0, 1):
            s.arc(fist[0] - 14 + k * 12, fist[1] - 16, fist[0] + 2 + k * 12,
                  fist[1] + 8, 200, 340, fill=(190, 162, 128), width=3)

    # ---- face: half-lidded, smirking, one brow raised
    fx, fy = ox - 6, oy + 168
    for dx in (-34, 30):
        s.ellipse(fx + dx - 24, fy - 22, fx + dx + 24, fy + 24, fill=(255, 255, 255),
                  outline=(90, 66, 44), width=5)
        s.circle(fx + dx - 11, fy + 4, 11, fill=(36, 30, 28))  # pupils locked left
        s.circle(fx + dx - 14, fy, 4, fill=(255, 255, 255))
        # heavy unimpressed eyelid
        s.pieslice(fx + dx - 25, fy - 26, fx + dx + 25, fy + 20, 180, 360,
                   fill=cream)
        s.line([(fx + dx - 25, fy - 4), (fx + dx + 25, fy - 8)], (90, 66, 44), 6)
    s.line([(fx - 58, fy - 40), (fx - 12, fy - 30)], (90, 66, 44), 10)   # low brow
    s.arc(fx + 4, fy - 58, fx + 60, fy - 18, 195, 330, fill=(90, 66, 44), width=10)
    # smirk with one cheek puffed
    s.arc(fx - 40, fy + 26, fx + 34, fy + 76, 15, 150, fill=(90, 66, 44), width=8)
    s.circle(fx + 44, fy + 44, 15, fill=(246, 190, 160, 190))
    s.circle(fx - 56, fy + 40, 12, fill=(246, 190, 160, 150))
    # a loose thread curling off the cuff like a cowlick
    s.arc(ox + 30, oy - 44, ox + 96, oy + 22, 90, 300, fill=red, width=6)
    s.circle(ox + 92, oy - 18, 7, fill=red)

    # tiny cowboy hat, far too small, worn with total confidence
    hat = Image.new("RGBA", (int(sc(240)), int(sc(220))), (0, 0, 0, 0))
    hc = Canvas.__new__(Canvas)
    hc.img, hc.d = hat, ImageDraw.Draw(hat, "RGBA")
    cowboy_hat(hc, 120, 128, 186, tilt_color=(128, 80, 44), band=(44, 120, 128))
    rot = hat.rotate(-13, resample=Image.BICUBIC, expand=True)
    layer.paste(rot, (int(sc(ox - 14) - rot.width / 2),
                      int(sc(oy + 2) - rot.height / 2)), rot)

    # lean the whole sock back, defiant
    c.paste_rotated(layer, 748, 646, -6)


def draw_sock_ground(c):
    # long shadow, heel scrape marks where it dug in, dust at its boot
    c.poly([(668, 858), (806, 858), (918, 1000), (760, 1012)], fill=(60, 26, 16, 62))
    c.ellipse(612, 838, 848, 900, fill=(40, 18, 10, 88))
    for i in range(3):
        y = 856 + i * 15
        c.arc(596, y - 26, 760, y + 30, 8, 74, fill=(250, 228, 186, 200), width=6)
    dust_puff(c, 640, 846, 20, 130)
    dust_puff(c, 806, 852, 24, 120)
    sweat_drop(c, 858, 512, 15, flip=-1)
    # defiant tremble lines
    for x, y in ((856, 640), (866, 716)):
        c.line([(x, y), (x + 26, y - 12)], (90, 58, 34, 200), 6)
        c.line([(x, y + 24), (x + 28, y + 34)], (90, 58, 34, 200), 6)


# ----------------------------------------------------------------------
# Middle of the arena: tension, tumbleweed dust bunny
# ----------------------------------------------------------------------
def draw_tension(c):
    # dotted sight lines locking the two glares together
    for i in range(9):
        x = 496 + i * 21
        y = 692 - i * 7 + (10 if i % 2 else -10)
        c.circle(x, y, 5, fill=(90, 58, 34, 190))
    star_spark(c, 578, 624, 34)
    star_spark(c, 508, 578, 20, col=(255, 230, 150))
    star_spark(c, 646, 584, 17, col=(255, 230, 150))

    # a dust bunny tumbleweed rolling through the duel, ears up
    cx, cy, r = 548, 902, 33
    c.ellipse(cx - r, cy + r - 12, cx + r + 26, cy + r + 16, fill=(40, 18, 10, 70))
    for dx, dy, rr, col in ((0, 0, r, (168, 160, 158)), (-26, 12, 26, (150, 142, 142)),
                            (26, 10, 27, (182, 174, 170)), (-8, -24, 25, (192, 184, 180)),
                            (18, -18, 21, (158, 150, 150))):
        c.circle(cx + dx, cy + dy, rr, fill=col)
    # lint strands
    for i in range(14):
        a = math.radians(i * 47 % 360)
        x0, y0 = cx + 18 * math.cos(a), cy + 18 * math.sin(a)
        x1, y1 = cx + (r + 12) * math.cos(a + 0.4), cy + (r + 8) * math.sin(a + 0.4)
        c.line([(x0, y0), (x1, y1)], (206, 198, 194), 4)
    # startled little face, caught in the crossfire
    c.circle(cx - 13, cy - 4, 6.5, fill=(36, 32, 32))
    c.circle(cx + 13, cy - 4, 6.5, fill=(36, 32, 32))
    c.circle(cx - 15, cy - 7, 2.2, fill=(255, 255, 255))
    c.circle(cx + 11, cy - 7, 2.2, fill=(255, 255, 255))
    c.ellipse(cx - 7, cy + 10, cx + 7, cy + 26, fill=(70, 52, 48))
    # motion arcs trailing it
    for rr in (58, 76):
        c.arc(cx - rr - 34, cy - rr * 0.7, cx + rr - 34, cy + rr * 0.7,
              130, 232, fill=(255, 240, 210, 180), width=6)
    dust_puff(c, cx - 84, cy + 30, 16, 110)

    # drifting dust motes in the noon light
    motes = [(240, 430), (360, 500), (470, 420), (600, 470), (700, 400),
             (300, 590), (640, 560), (430, 560), (770, 480), (180, 520)]
    for i, (x, y) in enumerate(motes):
        c.circle(x, y, 4 + (i % 3) * 2, fill=(255, 240, 200, 150))


def draw_vignette(c):
    vig = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(box(-260, -190, W + 260, H + 230), fill=(0, 0, 0, 0))
    # darken corners by compositing a blurred inverse mask
    mask = Image.new("L", (W * S, H * S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(box(-200, -150, W + 200, H + 190), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(sc(90)))
    dark = Image.new("RGBA", (W * S, H * S), (52, 26, 12, 120))
    c.img.paste(dark, (0, 0), Image.eval(mask, lambda v: 255 - v))
    c.d = ImageDraw.Draw(c.img, "RGBA")


def render():
    c = Canvas()
    draw_room(c)
    draw_furniture(c)
    draw_rug(c)
    draw_sock_ground(c)
    draw_vacuum(c)
    draw_sock(c)
    draw_tension(c)
    draw_vignette(c)
    img = c.img.resize((W, H), Image.LANCZOS)
    return img


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    img = render()
    assert img.size == (W, H), img.size
    tmp = os.path.join(out_dir, ".entry.tmp.png")
    final = os.path.join(out_dir, "entry.png")
    img.save(tmp, "PNG", optimize=True)
    size = os.path.getsize(tmp)
    if size > MAX_BYTES:
        os.remove(tmp)
        raise SystemExit(f"entry.png too large: {size} bytes")
    os.replace(tmp, final)
    print(f"wrote {final} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
