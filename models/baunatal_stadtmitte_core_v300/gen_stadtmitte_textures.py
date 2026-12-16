#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prepares compact, photorealistic Poly Haven CC0 PBR textures (diffuse + normal,
baseline JPEG only, zero SOF2/WebP) plus German Stadtmitte retail/civic signage atlas
and matte ribbed-steel GarageDoorSteelDE texture.
100% English/German, zero Cyrillic.
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PH_SRC = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
OUT_TEX = "/home/user/Documents/driving-simulator.blend/models/baunatal_stadtmitte_core_v300/textures"
os.makedirs(OUT_TEX, exist_ok=True)


def _save_baseline_jpg(img: Image.Image, path: str, size=(512, 512), quality=84):
    im = img.convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    im.save(path, format="JPEG", quality=quality, optimize=True, progressive=False)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {path}"
    return len(raw)


def _tint_plaster(src_img: Image.Image, target_rgb, contrast=1.18):
    arr = np.asarray(src_img.convert("RGB"), dtype=np.float32) / 255.0
    lum = arr.mean(axis=2, keepdims=True)
    mean_l = float(lum.mean())
    detail = 1.0 + (lum - mean_l) * contrast
    tr = np.array(target_rgb, dtype=np.float32).reshape(1, 1, 3)
    out = np.clip(tr * detail * 255.0, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out)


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


def _draw_centered(dr, box, text, font_size, fill, bold=True):
    x0, y0, x1, y1 = box
    max_w = max(20, (x1 - x0) - 24)
    sz = int(font_size)
    font = _load_font(sz, bold=bold)
    bb = dr.textbbox((0, 0), text, font=font)
    while (bb[2] - bb[0]) > max_w and sz > 12:
        sz -= 2
        font = _load_font(sz, bold=bold)
        bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def build_garage_door_texture(path: str):
    """Crisp matte German Hoermann ribbed steel sectional garage door (strictly opaque, 0 emissive)."""
    W, H = 512, 512
    rng = np.random.default_rng(3001)
    base = np.full((H, W, 3), [176, 178, 174], dtype=np.float32)
    base += rng.normal(0.0, 2.2, (H, W, 3))
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    # Outer galvanized steel door frame border
    dr.rectangle([0, 0, W - 1, H - 1], outline=(82, 86, 90), width=10)
    dr.rectangle([10, 10, W - 11, H - 11], outline=(126, 130, 132), width=4)

    # 16 crisp horizontal ribbed steel slats + 4 deeper sectional panel seams
    slat_h = (H - 36) // 16
    for i in range(16):
        y = 14 + i * slat_h
        is_seam = (i > 0 and i % 4 == 0)
        if is_seam:
            dr.rectangle([12, y - 2, W - 13, y + 3], fill=(92, 95, 98))
            dr.line([(12, y + 4), (W - 13, y + 4)], fill=(208, 210, 206), width=2)
        else:
            dr.line([(12, y), (W - 13, y)], fill=(134, 137, 138), width=2)
            dr.line([(12, y + 2), (W - 13, y + 2)], fill=(196, 198, 195), width=2)

    # Bottom dark EPDM rubber weatherseal strip + slight ground splash dirt
    dr.rectangle([10, H - 28, W - 11, H - 10], fill=(42, 44, 46))

    # Recessed black T-handle latch near lower center
    hx, hy = W // 2, int(H * 0.72)
    dr.rectangle([hx - 22, hy - 14, hx + 22, hy + 14], fill=(56, 58, 62), outline=(36, 38, 42), width=2)
    dr.rectangle([hx - 14, hy - 5, hx + 14, hy + 5], fill=(28, 30, 32))

    return _save_baseline_jpg(img, path, size=(512, 512), quality=86)


def build_signage_atlas(path: str):
    """
    1024x512 crisp German Baunatal Stadtmitte retail fascia & street-nameplate atlas.
    4 columns x 4 rows (each cell 256x128). 100% ASCII/German, zero Cyrillic.
    """
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (36, 40, 46))
    dr = ImageDraw.Draw(img)

    entries = [
        # Row 0 (top, v=0.75..1.00)
        ((30, 56, 98),  (248, 248, 245), "STADTBUECHEREI",  "BAUNATAL"),
        ((162, 34, 34), (250, 248, 244), "APOTHEKE",        "AM MARKT"),
        ((86, 54, 34),  (248, 232, 188), "BAECKEREI",       "CAFE AM MARKT"),
        ((28, 86, 72),  (246, 248, 246), "OPTIK",           "BAUNATAL"),
        # Row 1 (v=0.50..0.75)
        ((42, 46, 54),  (242, 206, 98),  "BUCHHANDLUNG",    "AM MARKTPLATZ"),
        ((24, 72, 134), (248, 250, 252), "REISEBUERO",      "STADTMITTE"),
        ((134, 42, 36), (250, 244, 232), "METZGEREI",       "FEINKOST"),
        ((46, 68, 46),  (246, 246, 238), "BLUMENHAUS",      "AM MARKT"),
        # Row 2 (v=0.25..0.50)
        ((52, 56, 64),  (242, 244, 246), "AERZTEHAUS",      "MARKTSTRASSE"),
        ((34, 78, 118), (248, 248, 248), "SPARKASSE",       "BERATUNG"),
        ((96, 44, 58),  (248, 242, 234), "MODE & TEXTIL",   "BAUNATAL"),
        ((38, 52, 68),  (244, 224, 152), "EISCAFE",         "MARKTPLATZ"),
        # Row 3 (bottom, v=0.00..0.25) - crisp German white/black street & parking signs
        ((246, 246, 242), (22, 22, 24),  "MARKTSTRASSE",    ""),
        ((246, 246, 242), (22, 22, 24),  "AM MUEHLENACKER", ""),
        ((246, 246, 242), (22, 22, 24),  "MAX-PLANCK-STR.", ""),
        ((20, 76, 162),   (248, 248, 248), "P  ANLIEGER",   "INNENHOF"),
    ]

    for idx, (bg, fg, t1, t2) in enumerate(entries):
        col = idx % 4
        row = idx // 4
        x0, y0 = col * 256, row * 128
        x1, y1 = x0 + 256, y0 + 128
        dr.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=bg, outline=fg if row == 3 else (210, 212, 214), width=3)
        if t2:
            _draw_centered(dr, (x0 + 8, y0 + 14, x1 - 8, y0 + 72), t1, 24, fg, bold=True)
            _draw_centered(dr, (x0 + 8, y0 + 70, x1 - 8, y1 - 14), t2, 17, fg, bold=False)
        else:
            _draw_centered(dr, (x0 + 8, y0 + 14, x1 - 8, y1 - 14), t1, 21, fg, bold=True)

    return _save_baseline_jpg(img, path, size=(W, H), quality=88)


