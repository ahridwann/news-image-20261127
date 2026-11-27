#!/usr/bin/env python3
"""Draw The Daily Globe — Friday, 27 November 2026.

Build-time generator for the make.fun news-image-20261127 entry. Reads
stories.json (the verified story list) and draws a 1024x1024 newspaper front
page to entry.png. Pure Pillow drawing: no network, no timestamps, no
randomness, so two runs produce identical bytes. The entrypoint that runs at
grade time is main.ts (Node stdlib, copy-only); this file only runs locally
to produce entry.png.
"""
import hashlib
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STORIES = os.path.join(HERE, "stories.json")
OUT = os.path.join(HERE, "entry.png")

W, H = 1024, 1024
PAPER = (248, 244, 233)
INK = (26, 26, 26)
RED = (176, 42, 30)
MUTED = (110, 105, 95)
RULE = (180, 175, 165)
LAND = (216, 203, 168)
SEA = (233, 230, 218)
SKY = (178, 198, 214)
SKY_DUSK = (232, 190, 150)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SERIF_B = os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")
SERIF = os.path.join(FONT_DIR, "DejaVuSerif.ttf")
SANS = os.path.join(FONT_DIR, "DejaVuSans.ttf")
SANS_B = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")

_fonts = {}


def F(path, size):
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def tw(draw, text, font):
    """Pixel width of text."""
    return draw.textbbox((0, 0), text, font=font)[2]


