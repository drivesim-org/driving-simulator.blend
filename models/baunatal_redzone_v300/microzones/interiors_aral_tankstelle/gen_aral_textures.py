#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_aral_textures.py -- Generates all crisp textures for the Baunatal Aral
Tankstelle & Car-Wash enterable forecourt interior module
(bz_aral_forecourt_interior).

Outputs strictly baseline SOF0 JPEG / PNG images into ./textures/:
  - Canopy fascia (blue Aral band, tileable + end panel), canopy soffit LED panels,
    roof membrane, pump dispenser face/side, price totem, shop fascia banner
  - Glazed REWE To Go / PetitBistro interior backdrops (drinks coolers, shelves,
    coffee-bar wall, checkout wall, gondola, counter, tile floor, ceiling, menu)
  - Aral SuperWash fascia + interior bay graphic + wet concrete floor,
    vacuum / air-water post signs, forecourt apron with painted markings
  - Clear shopfront glass (RGBA blend texture) + concrete PBR copies

Strictly ASCII identifiers and text (zero Cyrillic) so the master redzone audit
passes with 0 Cyrillic across .py / .json files.
"""

import math
import os
import random
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
PBR_LIB = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/pbr_lib"

FONT_XBOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedExtraBold.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedBold.ttf"
FONT_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"

ARAL_BLUE = (10, 62, 174)
ARAL_BLUE_DEEP = (5, 38, 118)
ARAL_BLUE_LIGHT = (32, 112, 224)
ARAL_CYAN = (86, 196, 244)
ARAL_TEAL = (22, 164, 140)
ARAL_WHITE = (247, 251, 255)
ARAL_DARK = (14, 20, 30)
REWE_RED = (204, 20, 28)
REWE_GREEN = (0, 150, 64)


def load_font(size, style="xbold"):
    paths = {
        "xbold": [FONT_XBOLD, FONT_BOLD, FONT_DEJAVU],
        "bold": [FONT_BOLD, FONT_SANS_B, FONT_DEJAVU],
        "sans": [FONT_SANS_B, FONT_DEJAVU],
        "dejavu": [FONT_DEJAVU, FONT_BOLD],
    }[style]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def fit_text(dr, box, text, style="xbold", max_size=80, fill=(255, 255, 255),
             min_size=8, stroke=0, align="center", italic=False):
    """Draw text centered (or left/right aligned) inside box=(x0,y0,x1,y1), auto-fit."""
    x0, y0, x1, y1 = box
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    fs = int(max_size)
    while fs >= min_size:
        fnt = load_font(fs, style)
        bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= bw and th <= bh:
            break
        fs -= 1
    fnt = load_font(fs, style)
    bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if align == "center":
        tx = x0 + (bw - tw) // 2 - bb[0]
    elif align == "left":
        tx = x0 - bb[0]
    else:
        tx = x1 - tw - bb[0]
    ty = y0 + (bh - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
    return fs


def save_jpg(im, name, quality=82):
    os.makedirs(TEX_DIR, exist_ok=True)
    path = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True,
                           progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, f"SOF2 progressive marker in {path}"
    return path


def save_png(im, name):
    os.makedirs(TEX_DIR, exist_ok=True)
    path = os.path.join(TEX_DIR, name)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


# ------------------------------------------------------------------------------
# Brand emblem helpers
# ------------------------------------------------------------------------------

def draw_aral_diamond(dr, cx, cy, r, bg=None, fg=ARAL_WHITE, cyan=ARAL_CYAN, outline=True):
    """Stylized Aral blue diamond with white ring + light-blue wave wing."""
    pts = [(cx, cy - r), (cx + r * 0.82, cy), (cx, cy + r), (cx - r * 0.82, cy)]
    if bg is not None:
        dr.polygon(pts, fill=bg)
    if outline:
        for w in range(max(2, int(r * 0.085)), 0, -1):
            dr.line(pts + [pts[0]], fill=fg, width=w, joint="curve")
    # inner stylized wing / wave (two curved feather polygons)
    wing_hi = [
        (cx - r * 0.42, cy + r * 0.10),
        (cx - r * 0.08, cy - r * 0.42),
        (cx + r * 0.10, cy - r * 0.40),
        (cx - r * 0.20, cy + r * 0.08),
        (cx + r * 0.34, cy - r * 0.12),
        (cx + r * 0.42, cy + r * 0.04),
        (cx - r * 0.10, cy + r * 0.30),
        (cx - r * 0.44, cy + r * 0.34),
    ]
    dr.polygon(wing_hi, fill=fg)
    wing_lo = [
        (cx - r * 0.40, cy + r * 0.40),
        (cx - r * 0.04, cy + r * 0.16),
        (cx + r * 0.10, cy + r * 0.24),
        (cx - r * 0.20, cy + r * 0.48),
        (cx - r * 0.38, cy + r * 0.50),
    ]
    dr.polygon(wing_lo, fill=cyan)


def draw_aral_lockup(dr, box, bg_blue=True, dark_text=False, show_pulse=False):
    """Draw Aral diamond + wordmark centered in box."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    r = h * 0.42
    word = "Aral"
    fw = int(w * 0.56)
    # measure text to place diamond + word
    fs = int(h * 0.80)
    fnt = load_font(fs, "xbold")
    bb = dr.textbbox((0, 0), word, font=fnt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    while (tw + r * 1.7) > w and fs > 10:
        fs -= 1
        fnt = load_font(fs, "xbold")
        bb = dr.textbbox((0, 0), word, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tot = tw + r * 1.75
    sx = x0 + (w - tot) / 2.0
    cx = sx + r * 0.82
    cy = y0 + h * 0.50
    txt_fill = ARAL_BLUE if dark_text else ARAL_WHITE
    outline_col = ARAL_BLUE if dark_text else ARAL_WHITE
    draw_aral_diamond(dr, cx, cy, r, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    tx = sx + r * 1.75 - bb[0]
    ty = y0 + (h - th) / 2.0 - bb[1]
    dr.text((tx, ty), word, font=fnt, fill=txt_fill)
    if show_pulse:
        pfs = max(10, int(h * 0.24))
        fit_text(dr, (x1 - w * 0.22, y1 - h * 0.36, x1 - 4, y1 - 2), "pulse",
                 style="bold", max_size=pfs, fill=ARAL_CYAN, min_size=8, align="right")


def draw_rewe_togo(dr, box):
    """Green/red REWE To Go storefront lockup inside box."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    pad = h * 0.10
    dr.rounded_rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], radius=int(h * 0.14),
                         fill=(250, 250, 248), outline=(0, 120, 52), width=max(2, int(h * 0.06)))
    # REWE word in red bold
    fw = int(w * 0.56)
    fit_text(dr, (x0 + pad * 1.8, y0 + pad * 1.6, x0 + pad + fw, y1 - pad * 1.6),
             "REWE", style="xbold", max_size=int(h * 0.66), fill=REWE_RED, min_size=10, align="left")
    # To Go green pill
    px0 = x0 + pad + fw * 0.98
    px1 = x1 - pad * 1.5
    py0 = y0 + pad * 1.75
    py1 = y1 - pad * 1.75
    dr.rounded_rectangle([px0, py0, px1, py1], radius=int((py1 - py0) * 0.28), fill=REWE_GREEN)
    fit_text(dr, (px0 + 3, py0 + 1, px1 - 3, py1 - 1), "To Go", style="xbold",
             max_size=int((py1 - py0) * 0.82), fill=(255, 255, 255), min_size=9)


def draw_cup_icon(dr, cx, cy, r, color=(232, 190, 110)):
    # cup body
    dr.polygon([(cx - r * 0.52, cy - r * 0.25), (cx + r * 0.52, cy - r * 0.25),
                (cx + r * 0.36, cy + r * 0.62), (cx - r * 0.36, cy + r * 0.62)], fill=color)
    dr.rectangle([cx - r * 0.58, cy - r * 0.42, cx + r * 0.58, cy - r * 0.22], fill=(250, 246, 236))
    # handle
    dr.arc([cx + r * 0.34, cy - r * 0.14, cx + r * 0.92, cy + r * 0.42], -80, 80,
           fill=color, width=max(2, int(r * 0.14)))
    # steam
    for k in (-0.22, 0.06, 0.30):
        dr.arc([cx + r * k - r * 0.13, cy - r * 0.95, cx + r * k + r * 0.13, cy - r * 0.45],
               -110, 75, fill=(245, 240, 230), width=max(1, int(r * 0.08)))


def draw_petitbistro(dr, box, dark_bg=False, text_col=(250, 240, 220)):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if dark_bg:
        dr.rectangle([x0, y0, x1, y1], fill=(18, 30, 52))
    # gold line borders
    dr.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=(214, 174, 96), width=max(2, int(h * 0.04)))
    r = h * 0.34
    cx = x0 + h * 0.50
    cy = y0 + h * 0.50
    draw_cup_icon(dr, cx, cy, r, color=(232, 190, 110))
    fit_text(dr, (x0 + h * 0.86, y0 + 2, x1 - h * 0.16, y1 - 2), "PetitBistro",
             style="xbold", max_size=int(h * 0.62), fill=text_col, min_size=10, align="left")
    # tiny subtitle bar
    dr.rectangle([x0 + h * 0.90, y1 - h * 0.18, x1 - h * 0.18, y1 - h * 0.13], fill=(214, 174, 96))


# ------------------------------------------------------------------------------
# 1. Canopy fascia / soffit / roof
# ------------------------------------------------------------------------------

def gen_canopy_textures():
    # Long tileable fascia strip: 1024x128, two Aral lockups per tile -> seamless repeat
    W, H = 1024, 128
    im = Image.new("RGB", (W, H), ARAL_BLUE)
    dr = ImageDraw.Draw(im)
    # vertical gradient blue + white lower ribbon + cyan wave
    for y in range(H):
        t = y / float(H - 1)
        r = int(8 + 10 * t)
        g = int(52 + 22 * t)
        b = int(150 + 44 * t)
        dr.line([(0, y), (W, y)], fill=(r, g, b))
    # tileable white wave ribbon near bottom
    wave = []
    for x in range(0, W + 1, 4):
        yy = H - 18 - 7.0 * math.sin(2 * math.pi * x / (W / 2.0))
        wave.append((x, yy))
    dr.line([(x, H) for x in (0, W)] + [(W, H)], fill=ARAL_BLUE)
    dr.line(wave, fill=(238, 246, 255), width=7)
    # cyan companion stripe
    wave2 = [(x, y + 9) for x, y in wave]
    dr.line(wave2, fill=ARAL_CYAN, width=3)
    # two lockups
    for k in range(2):
        x0 = k * (W // 2) + 34
        x1 = k * (W // 2) + (W // 2) - 34
        draw_aral_lockup(dr, (x0, 6, x1, H - 24), show_pulse=(k == 1))
    save_jpg(im, "aral_fascia_long.jpg", 86)

    # End panel (single centered lockup)
    W, H = 512, 128
    im = Image.new("RGB", (W, H), ARAL_BLUE)
    dr = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (W, y)], fill=(int(8 + 10 * t), int(52 + 22 * t), int(150 + 44 * t)))
    wave = [(x, H - 18 - 7.0 * math.sin(2 * math.pi * x / (W / 1.0))) for x in range(0, W + 1, 4)]
    dr.line(wave, fill=(238, 246, 255), width=7)
    dr.line([(x, y + 9) for x, y in wave], fill=ARAL_CYAN, width=3)
    draw_aral_lockup(dr, (70, 4, W - 70, H - 24))
    save_jpg(im, "aral_fascia_end.jpg", 86)

    # Soffit 512x256 tile: white panels with recessed bright LED battens
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (232, 236, 240))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(182, 190, 198), width=3)
    dr.line([(W // 2, 0), (W // 2, H)], fill=(190, 198, 205), width=2)
    dr.line([(0, H // 2), (W, H // 2)], fill=(190, 198, 205), width=2)
    for cx0, cy0 in [(26, 20), (282, 20), (26, 148), (282, 148)]:
        # recessed LED tray
        dr.rounded_rectangle([cx0, cy0, cx0 + 204, cy0 + 88], radius=6, fill=(176, 184, 192))
        dr.rounded_rectangle([cx0 + 8, cy0 + 8, cx0 + 196, cy0 + 80], radius=4, fill=(252, 254, 255))
        dr.rounded_rectangle([cx0 + 16, cy0 + 14, cx0 + 188, cy0 + 74], radius=3, fill=(244, 250, 255))
        for sx in range(cx0 + 24, cx0 + 186, 26):
            dr.line([(sx, cy0 + 16), (sx, cy0 + 72)], fill=(214, 232, 244), width=2)
        dr.rectangle([cx0 + 4, cy0 + 88, cx0 + 200, cy0 + 94], fill=(206, 214, 222))
    save_jpg(im, "aral_soffit.jpg", 84)

    # Roof membrane
    W = 256
    im = Image.new("RGB", (W, W), (118, 120, 122))
    dr = ImageDraw.Draw(im)
    rng = random.Random(7)
    for _ in range(700):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, W - 1)
        c = rng.randint(-10, 10)
        dr.point((x, y), fill=(118 + c, 120 + c, 122 + c))
    for k in range(0, W, 64):
        dr.line([(k, 0), (k, W)], fill=(98, 100, 103), width=2)
        dr.line([(0, k), (W, k)], fill=(98, 100, 103), width=2)
    save_jpg(im, "aral_roof_membrane.jpg", 78)


# ------------------------------------------------------------------------------
# 2. Pumps + price totem
# ------------------------------------------------------------------------------

def gen_pump_textures():
    # Pump dispenser face (wide faces facing +/-s): 384 x 768
    W, H = 384, 768
    im = Image.new("RGB", (W, H), (226, 230, 234))
    dr = ImageDraw.Draw(im)
    # Navy/blue top canopy header
    dr.rectangle([0, 0, W, 128], fill=ARAL_BLUE)
    for y in range(128):
        t = y / 127.0
        dr.line([(0, y), (W, y)], fill=(int(8 + 12 * t), int(50 + 26 * t), int(148 + 48 * t)))
    draw_aral_diamond(dr, 48, 58, 30, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (86, 20, W - 10, 92), "Aral", style="xbold", max_size=62, fill=ARAL_WHITE, align="left")
    # top LED price header inside blue band
    dr.rounded_rectangle([16, 96, W - 16, 126], radius=4, fill=(8, 12, 20))
    fit_text(dr, (20, 97, W - 20, 125), "DIESEL 1.74 9   E10 1.82 9   E5 1.86 9   ULT. 102 2.03 9",
             style="bold", max_size=17, fill=(120, 238, 255), min_size=8)
    # Main display panel dark
    dr.rounded_rectangle([20, 144, W - 20, 300], radius=8, fill=(16, 22, 30), outline=(70, 80, 92), width=4)
    # grade cards inside display
    grades = [
        ("Diesel", "1.74", "9", (34, 36, 40), (250, 250, 250)),
        ("Super E10", "1.82", "9", (238, 190, 24), (20, 22, 26)),
        ("Super E5", "1.86", "9", (22, 92, 196), (250, 252, 255)),
        ("Ultimate 102", "2.03", "9", (14, 84, 68), (250, 252, 255)),
    ]
    gx, gy, gw, gh = 28, 154, 156, 66
    for i, (name, eur, dec, col, fg) in enumerate(grades):
        col_i = i % 2
        row_i = i // 2
        x0 = gx + col_i * (gw + 16)
        y0 = gy + row_i * (gh + 8)
        dr.rounded_rectangle([x0, y0, x0 + gw, y0 + gh], radius=6, fill=col)
        dr.rectangle([x0 + 4, y0 + 4, x0 + gw - 4, y0 + 22], fill=(8, 12, 18))
        fit_text(dr, (x0 + 6, y0 + 4, x0 + gw - 6, y0 + 22), name, style="bold", max_size=16,
                 fill=(235, 242, 250), min_size=8, align="left")
        fit_text(dr, (x0 + 8, y0 + 22, x0 + gw - 42, y0 + 64), eur, style="xbold", max_size=40,
                 fill=fg if i in (0, 2, 3) else (250, 250, 250), min_size=10, align="right")
        fit_text(dr, (x0 + gw - 42, y0 + 26, x0 + gw - 22, y0 + 44), dec, style="xbold", max_size=20,
                 fill=(255, 200, 60) if i in (0, 2, 3) else (250, 250, 250), min_size=8)
    # white body section with nozzle holsters (dark recesses) & product badges
    dr.rectangle([0, 320, W, 560], fill=(236, 240, 244))
    dr.rectangle([0, 320, W, 330], fill=ARAL_BLUE_LIGHT)
    for hx, grade, col in [(22, "DIESEL", (34, 36, 40)), (206, "SUPER", (16, 82, 184))]:
        # dark nozzle holster recess
        dr.rounded_rectangle([hx, 354, hx + 156, 540], radius=8, fill=(30, 34, 40), outline=(140, 148, 156), width=3)
        dr.rounded_rectangle([hx + 16, 370, hx + 140, 500], radius=6, fill=(44, 50, 58))
        # nozzle silhouette
        dr.rounded_rectangle([hx + 56, 380, hx + 100, 452], radius=8, fill=(18, 20, 24))
        dr.polygon([(hx + 58, 446), (hx + 98, 446), (hx + 84, 492), (hx + 72, 492)], fill=(16, 18, 22))
        dr.rectangle([hx + 64, 440, hx + 92, 462], fill=ARAL_CYAN if grade == "SUPER" else (250, 200, 40))
        dr.rounded_rectangle([hx + 12, 508, hx + 144, 534], radius=4, fill=col)
        fit_text(dr, (hx + 14, 508, hx + 142, 534), grade, style="xbold", max_size=20, fill=(250, 250, 250))
    # lower cabinet panel with vents + logo
    dr.rectangle([0, 560, W, H], fill=(196, 202, 208))
    dr.rectangle([0, 560, W, 570], fill=(150, 156, 164))
    for vy in range(596, 700, 16):
        dr.rounded_rectangle([40, vy, W - 40, vy + 7], radius=3, fill=(132, 138, 146))
    dr.rectangle([0, 716, W, H], fill=ARAL_BLUE)
    draw_aral_diamond(dr, 52, 742, 18, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (78, 722, W - 20, 764), "Aral", style="xbold", max_size=34, fill=ARAL_WHITE, align="left")
    save_jpg(im, "aral_pump_face.jpg", 86)

    # Pump side face (narrow +/-d faces) 256 x 768
    W, H = 256, 768
    im = Image.new("RGB", (W, H), (222, 226, 230))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 118], fill=ARAL_BLUE)
    draw_aral_diamond(dr, W // 2, 58, 34, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    dr.rectangle([0, 118, W, 132], fill=ARAL_CYAN)
    dr.rectangle([0, 132, W, 540], fill=(238, 241, 244))
    dr.polygon([(0, 540), (W, 380), (W, 440), (0, 600)], fill=ARAL_BLUE_LIGHT)
    # product info summary
    for i, txt in enumerate(["Ultimate 102", "Super E5", "Super E10", "Diesel", "Aral pulse"]):
        y0 = 160 + i * 60
        dr.rounded_rectangle([22, y0, W - 22, y0 + 44], radius=6, fill=(250, 250, 250), outline=(180, 186, 194), width=2)
        fit_text(dr, (28, y0 + 4, W - 28, y0 + 40), txt, style="bold", max_size=24, fill=(20, 40, 84))
    dr.rectangle([0, 610, W, H], fill=ARAL_BLUE)
    fit_text(dr, (12, 630, W - 12, 700), "REWE", style="xbold", max_size=40, fill=ARAL_WHITE)
    fit_text(dr, (12, 696, W - 12, 742), "To Go", style="bold", max_size=30, fill=ARAL_CYAN)
    save_jpg(im, "aral_pump_side.jpg", 84)

    # Price totem face 384 x 1024
    W, H = 384, 1024
    im = Image.new("RGB", (W, H), (14, 20, 30))
    dr = ImageDraw.Draw(im)
    # blue top block
    for y in range(0, 300):
        t = y / 299.0
        dr.line([(0, y), (W, y)], fill=(int(8 + 12 * t), int(48 + 28 * t), int(148 + 50 * t)))
    draw_aral_diamond(dr, 116, 128, 78, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (186, 72, W - 16, 194), "Aral", style="xbold", max_size=108, fill=ARAL_WHITE, align="left")
    fit_text(dr, (30, 214, W - 30, 268), "TANKSTELLE BAUNATAL", style="bold", max_size=36, fill=ARAL_CYAN)
    dr.rectangle([0, 296, W, 312], fill=ARAL_CYAN)
    # LED price rows
    rows = [
        ("Diesel", "1.74", "9", (250, 250, 250)),
        ("Super E10", "1.82", "9", (250, 250, 250)),
        ("Super E5", "1.86", "9", (250, 250, 250)),
        ("Ultimate 102", "2.03", "9", (250, 250, 250)),
        ("Aral pulse", "0.39", "kWh", (120, 232, 255)),
    ]
    y0 = 330
    for name, eur, dec, col in rows:
        dr.rounded_rectangle([22, y0, W - 22, y0 + 96], radius=8, fill=(8, 14, 22), outline=(50, 64, 82), width=3)
        dr.rectangle([26, y0 + 10, 34, y0 + 86], fill=ARAL_CYAN if name == "Aral pulse" else ARAL_BLUE_LIGHT)
        fit_text(dr, (44, y0 + 8, W - 150, y0 + 88), name, style="bold", max_size=38, fill=(236, 242, 250), align="left")
        fit_text(dr, (W - 152, y0 + 6, W - 58, y0 + 88), eur, style="xbold", max_size=62, fill=col, align="right")
        fit_text(dr, (W - 56, y0 + 30, W - 28, y0 + 62), dec, style="xbold", max_size=24, fill=col)
        y0 += 106
    # bottom white band
    dr.rectangle([0, 880, W, H], fill=(248, 250, 252))
    dr.rectangle([0, 880, W, 896], fill=REWE_GREEN)
    fit_text(dr, (16, 902, W - 16, 950), "REWE To Go  |  PetitBistro", style="xbold", max_size=32, fill=(18, 30, 52))
    fit_text(dr, (16, 954, W - 16, 1004), "Aral SuperWash  |  Staubsauger", style="bold", max_size=27, fill=ARAL_BLUE)
    save_jpg(im, "aral_totem.jpg", 86)


# ------------------------------------------------------------------------------
# 3. Shop fascia + interior backdrops
# ------------------------------------------------------------------------------

def gen_shop_textures():
    # Shopfront extension fascia: 1536 x 128 crisp banner
    W, H = 1536, 128
    im = Image.new("RGB", (W, H), ARAL_BLUE)
    dr = ImageDraw.Draw(im)
    # Left 30% blue Aral panel
    x_split1 = int(W * 0.30)
    x_split2 = int(W * 0.72)
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (x_split1, y)], fill=(int(8 + 10 * t), int(50 + 24 * t), int(150 + 46 * t)))
    draw_aral_lockup(dr, (18, 4, x_split1 - 16, H - 14))
    # Center white REWE + PetitBistro panel
    dr.rectangle([x_split1, 0, x_split2, H], fill=(248, 250, 248))
    dr.rectangle([x_split1, 0, x_split1 + 6, H], fill=ARAL_CYAN)
    draw_rewe_togo(dr, (x_split1 + 12, 8, x_split1 + int((x_split2 - x_split1) * 0.46), H - 10))
    draw_petitbistro(dr, (x_split1 + int((x_split2 - x_split1) * 0.47), 10, x_split2 - 10, H - 10),
                     dark_bg=True)
    # Right blue/teal SuperWash panel
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(x_split2, y), (W, y)], fill=(int(6 + 6 * t), int(50 + 36 * t), int(120 + 40 * t)))
    dr.rectangle([x_split2, 0, x_split2 + 6, H], fill=ARAL_TEAL)
    draw_aral_diamond(dr, x_split2 + 46, H // 2, 30, bg=(8, 56, 130), fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (x_split2 + 86, 10, W - 18, 76), "Aral SuperWash", style="xbold", max_size=54,
             fill=ARAL_WHITE, align="left")
    fit_text(dr, (x_split2 + 88, 78, W - 18, 118), "Textilwasche  |  Schaum  |  Glanz", style="bold",
             max_size=26, fill=ARAL_CYAN, align="left")
    save_jpg(im, "aral_shop_fascia.jpg", 86)

    # Drinks coolers wall: 768 x 384 (6 glass doors, bright interior with colorful bottles)
    W, H = 768, 384
    im = Image.new("RGB", (W, H), (18, 26, 38))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 46], fill=ARAL_BLUE)
    fit_text(dr, (14, 2, W - 14, 44), "KALTGETRANKE  |  COLD DRINKS", style="bold",
             max_size=32, fill=ARAL_WHITE)
    n_doors = 5
    dw = (W - 16) // n_doors
    rng = random.Random(101)
    bottle_cols = [
        (22, 98, 196), (214, 34, 34), (24, 148, 72), (244, 186, 24), (240, 118, 20),
        (120, 48, 168), (16, 160, 190), (230, 230, 234), (188, 24, 58), (44, 60, 210),
    ]
    for di in range(n_doors):
        x0 = 8 + di * dw + 4
        x1 = x0 + dw - 8
        # fridge interior bright white top
        dr.rectangle([x0, 52, x1, H - 10], fill=(228, 240, 248))
        # bright top light strip
        dr.rectangle([x0 + 4, 56, x1 - 4, 74], fill=(255, 255, 255))
        # 5 shelves
        for row in range(5):
            sy0 = 82 + row * 58
            sy1 = sy0 + 46
            dr.rectangle([x0 + 3, sy1, x1 - 3, sy1 + 6], fill=(176, 190, 202))
            # bottles / cans in a row
            nb = 6
            bw = (x1 - x0 - 10) / nb
            for bi in range(nb):
                bx = x0 + 5 + bi * bw
                col = bottle_cols[rng.randrange(len(bottle_cols))]
                is_can = (row in (0, 2) and rng.random() < 0.45) or rng.random() < 0.2
                if is_can:
                    dr.rounded_rectangle([bx + 2, sy0 + 10, bx + bw - 3, sy1 - 2], radius=3, fill=col)
                    dr.rectangle([bx + 3, sy0 + 16, bx + bw - 4, sy0 + 27], fill=(248, 248, 248))
                else:
                    dr.rounded_rectangle([bx + 4, sy0 + 12, bx + bw - 5, sy1 - 2], radius=4, fill=col)
                    dr.rectangle([bx + 6, sy0 + 2, bx + bw - 7, sy0 + 16], fill=col)
                    dr.rectangle([bx + 6, sy0 + 1, bx + bw - 7, sy0 + 7], fill=(242, 242, 242))
                    dr.rectangle([bx + 5, sy0 + 22, bx + bw - 6, sy0 + 36], fill=(250, 250, 250))
                # bright highlight
                dr.line([(bx + bw * 0.30, sy0 + 12), (bx + bw * 0.30, sy1 - 4)], fill=(255, 255, 255), width=1)
        # glass door frame + handle
        dr.rectangle([x0, 52, x1, H - 10], outline=(48, 58, 72), width=4)
        dr.rectangle([x1 - 13, 170, x1 - 8, 250], fill=(210, 218, 226))
        # subtle glass sheen diagonal
        for k in range(3):
            dr.line([(x0 + 10 + k * 22, H - 30), (x0 + 105 + k * 22, 70)], fill=(248, 252, 255), width=1)
    save_jpg(im, "aral_coolers.jpg", 82)

    # Grocery shelves: 768 x 384
    W, H = 768, 384
    im = Image.new("RGB", (W, H), (232, 222, 204))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 42], fill=REWE_GREEN)
    fit_text(dr, (14, 2, W - 14, 40), "REWE To Go  |  SNACKS & MORE", style="xbold",
             max_size=30, fill=(255, 255, 255))
    rng = random.Random(202)
    palette = [
        (214, 34, 34), (245, 186, 22), (26, 132, 70), (24, 92, 190), (238, 120, 24),
        (132, 48, 160), (18, 160, 190), (214, 44, 108), (250, 250, 250), (92, 62, 40),
        (250, 214, 80), (40, 170, 110),
    ]
    for row in range(4):
        sy0 = 54 + row * 82
        sy1 = sy0 + 68
        # shelf board
        dr.rectangle([12, sy1, W - 12, sy1 + 9], fill=(188, 148, 96))
        dr.rectangle([12, sy1 + 9, W - 12, sy1 + 14], fill=(246, 246, 244))
        x = 16
        while x < W - 24:
            pw = rng.randint(26, 52)
            ph = rng.randint(46, 64)
            col = palette[rng.randrange(len(palette))]
            y0 = sy1 - ph
            if rng.random() < 0.55:
                # bag / box pack
                dr.rounded_rectangle([x, y0, x + pw, sy1 - 1], radius=4, fill=col)
                dr.rectangle([x + 3, y0 + 6, x + pw - 4, y0 + ph * 0.38], fill=(250, 250, 248))
                dr.ellipse([x + pw * 0.22, y0 + ph * 0.48, x + pw * 0.78, y0 + ph * 0.80],
                           fill=(250, 230, 120))
            else:
                # bottle / can
                dr.rounded_rectangle([x + 4, y0 + 6, x + pw - 4, sy1 - 1], radius=5, fill=col)
                dr.rectangle([x + 8, y0 - 2, x + pw - 8, y0 + 10], fill=(240, 244, 248))
                dr.rectangle([x + 5, y0 + ph * 0.42, x + pw - 5, y0 + ph * 0.72], fill=(252, 252, 248))
            # price label under shelf item
            dr.rectangle([x + 2, sy1 + 2, x + min(pw, 34), sy1 + 9], fill=(252, 240, 120))
            x += pw + rng.randint(4, 10)
    save_jpg(im, "aral_shelves.jpg", 82)

    # PetitBistro coffee bar wall: 768 x 384
    W, H = 768, 384
    im = Image.new("RGB", (W, H), (24, 34, 48))
    dr = ImageDraw.Draw(im)
    # warm dark blue wall with cream/menu zone
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (W, y)], fill=(int(20 + 14 * t), int(30 + 14 * t), int(48 + 10 * t)))
    # Menu board left
    dr.rounded_rectangle([18, 22, 470, 356], radius=10, fill=(16, 24, 36), outline=(214, 174, 96), width=5)
    draw_petitbistro(dr, (34, 32, 454, 108), dark_bg=False)
    menu = [
        ("Espresso", "1,90"), ("Cappuccino", "2,40"), ("Cafe Crema", "2,10"),
        ("Latte Macchiato", "2,90"), ("Heisse Schokolade", "2,60"), ("Croissant", "1,80"),
        ("Brezel", "1,20"), ("Donut", "1,60"), ("Sandwich To-Go", "3,90"),
    ]
    for i, (nm, pr) in enumerate(menu):
        col_i = i % 2
        row_i = i // 2
        x0 = 44 + col_i * 212
        y0 = 122 + row_i * 44
        if y0 > 320:
            continue
        fit_text(dr, (x0, y0, x0 + 142, y0 + 36), nm, style="bold", max_size=22,
                 fill=(246, 238, 220), align="left")
        fit_text(dr, (x0 + 140, y0, x0 + 196, y0 + 36), pr, style="xbold", max_size=24,
                 fill=(246, 206, 118), align="right")
        dr.line([(x0, y0 + 38), (x0 + 196, y0 + 38)], fill=(120, 108, 86), width=1)
    # right side: warm wooden shelves with cups, coffee machine, pastries
    dr.rectangle([486, 22, 750, 356], fill=(118, 82, 50))
    for row in range(3):
        sy = 112 + row * 82
        dr.rectangle([492, sy, 744, sy + 12], fill=(176, 132, 84))
        for k in range(5):
            cx = 518 + k * 44
            if row == 0 and k == 2:
                # espresso machine silhouette
                dr.rounded_rectangle([cx - 26, sy - 60, cx + 38, sy], radius=6, fill=(198, 204, 212))
                dr.rectangle([cx - 14, sy - 42, cx + 26, sy - 20], fill=(36, 40, 48))
                dr.rectangle([cx - 6, sy - 20, cx + 16, sy - 4], fill=(90, 60, 36))
            elif (row + k) % 3 == 0:
                draw_cup_icon(dr, cx, sy - 26, 20, color=(244, 238, 224))
            else:
                # pastry / bread shapes
                dr.ellipse([cx - 20, sy - 34, cx + 20, sy - 2],
                           fill=(208, 156, 86) if (row + k) % 2 == 0 else (232, 190, 118))
                dr.arc([cx - 14, sy - 28, cx + 14, sy - 6], 200, 340, fill=(160, 110, 52), width=3)
    # warm glowing strip under shelves
    dr.rectangle([486, 22, 750, 36], fill=(252, 236, 196))
    save_jpg(im, "aral_petit_wall.jpg", 84)

    # Checkout / bakery backdrop: 768 x 384
    W, H = 768, 384
    im = Image.new("RGB", (W, H), (236, 230, 214))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 48], fill=REWE_RED)
    dr.rectangle([0, 38, W, 48], fill=REWE_GREEN)
    fit_text(dr, (12, 0, W - 12, 38), "REWE To Go  |  FRISCH & BACKEREI", style="xbold",
             max_size=30, fill=(255, 255, 255))
    # cigarette / tobacco rack top-right
    rng = random.Random(303)
    for row in range(2):
        for col in range(7):
            x0 = 430 + col * 46
            y0 = 62 + row * 58
            colr = [(250, 250, 248), (24, 96, 180), (210, 40, 40), (240, 200, 40), (36, 140, 80)][rng.randrange(5)]
            dr.rounded_rectangle([x0, y0, x0 + 40, y0 + 50], radius=3, fill=colr, outline=(120, 120, 120), width=1)
            dr.rectangle([x0 + 4, y0 + 28, x0 + 36, y0 + 44], fill=(248, 248, 248))
    # warm wood bakery shelves left
    dr.rectangle([16, 64, 412, 366], fill=(142, 100, 62))
    for row in range(3):
        sy = 150 + row * 76
        dr.rectangle([22, sy, 406, sy + 11], fill=(190, 146, 92))
        for k in range(6):
            cx = 52 + k * 64
            kind = (row * 6 + k) % 3
            if kind == 0:
                dr.ellipse([cx - 24, sy - 36, cx + 24, sy - 4], fill=(212, 158, 82))
                dr.arc([cx - 16, sy - 30, cx + 16, sy - 8], 195, 345, fill=(156, 106, 48), width=3)
            elif kind == 1:
                dr.rounded_rectangle([cx - 22, sy - 34, cx + 22, sy - 4], radius=8, fill=(238, 196, 126))
                dr.rectangle([cx - 16, sy - 26, cx + 16, sy - 16], fill=(250, 244, 226))
            else:
                dr.polygon([(cx, sy - 44), (cx + 22, sy - 6), (cx - 22, sy - 6)], fill=(176, 118, 56))
                dr.line([(cx - 6, sy - 30), (cx + 6, sy - 30)], fill=(250, 248, 240), width=3)
    # counter price strips + small signage
    dr.rectangle([430, 196, 752, 366], fill=(242, 244, 246))
    dr.rectangle([430, 196, 752, 208], fill=REWE_GREEN)
    for i, txt in enumerate(["PetitBistro Kaffee To-Go", "REWE To Go Snacks", "Pfand-Ruckgabe  |  Kasse", "Frische Backwaren"]):
        y0 = 222 + i * 34
        dr.rounded_rectangle([444, y0, 738, y0 + 26], radius=4, fill=(252, 252, 250), outline=(188, 194, 200), width=1)
        fit_text(dr, (450, y0, 734, y0 + 26), txt, style="bold", max_size=20, fill=(22, 36, 60), align="left")
    save_jpg(im, "aral_checkout_wall.jpg", 82)

    # Gondola aisle product side: 384 x 192
    W, H = 384, 192
    im = Image.new("RGB", (W, H), (238, 236, 230))
    dr = ImageDraw.Draw(im)
    rng = random.Random(404)
    pal = [(214, 34, 34), (246, 188, 24), (22, 132, 70), (24, 94, 194), (240, 122, 26),
           (136, 50, 164), (20, 164, 194), (224, 48, 112), (250, 250, 250)]
    for row in range(3):
        sy = 60 + row * 56
        dr.rectangle([4, sy, W - 4, sy + 7], fill=(190, 194, 200))
        x = 8
        while x < W - 20:
            pw = rng.randint(18, 34)
            col = pal[rng.randrange(len(pal))]
            dr.rounded_rectangle([x, sy - 42, x + pw, sy - 2], radius=3, fill=col)
            dr.rectangle([x + 2, sy - 32, x + pw - 2, sy - 14], fill=(252, 250, 244))
            x += pw + rng.randint(2, 6)
    dr.rectangle([0, 0, W, 46], fill=ARAL_BLUE)
    draw_aral_diamond(dr, 32, 23, 16, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (54, 2, W - 8, 44), "REWE To Go", style="xbold", max_size=28, fill=ARAL_WHITE, align="left")
    save_jpg(im, "aral_gondola.jpg", 82)

    # Counter front panel: 512 x 192
    W, H = 512, 192
    im = Image.new("RGB", (W, H), (118, 82, 52))
    dr = ImageDraw.Draw(im)
    for x in range(0, W, 36):
        dr.line([(x, 0), (x, H)], fill=(102, 70, 44), width=2)
    dr.rectangle([0, 0, W, 26], fill=(210, 170, 100))
    dr.rectangle([0, 26, W, 34], fill=REWE_GREEN)
    draw_petitbistro(dr, (26, 48, W - 26, H - 18), dark_bg=True)
    save_jpg(im, "aral_counter.jpg", 84)

    # Floor tile: 512x512
    W = 512
    im = Image.new("RGB", (W, W), (196, 188, 176))
    dr = ImageDraw.Draw(im)
    rng = random.Random(505)
    tile = 128
    for ty in range(0, W, tile):
        for tx in range(0, W, tile):
            c = rng.randint(-8, 8)
            dr.rectangle([tx + 2, ty + 2, tx + tile - 3, ty + tile - 3],
                         fill=(204 + c, 196 + c, 184 + c))
    for k in range(0, W + 1, tile):
        dr.line([(k, 0), (k, W)], fill=(142, 136, 126), width=3)
        dr.line([(0, k), (W, k)], fill=(142, 136, 126), width=3)
    # subtle speckle
    for _ in range(1800):
        x, y = rng.randint(0, W - 1), rng.randint(0, W - 1)
        c = rng.randint(-14, 14)
        dr.point((x, y), fill=(204 + c, 196 + c, 184 + c))
    save_jpg(im, "aral_floor.jpg", 82)

    # Interior ceiling with bright LED strip panels: 512 x 256
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (238, 241, 244))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(196, 202, 208), width=3)
    for cy0 in (24, 140):
        for cx0 in (22, 182, 342):
            dr.rounded_rectangle([cx0, cy0, cx0 + 148, cy0 + 88], radius=4, fill=(214, 220, 226))
            dr.rounded_rectangle([cx0 + 6, cy0 + 6, cx0 + 142, cy0 + 82], radius=3, fill=(254, 255, 255))
            dr.rounded_rectangle([cx0 + 14, cy0 + 14, cx0 + 134, cy0 + 74], radius=2, fill=(246, 251, 255))
    save_jpg(im, "aral_ceiling.jpg", 84)

    # Hanging menu board: 384 x 160
    W, H = 384, 160
    im = Image.new("RGB", (W, H), (20, 30, 48))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([3, 3, W - 4, H - 4], radius=8, outline=(214, 174, 96), width=4)
    draw_cup_icon(dr, 54, 66, 28, color=(232, 190, 110))
    fit_text(dr, (96, 12, W - 12, 72), "PetitBistro", style="xbold", max_size=48, fill=(250, 238, 214), align="left")
    fit_text(dr, (96, 78, W - 12, 112), "Kaffee & Snacks To-Go", style="bold", max_size=26,
             fill=(236, 202, 128), align="left")
    fit_text(dr, (20, 116, W - 20, 152), "REWE To Go  |  Aral Baunatal", style="bold", max_size=22,
             fill=(240, 246, 252))
    save_jpg(im, "aral_menu.jpg", 86)


# ------------------------------------------------------------------------------
# 4. Car-wash textures
# ------------------------------------------------------------------------------

def gen_carwash_textures():
    # Front fascia strip: 1024 x 128
    W, H = 1024, 128
    im = Image.new("RGB", (W, H), (18, 22, 28))
    dr = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (W, y)], fill=(int(16 + 12 * t), int(20 + 16 * t), int(26 + 22 * t)))
    # teal / blue wave band bottom
    wave = [(x, H - 16 - 8.0 * math.sin(2 * math.pi * x / 512.0)) for x in range(0, W + 1, 4)]
    dr.line(wave, fill=ARAL_CYAN, width=8)
    dr.line([(x, y + 9) for x, y in wave], fill=ARAL_TEAL, width=4)
    draw_aral_diamond(dr, 64, 54, 32, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (116, 6, 760, 78), "Aral SuperWash", style="xbold", max_size=72, fill=ARAL_WHITE, align="left")
    fit_text(dr, (120, 78, 1008, 114), "TEXTILWASCHE  |  SCHAUMWASCHE  |  GLANZ & TROCKNUNG  |  24H", style="bold",
             max_size=24, fill=ARAL_CYAN, align="left")
    save_jpg(im, "aral_carwash_fascia.jpg", 86)

    # Interior bay wall graphic: 768 x 384
    W, H = 768, 384
    im = Image.new("RGB", (W, H), (14, 36, 74))
    dr = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (W, y)], fill=(int(10 + 14 * t), int(34 + 46 * t), int(72 + 80 * t)))
    # water waves
    for k, col in [(0, (22, 112, 196)), (1, (34, 152, 208)), (2, (72, 196, 232))]:
        pts = [(x, H * 0.62 + k * 22 + 16 * math.sin(x / 68.0 + k * 1.3)) for x in range(0, W + 1, 6)]
        dr.line(pts, fill=col, width=10)
    # foam bubbles
    rng = random.Random(606)
    for _ in range(110):
        r = rng.randint(4, 25)
        cx = rng.randint(0, W)
        cy = rng.randint(30, H - 25)
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(170, 224, 248), width=2)
        dr.arc([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], 200, 290, fill=(248, 252, 255), width=2)
    # Main lettering
    draw_aral_diamond(dr, 72, 78, 44, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (130, 18, W - 20, 104), "Aral SuperWash", style="xbold", max_size=86, fill=ARAL_WHITE, align="left")
    fit_text(dr, (132, 104, W - 20, 152), "WASCHSTRASSE  |  TEXTILPFLEGE", style="bold", max_size=36,
             fill=ARAL_CYAN, align="left")
    # price board bottom left
    dr.rounded_rectangle([24, 208, 500, H - 18], radius=10, fill=(8, 18, 34), outline=(84, 194, 236), width=4)
    programs = [
        ("Textilwasche", "9,99 EUR"), ("Schaumwasche", "11,99 EUR"),
        ("Glanz & Trocknung", "13,99 EUR"), ("Innenreinigung", "ab 19,99 EUR"),
    ]
    for i, (nm, pr) in enumerate(programs):
        y0 = 222 + i * 38
        fit_text(dr, (42, y0, 340, y0 + 32), nm, style="bold", max_size=26, fill=(240, 248, 255), align="left")
        fit_text(dr, (344, y0, 486, y0 + 32), pr, style="xbold", max_size=28, fill=(126, 232, 255), align="right")
        dr.line([(40, y0 + 34), (484, y0 + 34)], fill=(46, 92, 132), width=1)
    # right side: "BAY 1 / BAY 2" arrows & vertical wash effects
    for k, txt in enumerate(["WASCHEN", "SCHAUMPFLEGE", "TROCKNEN"]):
        y0 = 190 + k * 54
        dr.rounded_rectangle([540, y0, W - 24, y0 + 42], radius=6, fill=(14, 96, 172), outline=(132, 218, 248), width=2)
        fit_text(dr, (548, y0, W - 28, y0 + 42), txt, style="xbold", max_size=30, fill=(248, 252, 255))
    save_jpg(im, "aral_carwash_wall.jpg", 84)

    # Wet concrete bay floor: 512x512
    W = 512
    rng = random.Random(707)
    arr = np.zeros((W, W, 3), dtype=np.float32)
    base = np.array([86, 92, 98], dtype=np.float32)
    noise = np.random.RandomState(707).normal(0, 6, (W, W, 1))
    arr[:] = base + noise
    # damp streaks along v
    for _ in range(70):
        x = rng.randint(0, W - 1)
        y0 = rng.randint(0, W - 40)
        ln = rng.randint(40, 220)
        arr[y0:y0 + ln, max(0, x - 2):min(W, x + 3)] -= rng.randint(6, 16)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)
    # thin drain grate strips along horizontal direction (bay drive axis maps to v)
    for gx in (150, 362):
        dr.rectangle([gx - 16, 0, gx + 16, W], fill=(34, 38, 42))
        for gy in range(4, W, 12):
            dr.line([(gx - 12, gy), (gx + 12, gy)], fill=(78, 86, 94), width=2)
    dr.line([(256, 0), (256, W)], fill=(58, 64, 70), width=3)
    dr.line([(0, 256), (W, 256)], fill=(58, 64, 70), width=3)
    save_jpg(im, "aral_carwash_floor.jpg", 82)

    # Vacuum post sign: 256 x 384 PNG
    W, H = 256, 384
    im = Image.new("RGB", (W, H), ARAL_BLUE)
    dr = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (W, y)], fill=(int(8 + 10 * t), int(54 + 36 * t), int(156 + 44 * t)))
    dr.rounded_rectangle([6, 6, W - 7, H - 7], radius=14, outline=ARAL_WHITE, width=5)
    draw_aral_diamond(dr, W // 2, 58, 32, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (14, 100, W - 14, 152), "STAUBSAUGER", style="xbold", max_size=40, fill=ARAL_WHITE)
    # vacuum nozzle icon
    dr.rounded_rectangle([80, 168, 176, 196], radius=8, fill=(224, 232, 240))
    dr.rectangle([116, 196, 140, 252], fill=(224, 232, 240))
    for k in range(3):
        dr.arc([52 + k * 8, 152 - k * 6, 204 - k * 8, 214], 200 + k * 6, 340 - k * 6, fill=ARAL_CYAN, width=3)
    dr.rounded_rectangle([24, 268, W - 24, 340], radius=10, fill=(8, 22, 46))
    fit_text(dr, (30, 274, W - 30, 306), "1,00 EUR", style="xbold", max_size=36, fill=ARAL_CYAN)
    fit_text(dr, (30, 304, W - 30, 336), "3 MINUTEN", style="bold", max_size=26, fill=ARAL_WHITE)
    save_png(im, "aral_vac_sign.png")

    # Air / water tower sign: 256 x 384 PNG
    W, H = 256, 384
    im = Image.new("RGB", (W, H), (18, 40, 74))
    dr = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H - 1)
        dr.line([(0, y), (W, y)], fill=(int(14 + 10 * t), int(36 + 44 * t), int(72 + 66 * t)))
    dr.rounded_rectangle([6, 6, W - 7, H - 7], radius=14, outline=ARAL_CYAN, width=5)
    draw_aral_diamond(dr, W // 2, 56, 30, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (10, 98, W - 10, 148), "LUFT / WASSER", style="xbold", max_size=34, fill=ARAL_WHITE)
    # tire + pressure gauge icon
    dr.ellipse([84, 166, 172, 254], outline=(232, 238, 244), width=14)
    dr.ellipse([116, 198, 140, 222], fill=(232, 238, 244))
    dr.line([(146, 184), (190, 164)], fill=ARAL_CYAN, width=7)
    dr.rounded_rectangle([24, 272, W - 24, 340], radius=10, fill=(8, 22, 46))
    fit_text(dr, (30, 278, W - 30, 310), "KOSTENLOS", style="xbold", max_size=34, fill=ARAL_CYAN)
    fit_text(dr, (30, 306, W - 30, 336), "REIFENDRUCK 2.6 BAR", style="bold", max_size=17, fill=ALPHA_WHITE if False else ARAL_WHITE)
    save_png(im, "aral_air_sign.png")

    # Rear interior hall wall (closed back wall of Portalwaschanlage): ceramic tile
    # 1024 x 512 with blue tile band, Aral SuperWash lockup, PORTALWASCHANLAGE text and
    # directional Hinweis (drive in forwards / back out).
    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (226, 232, 236))
    dr = ImageDraw.Draw(im)
    tile = 32
    rng = random.Random(909)
    for ty in range(0, H, tile):
        for tx in range(0, W, tile):
            c = rng.randint(-6, 6)
            col = (228 + c, 234 + c, 238 + c)
            if 160 <= ty < 224:
                col = (max(0, 22 + c), max(0, 96 + c), max(0, 186 + c))
            elif ty >= 416:
                col = (34 + c, 146 + c, 134 + c)
            dr.rectangle([tx, ty, tx + tile - 1, ty + tile - 1], fill=col)
    # grout lines
    for gx in range(0, W + 1, tile):
        dr.line([(gx, 0), (gx, H)], fill=(168, 176, 184), width=2)
    for gy in range(0, H + 1, tile):
        dr.line([(0, gy), (W, gy)], fill=(168, 176, 184), width=2)
    # top white fascia strip
    dr.rectangle([0, 0, W, 44], fill=(244, 248, 252))
    fit_text(dr, (14, 2, W - 14, 42), "Aral SuperWash  |  PORTALWASCHANLAGE", style="xbold",
             max_size=32, fill=ARAL_BLUE, min_size=12)
    # wide PORTALWASCHANLAGE sign panel (white plate over blue band)
    dr.rounded_rectangle([40, 76, W - 40, 164], radius=10, fill=(248, 250, 252), outline=ARAL_BLUE, width=6)
    fit_text(dr, (56, 82, W - 56, 158), "PORTALWASCHANLAGE", style="xbold", max_size=66, fill=ARAL_BLUE)
    # large Aral diamond + name on blue band center
    draw_aral_diamond(dr, 150, 250, 46, bg=ARAL_BLUE, fg=ARAL_WHITE, cyan=ARAL_CYAN)
    fit_text(dr, (212, 208, 620, 292), "Aral SuperWash", style="xbold", max_size=68, fill=ARAL_WHITE, align="left")
    # right side instruction plate
    dr.rounded_rectangle([660, 188, W - 40, 312], radius=10, fill=(14, 30, 54), outline=(250, 206, 64), width=5)
    fit_text(dr, (674, 194, W - 54, 250), "EINFAHRT VORWAERTS", style="xbold", max_size=34, fill=(250, 222, 110))
    fit_text(dr, (674, 252, W - 54, 306), "AUSFAHRT RUECKWAERTS", style="bold", max_size=30, fill=ARAL_WHITE)
    # lower white info strip with features
    dr.rectangle([0, 352, W, 416], fill=(244, 247, 250))
    for i, txt in enumerate(["TEXTILWASCHE", "SCHAUMWASCHE", "HOCHDRUCK", "GLANZ & TROCKNUNG"]):
        x0 = 16 + i * 252
        dr.rounded_rectangle([x0, 360, x0 + 236, 408], radius=6, fill=ARAL_TEAL)
        fit_text(dr, (x0 + 4, 362, x0 + 232, 406), txt, style="xbold", max_size=22, fill=ARAL_WHITE)
    # bottom teal band with warning
    fit_text(dr, (20, 424, W - 20, 500), "BITTE NICHT AUSSTEIGEN  |  FAHRZEUG FUEHRER GESCHLOSSEN HALTEN", style="bold",
             max_size=28, fill=(250, 252, 255))
    save_jpg(im, "aral_carwash_backwall.jpg", 84)

    # Red floor STOPP bar (512 x 128) painted across the back-stop line in each bay
    W, H = 512, 128
    im = Image.new("RGB", (W, H), (196, 26, 30))
    dr = ImageDraw.Draw(im)
    dr.rectangle([4, 4, W - 5, H - 5], outline=(250, 250, 250), width=6)
    # white hazard diagonals at ends
    for k in range(4):
        x0 = 16 + k * 22
        dr.polygon([(x0, H - 16), (x0 + 12, H - 16), (x0 + 40, 16), (x0 + 28, 16)], fill=(250, 250, 250))
        x1 = W - 16 - k * 22
        dr.polygon([(x1, H - 16), (x1 - 12, H - 16), (x1 - 40, 16), (x1 - 28, 16)], fill=(250, 250, 250))
    fit_text(dr, (110, 14, W - 110, H - 14), "STOPP", style="xbold", max_size=92, fill=(252, 252, 252),
             stroke=2)
    save_jpg(im, "aral_stopp_bar.jpg", 86)


# ------------------------------------------------------------------------------
# 5. Forecourt apron texture (2048 x 512) with painted markings
# ------------------------------------------------------------------------------

def gen_apron_texture():
    W, H = 2048, 512
    rng = random.Random(808)
    # Base concrete
    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:] = np.array([164, 166, 164], dtype=np.float32)
    n = np.random.RandomState(808)
    arr += n.normal(0, 5.0, (H, W, 1))
    # large scale mottling via low-res noise upsampled
    low = Image.fromarray(np.clip(128 + n.normal(0, 22, (16, 64)), 0, 255).astype(np.uint8), "L")
    low = low.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(9))
    lat = (np.asarray(low, dtype=np.float32) - 128.0) / 128.0 * 18.0
    arr += lat[:, :, None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im, "RGBA")

    # Concrete slab joints: u along s (30.4m mapped), v across d (~8.4m)
    for k in range(0, 33):
        x = int(k * W / 32.0)
        dr.line([(x, 0), (x, H)], fill=(104, 106, 104, 150), width=2)
        dr.line([(x + 2, 0), (x + 2, H)], fill=(196, 198, 196, 70), width=1)
    for k in range(1, 4):
        y = int(k * H / 4.0)
        dr.line([(0, y), (W, y)], fill=(104, 106, 104, 150), width=2)
        dr.line([(0, y + 2), (W, y + 2)], fill=(196, 198, 196, 70), width=1)
    # Oil / tire stains (subtle dark blotches)
    for _ in range(120):
        cx = rng.randint(40, W - 40)
        cy = rng.randint(30, H - 30)
        rx = rng.randint(8, 40)
        ry = rng.randint(4, 16)
        a = rng.randint(10, 34)
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(52, 54, 56, a))

    # ---- Painted markings in normalized apron coords ----
    # Layout reference: s in [10.2, 41.4] (31.2m) -> u 0..1 ; d in [lo,hi] (~8.5m) -> v 0..1 (v=0 inner/shop side, v=1 outer/main road)
    def ux(s):
        return int((s - 10.2) / 31.2 * W)

    def vy(frac):
        return int(frac * H)

    paint_w = (242, 242, 236, 235)
    paint_y = (238, 196, 40, 235)
    paint_b = (40, 118, 208, 225)

    # Yellow safety edge lines along inner & outer kerb margins (inset from edge)
    for yy in (vy(0.075), vy(0.925)):
        dr.line([(0, yy), (W, yy)], fill=paint_y, width=7)
    # White guide lines delineating 3 pump islands danger zones + driving lanes
    islands_s = [22.2, 28.9, 35.6]
    for si in islands_s:
        x0 = ux(si - 0.95)
        x1 = ux(si + 0.95)
        y0 = vy(0.285)
        y1 = vy(0.715)
        # yellow hatched keep-clear box around island footprint
        dr.rectangle([x0, y0, x1, y1], outline=paint_y, width=7)
        for hx in range(x0 - 50, x1 + 50, 18):
            dr.line([(max(x0, hx), min(y1, y0 + (hx - x0) * 0.15 + 4)),
                     (min(x1, hx + 40), max(y0, y1 - (x1 - hx) * 0.15 + 4))],
                    fill=(238, 196, 40, 140), width=4)
        # white stop bars before/after island lane boxes
        for sx in (x0 - 34, x1 + 12):
            dr.rectangle([sx, vy(0.16), sx + 14, vy(0.84)], fill=paint_w)
    # White dashed center lane dividers between islands (along s, near v 0.14 & 0.86)
    for frac in (0.15, 0.85):
        for k in range(0, 40):
            if (k % 2) == 0:
                x0 = int(k * W / 40.0) + 12
                x1 = x0 + int(W / 80.0) - 8
                dr.rectangle([x0, vy(frac) - 5, x1, vy(frac) + 5], fill=paint_w)
    # Direction arrows on the two driving aisles (pointing +s)
    for si in (19.7, 25.55, 32.25):
        cx = ux(si)
        for frac in (0.24, 0.76):
            cy = vy(frac)
            dr.polygon([(cx - 36, cy - 12), (cx + 6, cy - 12), (cx + 6, cy - 30),
                        (cx + 46, cy), (cx + 6, cy + 30), (cx + 6, cy + 12), (cx - 36, cy + 12)],
                       fill=(238, 240, 236, 210))
    # Blue Aral pulse / EV hint bay near north end (s 36.8..39.2, outer strip)
    bx0, bx1 = ux(36.8), ux(39.2)
    by0, by1 = vy(0.58), vy(0.86)
    dr.rectangle([bx0, by0, bx1, by1], outline=paint_b, width=7)
    fit_text(dr, (bx0 + 8, by0 + 6, bx1 - 8, by1 - 8), "ARAL pulse", style="xbold", max_size=48,
             fill=(40, 118, 208, 215))
    # Big ARAL wordmark before the first pump island (clear of the NVV bus shelter)
    fit_text(dr, (ux(18.7), vy(0.36), ux(21.0), vy(0.64)), "Aral", style="xbold", max_size=84,
             fill=(242, 242, 236, 200))
    # Storm drains / manhole covers
    for (ms, mf) in [(17.0, 0.50), (25.55, 0.50), (32.25, 0.50)]:
        cx = ux(ms)
        cy = vy(mf)
        dr.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], fill=(86, 92, 98), outline=(54, 58, 62), width=3)
        for k in range(-12, 13, 6):
            dr.line([(cx - 11, cy + k), (cx + 11, cy + k)], fill=(54, 58, 62), width=2)
    save_jpg(im, "aral_apron.jpg", 84)


# ------------------------------------------------------------------------------
# 6. Glass texture + PBR concrete copies
# ------------------------------------------------------------------------------

def gen_glass_and_pbr():
    # Semi-transparent clear shopfront glass texture (RGBA, real alpha < 255)
    W = 128
    im = Image.new("RGBA", (W, W), (214, 234, 246, 44))
    arr = np.zeros((W, W, 4), dtype=np.uint8)
    for y in range(W):
        for x in range(W):
            a = 40 + int(20 * math.sin((x + y) / 18.0))
            # diagonal sheen band
            d = ((x + y * 0.6) % 96)
            if 16 <= d <= 24:
                a += 52
            arr[y, x] = (212, 232, 246, min(150, a))
    im = Image.fromarray(arr, "RGBA")
    save_png(im, "aral_glass.png")

    # Subtle glass door / wash bay fog (lighter alpha)
    arr2 = arr.copy()
    arr2[:, :, :3] = np.clip(arr2[:, :, :3].astype(np.int16) + 14, 0, 255).astype(np.uint8)
    arr2[:, :, 3] = np.clip(arr2[:, :, 3].astype(np.int16) + 12, 0, 200).astype(np.uint8)
    save_png(Image.fromarray(arr2, "RGBA"), "aral_wash_glass.png")

    # Concrete PBR downsized 512 copies
    for src, dst in [
        ("concrete_layers_02_diff.jpg", "aral_concrete_diff.jpg"),
        ("concrete_layers_02_nor.jpg", "aral_concrete_nor.jpg"),
        ("concrete_layers_02_rough.jpg", "aral_concrete_rough.jpg"),
        ("metal_plate_diff.jpg", "aral_metal_plate_diff.jpg"),
        ("metal_plate_nor.jpg", "aral_metal_plate_nor.jpg"),
    ]:
        sp = os.path.join(PBR_LIB, src)
        if os.path.exists(sp):
            pim = Image.open(sp).convert("RGB")
            pim.thumbnail((512, 512), Image.Resampling.LANCZOS)
            save_jpg(pim, dst, 82)

    # Bright tiled forecourt concrete (walkway/porch + connector apron, clean PBR pair)
    W = 512
    rng = random.Random(811)
    n = np.random.RandomState(811)
    arr = np.zeros((W, W, 3), dtype=np.float32)
    arr[:] = np.array([168.0, 169.0, 163.0], dtype=np.float32)
    arr += n.normal(0, 4.5, (W, W, 1))
    low = Image.fromarray(np.clip(128 + n.normal(0, 20, (8, 8)), 0, 255).astype(np.uint8), "L")
    low = low.resize((W, W), Image.BICUBIC).filter(ImageFilter.GaussianBlur(8))
    arr += ((np.asarray(low, dtype=np.float32) - 128.0) / 128.0 * 12.0)[:, :, None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)
    for k in range(0, W + 1, 128):
        dr.line([(k, 0), (k, W)], fill=(138, 140, 136), width=2)
        dr.line([(0, k), (W, k)], fill=(138, 140, 136), width=2)
        if k + 2 <= W:
            dr.line([(min(W - 1, k + 2), 0), (min(W - 1, k + 2), W)], fill=(186, 188, 184), width=1)
    for _ in range(900):
        x, y = rng.randint(0, W - 1), rng.randint(0, W - 1)
        c = rng.randint(-10, 10)
        dr.point((x, y), fill=(168 + c, 169 + c, 163 + c))
    save_jpg(im, "aral_concrete_clean_diff.jpg", 82)
    nor_src = os.path.join(TEX_DIR, "aral_concrete_nor.jpg")
    if os.path.exists(nor_src):
        shutil.copyfile(nor_src, os.path.join(TEX_DIR, "aral_concrete_clean_nor.jpg"))


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_canopy_textures()
    gen_pump_textures()
    gen_shop_textures()
    gen_carwash_textures()
    gen_apron_texture()
    gen_glass_and_pbr()
    total = 0
    for fn in sorted(os.listdir(TEX_DIR)):
        fp = os.path.join(TEX_DIR, fn)
        if os.path.isfile(fp):
            sz = os.path.getsize(fp)
            total += sz
            print(f"  {fn:32s} {Image.open(fp).size[0]:4d}x{Image.open(fp).size[1]:<4d} {sz/1024:7.1f} KiB")
    print(f"[tex] total: {total/1048576.0:.3f} MiB across {len(os.listdir(TEX_DIR))} files")


if __name__ == "__main__":
    main()
