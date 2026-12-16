#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 49 Procedural PBR Texture Generator (100% baseline JPEG / PNG, zero WebP, zero SOF2, zero Cyrillic).
Covers:
  1. Kassel-Suedstadt / Weinberg / Museum fuer Sepulkralkultur (grey zinc, warm limestone, brick/plaster Gruenderzeit)
  2. Kassel-Rothenditmold / St. Joseph / Marienkrankenhaus / 1929 Otto Haesler Rothenbergsiedlung (Bauhaus white plaster, frosted glass, red brick, slate)
  3. Kassel-Fasanenhof / 1957 Ev. Erloeserkirche & Gartenstadt (crisp white church plaster, dark slate + PV solar, terracotta & brown clay tiles)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave49_v300/textures"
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
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_limestone_courses(name, base_rgb=(178, 170, 152), rows=22, cols=8, seed=491):
    """Coursed Jura limestone / Weinberg retaining wall ashlar."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (base_rgb[0] - 28, base_rgb[1] - 28, base_rgb[2] - 26))
    dr = ImageDraw.Draw(img)
    rh = H / rows
    cw = W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0 = int(r * rh) + 1
        y1 = int((r + 1) * rh) - 1
        for c in range(-1, cols + 2):
            x0 = int(c * cw + off) + 1
            x1 = int((c + 1) * cw + off) - 1
            k = rng.uniform(0.86, 1.12)
            col = tuple(max(20, min(245, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
            # Subtle split-stone horizontal striation
            for _ in range(3):
                sy = rng.randint(y0, max(y0, y1))
                sk = rng.uniform(0.90, 1.07)
                scol = tuple(max(20, min(245, int(v * k * sk))) for v in base_rgb)
                dr.line([x0, sy, x1, sy], fill=scol, width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    save_jpg(img, name, 84)


def gen_sandstone_ashlar(name, base_rgb=(176, 146, 118), rows=14, cols=7, seed=492):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (92, 82, 74))
    dr = ImageDraw.Draw(img)
    rh = H / rows
    cw = W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0 = int(r * rh) + 2
        y1 = int((r + 1) * rh) - 2
        for c in range(-1, cols + 2):
            x0 = int(c * cw + off) + 2
            x1 = int((c + 1) * cw + off) - 2
            k = rng.uniform(0.84, 1.13)
            col = tuple(max(20, min(245, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    save_jpg(img, name, 84)


def gen_brick(name, base_rgb=(146, 72, 54), seed=493):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (176, 170, 162))
    dr = ImageDraw.Draw(img)
    rows, cols = 28, 12
    rh = H / rows
    cw = W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0 = int(r * rh) + 1
        y1 = int((r + 1) * rh) - 1
        for c in range(-1, cols + 2):
            x0 = int(c * cw + off) + 1
            x1 = int((c + 1) * cw + off) - 1
            k = rng.uniform(0.80, 1.16)
            col = tuple(max(20, min(240, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    save_jpg(img, name, 84)


def gen_plaster(name, base_rgb=(234, 228, 214), seed=494):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), base_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(1800):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        r = rng.randint(3, 18)
        k = rng.uniform(0.95, 1.04)
        col = tuple(max(20, min(248, int(v * k))) for v in base_rgb)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(1.4))
    save_jpg(img, name, 82)


def gen_zinc_standing_seam(name, base_rgb=(112, 118, 124), seams=16, seed=495):
    """Grey titanium-zinc standing-seam roof & facade cladding for Museum fuer Sepulkralkultur."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), base_rgb)
    dr = ImageDraw.Draw(img)
    sw = W / seams
    for i in range(seams):
        x0 = int(i * sw)
        x1 = int((i + 1) * sw)
        k = rng.uniform(0.92, 1.06)
        col = tuple(max(25, min(230, int(v * k))) for v in base_rgb)
        dr.rectangle([x0, 0, x1, H], fill=col)
        # Raised seam shadow + highlight
        dr.line([x0, 0, x0, H], fill=(64, 68, 74), width=2)
        dr.line([x0 + 2, 0, x0 + 2, H], fill=(148, 154, 160), width=1)
    # Subtle horizontal lock seams
    for y in range(64, H, 128):
        dr.line([0, y, W, y], fill=(82, 86, 92), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    save_jpg(img, name, 84)


def gen_roof_tiles(name, base_rgb=(156, 68, 44), rows=24, cols=22, seed=496):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (max(10, base_rgb[0] - 42), max(10, base_rgb[1] - 32), max(10, base_rgb[2] - 28)))
    dr = ImageDraw.Draw(img)
    rh = H / rows
    cw = W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0 = int(r * rh) + 1
        y1 = int((r + 1) * rh) - 1
        for c in range(-1, cols + 2):
            x0 = int(c * cw + off) + 1
            x1 = int((c + 1) * cw + off) - 1
            k = rng.uniform(0.84, 1.14)
            col = tuple(max(14, min(240, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
            dr.line([x0, y1, x1, y1], fill=(max(10, col[0] - 32), max(10, col[1] - 24), max(10, col[2] - 20)), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    save_jpg(img, name, 84)


def gen_solar_pv(name):
    """Dark monocrystalline photovoltaic panel grid (Erloeserkirche Fasanenhof & Marienkrankenhaus)."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (22, 30, 44))
    dr = ImageDraw.Draw(img)
    # 4 x 8 cells with fine silver busbars
    for r in range(8):
        y0 = int(r * (H / 8))
        y1 = int((r + 1) * (H / 8))
        for c in range(4):
            x0 = int(c * (W / 4))
            x1 = int((c + 1) * (W / 4))
            dr.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], fill=(24, 34, 54))
            # Fine vertical silver grid lines
            for k in (0.33, 0.67):
                gx = int(x0 + (x1 - x0) * k)
                dr.line([gx, y0 + 3, gx, y1 - 3], fill=(95, 110, 128), width=1)
            dr.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=(145, 155, 168), width=1)
    save_jpg(img, name, 85)


def gen_bauhaus_frosted_glass(name):
    """Frosted steel-mullioned staircase glazing for Otto Haesler's 1929 Rothenbergsiedlung."""
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (168, 184, 192))
    dr = ImageDraw.Draw(img)
    # Subtle glass luminance gradient per horizontal pane
    rows, cols = 12, 4
    rh = H / rows
    cw = W / cols
    for r in range(rows):
        y0 = int(r * rh)
        y1 = int((r + 1) * rh)
        for c in range(cols):
            x0 = int(c * cw)
            x1 = int((c + 1) * cw)
            tone = 152 + ((r * 7 + c * 11) % 28)
            dr.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=(tone - 6, tone + 8, tone + 14))
            # Subtle interior stair landing shadow hint
            if r % 3 == 1:
                dr.rectangle([x0 + 4, y0 + int(rh * 0.5), x1 - 4, y1 - 2], fill=(tone - 26, tone - 14, tone - 8))
            dr.rectangle([x0, y0, x1, y1], outline=(76, 86, 94), width=3)
    save_jpg(img, name, 85)


def gen_cobble(name, base_rgb=(136, 132, 126), seed=497):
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
            col = tuple(max(20, min(230, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    save_jpg(img, name, 83)


def draw_clock_face(dr, cx, cy, rad, bg=(22, 26, 36), rim=(212, 178, 88), hands=(236, 206, 112), open_ring=False):
    if not open_ring:
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=rim, width=8)
    else:
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(236, 232, 224), outline=rim, width=9)
        dr.ellipse([cx - int(rad * 0.72), cy - int(rad * 0.72), cx + int(rad * 0.72), cy + int(rad * 0.72)], outline=rim, width=5)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r0 = rad * (0.74 if i % 3 == 0 else 0.80)
        r1 = rad * 0.92
        dr.line([cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                 cx + math.cos(ang) * r1, cy + math.sin(ang) * r1],
                fill=hands, width=6 if i % 3 == 0 else 3)
    # 10:10 classic clock hands
    for ang_deg, length, w in [(-150, 0.54, 7), (-30, 0.76, 5)]:
        ang = math.radians(ang_deg)
        dr.line([cx, cy, cx + math.cos(ang) * rad * length, cy + math.sin(ang) * rad * length], fill=hands, width=w)
    dr.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=rim)


def draw_sign_cell(dr, box, bg, fg, accent, line1, line2="", border=5):
    x0, y0, x1, y1 = box
    dr.rectangle([x0, y0, x1, y1], fill=bg, outline=accent, width=border)
    dr.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=accent, width=2)
    max_w = (x1 - x0) - 44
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
        dr.text(((x0 + x1 - w1) * 0.5, y0 + (y1 - y0) * 0.25), line1, fill=fg, font=f1)
        dr.text(((x0 + x1 - w2) * 0.5, y0 + (y1 - y0) * 0.60), line2, fill=accent, font=f2)
    else:
        dr.text(((x0 + x1 - w1) * 0.5, y0 + (y1 - y0) * 0.36), line1, fill=fg, font=f1)


def gen_sign_atlas():
    """1024x1024 sign & clock atlas for all 3 Wave 49 Kassel inner-city districts (0 Cyrillic)."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (28, 32, 38))
    dr = ImageDraw.Draw(img)

    # Row 0 (y = 0..256): Museum fuer Sepulkralkultur (full width 0..1024)
    draw_sign_cell(dr, (12, 12, 1012, 244), (36, 40, 46), (242, 240, 234), (196, 174, 124),
                   "MUSEUM FUER SEPULKRALKULTUR", "WEINBERGSTRASSE 25-27 · KASSEL-SUEDSTADT")

    # Row 1 (y = 256..512): Suedstadt / Weinbergterrassen (left) | Marienkrankenhaus (right)
    draw_sign_cell(dr, (12, 268, 500, 500), (62, 46, 38), (244, 236, 218), (218, 184, 118),
                   "WEINBERGTERRASSEN", "FRANKFURTER STR. · SUEDSTADT")
    draw_sign_cell(dr, (524, 268, 1012, 500), (24, 58, 96), (246, 248, 252), (220, 62, 54),
                   "MARIENKRANKENHAUS", "MARBURGER STRASSE · KASSEL")

    # Row 2 (y = 512..768): Rothenbergsiedlung (left) | Erloeserkirche Fasanenhof (right)
    draw_sign_cell(dr, (12, 524, 500, 756), (236, 234, 228), (28, 32, 38), (178, 44, 38),
                   "ROTHENBERGSIEDLUNG", "OTTO HAESLER · 1929-1931")
    draw_sign_cell(dr, (524, 524, 1012, 756), (34, 48, 66), (246, 244, 238), (224, 194, 114),
                   "EV. ERLOESERKIRCHE", "CHAMISSOSTRASSE · FASANENHOF")

    # Row 3 (y = 768..1024): Two clocks + St. Joseph plaque + Gartenstadt plaque
    # Left half: 256x256 dark blue-gold clock (St. Joseph) | 256x256 bright open-gold clock (Erloeserkirche)
    draw_clock_face(dr, 128, 896, 106, bg=(22, 30, 44), rim=(214, 180, 92), hands=(240, 212, 120), open_ring=False)
    draw_clock_face(dr, 384, 896, 106, bg=(236, 232, 224), rim=(204, 166, 72), hands=(184, 144, 52), open_ring=True)
    # Right half: St. Joseph plaque (512..768) | Fasanenhof Gartenstadt (768..1024)
    draw_sign_cell(dr, (520, 780, 760, 1012), (88, 42, 36), (246, 240, 226), (218, 188, 124),
                   "ST. JOSEPH", "ROTHENBERG")
    draw_sign_cell(dr, (776, 780, 1012, 1012), (46, 72, 52), (244, 242, 232), (216, 194, 134),
                   "FASANENHOF", "GARTENSTADT")

    save_png(img, "w49_sign_atlas.png")


if __name__ == "__main__":
    gen_limestone_courses("w49_limestone.jpg", (184, 176, 158), rows=22, cols=8, seed=4901)
    gen_sandstone_ashlar("w49_sandstone.jpg", (174, 146, 118), rows=14, cols=7, seed=4902)
    gen_brick("w49_brick_red.jpg", (148, 70, 52), seed=4903)
    gen_brick("w49_brick_dark.jpg", (102, 56, 46), seed=4904)
    gen_zinc_standing_seam("w49_zinc_grey.jpg", (112, 118, 126), seams=18, seed=4905)
    gen_plaster("w49_plaster_white.jpg", (238, 236, 230), seed=4906)
    gen_plaster("w49_plaster_cream.jpg", (228, 214, 188), seed=4907)
    gen_plaster("w49_plaster_ochre.jpg", (214, 184, 134), seed=4908)
    gen_plaster("w49_plaster_rose.jpg", (204, 162, 146), seed=4909)
    gen_plaster("w49_plaster_sage.jpg", (188, 198, 176), seed=4910)
    gen_roof_tiles("w49_roof_slate.jpg", (54, 58, 66), rows=24, cols=22, seed=4911)
    gen_roof_tiles("w49_roof_clay.jpg", (164, 72, 46), rows=24, cols=22, seed=4912)
    gen_roof_tiles("w49_roof_brown.jpg", (96, 62, 48), rows=24, cols=22, seed=4913)
    gen_solar_pv("w49_solar_pv.jpg")
    gen_bauhaus_frosted_glass("w49_bauhaus_glass.jpg")
    gen_cobble("w49_cobble.jpg", (134, 130, 124), seed=4914)
    gen_sign_atlas()
    print("Generated all Wave 49 textures cleanly in", TEX_DIR)
