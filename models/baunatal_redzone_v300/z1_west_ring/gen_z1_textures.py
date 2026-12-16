#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photorealistic PBR texture & German signage atlas generator for Baunatal Red-Zone Z1
(bz_west_ring_parkstadion).
All opaque textures are strictly baseline JPEG (progressive=False, 0 SOF2);
signage atlas is compact baseline PNG (0 WebP, 0 Cyrillic).
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 1024x1024 signage atlas UVs (OpenGL/glTF v=0 bottom, v=1 top)
Z1_SIGN_UVS = {
    # Top row (y=0..256 -> v=0.75..1.00)
    "eks_pylon":      (0.010, 0.760, 0.240, 0.990),
    "genohotel_logo": (0.260, 0.760, 0.740, 0.990),
    "jugendzentrum":  (0.760, 0.760, 0.990, 0.990),
    # Second row (y=256..512 -> v=0.50..0.75)
    "parkstadion_bn": (0.010, 0.510, 0.490, 0.740),
    "sgt_tennis":     (0.510, 0.510, 0.990, 0.740),
    # Third row (y=512..768 -> v=0.25..0.50): 4 crisp German StVO signs
    "bus_h":          (0.015, 0.265, 0.235, 0.485),
    "z283_nostop":    (0.265, 0.265, 0.485, 0.485),
    "z222_right":     (0.515, 0.265, 0.735, 0.485),
    "z205_yield":     (0.765, 0.265, 0.985, 0.485),
    # Fourth row (y=768..1024 -> v=0.00..0.25): speed 60, speed 30, caution, street plates
    "speed_60":       (0.015, 0.015, 0.235, 0.235),
    "speed_30":       (0.265, 0.015, 0.485, 0.235),
    "caution_road":   (0.515, 0.015, 0.735, 0.235),
    "st_bahnhof":     (0.760, 0.135, 0.990, 0.238),
    "st_fea":         (0.760, 0.012, 0.990, 0.115),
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


def generate_z1_textures():
    paths = {}
    rng_np = np.random.default_rng(202613)
    rng = random.Random(202613)

    # 1. Neutral mineral stucco (Reibeputz) — tinted via Blender materials!
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]
    grain = (
        rng_np.normal(0.0, 5.0, (N, N))
        + 3.8 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 2.8 * np.sin((xx + yy * 0.7) * 2 * math.pi / 64.0)
    )
    arr = np.zeros((N, N, 3), dtype=np.float32)
    arr[:, :, 0] = 232.0 + grain
    arr[:, :, 1] = 230.0 + grain * 0.98
    arr[:, :, 2] = 224.0 + grain * 0.95
    p = os.path.join(TEX_DIR, "z1_stucco_base.jpg")
    _save_jpeg(Image.fromarray(np.clip(arr, 185, 252).astype(np.uint8)), p, 84)
    paths["stucco_base"] = p

    # 2. Warm Red Klinker Brick (Parkstadion South Gatehouse, Jugendzentrum, Glatzer plinths)
    im = Image.new("RGB", (512, 512), (168, 162, 154))
    d = ImageDraw.Draw(im)
    bw, bh = 64, 24
    for r in range(512 // bh + 1):
        off = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw + 2):
            x, y = c * bw + off, r * bh
            vr = rng.randint(-16, 16)
            vg = rng.randint(-10, 10)
            vb = rng.randint(-8, 8)
            if rng.random() < 0.14:
                col = (max(75, 104 + vr), max(45, 58 + vg), max(38, 48 + vb))
            else:
                col = (max(115, min(182, 148 + vr)), max(56, min(102, 74 + vg)), max(44, min(82, 58 + vb)))
            d.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], fill=col)
            d.line([(x + 3, y + 2), (x + bw - 4, y + 2)], fill=(min(255, col[0] + 12), min(255, col[1] + 9), min(255, col[2] + 7)), width=1)
    b_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.8, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_red_brick.jpg")
    _save_jpeg(Image.fromarray(np.clip(b_arr, 26, 232).astype(np.uint8)), p, 85)
    paths["red_brick"] = p

    # 3. Dark-Brown / Anthracite Concrete Roof Tiles (Glatzer Str & FEA #27/#20)
    im = Image.new("RGB", (512, 512), (48, 44, 42))
    d = ImageDraw.Draw(im)
    tw, th = 32, 40
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-7, 8)
            v = max(44, min(88, 64 + j))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(v + 4, v, v - 3))
            d.rectangle([x + 3, y + 1, x + 12, y + th - 4], fill=(v + 13, v + 8, v + 4))
            d.rectangle([x + tw - 5, y + 1, x + tw - 1, y + th - 1], fill=(max(22, v - 16), max(20, v - 17), max(18, v - 18)))
            d.rectangle([x, y + th - 4, x + tw - 1, y + th - 1], fill=(max(18, v - 22), max(16, v - 22), max(15, v - 22)))
    s_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.5, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_roof_dark_tile.jpg")
    _save_jpeg(Image.fromarray(np.clip(s_arr, 16, 130).astype(np.uint8)), p, 84)
    paths["roof_dark"] = p

    # 4. Warm Terracotta Clay Roof Tiles
    im = Image.new("RGB", (512, 512), (118, 52, 36))
    d = ImageDraw.Draw(im)
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-12, 12)
            br = max(112, min(186, 154 + j))
            bg = max(48, min(94, 70 + j // 2))
            bb = max(34, min(70, 50 + j // 2))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(br, bg, bb))
            d.rectangle([x + 3, y + 1, x + 12, y + th - 4], fill=(min(210, br + 15), min(115, bg + 9), min(88, bb + 7)))
            d.rectangle([x + tw - 5, y + 1, x + tw - 1, y + th - 1], fill=(max(55, br - 30), max(25, bg - 18), max(18, bb - 14)))
            d.rectangle([x, y + th - 4, x + tw - 1, y + th - 1], fill=(max(48, br - 42), max(20, bg - 22), max(15, bb - 16)))
    c_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.2, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_roof_clay_red.jpg")
    _save_jpeg(Image.fromarray(np.clip(c_arr, 24, 224).astype(np.uint8)), p, 84)
    paths["roof_clay"] = p

    # 5. SGT Tennis Hall Reddish-Brown Ribbed Metal Roof (step_33.png!)
    im = Image.new("RGB", (512, 512), (146, 68, 56))
    d = ImageDraw.Draw(im)
    for rx in range(0, 512, 16):
        v = rng.randint(-5, 5)
        d.rectangle([rx, 0, rx + 11, 511], fill=(152 + v, 72 + v // 2, 60 + v // 2))
        d.rectangle([rx + 12, 0, rx + 13, 511], fill=(178 + v, 98 + v // 2, 84 + v // 2))
        d.rectangle([rx + 14, 0, rx + 15, 511], fill=(96 + v, 42 + v // 2, 34 + v // 2))
    r_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.5, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_sgt_ribbed_roof.jpg")
    _save_jpeg(Image.fromarray(np.clip(r_arr, 30, 225).astype(np.uint8)), p, 85)
    paths["sgt_roof"] = p

    # 6. Terracotta / Rust-Red Wood Siding (FEA #20 rowhouses step_93_shot_3.png! Also tinted dark-brown for wood gables)
    im = Image.new("RGB", (512, 512), (142, 62, 42))
    d = ImageDraw.Draw(im)
    for by in range(0, 512, 24):
        v = rng.randint(-8, 8)
        d.rectangle([0, by, 511, by + 20], fill=(154 + v, 68 + v // 2, 46 + v // 2))
        d.rectangle([0, by + 21, 511, by + 23], fill=(92, 38, 26))
    w_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.0, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_red_wood_siding.jpg")
    _save_jpeg(Image.fromarray(np.clip(w_arr, 28, 215).astype(np.uint8)), p, 84)
    paths["red_wood"] = p

    # 7. Two-Tier Noise Barrier Wall Texture (step_68_shot_2.png: top timber slats, bottom ribbed grey concrete!)
    im = Image.new("RGB", (512, 512), (156, 154, 146))
    d = ImageDraw.Draw(im)
    # Top half (y=0..235 -> v=0.54..1.0): weathered brown vertical timber slats with top rail
    d.rectangle([0, 0, 511, 22], fill=(84, 62, 46))
    for tx in range(0, 512, 16):
        v = rng.randint(-10, 10)
        d.rectangle([tx, 22, tx + 13, 232], fill=(102 + v, 76 + v // 2, 54 + v // 2))
        d.rectangle([tx + 14, 22, tx + 15, 232], fill=(56, 40, 30))
    d.rectangle([0, 230, 511, 248], fill=(132, 130, 122))
    # Bottom half (y=248..511 -> v=0.0..0.52): vertical ribbed precast concrete
    for cx in range(0, 512, 12):
        v = rng.randint(-6, 6)
        d.rectangle([cx, 248, cx + 8, 511], fill=(166 + v, 164 + v, 154 + v))
        d.rectangle([cx + 9, 248, cx + 11, 511], fill=(122 + v, 120 + v, 112 + v))
    nw_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.0, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_noise_wall.jpg")
    _save_jpeg(Image.fromarray(np.clip(nw_arr, 26, 220).astype(np.uint8)), p, 85)
    paths["noise_wall"] = p

    # 8. Dry-Laid Warm Grey-Tan Retaining Stone Wall (NW & NE Roundabouts step_21/28/33!)
    im = Image.new("RGB", (512, 512), (108, 100, 90))
    d = ImageDraw.Draw(im)
    bh_s = 32
    for r in range(512 // bh_s + 1):
        y = r * bh_s
        x = -(rng.randint(0, 40))
        while x < 512:
            w_s = rng.randint(56, 118)
            v = rng.randint(-16, 16)
            warm = rng.randint(-6, 10)
            col = (max(104, min(194, 156 + v + warm)), max(96, min(182, 146 + v + warm // 2)), max(84, min(168, 130 + v)))
            d.rectangle([x + 2, y + 2, x + w_s - 3, y + bh_s - 3], fill=col)
            d.line([(x + 3, y + 2), (x + w_s - 4, y + 2)], fill=(min(230, col[0] + 18), min(220, col[1] + 16), min(210, col[2] + 14)), width=2)
            x += w_s
    st_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 5.0, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_stone_wall.jpg")
    _save_jpeg(Image.fromarray(np.clip(st_arr, 42, 232).astype(np.uint8)), p, 85)
    paths["stone_wall"] = p

    # 9. Dark Basalt Cobblestone Apron & Splitter Island Pavers (step_21/28!)
    im = Image.new("RGB", (512, 512), (62, 62, 60))
    d = ImageDraw.Draw(im)
    cw, ch = 24, 18
    for r in range(512 // ch + 1):
        off = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // cw + 2):
            x, y = c * cw + off, r * ch
            v = rng.randint(-18, 18)
            col = (max(68, min(148, 106 + v)), max(68, min(146, 104 + v)), max(66, min(144, 100 + v)))
            d.rectangle([x + 2, y + 2, x + cw - 3, y + ch - 3], fill=col)
    cb_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.0, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_cobble_apron.jpg")
    _save_jpeg(Image.fromarray(np.clip(cb_arr, 34, 188).astype(np.uint8)), p, 84)
    paths["cobble_apron"] = p

    # 10. Interlocking Concrete Courtyard & Forecourt Pavers (Verbundpflaster)
    im = Image.new("RGB", (512, 512), (98, 96, 92))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x, y = c * pw + off, r * ph
            v = rng.randint(-11, 11)
            warm = rng.randint(-4, 5)
            col = (max(112, min(176, 144 + v + warm)), max(110, min(172, 142 + v)), max(106, min(168, 136 + v - warm // 2)))
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    pv_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.0, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_pavers_courtyard.jpg")
    _save_jpeg(Image.fromarray(np.clip(pv_arr, 60, 210).astype(np.uint8)), p, 84)
    paths["pavers"] = p

    # 11. Parking Lot Asphalt
    a_noise = rng_np.normal(0.0, 7.2, (512, 512)) + 3.8 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 96.0)
    a_arr = np.zeros((512, 512, 3), dtype=np.float32)
    a_arr[:, :, 0] = 72.0 + a_noise
    a_arr[:, :, 1] = 73.0 + a_noise
    a_arr[:, :, 2] = 76.0 + a_noise
    p = os.path.join(TEX_DIR, "z1_asphalt_parking.jpg")
    _save_jpeg(Image.fromarray(np.clip(a_arr, 42, 118).astype(np.uint8)), p, 83)
    paths["asphalt"] = p

    # 12. Stadium Football Pitch Mowed Turf (alternating mowing stripes!)
    t_arr = np.zeros((512, 512, 3), dtype=np.float32)
    stripe = ((yy // 32) % 2 == 0).astype(np.float32)
    noise_t = rng_np.normal(0.0, 6.0, (512, 512))
    t_arr[:, :, 0] = 56.0 + stripe * 14.0 + noise_t * 0.65
    t_arr[:, :, 1] = 118.0 + stripe * 18.0 + noise_t * 1.05
    t_arr[:, :, 2] = 40.0 + stripe * 8.0 + noise_t * 0.45
    p = os.path.join(TEX_DIR, "z1_turf_pitch.jpg")
    _save_jpeg(Image.fromarray(np.clip(t_arr, 26, 175).astype(np.uint8)), p, 84)
    paths["turf_pitch"] = p

    # 13. Parkstadion 400m Red Tartan Track (brick-red rubber + white lane lines)
    im = Image.new("RGB", (512, 512), (154, 62, 48))
    tr_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 6.5, (512, 512, 3))
    im = Image.fromarray(np.clip(tr_arr, 90, 200).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for lx in range(0, 512, 64):
        d.rectangle([lx, 0, lx + 3, 511], fill=(238, 236, 230))
    p = os.path.join(TEX_DIR, "z1_tartan_track.jpg")
    _save_jpeg(im, p, 85)
    paths["tartan_track"] = p

    # 14. Outdoor Red Clay Tennis Court Surface
    c2 = np.zeros((256, 256, 3), dtype=np.float32)
    n2 = rng_np.normal(0.0, 7.5, (256, 256))
    c2[:, :, 0] = 178.0 + n2
    c2[:, :, 1] = 94.0 + n2 * 0.65
    c2[:, :, 2] = 62.0 + n2 * 0.45
    p = os.path.join(TEX_DIR, "z1_clay_court.jpg")
    _save_jpeg(Image.fromarray(np.clip(c2, 40, 225).astype(np.uint8)), p, 84)
    paths["clay_court"] = p

    # 15. Dense Clipped Hedge & Noise-Wall Ivy Foliage (low hedges/ivy only, 0 trees!)
    im = Image.new("RGB", (256, 256), (34, 64, 26))
    d = ImageDraw.Draw(im)
    for _ in range(3000):
        lx, ly = rng.randint(0, 255), rng.randint(0, 255)
        rx, ry = rng.randint(3, 8), rng.randint(2, 6)
        gv = rng.randint(56, 122)
        rv = int(gv * rng.uniform(0.46, 0.66))
        bv = int(gv * rng.uniform(0.28, 0.44))
        d.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(rv, gv, bv))
    p = os.path.join(TEX_DIR, "z1_hedge_ivy.jpg")
    _save_jpeg(im, p, 84)
    paths["hedge_ivy"] = p

    # 16. Rooftop Solar PV Panel Array (EKS roofs step_13_shot_1.png!)
    im = Image.new("RGB", (256, 256), (26, 34, 52))
    d = ImageDraw.Draw(im)
    for r in range(4):
        for c in range(8):
            x0, y0 = c * 32 + 2, r * 64 + 2
            x1, y1 = (c + 1) * 32 - 2, (r + 1) * 64 - 2
            v = rng.randint(-5, 6)
            d.rectangle([x0, y0, x1, y1], fill=(28 + v, 40 + v, 68 + v), outline=(170, 178, 188), width=1)
            d.line([(x0 + 14, y0), (x0 + 14, y1)], fill=(120, 130, 145), width=1)
    p = os.path.join(TEX_DIR, "z1_solar_pv.jpg")
    _save_jpeg(im, p, 85)
    paths["solar_pv"] = p

    # 17. Opaque Matte Ribbed-Steel Garage Door (GarageDoorSteelDE, 0 emissive!)
    im = Image.new("RGB", (512, 512), (186, 184, 178))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 511, 511], outline=(58, 60, 64), width=14)
    for py in range(18, 496, 16):
        d.rectangle([16, py, 495, py + 11], fill=(196, 194, 188))
        d.line([(16, py + 12), (495, py + 12)], fill=(138, 138, 134), width=2)
        d.line([(16, py + 14), (495, py + 14)], fill=(212, 210, 205), width=1)
    for sy in (132, 256, 380):
        d.rectangle([16, sy - 2, 495, sy + 2], fill=(96, 98, 102))
    d.rectangle([14, 488, 497, 502], fill=(42, 44, 46))
    d.rectangle([238, 326, 274, 376], fill=(56, 58, 62), outline=(112, 114, 118), width=2)
    d.rectangle([244, 344, 294, 354], fill=(32, 34, 38))
    d.ellipse([251, 333, 261, 343], fill=(158, 160, 164))
    g_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.0, (512, 512, 3))
    p = os.path.join(TEX_DIR, "z1_garage_door_steel.jpg")
    _save_jpeg(Image.fromarray(np.clip(g_arr, 24, 232).astype(np.uint8)), p, 86)
    paths["garage_door"] = p

    # 18. German Residential Entrance Door (EntranceDoorWoodDE, 0 emissive!)
    im = Image.new("RGB", (256, 512), (56, 48, 44))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 255, 511], outline=(232, 230, 224), width=14)
    d.rectangle([18, 18, 237, 493], fill=(74, 58, 48), outline=(42, 34, 28), width=4)
    d.rectangle([52, 56, 204, 238], fill=(172, 186, 198), outline=(48, 40, 34), width=6)
    d.rectangle([52, 274, 204, 456], fill=(64, 50, 42), outline=(44, 36, 30), width=4)
    d.rectangle([188, 250, 222, 266], fill=(196, 198, 202))
    p = os.path.join(TEX_DIR, "z1_entrance_door.jpg")
    _save_jpeg(im, p, 85)
    paths["entrance_door"] = p

    # 19. Crisp Z1 Architectural & StVO Signage Atlas (1024x1024 compact PNG, 0 Cyrillic!)
    im = Image.new("RGB", (1024, 1024), (210, 212, 214))
    d = ImageDraw.Draw(im)

    # Row 0 (y=0..256): EKS Pylon, GenoHotel Logo, Jugendzentrum Sign
    # EKS silver brushed pylon header
    d.rectangle([0, 0, 255, 255], fill=(154, 160, 166))
    for py in range(0, 256, 6):
        d.line([(0, py), (255, py)], fill=(144, 150, 156), width=1)
    _draw_centered(d, (12, 24, 244, 130), "EKS", _load_font(86), (242, 244, 246))
    _draw_centered(d, (12, 145, 244, 210), "ERICH-KAESTNER-SCHULE", _load_font(16), (225, 228, 232))

    # GenoHotel Baunatal crisp logo fascia (step_58_shot_1.png!)
    d.rectangle([256, 0, 767, 255], fill=(244, 245, 243))
    d.rectangle([280, 32, 360, 112], outline=(28, 54, 108), width=12)
    d.rectangle([320, 68, 386, 112], fill=(244, 245, 243))
    d.rectangle([332, 54, 396, 112], outline=(204, 76, 28), width=10)
    _draw_centered(d, (405, 28, 748, 128), "GenoHotel", _load_font(62), (34, 38, 46))
    _draw_centered(d, (280, 138, 748, 224), "BAUNATAL", _load_font(44), (62, 72, 86))

    # Jugendzentrum white directional sign (step_93_shot_2.png!)
    d.rectangle([768, 0, 1023, 255], fill=(246, 246, 244), outline=(36, 38, 42), width=8)
    _draw_centered(d, (776, 64, 1016, 192), "Jugendzentrum", _load_font(31), (22, 24, 28))

    # Row 1 (y=256..512): Parkstadion Baunatal fascia & SGT Tennis fascia
    d.rectangle([0, 256, 511, 511], fill=(238, 238, 236), outline=(188, 52, 32), width=12)
    _draw_centered(d, (16, 276, 496, 394), "PARKSTADION", _load_font(62), (186, 46, 28))
    _draw_centered(d, (16, 394, 496, 490), "BAUNATAL", _load_font(48), (38, 42, 48))

    d.rectangle([512, 256, 1023, 511], fill=(124, 40, 34), outline=(242, 240, 236), width=10)
    _draw_centered(d, (528, 282, 1008, 396), "SGT BAUNATAL", _load_font(56), (248, 246, 242))
    _draw_centered(d, (528, 396, 1008, 486), "TENNISHALLE", _load_font(42), (242, 206, 132))

    # Row 2 (y=512..768): Bus H, Z283 No Stopping, Z222 Keep Right, Z205 Yield
    # bus_h (yellow/green German Haltestelle)
    d.rectangle([0, 512, 255, 767], fill=(242, 198, 24))
    d.ellipse([20, 532, 236, 748], fill=(242, 198, 24), outline=(18, 114, 48), width=18)
    _draw_centered(d, (20, 532, 236, 748), "H", _load_font(148), (18, 114, 48))

    # z283_nostop
    d.rectangle([256, 512, 511, 767], fill=(224, 226, 228))
    d.ellipse([274, 530, 494, 750], fill=(212, 28, 28))
    d.ellipse([306, 562, 462, 718], fill=(18, 82, 172))
    d.line([(312, 568), (456, 712)], fill=(212, 28, 28), width=24)
    d.line([(456, 568), (312, 712)], fill=(212, 28, 28), width=24)

    # z222_right
    d.rectangle([512, 512, 767, 767], fill=(224, 226, 228))
    d.ellipse([530, 530, 750, 750], fill=(246, 246, 246))
    d.ellipse([538, 538, 742, 742], fill=(18, 82, 172))
    d.line([(584, 584), (696, 696)], fill=(250, 250, 250), width=26)
    d.polygon([(714, 714), (640, 706), (706, 640)], fill=(250, 250, 250))

    # z205_yield
    d.rectangle([768, 512, 1023, 767], fill=(224, 226, 228))
    d.polygon([(788, 536), (1004, 536), (896, 744)], fill=(212, 28, 28))
    d.polygon([(830, 564), (962, 564), (896, 692)], fill=(248, 248, 246))

    # Row 3 (y=768..1024): speed 60, speed 30, caution triangle, street plates
    # speed_60
    d.rectangle([0, 768, 255, 1023], fill=(224, 226, 228))
    d.ellipse([18, 786, 238, 1006], fill=(212, 28, 28))
    d.ellipse([48, 816, 208, 976], fill=(248, 248, 246))
    _draw_centered(d, (44, 816, 212, 976), "60", _load_font(104), (18, 18, 20))

    # speed_30
    d.rectangle([256, 768, 511, 1023], fill=(224, 226, 228))
    d.ellipse([274, 786, 494, 1006], fill=(212, 28, 28))
    d.ellipse([304, 816, 464, 976], fill=(248, 248, 246))
    _draw_centered(d, (300, 816, 468, 976), "30", _load_font(104), (18, 18, 20))

    # caution_road (step_41_shot_2.png: "!" triangle + "Strassenschaeden")
    d.rectangle([512, 768, 767, 1023], fill=(224, 226, 228))
    d.polygon([(640, 780), (748, 944), (532, 944)], fill=(212, 28, 28))
    d.polygon([(640, 818), (714, 926), (566, 926)], fill=(248, 248, 246))
    _draw_centered(d, (600, 834, 680, 924), "!", _load_font(78), (18, 18, 20))
    d.rectangle([540, 952, 740, 1014], fill=(248, 248, 246), outline=(22, 22, 24), width=4)
    _draw_centered(d, (544, 956, 736, 1010), "Strassenschaeden", _load_font(19), (18, 18, 20))

    # street nameplates (Bahnhofstrasse & Friedrich-Ebert-Allee)
    d.rectangle([774, 780, 1016, 892], fill=(248, 248, 246), outline=(20, 20, 22), width=6)
    _draw_centered(d, (778, 784, 1012, 888), "Bahnhofstrasse", _load_font(27), (18, 18, 20))
    d.rectangle([774, 906, 1016, 1014], fill=(248, 248, 246), outline=(20, 20, 22), width=6)
    _draw_centered(d, (778, 910, 1012, 1010), "Friedrich-Ebert-Allee", _load_font(21), (18, 18, 20))

    p = os.path.join(TEX_DIR, "z1_signage_atlas.png")
    im.save(p, format="PNG", optimize=True, compress_level=9)
    paths["signage"] = p

    print(f"Generated {len(paths)} Z1 baseline PBR textures in {TEX_DIR}.")
    return paths


if __name__ == "__main__":
    generate_z1_textures()
