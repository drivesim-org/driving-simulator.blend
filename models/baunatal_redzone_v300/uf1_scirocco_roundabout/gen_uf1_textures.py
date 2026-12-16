#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
High-Resolution Texture & Signage Atlas Generator for UF-1 (Big Eastern Roundabout & Hotel Scirocco).
Generates:
  1. textures/uf1_signs_atlas.png (1024x1024 baseline PNG/JPEG-ready) - crisp authentic German signage:
     - scirocco_banner (exact Hotel Scirocco front wall vinyl banner from step_103.png)
     - scirocco_fascia (SCIROCCO roofline lettering + blue/gold crest)
     - hotel_vert (vertical H O T E L corner sign)
     - scirocco_chalkboard (A-frame restaurant menu board)
     - scirocco_ausleger (traditional red-and-gold projecting bracket sign)
     - lattemann_shop (Lattemann Immobilien storefront fascia & window strip)
     - laptopklinik_shop (Laptopklinik.com blue storefront sign)
     - city_doener (yellow/brown CITY DOENER fascia + emblem)
     - nimet_markt (royal-blue & red Nimet Markt fascia + produce display panel)
     - neue_apotheke (yellow-white NEUE APOTHEKE + red German Apotheken-A)
  2. textures/uf1_stvo_atlas.png (512x512) - crisp authentic German StVO signs:
     - z350_crosswalk, z215_roundabout, z205_yield, z625_chevron, z222_keepright,
       z314_parking, z314_sub_pkw, z314_sub_2std, bus_h, street_kirchbaunaer, street_nordhoff.
  3. textures/uf1_garage_door_steel.jpg (512x512 baseline SOF0 JPEG) for GarageDoorSteelDE.
  4. textures/uf1_granite_sett_cool.jpg & uf1_granite_sett_cool_nor.jpg (512x512 baseline SOF0 JPEG)
     for cool blue-grey granite cobblestone roundabout truck apron & inner sett kerb (sRGB ~ 124, 130, 136).
  5. textures/uf1_mound_autumn_grass.jpg, uf1_perennial_bed.jpg & uf1_airy_shrub_sprig.png
     for central roundabout dome autumn-leaf turf & low airy perennial groundcover sprigs.
Strictly English/German (ZERO Cyrillic).
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def _font(size, bold=True):
    cands = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# UV rects in Blender bottom-up space: (u0, v0, u1, v1)
# Helper converts top-down pixel rect (x0, y0, x1, y1) in WxH atlas -> Blender (u0, v0, u1, v1)
def _px_to_uv(x0, y0, x1, y1, W=1024, H=1024, pad=2):
    return (
        (x0 + pad) / W,
        1.0 - (y1 - pad) / H,
        (x1 - pad) / W,
        1.0 - (y0 + pad) / H,
    )


SIGN_RECTS_PX = {
    "scirocco_banner":     (0,   0,   768, 224),
    "scirocco_fascia":     (0,   224, 768, 352),
    "hotel_vert":          (768, 0,   912, 640),
    "scirocco_chalkboard": (912, 0,   1024, 224),
    "scirocco_ausleger":   (912, 224, 1024, 416),
    "lattemann_shop":      (0,   352, 768, 496),
    "laptopklinik_shop":   (0,   496, 768, 640),
    "city_doener":         (0,   640, 512, 768),
    "nimet_markt":         (0,   768, 768, 912),
    "nimet_produce":       (512, 640, 1024, 768),
    "neue_apotheke":       (0,   912, 768, 1024),
    "apotheke_a":          (768, 768, 1024, 1024),
}

UF1_SIGN_UVS = {k: _px_to_uv(*r, 1024, 1024, pad=3) for k, r in SIGN_RECTS_PX.items()}

STVO_RECTS_PX = {
    "z350_crosswalk":      (0,   0,   170, 170),
    "z215_roundabout":     (170, 0,   340, 170),
    "z205_yield":          (340, 0,   512, 170),
    "z625_chevron":        (0,   170, 340, 290),
    "z222_keepright":      (340, 170, 512, 340),
    "z314_parking":        (0,   290, 170, 460),
    "z314_sub_pkw":        (170, 290, 340, 390),
    "z314_sub_2std":       (170, 390, 340, 512),
    "bus_h":               (340, 340, 512, 512),
    "street_kirchbaunaer": (0,   460, 170, 512),
}

UF1_STVO_UVS = {k: _px_to_uv(*r, 512, 512, pad=3) for k, r in STVO_RECTS_PX.items()}


