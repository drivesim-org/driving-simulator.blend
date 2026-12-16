#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_stadtpark_textures.py -- Generates crisp baseline SOF0 JPEG / PNG PBR
textures for Baunatal Stadtpark Green Corridors (mz_stadtpark_green):

  - sp_gravel_diff/nor/rough.jpg : Wassergebundene Decke #B8AF9C sandstone-gravel path
  - sp_granite_diff/nor.jpg      : flush granite Tiefbord edge stones
  - sp_timber_diff/nor.jpg       : warm larch park bridge/railing/Schaukasten timber
  - sp_metal_galv_diff/nor.jpg   : galvanized steel railing/girder finish
  - sp_metal_anth_diff/rough.jpg : anthracite RAL 7016 powder-coated bollards/frames
  - sp_schaukasten_stadtpark.png : crisp 'Stadtpark Baunatal' park info board poster
  - sp_schaukasten_bauna.png     : crisp 'Bauna-Gruenkorridor & Parkstadion' info board
  - sp_perennial_mask.png        : alpha-MASK ornamental German perennial bed card
  - sp_reed_mask.png             : alpha-MASK Bauna creek reed & sedge strip card
  - sp_shrub_mask.png            : alpha-MASK native park shrub/fern clump card

Strictly ASCII / English identifiers and zero Cyrillic.
All JPEGs are strictly baseline SOF0 (progressive=False), all PNGs optimized RGBA/RGB.
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)


def save_jpg_base(im, name, quality=86):
    p = os.path.join(TEX_DIR, name)
    im.convert("RGB").save(p, format="JPEG", quality=quality, progressive=False, optimize=True)
    return p


def save_png_base(im, name):
    p = os.path.join(TEX_DIR, name)
    im.save(p, format="PNG", optimize=True)
    return p


def make_normal_from_height(h, strength=2.0):
    """Build tangent-space RGB normal map from float height array in [0,1]."""
    gy, gx = np.gradient(h)
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln
    ny /= ln
    nz /= ln
    r = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    g = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    b = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")


def gen_gravel():
    """Wassergebundene Decke #B8AF9C (184, 175, 156) fine sandstone-gravel PBR."""
    S = 512
    rng = np.random.default_rng(20261216)
    # Multi-scale mineral aggregate noise (periodic via FFT for seamless tiling)
    def band_noise(sig_lo, sig_hi):
        n = rng.normal(0.0, 1.0, (S, S))
        F = np.fft.fft2(n)
        fy = np.fft.fftfreq(S)[:, None]
        fx = np.fft.fftfreq(S)[None, :]
        fr = np.sqrt(fx * fx + fy * fy)
        filt = np.exp(-0.5 * (fr / sig_hi) ** 2) * (1.0 - np.exp(-0.5 * (fr / max(1e-4, sig_lo)) ** 2))
        out = np.real(np.fft.ifft2(F * filt))
        out = (out - out.mean()) / max(1e-6, out.std())
        return out

    coarse = band_noise(0.004, 0.018)
    mid = band_noise(0.02, 0.08)
    fine = band_noise(0.10, 0.38)
    grit = rng.normal(0.0, 1.0, (S, S))

    # Height field for crisp aggregate normal + roughness variation
    h = 0.50 + 0.16 * coarse + 0.16 * mid + 0.14 * fine + 0.08 * grit
    # Add embedded small limestone/grit pebbles
    yy, xx = np.mgrid[0:S, 0:S]
    im = Image.new("RGB", (S, S), (0, 0, 0))
    base = np.zeros((S, S, 3), dtype=np.float32)
    # Warm sandstone-gravel #B8AF9C
    base[:, :, 0] = 186.0 + 12.0 * coarse + 8.0 * mid + 7.0 * fine
    base[:, :, 1] = 177.0 + 11.0 * coarse + 8.0 * mid + 7.0 * fine
    base[:, :, 2] = 157.0 + 10.0 * coarse + 7.0 * mid + 6.0 * fine

    # Scatter fine warm/cool aggregate flecks (pebbles 1-3 px)
    fleck_rng = random.Random(7716)
    for _ in range(2600):
        px = fleck_rng.randrange(S)
        py = fleck_rng.randrange(S)
        r = fleck_rng.choice((1, 1, 1, 2, 2))
        tone = fleck_rng.choice((-22, -16, -10, 10, 16, 22, 28))
        warm = fleck_rng.randint(-5, 5)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + 1:
                    qx = (px + dx) % S
                    qy = (py + dy) % S
                    base[qy, qx, 0] += tone + warm
                    base[qy, qx, 1] += tone
                    base[qy, qx, 2] += tone - warm
                    h[qy, qx] += 0.06 if r == 1 else 0.10

    # Subtle natural compacted path variation banding
    x_norm = xx.astype(np.float32) / S
    band = 4.0 * np.sin(x_norm * math.tau * 2.0)
    base[:, :, 0] += band
    base[:, :, 1] += band * 0.95
    base[:, :, 2] += band * 0.85

    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB")
    save_jpg_base(im, "sp_gravel_diff.jpg", quality=88)

    # Roughness (high ~0.84-0.96, slightly smoother on compacted fine sand)
    r_arr = np.clip(0.90 - 0.04 * fine - 0.03 * mid + 0.03 * grit, 0.78, 0.98)
    r_rgb = np.stack([r_arr * 255.0] * 3, axis=-1).astype(np.uint8)
    save_jpg_base(Image.fromarray(r_rgb, mode="RGB"), "sp_gravel_rough.jpg", quality=84)

    # Normal map
    h_norm = (h - h.min()) / max(1e-6, h.max() - h.min())
    h_im = Image.fromarray((h_norm * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.6))
    nor = make_normal_from_height(np.asarray(h_im, dtype=np.float32) / 255.0, strength=2.6)
    save_jpg_base(nor, "sp_gravel_nor.jpg", quality=86)
    print("[tex] gravel done")


