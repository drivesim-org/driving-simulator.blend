#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Compact photorealistic PBR texture generator for Zone A: Schauenburg v3.0.0
(Hoof East Corridor, Breitenbach & Elmshagen buildings + German Innenhoefe).

All textures are baseline SOF0 JPEG (progressive=False, 0 SOF2) or compact
baseline PNG (0 WebP, 0 Cyrillic). Reused via tint multiplies in Blender so
every exported sector GLB stays richly varied and strictly <= 3.45 MiB.
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 4x2 German village shopfront fascia atlas UVs (OpenGL/glTF v=0 bottom, v=1 top)
SHOP_SIGN_UVS = {
    "baeckerei":  (0.012, 0.525, 0.238, 0.975),
    "apotheke":   (0.262, 0.525, 0.488, 0.975),
    "metzgerei":  (0.512, 0.525, 0.738, 0.975),
    "sparkasse":  (0.762, 0.525, 0.988, 0.975),
    "gasthaus":   (0.012, 0.025, 0.238, 0.475),
    "dorfladen":  (0.262, 0.025, 0.488, 0.475),
    "friseur":    (0.512, 0.025, 0.738, 0.475),
    "blumen":     (0.762, 0.025, 0.988, 0.475),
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
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"SOF2 progressive JPEG detected in {path}"


def generate_all_textures():
    paths = {}
    rng_np = np.random.default_rng(20261212)
    rng = random.Random(20261212)

    # 1. Neutral-warm Nordhessen mineral plaster (Reibeputz, 512x512 baseline JPEG)
    p_stucco = os.path.join(TEX_DIR, "schauenburg_stucco_base.jpg")
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]
    grain = (
        rng_np.normal(0.0, 5.2, (N, N))
        + 4.2 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 2.8 * np.sin((xx + yy * 0.7) * 2 * math.pi / 64.0)
        + 1.8 * np.cos(yy * 2 * math.pi / 32.0)
    )
    arr = np.zeros((N, N, 3), dtype=np.float32)
    arr[:, :, 0] = 229.0 + grain
    arr[:, :, 1] = 225.0 + grain * 0.98
    arr[:, :, 2] = 217.0 + grain * 0.94
    _save_jpeg(Image.fromarray(np.clip(arr, 176, 250).astype(np.uint8)), p_stucco, quality=85)
    paths["stucco_base"] = p_stucco

    # 2. Nordhessen Klinker Brick (512x512 baseline JPEG)
    p_brick = os.path.join(TEX_DIR, "schauenburg_klinker_brick.jpg")
    im = Image.new("RGB", (512, 512), (166, 160, 150))
    d = ImageDraw.Draw(im)
    bw, bh = 64, 24
    for r in range(512 // bh + 1):
        off = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw + 2):
            x = c * bw + off
            y = r * bh
            vr = rng.randint(-18, 16)
            vg = rng.randint(-12, 10)
            vb = rng.randint(-10, 10)
            if rng.random() < 0.17:
                col = (max(60, 90 + vr), max(40, 54 + vg), max(36, 46 + vb))
            else:
                col = (max(94, min(172, 136 + vr)), max(52, min(104, 74 + vg)), max(40, min(84, 58 + vb)))
            d.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], fill=col)
            d.line(
                [(x + 3, y + 2), (x + bw - 4, y + 2)],
                fill=(min(255, col[0] + 14), min(255, col[1] + 10), min(255, col[2] + 8)),
                width=1,
            )
    b_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.8, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(b_arr, 24, 235).astype(np.uint8)), p_brick, quality=85)
    paths["klinker_brick"] = p_brick

    # 3. Nordhessen Quarry Basalt & Sandstone Masonry (Bruchstein plinths & garden walls, 512x512 baseline JPEG)
    p_stone = os.path.join(TEX_DIR, "schauenburg_quarry_stone.jpg")
    im = Image.new("RGB", (512, 512), (112, 108, 100))
    d = ImageDraw.Draw(im)
    y_cur = 0
    row_i = 0
    while y_cur < 512:
        rh = rng.choice([28, 32, 36, 42])
        x_cur = -(rng.randint(0, 32)) if (row_i % 2 == 1) else 0
        while x_cur < 512:
            rw = rng.randint(44, 96)
            v = rng.randint(-18, 18)
            warm = rng.randint(-6, 10)
            col = (
                max(68, min(158, 114 + v + warm)),
                max(66, min(152, 109 + v + warm // 2)),
                max(62, min(144, 100 + v)),
            )
            d.rectangle([x_cur + 2, y_cur + 2, x_cur + rw - 2, y_cur + rh - 2], fill=col)
            d.line(
                [(x_cur + 3, y_cur + 2), (x_cur + rw - 3, y_cur + 2)],
                fill=(min(220, col[0] + 14), min(220, col[1] + 13), min(220, col[2] + 12)),
                width=1,
            )
            d.line(
                [(x_cur + 3, y_cur + rh - 2), (x_cur + rw - 3, y_cur + rh - 2)],
                fill=(max(38, col[0] - 20), max(36, col[1] - 20), max(34, col[2] - 18)),
                width=1,
            )
            x_cur += rw
        y_cur += rh
        row_i += 1
    st_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.5, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(st_arr, 34, 212).astype(np.uint8)), p_stone, quality=85)
    paths["quarry_stone"] = p_stone

    # 4. Aged Hessian Oak Timber (Fachwerk beams, Streben braces, bargeboards, fences, 256x256 baseline JPEG)
    p_oak = os.path.join(TEX_DIR, "schauenburg_oak_timber.jpg")
    N2 = 256
    y2, x2 = np.mgrid[0:N2, 0:N2]
    streaks = (
        6.5 * np.sin(y2 * 2 * math.pi / 14.0 + 1.8 * np.sin(x2 * 2 * math.pi / 128.0))
        + 4.0 * np.sin(y2 * 2 * math.pi / 5.0)
        + rng_np.normal(0.0, 3.2, (N2, N2))
    )
    oarr = np.zeros((N2, N2, 3), dtype=np.float32)
    oarr[:, :, 0] = 64.0 + streaks * 1.0
    oarr[:, :, 1] = 44.0 + streaks * 0.72
    oarr[:, :, 2] = 30.0 + streaks * 0.50
    _save_jpeg(Image.fromarray(np.clip(oarr, 26, 110).astype(np.uint8)), p_oak, quality=85)
    paths["oak_timber"] = p_oak

    # 5. German Clay Roof Tiles (Frankfurter Pfanne terracotta red, 512x512 baseline JPEG)
    p_clay = os.path.join(TEX_DIR, "schauenburg_roof_clay.jpg")
    im = Image.new("RGB", (512, 512), (112, 48, 34))
    d = ImageDraw.Draw(im)
    tw, th = 32, 40
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-12, 12)
            base_r = max(108, min(184, 150 + j))
            base_g = max(44, min(90, 66 + j // 2))
            base_b = max(30, min(66, 46 + j // 2))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(base_r, base_g, base_b))
            d.rectangle(
                [x + 3, y + 1, x + 12, y + th - 4],
                fill=(min(210, base_r + 16), min(118, base_g + 10), min(90, base_b + 8)),
            )
            d.rectangle(
                [x + tw - 6, y + 1, x + tw - 1, y + th - 1],
                fill=(max(52, base_r - 32), max(22, base_g - 18), max(16, base_b - 14)),
            )
            d.rectangle(
                [x, y + th - 4, x + tw - 1, y + th - 1],
                fill=(max(46, base_r - 45), max(18, base_g - 24), max(14, base_b - 18)),
            )
    c_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.4, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(c_arr, 24, 224).astype(np.uint8)), p_clay, quality=85)
    paths["roof_clay"] = p_clay

    # 6. Anthracite-Slate German Roof Tiles (512x512 baseline JPEG)
    p_slate = os.path.join(TEX_DIR, "schauenburg_roof_slate.jpg")
    im = Image.new("RGB", (512, 512), (40, 43, 48))
    d = ImageDraw.Draw(im)
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-7, 8)
            v = max(36, min(80, 56 + j))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(v, v + 2, v + 6))
            d.rectangle([x + 3, y + 1, x + 12, y + th - 4], fill=(v + 9, v + 11, v + 15))
            d.rectangle([x + tw - 5, y + 1, x + tw - 1, y + th - 1], fill=(max(20, v - 16), max(22, v - 15), max(26, v - 14)))
            d.rectangle([x, y + th - 4, x + tw - 1, y + th - 1], fill=(max(16, v - 22), max(18, v - 21), max(22, v - 20)))
    s_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.5, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(s_arr, 16, 126).astype(np.uint8)), p_slate, quality=85)
    paths["roof_slate"] = p_slate

    # 7. Opaque Matte Ribbed-Steel Garage Door (GarageDoorSteelDE, 512x512 baseline JPEG, 0 emissive!)
    p_garage = os.path.join(TEX_DIR, "schauenburg_garage_door_steel.jpg")
    im = Image.new("RGB", (512, 512), (178, 177, 172))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 511, 511], outline=(54, 56, 60), width=14)
    for py in range(18, 496, 16):
        d.rectangle([16, py, 495, py + 11], fill=(188, 187, 182))
        d.line([(16, py + 12), (495, py + 12)], fill=(132, 132, 128), width=2)
        d.line([(16, py + 14), (495, py + 14)], fill=(206, 205, 200), width=1)
    for sy in (132, 256, 380):
        d.rectangle([16, sy - 2, 495, sy + 2], fill=(92, 94, 98))
    d.rectangle([14, 488, 497, 502], fill=(40, 42, 45))
    d.rectangle([238, 326, 274, 376], fill=(54, 56, 60), outline=(110, 112, 116), width=2)
    d.rectangle([244, 344, 294, 354], fill=(30, 32, 36))
    d.ellipse([251, 333, 261, 343], fill=(156, 158, 162))
    g_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.2, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(g_arr, 24, 228).astype(np.uint8)), p_garage, quality=86)
    paths["garage_door"] = p_garage

    # 8. German Courtyard Interlocking Cobble / Concrete Pavers (Verbundpflaster, 512x512 baseline JPEG)
    p_pavers = os.path.join(TEX_DIR, "schauenburg_courtyard_pavers.jpg")
    im = Image.new("RGB", (512, 512), (94, 92, 88))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x = c * pw + off
            y = r * ph
            v = rng.randint(-12, 12)
            warm = rng.randint(-4, 7)
            col = (
                max(106, min(174, 140 + v + warm)),
                max(104, min(170, 138 + v)),
                max(98, min(164, 132 + v - warm // 2)),
            )
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    pv_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.2, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(pv_arr, 58, 208).astype(np.uint8)), p_pavers, quality=85)
    paths["courtyard_pavers"] = p_pavers

    # 9. Courtyard Parking Asphalt (512x512 baseline JPEG)
    p_asph = os.path.join(TEX_DIR, "schauenburg_courtyard_asphalt.jpg")
    a_noise = (
        rng_np.normal(0.0, 7.2, (512, 512))
        + 4.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 96.0)
    )
    a_arr = np.zeros((512, 512, 3), dtype=np.float32)
    a_arr[:, :, 0] = 72.0 + a_noise
    a_arr[:, :, 1] = 73.0 + a_noise
    a_arr[:, :, 2] = 76.0 + a_noise
    _save_jpeg(Image.fromarray(np.clip(a_arr, 44, 116).astype(np.uint8)), p_asph, quality=84)
    paths["courtyard_asphalt"] = p_asph

    # 10. Trimmed Courtyard Hedge Foliage (256x256 baseline JPEG — low hedges & planters ONLY, 0 trees!)
    p_hedge = os.path.join(TEX_DIR, "schauenburg_hedge_foliage.jpg")
    im = Image.new("RGB", (256, 256), (34, 60, 26))
    d = ImageDraw.Draw(im)
    for _ in range(2800):
        lx = rng.randint(0, 255)
        ly = rng.randint(0, 255)
        rx = rng.randint(3, 8)
        ry = rng.randint(2, 6)
        g_val = rng.randint(52, 112)
        r_val = int(g_val * rng.uniform(0.48, 0.68))
        b_val = int(g_val * rng.uniform(0.32, 0.46))
        d.ellipse([lx - rx, ly - ry, lx + rx, ly + ry], fill=(r_val, g_val, b_val))
    _save_jpeg(im, p_hedge, quality=85)
    paths["hedge_foliage"] = p_hedge

    # 11. Authentic German Residential Entrance Door (Haustuer, 256x512 baseline JPEG, 0 emissive!)
    p_door = os.path.join(TEX_DIR, "schauenburg_entrance_door.jpg")
    im = Image.new("RGB", (256, 512), (48, 52, 58))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 255, 511], outline=(218, 218, 214), width=12)
    d.rectangle([16, 16, 239, 496], fill=(76, 50, 34), outline=(40, 26, 18), width=4)
    d.rectangle([42, 46, 214, 212], fill=(62, 70, 80), outline=(42, 28, 20), width=6)
    for ly in (100, 156):
        d.rectangle([42, ly - 3, 214, ly + 3], fill=(50, 34, 24))
    d.rectangle([42, 252, 214, 462], fill=(66, 42, 28), outline=(94, 66, 46), width=5)
    d.rectangle([196, 178, 208, 336], fill=(198, 202, 206), outline=(120, 124, 128), width=2)
    d.ellipse([198, 352, 208, 362], fill=(182, 186, 190))
    _save_jpeg(im, p_door, quality=86)
    paths["entrance_door"] = p_door

    # 12. 4x2 Nordhessen / Schauenburg Village Shopfront Signage Atlas (1024x512 compact PNG, 0 Cyrillic!)
    p_signs = os.path.join(TEX_DIR, "schauenburg_shop_signs_atlas.png")
    atlas = Image.new("RGB", (1024, 512), (34, 38, 44))

    def put_sign(col, row, bg, draw_fn):
        t = Image.new("RGB", (256, 256), bg)
        draw_fn(ImageDraw.Draw(t))
        atlas.paste(t, (col * 256, row * 256))

    def _s_baeck(dr):
        dr.rectangle([8, 28, 248, 228], fill=(94, 52, 26), outline=(240, 198, 86), width=7)
        _draw_centered(dr, (14, 48, 242, 134), "BAECKEREI", _load_font(34), (252, 232, 156))
        _draw_centered(dr, (14, 134, 242, 206), "& CAFE", _load_font(30), (248, 244, 232))
    put_sign(0, 0, (94, 52, 26), _s_baeck)

    def _s_apo(dr):
        dr.rectangle([8, 20, 248, 236], fill=(248, 248, 246), outline=(204, 24, 28), width=8)
        _draw_centered(dr, (14, 24, 242, 154), "A", _load_font(112), (208, 24, 28))
        _draw_centered(dr, (14, 162, 242, 226), "APOTHEKE", _load_font(30), (30, 34, 42))
    put_sign(1, 0, (248, 248, 246), _s_apo)

    def _s_metz(dr):
        dr.rectangle([8, 28, 248, 228], fill=(128, 26, 32), outline=(246, 236, 214), width=7)
        _draw_centered(dr, (14, 50, 242, 134), "METZGEREI", _load_font(33), (252, 246, 232))
        _draw_centered(dr, (14, 134, 242, 206), "LANDWURST", _load_font(26), (248, 214, 128))
    put_sign(2, 0, (128, 26, 32), _s_metz)

    def _s_spk(dr):
        dr.rectangle([8, 24, 248, 232], fill=(216, 22, 28), outline=(250, 250, 250), width=7)
        _draw_centered(dr, (14, 44, 242, 134), "S", _load_font(78), (255, 255, 255))
        _draw_centered(dr, (14, 142, 242, 214), "SPARKASSE", _load_font(32), (255, 255, 255))
    put_sign(3, 0, (216, 22, 28), _s_spk)

    def _s_gast(dr):
        dr.rectangle([8, 28, 248, 228], fill=(26, 70, 42), outline=(232, 196, 86), width=7)
        _draw_centered(dr, (14, 48, 242, 132), "GASTHAUS", _load_font(34), (252, 232, 152))
        _draw_centered(dr, (14, 132, 242, 208), "SCHAUENBURG", _load_font(23), (246, 246, 238))
    put_sign(0, 1, (26, 70, 42), _s_gast)

    def _s_mkt(dr):
        dr.rectangle([8, 24, 248, 232], fill=(22, 108, 52), outline=(246, 208, 38), width=8)
        _draw_centered(dr, (14, 46, 242, 134), "DORFLADEN", _load_font(31), (252, 228, 72))
        _draw_centered(dr, (14, 134, 242, 212), "FRISCHMARKT", _load_font(25), (252, 252, 248))
    put_sign(1, 1, (22, 108, 52), _s_mkt)

    def _s_fris(dr):
        dr.rectangle([8, 28, 248, 228], fill=(38, 42, 50), outline=(218, 184, 96), width=7)
        _draw_centered(dr, (14, 52, 242, 136), "FRISEUR", _load_font(38), (246, 232, 184))
        _draw_centered(dr, (14, 136, 242, 206), "HAARSTUDIO", _load_font(26), (226, 228, 232))
    put_sign(2, 1, (38, 42, 50), _s_fris)

    def _s_blum(dr):
        dr.rectangle([8, 28, 248, 228], fill=(74, 96, 62), outline=(242, 212, 146), width=7)
        _draw_centered(dr, (14, 52, 242, 134), "BLUMEN", _load_font(38), (252, 242, 210))
        _draw_centered(dr, (14, 134, 242, 206), "& GARTEN", _load_font(28), (238, 244, 226))
    put_sign(3, 1, (74, 96, 62), _s_blum)

    atlas.save(p_signs, format="PNG", optimize=True)
    paths["shop_signs"] = p_signs

    return paths


if __name__ == "__main__":
    ps = generate_all_textures()
    tot = 0
    for k, v in ps.items():
        sz = os.path.getsize(v)
        tot += sz
        print(f"  {k:20s}: {os.path.basename(v)} ({sz / 1024:.1f} KiB)")
    print(f"Total texture payload: {tot / 1024:.1f} KiB")
