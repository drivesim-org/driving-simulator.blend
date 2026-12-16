#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
furniture_de.py -- Museum-grade German Street Furniture & Urban Props Library for mapkit.

Provides 8 parametric, auto-grounded (z = 0 local base -> 0 levitation when placed
at fsb_y) procedural builders seamlessly integrated with mapkit (MapScene, MaterialBank,
MeshAccumulator, FSBSurfaceSampler, Poly Haven PBR maps in pbr_lib/):

  - add_baunatal_bus_shelter(scene, pos_xz, yaw, ...)
  - add_nvv_stop_pylon(scene, pos_xz, yaw, ...)
  - add_deutsche_post_box(scene, pos_xz, yaw, ...)
  - add_glass_recycling_bank(scene, pos_xz, yaw, ...)
  - add_german_park_bench(scene, pos_xz, yaw, ...)
  - add_hex_concrete_planter(scene, pos_xz, yaw, ...)
  - add_stvo_bollard(scene, pos_xz, yaw, ..., style="drop_post"|"urban_bollard")
  - add_parking_meter_de(scene, pos_xz, yaw, ...)

Coordinate contract:
  Every builder constructs its geometry in a local right-handed frame where:
    +X = item length / right
    +Y = item front (street-facing side)
    +Z = up, with z = 0.0 exactly at the ground mounting plane (no vertices below 0).
  Placement uses mapkit Blender Z-up convention (yaw degrees around +Z; yaw=0 has
  the item front facing +Y / North in world XZ where South is +Z).
  When placed with base_y = fsb_y (or auto-sampled via scene.fsb.hgt_at), the prop
  anchor is recorded with min_ground_y = bottom_y = base_y -> exact 0.0 m levitation.

All procedural textures are strictly baseline SOF0 JPEG or PNG (0 progressive SOF2,
0 WebP, 0 Cyrillic, 0 Draco). Importing this module attaches the 8 methods onto
MapScene automatically (new method names only; verify.py and demo_verify_mapkit.py
are not modified).

