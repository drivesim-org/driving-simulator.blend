#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 54 Procedural PBR Texture Generator (100% baseline JPEG / PNG, zero WebP, zero SOF2, zero Cyrillic).
Covers:
  1. Battenberg (Eder): canary-ochre Baroque Schloss Neuburg plaster, forest-green shutters, red sandstone, dark slate & Fachwerk
  2. Willingen-Usseln: Upland greywacke rubble stone, dark-grey horizontal slate cladding (Verschieferung), alpine timber & yellow B 251 signage
  3. Vellmar-Obervellmar: rough medieval yellow-grey fieldstone rubble masonry, red clay tiles, Baroque slate dome & Hessian Fachwerk
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave54_v300/textures"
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
        col = tuple(max(20, min(248, int(v * k))) for v in base_rgb)
        dr.ellipse([x - r, y - r, x + r, y + r], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(1.4))
    save_jpg(img, name, 83)


def gen_rubble_stone(name, palette, mortar=(116, 110, 102), rows=18, cols=9, seed=541):
    """Irregular medieval quarry/fieldstone rubble masonry (Obervellmar church, Usseln Kilianskirche, Battenberg cliff)."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), mortar)
    dr = ImageDraw.Draw(img)
    rh = H / rows
    for r in range(rows):
        y0 = int(r * rh) + 2
        y1 = int((r + 1) * rh) - 2
        x = -rng.randint(0, 35)
        while x < W + 20:
            bw = rng.randint(int(W / cols * 0.65), int(W / cols * 1.45))
            base = rng.choice(palette)
            k = rng.uniform(0.84, 1.14)
            col = tuple(max(24, min(238, int(v * k))) for v in base)
            dr.rectangle([x + 2, y0, x + bw - 2, y1], fill=col)
            x += bw
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    save_jpg(img, name, 84)


def gen_slate_cladding(name, base_rgb=(74, 78, 84), rows=26, cols=14, seed=542):
    """Horizontal Upland & Upper-Eder slate shingle cladding (Verschieferung)."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (36, 38, 42))
    dr = ImageDraw.Draw(img)
    rh, cw = H / rows, W / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2) else 0.0
        y0, y1 = int(r * rh) + 1, int((r + 1) * rh) - 1
        for c in range(-1, cols + 2):
            x0, x1 = int(c * cw + off) + 1, int((c + 1) * cw + off) - 1
            k = rng.uniform(0.86, 1.14)
            col = tuple(max(20, min(220, int(v * k))) for v in base_rgb)
            dr.rectangle([x0, y0, x1, y1], fill=col)
            dr.line([x0, y1, x1, y1], fill=(32, 34, 38), width=1)
    img = img.filter(ImageFilter.GaussianBlur(0.3))
    save_jpg(img, name, 84)


def gen_fachwerk(name, plaster_rgb=(236, 232, 222), timber_rgb=(44, 34, 28), seed=543):
    """Authentic Hessian 3D-ready dark-oak half-timbered grid with diagonal St. Andrew braces."""
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), plaster_rgb)
    dr = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        k = rng.uniform(0.95, 1.03)
        dr.ellipse([x - 8, y - 8, x + 8, y + 8], fill=tuple(max(20, min(246, int(v * k))) for v in plaster_rgb))
    # Horizontal sill, mid-rail, top-plate
    for y in (0, 128, 256, 384, 502):
        dr.rectangle([0, y, W, min(H, y + 14)], fill=timber_rgb)
    # Vertical posts + diagonal braces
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


def gen_roof_tiles(name, base_rgb, rows=24, cols=22, seed=544):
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


