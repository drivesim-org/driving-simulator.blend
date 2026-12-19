#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_signal_textures.py -- Crisp Texture & Atlas Generator for Baunatal Red-Zone
German Traffic Signals (Peitschenmast-Ampelanlagen & Fussgaengerampeln).

Generates baseline SOF0 JPEGs for galvanized steel, matte black housing metal
and concrete footing PBR maps, plus lossless PNG atlases for:
  - Pedestrian signal lenses (Ampelmann red standing / green walking)
  - StVO Z350 crosswalk sign + yellow Anforderungstaster push-box face panel

Strictly ASCII / English identifiers and zero Cyrillic.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")

FONT_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedBold.ttf"
FONT_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_font(size):
    for p in (FONT_BOLD, FONT_DEJAVU):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                continue
    return ImageFont.load_default()


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in str(text))


def save_baseline_jpeg(im, path, quality=82):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q = min(int(quality), 84)
    im.convert("RGB").save(path, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert raw[:2] == b"\xff\xd8" and len(raw) > 100
    assert b"\xff\xc2" not in raw, f"SOF2 forbidden: {path}"


def save_png(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    raw = open(path, "rb").read()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    assert b"WEBP" not in raw[:64]


def height_to_normal(h, strength=1.0):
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


def gen_galvanized():
    """Hot-dip galvanized steel PBR maps (256x256 baseline JPEG)."""
    W = 256
    rng = np.random.default_rng(5101)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    # Spangled crystalline zinc pattern (Voronoi-like patches)
    n_pts = 55
    px = rng.uniform(0, W, n_pts)
    py = rng.uniform(0, W, n_pts)
    pv = rng.uniform(-1.0, 1.0, n_pts)
    dmin = np.full((W, W), 1e18)
    val = np.zeros((W, W))
    for i in range(n_pts):
        dx = np.abs(xx - px[i]); dx = np.minimum(dx, W - dx)
        dy = np.abs(yy - py[i]); dy = np.minimum(dy, W - dy)
        d2 = dx * dx + dy * dy
        m = d2 < dmin
        dmin[m] = d2[m]
        val[m] = pv[i]
    seams = np.abs(np.gradient(val, axis=0)) + np.abs(np.gradient(val, axis=1))
    seams = np.clip(seams * 3.8, 0.0, 1.0)
    streak = rng.normal(0.0, 1.0, size=(1, W))
    streak = np.repeat(streak, W, axis=0)
    streak = np.asarray(
        Image.fromarray(np.clip(128 + streak * 28, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)),
        dtype=np.float64,
    ) - 128.0
    streak /= 28.0
    base = 174.0 + val * 15.0 + streak * 5.5 + rng.normal(0.0, 2.0, (W, W)) - seams * 9.0
    diff = np.stack([np.clip(base * 0.99, 0, 255), np.clip(base * 1.00, 0, 255), np.clip(base * 1.03, 0, 255)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff), os.path.join(TEX_DIR, "ts_galv_diff.jpg"), 82)
    hgt = 0.5 + val * 0.12 + streak * 0.08 - seams * 0.20
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt, 0.75)), os.path.join(TEX_DIR, "ts_galv_nor.jpg"), 82)
    rough = np.clip(0.42 + val * 0.10 + seams * 0.16 + rng.normal(0.0, 0.02, (W, W)), 0.22, 0.74)
    save_baseline_jpeg(Image.fromarray((rough * 255).astype(np.uint8)), os.path.join(TEX_DIR, "ts_galv_rough.jpg"), 80)


def gen_black_metal():
    """Matte textured black powder-coated signal housing metal PBR maps (128x128)."""
    W = 128
    rng = np.random.default_rng(5102)
    base = 32.0 + rng.normal(0.0, 2.4, (W, W))
    # subtle vertical brushed grain
    g = rng.normal(0.0, 1.2, size=(1, W)).repeat(W, axis=0)
    base = base + g
    diff = np.stack([np.clip(base, 18, 52), np.clip(base + 1.5, 18, 55), np.clip(base + 3.5, 18, 60)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff), os.path.join(TEX_DIR, "ts_blackmetal_diff.jpg"), 80)
    hgt = 0.5 + rng.normal(0.0, 0.08, (W, W)) + g * 0.05
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt, 0.45)), os.path.join(TEX_DIR, "ts_blackmetal_nor.jpg"), 80)
    rough = np.clip(0.48 + rng.normal(0.0, 0.035, (W, W)), 0.32, 0.68)
    save_baseline_jpeg(Image.fromarray((rough * 255).astype(np.uint8)), os.path.join(TEX_DIR, "ts_blackmetal_rough.jpg"), 78)


