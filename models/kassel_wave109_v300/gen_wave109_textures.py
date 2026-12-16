#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 109:
  1. Homberg-Cassdorf (14th-c. Basalt-Rubble Chorturm, Red Quoins, 1824 Flat Silver-Slate Helm & Clay-Red Hipped Nave)
  2. Ludwigsau-Ersrode (1840-1843 Red-Sandstone Rundbogenstil Church & Twin-Arch Side Tower)
  3. Borken-Grossenenglis (14th-c. Fortified Wehrturm with Gate Passage + 1608 Old Church + 1686 Linsingen Amtshaus)
  4. Frankenberg-Wangershausen (1772/73 Fachwerk Auferstehungskirche with Dreiseitschluss & Baroque Slate Dachreiter)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave109_v300/textures"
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


def make_plaster(name, base, var=8, seed=1):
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
            w = rng.randint(42, 76)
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


def make_quarry_rubble(name, stones, mortar, seed=21, rh_range=(14, 24), w_range=(18, 46), gap=3):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    y = 0
    while y < 512:
        rh = rng.randint(*rh_range)
        x = rng.randint(-16, 0)
        while x < 512:
            w = rng.randint(*w_range)
            bc = rng.choice(stones)
            c = tuple(max(0, min(255, ch + rng.randint(-15, 15))) for ch in bc)
            x0, x1 = max(0, x + gap), min(511, x + w - 1)
            y0, y1 = max(0, y + gap), min(511, y + rh - 1)
            if x1 >= x0 and y1 >= y0:
                dr.rectangle([x0, y0, x1, y1], fill=c)
            x += w
        y += rh
    save_jpg(im, name, 82)


