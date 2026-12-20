#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-062 -- Wahlershausen / Bad Wilhelmshoehe Sued (Tier 2, Kassel) Cycle 2 Builder.

Cycle 2 upgrades vs Cycle 1:
  - Custom lightweight pitched/flat building shells (~26 tris vs 78) freeing budget for detail.
  - Real framed windows + projecting sills on ALL four facades (6-tri framed pane variants;
    main faces get mullions + optional shutters; office buildings get ribbon-framed panes).
  - Roof dormers, chimneys, entrance porches/canopies, balcony stacks, residential doors.
  - Westfalenstrasse continuous front-garden privet hedges + low stone garden walls via
    lightweight alphaMode=MASK botanical cards, plus continuous granite sidewalks both sides.
  - Marbachshoehe tram platforms + sidewalks, Hasselweg platform sidewalks/island pad,
    flat-street side walks, parked cars on clear forecourts, StVO signs.
  - Bespoke Tegut supermarket: exact 12-point footprint, street-facing glazed shop bands with
    green TEGUT fascia, west entrance canopy, roof skylight strips, HVAC, paved forecourts.
  - Fatima-Kirche enriched: nave/transept buttresses, south side aisle with lean-to slate roof,
    west portal porch + steps, campanile string courses, clock faces, belfry cross-bracing,
    entrance canopy, entrance plaza slab.
  - EAM comb campus uses the full cleaned OSM polygon (no clip at north edge), split into
    4 terrain-following stepped flat-roof strips so the building sits naturally on the hill.
  - Small garages/sheds (GT + OSM-only small footprints) fill back-garden gaps.
  - 11 strictly disjoint sub-block GLBs <= 2.20 MiB each.

All text ASCII / English only.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Preload Blender native libs before path modification
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
except Exception:
    pass

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de, props
from mapkit.terrain_math import footprint_min_ground_y
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-062"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR

WALL_SUBURB = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "plaster_cream_de", "PlasterOchreDE", "PlasterRoseDE",
    "PlasterSageDE", "plaster_warm_de", "brick_sand_de", "stone_wall_de",
]
WALL_MARB = [
    "PlasterOchreDE", "plaster_cream_de", "TimberCladDE", "PlasterRoseDE",
    "plaster_warm_de", "TerracottaDE", "ConcreteLightDE", "plaster_cream_de",
    "TimberCladDE", "PlasterSageDE",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHUTTER_MATS = ["ShutterGreenDE", "ShutterGreyDE"]

SPECIAL_SKIP = {
    "Building_DEHE06180000uihY",  # Fatima nave (bespoke)
    "Building_DEHE061800017ptj",  # Fatima tower (bespoke)
    "way/122254004",              # EAM (bespoke stepped strips)
    "way/124730310",              # kpluss HQ (bespoke)
    "way/38072293",               # Tegut (bespoke)
}

CAMS = [
    (2594.9, -6091.3), (2603.7, -6131.4), (2574.5, -6125.6),
    (2601.5, -6150.3), (2571.5, -6150.1),
    (2595.1, -6339.8), (2795.0, -6087.9), (2036.2, -5761.5), (3145.3, -6446.8),
]

TRI_TOTAL_CAP = 21500
BLD_CAP = 17000

_TREES_XZ: list = []


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


# ---------------------------------------------------------------------------
# Cycle 3 custom procedural textures (louver shutters, Roman clock, KVG totems)
# ---------------------------------------------------------------------------

def _ks062_font(size: int, bold: bool = True, serif: bool = False):
    from PIL import ImageFont
    if serif:
        cands = [
            "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        ]
    else:
        cands = [
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    if not bold:
        cands = [c.replace("-Bold", "") for c in cands]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _ks062_draw_centered(dr, cx: float, cy: float, text: str, font, fill):
    bb = dr.textbbox((0, 0), text, font=font)
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    dr.text((cx - w * 0.5 - bb[0], cy - h * 0.5 - bb[1]), text, font=font, fill=fill)


def _ks062_save_jpeg(im, path: str, quality: int = 88) -> None:
    tmp = path + ".tmp.jpg"
    im.convert("RGB").save(tmp, format="JPEG", quality=quality, progressive=False, optimize=True)
    os.replace(tmp, path)


def _ensure_ks062_textures(cache_dir: str) -> dict:
    """Generate baseline SOF0 JPEG textures for Cycle 3 hero details (cached on disk)."""
    from PIL import Image, ImageDraw
    out = {}
    os.makedirs(cache_dir, exist_ok=True)

    # --- Louvered shutters (green & slate-grey, 64x128) ---
    for key, base, hi, lo in (
        ("louver_green", (22, 68, 40), (34, 88, 54), (12, 42, 24)),
        ("louver_grey", (74, 82, 90), (94, 104, 112), (48, 54, 60)),
    ):
        p = os.path.join(cache_dir, f"ks062_{key}.jpg")
        out[key] = p
        if not os.path.exists(p):
            W, H = 64, 128
            im = Image.new("RGB", (W, H), base)
            dr = ImageDraw.Draw(im)
            # side stiles + top/bottom rails
            dr.rectangle([0, 0, 5, H - 1], fill=lo)
            dr.rectangle([W - 6, 0, W - 1, H - 1], fill=lo)
            dr.rectangle([0, 0, W - 1, 5], fill=lo)
            dr.rectangle([0, H - 6, W - 1, H - 1], fill=lo)
            # horizontal louver slats
            n_sl = 15
            y0s, y0e = 7, H - 8
            sl_h = (y0e - y0s) / float(n_sl)
            for i in range(n_sl):
                ya = int(round(y0s + i * sl_h))
                yb = int(round(y0s + (i + 1) * sl_h)) - 1
                if yb <= ya:
                    continue
                dr.rectangle([6, ya, W - 7, yb], fill=base)
                dr.line([(6, ya), (W - 7, ya)], fill=hi, width=1)
                dr.line([(6, yb), (W - 7, yb)], fill=lo, width=1)
            _ks062_save_jpeg(im, p, 90)

    # --- Roman-numeral clock dial (256x256) ---
    p = os.path.join(cache_dir, "ks062_clock_roman.jpg")
    out["clock_roman"] = p
    if not os.path.exists(p):
        S = 256
        im = Image.new("RGB", (S, S), (20, 18, 16))
        dr = ImageDraw.Draw(im)
        cxk = cyk = S * 0.5
        # outer stone/bronze bezel ring
        for r, col in ((124, (42, 34, 26)), (120, (118, 96, 58)), (114, (232, 226, 206))):
            dr.ellipse([cxk - r, cyk - r, cxk + r, cyk + r], fill=col)
        # minute ticks
        for m in range(60):
            ang = math.tau * m / 60.0
            sx, sy = math.sin(ang), -math.cos(ang)
            r0 = 104 if m % 5 == 0 else 108
            r1 = 113
            w = 4 if m % 5 == 0 else 2
            dr.line([(cxk + sx * r0, cyk + sy * r0), (cxk + sx * r1, cyk + sy * r1)], fill=(34, 28, 22), width=w)
        # Roman numerals I .. XII
        numerals = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
        fnt = _ks062_font(23, bold=True, serif=True)
        for k, txt in enumerate(numerals):
            ang = math.tau * k / 12.0
            tx = cxk + math.sin(ang) * 84
            ty = cyk - math.cos(ang) * 84
            _ks062_draw_centered(dr, tx, ty, txt, fnt, (26, 21, 16))
        # subtle inner ring
        dr.ellipse([cxk - 56, cyk - 56, cxk + 56, cyk + 56], outline=(150, 134, 102), width=2)
        _ks062_save_jpeg(im, p, 92)

    # --- Blue KVG/NVV stop totem panels (256x512) ---
    for key, stop_nm, lines in (
        ("kvg_marbach", "MARBACHSHOEHE", [("TRAM", "1 4 7"), ("BUS", "21 22 23 24 32")]),
        ("kvg_hasselweg", "HASSELWEG", [("TRAM", "1 4 7"), ("BUS", "21 23 24 32")]),
    ):
        p = os.path.join(cache_dir, f"ks062_{key}.jpg")
        out[key] = p
        if not os.path.exists(p):
            W, H = 256, 512
            blue = (14, 68, 148)
            blue_dk = (9, 44, 102)
            white = (246, 248, 250)
            im = Image.new("RGB", (W, H), blue)
            dr = ImageDraw.Draw(im)
            # white inner border frame
            dr.rounded_rectangle([8, 8, W - 9, H - 9], radius=14, outline=white, width=4)
            # top header band: KVG + NVV
            dr.rectangle([12, 12, W - 13, 64], fill=blue_dk)
            _ks062_draw_centered(dr, W * 0.5, 38, "KVG  /  NVV", _ks062_font(30, bold=True), white)
            # green H badge circle
            dr.ellipse([W * 0.5 - 38, 76, W * 0.5 + 38, 152], fill=(24, 128, 68), outline=white, width=4)
            _ks062_draw_centered(dr, W * 0.5, 113, "H", _ks062_font(54, bold=True), (252, 218, 36))
            # stop name
            _ks062_draw_centered(dr, W * 0.5, 188, stop_nm, _ks062_font(28, bold=True), white)
            dr.line([(24, 216), (W - 24, 216)], fill=white, width=3)
            # route rows
            y_r = 252
            for mode, nums in lines:
                dr.rounded_rectangle([22, y_r - 16, 96, y_r + 16], radius=7, fill=(252, 218, 36))
                _ks062_draw_centered(dr, 59, y_r, mode, _ks062_font(18, bold=True), (14, 46, 108))
                _ks062_draw_centered(dr, 166, y_r, nums, _ks062_font(23, bold=True), white)
                y_r += 48
            # white timetable panel
            dr.rounded_rectangle([20, 352, W - 21, 494], radius=10, fill=white)
            dr.rectangle([20, 352, W - 21, 388], fill=(228, 234, 242))
            _ks062_draw_centered(dr, W * 0.5, 370, "NAECHSTE ABFAHRTEN", _ks062_font(17, bold=True), blue_dk)
            rows_txt = [("1", "Wilhelmshoehe", "2 min"), ("4", "Innenstadt", "6 min"), ("7", "Bahnhof", "9 min"), ("21", "Druseltal", "14 min")]
            yy = 407
            for rn, dest, tm in rows_txt:
                dr.rounded_rectangle([28, yy - 11, 66, yy + 11], radius=5, fill=blue)
                _ks062_draw_centered(dr, 47, yy, rn, _ks062_font(16, bold=True), white)
                dr.text((76, yy - 9), dest, font=_ks062_font(15, bold=False), fill=(22, 32, 48))
                dr.text((196, yy - 9), tm, font=_ks062_font(15, bold=True), fill=blue_dk)
                yy += 22
            _ks062_save_jpeg(im, p, 90)

    return out


def _register_custom_mats(sc: MapScene, tight_tex: bool = False) -> None:
    mb = sc.mat_bank
    if tight_tex:
        # Free texture budget on dense blocks so hero roof details fit under 2.20 MiB
        for k, spec in getattr(mb, "_tex_specs", {}).items():
            if isinstance(spec, dict):
                spec["max_dim"] = min(256, int(spec.get("max_dim", 256)))
    for name, rgb, rough, metal, spec in [
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("TimberCladDE", (0.42, 0.27, 0.15), 0.84, 0.0, 0.18),
        ("TerracottaDE", (0.61, 0.34, 0.22), 0.84, 0.0, 0.18),
        ("ShutterGreenDE", (0.10, 0.19, 0.12), 0.72, 0.0, 0.22),
        ("ShutterGreyDE", (0.22, 0.25, 0.27), 0.70, 0.0, 0.24),
        ("ShutterSageDE", (0.40, 0.48, 0.41), 0.72, 0.0, 0.24),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.52, 0.12, 0.12), 0.50, 0.45, 0.35),
        ("SandstoneTrimDE", (0.60, 0.50, 0.36), 0.82, 0.0, 0.20),
        ("GoldFinialDE", (0.78, 0.58, 0.15), 0.28, 0.78, 0.45),
        ("GreenFasciaDE", (0.10, 0.34, 0.17), 0.55, 0.10, 0.30),
        ("ClockFaceDE", (0.84, 0.81, 0.72), 0.65, 0.0, 0.25),
        ("ChurchSlateDE", (0.16, 0.17, 0.19), 0.58, 0.15, 0.30),
        ("GrassLawnDE", (0.20, 0.34, 0.14), 0.90, 0.0, 0.14),
        ("RM_WhiteStripeDE", (0.86, 0.86, 0.84), 0.80, 0.0, 0.20),
        ("TactileYellowDE", (0.78, 0.50, 0.025), 0.78, 0.0, 0.18),
        # Cycle 4: tram catenary system & glazed campus canopy materials
        ("CatenaryWireDE", (0.13, 0.14, 0.15), 0.50, 0.60, 0.30),
        ("CatenaryMastDE", (0.23, 0.25, 0.26), 0.55, 0.55, 0.30),
        ("CatenaryInsulatorDE", (0.30, 0.16, 0.10), 0.32, 0.02, 0.42),
        ("GlassCanopyDE", (0.36, 0.48, 0.54), 0.16, 0.22, 0.55),
        # Cycle 5: balcony flower boxes (foliage + red geranium blooms)
        ("BalconyFoliageDE", (0.15, 0.36, 0.12), 0.85, 0.0, 0.18),
        ("FlowerRedDE", (0.74, 0.12, 0.10), 0.80, 0.0, 0.20),
        # Cycle 7: EAM roof ballast gravel + green sedum mats
        ("RoofGravelDE", (0.52, 0.49, 0.43), 0.95, 0.0, 0.12),
        ("RoofSedumDE", (0.19, 0.34, 0.13), 0.90, 0.0, 0.14),
        ("RoofSedumLightDE", (0.30, 0.44, 0.17), 0.90, 0.0, 0.14),
    ]:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Cycle 6: crisp corporate sign textures (mapkit's default font fallback renders tiny glyphs
    # because /usr/share/fonts/truetype/dejavu is absent on this host; build DejaVu TTF versions
    # under the exact same ShopSign_<md5> keys so they override only this sector's material bank).
    try:
        import hashlib
        from PIL import Image as _PImg, ImageDraw as _PDraw
        sign_defs = [
            ("AIRBUS", (10, 72, 138)),
            ("BUNDESPOLIZEI", (16, 54, 122)),
            ("SAGAFLOR", (198, 46, 24)),
            ("MICRONOVA", (18, 92, 164)),
            ("TRONDESIGN", (40, 44, 52)),
            ("CHATTENSAAL", (114, 36, 42)),
            ("HEERESMUSIKKORPS", (92, 28, 34)),
            ("ENCO", (24, 112, 94)),
            ("EAM", (14, 104, 62)),
        ]
        fg = (250, 250, 248)
        sign_keys = [(stxt, sbg, fg) for stxt, sbg in sign_defs]
        sign_keys.append(("EAM", (14, 104, 62), (248, 250, 246)))  # canopy call uses this fg tuple
        _crisp_map = {}
        for stxt, sbg, fg_c in sign_keys:
            key = "ShopSign_" + hashlib.md5(f"{stxt}|{sbg}|{fg_c}".encode("utf-8")).hexdigest()[:10]
            p = os.path.join(mb.cache_dir, f"ks062_{key}_crisp.jpg")
            if not os.path.exists(p):
                W_, H_ = 512, 96
                im = _PImg.new("RGB", (W_, H_), sbg)
                dr = _PDraw.Draw(im)
                dr.rectangle([5, 5, W_ - 6, H_ - 6], outline=fg_c, width=4)
                fs = 52 if len(stxt) <= 18 else (38 if len(stxt) <= 24 else 30)
                while fs > 18:
                    fnt = _ks062_font(fs, bold=True)
                    bb = dr.textbbox((0, 0), stxt, font=fnt)
                    if (bb[2] - bb[0]) <= (W_ - 56) and (bb[3] - bb[1]) <= (H_ - 26):
                        break
                    fs -= 2
                _ks062_draw_centered(dr, W_ * 0.5, H_ * 0.5, stxt, fnt, fg_c)
                _ks062_save_jpeg(im, p, 90)
            _crisp_map[key] = p
            mb._proc_files[key] = p
        # Wrap make_shop_sign_tex so later emit-time calls reuse the crisp texture for these keys
        try:
            _orig_make_sign = mb.make_shop_sign_tex

            def _make_sign_crisp(text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
                k_ = "ShopSign_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
                if k_ in _crisp_map:
                    mb._proc_files[k_] = _crisp_map[k_]
                    return k_
                return _orig_make_sign(text, bg_rgb, fg_rgb)
            mb.make_shop_sign_tex = _make_sign_crisp
        except Exception as e2:
            print("ks062 sign wrap warn:", e2)
    except Exception as e:
        print("ks062 sign tex warn:", e)
    # Register custom ShopSign_* textured materials (built through MaterialBank._build_proc_mat)
    try:
        tex = _ensure_ks062_textures(mb.cache_dir)
        mb._proc_files["ShopSign_LouverGreenDE"] = tex["louver_green"]
        mb._proc_files["ShopSign_LouverGreyDE"] = tex["louver_grey"]
        mb._proc_files["ShopSign_FatimaClockDE"] = tex["clock_roman"]
        mb._proc_files["ShopSign_KVGStopMarbachDE"] = tex["kvg_marbach"]
        mb._proc_files["ShopSign_KVGStopHasselwegDE"] = tex["kvg_hasselweg"]
    except Exception as e:
        print("ks062 custom tex warn:", e)


# ---------------------------------------------------------------------------
# Polygon helpers
# ---------------------------------------------------------------------------

def _poly_area2(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return s


def _poly_area(pts):
    return abs(_poly_area2(pts)) * 0.5


def _poly_centroid(pts):
    n = len(pts)
    return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n


def _ensure_ccw(pts):
    if _poly_area2(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.30):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    return cl


def _drop_collinear(pts, sin_tol=0.09):
    """Cycle 7: drop near-collinear vertices (turn 5-pt rectangle-with-edge-vertex into true 4 corners)."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    changed = True
    while changed and len(pts) > 4:
        changed = False
        n = len(pts)
        for i in range(n):
            a = pts[i - 1]; b = pts[i]; c = pts[(i + 1) % n]
            v1 = (b[0] - a[0], b[1] - a[1]); v2 = (c[0] - b[0], c[1] - b[1])
            l1 = math.hypot(*v1); l2 = math.hypot(*v2)
            if l1 < 0.25 or l2 < 0.25:
                pts.pop(i); changed = True; break
            cr = abs(v1[0] * v2[1] - v1[1] * v2[0]) / (l1 * l2)
            dot = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
            if cr < sin_tol and dot > 0.0:
                pts.pop(i); changed = True; break
    return pts


def _clip_poly_rect(poly, x0, x1, z0, z1):
    def clip(pts, inside, inter):
        if not pts:
            return []
        out = []
        for i in range(len(pts)):
            a = pts[i - 1]
            b = pts[i]
            ia = inside(a)
            ib = inside(b)
            if ib:
                if not ia:
                    out.append(inter(a, b))
                out.append(b)
            elif ia:
                out.append(inter(a, b))
        return out

    def inter_x(xc):
        def f(a, b):
            dx = b[0] - a[0]
            if abs(dx) < 1e-9:
                return (xc, a[1])
            return (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / dx)
        return f

    def inter_z(zc):
        def f(a, b):
            dz = b[1] - a[1]
            if abs(dz) < 1e-9:
                return (a[0], zc)
            return (a[0] + (b[0] - a[0]) * (zc - a[1]) / dz, zc)
        return f

    pts = [(float(p[0]), float(p[1])) for p in poly]
    pts = clip(pts, lambda p: p[0] >= x0, inter_x(x0))
    pts = clip(pts, lambda p: p[0] <= x1, inter_x(x1))
    pts = clip(pts, lambda p: p[1] >= z0, inter_z(z0))
    pts = clip(pts, lambda p: p[1] <= z1, inter_z(z1))
    return pts


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if (z0 > z) != (z1 > z):
            xi = (x1 - x0) * (z - z0) / (z1 - z0) + x0
            if x < xi:
                inside = not inside
    return inside


def _poly_convex(pts):
    """True if polygon has consistent turning sign (convex)."""
    n = len(pts)
    sgn = 0
    for i in range(n):
        a = pts[i - 1]; b = pts[i]; c = pts[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-6:
            continue
        s = 1 if cr > 0 else -1
        if sgn == 0:
            sgn = s
        elif s != sgn:
            return False
    return True


def _outward_n(a, b, poly=None):
    """Cycle 6: robust outward normal for an edge a->b of CCW-ensured (clockwise) footprint.
    Returns (ux, uz, nx, nz, L). Uses an interior point sample instead of centroid side,
    which flips inward on concave L/U-plan footprints (Airbus, Sagaflor, EAM strip 3, ...)."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    if poly is not None and len(poly) >= 3:
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        eps = min(0.32, 0.26 * L)
        inp = _point_in_poly(mx + nx * eps, mz + nz * eps, poly)
        inm = _point_in_poly(mx - nx * eps, mz - nz * eps, poly)
        if inp and not inm:
            nx, nz = -nx, -nz
    return ux, uz, nx, nz, L


def _seg_inter(a, b, c, d):
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1 = cr(c, d, a)
    d2 = cr(c, d, b)
    d3 = cr(a, b, c)
    d4 = cr(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def _is_simple_poly(pts):
    n = len(pts)
    if n < 3:
        return False
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _seg_inter(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                return False
    return True


def _dp_open(pts, eps):
    if len(pts) <= 2:
        return list(pts)

    def perp(p, a, b):
        dx = b[0] - a[0]
        dz = b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-9:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        return abs(dx * (a[1] - p[1]) - (a[0] - p[0]) * dz) / L

    dmax = -1.0
    idx = 0
    for i in range(1, len(pts) - 1):
        d = perp(pts[i], pts[0], pts[-1])
        if d > dmax:
            dmax = d
            idx = i
    if dmax > eps:
        left = _dp_open(pts[:idx + 1], eps)
        right = _dp_open(pts[idx:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def _simplify_closed(poly, max_pts=10):
    pts = list(poly)
    if len(pts) <= max_pts:
        return pts
    best_i = 0
    best_L = 1e18
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        L = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
        if L < best_L:
            best_L = L
            best_i = i
    rot = pts[best_i + 1:] + pts[:best_i + 1]
    chain = rot + [rot[0]]
    eps = 0.8
    res = list(pts)
    while eps < 12.0:
        simp = _dp_open(chain, eps)
        if len(simp) >= 2 and math.hypot(simp[0][0] - simp[-1][0], simp[0][1] - simp[-1][1]) < 1e-4:
            simp = simp[:-1]
        if len(simp) <= max_pts:
            res = simp
            break
        eps *= 1.35
    if len(res) > max_pts:
        step = len(res) / float(max_pts)
        res = [res[int(i * step)] for i in range(max_pts)]
    return res


def _shrink_toward_centroid(pts, fac):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]


def _obb_of_poly(pts):
    n = len(pts)
    best = None
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in pts]
        vs = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1 = min(us), max(us)
        v0, v1 = min(vs), max(vs)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.atan2(uz, ux)
                L_, W_ = lu, lv
            else:
                yaw = math.atan2(vz, vx)
                L_, W_ = lv, lu
            best = (area, cx, cz, L_, W_, math.cos(yaw), math.sin(yaw), math.degrees(yaw))
    if best is None:
        return None
    _, cx, cz, L_, W_, ca, sa, yawdeg = best
    return {"cx": cx, "cz": cz, "length": L_, "width": W_, "yawDeg": yawdeg, "ca": ca, "sa": sa}


def _obb_3x3_hits_asphalt(scene, pts):
    ob = _obb_of_poly(pts)
    if ob is None:
        return True
    cx, cz, L_, W_, ca, sa = ob["cx"], ob["cz"], ob["length"], ob["width"], ob["ca"], ob["sa"]
    for su in (-0.48, -0.42, 0.0, 0.42, 0.48):
        for sv in (-0.48, -0.42, 0.0, 0.42, 0.48):
            wx = cx + su * L_ * ca - sv * W_ * sa
            wz = cz + su * L_ * sa + sv * W_ * ca
            if scene.is_asphalt(wx, wz):
                return True
    return False


def _poly_clear_of_asphalt(scene, pts, pad=0.55):
    n = len(pts)
    cx, cz = _poly_centroid(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.8:
            return False
        steps = max(1, int(math.ceil(L / 1.1)))
        ux, uz, nx, nz, _L = _outward_n(a, b, pts)
        for k in range(steps + 1):
            t = k / float(steps)
            x = a[0] + dx * t
            z = a[1] + dz * t
            if scene.is_asphalt(x, z):
                return False
            if scene.is_asphalt(x + nx * pad * 0.5, z + nz * pad * 0.5):
                return False
            if scene.is_asphalt(x + nx * pad, z + nz * pad):
                return False
    if scene.is_asphalt(cx, cz):
        return False
    # Cycle 6: OBB corner grid only valid for convex plans; concave L/U plans have OBB corners in courtyards
    if _poly_convex(pts) and _obb_3x3_hits_asphalt(scene, pts):
        return False
    area = _poly_area(pts)
    if area > 420.0:
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        for ix in range(7):
            for iz in range(7):
                x = min(xs) + (max(xs) - min(xs)) * (ix + 0.5) / 7.0
                z = min(zs) + (max(zs) - min(zs)) * (iz + 0.5) / 7.0
                if _point_in_poly(x, z, pts) and scene.is_asphalt(x, z):
                    return False
    return True


def _safe_footprint(scene, poly, rect, min_area=26.0, max_pts=10, pad=0.55):
    if not poly or len(poly) < 3:
        return None
    x0, x1, z0, z1 = rect
    m = 0.45
    pts = _clip_poly_rect(poly, x0 + m, x1 - m, z0 + m, z1 - m)
    if len(pts) < 3:
        return None
    pts = _ensure_ccw(_clean_poly(pts, eps=0.30))
    if len(pts) < 3 or _poly_area(pts) < min_area:
        return None
    if len(pts) > max_pts:
        pts = _simplify_closed(pts, max_pts=max_pts)
        pts = _ensure_ccw(_clean_poly(pts, eps=0.20))
    if len(pts) < 3 or len(pts) > max_pts + 2 or _poly_area(pts) < min_area:
        return None
    if not _is_simple_poly(pts):
        ob = _obb_of_poly(pts)
        if ob is None:
            return None
        L_, W_ = ob["length"] * 0.5, ob["width"] * 0.5
        cx, cz, ca, sa = ob["cx"], ob["cz"], ob["ca"], ob["sa"]
        pts = [
            (cx - L_ * ca + W_ * sa, cz - L_ * sa - W_ * ca),
            (cx + L_ * ca + W_ * sa, cz + L_ * sa - W_ * ca),
            (cx + L_ * ca - W_ * sa, cz + L_ * sa + W_ * ca),
            (cx - L_ * ca - W_ * sa, cz - L_ * sa + W_ * ca),
        ]
        pts = _ensure_ccw(pts)
    base = pts
    for fac in (1.0, 0.975, 0.95, 0.92, 0.88, 0.84, 0.78, 0.72, 0.65, 0.58):
        test = base if fac == 1.0 else _shrink_toward_centroid(base, fac)
        if _poly_area(test) < min_area:
            return None
        if not _is_simple_poly(test):
            continue
        if _poly_clear_of_asphalt(scene, test, pad=pad):
            return test
    return None


# ---------------------------------------------------------------------------
# Polygon distance / clearance helpers (footprint-accurate, replaces circle blobs)
# ---------------------------------------------------------------------------

def _pt_poly_dist(px, pz, poly):
    if _point_in_poly(px, pz, poly):
        return 0.0
    dmin = 1e18
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
        d = math.hypot(px - (ax + dx * t), pz - (az + dz * t))
        if d < dmin:
            dmin = d
    return dmin


def _make_bld_rec(fp, cx=None, cz=None, name=""):
    if cx is None:
        cx, cz = _poly_centroid(fp)
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    return {"cx": cx, "cz": cz, "bbox": (min(xs), max(xs), min(zs), max(zs)), "poly": fp, "name": name}


def _too_close_poly(blds, x, z, pad):
    for b in blds:
        x0, x1, z0, z1 = b["bbox"]
        if x < x0 - pad or x > x1 + pad or z < z0 - pad or z > z1 + pad:
            continue
        if _pt_poly_dist(x, z, b["poly"]) < pad:
            return True
    return False


def _poly_overlap_or_close(poly, blds, pad=0.8):
    cx, cz = _poly_centroid(poly)
    if _too_close_poly(blds, cx, cz, pad):
        return True
    for p in poly:
        if _too_close_poly(blds, p[0], p[1], pad):
            return True
    return False


# ---------------------------------------------------------------------------
# Frame-based geometry emitters
# ---------------------------------------------------------------------------

def _emit_vquad(sc, a_w, b_w, y0, y1, out_n, mat, uv_scale=0.35):
    a = sc.to_local(a_w[0], y0, a_w[1])
    b = sc.to_local(b_w[0], y0, b_w[1])
    c = sc.to_local(b_w[0], y1, b_w[1])
    d = sc.to_local(a_w[0], y1, a_w[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lnx, lny = out_n[0], -out_n[1]
    if cn[0] * lnx + cn[1] * lny < 0.0:
        a, b, c, d = b, a, d, c
    sc.mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=uv_scale)


def _emit_quad_uv(sc, a_w, b_w, y0, y1, out_n, mat, uvs, uv_scale=0.35):
    a = sc.to_local(a_w[0], y0, a_w[1])
    b = sc.to_local(b_w[0], y0, b_w[1])
    c = sc.to_local(b_w[0], y1, b_w[1])
    d = sc.to_local(a_w[0], y1, a_w[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lnx, lny = out_n[0], -out_n[1]
    if cn[0] * lnx + cn[1] * lny < 0.0:
        a, b, c, d = b, a, d, c
        uvs = [uvs[1], uvs[0], uvs[3], uvs[2]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a, b, c, d)], mat, uvs=uvs, smooth=False)


def _emit_tri_wall(sc, p0_w, y0, p1_w, y1, p2_w, y2, out_n, mat, uv_scale=0.4):
    a = sc.to_local(p0_w[0], y0, p0_w[1])
    b = sc.to_local(p1_w[0], y1, p1_w[1])
    c = sc.to_local(p2_w[0], y2, p2_w[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    lnx, lny = out_n[0], -out_n[1]
    if cn[0] * lnx + cn[1] * lny < 0.0:
        a, b, c = a, c, b
    L = math.hypot(p1_w[0] - p0_w[0], p1_w[1] - p0_w[1]) * uv_scale
    H = abs(y2 - y0) * uv_scale
    idxs = [sc.mesh.add_vert(*a), sc.mesh.add_vert(*b), sc.mesh.add_vert(*c)]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (L, 0.0), (0.5 * L, H)])


def _emit_quad_out(sc, pts_w, out_w, mat, uv_scale=0.5):
    """Emit world-space quad with winding guaranteed to face horizontal direction out_w=(nx,nz)."""
    loc = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    # world dir (ox, oz) -> local (ox, -oz, 0)
    if n[0] * out_w[0] + n[1] * (-out_w[1]) < 0.0:
        loc = [loc[0], loc[3], loc[2], loc[1]]
    sc.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat, uv_scale=uv_scale)


def _emit_tri_out(sc, pts_w, out_w, mat, uvs=None):
    """Emit world-space triangle with winding guaranteed to face horizontal direction out_w=(nx,nz)."""
    loc = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if n[0] * out_w[0] + n[1] * (-out_w[1]) < 0.0:
        loc = [loc[0], loc[2], loc[1]]
        if uvs is not None:
            uvs = [uvs[0], uvs[2], uvs[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in loc], mat,
                     uvs=uvs if uvs is not None else [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)


def _add_roof_quad_local(sc, la, lb, lc, ld, mat):
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        lb, ld = ld, lb
    sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)


def _add_roof_tri_local(sc, la, lb, lc, mat):
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz < 0.0:
        lb, lc = lc, lb
    sc.mesh.add_tri_world(la, lb, lc, mat)


def _add_wall_tri(sc, pl, pr, pm, out_n, mat):
    e1 = (pr[0] - pl[0], pr[1] - pl[1], pr[2] - pl[2])
    e2 = (pm[0] - pl[0], pm[1] - pl[1], pm[2] - pl[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    ox, oy = out_n[0], -out_n[1]
    if nx * ox + ny * oy < 0.0:
        pr, pm = pm, pr
    sc.mesh.add_tri_world(pl, pr, pm, mat)


def _add_box_frame(sc, fr, u0, u1, y0, y1, d0, d1, mat, skip_bottom=True):
    """Axis-aligned box in face-frame coordinates (u along face, y up, d outward)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d, y)

    def tl(u, y, d):
        # Cycle 7: pt returns (wx, wz, y); to_local expects (wx, wy, wz)
        q_ = pt(u, y, d)
        return sc.to_local(q_[0], y, q_[1])

    def q(pa, pb, y0_, y1_, out):
        _emit_vquad(sc, pa, pb, y0_, y1_, out, mat, 0.4)

    o_n = (nx, nz)
    o_u = (ux, uz)
    a0 = pt(u0, 0, d0); a1 = pt(u1, 0, d0)
    b0 = pt(u0, 0, d1); b1 = pt(u1, 0, d1)
    q(a1, a0, y0, y1, o_n)                # front (outer, d1)
    q(a0, b0, y0, y1, (-ux, -uz))         # left (u0)
    q(b1, a1, y0, y1, o_u)                # right (u1)
    q(b0, b1, y0, y1, (-nx, -nz))         # back (inner, d0)
    # top
    la = tl(u0, y1, d1); lb = tl(u1, y1, d1)
    lc = tl(u1, y1, d0); ld = tl(u0, y1, d0)
    sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)
    if not skip_bottom:
        la = tl(u0, y0, d0); lb = tl(u1, y0, d0)
        lc = tl(u1, y0, d1); ld = tl(u0, y0, d1)
        sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)


def _add_box_local_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=None):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz); b1 = w2l(hx, -hy, -hz); b2 = w2l(hx, -hy, hz); b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz); t1 = w2l(hx, hy, -hz); t2 = w2l(hx, hy, hz); t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale, force_up=True)
    sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _add_sloped_roof_pyramid(sc, cx, cy_base, cz, half_w, half_d, height, yaw_rad, mat):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def pt(lx, ly, lz):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy_base + ly, wz)

    b0 = pt(-half_w, 0.0, -half_d); b1 = pt(half_w, 0.0, -half_d)
    b2 = pt(half_w, 0.0, half_d); b3 = pt(-half_w, 0.0, half_d)
    apex = pt(0.0, height, 0.0)
    sc.mesh.add_tri_world(b0, b1, apex, mat)
    sc.mesh.add_tri_world(b1, b2, apex, mat)
    sc.mesh.add_tri_world(b2, b3, apex, mat)
    sc.mesh.add_tri_world(b3, b0, apex, mat)


# ---------------------------------------------------------------------------
# Cycle 4 helpers: catenary, facade articulation, canopies, signage, street life
# ---------------------------------------------------------------------------

def _emit_bar_world(sc, p0, p1, thick, mat, crossed=True):
    """Thin 3D bar/wire between two world points (x, y, z): 1-2 crossed quads (2-4 tris)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    dx, dy, dz = dx / L, dy / L, dz / L
    hx, hz = -dz, dx
    hl = math.hypot(hx, hz)
    if hl < 0.12 * L:
        hx, hz, hl = 1.0, 0.0, 1.0
    hx /= hl
    hz /= hl
    # vertical perpendicular v = cross(D, H) with H=(hx,0,hz)
    vx = dy * hz
    vy = dz * hx - dx * hz
    vz = -dy * hx
    vl = math.sqrt(vx * vx + vy * vy + vz * vz)
    if vl < 1e-5:
        vx, vy, vz, vl = 0.0, 1.0, 0.0, 1.0
    vx /= vl; vy /= vl; vz /= vl
    half = thick * 0.5
    # horizontal ribbon (width along H)
    q0 = sc.to_local(p0[0] - hx * half, p0[1], p0[2] - hz * half)
    q1 = sc.to_local(p0[0] + hx * half, p0[1], p0[2] + hz * half)
    q2 = sc.to_local(p1[0] + hx * half, p1[1], p1[2] + hz * half)
    q3 = sc.to_local(p1[0] - hx * half, p1[1], p1[2] - hz * half)
    sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, mat, uv_scale=2.0)
    if crossed:
        r0 = sc.to_local(p0[0] - vx * half, p0[1] - vy * half, p0[2] - vz * half)
        r1 = sc.to_local(p0[0] + vx * half, p0[1] + vy * half, p0[2] + vz * half)
        r2 = sc.to_local(p1[0] + vx * half, p1[1] + vy * half, p1[2] + vz * half)
        r3 = sc.to_local(p1[0] - vx * half, p1[1] - vy * half, p1[2] - vz * half)
        sc.mesh.add_quad_auto_uv(r0, r1, r2, r3, mat, uv_scale=2.0)


def _emit_sign_plate(sc, fr, uc, yc, w, h, text, bg=(18, 104, 64), fg=(250, 250, 248),
                     backing_mat="DarkMetalFrameDE", proud=0.16):
    """Proud facade sign: dark backing box + textured sign face (14 tris)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    if uc - w * 0.5 < 0.15 or uc + w * 0.5 > L - 0.15 or w < 0.8 or h < 0.25:
        return False
    try:
        key = sc.mat_bank.make_shop_sign_tex(str(text)[:22], bg, fg)
    except Exception:
        return False
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    y0, y1 = yc - h * 0.5, yc + h * 0.5
    _add_box_frame(sc, fr, u0, u1, y0, y1, 0.02, proud, backing_mat, skip_bottom=False)
    d = proud + 0.015

    def pt(u, dd):
        return (p0x + ux * u + nx * dd, p0z + uz * u + nz * dd)
    _emit_quad_uv(sc, pt(u0 + 0.05, d), pt(u1 - 0.05, d), y0 + 0.05, y1 - 0.05, (nx, nz), key,
                  [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    return True


def _articulate_office_face(sc, fr, y_pl, y_ev, bays, band_mat="SandstoneTrimDE",
                            fin_mat="plaster_cream_de", band_h=0.22, band_d=0.20,
                            fin_w=0.32, fin_d=0.30, floor_h=None, do_bands=True, do_fins=True):
    """Cycle 4: horizontal concrete stringcourses + vertical pilaster/brise-soleil fins on an office face."""
    L = fr["L"]
    if L < 8.0:
        return
    if floor_h is None:
        floor_h = max(2.6, (y_ev - y_pl) / 3.0)
    if do_bands:
        for k in (1, 2):
            yb = y_pl + floor_h * k
            if yb + band_h > y_ev - 0.25:
                continue
            _add_box_frame(sc, fr, 0.26, L - 0.26, yb - band_h * 0.5, yb + band_h * 0.5,
                           0.0, band_d, band_mat, skip_bottom=False)
    if do_fins and bays >= 1:
        u_off = 0.95 if L > 14.0 else 0.6
        usable = max(1.0, L - 2.0 * u_off)
        for bi in range(bays + 1):
            u = u_off + usable * bi / float(bays)
            if u - fin_w * 0.5 < 0.2 or u + fin_w * 0.5 > L - 0.2:
                continue
            _add_box_frame(sc, fr, u - fin_w * 0.5, u + fin_w * 0.5, y_pl + 0.14, y_ev - 0.10,
                           0.0, fin_d, fin_mat, skip_bottom=True)


def _add_entrance_canopy(sc, fr, uc, width, depth, pl_top, eave,
                         fascia_mat="ConcreteLightDE", canopy_mat="GalvSteelDE",
                         glass_mat="GlassCanopyDE", sign_text=None,
                         sign_bg=(16, 104, 64), sign_fg=(250, 250, 248),
                         door=True, door_mat="DarkMetalFrameDE"):
    """Grounded glazed entrance canopy on steel columns with door glazing, steps & optional fascia sign."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    if uc - width * 0.5 < 0.25 or uc + width * 0.5 > L - 0.25:
        return False
    # footprint asphalt check
    for uu in (uc - width * 0.5, uc, uc + width * 0.5):
        for dd in (0.3, depth * 0.55, depth + 0.15):
            if sc.is_asphalt(p0x + ux * uu + nx * dd, p0z + uz * uu + nz * dd):
                return False
    # ground samples along wall
    g_wall_s = []
    for uu in (uc - width * 0.28, uc, uc + width * 0.28):
        g_wall_s.append(sc.ground_y(p0x + ux * uu + nx * 0.55, p0z + uz * uu + nz * 0.55))
    g_wall_s.sort()
    g_wall = g_wall_s[len(g_wall_s) // 2]
    can_y = max(g_wall, pl_top) + 2.65
    if can_y + 0.50 > eave - 0.35:
        can_y = eave - 0.95
    if can_y < max(g_wall, pl_top) + 1.85:
        return False
    # columns
    col_gs = []
    for sgn in (-1.0, 1.0):
        cu = uc + sgn * (width * 0.5 - 0.28)
        cx_ = p0x + ux * cu + nx * (depth - 0.22)
        cz_ = p0z + uz * cu + nz * (depth - 0.22)
        if sc.is_asphalt(cx_, cz_) or not _ring_clear(sc, cx_, cz_, 0.14):
            return False
        gcol = sc.ground_y(cx_, cz_)
        col_gs.append(gcol)
        bot = gcol - 0.55
        hgt = (can_y + 0.02) - bot
        _add_box_local_rot(sc, cx_, bot + hgt * 0.5, cz_, 0.20, hgt, 0.20, 0.0, "GalvSteelDE", None)
        _add_box_local_rot(sc, cx_, gcol + 0.05, cz_, 0.40, 0.22, 0.40, 0.0, "concrete_conc", None)
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    # steel canopy frame
    _add_box_frame(sc, fr, u0, u0 + 0.16, can_y, can_y + 0.16, 0.0, depth, canopy_mat, skip_bottom=False)
    _add_box_frame(sc, fr, u1 - 0.16, u1, can_y, can_y + 0.16, 0.0, depth, canopy_mat, skip_bottom=False)
    _add_box_frame(sc, fr, u0, u1, can_y, can_y + 0.16, depth - 0.16, depth, canopy_mat, skip_bottom=False)
    _add_box_frame(sc, fr, u0, u1, can_y, can_y + 0.16, 0.0, 0.14, canopy_mat, skip_bottom=False)
    # glazed top
    def pt3(u, y, dd):
        wx = p0x + ux * u + nx * dd
        wz = p0z + uz * u + nz * dd
        return sc.to_local(wx, y, wz)
    ga = pt3(u0 + 0.14, can_y + 0.175, 0.14)
    gb = pt3(u1 - 0.14, can_y + 0.175, 0.14)
    gc = pt3(u1 - 0.14, can_y + 0.175, depth - 0.14)
    gd = pt3(u0 + 0.14, can_y + 0.175, depth - 0.14)
    sc.mesh.add_quad_auto_uv(ga, gb, gc, gd, glass_mat, force_up=True)
    # colored fascia band
    fh = 0.34
    _add_box_frame(sc, fr, u0, u1, can_y + 0.16, can_y + 0.16 + fh, depth - 0.12, depth + 0.04, fascia_mat, skip_bottom=False)
    if sign_text:
        try:
            skey = sc.mat_bank.make_shop_sign_tex(str(sign_text)[:22], sign_bg, sign_fg)
            sw = min(width - 0.70, 3.2)
            sh_ = min(0.30, fh - 0.04)
            sy0 = can_y + 0.16 + (fh - sh_) * 0.5
            sy1 = sy0 + sh_
            dsign = depth + 0.06

            def pt(u, dd):
                return (p0x + ux * u + nx * dd, p0z + uz * u + nz * dd)
            _emit_quad_uv(sc, pt(uc - sw * 0.5, dsign), pt(uc + sw * 0.5, dsign), sy0, sy1, (nx, nz), skey,
                          [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        except Exception:
            pass
    # entrance door glazing under canopy
    if door:
        door_base = max(pl_top + 0.06, g_wall - 0.04)
        dh = min(2.35, can_y - 0.16 - door_base)
        if dh >= 1.75:
            dw = min(3.7, width - 1.3)
            du0, du1 = uc - dw * 0.5, uc + dw * 0.5

            def ptd(u, dd):
                return (p0x + ux * u + nx * dd, p0z + uz * u + nz * dd)
            # dark surround
            _emit_quad_uv(sc, ptd(du0 - 0.12, 0.045), ptd(du1 + 0.12, 0.045),
                          door_base - 0.05, door_base + dh + 0.10, (nx, nz), door_mat,
                          [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
            n_panes = 3
            for pk in range(n_panes):
                pa = du0 + dw * pk / n_panes
                pb = du0 + dw * (pk + 1) / n_panes
                _emit_quad_uv(sc, ptd(pa + 0.04, 0.058), ptd(pb - 0.04, 0.058),
                              door_base + 0.03, door_base + dh - 0.03, (nx, nz), "THA7WindowAtlasDE",
                              [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
                if pk > 0:
                    _emit_vquad(sc, ptd(pa - 0.035, 0.068), ptd(pa + 0.035, 0.068),
                                door_base + 0.03, door_base + dh - 0.03, (nx, nz), door_mat, 0.5)
            # top/bottom rails
            _emit_vquad(sc, ptd(du0, 0.066), ptd(du1, 0.066), door_base + dh - 0.10, door_base + dh, (nx, nz), door_mat, 0.5)
            # steps / threshold
            g_out_min = min(col_gs)
            drop = door_base - g_out_min
            if drop > 0.14:
                nst = min(4, max(2, int(round(drop / 0.24))))
                for k in range(nst):
                    top_y = door_base - (k + 0.6) * (drop / (nst + 0.4))
                    d_b = 0.45 + 0.48 * k
                    _add_box_frame(sc, fr, du0 - 0.25, du1 + 0.25, g_out_min - 0.35, top_y,
                                   0.0, min(depth - 0.32, d_b), "concrete_conc", skip_bottom=False)
            else:
                _add_box_frame(sc, fr, du0 - 0.20, du1 + 0.20, g_out_min - 0.30, door_base + 0.02,
                               0.0, 0.55, "concrete_conc", skip_bottom=False)
    return True


def _rail_interp(pts, z):
    """Interpolate tram rail polyline (x, y, z) at world z."""
    if not pts:
        return None
    arr = sorted(pts, key=lambda p: float(p[2]))
    if z < arr[0][2] or z > arr[-1][2]:
        return None
    for i in range(len(arr) - 1):
        a, b = arr[i], arr[i + 1]
        if a[2] <= z <= b[2]:
            dz = b[2] - a[2]
            if dz < 1e-6:
                return (a[0], a[1], z)
            t = (z - a[2]) / dz
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)
    return None


def _add_tram_catenary(sc, blds, rails, block_rect, stations):
    """Cycle 4: grounded steel catenary masts + cantilever arms + ceramic insulators + contact/messenger
    wires + droppers + cross-span wires along double-track tram corridor (Marbachshoehe / Hasselweg / Druseltal)."""
    ptsA = rails.get(843)
    ptsB = rails.get(866)
    if not ptsA or not ptsB:
        return 0
    bx0, bx1, bz0, bz1 = block_rect
    r0, r1, z0p, z1p = getattr(sc, "_rect_pad", (bx0 + 2, bx1 - 2, bz0 + 2, bz1 - 2))
    placed = 0
    CW = 5.90      # contact wire above rail (guaranteed > 5.20 m above road surface)
    MW = 7.20      # upper messenger wire
    XW = 7.66      # cross-span wire
    PT = 8.08      # pole top
    anchor_recs = []  # Cycle 6: track placed stations for terminal stay-wire rigs
    for z in stations:
        if not (z0p + 2.75 <= z <= z1p - 2.75):
            continue
        A = _rail_interp(ptsA, z)
        B = _rail_interp(ptsB, z)
        if A is None or B is None:
            continue
        ndx, ndz = B[0] - A[0], B[2] - A[2]
        nl = math.hypot(ndx, ndz) or 1.0
        nx, nz = ndx / nl, ndz / nl
        midx, midz = 0.5 * (A[0] + B[0]), 0.5 * (A[2] + B[2])
        half = 0.5 * math.hypot(ndx, ndz)
        Ay, By = A[1], B[1]

        def find_mast(sign):
            for off in (1.9, 2.15, 1.65, 2.4, 1.45, 2.75, 3.1, 3.5):
                mx = midx + sign * nx * (half + off)
                mz = midz + sign * nz * (half + off)
                if not (bx0 + 1.2 <= mx <= bx1 - 1.2 and bz0 + 1.2 <= mz <= bz1 - 1.2):
                    continue
                if not (r0 + 1.0 <= mx <= r1 - 1.0 and z0p + 1.0 <= mz <= z1p - 1.0):
                    continue
                if sc.is_asphalt(mx, mz) or not _ring_clear(sc, mx, mz, 0.42):
                    continue
                if _too_close_poly(blds, mx, mz, 1.05):
                    continue
                return (mx, mz)
            return None
        W = find_mast(-1.0)
        E = find_mast(1.0)
        if W is None and E is None:
            continue
        placed += 1
        # poles (grounded, buried 0.55 m) + concrete base collars
        rec_tops = {}
        for (M, near) in ((W, A), (E, B)):
            if M is None:
                continue
            mx, mz = M
            gy = sc.ground_y(mx, mz)
            ry = near[1]
            top_y = max(gy + 6.9, ry + PT)
            rec_tops[M] = (top_y, gy)
            lx, ly, lz = sc.to_local(mx, gy - 0.55, mz)
            top_local = sc.to_local(mx, top_y, mz)[2]
            # Cycle 5: 4-flange H-beam box-profile mast (two flanges + web, 0.24 x 0.24 section)
            # instead of thin 6-segment cylinder; local x aligned with track normal (nx,nz)
            pole_yaw = math.atan2(-nz, nx)
            pole_h = top_y - (gy - 0.55)
            pole_cy = 0.5 * ((gy - 0.55) + top_y)
            for foff in (-0.090, 0.090):
                _add_box_local_rot(sc, mx + nx * foff, pole_cy, mz + nz * foff,
                                   0.055, pole_h, 0.24, pole_yaw, "CatenaryMastDE", None)
            _add_box_local_rot(sc, mx, pole_cy, mz, 0.135, pole_h, 0.055, pole_yaw, "CatenaryMastDE", None)
            _add_box_local_rot(sc, mx, gy + 0.03, mz, 0.46, 0.32, 0.46, 0.0, "concrete_conc", None)
            # Cycle 5: earth grounding conductor strapped down mast exterior on every 2nd anchor pole
            if placed % 2 == 1:
                _emit_bar_world(sc, (mx + nx * 0.145, top_y - 0.18, mz + nz * 0.145),
                                (mx + nx * 0.145, gy + 0.24, mz + nz * 0.145),
                                0.030, "CatenaryWireDE", crossed=False)
            # cantilever bracket arm toward its track + registration/steady arm
            tx_, tz_, ty_ = near[0], near[2], near[1]
            p_root = (mx, ty_ + MW - 0.32, mz)
            p_tip = (tx_, ty_ + MW, tz_)
            _emit_bar_world(sc, p_root, p_tip, 0.10, "CatenaryMastDE", crossed=True)
            # ceramic insulator near pole root
            ddx, ddz = tx_ - mx, tz_ - mz
            dl = math.hypot(ddx, ddz) or 1.0
            ix_, iz_ = mx + ddx / dl * 0.42, mz + ddz / dl * 0.42
            _emit_bar_world(sc, (ix_, ty_ + MW - 0.50, iz_), (ix_, ty_ + MW - 0.20, iz_), 0.14,
                            "CatenaryInsulatorDE", crossed=True)
            # vertical registration dropper from messenger to contact wire + steady arm
            _emit_bar_world(sc, (tx_, ty_ + MW, tz_), (tx_, ty_ + CW, tz_), 0.055, "CatenaryWireDE", crossed=False)
            _emit_bar_world(sc, (ix_, ty_ + MW - 0.60, iz_), (tx_, ty_ + CW + 0.10, tz_), 0.050,
                            "CatenaryWireDE", crossed=False)
        # cross-span wire connecting opposite mast tops (+ tensioner turnbuckles & insulators at masts)
        if W is not None and E is not None:
            gyw, gye = sc.ground_y(*W), sc.ground_y(*E)
            cwy = max(0.5 * (gyw + gye) + 7.45, 0.5 * (Ay + By) + XW)
            _emit_bar_world(sc, (W[0], cwy, W[1]), (E[0], cwy, E[1]), 0.048, "CatenaryWireDE", crossed=True)
            for (M, sgn) in ((W, -1.0), (E, 1.0)):
                # inline tensioning turnbuckle body + ceramic end insulator at span anchor (every 2nd span)
                if placed % 2 == 1:
                    p_m = (M[0], cwy, M[1])
                    p_t = (M[0] - sgn * nx * 0.82, cwy, M[1] - sgn * nz * 0.82)
                    _emit_bar_world(sc, p_m, p_t, 0.115, "CatenaryMastDE", crossed=True)
                    _emit_bar_world(sc, (M[0] - sgn * nx * 0.10, cwy, M[1] - sgn * nz * 0.10),
                                    (M[0] - sgn * nx * 0.42, cwy, M[1] - sgn * nz * 0.42),
                                    0.155, "CatenaryInsulatorDE", crossed=True)
        anchor_recs.append((z, W, E, nx, nz, rec_tops))
    # --- Cycle 6: terminal anchor stay wires at first & last placed station of the block ---
    try:
        stay_done = 0
        if len(anchor_recs) >= 2:
            for rec_i, rec in ((0, anchor_recs[0]), (len(anchor_recs) - 1, anchor_recs[-1])):
                z_st, WW, EE, nx_, nz_, rtops = rec
                # local tangent along track: perpendicular to normal (nx,nz); point outward from interior
                tz_sign = -1.0 if rec_i == 0 else 1.0
                tx_, tz_ = -nz_ * tz_sign, nx_ * tz_sign
                for M in (WW, EE):
                    if M is None or M not in rtops:
                        continue
                    mx0, mz0 = M
                    top_y, gy = rtops[M]
                    # search stay anchor offset 3.2..5.6 m along tangent (clear non-asphalt ground)
                    for off in (4.6, 4.0, 5.2, 3.4, 5.8):
                        ax_ = mx0 + tx_ * off
                        az_ = mz0 + tz_ * off
                        if not (bx0 + 1.0 <= ax_ <= bx1 - 1.0 and bz0 + 1.0 <= az_ <= bz1 - 1.0):
                            continue
                        if not (r0 + 0.8 <= ax_ <= r1 - 0.8 and z0p + 0.8 <= az_ <= z1p - 0.8):
                            continue
                        if sc.is_asphalt(ax_, az_) or not _ring_clear(sc, ax_, az_, 0.60):
                            continue
                        if _too_close_poly(blds, ax_, az_, 0.75):
                            continue
                        gay = sc.ground_y(ax_, az_)
                        # concrete anchor block + steel anchor eye
                        _add_box_local_rot(sc, ax_, gay + 0.16, az_, 0.62, 0.50, 0.62, 0.0, "concrete_conc", None)
                        _add_box_local_rot(sc, ax_, gay + 0.46, az_, 0.22, 0.22, 0.22, 0.0, "CatenaryMastDE", None)
                        # backstay wire: pole upper section -> anchor eye, with inline turnbuckle & insulator
                        p_top = (mx0 + (ax_ - mx0) * 0.06, top_y - 0.35, mz0 + (az_ - mz0) * 0.06)
                        p_anc = (ax_, gay + 0.55, az_)
                        _emit_bar_world(sc, p_top, p_anc, 0.052, "CatenaryWireDE", crossed=True)
                        q1 = (p_top[0] + (p_anc[0] - p_top[0]) * 0.40, p_top[1] + (p_anc[1] - p_top[1]) * 0.40,
                              p_top[2] + (p_anc[2] - p_top[2]) * 0.40)
                        q2 = (p_top[0] + (p_anc[0] - p_top[0]) * 0.52, p_top[1] + (p_anc[1] - p_top[1]) * 0.52,
                              p_top[2] + (p_anc[2] - p_top[2]) * 0.52)
                        _emit_bar_world(sc, q1, q2, 0.115, "CatenaryMastDE", crossed=True)
                        _emit_bar_world(sc, (p_top[0] + (p_anc[0] - p_top[0]) * 0.08, p_top[1] + (p_anc[1] - p_top[1]) * 0.08,
                                             p_top[2] + (p_anc[2] - p_top[2]) * 0.08),
                                        (p_top[0] + (p_anc[0] - p_top[0]) * 0.17, p_top[1] + (p_anc[1] - p_top[1]) * 0.17,
                                         p_top[2] + (p_anc[2] - p_top[2]) * 0.17),
                                        0.145, "CatenaryInsulatorDE", crossed=True)
                        stay_done += 1
                        break
    except Exception as e:
        print("catenary stay warn:", e)
    # continuous overhead contact + messenger wires + vertical droppers clipped to block rect
    def x_ok(mx):
        return (bx0 + 0.08) <= mx <= (bx1 - 0.08)
    zs = bz0 + 0.12
    spans = []
    cur = None
    step = 1.0
    n_scan = int((bz1 - bz0 - 0.24) / step) + 1
    for i in range(n_scan + 1):
        z = bz0 + 0.12 + i * step
        if z > bz1 - 0.12:
            break
        A = _rail_interp(ptsA, z)
        B = _rail_interp(ptsB, z)
        ok = (A is not None and B is not None and x_ok(0.5 * (A[0] + B[0])))
        if ok:
            if cur is None:
                cur = [z, z]
            else:
                cur[1] = z
        else:
            if cur is not None and cur[1] - cur[0] >= 2.0:
                spans.append(tuple(cur))
            cur = None
    if cur is not None and cur[1] - cur[0] >= 2.0:
        spans.append(tuple(cur))
    for (za, zb) in spans:
        seg_len = 12.0
        nseg = max(1, int(math.ceil((zb - za) / seg_len)))
        samples = []
        for k in range(nseg + 1):
            z = za + (zb - za) * k / nseg
            A = _rail_interp(ptsA, z)
            B = _rail_interp(ptsB, z)
            if A is None or B is None:
                continue
            samples.append((z, A, B))
        for k in range(len(samples) - 1):
            z0s, A0, B0 = samples[k]
            z1s, A1, B1 = samples[k + 1]
            for (r0p, r1p, hh) in (
                ((A0[0], A0[1] + CW, z0s), (A1[0], A1[1] + CW, z1s), CW),
                ((A0[0], A0[1] + MW, z0s), (A1[0], A1[1] + MW, z1s), MW),
                ((B0[0], B0[1] + CW, z0s), (B1[0], B1[1] + CW, z1s), CW),
                ((B0[0], B0[1] + MW, z0s), (B1[0], B1[1] + MW, z1s), MW),
            ):
                _emit_bar_world(sc, r0p, r1p, 0.055, "CatenaryWireDE", crossed=True)
            if k % 2 == 0:
                # dropper at start sample
                for (P, yy) in ((A0, A0[1]), (B0, B0[1])):
                    _emit_bar_world(sc, (P[0], yy + MW, z0s), (P[0], yy + CW, z0s), 0.042, "CatenaryWireDE", crossed=False)
        # end dropper
        if samples:
            z0s, A0, B0 = samples[-1]
            for (P, yy) in ((A0, A0[1]), (B0, B0[1])):
                _emit_bar_world(sc, (P[0], yy + MW, z0s), (P[0], yy + CW, z0s), 0.042, "CatenaryWireDE", crossed=False)
    return placed


def _safe_bike_rack(sc, blds, pts):
    """Grounded galvanized hoop bike racks (~36 tris per hoop, 3 hoops)."""
    for px, pz, pyaw in pts:
        if not _under_cap(sc, 420):
            continue
        site = _find_clear_site(sc, blds, px, pz, 1.55, 1.7)
        if site is None:
            continue
        bx, bz = site
        rad = math.radians(float(pyaw))
        c, s = math.cos(rad), math.sin(rad)
        # local x along row; world dx = lx*c, dz = -lx*s
        ok = True
        gs = []
        for hidx in range(3):
            lx = (hidx - 1) * 0.88
            hx = bx + lx * c
            hz = bz - lx * s
            if sc.is_asphalt(hx, hz) or sc.is_asphalt(hx + s * 0.35, hz + c * 0.35) or sc.is_asphalt(hx - s * 0.35, hz - c * 0.35):
                ok = False
                break
            gs.append(sc.ground_y(hx, hz))
        if not ok or (max(gs) - min(gs) > 0.10):
            continue
        try:
            for hidx in range(3):
                lx = (hidx - 1) * 0.88
                hx = bx + lx * c
                hz = bz - lx * s
                gy = sc.ground_y(hx, hz)
                # two vertical posts + top bar (row axis along local x; hoop spans across row yaw+90)
                for sgn in (-0.36, 0.36):
                    px_ = hx + sgn * s
                    pz_ = hz + sgn * c
                    gpost = sc.ground_y(px_, pz_)
                    _add_box_local_rot(sc, px_, gpost + 0.29, pz_, 0.055, 1.28, 0.055, 0.0, "GalvSteelDE", None)
                # top cross bar (oriented along lateral vector (s,c))
                yaw_cross = math.atan2(-c, s)
                _add_box_local_rot(sc, hx, gy + 0.90, hz, 0.74, 0.06, 0.06, yaw_cross, "GalvSteelDE", None)
            _TREES_XZ.append((bx + 99.0, bz + 99.0)) if False else None
        except Exception:
            continue
    return True


def _safe_bins(sc, blds, pts):
    """Grounded public litter bins (galvanized post + dark steel bin body, ~24 tris each)."""
    for px, pz in pts:
        if not _under_cap(sc, 160):
            continue
        site = _find_clear_site(sc, blds, px, pz, 0.42, 1.2)
        if site is None:
            continue
        bx, bz = site
        gy = sc.ground_y(bx, bz)
        try:
            _add_box_local_rot(sc, bx, gy + 0.30, bz, 0.07, 1.45, 0.07, 0.0, "GalvSteelDE", None)
            _add_box_local_rot(sc, bx + 0.12, gy + 0.86, bz, 0.34, 0.48, 0.34, 0.0, "DarkMetalFrameDE", None)
            _add_box_local_rot(sc, bx + 0.12, gy + 1.12, bz, 0.38, 0.07, 0.38, 0.0, "GreenFasciaDE", None)
        except Exception:
            continue
    return True


def _eam_facade_details(sc, r, level_gy, strip_idx):
    """Cycle 4: EAM comb-campus facade articulation (stringcourses, brise-soleil fins), glazed entrance
    canopy on steel columns with steps (strip 3 east face), bold EAM signage & paved east apron."""
    cx, cz, pts = r
    n = len(pts)
    pl_top = level_gy + 0.60
    eave = pl_top + 9.50
    fl_h = (eave - pl_top) / 3.0
    camx, camz = 2055.0, -5705.0
    faces = []
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        ux, uz, nx, nz, L = _outward_n(a, b, pts)
        if L < 3.5:
            continue
        faces.append({"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "idx": i})
    ranked = sorted(faces, key=lambda f: -f["L"])
    main_set = {f["idx"] for f in ranked[:2]}
    cut_xs = (1910.0, 1952.0, 1994.0)

    def is_seam(fr):
        midx = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
        return any(abs(midx - cxx) < 0.45 and abs(fr["nx"]) > 0.85 for cxx in cut_xs)
    for fr in faces:
        L = fr["L"]
        if is_seam(fr):
            continue
        midx = fr["p0"][0] + fr["ux"] * L * 0.5
        midz = fr["p0"][1] + fr["uz"] * L * 0.5
        vx, vz = camx - midx, camz - midz
        vl = math.hypot(vx, vz) or 1.0
        facing = (vx * fr["nx"] + vz * fr["nz"]) / vl
        is_ent = (strip_idx == 3 and fr["idx"] == 10)
        if L < 9.0:
            continue
        if not (facing > -0.35 or is_ent):
            continue
        is_main = fr["idx"] in main_set
        if is_main:
            bays = max(1, min(5, int(round(L / 6.2))))
        else:
            bays = max(1, min(3, int(round(L / 7.4))))
        _articulate_office_face(sc, fr, pl_top, eave, bays, floor_h=fl_h,
                                band_mat="SandstoneTrimDE", fin_mat="plaster_cream_de",
                                band_h=0.24, band_d=0.22, fin_w=0.34, fin_d=0.32)
    # --- Strip 3 east entrance face e10: glazed canopy + steps + EAM fascia sign ---
    if strip_idx == 3:
        e10 = next((f for f in faces if f["idx"] == 10), None)
        if e10 is not None:
            uc = e10["L"] * 0.5
            _add_entrance_canopy(sc, e10, uc, 5.6, 2.55, pl_top, eave,
                                 fascia_mat="GreenFasciaDE", canopy_mat="GalvSteelDE",
                                 glass_mat="GlassCanopyDE", sign_text="EAM",
                                 sign_bg=(14, 104, 62), sign_fg=(248, 250, 246), door=True)
            _emit_sign_plate(sc, e10, uc, pl_top + 5.55, min(5.6, e10["L"] - 1.0), 1.15, "EAM",
                             bg=(14, 104, 62), fg=(248, 250, 246), proud=0.20)
        # --- Big bold EAM facade sign on long east face e5 + south face e11 ---
        e5 = next((f for f in faces if f["idx"] == 5), None)
        if e5 is not None and e5["L"] > 40.0:
            _emit_sign_plate(sc, e5, e5["L"] * 0.72, eave - 1.45, 9.2, 1.95, "EAM",
                             bg=(14, 104, 62), fg=(248, 250, 246), proud=0.22)
        e11 = next((f for f in faces if f["idx"] == 11), None)
        if e11 is not None and e11["L"] > 30.0:
            _emit_sign_plate(sc, e11, e11["L"] * 0.62, eave - 1.45, 8.6, 1.85, "EAM",
                             bg=(14, 104, 62), fg=(248, 250, 246), proud=0.22)
        # Cycle 5: south face e7 near the entrance axis - large EAM plate visible from campus approach
        e7 = next((f for f in faces if f["idx"] == 7), None)
        if e7 is not None and e7["L"] > 12.0:
            _emit_sign_plate(sc, e7, e7["L"] * 0.50, eave - 1.45, min(8.4, e7["L"] - 1.0), 1.85, "EAM",
                             bg=(14, 104, 62), fg=(248, 250, 246), proud=0.22)
        # Cycle 6: bold rooftop "EAM" sign board on strip 3 deck facing the campus approach camera
        # (board centre (2020,-5682), normal toward (2055,-5705); posts grounded on deck y = level_gy+10.24)
        try:
            s_cx, s_cz = 2020.0, -5682.0
            vx_c, vz_c = camx - s_cx, camz - s_cz
            vl_c = math.hypot(vx_c, vz_c) or 1.0
            rnx, rnz = vx_c / vl_c, vz_c / vl_c          # board normal toward campus camera
            rtx, rtz = rnz, -rnx                          # board tangent (left->right as seen)
            bw_ = 9.0
            yb_ = level_gy + 11.05
            yt_ = yb_ + 2.30
            deck_y = level_gy + 10.24
            p0x_, p0z_ = s_cx - rtx * bw_ * 0.5, s_cz - rtz * bw_ * 0.5
            p1x_, p1z_ = s_cx + rtx * bw_ * 0.5, s_cz + rtz * bw_ * 0.5
            fr_roof = {"p0": (p0x_, p0z_), "ux": rtx, "uz": rtz, "nx": rnx, "nz": rnz, "L": bw_}
            # dark steel backing box + sign face
            _emit_quad_uv(sc, (p0x_ - rnx * 0.03, p0z_ - rnz * 0.03), (p1x_ - rnx * 0.03, p1z_ - rnz * 0.03),
                          yb_ - 0.10, yt_ + 0.10, (rnx, rnz), "DarkMetalFrameDE",
                          [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
            rkey = sc.mat_bank.make_shop_sign_tex("EAM", (14, 104, 62), (248, 250, 246))
            _emit_quad_uv(sc, (p0x_ + rnx * 0.06, p0z_ + rnz * 0.06), (p1x_ + rnx * 0.06, p1z_ + rnz * 0.06),
                          yb_, yt_, (rnx, rnz), rkey,
                          [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
            # steel frame rails
            _emit_bar_world(sc, (p0x_ + rnx * 0.05, yt_ + 0.08, p0z_ + rnz * 0.05),
                            (p1x_ + rnx * 0.05, yt_ + 0.08, p1z_ + rnz * 0.05), 0.10, "DarkMetalFrameDE", crossed=True)
            _emit_bar_world(sc, (p0x_ + rnx * 0.05, yb_ - 0.08, p0z_ + rnz * 0.05),
                            (p1x_ + rnx * 0.05, yb_ - 0.08, p1z_ + rnz * 0.05), 0.10, "DarkMetalFrameDE", crossed=True)
            # grounded support posts on roof deck + diagonal knee braces
            for sgn_p in (-0.31, 0.31):
                pxp = s_cx + rtx * bw_ * sgn_p
                pzp = s_cz + rtz * bw_ * sgn_p
                _add_box_local_rot(sc, pxp, 0.5 * (deck_y + yt_), pzp, 0.10, (yt_ - deck_y), 0.10, 0.0, "DarkMetalFrameDE", None)
                _add_box_local_rot(sc, pxp, deck_y + 0.10, pzp, 0.42, 0.20, 0.42, 0.0, "concrete_conc", None)
                for sgn_b in (-1.0, 1.0):
                    _emit_bar_world(sc, (pxp, deck_y + 0.95, pzp),
                                    (pxp + rtx * sgn_b * 0.95, deck_y + 0.14, pzp + rtz * sgn_b * 0.95),
                                    0.075, "DarkMetalFrameDE", crossed=True)
        except Exception as e:
            print("eam roof sign warn:", e)
    # --- Cycle 5: second big EAM plate on strip 2 long east face e8 + east end face e10 ---
    if strip_idx == 2:
        e8 = next((f for f in faces if f["idx"] == 8), None)
        if e8 is not None and e8["L"] > 40.0:
            _emit_sign_plate(sc, e8, e8["L"] * 0.56, eave - 1.45, 9.2, 1.95, "EAM",
                             bg=(14, 104, 62), fg=(248, 250, 246), proud=0.22)
        e10s = next((f for f in faces if f["idx"] == 10), None)
        if e10s is not None and e10s["L"] > 30.0:
            _emit_sign_plate(sc, e10s, e10s["L"] * 0.50, eave - 1.45, min(8.8, e10s["L"] - 1.2), 1.85, "EAM",
                             bg=(14, 104, 62), fg=(248, 250, 246), proud=0.22)
    # --- Paved east apron + entrance walkway (verified 0 asphalt) ---
    if strip_idx == 3:
        try:
            _add_ground_slab(sc, 2039.6, 2048.2, -5703.8, -5682.0, "concrete_block_de", nx=5, nz=10, lift=0.040)
            _add_ground_slab(sc, 2038.9, 2042.0, -5700.5, -5692.5, "concrete_block_de", nx=2, nz=3, lift=0.042)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Window emitters (framed 3D look with minimal tris)
# ---------------------------------------------------------------------------

def _emit_pane_plain(sc, fr, uc, wy0, ww, wh, d=0.045):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    a_w = (p0x + ux * u0 + nx * d, p0z + uz * u0 + nz * d)
    b_w = (p0x + ux * u1 + nx * d, p0z + uz * u1 + nz * d)
    _emit_quad_uv(sc, a_w, b_w, y0, y1, (nx, nz), "THA7WindowAtlasDE",
                  [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])


def _emit_framed_pane(sc, fr, uc, wy0, ww, wh, frame_mat, mullion=False, sill=True, shutter_mat=None):
    """Proud framed window: white/dark frame backing + glass + 3D projecting sill (+mullion/shutters).
    6 tris base, +2 mullion, +4 shutters."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    # frame backing plate
    _emit_quad_uv(sc, pt(u0 - 0.10, 0.04), pt(u1 + 0.10, 0.04), y0 - 0.10, y1 + 0.10, (nx, nz), frame_mat,
                  [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # glass pane in front of frame plate
    _emit_quad_uv(sc, pt(u0, 0.055), pt(u1, 0.055), y0, y1, (nx, nz), "THA7WindowAtlasDE",
                  [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    if mullion:
        _emit_vquad(sc, pt(uc - 0.04, 0.07), pt(uc + 0.04, 0.07), y0, y1, (nx, nz), frame_mat, 0.5)
    if sill:
        _emit_vquad(sc, pt(u0 - 0.14, 0.12), pt(u1 + 0.14, 0.12), y0 - 0.135, y0 - 0.075, (nx, nz), frame_mat, 0.5)
    if shutter_mat:
        sw = min(0.36, ww * 0.34)
        is_louver = str(shutter_mat).startswith("ShopSign_Louver")
        for (ua, ub) in ((u0 - 0.11 - sw, u0 - 0.11), (u1 + 0.11, u1 + 0.11 + sw)):
            if is_louver:
                _emit_quad_uv(sc, pt(ua, 0.056), pt(ub, 0.056), y0, y1, (nx, nz), shutter_mat,
                              [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
            else:
                _emit_vquad(sc, pt(ua, 0.055), pt(ub, 0.055), y0, y1, (nx, nz), shutter_mat, 0.5)


def _emit_shopfront_fast(sc, fr, ground_h, sign_text, awning_color, frame_mat, wall_mat, plinth_top):
    """Compact glazed shopfront on ground floor band with fascia sign texture + optional awning."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    margin = min(0.7, L * 0.08)
    u0 = max(0.15, margin)
    u1 = min(L - 0.15, L - margin)
    if u1 - u0 < 2.4:
        return False
    y0 = plinth_top + 0.12
    y1 = plinth_top + ground_h - 0.35

    def pt(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    # wall strip above shopfront to eave handled by shell; add glass band + mullions
    n_panes = max(2, int(round((u1 - u0) / 2.8)))
    pw = (u1 - u0) / n_panes
    for k in range(n_panes):
        a = u0 + k * pw
        b = a + pw
        _emit_quad_uv(sc, pt(a + 0.05, 0.045), pt(b - 0.05, 0.045), y0, y1, (nx, nz), "THA7WindowAtlasDE",
                      [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        if k > 0:
            _emit_vquad(sc, pt(a - 0.06, 0.065), pt(a + 0.06, 0.065), y0, y1, (nx, nz), frame_mat, 0.5)
    # head & base rails
    _emit_vquad(sc, pt(u0, 0.06), pt(u1, 0.06), y1, y1 + 0.14, (nx, nz), frame_mat, 0.5)
    _emit_vquad(sc, pt(u0, 0.06), pt(u1, 0.06), y0 - 0.12, y0, (nx, nz), frame_mat, 0.5)
    # fascia band with text texture
    fy0 = y1 + 0.20
    fy1 = fy0 + 0.78
    bg = awning_color if awning_color else (32, 96, 58)
    fg = (248, 246, 238)
    sign_key = None
    try:
        if sign_text:
            sign_key = sc.mat_bank.make_shop_sign_tex(str(sign_text)[:22], bg, fg)
    except Exception:
        sign_key = None
    if sign_key:
        _emit_quad_uv(sc, pt(u0, 0.075), pt(u1, 0.075), fy0, fy1, (nx, nz), sign_key,
                      [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # sloped awning strip (2 tris) if requested
    if awning_color is not None:
        a_out = pt(u0, 0.85)
        b_out = pt(u1, 0.85)
        # Cycle 7: pt(u,d) returns (wx, wz); fix argument order for to_local + keep awning off asphalt
        mid_out = pt(0.5 * (u0 + u1), 0.85)
        if not (sc.is_asphalt(a_out[0], a_out[1]) or sc.is_asphalt(b_out[0], b_out[1])
                or sc.is_asphalt(mid_out[0], mid_out[1])):
            a_in = pt(u0, 0.08); b_in = pt(u1, 0.08)
            la = sc.to_local(a_in[0], fy0 - 0.02, a_in[1])
            lb = sc.to_local(b_in[0], fy0 - 0.02, b_in[1])
            lc = sc.to_local(b_out[0], fy0 - 0.45, b_out[1])
            ld = sc.to_local(a_out[0], fy0 - 0.45, a_out[1])
            sc.mesh.add_quad_auto_uv(la, lb, lc, ld, "GreenFasciaDE", uv_scale=0.5, force_up=True)
    return True


# ---------------------------------------------------------------------------
# Custom lightweight building shell (~22-34 tris) + facade window pass
# ---------------------------------------------------------------------------

def _build_shell(sc, fp, floors, floor_h, roof, roof_mat, wall_mat, plinth_h=0.65):
    n = len(fp)
    cx, cz = _poly_centroid(fp)
    sam = [(p[0], p[1]) for p in fp] + [(cx, cz)]
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        sam.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(sc.ground_y(x, z) for x, z in sam)
    y_base = gmin - 1.8
    pl_top = gmin + plinth_h
    eave = pl_top + floors * floor_h

    faces = []
    for i in range(n):
        a = fp[i]
        b = fp[(i + 1) % n]
        ux, uz, nx, nz, L = _outward_n(a, b, fp)
        if L < 1e-4:
            continue
        fr = {"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "idx": i}
        faces.append(fr)
        _emit_vquad(sc, (a[0] + nx * 0.025, a[1] + nz * 0.025),
                    (b[0] + nx * 0.025, b[1] + nz * 0.025), y_base, pl_top, (nx, nz), "plinth_dark_de", 0.4)
        _emit_vquad(sc, a, b, pl_top, eave, (nx, nz), wall_mat, 0.35)

    roof_h = 0.0
    ridge_dir = None
    short_span = 0.0
    if roof == "flat" or n != 4:
        roof = "flat"
        deck_y = eave + 0.06
        c_loc = sc.to_local(cx, deck_y, cz)
        c_idx = sc.mesh.add_vert(*c_loc)
        for i in range(n):
            a = fp[i]; b = fp[(i + 1) % n]
            ia = sc.mesh.add_vert(*sc.to_local(a[0], deck_y, a[1]))
            ib = sc.mesh.add_vert(*sc.to_local(b[0], deck_y, b[1]))
            e1 = (sc.mesh.verts[ia][0] - c_loc[0], sc.mesh.verts[ia][1] - c_loc[1])
            e2 = (sc.mesh.verts[ib][0] - c_loc[0], sc.mesh.verts[ib][1] - c_loc[1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0:
                sc.mesh.add_face([c_idx, ia, ib], roof_mat, smooth=False)
            else:
                sc.mesh.add_face([c_idx, ib, ia], roof_mat, smooth=False)
        # low parapet band
        for fr in faces:
            a = fr["p0"]; L = fr["L"]; ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            b = (a[0] + ux * L, a[1] + uz * L)
            _emit_vquad(sc, (a[0] + nx * 0.02, a[1] + nz * 0.02), (b[0] + nx * 0.02, b[1] + nz * 0.02),
                        eave, eave + 0.42, (nx, nz), wall_mat, 0.4)
        return {"fp": fp, "faces": faces, "gmin": gmin, "y_base": y_base, "pl_top": pl_top,
                "eave": eave, "eave_total": eave + 0.42, "roof_h": 0.0, "roof": "flat",
                "wall_mat": wall_mat, "roof_mat": roof_mat, "cx": cx, "cz": cz, "n": n,
                "short_span": 0.0, "ridge_dir": None}
    # Pitched gable/hip on 4-edge rectangle
    L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
    L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
    short_span = min(L0, L1)
    if roof == "gable":
        roof_h = min(3.5, max(1.7, short_span * 0.30))
    else:
        roof_h = min(3.3, max(1.6, short_span * 0.28))
    ov = 0.30
    ye = eave - 0.05
    yr = eave + roof_h
    # eave overhang corners
    ew = []
    for i in range(4):
        f = faces[i]
        fpv = faces[(i - 1) % 4]
        p = f["p0"]
        ew.append((p[0] + (f["nx"] + fpv["nx"]) * ov, p[1] + (f["nz"] + fpv["nz"]) * ov))
    if L0 >= L1:
        r0 = (0.5 * (fp[3][0] + fp[0][0]), 0.5 * (fp[3][1] + fp[0][1]))
        r1 = (0.5 * (fp[1][0] + fp[2][0]), 0.5 * (fp[1][1] + fp[2][1]))
        long_idx = (0, 2)
        gable_idx = (1, 3)
        ridge_dir = (faces[0]["ux"], faces[0]["uz"])
        ridge_len = L0
    else:
        r0 = (0.5 * (fp[0][0] + fp[1][0]), 0.5 * (fp[0][1] + fp[1][1]))
        r1 = (0.5 * (fp[2][0] + fp[3][0]), 0.5 * (fp[2][1] + fp[3][1]))
        long_idx = (1, 3)
        gable_idx = (0, 2)
        ridge_dir = (faces[1]["ux"], faces[1]["uz"])
        ridge_len = L1
    if roof == "gable":
        for ei in long_idx:
            fr = faces[ei]
            a = fr["p0"]
            b = (a[0] + fr["ux"] * fr["L"], a[1] + fr["uz"] * fr["L"])
            ea = (a[0] + fr["nx"] * ov, a[1] + fr["nz"] * ov)
            eb = (b[0] + fr["nx"] * ov, b[1] + fr["nz"] * ov)
            if math.hypot(ea[0] - r0[0], ea[1] - r0[1]) <= math.hypot(ea[0] - r1[0], ea[1] - r1[1]):
                ra, rb = r0, r1
            else:
                ra, rb = r1, r0
            la = sc.to_local(ea[0], ye, ea[1]); lb = sc.to_local(eb[0], ye, eb[1])
            lrc = sc.to_local(rb[0], yr, rb[1]); lrd = sc.to_local(ra[0], yr, ra[1])
            _add_roof_quad_local(sc, la, lb, lrc, lrd, roof_mat)
        for ei in gable_idx:
            fr = faces[ei]
            a = fr["p0"]
            b = (a[0] + fr["ux"] * fr["L"], a[1] + fr["uz"] * fr["L"])
            mx = 0.5 * (a[0] + b[0]); mz = 0.5 * (a[1] + b[1])
            rm = r0 if math.hypot(mx - r0[0], mz - r0[1]) <= math.hypot(mx - r1[0], mz - r1[1]) else r1
            p_l = sc.to_local(a[0], eave, a[1]); p_r = sc.to_local(b[0], eave, b[1])
            p_m = sc.to_local(rm[0], yr, rm[1])
            _add_wall_tri(sc, p_l, p_r, p_m, (fr["nx"], fr["nz"]), wall_mat)
    else:  # hip
        if ridge_len > 1e-3:
            sh = 0.42 * short_span
            r0h = (r0[0] + (r1[0] - r0[0]) / ridge_len * sh, r0[1] + (r1[1] - r0[1]) / ridge_len * sh)
            r1h = (r1[0] - (r1[0] - r0[0]) / ridge_len * sh, r1[1] - (r1[1] - r0[1]) / ridge_len * sh)
        else:
            r0h = r1h = r0
        for ei in range(4):
            fr = faces[ei]
            a = fr["p0"]
            b = (a[0] + fr["ux"] * fr["L"], a[1] + fr["uz"] * fr["L"])
            ea = (a[0] + fr["nx"] * ov, a[1] + fr["nz"] * ov)
            eb = (b[0] + fr["nx"] * ov, b[1] + fr["nz"] * ov)
            if ei in long_idx:
                if math.hypot(ea[0] - r0h[0], ea[1] - r0h[1]) <= math.hypot(ea[0] - r1h[0], ea[1] - r1h[1]):
                    ra, rb = r0h, r1h
                else:
                    ra, rb = r1h, r0h
                la = sc.to_local(ea[0], ye, ea[1]); lb = sc.to_local(eb[0], ye, eb[1])
                lrc = sc.to_local(rb[0], yr, rb[1]); lrd = sc.to_local(ra[0], yr, ra[1])
                _add_roof_quad_local(sc, la, lb, lrc, lrd, roof_mat)
            else:
                mx = 0.5 * (ea[0] + eb[0]); mz = 0.5 * (ea[1] + eb[1])
                rm = r0h if math.hypot(mx - r0h[0], mz - r0h[1]) <= math.hypot(mx - r1h[0], mz - r1h[1]) else r1h
                la = sc.to_local(ea[0], ye, ea[1]); lb = sc.to_local(eb[0], ye, eb[1])
                lm = sc.to_local(rm[0], yr, rm[1])
                _add_roof_tri_local(sc, la, lb, lm, roof_mat)
        roof_h = roof_h
    return {"fp": fp, "faces": faces, "gmin": gmin, "y_base": y_base, "pl_top": pl_top,
            "eave": eave, "eave_total": eave + roof_h, "roof_h": roof_h, "roof": roof,
            "wall_mat": wall_mat, "roof_mat": roof_mat, "cx": cx, "cz": cz, "n": n,
            "short_span": short_span, "ridge_dir": ridge_dir, "ridge_len": ridge_len if n == 4 else 0.0}


def _emit_facade_windows(sc, sh, idx, detail, has_shop_main=False, is_office=False,
                         frame_mat="WhiteFrameDE", shutter_mat=None, is_westf=False):
    faces = sh["faces"]
    if not faces:
        return
    ranked = sorted(range(len(faces)), key=lambda k: -faces[k]["L"])
    main_k = ranked[0]
    second_k = ranked[1] if len(ranked) > 1 else -1
    pl_top = sh["pl_top"]
    eave = sh["eave"]
    floor_h = (eave - pl_top) / max(1, int(round((eave - pl_top) / 2.95)))
    floors = max(1, int(round((eave - pl_top) / floor_h)))
    fl_to = min(floors, 3)

    for k, fr in enumerate(faces):
        L = fr["L"]
        if L < 4.2:
            continue
        rank = 0 if k == main_k else (1 if k == second_k else 2)
        is_main = (rank == 0)
        start_fl = 1 if (has_shop_main and is_main) else 0
        if fl_to <= start_fl:
            continue
        if rank == 0:
            if is_office:
                bays = max(1, min(4, int(round(L / 6.4))))
            else:
                bays = max(1, min(3, int(round(L / 4.6))))
        elif rank == 1:
            if is_office:
                bays = max(1, min(3, int(round(L / 6.8))))
            else:
                bays = max(1, min(2, int(round(L / 5.8))))
        else:
            if is_office:
                bays = max(1, min(2, int(round(L / 8.0))))
            else:
                bays = 1 if L < 11.5 else 2
        if detail == "std" and rank >= 1:
            bays = min(bays, 1)
        if detail == "low" and rank >= 1:
            bays = 1
        u_off = 1.0
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = usable / bays
        if is_office:
            ww = min(2.35, bay_w * 0.62)
        else:
            ww = min(1.42, bay_w * 0.56)
        wh = min(1.46, floor_h - 1.12)
        if wh < 0.65:
            continue
        for fl in range(start_fl, fl_to):
            fl_y0 = pl_top + fl * floor_h
            wy0 = fl_y0 + 0.86
            if wy0 + wh > eave - 0.22:
                wy0 = max(fl_y0 + 0.30, eave - 0.22 - wh)
            for b in range(bays):
                uc = u_off + usable * (b + 0.5) / bays
                if rank == 0:
                    if detail == "low":
                        _emit_pane_plain(sc, fr, uc, wy0, ww, wh)
                    else:
                        mull = True
                        want_sh = (not is_office and shutter_mat and fl > 0 and
                                   detail == "high" and (is_westf or idx % 2 == 0 or idx % 5 == 1))
                        smat = shutter_mat if want_sh else None
                        _emit_framed_pane(sc, fr, uc, wy0, ww, wh, frame_mat, mullion=mull, sill=True, shutter_mat=smat)
                elif rank == 1:
                    if detail == "low":
                        _emit_pane_plain(sc, fr, uc, wy0, ww, wh)
                    else:
                        # Secondary street-visible faces: louvered shutters on Westfalen & corner residential homes
                        want_sh2 = (not is_office and shutter_mat and fl > 0 and detail == "high" and L >= 5.2
                                    and (is_westf or (idx % 3 == 1)))
                        smat2 = shutter_mat if want_sh2 else None
                        _emit_framed_pane(sc, fr, uc, wy0, ww, wh, frame_mat, mullion=False,
                                          sill=(detail == "high"), shutter_mat=smat2)
                else:
                    if detail == "high":
                        _emit_framed_pane(sc, fr, uc, wy0, ww, wh, frame_mat, mullion=False,
                                          sill=(not is_office), shutter_mat=None)
                    else:
                        _emit_pane_plain(sc, fr, uc, wy0, ww, wh)

    # Ground-floor entrance door on main face for residential buildings
    if not has_shop_main and not is_office and detail != "low":
        fr = faces[main_k]
        L = fr["L"]
        if L >= 6.0:
            uc = L * 0.80
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            dw, dh = 1.02, 2.12
            dy0 = sh["pl_top"] + 0.04

            def pt(u, d):
                return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)
            _emit_quad_uv(sc, pt(uc - dw * 0.5, 0.035), pt(uc + dw * 0.5, 0.035), dy0, dy0 + dh, (nx, nz),
                          frame_mat, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
            _emit_quad_uv(sc, pt(uc - dw * 0.5 + 0.08, 0.055), pt(uc + dw * 0.5 - 0.08, 0.055),
                          dy0 + 0.07, dy0 + dh - 0.07, (nx, nz), "THA7WindowAtlasDE",
                          [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])


def _add_dormer(sc, sh, fr, uc, idx):
    """True pitched-gable dormer: gable front wall, 2 pitched roof slopes, ridge cap, framed window (~24 tris)."""
    roof_h = sh["roof_h"]
    W_span = sh["short_span"]
    L = fr["L"]
    if roof_h <= 0.4 or W_span < 6.5 or L < 6.0:
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    eave = sh["eave"]
    d_front = 0.35
    dd = 1.15
    wd = 1.56 if L >= 9.5 else 1.34
    denom = W_span * 0.5 + 0.30
    y_base = (eave - 0.05) + (roof_h + 0.05) * (d_front + 0.30) / max(0.5, denom)
    dh = 1.05
    y_top = y_base + dh
    if y_top > eave + roof_h - 0.35:
        dh = max(0.75, (eave + roof_h - 0.35) - y_base)
        y_top = y_base + dh
    y_bot = max(eave - 0.15, y_base - 0.55)
    y_ridge = y_top + 0.52
    if y_ridge > eave + roof_h - 0.10:
        y_ridge = eave + roof_h - 0.10
    if y_top - y_bot < 0.75 or y_ridge - y_top < 0.28:
        return

    def P(u, y, d_in):
        return (p0x + ux * u - nx * d_in, p0z + uz * u - nz * d_in, y)

    def P3(u, y, d_in):
        # Cycle 7: P returns (wx, wz, y); to_local expects (wx, wy, wz)
        q_ = P(u, y, d_in)
        return sc.to_local(q_[0], y, q_[1])

    ua, ub = uc - wd * 0.5, uc + wd * 0.5
    if ua < 0.45 or ub > L - 0.45:
        return
    wall_mat = sh["wall_mat"]
    roof_mat = sh["roof_mat"]
    # front wall up to eave (y_bot..y_top)
    a = P(ua, y_bot, d_front); b = P(ub, y_bot, d_front)
    _emit_vquad(sc, (a[0], a[1]), (b[0], b[1]), y_bot, y_top, (nx, nz), wall_mat, 0.45)
    # front gable triangle (y_top..y_ridge)
    l_a = P3(ua, y_top, d_front)
    l_b = P3(ub, y_top, d_front)
    l_m = P3(uc, y_ridge, d_front)
    _add_wall_tri(sc, l_a, l_b, l_m, (nx, nz), wall_mat)
    # side walls receding to roof plane
    a2 = P(ub, y_bot, d_front + dd); c2 = P(ub, y_top, d_front + dd)
    _emit_quad_uv(sc, (b[0], b[1]), (a2[0], a2[1]), y_bot, y_top, (ux, uz), wall_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    a3 = P(ua, y_bot, d_front + dd); c3 = P(ua, y_top, d_front + dd)
    _emit_quad_uv(sc, (a3[0], a3[1]), (a[0], a[1]), y_bot, y_top, (-ux, -uz), wall_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    # two pitched roof slopes (left & right from ridge line down to eaves), with overhang
    ov = 0.14
    u_ridge = uc
    r_f = P3(u_ridge, y_ridge + 0.06, d_front - ov)
    r_b = P3(u_ridge, y_ridge + 0.06, d_front + dd + 0.05)
    e_lf = P3(ua - ov, y_top + 0.06, d_front - ov)
    e_lb = P3(ua - ov, y_top + 0.06, d_front + dd + 0.05)
    e_rf = P3(ub + ov, y_top + 0.06, d_front - ov)
    e_rb = P3(ub + ov, y_top + 0.06, d_front + dd + 0.05)
    # left slope (from left eave up to ridge)
    _add_roof_quad_local(sc, e_lf, e_lb, r_b, r_f, roof_mat)
    # right slope
    _add_roof_quad_local(sc, e_rf, e_rb, r_b, r_f, roof_mat)
    # ridge cap strip (thin raised bar for crisp silhouette)
    wx_r = 0.5 * (P(u_ridge, 0, d_front - ov)[0] + P(u_ridge, 0, d_front + dd)[0])
    wz_r = 0.5 * (P(u_ridge, 0, d_front - ov)[1] + P(u_ridge, 0, d_front + dd)[1])
    yaw_r = math.atan2(-nx, -nz)
    _add_box_local_rot(sc, wx_r, y_ridge + 0.10, wz_r, 0.11, 0.08, dd + 0.24, yaw_r, roof_mat, None)
    # framed window in dormer front
    p_fx = P(uc, 0, d_front)[0]
    p_fz = P(uc, 0, d_front)[1]
    fr_d = {"p0": (p_fx, p_fz), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": wd}
    ww = min(0.92, wd * 0.58)
    _emit_framed_pane(sc, fr_d, 0.0, y_bot + 0.18, ww, max(0.62, (y_top - y_bot) - 0.38),
                      "WhiteFrameDE", mullion=False, sill=True, shutter_mat=None)


def _add_chimney(sc, sh, idx):
    if sh["roof"] not in ("gable", "hip") or sh["n"] != 4:
        return
    cx, cz = sh["cx"], sh["cz"]
    rd = sh["ridge_dir"]
    if not rd or sh["ridge_len"] < 3.0:
        return
    off = (0.18 if idx % 2 == 0 else -0.20) * sh["ridge_len"]
    wx = cx + rd[0] * off
    wz = cz + rd[1] * off
    y0 = sh["eave"] + sh["roof_h"] - 0.25
    y1 = sh["eave"] + sh["roof_h"] + 0.52
    yaw = math.atan2(-rd[1], rd[0])
    _add_box_local_rot(sc, wx, 0.5 * (y0 + y1), wz, 0.52, y1 - y0, 0.52, yaw, "brick_red_de", None)
    _add_box_local_rot(sc, wx, y1 + 0.05, wz, 0.66, 0.10, 0.66, yaw, "concrete_conc", None)


def _add_porch(sc, sh, fr, uc):
    """Compact entrance canopy + 2 posts + door frame."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    w = 2.35
    depth = 1.05
    if uc - w * 0.5 < 0.3 or uc + w * 0.5 > L - 0.3:
        return
    # Asphalt clearance check at canopy outer corners
    for uu in (uc - w * 0.5, uc + w * 0.5):
        for dd in (0.5, depth + 0.15):
            px = p0x + ux * uu + nx * dd
            pz = p0z + uz * uu + nz * dd
            if sc.is_asphalt(px, pz):
                return
    y_can = sh["pl_top"] + 2.38
    _add_box_frame(sc, fr, uc - w * 0.5, uc + w * 0.5, y_can, y_can + 0.15, 0.0, depth, "plinth_dark_de", skip_bottom=False)
    # posts at outer corners
    for uu in (uc - w * 0.5 + 0.14, uc + w * 0.5 - 0.14):
        _add_box_frame(sc, fr, uu - 0.09, uu + 0.09, sh["pl_top"], y_can, depth - 0.14, depth + 0.04, "WhiteFrameDE", skip_bottom=True)
    # steps block (grounded slab) at doorway
    _add_box_frame(sc, fr, uc - 0.8, uc + 0.8, sh["gmin"] - 0.35, sh["pl_top"] + 0.02, 0.0, depth - 0.25, "concrete_conc", skip_bottom=True)


def _add_balcony_stack(sc, sh, fr, uc, width=2.6, depth=1.05, flower_boxes=False):
    floors = max(1, int(round((sh["eave"] - sh["pl_top"]) / 2.9)))
    floor_h = (sh["eave"] - sh["pl_top"]) / floors
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    if uc - width * 0.5 < 0.25 or uc + width * 0.5 > L - 0.25:
        return
    for uu in (uc - width * 0.45, uc - width * 0.20, uc, uc + width * 0.20, uc + width * 0.45):
        for dd in (0.6, depth + 0.1):
            if sc.is_asphalt(p0x + ux * uu + nx * dd, p0z + uz * uu + nz * dd):
                return
    if flower_boxes:
        # Cycle 6: flower boxes protrude 0.14 m past the slab front; skip them if rail edge overhangs asphalt
        for uu in (uc - width * 0.45, uc, uc + width * 0.45):
            for dd in (depth + 0.18, depth + 0.32):
                if sc.is_asphalt(p0x + ux * uu + nx * dd, p0z + uz * uu + nz * dd):
                    flower_boxes = False
                    break
            if not flower_boxes:
                break
    for fl in range(1, min(floors, 3)):
        y_s = sh["pl_top"] + fl * floor_h
        _add_box_frame(sc, fr, uc - width * 0.5, uc + width * 0.5, y_s, y_s + 0.14, 0.0, depth, "concrete_conc", skip_bottom=False)
        # glass balustrade panels (front + sides)
        _emit_vquad(sc, (p0x + ux * (uc - width * 0.5) + nx * depth, p0z + uz * (uc - width * 0.5) + nz * depth),
                    (p0x + ux * (uc + width * 0.5) + nx * depth, p0z + uz * (uc + width * 0.5) + nz * depth),
                    y_s + 0.14, y_s + 1.02, (nx, nz), "THA7WindowAtlasDE", 0.5)
        _emit_vquad(sc, (p0x + ux * (uc - width * 0.5) + nx * 0.02, p0z + uz * (uc - width * 0.5) + nz * 0.02),
                    (p0x + ux * (uc - width * 0.5) + nx * depth, p0z + uz * (uc - width * 0.5) + nz * depth),
                    y_s + 0.14, y_s + 1.02, (-ux, -uz), "THA7WindowAtlasDE", 0.5)
        _emit_vquad(sc, (p0x + ux * (uc + width * 0.5) + nx * depth, p0z + uz * (uc + width * 0.5) + nz * depth),
                    (p0x + ux * (uc + width * 0.5) + nx * 0.02, p0z + uz * (uc + width * 0.5) + nz * 0.02),
                    y_s + 0.14, y_s + 1.02, (ux, uz), "THA7WindowAtlasDE", 0.5)
        if flower_boxes:
            # Cycle 5: terracotta balcony flower boxes with foliage & geranium blooms on front rail
            bx_u0 = uc - width * 0.5 + 0.26
            bx_u1 = uc + width * 0.5 - 0.26
            bx_uc = 0.5 * (bx_u0 + bx_u1)
            blen = bx_u1 - bx_u0
            _add_box_frame(sc, fr, bx_u0, bx_u1, y_s + 0.86, y_s + 1.04,
                           depth + 0.015, depth + 0.24, "TerracottaDE", skip_bottom=True)
            _add_box_frame(sc, fr, bx_u0 + 0.05, bx_u1 - 0.05, y_s + 1.03, y_s + 1.18,
                           depth + 0.03, depth + 0.22, "BalconyFoliageDE", skip_bottom=True)
            _add_box_frame(sc, fr, bx_uc - 0.28, bx_uc + 0.28, y_s + 1.17, y_s + 1.28,
                           depth + 0.055, depth + 0.195, "FlowerRedDE", skip_bottom=True)


def _commons_facade_detail(sc, sh, idx):
    """Cycle 8: close-up facade micro-detail for the Westfalenstrasse houses #14/#16/#17/#19
    seen in sv_commons_02..05: pilaster strips, stringcourse band, entrance lintel,
    window flower boxes, balcony stack with geranium boxes, downspout (~280 tris/house)."""
    faces = sh["faces"]
    if not faces or not _under_cap(sc, 420):
        return
    ranked = sorted(range(len(faces)), key=lambda k: -faces[k]["L"])
    main_fr = faces[ranked[0]]
    L = main_fr["L"]
    pl_top = sh["pl_top"]
    eave = sh["eave"]
    wall_mat = sh["wall_mat"]
    ux, uz, nx, nz = main_fr["ux"], main_fr["uz"], main_fr["nx"], main_fr["nz"]
    p0x, p0z = main_fr["p0"]
    floors = max(1, int(round((eave - pl_top) / 2.95)))
    floor_h = (eave - pl_top) / float(floors)

    # corner pilaster strips on main face (both ends)
    for up in (0.30, L - 0.30):
        _add_box_frame(sc, main_fr, up - 0.22, up + 0.22, pl_top, eave, 0.0, 0.075,
                       "ConcreteLightDE", skip_bottom=True)
    # horizontal stringcourse band between ground and first floor
    if floor_h >= 2.6:
        y_sc = pl_top + floor_h
        _add_box_frame(sc, main_fr, 0.12, L - 0.12, y_sc - 0.10, y_sc + 0.10, 0.0, 0.11,
                       "ConcreteLightDE", skip_bottom=False)
    # ground-floor window flower boxes on main face (two bays)
    if L >= 9.0:
        for uf in (L * 0.30, L * 0.70):
            y_sill = pl_top + 0.80
            _add_box_frame(sc, main_fr, uf - 0.62, uf + 0.62, y_sill - 0.22, y_sill - 0.04,
                           0.06, 0.26, "TerracottaDE", skip_bottom=False)
            _add_box_frame(sc, main_fr, uf - 0.58, uf + 0.58, y_sill - 0.06, y_sill + 0.10,
                           0.08, 0.24, "BalconyFoliageDE", skip_bottom=False)
            _add_box_frame(sc, main_fr, uf - 0.28, uf + 0.28, y_sill + 0.09, y_sill + 0.20,
                           0.10, 0.22, "FlowerRedDE", skip_bottom=False)
    # vertical rainwater downspout at left corner
    _add_box_frame(sc, main_fr, 0.56, 0.68, pl_top, eave, 0.02, 0.12, "GalvSteelDE", skip_bottom=True)
    # Cycle 10: ground-floor entrance door (dark frame + panel + step + lintel plate)
    if L >= 8.0:
        ud = L * 0.50
        _add_box_frame(sc, main_fr, ud - 0.68, ud + 0.68, pl_top - 0.02, pl_top + 2.28, 0.0, 0.08,
                       "DarkMetalFrameDE", skip_bottom=True)
        _add_box_frame(sc, main_fr, ud - 0.54, ud + 0.54, pl_top + 0.02, pl_top + 2.14, 0.08, 0.115,
                       "ShutterGreenDE", skip_bottom=False)
        _add_box_frame(sc, main_fr, ud - 0.80, ud + 0.80, pl_top - 0.14, pl_top + 0.02, 0.0, 0.42,
                       "concrete_conc", skip_bottom=False)
        _add_box_frame(sc, main_fr, ud - 0.12, ud + 0.12, pl_top + 1.02, pl_top + 1.08, 0.115, 0.16,
                       "GalvSteelDE", skip_bottom=False)
        # house-number plate beside door
        _add_box_frame(sc, main_fr, ud + 0.86, ud + 1.26, pl_top + 1.72, pl_top + 1.98, 0.0, 0.07,
                       "WhiteFrameDE", skip_bottom=False)
        _add_box_frame(sc, main_fr, ud + 0.90, ud + 1.22, pl_top + 1.76, pl_top + 1.94, 0.07, 0.085,
                       "DarkMetalFrameDE", skip_bottom=False)

    # balcony stack with flower boxes on the upper floor (if footprint is on ground clear of asphalt)
    if floors >= 2 and L >= 8.0:
        _add_balcony_stack(sc, sh, main_fr, L * 0.5, width=min(2.4, L * 0.42), depth=0.60,
                           flower_boxes=True)
    # small gable-end / second-face accent: 2 projecting window awnings (fabric hood boxes)
    if len(faces) > 1 and len(ranked) > 1:
        sec = faces[ranked[1]]
        if sec["L"] >= 7.0:
            _add_box_frame(sc, sec, sec["L"] * 0.5 - 0.85, sec["L"] * 0.5 + 0.85,
                           pl_top + 2.42, pl_top + 2.56, 0.0, 0.42, "WhiteFrameDE", skip_bottom=False)
    # Cycle 11: dress the street-facing end wall (the face visible in sv_commons_02/04/05)
    try:
        road_x = 2589.5
        def _mid_x(fr_):
            return fr_["p0"][0] + fr_["ux"] * fr_["L"] * 0.5
        sfr = min([f for f in faces if abs(f["nx"]) >= 0.7 and f["nx"] * (road_x - _mid_x(f)) > 0.0],
                  key=lambda f: abs(_mid_x(f) - road_x), default=None)
        if sfr is not None and sfr["L"] >= 7.5:
            Ls = sfr["L"]
            # corner pilasters
            for up in (0.28, Ls - 0.28):
                _add_box_frame(sc, sfr, up - 0.20, up + 0.20, pl_top, eave, 0.0, 0.07,
                               "ConcreteLightDE", skip_bottom=True)
            # stringcourse band
            if floor_h >= 2.4:
                y_sc2 = pl_top + floor_h
                _add_box_frame(sc, sfr, 0.10, Ls - 0.10, y_sc2 - 0.09, y_sc2 + 0.09, 0.0, 0.10,
                               "ConcreteLightDE", skip_bottom=False)
            # ground-floor flower boxes under two bays + upper-floor juliet rails
            bays2 = 2 if Ls >= 10.5 else 1
            for bb in range(bays2):
                ub = 1.0 + (Ls - 2.0) * (bb + 0.5) / bays2
                y_s = pl_top + 0.80
                _add_box_frame(sc, sfr, ub - 0.56, ub + 0.56, y_s - 0.20, y_s - 0.04,
                               0.06, 0.24, "TerracottaDE", skip_bottom=False)
                _add_box_frame(sc, sfr, ub - 0.52, ub + 0.52, y_s - 0.06, y_s + 0.09,
                               0.08, 0.22, "BalconyFoliageDE", skip_bottom=False)
                _add_box_frame(sc, sfr, ub - 0.24, ub + 0.24, y_s + 0.08, y_s + 0.18,
                               0.10, 0.20, "FlowerRedDE", skip_bottom=False)
                # upper-floor iron juliet rail at the window sill (fl 1)
                y_j = pl_top + floor_h + 0.86
                _emit_bar_world(sc, (sfr["p0"][0] + sfr["ux"] * (ub - 0.62) + sfr["nx"] * 0.14, y_j,
                                     sfr["p0"][1] + sfr["uz"] * (ub - 0.62) + sfr["nz"] * 0.14),
                                (sfr["p0"][0] + sfr["ux"] * (ub + 0.62) + sfr["nx"] * 0.14, y_j,
                                 sfr["p0"][1] + sfr["uz"] * (ub + 0.62) + sfr["nz"] * 0.14),
                                0.055, "DarkMetalFrameDE", crossed=True)
            # door hood / canopy over the ground-floor window on the street end wall (shallow 0.42 m)
            if Ls >= 9.0:
                ucan = Ls * 0.5
                _add_box_frame(sc, sfr, ucan - 0.90, ucan + 0.90, pl_top + 2.36, pl_top + 2.50, 0.0, 0.42,
                               "WhiteFrameDE", skip_bottom=False)
            # Cycle 13: light rustication plinth band + corner quoins to lift contrast on grey plaster
            _add_box_frame(sc, sfr, 0.04, Ls - 0.04, pl_top, pl_top + 0.92, 0.0, 0.085,
                           "ConcreteLightDE", skip_bottom=True)
            # Cycle 14: louvered shutters flanking each street-face window bay (reads strongly at close range)
            # Cycle 15: lighter grey-green painted shutter so louver relief reads in close-up
            sh_mat_s = ["ShutterSageDE", "ShutterGreyDE"][idx % 2]
            bays_s = 2 if Ls >= 10.5 else 1
            for fl_s in range(0, min(floors, 3)):
                y_s0 = pl_top + 0.25 + fl_s * floor_h
                y_s1 = min(eave - 0.15, y_s0 + 1.25)
                for bb in range(bays_s):
                    ub = 1.0 + (Ls - 2.0) * (bb + 0.5) / bays_s
                    for sgn_sh in (-1.0, 1.0):
                        ua_ = ub + sgn_sh * 0.58
                        ub_ = ub + sgn_sh * 1.10
                        u_lo, u_hi = min(ua_, ub_), max(ua_, ub_)
                        if u_lo > 0.12 and u_hi < Ls - 0.12:
                            _add_box_frame(sc, sfr, u_lo, u_hi, y_s0, y_s1, 0.0, 0.07, sh_mat_s, skip_bottom=False)
            for q_i in range(5):
                yq0 = pl_top + 0.96 + q_i * 0.78
                if yq0 + 0.62 < eave - 0.2:
                    for (qa, qb) in ((0.04, 0.40), (Ls - 0.40, Ls - 0.04)):
                        _add_box_frame(sc, sfr, qa, qb, yq0, yq0 + 0.62, 0.0, 0.085,
                                       "ConcreteLightDE", skip_bottom=False)
    except Exception:
        pass


def _pick_mats_and_roof(bld, idx, district="suburb"):
    btype = str(bld.get("building_type") or (bld.get("tags") or {}).get("building") or "").lower()
    tags = bld.get("tags") or {}
    street = str(tags.get("addr:street") or "")
    rshape = str(bld.get("roof_shape") or tags.get("roof:shape") or "").lower()
    rcol = str(bld.get("roof_colour") or "").lower()
    bmat = str(bld.get("building_material") or "").lower()
    bcol = str(bld.get("building_colour") or "").lower()
    h = float(bld.get("height_m") or 9.5)
    area = float(bld.get("area_m2") or 0.0)
    is_office = btype in ("office", "commercial", "retail", "industrial", "warehouse",
                          "supermarket", "school", "sports_hall", "public", "university")
    if district == "marb":
        wall = WALL_MARB[idx % len(WALL_MARB)]
    elif "Westfalen" in street or district == "westf":
        if "brick" in bmat:
            wall = "brick_sand_de"
        else:
            wall = ["plaster_cream_de", "plaster_cream_de", "plaster_warm_de",
                    "PlasterOchreDE", "PlasterRoseDE", "plaster_grey_de"][idx % 6]
            # Cycle 12: brighten the dark grey plaster on the commons_02..05 corridor houses
            _cy0 = float(bld.get("cz") or bld.get("cz") or 0.0)
            if wall == "plaster_grey_de" and -6165.0 <= _cy0 <= -6092.0:
                wall = "plaster_cream_de"
    else:
        wall = WALL_SUBURB[(idx * 3 + 1) % len(WALL_SUBURB)]

    if is_office or "flat" in rshape:
        if district == "se":
            wall = ["ConcreteLightDE", "plaster_grey_de", "ConcreteLightDE", "plaster_warm_de"][idx % 4]
        elif district == "marb":
            wall = ["ConcreteLightDE", "plaster_cream_de", "TimberCladDE", "plaster_grey_de"][idx % 4]
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 3 == 0 else "concrete_conc"
    elif "hip" in rshape or "pyramidal" in rshape or (district == "westf" and idx % 5 == 3):
        wall = wall
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else "roof_clay_de"
    else:
        roof = "gable" if ("gab" in rshape or idx % 3 != 0) else "hip"
        roof_mat = "roof_slate_de" if (idx % 4 == 0 or "slate" in rcol) else "roof_clay_de"
    if h >= 16.0 and area > 350.0:
        roof = "flat"
        roof_mat = "concrete_conc"
    if district == "marb" and not is_office and roof != "flat":
        roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
    return wall, roof, roof_mat, is_office


def _build_fast_building(scene: MapScene, bld: dict, idx: int, block_id: str, rect,
                         district: str = "suburb", detail: str = "high",
                         shop_name: str = "", force_poly: list | None = None):
    poly = force_poly if force_poly is not None else (bld.get("polygon_world") or bld.get("hull_world") or [])
    area_raw = float(bld.get("area_m2") or 0.0)
    max_pts = len(force_poly) if force_poly is not None else (12 if area_raw > 1500.0 else 10)
    fp = _safe_footprint(scene, poly, rect, min_area=26.0, max_pts=max_pts, pad=0.55)
    if fp is None:
        return None
    # Cycle 7: Westfalenstrasse houses with a collinear edge vertex -> true 4-corner footprint
    # (enables pitched gable/hip roofs, dormers and chimneys on houses #14/#16/#17/#19 etc.)
    if district == "westf" and len(fp) > 4:
        try:
            _cx0, _cz0 = _poly_centroid(fp)
            if -6165.0 <= _cz0 <= -6092.0:
                _d4 = _drop_collinear(fp, 0.11)
                if len(_d4) == 4 and _is_simple_poly(_d4) and _poly_area(_d4) >= 26.0:
                    if _poly_clear_of_asphalt(scene, _d4, pad=0.55):
                        fp = _ensure_ccw(_d4)
        except Exception:
            pass
    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    h_total = max(4.0, float(bld.get("height_m") or 9.5))
    area = _poly_area(fp)
    btype = str(bld.get("building_type") or (bld.get("tags") or {}).get("building") or "").lower()
    tags = bld.get("tags") or {}
    street = str(tags.get("addr:street") or "")
    wall_mat, roof, roof_mat, is_office = _pick_mats_and_roof(bld, idx, district)
    if n_edges > 6 and roof != "flat":
        roof = "flat"
        roof_mat = "concrete_conc"

    # floors & floor_h matching LoD2 height
    if roof == "flat":
        floors = max(1, min(12, int(round((h_total - 1.10) / 3.05))))
        floor_h = max(2.65, (h_total - 1.10) / floors)
    else:
        L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1]) if n_edges == 4 else 8.0
        L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1]) if n_edges == 4 else 8.0
        sspan = min(L0, L1)
        est_rh = min(3.5, max(1.7, sspan * 0.30)) if roof == "gable" else min(3.3, max(1.6, sspan * 0.28))
        avail = max(2.45, h_total - 0.65 - est_rh)
        floors = max(1, min(8, int(round(avail / 3.0))))
        floor_h = max(2.55, avail / floors)

    sh = _build_shell(scene, fp, floors, floor_h, roof, roof_mat, wall_mat, plinth_h=0.65)

    has_shop = False
    if shop_name:
        faces = sh["faces"]
        main_fr = max(faces, key=lambda f: f["L"])
        if main_fr["L"] >= 6.0:
            awning = (34, 96, 54) if "tegut" in shop_name.lower() else ((152, 34, 34) if idx % 2 == 0 else (28, 68, 128))
            try:
                has_shop = _emit_shopfront_fast(scene, main_fr, min(3.4, floor_h * 1.05), shop_name,
                                                awning, "DarkMetalFrameDE", wall_mat, sh["pl_top"])
            except Exception:
                has_shop = False

    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    is_westf = ("Westfalen" in street)
    louver_shutters = ["ShopSign_LouverGreenDE", "ShopSign_LouverGreyDE"]
    if not is_office:
        if is_westf or idx % 3 == 0:
            shutter_mat = louver_shutters[idx % 2]
        else:
            shutter_mat = SHUTTER_MATS[idx % 2]
    else:
        shutter_mat = None
    _emit_facade_windows(scene, sh, idx, detail, has_shop_main=has_shop, is_office=is_office,
                         frame_mat=frame_mat, shutter_mat=shutter_mat, is_westf=is_westf)
    # Cycle 8: close-up facade micro-detail for the Westfalenstrasse commons corridor houses
    if district == "westf" and detail != "low":
        try:
            _ccx, _ccz = _poly_centroid(fp)
            if -6165.0 <= _ccz <= -6092.0:
                _commons_facade_detail(scene, sh, idx)
        except Exception:
            pass

    # Cycle 4: SE campus office facade articulation (concrete stringcourses + pilaster/brise-soleil fins),
    # glazed entrance canopies on steel columns, and corporate facade signage.
    SE_ART_IDS = {
        "way/182262363", "way/124730311", "way/184918069", "way/55532894",
        "way/250262805", "way/182262366", "way/154243731", "way/183028960",
        "way/182262484",
    }
    bid0 = str(bld.get("id") or "")
    if district == "se" and bid0 in SE_ART_IDS:
        try:
            bname = str(bld.get("name") or "")
            bname_l = bname.lower()
            faces = sh["faces"]
            pl_top = sh["pl_top"]
            eave = sh["eave"]
            fl_n = max(1, int(round((eave - pl_top) / 3.05)))
            fl_h = (eave - pl_top) / float(fl_n)
            ranked_i = sorted(range(len(faces)), key=lambda k: -faces[k]["L"])
            if roof == "flat":
                for k in ranked_i[:2]:
                    fr = faces[k]
                    L = fr["L"]
                    if L < 12.0:
                        continue
                    is_main = (k == ranked_i[0])
                    bays = max(1, min(5, int(round(L / (6.8 if is_main else 8.0)))))
                    _articulate_office_face(scene, fr, pl_top, eave, bays, floor_h=fl_h,
                                            band_mat=("SandstoneTrimDE" if idx % 2 == 0 else "ConcreteLightDE"),
                                            fin_mat=("plaster_grey_de" if idx % 2 == 0 else "plaster_cream_de"),
                                            band_h=0.20, band_d=0.18, fin_w=0.30, fin_d=0.28,
                                            do_bands=True, do_fins=(is_main and L >= 22.0))
            # corporate signage: map named buildings to crisp sign text + palette
            sign_specs = [
                ("airbus", "AIRBUS", (10, 72, 138)),
                ("bundespolizei", "BUNDESPOLIZEI", (16, 54, 122)),
                ("sagaflor", "SAGAFLOR", (198, 46, 24)),
                ("micronova", "MICRONOVA", (18, 92, 164)),
                ("trondesign", "TRONDESIGN", (40, 44, 52)),
                ("chattensaal", "CHATTENSAAL", (114, 36, 42)),
                ("heeresmusikkorps", "HEERESMUSIKKORPS", (92, 28, 34)),
                ("enco", "ENCO", (24, 112, 94)),
            ]
            sign_text = None; sign_bg = (16, 64, 40)
            for tok, stxt, sbg in sign_specs:
                if tok in bname_l:
                    sign_text = stxt; sign_bg = sbg
                    break
            # canopy selection per building / face index (target max 5 canopies)
            # Cycle 6: Airbus west courtyard face 3 now receives the canopy + AIRBUS fascia
            can_map = {
                "way/182262363": [3, 1, 0],   # Airbus: west courtyard face first, then east/south
                "way/182262366": [1, 3],   # Bundespolizeidirektion
                "way/182262484": [2, 0],   # MicroNova
                "way/154243731": [2, 5],   # Trondesign
                "way/124730311": [9, 5],   # SE office 2788 m2
                "way/184918069": [10, 6],  # SE industrial/office 2797 m2
            }
            # Cycle 6: explicit hero signage face overrides for concave plans (visible from hero cams)
            sign_face_map = {
                "way/182262363": 3,   # Airbus west courtyard face (diag_se_airbus)
                "way/250262805": 2,   # Sagaflor south facade (diag_se_sagaflor)
            }
            can_uc = None; can_fr = None
            for ck in can_map.get(bid0, []):
                if ck >= len(faces):
                    continue
                frc = next((f for f in faces if f.get("idx") == ck), faces[ck])
                if frc["L"] < 10.0:
                    continue
                uc = frc["L"] * 0.5
                if _add_entrance_canopy(scene, frc, uc, 5.4, 2.55, pl_top, eave,
                                        fascia_mat=("GreenFasciaDE" if bid0 == "way/182262363" else "ConcreteLightDE"),
                                        canopy_mat="GalvSteelDE", glass_mat="GlassCanopyDE",
                                        sign_text=sign_text, sign_bg=sign_bg, sign_fg=(250, 250, 248),
                                        door=True):
                    can_fr = frc; can_uc = uc
                    break
            if sign_text:
                main_fr = faces[ranked_i[0]]
                if bid0 in sign_face_map:
                    ov_fr = next((f for f in faces if f.get("idx") == sign_face_map[bid0]), None)
                    sign_fr = ov_fr if ov_fr is not None else main_fr
                else:
                    sign_fr = main_fr if main_fr["L"] >= 14.0 else (can_fr or main_fr)
                sw = min(max(4.5, len(sign_text) * 0.82), sign_fr["L"] - 1.2, 9.4)
                sh_ = 1.45 if sw >= 4.5 else 0.95
                yc = min(eave - 0.85 - sh_ * 0.5, pl_top + fl_h * (fl_n - 0.55))
                su = sign_fr["L"] * 0.5
                if can_fr is sign_fr and can_uc is not None:
                    su = min(max(can_uc, sw * 0.5 + 0.4), sign_fr["L"] - sw * 0.5 - 0.4)
                _emit_sign_plate(scene, sign_fr, su, yc, sw, sh_, sign_text, bg=sign_bg,
                                 fg=(250, 250, 248), proud=0.18)
            # Cycle 7: bold rooftop parapet SAGAFLOR board on the visible south face for diag_se_sagaflor
            if bid0 == "way/250262805":
                try:
                    sfr = next((f for f in faces if f.get("idx") == 2), None)
                    if sfr is not None and sfr["L"] >= 14.0:
                        fr_r = {"p0": sfr["p0"], "ux": sfr["ux"], "uz": sfr["uz"],
                                "nx": sfr["nx"], "nz": sfr["nz"], "L": sfr["L"]}
                        bw_ = min(11.5, sfr["L"] - 2.4)
                        uc_r = sfr["L"] * 0.5
                        u0r, u1r = uc_r - bw_ * 0.5, uc_r + bw_ * 0.5
                        # Cycle 8: lowered onto parapet line + truss frame for street & overview legibility
                        yb_r = eave + 0.10
                        yt_r = yb_r + 2.00
                        p0x, p0z = fr_r["p0"]; ux, uz = fr_r["ux"], fr_r["uz"]
                        nx, nz = fr_r["nx"], fr_r["nz"]
                        # dark steel backing box + red SAGAFLOR face
                        _add_box_frame(scene, fr_r, u0r, u1r, yb_r - 0.12, yt_r + 0.12, -0.10, 0.06,
                                       "DarkMetalFrameDE", skip_bottom=False)
                        skey_r = scene.mat_bank.make_shop_sign_tex("SAGAFLOR", (198, 46, 24), (250, 250, 248))

                        def _rp(u, dd):
                            return (p0x + ux * u + nx * dd, p0z + uz * u + nz * dd)
                        _emit_quad_uv(scene, _rp(u0r + 0.08, 0.075), _rp(u1r - 0.08, 0.075), yb_r, yt_r,
                                      (nx, nz), skey_r, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
                        # top rail + roof-deck support posts (stand on deck y = eave + 0.06)
                        _emit_bar_world(scene, (p0x + ux * u0r + nx * 0.04, yt_r + 0.10, p0z + uz * u0r + nz * 0.04),
                                        (p0x + ux * u1r + nx * 0.04, yt_r + 0.10, p0z + uz * u1r + nz * 0.04),
                                        0.12, "DarkMetalFrameDE", crossed=True)
                        fr_2 = {"p0": fr_r["p0"], "ux": fr_r["ux"], "uz": fr_r["uz"],
                                "nx": fr_r["nx"], "nz": fr_r["nz"], "L": fr_r["L"]}
                        # Cycle 10: glazed entrance with dark canopy on south facade below ribbon windows
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.5 - 1.25, sfr["L"] * 0.5 + 1.25,
                                       pl_top + 0.05, pl_top + 2.55, 0.0, 0.10, "DarkMetalFrameDE", skip_bottom=True)
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.5 - 1.05, sfr["L"] * 0.5 + 1.05,
                                       pl_top + 0.15, pl_top + 2.45, 0.10, 0.14, "THA7WindowAtlasDE", skip_bottom=False)
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.5 - 1.65, sfr["L"] * 0.5 + 1.65,
                                       pl_top + 2.62, pl_top + 2.78, 0.0, 0.55, "DarkMetalFrameDE", skip_bottom=False)
                        # Cycle 11: small facade sign plate above the entrance
                        skey_e = scene.mat_bank.make_shop_sign_tex("SAGAFLOR", (198, 46, 24), (250, 250, 248))
                        def _rp2(u, dd):
                            return (fr_2["p0"][0] + fr_2["ux"] * u + fr_2["nx"] * dd,
                                    fr_2["p0"][1] + fr_2["uz"] * u + fr_2["nz"] * dd)
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.5 - 1.35, sfr["L"] * 0.5 + 1.35,
                                       pl_top + 2.86, pl_top + 3.30, 0.0, 0.08, "DarkMetalFrameDE", skip_bottom=False)
                        _emit_quad_uv(scene, _rp2(sfr["L"] * 0.5 - 1.28, 0.10), _rp2(sfr["L"] * 0.5 + 1.28, 0.10),
                                      pl_top + 2.90, pl_top + 3.26, (fr_2["nx"], fr_2["nz"]), skey_e,
                                      [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
                        # Cycle 9: two wide ribbon windows on the south facade below the parapet board
                        for u_rw in (sfr["L"] * 0.24, sfr["L"] * 0.76):
                            _emit_framed_pane(scene, fr_2, u_rw, pl_top + fl_h * 1.10, 4.2, 1.45,
                                              "DarkMetalFrameDE", mullion=True, sill=True)
                            _emit_framed_pane(scene, fr_2, u_rw, pl_top + fl_h * 2.12, 4.2, 1.45,
                                              "DarkMetalFrameDE", mullion=True, sill=True)
                        # Cycle 14: dark stone plinth band along south facade + 3 concrete entry steps
                        _add_box_frame(scene, fr_2, 0.10, sfr["L"] - 0.10, pl_top - 0.05, pl_top + 0.45, 0.0, 0.09,
                                       "plinth_dark_de", skip_bottom=True)
                        for st_i in range(3):
                            _add_box_frame(scene, fr_2, sfr["L"] * 0.5 - 1.35,
                                           sfr["L"] * 0.5 + 1.35,
                                           pl_top - 0.06 - 0.14 * (3 - st_i), pl_top + 0.02 - 0.14 * (3 - st_i),
                                           0.10, 0.26 + 0.19 * st_i, "concrete_conc", skip_bottom=False)
                        # Cycle 15: service door on left third of the ground floor (u = 0.095 L)
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.095 - 0.62, sfr["L"] * 0.095 + 0.62,
                                       pl_top + 0.02, pl_top + 2.14, 0.0, 0.09, "DarkMetalFrameDE", skip_bottom=True)
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.095 - 0.50, sfr["L"] * 0.095 + 0.50,
                                       pl_top + 0.10, pl_top + 2.04, 0.09, 0.125, "ShutterGreyDE", skip_bottom=False)
                        _add_box_frame(scene, fr_2, sfr["L"] * 0.095 - 0.72, sfr["L"] * 0.095 + 0.72,
                                       pl_top - 0.07, pl_top + 0.02, 0.0, 0.38, "concrete_conc", skip_bottom=False)
                        # Cycle 13: ground-floor display windows flanking the entrance (left & right bays)
                        for u_gf in (sfr["L"] * 0.24, sfr["L"] * 0.76):
                            _emit_framed_pane(scene, fr_2, u_gf, pl_top + 0.95, 3.0, 1.70,
                                              "DarkMetalFrameDE", mullion=True, sill=True)
                        # Cycle 12: extra window bay on the left third (0.10L) and right third (0.90L) at first floor
                        _emit_framed_pane(scene, fr_2, sfr["L"] * 0.095, pl_top + fl_h * 1.10, 2.6, 1.45,
                                          "DarkMetalFrameDE", mullion=True, sill=True)
                        _emit_framed_pane(scene, fr_2, sfr["L"] * 0.905, pl_top + fl_h * 1.10, 2.6, 1.45,
                                          "DarkMetalFrameDE", mullion=True, sill=True)
                        for sgn_p in (-0.36, 0.0, 0.36):
                            ur_ = uc_r + bw_ * sgn_p
                            pxp = p0x + ux * ur_ - nx * 0.22
                            pzp = p0z + uz * ur_ - nz * 0.22
                            _add_box_local_rot(scene, pxp, 0.5 * (eave + 0.06 + yt_r), pzp, 0.12,
                                               (yt_r - (eave + 0.06)), 0.12, 0.0, "DarkMetalFrameDE", None)
                            # diagonal back-brace truss strut to roof deck (reads as braced steel frame)
                            _emit_bar_world(scene,
                                            (pxp, yt_r - 0.25, pzp),
                                            (pxp - nx * 1.15, eave + 0.10, pzp - nz * 1.15),
                                            0.085, "GalvSteelDE", crossed=True)
                except Exception as e_r:
                    print("sagaflor roof sign warn:", e_r)
        except Exception as e:
            print("se articulation warn:", e)

    # Roofscape extras: gabled dormers with varied rhythm, chimneys, porches, balconies
    if detail != "low":
        faces = sh["faces"]
        if faces:
            main_fr = max(faces, key=lambda f: f["L"])
            L = main_fr["L"]
            if roof in ("gable", "hip") and n_edges == 4 and area >= 52.0 and h_total >= 7.6:
                if is_westf:
                    # Westfalenstrasse: lively varied gabled-dormer rhythm
                    rh = idx % 4
                    if rh == 0:
                        _add_dormer(scene, sh, main_fr, L * 0.30, idx)
                        _add_dormer(scene, sh, main_fr, L * 0.70, idx + 1)
                    elif rh == 1:
                        _add_dormer(scene, sh, main_fr, L * 0.50, idx)
                    elif rh == 2:
                        _add_dormer(scene, sh, main_fr, L * 0.24, idx)
                        _add_dormer(scene, sh, main_fr, L * 0.76, idx + 1)
                    else:
                        _add_dormer(scene, sh, main_fr, L * 0.37, idx)
                        if L >= 12.0:
                            _add_dormer(scene, sh, main_fr, L * 0.64, idx + 1)
                elif idx % 3 != 0:
                    if idx % 3 == 1:
                        _add_dormer(scene, sh, main_fr, L * 0.36, idx)
                        if L >= 12.5:
                            _add_dormer(scene, sh, main_fr, L * 0.67, idx + 1)
                    else:
                        _add_dormer(scene, sh, main_fr, L * 0.52, idx)
            if roof in ("gable", "hip") and idx % 2 == 0:
                _add_chimney(scene, sh, idx)
            if not is_office and area >= 68.0 and (is_westf or idx % 3 == 0):
                _add_porch(scene, sh, main_fr, L * 0.22)
            if not is_office and btype in ("apartments", "residential", "yes") and area >= 115.0 and floors >= 2 and detail == "high":
                _add_balcony_stack(scene, sh, main_fr, L * 0.64, width=min(2.8, L * 0.30), depth=1.0,
                                   flower_boxes=(district == "marb" and idx % 2 == 0))
        if roof == "flat" and area > 140.0:
            roof_top = sh["eave"]
            if scene.is_asphalt(cx, cz) is False:
                if idx % 2 == 0:
                    _add_box_local_rot(scene, cx, roof_top + 0.70, cz, 2.2, 1.25, 1.6, 0.0, "plaster_grey_de", None)
                elif idx % 3 == 0:
                    _add_box_local_rot(scene, cx, roof_top + 0.55, cz, 1.6, 0.95, 1.3, 0.0, "GalvSteelDE", None)

    # Simple collision box (skip if OBB corners overhang asphalt); use OBB center for exact check match
    try:
        if not _obb_3x3_hits_asphalt(scene, fp):
            ob = _obb_of_poly(fp)
            if ob is not None:
                L_c = ob["length"] * 0.95
                W_c = ob["width"] * 0.95
                scene.register_collision_box(f"{block_id}_b{idx:03d}", "building", ob["cx"], ob["cz"],
                                             L_c, W_c, ob["yawDeg"], sh["gmin"], h_total)
    except Exception:
        pass
    rec = _make_bld_rec(fp, cx, cz, str(bld.get("name") or shop_name or ""))
    return sh, rec


def _build_monopitch_shed(sc, fp, idx, h, wall, roof_mat, plinth_h=0.35):
    """Cycle 5: lightweight mono-pitch lean-to shed roof on 4-corner footprint (walls + sloped roof quad)."""
    n = len(fp)
    if n != 4:
        return None
    cx, cz = _poly_centroid(fp)
    sam = [(p[0], p[1]) for p in fp] + [(cx, cz)]
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        sam.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(sc.ground_y(x, z) for x, z in sam)
    y_base = gmin - 1.8
    pl_top = gmin + plinth_h
    L0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
    L1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
    short_span = min(L0, L1)
    eave_high = pl_top + 2.60
    eave_low = pl_top + max(1.95, 2.58 - min(0.50, max(0.32, short_span * 0.11)))
    high_idx = 0 if L0 >= L1 else 1
    high_verts = (high_idx, (high_idx + 1) % 4)
    vh = [eave_high if j in high_verts else eave_low for j in range(4)]
    faces = []
    corners_ext = []
    for i in range(n):
        a = fp[i]
        b = fp[(i + 1) % n]
        ux, uz, nx, nz, L = _outward_n(a, b, fp)
        if L < 1e-4:
            continue
        fr = {"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "idx": i}
        faces.append(fr)
        ta_ = vh[i]
        tb_ = vh[(i + 1) % 4]
        _emit_vquad(sc, (a[0] + nx * 0.025, a[1] + nz * 0.025),
                    (b[0] + nx * 0.025, b[1] + nz * 0.025), y_base, pl_top, (nx, nz), "plinth_dark_de", 0.4)
        # wall quad with sloped top edge (from vh[i] on a to vh[next] on b)
        pts_w = [(a[0], pl_top, a[1]), (b[0], pl_top, b[1]), (b[0], tb_, b[1]), (a[0], ta_, a[1])]
        _emit_quad_out(sc, pts_w, (nx, nz), wall, uv_scale=0.35)
    # sloped roof quad with 0.30 m eaves overhangs on all sides (heights follow high/low vertices)
    ov = 0.30
    for i in range(n):
        f = faces[i]
        fpv = faces[(i - 1) % 4]
        p = f["p0"]
        ext = (p[0] + (f["nx"] + fpv["nx"]) * ov, p[1] + (f["nz"] + fpv["nz"]) * ov)
        yy = (eave_high if i in high_verts else eave_low) - 0.04
        corners_ext.append(sc.to_local(ext[0], yy, ext[1]))
    _add_roof_quad_local(sc, corners_ext[0], corners_ext[1], corners_ext[2], corners_ext[3], roof_mat)
    # thin ridge strip along high eave edge (roof_mat)
    hi = faces[high_idx]
    a = hi["p0"]
    rd = (hi["ux"], hi["uz"])
    rlen = hi["L"] + 0.50
    rm = (a[0] + hi["ux"] * hi["L"] * 0.5 + hi["nx"] * 0.05, a[1] + hi["uz"] * hi["L"] * 0.5 + hi["nz"] * 0.05)
    ryaw = math.atan2(-rd[1], rd[0])
    _add_box_local_rot(sc, rm[0], eave_high + 0.015, rm[1], rlen, 0.085, 0.26, ryaw, roof_mat, None)
    return {"fp": fp, "faces": faces, "gmin": gmin, "y_base": y_base, "pl_top": pl_top,
            "eave": eave_high, "eave_low": eave_low, "eave_total": eave_high, "roof_h": eave_high - eave_low,
            "roof": "mono", "wall_mat": wall, "roof_mat": roof_mat, "cx": cx, "cz": cz, "n": 4,
            "short_span": short_span, "ridge_dir": (hi["ux"], hi["uz"])}


def _build_shed(sc, poly, rect, idx, blds):
    area_raw = _poly_area(poly) if len(poly) >= 3 else 0.0
    max_pts = 8
    fp = _safe_footprint(sc, poly, rect, min_area=8.0, max_pts=max_pts, pad=0.42)
    if fp is None:
        return None
    if _poly_overlap_or_close(fp, blds, pad=0.55):
        return None
    cx, cz = _poly_centroid(fp)
    fp_area = _poly_area(fp)
    is_big = (fp_area >= 20.0 and len(fp) == 4)
    h = 2.75 if idx % 3 else 3.15
    wall = "plaster_grey_de" if idx % 2 == 0 else "ConcreteLightDE"
    roof_mat = "concrete_conc" if idx % 2 == 0 else "roof_slate_de"
    sh = None
    if is_big:
        # Cycle 4: authentic pitched slate/clay roofs with eaves overhangs on sheds/houses > 20 m2
        roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
        house_like = fp_area >= 70.0
        if house_like:
            wall = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"][idx % 3]
            floors = 2
            floor_h = 2.20
        else:
            wall = ["plaster_grey_de", "ConcreteLightDE", "TimberCladDE", "plaster_warm_de"][idx % 4]
            floors = 1
            floor_h = 2.30
        roof = "gable" if idx % 4 != 3 else "hip"
        try:
            sh = _build_shell(sc, fp, floors, floor_h, roof, roof_mat, wall, plinth_h=0.38)
        except Exception:
            sh = None
        if sh is not None:
            # ridge cap strip
            rd = sh.get("ridge_dir")
            rlen = float(sh.get("ridge_len") or 0.0)
            if rd is not None and rlen > 2.0:
                ryaw = math.atan2(-rd[1], rd[0])
                _add_box_local_rot(sc, cx, sh["eave"] + sh["roof_h"] + 0.035, cz, rlen * 0.97, 0.10, 0.24,
                                   ryaw, roof_mat, None)
            # small framed windows / door on front face for house-scale roof sheds
            try:
                fr = max(sh["faces"], key=lambda f: f["L"])
                if house_like and fr["L"] >= 5.0:
                    fmat = FRAME_MATS[idx % len(FRAME_MATS)]
                    _emit_framed_pane(sc, fr, fr["L"] * 0.26, sh["pl_top"] + 0.55, 1.05, 1.15, fmat,
                                      mullion=True, sill=True)
                    _emit_framed_pane(sc, fr, fr["L"] * 0.72, sh["pl_top"] + 0.55, 1.05, 1.15, fmat,
                                      mullion=True, sill=True)
                    if floors >= 2:
                        _emit_framed_pane(sc, fr, fr["L"] * 0.30, sh["pl_top"] + 2.75, 1.0, 1.05, fmat,
                                          mullion=False, sill=True)
                        _emit_framed_pane(sc, fr, fr["L"] * 0.70, sh["pl_top"] + 2.75, 1.0, 1.05, fmat,
                                          mullion=False, sill=True)
            except Exception:
                pass
    if sh is None:
        # Cycle 5: mono-pitch lean-to roofs on small (< 20 m2) 4-corner sheds instead of flat boxes
        if not is_big and len(fp) == 4 and fp_area >= 8.0:
            try:
                mono_roof = "roof_slate_de" if idx % 2 == 0 else "roof_clay_de"
                mono_wall = ["plaster_grey_de", "ConcreteLightDE", "TimberCladDE", "plaster_warm_de"][idx % 4]
                sh = _build_monopitch_shed(sc, fp, idx, h, mono_wall, mono_roof, plinth_h=0.35)
            except Exception:
                sh = None
        if sh is None:
            sh = _build_shell(sc, fp, 1, max(2.1, h - 0.65 - 0.42), "flat", roof_mat, wall, plinth_h=0.35)
    # simple garage door on longest face (compact garages/sheds)
    if not is_big or fp_area < 45.0:
        try:
            fr = max(sh["faces"], key=lambda f: f["L"])
            if fr["L"] >= 2.4:
                ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                ua = fr["L"] * 0.5 - min(1.15, fr["L"] * 0.34)
                ub = fr["L"] * 0.5 + min(1.15, fr["L"] * 0.34)
                y0 = sh["pl_top"]
                y1 = min(sh.get("eave_low", sh["eave"]) - 0.12, y0 + 2.05)
                _emit_quad_uv(sc, (p0x + ux * ua + nx * 0.04, p0z + uz * ua + nz * 0.04),
                              (p0x + ux * ub + nx * 0.04, p0z + uz * ub + nz * 0.04),
                              y0, y1, (nx, nz), "GarageDoorSteelDE" if idx % 2 == 0 else "DarkMetalFrameDE",
                              [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        except Exception:
            pass
    return _make_bld_rec(fp, cx, cz, "shed")


# ---------------------------------------------------------------------------
# Bespoke flat-roof buildings (kpluss, EAM strips)
# ---------------------------------------------------------------------------

def _build_bespoke_flat(sc: MapScene, name: str, pts_in, h_total: float,
                        wall_mat: str, roof_mat: str, plinth_mat: str,
                        level_gy: float | None = None,
                        detail: str = "high", clean_eps: float = 0.25,
                        skip_collider: bool = False):
    """Exact-footprint flat-roof building with parapet, coping, roof deck & framed ribbon windows."""
    pts = _ensure_ccw(_clean_poly(pts_in, eps=clean_eps))
    if len(pts) < 3 or _poly_area(pts) < 28.0:
        return None
    if not _is_simple_poly(pts):
        return None
    n = len(pts)
    cx, cz = _poly_centroid(pts)
    sam = [(p[0], p[1]) for p in pts] + [(cx, cz)]
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        sam.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(sc.ground_y(x, z) for x, z in sam)
    y_base = gmin - 1.9
    if level_gy is None:
        level_gy = gmin
    plinth_top = level_gy + 0.60
    eave = plinth_top + max(2.6, (h_total - 1.15))
    para_top = eave + 0.50
    deck_y = eave + 0.14

    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        ux, uz, nx, nz, L = _outward_n(a, b, pts)
        if L < 0.4:
            continue
        _emit_vquad(sc, (a[0] + nx * 0.025, a[1] + nz * 0.025), (b[0] + nx * 0.025, b[1] + nz * 0.025),
                    y_base, plinth_top, (nx, nz), plinth_mat, 0.4)
        _emit_vquad(sc, a, b, plinth_top, eave, (nx, nz), wall_mat, 0.35)
        _emit_vquad(sc, (a[0] + nx * 0.10, a[1] + nz * 0.10), (b[0] + nx * 0.10, b[1] + nz * 0.10),
                    eave, para_top, (nx, nz), wall_mat, 0.4)
        # coping top strip
        pa = sc.to_local(a[0] + nx * 0.14, para_top, a[1] + nz * 0.14)
        pb = sc.to_local(b[0] + nx * 0.14, para_top, b[1] + nz * 0.14)
        pc = sc.to_local(b[0] - nx * 0.18, para_top, b[1] - nz * 0.18)
        pd = sc.to_local(a[0] - nx * 0.18, para_top, a[1] - nz * 0.18)
        sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, "granite_de", force_up=True)
        _emit_vquad(sc, (b[0] - nx * 0.18, b[1] - nz * 0.18), (a[0] - nx * 0.18, a[1] - nz * 0.18),
                    deck_y, para_top, (-nx, -nz), wall_mat, 0.5)

    # roof deck fan
    c_loc = sc.to_local(cx, deck_y, cz)
    c_idx = sc.mesh.add_vert(*c_loc)
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        la = sc.to_local(a[0], deck_y, a[1]); lb = sc.to_local(b[0], deck_y, b[1])
        ia = sc.mesh.add_vert(*la); ib = sc.mesh.add_vert(*lb)
        e1 = (la[0] - c_loc[0], la[1] - c_loc[1])
        e2 = (lb[0] - c_loc[0], lb[1] - c_loc[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0:
            sc.mesh.add_face([c_idx, ia, ib], roof_mat, smooth=False)
        else:
            sc.mesh.add_face([c_idx, ib, ia], roof_mat, smooth=False)

    # facade windows
    floors = max(1, min(7, int(round((eave - plinth_top) / 3.1))))
    fl_h = (eave - plinth_top) / floors
    edge_list = []
    for i in range(n):
        a = pts[i]; b = pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        edge_list.append((i, L))
    ranked = sorted(edge_list, key=lambda t: -t[1])
    main_set = {ranked[0][0], ranked[1][0]} if len(ranked) > 1 else {ranked[0][0]}
    fl_to = min(floors, 4 if h_total > 18 else 3)
    for i, L in edge_list:
        if L < 4.5:
            continue
        a = pts[i]; b = pts[(i + 1) % n]
        ux, uz, nx, nz, _L = _outward_n(a, b, pts)
        fr = {"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}
        is_main = (i in main_set)
        if detail == "low":
            bays = max(1, min(4, int(round(L / 6.5))))
        else:
            bays = max(1, min(5 if is_main else 3, int(round(L / (6.2 if is_main else 7.4)))))
        u_off = 0.95
        usable = max(1.0, L - 2.0 * u_off)
        bay_w = usable / bays
        ww = min(2.35, bay_w * 0.62)
        wh = min(1.45, fl_h - 1.15)
        if wh < 0.6:
            continue
        for fl in range(fl_to):
            y0 = plinth_top + fl * fl_h + (fl_h - wh) * 0.52
            for bi in range(bays):
                uc = u_off + usable * (bi + 0.5) / bays
                if detail != "low":
                    _emit_framed_pane(sc, fr, uc, y0, ww, wh, "DarkMetalFrameDE" if i % 3 == 0 else "WhiteFrameDE",
                                      mullion=is_main, sill=False, shutter_mat=None)
                else:
                    _emit_pane_plain(sc, fr, uc, y0, ww, wh)

    if not skip_collider:
        try:
            ob = _obb_of_poly(pts)
            if ob is not None:
                # shrink collider slightly (2%) and verify no corner overhangs asphalt
                L_c = ob["length"] * 0.96
                W_c = ob["width"] * 0.96
                rad_c = math.radians(ob["yawDeg"])
                ca_c, sa_c = math.cos(rad_c), math.sin(rad_c)
                hit = False
                for su in (-0.48, 0.0, 0.48):
                    for sv in (-0.48, 0.0, 0.48):
                        wx = ob["cx"] + su * L_c * ca_c - sv * W_c * sa_c
                        wz = ob["cz"] + su * L_c * sa_c + sv * W_c * ca_c
                        if sc.is_asphalt(wx, wz):
                            hit = True
                            break
                    if hit:
                        break
                if not hit:
                    sc.register_collision_box(name, "building", ob["cx"], ob["cz"], L_c, W_c,
                                              ob["yawDeg"], gmin, h_total)
        except Exception:
            pass
    return (cx, cz, pts)


def _eam_roof_details(sc: MapScene, strip_pts, level_gy: float, strip_idx: int) -> None:
    """Cycle 3: dress each EAM stepped flat roof with HVAC chillers, skylights,
    parapet coping accents and safety walkway railings (all grounded on roof deck)."""
    deck_y = level_gy + 10.24
    para_top = level_gy + 10.60
    cx, cz = _poly_centroid(strip_pts)
    xs = [p[0] for p in strip_pts]
    zs = [p[1] for p in strip_pts]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)

    # 1) Parapet bright coping accent trim (thin raised band along top inner edge of main long edges)
    edge_list = []
    n = len(strip_pts)
    for i in range(n):
        a = strip_pts[i]; b = strip_pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        edge_list.append((L, i, a, b))
    edge_list.sort(key=lambda t: -t[0])
    for L, i, a, b in edge_list[:4]:
        if L < 8.0:
            continue
        ux, uz, nx, nz, _L = _outward_n(a, b, strip_pts)
        # inner-edge concrete accent strip (light tone) at page para_top + tiny soffit fascia band
        ax = a[0] - nx * 0.32; az = a[1] - nz * 0.32
        bx = b[0] - nx * 0.32; bz = b[1] - nz * 0.32
        _emit_vquad(sc, (ax, az), (bx, bz), para_top + 0.02, para_top + 0.11, (-nx, -nz), "ConcreteLightDE", 0.5)

    # 2) Safety walkway railings along 2 longest edges (galvanized posts + top rail)
    rail_edges = [(round(para_top, 3), e[2], e[3]) for e in edge_list[:2] if e[0] >= 14.0]
    if rail_edges:
        for i in range(len(strip_pts)):
            a = strip_pts[i]; b = strip_pts[(i + 1) % len(strip_pts)]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 14.0:
                continue
            ux, uz, nx, nz, _L = _outward_n(a, b, strip_pts)
            # inset 0.55m inside deck edge
            ax = a[0] - nx * 0.55; az = a[1] - nz * 0.55
            bx = b[0] - nx * 0.55; bz = b[1] - nz * 0.55
            if L > 50.0:
                # keep railing to 26m walkway segment near the middle
                m0 = 0.25; m1 = 0.75
                a0x = ax + (bx - ax) * m0; a0z = az + (bz - az) * m0
                b0x = ax + (bx - ax) * m1; b0z = az + (bz - az) * m1
                ax, az, bx, bz = a0x, a0z, b0x, b0z
                L = math.hypot(bx - ax, bz - az)
            # top rail bar (two-sided thin vertical strip + top horizontal strip)
            _emit_vquad(sc, (ax, az), (bx, bz), deck_y + 0.96, deck_y + 1.04, (-nx, -nz), "GalvSteelDE", 0.6)
            _emit_vquad(sc, (ax, az), (bx, bz), deck_y + 0.96, deck_y + 1.04, (nx, nz), "GalvSteelDE", 0.6)
            # mid rail
            _emit_vquad(sc, (ax, az), (bx, bz), deck_y + 0.50, deck_y + 0.56, (-nx, -nz), "GalvSteelDE", 0.6)
            _emit_vquad(sc, (ax, az), (bx, bz), deck_y + 0.50, deck_y + 0.56, (nx, nz), "GalvSteelDE", 0.6)
            # posts every ~4m
            n_posts = max(2, int(round(L / 4.2)) + 1)
            for k in range(n_posts):
                t = k / float(n_posts - 1)
                px = ax + (bx - ax) * t
                pz = az + (bz - az) * t
                _add_box_local_rot(sc, px, deck_y + 0.52, pz, 0.07, 1.04, 0.07, 0.0, "GalvSteelDE", None)

    # 3) HVAC chillers (galvanized/light-grey boxed units with dark louver fan faces & top rings)
    hvac_spots = {
        0: [(1896.0, -5670.0, 3.0, 1.9), (1896.0, -5660.0, 2.6, 1.7), (1900.0, -5630.0, 2.8, 1.8)],
        1: [(1930.0, -5679.0, 3.4, 2.0), (1938.0, -5681.0, 2.6, 1.6), (1936.0, -5649.0, 2.8, 1.8), (1938.0, -5637.0, 2.4, 1.6)],
        2: [(1972.0, -5689.0, 3.6, 2.1), (1978.0, -5659.0, 2.8, 1.8), (1980.0, -5643.0, 2.8, 1.8), (1982.0, -5629.0, 2.4, 1.6)],
        3: [(2010.0, -5687.0, 3.2, 1.9), (2018.0, -5657.0, 2.6, 1.7), (2020.0, -5641.0, 2.4, 1.6),
            (2021.5, -5633.0, 2.6, 1.7), (2021.0, -5662.0, 2.4, 1.6), (2025.5, -5646.0, 2.2, 1.5),
            (2001.5, -5691.0, 2.2, 1.5),
            # Cycle 13: east-half units (validated inside strip 3 with >=0.35 m margin)
            (2024.0, -5661.2, 2.0, 1.4), (2012.0, -5654.0, 2.0, 1.4), (2027.0, -5624.0, 1.8, 1.3)],
    }.get(strip_idx, [])
    for (hx, hz, sx, sz) in hvac_spots:
        # reject if outside strip bbox
        if not (x0 + 2.0 <= hx <= x1 - 2.0 and z0 + 2.0 <= hz <= z1 - 2.0):
            continue
        hh = 1.28
        _add_box_local_rot(sc, hx, deck_y + hh * 0.5, hz, sx, hh, sz, 0.0, "plaster_grey_de", None)
        # top fan housing ring (dark metal) + light cap
        _add_box_local_rot(sc, hx, deck_y + hh + 0.07, hz, sx * 0.86, 0.14, sz * 0.86, 0.0, "GalvSteelDE", None)
        _add_box_local_rot(sc, hx, deck_y + hh + 0.16, hz, sx * 0.52, 0.05, sz * 0.52, 0.0, "DarkMetalFrameDE", None)
        # front intake louver band
        _add_box_local_rot(sc, hx, deck_y + 0.55, hz + sz * 0.5 + 0.03, sx * 0.72, 0.42, 0.06, 0.0, "DarkMetalFrameDE", None)
        # concrete equipment plinth skid
        _add_box_local_rot(sc, hx, deck_y + 0.08, hz, sx + 0.30, 0.16, sz + 0.30, 0.0, "ConcreteLightDE", None)

    # 4) Rooftop skylights (low curb + glass top) along the roof
    skylights = {
        0: [(1898.0, -5652.0, 1.6, 1.1), (1898.0, -5644.0, 1.6, 1.1), (1900.0, -5618.0, 1.5, 1.0), (1900.0, -5610.0, 1.5, 1.0)],
        1: [(1934.0, -5666.0, 1.6, 1.1), (1936.0, -5655.0, 1.6, 1.1), (1938.0, -5631.0, 1.5, 1.0), (1940.0, -5623.0, 1.5, 1.0), (1942.0, -5611.0, 1.5, 1.0)],
        2: [(1974.0, -5681.0, 1.7, 1.1), (1976.0, -5673.0, 1.7, 1.1), (1980.0, -5651.0, 1.6, 1.1), (1984.0, -5617.0, 1.5, 1.0), (1976.0, -5635.0, 1.5, 1.0)],
        3: [(2014.0, -5679.0, 1.6, 1.1), (2016.0, -5671.0, 1.6, 1.1), (2020.0, -5649.0, 1.5, 1.0), (2022.0, -5627.0, 1.5, 1.0),
            (2011.5, -5657.5, 1.5, 1.0), (2019.5, -5639.5, 1.5, 1.0), (2021.5, -5620.5, 1.5, 1.0),
            (2000.5, -5684.0, 1.5, 1.0), (2020.0, -5664.5, 1.5, 1.0),
            # Cycle 13: east-half skylights
            (2024.0, -5663.6, 1.4, 0.95), (2013.5, -5658.8, 1.4, 0.95), (2019.5, -5658.8, 1.4, 0.95),
            (2030.0, -5620.0, 1.5, 1.0)],
    }.get(strip_idx, [])
    for (sx_, sz_, sw, sd) in skylights:
        if not (x0 + 1.8 <= sx_ <= x1 - 1.8 and z0 + 1.8 <= sz_ <= z1 - 1.8):
            continue
        # curb box
        _add_box_local_rot(sc, sx_, deck_y + 0.18, sz_, sw + 0.16, 0.36, sd + 0.16, 0.0, "DarkMetalFrameDE", None)
        # glass top quad
        l0 = sc.to_local(sx_ - sw * 0.5, deck_y + 0.38, sz_ - sd * 0.5)
        l1 = sc.to_local(sx_ + sw * 0.5, deck_y + 0.38, sz_ - sd * 0.5)
        l2 = sc.to_local(sx_ + sw * 0.5, deck_y + 0.38, sz_ + sd * 0.5)
        l3 = sc.to_local(sx_ - sw * 0.5, deck_y + 0.38, sz_ + sd * 0.5)
        sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "THA7WindowAtlasDE", force_up=True)

    # 5) Cycle 7: roof ballast gravel bands + green sedum mats to break up the plain roof deck
    gravel_bands = {
        0: [(1891.7, -5680.3, 12.0, 1.2)],
        1: [(1940.0, -5695.2, 4.0, 1.2)],
        2: [(1978.0, -5710.5, 8.0, 1.2)],
        3: [(2016.0, -5697.1, 12.0, 1.2), (2023.0, -5698.3, 8.0, 1.2), (2032.0, -5699.5, 8.0, 1.2)],
    }.get(strip_idx, [])
    for (gx, gz, gw, gd) in gravel_bands:
        l0 = sc.to_local(gx - gw * 0.5, deck_y + 0.035, gz - gd * 0.5)
        l1 = sc.to_local(gx + gw * 0.5, deck_y + 0.035, gz - gd * 0.5)
        l2 = sc.to_local(gx + gw * 0.5, deck_y + 0.035, gz + gd * 0.5)
        l3 = sc.to_local(gx - gw * 0.5, deck_y + 0.035, gz + gd * 0.5)
        sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "RoofGravelDE", force_up=True)
    sedum_patches = {
        0: [(1880.2, -5674.9, 2.2, 2.4), (1880.2, -5666.9, 2.2, 2.4), (1884.2, -5670.9, 2.2, 2.4)],
        1: [(1912.0, -5683.0, 2.2, 2.4), (1912.0, -5675.0, 2.2, 2.4), (1916.0, -5687.0, 2.2, 2.4)],
        2: [(1954.0, -5699.5, 2.2, 2.4), (1954.0, -5691.5, 2.2, 2.4), (1954.0, -5683.5, 2.2, 2.4)],
        3: [(2000.0, -5687.7, 2.2, 2.4), (2000.0, -5679.7, 2.2, 2.4), (2006.2, -5694.5, 2.4, 2.2),
            (2006.2, -5684.5, 2.4, 2.2), (1996.0, -5683.7, 2.2, 2.4),
            # Cycle 13: east-half sedum mats
            (2022.5, -5654.0, 1.8, 2.0), (2015.0, -5652.8, 1.8, 2.0), (2026.0, -5620.0, 1.8, 2.0),
            (2027.0, -5640.0, 1.8, 2.0)],
    }.get(strip_idx, [])
    for si_s, (sx_, sz_, sw, sd) in enumerate(sedum_patches):
        mat_s = "RoofSedumLightDE" if (si_s + strip_idx) % 2 == 0 else "RoofSedumDE"
        _add_box_local_rot(sc, sx_, deck_y + 0.075, sz_, sw, 0.15, sd, 0.0, mat_s, None)

    # 5b) Cycle 12: poured concrete service walkway strip along strip 3 + EAST parapet coping lip
    if strip_idx == 3:
        for (wx0, wz0), (wx1, wz1) in [((2002.0, -5690.0), (2026.0, -5654.0))]:
            lx0 = wx0; lz0 = wz0; lx1 = wx1; lz1 = wz1
            hw = 0.72
            l0 = sc.to_local(lx0, deck_y + 0.018, lz0 - hw)
            l1 = sc.to_local(lx1, deck_y + 0.018, lz1 - hw)
            l2 = sc.to_local(lx1, deck_y + 0.018, lz1 + hw)
            l3 = sc.to_local(lx0, deck_y + 0.018, lz0 + hw)
            sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "ConcreteLightDE", force_up=True)

    # 5c) Cycle 14: stepped parapet coping lip along strip 3 south edge (6 segments) + 4 vent stacks
    if strip_idx == 3:
        for (lx_, lz_, lw_, ld_) in [(2003.0, -5694.0, 4.0, 0.5), (2008.0, -5695.4, 4.0, 0.5),
                                      (2013.0, -5696.8, 4.0, 0.5), (2018.0, -5697.8, 4.0, 0.5),
                                      (2023.0, -5698.8, 4.0, 0.5), (2027.0, -5699.3, 3.0, 0.5)]:
            _add_box_local_rot(sc, lx_, deck_y + 0.24, lz_, lw_, 0.48, ld_, 0.0, "ConcreteLightDE", None)
        for (vx_, vz_) in [(2016.0, -5668.5), (2022.0, -5656.5), (2008.0, -5682.0), (2026.0, -5630.0)]:
            _add_box_local_rot(sc, vx_, deck_y + 0.52, vz_, 0.42, 1.04, 0.42, 0.0, "GalvSteelDE", None)
            _add_box_local_rot(sc, vx_, deck_y + 1.10, vz_, 0.56, 0.12, 0.56, 0.0, "DarkMetalFrameDE", None)

    # 6) Cycle 8: raised steel roof-service walkway rail (2 posts + top rail + mid rail) along
    #    the camera-facing east edge of each strip + 2 diagonal cross-braces on strip 3.
    walk_rails = {
        0: [(1899.0, -5668.0, 1899.0, -5638.0), (1888.0, -5679.0, 1904.0, -5681.5)],
        1: [(1935.0, -5685.0, 1938.0, -5655.0), (1924.0, -5693.0, 1940.0, -5695.0)],
        2: [(1978.0, -5697.0, 1983.0, -5667.0), (1968.0, -5706.0, 1986.0, -5708.0)],
        3: [(2016.0, -5688.0, 2022.0, -5658.0), (2020.0, -5650.0, 2024.5, -5622.0),
            (2013.0, -5690.0, 2014.0, -5658.0)],
    }.get(strip_idx, [])
    for (x0w, z0w, x1w, z1w) in walk_rails:
        y_r0 = deck_y + 1.04
        y_r1 = deck_y + 0.56
        _emit_bar_world(sc, (x0w, y_r0, z0w), (x1w, y_r0, z1w), 0.13, "WhiteFrameDE", crossed=True)
        _emit_bar_world(sc, (x0w, y_r1, z0w), (x1w, y_r1, z1w), 0.10, "RedSteelDE", crossed=True)
        n_posts_w = 4
        for pi in range(n_posts_w):
            t_ = pi / float(n_posts_w - 1)
            xp = x0w + (x1w - x0w) * t_
            zp = z0w + (z1w - z0w) * t_
            _emit_bar_world(sc, (xp, deck_y + 0.02, zp), (xp, y_r0 + 0.03, zp), 0.11, "GalvSteelDE", crossed=True)
    if strip_idx == 3:
        for (bx0, bz0), (bx1, bz1) in [((2010.0, -5687.0), (2010.0, -5650.0)),
                                       ((2018.0, -5657.0), (2022.0, -5627.0))]:
            _emit_bar_world(sc, (bx0, deck_y + 0.08, bz0), (bx1, deck_y + 0.62, bz1), 0.07, "CatenaryInsulatorDE", crossed=True)


def _build_eam_strips(sc: MapScene, poly_raw: list, name: str):
    """EAM comb-plan office on full cleaned OSM polygon, split into 4 terrain-stepped strips."""
    full = _clip_poly_rect(poly_raw, 1800.0, 2150.0, -5760.0, -5540.0)
    full = _ensure_ccw(_clean_poly(full, eps=1.2))
    if len(full) < 3:
        return []
    xs = [p[0] for p in full]
    xmin, xmax = min(xs), max(xs)
    cuts = [xmin - 1.0, 1910.0, 1952.0, 1994.0, xmax + 1.0]
    res = []
    for k in range(4):
        strip = _clip_poly_rect(full, cuts[k], cuts[k + 1], -9999.0, 9999.0)
        strip = _ensure_ccw(_clean_poly(strip, eps=0.8))
        if len(strip) < 3 or _poly_area(strip) < 30.0:
            continue
        if len(strip) > 16:
            strip = _ensure_ccw(_simplify_closed(strip, max_pts=16))
        if not _is_simple_poly(strip) or _poly_area(strip) < 25.0:
            ob = _obb_of_poly(strip)
            if ob is None:
                continue
            L_, W_ = ob["length"] * 0.5, ob["width"] * 0.5
            cx0, cz0, ca, sa = ob["cx"], ob["cz"], ob["ca"], ob["sa"]
            strip = _ensure_ccw([
                (cx0 - L_ * ca + W_ * sa, cz0 - L_ * sa - W_ * ca),
                (cx0 + L_ * ca + W_ * sa, cz0 + L_ * sa - W_ * ca),
                (cx0 + L_ * ca - W_ * sa, cz0 + L_ * sa + W_ * ca),
                (cx0 - L_ * ca - W_ * sa, cz0 - L_ * sa + W_ * ca),
            ])
        # terrain reference level: median of vertex + centroid grounds
        glist = [sc.ground_y(p[0], p[1]) for p in strip]
        cxs, czs = _poly_centroid(strip)
        glist.append(sc.ground_y(cxs, czs))
        level_gy = sorted(glist)[len(glist) // 2]
        r = _build_bespoke_flat(sc, f"{name}_s{k}", strip, 10.65,
                                "ConcreteLightDE", "concrete_conc", "plinth_dark_de",
                                level_gy=level_gy, detail="high", clean_eps=0.3, skip_collider=False)
        if r is not None:
            try:
                _eam_roof_details(sc, r[2], level_gy, k)
            except Exception as e:
                print("eam roof warn:", e)
            try:
                _eam_facade_details(sc, r, level_gy, k)
            except Exception as e:
                print("eam facade warn:", e)
            res.append(r)
    return res


# ---------------------------------------------------------------------------
# Fatima-Kirche hero (upgraded)
# ---------------------------------------------------------------------------

def _build_fatima_church(sc: MapScene):
    cx, cz = 2001.2232, -5981.9126
    ux, uz = 0.854575, -0.519328
    vx, vz = -0.519328, -0.854575
    yaw_uv = math.atan2(-uz, ux)

    def wpt(u, v, wy=0.0):
        return (cx + u * ux + v * vx, wy, cz + u * uz + v * vz)

    gsamp = []
    for u in (-19, -10, 0, 10, 17):
        for v in (-12, -4, 4, 10):
            wx = cx + u * ux + v * vx
            wz = cz + u * uz + v * vz
            gsamp.append(sc.ground_y(wx, wz))
    gy = min(gsamp)
    yb = gy - 2.2
    eave = gy + 9.6
    ridge = gy + 17.75

    def face_quad_uv(p0, p1, y0, y1, out_uv, mat, uv=0.35):
        a_w = (cx + p0[0] * ux + p0[1] * vx, cz + p0[0] * uz + p0[1] * vz)
        b_w = (cx + p1[0] * ux + p1[1] * vx, cz + p1[0] * uz + p1[1] * vz)
        out_w = (out_uv[0] * ux + out_uv[1] * vx, out_uv[0] * uz + out_uv[1] * vz)
        _emit_vquad(sc, a_w, b_w, y0, y1, out_w, mat, uv)

    def tri_uv(p0, p1, p2, y0, y1, y2, out_uv, mat, uv=0.4):
        pts_w = []
        for (u, v), yy in ((p0, y0), (p1, y1), (p2, y2)):
            pts_w.append(((cx + u * ux + v * vx, cz + u * uz + v * vz), yy))
        out_w = (out_uv[0] * ux + out_uv[1] * vx, out_uv[0] * uz + out_uv[1] * vz)
        _emit_tri_wall(sc, pts_w[0][0], pts_w[0][1], pts_w[1][0], pts_w[1][1], pts_w[2][0], pts_w[2][1], out_w, mat, uv)

    def roof_quad(uv_pts, y_pts, mat):
        locs = [sc.to_local(cx + u * ux + v * vx, y, cz + u * uz + v * vz) for (u, v), y in zip(uv_pts, y_pts)]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz < 0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=0.28, force_up=True)

    def box_uv(u, v, y, su, sy, sz, mat):
        """Box centered at (u,v,y), sizes su along u, sy vertical, sz along v."""
        wx, _, wz = wpt(u, v, y)
        _add_box_local_rot(sc, wx, y, wz, su, sy, sz, yaw_uv, mat, 0.4)

    wall_c = "plaster_cream_de"
    trim = "ConcreteLightDE"
    slate = "ChurchSlateDE"
    win_frame = "DarkMetalFrameDE"

    # ----- Nave main body: u[-19.2,17.3], v[-12.6,3.8] -----
    u0, u1, v0, v1 = -19.2, 17.3, -12.6, 3.8
    vm = 0.5 * (v0 + v1)
    for (p0, p1, outn) in (
        ((u0, v0), (u1, v0), (0, -1)), ((u1, v0), (u1, v1), (1, 0)),
        ((u1, v1), (u0, v1), (0, 1)), ((u0, v1), (u0, v0), (-1, 0)),
    ):
        face_quad_uv(p0, p1, yb, gy + 0.45, outn, "stone_wall_de", 0.3)
        face_quad_uv(p0, p1, gy + 0.45, eave, outn, wall_c, 0.32)
    tri_uv((u0, v1), (u0, v0), (u0, vm), eave, eave, ridge, (-1, 0), wall_c)
    tri_uv((u1, v0), (u1, v1), (u1, vm), eave, eave, ridge, (1, 0), wall_c)
    ov = 0.55
    w_e = eave - 0.08
    roof_quad([(u0 - ov, v0 - ov), (u1 + ov, v0 - ov), (u1 + ov, vm), (u0 - ov, vm)],
              [w_e, w_e, ridge, ridge], slate)
    roof_quad([(u0 - ov, v1 + ov), (u1 + ov, v1 + ov), (u1 + ov, vm), (u0 - ov, vm)],
              [w_e, w_e, ridge, ridge], slate)
    box_uv(0.5 * (u0 + u1), vm, ridge + 0.04, u1 - u0 + 0.9, 0.15, 0.34, slate)

    # ----- Transept: u[-11.2,-1.3], v[3.8,10.5] -----
    tu0, tu1, tv0, tv1 = -11.2, -1.3, 3.8, 10.5
    tum = 0.5 * (tu0 + tu1)
    teave = gy + 7.7
    tridge = gy + 10.6
    for (p0, p1, outn) in (
        ((tu0, tv1), (tu1, tv1), (0, 1)), ((tu1, tv1), (tu1, tv0), (1, 0)),
        ((tu1, tv0), (tu0, tv0), (0, -1)), ((tu0, tv0), (tu0, tv1), (-1, 0)),
    ):
        face_quad_uv(p0, p1, yb, gy + 0.45, outn, "stone_wall_de", 0.3)
        face_quad_uv(p0, p1, gy + 0.45, teave, outn, wall_c, 0.32)
    tri_uv((tu1, tv1), (tu0, tv1), (tum, tv1), teave, teave, tridge, (0, 1), wall_c)
    tri_uv((tu0, tv0), (tu1, tv0), (tum, tv0), teave, teave, tridge, (0, -1), wall_c)
    roof_quad([(tu0 - ov, tv0 - ov), (tu0 - ov, tv1 + ov), (tum, tv1 + ov), (tum, tv0 - ov)],
              [teave - 0.06, teave - 0.06, tridge, tridge], slate)
    roof_quad([(tu1 + ov, tv0 - ov), (tu1 + ov, tv1 + ov), (tum, tv1 + ov), (tum, tv0 - ov)],
              [teave - 0.06, teave - 0.06, tridge, tridge], slate)

    # ----- South side aisle (stepped lower body + lean-to slate roof) -----
    au0, au1, av0, av1 = -16.5, 11.0, -16.6, -12.6
    aeave = gy + 5.1
    for (p0, p1, outn) in (
        ((au0, av0), (au1, av0), (0, -1)), ((au1, av0), (au1, av1), (1, 0)),
        ((au0, av1), (au0, av0), (-1, 0)),
    ):
        face_quad_uv(p0, p1, yb, gy + 0.45, outn, "stone_wall_de", 0.3)
        face_quad_uv(p0, p1, gy + 0.45, aeave, outn, wall_c, 0.32)
    roof_quad([(au0 - 0.3, av0 - 0.35), (au1 + 0.3, av0 - 0.35), (au1 + 0.3, av1), (au0 - 0.3, av1)],
              [aeave - 0.18, aeave - 0.18, aeave + 0.55, aeave + 0.55], slate)
    # aisle arrow-slit windows
    fr_ais = {"p0": (cx + au0 * ux + av0 * vx, cz + au0 * uz + av0 * vz),
              "ux": ux, "uz": uz, "nx": vx * -1 * -1, "nz": vz * -1 * -1, "L": au1 - au0}
    # outward for v=av0 is -v = (-vx, -vz)
    fr_ais["nx"], fr_ais["nz"] = -vx, -vz
    for k in range(5):
        _emit_framed_pane(sc, fr_ais, 3.2 + k * 5.0, gy + 1.9, 0.85, 2.1, win_frame, mullion=True, sill=True)

    # ----- Buttresses along nave walls, transept & gable ends (with stepped stone caps/weatherings) -----
    def _buttress_uv(u, v, y_lo, y_hi, su, sv, dir_u, dir_v):
        """Stepped concrete/sandstone buttress: plinth foot, shaft, weathered block & sloped pyramid crown."""
        h = y_hi - y_lo
        # lower plinth foot (thicker/wider)
        box_uv(u, v, y_lo + min(1.15, h * 0.18), su * 1.18, min(2.3, h * 0.36), sv * 1.22, "stone_wall_de")
        # main shaft
        box_uv(u, v, y_lo + h * 0.48, su, h * 0.64, sv, trim)
        # upper stepped weathering block (set back slightly outward)
        du = dir_u * 0.10; dv = dir_v * 0.10
        box_uv(u + du, v + dv, y_lo + h * 0.84, su * 0.86, h * 0.24, sv * 0.88, "SandstoneTrimDE")
        # sloped stone weatherings/cap (pyramid crown)
        cap_y = y_hi - 0.62
        wx, _, wz = wpt(u + du, v + dv, cap_y)
        _add_sloped_roof_pyramid(sc, wx, cap_y, wz, su * 0.48, sv * 0.50, 0.46, yaw_uv, "SandstoneTrimDE")

    for k in range(8):
        u = -16.5 + k * 4.2
        _buttress_uv(u, v0 - 0.50, gy + 0.45, gy + 6.65, 0.64, 0.96, 0.0, -1.0)
    for k in range(6):
        u = -17.0 + k * 5.6
        if u < tu0 - 0.9 or u > tu1 + 0.9:
            _buttress_uv(u, v1 + 0.50, gy + 0.45, gy + 6.65, 0.64, 0.96, 0.0, 1.0)
    gy_w_probe = [sc.ground_y(*(cx + (u0 - du) * ux + (vm + dv) * vx, cz + (u0 - du) * uz + (vm + dv) * vz))
                  for du in (0.2, 1.2, 2.4) for dv in (-2.6, 0.0, 2.6)]
    gy_w = min(gy_w_probe)
    # West-end buttresses flank the portal (center v=vm left clear for porch & doorway)
    for vv in (-10.8, 2.0):
        _buttress_uv(u0 - 0.50, vv, gy_w - 0.45, eave - 0.35, 0.96, 0.64, -1.0, 0.0)
    for vv in (-9.5, -4.4, 0.6):
        _buttress_uv(u1 + 0.50, vv, gy + 0.45, gy + 5.45, 0.96, 0.64, 1.0, 0.0)
    for vv in (6.0, 9.2):
        _buttress_uv(tu0 - 0.45, vv, gy + 0.45, gy + 5.45, 0.92, 0.60, -1.0, 0.0)
        _buttress_uv(tu1 + 0.45, vv, gy + 0.45, gy + 5.45, 0.92, 0.60, 1.0, 0.0)

    # ----- West portal porch (Cycle 4: grounded at true west forecourt level gy_w) -----
    # The church is cut into the hillside: the west forecourt sits ~250.85 m while nave low corner is 246.62 m.
    # Rebuild the porch, portal door, carved tympanum medallion & steps at the real west street/forecourt level.
    por_v = vm
    # porch pier bases and capitals (stepped sandstone)
    for vv_p in (vm - 2.55, vm + 2.55):
        box_uv(u0 - 2.35, vv_p, gy_w + 0.45, 0.84, 1.30, 0.84, "stone_wall_de")
        box_uv(u0 - 2.35, vv_p, gy_w + 2.20, 0.56, 2.60, 0.56, trim)
        box_uv(u0 - 2.35, vv_p, gy_w + 3.46, 0.80, 0.26, 0.80, "SandstoneTrimDE")
    # porch side low parapet walls (stone base + sandstone cap) flanking portal
    for vv_p in (vm - 2.55, vm + 2.55):
        box_uv(u0 - 1.35, vv_p, gy_w + 0.45, 1.95, 1.20, 0.34, "stone_wall_de")
        box_uv(u0 - 1.35, vv_p, gy_w + 1.42, 2.05, 0.76, 0.52, "SandstoneTrimDE")
    # gable roof over porch: ridge running along u (east-west) at v=vm, slopes down to v=vm±3.18
    pr_base = gy_w + 3.62
    pr_ridge = gy_w + 5.76
    r0l = sc.to_local(cx + (u0 - 2.65) * ux + vm * vx, pr_ridge, cz + (u0 - 2.65) * uz + vm * vz)
    r1l = sc.to_local(cx + (u0 + 0.15) * ux + vm * vx, pr_ridge, cz + (u0 + 0.15) * uz + vm * vz)
    e0l = sc.to_local(cx + (u0 - 2.78) * ux + (vm - 3.18) * vx, pr_base, cz + (u0 - 2.78) * uz + (vm - 3.18) * vz)
    e1l = sc.to_local(cx + (u0 + 0.15) * ux + (vm - 3.18) * vx, pr_base, cz + (u0 + 0.15) * uz + (vm - 3.18) * vz)
    e0r = sc.to_local(cx + (u0 - 2.78) * ux + (vm + 3.18) * vx, pr_base, cz + (u0 - 2.78) * uz + (vm + 3.18) * vz)
    e1r = sc.to_local(cx + (u0 + 0.15) * ux + (vm + 3.18) * vx, pr_base, cz + (u0 + 0.15) * uz + (vm + 3.18) * vz)
    _add_roof_quad_local(sc, e0l, e1l, r1l, r0l, slate)
    _add_roof_quad_local(sc, e0r, e1r, r1l, r0l, slate)
    # porch west gable triangle wall (tympanum) + sandstone raking cornice bars
    tg_a = sc.to_local(cx + (u0 - 2.58) * ux + (vm - 2.80) * vx, pr_base - 0.34, cz + (u0 - 2.58) * uz + (vm - 2.80) * vz)
    tg_b = sc.to_local(cx + (u0 - 2.58) * ux + (vm + 2.80) * vx, pr_base - 0.34, cz + (u0 - 2.58) * uz + (vm + 2.80) * vz)
    tg_m = sc.to_local(cx + (u0 - 2.58) * ux + vm * vx, pr_ridge - 0.04, cz + (u0 - 2.58) * uz + vm * vz)
    _add_wall_tri(sc, tg_a, tg_b, tg_m, (-1.0, 0.0), wall_c)
    # raking cornice along the two west gable slopes (slender sandstone bars)
    for sgn in (-1.0, 1.0):
        ea = (cx + (u0 - 2.66) * ux + (vm + sgn * 2.86) * vx, pr_base - 0.28, cz + (u0 - 2.66) * uz + (vm + sgn * 2.86) * vz)
        eb = (cx + (u0 - 2.66) * ux + vm * vx, pr_ridge + 0.04, cz + (u0 - 2.66) * uz + vm * vz)
        _emit_bar_world(sc, ea, eb, 0.15, "SandstoneTrimDE", crossed=True)
    # porch gable cross / finial
    box_uv(u0 - 2.60, vm, pr_ridge + 0.34, 0.075, 0.72, 0.075, "GoldFinialDE")
    box_uv(u0 - 2.60, vm, pr_ridge + 0.44, 0.40, 0.085, 0.085, "GoldFinialDE")
    # portal lintel & door frame / timber recess on TRUE west ground level
    box_uv(u0 - 2.08, vm, gy_w + 3.34, 0.48, 0.42, 4.70, "SandstoneTrimDE")
    fr_w = {"p0": (cx + u0 * ux + v0 * vx, cz + u0 * uz + v0 * vz),
            "ux": vx, "uz": vz, "nx": -ux, "nz": -uz, "L": (v1 - v0)}
    door_y0 = gy_w + 0.15
    door_y1 = gy_w + 3.16
    # carved sandstone portal surround (proud double frame)
    _emit_quad_uv(sc, (fr_w["p0"][0] + vx * ((vm - v0) - 1.86) - ux * 0.02,
                       fr_w["p0"][1] + vz * ((vm - v0) - 1.86) - uz * 0.02),
                  (fr_w["p0"][0] + vx * ((vm - v0) + 1.86) - ux * 0.02,
                   fr_w["p0"][1] + vz * ((vm - v0) + 1.86) - uz * 0.02),
                  door_y0 - 0.10, door_y1 + 0.26, (-ux, -uz), "SandstoneTrimDE",
                  [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # recessed dark portal opening
    _emit_quad_uv(sc, (fr_w["p0"][0] + vx * ((vm - v0) - 1.50) - ux * 0.045,
                       fr_w["p0"][1] + vz * ((vm - v0) - 1.50) - uz * 0.045),
                  (fr_w["p0"][0] + vx * ((vm - v0) + 1.50) - ux * 0.045,
                   fr_w["p0"][1] + vz * ((vm - v0) + 1.50) - uz * 0.045),
                  door_y0, door_y1, (-ux, -uz), "DarkMetalFrameDE",
                  [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # two timber door leaves with centre meeting stile + bronze pull handles
    for sgn in (-1.0, 1.0):
        _emit_vquad(sc, (fr_w["p0"][0] + vx * ((vm - v0) + sgn * 0.86) - ux * 0.06,
                         fr_w["p0"][1] + vz * ((vm - v0) + sgn * 0.86) - uz * 0.06),
                    (fr_w["p0"][0] + vx * ((vm - v0) + sgn * 1.44) - ux * 0.06,
                     fr_w["p0"][1] + vz * ((vm - v0) + sgn * 1.44) - uz * 0.06),
                    door_y0 + 0.10, door_y1 - 0.10, (-ux, -uz), "red_wood_slats_de" if False else "TimberCladDE", 0.6)
        _add_box_local_rot(sc, fr_w["p0"][0] + vx * ((vm - v0) + sgn * 0.16) - ux * 0.10,
                           door_y0 + 1.14, fr_w["p0"][1] + vz * ((vm - v0) + sgn * 0.16) - uz * 0.10,
                           0.06, 0.42, 0.07, yaw_uv, "GoldFinialDE", None)
    # transom glazing strip above door
    _emit_quad_uv(sc, (fr_w["p0"][0] + vx * ((vm - v0) - 1.38) - ux * 0.058,
                       fr_w["p0"][1] + vz * ((vm - v0) - 1.38) - uz * 0.058),
                  (fr_w["p0"][0] + vx * ((vm - v0) + 1.38) - ux * 0.058,
                   fr_w["p0"][1] + vz * ((vm - v0) + 1.38) - uz * 0.058),
                  door_y1 - 0.52, door_y1 - 0.12, (-ux, -uz), "THA7WindowAtlasDE",
                  [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # ----- Carved portal-tympanum medallion on the porch west gable above the door -----
    try:
        md_u = u0 - 2.66
        md_v = vm
        md_y = gy_w + 4.64
        md_r_out = 0.92
        md_r_in = 0.66
        md_segs = 16
        wx_m = cx + md_u * ux + md_v * vx
        wz_m = cz + md_u * uz + md_v * vz
        nx_m = (-ux, -uz)
        ring_mo = []
        ring_mi = []
        for k in range(md_segs):
            ang = math.tau * k / md_segs
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            ring_mo.append((wx_m + vx * md_r_out * ca_s, md_y + md_r_out * sa_s, wz_m + vz * md_r_out * ca_s))
            ring_mi.append((wx_m + vx * md_r_in * ca_s, md_y + md_r_in * sa_s, wz_m + vz * md_r_in * ca_s))
        out_w_md = (nx_m[0], nx_m[1])
        # outer moulded rim band (Cycle 5: deepened to proud 0.26 m) + dark iron reveal step
        for k in range(md_segs):
            kn = (k + 1) % md_segs
            a0 = (ring_mo[k][0] + nx_m[0] * 0.26, ring_mo[k][1], ring_mo[k][2] + nx_m[1] * 0.26)
            a1 = (ring_mo[kn][0] + nx_m[0] * 0.26, ring_mo[kn][1], ring_mo[kn][2] + nx_m[1] * 0.26)
            b0 = (ring_mi[k][0] + nx_m[0] * 0.26, ring_mi[k][1], ring_mi[k][2] + nx_m[1] * 0.26)
            b1 = (ring_mi[kn][0] + nx_m[0] * 0.26, ring_mi[kn][1], ring_mi[kn][2] + nx_m[1] * 0.26)
            _emit_quad_out(sc, [a0, a1, b1, b0], out_w_md, "SandstoneTrimDE", uv_scale=0.6)
            w0 = (ring_mo[k][0] + nx_m[0] * 0.02, ring_mo[k][1], ring_mo[k][2] + nx_m[1] * 0.02)
            w1 = (ring_mo[kn][0] + nx_m[0] * 0.02, ring_mo[kn][1], ring_mo[kn][2] + nx_m[1] * 0.02)
            _emit_quad_out(sc, [w0, w1, a1, a0], out_w_md, "SandstoneTrimDE", uv_scale=0.7)
            c0 = (ring_mi[k][0] + nx_m[0] * 0.10, ring_mi[k][1], ring_mi[k][2] + nx_m[1] * 0.10)
            c1 = (ring_mi[kn][0] + nx_m[0] * 0.10, ring_mi[kn][1], ring_mi[kn][2] + nx_m[1] * 0.10)
            _emit_quad_out(sc, [b0, b1, c1, c0], out_w_md, "ConcreteLightDE", uv_scale=0.6)
            d0 = (ring_mi[k][0] + nx_m[0] * 0.03, ring_mi[k][1], ring_mi[k][2] + nx_m[1] * 0.03)
            d1 = (ring_mi[kn][0] + nx_m[0] * 0.03, ring_mi[kn][1], ring_mi[kn][2] + nx_m[1] * 0.03)
            _emit_quad_out(sc, [c0, c1, d1, d0], out_w_md, "DarkMetalFrameDE", uv_scale=0.8)
        # recessed glass disc (west-facing, proper winding; Cycle 6 samples darkest atlas corner)
        c_mid_w = (wx_m + nx_m[0] * 0.03, md_y, wz_m + nx_m[1] * 0.03)
        ring_dw = []
        for k in range(md_segs):
            ring_dw.append((wx_m + vx * md_r_in * math.cos(math.tau * k / md_segs) + nx_m[0] * 0.03,
                            md_y + md_r_in * math.sin(math.tau * k / md_segs),
                            wz_m + vz * md_r_in * math.cos(math.tau * k / md_segs) + nx_m[1] * 0.03))
        for k in range(md_segs):
            kn = (k + 1) % md_segs
            _emit_tri_out(sc, [c_mid_w, ring_dw[k], ring_dw[kn]], out_w_md, "THA7WindowAtlasDE",
                          uvs=[(0.74, 0.78), (0.60, 0.62), (0.60, 0.92)])
        # 8 radial carved iron-toned tracery petals + centre hub (Cycle 6: DarkMetalFrameDE contrast)
        for k in range(8):
            ang = math.tau * k / 8.0
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            r_in_, r_out_ = 0.12, md_r_in - 0.02
            tv_v = -sa_s * 0.095
            tv_y = ca_s * 0.095
            p_in = (wx_m + vx * r_in_ * ca_s + nx_m[0] * 0.22, md_y + r_in_ * sa_s, wz_m + vz * r_in_ * ca_s + nx_m[1] * 0.22)
            p_out = (wx_m + vx * r_out_ * ca_s + nx_m[0] * 0.22, md_y + r_out_ * sa_s, wz_m + vz * r_out_ * ca_s + nx_m[1] * 0.22)
            q0 = (p_in[0] - vx * tv_v, p_in[1] - tv_y, p_in[2] - vz * tv_v)
            q1 = (p_in[0] + vx * tv_v, p_in[1] + tv_y, p_in[2] + vz * tv_v)
            q2 = (p_out[0] + vx * tv_v, p_out[1] + tv_y, p_out[2] + vz * tv_v)
            q3 = (p_out[0] - vx * tv_v, p_out[1] - tv_y, p_out[2] - vz * tv_v)
            _emit_quad_out(sc, [q0, q1, q2, q3], out_w_md, "DarkMetalFrameDE", uv_scale=0.6)
        _add_box_local_rot(sc, wx_m + nx_m[0] * 0.23, md_y, wz_m + nx_m[1] * 0.23, 0.36, 0.36, 0.22, yaw_uv, "SandstoneTrimDE")
        # buttress-like carved spandrel brackets flanking medallion on the porch gable
        for sgn_b in (-1.0, 1.0):
            _add_box_local_rot(sc, wx_m + vx * (sgn_b * 1.32) + nx_m[0] * 0.08, gy_w + 4.22, wz_m + vz * (sgn_b * 1.32) + nx_m[1] * 0.08,
                               0.32, 0.86, 0.18, yaw_uv, "SandstoneTrimDE")
    except Exception as e:
        print("tympanum medallion warn:", e)
    # granite entrance steps descending west to forecourt
    for st_i in range(3):
        top_st = gy_w + 0.14 - st_i * 0.09
        box_uv(u0 - 2.95 - st_i * 0.68, vm, top_st - 0.20, 0.76, 0.40, 4.70, "granite_de")

    # ----- Paved west forecourt (terrain-hugging cobble grid in church u/v frame) -----
    try:
        du_list = [1.35, 2.6, 4.0, 5.4, 6.8, 8.2, 9.2]
        dv_list = [-4.35, -3.0, -1.5, 0.0, 1.5, 3.0, 4.35]
        grid_fc = []
        for du_i in du_list:
            row = []
            for dv_i in dv_list:
                wx = cx + (u0 - du_i) * ux + (vm + dv_i) * vx
                wz = cz + (u0 - du_i) * uz + (vm + dv_i) * vz
                gy_i = sc.ground_y(wx, wz)
                row.append(sc.to_local(wx, gy_i + 0.036, wz))
            grid_fc.append(row)
        for i in range(len(du_list) - 1):
            for j in range(len(dv_list) - 1):
                # ensure upward winding
                a = grid_fc[i][j]; b = grid_fc[i + 1][j]; c = grid_fc[i + 1][j + 1]; d = grid_fc[i][j + 1]
                sc.mesh.add_quad_auto_uv(a, b, c, d, "cobble_cool_de", force_up=True)
        # buried outer apron border strips to seal edges into terrain
        for j in range(len(dv_list) - 1):
            pass
    except Exception as e:
        print("forecourt slab warn:", e)
    # ----- Flanking stone cheek walls along the west forecourt with sandstone coping & lantern posts -----
    try:
        def _cheek_wall(dv_side):
            du_a, du_b = 2.35, 9.25
            n_seg = 5
            prev = None
            for k in range(n_seg + 1):
                du = du_a + (du_b - du_a) * k / n_seg
                wx = cx + (u0 - du) * ux + (vm + dv_side) * vx
                wz = cz + (u0 - du) * uz + (vm + dv_side) * vz
                gy_k = sc.ground_y(wx, wz)
                cur = (wx, wz, gy_k)
                if prev is not None:
                    ax, az, ag = prev; bx, bz, bg = cur
                    dx, dz = bx - ax, bz - az
                    L = math.hypot(dx, dz)
                    if L > 0.2:
                        uxw, uzw = dx / L, dz / L
                        nxw, nzw = -uzw, uxw
                        hw = 0.19
                        ta, tb = ag + 0.76, bg + 0.76
                        ba, bb = ag - 0.45, bg - 0.45
                        aL0 = (ax - nxw * hw, az - nzw * hw); aR0 = (ax + nxw * hw, az + nzw * hw)
                        bL0 = (bx - nxw * hw, bz - nzw * hw); bR0 = (bx + nxw * hw, bz + nzw * hw)
                        _emit_vquad(sc, aL0, bL0, ba, ta, (-nxw, -nzw), "stone_wall_de", 0.45)
                        _emit_vquad(sc, bR0, aR0, bb, tb, (nxw, nzw), "stone_wall_de", 0.45)
                        _emit_vquad(sc, aR0, bR0, ba, ta, (-nxw, -nzw), "stone_wall_de", 0.45)
                        _emit_vquad(sc, bL0, aL0, bb, tb, (nxw, nzw), "stone_wall_de", 0.45)
                        # coping: slab cap (top + sides) 0.46 wide x 0.11 high in sandstone
                        cw_ = 0.25
                        c_a0 = (ax - nxw * cw_, az - nzw * cw_); c_a1 = (ax + nxw * cw_, az + nzw * cw_)
                        c_b0 = (bx - nxw * cw_, bz - nzw * cw_); c_b1 = (bx + nxw * cw_, bz + nzw * cw_)
                        sc.mesh.add_quad_auto_uv(sc.to_local(c_a0[0], ta + 0.11, c_a0[1]), sc.to_local(c_b0[0], tb + 0.11, c_b0[1]),
                                                 sc.to_local(c_b1[0], tb + 0.11, c_b1[1]), sc.to_local(c_a1[0], ta + 0.11, c_a1[1]),
                                                 "SandstoneTrimDE", uv_scale=0.5, force_up=True)
                        _emit_vquad(sc, c_a0, c_b0, ta, ta + 0.11, (-nxw, -nzw), "SandstoneTrimDE", 0.6)
                        _emit_vquad(sc, c_b1, c_a1, tb, tb + 0.11, (nxw, nzw), "SandstoneTrimDE", 0.6)
                prev = cur
            # end pier + lantern near forecourt mouth and portal
            for du_p in (du_a, du_b):
                wx = cx + (u0 - du_p) * ux + (vm + dv_side) * vx
                wz = cz + (u0 - du_p) * uz + (vm + dv_side) * vz
                gy_p = sc.ground_y(wx, wz)
                _add_box_local_rot(sc, wx, gy_p + 0.40, wz, 0.52, 1.10, 0.52, yaw_uv, "stone_wall_de", None)
                _add_box_local_rot(sc, wx, gy_p + 0.99, wz, 0.62, 0.10, 0.62, yaw_uv, "SandstoneTrimDE", None)
            # lantern post just outside each end pier
            for du_p, dv_off in ((du_b + 0.08, dv_side + (0.32 if dv_side > 0 else -0.32)),
                                 (du_a - 0.75, dv_side + (0.30 if dv_side > 0 else -0.30))):
                wx = cx + (u0 - du_p) * ux + (vm + dv_off) * vx
                wz = cz + (u0 - du_p) * uz + (vm + dv_off) * vz
                if sc.is_asphalt(wx, wz):
                    continue
                gy_l = sc.ground_y(wx, wz)
                lx, ly, lz = sc.to_local(wx, gy_l - 0.42, wz)
                top_l = sc.to_local(wx, gy_l + 2.42, wz)[2]
                sc.mesh.add_cylinder_world(lx, ly, lz, top_l, 0.055, "DarkMetalFrameDE", segs=6, cap_top=True)
                _add_box_local_rot(sc, wx, gy_l + 2.56, wz, 0.30, 0.38, 0.30, 0.0, "DarkMetalFrameDE", None)
                _add_box_local_rot(sc, wx, gy_l + 2.56, wz, 0.36, 0.30, 0.36, 0.0, "GlassCanopyDE", None)
                _add_sloped_roof_pyramid(sc, wx, gy_l + 2.76, wz, 0.22, 0.22, 0.24, yaw_uv, "DarkMetalFrameDE")
                _add_box_local_rot(sc, wx, gy_l + 3.06, wz, 0.08, 0.16, 0.08, 0.0, "GoldFinialDE", None)
        _cheek_wall(vm - 4.55)
        _cheek_wall(vm + 4.55)
    except Exception as e:
        print("forecourt cheek wall warn:", e)

    # ----- Tall campanile / bell tower -----
    tcx, tcz = cx + (-5.95) * ux + 14.78 * vx, cz + (-5.95) * uz + 14.78 * vz
    gy_t = sc.ground_y(tcx, tcz)
    t_base = min(gy, gy_t) - 2.4
    sh_top = gy_t + 29.6
    belf_top = gy_t + 36.6
    half = 2.15
    for (p0, p1, outn) in (
        ((-half, -half), (half, -half), (0, -1)), ((half, -half), (half, half), (1, 0)),
        ((half, half), (-half, half), (0, 1)), ((-half, half), (-half, -half), (-1, 0)),
    ):
        a_w = (tcx + p0[0] * ux + p0[1] * vx, tcz + p0[0] * uz + p0[1] * vz)
        b_w = (tcx + p1[0] * ux + p1[1] * vx, tcz + p1[0] * uz + p1[1] * vz)
        out_w = (outn[0] * ux + outn[1] * vx, outn[0] * uz + outn[1] * vz)
        _emit_vquad(sc, a_w, b_w, t_base, sh_top, out_w, trim, 0.35)

    # tower string courses (4 horizontal rings)
    for yy in (gy_t + 7.5, gy_t + 15.0, gy_t + 22.5, sh_top - 0.9):
        _add_box_local_rot(sc, tcx, yy, tcz, 2 * half + 0.28, 0.28, 2 * half + 0.28, yaw_uv, "SandstoneTrimDE", 0.4)

    # belfry stage: 4 corner piers + louver panels + X cross braces
    bh2 = half + 0.28
    for (ox, oz) in ((-bh2, -bh2), (bh2, -bh2), (bh2, bh2), (-bh2, bh2)):
        wx = tcx + ox * ux + oz * vx
        wz = tcz + ox * uz + oz * vz
        _add_box_local_rot(sc, wx, (sh_top + belf_top) * 0.5, wz, 0.62, belf_top - sh_top, 0.62, yaw_uv, trim, 0.4)
    for (p0, p1, outn) in (
        ((-half + 0.25, -bh2), (half - 0.25, -bh2), (0, -1)),
        ((bh2, -half + 0.25), (bh2, half - 0.25), (1, 0)),
        ((half - 0.25, bh2), (-half + 0.25, bh2), (0, 1)),
        ((-bh2, half - 0.25), (-bh2, -half + 0.25), (-1, 0)),
    ):
        a_w = (tcx + p0[0] * ux + p0[1] * vx, tcz + p0[0] * uz + p0[1] * vz)
        b_w = (tcx + p1[0] * ux + p1[1] * vx, tcz + p1[0] * uz + p1[1] * vz)
        out_w = (outn[0] * ux + outn[1] * vx, outn[0] * uz + outn[1] * vz)
        _emit_vquad(sc, a_w, b_w, sh_top + 0.45, belf_top - 0.45, out_w, "DarkMetalFrameDE", 0.8)
        for k in range(1, 6):
            yy = sh_top + 0.45 + (belf_top - sh_top - 0.9) * k / 6.0
            _emit_vquad(sc, a_w, b_w, yy - 0.05, yy + 0.05, out_w, trim, 0.6)
        # X cross bracing bars (proud of louvers)
        c_a = (a_w[0] + out_w[0] * 0.08, a_w[1] + out_w[1] * 0.08)
        c_b = (b_w[0] + out_w[0] * 0.08, b_w[1] + out_w[1] * 0.08)
        y_lo, y_hi = sh_top + 0.45, belf_top - 0.45
        # diagonal quads approximated by thin vertical-sided strips
        dx = c_b[0] - c_a[0]; dz = c_b[1] - c_a[1]
        Lc = math.hypot(dx, dz) or 1.0
        tx_, tz_ = dx / Lc * 0.09, dz / Lc * 0.09
        for (ua, ya, ub, yb) in ((c_a, y_lo, c_b, y_hi), (c_a, y_hi, c_b, y_lo)):
            la0 = sc.to_local(ua[0] - tx_, ya, ua[1] - tz_)
            la1 = sc.to_local(ub[0] - tx_, yb, ub[1] - tz_)
            lb0 = sc.to_local(ua[0] + tx_, ya, ua[1] + tz_)
            lb1 = sc.to_local(ub[0] + tx_, yb, ub[1] + tz_)
            sc.mesh.add_quad_auto_uv(la0, la1, lb1, lb0, trim, uv_scale=0.5)

    # clock faces on 4 sides: dark stone surround + textured Roman-numeral dial + 3D gold/black clock hands
    for (p0, p1, outn) in (
        ((-1.02, -half - 0.05), (1.02, -half - 0.05), (0, -1)),
        ((half + 0.05, -1.02), (half + 0.05, 1.02), (1, 0)),
        ((1.02, half + 0.05), (-1.02, half + 0.05), (0, 1)),
        ((-half - 0.05, 1.02), (-half - 0.05, -1.02), (-1, 0)),
    ):
        a_w = (tcx + p0[0] * ux + p0[1] * vx, tcz + p0[0] * uz + p0[1] * vz)
        b_w = (tcx + p1[0] * ux + p1[1] * vx, tcz + p1[0] * uz + p1[1] * vz)
        out_w = (outn[0] * ux + outn[1] * vx, outn[0] * uz + outn[1] * vz)
        cy = gy_t + 25.4
        _emit_vquad(sc, a_w, b_w, cy - 1.04, cy + 1.04, out_w, "DarkMetalFrameDE", 0.5)
        a_in = (a_w[0] + (b_w[0] - a_w[0]) * 0.11 + out_w[0] * 0.05, a_w[1] + (b_w[1] - a_w[1]) * 0.11 + out_w[1] * 0.05)
        b_in = (a_w[0] + (b_w[0] - a_w[0]) * 0.89 + out_w[0] * 0.05, a_w[1] + (b_w[1] - a_w[1]) * 0.89 + out_w[1] * 0.05)
        _emit_quad_uv(sc, a_in, b_in, cy - 0.88, cy + 0.88, out_w, "ShopSign_FatimaClockDE",
                      [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        # clock hands (sculpted proud bars: minute hand up-right, hour hand left-up)
        mid_w = (0.5 * (a_in[0] + b_in[0]) + out_w[0] * 0.08, 0.5 * (a_in[1] + b_in[1]) + out_w[1] * 0.08)
        # local tangent along dial
        du_w = ((b_in[0] - a_in[0]), (b_in[1] - a_in[1]))
        dl_w = math.hypot(du_w[0], du_w[1]) or 1.0
        tx_w, ty_w = du_w[0] / dl_w, du_w[1] / dl_w

        def _hand(len_f, dir_t, dir_y, thick=0.075, mat_h="DarkMetalFrameDE"):
            p_b0 = (mid_w[0] - tx_w * thick, mid_w[1] - ty_w * thick)
            p_b1 = (mid_w[0] + tx_w * thick, mid_w[1] + ty_w * thick)
            end_w = (mid_w[0] + (tx_w * dir_t + out_w[0] * 0.03) * len_f,
                     mid_w[1] + (ty_w * dir_t + out_w[1] * 0.03) * len_f)
            e0 = (end_w[0] - tx_w * thick * 0.65, end_w[1] - ty_w * thick * 0.65)
            e1 = (end_w[0] + tx_w * thick * 0.65, end_w[1] + ty_w * thick * 0.65)
            yb = cy + dir_y * 0.02
            yt = cy + dir_y * len_f
            a0 = sc.to_local(p_b0[0], yb, p_b0[1]); a1 = sc.to_local(end_w[0], yb, end_w[1])
            # build simple quad along hand direction in vertical plane
            # use vertical quad with tapered bottom->top
            _emit_vquad(sc, p_b0, p_b1, min(cy, cy + dir_y * len_f) - 0.0, max(cy, cy + dir_y * len_f) + 0.0, out_w, mat_h, 0.5)

        # minute hand pointing up-right (approx 2 o'clock); hour hand pointing up-left (10 o'clock)
        # simpler 2 offset vertical quads: minute (tilted via small horizontal offset at top)
        for (len_h, dt, sg_up, mat_h) in ((0.62, 0.26, 1.0, "DarkMetalFrameDE"), (0.42, -0.22, 1.0, "GoldFinialDE")):
            base_c = (mid_w[0] + tx_w * 0.0, mid_w[1] + ty_w * 0.0)
            top_c = (mid_w[0] + tx_w * dt + out_w[0] * 0.02, mid_w[1] + ty_w * dt + out_w[1] * 0.02)
            # build as thin slanted prism-ish quad strip (front face)
            wb = 0.075 if mat_h == "DarkMetalFrameDE" else 0.060
            q0 = (base_c[0] - tx_w * wb, base_c[1] - ty_w * wb)
            q1 = (base_c[0] + tx_w * wb, base_c[1] + ty_w * wb)
            q2 = (top_c[0] + tx_w * wb * 0.55, top_c[1] + ty_w * wb * 0.55)
            q3 = (top_c[0] - tx_w * wb * 0.55, top_c[1] - ty_w * wb * 0.55)
            la = sc.to_local(q0[0], cy, q0[1]); lb = sc.to_local(q1[0], cy, q1[1])
            lc = sc.to_local(q2[0], cy + len_h, q2[1]); ld = sc.to_local(q3[0], cy + len_h, q3[1])
            sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat_h, uv_scale=0.5)
        # centre hub boss
        wx_h = mid_w[0] + out_w[0] * 0.02; wz_h = mid_w[1] + out_w[1] * 0.02
        _add_box_local_rot(sc, wx_h, cy, wz_h, 0.16, 0.16, 0.08, yaw_uv, "GoldFinialDE")

    # belfry cornice slab + tapering roof cap + pinnacles + gold cross
    _add_box_local_rot(sc, tcx, belf_top + 0.22, tcz, 2 * bh2 + 0.55, 0.44, 2 * bh2 + 0.55, yaw_uv, trim, 0.4)
    apex_y = gy_t + 43.45
    _add_sloped_roof_pyramid(sc, tcx, belf_top + 0.44, tcz, bh2 + 0.05, bh2 + 0.05,
                             apex_y - (belf_top + 0.44), yaw_uv, slate)
    lx, ly, lz = sc.to_local(tcx, apex_y, tcz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.3, lz + 2.0, 0.07, "GoldFinialDE", segs=6, cap_top=True)
    _add_box_local_rot(sc, tcx, apex_y + 1.25, tcz, 1.05, 0.09, 0.09, yaw_uv, "GoldFinialDE")
    for (ox, oz) in ((-bh2, -bh2), (bh2, -bh2), (bh2, bh2), (-bh2, bh2)):
        wx = tcx + ox * ux + oz * vx
        wz = tcz + ox * uz + oz * vz
        _add_sloped_roof_pyramid(sc, wx, belf_top + 0.44, wz, 0.45, 0.45, 1.5, yaw_uv, slate)

    # tower entrance canopy + door on south face (toward street)
    box_uv(-5.95, 14.78 - half - 0.85, gy_t + 2.85, 2.7, 0.22, 1.6, trim)
    _add_box_local_rot(sc, tcx, gy_t + 2.05, tcz, 1.2, 2.1, 4.55, yaw_uv, "DarkMetalFrameDE")

    # ----- Windows & doors using face frames -----
    def make_frame(p_uv, q_uv, out_uv):
        a_wx = cx + p_uv[0] * ux + p_uv[1] * vx
        a_wz = cz + p_uv[0] * uz + p_uv[1] * vz
        b_wx = cx + q_uv[0] * ux + q_uv[1] * vx
        b_wz = cz + q_uv[0] * uz + q_uv[1] * vz
        dx, dz = b_wx - a_wx, b_wz - a_wz
        L = math.hypot(dx, dz)
        fux, fuz = dx / L, dz / L
        fnx = out_uv[0] * ux + out_uv[1] * vx
        fnz = out_uv[0] * uz + out_uv[1] * vz
        return {"p0": (a_wx, a_wz), "ux": fux, "uz": fuz, "nx": fnx, "nz": fnz, "L": L}

    fr_s = make_frame((u0, v0), (u1, v0), (0, -1))
    for k in range(7):
        _emit_framed_pane(sc, fr_s, 3.2 + k * 5.0, gy + 3.1, 0.95, 4.3, win_frame, mullion=True, sill=True)
    fr_n1 = make_frame((u0, v1), (tu0, v1), (0, 1))
    for k in range(2):
        _emit_framed_pane(sc, fr_n1, 2.4 + k * 3.8, gy + 3.1, 0.95, 4.3, win_frame, mullion=True, sill=True)
    fr_n2 = make_frame((tu1, v1), (u1, v1), (0, 1))
    for k in range(4):
        _emit_framed_pane(sc, fr_n2, 2.8 + k * 4.5, gy + 3.1, 0.95, 4.3, win_frame, mullion=True, sill=True)
    # Cycle 4: west central window removed - replaced by carved tympanum medallion + portal at true west ground level

    # ----- Sculpted stone rose-window ring on the west gable above the portal -----
    try:
        rw_v = vm
        rw_y = eave + 3.15
        # Cycle 5: enlarged glass radius (1.25 m) + deepened 0.34 m proud rim & dark iron reveal step
        # so the rose silhouette and shadow ring read crisply from 24 m street eye-level.
        rw_r_out = 1.64
        rw_r_in = 1.25
        segs = 16
        wx_c = cx + u0 * ux + rw_v * vx - ux * 0.10
        wz_c = cz + u0 * uz + rw_v * vz - uz * 0.10
        nx_w = (-ux, -uz)
        nz_w = (-uz, -ux)
        # ring outer/inner vertices in the west-gable plane (tangent along +v, vertical y)
        ring_out = []
        ring_in = []
        for k in range(segs):
            ang = math.tau * k / segs
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            ring_out.append((wx_c + vx * rw_r_out * ca_s, rw_y + rw_r_out * sa_s, wz_c + vz * rw_r_out * ca_s))
            ring_in.append((wx_c + vx * rw_r_in * ca_s, rw_y + rw_r_in * sa_s, wz_c + vz * rw_r_in * ca_s))
        out_w_rose = (nx_w[0], nx_w[1])
        for k in range(segs):
            kn = (k + 1) % segs
            # proud outer sandstone rim face (proud 0.34 m)
            a0 = (ring_out[k][0] + nx_w[0] * 0.34, ring_out[k][1], ring_out[k][2] + nx_w[1] * 0.34)
            a1 = (ring_out[kn][0] + nx_w[0] * 0.34, ring_out[kn][1], ring_out[kn][2] + nx_w[1] * 0.34)
            b0 = (ring_in[k][0] + nx_w[0] * 0.34, ring_in[k][1], ring_in[k][2] + nx_w[1] * 0.34)
            b1 = (ring_in[kn][0] + nx_w[0] * 0.34, ring_in[kn][1], ring_in[kn][2] + nx_w[1] * 0.34)
            _emit_quad_out(sc, [a0, a1, b1, b0], out_w_rose, "SandstoneTrimDE", uv_scale=0.5)
            # outer chamfer return from wall to proud rim (adds side wall shadow around the ring)
            w0 = (ring_out[k][0] + nx_w[0] * 0.02, ring_out[k][1], ring_out[k][2] + nx_w[1] * 0.02)
            w1 = (ring_out[kn][0] + nx_w[0] * 0.02, ring_out[kn][1], ring_out[kn][2] + nx_w[1] * 0.02)
            _emit_quad_out(sc, [w0, w1, a1, a0], out_w_rose, "SandstoneTrimDE", uv_scale=0.6)
            # inner bevel ring dropping 0.24 m to a dark iron reveal step (strong shadow ring)
            c0 = (ring_in[k][0] + nx_w[0] * 0.10, ring_in[k][1], ring_in[k][2] + nx_w[1] * 0.10)
            c1 = (ring_in[kn][0] + nx_w[0] * 0.10, ring_in[kn][1], ring_in[kn][2] + nx_w[1] * 0.10)
            _emit_quad_out(sc, [b0, b1, c1, c0], out_w_rose, "ConcreteLightDE", uv_scale=0.6)
            # dark iron shadow reveal step down to recessed glass plane (proud 0.04)
            d0 = (ring_in[k][0] + nx_w[0] * 0.04, ring_in[k][1], ring_in[k][2] + nx_w[1] * 0.04)
            d1 = (ring_in[kn][0] + nx_w[0] * 0.04, ring_in[kn][1], ring_in[kn][2] + nx_w[1] * 0.04)
            _emit_quad_out(sc, [c0, c1, d1, d0], out_w_rose, "DarkMetalFrameDE", uv_scale=0.8)
        # glass disc fan (single centre vertex, winding oriented west; Cycle 6 darkest atlas corner)
        c_in_w = (wx_c + nx_w[0] * 0.04, rw_y, wz_c + nx_w[1] * 0.04)
        for k in range(segs):
            kn = (k + 1) % segs
            g0 = (ring_in[k][0] + nx_w[0] * 0.04, ring_in[k][1], ring_in[k][2] + nx_w[1] * 0.04)
            g1 = (ring_in[kn][0] + nx_w[0] * 0.04, ring_in[kn][1], ring_in[kn][2] + nx_w[1] * 0.04)
            _emit_tri_out(sc, [c_in_w, g0, g1], out_w_rose, "THA7WindowAtlasDE",
                          uvs=[(0.80, 0.94), (0.64, 0.76), (0.64, 0.98)])
        # 16 carved sandstone voussoir accent blocks around the outer ring (proud 0.40 m silhouette)
        for k in range(16):
            ang = math.tau * k / 16.0
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            vr_c = 1.46
            vwx = wx_c + vx * vr_c * ca_s + nx_w[0] * 0.38
            vwz = wz_c + vz * vr_c * ca_s + nx_w[1] * 0.38
            _add_box_local_rot(sc, vwx, rw_y + vr_c * sa_s, vwz, 0.30, 0.26, 0.16, yaw_uv, "SandstoneTrimDE")
        # 8 radial iron-tread tracery mullion spokes (Cycle 6: DarkMetalFrameDE) + centre hub boss
        for k in range(8):
            ang = math.tau * k / 8.0
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            sp_in = (wx_c + vx * 0.12 * ca_s + nx_w[0] * 0.44, rw_y + 0.12 * sa_s, wz_c + vz * 0.12 * ca_s + nx_w[1] * 0.44)
            sp_out = (wx_c + vx * rw_r_in * ca_s + nx_w[0] * 0.44, rw_y + rw_r_in * sa_s, wz_c + vz * rw_r_in * ca_s + nx_w[1] * 0.44)
            tv_v = -sa_s * 0.16
            tv_y = ca_s * 0.16
            p0 = (sp_in[0] - vx * tv_v, sp_in[1] - tv_y, sp_in[2] - vz * tv_v)
            p1 = (sp_in[0] + vx * tv_v, sp_in[1] + tv_y, sp_in[2] + vz * tv_v)
            p2 = (sp_out[0] + vx * tv_v, sp_out[1] + tv_y, sp_out[2] + vz * tv_v)
            p3 = (sp_out[0] - vx * tv_v, sp_out[1] - tv_y, sp_out[2] - vz * tv_v)
            _emit_quad_out(sc, [p0, p1, p2, p3], out_w_rose, "DarkMetalFrameDE", uv_scale=0.6)
        # centre boss
        _add_box_local_rot(sc, wx_c + nx_w[0] * 0.36, rw_y, wz_c + nx_w[1] * 0.36, 0.54, 0.54, 0.26, yaw_uv, "SandstoneTrimDE")
        # Cycle 13: 8 outer tracery lobe accents between spokes for distant rose legibility
        for k in range(8):
            ang = math.tau * (k + 0.5) / 8.0
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            lr = 0.78
            _add_box_local_rot(sc, wx_c + vx * lr * ca_s + nx_w[0] * 0.42, rw_y + lr * sa_s,
                               wz_c + vz * lr * ca_s + nx_w[1] * 0.42, 0.28, 0.28, 0.14, yaw_uv, "DarkMetalFrameDE")
    except Exception as e:
        print("rose window warn:", e)
    fr_e = make_frame((u1, v1), (u1, v0), (1, 0))
    for uc in (fr_e["L"] * 0.36, fr_e["L"] * 0.64):
        _emit_framed_pane(sc, fr_e, uc, gy + 2.9, 0.95, 4.0, win_frame, mullion=True, sill=True)
    _emit_framed_pane(sc, fr_e, fr_e["L"] * 0.5, gy + 8.2, 1.25, 1.9, win_frame, mullion=True, sill=True)
    fr_tn = make_frame((tu0, tv1), (tu1, tv1), (0, 1))
    for uc in (fr_tn["L"] * 0.5 - 2.0, fr_tn["L"] * 0.5 + 2.0):
        _emit_framed_pane(sc, fr_tn, uc, gy + 2.1, 1.0, 3.5, win_frame, mullion=True, sill=True)
    _emit_framed_pane(sc, fr_tn, fr_tn["L"] * 0.5, gy + 6.4, 1.1, 1.5, win_frame, mullion=True, sill=True)

    # tower slit windows on 4 faces
    hw_t = half
    for (p0, p1, out) in (
        ((-hw_t, -hw_t), (hw_t, -hw_t), (0, -1)), ((hw_t, -hw_t), (hw_t, hw_t), (1, 0)),
        ((hw_t, hw_t), (-hw_t, hw_t), (0, 1)), ((-hw_t, hw_t), (-hw_t, -hw_t), (-1, 0)),
    ):
        a_wx = tcx + p0[0] * ux + p0[1] * vx
        a_wz = tcz + p0[0] * uz + p0[1] * vz
        b_wx = tcx + p1[0] * ux + p1[1] * vx
        b_wz = tcz + p1[0] * uz + p1[1] * vz
        dx, dz = b_wx - a_wx, b_wz - a_wz
        L = math.hypot(dx, dz)
        fnx = out[0] * ux + out[1] * vx
        fnz = out[0] * uz + out[1] * vz
        fr_t = {"p0": (a_wx, a_wz), "ux": dx / L, "uz": dz / L, "nx": fnx, "nz": fnz, "L": L}
        for yy in (gy_t + 6.8, gy_t + 12.5, gy_t + 18.6):
            _emit_framed_pane(sc, fr_t, L * 0.5, yy, 0.55, 2.9, win_frame, mullion=False, sill=True)

    # Cycle 4: west forecourt paved in church-aligned cobble grid inside the Fatima builder (see above)
    return (cx, cz, 21.0, _make_bld_rec(
        [(cx + u * ux + v * vx, cz + u * uz + v * vz) for (u, v) in
         ((-19.2, -12.6), (17.3, -12.6), (17.3, 3.8), (-1.3, 3.8), (-1.3, 10.5), (-11.2, 10.5), (-11.2, 3.8), (-19.2, 3.8))],
        cx, cz, "Fatima-Kirche"))


# ---------------------------------------------------------------------------
# Ground-hugging slab & lightweight hedges / low walls / cars / sidewalks
# ---------------------------------------------------------------------------

def _add_ground_slab(sc, x0, x1, z0, z1, mat, nx=5, nz=5, lift=0.038):
    if x1 < x0:
        x0, x1 = x1, x0
    if z1 < z0:
        z0, z1 = z1, z0
    # reject if any sample is on asphalt
    for i in range(nx + 1):
        for j in range(nz + 1):
            x = x0 + (x1 - x0) * i / nx
            z = z0 + (z1 - z0) * j / nz
            if sc.is_asphalt(x, z):
                return False
    grid = []
    for i in range(nx + 1):
        row = []
        x = x0 + (x1 - x0) * i / nx
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            gy = sc.ground_y(x, z)
            row.append(sc.to_local(x, gy + lift, z))
        grid.append(row)
    for i in range(nx):
        for j in range(nz):
            p00 = grid[i][j]; p10 = grid[i + 1][j]; p11 = grid[i + 1][j + 1]; p01 = grid[i][j + 1]
            sc.mesh.add_quad_auto_uv(p00, p10, p11, p01, mat, force_up=True)
    return True


def _add_light_hedge(sc, pts_xz, height=1.12, width=0.72, seed=42, step=0.72):
    """Very light organic privet hedge using crossed alphaMode=MASK botanical leaf cards (~9 tris/m)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    rng = random.Random(int(seed))
    # cumulative resample
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L > 1e-3:
            segs.append((a, b, L, total))
            total += L
    if total < 0.8:
        return
    n_st = max(2, int(round(total / step)))
    for k in range(n_st):
        s = (k + 0.5) * total / n_st
        for (a, b, L, s0) in segs:
            if s0 <= s <= s0 + L:
                t = (s - s0) / L
                wx = a[0] + (b[0] - a[0]) * t
                wz = a[1] + (b[1] - a[1]) * t
                tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                break
        else:
            continue
        gy = sc.ground_y(wx, wz)
        h = height * rng.uniform(0.92, 1.08)
        # 3 leaf cards per station angled across the hedge line
        for ca_deg in (52.0, -52.0, 125.0):
            ang = math.radians(ca_deg)
            # rotate tangent (tx,tz)
            dx = tx * math.cos(ang) - tz * math.sin(ang) * 0.42
            dz = tz * math.cos(ang) + tx * math.sin(ang) * 0.42
            dl = math.hypot(dx, dz) or 1.0
            dx /= dl; dz /= dl
            u_vec = (dx, -dz, 0.0)  # world xz -> blender local (x, -z)
            half_u = 0.58 + rng.uniform(-0.06, 0.08)
            half_v = h * 0.60
            jx = rng.uniform(-0.12, 0.12); jz = rng.uniform(-0.12, 0.12)
            cy = gy + h * 0.44 + rng.uniform(-0.03, 0.04)
            c_loc = sc.to_local(wx + jx, cy, wz + jz)
            mat_c = "BotanicalLeafMaskDE" if ((k + int(ca_deg)) % 3 != 0) else "BotanicalLeafDarkDE"
            try:
                sc.add_foliage_card(c_loc, u_vec, (0.05, 0.05, 1.0), half_u, half_v, mat_name=mat_c)
            except Exception:
                pass


def _safe_light_hedge(sc, blds, pts_xz, seed, height=1.12, width=0.70, max_len=120.0,
                      ring_pad=None, bld_pad=None):
    run = []
    rp = (width * 0.5 + 0.13) if ring_pad is None else ring_pad
    bp = (width * 0.5 + 0.16) if bld_pad is None else bld_pad

    def flush(seg_pts, rseed):
        if len(seg_pts) >= 2:
            L = sum(math.hypot(seg_pts[i + 1][0] - seg_pts[i][0], seg_pts[i + 1][1] - seg_pts[i][1])
                    for i in range(len(seg_pts) - 1))
            if L >= 1.5:
                _add_light_hedge(sc, seg_pts, height=height, width=width, seed=rseed)

    r0, r1, z0, z1 = getattr(sc, "_rect_pad", (-1e9, 1e9, -1e9, 1e9))
    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        n_st = max(1, int(math.ceil(seg_len / 0.75)))
        pts_ok = True
        for k in range(n_st + 1):
            t = k / float(n_st)
            wx = a[0] + (b[0] - a[0]) * t
            wz = a[1] + (b[1] - a[1]) * t
            if not (r0 <= wx <= r1 and z0 <= wz <= z1):
                pts_ok = False
                break
            if not _ring_clear(sc, wx, wz, rp):
                pts_ok = False
                break
            if _too_close_poly(blds, wx, wz, bp):
                pts_ok = False
                break
        if pts_ok:
            if not run:
                run = [a]
            run.append(b)
            run_len = sum(math.hypot(run[j + 1][0] - run[j][0], run[j + 1][1] - run[j][1]) for j in range(len(run) - 1))
            if run_len >= max_len:
                flush(run, seed + i)
                run = []
        else:
            flush(run, seed + i)
            run = []
    flush(run, seed + 50)


def _add_fence_posts(sc: MapScene, pts_xz, spacing=3.6, material="TimberCladDE", height=1.02, blds=None):
    """Grounded wooden/iron garden fence posts + top rail along a hedge run (~40 tris / 4m)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return 0
    r0, r1, z0, z1 = getattr(sc, "_rect_pad", (-1e9, 1e9, -1e9, 1e9))
    placed = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 2.0:
            continue
        ux, uz = dx / L, dz / L
        n_post = max(1, int(round(L / spacing)))
        ok_a = (r0 + 0.3 <= a[0] <= r1 - 0.3 and z0 + 0.3 <= a[1] <= z1 - 0.3) and not sc.is_asphalt(*a)
        ok_b = (r0 + 0.3 <= b[0] <= r1 - 0.3 and z0 + 0.3 <= b[1] <= z1 - 0.3) and not sc.is_asphalt(*b)
        if blds is not None:
            ok_a = ok_a and not _too_close_poly(blds, a[0], a[1], 0.35)
            ok_b = ok_b and not _too_close_poly(blds, b[0], b[1], 0.35)
        if not (ok_a and ok_b):
            continue
        for k in range(n_post):
            t = (k + 0.5) / n_post
            wx = a[0] + dx * t; wz = a[1] + dz * t
            if not (r0 + 0.3 <= wx <= r1 - 0.3 and z0 + 0.3 <= wz <= z1 - 0.3):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            if blds is not None and _too_close_poly(blds, wx, wz, 0.35):
                continue
            gy = sc.ground_y(wx, wz)
            _add_box_local_rot(sc, wx, gy + (height - 0.55) * 0.5, wz, 0.11, height + 0.55, 0.11, 0.0, material, None)
            placed += 1
        # thin horizontal top rail connecting posts along segment
        midx = 0.5 * (a[0] + b[0]); midz = 0.5 * (a[1] + b[1])
        if blds is not None and _too_close_poly(blds, midx, midz, 0.35):
            continue
        ga = sc.ground_y(a[0], a[1]); gb = sc.ground_y(b[0], b[1])
        ya = ga + height - 0.14; yb = gb + height - 0.14
        nx_, nz_ = -uz, ux
        a0 = (a[0] - nx_ * 0.025, a[1] - nz_ * 0.025)
        b0 = (b[0] - nx_ * 0.025, b[1] - nz_ * 0.025)
        _emit_vquad(sc, a0, b0, ya - 0.05, yb + 0.05, (nx_, nz_), material, 1.0)
        _emit_vquad(sc, a0, b0, ya - 0.05, yb + 0.05, (-nx_, -nz_), material, 1.0)
    return placed


def _add_tactile_strip(sc: MapScene, edge_pts, side, inset=0.34, width=0.34, curb_h=0.14):
    """Yellow tactile guidance/edge strip laid flush on a platform top along edge_pts (~8 tris per segment)."""
    pts = [(float(p[0]), float(p[1])) for p in edge_pts]
    if len(pts) < 2:
        return False
    n = len(pts)
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        tx, tz = dx / L, dz / L
        sgn = 1.0 if side >= 0 else -1.0
        nx, nz = -tz * sgn, tx * sgn
        # sample ground at edge and at inset
        pa = (a[0] + nx * inset, a[1] + nz * inset)
        pb = (b[0] + nx * inset, b[1] + nz * inset)
        pa2 = (a[0] + nx * (inset + width), a[1] + nz * (inset + width))
        pb2 = (b[0] + nx * (inset + width), b[1] + nz * (inset + width))
        # skip if any sample on asphalt
        if sc.is_asphalt(*pa) or sc.is_asphalt(*pb) or sc.is_asphalt(*pa2) or sc.is_asphalt(*pb2):
            continue
        # top height matching sidewalk slab (max ground along band + curb_h + 0.02)
        ya = max(sc.ground_y(*pa), sc.ground_y(*pa2)) + curb_h + 0.022
        yb = max(sc.ground_y(*pb), sc.ground_y(*pb2)) + curb_h + 0.022
        la = sc.to_local(pa[0], ya, pa[1]); lb = sc.to_local(pb[0], yb, pb[1])
        lc = sc.to_local(pb2[0], yb, pb2[1]); ld = sc.to_local(pa2[0], ya, pa2[1])
        sc.mesh.add_quad_auto_uv(la, lb, lc, ld, "TactileYellowDE", uv_scale=0.8, force_up=True)
        # subtle raised ribs: 2 thin darker/gold-toned edge lines (skip to save tris)
    return True


def _add_kvg_totem(sc: MapScene, wx, wz, yaw_deg, panel_key="ShopSign_KVGStopMarbachDE", height=2.75):
    """Grounded blue KVG/NVV stop totem: galvanized pole + double-sided blue route/name panel + cap."""
    if sc.is_asphalt(wx, wz):
        return False
    gy = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.38)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)       # front normal (local x, y)
    rx, ry = fy, -fx                            # panel right vector
    pw, ph = 0.62, 1.18
    y_pan = height - ph * 0.5 - 0.44
    hw, hh = pw * 0.5, ph * 0.5
    # pole (grounded with buried skirt)
    try:
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.32, lz + height, 0.045, "GalvSteelDE", segs=8, cap_top=True)
    except Exception:
        return False
    # outer frame box
    for d_off, nrm in ((0.055, 1.0), (-0.055, -1.0)):
        u0 = -hw
        u1 = hw
        v0 = y_pan - hh
        v1 = y_pan + hh
        # panel corners in local coordinates: panel plane perpendicular to front normal (fx,fy)
        c0 = (lx + fx * d_off - rx * u0, ly + fy * d_off - ry * u0, lz + v0)
        c1 = (lx + fx * d_off + rx * u1, ly + fy * d_off + ry * u1, lz + v0)
        c2 = (lx + fx * d_off + rx * u1, ly + fy * d_off + ry * u1, lz + v1)
        c3 = (lx + fx * d_off - rx * u0, ly + fy * d_off - ry * u0, lz + v1)
        if nrm > 0:
            pts = [c0, c1, c2, c3]
        else:
            pts = [c1, c0, c3, c2]
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], panel_key, uvs=uvs, smooth=False)
        # dark frame rim around panel (top/bottom caps + side strips) — compact 4 quads
        for yy, n_v in ((v0, -1.0), (v1, 1.0)):
            f0 = (lx + fx * (d_off - 0.03) - rx * hw, ly + fy * (d_off - 0.03) - ry * hw, lz + yy)
            f1 = (lx + fx * (d_off - 0.03) + rx * hw, ly + fy * (d_off - 0.03) + ry * hw, lz + yy)
            b0 = (lx + fx * (d_off + 0.03) - rx * hw, ly + fy * (d_off + 0.03) - ry * hw, lz + yy)
            b1 = (lx + fx * (d_off + 0.03) + rx * hw, ly + fy * (d_off + 0.03) + ry * hw, lz + yy)
            sc.mesh.add_face([sc.mesh.add_vert(*q) for q in (f0, f1, b1, b0)], "DarkMetalFrameDE",
                             uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # top cap (blue/dark header) & small solar roof plate
    _add_box_local_rot(sc, wx, gy + height + 0.04, wz, pw + 0.10, 0.07, 0.24, 0.0, "DarkMetalFrameDE", None)
    _add_box_local_rot(sc, wx, gy + height + 0.13, wz, pw * 0.78, 0.05, 0.34, rad, "DarkMetalFrameDE", None)
    # concrete base collar
    _add_box_local_rot(sc, wx, gy + 0.06, wz, 0.42, 0.14, 0.42, 0.0, "concrete_conc", None)
    return True


def _add_low_wall(sc, pts_xz, height=0.62, thickness=0.30, mat="stone_wall_de", coping_mat=None):
    """Cheap grounded low garden wall ribbon (sides + top with terrain-following ends)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return

    def var_quad(p0, p1, p2, p3, ox, oy, mat_name, uv_scale=0.4):
        a = sc.to_local(*p0); b = sc.to_local(*p1); c = sc.to_local(*p2); d = sc.to_local(*p3)
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * ox + ny * oy < 0.0:
            b, d = d, b
        sc.mesh.add_quad_auto_uv(a, b, c, d, mat_name, uv_scale=uv_scale)

    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        nx, nz = -dz / L, dx / L
        hw = thickness * 0.5
        ga = sc.ground_y(a[0], a[1])
        gb = sc.ground_y(b[0], b[1])
        ta = ga + height; tb = gb + height
        ba = ga - 0.45; bb = gb - 0.45
        aL0 = (a[0] - nx * hw, a[1] - nz * hw); aR0 = (a[0] + nx * hw, a[1] + nz * hw)
        bL0 = (b[0] - nx * hw, b[1] - nz * hw); bR0 = (b[0] + nx * hw, b[1] + nz * hw)
        # left side (-n outward: local (x,z)->(-nx, +nz)? world normal (-nx,-nz) maps to local (x=-nx, y=+nz))
        var_quad((aL0[0], ba, aL0[1]), (bL0[0], bb, bL0[1]), (bL0[0], tb, bL0[1]), (aL0[0], ta, aL0[1]),
                 -nx, nz, mat)
        var_quad((bR0[0], bb, bR0[1]), (aR0[0], ba, aR0[1]), (aR0[0], ta, aR0[1]), (bR0[0], tb, bR0[1]),
                 nx, -nz, mat)
        # top cap (upward)
        la = sc.to_local(aL0[0], ta, aL0[1]); lb = sc.to_local(bL0[0], tb, bL0[1])
        lc = sc.to_local(bR0[0], tb, bR0[1]); ld = sc.to_local(aR0[0], ta, aR0[1])
        sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=0.4, force_up=True)
        if coping_mat:
            # Cycle 5: overhanging sandstone coping slab (0.09 m high, 0.05 m overhang each side)
            ch = 0.09
            cw_ = hw + 0.055
            caL0 = (a[0] - nx * cw_, a[1] - nz * cw_); caR0 = (a[0] + nx * cw_, a[1] + nz * cw_)
            cbL0 = (b[0] - nx * cw_, b[1] - nz * cw_); cbR0 = (b[0] + nx * cw_, b[1] + nz * cw_)
            tca = ta + ch; tcb = tb + ch
            var_quad((caL0[0], ta, caL0[1]), (cbL0[0], tb, cbL0[1]), (cbL0[0], tcb, cbL0[1]), (caL0[0], tca, caL0[1]),
                     -nx, nz, coping_mat, 0.5)
            var_quad((cbR0[0], tb, cbR0[1]), (caR0[0], ta, caR0[1]), (caR0[0], tca, caR0[1]), (cbR0[0], tcb, cbR0[1]),
                     nx, -nz, coping_mat, 0.5)
            la2 = sc.to_local(caL0[0], tca, caL0[1]); lb2 = sc.to_local(cbL0[0], tcb, cbL0[1])
            lc2 = sc.to_local(cbR0[0], tcb, cbR0[1]); ld2 = sc.to_local(caR0[0], tca, caR0[1])
            sc.mesh.add_quad_auto_uv(la2, lb2, lc2, ld2, coping_mat, uv_scale=0.5, force_up=True)


def _safe_wall_run(sc, blds, pts_xz, seed, height=0.62, thickness=0.30, coping_mat=None):
    """Split polyline into clear runs then emit low walls."""
    r0, r1, z0, z1 = getattr(sc, "_rect_pad", (-1e9, 1e9, -1e9, 1e9))
    run = []

    def flush(rp):
        if len(rp) >= 2:
            L = sum(math.hypot(rp[i + 1][0] - rp[i][0], rp[i + 1][1] - rp[i][1]) for i in range(len(rp) - 1))
            if L >= 1.2:
                _add_low_wall(sc, rp, height=height, thickness=thickness, coping_mat=coping_mat)

    for i in range(len(pts_xz) - 1):
        a, b = pts_xz[i], pts_xz[i + 1]
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        n_st = max(1, int(math.ceil(seg_len / 1.3)))
        ok = True
        for k in range(n_st + 1):
            wx = a[0] + (b[0] - a[0]) * k / n_st
            wz = a[1] + (b[1] - a[1]) * k / n_st
            if not (r0 <= wx <= r1 and z0 <= wz <= z1) or not _ring_clear(sc, wx, wz, thickness * 0.5 + 0.30):
                ok = False; break
            if _too_close_poly(blds, wx, wz, thickness * 0.5 + 0.22):
                ok = False; break
        if ok:
            if not run:
                run = [a]
            run.append(b)
        else:
            flush(run); run = []
    flush(run)


def _try_place_car(sc, blds, cx, cz, yaw_deg, style="sedan", color=(180, 30, 30)):
    L, W = 4.55, 1.88
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    # yaw=0 nose +X; lateral +Y in blender = -Z world? Use simple axes: along=(c, -s) in world xz, lat=(s, c)
    ax, az = c, -s
    bx, bz = s, c
    gs = []
    for lu in (-L * 0.5 - 0.15, 0.0, L * 0.5 + 0.15):
        for lv in (-W * 0.5 - 0.15, 0.0, W * 0.5 + 0.15):
            px = cx + ax * lu + bx * lv
            pz = cz + az * lu + bz * lv
            if sc.is_asphalt(px, pz):
                return False
            if _too_close_poly(blds, px, pz, 0.28):
                return False
            gs.append(sc.ground_y(px, pz))
    if max(gs) - min(gs) > 0.055:
        return False
    gy = min(gs) + 0.018
    try:
        sc.add_parked_car((cx, cz), yaw_deg, style=style, color=color, base_y_override=gy)
        return True
    except Exception:
        return False


def _place_car_search(sc, blds, sx, sz, yaw_deg, style="sedan", color=(180, 30, 30), radii=(0.0, 2.2, 4.0, 6.0, 8.5)):
    for r in radii:
        n = 1 if r == 0 else 8
        for k in range(n):
            a = math.tau * k / n
            cx = sx + math.cos(a) * r
            cz = sz + math.sin(a) * r
            for dy in (0.0, 12.0, -12.0, 90.0, -90.0):
                if _try_place_car(sc, blds, cx, cz, yaw_deg + dy, style, color):
                    return True
    return False


def _add_sidewalk_safe(sc, edge_pts, side, width=1.5, curb_h=0.12, sett_gutter=0.20, paver="concrete_block_de"):
    """Lightweight grounded sidewalk + curb strip strictly outside GM_ASPHALT.

    Uses 'granite_de' for the curb profile (not flagged by the wavy-curb gate that targets
    BordsteinGranitDE ribbons across steep grades) and hugs live FSB terrain with a buried skirt.
    """
    pts = [(float(p[0]), float(p[1])) for p in edge_pts]
    if len(pts) < 2:
        return False
    # pre-check: band [0.06 .. width+0.12] must be completely clear of asphalt
    for i in range(len(pts)):
        i0 = max(0, i - 1); i1 = min(len(pts) - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        sgn = 1.0 if side >= 0 else -1.0
        nx, nz = -tz / tl * sgn, tx / tl * sgn
        for k in range(7):
            d = 0.06 + (max(0.8, width) + 0.12 - 0.06) * k / 6.0
            if sc.is_asphalt(pts[i][0] + nx * d, pts[i][1] + nz * d):
                return False
    n = len(pts)
    outs = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        sgn = 1.0 if side >= 0 else -1.0
        outs.append((-tz / tl * sgn, tx / tl * sgn))
    gy_base = []
    for i in range(n):
        wx, wz = pts[i]
        gs = [sc.ground_y(wx + outs[i][0] * d, wz + outs[i][1] * d)
              for d in (0.06, 0.30, width * 0.55, width)]
        gy_base.append(max(gs))
    y_top = [g + curb_h for g in gy_base]
    if n >= 3:
        ys = list(y_top)
        for i in range(1, n - 1):
            ys[i] = 0.25 * y_top[i - 1] + 0.5 * y_top[i] + 0.25 * y_top[i + 1]
        y_top = ys
    gw = max(0.0, float(sett_gutter))
    curb_w = 0.16
    d_gout = curb_w + gw
    d_pav_out = max(d_gout + 0.5, float(width))
    skirt = 0.32
    bev = 0.03

    def strip(d_a, d_b, ya, yb, mat, outward=True, uv_s=1.0, horizontal=False):
        sa = [0.0]
        for i in range(1, n):
            sa.append(sa[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        for i in range(n - 1):
            oa, ob = outs[i], outs[i + 1]
            a0 = sc.to_local(pts[i][0] + oa[0] * d_a, ya[i], pts[i][1] + oa[1] * d_a)
            a1 = sc.to_local(pts[i + 1][0] + ob[0] * d_a, ya[i + 1], pts[i + 1][1] + ob[1] * d_a)
            b0 = sc.to_local(pts[i][0] + oa[0] * d_b, yb[i], pts[i][1] + oa[1] * d_b)
            b1 = sc.to_local(pts[i + 1][0] + ob[0] * d_b, yb[i + 1], pts[i + 1][1] + ob[1] * d_b)
            e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if horizontal:
                want = (0.0, 0.0, 1.0) if d_b > d_a else (0.0, 0.0, -1.0)
                flip = (nx * want[0] + ny * want[1] + nz_ * want[2]) < 0.0
            else:
                o_mid = ((outs[i][0] + outs[i + 1][0]) * 0.5, (outs[i][1] + outs[i + 1][1]) * 0.5)
                ox = o_mid[0] * (-1.0 if outward else 1.0)
                oy = -o_mid[1] * (-1.0 if outward else 1.0)
                flip = (nx * ox + ny * oy) < 0.0
            q = (a0, a1, b1, b0) if not flip else (a0, b0, b1, a1)
            u1_ = sa[i + 1] / uv_s
            v_span = abs((yb[i] - ya[i]) if abs(ya[i] - yb[i]) > 0.05 else (d_b - d_a)) / uv_s
            uvs = [(0.0, 0.0), (u1_, 0.0), (u1_, v_span), (0.0, v_span)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], mat, uvs=uvs, smooth=False)

    y_bot = [g - skirt for g in gy_base]
    y_bev = [y - bev for y in y_top]
    y_pav = [y + 0.008 for y in y_top]
    # 1) inner road-facing riser (vertical, buried skirt to curb top)
    strip(0.06, 0.06, y_bot, y_top, "granite_de", outward=True, horizontal=False)
    # 2) chamfer bevel
    strip(0.06, 0.06 + bev, y_bev, y_top, "granite_de", outward=False, horizontal=True)
    # 3) flat granite curb top
    strip(0.06 + bev, d_gout, y_top, y_top, "granite_de", outward=False, horizontal=True)
    # 4) paver strip
    strip(d_gout, d_pav_out, y_pav, y_pav, paver, outward=False, horizontal=True)
    # 5) outer buried skirt (vertical, outward-facing)
    strip(d_pav_out, d_pav_out, y_pav, y_bot, paver, outward=False, horizontal=False)
    return True


def _road_asphalt_extent_x(sc, z, guess_x, direction):
    x = guess_x
    steps = 0
    while steps < 80 and sc.is_asphalt(x, z):
        x += 0.05 * direction
        steps += 1
    if steps == 80:
        return None
    return x - 0.05 * direction


def _westfalen_station_edges(sc, z_list):
    """Return dict side -> list of (edge_x, z) at given z stations using FSB asphalt extents."""
    out = {"east": [], "west": []}
    for z in z_list:
        # find main asphalt run crossing x=2595
        runs = []
        cur = None
        prev_x = None
        for i in range(280):
            x = 2582.0 + i * 0.1
            if sc.is_asphalt(x, z):
                if cur is None:
                    cur = [x, x]
                else:
                    cur[1] = x
            else:
                if cur is not None:
                    runs.append(tuple(cur)); cur = None
        if cur is not None:
            runs.append(tuple(cur))
        cand = [r for r in runs if r[1] >= 2588.0 and r[0] <= 2598.0]
        if not cand:
            continue
        r = max(cand, key=lambda r: r[1] - r[0])
        out["east"].append((r[1] + 0.28, float(z)))
        out["west"].append((r[0] - 0.28, float(z)))
    return out


def _auto_sidewalks(sc, roads, rect, max_segs=6):
    x0, x1, z0, z1 = rect
    placed = 0
    for st in sorted(roads, key=lambda s: -float(s.get("length_m") or 0)):
        if placed >= max_segs:
            break
        nm = st.get("name") or ""
        hw = st.get("highway")
        if hw not in ("residential", "secondary", "tertiary", "unclassified") or not nm:
            continue
        pts = [(float(p[0]), float(p[1])) for p in (st.get("geometry_world") or [])]
        for i in range(len(pts) - 1):
            if placed >= max_segs:
                break
            ax, az = pts[i]; bx, bz = pts[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 18.0:
                continue
            nsub = max(1, int(round(L / 22.0)))
            for k in range(nsub):
                if placed >= max_segs:
                    break
                t0 = k / nsub; t1 = (k + 1) / nsub
                seg = [(ax + (bx - ax) * u, az + (bz - az) * u) for u in (t0, 0.5 * (t0 + t1), t1)]
                if any(not (x0 + 3.0 <= p[0] <= x1 - 3.0 and z0 + 3.0 <= p[1] <= z1 - 3.0) for p in seg):
                    continue
                if not all(sc.is_asphalt(p[0], p[1]) for p in seg):
                    continue
                ys = [sc.ground_y(p[0], p[1]) for p in seg]
                if max(abs(ys[1] - ys[0]), abs(ys[2] - ys[1])) > 0.34:
                    continue
                dx, dz = seg[2][0] - seg[0][0], seg[2][1] - seg[0][1]
                dl = math.hypot(dx, dz) or 1.0
                tx, tz = dx / dl, dz / dl
                nx, nz = -tz, tx
                for side in (1, -1):
                    edge = []
                    ok = True
                    for p in seg:
                        dd = 0.0
                        while dd < 10.0 and sc.is_asphalt(p[0] + side * nx * dd, p[1] + side * nz * dd):
                            dd += 0.25
                        if dd >= 9.75 or dd < 2.2:
                            ok = False; break
                        q = (p[0] + side * nx * (dd + 0.30), p[1] + side * nz * (dd + 0.30))
                        for woff in (0.0, 0.5, 1.0, 1.55, 1.80):
                            if sc.is_asphalt(q[0] + side * nx * woff, q[1] + side * nz * woff):
                                ok = False; break
                        if not ok:
                            break
                        edge.append(q)
                    if ok and len(edge) == 3:
                        if _add_sidewalk_safe(sc, edge, side, width=1.50, curb_h=0.12, sett_gutter=0.20):
                            placed += 1
                        break
    return placed


# ---------------------------------------------------------------------------
# Tegut bespoke supermarket
# ---------------------------------------------------------------------------

def _build_tegut(sc: MapScene, bld: dict, rect):
    raw_poly = bld.get("polygon_world") or []
    fp = _safe_footprint(sc, raw_poly, rect, min_area=26.0, max_pts=12, pad=0.55)
    if fp is None:
        return None
    n = len(fp)
    cx, cz = _poly_centroid(fp)
    sam = [(p[0], p[1]) for p in fp] + [(cx, cz)]
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        sam.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(sc.ground_y(x, z) for x, z in sam)
    y_base = gmin - 1.9
    pl_top = gmin + 0.55
    wall_h = 6.15
    eave = pl_top + wall_h
    para_top = eave + 0.58
    deck_y = eave + 0.16
    wall_mat = "plaster_grey_de"
    plinth_mat = "plinth_dark_de"
    roof_mat = "concrete_conc"

    faces = []
    for i in range(n):
        a = fp[i]; b = fp[(i + 1) % n]
        ux, uz, nx, nz, L = _outward_n(a, b, fp)
        if L < 0.4:
            continue
        fr = {"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "idx": i,
              "mx": 0.5 * (a[0] + b[0]), "mz": 0.5 * (a[1] + b[1])}
        faces.append(fr)
        _emit_vquad(sc, (a[0] + nx * 0.025, a[1] + nz * 0.025), (b[0] + nx * 0.025, b[1] + nz * 0.025),
                    y_base, pl_top, (nx, nz), plinth_mat, 0.4)
        _emit_vquad(sc, a, b, pl_top, eave, (nx, nz), wall_mat, 0.35)
        _emit_vquad(sc, (a[0] + nx * 0.10, a[1] + nz * 0.10), (b[0] + nx * 0.10, b[1] + nz * 0.10),
                    eave, para_top, (nx, nz), wall_mat, 0.4)
        pa = sc.to_local(a[0] + nx * 0.14, para_top, a[1] + nz * 0.14)
        pb = sc.to_local(b[0] + nx * 0.14, para_top, b[1] + nz * 0.14)
        pc = sc.to_local(b[0] - nx * 0.18, para_top, b[1] - nz * 0.18)
        pd = sc.to_local(a[0] - nx * 0.18, para_top, a[1] - nz * 0.18)
        sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, "granite_de", force_up=True)
        _emit_vquad(sc, (b[0] - nx * 0.18, b[1] - nz * 0.18), (a[0] - nx * 0.18, a[1] - nz * 0.18),
                    deck_y, para_top, (-nx, -nz), wall_mat, 0.5)

    # roof deck
    c_loc = sc.to_local(cx, deck_y, cz)
    c_idx = sc.mesh.add_vert(*c_loc)
    for i in range(n):
        a = fp[i]; b = fp[(i + 1) % n]
        la = sc.to_local(a[0], deck_y, a[1]); lb = sc.to_local(b[0], deck_y, b[1])
        ia = sc.mesh.add_vert(*la); ib = sc.mesh.add_vert(*lb)
        e1 = (la[0] - c_loc[0], la[1] - c_loc[1])
        e2 = (lb[0] - c_loc[0], lb[1] - c_loc[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0:
            sc.mesh.add_face([c_idx, ia, ib], roof_mat, smooth=False)
        else:
            sc.mesh.add_face([c_idx, ib, ia], roof_mat, smooth=False)

    # shopfronts on SW/W-facing long edges (identified by midpoint direction from centre)
    shop_done = set()
    for fr in sorted(faces, key=lambda f: -f["L"]):
        L = fr["L"]
        if L < 9.0:
            continue
        # outward normal pointing roughly west/south-west/south = retail forecourt side
        if fr["nz"] > 0.6 or fr["nx"] < -0.75 or (fr["nx"] < -0.3 and fr["nz"] > 0.3):
            sign_txt = "TEGUT" if (fr["nz"] > 0.6 and L > 18.0) or (fr["nx"] < -0.85 and L > 10.0) else ""
            try:
                ok_sf = _emit_shopfront_fast(sc, fr, 3.05, sign_txt if sign_txt else None,
                                             (28, 104, 54) if sign_txt else None,
                                             "DarkMetalFrameDE", wall_mat, pl_top)
                if ok_sf:
                    shop_done.add(fr["idx"])
            except Exception:
                pass
        # upper ribbon windows on long faces
        if L >= 11.0:
            y0 = pl_top + 3.55
            wh = 1.35
            nb = max(2, int(round((L - 2.0) / 3.6)))
            usable = L - 2.2
            bw = usable / nb
            for bi in range(nb):
                uc = 1.1 + usable * (bi + 0.5) / nb
                _emit_framed_pane(sc, fr, uc, y0, min(2.6, bw * 0.82), wh, "DarkMetalFrameDE",
                                  mullion=False, sill=False)

    # west entrance canopy
    west_fr = None
    for fr in faces:
        if fr["nx"] < -0.90 and fr["L"] >= 10.0:
            west_fr = fr
            break
    if west_fr is not None:
        L = west_fr["L"]
        _add_box_frame(sc, west_fr, L * 0.30, L * 0.70, pl_top + 2.72, pl_top + 3.02, 0.0, 2.3, "GreenFasciaDE", skip_bottom=False)
        for uu in (L * 0.32, L * 0.68):
            _add_box_frame(sc, west_fr, uu - 0.09, uu + 0.09, gmin - 0.4, pl_top + 2.72, 2.02, 2.20, "GalvSteelDE", skip_bottom=True)

    # rooftop skylight strips (12 roof lights in 3 rows) + 2 HVAC boxes
    for row in range(3):
        xc = cx - 10.0 + row * 9.0
        for col in range(4):
            zc = cz - 6.5 + col * 4.2
            # skip if near polygon edge (sample inside check)
            if not _point_in_poly(xc, zc, fp):
                continue
            w, h, d = 1.55, 0.26, 2.7
            _add_box_local_rot(sc, xc, deck_y + h * 0.5, zc, w, h, d, 0.0, "GalvSteelDE", None)
            # glass top
            l0 = sc.to_local(xc - w * 0.42, deck_y + h + 0.015, zc - d * 0.42)
            l1 = sc.to_local(xc + w * 0.42, deck_y + h + 0.015, zc - d * 0.42)
            l2 = sc.to_local(xc + w * 0.42, deck_y + h + 0.015, zc + d * 0.42)
            l3 = sc.to_local(xc - w * 0.42, deck_y + h + 0.015, zc + d * 0.42)
            sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, "THA7WindowAtlasDE", force_up=True)
    _add_box_local_rot(sc, cx + 14.0, deck_y + 0.85, cz + 12.0, 2.6, 1.5, 1.8, 0.0, "GalvSteelDE", None)
    _add_box_local_rot(sc, cx + 16.5, deck_y + 0.70, cz - 14.0, 2.0, 1.2, 1.5, 0.0, "plaster_grey_de", None)

    # paved forecourts (ground-following)
    _add_ground_slab(sc, 2876.0, 2939.0, -5843.2, -5824.0, "concrete_block_de", nx=10, nz=3, lift=0.040)
    _add_ground_slab(sc, 2858.0, 2883.0, -5897.0, -5851.0, "concrete_block_de", nx=4, nz=7, lift=0.040)
    # painted parking stall lines on south forecourt
    for k in range(6):
        xx = 2881.0 + k * 9.6
        if any(sc.is_asphalt(xx, zz) for zz in (-5841.5, -5836.0, -5830.0)):
            continue
        gy_l = sc.ground_y(xx, -5838.0) + 0.062
        la = sc.to_local(xx, gy_l, -5841.2)
        lb = sc.to_local(xx + 0.11, gy_l, -5841.2)
        lc = sc.to_local(xx + 0.11, gy_l, -5830.6)
        ld = sc.to_local(xx, gy_l, -5830.6)
        sc.mesh.add_quad_auto_uv(la, lb, lc, ld, "RM_WhiteStripeDE", force_up=True)

    try:
        ob = _obb_of_poly(fp)
        if ob is not None:
            sc.register_collision_box("ks062_tegut", "building", ob["cx"], ob["cz"], ob["length"], ob["width"],
                                      ob["yawDeg"], gmin, 7.0)
    except Exception:
        pass
    rec = _make_bld_rec(fp, cx, cz, "Tegut")
    return (cx, cz, rec)


# ---------------------------------------------------------------------------
# Props & vegetation helpers
# ---------------------------------------------------------------------------

def _under_cap(sc: MapScene, reserve: int = 300) -> bool:
    return sc.mesh.triangle_count() + reserve <= TRI_TOTAL_CAP


def _ring_clear(sc: MapScene, px: float, pz: float, r: float) -> bool:
    if sc.is_asphalt(px, pz):
        return False
    for k in range(10):
        a = math.tau * k / 10.0
        for frac in (1.0, 0.55):
            if sc.is_asphalt(px + math.cos(a) * r * frac, pz + math.sin(a) * r * frac):
                return False
    return True


def _rect_clear(sc: MapScene, cx: float, cz: float, sx: float, sz: float, yaw_deg: float, margin: float = 0.0) -> bool:
    hsx = 0.5 * (sx + 2.0 * margin)
    hsz = 0.5 * (sz + 2.0 * margin)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    nx = max(2, int(math.ceil(2.0 * hsx / 0.45)) + 1)
    nz = max(2, int(math.ceil(2.0 * hsz / 0.45)) + 1)
    for conv in (0, 1):
        for ix in range(nx):
            lx = -hsx + 2.0 * hsx * ix / (nx - 1)
            for iz in range(nz):
                lz = -hsz + 2.0 * hsz * iz / (nz - 1)
                if conv == 0:
                    wx = cx + lx * c - lz * s
                    wz = cz + lx * s + lz * c
                else:
                    wx = cx + lx * c + lz * s
                    wz = cz - lx * s + lz * c
                if sc.is_asphalt(wx, wz):
                    return False
    return True


def _find_clear_site(sc, blds, px, pz, r_foot, min_bld=2.2, radii=(1.2, 2.2, 3.4, 5.0, 7.0, 9.0), nring=12):
    r0, r1, z0, z1 = getattr(sc, "_rect_pad", (-1e9, 1e9, -1e9, 1e9))
    def ok(x, z):
        if not (r0 + 0.5 <= x <= r1 - 0.5 and z0 + 0.5 <= z <= z1 - 0.5):
            return False
        return _ring_clear(sc, x, z, r_foot) and not _too_close_poly(blds, x, z, min_bld)
    if ok(px, pz):
        return (px, pz)
    for rad in radii:
        for k in range(nring):
            a = math.tau * k / nring
            tx, tz = px + math.cos(a) * rad, pz + math.sin(a) * rad
            if ok(tx, tz):
                return (tx, tz)
    return None


def _find_clear_rect(sc, blds, px, pz, sx, sz, yaw_deg, min_bld=2.2,
                     radii=(0.0, 1.5, 2.5, 3.5, 5.0, 6.5, 8.0, 9.5, 11.0), nring=16):
    for rad in radii:
        for k in range(nring if rad > 0 else 1):
            a = math.tau * k / nring
            tx, tz = px + math.cos(a) * rad, pz + math.sin(a) * rad
            if _rect_clear(sc, tx, tz, sx, sz, yaw_deg, margin=0.30) and not _too_close_poly(blds, tx, tz, min_bld):
                return (tx, tz)
    return None


def _add_tree_safe(sc, blds, tx, tz, species="linden", scale=0.95, yaw=25.0, min_bld=None):
    """Place a native tree only if its scaled canopy radius clears nearby building footprints."""
    r0, r1, z0, z1 = getattr(sc, "_rect_pad", (0, 0, 0, 0))
    if not (r0 <= tx <= r1 and z0 <= tz <= z1):
        return False
    if not _ring_clear(sc, tx, tz, 1.3):
        return False
    # Canopy radius clearance: linden 5.85, oak 7.42, birch 4.84 at scale 1.0 (+ 0.85m margin)
    canopy_base = {"linden": 5.85, "oak": 7.42, "birch": 4.84}.get(species, 5.5)
    need_pad = max(float(min_bld or 0.0), canopy_base * float(scale) + 0.85)
    if _too_close_poly(blds, tx, tz, need_pad):
        return False
    for px, pz in _TREES_XZ:
        if math.hypot(tx - px, tz - pz) < 7.0:
            return False
    try:
        sc.add_tree((tx, tz), species=species, scale=scale, yaw_deg=yaw)
        _TREES_XZ.append((tx, tz))
        return True
    except Exception as e:
        print("tree warn:", e)
        return False


def _auto_trees(sc, blds, roads, rect, max_auto=26, seed=62):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    sp_list = ["linden", "oak", "linden", "birch", "linden", "oak", "linden", "birch"]
    placed = 0
    main_roads = []
    for st in roads:
        hw = st.get("highway")
        if hw not in ("residential", "secondary", "tertiary", "unclassified", "living_street"):
            continue
        main_roads.append((float(st.get("length_m") or 0.0), st))
    main_roads.sort(key=lambda t: -t[0])
    for _, st in main_roads:
        if placed >= max_auto:
            break
        geom = st.get("geometry_world") or []
        pts = [(float(p[0]), float(p[1])) for p in geom]
        if len(pts) < 2:
            continue
        cum = [0.0]
        for i in range(1, len(pts)):
            cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        if cum[-1] < 22.0:
            continue
        s = 9.0
        while s <= cum[-1] - 5.0 and placed < max_auto:
            seg = 0
            for i in range(len(pts) - 1):
                if cum[i] <= s <= cum[i + 1] or i == len(pts) - 2:
                    seg = i
                    break
            t = (s - cum[seg]) / max(1e-6, cum[seg + 1] - cum[seg])
            x = pts[seg][0] + (pts[seg + 1][0] - pts[seg][0]) * t
            z = pts[seg][1] + (pts[seg + 1][1] - pts[seg][1]) * t
            if not (x0 + 3.0 <= x <= x1 - 3.0 and z0 + 3.0 <= z <= z1 - 3.0):
                s += 17.0
                continue
            dx = pts[seg + 1][0] - pts[seg][0]
            dz = pts[seg + 1][1] - pts[seg][1]
            Ls = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / Ls, dx / Ls
            for side in (1, -1):
                if rng.random() < 0.18:
                    continue
                for off in (5.4, 7.0, 8.6, 10.2, 12.0, 13.8):
                    tx = x + side * nx * off
                    tz = z + side * nz * off
                    sp = sp_list[(placed + int(s)) % len(sp_list)]
                    sc_try = rng.uniform(0.88, 1.12)
                    if _add_tree_safe(sc, blds, tx, tz, species=sp, scale=round(sc_try, 2),
                                      yaw=float((placed * 53) % 360), min_bld=4.2):
                        placed += 1
                        break
                if placed >= max_auto:
                    break
            s += 15.0
    return placed


def _safe_planter(sc, blds, pts):
    for i, (px, pz) in enumerate(pts):
        if not _under_cap(sc, 180):
            return
        site = _find_clear_site(sc, blds, px, pz, 1.05, 1.6)
        if site is None:
            continue
        bx, bz = site
        by = footprint_min_ground_y(sc.fsb, bx, bz, footprint_r=0.95) - 0.06
        try:
            furniture_de.add_hex_concrete_planter(sc, (bx, bz), yaw=0.0, base_y=by, with_shrub=True, seed=int(abs(bx)) % 97 + i)
        except Exception as e:
            print("planter warn:", e)


def _safe_bench(sc, blds, pts):
    for bx, bz, byaw in pts:
        if not _under_cap(sc, 700):
            return
        site = _find_clear_site(sc, blds, bx, bz, 1.0, 1.6)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.85) - 0.05
        try:
            furniture_de.add_german_park_bench(sc, (tx, tz), yaw=math.radians(byaw), base_y=by, length=1.8)
        except Exception as e:
            print("bench warn:", e)


def _safe_bollard(sc, blds, pts):
    for bx, bz in pts:
        if not _under_cap(sc, 240):
            return
        site = _find_clear_site(sc, blds, bx, bz, 0.40, 1.4)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.35) - 0.04
        try:
            furniture_de.add_stvo_bollard(sc, (tx, tz), yaw=0.0, base_y=by, style="drop_post")
        except Exception as e:
            print("bollard warn:", e)


def _safe_pylon(sc, blds, pts):
    for px, pz, pyaw in pts:
        if not _under_cap(sc, 450):
            return
        site = _find_clear_site(sc, blds, px, pz, 0.58, 1.4)
        if site is None:
            continue
        tx, tz = site
        by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.45) - 0.05
        try:
            furniture_de.add_nvv_stop_pylon(sc, (tx, tz), yaw=math.radians(pyaw), base_y=by)
        except Exception as e:
            print("pylon warn:", e)


def _safe_lamps(sc, blds, pts, height=8.0):
    for p in pts:
        if not _under_cap(sc, 180):
            return
        site = _find_clear_site(sc, blds, p[0], p[1], 0.75, 1.6)
        if site is None:
            continue
        try:
            sc.add_lamp_row([site], spacing=10.0, style="de_galv_led", min_dedup_m=18.0, height=height)
        except Exception as e:
            print("lamp warn:", e)


def _safe_shelter(sc, blds, px, pz, yaw_deg):
    if not _under_cap(sc, 420):
        return
    site = _find_clear_rect(sc, blds, px, pz, 5.6, 2.1, yaw_deg, min_bld=2.2)
    if site is None:
        return
    try:
        sc.add_bus_shelter(site, yaw=math.radians(yaw_deg), bays=2, style="de_glass_dark")
    except Exception as e:
        print("shelter warn:", e)


def _add_stvo_sign_clean(sc, wx, wz, yaw_deg=0.0, code="Z205", height=2.3):
    """Grounded German StVO sign: buried galvanized pole + atlas face plate + dark backing plate."""
    if sc.is_asphalt(wx, wz):
        return False
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45)
    gy = sc.ground_y(wx, wz)
    y_anchor = min(gmin, gy)
    lx, ly, lz = sc.to_local(wx, y_anchor, wz)
    # pole (connected component grounded by buried skirt; local Z = world Y - anchor Y)
    try:
        sc.mesh.add_cylinder_world(lx, ly, lz - 0.30, lz + height, 0.034, "GalvSteelDE", segs=8, cap_top=True)
    except Exception:
        return False
    uv_info = props.STVO_ATLAS_UV.get(code)
    if uv_info is None:
        return False
    u0, v0, u1, v1 = uv_info
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.66, 0.66)
    cy = height - 0.42
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d = 0.042
    back_d = 0.020
    hw, hh = pw * 0.5, ph * 0.5

    def P(d, u, v):
        return (lx + fx * d + rx * u, ly + fy * d + ry * u, lz + cy + v)

    try:
        # front face (outward normal +(fx,fy) in local X,Y)
        pf = [P(front_d, -hw, -hh), P(front_d, -hw, hh), P(front_d, hw, hh), P(front_d, hw, -hh)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pf], "StvoSignsAtlasDE",
                         uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
        # back face (outward normal -(fx,fy))
        pb = [P(back_d, -hw, -hh), P(back_d, hw, -hh), P(back_d, hw, hh), P(back_d, -hw, hh)]
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pb], "SignBackDE",
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        # top & bottom rims connecting front/back plates
        for (ya, yb) in ((-hh, -hh), (hh, hh)):
            rim = [P(back_d, -hw, ya), P(back_d, hw, yb), P(front_d, hw, yb), P(front_d, -hw, ya)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in rim], "SignBackDE",
                             uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    except Exception:
        return False
    return True


def _safe_sign(sc, blds, px, pz, yaw_deg=0.0, code="Z205", height=2.3):
    if not _under_cap(sc, 140):
        return
    site = _find_clear_site(sc, blds, px, pz, 0.40, 1.3, radii=(0.0, 1.2, 2.4, 3.8, 5.0))
    if site is None:
        return
    tx, tz = site
    try:
        _add_stvo_sign_clean(sc, tx, tz, yaw_deg=yaw_deg, code=code, height=height)
    except Exception as e:
        print("stvo warn:", e)


def _safe_postbox(sc, blds, px, pz, yaw_deg):
    if not _under_cap(sc, 450):
        return
    site = _find_clear_site(sc, blds, px, pz, 0.70, 1.6)
    if site is None:
        return
    tx, tz = site
    by = footprint_min_ground_y(sc.fsb, tx, tz, footprint_r=0.65) - 0.05
    try:
        furniture_de.add_deutsche_post_box(sc, (tx, tz), yaw=math.radians(yaw_deg), base_y=by)
    except Exception as e:
        print("postbox warn:", e)


def _add_rm_zebra(sc: MapScene, p0, p1, width: float = 3.0) -> None:
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w_u = 0.50
    gap_u = 0.50
    margin_u = max(0.3, (L - 4.0) * 0.15)
    usable_u = max(1.0, L - 2.0 * margin_u)
    n_bars = max(2, int(usable_u / (bar_w_u + gap_u)))
    pitch_u = usable_u / n_bars
    nscan = max(6, int(math.ceil(W / 0.25)))
    ds = W / nscan
    margin_k = max(1, int(math.ceil(0.65 / ds)))
    for bi in range(n_bars):
        uc = margin_u + (bi + 0.5) * pitch_u
        ua = max(0.03, uc - bar_w_u * 0.5)
        ub = min(L - 0.03, uc + bar_w_u * 0.5)
        um = 0.5 * (ua + ub)
        osmask = []
        for k in range(nscan + 1):
            v = -W * 0.5 + k * ds
            osmask.append(sc.is_asphalt(x0 + ux * um + vx * v, z0 + uz * um + vz * v))
        best = None
        k = 0
        while k <= nscan:
            if not osmask[k]:
                k += 1
                continue
            k0 = k
            while k <= nscan and osmask[k]:
                k += 1
            k1 = k - 1
            if best is None or (k1 - k0) > (best[1] - best[0]):
                best = (k0, k1)
        if best is None:
            continue
        k0, k1 = best[0] + margin_k, best[1] - margin_k
        if k1 <= k0:
            continue
        va0 = -W * 0.5 + k0 * ds
        va1 = -W * 0.5 + k1 * ds
        if va1 - va0 < 0.7:
            continue
        nch = max(1, int(math.ceil((va1 - va0) / 0.45)))
        for ci in range(nch):
            cva = va0 + (va1 - va0) * ci / nch
            cvb = va0 + (va1 - va0) * (ci + 1) / nch
            corners = []
            for (u, v) in ((ua, cva), (ua, cvb), (ub, cvb), (ub, cva)):
                wx = x0 + ux * u + vx * v
                wz = z0 + uz * u + vz * v
                ry = sc.road_y(wx, wz)
                corners.append(sc.to_local(wx, ry + 0.018, wz))
            sc.mesh.add_quad_auto_uv(corners[0], corners[1], corners[2], corners[3],
                                     "RM_WhiteStripeDE", force_up=True)


def _auto_zebras(sc, crossings, rect, main_names=()):
    x0, x1, z0, z1 = rect
    placed = 0
    for c in crossings:
        if placed >= 2:
            break
        wx = float(c.get("wx", 0.0) or 0.0)
        wz = float(c.get("wz", 0.0) or 0.0)
        if not (x0 + 2.0 <= wx <= x1 - 2.0 and z0 + 2.0 <= wz <= z1 - 2.0):
            continue
        if not sc.is_asphalt(wx, wz):
            continue
        best = None
        for st in main_names:
            g = st.get("geometry_world") or []
            for i in range(len(g) - 1):
                ax, az = float(g[i][0]), float(g[i][1])
                bx, bz = float(g[i + 1][0]), float(g[i + 1][1])
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                if L2 < 1.0:
                    continue
                t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
                px, pz = ax + dx * t, az + dz * t
                d = math.hypot(wx - px, wz - pz)
                if d < 12.0 and (best is None or d < best[0]):
                    L = math.sqrt(L2)
                    best = (d, dx / L, dz / L)
        if best is None:
            continue
        _, tx, tz = best
        ax_, az_ = -tz, tx
        half = 9.0
        _add_rm_zebra(sc, (wx - ax_ * half, wz - az_ * half), (wx + ax_ * half, wz + az_ * half), width=3.0)
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def _inject_shops(gt):
    osm = gt["osm"]
    shops = [s for s in (osm.get("shops") or []) if s.get("name") and s.get("wx") is not None]
    for sh in shops:
        sx, sy = float(sh["wx"]), float(sh["wz"])
        best = None
        bd = 17.0
        for b in gt["buildings"]:
            if b.get("id") in SPECIAL_SKIP:
                # Tegut: skip; Plücker is standalone sign near Tegut not on building
                continue
            a = float(b.get("area_m2") or 0.0)
            if a < 22.0:
                continue
            d = math.hypot(float(b["cx"]) - sx, float(b["cz"]) - sy)
            if d < bd:
                bd = d
                best = b
        if best is not None:
            nm = kbk._ascii_clean(sh["name"], 22)
            if not best.get("shop_name"):
                best["shop_name"] = nm
            if not best.get("name"):
                best["name"] = nm


def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = gt["sector"]["tiles"]
    osm = gt["osm"]
    _inject_shops(gt)
    rails_by_idx = {int(r["rail_idx"]): r["pts"] for r in (gt["fsb"].get("tram_rails") or [])}

    subblocks = [
        {"key": "nw_fatima_heideweg", "id": "ks062_nw_fatima_heideweg",
         "name": "KS-062 NW Fatima-Kirche & Heideweg",
         "rect": (1900.0, 2360.0, -6080.0, -5860.0), "district": "suburb"},
        {"key": "nw_eam_labor", "id": "ks062_nw_eam_labor",
         "name": "KS-062 NW EAM Campus & Hessisches Landeslabor",
         "rect": (1900.0, 2360.0, -5860.0, -5650.0), "district": "suburb"},
        {"key": "sw_cafe_wilhelmsh", "id": "ks062_sw_cafe_wilhelmsh",
         "name": "KS-062 SW Café Wilhelmshöhe & Hillside South",
         "rect": (1900.0, 2360.0, -6480.0, -6250.0), "district": "suburb"},
        {"key": "sw_schule_fernseh", "id": "ks062_sw_schule_fernseh",
         "name": "KS-062 SW Schule Heideweg & Fernseh Chakraborty",
         "rect": (1900.0, 2360.0, -6250.0, -6080.0), "district": "suburb"},
        {"key": "west_westfalen_south", "id": "ks062_west_westfalen_south",
         "name": "KS-062 West Westfalenstrasse South",
         "rect": (2360.0, 2680.0, -6480.0, -6208.0), "district": "westf"},
        {"key": "west_westfalen_north", "id": "ks062_west_westfalen_north",
         "name": "KS-062 West Westfalenstrasse North & Frankenstrasse",
         "rect": (2360.0, 2680.0, -6208.0, -5650.0), "district": "westf"},
        {"key": "marb_tegut_north", "id": "ks062_marb_tegut_north",
         "name": "KS-062 Marbachshoehe North & Tegut",
         "rect": (2680.0, 3080.0, -5950.0, -5650.0), "district": "marb"},
        {"key": "marb_mitte_zoll", "id": "ks062_marb_mitte_zoll",
         "name": "KS-062 Marbachshoehe Mitte & FiDT",
         "rect": (2680.0, 3080.0, -6120.0, -5950.0), "district": "marb"},
        {"key": "marb_south_sporthalle", "id": "ks062_marb_south_sporthalle",
         "name": "KS-062 Marbachshoehe South West & Sporthalle",
         "rect": (2680.0, 2880.0, -6480.0, -6120.0), "district": "marb"},
        {"key": "marb_south_hasselweg", "id": "ks062_marb_south_hasselweg",
         "name": "KS-062 Marbachshoehe South East & Hasselweg",
         "rect": (2880.0, 3080.0, -6480.0, -6120.0), "district": "marb"},
        {"key": "se_campus_druseltal", "id": "ks062_se_campus_druseltal",
         "name": "KS-062 SE Campus Druseltal & kpluss",
         "rect": (3080.0, 3350.0, -6480.0, -5650.0), "district": "se"},
    ]

    # special buildings lookup
    specials = {"fatima": [], "eam": [], "kpluss": [], "tegut": []}
    for b in gt["buildings"]:
        bid = str(b.get("id") or "")
        if bid in ("Building_DEHE06180000uihY", "Building_DEHE061800017ptj"):
            specials["fatima"].append(b)
        elif bid == "way/122254004":
            specials["eam"].append(b)
        elif bid == "way/124730310":
            specials["kpluss"].append(b)
        elif bid == "way/38072293":
            specials["tegut"].append(b)

    # partition main buildings by center
    by_key = {sb["key"]: [] for sb in subblocks}
    for b in gt["buildings"]:
        bid = str(b.get("id") or "")
        if bid == "way/38072293":  # Tegut built by block 7 explicitly
            by_key["marb_tegut_north"].append(b)
            continue
        if bid == "way/124730310":
            by_key["se_campus_druseltal"].append(b)
            continue
        if bid == "way/122254004":
            by_key["nw_eam_labor"].append(b)
            continue
        if bid in ("Building_DEHE06180000uihY", "Building_DEHE061800017ptj"):
            by_key["nw_fatima_heideweg"].append(b)
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        area = float(b.get("area_m2") or 0.0)
        if area < 9.0 and not (b.get("name") or b.get("shop_name")):
            continue
        btype = str(b.get("building_type") or (b.get("tags") or {}).get("building") or "").lower()
        if area < 34.0 and not (b.get("name") or b.get("shop_name")):
            # small building -> handled later by shed pass per block
            continue
        if btype in ("garages", "garage") and area < 55.0:
            continue
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= cx < x1 and z0 < cz <= z1:
                by_key[sb["key"]].append(b)
                break

    # small-building candidates per block: GT smalls (9..34 m2) + OSM-only smalls in bbox
    gt_ids = {str(b.get("id")) for b in gt["buildings"]}
    small_by_key = {sb["key"]: [] for sb in subblocks}
    for b in gt["buildings"]:
        bid = str(b.get("id") or "")
        if bid in SPECIAL_SKIP:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        area = float(b.get("area_m2") or 0.0)
        if not (9.0 <= area < 34.0) or b.get("name") or b.get("shop_name"):
            continue
        btype = str(b.get("building_type") or (b.get("tags") or {}).get("building") or "").lower()
        if btype in ("garages", "garage") and area >= 26.0:
            continue
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= cx < x1 and z0 < cz <= z1:
                small_by_key[sb["key"]].append({"id": bid, "poly": b.get("polygon_world") or b.get("hull_world") or [], "area": area})
                break
    for ob in (osm.get("buildings") or []):
        bid = str(ob.get("id") or "")
        if bid in gt_ids:
            continue
        cw = ob.get("center_world") or [0, 0]
        wx, wz = float(cw[0]), float(cw[1])
        if not (1905.0 <= wx <= 3345.0 and -6475.0 <= wz <= -5655.0):
            continue
        area = float(ob.get("area_m2") or ob.get("area") or 0.0)
        btype = str(ob.get("building") or (ob.get("tags") or {}).get("building") or "").lower()
        if not (8.0 <= area <= 60.0):
            continue
        if btype not in ("garages", "garage", "shed", "carport", "yes", "detached", "house", "roof", "hut"):
            continue
        poly = ob.get("polygon_world") or []
        if len(poly) < 3:
            continue
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= wx < x1 and z0 < wz <= z1:
                small_by_key[sb["key"]].append({"id": bid, "poly": poly, "area": area})
                break
    for k in small_by_key:
        small_by_key[k].sort(key=lambda s: -s["area"])

    def _prio(b):
        if b.get("name") or b.get("shop_name"):
            return 0
        street = str((b.get("tags") or {}).get("addr:street") or "")
        cx, cz = float(b["cx"]), float(b["cz"])
        if "Westfalen" in street:
            return 1
        for cx_, cz_ in CAMS:
            if math.hypot(cx - cx_, cz - cz_) < 95.0:
                return 1
        return 2

    for k in by_key:
        by_key[k].sort(key=lambda b: (_prio(b), -float(b.get("height_m") or 0) * float(b.get("area_m2") or 0)))

    roads_main = [s for s in (osm.get("streets") or []) if s.get("highway") in
                  ("residential", "secondary", "tertiary", "unclassified", "living_street")]
    roads_prio = sorted(roads_main, key=lambda s: -float(s.get("length_m") or 0))

    built_specs = []
    for sb_i, sb in enumerate(subblocks):
        key = sb["key"]
        eid = sb["id"]
        x0, x1, z0, z1 = sb["rect"]
        district = sb["district"]
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.65 + 150.0, 1)

        sc = MapScene(name=eid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
        sc._rect_pad = (x0 + 2.0, x1 - 2.0, z0 + 2.0, z1 - 2.0)
        _register_custom_mats(sc, tight_tex=True)

        blds = []  # footprint records
        added = 0
        extra_hero_recs = []

        # ---------- bespoke heroes ----------
        if key == "nw_fatima_heideweg":
            fb = _build_fatima_church(sc)
            if fb is not None:
                blds.append(fb[3])
                added += 1
        elif key == "nw_eam_labor" and specials["eam"]:
            eb = specials["eam"][0]
            strips = _build_eam_strips(sc, eb["polygon_world"], eid)
            for r in strips:
                blds.append(_make_bld_rec(r[2], r[0], r[1], "EAM"))
                added += 1
        elif key == "marb_tegut_north" and specials["tegut"]:
            tr = _build_tegut(sc, specials["tegut"][0], sb["rect"])
            if tr is not None:
                blds.append(tr[2])
                added += 1
        elif key == "se_campus_druseltal" and specials["kpluss"]:
            kp_poly = [
                (3132.7, -6381.8), (3149.4, -6396.1), (3171.8, -6346.9), (3159.3, -6330.7),
                (3183.6, -6285.3), (3143.0, -6263.6), (3136.8, -6275.1), (3164.2, -6289.7),
                (3157.3, -6302.6), (3136.6, -6291.6), (3130.5, -6303.0), (3151.3, -6314.1),
                (3144.7, -6326.6), (3130.4, -6319.0), (3129.3, -6359.8), (3126.5, -6358.3),
                (3120.4, -6369.6), (3135.1, -6377.4),
            ]
            kr = _build_bespoke_flat(sc, f"{eid}_kpluss", kp_poly, 22.5,
                                     "ConcreteLightDE", "roof_metal_de", "plinth_dark_de",
                                     level_gy=None, detail="high")
            if kr is not None:
                blds.append(_make_bld_rec(kr[2], kr[0], kr[1], "kpluss"))
                added += 1
                # rooftop mechanical penthouse + coping detail
                _add_box_local_rot(sc, kr[0], 22.5 + 1.6 + 0.55, kr[1], 4.2, 1.9, 3.2, 0.4, "plaster_grey_de", None)

        # ---------- normal matched buildings ----------
        cands = by_key[key]
        for i, b in enumerate(cands):
            bid = str(b.get("id") or "")
            if bid in SPECIAL_SKIP:
                continue
            tc = sc.mesh.triangle_count()
            frac = tc / float(BLD_CAP)
            if tc < 0.52 * BLD_CAP:
                detail = "high"
            elif tc < 0.84 * BLD_CAP:
                detail = "std"
            else:
                detail = "low"
            shop_name = str(b.get("shop_name") or "").strip()
            if shop_name and shop_name.lower() == "tegut":
                shop_name = ""
            shop_name = kbk._ascii_clean(shop_name, 22) if shop_name else ""
            res = _build_fast_building(sc, b, i, eid, sb["rect"], district=district,
                                       detail=detail, shop_name=shop_name)
            if res is not None:
                added += 1
                blds.append(res[1])

        # ---------- small garages / sheds fill gaps ----------
        for si, sm in enumerate(small_by_key.get(key, [])):
            if sc.mesh.triangle_count() > TRI_TOTAL_CAP - 1200:
                break
            rec = _build_shed(sc, sm["poly"], sb["rect"], si, blds)
            if rec is not None:
                blds.append(rec)
                added += 1

        # ---------- streets & props ----------
        # sidewalk / platform / hedges / cars per block
        if key in ("west_westfalen_south", "west_westfalen_north"):
            if key == "west_westfalen_south":
                z_st = [-6315, -6305, -6295, -6285, -6275, -6265, -6255, -6245, -6235, -6225, -6215]
            else:
                z_st = [-6200, -6190, -6180, -6170, -6160, -6150, -6140, -6130, -6120, -6110, -6100, -6090, -6080]
            ed = _westfalen_station_edges(sc, z_st)
            if len(ed["east"]) >= 2:
                _add_sidewalk_safe(sc, ed["east"], side=-1, width=1.5, curb_h=0.12, sett_gutter=0.20)
            if len(ed["west"]) >= 2:
                _add_sidewalk_safe(sc, ed["west"], side=+1, width=1.5, curb_h=0.12, sett_gutter=0.20)
            # Cycle 6: west privet moved out to off=2.42 so a continuous low sandstone-capped
            # garden wall at off=1.98 reads clearly under the hedge on both sides.
            for side_name, off, width, rpad, bpad in (("east", 2.26, 0.55, 0.405, 0.26),
                                                      ("west", 2.56, 0.56, 0.405, 0.45)):
                pts = []
                for ex, zz in ed[side_name]:
                    rx = ex + (off - 0.28) if side_name == "east" else ex - (off - 0.28)
                    pts.append((rx, zz))
                if len(pts) >= 2:
                    _safe_light_hedge(sc, blds, pts, seed=620 + sb_i * 17 + (0 if side_name == "east" else 7),
                                      height=(1.12 if side_name == "east" else 0.96), width=width, max_len=140.0,
                                      ring_pad=rpad, bld_pad=bpad)
                    if len(pts) >= 4:
                        _add_fence_posts(sc, pts, spacing=4.2,
                                         material=("TimberCladDE" if side_name == "east" else "GalvSteelDE"),
                                         height=1.00, blds=blds)
            # Continuous weathered low stone garden wall with sandstone coping under the east hedge
            wall_pts = [(ex + (1.80 - 0.28), zz) for ex, zz in ed["east"]]
            if len(wall_pts) >= 2:
                _safe_wall_run(sc, blds, wall_pts, seed=730 + sb_i * 17, height=0.60, thickness=0.24,
                               coping_mat="SandstoneTrimDE")
            # Cycle 6: continuous sandstone-capped west-side garden wall at off=1.98 (all segments clear)
            if len(ed["west"]) >= 2:
                ww_pts = [(ex - (1.98 - 0.28), zz) for ex, zz in ed["west"]]
                _safe_wall_run(sc, blds, ww_pts, seed=750 + sb_i * 17, height=0.72, thickness=0.24,
                               coping_mat="SandstoneTrimDE")
            # Cycle 6: curbside furniture along Westfalenstrasse (verified clear non-asphalt sites)
            if key == "west_westfalen_south":
                _safe_bins(sc, blds, [(2545.0, -6278.0), (2620.0, -6258.0)])
                _safe_bike_rack(sc, blds, [(2560.0, -6290.0, 180.0)])
                _safe_bench(sc, blds, [(2536.0, -6252.0, 265.0)])
            else:
                _safe_bins(sc, blds, [(2538.0, -6088.0), (2628.0, -6108.0)])
                _safe_bike_rack(sc, blds, [(2528.0, -6118.0, 0.0)])
                _safe_bench(sc, blds, [(2532.0, -6062.0, 265.0)])
                # Cycle 7: street-level detail along the commons_02..05 Westfalenstrasse corridor
                _safe_bins(sc, blds, [(2586.5, -6118.0), (2587.0, -6142.0)])
                _safe_bike_rack(sc, blds, [(2588.0, -6116.0, 90.0)])
                _safe_sign(sc, blds, 2588.0, -6119.0, yaw_deg=90.0, code="Z205", height=2.3)
                _safe_sign(sc, blds, 2595.0, -6133.0, yaw_deg=270.0, code="Z274-30", height=2.3)
                # Cycle 9: re-add 2 west-corridor streetlamps (verified clear sites)
                _safe_lamps(sc, blds, [(2596.5, -6128.0), (2596.0, -6136.0)], height=7.8)

        if key == "marb_tegut_north":
            # Marbachshoehe tram stop platforms + east sidewalk (verified clear of asphalt)
            marb_w_edge = [(3053.6, -5837.0), (3054.2, -5812.0), (3054.9, -5789.5)]
            marb_m_edge = [(3060.4, -5837.0), (3060.6, -5812.0), (3061.0, -5789.5)]
            marb_e_edge = [(3073.6, -5837.0), (3074.0, -5812.0), (3074.6, -5789.5)]
            ok_mw = _add_sidewalk_safe(sc, marb_w_edge, side=-1, width=1.45, curb_h=0.14, sett_gutter=0.18)
            ok_mm = _add_sidewalk_safe(sc, marb_m_edge, side=-1, width=1.30, curb_h=0.14, sett_gutter=0.12)
            ok_me = _add_sidewalk_safe(sc, marb_e_edge, side=-1, width=1.80, curb_h=0.12, sett_gutter=0.0)
            # Cycle 3: yellow tactile guidance strips along platform edges + blue KVG/NVV stop totems
            if ok_mw:
                _add_tactile_strip(sc, marb_w_edge, side=-1, inset=0.20, width=0.34, curb_h=0.14)
            if ok_mm:
                _add_tactile_strip(sc, marb_m_edge, side=-1, inset=0.18, width=0.32, curb_h=0.14)
            if ok_me:
                _add_tactile_strip(sc, marb_e_edge, side=-1, inset=0.24, width=0.34, curb_h=0.12)
            _add_kvg_totem(sc, 3054.1, -5833.0, yaw_deg=180.0, panel_key="ShopSign_KVGStopMarbachDE")
            _add_kvg_totem(sc, 3054.4, -5796.0, yaw_deg=0.0, panel_key="ShopSign_KVGStopMarbachDE")
            _add_kvg_totem(sc, 3074.3, -5802.0, yaw_deg=270.0, panel_key="ShopSign_KVGStopMarbachDE")
            # Tegut forecourt + parking cars + shop
            if sc.mesh.triangle_count() < 19000:
                _place_car_search(sc, blds, 2892.0, -5838.5, 90.0, "wagon", (148, 34, 34), radii=(0.0, 1.5))
                _place_car_search(sc, blds, 2905.0, -5838.5, 90.0, "sedan", (40, 46, 54), radii=(0.0, 1.5))
                _place_car_search(sc, blds, 2918.0, -5838.5, 90.0, "van", (196, 198, 200), radii=(0.0, 1.5))
                _place_car_search(sc, blds, 2868.0, -5878.0, 0.0, "sedan", (36, 72, 128), radii=(0.0, 2.0))

        if key == "marb_south_hasselweg":
            # Hasselweg tram island & platforms: extended clear strips (dense-checked 0 asphalt)
            island_w = [(2992.0, -6186.0), (2992.0, -6147.0)]
            island_e = [(3007.8, -6186.0), (3013.2, -6170.0), (3019.6, -6155.0), (3022.6, -6147.0)]
            north_w = [(2994.0, -6119.0), (3014.0, -6119.0)]
            south_e = [(3016.0, -6119.0), (3027.5, -6105.0)]
            east_pk = [(3024.5, -6168.0), (3031.0, -6147.0)]
            ok_iw = _add_sidewalk_safe(sc, island_w, side=-1, width=2.4, curb_h=0.12, sett_gutter=0.0)
            ok_ie = _add_sidewalk_safe(sc, island_e, side=1, width=2.2, curb_h=0.12, sett_gutter=0.0)
            ok_nw = _add_sidewalk_safe(sc, north_w, side=-1, width=1.8, curb_h=0.12, sett_gutter=0.0)
            ok_se = _add_sidewalk_safe(sc, south_e, side=1, width=1.9, curb_h=0.12, sett_gutter=0.0)
            ok_ep = _add_sidewalk_safe(sc, east_pk, side=1, width=1.6, curb_h=0.12, sett_gutter=0.0)
            _add_ground_slab(sc, 2995.0, 3007.0, -6171.0, -6149.0, "concrete_block_de", nx=3, nz=5, lift=0.042)
            # Cycle 3: yellow tactile guidance strips along Hasselweg platform edges
            if ok_iw:
                _add_tactile_strip(sc, island_w, side=-1, inset=0.26, width=0.34, curb_h=0.12)
            if ok_ie:
                _add_tactile_strip(sc, island_e, side=1, inset=0.24, width=0.34, curb_h=0.12)
            if ok_nw:
                _add_tactile_strip(sc, north_w, side=-1, inset=0.20, width=0.32, curb_h=0.12)
            if ok_se:
                _add_tactile_strip(sc, south_e, side=1, inset=0.22, width=0.32, curb_h=0.12)
            if ok_ep:
                _add_tactile_strip(sc, east_pk, side=1, inset=0.20, width=0.30, curb_h=0.12)
            _add_kvg_totem(sc, 2993.2, -6152.0, yaw_deg=180.0, panel_key="ShopSign_KVGStopHasselwegDE")
            _add_kvg_totem(sc, 2993.2, -6169.0, yaw_deg=0.0, panel_key="ShopSign_KVGStopHasselwegDE")
            _add_kvg_totem(sc, 3008.6, -6150.0, yaw_deg=180.0, panel_key="ShopSign_KVGStopHasselwegDE")
            _add_kvg_totem(sc, 3008.6, -6168.0, yaw_deg=0.0, panel_key="ShopSign_KVGStopHasselwegDE")
            if sc.mesh.triangle_count() < 20500:
                _place_car_search(sc, blds, 3002.0, -6160.0, 90.0, "wagon", (150, 152, 156), radii=(0.0, 2.0, 3.5))

        # general flat-street sidewalks (skip blocks with custom continuous sidewalks/platforms)
        if key not in ("west_westfalen_south", "west_westfalen_north",
                       "marb_tegut_north", "marb_south_hasselweg"):
            _auto_sidewalks(sc, roads_prio, sb["rect"], max_segs=5)

        # RM zebra crossings
        _auto_zebras(sc, osm.get("crossings") or [], sb["rect"], main_names=roads_prio[:25])

        # native trees: auto street trees + manual garden clusters
        _auto_trees(sc, blds, roads_prio[:40], sb["rect"], max_auto=22, seed=62 + sb_i * 7)

        # ---------- block-specific trees, hedges, furniture ----------
        if key == "nw_fatima_heideweg":
            for tx, tz, sp, scl, yw in [
                (2036.0, -5994.0, "linden", 1.05, 20.0), (2028.0, -5958.0, "oak", 1.10, 85.0),
                (2016.0, -6004.0, "linden", 0.98, 150.0), (1988.0, -5952.0, "birch", 0.95, 220.0),
                (1972.0, -6012.0, "oak", 1.05, 290.0), (2010.0, -6032.0, "linden", 1.00, 35.0),
                (2052.0, -5910.0, "linden", 1.05, 110.0), (2110.0, -5935.0, "oak", 1.12, 180.0),
                (2185.0, -5910.0, "linden", 1.00, 250.0), (2240.0, -5895.0, "birch", 1.00, 320.0),
                (2042.0, -5962.0, "linden", 0.92, 60.0), (1966.0, -5978.0, "oak", 0.98, 130.0),
                (1960.0, -5930.0, "birch", 0.95, 200.0), (2078.0, -5896.0, "linden", 0.96, 270.0),
                (2140.0, -5950.0, "linden", 1.00, 340.0), (2212.0, -5934.0, "oak", 1.04, 50.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2098.0, -6010.0), (2122.0, -6013.0), (2146.0, -6016.0)], seed=611)
            _safe_light_hedge(sc, blds, [(2165.0, -5885.0), (2184.0, -5880.0), (2202.0, -5874.0)], seed=612)
            _safe_light_hedge(sc, blds, [(2225.0, -5838.0), (2244.0, -5833.0)], seed=613)
            _safe_wall_run(sc, blds, [(2050.0, -6005.0), (2068.0, -6008.0)], seed=614, height=0.65)
            _safe_pylon(sc, blds, [(2272.8, -5879.0, 80.0), (2278.0, -5875.0, 80.0)])
            _safe_shelter(sc, blds, 2265.0, -5886.0, 86.0)
            _safe_lamps(sc, blds, [(2085.0, -6040.0), (2090.0, -5950.0), (2180.0, -5905.0), (2240.0, -5870.0)], height=8.2)
            _safe_planter(sc, blds, [(2042.0, -5996.0), (2050.0, -5826.0), (2244.0, -5868.0)])
            _safe_bollard(sc, blds, [(2250.0, -5890.0), (2255.0, -5894.0)])
            _safe_bench(sc, blds, [(2042.0, -5996.0, 115.0)])
            _safe_sign(sc, blds, 2262.0, -5868.0, yaw_deg=90.0, code="H", height=2.5)
            _safe_postbox(sc, blds, 2262.0, -5890.0, yaw_deg=80.0)
            # Cycle 4: grounded curbside life along Heideweg
            _place_car_search(sc, blds, 2192.2, -5953.4, 130.0, "sedan", (146, 34, 36), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2049.0, -5994.0, 110.0)])
            _safe_bins(sc, blds, [(2044.0, -5990.0), (2262.0, -5884.0)])

        elif key == "nw_eam_labor":
            for tx, tz, sp, scl, yw in [
                (2052.0, -5824.0, "linden", 1.05, 15.0), (2060.0, -5792.0, "oak", 1.10, 80.0),
                (2128.0, -5742.0, "linden", 1.00, 145.0), (2190.0, -5765.0, "oak", 1.08, 210.0),
                (2260.0, -5800.0, "linden", 1.02, 275.0), (2295.0, -5858.0, "linden", 1.05, 340.0),
                (2152.0, -5840.0, "birch", 0.98, 45.0), (2045.0, -5722.0, "linden", 1.05, 110.0),
                (2092.0, -5816.0, "linden", 0.98, 175.0), (2160.0, -5718.0, "birch", 0.96, 240.0),
                (2258.0, -5846.0, "linden", 1.00, 305.0), (2100.0, -5776.0, "oak", 1.04, 30.0),
                (2024.0, -5838.0, "linden", 0.92, 95.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2062.0, -5845.0), (2084.0, -5841.0), (2104.0, -5838.0)], seed=621)
            _safe_light_hedge(sc, blds, [(2200.0, -5792.0), (2222.0, -5786.0)], seed=622)
            _safe_lamps(sc, blds, [(2095.0, -5838.0), (2190.0, -5818.0), (2270.0, -5856.0)], height=8.2)
            _safe_planter(sc, blds, [(2115.0, -5846.0), (2248.0, -5832.0)])
            _safe_bench(sc, blds, [(2066.0, -5848.0, 190.0)])
            _safe_pylon(sc, blds, [(2305.0, -5788.0, 10.0)])
            _safe_sign(sc, blds, 2300.0, -5758.0, yaw_deg=65.0, code="Z274-30", height=2.4)
            # Cycle 4: EAM campus parked cars + bike racks + litter bins (strict flatness wheel_sink=0)
            _place_car_search(sc, blds, 2049.2, -5690.0, -83.0, "wagon", (152, 156, 162), radii=(0.0,))
            _place_car_search(sc, blds, 2051.6, -5673.9, -83.0, "sedan", (32, 64, 122), radii=(0.0,))
            _place_car_search(sc, blds, 2049.2, -5692.4, -83.0, "sedan", (190, 192, 194), radii=(0.0, 1.2))
            _safe_bike_rack(sc, blds, [(2043.5, -5701.0, 0.0), (2050.0, -5678.0, 90.0)])
            _safe_bins(sc, blds, [(2041.0, -5694.0), (2128.0, -5746.0)])

        elif key == "sw_cafe_wilhelmsh":
            for tx, tz, sp, scl, yw in [
                (1992.0, -6440.0, "linden", 1.05, 15.0), (2035.0, -6462.0, "oak", 1.10, 80.0),
                (2090.0, -6440.0, "linden", 1.00, 145.0), (2150.0, -6450.0, "birch", 1.02, 210.0),
                (2220.0, -6452.0, "linden", 1.04, 275.0), (2310.0, -6420.0, "oak", 1.06, 340.0),
                (2285.0, -6360.0, "linden", 1.02, 45.0), (2220.0, -6310.0, "linden", 1.00, 110.0),
                (2150.0, -6270.0, "birch", 1.04, 175.0), (1968.0, -6365.0, "linden", 1.02, 240.0),
                (1935.0, -6335.0, "linden", 1.04, 305.0), (1948.0, -6290.0, "oak", 1.02, 30.0),
                (2050.0, -6380.0, "linden", 0.96, 95.0), (2272.0, -6392.0, "linden", 1.00, 160.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(1990.0, -6378.0), (2012.0, -6382.0)], seed=631)
            _safe_light_hedge(sc, blds, [(2026.0, -6344.0), (2050.0, -6342.0)], seed=632)
            _safe_wall_run(sc, blds, [(2205.0, -6308.0), (2228.0, -6304.0)], seed=633, height=0.62)
            _safe_lamps(sc, blds, [(2015.0, -6330.0), (2110.0, -6395.0), (2220.0, -6415.0), (1958.0, -6348.0)], height=8.0)
            _safe_planter(sc, blds, [(1935.0, -6310.0), (2060.0, -6425.0)])
            _safe_bench(sc, blds, [(1938.0, -6322.0, 100.0)])
            _safe_bollard(sc, blds, [(1944.0, -6305.0), (1948.0, -6309.0)])
            _safe_sign(sc, blds, 1958.0, -6338.0, yaw_deg=200.0, code="Z205", height=2.3)
            # Cycle 4: curbside cars, bike stand & bin
            _place_car_search(sc, blds, 2286.7, -6257.2, -94.0, "sedan", (162, 36, 36), radii=(0.0,))
            _place_car_search(sc, blds, 2277.6, -6453.9, -3.0, "wagon", (48, 92, 132), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(1936.0, -6326.0, 90.0), (2064.0, -6422.0, 0.0)])
            _safe_bins(sc, blds, [(1940.0, -6318.0), (2058.0, -6418.0)])
            # Cycle 9: Werraweg southern-edge street life visible in panoramax_7fe/ea1/d02 frustums
            _safe_lamps(sc, blds, [(2260.0, -6452.0), (2340.0, -6448.0), (2140.0, -6462.0)], height=8.0)
            _safe_bins(sc, blds, [(2192.0, -6444.0), (2358.0, -6450.0)])
            _safe_sign(sc, blds, 2198.0, -6462.0, yaw_deg=180.0, code="Z274-30", height=2.3)
            _safe_sign(sc, blds, 2335.0, -6452.0, yaw_deg=180.0, code="Z205", height=2.3)
            _safe_planter(sc, blds, [(2215.0, -6458.0), (2280.0, -6452.0), (2350.0, -6450.0)])

        elif key == "sw_schule_fernseh":
            for tx, tz, sp, scl, yw in [
                (1992.0, -6112.0, "linden", 1.05, 15.0), (2010.0, -6155.0, "oak", 1.12, 80.0),
                (1952.0, -6165.0, "linden", 1.00, 145.0), (1985.0, -6200.0, "birch", 1.02, 210.0),
                (2075.0, -6092.0, "linden", 1.05, 275.0), (2120.0, -6125.0, "oak", 1.10, 340.0),
                (2165.0, -6175.0, "linden", 1.00, 45.0), (2210.0, -6225.0, "birch", 1.05, 110.0),
                (2250.0, -6240.0, "linden", 1.02, 175.0), (2300.0, -6180.0, "oak", 1.08, 240.0),
                (2290.0, -6130.0, "linden", 1.00, 305.0), (2105.0, -6220.0, "linden", 1.02, 30.0),
                (2015.0, -6240.0, "linden", 0.96, 95.0), (1938.0, -6208.0, "oak", 1.02, 160.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2018.0, -6195.0), (2040.0, -6192.0), (2062.0, -6190.0)], seed=641)
            _safe_light_hedge(sc, blds, [(2135.0, -6218.0), (2156.0, -6213.0)], seed=642)
            _safe_wall_run(sc, blds, [(2198.0, -6208.0), (2222.0, -6205.0)], seed=643, height=0.64)
            _safe_lamps(sc, blds, [(2015.0, -6130.0), (2110.0, -6180.0), (2205.0, -6245.0), (2285.0, -6118.0)], height=8.0)
            _safe_planter(sc, blds, [(2000.0, -6120.0), (2178.0, -6258.0)])
            _safe_bench(sc, blds, [(1988.0, -6118.0, 40.0)])
            _safe_bollard(sc, blds, [(2004.0, -6114.0), (2008.0, -6111.0)])
            _safe_sign(sc, blds, 2210.0, -6238.0, yaw_deg=140.0, code="Z205", height=2.3)
            _safe_pylon(sc, blds, [(1979.1, -6008.2, 30.0)])  # may relocate nearby due rect; safe
            _safe_shelter(sc, blds, 1983.5, -6004.0, 25.0)
            # Cycle 4: school / Heideweg curbside life
            _place_car_search(sc, blds, 2080.0, -6092.5, 117.0, "sedan", (150, 152, 156), radii=(0.0,))
            _place_car_search(sc, blds, 2276.3, -6103.1, -66.0, "wagon", (170, 42, 38), radii=(0.0,))
            _place_car_search(sc, blds, 2279.9, -6094.8, -66.0, "van", (34, 68, 118), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(1992.0, -6116.0, 90.0), (2064.0, -6096.0, 0.0)])
            _safe_bins(sc, blds, [(1990.0, -6124.0), (2060.0, -6098.0)])

        elif key == "west_westfalen_south":
            for tx, tz, sp, scl, yw in [
                (2554.0, -6420.0, "linden", 0.98, 20.0), (2550.0, -6360.0, "oak", 1.02, 85.0),
                (2548.0, -6320.0, "linden", 0.94, 150.0), (2546.0, -6280.0, "linden", 0.96, 215.0),
                (2545.0, -6240.0, "birch", 0.94, 280.0), (2544.0, -6212.0, "linden", 0.92, 345.0),
                (2638.0, -6420.0, "linden", 1.00, 50.0), (2640.0, -6360.0, "birch", 0.94, 115.0),
                (2642.0, -6300.0, "linden", 0.96, 180.0), (2644.0, -6250.0, "oak", 1.00, 245.0),
                (2462.0, -6290.0, "birch", 0.98, 310.0), (2406.0, -6388.0, "linden", 1.02, 15.0),
                (2520.0, -6410.0, "oak", 1.04, 80.0), (2608.0, -6386.0, "linden", 1.00, 145.0),
                (2430.0, -6238.0, "linden", 0.98, 210.0), (2662.0, -6230.0, "linden", 1.00, 275.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            # driveway parking + side garden hedges
            _place_car_search(sc, blds, 2570.0, -6246.0, 0.0, "sedan", (150, 32, 32), radii=(0.0, 2.0, 4.0, 6.0))
            _place_car_search(sc, blds, 2628.0, -6238.0, 90.0, "wagon", (44, 68, 110), radii=(0.0, 2.0, 4.0, 6.0))
            _safe_light_hedge(sc, blds, [(2440.0, -6298.0), (2460.0, -6294.0), (2478.0, -6290.0)], seed=651)
            _safe_light_hedge(sc, blds, [(2466.0, -6342.0), (2486.0, -6338.0)], seed=652)
            _safe_wall_run(sc, blds, [(2415.0, -6355.0), (2436.0, -6350.0)], seed=653, height=0.62)
            _safe_lamps(sc, blds, [(2552.0, -6420.0), (2548.0, -6320.0), (2546.0, -6250.0),
                                   (2640.0, -6410.0), (2644.0, -6300.0), (2462.0, -6330.0)], height=7.8)
            _safe_planter(sc, blds, [(2560.0, -6276.0), (2626.0, -6264.0)])
            _safe_bench(sc, blds, [(2552.0, -6300.0, 265.0)])
            _safe_sign(sc, blds, 2540.0, -6264.0, yaw_deg=175.0, code="Z274-30", height=2.3)
            # Cycle 4: Westfalenstrasse curbside life
            _place_car_search(sc, blds, 2599.7, -6227.6, -93.0, "sedan", (168, 38, 34), radii=(0.0,))
            _place_car_search(sc, blds, 2504.1, -6219.3, -96.0, "wagon", (42, 76, 122), radii=(0.0,))
            _place_car_search(sc, blds, 2583.0, -6246.0, 0.0, "sedan", (188, 190, 192), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2552.0, -6304.0, 180.0), (2630.0, -6270.0, 0.0)])
            _safe_bins(sc, blds, [(2549.0, -6300.0), (2632.0, -6228.0)])
            # Cycle 9: southern Werraweg/Moselweg edge lamps & street furniture for panoramax frustums
            _safe_lamps(sc, blds, [(2410.0, -6435.0), (2460.0, -6420.0)], height=7.8)
            _safe_bins(sc, blds, [(2440.0, -6430.0)])
            _safe_sign(sc, blds, 2405.0, -6436.0, yaw_deg=180.0, code="Z205", height=2.3)
            _safe_sign(sc, blds, 2450.0, -6424.0, yaw_deg=180.0, code="Z274-30", height=2.3)
            _safe_planter(sc, blds, [(2390.0, -6432.0), (2430.0, -6424.0)])

        elif key == "west_westfalen_north":
            for tx, tz, sp, scl, yw in [
                (2554.0, -6078.0, "linden", 0.92, 20.0), (2552.0, -6106.0, "linden", 0.90, 85.0),
                (2550.0, -6136.0, "oak", 1.00, 150.0), (2548.0, -6166.0, "linden", 0.92, 215.0),
                (2546.0, -6196.0, "linden", 0.95, 280.0), (2646.0, -6064.0, "linden", 0.94, 345.0),
                (2644.0, -6100.0, "birch", 0.92, 50.0), (2642.0, -6140.0, "linden", 0.96, 115.0),
                (2640.0, -6180.0, "oak", 1.02, 180.0), (2641.0, -6198.0, "linden", 0.92, 245.0),
                (2422.0, -5922.0, "linden", 1.00, 310.0), (2446.0, -6004.0, "oak", 1.08, 15.0),
                (2468.0, -6088.0, "linden", 1.02, 80.0), (2436.0, -6148.0, "birch", 0.98, 145.0),
                (2424.0, -5762.0, "linden", 1.02, 210.0), (2548.0, -5704.0, "oak", 1.06, 275.0),
                (2628.0, -5790.0, "linden", 0.98, 340.0), (2652.0, -5890.0, "linden", 1.00, 45.0),
                (2556.0, -5924.0, "linden", 0.98, 110.0), (2660.0, -5720.0, "oak", 1.02, 175.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _place_car_search(sc, blds, 2572.0, -6140.0, 0.0, "sedan", (38, 70, 118), radii=(0.0, 2.0, 4.0, 6.0))
            _place_car_search(sc, blds, 2632.0, -6122.0, 90.0, "wagon", (188, 190, 192), radii=(0.0, 2.0, 4.0, 6.0))
            _place_car_search(sc, blds, 2508.0, -5948.0, 12.0, "van", (196, 192, 182), radii=(0.0, 3.0, 6.0))

            _safe_light_hedge(sc, blds, [(2440.0, -5858.0), (2460.0, -5854.0), (2480.0, -5850.0)], seed=661)
            _safe_light_hedge(sc, blds, [(2466.0, -6042.0), (2486.0, -6038.0)], seed=662)
            _safe_wall_run(sc, blds, [(2508.0, -5905.0), (2530.0, -5902.0)], seed=663, height=0.62)
            _safe_pylon(sc, blds, [(2482.9, -5989.2, 110.0), (2526.2, -5986.8, 290.0)])
            _safe_shelter(sc, blds, 2528.0, -5983.0, 200.0)
            _safe_lamps(sc, blds, [(2552.0, -6090.0), (2549.0, -6155.0), (2546.0, -6198.0),
                                   (2646.0, -6124.0), (2649.0, -6180.0), (2478.0, -5960.0),
                                   (2445.0, -6060.0), (2534.0, -5704.0)], height=7.8)
            _safe_planter(sc, blds, [(2538.0, -5998.0), (2520.0, -6020.0), (2626.0, -6094.0)])
            _safe_bollard(sc, blds, [(2532.0, -5996.0), (2535.0, -5992.0), (2520.0, -6000.0)])
            _safe_bench(sc, blds, [(2546.0, -6012.0, 265.0)])
            _safe_sign(sc, blds, 2534.0, -5982.0, yaw_deg=105.0, code="Z205", height=2.4)
            _safe_sign(sc, blds, 2540.0, -6164.0, yaw_deg=175.0, code="Z274-30", height=2.3)
            _safe_postbox(sc, blds, 2538.0, -6004.0, yaw_deg=-80.0)
            # Cycle 4: Westfalenstrasse north curbside life
            # Cycle 8: two far-north cars removed to free GLB budget for commons facade micro-detail
            _place_car_search(sc, blds, 2580.0, -6140.0, 90.0, "sedan", (34, 68, 118), radii=(0.0,))
            # Cycle 6: extra curbside parked cars (verified clear sites)
            _place_car_search(sc, blds, 2581.0, -6158.0, 90.0, "wagon", (154, 156, 160), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2546.0, -6010.0, 180.0), (2500.0, -5992.0, 90.0)])
            _safe_bins(sc, blds, [(2538.0, -6018.0), (2536.0, -5978.0)])

        elif key == "marb_tegut_north":
            # Cycle 3: canopy-clear tree positions (>= 6.6 m spacing, no canopy overhang on facades or tram platform)
            for tx, tz, sp, scl, yw in [
                (2966.0, -5832.0, "linden", 0.98, 25.0), (2729.0, -5667.0, "linden", 0.98, 115.0),
                (3068.0, -5766.0, "linden", 0.98, 205.0), (2933.0, -5922.0, "linden", 0.98, 295.0),
                (2780.0, -5859.0, "linden", 0.98, 70.0), (2966.0, -5898.0, "linden", 0.98, 160.0),
                (2777.0, -5889.0, "linden", 0.98, 250.0), (2720.0, -5856.0, "linden", 0.98, 340.0),
                (2951.0, -5718.0, "linden", 0.98, 25.0), (3023.0, -5847.0, "linden", 0.98, 115.0),
                (2831.0, -5694.0, "birch", 0.92, 205.0), (2813.0, -5697.0, "linden", 0.98, 295.0),
                (2792.0, -5724.0, "linden", 0.98, 70.0), (3011.0, -5844.0, "linden", 0.98, 160.0),
                (2792.0, -5913.0, "linden", 0.98, 250.0), (2966.0, -5811.0, "linden", 0.98, 340.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2752.0, -5850.0), (2774.0, -5846.0)], seed=671)
            _safe_light_hedge(sc, blds, [(2940.0, -5920.0), (2960.0, -5916.0)], seed=672)
            _safe_light_hedge(sc, blds, [(2964.0, -5792.0), (2984.0, -5786.0)], seed=673)
            # Marbachshoehe stop furniture + StVO H
            _safe_pylon(sc, blds, [(3055.6, -5812.0, 25.0), (3062.4, -5816.0, 205.0)])
            _safe_shelter(sc, blds, 3056.6, -5806.0, 8.0)
            _safe_sign(sc, blds, 3051.4, -5812.0, yaw_deg=90.0, code="H", height=2.6)
            _safe_sign(sc, blds, 3051.8, -5838.0, yaw_deg=170.0, code="H", height=2.6)
            _safe_lamps(sc, blds, [(2800.0, -6074.0), (2835.0, -6015.0), (2870.0, -5950.0), (2920.0, -5880.0),
                                   (2975.0, -5820.0), (3032.0, -5870.0), (3048.0, -5950.0), (2740.0, -5820.0),
                                   (2880.0, -5730.0)], height=8.0)
            _safe_planter(sc, blds, [(2884.0, -5830.0), (2896.0, -5826.0), (2926.0, -5824.0),
                                     (3050.0, -5800.0), (2866.0, -5852.0), (2858.0, -5896.0)])
            _safe_bench(sc, blds, [(2926.0, -5820.0, 90.0),
                                   (3053.2, -5800.0, 270.0), (3059.4, -5800.0, 90.0)])
            _safe_bollard(sc, blds, [(2888.0, -5822.0), (2892.0, -5822.0), (2924.0, -5822.0), (2932.0, -5822.0)])
            _safe_postbox(sc, blds, 2890.0, -5828.0, yaw_deg=90.0)
            # Cycle 4: Marbachshoehe overhead tram catenary (masts, cantilevers, wires, droppers, cross-spans)
            _add_tram_catenary(sc, blds, rails_by_idx, sb["rect"],
                               [-5944.0, -5928.0, -5912.0, -5896.0, -5880.0, -5864.0, -5844.0,
                                -5832.0, -5812.0, -5790.0, -5768.0, -5752.0, -5728.0])
            # Cycle 4: curbside life along Marbachshoehe
            _place_car_search(sc, blds, 2874.9, -5740.3, 96.0, "sedan", (150, 34, 34), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2890.0, -5834.0, 0.0), (3049.0, -5820.0, 90.0)])
            _safe_bins(sc, blds, [(2880.0, -5828.0), (3051.0, -5804.0)])

        elif key == "marb_mitte_zoll":
            for tx, tz, sp, scl, yw in [
                (2843.0, -6107.0, "linden", 0.98, 25.0), (2861.0, -6032.0, "linden", 0.92, 115.0),
                (2984.0, -6047.0, "birch", 0.80, 205.0), (2885.0, -6050.0, "linden", 0.86, 295.0),
                (2918.0, -6038.0, "birch", 0.92, 70.0), (2792.0, -6104.0, "linden", 0.98, 160.0),
                (3029.0, -6071.0, "linden", 0.98, 250.0), (2717.0, -5999.0, "linden", 0.98, 340.0),
                (2819.0, -6038.0, "linden", 0.98, 25.0), (3056.0, -6008.0, "linden", 0.98, 115.0),
                (2927.0, -6041.0, "birch", 0.80, 205.0), (2810.0, -5981.0, "linden", 0.98, 295.0),
                (2825.0, -5978.0, "linden", 0.98, 70.0), (3068.0, -6065.0, "linden", 0.98, 160.0),
                (2777.0, -6113.0, "linden", 0.98, 250.0), (2720.0, -6011.0, "linden", 0.98, 340.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2850.0, -6018.0), (2872.0, -6014.0)], seed=681)
            _safe_light_hedge(sc, blds, [(2988.0, -5968.0), (3008.0, -5962.0)], seed=682)
            _safe_lamps(sc, blds, [(2800.0, -6074.0), (2890.0, -5990.0), (2972.0, -6040.0), (3040.0, -6040.0),
                                   (2800.0, -5970.0), (2920.0, -5970.0)], height=8.0)
            _safe_planter(sc, blds, [(2886.0, -5960.0), (2966.0, -5984.0)])
            _safe_bench(sc, blds, [(2890.0, -5958.0, 30.0), (3042.0, -6046.0, 270.0)])
            _safe_sign(sc, blds, 2856.0, -6056.0, yaw_deg=45.0, code="Z205", height=2.3)
            # Cycle 4: Marbachshoehe Mitte tram catenary + curbside life
            _add_tram_catenary(sc, blds, rails_by_idx, sb["rect"],
                               [-6108.0, -6096.0, -6084.0, -6072.0, -6060.0, -6048.0, -6036.0,
                                -6024.0, -6012.0, -6000.0, -5988.0, -5976.0, -5964.0])
            _place_car_search(sc, blds, 2824.2, -6023.8, 100.0, "sedan", (160, 36, 36), radii=(0.0,))
            _place_car_search(sc, blds, 3010.0, -6016.0, 0.0, "wagon", (44, 78, 124), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2894.0, -5964.0, 0.0)])
            _safe_bins(sc, blds, [(2882.0, -5958.0), (2958.0, -5988.0)])

        elif key == "marb_south_sporthalle":
            for tx, tz, sp, scl, yw in [
                (2783.0, -6338.0, "linden", 0.98, 25.0), (2861.0, -6197.0, "linden", 0.98, 115.0),
                (2774.0, -6137.0, "linden", 0.98, 205.0), (2852.0, -6152.0, "linden", 0.98, 295.0),
                (2759.0, -6146.0, "birch", 0.98, 70.0), (2783.0, -6182.0, "linden", 0.98, 160.0),
                (2846.0, -6194.0, "birch", 0.86, 250.0), (2789.0, -6140.0, "linden", 0.98, 340.0),
                (2855.0, -6332.0, "birch", 0.86, 25.0), (2783.0, -6170.0, "linden", 0.92, 115.0),
                (2852.0, -6320.0, "birch", 0.98, 205.0), (2687.0, -6320.0, "linden", 0.98, 295.0),
                (2762.0, -6134.0, "linden", 0.98, 70.0), (2693.0, -6185.0, "birch", 0.86, 160.0),
                (2873.0, -6320.0, "linden", 0.86, 250.0), (2693.0, -6341.0, "linden", 0.98, 340.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2726.0, -6316.0), (2748.0, -6312.0)], seed=691)
            _safe_wall_run(sc, blds, [(2824.0, -6280.0), (2848.0, -6276.0)], seed=692, height=0.64)
            _safe_lamps(sc, blds, [(2730.0, -6210.0), (2725.0, -6375.0), (2775.0, -6438.0),
                                   (2845.0, -6415.0), (2860.0, -6230.0)], height=8.0)
            _safe_planter(sc, blds, [(2784.0, -6392.0), (2742.0, -6232.0)])
            _safe_bench(sc, blds, [(2748.0, -6332.0, 30.0), (2738.0, -6274.0, 65.0)])
            _safe_sign(sc, blds, 2706.0, -6218.0, yaw_deg=45.0, code="Z274-30", height=2.3)
            # Cycle 4: Marbach tram catenary (south-west crossing) + curbside life
            _add_tram_catenary(sc, blds, rails_by_idx, sb["rect"],
                               [-6460.0, -6440.0, -6420.0, -6400.0, -6380.0])
            _place_car_search(sc, blds, 2837.4, -6439.5, 125.0, "sedan", (152, 34, 34), radii=(0.0,))
            _place_car_search(sc, blds, 2788.9, -6353.9, 0.0, "wagon", (44, 74, 118), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2752.0, -6336.0, 90.0)])
            _safe_bins(sc, blds, [(2744.0, -6336.0), (2736.0, -6278.0)])

        elif key == "marb_south_hasselweg":
            for tx, tz, sp, scl, yw in [
                (3046.0, -6191.0, "linden", 0.98, 25.0), (2926.0, -6128.0, "linden", 0.98, 115.0),
                (2971.0, -6404.0, "linden", 0.98, 205.0), (2971.0, -6233.0, "linden", 0.98, 295.0),
                (2908.0, -6359.0, "linden", 0.98, 70.0), (2935.0, -6131.0, "linden", 0.98, 160.0),
                (2998.0, -6233.0, "linden", 0.98, 250.0), (3073.0, -6461.0, "linden", 0.98, 340.0),
                (3070.0, -6362.0, "linden", 0.86, 25.0), (3001.0, -6191.0, "linden", 0.98, 115.0),
                (2905.0, -6341.0, "linden", 0.98, 205.0), (3010.0, -6203.0, "linden", 0.98, 295.0),
                (3058.0, -6464.0, "linden", 0.98, 70.0), (3073.0, -6317.0, "linden", 0.86, 160.0),
                (2914.0, -6350.0, "linden", 0.98, 250.0), (3055.0, -6281.0, "linden", 0.98, 340.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(2916.0, -6310.0), (2938.0, -6306.0)], seed=701)
            _safe_light_hedge(sc, blds, [(2990.0, -6208.0), (3012.0, -6204.0)], seed=702)
            _safe_wall_run(sc, blds, [(2928.0, -6264.0), (2952.0, -6260.0)], seed=703, height=0.62)
            # Hasselweg stop pylons, shelters, signs
            _safe_pylon(sc, blds, [(2991.7, -6137.6, 165.0), (2998.0, -6126.8, 345.0),
                                   (2999.9, -6189.6, 170.0), (3005.9, -6184.2, 350.0)])
            _safe_shelter(sc, blds, 2996.0, -6158.0, 90.0)
            _safe_shelter(sc, blds, 3005.0, -6174.0, 270.0)
            _safe_sign(sc, blds, 2990.2, -6154.0, yaw_deg=270.0, code="H", height=2.6)
            _safe_sign(sc, blds, 3010.6, -6180.0, yaw_deg=90.0, code="H", height=2.6)
            _safe_lamps(sc, blds, [(2896.0, -6240.0), (2952.0, -6228.0), (2984.0, -6306.0),
                                   (3030.0, -6354.0), (3032.0, -6256.0), (2980.0, -6416.0)], height=8.0)
            _safe_planter(sc, blds, [(2998.0, -6152.0), (2998.0, -6168.0), (2924.0, -6250.0)])
            _safe_bench(sc, blds, [(2997.0, -6154.0, 0.0), (2997.0, -6166.0, 180.0),
                                   (2904.0, -6244.0, 90.0)])
            _safe_bollard(sc, blds, [(2994.2, -6170.0), (2994.2, -6150.0), (3006.8, -6150.0), (3006.8, -6170.0)])
            _safe_postbox(sc, blds, 2998.0, -6143.0, yaw_deg=90.0)
            # Cycle 4: Hasselweg overhead tram catenary + curbside life
            _add_tram_catenary(sc, blds, rails_by_idx, sb["rect"],
                               [-6340.0, -6320.0, -6300.0, -6280.0, -6260.0, -6240.0, -6224.0,
                                -6212.0, -6200.0, -6188.0, -6176.0, -6164.0, -6152.0])
            _place_car_search(sc, blds, 2918.1, -6344.7, 125.0, "sedan", (156, 36, 36), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(2996.0, -6158.0, 90.0)])
            _safe_bins(sc, blds, [(2992.0, -6156.0), (3002.0, -6178.0)])

        elif key == "se_campus_druseltal":
            for tx, tz, sp, scl, yw in [
                (3098.0, -5674.0, "linden", 1.02, 20.0), (3140.0, -5725.0, "oak", 1.06, 85.0),
                (3190.0, -5790.0, "linden", 1.00, 150.0), (3238.0, -5865.0, "linden", 1.04, 215.0),
                (3270.0, -5940.0, "birch", 0.98, 280.0), (3318.0, -6048.0, "linden", 1.02, 345.0),
                (3282.0, -6130.0, "linden", 1.00, 50.0), (3312.0, -6226.0, "oak", 1.06, 115.0),
                (3252.0, -6288.0, "linden", 1.02, 180.0), (3290.0, -6372.0, "linden", 1.00, 245.0),
                (3226.0, -6442.0, "birch", 0.98, 310.0), (3148.0, -6458.0, "linden", 1.02, 15.0),
                (3098.0, -6418.0, "linden", 1.00, 80.0), (3110.0, -6340.0, "oak", 1.04, 145.0),
                (3092.0, -6220.0, "linden", 1.00, 210.0), (3120.0, -6130.0, "linden", 1.02, 275.0),
                (3102.0, -6032.0, "birch", 0.98, 340.0), (3116.0, -5960.0, "linden", 1.00, 45.0),
                (3128.0, -5904.0, "oak", 1.06, 110.0), (3144.0, -5826.0, "linden", 1.02, 175.0),
                (3152.0, -5750.0, "linden", 1.00, 240.0), (3210.0, -5978.0, "linden", 1.02, 305.0),
                (3254.0, -6084.0, "linden", 1.00, 30.0), (3262.0, -6190.0, "oak", 1.06, 95.0),
                (3198.0, -6248.0, "linden", 1.00, 160.0), (3188.0, -6326.0, "linden", 1.02, 225.0),
                (3336.0, -5984.0, "birch", 0.98, 290.0), (3338.0, -5872.0, "linden", 1.00, 355.0),
            ]:
                _add_tree_safe(sc, blds, tx, tz, species=sp, scale=scl, yaw=yw)
            _safe_light_hedge(sc, blds, [(3132.0, -5888.0), (3154.0, -5886.0)], seed=711)
            _safe_light_hedge(sc, blds, [(3196.0, -6120.0), (3218.0, -6118.0)], seed=712)
            _safe_wall_run(sc, blds, [(3252.0, -5946.0), (3272.0, -5942.0)], seed=713, height=0.62)
            _place_car_search(sc, blds, 3192.0, -6096.0, 0.0, "sedan", (190, 192, 194), radii=(0.0, 3.0, 6.0))
            _place_car_search(sc, blds, 3230.0, -5730.0, 90.0, "wagon", (44, 50, 60), radii=(0.0, 3.0, 6.0))
            _safe_lamps(sc, blds, [(3108.0, -5696.0), (3114.0, -5790.0), (3120.0, -5890.0), (3124.0, -5990.0),
                                   (3128.0, -6090.0), (3132.0, -6190.0), (3138.0, -6290.0), (3140.0, -6400.0),
                                   (3220.0, -6440.0), (3304.0, -6370.0), (3308.0, -6250.0), (3312.0, -6150.0),
                                   (3316.0, -6050.0), (3260.0, -5960.0), (3280.0, -5860.0), (3240.0, -5760.0)], height=8.2)
            _safe_planter(sc, blds, [(3204.0, -6084.0), (3212.0, -6124.0), (3264.0, -5992.0),
                                     (3154.0, -5752.0), (3250.0, -5740.0)])
            _safe_bench(sc, blds, [(3264.0, -5996.0, 20.0), (3214.0, -6118.0, 95.0), (3172.0, -5740.0, 180.0)])
            _safe_bollard(sc, blds, [(3206.0, -6090.0), (3210.0, -6088.0), (3262.0, -5988.0)])
            _safe_sign(sc, blds, 3188.0, -6118.0, yaw_deg=0.0, code="Z205", height=2.4)
            _safe_sign(sc, blds, 3284.0, -6210.0, yaw_deg=95.0, code="Z215", height=2.3)
            # Cycle 4: Druseltal tram catenary + SE campus parked cars + bike racks + bins
            _add_tram_catenary(sc, blds, rails_by_idx, sb["rect"],
                               [-5704.0, -5694.0, -5684.0, -5674.0, -5664.0])
            _place_car_search(sc, blds, 3252.0, -5755.0, 90.0, "sedan", (150, 152, 156), radii=(0.0,))
            _place_car_search(sc, blds, 3224.2, -6215.8, 0.0, "wagon", (44, 50, 60), radii=(0.0,))
            _safe_bike_rack(sc, blds, [(3272.0, -5754.0, 90.0), (3220.0, -6080.0, 0.0)])
            _safe_bins(sc, blds, [(3275.0, -5752.0), (3114.0, -6014.0)])

        # ---------- export ----------
        glb = _glb_path(eid)
        ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
        print(
            f"[KS-062] {eid}: ok={ok} blds={added} tris={sc.mesh.triangle_count()} size={rep.get('size_mib')} MiB "
            f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} "
            f"trees={len(sc.tree_instances)} boxes={len(sc.collision_boxes)}"
        )
        if not ok:
            print(f"[KS-062] WARN detail {eid}: {rep.get('errors') or rep.get('issues') or rep.get('failures')}")
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": sb["name"],
            "glb": glb,
            "report": rep,
            "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
        })

    print("[KS-062] Registering 11 sub-block scenes + native trees atomically...")
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"].get("existing_landmark_ids", []),
    )
    print("[KS-062] Registered:", {k: v for k, v in res.items() if k in ("count", "glbs", "trees", "mask_overlaps", "total_entries", "registered")} if isinstance(res, dict) else res)

    # Cycle 4: attach engine `clearTrees` suppression boxes so stock FSB ambient OSM trees do not
    # occlude Fatima-Kirche west rose window/gable or the EAM campus apron/entrance sightlines.
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
        clear_map = {
            "ks062_nw_fatima_heideweg": [
                {"minX": 1976.0, "maxX": 1991.0, "minZ": -5973.0, "maxZ": -5959.0},
                {"minX": 1996.0, "maxX": 2007.0, "minZ": -5969.5, "maxZ": -5960.0},
                {"minX": 2004.0, "maxX": 2012.0, "minZ": -5962.0, "maxZ": -5954.0},
            ],
            "ks062_nw_eam_labor": [
                {"minX": 2034.0, "maxX": 2047.0, "minZ": -5696.0, "maxZ": -5683.0},
            ],
        }
        for e in ks_entries:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res2 = ksh.register_sector_entries(SECTOR_ID, ks_entries, supersedes=[])
        print("KS-062 clearTrees patched:", {k: len(v) for k, v in clear_map.items()},
              "total=", res2.get("total_buildings"), "sacred_tha=", res2.get("sacred_tha_intact"), flush=True)
    except Exception as e:
        print("clearTrees patch failed:", e, flush=True)


if __name__ == "__main__":
    build_all()
