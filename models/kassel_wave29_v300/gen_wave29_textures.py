#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & signage atlas generator for Wave 29:
  - Schwalmstadt-Ziegenhain (Wasserfestung, Schloss, Schlosskirche, Paradeplatz)
  - Felsberg (11th-c. Volcanic Peak Felsburg Butterfassturm, Stadtkirche, Fachwerk)
  - Bad Sooden-Allendorf (140m Timber & Blackthorn Gradierwerk, WerratalTherme, Kurhaus, Salzmuseum)

Baseline JPEG (progressive=False, subsampling=0) and PNG only (0 WebP, 0 SOF2, 0 Cyrillic).
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave29_v300/textures"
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


def _make_masonry(base_rgb, mortar_rgb, name, seed=10, rows=16, cols=8, jitter=0.14, warm_mix=False):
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
            # Single scalar brightness multiplier per block (avoids chromatic hue artifacts!)
            s = r.uniform(1.0 - jitter, 1.0 + jitter)
            br, bg, bb = base_rgb
            if warm_mix and r.random() < 0.25:
                br = min(255, int(br * 1.12))
                bg = int(bg * 0.96)
                bb = int(bb * 0.86)
            col_b = (max(0, min(255, int(br * s))),
                     max(0, min(255, int(bg * s))),
                     max(0, min(255, int(bb * s))))
            d.rectangle([x0, y0, x1, y1], fill=col_b)
    return _save_jpg(im, name, q=85)


def _make_schwarzdorn(name):
    """Dense dark grey-brown blackthorn brushwood with fine mineral salt highlights for Gradierwerk."""
    r = random.Random(777)
    im = Image.new("RGB", (512, 512), (78, 70, 58))
    d = ImageDraw.Draw(im)
    # Deep brushwood base texture with sunlit brown twigs & grey-white brine salt crystals
    for _ in range(4400):
        x0 = r.randint(0, 511)
        y0 = r.randint(0, 511)
        ang = r.uniform(-0.7, 0.7) + (math.pi * 0.5 if r.random() < 0.25 else 0.0)
        L = r.uniform(12.0, 42.0)
        x1 = int(x0 + math.cos(ang) * L)
        y1 = int(y0 + math.sin(ang) * L)
        s = r.uniform(0.62, 1.38)
        if r.random() < 0.22:
            c = (int(156 * s), int(150 * s), int(138 * s))
        elif r.random() < 0.35:
            c = (int(114 * s), int(92 * s), int(68 * s))
        else:
            c = (int(78 * s), int(71 * s), int(61 * s))
        c = tuple(max(24, min(225, v)) for v in c)
        d.line([(x0, y0), (x1, y1)], fill=c, width=r.choice([1, 1, 2]))
    return _save_jpg(im, name, q=86)


def _make_oak_timber(name):
    r = random.Random(303)
    im = Image.new("RGB", (512, 512), (108, 92, 74))
    d = ImageDraw.Draw(im)
    for x in range(0, 512, 64):
        s = r.uniform(0.84, 1.12)
        c = (int(110 * s), int(94 * s), int(76 * s))
        d.rectangle([x, 0, x + 62, 512], fill=c)
        d.line([(x + 63, 0), (x + 63, 512)], fill=(54, 44, 34), width=2)
        for _ in range(50):
            gx = x + r.randint(2, 60)
            s2 = r.uniform(0.76, 1.14)
            gc = (int(105 * s2), int(88 * s2), int(70 * s2))
            d.line([(gx, 0), (gx + r.randint(-2, 2), 512)], fill=gc, width=1)
    return _save_jpg(im, name, q=85)


def _make_fachwerk(plaster_rgb, beam_rgb, name, seed=55):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), plaster_rgb)
    d = ImageDraw.Draw(im)
    # Subtle plaster grain
    px = im.load()
    for y in range(512):
        for x in range(512):
            n = r.randint(-5, 5)
            px[x, y] = (
                max(0, min(255, plaster_rgb[0] + n)),
                max(0, min(255, plaster_rgb[1] + n)),
                max(0, min(255, plaster_rgb[2] + n)),
            )
    # Horizontal sill/plate beams
    for yb in (0, 248, 496):
        d.rectangle([0, yb, 512, min(512, yb + 18)], fill=beam_rgb)
    # Vertical posts & authentic Hessian diagonal braces (Streben)
    for xb in (0, 124, 252, 380, 496):
        d.rectangle([xb, 0, min(512, xb + 16), 512], fill=beam_rgb)
    for yb0, yb1 in ((16, 248), (264, 496)):
        d.line([(16, yb1), (124, yb0)], fill=beam_rgb, width=12)
        d.line([(496, yb1), (388, yb0)], fill=beam_rgb, width=12)
        # Middle horizontal rail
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


