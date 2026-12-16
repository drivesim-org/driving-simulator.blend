#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates photorealistic North-Hesse architectural & Innenhof courtyard textures
for Baunatal-Kassel Seam Corridor (DriveSim 3.0.0).
Strictly baseline JPEG (0 SOF2, 0 WebP, 0 Cyrillic).
"""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _font(size, bold=True):
    cands = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _save_jpeg(im, name, quality=86):
    path = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 detected in {path}"
    return path


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


# 4x2 UV cells for seam_shopfront_atlas.jpg (OpenGL bottom-up v=0 bottom, v=1 top)
SHOP_SIGN_UVS = {
    "baeckerei":  (0.01, 0.76, 0.49, 0.99),
    "apotheke":   (0.51, 0.76, 0.99, 0.99),
    "friseur":    (0.01, 0.51, 0.49, 0.74),
    "nahkauf":    (0.51, 0.51, 0.99, 0.74),
    "pizzeria":   (0.01, 0.26, 0.49, 0.49),
    "metzgerei":  (0.51, 0.26, 0.99, 0.49),
    "entry_door": (0.01, 0.01, 0.49, 0.24),
    "mailboxes":  (0.51, 0.01, 0.99, 0.24),
}


def generate_all_textures():
    out = {}
    rng_np = np.random.default_rng(3002026)

    # 1. Warm North-Hesse Kratzputz Stucco (4 regional palettes: cream, ochre, cool-gray, warm-apricot)
    stucco_palettes = [
        ("seam_stucco_cream.jpg",   (222, 214, 198), 11),
        ("seam_stucco_ochre.jpg",   (214, 194, 158), 22),
        ("seam_stucco_sage.jpg",    (194, 200, 194), 33),
        ("seam_stucco_terrac.jpg",  (208, 178, 158), 44),
    ]
    yy, xx = np.mgrid[0:512, 0:512]
    for fname, base_rgb, seed_off in stucco_palettes:
        rg = np.random.default_rng(1000 + seed_off)
        arr = np.zeros((512, 512, 3), dtype=np.float32)
        for c in range(3):
            arr[:, :, c] = float(base_rgb[c])
        # Subtle multi-scale trowel mottling + fine mineral grit + faint rain streaking
        mottle = (
            5.5 * np.sin(xx * 2 * math.pi / 256.0 + seed_off) * np.cos(yy * 2 * math.pi / 256.0)
            + 3.5 * np.sin((xx + 2 * yy) * 2 * math.pi / 128.0)
            + 2.2 * np.sin(xx * 2 * math.pi / 64.0)  # subtle vertical weather streaks
        )
        grit = rg.normal(0.0, 5.2, (512, 512))
        for c in range(3):
            arr[:, :, c] += mottle + grit
        im = Image.fromarray(np.clip(arr, 40, 245).astype(np.uint8))
        out[fname] = _save_jpeg(im, fname, quality=85)

    # 2. North-Hesse Klinker Brick (red-brown kiln-fired brick with crisp mortar courses)
    im = Image.new("RGB", (512, 512), (176, 172, 164))  # mortar
    dr = ImageDraw.Draw(im)
    rr = random.Random(20261)
    bw, bh = 64, 22
    for row in range(512 // bh + 1):
        off = (bw // 2) if (row % 2 == 1) else 0
        for col in range(-1, 512 // bw + 2):
            x = col * bw + off
            y = row * bh
            dv = rr.randint(-18, 16)
            cr = max(92, min(178, 142 + dv + rr.randint(-6, 8)))
            cg = max(48, min(115, 76 + int(dv * 0.65)))
            cb = max(38, min(92, 58 + int(dv * 0.50)))
            dr.rectangle([x + 2, y + 2, x + bw - 3, y + bh - 3], fill=(cr, cg, cb))
            # Subtle top highlight / bottom shadow per brick
            dr.line([(x + 2, y + 2), (x + bw - 3, y + 2)], fill=(min(210, cr + 14), min(160, cg + 10), min(140, cb + 8)))
    arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 4.5, (512, 512, 3))
    out["seam_klinker_brick.jpg"] = _save_jpeg(Image.fromarray(np.clip(arr, 25, 235).astype(np.uint8)), "seam_klinker_brick.jpg", quality=85)

    # 3. Classic German Clay Roof Tiles (Frankfurter Pfanne terracotta)
    im = Image.new("RGB", (512, 512), (118, 52, 34))
    dr = ImageDraw.Draw(im)
    rr = random.Random(20262)
    tw, th = 24, 32
    for row in range(512 // th + 1):
        y = row * th
        for col in range(512 // tw + 1):
            x = col * tw
            dv = rr.randint(-14, 14)
            r0 = max(98, min(192, 152 + dv))
            g0 = max(44, min(105, 70 + int(dv * 0.55)))
            b0 = max(30, min(78, 48 + int(dv * 0.42)))
            dr.rectangle([x, y, x + tw - 1, y + th - 1], fill=(r0, g0, b0))
            # Curved tile barrel highlight + trough shadow
            dr.rectangle([x + 4, y + 2, x + 13, y + th - 4], fill=(min(215, r0 + 18), min(130, g0 + 11), min(98, b0 + 8)))
            dr.line([(x + tw - 2, y), (x + tw - 2, y + th)], fill=(max(48, r0 - 38), max(22, g0 - 20), max(16, b0 - 15)), width=3)
        # Strong horizontal overlap shadow line
        dr.line([(0, y + th - 2), (511, y + th - 2)], fill=(62, 26, 18), width=3)
    arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.8, (512, 512, 3))
    out["seam_roof_clay.jpg"] = _save_jpeg(Image.fromarray(np.clip(arr, 20, 235).astype(np.uint8)), "seam_roof_clay.jpg", quality=85)

    # 4. Dark Anthracite Slate / Concrete Roof Tiles (North-Hesse dark roof)
    im = Image.new("RGB", (512, 512), (48, 52, 58))
    dr = ImageDraw.Draw(im)
    rr = random.Random(20263)
    for row in range(512 // th + 1):
        y = row * th
        for col in range(512 // tw + 1):
            x = col * tw
            dv = rr.randint(-9, 10)
            c0 = max(36, min(86, 58 + dv))
            dr.rectangle([x, y, x + tw - 1, y + th - 1], fill=(c0, c0 + 2, c0 + 5))
            dr.rectangle([x + 4, y + 2, x + 13, y + th - 4], fill=(c0 + 10, c0 + 12, c0 + 15))
            dr.line([(x + tw - 2, y), (x + tw - 2, y + th)], fill=(max(22, c0 - 20), max(24, c0 - 19), max(27, c0 - 18)), width=3)
        dr.line([(0, y + th - 2), (511, y + th - 2)], fill=(26, 28, 32), width=3)
    arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 3.2, (512, 512, 3))
    out["seam_roof_slate.jpg"] = _save_jpeg(Image.fromarray(np.clip(arr, 18, 220).astype(np.uint8)), "seam_roof_slate.jpg", quality=85)

    # 5. Opaque Matte Ribbed Painted-Steel Sectional Garage Door (GarageDoorSteelDE)
    # 512x512 horizontal Hoermann-style steel slats, center T-handle, weather seal (ZERO glow!)
    im = Image.new("RGB", (512, 512), (196, 198, 196))
    dr = ImageDraw.Draw(im)
    # Outer steel jamb trim
    dr.rectangle([0, 0, 511, 511], outline=(112, 116, 120), width=14)
    # 16 crisp horizontal ribbed panels
    panel_h = 30
    for r in range(16):
        py = 14 + r * panel_h
        dr.rectangle([14, py, 497, py + panel_h - 4], fill=(204, 206, 203))
        dr.line([(14, py + 2), (497, py + 2)], fill=(224, 226, 223), width=2)
        dr.line([(14, py + panel_h - 4), (497, py + panel_h - 4)], fill=(138, 142, 146), width=3)
        dr.line([(14, py + panel_h - 1), (497, py + panel_h - 1)], fill=(172, 175, 178), width=2)
    # Dark rubber bottom weather strip
    dr.rectangle([14, 488, 497, 504], fill=(38, 40, 42))
    # Subtle matte black lock escutcheon + center T-handle
    dr.rectangle([238, 318, 274, 344], fill=(44, 46, 50))
    dr.rectangle([230, 326, 282, 336], fill=(28, 30, 34))
    arr = np.array(im, dtype=np.float32) + rng_np.normal(0.0, 2.0, (512, 512, 3))
    out["seam_garage_door.jpg"] = _save_jpeg(Image.fromarray(np.clip(arr, 20, 240).astype(np.uint8)), "seam_garage_door.jpg", quality=88)

    # 6. Weathered Courtyard Parking Lot Asphalt (dark-charcoal matte aggregate)
    base = np.full((512, 512, 3), [66.0, 68.0, 71.0], dtype=np.float32)
    agg = rng_np.normal(0.0, 8.5, (512, 512, 1))
    mottle = 5.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
    base += agg + mottle[:, :, None]
    out["seam_courtyard_asphalt.jpg"] = _save_jpeg(Image.fromarray(np.clip(base, 32, 128).astype(np.uint8)), "seam_courtyard_asphalt.jpg", quality=84)

    # 7. German Interlocking Concrete Courtyard Pavers (Verbundsteinpflaster)
    im = Image.new("RGB", (512, 512), (96, 98, 96))
    dr = ImageDraw.Draw(im)
    rr = random.Random(20264)
    pw, ph = 32, 16
    for row in range(512 // ph):
        off = (pw // 2) if (row % 2 == 1) else 0
        for col in range(-1, 512 // pw + 1):
            x = col * pw + off; y = row * ph
            dv = rr.randint(-12, 12)
            c = max(108, min(176, 142 + dv))
            dr.rectangle([x + 1, y + 1, x + pw - 2, y + ph - 2], fill=(c, c - 1, c - 3))
    out["seam_courtyard_pavers.jpg"] = _save_jpeg(im, "seam_courtyard_pavers.jpg", quality=85)

    # 8. Trimmed German Courtyard Privet Hedge Foliage (Ligusterhecke — low border hedges only!)
    base = np.zeros((512, 512, 3), dtype=np.float32)
    base[:, :, 0] = 44.0
    base[:, :, 1] = 82.0
    base[:, :, 2] = 32.0
    im = Image.fromarray(base.astype(np.uint8))
    dr = ImageDraw.Draw(im)
    rr = random.Random(20265)
    for _ in range(4200):
        lx = rr.randint(0, 511); ly = rr.randint(0, 511)
        lr = rr.randint(3, 8)
        g = rr.randint(58, 128)
        r_c = int(g * rr.uniform(0.42, 0.62))
        b_c = int(g * rr.uniform(0.28, 0.44))
        dr.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(r_c, g, b_c))
    out["seam_hedge_foliage.jpg"] = _save_jpeg(im, "seam_hedge_foliage.jpg", quality=84)

    # 9. Authentic German Neighborhood Shopfront Fascia + Entrance Door + Mailbox Atlas (1024x512 baseline JPEG)
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (44, 46, 50))
    dr = ImageDraw.Draw(im)
    # Row 0 (top, v=0.75..1.00): Baeckerei & Cafe | Apotheke
    dr.rectangle([8, 8, 504, 120], fill=(128, 42, 32), outline=(228, 198, 134), width=5)
    _draw_centered(dr, (16, 14, 496, 78), "BAECKEREI & CAFE", _font(42), (248, 236, 206))
    _draw_centered(dr, (16, 76, 496, 114), "FRISCHE BROETCHEN - KONDITOREI", _font(20, False), (235, 206, 152))

    dr.rectangle([520, 8, 1016, 120], fill=(242, 244, 242), outline=(196, 26, 30), width=6)
    dr.rectangle([546, 28, 606, 98], fill=(196, 26, 30))
    _draw_centered(dr, (546, 26, 606, 98), "A", _font(54), (250, 250, 250))
    _draw_centered(dr, (618, 16, 1004, 112), "APOTHEKE", _font(52), (190, 24, 28))

    # Row 1 (v=0.50..0.75): Friseursalon | Nahkauf / Kiosk
    dr.rectangle([8, 136, 504, 248], fill=(38, 44, 52), outline=(204, 186, 146), width=5)
    _draw_centered(dr, (16, 144, 496, 210), "FRISEURSALON", _font(44), (240, 228, 196))
    _draw_centered(dr, (16, 206, 496, 242), "DAMEN & HERREN", _font(22, False), (195, 198, 204))

    dr.rectangle([520, 136, 1016, 248], fill=(24, 92, 54), outline=(244, 212, 62), width=5)
    _draw_centered(dr, (528, 144, 1008, 210), "NAHKAUF MARKT", _font(44), (250, 248, 240))
    _draw_centered(dr, (528, 206, 1008, 242), "LEBENSMITTEL - GETRAENKE", _font(21, False), (242, 220, 112))

    # Row 2 (v=0.25..0.50): Pizzeria | Metzgerei
    dr.rectangle([8, 264, 504, 376], fill=(168, 36, 32), outline=(242, 238, 224), width=5)
    dr.rectangle([16, 272, 42, 368], fill=(30, 132, 62))
    dr.rectangle([42, 272, 68, 368], fill=(244, 244, 240))
    dr.rectangle([68, 272, 94, 368], fill=(198, 34, 34))
    _draw_centered(dr, (104, 272, 496, 368), "TRATTORIA PIZZERIA", _font(36), (250, 246, 236))

    dr.rectangle([520, 264, 1016, 376], fill=(238, 234, 224), outline=(146, 36, 34), width=6)
    _draw_centered(dr, (528, 272, 1008, 336), "LANDMETZGEREI", _font(42), (142, 32, 30))
    _draw_centered(dr, (528, 334, 1008, 370), "NORDHESSISCHE SPEZIALITAETEN", _font(20, False), (62, 54, 50))

    # Row 3 (bottom, v=0.00..0.25): Matte German Apartment Entrance Door | Brushed Aluminum Mailbox/Intercom Panel
    # Left: Warm anthracite/aluminum apartment door with sidelight & push bar (strictly non-glowing matte!)
    dr.rectangle([8, 392, 504, 504], fill=(76, 80, 86), outline=(52, 56, 62), width=6)
    dr.rectangle([28, 404, 180, 494], fill=(46, 54, 62), outline=(165, 170, 176), width=4)  # sidelight dark glass
    dr.rectangle([196, 404, 484, 494], fill=(92, 96, 102), outline=(175, 180, 186), width=4)  # main door leaf
    dr.rectangle([226, 416, 390, 482], fill=(42, 50, 58), outline=(156, 162, 168), width=3)  # door glass insert
    dr.rectangle([416, 424, 430, 476], fill=(214, 218, 222))  # stainless vertical pull handle

    # Right: German apartment mailbox bank (Briefkastenanlage) + intercom
    dr.rectangle([520, 392, 1016, 504], fill=(168, 172, 176), outline=(72, 76, 80), width=6)
    for r in range(2):
        for c in range(4):
            bx0 = 536 + c * 96
            by0 = 404 + r * 46
            dr.rectangle([bx0, by0, bx0 + 88, by0 + 40], fill=(192, 196, 200), outline=(92, 96, 100), width=2)
            dr.rectangle([bx0 + 8, by0 + 8, bx0 + 80, by0 + 14], fill=(56, 58, 62))  # mail slot
            dr.rectangle([bx0 + 18, by0 + 22, bx0 + 62, by0 + 32], fill=(240, 240, 236))  # name tag
    # Intercom speaker & bell buttons on far right
    dr.rectangle([928, 404, 1004, 494], fill=(138, 142, 146), outline=(66, 70, 74), width=2)
    for k in range(5):
        dr.line([(940, 416 + k * 6), (992, 416 + k * 6)], fill=(48, 50, 54), width=2)
    for k in range(4):
        dr.rectangle([942, 452 + k * 9, 976, 458 + k * 9], fill=(238, 238, 232))
        dr.ellipse([982, 452 + k * 9, 989, 459 + k * 9], fill=(215, 198, 92))

    out["seam_shopfront_atlas.jpg"] = _save_jpeg(im, "seam_shopfront_atlas.jpg", quality=88)
    print(f"Generated {len(out)} baseline JPEG textures in {TEX_DIR}")
    return out


if __name__ == "__main__":
    generate_all_textures()
