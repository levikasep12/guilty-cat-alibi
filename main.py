#!/usr/bin/env python3
"""Caught red-handed: a dramatically guilty cat beside a knocked-over mug.

Pure standard library. Draws a flat-shape 1024x1024 scene into a pixel
buffer (2x supersampled) and writes it as a deterministic PNG.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
PW, PH = W * SS, H * SS
pixels = bytearray(PW * PH * 3)


def put(x, y, color):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        pixels[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            put(x, y, color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = max(rx, ry) + 2
    for y in range(int((cy - ext) * SS), int((cy + ext) * SS)):
        for x in range(int((cx - ext) * SS), int((cx + ext) * SS)):
            dx, dy = x / SS - cx, y / SS - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                put(x, y, color)


def polygon(points, color):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        py = y / SS
        for x in range(int(min(xs) * SS), int(max(xs) * SS) + 1):
            px = x / SS
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > py) != (yj > py):
                    if px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                        inside = not inside
                j = i
            if inside:
                put(x, y, color)


def line(x0, y0, x1, y1, width, color):
    ext = width / 2 + 2
    for y in range(int((min(y0, y1) - ext) * SS), int((max(y0, y1) + ext) * SS) + 1):
        for x in range(int((min(x0, x1) - ext) * SS), int((max(x0, x1) + ext) * SS) + 1):
            px, py = x / SS, y / SS
            dx, dy = x1 - x0, y1 - y0
            t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy)))
            if math.hypot(px - (x0 + t * dx), py - (y0 + t * dy)) <= width / 2:
                put(x, y, color)


def arc(cx, cy, r, a0, a1, width, color):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


# 5x7 bitmap font, only the glyphs the captions need.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    " ": ["....."] * 7,
}


def text(s, cx, y, scale, color):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, color)
        x += 6 * scale


# palette
WALL = (250, 231, 196)
WALL2 = (244, 214, 168)
TABLE = (176, 116, 72)
TABLE_D = (146, 90, 52)
INK = (58, 38, 30)
ORANGE = (240, 140, 52)
ORANGE_D = (205, 102, 34)
CREAM = (255, 240, 214)
PINK = (244, 150, 150)
COFFEE = (92, 52, 30)
COFFEE_L = (128, 78, 44)
TEAL = (38, 150, 152)
TEAL_D = (26, 112, 116)
WHITE = (255, 252, 244)
RED = (205, 62, 52)


def scene():
    # wall and tabletop
    rect(0, 0, W, 760, WALL)
    for i in range(6):
        rect(0, 120 + i * 118, W, 126 + i * 118, WALL2)
    rect(0, 760, W, H, TABLE)
    for i in range(4):
        rect(0, 760 + i * 68, W, 766 + i * 68, TABLE_D)
    rect(0, 752, W, 764, TABLE_D)
    # hanging picture, tilted by the crime
    polygon([(96, 84), (300, 60), (318, 238), (112, 264)], INK)
    polygon([(112, 98), (288, 76), (302, 224), (126, 248)], (188, 222, 226))
    ellipse(208, 150, 34, 34, (250, 205, 80))
    polygon([(126, 248), (196, 168), (250, 248)], (110, 170, 120))
    polygon([(196, 248), (258, 182), (302, 224), (302, 248)], (84, 146, 104))

    # coffee spill first, so the cat and mug sit in it
    ellipse(760, 862, 230, 52, COFFEE)
    ellipse(700, 838, 150, 40, COFFEE)
    ellipse(880, 900, 120, 34, COFFEE)
    ellipse(760, 856, 180, 36, COFFEE_L)
    for (x, y, r) in [(560, 884, 16), (612, 916, 11), (950, 842, 13),
                      (520, 842, 9), (905, 796, 8), (660, 792, 7)]:
        ellipse(x, y, r, r * 0.55, COFFEE)
    # guilty paw prints escaping the puddle
    for (x, y, a) in [(548, 930, -0.4), (472, 962, -0.2), (398, 986, -0.5)]:
        ellipse(x, y, 20, 15, COFFEE, a)
        for dx, dy in [(-22, -18), (-7, -26), (9, -26), (23, -17)]:
            ellipse(x + dx, y + dy, 7, 9, COFFEE, a)

    # puffed tail curling up behind the cat, stripes and all
    arc(560, 700, 150, -0.4, 2.2, 74, ORANGE)
    arc(560, 700, 150, -0.4, 2.2, 74, ORANGE)
    for a in (0.15, 0.75, 1.35, 1.95):
        x = 560 + 150 * math.cos(a)
        y = 700 + 150 * math.sin(a)
        line(x - 26 * math.cos(a), y - 26 * math.sin(a),
             x + 26 * math.cos(a), y + 26 * math.sin(a), 17, ORANGE_D)
    ellipse(560 + 150 * math.cos(-0.4), 700 + 150 * math.sin(-0.4), 34, 34, CREAM)

    # body
    ellipse(392, 668, 188, 196, ORANGE)
    ellipse(392, 724, 116, 132, CREAM)
    for (x, y, a) in [(252, 600, 0.5), (244, 676, 0.35), (532, 612, -0.5), (540, 690, -0.35)]:
        line(x - 30, y, x + 30, y + 26 * a, 16, ORANGE_D)
    # hind paws splayed
    ellipse(258, 852, 74, 34, ORANGE, 0.25)
    ellipse(526, 852, 74, 34, ORANGE, -0.25)
    for bx in (222, 258, 294, 490, 526, 562):
        line(bx, 832, bx, 862, 6, ORANGE_D)

    # raised innocent paw (left), still mid-wave
    line(272, 640, 168, 500, 66, ORANGE)
    ellipse(160, 478, 48, 56, ORANGE, -0.3)
    ellipse(160, 492, 26, 30, PINK, -0.3)
    for (x, y) in [(122, 448), (150, 434), (180, 440), (202, 462)]:
        ellipse(x, y, 11, 14, PINK)
    # the other paw, caught reaching toward the mug, dripping coffee
    line(506, 664, 640, 742, 62, ORANGE)
    ellipse(660, 754, 52, 40, ORANGE, 0.5)
    for (x, y) in [(640, 782), (672, 788), (700, 776)]:
        ellipse(x, y, 12, 10, PINK)
    ellipse(664, 730, 30, 20, COFFEE, 0.5)
    line(664, 756, 664, 800, 9, COFFEE)
    ellipse(664, 812, 10, 14, COFFEE)
    ellipse(452, 700, 13, 18, COFFEE)
    ellipse(420, 752, 9, 12, COFFEE)

    # head: ears flattened sideways in pure guilt
    polygon([(238, 330), (120, 268), (196, 430)], ORANGE)
    polygon([(546, 330), (664, 268), (588, 430)], ORANGE)
    polygon([(228, 342), (158, 300), (204, 404)], PINK)
    polygon([(556, 342), (626, 300), (580, 404)], PINK)
    ellipse(392, 420, 196, 172, ORANGE)
    for dx in (-64, 0, 64):
        line(392 + dx, 262, 392 + dx, 312, 17, ORANGE_D)
    ellipse(392, 512, 108, 74, CREAM)
    # worried brows
    line(268, 352, 348, 330, 15, INK)
    line(516, 352, 436, 330, 15, INK)
    # huge eyes, pupils slid hard toward the mug
    ellipse(312, 414, 56, 66, WHITE)
    ellipse(472, 414, 56, 66, WHITE)
    ellipse(340, 420, 26, 36, INK)
    ellipse(500, 420, 26, 36, INK)
    ellipse(350, 404, 9, 12, WHITE)
    ellipse(510, 404, 9, 12, WHITE)
    # nose and a wobbling mouth
    polygon([(372, 492), (412, 492), (392, 514)], RED)
    arc(368, 516, 26, 0.15 * math.pi, 0.95 * math.pi, 8, INK)
    arc(416, 516, 26, 0.05 * math.pi, 0.85 * math.pi, 8, INK)
    # one fang of shame
    polygon([(356, 534), (372, 534), (364, 560)], WHITE)
    # drooping whiskers
    for (x0, y0, x1, y1) in [(282, 500, 158, 478), (282, 526, 164, 540),
                             (286, 550, 190, 596), (502, 500, 626, 478),
                             (502, 526, 620, 540), (498, 550, 594, 596)]:
        line(x0, y0, x1, y1, 6, INK)
    # sweat drops of a liar
    for (x, y) in [(196, 356), (588, 340), (620, 420)]:
        ellipse(x, y, 13, 19, (120, 196, 232))
        polygon([(x - 12, y - 6), (x + 12, y - 6), (x, y - 34)], (120, 196, 232))

    # the mug, on its side, handle up, last drops escaping
    polygon([(726, 724), (902, 760), (888, 862), (712, 826)], TEAL)
    polygon([(726, 724), (902, 760), (896, 796), (720, 762)], TEAL_D)
    ellipse(719, 775, 26, 54, COFFEE, 0.12)
    ellipse(719, 775, 15, 38, COFFEE_L, 0.12)
    arc(816, 712, 52, math.pi * 1.02, math.pi * 1.98, 26, TEAL)
    text("CAT", 812, 786, 5, WHITE)
    line(700, 806, 664, 838, 10, COFFEE)
    line(706, 838, 680, 862, 8, COFFEE)
    # the incriminating paw, redrawn in front of the mug rim, still wet
    ellipse(668, 752, 54, 42, ORANGE, 0.5)
    for (x, y) in [(636, 726), (668, 716), (700, 728)]:
        ellipse(x, y, 13, 11, PINK)
    ellipse(668, 758, 30, 20, COFFEE, 0.5)
    line(650, 782, 650, 826, 9, COFFEE)
    ellipse(650, 838, 10, 14, COFFEE)
    line(688, 780, 688, 812, 8, COFFEE)
    ellipse(688, 822, 9, 12, COFFEE)

    # speech bubble: the alibi
    ellipse(748, 186, 252, 112, WHITE)
    polygon([(584, 266), (520, 344), (656, 286)], WHITE)
    text("I WAS", 748, 118, 10, INK)
    text("FRAMED.", 748, 206, 9, RED)

    # caption sign along the bottom
    rect(112, 946, 912, 1006, INK)
    text("IT WAS LIKE THAT WHEN I GOT HERE", 512, 962, 4, CREAM)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * PW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += pixels[i]
                    g += pixels[i + 1]
                    b += pixels[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    scene()
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png")
    except OSError:
        os.makedirs(os.path.join(here, "output"), exist_ok=True)
        write_png(os.path.join(here, "output", "entry.png"))


if __name__ == "__main__":
    main()
