#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & sign atlas generator for Wave 38:
  - neukirchen_knuell_marktplatz
  - malsfeld_brauerei_fulda
  - kassel_harleshausen_west_jungfernkopf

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
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def gen_plaster(name, base_rgb, seed, grain=10):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), base_rgb)
    dr = ImageDraw.Draw(im)
    # Soft mottling
    for _ in range(900):
        x = rng.randint(0, N - 1)
        y = rng.randint(0, N - 1)
        r = rng.randint(8, 34)
        s = rng.uniform(0.95, 1.05)
        c = tuple(clamp(v * s) for v in base_rgb)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=c)
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-grain, grain)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_ashlar(name, base_rgb, mortar_rgb, rows, cols, seed, var=0.11):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), mortar_rgb)
    dr = ImageDraw.Draw(im)
    rh = N / rows
    cw = N / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * cw + off) + 2
            y0 = int(r * rh) + 2
            x1 = int((c + 1) * cw + off) - 2
            y1 = int((r + 1) * rh) - 2
            # Single scalar multiplier per stone block (no rainbow tiles!)
            s = rng.uniform(1.0 - var, 1.0 + var)
            col = tuple(clamp(v * s) for v in base_rgb)
            dr.rectangle((x0, y0, x1, y1), fill=col)
            # Subtle inner chisel highlight
            hi = tuple(clamp(v * min(1.12, s + 0.05)) for v in base_rgb)
            dr.line((x0, y0, x1, y0), fill=hi, width=1)
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-6, 6)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_quarry_rubble(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (142, 136, 126))
    dr = ImageDraw.Draw(im)
    palette = [(134, 128, 118), (156, 146, 130), (118, 114, 108), (168, 152, 128), (126, 122, 114)]
    rows = 16
    rh = N / rows
    for r in range(rows):
        x = -rng.randint(0, 24)
        y0 = int(r * rh) + 2
        y1 = int((r + 1) * rh) - 2
        while x < N + 32:
            w = rng.randint(26, 64)
            base = rng.choice(palette)
            s = rng.uniform(0.90, 1.10)
            col = tuple(clamp(v * s) for v in base)
            dr.rounded_rectangle((x + 2, y0, x + w - 2, y1), radius=4, fill=col)
            x += w
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-8, 8)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_fachwerk(name, plaster_rgb, beam_rgb, seed, diagonal=True):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), plaster_rgb)
    dr = ImageDraw.Draw(im)
    for _ in range(500):
        x = rng.randint(0, N - 1); y = rng.randint(0, N - 1); r = rng.randint(8, 28)
        s = rng.uniform(0.96, 1.04)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=tuple(clamp(v * s) for v in plaster_rgb))
    # Horizontal sill/plate rails (2 stories per tile)
    bw = 20
    for y in (0, 128, 256, 384, N - bw):
        dr.rectangle((0, y, N, y + bw), fill=beam_rgb)
    # Vertical posts (4 bays)
    for x in (0, 128, 256, 384, N - bw):
        dr.rectangle((x, 0, x + bw, N), fill=beam_rgb)
    # Authentic Hessian diagonal braces & St. Andrew crosses
    if diagonal:
        for bx in (0, 256):
            for by in (0, 256):
                dr.line((bx + 10, by + 138, bx + 128, by + 10), fill=beam_rgb, width=16)
                dr.line((bx + 128, by + 10, bx + 246, by + 138), fill=beam_rgb, width=16)
                dr.line((bx + 10, by + 266, bx + 128, by + 394), fill=beam_rgb, width=14)
                dr.line((bx + 246, by + 266, bx + 128, by + 394), fill=beam_rgb, width=14)
    # Slight wood grain shading
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-6, 6)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_wood_shingle(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (58, 52, 48))
    dr = ImageDraw.Draw(im)
    rows, cols = 20, 16
    rh, cw = N / rows, N / cols
    base = (82, 74, 68)
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * cw + off)
            y0 = int(r * rh)
            x1 = int((c + 1) * cw + off)
            y1 = int((r + 1) * rh)
            s = rng.uniform(0.84, 1.16)
            col = tuple(clamp(v * s) for v in base)
            dr.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 2), fill=col)
            dr.line((x0, y1 - 1, x1, y1 - 1), fill=(36, 32, 30), width=2)
    save_jpg(im, name)


def gen_roof_slate(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (42, 46, 54))
    dr = ImageDraw.Draw(im)
    rows, cols = 18, 12
    rh, cw = N / rows, N / cols
    base = (62, 68, 78)
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * cw + off) + 1
            y0 = int(r * rh) + 1
            x1 = int((c + 1) * cw + off) - 1
            y1 = int((r + 1) * rh) - 1
            s = rng.uniform(0.86, 1.14)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in base))
    save_jpg(im, name)


