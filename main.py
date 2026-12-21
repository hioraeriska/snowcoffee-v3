#!/usr/bin/env python3
"""Ticket 42, Still Smiling.

One square image: a giant, gently melting snowman waits in a cafe queue
for hot coffee -- sleepy bear and penguin behind him, a reindeer ahead
placing an endless phone order, and a barista cat at the counter.
Pure standard library rasterizer; deterministic 1024x1024 PNG output.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor for anti-aliasing
W = SIZE * SS
H = SIZE * SS
BUF = bytearray(W * H * 3)

# ---------------------------------------------------------------- palette
CREAM = (250, 238, 214)
WALL_TOP = (248, 226, 188)
WALL_BOT = (233, 190, 140)
WOOD = (146, 94, 58)
WOOD_D = (110, 66, 38)
WOOD_L = (178, 124, 80)
FLOOR = (160, 108, 66)
INK = (74, 48, 36)
NIGHT = (38, 54, 96)
NIGHT_L = (66, 92, 140)
SNOW = (252, 253, 255)
SNOW_SH = (196, 220, 240)
ICE = (168, 208, 236)
CARROT = (240, 122, 36)
CARROT_D = (205, 92, 24)
RED = (205, 52, 52)
RED_D = (164, 36, 42)
TEAL = (38, 150, 150)
TEAL_D = (26, 116, 120)
PINK = (248, 168, 172)
GOLD = (244, 190, 72)
GREEN = (70, 140, 84)
CHALK = (52, 78, 70)
BROWN = (150, 104, 70)
BROWN_D = (116, 78, 50)
TAN = (222, 186, 142)
CAT = (244, 160, 84)
CAT_D = (216, 124, 56)
NAVY = (44, 54, 84)
SILVER = (198, 206, 214)
SILVER_D = (140, 150, 162)
COFFEE = (96, 58, 34)
GLASS = (205, 232, 244)


def _set_span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    BUF[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x, y, w, h, color):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
    for yy in range(y0, y1 + 1):
        _set_span(yy, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _set_span(yy, int(cx - dx), int(cx + dx), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    pts = [(p[0] * SS, p[1] * SS) for p in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _set_span(yy, int(nodes[i]), int(nodes[i + 1]), color)


def line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(cx, cy, r, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, color)


def steam(x, y, height, color=(226, 238, 246), width=7):
    steps = 26
    for i in range(steps + 1):
        t = i / steps
        circle(x + 13 * math.sin(t * 5.2), y - height * t,
               width * (0.55 + 0.45 * t), color)


def heart(cx, cy, s, color):
    circle(cx - s * 0.42, cy - s * 0.25, s * 0.48, color)
    circle(cx + s * 0.42, cy - s * 0.25, s * 0.48, color)
    polygon([(cx - s * 0.86, cy - s * 0.05), (cx + s * 0.86, cy - s * 0.05),
             (cx, cy + s * 0.95)], color)


# ------------------------------------------------------------------- text
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    " ": ["....."] * 7,
}


def text(x, y, s, scale, color):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, px in enumerate(row):
                if px == "#":
                    rect(cx + col_i * scale, y + row_i * scale,
                         scale, scale, color)
        cx += 6 * scale
    return cx


def text_centered(cx, y, s, scale, color):
    width = len(s) * 6 * scale - scale
    text(cx - width / 2, y, s, scale, color)


# ------------------------------------------------------------------ scene
def background():
    for yy in range(H):
        t = yy / H
        color = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        _set_span(yy, 0, W - 1, color)
    # floor
    rect(0, 806, SIZE, SIZE - 806, FLOOR)
    for i in range(7):
        rect(0, 806 + i * 32, SIZE, 4, WOOD_D)
    for i in range(9):
        rect(i * 128 + (40 if i % 2 else 0), 806, 4, SIZE - 806, WOOD)
    rect(0, 800, SIZE, 8, WOOD_D)


def window():
    rrect(36, 84, 272, 356, 14, WOOD_D)
    rect(52, 100, 240, 324, NIGHT)
    circle(238, 156, 30, (250, 240, 196))
    circle(224, 148, 26, NIGHT)
    for i in range(46):
        sx = 62 + (i * 67) % 220
        sy = 112 + (i * 41) % 296
        circle(sx, sy, 2.6 if i % 3 else 4, SNOW)
    ellipse(110, 430, 90, 26, SNOW)
    ellipse(240, 436, 80, 22, SNOW_SH)
    rect(164, 100, 10, 324, WOOD_D)
    rect(52, 252, 240, 10, WOOD_D)
    rrect(28, 432, 288, 20, 8, WOOD)
    ellipse(90, 434, 60, 10, SNOW)
    ellipse(250, 434, 52, 9, SNOW)


def string_lights():
    for (x0, x1, sag) in ((0, 520, 66), (500, 1024, 58)):
        prev = None
        for i in range(41):
            t = i / 40
            x = x0 + (x1 - x0) * t
            y = 18 + sag * 4 * t * (1 - t)
            if prev:
                line(prev[0], prev[1], x, y, 3, INK)
            prev = (x, y)
        bulb_colors = [GOLD, RED, TEAL, PINK, (150, 200, 120)]
        for i in range(1, 10):
            t = i / 10
            x = x0 + (x1 - x0) * t
            y = 18 + sag * 4 * t * (1 - t)
            c = bulb_colors[i % len(bulb_colors)]
            circle(x, y + 16, 17, tuple(min(255, v + 70) for v in c))
            rect(x - 4, y, 8, 10, INK)
            circle(x, y + 18, 10, c)
            circle(x - 3, y + 14, 3, SNOW)


def signs():
    # hanging COFFEE sign
    line(420, 40, 440, 84, 4, INK)
    line(660, 40, 640, 84, 4, INK)
    rrect(398, 82, 284, 84, 16, WOOD_D)
    rrect(410, 94, 260, 60, 12, (84, 52, 34))
    text_centered(540, 104, "COFFEE", 6, (252, 226, 170))
    # menu chalkboard
    rrect(756, 92, 232, 216, 12, WOOD_D)
    rect(770, 106, 204, 188, CHALK)
    text_centered(872, 120, "HOT", 5, CREAM)
    text_centered(872, 162, "COFFEE", 4, (252, 226, 170))
    for i in range(3):
        y = 214 + i * 26
        rect(792, y, 92 - i * 14, 6, (214, 228, 218))
        for d in range(4):
            circle(902 + d * 13, y + 3, 2.4, (214, 228, 218))
        rect(956, y, 4, 12, CREAM)
    # clock
    circle(700, 150, 44, WOOD_D)
    circle(700, 150, 37, CREAM)
    for i in range(12):
        a = i * math.pi / 6
        circle(700 + 30 * math.cos(a), 150 + 30 * math.sin(a), 2.6, INK)
    line(700, 150, 700, 124, 6, INK)
    line(700, 150, 718, 160, 6, RED_D)
    circle(700, 150, 5, INK)


def cup(x, y, s, body=SNOW, mark=None):
    """Mug centred at (x, y); s = half width."""
    polygon([(x - s, y - s * 0.8), (x + s, y - s * 0.8),
             (x + s * 0.78, y + s * 0.85), (x - s * 0.78, y + s * 0.85)],
            INK)
    polygon([(x - s + 4, y - s * 0.8 + 4), (x + s - 4, y - s * 0.8 + 4),
             (x + s * 0.78 - 3, y + s * 0.85 - 4),
             (x - s * 0.78 + 3, y + s * 0.85 - 4)], body)
    arc(x + s + s * 0.28, y, s * 0.42, -1.25, 1.25, 8, INK)
    ellipse(x, y - s * 0.8 + 5, s - 6, s * 0.24, COFFEE)
    if mark == "?":
        text_centered(x, y - s * 0.42, "?", max(3, int(s / 9)), RED)
    elif mark == "heart":
        heart(x, y + s * 0.12, s * 0.42, RED)


def counter_and_cat():
    # barista cat behind counter
    cx, cy = 862, 452
    polygon([(cx - 52, cy - 34), (cx - 44, cy - 92), (cx - 8, cy - 52)], CAT)
    polygon([(cx + 52, cy - 34), (cx + 44, cy - 92), (cx + 8, cy - 52)], CAT)
    polygon([(cx - 44, cy - 44), (cx - 40, cy - 76), (cx - 18, cy - 50)], PINK)
    polygon([(cx + 44, cy - 44), (cx + 40, cy - 76), (cx + 18, cy - 50)], PINK)
    ellipse(cx, cy, 62, 56, INK)
    ellipse(cx, cy, 58, 52, CAT)
    for dx in (-26, 0, 26):
        line(cx + dx, cy - 50, cx + dx, cy - 34, 7, CAT_D)
    arc(cx - 24, cy - 6, 11, 0.25, math.pi - 0.25, 6, INK)   # happy eyes
    arc(cx + 24, cy - 6, 11, 0.25, math.pi - 0.25, 6, INK)
    polygon([(cx - 7, cy + 10), (cx + 7, cy + 10), (cx, cy + 19)], RED)
    arc(cx - 9, cy + 16, 9, 0.2, math.pi * 0.85, 5, INK)
    arc(cx + 9, cy + 16, 9, math.pi * 0.15, math.pi - 0.2, 5, INK)
    for sgn in (-1, 1):
        for dy in (-4, 6):
            line(cx + sgn * 34, cy + 12 + dy, cx + sgn * 66, cy + 6 + dy * 2,
                 3, INK)
    ellipse(cx - 40, cy + 22, 12, 8, PINK)
    ellipse(cx + 40, cy + 22, 12, 8, PINK)
    # apron body
    polygon([(cx - 52, 640), (cx - 40, cy + 46), (cx + 40, cy + 46),
             (cx + 52, 640)], GREEN)
    polygon([(cx - 20, 640), (cx - 14, cy + 62), (cx + 14, cy + 62),
             (cx + 20, 640)], CREAM)
    heart(cx, cy + 96, 16, RED)
    # paw offering a steaming cup toward the queue, held high and clear
    line(cx - 44, cy + 70, cx - 92, cy + 52, 24, CAT)
    circle(cx - 96, cy + 50, 16, CAT)
    cup(cx - 104, cy + 30, 30, SNOW, "heart")
    steam(cx - 112, cy - 4, 52)
    steam(cx - 94, cy - 4, 64)

    # counter body
    rect(742, 624, 282, 282, WOOD)
    rect(742, 624, 282, 18, WOOD_L)
    for i in range(3):
        rrect(762 + i * 88, 664, 70, 210, 10, WOOD_D)
        rrect(770 + i * 88, 672, 54, 194, 8, WOOD_L)
    rrect(728, 596, 296, 34, 10, (96, 60, 38))
    rrect(728, 596, 296, 14, 7, (196, 146, 98))

    # pastry dome on the counter: croissants under a glass outline
    ellipse(806, 596, 54, 11, SILVER)
    for dx, c in ((-28, (232, 160, 84)), (0, (240, 176, 96)),
                  (28, (226, 148, 76))):
        ellipse(806 + dx, 578, 25, 16, c)
        arc(806 + dx, 576, 14, math.pi * 1.05, math.pi * 1.95, 5, WOOD)
        circle(806 + dx - 8, 570, 4, (255, 220, 170))
    arc(806, 594, 58, math.pi * 1.02, math.pi * 1.98, 7, GLASS)
    line(750, 590, 752, 556, 6, GLASS)
    line(862, 590, 860, 556, 6, GLASS)
    arc(782, 548, 26, math.pi * 1.15, math.pi * 1.55, 6, SNOW)
    circle(806, 530, 9, GOLD)
    circle(803, 527, 3, (255, 236, 180))

    # espresso machine
    rrect(896, 470, 116, 128, 14, SILVER_D)
    rrect(904, 478, 100, 112, 10, SILVER)
    rect(904, 478, 100, 26, (84, 92, 104))
    circle(928, 491, 9, CREAM)
    line(928, 491, 934, 485, 3, RED)
    for dx in (-6, 18, 42):
        circle(954 + dx, 491, 5, RED if dx == 18 else GREEN)
    rect(930, 522, 48, 16, INK)
    line(954, 538, 954, 562, 7, COFFEE)
    cup(954, 576, 20, SNOW)
    steam(948, 548, 40, width=5)
    line(1004, 520, 1018, 566, 8, SILVER_D)
    steam(1018, 560, 34, width=5)
    for dx in (-34, 0, 34):
        rrect(954 + dx - 13, 442, 26, 20, 5, SNOW)
        ellipse(954 + dx, 443, 13, 5, COFFEE)


def bear():
    cx = 158
    ellipse(cx, 700, 96, 132, INK)
    ellipse(cx, 700, 92, 128, BROWN)
    ellipse(cx, 726, 56, 88, TAN)
    circle(cx - 62, 452, 30, INK)
    circle(cx + 62, 452, 30, INK)
    circle(cx - 62, 452, 26, BROWN)
    circle(cx + 62, 452, 26, BROWN)
    circle(cx - 62, 452, 13, TAN)
    circle(cx + 62, 452, 13, TAN)
    ellipse(cx, 516, 84, 78, INK)
    ellipse(cx, 516, 80, 74, BROWN)
    ellipse(cx, 552, 42, 32, TAN)
    ellipse(cx, 536, 16, 11, INK)
    arc(cx, 546, 16, 0.35, math.pi - 0.35, 5, INK)
    arc(cx - 34, 500, 14, 0.3, math.pi - 0.3, 6, INK)   # sleepy closed eyes
    arc(cx + 34, 500, 14, 0.3, math.pi - 0.3, 6, INK)
    ellipse(cx - 56, 534, 14, 9, PINK)
    ellipse(cx + 56, 534, 14, 9, PINK)
    # drooping arm with empty cup, other paw rubbing eye
    line(cx - 78, 640, cx - 116, 742, 34, BROWN)
    circle(cx - 118, 748, 20, BROWN_D)
    cup(cx - 126, 776, 24, (210, 226, 238))
    line(cx + 76, 632, cx + 52, 540, 32, BROWN)
    circle(cx + 50, 532, 19, BROWN_D)
    ellipse(cx - 52, 842, 40, 18, BROWN_D)
    ellipse(cx + 52, 842, 40, 18, BROWN_D)
    text(64, 196, "Z", 4, (170, 205, 240))
    text(96, 158, "Z", 5, (170, 205, 240))
    text(136, 112, "Z", 6, (205, 228, 250))


def penguin():
    cx, cy = 286, 742
    ellipse(cx, cy, 62, 86, INK)
    ellipse(cx, cy, 58, 82, NAVY)
    ellipse(cx, cy + 22, 38, 58, SNOW)
    circle(cx - 20, cy - 52, 7, INK)
    circle(cx + 20, cy - 52, 7, INK)
    circle(cx - 18, cy - 54, 2.4, SNOW)
    circle(cx + 22, cy - 54, 2.4, SNOW)
    polygon([(cx - 13, cy - 38), (cx + 13, cy - 38), (cx, cy - 20)], CARROT)
    ellipse(cx - 36, cy - 34, 11, 7, PINK)
    ellipse(cx + 36, cy - 34, 11, 7, PINK)
    # scarf
    rrect(cx - 46, cy - 16, 92, 24, 11, RED)
    rrect(cx + 18, cy + 2, 24, 58, 9, RED_D)
    rect(cx + 18, cy + 44, 24, 8, GOLD)
    # flippers, one clutching a coin
    ellipse(cx - 62, cy + 26, 16, 44, NAVY)
    ellipse(cx + 62, cy + 10, 16, 40, NAVY)
    circle(cx + 72, cy + 44, 17, GOLD)
    circle(cx + 72, cy + 44, 12, (250, 208, 104))
    text_centered(cx + 72, cy + 37, "4", 2, WOOD_D)
    ellipse(cx - 28, cy + 92, 24, 10, CARROT)
    ellipse(cx + 28, cy + 92, 24, 10, CARROT)


def reindeer():
    cx = 668
    # antlers
    for sgn in (-1, 1):
        bx = cx + sgn * 34
        line(bx, 330, bx + sgn * 30, 252, 11, WOOD_D)
        line(bx + sgn * 14, 296, bx + sgn * 44, 272, 8, WOOD_D)
        line(bx + sgn * 24, 268, bx + sgn * 22, 232, 8, WOOD_D)
        line(bx + sgn * 30, 252, bx + sgn * 56, 238, 8, WOOD_D)
    # body + legs
    ellipse(cx, 618, 66, 128, INK)
    ellipse(cx, 618, 62, 124, BROWN)
    ellipse(cx + 8, 648, 40, 92, TAN)
    rect(cx - 44, 716, 30, 118, BROWN_D)
    rect(cx + 16, 716, 30, 118, BROWN_D)
    ellipse(cx - 28, 842, 28, 14, INK)
    ellipse(cx + 34, 842, 28, 14, INK)
    # head
    ellipse(cx - 66, 382, 26, 14, BROWN)
    ellipse(cx + 66, 382, 26, 14, BROWN)
    ellipse(cx - 66, 382, 15, 8, PINK)
    ellipse(cx + 66, 382, 15, 8, PINK)
    ellipse(cx, 408, 62, 76, INK)
    ellipse(cx, 408, 58, 72, (186, 138, 96))
    ellipse(cx + 6, 458, 40, 34, TAN)
    circle(cx + 30, 442, 17, RED)
    circle(cx + 24, 436, 6, (255, 190, 190))
    circle(cx - 26, 396, 8, INK)                       # eye on phone
    circle(cx - 23, 393, 3, SNOW)
    arc(cx - 26, 376, 15, math.pi * 1.15, math.pi * 1.8, 6, INK)
    ellipse(cx - 44, 436, 13, 8, PINK)
    # green scarf
    rrect(cx - 52, 478, 104, 28, 13, GREEN)
    rrect(cx - 48, 500, 26, 66, 10, (54, 116, 68))
    rect(cx - 48, 548, 26, 8, GOLD)
    # arm holding phone up, other hoof gesturing "and another..."
    line(cx + 48, 566, cx + 96, 500, 26, BROWN)
    circle(cx + 98, 496, 15, BROWN_D)
    rrect(cx + 84, 428, 34, 62, 7, INK)
    rrect(cx + 89, 436, 24, 42, 4, (178, 224, 240))
    cup(cx + 101, 456, 8, SNOW)
    line(cx - 52, 576, cx - 104, 532, 26, BROWN)
    circle(cx - 108, 528, 15, BROWN_D)
    # speech bubble: endless order cup + cup + ...
    rrect(724, 196, 196, 78, 24, SNOW)
    polygon([(748, 268), (776, 268), (742, 306)], SNOW)
    cup(762, 236, 18, SNOW)
    text(786, 219, "+", 5, RED)
    cup(838, 236, 18, SNOW)
    text(862, 219, "+", 5, RED)
    for i in range(3):
        circle(902 + i * 16, 240, 5, INK)


def thought_bubble():
    for (x, y, r) in ((238, 196, 52), (300, 168, 62), (362, 196, 50),
                      (300, 222, 56), (252, 226, 40), (352, 228, 38)):
        circle(x, y, r, SNOW)
    circle(392, 272, 20, SNOW)
    circle(420, 306, 13, SNOW)
    cup(300, 202, 40, (255, 246, 230), "heart")
    steam(288, 156, 44, color=(190, 214, 232))
    steam(312, 156, 54, color=(190, 214, 232))


def snowman():
    cx = 420
    # puddle first (under body)
    ellipse(cx, 912, 272, 40, ICE)
    ellipse(cx - 30, 906, 220, 30, (196, 228, 248))
    ellipse(cx - 120, 900, 70, 12, SNOW)
    ellipse(cx + 150, 918, 60, 10, SNOW)
    # red boots poking out of the melt
    for bx, flip in ((cx - 150, -1), (cx + 138, 1)):
        rrect(bx - 26, 838, 52, 52, 12, RED)
        ellipse(bx + flip * 30, 888, 42, 20, RED_D)
        rect(bx - 26, 838, 52, 14, SNOW)
    # belly with crescent shading
    ellipse(cx, 672, 212, 216, INK)
    ellipse(cx, 672, 206, 210, SNOW_SH)
    ellipse(cx - 14, 660, 196, 202, SNOW)
    # head with crescent shading
    ellipse(cx, 352, 152, 146, INK)
    ellipse(cx, 352, 146, 140, SNOW_SH)
    ellipse(cx - 10, 342, 138, 132, SNOW)
    # melt streaks + chin drip
    for dx, ln in ((-120, 90), (96, 120), (150, 70)):
        line(cx + dx, 620, cx + dx - 6, 620 + ln, 13, (206, 232, 248))
        circle(cx + dx - 6, 628 + ln, 10, (206, 232, 248))
    line(cx + 66, 472, cx + 66, 512, 11, (206, 232, 248))
    circle(cx + 66, 520, 11, ICE)
    # earmuffs
    arc(cx, 340, 148, math.pi * 1.08, math.pi * 1.92, 17, RED_D)
    circle(cx - 146, 356, 40, RED)
    circle(cx + 146, 356, 40, RED)
    circle(cx - 146, 356, 26, (232, 96, 96))
    circle(cx + 146, 356, 26, (232, 96, 96))
    circle(cx - 146, 356, 12, PINK)
    circle(cx + 146, 356, 12, PINK)
    # hopeful raised brows, eyes up-right toward the counter cup
    arc(cx - 52, 292, 26, math.pi * 1.12, math.pi * 1.82, 8, INK)
    arc(cx + 58, 288, 26, math.pi * 1.18, math.pi * 1.88, 8, INK)
    circle(cx - 50, 330, 15, INK)
    circle(cx + 60, 326, 15, INK)
    circle(cx - 44, 323, 5.5, SNOW)
    circle(cx + 66, 319, 5.5, SNOW)
    # drooping carrot nose pointing right-down
    polygon([(cx + 8, 356), (cx + 148, 402), (cx + 16, 392)], CARROT)
    line(cx + 52, 368, cx + 58, 388, 6, CARROT_D)
    line(cx + 92, 382, cx + 96, 396, 6, CARROT_D)
    # rosy cheeks + brave smile
    ellipse(cx - 96, 404, 30, 19, PINK)
    ellipse(cx + 108, 398, 26, 17, PINK)
    arc(cx + 18, 402, 58, 0.32, math.pi - 0.75, 9, INK)
    circle(cx - 34, 424, 6, INK)
    # scarf: striped wrap + hanging tail
    rrect(cx - 128, 468, 256, 54, 26, TEAL)
    for i in range(5):
        rect(cx - 84 + i * 42, 474, 18, 42, TEAL_D if i % 2 else GOLD)
    polygon([(cx + 62, 516), (cx + 122, 516), (cx + 112, 668),
             (cx + 56, 652)], TEAL)
    for i in range(3):
        line(cx + 60, 556 + i * 36, cx + 118, 562 + i * 36, 13,
             GOLD if i % 2 else TEAL_D)
    for i in range(4):
        line(cx + 62 + i * 15, 660, cx + 62 + i * 15, 684, 6, TEAL_D)
    # coal buttons
    for by in (584, 656, 728):
        circle(cx - 34, by, 15, INK)
        circle(cx - 39, by - 5, 5, (120, 120, 130))
    # left twig arm holding ticket 42 up high, clear of the bear's face
    line(cx - 176, 612, cx - 248, 470, 13, WOOD_D)
    line(cx - 248, 470, cx - 282, 434, 9, WOOD_D)
    line(cx - 248, 470, cx - 290, 478, 9, WOOD_D)
    polygon([(cx - 322, 372), (cx - 230, 356), (cx - 220, 444),
             (cx - 312, 460)], INK)
    polygon([(cx - 316, 378), (cx - 236, 363), (cx - 227, 438),
             (cx - 307, 453)], (255, 250, 232))
    text(cx - 298, 384, "42", 7, RED_D)
    for i in range(4):
        circle(cx - 308 + i * 24, 366 + (0 if i % 2 else 3), 3.4, WOOD_D)
    # right twig arm holding out the empty mug
    line(cx + 182, 606, cx + 268, 556, 13, WOOD_D)
    line(cx + 268, 556, cx + 298, 522, 9, WOOD_D)
    line(cx + 268, 556, cx + 304, 566, 9, WOOD_D)
    cup(cx + 300, 536, 42, (255, 246, 230), "?")
    # one sad little steam-less wisp: just a drip off the mug
    circle(cx + 300, 600, 7, ICE)


def queue_rope():
    for px in (84, 946):
        rect(px - 7, 872, 14, 118, GOLD)
        circle(px, 862, 17, GOLD)
        circle(px - 5, 856, 6, (255, 230, 160))
        ellipse(px, 994, 34, 12, WOOD_D)
    prev = None
    for i in range(61):
        t = i / 60
        x = 84 + (946 - 84) * t
        y = 884 + 62 * 4 * t * (1 - t)
        if prev:
            line(prev[0], prev[1], x, y, 15, RED_D)
        prev = (x, y)
    prev = None
    for i in range(61):
        t = i / 60
        x = 84 + (946 - 84) * t
        y = 878 + 62 * 4 * t * (1 - t)
        if prev:
            line(prev[0], prev[1], x, y, 7, RED)
        prev = (x, y)


def render():
    background()
    window()
    signs()
    string_lights()
    bear()
    reindeer()
    counter_and_cat()
    snowman()
    penguin()
    thought_bubble()
    queue_rope()
    # scattered snow sparkles on the floor
    for i in range(26):
        sx = 30 + (i * 173) % 960
        sy = 826 + (i * 53) % 170
        circle(sx, sy, 3.2, (255, 240, 214))


def downscale():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        orow = y * SIZE * 3
        for x in range(SIZE):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = orow + 3 * x
            for c in range(3):
                out[o + c] = (BUF[i0 + c] + BUF[i0 + 3 + c] +
                              BUF[i1 + c] + BUF[i1 + 3 + c] + 2) // 4
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale())


if __name__ == "__main__":
    main()