def _center_text(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (x1 - x0 - tw) * 0.5 - bb[0]
    ty = y0 + (y1 - y0 - th) * 0.5 - bb[1]
    draw.text((tx, ty), text, font=font, fill=fill)


def build_signs_atlas():
    W, H = 1024, 1024
    im = Image.new("RGB", (W, H), (225, 224, 220))
    dr = ImageDraw.Draw(im)

    # 1. scirocco_banner (0, 0, 768, 224) - exact photo-matched restaurant vinyl banner from step_103.png!
    x0, y0, x1, y1 = SIGN_RECTS_PX["scirocco_banner"]
    # Warm golden-brown wooden/steakhouse background gradient
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0)
        r = int(120 - 52 * t)
        g = int(96 - 48 * t)
        b = int(68 - 36 * t)
        dr.line([(x0, y), (x1, y)], fill=(r, g, b))
    # Savory plated steak & salad visual centerpiece (matching step_103.png banner!)
    dr.ellipse([x0 + 210, y0 + 55, x0 + 545, y0 + 188], fill=(235, 232, 224), outline=(185, 178, 165), width=4)
    dr.ellipse([x0 + 245, y0 + 78, x0 + 475, y0 + 168], fill=(82, 46, 28))  # grilled steak
    # Grill marks & herb garnish
    for gx in range(275, 455, 24):
        dr.line([(x0 + gx, y0 + 92), (x0 + gx + 18, y0 + 154)], fill=(48, 26, 16), width=4)
    for sx, sy, sr, col in [
        (240, 125, 16, (76, 132, 48)), (258, 146, 14, (92, 148, 54)),
        (480, 118, 18, (218, 172, 62)), (496, 142, 15, (205, 156, 48)),
        (462, 148, 12, (195, 52, 42)),
    ]:
        dr.ellipse([x0 + sx - sr, y0 + sy - sr, x0 + sx + sr, y0 + sy + sr], fill=col)
    # Top-left white SCIROCCO badge
    dr.rectangle([x0 + 16, y0 + 14, x0 + 210, y0 + 62], fill=(244, 243, 240))
    _center_text(dr, (x0 + 18, y0 + 14, x0 + 208, y0 + 46), "SCIROCCO", _font(26, True), (36, 72, 126))
    _center_text(dr, (x0 + 18, y0 + 44, x0 + 208, y0 + 60), "HOTEL & RESTAURANT", _font(11, True), (72, 76, 84))
    # Right-side cream round speech bubble ("Schon mal lecker bei uns gegessen?")
    dr.ellipse([x0 + 566, y0 + 16, x0 + 744, y0 + 156], fill=(242, 236, 224), outline=(140, 62, 54), width=4)
    _center_text(dr, (x0 + 576, y0 + 36, x0 + 734, y0 + 72), "Schon mal", _font(21, True), (108, 36, 36))
    _center_text(dr, (x0 + 576, y0 + 68, x0 + 734, y0 + 104), "lecker bei uns", _font(20, True), (108, 36, 36))
    _center_text(dr, (x0 + 576, y0 + 100, x0 + 734, y0 + 134), "gegessen?", _font(21, True), (108, 36, 36))
    # Bottom burgundy strip
    dr.rectangle([x0, y1 - 44, x1, y1], fill=(102, 26, 30))
    _center_text(dr, (x0 + 12, y1 - 42, x1 - 12, y1 - 4), "Wir kochen fuer Sie taeglich frisch von 12.30 - 22 Uhr", _font(22, True), (246, 242, 234))
    dr.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(78, 32, 32), width=3)

    # 2. scirocco_fascia (0, 224, 768, 352) - Hotel Scirocco parapet lettering + blue/gold crest!
    x0, y0, x1, y1 = SIGN_RECTS_PX["scirocco_fascia"]
    dr.rectangle([x0, y0, x1, y1], fill=(208, 206, 200))
    # Crisp dark royal-blue 3D-feel letters SCIROCCO with subtle shadow
    f_sc = _font(84, True)
    dr.text((x0 + 28, y0 + 24), "SCIROCCO", font=f_sc, fill=(28, 38, 56))
    dr.text((x0 + 24, y0 + 20), "SCIROCCO", font=f_sc, fill=(44, 82, 138))
    # Small blue-and-yellow crest emblem right of text (visible in step_103.png!)
    cx_e, cy_e = x0 + 675, y0 + 64
    dr.polygon([(cx_e - 36, cy_e - 34), (cx_e + 36, cy_e - 34), (cx_e + 30, cy_e + 16), (cx_e, cy_e + 38), (cx_e - 30, cy_e + 16)],
               fill=(42, 82, 140), outline=(228, 190, 58), width=4)
    dr.ellipse([cx_e - 16, cy_e - 16, cx_e + 16, cy_e + 16], fill=(235, 198, 66))

    # 3. hotel_vert (768, 0, 912, 640) - Vertical H O T E L plaque on left corner (step_103.png!)
    x0, y0, x1, y1 = SIGN_RECTS_PX["hotel_vert"]
    dr.rectangle([x0, y0, x1, y1], fill=(236, 236, 232))
    dr.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(48, 84, 136), width=5)
    f_hv = _font(86, True)
    letters = ["H", "O", "T", "E", "L"]
    step_y = (y1 - y0 - 40) / len(letters)
    for i, ch in enumerate(letters):
        by0 = y0 + 20 + i * step_y
        _center_text(dr, (x0 + 8, by0, x1 - 8, by0 + step_y), ch, f_hv, (42, 76, 128))

    # 4. scirocco_chalkboard (912, 0, 1024, 224)
    x0, y0, x1, y1 = SIGN_RECTS_PX["scirocco_chalkboard"]
    dr.rectangle([x0, y0, x1, y1], fill=(38, 42, 48))
    dr.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(112, 84, 58), width=6)
    _center_text(dr, (x0 + 10, y0 + 18, x1 - 10, y0 + 54), "SCIROCCO", _font(14, True), (238, 234, 220))
    dr.line([(x0 + 18, y0 + 56), (x1 - 18, y0 + 56)], fill=(190, 184, 168), width=2)
    for li, txt in enumerate(["Tageskarte", "Steaks &", "Schnitzel", "Frisch vom", "Grill", "12:30 - 22h"]):
        _center_text(dr, (x0 + 10, y0 + 66 + li * 24, x1 - 10, y0 + 90 + li * 24), txt, _font(14, False), (218, 216, 206))

    # 5. scirocco_ausleger (912, 224, 1024, 416) - red/gold traditional restaurant hanging sign
    x0, y0, x1, y1 = SIGN_RECTS_PX["scirocco_ausleger"]
    dr.rectangle([x0, y0, x1, y1], fill=(132, 28, 30))
    dr.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], outline=(228, 192, 82), width=4)
    _center_text(dr, (x0 + 10, y0 + 36, x1 - 10, y0 + 96), "HOTEL", _font(22, True), (242, 224, 148))
    _center_text(dr, (x0 + 10, y0 + 96, x1 - 10, y0 + 150), "SCIROCCO", _font(14, True), (250, 246, 236))

    # 6. lattemann_shop (0, 352, 768, 496) - Lattemann Immobilien (step_103_shot_1)
    x0, y0, x1, y1 = SIGN_RECTS_PX["lattemann_shop"]
    dr.rectangle([x0, y0, x1, y1], fill=(240, 242, 245))
    dr.rectangle([x0, y0, x1, y0 + 24], fill=(28, 66, 124))
    dr.rectangle([x0, y1 - 16, x1, y1], fill=(192, 34, 38))
    # Red square logo emblem on left
    dr.rectangle([x0 + 26, y0 + 40, x0 + 98, y0 + 112], fill=(192, 34, 38))
    _center_text(dr, (x0 + 26, y0 + 40, x0 + 98, y0 + 112), "L", _font(54, True), (250, 250, 250))
    _center_text(dr, (x0 + 110, y0 + 30, x1 - 24, y0 + 122), "LATTEMANN IMMOBILIEN", _font(44, True), (24, 52, 98))

    # 7. laptopklinik_shop (0, 496, 768, 640) - Laptopklinik.com (step_109.png)
    x0, y0, x1, y1 = SIGN_RECTS_PX["laptopklinik_shop"]
    dr.rectangle([x0, y0, x1, y1], fill=(22, 82, 152))
    dr.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=(235, 242, 250), width=4)
    _center_text(dr, (x0 + 20, y0 + 22, x1 - 20, y0 + 96), "LAPTOPKLINIK.COM", _font(52, True), (250, 250, 252))
    _center_text(dr, (x0 + 20, y0 + 94, x1 - 20, y1 - 16), "PC & NOTEBOOK SERVICE BAUNATAL", _font(22, True), (190, 224, 252))

    # 8. city_doener (0, 640, 512, 768) - CITY DOENER dark-framed warm yellow/orange fascia (step_97.png!)
    x0, y0, x1, y1 = SIGN_RECTS_PX["city_doener"]
    dr.rectangle([x0, y0, x1, y1], fill=(54, 38, 30))
    dr.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], fill=(244, 202, 32), outline=(188, 42, 24), width=5)
    _center_text(dr, (x0 + 18, y0 + 14, x1 - 18, y1 - 30), "CITY DOENER", _font(50, True), (158, 24, 18))
    _center_text(dr, (x0 + 18, y1 - 36, x1 - 18, y1 - 10), "KEBAP  *  PIZZA  *  SALATE  *  FALAFEL", _font(15, True), (44, 28, 18))

    # 9. nimet_markt (0, 768, 768, 912) - Royal-blue & red Nimet Markt fascia (step_97.png!)
    x0, y0, x1, y1 = SIGN_RECTS_PX["nimet_markt"]
    dr.rectangle([x0, y0, x1, y1], fill=(14, 52, 148))
    dr.rectangle([x0, y1 - 26, x1, y1], fill=(198, 34, 36))
    _center_text(dr, (x0 + 24, y0 + 12, x1 - 24, y1 - 32), "Nimet Markt", _font(72, True), (250, 250, 252))
    _center_text(dr, (x0 + 24, y1 - 26, x1 - 24, y1 - 2), "FRISCHES OBST  *  GEMUESE  *  FLEISCHEREI  *  BACKWAREN", _font(17, True), (252, 244, 212))

    # 10. nimet_produce (512, 640, 1024, 768) - Colorful fresh produce window poster (step_97.png!)
    x0, y0, x1, y1 = SIGN_RECTS_PX["nimet_produce"]
    dr.rectangle([x0, y0, x1, y1], fill=(28, 52, 92))
    dr.rectangle([x0, y0 + 44, x1, y1], fill=(242, 236, 224))
    _center_text(dr, (x0 + 10, y0 + 6, x1 - 10, y0 + 40), "Fleischerei  -  Gemuese  -  Obst  -  Backwaren", _font(19, True), (248, 242, 210))
    rng = random.Random(42)
    cols = [(216, 46, 36), (236, 146, 28), (74, 152, 44), (242, 208, 38), (152, 42, 92)]
    for i in range(46):
        px_c = rng.randint(x0 + 22, x1 - 22)
        py_c = rng.randint(y0 + 62, y1 - 18)
        rr = rng.randint(12, 26)
        dr.ellipse([px_c - rr, py_c - rr, px_c + rr, py_c + rr], fill=cols[i % len(cols)], outline=(52, 46, 38), width=1)

    # 11. neue_apotheke (0, 912, 768, 1024) - Yellow & white NEUE APOTHEKE (step_97.png left!)
    x0, y0, x1, y1 = SIGN_RECTS_PX["neue_apotheke"]
    dr.rectangle([x0, y0, x1, y1], fill=(246, 244, 238))
    dr.rectangle([x0, y0, x1, y0 + 36], fill=(238, 194, 28))
    _center_text(dr, (x0 + 20, y0 + 36, x1 - 20, y1 - 8), "NEUE APOTHEKE", _font(58, True), (192, 26, 28))

    # 12. apotheke_a (768, 768, 1024, 1024) - Red German Apotheken-A blade sign
    x0, y0, x1, y1 = SIGN_RECTS_PX["apotheke_a"]
    dr.rectangle([x0, y0, x1, y1], fill=(246, 246, 244))
    dr.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=(196, 24, 28), width=8)
    _center_text(dr, (x0 + 16, y0 + 16, x1 - 16, y1 - 16), "A", _font(176, True), (196, 24, 28))
    # Small white cross inside A
    cx_a, cy_a = (x0 + x1) // 2, (y0 + y1) // 2 + 26
    dr.rectangle([cx_a - 24, cy_a - 8, cx_a + 24, cy_a + 8], fill=(246, 246, 244))
    dr.rectangle([cx_a - 8, cy_a - 24, cx_a + 8, cy_a + 24], fill=(246, 246, 244))

    out = os.path.join(TEX_DIR, "uf1_signs_atlas.png")
    im.save(out, format="PNG", optimize=True)
    print("Wrote", out, im.size)
    return out


