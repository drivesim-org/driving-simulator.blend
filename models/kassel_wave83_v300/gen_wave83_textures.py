#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 83:
  1. Heringen-Herfa (1912 Heimatstil Ev. Kirche Herfa, Werra-Kali Corridor)
  2. Waldeck-Hoeringhausen (Medieval Ev. Kirche Hoeringhausen, 28.8m Knickhelm)
  3. Waldeck-Netze (1150/1228 Cistercian Klosterkirche St. Maria Netze, 28.2m Laternenhaube)
  4. Hessisch Lichtenau-Quentel (Full Slate-Clad Ev. Kirche Quentel, Vollverschieferung)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave83_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(img, name, q=82):
    out = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(out, "JPEG", quality=q, optimize=False, progressive=False)


def _font(sz, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in paths:
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def make_plaster(name, base, var=10, seed=1):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), base)
    px = im.load()
    for y in range(512):
        for x in range(512):
            d = rng.randint(-var, var)
            px[x, y] = tuple(max(0, min(255, c + d)) for c in base)
    save_jpg(im, name, 80)


def make_ashlar(name, base_list, mortar, row_h=28, seed=11):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    y = 0
    row = 0
    while y < 512:
        rh = row_h + rng.randint(-3, 3)
        x = -(row % 2) * 30
        while x < 512:
            w = rng.randint(42, 74)
            bc = rng.choice(base_list)
            c = tuple(max(0, min(255, ch + rng.randint(-12, 12))) for ch in bc)
            x0, x1 = max(0, x + 2), min(511, x + w - 1)
            y0, y1 = max(0, y + 2), min(511, y + rh - 1)
            if x1 >= x0 and y1 >= y0:
                dr.rectangle([x0, y0, x1, y1], fill=c)
            x += w
        y += rh
        row += 1
    save_jpg(im, name, 82)


def make_quarry_rubble(name, stones, mortar, seed=21):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    y = 0
    while y < 512:
        rh = rng.randint(18, 28)
        x = rng.randint(-18, 0)
        while x < 512:
            w = rng.randint(24, 54)
            bc = rng.choice(stones)
            c = tuple(max(0, min(255, ch + rng.randint(-14, 14))) for ch in bc)
            x0, x1 = max(0, x + 2), min(511, x + w - 1)
            y0, y1 = max(0, y + 2), min(511, y + rh - 1)
            if x1 >= x0 and y1 >= y0:
                dr.rectangle([x0, y0, x1, y1], fill=c)
            x += w
        y += rh
    save_jpg(im, name, 82)


def make_slate_shingle_wall(name, seed=25):
    """Authentic Hessian scalloped dark-slate wall cladding (Vollverschieferung, as in Quentel!)."""
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), (46, 52, 58))
    dr = ImageDraw.Draw(im)
    tw, th = 32, 22
    row = 0
    for y in range(0, 512, th):
        off = (row % 2) * (tw // 2)
        for x in range(-tw, 512 + tw, tw):
            base = rng.choice([(76, 84, 92), (82, 90, 98), (70, 78, 86), (86, 94, 102)])
            c = tuple(max(0, min(255, ch + rng.randint(-6, 6))) for ch in base)
            x0, x1 = max(0, x + off + 1), min(511, x + off + tw - 2)
            y0, y1 = max(0, y + 1), min(511, y + th - 2)
            if x1 >= x0 and y1 >= y0:
                dr.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=c, outline=(42, 48, 54))
        row += 1
    save_jpg(im, name, 82)


def make_fachwerk(name, plaster, beam, seed=31):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), plaster)
    dr = ImageDraw.Draw(im)
    px = im.load()
    for y in range(512):
        for x in range(512):
            d = rng.randint(-7, 7)
            px[x, y] = tuple(max(0, min(255, c + d)) for c in plaster)
    for y in (0, 128, 256, 384, 500):
        dr.rectangle([0, max(0, y - 7), 511, min(511, y + 7)], fill=beam)
    for x in (0, 128, 256, 384, 504):
        dr.rectangle([max(0, x - 6), 0, min(511, x + 6), 511], fill=beam)
    for by in (0, 256):
        dr.line([(6, by + 250), (122, by + 6)], fill=beam, width=10)
        dr.line([(504, by + 250), (390, by + 6)], fill=beam, width=10)
    save_jpg(im, name, 82)


def make_roof(name, cols, mortar, tw=28, th=22, seed=41):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    row = 0
    for y in range(0, 512, th):
        off = (row % 2) * (tw // 2)
        for x in range(-tw, 512 + tw, tw):
            bc = rng.choice(cols)
            c = tuple(max(0, min(255, ch + rng.randint(-9, 9))) for ch in bc)
            x0, x1 = max(0, x + off + 1), min(511, x + off + tw - 2)
            y0, y1 = max(0, y + 1), min(511, y + th - 2)
            if x1 >= x0 and y1 >= y0:
                dr.rectangle([x0, y0, x1, y1], fill=c)
        row += 1
    save_jpg(im, name, 80)


def draw_clock(dr, x0, y0, sz, bg, rim, hand):
    cx, cy = x0 + sz // 2, y0 + sz // 2
    r = sz // 2 - 14
    dr.rectangle([x0, y0, x0 + sz - 1, y0 + sz - 1], fill=bg)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rim, width=9)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r0 = r - (24 if h % 3 == 0 else 15)
        dr.line([
            (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
            (cx + (r - 5) * math.cos(ang), cy + (r - 5) * math.sin(ang)),
        ], fill=hand, width=6 if h % 3 == 0 else 3)
    dr.line([(cx, cy), (cx + int(r * 0.50), cy - int(r * 0.34))], fill=hand, width=8)
    dr.line([(cx, cy), (cx - int(r * 0.22), cy - int(r * 0.68))], fill=hand, width=6)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=hand)


