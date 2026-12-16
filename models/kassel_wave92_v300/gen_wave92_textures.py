#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 92:
  1. Frielendorf-Lenderscheid (1735-1740 White Baroque Hall Church, Sandstone Quoins, Mansard Roof, Slate Welsche Haube)
  2. Fritzlar-Obermoellrich (1388 Teutonic Order Quarry-Stone Choir + 1755 Crimson-Timber Stockwerkfachwerk West Nave)
  3. Voehl-Dorfitter (1628/1676 St. Bartholomaeus Quarry-Stone East Choir + Exposed Oak Fachwerk Nave & Slate Dachreiter)
  4. Hauneck-Unterhaun (1736-1738 Golden-Ochre Baroque Saalkirche, Red Sandstone Quoins/Portal, Crimson-Louvered Dachreiter)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave92_v300/textures"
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
        rh = rng.randint(16, 26)
        x = rng.randint(-18, 0)
        while x < 512:
            w = rng.randint(22, 52)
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
    bw = 13 if heavy else 10
    for by in (0, 256):
        dr.line([(6, by + 250), (122, by + 6)], fill=beam, width=bw)
        dr.line([(504, by + 250), (390, by + 6)], fill=beam, width=bw)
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
    f_med = _font(24, True)
    f_sub = _font(20, False)

    # Top-left (UV u=0..0.5, v=0.75..1.0): Lenderscheid
    dr.rectangle([0, 0, 511, 255], fill=(32, 52, 74))
    dr.rectangle([10, 10, 501, 245], outline=(236, 214, 152), width=5)
    dr.text((28, 34), "EV. KIRCHE LENDERSCHEID", font=f_big, fill=(252, 246, 224))
    dr.text((28, 86), "Baroque Hall Church (1735 - 1740)", font=f_sub, fill=(224, 216, 194))
    dr.text((28, 126), "Mansard Roof & Slate Welsche Haube", font=f_sub, fill=(214, 206, 184))
    dr.text((28, 178), "FRIELENDORF · KNUELL · SCHWALM-EDER", font=f_sub, fill=(242, 206, 122))

    # Top-right (UV u=0.5..1.0, v=0.75..1.0): Obermoellrich
    dr.rectangle([512, 0, 1023, 255], fill=(78, 34, 30))
    dr.rectangle([522, 10, 1013, 245], outline=(236, 214, 156), width=5)
    dr.text((536, 36), "EV. KIRCHE OBERMOELLRICH", font=f_med, fill=(252, 246, 226))
    dr.text((540, 86), "1388 Quarry Choir & 1755 Fachwerk Nave", font=f_sub, fill=(228, 218, 198))
    dr.text((540, 126), "Teutonic Order Heritage & Slate Haube", font=f_sub, fill=(216, 206, 186))
    dr.text((540, 178), "FRITZLAR · EDERTAL · NORDHESSEN", font=f_sub, fill=(244, 208, 122))

    # Mid-left (UV u=0..0.5, v=0.50..0.75): Dorfitter
    dr.rectangle([0, 256, 511, 511], fill=(42, 54, 44))
    dr.rectangle([10, 266, 501, 501], outline=(232, 208, 146), width=5)
    dr.text((28, 290), "ST. BARTHOLOMAEUS DORFITTER", font=f_med, fill=(252, 246, 224))
    dr.text((28, 342), "13th-c. Choir · 1628 / 1676 Fachwerk Nave", font=f_sub, fill=(224, 218, 198))
    dr.text((28, 382), "Historic Waldeck Slate Roof & Dachreiter", font=f_sub, fill=(214, 206, 184))
    dr.text((28, 434), "VOEHL · WALDECK-FRANKENBERG", font=f_sub, fill=(242, 204, 118))

    # Mid-right (UV u=0.5..1.0, v=0.50..0.75): Unterhaun
    dr.rectangle([512, 256, 1023, 511], fill=(104, 72, 28))
    dr.rectangle([522, 266, 1013, 501], outline=(244, 224, 168), width=5)
    dr.text((540, 290), "EV. KIRCHE UNTERHAUN", font=f_big, fill=(254, 248, 228))
    dr.text((540, 342), "Baroque Saalkirche (1736 - 1738)", font=f_sub, fill=(236, 226, 202))
    dr.text((540, 382), "Red Sandstone Portal & Crimson Dachreiter", font=f_sub, fill=(226, 214, 188))
    dr.text((540, 434), "HAUNECK · HAUNETAL · BAD HERSFELD", font=f_sub, fill=(250, 218, 134))

    # Bottom-right (UV u=0.5..1.0, v=0.0..0.25): Classic Hessian yellow road sign for Lenderscheid corner
    dr.rectangle([512, 768, 1023, 1023], fill=(238, 190, 28))
    dr.rectangle([524, 780, 1011, 1011], outline=(24, 24, 24), width=8)
    dr.line([(524, 896), (1011, 896)], fill=(24, 24, 24), width=6)
    dr.text((546, 804), "Homberg (Efze)  8 km", font=f_big, fill=(22, 22, 22))
    dr.text((546, 846), "Wernswig        3 km", font=f_med, fill=(22, 22, 22))
    dr.text((546, 928), "Leuderode       2 km  ->", font=f_big, fill=(22, 22, 22))

    # Bottom-left clock dials (UV u=0..0.25 and 0.25..0.5, v=0.0..0.25)
    draw_clock(dr, 0, 768, 256, (26, 30, 38), (228, 192, 86), (240, 214, 114))
    draw_clock(dr, 256, 768, 256, (238, 236, 228), (34, 38, 44), (24, 26, 30))
    save_jpg(im, "sign_atlas.jpg", 86)


def main():
    make_plaster("plaster_cream.jpg", (228, 220, 202), 8, 101)
    make_plaster("plaster_white.jpg", (236, 234, 228), 7, 102)
    make_plaster("plaster_gold.jpg",  (214, 174, 84),  9, 103)
    make_ashlar("ochre_sandstone.jpg", [(178, 160, 128), (166, 148, 116), (188, 170, 138)], (134, 122, 102), 28, 104)
    make_ashlar("red_sandstone.jpg",   [(156, 102, 84), (144, 92, 74), (168, 114, 94)], (118, 92, 80), 28, 105)
    make_quarry_rubble("quarry_ober.jpg", [(164, 134, 112), (148, 118, 98), (176, 152, 128), (132, 112, 96)], (188, 178, 160), 106)
    make_fachwerk("fachwerk_dark.jpg", (232, 228, 218), (44, 34, 28), 107, heavy=True)
    make_fachwerk("fachwerk_red.jpg",  (236, 233, 226), (124, 42, 34), 108, heavy=True)
    make_fachwerk("fachwerk_oak.jpg",  (192, 178, 150), (104, 82, 58), 109, heavy=True)
    make_roof("roof_slate.jpg",    [(64, 72, 82), (54, 62, 72), (76, 84, 94)], (38, 42, 48), 24, 20, 110)
    make_roof("roof_clay.jpg",     [(168, 72, 48), (154, 64, 42), (180, 82, 54)], (110, 48, 34), 26, 22, 111)
    make_roof("roof_redbrown.jpg", [(118, 68, 52), (106, 60, 46), (130, 76, 58)], (76, 44, 34), 26, 22, 112)
    make_sign_atlas()
    print(f"[W92 TEX] Generated {len(os.listdir(TEX_DIR))} baseline JPEGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