def gen_granite():
    """Flush granite Tiefbord edge stone (warm light-grey granite #AEA99D)."""
    S = 256
    rng = np.random.default_rng(4021)
    n_coarse = rng.normal(0, 1, (S, S))
    n_fine = rng.normal(0, 1, (S, S))
    # Crystalline granite speckle
    speck = (rng.random((S, S)) > 0.90).astype(np.float32) * 20.0 - (rng.random((S, S)) > 0.90).astype(np.float32) * 18.0
    base = np.zeros((S, S, 3), dtype=np.float32)
    base[:, :, 0] = 176.0 + 4.0 * n_coarse + 5.0 * n_fine + speck
    base[:, :, 1] = 172.0 + 4.0 * n_coarse + 5.0 * n_fine + speck
    base[:, :, 2] = 162.0 + 4.0 * n_coarse + 5.0 * n_fine + speck
    # Subtle stone segment joint every 128 px vertically
    base[0:2, :, :] *= 0.78
    base[126:130, :, :] *= 0.80
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB")
    save_jpg_base(im, "sp_granite_diff.jpg", quality=86)
    h = 0.5 + 0.10 * n_fine + 0.06 * n_coarse + 0.05 * speck / 20.0
    h[0:2, :] = 0.25
    h[126:130, :] = 0.28
    nor = make_normal_from_height(np.clip(h, 0, 1), strength=2.2)
    save_jpg_base(nor, "sp_granite_nor.jpg", quality=84)
    print("[tex] granite done")


