#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 96:
  1. Neuenstein-Muehlbach (Medieval Multicolor Quarry-Stone Church, Buttress, Twin Bronze Bells & Slate Dachreiter)
  2. Gudensberg-Dissen (15th-c. 30.9m Dark Basalt Wehrturm + 1739 Pale-Limestone Octagonal Baroque Querbau & XP Crown Portal)
  3. Frankenberg-Rengershausen (1800 Upper-Eder Slate & Quarry-Stone Church with Massive 24.6m Steilpyramide Tower)
  4. Eschwege-Oberduenzebach (1732 Charles du Ry Baroque Stone Saalkirche with 3D Fachwerk Dachreiter & Werra Village)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave96_v300/textures"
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
        rh = rng.randint(15, 26)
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


def make_sign_atlas():
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)
    f_big = _font(28, True)
    f_med = _font(24, True)
    f_sub = _font(20, False)

    # Top-left (UV u=0..0.5, v=0.75..1.0): Muehlbach
    dr.rectangle([0, 0, 511, 255], fill=(64, 44, 34))
    dr.rectangle([10, 10, 501, 245], outline=(236, 214, 152), width=5)
    dr.text((28, 36), "EV. KIRCHE MUEHLBACH", font=f_big, fill=(252, 246, 224))
    dr.text((28, 88), "Medieval Quarry-Stone Hall Church", font=f_sub, fill=(224, 216, 194))
    dr.text((28, 128), "Buttress, Historic Bells & Slate Spire", font=f_sub, fill=(214, 206, 184))
    dr.text((28, 180), "NEUENSTEIN · KNUELL · WALDHESSEN", font=f_sub, fill=(242, 206, 122))

    # Top-right (UV u=0.5..1.0, v=0.75..1.0): Dissen
    dr.rectangle([512, 0, 1023, 255], fill=(38, 48, 62))
    dr.rectangle([522, 10, 1013, 245], outline=(232, 214, 162), width=5)
    dr.text((540, 36), "EV. KIRCHE DISSEN", font=f_big, fill=(252, 246, 226))
    dr.text((540, 88), "15th-c. Basalt Wehrturm (30.9 m)", font=f_sub, fill=(228, 218, 198))
    dr.text((540, 128), "1739 Limestone Octagonal Nave & Spire", font=f_sub, fill=(216, 206, 186))
    dr.text((540, 180), "GUDENSBERG · CHATTENGAU · HESSEN", font=f_sub, fill=(244, 208, 122))

    # Mid-left (UV u=0..0.5, v=0.50..0.75): Rengershausen
    dr.rectangle([0, 256, 511, 511], fill=(44, 54, 48))
    dr.rectangle([10, 266, 501, 501], outline=(232, 208, 146), width=5)
    dr.text((28, 292), "EV. KIRCHE RENGERSHAUSEN", font=f_med, fill=(252, 246, 224))
    dr.text((28, 344), "Historic Upper-Eder Village Church (1800)", font=f_sub, fill=(224, 218, 198))
    dr.text((28, 384), "Steep Slate Pyramid Tower (24.6 m)", font=f_sub, fill=(214, 206, 184))
    dr.text((28, 436), "FRANKENBERG (EDER) · WALDECK", font=f_sub, fill=(242, 204, 118))

    # Mid-right (UV u=0.5..1.0, v=0.50..0.75): Oberduenzebach
    dr.rectangle([512, 256, 1023, 511], fill=(86, 46, 32))
    dr.rectangle([522, 266, 1013, 501], outline=(244, 224, 168), width=5)
    dr.text((536, 292), "EV. KIRCHE OBERDUENZEBACH", font=f_med, fill=(254, 248, 228))
    dr.text((536, 344), "1732 Baroque Church by Charles du Ry", font=f_sub, fill=(236, 226, 202))
    dr.text((536, 384), "Red Sandstone Portal & Fachwerk Tower", font=f_sub, fill=(226, 214, 188))
    dr.text((536, 436), "ESCHWEGE · WERRA-MEISSNER", font=f_sub, fill=(250, 218, 134))

    # Bottom-left (UV u=0..0.25, v=0..0.25): Dissen 1739 Pale-Stone Chi-Rho + Crown Portal Monogram (1:1 photo!)
    dr.rectangle([0, 768, 255, 1023], fill=(218, 214, 202))
    dr.rectangle([16, 784, 239, 1007], outline=(146, 140, 128), width=6)
    # Royal crown above Chi-Rho
    cx, cy = 128, 845
    dr.polygon([(cx - 40, cy + 16), (cx - 48, cy - 18), (cx - 18, cy - 2), (cx, cy - 28),
                (cx + 18, cy - 2), (cx + 48, cy - 18), (cx + 40, cy + 16)], outline=(44, 44, 44), width=5)
    dr.rectangle([cx - 40, cy + 14, cx + 40, cy + 26], fill=(44, 44, 44))
    # Chi-Rho (X + P)
    px_c, py_c = 128, 932
    dr.line([(px_c, py_c - 54), (px_c, py_c + 56)], fill=(40, 40, 40), width=7)
    dr.arc([px_c - 4, py_c - 54, px_c + 34, py_c - 12], -90, 90, fill=(40, 40, 40), width=7)
    dr.line([(px_c - 34, py_c - 18), (px_c + 34, py_c + 44)], fill=(40, 40, 40), width=7)
    dr.line([(px_c + 34, py_c - 18), (px_c - 34, py_c + 44)], fill=(40, 40, 40), width=7)

    # Bottom-mid (UV u=0.25..0.5, v=0..0.25): Oberduenzebach 1732 Sandstone Portal Plaque
    dr.rectangle([256, 768, 511, 1023], fill=(162, 108, 88))
    dr.rectangle([268, 780, 499, 1011], outline=(98, 62, 48), width=6)
    dr.text((294, 836), "ANNO 1732", font=f_big, fill=(244, 236, 222))
    dr.text((284, 902), "CHARLES DU RY", font=f_med, fill=(238, 224, 204))

    save_jpg(im, "sign_atlas.jpg", 86)


