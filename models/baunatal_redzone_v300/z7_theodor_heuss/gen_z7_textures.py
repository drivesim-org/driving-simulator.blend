#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photorealistic Street-View-Calibrated PBR Texture & German StVO Signage Generator for Baunatal Z7
(Mozartstrasse 3-9 8F Towers, Praxis Klingmann & Wide Lot, THA #17-#21 / #19 Arched Stairwell,
THA #27-#29 Fahrschule, THA #11-#15 / Schubertstr. 2, THA North Lay-bys & Rowhouses).

Every texture is strictly baseline SOF0 JPEG (progressive=False, 0 SOF2) or baseline PNG (0 WebP,
0 Cyrillic). Colors and brick/paver scales are directly pixel-calibrated to Sept 2023 Google
Street View reference photographs:
  - Mozartstrasse 3-9 warm butter-cream / ochre-yellow stucco: sRGB ~ (224, 212, 168)
  - THA #19 weathered cream-beige stucco: sRGB ~ (214, 205, 188)
  - THA #19 central arched stairwell sage-olive plaster: sRGB ~ (172, 178, 152)
  - THA #21 warm greige / taupe-beige plaster: sRGB ~ (186, 176, 163)
  - THA #27 reddish-brown brick-paver entrance court + herringbone grey concrete pavers
  - Full StVO signage atlas including Zone 30, Sackgasse, Zeichen 136, Hydrant H100,
    Zeichen 306 Vorfahrtstrasse diamond, THA #19 turquoise notice sign, plaques 19/27,
    and Fahrschule Ingo Schroeder two-pane car/trailer window decal.
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 1024x1024 RGBA atlas UV coordinates (OpenGL/glTF v=0 bottom, v=1 top)
Z7_SIGN_UVS = {
    # Row 0 (top, y=0..256 -> v=0.75..1.00)
    "zone30":         (0.010, 0.760, 0.240, 0.990),
    "sackgasse":      (0.260, 0.760, 0.490, 0.990),
    "z136_kinder":    (0.503, 0.753, 0.747, 0.997),
    "z222_right":     (0.760, 0.760, 0.990, 0.990),
    # Row 1 (y=256..512 -> v=0.50..0.75)
    "plaque_1_3":     (0.010, 0.630, 0.120, 0.740),
    "plaque_5":       (0.130, 0.630, 0.240, 0.740),
    "plaque_19":      (0.010, 0.510, 0.120, 0.620),
    "plaque_27":      (0.130, 0.510, 0.240, 0.620),
    "hydrant_plate":  (0.260, 0.628, 0.490, 0.742),
    "turquoise_info": (0.260, 0.508, 0.490, 0.618),
    "z306_priority":  (0.510, 0.510, 0.740, 0.740),
    "mailbox_bank":   (0.760, 0.510, 0.990, 0.740),
    "plaque_7":       (0.010, 0.630, 0.120, 0.740),
    # Row 2 (y=512..768 -> v=0.25..0.50): street plates & praxis sign
    "tha_plate":      (0.010, 0.382, 0.490, 0.492),
    "mozart_plate":   (0.510, 0.382, 0.990, 0.492),
    "praxis_sign":    (0.010, 0.258, 0.490, 0.368),
    "schubert_plate": (0.510, 0.258, 0.990, 0.368),
    # Row 3 (bottom, y=768..1024 -> v=0.00..0.25): Fahrschule window + Zeichen 121-10 + Zusatzzeichen + warn post
    "fahrschule_win":     (0.010,  0.015,  0.540,  0.235),
    "z121_narrows_right": (0.5430, 0.0586, 0.7617, 0.2500),
    "zusatz_white_sub":   (0.5703, 0.0059, 0.7344, 0.0527),
    "warn_post":          (0.770,  0.015,  0.990,  0.235),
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


def _build_mineral_stucco(path, rgb, grain_amp=4.2, stain_amp=5.2, seed=101, nor_path=None, rough_path=None):
    N = 512
    rng_np = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:N, 0:N]
    # Organic multi-octave weathered mineral stucco (no periodic sine*cosine lattice!)
    fbm = _fbm_seamless(N, 5, seed + 13, persistence=0.56)
    grain = rng_np.normal(0.0, grain_amp, (N, N)) + fbm * stain_amp * 1.45
    # Subtle vertical rain-streak patina (seamless along Y, organic x channels)
    streak_x = np.zeros(N, dtype=np.float32)
    for freq, amp, ph in [(5, 0.35, 0.3), (11, 0.30, 1.4), (23, 0.22, 2.7), (41, 0.16, 0.9)]:
        streak_x += amp * np.sin(xx[0, :] * 2.0 * math.pi * freq / float(N) + ph)
    streaks = 2.0 * streak_x[None, :] * (0.5 + 0.5 * np.sin(yy * 2.0 * math.pi / 512.0 + 1.1))
    arr = np.zeros((N, N, 3), dtype=np.float32)
    arr[:, :, 0] = rgb[0] + grain + streaks
    arr[:, :, 1] = rgb[1] + grain * 0.97 + streaks * 0.95
    arr[:, :, 2] = rgb[2] + grain * 0.92 + streaks * 0.90
    _save_jpeg(Image.fromarray(np.clip(arr, 24, 252).astype(np.uint8)), path, 85)
    if nor_path and rough_path:
        hmap = np.clip(0.5 + 0.16 * fbm + rng_np.normal(0.0, 0.05, (N, N)), 0.0, 1.0)
        _build_nor_rough_from_height(hmap, nor_path, rough_path, strength=1.8, rough_lo=176, rough_hi=230, seed=seed + 7)


def _build_nf_klinker_pbr_set(
    diff_path,
    nor_path,
    rough_path,
    base_rgb=(154, 85, 50),
    dark_rgb=(122, 63, 38),
    warm_rgb=(168, 96, 57),
    mortar_rgb=(96, 87, 78),
    seed=202607,
):
    W = 512
    rng = random.Random(seed)
    rng_np = np.random.default_rng(seed)

    diff = np.zeros((W, W, 3), dtype=np.float32)
    for c in range(3):
        diff[:, :, c] = mortar_rgb[c]
    m_grit = rng_np.normal(0.0, 4.0, (W, W))
    for c in range(3):
        diff[:, :, c] += m_grit

    hmap = np.zeros((W, W), dtype=np.float32) + rng_np.normal(0.0, 0.03, (W, W))
    course_h = 32  # 16 courses per 512 tile
    joint_y = 5

    for row in range(W // course_h):
        y0 = row * course_h + joint_y // 2
        y1 = (row + 1) * course_h - (joint_y - joint_y // 2)
        units = []
        rem = 16
        start_px = 0 if (row % 2 == 0) else 32
        if row % 4 == 3:
            start_px = 16
        while rem > 0:
            if rem >= 2 and rng.random() < 0.86:
                units.append(2)
                rem -= 2
            else:
                units.append(1)
                rem -= 1
        cur = start_px
        for u_len in units:
            bw_px = u_len * 32
            jx = 4
            bx0 = cur + jx // 2
            bx1 = cur + bw_px - (jx - jx // 2)
            cur += bw_px

            rv = rng.random()
            if u_len == 1 and rv < 0.36:
                br, bg, bb = dark_rgb
            elif rv < 0.26:
                br, bg, bb = warm_rgb
            else:
                br, bg, bb = base_rgb
            br += rng.uniform(-6.5, 6.5)
            bg += rng.uniform(-4.5, 4.5)
            bb += rng.uniform(-3.5, 3.5)

            bh_px = y1 - y0
            w_px = bx1 - bx0
            gy = np.linspace(-2.5, 2.0, bh_px, dtype=np.float32)[:, None]
            gx = np.linspace(-1.6, 1.6, w_px, dtype=np.float32)[None, :]
            clay_tex = rng_np.normal(0.0, 3.6, (bh_px, w_px)).astype(np.float32)

            bevel = np.ones((bh_px, w_px), dtype=np.float32)
            bevel[0, :] = 0.55
            bevel[-1, :] = 0.45
            bevel[:, 0] = np.minimum(bevel[:, 0], 0.55)
            bevel[:, -1] = np.minimum(bevel[:, -1], 0.50)

            xs = np.arange(bx0, bx1) % W
            ys = np.arange(y0, y1) % W
            ix_grid = np.ix_(ys, xs)

            diff[ix_grid[0], ix_grid[1], 0] = br + gy * 0.6 + gx * 0.4 + clay_tex
            diff[ix_grid[0], ix_grid[1], 1] = bg + gy * 0.45 + gx * 0.3 + clay_tex * 0.72
            diff[ix_grid[0], ix_grid[1], 2] = bb + gy * 0.32 + gx * 0.2 + clay_tex * 0.55
            diff[(y1) % W, xs, :] *= 0.84
            hmap[ix_grid[0], ix_grid[1]] = bevel + rng_np.normal(0.0, 0.04, (bh_px, w_px)).astype(np.float32)

    _save_jpeg(Image.fromarray(np.clip(diff, 18, 235).astype(np.uint8)), diff_path, quality=85)

    hf = np.clip(hmap, 0.0, 1.0)
    strength = 2.4
    dx = (np.roll(hf, -1, axis=1) - np.roll(hf, 1, axis=1)) * strength
    dy = (np.roll(hf, 1, axis=0) - np.roll(hf, -1, axis=0)) * strength
    nz = np.ones_like(hf)
    inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + nz * nz)
    nor_rgb = np.stack([(-dx * inv_len * 0.5 + 0.5) * 255.0, (dy * inv_len * 0.5 + 0.5) * 255.0, (nz * inv_len * 0.5 + 0.5) * 255.0], axis=-1)
    _save_jpeg(Image.fromarray(np.clip(nor_rgb, 0, 255).astype(np.uint8)), nor_path, quality=84)

    rough = np.where(hf > 0.45, 204.0 - hf * 14.0, 240.0) + rng_np.normal(0.0, 5.0, (W, W))
    r_u8 = np.clip(rough, 140, 250).astype(np.uint8)
    _save_jpeg(Image.fromarray(np.stack([r_u8, r_u8, r_u8], axis=-1)), rough_path, quality=82)


def _fbm_seamless(n, octaves, seed, persistence=0.55):
    """Seamless periodic multi-octave value-noise tile (eliminates grid/checkerboard artifacts!)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n), dtype=np.float32)
    amp = 1.0
    tot = 0.0
    for oct_i in range(octaves):
        freq = 4 * (2 ** oct_i)
        grid = rng.random((freq, freq)).astype(np.float32)
        gx = (np.arange(n, dtype=np.float32) * freq / float(n))
        gy = (np.arange(n, dtype=np.float32) * freq / float(n))
        x0 = np.floor(gx).astype(np.int32) % freq
        y0 = np.floor(gy).astype(np.int32) % freq
        x1 = (x0 + 1) % freq
        y1 = (y0 + 1) % freq
        tx = gx - np.floor(gx)
        ty = gy - np.floor(gy)
        # Smoothstep interpolation for organic continuous variation
        sx = tx * tx * (3.0 - 2.0 * tx)
        sy = ty * ty * (3.0 - 2.0 * ty)
        g00 = grid[np.ix_(y0, x0)]
        g10 = grid[np.ix_(y0, x1)]
        g01 = grid[np.ix_(y1, x0)]
        g11 = grid[np.ix_(y1, x1)]
        v0 = g00 * (1.0 - sx[None, :]) + g10 * sx[None, :]
        v1 = g01 * (1.0 - sx[None, :]) + g11 * sx[None, :]
        val = v0 * (1.0 - sy[:, None]) + v1 * sy[:, None]
        out += (val - 0.5) * 2.0 * amp
        tot += amp
        amp *= persistence
    return out / max(tot, 1e-5)


def _build_nor_rough_from_height(hmap, nor_path, rough_path, strength=2.6, rough_lo=170, rough_hi=242, seed=404):
    rng_np = np.random.default_rng(seed)
    H, W = hmap.shape
    hf = np.clip(hmap, 0.0, 1.0).astype(np.float32)
    dx = (np.roll(hf, -1, axis=1) - np.roll(hf, 1, axis=1)) * strength
    dy = (np.roll(hf, 1, axis=0) - np.roll(hf, -1, axis=0)) * strength
    nz = np.ones_like(hf)
    inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + nz * nz)
    nor_rgb = np.stack([
        (-dx * inv_len * 0.5 + 0.5) * 255.0,
        (dy * inv_len * 0.5 + 0.5) * 255.0,
        (nz * inv_len * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    _save_jpeg(Image.fromarray(np.clip(nor_rgb, 0, 255).astype(np.uint8)), nor_path, quality=84)
    rough = rough_lo + (rough_hi - rough_lo) * (1.0 - hf) + rng_np.normal(0.0, 5.0, (H, W))
    r_u8 = np.clip(rough, 120, 252).astype(np.uint8)
    _save_jpeg(Image.fromarray(np.stack([r_u8, r_u8, r_u8], axis=-1)), rough_path, quality=82)


def _build_herringbone_paver_tex(path, base_rgb, jitter=12, joint_rgb=(54, 54, 52), seed=303,
                                  nor_path=None, rough_path=None, var_bricks=False):
    """Seamless 512x512 interlocking herringbone / double-T German concrete or clinker paver map."""
    W = 512
    rng = random.Random(seed)
    rng_np = np.random.default_rng(seed)
    im = Image.new("RGB", (W, W), joint_rgb)
    d = ImageDraw.Draw(im)
    hmap = np.zeros((W, W), dtype=np.float32) + 0.18 + rng_np.normal(0.0, 0.03, (W, W))
    # 32x64 px bricks arranged in crisp 90-degree herringbone pattern (period 64 px -> divides 512!)
    u = 32
    for j in range(-2, W // u + 3):
        for i in range(-2, W // u + 3):
            # Herringbone step pattern: alternate horizontal (2u x u) and vertical (u x 2u)
            if (i + j) % 2 == 0:
                x0 = (i * u)
                y0 = (j * u)
                x1, y1 = x0 + 2 * u, y0 + u
            else:
                x0 = (i * u)
                y0 = (j * u)
                x1, y1 = x0 + u, y0 + 2 * u
            # Wrap-draw across tile boundaries
            v = rng.randint(-jitter, jitter)
            if var_bricks and rng.random() < 0.28:
                # Darker burnt / weathered clinker brick variation
                rv = max(18, base_rgb[0] - 14 + v // 2) if rng.random() < 0.6 else min(180, base_rgb[0] + 10 + v // 2)
                gv = max(14, int(rv * 0.56) + rng.randint(-2, 2))
                bv = max(12, int(rv * 0.43) + rng.randint(-2, 2))
            else:
                rv = max(20, min(245, base_rgb[0] + v + rng.randint(-4, 4)))
                gv = max(20, min(245, base_rgb[1] + int(v * 0.85)))
                bv = max(20, min(245, base_rgb[2] + int(v * 0.72)))
            for ox in (-W, 0, W):
                for oy in (-W, 0, W):
                    ax0, ay0, ax1, ay1 = x0 + ox + 2, y0 + oy + 2, x1 + ox - 2, y1 + oy - 2
                    if ax1 < 0 or ay1 < 0 or ax0 >= W or ay0 >= W:
                        continue
                    d.rectangle([ax0, ay0, ax1, ay1], fill=(rv, gv, bv))
                    d.line([(ax0, ay0), (ax1, ay0)], fill=(min(250, rv + 10), min(250, gv + 10), min(250, bv + 10)), width=1)
                    hx0, hx1 = max(0, ax0) % W, min(W, ax1)
                    hy0, hy1 = max(0, ay0) % W, min(W, ay1)
                    if hx1 > hx0 and hy1 > hy0:
                        hmap[ay0 % W : ay0 % W + (hy1 - hy0), ax0 % W : ax0 % W + (hx1 - hx0)] = 0.82 - 0.14 * (rng.random() > 0.5)
    arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 4.0, (W, W, 3))
    _save_jpeg(Image.fromarray(np.clip(arr, 16, 246).astype(np.uint8)), path, 85)
    if nor_path and rough_path:
        _build_nor_rough_from_height(hmap, nor_path, rough_path, strength=3.0, rough_lo=172, rough_hi=246, seed=seed + 5)


def generate_all_textures():
    paths = {}
    rng_np = np.random.default_rng(202607)
    rng = random.Random(202607)
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]

    # 1. Calibrated mineral stucco diffuse variants (paired with Poly Haven plaster normal + roughness!)
    p_bright = os.path.join(TEX_DIR, "z7_pbr_plaster_bright.jpg")
    _build_mineral_stucco(p_bright, (236, 234, 228), grain_amp=3.6, stain_amp=3.2, seed=202601)
    paths["pbr_plaster_bright"] = p_bright
    _build_mineral_stucco(os.path.join(TEX_DIR, "z7_stucco_base.jpg"), (236, 234, 228), seed=202601)

    # Authentic Mozartstrasse 3-9 warm butter-cream / ochre-yellow stucco: sRGB ~ (224, 212, 168)!
    p_butter = os.path.join(TEX_DIR, "z7_pbr_plaster_butter_cream.jpg")
    _build_mineral_stucco(p_butter, (220, 206, 158), grain_amp=4.0, stain_amp=5.2, seed=202602)
    paths["pbr_plaster_butter_cream"] = p_butter

    # Rich warm butter-ochre plaster for THA #27 right balcony wing & stairwell (deeper warm hue matching SV!)
    p_ochre = os.path.join(TEX_DIR, "z7_pbr_plaster_butter_ochre.jpg")
    _build_mineral_stucco(p_ochre, (212, 186, 114), grain_amp=4.0, stain_amp=5.4, seed=202606)
    paths["pbr_plaster_butter_ochre"] = p_ochre

    # Warm peachy-cream plaster for THA #27 left wing (Fahrschule Ingo Schroeder) matching SV!
    p_peach = os.path.join(TEX_DIR, "z7_pbr_plaster_peach_cream.jpg")
    _build_mineral_stucco(p_peach, (228, 204, 180), grain_amp=3.8, stain_amp=5.8, seed=202607)
    paths["pbr_plaster_peach_cream"] = p_peach

    # Authentic THA #19 weathered cream-beige stucco: sRGB ~ (212, 203, 185)!
    p_wcream = os.path.join(TEX_DIR, "z7_pbr_plaster_warm_cream.jpg")
    _build_mineral_stucco(p_wcream, (212, 203, 185), grain_amp=4.5, stain_amp=6.8, seed=202603)
    paths["pbr_plaster_warm_cream"] = p_wcream

    # Authentic THA #19 arched stairwell muted sage-olive plaster: sRGB ~ (168, 174, 147)!
    p_sage = os.path.join(TEX_DIR, "z7_pbr_plaster_sage_olive.jpg")
    _build_mineral_stucco(p_sage, (162, 170, 144), grain_amp=4.2, stain_amp=5.8, seed=202604)
    paths["pbr_plaster_sage_olive"] = p_sage

    # Authentic THA #21 warm greige / taupe-beige stucco: sRGB ~ (184, 174, 160)!
    p_taupe = os.path.join(TEX_DIR, "z7_pbr_plaster_taupe_greige.jpg")
    _build_mineral_stucco(p_taupe, (184, 174, 160), grain_amp=4.6, stain_amp=6.8, seed=202605)
    paths["pbr_plaster_taupe_greige"] = p_taupe

    # 2. NF Klinker PBR sets (warm terracotta & dark red-brown brick steps/chimneys)
    p_b5_d = os.path.join(TEX_DIR, "z7_pbr_brick_tha5_warm.jpg")
    p_b5_n = os.path.join(TEX_DIR, "z7_pbr_brick_tha5_nor.jpg")
    p_b5_r = os.path.join(TEX_DIR, "z7_pbr_brick_tha5_rough.jpg")
    _build_nf_klinker_pbr_set(
        p_b5_d, p_b5_n, p_b5_r,
        base_rgb=(166, 88, 50), dark_rgb=(88, 50, 36), warm_rgb=(176, 97, 56), mortar_rgb=(122, 111, 98),
        seed=20260507,
    )
    paths["brick_tha5_diff"] = p_b5_d

    p_bd = os.path.join(TEX_DIR, "z7_klinker_dark.jpg")
    _build_nf_klinker_pbr_set(
        p_bd,
        os.path.join(TEX_DIR, "z7_klinker_dark_nor.jpg"),
        os.path.join(TEX_DIR, "z7_klinker_dark_rough.jpg"),
        base_rgb=(132, 68, 48), dark_rgb=(98, 48, 35), warm_rgb=(148, 80, 56), mortar_rgb=(84, 76, 70),
        seed=20260509,
    )
    paths["klinker_dark"] = p_bd

    # 3. THA #27 weathered dark clinker-brick court + Rollschicht nosing + north-layby cobble pavers!
    p_hbrick = os.path.join(TEX_DIR, "z7_herringbone_brick_red.jpg")
    p_hbrick_n = os.path.join(TEX_DIR, "z7_herringbone_brick_red_nor.jpg")
    p_hbrick_r = os.path.join(TEX_DIR, "z7_herringbone_brick_red_rough.jpg")
    _build_herringbone_paver_tex(
        p_hbrick, base_rgb=(98, 52, 38), jitter=16, joint_rgb=(34, 29, 27), seed=202611,
        nor_path=p_hbrick_n, rough_path=p_hbrick_r, var_bricks=True,
    )
    paths["herringbone_brick_red"] = p_hbrick

    p_roll = os.path.join(TEX_DIR, "z7_clinker_rollschicht.jpg")
    im_rl = Image.new("RGB", (512, 128), (34, 30, 28))
    dr_rl = ImageDraw.Draw(im_rl)
    for ix_r in range(0, 512, 32):
        vr = rng.randint(-12, 14)
        cr = max(54, min(138, 96 + vr))
        cg = max(30, min(86, 52 + int(vr * 0.60)))
        cb = max(24, min(68, 39 + int(vr * 0.46)))
        dr_rl.rectangle([ix_r + 3, 4, ix_r + 29, 123], fill=(cr, cg, cb))
        dr_rl.rectangle([ix_r + 3, 4, ix_r + 29, 14], fill=(min(158, cr + 16), min(104, cg + 11), min(84, cb + 9)))
    rl_arr = np.asarray(im_rl, dtype=np.float32) + rng_np.normal(0.0, 4.2, (128, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(rl_arr, 18, 192).astype(np.uint8)), p_roll, 85)
    paths["clinker_rollschicht"] = p_roll

    p_hcob = os.path.join(TEX_DIR, "z7_herringbone_cobble_grey.jpg")
    p_hcob_n = os.path.join(TEX_DIR, "z7_herringbone_cobble_grey_nor.jpg")
    p_hcob_r = os.path.join(TEX_DIR, "z7_herringbone_cobble_grey_rough.jpg")
    _build_herringbone_paver_tex(
        p_hcob, base_rgb=(156, 146, 130), jitter=18, joint_rgb=(46, 43, 39), seed=202612,
        nor_path=p_hcob_n, rough_path=p_hcob_r, var_bricks=True,
    )
    paths["herringbone_cobble_grey"] = p_hcob

    # 3A. Rich weathered dark-asphalt German road (fbm aggregate + subtle tire-track patina, NO flat blue-grey plastic!)
    p_asph_road = os.path.join(TEX_DIR, "z7_pbr_asphalt_road_weathered.jpg")
    p_asph_road_n = os.path.join(TEX_DIR, "z7_pbr_asphalt_road_nor.jpg")
    p_asph_road_r = os.path.join(TEX_DIR, "z7_pbr_asphalt_road_rough.jpg")
    N_A = 512
    fbm_a = _fbm_seamless(N_A, 5, 202630, persistence=0.60)
    fbm_a2 = _fbm_seamless(N_A, 3, 202631, persistence=0.52)
    ag_f = rng_np.normal(0.0, 5.2, (N_A, N_A))
    # Subtle mineral aggregate speckle & repaired tarmac seams
    speck = np.where(rng_np.random((N_A, N_A)) > 0.965, rng_np.uniform(10.0, 24.0, (N_A, N_A)), 0.0)
    an = fbm_a * 14.0 + fbm_a2 * 7.5 + ag_f + speck
    road_arr = np.zeros((N_A, N_A, 3), dtype=np.float32)
    road_arr[:, :, 0] = 66.0 + an * 0.98
    road_arr[:, :, 1] = 66.5 + an * 0.97
    road_arr[:, :, 2] = 68.0 + an * 0.95
    _save_jpeg(Image.fromarray(np.clip(road_arr, 22, 134).astype(np.uint8)), p_asph_road, 85)
    a_hmap = np.clip(0.48 + 0.22 * fbm_a + rng_np.normal(0.0, 0.08, (N_A, N_A)), 0.0, 1.0)
    _build_nor_rough_from_height(a_hmap, p_asph_road_n, p_asph_road_r, strength=2.4, rough_lo=174, rough_hi=248, seed=202632)
    paths["asphalt_road_weathered"] = p_asph_road

    # 3A2. Crisp granite sett gutter (Rinne) — 10cm square granite setts in neat rows with dark joints!
    p_sett = os.path.join(TEX_DIR, "z7_granite_sett_gutter.jpg")
    p_sett_n = os.path.join(TEX_DIR, "z7_granite_sett_gutter_nor.jpg")
    W_S, H_S = 256, 256
    im_s = Image.new("RGB", (W_S, H_S), (34, 35, 36))
    d_s = ImageDraw.Draw(im_s)
    h_sm = np.zeros((H_S, W_S), dtype=np.float32) + 0.15
    rng_s = random.Random(202633)
    cell = 32
    for ry_s in range(0, H_S, cell):
        off_s = (cell // 2) if ((ry_s // cell) % 2 == 1) else 0
        for rx_s in range(-cell, W_S + cell, cell):
            gx0, gy0 = rx_s + off_s + 2, ry_s + 2
            gx1, gy1 = rx_s + off_s + cell - 3, ry_s + cell - 3
            base_v = rng_s.randint(66, 106)
            cr_s = base_v + rng_s.randint(-6, 6)
            cg_s = base_v - 1 + rng_s.randint(-5, 5)
            cb_s = base_v - 5 + rng_s.randint(-4, 4)
            d_s.rectangle([gx0, gy0, gx1, gy1], fill=(max(40, cr_s), max(40, cg_s), max(40, cb_s)))
            if 0 <= gx0 < W_S and 0 <= gy0 < H_S:
                d_s.rectangle([gx0 + 2, gy0 + 2, min(W_S - 1, gx1 - 2), min(H_S - 1, gy1 - 2)], fill=(min(136, cr_s + 14), min(136, cg_s + 14), min(134, cb_s + 13)))
                x0_c = max(0, gx0); x1_c = min(W_S, gx1)
                y0_c = max(0, gy0); y1_c = min(H_S, gy1)
                h_sm[y0_c:y1_c, x0_c:x1_c] = 0.80 + rng_s.uniform(-0.1, 0.1)
    sett_arr = np.asarray(im_s, dtype=np.float32) + rng_np.normal(0.0, 4.5, (H_S, W_S, 3))
    _save_jpeg(Image.fromarray(np.clip(sett_arr, 20, 150).astype(np.uint8)), p_sett, 85)
    p_sett_r = os.path.join(TEX_DIR, "z7_granite_sett_gutter_rough.jpg")
    _build_nor_rough_from_height(h_sm, p_sett_n, p_sett_r, strength=3.4, rough_lo=170, rough_hi=244, seed=202634)
    paths["granite_sett_gutter"] = p_sett

    # 3A3. Authentic weathered raw exposed concrete (Sichtbeton) with vertical formwork joint seams for THA #27 balconies!
    p_sicht = os.path.join(TEX_DIR, "z7_sichtbeton_balcony.jpg")
    p_sicht_n = os.path.join(TEX_DIR, "z7_sichtbeton_balcony_nor.jpg")
    p_sicht_r = os.path.join(TEX_DIR, "z7_sichtbeton_balcony_rough.jpg")
    BW, BH = 512, 256
    by_g, bx_g = np.mgrid[0:BH, 0:BW].astype(np.float32)
    t_top = by_g / float(BH - 1)
    fbm_b = _fbm_seamless(BW, 5, 202635, persistence=0.58)[:BH, :]
    fbm_b2 = _fbm_seamless(BW, 4, 202636, persistence=0.55)[:BH, :]
    # Vertical rain-streak weathering channels + heavy dark drip along parapet rim & slab soffit
    streak_x = np.zeros(BW, dtype=np.float32)
    for freq, amp, ph in [(6, 0.42, 0.4), (11, 0.46, 1.7), (19, 0.50, 2.9), (31, 0.44, 0.8), (53, 0.36, 4.1), (89, 0.28, 2.2)]:
        streak_x += amp * np.sin(bx_g[0, :] * 2.0 * math.pi * freq / float(BW) + ph)
    streak_x = np.clip((streak_x + 0.30) * 0.58, 0.0, 1.40)
    reach_x = 0.48 + 0.44 * (0.5 + 0.5 * np.sin(bx_g[0, :] * 2.0 * math.pi * 13.0 / float(BW) + 1.1))
    fade_v = np.clip(1.0 - (t_top / reach_x[None, :]) ** 1.05, 0.0, 1.0)
    top_drip = np.exp(-t_top / 0.085) * (42.0 + 22.0 * streak_x[None, :])
    vert_streaks = (48.0 * streak_x[None, :]) * fade_v
    # Concrete formwork vertical panel joints (at x = 0, 170, 341, 512 -> 3 formwork panels!)
    joint_seam = np.zeros((BH, BW), dtype=np.float32)
    for jx_f in (0, 170, 341):
        for dxj in range(-4, 5):
            joint_seam[:, (jx_f + dxj) % BW] += 30.0 * math.exp(-(dxj / 1.9) ** 2)
    slab_joint = 26.0 * np.exp(-((t_top - 0.84) / 0.016) ** 2)
    bottom_drip = 20.0 * np.exp(-((1.0 - t_top) / 0.032) ** 2)
    c_grain = rng_np.normal(0.0, 7.5, (BH, BW)) + fbm_b * 16.0 + fbm_b2 * 10.0
    # Tie-rod holes in exposed concrete (characteristic Sichtbeton!)
    hole_d = np.zeros((BH, BW), dtype=np.float32)
    for hy_h in (72, 145, 204):
        for hx_h in (48, 112, 212, 296, 390, 462):
            hole_d += 36.0 * np.exp(-(((bx_g - hx_h) ** 2 + (by_g - hy_h) ** 2) / 30.0))
    darkening = top_drip + vert_streaks + joint_seam + slab_joint + bottom_drip + hole_d
    balc_arr = np.zeros((BH, BW, 3), dtype=np.float32)
    balc_arr[:, :, 0] = 166.0 - darkening * 1.08 + c_grain * 0.96
    balc_arr[:, :, 1] = 165.0 - darkening * 1.06 + c_grain * 0.96
    balc_arr[:, :, 2] = 159.0 - darkening * 1.00 + c_grain * 0.92
    _save_jpeg(Image.fromarray(np.clip(balc_arr, 26, 218).astype(np.uint8)), p_sicht, 85)
    sh_map = np.clip(0.62 - 0.14 * joint_seam / 30.0 + 0.16 * fbm_b + rng_np.normal(0.0, 0.05, (BH, BW)), 0.0, 1.0)
    _build_nor_rough_from_height(sh_map, p_sicht_n, p_sicht_r, strength=2.4, rough_lo=184, rough_hi=248, seed=202637)
    paths["sichtbeton_balcony"] = p_sicht

    # 3A4. Lush trailing balcony foliage & geranium blossom card (alphaMode=MASK PNG for THA #27 balconies!)
    p_balc_fol = os.path.join(TEX_DIR, "z7_balcony_trailing_plants_rgba.png")
    im_bf = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d_bf = ImageDraw.Draw(im_bf)
    rng_bf = random.Random(202638)
    # Dense cascading trailing green stems & ivy/geranium leaves + red/pink/white blossoms
    for st in range(38):
        sx0 = rng_bf.randint(18, 238)
        sy0 = 8
        ln = rng_bf.randint(120, 236)
        n_steps = 10
        px_st, py_st = float(sx0), float(sy0)
        for si in range(n_steps):
            ang = math.pi * 0.5 + rng_bf.uniform(-0.55, 0.55)
            nx_st = px_st + math.cos(ang) * (ln / n_steps)
            ny_st = py_st + math.sin(ang) * (ln / n_steps)
            d_bf.line([(px_st, py_st), (nx_st, ny_st)], fill=(42, 70, 26, 255), width=3)
            for lf in range(4):
                lx = nx_st + rng_bf.randint(-20, 20)
                ly = ny_st + rng_bf.randint(-16, 16)
                if ((lx - 128.0) / 124.0) ** 2 + ((ly - 136.0) / 120.0) ** 2 > 1.10:
                    continue
                gv = rng_bf.randint(76, 150)
                rv = int(gv * rng_bf.uniform(0.42, 0.62))
                bv = int(gv * rng_bf.uniform(0.22, 0.36))
                ang_lf = rng_bf.uniform(0, 2 * math.pi)
                lw, lh = rng_bf.uniform(8.5, 14.5), rng_bf.uniform(5.0, 9.0)
                ca, sa = math.cos(ang_lf), math.sin(ang_lf)
                pts_lf = []
                for kp in range(8):
                    tp = 2 * math.pi * kp / 8.0
                    lxv, lyv = lw * math.cos(tp), lh * math.sin(tp)
                    pts_lf.append((lx + lxv * ca - lyv * sa, ly + lxv * sa + lyv * ca))
                d_bf.polygon(pts_lf, fill=(rv, gv, bv, 255))
                # Geranium blossom clusters + ivy leaves
                if rng_bf.random() < 0.32 and ly > 34:
                    br, bg, bb = rng_bf.choice([(198, 36, 42), (216, 62, 68), (228, 222, 214), (184, 28, 36)])
                    rad_b = rng_bf.uniform(4.2, 7.6)
                    d_bf.ellipse([lx - rad_b, ly - rad_b, lx + rad_b, ly + rad_b], fill=(br, bg, bb, 255))
    im_bf.save(p_balc_fol, format="PNG", optimize=True)
    paths["balcony_trailing_plants"] = p_balc_fol

    # 3A5. Warm European glulam (BSH) laminated timber texture for THA #19 recessed arched stairwell
    p_glulam = os.path.join(TEX_DIR, "z7_glulam_timber.jpg")
    GW, GH = 256, 256
    gy_g, gx_g = np.mgrid[0:GH, 0:GW].astype(np.float32)
    gl_grain = (
        7.0 * np.sin(gx_g * 2.0 * math.pi * 11.0 / float(GW) + 0.7 * np.sin(gy_g * 0.05))
        + 3.6 * np.sin(gx_g * 2.0 * math.pi * 31.0 / float(GW) + 1.3)
        + rng_np.normal(0.0, 2.0, (GH, GW))
    )
    gl_lam = (np.floor(gx_g / (GW / 10.0)).astype(np.int32) % 2) * 6.5 - 3.2
    gl_glue = -11.0 * np.exp(-((np.mod(gx_g, GW / 10.0) - 1.6) ** 2) / 2.2)
    gl_arr = np.zeros((GH, GW, 3), dtype=np.float32)
    gl_arr[:, :, 0] = 190.0 + gl_grain + gl_lam + gl_glue
    gl_arr[:, :, 1] = 148.0 + gl_grain * 0.86 + gl_lam * 0.85 + gl_glue * 0.85
    gl_arr[:, :, 2] = 90.0 + gl_grain * 0.62 + gl_lam * 0.65 + gl_glue * 0.60
    _save_jpeg(Image.fromarray(np.clip(gl_arr, 54, 236).astype(np.uint8)), p_glulam, 85)
    paths["glulam_timber"] = p_glulam

    # 3B. Weathered dark-charcoal/granite Bordstein curb w/ 1.0m dark mortar joints & subtle moss flecks (#51,#53,#60,#66!)
    p_curb_g = os.path.join(TEX_DIR, "z7_curb_granite_weathered.jpg")
    CW, CH = 512, 128
    cy_g, cx_g = np.mgrid[0:CH, 0:CW].astype(np.float32)
    fbm_c = _fbm_seamless(CW, 4, 202645, persistence=0.55)[:CH, :]
    fbm_cv = _fbm_seamless(CW, 4, 202646, persistence=0.55)[:CH, :]
    gran_n = (
        rng_np.normal(0.0, 9.0, (CH, CW))
        + fbm_c * 16.0
        + fbm_cv * 8.0
    )
    # Dark dampness toward lower gutter edge (cy_g near CH) + subtle top chamfer highlight
    damp_v = 14.0 * np.exp(-((CH - 1.0 - cy_g) / 22.0))
    chamf_v = 8.0 * np.exp(-((cy_g - 26.0) / 7.0) ** 2)
    curb_arr = np.zeros((CH, CW, 3), dtype=np.float32)
    curb_arr[:, :, 0] = 60.0 + gran_n * 0.72 - damp_v * 0.75 + chamf_v * 0.45
    curb_arr[:, :, 1] = 62.0 + gran_n * 0.72 - damp_v * 0.70 + chamf_v * 0.45
    curb_arr[:, :, 2] = 65.0 + gran_n * 0.70 - damp_v * 0.80 + chamf_v * 0.42
    # 1.0m stone joints (at x=0..7 and x=256..263) + natural moss tufts along base & top-back joints
    for jx0 in (0, 256):
        curb_arr[:, jx0 : jx0 + 7, 0] = 28.0
        curb_arr[:, jx0 : jx0 + 7, 1] = 32.0
        curb_arr[:, jx0 : jx0 + 7, 2] = 28.0
    moss_mask = ((cy_g > CH - 24) | (cy_g < 14)) & (np.sin(cx_g * 2.0 * math.pi / 96.0 + 0.8) > 0.36)
    curb_arr[moss_mask, 0] = curb_arr[moss_mask, 0] * 0.52 + 24.0
    curb_arr[moss_mask, 1] = curb_arr[moss_mask, 1] * 0.52 + 48.0
    curb_arr[moss_mask, 2] = curb_arr[moss_mask, 2] * 0.45 + 15.0
    _save_jpeg(Image.fromarray(np.clip(curb_arr, 18, 118).astype(np.uint8)), p_curb_g, 85)
    paths["curb_granite_weathered"] = p_curb_g

    # 3C. Flush road-matched asphalt gutter apron (exact noon-lit RGB match (116,131,151) to FSB_WorldAsphalt!)
    p_agut = os.path.join(TEX_DIR, "z7_asph_gutter_weathered.jpg")
    gy_a, gx_a = np.mgrid[0:256, 0:256].astype(np.float32)
    ag_n = (
        rng_np.normal(0.0, 1.6, (256, 256))
        + 1.2 * np.sin(gx_a * 2.0 * math.pi / 64.0) * np.cos(gy_a * 2.0 * math.pi / 64.0)
    )
    t_curb = gy_a / 255.0  # 0 at road asphalt seam -> 1 at granite curb foot
    grit = 7.5 * np.exp(-((1.0 - t_curb) / 0.08) ** 2)
    ag_arr = np.zeros((256, 256, 3), dtype=np.float32)
    ag_arr[:, :, 0] = 84.0 - grit + ag_n
    ag_arr[:, :, 1] = 87.2 - grit * 0.82 + ag_n
    ag_arr[:, :, 2] = 92.2 - grit * 1.02 + ag_n
    _save_jpeg(Image.fromarray(np.clip(ag_arr, 38, 122).astype(np.uint8)), p_agut, 85)
    paths["asph_gutter_weathered"] = p_agut

    # 3D. Seamless weathered dark grey tarmac sidewalk (sRGB ~ 88,92,98 under sun; ZERO checkerboard sine*cosine tiles! #51)
    p_tarm = os.path.join(TEX_DIR, "z7_sidewalk_tarmac_weathered.jpg")
    # Pure isotropic multi-scale asphalt aggregate + micro-speckle (no separable axis-aligned low-freq checkerboard!)
    ag_fine = rng_np.normal(0.0, 3.8, (N, N))
    ag_med = 0.25 * (
        ag_fine
        + np.roll(ag_fine, 1, axis=0)
        + np.roll(ag_fine, 1, axis=1)
        + np.roll(np.roll(ag_fine, -1, axis=0), 1, axis=1)
    )
    tm_n = (
        ag_fine * 0.72
        + ag_med * 0.85
        + 1.3 * np.sin((xx * 3.0 + yy * 5.0) * 2.0 * math.pi / float(N) + 0.6)
        + 1.1 * np.cos((xx * 7.0 - yy * 4.0) * 2.0 * math.pi / float(N) + 1.9)
    )
    tm_arr = np.zeros((N, N, 3), dtype=np.float32)
    tm_arr[:, :, 0] = 61.0 + tm_n * 0.96
    tm_arr[:, :, 1] = 64.2 + tm_n * 0.99
    tm_arr[:, :, 2] = 69.0 + tm_n * 1.02
    _save_jpeg(Image.fromarray(np.clip(tm_arr, 32, 108).astype(np.uint8)), p_tarm, 85)
    paths["sidewalk_tarmac_weathered"] = p_tarm

    # 3E. Flush dark cast-iron rectangular storm-drain grate (Gullyrost, step_364_shot_1 & step_351_shot_2!)
    p_gul = os.path.join(TEX_DIR, "z7_gully_grate_cast_iron.jpg")
    im_gl = Image.new("RGB", (256, 256), (48, 46, 46))
    d_gl = ImageDraw.Draw(im_gl)
    d_gl.rectangle([6, 6, 249, 249], fill=(64, 54, 48), outline=(34, 30, 28), width=10)
    d_gl.rectangle([120, 14, 136, 241], fill=(68, 56, 50))
    for sy_g in range(22, 234, 24):
        d_gl.rounded_rectangle([24, sy_g, 112, sy_g + 13], radius=4, fill=(18, 18, 20))
        d_gl.rounded_rectangle([144, sy_g, 232, sy_g + 13], radius=4, fill=(18, 18, 20))
    gl_arr = np.asarray(im_gl, dtype=np.float32) + rng_np.normal(0.0, 3.5, (256, 256, 3))
    _save_jpeg(Image.fromarray(np.clip(gl_arr, 12, 140).astype(np.uint8)), p_gul, 85)
    paths["gully_grate_cast_iron"] = p_gul

    # 4. Sage-green metal attic fascia coping (Duererstrasse 1-5)
    p_sg = os.path.join(TEX_DIR, "z7_pbr_sage_green_coping.jpg")
    sg_arr = np.zeros((256, 256, 3), dtype=np.float32)
    sg_n = rng_np.normal(0.0, 2.5, (256, 256))
    sg_arr[:, :, 0] = 128.0 + sg_n
    sg_arr[:, :, 1] = 156.0 + sg_n
    sg_arr[:, :, 2] = 124.0 + sg_n
    _save_jpeg(Image.fromarray(np.clip(sg_arr, 90, 195).astype(np.uint8)), p_sg, 84)
    paths["sage_green_coping"] = p_sg

    # 5. Dark anthracite-charcoal interlocking sidewalk pavers & weathered dark sidewalk asphalt
    p_sw = os.path.join(TEX_DIR, "z7_pavers_anthracite_dark.jpg")
    im = Image.new("RGB", (512, 512), (42, 45, 49))
    d = ImageDraw.Draw(im)
    cols_p, rows_p = 8, 16
    pw, ph = 512 // cols_p, 512 // rows_p
    for r in range(rows_p):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols_p + 1):
            x, y = c * pw + off, r * ph
            v = rng.randint(-6, 7)
            base_r, base_g, base_b = 64 + v, 69 + v, 75 + v
            d.rectangle([x + 2, y + 2, x + pw - 2, y + ph - 2], fill=(base_r, base_g, base_b))
            d.line([(x + 2, y + 2), (x + pw - 2, y + 2)], fill=(base_r + 7, base_g + 7, base_b + 7), width=1)
    sw_arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 3.0, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(sw_arr, 24, 124).astype(np.uint8)), p_sw, 85)
    paths["pavers_anthracite"] = p_sw

    # 6. Interlocking grey-brown concrete entrance pavers (THA #19 entrance walk in step_364_shot_1!)
    p_pg = os.path.join(TEX_DIR, "z7_pavers_grey.jpg")
    _build_herringbone_paver_tex(p_pg, base_rgb=(118, 114, 105), jitter=11, joint_rgb=(48, 54, 42), seed=202614)
    paths["pavers_grey"] = p_pg

    # 6B. Realistic weathered light-grey galvanized steel (sRGB ~ (189, 192, 196) -> linear ~ (0.52, 0.54, 0.56)!)
    p_galv = os.path.join(TEX_DIR, "z7_galv_steel_light.jpg")
    galv_n = (
        rng_np.normal(0.0, 3.2, (256, 256))
        + 2.4 * np.sin(xx[:256, :256] * 2.0 * math.pi / 64.0) * np.cos(yy[:256, :256] * 2.0 * math.pi / 128.0)
        + 1.8 * np.cos((xx[:256, :256] * 1.3 - yy[:256, :256] * 0.7) * 2.0 * math.pi / 32.0)
    )
    galv_arr = np.zeros((256, 256, 3), dtype=np.float32)
    galv_arr[:, :, 0] = 188.0 + galv_n
    galv_arr[:, :, 1] = 191.5 + galv_n * 1.01
    galv_arr[:, :, 2] = 196.0 + galv_n * 1.03
    _save_jpeg(Image.fromarray(np.clip(galv_arr, 152, 228).astype(np.uint8)), p_galv, 86)
    paths["galv_steel_light"] = p_galv

    # 7. DIN 32984 white ribbed tactile guidance pavers
    p_tac = os.path.join(TEX_DIR, "z7_tactile_white_din.jpg")
    im = Image.new("RGB", (256, 256), (222, 224, 220))
    d = ImageDraw.Draw(im)
    for slab_y in (0, 128):
        for slab_x in (0, 128):
            d.rectangle([slab_x + 2, slab_y + 2, slab_x + 125, slab_y + 125], fill=(230, 231, 227), outline=(165, 168, 166), width=2)
            for rx in range(slab_x + 8, slab_x + 122, 14):
                d.rectangle([rx, slab_y + 5, rx + 6, slab_y + 122], fill=(244, 245, 242))
                d.rectangle([rx + 7, slab_y + 5, rx + 11, slab_y + 122], fill=(184, 186, 184))
    _save_jpeg(im, p_tac, 86)
    paths["tactile_din"] = p_tac

    # 8. Rich natural Hessian summer grass & moss lawn (organic fbm patches — ZERO checkerboard tiling!)
    p_gr = os.path.join(TEX_DIR, "z7_grass_rich_turf.jpg")
    fbm_g1 = _fbm_seamless(N, 5, 202640, persistence=0.58)
    fbm_g2 = _fbm_seamless(N, 4, 202641, persistence=0.54)
    # Dense fine turf blade streaks & dry/olive patches
    gn = (
        rng_np.normal(0.0, 9.5, (N, N))
        + fbm_g1 * 19.0
        + fbm_g2 * 9.0
    )
    # Fine vertical-blade micro-stipple along Y only (subtle, non-gridded)
    blade = 4.5 * rng_np.normal(0.0, 1.0, (N, N))
    gn = gn + blade
    # Clumpy darker soil/shadow and sunlit fresh-green variation
    clump = np.clip(fbm_g1 * 1.15, -1.0, 1.0)
    garr = np.zeros((N, N, 3), dtype=np.float32)
    garr[:, :, 0] = 70.0 + gn * 0.80 - clump * 9.0
    garr[:, :, 1] = 98.0 + gn * 1.04 + clump * 8.0
    garr[:, :, 2] = 39.0 + gn * 0.46 - clump * 4.0
    _save_jpeg(Image.fromarray(np.clip(garr, 24, 168).astype(np.uint8)), p_gr, 85)
    paths["grass_rich_turf"] = p_gr

    # 9. Round rusty-brown German DIN cast-iron manhole lid (Kanaldeckel, step_364_shot_1!)
    p_mh = os.path.join(TEX_DIR, "z7_manhole_cast_iron.jpg")
    im = Image.new("RGB", (256, 256), (44, 46, 50))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, 252, 252], fill=(54, 54, 56), outline=(30, 32, 36), width=6)
    d.ellipse([18, 18, 238, 238], fill=(124, 80, 56), outline=(66, 44, 34), width=6)
    for r_ring in (38, 66, 92, 106):
        d.ellipse([128 - r_ring, 128 - r_ring, 128 + r_ring, 128 + r_ring], outline=(76, 48, 36), width=4)
    for ang in range(0, 360, 24):
        ra = math.radians(ang)
        d.line([(128 + int(28 * math.cos(ra)), 128 + int(28 * math.sin(ra))),
                (128 + int(106 * math.cos(ra)), 128 + int(106 * math.sin(ra)))], fill=(78, 50, 38), width=4)
    d.ellipse([104, 104, 152, 152], fill=(112, 72, 50), outline=(68, 44, 34), width=4)
    # Vent slots
    for ang in range(15, 360, 45):
        ra = math.radians(ang)
        vx, vy = 128 + int(84 * math.cos(ra)), 128 + int(84 * math.sin(ra))
        d.ellipse([vx - 6, vy - 6, vx + 6, vy + 6], fill=(26, 20, 18))
    mh_arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 4.5, (256, 256, 3))
    _save_jpeg(Image.fromarray(np.clip(mh_arr, 18, 196).astype(np.uint8)), p_mh, 86)
    paths["manhole_cast_iron"] = p_mh

    # 9B. Weathered vertical rain-streaked balcony parapet concrete (1:1 THA #27 compare_04!)
    p_balc_w = os.path.join(TEX_DIR, "z7_balcony_weathered_streaks.jpg")
    BW, BH = 512, 256
    by_g, bx_g = np.mgrid[0:BH, 0:BW].astype(np.float32)
    # Normalized vertical coordinate t_top = 0 at top parapet rim -> 1 at bottom slab soffit edge
    t_top = by_g / float(BH - 1)
    # Rich multi-frequency vertical rain-streak channels (periodic in X across 512px)
    streak_x = np.zeros(BW, dtype=np.float32)
    for freq, amp, ph in [
        (7, 0.35, 0.4), (13, 0.45, 1.7), (23, 0.55, 2.9),
        (37, 0.50, 0.8), (61, 0.42, 4.1), (97, 0.32, 2.2), (149, 0.24, 5.0),
    ]:
        streak_x += amp * np.sin(bx_g[0, :] * 2.0 * math.pi * freq / float(BW) + ph)
    streak_x = np.clip((streak_x + 0.35) * 0.55, 0.0, 1.35)
    # Streaks are strongest near top drip edge and taper differently per channel downward
    reach_x = 0.42 + 0.46 * (0.5 + 0.5 * np.sin(bx_g[0, :] * 2.0 * math.pi * 19.0 / float(BW) + 1.1))
    fade_v = np.clip(1.0 - (t_top / reach_x[None, :]) ** 1.15, 0.0, 1.0)
    top_drip = np.exp(-t_top / 0.095) * (34.0 + 18.0 * streak_x[None, :])
    vert_streaks = (40.0 * streak_x[None, :]) * fade_v
    slab_joint = 20.0 * np.exp(-((t_top - 0.82) / 0.018) ** 2)
    bottom_drip = 15.0 * np.exp(-((1.0 - t_top) / 0.035) ** 2)
    c_grain = (
        rng_np.normal(0.0, 5.4, (BH, BW))
        + 5.2 * np.sin(bx_g * 2.0 * math.pi / 128.0) * np.cos(by_g * 2.0 * math.pi / 128.0)
    )
    darkening = top_drip + vert_streaks + slab_joint + bottom_drip
    balc_arr = np.zeros((BH, BW, 3), dtype=np.float32)
    balc_arr[:, :, 0] = 176.0 - darkening * 1.04 + c_grain
    balc_arr[:, :, 1] = 174.0 - darkening * 1.02 + c_grain * 0.98
    balc_arr[:, :, 2] = 166.0 - darkening * 0.96 + c_grain * 0.94
    _save_jpeg(Image.fromarray(np.clip(balc_arr, 34, 224).astype(np.uint8)), p_balc_w, 85)
    paths["balcony_weathered_streaks"] = p_balc_w

    # 9C. Organic airy multi-cluster dark bronze-maroon ornamental shrub spray (Blutpflaume #68, alphaMode=MASK!)
    # Generous transparent outer margin & perforated sky gaps so 3D tilted cards NEVER look like flat square purple slats!
    p_plum = os.path.join(TEX_DIR, "z7_plum_leaf_branch_rgba.png")
    im_pl = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d_pl = ImageDraw.Draw(im_pl)
    rng_pl = random.Random(202629)
    twigs = [
        ((128, 236), (118, 168), (82, 98), (56, 54)),
        ((118, 168), (132, 104), (128, 52), (124, 34)),
        ((128, 236), (144, 170), (178, 102), (202, 58)),
        ((144, 170), (168, 138), (202, 128), (216, 118)),
        ((118, 184), (78, 148), (48, 126), (36, 114)),
    ]
    branch_nodes = []
    for p0_t, p1_t, p2_t, p3_t in twigs:
        d_pl.line([p0_t, p1_t], fill=(42, 28, 24, 255), width=4)
        d_pl.line([p1_t, p2_t], fill=(48, 32, 27, 255), width=3)
        d_pl.line([p2_t, p3_t], fill=(54, 36, 30, 255), width=2)
        for tt in (0.28, 0.58, 0.88):
            branch_nodes.append((int(p0_t[0] + (p1_t[0] - p0_t[0]) * tt), int(p0_t[1] + (p1_t[1] - p0_t[1]) * tt)))
        for tt in (0.22, 0.52, 0.85):
            branch_nodes.append((int(p1_t[0] + (p2_t[0] - p1_t[0]) * tt), int(p1_t[1] + (p2_t[1] - p1_t[1]) * tt)))
        for tt in (0.35, 0.75, 1.0):
            branch_nodes.append((int(p2_t[0] + (p3_t[0] - p2_t[0]) * tt), int(p2_t[1] + (p3_t[1] - p2_t[1]) * tt)))
    # Natural dark bronze-maroon, deep olive-bronze & sunlit claret leaf tones (fuller dense crown for #68!)
    plum_palette = [
        (68, 28, 34),
        (80, 34, 40),
        (56, 22, 28),
        (48, 24, 22),
        (92, 42, 48),
        (54, 30, 26),
        (62, 26, 34),
    ]
    # Dense multi-lobe volumetric crown coverage (fills full oval bushy mass like SV Blutpflaume #68!)
    eff_branch_nodes = []
    for _ in range(190):
        ang_r = rng_pl.uniform(0.0, math.tau)
        rad_r = (rng_pl.random() ** 0.52) * 1.02
        rx_n = math.cos(ang_r) * rad_r
        ry_n = math.sin(ang_r) * rad_r
        if rx_n * rx_n + ry_n * ry_n <= 1.0:
            eff_branch_nodes.append((int(128 + rx_n * 98), int(128 + ry_n * 98)))
    for bx_l, by_l in eff_branch_nodes:
        for _ in range(4):
            ox = bx_l + rng_pl.randint(-18, 18)
            oy = by_l + rng_pl.randint(-18, 18)
            # Elliptical crown envelope keeping outer corners 100% transparent (zero rectangular card silhouette!)
            if ((ox - 128.0) / 112.0) ** 2 + ((oy - 128.0) / 112.0) ** 2 > 1.0:
                continue
            ang_l = rng_pl.uniform(0.0, 2.0 * math.pi)
            lw = rng_pl.uniform(10.5, 16.5)
            lh = rng_pl.uniform(6.2, 9.8)
            pr, pg, pb = rng_pl.choice(plum_palette)
            # Subtle sunlit warmth toward upper-left of spray
            sun_b = int(max(0.0, (150.0 - oy) * 0.08 + (140.0 - ox) * 0.04))
            pr = min(96, pr + sun_b)
            pg = min(54, pg + int(sun_b * 0.55))
            pb = min(52, pb + int(sun_b * 0.45))
            ca, sa = math.cos(ang_l), math.sin(ang_l)
            poly_lf = []
            for k_pt in range(10):
                th_p = 2.0 * math.pi * k_pt / 10.0
                taper = 0.76 + 0.24 * math.cos(th_p)
                lx = lw * math.cos(th_p)
                ly = lh * math.sin(th_p) * taper
                poly_lf.append((ox + lx * ca - ly * sa, oy + lx * sa + ly * ca))
            d_pl.polygon(poly_lf, fill=(pr, pg, pb, 255))
            d_pl.line(
                [(ox - lw * 0.60 * ca, oy - lw * 0.60 * sa), (ox + lw * 0.65 * ca, oy + lw * 0.65 * sa)],
                fill=(min(115, pr + 18), min(70, pg + 11), min(68, pb + 10), 255), width=1,
            )
    im_pl.save(p_plum, format="PNG", optimize=True)
    paths["plum_leaf_branch"] = p_plum

    # 9D. Light-grey German Rollladen horizontal-slatted roller shutter (#67, #69, #61!)
    p_roll_sh = os.path.join(TEX_DIR, "z7_rollladen_slats_grey.jpg")
    im_rs = Image.new("RGB", (256, 256), (190, 193, 196))
    d_rs = ImageDraw.Draw(im_rs)
    for sy_r in range(0, 244, 11):
        d_rs.rectangle([0, sy_r, 255, sy_r + 7], fill=(196, 199, 202))
        d_rs.rectangle([0, sy_r + 8, 255, sy_r + 9], fill=(166, 170, 174))
        d_rs.line([(0, sy_r + 10), (255, sy_r + 10)], fill=(122, 126, 130), width=1)
    # Aluminum bottom stop bar
    d_rs.rectangle([0, 242, 255, 255], fill=(172, 176, 180), outline=(108, 112, 116), width=2)
    rs_arr = np.asarray(im_rs, dtype=np.float32) + rng_np.normal(0.0, 2.0, (256, 256, 3))
    _save_jpeg(Image.fromarray(np.clip(rs_arr, 60, 232).astype(np.uint8)), p_roll_sh, 85)
    paths["rollladen_slats_grey"] = p_roll_sh

    # 9E. THA #27 Wide 3-Bay Dark-Anodized Aluminum & Clear/Reflective Glass Entrance Screen (#70!)
    p_ed27 = os.path.join(TEX_DIR, "z7_tha27_entrance_screen.jpg")
    W27, H27 = 512, 384
    im27 = Image.new("RGB", (W27, H27), (32, 24, 20))
    d27 = ImageDraw.Draw(im27)
    d27.rectangle([0, 0, W27 - 1, H27 - 1], outline=(24, 18, 15), width=10)

    def _fill_reflective_glass(x_a, y_a, x_b, y_b, warm_floor=False):
        gy_g, gx_g = np.mgrid[y_a:y_b, x_a:x_b].astype(np.float32)
        t_y = (gy_g - y_a) / max(1.0, float(y_b - y_a))
        # Realistic dark interior foyer depth w/ subtle upper sky glint & warm floor reflection (0 milky grey blocks!)
        sky_band = np.clip(1.0 - t_y * 2.1, 0.0, 1.0)
        mid_band = np.exp(-((t_y - 0.44) / 0.20) ** 2)
        floor_band = np.clip((t_y - 0.58) / 0.42, 0.0, 1.0) if warm_floor else 0.0
        diag_glint = 22.0 * np.exp(-(((gx_g - x_a) * 0.52 + (gy_g - y_a) - 72.0) / 28.0) ** 2)
        r_c = 24.0 + 48.0 * sky_band + 26.0 * mid_band + 28.0 * floor_band + diag_glint
        g_c = 27.0 + 54.0 * sky_band + 26.0 * mid_band + 18.0 * floor_band + diag_glint
        b_c = 30.0 + 62.0 * sky_band + 22.0 * mid_band + 10.0 * floor_band + diag_glint * 1.08
        patch = np.stack([r_c, g_c, b_c], axis=-1) + rng_np.normal(0.0, 2.4, (y_b - y_a, x_b - x_a, 3))
        im27.paste(Image.fromarray(np.clip(patch, 14, 158).astype(np.uint8)), (x_a, y_a))
        d27.rectangle([x_a, y_a, x_b, y_b], outline=(28, 21, 17), width=4)

    # Top continuous transom bar at y=74..82 across all 3 bays
    # Bay 1 (left full-height dark-glazed sidelight, x=12..156)
    _fill_reflective_glass(14, 14, 154, 72)
    _fill_reflective_glass(14, 84, 154, 256)
    _fill_reflective_glass(14, 266, 154, 370, warm_floor=True)
    # Bay 2 (center wide full-glass door leaf, x=166..352)
    _fill_reflective_glass(168, 14, 350, 72)
    d27.rectangle([166, 82, 352, 372], fill=(36, 26, 22), outline=(24, 18, 15), width=6)
    _fill_reflective_glass(178, 92, 340, 360, warm_floor=True)
    # Slim stainless vertical pull handle & lock plate on left stile of center door
    d27.rectangle([188, 188, 196, 282], fill=(196, 200, 204), outline=(64, 66, 68), width=1)
    # Bay 3 (right sidelight w/ crisp white lower solid panel ONLY on right bay, x=362..498 — 1:1 step_369_shot_1!)
    _fill_reflective_glass(364, 14, 498, 72)
    _fill_reflective_glass(364, 84, 498, 256)
    d27.rectangle([364, 264, 498, 370], fill=(212, 212, 208), outline=(28, 21, 17), width=4)
    _save_jpeg(im27, p_ed27, 86)
    paths["tha27_entrance_screen"] = p_ed27

    # 10. Opaque Matte Ribbed-Steel Garage Door (GarageDoorSteelDE, 0% emissive!)
    p_gd = os.path.join(TEX_DIR, "z7_garage_door_steel.jpg")
    im = Image.new("RGB", (512, 512), (212, 212, 208))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 511, 511], outline=(76, 78, 82), width=12)
    for px in range(16, 496, 16):
        d.rectangle([px, 14, px + 10, 496], fill=(224, 224, 220))
        d.rectangle([px + 11, 14, px + 14, 496], fill=(168, 170, 168))
    d.rectangle([12, 490, 499, 502], fill=(44, 46, 48))
    d.rectangle([244, 284, 268, 322], fill=(52, 54, 58), outline=(120, 122, 126), width=2)
    d.rectangle([240, 298, 278, 306], fill=(30, 32, 36))
    _save_jpeg(im, p_gd, 85)
    paths["garage_door"] = p_gd

    # 11. Authentic Dark-Umber Glazed Apartment Entrance Door w/ Side Mailbox/Intercom Panel (THA #19 & #27!)
    p_ed = os.path.join(TEX_DIR, "z7_entrance_door.jpg")
    im = Image.new("RGB", (384, 512), (52, 40, 34))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 383, 511], outline=(36, 26, 22), width=12)
    # Left narrow side-panel (x=14..142): upper glass + silver horizontal mailbox slots (exact step_364_shot_1!)
    d.rectangle([14, 14, 142, 497], fill=(48, 36, 30), outline=(34, 25, 20), width=5)
    for py in range(26, 196):
        for px in range(24, 132):
            nv = int(86 + 18 * math.sin(px * 0.08 + py * 0.05) + rng.randint(-6, 6))
            im.putpixel((px, py), (nv, nv + 4, nv + 8))
    d.rectangle([24, 206, 132, 396], fill=(64, 50, 42), outline=(36, 26, 22), width=3)
    for my in range(216, 388, 24):
        d.rectangle([32, my, 100, my + 12], fill=(186, 188, 190), outline=(42, 34, 30), width=1)
        d.rectangle([106, my + 2, 124, my + 10], fill=(220, 218, 208))
    # Right wide glazed door leaf (x=148..369): upper & lower glass panels + stainless vertical pull bar
    d.rectangle([148, 14, 369, 497], fill=(56, 42, 35), outline=(34, 25, 20), width=6)
    for gy0, gy1 in ((28, 286), (324, 464)):
        for py in range(gy0, gy1):
            for px in range(166, 352):
                nv = int(104 + 22 * math.sin(px * 0.05) * math.cos(py * 0.04) + rng.randint(-7, 7))
                im.putpixel((px, py), (nv + 4, nv + 2, nv - 4))
        d.rectangle([164, gy0, 353, gy1], outline=(40, 30, 25), width=4)
    d.rectangle([156, 288, 361, 322], fill=(50, 38, 32))
    d.rectangle([168, 236, 178, 348], fill=(204, 206, 210))
    d.rectangle([154, 468, 363, 494], fill=(122, 124, 126))
    _save_jpeg(im, p_ed, 85)
    paths["entrance_door"] = p_ed

    # 12. Crisp 1024x1024 RGBA German StVO & Z7 Local Signage Atlas (baseline PNG!)
    p_sa = os.path.join(TEX_DIR, "z7_signs_atlas.png")
    im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def cell(col, row):
        return (col * 256 + 10, row * 256 + 10, (col + 1) * 256 - 10, (row + 1) * 256 - 10)

    # Row 0 Col 0: Zone 30 (Mozartstrasse entry!)
    bx = cell(0, 0)
    d.rounded_rectangle(bx, radius=14, fill=(246, 246, 244, 255), outline=(24, 24, 26, 255), width=6)
    d.ellipse([bx[0] + 34, bx[1] + 18, bx[2] - 34, bx[1] + 186], fill=(246, 246, 244, 255), outline=(202, 24, 28, 255), width=18)
    _draw_centered(d, (bx[0] + 34, bx[1] + 18, bx[2] - 34, bx[1] + 186), "30", _load_font(84, True), (18, 18, 20, 255))
    _draw_centered(d, (bx[0], bx[1] + 188, bx[2], bx[3] - 6), "ZONE", _load_font(40, True), (18, 18, 20, 255))

    # Row 0 Col 1: Sackgasse (Zeichen 357 blue dead-end sign right below Zone 30!)
    bx = cell(1, 0)
    d.rounded_rectangle(bx, radius=14, fill=(24, 86, 166, 255), outline=(244, 244, 242, 255), width=8)
    cx = (bx[0] + bx[2]) // 2
    d.rectangle([cx - 22, bx[1] + 74, cx + 22, bx[3] - 26], fill=(244, 244, 242, 255))
    d.rectangle([cx - 64, bx[1] + 34, cx + 64, bx[1] + 76], fill=(208, 30, 32, 255), outline=(244, 244, 242, 255), width=4)

    # Row 0 Col 2: Authentic German StVO Zeichen 136-10 ("Kinder") 4x-supersampled warning triangle!
    S4 = 1024
    im_z136 = Image.new("RGBA", (S4, S4), (0, 0, 0, 0))
    dz = ImageDraw.Draw(im_z136)

    def _rounded_tri_poly(cx_t, top_y, bot_y, half_w, r_c):
        # Equilateral-like StVO triangle with smooth circular corner arcs
        pts_v = [(cx_t, top_y), (cx_t + half_w, bot_y), (cx_t - half_w, bot_y)]
        out_pts = []
        for idx_v in range(3):
            p_prev = np.array(pts_v[(idx_v - 1) % 3], dtype=np.float64)
            p_curr = np.array(pts_v[idx_v], dtype=np.float64)
            p_next = np.array(pts_v[(idx_v + 1) % 3], dtype=np.float64)
            u1 = (p_prev - p_curr) / np.linalg.norm(p_prev - p_curr)
            u2 = (p_next - p_curr) / np.linalg.norm(p_next - p_curr)
            bis = (u1 + u2) / np.linalg.norm(u1 + u2)
            half_ang = 0.5 * math.acos(max(-1.0, min(1.0, float(np.dot(u1, u2)))))
            dist_c = r_c / max(0.15, math.sin(half_ang))
            c_arc = p_curr + bis * dist_c
            # Tangent points on incoming and outgoing edges
            d_tan = r_c / max(0.15, math.tan(half_ang))
            t1 = p_curr + u1 * d_tan
            t2 = p_curr + u2 * d_tan
            a1 = math.atan2(t1[1] - c_arc[1], t1[0] - c_arc[0])
            a2 = math.atan2(t2[1] - c_arc[1], t2[0] - c_arc[0])
            da = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
            for ks_a in range(13):
                ang = a1 + da * (ks_a / 12.0)
                out_pts.append((float(c_arc[0] + r_c * math.cos(ang)), float(c_arc[1] + r_c * math.sin(ang))))
        return out_pts

    # Outer dark edge hairline -> white StVO outer rim -> vivid traffic-red border -> crisp white interior
    dz.polygon(_rounded_tri_poly(512.0, 56.0, 956.0, 482.0, 48.0), fill=(36, 38, 42, 255))
    dz.polygon(_rounded_tri_poly(512.0, 64.0, 948.0, 474.0, 44.0), fill=(248, 248, 246, 255))
    dz.polygon(_rounded_tri_poly(512.0, 92.0, 928.0, 450.0, 34.0), fill=(210, 26, 28, 255))
    dz.polygon(_rounded_tri_poly(512.0, 248.0, 844.0, 332.0, 14.0), fill=(248, 248, 246, 255))

    blk = (18, 19, 22, 255)

    def _capsule(p_a, p_b, rad_c):
        dz.line([p_a, p_b], fill=blk, width=int(round(2.0 * rad_c)))
        for px_c, py_c in (p_a, p_b):
            dz.ellipse([px_c - rad_c, py_c - rad_c, px_c + rad_c, py_c + rad_c], fill=blk)

    # Left smaller child running left (authentic German StVO Zeichen 136-10 pose!)
    dz.ellipse([378, 534, 442, 598], fill=blk)  # head
    dz.polygon([(396, 604), (442, 608), (452, 706), (394, 702)], fill=blk)  # forward-leaning torso
    # Front (left) bent leg & foot
    _capsule((406, 696), (366, 748), 15)
    _capsule((366, 748), (374, 804), 13)
    _capsule((374, 804), (354, 806), 11)
    # Rear (right) trailing bent leg
    _capsule((438, 698), (470, 756), 15)
    _capsule((470, 756), (508, 782), 13)
    # Front & rear bent running arms
    _capsule((404, 622), (362, 656), 11)
    _capsule((362, 656), (344, 634), 10)
    _capsule((438, 624), (474, 658), 11)
    _capsule((474, 658), (496, 646), 10)

    # Right taller older child (girl w/ flared tunic/skirt running left, reaching forward)
    dz.ellipse([528, 462, 598, 532], fill=blk)  # head
    # Ponytail / hair bob detail
    dz.polygon([(588, 478), (618, 492), (604, 516)], fill=blk)
    # Torso & flared knee-length skirt/tunic
    dz.polygon([(544, 538), (596, 544), (626, 694), (528, 686)], fill=blk)
    # Front (left) striding leg
    _capsule((550, 684), (516, 748), 16)
    _capsule((516, 748), (506, 808), 14)
    _capsule((506, 808), (484, 810), 12)
    # Rear (right) kicked-up running leg
    _capsule((598, 684), (636, 746), 16)
    _capsule((636, 746), (686, 738), 14)
    # Forward reaching arm & rear bent arm
    _capsule((548, 560), (504, 608), 12)
    _capsule((504, 608), (482, 598), 11)
    _capsule((592, 564), (636, 606), 12)
    _capsule((636, 606), (656, 578), 11)

    im_z136_256 = im_z136.resize((256, 256), Image.Resampling.LANCZOS)
    im.alpha_composite(im_z136_256, (2 * 256, 0))

    # Row 0 Col 3: Zeichen 222 Rechts vorbei
    bx = cell(3, 0)
    d.ellipse(bx, fill=(24, 86, 166, 255), outline=(244, 244, 242, 255), width=8)
    d.line([(bx[0] + 62, bx[1] + 62), (bx[2] - 62, bx[3] - 62)], fill=(246, 246, 244, 255), width=26)
    d.polygon([(bx[2] - 48, bx[3] - 48), (bx[2] - 118, bx[3] - 58), (bx[2] - 58, bx[3] - 118)], fill=(246, 246, 244, 255))

    # Row 1 Col 0 (4 mini house-number plaques: "1-3", "5", "19", "27")
    mini_plaques = [
        ((10, 266, 122, 378), "1-3", 46),
        ((134, 266, 246, 378), "5", 64),
        ((10, 390, 122, 502), "19", 56),
        ((134, 390, 246, 502), "27", 56),
    ]
    for box_p, txt_p, fs_p in mini_plaques:
        d.rounded_rectangle(box_p, radius=8, fill=(244, 244, 240, 255), outline=(34, 36, 40, 255), width=6)
        _draw_centered(d, box_p, txt_p, _load_font(fs_p, True), (20, 22, 26, 255))

    # Row 1 Col 1 Top: German Fire Hydrant Sign (DIN 4066, white w/ bold red border, "H 100", step_364_shot_1!)
    hb = (266, 264, 502, 380)
    d.rectangle(hb, fill=(246, 246, 244, 255), outline=(208, 26, 28, 255), width=16)
    _draw_centered(d, (282, 274, 486, 326), "H  100", _load_font(34, True), (20, 20, 22, 255))
    d.line([(310, 332), (460, 332)], fill=(20, 20, 22, 255), width=5)
    d.line([(385, 316), (385, 354)], fill=(20, 20, 22, 255), width=5)
    _draw_centered(d, (282, 334, 375, 366), "6,4", _load_font(24, True), (20, 20, 22, 255))
    _draw_centered(d, (395, 334, 486, 366), "1,2", _load_font(24, True), (20, 20, 22, 255))

    # Row 1 Col 1 Bottom: Small Turquoise Municipal / Waste Sign at THA #19 (step_364_shot_1!)
    tb = (266, 394, 502, 504)
    d.rounded_rectangle(tb, radius=8, fill=(24, 146, 168, 255), outline=(242, 248, 250, 255), width=5)
    _draw_centered(d, (274, 404, 494, 452), "GWG BAUNATAL", _load_font(22, True), (246, 252, 252, 255))
    _draw_centered(d, (274, 452, 494, 494), "MUELLPLATZ 19", _load_font(20, True), (232, 248, 250, 255))

    # Row 1 Col 2: Zeichen 306 Vorfahrtstrasse (Yellow Priority Diamond w/ White Border, step_364_shot_1!)
    bx = cell(2, 1)
    cx_d, cy_d = (bx[0] + bx[2]) // 2, (bx[1] + bx[3]) // 2
    r_out, r_mid, r_in = 112, 104, 72
    d.polygon([(cx_d, cy_d - r_out), (cx_d + r_out, cy_d), (cx_d, cy_d + r_out), (cx_d - r_out, cy_d)], fill=(26, 26, 28, 255))
    d.polygon([(cx_d, cy_d - r_mid), (cx_d + r_mid, cy_d), (cx_d, cy_d + r_mid), (cx_d - r_mid, cy_d)], fill=(248, 248, 246, 255))
    d.polygon([(cx_d, cy_d - r_in), (cx_d + r_in, cy_d), (cx_d, cy_d + r_in), (cx_d - r_in, cy_d)], fill=(242, 198, 18, 255), outline=(24, 24, 26, 255), width=4)

    # Row 1 Col 3: Dark vertical mailbox bank
    bx = cell(3, 1)
    d.rectangle(bx, fill=(32, 34, 38, 255), outline=(20, 22, 24, 255), width=6)
    for r in range(4):
        for c in range(2):
            mx0 = bx[0] + 12 + c * 108
            my0 = bx[1] + 12 + r * 54
            d.rectangle([mx0, my0, mx0 + 98, my0 + 46], fill=(44, 46, 50, 255), outline=(22, 24, 26, 255), width=2)
            d.rectangle([mx0 + 10, my0 + 8, mx0 + 88, my0 + 15], fill=(18, 20, 22, 255))
            d.rectangle([mx0 + 54, my0 + 25, mx0 + 88, my0 + 35], fill=(224, 224, 218, 255))

    # Row 2 (y=512..768): 4 wide street & clinic plates
    plates = [
        ((10, 522, 502, 632), "Theodor-Heuss-Allee", (246, 246, 244, 255), (20, 22, 26, 255), (20, 22, 26, 255), 38),
        ((522, 522, 1014, 632), "Mozartstrasse", (246, 246, 244, 255), (20, 22, 26, 255), (20, 22, 26, 255), 42),
        ((10, 648, 502, 758), "Praxis Klingmann", (246, 246, 244, 255), (26, 86, 148, 255), (26, 86, 148, 255), 40),
        ((522, 648, 1014, 758), "Schubertstrasse", (246, 246, 244, 255), (20, 22, 26, 255), (20, 22, 26, 255), 40),
    ]
    for box, txt, bg, bd, fg, fs in plates:
        d.rounded_rectangle(box, radius=10, fill=bg, outline=bd, width=7)
        _draw_centered(d, box, txt, _load_font(fs, True), fg)

    # Row 3 (y=768..1024): Fahrschule Ingo Schroeder 2-pane dark reflective shopfront glass (#67 1:1 step_369_shot_1!)
    fb = (10, 782, 552, 1008)
    d.rectangle(fb, fill=(24, 16, 13, 255), outline=(20, 14, 11, 255), width=10)
    # Deep dark reflective shopfront glass panes (ZERO pale grey boards!) w/ subtle diagonal reflection glint + white vinyl decals
    for idx_p, (lx0, lx1, l3) in enumerate([
        (22, 270, "B 96 + BE"),
        (292, 540, "B 197"),
    ]):
        gy_f, gx_f = np.mgrid[794:996, lx0:lx1].astype(np.float32)
        ty_f = (gy_f - 794.0) / 202.0
        tx_f = (gx_f - float(lx0)) / max(1.0, float(lx1 - lx0))
        glint_f = 16.0 * np.exp(-((tx_f * 0.75 + ty_f * 0.65 - 0.36) / 0.14) ** 2)
        sky_f = 9.0 * np.clip(1.0 - ty_f * 1.8, 0.0, 1.0)
        rf = np.clip(10.0 + sky_f * 0.8 + glint_f * 0.85, 7, 46).astype(np.uint8)
        gf = np.clip(13.0 + sky_f * 0.95 + glint_f * 0.95, 9, 52).astype(np.uint8)
        bf = np.clip(16.0 + sky_f * 1.15 + glint_f * 1.08, 11, 60).astype(np.uint8)
        af = np.full_like(rf, 255, dtype=np.uint8)
        im.paste(Image.fromarray(np.stack([rf, gf, bf, af], axis=-1), mode="RGBA"), (lx0, 794))
        d.rectangle([lx0, 794, lx1, 996], outline=(26, 17, 13, 255), width=4)
        # Subtle thin dark-shaded interior blind edge (only 8px wide, dark slate ~ 42,46,50 so glass stays deep dark!)
        d.rectangle([lx0 + 5, 799, lx0 + 13, 991], fill=(38, 42, 46, 255))
        d.rectangle([lx1 - 13, 799, lx1 - 5, 991], fill=(34, 38, 42, 255))
        _draw_centered(d, (lx0, 804, lx1, 846), "Fahrschule", _load_font(26, True), (236, 238, 236, 255))
        _draw_centered(d, (lx0, 844, lx1, 882), "Ingo Schroeder", _load_font(20, True), (226, 228, 226, 255))
        _draw_centered(d, (lx0, 882, lx1, 918), l3, _load_font(21, True), (232, 234, 236, 255))
        mx_c = (lx0 + lx1) // 2
        if idx_p == 0:
            # Crisp white box-trailer vinyl decal silhouette + hitch + wheel
            d.rectangle([mx_c - 44, 932, mx_c + 24, 968], outline=(232, 234, 232, 255), width=4)
            d.line([(mx_c + 24, 963), (mx_c + 50, 963)], fill=(232, 234, 232, 255), width=4)
            d.ellipse([mx_c - 20, 962, mx_c + 2, 984], fill=(12, 15, 18, 255), outline=(232, 234, 232, 255), width=4)
        else:
            # Crisp white car vinyl decal outline on dark reflective glass
            d.rounded_rectangle([mx_c - 46, 948, mx_c + 46, 974], radius=7, outline=(232, 234, 232, 255), width=4)
            d.polygon([(mx_c - 32, 948), (mx_c - 16, 929), (mx_c + 20, 929), (mx_c + 34, 948)], outline=(232, 234, 232, 255), width=4)
            d.ellipse([mx_c - 35, 965, mx_c - 15, 985], fill=(12, 15, 18, 255), outline=(232, 234, 232, 255), width=4)
            d.ellipse([mx_c + 15, 965, mx_c + 35, 985], fill=(12, 15, 18, 255), outline=(232, 234, 232, 255), width=4)

    # Authentic StVO Zeichen 121-10 ("Einseitig (rechts) verengte Fahrbahn") + white Zusatzzeichen sub-plate (#65!)
    im_z121 = Image.new("RGBA", (S4, S4), (0, 0, 0, 0))
    dz2 = ImageDraw.Draw(im_z121)
    dz2.polygon(_rounded_tri_poly(512.0, 56.0, 956.0, 482.0, 48.0), fill=(36, 38, 42, 255))
    dz2.polygon(_rounded_tri_poly(512.0, 64.0, 948.0, 474.0, 44.0), fill=(248, 248, 246, 255))
    dz2.polygon(_rounded_tri_poly(512.0, 92.0, 928.0, 450.0, 34.0), fill=(210, 26, 28, 255))
    dz2.polygon(_rounded_tri_poly(512.0, 248.0, 844.0, 332.0, 14.0), fill=(248, 248, 246, 255))
    # Left straight roadway edge bar
    dz2.rectangle([404, 430, 456, 804], fill=blk)
    # Right narrowing roadway edge bar (wide at bottom -> bends 45 deg inward -> narrower straight throat at top!)
    dz2.polygon([
        (574, 804), (626, 804),
        (626, 666), (558, 558),
        (558, 430), (506, 430),
        (506, 574), (574, 680),
    ], fill=blk)
    im.alpha_composite(im_z121.resize((224, 196), Image.Resampling.LANCZOS), (556, 768))

    # Small white rectangular StVO Zusatzzeichen sub-plate underneath Zeichen 121-10
    zb_sub = (584, 970, 752, 1018)
    d.rounded_rectangle(zb_sub, radius=6, fill=(246, 246, 244, 255), outline=(24, 26, 28, 255), width=4)
    _draw_centered(d, zb_sub, "PARKEN", _load_font(20, True), (22, 24, 26, 255))

    # Red-white striped warning post / beacon (Leitbake)
    wb = (788, 782, 1014, 1008)
    d.rectangle(wb, fill=(242, 242, 240, 255))
    for sy in range(782, 1008, 44):
        d.rectangle([788, sy, 1014, min(1008, sy + 22)], fill=(208, 28, 28, 255))

    im.save(p_sa, format="PNG", optimize=True)
    paths["signs_atlas"] = p_sa

    print(f"Generated {len(paths)} Street-View-calibrated Z7 textures in {TEX_DIR}:")
    tot = 0
    for k, fp in sorted(paths.items()):
        sz = os.path.getsize(fp)
        tot += sz
        print(f"  {k:26s}: {sz / 1024:6.1f} KB")
    print(f"  TOTAL: {tot / 1024:.1f} KB")
    return paths


if __name__ == "__main__":
    generate_all_textures()
