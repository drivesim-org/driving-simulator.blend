#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photorealistic PBR texture & German StVO sign atlas generator for Baunatal Z6
(Rudolf-Diesel-Strasse Corridor, Gethsemane Kirche, Lindenhof & THA #51-59).

All textures are strictly baseline JPEG (progressive=False, 0 SOF2) or baseline PNG
(0 WebP, 0 Cyrillic). Compact sizes keep every Z6 GLB cleanly <= 3.45 MiB.
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 4x4 grid UVs (OpenGL/glTF v=0 bottom, v=1 top)
Z6_SIGN_UVS = {
    # Row 0 (top, v=0.75..1.00)
    "andreaskreuz":  (0.010, 0.760, 0.240, 0.990),
    "z222_right":    (0.260, 0.760, 0.490, 0.990),
    "z274_30":       (0.510, 0.760, 0.740, 0.990),
    "z240_rad_fuss": (0.760, 0.760, 0.990, 0.990),
    # Row 1 (v=0.50..0.75)
    "zone30":        (0.010, 0.510, 0.240, 0.740),
    "z325_spielstr": (0.260, 0.510, 0.740, 0.740),  # wide 2-cell blue shared-zone sign
    "z314_p":        (0.760, 0.510, 0.990, 0.740),
    # Row 2 (v=0.25..0.50): 2 wide street plates (top half) + 2 wide street plates (bot half)
    "rd_plate":      (0.010, 0.382, 0.490, 0.492),
    "tha_plate":     (0.510, 0.382, 0.990, 0.492),
    "gha_plate":     (0.010, 0.258, 0.490, 0.368),
    "lh_plate":      (0.510, 0.258, 0.990, 0.368),
    # Row 3 (bottom, v=0.00..0.25): barrier stripes + yellow Bue plate + church cross + sub-plates
    "barrier_stripe": (0.010, 0.020, 0.390, 0.230),
    "z274_arrow_r":   (0.402, 0.132, 0.545, 0.232),
    "santorini_sign": (0.402, 0.012, 0.545, 0.122),
    "bue_yellow":     (0.555, 0.020, 0.745, 0.230),
    "church_cross":   (0.760, 0.020, 0.990, 0.230),
}


def _load_font(size, bold=True):
    cands = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _save_jpeg(im, path, quality=85):
    im.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True, progressive=False)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 progressive JPEG in {path}"


