#!/usr/bin/env python3
"""Aica Sofa Fluff Denial — make.fun entry.

Draws one original 1024x1024 editorial-cartoon PNG with the Python
standard library only: a golden retriever sitting proudly in the
middle of exploded sofa-cushion fluff, wearing its most innocent
face, in front of the torn sofa it definitely never touched.

The scene is rendered procedurally at twice the final size and
box-downsampled for smooth edges, then encoded as a PNG by hand
(zlib + struct), so no imaging library is needed in the grader
sandbox. A fixed seed places the fluff, so two runs are
byte-identical. Output goes to $MAKEFUN_OUTPUT_DIR/entry.png when
that variable is set, otherwise /output/entry.png, falling back to
./output/entry.png.
"""

import math
import os
import random
import struct
import sys
import zlib

SIZE = 1024
SS = 2                      # supersampling factor
W = SIZE * SS
H = SIZE * SS

# Palette: warm room, teal sofa, cream fluff, golden dog.
WALL = (246, 231, 203)
WALL_SHADE = (238, 218, 182)
FLOOR = (196, 141, 96)
FLOOR_DARK = (172, 118, 76)
RUG = (206, 84, 76)
RUG_EDGE = (178, 64, 60)
SOFA = (46, 128, 133)
SOFA_DARK = (34, 102, 108)
SOFA_LIGHT = (74, 154, 158)
TEAR = (24, 70, 76)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (232, 222, 198)
DOG = (232, 169, 76)
DOG_LIGHT = (246, 199, 120)
DOG_DARK = (199, 128, 48)
CREAM = (255, 240, 214)
INK = (62, 42, 28)
NOSE = (74, 48, 40)
TONGUE = (238, 128, 138)
COLLAR = (196, 58, 58)
TAG = (250, 204, 72)


class Canvas:
    """RGB framebuffer with scanline-span shape filling."""

    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        self.rows = [bytearray(colour * width) for _ in range(height)]

    def span(self, y, x0, x1, colour):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = self.rows[y]
        row[x0 * 3:(x1 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y), int(y + h)):
            self.span(yy, x, x + w - 1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self.span(yy, cx - dx, cx + dx, colour)

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(points)):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % len(points)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], colour)

    def thick_line(self, x0, y0, x1, y1, width, colour):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2.0, colour)

    def rounded_rect(self, x, y, w, h, r, colour):
        self.rect(x + r, y, w - 2 * r, h, colour)
        self.rect(x, y + r, w, h - 2 * r, colour)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, colour)

    def cloud(self, cx, cy, r, colour, shade):
        """One puff of cushion fluff: shaded base, bright lobes."""
        self.ellipse(cx, cy + r * 0.18, r * 1.15, r * 0.72, shade)
        for dx, dy, rr in ((-0.62, 0.08, 0.55), (-0.25, -0.28, 0.68),
                           (0.22, -0.34, 0.74), (0.62, 0.02, 0.56),
                           (0.0, 0.12, 0.72)):
            self.circle(cx + dx * r, cy + dy * r, rr * r, colour)