def main():
    make_plaster("plaster_cream.jpg", (230, 222, 204), 8, 201)
    make_plaster("plaster_white.jpg", (238, 236, 230), 7, 202)
    make_ashlar("limestone_pale.jpg", [(204, 200, 190), (192, 188, 178), (214, 210, 200)], (152, 148, 140), 22, 203)
    make_ashlar("ochre_sandstone.jpg", [(178, 160, 128), (166, 148, 116), (188, 170, 138)], (134, 122, 102), 28, 204)
    make_ashlar("red_sandstone.jpg",   [(156, 100, 82), (144, 90, 72), (168, 112, 92)], (118, 92, 80), 28, 205)
    make_quarry_rubble("quarry_warm.jpg", [(158, 112, 84), (138, 86, 68), (176, 148, 114), (122, 106, 92)], (192, 180, 160), 206)
    make_quarry_rubble("basalt_dark.jpg", [(98, 92, 84), (82, 78, 72), (114, 104, 92), (72, 70, 68)], (146, 140, 130), 207)
    make_fachwerk("fachwerk_dark.jpg", (232, 228, 218), (44, 34, 28), 208, heavy=True)
    make_fachwerk("fachwerk_red.jpg",  (236, 233, 226), (124, 42, 34), 209, heavy=True)
    make_roof("roof_slate.jpg",    [(64, 72, 82), (54, 62, 72), (76, 84, 94)], (38, 42, 48), 24, 20, 210)
    make_roof("roof_charcoal.jpg", [(44, 48, 54), (36, 40, 46), (54, 58, 64)], (26, 28, 32), 24, 20, 211)
    make_roof("roof_clay.jpg",     [(168, 72, 48), (154, 64, 42), (180, 82, 54)], (110, 48, 34), 26, 22, 212)
    make_roof("roof_redbrown.jpg", [(118, 68, 52), (106, 60, 46), (130, 76, 58)], (76, 44, 34), 26, 22, 213)
    make_sign_atlas()
    print(f"[W96 TEX] Generated {len(os.listdir(TEX_DIR))} baseline JPEGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
