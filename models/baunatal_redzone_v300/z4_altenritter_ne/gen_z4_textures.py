#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates Street View-accurate baseline JPEG & PNG textures for Baunatal Red-Zone Z4
(bz_altenritter_ne_nordhoff).
Strictly baseline JPEG (progressive=False, 0 SOF2), crisp PNG signage atlas,
0 WebP, 0 Cyrillic.
"""

import math
import os
import random
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _font(size, bold=True):
    paths = (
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
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _save_jpg(im, name, quality=85):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(p, "rb") as f:
        assert b"\xff\xc2" not in f.read(), f"SOF2 detected in {name}"
    return p


def _save_png(im, name):
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True)
    return p


# Signage atlas UVs (OpenGL / glTF v=0 bottom, v=1 top on 1024x1024 atlas)
# Note: pixel y in [0..1024] top-down maps to v = 1.0 - y/1024.0
Z4_SIGN_UVS = {
    # Row 0 (y=0..128 -> v=0.875..1.000)
    "cineplex_logo":     (0.005, 0.880, 0.445, 0.995),
    "cineplex_reel":     (0.452, 0.880, 0.568, 0.995),
    "scirocco_fascia":   (0.575, 0.880, 0.870, 0.995),
    "hotel_vert":        (0.880, 0.755, 0.995, 0.995),
    # Row 1 (y=128..256 -> v=0.750..0.875)
    "aral_fascia":       (0.005, 0.755, 0.285, 0.870),
    "aral_diamond":      (0.292, 0.755, 0.435, 0.870),
    "aral_pulse":        (0.442, 0.755, 0.655, 0.870),
    "cineplex_posters":  (0.662, 0.755, 0.872, 0.870),
    # Row 2 (y=256..384 -> v=0.625..0.750)
    "neue_apotheke":     (0.005, 0.630, 0.305, 0.745),
    "nimet_markt":       (0.312, 0.630, 0.615, 0.745),
    "city_doener":       (0.622, 0.630, 0.855, 0.745),
    "shell_pecten":      (0.862, 0.630, 0.995, 0.745),
    # Row 3 (y=384..512 -> v=0.500..0.625)
    "baunataler_hof":    (0.005, 0.505, 0.315, 0.620),
    "baeckerei_doering": (0.322, 0.505, 0.635, 0.620),
    "doehne_yellow":     (0.642, 0.505, 0.855, 0.620),
    "shell_totem":       (0.862, 0.255, 0.995, 0.620),
    # Row 4 (y=512..640 -> v=0.375..0.500)
    "duenya_doener":     (0.005, 0.380, 0.275, 0.495),
    "wingtsun_rosi":     (0.282, 0.380, 0.565, 0.495),
    "augenarzt":         (0.572, 0.380, 0.855, 0.495),
    # Row 5 (y=640..768 -> v=0.250..0.375)
    "stadthalle_sign":   (0.005, 0.255, 0.235, 0.370),
    "monos_logo":        (0.242, 0.255, 0.415, 0.370),
    "babylon_grill":     (0.422, 0.255, 0.635, 0.370),
    "eiscafe_cellino":   (0.642, 0.255, 0.855, 0.370),
    # Row 6 (y=768..896 -> v=0.125..0.250)
    "raiffeisenbank":    (0.005, 0.130, 0.235, 0.245),
    "lattemann_shop":    (0.242, 0.130, 0.465, 0.245),
    "scirocco_banner":   (0.472, 0.130, 0.655, 0.245),
    "shell_fascia":      (0.662, 0.130, 0.820, 0.245),
    "bus_map_vitrine":   (0.825, 0.005, 0.995, 0.245),
    # Row 7 (y=896..1024 -> v=0.000..0.125) - StVO, Rathaus & directional signs
    "bus_h":             (0.005, 0.005, 0.095, 0.120),
    "z215_roundabout":   (0.100, 0.005, 0.190, 0.120),
    "z350_crosswalk":    (0.195, 0.005, 0.285, 0.120),
    "z314_parking":      (0.290, 0.005, 0.380, 0.120),
    "z625_chevron":      (0.385, 0.005, 0.515, 0.120),
    "aral_prices":       (0.520, 0.005, 0.625, 0.120),
    "z222_keepright":    (0.628, 0.005, 0.744, 0.120),
    "pilotis_dir_sign":  (0.752, 0.005, 0.852, 0.120),
    "hydrant_plate":     (0.862, 0.815, 0.928, 0.870),
    "water_blue_plate":  (0.932, 0.815, 0.995, 0.870),
    "z1010_pkw_disc":    (0.862, 0.752, 0.995, 0.810),
}

# Round 2: atlas canvas grew from 1024x1024 to 1024x1280 to add DOMUS & Sparda signs.
# Remap all existing UVs so every pixel box stays identical; new signs live in y=1030..1140.
_ATLAS_W, _ATLAS_H = 1024, 1280
Z4_SIGN_UVS = {
    k: (u0, 1.0 - (1.0 - v0) * 1024.0 / _ATLAS_H, u1, 1.0 - (1.0 - v1) * 1024.0 / _ATLAS_H)
    for k, (u0, v0, u1, v1) in Z4_SIGN_UVS.items()
}
Z4_SIGN_UVS["sparda"] = (0.005, 1.0 - 1148.0 / _ATLAS_H, 0.235, 1.0 - 1030.0 / _ATLAS_H)
Z4_SIGN_UVS["domus"] = (0.245, 1.0 - 1148.0 / _ATLAS_H, 0.430, 1.0 - 1030.0 / _ATLAS_H)


def generate_all():
    rng = random.Random(20260404)
    np_rng = np.random.default_rng(20260404)

    # 1. German Reibeputz fine stucco base (neutral high-key for tinting)
    yy, xx = np.mgrid[0:512, 0:512]
    g = (
        228.0
        + 6.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 3.5 * np.sin((xx + 2 * yy) * 2 * math.pi / 64.0)
        + np_rng.normal(0.0, 7.0, (512, 512))
    )
    st = np.stack([g, g * 0.996, g * 0.988], axis=-1)
    _save_jpg(Image.fromarray(np.clip(st, 175, 252).astype(np.uint8)), "z4_stucco_base.jpg")

    # 2. Hessian Fachwerk (white lime plaster + dark-brown timber frame, step_30.png)
    im = Image.new("RGB", (512, 512), (235, 232, 224))
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.5, (512, 512, 1))
    im = Image.fromarray(np.clip(arr, 190, 248).astype(np.uint8))
    d = ImageDraw.Draw(im)
    beam = (44, 32, 24)
    bw = 18
    # Horizontal beams
    for y in (0, 128, 256, 384, 494):
        d.rectangle([0, y, 512, y + bw], fill=beam)
    # Vertical posts
    for x in (0, 128, 256, 384, 494):
        d.rectangle([x, 0, x + bw, 512], fill=beam)
    # Classic Hessian diagonal corner braces (Streben)
    for row in (0, 128, 256, 384):
        d.line([(bw, row + 128), (128, row + bw)], fill=beam, width=14)
        d.line([(384, row + bw), (494, row + 128)], fill=beam, width=14)
        d.line([(256, row + bw), (128 + bw, row + 128)], fill=beam, width=12)
        d.line([(256 + bw, row + bw), (384, row + 128)], fill=beam, width=12)
    _save_jpg(im, "z4_fachwerk_de.jpg")

    # 3. Dark red-brown clinker brick (Baeckerei Doering, Scirocco wall, WingTsun, Feuerwehr)
    im = Image.new("RGB", (512, 512), (168, 162, 154))
    d = ImageDraw.Draw(im)
    bh, bw_b = 16, 48
    for r in range(512 // bh + 1):
        off = (bw_b // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw_b + 2):
            bx0 = c * bw_b + off + 2
            by0 = r * bh + 2
            v = rng.randint(-18, 16)
            col = (max(60, min(165, 118 + v)), max(35, min(95, 58 + v // 2)), max(28, min(80, 44 + v // 2)))
            d.rectangle([bx0, by0, bx0 + bw_b - 3, by0 + bh - 3], fill=col)
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 25, 220).astype(np.uint8)), "z4_red_brick.jpg")

    # 4. Precast concrete panels (10F tower + Parkdeck, step_103_shot_2_shot2.png)
    im = Image.new("RGB", (512, 512), (156, 155, 148))
    arr = np.array(im, dtype=np.float32)
    arr += (4.0 * np.sin(xx * 2 * math.pi / 96.0) + np_rng.normal(0.0, 6.0, (512, 512)))[:, :, None]
    im = Image.fromarray(np.clip(arr, 105, 195).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 128):
        d.line([(0, y), (512, y)], fill=(96, 95, 92), width=3)
    for x in range(0, 512, 128):
        d.line([(x, 0), (x, 512)], fill=(104, 103, 100), width=2)
    _save_jpg(im, "z4_concrete_panel.jpg")

    # 5. Stadthalle brutalist vertical relief concrete (step_75_shot_2.png)
    im = Image.new("RGB", (512, 512), (144, 142, 136))
    d = ImageDraw.Draw(im)
    for x in range(0, 512, 16):
        shade = 128 + ((x // 16) % 3) * 14
        d.rectangle([x, 0, x + 9, 512], fill=(shade, shade - 1, shade - 4))
        d.rectangle([x + 9, 0, x + 15, 512], fill=(shade - 26, shade - 27, shade - 29))
    for y in (0, 256):
        d.line([(0, y), (512, y)], fill=(86, 85, 82), width=4)
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 6.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 60, 200).astype(np.uint8)), "z4_brutalist_ribbed.jpg")

    # 6. Friedhof Altenbauna dry-stacked grey slate wall (step_109.png)
    im = Image.new("RGB", (512, 512), (62, 65, 68))
    d = ImageDraw.Draw(im)
    y = 0
    while y < 512:
        sh = rng.randint(10, 22)
        x = rng.randint(-25, 0)
        while x < 512:
            sw = rng.randint(36, 98)
            base = rng.randint(84, 128)
            col = (base, base + rng.randint(0, 5), base + rng.randint(2, 9))
            d.rectangle([x + 1, y + 1, x + sw - 2, y + sh - 2], fill=col)
            x += sw
        y += sh
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.5, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 35, 170).astype(np.uint8)), "z4_slate_wall.jpg")

    # 7. German roof tiles (terracotta clay, dark anthracite slate, warm brown)
    def make_roof(fname, base_rgb, groove_rgb):
        im_r = Image.new("RGB", (512, 512), base_rgb)
        dr = ImageDraw.Draw(im_r)
        for ry in range(0, 512, 24):
            dr.rectangle([0, ry, 512, ry + 3], fill=groove_rgb)
            for rx in range(0, 512, 16):
                t = rng.randint(-9, 9)
                c = tuple(max(12, min(230, base_rgb[i] + t)) for i in range(3))
                dr.rectangle([rx + 1, ry + 3, rx + 13, ry + 23], fill=c)
                dr.line([(rx + 14, ry + 3), (rx + 14, ry + 23)], fill=groove_rgb, width=2)
        arr_r = np.array(im_r, dtype=np.float32) + np_rng.normal(0.0, 4.5, (512, 512, 1))
        _save_jpg(Image.fromarray(np.clip(arr_r, 14, 235).astype(np.uint8)), fname)

    make_roof("z4_roof_clay.jpg", (158, 72, 46), (92, 40, 26))
    make_roof("z4_roof_slate.jpg", (54, 57, 63), (30, 32, 36))
    make_roof("z4_roof_brown.jpg", (98, 62, 44), (58, 36, 26))

    # 8. Granite cobblestone (roundabout apron + splitter islands + FEA median, step_103_shot_2)
    im = Image.new("RGB", (512, 512), (76, 78, 82))
    d = ImageDraw.Draw(im)
    cs = 24
    for r in range(512 // cs + 1):
        off = (cs // 2) if (r % 2) else 0
        for c in range(-1, 512 // cs + 2):
            v = rng.randint(108, 162)
            col = (v, v + rng.randint(-2, 4), v + rng.randint(0, 8))
            d.rectangle([c * cs + off + 2, r * cs + 2, (c + 1) * cs + off - 2, (r + 1) * cs - 2], fill=col)
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 6.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 40, 210).astype(np.uint8)), "z4_cobble_granite.jpg")

    # 9. German concrete block sidewalk pavers (dual-tone grey/tan, step_97.png)
    im = Image.new("RGB", (512, 512), (112, 110, 106))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph + 1):
        off = (pw // 2) if (r % 2) else 0
        for c in range(-1, 512 // pw + 2):
            v = rng.randint(145, 178)
            warm = rng.randint(-3, 6)
            d.rectangle([c * pw + off + 1, r * ph + 1, (c + 1) * pw + off - 1, (r + 1) * ph - 1],
                        fill=(v + warm, v + warm // 2, v - warm // 2))
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 70, 215).astype(np.uint8)), "z4_block_paver.jpg")

    # 10. Dark basalt gravel (Heinrich-Nordhoff-Str central median, step_88_shot_1.png)
    base = np_rng.normal(66.0, 22.0, (512, 512))
    r_c = base + np_rng.normal(0.0, 5.0, (512, 512))
    g_c = base + np_rng.normal(1.0, 4.0, (512, 512))
    b_c = base + np_rng.normal(4.0, 5.0, (512, 512))
    grav = np.stack([r_c, g_c, b_c], axis=-1)
    _save_jpg(Image.fromarray(np.clip(grav, 22, 145).astype(np.uint8)), "z4_basalt_gravel.jpg")

    # 11. Grass verge, privet hedge, woven dark PVC fence, warm cedar wood siding
    gr_n = np_rng.normal(0.0, 12.0, (512, 512))
    grass = np.stack([
        74 + gr_n * 0.8 + 8 * np.sin(xx / 24.0),
        106 + gr_n + 10 * np.cos(yy / 28.0),
        46 + gr_n * 0.5,
    ], axis=-1)
    _save_jpg(Image.fromarray(np.clip(grass, 30, 160).astype(np.uint8)), "z4_grass_verge.jpg")

    hg_n = np_rng.normal(0.0, 16.0, (512, 512))
    hedge = np.stack([52 + hg_n * 0.7, 78 + hg_n, 38 + hg_n * 0.5], axis=-1)
    _save_jpg(Image.fromarray(np.clip(hedge, 18, 130).astype(np.uint8)), "z4_hedge_privet.jpg")

    im = Image.new("RGB", (512, 512), (56, 60, 64))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 16):
        c = 52 if (y // 16) % 2 == 0 else 66
        d.rectangle([0, y, 512, y + 14], fill=(c, c + 3, c + 6))
    for x in range(0, 512, 32):
        d.line([(x, 0), (x, 512)], fill=(40, 44, 48), width=3)
    _save_jpg(im, "z4_pvc_fence.jpg")

    im = Image.new("RGB", (512, 512), (146, 94, 54))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 24):
        t = rng.randint(-12, 12)
        d.rectangle([0, y, 512, y + 22], fill=(146 + t, 94 + t // 2, 54 + t // 3))
        d.line([(0, y + 23), (512, y + 23)], fill=(88, 54, 30), width=2)
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 40, 210).astype(np.uint8)), "z4_cedar_wood.jpg")

    # 12. Ribbed horizontal steel garage door (GarageDoorSteelDE - strictly opaque, 0 emission, muted anthracite steel)
    im = Image.new("RGB", (512, 512), (128, 131, 135))
    d = ImageDraw.Draw(im)
    for y in range(0, 512, 32):
        d.rectangle([0, y, 512, y + 4], fill=(94, 97, 101))
        d.rectangle([0, y + 4, 512, y + 8], fill=(154, 157, 160))
    d.rectangle([0, 0, 512, 10], fill=(76, 79, 83))
    d.rectangle([0, 502, 512, 512], fill=(62, 65, 69))
    d.rectangle([232, 360, 280, 382], fill=(36, 38, 42))
    _save_jpg(im, "z4_garage_door_steel.jpg")

    # 12b. Neutral Metallic Silver-Grey Alucobond Composite Facade Cladding (Cineplex Baunatal, sRGB ~ 165, 170, 175)
    im_alu = Image.new("RGB", (512, 512), (166, 170, 175))
    arr_alu = np.array(im_alu, dtype=np.float32)
    # Fine horizontal brushed anodized metallic micro-grain (zero rust, zero powder-blue!)
    brush = 2.5 * np.sin(yy * 2 * math.pi / 6.0) + np_rng.normal(0.0, 2.8, (512, 512))
    grad = 3.5 * np.cos(xx * 2 * math.pi / 256.0)
    arr_alu[:, :, 0] += brush + grad
    arr_alu[:, :, 1] += brush + grad
    arr_alu[:, :, 2] += brush + grad
    im_alu = Image.fromarray(np.clip(arr_alu, 138, 196).astype(np.uint8))
    d_alu = ImageDraw.Draw(im_alu)
    # Crisp dark architectural cassette panel shadow seams (2x3 composite panels per tile)
    for y_s in (0, 170, 341):
        d_alu.rectangle([0, y_s, 512, y_s + 3], fill=(82, 86, 92))
        d_alu.line([(0, y_s + 4), (512, y_s + 4)], fill=(186, 190, 195), width=1)
    for x_s in (0, 256):
        d_alu.rectangle([x_s, 0, x_s + 3, 512], fill=(86, 90, 96))
        d_alu.line([(x_s + 4, 0), (x_s + 4, 512)], fill=(184, 188, 193), width=1)
    _save_jpg(im_alu, "z4_alucobond_silver.jpg")

    # 12c. Dark Anodized Anthracite/Graphite Alucobond Roof Fascia Cladding (Cineplex #95, sRGB ~ 46, 50, 56)
    im_ant = Image.new("RGB", (512, 512), (46, 50, 56))
    arr_ant = np.array(im_ant, dtype=np.float32)
    arr_ant += (2.0 * np.sin(yy * 2 * math.pi / 8.0) + np_rng.normal(0.0, 2.2, (512, 512)))[:, :, None]
    im_ant = Image.fromarray(np.clip(arr_ant, 26, 78).astype(np.uint8))
    d_ant = ImageDraw.Draw(im_ant)
    for y_s in (0, 256):
        d_ant.rectangle([0, y_s, 512, y_s + 3], fill=(22, 24, 28))
    for x_s in (0, 170, 341):
        d_ant.rectangle([x_s, 0, x_s + 3, 512], fill=(24, 26, 30))
        d_ant.line([(x_s + 4, 0), (x_s + 4, 512)], fill=(64, 69, 77), width=1)
    _save_jpg(im_ant, "z4_alucobond_anthracite.jpg")

    # 12d. Photorealistic Architectural Curtain-Wall Glazing (Cineplex #97: natural multi-octave FBM clouds, crisp opposite street/tree reflection & dark smoked foyer interior — 0 cartoon shapes!)
    yy_g, xx_g = np.mgrid[0:512, 0:512].astype(np.float32)
    tv_g = yy_g / 511.0
    tu_g = xx_g / 511.0

    # Multi-octave procedural FBM cloud field for crisp natural sky reflection in upper glass
    fbm_c = np.zeros((512, 512), dtype=np.float32)
    for oct_f, amp_f, ph_x, ph_y in [(2.0, 0.46, 0.4, 1.1), (4.0, 0.28, 1.9, 0.7), (8.0, 0.16, 3.1, 2.4), (16.0, 0.08, 0.8, 4.2), (32.0, 0.04, 2.2, 1.5)]:
        fbm_c += amp_f * (
            np.sin(tu_g * oct_f * 2.0 * math.pi + ph_x + 0.5 * np.cos(tv_g * oct_f * math.pi))
            * np.cos(tv_g * oct_f * 2.4 * math.pi + ph_y)
        )
    cloud_m = np.clip(0.52 + 0.58 * fbm_c, 0.0, 1.0) ** 1.45

    # Upper sky zone (tv < 0.46), sharp horizon architectural reflection (0.36..0.54), dark smoked foyer/paver reflection (tv > 0.52)
    sky_w = np.clip((0.48 - tv_g) / 0.10, 0.0, 1.0)
    soffit_sh = np.clip((0.055 - tv_g) / 0.045, 0.0, 1.0)
    r_cg = (58.0 + 92.0 * tv_g + 76.0 * cloud_m) * sky_w + 24.0 * (1.0 - sky_w)
    g_cg = (82.0 + 88.0 * tv_g + 72.0 * cloud_m) * sky_w + 27.0 * (1.0 - sky_w)
    b_cg = (114.0 + 76.0 * tv_g + 64.0 * cloud_m) * sky_w + 31.0 * (1.0 - sky_w)
    r_cg *= (1.0 - 0.68 * soffit_sh)
    g_cg *= (1.0 - 0.68 * soffit_sh)
    b_cg *= (1.0 - 0.66 * soffit_sh)

    # Sharp rectilinear opposite building skyline + organic fractal autumn tree reflection along horizon (tv = 0.31..0.52)
    bldg_h = np.where((tu_g > 0.52) & (tu_g < 0.88), 0.33, np.where((tu_g > 0.06) & (tu_g < 0.42), 0.37, 0.42))
    in_bldg = (tv_g >= bldg_h) & (tv_g <= 0.52)
    rib_band = (np.sin(tv_g * 512.0 * 2.0 * math.pi / 15.0) > 0.25)
    r_cg = np.where(in_bldg, np.where(rib_band, 54.0, 34.0), r_cg)
    g_cg = np.where(in_bldg, np.where(rib_band, 58.0, 37.0), g_cg)
    b_cg = np.where(in_bldg, np.where(rib_band, 64.0, 42.0), b_cg)

    # Organic leafy boulevard tree reflection clusters (high-frequency foliage texture, 0 cartoon ovals!)
    leaf_hf = 0.5 + 0.5 * np.sin(xx_g * 0.42) * np.cos(yy_g * 0.48) + 0.35 * np_rng.normal(0.0, 1.0, (512, 512))
    for t_u0, t_v0, t_ru, t_rv in [(0.24, 0.41, 0.09, 0.09), (0.72, 0.40, 0.10, 0.10)]:
        dist_t = ((tu_g - t_u0) / t_ru) ** 2 + ((tv_g - t_v0) / t_rv) ** 2
        in_tr = (dist_t < (0.75 + 0.38 * fbm_c)) & (leaf_hf > 0.22)
        r_cg = np.where(in_tr, 38.0 + 16.0 * leaf_hf, r_cg)
        g_cg = np.where(in_tr, 44.0 + 18.0 * leaf_hf, g_cg)
        b_cg = np.where(in_tr, 30.0 + 10.0 * leaf_hf, b_cg)

    # Lower half (tv = 0.52..1.0): subtle diagonal reflected block-paver courses + soft warm interior ceiling downlights & dark structural mullions
    paver_diag = 0.5 + 0.5 * np.sin((xx_g * 0.55 + yy_g * 1.15) * 2.0 * math.pi / 22.0)
    low_m = np.clip((tv_g - 0.52) / 0.06, 0.0, 1.0)
    downlights = np.exp(-((tv_g - 0.69) / 0.025) ** 2) * (np.cos(tu_g * 8.0 * 2.0 * math.pi) > 0.55).astype(np.float32)
    vert_post = ((np.abs((tu_g * 4.0) - np.round(tu_g * 4.0)) < 0.028) & (tv_g > 0.55)).astype(np.float32)
    r_cg += low_m * (7.0 * paver_diag + 32.0 * downlights + 12.0 * vert_post)
    g_cg += low_m * (7.0 * paver_diag + 27.0 * downlights + 13.0 * vert_post)
    b_cg += low_m * (7.0 * paver_diag + 18.0 * downlights + 14.0 * vert_post)

    im_cg = Image.fromarray(np.clip(np.stack([r_cg, g_cg, b_cg], axis=-1) + np_rng.normal(0.0, 1.6, (512, 512, 3)), 12, 218).astype(np.uint8))
    d_cg = ImageDraw.Draw(im_cg)
    # Crisp dark inner structural glass edge gaskets
    for xm_i in (0, 255, 510):
        d_cg.rectangle([xm_i, 0, xm_i + 2, 511], fill=(15, 17, 20))
    for ym_i in (0, 170, 340, 509):
        d_cg.rectangle([0, ym_i, 511, ym_i + 2], fill=(16, 18, 22))
    _save_jpg(im_cg, "z4_cineplex_glass.jpg")

    # 12e. High-Contrast German Concrete Rectangular Interlocking Block Pavers (Kirchbaunaer & FEA medians/lay-bys/Radweg!)
    im_mb = Image.new("RGB", (512, 512), (28, 27, 26))
    d_mb = ImageDraw.Draw(im_mb)
    bw_m, bh_m = 64, 32
    for r_i in range(512 // bh_m + 1):
        off_x = (bw_m // 2) if (r_i % 2 == 1) else 0
        for c_i in range(-1, 512 // bw_m + 2):
            x0_b = c_i * bw_m + off_x
            y0_b = r_i * bh_m
            v_b = rng.randint(122, 164)
            w_b = rng.randint(-4, 8)
            col_b = (v_b + w_b, v_b + w_b // 2, v_b - 3)
            hl_b = (min(204, col_b[0] + 18), min(204, col_b[1] + 18), min(200, col_b[2] + 15))
            sh_b = (max(36, col_b[0] - 28), max(36, col_b[1] - 28), max(34, col_b[2] - 28))
            d_mb.rectangle([x0_b + 3, y0_b + 3, x0_b + bw_m - 3, y0_b + bh_m - 3], fill=col_b)
            d_mb.line([(x0_b + 3, y0_b + 3), (x0_b + bw_m - 4, y0_b + 3)], fill=hl_b, width=1)
            d_mb.line([(x0_b + 3, y0_b + bh_m - 3), (x0_b + bw_m - 3, y0_b + bh_m - 3)], fill=sh_b, width=1)
    arr_mb = np.array(im_mb, dtype=np.float32) + np_rng.normal(0.0, 4.5, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr_mb, 18, 212).astype(np.uint8)), "z4_median_block_de.jpg")

    # 13. 1024x1024 Crisp German Signage & StVO Atlas (PNG)
    atlas = Image.new("RGBA", (1024, 1280), (240, 240, 238, 255))
    dr = ImageDraw.Draw(atlas)

    def box_px(key):
        u0, v0, u1, v1 = Z4_SIGN_UVS[key]
        x0 = int(round(u0 * 1024))
        x1 = int(round(u1 * 1024))
        y0 = int(round((1.0 - v1) * 1280))
        y1 = int(round((1.0 - v0) * 1280))
        return (x0, y0, x1, y1)

    # CINEPLEX logo + circular reel emblem (exact step_139.png & step_139_shot_1_shot1.png: deep cobalt-blue letters + red swoosh!)
    b = box_px("cineplex_logo")
    dr.rectangle(b, fill=(22, 28, 36, 255))
    rcx_e, rcy_e = b[0] + 56, (b[1] + b[3]) // 2
    dr.ellipse([rcx_e - 42, rcy_e - 44, rcx_e + 42, rcy_e + 44], fill=(18, 72, 162, 255), outline=(216, 224, 234, 255), width=4)
    for ang_r in range(0, 360, 72):
        ar = math.radians(ang_r)
        hx = int(rcx_e + math.cos(ar) * 23)
        hy = int(rcy_e + math.sin(ar) * 24)
        dr.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], fill=(195, 206, 220, 255))
    dr.ellipse([rcx_e - 6, rcy_e - 6, rcx_e + 6, rcy_e + 6], fill=(198, 28, 34, 255))
    dr.arc([b[0] + 106, b[1] + 64, b[2] - 10, b[3] + 44], start=195, end=346, fill=(208, 30, 36, 255), width=8)
    _draw_centered(dr, (b[0] + 106, b[1] + 6, b[2] - 4, b[3] - 10), "CINEPLEX", _font(56, True), (218, 228, 242, 255))
    _draw_centered(dr, (b[0] + 104, b[1] + 4, b[2] - 6, b[3] - 12), "CINEPLEX", _font(56, True), (22, 86, 186, 255))

    b = box_px("cineplex_reel")
    dr.rectangle(b, fill=(20, 26, 34, 255))
    rcx_e, rcy_e = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
    dr.ellipse([rcx_e - 48, rcy_e - 48, rcx_e + 48, rcy_e + 48], fill=(24, 96, 188, 255), outline=(244, 248, 252, 255), width=7)
    for ang_r in range(0, 360, 60):
        ar = math.radians(ang_r)
        hx = int(rcx_e + math.cos(ar) * 26)
        hy = int(rcy_e + math.sin(ar) * 26)
        dr.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=(244, 248, 252, 255))
    dr.ellipse([rcx_e - 10, rcy_e - 10, rcx_e + 10, rcy_e + 10], fill=(216, 38, 38, 255))

    # Cineplex interior movie poster lightboxes (3 colorful cinema posters in brushed frames!)
    b = box_px("cineplex_posters")
    dr.rectangle(b, fill=(26, 30, 36, 255))
    pw_p = (b[2] - b[0] - 24) // 3
    poster_cols = [((28, 72, 138), (238, 178, 46), "KINO 1"), ((136, 28, 34), (246, 224, 176), "PREMIERE"), ((24, 96, 86), (238, 244, 248), "3D DOLBY")]
    for pi_p, (bg_p, fg_p, lbl_p) in enumerate(poster_cols):
        px0 = b[0] + 6 + pi_p * (pw_p + 6)
        px1 = px0 + pw_p
        dr.rectangle([px0, b[1] + 8, px1, b[3] - 8], fill=(*bg_p, 255), outline=(210, 214, 220, 255), width=3)
        dr.ellipse([px0 + 10, b[1] + 22, px1 - 10, b[3] - 32], fill=(*fg_p, 255))
        _draw_centered(dr, (px0, b[3] - 30, px1, b[3] - 10), lbl_p, _font(11, True), (250, 250, 250, 255))

    # SCIROCCO fascia (white letters on dark-blue backing, step_103.png)
    b = box_px("scirocco_fascia")
    dr.rectangle(b, fill=(26, 62, 128, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(228, 232, 238, 255), width=3)
    _draw_centered(dr, b, "SCIROCCO", _font(58, True), (244, 246, 250, 255))

    # Vertical HOTEL banner (Hotel Scirocco corner, step_103.png)
    b = box_px("hotel_vert")
    dr.rectangle(b, fill=(224, 228, 234, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(32, 72, 138, 255), width=4)
    for idx, ch in enumerate("HOTEL"):
        cy0 = b[1] + 12 + idx * 44
        _draw_centered(dr, (b[0], cy0, b[2], cy0 + 42), ch, _font(38, True), (26, 62, 128, 255))

    # ARAL blue canopy fascia + diamond + pulse (step_129.png)
    b = box_px("aral_fascia")
    dr.rectangle(b, fill=(10, 88, 186, 255))
    dr.rectangle([b[0], b[3] - 18, b[2], b[3]], fill=(238, 242, 248, 255))
    _draw_centered(dr, (b[0], b[1], b[2], b[3] - 16), "ARAL", _font(64, True), (255, 255, 255, 255))

    b = box_px("aral_diamond")
    dr.rectangle(b, fill=(242, 245, 248, 255))
    mx, my = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
    dr.polygon([(mx, b[1] + 6), (b[2] - 8, my), (mx, b[3] - 6), (b[0] + 8, my)], fill=(10, 88, 186, 255))
    _draw_centered(dr, b, "ARAL", _font(36, True), (255, 255, 255, 255))

    b = box_px("aral_pulse")
    dr.rectangle(b, fill=(10, 96, 194, 255))
    dr.rectangle([b[0], b[1], b[2], b[1] + 16], fill=(42, 206, 148, 255))
    _draw_centered(dr, (b[0], b[1] + 14, b[2], b[3]), "Aral pulse", _font(44, True), (255, 255, 255, 255))

    # Neue Apotheke / Nimet Markt / City Doener (step_97.png)
    b = box_px("neue_apotheke")
    dr.rectangle(b, fill=(244, 204, 34, 255))
    dr.rectangle([b[0] + 8, b[1] + 14, b[0] + 74, b[3] - 14], fill=(208, 26, 30, 255))
    _draw_centered(dr, (b[0] + 8, b[1] + 14, b[0] + 74, b[3] - 14), "A", _font(54, True), (255, 255, 255, 255))
    _draw_centered(dr, (b[0] + 78, b[1], b[2], b[3]), "NEUE APOTHEKE", _font(30, True), (24, 32, 42, 255))

    b = box_px("nimet_markt")
    dr.rectangle(b, fill=(22, 74, 168, 255))
    dr.rectangle([b[0], b[3] - 24, b[2], b[3]], fill=(204, 34, 34, 255))
    _draw_centered(dr, (b[0], b[1], b[2], b[3] - 22), "NIMET MARKT", _font(40, True), (250, 248, 240, 255))

    b = box_px("city_doener")
    dr.rectangle(b, fill=(242, 198, 28, 255))
    dr.rectangle([b[0], b[1], b[2], b[1] + 14], fill=(196, 34, 28, 255))
    _draw_centered(dr, (b[0], b[1] + 12, b[2], b[3]), "CITY DOENER", _font(32, True), (156, 22, 20, 255))

    # Hotel Baunataler Hof / Baeckerei Doering / Feinbaeckerei Doehne (step_41.png)
    b = box_px("baunataler_hof")
    dr.rectangle(b, fill=(240, 234, 218, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(98, 56, 32, 255), width=4)
    _draw_centered(dr, b, "Hotel Baunataler Hof", _font(30, True), (72, 42, 24, 255))

    b = box_px("baeckerei_doering")
    dr.rectangle(b, fill=(244, 238, 226, 255))
    dr.rectangle([b[0], b[1], b[2], b[1] + 14], fill=(154, 46, 34, 255))
    _draw_centered(dr, (b[0], b[1] + 12, b[2], b[3]), "Grillhof / Baeckerei Doering", _font(24, True), (52, 34, 24, 255))

    b = box_px("doehne_yellow")
    dr.rectangle(b, fill=(244, 204, 36, 255))
    _draw_centered(dr, b, "Baeckerei Doehne", _font(21, True), (82, 36, 18, 255))

    # Duenya Doener / WingTsun Rosi Pink / Augenarzt
    b = box_px("duenya_doener")
    dr.rectangle(b, fill=(178, 46, 30, 255))
    _draw_centered(dr, b, "DUENYA DOENER", _font(32, True), (252, 236, 180, 255))

    b = box_px("wingtsun_rosi")
    dr.rectangle(b, fill=(40, 44, 52, 255))
    dr.rectangle([b[0], b[3] - 20, b[2], b[3]], fill=(208, 72, 134, 255))
    _draw_centered(dr, (b[0], b[1], b[2], b[3] - 18), "WingTsun / Rosi Pink", _font(26, True), (246, 244, 240, 255))

    b = box_px("augenarzt")
    dr.rectangle(b, fill=(224, 228, 230, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(46, 114, 168, 255), width=4)
    _draw_centered(dr, b, "AUGENARZT", _font(44, True), (36, 78, 128, 255))

    # Stadthalle / MONOS / Babylon Grill / Eiscafe Cellino
    b = box_px("stadthalle_sign")
    dr.rectangle(b, fill=(58, 62, 68, 255))
    _draw_centered(dr, b, "STADTHALLE", _font(40, True), (242, 242, 238, 255))

    b = box_px("monos_logo")
    dr.rectangle(b, fill=(38, 42, 48, 255))
    _draw_centered(dr, b, "MONOS", _font(46, True), (236, 236, 232, 255))

    b = box_px("babylon_grill")
    dr.rectangle(b, fill=(146, 32, 26, 255))
    _draw_centered(dr, b, "BABYLON GRILL", _font(24, True), (248, 224, 152, 255))

    b = box_px("eiscafe_cellino")
    dr.rectangle(b, fill=(246, 242, 232, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(34, 108, 64, 255), width=4)
    _draw_centered(dr, b, "Eiscafe Cellino", _font(26, True), (176, 36, 32, 255))

    # Raiffeisenbank / Lattemann / Scirocco front banner / Bus map vitrine
    b = box_px("raiffeisenbank")
    dr.rectangle(b, fill=(18, 66, 148, 255))
    dr.rectangle([b[0], b[1], b[2], b[1] + 18], fill=(240, 142, 24, 255))
    _draw_centered(dr, (b[0], b[1] + 16, b[2], b[3]), "Raiffeisenbank", _font(30, True), (255, 255, 255, 255))

    b = box_px("lattemann_shop")
    dr.rectangle(b, fill=(36, 102, 174, 255))
    _draw_centered(dr, b, "Lattemann / Laptopklinik", _font(17, True), (248, 248, 248, 255))

    b = box_px("scirocco_banner")
    dr.rectangle(b, fill=(68, 34, 24, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(222, 198, 154, 255), width=3)
    _draw_centered(dr, b, "SCIROCCO Restaurant", _font(18, True), (246, 236, 212, 255))

    b = box_px("bus_map_vitrine")
    dr.rectangle(b, fill=(26, 78, 166, 255))
    dr.rectangle([b[0] + 10, b[1] + 10, b[2] - 10, b[3] - 10], fill=(238, 242, 246, 255))
    dr.rectangle([b[0] + 16, b[1] + 18, b[2] - 16, b[1] + 62], fill=(26, 78, 166, 255))
    _draw_centered(dr, (b[0] + 16, b[1] + 18, b[2] - 16, b[1] + 62), "NVV Baunatal", _font(18, True), (255, 255, 255, 255))
    dr.rectangle([b[0] + 20, b[1] + 74, b[2] - 20, b[3] - 24], fill=(198, 218, 204, 255))
    dr.line([(b[0] + 28, b[1] + 105), (b[2] - 28, b[3] - 50)], fill=(210, 46, 46, 255), width=5)
    dr.line([(b[0] + 35, b[3] - 45), (b[2] - 25, b[1] + 95)], fill=(28, 92, 186, 255), width=5)

    # StVO signs row
    b = box_px("bus_h")
    dr.rectangle(b, fill=(246, 204, 26, 255))
    dr.ellipse([b[0] + 10, b[1] + 10, b[2] - 10, b[3] - 10], fill=(246, 204, 26, 255), outline=(22, 114, 54, 255), width=10)
    _draw_centered(dr, b, "H", _font(56, True), (22, 114, 54, 255))

    b = box_px("z215_roundabout")
    dr.rectangle(b, fill=(240, 240, 238, 0))
    dr.ellipse([b[0] + 6, b[1] + 6, b[2] - 6, b[3] - 6], fill=(16, 86, 176, 255), outline=(255, 255, 255, 255), width=5)
    for st_deg in (10, 130, 250):
        dr.arc([b[0] + 24, b[1] + 24, b[2] - 24, b[3] - 24], start=st_deg, end=st_deg + 80, fill=(255, 255, 255, 255), width=8)

    b = box_px("z350_crosswalk")
    dr.rectangle(b, fill=(16, 86, 176, 255))
    mx = (b[0] + b[2]) // 2
    dr.polygon([(mx, b[1] + 14), (b[2] - 14, b[3] - 14), (b[0] + 14, b[3] - 14)], fill=(255, 255, 255, 255))
    dr.rectangle([mx - 10, b[1] + 44, mx + 10, b[3] - 22], fill=(28, 30, 34, 255))

    b = box_px("z314_parking")
    dr.rectangle(b, fill=(16, 86, 176, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(255, 255, 255, 255), width=4)
    _draw_centered(dr, b, "P", _font(72, True), (255, 255, 255, 255))

    b = box_px("z625_chevron")
    dr.rectangle(b, fill=(250, 250, 248, 255))
    for cx0 in range(b[0] + 10, b[2] - 20, 48):
        cy_m = (b[1] + b[3]) // 2
        dr.polygon([(cx0, b[1] + 8), (cx0 + 24, b[1] + 8), (cx0 + 42, cy_m), (cx0 + 24, b[3] - 8), (cx0, b[3] - 8), (cx0 + 18, cy_m)],
                   fill=(18, 86, 176, 255))

    b = box_px("aral_prices")
    dr.rectangle(b, fill=(12, 74, 162, 255))
    dr.rectangle([b[0] + 6, b[1] + 12, b[2] - 6, b[1] + 54], fill=(18, 24, 34, 255))
    dr.rectangle([b[0] + 6, b[1] + 62, b[2] - 6, b[3] - 12], fill=(18, 24, 34, 255))
    _draw_centered(dr, (b[0] + 6, b[1] + 12, b[2] - 6, b[1] + 54), "E10 1.78", _font(18, True), (242, 224, 62, 255))
    _draw_centered(dr, (b[0] + 6, b[1] + 62, b[2] - 6, b[3] - 12), "DSL 1.66", _font(18, True), (242, 224, 62, 255))

    # SHELL pecten emblem, canopy fascia & tall Shell price totem (step_109_shot_1_shot1.png!)
    def _draw_shell_pecten(cx_s, cy_s, rad_s):
        dr.polygon([
            (cx_s - rad_s, cy_s + int(rad_s * 0.15)),
            (cx_s - int(rad_s * 0.85), cy_s - int(rad_s * 0.65)),
            (cx_s, cy_s - rad_s),
            (cx_s + int(rad_s * 0.85), cy_s - int(rad_s * 0.65)),
            (cx_s + rad_s, cy_s + int(rad_s * 0.15)),
            (cx_s + int(rad_s * 0.45), cy_s + int(rad_s * 0.85)),
            (cx_s - int(rad_s * 0.45), cy_s + int(rad_s * 0.85)),
        ], fill=(221, 29, 33, 255))
        r_in = int(rad_s * 0.74)
        dr.polygon([
            (cx_s - r_in, cy_s + int(r_in * 0.12)),
            (cx_s - int(r_in * 0.82), cy_s - int(r_in * 0.62)),
            (cx_s, cy_s - r_in),
            (cx_s + int(r_in * 0.82), cy_s - int(r_in * 0.62)),
            (cx_s + r_in, cy_s + int(r_in * 0.12)),
            (cx_s + int(r_in * 0.38), cy_s + int(r_in * 0.75)),
            (cx_s - int(r_in * 0.38), cy_s + int(r_in * 0.75)),
        ], fill=(255, 213, 0, 255))
        for ang_f in (-52, -26, 0, 26, 52):
            ar_f = math.radians(ang_f - 90)
            dr.line([(cx_s, cy_s + int(r_in * 0.65)),
                     (cx_s + int(math.cos(ar_f) * r_in * 0.92), cy_s + int(math.sin(ar_f) * r_in * 0.92))],
                    fill=(221, 29, 33, 255), width=3)

    b = box_px("shell_pecten")
    dr.rectangle(b, fill=(248, 248, 246, 255))
    dr.rectangle([b[0] + 4, b[1] + 4, b[2] - 4, b[3] - 4], outline=(221, 29, 33, 255), width=4)
    _draw_shell_pecten((b[0] + b[2]) // 2, (b[1] + b[3]) // 2, min(b[2] - b[0], b[3] - b[1]) // 2 - 12)

    b = box_px("shell_fascia")
    dr.rectangle(b, fill=(255, 213, 0, 255))
    dr.rectangle([b[0], b[3] - 24, b[2], b[3]], fill=(221, 29, 33, 255))
    dr.rectangle([b[0], b[1], b[2], b[1] + 10], fill=(248, 248, 246, 255))
    _draw_shell_pecten(b[0] + 38, (b[1] + b[3] - 12) // 2, 26)
    _draw_centered(dr, (b[0] + 68, b[1] + 10, b[2] - 6, b[3] - 24), "Shell", _font(32, True), (221, 29, 33, 255))

    b = box_px("shell_totem")
    dr.rectangle(b, fill=(245, 245, 242, 255))
    dr.rectangle([b[0], b[1], b[2], b[1] + 108], fill=(250, 250, 248, 255))
    _draw_shell_pecten((b[0] + b[2]) // 2, b[1] + 54, 42)
    dr.rectangle([b[0] + 6, b[1] + 112, b[2] - 6, b[1] + 292], fill=(221, 29, 33, 255))
    for ri_p, (lbl_s, pr_s) in enumerate([("Diesel", "1.65"), ("Super E10", "1.75"), ("Super", "1.81"), ("V-Power", "1.99")]):
        ry0 = b[1] + 120 + ri_p * 42
        dr.rectangle([b[0] + 12, ry0, b[2] - 12, ry0 + 34], fill=(26, 28, 32, 255))
        _draw_centered(dr, (b[0] + 14, ry0, b[2] - 14, ry0 + 34), f"{lbl_s[:5]} {pr_s}", _font(15, True), (248, 232, 92, 255))
    dr.rectangle([b[0] + 6, b[1] + 298, b[2] - 6, b[3] - 8], fill=(255, 213, 0, 255))
    _draw_centered(dr, (b[0] + 8, b[1] + 302, b[2] - 8, b[3] - 10), "SELECT 24h", _font(16, True), (221, 29, 33, 255))

    # StVO Zeichen 222 Keep-Right & Maroon Pilotis Directional Fingerpost Sign (step_129_shot_1!)
    b = box_px("z222_keepright")
    dr.rectangle(b, fill=(14, 78, 166, 255))
    # Crisp circular blue disc with clean white ring (square pixel box -> true round 3D disc, zero oval squash!)
    bw_s = b[2] - b[0]
    bh_s = b[3] - b[1]
    rad_s = min(bw_s, bh_s) * 0.5 - 3
    cxs = 0.5 * (b[0] + b[2])
    cys = 0.5 * (b[1] + b[3])
    dr.ellipse([cxs - rad_s, cys - rad_s, cxs + rad_s, cys + rad_s], fill=(14, 78, 166, 255), outline=(252, 252, 250, 255), width=5)
    # Bold white diagonal keep-right arrow (upper-left -> lower-right with crisp triangular head)
    ax0, ay0 = cxs - rad_s * 0.52, cys - rad_s * 0.52
    ax1, ay1 = cxs + rad_s * 0.34, cys + rad_s * 0.34
    dr.line([(ax0, ay0), (ax1, ay1)], fill=(252, 252, 250, 255), width=max(6, int(round(rad_s * 0.20))))
    # Perpendicular triangle arrowhead centered on tip (ax1,ay1) along diagonal direction
    ux, uy = 0.70710678, 0.70710678
    px_, py_ = -uy, ux
    tipx, tipy = cxs + rad_s * 0.62, cys + rad_s * 0.62
    base_cx, base_cy = tipx - ux * rad_s * 0.40, tipy - uy * rad_s * 0.40
    hw_a = rad_s * 0.27
    dr.polygon([
        (tipx, tipy),
        (base_cx + px_ * hw_a, base_cy + py_ * hw_a),
        (base_cx + ux * rad_s * 0.10, base_cy + uy * rad_s * 0.10),
        (base_cx - px_ * hw_a, base_cy - py_ * hw_a),
    ], fill=(252, 252, 250, 255))

    b = box_px("pilotis_dir_sign")
    dr.rectangle(b, fill=(138, 28, 42, 255))
    dr.rectangle([b[0] + 3, b[1] + 3, b[2] - 3, b[3] - 3], outline=(244, 240, 236, 255), width=2)
    for idx_d, txt_d in enumerate(["Rathaus ->", "Stadthalle", "Marktplatz"]):
        ry_d = b[1] + 8 + idx_d * 34
        dr.line([(b[0] + 4, ry_d + 32), (b[2] - 4, ry_d + 32)], fill=(244, 240, 236, 255), width=2)
        _draw_centered(dr, (b[0] + 6, ry_d, b[2] - 6, ry_d + 30), txt_d, _font(13, True), (250, 248, 244, 255))

    # German Red/White Hydrant Marker Plate + Blue Water Valve Plate (#89, step_109_shot_1!)
    b = box_px("hydrant_plate")
    dr.rectangle(b, fill=(248, 248, 246, 255))
    dr.rectangle([b[0] + 2, b[1] + 2, b[2] - 2, b[3] - 2], outline=(212, 28, 30, 255), width=6)
    cy_h = (b[1] + b[3]) // 2 + 2
    mx_h = (b[0] + b[2]) // 2
    dr.line([(b[0] + 8, cy_h), (b[2] - 8, cy_h)], fill=(24, 26, 30, 255), width=2)
    dr.line([(mx_h, cy_h), (mx_h, b[3] - 7)], fill=(24, 26, 30, 255), width=2)
    _draw_centered(dr, (b[0] + 6, b[1] + 5, b[2] - 6, cy_h - 1), "H 100", _font(14, True), (22, 24, 28, 255))
    _draw_centered(dr, (b[0] + 4, cy_h + 1, mx_h - 1, b[3] - 5), "8,4", _font(11, True), (22, 24, 28, 255))
    _draw_centered(dr, (mx_h + 1, cy_h + 1, b[2] - 4, b[3] - 5), "2,1", _font(11, True), (22, 24, 28, 255))

    b = box_px("water_blue_plate")
    dr.rectangle(b, fill=(18, 82, 168, 255))
    dr.rectangle([b[0] + 2, b[1] + 2, b[2] - 2, b[3] - 2], outline=(242, 246, 250, 255), width=3)
    _draw_centered(dr, (b[0] + 4, b[1] + 4, b[2] - 4, (b[1] + b[3]) // 2), "S 150", _font(13, True), (246, 248, 252, 255))
    _draw_centered(dr, (b[0] + 4, (b[1] + b[3]) // 2, b[2] - 4, b[3] - 4), "3,2", _font(11, True), (246, 248, 252, 255))

    # German StVO Zusatzzeichen 1010-58 (PKW silhouette) + 1040-32 (Parkscheibe 2 Std.) sub-plates (#91, step_109!)
    b = box_px("z1010_pkw_disc")
    dr.rectangle(b, fill=(248, 248, 246, 255))
    ym_s = (b[1] + b[3]) // 2
    dr.rectangle([b[0] + 2, b[1] + 2, b[2] - 2, ym_s - 2], outline=(28, 30, 34, 255), width=2)
    dr.rectangle([b[0] + 2, ym_s + 2, b[2] - 2, b[3] - 2], outline=(28, 30, 34, 255), width=2)
    # Crisp black passenger car silhouette in top sub-plate
    cx_c, cy_c = (b[0] + b[2]) // 2, (b[1] + ym_s) // 2 + 2
    dr.rectangle([cx_c - 32, cy_c - 3, cx_c + 32, cy_c + 6], fill=(20, 22, 26, 255))
    dr.polygon([(cx_c - 20, cy_c - 3), (cx_c - 11, cy_c - 11), (cx_c + 13, cy_c - 11), (cx_c + 22, cy_c - 3)], fill=(20, 22, 26, 255))
    dr.ellipse([cx_c - 24, cy_c + 2, cx_c - 12, cy_c + 11], fill=(20, 22, 26, 255))
    dr.ellipse([cx_c + 12, cy_c + 2, cx_c + 24, cy_c + 11], fill=(20, 22, 26, 255))
    # Blue Parkscheibe disc + '2 Std.' in bottom sub-plate
    dr.rectangle([b[0] + 10, ym_s + 5, b[0] + 34, b[3] - 5], fill=(16, 86, 176, 255))
    dr.ellipse([b[0] + 14, ym_s + 8, b[0] + 30, b[3] - 8], fill=(248, 248, 246, 255))
    _draw_centered(dr, (b[0] + 38, ym_s + 3, b[2] - 6, b[3] - 3), "2 Std.", _font(15, True), (20, 22, 26, 255))

    # Round 2: DOMUS & Sparda-Bank fascia signs on expanded y=1030..1148 atlas strip
    b = box_px("sparda")
    dr.rectangle(b, fill=(198, 28, 34, 255))
    dr.rectangle([b[0], b[1], b[2], b[3]], outline=(248, 248, 246, 255), width=4)
    _draw_centered(dr, b, "Sparda-Bank", _font(34, True), (255, 255, 255, 255))

    b = box_px("domus")
    dr.rectangle(b, fill=(24, 26, 30, 255))
    dr.rectangle([b[0], b[1], b[2], b[3]], outline=(214, 176, 92, 255), width=4)
    _draw_centered(dr, b, "DOMUS", _font(46, True), (246, 240, 224, 255))

    _save_png(atlas, "z4_signs_atlas.png")
    print(f"Generated 15 baseline JPEG/PNG textures in {TEX_DIR}")


if __name__ == "__main__":
    generate_all()
