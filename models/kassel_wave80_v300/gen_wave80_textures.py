#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 80:
  1. Neuenstein-Obergeis (1350/1858 Ev. Kirche Obergeis, 39.1m Wehrturm)
  2. Haina-Loehlbach (Historic Ev. Fachwerkkirche Loehlbach, 477m)
  3. Weissenborn / Werra-Meissner (Ev. Kirche Weissenborn, Fachwerk + Welsche Haube)
  4. Bad Emstal-Balhorn (1743/1906 Neo-Baroque Cruciform Ev. Kirche Balhorn)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave80_v300/textures"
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


def make_plaster(name, base, var=11, seed=1):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), base)
    px = im.load()
    for y in range(512):
        for x in range(512):
            d = rng.randint(-var, var)
            px[x, y] = tuple(max(0, min(255, c + d)) for c in base)
    save_jpg(im, name, 80)


def make_ashlar(name, base_list, mortar, row_h=30, seed=11):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    y = 0
    row = 0
    while y < 512:
        rh = row_h + rng.randint(-3, 3)
        x = -(row % 2) * 32
        while x < 512:
            w = rng.randint(44, 78)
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
        rh = rng.randint(18, 30)
        x = rng.randint(-18, 0)
        while x < 512:
            w = rng.randint(24, 56)
            bc = rng.choice(stones)
            c = tuple(max(0, min(255, ch + rng.randint(-14, 14))) for ch in bc)
            x0, x1 = max(0, x + 2), min(511, x + w - 1)
            y0, y1 = max(0, y + 2), min(511, y + rh - 1)
            if x1 >= x0 and y1 >= y0:
                dr.rectangle([x0, y0, x1, y1], fill=c)
            x += w
        y += rh
    save_jpg(im, name, 82)


def make_fachwerk(name, plaster, beam, seed=31, st_andrew=False):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), plaster)
    dr = ImageDraw.Draw(im)
    px = im.load()
    for y in range(512):
        for x in range(512):
            d = rng.randint(-7, 7)
            px[x, y] = tuple(max(0, min(255, c + d)) for c in plaster)
    # Horizontal sill, rail & top plate beams
    for y in (0, 128, 256, 384, 500):
        dr.rectangle([0, max(0, y - 7), 511, min(511, y + 7)], fill=beam)
    # Vertical posts
    for x in (0, 128, 256, 384, 504):
        dr.rectangle([max(0, x - 6), 0, min(511, x + 6), 511], fill=beam)
    # Diagonal Hessian braces (and optional St. Andrew's crosses as in Weissenborn!)
    for by in (0, 256):
        dr.line([(6, by + 250), (122, by + 6)], fill=beam, width=10)
        dr.line([(504, by + 250), (390, by + 6)], fill=beam, width=10)
        if st_andrew:
            for bx in (128, 256):
                dr.line([(bx + 8, by + 134), (bx + 120, by + 250)], fill=beam, width=9)
                dr.line([(bx + 120, by + 134), (bx + 8, by + 250)], fill=beam, width=9)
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
    # Left: Obergeis
    dr.rectangle([0, 0, 511, 255], fill=(122, 34, 30))
    dr.rectangle([10, 10, 501, 245], outline=(232, 206, 152), width=5)
    dr.text((256, 86), "EV. KIRCHE OBERGEIS", fill=(252, 245, 226), font=f_big, anchor="mm")
    dr.text((256, 146), "WEHRTURM UM 1350 - SAALBAU 1858", fill=(238, 212, 162), font=f_sub, anchor="mm")
    dr.text((256, 192), "NEUENSTEIN - KNUELL", fill=(230, 204, 156), font=f_sub, anchor="mm")

    # Right: Loehlbach
    dr.rectangle([512, 0, 1023, 255], fill=(32, 66, 46))
    dr.rectangle([522, 10, 1013, 245], outline=(235, 214, 158), width=5)
    dr.text((768, 86), "KIRCHE LOEHLBACH", fill=(250, 246, 234), font=f_big, anchor="mm")
    dr.text((768, 146), "HESSISCHE FACHWERKKIRCHE - 477 M", fill=(230, 214, 165), font=f_sub, anchor="mm")
    dr.text((768, 192), "HAINA (KLOSTER) - KELLERWALD", fill=(224, 208, 160), font=f_sub, anchor="mm")

    # Second row (PIL y=256..512 -> UV v=0.50..0.75)
    # Left: Weissenborn
    dr.rectangle([0, 256, 511, 511], fill=(42, 54, 72))
    dr.rectangle([10, 266, 501, 501], outline=(230, 202, 142), width=5)
    dr.text((256, 342), "KIRCHE WEISSENBORN", fill=(250, 246, 236), font=f_big, anchor="mm")
    dr.text((256, 402), "FACHWERKSCHIFF & WELSCHE HAUBE", fill=(232, 208, 152), font=f_sub, anchor="mm")
    dr.text((256, 448), "WERRA-MEISSNER - GRABURG", fill=(222, 198, 144), font=f_sub, anchor="mm")

    # Right: Balhorn
    dr.rectangle([512, 256, 1023, 511], fill=(112, 34, 36))
    dr.rectangle([522, 266, 1013, 501], outline=(232, 214, 168), width=5)
    dr.text((768, 342), "EV. KIRCHE BALHORN", fill=(252, 246, 232), font=f_big, anchor="mm")
    dr.text((768, 402), "WEHRTURM 1743 - KREUZBAU 1906", fill=(236, 214, 164), font=f_sub, anchor="mm")
    dr.text((768, 448), "BAD EMSTAL - HABICHTSWALD", fill=(228, 206, 156), font=f_sub, anchor="mm")

    # Bottom row (PIL y=768..1024 -> UV v=0.0..0.25) - Clock dials
    draw_clock(dr, 0, 768, 256, (26, 30, 36), (222, 184, 74), (236, 204, 96))
    draw_clock(dr, 256, 768, 256, (242, 238, 228), (44, 48, 56), (28, 30, 36))

    save_jpg(im, "sign_atlas.jpg", 86)


