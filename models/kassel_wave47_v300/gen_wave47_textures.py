#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & sign atlas generator for Wave 47:
  - bad_wildungen_altstadt_stadtkirche
  - kassel_unterneustadt_schillstrasse
  - kassel_bad_wilhelmshoehe_kurhessen_therme

Strictly baseline JPEG (progressive=False, 0 SOF2) & PNG atlas (0 WebP, 0 Cyrillic).
Run with system python3 BEFORE launching Blender!
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def clamp(v):
    return max(0, min(255, int(round(v))))


def save_jpg(im, name, q=84):
    path = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(path, "JPEG", quality=q, progressive=False, optimize=True)
    return path


def load_font(size, bold=True):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_plaster(name, base_rgb, seed, grain=8):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), base_rgb)
    dr = ImageDraw.Draw(im)
    for _ in range(750):
        x, y, r = rng.randint(0, N - 1), rng.randint(0, N - 1), rng.randint(8, 30)
        s = rng.uniform(0.95, 1.05)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=tuple(clamp(v * s) for v in base_rgb))
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-grain, grain)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_mottled_sandstone(name, seed):
    """Authentic mottled red-ochre Gothic ashlar for 1403 Ev. Stadtkirche Bad Wildungen."""
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (118, 102, 88))
    dr = ImageDraw.Draw(im)
    palette = [(164, 112, 82), (178, 146, 108), (148, 92, 68), (156, 134, 108), (172, 124, 90)]
    rows, cols = 14, 6
    rh, cw = N / rows, N / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 2, int(r * rh) + 2
            x1, y1 = int((c + 1) * cw + off) - 2, int((r + 1) * rh) - 2
            base = rng.choice(palette)
            s = rng.uniform(0.90, 1.10)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in base))
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-6, 6)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_ashlar(name, base_rgb, mortar_rgb, rows, cols, seed, var=0.11):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), mortar_rgb)
    dr = ImageDraw.Draw(im)
    rh, cw = N / rows, N / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 2, int(r * rh) + 2
            x1, y1 = int((c + 1) * cw + off) - 2, int((r + 1) * rh) - 2
            s = rng.uniform(1.0 - var, 1.0 + var)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in base_rgb))
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-6, 6)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_fachwerk(name, plaster_rgb, beam_rgb, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), plaster_rgb)
    dr = ImageDraw.Draw(im)
    for _ in range(400):
        x, y, r = rng.randint(0, N - 1), rng.randint(0, N - 1), rng.randint(8, 26)
        s = rng.uniform(0.96, 1.04)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=tuple(clamp(v * s) for v in plaster_rgb))
    bw = 20
    for y in (0, 128, 256, 384, N - bw):
        dr.rectangle((0, y, N, y + bw), fill=beam_rgb)
    for x in (0, 128, 256, 384, N - bw):
        dr.rectangle((x, 0, x + bw, N), fill=beam_rgb)
    for bx in (0, 256):
        for by in (0, 256):
            dr.line((bx + 10, by + 138, bx + 128, by + 10), fill=beam_rgb, width=15)
            dr.line((bx + 128, by + 10, bx + 246, by + 138), fill=beam_rgb, width=15)
            dr.line((bx + 10, by + 266, bx + 128, by + 394), fill=beam_rgb, width=14)
            dr.line((bx + 246, by + 266, bx + 128, by + 394), fill=beam_rgb, width=14)
    save_jpg(im, name)


def gen_slate(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (42, 46, 54))
    dr = ImageDraw.Draw(im)
    rows, cols = 18, 12
    rh, cw = N / rows, N / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 1, int(r * rh) + 1
            x1, y1 = int((c + 1) * cw + off) - 1, int((r + 1) * rh) - 1
            s = rng.uniform(0.86, 1.14)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in (64, 70, 80)))
    save_jpg(im, name)


def gen_roof_tile(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (112, 46, 30))
    dr = ImageDraw.Draw(im)
    rows, cols = 18, 16
    rh, cw = N / rows, N / cols
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(c * cw) + 1, int(r * rh) + 1
            x1, y1 = int((c + 1) * cw) - 1, int((r + 1) * rh) - 2
            s = rng.uniform(0.86, 1.12)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in (168, 74, 44)))
            dr.line((x0, y1, x1, y1), fill=(86, 34, 22), width=2)
    save_jpg(im, name)


