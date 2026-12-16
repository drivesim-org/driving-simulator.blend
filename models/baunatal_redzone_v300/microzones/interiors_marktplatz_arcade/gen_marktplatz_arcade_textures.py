#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_marktplatz_arcade_textures.py -- Texture generator for
bz_marktplatz_arcade_interior.glb (Baunatal Marktplatz / E-Center / City-Center /
Tiefgarage enterable arcade interior).

Outputs baseline SOF0 JPEG / PNG + reused PBR copies into ./textures/.
Strictly ASCII identifiers and text (zero Cyrillic).
"""

import math
import os
import random
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
RZ_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def fnt(size, bold=True):
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_SANS, int(size))
    except Exception:
        return ImageFont.load_default()


def fit_text(dr, box, text, size=80, fill=(255, 255, 255), min_size=8,
             stroke=0, stroke_fill=None, bold=True, align="center"):
    x0, y0, x1, y1 = box
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    fs = int(size)
    while fs >= min_size:
        f = fnt(fs, bold)
        bb = dr.textbbox((0, 0), text, font=f, stroke_width=stroke)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= bw and th <= bh:
            break
        fs -= 1
    f = fnt(fs, bold)
    bb = dr.textbbox((0, 0), text, font=f, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if align == "center":
        tx = x0 + (bw - tw) // 2 - bb[0]
    elif align == "left":
        tx = x0 - bb[0]
    else:
        tx = x1 - tw - bb[0]
    ty = y0 + (bh - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill or fill)
    return fs


def save_jpg(im, name, quality=84):
    os.makedirs(TEX_DIR, exist_ok=True)
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, optimize=True,
                           progressive=False, subsampling=0)
    raw = open(p, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 progressive marker in {p}"
    return p


def save_png(im, name):
    os.makedirs(TEX_DIR, exist_ok=True)
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True, compress_level=9)
    return p


def copy_reused():
    pairs = [
        (os.path.join(RZ_DIR, "pbr_cache_512", "concrete_wall_006_diff_512.jpg"), "mz_conc_diff.jpg"),
        (os.path.join(RZ_DIR, "pbr_cache_512", "concrete_wall_006_nor_512.jpg"), "mz_conc_nor.jpg"),
        (os.path.join(RZ_DIR, "pbr_cache_512", "concrete_wall_006_rough_512.jpg"), "mz_conc_rough.jpg"),
        (os.path.join(RZ_DIR, "z5_zob_v11", "textures", "z5_parkhaus_concrete_panel.jpg"), "mz_panel.jpg"),
        (os.path.join(RZ_DIR, "z5_zob_v11", "textures", "z5_paver_medium_grey.jpg"), "mz_paver.jpg"),
        (os.path.join(RZ_DIR, "microzones", "mz_wayfinding", "textures", "wf_galv_diff.jpg"), "mz_galv_diff.jpg"),
        (os.path.join(RZ_DIR, "microzones", "mz_wayfinding", "textures", "wf_galv_nor.jpg"), "mz_galv_nor.jpg"),
        (os.path.join(RZ_DIR, "microzones", "mz_wayfinding", "textures", "wf_galv_rough.jpg"), "mz_galv_rough.jpg"),
        (os.path.join(RZ_DIR, "z7_theodor_heuss", "textures", "z7_glulam_timber.jpg"), "mz_timber.jpg"),
    ]
    for src, dst in pairs:
        raw = open(src, "rb").read()
        assert b"\xff\xc2" not in raw, f"SOF2 in source {src}"
        shutil.copyfile(src, os.path.join(TEX_DIR, dst))


def make_tg_sign_frei():
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (10, 16, 28))
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, W - 4, H - 4], outline=(225, 235, 245), width=4)
    # Blue P badge
    dr.rounded_rectangle([12, 12, 130, H - 12], radius=14, fill=(0, 78, 204), outline=(240, 248, 255), width=5)
    fit_text(dr, (16, 16, 126, H - 18), "P", size=180, fill=(255, 255, 255))
    # Clearance header yellow
    dr.rounded_rectangle([142, 12, W - 12, 76], radius=8, fill=(252, 214, 24), outline=(20, 20, 20), width=4)
    # height limit arrows
    dr.polygon([(154, 30), (154, 58), (140, 44)], fill=(18, 18, 18))
    dr.polygon([(486, 30), (486, 58), (500, 44)], fill=(18, 18, 18))
    fit_text(dr, (168, 15, 474, 73), "2,0 m HOEHE", size=48, fill=(14, 14, 14), stroke=0)
    # FREI green LED panel
    dr.rounded_rectangle([142, 86, W - 12, 168], radius=8, fill=(16, 174, 56), outline=(180, 255, 200), width=4)
    dr.rounded_rectangle([150, 94, W - 20, 160], radius=6, fill=(38, 224, 92), outline=(150, 255, 180), width=2)
    fit_text(dr, (164, 92, W - 32, 162), "FREI", size=76, fill=(255, 255, 255), stroke=2, stroke_fill=(10, 100, 30))
    # Title
    dr.rounded_rectangle([142, 178, W - 12, H - 12], radius=8, fill=(14, 34, 74), outline=(170, 200, 235), width=3)
    fit_text(dr, (150, 182, W - 20, H - 16), "TIEFGARAGE MARKTPLATZ", size=36, fill=(245, 250, 255))
    save_jpg(im, "mz_tg_sign_frei.jpg", 90)
    save_jpg(im, "mz_tg_sign_pylon.jpg", 88) if False else None
    # Vertical pylon layout
    P = Image.new("RGB", (256, 512), (10, 18, 32))
    d = ImageDraw.Draw(P)
    d.rectangle([3, 3, 252, 508], outline=(230, 238, 248), width=4)
    d.rounded_rectangle([10, 10, 246, 262], radius=12, fill=(0, 78, 204), outline=(235, 245, 255), width=5)
    fit_text(d, (18, 16, 238, 256), "P", size=220, fill=(255, 255, 255))
    d.rounded_rectangle([10, 268, 246, 354], radius=8, fill=(16, 176, 58), outline=(170, 250, 195), width=4)
    fit_text(d, (18, 270, 238, 352), "FREI", size=64, fill=(255, 255, 255), stroke=2, stroke_fill=(8, 98, 28))
    d.rounded_rectangle([10, 360, 246, 502], radius=8, fill=(14, 34, 76), outline=(170, 200, 235), width=3)
    fit_text(d, (16, 366, 240, 412), "TIEFGARAGE", size=40, fill=(245, 250, 255))
    fit_text(d, (16, 414, 240, 450), "MARKTPLATZ", size=30, fill=(255, 222, 90))
    d.rounded_rectangle([34, 456, 222, 494], radius=6, fill=(252, 214, 24))
    fit_text(d, (38, 457, 218, 493), "2,0 m", size=34, fill=(14, 14, 14))
    save_jpg(P, "mz_tg_sign_pylon.jpg", 88)


def make_stripes():
    # Reflection chevrons (black / yellow diagonal)
    W = H = 256
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            s = (x + y) % 32
            if s < 16:
                c = (246, 204, 22)
                if s < 3:
                    c = (255, 232, 120)
            else:
                c = (20, 22, 24)
            px[x, y] = c
    save_jpg(im, "mz_tg_chevrons.jpg", 86)

    # Barrier arm red / white stripes
    W, H = 256, 64
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            s = (x + y) % 32
            if s < 16:
                c = (228, 26, 30)
            else:
                c = (246, 246, 244)
            sh = 0.86 + 0.14 * math.sin(math.pi * y / max(1, H - 1))
            px[x, y] = (int(c[0] * sh), int(c[1] * sh), int(c[2] * sh))
    save_jpg(im, "mz_tg_barrier.jpg", 88)

    # Yellow / black hazard
    W = H = 128
    im = Image.new("RGB", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            s = (x - y) % 24
            c = (248, 206, 20) if s < 12 else (18, 18, 20)
            px[x, y] = c
    save_jpg(im, "mz_hazard.jpg", 86)


def make_tg_ramp_floor():
    W = H = 512
    rng = random.Random(4101)
    arr = np.zeros((H, W, 3), dtype=np.float32)
    base = np.array([64.0, 65.0, 67.0], dtype=np.float32)
    noise = np.random.RandomState(4101).normal(0, 7.0, (H, W, 1))
    arr[:] = base + noise
    # tire wear lanes (horizontal bands because V spans across ramp width)
    ys = np.arange(H)[:, None].astype(np.float32)
    for cy in (int(H * 0.36), int(H * 0.64)):
        band = np.exp(-((ys - cy) / 26.0) ** 2)
        arr = arr * (1.0 - 0.16 * band[..., None]) + np.array([86, 87, 89], dtype=np.float32) * (0.16 * band[..., None])
    # subtle longitudinal joints along U (vertical lines)
    for jx in (127, 255, 383):
        arr[:, jx:jx + 2, :] *= 0.62
    # yellow side edge guide lines at bottom / top (V edges)
    arr[H - 26:H - 12, :, :] = np.array([238, 198, 30], dtype=np.float32)
    arr[12:26, :, :] = np.array([238, 198, 30], dtype=np.float32)
    # white inner edge dashes
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    save_jpg(im, "mz_tg_ramp_floor.jpg", 84)


def make_tg_floor_stalls():
    W, H = 1024, 512
    X0, X1 = 881.9, 904.5
    Z0, Z1 = -52.35, -43.75

    def X(wx):
        return (wx - X0) / (X1 - X0) * W

    def Y(wz):
        return (wz - Z0) / (Z1 - Z0) * H

    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:] = np.array([62.0, 64.0, 68.0], dtype=np.float32)
    noise = np.random.RandomState(5202).normal(0, 6.0, (H, W, 1))
    base += noise
    # subtle epoxy tile grid
    for gx in range(0, W, 114):
        base[:, gx:gx + 1, :] *= 0.80
    for gy in range(0, H, 102):
        base[gy:gy + 1, :, :] *= 0.80
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)

    WCOL = (236, 240, 242)
    YCOL = (238, 200, 34)
    # 7 perpendicular stalls along north wall
    sx0 = 882.40
    bw = 2.36
    nbay = 7
    z_tail = -52.28
    z_head = -47.95
    lw = 5
    for k in range(nbay + 1):
        xx = X(sx0 + k * bw)
        dr.line([(xx, Y(z_tail)), (xx, Y(z_head))], fill=WCOL, width=lw)
    dr.line([(X(sx0), Y(z_head)), (X(sx0 + nbay * bw), Y(z_head))], fill=WCOL, width=lw)
    # bay numbers
    for k in range(nbay):
        cx = X(sx0 + (k + 0.5) * bw)
        cy = Y(-48.55)
        f = fnt(36, True)
        bb = dr.textbbox((0, 0), str(k + 1), font=f)
        dr.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]),
                str(k + 1), font=f, fill=WCOL)
        # small painted number deep in bay
        cy2 = Y(-51.55)
        f2 = fnt(22, True)
        bb2 = dr.textbbox((0, 0), str(k + 1), font=f2)
        dr.text((cx - (bb2[2] - bb2[0]) / 2 - bb2[0], cy2 - (bb2[3] - bb2[1]) / 2 - bb2[1]),
                str(k + 1), font=f2, fill=(205, 212, 218))
    # south pedestrian walkway (green strip along south wall)
    gz0, gz1 = -44.42, -43.85
    dr.rectangle([X(882.2), Y(gz0), X(899.4), Y(gz1)], fill=(36, 108, 64))
    dr.line([(X(882.2), Y(gz0)), (X(899.4), Y(gz0))], fill=WCOL, width=3)
    dr.line([(X(882.2), Y(gz1)), (X(899.4), Y(gz1))], fill=WCOL, width=3)
    for ax in np.arange(884.0, 898.6, 2.4):
        cxa, cya = X(ax), Y((gz0 + gz1) * 0.5)
        dr.polygon([(cxa - 13, cya), (cxa, cya - 7), (cxa + 13, cya), (cxa, cya + 7)], fill=(235, 242, 235))
    # aisle directional arrows (white, pointing west into hall)
    for ax in (888.6, 894.2):
        cxa, cya = X(ax), Y(-45.95)
        dr.polygon([(cxa - 26, cya), (cxa + 6, cya - 13), (cxa + 6, cya - 4),
                    (cxa + 26, cya - 4), (cxa + 26, cya + 4), (cxa + 6, cya + 4),
                    (cxa + 6, cya + 13)], fill=WCOL)
    # ramp-foot center dashed yellow guide from ramp aisle into hall
    for dx in np.arange(899.0, 903.6, 1.0):
        dr.line([(X(dx), Y(-46.5)), (X(dx + 0.5), Y(-46.5))], fill=YCOL, width=4)
    # clearance hatched box near ramp foot east side (keep free)
    hx0, hx1, hz0, hz1 = 900.1, 903.9, -48.6, -47.3
    dr.line([(X(hx0), Y(hz0)), (X(hx1), Y(hz0)), (X(hx1), Y(hz1)), (X(hx0), Y(hz1)), (X(hx0), Y(hz0))],
            fill=YCOL, width=3)
    # small green pedestrian exit arrow on west wall bottom
    fit_text(dr, (X(882.3), Y(-44.30), X(883.6), Y(-43.9)), "EXIT", size=14, fill=(240, 246, 240))
    # Painted hall label near aisle west
    fit_text(dr, (X(883.4), Y(-47.6), X(888.0), Y(-46.9)), "TIEFGARAGE", size=22, fill=(210, 214, 218))
    save_jpg(im, "mz_tg_floor_stalls.jpg", 84)


def make_tg_atlases():
    # Column numbers 1..8 atlas 512x256 (4x2 cells of 128)
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (16, 24, 36))
    dr = ImageDraw.Draw(im)
    for k in range(8):
        col = k % 4
        row = k // 4
        x0, y0 = col * 128, row * 128
        dr.rounded_rectangle([x0 + 5, y0 + 5, x0 + 123, y0 + 123], radius=12,
                             fill=(12, 72, 186), outline=(242, 248, 255), width=5)
        fit_text(dr, (x0 + 8, y0 + 6, x0 + 120, y0 + 122), str(k + 1), size=92, fill=(255, 255, 255))
    save_jpg(im, "mz_tg_numbers_atlas.jpg", 90)

    # Exit overhead sign AUSFAHRT >>>
    im = Image.new("RGB", (256, 64), (8, 96, 48))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, 253, 61], outline=(238, 248, 240), width=3)
    fit_text(dr, (10, 4, 186, 60), "AUSFAHRT", size=40, fill=(248, 252, 248), align="left")
    for k in range(3):
        xx = 190 + k * 20
        dr.polygon([(xx, 18), (xx + 12, 32), (xx, 46), (xx + 4, 46), (xx + 16, 32), (xx + 4, 18)],
                   fill=(248, 252, 248))
    save_jpg(im, "mz_tg_exit_sign.jpg", 90)


def make_shop_signs():
    W, H = 1024, 320
    im = Image.new("RGB", (W, H), (20, 20, 24))
    dr = ImageDraw.Draw(im)
    rows = 5
    rh = H // rows  # 64

    def row(y0):
        return (0, y0, W, y0 + rh)

    # 0: Bakery
    y0 = 0
    dr.rectangle(row(y0), fill=(74, 42, 20))
    dr.rectangle([0, y0 + 3, W, y0 + 8], fill=(212, 164, 84))
    dr.rectangle([0, y0 + rh - 8, W, y0 + rh - 3], fill=(212, 164, 84))
    fit_text(dr, (18, y0 + 8, W - 18, y0 + rh - 8), "BAECKEREI & KONDITOREI", size=52, fill=(255, 238, 204))
    # 1: Pharmacy
    y0 = rh
    dr.rectangle(row(y0), fill=(250, 250, 248))
    dr.rectangle([0, y0, W, y0 + 5], fill=(196, 24, 30))
    dr.rectangle([0, y0 + rh - 5, W, y0 + rh], fill=(196, 24, 30))
    dr.rounded_rectangle([16, y0 + 9, 66, y0 + 55], radius=8, fill=(200, 24, 30))
    fit_text(dr, (18, y0 + 8, 64, y0 + 56), "A", size=40, fill=(255, 255, 255))
    # green cross
    gx, gy = W - 46, y0 + 32
    dr.rectangle([gx - 16, gy - 5, gx + 16, gy + 5], fill=(0, 140, 62))
    dr.rectangle([gx - 5, gy - 16, gx + 5, gy + 16], fill=(0, 140, 62))
    fit_text(dr, (76, y0 + 7, W - 72, y0 + rh - 7), "APOTHEKE", size=52, fill=(26, 42, 92))
    # 2: E-Center Markt
    y0 = 2 * rh
    dr.rectangle(row(y0), fill=(250, 250, 246))
    dr.rectangle([0, y0, 14, y0 + rh], fill=(0, 138, 62))
    dr.rectangle([W - 14, y0, W, y0 + rh], fill=(210, 24, 28))
    dr.rectangle([0, y0, W, y0 + 4], fill=(210, 24, 28))
    dr.rectangle([0, y0 + rh - 4, W, y0 + rh], fill=(210, 24, 28))
    fit_text(dr, (24, y0 + 6, 540, y0 + rh - 6), "E-CENTER", size=54, fill=(208, 22, 26), align="left")
    fit_text(dr, (520, y0 + 6, W - 24, y0 + rh - 6), "MARKT", size=54, fill=(0, 128, 58), align="right")
    # 3: Herkules-Passage / City-Center
    y0 = 3 * rh
    dr.rectangle(row(y0), fill=(18, 32, 64))
    dr.rectangle([0, y0 + 3, W, y0 + 9], fill=(218, 176, 76))
    dr.rectangle([0, y0 + rh - 9, W, y0 + rh - 3], fill=(218, 176, 76))
    fit_text(dr, (16, y0 + 8, W - 16, y0 + rh - 8), "HERKULES-PASSAGE  |  CITY-CENTER", size=46, fill=(248, 234, 190))
    # 4: Cafe / Presse
    y0 = 4 * rh
    dr.rectangle(row(y0), fill=(22, 58, 38))
    dr.rectangle([0, y0 + 4, W, y0 + 8], fill=(226, 194, 120))
    dr.rectangle([0, y0 + rh - 8, W, y0 + rh - 4], fill=(226, 194, 120))
    fit_text(dr, (16, y0 + 6, W - 16, y0 + rh - 6), "CAFE  |  PRESSE  |  ZEITSCHRIFTEN", size=46, fill=(250, 240, 212))
    save_jpg(im, "mz_shop_signs.jpg", 90)


def draw_bread(dr, cx, cy, rx, ry, tone=0):
    cols = [(196, 132, 52), (168, 104, 38), (224, 172, 88), (146, 86, 32)]
    c = cols[tone % len(cols)]
    dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=c, outline=(110, 64, 24), width=1)
    dr.arc([cx - rx * 0.7, cy - ry * 0.6, cx + rx * 0.7, cy + ry * 0.6], 180, 340, fill=(244, 206, 130), width=2)


def make_bakery_int():
    W, H = 640, 480
    rng = random.Random(6101)
    im = Image.new("RGB", (W, H), (242, 226, 194))
    dr = ImageDraw.Draw(im)
    # ceiling band + warm pendant lamps
    dr.rectangle([0, 0, W, 66], fill=(250, 240, 218))
    for lx in (96, 226, 356, 486, 590):
        dr.line([(lx, 0), (lx, 22)], fill=(60, 48, 36), width=3)
        dr.ellipse([lx - 22, 20, lx + 22, 44], fill=(255, 232, 150), outline=(150, 110, 40), width=2)
        dr.ellipse([lx - 30, 30, lx + 30, 64], fill=(255, 244, 206))
    # wood header sign
    dr.rectangle([170, 62, 470, 108], fill=(104, 62, 28), outline=(216, 170, 92), width=3)
    fit_text(dr, (176, 66, 464, 104), "BAECKEREI  KONDITOREI", size=30, fill=(255, 236, 198))
    # tiled backsplash
    dr.rectangle([0, 108, W, 340], fill=(226, 208, 172))
    for gx in range(0, W, 40):
        dr.line([(gx, 108), (gx, 340)], fill=(208, 190, 154), width=1)
    for gy in range(108, 340, 32):
        dr.line([(0, gy), (W, gy)], fill=(208, 190, 154), width=1)
    # shelving racks with bread
    for sy in (150, 222, 294):
        dr.rectangle([24, sy + 36, 420, sy + 46], fill=(118, 72, 34), outline=(80, 46, 20), width=2)
        x = 38
        while x < 400:
            r = rng.randint(14, 26)
            draw_bread(dr, x + r, sy + 36 - r * 0.8, r, r * 0.72, rng.randint(0, 3))
            x += r * 2 + rng.randint(6, 22)
            if rng.random() < 0.35:
                # pretzel ring
                dr.ellipse([x - 12, sy + 4, x + 12, sy + 28], outline=(166, 104, 36), width=5)
                x += 34
    # chalkboard left bottom
    dr.rectangle([24, 342, 250, 462], fill=(34, 38, 32), outline=(126, 80, 40), width=5)
    fit_text(dr, (36, 348, 238, 384), "TAGESFRISCH", size=26, fill=(246, 232, 190))
    for i, t in enumerate(["BREZEL", "BROETCHEN", "KAFFEE & KUCHEN"]):
        fit_text(dr, (40, 392 + i * 22, 234, 412 + i * 22), t, size=18, fill=(226, 214, 176), bold=False)
    # right side: coffee machine + cups + pastry case
    dr.rounded_rectangle([440, 150, 540, 286], radius=10, fill=(156, 160, 166), outline=(84, 88, 94), width=3)
    dr.rectangle([456, 170, 524, 200], fill=(44, 52, 60))
    dr.rectangle([466, 220, 514, 252], fill=(224, 224, 220))
    dr.ellipse([480, 238, 500, 258], fill=(86, 50, 24))
    for k in range(4):
        dr.rectangle([550 + k * 20, 244 - k * 4, 566 + k * 22, 286], fill=(244, 246, 248), outline=(170, 176, 184), width=1)
    dr.rectangle([440, 292, 620, 460], fill=(140, 90, 44), outline=(90, 56, 24), width=4)
    dr.rectangle([448, 300, 612, 388], fill=(214, 236, 242), outline=(240, 250, 252), width=3)
    for row in range(2):
        for k in range(5):
            px = 464 + k * 29
            py = 330 + row * 36
            c = rng.choice([(240, 200, 120), (220, 138, 152), (150, 92, 44), (246, 230, 190)])
            dr.rounded_rectangle([px, py - 10, px + 22, py + 10], radius=4, fill=c, outline=(120, 90, 60), width=1)
    dr.rectangle([448, 398, 612, 448], fill=(112, 68, 30))
    fit_text(dr, (452, 400, 608, 446), "FRISCH GEBACKEN", size=20, fill=(250, 228, 186))
    # glass highlight diagonals
    for off in (-120, 10, 140):
        dr.line([(300 + off, 300), (360 + off, 460)], fill=(250, 252, 252), width=2)
    save_jpg(im.filter(ImageFilter.SMOOTH), "mz_shop_bakery_int.jpg", 84)


def make_pharmacy_int():
    W, H = 640, 480
    rng = random.Random(6202)
    im = Image.new("RGB", (W, H), (230, 238, 244))
    dr = ImageDraw.Draw(im)
    # ceiling bright light panels
    dr.rectangle([0, 0, W, 56], fill=(246, 250, 252))
    for lx in range(34, W, 110):
        dr.rounded_rectangle([lx, 14, lx + 78, 34], radius=6, fill=(255, 255, 255), outline=(206, 222, 232), width=2)
        dr.rounded_rectangle([lx + 4, 18, lx + 74, 30], radius=4, fill=(236, 250, 255))
    # header band
    dr.rectangle([0, 56, W, 110], fill=(250, 250, 250))
    dr.rectangle([0, 108, W, 114], fill=(198, 26, 34))
    # red A badge + green cross
    dr.rounded_rectangle([26, 64, 92, 102], radius=8, fill=(200, 24, 30))
    fit_text(dr, (28, 64, 90, 102), "A", size=34, fill=(255, 255, 255))
    fit_text(dr, (108, 60, 450, 106), "APOTHEKE", size=44, fill=(22, 48, 108), align="left")
    gx, gy = 568, 84
    dr.rectangle([gx - 24, gy - 8, gx + 24, gy + 8], fill=(0, 146, 64))
    dr.rectangle([gx - 8, gy - 24, gx + 8, gy + 24], fill=(0, 146, 64))
    # wall shelving with medicine packs
    dr.rectangle([20, 122, W - 20, 356], fill=(244, 247, 250), outline=(176, 190, 200), width=3)
    for sy in (162, 228, 294, 350):
        dr.rectangle([24, sy, W - 24, sy + 6], fill=(196, 206, 214))
    cols = [(214, 40, 44), (24, 96, 184), (20, 150, 74), (236, 178, 28),
            (246, 246, 240), (126, 54, 154), (232, 112, 36), (56, 162, 196)]
    for row in range(3):
        ybase = 130 + row * 66
        x = 30
        while x < W - 54:
            bw = rng.randint(14, 26)
            bh = rng.randint(26, 44)
            c = rng.choice(cols)
            dr.rectangle([x, ybase + (48 - bh), x + bw, ybase + 48], fill=c, outline=(190, 196, 200), width=1)
            if bw > 18 and rng.random() < 0.6:
                dr.rectangle([x + 3, ybase + (48 - bh) + 6, x + bw - 3, ybase + (48 - bh) + 12], fill=(250, 250, 246))
            x += bw + rng.randint(3, 9)
    # left service counter + register
    dr.rectangle([20, 356, 290, 470], fill=(236, 240, 244), outline=(160, 172, 182), width=3)
    dr.rectangle([20, 356, 290, 378], fill=(206, 214, 222))
    dr.rounded_rectangle([170, 386, 232, 432], radius=6, fill=(48, 56, 66))
    dr.rectangle([180, 394, 222, 416], fill=(150, 226, 244))
    dr.rectangle([194, 432, 208, 452], fill=(70, 78, 88))
    # shelves/cabinet right with green cross light
    dr.rectangle([318, 356, 620, 470], fill=(248, 250, 252), outline=(176, 188, 198), width=3)
    for k in range(3):
        dr.rectangle([336 + k * 94, 376, 414 + k * 94, 456], fill=(226, 236, 244), outline=(170, 184, 196), width=2)
        for j in range(2):
            dr.rectangle([346 + k * 94, 390 + j * 32, 404 + k * 94, 412 + j * 32],
                         fill=rng.choice(cols), outline=(200, 204, 208), width=1)
    # green cross glow on right wall
    dr.rounded_rectangle([540, 130, 606, 196], radius=8, fill=(16, 142, 68))
    dr.rectangle([548, 158, 598, 168], fill=(236, 255, 240))
    dr.rectangle([568, 138, 578, 188], fill=(236, 255, 240))
    # floor reflection strip
    dr.rectangle([0, 470, W, H], fill=(186, 196, 204))
    save_jpg(im.filter(ImageFilter.SMOOTH), "mz_shop_pharmacy_int.jpg", 84)


def make_supermarket_int():
    W, H = 640, 480
    rng = random.Random(6303)
    im = Image.new("RGB", (W, H), (244, 246, 244))
    dr = ImageDraw.Draw(im)
    # ceiling + bright light strips
    dr.rectangle([0, 0, W, 58], fill=(250, 250, 250))
    for lx in range(18, W, 92):
        dr.rounded_rectangle([lx, 14, lx + 66, 34], radius=5, fill=(255, 255, 250), outline=(214, 220, 218), width=2)
    # top banner E-CENTER
    dr.rectangle([0, 58, W, 124], fill=(252, 252, 248))
    dr.rectangle([0, 58, 18, 124], fill=(0, 138, 62))
    dr.rectangle([W - 18, 58, W, 124], fill=(210, 24, 28))
    fit_text(dr, (28, 62, 330, 120), "E-CENTER", size=48, fill=(208, 22, 26), align="left")
    fit_text(dr, (320, 62, W - 28, 120), "MARKT", size=48, fill=(0, 128, 58), align="right")
    # produce racks left
    dr.rectangle([14, 132, 190, 350], fill=(224, 228, 222), outline=(168, 176, 168), width=3)
    for sy in (196, 262, 328):
        dr.rectangle([18, sy, 186, sy + 8], fill=(130, 140, 128))
        for k in range(8):
            px = 32 + k * 20
            c = rng.choice([(206, 34, 30), (240, 152, 28), (98, 168, 44), (244, 214, 36), (120, 176, 72)])
            dr.ellipse([px - 8, sy - 18, px + 8, sy - 2], fill=c, outline=(90, 110, 60), width=1)
    # checkout lanes (perspective boxes 1..4)
    lane_x = [214, 312, 410, 508]
    for i, lx in enumerate(lane_x):
        # lane header
        dr.rounded_rectangle([lx, 136, lx + 88, 168], radius=6,
                             fill=(198, 26, 30) if i % 2 == 0 else (10, 96, 178))
        fit_text(dr, (lx + 2, 138, lx + 86, 166), "KASSE %d" % (i + 1), size=20, fill=(255, 255, 255))
        # counter + conveyor belt
        dr.rectangle([lx + 4, 222, lx + 84, 268], fill=(176, 182, 188), outline=(110, 116, 122), width=2)
        dr.rectangle([lx + 10, 232, lx + 70, 250], fill=(48, 50, 54))
        for k in range(4):
            dr.line([(lx + 14 + k * 14, 232), (lx + 14 + k * 14, 250)], fill=(88, 92, 98), width=1)
        # screen / scanner
        dr.rounded_rectangle([lx + 60, 182, lx + 84, 220], radius=4, fill=(40, 48, 58))
        dr.rectangle([lx + 64, 188, lx + 80, 208], fill=(144, 232, 244))
        dr.rectangle([lx + 32, 268, lx + 44, 330], fill=(150, 156, 162))
        dr.rectangle([lx + 4, 330, lx + 84, 366], fill=(224, 228, 230), outline=(150, 156, 160), width=2)
        # small groceries on belt
        for j in range(3):
            dr.rounded_rectangle([lx + 16 + j * 16, 228, lx + 28 + j * 16, 248], radius=3,
                                 fill=rng.choice([(214, 44, 44), (244, 200, 50), (48, 150, 86), (236, 238, 240)]))
    # promo posters right/top
    dr.rounded_rectangle([474, 174, 626, 210], radius=4, fill=(252, 214, 28), outline=(206, 26, 30), width=3)
    fit_text(dr, (480, 176, 620, 208), "ANGEBOT DES TAGES", size=20, fill=(190, 22, 26))
    # shelving lower band + floor
    dr.rectangle([14, 372, W - 14, 440], fill=(228, 232, 230), outline=(168, 176, 172), width=3)
    x = 26
    while x < W - 48:
        bw = rng.randint(16, 30)
        c = rng.choice([(210, 40, 44), (24, 98, 184), (24, 146, 72), (244, 186, 36), (244, 244, 238), (230, 124, 36)])
        dr.rectangle([x, 384 + rng.randint(0, 10), x + bw, 436], fill=c, outline=(180, 184, 186), width=1)
        x += bw + rng.randint(4, 14)
    dr.rectangle([0, 444, W, H], fill=(188, 194, 196))
    for gx in range(0, W, 48):
        dr.line([(gx, 444), (gx, H)], fill=(170, 176, 178), width=1)
    save_jpg(im.filter(ImageFilter.SMOOTH), "mz_shop_supermarket_int.jpg", 84)


def make_lobby_int():
    W, H = 640, 480
    rng = random.Random(6404)
    im = Image.new("RGB", (W, H), (232, 214, 186))
    dr = ImageDraw.Draw(im)
    # warm ceiling with downlights receding to vanishing point
    dr.polygon([(0, 0), (W, 0), (430, 120), (210, 120)], fill=(246, 234, 208))
    for k in range(4):
        y = 18 + k * 26
        xl = 250 - k * 26
        xr = 390 + k * 26
        for cx in (xl + 40, (xl + xr) // 2, xr - 40):
            dr.ellipse([cx - 12 + k * 2, y - 4, cx + 12 - k * 2, y + 6], fill=(255, 242, 190))
    # side shop windows perspective
    dr.polygon([(0, 70), (210, 130), (210, 380), (0, 440)], fill=(196, 158, 116))
    dr.polygon([(W, 70), (430, 130), (430, 380), (W, 440)], fill=(196, 158, 116))
    # left window displays
    for i in range(3):
        xa = 14 + i * 60
        dr.polygon([(xa, 120 + i * 12), (xa + 52, 132 + i * 10), (xa + 52, 356 + i * 8), (xa, 372 + i * 12)],
                   fill=(64, 54, 48), outline=(232, 206, 156), width=3)
        for j in range(3):
            c = rng.choice([(216, 58, 52), (244, 196, 56), (86, 162, 196), (240, 238, 230), (96, 168, 96)])
            dr.rectangle([xa + 10 + (j % 2) * 20, 190 + i * 14 + j * 44, xa + 26 + (j % 2) * 20, 220 + i * 14 + j * 44], fill=c)
    # right window displays
    for i in range(3):
        xb = W - 14 - i * 60
        dr.polygon([(xb, 120 + i * 12), (xb - 52, 132 + i * 10), (xb - 52, 356 + i * 8), (xb, 372 + i * 12)],
                   fill=(64, 54, 48), outline=(232, 206, 156), width=3)
        for j in range(3):
            c = rng.choice([(236, 90, 130), (244, 216, 120), (110, 180, 210), (250, 246, 240), (100, 170, 100)])
            dr.rectangle([xb - 30 - (j % 2) * 18, 190 + i * 14 + j * 44, xb - 14 - (j % 2) * 18, 220 + i * 14 + j * 44], fill=c)
    # back corridor with escalator/stairs
    dr.rectangle([210, 120, 430, 380], fill=(244, 228, 198))
    dr.rectangle([250, 200, 390, 380], fill=(54, 42, 36), outline=(214, 178, 112), width=5)
    # staircase / escalator diagonal
    dr.polygon([(272, 360), (368, 236), (388, 250), (292, 374)], fill=(150, 156, 164), outline=(90, 96, 104))
    dr.line([(258, 352), (360, 222)], fill=(238, 226, 200), width=6)
    # terrazzo floor
    dr.polygon([(0, 440), (210, 380), (430, 380), (W, 440), (W, H), (0, H)], fill=(208, 196, 176))
    for k in range(8):
        dr.line([(210 + (430 - 210) * k / 8, 380), (k * W / 8 - 40, H)], fill=(186, 174, 156), width=2)
    # top fascia sign
    dr.rectangle([150, 34, 490, 112], fill=(18, 34, 68), outline=(218, 178, 80), width=4)
    fit_text(dr, (160, 40, 480, 78), "HERKULES-PASSAGE", size=32, fill=(252, 236, 190))
    fit_text(dr, (160, 76, 480, 106), "CITY-CENTER BAUNATAL", size=24, fill=(232, 226, 212))
    # potted green shrubs at sides
    for px in (196, 444):
        dr.rounded_rectangle([px - 18, 344, px + 18, 392], radius=4, fill=(126, 96, 70))
        for k in range(7):
            cx = px + rng.randint(-20, 20)
            cy = 334 + rng.randint(-22, 8)
            dr.ellipse([cx - 16, cy - 14, cx + 16, cy + 14], fill=(42, 118, 54))
    save_jpg(im.filter(ImageFilter.SMOOTH), "mz_shop_lobby_int.jpg", 84)


def make_cafe_int():
    W, H = 512, 384
    rng = random.Random(6505)
    im = Image.new("RGB", (W, H), (236, 222, 196))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 52], fill=(248, 240, 218))
    for lx in (84, 210, 336, 450):
        dr.line([(lx, 0), (lx, 20)], fill=(56, 44, 32), width=3)
        dr.ellipse([lx - 20, 18, lx + 20, 40], fill=(255, 230, 146), outline=(140, 100, 36), width=2)
        dr.ellipse([lx - 28, 28, lx + 28, 60], fill=(255, 242, 202))
    # upper wall wood slats
    for gx in range(0, W, 26):
        dr.rectangle([gx, 52, gx + 14, 300], fill=(128, 82, 44))
        dr.rectangle([gx + 14, 52, gx + 26, 300], fill=(108, 68, 36))
    # chalkboard menu
    dr.rectangle([26, 72, 206, 226], fill=(30, 40, 34), outline=(98, 62, 32), width=5)
    fit_text(dr, (36, 80, 196, 114), "CAFE  PRESSE", size=26, fill=(250, 236, 196))
    for i, t in enumerate(["ESPRESSO", "CAPPUCCINO", "LATTE", "CROISSANT", "BREZEL"]):
        fit_text(dr, (40, 122 + i * 20, 192, 140 + i * 20), t, size=15, fill=(224, 216, 186), bold=False)
    # shelves with cups & pastries
    for sy in (130, 196, 262):
        dr.rectangle([226, sy, 486, sy + 8], fill=(88, 54, 28))
        x = 238
        while x < 466:
            if rng.random() < 0.5:
                dr.rectangle([x, sy - 26, x + 20, sy - 2], fill=(246, 246, 242), outline=(176, 176, 170), width=1)
            else:
                draw_bread(dr, x + 12, sy - 12, 13, 9, rng.randint(0, 3))
            x += rng.randint(30, 46)
    # espresso machine + counter
    dr.rounded_rectangle([250, 282, 380, 384], radius=8, fill=(170, 174, 180), outline=(88, 92, 98), width=3)
    dr.rectangle([270, 300, 360, 330], fill=(46, 54, 62))
    dr.rectangle([286, 342, 310, 360], fill=(90, 54, 28))
    dr.rectangle([322, 342, 346, 360], fill=(90, 54, 28))
    # newspaper rack right
    dr.rectangle([400, 268, 500, 384], fill=(80, 60, 46), outline=(44, 34, 26), width=3)
    for r in range(3):
        for c in range(2):
            dr.rectangle([410 + c * 44, 280 + r * 32, 446 + c * 44, 306 + r * 32],
                         fill=rng.choice([(242, 242, 236), (232, 120, 108), (120, 168, 210), (246, 214, 122)]),
                         outline=(170, 170, 164), width=1)
    # lower counter front
    dr.rectangle([0, 330, 244, 384], fill=(116, 74, 40), outline=(74, 46, 22), width=3)
    dr.rectangle([0, 322, 244, 334], fill=(214, 200, 172))
    save_jpg(im.filter(ImageFilter.SMOOTH), "mz_shop_cafe_int.jpg", 84)


def make_cart_sign():
    W, H = 256, 96
    im = Image.new("RGB", (W, H), (10, 74, 168))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, W - 3, H - 3], outline=(240, 246, 252), width=4)
    fit_text(dr, (8, 6, 188, 56), "EINKAUFSWAGEN", size=30, fill=(255, 255, 255))
    fit_text(dr, (8, 54, 188, 88), "MARKTPLATZ", size=22, fill=(252, 220, 110))
    # cart icon on right
    cx, cy = 214, 48
    dr.line([(cx - 26, cy - 26), (cx - 18, cy - 26), (cx - 10, cy + 10), (cx + 20, cy + 10), (cx + 26, cy - 14), (cx - 16, cy - 14)],
            fill=(250, 252, 255), width=4)
    dr.ellipse([cx - 12, cy + 16, cx - 2, cy + 26], outline=(250, 252, 255), width=3)
    dr.ellipse([cx + 10, cy + 16, cx + 20, cy + 26], outline=(250, 252, 255), width=3)
    save_jpg(im, "mz_cart_sign.jpg", 90)


def make_clock_stele():
    W = H = 512
    im = Image.new("RGB", (W, H), (16, 38, 78))
    dr = ImageDraw.Draw(im)
    # TL: analog clock face (u 0..0.5, v 0.5..1.0)
    dr.rectangle([0, 0, 256, 256], fill=(16, 40, 82))
    cx, cy, r = 128, 128, 108
    dr.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], fill=(32, 58, 104), outline=(210, 214, 220), width=4)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 246), outline=(22, 22, 26), width=8)
    for k in range(60):
        ang = math.radians(k * 6)
        r0 = r - (22 if k % 5 == 0 else 12)
        r1 = r - 6
        dr.line([(cx + r0 * math.sin(ang), cy - r0 * math.cos(ang)),
                 (cx + r1 * math.sin(ang), cy - r1 * math.cos(ang))],
                fill=(22, 22, 26), width=5 if k % 15 == 0 else (3 if k % 5 == 0 else 1))
    # hands 10:09
    for ang_deg, ln, wd in ((304, 58, 8), (54, 82, 5)):
        ang = math.radians(ang_deg)
        dr.line([(cx, cy), (cx + ln * math.sin(ang), cy - ln * math.cos(ang))], fill=(16, 16, 20), width=wd)
    dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(196, 28, 30))
    fit_text(dr, (60, 202, 196, 226), "BAUNATAL", size=15, fill=(30, 34, 40))

    # TR: info panel (u 0.5..1, v 0.5..1)
    dr.rectangle([256, 0, 512, 256], fill=(14, 46, 100))
    dr.rectangle([262, 6, 506, 250], outline=(220, 228, 240), width=4)
    dr.rounded_rectangle([278, 22, 362, 106], radius=10, fill=(0, 82, 210), outline=(240, 248, 255), width=4)
    fit_text(dr, (280, 24, 360, 104), "P", size=68, fill=(255, 255, 255))
    fit_text(dr, (372, 22, 496, 62), "MARKTPLATZ", size=24, fill=(255, 255, 255))
    fit_text(dr, (372, 62, 496, 104), "BAUNATAL", size=30, fill=(255, 222, 100))
    fit_text(dr, (274, 122, 496, 168), "CITY-CENTER", size=34, fill=(255, 255, 255))
    fit_text(dr, (274, 168, 496, 204), "E-CENTER HERKULES", size=24, fill=(210, 228, 250))
    dr.rounded_rectangle([292, 208, 474, 242], radius=6, fill=(24, 186, 74))
    fit_text(dr, (296, 210, 470, 240), "P TIEFGARAGE FREI", size=20, fill=(255, 255, 255))

    # BL: plaza map panel (u 0..0.5, v 0..0.5)
    dr.rectangle([0, 256, 256, 512], fill=(238, 234, 218))
    dr.rectangle([6, 262, 250, 506], outline=(30, 40, 56), width=4)
    fit_text(dr, (10, 266, 246, 292), "MARKTPLATZ PLAN", size=20, fill=(20, 34, 58))
    # buildings blocks
    for bx, by, bw, bh, c in [
        (28, 312, 62, 42, (196, 186, 168)), (100, 304, 82, 36, (186, 176, 158)),
        (166, 356, 58, 54, (176, 198, 176)), (28, 376, 54, 62, (186, 178, 162)),
        (92, 388, 68, 74, (170, 164, 150)), (196, 424, 34, 50, (196, 186, 168)),
    ]:
        dr.rectangle([bx, by, bx + bw, by + bh], fill=c, outline=(110, 108, 100), width=2)
    # tiefgarage blue box
    dr.rectangle([128, 428, 190, 474], fill=(16, 90, 186), outline=(8, 40, 96), width=3)
    fit_text(dr, (130, 430, 188, 472), "P", size=38, fill=(255, 255, 255))
    # streets
    dr.line([(16, 358), (240, 358)], fill=(210, 206, 196), width=8)
    dr.line([(78, 298), (78, 498)], fill=(210, 206, 196), width=7)
    dr.line([(16, 398), (240, 398)], fill=(222, 218, 208), width=6)
    # red standort dot
    dr.ellipse([146, 380, 166, 400], fill=(208, 30, 30), outline=(255, 255, 255), width=2)
    fit_text(dr, (112, 468, 204, 494), "STANDORT", size=13, fill=(180, 24, 24))

    # BR: tiefgarage panel (u 0.5..1, v 0..0.5)
    dr.rectangle([256, 256, 512, 512], fill=(14, 42, 88))
    dr.rectangle([262, 262, 506, 506], outline=(220, 228, 240), width=4)
    dr.rounded_rectangle([278, 276, 330, 328], radius=8, fill=(0, 82, 210), outline=(240, 248, 255), width=3)
    fit_text(dr, (280, 278, 328, 326), "P", size=40, fill=(255, 255, 255))
    fit_text(dr, (338, 276, 498, 304), "TIEFGARAGE", size=23, fill=(255, 255, 255))
    fit_text(dr, (338, 304, 498, 330), "MARKTPLATZ", size=19, fill=(255, 222, 100))
    dr.rounded_rectangle([278, 338, 490, 378], radius=6, fill=(18, 180, 64), outline=(170, 250, 190), width=2)
    fit_text(dr, (282, 340, 486, 376), "FREI", size=32, fill=(255, 255, 255))
    dr.rounded_rectangle([278, 388, 490, 420], radius=6, fill=(252, 214, 24))
    fit_text(dr, (282, 390, 486, 418), "MAX. 2,0 m HOEHE", size=18, fill=(16, 16, 18))
    for i, t in enumerate(["MO - SA   06:00 - 24:00", "SO / FEIERTAG  GESCHLOSSEN", "E-CENTER / CITY-CENTER"]):
        fit_text(dr, (278, 430 + i * 22, 496, 448 + i * 22), t, size=15, fill=(212, 226, 246), bold=False)
    save_jpg(im, "mz_clock_stele.jpg", 88)


def make_shrub():
    W = H = 256
    rng = random.Random(9101)
    im = Image.new("RGB", (W, H), (34, 84, 38))
    dr = ImageDraw.Draw(im)
    for _ in range(2600):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        r = rng.randint(3, 7)
        g = rng.randint(72, 138)
        c = (rng.randint(16, 46), g, rng.randint(24, 52))
        dr.ellipse([x - r, y - r, x + r, y + r], fill=c)
    for _ in range(90):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, H - 1)
        r = rng.randint(2, 4)
        c = rng.choice([(226, 78, 86), (242, 202, 222), (250, 246, 232), (246, 212, 72)])
        dr.ellipse([x - r, y - r, x + r, y + r], fill=c)
    im = im.filter(ImageFilter.SMOOTH)
    save_jpg(im, "mz_shrub_top.jpg", 82)


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    copy_reused()
    make_tg_sign_frei()
    make_stripes()
    make_tg_ramp_floor()
    make_tg_floor_stalls()
    make_tg_atlases()
    make_shop_signs()
    make_bakery_int()
    make_pharmacy_int()
    make_supermarket_int()
    make_lobby_int()
    make_cafe_int()
    make_cart_sign()
    make_clock_stele()
    make_shrub()
    total = 0
    for fn in sorted(os.listdir(TEX_DIR)):
        p = os.path.join(TEX_DIR, fn)
        if os.path.isfile(p):
            sz = os.path.getsize(p)
            total += sz
            raw = open(p, "rb").read()
            if raw[:2] == b"\xff\xd8":
                assert b"\xff\xc2" not in raw, f"SOF2 in {fn}"
            print(f"  {fn:32s} {sz/1024.0:7.1f} KB")
    print(f"TOTAL textures: {total/1048576.0:.3f} MiB")


if __name__ == "__main__":
    main()