# Tiny 5x7 bitmap font for the caption (only the glyphs we need).
FONT = {
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "w": [".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "a": [".....", ".....", ".####", "....#", ".####", "#...#", ".####"],
    "s": [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    "n": [".....", ".....", "##.#.", "#..#.", "#...#", "#...#", "#...#"],
    "e": [".....", ".....", ".##..", "#..#.", "#####", "#....", ".###."],
    "v": [".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    "h": ["#....", "#....", "##.#.", "#..#.", "#...#", "#...#", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def draw_text(cv, text, cx, cy, scale, colour):
    width = len(text) * 6 * scale - scale
    x = cx - width / 2.0
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.rect(x + gx * scale, cy + gy * scale,
                            scale, scale, colour)
        x += 6 * scale


def s(value):
    """Scale a 1024-space coordinate into supersampled space."""
    return value * SS


def draw_scene():
    cv = Canvas(W, H, WALL)
    rng = random.Random(20261216)

    # Room: wall, skirting, floorboards, rug.
    cv.rect(0, s(700), W, H - s(700), FLOOR)
    for i in range(6):
        cv.rect(0, s(700 + i * 56), W, s(4), FLOOR_DARK)
    cv.rect(0, s(688), W, s(14), WALL_SHADE)
    cv.ellipse(s(512), s(905), s(430), s(105), RUG_EDGE)
    cv.ellipse(s(512), s(898), s(412), s(96), RUG)
    # Framed picture, knocked crooked by the incident.
    cv.polygon([(s(96), s(120)), (s(300), s(96)), (s(312), s(268)),
                (s(108), s(292))], INK)
    cv.polygon([(s(112), s(132)), (s(288), s(112)), (s(298), s(256)),
                (s(122), s(276))], (186, 220, 226))
    cv.circle(s(238), s(158), s(26), TAG)
    cv.polygon([(s(122), s(276)), (s(196), s(196)), (s(252), s(250)),
                (s(276), s(222)), (s(298), s(256))], (110, 168, 120))

    # Sofa: back, arms, seat, legs.
    cv.rounded_rect(s(150), s(300), s(724), s(300), s(56), SOFA_DARK)
    cv.rounded_rect(s(168), s(316), s(688), s(268), s(48), SOFA)
    cv.rounded_rect(s(120), s(430), s(130), s(260), s(52), SOFA_DARK)
    cv.rounded_rect(s(774), s(430), s(130), s(260), s(52), SOFA_DARK)
    cv.rounded_rect(s(136), s(444), s(100), s(230), s(44), SOFA_LIGHT)
    cv.rounded_rect(s(788), s(444), s(100), s(230), s(44), SOFA_LIGHT)
    cv.rounded_rect(s(236), s(540), s(552), s(140), s(40), SOFA_LIGHT)
    cv.rect(s(220), s(676), s(584), s(26), SOFA_DARK)
    for lx in (196, 796):
        cv.rect(s(lx), s(700), s(30), s(46), INK)

    # The crime scene: two torn cushions with fluff bursting out.
    for cx, cy in ((322, 442), (702, 442)):
        cv.rounded_rect(s(cx - 128), s(cy - 112), s(256), s(224),
                        s(38), SOFA_LIGHT)
        cv.polygon([(s(cx - 84), s(cy - 40)), (s(cx - 18), s(cy - 84)),
                    (s(cx + 26), s(cy - 30)), (s(cx + 88), s(cy - 66)),
                    (s(cx + 66), s(cy + 30)), (s(cx + 96), s(cy + 84)),
                    (s(cx + 8), s(cy + 58)), (s(cx - 40), s(cy + 96)),
                    (s(cx - 78), s(cy + 34))], TEAR)
        cv.cloud(s(cx), s(cy - 6), s(58), FLUFF, FLUFF_SHADE)
        cv.cloud(s(cx - 78), s(cy + 58), s(40), FLUFF, FLUFF_SHADE)
        cv.cloud(s(cx + 80), s(cy + 54), s(42), FLUFF, FLUFF_SHADE)

    # Fluff in the air and all over the floor.
    for _ in range(46):
        x = rng.uniform(70, 954)
        y = rng.uniform(150, 640)
        if 400 < x < 624 and 300 < y < 760:
            continue  # keep the dog's silhouette clean
        cv.cloud(s(x), s(y), s(rng.uniform(13, 34)), FLUFF, FLUFF_SHADE)
    for _ in range(30):
        x = rng.uniform(60, 964)
        y = rng.uniform(716, 968)
        cv.cloud(s(x), s(y), s(rng.uniform(20, 52)), FLUFF, FLUFF_SHADE)
    # A heroic pile the dog sits in.
    for dx, dy, r in ((-190, 856, 74), (-96, 884, 86), (0, 896, 92),
                      (104, 884, 84), (196, 854, 70), (-150, 812, 54),
                      (152, 810, 54)):
        cv.cloud(s(512 + dx), s(dy), s(r), FLUFF, FLUFF_SHADE)

    draw_dog(cv)

    # A few hero puffs in front of the paws, plus one on the head.
    cv.cloud(s(392), s(902), s(46), FLUFF, FLUFF_SHADE)
    cv.cloud(s(640), s(906), s(50), FLUFF, FLUFF_SHADE)
    cv.cloud(s(588), s(330), s(34), FLUFF, FLUFF_SHADE)

    draw_text(cv, "I was never here.", s(512), s(42), s(7), INK)
    return cv


def draw_dog(cv):
    """Golden retriever, sitting proudly, denying everything."""
    cx = 512
    # Tail sweeping out to the right, feathered and pleased with itself.
    cv.thick_line(s(cx + 96), s(838), s(cx + 252), s(872), s(58), DOG_DARK)
    cv.thick_line(s(cx + 110), s(826), s(cx + 258), s(856), s(40), DOG)
    cv.ellipse(s(cx + 258), s(852), s(44), s(28), DOG_LIGHT)
    # Haunches and body.
    cv.ellipse(s(cx - 118), s(812), s(88), s(96), DOG_DARK)
    cv.ellipse(s(cx + 118), s(812), s(88), s(96), DOG_DARK)
    cv.ellipse(s(cx), s(700), s(152), s(190), DOG)
    cv.ellipse(s(cx), s(742), s(104), s(146), DOG_LIGHT)
    cv.ellipse(s(cx), s(768), s(72), s(112), CREAM)
    # Front legs planted neatly, paws together: a very good dog.
    for dx in (-56, 56):
        cv.rounded_rect(s(cx + dx - 30), s(700), s(60), s(176), s(28), DOG)
        cv.ellipse(s(cx + dx), s(884), s(46), s(28), DOG_LIGHT)
        for toe in (-16, 0, 16):
            cv.thick_line(s(cx + dx + toe), s(872), s(cx + dx + toe),
                          s(896), s(5), DOG_DARK)
    # Hind paws peeking out at the sides.
    cv.ellipse(s(cx - 168), s(884), s(52), s(28), DOG_LIGHT)
    cv.ellipse(s(cx + 168), s(884), s(52), s(28), DOG_LIGHT)

    # Head: proud, chin up.
    cv.ellipse(s(cx), s(438), s(138), s(128), DOG)
    cv.ellipse(s(cx), s(398), s(112), s(92), DOG_LIGHT)
    # Floppy ears.
    cv.ellipse(s(cx - 126), s(452), s(52), s(104), DOG_DARK)
    cv.ellipse(s(cx + 126), s(452), s(52), s(104), DOG_DARK)
    cv.ellipse(s(cx - 118), s(462), s(34), s(82), DOG)
    cv.ellipse(s(cx + 118), s(462), s(34), s(82), DOG)
    # Muzzle, nose, and the smallest innocent smile.
    cv.ellipse(s(cx), s(512), s(84), s(62), CREAM)
    cv.ellipse(s(cx), s(482), s(34), s(24), NOSE)
    cv.ellipse(s(cx - 12), s(474), s(11), s(7), (150, 116, 104))
    cv.thick_line(s(cx), s(504), s(cx), s(526), s(7), INK)
    cv.thick_line(s(cx), s(526), s(cx - 30), s(542), s(7), INK)
    cv.thick_line(s(cx), s(526), s(cx + 30), s(542), s(7), INK)
    # Tongue tip, because butter would not melt.
    cv.ellipse(s(cx + 26), s(552), s(17), s(24), TONGUE)
    # Eyes glancing sideways, away from the sofa. Raised brows.
    for dx in (-58, 58):
        cv.ellipse(s(cx + dx), s(430), s(21), s(25), (255, 255, 255))
        cv.circle(s(cx + dx + 9), s(428), s(12), INK)
        cv.circle(s(cx + dx + 13), s(423), s(4), (255, 255, 255))
        cv.thick_line(s(cx + dx - 26), s(388), s(cx + dx + 24), s(380),
                      s(10), DOG_DARK)
    # Rosy cheeks and a red collar with a gold tag.
    cv.ellipse(s(cx - 104), s(500), s(26), s(16), (244, 170, 140))
    cv.ellipse(s(cx + 104), s(500), s(26), s(16), (244, 170, 140))
    cv.polygon([(s(cx - 96), s(548)), (s(cx + 96), s(548)),
                (s(cx + 84), s(590)), (s(cx - 84), s(590))], COLLAR)
    cv.circle(s(cx), s(604), s(19), TAG)
    cv.circle(s(cx), s(604), s(19), TAG)
    cv.circle(s(cx - 6), s(597), s(5), (255, 236, 160))


def downsample(cv):
    """Box-downsample the supersampled canvas to SIZE x SIZE rows."""
    rows = []
    for y in range(SIZE):
        top = cv.rows[2 * y]
        bottom = cv.rows[2 * y + 1]
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = x * 6
            o = x * 3
            for ch in range(3):
                row[o + ch] = (top[i + ch] + top[i + 3 + ch]
                               + bottom[i + ch] + bottom[i + 3 + ch]) // 4
        rows.append(bytes(row))
    return rows


def encode_png(rows):
    """Encode RGB rows as a PNG using only zlib and struct."""
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def output_path():
    """First writable candidate wins: env override, /output, ./output."""
    candidates = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if env_dir:
        candidates.append(os.path.expanduser(env_dir))
    candidates += ["/output", os.path.join(os.getcwd(), "output")]
    for base in dict.fromkeys(candidates):
        try:
            os.makedirs(base, exist_ok=True)
        except OSError:
            continue
        if os.path.isdir(base) and os.access(base, os.W_OK | os.X_OK):
            return os.path.join(base, "entry.png")
    raise OSError("no writable output directory")


def main():
    png = encode_png(downsample(draw_scene()))
    if len(png) > 1024 * 1024:
        raise ValueError("PNG over the 1 MiB gate: %d bytes" % len(png))
    path = output_path()
    tmp_path = path + ".tmp"
    with open(tmp_path, "wb") as fh:
        fh.write(png)
    os.replace(tmp_path, path)
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