def main():
    total = 0

    # 1. Poly Haven plaster base -> 5 authentic Hessian tinted stucco variants + shared normal map
    plaster_src = Image.open(os.path.join(PH_SRC, "painted_plaster_wall_diff.jpg"))
    plaster_tints = {
        "ph_stucco_cream.jpg":      (0.92, 0.88, 0.80),
        "ph_stucco_white.jpg":      (0.91, 0.91, 0.89),
        "ph_stucco_ochre.jpg":      (0.86, 0.77, 0.62),
        "ph_stucco_grey.jpg":       (0.75, 0.76, 0.77),
        "ph_stucco_terracotta.jpg": (0.82, 0.66, 0.56),
    }
    for fn, rgb in plaster_tints.items():
        tinted = _tint_plaster(plaster_src, rgb, contrast=1.35)
        sz = _save_baseline_jpg(tinted, os.path.join(OUT_TEX, fn), size=(384, 384), quality=82)
        total += sz
    total += _save_baseline_jpg(
        Image.open(os.path.join(PH_SRC, "painted_plaster_wall_nor.jpg")),
        os.path.join(OUT_TEX, "ph_stucco_nor.jpg"),
        size=(512, 512),
        quality=82,
    )

    # 2. Core Poly Haven CC0 PBR surface pairs (compact 512x512 baseline JPEG!)
    pairs = [
        ("red_brick_03_diff.jpg",        "ph_brick_diff.jpg",      512, 83),
        ("red_brick_03_nor.jpg",         "ph_brick_nor.jpg",       512, 80),
        ("clay_roof_tiles_02_diff.jpg",  "ph_clay_roof_diff.jpg",  512, 84),
        ("clay_roof_tiles_02_nor.jpg",   "ph_clay_roof_nor.jpg",   512, 80),
        ("roof_slates_02_diff.jpg",      "ph_slate_roof_diff.jpg", 512, 83),
        ("roof_slates_02_nor.jpg",       "ph_slate_roof_nor.jpg",  512, 80),
        ("concrete_wall_008_diff.jpg",   "ph_concrete_diff.jpg",   512, 82),
        ("concrete_wall_008_nor.jpg",    "ph_concrete_nor.jpg",    512, 80),
        ("asphalt_02_diff.jpg",          "ph_asphalt_diff.jpg",    512, 82),
        ("asphalt_02_nor.jpg",           "ph_asphalt_nor.jpg",     512, 80),
        ("rectangular_paving_diff.jpg",  "ph_paver_diff.jpg",      512, 84),
        ("rectangular_paving_nor.jpg",   "ph_paver_nor.jpg",       512, 80),
        ("cobblestone_02_diff.jpg",      "ph_cobble_diff.jpg",     512, 84),
        ("cobblestone_02_nor.jpg",       "ph_cobble_nor.jpg",      512, 80),
        ("granite_tile_02_diff.jpg",     "ph_granite_diff.jpg",    384, 82),
        ("park_dirt_diff.jpg",           "ph_dirt_diff.jpg",       384, 80),
    ]
    for src_fn, dst_fn, side, q in pairs:
        src_p = os.path.join(PH_SRC, src_fn)
        dst_p = os.path.join(OUT_TEX, dst_fn)
        sz = _save_baseline_jpg(Image.open(src_p), dst_p, size=(side, side), quality=q)
        total += sz

    # 3. GarageDoorSteelDE & German Stadtmitte signage atlas
    total += build_garage_door_texture(os.path.join(OUT_TEX, "garage_door_steel_de.jpg"))
    total += build_signage_atlas(os.path.join(OUT_TEX, "stadtmitte_signs_de.jpg"))

    print(f"Prepared 24 compact Poly Haven PBR + signage textures in {OUT_TEX}: {total/1024:.1f} KiB total.")


if __name__ == "__main__":
    main()
