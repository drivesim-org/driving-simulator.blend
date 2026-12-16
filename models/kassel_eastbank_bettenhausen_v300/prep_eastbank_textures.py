#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates compact, photorealistic CC0 PBR textures (strictly baseline SOF0 JPEG,
0 SOF2, 0 WebP), opaque matte ribbed-steel GarageDoorSteelDE texture, and authentic
Kassel East Bank (Bettenhausen, Forstfeld, Lindenberg, Waldau, Unterneustadt)
retail fascia & Innenhof signage atlas. 100% English/German ASCII, ZERO Cyrillic.
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PH_SRC = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
OUT_TEX = "/home/user/Documents/driving-simulator.blend/models/kassel_eastbank_bettenhausen_v300/textures"
os.makedirs(OUT_TEX, exist_ok=True)


def _save_baseline_jpg(img: Image.Image, path: str, size=(512, 512), quality=82):
    im = img.convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    im.save(path, format="JPEG", quality=quality, optimize=True, progressive=False)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {path}"
    return len(raw)


def _tint_from_plaster(src_img: Image.Image, target_rgb, contrast=1.32):
    arr = np.asarray(src_img.convert("RGB"), dtype=np.float32) / 255.0
    lum = arr.mean(axis=2, keepdims=True)
    mean_l = float(lum.mean())
    detail = 1.0 + (lum - mean_l) * contrast
    tr = np.array(target_rgb, dtype=np.float32).reshape(1, 1, 3)
    out = np.clip(tr * detail * 255.0, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out)


def _tint_rgb(src_img: Image.Image, mul_rgb):
    arr = np.asarray(src_img.convert("RGB"), dtype=np.float32)
    mul = np.array(mul_rgb, dtype=np.float32).reshape(1, 1, 3)
    out = np.clip(arr * mul, 0.0, 255.0).astype(np.uint8)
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
    max_w = max(20, (x1 - x0) - 20)
    sz = int(font_size)
    font = _load_font(sz, bold=bold)
    bb = dr.textbbox((0, 0), text, font=font)
    while (bb[2] - bb[0]) > max_w and sz > 11:
        sz -= 2
        font = _load_font(sz, bold=bold)
        bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def build_garage_door_texture(path: str):
    """Crisp matte German Hoermann ribbed-steel sectional garage door (strictly opaque, 0 emissive)."""
    W, H = 512, 512
    rng = np.random.default_rng(4126)
    base = np.full((H, W, 3), [168, 171, 169], dtype=np.float32)
    base += rng.normal(0.0, 2.4, (H, W, 3))
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    # Outer galvanized steel casing frame
    dr.rectangle([0, 0, W - 1, H - 1], outline=(72, 76, 80), width=10)
    dr.rectangle([10, 10, W - 11, H - 11], outline=(120, 124, 126), width=4)

    # 16 horizontal ribbed steel slats + 4 sectional panel grooves
    slat_h = (H - 36) // 16
    for i in range(16):
        y = 14 + i * slat_h
        is_seam = (i > 0 and i % 4 == 0)
        if is_seam:
            dr.rectangle([12, y - 2, W - 13, y + 3], fill=(82, 86, 90))
            dr.line([(12, y + 4), (W - 13, y + 4)], fill=(204, 206, 202), width=2)
        else:
            dr.line([(12, y), (W - 13, y)], fill=(126, 130, 132), width=2)
            dr.line([(12, y + 2), (W - 13, y + 2)], fill=(194, 196, 194), width=2)

    # Bottom dark EPDM rubber weatherseal
    dr.rectangle([10, H - 28, W - 11, H - 10], fill=(38, 40, 42))
    # Recessed black T-handle latch
    hx, hy = W // 2, int(H * 0.72)
    dr.rectangle([hx - 22, hy - 14, hx + 22, hy + 14], fill=(52, 54, 58), outline=(32, 34, 38), width=2)
    dr.rectangle([hx - 14, hy - 5, hx + 14, hy + 5], fill=(24, 26, 28))

    return _save_baseline_jpg(img, path, size=(512, 512), quality=85)