def gen_timber():
    """Warm larch/Douglas-fir park timber slats & bridge planks (512x512)."""
    S = 512
    rng = np.random.default_rng(8821)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = xx / S
    v = yy / S
    # Wood grain running along U (horizontal) with knots & growth rings
    warp = 0.06 * np.sin(u * math.tau * 2.0 + 0.8) + 0.03 * np.sin(u * math.tau * 5.0)
    grain = 0.5 + 0.5 * np.sin((v * 36.0 + warp * 10.0) * math.tau * 0.35)
    ring = 0.5 + 0.5 * np.sin((v * 14.0 + warp * 6.0) * math.tau * 0.32)
    fine = rng.normal(0.0, 1.0, (S, S))
    light = 0.80 + 0.16 * grain + 0.10 * ring + 0.025 * fine
    # Horizontal plank seams (4 planks across V)
    seam_v = (v * 4.0) % 1.0
    seam_mask = np.ones_like(v)
    seam_mask[(seam_v < 0.022) | (seam_v > 0.978)] = 0.48
    # Slight per-plank tonal variation
    plank_id = np.floor(v * 4.0).astype(np.int32)
    tone_tab = np.array([1.00, 0.94, 1.04, 0.96], dtype=np.float32)
    light *= seam_mask * tone_tab[np.clip(plank_id, 0, 3)]

    r = np.clip(194.0 * light + rng.normal(0, 2.2, (S, S)), 55, 250)
    g = np.clip(140.0 * light + rng.normal(0, 1.8, (S, S)), 38, 210)
    b = np.clip(84.0 * light + rng.normal(0, 1.5, (S, S)), 22, 160)
    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    im = Image.fromarray(arr, mode="RGB")
    dr = ImageDraw.Draw(im)
    # Subtle knots and longitudinal grain streaks
    for kx, ky, kr in ((118, 136, 9), (376, 396, 11), (246, 220, 7)):
        dr.ellipse([kx - kr * 2, ky - kr * 0.7, kx + kr * 2, ky + kr * 0.7], outline=(108, 68, 34), width=2)
        dr.ellipse([kx - kr, ky - kr * 0.35, kx + kr, ky + kr * 0.35], fill=(88, 54, 26))
    for _ in range(42):
        y0 = int(rng.integers(2, S - 2))
        x0 = int(rng.integers(0, S - 60))
        ln = int(rng.integers(28, 140))
        dr.line([(x0, y0), (min(S - 1, x0 + ln), y0 + int(rng.integers(-1, 2)))], fill=(128, 86, 46), width=1)
    # Darken plank seams crisply
    for sv in (0, 128, 256, 384):
        dr.rectangle([0, sv, S - 1, sv + 3], fill=(54, 36, 20))
    save_jpg_base(im, "sp_timber_diff.jpg", quality=88)

    h = light * 0.8 + 0.1 * grain
    h[0:4, :] *= 0.35
    h[128:132, :] *= 0.35
    h[256:260, :] *= 0.35
    h[384:388, :] *= 0.35
    nor = make_normal_from_height(h, strength=2.4)
    save_jpg_base(nor, "sp_timber_nor.jpg", quality=86)
    print("[tex] timber done")


def gen_metals():
    """Galvanized steel and RAL 7016 anthracite powder-coated metal maps (256x256)."""
    S = 256
    rng = np.random.default_rng(5591)
    # Galvanized steel (zinc spangle pattern)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    sp = 0.5 + 0.25 * np.sin(xx * 0.21 + yy * 0.17) * np.cos(xx * 0.13 - yy * 0.29)
    sp += 0.08 * rng.normal(0, 1, (S, S))
    sp = np.clip(sp, 0, 1)
    galv = np.zeros((S, S, 3), dtype=np.float32)
    galv[:, :, 0] = 174 + 24 * sp
    galv[:, :, 1] = 178 + 24 * sp
    galv[:, :, 2] = 182 + 24 * sp
    save_jpg_base(Image.fromarray(np.clip(galv, 0, 255).astype(np.uint8)), "sp_metal_galv_diff.jpg", quality=86)
    nor = make_normal_from_height(sp, strength=0.9)
    save_jpg_base(nor, "sp_metal_galv_nor.jpg", quality=82)

    # Anthracite RAL 7016 (matte powder-coated metal)
    n = rng.normal(0, 1, (S, S))
    anth = np.zeros((S, S, 3), dtype=np.float32)
    anth[:, :, 0] = 44 + 3.0 * n
    anth[:, :, 1] = 48 + 3.0 * n
    anth[:, :, 2] = 54 + 3.5 * n
    save_jpg_base(Image.fromarray(np.clip(anth, 0, 255).astype(np.uint8)), "sp_metal_anth_diff.jpg", quality=86)
    r_arr = np.clip(0.42 + 0.04 * n, 0.32, 0.56)
    save_jpg_base(Image.fromarray((np.stack([r_arr * 255] * 3, axis=-1)).astype(np.uint8)), "sp_metal_anth_rough.jpg", quality=82)
    print("[tex] metals done")


def _load_font(size, bold=True):
    cands = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf" if bold else "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text((x0 + (x1 - x0 - tw) * 0.5 - bb[0], y0 + (y1 - y0 - th) * 0.5 - bb[1]), text, fill=fill, font=font)


