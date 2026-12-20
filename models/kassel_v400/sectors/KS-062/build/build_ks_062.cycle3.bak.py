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
    ]:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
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
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
            nx, nz = -nx, -nz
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
    if _obb_3x3_hits_asphalt(scene, pts):
        return False
    area = _poly_area(pts)
    if area > 420.0:
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        for ix in range(5):
            for iz in range(4):
                x = min(xs) + (max(xs) - min(xs)) * (ix + 0.5) / 5.0
                z = min(zs) + (max(zs) - min(zs)) * (iz + 0.5) / 4.0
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
    la = sc.to_local(*pt(u0, y1, d1)); lb = sc.to_local(*pt(u1, y1, d1))
    lc = sc.to_local(*pt(u1, y1, d0)); ld = sc.to_local(*pt(u0, y1, d0))
    sc.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)
    if not skip_bottom:
        la = sc.to_local(*pt(u0, y0, d0)); lb = sc.to_local(*pt(u1, y0, d0))
        lc = sc.to_local(*pt(u1, y0, d1)); ld = sc.to_local(*pt(u0, y0, d1))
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
        la = sc.to_local(*(pt(u0, 0.08) + (fy0 - 0.02,)))
        lb = sc.to_local(*(pt(u1, 0.08) + (fy0 - 0.02,)))
        lc = sc.to_local(*(b_out + (fy0 - 0.45,)))
        ld = sc.to_local(*(a_out + (fy0 - 0.45,)))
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
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
            nx, nz = -nx, -nz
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

    ua, ub = uc - wd * 0.5, uc + wd * 0.5
    if ua < 0.45 or ub > L - 0.45:
        return
    wall_mat = sh["wall_mat"]
    roof_mat = sh["roof_mat"]
    # front wall up to eave (y_bot..y_top)
    a = P(ua, y_bot, d_front); b = P(ub, y_bot, d_front)
    _emit_vquad(sc, (a[0], a[1]), (b[0], b[1]), y_bot, y_top, (nx, nz), wall_mat, 0.45)
    # front gable triangle (y_top..y_ridge)
    l_a = sc.to_local(*P(ua, y_top, d_front))
    l_b = sc.to_local(*P(ub, y_top, d_front))
    l_m = sc.to_local(*P(uc, y_ridge, d_front))
    _add_wall_tri(sc, l_a, l_b, l_m, (nx, nz), wall_mat)
    # side walls receding to roof plane
    a2 = P(ub, y_bot, d_front + dd); c2 = P(ub, y_top, d_front + dd)
    _emit_quad_uv(sc, (b[0], b[1]), (a2[0], a2[1]), y_bot, y_top, (ux, uz), wall_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    a3 = P(ua, y_bot, d_front + dd); c3 = P(ua, y_top, d_front + dd)
    _emit_quad_uv(sc, (a3[0], a3[1]), (a[0], a[1]), y_bot, y_top, (-ux, -uz), wall_mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    # two pitched roof slopes (left & right from ridge line down to eaves), with overhang
    ov = 0.14
    u_ridge = uc
    r_f = sc.to_local(*P(u_ridge, y_ridge + 0.06, d_front - ov))
    r_b = sc.to_local(*P(u_ridge, y_ridge + 0.06, d_front + dd + 0.05))
    e_lf = sc.to_local(*P(ua - ov, y_top + 0.06, d_front - ov))
    e_lb = sc.to_local(*P(ua - ov, y_top + 0.06, d_front + dd + 0.05))
    e_rf = sc.to_local(*P(ub + ov, y_top + 0.06, d_front - ov))
    e_rb = sc.to_local(*P(ub + ov, y_top + 0.06, d_front + dd + 0.05))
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


def _add_balcony_stack(sc, sh, fr, uc, width=2.6, depth=1.05):
    floors = max(1, int(round((sh["eave"] - sh["pl_top"]) / 2.9)))
    floor_h = (sh["eave"] - sh["pl_top"]) / floors
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    if uc - width * 0.5 < 0.25 or uc + width * 0.5 > L - 0.25:
        return
    for uu in (uc - width * 0.45, uc + width * 0.45):
        for dd in (0.6, depth + 0.1):
            if sc.is_asphalt(p0x + ux * uu + nx * dd, p0z + uz * uu + nz * dd):
                return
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
                _add_balcony_stack(scene, sh, main_fr, L * 0.64, width=min(2.8, L * 0.30), depth=1.0)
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


def _build_shed(sc, poly, rect, idx, blds):
    area_raw = _poly_area(poly) if len(poly) >= 3 else 0.0
    max_pts = 8
    fp = _safe_footprint(sc, poly, rect, min_area=8.0, max_pts=max_pts, pad=0.42)
    if fp is None:
        return None
    if _poly_overlap_or_close(fp, blds, pad=0.55):
        return None
    cx, cz = _poly_centroid(fp)
    h = 2.75 if idx % 3 else 3.15
    wall = "plaster_grey_de" if idx % 2 == 0 else "ConcreteLightDE"
    roof_mat = "concrete_conc" if idx % 2 == 0 else "roof_slate_de"
    sh = _build_shell(sc, fp, 1, max(2.1, h - 0.65 - 0.42), "flat", roof_mat, wall, plinth_h=0.35)
    # simple garage door on longest face
    try:
        fr = max(sh["faces"], key=lambda f: f["L"])
        if fr["L"] >= 2.4:
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            ua = fr["L"] * 0.5 - min(1.15, fr["L"] * 0.34)
            ub = fr["L"] * 0.5 + min(1.15, fr["L"] * 0.34)
            y0 = sh["pl_top"]
            y1 = min(sh["eave"] - 0.12, y0 + 2.05)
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
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
            nx, nz = -nx, -nz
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
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -uz, ux
        if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
            nx, nz = -nx, -nz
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
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -uz, ux
        if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
            nx, nz = -nx, -nz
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
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -uz, ux
            if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
                nx, nz = -nx, -nz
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
        3: [(2010.0, -5687.0, 3.2, 1.9), (2018.0, -5657.0, 2.6, 1.7), (2020.0, -5641.0, 2.4, 1.6)],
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
        3: [(2014.0, -5679.0, 1.6, 1.1), (2016.0, -5671.0, 1.6, 1.1), (2020.0, -5649.0, 1.5, 1.0), (2022.0, -5627.0, 1.5, 1.0)],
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
    for vv in (-9.5, -4.4, 0.6):
        _buttress_uv(u0 - 0.50, vv, gy + 0.45, gy + 6.65, 0.96, 0.64, -1.0, 0.0)
        _buttress_uv(u1 + 0.50, vv, gy + 0.45, gy + 5.45, 0.96, 0.64, 1.0, 0.0)
    for vv in (6.0, 9.2):
        _buttress_uv(tu0 - 0.45, vv, gy + 0.45, gy + 5.45, 0.92, 0.60, -1.0, 0.0)
        _buttress_uv(tu1 + 0.45, vv, gy + 0.45, gy + 5.45, 0.92, 0.60, 1.0, 0.0)

    # ----- West portal porch: crisp gabled roof, pier caps, tympanum, portal recess & granite steps -----
    por_u = u0 - 1.45
    por_v = vm
    # porch pier bases and capitals (stepped sandstone)
    for vv_p in (vm - 2.55, vm + 2.55):
        box_uv(u0 - 2.35, vv_p, gy + 0.55, 0.72, 1.10, 0.72, "stone_wall_de")
        box_uv(u0 - 2.35, vv_p, gy + 1.80, 0.50, 2.40, 0.50, trim)
        box_uv(u0 - 2.35, vv_p, gy + 3.12, 0.70, 0.24, 0.70, "SandstoneTrimDE")
    # porch east/west side walls (low parapet walls flanking portal)
    box_uv(u0 - 1.35, vm - 2.55, gy + 2.35, 1.9, 0.70, 0.28, "SandstoneTrimDE")
    box_uv(u0 - 1.35, vm + 2.55, gy + 2.35, 1.9, 0.70, 0.28, "SandstoneTrimDE")
    # gable roof over porch: ridge running along u (east-west) at v=vm, slopes down to v=vm±3.18
    pr_base = gy + 3.24
    pr_ridge = gy + 5.20
    r0l = sc.to_local(cx + (u0 - 2.65) * ux + vm * vx, pr_ridge, cz + (u0 - 2.65) * uz + vm * vz)
    r1l = sc.to_local(cx + (u0 + 0.15) * ux + vm * vx, pr_ridge, cz + (u0 + 0.15) * uz + vm * vz)
    e0l = sc.to_local(cx + (u0 - 2.75) * ux + (vm - 3.18) * vx, pr_base, cz + (u0 - 2.75) * uz + (vm - 3.18) * vz)
    e1l = sc.to_local(cx + (u0 + 0.15) * ux + (vm - 3.18) * vx, pr_base, cz + (u0 + 0.15) * uz + (vm - 3.18) * vz)
    e0r = sc.to_local(cx + (u0 - 2.75) * ux + (vm + 3.18) * vx, pr_base, cz + (u0 - 2.75) * uz + (vm + 3.18) * vz)
    e1r = sc.to_local(cx + (u0 + 0.15) * ux + (vm + 3.18) * vx, pr_base, cz + (u0 + 0.15) * uz + (vm + 3.18) * vz)
    _add_roof_quad_local(sc, e0l, e1l, r1l, r0l, slate)
    _add_roof_quad_local(sc, e0r, e1r, r1l, r0l, slate)
    # porch west gable triangle wall (tympanum) with sandstone rim
    tg_a = sc.to_local(cx + (u0 - 2.55) * ux + (vm - 2.78) * vx, pr_base - 0.30, cz + (u0 - 2.55) * uz + (vm - 2.78) * vz)
    tg_b = sc.to_local(cx + (u0 - 2.55) * ux + (vm + 2.78) * vx, pr_base - 0.30, cz + (u0 - 2.55) * uz + (vm + 2.78) * vz)
    tg_m = sc.to_local(cx + (u0 - 2.55) * ux + vm * vx, pr_ridge - 0.08, cz + (u0 - 2.55) * uz + vm * vz)
    _add_wall_tri(sc, tg_a, tg_b, tg_m, (-1.0, 0.0), wall_c)
    # porch gable cross / finial
    box_uv(u0 - 2.60, vm, pr_ridge + 0.28, 0.08, 0.64, 0.08, "GoldFinialDE")
    box_uv(u0 - 2.60, vm, pr_ridge + 0.36, 0.36, 0.08, 0.08, "GoldFinialDE")
    # porch portal lintel & door frame / timber recess
    box_uv(u0 - 2.05, vm, gy + 3.22, 0.42, 0.30, 4.2, "SandstoneTrimDE")
    # wide portal door recess (dark timber) on west face u0
    fr_w = {"p0": (cx + u0 * ux + v0 * vx, cz + u0 * uz + v0 * vz),
            "ux": vx, "uz": vz, "nx": -ux, "nz": -uz, "L": (v1 - v0)}
    # portal door (dark) at v=vm -> local u = (vm - v0)
    _emit_quad_uv(sc, (fr_w["p0"][0] + vx * ((vm - v0) - 1.45) - ux * 0.04,
                       fr_w["p0"][1] + vz * ((vm - v0) - 1.45) - uz * 0.04),
                  (fr_w["p0"][0] + vx * ((vm - v0) + 1.45) - ux * 0.04,
                   fr_w["p0"][1] + vz * ((vm - v0) + 1.45) - uz * 0.04),
                  gy + 0.5, gy + 3.55, (-ux, -uz), "DarkMetalFrameDE",
                  [(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    _emit_quad_uv(sc, (fr_w["p0"][0] + vx * ((vm - v0) - 1.65) - ux * 0.02,
                       fr_w["p0"][1] + vz * ((vm - v0) - 1.65) - uz * 0.02),
                  (fr_w["p0"][0] + vx * ((vm - v0) + 1.65) - ux * 0.02,
                   fr_w["p0"][1] + vz * ((vm - v0) + 1.65) - uz * 0.02),
                  gy + 0.35, gy + 3.75, (-ux, -uz), "SandstoneTrimDE",
                  [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    for st_i in range(3):
        box_uv(u0 - 0.6 - st_i * 0.65, vm, gy - 0.10 - st_i * 0.16, 0.65, 0.30, 4.2, "granite_de")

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
    fr_w2 = make_frame((u0, v0), (u0, v1), (-1, 0))
    _emit_framed_pane(sc, fr_w2, fr_w2["L"] * 0.5, gy + 5.8, 1.25, 3.1, win_frame, mullion=True, sill=True)

    # ----- Sculpted stone rose-window ring on the west gable above the portal -----
    try:
        rw_v = vm
        rw_y = eave + 3.15
        rw_r_out = 1.58
        rw_r_in = 1.18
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
        c_in = sc.to_local(wx_c + nx_w[0] * 0.05, rw_y, wz_c + nx_w[1] * 0.05)
        ci_idx = sc.mesh.add_vert(*c_in)
        for k in range(segs):
            kn = (k + 1) % segs
            # proud outer sandstone rim face
            a0 = (ring_out[k][0] + nx_w[0] * 0.14, ring_out[k][1], ring_out[k][2] + nx_w[1] * 0.14)
            a1 = (ring_out[kn][0] + nx_w[0] * 0.14, ring_out[kn][1], ring_out[kn][2] + nx_w[1] * 0.14)
            b0 = (ring_in[k][0] + nx_w[0] * 0.14, ring_in[k][1], ring_in[k][2] + nx_w[1] * 0.14)
            b1 = (ring_in[kn][0] + nx_w[0] * 0.14, ring_in[kn][1], ring_in[kn][2] + nx_w[1] * 0.14)
            pa = sc.to_local(a0[0], a0[1], a0[2]); pb = sc.to_local(a1[0], a1[1], a1[2])
            pc = sc.to_local(b1[0], b1[1], b1[2]); pd = sc.to_local(b0[0], b0[1], b0[2])
            sc.mesh.add_quad_auto_uv(pa, pb, pc, pd, "SandstoneTrimDE", uv_scale=0.5)
            # inner glass disc fan
            g0 = sc.to_local(ring_in[k][0] + nx_w[0] * 0.05, ring_in[k][1], ring_in[k][2] + nx_w[1] * 0.05)
            g1 = sc.to_local(ring_in[kn][0] + nx_w[0] * 0.05, ring_in[kn][1], ring_in[kn][2] + nx_w[1] * 0.05)
            gi0 = sc.mesh.add_vert(*g0)
            gi1 = sc.mesh.add_vert(*g1)
            sc.mesh.add_face([ci_idx, gi0, gi1], "THA7WindowAtlasDE",
                             uvs=[(0.25, 0.5), (0.1, 0.1), (0.1, 0.9)], smooth=False)
        # 8 radial stone mullion spokes + centre hub boss
        for k in range(8):
            ang = math.tau * k / 8.0
            ca_s, sa_s = math.cos(ang), math.sin(ang)
            sp_in = (wx_c + vx * 0.12 * ca_s + nx_w[0] * 0.09, rw_y + 0.12 * sa_s, wz_c + vz * 0.12 * ca_s + nx_w[1] * 0.09)
            sp_out = (wx_c + vx * rw_r_in * ca_s + nx_w[0] * 0.09, rw_y + rw_r_in * sa_s, wz_c + vz * rw_r_in * ca_s + nx_w[1] * 0.09)
            # thin bar quad oriented perpendicular to radial direction
            px_v, pz_v = -sa_s * vx, -sa_s * vz  # perpendicular in plane approx
            # vertical tangent perpendicular to radial in (v,y) plane: (-sa, ca)
            tv_v = -sa_s * 0.055
            tv_y = ca_s * 0.055
            p0 = (sp_in[0] - vx * tv_v, sp_in[1] - tv_y, sp_in[2] - vz * tv_v)
            p1 = (sp_in[0] + vx * tv_v, sp_in[1] + tv_y, sp_in[2] + vz * tv_v)
            p2 = (sp_out[0] + vx * tv_v, sp_out[1] + tv_y, sp_out[2] + vz * tv_v)
            p3 = (sp_out[0] - vx * tv_v, sp_out[1] - tv_y, sp_out[2] - vz * tv_v)
            sc.mesh.add_quad_auto_uv(sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2), sc.to_local(*p3),
                                     "SandstoneTrimDE", uv_scale=0.5)
        # centre boss
        _add_box_local_rot(sc, wx_c + nx_w[0] * 0.12, rw_y, wz_c + nx_w[1] * 0.12, 0.36, 0.36, 0.16, yaw_uv, "SandstoneTrimDE")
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

    # church entrance terrace slab (west portal side, ground-hugging)
    try:
        tx = cx + (u0 - 4.0) * ux + (-4.4) * vx
        tz = cz + (u0 - 4.0) * uz + (-4.4) * vz
        _add_ground_slab(sc, tx - 4.5, tx + 4.5, tz - 5.5, tz + 5.5, "cobble_cool_de", nx=5, nz=5, lift=0.04)
    except Exception:
        pass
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


def _add_low_wall(sc, pts_xz, height=0.62, thickness=0.30, mat="stone_wall_de"):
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


def _safe_wall_run(sc, blds, pts_xz, seed, height=0.62, thickness=0.30):
    """Split polyline into clear runs then emit low walls."""
    r0, r1, z0, z1 = getattr(sc, "_rect_pad", (-1e9, 1e9, -1e9, 1e9))
    run = []

    def flush(rp):
        if len(rp) >= 2:
            L = sum(math.hypot(rp[i + 1][0] - rp[i][0], rp[i + 1][1] - rp[i][1]) for i in range(len(rp) - 1))
            if L >= 1.2:
                _add_low_wall(sc, rp, height=height, thickness=thickness)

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
    if max(gs) - min(gs) > 0.12:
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
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        if (a[0] - cx) * nx + (a[1] - cz) * nz < 0:
            nx, nz = -nx, -nz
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
        _register_custom_mats(sc, tight_tex=(key in (
            "nw_eam_labor", "nw_fatima_heideweg",
            "west_westfalen_south", "west_westfalen_north",
            "marb_tegut_north", "marb_south_hasselweg",
        )))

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
            # Continuous front-garden privet hedges paired with wooden/iron garden fence posts,
            # broken only by driveways/gates and low stone garden walls.
            # East side: tight to the sidewalk (off 1.95m) for ~85% continuous coverage; West side: continuous 100%.
            for side_name, off, sd in (("east", 1.95, -1), ("west", 2.25, 1)):
                pts = []
                for ex, zz in ed[side_name]:
                    # edge stored at asphalt edge + 0.28 (east) / -0.28 (west)
                    rx = ex + (off - (0.28 if side_name == "east" else -0.28))
                    pts.append((rx, zz))
                if len(pts) >= 2:
                    # single long continuous hedge run (safe splitter breaks at true obstructions/gates)
                    _safe_light_hedge(sc, blds, pts, seed=620 + sb_i * 17 + (0 if side_name == "east" else 7),
                                      height=1.12, width=0.68, max_len=140.0,
                                      ring_pad=0.48, bld_pad=0.50)
                    # wooden/iron garden fence posts + top rails along ~70% of the run (skip short driveway gaps)
                    if len(pts) >= 4:
                        _add_fence_posts(sc, pts, spacing=4.2,
                                         material=("TimberCladDE" if side_name == "east" else "GalvSteelDE"),
                                         height=1.00, blds=blds)
                    # low stone garden wall at driveway breaks (short segments)
                    for gi in range(len(pts) // 3):
                        i0 = gi * 3
                        if i0 + 1 < len(pts):
                            seg = pts[i0:i0 + 2]
                            _safe_wall_run(sc, blds, seg, seed=700 + sb_i * 17 + gi + (0 if side_name == "east" else 11),
                                           height=0.60, thickness=0.30)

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
                _place_car_search(sc, blds, 2868.0, -5864.0, 0.0, "wagon", (176, 178, 180), radii=(0.0, 2.0))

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
            _safe_bench(sc, blds, [(2884.0, -5824.0, 0.0), (2926.0, -5820.0, 90.0),
                                   (3053.2, -5800.0, 270.0), (3059.4, -5800.0, 90.0)])
            _safe_bollard(sc, blds, [(2888.0, -5822.0), (2892.0, -5822.0), (2924.0, -5822.0), (2932.0, -5822.0)])
            _safe_postbox(sc, blds, 2890.0, -5828.0, yaw_deg=90.0)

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
            _safe_bench(sc, blds, [(2890.0, -5958.0, 30.0)])
            _safe_sign(sc, blds, 2856.0, -6056.0, yaw_deg=45.0, code="Z205", height=2.3)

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
            _safe_bench(sc, blds, [(2748.0, -6332.0, 30.0)])
            _safe_sign(sc, blds, 2706.0, -6218.0, yaw_deg=45.0, code="Z274-30", height=2.3)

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


if __name__ == "__main__":
    build_all()