def gen_copper_seam(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (90, 140, 122))
    dr = ImageDraw.Draw(im)
    for x in range(0, N, 32):
        s = rng.uniform(0.92, 1.08)
        dr.rectangle((x + 2, 0, x + 29, N), fill=tuple(clamp(v * s) for v in (98, 148, 130)))
        dr.rectangle((x, 0, x + 2, N), fill=(62, 102, 90))
        dr.rectangle((x + 30, 0, x + 31, N), fill=(122, 172, 154))
    save_jpg(im, name)


def gen_pagoda_tile(name, seed):
    """Dark emerald-green glazed ceramic pagoda roof tiles for Kurhessen-Therme entrance gate."""
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (20, 56, 46))
    dr = ImageDraw.Draw(im)
    for x in range(0, N, 24):
        s = rng.uniform(0.88, 1.14)
        dr.rectangle((x + 2, 0, x + 18, N), fill=tuple(clamp(v * s) for v in (32, 92, 74)))
        dr.rectangle((x + 19, 0, x + 23, N), fill=(14, 40, 34))
    for y in range(0, N, 32):
        dr.line((0, y, N, y), fill=(16, 46, 38), width=3)
    save_jpg(im, name)


def gen_lagoon_water(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (58, 182, 214))
    dr = ImageDraw.Draw(im)
    for _ in range(900):
        x, y = rng.randint(0, N - 1), rng.randint(0, N - 1)
        rw, rh = rng.randint(14, 48), rng.randint(4, 12)
        s = rng.uniform(0.90, 1.12)
        dr.ellipse((x - rw, y - rh, x + rw, y + rh), fill=tuple(clamp(v * s) for v in (76, 198, 228)))
    save_jpg(im, name)


def gen_cobble(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (78, 76, 74))
    dr = ImageDraw.Draw(im)
    rows, cols = 22, 18
    rh, cw = N / rows, N / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 2, int(r * rh) + 2
            x1, y1 = int((c + 1) * cw + off) - 2, int((r + 1) * rh) - 2
            s = rng.uniform(0.84, 1.16)
            dr.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=tuple(clamp(v * s) for v in (122, 118, 112)))
    save_jpg(im, name)


def draw_clock_dial(dr, cx, cy, rad, bg, rim, hand_col):
    dr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=bg, outline=rim, width=10)
    dr.ellipse((cx - rad + 16, cy - rad + 16, cx + rad - 16, cy + rad - 16), outline=rim, width=3)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r0 = rad - 28 if h % 3 == 0 else rad - 20
        r1 = rad - 8
        dr.line((cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                 cx + math.cos(ang) * r1, cy + math.sin(ang) * r1), fill=rim, width=6 if h % 3 == 0 else 4)
    for ang_deg, length, w in ((-150, rad * 0.54, 8), (-30, rad * 0.76, 5)):
        a = math.radians(ang_deg)
        dr.line((cx, cy, cx + math.cos(a) * length, cy + math.sin(a) * length), fill=hand_col, width=w)
    dr.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=rim)