def gen_schaukasten_posters():
    """Crisp Stadtpark Baunatal & Bauna-Gruenkorridor roofed Schaukasten posters (baseline PNG)."""
    # Poster 1: Stadtpark Baunatal (512x384)
    W, H = 512, 384
    im = Image.new("RGB", (W, H), (238, 234, 220))
    dr = ImageDraw.Draw(im)
    # Woodland green header ribbon
    dr.rectangle([0, 0, W, 64], fill=(28, 86, 52))
    dr.rectangle([0, 64, W, 71], fill=(196, 162, 60))
    _draw_centered(dr, (12, 4, 360, 60), "Stadtpark Baunatal", _load_font(30, True), (248, 246, 238))
    dr.rounded_rectangle([374, 12, 496, 54], radius=6, fill=(236, 224, 188), outline=(40, 96, 58), width=2)
    _draw_centered(dr, (374, 12, 496, 54), "Baunatal", _load_font(17, True), (26, 78, 48))

    # Stylized park map panel
    mx0, my0, mx1, my1 = 16, 84, 308, 344
    dr.rectangle([mx0, my0, mx1, my1], fill=(214, 228, 198), outline=(52, 86, 58), width=3)
    # Green woodland patches
    for cx, cy, rx, ry, col in (
        (86, 150, 56, 34, (164, 198, 146)),
        (228, 146, 62, 36, (156, 194, 142)),
        (176, 258, 78, 42, (168, 202, 150)),
        (82, 288, 48, 30, (176, 206, 158)),
    ):
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    # Bauna creek ribbon
    creek = [(mx0 + 6, 294), (92, 274), (146, 286), (206, 264), (252, 246), (302, 228)]
    dr.line(creek, fill=(92, 152, 196), width=10)
    dr.line(creek, fill=(154, 198, 226), width=4)
    # Park gravel footpaths network
    paths = [
        [(36, 190), (98, 162), (168, 148), (236, 162), (286, 196)],
        [(98, 162), (122, 224), (166, 260), (224, 276), (282, 262)],
        [(168, 148), (186, 198), (166, 260)],
        [(58, 240), (122, 224)],
        [(236, 162), (224, 228), (224, 276)],
    ]
    for pts in paths:
        dr.line(pts, fill=(196, 184, 152), width=6)
    # Surrounding roads (warm grey)
    dr.line([(16, 336), (112, 330), (210, 332), (308, 344)], fill=(168, 166, 158), width=7)
    dr.line([(294, 88), (298, 162), (296, 244), (308, 340)], fill=(168, 166, 158), width=6)
    # Tree symbols
    for tx, ty in [(58, 136), (104, 122), (142, 132), (194, 126), (236, 124), (272, 146),
                   (76, 204), (134, 202), (192, 214), (254, 204), (110, 270), (164, 296), (244, 290)]:
        dr.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], fill=(56, 122, 58), outline=(32, 82, 40), width=1)
    # Standort (you are here) red marker + info icon
    dr.ellipse([170, 186, 188, 204], fill=(198, 36, 32), outline=(252, 252, 250), width=2)
    _draw_centered(dr, (96, 304, 210, 328), "Bauna Bachlauf", _load_font(13, True), (30, 86, 134))
    dr.text((mx0 + 8, my0 + 6), "N", fill=(24, 48, 28), font=_load_font(15, True))
    dr.line([(mx0 + 16, my0 + 26), (mx0 + 16, my0 + 12)], fill=(24, 48, 28), width=2)

    # Right info column
    rx0 = 322
    dr.rectangle([rx0, my0, W - 16, my1], fill=(248, 246, 238), outline=(52, 86, 58), width=2)
    dr.rectangle([rx0, my0, W - 16, my0 + 30], fill=(52, 102, 66))
    _draw_centered(dr, (rx0, my0, W - 16, my0 + 30), "Willkommen im Park", _load_font(14, True), (250, 248, 240))
    blocks = [
        ("Wassergebundene Wege", "Gepflegte Spazierwege entlang", "des Bauna-Gruenkorridors."),
        ("Natur & Erholung", "Schattenreiche Baumwiesen,", "Staudenbeete und Baenke."),
        ("OEffnungszeiten", "Taeglich 06:00 - 22:00 Uhr", "Frei zugaenglich"),
        ("Stadt Baunatal", "Gruenflaechen & Stadtpark", "Notruf: 112"),
    ]
    yy = my0 + 40
    for title, l1, l2 in blocks:
        dr.text((rx0 + 8, yy), title, fill=(28, 78, 46), font=_load_font(13, True))
        dr.text((rx0 + 8, yy + 18), l1, fill=(46, 54, 48), font=_load_font(11, False))
        dr.text((rx0 + 8, yy + 33), l2, fill=(46, 54, 48), font=_load_font(11, False))
        yy += 56
    # Small pictogram row
    dr.rectangle([rx0 + 8, my1 - 44, rx0 + 56, my1 - 8], fill=(220, 232, 212), outline=(44, 98, 58), width=1)
    _draw_centered(dr, (rx0 + 8, my1 - 44, rx0 + 56, my1 - 8), "PARK", _load_font(13, True), (28, 86, 48))
    dr.rectangle([rx0 + 64, my1 - 44, rx0 + 112, my1 - 8], fill=(220, 232, 212), outline=(44, 98, 58), width=1)
    _draw_centered(dr, (rx0 + 64, my1 - 44, rx0 + 112, my1 - 8), "RAD", _load_font(13, True), (28, 86, 48))
    dr.rectangle([rx0 + 120, my1 - 44, W - 24, my1 - 8], fill=(220, 232, 212), outline=(44, 98, 58), width=1)
    _draw_centered(dr, (rx0 + 120, my1 - 44, W - 24, my1 - 8), "NATUR", _load_font(13, True), (28, 86, 48))

    # Footer bar
    dr.rectangle([0, H - 24, W, H], fill=(28, 86, 52))
    _draw_centered(dr, (6, H - 24, W - 6, H - 1), "Stadtpark Baunatal  |  Gruenverbund Bauna  |  Infotafel", _load_font(12, True), (246, 248, 240))
    save_png_base(im, "sp_schaukasten_stadtpark.png")

    # Poster 2: Bauna-Gruenkorridor & Parkstadion (512x384)
    im2 = Image.new("RGB", (W, H), (234, 236, 224))
    dr = ImageDraw.Draw(im2)
    dr.rectangle([0, 0, W, 64], fill=(34, 78, 92))
    dr.rectangle([0, 64, W, 71], fill=(178, 166, 88))
    _draw_centered(dr, (12, 4, W - 12, 60), "Bauna-Gruenkorridor & Parkstadion", _load_font(26, True), (246, 248, 244))
    # Map
    dr.rectangle([16, 84, 308, 344], fill=(212, 228, 214), outline=(46, 82, 92), width=3)
    for cx, cy, rx, ry in ((96, 164, 58, 36), (220, 170, 66, 42), (146, 270, 64, 34)):
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(164, 200, 156))
    creek2 = [(20, 180), (82, 172), (142, 190), (204, 178), (262, 204), (302, 228)]
    dr.line(creek2, fill=(78, 144, 192), width=12)
    dr.line(creek2, fill=(144, 196, 228), width=4)
    for pts in [
        [(40, 148), (112, 140), (182, 150), (256, 164), (292, 190)],
        [(112, 140), (132, 212), (174, 258), (244, 282)],
        [(182, 150), (174, 258)],
        [(64, 256), (132, 212)],
    ]:
        dr.line(pts, fill=(194, 186, 158), width=6)
    for tx, ty in [(62, 128), (126, 118), (196, 128), (258, 134), (94, 214), (212, 224), (188, 302), (264, 294)]:
        dr.ellipse([tx - 7, ty - 7, tx + 7, ty + 7], fill=(52, 118, 62), outline=(28, 78, 42), width=1)
    dr.ellipse([174, 174, 192, 192], fill=(196, 36, 32), outline=(252, 252, 250), width=2)
    # Right panel
    dr.rectangle([322, 84, W - 16, 344], fill=(246, 246, 240), outline=(46, 82, 92), width=2)
    dr.rectangle([322, 84, W - 16, 114], fill=(44, 92, 108))
    _draw_centered(dr, (322, 84, W - 16, 114), "Civic Green Belt", _load_font(14, True), (248, 250, 248))
    blocks2 = [
        ("Bauna Talweg", "Uferbegleitender Spazierweg", "mit Holzstegen und Sitzplaetzen."),
        ("Parkstadion & Wiesen", "Offene Liegewiesen am", "westlichen Gruenring."),
        ("Barrierefreiheit", "Flache Hauptwege, Poller-", "leuchten und Infotafeln."),
        ("Kontakt", "Stadt Baunatal", "www.baunatal.de"),
    ]
    yy = 124
    for title, l1, l2 in blocks2:
        dr.text((330, yy), title, fill=(30, 78, 92), font=_load_font(13, True))
        dr.text((330, yy + 18), l1, fill=(46, 54, 50), font=_load_font(11, False))
        dr.text((330, yy + 33), l2, fill=(46, 54, 50), font=_load_font(11, False))
        yy += 54
    dr.rectangle([0, H - 24, W, H], fill=(34, 78, 92))
    _draw_centered(dr, (6, H - 24, W - 6, H - 1), "Bauna-Gruenkorridor  |  Parkstadion  |  Stadt Baunatal", _load_font(12, True), (246, 248, 244))
    save_png_base(im2, "sp_schaukasten_bauna.png")
    print("[tex] Schaukasten posters done")


