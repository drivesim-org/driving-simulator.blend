#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 57 Procedural PBR Texture Generator (100% baseline JPEG / PNG, zero WebP, zero SOF2, zero Cyrillic).
Covers all 4 historic Hessian valley landmarks:
  1. Wehretal-Reichensachsen (B 27/B 452 — 58.8m sandstone/slate church tower, Baroque hipped clay nave, Werra Fachwerk)
  2. Ludwigsau-Friedlos (B 27 Fulda Valley — 32.8m stone church & steep spire, yellow B 27 sign, Fulda Fachwerk)
  3. Melsungen-Roehrenfurth (B 83 Fulda Loop — stone-and-Fachwerk village church + slate Dachreiter turret)
  4. Fritzlar-Geismar (723 AD Donareiche — fortified sandstone Wehrkirche bastion wall, white-dial square clock, curved Baroque dome)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave57_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(img, name, quality=84):
    path = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(path, "JPEG", quality=quality, progressive=False, optimize=True)
    return path


def save_png(img, name):
    path = os.path.join(TEX_DIR, name)
    img.save(path, "PNG", optimize=True)
    return path


def load_font(size, bold=True):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_plaster(name, base_rgb, seed):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), base_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(1600):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        r = rng.randint(3, 18)
        k = rng.uniform(0.95, 1.04)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=tuple(max(20, min(248, int(v * k))) for v in base_rgb))
    img = img.filter(ImageFilter.GaussianBlur(1.4))
    save_jpg(img, name, 83)


def gen_rubble_stone(name, palette, mortar=(124, 116, 106), rows=18, cols=8, seed=571):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), mortar)
    dr = ImageDraw.Draw(img)
    rh = H / rows
    for r in range(rows):
        y0, y1 = int(r * rh) + 2, int((r + 1) * rh) - 2
        x = -rng.randint(0, 35)
        while x < W + 20:
            bw = rng.randint(int(W / cols * 0.62), int(W / cols * 1.48))
            base = rng.choice(palette)
            k = rng.uniform(0.84, 1.14)
            col = tuple(max(24, min(238, int(v * k))) for v in base)
            dr.rectangle([x + 2, y0, x + bw - 2, y1], fill=col)
            x += bw
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    save_jpg(img, name, 84)


def gen_fachwerk(name, plaster_rgb, timber_rgb, seed=572):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), plaster_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        k = rng.uniform(0.95, 1.03)
        dr.ellipse([x - 8, y - 8, x + 8, y + 8], fill=tuple(max(20, min(246, int(v * k))) for v in plaster_rgb))
    for y in (0, 128, 256, 384, 502):
        dr.rectangle([0, y, W, min(H, y + 14)], fill=timber_rgb)
    for x in (0, 128, 256, 384, 500):
        dr.rectangle([x, 0, min(W, x + 14), H], fill=timber_rgb)
    for row in range(4):
        y0, y1 = row * 128 + 10, (row + 1) * 128
        for col_i in range(4):
            x0, x1 = col_i * 128 + 10, (col_i + 1) * 128
            if (row + col_i) % 2 == 0:
                dr.line([x0, y1, x1, y0], fill=timber_rgb, width=11)
            else:
                dr.line([x0, y0, x1, y1], fill=timber_rgb, width=11)
    save_jpg(img, name, 84)


