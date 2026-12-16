#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR baseline JPEG textures (SOF0, 0 WebP, 0 Cyrillic) for Wave 74:
  - Hessisch Lichtenau-Fuerstenhagen (1489/1791 Wehrkirche: two-material clay/slate roof + two-stage slate Baroque tower!)
  - Ringgau-Roehrda (1328/1600 Kirche: arched Kirchhoftor + terracotta-tiled Baroque cupola above dark-slate belfry + Gutshof!)
  - Burgwald-Ernsthausen (1912-13 Neo-Renaissance: crisp white plaster + oversized rusticated red-sandstone quoins & white clocks!)
  - Trendelburg-Deisel (1512/1736 Rosenapfelkirche: Wesersandstein Mansard roof + 5/8 choir + 3-tier Baroque lantern tower!)
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave74_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg(img, name, quality=84):
    path = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(path, "JPEG", quality=quality, progressive=False, optimize=True)


def load_font(size, bold=True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_plaster(base_rgb, var=8, seed=1):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), base_rgb)
    dr = ImageDraw.Draw(im)
    for _ in range(5200):
        x, y = rng.randint(0, 511), rng.randint(0, 511)
        r = rng.randint(2, 10)
        dv = rng.randint(-var, var)
        c = tuple(max(0, min(255, ch + dv)) for ch in base_rgb)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=c)
    return im


def make_quarry_stone(base_rgb=(152, 140, 118), mortar=(116, 108, 94), rows=20, warm_bias=10, seed=21):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar)
    dr = ImageDraw.Draw(im)
    rh = 512 // rows
    for r in range(rows):
        y0, y1 = r * rh + 2, (r + 1) * rh - 1
        x = -(rng.randint(0, 32))
        while x < 512:
            w = rng.randint(34, 72)
            dv = rng.randint(-22, 22)
            warm = rng.randint(-6, warm_bias + 12)
            c = (max(0, min(255, base_rgb[0] + dv + warm)),
                 max(0, min(255, base_rgb[1] + dv + warm // 2)),
                 max(0, min(255, base_rgb[2] + dv)))
            x0, x1 = max(0, x + 2), min(511, x + w - 1)
            if x1 >= x0:
                dr.rectangle((x0, y0, x1, y1), fill=c)
            x += w
    return im


def make_red_sandstone(seed=7406):
    return make_quarry_stone(base_rgb=(158, 98, 82), mortar=(116, 84, 72), rows=14, warm_bias=8, seed=seed)


def make_fachwerk(plaster_rgb, beam_rgb, seed=31):
    im = make_plaster(plaster_rgb, var=6, seed=seed)
    dr = ImageDraw.Draw(im)
    for y in (0, 124, 252, 380, 504):
        dr.rectangle((0, y, 512, min(512, y + 12)), fill=beam_rgb)
    for x in (0, 124, 252, 380, 504):
        dr.rectangle((x, 0, min(512, x + 12), 512), fill=beam_rgb)
    for gx in range(4):
        for gy in range(4):
            x0, y0 = gx * 128 + 8, gy * 128 + 8
            x1, y1 = x0 + 112, y0 + 112
            if (gx + gy) % 2 == 0:
                dr.line((x0, y1, x0 + 38, y0), fill=beam_rgb, width=8)
                dr.line((x1, y1, x1 - 38, y0), fill=beam_rgb, width=8)
            else:
                dr.line((x0, y0, x1, y1), fill=beam_rgb, width=6)
                dr.line((x1, y0, x0, y1), fill=beam_rgb, width=6)
    return im


def make_tiles(base_rgb, mortar_rgb, cols=16, rows=20, seed=41):
    rng = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar_rgb)
    dr = ImageDraw.Draw(im)
    cw, rh = 512 // cols, 512 // rows
    for r in range(rows):
        off = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + off
            y0 = r * rh
            dv = rng.randint(-12, 12)
            col = tuple(max(0, min(255, ch + dv)) for ch in base_rgb)
            dr.rectangle((x0 + 1, y0 + 1, x0 + cw - 1, y0 + rh - 2), fill=col)
    return im


def draw_sign_cell(im, box, bg, border, fg, line1, line2="", sub_fg=None):
    dr = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    dr.rectangle((x0, y0, x1, y1), fill=bg)
    dr.rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), outline=border, width=5)
    max_w = w - 42
    sz1 = 44 if line2 else 52
    f1 = load_font(sz1, bold=True)
    while sz1 > 16 and dr.textlength(line1, font=f1) > max_w:
        sz1 -= 2
        f1 = load_font(sz1, bold=True)
    tw1 = dr.textlength(line1, font=f1)
    if line2:
        sz2 = 28
        f2 = load_font(sz2, bold=False)
        while sz2 > 14 and dr.textlength(line2, font=f2) > max_w:
            sz2 -= 2
            f2 = load_font(sz2, bold=False)
        tw2 = dr.textlength(line2, font=f2)
        dr.text((x0 + (w - tw1) / 2, y0 + h * 0.25), line1, fill=fg, font=f1)
        dr.text((x0 + (w - tw2) / 2, y0 + h * 0.60), line2, fill=sub_fg or fg, font=f2)
    else:
        dr.text((x0 + (w - tw1) / 2, y0 + h * 0.36), line1, fill=fg, font=f1)