def gen_concrete():
    """Weathered light-grey concrete footing PBR maps (128x128)."""
    W = 128
    rng = np.random.default_rng(5103)
    n = rng.normal(0.0, 6.0, (W, W))
    sm = np.asarray(
        Image.fromarray(np.clip(128 + n * 4, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),
        dtype=np.float64,
    ) - 128.0
    base = 146.0 + sm * 0.35 + rng.normal(0.0, 2.2, (W, W))
    diff = np.stack([np.clip(base * 1.02, 0, 255), np.clip(base * 1.00, 0, 255), np.clip(base * 0.96, 0, 255)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff), os.path.join(TEX_DIR, "ts_concrete_diff.jpg"), 82)
    hgt = 0.5 + sm * 0.002 + rng.normal(0.0, 0.02, (W, W))
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt, 0.55)), os.path.join(TEX_DIR, "ts_concrete_nor.jpg"), 80)
    rough = np.clip(0.84 + rng.normal(0.0, 0.03, (W, W)), 0.72, 0.95)
    save_baseline_jpeg(Image.fromarray((rough * 255).astype(np.uint8)), os.path.join(TEX_DIR, "ts_concrete_rough.jpg"), 78)


def draw_ampelmann(dr, cx, cy, scale, standing, fill=(10, 12, 14, 255), light=None):
    """Draw crisp German Ampelmann silhouette (standing red / walking green)."""
    s = float(scale)
    if standing:
        # Standing figure: round head, upright torso, arms hanging down, straight legs
        r_head = s * 0.105
        dr.ellipse([cx - r_head, cy - s * 0.62 - r_head, cx + r_head, cy - s * 0.62 + r_head], fill=fill)
        # torso rounded rectangle
        dr.rounded_rectangle([cx - s * 0.10, cy - s * 0.47, cx + s * 0.10, cy - s * 0.05], radius=int(s * 0.06), fill=fill)
        # arms down
        dr.line([(cx - s * 0.095, cy - s * 0.43), (cx - s * 0.175, cy - s * 0.17)], fill=fill, width=int(s * 0.075))
        dr.line([(cx + s * 0.095, cy - s * 0.43), (cx + s * 0.175, cy - s * 0.17)], fill=fill, width=int(s * 0.075))
        # legs straight
        dr.line([(cx - s * 0.055, cy - s * 0.07), (cx - s * 0.06, cy + s * 0.42)], fill=fill, width=int(s * 0.095))
        dr.line([(cx + s * 0.055, cy - s * 0.07), (cx + s * 0.06, cy + s * 0.42)], fill=fill, width=int(s * 0.095))
        # feet
        dr.rounded_rectangle([cx - s * 0.14, cy + s * 0.36, cx - s * 0.03, cy + s * 0.46], radius=int(s * 0.03), fill=fill)
        dr.rounded_rectangle([cx + s * 0.03, cy + s * 0.36, cx + s * 0.14, cy + s * 0.46], radius=int(s * 0.03), fill=fill)
    else:
        # Walking figure striding forward
        r_head = s * 0.105
        dr.ellipse([cx - r_head + s * 0.03, cy - s * 0.62 - r_head, cx + r_head + s * 0.03, cy - s * 0.62 + r_head], fill=fill)
        # leaning torso
        dr.line([(cx + s * 0.02, cy - s * 0.47), (cx - s * 0.02, cy - s * 0.07)], fill=fill, width=int(s * 0.20))
        # swinging arms
        dr.line([(cx + s * 0.01, cy - s * 0.43), (cx - s * 0.17, cy - s * 0.30)], fill=fill, width=int(s * 0.075))
        dr.line([(cx + s * 0.02, cy - s * 0.43), (cx + s * 0.20, cy - s * 0.20)], fill=fill, width=int(s * 0.075))
        # striding legs
        dr.line([(cx - s * 0.02, cy - s * 0.08), (cx - s * 0.21, cy + s * 0.31)], fill=fill, width=int(s * 0.095))
        dr.line([(cx - s * 0.02, cy - s * 0.08), (cx + s * 0.18, cy + s * 0.28)], fill=fill, width=int(s * 0.095))
        # feet
        dr.line([(cx - s * 0.21, cy + s * 0.31), (cx - s * 0.27, cy + s * 0.41)], fill=fill, width=int(s * 0.085))
        dr.line([(cx + s * 0.18, cy + s * 0.28), (cx + s * 0.26, cy + s * 0.38)], fill=fill, width=int(s * 0.085))


