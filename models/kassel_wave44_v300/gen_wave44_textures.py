#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & sign atlas generator for Wave 44:
  - voehl_martinskirche_synagoge
  - bad_arolsen_mengeringhausen_st_georg
  - bad_wildungen_reinhardshausen_kurpark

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
    im = Image.new("RGB", (N, N), (88, 134, 118))
    dr = ImageDraw.Draw(im)
    for x in range(0, N, 32):
        s = rng.uniform(0.92, 1.08)
        dr.rectangle((x + 2, 0, x + 29, N), fill=tuple(clamp(v * s) for v in (94, 140, 124)))
        dr.rectangle((x, 0, x + 2, N), fill=(60, 96, 86))
        dr.rectangle((x + 30, 0, x + 31, N), fill=(118, 164, 148))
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

    banner(8, 120, (110, 28, 32, 255), (228, 190, 82, 255),
           "RATHAUS VOEHL  ·  EDERSEE", "NATIONALPARKGEMEINDE  ·  B 252",
           (250, 242, 214, 255), (234, 202, 108, 255))
    banner(136, 248, (242, 236, 222, 255), (86, 62, 42, 255),
           "SYNAGOGE VOEHL  ·  ANNO 1827", "KULTURDENKMAL  ·  MITTELGASSE 9",
           (66, 44, 28, 255), (96, 80, 62, 255))
    banner(264, 376, (108, 30, 32, 255), (232, 194, 88, 255),
           "ALTES RATHAUS MENGERINGHAUSEN", "HISTORISCHE STADT  ·  WALDECK",
           (252, 244, 218, 255), (236, 206, 114, 255))
    banner(392, 504, (36, 76, 66, 255), (230, 198, 108, 255),
           "ST. GEORG  ·  MENGERINGHAUSEN", "EV. STADTKIRCHE  ·  13. JAHRHUNDERT",
           (250, 246, 230, 255), (218, 230, 222, 255))
    banner(520, 632, (24, 72, 108, 255), (236, 212, 134, 255),
           "BAD WILDUNGEN  ·  REINHARDSHAUSEN", "KURPARK  ·  WANDELHALLE & QUELLENHAUS",
           (252, 250, 244, 255), (228, 212, 152, 255))
    banner(648, 760, (244, 238, 224, 255), (46, 92, 82, 255),
           "WANDELHALLE  ·  QUELLENHAUS", "HEILQUELLEN  ·  QUELLENSTRASSE 43",
           (32, 74, 66, 255), (82, 92, 88, 255))
    banner(784, 892, (238, 228, 210, 255), (146, 76, 54, 255),
           "KURHOTEL  ·  PARKRESIDENZ", "BAD WILDUNGEN-REINHARDSHAUSEN",
           (116, 48, 36, 255), (76, 66, 58, 255), x0=520, x1=1016)
    banner(902, 1008, (242, 196, 24, 255), (24, 26, 28, 255),
           "B 252  ·  WALDECKER LAND", "BAD AROLSEN  ·  KORBACH",
           (18, 20, 22, 255), (38, 40, 44, 255), x0=520, x1=1016)

    # Clock 1: verdigris green & gold dial (1:1 match to St. Georg Mengeringhausen gables!)
    draw_clock_dial(dr, 128, 896, 104, (54, 108, 88, 255), (232, 192, 68, 255), (244, 212, 96, 255))
    # Clock 2: classic black & gold dial (Martinskirche Voehl)
    draw_clock_dial(dr, 384, 896, 104, (22, 26, 34, 255), (232, 192, 68, 255), (244, 212, 96, 255))

    out = os.path.join(TEX_DIR, "w44_sign_atlas.png")
    im.save(out, "PNG")
    return out


def main():
    gen_plaster("w44_cream_white.jpg", (236, 232, 220), 4401, 7)
    gen_plaster("w44_ochre.jpg", (222, 198, 152), 4402, 8)
    gen_plaster("w44_peach_spa.jpg", (234, 206, 184), 4403, 7)
    gen_ashlar("w44_gold_sandstone.jpg", (196, 168, 124), (138, 122, 98), 14, 6, 4404, 0.11)
    gen_ashlar("w44_buff_sandstone.jpg", (184, 174, 152), (126, 120, 108), 14, 6, 4405, 0.10)
    gen_ashlar("w44_red_sandstone.jpg", (152, 86, 66), (104, 76, 66), 12, 6, 4406, 0.11)
    gen_fachwerk("w44_fw_crimson.jpg", (234, 226, 210), (122, 34, 36), 4407)
    gen_fachwerk("w44_fw_dark.jpg", (232, 222, 204), (58, 40, 28), 4408)
    gen_slate("w44_roof_slate.jpg", 4409)
    gen_roof_tile("w44_roof_tile.jpg", 4410)
    gen_copper_seam("w44_copper_seam.jpg", 4411)
    gen_cobble("w44_cobble.jpg", 4412)
    gen_plaster("w44_concrete.jpg", (176, 178, 174), 4413, 10)
    gen_plaster("w44_tensile_white.jpg", (246, 248, 250), 4414, 4)
    gen_sign_atlas()
    print(f"[TEX] Generated {len(os.listdir(TEX_DIR))} Wave 44 textures in {TEX_DIR}")


if __name__ == "__main__":
    main()
