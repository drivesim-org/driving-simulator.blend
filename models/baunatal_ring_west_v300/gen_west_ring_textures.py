#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Compact photorealistic PBR texture generator for Baunatal West Ring v3.0.0
(Grossenritte & Hertingshausen buildings + inner courtyards / Innenhoefe).

All textures are baseline JPEG (progressive=False, 0 SOF2) or compact baseline PNG
(0 WebP, 0 Cyrillic). Reused via tint multiplies in Blender so every sector GLB stays
richly varied and strictly <= 3.45 MiB.
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

# 4x2 German shopfront fascia atlas UVs (OpenGL/glTF v=0 bottom, v=1 top)
SHOP_SIGN_UVS = {
    "baeckerei": (0.012, 0.525, 0.238, 0.975),
    "apotheke":  (0.262, 0.525, 0.488, 0.975),
    "metzgerei": (0.512, 0.525, 0.738, 0.975),
    "sparkasse": (0.762, 0.525, 0.988, 0.975),
    "friseur":   (0.012, 0.025, 0.238, 0.475),
    "markt":     (0.262, 0.025, 0.488, 0.475),
    "gasthaus":  (0.512, 0.025, 0.738, 0.475),
    "blumen":    (0.762, 0.025, 0.988, 0.475),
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


def _save_jpeg(im, path, quality=86):
    im.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True, progressive=False)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 progressive JPEG detected in {path}"


