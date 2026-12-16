#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 102:
  1. Soehrewald-Wattenbach (Gothic Red-Sandstone Wehrturm & Nave with 2-Tier Dark-Slate Welsche Haube & Weathercock)
  2. Grossalmerode-Rommerode (1838-1839 Matthei Red-Sandstone Neoclassical Church, Tall Silver-Slate Tower, Crimson Louvers & Mint Clock)
  3. Schwalmstadt-Trutzhain (1964 Josef Bieling Modernist A-Frame Tent Church Maria-Hilf with 3D White Betonmasswerk Lattice & Campanile)
  4. Neukirchen-Christerode (1627 Medieval Quarry-Stone Chapel, Crimson-Timber Fachwerk Gable & 6-Sided Slate Welsche Haube)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave102_v300/textures"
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
        rh = rng.randint(15, 25)
        x = rng.randint(-18, 0)
        while x < 512:
            w = rng.randint(20, 50)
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
    f_big = _font(27, True)
    f_med = _font(23, True)
    f_sub = _font(19, False)

    # Top-left (u=0..0.5, v=0.75..1.0): Wattenbach
    dr.rectangle([0, 0, 511, 255], fill=(66, 38, 32))
    dr.rectangle([10, 10, 501, 245], outline=(238, 214, 152), width=5)
    dr.text((24, 36), "EV. KIRCHE WATTENBACH", font=f_big, fill=(252, 246, 224))
    dr.text((24, 88), "Gothic Sandstone Wehrturm (25.5 m)", font=f_sub, fill=(226, 218, 196))
    dr.text((24, 128), "Two-Tier Dark-Slate Welsche Haube", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 180), "SOEHREWALD · LANDKREIS KASSEL", font=f_sub, fill=(244, 206, 122))

    # Top-right (u=0.5..1.0, v=0.75..1.0): Rommerode
    dr.rectangle([512, 0, 1023, 255], fill=(74, 42, 34))
    dr.rectangle([522, 10, 1013, 245], outline=(238, 214, 156), width=5)
    dr.text((536, 36), "EV. KIRCHE ROMMERODE", font=f_big, fill=(252, 246, 226))
    dr.text((536, 88), "1838-1839 Matthei Sandstone Hall", font=f_sub, fill=(228, 218, 198))
    dr.text((536, 128), "Silver-Slate Tower & Crimson Louvers", font=f_sub, fill=(216, 206, 186))
    dr.text((536, 180), "GROSSALMERODE · WERRA-MEISSNER", font=f_sub, fill=(244, 208, 122))

    # Mid-left (u=0..0.5, v=0.50..0.75): Trutzhain
    dr.rectangle([0, 256, 511, 511], fill=(36, 48, 62))
    dr.rectangle([10, 266, 501, 501], outline=(232, 214, 158), width=5)
    dr.text((24, 292), "WALLFAHRTSKIRCHE MARIA-HILF", font=f_med, fill=(252, 246, 224))
    dr.text((24, 344), "1964-1965 Tent Church by Josef Bieling", font=f_sub, fill=(224, 218, 198))
    dr.text((24, 384), "A-Frame Betonmasswerk & Campanile", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 436), "TRUTZHAIN · SCHWALMSTADT", font=f_sub, fill=(242, 204, 118))

    # Mid-right (u=0.5..1.0, v=0.50..0.75): Christerode
    dr.rectangle([512, 256, 1023, 511], fill=(54, 46, 38))
    dr.rectangle([522, 266, 1013, 501], outline=(240, 218, 160), width=5)
    dr.text((536, 292), "EV. KIRCHE CHRISTERODE (1627)", font=f_med, fill=(254, 248, 228))
    dr.text((536, 344), "Medieval Quarry-Stone Knüll Chapel", font=f_sub, fill=(234, 224, 200))
    dr.text((536, 384), "Fachwerk Gable & 6-Sided Slate Haube", font=f_sub, fill=(222, 212, 188))
    dr.text((536, 436), "NEUKIRCHEN · KNUELL · SCHWALM-EDER", font=f_sub, fill=(248, 214, 130))

    # Bottom-left (u=0..0.25, v=0..0.25): Rommerode Mint-White Clock Dial (1:1 photo!)
    draw_clock(dr, 0, 768, 256, (214, 232, 218), (44, 62, 52), (24, 30, 28))

    # Bottom-mid (u=0.25..0.50, v=0..0.25): Christerode Pale-Sandstone Memorial Tablet (1:1 photo!)
    dr.rectangle([256, 768, 511, 1023], fill=(208, 200, 184))
    dr.rectangle([272, 784, 495, 1007], outline=(136, 128, 114), width=6)
    dr.text((318, 822), "1914 - 1918", font=f_med, fill=(68, 64, 58))
    dr.text((318, 874), "1939 - 1945", font=f_med, fill=(68, 64, 58))
    dr.text((302, 932), "CHRISTERODE", font=f_sub, fill=(84, 78, 70))

    save_jpg(im, "sign_atlas.jpg", 86)


def main():
    make_plaster("plaster_cream.jpg", (230, 222, 204), 8, 401)
    make_plaster("plaster_white.jpg", (242, 240, 236), 6, 402)
    make_ashlar("ochre_sandstone.jpg", [(180, 162, 130), (168, 150, 118), (190, 172, 140)], (134, 122, 102), 28, 403)
    make_ashlar("red_sandstone.jpg",   [(148, 96, 80), (134, 86, 72), (162, 108, 92)], (188, 176, 162), 26, 404)
    make_ashlar("brick_grey.jpg",      [(132, 124, 112), (118, 112, 100), (144, 134, 122)], (96, 90, 82), 16, 405)
    make_quarry_rubble("quarry_buff.jpg", [(172, 154, 128), (156, 138, 114), (184, 168, 142), (140, 126, 106)], (196, 186, 166), 406)
    make_quarry_rubble("quarry_red.jpg",  [(156, 104, 88), (140, 90, 76), (172, 126, 106), (126, 86, 74)], (188, 176, 160), 407)
    make_fachwerk("fachwerk_dark.jpg", (232, 228, 218), (44, 34, 28), 408, heavy=True)
    make_fachwerk("fachwerk_red.jpg",  (236, 233, 226), (124, 42, 34), 409, heavy=True)
    make_roof("roof_slate.jpg",        [(58, 66, 78), (48, 56, 68), (70, 78, 90)], (36, 40, 48), 24, 20, 410)
    make_roof("roof_slate_silver.jpg", [(148, 158, 168), (136, 146, 156), (160, 170, 178)], (96, 104, 112), 22, 16, 411)
    make_roof("roof_clay.jpg",         [(186, 82, 46), (172, 74, 40), (198, 92, 54)], (118, 52, 34), 26, 22, 412)
    make_roof("roof_redbrown.jpg",     [(114, 68, 54), (100, 58, 46), (126, 76, 60)], (72, 42, 34), 26, 22, 413)
    make_sign_atlas()
    print(f"[W102 TEX] Generated {len(os.listdir(TEX_DIR))} baseline JPEGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