def gen_perennial_mask():
    """Alpha-MASK ornamental German perennial garden bed card (512x512 RGBA)."""
    S = 512
    rng = random.Random(20261216)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # 1. Dense green/sage basal foliage clumps (many small pointed leaves across lower/mid area)
    for _ in range(760):
        cx = S * 0.5 + rng.gauss(0, S * 0.21)
        cy = S * 0.68 + rng.gauss(0, S * 0.17)
        if abs(cx - S * 0.5) > S * 0.44 or cy < S * 0.22 or cy > S * 0.96:
            continue
        ang = rng.uniform(-math.pi, math.pi)
        L = rng.uniform(24, 56)
        w = L * rng.uniform(0.24, 0.42)
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca
        depth = rng.random()
        g = int(82 + depth * 68 + rng.randint(-14, 14))
        r = int(g * rng.uniform(0.50, 0.72))
        b = int(g * rng.uniform(0.30, 0.46))
        col = (max(18, min(210, r)), max(34, min(224, g)), max(14, min(135, b)), 255)
        pts = [
            (cx - ca * L * 0.5, cy - sa * L * 0.5),
            (cx - ca * L * 0.1 + px * w, cy - sa * L * 0.1 + py * w),
            (cx + ca * L * 0.55, cy + sa * L * 0.55),
            (cx - ca * L * 0.1 - px * w, cy - sa * L * 0.1 - py * w),
        ]
        dr.polygon(pts, fill=col)

    # 2. Ornamental grass / sedge blades rising upward
    for _ in range(120):
        x0 = S * 0.5 + rng.gauss(0, S * 0.20)
        y0 = S * 0.86 + rng.uniform(-30, 25)
        h = rng.uniform(110, 240)
        bend = rng.uniform(-48, 48)
        xb = x0 + bend
        yb = max(24, y0 - h)
        col = (rng.randint(78, 126), rng.randint(126, 174), rng.randint(48, 82), 255)
        dr.line([(x0, y0), ((x0 + xb) * 0.5 + bend * 0.2, (y0 + yb) * 0.5), (xb, yb)], fill=col, width=rng.randint(2, 4))

    # 3. Lavender spikes (purple-violet vertical flower spikes)
    for _ in range(46):
        x0 = S * 0.5 + rng.gauss(0, S * 0.19)
        y0 = S * 0.78 + rng.uniform(-22, 18)
        h = rng.uniform(95, 185)
        lean = rng.uniform(-18, 18)
        x1 = x0 + lean
        y1 = max(26, y0 - h)
        dr.line([(x0, y0), (x1, y1)], fill=(72, 108, 62, 255), width=2)
        # Lavender florets along upper 60% of spike
        n_fl = rng.randint(9, 15)
        for k in range(n_fl):
            t = 0.35 + 0.65 * k / max(1, n_fl - 1)
            fx = x0 + (x1 - x0) * t + rng.uniform(-4, 4)
            fy = y0 + (y1 - y0) * t + rng.uniform(-4, 4)
            r = rng.uniform(4.5, 7.5)
            c_purp = rng.choice([(124, 86, 174), (144, 98, 192), (108, 72, 158), (162, 118, 204), (132, 92, 182)])
            dr.ellipse([fx - r, fy - r * 1.25, fx + r, fy + r * 1.25], fill=(*c_purp, 255))

    # 4. Pink Echinacea / Rudbeckia & yellow & cream-white perennial blooms
    for _ in range(34):
        cx = S * 0.5 + rng.gauss(0, S * 0.20)
        cy = S * 0.46 + rng.gauss(0, S * 0.13)
        if abs(cx - S * 0.5) > S * 0.42 or cy < S * 0.14 or cy > S * 0.74:
            continue
        R = rng.uniform(12, 21)
        kind = rng.choice(("pink", "yellow", "cream", "white", "pink", "yellow"))
        if kind == "pink":
            petal = rng.choice([(206, 86, 128), (218, 102, 146), (192, 70, 114), (224, 120, 162)])
            ctr_c = (174, 106, 40)
        elif kind == "yellow":
            petal = rng.choice([(228, 188, 44), (236, 202, 62), (214, 168, 34)])
            ctr_c = (108, 68, 26)
        elif kind == "cream":
            petal = (242, 232, 196)
            ctr_c = (206, 154, 42)
        else:
            petal = (242, 242, 234)
            ctr_c = (222, 178, 48)
        n_pet = rng.randint(9, 14)
        for k in range(n_pet):
            ang = k * (math.tau / n_pet) + rng.uniform(-0.12, 0.12)
            pl = R * rng.uniform(0.85, 1.12)
            pw = R * rng.uniform(0.24, 0.34)
            ca, sa = math.cos(ang), math.sin(ang)
            px, py = -sa, ca
            p_pts = [
                (cx + ca * (R * 0.22), cy + sa * (R * 0.22)),
                (cx + ca * (pl * 0.62) + px * pw, cy + sa * (pl * 0.62) + py * pw),
                (cx + ca * pl, cy + sa * pl),
                (cx + ca * (pl * 0.62) - px * pw, cy + sa * (pl * 0.62) - py * pw),
            ]
            dr.polygon(p_pts, fill=(*petal, 255))
        # Center disk
        rc = R * 0.34
        dr.ellipse([cx - rc, cy - rc * 0.8, cx + rc, cy + rc * 0.8], fill=(*ctr_c, 255))
        dr.ellipse([cx - rc * 0.5, cy - rc * 0.4, cx + rc * 0.5, cy + rc * 0.4], fill=(min(255, ctr_c[0] + 32), min(255, ctr_c[1] + 24), min(255, ctr_c[2] + 12), 255))

    # 5. Subtle dark foliage roots at base to ground the bed visually
    for _ in range(160):
        cx = S * 0.5 + rng.gauss(0, S * 0.24)
        cy = S * 0.86 + rng.gauss(0, S * 0.08)
        R = rng.uniform(14, 30)
        col = (rng.randint(46, 76), rng.randint(74, 108), rng.randint(32, 52), 255)
        dr.ellipse([cx - R, cy - R * 0.7, cx + R, cy + R * 0.7], fill=col)

    # Slight alpha cleanup: zero-out outer 3px border
    arr = np.array(im)
    arr[0:3, :, 3] = 0
    arr[-3:, :, 3] = 0
    arr[:, 0:3, 3] = 0
    arr[:, -3:, 3] = 0
    save_png_base(Image.fromarray(arr, mode="RGBA"), "sp_perennial_mask.png")
    print("[tex] perennial mask done")


