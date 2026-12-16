#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Procedural PBR texture & signage atlas generator for Wave 35:
  - Wabern (1701 Baroque Jagdschloss Wabern & Main-Weser Bahnhof + Zuckerfabrik)
  - Treysa (1230 Gothic Totenkirche Ruin, Butzenturm, 1650 Rathaus & Schwalm Fachwerk)
  - Diemeltalsperre (1912-1923 194m x 42m Curved Quarry-Stone Dam & Kraftwerk)

Baseline JPEG (progressive=False, subsampling=0) and PNG only (0 WebP, 0 SOF2, 0 Cyrillic).
"""

import os
import math
import random
from PIL import Image, ImageDraw, ImageFont

TEX_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_wave35_v300/textures"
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


def _make_plaster(base_rgb, name, seed=1, grain=6):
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
            if warm_mix and r.random() < 0.25:
                br = min(255, int(br * 1.12))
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


def _make_water(base_rgb, hl_rgb, name, seed=350):
    r = random.Random(seed)
    im = Image.new("RGB", (512, 512), base_rgb)
    d = ImageDraw.Draw(im)
    for _ in range(950):
        x0, y0 = r.randint(0, 490), r.randint(0, 511)
        w = r.randint(14, 52)
        s = r.uniform(0.86, 1.14)
        c = tuple(max(0, min(255, int(v * s))) for v in hl_rgb)
        d.line([(x0, y0), (x0 + w, y0)], fill=c, width=r.choice([1, 2]))
    return _save_jpg(im, name, q=86)


def _make_foam(name):
    r = random.Random(351)
    im = Image.new("RGB", (512, 512), (188, 214, 224))
    d = ImageDraw.Draw(im)
    for _ in range(1800):
        x = r.randint(0, 511)
        y = r.randint(0, 480)
        L = r.randint(12, 48)
        s = r.uniform(0.84, 1.10)
        c = (min(255, int(234 * s)), min(255, int(244 * s)), min(255, int(250 * s)))
        d.line([(x, y), (x + r.randint(-2, 2), y + L)], fill=c, width=r.choice([2, 3, 4]))
    return _save_jpg(im, name, q=85)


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

    # Row 0: Jagdschloss Wabern
    banner(8, 8, 1016, 120, (54, 48, 40, 255), (224, 190, 98, 255),
           "JAGDSCHLOSS WABERN · ANNO 1701", "LANDGRAF KARL VON HESSEN-KASSEL · BAROCKSCHLOSS", (248, 238, 192, 255))
    # Row 1: DB Bahnhof Wabern
    banner(8, 136, 1016, 248, (20, 44, 108, 255), (236, 238, 244, 255),
           "DB · BAHNHOF WABERN (HESSEN)", "MAIN-WESER-BAHN · EDERSEEBAHN · GLEIS 1-5", (248, 248, 252, 255))
    # Row 2: Totenkirche Treysa
    banner(8, 264, 1016, 376, (108, 36, 30, 255), (226, 192, 104, 255),
           "TOTENKIRCHE TREYSA · ANNO 1230", "GOTISCHE KIRCHENRUINE ST. MARTIN · BUTZENTURM", (248, 238, 200, 255))
    # Row 3: Rathaus Treysa
    banner(8, 392, 1016, 504, (32, 40, 50, 255), (224, 214, 180, 255),
           "RATHAUS TREYSA · MARKTPLATZ", "SCHWALMSTADT · HISTORISCHE ALTSTADT · ANNO 1650", (248, 248, 246, 255))
    # Row 4: Diemeltalsperre
    banner(8, 520, 1016, 632, (36, 54, 68, 255), (224, 192, 100, 255),
           "DIEMELTALSPERRE · ANNO 1912-1923", "SPERRMAUER 194M · HOEHE 42M · KRAFTWERK DIEMELSEE", (246, 240, 212, 255))
    # Row 5: Zuckerfabrik Wabern
    banner(8, 648, 1016, 760, (134, 34, 28, 255), (234, 218, 174, 255),
           "ZUCKERFABRIK WABERN · ANNO 1880", "SUEDZUCKER · SCHWALM-EDER-KREIS", (250, 244, 224, 255))

    # Row 6-7: Gold Tower Clock (0..256) + Blue/Gold Baroque Clock (256..512)
    for ox, bg_c in ((0, (22, 24, 30, 255)), (256, (38, 72, 126, 255))):
        cx, cy, rr = ox + 128, 896, 112
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=bg_c, outline=(228, 192, 86, 255), width=10)
        for h in range(12):
            ang = math.radians(h * 30.0 - 90.0)
            d.line([(cx + math.cos(ang)*(rr-24), cy + math.sin(ang)*(rr-24)),
                    (cx + math.cos(ang)*(rr-8),  cy + math.sin(ang)*(rr-8))], fill=(240, 208, 108, 255), width=6)
        d.line([(cx, cy), (cx + 48, cy - 34)], fill=(246, 218, 124, 255), width=8)
        d.line([(cx, cy), (cx - 18, cy - 72)], fill=(246, 218, 124, 255), width=5)

    return _save_png(im, "w35_sign_atlas.png")


def ensure_textures():
    _make_plaster((236, 234, 226), "w35_cream_white.jpg", seed=51, grain=5)
    _make_plaster((226, 198, 144), "w35_ochre.jpg", seed=52, grain=6)
    _make_masonry((192, 170, 134), (138, 122, 96), "w35_buff_sandstone.jpg", seed=53, rows=16, cols=8, jitter=0.13)
    _make_masonry((150, 88, 68), (104, 72, 58), "w35_red_sandstone.jpg", seed=54, rows=16, cols=8, jitter=0.15, warm_mix=True)
    _make_masonry((92, 92, 88), (58, 58, 54), "w35_diabase_dam.jpg", seed=55, rows=18, cols=10, jitter=0.16)
    _make_masonry((158, 72, 54), (118, 108, 96), "w35_red_brick.jpg", seed=56, rows=22, cols=10, jitter=0.13)
    _make_fachwerk((238, 234, 224), (136, 36, 30), "w35_fw_crimson.jpg", seed=57)
    _make_fachwerk((238, 234, 224), (62, 42, 28), "w35_fw_dark.jpg", seed=58)
    _make_roof_tiles((56, 62, 72), (34, 38, 46), "w35_roof_slate.jpg", seed=59)
    _make_roof_tiles((174, 74, 48), (118, 46, 28), "w35_roof_tile.jpg", seed=60)
    _make_plaster((168, 168, 164), "w35_concrete.jpg", seed=61, grain=8)
    _make_masonry((138, 136, 130), (88, 86, 82), "w35_cobble.jpg", seed=62, rows=24, cols=16, jitter=0.14)
    _make_water((38, 86, 82), (62, 118, 112), "w35_water_lake.jpg", seed=63)
    _make_foam("w35_water_foam.jpg")
    _make_sign_atlas()
    print(f"[TEX] Wave 35 textures ready in {TEX_DIR}")


if __name__ == "__main__":
    ensure_textures()