def gen_roof_tile(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (112, 48, 32))
    dr = ImageDraw.Draw(im)
    rows, cols = 18, 16
    rh, cw = N / rows, N / cols
    base = (164, 72, 44)
    for r in range(rows):
        for c in range(cols):
            x0 = int(c * cw) + 1; y0 = int(r * rh) + 1
            x1 = int((c + 1) * cw) - 1; y1 = int((r + 1) * rh) - 2
            s = rng.uniform(0.86, 1.12)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in base))
            dr.line((x0, y1, x1, y1), fill=(86, 34, 22), width=2)
    save_jpg(im, name)


def gen_solar_panel(name):
    N = 512
    im = Image.new("RGB", (N, N), (185, 192, 200))
    dr = ImageDraw.Draw(im)
    rows, cols = 4, 4
    rh, cw = N // rows, N // cols
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw + 4, r * rh + 4
            x1, y1 = (c + 1) * cw - 4, (r + 1) * rh - 4
            dr.rectangle((x0, y0, x1, y1), fill=(20, 36, 68))
            # Fine photovoltaic silicon grid lines
            for k in range(1, 6):
                gx = x0 + int((x1 - x0) * k / 6)
                dr.line((gx, y0, gx, y1), fill=(48, 72, 114), width=1)
            for k in range(1, 4):
                gy = y0 + int((y1 - y0) * k / 4)
                dr.line((x0, gy, x1, gy), fill=(42, 62, 102), width=1)
    save_jpg(im, name, q=86)


def gen_metal_cladding(name):
    N = 512
    im = Image.new("RGB", (N, N), (206, 212, 218))
    dr = ImageDraw.Draw(im)
    for x in range(0, N, 16):
        dr.rectangle((x, 0, x + 7, N), fill=(220, 225, 230))
        dr.rectangle((x + 8, 0, x + 11, N), fill=(182, 188, 196))
        dr.rectangle((x + 12, 0, x + 15, N), fill=(198, 204, 212))
    for y in (0, 256):
        dr.line((0, y, N, y), fill=(154, 160, 168), width=3)
    save_jpg(im, name, q=84)


def gen_cobble(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (78, 76, 74))
    dr = ImageDraw.Draw(im)
    rows, cols = 22, 18
    rh, cw = N / rows, N / cols
    base = (118, 116, 112)
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(c * cw + off) + 2; y0 = int(r * rh) + 2
            x1 = int((c + 1) * cw + off) - 2; y1 = int((r + 1) * rh) - 2
            s = rng.uniform(0.82, 1.16)
            dr.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=tuple(clamp(v * s) for v in base))
    save_jpg(im, name)


