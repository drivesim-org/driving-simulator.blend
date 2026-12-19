#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_shopfront_textures.py -- Crisp Texture & PBR Generator for Baunatal
Commercial Plazas, Supermarket Cart Shelters (Einkaufswagenboxen), Retail/Civic
Pylonen, Europaplatz Flagpoles, Plaza Light Columns, Cafe Parasols, Timber
Planters, and EV Charging Stations (Ladesaeulen).

Outputs baseline PNG atlases and baseline SOF0 JPEG PBR maps into ./textures/.
Strictly ASCII / English identifiers and zero Cyrillic.
"""

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")

FONT_DIN_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedBold.ttf"
FONT_DIN_XBOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedExtraBold.ttf"
FONT_DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def load_font(size, style="bold"):
    paths = [FONT_DIN_XBOLD, FONT_DIN_BOLD, FONT_DEJAVU_BOLD, FONT_DEJAVU] if style in ("xbold", "bold") else [FONT_DEJAVU, FONT_DEJAVU_BOLD]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                continue
    return ImageFont.load_default()


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in str(text))


def save_baseline_jpeg(im, path, quality=84):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q = min(int(quality), 84)
    im.convert("RGB").save(path, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert raw[:2] == b"\xff\xd8" and len(raw) > 100, f"Invalid JPEG: {path}"
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 forbidden: {path}"


def save_png(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    raw = open(path, "rb").read()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG: {path}"
    assert b"WEBP" not in raw[:64], f"WebP forbidden: {path}"


def _fit_text(dr, box, text, size, style, fill, stroke=0, min_size=10):
    assert not has_cyrillic(text), f"Cyrillic forbidden: {text}"
    x0, y0, x1, y1 = box
    bw = max(4, x1 - x0)
    bh = max(4, y1 - y0)
    fs = int(size)
    while fs >= min_size:
        fnt = load_font(fs, style)
        bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= bw and th <= bh:
            tx = x0 + (bw - tw) // 2 - bb[0]
            ty = y0 + (bh - th) // 2 - bb[1]
            dr.text((tx, ty), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
            return fs
        fs -= 2
    fnt = load_font(min_size, style)
    bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (bw - tw) // 2 - bb[0], y0 + (bh - th) // 2 - bb[1]), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
    return min_size


def _draw_stars_circle(dr, cx, cy, r_ring, n=12, outer=13, inner=5.4, fill=(248, 208, 40)):
    for i in range(n):
        ang = 2.0 * math.pi * i / n - math.pi / 2.0
        px = cx + r_ring * math.cos(ang)
        py = cy + r_ring * math.sin(ang)
        pts = []
        for k in range(10):
            a = -math.pi / 2.0 + k * math.pi / 5.0
            rr = outer if k % 2 == 0 else inner
            pts.append((px + rr * math.cos(a), py + rr * math.sin(a)))
        dr.polygon(pts, fill=fill)


def _draw_cart_icon(dr, cx, cy, s, fill=(250, 252, 254)):
    """Crisp minimalist German shopping cart pictogram centered at (cx, cy), scale s ~ half-size."""
    w = s * 0.14
    # Handle bar
    dr.line([(cx - s * 0.95, cy - s * 0.72), (cx - s * 0.58, cy - s * 0.72), (cx - s * 0.34, cy + s * 0.22)],
            fill=fill, width=max(3, int(w)))
    # Basket trapezoid outline
    pts = [
        (cx - s * 0.66, cy - s * 0.48),
        (cx + s * 0.88, cy - s * 0.48),
        (cx + s * 0.64, cy + s * 0.24),
        (cx - s * 0.34, cy + s * 0.24),
    ]
    dr.line(pts + [pts[0]], fill=fill, width=max(3, int(w * 0.9)), joint="curve")
    # Basket vertical ribs
    for k in range(3):
        fx = cx - s * 0.24 + k * s * 0.36
        dr.line([(fx, cy - s * 0.44), (fx - s * 0.03, cy + s * 0.20)], fill=fill, width=max(2, int(w * 0.7)))
    # Wheels
    for wx, wy in [(cx - s * 0.18, cy + s * 0.56), (cx + s * 0.52, cy + s * 0.56)]:
        rr = s * 0.13
        dr.ellipse([wx - rr, wy - rr, wx + rr, wy + rr], fill=fill)


def _draw_ev_plug(dr, cx, cy, s, fill=(246, 248, 246), accent=(36, 176, 92)):
    w = max(3, int(s * 0.12))
    dr.rounded_rectangle([cx - s * 0.52, cy - s * 0.62, cx + s * 0.52, cy + s * 0.48], radius=int(s * 0.16), outline=fill, width=w)
    # Plug pins
    for px in (-0.22, 0.0, 0.22):
        dr.ellipse([cx + px * s - s * 0.075, cy - s * 0.36, cx + px * s + s * 0.075, cy - s * 0.21], fill=accent if px == 0 else fill)
    dr.ellipse([cx - s * 0.10, cy - s * 0.06, cx + s * 0.10, cy + s * 0.14], fill=fill)
    # Cable down
    dr.line([(cx, cy + s * 0.48), (cx, cy + s * 0.85)], fill=fill, width=w)


def _draw_shield(dr, cx, cy, s, bg, fg, accent=None):
    pts = [
        (cx, cy - s * 0.85),
        (cx + s * 0.62, cy - s * 0.55),
        (cx + s * 0.56, cy + s * 0.20),
        (cx, cy + s * 0.88),
        (cx - s * 0.56, cy + s * 0.20),
        (cx - s * 0.62, cy - s * 0.55),
    ]
    dr.polygon(pts, fill=bg, outline=fg)
    if accent:
        dr.line(pts + [pts[0]], fill=accent, width=4)
    else:
        dr.line(pts + [pts[0]], fill=fg, width=3)


# ==============================================================================
# 1. Pylon / Totem Stele Vertical Panels Atlas (1024x1024, 4 cols x 4 rows of 256x256? Use 4 cols x 12 aspect 1:3 -> 1024x768 with 4x2 cells of 256x384? Better 4 cols x 3 rows = 1024x1152, each 256x384)
# ==============================================================================

PYLON_SPECS = [
    ("ECENTER",     "E-CENTER",      "HERKULES BAUNATAL",   (18, 78, 148),  (244, 198, 28), (248, 250, 252), "cart"),
    ("MARKTPLATZ",  "MARKTPLATZ",    "STADTMITTE",          (40, 46, 54),   (216, 174, 76), (246, 247, 244), "shield"),
    ("STADTMITTE",  "STADT MITTE",   "BAUNATAL",            (26, 52, 74),   (64, 178, 184), (246, 248, 250), "wave"),
    ("EUROPA",      "EUROPA-PLATZ",  "BAUNATAL",            (14, 46, 108),  (246, 206, 42), (248, 250, 252), "stars"),
    ("CINEPLEX",    "CINEPLEX",      "KINO & EVENT",        (16, 34, 78),   (212, 44, 48),  (244, 246, 250), "reel"),
    ("RATHAUS",     "RATHAUS",       "BAUNATAL",            (72, 68, 60),   (208, 178, 116),(248, 248, 244), "shield"),
    ("AQUAPARK",    "AQUA PARK",     "FREIZEIT & SPORT",    (12, 106, 150), (64, 198, 224), (246, 252, 254), "wave"),
    ("KSV",         "KSV SPORTWELT", "BAUNATAL",            (176, 26, 32),  (246, 246, 246), (248, 248, 246), "badge"),
    ("KIRCHBAUNAER","KIRCHBAUNAER",  "STRASSE",             (24, 62, 112),  (236, 192, 44), (248, 250, 252), "arcade"),
    ("ZOB",         "ZOB BAUNATAL",  "BUS & TRAM",          (30, 36, 42),   (48, 168, 86),  (246, 248, 246), "transit"),
    ("PARKEN",      "P E-CENTER",    "HERKULES BAUNATAL",   (20, 68, 138),  (246, 206, 42), (248, 250, 252), "p"),
    ("WELCOME",     "BAUNATAL",      "WILLKOMMEN",          (34, 44, 56),   (196, 152, 64), (246, 247, 244), "crest"),
]


def build_pylon_atlas():
    """4 cols x 3 rows of 256x384 cells = 1024 x 1152."""
    cols, rows = 4, 3
    cw, ch = 256, 384
    W, H = cols * cw, rows * ch
    atlas = Image.new("RGB", (W, H), (24, 28, 34))
    uv = {}
    for i, (key, title, sub, bg, acc, fg, icon) in enumerate(PYLON_SPECS):
        col = i % cols
        row = i // cols
        im = Image.new("RGB", (cw, ch), bg)
        dr = ImageDraw.Draw(im)
        # Outer brushed frame border
        dr.rectangle([0, 0, cw - 1, ch - 1], outline=(38, 42, 48), width=6)
        dr.rectangle([6, 6, cw - 7, ch - 7], outline=(196, 202, 210), width=2)
        # Top color accent band
        dr.rectangle([10, 10, cw - 11, 62], fill=acc)
        dr.rectangle([10, 62, cw - 11, 68], fill=(246, 248, 250))
        _fit_text(dr, (16, 14, cw - 16, 58), "BAUNATAL", 24, "xbold", bg)
        # Central emblem medallion
        cx, cy = cw // 2, 172
        dr.ellipse([cx - 82, cy - 82, cx + 82, cy + 82], fill=tuple(max(0, c - 16) for c in bg), outline=acc, width=6)
        dr.ellipse([cx - 68, cy - 68, cx + 68, cy + 68], outline=fg, width=2)
        if icon == "cart":
            _draw_cart_icon(dr, cx, cy + 2, 54, fill=acc)
        elif icon == "stars":
            _draw_stars_circle(dr, cx, cy, 44, n=12, outer=12, inner=5.0, fill=acc)
        elif icon == "reel":
            dr.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=acc, outline=fg, width=4)
            dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=fg)
            for k in range(6):
                a = k * math.pi / 3.0
                px, py = cx + 26 * math.cos(a), cy + 26 * math.sin(a)
                dr.ellipse([px - 8, py - 8, px + 8, py + 8], fill=fg)
        elif icon == "wave":
            for k in range(3):
                yy = cy - 18 + k * 22
                pts = [(cx - 54 + t * 108, yy + 8 * math.sin(t * 2 * math.pi)) for t in np.linspace(0, 1, 25)]
                dr.line(pts, fill=acc if k % 2 == 0 else fg, width=7)
        elif icon == "transit":
            dr.rounded_rectangle([cx - 38, cy - 50, cx + 38, cy + 34], radius=10, outline=fg, width=7, fill=acc)
            dr.rectangle([cx - 28, cy - 38, cx + 28, cy - 2], fill=fg)
            for wx in (cx - 22, cx + 22):
                dr.ellipse([wx - 9, cy + 16, wx + 9, cy + 34], fill=fg)
            dr.line([(cx - 30, cy + 50), (cx + 30, cy + 50)], fill=fg, width=5)
        elif icon == "p":
            dr.rounded_rectangle([cx - 42, cy - 42, cx + 42, cy + 42], radius=8, fill=bg, outline=fg, width=5)
            _fit_text(dr, (cx - 28, cy - 36, cx + 28, cy + 36), "P", 84, "xbold", acc)
        elif icon == "badge":
            _draw_shield(dr, cx, cy, 48, acc, fg)
            _fit_text(dr, (cx - 30, cy - 18, cx + 30, cy + 18), "KSV", 26, "xbold", fg)
        elif icon == "arcade":
            for k in range(5):
                dr.rectangle([cx - 58 + k * 24, cy - 34, cx - 42 + k * 24, cy + 22], outline=acc, width=5)
            dr.line([(cx - 62, cy + 26), (cx + 62, cy + 26)], fill=fg, width=6)
        elif icon == "crest":
            _draw_shield(dr, cx, cy, 48, acc, fg)
            for k in range(3):
                pts = [(cx - 32 + t * 64, cy - 16 + k * 16 + 5 * math.sin(t * 2 * math.pi)) for t in np.linspace(0, 1, 15)]
                dr.line(pts, fill=bg, width=4)
        else:
            _draw_shield(dr, cx, cy, 48, acc, fg)
            dr.rectangle([cx - 16, cy - 22, cx + 16, cy + 22], fill=bg)
        # Title & subtitle
        _fit_text(dr, (16, 276, cw - 16, 336), title, 42, "xbold", fg)
        dr.line([(30, 340), (cw - 30, 340)], fill=acc, width=3)
        _fit_text(dr, (16, 344, cw - 16, 374), sub, 20, "bold", acc)
        atlas.paste(im, (col * cw, row * ch))
        u0 = col / float(cols)
        u1 = (col + 1) / float(cols)
        v_top = 1.0 - row / float(rows)
        v_bot = 1.0 - (row + 1) / float(rows)
        uv[key] = [round(u0, 6), round(v_bot, 6), round(u1, 6), round(v_top, 6)]
    out = os.path.join(TEX_DIR, "sf_pylon_atlas.png")
    save_png(atlas, out)
    print(f"[tex] pylon atlas: {out} {W}x{H} {os.path.getsize(out)/1024:.1f} KiB")
    return uv, [W, H]


# ==============================================================================
# 2. Cart Shelter Header Strip Atlas (2 cells: blue & red "EINKAUFSWAGEN", 512x128 each)
# ==============================================================================

def build_cart_atlas():
    cw, ch = 512, 128
    atlas = Image.new("RGB", (cw, ch * 2), (16, 76, 148))
    uv = {}
    specs = [
        ("blue", (16, 78, 152), (244, 200, 28), (250, 252, 254)),
        ("red",  (178, 26, 34), (250, 252, 254), (250, 252, 254)),
    ]
    for i, (key, bg, acc, fg) in enumerate(specs):
        im = Image.new("RGB", (cw, ch), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, cw - 1, ch - 1], outline=(12, 16, 20), width=4)
        dr.rectangle([6, 6, cw - 7, ch - 7], outline=fg, width=2)
        # Accent left bar
        dr.rectangle([10, 10, 38, ch - 11], fill=acc)
        # Cart icon
        _draw_cart_icon(dr, 112, ch // 2 + 2, 42, fill=fg)
        # Text
        _fit_text(dr, (168, 14, cw - 18, ch - 16), "EINKAUFSWAGEN", 48, "xbold", fg, stroke=1)
        atlas.paste(im, (0, i * ch))
        u0, u1 = 0.0, 1.0
        v_top = 1.0 - i / 2.0
        v_bot = 1.0 - (i + 1) / 2.0
        uv[key] = [u0, round(v_bot, 6), u1, round(v_top, 6)]
    out = os.path.join(TEX_DIR, "sf_cart_atlas.png")
    save_png(atlas, out)
    print(f"[tex] cart atlas: {out} {cw}x{ch*2} {os.path.getsize(out)/1024:.1f} KiB")
    return uv, [cw, ch * 2]


# ==============================================================================
# 3. Flag Banner Atlas (2x2 cells of 256x256: Baunatal, Hessen, Europa, E-Center)
# ==============================================================================

def build_flag_atlas():
    cw, ch = 256, 256
    atlas = Image.new("RGB", (cw * 2, ch * 2), (20, 40, 90))
    uv = {}
    # 1. Baunatal: royal blue top/bottom, gold coat-of-arms shield with wave
    def draw_baunatal():
        im = Image.new("RGB", (cw, ch), (18, 74, 154))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, cw, 42], fill=(246, 198, 24))
        dr.rectangle([0, ch - 42, cw, ch], fill=(246, 198, 24))
        _draw_shield(dr, cw // 2, ch // 2, 58, (18, 74, 154), (246, 202, 32))
        for k in range(3):
            pts = [(cw // 2 - 40 + t * 80, ch // 2 - 18 + k * 18 + 6 * math.sin(t * 2 * math.pi)) for t in np.linspace(0, 1, 17)]
            dr.line(pts, fill=(246, 248, 252), width=5)
        _fit_text(dr, (14, 8, cw - 14, 40), "BAUNATAL", 30, "xbold", (16, 44, 98))
        _fit_text(dr, (14, ch - 40, cw - 14, ch - 8), "HESSEN", 26, "bold", (16, 44, 98))
        return im

    # 2. Hessen: red-white lion striped flag
    def draw_hessen():
        im = Image.new("RGB", (cw, ch), (188, 30, 36))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 74, cw, 182], fill=(248, 248, 246))
        # Stylized crowned lion silhouette in center white band
        dr.ellipse([106, 102, 150, 148], fill=(188, 30, 36))
        dr.polygon([(128, 98), (120, 82), (128, 88), (136, 82)], fill=(214, 166, 34))
        dr.rectangle([112, 132, 144, 160], fill=(188, 30, 36))
        for k in range(3):
            dr.line([(128, 140), (160 + k * 14, 118 + k * 8)], fill=(188, 30, 36), width=5)
        _fit_text(dr, (16, 12, cw - 16, 64), "HESSEN", 44, "xbold", (248, 248, 246), stroke=1)
        _fit_text(dr, (16, 194, cw - 16, ch - 16), "BAUNATAL", 34, "bold", (248, 248, 246))
        return im

    # 3. Europa: deep blue with 12 gold stars + EUROPAS
    def draw_europa():
        im = Image.new("RGB", (cw, ch), (14, 46, 118))
        dr = ImageDraw.Draw(im)
        _draw_stars_circle(dr, cw // 2, ch // 2 - 14, 74, n=12, outer=15, inner=6.2, fill=(250, 208, 36))
        _fit_text(dr, (16, 14, cw - 16, 58), "EUROPA", 44, "xbold", (250, 252, 254), stroke=1)
        _fit_text(dr, (16, ch - 52, cw - 16, ch - 14), "PLATZ", 36, "bold", (250, 208, 36))
        return im

    # 4. E-Center Herkules flag
    def draw_ecenter():
        im = Image.new("RGB", (cw, ch), (18, 78, 152))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, ch - 58, cw, ch], fill=(246, 200, 28))
        _draw_cart_icon(dr, cw // 2, ch // 2 - 22, 46, fill=(250, 252, 254))
        _fit_text(dr, (14, 14, cw - 14, 54), "HERKULES", 34, "bold", (250, 252, 254))
        _fit_text(dr, (14, ch - 54, cw - 14, ch - 8), "E-CENTER", 38, "xbold", (16, 62, 128))
        return im

    for idx, (key, fn) in enumerate([("BAUNATAL", draw_baunatal), ("HESSEN", draw_hessen), ("EUROPA", draw_europa), ("ECENTER", draw_ecenter)]):
        col = idx % 2; row = idx // 2
        atlas.paste(fn(), (col * cw, row * ch))
        u0 = col / 2.0; u1 = (col + 1) / 2.0
        v_top = 1.0 - row / 2.0; v_bot = 1.0 - (row + 1) / 2.0
        uv[key] = [round(u0, 6), round(v_bot, 6), round(u1, 6), round(v_top, 6)]
    out = os.path.join(TEX_DIR, "sf_flag_atlas.png")
    save_png(atlas, out)
    print(f"[tex] flag atlas: {out} {cw*2}x{ch*2} {os.path.getsize(out)/1024:.1f} KiB")
    return uv, [cw * 2, ch * 2]


# ==============================================================================
# 4. EV Charger Front Panel + Green EV Parking Bay Ground Decal + Light Lens
# ==============================================================================

def build_misc_textures():
    uv = {}
    # A. EV charger front panel (256x512)
    w, h = 256, 512
    im = Image.new("RGB", (w, h), (28, 33, 40))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, w - 1, h - 1], outline=(18, 22, 26), width=5)
    dr.rectangle([8, 8, w - 9, h - 9], outline=(186, 192, 200), width=2)
    # Green header bar
    dr.rectangle([12, 12, w - 13, 108], fill=(24, 156, 76))
    _fit_text(dr, (20, 18, w - 20, 68), "LADESAEULE", 36, "xbold", (248, 252, 248))
    _fit_text(dr, (20, 70, w - 20, 102), "ELEKTRO-MOBILITAET", 17, "bold", (226, 248, 232))
    # Plug emblem
    _draw_ev_plug(dr, w // 2, 208, 72, fill=(240, 244, 248), accent=(48, 204, 108))
    # Info lines
    dr.rectangle([20, 310, w - 21, 334], fill=(38, 46, 56))
    _fit_text(dr, (28, 312, w - 28, 334), "AC 11 kW / 16 A", 19, "bold", (236, 240, 244))
    dr.rectangle([20, 346, w - 21, 370], fill=(38, 46, 56))
    _fit_text(dr, (28, 348, w - 28, 370), "RFID / APP", 19, "bold", (236, 240, 244))
    dr.rounded_rectangle([24, 396, w - 25, 478], radius=8, fill=(22, 126, 64), outline=(236, 244, 238), width=3)
    _fit_text(dr, (32, 402, w - 32, 472), "E-FAHRZEUGE", 26, "xbold", (248, 252, 248))
    ev_panel = os.path.join(TEX_DIR, "sf_ev_panel.png")
    save_png(im, ev_panel)
    uv["ev_panel"] = [0.0, 0.0, 1.0, 1.0]

    # B. Green-marked EV parking bay ground decal (512x512)
    S = 512
    bay = Image.new("RGB", (S, S), (206, 208, 204))
    dr = ImageDraw.Draw(bay)
    # Clear green painted bay border (German EV parking marking green/white)
    dr.rectangle([0, 0, S - 1, S - 1], fill=(196, 200, 196))
    dr.rectangle([10, 10, S - 11, S - 11], outline=(22, 152, 70), width=16)
    dr.rectangle([30, 30, S - 31, S - 31], outline=(246, 248, 246), width=8)
    # Green center field band
    dr.rounded_rectangle([54, 54, S - 55, 190], radius=14, fill=(20, 138, 64), outline=(246, 250, 246), width=5)
    _fit_text(dr, (68, 62, S - 68, 130), "E-FAHRZEUGE", 44, "xbold", (248, 252, 248))
    _fit_text(dr, (68, 130, S - 68, 182), "NUR ZUM LADEN", 30, "bold", (244, 248, 244))
    # Large EV plug icon center
    _draw_ev_plug(dr, S // 2, 330, 116, fill=(22, 142, 68), accent=(246, 248, 246))
    _fit_text(dr, (60, 442, S - 60, 486), "LADEN  /  FREE", 26, "bold", (26, 138, 68))
    ev_bay = os.path.join(TEX_DIR, "sf_ev_bay.png")
    save_png(bay, ev_bay)
    uv["ev_bay"] = [0.0, 0.0, 1.0, 1.0]

    # C. Architectural light lens strip (64x256, cool-warm frosted diffuser with subtle louvers)
    lw, lh = 128, 64
    lens = Image.new("RGB", (lw, lh), (242, 236, 218))
    dl = ImageDraw.Draw(lens)
    dl.rectangle([0, 0, lw - 1, lh - 1], outline=(72, 76, 82), width=4)
    for y in range(8, lh - 8, 6):
        dl.line([(6, y), (lw - 7, y)], fill=(252, 248, 236), width=2)
    save_png(lens, os.path.join(TEX_DIR, "sf_light_lens.png"))

    # D. Polycarbonate clear canopy RGBA PNG (256x256 with alpha=0.40, subtle fluted ribs)
    pw, ph = 256, 256
    pc = np.zeros((ph, pw, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float64)
    # Base clear cool-tinted polycarbonate (RGB ~215, 232, 240, alpha ~105)
    rib = 0.5 + 0.5 * np.cos(xx / float(pw) * 2.0 * math.pi * 24.0)
    alpha = 96.0 + 26.0 * rib + 10.0 * np.sin(yy / float(ph) * math.pi)
    pc[:, :, 0] = np.clip(206 + 24 * rib, 0, 255).astype(np.uint8)
    pc[:, :, 1] = np.clip(226 + 20 * rib, 0, 255).astype(np.uint8)
    pc[:, :, 2] = np.clip(240 + 14 * rib, 0, 255).astype(np.uint8)
    pc[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)
    # Crisp frame border
    pc[:6, :, 3] = 210; pc[-6:, :, 3] = 210; pc[:, :6, 3] = 210; pc[:, -6:, 3] = 210
    im_pc = Image.fromarray(pc, mode="RGBA")
    save_png(im_pc, os.path.join(TEX_DIR, "sf_polycarb.png"))
    print(f"[tex] misc textures generated in {TEX_DIR}")

    # E. Parasol fabric atlas (cream / sage / terracotta stripes, 256x256)
    pw2, ph2 = 256, 256
    par = Image.new("RGB", (pw2, ph2), (240, 234, 220))
    dp = ImageDraw.Draw(par)
    for k in range(8):
        x0 = k * 32
        if k % 2 == 1:
            dp.rectangle([x0, 0, x0 + 31, ph2], fill=(224, 214, 196))
    # Outer trim edge
    dp.rectangle([0, 0, pw2 - 1, ph2 - 1], outline=(182, 172, 154), width=6)
    save_png(par, os.path.join(TEX_DIR, "sf_parasol_fabric.png"))
    return uv


def generate_planter_greens_mask():
    """Generate crisp alpha-MASK boxwood foliage card atlas (384x384 RGBA PNG).

    Used by SF_PlanterGreensMaskDE for crossed/cap planter foliage cards.
    Binary alpha (0/255) for clean WebGL2 alpha-test clipping, zero opaque box cores.
    """
    S = 384
    rng = np.random.default_rng(2198)
    rgb = np.zeros((S, S, 3), dtype=np.uint8)
    rgb[:, :] = (26, 62, 24)
    alpha = np.zeros((S, S), dtype=np.uint8)

    im = Image.fromarray(rgb, mode="RGB")
    dr = ImageDraw.Draw(im)
    mask = Image.new("L", (S, S), 0)
    dm = ImageDraw.Draw(mask)

    # Soft rounded cushion silhouette bounds (leave 4% transparent border margin)
    cx, cy = S * 0.5, S * 0.52
    rx, ry = S * 0.455, S * 0.445

    def inside_cushion(px, py, margin=0.0):
        dx = (px - cx) / (rx * (1.0 - margin))
        dy = (py - cy) / (ry * (1.0 - margin))
        r2 = dx * dx + dy * dy
        # Slight organic lobing / angular clipped-boxwood outline
        ang = math.atan2(dy, dx)
        lob = 1.0 + 0.045 * math.sin(ang * 5.0 + 0.7) + 0.03 * math.cos(ang * 8.0 - 0.4)
        return r2 <= lob * lob

    # 1. Dense opaque core silhouette of clipped boxwood (still leafy rim via leaf overdraw)
    sil_pts = []
    for k in range(96):
        ang = 2.0 * math.pi * k / 96.0
        lob = 1.0 + 0.045 * math.sin(ang * 5.0 + 0.7) + 0.03 * math.cos(ang * 8.0 - 0.4)
        sil_pts.append((cx + rx * lob * math.cos(ang), cy + ry * lob * math.sin(ang)))
    dr.polygon(sil_pts, fill=(24, 58, 22))
    dm.polygon(sil_pts, fill=255)

    # 2. Layered boxwood leaf clusters (thousands of small oval leaves, brightest toward top-left)
    n_leaf = 2400
    for k in range(n_leaf):
        # Uniform sample inside cushion, biased slightly denser at perimeter for crisp silhouette
        th = rng.uniform(0.0, 2.0 * math.pi)
        rr = math.sqrt(rng.uniform(0.0, 1.0))
        if rng.random() < 0.25:
            rr = rng.uniform(0.80, 1.02)
        px = cx + rx * rr * math.cos(th)
        py = cy + ry * rr * math.sin(th)
        if not inside_cushion(px, py, margin=-0.03):
            continue
        # Light direction top-left
        lx = (px - cx) / rx
        ly = (py - cy) / ry
        shade = 0.50 + 0.32 * (-0.55 * lx - 0.65 * ly) + rng.normal(0.0, 0.11)
        if rr > 0.86:
            shade -= 0.12
        shade = float(np.clip(shade, 0.0, 1.0))
        # Boxwood greens: dark olive to sunlit mid-green
        cr = int(22 + 74 * shade + rng.uniform(-6, 6))
        cg = int(58 + 92 * shade + rng.uniform(-8, 8))
        cb = int(20 + 40 * shade + rng.uniform(-4, 4))
        cr = max(12, min(120, cr))
        cg = max(42, min(164, cg))
        cb = max(12, min(72, cb))
        # Small leaf ellipse oriented outward + slight random rotation
        ang = math.atan2(py - cy, px - cx) + rng.uniform(-0.9, 0.9)
        lw = rng.uniform(5.2, 9.5)
        lh = rng.uniform(2.8, 5.2)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for j in range(10):
            a = 2.0 * math.pi * j / 10.0
            ex = lw * math.cos(a)
            ey = lh * math.sin(a)
            pts.append((px + ex * ca - ey * sa, py + ex * sa + ey * ca))
        col = (cr, cg, cb)
        dr.polygon(pts, fill=col)
        dm.polygon(pts, fill=255)

    # 3. Sparse bright leaf highlights near the top-left crown
    for k in range(320):
        th = rng.uniform(0.0, 2.0 * math.pi)
        rr = rng.uniform(0.0, 0.82)
        px = cx + rx * rr * math.cos(th)
        py = cy + ry * rr * math.sin(th)
        if (px - cx) / rx * 0.6 + (py - cy) / ry * 0.8 > 0.15:
            continue
        if not inside_cushion(px, py, margin=0.03):
            continue
        ang = rng.uniform(0.0, 2.0 * math.pi)
        lw = rng.uniform(4.0, 7.2)
        lh = rng.uniform(2.0, 3.6)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for j in range(8):
            a = 2.0 * math.pi * j / 8.0
            ex = lw * math.cos(a)
            ey = lh * math.sin(a)
            pts.append((px + ex * ca - ey * sa, py + ex * sa + ey * ca))
        col = (int(rng.uniform(96, 138)), int(rng.uniform(140, 178)), int(rng.uniform(58, 88)))
        dr.polygon(pts, fill=col)
        dm.polygon(pts, fill=255)

    arr = np.asarray(im, dtype=np.uint8)
    al = np.asarray(mask, dtype=np.uint8)
    # Binary alpha for clean WebGL2 MASK clip; keep leaf-colored RGB in transparent texels
    al = np.where(al >= 128, 255, 0).astype(np.uint8)
    rgba = np.dstack([arr, al])
    out = Image.fromarray(rgba, mode="RGBA")
    p = os.path.join(TEX_DIR, "sf_planter_greens_mask.png")
    save_png(out, p)
    print(f"[tex] planter greens alpha-MASK generated: {p} cover={float((al > 0).mean()):.3f}")
    return p


# ==============================================================================
# 5. PBR Material Maps (baseline SOF0 JPEG 256x256): Anthracite, Brushed Alu, Timber
# ==============================================================================

def height_to_normal(h, strength=1.2):
    h = h.astype(np.float64)
    dcol = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    drow = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dcol * strength * h.shape[0] / 64.0
    ny = drow * strength * h.shape[0] / 64.0
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln; ny /= ln; nz /= ln
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def generate_pbr_maps():
    W = 256
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    # 1. Brushed Anthracite Aluminum
    rng = np.random.default_rng(2101)
    streak = rng.normal(0.0, 1.0, size=(W, 1))
    streak = np.repeat(streak, W, axis=1)
    streak = np.asarray(Image.fromarray(np.clip(128 + streak * 24, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float64) - 128.0
    streak /= 24.0
    base = 44.0 + streak * 5.5 + rng.normal(0.0, 1.2, (W, W))
    diff = np.stack([np.clip(base * 0.96, 0, 255), np.clip(base * 1.00, 0, 255), np.clip(base * 1.08, 0, 255)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff), os.path.join(TEX_DIR, "sf_anthracite_diff.jpg"), 82)
    hgt = 0.5 + streak * 0.05 + rng.normal(0, 0.012, (W, W))
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt, 0.55)), os.path.join(TEX_DIR, "sf_anthracite_nor.jpg"), 82)
    rough = np.clip(0.38 + streak * 0.05 + rng.normal(0, 0.015, (W, W)), 0.22, 0.60)
    save_baseline_jpeg(Image.fromarray((rough * 255).astype(np.uint8)), os.path.join(TEX_DIR, "sf_anthracite_rough.jpg"), 80)

    # 2. Brushed Light Aluminum / Galvanized Steel
    rng2 = np.random.default_rng(2102)
    streak2 = rng2.normal(0.0, 1.0, size=(1, W))
    streak2 = np.repeat(streak2, W, axis=0)
    streak2 = np.asarray(Image.fromarray(np.clip(128 + streak2 * 28, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), dtype=np.float64) - 128.0
    streak2 /= 28.0
    base2 = 192.0 + streak2 * 8.0 + rng2.normal(0.0, 1.5, (W, W))
    diff2 = np.stack([np.clip(base2 * 0.99, 0, 255), np.clip(base2 * 1.00, 0, 255), np.clip(base2 * 1.02, 0, 255)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff2), os.path.join(TEX_DIR, "sf_alubrushed_diff.jpg"), 82)
    hgt2 = 0.5 + streak2 * 0.06 + rng2.normal(0, 0.012, (W, W))
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt2, 0.50)), os.path.join(TEX_DIR, "sf_alubrushed_nor.jpg"), 82)
    rough2 = np.clip(0.32 + streak2 * 0.05 + rng2.normal(0, 0.015, (W, W)), 0.18, 0.52)
    save_baseline_jpeg(Image.fromarray((rough2 * 255).astype(np.uint8)), os.path.join(TEX_DIR, "sf_alubrushed_rough.jpg"), 80)

    # 3. Oiled German Larch Timber Slats (horizontal grain)
    rng3 = np.random.default_rng(2103)
    grain = np.zeros((W, W), dtype=np.float64)
    for k in range(24):
        freq = 0.08 + 0.14 * (k / 24.0)
        ph = rng3.uniform(0, 6.28)
        grain += np.sin(yy * freq * 2.0 * math.pi / 12.0 + np.sin(xx / 32.0 + ph) * 1.2 + ph) / 24.0
    # 4 visual plank gaps (every 64 px)
    gap = np.where((yy.astype(np.int32) % 64) < 4, -0.28, 0.0)
    t_v = 0.5 + grain * 0.25 + gap + rng3.normal(0, 0.015, (W, W))
    t_v = np.clip(t_v, 0.0, 1.0)
    # Warm honey-brown larch RGB
    r_t = 118.0 + t_v * 62.0
    g_t = 82.0 + t_v * 46.0
    b_t = 48.0 + t_v * 28.0
    diff3 = np.stack([r_t, g_t, b_t], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff3), os.path.join(TEX_DIR, "sf_timber_diff.jpg"), 82)
    save_baseline_jpeg(Image.fromarray(height_to_normal(0.5 + grain * 0.18 + gap * 1.5, 0.9)), os.path.join(TEX_DIR, "sf_timber_nor.jpg"), 82)
    rough3 = np.clip(0.68 + rng3.normal(0, 0.03, (W, W)) + gap * 0.4, 0.35, 0.95)
    save_baseline_jpeg(Image.fromarray((rough3 * 255).astype(np.uint8)), os.path.join(TEX_DIR, "sf_timber_rough.jpg"), 80)
    print("[tex] PBR maps generated")


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    pylon_uv, pylon_sz = build_pylon_atlas()
    cart_uv, cart_sz = build_cart_atlas()
    flag_uv, flag_sz = build_flag_atlas()
    misc_uv = build_misc_textures()
    generate_pbr_maps()
    generate_planter_greens_mask()
    meta = {
        "pylon_uv": pylon_uv,
        "pylon_atlas_size": pylon_sz,
        "cart_uv": cart_uv,
        "cart_atlas_size": cart_sz,
        "flag_uv": flag_uv,
        "flag_atlas_size": flag_sz,
        "misc_uv": misc_uv,
    }
    out = os.path.join(TEX_DIR, "sf_uv_map.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, ensure_ascii=True)
    print(f"[tex] wrote {out}")


if __name__ == "__main__":
    main()