def make_basalt_plaster_rubble(name, seed=25):
    """Authentic Schwalm-Efze dark basalt stones peering through weathered warm-cream lime plaster (Cassdorf!)."""
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), (202, 196, 178))
    dr = ImageDraw.Draw(im)
    px = im.load()
    for y in range(512):
        for x in range(512):
            d = rng.randint(-10, 10)
            px[x, y] = (max(0, min(255, 202 + d)), max(0, min(255, 196 + d)), max(0, min(255, 178 + d)))
    stones = [(76, 78, 76), (96, 94, 86), (118, 114, 102), (62, 66, 66), (138, 130, 114)]
    for _ in range(420):
        cx = rng.randint(0, 511)
        cy = rng.randint(0, 511)
        rw = rng.randint(7, 22)
        rh = rng.randint(6, 16)
        bc = rng.choice(stones)
        c = tuple(max(0, min(255, ch + rng.randint(-12, 12))) for ch in bc)
        dr.polygon([(cx - rw, cy), (cx - rw // 2, cy - rh), (cx + rw // 2, cy - rh + 2),
                    (cx + rw, cy + 1), (cx + rw // 3, cy + rh), (cx - rw // 2, cy + rh - 2)], fill=c)
    save_jpg(im, name, 82)


def make_diamond_slate(name, cols, mortar, sz=26, seed=43):
    """Authentic silver-grey diamond slate cladding (Grossenenglis Wehrturm & Amtshaus, Cassdorf 1824 Helm!)."""
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    h = sz // 2
    for row in range(-2, 512 // h + 3):
        cy = row * h
        off = (row % 2) * h
        for col in range(-2, 512 // sz + 3):
            cx = col * sz + off
            bc = rng.choice(cols)
            c = tuple(max(0, min(255, ch + rng.randint(-10, 10))) for ch in bc)
            dr.polygon([(cx, cy - h + 1), (cx + h - 1, cy), (cx, cy + h - 1), (cx - h + 1, cy)], fill=c)
    save_jpg(im, name, 82)


def make_fachwerk(name, plaster, beam, seed=31, heavy=True):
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


def make_roof(name, cols, mortar, tw=24, th=20, seed=41):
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


def draw_clock(dr, x0, y0, sz, bg, rim, hand, square_border=True):
    cx, cy = x0 + sz // 2, y0 + sz // 2
    r = sz // 2 - 14
    dr.rectangle([x0, y0, x0 + sz - 1, y0 + sz - 1], fill=bg)
    if square_border:
        dr.rectangle([x0 + 5, y0 + 5, x0 + sz - 6, y0 + sz - 6], outline=rim, width=5)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=rim, width=6)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r0 = r - (24 if h % 3 == 0 else 15)
        dr.line([
            (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
            (cx + (r - 5) * math.cos(ang), cy + (r - 5) * math.sin(ang)),
        ], fill=hand, width=6 if h % 3 == 0 else 3)
    dr.line([(cx, cy), (cx + int(r * 0.50), cy - int(r * 0.30))], fill=hand, width=8)
    dr.line([(cx, cy), (cx - int(r * 0.24), cy - int(r * 0.68))], fill=hand, width=6)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=hand)


def make_sign_atlas():
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)
    f_big = _font(24, True)
    f_med = _font(21, True)
    f_sub = _font(19, False)

    # Top-left (u=0..0.5, v=0.75..1.0): Cassdorf
    dr.rectangle([0, 0, 511, 255], fill=(56, 46, 40))
    dr.rectangle([10, 10, 501, 245], outline=(238, 214, 152), width=5)
    dr.text((24, 36), "EV. KIRCHE CASSDORF (14. JH.)", font=f_med, fill=(252, 246, 224))
    dr.text((24, 88), "Medieval Basalt Chorturm & Red Quoins", font=f_sub, fill=(226, 218, 196))
    dr.text((24, 128), "1824 Flat Silver-Slate Octagonal Helm", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 180), "HOMBERG (EFZE) · SCHWALM-EDER", font=f_sub, fill=(244, 206, 122))

    # Top-right (u=0.5..1.0, v=0.75..1.0): Ersrode
    dr.rectangle([512, 0, 1023, 255], fill=(72, 40, 34))
    dr.rectangle([522, 10, 1013, 245], outline=(238, 214, 156), width=5)
    dr.text((536, 36), "EV. KIRCHE ZU ERSRODE (1840)", font=f_med, fill=(252, 246, 226))
    dr.text((536, 88), "1840-1843 Red-Sandstone Rundbogenstil", font=f_sub, fill=(228, 218, 198))
    dr.text((536, 128), "Twin-Arch Bell Tower & Wegmann Organ", font=f_sub, fill=(216, 206, 186))
    dr.text((536, 180), "LUDWIGSAU · HERSFELD-ROTENBURG", font=f_sub, fill=(244, 208, 122))

    # Mid-left (u=0..0.5, v=0.50..0.75): Grossenenglis
    dr.rectangle([0, 256, 511, 511], fill=(50, 42, 42))
    dr.rectangle([10, 266, 501, 501], outline=(238, 216, 158), width=5)
    dr.text((24, 292), "WEHRTURM GROSSENENGLIS (14. JH.)", font=f_med, fill=(252, 246, 224))
    dr.text((24, 344), "24 m Gatehouse Bell Tower (1661)", font=f_sub, fill=(224, 218, 198))
    dr.text((24, 384), "1608 Old Church & 1686 Amtshaus", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 436), "BORKEN (HESSEN) · SCHWALM-EDER", font=f_sub, fill=(242, 204, 118))

    # Mid-right (u=0.5..1.0, v=0.50..0.75): Wangershausen
    dr.rectangle([512, 256, 1023, 511], fill=(44, 48, 44))
    dr.rectangle([522, 266, 1013, 501], outline=(240, 218, 160), width=5)
    dr.text((532, 292), "AUFERSTEHUNGSKIRCHE WANGERSHAUSEN", font=_font(19, True), fill=(254, 248, 228))
    dr.text((532, 344), "1772/73 Hessian Fachwerk Church", font=f_sub, fill=(234, 224, 200))
    dr.text((532, 384), "Dreiseitschluss & Baroque Dachreiter", font=f_sub, fill=(222, 212, 188))
    dr.text((532, 436), "FRANKENBERG (EDER) · WALDECK-FB", font=f_sub, fill=(248, 214, 130))

    # Bottom-left (u=0..0.25, v=0..0.25): Square White Clock Dial (1:1 Cassdorf!)
    draw_clock(dr, 0, 768, 256, (242, 242, 238), (44, 46, 52), (24, 26, 30), square_border=True)

    # Bottom-mid-left (u=0.25..0.50, v=0..0.25): Round White Clock on Slate (1:1 Grossenenglis!)
    dr.rectangle([256, 768, 511, 1023], fill=(138, 146, 154))
    cx, cy, r = 384, 896, 112
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 240, 234), outline=(42, 46, 52), width=6)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r0 = r - (22 if h % 3 == 0 else 14)
        dr.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                 (cx + (r - 6) * math.cos(ang), cy + (r - 6) * math.sin(ang))], fill=(28, 30, 34), width=6 if h % 3 == 0 else 3)
    dr.line([(cx, cy), (cx + int(r * 0.48), cy - int(r * 0.25))], fill=(28, 30, 34), width=8)
    dr.line([(cx, cy), (cx - int(r * 0.15), cy - int(r * 0.72))], fill=(28, 30, 34), width=6)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(28, 30, 34))

    # Bottom-mid-right (u=0.50..0.75, v=0..0.25): Classic Dark-Blue & Gold Clock Dial (Ersrode & Wangershausen!)
    draw_clock(dr, 512, 768, 256, (26, 32, 42), (226, 190, 96), (242, 212, 118), square_border=True)

    save_jpg(im, "sign_atlas.jpg", 86)