def gen_reed_mask():
    """Alpha-MASK lakeside/Bauna creek reed & sedge strip card (512x512 RGBA)."""
    S = 512
    rng = random.Random(20261217)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # Plenty of tall slender wetland reed & sedge blades rising from lower base
    for _ in range(240):
        x0 = S * 0.5 + rng.gauss(0, S * 0.22)
        y0 = S * 0.96 + rng.uniform(-28, 2)
        h = rng.uniform(120, 390)
        lean = rng.uniform(-55, 55)
        xm = x0 + lean * 0.45 + rng.uniform(-12, 12)
        ym = y0 - h * 0.52
        x1 = x0 + lean
        y1 = max(16, y0 - h)
        cat = rng.random()
        if cat < 0.24:
            col = (rng.randint(152, 184), rng.randint(148, 176), rng.randint(76, 106), 255)  # golden dry reed
        elif cat < 0.62:
            col = (rng.randint(74, 108), rng.randint(126, 162), rng.randint(48, 74), 255)   # lush olive-green reed
        else:
            col = (rng.randint(94, 128), rng.randint(146, 182), rng.randint(58, 86), 255)   # fresh sedge
        w = rng.randint(3, 6)
        dr.line([(x0, y0), (xm, ym), (x1, y1)], fill=col, width=w)

    # Cattails (brown seed heads on upper stalks)
    for _ in range(34):
        x0 = S * 0.5 + rng.gauss(0, S * 0.20)
        y0 = S * 0.95
        h = rng.uniform(150, 360)
        lean = rng.uniform(-38, 38)
        x1 = x0 + lean
        y1 = max(26, y0 - h)
        dr.line([(x0, y0), (x1, y1)], fill=(86, 124, 64, 255), width=3)
        # Cattail head near top
        hs = rng.uniform(22, 38)
        tx = x0 + (x1 - x0) * 0.86
        ty = y0 + (y1 - y0) * 0.86
        col_h = rng.choice([(98, 64, 34), (112, 76, 42), (84, 54, 28)])
        dr.ellipse([tx - 5.5, ty - hs * 0.5, tx + 5.5, ty + hs * 0.5], fill=(*col_h, 255))
        dr.line([(tx, ty - hs * 0.5), (x1, y1)], fill=(102, 136, 72, 255), width=2)

    # Basal dense reed/sedge tufts along bottom
    for _ in range(150):
        x0 = S * 0.5 + rng.gauss(0, S * 0.23)
        y0 = S * 0.94 + rng.uniform(-18, 6)
        h = rng.uniform(45, 125)
        lean = rng.uniform(-36, 36)
        col = (rng.randint(58, 94), rng.randint(104, 142), rng.randint(38, 64), 255)
        dr.line([(x0, y0), (x0 + lean * 0.4, y0 - h * 0.55), (x0 + lean, y0 - h)], fill=col, width=rng.randint(3, 5))

    arr = np.array(im)
    arr[0:3, :, 3] = 0
    arr[-3:, :, 3] = 0
    arr[:, 0:3, 3] = 0
    arr[:, -3:, 3] = 0
    save_png_base(Image.fromarray(arr, mode="RGBA"), "sp_reed_mask.png")
    print("[tex] reed mask done")