def gen_ped_atlas():
    """
    1024x256 PNG atlas with 4 cells (256x256 each):
      Cell 0 (u 0.00..0.25): RED standing Ampelmann LIT
      Cell 1 (u 0.25..0.50): GREEN walking Ampelmann LIT
      Cell 2 (u 0.50..0.75): RED standing Ampelmann OFF (dark smoky glass, faint tint)
      Cell 3 (u 0.75..1.00): GREEN walking Ampelmann OFF (dark smoky glass, faint tint)
    """
    W, H = 1024, 256
    im = Image.new("RGB", (W, H), (14, 15, 17))
    dr = ImageDraw.Draw(im)

    def draw_cell(x0, bg_outer, bg_inner, bg_hi, standing, off=False):
        pad = 16
        dr.rounded_rectangle([x0, 0, x0 + 255, 255], radius=24, fill=(14, 15, 17))
        dr.rounded_rectangle([x0 + pad - 3, pad - 3, x0 + 256 - pad + 3, 256 - pad + 3], radius=18, fill=(74, 78, 82) if not off else (52, 55, 58))
        dr.rounded_rectangle([x0 + pad, pad, x0 + 256 - pad, 256 - pad], radius=15, fill=bg_outer)
        for k in range(14):
            f = 1.0 - k / 15.0
            inset = int(16 + k * 2.4)
            col = tuple(int(bg_outer[j] * (1 - f) + (bg_inner[j] if k < 10 else bg_hi[j]) * f) for j in range(3))
            dr.rounded_rectangle([x0 + inset, inset, x0 + 256 - inset, 256 - inset], radius=max(6, 15 - k // 2), fill=col)
        dr.arc([x0 + 30, 28, x0 + 150, 130], start=185, end=265,
               fill=tuple(min(255, bg_hi[j] + (45 if not off else 18)) for j in range(3)), width=3)
        if off:
            # Subtle glass tint in silhouette when unlit
            draw_ampelmann(dr, x0 + 128, 132, 170.0, standing=standing, fill=(18, 20, 22))
        else:
            draw_ampelmann(dr, x0 + 128, 132, 170.0, standing=standing, fill=(12, 13, 15))

    # LIT red standing
    draw_cell(0, (96, 8, 6), (218, 22, 16), (255, 64, 48), True, off=False)
    # LIT green walking
    draw_cell(256, (6, 62, 22), (16, 182, 66), (66, 246, 120), False, off=False)
    # OFF red standing (dark smoky red-tinted glass)
    draw_cell(512, (34, 18, 18), (52, 26, 25), (74, 36, 34), True, off=True)
    # OFF green walking (dark smoky green-tinted glass)
    draw_cell(768, (18, 30, 22), (26, 44, 32), (38, 60, 44), False, off=True)
    save_png(im, os.path.join(TEX_DIR, "ts_ped_atlas.png"))


def gen_signs_atlas():
    """
    512x256 PNG atlas:
      Left  cell (0..256): StVO Zeichen 350 Fussgaengerueberweg (blue square)
      Right cell (256..512): Yellow Anforderungstaster push-button face panel
    """
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (20, 22, 24))
    dr = ImageDraw.Draw(im)

    # --- Cell 0: StVO Z350 crosswalk sign ---
    x0, y0 = 0, 0
    dr.rectangle([x0, y0, x0 + 255, y0 + 255], fill=(12, 13, 15))
    dr.rectangle([x0 + 5, y0 + 5, x0 + 250, y0 + 250], fill=(244, 246, 244))
    dr.rectangle([x0 + 10, y0 + 10, x0 + 245, y0 + 245], fill=(10, 64, 148))
    # White triangle
    tri = [(x0 + 128, y0 + 30), (x0 + 218, y0 + 218), (x0 + 38, y0 + 218)]
    dr.polygon(tri, fill=(246, 248, 246))
    # Black zebra stripes at bottom
    for zb in range(5):
        zx = x0 + 68 + zb * 26
        dr.rectangle([zx, y0 + 186, zx + 14, y0 + 208], fill=(14, 15, 17))
    # Walking pedestrian silhouette (black)
    pxc = x0 + 128
    dr.ellipse([pxc - 12, y0 + 84, pxc + 12, y0 + 108], fill=(14, 15, 17))
    dr.line([(pxc, y0 + 108), (pxc + 2, y0 + 152)], fill=(14, 15, 17), width=14)
    dr.line([(pxc + 1, y0 + 148), (pxc - 20, y0 + 184)], fill=(14, 15, 17), width=10)
    dr.line([(pxc + 1, y0 + 148), (pxc + 24, y0 + 184)], fill=(14, 15, 17), width=10)
    dr.line([(pxc, y0 + 124), (pxc - 24, y0 + 146)], fill=(14, 15, 17), width=9)
    dr.line([(pxc + 2, y0 + 122), (pxc + 24, y0 + 144)], fill=(14, 15, 17), width=9)

    # --- Cell 1: Yellow Anforderungstaster front plate ---
    x1 = 256
    # RAL 1003 signal yellow field
    dr.rectangle([x1, 0, x1 + 255, 255], fill=(242, 196, 14))
    # Outer cast shadow edge
    dr.rectangle([x1 + 3, 3, x1 + 252, 252], outline=(188, 146, 6), width=4)
    # Recessed black/dark-grey push button pad
    dr.rounded_rectangle([x1 + 46, 26, x1 + 210, 182], radius=16, fill=(22, 24, 27))
    dr.rounded_rectangle([x1 + 52, 32, x1 + 204, 176], radius=12, fill=(36, 39, 43))
    # Inner tactile silver ring + black push button center
    cx_b, cy_b = x1 + 128, 104
    dr.ellipse([cx_b - 50, cy_b - 50, cx_b + 50, cy_b + 50], fill=(158, 164, 170))
    dr.ellipse([cx_b - 40, cy_b - 40, cx_b + 40, cy_b + 40], fill=(18, 20, 22))
    # Crisp white hand/press icon + dots inside button
    dr.ellipse([cx_b - 10, cy_b - 30, cx_b + 10, cy_b - 10], fill=(232, 236, 240))
    dr.rounded_rectangle([cx_b - 12, cy_b - 12, cx_b + 14, cy_b + 26], radius=6, fill=(232, 236, 240))
    # 3x2 tactile dots below pad (kept clear of the instruction label)
    for r_ in range(2):
        for c_ in range(3):
            ddx = x1 + 108 + c_ * 20
            ddy = 190 + r_ * 15
            dr.ellipse([ddx - 5, ddy - 5, ddx + 5, ddy + 5], fill=(24, 26, 28))
    # Small "DRUECKEN" instruction label at bottom, well below the tactile dots
    txt = "DR\u00dcCKEN"
    assert not has_cyrillic(txt)
    fnt = load_font(26)
    bb = dr.textbbox((0, 0), txt, font=fnt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x1 + (256 - tw) // 2 - bb[0], 220 - bb[1]), txt, font=fnt, fill=(18, 20, 22))

    save_png(im, os.path.join(TEX_DIR, "ts_signs_atlas.png"))


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    gen_galvanized()
    gen_black_metal()
    gen_concrete()
    gen_ped_atlas()
    gen_signs_atlas()
    print("[tex] Generated traffic signal textures in", TEX_DIR)


if __name__ == "__main__":
    main()