def gen_roof_tiles(name, base_rgb, rows=24, cols=22, seed=573):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (max(10, base_rgb[0] - 42), max(10, base_rgb[1] - 32), max(10, base_rgb[2] - 28)))
    dr = ImageDraw.Draw(img)
    rh, cw = H / rows, W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0, y1 = int(r * rh) + 1, int((r + 1) * rh) - 1
        for c in range(-1, cols + 2):
            x0, x1 = int(c * cw + off) + 1, int((c + 1) * cw + off) - 1
            k = rng.uniform(0.84, 1.14)
            col = tuple(max(14, min(240, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
            dr.line([x0, y1, x1, y1], fill=(max(10, col[0] - 30), max(10, col[1] - 22), max(10, col[2] - 18)), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    save_jpg(img, name, 84)


def gen_cobble(name, base_rgb=(136, 132, 126), seed=574):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (72, 70, 68))
    dr = ImageDraw.Draw(img)
    rows, cols = 22, 18
    rh, cw = H / rows, W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        for c in range(-1, cols + 2):
            x0, y0 = int(c * cw + off) + 2, int(r * rh) + 2
            x1, y1 = int((c + 1) * cw + off) - 2, int((r + 1) * rh) - 2
            k = rng.uniform(0.80, 1.15)
            dr.rectangle([x0, y0, x1, y1], fill=tuple(max(20, min(230, int(v * k))) for v in base_rgb))
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    save_jpg(img, name, 83)


def draw_clock_face(dr, cx, cy, rad, bg, rim, hands, square=False):
    if square:
        dr.rectangle([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=rim, width=9)
        dr.ellipse([cx - int(rad * 0.86), cy - int(rad * 0.86), cx + int(rad * 0.86), cy + int(rad * 0.86)], outline=rim, width=4)
    else:
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=rim, width=8)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r0 = rad * (0.66 if i % 3 == 0 else 0.74)
        r1 = rad * 0.86
        dr.line([cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                 cx + math.cos(ang) * r1, cy + math.sin(ang) * r1],
                fill=hands, width=6 if i % 3 == 0 else 3)
    for ang_deg, length, w in [(-150, 0.52, 7), (-30, 0.72, 5)]:
        ang = math.radians(ang_deg)
        dr.line([cx, cy, cx + math.cos(ang) * rad * length, cy + math.sin(ang) * rad * length], fill=hands, width=w)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=rim)


def draw_sign_cell(dr, box, bg, fg, accent, line1, line2="", border=6):
    x0, y0, x1, y1 = box
    dr.rectangle([x0, y0, x1, y1], fill=bg, outline=accent, width=border)
    dr.rectangle([x0 + 11, y0 + 11, x1 - 11, y1 - 11], outline=accent, width=2)
    max_w = (x1 - x0) - 48
    sz1 = 44
    while sz1 > 16 and dr.textlength(line1, font=load_font(sz1, bold=True)) > max_w:
        sz1 -= 2
    f1 = load_font(sz1, bold=True)
    w1 = dr.textlength(line1, font=f1)
    if line2:
        sz2 = 26
        while sz2 > 13 and dr.textlength(line2, font=load_font(sz2, bold=False)) > max_w:
            sz2 -= 2
        f2 = load_font(sz2, bold=False)
        w2 = dr.textlength(line2, font=f2)
        dr.text(((x0 + x1 - w1) * 0.5, y0 + (y1 - y0) * 0.24), line1, fill=fg, font=f1)
        dr.text(((x0 + x1 - w2) * 0.5, y0 + (y1 - y0) * 0.60), line2, fill=accent, font=f2)
    else:
        dr.text(((x0 + x1 - w1) * 0.5, y0 + (y1 - y0) * 0.36), line1, fill=fg, font=f1)


def gen_sign_atlas():
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (28, 32, 38))
    dr = ImageDraw.Draw(img)

    # Row 0 (0..256): Donareiche 723 AD Geismar monument (full width)
    draw_sign_cell(dr, (12, 12, 1012, 244), (58, 44, 32), (248, 240, 214), (222, 188, 102),
                   "DONAREICHE · ANNO 723 · ST. BONIFATIUS", "WEHRKIRCHE ST. MARTIN · FRITZLAR-GEISMAR")

    # Row 1 (256..512): Ev. Kirche Reichensachsen (left) | Yellow B 27 / B 452 Wehretal sign (right)
    draw_sign_cell(dr, (12, 268, 500, 500), (46, 52, 62), (246, 244, 236), (220, 188, 108),
                   "EV. KIRCHE REICHENSACHSEN", "WEHRETAL · STEINWEG")
    draw_sign_cell(dr, (524, 268, 1012, 500), (242, 198, 28), (18, 20, 24), (18, 20, 24),
                   "B 27 · BAD HERSFELD / BEBRA", "LUDWIGSAU-FRIEDLOS · FULDATAL", border=8)

    # Row 2 (512..768): Ev. Kirche Friedlos (left) | Ev. Kirche Roehrenfurth (right)
    draw_sign_cell(dr, (12, 524, 500, 756), (44, 56, 72), (246, 244, 238), (224, 192, 112),
                   "EV. KIRCHE FRIEDLOS", "LUDWIGSAU · FULDATAL")
    draw_sign_cell(dr, (524, 524, 1012, 756), (72, 42, 34), (246, 240, 224), (222, 188, 114),
                   "EV. KIRCHE ROEHRENFURTH", "MELSUNGEN · B 83 FULDASCHLEIFE")

    # Row 3 (768..1024): Dark golden round clock | White-dial square Geismar clock | B 452 sign | B 83 sign
    draw_clock_face(dr, 128, 896, 104, bg=(22, 28, 42), rim=(218, 184, 92), hands=(244, 216, 122), square=False)
    draw_clock_face(dr, 384, 896, 102, bg=(242, 240, 234), rim=(46, 48, 52), hands=(22, 24, 28), square=True)
    draw_sign_cell(dr, (520, 780, 760, 1012), (242, 198, 28), (18, 20, 24), (18, 20, 24),
                   "B 27 / B 452", "REICHENSACHSEN", border=7)
    draw_sign_cell(dr, (776, 780, 1012, 1012), (242, 198, 28), (18, 20, 24), (18, 20, 24),
                   "B 83", "ROEHRENFURTH", border=7)

    save_png(img, "w57_sign_atlas.png")


if __name__ == "__main__":
    gen_plaster("w57_white.jpg", (238, 236, 228), 5701)
    gen_plaster("w57_cream.jpg", (228, 214, 188), 5702)
    gen_plaster("w57_ochre.jpg", (214, 182, 128), 5703)
    gen_plaster("w57_rose.jpg",  (204, 162, 146), 5704)
    gen_rubble_stone("w57_red_fort.jpg", [(158, 92, 68), (138, 78, 58), (182, 148, 114), (122, 74, 58)], (134, 124, 112), 16, 7, 5705)
    gen_rubble_stone("w57_fieldstone.jpg", [(156, 140, 114), (128, 114, 94), (174, 158, 130), (110, 98, 84)], (142, 134, 120), 18, 8, 5706)
    gen_rubble_stone("w57_sandstone.jpg", [(184, 152, 120), (164, 132, 104), (194, 166, 134)], (128, 120, 112), 16, 7, 5707)
    gen_fachwerk("w57_fw_dark.jpg",    (234, 228, 216), (44, 34, 28), 5708)
    gen_fachwerk("w57_fw_crimson.jpg", (226, 210, 184), (112, 34, 28), 5709)
    gen_roof_tiles("w57_roof_slate.jpg", (54, 58, 66), 24, 22, 5710)
    gen_roof_tiles("w57_roof_clay.jpg",  (172, 76, 46), 24, 22, 5711)
    gen_roof_tiles("w57_roof_brown.jpg", (92, 60, 46), 24, 22, 5712)
    gen_cobble("w57_cobble.jpg", (142, 138, 132), 5713)
    gen_sign_atlas()
    print("Generated all Wave 57 textures cleanly in", TEX_DIR)