def make_sign_atlas():
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)
    f_big = _font(32, True)
    f_sub = _font(20, False)

    # Top row (PIL y=0..256 -> UV v=0.75..1.0)
    # Left: Herfa
    dr.rectangle([0, 0, 511, 255], fill=(122, 38, 32))
    dr.rectangle([10, 10, 501, 245], outline=(232, 206, 152), width=5)
    dr.text((256, 86), "EV. KIRCHE HERFA", fill=(252, 245, 226), font=f_big, anchor="mm")
    dr.text((256, 146), "ERBAUT 1911-1912 - HEIMATSTIL", fill=(238, 212, 162), font=f_sub, anchor="mm")
    dr.text((256, 192), "HERINGEN (WERRA) - KALIREVIER", fill=(230, 204, 156), font=f_sub, anchor="mm")

    # Right: Hoeringhausen
    dr.rectangle([512, 0, 1023, 255], fill=(38, 56, 78))
    dr.rectangle([522, 10, 1013, 245], outline=(232, 208, 154), width=5)
    dr.text((768, 86), "KIRCHE HOERINGHAUSEN", fill=(250, 246, 234), font=f_big, anchor="mm")
    dr.text((768, 146), "WEHRTURM & KNICKHELM - 28.8 M", fill=(230, 210, 158), font=f_sub, anchor="mm")
    dr.text((768, 192), "STADT WALDECK - NORDHESSEN", fill=(224, 204, 152), font=f_sub, anchor="mm")

    # Second row (PIL y=256..512 -> UV v=0.50..0.75)
    # Left: Klosterkirche Netze
    dr.rectangle([0, 256, 511, 511], fill=(108, 34, 34))
    dr.rectangle([10, 266, 501, 501], outline=(236, 212, 158), width=5)
    dr.text((256, 342), "KLOSTERKIRCHE NETZE", fill=(252, 246, 232), font=f_big, anchor="mm")
    dr.text((256, 402), "ST. MARIA MARIENTHAL - ANNO 1228", fill=(238, 214, 162), font=f_sub, anchor="mm")
    dr.text((256, 448), "WALDECK - NETZER ALTAR 1370", fill=(228, 204, 152), font=f_sub, anchor="mm")

    # Right: Quentel
    dr.rectangle([512, 256, 1023, 511], fill=(34, 68, 52))
    dr.rectangle([522, 266, 1013, 501], outline=(234, 214, 162), width=5)
    dr.text((768, 342), "EV. KIRCHE QUENTEL", fill=(252, 246, 234), font=f_big, anchor="mm")
    dr.text((768, 402), "SCHIEFERKIRCHE - PFARRSTEG 6", fill=(232, 212, 160), font=f_sub, anchor="mm")
    dr.text((768, 448), "HESSISCH LICHTENAU - SOEHREWALD", fill=(224, 204, 154), font=f_sub, anchor="mm")

    # Bottom row (PIL y=768..1024 -> UV v=0.0..0.25) - Clock dials
    draw_clock(dr, 0, 768, 256, (26, 30, 36), (222, 184, 74), (236, 204, 96))
    draw_clock(dr, 256, 768, 256, (242, 238, 228), (44, 48, 56), (28, 30, 36))

    save_jpg(im, "sign_atlas.jpg", 86)


if __name__ == "__main__":
    make_plaster("plaster_cream.jpg", (232, 222, 198), 10, 1)
    make_plaster("plaster_white.jpg", (238, 236, 230), 8, 2)
    make_ashlar("ochre_sandstone.jpg", [(184, 154, 114), (172, 142, 104), (192, 164, 124), (164, 134, 98)], (134, 116, 92), 26, 11)
    make_ashlar("red_sandstone.jpg", [(172, 114, 92), (162, 104, 84), (182, 124, 100), (154, 98, 78)], (124, 96, 82), 28, 12)
    make_quarry_rubble("quarry_stone.jpg", [(148, 134, 112), (132, 118, 98), (162, 142, 114), (118, 106, 92), (158, 120, 94)], (176, 166, 148), 21)
    make_quarry_rubble("bunt_rubble.jpg", [(176, 122, 96), (162, 108, 86), (188, 144, 118), (146, 98, 80)], (198, 184, 166), 22)
    make_slate_shingle_wall("slate_wall.jpg", 25)
    make_fachwerk("fachwerk_dark.jpg", (236, 232, 222), (48, 34, 24), 31)
    make_fachwerk("fachwerk_red.jpg", (234, 228, 214), (138, 44, 34), 32)
    make_roof("roof_slate.jpg", [(68, 74, 82), (60, 66, 74), (76, 82, 90), (54, 60, 68)], (40, 44, 50), 26, 20, 41)
    make_roof("roof_clay.jpg", [(178, 80, 46), (188, 88, 52), (166, 72, 42), (194, 94, 56)], (118, 48, 28), 26, 20, 42)
    make_roof("roof_darkbrown.jpg", [(84, 66, 54), (94, 74, 60), (74, 58, 48), (102, 80, 64)], (48, 38, 32), 26, 20, 43)
    make_sign_atlas()
    print("Generated all Wave 83 textures cleanly in", TEX_DIR)