def build_stvo_atlas():
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (235, 235, 232))
    dr = ImageDraw.Draw(im)

    BLUE = (24, 78, 152)
    RED = (196, 28, 30)
    WHITE = (244, 244, 240)
    BLACK = (24, 26, 28)

    # 1. z350_crosswalk (0,0,170,170) - German Zeichen 350 Fussgaengerueberweg
    x0, y0, x1, y1 = STVO_RECTS_PX["z350_crosswalk"]
    dr.rectangle([x0, y0, x1, y1], fill=BLUE)
    dr.rectangle([x0 + 5, y0 + 5, x1 - 5, y1 - 5], outline=WHITE, width=4)
    mx = (x0 + x1) // 2
    dr.polygon([(mx, y0 + 20), (x1 - 18, y1 - 18), (x0 + 18, y1 - 18)], fill=WHITE)
    # Zebra bars at bottom of triangle
    for i in range(5):
        bx = x0 + 36 + i * 21
        dr.polygon([(bx, y1 - 24), (bx + 12, y1 - 24), (bx + 10, y1 - 44), (bx + 2, y1 - 44)], fill=BLACK)
    # Walking pedestrian silhouette
    dr.ellipse([mx - 9, y0 + 54, mx + 9, y0 + 72], fill=BLACK)
    dr.line([(mx, y0 + 72), (mx - 2, y0 + 104)], fill=BLACK, width=9)
    dr.line([(mx - 2, y0 + 82), (mx - 20, y0 + 98)], fill=BLACK, width=6)
    dr.line([(mx - 2, y0 + 82), (mx + 18, y0 + 96)], fill=BLACK, width=6)
    dr.line([(mx - 2, y0 + 104), (mx - 16, y0 + 128)], fill=BLACK, width=7)
    dr.line([(mx - 2, y0 + 104), (mx + 16, y0 + 128)], fill=BLACK, width=7)

    # 2. z215_roundabout (170,0,340,170) - Blue circle with 3 counterclockwise white arrows
    x0, y0, x1, y1 = STVO_RECTS_PX["z215_roundabout"]
    dr.rectangle([x0, y0, x1, y1], fill=BLUE)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    dr.ellipse([x0 + 8, y0 + 8, x1 - 8, y1 - 8], fill=BLUE, outline=WHITE, width=5)
    for k in range(3):
        a0 = k * 120 + 18
        a1 = a0 + 82
        dr.arc([cx - 46, cy - 46, cx + 46, cy + 46], a0, a1, fill=WHITE, width=11)
        ar = math.radians(a0)
        tip = (cx + 46 * math.cos(ar), cy + 46 * math.sin(ar))
        dr.ellipse([tip[0] - 8, tip[1] - 8, tip[0] + 8, tip[1] + 8], fill=WHITE)

    # 3. z205_yield (340,0,512,170) - Red-bordered inverted white triangle
    x0, y0, x1, y1 = STVO_RECTS_PX["z205_yield"]
    dr.rectangle([x0, y0, x1, y1], fill=RED)
    mx = (x0 + x1) // 2
    dr.polygon([(x0 + 10, y0 + 12), (x1 - 10, y0 + 12), (mx, y1 - 10)], fill=RED)
    dr.polygon([(x0 + 36, y0 + 30), (x1 - 36, y0 + 30), (mx, y1 - 40)], fill=WHITE)

    # 4. z625_chevron (0,170,340,290) - White & blue/red German directional chevron board
    x0, y0, x1, y1 = STVO_RECTS_PX["z625_chevron"]
    dr.rectangle([x0, y0, x1, y1], fill=WHITE)
    dr.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], outline=BLUE, width=4)
    cy = (y0 + y1) // 2
    for i in range(3):
        bx = x0 + 32 + i * 96
        dr.polygon([
            (bx, y0 + 14), (bx + 42, y0 + 14),
            (bx + 78, cy),
            (bx + 42, y1 - 14), (bx, y1 - 14),
            (bx + 36, cy),
        ], fill=BLUE)

    # 5. z222_keepright (340,170,512,340) - Blue circle + diagonal white downward-right arrow
    x0, y0, x1, y1 = STVO_RECTS_PX["z222_keepright"]
    dr.rectangle([x0, y0, x1, y1], fill=BLUE)
    dr.ellipse([x0 + 8, y0 + 8, x1 - 8, y1 - 8], fill=BLUE, outline=WHITE, width=5)
    dr.line([(x0 + 48, y0 + 48), (x1 - 46, y1 - 46)], fill=WHITE, width=16)
    dr.polygon([(x1 - 36, y1 - 36), (x1 - 82, y1 - 42), (x1 - 42, y1 - 82)], fill=WHITE)

    # 6. z314_parking (0,290,170,460) - Blue square with crisp white P + arrow
    x0, y0, x1, y1 = STVO_RECTS_PX["z314_parking"]
    dr.rectangle([x0, y0, x1, y1], fill=BLUE)
    dr.rectangle([x0 + 5, y0 + 5, x1 - 5, y1 - 5], outline=WHITE, width=4)
    _center_text(dr, (x0 + 10, y0 + 10, x1 - 10, y1 - 34), "P", _font(104, True), WHITE)
    dr.line([(x0 + 40, y1 - 24), (x1 - 38, y1 - 24)], fill=WHITE, width=7)
    dr.polygon([(x1 - 26, y1 - 24), (x1 - 46, y1 - 36), (x1 - 46, y1 - 12)], fill=WHITE)

    # 7. z314_sub_pkw (170,290,340,390) - White plate with car silhouette
    x0, y0, x1, y1 = STVO_RECTS_PX["z314_sub_pkw"]
    dr.rectangle([x0, y0, x1, y1], fill=WHITE)
    dr.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=BLACK, width=4)
    dr.rounded_rectangle([x0 + 30, y0 + 44, x1 - 30, y0 + 70], radius=6, fill=BLACK)
    dr.polygon([(x0 + 50, y0 + 44), (x0 + 64, y0 + 24), (x1 - 62, y0 + 24), (x1 - 46, y0 + 44)], fill=BLACK)
    dr.ellipse([x0 + 42, y0 + 60, x0 + 66, y0 + 84], fill=BLACK, outline=WHITE, width=3)
    dr.ellipse([x1 - 66, y0 + 60, x1 - 42, y0 + 84], fill=BLACK, outline=WHITE, width=3)

    # 8. z314_sub_2std (170,390,340,512) - Parking disc icon + 2 Std.
    x0, y0, x1, y1 = STVO_RECTS_PX["z314_sub_2std"]
    dr.rectangle([x0, y0, x1, y1], fill=WHITE)
    dr.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=BLACK, width=4)
    dr.rectangle([x0 + 18, y0 + 24, x0 + 64, y1 - 24], fill=BLUE)
    _center_text(dr, (x0 + 18, y0 + 26, x0 + 64, y0 + 64), "P", _font(28, True), WHITE)
    _center_text(dr, (x0 + 70, y0 + 24, x1 - 14, y1 - 24), "2 Std.", _font(25, True), BLACK)

    # 9. bus_h (340,340,512,512) - German yellow/green H bus stop sign
    x0, y0, x1, y1 = STVO_RECTS_PX["bus_h"]
    dr.rectangle([x0, y0, x1, y1], fill=(242, 198, 28))
    dr.ellipse([x0 + 12, y0 + 12, x1 - 12, y1 - 12], fill=(242, 198, 28), outline=(22, 114, 58), width=14)
    _center_text(dr, (x0 + 20, y0 + 20, x1 - 20, y1 - 20), "H", _font(96, True), (22, 114, 58))

    # 10. street_kirchbaunaer (0,460,170,512)
    x0, y0, x1, y1 = STVO_RECTS_PX["street_kirchbaunaer"]
    dr.rectangle([x0, y0, x1, y1], fill=WHITE)
    dr.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=BLACK, width=3)
    _center_text(dr, (x0 + 6, y0 + 4, x1 - 6, y1 - 4), "Kirchbaunaer Str.", _font(13, True), BLACK)

    out = os.path.join(TEX_DIR, "uf1_stvo_atlas.png")
    im.save(out, format="PNG", optimize=True)
    print("Wrote", out, im.size)
    return out


