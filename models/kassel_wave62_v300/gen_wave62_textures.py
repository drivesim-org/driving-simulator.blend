#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 62 Procedural PBR Texture Generator (100% baseline JPEG / PNG, zero WebP, zero SOF2, zero Cyrillic).
Covers all 4 landmarks:
  1. Witzenhausen-Kleinalmerode (butter-cream church plaster, red-sandstone quoins & surrounds, dark-brown tile roof, slate Dachreiter)
  2. Eschwege-Niederhone (B 27 Apostelkirche campanile & folded slate tent roof, sandstone, yellow B 27 Eschwege sign)
  3. Rosenthal (Hessen) (16th-c. quarry-stone Stadtkirche + overhanging Fachwerk belfry story + slate lantern cupola)
  4. Bad Wildungen-Bergfreiheit (Schneewittchenhaus pure-white plaster with deep Ochsenblutrot burgundy beams & vertical weathered timber gable!)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave62_v300/textures"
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


def gen_rubble_stone(name, palette, mortar=(128, 120, 110), rows=18, cols=8, seed=621):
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
            dr.rectangle([x + 2, y0, x + bw - 2, y1], fill=tuple(max(24, min(238, int(v * k))) for v in base))
            x += bw
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    save_jpg(img, name, 84)


def gen_fachwerk(name, plaster_rgb, timber_rgb, seed=622):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), plaster_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        k = rng.uniform(0.95, 1.03)
        dr.ellipse([x - 8, y - 8, x + 8, y + 8], fill=tuple(max(20, min(246, int(v * k))) for v in plaster_rgb))
    for y in (0, 128, 256, 384, 500):
        dr.rectangle([0, y, W, min(H, y + 16)], fill=timber_rgb)
    for x in (0, 128, 256, 384, 498):
        dr.rectangle([x, 0, min(W, x + 16), H], fill=timber_rgb)
    for row in range(4):
        y0, y1 = row * 128 + 12, (row + 1) * 128
        for col_i in range(4):
            x0, x1 = col_i * 128 + 12, (col_i + 1) * 128
            if (row + col_i) % 2 == 0:
                dr.line([x0, y1, x1, y0], fill=timber_rgb, width=12)
            else:
                dr.line([x0, y0, x1, y1], fill=timber_rgb, width=12)
    save_jpg(img, name, 85)


def gen_vertical_timber(name, base_rgb=(156, 146, 134), boards=26, seed=623):
    """Weathered silver-wood vertical planked gable cladding (1:1 Bergfreiheit Schneewittchenhaus!)."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (72, 66, 60))
    dr = ImageDraw.Draw(img)
    bw = W / boards
    for c in range(boards):
        x0, x1 = int(c * bw) + 1, int((c + 1) * bw) - 1
        k = rng.uniform(0.84, 1.14)
        col = tuple(max(30, min(230, int(v * k))) for v in base_rgb)
        dr.rectangle([x0, 0, x1, H], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    save_jpg(img, name, 84)


def gen_roof_tiles(name, base_rgb, rows=24, cols=22, seed=624):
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


def draw_clock_face(dr, cx, cy, rad, bg=(22, 28, 42), rim=(218, 184, 92), hands=(244, 216, 122)):
    dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=rim, width=8)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r0 = rad * (0.68 if i % 3 == 0 else 0.76)
        r1 = rad * 0.90
        dr.line([cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                 cx + math.cos(ang) * r1, cy + math.sin(ang) * r1],
                fill=hands, width=6 if i % 3 == 0 else 3)
    for ang_deg, length, w in [(-150, 0.52, 7), (-30, 0.74, 5)]:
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

    # Row 0: Schneewittchendorf Bergfreiheit (full width!)
    draw_sign_cell(dr, (12, 12, 1012, 244), (96, 26, 28), (248, 246, 238), (234, 198, 104),
                   "SCHNEEWITTCHENDORF BERGFREIHEIT", "SCHNEEWITTCHENHAUS · KELLERWALD · BAD WILDUNGEN")

    # Row 1: Ev. Kirche Kleinalmerode (left) | Yellow B 27 Eschwege-Niederhone sign (right)
    draw_sign_cell(dr, (12, 268, 500, 500), (62, 42, 38), (246, 242, 224), (222, 188, 110),
                   "EV. KIRCHE KLEINALMERODE", "WITZENHAUSEN · KAUFUNGER WALD")
    draw_sign_cell(dr, (524, 268, 1012, 500), (242, 198, 28), (18, 20, 24), (18, 20, 24),
                   "B 27 · ESCHWEGE / NIEDERHONE", "WERRATAL · APOSTELKIRCHE", border=8)

    # Row 2: Ev. Stadtkirche Rosenthal (left) | Rathaus Rosenthal (right)
    draw_sign_cell(dr, (12, 524, 500, 756), (48, 44, 42), (246, 242, 232), (222, 188, 108),
                   "STADTKIRCHE ROSENTHAL", "16. JH. · BURGWALD (HESSEN)")
    draw_sign_cell(dr, (524, 524, 1012, 756), (72, 36, 32), (246, 240, 224), (222, 188, 112),
                   "RATHAUS ROSENTHAL", "AM RATHAUS · BURGWALD")

    # Row 3: Clock (left) + Ev. Kirche Bergfreiheit (mid) + Apostelkirche (right)
    draw_clock_face(dr, 128, 896, 104)
    draw_sign_cell(dr, (268, 780, 632, 1012), (42, 54, 48), (246, 244, 234), (222, 190, 108),
                   "EV. KIRCHE BERGFREIHEIT", "ZUM FINSTERTAL · KELLERWALD")
    draw_sign_cell(dr, (648, 780, 1012, 1012), (38, 46, 58), (246, 244, 236), (220, 188, 110),
                   "APOSTELKIRCHE", "ESCHWEGE-NIEDERHONE")

    save_png(img, "w62_sign_atlas.png")


if __name__ == "__main__":
    gen_plaster("w62_butter_cream.jpg", (234, 224, 174), 6201)
    gen_plaster("w62_white.jpg",        (240, 238, 232), 6202)
    gen_plaster("w62_cream.jpg",        (228, 214, 188), 6203)
    gen_plaster("w62_ochre.jpg",        (214, 182, 128), 6204)
    gen_rubble_stone("w62_quarry_stone.jpg", [(158, 146, 128), (132, 122, 108), (176, 164, 142), (112, 104, 94)], (134, 126, 114), 18, 8, 6205)
    gen_rubble_stone("w62_red_sand.jpg",     [(166, 98, 84), (146, 84, 72), (178, 112, 96)], (132, 118, 112), 16, 7, 6206)
    gen_fachwerk("w62_fw_burgundy.jpg", (240, 238, 234), (104, 34, 30), 6207)
    gen_fachwerk("w62_fw_dark.jpg",     (234, 228, 216), (44, 34, 28),  6208)
    gen_vertical_timber("w62_vert_timber.jpg", (158, 148, 134), 26, 6209)
    gen_roof_tiles("w62_roof_slate.jpg", (54, 58, 66),  24, 22, 6210)
    gen_roof_tiles("w62_roof_clay.jpg",  (168, 76, 46), 24, 22, 6211)
    gen_roof_tiles("w62_roof_brown.jpg", (84, 54, 44),  24, 22, 6212)
    gen_sign_atlas()
    print("Generated all Wave 62 textures cleanly in", TEX_DIR)