def _make_water(base_rgb, hl_rgb, name, seed=91):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), base_rgb)
    d = ImageDraw.Draw(im)
    for _ in range(950):
        x0 = r.randint(0, 490)
        y0 = r.randint(0, 511)
        w = r.randint(14, 52)
        s = r.uniform(0.86, 1.14)
        c = tuple(max(0, min(255, int(v * s))) for v in hl_rgb)
        d.line([(x0, y0), (x0 + w, y0)], fill=c, width=r.choice([1, 2]))
    return _save_jpg(im, name, q=86)


def _make_cobble(name):
    return _make_masonry((138, 136, 130), (88, 86, 82), name, seed=142, rows=24, cols=16, jitter=0.14)


def _make_sign_atlas():
    im = Image.new("RGBA", (1024, 1024), (24, 28, 36, 255))
    d = ImageDraw.Draw(im)

    def banner(x0, y0, x1, y1, bg, border, line1, line2, txt_col, f1_sz=34, f2_sz=21, left_pad=0):
        d.rectangle([x0, y0, x1, y1], fill=bg, outline=border, width=6)
        f1 = _font(f1_sz)
        f2 = _font(f2_sz)
        cx = (x0 + left_pad + x1) // 2
        tw1 = d.textlength(line1, font=f1)
        d.text((cx - tw1 / 2, y0 + 22), line1, fill=txt_col, font=f1)
        if line2:
            tw2 = d.textlength(line2, font=f2)
            d.text((cx - tw2 / 2, y0 + 74), line2, fill=txt_col, font=f2)

    # Row 0 (y=0..128): Wasserfestung Ziegenhain
    banner(8, 8, 1016, 120, (112, 24, 30, 255), (222, 186, 98, 255),
           "WASSERFESTUNG ZIEGENHAIN", "SCHLOSS ZIEGENHAIN · PARADEPLATZ · ANNO 1537", (248, 232, 178, 255), 36, 22)

    # Row 1 (y=128..256): Museum der Schwalm
    banner(8, 136, 1016, 248, (34, 52, 74, 255), (218, 190, 118, 255),
           "MUSEUM DER SCHWALM", "HISTORISCHE FESTUNG ZIEGENHAIN · SCHWALMSTADT", (245, 240, 224, 255), 36, 22)

    # Row 2 (y=256..384): Felsburg Butterfassturm
    banner(8, 264, 1016, 376, (44, 46, 52, 255), (224, 188, 96, 255),
           "FELSBURG · BUTTERFASSTURM", "HISTORISCHE BERGFESTUNG · FELSBERG · ANNO 1060", (248, 236, 188, 255), 36, 22)

    # Row 3 (y=384..512): Rathaus Felsberg
    banner(8, 392, 1016, 504, (28, 56, 92, 255), (228, 206, 146, 255),
           "RATHAUS FELSBERG", "MARKTPLATZ · STADT FELSBERG AN DER EDER", (248, 246, 238, 255), 38, 22)

    # Row 4 (y=512..640): Gradierwerk Bad Sooden-Allendorf (authentic white sign w/ red crest left, matching Wikimedia photo!)
    banner(8, 520, 1016, 632, (246, 246, 244, 255), (60, 62, 66, 255),
           "Gradierwerk", "Bad Sooden-Allendorf · Sole-Inhalatorium", (26, 28, 32, 255), 42, 26, left_pad=110)
    # Red heraldic shield on left of Gradierwerk banner
    d.rectangle([34, 534, 114, 618], fill=(178, 30, 34, 255), outline=(40, 40, 44, 255), width=3)
    d.rectangle([50, 558, 98, 608], fill=(244, 244, 242, 255))
    d.rectangle([66, 580, 82, 608], fill=(40, 42, 48, 255))

    # Row 5 (y=640..768): Salzmuseum / Soodener Hof & WerratalTherme (two side-by-side 512px signs!)
    banner(8, 648, 504, 760, (108, 34, 28, 255), (226, 194, 112, 255),
           "SALZMUSEUM", "SOODENER HOF · ANNO 1538", (248, 238, 206, 255), 30, 18)
    banner(520, 648, 1016, 760, (24, 96, 134, 255), (186, 228, 244, 255),
           "WERRATAL THERME", "SOLEBAD · KURPARK · GRADIERWERK", (245, 250, 255, 255), 28, 18)

    # Row 6-7 (y=768..1024): Gold Tower Clock (left 256x256) + Hessen Crest (256..512) + Town Portal Sign (512..1024)
    cx, cy, rr = 128, 896, 112
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(22, 24, 30, 255), outline=(228, 190, 86, 255), width=10)
    for h in range(12):
        ang = math.radians(h * 30.0 - 90.0)
        x_a, y_a = cx + math.cos(ang) * (rr - 24), cy + math.sin(ang) * (rr - 24)
        x_b, y_b = cx + math.cos(ang) * (rr - 8), cy + math.sin(ang) * (rr - 8)
        d.line([(x_a, y_a), (x_b, y_b)], fill=(236, 204, 104, 255), width=6)
    d.line([(cx, cy), (cx + 48, cy - 34)], fill=(244, 214, 118, 255), width=8)
    d.line([(cx, cy), (cx - 18, cy - 72)], fill=(244, 214, 118, 255), width=5)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(236, 200, 96, 255))

    # Hessen Shield (256..512, 768..1024)
    d.rectangle([286, 796, 482, 996], fill=(24, 68, 146, 255), outline=(224, 192, 92, 255), width=8)
    for k in range(5):
        ys = 816 + k * 34
        d.rectangle([308, ys, 460, ys + 16], fill=(214, 38, 42, 255) if k % 2 == 0 else (246, 246, 248, 255))

    # Kurhaus / Bad Sooden-Allendorf Banner (512..1024, 768..1024)
    banner(520, 792, 1016, 998, (242, 236, 224, 255), (124, 86, 46, 255),
           "KURHAUS · WANDELHALLE", "BAD SOODEN-ALLENDORF", (68, 44, 24, 255), 28, 22)

    return _save_png(im, "w29_sign_atlas.png")


