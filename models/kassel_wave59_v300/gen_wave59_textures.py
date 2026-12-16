#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 59 Procedural PBR Texture Generator (100% baseline JPEG / PNG, zero WebP, zero SOF2, zero Cyrillic).
Covers all 4 Upland & Waldeck architectural showstoppers:
  1. Willingen 1917 Eisenbahnviadukt (hammered pale-grey concrete/stone viaduct piers, dressed ashlar trim, dark steel rail ballast, Upland slate chalets)
  2. Waldeck-Sachsenhausen 13th-c. St. Nikolaus (warm buff-red quarry sandstone, dark slate roof/spire, Waldeck Fachwerk)
  3. Edertal-Bergheim 1786 Schloss Bergheim (pale butter-yellow Late-Baroque plaster, forest-green shutters, weathered clay hipped roof)
  4. Bad Arolsen-Landau 1290 Hilltop Town (fortified summit sandstone, 1300 Schloss Landau mansard slate, 1555 Wasserkunst stone)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave59_v300/textures"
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


def gen_viaduct_stone(name, base_rgb=(172, 174, 172), rows=18, cols=8, seed=591):
    """Hammered grey-stone / weathered architectural concrete courses for 1917 Willinger Eisenbahnviadukt."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (124, 126, 124))
    dr = ImageDraw.Draw(img)
    rh, cw = H / rows, W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0, y1 = int(r * rh) + 1, int((r + 1) * rh) - 1
        for c in range(-1, cols + 2):
            x0, x1 = int(c * cw + off) + 1, int((c + 1) * cw + off) - 1
            k = rng.uniform(0.88, 1.09)
            col = tuple(max(25, min(236, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
    # Subtle vertical rain-weathering streaks
    for _ in range(90):
        x = rng.randint(0, W - 1)
        y0 = rng.randint(0, H // 2)
        y1 = min(H - 1, y0 + rng.randint(60, 260))
        dr.line([x, y0, x, y1], fill=(138, 140, 138), width=rng.randint(1, 3))
    img = img.filter(ImageFilter.GaussianBlur(0.5))
    save_jpg(img, name, 84)


def gen_rubble_stone(name, palette, mortar=(128, 120, 110), rows=18, cols=8, seed=592):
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


def gen_fachwerk(name, plaster_rgb, timber_rgb, seed=593):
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


def gen_roof_tiles(name, base_rgb, rows=24, cols=22, seed=594):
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


def gen_rail_ballast(name):
    rng = random.Random(595)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (104, 98, 92))
    dr = ImageDraw.Draw(img)
    for _ in range(4000):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        g = rng.randint(72, 146)
        dr.rectangle([x, y, x + 3, y + 3], fill=(g, g - 3, g - 6))
    # Wooden sleepers across track
    for y in range(0, H, 32):
        dr.rectangle([48, y + 6, W - 48, y + 18], fill=(64, 48, 36))
    # Twin gleaming steel rail strips
    for rx in (135, W - 135):
        dr.rectangle([rx - 8, 0, rx + 8, H], fill=(162, 166, 174))
        dr.rectangle([rx - 3, 0, rx + 3, H], fill=(214, 218, 224))
    save_jpg(img, name, 85)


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

    # Row 0: Willinger Viadukt 1917 (full width)
    draw_sign_cell(dr, (12, 12, 1012, 244), (42, 46, 52), (246, 244, 236), (222, 188, 104),
                   "WILLINGER EISENBAHNVIADUKT · ANNO 1917", "294 M · 31 M HOCH · UPLANDBAHN WILLINGEN")

    # Row 1: St. Nikolaus Sachsenhausen (left) | Schloss Bergheim 1786 (right)
    draw_sign_cell(dr, (12, 268, 500, 500), (68, 42, 34), (246, 240, 224), (222, 188, 112),
                   "ST. NIKOLAUS · 13. JH.", "WALDECK-SACHSENHAUSEN")
    draw_sign_cell(dr, (524, 268, 1012, 500), (36, 58, 42), (248, 244, 226), (226, 194, 108),
                   "SCHLOSS BERGHEIM · 1786", "EDERTAL · GRAFEN ZU WALDECK")

    # Row 2: Stadtkirche Landau 1290 (left) | Schloss Landau 1300 (right)
    draw_sign_cell(dr, (12, 524, 500, 756), (48, 44, 42), (246, 242, 232), (220, 186, 108),
                   "STADTKIRCHE LANDAU · 1290", "BERGSTADT BAD AROLSEN-LANDAU")
    draw_sign_cell(dr, (524, 524, 1012, 756), (62, 40, 34), (248, 242, 226), (224, 190, 108),
                   "SCHLOSS LANDAU · ANNO 1300", "WASSERKUNST 1555 · 386 M")

    # Row 3: Tower clock (left) + Rathaus Sachsenhausen (mid) + B 251 Willingen (right)
    draw_clock_face(dr, 128, 896, 104)
    draw_sign_cell(dr, (268, 780, 632, 1012), (56, 44, 34), (246, 242, 228), (220, 188, 112),
                   "RATHAUS SACHSENHAUSEN", "MARKTPLATZ · WALDECK")
    draw_sign_cell(dr, (648, 780, 1012, 1012), (242, 198, 28), (18, 20, 24), (18, 20, 24),
                   "WILLINGEN (UPLAND)", "WALDECKER STR. · STRYCK", border=7)

    save_png(img, "w59_sign_atlas.png")


if __name__ == "__main__":
    gen_viaduct_stone("w59_viaduct_stone.jpg", (174, 176, 174), 18, 8, 5901)
    gen_viaduct_stone("w59_viaduct_trim.jpg",  (142, 138, 132), 14, 7, 5902)
    gen_rail_ballast("w59_rail_ballast.jpg")
    gen_plaster("w59_baroque_butter.jpg", (234, 218, 148), 5903)
    gen_plaster("w59_white.jpg",          (238, 236, 228), 5904)
    gen_plaster("w59_cream.jpg",          (228, 214, 188), 5905)
    gen_plaster("w59_ochre.jpg",          (214, 182, 128), 5906)
    gen_rubble_stone("w59_waldeck_sand.jpg", [(184, 140, 104), (166, 118, 86), (198, 162, 122), (144, 96, 72)], (134, 122, 108), 18, 8, 5907)
    gen_rubble_stone("w59_landau_stone.jpg", [(158, 146, 124), (132, 120, 102), (176, 164, 138), (114, 104, 90)], (136, 128, 116), 18, 8, 5908)
    gen_fachwerk("w59_fw_dark.jpg",    (234, 228, 216), (44, 34, 28), 5909)
    gen_fachwerk("w59_fw_crimson.jpg", (226, 210, 184), (114, 34, 28), 5910)
    gen_roof_tiles("w59_roof_slate.jpg", (56, 60, 68), 24, 22, 5911)
    gen_roof_tiles("w59_roof_clay.jpg",  (168, 76, 48), 24, 22, 5912)
    gen_roof_tiles("w59_roof_brown.jpg", (118, 72, 56), 24, 22, 5913)
    gen_sign_atlas()
    print("Generated all Wave 59 textures cleanly in", TEX_DIR)