def build_eastbank_signage_atlas(path: str):
    """
    1024x512 Kassel East Bank (Leipziger Str., Bettenhausen, Forstfeld, Waldau,
    Unterneustadt, Sandershaeuser Str.) retail fascia & Innenhof parking signage
    atlas (4x4 grid, 256x128 per cell). Strictly ASCII/German, ZERO Cyrillic.
    """
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (34, 38, 44))
    dr = ImageDraw.Draw(img)

    entries = [
        # Row 0 (top, v=0.75..1.00)
        ((106, 52, 28), (250, 238, 204), "BAECKEREI",        "BETTENHAUSEN"),
        ((158, 30, 34), (250, 248, 244), "APOTHEKE",         "LEIPZIGER STR."),
        ((56, 36, 26),  (248, 232, 190), "CAFE FULDAUFER",   "KAFFEE & KUCHEN"),
        ((32, 62, 98),  (246, 246, 238), "NAHVERSORGUNG",    "FRISCHEMARKT"),
        # Row 1 (v=0.50..0.75)
        ((122, 40, 32), (250, 242, 224), "FLEISCHEREI",      "HAUSMACHER ART"),
        ((38, 76, 44),  (246, 248, 238), "BLUMEN & FLORIST", "FORSTFELD"),
        ((28, 72, 70),  (246, 248, 248), "FRISEUR SALON",    "AM LINDENBERG"),
        ((42, 50, 62),  (242, 244, 248), "FAHRRAD SERVICE",  "UNTERNEUSTADT"),
        # Row 2 (v=0.25..0.50)
        ((88, 34, 42),  (248, 236, 204), "GASTHAUS WALDAU",  "DEUTSCHE KUECHE"),
        ((26, 66, 118), (248, 250, 252), "WALDAU LOGISTIK",  "INDUSTRIEPARK"),
        ((48, 52, 58),  (240, 244, 248), "KFZ WERKSTATT",    "SANDERSHAEUSER"),
        ((64, 48, 34),  (248, 238, 212), "HANDWERKSHOF",     "BETTENHAUSEN"),
        # Row 3 (bottom, v=0.00..0.25) - East Bank street nameplates & Innenhof parking sign!
        ((246, 246, 242), (20, 20, 22),  "LEIPZIGER STRASSE",  ""),
        ((246, 246, 242), (20, 20, 22),  "KASSELER STRASSE",   ""),
        ((246, 246, 242), (20, 20, 22),  "BLUECHERSTRASSE",    ""),
        ((18, 76, 164),   (248, 248, 248), "P  ANLIEGER",      "INNENHOF"),
    ]

    for idx, (bg, fg, t1, t2) in enumerate(entries):
        col = idx % 4
        row = idx // 4
        x0, y0 = col * 256, row * 128
        x1, y1 = x0 + 256, y0 + 128
        border = fg if row == 3 else (206, 198, 178)
        dr.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=bg, outline=border, width=3)
        if t2:
            _draw_centered(dr, (x0 + 8, y0 + 14, x1 - 8, y0 + 72), t1, 24, fg, bold=True)
            _draw_centered(dr, (x0 + 8, y0 + 70, x1 - 8, y1 - 14), t2, 16, fg, bold=False)
        else:
            _draw_centered(dr, (x0 + 8, y0 + 14, x1 - 8, y1 - 14), t1, 19, fg, bold=True)

    return _save_baseline_jpg(img, path, size=(W, H), quality=86)