def wrap(draw, text, font, max_w):
    """Word-wrap text to a pixel width; returns a list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if tw(draw, trial, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(d, x, y, text, font, fill, max_w, max_lines, spacing=3):
    """Draw wrapped text, truncating with an ellipsis past max_lines.

    Returns the y coordinate just below the last line drawn.
    """
    lines = wrap(d, text, font, max_w)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        # Trim the last line so the ellipsis fits.
        while lines and tw(d, lines[-1] + " …", font) > max_w:
            lines[-1] = lines[-1][:-1].rstrip()
        lines[-1] = lines[-1] + " …"
    lh = font.size + spacing
    for i, line in enumerate(lines):
        d.text((x, y + i * lh), line, font=font, fill=fill)
    return y + len(lines) * lh


def line_height(font, spacing=3):
    return font.size + spacing


# ---------------------------------------------------------------- continents
# Coarse (lon, lat) outlines for a stylised equirectangular world map.
# These are rough atlas shapes, drawn from general geography, not data.

N_AMERICA = [(-168, 66), (-150, 60), (-135, 58), (-125, 48), (-125, 40),
             (-120, 34), (-114, 28), (-108, 24), (-102, 22), (-97, 26),
             (-90, 29), (-85, 30), (-80, 32), (-75, 35), (-70, 42),
             (-65, 45), (-60, 47), (-55, 52), (-60, 55), (-65, 60),
             (-75, 62), (-85, 66), (-95, 69), (-110, 68), (-125, 70),
             (-140, 70), (-155, 71), (-168, 66)]

GREENLAND = [(-55, 60), (-45, 60), (-40, 64), (-32, 68), (-25, 70),
             (-20, 74), (-30, 76), (-45, 76), (-55, 74), (-58, 68)]

S_AMERICA = [(-80, 10), (-75, 12), (-68, 12), (-62, 10), (-55, 5),
             (-50, 0), (-44, -4), (-38, -8), (-35, -10), (-40, -20),
             (-48, -28), (-55, -35), (-62, -39), (-66, -45), (-70, -52),
             (-73, -50), (-73, -40), (-72, -30), (-70, -20), (-75, -15),
             (-80, -8), (-80, 0), (-80, 10)]

AFRICA = [(-17, 15), (-10, 30), (-5, 35), (0, 36), (10, 37), (20, 32),
          (30, 31), (35, 28), (38, 22), (40, 15), (43, 12), (48, 11),
          (51, 10), (48, 5), (42, 0), (40, -5), (40, -12), (35, -18),
          (32, -25), (28, -32), (20, -35), (15, -32), (12, -25),
          (12, -18), (10, -10), (8, -2), (8, 4), (-8, 4), (-13, 8),
          (-17, 15)]

EURASIA = [(-9, 37), (-9, 43), (-2, 48), (1, 51), (5, 54), (8, 57),
           (12, 56), (18, 56), (23, 59), (28, 62), (32, 67), (40, 68),
           (50, 69), (60, 69), (70, 71), (80, 73), (92, 75), (103, 76),
           (113, 74), (123, 73), (133, 72), (143, 72), (153, 70),
           (163, 69), (173, 66), (178, 64), (170, 61), (162, 58),
           (156, 52), (148, 47), (141, 40), (134, 34), (128, 35),
           (123, 39), (119, 32), (113, 23), (108, 17), (104, 9),
           (100, 7), (96, 14), (92, 21), (87, 21), (82, 17), (78, 9),
           (74, 13), (70, 21), (66, 25), (61, 25), (57, 26), (52, 28),
           (48, 30), (43, 28), (39, 21), (35, 15), (32, 12), (36, 12),
           (40, 11), (44, 11), (48, 12), (52, 13), (56, 17), (59, 22),
           (58, 25), (55, 27), (51, 29), (47, 30), (43, 32), (39, 34),
           (35, 36), (31, 36), (27, 37), (23, 38), (19, 39), (15, 40),
           (11, 41), (7, 39), (3, 37), (-1, 36), (-6, 36), (-9, 37)]

AUSTRALIA = [(114, -22), (114, -30), (115, -35), (120, -34), (125, -32),
             (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
             (153, -32), (153, -27), (150, -23), (146, -19), (142, -15),
             (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
             (126, -14), (122, -17), (118, -20), (114, -22)]

# Small islands drawn as dots: (lon, lat, radius_px_at_map_scale)
ISLANDS = [( -3, 54, 3), (139, 37, 3), (174, -41, 3), (47, -19, 2),
           (100, 13, 2), (55, -5, 2)]

CONTINENTS = [N_AMERICA, GREENLAND, S_AMERICA, AFRICA, EURASIA, AUSTRALIA]

# ---------------------------------------------------------------- hero art
# Each scene is drawn on its own image and pasted in clipped, so art never
# spills past its frame. Flat newspaper-illustration style, muted palette.

def _star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)


def art_parliament(im):
    """A parliament house with a ballot box: an election decided."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=SKY)
    d.ellipse([w - 58, 12, w - 30, 40], fill=(240, 220, 140))
    # ground
    d.rectangle([0, h - 34, w, h], fill=(206, 198, 178))
    # parliament building
    bx0, bx1 = w // 2 - 105, w // 2 + 105
    by0, by1 = 52, h - 34
    d.rectangle([bx0, by0 + 26, bx1, by1], fill=(228, 222, 205))
    d.rectangle([bx0 - 8, by0 + 20, bx1 + 8, by0 + 28], fill=INK)
    # pediment
    d.polygon([(bx0 - 8, by0 + 20), (bx1 + 8, by0 + 20),
               (w // 2, by0 - 6)], fill=(200, 192, 172))
    # dome
    d.pieslice([w // 2 - 26, by0 - 34, w // 2 + 26, by0 + 18],
               180, 360, fill=(150, 140, 120))
    d.rectangle([w // 2 - 2, by0 - 44, w // 2 + 2, by0 - 30], fill=INK)
    d.polygon([(w // 2 + 2, by0 - 44), (w // 2 + 22, by0 - 38),
               (w // 2 + 2, by0 - 32)], fill=RED)
    # columns
    for i in range(5):
        cx = bx0 + 18 + i * 42
        d.rectangle([cx, by0 + 32, cx + 12, by1], fill=(248, 244, 233))
        d.rectangle([cx - 2, by0 + 28, cx + 14, by0 + 32], fill=INK)
    # ballot box in front
    d.rectangle([w // 2 - 34, h - 62, w // 2 + 34, h - 34], fill=RED)
    d.rectangle([w // 2 - 34, h - 62, w // 2 + 34, h - 56], fill=(140, 30, 20))
    d.rectangle([w // 2 - 12, h - 60, w // 2 + 12, h - 58], fill=INK)
    d.polygon([(w // 2 + 6, h - 84), (w // 2 + 26, h - 80),
               (w // 2 + 18, h - 58), (w // 2 - 2, h - 62)],
              fill=(252, 250, 244), outline=INK)


def art_shopping(im):
    """A shopfront under a striped awning, bags and a sale tag."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=(238, 228, 205))
    # striped awning
    for i in range(10):
        col = RED if i % 2 == 0 else (248, 244, 233)
        d.rectangle([i * 32, 0, (i + 1) * 32, 26], fill=col)
    d.rectangle([0, 26, w, 32], fill=INK)
    # shopfront window and door
    d.rectangle([14, 44, w - 14, h - 12], fill=(60, 58, 52))
    d.rectangle([24, 54, 150, h - 22], fill=(120, 160, 185))
    d.rectangle([24, 54, 150, h - 22], outline=(248, 244, 233), width=2)
    d.rectangle([168, 54, 236, h - 22], fill=(200, 170, 120))
    d.rectangle([168, 54, 236, h - 22], outline=(248, 244, 233), width=2)
    d.ellipse([196, 92, 208, 104], fill=INK)
    # goods in the window: three boxes
    for i, col in enumerate([(176, 42, 30), (40, 90, 130), (220, 170, 60)]):
        x0 = 38 + i * 38
        d.rectangle([x0, h - 62, x0 + 26, h - 32], fill=col)
        d.rectangle([x0, h - 62, x0 + 26, h - 54], fill=(248, 244, 233))
    # sale tag
    d.polygon([(w - 96, 44), (w - 30, 44), (w - 18, 62), (w - 30, 80),
               (w - 96, 80), (w - 84, 62)], fill=RED)
    d.ellipse([w - 88, 57, w - 78, 67], fill=PAPER)
    f = F(SANS_B, 15)
    d.text((w - 74, 52), "SALE", font=f, fill=(248, 244, 233))
    # shopping bags in front
    for bx, col in ((30, RED), (86, (40, 90, 130))):
        d.polygon([(bx, h - 44), (bx + 52, h - 44), (bx + 46, h - 8),
                   (bx + 6, h - 8)], fill=col)
        d.arc([bx + 12, h - 62, bx + 40, h - 30], 180, 360,
              fill=INK, width=3)


def art_summit(im):
    """A round table under a ring of stars: a summit at work."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=(28, 64, 128))
    cx, cy, r = w // 2, 62, 44
    for i in range(12):
        ang = -math.pi / 2 + i * math.pi / 6
        _star(d, cx + r * math.cos(ang), cy + r * math.sin(ang), 6,
              (240, 200, 60))
    # table
    d.ellipse([w // 2 - 110, h - 78, w // 2 + 110, h - 18], fill=(120, 84, 50))
    d.ellipse([w // 2 - 110, h - 78, w // 2 + 110, h - 52], fill=(150, 108, 66))
    # chairs
    for i in range(5):
        x = w // 2 - 96 + i * 44
        d.rectangle([x, h - 108, x + 24, h - 80], fill=(40, 40, 40))
    # small flags on the table
    for i, col in enumerate([(176, 42, 30), (240, 200, 60), (40, 90, 130),
                             (60, 140, 80)]):
        x = w // 2 - 72 + i * 40
        d.rectangle([x, h - 66, x + 2, h - 34], fill=(248, 244, 233))
        d.polygon([(x + 2, h - 66), (x + 20, h - 60), (x + 2, h - 54)],
                  fill=col)


def art_stadium(im):
    """A floodlit stadium at night, a football on the field."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=(18, 28, 48))
    # floodlight towers
    for tx in (34, w - 34):
        d.rectangle([tx - 3, 18, tx + 3, 62], fill=(90, 95, 105))
        d.rectangle([tx - 16, 8, tx + 16, 20], fill=(60, 64, 74))
        for lx in (-12, -4, 4, 12):
            d.ellipse([tx + lx - 3, 11, tx + lx + 3, 17],
                      fill=(250, 240, 180))
    # stands with a crowd
    d.rectangle([0, 62, w, 92], fill=(38, 44, 58))
    for i in range(60):
        x = 6 + (i * 37) % (w - 12)
        y = 66 + (i * 13) % 22
        d.ellipse([x, y, x + 3, y + 3],
                  fill=((200, 200, 200) if i % 3 else (240, 200, 60)))
    # field
    d.rectangle([0, 92, w, h], fill=(46, 110, 58))
    for i in range(1, 6):
        y = 92 + i * 10
        d.line([0, y, w, y], fill=(230, 235, 220), width=1)
    d.line([w // 2, 92, w // 2, h], fill=(230, 235, 220), width=2)
    # football
    d.ellipse([w // 2 - 26, h - 34, w // 2 + 26, h - 16], fill=(120, 72, 32))
    d.line([w // 2 - 14, h - 25, w // 2 + 14, h - 25], fill=(248, 244, 233),
           width=2)
    for lx in (-10, -5, 0, 5, 10):
        d.line([w // 2 + lx, h - 29, w // 2 + lx, h - 21],
               fill=(248, 244, 233), width=1)


def art_market(im):
    """A city skyline with a rising market line."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=(226, 232, 238))
    d.ellipse([w - 52, 10, w - 26, 36], fill=(240, 200, 90))
    # skyline
    heights = [52, 78, 64, 92, 58, 84, 70, 96, 60, 80]
    x = 0
    for ht in heights:
        bw = w // len(heights)
        d.rectangle([x + 2, h - ht, x + bw - 2, h], fill=(120, 130, 145))
        for wy in range(h - ht + 8, h - 6, 14):
            for wx in range(x + 6, x + bw - 6, 10):
                d.rectangle([wx, wy, wx + 4, wy + 6], fill=(230, 235, 240))
        x += bw
    # rising line
    pts = [(10, h - 40), (60, h - 66), (110, h - 58), (160, h - 88),
           (210, h - 78), (260, h - 108), (300, h - 118)]
    d.line(pts, fill=RED, width=4, joint="curve")
    d.polygon([(300, h - 118), (284, h - 112), (292, h - 100)], fill=RED)
    for px, py in pts[1:-1]:
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=RED)


def art_courthouse(im):
    """A courthouse with the scales of justice."""
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, h], fill=SKY)
    d.rectangle([0, h - 30, w, h], fill=(206, 198, 178))
    bx0, bx1 = w // 2 - 96, w // 2 + 96
    d.rectangle([bx0, 58, bx1, h - 30], fill=(228, 222, 205))
    d.polygon([(bx0 - 6, 58), (bx1 + 6, 58), (w // 2, 34)], fill=(200, 192, 172))
    d.rectangle([bx0 - 6, 52, bx1 + 6, 58], fill=INK)
    for i in range(4):
        cx = bx0 + 20 + i * 46
        d.rectangle([cx, 64, cx + 12, h - 30], fill=(248, 244, 233))
    d.rectangle([bx0 + 34, h - 62, bx1 - 34, h - 30], fill=(90, 80, 66))
    # scales
    sx = w // 2
    d.rectangle([sx - 2, 78, sx + 2, 116], fill=INK)
    d.line([sx - 26, 82, sx + 26, 82], fill=INK, width=3)
    for px in (sx - 26, sx + 26):
        d.line([px, 82, px, 100], fill=INK, width=2)
        d.polygon([(px - 12, 100), (px + 12, 100), (px, 112)],
                  fill=(200, 170, 60))
    d.ellipse([sx - 5, 74, sx + 5, 84], fill=(200, 170, 60))


ART = {
    "parliament": art_parliament,
    "shopping": art_shopping,
    "summit": art_summit,
    "stadium": art_stadium,
    "market": art_market,
    "courthouse": art_courthouse,
}

# ---------------------------------------------------------------- map

def draw_map(d, box, pins):
    """Equirectangular world map with pins. Two-pass: all dots, then all
    labels, with a geometry assertion (no label covers a pin dot; no two
    labels overlap). A pin whose label cannot be placed is dropped."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SEA)

    def to_xy(lon, lat):
        return (x0 + (lon + 180.0) / 360.0 * (x1 - x0),
                y0 + (90.0 - lat) / 180.0 * (y1 - y0))

    for poly in CONTINENTS:
        pts = [to_xy(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=(170, 158, 120))
    for lon, lat, r in ISLANDS:
        cx, cy = to_xy(lon, lat)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LAND)

    lab_font = F(SANS_B, 10)
    dots = [(pin["name"],) + to_xy(pin["lon"], pin["lat"]) for pin in pins]
    placed, dropped = [], []
    for name, cx, cy in dots:
        bw = tw(d, name, lab_font) + 8
        bh = 16
        cands = [
            (cx + 6, cy - bh - 6, cx + 6 + bw, cy - 6),
            (cx - 6 - bw, cy - bh - 6, cx - 6, cy - 6),
            (cx + 6, cy + 6, cx + 6 + bw, cy + 6 + bh),
            (cx - 6 - bw, cy + 6, cx - 6, cy + 6 + bh),
        ]
        chosen = None
        for b in cands:
            if b[0] < x0 or b[1] < y0 or b[2] > x1 or b[3] > y1:
                continue
            ok = True
            for _, dx, dy in dots:
                if b[0] - 4 <= dx <= b[2] + 4 and b[1] - 4 <= dy <= b[3] + 4:
                    ok = False
                    break
            if not ok:
                continue
            for _, pb, _ in placed:
                if not (b[2] < pb[0] or b[0] > pb[2] or
                        b[3] < pb[1] or b[1] > pb[3]):
                    ok = False
                    break
            if ok:
                chosen = b
                break
        if chosen is None:
            dropped.append(name)
        else:
            placed.append(((cx, cy), chosen, name))
    # Geometry assertion: no label box covers any drawn pin dot, and no two
    # label boxes overlap.
    for (cx, cy), b, name in placed:
        for (ox, oy), _, oname in placed:
            assert not (b[0] - 4 <= ox <= b[2] + 4 and
                        b[1] - 4 <= oy <= b[3] + 4), \
                "label %s covers pin %s" % (name, oname)
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            a, b = placed[i][1], placed[j][1]
            assert a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3], \
                "label boxes overlap"
    # Two-pass draw.
    for (cx, cy), _, _ in placed:
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=RED,
                  outline=INK, width=1)
    for (_, _), b, name in placed:
        d.rectangle(b, fill=PAPER, outline=RULE)
        d.text((b[0] + 4, b[1] + 3), name, font=lab_font, fill=INK)
    return dropped


# ---------------------------------------------------------------- page

def draw_masthead(d, data):
    d.rectangle([0, 0, W, 4], fill=RED)
    f_title = F(SERIF_B, 52)
    title = "THE DAILY GLOBE"
    d.text(((W - tw(d, title, f_title)) // 2, 14), title, font=f_title,
           fill=INK)
    f_date = F(SANS, 15)
    date_line = data.get("date_line", "Friday, 27 November 2026")
    d.text(((W - tw(d, date_line, f_date)) // 2, 74), date_line,
           font=f_date, fill=INK)
    d.line([28, 98, W - 28, 98], fill=INK, width=3)
    d.line([28, 103, W - 28, 103], fill=INK, width=1)
    return 110


def draw_numbers(d, y, numbers):
    x0, x1 = 28, W - 28
    n = max(1, len(numbers))
    cw = (x1 - x0) / n
    d.line([x0, y, x1, y], fill=RULE, width=1)
    f_num = F(SERIF_B, 24)
    f_lab = F(SANS, 9)
    for i, item in enumerate(numbers):
        cx = x0 + i * cw
        if i:
            d.line([cx, y + 4, cx, y + 52], fill=RULE, width=1)
        num = item["num"]
        d.text((cx + (cw - tw(d, num, f_num)) / 2, y + 4), num,
               font=f_num, fill=RED)
        draw_wrapped(d, cx + 8, y + 32, item["label"], f_lab, INK,
                     cw - 16, 2, spacing=1)
    d.line([x0, y + 56, x1, y + 56], fill=RULE, width=1)
    return y + 64


def draw_heroes(img, d, y, heroes):
    n = max(1, len(heroes))
    gap = 19
    cw = (W - 56 - (n - 1) * gap) / n
    art_h = 140
    f_kick = F(SANS_B, 10)
    f_head = F(SERIF_B, 17)
    f_deck = F(SANS, 11)
    bottom = y
    for i, hero in enumerate(heroes):
        x = 28 + i * (cw + gap)
        art = Image.new("RGB", (int(cw), art_h), PAPER)
        ART.get(hero.get("art", "parliament"), art_parliament)(art)
        img.paste(art, (int(x), y))
        d.rectangle([int(x), y, int(x + cw) - 1, y + art_h - 1],
                    outline=INK, width=1)
        yy = y + art_h + 8
        d.text((x, yy), hero["kicker"], font=f_kick, fill=RED)
        yy += 15
        yy = draw_wrapped(d, x, yy, hero["headline"], f_head, INK,
                          cw, 2, spacing=1)
        yy += 3
        yy = draw_wrapped(d, x, yy, hero["deck"], f_deck, MUTED, cw, 2,
                          spacing=2)
        bottom = max(bottom, yy)
    return bottom + 8


def draw_map_timeline(d, y, pins, timeline):
    map_x, map_w = 28, 600
    tl_x, tl_w = 648, W - 28 - 648
    band_h = 150
    d.line([28, y, W - 28, y], fill=RULE, width=1)
    dropped = draw_map(d, (map_x, y + 8, map_x + map_w, y + 8 + band_h),
                       pins)
    f_t = F(SANS_B, 11)
    d.text((tl_x, y + 10), "THE DAY IN UTC", font=f_t, fill=RED)
    f_time = F(SANS_B, 11)
    f_txt = F(SANS, 11)
    rows = max(1, len(timeline))
    rh = (band_h - 30) / rows
    for i, item in enumerate(timeline):
        yy = y + 30 + i * rh
        d.text((tl_x, yy), item["time"], font=f_time, fill=RED)
        tx = tl_x + 44
        txt = item["text"]
        # One line; truncate with an ellipsis if it does not fit.
        while txt and tw(d, txt, f_txt) > tl_w - 44:
            txt = txt[:-1].rstrip()
        if txt != item["text"]:
            txt = txt + " …"
        d.text((tx, yy), txt, font=f_txt, fill=INK)
    d.line([28, y + 8 + band_h + 8, W - 28, y + 8 + band_h + 8],
           fill=RULE, width=1)
    return y + 8 + band_h + 8, dropped


def draw_grid(d, y, grid, bottom):
    cols = 6
    rows = max(1, math.ceil(len(grid) / cols))
    avail = bottom - y
    ch = avail / rows
    cw = (W - 56) / cols
    f_kick = F(SANS_B, 8)
    f_head = F(SERIF_B, 11)
    f_deck = F(SANS, 9)
    for idx, story in enumerate(grid):
        r, c = divmod(idx, cols)
        x = 28 + c * cw
        yy = y + r * ch
        if c:
            d.line([x, yy + 4, x, yy + ch - 4], fill=RULE, width=1)
        if r:
            d.line([28, yy, W - 28, yy], fill=RULE, width=1)
        px = x + 6
        pw = cw - 12
        d.text((px, yy + 5), story["kicker"], font=f_kick, fill=RED)
        hy = yy + 5 + 11
        hy = draw_wrapped(d, px, hy, story["headline"], f_head, INK,
                          pw, 2, spacing=1)
        draw_wrapped(d, px, hy + 2, story["deck"], f_deck, MUTED, pw, 2,
                     spacing=1)
    return y + rows * ch


def draw_footer(d, y, data):
    d.line([28, y, W - 28, y], fill=RED, width=2)
    f_b = F(SANS_B, 10)
    f_t = F(SANS, 10)
    cutoff = data.get("cutoff", "—")
    text = ("Every story above happened, or was first reported, on "
            "Friday 27 November 2026. Research cut-off %s." % cutoff)
    d.text((28, y + 8), "DATE CHECK", font=f_b, fill=RED)
    draw_wrapped(d, 28 + tw(d, "DATE CHECK  ", f_b), y + 8, text, f_t,
                 INK, W - 56 - tw(d, "DATE CHECK  ", f_b), 2, spacing=1)
    tag = "THE DAILY GLOBE"
    f_tag = F(SANS_B, 9)
    d.text((W - 28 - tw(d, tag, f_tag), y + 8), tag, font=f_tag,
           fill=MUTED)


def main():
    with open(STORIES) as fh:
        data = json.load(fh)
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = draw_masthead(d, data)
    y = draw_numbers(d, y, data.get("numbers", []))
    y = draw_heroes(img, d, y + 8, data.get("heroes", []))
    d.line([28, y, W - 28, y], fill=RULE, width=1)
    y, dropped = draw_map_timeline(d, y + 8, data.get("pins", []),
                                   data.get("timeline", []))
    grid_end = draw_grid(d, y + 8, data.get("grid", []), 984)
    draw_footer(d, 990, data)
    img.save(OUT, format="PNG")
    raw = open(OUT, "rb").read()
    print("wrote %s  %d bytes  sha256 %s" % (
        OUT, len(raw), hashlib.sha256(raw).hexdigest()))
    print("heroes %d  grid %d  pins dropped: %s" % (
        len(data.get("heroes", [])), len(data.get("grid", [])), dropped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