def main():
    make_plaster("plaster_cream.jpg", (232, 224, 206), 8, 601)
    make_plaster("plaster_white.jpg", (242, 240, 235), 6, 602)
    make_ashlar("ashlar_greybuff.jpg", [(166, 160, 144), (150, 146, 132), (178, 172, 156)], (118, 114, 104), 28, 603)
    make_ashlar("red_sandstone.jpg",   [(154, 92, 74), (138, 80, 64), (168, 104, 84)], (188, 176, 162), 26, 604)
    make_basalt_plaster_rubble("quarry_basalt.jpg", 605)
    make_quarry_rubble("quarry_mixed_red.jpg",
                       [(148, 94, 78), (124, 106, 92), (164, 112, 90), (104, 96, 88), (138, 86, 72)],
                       (202, 192, 176), 606, (14, 23), (18, 46), gap=3)
    make_quarry_rubble("quarry_grey.jpg",
                       [(118, 110, 98), (102, 96, 88), (134, 124, 110), (88, 84, 78)],
                       (168, 160, 146), 607)
    make_fachwerk("fachwerk_dark.jpg", (234, 230, 220), (44, 34, 28), 608, heavy=True)
    make_fachwerk("fachwerk_red.jpg",  (236, 233, 226), (126, 42, 34), 609, heavy=True)
    make_roof("roof_slate.jpg",        [(56, 64, 76), (46, 54, 66), (68, 76, 88)], (34, 38, 46), 22, 18, 610)
    make_diamond_slate("slate_silver.jpg", [(148, 158, 166), (134, 144, 154), (162, 172, 180), (122, 132, 142)], (78, 86, 94), 26, 611)
    make_roof("roof_clay.jpg",         [(194, 86, 46), (178, 76, 38), (206, 96, 54)], (122, 54, 34), 26, 22, 612)
    make_roof("roof_redbrown.jpg",     [(114, 68, 54), (100, 58, 46), (126, 76, 60)], (72, 42, 34), 26, 22, 613)
    make_sign_atlas()
    print(f"[W109 TEX] Generated {len(os.listdir(TEX_DIR))} baseline JPEGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