def build_shopfront_glass_texture(path: str):
    """Warm dark-framed Erdgeschoss retail/bakery display window texture."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (34, 38, 42))
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, W - 1, H - 1], fill=(30, 34, 38))
    panes = [(12, 16, 164, 240), (176, 16, 336, 240), (348, 16, 500, 240)]
    for px0, py0, px1, py1 in panes:
        for y in range(py0, py1):
            t = (y - py0) / float(py1 - py0)
            r = int(42 + 46 * (1.0 - t) + 14 * (t ** 2))
            g = int(46 + 38 * (1.0 - t) + 12 * (t ** 2))
            b = int(52 + 28 * (1.0 - t) + 10 * (t ** 2))
            dr.line([(px0, y), (px1, y)], fill=(r, g, b))
        dr.polygon(
            [(px0 + 8, py0 + 6), (px0 + 68, py0 + 6), (px0 + 26, py1 - 8), (px0 + 8, py1 - 8)],
            fill=(76, 84, 92),
        )
        dr.rectangle([px0, py0 + 48, px1, py0 + 56], fill=(30, 34, 38))
        cx = (px0 + px1) // 2
        dr.ellipse([cx - 10, py0 + 74, cx + 10, py0 + 94], fill=(166, 130, 78))
    return _save_baseline_jpg(img, path, size=(W, H), quality=84)


def main():
    total = 0

    # 1. Poly Haven plaster base -> authentic Kassel East Bank Gruenderzeit & postwar stucco tints
    plaster_src = Image.open(os.path.join(PH_SRC, "painted_plaster_wall_diff.jpg"))
    stucco_tints = {
        "eb_stucco_cream.jpg": (0.91, 0.86, 0.77),
        "eb_stucco_ochre.jpg": (0.87, 0.74, 0.54),
        "eb_stucco_rose.jpg":  (0.82, 0.66, 0.59),
        "eb_stucco_sage.jpg":  (0.75, 0.79, 0.72),
        "eb_stucco_grey.jpg":  (0.74, 0.75, 0.74),
        "eb_stucco_white.jpg": (0.91, 0.90, 0.87),
    }
    for fn, rgb in stucco_tints.items():
        tinted = _tint_from_plaster(plaster_src, rgb, contrast=1.32)
        total += _save_baseline_jpg(tinted, os.path.join(OUT_TEX, fn), size=(384, 384), quality=80)

    # 2. Sandstone ashlar & rusticated Sockelgeschoss plinths
    total += _save_baseline_jpg(
        _tint_rgb(Image.open(os.path.join(PH_SRC, "sandstone_blocks_04_diff.jpg")), (1.03, 0.98, 0.91)),
        os.path.join(OUT_TEX, "eb_sandstone_warm_diff.jpg"),
        size=(384, 384),
        quality=80,
    )
    total += _save_baseline_jpg(
        Image.open(os.path.join(PH_SRC, "sandstone_blocks_04_nor.jpg")),
        os.path.join(OUT_TEX, "eb_sandstone_warm_nor.jpg"),
        size=(256, 256),
        quality=76,
    )
    total += _save_baseline_jpg(
        _tint_rgb(Image.open(os.path.join(PH_SRC, "sandstone_blocks_05_diff.jpg")), (0.91, 0.87, 0.83)),
        os.path.join(OUT_TEX, "eb_sandstone_rustic_diff.jpg"),
        size=(384, 384),
        quality=80,
    )

    # 3. Core CC0 architectural & courtyard PBR surfaces (rich red brick, dark klinker, roofs, paving)
    pairs = [
        ("red_brick_03_diff.jpg",       "eb_brick_red_diff.jpg",         384, 80),
        ("red_brick_03_nor.jpg",        "eb_brick_red_nor.jpg",          256, 76),
        ("roof_slates_02_diff.jpg",     "eb_slate_roof_diff.jpg",        384, 80),
        ("roof_slates_02_nor.jpg",      "eb_slate_roof_nor.jpg",         256, 76),
        ("clay_roof_tiles_02_diff.jpg", "eb_clay_roof_diff.jpg",         384, 80),
        ("concrete_wall_008_diff.jpg",  "eb_concrete_diff.jpg",          320, 78),
        ("granite_tile_02_diff.jpg",    "eb_granite_diff.jpg",           320, 78),
        ("cobblestone_02_diff.jpg",     "eb_courtyard_cobble_diff.jpg",  384, 80),
        ("cobblestone_02_nor.jpg",      "eb_courtyard_cobble_nor.jpg",   256, 76),
        ("rectangular_paving_diff.jpg", "eb_courtyard_pavers_diff.jpg",  384, 80),
        ("asphalt_02_diff.jpg",         "eb_courtyard_asphalt_diff.jpg", 320, 78),
        ("park_dirt_diff.jpg",          "eb_soil_diff.jpg",              256, 76),
    ]
    for src_fn, dst_fn, side, q in pairs:
        src_p = os.path.join(PH_SRC, src_fn)
        dst_p = os.path.join(OUT_TEX, dst_fn)
        total += _save_baseline_jpg(Image.open(src_p), dst_p, size=(side, side), quality=q)

    # 4. Dedicated opaque GarageDoorSteelDE, East Bank fascia signage & Erdgeschoss shopfront glass
    total += build_garage_door_texture(os.path.join(OUT_TEX, "eb_garage_door_steel_de.jpg"))
    total += build_eastbank_signage_atlas(os.path.join(OUT_TEX, "eb_fascia_boards_de.jpg"))
    total += build_shopfront_glass_texture(os.path.join(OUT_TEX, "eb_shopfront_glass_de.jpg"))

    print(f"Prepared 24 compact Kassel East Bank CC0 PBR + signage textures in {OUT_TEX}: {total/1024:.1f} KiB total.")


if __name__ == "__main__":
    main()
