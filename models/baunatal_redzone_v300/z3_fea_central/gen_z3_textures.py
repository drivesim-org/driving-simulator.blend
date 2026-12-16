#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generates all Street View-accurate baseline JPEG & PNG textures for Z3 (bz_fea_central_corridor).
Strictly baseline JPEG (progressive=False, 0 SOF2), crisp RGBA PNG for signage/stencils,
0 WebP, 0 Cyrillic.
"""

import math
import os
import random
import sys
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw, ImageFont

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


def _save_jpg(im, name, quality=86):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=0)
    with open(p, "rb") as f:
        assert b"\xff\xc2" not in f.read(), f"SOF2 detected in {name}"
    return p


def _save_png(im, name):
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True)
    return p


# Signage atlas UVs (OpenGL / glTF v=0 bottom, v=1 top on 1024x1024 atlas)
Z3_SIGN_UVS = {
    # Row 0 (y=0..256 -> v=0.75..1.00)
    "polizei_fascia":  (0.01, 0.76, 0.49, 0.99),
    "polizei_monument": (0.51, 0.76, 0.74, 0.99),
    "aldi_logo":       (0.76, 0.76, 0.99, 0.99),
    # Row 1 (y=256..512 -> v=0.50..0.75)
    "eam_logo":        (0.01, 0.51, 0.24, 0.74),
    "musikschule":     (0.26, 0.51, 0.74, 0.74),
    "hotel_yellow":    (0.76, 0.51, 0.99, 0.74),
    # Row 2 (y=512..768 -> v=0.25..0.50)
    "stadthalle":      (0.01, 0.26, 0.49, 0.49),
    "best_western":    (0.51, 0.26, 0.99, 0.49),
    # Row 3 (y=768..1024 -> v=0.00..0.25)
    "p4_sign":         (0.01, 0.01, 0.12, 0.24),
    "p2_sign":         (0.13, 0.01, 0.24, 0.24),
    "bus_h":           (0.26, 0.01, 0.37, 0.24),
    "z222":            (0.38, 0.01, 0.49, 0.24),
    "z314_p":          (0.51, 0.01, 0.62, 0.24),
    "z306_prio":       (0.63, 0.01, 0.74, 0.24),
    "z350_walk":       (0.76, 0.01, 0.87, 0.24),
    "cycle_bike":      (0.88, 0.01, 0.99, 0.24),
}


def generate_all():
    rng = random.Random(20260303)
    np_rng = np.random.default_rng(20260303)

    # 1. Fine German Reibeputz stucco base (grayscale high-key for clean linear RGB tinting)
    yy, xx = np.mgrid[0:512, 0:512]
    grain = (
        228.0
        + 6.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 4.0 * np.sin((xx + 2 * yy) * 2 * math.pi / 64.0)
        + np_rng.normal(0.0, 7.5, (512, 512))
    )
    st = np.stack([grain, grain * 0.995, grain * 0.985], axis=-1)
    _save_jpg(Image.fromarray(np.clip(st, 175, 252).astype(np.uint8)), "z3_stucco_base.jpg")

    # 2. Second Home Jugendzentrum lower colorful mural + warm terracotta upper plaster (step_23_shot_1)
    im = Image.new("RGB", (1024, 512), (168, 76, 56))
    d = ImageDraw.Draw(im)
    # Subtle plaster mottling
    arr = np.array(im, dtype=np.float32) + np_rng.normal(0.0, 6.0, (512, 1024, 1))
    im = Image.fromarray(np.clip(arr, 40, 240).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # Lower 45% (y=280..512): colorful youth center street-art mural panels
    d.rectangle([0, 290, 1024, 512], fill=(125, 132, 140))
    mural_cols = [
        (58, 128, 188), (225, 175, 48), (196, 62, 58), (74, 162, 118),
        (236, 232, 222), (118, 86, 166), (232, 118, 44), (48, 84, 122),
    ]
    for i in range(42):
        mx0 = rng.randint(0, 960)
        my0 = rng.randint(296, 460)
        mw = rng.randint(36, 120)
        mh = rng.randint(28, 110)
        col = rng.choice(mural_cols)
        if i % 3 == 0:
            d.polygon([(mx0, my0 + mh), (mx0 + mw // 2, my0), (mx0 + mw, my0 + mh)], fill=col)
        elif i % 3 == 1:
            d.ellipse([mx0, my0, mx0 + mw, my0 + mh], fill=col)
        else:
            d.rectangle([mx0, my0, mx0 + mw, my0 + mh], fill=col)
    # Dark clean base plinth stripe
    d.rectangle([0, 488, 1024, 512], fill=(92, 94, 96))
    _save_jpg(im, "z3_second_home_mural.jpg")

    # 3. EAM deep red-brown clinker brick (step_58_shot_2)
    im = Image.new("RGB", (512, 512), (96, 88, 84))  # mortar
    d = ImageDraw.Draw(im)
    bw, bh = 32, 12
    for r in range(512 // bh + 1):
        off = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw + 2):
            x0 = c * bw + off
            y0 = r * bh
            v = rng.randint(-14, 14)
            tone = rng.choice([(112, 56, 46), (98, 48, 42), (124, 62, 48), (88, 46, 44), (116, 58, 50)])
            col = (
                max(55, min(155, tone[0] + v)),
                max(30, min(95, tone[1] + v // 2)),
                max(28, min(88, tone[2] + v // 2)),
            )
            d.rectangle([x0 + 1, y0 + 1, x0 + bw - 2, y0 + bh - 2], fill=col)
    _save_jpg(im, "z3_eam_red_brick.jpg")

    # 4. EAM light-grey precast concrete fascia band (step_58_shot_1 & 2)
    arr = np.full((256, 512, 3), [172, 174, 171], dtype=np.float32)
    arr += np_rng.normal(0.0, 5.5, (256, 512, 1))
    im = Image.fromarray(np.clip(arr, 130, 210).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for jx in (0, 128, 256, 384):
        d.line([(jx, 0), (jx, 255)], fill=(128, 130, 127), width=2)
    d.rectangle([0, 0, 511, 10], fill=(118, 122, 124))  # metal coping line
    _save_jpg(im, "z3_eam_conc_fascia.jpg")

    # 5. Polizeirevier East Wing pale sage/mint-grey metallic cassette panels (step_75_shot_3)
    im = Image.new("RGB", (512, 512), (144, 152, 146))
    d = ImageDraw.Draw(im)
    pw, ph = 128, 64
    for r in range(512 // ph):
        for c in range(512 // pw):
            v = rng.randint(-4, 5)
            col = (182 + v, 194 + v, 184 + v)
            d.rectangle([c * pw + 2, r * ph + 2, (c + 1) * pw - 2, (r + 1) * ph - 2], fill=col)
    _save_jpg(im, "z3_polizei_sage_clad.jpg")

    # 6. Dark charcoal architectural facade cladding (Polizei West Wing & Modern Anthracite #9-17 FEA!)
    im = Image.new("RGB", (512, 512), (34, 38, 42))
    d = ImageDraw.Draw(im)
    pw, ph = 64, 32
    for r in range(512 // ph):
        off = 32 if (r % 2 == 1) else 0
        for c in range(-1, 512 // pw + 2):
            v = rng.randint(-5, 6)
            col = (54 + v, 58 + v, 62 + v)
            d.rectangle([c * pw + off + 1, r * ph + 1, (c + 1) * pw + off - 2, (r + 1) * ph - 2], fill=col)
    _save_jpg(im, "z3_polizei_charcoal_clad.jpg")

    # 7. Musikschule burgundy-red exterior Raffstore venetian blinds (step_58_shot_4)
    im = Image.new("RGB", (256, 256), (142, 42, 52))
    d = ImageDraw.Draw(im)
    for sy in range(0, 256, 8):
        d.rectangle([0, sy, 255, sy + 4], fill=(166, 52, 64))
        d.rectangle([0, sy + 5, 255, sy + 7], fill=(104, 28, 36))
    # Subtle vertical guide cords
    for sx in (36, 128, 220):
        d.line([(sx, 0), (sx, 255)], fill=(86, 24, 30), width=2)
    _save_jpg(im, "z3_burgundy_raffstore.jpg")

    # 8. Roof tiles: anthracite slate/concrete, terracotta clay, weathered brown clay
    def _make_roof_tiles(fname, base_rgb, shade_rgb, hi_rgb):
        im = Image.new("RGB", (512, 512), shade_rgb)
        d = ImageDraw.Draw(im)
        tw, th = 24, 32
        for r in range(512 // th):
            for c in range(512 // tw + 1):
                x0, y0 = c * tw, r * th
                v = rng.randint(-8, 8)
                col = tuple(max(18, min(230, ch + v)) for ch in base_rgb)
                d.rectangle([x0 + 1, y0 + 2, x0 + tw - 2, y0 + th - 2], fill=col)
                d.rectangle([x0 + 3, y0 + 3, x0 + 9, y0 + th - 4], fill=tuple(max(20, min(235, ch + v)) for ch in hi_rgb))
                d.line([(x0, y0 + th - 1), (x0 + tw, y0 + th - 1)], fill=shade_rgb, width=2)
        _save_jpg(im, fname)

    _make_roof_tiles("z3_roof_anthracite.jpg", (54, 58, 64), (32, 35, 40), (74, 78, 86))
    _make_roof_tiles("z3_roof_terracotta.jpg", (158, 66, 44), (96, 38, 26), (182, 82, 56))
    _make_roof_tiles("z3_roof_brown_tile.jpg", (112, 74, 56), (72, 46, 36), (132, 90, 68))

    # 9. Dark anthracite woven PVC privacy fence (#20 FEA, step_21_shot_1 & step_23_shot_3)
    im = Image.new("RGB", (512, 256), (48, 52, 56))
    d = ImageDraw.Draw(im)
    sh = 20
    for r in range(256 // sh + 1):
        y0 = r * sh
        for c in range(0, 512, 24):
            alt = ((r + c // 24) % 2 == 0)
            col = (64, 68, 72) if alt else (50, 54, 58)
            d.rectangle([c, y0 + 1, c + 23, y0 + sh - 2], fill=col)
            d.line([(c, y0), (c, y0 + sh)], fill=(36, 38, 42), width=2)
        d.line([(0, y0), (511, y0)], fill=(34, 36, 40), width=2)
    _save_jpg(im, "z3_pvc_fence_weave.jpg")

    # 10. Clipped green privet hedge (Formhecke, step_30 & step_32_shot_1)
    base = np.zeros((512, 512, 3), dtype=np.float32)
    base[:, :, 0] = 52.0
    base[:, :, 1] = 86.0
    base[:, :, 2] = 36.0
    for _ in range(9000):
        lx = rng.randint(0, 506)
        ly = rng.randint(0, 506)
        lw = rng.randint(3, 8)
        lh = rng.randint(3, 8)
        v = rng.randint(-26, 30)
        base[ly : ly + lh, lx : lx + lw, 0] = 52 + v * 0.7
        base[ly : ly + lh, lx : lx + lw, 1] = 88 + v * 1.1
        base[ly : ly + lh, lx : lx + lw, 2] = 36 + v * 0.5
    _save_jpg(Image.fromarray(np.clip(base, 18, 155).astype(np.uint8)), "z3_hedge_privet.jpg")

    # 11. Warm beige/tan concrete block pavers (east boulevard sidewalk & median, step_58_shot_1 & 3)
    im = Image.new("RGB", (512, 512), (138, 132, 118))
    d = ImageDraw.Draw(im)
    bw, bh = 32, 16
    for r in range(512 // bh):
        off = (bw // 2) if (r % 2 == 1) else 0
        for c in range(-1, 512 // bw + 2):
            x0, y0 = c * bw + off, r * bh
            v = rng.randint(-12, 12)
            col = (max(145, min(218, 188 + v)), max(136, min(206, 178 + v)), max(116, min(186, 154 + v)))
            d.rectangle([x0 + 1, y0 + 1, x0 + bw - 2, y0 + bh - 2], fill=col)
    _save_jpg(im, "z3_beige_pavers.jpg")

    # 12. Smooth weathered dark-grey asphalt sidewalk / parking bay
    arr = np.full((512, 512, 3), [86, 89, 92], dtype=np.float32)
    arr += np_rng.normal(0.0, 9.0, (512, 512, 1))
    arr += 5.0 * np.sin(xx * 2 * math.pi / 96.0) * np.cos(yy * 2 * math.pi / 96.0)[:, :, None] if False else 0
    _save_jpg(Image.fromarray(np.clip(arr, 52, 132).astype(np.uint8)), "z3_asphalt_sidewalk.jpg")

    # 13. Mowed German grass verge & berm
    base = np.zeros((512, 512, 3), dtype=np.float32)
    base[:, :, 0] = 74.0
    base[:, :, 1] = 112.0
    base[:, :, 2] = 44.0
    mottle = (
        9.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
        + 6.0 * np.sin((xx + yy) * 2 * math.pi / 64.0)
        + np_rng.normal(0.0, 9.0, (512, 512))
    )
    base[:, :, 0] += mottle * 0.65
    base[:, :, 1] += mottle * 1.05
    base[:, :, 2] += mottle * 0.45
    _save_jpg(Image.fromarray(np.clip(base, 34, 165).astype(np.uint8)), "z3_grass_verge.jpg")

    # 14. Red clay tennis court (Sandplatz, 512x1024 UV mapped directly onto court rectangle!)
    arr = np.full((1024, 512, 3), [172, 76, 52], dtype=np.float32)
    arr += np_rng.normal(0.0, 8.0, (1024, 512, 1))
    im = Image.fromarray(np.clip(arr, 118, 212).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # Crisp white regulation tennis court lines (doubles + singles + service boxes)
    W_c, H_c = 512, 1024
    mx, my = 68, 120
    sx = 104  # singles inset
    sy_s = 290  # service line from baseline
    lw = 6
    d.rectangle([mx, my, W_c - mx, H_c - my], outline=(244, 244, 240), width=lw)
    d.line([(sx, my), (sx, H_c - my)], fill=(244, 244, 240), width=lw)
    d.line([(W_c - sx, my), (W_c - sx, H_c - my)], fill=(244, 244, 240), width=lw)
    d.line([(sx, my + sy_s), (W_c - sx, my + sy_s)], fill=(244, 244, 240), width=lw)
    d.line([(sx, H_c - my - sy_s), (W_c - sx, H_c - my - sy_s)], fill=(244, 244, 240), width=lw)
    d.line([(W_c // 2, my + sy_s), (W_c // 2, H_c - my - sy_s)], fill=(244, 244, 240), width=lw)
    d.line([(W_c // 2, my), (W_c // 2, my + 18)], fill=(244, 244, 240), width=lw)
    d.line([(W_c // 2, H_c - my - 18), (W_c // 2, H_c - my)], fill=(244, 244, 240), width=lw)
    _save_jpg(im, "z3_red_clay_tennis.jpg")

    # 15. Solar PV array texture
    im = Image.new("RGB", (512, 512), (22, 38, 72))
    d = ImageDraw.Draw(im)
    for gx in range(0, 512, 64):
        d.line([(gx, 0), (gx, 511)], fill=(170, 182, 198), width=4)
        for sx in range(gx + 16, gx + 64, 16):
            d.line([(sx, 0), (sx, 511)], fill=(54, 76, 118), width=1)
    for gy in range(0, 512, 128):
        d.line([(0, gy), (511, gy)], fill=(170, 182, 198), width=4)
        for sy in range(gy + 32, gy + 128, 32):
            d.line([(0, sy), (511, sy)], fill=(54, 76, 118), width=1)
    _save_jpg(im, "z3_solar_pv.jpg")

    # 16. Opaque matte ribbed steel garage door (GarageDoorSteelDE, NEVER emissive!)
    im = Image.new("RGB", (512, 512), (176, 178, 176))
    d = ImageDraw.Draw(im)
    for ry in range(0, 512, 24):
        d.rectangle([8, ry + 2, 504, ry + 18], fill=(186, 188, 185))
        d.line([(8, ry + 20), (504, ry + 20)], fill=(122, 125, 124), width=3)
    d.rectangle([0, 0, 511, 511], outline=(98, 100, 102), width=8)
    d.rectangle([238, 342, 274, 360], fill=(42, 44, 48))
    _save_jpg(im, "z3_garage_door_steel.jpg")

    # 17. Brutalist board-formed concrete (Stadthalle Baunatal, step_75_shot_2)
    im = Image.new("RGB", (512, 512), (160, 158, 152))
    d = ImageDraw.Draw(im)
    for gx in range(0, 512, 64):
        d.rectangle([gx + 4, 12, gx + 58, 500], fill=(174, 172, 166), outline=(122, 120, 114), width=4)
        d.rectangle([gx + 16, 44, gx + 46, 468], fill=(150, 148, 142), outline=(186, 184, 178), width=3)
    _save_jpg(im, "z3_brutalist_concrete.jpg")

    # 18. Granite / concrete curb (Bordstein)
    arr = np.full((256, 256, 3), [158, 160, 158], dtype=np.int16)
    arr += np_rng.integers(-16, 17, size=(256, 256, 1))
    im = Image.fromarray(np.clip(arr, 110, 206).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for jx in (0, 128):
        d.line([(jx, 0), (jx, 255)], fill=(96, 98, 96), width=3)
    _save_jpg(im, "z3_granite_curb.jpg")

    # 19. Open soil/mulch + sparse grass for tree pits (Baumscheiben, 0 baked trees!)
    base = np.zeros((256, 256, 3), dtype=np.float32)
    base[:, :, 0] = 86.0
    base[:, :, 1] = 82.0
    base[:, :, 2] = 56.0
    base += np_rng.normal(0.0, 14.0, (256, 256, 3)) * np.array([0.8, 1.0, 0.6])
    _save_jpg(Image.fromarray(np.clip(base, 36, 138).astype(np.uint8)), "z3_soil_mulch.jpg")

    # 20. Z3 Crisp Signage & StVO Atlas (1024x1024 RGBA PNG)
    img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    # Row 0 (y=0..256): polizei_fascia, polizei_monument, aldi_logo
    dr.rectangle([8, 8, 504, 248], fill=(184, 196, 186, 255))
    _draw_centered(dr, (16, 20, 496, 236), "POLIZEI", _font(104), (24, 28, 30, 255))

    dr.rectangle([520, 8, 760, 248], fill=(22, 84, 164, 255))
    dr.rectangle([520, 198, 760, 248], fill=(235, 238, 240, 255))
    _draw_centered(dr, (526, 24, 754, 190), "POLIZEI", _font(48), (248, 250, 252, 255))

    dr.rectangle([776, 8, 1016, 248], fill=(16, 42, 118, 255), outline=(238, 128, 18, 255), width=14)
    dr.rectangle([796, 28, 996, 228], fill=(22, 62, 156, 255), outline=(64, 178, 232, 255), width=8)
    _draw_centered(dr, (796, 40, 996, 216), "ALDI", _font(64), (250, 250, 252, 255))

    # Row 1 (y=256..512): eam_logo, musikschule, hotel_yellow
    dr.rectangle([8, 264, 248, 504], fill=(242, 244, 242, 255), outline=(56, 62, 66, 255), width=6)
    dr.ellipse([26, 316, 106, 396], fill=(42, 148, 68, 255))
    _draw_centered(dr, (108, 300, 238, 412), "EAM", _font(50), (22, 74, 142, 255))
    _draw_centered(dr, (20, 424, 236, 492), "NETZ", _font(32), (62, 66, 70, 255))

    dr.rectangle([264, 264, 760, 504], fill=(244, 242, 238, 255), outline=(144, 42, 52, 255), width=10)
    _draw_centered(dr, (274, 290, 750, 390), "MUSIKSCHULE", _font(54), (48, 44, 42, 255))
    _draw_centered(dr, (274, 392, 750, 480), "BAUNATAL e.V.", _font(44), (144, 42, 52, 255))

    dr.rectangle([776, 264, 1016, 504], fill=(238, 198, 26, 255), outline=(34, 38, 42, 255), width=8)
    _draw_centered(dr, (782, 280, 1010, 488), "HOTEL", _font(56), (20, 28, 48, 255))

    # Row 2 (y=512..768): stadthalle, best_western
    dr.rectangle([8, 520, 504, 760], fill=(46, 50, 56, 255), outline=(218, 220, 224, 255), width=6)
    _draw_centered(dr, (16, 540, 496, 650), "STADTHALLE", _font(58), (244, 246, 248, 255))
    _draw_centered(dr, (16, 650, 496, 740), "BAUNATAL", _font(46), (218, 224, 230, 255))

    dr.rectangle([520, 520, 1016, 760], fill=(20, 56, 122, 255), outline=(232, 186, 46, 255), width=10)
    _draw_centered(dr, (530, 540, 1006, 646), "Best Western", _font(58), (248, 248, 250, 255))
    _draw_centered(dr, (530, 646, 1006, 742), "Hotel Ambassador", _font(44), (244, 204, 76, 255))

    # Row 3 (y=768..1024): 8 compact StVO & facility signs (each 128px wide x 256px tall)
    # p4_sign (0..128)
    dr.rectangle([8, 776, 120, 1016], fill=(18, 78, 162, 255), outline=(244, 244, 244, 255), width=5)
    _draw_centered(dr, (12, 796, 116, 930), "P4", _font(64), (248, 248, 248, 255))
    _draw_centered(dr, (10, 938, 118, 1004), "Sport", _font(24), (244, 244, 244, 255))

    # p2_sign (128..256)
    dr.rectangle([136, 776, 248, 1016], fill=(18, 78, 162, 255), outline=(244, 244, 244, 255), width=5)
    _draw_centered(dr, (140, 796, 244, 930), "P2", _font(64), (248, 248, 248, 255))
    _draw_centered(dr, (138, 938, 246, 1004), "City", _font(26), (244, 244, 244, 255))

    # bus_h (256..384)
    dr.ellipse([268, 836, 372, 940], fill=(242, 198, 24, 255), outline=(22, 114, 52, 255), width=8)
    _draw_centered(dr, (268, 836, 372, 940), "H", _font(64), (22, 114, 52, 255))

    # z222 keep right (384..512)
    dr.ellipse([392, 832, 504, 944], fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=6)
    dr.line([(422, 862), (474, 914)], fill=(248, 248, 248, 255), width=12)
    dr.polygon([(484, 924), (446, 918), (478, 886)], fill=(248, 248, 248, 255))

    # z314_p (512..640)
    dr.rectangle([524, 832, 628, 944], fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=5)
    _draw_centered(dr, (524, 832, 628, 944), "P", _font(74), (248, 248, 248, 255))

    # z306_prio diamond (640..768)
    cx_p, cy_p = 704, 888
    dr.polygon([(cx_p, cy_p - 54), (cx_p + 54, cy_p), (cx_p, cy_p + 54), (cx_p - 54, cy_p)], fill=(248, 248, 246, 255), outline=(24, 24, 26, 255), width=4)
    dr.polygon([(cx_p, cy_p - 34), (cx_p + 34, cy_p), (cx_p, cy_p + 34), (cx_p - 34, cy_p)], fill=(242, 198, 22, 255))

    # z350_walk (768..896)
    dr.rectangle([778, 832, 886, 944], fill=(18, 78, 168, 255), outline=(246, 246, 246, 255), width=5)
    dr.polygon([(832, 844), (874, 932), (790, 932)], fill=(248, 248, 246, 255))
    dr.ellipse([825, 876, 839, 890], fill=(22, 22, 24, 255))
    dr.line([(832, 892), (832, 916)], fill=(22, 22, 24, 255), width=6)

    # cycle_bike red-surface white bicycle stencil (896..1024)
    dr.rectangle([900, 776, 1020, 1016], fill=(184, 58, 54, 255))
    # White dashed edges
    for dy_d in range(784, 1010, 32):
        dr.rectangle([902, dy_d, 912, dy_d + 16], fill=(244, 244, 240, 255))
        dr.rectangle([1008, dy_d, 1018, dy_d + 16], fill=(244, 244, 240, 255))
    # Stylized white bicycle icon in center
    dr.ellipse([932, 844, 964, 876], outline=(248, 248, 244, 255), width=5)
    dr.ellipse([956, 916, 988, 948], outline=(248, 248, 244, 255), width=5)
    dr.line([(948, 860), (964, 896), (972, 932)], fill=(248, 248, 244, 255), width=5)
    dr.line([(940, 892), (980, 892)], fill=(248, 248, 244, 255), width=5)

    _save_png(img, "z3_signs_atlas.png")
    print("Generated all 22 Z3 textures in:", TEX_DIR)


if __name__ == "__main__":
    generate_all()
