#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & sign atlas generator for Wave 41:
  - vellmar_niedervellmar_kirche
  - vellmar_niedervellmar_bahnhof
  - twistetal_twiste_st_veit
  - alheim_heinebach_kirche_fachwerk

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
    for _ in range(800):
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


def gen_limestone_rubble(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (150, 146, 138))
    dr = ImageDraw.Draw(im)
    palette = [(164, 158, 146), (144, 140, 132), (176, 168, 152), (132, 128, 122), (156, 150, 138)]
    rows = 15
    rh = N / rows
    for r in range(rows):
        x = -rng.randint(0, 24)
        y0, y1 = int(r * rh) + 2, int((r + 1) * rh) - 2
        while x < N + 32:
            w = rng.randint(28, 66)
            base = rng.choice(palette)
            s = rng.uniform(0.90, 1.10)
            dr.rounded_rectangle((x + 2, y0, x + w - 2, y1), radius=3, fill=tuple(clamp(v * s) for v in base))
            x += w
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-7, 7)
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


def gen_slate_shingle(name, seed, base=(58, 66, 76)):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (38, 42, 50))
    dr = ImageDraw.Draw(im)
    rows, cols = 20, 14
    rh, cw = N / rows, N / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 1, int(r * rh) + 1
            x1, y1 = int((c + 1) * cw + off) - 1, int((r + 1) * rh) - 1
            s = rng.uniform(0.86, 1.14)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in base))
    save_jpg(im, name)


def gen_roof_tile(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (112, 46, 30))
    dr = ImageDraw.Draw(im)
    rows, cols = 18, 16
    rh, cw = N / rows, N / cols
    base = (168, 74, 44)
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(c * cw) + 1, int(r * rh) + 1
            x1, y1 = int((c + 1) * cw) - 1, int((r + 1) * rh) - 2
            s = rng.uniform(0.86, 1.12)
            dr.rectangle((x0, y0, x1, y1), fill=tuple(clamp(v * s) for v in base))
            dr.line((x0, y1, x1, y1), fill=(86, 34, 22), width=2)
    save_jpg(im, name)


def gen_copper_seam(name, seed):
    """Patinated green-copper standing-seam roofing for Adventskirche Niedervellmar."""
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (88, 134, 114))
    dr = ImageDraw.Draw(im)
    for x in range(0, N, 32):
        s = rng.uniform(0.92, 1.08)
        col = tuple(clamp(v * s) for v in (92, 138, 118))
        dr.rectangle((x + 2, 0, x + 29, N), fill=col)
        dr.rectangle((x, 0, x + 2, N), fill=(62, 98, 84))
        dr.rectangle((x + 30, 0, x + 31, N), fill=(116, 162, 142))
    px = im.load()
    for y in range(N):
        for x in range(N):
            r0, g0, b0 = px[x, y]
            d = rng.randint(-6, 6)
            px[x, y] = (clamp(r0 + d), clamp(g0 + d), clamp(b0 + d))
    save_jpg(im, name)


def gen_wood_noise_wall(name, seed):
    """Weathered horizontal timber slats for Bahnhof Vellmar-Niedervellmar acoustic barrier."""
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (96, 82, 68))
    dr = ImageDraw.Draw(im)
    for y in range(0, N, 16):
        s = rng.uniform(0.86, 1.12)
        col = tuple(clamp(v * s) for v in (122, 106, 88))
        dr.rectangle((0, y + 1, N, y + 14), fill=col)
        dr.line((0, y + 15, N, y + 15), fill=(64, 54, 44), width=2)
    for x in (0, 256):
        dr.rectangle((x, 0, x + 12, N), fill=(158, 162, 166))
    save_jpg(im, name)


