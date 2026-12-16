#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates all 1:1 Google Street View-accurate baseline JPEG & PNG textures and normal maps for
Baunatal Red-Zone Z2 (bz_central_aquapark_schools).
Hard gates enforced on every file:
  - Strictly baseline JPEG (progressive=False, verified 0 SOF2 0xFFC2) or PNG
  - ZERO WebP, ZERO Cyrillic anywhere!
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


def _save_jpg(im, name, quality=85):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(p, "rb") as f:
        raw = f.read()
        assert b"\xff\xc2" not in raw, f"SOF2 progressive marker detected in {name}"
    return p


def _save_png(im, name):
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True, compress_level=9)
    return p


def _height_to_normal_jpg(h_arr, name, strength=2.2):
    """Convert float32 heightmap [0..1] into tangent-space OpenGL normal map baseline JPEG."""
    dx = np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)
    dy = np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(h_arr)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([
        (nx / ln * 0.5 + 0.5) * 255.0,
        (ny / ln * 0.5 + 0.5) * 255.0,
        (nz / ln * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    return _save_jpg(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), name, quality=85)


# OpenGL / glTF UV atlas coordinates (v=0 bottom, v=1 top) on 1024x1024 z2_signs_atlas.png
Z2_SIGN_UVS = {
    # Row 0 (v=0.84..0.99)
    "aquapark_fascia":    (0.01, 0.84, 0.49, 0.99),
    "max_riegel_fascia":  (0.51, 0.84, 0.99, 0.99),
    # Row 1 (v=0.68..0.83)
    "ksv_fascia":         (0.01, 0.68, 0.49, 0.83),
    "rundsporthalle":     (0.51, 0.68, 0.99, 0.83),
    # Row 2 (v=0.52..0.67)
    "grundschule":        (0.01, 0.52, 0.49, 0.67),
    "ths_corner":         (0.51, 0.52, 0.74, 0.67),
    "awo_quartier":       (0.76, 0.52, 0.99, 0.67),
    # Row 3 (v=0.36..0.51)
    "eam_totem":          (0.01, 0.36, 0.24, 0.51),
    "kita_sign":          (0.26, 0.36, 0.49, 0.51),
    "altenritter_plate":  (0.51, 0.36, 0.74, 0.51),
    "stadtpark_plate":    (0.76, 0.36, 0.99, 0.51),
    # Row 4 (v=0.19..0.35) - New Street View signs!
    "partnerstadt_sign":  (0.01, 0.19, 0.25, 0.35),
    "ksv_banner":         (0.27, 0.19, 0.63, 0.35),
    "awo_logo":           (0.65, 0.19, 0.82, 0.35),
    "zone30_sign":        (0.84, 0.19, 0.99, 0.35),
    # Row 5 (v=0.01..0.17)
    "bus_h":              (0.01, 0.01, 0.14, 0.17),
    "p4_sign":            (0.15, 0.01, 0.29, 0.17),
    "z314_p":             (0.30, 0.01, 0.43, 0.17),
    "z350_walk":          (0.44, 0.01, 0.57, 0.17),
    "timetable":          (0.58, 0.01, 0.71, 0.17),
    "z101_danger":        (0.72, 0.01, 0.85, 0.17),
    "bollard_rw":         (0.86, 0.01, 0.99, 0.17),
}


def generate_all():
    rng = random.Random(20260202)
    np_rng = np.random.default_rng(20260202)
    yy, xx = np.mgrid[0:512, 0:512]

    # 1. AquaPark crimson-red mosaic/bubble NW corner tower cladding + normal map!
    im = Image.new("RGB", (512, 512), (154, 20, 26))
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 4.0, (512, 512, 1))
    im = Image.fromarray(np.clip(arr, 90, 205).astype(np.uint8))
    d = ImageDraw.Draw(im)
    hmap = np.full((512, 512), 0.5, dtype=np.float32)
    for py in range(0, 512, 128):
        d.line([(0, py), (511, py)], fill=(96, 10, 14), width=3)
        hmap[max(0, py - 1) : min(512, py + 2), :] = 0.20
    for px in range(0, 512, 128):
        d.line([(px, 0), (px, 511)], fill=(104, 12, 16), width=3)
        hmap[:, max(0, px - 1) : min(512, px + 2)] = 0.20
    for r in range(8):
        for c in range(8):
            bx = c * 64 + 32 + ((r % 2) * 10 - 5)
            by = r * 64 + 32
            rad = rng.choice([13, 16, 19, 15])
            d.ellipse([bx - rad + 2, by - rad + 2, bx + rad + 2, by + rad + 2], fill=(92, 10, 14))
            d.ellipse([bx - rad, by - rad, bx + rad, by + rad], fill=(186, 28, 34))
            d.ellipse([bx - rad + 4, by - rad + 3, bx - rad // 3 + 6, by - rad // 3 + 5], fill=(224, 74, 76))
            dist2 = (xx - bx) ** 2 + (yy - by) ** 2
            mask_b = dist2 < (rad * rad)
            hmap[mask_b] = 0.5 + 0.45 * np.sqrt(np.maximum(0.0, 1.0 - dist2[mask_b] / float(rad * rad)))
    _save_jpg(im, "z2_aquapark_red_bubbles.jpg")
    _height_to_normal_jpg(hmap, "z2_aquapark_red_bubbles_nor.jpg", strength=2.6)

    # 2. Modular architectural facade panel joint normal map (for THS orange & Grundschule ochre HPL panels!)
    h_pan = np.full((256, 256), 0.65, dtype=np.float32) + np_rng.normal(0.0, 0.012, (256, 256)).astype(np.float32)
    for py in range(0, 256, 32):
        h_pan[py : min(256, py + 2), :] = 0.20
    for px in range(0, 256, 64):
        h_pan[:, px : min(256, px + 2)] = 0.20
    _height_to_normal_jpg(h_pan, "z2_panel_grid_nor.jpg", strength=2.4)

    # 3. AquaPark west 1F wing with 5 circular aquatic porthole logos & top dark louver clerestory
    im = Image.new("RGB", (1024, 256), (236, 238, 240))
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 4.0, (256, 1024, 1))
    im = Image.fromarray(np.clip(arr, 195, 250).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1024, 38], fill=(134, 138, 144))
    for rx in range(0, 1024, 8):
        d.line([(rx, 0), (rx, 38)], fill=(106, 110, 116), width=2)
    d.rectangle([0, 38, 1024, 86], fill=(36, 42, 50))
    for ly in range(42, 84, 7):
        d.line([(0, ly), (1024, ly)], fill=(66, 74, 84), width=2)
    d.rectangle([0, 224, 1024, 256], fill=(150, 152, 150))
    mural_palettes = [
        ((24, 102, 182), (76, 178, 224), (242, 248, 252)),
        ((20, 88, 166), (48, 162, 208), (246, 194, 48)),
        ((32, 122, 196), (86, 194, 228), (228, 82, 52)),
        ((22, 98, 176), (64, 172, 218), (242, 248, 252)),
        ((28, 114, 188), (54, 176, 214), (244, 172, 38)),
    ]
    for i, (c1, c2, c3) in enumerate(mural_palettes):
        cx = int(104 + i * 204)
        cy = 156
        rx, ry = 23, 54
        d.ellipse([cx - rx - 3, cy - ry - 4, cx + rx + 3, cy + ry + 4], fill=(168, 176, 184))
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=c1)
        d.chord([cx - rx + 2, cy - ry + 18, cx + rx - 2, cy + ry - 4], 0, 180, fill=c2)
        d.ellipse([cx - 11, cy - 28, cx - 2, cy - 8], fill=c3)
        d.arc([cx - 16, cy - 10, cx + 16, cy + 36], 15, 165, fill=(240, 248, 255), width=4)
        d.arc([cx - 12, cy + 8, cx + 12, cy + 44], 15, 165, fill=(220, 240, 252), width=3)
    _save_jpg(im, "z2_aquapark_mural_west.jpg")

    # 4. AquaPark vaulted translucent blue-grey polycarbonate/glass barrel skylight
    im = Image.new("RGB", (512, 512), (162, 196, 224))
    arr = np.array(im, dtype=np.float32)
    grad = 30.0 * np.sin(yy * math.pi / 512.0) - 14.0 * np.cos(xx * math.pi / 512.0)
    arr[:, :, 0] += grad * 0.72
    arr[:, :, 1] += grad * 0.86
    arr[:, :, 2] += grad * 0.90
    # Subtle diagonal sky reflection bands across glass
    arr[:, :, 0] += 10.0 * np.sin((xx + yy) * 2 * math.pi / 256.0)
    arr[:, :, 1] += 11.0 * np.sin((xx + yy) * 2 * math.pi / 256.0)
    arr[:, :, 2] += 12.0 * np.sin((xx + yy) * 2 * math.pi / 256.0)
    im = Image.fromarray(np.clip(arr, 96, 236).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for rx in range(0, 512, 32):
        d.line([(rx, 0), (rx, 511)], fill=(92, 120, 144), width=3)
        d.line([(rx + 3, 0), (rx + 3, 511)], fill=(206, 226, 242), width=2)
    for ry in range(0, 512, 64):
        d.line([(0, ry), (511, ry)], fill=(112, 138, 160), width=2)
    _save_jpg(im, "z2_aquapark_skylight.jpg")

    # 4b. AquaPark conical dome weathered pale blue-grey slate standing-seam metal roof + normal map
    slate_base = np.full((512, 512, 3), [136.0, 150.0, 166.0], dtype=np.float32)
    # Subtle vertical rain streaks & panel-to-panel tonal variation
    panel_var = np.zeros((512, 512), dtype=np.float32)
    for px in range(0, 512, 32):
        pv = rng.uniform(-7.5, 7.5)
        panel_var[:, px : px + 32] = pv
    streak = (
        5.0 * np.sin(xx * 2 * math.pi / 17.0 + 0.7 * np.sin(yy * 2 * math.pi / 140.0))
        + 3.0 * np.sin(yy * 2 * math.pi / 190.0)
        + np_rng.normal(0.0, 2.6, (512, 512))
    )
    slate_base[:, :, 0] += panel_var * 0.85 + streak * 0.90
    slate_base[:, :, 1] += panel_var * 0.92 + streak * 0.95
    slate_base[:, :, 2] += panel_var * 1.02 + streak * 1.02
    im_sl = Image.fromarray(np.clip(slate_base, 84, 204).astype(np.uint8))
    d_sl = ImageDraw.Draw(im_sl)
    h_sl = np.full((512, 512), 0.55, dtype=np.float32)
    for px in range(0, 512, 32):
        d_sl.line([(px, 0), (px, 511)], fill=(94, 108, 124), width=3)
        d_sl.line([(px + 3, 0), (px + 3, 511)], fill=(178, 192, 208), width=2)
        h_sl[:, max(0, px - 1) : min(512, px + 3)] = 0.22
        h_sl[:, min(511, px + 3) : min(512, px + 5)] = 0.85
    for py in range(0, 512, 128):
        d_sl.line([(0, py), (511, py)], fill=(102, 116, 132), width=2)
        h_sl[max(0, py - 1) : min(512, py + 2), :] = 0.30
    _save_jpg(im_sl, "z2_aquapark_dome_slate.jpg")
    _height_to_normal_jpg(h_sl, "z2_aquapark_dome_slate_nor.jpg", strength=1.9)

    # 4c. Weathered dark bitumen flat roofing membrane with seams, patches & gravel flecks + normal map
    bit = np.full((512, 512, 3), [62.0, 64.0, 68.0], dtype=np.float32)
    b_mottle = (
        7.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 96.0)
        + 4.5 * np.sin((xx - yy) * 2 * math.pi / 63.0)
        + np_rng.normal(0.0, 4.2, (512, 512))
    )
    bit[:, :, 0] += b_mottle
    bit[:, :, 1] += b_mottle
    bit[:, :, 2] += b_mottle * 1.08
    im_bt = Image.fromarray(np.clip(bit, 30, 118).astype(np.uint8))
    d_bt = ImageDraw.Draw(im_bt)
    h_bt = np.full((512, 512), 0.55, dtype=np.float32) + np_rng.normal(0.0, 0.02, (512, 512)).astype(np.float32)
    for py in range(0, 512, 128):
        d_bt.rectangle([0, py, 511, py + 3], fill=(36, 38, 41))
        d_bt.line([(0, py + 4), (511, py + 4)], fill=(86, 89, 94), width=1)
        h_bt[py : py + 4, :] = 0.25
    for px in range(0, 512, 256):
        d_bt.line([(px, 0), (px, 511)], fill=(40, 42, 46), width=2)
        h_bt[:, px : px + 3] = 0.28
    # Tar repair patches & small mineral gravel flecks
    for _ in range(14):
        rx_p, ry_p = rng.randint(20, 460), rng.randint(20, 460)
        pw_p, ph_p = rng.randint(28, 84), rng.randint(18, 52)
        cv_p = rng.randint(44, 82)
        d_bt.rectangle([rx_p, ry_p, rx_p + pw_p, ry_p + ph_p], fill=(cv_p, cv_p + 1, cv_p + 3), outline=(38, 40, 43), width=2)
    for _ in range(900):
        fx_p, fy_p = rng.randint(0, 511), rng.randint(0, 511)
        fv = rng.randint(-14, 22)
        d_bt.point((fx_p, fy_p), fill=(66 + fv, 68 + fv, 72 + fv))
    _save_jpg(im_bt, "z2_roof_bitumen.jpg")
    _height_to_normal_jpg(h_bt, "z2_roof_bitumen_nor.jpg", strength=2.0)

    # 5. Outdoor rich turquoise-blue swimming pool water with caustics & depth gradient
    base = np.zeros((512, 512, 3), dtype=np.float32)
    caust = (
        18.0 * np.sin(xx * 2 * math.pi / 64.0 + np.sin(yy * 2 * math.pi / 96.0) * 1.4)
        + 12.0 * np.cos(yy * 2 * math.pi / 48.0 - xx * 2 * math.pi / 128.0)
    )
    depth_grad = 26.0 * np.cos((xx - 256.0) * math.pi / 256.0) * np.cos((yy - 256.0) * math.pi / 256.0)
    base[:, :, 0] = 20.0 + caust * 0.72 - depth_grad * 0.55
    base[:, :, 1] = 148.0 + caust * 1.05 + depth_grad * 0.35
    base[:, :, 2] = 194.0 + caust * 0.78 + depth_grad * 0.75
    # Subtle turquoise lane/edge ripple highlights
    ripple = 10.0 * np.sin((xx * 3.0 + yy * 2.0) * 2 * math.pi / 192.0)
    base[:, :, 0] += ripple * 0.45
    base[:, :, 1] += ripple * 0.90
    base[:, :, 2] += ripple * 0.70
    _save_jpg(Image.fromarray(np.clip(base, 10, 238).astype(np.uint8)), "z2_pool_water.jpg")

    # 6. Max-Riegel-Halle weathered architectural precast concrete plinth panels (rain streaks & joints)
    im = Image.new("RGB", (1024, 256), (146, 148, 146))
    conc_var = np.linspace(0, 1023, 1024, dtype=np.float32)[None, :] / 1024.0 * 256.0
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 5.2, (256, 1024, 1))
    # Subtle vertical rain streaking & panel weathering bands
    vstreak = (7.0 * np.sin(conc_var * 2 * math.pi / 42.0) + 4.0 * np.cos(conc_var * 2 * math.pi / 17.0))
    arr[:, :, 0] += vstreak * 0.9
    arr[:, :, 1] += vstreak * 0.95
    arr[:, :, 2] += vstreak * 0.9
    arr[0:26, :, :] *= 0.88
    arr[226:256, :, :] *= 0.90
    im = Image.fromarray(np.clip(arr, 68, 198).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for px in range(0, 1024, 128):
        d.line([(px, 0), (px, 255)], fill=(98, 100, 98), width=4)
        d.line([(px + 4, 0), (px + 4, 255)], fill=(172, 174, 170), width=2)
    for py in (22, 126, 230):
        d.line([(0, py), (1023, py)], fill=(102, 104, 102), width=3)
    d.rectangle([0, 0, 1024, 22], fill=(86, 88, 92))
    d.rectangle([0, 228, 1024, 256], fill=(96, 98, 98))
    # Precast tie-hole dots
    for px in range(64, 1024, 128):
        for py in (66, 184):
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(78, 80, 80))
    _save_jpg(im, "z2_riegel_mural.jpg")

    # 7. THS terracotta-orange aluminum cassette panels (RAL 2004/2008) with crisp deep panel seams
    arr = np.full((512, 512, 3), [208.0, 76.0, 18.0], dtype=np.float32) + np_rng.normal(0.0, 2.4, (512, 512, 1))
    # Subtle panel-to-panel tonal variation per cassette module (128w x 64h)
    for py0 in range(0, 512, 64):
        for px0 in range(0, 512, 128):
            dv = rng.uniform(-7.0, 7.0)
            arr[py0 : py0 + 64, px0 : px0 + 128, 0] += dv
            arr[py0 : py0 + 64, px0 : px0 + 128, 1] += dv * 0.32
            arr[py0 : py0 + 64, px0 : px0 + 128, 2] += dv * 0.14
    # Gentle top-to-bottom anodized aluminum metallic sheen
    sheen = 12.0 * np.cos((yy - 256.0) * math.pi / 256.0)
    arr[:, :, 0] += sheen
    arr[:, :, 1] += sheen * 0.42
    arr[:, :, 2] += sheen * 0.18
    im = Image.fromarray(np.clip(arr, 0, 244).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for py in range(0, 512, 64):
        # Deep dark cassette shadow joint + crisp bright highlight lip
        d.rectangle([0, py, 511, py + 4], fill=(116, 34, 4))
        d.line([(0, py + 4), (511, py + 4)], fill=(236, 112, 52), width=1)
        d.line([(0, py - 1), (511, py - 1)], fill=(248, 148, 92), width=1)
    for px in range(0, 512, 128):
        d.rectangle([px, 0, px + 3, 511], fill=(120, 36, 5))
        d.line([(px + 4, 0), (px + 4, 511)], fill=(232, 106, 46), width=1)
        d.line([(px - 1, 0), (px - 1, 511)], fill=(242, 132, 76), width=1)
    _save_jpg(im, "z2_ths_orange_panel.jpg")

    # 8. Grundschule am Stadtpark warm golden-ochre modular HPL panel cladding (step_261_shot_1_gs_1.png!)
    arr = np.full((512, 512, 3), [198, 156, 54], dtype=np.float32) + np_rng.normal(0.0, 3.5, (512, 512, 1))
    im = Image.fromarray(np.clip(arr, 40, 232).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for py in range(0, 512, 64):
        d.line([(0, py), (511, py)], fill=(140, 108, 34), width=2)
    for px in range(0, 512, 128):
        d.line([(px, 0), (px, 511)], fill=(148, 114, 38), width=2)
    _save_jpg(im, "z2_gs_ochre_panel.jpg")

    # 9. AWO #29 Altenritter Strasse warm walnut-brown HPL wood-panel cladding (west/step_42.png!)
    wood_grain = (
        6.0 * np.sin(yy * 2 * math.pi / 18.0 + 0.4 * np.sin(xx * 2 * math.pi / 160.0))
        + 3.5 * np.sin(yy * 2 * math.pi / 7.0)
        + np_rng.normal(0.0, 2.8, (512, 512))
    )
    w_arr = np.zeros((512, 512, 3), dtype=np.float32)
    w_arr[:, :, 0] = 122.0 + wood_grain * 1.1
    w_arr[:, :, 1] = 79.0 + wood_grain * 0.8
    w_arr[:, :, 2] = 50.0 + wood_grain * 0.5
    im = Image.fromarray(np.clip(w_arr, 30, 185).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for py in range(0, 512, 85):
        d.line([(0, py), (511, py)], fill=(54, 34, 22), width=3)
    for px in range(0, 512, 170):
        d.line([(px, 0), (px, 511)], fill=(58, 36, 24), width=3)
    _save_jpg(im, "z2_awo_hpl_wood.jpg")

    # 10. Brown-green German sedum vegetated flat roof (Extensivbegruenung)
    sed = np.zeros((512, 512, 3), dtype=np.float32)
    mottle = (
        16.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 96.0)
        + 10.0 * np.sin((xx - yy) * 2 * math.pi / 48.0)
        + np_rng.normal(0.0, 14.0, (512, 512))
    )
    sed[:, :, 0] = 112.0 + mottle * 0.85
    sed[:, :, 1] = 104.0 + mottle * 0.75
    sed[:, :, 2] = 74.0 + mottle * 0.45
    _save_jpg(Image.fromarray(np.clip(sed, 48, 174).astype(np.uint8)), "z2_sedum_roof.jpg")

    # 11. Rooftop Solar PV Panel Array
    im = Image.new("RGB", (512, 512), (24, 34, 58))
    d = ImageDraw.Draw(im)
    pw, ph = 64, 128
    for r in range(512 // ph):
        for c in range(512 // pw):
            x0, y0 = c * pw, r * ph
            v = rng.randint(-6, 8)
            d.rectangle([x0 + 2, y0 + 2, x0 + pw - 3, y0 + ph - 3], fill=(22 + v, 36 + v, 68 + v))
            for cx in range(x0 + 16, x0 + pw, 16):
                d.line([(cx, y0 + 3), (cx, y0 + ph - 4)], fill=(48, 66, 98), width=1)
            for cy in range(y0 + 16, y0 + ph, 16):
                d.line([(x0 + 3, cy), (x0 + pw - 4, cy)], fill=(48, 66, 98), width=1)
            d.rectangle([x0, y0, x0 + pw - 1, y0 + ph - 1], outline=(168, 174, 182), width=2)
    _save_jpg(im, "z2_solar_pv.jpg")

    # 12. Opaque ribbed steel garage door + normal map (GarageDoorSteelDE - strictly 0 emission)
    im = Image.new("RGB", (256, 256), (218, 220, 222))
    d = ImageDraw.Draw(im)
    hg = np.full((256, 256), 0.65, dtype=np.float32)
    for ry in range(0, 256, 16):
        d.rectangle([0, ry, 255, ry + 11], fill=(224, 226, 228))
        d.rectangle([0, ry + 11, 255, ry + 14], fill=(162, 166, 170))
        d.line([(0, ry + 15), (255, ry + 15)], fill=(128, 132, 138), width=1)
        hg[ry + 11 : min(256, ry + 15), :] = 0.22
    d.rectangle([0, 0, 255, 255], outline=(104, 108, 114), width=6)
    _save_jpg(im, "z2_garage_ribbed.jpg")
    _height_to_normal_jpg(hg, "z2_garage_ribbed_nor.jpg", strength=2.5)

    # 13. Red-terracotta tartan sports court with crisp white lines
    arr = np.full((512, 512, 3), [124, 44, 46], dtype=np.float32) + np_rng.normal(0.0, 5.0, (512, 512, 1))
    im = Image.fromarray(np.clip(arr, 90, 178).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([28, 28, 484, 484], outline=(238, 238, 234), width=5)
    d.line([(28, 256), (484, 256)], fill=(238, 238, 234), width=4)
    d.ellipse([204, 204, 308, 308], outline=(238, 238, 234), width=4)
    d.arc([168, 28, 344, 148], 0, 180, fill=(238, 238, 234), width=4)
    d.arc([168, 364, 344, 484], 180, 360, fill=(238, 238, 234), width=4)
    _save_jpg(im, "z2_tartan_court.jpg")

    # 13b. Weathered aged exposed concrete for spiral pedestrian overpass (rain streaks & dark soffit staining)
    ov_base = np.zeros((512, 512, 3), dtype=np.float32)
    streak = (
        10.5 * np.sin(xx * 2 * math.pi / 23.0 + 0.6 * np.sin(yy * 2 * math.pi / 160.0))
        + 6.5 * np.cos(xx * 2 * math.pi / 9.0)
        + np_rng.normal(0.0, 6.5, (512, 512))
    )
    rain_drip = np.clip(np.sin(xx * 2 * math.pi / 64.0) * np.cos(yy * 2 * math.pi / 180.0), 0.0, 1.0) ** 2
    soffit_dark = np.clip(1.0 - np.abs((yy - 60.0) / 170.0), 0.0, 1.0) ** 1.5
    moss_band = np.clip(1.0 - np.abs((yy - 390.0) / 135.0), 0.0, 1.0) ** 1.35
    moss_patch = np.clip(
        0.55 + 0.45 * np.sin(xx * 2 * math.pi / 96.0) * np.cos(yy * 2 * math.pi / 72.0),
        0.0,
        1.0,
    )
    moss = moss_band * moss_patch
    ov_base[:, :, 0] = 128.0 + streak * 0.95 - moss * 26.0 - rain_drip * 18.0 - soffit_dark * 34.0
    ov_base[:, :, 1] = 131.0 + streak * 0.95 - moss * 10.0 - rain_drip * 17.0 - soffit_dark * 33.0
    ov_base[:, :, 2] = 125.0 + streak * 0.85 - moss * 34.0 - rain_drip * 16.0 - soffit_dark * 30.0
    im_ov = Image.fromarray(np.clip(ov_base, 44, 188).astype(np.uint8))
    d_ov = ImageDraw.Draw(im_ov)
    for px in range(0, 512, 128):
        d_ov.line([(px, 0), (px, 511)], fill=(84, 88, 82), width=3)
        d_ov.line([(px + 3, 0), (px + 3, 511)], fill=(158, 162, 154), width=1)
    for py in range(0, 512, 128):
        d_ov.line([(0, py), (511, py)], fill=(88, 92, 86), width=3)
        d_ov.line([(0, py + 3), (511, py + 3)], fill=(154, 158, 150), width=1)
    _save_jpg(im_ov, "z2_overpass_concrete_moss.jpg")

    # 13c. Rich sunlit warm sandy-buff/golden-cream interlocking concrete brick pavers + normal map for THS promenade (step_257_shot_2!)
    bw_p, bh_p = 32, 16
    p_base = np.zeros((512, 512, 3), dtype=np.float32)
    h_pave = np.full((512, 512), 0.72, dtype=np.float32)
    p_base[:, :, 0] = 222.0
    p_base[:, :, 1] = 195.0
    p_base[:, :, 2] = 142.0
    for row_i, py0 in enumerate(range(0, 512, bh_p)):
        x_shift = (row_i % 2) * (bw_p // 2)
        for col_i in range(-1, 512 // bw_p + 2):
            px0 = col_i * bw_p + x_shift
            px1 = px0 + bw_p
            py1 = py0 + bh_p
            x_a, x_b = max(0, px0 + 1), min(512, px1 - 1)
            y_a, y_b = max(0, py0 + 1), min(512, py1 - 1)
            if x_b > x_a and y_b > y_a:
                jitter = rng.uniform(-8.5, 8.5)
                warm = rng.uniform(-3.5, 5.0)
                p_base[y_a:y_b, x_a:x_b, 0] = 223.0 + jitter + warm
                p_base[y_a:y_b, x_a:x_b, 1] = 196.0 + jitter + warm * 0.65
                p_base[y_a:y_b, x_a:x_b, 2] = 143.0 + jitter - warm * 0.35
                h_pave[y_a:y_b, x_a:x_b] = 0.76 + rng.uniform(-0.04, 0.04)
            # Crisp warm-sand mortar joint lines so individual running-bond pavers read clearly in foreground!
            if 0 <= py0 < 512:
                p_base[py0 : min(512, py0 + 2), max(0, px0) : min(512, px1)] = [148.0, 124.0, 86.0]
                h_pave[py0 : min(512, py0 + 2), max(0, px0) : min(512, px1)] = 0.20
            if 0 <= px0 < 512:
                p_base[y_a:y_b, px0 : min(512, px0 + 2)] = [150.0, 126.0, 88.0]
                h_pave[y_a:y_b, px0 : min(512, px0 + 2)] = 0.22
    p_base += np_rng.normal(0.0, 2.8, (512, 512, 3))
    _save_jpg(Image.fromarray(np.clip(p_base, 95, 246).astype(np.uint8)), "z2_promenade_buff_pavers.jpg")
    _height_to_normal_jpg(h_pave, "z2_promenade_buff_pavers_nor.jpg", strength=2.3)

    # 13d. Cool weathered grey German granite 2-row sett gutter (Rinnstein) + normal map (west/step_12.png foreground!)
    gs_base = np.full((256, 256, 3), [132.0, 134.0, 137.0], dtype=np.float32)
    h_gsett = np.full((256, 256), 0.72, dtype=np.float32)
    sw_g, sh_g = 32, 32
    for r_g, gy0 in enumerate(range(0, 256, sh_g)):
        gx_off = (r_g % 2) * (sw_g // 2)
        for c_g in range(-1, 256 // sw_g + 2):
            gx0 = c_g * sw_g + gx_off
            gx1, gy1 = gx0 + sw_g, gy0 + sh_g
            xa, xb = max(0, gx0 + 2), min(256, gx1 - 2)
            ya, yb = max(0, gy0 + 2), min(256, gy1 - 2)
            if xb > xa and yb > ya:
                v_j = rng.uniform(-14.0, 14.0)
                c_j = rng.uniform(-2.5, 3.0)
                gs_base[ya:yb, xa:xb, 0] = 136.0 + v_j - c_j * 0.4
                gs_base[ya:yb, xa:xb, 1] = 138.0 + v_j
                gs_base[ya:yb, xa:xb, 2] = 141.0 + v_j + c_j
                h_gsett[ya:yb, xa:xb] = 0.78 + rng.uniform(-0.05, 0.05)
            if 0 <= gy0 < 256:
                gs_base[gy0 : min(256, gy0 + 3), max(0, gx0) : min(256, gx1)] = [74.0, 76.0, 78.0]
                h_gsett[gy0 : min(256, gy0 + 3), max(0, gx0) : min(256, gx1)] = 0.18
            if 0 <= gx0 < 256:
                gs_base[ya:yb, gx0 : min(256, gx0 + 3)] = [76.0, 78.0, 80.0]
                h_gsett[ya:yb, gx0 : min(256, gx0 + 3)] = 0.20
    gs_base += np_rng.normal(0.0, 4.2, (256, 256, 3))
    _save_jpg(Image.fromarray(np.clip(gs_base, 50, 205).astype(np.uint8)), "z2_granite_sett_grey.jpg")
    _height_to_normal_jpg(h_gsett, "z2_granite_sett_grey_nor.jpg", strength=2.5)

    # 13e. Baked dark architectural daytime glass copy of shared window_atlas_de.jpg (Blender 5.3 glTF ignores ShaderNodeMix!)
    shared_win_atlas = "/home/user/Documents/driving-simulator.blend/docs/game_assets/textures/window_atlas_de.jpg"
    if os.path.exists(shared_win_atlas):
        w_im = Image.open(shared_win_atlas).convert("RGB")
        if max(w_im.size) > 512:
            w_im = w_im.resize((512, 512), Image.Resampling.LANCZOS)
        w_arr = np.array(w_im, dtype=np.float32)
        # Bake deep architectural charcoal-blue daytime glass tone while preserving interior mullion/blind contrast
        w_arr[:, :, 0] = np.clip((w_arr[:, :, 0] - 28.0) * 0.40 + 14.0, 10.0, 145.0)
        w_arr[:, :, 1] = np.clip((w_arr[:, :, 1] - 26.0) * 0.44 + 18.0, 12.0, 155.0)
        w_arr[:, :, 2] = np.clip((w_arr[:, :, 2] - 22.0) * 0.50 + 24.0, 16.0, 172.0)
        _save_jpg(Image.fromarray(w_arr.astype(np.uint8)), "z2_tha7_windows_dark.jpg", quality=85)

    # 14. Crisp Z2 Signage & StVO Atlas (1024x1024 RGB PNG, ZERO Cyrillic!)
    im = Image.new("RGB", (1024, 1024), (222, 224, 226))
    d = ImageDraw.Draw(im)

    def px_box(key):
        u0, v0, u1, v1 = Z2_SIGN_UVS[key]
        return (
            int(round(u0 * 1024)),
            int(round((1.0 - v1) * 1024)),
            int(round(u1 * 1024)),
            int(round((1.0 - v0) * 1024)),
        )

    # AquaPark Baunatal
    bx = px_box("aquapark_fascia")
    d.rectangle(bx, fill=(22, 92, 168), outline=(235, 242, 248), width=5)
    _draw_centered(d, (bx[0], bx[1] + 6, bx[2], bx[1] + 92), "AquaPark", _font(58), (250, 252, 255))
    _draw_centered(d, (bx[0], bx[1] + 92, bx[2], bx[3] - 6), "BAUNATAL", _font(32), (146, 224, 250))

    # Max-Riegel-Halle
    bx = px_box("max_riegel_fascia")
    d.rectangle(bx, fill=(44, 48, 54), outline=(196, 200, 204), width=4)
    _draw_centered(d, bx, "Max-Riegel-Halle", _font(44), (242, 244, 246))

    # KSV Sportwelt
    bx = px_box("ksv_fascia")
    d.rectangle(bx, fill=(244, 246, 248), outline=(186, 24, 30), width=5)
    d.rectangle([bx[0] + 10, bx[1] + 14, bx[0] + 108, bx[3] - 14], fill=(186, 24, 30))
    _draw_centered(d, (bx[0] + 10, bx[1] + 14, bx[0] + 108, bx[3] - 14), "KSV", _font(42), (252, 252, 252))
    _draw_centered(d, (bx[0] + 114, bx[1] + 4, bx[2] - 8, bx[1] + 74), "BAUNATAL", _font(38), (22, 26, 32))
    _draw_centered(d, (bx[0] + 114, bx[1] + 72, bx[2] - 8, bx[3] - 4), "Sportwelt", _font(34), (186, 24, 30))

    # Rundsporthalle Baunatal
    bx = px_box("rundsporthalle")
    d.rectangle(bx, fill=(172, 22, 28), outline=(242, 242, 242), width=4)
    _draw_centered(d, bx, "Rundsporthalle Baunatal", _font(32), (250, 250, 250))

    # Grundschule am Stadtpark
    bx = px_box("grundschule")
    d.rectangle(bx, fill=(198, 156, 54))
    _draw_centered(d, (bx[0], bx[1] + 12, bx[2], bx[1] + 78), "Grundschule", _font(42), (38, 34, 28))
    _draw_centered(d, (bx[0], bx[1] + 78, bx[2], bx[3] - 10), "am Stadtpark", _font(40), (38, 34, 28))

    # THS corner lettering
    bx = px_box("ths_corner")
    d.rectangle(bx, fill=(218, 86, 22))
    _draw_centered(d, bx, "THS", _font(86), (250, 250, 248))

    # AWO Quartier 29b
    bx = px_box("awo_quartier")
    d.rectangle(bx, fill=(246, 246, 244), outline=(196, 28, 34), width=5)
    _draw_centered(d, (bx[0], bx[1] + 8, bx[2], bx[1] + 86), "AWO", _font(54), (196, 28, 34))
    _draw_centered(d, (bx[0], bx[1] + 86, bx[2], bx[3] - 8), "Quartier 29b", _font(26), (42, 46, 52))

    # EAM EV Fast-Charger Totem
    bx = px_box("eam_totem")
    d.rectangle(bx, fill=(42, 148, 72), outline=(244, 248, 244), width=5)
    _draw_centered(d, (bx[0], bx[1] + 10, bx[2], bx[1] + 86), "EAM", _font(56), (252, 252, 252))
    _draw_centered(d, (bx[0], bx[1] + 88, bx[2], bx[3] - 8), "LADESTATION", _font(22), (222, 252, 224))

    # Johanniter-Kita
    bx = px_box("kita_sign")
    d.rectangle(bx, fill=(248, 248, 246), outline=(196, 30, 36), width=4)
    _draw_centered(d, (bx[0], bx[1] + 10, bx[2], bx[1] + 78), "Johanniter", _font(32), (196, 30, 36))
    _draw_centered(d, (bx[0], bx[1] + 78, bx[2], bx[3] - 10), "Kita Stadtpark", _font(24), (38, 42, 48))

    # Street nameplates
    for key, txt in [("altenritter_plate", "Altenritter Str."), ("stadtpark_plate", "Am Stadtpark")]:
        bx = px_box(key)
        d.rectangle(bx, fill=(248, 248, 246), outline=(22, 24, 28), width=6)
        _draw_centered(d, bx, txt, _font(26), (18, 20, 22))

    # Baunatal Partnerstadt blue EU & white cities sign (crisp EU stars upper plaque + legible partner-cities lower plaque!)
    bx = px_box("partnerstadt_sign")
    bx_w = bx[2] - bx[0]
    bx_h = bx[3] - bx[1]
    mid_y = bx[1] + int(bx_h * 0.48)
    d.rectangle(bx, fill=(14, 78, 172), outline=(244, 248, 252), width=5)
    d.rectangle([bx[0] + 5, bx[1] + 5, bx[2] - 5, mid_y], fill=(14, 78, 172))
    _draw_centered(d, (bx[0], bx[1] + 4, bx[2], bx[1] + 32), "Stadt Baunatal", _font(21), (250, 252, 255))
    cx_p, cy_p = (bx[0] + bx[2]) // 2, bx[1] + 68
    # Full 12 yellow EU stars circle in upper blue plaque
    for si in range(12):
        ang = 2 * math.pi * si / 12.0 - math.pi / 2.0
        sx = int(cx_p + math.cos(ang) * 27)
        sy = int(cy_p + math.sin(ang) * 27)
        d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(252, 214, 24))
    _draw_centered(d, (bx[0], cy_p - 12, bx[2], cy_p + 16), "EU", _font(20), (252, 214, 24))
    # Lower white partner-cities plaque with crisp legible German/French/Czech city names
    d.rectangle([bx[0] + 4, mid_y, bx[2] - 4, bx[3] - 4], fill=(246, 246, 244))
    d.line([(bx[0] + 4, mid_y), (bx[2] - 4, mid_y)], fill=(16, 76, 162), width=4)
    _draw_centered(d, (bx[0], mid_y + 2, bx[2], mid_y + 27), "Partnerstaedte", _font(19), (16, 72, 158))
    for li, city in enumerate(["Vire (FR)", "Sangerhausen", "San Sebastian", "Vrchlabi (CZ)"]):
        _draw_centered(d, (bx[0] + 2, mid_y + 30 + li * 21, bx[2] - 2, mid_y + 49 + li * 21), city, _font(17, bold=False), (22, 28, 36))

    # KSV Baunatal Sportwelt modern photorealistic fitness/gym poster texture (NO stick-figure clipart!)
    bx = px_box("ksv_banner")
    bw_k = bx[2] - bx[0]
    bh_k = bx[3] - bx[1]
    split_x = bx[0] + int(bw_k * 0.34)
    # Left clean white & charcoal athletic branding column with bold typography + KSV Baunatal crest
    d.rectangle([bx[0], bx[1], split_x, bx[3]], fill=(244, 246, 248))
    d.rectangle([bx[0], bx[1], split_x, bx[1] + 36], fill=(24, 30, 38))
    _draw_centered(d, (bx[0], bx[1] + 1, split_x, bx[1] + 35), "KSV BAUNATAL", _font(20), (250, 252, 255))
    d.rectangle([bx[0], bx[1] + 36, split_x, bx[3] - 36], fill=(242, 244, 247))
    d.text((bx[0] + 16, bx[1] + 48), "fuer", font=_font(22, bold=False), fill=(54, 62, 72))
    d.rectangle([bx[0] + 14, bx[1] + 78, split_x - 10, bx[1] + 152], fill=(26, 32, 40))
    d.text((bx[0] + 22, bx[1] + 84), "DEINE", font=_font(22), fill=(250, 252, 254))
    d.text((bx[0] + 22, bx[1] + 112), "GESUNDHEIT", font=_font(18), fill=(250, 252, 254))
    # Crisp KSV Baunatal red-white-black shield crest (centered cleanly)
    sh_cx, sh_cy = bx[0] + bw_k * 0.17, bx[1] + 184
    d.polygon([(sh_cx - 30, sh_cy - 24), (sh_cx + 30, sh_cy - 24), (sh_cx + 25, sh_cy + 12), (sh_cx, sh_cy + 34), (sh_cx - 25, sh_cy + 12)],
              fill=(250, 250, 250), outline=(32, 38, 44), width=4)
    d.polygon([(sh_cx - 22, sh_cy + 4), (sh_cx + 22, sh_cy - 16), (sh_cx + 19, sh_cy + 8), (sh_cx, sh_cy + 27)], fill=(198, 24, 30))
    _draw_centered(d, (sh_cx - 24, sh_cy - 22, sh_cx + 24, sh_cy + 2), "KSV", _font(16), (24, 28, 34))
    d.rectangle([bx[0], bx[3] - 36, split_x, bx[3]], fill=(198, 24, 30))
    _draw_centered(d, (bx[0], bx[3] - 35, split_x, bx[3] - 1), "SPORTWELT", _font(20), (252, 252, 252))

    # Right 66% photorealistic dark dramatic studio gym poster composition (high-contrast athletic silhouette & warm rim light!)
    for py_b in range(bx[1], bx[3]):
        t_v = (py_b - bx[1]) / max(1.0, float(bh_k))
        # Dark architectural gym interior gradient: cool slate top -> deep warm charcoal floor
        rc_bg = int(54 - 28 * t_v + 18 * math.sin(t_v * math.pi))
        gc_bg = int(66 - 34 * t_v + 16 * math.sin(t_v * math.pi))
        bc_bg = int(78 - 38 * t_v + 14 * math.sin(t_v * math.pi))
        d.line([(split_x, py_b), (bx[2], py_b)], fill=(rc_bg, gc_bg, bc_bg), width=1)
    # Dramatic bright gym window light shafts & vertical architectural window mullions
    d.polygon([(split_x + 12, bx[1] + 10), (split_x + 128, bx[1] + 10), (split_x + 76, bx[3] - 24), (split_x + 2, bx[1] + 240)], fill=(118, 142, 162))
    d.polygon([(split_x + 132, bx[1] + 10), (split_x + 204, bx[1] + 10), (split_x + 156, bx[3] - 24), (split_x + 92, bx[3] - 24)], fill=(86, 106, 124))
    # Horizontal / vertical structural steel window frames
    for wx_m in (split_x + 88, split_x + 162, split_x + 224):
        d.rectangle([wx_m, bx[1] + 6, wx_m + 5, bx[3] - 6], fill=(24, 28, 34))
    for wy_m in (bx[1] + 78, bx[1] + 156, bx[1] + 228):
        d.rectangle([split_x + 4, wy_m, bx[2] - 4, wy_m + 4], fill=(24, 28, 34))
    # Warm golden spotlight highlight halo behind athletic silhouette
    for rad_h in range(92, 0, -8):
        t_h = 1.0 - rad_h / 92.0
        ch_r = int(72 + 105 * t_h)
        ch_g = int(58 + 74 * t_h)
        ch_b = int(52 + 42 * t_h)
        d.ellipse([split_x + 138 - rad_h, bx[1] + 46 - int(rad_h * 0.7), split_x + 138 + rad_h, bx[1] + 46 + int(rad_h * 0.7)],
                  fill=(ch_r, ch_g, ch_b))
    # Realistic athletic runner/sprinter silhouette with rim lighting (photo-style smooth polygons, NO stick figures!)
    sp_x, sp_y = split_x + int((bx[2] - split_x) * 0.54), bx[1] + int(bh_k * 0.42)
    # Sculpted dark athletic torso tilted forward in sprint stride
    d.polygon([(sp_x - 16, sp_y + 2), (sp_x + 12, sp_y - 6), (sp_x + 26, sp_y + 30), (sp_x + 10, sp_y + 54), (sp_x - 16, sp_y + 46)], fill=(22, 26, 34))
    # Athletic shoulders & swinging arms
    d.polygon([(sp_x - 12, sp_y + 4), (sp_x - 38, sp_y + 22), (sp_x - 52, sp_y + 48), (sp_x - 44, sp_y + 52), (sp_x - 26, sp_y + 30), (sp_x + 4, sp_y + 18)], fill=(32, 38, 48))
    d.polygon([(sp_x + 8, sp_y + 6), (sp_x + 30, sp_y - 4), (sp_x + 48, sp_y + 14), (sp_x + 42, sp_y + 20), (sp_x + 26, sp_y + 8), (sp_x + 6, sp_y + 18)], fill=(26, 32, 42))
    # Dynamic running legs (deep charcoal compression tights + vivid red-orange shoe accents)
    d.polygon([(sp_x - 10, sp_y + 44), (sp_x + 8, sp_y + 50), (sp_x - 14, sp_y + 96), (sp_x - 34, sp_y + 122), (sp_x - 46, sp_y + 114), (sp_x - 26, sp_y + 86)], fill=(20, 24, 30))
    d.polygon([(sp_x + 8, sp_y + 46), (sp_x + 24, sp_y + 38), (sp_x + 46, sp_y + 82), (sp_x + 20, sp_y + 116), (sp_x + 8, sp_y + 108), (sp_x + 26, sp_y + 78)], fill=(24, 28, 36))
    # Red-orange athletic accent stripe & shoes
    d.line([(sp_x - 20, sp_y + 18), (sp_x + 14, sp_y + 34)], fill=(212, 48, 34), width=5)
    d.polygon([(sp_x - 46, sp_y + 112), (sp_x - 62, sp_y + 120), (sp_x - 58, sp_y + 128), (sp_x - 34, sp_y + 120)], fill=(214, 62, 28))
    d.polygon([(sp_x + 10, sp_y + 108), (sp_x + 18, sp_y + 116), (sp_x + 38, sp_y + 128), (sp_x + 24, sp_y + 120)], fill=(214, 62, 28))
    # Rim highlight along back & shoulder
    d.line([(sp_x - 14, sp_y + 4), (sp_x - 12, sp_y + 42)], fill=(176, 164, 138), width=3)
    # Warm blurred foreground kettlebell/dumbbell silhouette bottom-right for depth
    d.ellipse([split_x + 178, bx[3] - 42, split_x + 246, bx[3] + 26], fill=(18, 22, 28))
    # Bold white uppercase headline strip across top-right of gym poster
    d.rectangle([split_x + 6, bx[1] + 10, bx[2] - 6, bx[1] + 42], fill=(20, 26, 34))
    _draw_centered(d, (split_x + 8, bx[1] + 11, bx[2] - 8, bx[1] + 41), "FIT & AKTIV IM SPORTWELT", _font(16), (246, 248, 250))
    # Photographic depth-of-field & natural studio lighting vignette across the photo half
    photo_crop = im.crop((split_x + 1, bx[1] + 2, bx[2] - 2, bx[3] - 2)).filter(ImageFilter.GaussianBlur(radius=0.85))
    ph_arr = np.array(photo_crop, dtype=np.float32)
    ph_h, ph_w = ph_arr.shape[:2]
    vig_y, vig_x = np.mgrid[0:ph_h, 0:ph_w]
    warm_light = 1.06 - 0.16 * (vig_y / max(1.0, float(ph_h))) + 0.04 * np.sin(vig_x * math.pi / max(1.0, float(ph_w)))
    ph_arr[:, :, 0] = np.clip(ph_arr[:, :, 0] * warm_light, 14, 246)
    ph_arr[:, :, 1] = np.clip(ph_arr[:, :, 1] * (warm_light * 0.99), 14, 244)
    ph_arr[:, :, 2] = np.clip(ph_arr[:, :, 2] * (warm_light * 0.97), 14, 242)
    im.paste(Image.fromarray(ph_arr.astype(np.uint8)), (split_x + 1, bx[1] + 2))
    d = ImageDraw.Draw(im)
    # Outer silver banner tarpaulin grommet border
    d.rectangle(bx, outline=(156, 162, 168), width=4)

    # Red-heart AWO facade logo on crisp white stucco (#29 Altenritter Strasse, west/step_42.png!)
    bx = px_box("awo_logo")
    d.rectangle(bx, fill=(242, 242, 238))
    cx_a, cy_a = (bx[0] + bx[2]) // 2, (bx[1] + bx[3]) // 2 - 8
    d.arc([cx_a - 54, cy_a - 44, cx_a + 4, cy_a + 18], 170, 355, fill=(198, 28, 38), width=8)
    d.arc([cx_a - 4, cy_a - 44, cx_a + 54, cy_a + 18], 185, 10, fill=(198, 28, 38), width=8)
    d.line([(cx_a - 52, cy_a - 8), (cx_a - 12, cy_a + 48)], fill=(198, 28, 38), width=8)
    _draw_centered(d, (bx[0] + 16, cy_a - 14, bx[2] - 8, cy_a + 42), "AWO", _font(40), (32, 54, 96))

    # StVO Zone 30 white square sign (03_center.../step_50_shot_3.png!)
    bx = px_box("zone30_sign")
    d.rectangle(bx, fill=(248, 248, 246), outline=(32, 34, 38), width=4)
    cx_z, cy_z = (bx[0] + bx[2]) // 2, (bx[1] + bx[3]) // 2 - 14
    d.ellipse([cx_z - 46, cy_z - 46, cx_z + 46, cy_z + 46], fill=(214, 28, 28))
    d.ellipse([cx_z - 33, cy_z - 33, cx_z + 33, cy_z + 33], fill=(248, 248, 246))
    _draw_centered(d, (cx_z - 32, cy_z - 32, cx_z + 32, cy_z + 32), "30", _font(36), (20, 22, 24))
    _draw_centered(d, (bx[0], bx[3] - 34, bx[2], bx[3] - 6), "ZONE", _font(22), (20, 22, 24))

    # Bus H
    bx = px_box("bus_h")
    d.rectangle(bx, fill=(242, 202, 24), outline=(18, 114, 48), width=9)
    _draw_centered(d, bx, "H", _font(96), (18, 114, 48))

    # P4 Rundsporthalle Parking Sign (matched 1:1 to step_50_shot_3.png right corner!)
    bx = px_box("p4_sign")
    d.rectangle(bx, fill=(16, 76, 166), outline=(246, 248, 250), width=5)
    p4_div_y = bx[1] + int((bx[3] - bx[1]) * 0.66)
    d.text((bx[0] + 20, bx[1] + 8), "P", font=_font(74), fill=(250, 252, 255))
    d.text((bx[0] + 76, bx[1] + 34), "4", font=_font(48), fill=(250, 252, 255))
    d.line([(bx[0] + 10, p4_div_y), (bx[2] - 10, p4_div_y)], fill=(238, 244, 252), width=3)
    _draw_centered(d, (bx[0] + 4, p4_div_y + 2, bx[2] - 4, bx[3] - 4), "Rundsporthalle", _font(15), (248, 250, 255))

    # Blue P Sign (StVO 314)
    bx = px_box("z314_p")
    d.rectangle(bx, fill=(18, 78, 168), outline=(246, 248, 250), width=5)
    _draw_centered(d, bx, "P", _font(92), (250, 250, 252))

    # Crosswalk Z350
    bx = px_box("z350_walk")
    d.rectangle(bx, fill=(18, 78, 168), outline=(246, 248, 250), width=5)
    cx = (bx[0] + bx[2]) // 2
    d.polygon([(cx, bx[1] + 16), (bx[2] - 14, bx[3] - 14), (bx[0] + 14, bx[3] - 14)], fill=(248, 248, 246))
    for k in range(5):
        zx = bx[0] + 24 + k * 16
        d.rectangle([zx, bx[3] - 32, zx + 9, bx[3] - 18], fill=(22, 24, 26))

    # Bus timetable vitrine
    bx = px_box("timetable")
    d.rectangle(bx, fill=(242, 242, 238), outline=(56, 60, 66), width=4)
    d.rectangle([bx[0] + 6, bx[1] + 6, bx[2] - 6, bx[1] + 36], fill=(22, 114, 52))
    _draw_centered(d, (bx[0] + 6, bx[1] + 6, bx[2] - 6, bx[1] + 36), "NVV 61", _font(20), (248, 248, 248))
    for ly in range(bx[1] + 48, bx[3] - 10, 12):
        d.line([(bx[0] + 12, ly), (bx[2] - 12, ly)], fill=(120, 124, 130), width=3)

    # StVO Zeichen 101 (!) danger triangle
    bx = px_box("z101_danger")
    d.rectangle(bx, fill=(236, 238, 240))
    cx = (bx[0] + bx[2]) // 2
    d.polygon([(cx, bx[1] + 8), (bx[2] - 10, bx[3] - 36), (bx[0] + 10, bx[3] - 36)], fill=(214, 26, 26))
    d.polygon([(cx, bx[1] + 26), (bx[2] - 25, bx[3] - 46), (bx[0] + 25, bx[3] - 46)], fill=(248, 248, 246))
    _draw_centered(d, (cx - 20, bx[1] + 36, cx + 20, bx[3] - 46), "!", _font(48), (18, 20, 22))
    d.rectangle([bx[0] + 12, bx[3] - 32, bx[2] - 12, bx[3] - 6], fill=(248, 248, 246), outline=(28, 30, 34), width=2)
    _draw_centered(d, (bx[0] + 12, bx[3] - 32, bx[2] - 12, bx[3] - 6), "ACHTUNG", _font(16), (20, 22, 24))

    # Red-white bollard stripes
    bx = px_box("bollard_rw")
    d.rectangle(bx, fill=(246, 246, 246))
    h_b = bx[3] - bx[1]
    d.rectangle([bx[0], bx[1] + int(h_b * 0.15), bx[2], bx[1] + int(h_b * 0.35)], fill=(210, 28, 28))
    d.rectangle([bx[0], bx[1] + int(h_b * 0.55), bx[2], bx[1] + int(h_b * 0.75)], fill=(210, 28, 28))

    # Dedicated crisp 512px partnerstadt & KSV banner textures (since compactor caps atlas at 512 -> small sub-rects blur)
    def _render_partnerstadt_512():
        im_p = Image.new("RGB", (512, 512), (244, 246, 248))
        dp = ImageDraw.Draw(im_p)
        bx = (0, 0, 512, 512)
        mid_y = int(512 * 0.48)
        dp.rectangle(bx, fill=(14, 78, 172), outline=(244, 248, 252), width=8)
        dp.rectangle([6, 6, 506, mid_y], fill=(14, 78, 172))
        _draw_centered(dp, (0, 8, 512, 74), "Stadt Baunatal", _font(54), (250, 252, 255))
        cx_p, cy_p = 256, 174
        for si in range(12):
            ang = 2 * math.pi * si / 12.0 - math.pi / 2.0
            sx = int(cx_p + math.cos(ang) * 66)
            sy = int(cy_p + math.sin(ang) * 66)
            dp.ellipse([sx - 10, sy - 10, sx + 10, sy + 10], fill=(252, 214, 24))
        _draw_centered(dp, (0, cy_p - 34, 512, cy_p + 34), "EU", _font(52), (252, 214, 24))
        dp.rectangle([8, mid_y, 504, 504], fill=(246, 246, 244))
        dp.line([(8, mid_y), (504, mid_y)], fill=(16, 76, 162), width=8)
        _draw_centered(dp, (0, mid_y + 4, 512, mid_y + 62), "Partnerstaedte", _font(44), (16, 72, 158))
        for li, city in enumerate(["Vire (FR)", "Sangerhausen", "San Sebastian", "Vrchlabi (CZ)"]):
            y0 = mid_y + 66 + li * 48
            _draw_centered(dp, (6, y0, 506, y0 + 46), city, _font(38, bold=False), (22, 28, 36))
        return im_p

    def _render_ksv_banner_512():
        im_k = Image.new("RGB", (768, 512), (20, 38, 52))
        dk = ImageDraw.Draw(im_k)
        bw_k, bh_k = 768, 512
        split_x = int(bw_k * 0.30)
        dk.rectangle([0, 0, split_x, bh_k], fill=(18, 44, 62))
        dk.rectangle([0, 0, split_x, 82], fill=(12, 26, 38))
        _draw_centered(dk, (0, 2, split_x, 78), "KSV BAUNATAL", _font(40), (250, 252, 255))
        dk.text((24, 104), "fuer", font=_font(42, bold=False), fill=(214, 226, 236))
        dk.rectangle([20, 160, split_x - 16, 314], fill=(8, 14, 22))
        dk.text((30, 170), "DEINE", font=_font(44), fill=(250, 252, 254))
        dk.text((30, 234), "GESUNDHEIT", font=_font(34), fill=(250, 252, 254))
        sh_cx, sh_cy = split_x // 2, 392
        dk.polygon([(sh_cx - 58, sh_cy - 46), (sh_cx + 58, sh_cy - 46), (sh_cx + 48, sh_cy + 24), (sh_cx, sh_cy + 64), (sh_cx - 48, sh_cy + 24)],
                   fill=(250, 250, 250), outline=(32, 38, 44), width=7)
        dk.polygon([(sh_cx - 42, sh_cy + 8), (sh_cx + 42, sh_cy - 30), (sh_cx + 36, sh_cy + 16), (sh_cx, sh_cy + 52)], fill=(198, 24, 30))
        _draw_centered(dk, (sh_cx - 44, sh_cy - 42, sh_cx + 44, sh_cy + 4), "KSV", _font(30), (24, 28, 34))
        dk.rectangle([0, bh_k - 72, split_x, bh_k], fill=(198, 24, 30))
        _draw_centered(dk, (0, bh_k - 70, split_x, bh_k - 2), "SPORTWELT", _font(36), (252, 252, 252))
        # Dark dramatic studio gym poster on right
        for py_b in range(bh_k):
            t_v = py_b / float(bh_k)
            rc_bg = int(52 - 26 * t_v + 20 * math.sin(t_v * math.pi))
            gc_bg = int(64 - 32 * t_v + 18 * math.sin(t_v * math.pi))
            bc_bg = int(78 - 38 * t_v + 16 * math.sin(t_v * math.pi))
            dk.line([(split_x, py_b), (bw_k, py_b)], fill=(rc_bg, gc_bg, bc_bg), width=1)
        # Bright gym window light shafts & mullions
        dk.polygon([(split_x + 24, 16), (split_x + 206, 16), (split_x + 130, bh_k - 32), (split_x + 8, 360)], fill=(116, 140, 160))
        dk.polygon([(split_x + 216, 16), (split_x + 326, 16), (split_x + 256, bh_k - 32), (split_x + 148, bh_k - 32)], fill=(84, 104, 122))
        for wx_m in (split_x + 142, split_x + 256, split_x + 350):
            dk.rectangle([wx_m, 10, wx_m + 8, bh_k - 10], fill=(22, 26, 32))
        for wy_m in (118, 248, 366):
            dk.rectangle([split_x + 6, wy_m, bw_k - 6, wy_m + 6], fill=(22, 26, 32))
        # Warm golden spotlight halo
        for rad_h in range(128, 0, -8):
            t_h = 1.0 - rad_h / 128.0
            ch_r = int(74 + 112 * t_h)
            ch_g = int(60 + 78 * t_h)
            ch_b = int(54 + 44 * t_h)
            dk.ellipse([split_x + 196 - rad_h, 108 - int(rad_h * 0.72), split_x + 196 + rad_h, 108 + int(rad_h * 0.72)],
                       fill=(ch_r, ch_g, ch_b))
        # Photorealistic athletic sprinter silhouette with rim lighting
        sp_x, sp_y = split_x + 196, 128
        dk.polygon([(sp_x - 24, sp_y + 2), (sp_x + 18, sp_y - 8), (sp_x + 38, sp_y + 44), (sp_x + 16, sp_y + 78), (sp_x - 22, sp_y + 66)], fill=(20, 24, 32))
        dk.polygon([(sp_x - 18, sp_y + 6), (sp_x - 56, sp_y + 30), (sp_x - 76, sp_y + 70), (sp_x - 64, sp_y + 76), (sp_x - 40, sp_y + 44), (sp_x + 6, sp_y + 26)], fill=(30, 36, 46))
        dk.polygon([(sp_x + 12, sp_y + 8), (sp_x + 44, sp_y - 6), (sp_x + 70, sp_y + 22), (sp_x + 62, sp_y + 30), (sp_x + 38, sp_y + 12), (sp_x + 10, sp_y + 26)], fill=(24, 30, 40))
        dk.polygon([(sp_x - 14, sp_y + 62), (sp_x + 12, sp_y + 72), (sp_x - 20, sp_y + 148), (sp_x - 50, sp_y + 190), (sp_x - 68, sp_y + 178), (sp_x - 38, sp_y + 130)], fill=(18, 22, 28))
        dk.polygon([(sp_x + 12, sp_y + 66), (sp_x + 36, sp_y + 54), (sp_x + 70, sp_y + 124), (sp_x + 30, sp_y + 184), (sp_x + 12, sp_y + 170), (sp_x + 40, sp_y + 120)], fill=(22, 26, 34))
        dk.line([(sp_x - 30, sp_y + 24), (sp_x + 20, sp_y + 50)], fill=(214, 46, 32), width=8)
        dk.polygon([(sp_x - 68, sp_y + 174), (sp_x - 94, sp_y + 188), (sp_x - 88, sp_y + 200), (sp_x - 50, sp_y + 188)], fill=(218, 64, 28))
        dk.polygon([(sp_x + 16, sp_y + 170), (sp_x + 28, sp_y + 182), (sp_x + 58, sp_y + 202), (sp_x + 38, sp_y + 190)], fill=(218, 64, 28))
        dk.line([(sp_x - 20, sp_y + 6), (sp_x - 18, sp_y + 62)], fill=(176, 164, 138), width=5)
        dk.ellipse([split_x + 290, bh_k - 70, split_x + 400, bh_k + 40], fill=(16, 20, 26))
        dk.rectangle([split_x + 10, 16, bw_k - 10, 70], fill=(18, 24, 32))
        _draw_centered(dk, (split_x + 12, 18, bw_k - 12, 68), "FIT & AKTIV IM SPORTWELT", _font(32), (246, 248, 250))
        photo_crop = im_k.crop((split_x + 1, 2, bw_k - 2, bh_k - 2)).filter(ImageFilter.GaussianBlur(radius=1.2))
        ph_arr = np.array(photo_crop, dtype=np.float32)
        ph_h, ph_w = ph_arr.shape[:2]
        vy, vx = np.mgrid[0:ph_h, 0:ph_w]
        warm_light = 1.06 - 0.16 * (vy / max(1.0, float(ph_h))) + 0.04 * np.sin(vx * math.pi / max(1.0, float(ph_w)))
        ph_arr[:, :, 0] = np.clip(ph_arr[:, :, 0] * warm_light, 14, 246)
        ph_arr[:, :, 1] = np.clip(ph_arr[:, :, 1] * (warm_light * 0.99), 14, 244)
        ph_arr[:, :, 2] = np.clip(ph_arr[:, :, 2] * (warm_light * 0.97), 14, 242)
        im_k.paste(Image.fromarray(ph_arr.astype(np.uint8)), (split_x + 1, 2))
        dk = ImageDraw.Draw(im_k)
        dk.rectangle([0, 0, bw_k - 1, bh_k - 1], outline=(24, 28, 34), width=8)
        return im_k

    _save_png(_render_partnerstadt_512(), "z2_partnerstadt_sign.png")
    _save_png(_render_ksv_banner_512(), "z2_ksv_banner.png")

    _save_png(im, "z2_signs_atlas.png")
    print(f"Generated upgraded Z2 textures & normal maps cleanly in {TEX_DIR}")


if __name__ == "__main__":
    generate_all()