def gen_alpine_timber(name, base_rgb=(116, 76, 46), planks=18, seed=545):
    rng = random.Random(seed)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (52, 34, 22))
    dr = ImageDraw.Draw(img)
    ph = H / planks
    for r in range(planks):
        y0, y1 = int(r * ph) + 1, int((r + 1) * ph) - 1
        k = rng.uniform(0.84, 1.15)
        col = tuple(max(20, min(220, int(v * k))) for v in base_rgb)
        dr.rectangle([0, y0, W, y1], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    save_jpg(img, name, 84)


def draw_clock_face(dr, cx, cy, rad, bg, rim, hands, open_ring=False):
    if open_ring:
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=rim, width=9)
        dr.ellipse([cx - int(rad * 0.72), cy - int(rad * 0.72), cx + int(rad * 0.72), cy + int(rad * 0.72)], outline=rim, width=5)
    else:
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=bg, outline=rim, width=8)
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r0 = rad * (0.72 if i % 3 == 0 else 0.80)
        r1 = rad * 0.92
        dr.line([cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                 cx + math.cos(ang) * r1, cy + math.sin(ang) * r1],
                fill=hands, width=6 if i % 3 == 0 else 3)
    for ang_deg, length, w in [(-150, 0.54, 7), (-30, 0.76, 5)]:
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

    # Row 0 (0..256): Schloss Neuburg Battenberg (full width)
    draw_sign_cell(dr, (12, 12, 1012, 244), (56, 36, 26), (248, 240, 212), (222, 186, 94),
                   "SCHLOSS NEUBURG · ANNO 1732", "RATHAUS BATTENBERG (EDER) · HAUS BATTENBERG")

    # Row 1 (256..512): Kilianskirche Usseln (left) | Yellow B 251 Willingen/Korbach road sign (right)
    draw_sign_cell(dr, (12, 268, 500, 500), (42, 48, 56), (244, 242, 236), (206, 180, 108),
                   "KILIANSKIRCHE USSELN", "12. JH. · WILLINGEN (UPLAND)")
    draw_sign_cell(dr, (524, 268, 1012, 500), (242, 198, 28), (18, 20, 24), (18, 20, 24),
                   "B 251 · WILLINGEN / KORBACH", "USSELN · UPLAND 600 M", border=8)

    # Row 2 (512..768): Ev. Kirche Obervellmar (left) | Milchmuhseum Upland (right)
    draw_sign_cell(dr, (12, 524, 500, 756), (52, 42, 34), (246, 242, 230), (218, 186, 114),
                   "EV. KIRCHE OBERVELLMAR", "ANNO 1616 · MAUERSTRASSE")
    draw_sign_cell(dr, (524, 524, 1012, 756), (34, 86, 56), (248, 246, 238), (232, 204, 120),
                   "UPLAND · MILCHMUHSEUM", "FERIENDORF USSELN")

    # Row 3 (768..1024): 2 clocks + 2 town plaques
    # Dark-blue golden clock (Obervellmar & Battenberg) | Slate-backed open gold clock (Usseln Kilianskirche!)
    draw_clock_face(dr, 128, 896, 104, bg=(24, 30, 42), rim=(218, 184, 92), hands=(242, 214, 124), open_ring=False)
    draw_clock_face(dr, 384, 896, 104, bg=(76, 80, 86), rim=(222, 186, 86), hands=(244, 214, 112), open_ring=True)
    draw_sign_cell(dr, (520, 780, 760, 1012), (48, 66, 46), (246, 242, 224), (222, 190, 108),
                   "BATTENBERG", "EDERBERG")
    draw_sign_cell(dr, (776, 780, 1012, 1012), (62, 44, 38), (246, 242, 230), (218, 184, 112),
                   "OBERVELLMAR", "DORFKERN")

    save_png(img, "w54_sign_atlas.png")


if __name__ == "__main__":
    gen_plaster("w54_baroque_yellow.jpg", (234, 204, 98),  5401)
    gen_plaster("w54_plaster_white.jpg",  (238, 236, 228), 5402)
    gen_plaster("w54_plaster_cream.jpg",  (228, 214, 188), 5403)
    gen_plaster("w54_plaster_ochre.jpg",  (212, 180, 130), 5404)
    gen_rubble_stone("w54_red_sandstone.jpg", [(152, 86, 68), (132, 74, 58), (168, 104, 82), (118, 72, 60)], (126, 116, 108), 18, 8, 5405)
    gen_rubble_stone("w54_upland_stone.jpg",  [(112, 108, 98), (96, 94, 88), (128, 122, 110), (88, 86, 80)], (122, 118, 110), 20, 9, 5406)
    gen_rubble_stone("w54_fieldstone.jpg",    [(166, 152, 128), (138, 126, 108), (182, 168, 140), (118, 110, 98)], (134, 126, 114), 18, 8, 5407)
    gen_slate_cladding("w54_slate_clad.jpg",  (78, 82, 88), 26, 14, 5408)
    gen_fachwerk("w54_fachwerk_white.jpg",    (236, 232, 224), (42, 34, 28), 5409)
    gen_fachwerk("w54_fachwerk_cream.jpg",    (226, 208, 178), (54, 34, 26), 5410)
    gen_roof_tiles("w54_roof_slate.jpg",      (56, 60, 68), 24, 22, 5411)
    gen_roof_tiles("w54_roof_clay.jpg",       (168, 74, 46), 24, 22, 5412)
    gen_roof_tiles("w54_roof_brown.jpg",      (86, 58, 46), 24, 22, 5413)
    gen_alpine_timber("w54_alpine_timber.jpg",(118, 78, 46), 18, 5414)
    gen_sign_atlas()
    print("Generated all Wave 54 textures cleanly in", TEX_DIR)
