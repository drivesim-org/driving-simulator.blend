#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prepare compact baseline-JPEG Poly Haven PBR textures and German architectural
surface/signage textures for Baunatal Main Corridors & Inner Courtyards (DriveSim 3.0.0).
Strictly baseline JPEG (0 SOF2, 0 WebP, 0 Cyrillic).
"""

import os
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
PH_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_center_gaps_v300/textures/polyhaven"
BAU_TEX = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300/textures"

os.makedirs(TEX_DIR, exist_ok=True)


def _save_baseline_jpg(img: Image.Image, out_path: str, size=(512, 512), quality=84):
    rgb = img.convert("RGB")
    if size is not None and rgb.size != size:
        rgb = rgb.resize(size, Image.Resampling.LANCZOS)
    rgb.save(out_path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    raw = open(out_path, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 detected in {out_path}"
    return len(raw)


def _tint_polyhaven(src_name: str, out_name: str, tint_rgb, size=(512, 512), quality=84, contrast=1.0):
    src = os.path.join(PH_DIR, src_name)
    im = Image.open(src).convert("RGB")
    if size is not None:
        im = im.resize(size, Image.Resampling.LANCZOS)
    if abs(contrast - 1.0) > 1e-3:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    # Normalize mean luminance slightly so plaster tints land accurately in German daylight
    arr[:, :, 0] *= tint_rgb[0]
    arr[:, :, 1] *= tint_rgb[1]
    arr[:, :, 2] *= tint_rgb[2]
    out = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "RGB")
    return _save_baseline_jpg(out, os.path.join(TEX_DIR, out_name), size=None, quality=quality)


def _copy_normal(src_name: str, out_name: str, size=(512, 512), quality=80):
    src = os.path.join(PH_DIR, src_name)
    im = Image.open(src).convert("RGB")
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, out_name), size=size, quality=quality)


def _load_font(size: int, bold: bool = True):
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


def build_entrance_door_tex():
    """Crisp German multi-family entrance door (aluminum frame, safety glazing, buzzer & mailbox panel)."""
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (56, 60, 66))
    dr = ImageDraw.Draw(im)

    # Outer aluminum frame
    dr.rectangle([0, 0, W - 1, H - 1], fill=(54, 58, 64), outline=(36, 39, 44), width=8)
    # Transom glass panel at top
    dr.rectangle([20, 18, W - 20, 118], fill=(38, 48, 58), outline=(88, 92, 98), width=4)
    for gx in range(30, W - 30, 18):
        dr.line([(gx, 24), (gx - 28, 112)], fill=(54, 68, 82), width=3)

    # Left main door leaf (dark aluminum + tall glazed pane + steel pull bar)
    dr.rectangle([20, 132, 324, H - 14], fill=(48, 52, 58), outline=(84, 88, 94), width=5)
    dr.rectangle([48, 160, 296, 404], fill=(32, 42, 52), outline=(92, 96, 102), width=4)
    # Subtle interior hallway depth reflection
    dr.rectangle([56, 168, 288, 396], fill=(42, 50, 58))
    dr.polygon([(56, 168), (190, 168), (110, 396), (56, 396)], fill=(60, 72, 84))
    # Horizontal brushed-steel door pull handle
    dr.rectangle([58, 314, 286, 330], fill=(198, 202, 206), outline=(120, 124, 128), width=2)
    # Lower kickplate
    dr.rectangle([26, 418, 318, H - 20], fill=(74, 78, 84), outline=(50, 54, 58), width=2)

    # Right sidelight: brushed aluminum German mailbox bank (Briefkasten) & Klingelbrett
    dr.rectangle([338, 132, W - 20, H - 14], fill=(176, 180, 184), outline=(82, 86, 92), width=5)
    # Intercom / buzzer buttons upper panel
    dr.rectangle([354, 152, W - 36, 252], fill=(198, 202, 206), outline=(110, 114, 118), width=3)
    for r in range(4):
        by = 166 + r * 20
        dr.rectangle([366, by, 426, by + 12], fill=(238, 236, 224), outline=(120, 120, 116), width=1)
        dr.ellipse([444, by + 1, 456, by + 13], fill=(42, 44, 48))
    # 6 mail slots
    for r in range(6):
        my = 266 + r * 36
        dr.rectangle([354, my, W - 36, my + 30], fill=(166, 170, 174), outline=(104, 108, 112), width=2)
        dr.rectangle([366, my + 8, W - 48, my + 16], fill=(42, 46, 50))

    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "entrance_door_de.jpg"), size=(512, 512), quality=86)


def build_garage_door_tex():
    """Opaque ribbed painted-steel German sectional garage door (0.0 emissive)."""
    src = os.path.join(BAU_TEX, "baunatal_garage_door.png")
    if os.path.exists(src):
        im = Image.open(src).convert("RGB")
        return _save_baseline_jpg(im, os.path.join(TEX_DIR, "garage_door_steel.jpg"), size=(512, 512), quality=86)

    W, H = 512, 512
    im = Image.new("RGB", (W, H), (218, 216, 208))
    dr = ImageDraw.Draw(im)
    # Vertical ribbed Hormann-style garage door grooves
    for x in range(0, W, 16):
        dr.rectangle([x, 0, x + 10, H], fill=(224, 222, 214))
        dr.rectangle([x + 11, 0, x + 13, H], fill=(182, 180, 174))
        dr.rectangle([x + 14, 0, x + 15, H], fill=(236, 234, 228))
    # Subtle bottom weather seal
    dr.rectangle([0, H - 18, W, H], fill=(42, 44, 46))
    # Subtle outer frame bevel
    dr.rectangle([0, 0, W - 1, H - 1], outline=(140, 140, 136), width=8)
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "garage_door_steel.jpg"), size=(512, 512), quality=86)


def build_shopfront_signs_tex():
    """4x2 crisp German corner-shop fascia sign atlas (100% ASCII/German, baseline JPEG)."""
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (36, 40, 48))
    dr = ImageDraw.Draw(im)
    signs = [
        ((0, 0, 512, 128),     (128, 36, 30),  (250, 240, 216), "BAECKEREI & CAFE"),
        ((512, 0, 1024, 128),  (28, 86, 56),   (248, 248, 244), "BAUNATAL APOTHEKE"),
        ((0, 128, 512, 256),   (34, 52, 86),   (246, 246, 242), "FRISEUR SALON"),
        ((512, 128, 1024, 256),(148, 62, 28),  (252, 246, 230), "FLEISCHEREI"),
        ((0, 256, 512, 384),   (44, 48, 56),   (238, 206, 98),  "OPTIK & AKUSTIK"),
        ((512, 256, 1024, 384),(24, 72, 112),  (248, 248, 246), "AUTOHAUS & SERVICE"),
        ((0, 384, 512, 512),   (64, 74, 48),   (246, 244, 234), "BLUMEN & GARTEN"),
        ((512, 384, 1024, 512),(112, 32, 46),  (250, 246, 238), "PIZZERIA & BISTRO"),
    ]
    fnt = _load_font(40, bold=True)
    for box, bg, fg, txt in signs:
        x0, y0, x1, y1 = box
        dr.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=bg, outline=(228, 224, 214), width=4)
        _draw_centered(dr, box, txt, fnt, fg)
    return _save_baseline_jpg(im, os.path.join(TEX_DIR, "shopfront_signs_de.jpg"), size=(1024, 512), quality=86)


def main():
    total = 0
    jobs = [
        # 4 authentic Baunatal plaster variants from Poly Haven painted_plaster_wall
        ("stucco_cream.jpg",    lambda: _tint_polyhaven("painted_plaster_wall_diff.jpg", "stucco_cream.jpg", (1.12, 1.04, 0.86), (512, 512), 82)),
        ("stucco_white.jpg",    lambda: _tint_polyhaven("painted_plaster_wall_diff.jpg", "stucco_white.jpg", (1.14, 1.13, 1.10), (512, 512), 82)),
        ("stucco_ochre.jpg",    lambda: _tint_polyhaven("painted_plaster_wall_diff.jpg", "stucco_ochre.jpg", (1.08, 0.90, 0.62), (512, 512), 82)),
        ("stucco_grey.jpg",     lambda: _tint_polyhaven("painted_plaster_wall_diff.jpg", "stucco_grey.jpg",  (0.92, 0.93, 0.91), (512, 512), 82)),
        ("stucco_nor.jpg",      lambda: _copy_normal("painted_plaster_wall_nor.jpg", "stucco_nor.jpg", (512, 512), 78)),
        # 2 authentic Poly Haven brick variants (red klinker + warm buff klinker)
        ("klinker_red.jpg",     lambda: _tint_polyhaven("red_brick_03_diff.jpg", "klinker_red.jpg", (1.02, 0.92, 0.86), (512, 512), 82, 1.05)),
        ("klinker_red_nor.jpg", lambda: _copy_normal("red_brick_03_nor.jpg", "klinker_red_nor.jpg", (512, 512), 78)),
        ("klinker_buff.jpg",    lambda: _tint_polyhaven("brick_wall_001_diff.jpg", "klinker_buff.jpg", (1.06, 0.96, 0.82), (512, 512), 82)),
        ("klinker_buff_nor.jpg",lambda: _copy_normal("brick_wall_001_nor.jpg", "klinker_buff_nor.jpg", (512, 512), 78)),
        # 3 authentic Poly Haven roof surfaces
        ("roof_clay.jpg",       lambda: _tint_polyhaven("clay_roof_tiles_02_diff.jpg", "roof_clay.jpg", (1.08, 0.86, 0.72), (512, 512), 82)),
        ("roof_clay_nor.jpg",   lambda: _copy_normal("clay_roof_tiles_02_nor.jpg", "roof_clay_nor.jpg", (512, 512), 78)),
        ("roof_slate.jpg",      lambda: _tint_polyhaven("roof_slates_02_diff.jpg", "roof_slate.jpg", (0.42, 0.44, 0.48), (512, 512), 82)),
        ("roof_slate_nor.jpg",  lambda: _copy_normal("roof_slates_02_nor.jpg", "roof_slate_nor.jpg", (512, 512), 78)),
        # Concrete plinth / flat gravel / wheel stops
        ("concrete_plinth.jpg", lambda: _tint_polyhaven("concrete_wall_008_diff.jpg", "concrete_plinth.jpg", (0.86, 0.86, 0.84), (512, 512), 80)),
        ("concrete_nor.jpg",    lambda: _copy_normal("concrete_wall_008_nor.jpg", "concrete_nor.jpg", (512, 512), 76)),
        # Courtyard surfaces (asphalt driveway + interlocking Verbundpflaster + hedge foliage)
        ("courtyard_asphalt.jpg",     lambda: _tint_polyhaven("asphalt_02_diff.jpg", "courtyard_asphalt.jpg", (0.92, 0.94, 0.96), (512, 512), 80)),
        ("courtyard_asphalt_nor.jpg", lambda: _copy_normal("asphalt_02_nor.jpg", "courtyard_asphalt_nor.jpg", (512, 512), 76)),
        ("courtyard_pavers.jpg",      lambda: _tint_polyhaven("rectangular_paving_diff.jpg", "courtyard_pavers.jpg", (0.96, 0.95, 0.92), (512, 512), 82)),
        ("courtyard_pavers_nor.jpg",  lambda: _copy_normal("rectangular_paving_nor.jpg", "courtyard_pavers_nor.jpg", (512, 512), 76)),
        ("hedge_foliage.jpg",         lambda: _tint_polyhaven("park_grass_diff.jpg", "hedge_foliage.jpg", (0.58, 0.78, 0.44), (256, 256), 80)),
        # Architectural doors & corner signage
        ("garage_door_steel.jpg",     build_garage_door_tex),
        ("entrance_door_de.jpg",      build_entrance_door_tex),
        ("shopfront_signs_de.jpg",    build_shopfront_signs_tex),
    ]
    for name, fn in jobs:
        sz = fn()
        total += sz
        print(f"  [TEX] {name:28s}: {sz / 1024.0:6.1f} KB")
    print(f"Total texture kit payload: {total / 1024.0:.1f} KB ({total / (1024.0 * 1024.0):.2f} MiB)")


if __name__ == "__main__":
    main()