def generate_all_textures():
    paths = {}
    rng_np = np.random.default_rng(202612)
    rng = random.Random(202612)

    # 1. Neutral-warm Hessian mineral plaster (Reibeputz, 512x512 baseline JPEG)
    # Tinted in Blender materials for cream, warm ochre, terracotta, sage-grey & white!
    p_stucco = os.path.join(TEX_DIR, "west_stucco_base.jpg")
    N = 512
    yy, xx = np.mgrid[0:N, 0:N]
    grain = (
        rng_np.normal(0.0, 5.5, (N, N))
        + 4.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 3.0 * np.sin((xx + yy * 0.7) * 2 * math.pi / 64.0)
        + 2.0 * np.cos(yy * 2 * math.pi / 32.0)
    )
    arr = np.zeros((N, N, 3), dtype=np.float32)
    arr[:, :, 0] = 228.0 + grain
    arr[:, :, 1] = 224.0 + grain * 0.98
    arr[:, :, 2] = 216.0 + grain * 0.94
    _save_jpeg(Image.fromarray(np.clip(arr, 175, 250).astype(np.uint8)), p_stucco, quality=85)
    paths["stucco_base"] = p_stucco

    # 2. North Hessian Klinker Brick (512x512 baseline JPEG)
    p_brick = os.path.join(TEX_DIR, "west_klinker_brick.jpg")
    im = Image.new("RGB", (512, 512), (168, 162, 152))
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
            dark_klink = (rng.random() < 0.16)
            if dark_klink:
                col = (max(62, 92 + vr), max(42, 56 + vg), max(38, 48 + vb))
            else:
                col = (max(95, min(172, 138 + vr)), max(54, min(105, 76 + vg)), max(42, min(86, 60 + vb)))
            d.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], fill=col)
            # Subtle brick highlight along upper edge
            d.line([(x + 3, y + 2), (x + bw - 4, y + 2)], fill=(min(255, col[0] + 14), min(255, col[1] + 10), min(255, col[2] + 8)), width=1)
    # Add fine kiln grain
    b_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.0, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(b_arr, 24, 235).astype(np.uint8)), p_brick, quality=86)
    paths["klinker_brick"] = p_brick

    # 3. Dark aged Hessian Oak Timber (Fachwerk beams, bargeboards, fences, 256x256 baseline JPEG)
    p_oak = os.path.join(TEX_DIR, "west_oak_timber.jpg")
    N2 = 256
    y2, x2 = np.mgrid[0:N2, 0:N2]
    streaks = (
        6.5 * np.sin(y2 * 2 * math.pi / 14.0 + 1.8 * np.sin(x2 * 2 * math.pi / 128.0))
        + 4.0 * np.sin(y2 * 2 * math.pi / 5.0)
        + rng_np.normal(0.0, 3.2, (N2, N2))
    )
    oarr = np.zeros((N2, N2, 3), dtype=np.float32)
    oarr[:, :, 0] = 66.0 + streaks * 1.0
    oarr[:, :, 1] = 46.0 + streaks * 0.72
    oarr[:, :, 2] = 32.0 + streaks * 0.50
    _save_jpeg(Image.fromarray(np.clip(oarr, 28, 112).astype(np.uint8)), p_oak, quality=85)
    paths["oak_timber"] = p_oak

    # 4. German Clay Roof Tiles (Frankfurter Pfanne terracotta red, 512x512 baseline JPEG)
    p_clay = os.path.join(TEX_DIR, "west_roof_clay.jpg")
    im = Image.new("RGB", (512, 512), (112, 48, 34))
    d = ImageDraw.Draw(im)
    tw, th = 32, 40
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-12, 12)
            base_r = max(108, min(184, 152 + j))
            base_g = max(46, min(92, 68 + j // 2))
            base_b = max(32, min(68, 48 + j // 2))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(base_r, base_g, base_b))
            # Tile flute curve shading (bright crest + shadowed valley)
            d.rectangle([x + 3, y + 1, x + 12, y + th - 4], fill=(min(210, base_r + 16), min(120, base_g + 10), min(92, base_b + 8)))
            d.rectangle([x + tw - 6, y + 1, x + tw - 1, y + th - 1], fill=(max(55, base_r - 32), max(24, base_g - 18), max(18, base_b - 14)))
            # Horizontal overlap shadow line
            d.rectangle([x, y + th - 4, x + tw - 1, y + th - 1], fill=(max(48, base_r - 45), max(20, base_g - 24), max(15, base_b - 18)))
    c_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.5, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(c_arr, 24, 225).astype(np.uint8)), p_clay, quality=86)
    paths["roof_clay"] = p_clay

    # 5. Anthracite-Slate German Roof Tiles (512x512 baseline JPEG)
    p_slate = os.path.join(TEX_DIR, "west_roof_slate.jpg")
    im = Image.new("RGB", (512, 512), (42, 45, 50))
    d = ImageDraw.Draw(im)
    for r in range(512 // th + 1):
        y = r * th
        for c in range(512 // tw + 1):
            x = c * tw
            j = rng.randint(-7, 8)
            v = max(38, min(82, 58 + j))
            d.rectangle([x, y, x + tw - 1, y + th - 1], fill=(v, v + 2, v + 6))
            d.rectangle([x + 3, y + 1, x + 12, y + th - 4], fill=(v + 9, v + 11, v + 15))
            d.rectangle([x + tw - 5, y + 1, x + tw - 1, y + th - 1], fill=(max(22, v - 16), max(24, v - 15), max(28, v - 14)))
            d.rectangle([x, y + th - 4, x + tw - 1, y + th - 1], fill=(max(18, v - 22), max(20, v - 21), max(24, v - 20)))
    s_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.5, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(s_arr, 16, 128).astype(np.uint8)), p_slate, quality=86)
    paths["roof_slate"] = p_slate

    # 6. Opaque Matte Ribbed-Steel Garage Door (GarageDoorSteelDE, 512x512 baseline JPEG, 0 emissive!)
    p_garage = os.path.join(TEX_DIR, "west_garage_door_steel.jpg")
    im = Image.new("RGB", (512, 512), (186, 184, 178))
    d = ImageDraw.Draw(im)
    # Dark outer perimeter gasket frame
    d.rectangle([0, 0, 511, 511], outline=(58, 60, 64), width=14)
    # Crisp horizontal Hörmann-style sectional panels & micro-ribs
    for py in range(18, 496, 16):
        d.rectangle([16, py, 495, py + 11], fill=(196, 194, 188))
        d.line([(16, py + 12), (495, py + 12)], fill=(138, 138, 134), width=2)
        d.line([(16, py + 14), (495, py + 14)], fill=(212, 210, 205), width=1)
    # 4 major horizontal sectional panel joints
    for sy in (132, 256, 380):
        d.rectangle([16, sy - 2, 495, sy + 2], fill=(96, 98, 102))
    # Subtle vertical weathering gradient & bottom rubber seal strip
    d.rectangle([14, 488, 497, 502], fill=(42, 44, 46))
    # Authentic dark center T-handle & lock escutcheon
    d.rectangle([238, 326, 274, 376], fill=(56, 58, 62), outline=(112, 114, 118), width=2)
    d.rectangle([244, 344, 294, 354], fill=(32, 34, 38))
    d.ellipse([251, 333, 261, 343], fill=(158, 160, 164))
    g_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.2, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(g_arr, 24, 232).astype(np.uint8)), p_garage, quality=87)
    paths["garage_door"] = p_garage

    # 7. German Courtyard Interlocking Concrete Pavers (Verbundpflaster, 512x512 baseline JPEG)
    p_pavers = os.path.join(TEX_DIR, "west_courtyard_pavers.jpg")
    im = Image.new("RGB", (512, 512), (96, 95, 92))
    d = ImageDraw.Draw(im)
    pw, ph = 32, 16
    for r in range(512 // ph):
        off = (pw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 1):
            x = c * pw + off
            y = r * ph
            v = rng.randint(-12, 12)
            warm = rng.randint(-4, 6)
            col = (
                max(108, min(176, 142 + v + warm)),
                max(106, min(172, 140 + v)),
                max(102, min(166, 134 + v - warm // 2)),
            )
            d.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=col)
    pv_arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.2, (512, 512, 3))
    _save_jpeg(Image.fromarray(np.clip(pv_arr, 60, 210).astype(np.uint8)), p_pavers, quality=86)
    paths["courtyard_pavers"] = p_pavers

    # 8. Courtyard Parking Asphalt (512x512 baseline JPEG)
    p_asph = os.path.join(TEX_DIR, "west_courtyard_asphalt.jpg")
    a_noise = (
        rng_np.normal(0.0, 7.5, (512, 512))
        + 4.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 96.0)
    )
    a_arr = np.zeros((512, 512, 3), dtype=np.float32)
    a_arr[:, :, 0] = 74.0 + a_noise
    a_arr[:, :, 1] = 75.0 + a_noise
    a_arr[:, :, 2] = 78.0 + a_noise
    _save_jpeg(Image.fromarray(np.clip(a_arr, 45, 118).astype(np.uint8)), p_asph, quality=84)
    paths["courtyard_asphalt"] = p_asph

    # 9. Dense Trimmed Courtyard Hedge Foliage (256x256 baseline JPEG — low hedges only, 0 trees!)
    p_hedge = os.path.join(TEX_DIR, "west_hedge_foliage.jpg")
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

    # 10. Authentic German Residential Entrance Door (Haustuer, 256x512 baseline JPEG, 0 emissive!)
    p_door = os.path.join(TEX_DIR, "west_entrance_door.jpg")
    im = Image.new("RGB", (256, 512), (48, 52, 58))
    d = ImageDraw.Draw(im)
    # Outer white/anthracite jamb surround
    d.rectangle([0, 0, 255, 511], outline=(218, 218, 214), width=12)
    # Recessed door leaf (warm dark oak / walnut)
    d.rectangle([16, 16, 239, 496], fill=(78, 52, 36), outline=(42, 28, 20), width=4)
    # Upper opaque frosted sidelight/panel strip (non-emissive!)
    d.rectangle([42, 46, 214, 212], fill=(64, 72, 82), outline=(44, 30, 22), width=6)
    for ly in (100, 156):
        d.rectangle([42, ly - 3, 214, ly + 3], fill=(52, 36, 26))
    # Lower carved cassette panel
    d.rectangle([42, 252, 214, 462], fill=(68, 44, 30), outline=(96, 68, 48), width=5)
    # Brushed stainless steel vertical bar pull handle & keyhole
    d.rectangle([196, 178, 208, 336], fill=(198, 202, 206), outline=(120, 124, 128), width=2)
    d.ellipse([198, 352, 208, 362], fill=(182, 186, 190))
    _save_jpeg(im, p_door, quality=87)
    paths["entrance_door"] = p_door

    # 11. 4x2 German Retail Shopfront Fascia Signage Atlas (1024x512 compact PNG, 100% German/English!)
    p_signs = os.path.join(TEX_DIR, "west_shop_signs_atlas.png")
    atlas = Image.new("RGB", (1024, 512), (34, 38, 44))

    def put_sign(col, row, bg, draw_fn):
        t = Image.new("RGB", (256, 256), bg)
        draw_fn(ImageDraw.Draw(t))
        atlas.paste(t, (col * 256, row * 256))

    # Row 0 (top, v=0.5..1.0): baeckerei, apotheke, metzgerei, sparkasse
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
        _draw_centered(dr, (14, 134, 242, 206), "FEINKOST", _load_font(28), (248, 214, 128))
    put_sign(2, 0, (128, 26, 32), _s_metz)

    def _s_spk(dr):
        dr.rectangle([8, 24, 248, 232], fill=(216, 22, 28), outline=(250, 250, 250), width=7)
        _draw_centered(dr, (14, 44, 242, 134), "S", _load_font(78), (255, 255, 255))
        _draw_centered(dr, (14, 142, 242, 214), "SPARKASSE", _load_font(32), (255, 255, 255))
    put_sign(3, 0, (216, 22, 28), _s_spk)

    # Row 1 (bottom, v=0.0..0.5): friseur, markt, gasthaus, blumen
    def _s_fris(dr):
        dr.rectangle([8, 28, 248, 228], fill=(38, 42, 50), outline=(218, 184, 96), width=7)
        _draw_centered(dr, (14, 52, 242, 136), "FRISEUR", _load_font(38), (246, 232, 184))
        _draw_centered(dr, (14, 136, 242, 206), "HAARSTUDIO", _load_font(26), (226, 228, 232))
    put_sign(0, 1, (38, 42, 50), _s_fris)

    def _s_mkt(dr):
        dr.rectangle([8, 24, 248, 232], fill=(22, 108, 52), outline=(246, 208, 38), width=8)
        _draw_centered(dr, (14, 46, 242, 134), "FRISCHE", _load_font(38), (252, 228, 72))
        _draw_centered(dr, (14, 134, 242, 212), "MARKT", _load_font(42), (252, 252, 248))
    put_sign(1, 1, (22, 108, 52), _s_mkt)

    def _s_gast(dr):
        dr.rectangle([8, 28, 248, 228], fill=(26, 70, 42), outline=(232, 196, 86), width=7)
        _draw_centered(dr, (14, 50, 242, 134), "GASTHAUS", _load_font(34), (252, 232, 152))
        _draw_centered(dr, (14, 134, 242, 208), "ZUR LINDE", _load_font(28), (246, 246, 238))
    put_sign(2, 1, (26, 70, 42), _s_gast)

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
    for k, v in ps.items():
        print(f"  {k:20s}: {os.path.basename(v)} ({os.path.getsize(v) / 1024:.1f} KiB)")