def gen_shrub_mask():
    """Alpha-MASK native understory shrub/fern clump card (384x384 RGBA)."""
    S = 384
    rng = random.Random(20261218)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # Organic woody twigs
    for _ in range(14):
        x0 = S * 0.5 + rng.uniform(-40, 40)
        y0 = S * 0.92
        ang = rng.uniform(-1.1, 1.1)
        ln = rng.uniform(110, 250)
        x1 = x0 + math.sin(ang) * ln
        y1 = y0 - math.cos(ang) * ln
        dr.line([(x0, y0), (x1, y1)], fill=(62, 48, 32, 255), width=rng.randint(3, 6))
    # Dense layers of native green park shrub leaves
    for i in range(460):
        cx = S * 0.5 + rng.gauss(0, S * 0.20)
        cy = S * 0.56 + rng.gauss(0, S * 0.17)
        if abs(cx - S * 0.5) > S * 0.46 or cy < S * 0.10 or cy > S * 0.94:
            continue
        ang = rng.uniform(0, math.tau)
        L = rng.uniform(22, 46)
        w = L * rng.uniform(0.34, 0.52)
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca
        depth = rng.random()
        g = int(74 + depth * 62 + rng.randint(-14, 14))
        r = int(g * rng.uniform(0.52, 0.70))
        b = int(g * rng.uniform(0.28, 0.42))
        col = (max(16, min(210, r)), max(28, min(224, g)), max(12, min(130, b)), 255)
        pts = [
            (cx - ca * L * 0.5, cy - sa * L * 0.5),
            (cx - ca * L * 0.1 + px * w, cy - sa * L * 0.1 + py * w),
            (cx + ca * L * 0.55, cy + sa * L * 0.55),
            (cx - ca * L * 0.1 - px * w, cy - sa * L * 0.1 - py * w),
        ]
        dr.polygon(pts, fill=col)
    arr = np.array(im)
    arr[0:3, :, 3] = 0
    arr[-3:, :, 3] = 0
    arr[:, 0:3, 3] = 0
    arr[:, -3:, 3] = 0
    save_png_base(Image.fromarray(arr, mode="RGBA"), "sp_shrub_mask.png")
    print("[tex] shrub mask done")


def main():
    gen_gravel()
    gen_granite()
    gen_timber()
    gen_metals()
    gen_schaukasten_posters()
    gen_perennial_mask()
    gen_reed_mask()
    gen_shrub_mask()
    print("[tex] All mz_stadtpark_green textures generated in:", TEX_DIR)


if __name__ == "__main__":
    main()
