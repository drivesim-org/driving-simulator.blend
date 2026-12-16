#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 105:
  1. Rosenthal-Roda (1782 West Tower & 1897-1898 Neo-Gothic Burgwald Red-Sandstone Church)
  2. Waldkappel-Schemmern (14th-c. Fortified Wehrkirche, 1590 Two-Tier Welsche Haube & 1789 Langhaus)
  3. Frankenberg-Haubern (1963/64 Post-War Modernist Church with Stained Betonglas & 19.4 m Campanile)
  4. Lichtenfels-Fuerstenberg (1:1 Wikimedia St. Michaeliskirche: Grey Bruchstein, Pale Quoins, Red Tracery, Onion Dome)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave105_v300/textures"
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


def make_quarry_rubble(name, stones, mortar, seed=21, rh_range=(14, 24), w_range=(18, 48)):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    y = 0
    while y < 512:
        rh = rng.randint(*rh_range)
        x = rng.randint(-18, 0)
        while x < 512:
            w = rng.randint(*w_range)
            bc = rng.choice(stones)
            c = tuple(max(0, min(255, ch + rng.randint(-15, 15))) for ch in bc)
            x0, x1 = max(0, x + 2), min(511, x + w - 1)
            y0, y1 = max(0, y + 2), min(511, y + rh - 1)
            if x1 >= x0 and y1 >= y0:
                dr.rectangle([x0, y0, x1, y1], fill=c)
            x += w
        y += rh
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


def make_stained_betonglas(name, seed=55):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), (38, 42, 48))
    dr = ImageDraw.Draw(im)
    palette = [
        (36, 78, 138), (48, 108, 168), (196, 138, 42),
        (164, 48, 42), (46, 118, 92), (76, 112, 152), (218, 174, 72),
    ]
    cw, ch = 32, 32
    for y in range(0, 512, ch):
        for x in range(0, 512, cw):
            bc = rng.choice(palette)
            c = tuple(max(0, min(255, chv + rng.randint(-12, 12))) for chv in bc)
            dr.rectangle([x + 4, y + 4, x + cw - 5, y + ch - 5], fill=c)
    save_jpg(im, name, 84)


def draw_clock(dr, x0, y0, sz, bg, rim, hand):
    cx, cy = x0 + sz // 2, y0 + sz // 2
    r = sz // 2 - 14
    dr.rectangle([x0, y0, x0 + sz - 1, y0 + sz - 1], fill=bg)
    dr.rectangle([x0 + 6, y0 + 6, x0 + sz - 7, y0 + sz - 7], outline=rim, width=5)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rim, width=6)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r0 = r - (24 if h % 3 == 0 else 15)
        dr.line([
            (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
            (cx + (r - 5) * math.cos(ang), cy + (r - 5) * math.sin(ang)),
        ], fill=hand, width=6 if h % 3 == 0 else 3)
    dr.line([(cx, cy), (cx + int(r * 0.52), cy - int(r * 0.28))], fill=hand, width=8)
    dr.line([(cx, cy), (cx - int(r * 0.26), cy - int(r * 0.66))], fill=hand, width=6)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=hand)