Strictly 0 Cyrillic anywhere in this module.
"""

import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .core import (
    MAPKIT_DIR,
    MaterialBank,
    MapScene,
    MeshAccumulator,
    TEX_CACHE_DIR,
    _draw_centered,
    _load_font,
    _save_baseline_jpeg,
    _save_baseline_png,
)

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)


# ==============================================================================
# Material definitions (solid + procedural textured)
# ==============================================================================

SOLID_MATS = {
    "FurnDE_BurgundySteel": ((0.235, 0.042, 0.052), 0.36, 0.42, 0.42),
    "FurnDE_AnthraciteSteel": ((0.068, 0.075, 0.088), 0.36, 0.48, 0.42),
    "FurnDE_RoofSoffitLight": ((0.76, 0.78, 0.80), 0.42, 0.34, 0.40),
    "FurnDE_PostYellow": ((0.92, 0.62, 0.025), 0.32, 0.14, 0.45),
    "FurnDE_GlassWhite": ((0.82, 0.84, 0.80), 0.38, 0.16, 0.38),
    "FurnDE_GlassBrown": ((0.28, 0.115, 0.032), 0.38, 0.16, 0.38),
    "FurnDE_GlassGreen": ((0.032, 0.195, 0.075), 0.38, 0.16, 0.38),
    "FurnDE_RubberBlack": ((0.026, 0.028, 0.032), 0.86, 0.0, 0.12),
    "FurnDE_ParkBlue": ((0.022, 0.145, 0.46), 0.34, 0.28, 0.45),
    "FurnDE_WhiteReflective": ((0.90, 0.90, 0.87), 0.30, 0.06, 0.45),
    "FurnDE_RedReflective": ((0.78, 0.032, 0.022), 0.26, 0.06, 0.50),
    "FurnDE_Soil": ((0.082, 0.052, 0.030), 0.95, 0.0, 0.10),
}

# mat_name -> (texture_path, roughness, metallic, spec, double_sided, mode)
# mode: "opaque" | "mask" | "blend"
_TEX_MAT_DEFS = {}
FURN_GLASS_MAT = "BusShelterGlassDE"


def _font(size, bold=True):
    return _load_font(int(size), bold=bold)


def _rounded(dr, box, radius, fill=None, outline=None, width=1):
    dr.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


# ==============================================================================
# Procedural texture generators (all baseline SOF0 JPEG / PNG)
# ==============================================================================

def _ensure_timber_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_timber.jpg")
    if os.path.exists(p):
        return p
    W = H = 256
    yy = np.linspace(0.0, 1.0, H)[:, None]
    xx = np.linspace(0.0, 1.0, W)[None, :]
    grain = 0.5 + 0.5 * np.sin(yy * 38.0 + 1.9 * np.sin(xx * 6.0 + yy * 9.0))
    ring = 0.5 + 0.5 * np.sin(yy * 13.0 + 0.8 * np.sin(xx * 3.5))
    light = 0.82 + 0.17 * grain + 0.07 * ring
    rng = np.random.default_rng(2401)
    r = np.clip(198.0 * light + rng.normal(0.0, 3.0, (H, W)), 95, 255)
    g = np.clip(134.0 * light + rng.normal(0.0, 2.4, (H, W)), 55, 210)
    b = np.clip(72.0 * light + rng.normal(0.0, 1.8, (H, W)), 25, 150)
    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    im = Image.fromarray(arr, mode="RGB")
    dr = ImageDraw.Draw(im)
    # Subtle dark wood streaks and knots
    for yk, xk in ((64, 190), (182, 70)):
        dr.ellipse([xk - 14, yk - 6, xk + 14, yk + 6], outline=(104, 64, 30), width=2)
    for _ in range(18):
        y0 = int(rng.integers(0, H))
        x0 = int(rng.integers(0, W - 40))
        ln = int(rng.integers(20, 90))
        dr.line([(x0, y0), (min(W - 1, x0 + ln), y0 + int(rng.integers(-2, 3)))], fill=(132, 84, 42), width=1)
    return _save_baseline_jpeg(im, p, quality=86)


def _ensure_nvv_vitrine_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_nvv_vitrine_sign.png")
    if os.path.exists(p):
        return p
    W, H = 384, 512
    im = Image.new("RGB", (W, H), (246, 246, 242))
    dr = ImageDraw.Draw(im)
    # NVV blue header
    dr.rectangle([0, 0, W, 60], fill=(14, 68, 152))
    _draw_centered(dr, (14, 2, 270, 58), "NVV Baunatal", _font(28), (252, 252, 250))
    _rounded(dr, [292, 10, 372, 50], 6, fill=(240, 196, 28))
    _draw_centered(dr, (292, 10, 372, 50), "NVV", _font(22), (20, 74, 154))
    # Subtitle band
    dr.rectangle([0, 60, W, 88], fill=(216, 229, 246))
    _draw_centered(dr, (8, 62, W - 8, 86), "Baunatal  |  Kirchbaunaer Strasse", _font(17), (16, 54, 118))
    # Map panel
    mx0, my0, mx1, my1 = 8, 94, W - 8, 300
    dr.rectangle([mx0, my0, mx1, my1], fill=(226, 234, 218), outline=(70, 96, 124), width=2)
    # Stylized green parks / water
    dr.ellipse([36, 122, 132, 210], fill=(186, 212, 164))
    dr.ellipse([242, 204, 344, 282], fill=(186, 212, 164))
    dr.line([(40, 282), (160, 236), (280, 250), (360, 196)], fill=(148, 190, 214), width=8)
    # Road network
    for pts in [
        [(20, 168), (140, 162), (250, 178), (364, 160)],
        [(68, 104), (96, 172), (128, 292)],
        [(204, 100), (198, 186), (238, 292)],
        [(298, 104), (278, 190), (308, 292)],
    ]:
        dr.line(pts, fill=(176, 180, 184), width=7)
        dr.line(pts, fill=(238, 238, 234), width=3)
    # NVV transit lines + stops
    routes = [
        ([(22, 150), (110, 158), (196, 174), (286, 170), (362, 156)], (190, 34, 32)),
        ([(30, 220), (128, 192), (212, 204), (284, 188), (356, 214)], (22, 88, 176)),
        ([(88, 104), (96, 170), (146, 214), (238, 246), (330, 272)], (26, 134, 58)),
        ([(278, 108), (256, 168), (214, 204), (188, 276)], (226, 160, 20)),
    ]
    for pts, col in routes:
        dr.line(pts, fill=col, width=5)
        for px, py in pts:
            dr.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(252, 252, 250), outline=col, width=3)
    # Stop highlight badge
    _rounded(dr, [148, 158, 296, 190], 6, fill=(186, 24, 24), outline=(252, 252, 250), width=2)
    _draw_centered(dr, (148, 158, 296, 190), "Kirchbaunaer Str.", _font(15), (254, 254, 250))
    dr.text((32, 110), "Parkstadion", fill=(40, 52, 42), font=_font(13))
    dr.text((300, 108), "ZOB", fill=(40, 52, 42), font=_font(14))
    dr.text((250, 268), "Stadtmitte", fill=(40, 52, 42), font=_font(13))
    # Timetable panel
    tx0, ty0, tx1, ty1 = 8, 306, W - 8, 478
    dr.rectangle([tx0, ty0, tx1, ty1], fill=(250, 250, 248), outline=(70, 96, 124), width=2)
    dr.rectangle([tx0, ty0, tx1, ty0 + 24], fill=(14, 68, 152))
    dr.text((tx0 + 8, ty0 + 4), "Linie", fill=(252, 252, 250), font=_font(14))
    dr.text((tx0 + 68, ty0 + 4), "Abfahrten Mo-Fr", fill=(252, 252, 250), font=_font(14))
    rows = [
        ("52", "05:42  06:14  06:46  07:18", (22, 90, 178)),
        ("54", "05:55  06:28  07:02  07:35", (186, 32, 30)),
        ("62", "06:10  06:52  07:34  08:16", (24, 128, 56)),
        ("402", "06:25  07:05  07:45  08:25", (196, 134, 14)),
        ("52", "07:50  08:22  08:54  09:26", (22, 90, 178)),
        ("54", "08:08  08:40  09:12  09:44", (186, 32, 30)),
    ]
    for i, (ln, times, col) in enumerate(rows):
        y = ty0 + 28 + i * 24
        if i % 2 == 1:
            dr.rectangle([tx0 + 2, y - 1, tx1 - 2, y + 21], fill=(234, 240, 248))
        _rounded(dr, [tx0 + 8, y + 1, tx0 + 52, y + 20], 4, fill=col)
        _draw_centered(dr, (tx0 + 8, y + 1, tx0 + 52, y + 20), ln, _font(13), (254, 254, 250))
        dr.text((tx0 + 66, y + 2), times, fill=(28, 34, 44), font=_font(14))
    # Footer
    dr.rectangle([0, 484, W, H], fill=(14, 68, 152))
    _draw_centered(dr, (6, 486, W - 6, H - 2), "NVV  |  Haltestelle Baunatal  |  Fahrplan", _font(14), (246, 248, 250))
    return _save_baseline_png(im, p)


def _ensure_nvv_timetable_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_nvv_timetable_sign.png")
    if os.path.exists(p):
        return p
    W, H = 256, 384
    im = Image.new("RGB", (W, H), (248, 248, 245))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 42], fill=(14, 68, 152))
    dr.text((10, 8), "NVV Fahrplan", fill=(252, 252, 250), font=_font(20))
    # Mini H sign in header
    dr.ellipse([214, 5, 248, 39], fill=(20, 126, 52))
    dr.ellipse([220, 11, 242, 33], fill=(248, 204, 24))
    _draw_centered(dr, (220, 10, 242, 34), "H", _font(17), (18, 112, 46))
    dr.text((12, 48), "Baunatal Kirchbaunaer Str.", fill=(22, 30, 42), font=_font(15))
    # Line badges
    for i, (ln, col) in enumerate([("52", (22, 90, 178)), ("54", (186, 32, 30)), ("62", (24, 128, 56)), ("402", (196, 134, 14))]):
        x0 = 12 + i * 58
        _rounded(dr, [x0, 72, x0 + 50, 98], 5, fill=col)
        _draw_centered(dr, (x0, 72, x0 + 50, 98), ln, _font(16), (254, 254, 250))
    # Departure table
    dr.rectangle([10, 106, W - 10, 134], fill=(216, 229, 246))
    dr.text((18, 111), "Stunde", fill=(16, 54, 118), font=_font(15))
    dr.text((86, 111), "Abfahrt", fill=(16, 54, 118), font=_font(15))
    lines = [
        ("05", "12  42"), ("06", "08  24  41  56"), ("07", "12  28  44  58"),
        ("08", "14  29  44"), ("09", "02  18  34  52"), ("10", "08  24  40  56"),
        ("11", "12  28  44"), ("12", "04  20  36  52"), ("13", "08  24  40  56"),
        ("14", "12  28  46"), ("15", "04  22  40  54"), ("16", "10  26  42  58"),
        ("17", "12  28  44"), ("18", "06  24  42"),
    ]
    for i, (hh, mm) in enumerate(lines):
        y = 140 + i * 15
        if i % 2 == 1:
            dr.rectangle([10, y - 1, W - 10, y + 13], fill=(236, 242, 248))
        dr.text((18, y), hh, fill=(22, 30, 42), font=_font(12))
        dr.text((62, y), mm, fill=(22, 30, 42), font=_font(12))
    dr.rectangle([0, H - 26, W, H], fill=(14, 68, 152))
    _draw_centered(dr, (4, H - 24, W - 4, H - 2), "NVV  |  Stand Dez 2026", _font(12), (246, 248, 250))
    return _save_baseline_png(im, p)


def _ensure_nvv_sub_sign_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_nvv_sub_sign.png")
    if os.path.exists(p):
        return p
    W, H = 256, 72
    im = Image.new("RGB", (W, H), (246, 246, 242))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, W - 3, H - 3], outline=(18, 72, 152), width=4)
    dr.ellipse([10, 12, 58, 60], fill=(20, 126, 52))
    dr.ellipse([18, 20, 50, 52], fill=(248, 204, 24))
    _draw_centered(dr, (18, 18, 50, 54), "H", _font(24), (18, 112, 46))
    dr.text((68, 18), "52  54  62", fill=(14, 68, 152), font=_font(26))
    dr.text((184, 22), "NVV", fill=(186, 28, 28), font=_font(20))
    return _save_baseline_png(im, p)


def _ensure_nvv_stripe_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_nvv_stripe_sign.png")
    if os.path.exists(p):
        return p
    W, H = 256, 64
    im = Image.new("RGB", (W, H), (244, 244, 240))
    dr = ImageDraw.Draw(im)
    # Seamless red/white NVV safety stripe tile
    dr.rectangle([0, 0, W, 9], fill=(188, 24, 24))
    dr.rectangle([0, H - 9, W, H], fill=(188, 24, 24))
    # Red accent blocks at tile edges (wraps seamlessly)
    dr.rectangle([0, 14, 26, H - 14], fill=(188, 24, 24))
    dr.rectangle([W - 26, 14, W, H - 14], fill=(188, 24, 24))
    _draw_centered(dr, (36, 10, 214, 54), "NVV", _font(34), (188, 24, 24))
    dr.text((154, 16), "Baunatal", fill=(18, 72, 152), font=_font(14))
    return _save_baseline_png(im, p)


def _ensure_h_sign_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_h_pylon_sign.png")
    if os.path.exists(p):
        return p
    W = H = 256
    im = Image.new("RGB", (W, H), (42, 45, 50))
    dr = ImageDraw.Draw(im)
    cx = cy = 128
    # Outer white/light rim, green ring, yellow center, green bold H (German StVO 224)
    dr.ellipse([cx - 125, cy - 125, cx + 125, cy + 125], fill=(244, 244, 238))
    dr.ellipse([cx - 118, cy - 118, cx + 118, cy + 118], fill=(20, 126, 52))
    dr.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill=(248, 202, 22))
    _draw_centered(dr, (cx - 82, cy - 80, cx + 82, cy + 82), "H", _font(132), (18, 114, 46))
    return _save_baseline_png(im, p)


def _ensure_post_horn_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_v2_post_horn_sign.png")
    if os.path.exists(p):
        return p
    W = H = 256
    im = Image.new("RGB", (W, H), (246, 190, 14))
    dr = ImageDraw.Draw(im)
    _rounded(dr, [5, 5, W - 6, H - 6], 10, outline=(204, 150, 6), width=4)
    dark = (18, 20, 24)
    # Authentic Deutsche Post Posthorn emblem: circular coil + wide flared bell + mouthpiece + tassels
    dr.arc([60, 34, 182, 156], start=168, end=548, fill=dark, width=11)
    dr.arc([74, 48, 168, 142], start=185, end=520, fill=dark, width=8)
    # Flared bell cone on upper right
    dr.polygon([(156, 78), (216, 42), (234, 54), (224, 102), (176, 118)], fill=dark)
    dr.polygon([(164, 84), (208, 55), (216, 92), (180, 108)], fill=(246, 190, 14))
    # Lead pipe & mouthpiece
    dr.line([(82, 122), (48, 156), (26, 156)], fill=dark, width=9)
    dr.ellipse([12, 144, 34, 166], fill=dark)
    # Tassels
    for tx, ty, dx in ((122, 158, -12), (148, 150, 14), (136, 160, 0)):
        ex, ey = tx + dx, ty + 28
        dr.line([(tx, ty), (ex, ey)], fill=dark, width=5)
        dr.polygon([(ex - 6, ey - 1), (ex + 6, ey - 1), (ex + 4, ey + 14), (ex - 4, ey + 14)], fill=dark)
    _draw_centered(dr, (6, 192, W - 6, 222), "Deutsche Post", _font(25), (18, 20, 24))
    _draw_centered(dr, (10, 224, W - 10, 244), "BRIEFKASTEN", _font(13), (68, 42, 6))
    return _save_baseline_png(im, p)


def _ensure_post_leerung_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_v2_post_leerung_plate.png")
    if os.path.exists(p):
        return p
    W, H = 320, 128
    im = Image.new("RGB", (W, H), (248, 248, 244))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, W - 3, H - 3], outline=(26, 30, 36), width=4)
    dr.rectangle([6, 6, W - 7, 30], fill=(246, 190, 14))
    _draw_centered(dr, (8, 6, W - 8, 30), "LEERUNG / COLLECTION", _font(14), (18, 20, 24))
    # Weekday columns Mo-Sa with indicator dots (black workday, red Saturday/drop-off)
    days = [("Mo", True), ("Di", True), ("Mi", True), ("Do", True), ("Fr", True), ("Sa", False)]
    for i, (dname, wk) in enumerate(days):
        x0 = 12 + i * 49
        _rounded(dr, [x0, 38, x0 + 44, 96], 5, fill=(236, 238, 242), outline=(90, 96, 106), width=2)
        dr.text((x0 + 11, 42), dname, fill=(22, 26, 32), font=_font(14, bold=True))
        dot_col = (20, 22, 26) if wk else (196, 26, 26)
        dr.ellipse([x0 + 11, 65, x0 + 33, 87], fill=dot_col)
        if wk:
            dr.ellipse([x0 + 17, 71, x0 + 27, 81], fill=(248, 248, 244))
    dr.text((14, 102), "Mo-Fr 09:00 & 17:30  |  Sa 12:00", fill=(28, 32, 40), font=_font(12))
    return _save_baseline_png(im, p)


def _ensure_glass_bank_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_v2_glass_bank_labels.png")
    if os.path.exists(p):
        return p
    W, H = 768, 256
    im = Image.new("RGB", (W, H), (34, 38, 42))
    dr = ImageDraw.Draw(im)
    specs = [
        ("WEISSGLAS", (36, 84, 146), (238, 240, 238), (118, 128, 136)),
        ("BRAUNGLAS", (146, 76, 18), (112, 52, 14), (66, 28, 8)),
        ("GRUENGLAS", (20, 118, 50), (24, 128, 56), (10, 78, 34)),
    ]
    for i, (title, hdr_col, bot_col, bot_edge) in enumerate(specs):
        x0 = i * 256 + 4
        x1 = i * 256 + 252
        _rounded(dr, [x0, 4, x1, H - 5], 10, fill=(248, 248, 244), outline=(70, 76, 82), width=3)
        _rounded(dr, [x0 + 5, 9, x1 - 5, 56], 7, fill=hdr_col)
        _draw_centered(dr, (x0 + 2, 9, x1 - 2, 56), title, _font(26), (252, 252, 250))
        # Three crisp bottle silhouettes
        for bi, bx in enumerate((x0 + 58, x0 + 124, x0 + 190)):
            dr.rounded_rectangle([bx - 17, 96, bx + 17, 154], radius=7, fill=bot_col, outline=bot_edge, width=2)
            dr.rectangle([bx - 7, 76, bx + 7, 96], fill=bot_col, outline=bot_edge, width=2)
            dr.rectangle([bx - 8, 71, bx + 8, 78], fill=(228, 188, 44) if i == 1 else (194, 198, 204))
            dr.rectangle([bx - 10, 108, bx + 2, 142], fill=(242, 244, 242) if i != 0 else (252, 252, 250))
        _draw_centered(dr, (x0 + 4, 158, x1 - 4, 184), "ALTGLAS", _font(22), (20, 28, 38))
        _draw_centered(dr, (x0 + 4, 186, x1 - 4, 212), "Einwurfzeiten Mo-Sa", _font(15), (42, 50, 60))
        _draw_centered(dr, (x0 + 4, 212, x1 - 4, 240), "7-20 Uhr", _font(20), (168, 28, 22))
    return _save_baseline_png(im, p)


def _ensure_glass_manifest_tex():
    """Subtle horizontal safety manifestation dot/stripe band for translucent shelter glass."""
    p = os.path.join(TEX_CACHE_DIR, "furnde_v2_glass_manifest.png")
    if os.path.exists(p):
        return p
    W, H = 256, 64
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # Two crisp white frosted manifestation bands with clear gap
    dr.rectangle([0, 22, W, 27], fill=(242, 248, 252, 190))
    dr.rectangle([0, 38, W, 43], fill=(242, 248, 252, 190))
    # Frosted safety dot matrix between bands
    for x in range(10, W, 18):
        for y_c in (33,):
            dr.ellipse([x - 3, y_c - 3, x + 3, y_c + 3], fill=(244, 250, 254, 210))
    return _save_baseline_png(im, p)


def _ensure_shrub_card_tex():
    """512x512 RGBA alpha-cutout German urban planter foliage: boxwood sprays + ornamental grass + geranium blooms."""
    p = os.path.join(TEX_CACHE_DIR, "furnde_v2_planter_shrub_card.png")
    if os.path.exists(p):
        return p
    rng = random.Random(20261216)
    W = H = 512
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    # 1) Layered ornamental grass blades / boxwood leaf sprigs radiating upward from base
    # Start dark deep-green leaves in back layer, lighter fresh green in front
    n_grasses = 34
    for i in range(n_grasses):
        bx = W * 0.5 + rng.uniform(-145, 145)
        by = H - 28 - rng.uniform(0, 45)
        ang = math.radians(-90.0 + rng.uniform(-54, 54))
        length = rng.uniform(210, 395)
        curve = rng.uniform(-0.42, 0.42)
        w_base = rng.uniform(7, 13)
        pts_l, pts_r = [], []
        n_seg = 7
        cx, cy = bx, by
        cur_ang = ang
        for s in range(n_seg + 1):
            frac = s / float(n_seg)
            half_w = w_base * (1.0 - frac * 0.90)
            nx, ny = -math.sin(cur_ang), math.cos(cur_ang)
            tx, ty = cx + math.cos(cur_ang) * length * frac, cy + math.sin(cur_ang) * length * frac
            pts_l.append((tx + nx * half_w, ty + ny * half_w))
            pts_r.append((tx - nx * half_w, ty - ny * half_w))
            cur_ang += curve * 0.18
        poly = pts_l + list(reversed(pts_r))
        depth = i / float(n_grasses)
        g = int(66 + depth * 74 + rng.randint(-10, 14))
        r_c = int(g * rng.uniform(0.46, 0.64))
        b_c = int(g * rng.uniform(0.20, 0.34))
        col = (max(14, min(200, r_c)), max(32, min(220, g)), max(10, min(120, b_c)), 255)
        dr.polygon(poly, fill=col)
        # Central vein highlight
        if depth > 0.35:
            midl = [(0.5 * (pts_l[k][0] + pts_r[k][0]), 0.5 * (pts_l[k][1] + pts_r[k][1])) for k in range(n_seg + 1)]
            dr.line(midl, fill=(min(170, r_c + 24), min(210, g + 28), min(120, b_c + 14), 255), width=2)

    # 2) Dense rounded boxwood/privet leaf clusters in lower-mid mound
    for i in range(280):
        ang = rng.uniform(0, math.tau)
        rad = rng.triangular(0, 185, 92)
        cx = W * 0.5 + math.cos(ang) * rad * 1.08
        cy = H * 0.62 + math.sin(ang) * rad * 0.78
        if cy > H - 16 or cy < 70:
            continue
        leaf_ang = ang + rng.uniform(-1.1, 1.1)
        L = rng.uniform(22, 42)
        wid = L * rng.uniform(0.40, 0.56)
        ca, sa = math.cos(leaf_ang), math.sin(leaf_ang)
        px, py = -sa, ca
        pts = [
            (cx - ca * L * 0.5, cy - sa * L * 0.5),
            (cx - ca * L * 0.1 + px * wid, cy - sa * L * 0.1 + py * wid),
            (cx + ca * L * 0.55, cy + sa * L * 0.55),
            (cx - ca * L * 0.1 - px * wid, cy - sa * L * 0.1 - py * wid),
        ]
        depth = i / 280.0
        g = int(58 + depth * 72 + rng.randint(-12, 14))
        r_c = int(g * rng.uniform(0.50, 0.68))
        b_c = int(g * rng.uniform(0.22, 0.36))
        col = (max(14, min(200, r_c)), max(28, min(228, g)), max(10, min(130, b_c)), 255)
        dr.polygon(pts, fill=col)
        if depth > 0.45:
            dr.line([pts[0], pts[2]], fill=(min(210, r_c + 26), min(235, g + 30), min(150, b_c + 18), 255), width=1)

    # 3) Small seasonal geranium blooms (white, red, warm yellow) scattered on upper tips
    bloom_specs = [
        (52, (248, 248, 244), (228, 198, 58)),
        (34, (206, 34, 30), (244, 216, 68)),
        (14, (248, 210, 46), (186, 118, 12)),
    ]
    for count, pet_col, ctr_col in bloom_specs:
        for _ in range(count):
            ang = rng.uniform(-math.pi, 0.0)
            rad = rng.uniform(35, 165)
            fx = W * 0.5 + math.cos(ang) * rad * 1.05
            fy = H * 0.54 + math.sin(ang) * rad * 0.72
            if fy < 52 or fy > H - 60:
                continue
            r_fl = rng.uniform(8, 13)
            # 5-petal flower cluster
            for pk in range(5):
                pa = pk * math.tau / 5.0 + rng.uniform(-0.1, 0.1)
                px = fx + math.cos(pa) * r_fl * 0.65
                py = fy + math.sin(pa) * r_fl * 0.65
                dr.ellipse([px - r_fl * 0.55, py - r_fl * 0.55, px + r_fl * 0.55, py + r_fl * 0.55], fill=(*pet_col, 255))
            dr.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(*ctr_col, 255))

    return _save_baseline_png(im, p)


def _ensure_parkschein_p_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_parkschein_p_sign.png")
    if os.path.exists(p):
        return p
    W = H = 256
    im = Image.new("RGB", (W, H), (12, 58, 138))
    dr = ImageDraw.Draw(im)
    _rounded(dr, [6, 6, W - 7, H - 7], 18, fill=(13, 62, 148), outline=(250, 250, 248), width=8)
    _draw_centered(dr, (10, 8, W - 10, 184), "P", _font(156), (252, 252, 250))
    dr.rectangle([34, 178, W - 34, 183], fill=(250, 250, 248))
    _draw_centered(dr, (12, 186, W - 12, 232), "Parkschein", _font(28), (250, 250, 248))
    return _save_baseline_png(im, p)


def _ensure_parkschein_screen_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_parkschein_screen_sign.png")
    if os.path.exists(p):
        return p
    W, H = 256, 320
    im = Image.new("RGB", (W, H), (32, 36, 42))
    dr = ImageDraw.Draw(im)
    # LCD screen
    _rounded(dr, [14, 12, W - 14, 170], 6, fill=(10, 26, 28), outline=(84, 92, 100), width=4)
    _rounded(dr, [22, 20, W - 22, 162], 4, fill=(22, 48, 44))
    dr.text((34, 28), "PARKSchein", fill=(196, 236, 204), font=_font(23))
    dr.line([(30, 60), (W - 30, 60)], fill=(96, 150, 122), width=2)
    dr.text((34, 68), "Mo-Sa 09:00-20:00", fill=(170, 220, 186), font=_font(15))
    dr.text((34, 94), "30 min   0,50 EUR", fill=(212, 244, 214), font=_font(17))
    dr.text((34, 120), "1 h      1,00 EUR", fill=(186, 226, 198), font=_font(15))
    dr.text((34, 144), "Ticket waehlen", fill=(140, 196, 164), font=_font(13))
    # Lower panel: coin slot + instructions + keypad
    _rounded(dr, [12, 178, W - 12, H - 10], 6, fill=(44, 54, 68), outline=(90, 98, 108), width=3)
    dr.text((22, 188), "M\u00dcNZE", fill=(236, 238, 240), font=_font(15))
    # Coin slot graphic
    _rounded(dr, [34, 210, 104, 232], 4, fill=(196, 200, 206), outline=(118, 122, 128), width=2)
    _rounded(dr, [58, 213, 80, 229], 2, fill=(18, 20, 24))
    dr.text((22, 242), "SCHEIN", fill=(220, 224, 228), font=_font(14))
    _rounded(dr, [34, 262, 104, 282], 4, fill=(20, 24, 28), outline=(140, 146, 154), width=2)
    _rounded(dr, [22, 290, 108, 308], 4, fill=(168, 36, 32))
    _draw_centered(dr, (22, 290, 108, 308), "ABBRUCH", _font(12), (250, 250, 248))
    # Keypad on right
    labels = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["*", "0", "#"]]
    for r, row in enumerate(labels):
        for c, ch in enumerate(row):
            bx0 = 126 + c * 36
            by0 = 198 + r * 26
            _rounded(dr, [bx0, by0, bx0 + 30, by0 + 20], 3, fill=(108, 116, 126), outline=(22, 26, 30), width=2)
            _draw_centered(dr, (bx0, by0, bx0 + 30, by0 + 20), ch, _font(13), (246, 248, 250))
    return _save_baseline_png(im, p)


def _ensure_solar_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_solar_cells.jpg")
    if os.path.exists(p):
        return p
    W = H = 128
    im = Image.new("RGB", (W, H), (8, 12, 22))
    dr = ImageDraw.Draw(im)
    for r in range(4):
        for c in range(4):
            x0 = c * 32 + 2
            y0 = r * 32 + 2
            dr.rectangle([x0, y0, x0 + 27, y0 + 27], fill=(22, 36, 72))
            dr.rectangle([x0, y0, x0 + 27, y0 + 12], fill=(28, 46, 88))
            for k in (9, 18):
                dr.line([(x0 + k, y0), (x0 + k, y0 + 27)], fill=(118, 132, 158), width=1)
            dr.line([(x0, y0 + 14), (x0 + 27, y0 + 14)], fill=(118, 132, 158), width=1)
    return _save_baseline_jpeg(im, p, quality=86)


def _ensure_soil_tex():
    p = os.path.join(TEX_CACHE_DIR, "furnde_v2_planter_soil.jpg")
    if os.path.exists(p):
        return p
    rng = np.random.default_rng(20261217)
    W = H = 256
    base = np.full((H, W, 3), [58.0, 40.0, 26.0], dtype=np.float32)
    noise = rng.normal(0.0, 14.0, (H, W, 1))
    arr = np.clip(base + noise, 16, 118)
    # Scattered dark mulch chips / pale grit flecks
    for _ in range(260):
        y = int(rng.integers(2, H - 2))
        x = int(rng.integers(2, W - 2))
        c = int(rng.integers(32, 92))
        arr[y : y + 2, x : x + 3] = [c * 1.15, c * 0.85, c * 0.60]
    im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
    return _save_baseline_jpeg(im, p, quality=84)


def _ensure_all_furnde_textures():
    """Generate all procedural furniture textures once and populate _TEX_MAT_DEFS."""
    if _TEX_MAT_DEFS:
        return _TEX_MAT_DEFS
    _TEX_MAT_DEFS.update({
        "FurnDE_Timber": (_ensure_timber_tex(), 0.64, 0.0, 0.28, False, "opaque"),
        "FurnDE_NVV_Vitrine": (_ensure_nvv_vitrine_tex(), 0.20, 0.0, 0.42, False, "opaque"),
        "FurnDE_NVV_Timetable": (_ensure_nvv_timetable_tex(), 0.22, 0.0, 0.40, False, "opaque"),
        "FurnDE_NVV_SubSign": (_ensure_nvv_sub_sign_tex(), 0.26, 0.05, 0.40, False, "opaque"),
        "FurnDE_NVV_Stripe": (_ensure_nvv_stripe_tex(), 0.32, 0.0, 0.36, False, "opaque"),
        "FurnDE_HSign": (_ensure_h_sign_tex(), 0.30, 0.08, 0.42, False, "opaque"),
        "FurnDE_PostHorn": (_ensure_post_horn_tex(), 0.28, 0.08, 0.44, False, "opaque"),
        "FurnDE_PostLeerung": (_ensure_post_leerung_tex(), 0.24, 0.05, 0.44, False, "opaque"),
        "FurnDE_GlassLabel": (_ensure_glass_bank_tex(), 0.28, 0.04, 0.38, False, "opaque"),
        "FurnDE_GlassManifest": (_ensure_glass_manifest_tex(), 0.35, 0.0, 0.35, True, "blend"),
        "FurnDE_SoilTex": (_ensure_soil_tex(), 0.94, 0.0, 0.10, False, "opaque"),
        "FurnDE_PlanterShrub": (_ensure_shrub_card_tex(), 0.74, 0.0, 0.22, True, "mask"),
        "FurnDE_PSign": (_ensure_parkschein_p_tex(), 0.28, 0.06, 0.44, False, "opaque"),
        "FurnDE_ParkScreen": (_ensure_parkschein_screen_tex(), 0.16, 0.10, 0.46, False, "opaque"),
        "FurnDE_SolarPanel": (_ensure_solar_tex(), 0.14, 0.55, 0.55, False, "opaque"),
    })
    return _TEX_MAT_DEFS


def _build_bus_shelter_glass_mat():
    """Create crisp translucent cool sky-grey safety glass material (alphaMode=BLEND, doubleSided)."""
    import bpy

    name = FURN_GLASS_MAT
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "HASHED"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.68, 0.78, 0.85, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Metallic"].default_value = 0.0
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.48
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 0.28
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_furn_textured_mat(name, tex_path, roughness=0.35, metallic=0.0, spec=0.38,
                             double_sided=False, mode="opaque"):
    import bpy

    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    if mode == "mask":
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.45
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
    elif mode == "blend":
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path, check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if mode == "mask":
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.45
        nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
        nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    elif mode == "blend":
        # Use texture alpha for frosted manifest dots/bands while clear areas stay transparent
        bsdf.inputs["Alpha"].default_value = 0.82
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _bind_furniture_materials(scene):
    """Register solid & textured materials on scene.mat_bank (safe across factory resets)."""
    _ensure_all_furnde_textures()
    mb = getattr(scene, "mat_bank", None)
    if mb is None:
        return
    for name, (rgb, rough, metallic, spec) in SOLID_MATS.items():
        if hasattr(mb, "register_solid_mat"):
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metallic, spec=spec)
    # Register texture files in _proc_files for introspection / fallback
    if hasattr(mb, "_proc_files"):
        for name, info in _TEX_MAT_DEFS.items():
            mb._proc_files[name] = info[0]
    # Wrap MaterialBank.get once so our textured materials rebuild cleanly after
    # read_factory_settings(use_empty=True) in mapkit verify export.
    if not getattr(mb, "_furnde_wrapped", False):
        orig_get = mb.get

        def _furn_get(mat_name):
            import bpy
            if mat_name in bpy.data.materials:
                return bpy.data.materials[mat_name]
            if mat_name == FURN_GLASS_MAT:
                return _build_bus_shelter_glass_mat()
            if mat_name in _TEX_MAT_DEFS:
                info = _TEX_MAT_DEFS[mat_name]
                if len(info) >= 6:
                    path, rough, metal, spec, ds, mode = info[:6]
                else:
                    path, rough, metal, spec, ds = info[:5]
                    mode = "opaque"
                return _build_furn_textured_mat(mat_name, path, rough, metal, spec, ds, mode)
            return orig_get(mat_name)

        mb.get = _furn_get
        mb._furnde_wrapped = True


# ==============================================================================
# Low-level geometry helpers (robust outward normals & readable sign UVs)
# ==============================================================================

def _vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vscale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vcross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vnorm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if l < 1e-9:
        return (0.0, 0.0, 1.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def _vdist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


QUAD_UV = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


def _uv_rect(rect):
    u0, v0, u1, v1 = rect
    return ((u0, v0), (u1, v0), (u1, v1), (u0, v1))


class _ItemMesh:
    """Local item-space mesh builder with z=0 guaranteed at ground base."""

    def __init__(self, uv_meters=2.0):
        self.uv_m = float(uv_meters)
        self.faces = []  # list of (pts_tuple, mat_name, uvs_tuple, smooth)
        self.min_z = 1e9
        self.max_z = -1e9

    def _track(self, pts):
        for x, y, z in pts:
            if z < self.min_z:
                self.min_z = float(z)
            if z > self.max_z:
                self.max_z = float(z)

    def add_face(self, pts, mat, uvs=None, smooth=False, uv_scale=None):
        pts = tuple((float(p[0]), float(p[1]), float(p[2])) for p in pts)
        if uvs is None:
            s = (1.0 / self.uv_m) if uv_scale is None else float(uv_scale)
            if len(pts) == 4:
                eu = _vdist(pts[0], pts[1]) * s
                ev = _vdist(pts[0], pts[3]) * s
                uvs = ((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev))
            elif len(pts) == 3:
                eu = _vdist(pts[0], pts[1]) * s
                ev = _vdist(pts[0], pts[2]) * s
                uvs = ((0.0, 0.0), (eu, 0.0), (0.0, ev))
            else:
                uvs = ((0.0, 0.0),) * len(pts)
        else:
            uvs = tuple((float(u), float(v)) for u, v in uvs)
            if len(uvs) != len(pts):
                raise ValueError("UV count mismatch in _ItemMesh.add_face")
        self._track(pts)
        self.faces.append((pts, str(mat), uvs, bool(smooth)))

    def quad(self, a, b, c, d, mat, uvs=None, smooth=False, uv_scale=None):
        self.add_face((a, b, c, d), mat, uvs=uvs, smooth=smooth, uv_scale=uv_scale)

    def tri(self, a, b, c, mat, uvs=None, smooth=False, uv_scale=None):
        self.add_face((a, b, c), mat, uvs=uvs, smooth=smooth, uv_scale=uv_scale)

    def quad_out(self, a, b, c, d, mat, away_from, uvs=None, smooth=False, uv_scale=None):
        """Emit a quad with outward normal pointing away from `away_from`."""
        a = tuple(map(float, a)); b = tuple(map(float, b))
        c = tuple(map(float, c)); d = tuple(map(float, d))
        n = _vcross(_vsub(b, a), _vsub(c, a))
        ctr = (0.25 * (a[0] + b[0] + c[0] + d[0]),
               0.25 * (a[1] + b[1] + c[1] + d[1]),
               0.25 * (a[2] + b[2] + c[2] + d[2]))
        flip = _vdot(n, _vsub(ctr, away_from)) < 0.0
        if uvs is not None:
            uvs = tuple((float(u), float(v)) for u, v in uvs)
            if len(uvs) != 4:
                raise ValueError("quad_out expects 4 UVs for quads")
            uvs = (uvs[0], uvs[3], uvs[2], uvs[1]) if flip else uvs
        if flip:
            self.add_face((a, d, c, b), mat, uvs=uvs, smooth=smooth, uv_scale=uv_scale)
        else:
            self.add_face((a, b, c, d), mat, uvs=uvs, smooth=smooth, uv_scale=uv_scale)

    def tri_out(self, a, b, c, mat, away_from, uvs=None, smooth=False, uv_scale=None):
        n = _vcross(_vsub(b, a), _vsub(c, a))
        ctr = ((a[0] + b[0] + c[0]) / 3.0, (a[1] + b[1] + c[1]) / 3.0, (a[2] + b[2] + c[2]) / 3.0)
        flip = _vdot(n, _vsub(ctr, away_from)) < 0.0
        if uvs is not None:
            uvs = tuple((float(u), float(v)) for u, v in uvs)
            uvs = (uvs[0], uvs[2], uvs[1]) if flip else uvs
        if flip:
            self.add_face((a, c, b), mat, uvs=uvs, smooth=smooth, uv_scale=uv_scale)
        else:
            self.add_face((a, b, c), mat, uvs=uvs, smooth=smooth, uv_scale=uv_scale)

    def box(self, x0, x1, y0, y1, z0, z1, mat, uv_scale=None,
            skip_bottom=False, skip_top=False, uv_rects=None, front_uv=None):
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        s = (1.0 / self.uv_m) if uv_scale is None else float(uv_scale)
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        rects = uv_rects or {}

        def face_uvs(key, eu, ev):
            if key in rects:
                return _uv_rect(rects[key])
            return ((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev))

        # +Z top (U along X, V along Y)
        if not skip_top:
            self.add_face(
                ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)),
                mat, uvs=face_uvs("top", dx * s, dy * s))
        # -Z bottom
        if not skip_bottom:
            self.add_face(
                ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)),
                mat, uvs=face_uvs("bottom", dx * s, dy * s))
        # +Y front (viewer left = +X, right = -X)
        if "front" in rects:
            fuv = _uv_rect(rects["front"])
        elif front_uv is not None:
            fuv = _uv_rect(front_uv)
        else:
            fuv = ((0.0, 0.0), (dx * s, 0.0), (dx * s, dz * s), (0.0, dz * s))
        self.add_face(
            ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
            mat, uvs=fuv)
        # -Y back (viewer left = -X, right = +X)
        self.add_face(
            ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),
            mat, uvs=face_uvs("back", dx * s, dz * s))
        # +X right/east side (viewer left = -Y, right = +Y)
        self.add_face(
            ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
            mat, uvs=face_uvs("right", dy * s, dz * s))
        # -X left/west side (viewer left = +Y, right = -Y)
        self.add_face(
            ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),
            mat, uvs=face_uvs("left", dy * s, dz * s))

    def sign_face(self, face, cx, cy, cz, width, height, mat, uv_rect=(0.0, 0.0, 1.0, 1.0)):
        """Emit a single readable sign/label quad facing +y, -y, +x or -x."""
        hw, hh = 0.5 * width, 0.5 * height
        uvs = _uv_rect(uv_rect)
        if face == "+y":
            # viewer at +Y looking -Y: left = +X, right = -X
            pts = ((cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh),
                   (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh))
        elif face == "-y":
            # viewer at -Y looking +Y: left = -X, right = +X
            pts = ((cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh),
                   (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh))
        elif face == "+x":
            # viewer at +X looking -X: left = -Y, right = +Y
            pts = ((cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh),
                   (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh))
        elif face == "-x":
            # viewer at -X looking +X: left = +Y, right = -Y
            pts = ((cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh),
                   (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh))
        else:
            raise ValueError(f"Unsupported sign face: {face}")
        self.add_face(pts, mat, uvs=uvs)

    def cyl_z(self, cx, cy, z0, z1, r0, r1=None, mat="GalvSteelDE", segs=10,
              cap_top=True, cap_bottom=False, smooth=True, uv_scale=None):
        if r1 is None:
            r1 = r0
        rb, rt = [], []
        for i in range(segs):
            ang = math.tau * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            rb.append((cx + ca * r0, cy + sa * r0, z0))
            rt.append((cx + ca * r1, cy + sa * r1, z1))
        s = (1.0 / self.uv_m) if uv_scale is None else float(uv_scale)
        circ = math.tau * max(r0, r1, 1e-4) * s
        h_uv = (z1 - z0) * s
        for i in range(segs):
            jn = (i + 1) % segs
            u_a = circ * i / segs
            u_b = circ * (i + 1) / segs
            self.add_face(
                (rb[i], rb[jn], rt[jn], rt[i]), mat,
                uvs=((u_a, 0.0), (u_b, 0.0), (u_b, h_uv), (u_a, h_uv)), smooth=smooth)
        if cap_top:
            ctr = (cx, cy, z1)
            for i in range(segs):
                jn = (i + 1) % segs
                self.tri(ctr, rt[i], rt[jn], mat, uvs=((0.5, 0.5), (0.0, 0.0), (1.0, 0.0)), smooth=False)
        if cap_bottom:
            ctr = (cx, cy, z0)
            for i in range(segs):
                jn = (i + 1) % segs
                self.tri(ctr, rb[jn], rb[i], mat, uvs=((0.5, 0.5), (1.0, 0.0), (0.0, 0.0)), smooth=False)

    def loft(self, rings, mat, smooth=True, cap_end=False, cap_start=False,
             uv_scale=None, axis_xy=None):
        """Loft CCW-from-above rings (each same vertex count) with outward normals."""
        n_rings = len(rings)
        m = len(rings[0])
        s = (1.0 / self.uv_m) if uv_scale is None else float(uv_scale)
        for i in range(n_rings - 1):
            r0, r1 = rings[i], rings[i + 1]
            # Axis center is mean x,y of the two rings unless specified
            if axis_xy is not None:
                ax_c, ay_c = axis_xy
            else:
                ax_c = sum(p[0] for p in r0 + r1) / (2.0 * m)
                ay_c = sum(p[1] for p in r0 + r1) / (2.0 * m)
            z_mid = 0.5 * (sum(p[2] for p in r0) / m + sum(p[2] for p in r1) / m)
            away = (ax_c, ay_c, z_mid)
            for j in range(m):
                jn = (j + 1) % m
                a, b, c, d = r0[j], r0[jn], r1[jn], r1[j]
                eu = _vdist(a, b) * s
                ev = _vdist(a, d) * s
                uvs = ((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev))
                self.quad_out(a, b, c, d, mat, away, uvs=uvs, smooth=smooth)
        if cap_end:
            r = rings[-1]
            cx = sum(p[0] for p in r) / m
            cy = sum(p[1] for p in r) / m
            cz = sum(p[2] for p in r) / m
            ctr = (cx, cy, cz)
            for j in range(m):
                jn = (j + 1) % m
                self.tri_out(ctr, r[j], r[jn], mat, (cx, cy, cz - 1.0),
                             uvs=((0.5, 0.5), (0.0, 0.0), (1.0, 0.0)))
        if cap_start:
            r = rings[0]
            cx = sum(p[0] for p in r) / m
            cy = sum(p[1] for p in r) / m
            cz = sum(p[2] for p in r) / m
            ctr = (cx, cy, cz)
            for j in range(m):
                jn = (j + 1) % m
                self.tri_out(ctr, r[j], r[jn], mat, (cx, cy, cz + 1.0),
                             uvs=((0.5, 0.5), (0.0, 0.0), (1.0, 0.0)))

    def tube_path(self, pts, radius, mat, sides=6, smooth=True, cap_ends=True, uv_scale=None):
        """Sweep a circular tube along a 3D polyline."""
        n = len(pts)
        if n < 2:
            return
        s = (1.0 / self.uv_m) if uv_scale is None else float(uv_scale)
        rings = []
        for i, p in enumerate(pts):
            p_prev = pts[max(0, i - 1)]
            p_next = pts[min(n - 1, i + 1)]
            t = _vnorm(_vsub(p_next, p_prev))
            ref = (0.0, 0.0, 1.0)
            if abs(_vdot(t, ref)) > 0.92:
                ref = (1.0, 0.0, 0.0)
            u = _vnorm(_vcross(t, ref))
            v = _vnorm(_vcross(t, u))
            ring = []
            for k in range(sides):
                ang = math.tau * k / sides
                ca, sa = math.cos(ang), math.sin(ang)
                ring.append((p[0] + (u[0] * ca + v[0] * sa) * radius,
                             p[1] + (u[1] * ca + v[1] * sa) * radius,
                             p[2] + (u[2] * ca + v[2] * sa) * radius))
            rings.append((p, ring))
        circ = math.tau * radius * s
        for i in range(n - 1):
            c0, r0 = rings[i]
            c1, r1 = rings[i + 1]
            mid = _vscale(_vadd(c0, c1), 0.5)
            seg_len = _vdist(c0, c1) * s
            for k in range(sides):
                kn = (k + 1) % sides
                u_a = circ * k / sides
                u_b = circ * (k + 1) / sides
                self.quad_out(
                    r0[k], r0[kn], r1[kn], r1[k], mat, mid,
                    uvs=((u_a, 0.0), (u_b, 0.0), (u_b, seg_len), (u_a, seg_len)),
                    smooth=smooth)
        if cap_ends:
            for idx, flip in ((0, True), (n - 1, False)):
                ctr, ring = rings[idx]
                away = (ctr[0], ctr[1], ctr[2] + (-1.0 if flip else 1.0))
                for k in range(sides):
                    kn = (k + 1) % sides
                    self.tri_out(ctr, ring[k], ring[kn], mat, away,
                                 uvs=((0.5, 0.5), (0.0, 0.0), (1.0, 0.0)))

    def disc_y(self, cx, y, cz, r, mat, face="+y", segs=20, uv_rect=(0.0, 0.0, 1.0, 1.0)):
        """Circular disc in XZ plane facing +Y or -Y with viewer-correct UVs."""
        u0, v0, u1, v1 = uv_rect

        def uv_of(x, z):
            if face == "+y":
                # viewer left = +X -> U increases toward -X; top +Z -> V up
                fu = 0.5 - (x - cx) / (2.0 * r)
            else:
                fu = 0.5 + (x - cx) / (2.0 * r)
            fv = 0.5 + (z - cz) / (2.0 * r)
            return (u0 + fu * (u1 - u0), v0 + fv * (v1 - v0))

        ctr = (cx, y, cz)
        ring = []
        for i in range(segs):
            ang = math.tau * i / segs
            ring.append((cx + math.cos(ang) * r, y, cz + math.sin(ang) * r))
        away = (cx, y + (-1.0 if face == "+y" else 1.0), cz)
        for i in range(segs):
            jn = (i + 1) % segs
            a, b = ring[i], ring[jn]
            self.tri_out(ctr, a, b, mat, away, uvs=(uv_of(cx, cz), uv_of(a[0], a[2]), uv_of(b[0], b[2])))

    def cyl_y_ring(self, cx, cz, y0, y1, r_out, mat, face="+y", segs=14, smooth=True,
                   inner_r=None, inner_y=None, cap_back=False):
        """Cylinder / collar along Y with optional front annulus and recessed dark disc."""
        def ring_pts(y, r):
            return [(cx + math.cos(math.tau * i / segs) * r, y,
                     cz + math.sin(math.tau * i / segs) * r) for i in range(segs)]

        r0, r1 = ring_pts(y0, r_out), ring_pts(y1, r_out)
        n_sign = 1.0 if face == "+y" else -1.0
        axis_y = 0.5 * (y0 + y1)
        for i in range(segs):
            jn = (i + 1) % segs
            self.quad_out(r0[i], r0[jn], r1[jn], r1[i], mat, (cx, axis_y, cz), smooth=smooth)
        r_inner = inner_r if inner_r is not None else r_out * 0.78
        if inner_r is not None:
            # Annulus ring at y1 facing +face
            fi = ring_pts(y1, r_inner)
            away = (cx, y1 - n_sign * 1.0, cz)
            for i in range(segs):
                jn = (i + 1) % segs
                self.quad_out(r1[i], r1[jn], fi[jn], fi[i], mat, away, smooth=False)
            # Inner sleeve + recessed dark opening
            yi = inner_y if inner_y is not None else (y1 - n_sign * 0.05)
            bi = ring_pts(yi, r_inner)
            for i in range(segs):
                jn = (i + 1) % segs
                self.quad_out(fi[i], fi[jn], bi[jn], bi[i], "FurnDE_AnthraciteSteel",
                              (cx, 0.5 * (y1 + yi), cz), smooth=True)
            # Dark disc at yi
            ctr = (cx, yi, cz)
            for i in range(segs):
                jn = (i + 1) % segs
                self.tri_out(ctr, bi[i], bi[jn], "FurnDE_AnthraciteSteel",
                             (cx, yi - n_sign * 1.0, cz))
        elif cap_back:
            ctr = (cx, y0, cz)
            for i in range(segs):
                jn = (i + 1) % segs
                self.tri_out(ctr, r0[i], r0[jn], mat, (cx, y0 + n_sign * 1.0, cz))

    def emit(self, scene, wx, wz, base_y, yaw_deg):
        """Transform local item geometry to scene Blender-local coords and accumulate."""
        ox, oy, oz = scene.to_local(wx, base_y, wz)
        rad = math.radians(float(yaw_deg))
        c, s = math.cos(rad), math.sin(rad)

        def tp(p):
            return (ox + p[0] * c - p[1] * s, oy + p[0] * s + p[1] * c, oz + p[2])

        mesh = scene.mesh
        for pts, mat, uvs, smooth in self.faces:
            idxs = [mesh.add_vert(*tp(p)) for p in pts]
            mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)

    def tri_count(self):
        return sum(len(f[0]) - 2 for f in self.faces)


def _resolve_base_and_pos(scene, pos_xz, base_y):
    wx, wz = (float(pos_xz[0]), float(pos_xz[1])) if pos_xz is not None else (0.0, 0.0)
    if base_y is None:
        fsb = getattr(scene, "fsb", None)
        if fsb is not None:
            try:
                base_y = float(fsb.hgt_at(wx, wz))
            except Exception:
                base_y = float(getattr(scene, "anchor_y", 0.0))
        else:
            base_y = float(getattr(scene, "anchor_y", 0.0))
    else:
        base_y = float(base_y)
    return wx, wz, base_y


def _register_prop(scene, wx, wz, base_y, kind, length, width, height, yaw_deg,
                   add_collider=True, footprint_origin=False):
    """Register exact-0-levitation prop_anchor and collision box."""
    if hasattr(scene, "prop_anchors"):
        scene.prop_anchors.append({
            "kind": str(kind),
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(base_y, 3),
            "anchor_y": round(base_y, 3),
            "bottom_y": round(base_y, 3),
            "embed_m": 0.0,
            "local_base_z": 0.0,
        })
    if add_collider and hasattr(scene, "register_collision_box"):
        box_id = f"{getattr(scene, 'name', 'furn_de')}_{kind}_{len(getattr(scene, 'collision_boxes', [])) + 1:02d}"
        scene.register_collision_box(
            box_id, kind, wx, wz, float(length), float(width),
            float(yaw_deg), float(base_y), float(height),
        )


# ==============================================================================
# 1. Baunatal / Kassel NVV Bus Shelter
# ==============================================================================

def add_baunatal_bus_shelter(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                             bays=2, with_vitrine=True, with_bin=True,
                             add_collider=True, name=None):
    """
    Authentic Kassel/Baunatal dark-burgundy & anthracite tubular steel bus shelter
    with cantilevered curved tinted glass roof, rear glass windbreak with red/white
    NVV safety stripe, cantilevered warm timber bench, and backlit NVV timetable vitrine.

    Local frame: length along X, open customer front toward +Y, rear windbreak at -Y.
    Grounded exactly at local z = 0.0 (pad bottom). Placing at base_y = fsb_y yields 0 levitation.
    """
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    bays = max(1, int(bays))
    L = bays * 2.25
    hw = L * 0.5
    H = 2.44
    half_d = 0.70
    y_back = -half_d
    y_front = half_d

    def roof_y(t):
        return -0.96 + 2.02 * t

    def roof_z(t):
        return H + 0.17 + 0.16 * math.sin(math.pi * (max(0.0, t) ** 0.9)) - 0.14 * (t * t)

    # --- Paver/concrete foundation pad (bottom exactly at z = 0.0) ---
    im.box(-hw - 0.14, hw + 0.14, -half_d - 0.16, half_d + 0.24, 0.0, 0.035,
           "granite_de", uv_scale=0.5, skip_bottom=True)
    # Subtle edge border curb strips on pad (thin dark granite rim)
    im.box(-hw - 0.14, hw + 0.14, half_d + 0.18, half_d + 0.24, 0.0, 0.042,
           "plinth_dark_de", uv_scale=0.5, skip_bottom=True)

    # --- Main tubular steel frame (dark burgundy Kassel/baunatal signature) ---
    n_ribs = bays + 1
    rib_xs = [(-hw + 0.09) + (L - 0.18) * i / bays for i in range(n_ribs)]

    for rx in rib_xs:
        # Back column reaching up to the curved roof rib
        t_col = (y_back - (-0.96)) / 2.02
        z_ct = roof_z(t_col) - 0.015
        im.cyl_z(rx, y_back, 0.035, z_ct, 0.058, 0.052, "FurnDE_BurgundySteel", segs=10,
                 cap_top=False, cap_bottom=False)
        # Steel base flange plate + 4 bolt studs
        im.box(rx - 0.095, rx + 0.095, y_back - 0.095, y_back + 0.095, 0.035, 0.062,
               "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=True)
        im.cyl_z(rx, y_back, 0.062, 0.14, 0.072, 0.062, "FurnDE_AnthraciteSteel", segs=10,
                 cap_top=False, cap_bottom=False)
        # Curved roof cantilever rib following roof_z(t)
        rib_pts = []
        for k in range(7):
            t = k / 6.0
            rib_pts.append((rx, roof_y(t), roof_z(t)))
        im.tube_path(rib_pts, 0.030, "FurnDE_BurgundySteel", sides=6, smooth=True, cap_ends=True)

    # Front corner slim posts (turn rear columns + cantilever roof into enclosed 3-sided shelter)
    for sx in (-1.0, 1.0):
        fx = sx * (hw - 0.09)
        t_fc = (y_front - (-0.96)) / 2.02
        z_fc = roof_z(t_fc) - 0.015
        im.cyl_z(fx, y_front, 0.035, z_fc, 0.044, 0.040, "FurnDE_BurgundySteel", segs=8,
                 cap_top=False, cap_bottom=False)
        im.cyl_z(fx, y_front, 0.035, 0.11, 0.056, 0.050, "FurnDE_AnthraciteSteel", segs=8,
                 cap_top=False, cap_bottom=False)

    # Longitudinal structural purlins & iconic burgundy front eave fascia
    for t_p, hz, thk in ((0.20, 0.055, 0.050), (0.56, 0.050, 0.046), (0.88, 0.060, 0.052)):
        yp, zp = roof_y(t_p), roof_z(t_p) - 0.02
        im.box(-hw - 0.10, hw + 0.10, yp - thk * 0.5, yp + thk * 0.5,
               zp - 0.024, zp + 0.024, "FurnDE_BurgundySteel", uv_scale=0.8)
    # Front eave fascia beam + drip edge (strong dark-burgundy horizontal line as in ref)
    y_f, z_f = roof_y(1.0), roof_z(1.0)
    im.box(-hw - 0.16, hw + 0.16, y_f - 0.055, y_f + 0.045, z_f - 0.095, z_f + 0.028,
           "FurnDE_BurgundySteel", uv_scale=0.8)
    # Back eave trim
    y_b, z_b = roof_y(0.0), roof_z(0.0)
    im.box(-hw - 0.12, hw + 0.12, y_b - 0.045, y_b + 0.045, z_b - 0.050, z_b + 0.020,
           "FurnDE_BurgundySteel", uv_scale=0.8)

    # --- Curved tinted glass roof canopy (translucent safety glass + bright galvanized soffit purlins) ---
    n_seg = 6
    for bi in range(bays):
        xa = rib_xs[bi]
        xb = rib_xs[bi + 1]
        for k in range(n_seg):
            t0, t1 = k / n_seg, (k + 1) / n_seg
            y0, y1 = roof_y(t0), roof_y(t1)
            z0, z1 = roof_z(t0), roof_z(t1)
            dx, dz = xb - xa, (z1 - z0) * 0.5
            eu, ev = dx * 0.5, _vdist((0, y0, z0), (0, y1, z1)) * 0.5
            # Top surface (+Z) translucent polycarbonate/safety glass
            im.quad((xa, y0, z0 + 0.022), (xb, y0, z0 + 0.022),
                    (xb, y1, z1 + 0.022), (xa, y1, z1 + 0.022),
                    FURN_GLASS_MAT, uvs=((0, 0), (eu, 0), (eu, ev), (0, ev)), smooth=True)
            # Underside soffit (-Z) translucent glass
            im.quad((xa, y1, z1 - 0.016), (xb, y1, z1 - 0.016),
                    (xb, y0, z0 - 0.016), (xa, y0, z0 - 0.016),
                    FURN_GLASS_MAT, uvs=((0, 0), (eu, 0), (eu, ev), (0, ev)), smooth=True)
    # Bright galvanized roof soffit rails / cross rafters under curved glazing
    for k_r in range(1, n_seg):
        t_r = k_r / float(n_seg)
        yr, zr = roof_y(t_r), roof_z(t_r) - 0.032
        im.box(-hw - 0.06, hw + 0.06, yr - 0.022, yr + 0.022, zr - 0.020, zr + 0.010,
               "FurnDE_RoofSoffitLight", uv_scale=0.8)
    # Longitudinal bright galvanized soffit purlins along interior roof curve
    for t_p_l in (0.32, 0.68):
        ypl, zpl = roof_y(t_p_l), roof_z(t_p_l) - 0.052
        im.box(-hw + 0.06, hw - 0.06, ypl - 0.026, ypl + 0.026, zpl - 0.018, zpl + 0.012,
               "FurnDE_RoofSoffitLight", uv_scale=0.8)
    # Side edge frame strips of roof (left/right end)
    for sx in (-1.0, 1.0):
        xe = sx * (hw - 0.09)
        pts_edge = [(xe + sx * 0.02, roof_y(k / 6.0), roof_z(k / 6.0)) for k in range(7)]
        im.tube_path(pts_edge, 0.024, "FurnDE_BurgundySteel", sides=5, smooth=True, cap_ends=True)

    # --- Rear glass windbreak wall (-Y) with burgundy rails & mullions (translucent glass) ---
    g_bot, g_top = 0.26, H - 0.06
    glass_y = y_back
    im.box(-hw + 0.10, hw - 0.10, glass_y - 0.011, glass_y + 0.011, g_bot, g_top,
           FURN_GLASS_MAT, uv_scale=0.5)
    # Bottom, waist & top rails
    im.box(-hw + 0.08, hw - 0.08, glass_y - 0.036, glass_y + 0.036, 0.20, 0.28,
           "FurnDE_BurgundySteel", uv_scale=0.8)
    im.box(-hw + 0.08, hw - 0.08, glass_y - 0.036, glass_y + 0.036, g_top - 0.05, g_top + 0.04,
           "FurnDE_BurgundySteel", uv_scale=0.8)
    # Vertical mullions at bay divisions
    for i in range(1, bays):
        mx = -hw + 0.09 + (L - 0.18) * i / bays
        im.box(mx - 0.030, mx + 0.030, glass_y - 0.038, glass_y + 0.038, g_bot, g_top,
               "FurnDE_BurgundySteel", uv_scale=0.8)

    # Subtle horizontal safety manifestation dots/stripes at eye height (rear glass, both faces)
    man_z0, man_z1 = 1.42, 1.58
    man_x0, man_x1 = -hw + 0.12, hw - 0.12
    man_tiles = 6
    im.add_face(
        ((man_x0, glass_y + 0.014, man_z0),
         (man_x1, glass_y + 0.014, man_z0),
         (man_x1, glass_y + 0.014, man_z1),
         (man_x0, glass_y + 0.014, man_z1)),
        "FurnDE_GlassManifest",
        uvs=((0.0, 0.0), (man_tiles, 0.0), (man_tiles, 1.0), (0.0, 1.0)))
    im.add_face(
        ((man_x1, glass_y - 0.014, man_z0),
         (man_x0, glass_y - 0.014, man_z0),
         (man_x0, glass_y - 0.014, man_z1),
         (man_x1, glass_y - 0.014, man_z1)),
        "FurnDE_GlassManifest",
        uvs=((0.0, 0.0), (man_tiles, 0.0), (man_tiles, 1.0), (0.0, 1.0)))

    # Horizontal red/white NVV safety stripe band on rear glass (below eye-height manifestation)
    str_h = 0.185
    str_z = 1.04 + str_h * 0.5
    str_x0, str_x1 = -hw + 0.11, hw - 0.11
    str_w = str_x1 - str_x0
    n_tile = 6
    # Inner face (+Y)
    im.add_face(
        ((str_x0, glass_y + 0.015, str_z - str_h * 0.5),
         (str_x1, glass_y + 0.015, str_z - str_h * 0.5),
         (str_x1, glass_y + 0.015, str_z + str_h * 0.5),
         (str_x0, glass_y + 0.015, str_z + str_h * 0.5)),
        "FurnDE_NVV_Stripe",
        uvs=((0.0, 0.0), (n_tile, 0.0), (n_tile, 1.0), (0.0, 1.0)))
    # Outer face (-Y)
    im.add_face(
        ((str_x1, glass_y - 0.015, str_z - str_h * 0.5),
         (str_x0, glass_y - 0.015, str_z - str_h * 0.5),
         (str_x0, glass_y - 0.015, str_z + str_h * 0.5),
         (str_x1, glass_y - 0.015, str_z + str_h * 0.5)),
        "FurnDE_NVV_Stripe",
        uvs=((0.0, 0.0), (n_tile, 0.0), (n_tile, 1.0), (0.0, 1.0)))

    # --- Side glass windbreak panels (translucent + manifestation stripe + top/bottom rails) ---
    for sx in (-1.0, 1.0):
        px = sx * (hw - 0.09)
        im.box(px - 0.009, px + 0.009, y_back + 0.04, y_front - 0.04, g_bot, g_top - 0.05,
               FURN_GLASS_MAT, uv_scale=0.5)
        # Eye-height manifestation band on side glass (both faces)
        for sgn_x in (-1.0, 1.0):
            mx_s = px + sgn_x * 0.012
            pts_side = []
            if sgn_x > 0:
                pts_side = ((mx_s, y_front - 0.06, man_z0), (mx_s, y_back + 0.06, man_z0),
                            (mx_s, y_back + 0.06, man_z1), (mx_s, y_front - 0.06, man_z1))
            else:
                pts_side = ((mx_s, y_back + 0.06, man_z0), (mx_s, y_front - 0.06, man_z0),
                            (mx_s, y_front - 0.06, man_z1), (mx_s, y_back + 0.06, man_z1))
            im.add_face(pts_side, "FurnDE_GlassManifest", uvs=((0.0, 0.0), (2.0, 0.0), (2.0, 1.0), (0.0, 1.0)))
        im.box(px - 0.028, px + 0.028, y_back + 0.02, y_front - 0.02, 0.20, 0.28,
               "FurnDE_BurgundySteel", uv_scale=0.8)
        im.box(px - 0.028, px + 0.028, y_back + 0.02, y_front - 0.02, g_top - 0.09, g_top - 0.02,
               "FurnDE_BurgundySteel", uv_scale=0.8)

    # --- Cantilevered timber slat bench along rear wall ---
    # Right bay reserved for NVV timetable vitrine when present
    bench_x1 = (hw - 1.05) if (with_vitrine and bays >= 2) else (hw - 0.35)
    bench_x0 = -hw + (0.78 if bays >= 2 else 0.35)
    bench_len = bench_x1 - bench_x0
    bench_cx = 0.5 * (bench_x0 + bench_x1)
    seat_z = 0.455
    # 4 warm timber slats (depth 0.082 each + gaps)
    n_slats = 4
    slat_d = 0.082
    gap = 0.011
    y_slat0 = -0.50
    for si in range(n_slats):
        sy0 = y_slat0 + si * (slat_d + gap)
        sy1 = sy0 + slat_d
        im.box(bench_x0, bench_x1, sy0, sy1, seat_z, seat_z + 0.032,
               "FurnDE_Timber", uv_scale=0.9)
    # Front nose support rail & cantilever wall brackets (burgundy steel)
    im.box(bench_x0 + 0.06, bench_x1 - 0.06, -0.535, -0.505, seat_z - 0.048, seat_z,
           "FurnDE_BurgundySteel", uv_scale=0.8)
    im.box(bench_x0 + 0.06, bench_x1 - 0.06, -0.16, -0.13, seat_z - 0.048, seat_z,
           "FurnDE_BurgundySteel", uv_scale=0.8)
    # Cantilever brackets anchored to rear glass/base rail at 3 stations
    for k in range(3):
        bx = bench_x0 + (bench_x1 - bench_x0) * (0.12 + 0.38 * k)
        # vertical wall anchor plate & horizontal seat arm
        im.box(bx - 0.018, bx + 0.018, glass_y + 0.03, glass_y + 0.065, seat_z - 0.36, seat_z - 0.02,
               "FurnDE_BurgundySteel", uv_scale=1.0)
        im.box(bx - 0.018, bx + 0.018, -0.53, glass_y + 0.06, seat_z - 0.042, seat_z - 0.002,
               "FurnDE_BurgundySteel", uv_scale=1.0)
        # Diagonal underside support strut (tube)
        im.tube_path([(bx, glass_y + 0.05, seat_z - 0.27), (bx, -0.26, seat_z - 0.045)],
                     0.016, "FurnDE_BurgundySteel", sides=5, smooth=True, cap_ends=False)
        # Low slanted timber-backrest steel upright behind bench
        im.box(bx - 0.014, bx + 0.014, -0.585, -0.550, seat_z + 0.02, 0.84,
               "FurnDE_BurgundySteel", uv_scale=1.2)

    # Two low warm-timber backrest slats along rear glass above bench
    for bz0, bz1, by_b in ((0.575, 0.655, -0.565), (0.705, 0.785, -0.590)):
        im.box(bench_x0 + 0.05, bench_x1 - 0.05, by_b - 0.022, by_b + 0.022, bz0, bz1,
               "FurnDE_Timber", uv_scale=0.9)

    # --- Backlit NVV timetable vitrine (right bay, facing +Y) ---
    if with_vitrine:
        vc_x = hw - 0.56
        vc_y = 0.30
        vc_z0, vc_z1 = 0.84, 2.20
        vc_w = 0.84
        vc_d = 0.14
        # Burgundy outer casing (leaves 5cm frame around front panel)
        im.box(vc_x - vc_w * 0.5, vc_x + vc_w * 0.5, vc_y - vc_d * 0.5, vc_y + vc_d * 0.5,
               vc_z0, vc_z1, "FurnDE_BurgundySteel", uv_scale=0.8)
        # Anthracite inner bezel
        im.box(vc_x - 0.39, vc_x + 0.39, vc_y + vc_d * 0.5 - 0.01, vc_y + vc_d * 0.5 + 0.012,
               vc_z0 + 0.03, vc_z1 - 0.03, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        # Backlit timetable map panel quad
        im.sign_face("+y", vc_x, vc_y + vc_d * 0.5 + 0.018, 0.5 * (vc_z0 + vc_z1) + 0.01,
                     0.74, 1.24, "FurnDE_NVV_Vitrine")
        # Supporting pedestal column under vitrine
        im.box(vc_x - 0.055, vc_x + 0.055, vc_y - 0.055, vc_y + 0.055, 0.035, vc_z0,
               "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=True)
        # Small warm canopy strip above vitrine
        im.box(vc_x - 0.44, vc_x + 0.44, vc_y - 0.08, vc_y + 0.15, vc_z1, vc_z1 + 0.035,
               "FurnDE_AnthraciteSteel", uv_scale=1.0)

    # --- Mini interior waste bin with red/orange top rim ---
    if with_bin:
        bx, by = -hw + 0.38, 0.05
        im.cyl_z(bx, by, 0.035, 0.68, 0.135, 0.145, "FurnDE_AnthraciteSteel", segs=10,
                 cap_top=True, cap_bottom=False)
        im.cyl_z(bx, by, 0.68, 0.77, 0.152, 0.152, "RedSteelDE", segs=10,
                 cap_top=True, cap_bottom=False)

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, "bus_shelter", L + 0.35, 2.05, H + 0.36, yaw,
                   add_collider=add_collider)
    return {
        "kind": "bus_shelter",
        "base_y": base_y,
        "min_z": im.min_z,
        "tris": im.tri_count(),
        "length": L,
        "depth": 2.0,
        "height": H + 0.36,
    }


# ==============================================================================
# 2. NVV Stop Pylon (H Haltestelle + timetable frame + pole mini trash bin)
# ==============================================================================

def add_nvv_stop_pylon(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                       with_timetable=True, with_bin=True, add_collider=True, name=None):
    """Authentic German H circular yellow/green Haltestelle sign + timetable frame + mini bin on brushed pole."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    # Grounded foot collar at z = 0.0
    im.cyl_z(0.0, 0.0, 0.0, 0.055, 0.145, 0.130, "concrete_conc", segs=8,
             cap_top=True, cap_bottom=False, uv_scale=1.5)
    im.cyl_z(0.0, 0.0, 0.055, 0.075, 0.095, 0.085, "FurnDE_AnthraciteSteel", segs=10,
             cap_top=True, cap_bottom=False)
    # Brushed galvanized steel pole
    im.cyl_z(0.0, 0.0, 0.075, 3.52, 0.045, 0.042, "GalvSteelDE", segs=10,
             cap_top=False, cap_bottom=False)
    im.cyl_z(0.0, 0.0, 3.52, 3.56, 0.042, 0.022, "GalvSteelDE", segs=10,
             cap_top=True, cap_bottom=False)

    # --- Circular H Haltestelle sign at z=3.02 facing +Y ---
    rs = 0.30
    zs = 3.02
    ys = 0.068
    # Back metal disc, rim, front textured disc
    im.cyl_y_ring(0.0, zs, ys - 0.028, ys + 0.012, rs, "SignBackDE", face="-y", segs=20)
    im.disc_y(0.0, ys + 0.014, zs, rs, "SignBackDE", face="-y", segs=20)
    im.disc_y(0.0, ys + 0.015, zs, rs, "FurnDE_HSign", face="+y", segs=20)
    # Mounting brackets from pole to sign disc
    im.box(-0.055, 0.055, -0.045, ys - 0.02, zs - 0.09, zs - 0.05, "FurnDE_AnthraciteSteel")
    im.box(-0.055, 0.055, -0.045, ys - 0.02, zs + 0.05, zs + 0.09, "FurnDE_AnthraciteSteel")

    # Route/number sub-plate below H sign
    z_sub = 2.56
    im.box(-0.265, 0.265, ys - 0.022, ys + 0.008, z_sub - 0.075, z_sub + 0.075,
           "FurnDE_AnthraciteSteel", uv_scale=1.0)
    im.sign_face("+y", 0.0, ys + 0.011, z_sub, 0.50, 0.13, "FurnDE_NVV_SubSign")

    # --- Timetable frame (anthracite casing + glass/panel face) ---
    if with_timetable:
        tz0, tz1 = 1.12, 1.98
        tw, td = 0.56, 0.062
        ty = 0.072
        im.box(-tw * 0.5, tw * 0.5, ty - td * 0.5, ty + td * 0.5, tz0, tz1,
               "FurnDE_AnthraciteSteel", uv_scale=1.0)
        # Inner bezel lip
        im.box(-0.255, 0.255, ty + td * 0.5 - 0.004, ty + td * 0.5 + 0.012,
               tz0 + 0.026, tz1 - 0.026, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        # Timetable sheet
        im.sign_face("+y", 0.0, ty + td * 0.5 + 0.017, 0.5 * (tz0 + tz1),
                     0.48, 0.80, "FurnDE_NVV_Timetable")
        # Small rain hood over frame + pole clamps
        im.box(-0.30, 0.30, ty - 0.055, ty + 0.075, tz1, tz1 + 0.028, "FurnDE_AnthraciteSteel")
        for cz in (tz0 + 0.18, tz1 - 0.18):
            im.box(-0.05, 0.05, -0.045, ty - td * 0.5 + 0.01, cz - 0.03, cz + 0.03,
                   "GalvSteelDE", uv_scale=1.0)

    # --- Mini pole-mounted trash bin (anthracite body + red rim) ---
    if with_bin:
        by = 0.155
        bz0, bz1 = 0.56, 0.90
        im.cyl_z(0.0, by, bz0, bz1, 0.118, 0.132, "FurnDE_AnthraciteSteel", segs=10,
                 cap_top=False, cap_bottom=True)
        # Red-orange top rim & inner dark tray
        im.cyl_z(0.0, by, bz1, bz1 + 0.055, 0.140, 0.140, "RedSteelDE", segs=10,
                 cap_top=True, cap_bottom=False)
        im.cyl_z(0.0, by, bz1 + 0.055, bz1 + 0.072, 0.112, 0.112, "FurnDE_AnthraciteSteel", segs=10,
                 cap_top=True, cap_bottom=False)
        # Mounting straps to pole
        im.box(-0.06, 0.06, -0.035, by - 0.10, bz1 - 0.10, bz1 - 0.05, "GalvSteelDE", uv_scale=1.0)
        im.box(-0.06, 0.06, -0.035, by - 0.10, bz0 + 0.06, bz0 + 0.11, "GalvSteelDE", uv_scale=1.0)

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, "nvv_stop_pylon", 0.56, 0.38, 3.56, yaw,
                   add_collider=add_collider)
    return {"kind": "nvv_stop_pylon", "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count(), "height": 3.56}


# ==============================================================================
# 3. Deutsche Post Mailbox (yellow pedestal/wall with horn decal & slot)
# ==============================================================================

def add_deutsche_post_box(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                          mount="pedestal", add_collider=True, name=None):
    """Iconic yellow Deutsche Post mailbox with post horn decal, sloped rain hood, recessed mail slot & Leerung plate."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    if mount != "wall":
        # Grounded anthracite post footplate with 4 hex bolts (z = 0.0) + concrete plinth pad
        im.box(-0.165, 0.165, -0.165, 0.165, 0.0, 0.038, "concrete_conc", uv_scale=1.5,
               skip_bottom=True)
        im.box(-0.14, 0.14, -0.14, 0.14, 0.038, 0.064, "FurnDE_AnthraciteSteel", uv_scale=1.4)
        for bx in (-0.115, 0.115):
            for by in (-0.115, 0.115):
                im.box(bx - 0.014, bx + 0.014, by - 0.014, by + 0.014, 0.064, 0.080,
                       "GalvSteelDE", uv_scale=2.2)
        # Realistic sturdy anthracite rectangular steel pedestal post with collar & top saddle
        im.box(-0.082, 0.082, -0.088, 0.088, 0.064, 0.70, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        im.box(-0.105, 0.105, -0.105, 0.095, 0.064, 0.12, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        im.box(-0.165, 0.165, -0.155, 0.125, 0.70, 0.735, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        z0 = 0.735
    else:
        im.box(-0.18, 0.18, -0.035, 0.0, 0.0, 0.12, "FurnDE_AnthraciteSteel", uv_scale=1.0)
        z0 = 0.06

    # Authentic proportional German Briefkasten extruded side profile (Y, Z)
    # Includes slightly sloped overhanging rain hood + recessed mail slot under hood
    profile = [
        (-0.195, z0 + 0.00),   # back bottom
        (0.175, z0 + 0.00),    # front bottom
        (0.175, z0 + 0.315),   # front panel lower edge
        (0.205, z0 + 0.345),   # slot underside lip
        (0.205, z0 + 0.395),   # slot upper surround
        (0.245, z0 + 0.410),   # projecting rain hood front lower
        (0.235, z0 + 0.438),   # rain hood front upper bevel
        (0.145, z0 + 0.545),   # sloped upper front
        (0.075, z0 + 0.635),   # crowned front top
        (-0.155, z0 + 0.635),  # crown back
        (-0.195, z0 + 0.565),  # back top bevel
    ]
    x0, x1 = -0.275, 0.275
    n_p = len(profile)
    cy_p = sum(p[0] for p in profile) / n_p
    cz_p = sum(p[1] for p in profile) / n_p
    mid_solid = (0.0, cy_p, cz_p)
    for i in range(n_p):
        jn = (i + 1) % n_p
        ya, za = profile[i]
        yb, zb = profile[jn]
        a = (x0, ya, za); b = (x1, ya, za); c = (x1, yb, zb); d = (x0, yb, zb)
        eu = max(0.05, _vdist(a, b) * 1.1)
        ev = max(0.05, _vdist(a, d) * 1.1)
        im.quad_out(a, b, c, d, "FurnDE_PostYellow", mid_solid,
                    uvs=((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)), smooth=False)
    for xe, sign in ((x0, -1.0), (x1, 1.0)):
        ctr = (xe, cy_p, cz_p)
        away = (xe + sign * 1.0, cy_p, cz_p)
        for i in range(n_p):
            jn = (i + 1) % n_p
            pa = (xe, profile[i][0], profile[i][1])
            pb = (xe, profile[jn][0], profile[jn][1])
            im.tri_out(ctr, pa, pb, "FurnDE_PostYellow", away,
                       uvs=((0.5, 0.5), (0.5 + pa[1] * 0.8, 0.5 + (pa[2] - cz_p) * 0.8),
                            (0.5 + pb[1] * 0.8, 0.5 + (pb[2] - cz_p) * 0.8)))

    # --- Overhanging sloped black-anodized drip hood + recessed dark horizontal mail slot ---
    hood_z = z0 + 0.432
    im.box(-0.292, 0.292, 0.105, 0.268, hood_z, hood_z + 0.024, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    # Recessed mail slot cavity under hood
    slot_zc = z0 + 0.365
    im.box(-0.222, 0.222, 0.170, 0.214, slot_zc - 0.036, slot_zc + 0.042,
           "FurnDE_AnthraciteSteel", uv_scale=1.0)
    im.box(-0.195, 0.195, 0.198, 0.218, slot_zc - 0.020, slot_zc + 0.022,
           "FurnDE_RubberBlack", uv_scale=2.0)
    # Subtle silver mail-slot bezel trim
    im.box(-0.228, 0.228, 0.190, 0.204, slot_zc - 0.044, slot_zc - 0.032, "GalvSteelDE", uv_scale=2.0)

    # --- High-contrast front door panel with Posthorn emblem + "Deutsche Post" lettering ---
    door_z0, door_z1 = z0 + 0.045, z0 + 0.322
    im.box(-0.232, 0.232, 0.173, 0.193, door_z0, door_z1, "FurnDE_PostYellow", uv_scale=1.0)
    im.sign_face("+y", 0.0, 0.1965, 0.5 * (door_z0 + door_z1) + 0.008, 0.435, 0.245,
                 "FurnDE_PostHorn")
    # Thin dark recess joint outline around door edge
    im.box(-0.234, -0.228, 0.173, 0.195, door_z0, door_z1, "FurnDE_AnthraciteSteel")
    im.box(0.228, 0.234, 0.173, 0.195, door_z0, door_z1, "FurnDE_AnthraciteSteel")

    # --- White collection-times (Leerung) plate with red/black weekday dots ---
    leu_z0, leu_z1 = z0 - 0.002, z0 + 0.068
    im.box(-0.18, 0.18, 0.130, 0.166, leu_z0, leu_z1, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    im.sign_face("+y", 0.0, 0.169, 0.5 * (leu_z0 + leu_z1), 0.32, 0.056, "FurnDE_PostLeerung")

    # --- Lock cylinder, hinges & embossed side ventilation ribs ---
    im.box(0.165, 0.200, 0.193, 0.213, z0 + 0.185, z0 + 0.225, "GalvSteelDE", uv_scale=2.5)
    im.box(0.175, 0.192, 0.213, 0.218, z0 + 0.198, z0 + 0.215, "FurnDE_AnthraciteSteel", uv_scale=2.5)
    for hz in (door_z0 + 0.045, door_z1 - 0.045):
        im.box(-0.252, -0.220, 0.173, 0.206, hz - 0.015, hz + 0.015, "GalvSteelDE", uv_scale=2.2)
    for sx in (-0.278, 0.278):
        for k in range(4):
            rz = z0 + 0.10 + k * 0.044
            im.box(sx - 0.004, sx + 0.004, -0.105, 0.085, rz, rz + 0.014,
                   "FurnDE_PostYellow", uv_scale=1.0)

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, "deutsche_post_box", 0.62, 0.52, 1.38, yaw,
                   add_collider=add_collider)
    return {"kind": "deutsche_post_box", "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count(), "height": 1.38}


# ==============================================================================
# 4. Glass Recycling Bank (Weissglas / Braunglas / Gruenglas igloo set)
# ==============================================================================

def add_glass_recycling_bank(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                             bins=("weiss", "braun", "gruen"), add_collider=True, name=None):
    """German Weissglas / Braunglas / Gruenglas igloo container set (16-seg smooth domes) on concrete pad."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    bin_list = list(bins)
    n = len(bin_list)
    bin_pitch = 1.18
    pad_w = n * bin_pitch + 0.24
    pad_d = 1.14
    pad_h = 0.085

    # --- Concrete pad (bottom exactly z = 0.0) with expansion joints ---
    im.box(-pad_w * 0.5, pad_w * 0.5, -pad_d * 0.5, pad_d * 0.5, 0.0, pad_h,
           "concrete_conc", uv_scale=0.7, skip_bottom=True)
    for i in range(1, n):
        jx = -((n - 1) * 0.5) * bin_pitch + i * bin_pitch - bin_pitch * 0.5
        im.box(jx - 0.012, jx + 0.012, -pad_d * 0.48, pad_d * 0.48, pad_h, pad_h + 0.004,
               "plinth_dark_de", uv_scale=2.0)

    body_mats = {
        "weiss": "FurnDE_GlassWhite",
        "braun": "FurnDE_GlassBrown",
        "gruen": "FurnDE_GlassGreen",
        "green": "FurnDE_GlassGreen",
        "brown": "FurnDE_GlassBrown",
        "white": "FurnDE_GlassWhite",
    }
    label_uvs = {
        "weiss": (0.006, 0.0, 0.326, 1.0),
        "white": (0.006, 0.0, 0.326, 1.0),
        "braun": (0.338, 0.0, 0.658, 1.0),
        "brown": (0.338, 0.0, 0.658, 1.0),
        "gruen": (0.670, 0.0, 0.992, 1.0),
        "green": (0.670, 0.0, 0.992, 1.0),
    }

    SEGS = 16
    for bi, bkind in enumerate(bin_list):
        key = str(bkind).lower()
        body_mat = body_mats.get(key, "FurnDE_GlassWhite")
        lab_uv = label_uvs.get(key, label_uvs["weiss"])
        cx = (bi - (n - 1) * 0.5) * bin_pitch
        cy = -0.02

        def ellipse_ring(z, rx, ry, cx0=cx, cy0=cy, segs=SEGS):
            pts = []
            for i in range(segs):
                ang = math.tau * i / segs
                pts.append((cx0 + math.cos(ang) * rx, cy0 + math.sin(ang) * ry, z))
            return pts

        # Dark recessed steel base skirt under each igloo
        im.loft([ellipse_ring(pad_h, 0.455, 0.375), ellipse_ring(pad_h + 0.095, 0.515, 0.422)],
                "FurnDE_AnthraciteSteel", smooth=True, axis_xy=(cx, cy))

        # Smooth 16-segment fiberglass igloo dome body
        rings = [
            ellipse_ring(pad_h + 0.09, 0.520, 0.425),
            ellipse_ring(pad_h + 0.32, 0.565, 0.458),
            ellipse_ring(pad_h + 0.62, 0.565, 0.458),
            ellipse_ring(pad_h + 0.88, 0.520, 0.422),
            ellipse_ring(pad_h + 1.08, 0.405, 0.335),
            ellipse_ring(pad_h + 1.22, 0.250, 0.212),
            ellipse_ring(pad_h + 1.28, 0.165, 0.148),
        ]
        im.loft(rings, body_mat, smooth=True, cap_end=True, axis_xy=(cx, cy))

        # Subtle circumferential fiberglass flange seam
        im.loft([ellipse_ring(pad_h + 0.38, 0.573, 0.465),
                 ellipse_ring(pad_h + 0.425, 0.573, 0.465)],
                body_mat, smooth=True, axis_xy=(cx, cy))

        # Galvanized top crane-lift ring / hook assembly
        im.cyl_z(cx, cy, pad_h + 1.28, pad_h + 1.325, 0.155, 0.135, "FurnDE_AnthraciteSteel",
                 segs=SEGS, cap_top=True, cap_bottom=False)
        im.loft([
            list((cx + math.cos(math.tau * i / 12) * 0.062, cy + math.sin(math.tau * i / 12) * 0.062, pad_h + 1.325)
                 for i in range(12)),
            list((cx + math.cos(math.tau * i / 12) * 0.052, cy + math.sin(math.tau * i / 12) * 0.052, pad_h + 1.39)
                 for i in range(12)),
            list((cx + math.cos(math.tau * i / 12) * 0.025, cy + math.sin(math.tau * i / 12) * 0.025, pad_h + 1.43)
                 for i in range(12)),
        ], "GalvSteelDE", smooth=True, cap_end=True, axis_xy=(cx, cy))

        # TWO recessed dark circular bottle-drop openings per container with rubber baffle flaps
        # Upper row: two side-by-side circular drop chutes (common on German Altglascontainer)
        chute_z = pad_h + 0.84
        for ox in (-0.185, 0.185):
            chute_x = cx + ox
            chute_y = cy + 0.390 - abs(ox) * 0.22
            # Galvanized circular collar ring + recessed dark cavity
            im.cyl_y_ring(chute_x, chute_z, chute_y, chute_y + 0.082, 0.128, "GalvSteelDE",
                          face="+y", segs=14, inner_r=0.092, inner_y=chute_y + 0.030)
            # Dark circular recessed opening disc
            im.disc_y(chute_x, chute_y + 0.032, chute_z, 0.090, "FurnDE_RubberBlack", face="+y", segs=14)
            # Rubber baffle flap angled partway over top of opening
            im.box(chute_x - 0.072, chute_x + 0.072, chute_y + 0.068, chute_y + 0.092,
                   chute_z + 0.006, chute_z + 0.072, "FurnDE_RubberBlack", uv_scale=2.0)
        # Shared rain hood visor above both chutes
        im.box(cx - 0.335, cx + 0.335, cy + 0.365, cy + 0.485, chute_z + 0.135, chute_z + 0.172,
               "FurnDE_AnthraciteSteel", uv_scale=1.0)

        # Label frame + crisp front textured label plate below chutes
        lab_z0, lab_z1 = pad_h + 0.105, pad_h + 0.555
        lab_y = cy + 0.432 + 0.028
        im.box(cx - 0.245, cx + 0.245, lab_y - 0.018, lab_y + 0.014, lab_z0 - 0.02, lab_z1 + 0.02,
               "FurnDE_AnthraciteSteel", uv_scale=1.0)
        im.sign_face("+y", cx, lab_y + 0.018, 0.5 * (lab_z0 + lab_z1),
                     0.445, 0.405, "FurnDE_GlassLabel", uv_rect=lab_uv)

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, "glass_recycling_bank",
                   pad_w, pad_d, pad_h + 1.43, yaw, add_collider=add_collider)
    return {"kind": "glass_recycling_bank", "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count(), "width": pad_w, "height": pad_h + 1.43}


# ==============================================================================
# 5. German Park Bench (galvanized steel frame + warm timber slats + armrests)
# ==============================================================================

def add_german_park_bench(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                          length=1.80, add_collider=True, name=None):
    """Galvanized steel frame + warm timber slat park bench with armrests & bolted concrete feet."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    L = float(length)
    hl = L * 0.5
    frame_xs = [-hl + 0.20, 0.0, hl - 0.20] if L >= 1.45 else [-hl + 0.18, hl - 0.18]
    seat_z = 0.455
    foot_h = 0.072

    # --- 4 Bolted concrete footings + steel base flanges & hex bolts (z = 0.0) ---
    for fx in (frame_xs[0], frame_xs[-1]):
        for fy in (-0.20, 0.22):
            im.box(fx - 0.105, fx + 0.105, fy - 0.095, fy + 0.095, 0.0, foot_h,
                   "concrete_conc", uv_scale=1.2, skip_bottom=True)
            im.box(fx - 0.078, fx + 0.078, fy - 0.068, fy + 0.068, foot_h, foot_h + 0.014,
                   "GalvSteelDE", uv_scale=1.6)
            # Visible bolt heads
            for bx in (-0.052, 0.052):
                im.box(fx + bx - 0.011, fx + bx + 0.011, fy - 0.011, fy + 0.011,
                       foot_h + 0.014, foot_h + 0.034, "FurnDE_AnthraciteSteel", uv_scale=2.5)

    # --- Galvanized steel frames (legs, seat rails, slanted back uprights) ---
    for fi, fx in enumerate(frame_xs):
        # Front & rear square-tube legs
        im.box(fx - 0.024, fx + 0.024, 0.205, 0.252, foot_h + 0.014, seat_z - 0.01,
               "GalvSteelDE", uv_scale=1.2)
        im.box(fx - 0.024, fx + 0.024, -0.205, -0.158, foot_h + 0.014, seat_z - 0.01,
               "GalvSteelDE", uv_scale=1.2)
        # Seat side rail connecting legs
        im.box(fx - 0.022, fx + 0.022, -0.205, 0.252, seat_z - 0.045, seat_z - 0.006,
               "GalvSteelDE", uv_scale=1.2)
        # Slanted backrest upright from rear leg top to back top
        def bar_xlocal(xa, xb, y0, z0, y1, z1, thick, w_x, mat):
            # Extruded prism along X with YZ cross-section centered on segment (y0,z0)-(y1,z1)
            dy, dz = y1 - y0, z1 - z0
            ln = math.hypot(dy, dz) or 1.0
            ny, nz = -dz / ln, dy / ln
            ht = thick * 0.5
            # Cross-section corners (p0,p1 at -ht, p2,p3 at +ht) ordered for clean quads
            c0 = (y0 - ny * ht, z0 - nz * ht)
            c1 = (y0 + ny * ht, z0 + nz * ht)
            c2 = (y1 + ny * ht, z1 + nz * ht)
            c3 = (y1 - ny * ht, z1 - nz * ht)
            mid = (0.5 * (xa + xb), 0.5 * (y0 + y1), 0.5 * (z0 + z1))
            quads = [
                (c0, c1), (c1, c2), (c2, c3), (c3, c0),
            ]
            for (ya, za), (yb, zb) in quads:
                a = (xa, ya, za); b = (xb, ya, za); c = (xb, yb, zb); d = (xa, yb, zb)
                eu = max(0.05, abs(xb - xa) * 1.0)
                ev = max(0.03, math.hypot(yb - ya, zb - za) * 1.6)
                im.quad_out(a, b, c, d, mat, mid,
                            uvs=((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)))
            # End caps
            for xe, sgn in ((xa, -1.0), (xb, 1.0)):
                ctr = (xe, 0.5 * (y0 + y1), 0.5 * (z0 + z1))
                away = (xe + sgn, ctr[1], ctr[2])
                im.tri_out(ctr, (xe, c0[0], c0[1]), (xe, c1[0], c1[1]), mat, away)
                im.tri_out(ctr, (xe, c2[0], c2[1]), (xe, c3[0], c3[1]), mat, away)
                im.tri_out(ctr, (xe, c1[0], c1[1]), (xe, c2[0], c2[1]), mat, away)
                im.tri_out(ctr, (xe, c3[0], c3[1]), (xe, c0[0], c0[1]), mat, away)

        # Back upright angled back ~15 deg
        bar_xlocal(fx - 0.022, fx + 0.022, -0.182, seat_z - 0.03, -0.285, 0.905, 0.042, 0.044, "GalvSteelDE")

    # Seat under-rail along X (supports timber slats)
    im.box(frame_xs[0] - 0.02, frame_xs[-1] + 0.02, -0.175, -0.125, seat_z - 0.06, seat_z - 0.035,
           "GalvSteelDE", uv_scale=1.2)
    im.box(frame_xs[0] - 0.02, frame_xs[-1] + 0.02, 0.17, 0.22, seat_z - 0.06, seat_z - 0.035,
           "GalvSteelDE", uv_scale=1.2)

    # Armrests on both ends: curved galvanized tube from back upright to front leg
    for fx, sgn in ((frame_xs[0], -1.0), (frame_xs[-1], 1.0)):
        arm_pts = [
            (fx, -0.262, 0.610),
            (fx, -0.180, 0.665),
            (fx, 0.060, 0.665),
            (fx, 0.215, 0.650),
            (fx, 0.232, 0.520),
            (fx, 0.232, 0.430),
        ]
        im.tube_path(arm_pts, 0.019, "GalvSteelDE", sides=6, smooth=True, cap_ends=True)

    # --- Warm timber slats (5 seat + 4 backrest) ---
    # Seat slats: depth 0.084, gap 0.011, covering y=-0.20..+0.27
    n_seat = 5
    sw = 0.084
    sg = 0.011
    sy_start = -0.200
    for i in range(n_seat):
        y0 = sy_start + i * (sw + sg)
        y1 = y0 + sw
        im.box(-hl, hl, y0, y1, seat_z, seat_z + 0.032, "FurnDE_Timber", uv_scale=0.75)

    # Backrest slats: tilted along back upright plane, 4 slats from z=0.56 to 0.88
    back_angle = math.atan2(-0.285 - (-0.182), 0.905 - (seat_z - 0.03))  # dy over dz, negative
    # Tangent along back slope (upward): (sin(back_angle), cos(back_angle)) roughly
    slope_dy = -0.285 - (-0.182)
    slope_dz = 0.905 - (seat_z - 0.03)
    sl_len = math.hypot(slope_dy, slope_dz)
    ty, tz = slope_dy / sl_len, slope_dz / sl_len
    # Normal pointing forward (+Y/up): perpendicular to tangent
    ny, nz = tz, -ty  # points toward +Y, slightly +Z? check: ty negative, tz positive -> ny positive, nz positive. good
    for k in range(4):
        # Parameter along slope from start (y=-0.182,z=seat_z-0.03)
        s0 = 0.26 + k * 0.40  # in fraction? compute in meters along slope
        # total slope length from seat to top ~0.46 m; use 4 slats of 0.084 m + gaps
        s_c = 0.085 + k * 0.102
        # half-height along slope and half-thickness along normal
        hs = 0.043
        ht = 0.017
        # center on back plane slightly forward
        by0 = -0.182 + ty * s_c
        bz0 = (seat_z - 0.03) + tz * s_c
        cy_s = by0 + ny * 0.030
        cz_s = bz0 + nz * 0.030
        # 4 corners in YZ
        cA = (cy_s - ty * hs - ny * ht, cz_s - tz * hs - nz * ht)
        cB = (cy_s + ty * hs - ny * ht, cz_s + tz * hs - nz * ht)
        cC = (cy_s + ty * hs + ny * ht, cz_s + tz * hs + nz * ht)
        cD = (cy_s - ty * hs + ny * ht, cz_s - tz * hs + nz * ht)
        mid = (0.0, cy_s, cz_s)
        xa, xb = -hl, hl
        for (ya, za), (yb, zb) in ((cA, cD), (cD, cC), (cC, cB), (cB, cA)):
            a = (xa, ya, za); b = (xb, ya, za); c = (xb, yb, zb); d = (xa, yb, zb)
            eu = (xb - xa) * 0.75
            ev = max(0.04, math.hypot(yb - ya, zb - za) * 1.4)
            im.quad_out(a, b, c, d, "FurnDE_Timber", mid,
                        uvs=((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)))
        # End caps for each back slat
        for xe, sgn in ((xa, -1.0), (xb, 1.0)):
            ctr = (xe, cy_s, cz_s)
            away = (xe + sgn, cy_s, cz_s)
            im.tri_out(ctr, (xe, cA[0], cA[1]), (xe, cB[0], cB[1]), "FurnDE_Timber", away)
            im.tri_out(ctr, (xe, cB[0], cB[1]), (xe, cC[0], cC[1]), "FurnDE_Timber", away)
            im.tri_out(ctr, (xe, cC[0], cC[1]), (xe, cD[0], cD[1]), "FurnDE_Timber", away)
            im.tri_out(ctr, (xe, cD[0], cD[1]), (xe, cA[0], cA[1]), "FurnDE_Timber", away)

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, "german_park_bench", L, 0.62, 0.94, yaw,
                   add_collider=add_collider)
    return {"kind": "german_park_bench", "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count(), "length": L, "height": 0.94}


# ==============================================================================
# 6. Hexagonal Concrete Planter (Parkstadion / Stadtmitte bowl + soil + shrub)
# ==============================================================================

def add_hex_concrete_planter(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                             radius=0.78, height=0.60, with_shrub=True, seed=42,
                             add_collider=True, name=None):
    """Parkstadion/Stadtmitte precast concrete hexagonal planter bowl with dark soil + alpha-mask shrub & blooms."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    R = float(radius)
    H = float(height)

    def hex_ring(r, z, phase=0.0, cx=0.0, cy=0.0):
        pts = []
        for k in range(6):
            ang = phase + k * (math.tau / 6.0)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r, z))
        return pts

    phase = math.radians(30.0)
    r_bot = R * 0.70
    r_mid = R * 0.96
    r_top = R
    r_in_top = R * 0.86
    r_in = R * 0.80
    z_foot = 0.075
    z_rim0 = H - 0.09
    z_top = H
    z_in_soil = H - 0.16

    # Outer hex walls (flat precast facets, clean chamfered rim)
    rings_outer = [
        hex_ring(r_bot, 0.0, phase),
        hex_ring(r_bot * 1.03, z_foot, phase),
        hex_ring(r_mid, z_rim0, phase),
        hex_ring(r_top, z_rim0 - 0.015, phase),
        hex_ring(r_top, z_top, phase),
    ]
    for i in range(len(rings_outer) - 1):
        ra, rb = rings_outer[i], rings_outer[i + 1]
        for k in range(6):
            kn = (k + 1) % 6
            self_away = (0.0, 0.0, 0.5 * (ra[k][2] + rb[k][2]))
            eu = _vdist(ra[k], ra[kn]) * 0.7
            ev = _vdist(ra[k], rb[k]) * 0.7
            im.quad_out(ra[k], ra[kn], rb[kn], rb[k], "concrete_conc", self_away,
                        uvs=((0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)), smooth=False)
    bot = rings_outer[0]
    for k in range(6):
        kn = (k + 1) % 6
        im.tri_out((0.0, 0.0, 0.0), bot[k], bot[kn], "concrete_conc", (0.0, 0.0, 1.0))
    r_top_ring = rings_outer[-1]
    r_rim_inner = hex_ring(r_in_top, z_top, phase)
    for k in range(6):
        kn = (k + 1) % 6
        im.quad_out(r_top_ring[k], r_top_ring[kn], r_rim_inner[kn], r_rim_inner[k],
                    "concrete_conc", (0.0, 0.0, z_top - 1.0),
                    uvs=((0.0, 0.0), (0.45, 0.0), (0.42, 0.18), (0.0, 0.18)), smooth=False)
    r_bowl_floor = hex_ring(r_in, z_in_soil, phase)
    for k in range(6):
        kn = (k + 1) % 6
        im.quad_out(r_rim_inner[k], r_rim_inner[kn], r_bowl_floor[kn], r_bowl_floor[k],
                    "concrete_conc", (0.0, 0.0, z_top + 1.0),
                    uvs=((0.0, 0.0), (0.42, 0.0), (0.40, 0.45), (0.0, 0.45)), smooth=False)

    # Textured dark soil mound bed (zero baked spheres/icospheres)
    soil_ctr = (0.0, 0.0, z_in_soil + 0.032)
    for k in range(6):
        kn = (k + 1) % 6
        im.tri_out(soil_ctr, r_bowl_floor[k], r_bowl_floor[kn], "FurnDE_SoilTex",
                   (0.0, 0.0, z_in_soil - 1.0),
                   uvs=((0.5, 0.5), (0.1, 0.1), (0.9, 0.1)))

    im.emit(scene, wx, wz, base_y, yaw)

    # Dense crossed alpha-cutout botanical/ornamental-grass/flower cards (H <= 0.45 m above soil)
    # ZERO solid spheres or icospheres!
    if with_shrub:
        rng = random.Random(int(seed))
        z_soil = z_in_soil + 0.025
        max_h = 0.42

        # Emit 3D crossed & radially arranged alpha-MASK foliage cards via scene-local transform
        def add_card_local(cx_l, cy_l, pz_l, yaw_rad, tilt_rad, half_w, half_h, mat_c):
            ox, oy, oz = scene.to_local(wx, base_y, wz)
            rad = math.radians(float(yaw))
            cyaw, syaw = math.cos(rad), math.sin(rad)
            def tp(p):
                return (ox + p[0] * cyaw - p[1] * syaw, oy + p[0] * syaw + p[1] * cyaw, oz + p[2])
            def dir_rot(v):
                return (v[0] * cyaw - v[1] * syaw, v[0] * syaw + v[1] * cyaw, v[2])
            c_y, s_y = math.cos(yaw_rad), math.sin(yaw_rad)
            c_t, s_t = math.cos(tilt_rad), math.sin(tilt_rad)
            # Card plane: horizontal U vector, upward-ish V vector (tilted slightly off vertical)
            u_vec = (c_y, s_y, 0.0)
            v_vec = (-s_y * c_t * 0.25, c_y * c_t * 0.25, s_t)
            vl = _vnorm(dir_rot(v_vec))
            ul = _vnorm(dir_rot(u_vec))
            cs = tp((cx_l, cy_l, pz_l))
            p0 = (cs[0] - ul[0] * half_w - vl[0] * half_h,
                  cs[1] - ul[1] * half_w - vl[1] * half_h,
                  cs[2] - ul[2] * half_w - vl[2] * half_h)
            p1 = (cs[0] + ul[0] * half_w - vl[0] * half_h,
                  cs[1] + ul[1] * half_w - vl[1] * half_h,
                  cs[2] + ul[2] * half_w - vl[2] * half_h)
            p2 = (cs[0] + ul[0] * half_w + vl[0] * half_h,
                  cs[1] + ul[1] * half_w + vl[1] * half_h,
                  cs[2] + ul[2] * half_w + vl[2] * half_h)
            p3 = (cs[0] - ul[0] * half_w + vl[0] * half_h,
                  cs[1] - ul[1] * half_w + vl[1] * half_h,
                  cs[2] - ul[2] * half_w + vl[2] * half_h)
            idxs = [scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
            scene.mesh.add_face(idxs, mat_c, uvs=QUAD_UV, smooth=False)

        # Layer 1: 13 upright radiating grass/shrub cards (spokes) filling bowl
        n_spokes = 13
        for i in range(n_spokes):
            ang = (i / float(n_spokes)) * math.pi + rng.uniform(-0.12, 0.12)
            offset_r = 0.12 if (i % 3 == 0) else (0.22 if (i % 3 == 1) else 0.32)
            ox_s = math.cos(ang + 1.57) * offset_r
            oy_s = math.sin(ang + 1.57) * offset_r
            card_h = max_h * rng.uniform(0.88, 1.0)
            base_z = z_soil + 0.015
            add_card_local(ox_s, oy_s, base_z + card_h * 0.49, ang, rng.uniform(1.40, 1.60),
                           rng.uniform(0.50, 0.58), card_h * 0.50, "FurnDE_PlanterShrub")

        # Layer 2: 16 lower-angled outer skirt cards hugging planter rim for lush full silhouette
        for i in range(16):
            ang = (i / 16.0) * math.tau + rng.uniform(-0.10, 0.10)
            rr = R * rng.uniform(0.32, 0.68)
            cx_c = math.cos(ang) * rr
            cy_c = math.sin(ang) * rr
            card_h = max_h * rng.uniform(0.68, 0.92)
            # Tilt outward slightly from center
            yaw_c = ang + math.pi * 0.5 + rng.uniform(-0.30, 0.30)
            tilt_c = rng.uniform(1.15, 1.46)
            add_card_local(cx_c, cy_c, z_soil + card_h * 0.43, yaw_c, tilt_c,
                           rng.uniform(0.36, 0.46), card_h * 0.50, "FurnDE_PlanterShrub")

    _register_prop(scene, wx, wz, base_y, "hex_concrete_planter",
                   R * 1.9, R * 1.9, H + (0.42 if with_shrub else 0.0), yaw,
                   add_collider=add_collider)
    return {"kind": "hex_concrete_planter", "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count() + (116 if with_shrub else 0), "height": H + (0.42 if with_shrub else 0.0)}


# ==============================================================================
# 7. StVO Bollards (white/red reflective drop-post & anthracite urban bollard)
# ==============================================================================

def add_stvo_bollard(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                     style="drop_post", height=0.95, add_collider=True, name=None):
    """White/red reflective ring German drop-post or anthracite steel urban bollard (z=0 base)."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()
    st = str(style).lower()

    def ring_pts(r, z, segs=10, cx=0.0, cy=0.0):
        return [(cx + math.cos(math.tau * i / segs) * r,
                 cy + math.sin(math.tau * i / segs) * r, z) for i in range(segs)]

    if st in ("urban_bollard", "bollard", "urban", "anthracite"):
        # Heavy cast-iron/anthracite base flange (bottom z=0.0)
        im.cyl_z(0.0, 0.0, 0.0, 0.028, 0.105, 0.095, "FurnDE_AnthraciteSteel",
                 segs=12, cap_top=True, cap_bottom=False)
        for ang in (45, 135, 225, 315):
            bx, by = math.cos(math.radians(ang)) * 0.078, math.sin(math.radians(ang)) * 0.078
            im.box(bx - 0.011, bx + 0.011, by - 0.011, by + 0.011, 0.028, 0.042,
                   "GalvSteelDE", uv_scale=2.5)
        # Tapered anthracite steel column + domed top
        H = float(height)
        rings = [
            ring_pts(0.072, 0.028),
            ring_pts(0.064, H - 0.07),
            ring_pts(0.058, H - 0.025),
            ring_pts(0.040, H),
        ]
        im.loft(rings, "FurnDE_AnthraciteSteel", smooth=True, cap_end=True)
        # Polished/white reflective collar band near top
        im.loft([ring_pts(0.0665, H - 0.24), ring_pts(0.0655, H - 0.17)],
                "FurnDE_WhiteReflective", smooth=True)
        # Recessed dark groove ring near base
        im.loft([ring_pts(0.075, 0.11), ring_pts(0.074, 0.135)],
                "FurnDE_AnthraciteSteel", smooth=True)
        # Small side chain eyelet
        im.box(0.068, 0.095, -0.018, 0.018, H * 0.58, H * 0.58 + 0.045,
               "GalvSteelDE", uv_scale=1.5)
        height_total = H
        kind = "stvo_bollard_urban"
    else:
        # German Absperrpfosten (white/red reflective drop-post)
        H = float(height)
        # Dark cast base ring
        im.cyl_z(0.0, 0.0, 0.0, 0.032, 0.098, 0.086, "FurnDE_AnthraciteSteel",
                 segs=12, cap_top=True, cap_bottom=False)
        # Segmented tapered post with two red reflective rings & domed white cap
        segs = 12
        z_a0, z_a1 = 0.032, 0.48
        z_r1_0, z_r1_1 = 0.48, 0.585
        z_b0, z_b1 = 0.585, 0.70
        z_r2_0, z_r2_1 = 0.70, 0.805
        z_c0, z_c1 = 0.805, H - 0.07
        rb = 0.058
        rt = 0.052
        def rad_at(z):
            f = max(0.0, min(1.0, z / H))
            return rb + (rt - rb) * f
        bands = [
            (z_a0, z_a1, 0.0, "FurnDE_WhiteReflective", False),
            (z_r1_0, z_r1_1, 0.0025, "FurnDE_RedReflective", True),
            (z_b0, z_b1, 0.0, "FurnDE_WhiteReflective", False),
            (z_r2_0, z_r2_1, 0.0025, "FurnDE_RedReflective", True),
            (z_c0, z_c1, 0.0, "FurnDE_WhiteReflective", False),
        ]
        for z0, z1, bump, mat, separate in bands:
            r0, r1 = rad_at(z0) + bump, rad_at(z1) + bump
            if separate:
                # tiny dark step rings to give crisp retroreflective collar depth
                r0 += 0.002
                r1 += 0.002
            im.loft([ring_pts(r0, z0, segs), ring_pts(r1, z1, segs)], mat, smooth=True)
        # Domed white cap
        rc = rad_at(z_c1)
        im.loft([
            ring_pts(rc, z_c1, segs),
            ring_pts(rc * 0.78, H - 0.028, segs),
            ring_pts(rc * 0.38, H, segs),
        ], "FurnDE_WhiteReflective", smooth=True, cap_end=True)
        height_total = H
        kind = "stvo_bollard_drop_post"

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, kind, 0.22, 0.22, height_total, yaw,
                   add_collider=add_collider)
    return {"kind": kind, "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count(), "height": height_total}


# ==============================================================================
# 8. Parking Meter DE (Parkscheinautomat with solar cap, blue P, screen & slot)
# ==============================================================================

def add_parking_meter_de(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None,
                         with_solar=True, add_collider=True, name=None):
    """German Parkscheinautomat with solar panel cap, blue P badge, LCD screen & coin slot."""
    _bind_furniture_materials(scene)
    wx, wz, base_y = _resolve_base_and_pos(scene, pos_xz, base_y)
    im = _ItemMesh()

    # --- Base plate at z = 0.0 + 4 anchor bolts ---
    im.box(-0.21, 0.21, -0.17, 0.17, 0.0, 0.036, "FurnDE_AnthraciteSteel", uv_scale=1.2,
           skip_bottom=True)
    for bx in (-0.165, 0.165):
        for by in (-0.125, 0.125):
            im.box(bx - 0.014, bx + 0.014, by - 0.014, by + 0.014, 0.036, 0.052,
                   "GalvSteelDE", uv_scale=2.5)

    # --- Blue pedestal column & main head cabinet ---
    im.box(-0.145, 0.145, -0.12, 0.12, 0.036, 0.62, "FurnDE_ParkBlue", uv_scale=1.0)
    # Steel collar at pedestal top
    im.box(-0.17, 0.17, -0.14, 0.14, 0.60, 0.635, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    # Head cabinet
    cz0, cz1 = 0.635, 1.46
    im.box(-0.21, 0.21, -0.15, 0.15, cz0, cz1, "FurnDE_ParkBlue", uv_scale=0.9)
    # Subtle side vent louver slats on both sides
    for sx in (-0.213, 0.213):
        for k in range(4):
            rz = 0.74 + k * 0.032
            im.box(sx - 0.004, sx + 0.004, -0.09, 0.07, rz, rz + 0.014,
                   "FurnDE_AnthraciteSteel", uv_scale=2.0)

    # --- Recessed dark front faceplate ---
    fp_y = 0.158
    im.box(-0.175, 0.175, 0.145, fp_y, 0.67, 1.42, "FurnDE_AnthraciteSteel", uv_scale=1.2)

    # --- LCD screen + instruction/keypad panel ---
    im.sign_face("+y", 0.0, fp_y + 0.004, 1.175, 0.30, 0.375, "FurnDE_ParkScreen")
    # Raised metallic screen bezel lips (top/bottom)
    im.box(-0.165, 0.165, fp_y, fp_y + 0.014, 1.385, 1.405, "GalvSteelDE", uv_scale=1.5)
    im.box(-0.165, 0.165, fp_y, fp_y + 0.014, 0.955, 0.972, "GalvSteelDE", uv_scale=1.5)

    # --- 3D coin slot bezel & ticket dispenser slot ---
    # Coin slot plate
    im.box(-0.13, -0.015, fp_y, fp_y + 0.016, 0.82, 0.92, "GalvSteelDE", uv_scale=1.5)
    im.box(-0.082, -0.062, fp_y + 0.016, fp_y + 0.022, 0.848, 0.898, "FurnDE_AnthraciteSteel")
    # Coin return cup
    im.box(-0.125, -0.025, fp_y, fp_y + 0.020, 0.705, 0.765, "FurnDE_AnthraciteSteel", uv_scale=1.5)
    # Ticket dispenser slot strip
    im.box(0.015, 0.135, fp_y, fp_y + 0.015, 0.705, 0.735, "GalvSteelDE", uv_scale=1.5)
    im.box(0.030, 0.120, fp_y + 0.015, fp_y + 0.019, 0.713, 0.727, "FurnDE_AnthraciteSteel")
    # Red cancel button on right of keypad area
    im.box(0.128, 0.162, fp_y, fp_y + 0.015, 0.868, 0.900, "FurnDE_RedReflective", uv_scale=2.0)

    # --- Solar panel cap (slanted toward sky/front + blue-dark PV cells) ---
    if with_solar:
        # Sloped wedge roof from back (y=-0.155, z=1.46) up to front lip (y=+0.165, z=1.60)
        xw = 0.222
        yb, zb = -0.155, 1.46
        yf, zf = 0.165, 1.595
        # Frame wedge skirt sides (anthracite)
        im.quad_out((-xw, yb, zb), (xw, yb, zb), (xw, yf, zf), (-xw, yf, zf),
                    "FurnDE_AnthraciteSteel", (0.0, 0.0, 1.44))
        im.quad_out((-xw, yb, 1.46), (-xw, yf, 1.46), (-xw, yf, zf), (-xw, yb, zb),
                    "FurnDE_AnthraciteSteel", (0.0, 0.0, 1.46))
        im.quad_out((xw, yb, 1.46), (xw, yf, 1.46), (xw, yf, zf), (xw, yb, zb),
                    "FurnDE_AnthraciteSteel", (0.0, 0.0, 1.46))
        im.quad_out((-xw, yf, 1.46), (xw, yf, 1.46), (xw, yf, zf), (-xw, yf, zf),
                    "FurnDE_AnthraciteSteel", (0.0, 0.0, 1.50))
        # Solar cell surface (facing up/front) with correct readable UV: viewer front-left? +Y faces viewer: U along -X, V up along slope
        eps = 0.008
        x0s, x1s = -xw + 0.018, xw - 0.018
        y0s, y1s = yb + 0.022, yf - 0.022
        z0s = zb + (zf - zb) * ((y0s - yb) / (yf - yb)) + 0.008
        z1s = zb + (zf - zb) * ((y1s - yb) / (yf - yb)) + 0.008
        im.add_face(
            ((x0s, y0s, z0s), (x1s, y0s, z0s), (x1s, y1s, z1s), (x0s, y1s, z1s)),
            "FurnDE_SolarPanel",
            uvs=((0.0, 0.0), (1.5, 0.0), (1.5, 1.4), (0.0, 1.4)))
        # Aluminum corner rails around solar panel
        im.box(-xw, xw, yf - 0.018, yf, zf - 0.016, zf + 0.006, "GalvSteelDE", uv_scale=1.5)
        im.box(-xw, xw, yb, yb + 0.018, zb - 0.006, zb + 0.016, "GalvSteelDE", uv_scale=1.5)
    else:
        im.box(-0.21, 0.21, -0.15, 0.15, cz1, cz1 + 0.045, "FurnDE_AnthraciteSteel", uv_scale=1.0)

    # --- Iconic blue `P` Parkscheinautomat badge on short mast above cap (two-sided) ---
    mast_z0 = 1.57
    mast_z1 = 1.72
    im.cyl_z(0.0, 0.0, mast_z0, mast_z1, 0.022, 0.022, "GalvSteelDE", segs=8,
             cap_top=True, cap_bottom=False)
    pz_c = 1.89
    p_half = 0.185
    im.box(-p_half, p_half, -0.016, 0.016, pz_c - p_half, pz_c + p_half,
           "FurnDE_AnthraciteSteel", uv_scale=1.0)
    im.sign_face("+y", 0.0, 0.018, pz_c, p_half * 2.0, p_half * 2.0, "FurnDE_PSign")
    im.sign_face("-y", 0.0, -0.018, pz_c, p_half * 2.0, p_half * 2.0, "FurnDE_PSign")
    # Small blue top cap on P sign
    im.box(-p_half - 0.008, p_half + 0.008, -0.022, 0.022, pz_c + p_half, pz_c + p_half + 0.018,
           "FurnDE_ParkBlue", uv_scale=1.0)

    im.emit(scene, wx, wz, base_y, yaw)
    _register_prop(scene, wx, wz, base_y, "parking_meter_de", 0.44, 0.38, 2.10, yaw,
                   add_collider=add_collider)
    return {"kind": "parking_meter_de", "base_y": base_y, "min_z": im.min_z,
            "tris": im.tri_count(), "height": 2.10}


# ==============================================================================
# Public exports & MapScene method binding (new names only; no existing edits)
# ==============================================================================

def attach_furniture_methods():
    """Bind the 8 German street furniture builders onto MapScene (safe to call repeatedly)."""
    mapping = {
        "add_baunatal_bus_shelter": add_baunatal_bus_shelter,
        "add_nvv_stop_pylon": add_nvv_stop_pylon,
        "add_deutsche_post_box": add_deutsche_post_box,
        "add_glass_recycling_bank": add_glass_recycling_bank,
        "add_german_park_bench": add_german_park_bench,
        "add_hex_concrete_planter": add_hex_concrete_planter,
        "add_stvo_bollard": add_stvo_bollard,
        "add_parking_meter_de": add_parking_meter_de,
    }
    for name, fn in mapping.items():
        if not hasattr(MapScene, name):
            setattr(MapScene, name, fn)


attach_furniture_methods()

__all__ = [
    "add_baunatal_bus_shelter",
    "add_nvv_stop_pylon",
    "add_deutsche_post_box",
    "add_glass_recycling_bank",
    "add_german_park_bench",
    "add_hex_concrete_planter",
    "add_stvo_bollard",
    "add_parking_meter_de",
    "attach_furniture_methods",
    "SOLID_MATS",
]