if __name__ == "__main__":
    make_plaster("plaster_cream.jpg", (230, 219, 194), 10, 1)
    make_plaster("plaster_white.jpg", (236, 233, 226), 9, 2)
    make_ashlar("grey_sandstone.jpg", [(156, 154, 148), (168, 166, 158), (144, 142, 136), (174, 170, 160)], (118, 116, 110), 28, 11)
    make_ashlar("red_sandstone.jpg", [(172, 114, 92), (162, 104, 84), (182, 124, 100), (154, 98, 78)], (124, 96, 82), 28, 12)
    make_quarry_rubble("quarry_stone.jpg", [(148, 134, 118), (132, 118, 104), (162, 138, 116), (118, 108, 98), (166, 116, 94)], (178, 168, 152), 21)
    make_quarry_rubble("bunt_rubble.jpg", [(178, 118, 96), (162, 104, 84), (190, 144, 120), (144, 96, 80)], (202, 188, 170), 22)
    make_fachwerk("fachwerk_dark.jpg", (236, 232, 222), (48, 34, 24), 31, st_andrew=False)
    make_fachwerk("fachwerk_cross.jpg", (238, 234, 225), (56, 36, 24), 32, st_andrew=True)
    make_fachwerk("fachwerk_red.jpg", (234, 228, 214), (138, 44, 34), 33, st_andrew=False)
    make_roof("roof_slate.jpg", [(68, 74, 82), (60, 66, 74), (76, 82, 90), (54, 60, 68)], (40, 44, 50), 26, 20, 41)
    make_roof("roof_clay.jpg", [(176, 78, 46), (186, 86, 52), (164, 70, 42), (192, 92, 56)], (118, 48, 28), 26, 20, 42)
    make_roof("roof_darkbrown.jpg", [(74, 64, 58), (84, 72, 64), (66, 58, 52), (92, 78, 68)], (44, 38, 34), 26, 20, 43)
    make_sign_atlas()
    print("Generated all Wave 80 textures cleanly in", TEX_DIR)