def generate_all_textures():
    paths = {}
    rng_np = np.random.default_rng(202606)
    rng = random.Random(202606)

    # 1. Neutral Hessian mineral stucco (Reibeputz, 512x512 baseline JPEG)
    p = os.path.join(TEX_DIR, "z6_stucco_base.jpg")
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]
    grain = (
        rng_np.normal(0.0, 4.8, (N, N))
        + 3.5 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 2.5 * np.sin((xx + yy * 0.65) * 2 * math.pi / 64.0)
    )
    arr = np.zeros((N, N, 3), dtype=np.float32)
    arr[:, :, 0] = 232.0 + grain
    arr[:, :, 1] = 230.0 + grain * 0.98
    arr[:, :, 2] = 224.0 + grain * 0.95
    _save_jpeg(Image.fromarray(np.clip(arr, 185, 252).astype(np.uint8)), p, 85)
    paths["stucco_base"] = p

    # 2. Warm buff weathered ashlar sandstone blocks (Gethsemane deeply recessed Werkstein arcade!)
    p = os.path.join(TEX_DIR, "z6_church_stone_bands.jpg")
    im = Image.new("RGB", (512, 512), (138, 130, 114))
    d = ImageDraw.Draw(im)
    bh, bw = 20, 64
    for r in range(512 // bh + 1):
        off = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw + 2):
            x, y = c * bw + off, r * bh
            vr, vg, vb = rng.randint(-14, 14), rng.randint(-12, 12), rng.randint(-10, 10)
            col = (min(224, max(138, 182 + vr)), min(212, max(126, 170 + vg)), min(190, max(104, 148 + vb)))
            d.rectangle([x, y, x + bw - 1, y + bh - 1], fill=col)
            d.rectangle([x + 2, y + 2, x + bw - 3, y + 3], fill=(min(236, col[0] + 18), min(226, col[1] + 16), min(206, col[2] + 14)))
    s_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.2, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(s_arr, 88, 238).astype(np.uint8)), p, 86)
    paths["church_stone"] = p

    # 2B. Warm creamy-white subtly weathered historic church plaster (Reibeputz, never sterile white!)
    p = os.path.join(TEX_DIR, "z6_church_plaster.jpg")
    N_p = 512
    py_g, px_g = np.mgrid[0:N_p, 0:N_p]
    mottle = (
        4.2 * np.sin(px_g * 2 * math.pi / 170.0) * np.cos(py_g * 2 * math.pi / 130.0)
        + 3.0 * np.sin((px_g * 0.7 - py_g * 0.9) * 2 * math.pi / 96.0)
        + rng_np.normal(0.0, 4.4, (N_p, N_p))
    )
    cp = np.zeros((N_p, N_p, 3), dtype=np.float32)
    cp[:, :, 0] = 223.0 + mottle
    cp[:, :, 1] = 216.0 + mottle * 0.97
    cp[:, :, 2] = 200.0 + mottle * 0.93
    # Subtle grey-brown vertical rain-streak / mortar grit streaks
    streak = rng_np.normal(0.0, 1.0, (N_p, 1)) * 3.6 * np.sin(px_g * 2 * math.pi / 43.0 + 0.7)
    cp -= streak[:, :, None] * 0.5
    _save_jpeg(Image.fromarray(np.clip(cp, 162, 242).astype(np.uint8)), p, 86)
    paths["church_plaster"] = p

    # 2C. Warm subtly patterned stained-glass sanctuary window texture (muted amber/sage/slate glass + subtle leadlines)
    p = os.path.join(TEX_DIR, "z6_church_stained_glass.jpg")
    Wg = 384
    im_sg = Image.new("RGB", (Wg, Wg), (46, 54, 62))
    dsg = ImageDraw.Draw(im_sg)
    # Subtle vertical diamond / lozenge ornamental leaded pattern in warm muted tones (amber, olive-gold, slate blue, cream)
    pane_w, pane_h = 32, 48
    palette = [
        (76, 92, 108), (96, 108, 122), (54, 70, 86), (112, 98, 68),
        (132, 114, 72), (94, 108, 74), (144, 126, 82), (70, 86, 98),
        (118, 96, 64), (82, 100, 86), (102, 116, 98), (68, 84, 104),
    ]
    for r in range(Wg // pane_h + 1):
        off = (pane_w // 2) if (r % 2 == 1) else 0
        for c in range(-1, Wg // pane_w + 2):
            x0, y0 = c * pane_w + off, r * pane_h
            base = palette[(r * 5 + c * 3 + rng.randint(0, 2)) % len(palette)]
            v = rng.randint(-12, 14)
            col = tuple(max(28, min(205, int(ch + v))) for ch in base)
            dsg.rectangle([x0, y0, x0 + pane_w - 1, y0 + pane_h - 1], fill=col)
            # Subtle warm center medallion highlight inside lozenge
            cx_m, cy_m = x0 + pane_w // 2, y0 + pane_h // 2
            dsg.ellipse([cx_m - 8, cy_m - 11, cx_m + 8, cy_m + 11], fill=tuple(min(220, ch + 26) for ch in col))
            # Lead came border (dark bronze-grey)
            dsg.rectangle([x0, y0, x0 + pane_w - 1, y0 + pane_h - 1], outline=(26, 28, 32), width=2)
    # Soft vertical soft ambient gradient (darker toward top interior, slightly warmer glow low-mid)
    sg_arr = np.array(im_sg, dtype=np.float32)
    gy_g = np.linspace(0.72, 1.08, Wg).reshape(Wg, 1, 1)
    sg_arr = sg_arr * gy_g + rng_np.normal(0.0, 4.0, (Wg, Wg, 3))
    _save_jpeg(Image.fromarray(np.clip(sg_arr, 24, 224).astype(np.uint8)), p, 86)
    paths["church_stained_glass"] = p

    # 3. Rich dark reddish-brown weathered clinker brick (Klinker) with recessed grey mortar joints
    p = os.path.join(TEX_DIR, "z6_klinker_brick.jpg")
    im = Image.new("RGB", (512, 512), (118, 112, 104))
    d = ImageDraw.Draw(im)
    bw, bh = 68, 24
    for r in range(512 // bh + 1):
        off = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw + 2):
            x, y = c * bw + off, r * bh
            vr, vg, vb = rng.randint(-12, 12), rng.randint(-9, 9), rng.randint(-7, 7)
            roll = rng.random()
            if roll < 0.16:
                # Dark soot/dark-burnt clinker header
                col = (max(58, 76 + vr), max(40, 48 + vg), max(34, 40 + vb))
            elif roll < 0.42:
                # Deep oxblood clinker brick
                col = (max(74, min(128, 104 + vr)), max(44, min(74, 56 + vg)), max(36, min(62, 44 + vb)))
            else:
                # Rich reddish-brown weathered clinker
                col = (max(88, min(146, 122 + vr)), max(52, min(86, 66 + vg)), max(40, min(70, 50 + vb)))
            d.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], fill=col)
            d.rectangle([x + 2, y + 2, x + bw - 3, y + 4], fill=(min(170, col[0] + 16), min(112, col[1] + 10), min(86, col[2] + 8)))
    b_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.0, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(b_arr, 26, 196).astype(np.uint8)), p, 86)
    paths["klinker_brick"] = p

    # 4. German sunny warm terracotta-red clay roof tiles (Frankfurter Pfanne)
    p = os.path.join(TEX_DIR, "z6_roof_clay.jpg")
    im = Image.new("RGB", (512, 512), (128, 54, 36))
    d = ImageDraw.Draw(im)
    tw, th = 32, 40
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-11, 11)
            br = max(128, min(204, 172 + j))
            bg = max(52, min(100, 74 + j // 2))
            bb = max(34, min(70, 48 + j // 2))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(br, bg, bb))
            d.rectangle([x + 3, y + 1, x + 12, y + th - 4], fill=(min(222, br + 16), min(124, bg + 10), min(90, bb + 7)))
            d.rectangle([x + tw - 6, y + 1, x + tw - 1, y + th - 1], fill=(max(64, br - 30), max(26, bg - 17), max(18, bb - 13)))
            d.rectangle([x, y + th - 4, x + tw - 1, y + th - 1], fill=(max(54, br - 42), max(22, bg - 22), max(15, bb - 16)))
    c_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.2, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(c_arr, 24, 232).astype(np.uint8)), p, 86)
    paths["roof_clay"] = p

    # 5. Flat washed-gravel / dark membrane commercial & church roof
    p = os.path.join(TEX_DIR, "z6_roof_flat_gravel.jpg")
    g_noise = (
        rng_np.normal(0.0, 11.0, (512, 512))
        + 5.0 * np.sin(xx * 2 * math.pi / 96.0) * np.cos(yy * 2 * math.pi / 96.0)
    )
    garr = np.zeros((512, 512, 3), dtype=np.float32)
    garr[:, :, 0] = 114.0 + g_noise
    garr[:, :, 1] = 112.0 + g_noise
    garr[:, :, 2] = 108.0 + g_noise
    _save_jpeg(Image.fromarray(np.clip(garr, 62, 168).astype(np.uint8)), p, 84)
    paths["roof_gravel"] = p

    # 6. Rooftop Solar PV Panel Grid (256x256 baseline JPEG)
    p = os.path.join(TEX_DIR, "z6_solar_pv.jpg")
    im = Image.new("RGB", (256, 256), (175, 182, 190))
    d = ImageDraw.Draw(im)
    for r in range(4):
        for c in range(2):
            x0, y0 = c * 128 + 4, r * 64 + 4
            x1, y1 = (c + 1) * 128 - 4, (r + 1) * 64 - 4
            d.rectangle([x0, y0, x1, y1], fill=(22, 36, 68))
            for sr in range(1, 4):
                yy_l = y0 + sr * (y1 - y0) // 4
                d.line([(x0, yy_l), (x1, yy_l)], fill=(54, 72, 108), width=1)
            for sc in range(1, 6):
                xx_l = x0 + sc * (x1 - x0) // 6
                d.line([(xx_l, y0), (xx_l, y1)], fill=(54, 72, 108), width=1)
    _save_jpeg(im, p, 86)
    paths["solar_pv"] = p

    # 7. Opaque Matte Ribbed-Steel Garage Door (GarageDoorSteelDE, 0 emissive!)
    p = os.path.join(TEX_DIR, "z6_garage_door_steel.jpg")
    im = Image.new("RGB", (512, 512), (188, 186, 180))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 511, 511], outline=(58, 60, 64), width=14)
    for py in range(18, 496, 16):
        d.rectangle([16, py, 495, py + 11], fill=(198, 196, 190))
        d.line([(16, py + 12), (495, py + 12)], fill=(138, 138, 134), width=2)
    for sy in (132, 256, 380):
        d.rectangle([16, sy - 2, 495, sy + 2], fill=(96, 98, 102))
    d.rectangle([14, 488, 497, 502], fill=(42, 44, 46))
    d.rectangle([238, 326, 274, 376], fill=(56, 58, 62), outline=(112, 114, 118), width=2)
    d.rectangle([244, 344, 294, 354], fill=(32, 34, 38))
    _save_jpeg(im, p, 86)
    paths["garage_door"] = p

    # 8. Authentic German Double Entrance Door (EntranceDoorWoodDE, 0 emissive!)
    p = os.path.join(TEX_DIR, "z6_entrance_door.jpg")
    im = Image.new("RGB", (256, 512), (56, 40, 32))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 255, 511], outline=(34, 26, 22), width=10)
    # Left & right leaves with dark-tinted glass transom & stainless push bars
    for lx0, lx1 in ((12, 124), (132, 244)):
        d.rectangle([lx0, 14, lx1, 498], fill=(78, 54, 40), outline=(42, 30, 24), width=4)
        # Upper glazed panel (dark interior reflection, opaque)
        d.rectangle([lx0 + 14, 34, lx1 - 14, 320], fill=(36, 42, 48), outline=(46, 34, 26), width=4)
        # Lower kickplate
        d.rectangle([lx0 + 10, 445, lx1 - 10, 492], fill=(120, 122, 126))
    # Brushed steel vertical pull handles
    d.rectangle([108, 250, 116, 345], fill=(195, 198, 202))
    d.rectangle([140, 250, 148, 345], fill=(195, 198, 202))
    # Intercom / buzzer panel on side
    d.rectangle([22, 352, 42, 406], fill=(182, 184, 186), outline=(72, 74, 78), width=2)
    _save_jpeg(im, p, 86)
    paths["entrance_door"] = p

    # 9. Brown Horizontal / Slatted Timber Privacy Fence (step_48_shot_2/3/4.png!)
    p = os.path.join(TEX_DIR, "z6_wood_fence.jpg")
    im = Image.new("RGB", (512, 512), (76, 44, 28))
    d = ImageDraw.Draw(im)
    # Vertical posts every 256 px
    sh = 28
    for r in range(512 // sh + 1):
        y = r * sh
        v = rng.randint(-10, 10)
        col = (max(82, min(146, 118 + v)), max(48, min(88, 68 + v // 2)), max(30, min(60, 44 + v // 2)))
        d.rectangle([0, y + 2, 511, y + sh - 2], fill=col)
        d.line([(0, y + 2), (511, y + 2)], fill=(min(200, col[0] + 18), min(150, col[1] + 12), min(120, col[2] + 8)), width=2)
    for px in (0, 252, 502):
        d.rectangle([px, 0, px + 14, 511], fill=(82, 48, 30), outline=(48, 28, 18), width=2)
    # Top rail cap
    d.rectangle([0, 0, 511, 14], fill=(92, 54, 34))
    w_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.5, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(w_arr, 24, 210).astype(np.uint8)), p, 85)
    paths["wood_fence"] = p

    # 10. Warm terracotta/beige interlocking plaza pavers (Lindenhof & Santorini forecourt!)
    p = os.path.join(TEX_DIR, "z6_pavers_warm.jpg")
    im = Image.new("RGB", (512, 512), (98, 86, 74))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x, y = c * pw + off, r * ph
            v = rng.randint(-10, 10)
            tone = rng.randint(-6, 8)
            col = (max(126, min(196, 172 + v + tone)), max(112, min(176, 154 + v + tone // 2)), max(88, min(148, 126 + v)))
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    pv = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.0, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(pv, 82, 214).astype(np.uint8)), p, 85)
    paths["pavers_warm"] = p

    # 10B. Weathered grey concrete sidewalk pavers
    p = os.path.join(TEX_DIR, "z6_pavers_grey.jpg")
    im = Image.new("RGB", (512, 512), (98, 98, 96))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x, y = c * pw + off, r * ph
            v = rng.randint(-11, 11)
            col = (max(108, min(168, 136 + v)), max(108, min(168, 136 + v)), max(106, min(164, 132 + v)))
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    pv = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.0, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(pv, 70, 196).astype(np.uint8)), p, 85)
    paths["pavers_grey"] = p

    # 10C. Weathered raw exposed concrete (Sichtbeton) with visible formwork panel seams (THA balconies!)
    p = os.path.join(TEX_DIR, "z6_sichtbeton.jpg")
    cb_n = rng_np.normal(0.0, 7.5, (512, 512)) + 4.5 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 96.0)
    cb_arr = np.zeros((512, 512, 3), dtype=np.float32)
    cb_arr[:, :, 0] = 146.0 + cb_n
    cb_arr[:, :, 1] = 143.0 + cb_n
    cb_arr[:, :, 2] = 135.0 + cb_n
    im_cb = Image.fromarray(np.clip(cb_arr, 92, 196).astype(np.uint8))
    dcb = ImageDraw.Draw(im_cb)
    # Visible horizontal & vertical cast-concrete panel seam lines + tie holes + rain weathering
    for sy in (0, 256):
        dcb.rectangle([0, sy, 511, sy + 5], fill=(74, 72, 68))
        dcb.rectangle([0, sy + 6, 511, sy + 8], fill=(172, 168, 160))
    dcb.rectangle([0, 0, 5, 511], fill=(78, 76, 72))
    dcb.rectangle([255, 0, 260, 511], fill=(82, 80, 76))
    for tx in (64, 192, 320, 448):
        for ty in (64, 192, 320, 448):
            dcb.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(88, 86, 82))
    _save_jpeg(im_cb, p, 86)
    paths["sichtbeton"] = p

    # 11. Cobblestone parking bay pavers (North parallel & #15 angled bays)
    p = os.path.join(TEX_DIR, "z6_cobble_parking.jpg")
    im = Image.new("RGB", (512, 512), (96, 94, 90))
    d = ImageDraw.Draw(im)
    pw, ph = 24, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x, y = c * pw + off, r * ph
            v = rng.randint(-15, 15)
            col = (max(92, min(168, 134 + v)), max(90, min(165, 131 + v)), max(86, min(158, 126 + v)))
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    _save_jpeg(im, p, 85)
    paths["cobble_parking"] = p

    # 12. Dark interlocking brick-paved traffic island walkway pavers (charcoal-red-brown H-pavers!)
    p = os.path.join(TEX_DIR, "z6_island_brick_redgrey.jpg")
    im = Image.new("RGB", (512, 512), (48, 46, 45))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x, y = c * pw + off, r * ph
            v = rng.randint(-9, 9)
            if (r + c) % 3 == 0:
                col = (max(58, min(112, 84 + v)), max(42, min(78, 58 + v)), max(38, min(68, 50 + v)))
            else:
                col = (max(56, min(108, 78 + v)), max(58, min(108, 77 + v)), max(56, min(104, 75 + v)))
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    ib = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.5, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(ib, 34, 136).astype(np.uint8)), p, 85)
    paths["island_brick"] = p

    # 13. Dark asphalt sidewalk (Gehweg)
    p = os.path.join(TEX_DIR, "z6_asphalt_sidewalk.jpg")
    an = rng_np.normal(0.0, 6.5, (512, 512)) + 3.0 * np.sin(xx * 2 * math.pi / 128.0)
    a_arr = np.zeros((512, 512, 3), dtype=np.float32)
    a_arr[:, :, 0] = 66.0 + an
    a_arr[:, :, 1] = 68.0 + an
    a_arr[:, :, 2] = 73.0 + an
    _save_jpeg(Image.fromarray(np.clip(a_arr, 40, 108).astype(np.uint8)), p, 84)
    paths["asphalt_sidewalk"] = p

    # 14. Weathered medium-grey speckled granite curbstone (Bordstein, never glowing white!)
    p = os.path.join(TEX_DIR, "z6_granite_curb.jpg")
    arr = np.full((256, 256, 3), [124, 125, 123], dtype=np.int16)
    arr = np.clip(arr + rng_np.integers(-16, 17, size=(256, 256, 1)), 82, 166).astype(np.uint8)
    im = Image.fromarray(arr)
    d = ImageDraw.Draw(im)
    for jx in (0, 128):
        d.line([(jx, 0), (jx, 255)], fill=(68, 70, 68), width=3)
    _save_jpeg(im, p, 85)
    paths["granite_curb"] = p

    # 15. Dense clipped privet/box hedge foliage (low hedges only, 0 trees!)
    p = os.path.join(TEX_DIR, "z6_hedge_foliage.jpg")
    im = Image.new("RGB", (256, 256), (34, 62, 26))
    d = ImageDraw.Draw(im)
    for _ in range(2800):
        lx, ly = rng.randint(0, 255), rng.randint(0, 255)
        rx, ry = rng.randint(3, 8), rng.randint(2, 6)
        gv = rng.randint(52, 114)
        d.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(int(gv * rng.uniform(0.46, 0.66)), gv, int(gv * rng.uniform(0.30, 0.44))))
    _save_jpeg(im, p, 85)
    paths["hedge_foliage"] = p

    # 16. Lush green & yellow-flowered shrub embankment (step_67_shot_1/4.png!)
    p = os.path.join(TEX_DIR, "z6_shrub_yellow_green.jpg")
    im = Image.new("RGB", (256, 256), (38, 66, 26))
    d = ImageDraw.Draw(im)
    for _ in range(2400):
        lx, ly = rng.randint(0, 255), rng.randint(0, 255)
        rx, ry = rng.randint(3, 8), rng.randint(2, 6)
        if rng.random() < 0.22:
            # Bright golden-yellow shrub blossoms (Hypericum / Potentilla)
            d.ellipse([lx - rx // 2, ly - ry // 2, lx + rx // 2, ly + ry // 2], fill=(rng.randint(185, 228), rng.randint(175, 212), rng.randint(32, 62)))
        else:
            gv = rng.randint(54, 118)
            d.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(int(gv * 0.56), gv, int(gv * 0.34)))
    _save_jpeg(im, p, 85)
    paths["shrub_yellow"] = p

    # 17. Urban grass verge lawn
    p = os.path.join(TEX_DIR, "z6_grass_verge.jpg")
    base = np.zeros((512, 512, 3), dtype=np.float32)
    mottle = (
        9.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 6.0 * np.sin((xx + yy) * 2 * math.pi / 64.0)
        + rng_np.normal(0.0, 9.0, (512, 512))
    )
    base[:, :, 0] = 74.0 + mottle * 0.65
    base[:, :, 1] = 110.0 + mottle * 1.05
    base[:, :, 2] = 44.0 + mottle * 0.45
    _save_jpeg(Image.fromarray(np.clip(base, 36, 162).astype(np.uint8)), p, 84)
    paths["grass_verge"] = p

    # 18. Clean dark-brown bark mulch / autumn soil tree pit (ZERO baked 3D trees!)
    p = os.path.join(TEX_DIR, "z6_mulch_pit.jpg")
    im = Image.new("RGB", (256, 256), (72, 54, 40))
    d = ImageDraw.Draw(im)
    for _ in range(2200):
        lx, ly = rng.randint(0, 255), rng.randint(0, 255)
        rx, ry = rng.randint(2, 7), rng.randint(2, 5)
        if rng.random() < 0.14:
            # Scattered warm autumn leaves matching step_55_shot_1/2/3!
            d.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(rng.randint(135, 178), rng.randint(86, 118), rng.randint(44, 62)))
        else:
            v = rng.randint(-16, 18)
            d.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(max(42, 78 + v), max(30, 58 + v), max(22, 42 + v)))
    _save_jpeg(im, p, 84)
    paths["mulch_pit"] = p

    # 19. Crisp German StVO Sign Atlas for Rudolf-Diesel-Strasse (1024x1024 RGBA baseline PNG!)
    p = os.path.join(TEX_DIR, "z6_signs_atlas.png")
    W = 1024
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    def cell(col, row_from_top, span_c=1):
        return (col * 256, row_from_top * 256, (col + span_c) * 256, (row_from_top + 1) * 256)

    # Row 0, Col 0: Andreaskreuz (Zeichen 201, St. Andrew's cross for tram crossing!)
    x0, y0, x1, y1 = cell(0, 0)
    # White X arms with bold red tips
    w_arm = 38
    dr.line([(x0 + 28, y0 + 28), (x1 - 28, y1 - 28)], fill=(248, 248, 246, 255), width=w_arm)
    dr.line([(x1 - 28, y0 + 28), (x0 + 28, y1 - 28)], fill=(248, 248, 246, 255), width=w_arm)
    # Red outer tips on all 4 arms
    for (ax, ay), (bx, by) in [
        ((x0 + 24, y0 + 24), (x0 + 82, y0 + 82)),
        ((x1 - 24, y1 - 24), (x1 - 82, y1 - 82)),
        ((x1 - 24, y0 + 24), (x1 - 82, y0 + 82)),
        ((x0 + 24, y1 - 24), (x0 + 82, y1 - 82)),
    ]:
        dr.line([(ax, ay), (bx, by)], fill=(214, 24, 24, 255), width=w_arm)
    # Dark outer hairline border around center cross
    dr.ellipse([x0 + 112, y0 + 112, x1 - 112, y1 - 112], fill=(248, 248, 246, 255))

    # Row 0, Col 1: z222_right (Blue circular Keep Right!)
    x0, y0, x1, y1 = cell(1, 0)
    dr.ellipse([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=(246, 246, 246, 255))
    dr.ellipse([x0 + 20, y0 + 20, x1 - 20, y1 - 20], fill=(16, 78, 168, 255))
    dr.line([(x0 + 68, y0 + 68), (x1 - 68, y1 - 68)], fill=(250, 250, 250, 255), width=26)
    dr.polygon([(x1 - 52, y1 - 52), (x1 - 124, y1 - 60), (x1 - 60, y1 - 124)], fill=(250, 250, 250, 255))

    # Row 0, Col 2: z274_30 (Speed limit 30 disc!)
    x0, y0, x1, y1 = cell(2, 0)
    dr.ellipse([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=(214, 24, 24, 255))
    dr.ellipse([x0 + 42, y0 + 42, x1 - 42, y1 - 42], fill=(248, 248, 246, 255))
    _draw_centered(dr, (x0 + 42, y0 + 42, x1 - 42, y1 - 42), "30", _load_font(104), (18, 18, 20, 255))

    # Row 0, Col 3: z240_rad_fuss (Blue circular shared pedestrian/bicycle path!)
    x0, y0, x1, y1 = cell(3, 0)
    dr.ellipse([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=(246, 246, 246, 255))
    dr.ellipse([x0 + 20, y0 + 20, x1 - 20, y1 - 20], fill=(16, 78, 168, 255))
    # Horizontal white divider line + stylized pedestrian top + bicycle bottom
    dr.line([(x0 + 36, y0 + 132), (x1 - 36, y0 + 132)], fill=(248, 248, 248, 255), width=8)
    cxm = (x0 + x1) // 2
    dr.ellipse([cxm - 12, y0 + 46, cxm + 12, y0 + 70], fill=(248, 248, 248, 255))
    dr.rectangle([cxm - 10, y0 + 72, cxm + 10, y0 + 114], fill=(248, 248, 248, 255))
    dr.ellipse([cxm - 48, y0 + 158, cxm - 14, y0 + 192], outline=(248, 248, 248, 255), width=7)
    dr.ellipse([cxm + 14, y0 + 158, cxm + 48, y0 + 192], outline=(248, 248, 248, 255), width=7)
    dr.line([(cxm - 31, y0 + 175), (cxm, y0 + 152), (cxm + 31, y0 + 175)], fill=(248, 248, 248, 255), width=7)

    # Row 1, Col 0: zone30 (30 ZONE rectangular!)
    x0, y0, x1, y1 = cell(0, 1)
    dr.rectangle([x0 + 14, y0 + 10, x1 - 14, y1 - 10], fill=(248, 248, 246, 255), outline=(22, 22, 24, 255), width=6)
    dr.ellipse([x0 + 48, y0 + 22, x1 - 48, y0 + 172], fill=(214, 24, 24, 255))
    dr.ellipse([x0 + 66, y0 + 40, x1 - 66, y0 + 154], fill=(248, 248, 246, 255))
    _draw_centered(dr, (x0 + 48, y0 + 42, x1 - 48, y0 + 154), "30", _load_font(68), (18, 18, 20, 255))
    _draw_centered(dr, (x0 + 18, y0 + 176, x1 - 18, y1 - 14), "ZONE", _load_font(44), (18, 18, 20, 255))

    # Row 1, Col 1-2 (wide 512x256): z325_spielstr (Verkehrsberuhigter Bereich - Lindenhof!)
    x0, y0, x1, y1 = cell(1, 1, span_c=2)
    dr.rectangle([x0 + 10, y0 + 14, x1 - 10, y1 - 14], fill=(16, 78, 168, 255), outline=(248, 248, 248, 255), width=10)
    # Stylized white house left, playing child middle, car right (classic German Zeichen 325.1)
    dr.polygon([(x0 + 42, y0 + 122), (x0 + 96, y0 + 62), (x0 + 150, y0 + 122)], fill=(248, 248, 248, 255))
    dr.rectangle([x0 + 56, y0 + 122, x0 + 136, y0 + 210], fill=(248, 248, 248, 255))
    # Adult & child walking
    dr.ellipse([x0 + 210, y0 + 62, x0 + 236, y0 + 88], fill=(248, 248, 248, 255))
    dr.rectangle([x0 + 212, y0 + 92, x0 + 234, y0 + 154], fill=(248, 248, 248, 255))
    dr.line([(x0 + 218, y0 + 154), (x0 + 206, y0 + 210)], fill=(248, 248, 248, 255), width=10)
    dr.line([(x0 + 228, y0 + 154), (x0 + 240, y0 + 210)], fill=(248, 248, 248, 255), width=10)
    dr.ellipse([x0 + 266, y0 + 120, x0 + 288, y0 + 142], fill=(248, 248, 248, 255))
    dr.rectangle([x0 + 268, y0 + 144, x0 + 286, y0 + 184], fill=(248, 248, 248, 255))
    # Car right
    dr.rectangle([x0 + 356, y0 + 150, x0 + 468, y0 + 194], fill=(248, 248, 248, 255))
    dr.polygon([(x0 + 374, y0 + 150), (x0 + 392, y0 + 116), (x0 + 442, y0 + 116), (x0 + 456, y0 + 150)], fill=(248, 248, 248, 255))
    dr.ellipse([x0 + 372, y0 + 184, x0 + 398, y0 + 210], fill=(248, 248, 248, 255))
    dr.ellipse([x0 + 432, y0 + 184, x0 + 458, y0 + 210], fill=(248, 248, 248, 255))

    # Row 1, Col 3: z314_p (Parking P)
    x0, y0, x1, y1 = cell(3, 1)
    dr.rectangle([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=(16, 78, 168, 255), outline=(248, 248, 248, 255), width=8)
    _draw_centered(dr, (x0 + 12, y0 + 12, x1 - 12, y1 - 12), "P", _load_font(162), (248, 248, 248, 255))

    # Row 2 (y=512..768): 4 crisp German street nameplates (strictly 0 Cyrillic)
    plates = [
        ((10, 520, 502, 632), "Rudolf-Diesel-Str."),
        ((522, 520, 1014, 632), "Theodor-Heuss-Allee"),
        ((10, 646, 502, 758), "Gustav-Heinemann-Allee"),
        ((522, 646, 1014, 758), "Lindenhof"),
    ]
    for box, txt in plates:
        dr.rectangle(box, fill=(248, 248, 246, 255), outline=(20, 20, 22, 255), width=8)
        fsz = 36 if len(txt) > 18 else 42
        _draw_centered(dr, box, txt, _load_font(fsz), (18, 18, 20, 255))

    # Row 3 (bottom, y=768..1024): Red-white barrier stripes + arrow/Santorini sub-plates + yellow Bue plate + Gethsemane cross
    dr.rectangle([10, 780, 400, 1004], fill=(248, 248, 246, 255))
    for sx in range(10, 400, 78):
        dr.rectangle([sx, 780, min(400, sx + 39), 1004], fill=(216, 24, 24, 255))

    # Zusatzzeichen white/grey sub-plate with black right-pointing arrow (under 30 sign in compare_02!)
    dr.rectangle([412, 782, 558, 885], fill=(236, 238, 240, 255), outline=(32, 34, 38, 255), width=5)
    dr.line([(442, 834), (522, 834)], fill=(20, 22, 24, 255), width=10)
    dr.polygon([(534, 834), (504, 812), (504, 856)], fill=(20, 22, 24, 255))

    # Round bright-orange-and-white Restaurant Santorini projecting emblem sign (left plaza in compare_03!)
    dr.ellipse([426, 894, 544, 1012], fill=(252, 250, 246, 255), outline=(48, 50, 54, 255), width=5)
    dr.ellipse([437, 905, 533, 1001], fill=(246, 108, 20, 255))
    # Bold crisp white fork, knife & Greek taverna arch silhouette inside bright-orange disc
    dr.arc([447, 914, 523, 990], start=200, end=340, fill=(255, 255, 252, 255), width=5)
    dr.rectangle([469, 930, 477, 984], fill=(255, 255, 252, 255))
    dr.rectangle([463, 930, 483, 950], fill=(255, 255, 252, 255))
    dr.rectangle([493, 930, 503, 984], fill=(255, 255, 252, 255))

    # Yellow Bue / tram signal track box plate
    dr.rectangle([568, 780, 762, 1004], fill=(238, 192, 24, 255), outline=(24, 24, 26, 255), width=8)
    _draw_centered(dr, (574, 800, 756, 910), "Bue 1", _load_font(46), (20, 20, 22, 255))
    _draw_centered(dr, (574, 910, 756, 990), "km 7,4", _load_font(30), (20, 20, 22, 255))

    # Church entrance signage / cross emblem (col 3)
    dr.rectangle([778, 780, 1014, 1004], fill=(242, 240, 234, 255), outline=(64, 66, 70, 255), width=6)
    dr.rectangle([886, 804, 906, 920], fill=(78, 66, 54, 255))
    dr.rectangle([852, 834, 940, 854], fill=(78, 66, 54, 255))
    _draw_centered(dr, (782, 926, 1010, 966), "GETHSEMANE", _load_font(26), (42, 44, 48, 255))
    _draw_centered(dr, (782, 962, 1010, 996), "KIRCHE", _load_font(24), (42, 44, 48, 255))

    img.save(p, format="PNG", optimize=True)
    paths["signs_atlas"] = p

    # 20. Warm golden-olive Spiraea / golden-variegated shrub leaf-cluster card (512x512 RGBA PNG, alphaMode=MASK, natural golden-green, NO neon dots!)
    p = os.path.join(TEX_DIR, "z6_flowering_leaf_card_512.png")
    im_fl = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    dfl = ImageDraw.Draw(im_fl)
    for _ in range(24):
        x0_l, y0_l = rng.randint(130, 380), rng.randint(130, 380)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(75, 185)
        dfl.line([(x0_l, y0_l), (x0_l + math.cos(ang) * ln, y0_l + math.sin(ang) * ln)], fill=(46, 42, 24, 255), width=rng.randint(2, 3))
    for i in range(820):
        r_l = rng.triangular(0, 245, 138)
        ang = rng.uniform(0, math.tau)
        cx_l = 256.0 + math.cos(ang) * r_l
        cy_l = 256.0 + math.sin(ang) * r_l
        la = ang + rng.uniform(-1.05, 1.05)
        L_l = rng.uniform(12, 25)
        wid = L_l * rng.uniform(0.40, 0.58)
        ca, sa = math.cos(la), math.sin(la)
        px_l, py_l = -sa, ca
        pts_l = [
            (cx_l - ca * L_l * 0.5, cy_l - sa * L_l * 0.5),
            (cx_l - ca * L_l * 0.1 + px_l * wid, cy_l - sa * L_l * 0.1 + py_l * wid),
            (cx_l + ca * L_l * 0.55, cy_l + sa * L_l * 0.55),
            (cx_l - ca * L_l * 0.1 - px_l * wid, cy_l - sa * L_l * 0.1 - py_l * wid),
        ]
        depth = i / 820.0
        # Natural warm golden-chartreuse & deep olive-green foliage mix (organic, no neon dots!)
        is_gold_tip = (depth > 0.42 and rng.random() < 0.56)
        if is_gold_tip:
            gb = int(104 + depth * 56 + rng.randint(-12, 12))
            rb = int(gb * rng.uniform(0.86, 1.02))
            bb = int(gb * rng.uniform(0.20, 0.32))
        else:
            gb = int(66 + depth * 58 + rng.randint(-10, 10))
            rb = int(gb * rng.uniform(0.58, 0.74))
            bb = int(gb * rng.uniform(0.24, 0.36))
        dfl.polygon(pts_l, fill=(max(16, min(206, rb)), max(26, min(196, gb)), max(10, min(96, bb)), 255))
    im_fl.save(p, format="PNG", optimize=True)
    paths["flowering_leaf_card"] = p

    # 20B. Dark burgundy-purple Cotinus / Berberis shrub leaf-cluster card (left embankment bush in step_67_shot_3/4!)
    p = os.path.join(TEX_DIR, "z6_purple_leaf_card_512.png")
    im_pl = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    dpl = ImageDraw.Draw(im_pl)
    for _ in range(18):
        x0_l, y0_l = rng.randint(140, 372), rng.randint(140, 372)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(68, 168)
        dpl.line([(x0_l, y0_l), (x0_l + math.cos(ang) * ln, y0_l + math.sin(ang) * ln)], fill=(42, 28, 26, 255), width=3)
    for i in range(460):
        r_l = rng.triangular(0, 238, 128)
        ang = rng.uniform(0, math.tau)
        cx_l = 256.0 + math.cos(ang) * r_l
        cy_l = 256.0 + math.sin(ang) * r_l
        la = ang + rng.uniform(-0.9, 0.9)
        L_l = rng.uniform(16, 32)
        wid = L_l * rng.uniform(0.42, 0.62)
        ca, sa = math.cos(la), math.sin(la)
        px_l, py_l = -sa, ca
        pts_l = [
            (cx_l - ca * L_l * 0.5, cy_l - sa * L_l * 0.5),
            (cx_l - ca * L_l * 0.1 + px_l * wid, cy_l - sa * L_l * 0.1 + py_l * wid),
            (cx_l + ca * L_l * 0.55, cy_l + sa * L_l * 0.55),
            (cx_l - ca * L_l * 0.1 - px_l * wid, cy_l - sa * L_l * 0.1 - py_l * wid),
        ]
        depth = i / 460.0
        rb = int(44 + depth * 54 + rng.randint(-8, 10))
        gb = int(rb * rng.uniform(0.54, 0.72))
        bb = int(rb * rng.uniform(0.56, 0.72))
        dpl.polygon(pts_l, fill=(max(16, min(140, rb)), max(12, min(105, gb)), max(14, min(108, bb)), 255))
    im_pl.save(p, format="PNG", optimize=True)
    paths["purple_leaf_card"] = p

    # 21. Litfasssaeule / civic info poster column texture (256x256 baseline JPEG, step_55_shot_3.png!)
    p = os.path.join(TEX_DIR, "z6_litfass_posters.jpg")
    im_lp = Image.new("RGB", (256, 256), (232, 230, 224))
    dlp = ImageDraw.Draw(im_lp)
    poster_cols = [(204, 48, 36), (28, 106, 178), (232, 168, 28), (44, 138, 82), (142, 48, 118), (36, 72, 124)]
    for pr in range(2):
        for pc in range(3):
            bx = (pc * 84 + 6, pr * 124 + 8, (pc + 1) * 84 - 4, (pr + 1) * 124 - 8)
            c_bg = poster_cols[(pr * 3 + pc) % len(poster_cols)]
            dlp.rectangle(bx, fill=c_bg, outline=(245, 245, 242), width=3)
            dlp.rectangle((bx[0] + 8, bx[1] + 12, bx[2] - 8, bx[1] + 44), fill=(246, 244, 238))
            dlp.rectangle((bx[0] + 10, bx[1] + 56, bx[2] - 10, bx[1] + 66), fill=(246, 244, 238))
            dlp.rectangle((bx[0] + 10, bx[1] + 74, bx[2] - 22, bx[1] + 84), fill=(246, 244, 238))
    _save_jpeg(im_lp, p, 85)
    paths["litfass_posters"] = p

    # 22. Weathered medium-grey segmented precast concrete/granite curb (never blinding white! + crisp 1.0m dark joint!)
    p = os.path.join(TEX_DIR, "z6_precast_curb_008.jpg")
    cw8_src = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib/concrete_wall_008_diff.jpg"
    if os.path.exists(cw8_src):
        im_c8 = Image.open(cw8_src).convert("RGB").resize((512, 512), Image.LANCZOS)
        c8_arr = np.array(im_c8, dtype=np.float32) * 0.78 + 4.0
    else:
        c8_arr = np.full((512, 512, 3), 126.0, dtype=np.float32) + rng_np.normal(0.0, 7.0, (512, 512, 3))
    im_c8 = Image.fromarray(np.clip(c8_arr, 68, 172).astype(np.uint8))
    dc8 = ImageDraw.Draw(im_c8)
    dc8.rectangle([0, 0, 5, 511], fill=(54, 56, 58))
    dc8.rectangle([507, 0, 511, 511], fill=(54, 56, 58))
    dc8.line([(7, 0), (7, 511)], fill=(156, 156, 152), width=2)
    _save_jpeg(im_c8, p, 86)
    paths["precast_curb_008"] = p

    # 23. White A-frame sidewalk sign & pavilion notice/poster board (256x256 baseline JPEG, step_41_shot_4!)
    p = os.path.join(TEX_DIR, "z6_kiosk_aframe.jpg")
    im_af = Image.new("RGB", (256, 256), (242, 242, 240))
    daf = ImageDraw.Draw(im_af)
    # Left half (u=0..0.5): white A-frame sign board with red header banner & menu lines
    daf.rectangle([6, 8, 122, 248], fill=(246, 246, 244), outline=(175, 178, 182), width=4)
    daf.rectangle([14, 18, 114, 68], fill=(198, 32, 28))
    _draw_centered(daf, (14, 20, 114, 66), "KIOSK", _load_font(24), (248, 248, 246))
    for ly in (88, 112, 136, 160, 184, 208):
        daf.rectangle([22, ly, 106, ly + 10], fill=(48, 50, 54))
    # Right half (u=0.5..1.0): authentic muted dark-charcoal/warm-sepia German tavern beverage & chalkboard posters (step_41_shot_4!)
    daf.rectangle([134, 8, 250, 126], fill=(34, 32, 30), outline=(196, 192, 184), width=4)
    daf.rectangle([142, 16, 242, 34], fill=(86, 56, 36))
    daf.ellipse([162, 40, 222, 98], fill=(128, 96, 62), outline=(206, 186, 152), width=3)
    daf.rectangle([182, 48, 202, 92], fill=(46, 36, 28))
    daf.rectangle([148, 104, 236, 116], fill=(178, 168, 152))
    daf.rectangle([134, 136, 250, 250], fill=(38, 40, 42), outline=(168, 166, 160), width=4)
    daf.rectangle([144, 146, 240, 168], fill=(116, 44, 36))
    for py_l in (178, 194, 210, 226):
        daf.rectangle([148, py_l, 234, py_l + 7], fill=(184, 178, 166))
    _save_jpeg(im_af, p, 86)
    paths["kiosk_aframe"] = p

    # 24. Lush dark-green trailing balcony foliage leaf card (256x256 RGBA PNG, alphaMode=MASK)
    p = os.path.join(TEX_DIR, "z6_balcony_trail_leaf_256.png")
    im_bt = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    dbt = ImageDraw.Draw(im_bt)
    for _ in range(16):
        x0_l, y0_l = rng.randint(70, 186), rng.randint(70, 186)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(45, 110)
        dbt.line([(x0_l, y0_l), (x0_l + math.cos(ang) * ln, y0_l + math.sin(ang) * ln)], fill=(44, 36, 22, 255), width=2)
    for i in range(520):
        r_l = rng.triangular(0, 122, 68)
        ang = rng.uniform(0, math.tau)
        cx_l = 128.0 + math.cos(ang) * r_l
        cy_l = 128.0 + math.sin(ang) * r_l
        la = ang + rng.uniform(-1.1, 1.1)
        L_l = rng.uniform(8, 17)
        wid = L_l * rng.uniform(0.42, 0.62)
        ca, sa = math.cos(la), math.sin(la)
        px_l, py_l = -sa, ca
        pts_l = [
            (cx_l - ca * L_l * 0.5, cy_l - sa * L_l * 0.5),
            (cx_l - ca * L_l * 0.1 + px_l * wid, cy_l - sa * L_l * 0.1 + py_l * wid),
            (cx_l + ca * L_l * 0.55, cy_l + sa * L_l * 0.55),
            (cx_l - ca * L_l * 0.1 - px_l * wid, cy_l - sa * L_l * 0.1 - py_l * wid),
        ]
        depth = i / 520.0
        gb = int(48 + depth * 66 + rng.randint(-10, 12))
        rb = int(gb * rng.uniform(0.46, 0.62))
        bb = int(gb * rng.uniform(0.26, 0.40))
        dbt.polygon(pts_l, fill=(max(14, min(128, rb)), max(24, min(146, gb)), max(10, min(74, bb)), 255))
    im_bt.save(p, format="PNG", optimize=True)
    paths["balcony_trail_leaf"] = p

    # 25. Warm-lit small tavern / restaurant window texture (non-emissive amber interior glow, dark bronze frame!)
    p = os.path.join(TEX_DIR, "z6_warm_window.jpg")
    im_ww = Image.new("RGB", (256, 256), (24, 24, 26))
    dww = ImageDraw.Draw(im_ww)
    # Two casement panes with warm amber dim interior & subtle curtains
    for px0, px1 in ((14, 124), (132, 242)):
        dww.rectangle([px0, 14, px1, 242], fill=(146, 108, 54), outline=(36, 30, 24), width=6)
        # inner brighter warm pane glow gradient
        dww.rectangle([px0 + 12, 38, px1 - 12, 210], fill=(196, 152, 80))
        dww.rectangle([px0 + 24, 78, px1 - 24, 196], fill=(224, 184, 108))
        # soft curtain drapes on sides
        dww.polygon([(px0 + 6, 20), (px0 + 36, 20), (px0 + 18, 236), (px0 + 6, 236)], fill=(116, 88, 56))
        dww.polygon([(px1 - 6, 20), (px1 - 36, 20), (px1 - 18, 236), (px1 - 6, 236)], fill=(116, 88, 56))
    ww = np.array(im_ww, dtype=np.float32) + rng_np.normal(0.0, 4.0, (256, 256, 3))
    _save_jpeg(Image.fromarray(np.clip(ww, 20, 240).astype(np.uint8)), p, 86)
    paths["warm_window"] = p

    print(f"Generated {len(paths)} baseline PBR textures in {TEX_DIR}")
    return paths


if __name__ == "__main__":
    generate_all_textures()
