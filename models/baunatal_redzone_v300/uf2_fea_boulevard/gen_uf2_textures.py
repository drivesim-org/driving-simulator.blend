#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates custom ultra-fidelity textures for UF-2 (Friedrich-Ebert-Allee Boulevard):
  - Crisp 1024x1024 RGBA signage & StVO atlas (uf2_signs_atlas.png)
  - Two bespoke 512x512 RGBA alpha-MASK botanical foliage cards:
      * uf2_botanical_privet_512.png  (clipped German Formhecke privet for #9-#17)
      * uf2_botanical_shrub_512.png   (airy feathery wild green shrub border for EAM #3)
  - Normal-mapped helper textures:
      * uf2_pvc_fence_weave.jpg / uf2_pvc_fence_nor.jpg
      * uf2_dark_siding_diff.jpg / uf2_dark_siding_nor.jpg
      * uf2_garage_door_steel.jpg / uf2_garage_door_nor.jpg
      * uf2_solar_pv.jpg / uf2_solar_pv_nor.jpg
      * uf2_second_home_mural.jpg
      * uf2_red_clay_tennis.jpg
      * uf2_manhole_castiron.jpg
      * uf2_rolladen_slats.jpg / uf2_rolladen_nor.jpg
Strictly baseline SOF0 JPEG / optimized PNG, 0 WebP, 0 Cyrillic.
"""

import math
import os
import random
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFilter, ImageFont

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


def _save_jpg(im, name, quality=86):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(p, "rb") as f:
        assert b"\xff\xc2" not in f.read(), f"SOF2 detected in {name}"
    return p


def _save_png(im, name):
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True)
    return p


def _height_to_normal_jpg(h_arr, name, strength=2.6):
    """Convert a 2D float heightfield [0..1] into an OpenGL tangent-space normal map."""
    gx = np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)
    gy = np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(h_arr)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([
        (nx * inv * 0.5 + 0.5) * 255.0,
        (ny * inv * 0.5 + 0.5) * 255.0,
        (nz * inv * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    return _save_jpg(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), name, quality=88)


# OpenGL/glTF UV rects (u0, v0_bottom, u1, v1_top) on 1024x1024 atlas
UF2_SIGN_UVS = {
    # Row 0 (y=0..256 -> v=0.75..1.00)
    "polizei_fascia":    (0.01, 0.76, 0.49, 0.99),
    "polizei_monument":  (0.51, 0.76, 0.74, 0.99),
    "aldi_logo":         (0.76, 0.76, 0.99, 0.99),
    # Row 1 (y=256..512 -> v=0.50..0.75)
    "eam_logo":          (0.01, 0.51, 0.24, 0.74),
    "musikschule":       (0.26, 0.51, 0.74, 0.74),
    "hotel_yellow":      (0.76, 0.51, 0.99, 0.74),
    "z215_rbt":          (0.76, 0.51, 0.99, 0.74),
    # Row 2 (y=512..704 -> v=0.3125..0.50)
    "blue_poster":       (0.01, 0.32, 0.19, 0.49),
    "sign_back_metal":   (0.21, 0.32, 0.37, 0.49),
    "stadthalle":        (0.39, 0.32, 0.56, 0.49),
    "rbt_chevron":       (0.39, 0.32, 0.56, 0.49),
    "best_western":      (0.58, 0.32, 0.74, 0.49),
    "white_util_sign":   (0.58, 0.32, 0.74, 0.49),
    "street_sign_white": (0.76, 0.39, 0.99, 0.49),
    "house_num_9":       (0.76, 0.32, 0.87, 0.38),
    "z30_zone":          (0.88, 0.32, 0.99, 0.38),
    # Row 3 (y=704..864 -> v=0.15625..0.3125)
    "bus_timetable":     (0.01, 0.165, 0.24, 0.305),
    "second_home_totem": (0.26, 0.165, 0.49, 0.305),
    "z283_nostop":       (0.51, 0.165, 0.62, 0.305),
    "z205_yield":        (0.63, 0.165, 0.74, 0.305),
    "cycle_bike":        (0.76, 0.165, 0.99, 0.305),
    # Row 4 (y=864..1024 -> v=0.00..0.15625)
    "p4_sign":           (0.01, 0.01, 0.12, 0.15),
    "p2_sign":           (0.13, 0.01, 0.24, 0.15),
    "bus_h":             (0.26, 0.01, 0.37, 0.15),
    "z222":              (0.38, 0.01, 0.49, 0.15),
    "z314_p":            (0.51, 0.01, 0.62, 0.15),
    "z306_prio":         (0.63, 0.01, 0.74, 0.15),
    "z350_walk":         (0.76, 0.01, 0.87, 0.15),
    "p_arrow_sub":       (0.88, 0.01, 0.99, 0.15),
}


def generate_botanical_privet_png():
    """
    Fine tight box-clipped German privet/boxwood (Liguster/Buchsbaum) micro-leaf card (512x512 RGBA)
    matching step_32_shot_1.png: fine micro-leaves (ZERO oversized cabbage leaves!), rich dark olive
    interior depth + warm sunlit olive-green tips.
    """
    rng = random.Random(202612131)
    W = 512
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Shaded woody twig interior
    for _ in range(36):
        x0, y0 = rng.randint(105, 405), rng.randint(105, 405)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(55, 160)
        dr.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)],
                fill=(38, 34, 22, 255), width=rng.randint(2, 4))

    # 1550 fine tight clipped boxwood/privet micro-leaves
    for i in range(1550):
        depth = i / 1550.0
        r = rng.triangular(0, 238, 114 if depth < 0.55 else 162)
        ang = rng.uniform(0, math.tau)
        cx = W * 0.5 + math.cos(ang) * r
        cy = W * 0.5 + math.sin(ang) * r
        leaf_ang = ang + rng.uniform(-1.35, 1.35)
        L = rng.uniform(7.5, 15.5)
        wid = L * rng.uniform(0.44, 0.60)
        ca, sa = math.cos(leaf_ang), math.sin(leaf_ang)
        px, py = -sa, ca
        pts = [
            (cx - ca * L * 0.50, cy - sa * L * 0.50),
            (cx - ca * L * 0.08 + px * wid, cy - sa * L * 0.08 + py * wid),
            (cx + ca * L * 0.54, cy + sa * L * 0.54),
            (cx - ca * L * 0.08 - px * wid, cy - sa * L * 0.08 - py * wid),
        ]
        g = int(42 + depth * 76 + rng.randint(-9, 13))
        rv = int(g * rng.uniform(0.68, 0.86))
        bv = int(g * rng.uniform(0.24, 0.36))
        col = (max(16, min(205, rv)), max(22, min(210, g)), max(10, min(110, bv)), 255)
        dr.polygon(pts, fill=col)
    _save_png(im, "uf2_botanical_privet_512.png")


def generate_botanical_shrub_png():
    """
    Dense rounded ornamental street shrub micro-leaf cluster card (512x512 RGBA).
    Fills ~78% of the card radius with lush overlapping natural olive-green oval leaves
    (ZERO thin dark protruding twig spikes, ZERO sparse gaps revealing interior core!).
    """
    rng = random.Random(202612132)
    W = 512
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Subtle short woody stems entirely tucked INSIDE the dense leaf mass (never protruding!)
    for _ in range(28):
        x0, y0 = rng.randint(195, 315), rng.randint(195, 315)
        ang = rng.uniform(0, math.tau)
        ln = rng.uniform(35, 95)
        x1 = max(125, min(387, x0 + math.cos(ang) * ln))
        y1 = max(125, min(387, y0 + math.sin(ang) * ln))
        dr.line([(x0, y0), (x1, y1)], fill=(48, 52, 26, 255), width=rng.randint(2, 3))

    # 1900 lush overlapping oval leaves forming a full rounded organic bush cluster
    for i in range(1900):
        depth = i / 1900.0
        r = rng.triangular(18, 232, 128 if depth < 0.55 else 176)
        ang = rng.uniform(0, math.tau)
        cx = W * 0.5 + math.cos(ang) * r
        cy = W * 0.5 + math.sin(ang) * r
        leaf_ang = ang + rng.uniform(-1.25, 1.25)
        L = rng.uniform(11.0, 22.0)
        wid = L * rng.uniform(0.42, 0.62)
        ca, sa = math.cos(leaf_ang), math.sin(leaf_ang)
        px, py = -sa, ca
        pts = [
            (cx - ca * L * 0.48, cy - sa * L * 0.48),
            (cx - ca * L * 0.06 + px * wid, cy - sa * L * 0.06 + py * wid),
            (cx + ca * L * 0.52, cy + sa * L * 0.52),
            (cx - ca * L * 0.06 - px * wid, cy - sa * L * 0.06 - py * wid),
        ]
        # Natural deep-to-mid olive bush green (no neon chartreuse cast)
        g = int(54 + depth * 84 + rng.randint(-10, 14))
        rv = int(g * rng.uniform(0.72, 0.88))
        bv = int(g * rng.uniform(0.24, 0.38))
        col = (max(18, min(176, rv)), max(28, min(186, g)), max(10, min(96, bv)), 255)
        dr.polygon(pts, fill=col)
    _save_png(im, "uf2_botanical_shrub_512.png")


def generate_bordstein_granit_de_textures():
    """
    Generate crisp neutral cool-grey flamed German granite curbstone PBR textures
    (BordsteinGranitDE standard for UF-2 FEA curbs):
      - 256x256 baseline SOF0 diffuse, tangent-space normal, roughness maps
      - Neutral cool-grey flamed granite (mean RGB ~ [152, 155, 160], ZERO brown/beige cast)
      - 1.0 m stone joint grooves along V boundary (matches UF-2 curb ribbon UVs)
      - Subtle sawn top-front bevel highlight along U=0 edge
    """
    W = 256
    rng_g = np.random.default_rng(7501)
    arr = np.full((W, W, 3), [158.0, 161.0, 166.0], dtype=np.float32)

    coarse = rng_g.normal(0.0, 8.5, size=(W // 4, W // 4))
    coarse_im = Image.fromarray(np.clip(coarse * 8.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
    coarse_up = np.asarray(coarse_im.resize((W, W), Image.Resampling.BILINEAR), dtype=np.float32) - 128.0
    medium = rng_g.normal(0.0, 7.0, size=(W // 2, W // 2))
    medium_im = Image.fromarray(np.clip(medium * 8.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
    medium_up = np.asarray(medium_im.resize((W, W), Image.Resampling.BILINEAR), dtype=np.float32) - 128.0
    fine = rng_g.normal(0.0, 6.5, size=(W, W))
    grain = coarse_up * 0.45 + medium_up * 0.35 + fine * 0.55
    fleck = rng_g.choice([-14.0, -7.0, 0.0, 0.0, 0.0, 7.0, 13.0], size=(W, W))
    grain += fleck
    arr[:, :, 0] += grain * 1.00
    arr[:, :, 1] += grain * 1.01
    arr[:, :, 2] += grain * 1.04

    joint = np.zeros((W, W), dtype=np.float32)
    edge_hi = np.zeros((W, W), dtype=np.float32)
    for y in range(W):
        dv = min(y, W - 1 - y)
        if dv <= 3:
            joint[y, :] = 1.0 - dv / 4.2
        elif dv <= 8:
            joint[y, :] = 0.25 * (1.0 - (dv - 4) / 5.0)
        if 4 <= dv <= 10:
            edge_hi[y, :] = (1.0 - abs(dv - 6.5) / 2.5) * 11.0

    arr *= (1.0 - 0.62 * np.clip(joint, 0.0, 1.0))[:, :, None]
    arr += edge_hi[:, :, None]

    for x in range(W):
        if x <= 7:
            arr[:, x, :] += (1.0 - x / 8.0) * 12.0
        elif x <= 14:
            arr[:, x, :] += (1.0 - (x - 8) / 7.0) * 4.0
        arr[:, x, :] *= 1.015 - 0.05 * (x / float(W - 1))
        arr[:, x, :] *= 0.985 + 0.035 * math.sin(x * 0.045 + 0.8)
    arr = np.clip(arr, 18.0, 245.0)
    _save_jpg(Image.fromarray(arr.astype(np.uint8), mode="RGB"), "uf2_bordstein_granit_de_diff.jpg", quality=86)

    height = np.full((W, W), 0.5, dtype=np.float32)
    height += np.clip(grain * 0.0022, -0.025, 0.025)
    for y in range(W):
        dv = min(y, W - 1 - y)
        if dv <= 4:
            height[y, :] = 0.18 + dv * 0.065
        elif dv <= 9:
            t = (dv - 4) / 5.0
            height[y, :] = 0.44 + t * 0.06
    for x in range(W):
        if x <= 7:
            height[:, x] -= 0.14 * (1.0 - x / 8.0) ** 1.4
    gx = np.zeros_like(height)
    gy = np.zeros_like(height)
    gx[:, 1:-1] = (height[:, 2:] - height[:, :-2]) * 1.8
    gy[1:-1, :] = (height[2:, :] - height[:-2, :]) * 1.8
    nx_ = -gx
    ny_ = -gy
    nz_ = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
    nx_ *= inv_len
    ny_ *= inv_len
    nz_ *= inv_len
    n_rgb = np.stack([
        (nx_ * 0.5 + 0.5) * 255.0,
        (ny_ * 0.5 + 0.5) * 255.0,
        (nz_ * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    _save_jpg(Image.fromarray(np.clip(n_rgb, 0, 255).astype(np.uint8)), "uf2_bordstein_granit_de_nor.jpg", quality=86)

    rough = np.full((W, W), 0.80, dtype=np.float32) + np.clip(grain * 0.002, -0.05, 0.05)
    rough = np.clip(rough + np.clip(joint, 0.0, 1.0) * 0.16 - np.clip(edge_hi / 11.0, 0.0, 1.0) * 0.14, 0.45, 0.98)
    r_rgb = np.stack([rough * 255.0] * 3, axis=2)
    _save_jpg(Image.fromarray(np.clip(r_rgb, 0, 255).astype(np.uint8)), "uf2_bordstein_granit_de_rough.jpg", quality=82)


def generate_all():
    rng = random.Random(20261213)
    np_rng = np.random.default_rng(20261213)

    generate_botanical_privet_png()
    generate_botanical_shrub_png()
    generate_bordstein_granit_de_textures()

    # 1. Second Home Jugendzentrum colorful mural + warm terracotta brick/plaster (step_23_shot_1)
    im = Image.new("RGB", (1024, 512), (148, 66, 48))
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.5, (512, 1024, 1))
    im = Image.fromarray(np.clip(arr, 32, 235).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # Subtle brick courses in upper half
    for ry in range(0, 286, 14):
        d.line([(0, ry), (1024, ry)], fill=(112, 48, 36), width=1)
    # Lower 44%: colorful youth street-art mural
    d.rectangle([0, 286, 1024, 512], fill=(122, 130, 142))
    mural_cols = [
        (54, 126, 188), (228, 178, 46), (196, 62, 58), (72, 160, 114),
        (238, 234, 224), (118, 84, 168), (232, 116, 42), (46, 82, 122),
    ]
    for i in range(54):
        mx0 = rng.randint(0, 960)
        my0 = rng.randint(292, 468)
        mw = rng.randint(30, 118)
        mh = rng.randint(26, 108)
        col = rng.choice(mural_cols)
        if i % 3 == 0:
            d.polygon([(mx0, my0 + mh), (mx0 + mw // 2, my0), (mx0 + mw, my0 + mh)], fill=col)
        elif i % 3 == 1:
            d.ellipse([mx0, my0, mx0 + mw, my0 + mh], fill=col)
        else:
            d.rectangle([mx0, my0, mx0 + mw, my0 + mh], fill=col)
    d.rectangle([0, 488, 1024, 512], fill=(84, 86, 88))
    _save_jpg(im, "uf2_second_home_mural.jpg")

    # 2. Dark anthracite woven PVC privacy fence (#20/#18 FEA, step_23_shot_3: Doppelstabmattenzaun mit Sichtschutzstreifen)
    #    Fine horizontal anthracite PVC slats (~64 slats/tile) with subtle woven micro-texture & crisp groove shadow!
    im = Image.new("RGB", (512, 512), (46, 50, 54))
    d = ImageDraw.Draw(im)
    h = np.full((512, 512), 0.50, dtype=np.float32)
    sh = 8
    for r in range(512 // sh):
        y0 = r * sh
        v_slat = rng.randint(-4, 4)
        for dy_i in range(sh):
            yy = y0 + dy_i
            t = dy_i / float(sh - 1)
            if dy_i == 0:
                col = (24, 26, 30)
                h[yy, :] = 0.08
            elif dy_i == 1:
                col = (78 + v_slat, 83 + v_slat, 88 + v_slat)
                h[yy, :] = 0.92
            elif dy_i <= 5:
                col = (58 + v_slat, 62 + v_slat, 67 + v_slat)
                h[yy, :] = 0.72 - 0.06 * dy_i
            else:
                col = (34 + v_slat, 37 + v_slat, 41 + v_slat)
                h[yy, :] = 0.30
            d.line([(0, yy), (511, yy)], fill=col)
        # Subtle diagonal barbed/woven PVC micro-seam every 32 px
        for xw in range((r * 16) % 32, 512, 32):
            d.line([(xw, y0 + 1), (min(511, xw + 3), y0 + sh - 2)], fill=(36, 39, 43), width=1)
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 2.4, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 16, 140).astype(np.uint8)), "uf2_pvc_fence_weave.jpg", quality=88)
    _height_to_normal_jpg(h, "uf2_pvc_fence_nor.jpg", strength=3.6)

    # 3. Horizontal dark taupe-grey fiber-cement architectural siding (step_32_shot_1 right!) + Normal
    im = Image.new("RGB", (512, 512), (76, 74, 70))
    d = ImageDraw.Draw(im)
    h = np.full((512, 512), 0.5, dtype=np.float32)
    bh = 24
    for r in range(512 // bh + 1):
        y0 = r * bh
        y1 = min(511, y0 + bh)
        v = rng.randint(-5, 5)
        for yy in range(y0, y1):
            t = (yy - y0) / float(bh)
            shade = int(10 * (1.0 - t))
            col = (max(40, min(140, 88 + v + shade)), max(38, min(136, 85 + v + shade)), max(36, min(130, 80 + v + shade)))
            d.line([(0, yy), (511, yy)], fill=col)
            h[yy, :] = 0.25 + 0.70 * t
        d.line([(0, y0), (511, y0)], fill=(42, 40, 38), width=2)
        h[y0 : min(512, y0 + 2), :] = 0.05
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 3.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(arr, 24, 165).astype(np.uint8)), "uf2_dark_siding_diff.jpg")
    _height_to_normal_jpg(h, "uf2_dark_siding_nor.jpg", strength=3.2)

    # 4. Exterior Rolladen slatted shutter texture + Normal map (for #9 FEA step_32_shot_1!)
    im = Image.new("RGB", (256, 256), (176, 178, 175))
    d = ImageDraw.Draw(im)
    h = np.full((256, 256), 0.5, dtype=np.float32)
    for sy in range(0, 256, 10):
        d.rectangle([0, sy, 255, min(255, sy + 6)], fill=(192, 194, 190))
        if sy + 7 <= 255:
            d.rectangle([0, sy + 7, 255, min(255, sy + 9)], fill=(124, 126, 124))
        h[sy : min(256, sy + 7), :] = 0.85
        h[sy + 7 : min(256, sy + 10), :] = 0.15
    _save_jpg(im, "uf2_rolladen_slats.jpg")
    _height_to_normal_jpg(h, "uf2_rolladen_nor.jpg", strength=2.8)

    # 5. Opaque matte ribbed steel garage door (GarageDoorSteelDE, NEVER emissive!) + Normal
    im = Image.new("RGB", (512, 512), (172, 174, 172))
    d = ImageDraw.Draw(im)
    h = np.full((512, 512), 0.55, dtype=np.float32)
    for ry in range(0, 512, 24):
        d.rectangle([8, ry + 2, 504, ry + 18], fill=(184, 186, 183))
        d.line([(8, ry + 20), (504, ry + 20)], fill=(118, 120, 120), width=3)
        h[ry + 2 : min(512, ry + 19), 8:504] = 0.80
        h[ry + 19 : min(512, ry + 23), 8:504] = 0.18
    d.rectangle([0, 0, 511, 511], outline=(94, 96, 98), width=8)
    d.rectangle([238, 342, 274, 360], fill=(42, 44, 48))
    _save_jpg(im, "uf2_garage_door_steel.jpg")
    _height_to_normal_jpg(h, "uf2_garage_door_nor.jpg", strength=2.5)

    # 6. Solar PV array texture + Normal
    im = Image.new("RGB", (512, 512), (20, 36, 70))
    d = ImageDraw.Draw(im)
    h = np.full((512, 512), 0.5, dtype=np.float32)
    for gx in range(0, 512, 64):
        d.line([(gx, 0), (gx, 511)], fill=(176, 186, 200), width=4)
        h[:, max(0, gx - 2) : min(512, gx + 3)] = 0.90
        for sx in range(gx + 16, gx + 64, 16):
            d.line([(sx, 0), (sx, 511)], fill=(54, 78, 122), width=1)
    for gy in range(0, 512, 128):
        d.line([(0, gy), (511, gy)], fill=(176, 186, 200), width=4)
        h[max(0, gy - 2) : min(512, gy + 3), :] = 0.90
        for sy in range(gy + 32, gy + 128, 32):
            d.line([(0, sy), (511, sy)], fill=(54, 78, 122), width=1)
    _save_jpg(im, "uf2_solar_pv.jpg")
    _height_to_normal_jpg(h, "uf2_solar_pv_nor.jpg", strength=2.2)

    # 7. Red clay tennis court (Sandplatz, 512x1024)
    arr = np.full((1024, 512, 3), [172, 76, 50], dtype=np.float32)
    arr += np_rng.normal(0.0, 9.5, (1024, 512, 1))
    im = Image.fromarray(np.clip(arr, 112, 215).astype(np.uint8))
    d = ImageDraw.Draw(im)
    W_c, H_c = 512, 1024
    mx, my, sx, sy_s, lw = 68, 120, 104, 290, 6
    d.rectangle([mx, my, W_c - mx, H_c - my], outline=(244, 244, 240), width=lw)
    d.line([(sx, my), (sx, H_c - my)], fill=(244, 244, 240), width=lw)
    d.line([(W_c - sx, my), (W_c - sx, H_c - my)], fill=(244, 244, 240), width=lw)
    d.line([(sx, my + sy_s), (W_c - sx, my + sy_s)], fill=(244, 244, 240), width=lw)
    d.line([(sx, H_c - my - sy_s), (W_c - sx, H_c - my - sy_s)], fill=(244, 244, 240), width=lw)
    d.line([(W_c // 2, my + sy_s), (W_c // 2, H_c - my - sy_s)], fill=(244, 244, 240), width=lw)
    d.line([(W_c // 2, my), (W_c // 2, my + 18)], fill=(244, 244, 240), width=lw)
    d.line([(W_c // 2, H_c - my - 18), (W_c // 2, H_c - my)], fill=(244, 244, 240), width=lw)
    _save_jpg(im, "uf2_red_clay_tennis.jpg")

    # 8. Circular German cast-iron manhole cover (Kanaldeckel, embedded in beige median, step_58_shot_3!)
    im = Image.new("RGB", (256, 256), (176, 168, 152))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 10, 246, 246], fill=(58, 56, 54), outline=(92, 90, 86), width=8)
    d.ellipse([28, 28, 228, 228], fill=(68, 66, 63), outline=(42, 40, 38), width=5)
    for k in range(12):
        a = k * math.tau / 12.0
        d.line([(128 + 38 * math.cos(a), 128 + 38 * math.sin(a)),
                (128 + 92 * math.cos(a), 128 + 92 * math.sin(a))], fill=(46, 44, 42), width=4)
    d.ellipse([96, 96, 160, 160], fill=(76, 74, 70), outline=(42, 40, 38), width=4)
    _save_jpg(im, "uf2_manhole_castiron.jpg")

    # 8B. Polizeirevier Sued-West pale sage-mint metallic cassette cladding + dark charcoal cladding
    #     Compensates blue sky ambient so rendered AgX sRGB lands right on pale sage-mint ~ (196, 210, 200)!
    sage_base = np.full((512, 512, 3), [178.0, 208.0, 170.0], dtype=np.float32)
    sage_base += np_rng.normal(0.0, 2.6, (512, 512, 1))
    # Subtle horizontal brushed metallic micro-grain + cassette seam shading
    sage_base += np_rng.normal(0.0, 1.8, (512, 1, 1))
    im_sage = Image.fromarray(np.clip(sage_base, 140, 232).astype(np.uint8))
    d_sg = ImageDraw.Draw(im_sage)
    h_sg = np.full((512, 512), 0.55, dtype=np.float32)
    for gx in range(0, 512, 128):
        d_sg.line([(gx, 0), (gx, 511)], fill=(136, 162, 130), width=3)
        d_sg.line([(gx + 2, 0), (gx + 2, 511)], fill=(190, 218, 182), width=1)
        h_sg[:, max(0, gx - 1) : min(512, gx + 3)] = 0.16
    for gy in range(0, 512, 85):
        d_sg.line([(0, gy), (511, gy)], fill=(140, 166, 134), width=3)
        d_sg.line([(0, gy + 2), (511, gy + 2)], fill=(190, 216, 182), width=1)
        h_sg[max(0, gy - 1) : min(512, gy + 3), :] = 0.20
    _save_jpg(im_sage, "uf2_polizei_sage_clad.jpg", quality=88)
    _height_to_normal_jpg(h_sg, "uf2_polizei_sage_nor.jpg", strength=2.2)

    char_base = np.full((512, 512, 3), [42.0, 46.0, 52.0], dtype=np.float32)
    char_base += np_rng.normal(0.0, 2.2, (512, 512, 1))
    im_char = Image.fromarray(np.clip(char_base, 20, 80).astype(np.uint8))
    d_ch = ImageDraw.Draw(im_char)
    for gx in range(0, 512, 128):
        d_ch.line([(gx, 0), (gx, 511)], fill=(24, 27, 32), width=3)
    for gy in range(0, 512, 85):
        d_ch.line([(0, gy), (511, gy)], fill=(26, 29, 34), width=3)
    _save_jpg(im_char, "uf2_polizei_charcoal_clad.jpg", quality=86)

    # 8C. House #9 crisp weathered cream-white stucco & warm sand-beige west gable stucco,
    #     PLUS Musikschule rich warm terracotta-ochre plaster (real Poly Haven painted_plaster_wall!)
    pbr_plaster = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib/painted_plaster_wall_diff.jpg"
    if os.path.exists(pbr_plaster):
        pl_im = Image.open(pbr_plaster).convert("RGB").resize((512, 512), Image.LANCZOS)
        pl_arr = np.asarray(pl_im, dtype=np.float32)
        lum_delta = (pl_arr.mean(axis=2, keepdims=True) - float(pl_arr.mean())) * 1.15
    else:
        lum_delta = np_rng.normal(0.0, 4.2, (512, 512, 1)).astype(np.float32)

    # Subtle weathering gradient (slightly warmer/damp near bottom & under eaves)
    yy_g = np.linspace(0.0, 1.0, 512, dtype=np.float32)[:, None, None]
    weath = (yy_g - 0.5) * 18.0 + np_rng.normal(0.0, 2.2, (512, 512, 1)).astype(np.float32)

    cream_arr = np.concatenate([224.0 + lum_delta + weath, 220.0 + lum_delta + weath * 0.95, 210.0 + lum_delta * 0.9 + weath * 0.85], axis=2)
    _save_jpg(Image.fromarray(np.clip(cream_arr, 150, 250).astype(np.uint8)), "uf2_stucco_cream9_diff.jpg", quality=88)

    sand_arr = np.concatenate([196.0 + lum_delta + weath * 0.8, 170.0 + lum_delta * 0.9 + weath * 0.75, 130.0 + lum_delta * 0.8 + weath * 0.65], axis=2)
    _save_jpg(Image.fromarray(np.clip(sand_arr, 105, 240).astype(np.uint8)), "uf2_stucco_sand9_diff.jpg", quality=88)

    # Rich warm terracotta-ochre plaster for Musikschule Baunatal (not pale beige!)
    ochre_arr = np.concatenate([
        192.0 + lum_delta * 1.1 + weath * 0.7,
        124.0 + lum_delta * 0.95 + weath * 0.55,
        66.0 + lum_delta * 0.78 + weath * 0.40,
    ], axis=2)
    _save_jpg(Image.fromarray(np.clip(ochre_arr, 72, 232).astype(np.uint8)), "uf2_musikschule_ochre_diff.jpg", quality=90)

    # 8C-2. Deep burgundy-crimson exterior Raffstore Venetian blind slat texture + Normal map (Musikschule!)
    im_rf = Image.new("RGB", (256, 256), (104, 16, 24))
    d_rf = ImageDraw.Draw(im_rf)
    h_rf = np.full((256, 256), 0.50, dtype=np.float32)
    sh_rf = 16
    for r in range(256 // sh_rf):
        y0 = r * sh_rf
        v_sl = rng.randint(-5, 5)
        for dy_i in range(sh_rf):
            yy = y0 + dy_i
            if dy_i == 0:
                col = (44, 6, 10)
                h_rf[yy, :] = 0.08
            elif dy_i == 1:
                col = (146 + v_sl, 28 + v_sl, 38 + v_sl)
                h_rf[yy, :] = 0.92
            elif dy_i <= 4:
                col = (122 + v_sl, 20 + v_sl, 30 + v_sl)
                h_rf[yy, :] = 0.76 - 0.05 * dy_i
            elif dy_i <= 11:
                col = (94 + v_sl, 14 + v_sl, 22 + v_sl)
                h_rf[yy, :] = 0.58 - 0.03 * (dy_i - 4)
            else:
                col = (62 + v_sl, 8 + v_sl, 14 + v_sl)
                h_rf[yy, :] = 0.24
            d_rf.line([(0, yy), (255, yy)], fill=col)
    arr_rf = np.array(im_rf, dtype=np.float32) + np_rng.normal(0.0, 2.8, (256, 256, 1))
    _save_jpg(Image.fromarray(np.clip(arr_rf, 18, 190).astype(np.uint8)), "uf2_raffstore_burgundy_diff.jpg", quality=88)
    _height_to_normal_jpg(h_rf, "uf2_raffstore_burgundy_nor.jpg", strength=3.2)

    # 8D. Leaf-strewn autumn grass / mulch verge texture for East Roundabout approach (step_75_shot_3 left foreground!)
    #     Natural muted olive-brown autumn grass with subtle fine mulch & tiny scattered dry leaf flecks (NO yellow-green polka dots!)
    pbr_grass = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib/park_grass_diff.jpg"
    if os.path.exists(pbr_grass):
        gr_im = Image.open(pbr_grass).convert("RGB").resize((512, 512), Image.LANCZOS)
        gr_arr = np.asarray(gr_im, dtype=np.float32)
        # Shift warm tan-brown park grass toward muted natural olive-autumn grass
        lum_g = gr_arr.mean(axis=2, keepdims=True)
        gr_arr = np.concatenate([
            lum_g * 0.86 + gr_arr[:, :, 0:1] * 0.14,
            lum_g * 0.92 + gr_arr[:, :, 1:2] * 0.14,
            lum_g * 0.48 + gr_arr[:, :, 2:3] * 0.10,
        ], axis=2)
        im_aut = Image.fromarray(np.clip(gr_arr, 20, 190).astype(np.uint8))
    else:
        im_aut = Image.new("RGB", (512, 512), (78, 82, 46))
    d_aut = ImageDraw.Draw(im_aut)
    leaf_cols = [
        (112, 84, 42), (124, 92, 46), (96, 72, 38),
        (134, 102, 50), (88, 68, 36), (118, 96, 54),
    ]
    for _ in range(260):
        lx_a = rng.randint(2, 509)
        ly_a = rng.randint(2, 509)
        la = rng.uniform(0.0, math.tau)
        ll = rng.uniform(2.2, 4.8)
        lw = ll * rng.uniform(0.42, 0.65)
        ca_l, sa_l = math.cos(la), math.sin(la)
        d_aut.polygon([
            (lx_a - ca_l * ll, ly_a - sa_l * ll),
            (lx_a - sa_l * lw, ly_a + ca_l * lw),
            (lx_a + ca_l * ll, ly_a + sa_l * ll),
            (lx_a + sa_l * lw, ly_a - ca_l * lw),
        ], fill=rng.choice(leaf_cols))
    _save_jpg(im_aut, "uf2_autumn_leaf_grass_diff.jpg", quality=86)

    # 8D-2. Warm sun-bleached olive/golden-green summer meadow grass for Musikschule front lawn
    if os.path.exists(pbr_grass):
        mg_im = Image.open(pbr_grass).convert("RGB").resize((512, 512), Image.LANCZOS)
        mg_arr = np.asarray(mg_im, dtype=np.float32)
        lum_m = mg_arr.mean(axis=2, keepdims=True)
        # Warm sun-bleached olive/golden-green summer meadow (matches REAL step_58_shot_4 lawn, NOT bright emerald!)
        mg_green = np.concatenate([
            lum_m * 0.82 + 24.0 + (mg_arr[:, :, 0:1] - lum_m) * 0.35,
            lum_m * 0.88 + 24.0 + (mg_arr[:, :, 1:2] - lum_m) * 0.32,
            lum_m * 0.40 + 10.0 + (mg_arr[:, :, 2:3] - lum_m) * 0.18,
        ], axis=2)
        mg_green += np_rng.normal(0.0, 6.5, (512, 512, 1))
        im_mg = Image.fromarray(np.clip(mg_green, 34, 192).astype(np.uint8))
    else:
        im_mg = Image.new("RGB", (512, 512), (116, 118, 70))
    d_mg = ImageDraw.Draw(im_mg)
    blade_pal = [(92, 102, 54), (116, 122, 68), (78, 88, 46), (132, 130, 74), (104, 112, 60), (146, 140, 84)]
    for _ in range(1500):
        bx_m = rng.randint(0, 511)
        by_m = rng.randint(0, 511)
        bl = rng.uniform(4.0, 11.0)
        ba = rng.uniform(-0.55, 0.55) - math.pi * 0.5
        d_mg.line([(bx_m, by_m), (bx_m + math.cos(ba) * bl, by_m + math.sin(ba) * bl)], fill=rng.choice(blade_pal), width=1)
    # Sun-dried straw & clover flecks for authentic Baunatal summer meadow variation
    for _ in range(240):
        bx_m = rng.randint(0, 511)
        by_m = rng.randint(0, 511)
        d_mg.point([(bx_m, by_m), (bx_m + 1, by_m)], fill=(168, 154, 92))
    _save_jpg(im_mg, "uf2_meadow_grass_diff.jpg", quality=88)

    # 8D-3. Rich worn dark German asphalt texture with aggregate & subtle wheel-track tone + Normal map
    im_as = Image.new("RGB", (512, 512), (62, 64, 66))
    h_as = np.full((512, 512), 0.55, dtype=np.float32)
    # Coarse aggregate speckle + fine tar grain
    as_arr = np.full((512, 512, 3), [58.0, 60.0, 62.0], dtype=np.float32)
    as_arr += np_rng.normal(0.0, 8.5, (512, 512, 1))
    # Subtle longitudinal wheel-track wear bands (slightly lighter worn aggregate)
    xx_a = np.linspace(0.0, math.tau, 512, dtype=np.float32)[None, :]
    track = np.sin(xx_a * 2.0) * 6.0 + np.sin(xx_a * 5.0) * 2.5
    as_arr[:, :, 0] += track
    as_arr[:, :, 1] += track
    as_arr[:, :, 2] += track * 0.95
    # Fine aggregate stones & dark tar flecks
    im_as = Image.fromarray(np.clip(as_arr, 22, 132).astype(np.uint8))
    d_as = ImageDraw.Draw(im_as)
    for _ in range(1800):
        ax_p = rng.randint(0, 511)
        ay_p = rng.randint(0, 511)
        av = rng.randint(-7, 11)
        d_as.point([(ax_p, ay_p), ((ax_p + 1) % 512, ay_p)], fill=(max(26, min(140, 60 + av)), max(28, min(142, 62 + av)), max(30, min(146, 64 + av))))
    # Subtle longitudinal paving seam / tar crack
    d_as.line([(128, 0), (131, 511)], fill=(38, 40, 42), width=2)
    _save_jpg(im_as, "uf2_asphalt_worn_diff.jpg", quality=86)
    h_as = as_arr.mean(axis=2) / 255.0
    _height_to_normal_jpg(h_as, "uf2_asphalt_worn_nor.jpg", strength=1.6)

    # 8E. Rich dark red-brown clinker brick with dark charcoal-brown mortar joints for EAM #3 FEA (step_58_shot_1!)
    pbr_brick = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib/red_brick_03_diff.jpg"
    pbr_brick_nor = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib/red_brick_03_nor.jpg"
    if os.path.exists(pbr_brick):
        br_im = Image.open(pbr_brick).convert("RGB").resize((512, 512), Image.LANCZOS)
        br_arr = np.asarray(br_im, dtype=np.float32)
        # Deep rich kiln-fired clinker micro-var from clean plaster-free detail
        lum_b = br_arr.mean(axis=2, keepdims=True)
        mortar_m = np.clip((lum_b - 118.0) / 48.0, 0.0, 1.0)
        clinker_var = np.clip((lum_b - float(pl_arr.mean()) if os.path.exists(pbr_plaster) else 0.0) * 0.55, -24.0, 24.0) if 'pl_arr' in locals() else (lum_b - lum_b.mean()) * 0.45
        brick_col = np.concatenate([
            np.clip(116.0 + clinker_var, 52, 168),
            np.clip(50.0 + clinker_var * 0.48, 24, 96),
            np.clip(38.0 + clinker_var * 0.36, 18, 74),
        ], axis=2)
        mortar_col = np.full_like(brick_col, [46.0, 38.0, 34.0])
        eam_br = brick_col * (1.0 - mortar_m * 0.86) + mortar_col * (mortar_m * 0.86)
        eam_br += np_rng.normal(0.0, 4.0, (512, 512, 1))
        _save_jpg(Image.fromarray(np.clip(eam_br, 12, 190).astype(np.uint8)), "uf2_eam_clinker_diff.jpg", quality=88)
    else:
        _save_jpg(Image.new("RGB", (512, 512), (104, 52, 40)), "uf2_eam_clinker_diff.jpg", quality=86)

    # 8E-2. EAM dark reflective office curtain-wall glazing with interior ceiling grid, columns & subtle vertical blinds
    im_eg = Image.new("RGB", (256, 256), (16, 24, 34))
    d_eg = ImageDraw.Draw(im_eg)
    # Subtle sky/reflection gradient across pane
    for gy in range(256):
        t = gy / 255.0
        c_top = (18, 28, 42)
        c_bot = (30, 42, 54)
        col = tuple(int(c_top[i] * (1.0 - t) + c_bot[i] * t) for i in range(3))
        d_eg.line([(0, gy), (255, gy)], fill=col)
    # Interior faint ceiling light strips & vertical structural column
    for lx_i in (42, 86, 170, 214):
        d_eg.rectangle([lx_i, 34, lx_i + 18, 42], fill=(58, 68, 80))
    d_eg.rectangle([118, 0, 138, 255], fill=(10, 15, 22))
    # Subtle vertical office blinds in left third
    for bx_i in range(6, 62, 8):
        d_eg.line([(bx_i, 46), (bx_i, 240)], fill=(36, 46, 58), width=2)
    # Subtle interior floor horizon line
    d_eg.line([(0, 168), (255, 168)], fill=(20, 26, 36), width=3)
    d_eg.rectangle([0, 0, 255, 255], outline=(24, 34, 46), width=3)
    eg_arr = np.asarray(im_eg, dtype=np.float32) + np_rng.normal(0.0, 2.2, (256, 256, 1))
    _save_jpg(Image.fromarray(np.clip(eg_arr, 6, 110).astype(np.uint8)), "uf2_eam_office_glass.jpg", quality=88)

    # 8F. Crisp running-bond light-grey concrete splitter-island block pavers with distinct dark joints (step_75_shot_3!)
    im_sp = Image.new("RGB", (512, 512), (152, 152, 146))
    d_sp = ImageDraw.Draw(im_sp)
    row_h, blk_w = 64, 128
    for r_i, y_r in enumerate(range(0, 512, row_h)):
        off_x = (blk_w // 2) if (r_i % 2 == 1) else 0
        for x_c in range(-blk_w, 512 + blk_w, blk_w):
            xa = x_c + off_x
            v_jit = rng.randint(-10, 10)
            c_blk = (158 + v_jit, 157 + v_jit, 149 + v_jit)
            d_sp.rectangle([xa + 3, y_r + 3, xa + blk_w - 3, y_r + row_h - 3], fill=c_blk)
            # Subtle top highlight / bottom shadow bevel per block
            d_sp.line([(xa + 4, y_r + 4), (xa + blk_w - 4, y_r + 4)], fill=(176 + v_jit // 2, 175 + v_jit // 2, 168 + v_jit // 2), width=2)
            d_sp.line([(xa + 4, y_r + row_h - 4), (xa + blk_w - 4, y_r + row_h - 4)], fill=(124 + v_jit // 2, 124 + v_jit // 2, 118 + v_jit // 2), width=2)
        d_sp.line([(0, y_r), (511, y_r)], fill=(62, 64, 62), width=6)
        for x_c in range(-blk_w, 512 + blk_w, blk_w):
            xa = x_c + off_x
            if 0 <= xa < 512:
                d_sp.line([(xa, y_r), (xa, min(511, y_r + row_h))], fill=(62, 64, 62), width=6)
    sp_arr = np.asarray(im_sp, dtype=np.float32) + np_rng.normal(0.0, 4.2, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(sp_arr, 42, 204).astype(np.uint8)), "uf2_splitter_pavers_diff.jpg", quality=88)

    # 8F-1b. Crisp light warm-grey/beige median block pavers for EAM #3 central strip (step_58_shot_1!)
    im_mb = Image.new("RGB", (512, 512), (172, 164, 148))
    d_mb = ImageDraw.Draw(im_mb)
    row_m, blk_m = 48, 96
    for r_i, y_r in enumerate(range(0, 512, row_m)):
        off_x = (blk_m // 2) if (r_i % 2 == 1) else 0
        for x_c in range(-blk_m, 512 + blk_m, blk_m):
            xa = x_c + off_x
            v_jit = rng.randint(-9, 9)
            d_mb.rectangle([xa + 2, y_r + 2, xa + blk_m - 2, y_r + row_m - 2], fill=(176 + v_jit, 168 + v_jit, 152 + v_jit))
        d_mb.line([(0, y_r), (511, y_r)], fill=(78, 76, 70), width=4)
        for x_c in range(-blk_m, 512 + blk_m, blk_m):
            xa = x_c + off_x
            if 0 <= xa < 512:
                d_mb.line([(xa, y_r), (xa, min(511, y_r + row_m))], fill=(78, 76, 70), width=4)
    mb_arr = np.asarray(im_mb, dtype=np.float32) + np_rng.normal(0.0, 4.0, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(mb_arr, 50, 212).astype(np.uint8)), "uf2_median_beige_pavers.jpg", quality=88)

    # 8F-2. Full-width granite-curb-bordered interlocking-brick median strip texture for compare_04 approach
    #       Medium-grey concrete paving blocks + sharp darker granite kerb edges (NOT bright white!)
    im_sw = im_sp.copy()
    d_sw = ImageDraw.Draw(im_sw)
    # Left & right 8.0% granite curb borders (41 px on each side of 512 px width)
    for x0_c, x1_c in [(0, 41), (471, 511)]:
        d_sw.rectangle([x0_c, 0, x1_c, 511], fill=(118, 121, 119))
        d_sw.line([(x0_c + (1 if x0_c == 0 else 0), 0), (x0_c + (1 if x0_c == 0 else 0), 511)], fill=(88, 90, 88), width=4)
        for y_cj in range(0, 512, 170):
            d_sw.line([(x0_c, y_cj), (x1_c, y_cj)], fill=(64, 66, 64), width=5)
    d_sw.line([(41, 0), (41, 511)], fill=(48, 50, 48), width=6)
    d_sw.line([(471, 0), (471, 511)], fill=(48, 50, 48), width=6)
    _save_jpg(im_sw, "uf2_splitter_wide_decal.jpg", quality=88)

    # 8F-3. Crisp interlocking grey concrete pavers (Verbundpflaster) for Johannes-Gutenberg-Str footpath (step_32_shot_1!)
    im_vp = Image.new("RGB", (512, 512), (148, 150, 152))
    d_vp = ImageDraw.Draw(im_vp)
    h_vp = np.full((512, 512), 0.60, dtype=np.float32)
    pw_v, ph_v = 128, 64
    for r_i in range(8):
        y_r = r_i * ph_v
        off_x = (pw_v // 2) if (r_i % 2 == 1) else 0
        for x_c in range(-pw_v, 512 + pw_v, pw_v):
            xa = x_c + off_x
            v_g = rng.randint(-10, 10)
            warm = rng.randint(-3, 4)
            col_b = (156 + v_g + warm, 157 + v_g, 156 + v_g - warm // 2)
            d_vp.rectangle([xa + 2, y_r + 2, xa + pw_v - 2, y_r + ph_v - 2], fill=col_b)
            d_vp.line([(xa + 3, y_r + 3), (xa + pw_v - 3, y_r + 3)], fill=(184, 185, 184), width=2)
            d_vp.line([(xa + 3, y_r + ph_v - 3), (xa + pw_v - 3, y_r + ph_v - 3)], fill=(108, 110, 112), width=2)
            h_vp[y_r + 4 : y_r + ph_v - 4, xa + 4 : xa + pw_v - 4] = 0.78
        d_vp.line([(0, y_r), (511, y_r)], fill=(62, 64, 66), width=3)
        for x_c in range(-pw_v, 512 + pw_v, pw_v):
            xa = x_c + off_x
            if 0 <= xa < 512:
                d_vp.line([(xa, y_r), (xa, min(511, y_r + ph_v))], fill=(62, 64, 66), width=3)
            if 0 <= xa - 4 < 512:
                h_vp[y_r : y_r + ph_v, max(0, xa - 4) : min(512, xa + 4)] = 0.16
            if 0 <= xa + 4 < 512:
                h_vp[y_r : y_r + ph_v, max(0, xa + 4) : min(512, xa + 8)] = 0.88
    vp_arr = np.asarray(im_vp, dtype=np.float32) + np_rng.normal(0.0, 4.5, (512, 512, 1))
    _save_jpg(Image.fromarray(np.clip(vp_arr, 48, 212).astype(np.uint8)), "uf2_verbundpflaster_diff.jpg", quality=88)
    _height_to_normal_jpg(h_vp, "uf2_verbundpflaster_nor.jpg", strength=2.2)

    # 8G. Golden-orange November autumn leaf cluster card for compare_04 left canopy margin (step_75_shot_3!)
    im_al = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    dr_al = ImageDraw.Draw(im_al)
    for _ in range(36):
        x0 = rng.randint(140, 372)
        y0 = rng.randint(210, 440)
        ang = rng.uniform(-math.pi * 0.92, -math.pi * 0.08)
        ln = rng.uniform(110, 225)
        dr_al.line([(x0, y0), (x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln)], fill=(68, 48, 30, 255), width=3)
    aut_pal = [(198, 126, 36), (216, 148, 42), (176, 96, 28), (154, 118, 38), (224, 166, 52), (138, 92, 32)]
    for i in range(920):
        r_a = rng.triangular(0, 244, 138)
        ang = rng.uniform(0, math.tau)
        cx_a = 256.0 + math.cos(ang) * r_a
        cy_a = 256.0 + math.sin(ang) * r_a
        la = ang + rng.uniform(-1.0, 1.0)
        L_a = rng.uniform(11.0, 23.0)
        w_a = L_a * rng.uniform(0.36, 0.56)
        ca_a, sa_a = math.cos(la), math.sin(la)
        px_a, py_a = -sa_a, ca_a
        base_c = rng.choice(aut_pal)
        sh = 0.65 + 0.45 * (i / 920.0)
        col_a = (min(242, int(base_c[0] * sh)), min(210, int(base_c[1] * sh)), min(110, int(base_c[2] * sh)), 255)
        dr_al.polygon([
            (cx_a - ca_a * L_a * 0.5, cy_a - sa_a * L_a * 0.5),
            (cx_a + px_a * w_a, cy_a + py_a * w_a),
            (cx_a + ca_a * L_a * 0.55, cy_a + sa_a * L_a * 0.55),
            (cx_a - px_a * w_a, cy_a - py_a * w_a),
        ], fill=col_a)
    _save_png(im_al, "uf2_botanical_autumn_512.png")

    # 9. Crisp 1024x1024 RGBA UF-2 Signage & StVO Atlas
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    # Row 0 (y=0..256): polizei_fascia (crisp dark-blue 3D lettering on pale sage-mint), polizei_monument, aldi_logo
    dr.rectangle([8, 8, 504, 248], fill=(170, 200, 162, 255))
    _draw_centered(dr, (36, 54, 476, 202), "POLIZEI", _font(88), (14, 44, 108, 255))

    dr.rectangle([520, 8, 760, 248], fill=(22, 84, 164, 255))
    dr.rectangle([520, 198, 760, 248], fill=(235, 238, 240, 255))
    _draw_centered(dr, (526, 24, 754, 190), "POLIZEI", _font(48), (248, 250, 252, 255))

    dr.rectangle([776, 8, 1016, 248], fill=(16, 42, 118, 255), outline=(238, 128, 18, 255), width=14)
    dr.rectangle([796, 28, 996, 228], fill=(22, 62, 156, 255), outline=(64, 178, 232, 255), width=8)
    _draw_centered(dr, (796, 40, 996, 216), "ALDI", _font(64), (250, 250, 252, 255))

    # Row 1 (y=256..512): eam_logo, musikschule, hotel_yellow
    dr.rectangle([8, 264, 248, 504], fill=(242, 244, 242, 255), outline=(56, 62, 66, 255), width=6)
    dr.ellipse([26, 316, 106, 396], fill=(42, 148, 68, 255))
    _draw_centered(dr, (108, 300, 238, 412), "EAM", _font(50), (22, 74, 142, 255))
    _draw_centered(dr, (20, 424, 236, 492), "NETZ", _font(32), (62, 66, 70, 255))

    dr.rectangle([264, 264, 760, 504], fill=(244, 242, 238, 255), outline=(144, 42, 52, 255), width=10)
    _draw_centered(dr, (274, 290, 750, 390), "MUSIKSCHULE", _font(54), (48, 44, 42, 255))
    _draw_centered(dr, (274, 392, 750, 480), "BAUNATAL e.V.", _font(44), (144, 42, 52, 255))

    # z215_rbt (German blue circular roundabout sign with 3 white chasing arrows, step_75_shot_3!)
    cx_rb, cy_rb = 896, 384
    dr.ellipse([cx_rb - 108, cy_rb - 108, cx_rb + 108, cy_rb + 108], fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=10)
    dr.arc([cx_rb - 66, cy_rb - 66, cx_rb + 66, cy_rb + 66], start=15, end=105, fill=(248, 248, 248, 255), width=16)
    dr.arc([cx_rb - 66, cy_rb - 66, cx_rb + 66, cy_rb + 66], start=135, end=225, fill=(248, 248, 248, 255), width=16)
    dr.arc([cx_rb - 66, cy_rb - 66, cx_rb + 66, cy_rb + 66], start=255, end=345, fill=(248, 248, 248, 255), width=16)
    for a_deg in (108, 228, 348):
        ar = math.radians(a_deg)
        tx_a = cx_rb + math.cos(ar) * 66
        ty_a = cy_rb + math.sin(ar) * 66
        ta = ar + math.pi * 0.5
        na = ar
        p_tip = (tx_a + math.cos(ta) * 20, ty_a + math.sin(ta) * 20)
        p_l = (tx_a - math.cos(ta) * 8 + math.cos(na) * 18, ty_a - math.sin(ta) * 8 + math.sin(na) * 18)
        p_r = (tx_a - math.cos(ta) * 8 - math.cos(na) * 18, ty_a - math.sin(ta) * 8 - math.sin(na) * 18)
        dr.polygon([p_tip, p_l, p_r], fill=(248, 248, 248, 255))

    # Row 2 (y=512..704): blue_poster, sign_back_metal, stadthalle, best_western, street_sign_white, house_num_9, z30_zone
    # blue_poster (x=10..194, y=520..696): compact dark-blue vertical sidewalk poster placard (step_58_shot_1!)
    dr.rectangle([10, 520, 194, 696], fill=(34, 62, 86, 255), outline=(46, 78, 106, 255), width=4)
    dr.rectangle([16, 526, 188, 554], fill=(28, 52, 74, 255))
    _draw_centered(dr, (20, 528, 184, 554), "CDU", _font(22), (236, 242, 248, 255))
    for li, txt_p in enumerate(["DAMIT", "UNSERE", "WIRTSCHAFT", "NICHT", "DIE KRISE", "KRIEGT."]):
        _draw_centered(dr, (16, 558 + li * 18, 188, 576 + li * 18), txt_p, _font(14), (224, 236, 246, 255))
    dr.rectangle([72, 672, 132, 688], fill=(230, 126, 34, 255))

    # sign_back_metal (x=215..379, y=520..696): realistic dark galvanized grey metal StVO sign back with pressed rib + flange!
    dr.rounded_rectangle([215, 520, 379, 696], radius=22, fill=(86, 90, 93, 255), outline=(52, 56, 58, 255), width=5)
    dr.rounded_rectangle([223, 528, 371, 688], radius=16, outline=(108, 112, 115, 255), width=3)
    dr.line([(232, 572), (362, 572)], fill=(58, 62, 65, 255), width=5)
    dr.line([(232, 644), (362, 644)], fill=(58, 62, 65, 255), width=5)
    dr.line([(232, 572), (362, 572)], fill=(118, 122, 125, 255), width=2)
    for sx_b in (242, 272, 302, 332, 362):
        dr.line([(sx_b, 548), (sx_b, 668)], fill=(66, 70, 72, 255), width=2)

    # rbt_chevron (x=398..574, y=520..696): German red-white roundabout chevron / warning board!
    dr.rectangle([398, 520, 574, 696], fill=(246, 246, 244, 255), outline=(198, 28, 30, 255), width=6)
    for cx_ch in (420, 476, 532):
        dr.polygon([
            (cx_ch, 532), (cx_ch + 24, 532), (cx_ch + 44, 608),
            (cx_ch + 24, 684), (cx_ch, 684), (cx_ch + 20, 608),
        ], fill=(204, 28, 30, 255))

    # white_util_sign (x=592..760, y=520..696): clean white municipal forecourt info board
    dr.rectangle([592, 520, 760, 696], fill=(244, 245, 242, 255), outline=(156, 160, 162, 255), width=4)
    dr.rectangle([604, 534, 748, 560], fill=(24, 82, 158, 255))
    for ly_u in (578, 602, 626, 650):
        dr.rectangle([608, ly_u, 738, ly_u + 10], fill=(92, 98, 104, 255))

    # street_sign_white (y=520..624, x=776..1016): crisp cantilevered white German street-name blade (step_32_shot_1 right!)
    dr.rectangle([778, 522, 1014, 620], fill=(248, 248, 246, 255), outline=(140, 144, 146, 255), width=4)
    _draw_centered(dr, (784, 542, 1008, 602), "Johannes-Gutenberg-Str.", _font(19), (26, 28, 32, 255))

    # house_num_9 (y=632..696, x=776..892)
    dr.rectangle([782, 634, 886, 694], fill=(22, 58, 128, 255), outline=(242, 244, 246, 255), width=4)
    _draw_centered(dr, (782, 634, 886, 694), "9", _font(44), (248, 248, 250, 255))

    # z30_zone (y=632..696, x=900..1016)
    dr.rectangle([902, 632, 1014, 696], fill=(246, 246, 244, 255), outline=(36, 36, 38, 255), width=3)
    dr.ellipse([930, 636, 986, 692], fill=(248, 248, 246, 255), outline=(204, 30, 32, 255), width=6)
    _draw_centered(dr, (930, 636, 986, 692), "30", _font(26), (22, 22, 24, 255))

    # Row 3 (y=704..864): bus_timetable, second_home_totem, z283_nostop, z205_yield, cycle_bike
    dr.rectangle([10, 712, 246, 856], fill=(240, 242, 244, 255), outline=(64, 68, 72, 255), width=4)
    dr.rectangle([14, 716, 242, 742], fill=(28, 108, 64, 255))
    _draw_centered(dr, (14, 716, 242, 742), "NVV Fahrplan", _font(18), (248, 248, 248, 255))
    for ly in range(752, 848, 14):
        dr.rectangle([22, ly, 120, ly + 6], fill=(70, 74, 80, 255))
        dr.rectangle([134, ly, 232, ly + 6], fill=(110, 114, 120, 255))

    # Clean bright-white vertical monolith clinic/youth-center totem (step_23_shot_2 left foreground!)
    dr.rectangle([264, 712, 502, 856], fill=(247, 248, 246, 255), outline=(210, 214, 214, 255), width=3)
    dr.rectangle([280, 726, 304, 746], fill=(154, 56, 44, 255))
    _draw_centered(dr, (308, 722, 488, 752), "Second Home", _font(21), (52, 56, 60, 255))
    dr.line([(280, 758), (486, 758)], fill=(186, 190, 192, 255), width=2)
    _draw_centered(dr, (280, 766, 488, 796), "Kita Stadtpark", _font(19), (58, 64, 70, 255))
    for ly_t in (806, 822, 836):
        dr.rectangle([284, ly_t, 446, ly_t + 6], fill=(124, 128, 132, 255))

    # z283_nostop (x=520..634, y=712..856)
    cx_ns, cy_ns = 577, 784
    dr.ellipse([cx_ns - 52, cy_ns - 52, cx_ns + 52, cy_ns + 52], fill=(20, 74, 162, 255), outline=(206, 28, 32, 255), width=14)
    dr.line([(cx_ns - 36, cy_ns - 36), (cx_ns + 36, cy_ns + 36)], fill=(206, 28, 32, 255), width=11)
    dr.line([(cx_ns + 36, cy_ns - 36), (cx_ns - 36, cy_ns + 36)], fill=(206, 28, 32, 255), width=11)

    # z205_yield (x=644..758, y=712..856)
    cx_y, cy_y = 701, 784
    dr.polygon([(cx_y - 52, cy_y - 44), (cx_y + 52, cy_y - 44), (cx_y, cy_y + 48)], fill=(246, 246, 244, 255), outline=(206, 28, 32, 255), width=12)

    # cycle_bike (x=776..1016, y=712..856)
    dr.rectangle([778, 712, 1014, 856], fill=(184, 62, 58, 255))
    dr.ellipse([834, 762, 874, 802], outline=(248, 248, 244, 255), width=6)
    dr.ellipse([918, 762, 958, 802], outline=(248, 248, 244, 255), width=6)
    dr.line([(854, 782), (894, 756), (938, 782), (886, 782), (854, 782)], fill=(248, 248, 244, 255), width=6)
    dr.line([(894, 756), (894, 738)], fill=(248, 248, 244, 255), width=5)

    # Row 4 (y=864..1024): 8 compact StVO & facility signs
    # p4_sign
    dr.rectangle([8, 870, 120, 1016], fill=(18, 78, 162, 255), outline=(244, 244, 244, 255), width=5)
    _draw_centered(dr, (12, 880, 116, 962), "P4", _font(54), (248, 248, 248, 255))
    _draw_centered(dr, (10, 962, 118, 1010), "Sport", _font(22), (244, 244, 244, 255))
    # p2_sign (authentic Baunatal municipal parking totem: blue P2 upper square + white/green lower strip, step_75_shot_3!)
    dr.rectangle([136, 870, 248, 954], fill=(20, 82, 168, 255), outline=(244, 244, 244, 255), width=4)
    _draw_centered(dr, (140, 874, 244, 948), "P2", _font(46), (248, 248, 248, 255))
    dr.rectangle([136, 954, 248, 1016], fill=(242, 245, 242, 255), outline=(136, 178, 92, 255), width=4)
    dr.rectangle([142, 962, 178, 1008], fill=(116, 168, 68, 255))
    _draw_centered(dr, (180, 966, 242, 1006), "frei", _font(18), (38, 44, 42, 255))
    # bus_h
    dr.ellipse([268, 892, 372, 996], fill=(242, 198, 24, 255), outline=(22, 114, 52, 255), width=8)
    _draw_centered(dr, (268, 892, 372, 996), "H", _font(64), (22, 114, 52, 255))
    # z222
    dr.ellipse([392, 888, 504, 1000], fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=6)
    dr.line([(422, 918), (474, 970)], fill=(248, 248, 248, 255), width=12)
    dr.polygon([(484, 980), (446, 974), (478, 942)], fill=(248, 248, 248, 255))
    # z314_p
    dr.rectangle([524, 888, 628, 1000], fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=5)
    _draw_centered(dr, (524, 888, 628, 1000), "P", _font(72), (248, 248, 248, 255))
    # z306_prio
    cx_p, cy_p = 704, 944
    dr.polygon([(cx_p, cy_p - 54), (cx_p + 54, cy_p), (cx_p, cy_p + 54), (cx_p - 54, cy_p)], fill=(248, 248, 246, 255), outline=(24, 24, 26, 255), width=4)
    dr.polygon([(cx_p, cy_p - 34), (cx_p + 34, cy_p), (cx_p, cy_p + 34), (cx_p - 34, cy_p)], fill=(242, 198, 22, 255))
    # z350_walk (authentic German Zeichen 350: blue square, white triangle, walking pedestrian + zebra stripes!)
    dr.rounded_rectangle([778, 888, 886, 1000], radius=8, fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=5)
    dr.polygon([(832, 899), (877, 988), (787, 988)], fill=(248, 248, 246, 255))
    for zx_s in (802, 815, 829, 843, 856):
        dr.polygon([(zx_s - 3, 984), (zx_s + 3, 984), (zx_s + 2, 973), (zx_s - 2, 973)], fill=(22, 24, 28, 255))
    dr.ellipse([826, 922, 838, 934], fill=(20, 22, 26, 255))
    dr.line([(832, 935), (831, 954)], fill=(20, 22, 26, 255), width=6)
    dr.line([(831, 940), (821, 952)], fill=(20, 22, 26, 255), width=4)
    dr.line([(831, 940), (842, 950)], fill=(20, 22, 26, 255), width=4)
    dr.line([(831, 953), (821, 973)], fill=(20, 22, 26, 255), width=5)
    dr.line([(831, 953), (842, 973)], fill=(20, 22, 26, 255), width=5)
    # p_arrow_sub (Zusatzzeichen)
    dr.rectangle([902, 910, 1014, 978], fill=(246, 246, 244, 255), outline=(24, 24, 26, 255), width=4)
    dr.line([(920, 944), (996, 944)], fill=(24, 24, 26, 255), width=7)
    dr.polygon([(912, 944), (930, 930), (930, 958)], fill=(24, 24, 26, 255))
    dr.polygon([(1004, 944), (986, 930), (986, 958)], fill=(24, 24, 26, 255))

    _save_png(img, "uf2_signs_atlas.png")
    print("Generated all UF-2 custom textures in:", TEX_DIR)


if __name__ == "__main__":
    generate_all()
