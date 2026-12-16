#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & signage atlas generator for Wave 32:
  - Diemelstadt-Rhoden (1647 Baroque Schloss Rhoden, Stadtkirche, Waldeck Fachwerk)
  - Wanfried (1600 Schlagd Werra River Port, Neo-Gothic 51m Stadtkirche, Keudellsches Schloss)
  - Sontra (St. Georg Welsche Haube, Marktplatz Fachwerk Rathaus & Maibaum)

Baseline JPEG (progressive=False, subsampling=0) and PNG only (0 WebP, 0 SOF2, 0 Cyrillic).
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave32_v300/textures"
os.makedirs(TEX_DIR, exist_ok=True)


def _save_jpg(img, name, q=86):
    p = os.path.join(TEX_DIR, name)
    img.convert("RGB").save(p, "JPEG", quality=q, optimize=False, progressive=False, subsampling=0)
    return p


def _save_png(img, name):
    p = os.path.join(TEX_DIR, name)
    img.save(p, "PNG")
    return p


def _font(size):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _make_plaster(base_rgb, name, seed=1, grain=7):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), base_rgb)
    px = im.load()
    for y in range(512):
        for x in range(512):
            n = r.randint(-grain, grain)
            px[x, y] = (
                max(0, min(255, base_rgb[0] + n)),
                max(0, min(255, base_rgb[1] + n)),
                max(0, min(255, base_rgb[2] + n)),
            )
    return _save_jpg(im, name, q=85)


def _make_masonry(base_rgb, mortar_rgb, name, seed=10, rows=16, cols=8, jitter=0.15, warm_mix=False):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), mortar_rgb)
    d = ImageDraw.Draw(im)
    rh = 512.0 / rows
    cw = 512.0 / cols
    for row in range(rows):
        off = (row % 2) * (cw * 0.5)
        for col in range(-1, cols + 1):
            x0 = int(col * cw + off) + 2
            y0 = int(row * rh) + 2
            x1 = int((col + 1) * cw + off) - 2
            y1 = int((row + 1) * rh) - 2
            s = r.uniform(1.0 - jitter, 1.0 + jitter)
            br, bg, bb = base_rgb
            if warm_mix and r.random() < 0.28:
                br = min(255, int(br * 1.10))
                bg = int(bg * 0.96)
                bb = int(bb * 0.88)
            col_b = (max(0, min(255, int(br * s))),
                     max(0, min(255, int(bg * s))),
                     max(0, min(255, int(bb * s))))
            d.rectangle([x0, y0, x1, y1], fill=col_b)
    return _save_jpg(im, name, q=85)


def _make_fachwerk(plaster_rgb, beam_rgb, name, seed=55):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), plaster_rgb)
    d = ImageDraw.Draw(im)
    px = im.load()
    for y in range(512):
        for x in range(512):
            n = r.randint(-5, 5)
            px[x, y] = (
                max(0, min(255, plaster_rgb[0] + n)),
                max(0, min(255, plaster_rgb[1] + n)),
                max(0, min(255, plaster_rgb[2] + n)),
            )
    for yb in (0, 248, 496):
        d.rectangle([0, yb, 512, min(512, yb + 18)], fill=beam_rgb)
    for xb in (0, 124, 252, 380, 496):
        d.rectangle([xb, 0, min(512, xb + 16), 512], fill=beam_rgb)
    for yb0, yb1 in ((16, 248), (264, 496)):
        d.line([(16, yb1), (124, yb0)], fill=beam_rgb, width=12)
        d.line([(496, yb1), (388, yb0)], fill=beam_rgb, width=12)
        ym = (yb0 + yb1) // 2
        d.rectangle([0, ym - 6, 512, ym + 6], fill=beam_rgb)
    return _save_jpg(im, name, q=86)