def make_sign_atlas():
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)
    f_big = _font(25, True)
    f_med = _font(21, True)
    f_sub = _font(19, False)

    # Top-left (u=0..0.5, v=0.75..1.0): Roda (Rosenthal)
    dr.rectangle([0, 0, 511, 255], fill=(68, 38, 32))
    dr.rectangle([10, 10, 501, 245], outline=(238, 214, 152), width=5)
    dr.text((24, 36), "EV. KIRCHE RODA (1782 / 1898)", font=f_med, fill=(252, 246, 224))
    dr.text((24, 88), "Preserved 1782 West Tower & Spire", font=f_sub, fill=(226, 218, 196))
    dr.text((24, 128), "1897-1898 Neo-Gothic Sandstone Nave", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 180), "ROSENTHAL · BURGWALD · WALDECK-FB", font=f_sub, fill=(244, 206, 122))

    # Top-right (u=0.5..1.0, v=0.75..1.0): Schemmern (Waldkappel)
    dr.rectangle([512, 0, 1023, 255], fill=(54, 46, 38))
    dr.rectangle([522, 10, 1013, 245], outline=(238, 214, 156), width=5)
    dr.text((536, 36), "EV. WEHRKIRCHE SCHEMMERN", font=f_big, fill=(252, 246, 226))
    dr.text((536, 88), "14th-c. Fortified Tower & 1590 Haube", font=f_sub, fill=(228, 218, 198))
    dr.text((536, 128), "Gothic Choir & 1789 Baroque Langhaus", font=f_sub, fill=(216, 206, 186))
    dr.text((536, 180), "WALDKAPPEL · WERRA-MEISSNER", font=f_sub, fill=(244, 208, 122))

    # Mid-left (u=0..0.5, v=0.50..0.75): Haubern (Frankenberg)
    dr.rectangle([0, 256, 511, 511], fill=(36, 48, 62))
    dr.rectangle([10, 266, 501, 501], outline=(232, 214, 158), width=5)
    dr.text((24, 292), "EV. KIRCHE HAUBERN (1963/64)", font=f_med, fill=(252, 246, 224))
    dr.text((24, 344), "Post-War Modernist Hall & Betonglas", font=f_sub, fill=(224, 218, 198))
    dr.text((24, 384), "Freestanding 19.4 m Bell Campanile", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 436), "FRANKENBERG (EDER) · BURGWALD", font=f_sub, fill=(242, 204, 118))

    # Mid-right (u=0.5..1.0, v=0.50..0.75): Fuerstenberg (Lichtenfels)
    dr.rectangle([512, 256, 1023, 511], fill=(48, 44, 42))
    dr.rectangle([522, 266, 1013, 501], outline=(240, 218, 160), width=5)
    dr.text((532, 292), "ST. MICHAELISKIRCHE FUERSTENBERG", font=f_med, fill=(254, 248, 228))
    dr.text((532, 344), "13th-c. Quarry-Stone Choir & Nave", font=f_sub, fill=(234, 224, 200))
    dr.text((532, 384), "Red-Sandstone Tracery & Onion Dome", font=f_sub, fill=(222, 212, 188))
    dr.text((532, 436), "LICHTENFELS · WALDECK · EDERSEE", font=f_sub, fill=(248, 214, 130))

    # Bottom-left (u=0..0.25, v=0..0.25): Classic Dark-Blue & Gold Church Clock Dial
    draw_clock(dr, 0, 768, 256, (26, 32, 42), (226, 190, 96), (242, 212, 118))

    # Bottom-mid (u=0.25..0.50, v=0..0.25): Fuerstenberg Sandstone Memorial Plaque
    dr.rectangle([256, 768, 511, 1023], fill=(198, 192, 178))
    dr.rectangle([272, 784, 495, 1007], outline=(126, 120, 108), width=6)
    dr.text((314, 822), "1914 - 1918", font=f_med, fill=(62, 58, 52))
    dr.text((314, 874), "1939 - 1945", font=f_med, fill=(62, 58, 52))
    dr.text((294, 932), "FUERSTENBERG", font=f_sub, fill=(78, 72, 66))

    save_jpg(im, "sign_atlas.jpg", 86)


def main():
    make_plaster("plaster_cream.jpg", (232, 224, 206), 8, 501)
    make_plaster("plaster_white.jpg", (242, 240, 235), 6, 502)
    make_ashlar("limestone_pale.jpg", [(204, 198, 184), (192, 186, 172), (214, 208, 194)], (152, 146, 134), 28, 503)
    make_ashlar("red_sandstone.jpg",  [(156, 94, 76), (142, 82, 66), (170, 106, 86)], (188, 176, 162), 26, 504)
    make_quarry_rubble("quarry_grey.jpg",
                       [(118, 108, 96), (104, 96, 88), (132, 120, 106), (92, 86, 80), (126, 104, 92)],
                       (164, 156, 142), 505, (13, 21), (16, 44))
    make_quarry_rubble("quarry_buff.jpg",
                       [(168, 152, 128), (154, 138, 114), (180, 164, 138), (138, 124, 104)],
                       (194, 184, 166), 506)
    make_quarry_rubble("quarry_red.jpg",
                       [(154, 100, 84), (138, 88, 74), (168, 116, 98), (122, 84, 72)],
                       (186, 174, 158), 507)
    make_fachwerk("fachwerk_dark.jpg", (232, 228, 218), (44, 34, 28), 508, heavy=True)
    make_fachwerk("fachwerk_red.jpg",  (236, 233, 226), (126, 42, 34), 509, heavy=True)
    make_roof("roof_slate.jpg",        [(56, 64, 76), (46, 54, 66), (68, 76, 88)], (34, 38, 46), 22, 18, 510)
    make_roof("roof_charcoal.jpg",     [(64, 64, 66), (54, 54, 58), (74, 72, 72)], (36, 36, 38), 24, 20, 511)
    make_roof("roof_clay.jpg",         [(186, 82, 46), (172, 74, 40), (198, 92, 54)], (118, 52, 34), 26, 22, 512)
    make_roof("roof_redbrown.jpg",     [(114, 68, 54), (100, 58, 46), (126, 76, 60)], (72, 42, 34), 26, 22, 513)
    make_stained_betonglas("stained_glass.jpg", 514)
    make_sign_atlas()
    print(f"[W105 TEX] Generated {len(os.listdir(TEX_DIR))} baseline JPEGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