def draw_clock_dial(dr, cx, cy, rad, bg, rim, hand_col):
    dr.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=bg, outline=rim, width=10)
    dr.ellipse((cx - rad + 16, cy - rad + 16, cx + rad - 16, cy + rad - 16), outline=rim, width=3)
    for h in range(12):
        ang = math.radians(h * 30 - 90)
        r0 = rad - 28 if h % 3 == 0 else rad - 20
        r1 = rad - 8
        dr.line((cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                 cx + math.cos(ang) * r1, cy + math.sin(ang) * r1),
                fill=rim, width=6 if h % 3 == 0 else 4)
    # Hands at 10:10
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
        f1 = load_font(42, True)
        f2 = load_font(24, False)
        tb = dr.textbbox((0, 0), title, font=f1)
        tw = tb[2] - tb[0]
        cx = (x0 + x1) // 2
        if sub:
            dr.text((cx - tw // 2, y0 + 14), title, font=f1, fill=text_col)
            sb = dr.textbbox((0, 0), sub, font=f2)
            sw = sb[2] - sb[0]
            dr.text((cx - sw // 2, y0 + 68), sub, font=f2, fill=sub_col)
        else:
            th = tb[3] - tb[1]
            dr.text((cx - tw // 2, (y0 + y1 - th) // 2 - 4), title, font=f1, fill=text_col)

    # Row 0 (8..120): Rathaus Neukirchen
    banner(8, 120, (112, 26, 30, 255), (222, 184, 78, 255),
           "RATHAUS NEUKIRCHEN", "KNUELLGEBIRGE  ·  MAERCHENSTADT",
           (250, 238, 204, 255), (232, 198, 102, 255))
    # Row 1 (136..248): Maerchenhaus Neukirchen
    banner(136, 248, (242, 234, 214, 255), (128, 34, 38, 255),
           "MAERCHENHAUS  ·  MARKTPLATZ", "HISTORISCHE ALTSTADT NEUKIRCHEN",
           (110, 24, 28, 255), (72, 62, 54, 255))
    # Row 2 (264..376): Malsfelder Brauerei
    banner(264, 376, (20, 52, 104, 255), (224, 182, 64, 255),
           "MALSFELDER BRAUEREI", "HESSISCHE BRAUKUNST  ·  SEIT 1882",
           (250, 246, 234, 255), (236, 196, 84, 255))
    # Row 3 (392..504): Gemeinde Malsfeld
    banner(392, 504, (238, 236, 228, 255), (42, 68, 102, 255),
           "GEMEINDE MALSFELD", "FULDATAL  ·  KIRCHSTRASSE",
           (26, 46, 78, 255), (74, 82, 92, 255))
    # Row 4 (520..632): Wolfhager Strasse B 251 Harleshausen
    banner(520, 632, (244, 198, 24, 255), (24, 26, 28, 255),
           "B 251  ·  KASSEL-HARLESHAUSEN", "WOLFHAGER STRASSE  ·  KARLSHAFENER STR.",
           (18, 20, 22, 255), (36, 38, 42, 255))
    # Row 5 (648..760): Split left = Grundschule Harleshausen, right = NVV Bus
    banner(648, 760, (34, 62, 94, 255), (226, 232, 238, 255),
           "GRUNDSCHULE", "HARLESHAUSEN",
           (248, 250, 252, 255), (206, 220, 236, 255), x0=8, x1=504)
    banner(648, 760, (18, 118, 66, 255), (244, 206, 28, 255),
           "NVV BUS  ·  10 / 28", "KARLSHAFENER STRASSE",
           (252, 252, 248, 255), (248, 218, 64, 255), x0=520, x1=1016)
    # Row 6 right (784..1008, x=520..1016): Local bakery & pharmacy fascia
    banner(784, 892, (132, 42, 34, 255), (240, 218, 168, 255),
           "BAECKEREI  ·  CAFE", "FRISCHE BROETCHEN & KUCHEN",
           (252, 244, 224, 255), (242, 208, 134, 255), x0=520, x1=1016)
    banner(902, 1008, (242, 244, 246, 255), (186, 28, 34, 255),
           "HARLESHAEUSER APOTHEKE", "WOLFHAGER STRASSE",
           (178, 24, 30, 255), (52, 58, 66, 255), x0=520, x1=1016)

    # Clocks bottom-left
    draw_clock_dial(dr, 128, 896, 104, (22, 26, 34, 255), (228, 186, 62, 255), (240, 204, 88, 255))
    draw_clock_dial(dr, 384, 896, 104, (24, 52, 92, 255), (228, 186, 62, 255), (248, 236, 192, 255))

    out = os.path.join(TEX_DIR, "w38_sign_atlas.png")
    im.save(out, "PNG")
    return out


def main():
    gen_plaster("w38_cream_white.jpg", (234, 228, 214), 3801, 8)
    gen_plaster("w38_ochre.jpg", (218, 194, 146), 3802, 9)
    gen_ashlar("w38_buff_sandstone.jpg", (196, 180, 148), (132, 122, 104), 12, 6, 3803, 0.10)
    gen_quarry_rubble("w38_quarry_rubble.jpg", 3804)
    gen_ashlar("w38_red_sandstone.jpg", (152, 86, 66), (104, 76, 66), 12, 6, 3805, 0.11)
    gen_ashlar("w38_red_brick.jpg", (148, 62, 46), (166, 158, 146), 24, 10, 3806, 0.12)
    gen_fachwerk("w38_fw_crimson.jpg", (234, 226, 210), (124, 34, 36), 3807, True)
    gen_fachwerk("w38_fw_dark.jpg", (230, 220, 200), (62, 42, 30), 3808, True)
    gen_wood_shingle("w38_wood_shingle.jpg", 3809)
    gen_roof_slate("w38_roof_slate.jpg", 3810)
    gen_roof_tile("w38_roof_tile.jpg", 3811)
    gen_solar_panel("w38_solar_panel.jpg")
    gen_metal_cladding("w38_metal_cladding.jpg")
    gen_cobble("w38_cobble.jpg", 3814)
    gen_plaster("w38_concrete.jpg", (174, 174, 170), 3815, 11)
    gen_sign_atlas()
    print(f"[TEX] Generated {len(os.listdir(TEX_DIR))} Wave 38 textures in {TEX_DIR}")


if __name__ == "__main__":
    main()
