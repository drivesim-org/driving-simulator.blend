#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates compact, photorealistic Poly Haven CC0 PBR textures (strictly baseline JPEG,
0 SOF2, 0 WebP), matte ribbed-steel GarageDoorSteelDE texture, and Kassel boulevard
retail/cafe fascia & Innenhof signage atlas (100% English/German, 0 Cyrillic).
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PH_SRC = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
OUT_TEX = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_courtyards_v300/textures"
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


def _tint_from_plaster(src_img: Image.Image, target_rgb, contrast=1.30):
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
    rng = np.random.default_rng(3026)
    base = np.full((H, W, 3), [172, 175, 173], dtype=np.float32)
    base += rng.normal(0.0, 2.3, (H, W, 3))
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    # Outer galvanized steel casing frame
    dr.rectangle([0, 0, W - 1, H - 1], outline=(76, 80, 84), width=10)
    dr.rectangle([10, 10, W - 11, H - 11], outline=(124, 128, 130), width=4)

    # 16 horizontal ribbed steel slats + 4 sectional panel grooves
    slat_h = (H - 36) // 16
    for i in range(16):
        y = 14 + i * slat_h
        is_seam = (i > 0 and i % 4 == 0)
        if is_seam:
            dr.rectangle([12, y - 2, W - 13, y + 3], fill=(86, 90, 94))
            dr.line([(12, y + 4), (W - 13, y + 4)], fill=(208, 210, 206), width=2)
        else:
            dr.line([(12, y), (W - 13, y)], fill=(130, 134, 136), width=2)
            dr.line([(12, y + 2), (W - 13, y + 2)], fill=(196, 198, 196), width=2)

    # Bottom dark EPDM rubber weatherseal + light weathering band
    dr.rectangle([10, H - 28, W - 11, H - 10], fill=(40, 42, 44))
    # Recessed black T-handle latch
    hx, hy = W // 2, int(H * 0.72)
    dr.rectangle([hx - 22, hy - 14, hx + 22, hy + 14], fill=(54, 56, 60), outline=(34, 36, 40), width=2)
    dr.rectangle([hx - 14, hy - 5, hx + 14, hy + 5], fill=(26, 28, 30))

    return _save_baseline_jpg(img, path, size=(512, 512), quality=85)