def build_garage_door_tex():
    out = os.path.join(TEX_DIR, "uf1_garage_door_steel.jpg")
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (128, 131, 135))
    dr = ImageDraw.Draw(im)
    # Horizontal ribbed German steel Hormann garage door panels (muted anthracite-grey steel)
    for y in range(0, H, 16):
        dr.line([(0, y), (W, y)], fill=(96, 99, 103), width=2)
        dr.line([(0, y + 3), (W, y + 3)], fill=(154, 157, 160), width=1)
    for y in range(0, H, 128):
        dr.line([(0, y), (W, y)], fill=(74, 77, 81), width=4)
    # Outer recessed frame + black handle lock
    dr.rectangle([0, 0, W - 1, H - 1], outline=(62, 65, 69), width=10)
    dr.rounded_rectangle([W // 2 - 22, H - 96, W // 2 + 22, H - 72], radius=4, fill=(46, 48, 52))
    arr = np.asarray(im, dtype=np.int16)
    rng = np.random.default_rng(103)
    arr = np.clip(arr + rng.integers(-5, 6, size=arr.shape), 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(out, format="JPEG", quality=86, progressive=False)
    print("Wrote", out)
    return out


def build_cool_granite_sett_tex():
    """
    Generates authentic German cool blue-grey granite cobblestone setts (sRGB ~ 124, 130, 136)
    with crisp dark slate-charcoal concentric horizontal stone courses and staggered radial joints,
    plus a matching tangent-space normal map (baseline SOF0 JPEG).
    """
    W, H = 512, 512
    rng = random.Random(20261214)
    np_rng = np.random.default_rng(20261214)

    im = Image.new("RGB", (W, H), (54, 58, 63))
    h_map = np.full((H, W), 0.15, dtype=np.float32)
    dr = ImageDraw.Draw(im)

    course_h = 32
    for row in range(H // course_h):
        y0 = row * course_h
        y1 = y0 + course_h
        off_x = int(rng.uniform(0, 28)) + (16 if (row % 2) else 0)
        x = -off_x
        while x < W:
            sw = rng.randint(26, 36)
            x0c = max(0, x + 2)
            x1c = min(W, x + sw - 2)
            y0c = y0 + 2
            y1c = y1 - 2
            if x1c > x0c + 2:
                dv = rng.randint(-16, 17)
                cool = rng.randint(0, 6)
                r_c = max(88, min(164, 122 + dv))
                g_c = max(94, min(170, 127 + dv + cool // 2))
                b_c = max(98, min(176, 132 + dv + cool))
                dr.rounded_rectangle([x0c, y0c, x1c, y1c], radius=3, fill=(r_c, g_c, b_c))
                dr.line([(x0c + 2, y0c + 1), (x1c - 2, y0c + 1)], fill=(min(188, r_c + 16), min(194, g_c + 16), min(200, b_c + 16)), width=1)
                dr.line([(x0c + 2, y1c - 1), (x1c - 2, y1c - 1)], fill=(max(58, r_c - 26), max(62, g_c - 26), max(68, b_c - 24)), width=1)
                h_map[y0c:y1c, x0c:x1c] = 0.85
                h_map[y0c + 2 : max(y0c + 3, y1c - 2), x0c + 2 : max(x0c + 3, x1c - 2)] = 1.0
            x += sw
    # Scatter realistic tiny November autumn leaves across the granite cobble setts (step_103_shot_2!)
    for _ in range(38):
        lx = rng.randint(6, W - 7)
        ly = rng.randint(6, H - 7)
        dr.ellipse([lx - 3, ly - 2, lx + 3, ly + 2], fill=rng.choice([(156, 108, 42), (138, 86, 34), (172, 126, 48)]))

    arr = np.asarray(im, dtype=np.float32)
    grain = np_rng.normal(0.0, 7.5, (H, W, 1))
    salt = (np_rng.random((H, W, 1)) > 0.94).astype(np.float32) * 16.0
    pepper = (np_rng.random((H, W, 1)) < 0.05).astype(np.float32) * (-15.0)
    arr = np.clip(arr + grain + salt + pepper, 32, 210).astype(np.uint8)

    out_diff = os.path.join(TEX_DIR, "uf1_granite_sett_cool.jpg")
    Image.fromarray(arr).save(out_diff, format="JPEG", quality=88, progressive=False, subsampling=0)

    h_map += np_rng.normal(0.0, 0.04, (H, W)).astype(np.float32)
    dx = np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)
    dy = np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)
    strength = 2.4
    nx_n = -dx * strength
    ny_n = dy * strength
    nz_n = np.ones_like(h_map)
    nlen = np.sqrt(nx_n * nx_n + ny_n * ny_n + nz_n * nz_n)
    nor_rgb = np.stack([
        (nx_n / nlen * 0.5 + 0.5) * 255.0,
        (ny_n / nlen * 0.5 + 0.5) * 255.0,
        (nz_n / nlen * 0.5 + 0.5) * 255.0,
    ], axis=-1)
    out_nor = os.path.join(TEX_DIR, "uf1_granite_sett_cool_nor.jpg")
    Image.fromarray(np.clip(nor_rgb, 0, 255).astype(np.uint8)).save(out_nor, format="JPEG", quality=85, progressive=False)
    print("Wrote", out_diff, "mean_rgb=", arr.mean(axis=(0, 1)).round(1))
    return out_diff, out_nor


def build_autumn_mound_and_sprig_tex():
    """
    Generates:
      1. uf1_mound_autumn_grass.jpg (512x512 baseline SOF0 JPEG): lush green roundabout grass
         organically scattered with golden-ochre, russet, and brown November fallen autumn leaves.
      2. uf1_perennial_bed.jpg (512x512 baseline SOF0 JPEG): rich dark-olive, russet-heather &
         autumn leaf-mulch perennial groundcover cushion for the dome crown.
      3. uf1_airy_shrub_sprig.png (256x256 RGBA PNG): delicate airy multi-twig & russet-olive
         perennial sprig card for natural low groundcover (zero solid square wall appearance!).
    """
    W, H = 512, 512
    rng = random.Random(10302)
    np_rng = np.random.default_rng(10302)
    yy, xx = np.mgrid[0:H, 0:W]

    g_n = np_rng.normal(0.0, 11.0, (H, W))
    patch = 9.0 * np.sin(xx * 2 * math.pi / 128.0) * np.cos(yy * 2 * math.pi / 128.0)
    turf = np.stack([
        86.0 + g_n * 0.70 + patch * 0.45,
        92.0 + g_n * 0.85 + patch * 0.55,
        62.0 + g_n * 0.45 + patch * 0.30,
    ], axis=-1)
    im_g = Image.fromarray(np.clip(turf, 20, 180).astype(np.uint8))
    dr_g = ImageDraw.Draw(im_g)
    leaf_palette = [
        (96, 104, 66), (108, 112, 72), (88, 94, 60),
        (132, 112, 74), (148, 118, 76), (118, 102, 68),
        (104, 88, 60), (92, 98, 64),
    ]
    for _ in range(360):
        lx = rng.randint(4, W - 5)
        ly = rng.randint(4, H - 5)
        rw = rng.randint(3, 6)
        rh = rng.randint(1, 3)
        col = leaf_palette[rng.randrange(len(leaf_palette))]
        dr_g.ellipse([lx - rw, ly - rh, lx + rw, ly + rh], fill=col)
    out_g = os.path.join(TEX_DIR, "uf1_mound_autumn_grass.jpg")
    im_g.save(out_g, format="JPEG", quality=86, progressive=False)

    bed = np.stack([
        74.0 + g_n * 0.9 + 9.0 * np.sin(xx / 19.0),
        70.0 + g_n * 0.9 + 9.0 * np.cos(yy / 23.0),
        50.0 + g_n * 0.5,
    ], axis=-1)
    im_b = Image.fromarray(np.clip(bed, 20, 160).astype(np.uint8))
    dr_b = ImageDraw.Draw(im_b)
    for _ in range(520):
        lx = rng.randint(3, W - 4)
        ly = rng.randint(3, H - 4)
        rr = rng.randint(2, 6)
        col = rng.choice([(88, 82, 56), (102, 86, 58), (80, 78, 54), (116, 96, 64), (94, 74, 52), (108, 92, 62)])
        dr_b.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=col)
    out_b = os.path.join(TEX_DIR, "uf1_perennial_bed.jpg")
    im_b.save(out_b, format="JPEG", quality=86, progressive=False)

    SW, SH = 256, 256
    spr = Image.new("RGBA", (SW, SH), (58, 66, 38, 0))
    drs = ImageDraw.Draw(spr)
    for ti in range(15):
        bx = SW // 2 + rng.randint(-46, 46)
        by = SH - 6
        ang = math.radians(-90 + rng.uniform(-54, 54))
        ln = rng.uniform(115, 215)
        mx_t = bx + math.cos(ang) * (ln * 0.52) + rng.uniform(-14, 14)
        my_t = by + math.sin(ang) * (ln * 0.52)
        tx = bx + math.cos(ang) * ln + rng.uniform(-22, 22)
        ty = max(12, by + math.sin(ang) * ln)
        twig_c = (82 + rng.randint(-12, 12), 66 + rng.randint(-10, 10), 46 + rng.randint(-8, 8), 255)
        drs.line([(bx, by), (mx_t, my_t), (tx, ty)], fill=twig_c, width=3)
        for sub_f in (0.35, 0.55, 0.74, 0.88):
            sx = bx + (tx - bx) * sub_f + rng.uniform(-12, 12)
            sy = by + (ty - by) * sub_f + rng.uniform(-8, 8)
            if sub_f < 0.78 or rng.random() < 0.55:
                lcol = rng.choice([
                    (54, 92, 40, 255), (66, 104, 44, 255),
                    (48, 82, 34, 255), (76, 112, 48, 255), (42, 74, 30, 255),
                ])
                rx_l, ry_l = rng.randint(4, 8), rng.randint(3, 6)
                drs.ellipse([sx - rx_l, sy - ry_l, sx + rx_l, sy + ry_l], fill=lcol)
    out_s = os.path.join(TEX_DIR, "uf1_airy_shrub_sprig.png")
    spr.save(out_s, format="PNG", optimize=True)
    print("Wrote", out_g, out_b, out_s)
    return out_g, out_b, out_s


def build_cool_block_paver_tex():
    """
    Generates authentic German cool neutral-grey running-bond rectangular concrete
    interlocking block pavers (sRGB ~ 146, 150, 154) + tangent-space normal map
    (baseline SOF0 JPEG, ZERO warm terracotta/sand tint!).
    """
    W, H = 512, 512
    rng = random.Random(97012)
    np_rng = np.random.default_rng(97012)

    im = Image.new("RGB", (W, H), (44, 48, 52))
    h_map = np.full((H, W), 0.14, dtype=np.float32)
    dr = ImageDraw.Draw(im)

    row_h = 32   # 16 rows per 512px (~10cm paver width)
    col_w = 64   # 8 bricks per 512px (~20cm paver length, 2:1 German Rechteckpflaster!)
    for row in range(H // row_h):
        y0 = row * row_h
        y1 = y0 + course_h if False else y0 + row_h
        off_x = (col_w // 2) if (row % 2) else 0
        for col in range(-1, W // col_w + 2):
            x0 = col * col_w + off_x
            x1 = x0 + col_w
            x0c = max(0, x0 + 3)
            x1c = min(W, x1 - 3)
            y0c = y0 + 3
            y1c = y1 - 3
            if x1c > x0c + 2:
                dv = rng.randint(-14, 15)
                r_c = max(98, min(168, 128 + dv))
                g_c = max(102, min(172, 132 + dv))
                b_c = max(106, min(176, 136 + dv))
                dr.rectangle([x0c, y0c, x1c, y1c], fill=(r_c, g_c, b_c))
                dr.line([(x0c + 1, y0c + 1), (x1c - 1, y0c + 1)], fill=(min(188, r_c + 16), min(192, g_c + 16), min(196, b_c + 16)), width=1)
                dr.line([(x0c + 1, y1c - 1), (x1c - 1, y1c - 1)], fill=(max(68, r_c - 24), max(72, g_c - 24), max(76, b_c - 22)), width=1)
                h_map[y0c:y1c, x0c:x1c] = 0.88
                h_map[y0c + 2 : max(y0c + 3, y1c - 2), x0c + 2 : max(x0c + 3, x1c - 2)] = 1.0

    arr = np.asarray(im, dtype=np.float32)
    arr = np.clip(arr + np_rng.normal(0.0, 5.5, (H, W, 1)), 42, 215).astype(np.uint8)
    out_d = os.path.join(TEX_DIR, "uf1_cool_block_paver.jpg")
    Image.fromarray(arr).save(out_d, format="JPEG", quality=88, progressive=False, subsampling=0)

    h_map += np_rng.normal(0.0, 0.03, (H, W)).astype(np.float32)
    dx = np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)
    dy = np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)
    nx_n, ny_n = -dx * 2.2, dy * 2.2
    nz_n = np.ones_like(h_map)
    nlen = np.sqrt(nx_n * nx_n + ny_n * ny_n + nz_n * nz_n)
    nor_rgb = np.stack([(nx_n / nlen * 0.5 + 0.5) * 255.0, (ny_n / nlen * 0.5 + 0.5) * 255.0, (nz_n / nlen * 0.5 + 0.5) * 255.0], axis=-1)
    out_n = os.path.join(TEX_DIR, "uf1_cool_block_paver_nor.jpg")
    Image.fromarray(np.clip(nor_rgb, 0, 255).astype(np.uint8)).save(out_n, format="JPEG", quality=85, progressive=False)

    # Also emit pale-grey interlocking concrete block median texture (Heinrich-Nordhoff-Str #71!)
    im_m = Image.new("RGB", (W, H), (78, 82, 86))
    drm = ImageDraw.Draw(im_m)
    rng_m = random.Random(97071)
    for row in range(H // row_h):
        y0 = row * row_h
        y1 = y0 + row_h
        off_x = (col_w // 2) if (row % 2) else 0
        for col in range(-1, W // col_w + 2):
            x0 = col * col_w + off_x
            x1 = x0 + col_w
            x0c, x1c = max(0, x0 + 3), min(W, x1 - 3)
            y0c, y1c = y0 + 3, y1 - 3
            if x1c > x0c + 2:
                dv = rng_m.randint(-10, 11)
                r_c = max(130, min(172, 150 + dv))
                g_c = max(132, min(175, 153 + dv))
                b_c = max(134, min(178, 156 + dv))
                drm.rectangle([x0c, y0c, x1c, y1c], fill=(r_c, g_c, b_c))
                drm.line([(x0c + 1, y0c + 1), (x1c - 1, y0c + 1)], fill=(min(198, r_c + 16), min(200, g_c + 16), min(202, b_c + 16)), width=1)
                drm.line([(x0c + 1, y1c - 1), (x1c - 1, y1c - 1)], fill=(max(94, r_c - 24), max(96, g_c - 24), max(98, b_c - 24)), width=1)
    arr_m = np.asarray(im_m, dtype=np.float32)
    arr_m = np.clip(arr_m + np_rng.normal(0.0, 4.2, (H, W, 1)), 66, 192).astype(np.uint8)
    out_m = os.path.join(TEX_DIR, "uf1_median_buff_paver.jpg")
    Image.fromarray(arr_m).save(out_m, format="JPEG", quality=86, progressive=False, subsampling=0)
    print("Wrote", out_d, "mean_rgb=", arr.mean(axis=(0, 1)).round(1), "| median=", arr_m.mean(axis=(0, 1)).round(1))
    return out_d, out_n


if __name__ == "__main__":
    build_signs_atlas()
    build_stvo_atlas()
    build_garage_door_tex()
    build_cool_granite_sett_tex()
    build_cool_block_paver_tex()
    build_autumn_mound_and_sprig_tex()