def gen_platform_paving(name, seed):
    rng = random.Random(seed)
    N = 512
    im = Image.new("RGB", (N, N), (146, 148, 150))
    dr = ImageDraw.Draw(im)
    for y in range(0, N, 32):
        for x in range(0, N, 32):
            s = rng.uniform(0.92, 1.08)
            dr.rectangle((x + 1, y + 1, x + 30, y + 30), fill=tuple(clamp(v * s) for v in (154, 156, 158)))
    # Crisp white tactile safety guide line along top edge of UV
    dr.rectangle((0, 12, N, 34), fill=(236, 236, 232))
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

    # Row 0: DB Station Vellmar-Niedervellmar (authentic DB navy-blue white border!)
    banner(8, 120, (16, 44, 96, 255), (242, 244, 248, 255),
           "Vellmar-Niedervellmar", "DB  ·  REGIOTRAM  RT1  ·  RT4",
           (252, 252, 254, 255), (218, 232, 248, 255))
    # Row 1: Ev. Adventskirche Niedervellmar
    banner(136, 248, (36, 78, 66, 255), (236, 224, 188, 255),
           "EV. ADVENTSKIRCHE", "VELLMAR-NIEDERVELLMAR  ·  KIRCHWEG",
           (250, 246, 232, 255), (214, 228, 220, 255))
    # Row 2: St. Veit Kirche Twiste
    banner(264, 376, (52, 58, 68, 255), (222, 186, 86, 255),
           "EV. ST. VEIT KIRCHE TWISTE", "TWISTETAL  ·  AM KNICK",
           (250, 244, 226, 255), (226, 198, 118, 255))
    # Row 3: Rathaus Twistetal / B 252
    banner(392, 504, (242, 196, 24, 255), (24, 26, 28, 255),
           "B 252  ·  TWISTETAL-TWISTE", "RATHAUS TWISTETAL  ·  WALDECKER LAND",
           (18, 20, 22, 255), (42, 44, 48, 255))
    # Row 4: Ev. Kirche Heinebach & Alheim B 83
    banner(520, 632, (118, 30, 34, 255), (236, 204, 112, 255),
           "ALHEIM-HEINEBACH  ·  B 83", "EV. KIRCHE HEINEBACH  ·  FULDATAL",
           (252, 246, 228, 255), (238, 212, 134, 255))
    # Row 5: Gleis 1 / Gleis 2 cubes + NVV DFI display
    banner(648, 760, (16, 44, 96, 255), (242, 244, 248, 255),
           "GLEIS 1", "RT1 / RT4 KASSEL HBF",
           (252, 252, 254, 255), (246, 212, 62, 255), x0=8, x1=504)
    banner(648, 760, (16, 44, 96, 255), (242, 244, 248, 255),
           "GLEIS 2", "RT1 HOFGEISMAR / RT4 WOLFHAGEN",
           (252, 252, 254, 255), (246, 212, 62, 255), x0=520, x1=1016)
    # Row 6 right: Bürgerhaus Heinebach & Local Gasthof/Shop
    banner(784, 892, (238, 232, 216, 255), (96, 36, 32, 255),
           "GASTHOF  ·  BAECKEREI", "HISTORISCHER DORFKERN",
           (96, 28, 28, 255), (68, 60, 52, 255), x0=520, x1=1016)
    banner(902, 1008, (20, 88, 52, 255), (244, 206, 28, 255),
           "NVV REGIOTRAM  ·  RT1", "VELLMAR-NIEDERVELLMAR",
           (252, 252, 248, 255), (248, 220, 74, 255), x0=520, x1=1016)

    draw_clock_dial(dr, 128, 896, 104, (22, 26, 34, 255), (228, 186, 62, 255), (240, 204, 88, 255))
    draw_clock_dial(dr, 384, 896, 104, (242, 242, 238, 255), (28, 32, 38, 255), (24, 28, 34, 255))

    out = os.path.join(TEX_DIR, "w41_sign_atlas.png")
    im.save(out, "PNG")
    return out


def main():
    gen_plaster("w41_cream_white.jpg", (236, 232, 220), 4101, 7)
    gen_plaster("w41_ochre.jpg", (218, 194, 148), 4102, 9)
    gen_ashlar("w41_buff_sandstone.jpg", (192, 178, 148), (130, 122, 106), 12, 6, 4103, 0.10)
    gen_limestone_rubble("w41_limestone_rubble.jpg", 4104)
    gen_ashlar("w41_red_sandstone.jpg", (152, 86, 66), (104, 76, 66), 12, 6, 4105, 0.11)
    gen_ashlar("w41_red_brick.jpg", (148, 62, 46), (166, 158, 146), 24, 10, 4106, 0.12)
    gen_fachwerk("w41_fw_crimson.jpg", (234, 226, 210), (122, 34, 36), 4107)
    gen_fachwerk("w41_fw_dark.jpg", (232, 222, 204), (58, 40, 28), 4108)
    gen_slate_shingle("w41_slate_shingle.jpg", 4109, (56, 64, 74))
    gen_roof_tile("w41_roof_tile.jpg", 4110)
    gen_copper_seam("w41_copper_seam.jpg", 4111)
    gen_wood_noise_wall("w41_wood_barrier.jpg", 4112)
    gen_platform_paving("w41_platform_paving.jpg", 4113)
    gen_cobble("w41_cobble.jpg", 4114)
    gen_plaster("w41_concrete.jpg", (176, 178, 174), 4115, 10)
    gen_sign_atlas()
    print(f"[TEX] Generated {len(os.listdir(TEX_DIR))} Wave 41 textures in {TEX_DIR}")


if __name__ == "__main__":
    main()