def build_kassel_signage_atlas(path: str):
    """
    1024x512 Kassel Vorderer Westen / Wilhelmshoeher Allee / Suedstadt retail fascia
    & Innenhof parking signage atlas (4x4 grid, 256x128 per cell). 100% German/ASCII, 0 Cyrillic.
    """
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (34, 38, 44))
    dr = ImageDraw.Draw(img)

    entries = [
        # Row 0 (top, v=0.75..1.00)
        ((58, 38, 28),  (248, 232, 192), "CAFE BOULEVARD",   "KAFFEE & KUCHEN"),
        ((102, 54, 30), (250, 238, 204), "BAECKEREI",        "KONDITOREI KASSEL"),
        ((158, 32, 34), (250, 248, 244), "APOTHEKE",         "AM KIRCHWEG"),
        ((30, 56, 92),  (246, 244, 236), "BUCHHANDLUNG",     "VORDERER WESTEN"),
        # Row 1 (v=0.50..0.75)
        ((42, 82, 44),  (246, 248, 238), "BIOMARKT",         "REGIONAL & FRISCH"),
        ((92, 34, 44),  (248, 236, 202), "WEINSTUBE",        "BISTRO & KUECHE"),
        ((26, 78, 72),  (246, 248, 248), "OPTIK & AKUSTIK",  "WILHELMSHOEHE"),
        ((36, 54, 84),  (246, 224, 146), "EISCAFE",          "AM BOULEVARD"),
        # Row 2 (v=0.25..0.50)
        ((52, 74, 46),  (248, 246, 236), "BLUMENHAUS",       "SUEDSTADT"),
        ((126, 44, 34), (250, 242, 224), "FEINKOST",         "DELIKATESSEN"),
        ((46, 50, 58),  (238, 242, 246), "ARCHITEKTUR",      "INGENIEURBUERO"),
        ((24, 68, 122), (248, 250, 252), "MESSE SERVICE",    "GEWERBEPARK"),
        # Row 3 (bottom, v=0.00..0.25) - street nameplates & Innenhof parking sign!
        ((246, 246, 242), (20, 20, 22),  "WILHELMSHOEHER ALLEE", ""),
        ((246, 246, 242), (20, 20, 22),  "FRIEDRICH-EBERT-STR.", ""),
        ((246, 246, 242), (20, 20, 22),  "FRANKFURTER STRASSE",  ""),
        ((18, 76, 164),   (248, 248, 248), "P  ANLIEGER",        "INNENHOF"),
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
    """Warm dark-framed Gruenderzeit cafe/retail display window texture (distinct from THA7WindowAtlasDE)."""
    W, H = 512, 256
    img = Image.new("RGB", (W, H), (36, 40, 44))
    dr = ImageDraw.Draw(img)
    # Warm sunlit dark-green/anthracite timber shopfront mullions
    dr.rectangle([0, 0, W - 1, H - 1], fill=(32, 36, 38))
    # 3 vertical panes with warm subtle interior depth + sky reflection diagonal
    panes = [(12, 16, 164, 240), (176, 16, 336, 240), (348, 16, 500, 240)]
    for px0, py0, px1, py1 in panes:
        # Subtle warm dark interior gradient
        for y in range(py0, py1):
            t = (y - py0) / float(py1 - py0)
            r = int(42 + 48 * (1.0 - t) + 14 * (t ** 2))
            g = int(46 + 40 * (1.0 - t) + 12 * (t ** 2))
            b = int(52 + 28 * (1.0 - t) + 10 * (t ** 2))
            dr.line([(px0, y), (px1, y)], fill=(r, g, b))
        # Subtle diagonal daylight glass sheen
        dr.polygon([(px0 + 8, py0 + 6), (px0 + 68, py0 + 6), (px0 + 26, py1 - 8), (px0 + 8, py1 - 8)],
                   fill=(78, 86, 94))
        # Upper transom bar (Oberlicht)
        dr.rectangle([px0, py0 + 48, px1, py0 + 56], fill=(32, 36, 38))
        # Subtle warm cafe pendant glow dot inside upper display
        cx = (px0 + px1) // 2
        dr.ellipse([cx - 10, py0 + 74, cx + 10, py0 + 94], fill=(162, 128, 76))
    return _save_baseline_jpg(img, path, size=(W, H), quality=84)


def main():
    total = 0

    # 1. Poly Haven plaster base -> 6 authentic Kassel Gruenderzeit & 1950s stucco tints + shared normal map
    plaster_src = Image.open(os.path.join(PH_SRC, "painted_plaster_wall_diff.jpg"))
    stucco_tints = {
        "ks_stucco_cream.jpg": (0.86, 0.80, 0.70),
        "ks_stucco_ochre.jpg": (0.83, 0.69, 0.48),
        "ks_stucco_rose.jpg":  (0.79, 0.60, 0.52),
        "ks_stucco_sage.jpg":  (0.70, 0.74, 0.67),
        "ks_stucco_grey.jpg":  (0.70, 0.71, 0.70),
        "ks_stucco_white.jpg": (0.83, 0.81, 0.77),
    }
    for fn, rgb in stucco_tints.items():
        tinted = _tint_from_plaster(plaster_src, rgb, contrast=1.32)
        total += _save_baseline_jpg(tinted, os.path.join(OUT_TEX, fn), size=(384, 384), quality=80)
    total += _save_baseline_jpg(
        Image.open(os.path.join(PH_SRC, "painted_plaster_wall_nor.jpg")),
        os.path.join(OUT_TEX, "ks_stucco_nor.jpg"),
        size=(384, 384),
        quality=78,
    )

    # 2. Kasseler / Wesersandstein Gruenderzeit sandstone ashlar & rusticated plinths!
    total += _save_baseline_jpg(
        _tint_rgb(Image.open(os.path.join(PH_SRC, "sandstone_blocks_04_diff.jpg")), (1.04, 0.99, 0.92)),
        os.path.join(OUT_TEX, "ks_sandstone_warm_diff.jpg"),
        size=(384, 384),
        quality=80,
    )
    total += _save_baseline_jpg(
        Image.open(os.path.join(PH_SRC, "sandstone_blocks_04_nor.jpg")),
        os.path.join(OUT_TEX, "ks_sandstone_warm_nor.jpg"),
        size=(256, 256),
        quality=76,
    )
    total += _save_baseline_jpg(
        _tint_rgb(Image.open(os.path.join(PH_SRC, "sandstone_blocks_05_diff.jpg")), (0.92, 0.88, 0.84)),
        os.path.join(OUT_TEX, "ks_sandstone_rustic_diff.jpg"),
        size=(384, 384),
        quality=80,
    )
    total += _save_baseline_jpg(
        Image.open(os.path.join(PH_SRC, "sandstone_blocks_05_nor.jpg")),
        os.path.join(OUT_TEX, "ks_sandstone_rustic_nor.jpg"),
        size=(256, 256),
        quality=76,
    )

    # 3. Core Poly Haven CC0 architectural & Innenhof courtyard surfaces (compact baseline JPEG!)
    pairs = [
        ("red_brick_03_diff.jpg",        "ks_brick_red_diff.jpg",        384, 80),
        ("red_brick_03_nor.jpg",         "ks_brick_red_nor.jpg",         256, 76),
        ("roof_slates_02_diff.jpg",      "ks_slate_roof_diff.jpg",       384, 80),
        ("roof_slates_02_nor.jpg",       "ks_slate_roof_nor.jpg",        256, 76),
        ("clay_roof_tiles_02_diff.jpg",  "ks_clay_roof_diff.jpg",        384, 80),
        ("clay_roof_tiles_02_nor.jpg",   "ks_clay_roof_nor.jpg",         256, 76),
        ("concrete_wall_008_diff.jpg",   "ks_concrete_diff.jpg",         320, 78),
        ("concrete_wall_008_nor.jpg",    "ks_concrete_nor.jpg",          256, 74),
        ("travertine_wall_diff.jpg",     "ks_granite_diff.jpg",          320, 78),
        ("cobblestone_02_diff.jpg",      "ks_courtyard_cobble_diff.jpg", 384, 80),
        ("cobblestone_02_nor.jpg",       "ks_courtyard_cobble_nor.jpg",  256, 76),
        ("rectangular_paving_diff.jpg",  "ks_courtyard_pavers_diff.jpg", 384, 80),
        ("rectangular_paving_nor.jpg",   "ks_courtyard_pavers_nor.jpg",  256, 76),
        ("asphalt_02_diff.jpg",          "ks_courtyard_asphalt_diff.jpg",320, 78),
        ("park_dirt_diff.jpg",           "ks_soil_diff.jpg",             256, 76),
    ]
    for src_fn, dst_fn, side, q in pairs:
        src_p = os.path.join(PH_SRC, src_fn)
        dst_p = os.path.join(OUT_TEX, dst_fn)
        total += _save_baseline_jpg(Image.open(src_p), dst_p, size=(side, side), quality=q)

    # 4. Dedicated opaque GarageDoorSteelDE, Kassel retail fascia signage atlas, and shopfront glass!
    total += build_garage_door_texture(os.path.join(OUT_TEX, "ks_garage_door_steel_de.jpg"))
    total += build_kassel_signage_atlas(os.path.join(OUT_TEX, "ks_boulevard_signs_de.jpg"))
    total += build_shopfront_glass_texture(os.path.join(OUT_TEX, "ks_shopfront_cafe_de.jpg"))

    print(f"Prepared 29 compact Kassel CC0 PBR + signage textures in {OUT_TEX}: {total/1024:.1f} KiB total.")


if __name__ == "__main__":
    main()
