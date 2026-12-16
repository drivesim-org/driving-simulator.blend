#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural baseline JPEG textures (0 progressive SOF2, 0 WebP, 0 Cyrillic) for Wave 99:
  1. Wesertal-Vernawahlshausen (St. Margarethen: Buff Quarry Nave, 2-Tier 3D Fachwerk West Tower, Crimson Shutters & Slate Double-Tier Helm)
  2. Ronshausen-Machtlos (1851 Neoclassical Stone-Infill Fachwerkkirche, Tall White Arched Lattice Windows & Slate Octagonal Dachreiter)
  3. Bad Sooden-Allendorf Dudenrode (1788 White Two-Tier Baroque Saalkirche, Orange Hipped Roof & Slate Welsche Haube West Tower)
  4. Hatzfeld-Holzhausen (13th-c. 1274 Romanesque Quarry-Stone Church with Recessed Rectangular East Choir & Slate Dachreiter)
"""

import os
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave99_v300/textures"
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


def make_sign_atlas():
    im = Image.new("RGB", (1024, 1024), (24, 28, 34))
    dr = ImageDraw.Draw(im)
    f_big = _font(27, True)
    f_med = _font(23, True)
    f_sub = _font(19, False)

    # Top-left (u=0..0.5, v=0.75..1.0): Vernawahlshausen
    dr.rectangle([0, 0, 511, 255], fill=(64, 34, 32))
    dr.rectangle([10, 10, 501, 245], outline=(238, 214, 152), width=5)
    dr.text((24, 36), "ST. MARGARETHEN-KIRCHE", font=f_big, fill=(252, 246, 224))
    dr.text((24, 88), "Medieval Stone Nave & Fachwerk Tower", font=f_sub, fill=(226, 218, 196))
    dr.text((24, 128), "Crimson Louvers & Double Slate Helm", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 180), "VERNAWAHLSHAUSEN · WESERTAL", font=f_sub, fill=(244, 206, 122))

    # Top-right (u=0.5..1.0, v=0.75..1.0): Machtlos
    dr.rectangle([512, 0, 1023, 255], fill=(56, 42, 34))
    dr.rectangle([522, 10, 1013, 245], outline=(238, 214, 156), width=5)
    dr.text((536, 36), "EV. KIRCHE MACHTLOS (1851)", font=f_med, fill=(252, 246, 226))
    dr.text((536, 88), "Neoclassical Quarry-Infill Fachwerk", font=f_sub, fill=(228, 218, 198))
    dr.text((536, 128), "Arched White Lattice Windows & Spire", font=f_sub, fill=(216, 206, 186))
    dr.text((536, 180), "RONSHAUSEN · RICHELSDORFER GEBIRGE", font=f_sub, fill=(244, 208, 122))

    # Mid-left (u=0..0.5, v=0.50..0.75): Dudenrode
    dr.rectangle([0, 256, 511, 511], fill=(38, 52, 64))
    dr.rectangle([10, 266, 501, 501], outline=(232, 208, 146), width=5)
    dr.text((24, 292), "EV. KIRCHE DUDENRODE (1788)", font=f_med, fill=(252, 246, 224))
    dr.text((24, 344), "Two-Tier Baroque Hall & 1569 Font", font=f_sub, fill=(224, 218, 198))
    dr.text((24, 384), "Inset Slate West Tower & Welsche Haube", font=f_sub, fill=(214, 206, 184))
    dr.text((24, 436), "BAD SOODEN-ALLENDORF · MEISSNER", font=f_sub, fill=(242, 204, 118))

    # Mid-right (u=0.5..1.0, v=0.50..0.75): Holzhausen
    dr.rectangle([512, 256, 1023, 511], fill=(42, 52, 46))
    dr.rectangle([522, 266, 1013, 501], outline=(240, 218, 160), width=5)
    dr.text((536, 292), "EV. KIRCHE HOLZHAUSEN (1274)", font=f_med, fill=(254, 248, 228))
    dr.text((536, 344), "13th-c. Romanesque Quarry-Stone Church", font=f_sub, fill=(234, 224, 200))
    dr.text((536, 384), "Recessed Rectangular Choir & Slate Spire", font=f_sub, fill=(222, 212, 188))
    dr.text((536, 436), "HATZFELD (EDER) · WALDECK", font=f_sub, fill=(248, 214, 130))

    save_jpg(im, "sign_atlas.jpg", 86)


def main():
    make_plaster("plaster_cream.jpg", (230, 222, 204), 8, 301)
    make_plaster("plaster_white.jpg", (240, 238, 232), 7, 302)
    make_ashlar("ochre_sandstone.jpg", [(180, 162, 130), (168, 150, 118), (190, 172, 140)], (134, 122, 102), 28, 303)
    make_ashlar("red_sandstone.jpg",   [(154, 96, 80), (140, 86, 70), (166, 108, 90)], (118, 92, 80), 28, 304)
    make_quarry_rubble("quarry_buff.jpg", [(186, 168, 134), (174, 156, 122), (196, 180, 148), (158, 142, 114)], (204, 192, 168), 305)
    make_quarry_rubble("quarry_red.jpg",  [(168, 108, 90), (152, 92, 76), (186, 148, 122), (138, 84, 70)], (206, 194, 174), 306)
    make_quarry_rubble("basalt_grey.jpg", [(124, 118, 110), (108, 104, 96), (138, 130, 118), (94, 90, 84)], (164, 158, 146), 307)
    make_fachwerk("fachwerk_dark.jpg", (232, 228, 218), (44, 34, 28), 308, heavy=True)
    make_fachwerk("fachwerk_red.jpg",  (236, 233, 226), (124, 42, 34), 309, heavy=True)
    make_roof("roof_slate.jpg",    [(64, 72, 82), (54, 62, 72), (76, 84, 94)], (38, 42, 48), 24, 20, 310)
    make_roof("roof_clay.jpg",     [(184, 82, 48), (170, 74, 42), (196, 92, 54)], (118, 52, 34), 26, 22, 311)
    make_roof("roof_redbrown.jpg", [(122, 70, 52), (108, 62, 46), (134, 78, 58)], (78, 44, 34), 26, 22, 312)
    make_sign_atlas()
    print(f"[W99 TEX] Generated {len(os.listdir(TEX_DIR))} baseline JPEGs in {TEX_DIR}")


if __name__ == "__main__":
    main()