def ensure_textures():
    _make_schwarzdorn("w29_schwarzdorn.jpg")
    _make_oak_timber("w29_oak_timber.jpg")
    _make_masonry((88, 86, 82), (56, 54, 50), "w29_basalt_stone.jpg", seed=11, rows=16, cols=9, jitter=0.16)
    _make_plaster((228, 220, 198), "w29_cream_tower.jpg", seed=12, grain=9)
    _make_masonry((156, 138, 114), (102, 94, 82), "w29_rubble_stone.jpg", seed=13, rows=18, cols=10, jitter=0.18, warm_mix=True)
    _make_plaster((240, 238, 232), "w29_plaster_white.jpg", seed=14, grain=5)
    _make_plaster((226, 198, 142), "w29_plaster_ochre.jpg", seed=15, grain=6)
    _make_plaster((214, 174, 152), "w29_plaster_rose.jpg", seed=16, grain=6)
    _make_fachwerk((238, 234, 224), (62, 42, 28), "w29_fachwerk_white.jpg", seed=17)
    _make_fachwerk((224, 208, 176), (86, 36, 26), "w29_fachwerk_cream.jpg", seed=18)
    _make_roof_tiles((58, 64, 74), (36, 40, 48), "w29_roof_slate.jpg", seed=19)
    _make_roof_tiles((174, 74, 48), (118, 46, 28), "w29_roof_tile.jpg", seed=20)
    _make_plaster((76, 154, 132), "w29_copper.jpg", seed=21, grain=10)
    _make_water((44, 74, 62), (66, 98, 84), "w29_water_moat.jpg", seed=22)
    _make_water((38, 162, 188), (108, 214, 232), "w29_water_pool.jpg", seed=23)
    _make_cobble("w29_cobble.jpg")
    _make_sign_atlas()
    print(f"[TEX] Wave 29 textures ready in {TEX_DIR}")


if __name__ == "__main__":
    ensure_textures()
