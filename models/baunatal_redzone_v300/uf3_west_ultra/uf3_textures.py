#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ultra-Fidelity 1:1 Texture & German Signage Atlas Generator for UF-3
(West Baunatal: NW VW-Beetle Roundabout, GenoHotel, EKS + Sporthalle + Bus Bay,
Parkstadion South Gatehouse, Glatzer Str. Ivy Noise Barrier).
Strictly baseline SOF0 JPEG / optimized PNG, 0 WebP, 0 SOF2, 0 Cyrillic.
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 1024x1024 UF-3 Signage Atlas UVs (glTF v=0 bottom, v=1 top)
UF3_SIGN_UVS = {
    # Row 0 (y=0..256 -> v=0.75..1.00)
    "z215_roundabout":    (0.006, 0.878, 0.120, 0.994),
    "z625_chevron":       (0.130, 0.878, 0.246, 0.994),
    "parkstadion_finger": (0.008, 0.760, 0.244, 0.862),
    "genohotel_logo":     (0.255, 0.755, 0.745, 0.995),
    "jugendzentrum":      (0.755, 0.755, 0.995, 0.995),
    # Row 1 (y=256..512 -> v=0.50..0.75)
    "parkstadion_bn": (0.005, 0.505, 0.495, 0.745),
    "sgt_tennis":     (0.505, 0.505, 0.995, 0.745),
    # Row 2 (y=512..768 -> v=0.25..0.50): StVO signs
    "bus_h":          (0.010, 0.260, 0.240, 0.490),
    "z283_nostop":    (0.260, 0.260, 0.490, 0.490),
    "z222_right":     (0.510, 0.260, 0.740, 0.490),
    "z205_yield":     (0.760, 0.260, 0.990, 0.490),
    # Row 3 (y=768..1024 -> v=0.00..0.25)
    "speed_60":       (0.010, 0.010, 0.240, 0.240),
    "speed_30":       (0.260, 0.010, 0.490, 0.240),
    "caution_road":   (0.510, 0.010, 0.740, 0.240),
    "st_bahnhof":     (0.758, 0.172, 0.992, 0.242),
    "st_fea":         (0.758, 0.092, 0.992, 0.162),
    "zusatz_bus":     (0.758, 0.012, 0.992, 0.082),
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


def _height_to_normal(height_arr, strength=2.2):
    """Convert 2D float heightmap [0..1] to OpenGL tangent-space normal RGB uint8 image."""
    gy, gx = np.gradient(height_arr)
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(height_arr)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= norm
    ny /= norm
    nz /= norm
    out = np.zeros((*height_arr.shape, 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def generate_uf3_textures():
    paths = {}
    rng_np = np.random.default_rng(2026300)
    rng = random.Random(2026300)

    # 1. Deep Brushed Anodized Metallic Elliptical EKS Pylon Cylindrical Wrap (1024x512 baseline JPEG)
    W, H = 1024, 512
    yy, xx = np.mgrid[0:H, 0:W]
    brush = rng_np.normal(0.0, 2.4, (H, W)) + 6.0 * np.sin(xx * 2.0 * math.pi / 256.0 + 0.6)
    streak = rng_np.normal(0.0, 2.2, (H, 1))
    arr = np.zeros((H, W, 3), dtype=np.float32)
    # Deeper anodized brushed aluminum with realistic vertical/horizontal sheen variation
    arr[:, :, 0] = 104.0 + brush + streak
    arr[:, :, 1] = 111.0 + brush + streak
    arr[:, :, 2] = 118.0 + brush + streak
    v_grad = (1.0 - yy / float(H)) * 18.0 - 8.0
    arr += v_grad[:, :, None]
    # Subtle warm/cool anodized reflection bands along height
    arr[:, :, 0] += 5.0 * np.sin(yy * math.pi / 128.0)
    arr[:, :, 2] -= 4.0 * np.cos(yy * math.pi / 128.0)
    im = Image.fromarray(np.clip(arr, 54, 196).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for sy in (86, 176, 268, 358, 430):
        d.line([(0, sy), (W - 1, sy)], fill=(62, 67, 73), width=3)
        d.line([(0, sy + 3), (W - 1, sy + 3)], fill=(142, 148, 155), width=1)
    for vx_s in range(0, W, 128):
        d.line([(vx_s, 0), (vx_s, 430)], fill=(74, 80, 86), width=2)
        d.line([(vx_s + 2, 0), (vx_s + 2, 430)], fill=(134, 140, 146), width=1)
    # Satin silver lower base plinth band (bottom ~16% of tower, 1:1 step_82_shot_1.png)
    d.rectangle([0, 432, W - 1, H - 1], fill=(126, 131, 136))
    d.line([(0, 432), (W - 1, 432)], fill=(58, 62, 68), width=4)
    f_eks = _load_font(64, bold=True)
    for cx_u in (282, 782):
        # Crisp engraved dark outline + bright anodized-cut EKS lettering
        _draw_centered(d, (cx_u - 96, 24, cx_u + 96, 88), "EKS", f_eks, (30, 34, 38))
        _draw_centered(d, (cx_u - 100, 20, cx_u + 92, 84), "EKS", f_eks, (236, 241, 246))
    p = os.path.join(TEX_DIR, "uf3_eks_pylon_wrap.jpg")
    _save_jpeg(im, p, 90)
    paths["eks_pylon_wrap"] = p

    # 2. EKS Textured Clinker / Architectural Red Cladding Panels (diff + nor)
    N = 512
    im = Image.new("RGB", (N, N), (96, 42, 32))
    h_map = np.ones((N, N), dtype=np.float32) * 0.78
    d = ImageDraw.Draw(im)
    # Staggered clinker brick courses (16 courses x 8 bricks, dark recessed mortar joints)
    n_bricks_rows = 16
    bh = N // n_bricks_rows  # 32 px
    bw = 64
    for r in range(n_bricks_rows):
        y0 = r * bh
        y1 = y0 + bh - 1
        stagger = (r % 2) * (bw // 2) + rng.randint(-4, 4)
        x_cur = -stagger
        while x_cur < N:
            w_b = rng.choice([56, 60, 64, 68])
            bx0 = max(0, x_cur + 2)
            bx1 = min(N - 1, x_cur + w_b - 2)
            if bx1 > bx0 + 6:
                # Rich weathered clinker tones: deep rust, terracotta brown, dark umber
                base_r = rng.randint(128, 176)
                base_g = rng.randint(46, 74)
                base_b = rng.randint(30, 48)
                d.rectangle([bx0, y0 + 2, bx1, y1 - 2], fill=(base_r, base_g, base_b))
                # Subtle brick face mottling streaks & kiln blush
                if rng.random() < 0.35:
                    d.rectangle([bx0 + 4, y0 + 6, bx1 - 4, y1 - 6], fill=(
                        min(190, base_r + rng.randint(-14, 16)),
                        min(88, base_g + rng.randint(-8, 10)),
                        min(58, base_b + rng.randint(-6, 8)),
                    ))
                # Brick bevel highlight/shadow
                d.line([(bx0, y0 + 2), (bx1, y0 + 2)], fill=(min(205, base_r + 18), min(92, base_g + 12), min(62, base_b + 10)), width=1)
                d.line([(bx0, y1 - 2), (bx1, y1 - 2)], fill=(max(70, base_r - 24), max(30, base_g - 14), max(20, base_b - 10)), width=1)
                h_map[y0 + 2 : y1 - 1, bx0 : bx1 + 1] = 0.85 + rng.uniform(-0.05, 0.05)
            x_cur += w_b
        # Horizontal mortar bed joint
        d.rectangle([0, y0, N - 1, y0 + 1], fill=(108, 96, 86))
        h_map[y0 : y0 + 3, :] = 0.14
    # Architectural panel expansion joints every 256 px
    for px_j in (0, 254, 255, 509):
        d.rectangle([px_j, 0, px_j + 2, N - 1], fill=(64, 56, 50))
        h_map[:, px_j : px_j + 3] = 0.10
    a_r = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 4.5, (N, N, 3))
    p_d = os.path.join(TEX_DIR, "uf3_eks_red_panels_diff.jpg")
    p_n = os.path.join(TEX_DIR, "uf3_eks_red_panels_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(a_r, 20, 235).astype(np.uint8)), p_d, 86)
    _save_jpeg(_height_to_normal(h_map, strength=3.6), p_n, 86)
    paths["eks_red_diff"] = p_d
    paths["eks_red_nor"] = p_n

    # 2b. Rich Warm Red-Brown Clinker Brick PBR for Parkstadion Gatehouse (diff + nor)
    im_c = Image.new("RGB", (N, N), (78, 62, 52))
    h_c = np.ones((N, N), dtype=np.float32) * 0.78
    dc = ImageDraw.Draw(im_c)
    c_rows = 16
    ch_px = N // c_rows
    for r in range(c_rows):
        y0 = r * ch_px
        y1 = y0 + ch_px - 1
        stagger = (r % 2) * 32 + rng.randint(-4, 4)
        x_cur = -stagger
        while x_cur < N:
            w_b = rng.choice([56, 58, 62, 66])
            bx0 = max(0, x_cur + 2)
            bx1 = min(N - 1, x_cur + w_b - 2)
            if bx1 > bx0 + 4:
                # Warm red-brown kiln-fired brick palette
                rr = rng.randint(118, 168)
                gg = rng.randint(52, 82)
                bb = rng.randint(38, 56)
                dc.rectangle([bx0, y0 + 2, bx1, y1 - 2], fill=(rr, gg, bb))
                dc.line([(bx0, y0 + 2), (bx1, y0 + 2)], fill=(min(195, rr + 16), min(108, gg + 12), min(76, bb + 10)), width=1)
                dc.line([(bx0, y1 - 2), (bx1, y1 - 2)], fill=(max(66, rr - 26), max(30, gg - 16), max(22, bb - 12)), width=1)
                h_c[y0 + 2 : y1 - 1, bx0 : bx1 + 1] = 0.86 + rng.uniform(-0.05, 0.05)
            x_cur += w_b
        dc.rectangle([0, y0, N - 1, y0 + 1], fill=(112, 104, 94))
        h_c[y0 : y0 + 3, :] = 0.14
    c_arr = np.asarray(im_c, dtype=np.float32) + rng_np.normal(0.0, 4.2, (N, N, 3))
    p_cw_d = os.path.join(TEX_DIR, "uf3_clinker_warm_diff.jpg")
    p_cw_n = os.path.join(TEX_DIR, "uf3_clinker_warm_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(c_arr, 20, 235).astype(np.uint8)), p_cw_d, 86)
    _save_jpeg(_height_to_normal(h_c, strength=3.4), p_cw_n, 86)
    paths["clinker_warm_diff"] = p_cw_d
    paths["clinker_warm_nor"] = p_cw_n

    # 2c. Dark-Reflective 2-Story Pavilion Glass with Visible Interior Floor Slabs & Columns (512x512 diff + nor)
    pg_arr = np.zeros((N, N, 3), dtype=np.float32)
    yy_p, xx_p = np.mgrid[0:N, 0:N]
    v_p = 1.0 - (yy_p / float(N))
    u_p = xx_p / float(N)
    # Cool sky reflection on upper half, deep dark reflective glass below
    sky_band = np.clip((v_p - 0.36) * 1.8, 0.0, 1.0) ** 1.2
    pg_arr[:, :, 0] = 20.0 + 64.0 * sky_band + 10.0 * np.sin(u_p * 6.0)
    pg_arr[:, :, 1] = 28.0 + 76.0 * sky_band + 12.0 * np.sin(u_p * 5.0 + 0.4)
    pg_arr[:, :, 2] = 38.0 + 86.0 * sky_band + 12.0 * np.cos(u_p * 5.0)
    pg_im = Image.fromarray(np.clip(pg_arr + rng_np.normal(0.0, 1.8, (N, N, 3)), 12, 205).astype(np.uint8))
    pd_im = ImageDraw.Draw(pg_im)
    # Dark interior volume with visible floor slab band at 2F floor level and ceiling slab
    pd_im.rectangle([14, 190, N - 15, N - 16], fill=(28, 34, 40))
    pd_im.rectangle([14, 286, N - 15, 316], fill=(96, 104, 110))  # 2F floor slab concrete edge
    pd_im.line([(14, 286), (N - 15, 286)], fill=(142, 152, 160), width=3)
    pd_im.line([(14, 316), (N - 15, 316)], fill=(16, 20, 24), width=4)
    # Interior structural columns behind glass (visible silhouettes) + ceiling light strips
    for cx_col in (76, 256, 436):
        pd_im.rectangle([cx_col - 15, 72, cx_col + 15, 456], fill=(20, 24, 30))
        pd_im.rectangle([cx_col - 11, 74, cx_col - 5, 454], fill=(46, 54, 62))
    # Subtle warm interior desk/light hints in ground floor & 2F
    for ly in (154, 238, 386, 412):
        pd_im.rectangle([42, ly, 196, ly + 10], fill=(72, 66, 54))
        pd_im.rectangle([290, ly + 6, 472, ly + 16], fill=(68, 62, 50))
    # Diagonal glass reflections (semi-transparent look)
    for k_r in range(3):
        ox_r = 30 + k_r * 170
        pd_im.polygon([(ox_r, 14), (ox_r + 58, 14), (ox_r - 20, 496), (ox_r - 78, 496)], fill=(116, 136, 156))
        pd_im.polygon([(ox_r + 86, 14), (ox_r + 108, 14), (ox_r + 30, 496), (ox_r + 8, 496)], fill=(88, 106, 126))
    # Subtle horizontal louver/transom lines in upper zone
    for ly in range(30, 186, 22):
        pd_im.line([(14, ly), (N - 15, ly)], fill=(46, 58, 70), width=2)
    # Crisp dark frame/gasket around bay perimeter
    pd_im.rectangle([0, 0, N - 1, N - 1], outline=(36, 42, 48), width=12)
    pd_im.rectangle([12, 12, N - 13, N - 13], outline=(64, 74, 84), width=2)
    p_pgd = os.path.join(TEX_DIR, "uf3_pavilion_glass_dark.jpg")
    p_pgn = os.path.join(TEX_DIR, "uf3_pavilion_glass_dark_nor.jpg")
    _save_jpeg(pg_im, p_pgd, 88)
    _save_jpeg(_height_to_normal(np.full((N, N), 0.5, dtype=np.float32), strength=0.20), p_pgn, 84)
    paths["pavilion_glass_dark_diff"] = p_pgd
    paths["pavilion_glass_dark_nor"] = p_pgn

    # 2d. Weathered Cool-Grey Concrete Utility Cabinet (Trafokasten) with Louvers & Decals (256x256 diff + nor)
    TW = 256
    tr_im = Image.new("RGB", (TW, TW), (148, 154, 158))
    tr_h = np.ones((TW, TW), dtype=np.float32) * 0.72
    td = ImageDraw.Draw(tr_im)
    # Two door leaves with center vertical seam
    td.rectangle([0, 0, TW - 1, TW - 1], fill=(142, 149, 154))
    td.line([(TW // 2, 6), (TW // 2, TW - 10)], fill=(58, 62, 66), width=4)
    td.line([(8, 10), (TW - 9, 10)], fill=(176, 182, 186), width=3)
    td.line([(8, TW - 12), (TW - 9, TW - 12)], fill=(84, 88, 92), width=4)
    tr_h[150:158, :] = 0.25
    # Ventilation louver slats (rows of dark horizontal slots on top third and side panels)
    for ly in range(26, 88, 9):
        td.rectangle([22, ly, 108, ly + 4], fill=(44, 48, 52))
        td.rectangle([148, ly, 234, ly + 4], fill=(44, 48, 52))
        td.line([(22, ly + 5), (108, ly + 5)], fill=(176, 182, 186), width=1)
        td.line([(148, ly + 5), (234, ly + 5)], fill=(176, 182, 186), width=1)
        tr_h[ly : ly + 5, 22:108] = 0.20
        tr_h[ly : ly + 5, 148:234] = 0.20
    # Weathering streaks, grime gradient near base, utility warning decals
    for sx in range(14, TW, 34):
        td.line([(sx, 94), (sx + rng.randint(-4, 4), TW - 18)], fill=(116, 122, 126), width=2)
    # Yellow/black warning triangle + small warning decal on left door
    td.polygon([(54, 146), (72, 182), (36, 182)], fill=(218, 176, 34), outline=(28, 30, 32))
    td.text((52, 162), "!", fill=(24, 24, 26))
    td.rectangle([164, 148, 224, 166], fill=(224, 222, 214), outline=(42, 46, 50), width=1)
    td.rectangle([168, 152, 220, 156], fill=(186, 52, 40))
    td.rectangle([168, 159, 210, 162], fill=(54, 58, 62))
    # Two triangular-key door handles
    for hx in (114, 132):
        td.rectangle([hx, 122, hx + 10, 140], fill=(30, 32, 36))
    # Grime / rust near bottom
    for iy in range(TW - 46, TW):
        f_g = (iy - (TW - 46)) / 46.0
        td.rectangle([0, iy, TW - 1, iy], fill=(int(138 - f_g * 42), int(144 - f_g * 44), int(148 - f_g * 44)))
    tr_arr = np.asarray(tr_im, dtype=np.float32) + rng_np.normal(0.0, 3.6, (TW, TW, 3))
    tr_grain = rng_np.normal(0.0, 0.04, (TW, TW)).astype(np.float32)
    p_trd = os.path.join(TEX_DIR, "uf3_trafo_diff.jpg")
    p_trn = os.path.join(TEX_DIR, "uf3_trafo_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(tr_arr, 18, 236).astype(np.uint8)), p_trd, 86)
    _save_jpeg(_height_to_normal(np.clip(tr_h + tr_grain, 0.0, 1.0), strength=2.6), p_trn, 84)
    paths["trafo_diff"] = p_trd
    paths["trafo_nor"] = p_trn

    # 3. Weathered Vertical Dark-Brown Timber Slats (Glatzer Str. Noise Wall upper tier, diff + nor)
    im = Image.new("RGB", (N, N), (88, 64, 46))
    h_map = np.ones((N, N), dtype=np.float32) * 0.70
    d = ImageDraw.Draw(im)
    for tx in range(0, N, 24):
        v = rng.randint(-12, 12)
        col = (max(56, min(132, 96 + v)), max(40, min(98, 70 + v // 2)), max(26, min(72, 48 + v // 2)))
        d.rectangle([tx + 2, 0, tx + 21, N - 1], fill=col)
        d.rectangle([tx, 0, tx + 2, N - 1], fill=(40, 28, 20))
        h_map[:, tx : tx + 3] = 0.10
        for gx in range(tx + 4, tx + 20, 4):
            gv = rng.randint(-10, 10)
            d.line([(gx, 0), (gx, N - 1)], fill=(max(30, col[0] + gv), max(22, col[1] + gv // 2), max(16, col[2] + gv // 2)), width=1)
    for ry in (0, 240, 492):
        d.rectangle([0, ry, N - 1, min(N - 1, ry + 18)], fill=(72, 52, 36))
        h_map[ry : min(N, ry + 18), :] = 0.90
    w_arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 3.8, (N, N, 3))
    p_td = os.path.join(TEX_DIR, "uf3_timber_slats_diff.jpg")
    p_tn = os.path.join(TEX_DIR, "uf3_timber_slats_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(w_arr, 20, 200).astype(np.uint8)), p_td, 85)
    _save_jpeg(_height_to_normal(h_map, strength=3.2), p_tn, 85)
    paths["timber_slats_diff"] = p_td
    paths["timber_slats_nor"] = p_tn

    # 4. Terracotta Horizontal Wood Siding (FEA #20 rowhouses, diff + nor)
    im = Image.new("RGB", (N, N), (144, 62, 42))
    h_map = np.ones((N, N), dtype=np.float32) * 0.72
    d = ImageDraw.Draw(im)
    for by in range(0, N, 24):
        v = rng.randint(-9, 9)
        d.rectangle([0, by, N - 1, by + 20], fill=(154 + v, 68 + v // 2, 46 + v // 2))
        d.rectangle([0, by + 21, N - 1, by + 23], fill=(82, 34, 24))
        h_map[by + 20 : min(N, by + 24), :] = 0.15
    rw_arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 3.5, (N, N, 3))
    p_rwd = os.path.join(TEX_DIR, "uf3_red_wood_diff.jpg")
    p_rwn = os.path.join(TEX_DIR, "uf3_red_wood_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(rw_arr, 22, 220).astype(np.uint8)), p_rwd, 84)
    _save_jpeg(_height_to_normal(h_map, strength=2.6), p_rwn, 84)
    paths["red_wood_diff"] = p_rwd
    paths["red_wood_nor"] = p_rwn

    # 5. Cascading Botanical Ivy Curtain Alpha-MASK Card (512x512 RGBA PNG)
    # Balanced ~48% coverage spread over the full 512px card with tapered top runner stems and
    # hanging bottom strands (no thick border cut-off, lower alpha-test overdraw on the noise wall).
    ivy_im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(ivy_im)
    for s_idx in range(18):
        vx = 34.0 + (512.0 - 68.0) * (s_idx + rng.uniform(0.15, 0.85)) / 18.0
        y_top = rng.uniform(14, 100)
        y_end = rng.uniform(390, 492)
        pts_v = []
        y_cur = y_top
        while y_cur < y_end:
            vx_j = vx + 12.0 * math.sin(y_cur * 0.028 + s_idx) + rng.uniform(-4, 4)
            pts_v.append((min(486.0, max(26.0, vx_j)), y_cur))
            y_cur += 26.0
        if len(pts_v) >= 2:
            idraw.line(pts_v, fill=(38, 48, 22, 255), width=rng.randint(2, 3))
        for k_p, (px, py) in enumerate(pts_v):
            n_lf = rng.randint(2, 4)
            for _ in range(n_lf):
                ox = min(486.0, max(26.0, px + rng.uniform(-20, 20)))
                oy = min(496.0, max(16.0, py + rng.uniform(-18, 18)))
                ang = rng.uniform(-1.2, 1.2) + math.pi * 0.5
                sz = rng.uniform(12, 24)
                ca, sa = math.cos(ang), math.sin(ang)
                nx, ny = -sa, ca
                poly = [
                    (min(506.0, max(6.0, ox - ca * sz * 0.3)), min(506.0, max(6.0, oy - sa * sz * 0.3))),
                    (min(506.0, max(6.0, ox + nx * sz * 0.55)), min(506.0, max(6.0, oy + ny * sz * 0.55))),
                    (min(506.0, max(6.0, ox + ca * sz * 0.85)), min(506.0, max(6.0, oy + sa * sz * 0.85))),
                    (min(506.0, max(6.0, ox - nx * sz * 0.55)), min(506.0, max(6.0, oy - ny * sz * 0.55))),
                ]
                sun = 1.0 - (py / 512.0) * 0.35 + rng.uniform(-0.18, 0.22)
                gv = int(max(36, min(148, 52 + sun * 64)))
                rv = int(gv * rng.uniform(0.48, 0.68))
                bv = int(gv * rng.uniform(0.22, 0.36))
                idraw.polygon(poly, fill=(rv, gv, bv, 255))
    p_ivy = os.path.join(TEX_DIR, "uf3_ivy_curtain_512.png")
    ivy_im.save(p_ivy, format="PNG", optimize=True, compress_level=9)
    paths["ivy_curtain"] = p_ivy

    # 5b. Dense Dark-Green Mugo Pine / Evergreen Shrub Alpha-MASK Card (512x512 RGBA PNG)
    mugo_im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    mdraw = ImageDraw.Draw(mugo_im)
    for _ in range(26):
        bx0 = rng.randint(130, 382)
        by0 = rng.randint(150, 390)
        bang = rng.uniform(0, math.tau)
        blen = rng.uniform(65, 165)
        mdraw.line(
            [(bx0, by0), (bx0 + math.cos(bang) * blen, by0 + math.sin(bang) * blen)],
            fill=(42, 32, 22, 255),
            width=rng.randint(3, 6),
        )
    for ti in range(520):
        rad_m = rng.triangular(0, 238, 128)
        ang_m = rng.uniform(0, math.tau)
        cx_m = 256.0 + math.cos(ang_m) * rad_m
        cy_m = 262.0 + math.sin(ang_m) * rad_m * 0.94
        depth_m = ti / 520.0
        g_m = int(34 + depth_m * 52 + rng.randint(-8, 10))
        r_m = int(g_m * rng.uniform(0.36, 0.50))
        b_m = int(g_m * rng.uniform(0.30, 0.44))
        col_m = (max(10, min(120, r_m)), max(20, min(145, g_m)), max(10, min(95, b_m)), 255)
        base_a = ang_m + rng.uniform(-0.8, 0.8)
        for ni in range(5):
            na = base_a + (ni - 2) * rng.uniform(0.22, 0.36)
            nl = rng.uniform(18.0, 36.0)
            nw = rng.uniform(3.2, 5.4)
            ca, sa = math.cos(na), math.sin(na)
            px, py = -sa, ca
            pts_n = [
                (cx_m - ca * 4.0, cy_m - sa * 4.0),
                (cx_m + ca * nl * 0.45 + px * nw, cy_m + sa * nl * 0.45 + py * nw),
                (cx_m + ca * nl, cy_m + sa * nl),
                (cx_m + ca * nl * 0.45 - px * nw, cy_m + sa * nl * 0.45 - py * nw),
            ]
            mdraw.polygon(pts_n, fill=col_m)
    p_mugo = os.path.join(TEX_DIR, "uf3_mugo_shrub_512.png")
    mugo_im.save(p_mugo, format="PNG", optimize=True, compress_level=9)
    paths["mugo_shrub"] = p_mugo

    # 5b2. Warm Autumn Bronze-Red Shrub Alpha-MASK Card (for NE Altenritter Roundabout central mound, step_28_shot_1.png!)
    aut_im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    adraw = ImageDraw.Draw(aut_im)
    for _ in range(28):
        bx0 = rng.randint(125, 386)
        by0 = rng.randint(140, 395)
        bang = rng.uniform(0, math.tau)
        blen = rng.uniform(70, 170)
        adraw.line(
            [(bx0, by0), (bx0 + math.cos(bang) * blen, by0 + math.sin(bang) * blen)],
            fill=(62, 42, 30, 255),
            width=rng.randint(2, 5),
        )
    for ti in range(460):
        rad_a = rng.triangular(0, 236, 125)
        ang_a = rng.uniform(0, math.tau)
        cx_a = 256.0 + math.cos(ang_a) * rad_a
        cy_a = 258.0 + math.sin(ang_a) * rad_a * 0.94
        depth_a = ti / 460.0
        r_a = int(84 + depth_a * 88 + rng.randint(-14, 16))
        g_a = int(r_a * rng.uniform(0.46, 0.68))
        b_a = int(r_a * rng.uniform(0.24, 0.38))
        col_a = (max(30, min(215, r_a)), max(22, min(165, g_a)), max(14, min(105, b_a)), 255)
        la = ang_a + rng.uniform(-0.9, 0.9)
        L_a = rng.uniform(16.0, 32.0)
        w_a = L_a * rng.uniform(0.42, 0.62)
        ca, sa = math.cos(la), math.sin(la)
        px, py = -sa, ca
        pts_a = [
            (cx_a - ca * L_a * 0.45, cy_a - sa * L_a * 0.45),
            (cx_a + px * w_a, cy_a + py * w_a),
            (cx_a + ca * L_a * 0.55, cy_a + sa * L_a * 0.55),
            (cx_a - px * w_a, cy_a - py * w_a),
        ]
        adraw.polygon(pts_a, fill=col_a)
    p_aut = os.path.join(TEX_DIR, "uf3_autumn_shrub_512.png")
    aut_im.save(p_aut, format="PNG", optimize=True, compress_level=9)
    paths["autumn_shrub"] = p_aut

    # 5c. Weathered Dark-Warm Granite / Natural Stone Cobble Sett ("Kleinpflaster") PBR (512x512 diff + nor)
    pbr_dir = os.path.join(os.path.dirname(BASE_DIR), "pbr_lib")
    grain_src = Image.open(os.path.join(pbr_dir, "travertine_wall_diff.jpg")).convert("RGB").resize((N, N), Image.LANCZOS)
    grain_arr = np.asarray(grain_src, dtype=np.float32)
    grain_lum = (0.299 * grain_arr[:, :, 0] + 0.587 * grain_arr[:, :, 1] + 0.114 * grain_arr[:, :, 2])
    grain_delta = (grain_lum - float(grain_lum.mean())) * 0.55

    # 8 horizontal courses across V=[0..1] x ~7-8 staggered granite setts across U=[0..1]
    kp_im = Image.new("RGB", (N, N), (42, 40, 38))
    kp_h = np.ones((N, N), dtype=np.float32) * 0.10
    kd = ImageDraw.Draw(kp_im)
    n_rows_kp = 8
    row_h = N // n_rows_kp  # 64 px
    joint = 5
    for r_idx in range(n_rows_kp):
        y0 = r_idx * row_h
        y1 = y0 + row_h - 1
        stagger = (r_idx % 2) * 34 + rng.randint(-6, 6)
        x_cur = -stagger
        while x_cur < N:
            bw = rng.choice([62, 66, 70, 74, 64, 68])
            bx0 = max(0, x_cur + joint)
            bx1 = min(N - 1, x_cur + bw - joint)
            by0 = y0 + joint
            by1 = y1 - joint
            if bx1 > bx0 + 4 and by1 > by0 + 4:
                # Weathered dark-warm granite/natural stone setts with brown-grey mineral variation
                warm_v = rng.randint(-20, 22)
                tone_shift = rng.randint(-8, 8)
                cr = max(96, min(184, 142 + warm_v + tone_shift))
                cg = max(90, min(176, 132 + warm_v + int(tone_shift * 0.5)))
                cb = max(82, min(164, 118 + int(warm_v * 0.85) - tone_shift // 2))
                kd.rectangle([bx0, by0, bx1, by1], fill=(cr, cg, cb))
                # Subtle bevelled stone highlight on top/left & shadow on bottom/right
                kd.line([(bx0, by0), (bx1, by0)], fill=(min(204, cr + 18), min(196, cg + 16), min(184, cb + 14)), width=2)
                kd.line([(bx0, by1), (bx1, by1)], fill=(max(56, cr - 30), max(52, cg - 28), max(46, cb - 24)), width=2)
                kp_h[by0 + 2 : by1 - 1, bx0 + 2 : bx1 - 1] = 0.84 + rng.uniform(-0.08, 0.08)
                kp_h[by0 : by0 + 2, bx0 : bx1] = 0.50
                kp_h[by1 - 1 : by1 + 1, bx0 : bx1] = 0.46
                kp_h[by0 : by1, bx0 : bx0 + 2] = 0.48
                kp_h[by0 : by1, bx1 - 1 : bx1 + 1] = 0.46
            x_cur += bw

    kp_arr = np.asarray(kp_im, dtype=np.float32)
    is_stone = (kp_h > 0.42)[:, :, None]
    kp_arr = np.where(is_stone, kp_arr + grain_delta[:, :, None] + rng_np.normal(0.0, 4.2, (N, N, 3)), kp_arr + rng_np.normal(0.0, 4.2, (N, N, 3)))
    kp_h_noisy = np.clip(kp_h + grain_delta * 0.0028, 0.0, 1.0).astype(np.float32)
    p_cbd = os.path.join(TEX_DIR, "uf3_cobble_granite_diff.jpg")
    p_cbn = os.path.join(TEX_DIR, "uf3_cobble_granite_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(kp_arr, 18, 244).astype(np.uint8)), p_cbd, 88)
    _save_jpeg(_height_to_normal(kp_h_noisy, strength=3.6), p_cbn, 86)
    paths["cobble_granite_diff"] = p_cbd
    paths["cobble_granite_nor"] = p_cbn

    # 5d. Sleek Light-Green Tinted & Louvered Structural Curtain-Wall Glazing (512x512 diff + nor)
    # Matches GenoHotel SW 2-story glass pavilion in sunlit step_58_shot_1.png:
    # light-green / aqua-mint solar-control glass with crisp silver venetian sun-shading louvers,
    # bright sky reflection in upper zone, and sunlit conference interior + green lawn reflection below!
    cg_arr = np.zeros((N, N, 3), dtype=np.float32)
    yy_g, xx_g = np.mgrid[0:N, 0:N]
    v_norm = 1.0 - (yy_g / float(N))
    u_norm = xx_g / float(N)
    sky_sheen = np.clip((v_norm - 0.30) * 1.35, 0.0, 1.0) ** 1.15
    diag_sheen = 0.5 + 0.5 * np.sin((u_norm * 1.35 + v_norm * 0.95) * math.pi * 2.0)
    cg_arr[:, :, 0] = 54.0 + 90.0 * sky_sheen + 18.0 * diag_sheen
    cg_arr[:, :, 1] = 94.0 + 88.0 * sky_sheen + 24.0 * diag_sheen
    cg_arr[:, :, 2] = 84.0 + 92.0 * sky_sheen + 22.0 * diag_sheen
    cg_im = Image.fromarray(np.clip(cg_arr + rng_np.normal(0.0, 1.6, (N, N, 3)), 24, 232).astype(np.uint8))
    cd = ImageDraw.Draw(cg_im)
    # Horizontal silver-white exterior/interior sun-shading louver slats in upper 58% of pane (1:1 step_58_shot_1.png!)
    for ly in range(20, 296, 13):
        cd.line([(16, ly), (N - 17, ly)], fill=(176, 196, 190), width=3)
        cd.line([(16, ly + 3), (N - 17, ly + 3)], fill=(86, 118, 108), width=2)
    # Bright interior conference ceiling & white structural column silhouettes
    cd.rectangle([24, 34, N - 25, 56], fill=(186, 206, 198))
    cd.rectangle([72, 56, 104, 420], fill=(154, 178, 168))
    cd.rectangle([394, 56, 426, 420], fill=(148, 172, 162))
    # Fresh green tree/lawn reflection & bright conference room tables/chairs in lower 42%
    cd.polygon([(16, 326), (145, 294), (290, 314), (420, 288), (N - 17, 312), (N - 17, 456), (16, 456)], fill=(64, 122, 76))
    cd.rectangle([116, 366, 244, 388], fill=(172, 188, 168))
    cd.rectangle([278, 362, 388, 384], fill=(166, 184, 164))
    cd.rectangle([16, 456, N - 17, N - 16], fill=(52, 82, 64))
    # Crisp silver aluminum glazing frame + slim dark EPDM gasket around perimeter
    cd.rectangle([0, 0, N - 1, N - 1], outline=(58, 64, 66), width=10)
    cd.rectangle([10, 10, N - 11, N - 11], outline=(168, 176, 174), width=5)
    h_cg = 0.5 + 0.05 * np.sin(math.pi * u_norm) * np.sin(math.pi * v_norm)
    p_cgd = os.path.join(TEX_DIR, "uf3_curtain_glass_green.jpg")
    p_cgn = os.path.join(TEX_DIR, "uf3_curtain_glass_nor.jpg")
    _save_jpeg(cg_im, p_cgd, 88)
    _save_jpeg(_height_to_normal(h_cg.astype(np.float32), strength=0.40), p_cgn, 86)
    paths["curtain_glass_diff"] = p_cgd
    paths["curtain_glass_nor"] = p_cgn

    # 6. Sports Surfaces & Architectural Specialties (Turf, Tartan, Clay, Solar PV, Garage, Door)
    t_arr = np.zeros((N, N, 3), dtype=np.float32)
    yy_n, xx_n = np.mgrid[0:N, 0:N]
    stripe = ((yy_n // 32) % 2 == 0).astype(np.float32)
    nt = rng_np.normal(0.0, 6.5, (N, N))
    t_arr[:, :, 0] = 54.0 + stripe * 15.0 + nt * 0.65
    t_arr[:, :, 1] = 116.0 + stripe * 20.0 + nt * 1.05
    t_arr[:, :, 2] = 38.0 + stripe * 8.0 + nt * 0.45
    p_turf = os.path.join(TEX_DIR, "uf3_turf_pitch.jpg")
    _save_jpeg(Image.fromarray(np.clip(t_arr, 24, 180).astype(np.uint8)), p_turf, 84)
    paths["turf_pitch"] = p_turf

    im = Image.new("RGB", (N, N), (164, 62, 46))
    tr_arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 5.8, (N, N, 3))
    im = Image.fromarray(np.clip(tr_arr, 92, 212).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for lx in range(0, N, 64):
        w_ln = 5 if lx == 0 else 3
        d.rectangle([lx, 0, lx + w_ln, N - 1], fill=(242, 240, 234))
    d.rectangle([N - 5, 0, N - 1, N - 1], fill=(242, 240, 234))
    p_tartan = os.path.join(TEX_DIR, "uf3_tartan_track.jpg")
    _save_jpeg(im, p_tartan, 86)
    paths["tartan_track"] = p_tartan

    c2 = np.zeros((256, 256, 3), dtype=np.float32)
    n2 = rng_np.normal(0.0, 7.5, (256, 256))
    c2[:, :, 0] = 178.0 + n2
    c2[:, :, 1] = 92.0 + n2 * 0.65
    c2[:, :, 2] = 60.0 + n2 * 0.45
    p_clay = os.path.join(TEX_DIR, "uf3_clay_court.jpg")
    _save_jpeg(Image.fromarray(np.clip(c2, 40, 225).astype(np.uint8)), p_clay, 84)
    paths["clay_court"] = p_clay

    im = Image.new("RGB", (256, 256), (22, 32, 54))
    d = ImageDraw.Draw(im)
    for r in range(4):
        for c in range(8):
            x0, y0 = c * 32 + 2, r * 64 + 2
            x1, y1 = (c + 1) * 32 - 2, (r + 1) * 64 - 2
            v = rng.randint(-5, 6)
            d.rectangle([x0, y0, x1, y1], fill=(24 + v, 38 + v, 68 + v), outline=(188, 194, 204), width=2)
            d.line([(x0 + 14, y0), (x0 + 14, y1)], fill=(128, 140, 158), width=1)
    p_pv = os.path.join(TEX_DIR, "uf3_solar_pv.jpg")
    _save_jpeg(im, p_pv, 86)
    paths["solar_pv"] = p_pv

    im = Image.new("RGB", (N, N), (186, 184, 178))
    h_g = np.ones((N, N), dtype=np.float32) * 0.65
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, N - 1, N - 1], outline=(54, 56, 60), width=14)
    for py in range(18, N - 16, 16):
        d.rectangle([16, py, N - 17, py + 11], fill=(196, 194, 188))
        d.line([(16, py + 12), (N - 17, py + 12)], fill=(134, 134, 130), width=2)
        d.line([(16, py + 14), (N - 17, py + 14)], fill=(214, 212, 206), width=1)
        h_g[py + 11 : py + 14, 16 : N - 16] = 0.22
    for sy in (132, 256, 380):
        d.rectangle([16, sy - 2, N - 17, sy + 2], fill=(92, 94, 98))
        h_g[sy - 2 : sy + 3, 16 : N - 16] = 0.10
    d.rectangle([14, N - 24, N - 15, N - 10], fill=(38, 40, 42))
    d.rectangle([238, 326, 274, 376], fill=(56, 58, 62), outline=(112, 114, 118), width=2)
    d.rectangle([244, 344, 294, 354], fill=(32, 34, 38))
    g_arr = np.asarray(im, dtype=np.float32) + rng_np.normal(0.0, 2.0, (N, N, 3))
    p_gd = os.path.join(TEX_DIR, "uf3_garage_door_diff.jpg")
    p_gn = os.path.join(TEX_DIR, "uf3_garage_door_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(g_arr, 24, 232).astype(np.uint8)), p_gd, 86)
    _save_jpeg(_height_to_normal(h_g, strength=2.4), p_gn, 84)
    paths["garage_diff"] = p_gd
    paths["garage_nor"] = p_gn

    im = Image.new("RGB", (256, 512), (56, 48, 44))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 255, 511], outline=(232, 230, 224), width=14)
    d.rectangle([18, 18, 237, 493], fill=(72, 56, 46), outline=(40, 32, 26), width=4)
    d.rectangle([52, 56, 204, 238], fill=(164, 180, 194), outline=(48, 40, 34), width=6)
    d.rectangle([52, 274, 204, 456], fill=(62, 48, 40), outline=(42, 34, 28), width=4)
    d.rectangle([188, 250, 222, 266], fill=(198, 200, 204))
    p_ed = os.path.join(TEX_DIR, "uf3_entrance_door.jpg")
    _save_jpeg(im, p_ed, 85)
    paths["entrance_door"] = p_ed

    # 7. Crisp 1024x1024 UF-3 Architectural & StVO Signage Atlas (compact PNG)
    im = Image.new("RGB", (1024, 1024), (218, 220, 222))
    d = ImageDraw.Draw(im)

    d.rectangle([0, 0, 255, 255], fill=(228, 230, 232))
    # Z215 Roundabout blue disk
    d.ellipse([6, 6, 122, 122], fill=(248, 248, 246))
    d.ellipse([11, 11, 117, 117], fill=(16, 78, 174))
    d.ellipse([30, 30, 98, 98], outline=(250, 250, 250), width=10)
    for ang_deg in (30, 150, 270):
        ar = math.radians(ang_deg)
        gx = 64 + 34 * math.cos(ar)
        gy = 64 + 34 * math.sin(ar)
        d.ellipse([gx - 8, gy - 8, gx + 8, gy + 8], fill=(16, 78, 174))
        a_tip = math.radians(ang_deg - 24)
        tx, ty = 64 + 34 * math.cos(a_tip), 64 + 34 * math.sin(a_tip)
        a_b = math.radians(ang_deg + 8)
        bx1, by1 = 64 + 23 * math.cos(a_b), 64 + 23 * math.sin(a_b)
        bx2, by2 = 64 + 45 * math.cos(a_b), 64 + 45 * math.sin(a_b)
        d.polygon([(tx, ty), (bx1, by1), (bx2, by2)], fill=(250, 250, 250))

    # Z625 Richtungsleitplatte / Roundabout Chevron
    d.rectangle([132, 6, 252, 122], fill=(248, 248, 246), outline=(32, 34, 38), width=3)
    d.polygon([(140, 10), (186, 10), (222, 64), (186, 118), (140, 118), (176, 64)], fill=(214, 26, 26))
    d.polygon([(204, 10), (246, 10), (246, 38), (226, 10)], fill=(214, 26, 26))
    d.polygon([(204, 118), (246, 118), (246, 90), (226, 118)], fill=(214, 26, 26))

    # Parkstadion directional fingerpost
    d.rectangle([8, 140, 248, 244], fill=(248, 248, 246), outline=(22, 92, 46), width=6)
    d.rectangle([16, 148, 240, 184], fill=(22, 104, 50))
    _draw_centered(d, (18, 148, 238, 184), "Parkstadion", _load_font(22), (248, 248, 246))
    _draw_centered(d, (18, 190, 238, 236), "P  Stadion ->", _load_font(24), (24, 28, 32))

    # GenoHotel Baunatal authentic interlocking icon + typography on pure bright-white panel (1:1 step_58_shot_1.png!)
    d.rectangle([256, 0, 767, 255], fill=(249, 250, 248))
    d.rectangle([395, 22, 488, 96], outline=(34, 42, 54), width=11)
    d.rectangle([438, 52, 526, 114], fill=(249, 250, 248))
    d.rectangle([446, 46, 532, 114], outline=(34, 42, 54), width=11)
    _draw_centered(d, (270, 122, 754, 192), "GenoHotel", _load_font(56), (30, 34, 42))
    _draw_centered(d, (270, 192, 754, 242), "BAUNATAL", _load_font(30), (68, 76, 88))

    d.rectangle([768, 0, 1023, 255], fill=(246, 246, 244), outline=(36, 38, 42), width=8)
    _draw_centered(d, (776, 64, 1016, 192), "Jugendzentrum", _load_font(31), (22, 24, 28))

    # Row 1: Parkstadion Baunatal & SGT Baunatal Tennishalle
    d.rectangle([0, 256, 511, 511], fill=(238, 238, 236), outline=(188, 52, 32), width=12)
    _draw_centered(d, (16, 276, 496, 394), "PARKSTADION", _load_font(62), (186, 46, 28))
    _draw_centered(d, (16, 394, 496, 490), "BAUNATAL", _load_font(48), (38, 42, 48))

    d.rectangle([512, 256, 1023, 511], fill=(124, 40, 34), outline=(242, 240, 236), width=10)
    _draw_centered(d, (528, 282, 1008, 396), "SGT BAUNATAL", _load_font(56), (248, 246, 242))
    _draw_centered(d, (528, 396, 1008, 486), "TENNISHALLE", _load_font(42), (242, 206, 132))

    # Row 2: Crisp German StVO signs (Bus H, Z283, Z222, Z205)
    d.rectangle([0, 512, 255, 767], fill=(244, 198, 24))
    d.ellipse([20, 532, 236, 748], fill=(244, 198, 24), outline=(16, 114, 46), width=18)
    _draw_centered(d, (20, 532, 236, 748), "H", _load_font(148), (16, 114, 46))

    d.rectangle([256, 512, 511, 767], fill=(228, 230, 232))
    d.ellipse([272, 528, 496, 752], fill=(214, 26, 26))
    d.ellipse([306, 562, 462, 718], fill=(16, 78, 174))
    d.line([(312, 568), (456, 712)], fill=(214, 26, 26), width=24)
    d.line([(456, 568), (312, 712)], fill=(214, 26, 26), width=24)

    d.rectangle([512, 512, 767, 767], fill=(228, 230, 232))
    d.ellipse([528, 528, 752, 752], fill=(246, 246, 246))
    d.ellipse([538, 538, 742, 742], fill=(16, 78, 174))
    d.line([(584, 584), (696, 696)], fill=(250, 250, 250), width=26)
    d.polygon([(714, 714), (640, 706), (706, 640)], fill=(250, 250, 250))

    # Z205 Yield inverted triangle on a clean silver galvanized metal backing plate (crisp inset margins, no clipped borders!)
    d.rectangle([768, 512, 1023, 767], fill=(206, 210, 213))
    d.rectangle([770, 514, 1021, 765], outline=(122, 128, 134), width=5)
    d.rectangle([776, 520, 1015, 759], outline=(232, 234, 235), width=2)
    # Inset downward-pointing equilateral yield triangle with crisp red border & white field
    d.polygon([(796, 544), (996, 544), (896, 722)], fill=(214, 26, 26))
    d.polygon([(826, 568), (966, 568), (896, 688)], fill=(249, 249, 247))

    # Row 3: speed_60, speed_30, caution_road, street plates & Zusatzzeichen
    d.rectangle([0, 768, 255, 1023], fill=(228, 230, 232))
    d.ellipse([12, 780, 244, 1012], fill=(214, 26, 26))
    d.ellipse([44, 812, 212, 980], fill=(248, 248, 246))
    _draw_centered(d, (44, 812, 212, 980), "60", _load_font(108), (18, 18, 20))

    d.rectangle([256, 768, 511, 1023], fill=(228, 230, 232))
    d.ellipse([266, 780, 498, 1012], fill=(214, 26, 26))
    d.ellipse([298, 812, 466, 980], fill=(248, 248, 246))
    _draw_centered(d, (292, 812, 472, 980), "30", _load_font(112), (18, 18, 20))

    d.rectangle([512, 768, 767, 1023], fill=(228, 230, 232))
    d.polygon([(640, 780), (748, 944), (532, 944)], fill=(214, 26, 26))
    d.polygon([(640, 818), (714, 926), (566, 926)], fill=(248, 248, 246))
    _draw_centered(d, (600, 834, 680, 924), "!", _load_font(78), (18, 18, 20))
    d.rectangle([540, 952, 740, 1014], fill=(248, 248, 246), outline=(22, 22, 24), width=4)
    _draw_centered(d, (544, 956, 736, 1010), "Strassenschaeden", _load_font(19), (18, 18, 20))

    d.rectangle([776, 776, 1016, 848], fill=(248, 248, 246), outline=(36, 40, 46), width=4)
    _draw_centered(d, (780, 780, 1012, 844), "Bahnhofstrasse", _load_font(26), (18, 18, 20))
    d.rectangle([776, 858, 1016, 930], fill=(248, 248, 246), outline=(20, 20, 22), width=5)
    _draw_centered(d, (780, 862, 1012, 926), "Friedrich-Ebert-Allee", _load_font(20), (18, 18, 20))
    d.rectangle([776, 940, 1016, 1012], fill=(248, 248, 246), outline=(20, 20, 22), width=5)
    _draw_centered(d, (780, 944, 1012, 976), "auch auf dem", _load_font(18), (18, 18, 20))
    _draw_centered(d, (780, 976, 1012, 1008), "Seitenstreifen", _load_font(18), (18, 18, 20))

    p_sign = os.path.join(TEX_DIR, "uf3_signage_atlas.png")
    im.save(p_sign, format="PNG", optimize=True, compress_level=9)
    paths["signage"] = p_sign

    print(f"Generated {len(paths)} UF-3 baseline PBR & signage textures in {TEX_DIR}.")
    return paths


if __name__ == "__main__":
    generate_uf3_textures()