def _make_roof_tiles(base_rgb, dark_rgb, name, seed=88):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), dark_rgb)
    d = ImageDraw.Draw(im)
    rh, cw = 24, 32
    for row in range(512 // rh + 1):
        off = (row % 2) * (cw // 2)
        for col in range(-1, 512 // cw + 2):
            x0, y0 = col * cw + off + 1, row * rh + 1
            s = r.uniform(0.88, 1.10)
            c = tuple(max(0, min(255, int(v * s))) for v in base_rgb)
            d.rectangle([x0, y0, x0 + cw - 2, y0 + rh - 2], fill=c)
    return _save_jpg(im, name, q=85)


def _make_oak(name):
    r = random.Random(321)
    im = Image.new("RGB", (512, 512), (96, 74, 54))
    d = ImageDraw.Draw(im)
    for x in range(0, 512, 64):
        s = r.uniform(0.84, 1.12)
        d.rectangle([x, 0, x + 62, 512], fill=(int(96 * s), int(74 * s), int(54 * s)))
        d.line([(x + 63, 0), (x + 63, 512)], fill=(48, 36, 26), width=2)
    return _save_jpg(im, name, q=85)


def _make_water(name):
    r = random.Random(322)
    im = Image.new("RGB", (512, 512), (48, 78, 66))
    d = ImageDraw.Draw(im)
    for _ in range(900):
        x0, y0 = r.randint(0, 490), r.randint(0, 511)
        w = r.randint(14, 52)
        s = r.uniform(0.86, 1.14)
        d.line([(x0, y0), (x0 + w, y0)], fill=(int(70 * s), int(102 * s), int(88 * s)), width=r.choice([1, 2]))
    return _save_jpg(im, name, q=86)


def _make_sign_atlas():
    im = Image.new("RGBA", (1024, 1024), (24, 28, 36, 255))
    d = ImageDraw.Draw(im)

    def banner(x0, y0, x1, y1, bg, border, line1, line2, txt_col, f1_sz=36, f2_sz=22):
        d.rectangle([x0, y0, x1, y1], fill=bg, outline=border, width=6)
        f1 = _font(f1_sz); f2 = _font(f2_sz)
        cx = (x0 + x1) // 2
        d.text((cx - d.textlength(line1, font=f1) / 2, y0 + 20), line1, fill=txt_col, font=f1)
        if line2:
            d.text((cx - d.textlength(line2, font=f2) / 2, y0 + 72), line2, fill=txt_col, font=f2)

    # Row 0 (y=0..128): Schloss Rhoden
    banner(8, 8, 1016, 120, (54, 42, 34, 255), (222, 186, 98, 255),
           "SCHLOSS RHODEN · ANNO 1647", "DIEMELSTADT · BAROCKRESIDENZ WALDECK", (248, 236, 186, 255))
    # Row 1 (y=128..256): Rathaus Rhoden
    banner(8, 136, 1016, 248, (30, 58, 92, 255), (224, 202, 140, 255),
           "DIEMELSTADT-RHODEN", "HISTORISCHE ALTSTADT · RATHAUS", (248, 246, 238, 255))
    # Row 2 (y=256..384): Wanfrieder Schlagd
    banner(8, 264, 1016, 376, (34, 62, 54, 255), (224, 194, 112, 255),
           "WANFRIEDER SCHLAGD · ANNO 1600", "HISTORISCHER WERRA-HANDELSHAFEN · WANFRIED", (248, 240, 206, 255))
    # Row 3 (y=384..512): Keudellsches Schloss / Rathaus Wanfried
    banner(8, 392, 1016, 504, (108, 32, 34, 255), (226, 190, 102, 255),
           "RATHAUS WANFRIED", "KEUDELLSCHES SCHLOSS · WERRASTADT", (248, 236, 194, 255))
    # Row 4 (y=512..640): Rathaus Sontra
    banner(8, 520, 1016, 632, (98, 34, 28, 255), (228, 196, 108, 255),
           "RATHAUS SONTRA · MARKTPLATZ", "BERG- UND HAEUSELSTADT SONTRA · ANNO 1668", (248, 238, 196, 255))
    # Row 5 (y=640..768): Stadtkirche St. Georg / Boyneburgk
    banner(8, 648, 1016, 760, (36, 48, 68, 255), (218, 188, 114, 255),
           "SCHLOSS BOYNEBURGK · AMTSHAUS", "HISTORISCHE ALTSTADT SONTRA · B 27", (244, 240, 226, 255))

    # Row 6-7 (y=768..1024): Gold Tower Clock (0..256) + Crest (256..512)
    cx, cy, rr = 128, 896, 112
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(22, 24, 30, 255), outline=(228, 190, 86, 255), width=10)
    for h in range(12):
        ang = math.radians(h * 30.0 - 90.0)
        d.line([(cx + math.cos(ang)*(rr-24), cy + math.sin(ang)*(rr-24)),
                (cx + math.cos(ang)*(rr-8),  cy + math.sin(ang)*(rr-8))], fill=(236, 204, 104, 255), width=6)
    d.line([(cx, cy), (cx + 48, cy - 34)], fill=(244, 214, 118, 255), width=8)
    d.line([(cx, cy), (cx - 18, cy - 72)], fill=(244, 214, 118, 255), width=5)

    # Waldeck / Hessen Shield
    d.rectangle([286, 796, 482, 996], fill=(228, 186, 42, 255), outline=(36, 36, 42, 255), width=8)
    # Iconic 8-pointed Waldeck Star
    sx, sy = 384, 896
    for k in range(8):
        a = math.radians(k * 45.0)
        d.line([(sx, sy), (sx + math.cos(a) * 68, sy + math.sin(a) * 68)], fill=(24, 24, 28, 255), width=14)
    d.ellipse([sx - 20, sy - 20, sx + 20, sy + 20], fill=(24, 24, 28, 255))

    return _save_png(im, "w32_sign_atlas.png")


def ensure_textures():
    _make_masonry((142, 128, 114), (92, 86, 78), "w32_ashlar_rhoden.jpg", seed=31, rows=16, cols=9, jitter=0.14, warm_mix=True)
    _make_masonry((196, 174, 140), (138, 122, 98), "w32_buff_sandstone.jpg", seed=32, rows=16, cols=8, jitter=0.13)
    _make_masonry((156, 104, 84), (112, 82, 68), "w32_red_sandstone.jpg", seed=33, rows=16, cols=8, jitter=0.14)
    _make_plaster((240, 236, 228), "w32_plaster_white.jpg", seed=34, grain=5)
    _make_plaster((236, 214, 182), "w32_plaster_peach.jpg", seed=35, grain=6)
    _make_plaster((226, 198, 144), "w32_plaster_ochre.jpg", seed=36, grain=6)
    _make_fachwerk((238, 234, 224), (62, 42, 28), "w32_fachwerk_white.jpg", seed=37)
    _make_fachwerk((224, 206, 172), (88, 36, 26), "w32_fachwerk_cream.jpg", seed=38)
    _make_roof_tiles((56, 62, 72), (34, 38, 46), "w32_roof_slate.jpg", seed=39)
    _make_roof_tiles((174, 74, 48), (118, 46, 28), "w32_roof_tile.jpg", seed=40)
    _make_roof_tiles((96, 62, 48), (62, 40, 32), "w32_roof_brown.jpg", seed=41)
    _make_plaster((76, 154, 132), "w32_copper.jpg", seed=42, grain=9)
    _make_oak("w32_oak.jpg")
    _make_water("w32_water.jpg")
    _make_masonry((138, 136, 130), (88, 86, 82), "w32_cobble.jpg", seed=43, rows=24, cols=16, jitter=0.14)
    _make_sign_atlas()
    print(f"[TEX] Wave 32 textures ready in {TEX_DIR}")


if __name__ == "__main__":
    ensure_textures()
