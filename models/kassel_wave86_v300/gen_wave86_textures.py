#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 86:
  1. Korbach-Meineringhausen (12th-c. Romanesque Ev. Kirche, slate saddle-roof tower)
  2. Sontra-Wichmannshausen (15th-c. St. Martinskirche, crimson Fachwerk belfry & clay roof)
  3. Liebenau-Niedermeiser (36.8m Ev. Kirche Niedermeiser, white plaster, red quoins, slate spire)
  4. Volkmarsen-Kuelte (12th-c. Ev. Kirche Kuelte, 32.1m transverse slate saddle tower + spire)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave86_v300/textures"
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


def make_plaster(name, base, var=9, seed=1):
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
            c = tuple(max(0, min(255, ch + rng.randint(-11, 11))) for ch in bc)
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


def make_fachwerk(name, plaster, beam, seed=31, heavy=False):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), plaster)
    dr = ImageDraw.Draw(im)
    px = im.load()
    for y in range(512):
        for x in range(512):
            d = rng.randint(-7, 7)
            px[x, y] = tuple(max(0, min(255, c + d)) for c in plaster)
    hw = 10 if heavy else 7
    for y in (0, 128, 256, 384, 500):
        dr.rectangle([0, max(0, y - hw), 511, min(511, y + hw)], fill=beam)
    for x in (0, 128, 256, 384, 504):
        dr.rectangle([max(0, x - hw + 1), 0, min(511, x + hw - 1), 511], fill=beam)
    bw = 14 if heavy else 10
    for by in (0, 256):
        dr.line([(6, by + 250), (122, by + 6)], fill=beam, width=bw)
        dr.line([(504, by + 250), (390, by + 6)], fill=beam, width=bw)
        if heavy:
            dr.line([(134, by + 250), (250, by + 134)], fill=beam, width=bw)
            dr.line([(250, by + 250), (134, by + 134)], fill=beam, width=bw)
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
    f_big = _font(30, True)
    f_sub = _font(20, False)

    # Top row (UV v=0.75..1.0)
    dr.rectangle([0, 0, 511, 255], fill=(44, 58, 76))
    dr.rectangle([10, 10, 501, 245], outline=(232, 208, 154), width=5)
    dr.text((256, 86), "KIRCHE MEINERINGHAUSEN", fill=(252, 246, 234), font=f_big, anchor="mm")
    dr.text((256, 146), "ROMANISCHER WEHRTURM - 12. JH.", fill=(234, 212, 160), font=f_sub, anchor="mm")
    dr.text((256, 192), "HANSESTADT KORBACH - WALDECK", fill=(224, 202, 152), font=f_sub, anchor="mm")

    dr.rectangle([512, 0, 1023, 255], fill=(124, 34, 30))
    dr.rectangle([522, 10, 1013, 245], outline=(236, 212, 158), width=5)
    dr.text((768, 86), "ST. MARTIN WICHMANNSHAUSEN", fill=(252, 246, 232), font=_font(26, True), anchor="mm")
    dr.text((768, 146), "FACHWERKTURM & PORTAL 1580", fill=(238, 214, 162), font=f_sub, anchor="mm")
    dr.text((768, 192), "SONTRA - B 27 - BOYNEBURG", fill=(228, 204, 154), font=f_sub, anchor="mm")

    # Second row (UV v=0.50..0.75)
    dr.rectangle([0, 256, 511, 511], fill=(34, 66, 48))
    dr.rectangle([10, 266, 501, 501], outline=(234, 214, 160), width=5)
    dr.text((256, 342), "EV. KIRCHE NIEDERMEISER", fill=(252, 246, 234), font=f_big, anchor="mm")
    dr.text((256, 402), "BAROCKSCHIFF & 36.8 M TURM", fill=(232, 212, 160), font=f_sub, anchor="mm")
    dr.text((256, 448), "LIEBENAU - DIEMELTAL", fill=(224, 204, 154), font=f_sub, anchor="mm")

    dr.rectangle([512, 256, 1023, 511], fill=(48, 44, 68))
    dr.rectangle([522, 266, 1013, 501], outline=(232, 210, 156), width=5)
    dr.text((768, 342), "EV. KIRCHE KUELTE", fill=(252, 246, 234), font=f_big, anchor="mm")
    dr.text((768, 402), "ROMANISCHE KIRCHE - 32.1 M TURM", fill=(232, 212, 160), font=f_sub, anchor="mm")
    dr.text((768, 448), "VOLKMARSEN - TWISTETAL", fill=(224, 204, 154), font=f_sub, anchor="mm")

    # Bottom row (UV v=0.0..0.25)
    draw_clock(dr, 0, 768, 256, (26, 30, 36), (222, 184, 74), (236, 204, 96))
    draw_clock(dr, 256, 768, 256, (244, 242, 236), (34, 38, 46), (24, 28, 34))

    save_jpg(im, "sign_atlas.jpg", 86)


if __name__ == "__main__":
    make_plaster("plaster_cream.jpg", (232, 222, 198), 10, 1)
    make_plaster("plaster_white.jpg", (240, 238, 232), 8, 2)
    make_ashlar("ochre_sandstone.jpg", [(184, 162, 126), (174, 152, 118), (194, 174, 138), (166, 144, 110)], (138, 122, 98), 26, 11)
    make_ashlar("red_sandstone.jpg", [(166, 106, 86), (156, 98, 78), (176, 116, 94), (148, 92, 74)], (120, 92, 78), 28, 12)
    make_quarry_rubble("quarry_ochre.jpg", [(172, 148, 114), (156, 132, 100), (186, 160, 124), (144, 116, 88), (168, 112, 86)], (188, 176, 158), 21)
    make_quarry_rubble("bunt_rubble.jpg", [(168, 108, 88), (152, 96, 78), (182, 132, 108), (138, 88, 72)], (196, 182, 164), 22)
    make_fachwerk("fachwerk_dark.jpg", (236, 232, 222), (48, 34, 24), 31, heavy=False)
    make_fachwerk("fachwerk_red.jpg", (238, 234, 226), (132, 34, 28), 32, heavy=True)
    make_roof("roof_slate.jpg", [(66, 72, 80), (58, 64, 72), (74, 80, 88), (52, 58, 66)], (38, 42, 48), 26, 20, 41)
    make_roof("roof_clay.jpg", [(180, 80, 44), (190, 88, 50), (168, 72, 40), (196, 94, 54)], (118, 48, 28), 26, 20, 42)
    make_roof("roof_redbrown.jpg", [(132, 74, 56), (142, 82, 62), (120, 66, 50), (148, 88, 68)], (78, 44, 34), 26, 20, 43)
    make_sign_atlas()
    print("Generated all Wave 86 textures cleanly in", TEX_DIR)