def draw_clock(im, box, bg, ring, ticks, hands):
    dr = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    dr.rectangle((x0, y0, x1, y1), fill=bg)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rad = min(x1 - x0, y1 - y0) * 0.43
    dr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=bg, outline=ring, width=8)
    for k in range(12):
        ang = math.radians(k * 30 - 90)
        r0 = rad * (0.74 if k % 3 == 0 else 0.84)
        r1 = rad * 0.94
        dr.line((cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                 cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)), fill=ticks, width=7 if k % 3 == 0 else 3)
    dr.line((cx, cy, cx + rad * 0.52 * math.cos(math.radians(-40)), cy + rad * 0.52 * math.sin(math.radians(-40))), fill=hands, width=7)
    dr.line((cx, cy, cx + rad * 0.76 * math.cos(math.radians(-145)), cy + rad * 0.76 * math.sin(math.radians(-145))), fill=hands, width=5)
    dr.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=ring)


def make_sign_atlas():
    im = Image.new("RGB", (1024, 1024), (36, 40, 46))
    draw_sign_cell(im, (0,   0,  512, 256), (40, 46, 56),   (216, 188, 120), (246, 244, 236),
                   "EV. KIRCHE FUERSTENHAGEN", "ANNO 1489 / 1791 - LOSSETAL")
    draw_sign_cell(im, (512, 0, 1024, 256), (44, 42, 46),   (220, 190, 118), (248, 244, 236),
                   "EV. KIRCHE ROEHRDA", "ANNO 1328 - RINGGAU")
    draw_sign_cell(im, (0, 256,  512, 512), (118, 36, 34),  (228, 198, 126), (250, 246, 238),
                   "EV.-LUTH. KIRCHE ERNSTHAUSEN", "ANNO 1913 - BURGWALD / B 252")
    draw_sign_cell(im, (512, 256, 1024, 512), (38, 48, 58), (220, 192, 122), (246, 244, 238),
                   "ROSENAPFELKIRCHE DEISEL", "ANNO 1512 / 1736 - DIEMELTAL")
    draw_sign_cell(im, (0, 512,  512, 768), (232, 184, 34), (24, 24, 26),    (20, 20, 22),
                   "B 7  HESSISCH LICHTENAU / HELSA", "FUERSTENHAGEN")
    draw_sign_cell(im, (512, 512, 1024, 768), (232, 184, 34), (24, 24, 26),  (20, 20, 22),
                   "B 83  TRENDELBURG / BAD KARLSHAFEN", "DEISEL - DIEMELTAL")
    draw_clock(im, (0,   768, 256, 1024), (28, 34, 42), (222, 190, 106), (236, 212, 138), (238, 208, 116))
    draw_clock(im, (256, 768, 512, 1024), (244, 242, 236), (44, 46, 50), (30, 32, 36), (24, 26, 30))
    return im


if __name__ == "__main__":
    save_jpg(make_plaster((236, 226, 198), var=8, seed=7401), "plaster_cream.jpg")
    save_jpg(make_plaster((246, 244, 240), var=5, seed=7402), "plaster_white.jpg")
    save_jpg(make_plaster((222, 198, 150), var=8, seed=7403), "plaster_ochre.jpg")
    save_jpg(make_quarry_stone((154, 140, 114), (118, 110, 94), rows=20, warm_bias=12, seed=7404), "quarry_stone.jpg")
    save_jpg(make_red_sandstone(seed=7405), "red_sandstone.jpg")
    save_jpg(make_fachwerk((236, 230, 214), (70, 48, 34),  seed=7406), "fachwerk_dark.jpg")
    save_jpg(make_fachwerk((242, 238, 230), (128, 42, 36), seed=7407), "fachwerk_red.jpg")
    save_jpg(make_tiles((68, 76, 86),   (42, 48, 56), cols=18, rows=22, seed=7408), "roof_slate.jpg")
    save_jpg(make_tiles((186, 82, 48),  (126, 54, 32), cols=16, rows=20, seed=7409), "roof_clay.jpg")
    save_jpg(make_tiles((118, 76, 56),  (78, 48, 34), cols=16, rows=20, seed=7410), "roof_brown.jpg")
    save_jpg(make_sign_atlas(), "sign_atlas.jpg", quality=90)
    print("Generated all Wave 74 textures cleanly in", TEX_DIR)