def gen_sign_atlas():
    N = 1024
    im = Image.new("RGBA", (N, N), (24, 28, 34, 255))
    dr = ImageDraw.Draw(im)

    def banner(y0, y1, bg, border, title, sub, text_col, sub_col, x0=8, x1=1016):
        dr.rectangle((x0, y0, x1, y1), fill=bg, outline=border, width=5)
        f1 = load_font(40, True)
        f2 = load_font(23, False)
        tb = dr.textbbox((0, 0), title, font=f1)
        tw = tb[2] - tb[0]
        cx = (x0 + x1) // 2
        dr.text((cx - tw // 2, y0 + 14), title, font=f1, fill=text_col)
        if sub:
            sb = dr.textbbox((0, 0), sub, font=f2)
            sw = sb[2] - sb[0]
            dr.text((cx - sw // 2, y0 + 68), sub, font=f2, fill=sub_col)

    banner(8, 120, (112, 28, 32, 255), (232, 194, 84, 255),
           "RATHAUS BAD WILDUNGEN", "HISTORISCHE ALTSTADT  ·  AM MARKT",
           (252, 244, 218, 255), (236, 206, 114, 255))
    banner(136, 248, (46, 38, 34, 255), (226, 188, 86, 255),
           "EV. STADTKIRCHE  ·  ANNO 1403", "WILDUNGER ALTAR  ·  KONRAD VON SOEST",
           (252, 246, 224, 255), (228, 198, 116, 255))
    banner(264, 376, (20, 96, 86, 255), (236, 196, 88, 255),
           "KURHESSEN-THERME", "BAD WILHELMSHOEHE  ·  WILHELMSHOEHER ALLEE 361",
           (252, 250, 240, 255), (242, 214, 126, 255))
    banner(392, 504, (176, 32, 28, 255), (240, 206, 114, 255),
           "HERZLICH WILLKOMMEN  ·  361", "THERMALSOLEBAD  ·  SAUNAWELT  ·  KASSEL",
           (254, 246, 224, 255), (244, 214, 134, 255))
    banner(520, 632, (26, 56, 98, 255), (236, 238, 242, 255),
           "KASSEL-UNTERNEUSTADT", "SCHILLSTRASSE  ·  BETTENHAEUSER STRASSE",
           (252, 252, 254, 255), (212, 226, 244, 255))
    banner(648, 760, (194, 34, 38, 255), (246, 246, 248, 255),
           "UNTERNEUSTADT  ·  MARKTPLATZ", "EINKAUFSZENTRUM  ·  PARKHAUS  ·  CAFE",
           (254, 254, 254, 255), (252, 226, 178, 255))
    banner(784, 892, (242, 234, 214, 255), (122, 42, 34, 255),
           "BRUNNENSTRASSE  ·  CAFE", "BAD WILDUNGEN  ·  BOUTIQUE",
           (110, 32, 28, 255), (72, 62, 54, 255), x0=520, x1=1016)
    banner(902, 1008, (24, 86, 116, 255), (236, 214, 146, 255),
           "SCHLOSSHOTEL  ·  MULANG", "BAD WILHELMSHOEHE",
           (252, 250, 244, 255), (234, 214, 152, 255), x0=520, x1=1016)

    draw_clock_dial(dr, 128, 896, 104, (22, 26, 34, 255), (232, 192, 68, 255), (244, 212, 96, 255))
    draw_clock_dial(dr, 384, 896, 104, (24, 54, 92, 255), (232, 192, 68, 255), (244, 212, 96, 255))

    out = os.path.join(TEX_DIR, "w47_sign_atlas.png")
    im.save(out, "PNG")
    return out


def main():
    gen_plaster("w47_cream_white.jpg", (236, 232, 220), 4701, 7)
    gen_plaster("w47_ochre.jpg", (220, 192, 142), 4702, 8)
    gen_plaster("w47_pastel_peach.jpg", (232, 202, 178), 4703, 7)
    gen_mottled_sandstone("w47_gothic_sandstone.jpg", 4704)
    gen_ashlar("w47_buff_sandstone.jpg", (188, 176, 150), (128, 120, 106), 14, 6, 4705, 0.10)
    gen_ashlar("w47_red_brick.jpg", (152, 62, 46), (168, 160, 148), 24, 10, 4706, 0.12)
    gen_fachwerk("w47_fw_crimson.jpg", (234, 226, 210), (124, 34, 36), 4707)
    gen_fachwerk("w47_fw_dark.jpg", (232, 222, 204), (58, 40, 28), 4708)
    gen_slate("w47_roof_slate.jpg", 4709)
    gen_roof_tile("w47_roof_tile.jpg", 4710)
    gen_copper_seam("w47_copper_seam.jpg", 4711)
    gen_pagoda_tile("w47_pagoda_tile.jpg", 4712)
    gen_lagoon_water("w47_lagoon_water.jpg", 4713)
    gen_cobble("w47_cobble.jpg", 4714)
    gen_plaster("w47_concrete.jpg", (176, 178, 174), 4715, 10)
    gen_sign_atlas()
    print(f"[TEX] Generated {len(os.listdir(TEX_DIR))} Wave 47 textures in {TEX_DIR}")


if __name__ == "__main__":
    main()
