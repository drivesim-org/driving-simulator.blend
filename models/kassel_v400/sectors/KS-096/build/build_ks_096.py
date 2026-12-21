#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-096 - Fasanenhof Nord / Ihringshausen Outer (Cycle 7 Builder)

Cycle 7 polish upgrades over Cycle 6:
  - Unit-vector NORMAL quantization to normalized int16 (core glTF 2.0) in the
    smart GLB compactor: reclaims ~0.31 MiB/block so ALL 8 GLBs stay <= 2.15 MiB
    while diff_side is raised 216 -> 232 on headroom blocks (egse/wfn/efn/wgs)
  - Fixed curbside car rejects: efn wheelbin moved ~2 m east, efn wagon placed at
    (8232,-10147) and egm sedan added at validated flat bay (8152,-10370)
  - Anti-wave sidewalks extended 99 -> ~110 runs (egse 9->13, wgs 11->14, efa 8->11, egsw 12->13)
  - SV-camera biased street micro-life: kerbside trees + Baumscheiben + iron guards
    and wheelie bins placed within ~5-35 m of commons_03/05/06/07 cameras, plus a
    camera-facing yellow boarding strip on the Stockbreite apron
  - wfm kerbside guards 4 -> 6+ via 2 new Simmershaeuser Strasse street trees

Splits KS-096 ([7400, 8350] x [-10850, -10050]) into 8 strictly disjoint
sub-block GLBs (Tier 3 <= 2.20 MiB each):
  1. ks096_w_gewerbe_south  (7400..7875, -10850..-10320)
  2. ks096_w_fasan_mid      (7400..7875, -10320..-10185)
  3. ks096_w_fasan_north    (7400..7875, -10185..-10050)
  4. ks096_e_gewerbe_sw     (7875..8110, -10850..-10585): Rohloff AG, Juette GmbH, Gewerbegebiet stop
  5. ks096_e_gewerbe_se     (8110..8350, -10850..-10585): logistics megahalls
  6. ks096_e_gewerbe_mid    (7875..8350, -10585..-10320)
  7. ks096_e_fasan_aldi     (7875..8350, -10320..-10150): ALDI Nord, Stockbreite stop
  8. ks096_e_fasan_north    (7875..8350, -10150..-10050)

Registered atomically via kbk.register_sector_scenes("KS-096", ..., supersedes=...).
Strictly ASCII / English.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import random
import struct
import sys

# Pre-import Blender-native Python 3.13 C extensions before ksh prepends venv 3.14 site-packages
try:
    import PIL
    from PIL import Image, ImageDraw, ImageFont  # noqa: F401
except Exception:
    pass
try:
    import numpy as np
except Exception:
    pass

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de, streets
from mapkit.props import _xform_point, _add_wheel, _add_oriented_box_world, add_parked_car
from mapkit.architecture import (
    _emit_face_box,
    _emit_face_quad,
    _face_pt,
    _face_frame,
    _ensure_ccw_xz,
)
from mapkit.streets import _polyline_normals
from mapkit.terrain_math import smooth_road_edge_y

SECTOR_ID = "KS-096"
_DBG_PLACE = bool(os.environ.get("KS096_DEBUG_PLACE"))
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-096"
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
SECTOR_TILES = [[414, 378], [414, 379], [415, 378], [415, 379], [416, 378], [416, 379]]

RES_WALLS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "plaster_cream_de", "brick_red_de",
    "stone_wall_de", "plaster_warm_de",
]
BIG_WALLS = ["plaster_grey_de", "concrete_conc", "plaster_cream_de", "brick_sand_de"]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]


def register_mats(sc):
    mb = sc.mat_bank
    for name, rgb, rough, metal, spec in [
        ("RM_ZebraStripeDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.22),
        ("RibLightGrayDE", (0.58, 0.60, 0.63), 0.55, 0.30, 0.35),
        ("RibDarkGrayDE", (0.15, 0.17, 0.20), 0.50, 0.42, 0.38),
        ("RoofMetalLightDE", (0.62, 0.64, 0.67), 0.55, 0.35, 0.32),
        ("AldiBlueDE", (0.025, 0.20, 0.52), 0.42, 0.06, 0.36),
        ("AldiCyanDE", (0.10, 0.56, 0.80), 0.42, 0.06, 0.36),
        ("SafetyYellowDE", (0.85, 0.66, 0.07), 0.52, 0.08, 0.30),
        ("SolarPVDE", (0.015, 0.045, 0.16), 0.20, 0.55, 0.62),
        ("SolarGridDE", (0.50, 0.53, 0.58), 0.42, 0.45, 0.40),
        ("ShutterGreyDE", (0.21, 0.25, 0.23), 0.72, 0.06, 0.22),
        ("ShutterWarmDE", (0.36, 0.25, 0.16), 0.76, 0.04, 0.20),
        ("RM_TactileYellowDE", (0.88, 0.70, 0.06), 0.68, 0.0, 0.26),
        ("SkipSteelDE", (0.10, 0.30, 0.18), 0.52, 0.22, 0.32),
        ("DockRubberDE", (0.045, 0.045, 0.048), 0.88, 0.0, 0.12),
        ("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.18),
        ("CarRimDE", (0.70, 0.72, 0.75), 0.28, 0.82, 0.45),
        ("TrailerWhiteDE", (0.86, 0.87, 0.88), 0.46, 0.10, 0.34),
        ("TrailerBlueDE", (0.08, 0.20, 0.38), 0.42, 0.12, 0.36),
        ("TrailerRedDE", (0.46, 0.10, 0.08), 0.42, 0.12, 0.36),
        ("TrailerGreenDE", (0.10, 0.28, 0.18), 0.46, 0.10, 0.32),
        ("BaumscheibeSoilDE", (0.085, 0.068, 0.048), 0.96, 0.0, 0.08),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


SHOP_SIGNS = {
    "way/145915731": ("WOHNWAGEN BECKER", (18, 44, 72), (246, 246, 242)),
    "way/145915716": ("CAREXPERT M.MOELLER", (150, 24, 28), (250, 248, 244)),
}

# Cycle 6: shared per-block PIL signage atlas (single baseline-SOF0 JPEG per block)
SIGN_PALETTE = {
    "ROHLOFF AG": ((16, 42, 92), (246, 246, 244)),
    "RAMPE 1-5": ((218, 168, 18), (22, 22, 22)),
    "JUETTE GMBH": ((148, 42, 24), (248, 246, 240)),
    "WARENANNAHME": ((236, 236, 232), (26, 28, 34)),
    "TISCHLEREI PANCL": ((34, 44, 58), (244, 242, 236)),
    "RESTAURIERUNG": ((34, 44, 58), (244, 242, 236)),
    "WOHNWAGEN BECKER": ((18, 44, 72), (246, 246, 242)),
    "CAREXPERT M.MOELLER": ((150, 24, 28), (250, 248, 244)),
    "ALDI NORD": ((22, 72, 150), (250, 250, 250)),
}
BLOCK_SIGN_LABELS = {
    "wgs": ["RESTAURIERUNG", "TISCHLEREI PANCL", "RAMPE 1-5"],
    "egsw": ["ROHLOFF AG", "JUETTE GMBH", "RAMPE 1-5", "WARENANNAHME", "WOHNWAGEN BECKER"],
    "egse": ["CAREXPERT M.MOELLER", "RAMPE 1-5"],
    "efa": ["ALDI NORD"],
}
_SIGN_ATLAS_UV = {}  # (scene_name, label) -> (atlas_key, (u0, v0, u1, v1))


def _make_sign_atlas(sc, block_key):
    """Build ONE shared PIL baseline-SOF0 signage atlas per block; return {label: uv_rect}."""
    labels = [lb for lb in BLOCK_SIGN_LABELS.get(block_key, []) if lb in SIGN_PALETTE]
    if not labels:
        return {}
    mb = sc.mat_bank
    cell_w, cell_h = 256, 64
    cols = 2 if len(labels) > 1 else 1
    rows_n = int(math.ceil(len(labels) / float(cols)))
    W, H = cell_w * cols, cell_h * rows_n
    im = Image.new("RGB", (W, H), (16, 18, 22))
    dr = ImageDraw.Draw(im)
    font_path = None
    for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(fp):
            font_path = fp
            break
    rects = {}
    for i, txt in enumerate(labels):
        bg, fg = SIGN_PALETTE[txt]
        cx = (i % cols) * cell_w
        cy = (i // cols) * cell_h
        dr.rectangle([cx + 2, cy + 2, cx + cell_w - 3, cy + cell_h - 3], fill=bg, outline=fg, width=2)
        fsize = int(cell_h * 0.52)
        font = None
        while fsize >= 12:
            try:
                font = ImageFont.truetype(font_path, fsize) if font_path else ImageFont.load_default()
            except Exception:
                font = ImageFont.load_default()
            bb = dr.textbbox((0, 0), txt, font=font)
            if bb[2] - bb[0] <= cell_w - 24:
                break
            fsize -= 1
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((cx + (cell_w - tw) // 2, cy + (cell_h - th) // 2 - bb[1]), txt, font=font, fill=fg)
        # UV rect (flip V: image row 0 is top -> v near 1.0)
        u0 = cx / float(W)
        u1 = (cx + cell_w) / float(W)
        v1 = 1.0 - (cy / float(H))
        v0 = 1.0 - ((cy + cell_h) / float(H))
        rects[txt] = (u0, v0, u1, v1)
    tag = hashlib.md5(("KS096_ATLAS_" + "|".join(labels)).encode("utf-8")).hexdigest()[:8]
    key = f"ShopSign_KS096_{block_key}_{tag}"
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    os.makedirs(mb.cache_dir, exist_ok=True)
    im.save(path, format="JPEG", quality=80, optimize=True, progressive=False, subsampling=2)
    with open(path, "rb") as fh:
        assert b"\xff\xc2" not in fh.read(), "SOF2 detected in sign atlas"
    mb._proc_files[key] = path
    for txt, rect in rects.items():
        _SIGN_ATLAS_UV[(sc.name, txt)] = (key, rect)
    return rects


def _sign_for(sc, txt):
    """Return (mat_key, uv_rect) for a sign label from the block's shared atlas."""
    ent = _SIGN_ATLAS_UV.get((sc.name, txt))
    if ent is not None:
        return ent[0], ent[1]
    key = sc.mat_bank.make_shop_sign_tex(txt)
    return key, (0.0, 0.0, 1.0, 1.0)


# ---------------------------------------------------------------------------
# Polygon / geometry helpers
# ---------------------------------------------------------------------------

def _poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _ensure_ccw_pts(pts):
    if _poly_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def _clean_poly(pts, eps=0.30, max_pts=10):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def _shrink_toward(pts, factor):
    cx, cz = _poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _point_in_poly(pt, poly):
    x, z = float(pt[0]), float(pt[1])
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i][0], poly[i][1]
        xj, zj = poly[j][0], poly[j][1]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-18) + xi):
            inside = not inside
        j = i
    return inside


def _ccw_val(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def _seg_intersect(a, b, c, d):
    d1 = _ccw_val(a, b, c)
    d2 = _ccw_val(a, b, d)
    d3 = _ccw_val(c, d, a)
    d4 = _ccw_val(c, d, b)
    return ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))


def _poly_bbox(pts):
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    return min(xs), max(xs), min(zs), max(zs)


def _poly_intersects(a, b):
    if len(a) < 3 or len(b) < 3:
        return False
    ax0, ax1, az0, az1 = _poly_bbox(a)
    bx0, bx1, bz0, bz1 = _poly_bbox(b)
    if ax1 < bx0 - 0.15 or bx1 < ax0 - 0.15 or az1 < bz0 - 0.15 or bz1 < az0 - 0.15:
        return False
    for i in range(len(a)):
        p0, p1 = a[i], a[(i + 1) % len(a)]
        for j in range(len(b)):
            q0, q1 = b[j], b[(j + 1) % len(b)]
            if _seg_intersect(p0, p1, q0, q1):
                return True
    if _point_in_poly(_poly_centroid(a), b) or _point_in_poly(_poly_centroid(b), a):
        return True
    if _point_in_poly(a[0], b) or _point_in_poly(b[0], a):
        return True
    return False


def _rect_clear(sc, rect, bounds, pad=0.55, margin=1.6, avoid=()):
    x0b, x1b, z0b, z1b = bounds
    for p in rect:
        if not (x0b + margin <= p[0] <= x1b - margin and z0b + margin <= p[1] <= z1b - margin):
            return False
    for op in avoid:
        if _poly_intersects(rect, op):
            return False
    n = len(rect)
    for i in range(n):
        a, b = rect[i], rect[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / dl, dx / dl
        for k in range(6):
            t = k / 5.0
            ex, ez = a[0] + dx * t, a[1] + dz * t
            for sgn, d in ((0.0, 0.0), (1.0, pad * 0.65), (-1.0, pad * 0.65), (1.0, pad), (-1.0, pad)):
                if sc.is_asphalt(ex + nx * d * sgn, ez + nz * d * sgn):
                    return False
    cx, cz = _poly_centroid(rect)
    xs = [p[0] for p in rect]
    zs = [p[1] for p in rect]
    for gx in (0.25, 0.5, 0.75):
        for gz in (0.25, 0.5, 0.75):
            px = min(xs) + (max(xs) - min(xs)) * gx
            pz = min(zs) + (max(zs) - min(zs)) * gz
            if sc.is_asphalt(px, pz):
                return False
    return not sc.is_asphalt(cx, cz)


def _safe_footprint(sc, pts, bounds, min_area=18.0, pad=0.55, avoid=()):
    x0b, x1b, z0b, z1b = bounds
    pts = _ensure_ccw_pts(_clean_poly(pts))
    if len(pts) < 3 or abs(_poly_area(pts)) < min_area:
        return None
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.78, 0.72, 0.65, 0.58, 0.50, 0.42):
        test = _shrink_toward(pts, fac)
        if abs(_poly_area(test)) < min_area * 0.85:
            return None
        cx, cz = _poly_centroid(test)
        if not (x0b + 1.8 <= cx <= x1b - 1.8 and z0b + 1.8 <= cz <= z1b - 1.8):
            return None
        if any(_poly_intersects(test, op) for op in avoid):
            continue
        ok = True
        for i in range(len(test)):
            a, b = test[i], test[(i + 1) % len(test)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            dl = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / dl, dx / dl
            nsamp = max(2, int(math.ceil(dl / 1.4)))
            for k in range(nsamp + 1):
                t = k / float(nsamp)
                ex, ez = a[0] + dx * t, a[1] + dz * t
                for sgn, d in ((0.0, 0.0), (1.0, pad), (-1.0, pad * 0.6), (1.0, pad * 1.25), (-1.0, pad * 1.25)):
                    if sc.is_asphalt(ex + nx * d * sgn, ez + nz * d * sgn):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            xs = [p[0] for p in test]
            zs = [p[1] for p in test]
            for gx in (0.25, 0.5, 0.75):
                for gz in (0.25, 0.5, 0.75):
                    px = min(xs) + (max(xs) - min(xs)) * gx
                    pz = min(zs) + (max(zs) - min(zs)) * gz
                    if sc.is_asphalt(px, pz):
                        ok = False
                        break
                if not ok:
                    break
        if ok and not sc.is_asphalt(cx, cz):
            return test
    return None


def _add_world_box(sc, x0, x1, y0, y1, z0, z1, mat, uv_scale=2.0):
    lx0, ly0, lz0 = sc.to_local(x0, y0, z0)
    lx1, ly1, lz1 = sc.to_local(x1, y1, z1)
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale)


def _face_xz(fr, u, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d,
            fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _world_hquad(sc, pts_xz, y, mat, uv_rect=(0.0, 0.0, 1.0, 1.0), meter_uv=False):
    if len(pts_xz) != 4:
        return
    locs = [sc.to_local(wx, y, wz) for (wx, wz) in pts_xz]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        pts_xz = [pts_xz[0], pts_xz[3], pts_xz[2], pts_xz[1]]
    if meter_uv:
        inv = 1.0 / sc.mesh.uv_meters
        uvs = [(p[0] * inv, p[1] * inv) for p in pts_xz]
    else:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _hquad(sc, fr, u0, u1, d0, d1, y, mat, **kw):
    pts = [_face_xz(fr, u0, d0), _face_xz(fr, u1, d0), _face_xz(fr, u1, d1), _face_xz(fr, u0, d1)]
    _world_hquad(sc, pts, y, mat, **kw)


# ---------------------------------------------------------------------------
# Lean 3D fenestration / doors / aprons
# ---------------------------------------------------------------------------

def _emit_window(sc, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    """Lean proud-framed window (12-16 verts): frame backing + THA7 glass + sill.
    Styles: simple (12v), casement (16v with mullion), ribbon (12v industrial)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    if style == "ribbon":
        _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.032, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.46, 0.94))
        _emit_face_quad(sc, fr, u0 - 0.08, u1 + 0.08, y0 - 0.10, y0 - 0.01, 0.085, frame_mat)
        _emit_face_quad(sc, fr, u0 - 0.08, u1 + 0.08, y1 + 0.01, y1 + 0.10, 0.065, frame_mat)
        return
    if style == "simple":
        _emit_face_quad(sc, fr, u0 - 0.07, u1 + 0.07, y0 - 0.07, y1 + 0.07, 0.020, frame_mat)
        _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.034, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.46, 0.94))
        _emit_face_quad(sc, fr, u0 - 0.10, u1 + 0.10, y0 - 0.10, y0 - 0.03, 0.085, frame_mat)
        return
    _emit_face_quad(sc, fr, u0 - 0.075, u1 + 0.075, y0 - 0.075, y1 + 0.075, 0.020, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.034, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.46, 0.94))
    _emit_face_quad(sc, fr, uc - 0.032, uc + 0.032, y0, y1, 0.042, frame_mat)
    _emit_face_quad(sc, fr, u0 - 0.10, u1 + 0.10, y0 - 0.11, y0 - 0.03, 0.09, frame_mat)


def _emit_lean_door(sc, fr, uc, y0, frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", canopy=True):
    u0, u1 = uc - 0.56, uc + 0.56
    y1 = y0 + 2.08
    _emit_face_quad(sc, fr, u0 - 0.13, u1 + 0.13, y0 - 0.06, y1 + 0.14, 0.025, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.042, door_mat)
    _emit_face_quad(sc, fr, uc - 0.20, uc + 0.20, y0 + 1.25, y1 - 0.18, 0.05, "THA7WindowAtlasDE",
                    uv_rect=(0.06, 0.06, 0.46, 0.94))
    if canopy:
        _emit_face_box(sc, fr, u0 - 0.28, u1 + 0.28, y1 + 0.14, y1 + 0.25, 0.0, 0.68, frame_mat)


def _emit_rollup_door(sc, fr, uc, y0, width=2.8, height=3.1, bollards=False, frame_mat="DarkMetalFrameDE"):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    _emit_face_box(sc, fr, u0 - 0.16, u1 + 0.16, y0 - 0.05, y0 + height + 0.18, -0.02, 0.10, frame_mat)
    _emit_face_quad(sc, fr, u0, u1, y0, y0 + height, 0.125, "GarageDoorSteelDE", uv_rect=(0.0, 0.0, 1.2, 1.0))
    if bollards:
        for uu in (u0 - 0.38, u1 + 0.38):
            _emit_face_box(sc, fr, uu - 0.10, uu + 0.10, y0 - 0.45, y0 + 0.82, 0.15, 0.35, "SafetyYellowDE")


def _emit_sign_fascia(sc, fr, uc, width, y0, height, sign_key, back_mat="DarkMetalFrameDE", uv_rect=None):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y1 = y0 + height
    if isinstance(sign_key, (tuple, list)) and len(sign_key) == 2 and isinstance(sign_key[1], (tuple, list)):
        sign_key, uv_rect = sign_key[0], sign_key[1]
    if uv_rect is None:
        uv_rect = (0.0, 0.0, 1.0, 1.0)
    _emit_face_box(sc, fr, u0 - 0.18, u1 + 0.18, y0 - 0.16, y1 + 0.16, -0.02, 0.13, back_mat)
    _emit_face_quad(sc, fr, u0, u1, y0, y1, 0.15, sign_key, uv_rect=uv_rect)


def _band_clear(sc, fr, u0, u1, d0, d1, bounds, smp_u=5, smp_d=3):
    x0b, x1b, z0b, z1b = bounds
    for i in range(smp_u):
        u = u0 + (u1 - u0) * i / float(max(1, smp_u - 1))
        for j in range(smp_d):
            d = d0 + (d1 - d0) * j / float(max(1, smp_d - 1))
            wx, wz = _face_xz(fr, u, d)
            if not (x0b + 0.6 <= wx <= x1b - 0.6 and z0b + 0.6 <= wz <= z1b - 0.6):
                return False
            if sc.is_asphalt(wx, wz):
                return False
            for a in range(4):
                ang = a * math.pi * 0.5
                if sc.is_asphalt(wx + 0.30 * math.cos(ang), wz + 0.30 * math.sin(ang)):
                    return False
    return True


def _emit_apron(sc, fr, u0, u1, d0, d1, nu, nd, bounds, mat="concrete_conc", lift=0.035, skirt=0.40):
    """Terrain-conforming flush concrete apron grid with buried perimeter skirt."""
    x0b, x1b, z0b, z1b = bounds
    nu = max(2, int(nu))
    nd = max(1, int(nd))
    node = {}
    for i in range(nu + 1):
        u = u0 + (u1 - u0) * i / float(nu)
        for j in range(nd + 1):
            d = d0 + (d1 - d0) * j / float(nd)
            wx, wz = _face_xz(fr, u, d)
            if not (x0b + 0.8 <= wx <= x1b - 0.8 and z0b + 0.8 <= wz <= z1b - 0.8):
                node[(i, j)] = None
                continue
            if sc.is_asphalt(wx, wz):
                node[(i, j)] = None
                continue
            near = False
            for a in range(4):
                ang = a * math.pi * 0.5
                if sc.is_asphalt(wx + 0.32 * math.cos(ang), wz + 0.32 * math.sin(ang)):
                    near = True
                    break
            if near:
                node[(i, j)] = None
                continue
            gy = sc.ground_y(wx, wz)
            node[(i, j)] = (wx, gy + lift, wz)
    top_idx = {}
    bot_idx = {}

    def get_top(i, j):
        if (i, j) not in top_idx:
            p = node[(i, j)]
            top_idx[(i, j)] = sc.mesh.add_vert(*sc.to_local(*p))
        return top_idx[(i, j)]

    def get_bot(i, j):
        if (i, j) not in bot_idx:
            p = node[(i, j)]
            wy = sc.ground_y(p[0], p[2]) - skirt
            bot_idx[(i, j)] = sc.mesh.add_vert(*sc.to_local(p[0], wy, p[2]))
        return bot_idx[(i, j)]

    inv = 1.0 / sc.mesh.uv_meters
    for i in range(nu):
        for j in range(nd):
            p00 = node.get((i, j)); p10 = node.get((i + 1, j))
            p11 = node.get((i + 1, j + 1)); p01 = node.get((i, j + 1))
            if not (p00 and p10 and p11 and p01):
                continue
            cxw = 0.25 * (p00[0] + p10[0] + p11[0] + p01[0])
            czw = 0.25 * (p00[2] + p10[2] + p11[2] + p01[2])
            if sc.is_asphalt(cxw, czw):
                continue
            ia, ib, ic, id_ = get_top(i, j), get_top(i + 1, j), get_top(i + 1, j + 1), get_top(i, j + 1)
            la, lb, lc, ld = (sc.mesh.verts[ia], sc.mesh.verts[ib], sc.mesh.verts[ic], sc.mesh.verts[id_])
            e1 = (lb[0] - la[0], lb[1] - la[1]); e2 = (ld[0] - la[0], ld[1] - la[1])
            pts_uv = [(p00, ia), (p10, ib), (p11, ic), (p01, id_)]
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                idxs = (ia, ib, ic, id_)
                pp = (p00, p10, p11, p01)
            else:
                idxs = (ia, id_, ic, ib)
                pp = (p00, p01, p11, p10)
            uvs = [(p[0] * inv, p[2] * inv) for p in pp]
            sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
            # perimeter skirts (grounding + buried edge)
            edges = []
            if j == 0:
                edges.append((i, j, i + 1, j, 0.0, -1.0))
            if j == nd - 1:
                edges.append((i, j + 1, i + 1, j + 1, 0.0, 1.0))
            if i == 0:
                edges.append((i, j, i, j + 1, -1.0, 0.0))
            if i == nu - 1:
                edges.append((i + 1, j, i + 1, j + 1, 1.0, 0.0))
            for (ea_i, ea_j, eb_i, eb_j, ox, oz) in edges:
                pa = node.get((ea_i, ea_j)); pb = node.get((eb_i, eb_j))
                if not (pa and pb):
                    continue
                ta = get_top(ea_i, ea_j); tb = get_top(eb_i, eb_j)
                ba = get_bot(ea_i, ea_j); bb = get_bot(eb_i, eb_j)
                la = sc.mesh.verts[ta]; lb = sc.mesh.verts[tb]
                lba = sc.mesh.verts[ba]; lbb = sc.mesh.verts[bb]
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (lba[0] - la[0], lba[1] - la[1], lba[2] - la[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                # outward in local is (ox, -oz)
                if nx * ox + ny * (-oz) >= 0.0:
                    pts = (la, lb, lbb, lba)
                else:
                    pts = (la, lba, lbb, lb)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], mat,
                                 uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    return top_idx


def _emit_storefront(sc, fr, u0, u1, y0, y1, frame_mat="DarkMetalFrameDE"):
    """Large superstore glazing band with dark aluminum frame, mullions, and transoms."""
    _emit_face_box(sc, fr, u0 - 0.14, u1 + 0.14, y1, y1 + 0.18, 0.0, 0.13, frame_mat)
    _emit_face_box(sc, fr, u0 - 0.14, u1 + 0.14, y0 - 0.18, y0, 0.0, 0.13, frame_mat)
    n_bay = max(3, int(round((u1 - u0) / 2.4)))
    bw = (u1 - u0) / float(n_bay)
    for k in range(n_bay):
        su0 = u0 + bw * k
        su1 = su0 + bw
        _emit_face_quad(sc, fr, su0 + 0.06, su1 - 0.06, y0 + 0.05, y1 - 0.05, 0.032, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        if k > 0:
            um = su0
            _emit_face_box(sc, fr, um - 0.055, um + 0.055, y0, y1, 0.0, 0.11, frame_mat)
    um = u1
    _emit_face_box(sc, fr, um - 0.055, um + 0.055, y0, y1, 0.0, 0.11, frame_mat)
    # horizontal transom rail
    _emit_face_box(sc, fr, u0, u1, y0 + (y1 - y0) * 0.68, y0 + (y1 - y0) * 0.68 + 0.09, 0.03, 0.09, frame_mat)


# ---------------------------------------------------------------------------
# Safe placement helpers
# ---------------------------------------------------------------------------

def _safe_spot(sc, wx, wz, bounds, pad_off=0.8, radius_check=1.5, obstacles=()):
    x0, x1, z0, z1 = bounds
    for rad in (0.0, 0.9, 1.8, 3.0):
        for k in range(9 if rad > 0 else 1):
            ang = k * 2.0 * math.pi / 8.0
            cx, cz = wx + rad * math.cos(ang), wz + rad * math.sin(ang)
            if not (x0 + pad_off + radius_check < cx < x1 - pad_off - radius_check and
                    z0 + pad_off + radius_check < cz < z1 - pad_off - radius_check):
                continue
            if any(bx0 <= cx <= bx1 and bz0 <= cz <= bz1 for (bx0, bx1, bz0, bz1) in obstacles):
                continue
            ok = True
            for r in (0.0, radius_check * 0.55, radius_check):
                for a in range(8):
                    if sc.is_asphalt(cx + r * math.cos(a * math.pi / 4.0), cz + r * math.sin(a * math.pi / 4.0)):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                return (round(cx, 2), round(cz, 2))
    return None


def _safe_prop(sc, fn, wx, wz, bounds, radius_check=1.5, obstacles=(), **kwargs):
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check, obstacles=obstacles)
    if p is None:
        return None
    try:
        return fn(sc, p, **kwargs)
    except Exception as e:
        print(f"  [prop warn] {getattr(fn, '__name__', fn)} @ {p}: {e}")
        return None


def _safe_sc_prop(sc, meth_name, wx, wz, bounds, radius_check=1.5, obstacles=(), **kwargs):
    p = _safe_spot(sc, wx, wz, bounds, radius_check=radius_check, obstacles=obstacles)
    if p is None:
        return None
    try:
        return getattr(sc, meth_name)(p, **kwargs)
    except Exception as e:
        print(f"  [sc prop warn] {meth_name} @ {p}: {e}")
        return None


# ---------------------------------------------------------------------------
# Cycle 4 micro-props, oriented boxes & pedestrian refuge islands
# ---------------------------------------------------------------------------

def _wbox_oriented(sc, wx, wz, y0, y1, dx, dy, yaw_deg, mat, uv_scale=2.0):
    """Emit an oriented box (centered at wx,wz; dx along yaw, dy across) in world coords."""
    a = math.radians(float(yaw_deg))
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hx, hy = 0.5 * float(dx), 0.5 * float(dy)
    cxz = [
        (wx - ux * hx - vx * hy, wz - uz * hx - vz * hy),
        (wx + ux * hx - vx * hy, wz + uz * hx - vz * hy),
        (wx + ux * hx + vx * hy, wz + uz * hx + vz * hy),
        (wx - ux * hx + vx * hy, wz - uz * hx + vz * hy),
    ]
    bot = [sc.to_local(px, y0, pz) for px, pz in cxz]
    top = [sc.to_local(px, y1, pz) for px, pz in cxz]
    u0 = 1.0 / float(uv_scale)
    su, sv, sh = dx * u0, dy * u0, abs(y1 - y0) * u0
    ctr_l = sc.to_local(wx, 0.5 * (y0 + y1), wz)

    def _emit_face4(pts, mat, uvs, want_up=0.0):
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if want_up > 0.0:
            if nz < 0.0:
                pts = [pts[0], pts[3], pts[2], pts[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        elif want_up < 0.0:
            if nz > 0.0:
                pts = [pts[0], pts[3], pts[2], pts[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        else:
            qx = 0.25 * (pts[0][0] + pts[1][0] + pts[2][0] + pts[3][0]) - ctr_l[0]
            qy = 0.25 * (pts[0][1] + pts[1][1] + pts[2][1] + pts[3][1]) - ctr_l[1]
            qz = 0.25 * (pts[0][2] + pts[1][2] + pts[2][2] + pts[3][2]) - ctr_l[2]
            if nx * qx + ny * qy + nz * qz < 0.0:
                pts = [pts[0], pts[3], pts[2], pts[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    _emit_face4([top[0], top[1], top[2], top[3]], mat, [(0, 0), (su, 0), (su, sv), (0, sv)], want_up=1.0)
    _emit_face4([bot[0], bot[1], bot[2], bot[3]], mat, [(0, 0), (su, 0), (su, sv), (0, sv)], want_up=-1.0)
    for k in range(4):
        k2 = (k + 1) % 4
        flen = math.hypot(cxz[k2][0] - cxz[k][0], cxz[k2][1] - cxz[k][1])
        _emit_face4([bot[k], bot[k2], top[k2], top[k]], mat,
                    [(0, 0), (flen * u0, 0), (flen * u0, sh), (0, sh)], want_up=0.0)


def _add_litter_bin(sc, wx, wz, yaw=0.0):
    """Post-mounted anthracite cylindrical German street litter bin with rain hood."""
    gy = float(sc.ground_y(wx, wz))
    lx, ly, lz = sc.to_local(wx, gy, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz - 0.32, lz + 0.78, 0.030, "GalvSteelDE", segs=6, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 0.72, lz + 1.14, 0.175, "DarkMetalFrameDE", segs=10, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz + 1.18, lz + 1.25, 0.205, "GalvSteelDE", segs=10, cap_top=True)
    sc.prop_anchors.append({
        "kind": "litter_bin", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.32,
    })
    return True


def _add_wheelie_bin(sc, wx, wz, yaw=0.0, color_mat="SkipSteelDE"):
    """Two-wheel 120 L German Muelltonne with hinged lid, handle bar and rubber wheels (~80v)."""
    gy = float(sc.ground_y(wx, wz))
    sc.prop_anchors.append({
        "kind": "wheelie_bin", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.02,
    })
    # tapered bin body (oriented box slightly up from ground) + lid slab
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw, -0.04, 0.0, gy + 0.055, gy + 0.86, 0.46, 0.56, color_mat, uv_scale=1.2)
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw, -0.04, 0.0, gy + 0.86, gy + 0.92, 0.52, 0.62, "DarkMetalFrameDE", uv_scale=1.2)
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw, -0.04, 0.0, gy + 0.92, gy + 0.98, 0.48, 0.58, color_mat, uv_scale=1.2)
    # rear handle bar + wheels
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw, -0.31, 0.0, gy + 0.80, gy + 0.86, 0.05, 0.50, "DarkMetalFrameDE", uv_scale=1.0)
    for side in (-0.24, 0.24):
        _add_wheel(sc, wx, wz, 0.0, yaw, -0.20, side, 0.11, 0.10, 0.07, "CarTireDE", "CarRimDE", segs=6)
    return True


def _add_bike_rack(sc, wx, wz, yaw=0.0, hoops=3):
    """Galvanized steel U-hoop bicycle rack (Fahrradstaender) with buried legs."""
    gy = float(sc.ground_y(wx, wz))
    pitch = 0.68
    total_l = (hoops - 1) * pitch + 0.66
    hw = 0.27
    h_up = 0.80
    a = math.radians(float(yaw))
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    for k in range(hoops):
        off_u = -0.5 * (hoops - 1) * pitch + k * pitch
        px = wx + ux * off_u
        pz = wz + uz * off_u
        for sgn in (-1.0, 1.0):
            qx = px + vx * hw * sgn
            qz = pz + vz * hw * sgn
            lx, ly, lz = sc.to_local(qx, gy, qz)
            sc.mesh.add_cylinder_world(lx, ly, lz - 0.30, lz + h_up, 0.024, "GalvSteelDE", segs=6, cap_top=True)
        _wbox_oriented(sc, px, pz, gy + h_up - 0.06, gy + h_up, 0.055, 0.60, yaw + 90.0, "GalvSteelDE", uv_scale=1.5)
    sc.prop_anchors.append({
        "kind": "bike_rack", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.30,
    })
    sc.register_collision_box(
        f"{sc.name}_bike_rack_{len(sc.collision_boxes)+1:02d}", "bike_rack",
        wx, wz, total_l, 0.62, float(yaw), gy, 0.86,
    )
    return True


def _add_tree_pit(sc, wx, wz, size=1.35):
    """Flush granite-bordered Baumscheibe soil tree pit (36 verts)."""
    return streets.add_tree_pit_baumscheibe(sc, wx, wz, size=size, depth=0.04, edge_w=0.10)


def _island_clear(sc, cx, cz, L, W, deg, bounds, obstacles):
    x0b, x1b, z0b, z1b = bounds
    a = math.radians(float(deg))
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    for i in range(-4, 5):
        for j in range(-2, 3):
            px = cx + ux * (L * 0.5) * (i / 4.0) + vx * (W * 0.5) * (j / 2.0)
            pz = cz + uz * (L * 0.5) * (i / 4.0) + vz * (W * 0.5) * (j / 2.0)
            if not (x0b + 2.0 <= px <= x1b - 2.0 and z0b + 2.0 <= pz <= z1b - 2.0):
                return False
            if sc.is_asphalt(px, pz):
                return False
            for (bx0, bx1, bz0, bz1) in obstacles:
                if bx0 - 0.35 <= px <= bx1 + 0.35 and bz0 - 0.35 <= pz <= bz1 + 0.35:
                    return False
    return True


def _add_refuge_island(sc, cx, cz, L, W, deg, bounds, obstacles, signs=()):
    """Kerbed pedestrian refuge island (Querungshilfe): flat granite curb ring + concrete_block_de
    deck, buried skirt -0.35 m, zero curb waviness (flat top plane at local max ground + 0.045)."""
    L = float(L); W = float(W); deg = float(deg)
    if not _island_clear(sc, cx, cz, L, W, deg, bounds, obstacles):
        return False
    a = math.radians(deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    # sample ground extents across footprint
    gmax = -1e9
    gmin = 1e9
    for i in range(-4, 5):
        for j in range(-2, 3):
            px = cx + ux * (L * 0.5) * (i / 4.0) + vx * (W * 0.5) * (j / 2.0)
            pz = cz + uz * (L * 0.5) * (i / 4.0) + vz * (W * 0.5) * (j / 2.0)
            g = float(sc.ground_y(px, pz))
            gmax = max(gmax, g)
            gmin = min(gmin, g)
    curb_h = 0.12
    y_deck = gmax + 0.045
    y_curb = y_deck + curb_h
    y_bot = gmin - 0.35
    cw = 0.18  # granite curb border width
    hl, hw = L * 0.5, W * 0.5

    def pt_uv(s, t, y):
        wx = cx + ux * s + vx * t
        wz = cz + uz * s + vz * t
        return sc.to_local(wx, y, wz), (wx, wz)

    # outer perimeter ring points (8 corners around rectangle: 4 outer + 4 inner)
    def emit_ring_quad(p00, p10, p11, p01, mat, uv_u=1.0, uv_v=1.0, force_up=True):
        pts = [sc.to_local(*p) if len(p) == 3 else p for p in (p00, p10, p11, p01)]
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        if force_up:
            # local up is +z; check z normal
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nz < 0.0:
                pts = [pts[0], pts[3], pts[2], pts[1]]
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (uv_u, 0), (uv_u, uv_v), (0, uv_v)], smooth=False)

    # 1) Beveled granite curb ring (flat top plane -> zero curb_wavy; chamfered edges)
    bev = min(0.03, cw * 0.24)
    y_bev = y_curb - bev
    # outer vertical risers up to the bevel start (handled below), bevel strip, flat top strip
    strips_bevel_o = [
        (-hl, -hw, hl, -hw + bev, 0.0, -1.0),
        (-hl, hw - bev, hl, hw, 0.0, 1.0),
        (-hl, -hw + bev, -hl + bev, hw - bev, -1.0, 0.0),
        (hl - bev, -hw + bev, hl, hw - bev, 1.0, 0.0),
    ]
    strips_top = [
        (-hl + bev, -hw + bev, hl - bev, -hw + cw),
        (-hl + bev, hw - cw, hl - bev, hw - bev),
        (-hl + bev, -hw + cw, -hl + cw, hw - cw),
        (hl - cw, -hw + cw, hl - bev, hw - cw),
    ]
    strips_bevel_i = [
        (-hl + cw, -hw + cw, hl - cw, -hw + cw + bev, 0.0, 1.0),
        (-hl + cw, hw - cw - bev, hl - cw, hw - cw, 0.0, -1.0),
        (-hl + cw, -hw + cw + bev, -hl + cw + bev, hw - cw - bev, 1.0, 0.0),
        (hl - cw - bev, -hw + cw + bev, hl - cw, hw - cw - bev, -1.0, 0.0),
    ]
    for (s0, t0, s1, t1, _ox, _oz) in strips_bevel_o:
        # bevel: outer edge at y_bev, inner edge at y_curb
        if abs(t1 - t0) <= bev + 1e-6 and abs(s1 - s0) > 0.5:
            # horiz strip along s; drop edge is t0 (if _oz<0) else t1
            ta, tb = (t0, t1) if _oz < 0 else (t1, t0)
            p_a = (cx + ux * s0 + vx * ta, y_bev, cz + uz * s0 + vz * ta)
            p_b = (cx + ux * s1 + vx * ta, y_bev, cz + uz * s1 + vz * ta)
            p_c = (cx + ux * s1 + vx * tb, y_curb, cz + uz * s1 + vz * tb)
            p_d = (cx + ux * s0 + vx * tb, y_curb, cz + uz * s0 + vz * tb)
        else:
            ta, tb = (t0, t1) if _ox < 0 else (t1, t0)
            p_a = (cx + ux * ta + vx * t0, y_bev, cz + uz * ta + vz * t0)
            p_b = (cx + ux * ta + vx * t1, y_bev, cz + uz * ta + vz * t1)
            p_c = (cx + ux * tb + vx * t1, y_curb, cz + uz * tb + vz * t1)
            p_d = (cx + ux * tb + vx * t0, y_curb, cz + uz * tb + vz * t0)
        emit_ring_quad(p_a, p_b, p_c, p_d, "BordsteinGranitDE", uv_u=max(0.2, math.hypot(p_b[0] - p_a[0], p_b[2] - p_a[2]) / 1.0), uv_v=bev / 0.5)
    for (s0, t0, s1, t1) in strips_top:
        p00 = (cx + ux * s0 + vx * t0, y_curb, cz + uz * s0 + vz * t0)
        p10 = (cx + ux * s1 + vx * t0, y_curb, cz + uz * s1 + vz * t0)
        p11 = (cx + ux * s1 + vx * t1, y_curb, cz + uz * s1 + vz * t1)
        p01 = (cx + ux * s0 + vx * t1, y_curb, cz + uz * s0 + vz * t1)
        emit_ring_quad(p00, p10, p11, p01, "BordsteinGranitDE", uv_u=max(0.2, math.hypot(p10[0] - p00[0], p10[2] - p00[2]) / 1.0), uv_v=max(0.05, math.hypot(p01[0] - p00[0], p01[2] - p00[2]) / 0.6))
    for (s0, t0, s1, t1, _ox, _oz) in strips_bevel_i:
        # inner bevel: curb top edge at y_curb dropping to deck edge at y_bev
        if abs(t1 - t0) <= bev + 1e-6 and abs(s1 - s0) > 0.5:
            ta, tb = (t0, t1) if _oz > 0 else (t1, t0)
            p_a = (cx + ux * s0 + vx * ta, y_curb, cz + uz * s0 + vz * ta)
            p_b = (cx + ux * s1 + vx * ta, y_curb, cz + uz * s1 + vz * ta)
            p_c = (cx + ux * s1 + vx * tb, y_bev, cz + uz * s1 + vz * tb)
            p_d = (cx + ux * s0 + vx * tb, y_bev, cz + uz * s0 + vz * tb)
        else:
            ta, tb = (t0, t1) if _ox > 0 else (t1, t0)
            p_a = (cx + ux * ta + vx * t0, y_curb, cz + uz * ta + vz * t0)
            p_b = (cx + ux * ta + vx * t1, y_curb, cz + uz * ta + vz * t1)
            p_c = (cx + ux * tb + vx * t1, y_bev, cz + uz * tb + vz * t1)
            p_d = (cx + ux * tb + vx * t0, y_bev, cz + uz * tb + vz * t0)
        emit_ring_quad(p_a, p_b, p_c, p_d, "BordsteinGranitDE", uv_u=max(0.2, math.hypot(p_b[0] - p_a[0], p_b[2] - p_a[2]) / 1.0), uv_v=bev / 0.5)
    # 2) Inner paver deck (flush at y_curb - bev, concrete_block_de)
    y_inner = y_curb - bev
    p00 = (cx + ux * (-hl + cw + bev) + vx * (-hw + cw + bev), y_inner, cz + uz * (-hl + cw + bev) + vz * (-hw + cw + bev))
    p10 = (cx + ux * (hl - cw - bev) + vx * (-hw + cw + bev), y_inner, cz + uz * (hl - cw - bev) + vz * (-hw + cw + bev))
    p11 = (cx + ux * (hl - cw - bev) + vx * (hw - cw - bev), y_inner, cz + uz * (hl - cw - bev) + vz * (hw - cw - bev))
    p01 = (cx + ux * (-hl + cw + bev) + vx * (hw - cw - bev), y_inner, cz + uz * (-hl + cw + bev) + vz * (hw - cw - bev))
    emit_ring_quad(p00, p10, p11, p01, "concrete_block_de", uv_u=(L - 2 * cw) / 2.0, uv_v=(W - 2 * cw) / 2.0)
    # 2b) Crisp 3D yellow tactile paving pads (taktiles Leitsystem) at both crossing ends
    pad_u = 0.50
    pad_t = max(0.42, W - 2.0 * (cw + bev) - 0.34)
    for s_end in (-1.0, 1.0):
        su = s_end * (hl - cw - bev - pad_u * 0.5 - 0.12)
        # pad top plate + directional ribs along crossing axis (local V)
        for (pa_t, pb_t, p_mat, yb0, yb1) in ((-pad_t * 0.5, pad_t * 0.5, "RM_TactileYellowDE", y_inner - 0.045, y_inner + 0.014),):
            p_a = (cx + ux * (su - pad_u * 0.5) + vx * pa_t, yb1, cz + uz * (su - pad_u * 0.5) + vz * pa_t)
            p_b = (cx + ux * (su + pad_u * 0.5) + vx * pa_t, yb1, cz + uz * (su + pad_u * 0.5) + vz * pa_t)
            p_c = (cx + ux * (su + pad_u * 0.5) + vx * pb_t, yb1, cz + uz * (su + pad_u * 0.5) + vz * pb_t)
            p_d = (cx + ux * (su - pad_u * 0.5) + vx * pb_t, yb1, cz + uz * (su - pad_u * 0.5) + vz * pb_t)
            emit_ring_quad(p_a, p_b, p_c, p_d, p_mat, uv_u=pad_u / 0.5, uv_v=pad_t / 0.5)
        for k in range(5):
            rt = -pad_t * 0.5 + pad_t * (k + 0.5) / 5.0
            for (ru0, ru1) in ((su - 0.032, su + 0.032),):
                p_a = (cx + ux * ru0 + vx * (rt - pad_t * 0.085), y_inner + 0.028, cz + uz * ru0 + vz * (rt - pad_t * 0.085))
                p_b = (cx + ux * ru1 + vx * (rt - pad_t * 0.085), y_inner + 0.028, cz + uz * ru1 + vz * (rt - pad_t * 0.085))
                p_c = (cx + ux * ru1 + vx * (rt + pad_t * 0.085), y_inner + 0.028, cz + uz * ru1 + vz * (rt + pad_t * 0.085))
                p_d = (cx + ux * ru0 + vx * (rt + pad_t * 0.085), y_inner + 0.028, cz + uz * ru0 + vz * (rt + pad_t * 0.085))
                emit_ring_quad(p_a, p_b, p_c, p_d, "SafetyYellowDE", uv_u=0.08, uv_v=pad_t * 0.17 / 0.25)
        # vertical rim of pad so it is a real 3D plate
        for (aa, bb) in (((su - pad_u * 0.5, -pad_t * 0.5), (su + pad_u * 0.5, -pad_t * 0.5)),
                         ((su + pad_u * 0.5, -pad_t * 0.5), (su + pad_u * 0.5, pad_t * 0.5)),
                         ((su + pad_u * 0.5, pad_t * 0.5), (su - pad_u * 0.5, pad_t * 0.5)),
                         ((su - pad_u * 0.5, pad_t * 0.5), (su - pad_u * 0.5, -pad_t * 0.5))):
            (sa, ta), (sb, tb) = aa, bb
            q0 = (cx + ux * sa + vx * ta, y_inner - 0.01, cz + uz * sa + vz * ta)
            q1 = (cx + ux * sb + vx * tb, y_inner - 0.01, cz + uz * sb + vz * tb)
            q2 = (cx + ux * sb + vx * tb, y_inner + 0.014, cz + uz * sb + vz * tb)
            q3 = (cx + ux * sa + vx * ta, y_inner + 0.014, cz + uz * sa + vz * ta)
            _emit_wquad(sc, [q0, q1, q2, q3], "RM_TactileYellowDE", uv_mode="away", ref_xz=(cx, cz))
    # 3) Vertical outer risers (4 sides) from y_bot up to bevel start y_bev
    corners_o = [
        (cx + ux * (-hl) + vx * (-hw), cz + uz * (-hl) + vz * (-hw)),
        (cx + ux * (hl) + vx * (-hw), cz + uz * (hl) + vz * (-hw)),
        (cx + ux * (hl) + vx * (hw), cz + uz * (hl) + vz * (hw)),
        (cx + ux * (-hl) + vx * (hw), cz + uz * (-hl) + vz * (hw)),
    ]
    ctr_l = sc.to_local(cx, 0.5 * (y_bot + y_curb), cz)
    for k in range(4):
        k2 = (k + 1) % 4
        bx0, bz0 = corners_o[k]
        bx1, bz1 = corners_o[k2]
        p0 = sc.to_local(bx0, y_bot, bz0)
        p1 = sc.to_local(bx1, y_bot, bz1)
        p2 = sc.to_local(bx1, y_bev, bz1)
        p3 = sc.to_local(bx0, y_bev, bz0)
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        qx = 0.25 * (p0[0] + p1[0] + p2[0] + p3[0]) - ctr_l[0]
        qy = 0.25 * (p0[1] + p1[1] + p2[1] + p3[1]) - ctr_l[1]
        qz = 0.25 * (p0[2] + p1[2] + p2[2] + p3[2]) - ctr_l[2]
        if nx * qx + ny * qy + nz * qz < 0.0:
            p0, p1, p2, p3 = p0, p3, p2, p1
        idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
        flen = math.hypot(bx1 - bx0, bz1 - bz0)
        sc.mesh.add_face(idxs, "BordsteinGranitDE", uvs=[(0, 0), (flen, 0), (flen, abs(y_bev - y_bot)), (0, abs(y_bev - y_bot))], smooth=False)
    # 4) Optional end StVO signs on the island (placed strictly off asphalt; seated on curb top plane)
    for (code, u_off, yaw_deg, hgt) in signs:
        sx = cx + ux * float(u_off)
        sz = cz + uz * float(u_off)
        if not sc.is_asphalt(sx, sz):
            try:
                v0 = len(sc.mesh.verts); a0 = len(sc.prop_anchors); c0 = len(sc.collision_boxes)
                sc.add_stvo_sign((sx, sz), yaw=float(yaw_deg), code=code, height=float(hgt))
                _lift_new_geom(sc, v0, a0, y_curb - 0.04, ground_target=y_curb)
            except Exception as e:
                print(f"  [island sign warn] {code}: {e}")
    # 5) Slim drop-post bollards at diagonal island corners (seated on curb top, clear of sign posts)
    for (s_b, t_b) in ((hl - 0.24, 0.32), (-(hl - 0.24), -0.32)):
        try:
            bx = cx + ux * s_b + vx * t_b
            bz = cz + uz * s_b + vz * t_b
            if not sc.is_asphalt(bx, bz):
                furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=deg + 90.0,
                                              base_y=y_curb, style="drop_post", add_collider=False)
        except Exception:
            pass
    sc.register_collision_box(
        f"{sc.name}_refuge_{len(sc.collision_boxes)+1:02d}", "traffic_island",
        cx, cz, L, W, deg, y_deck, curb_h + 0.15,
    )
    sc.prop_anchors.append({
        "kind": "pedestrian_refuge", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(gmin, 3), "bottom_y": round(y_bot, 3), "embed_m": 0.0,
    })
    return True


def _emit_window_shutters(sc, fr, uc, wy0, ww, wh, mat):
    """Pair of louvred shutters flanking a residential window (2 quads, 8 verts)."""
    sw = max(0.32, min(0.62, ww * 0.46))
    gap = 0.06
    u_l1 = uc - ww * 0.5 - gap
    u_l0 = u_l1 - sw
    u_r0 = uc + ww * 0.5 + gap
    u_r1 = u_r0 + sw
    if u_l0 < 0.05 or u_r1 > fr["L"] - 0.05:
        return
    for (ua, ub) in ((u_l0, u_l1), (u_r0, u_r1)):
        _emit_face_quad(sc, fr, ua, ub, wy0 - 0.04, wy0 + wh + 0.04, 0.028, mat)


def _emit_small_balcony(sc, fr, uc, wy0, width=2.0, depth=0.72, mat="plinth_dark_de"):
    """Lean cantilevered balcony: concrete slab + front/side rail panels + steel top rail (~60 verts)."""
    hw = width * 0.5
    if uc - hw < 0.2 or uc + hw > fr["L"] - 0.2:
        return
    _emit_face_box(sc, fr, uc - hw, uc + hw, wy0 - 0.14, wy0, 0.0, depth, "concrete_conc")
    _emit_face_quad(sc, fr, uc - hw, uc + hw, wy0 + 0.05, wy0 + 0.94, depth, mat)
    _emit_face_quad(sc, fr, uc - hw, uc - hw + 0.45, wy0 + 0.05, wy0 + 0.94, depth - 0.10, "DarkMetalFrameDE")
    _emit_face_quad(sc, fr, uc + hw - 0.45, uc + hw, wy0 + 0.05, wy0 + 0.94, depth - 0.10, "DarkMetalFrameDE")
    _emit_face_quad(sc, fr, uc - hw, uc + hw, wy0 + 0.94, wy0 + 1.00, depth + 0.03, "GalvSteelDE")


def _tree_ok(pt, obstacles, hedge_segs, extra_r=0.0):
    x, z = pt
    for (bx0, bx1, bz0, bz1) in obstacles:
        if bx0 <= x <= bx1 and bz0 <= z <= bz1:
            return False
    for (a, b) in hedge_segs:
        dx, dz = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dz * dz
        if l2 < 1e-6:
            d = math.hypot(x - a[0], z - a[1])
        else:
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / l2))
            d = math.hypot(x - (a[0] + dx * t), z - (a[1] + dz * t))
        if d < 1.6:
            return False
    return True


def _safe_tree(sc, wx, wz, bounds, placed_trees, obstacles=(), hedge_segs=(), species="linden",
               scale=0.9, yaw=0.0, min_sep=7.6):
    p = _safe_spot(sc, wx, wz, bounds, pad_off=1.9, radius_check=1.6, obstacles=obstacles)
    if p is None:
        return False
    if not _tree_ok(p, obstacles, hedge_segs):
        return False
    for tx, tz in placed_trees:
        if math.hypot(p[0] - tx, p[1] - tz) < min_sep:
            return False
    try:
        ent = sc.add_tree(p, species=species, scale=scale, yaw_deg=yaw)
        placed_trees.append(p)
        # MapScene.register_tree omits 'species'; inject explicitly so
        # kbk.register_sector_scenes emits the real tree_<species>_lod1.glb.
        if isinstance(ent, dict):
            ent["species"] = species
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = species
        return True
    except Exception:
        return False


def _scatter_trees(sc, bounds, placed_trees, count, seed, obstacles, hedge_segs,
                   species=("oak", "linden", "birch", "conifer", "linden", "oak", "birch", "conifer", "linden", "oak"),
                   min_sep=7.6):
    rng = random.Random(seed)
    x0, x1, z0, z1 = bounds
    added = 0
    for _ in range(count * 40):
        if added >= count:
            break
        wx = rng.uniform(x0 + 4.5, x1 - 4.5)
        wz = rng.uniform(z0 + 4.5, z1 - 4.5)
        sp = species[added % len(species)]
        scv = round(rng.uniform(0.78, 1.06), 2)
        yw = round(rng.uniform(0, 360), 1)
        if _safe_tree(sc, wx, wz, bounds, placed_trees, obstacles=obstacles, hedge_segs=hedge_segs,
                      species=sp, scale=scv, yaw=yw, min_sep=min_sep):
            added += 1
    return added


def _emit_hedge_lean(sc, q0, q1, height=1.08, width=0.78, seed=311):
    """Lean organic privet hedge: buried dark foliage spine + sparse botanical leaf cards (~28 verts/m)."""
    rng = random.Random(int(seed))
    ax, az = float(q0[0]), float(q0[1])
    bx, bz = float(q1[0]), float(q1[1])
    L = math.hypot(bx - ax, bz - az) or 1.0
    ux, uz = (bx - ax) / L, (bz - az) / L
    nx, nz = -uz, ux
    n_st = max(4, int(math.ceil(L / 0.70)))
    hw = float(width) * 0.5
    spine_hw = hw * 0.55
    stats = []
    for k in range(n_st + 1):
        t = k / float(n_st)
        wx = ax + (bx - ax) * t
        wz = az + (bz - az) * t
        gy = float(sc.ground_y(wx, wz))
        stats.append((wx, wz, gy))
    # dark inner foliage spine (3 strips per segment; material is double-sided so single quads suffice)
    for k in range(n_st):
        x0, z0, g0 = stats[k]
        x1, z1, g1 = stats[k + 1]
        h0 = height * 0.86
        h1 = height * 0.86
        p_l0 = (x0 - nx * spine_hw, g0 - 0.18, z0 - nz * spine_hw)
        p_l1 = (x1 - nx * spine_hw, g1 - 0.18, z1 - nz * spine_hw)
        p_r0 = (x0 + nx * spine_hw, g0 - 0.18, z0 + nz * spine_hw)
        p_r1 = (x1 + nx * spine_hw, g1 - 0.18, z1 + nz * spine_hw)
        q_l0 = (x0 - nx * spine_hw * 0.78, g0 + h0 * 0.80, z0 - nz * spine_hw * 0.78)
        q_l1 = (x1 - nx * spine_hw * 0.78, g1 + h1 * 0.80, z1 - nz * spine_hw * 0.78)
        q_r0 = (x0 + nx * spine_hw * 0.78, g0 + h0 * 0.80, z0 + nz * spine_hw * 0.78)
        q_r1 = (x1 + nx * spine_hw * 0.78, g1 + h1 * 0.80, z1 + nz * spine_hw * 0.78)
        _emit_wquad(sc, [p_l0, p_l1, q_l1, q_l0], "BotanicalLeafDarkDE", uv_mode="away", ref_xz=(0.5 * (x0 + x1), 0.5 * (z0 + z1)))
        _emit_wquad(sc, [p_r0, p_r1, q_r1, q_r0], "BotanicalLeafDarkDE", uv_mode="away", ref_xz=(0.5 * (x0 + x1), 0.5 * (z0 + z1)))
        _emit_wquad(sc, [q_l0, q_l1, q_r1, q_r0], "BotanicalLeafDarkDE", uv_mode="up")
    # exterior leaf cards: 2 side planes + 2 angled crown cards per station
    for k, (wx, wz, gy) in enumerate(stats):
        h_cur = height * (0.95 + rng.uniform(-0.05, 0.06))
        cards = []
        side = -1.0 if (k % 2 == 0) else 1.0
        # alternating shoulder card facing outward
        lat = side * (hw * 0.58)
        cards.append((wx + nx * lat, gy + h_cur * 0.62, wz + nz * lat,
                      math.atan2(-nz * side, nx * side) + rng.uniform(-0.5, 0.5),
                      rng.uniform(-0.25, 0.25), 0.60))
        # opposite side lower card
        lat2 = -side * (hw * 0.52)
        cards.append((wx + nx * lat2, gy + h_cur * 0.36, wz + nz * lat2,
                      math.atan2(-nz * (-side), nx * (-side)) + rng.uniform(-0.5, 0.5),
                      rng.uniform(-0.30, 0.30), 0.58))
        # crown dome card (tilted near-horizontal)
        lat3 = rng.uniform(-0.35, 0.35) * width
        cards.append((wx + nx * lat3, gy + h_cur * 0.96, wz + nz * lat3,
                      rng.uniform(0, 2.0 * math.pi), math.pi * 0.5 + rng.uniform(-0.45, 0.45), 0.62))
        cards.append((wx + nx * rng.uniform(-0.3, 0.3) * width, gy + h_cur * 0.80, wz + nz * rng.uniform(-0.3, 0.3) * width,
                      rng.uniform(0, 2.0 * math.pi), rng.uniform(0.55, 1.0), 0.50))
        for (px, py, pz, yaw_c, tilt_c, sz) in cards:
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            ct, st = math.cos(tilt_c), math.sin(tilt_c)
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy, sy * 0.0 + cy, 0.0)
            v_vec = (-sy, cy * 0.94, 0.94)
            c_loc = sc.to_local(px, py, pz)
            mat_c = "BotanicalLeafMaskDE" if ((k + int(yaw_c * 10)) % 3 != 0) else "BotanicalLeafDarkDE"
            sc.add_foliage_card(c_loc, u_vec, v_vec, sz * 0.58, sz * 0.52, mat_name=mat_c)
    # end caps (2 vertical cards per face to close ends cleanly)
    for (end_idx, sgn) in ((0, -1.0), (n_st, 1.0)):
        wx, wz, gy = stats[end_idx]
        for frac in (-0.30, 0.30):
            for tier in (0.36, 0.74):
                ex = wx + ux * sgn * 0.08 + nx * frac * width
                ez = wz + uz * sgn * 0.08 + nz * frac * width
                ey = gy + height * tier
                yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.4, 0.4)
                cy, sy = math.cos(yaw_c), math.sin(yaw_c)
                ct, st = math.cos(rng.uniform(-0.3, 0.3)), math.sin(rng.uniform(-0.3, 0.3))
                u_vec = (cy * ct, sy * ct, st)
                v_vec = (-sy, cy * 0.94, 0.94)
                c_loc = sc.to_local(ex, ey, ez)
                sc.add_foliage_card(c_loc, u_vec, v_vec, 0.34, 0.30, mat_name="BotanicalLeafMaskDE")
    return True


def _safe_hedge(sc, pts, bounds, obstacles, seed, height=1.08, width=0.78):
    (a, b) = pts[0], pts[1]
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    x0b, x1b, z0b, z1b = bounds
    for off in (0.0, 1.0, -1.0, 1.8, -1.8, 2.6, -2.6, 3.6, -3.6, 4.8, -4.8, 6.0, -6.0):
        q0 = (a[0] + nx * off, a[1] + nz * off)
        q1 = (b[0] + nx * off, b[1] + nz * off)
        ok = True
        nst = max(3, int(math.ceil(L / 1.6)))
        for k in range(nst + 1):
            t = k / float(nst)
            mx, mz = q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t
            if not (x0b + 2.2 <= mx <= x1b - 2.2 and z0b + 2.2 <= mz <= z1b - 2.2):
                ok = False
                break
            for lat in (-1.05, -0.65, -0.35, 0.0, 0.35, 0.65, 1.05):
                px, pz = mx + nx * lat, mz + nz * lat
                if sc.is_asphalt(px, pz):
                    ok = False
                    break
                if any(bx0 <= px <= bx1 and bz0 <= pz <= bz1 for (bx0, bx1, bz0, bz1) in obstacles):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            try:
                _emit_hedge_lean(sc, q0, q1, height=height, width=width, seed=seed)
                return (q0, q1)
            except Exception:
                return None
    return None


def _sidewalk_band_ok(sc, q0, q1, nx, nz, width, bounds, avoid_bboxes):
    x0, x1, z0, z1 = bounds
    dx, dz = q1[0] - q0[0], q1[1] - q0[1]
    L = math.hypot(dx, dz)
    if L < 6.0:
        return False
    tx, tz = dx / L, dz / L
    offs = (0.0, 0.06, 0.16, 0.38, 1.0, 1.5, width + 0.25)
    n_st = max(3, int(math.ceil(L / 3.0)))
    for k in range(n_st + 1):
        t = k / float(n_st)
        bx, bz = q0[0] + dx * t, q0[1] + dz * t
        exts = (-0.28, 0.0, 0.28) if k in (0, n_st) else (0.0,)
        for ext in exts:
            ux, uz = bx + tx * ext, bz + tz * ext
            for off in offs:
                px, pz = ux + nx * off, uz + nz * off
                if not (x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2):
                    return False
                if sc.is_asphalt(px, pz):
                    return False
                for (ax0, ax1, az0, az1, poly) in avoid_bboxes:
                    if ax0 - 0.2 <= px <= ax1 + 0.2 and az0 - 0.2 <= pz <= az1 + 0.2:
                        if _point_in_poly((px, pz), poly):
                            return False
    return True


def _validate_dense_sidewalk(sc, dense, sgn, width, bounds, avoid_bboxes, max_step=0.014):
    """Reproduce mapkit add_sidewalk profile exactly; verify anti-wave step, bounds, asphalt & buildings."""
    x0b, x1b, z0b, z1b = bounds
    try:
        prof = smooth_road_edge_y(sc.fsb, dense, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
    except Exception:
        return False
    p_xz = prof["pts_xz"]
    normals = _polyline_normals(p_xz)
    n = len(p_xz)
    if n < 2:
        return False
    y_top = prof["y_top"].copy()
    g_band = np.zeros(n, dtype=np.float64)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        vals = []
        for d in (0.0, 0.08, 0.16, 0.30):
            px, pz = wx + nx * d, wz + nz * d
            if not (x0b + 1.8 <= px <= x1b - 1.8 and z0b + 1.8 <= pz <= z1b - 1.8):
                return False
            if sc.is_asphalt(px, pz):
                return False
            try:
                vals.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
            except Exception:
                vals.append(float(sc.fsb.hgt_at(px, pz)))
        g_band[i] = max(vals)
    y_target = np.maximum(y_top, g_band + 0.036)
    if float(np.max(y_target - y_top)) > 1e-4:
        s_arr = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
        ys = np.interp(s_arr, s_arr, y_target)
        y_sm = ys.copy()
        for _ in range(3):
            y_sm = 0.25 * np.roll(y_sm, 1) + 0.5 * y_sm + 0.25 * np.roll(y_sm, -1)
            y_sm[0] = y_target[0]
            y_sm[-1] = y_target[-1]
            y_sm = np.maximum(y_sm, g_band + 0.035)
        y_top = y_sm
    ups = np.abs(np.diff(y_top))
    if len(ups) and float(np.max(ups)) > max_step:
        return False
    # Audit-equivalent 1.0 m longitudinal bin check (step <= 0.04 m, curvature <= 0.08 1/m)
    s_all = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
    nb = max(1, int(math.ceil(float(s_all[-1]) / 1.0)) + 1)
    bins = {}
    for i in range(n):
        b = int(math.floor(s_all[i]))
        bins.setdefault(b, []).append(float(y_top[i]))
    if len(bins) >= 2:
        by = [float(np.median(bins[k])) for k in sorted(bins.keys())]
        for k in range(len(by) - 1):
            if abs(by[k + 1] - by[k]) > 0.027:
                return False
        for k in range(1, len(by) - 1):
            d2 = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 4.0
            if d2 > 0.048:
                return False
    # Audit-equivalent PCA-axis curb check (matches audit_kassel_sector Gate 6d)
    xzc = p_xz - p_xz.mean(axis=0)
    cov = xzc.T @ xzc
    try:
        evals, evecs = np.linalg.eigh(cov)
        axis = evecs[:, -1]
        u = xzc @ axis
        span_u = float(u.max() - u.min())
        if span_u >= 3.0:
            nb2 = max(1, int(math.ceil(span_u / 1.0)) + 1)
            u0 = float(u.min())
            bins_u = {}
            for i in range(n):
                b = int(math.floor((float(u[i]) - u0) / 1.0))
                bins_u.setdefault(b, []).append(float(y_top[i]))
            by_u = [float(np.median(bins_u[k])) for k in sorted(bins_u.keys())]
            if len(by_u) >= 2:
                for k in range(len(by_u) - 1):
                    if abs(by_u[k + 1] - by_u[k]) > 0.032:
                        return False
                for k in range(1, len(by_u) - 1):
                    d2u = 2.0 * abs((by_u[k + 1] - by_u[k]) - (by_u[k] - by_u[k - 1])) / 4.0
                    if d2u > 0.065:
                        return False
    except Exception:
        pass
    # full band footprint check (curb, gutter, paver, outer edge)
    band_offs = (0.0, 0.08, 0.16, 0.38, 0.9, 1.4, width, width + 0.25)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        for off in band_offs:
            px, pz = wx + nx * off, wz + nz * off
            if not (x0b + 1.6 <= px <= x1b - 1.6 and z0b + 1.6 <= pz <= z1b - 1.6):
                return False
            if sc.is_asphalt(px, pz):
                return False
            for (ax0, ax1, az0, az1, poly) in avoid_bboxes:
                if ax0 - 0.2 <= px <= ax1 + 0.2 and az0 - 0.2 <= pz <= az1 + 0.2:
                    if _point_in_poly((px, pz), poly):
                        return False
    return True


def _near_curb_pts(q0, q1, curb_pts, sep=2.4):
    if not curb_pts:
        return False
    import numpy as _np
    arr = _np.asarray(curb_pts, dtype=_np.float64)
    mx, mz = 0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1])
    exts = _np.array([[q0[0], q0[1]], [q1[0], q1[1]], [mx, mz]], dtype=_np.float64)
    d2 = ((exts[:, None, 0] - arr[None, :, 0]) ** 2 + (exts[:, None, 1] - arr[None, :, 1]) ** 2)
    return float(d2.min()) < sep * sep


def _add_smart_sidewalk(sc, p0, p1, bounds, width, avoid_bboxes, curb_pts, ds=0.80):
    """Grade-adaptive anti-wave sidewalk: tries 0.80 m on flat ground, falling back to
    0.55 m / 0.35 m on steep hillside corridors, and widens scan offsets for clear space."""
    x0b, x1b, z0b, z1b = bounds
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 7.0:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    widths = [width]
    if width > 1.55:
        widths.append(1.60)
    for sgn in (1.0, -1.0):
        for di in range(4, 30):
            d = di * 0.5
            q0 = (p0[0] + nx * sgn * d, p0[1] + nz * sgn * d)
            q1 = (p1[0] + nx * sgn * d, p1[1] + nz * sgn * d)
            if not all(x0b + 2.6 <= q[0] <= x1b - 2.6 and z0b + 2.6 <= q[1] <= z1b - 2.6 for q in (q0, q1)):
                continue
            if _near_curb_pts(q0, q1, curb_pts, sep=2.4):
                continue
            for w_try in widths:
                mx, mz = 0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1])
                quick_ok = True
                for off in (0.0, 0.38, 1.2, w_try + 0.25):
                    if sc.is_asphalt(mx + nx * sgn * off, mz + nz * sgn * off):
                        quick_ok = False
                        break
                if not quick_ok:
                    continue
                if not _sidewalk_band_ok(sc, q0, q1, nx * sgn, nz * sgn, w_try, bounds, avoid_bboxes):
                    continue
                for ds_try in (ds, 0.55, 0.35):
                    n = max(2, int(math.ceil(L / ds_try)) + 1)
                    dense = [(q0[0] + (q1[0] - q0[0]) * k / float(n - 1),
                              q0[1] + (q1[1] - q0[1]) * k / float(n - 1)) for k in range(n)]
                    if not _validate_dense_sidewalk(sc, dense, sgn, w_try, bounds, avoid_bboxes):
                        continue
                    try:
                        prof = sc.add_sidewalk(dense, side=sgn, width=w_try, curb_h=0.12,
                                               paver="concrete_block_de", sett_gutter=0.22, guard_asphalt=False)
                        for pp in prof["pts_xz"]:
                            curb_pts.append((float(pp[0]), float(pp[1])))
                        return True
                    except Exception as e:
                        print(f"  [sidewalk warn] {e}")
                        break
    return False


def _auto_zebra_span(sc, wx, wz, width=2.7, margin=0.25):
    """Snap to nearest asphalt on the road corridor, detect the true road axis,
    and return a perpendicular crossing span (p0, p1) that lies fully on asphalt."""
    cx, cz = float(wx), float(wz)
    if not sc.is_asphalt(cx, cz):
        best = None
        for r in range(1, 44):
            for k in range(24):
                a = k * math.pi / 12.0
                x, z = cx + r * 0.25 * math.cos(a), cz + r * 0.25 * math.sin(a)
                if sc.is_asphalt(x, z):
                    best = (x, z)
                    break
            if best is not None:
                break
        if best is None:
            return None
        cx, cz = best
    best_sol = None
    for deg in range(0, 180, 5):
        a = math.radians(deg)
        tx, tz = math.cos(a), math.sin(a)
        p = 0.0
        while p < 40.0 and sc.is_asphalt(cx + tx * (p + 0.25), cz + tz * (p + 0.25)):
            p += 0.25
        n = 0.0
        while n < 40.0 and sc.is_asphalt(cx - tx * (n + 0.25), cz - tz * (n + 0.25)):
            n += 0.25
        span = p + n
        if span < 8.0:
            continue
        nx2, nz2 = -tz, tx

        def valid_side(sign):
            d = 0.0
            while d < 22.0:
                nd = d + 0.2
                ok = True
                for so in (-width * 0.5, -width * 0.25, 0.0, width * 0.25, width * 0.5):
                    if not sc.is_asphalt(cx + nx2 * sign * nd + tx * so, cz + nz2 * sign * nd + tz * so):
                        ok = False
                        break
                if not ok:
                    break
                d = nd
            return d

        vp = valid_side(1.0)
        vn = valid_side(-1.0)
        vspan = vp + vn
        if vspan < 3.2:
            continue
        score = (round(span, 1), -round(vspan, 1))
        if best_sol is None or score > best_sol[0]:
            best_sol = (score, deg, tx, tz, nx2, nz2, vp, vn, span)
    if best_sol is None:
        return None
    _, deg, tx, tz, nx2, nz2, vp, vn, span = best_sol
    if vp + vn <= 2.0 * margin + 0.8:
        return None
    p0 = (cx - nx2 * max(0.25, vn - margin), cz - nz2 * max(0.25, vn - margin))
    p1 = (cx + nx2 * max(0.25, vp - margin), cz + nz2 * max(0.25, vp - margin))
    return p0, p1, deg, vp + vn


def _add_auto_zebra(sc, wx, wz, width=2.7, margin=0.25):
    res = _auto_zebra_span(sc, wx, wz, width=width, margin=margin)
    if res is None and width > 1.8:
        res = _auto_zebra_span(sc, wx, wz, width=1.8, margin=0.16)
    if res is None:
        return 0
    p0, p1, deg, vspan = res
    return _add_rm_zebra(sc, p0, p1, width=width if vspan >= 5.0 else max(1.7, min(width, vspan - 1.1)))


def _add_rm_zebra(scene, p0, p1, width=2.8, bar_w=0.45, gap=0.45):
    """Flush RM_ZebraStripeDE crosswalk, per-vertex road-conformed (+0.018 m)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    margin = 0.25
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    if n_bars <= 0:
        return 0
    pitch = usable / float(n_bars)
    placed = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.5), min(L - 0.02, uc + bar_w * 0.5)
        va, vb = -W * 0.5, W * 0.5
        w_pts = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        if not all(scene.is_asphalt(wx, wz) for wx, wz in w_pts):
            continue
        l_pts = []
        wy_vals = []
        try:
            for wx, wz in w_pts:
                ry = scene.fsb.surface_y(wx, wz, mode="road")
                wy_vals.append(ry + 0.018)
                l_pts.append(scene.to_local(wx, ry + 0.018, wz))
        except Exception:
            continue
        # Levitation guard: skip bar if any footprint/bbox corner max_ground sits > 0.04 m below bar bottom
        lo_y = min(wy_vals)
        xs_b = [p[0] for p in w_pts]
        zs_b = [p[1] for p in w_pts]
        g_pts = list(w_pts) + [
            (min(xs_b), min(zs_b)), (min(xs_b), max(zs_b)),
            (max(xs_b), min(zs_b)), (max(xs_b), max(zs_b)),
        ]
        try:
            g_min = min(scene.fsb.surface_y(float(gx), float(gz), mode="max_ground") for gx, gz in g_pts)
        except Exception:
            g_min = lo_y - 0.02
        if lo_y - g_min > 0.040:
            continue
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        placed += 1
    return placed


def _clear_spot(sc, wx, wz, bounds, clear_r=2.2):
    x0, x1, z0, z1 = bounds
    if not (x0 + 2.5 <= wx <= x1 - 2.5 and z0 + 2.5 <= wz <= z1 - 2.5):
        return False
    if sc.is_asphalt(wx, wz):
        return False
    for a in range(8):
        ang = a * math.pi / 4.0
        for rr in (0.55 * clear_r, clear_r):
            if sc.is_asphalt(wx + rr * math.cos(ang), wz + rr * math.sin(ang)):
                return False
    return True


def _safe_lamp_row(sc, pts_xz, bounds, obstacles=(), style="de_galv_led", min_dedup_m=14.0, height=8.2):
    safe_pts = []
    for wx, wz in pts_xz:
        best = None
        cands = [(wx, wz)]
        for r in (1.6, 2.8, 4.2, 6.0, 8.2, 10.5):
            for k in range(12):
                ang = k * math.pi / 6.0
                cands.append((wx + r * math.cos(ang), wz + r * math.sin(ang)))
        for cx, cz in cands:
            if not _clear_spot(sc, cx, cz, bounds, 2.2):
                continue
            if any(bx0 <= cx <= bx1 and bz0 <= cz <= bz1 for (bx0, bx1, bz0, bz1) in obstacles):
                continue
            try:
                ys = [sc.fsb.hgt_at(cx + ddx, cz + ddz)
                      for ddx, ddz in ((0, 0), (2.0, 0), (-2.0, 0), (0, 2.0), (0, -2.0))]
                if max(ys) - min(ys) > 1.25:
                    continue
            except Exception:
                continue
            best = (round(cx, 2), round(cz, 2))
            break
        if best is not None:
            if not any(math.hypot(best[0] - sx, best[1] - sz) < min_dedup_m for sx, sz in safe_pts):
                safe_pts.append(best)
    placed = 0
    for px, pz in safe_pts:
        try:
            r = sc.add_lamp_row([(px, pz), (px + 0.02, pz + 0.02)], spacing=1.0,
                                style=style, min_dedup_m=min_dedup_m, height=height)
            if r:
                placed += 1
        except Exception:
            pass
    return placed


# ---------------------------------------------------------------------------
# Building style + generic building builder
# ---------------------------------------------------------------------------

def _pick_style(bld, idx, is_big, is_low, roof):
    ap = float(bld.get("area_m2") or 0.0)
    if is_low:
        wall = ["plaster_grey_de", "concrete_conc", "brick_sand_de"][idx % 3]
        return wall, "roof_slate_de"
    if is_big:
        wall = BIG_WALLS[(idx + int(abs(float(bld.get("cx") or 0.0))) // 7) % len(BIG_WALLS)]
        return wall, ("roof_metal_de" if ap >= 600.0 else "roof_slate_de")
    hsh = (idx * 7 + int(round(abs(float(bld.get("cx") or 0.0)) * 0.7)) + int(round(abs(float(bld.get("cz") or 0.0)) * 0.3))) % len(RES_WALLS)
    wall = RES_WALLS[hsh]
    rh = (idx * 5 + int(round(abs(float(bld.get("cx") or 0.0)) * 0.37))) % 20
    if rh < 11:
        roof_mat = "roof_clay_de"
    elif rh < 18:
        roof_mat = "roof_slate_de"
    else:
        roof_mat = "roof_clay_de"
    return wall, roof_mat


def _build_fast_building(sc, bld, bounds, idx, block_key, landmark_polys, placed_fps, placed_bboxes, is_infill=False):
    """LoD2/OSM-matched 4-sided-side fenestrated building with lean verts + Cycle 4 articulation."""
    raw_poly = bld.get("polygon_world") or []
    if len(raw_poly) < 3:
        return None
    poly = _clean_poly(raw_poly, eps=0.30, max_pts=10)
    if len(poly) < 3:
        return None
    name = (bld.get("name") or "").strip()
    shop_name = (bld.get("shop_name") or "").strip()
    if name in ("Rohloff AG", "Juette GmbH", "ALDI Nord"):
        return None
    ap_orig = abs(_poly_area(poly))
    if ap_orig < (8.0 if is_infill else 18.0):
        return None
    for lp in landmark_polys:
        if _poly_intersects(poly, lp):
            return None
    btype = (bld.get("building_type") or "").lower()
    cx0 = float(bld.get("cx") or _poly_centroid(poly)[0])
    cz0 = float(bld.get("cz") or _poly_centroid(poly)[1])
    h_total = max(3.4, min(28.0, float(bld.get("height_m") or 9.5)))
    is_low = is_infill or h_total < 5.5 or btype in ("garage", "garages")
    is_workshop = (not is_infill) and any(k in name.lower() for k in ("tischlerei", "restaurierung"))
    is_big = (not is_low) and (ap_orig >= 260.0 or btype in ("retail", "commercial", "industrial", "warehouse", "apartments") and ap_orig >= 200.0 or h_total >= 15.0)
    if is_workshop:
        is_big = False

    avoid = list(landmark_polys) + (list(placed_fps) if is_infill else [])
    fp = None
    roof = "flat"
    m_len, m_wid = 12.0, 10.0

    if (not is_infill) and (not is_big) and (not is_low):
        try:
            corners, m = kbk.oriented_rect_from_poly(poly)
            fac0 = min(0.98, max(0.58, math.sqrt(ap_orig / max(m["area"], 1.0))))
            rcx, rcz = m["cx"], m["cz"]
            for fac in (fac0, fac0 * 0.93, fac0 * 0.86):
                rect = [(rcx + (p[0] - rcx) * fac, rcz + (p[1] - rcz) * fac) for p in corners]
                if _rect_clear(sc, rect, bounds, pad=0.55, margin=1.6, avoid=avoid):
                    fp = _ensure_ccw_pts(rect)
                    roof = "hip" if ((idx * 5 + int(abs(cx0) * 0.5)) % 5 == 0) else "gable"
                    m_len = m["length"] * fac
                    m_wid = m["width"] * fac
                    break
        except Exception:
            fp = None

    if fp is None:
        # Fallback: try hull_world if polygon fails clearance (e.g. malformed multipolygon)
        hull = bld.get("hull_world") or []
        if len(hull) >= 3:
            hp = _clean_poly(hull, eps=0.30, max_pts=10)
            if len(hp) >= 3 and abs(_poly_area(hp)) >= (8.0 if is_infill else 15.0):
                fp = _safe_footprint(sc, hp, bounds, min_area=(8.0 if is_infill else 15.0),
                                     pad=(0.42 if is_infill else 0.45), avoid=avoid)
        if fp is None:
            return None
        if len(fp) > 10:
            fp = fp[:10]
        if roof != "flat":
            roof = "flat"
        xs = [p[0] for p in fp]; zs = [p[1] for p in fp]
        m_len = max(xs) - min(xs)
        m_wid = max(zs) - min(zs)
        if len(fp) != 4:
            roof = "flat"
    if is_big or is_low:
        roof = "flat"
    if is_workshop:
        roof = "flat"
    if len(fp) != 4:
        roof = "flat"

    # floors / heights
    if roof == "flat":
        roof_add = 0.55
        if is_low:
            floors = 1
            # Cycle 4: cap true shed/garage height (LoD2 fallback often carries 10.65 m default)
            floor_h = max(2.30, min(3.05, h_total - 0.65 - 0.35))
            h_total = min(h_total, 0.65 + floor_h + roof_add)
        else:
            fh0 = 3.05 if h_total > 15.0 else 2.95
            floors = max(1, min(7, int(round((h_total - 0.65 - roof_add) / fh0))))
            floor_h = max(2.65, (h_total - 0.65 - roof_add) / float(floors))
    else:
        short = max(4.0, min(m_len, m_wid))
        roof_add = min(3.3, max(1.6, short * (0.28 if roof == "hip" else 0.30)))
        fh0 = 2.95 if h_total > 8.0 else 2.80
        floors = max(1, min(5, int(round((h_total - 0.65 - roof_add) / fh0))))
        floor_h = max(2.55, (h_total - 0.65 - roof_add) / float(floors))

    wall_mat, roof_mat = _pick_style(bld, idx, is_big, is_low, roof)
    try:
        bld_h = sc.add_building(
            footprint_xz=fp,
            floors=floors,
            floor_h=round(floor_h, 3),
            roof=roof,
            roof_mat=roof_mat,
            wall_mat=wall_mat,
            plinth_h=0.65,
            mask=False,
            collider=True,
            name=f"{block_key}_b{idx:03d}",
        )
    except Exception as e:
        print(f"  [bld fail] {block_key} {idx}: {e}")
        return None

    placed_fps.append(fp)
    bx0, bx1, bz0, bz1 = _poly_bbox(fp)
    placed_bboxes.append((bx0, bx1, bz0, bz1))

    n_edges = len(fp)
    cx, cz = _poly_centroid(fp)
    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    plinth_top = bld_h.plinth_top_y
    eave = bld_h.eave_y
    _is_com = btype in ("retail", "commercial", "industrial", "warehouse") or bool(shop_name)
    is_hillside_home = (not is_big) and (not is_low) and (not is_workshop) and (not _is_com) and (ap_orig >= 45.0)

    def face_ground(fr, u, d=0.65):
        wx, wz = _face_xz(fr, u, d)
        return sc.ground_y(wx, wz)

    # doors / workshop sign / commercial shed accent & pilasters
    door_done = set()
    shop_sign_emitted = False
    if is_workshop:
        fr_m = bld_h.faces[str(main_edge)]
        Lm = fr_m["L"]
        sign_txt = "TISCHLEREI PANCL" if "pancl" in name.lower() else "RESTAURIERUNG"
        sign_key = _sign_for(sc, sign_txt)
        gmax = max(face_ground(fr_m, u, 0.8) for u in (Lm * 0.2, Lm * 0.5, Lm * 0.8))
        y_door = gmax + 0.12
        _emit_rollup_door(sc, fr_m, Lm * 0.38, y_door, width=3.0, height=max(2.3, min(3.0, floor_h - 0.5)), bollards=False)
        _emit_sign_fascia(sc, fr_m, Lm * 0.5, min(11.0, Lm * 0.55), eave - 1.55, 1.15, sign_key)
        door_done.add((main_edge, Lm * 0.38))
        shop_sign_emitted = True
    elif (not is_low) and edge_lens[1][1] >= 4.6:
        fr_d = bld_h.faces[str(second_edge)]
        Ld = fr_d["L"]
        uc_d = min(Ld - 1.2, max(1.2, Ld * 0.30))
        gz_d = face_ground(fr_d, uc_d, 0.55)
        if abs(gz_d - plinth_top) <= 0.85:
            y_d = max(plinth_top + 0.05, gz_d + 0.06)
            if y_d + 2.25 <= eave - 0.10:
                _emit_lean_door(sc, fr_d, uc_d, y_d, frame_mat=(frame_mat if idx % 3 else "DarkMetalFrameDE"),
                                door_mat="plinth_dark_de", canopy=(idx % 2 == 0))
                door_done.add((second_edge, uc_d))
                if is_hillside_home and idx % 2 == 0:
                    # Concrete entry step pad + low porch canopy posts
                    _emit_face_box(sc, fr_d, uc_d - 0.85, uc_d + 0.85, max(plinth_top - 0.14, gz_d - 0.05),
                                   max(plinth_top + 0.04, gz_d + 0.07), 0.0, 0.72, "concrete_conc")

    # Cycle 4 commercial shed / named shop articulation (Wohnwagen Becker / CarExpert)
    bid = str(bld.get("id") or "")
    if (not is_low) and (not is_hillside_home) and (not is_workshop) and bid in SHOP_SIGNS:
        fr_m = bld_h.faces[str(main_edge)]
        Lm = fr_m["L"]
        txt, bg, fg = SHOP_SIGNS[bid]
        sign_key = _sign_for(sc, txt)
        _emit_sign_fascia(sc, fr_m, Lm * 0.5, min(12.0, Lm * 0.55), eave - 1.80, 1.28, sign_key)
        # shopfront glazing band on ground floor main facade
        g0 = max(face_ground(fr_m, Lm * 0.5, 0.6) + 0.25, plinth_top + 0.18)
        g1 = min(eave - 2.05, g0 + 2.45)
        if g1 - g0 >= 1.7 and Lm >= 8.0:
            _emit_storefront(sc, fr_m, Lm * 0.14, Lm * 0.86, g0, g1)
        shop_sign_emitted = True
    elif (not is_low) and (not is_hillside_home) and (not is_workshop) and (not is_big) and ap_orig >= 80.0 and idx % 3 == 0:
        # Small commercial hall / warehouse decorative pilasters + horizontal fascia band
        for ei in range(n_edges):
            fr = bld_h.faces[str(ei)]
            L = fr["L"]
            if L < 6.0:
                continue
            _emit_face_quad(sc, fr, 0.0, L, eave - 0.44, eave - 0.14, 0.055, "RibLightGrayDE")
            n_pil = max(2, int(L / 4.5))
            for k in range(n_pil + 1):
                u = 0.25 + (L - 0.5) * k / float(n_pil)
                _emit_face_quad(sc, fr, u - 0.11, u + 0.11, plinth_top + 0.15, eave - 0.46, 0.05, "RibLightGrayDE")

    # windows on every face
    shutter_mat = "ShutterGreyDE" if (idx % 2 == 0) else "ShutterWarmDE"
    balcony_done = False
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.2:
            continue
        is_main = (ei == main_edge)
        doors_here = [uc for (e_i, uc) in door_done if e_i == ei]
        if is_low:
            # garage / shed: roll-up door on main face, lintel band, side windows/doors
            if is_main and (L >= 4.2) and not doors_here:
                gmax = max(face_ground(fr, u, 0.6) for u in (L * 0.3, L * 0.5, L * 0.7))
                y0 = max(plinth_top + 0.02, gmax + 0.05)
                _emit_rollup_door(sc, fr, L * 0.5, y0, width=min(2.55, L * 0.5), height=min(2.05, floor_h - 0.30),
                                  bollards=False)
                _emit_face_quad(sc, fr, 0.15, L - 0.15, eave - 0.32, eave - 0.08, 0.065, "RibLightGrayDE")
            else:
                nb = 1 if L < 8.0 else 2
                usable = max(1.0, L - 1.6)
                ww = min(1.10, usable / nb * 0.42)
                wh = min(1.00, max(0.6, floor_h - 0.82))
                for b in range(nb):
                    uc = 0.8 + usable * (b + 0.5) / nb
                    gz = face_ground(fr, uc, 0.6)
                    wy0 = max(plinth_top + 0.50, gz + 0.78)
                    top = min(plinth_top + floor_h - 0.16, eave - 0.16)
                    if wy0 + 0.55 > top:
                        continue
                    _emit_window(sc, fr, uc, wy0, ww, min(wh, top - wy0), frame_mat, style="simple")
                if L >= 6.0 and idx % 2 == 0:
                    _emit_face_quad(sc, fr, 0.15, L - 0.15, eave - 0.32, eave - 0.08, 0.065, "RibLightGrayDE")
            continue
        if is_big:
            bay_w = 10.5 if is_main else 12.5
            max_bays = 3 if is_main else 2
            usable = max(1.0, L - 1.8)
            nb = max(1, min(max_bays, int(round(usable / bay_w))))
            ww = min(3.2, usable / nb * 0.62)
            wh = min(1.75, max(0.8, floor_h - 1.15))
            for fl in range(floors):
                band0 = plinth_top + fl * floor_h
                band1 = band0 + floor_h
                for b in range(nb):
                    uc = 0.9 + usable * (b + 0.5) / nb
                    if fl == 0 and any(abs(uc - duc) < 2.0 for duc in doors_here):
                        continue
                    gz = face_ground(fr, uc, 0.65)
                    wy0 = max(band0 + 0.72, gz + 1.15)
                    top = min(band1 - 0.20, eave - 0.20)
                    if wy0 + 0.60 > top:
                        continue
                    _emit_window(sc, fr, uc, wy0, ww, min(wh, top - wy0), frame_mat, style="ribbon")
            if is_main and L >= 10.0 and idx % 2 == 0:
                # Industrial loading/corner accent vertical trims
                for u in (0.35, L - 0.35):
                    _emit_face_quad(sc, fr, u - 0.14, u + 0.14, plinth_top + 0.15, eave - 0.25, 0.065, "RibDarkGrayDE")
            continue
        # residential / small commercial
        bay_w = 5.0 if is_main else 6.8
        max_bays = 3 if is_main else 2
        usable = max(1.0, L - 1.7)
        nb = max(1, min(max_bays, int(round(usable / bay_w))))
        ww = min(1.28 if is_main else 1.06, usable / nb * 0.46)
        wh = min(1.42, max(0.62, floor_h - 1.02))
        if wh < 0.58:
            continue
        # Cycle 4: hillside home balconies on upper floor of main facade
        bal_uc = None
        if is_hillside_home and is_main and floors >= 2 and (not balcony_done) and (idx % 6 == 1) and L >= 6.2 and not shop_sign_emitted:
            bal_uc = 0.85 + usable * 0.5
            fl_bal = 1
            y_bal_floor = plinth_top + fl_bal * floor_h
            _emit_small_balcony(sc, fr, bal_uc, y_bal_floor + 0.06, width=min(2.35, usable * 0.56), depth=0.72)
            balcony_done = True
            # French balcony door glazing
            _emit_face_quad(sc, fr, bal_uc - 0.45, bal_uc + 0.45, y_bal_floor + 0.08, y_bal_floor + min(1.98, floor_h - 0.25),
                            0.032, "THA7WindowAtlasDE", uv_rect=(0.06, 0.06, 0.46, 0.94))
        for fl in range(floors):
            band0 = plinth_top + fl * floor_h
            band1 = band0 + floor_h
            for b in range(nb):
                uc = 0.85 + usable * (b + 0.5) / nb
                if fl == 0 and any(abs(uc - duc) < 0.95 for duc in doors_here):
                    continue
                if bal_uc is not None and fl == 1 and abs(uc - bal_uc) < 0.95:
                    continue
                gz = face_ground(fr, uc, 0.65)
                wy0 = max(band0 + 0.78, gz + 0.82)
                top = min(band1 - 0.20, eave - 0.20)
                if wy0 + 0.60 > top:
                    continue
                wstyle = "casement" if (is_main and fl == 0) else "simple"
                wh_use = min(wh, top - wy0)
                _emit_window(sc, fr, uc, wy0, ww, wh_use, frame_mat, style=wstyle)
                # Cycle 4: louvred shutters on hillside homes (main & second faces; lean budget filter)
                if is_hillside_home and (is_main or ei == second_edge) and not shop_sign_emitted and (idx % 3 != 2):
                    _emit_window_shutters(sc, fr, uc, wy0, ww, wh_use, shutter_mat)

    # roof clutter / skylights / standing seam ribs / Cycle 4 dormers & hillside gable vents
    deck_y = eave + 0.16
    if roof == "flat":
        if is_low and ap_orig >= 22.0 and idx % 2 == 0:
            # Roof edge metal coping/vent on larger garage sheds
            _emit_face_box(sc, bld_h.faces[str(main_edge)], 0.5, min(2.6, bld_h.faces[str(main_edge)]["L"] * 0.4),
                           deck_y + 0.02, deck_y + 0.38, -1.6, -0.9, "GalvSteelDE")
        if ap_orig >= 200.0:
            if _point_in_poly((cx, cz), fp):
                _add_world_box(sc, cx - 1.15, cx + 1.15, deck_y - 0.02, deck_y + 0.88, cz - 0.85, cz + 0.85,
                               "plaster_grey_de")
        if ap_orig >= 500.0:
            fr_m = bld_h.faces[str(main_edge)]
            Lm = fr_m["L"]
            W_est = max(6.0, min(40.0, ap_orig / max(Lm, 1.0)))
            for k, frac in enumerate((0.38, 0.62)):
                u_a, u_b = Lm * 0.15, Lm * 0.85
                d_c = -W_est * frac
                corners = [_face_xz(fr_m, u_a, d_c), _face_xz(fr_m, u_b, d_c),
                           _face_xz(fr_m, u_b, d_c + 1.15), _face_xz(fr_m, u_a, d_c + 1.15)]
                if all(_point_in_poly(p, fp) for p in corners):
                    _world_hquad(sc, corners, deck_y + 0.035, "THA7WindowAtlasDE",
                                 uv_rect=(0.05, 0.05, 0.45, 0.95))
            if ap_orig >= 800.0:
                for k in range(5):
                    d_c = -W_est * (0.20 + 0.15 * k)
                    corners = [_face_xz(fr_m, Lm * 0.1, d_c), _face_xz(fr_m, Lm * 0.9, d_c),
                               _face_xz(fr_m, Lm * 0.9, d_c + 0.11), _face_xz(fr_m, Lm * 0.1, d_c + 0.11)]
                    if all(_point_in_poly(p, fp) for p in corners):
                        _world_hquad(sc, corners, deck_y + 0.045, "RoofMetalLightDE", meter_uv=True)
                _emit_roof_solar_bank(sc, fr_m, Lm * 0.26, Lm * 0.74, -W_est * 0.455, -W_est * 0.545,
                                      deck_y + 0.05, fp=fp, panels=3, tilt=0.26)
        # Cycle 5: extra megahall rooftop chillers, exhaust flues, roof hatches & PV banks
        if (not is_low) and ap_orig >= 420.0:
            fr_m = bld_h.faces[str(main_edge)]
            Lm = fr_m["L"]
            W_est = max(6.0, min(40.0, ap_orig / max(Lm, 1.0)))
            hvac_specs = (
                (0.16, 0.24, 2.2, 1.5, 1.02, "plaster_grey_de"),
                (0.80, 0.24, 1.8, 1.4, 0.88, "RibLightGrayDE"),
                (0.22, 0.70, 2.4, 1.6, 1.10, "plaster_grey_de"),
                (0.76, 0.68, 1.6, 1.3, 0.82, "RibLightGrayDE"),
            )
            nh = 0
            for k, (fu, fd, hx, hz, hh, hm) in enumerate(hvac_specs):
                if (k + idx) % 2 == 1 and ap_orig < 650.0:
                    continue
                u_a = Lm * fu - hx * 0.5
                u_b = Lm * fu + hx * 0.5
                d_a = -W_est * fd
                d_b = d_a - hz
                corners_r = [_face_xz(fr_m, u_a, d_a), _face_xz(fr_m, u_b, d_a),
                             _face_xz(fr_m, u_b, d_b), _face_xz(fr_m, u_a, d_b)]
                if not all(_point_in_poly(p, fp) for p in corners_r):
                    continue
                _emit_face_box(sc, fr_m, u_a, u_b, deck_y - 0.02, deck_y + hh, d_a, d_b, hm)
                # dark intake louver strip on the front panel of each chiller
                _emit_face_quad(sc, fr_m, u_a + 0.16, u_b - 0.16, deck_y + 0.18, deck_y + hh - 0.14,
                                d_a + 0.018 if d_a < -0.001 else d_a - 0.018, "RibDarkGrayDE")
                nh += 1
                if nh >= 3:
                    break
            # slim vertical stainless exhaust flue + rain cap (2 per megahall)
            for k, (fu, fd) in enumerate(((0.36, 0.50), (0.64, 0.46))):
                if k == 1 and ap_orig < 700.0:
                    continue
                wu, wd = _face_xz(fr_m, Lm * fu, -W_est * fd)
                if not _point_in_poly((wu, wd), fp):
                    continue
                _add_world_box(sc, wu - 0.16, wu + 0.16, deck_y - 0.02, deck_y + 1.35, wd - 0.16, wd + 0.16, "GalvSteelDE")
                _add_world_box(sc, wu - 0.23, wu + 0.23, deck_y + 1.35, deck_y + 1.46, wd - 0.23, wd + 0.23, "DarkMetalFrameDE")
            # additional rooftop PV bank on second d-band for the biggest logistics halls
            if ap_orig >= 700.0:
                u0s = Lm * (0.18 if idx % 2 == 0 else 0.34)
                u1s = Lm * (0.66 if idx % 2 == 0 else 0.82)
                d_base = -W_est * 0.33
                _emit_roof_solar_bank(sc, fr_m, u0s, u1s, d_base, d_base - 1.25, deck_y + 0.055, fp=fp,
                                      panels=3 if Lm < 32.0 else 4, tilt=0.27)
    elif roof in ("gable", "hip"):
        ridge_y = eave + roof_add
        if floors >= 2 and idx % 3 == 0:
            # Brick chimney stack with cap
            _add_world_box(sc, cx - 0.32, cx + 0.32, eave + roof_add * 0.15, ridge_y + 0.62,
                           cz - 0.32, cz + 0.32, ("brick_red_de" if idx % 2 else "brick_sand_de"))
            _add_world_box(sc, cx - 0.40, cx + 0.40, ridge_y + 0.62, ridge_y + 0.74,
                           cz - 0.40, cz + 0.40, "concrete_conc")
        if is_hillside_home and idx % 3 == 1:
            # Gable-end attic louvred vent / tiny dormer box on second face
            fr_g = bld_h.faces[str(second_edge)]
            Lg = fr_g["L"]
            if Lg >= 4.2:
                ug = Lg * 0.5
                yg0 = eave + roof_add * 0.18
                yg1 = eave + roof_add * 0.62
                _emit_face_quad(sc, fr_g, ug - 0.46, ug + 0.46, yg0, yg1, 0.045, "plinth_dark_de")
                _emit_face_quad(sc, fr_g, ug - 0.36, ug + 0.36, yg0 + 0.08, yg1 - 0.08, 0.055, "THA7WindowAtlasDE",
                                uv_rect=(0.06, 0.06, 0.46, 0.94))
        if is_hillside_home and idx % 5 == 0 and m_len >= 8.0:
            # Roof skylight strip (Dachfenster) on main slope
            fr_m = bld_h.faces[str(main_edge)]
            Lm = fr_m["L"]
            W_est = max(4.0, min(30.0, ap_orig / max(Lm, 1.0)))
            u_c = Lm * 0.5
            slope_d = W_est * 0.30
            y_sky = eave + roof_add * 0.62
            _emit_face_quad(sc, fr_m, u_c - 0.42, u_c + 0.42, y_sky, y_sky + 0.72, slope_d,
                            "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))

    return bld_h, cx, cz, ap_orig, h_total, roof, eave + (0.55 if roof == "flat" else roof_add)


# ---------------------------------------------------------------------------
# Bespoke landmarks
# ---------------------------------------------------------------------------

def _landmark_poly(bld):
    pts = pairs = []
    for p in (bld.get("polygon_world") or []):
        pt = (float(p[0]), float(p[1]))
        if not pts or math.hypot(pt[0] - pts[-1][0], pt[1] - pts[-1][1]) > 0.25:
            pts.append(pt)
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 0.25:
        pts.pop()
    return _ensure_ccw_xz(pts)


def _local_gmax(sc, fr, u0, u1, d0, d1):
    gmax = -1e9
    for i in range(5):
        u = u0 + (u1 - u0) * i / 4.0
        for j in range(3):
            d = d0 + (d1 - d0) * j / 2.0
            wx, wz = _face_xz(fr, u, d)
            g = sc.ground_y(wx, wz)
            if g > gmax:
                gmax = g
    return gmax


def _local_gmin(sc, fr, u0, u1, d0, d1):
    gmin = 1e9
    for i in range(5):
        u = u0 + (u1 - u0) * i / 4.0
        for j in range(3):
            d = d0 + (d1 - d0) * j / 2.0
            wx, wz = _face_xz(fr, u, d)
            g = sc.ground_y(wx, wz)
            if g < gmin:
                gmin = g
    return gmin


def _add_roof_hvac(sc, fr, u0, u1, d0, d1, y0, height, mat="plaster_grey_de"):
    _emit_face_box(sc, fr, u0, u1, y0, y0 + height, d0, d1, mat)


def _add_tilted_quad(sc, pts_xz, y_lo, y_hi, mat):
    """Emit a tilted rooftop quad (pts_xz[0:2] at y_lo, pts_xz[2:4] at y_hi) with upward normal."""
    if len(pts_xz) != 4:
        return
    p0 = sc.to_local(pts_xz[0][0], y_lo, pts_xz[0][1])
    p1 = sc.to_local(pts_xz[1][0], y_lo, pts_xz[1][1])
    p2 = sc.to_local(pts_xz[2][0], y_hi, pts_xz[2][1])
    p3 = sc.to_local(pts_xz[3][0], y_hi, pts_xz[3][1])
    try:
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=2.0, smooth=False, force_up=True)
    except TypeError:
        sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=2.0)


def _emit_roof_solar_bank(sc, fr, u0, u1, d0, d1, y_base, fp=None, panels=4, tilt=0.28):
    """Tilted rooftop photovoltaic array bank on a flat roof frame."""
    du = (u1 - u0) / float(max(1, panels))
    gap = min(0.30, du * 0.14)
    for k in range(panels):
        pa = u0 + k * du + gap * 0.5
        pb = u0 + (k + 1) * du - gap * 0.5
        q_lo = [_face_xz(fr, pa, d0), _face_xz(fr, pb, d0)]
        q_hi = [_face_xz(fr, pb, d1), _face_xz(fr, pa, d1)]
        corners = q_lo + q_hi
        if fp is not None and not all(_point_in_poly(pt, fp) for pt in corners):
            continue
        _add_tilted_quad(sc, corners, y_base + 0.10, y_base + 0.10 + tilt, "SolarPVDE")
        # thin aluminum divider rail across panel midpoint + bottom frame edge
        um = 0.5 * (pa + pb)
        dm = 0.5 * (d0 + d1)
        y_m = y_base + 0.10 + tilt * 0.5 + 0.015
        rail0 = [_face_xz(fr, um - 0.04, d0), _face_xz(fr, um + 0.04, d0),
                 _face_xz(fr, um + 0.04, d1), _face_xz(fr, um - 0.04, d1)]
        _add_tilted_quad(sc, rail0, y_base + 0.115, y_base + 0.115 + tilt, "SolarGridDE")


def _emit_roof_solar_oriented(sc, rv, u0, u1, v0, v1, y_base, y_hi, fp, panels=4, tilt=0.26):
    du = (u1 - u0) / float(max(1, panels))
    gap = min(0.28, du * 0.14)
    for k in range(panels):
        pa = u0 + k * du + gap * 0.5
        pb = u0 + (k + 1) * du - gap * 0.5
        corners = [rv(pa, v0), rv(pb, v0), rv(pb, v1), rv(pa, v1)]
        if not all(_point_in_poly(pt, fp) for pt in corners):
            continue
        _add_tilted_quad(sc, corners, y_base, y_hi, "SolarPVDE")
        um = 0.5 * (pa + pb)
        rail = [rv(um - 0.04, v0), rv(um + 0.04, v0), rv(um + 0.04, v1), rv(um - 0.04, v1)]
        _add_tilted_quad(sc, rail, y_base + 0.015, y_hi + 0.015, "SolarGridDE")


def _build_rohloff_impl(sc, bld, bounds, obstacles_veg):
    fp = _landmark_poly(bld)
    bld_h = sc.add_building(
        footprint_xz=fp, floors=3, floor_h=3.10, roof="flat", roof_mat="roof_metal_de",
        wall_mat="plaster_grey_de", plinth_h=0.65, mask=False, collider=True, name="egsw_rohloff",
    )
    eave = bld_h.eave_y
    plinth_top = bld_h.plinth_top_y
    deck = eave + 0.16
    faces = bld_h.faces
    n = bld_h.n_edges
    long_faces = [i for i in range(n) if faces[str(i)]["L"] >= 15.0]
    sign_key = _sign_for(sc, "ROHLOFF AG")

    # cladding ribs + eaves trim + high strip windows on long faces
    for ei in long_faces:
        fr = faces[str(ei)]
        L = fr["L"]
        n_rib = max(4, int((L - 1.2) / 1.65))
        for k in range(n_rib + 1):
            u = 0.6 + (L - 1.2) * k / float(n_rib)
            _emit_face_quad(sc, fr, u - 0.055, u + 0.055, max(plinth_top + 0.25, 185.6), eave - 0.36, 0.055,
                            "RibDarkGrayDE")
        _emit_face_quad(sc, fr, 0.0, L, eave - 0.34, eave - 0.05, 0.07, "DarkMetalFrameDE")
        # high strip ribbon windows
        n_win = max(2, int(L / 10.5))
        for k in range(n_win):
            uc = L * (k + 0.5) / float(n_win)
            gz = _local_gmax(sc, fr, uc - 2.0, uc + 2.0, 0.35, 0.8)
            y0 = max(gz + 5.2, plinth_top + 5.0)
            if y0 + 1.55 > eave - 0.55:
                y0 = eave - 0.55 - 1.55
            if y0 > gz + 2.2 and y0 + 1.2 < eave - 0.45:
                _emit_window(sc, fr, uc, y0, min(4.2, L / n_win * 0.62), 1.45, "DarkMetalFrameDE", style="ribbon")

    # main signs: face6 (long EAST-facing) and face1 (long WEST-facing)
    fr6 = faces["6"]
    L6 = fr6["L"]
    _emit_sign_fascia(sc, fr6, L6 * 0.56, 11.5, eave - 2.15, 1.30, sign_key)
    fr1 = faces["1"]
    L1 = fr1["L"]
    _emit_sign_fascia(sc, fr1, L1 * 0.5, 10.0, eave - 2.15, 1.25, sign_key)

    # loading docks + roll-up doors on face 6 and face 4, with dock signage
    dock_sign_key = _sign_for(sc, "RAMPE 1-5")
    dock_no = 0
    for ei, u_list in ((6, (0.22, 0.50, 0.78)), (4, (0.28, 0.68))):
        fr = faces[str(ei)]
        L = fr["L"]
        for frac in u_list:
            uc = L * frac
            gmax = _local_gmax(sc, fr, uc - 2.6, uc + 2.6, 0.35, 2.6)
            gmin = _local_gmin(sc, fr, uc - 2.6, uc + 2.6, 0.35, 2.6)
            dock_y = gmax + 0.36
            # concrete loading platform (buried bottom below local lowest ground)
            _emit_face_box(sc, fr, uc - 2.05, uc + 2.05, gmin - 0.55, dock_y, 0.0, 2.45, "concrete_conc")
            _emit_rollup_door(sc, fr, uc, dock_y + 0.02, width=2.7, height=3.35, bollards=True)
            # loading-dock hazard / bay sign above roll-up door
            dock_no += 1
            _emit_sign_fascia(sc, fr, uc, min(2.9, L * 0.16), dock_y + 3.62, 0.56, dock_sign_key,
                              back_mat="DarkMetalFrameDE")

    # terrain-conforming concrete aprons (flush yards)
    apron_specs = [(6, 3.0, None, 0.35, 6.2, 12, 3), (4, 2.5, None, 0.35, 5.4, 9, 2), (0, 2.0, None, 0.35, 4.6, 5, 2)]
    apron_boxes = []
    for ei, ua, _, d0, d1, nu, nd in apron_specs:
        fr = faces[str(ei)]
        ub = fr["L"] - ua
        if _band_clear(sc, fr, ua, ub, d0, d1, bounds, smp_u=7, smp_d=4):
            _emit_apron(sc, fr, ua, ub, d0, d1, nu, nd, bounds)
            cs = [_face_xz(fr, ua, d0), _face_xz(fr, ub, d0), _face_xz(fr, ub, d1), _face_xz(fr, ua, d1)]
            bx = _poly_bbox(cs)
            apron_boxes.append((bx[0] - 0.4, bx[1] + 0.4, bx[2] - 0.4, bx[3] + 0.4))

    # roof HVAC, skylights, corrugated standing-seam ribs
    for (u0, u1, dd0, dd1) in ((7.0, 10.2, -8.5, -5.8), (25.0, 28.6, -10.5, -7.6), (13.0, 16.6, -25.0, -22.2)):
        c = _face_xz(fr6, 0.5 * (u0 + u1), 0.5 * (dd0 + dd1))
        if _point_in_poly(c, fp):
            _add_roof_hvac(sc, fr6, u0, u1, dd0, dd1, deck, 1.05)
    for (d_a, d_b) in ((-11.0, -9.45), (-20.6, -19.05)):
        u_a, u_b = L6 * 0.22, L6 * 0.78
        corners = [_face_xz(fr6, u_a, d_a), _face_xz(fr6, u_b, d_a),
                   _face_xz(fr6, u_b, d_b), _face_xz(fr6, u_a, d_b)]
        if all(_point_in_poly(p, fp) for p in corners):
            _world_hquad(sc, corners, deck + 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    for k in range(9):
        d_c = -3.0 - k * 3.4
        corners = [_face_xz(fr6, 3.0, d_c), _face_xz(fr6, L6 - 3.0, d_c),
                   _face_xz(fr6, L6 - 3.0, d_c + 0.12), _face_xz(fr6, 3.0, d_c + 0.12)]
        if all(_point_in_poly(p, fp) for p in corners):
            _world_hquad(sc, corners, deck + 0.045, "RibDarkGrayDE", meter_uv=True)
    # Rooftop solar PV arrays (two clear banks between skylight strips & HVAC)
    _emit_roof_solar_bank(sc, fr6, 4.5, L6 - 4.5, -13.2, -14.9, deck + 0.05, fp=fp, panels=5, tilt=0.30)
    _emit_roof_solar_bank(sc, fr6, 4.5, L6 - 4.5, -15.6, -17.3, deck + 0.05, fp=fp, panels=5, tilt=0.30)
    _emit_roof_solar_bank(sc, fr6, 8.0, L6 - 9.0, -3.6, -5.2, deck + 0.05, fp=fp, panels=3, tilt=0.28)

    poly_b = _poly_bbox(fp)
    obstacles_veg.append((poly_b[0] - 1.3, poly_b[1] + 1.3, poly_b[2] - 1.3, poly_b[3] + 1.3))
    obstacles_veg.extend(apron_boxes)
    return bld_h, fp


def _build_juette_impl(sc, bld, bounds, obstacles_veg):
    fp = _landmark_poly(bld)
    bld_h = sc.add_building(
        footprint_xz=fp, floors=2, floor_h=4.90, roof="flat", roof_mat="roof_metal_de",
        wall_mat="plaster_cream_de", plinth_h=0.65, mask=False, collider=True, name="egsw_juette",
    )
    eave = bld_h.eave_y
    plinth_top = bld_h.plinth_top_y
    deck = eave + 0.16
    faces = bld_h.faces
    n = bld_h.n_edges
    sign_key = _sign_for(sc, "JUETTE GMBH")
    rib_faces = [i for i in range(n) if faces[str(i)]["L"] >= 11.0]
    for ei in rib_faces:
        fr = faces[str(ei)]
        L = fr["L"]
        n_rib = max(4, int((L - 1.0) / 1.55))
        for k in range(n_rib + 1):
            u = 0.5 + (L - 1.0) * k / float(n_rib)
            _emit_face_quad(sc, fr, u - 0.05, u + 0.05, plinth_top + 0.25, eave - 0.34, 0.05, "RibLightGrayDE")
        _emit_face_quad(sc, fr, 0.0, L, eave - 0.34, eave - 0.05, 0.065, "DarkMetalFrameDE")
        for k in range(2):
            uc = L * (k + 0.5) / 2.0
            gz = _local_gmax(sc, fr, uc - 2.0, uc + 2.0, 0.35, 0.8)
            y0 = max(gz + 5.4, plinth_top + 5.3)
            if y0 + 1.35 > eave - 0.5:
                y0 = eave - 0.5 - 1.35
            if y0 > gz + 2.2 and y0 + 1.1 < eave - 0.4:
                _emit_window(sc, fr, uc, y0, min(3.6, L * 0.30), 1.30, "DarkMetalFrameDE", style="ribbon")

    fr7 = faces["7"]; L7 = fr7["L"]
    _emit_sign_fascia(sc, fr7, L7 * 0.5, min(10.5, L7 * 0.66), eave - 2.5, 1.25, sign_key)
    fr8 = faces["8"]; L8 = fr8["L"]
    _emit_sign_fascia(sc, fr8, L8 * 0.5, min(11.5, L8 * 0.62), eave - 2.4, 1.25, sign_key)

    dock_sign_key = _sign_for(sc, "WARENANNAHME")
    for ei, fracs in ((8, (0.32, 0.70)), (1, (0.5,)), (0, (0.72,))):
        fr = faces[str(ei)]
        L = fr["L"]
        for frac in fracs:
            uc = L * frac
            gmax = _local_gmax(sc, fr, uc - 2.4, uc + 2.4, 0.35, 2.4)
            gmin = _local_gmin(sc, fr, uc - 2.4, uc + 2.4, 0.35, 2.4)
            dock_y = gmax + 0.34
            _emit_face_box(sc, fr, uc - 1.95, uc + 1.95, gmin - 0.55, dock_y, 0.0, 2.3, "concrete_conc")
            _emit_rollup_door(sc, fr, uc, dock_y + 0.02, width=2.55, height=3.25, bollards=True)
            _emit_sign_fascia(sc, fr, uc, min(2.5, L * 0.20), dock_y + 3.50, 0.50, dock_sign_key)

    apron_boxes = []
    for (ei, ua, d1, nu, nd) in ((8, 1.2, 4.8, 8, 2), (1, 1.0, 4.4, 5, 2), (0, 1.5, 4.4, 6, 2)):
        fr = faces[str(ei)]
        ub = fr["L"] - ua
        if _band_clear(sc, fr, ua, ub, 0.35, d1, bounds, smp_u=6, smp_d=3):
            _emit_apron(sc, fr, ua, ub, 0.35, d1, nu, nd, bounds)
            cs = [_face_xz(fr, ua, 0.35), _face_xz(fr, ub, 0.35), _face_xz(fr, ub, d1), _face_xz(fr, ua, d1)]
            bx = _poly_bbox(cs)
            apron_boxes.append((bx[0] - 0.4, bx[1] + 0.4, bx[2] - 0.4, bx[3] + 0.4))

    # roof HVAC / skylight on face8 frame
    for (u0, u1, dd0, dd1) in ((4.0, 7.0, -9.0, -6.4), (12.5, 15.2, -13.0, -10.6)):
        c = _face_xz(fr8, 0.5 * (u0 + u1), 0.5 * (dd0 + dd1))
        if _point_in_poly(c, fp):
            _add_roof_hvac(sc, fr8, u0, u1, dd0, dd1, deck, 0.98)
    u_a, u_b = L8 * 0.2, L8 * 0.8
    corners = [_face_xz(fr8, u_a, -8.2), _face_xz(fr8, u_b, -8.2), _face_xz(fr8, u_b, -6.8), _face_xz(fr8, u_a, -6.8)]
    if all(_point_in_poly(p, fp) for p in corners):
        _world_hquad(sc, corners, deck + 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    for k in range(5):
        d_c = -2.4 - k * 3.1
        corners = [_face_xz(fr8, 2.2, d_c), _face_xz(fr8, L8 - 2.2, d_c),
                   _face_xz(fr8, L8 - 2.2, d_c + 0.11), _face_xz(fr8, 2.2, d_c + 0.11)]
        if all(_point_in_poly(p, fp) for p in corners):
            _world_hquad(sc, corners, deck + 0.045, "RibDarkGrayDE", meter_uv=True)
    # Rooftop solar PV array banks
    _emit_roof_solar_bank(sc, fr8, 2.8, L8 - 2.8, -13.8, -15.4, deck + 0.05, fp=fp, panels=3, tilt=0.28)
    _emit_roof_solar_bank(sc, fr8, 4.6, L8 - 4.6, -4.0, -5.5, deck + 0.05, fp=fp, panels=3, tilt=0.26)

    poly_b = _poly_bbox(fp)
    obstacles_veg.append((poly_b[0] - 1.3, poly_b[1] + 1.3, poly_b[2] - 1.3, poly_b[3] + 1.3))
    obstacles_veg.extend(apron_boxes)
    return bld_h, fp


def _build_aldi_impl(sc, bld, bounds, obstacles_veg):
    fp = _landmark_poly(bld)
    bld_h = sc.add_building(
        footprint_xz=fp, floors=2, floor_h=3.90, roof="flat", roof_mat="roof_slate_de",
        wall_mat="plaster_grey_de", plinth_h=0.65, mask=False, collider=True, name="efa_aldi",
    )
    eave = bld_h.eave_y
    plinth_top = bld_h.plinth_top_y
    deck = eave + 0.16
    faces = bld_h.faces
    n = bld_h.n_edges
    sign_key = _sign_for(sc, "ALDI NORD")

    # top blue branding fascia around the main visible faces
    for ei in (0, 1, 3, 4, 9):
        fr = faces[str(ei)]
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave - 0.56, eave - 0.16, 0.06, "AldiBlueDE")
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave - 0.68, eave - 0.56, 0.065, "AldiCyanDE")

    # vertical cladding ribs on all long faces (skipping the storefront zone on face 3)
    for ei in range(n):
        fr = faces[str(ei)]
        L = fr["L"]
        if L < 9.0:
            continue
        n_rib = max(4, int((L - 1.0) / 1.85))
        for k in range(n_rib + 1):
            u = 0.5 + (L - 1.0) * k / float(n_rib)
            if ei == 3 and 4.0 <= u <= 28.5:
                continue
            _emit_face_quad(sc, fr, u - 0.05, u + 0.05, plinth_top + 0.20, eave - 0.72, 0.05, "RibLightGrayDE")

    # main storefront on face 3 (long north-east facade facing parking)
    fr3 = faces["3"]
    L3 = fr3["L"]
    su0, su1 = 5.0, 27.0
    gmax_s = _local_gmax(sc, fr3, su0, su1, 0.35, 2.4)
    y_g0 = gmax_s + 0.32
    y_g1 = y_g0 + 2.95
    _emit_storefront(sc, fr3, su0, su1, y_g0, y_g1)
    # entrance canopy + sign band above storefront
    u_ent = 0.5 * (su0 + su1)
    _emit_face_box(sc, fr3, u_ent - 2.8, u_ent + 2.8, y_g1 + 0.02, y_g1 + 0.26, 0.0, 1.45, "DarkMetalFrameDE")
    _emit_face_quad(sc, fr3, u_ent - 2.7, u_ent + 2.7, y_g1 + 0.05, y_g1 + 0.25, 1.46, "AldiCyanDE")
    _emit_sign_fascia(sc, fr3, u_ent, 12.0, y_g1 + 0.58, 1.32, sign_key)
    _emit_face_quad(sc, fr3, su0 - 0.3, su1 + 0.3, y_g1 + 2.02, y_g1 + 2.26, 0.06, "AldiBlueDE")
    # secondary sign on face 4 (short north-west facade)
    fr4 = faces["4"]
    L4 = fr4["L"]
    _emit_sign_fascia(sc, fr4, L4 * 0.5, min(9.5, L4 * 0.52), eave - 2.35, 1.25, sign_key)
    # secondary cladding accent on face 5 and 9
    for ei in (5, 9):
        fr = faces[str(ei)]
        _emit_face_box(sc, fr, 1.0, fr["L"] - 1.0, eave - 1.15, eave - 0.82, 0.0, 0.10, "AldiCyanDE")

    # roof: standing seam ribs, skylight strips, HVAC units
    corners, m = kbk.oriented_rect_from_poly(fp)
    fac = 0.92
    rcx, rcz = m["cx"], m["cz"]
    shr = [(rcx + (p[0] - rcx) * fac, rcz + (p[1] - rcz) * fac) for p in corners]
    u_ax = ((shr[1][0] - shr[0][0]) / max(m["length"] * fac, 1.0), (shr[1][1] - shr[0][1]) / max(m["length"] * fac, 1.0))
    v_ax = ((shr[2][0] - shr[1][0]) / max(m["width"] * fac, 1.0), (shr[2][1] - shr[1][1]) / max(m["width"] * fac, 1.0))
    half_u = 0.5 * m["length"] * fac - 1.2
    half_v = 0.5 * m["width"] * fac - 1.2

    def rv(u, v):
        return (rcx + u_ax[0] * u + v_ax[0] * v, rcz + u_ax[1] * u + v_ax[1] * v)

    def strip(u0, u1, v0, v1, y, mat, uv_rect=(0.05, 0.05, 0.45, 0.95), meter_uv=False):
        pts = [rv(u0, v0), rv(u1, v0), rv(u1, v1), rv(u0, v1)]
        if all(_point_in_poly(p, fp) for p in pts):
            _world_hquad(sc, pts, y, mat, uv_rect=uv_rect, meter_uv=meter_uv)

    for v_off in (-5.0, 0.0, 5.0):
        strip(-half_u * 0.72, half_u * 0.72, v_off - 0.65, v_off + 0.65, deck + 0.035, "THA7WindowAtlasDE")
    for k in range(11):
        v_c = -half_v + 0.8 + k * (2.0 * (half_v - 0.8) / 10.0)
        strip(-half_u, half_u, v_c - 0.06, v_c + 0.06, deck + 0.045, "RoofMetalLightDE", meter_uv=True)
    for (uu, vv, hx, hz) in ((-4.0, 4.5, 1.3, 0.9), (4.5, -4.0, 1.5, 1.0), (9.0, 3.5, 1.0, 0.8)):
        cxw, czw = rv(uu, vv)
        if _point_in_poly((cxw, czw), fp):
            _add_world_box(sc, cxw - hx, cxw + hx, deck - 0.02, deck + 1.05, czw - hz, czw + hz, "plaster_grey_de")
    # Rooftop solar PV arrays between skylight strips
    _emit_roof_solar_oriented(sc, rv, -half_u * 0.72, half_u * 0.10, -3.05, -1.95, deck + 0.09, deck + 0.34, fp, panels=4)
    _emit_roof_solar_oriented(sc, rv, -half_u * 0.72, half_u * 0.10, 1.95, 3.05, deck + 0.09, deck + 0.34, fp, panels=4)
    _emit_roof_solar_oriented(sc, rv, half_u * 0.22, half_u * 0.72, -3.05, -1.95, deck + 0.09, deck + 0.34, fp, panels=3)

    # terrain-conforming concrete apron along face 3 + pedestrian strip
    apron_boxes = []
    for (ei, ua, ub, d1, nu, nd) in ((3, 1.5, L3 - 1.5, 2.15, 14, 1), (9, 1.5, faces["9"]["L"] - 1.5, 3.0, 6, 1)):
        fr = faces[str(ei)]
        if _band_clear(sc, fr, ua, ub, 0.35, d1, bounds, smp_u=8, smp_d=3):
            _emit_apron(sc, fr, ua, ub, 0.35, d1, nu, nd, bounds)
            cs = [_face_xz(fr, ua, 0.35), _face_xz(fr, ub, 0.35), _face_xz(fr, ub, d1), _face_xz(fr, ua, d1)]
            bx = _poly_bbox(cs)
            apron_boxes.append((bx[0] - 0.4, bx[1] + 0.4, bx[2] - 0.4, bx[3] + 0.4))

    # parking bay along face 3 (off asphalt, strictly clamped above FSB by add_parking_bay)
    pk_box = None
    pu0, pu1 = 7.0, 27.0
    d_edge, depth = 2.75, 6.1
    pc = [_face_xz(fr3, pu0, d_edge), _face_xz(fr3, pu1, d_edge),
          _face_xz(fr3, pu1, d_edge + depth), _face_xz(fr3, pu0, d_edge + depth)]
    pk_ok = _band_clear(sc, fr3, pu0, pu1, d_edge, d_edge + depth, bounds, smp_u=9, smp_d=4)
    if pk_ok:
        try:
            sc.add_parking_bay(pc, bays=6, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=depth)
            bx = _poly_bbox(pc)
            pk_box = (bx[0] - 0.5, bx[1] + 0.5, bx[2] - 0.5, bx[3] + 0.5)
        except Exception as e:
            print(f"  [ALDI parking warn] {e}")

    poly_b = _poly_bbox(fp)
    obstacles_veg.append((poly_b[0] - 1.3, poly_b[1] + 1.3, poly_b[2] - 1.3, poly_b[3] + 1.3))
    obstacles_veg.extend(apron_boxes)
    if pk_box:
        obstacles_veg.append(pk_box)
    return bld_h, fp, fr3


# ---------------------------------------------------------------------------
# Sub-block building selection/dedupe
# ---------------------------------------------------------------------------

def _fix_polygon_hull(b):
    """OSM multipolygon relations sometimes produce a malformed polygon_world whose area
    far exceeds the true footprint area_m2 / convex hull. Fall back to hull_world."""
    pw = b.get("polygon_world") or []
    hw = b.get("hull_world") or []
    if len(pw) < 3:
        return b
    pa = abs(_poly_area(pw))
    ha = abs(_poly_area(hw)) if len(hw) >= 3 else pa
    am = float(b.get("area_m2") or 0.0)
    if pa > 1.45 * max(am, ha, 1.0) or pa < 0.45 * max(am, ha, 1.0):
        if len(hw) >= 3:
            nb = dict(b)
            nb["polygon_world"] = hw
            return nb
    return b


def _dedupe_buildings(all_blds):
    blds = [b for b in all_blds if float(b.get("area_m2") or 0.0) >= 20.0]

    def key(b):
        nm = 0 if (b.get("name") or b.get("shop_name")) else 1
        bt = (b.get("building_type") or "").lower()
        com = 0 if bt in ("retail", "commercial", "industrial", "warehouse", "apartments", "mixed") else 1
        return (nm, com, -float(b.get("area_m2") or 0.0), -float(b.get("height_m") or 0.0))

    blds.sort(key=key)
    kept = []
    for b in blds:
        cx, cz = float(b["cx"]), float(b["cz"])
        if any(math.hypot(cx - k["cx"], cz - k["cz"]) < 9.5 for k in kept):
            continue
        kept.append(_fix_polygon_hull(b))
    return kept


def _collect_small_infill(all_blds, deduped):
    """True standalone small sheds/garages (< 20 m2 true footprint, raw poly area <= 24 m2)
    for Cycle 4 infill. Excludes composite OSM multipolygon garage rows."""
    kept_ids = {str(b.get("id")) for b in deduped}
    raw_cands = []
    for b in all_blds:
        if str(b.get("id")) in kept_ids:
            continue
        am = float(b.get("area_m2") or 0.0)
        if not (8.5 <= am < 20.0):
            continue
        bt = (b.get("building_type") or "yes").lower()
        if bt not in ("garage", "garages", "yes", "shed", "sheds", "hut"):
            continue
        pw = b.get("polygon_world") or []
        raw_pa = abs(_poly_area(pw))
        if not (8.5 <= raw_pa <= 24.0):
            continue
        raw_cands.append((raw_pa, _fix_polygon_hull(b)))
    raw_cands.sort(key=lambda t: -t[0])
    out = []
    for pa, b in raw_cands:
        cx, cz = float(b["cx"]), float(b["cz"])
        if any(math.hypot(cx - k["cx"], cz - k["cz"]) < 8.6 for k in out):
            continue
        out.append(b)
    return out


# ---------------------------------------------------------------------------
# Cycle 5: hard waiting terraces, tactile paving, yard vehicles & docks
# ---------------------------------------------------------------------------

def _l2w_pt(cx, cz, yaw_deg, lx, ly):
    wx, _, wz = _xform_point(cx, cz, 0.0, yaw_deg, lx, ly, 0.0)
    return wx, wz


def _local_poly_pt_in(poly, lx, ly):
    return _point_in_poly((lx, ly), poly)


def _poly_centroid2(pts):
    a = 0.0
    cx = 0.0
    cy = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a += cr
        cx += (x0 + x1) * cr
        cy += (y0 + y1) * cr
    if abs(a) < 1e-9:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return (cx / (3.0 * a), cy / (3.0 * a))


def _poly_signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _inset_poly(pts, d):
    """Miter-inset a simple CCW 2D polygon inward by d (local footprint coords)."""
    pts = list(pts)
    n = len(pts)
    if n < 3:
        return pts
    if _poly_signed_area(pts) < 0.0:
        pts = list(reversed(pts))
    lines = []
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        lines.append((ax + nx * d, ay + ny * d, dx / L, dy / L))
    out = []
    for i in range(n):
        a0x, a0y, dx0, dy0 = lines[(i - 1) % n]
        a1x, a1y, dx1, dy1 = lines[i]
        den = dx0 * dy1 - dy0 * dx1
        if abs(den) < 1e-9:
            out.append((a0x, a0y))
            continue
        t = ((a1x - a0x) * dy1 - (a1y - a0y) * dx1) / den
        out.append((a0x + t * dx0, a0y + t * dy0))
    return out


def _emit_wquad(sc, pts_w, mat, uv_mode="up", ref_xz=None, uv_rect=None):
    """Emit a 3- or 4-vertex world quad/face with outward/upward winding auto-fixed."""
    if len(pts_w) < 3:
        return
    locs = [sc.to_local(*p) for p in pts_w]
    n = len(locs)
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if uv_mode == "up":
        flip = nz < 0.0
    elif uv_mode in ("away", "toward") and ref_xz is not None:
        qx = sum(p[0] for p in pts_w) / float(n)
        qz = sum(p[2] for p in pts_w) / float(n)
        wn_x = nx
        wn_z = -ny
        dot = wn_x * (qx - ref_xz[0]) + wn_z * (qz - ref_xz[1])
        flip = (dot < 0.0) if uv_mode == "away" else (dot > 0.0)
    if flip:
        pts_w = list(pts_w)[::-1]
        locs = locs[::-1]
    inv = 1.0 / float(sc.mesh.uv_meters)
    if uv_rect is not None:
        if len(uv_rect) == 4 and isinstance(uv_rect[0], (tuple, list)):
            uvs = list(uv_rect)
        else:
            u0, v0, u1, v1 = uv_rect
            if n == 4:
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            else:
                uvs = [(u0, v0), (u1, v0), (0.5 * (u0 + u1), v1)]
    elif uv_mode == "up":
        uvs = [(p[0] * inv, p[2] * inv) for p in pts_w]
    else:
        ax, az = pts_w[0][0], pts_w[0][2]
        bx, bz = pts_w[1][0], pts_w[1][2]
        L = math.hypot(bx - ax, bz - az) or 1.0
        ux, uz = (bx - ax) / L, (bz - az) / L
        uvs = [(((p[0] - ax) * ux + (p[2] - az) * uz) * inv, p[1] * inv) for p in pts_w]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_terrace_poly(sc, cx, cz, yaw_deg, poly_local, top_y, bot_y,
                       border_w=0.18, bev_w=0.045, drop=0.020,
                       deck_mat="block_warm_de", border_mat="granite_de", skirt_mat="concrete_conc"):
    """Raised hard-standing terrace follows local polygon; beveled granite border + buried skirt."""
    poly = list(poly_local)
    n = len(poly)
    inner_b = _inset_poly(poly, bev_w)
    inner_d = _inset_poly(poly, border_w)
    c_l = _poly_centroid2(poly)
    ref_w = _l2w_pt(cx, cz, yaw_deg, c_l[0], c_l[1])
    outer_w = [_l2w_pt(cx, cz, yaw_deg, p[0], p[1]) for p in poly]
    bev_world = [_l2w_pt(cx, cz, yaw_deg, p[0], p[1]) for p in inner_b]
    deck_world = [_l2w_pt(cx, cz, yaw_deg, p[0], p[1]) for p in inner_d]
    y_edge = top_y - drop
    for i in range(n):
        j = (i + 1) % n
        # vertical skirt with buried bottom
        _emit_wquad(sc, [(outer_w[i][0], bot_y, outer_w[i][1]),
                         (outer_w[j][0], bot_y, outer_w[j][1]),
                         (outer_w[j][0], y_edge, outer_w[j][1]),
                         (outer_w[i][0], y_edge, outer_w[i][1])],
                    skirt_mat, uv_mode="away", ref_xz=ref_w)
        # 45-deg bevel
        _emit_wquad(sc, [(outer_w[i][0], y_edge, outer_w[i][1]),
                         (outer_w[j][0], y_edge, outer_w[j][1]),
                         (bev_world[j][0], top_y, bev_world[j][1]),
                         (bev_world[i][0], top_y, bev_world[i][1])],
                    border_mat, uv_mode="up")
        # flat granite coping band
        _emit_wquad(sc, [(bev_world[i][0], top_y, bev_world[i][1]),
                         (bev_world[j][0], top_y, bev_world[j][1]),
                         (deck_world[j][0], top_y, deck_world[j][1]),
                         (deck_world[i][0], top_y, deck_world[i][1])],
                    border_mat, uv_mode="up")
    # paver deck triangulated (fan around interior centroid; L-shapes are star-shaped here)
    d_w = _l2w_pt(cx, cz, yaw_deg, *(sum(p[0] for p in inner_d) / n, sum(p[1] for p in inner_d) / n))
    y_deck = top_y - 0.002
    for i in range(n):
        j = (i + 1) % n
        tri = [(d_w[0], y_deck, d_w[1]),
               (deck_world[i][0], y_deck, deck_world[i][1]),
               (deck_world[j][0], y_deck, deck_world[j][1])]
        _emit_wquad(sc, tri, deck_mat, uv_mode="up")


def _emit_tactile_pad(sc, wcx, wcz, yaw_deg, top_y, Lx, Ly, ribs=5, rib_mat="SafetyYellowDE"):
    """Crisp raised yellow tactile paving plate with directional ribs (local X = Lx)."""
    _add_oriented_box_world(sc, wcx, wcz, 0.0, yaw_deg, 0.0, 0.0,
                            top_y - 0.080, top_y + 0.016, Lx, Ly, "RM_TactileYellowDE", uv_scale=0.55)
    for k in range(ribs):
        lx = -Lx * 0.5 + Lx * (k + 0.5) / float(ribs)
        _add_oriented_box_world(sc, wcx, wcz, 0.0, yaw_deg, lx, 0.0,
                                top_y + 0.016, top_y + 0.029,
                                min(0.085, Lx / float(ribs) * 0.52), max(0.12, Ly * 0.80),
                                rib_mat, uv_scale=0.8)


def _emit_taper_ramp(sc, ter, p0, p1, width, mat="concrete_conc", lip_mat="granite_de",
                     lift=0.024, lip_lift=0.055, lip_w=0.22, yellow_frac=None):
    """Smooth terrain-following sloped concrete taper ramp + granite lip along a terrace edge.
    p0/p1 are local terrace-frame edge endpoints (lx, ly); ramp descends outward over `width` m."""
    cx, cz, yaw, top = float(ter["cx"]), float(ter["cz"]), float(ter["yaw"]), float(ter["top"])
    cl = ter.get("centroid") or _poly_centroid2(ter["poly"])
    ax, ay = float(p0[0]), float(p0[1])
    bx, by = float(p1[0]), float(p1[1])
    ex, ey = bx - ax, by - ay
    L = math.hypot(ex, ey) or 1.0
    # outward normal (perpendicular to edge, pointing away from terrace centroid)
    nx, ny = ey / L, -ex / L
    mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
    if (mx - cl[0]) * nx + (my - cl[1]) * ny < 0.0:
        nx, ny = -nx, -ny
    nu = max(3, int(math.ceil(L / 0.90)))
    nd = 3
    # validate: no asphalt along ramp footprint or outer lip
    for i in range(nu + 1):
        t = i / float(nu)
        lx0 = ax + ex * t
        ly0 = ay + ey * t
        for d in (0.0, width * 0.33, width * 0.66, width, width + lip_w + 0.16):
            wx, wz = _l2w_pt(cx, cz, yaw, lx0 + nx * d, ly0 + ny * d)
            if sc.is_asphalt(wx, wz):
                return False
    y_edge = top - 0.020
    # grid of top surface points (world)
    grid = {}
    col_end = {}
    for i in range(nu + 1):
        t = i / float(nu)
        lx0 = ax + ex * t
        ly0 = ay + ey * t
        wx_e, wz_e = _l2w_pt(cx, cz, yaw, lx0 + nx * width, ly0 + ny * width)
        g_end = float(sc.ground_y(wx_e, wz_e))
        col_end[i] = (lx0, ly0, g_end)
        for j in range(nd + 1):
            f = j / float(nd)
            d = width * f
            wx, wz = _l2w_pt(cx, cz, yaw, lx0 + nx * d, ly0 + ny * d)
            g = float(sc.ground_y(wx, wz))
            if j == 0:
                yy = y_edge
            elif j == nd:
                yy = g_end + lift
            else:
                yy = y_edge + (g_end + lift - y_edge) * f
                yy = max(yy, g + 0.012)
            grid[(i, j)] = (wx, yy, wz, g)
    # top quads
    for i in range(nu):
        for j in range(nd):
            p00 = grid[(i, j)]; p10 = grid[(i + 1, j)]
            p11 = grid[(i + 1, j + 1)]; p01 = grid[(i, j + 1)]
            ref = (0.5 * (p00[0] + p11[0]), 0.5 * (p00[2] + p11[2]) + 1.0)
            _emit_wquad(sc, [(p00[0], p00[1], p00[2]), (p10[0], p10[1], p10[2]),
                             (p11[0], p11[1], p11[2]), (p01[0], p01[1], p01[2])],
                        mat, uv_mode="up")
    # high-visibility yellow boarding band draped along outer portion of the ramp
    if yellow_frac is not None:
        f0, f1 = float(yellow_frac[0]), float(yellow_frac[1])
        d0, d1 = width * f0, width * f1
        rows_y = []
        for i in range(nu + 1):
            lx0, ly0, g_end = col_end[i]
            pts = []
            for d in (d0, d1):
                wx, wz = _l2w_pt(cx, cz, yaw, lx0 + nx * d, ly0 + ny * d)
                g = float(sc.ground_y(wx, wz))
                f = d / max(width, 1e-6)
                yy = y_edge + (g_end + lift - y_edge) * f
                if f < 0.999:
                    yy = max(yy, g + 0.012)
                pts.append((wx, yy + 0.016, wz))
            rows_y.append(pts)
        for i in range(nu):
            a0, a1 = rows_y[i]
            b0, b1 = rows_y[i + 1]
            _emit_wquad(sc, [a0, b0, b1, a1], "SafetyYellowDE", uv_mode="up")
    # outer skirt + granite lip along outer edge
    lip_in = {}
    lip_out = {}
    lip_bot = {}
    for i in range(nu + 1):
        p_end = grid[(i, nd)]
        wx, wz, g = p_end[0], p_end[2], p_end[3]
        t = i / float(nu)
        lx0 = ax + ex * t
        ly0 = ay + ey * t
        wx_o, wz_o = _l2w_pt(cx, cz, yaw, lx0 + nx * (width + lip_w), ly0 + ny * (width + lip_w))
        g_o = float(sc.ground_y(wx_o, wz_o))
        lip_in[i] = (wx, g + lift, wz)
        lip_out[i] = (wx_o, g_o + lip_lift, wz_o)
        lip_bot[i] = (wx_o, min(g_o, g) - 0.30, wz_o)
    for i in range(nu):
        a0, b0 = lip_in[i], lip_in[i + 1]
        a1, b1 = lip_out[i], lip_out[i + 1]
        _emit_wquad(sc, [(a0[0], a0[1], a0[2]), (b0[0], b0[1], b0[2]),
                         (b1[0], b1[1], b1[2]), (a1[0], a1[1], a1[2])],
                    lip_mat, uv_mode="up")
        # outer vertical buried skirt of lip
        d0, d1 = lip_bot[i], lip_bot[i + 1]
        _emit_wquad(sc, [(d0[0], d0[1], d0[2]), (d1[0], d1[1], d1[2]),
                         (b1[0], b1[1], b1[2]), (b0[0], b0[1], b0[2])],
                    lip_mat, uv_mode="away", ref_xz=(cx, cz))
    # side end caps (concrete, from ramp grid to buried bottom)
    for i_end in (0, nu):
        outer_pt = grid[(i_end, nd)]
        dir_away = (outer_pt[0] - grid[(i_end, 0)][0], outer_pt[2] - grid[(i_end, 0)][2])
        for j in range(nd):
            pa, pb = grid[(i_end, j)], grid[(i_end, j + 1)]
            ba = (pa[0], min(pa[3], pb[3]) - 0.30, pa[2])
            bb = (pb[0], min(pa[3], pb[3]) - 0.30, pb[2])
            _emit_wquad(sc, [ba, bb, (pb[0], pb[1], pb[2]), (pa[0], pa[1], pa[2])],
                        mat, uv_mode="away", ref_xz=(pa[0] - dir_away[0], pa[2] - dir_away[1]))
    return True


def _emit_tactile_strip(sc, cx, cz, yaw, lx0, ly0, lx1, ly1, width, y_mode="ground",
                        top_y=0.0, lift=0.035, mat="SafetyYellowDE"):
    """High-visibility yellow boarding strip along world segment between two local points."""
    ax, ay = float(lx0), float(ly0)
    bx, by = float(lx1), float(ly1)
    wx0, wz0 = _l2w_pt(cx, cz, yaw, ax, ay)
    wx1, wz1 = _l2w_pt(cx, cz, yaw, bx, by)
    L = math.hypot(wx1 - wx0, wz1 - wz0)
    if L < 1.0:
        return False
    ux, uz = (wx1 - wx0) / L, (wz1 - wz0) / L
    nx, nz = -uz, ux
    hw = 0.5 * float(width)
    n = max(3, int(math.ceil(L / 0.95)))
    rows = []
    for i in range(n + 1):
        t = i / float(n)
        mx, mz = wx0 + (wx1 - wx0) * t, wz0 + (wz1 - wz0) * t
        if y_mode == "deck":
            gy = float(top_y) + 0.004
        else:
            gy = float(sc.ground_y(mx, mz)) + float(lift)
        for sgn in (-1.0, 1.0):
            px, pz = mx + nx * hw * sgn, mz + nz * hw * sgn
            if sc.is_asphalt(px, pz):
                return False
        rows.append((mx - nx * hw, gy, mz - nz * hw, mx + nx * hw, gy, mz + nz * hw, gy))
    for i in range(n):
        a0, a1 = rows[i], rows[i + 1]
        _emit_wquad(sc, [(a0[0], a0[1], a0[2]), (a1[0], a1[1], a1[2]),
                         (a1[3], a1[4], a1[5]), (a0[3], a0[4], a0[5])], mat, uv_mode="up")
        if y_mode != "deck":
            # buried side skirts so strip stays grounded
            for (xa, ya, za, xb, yb, zb) in ((a0[0], a0[1], a0[2], a0[3], a0[4], a0[5]),):
                pass
            for side in (0, 1):
                ex0 = (a0[0], a0[2]) if side == 0 else (a0[3], a0[5])
                ex1 = (a1[0], a1[2]) if side == 0 else (a1[3], a1[5])
                y0 = a0[1] if side == 0 else a0[4]
                y1 = a1[1] if side == 0 else a1[4]
                _emit_wquad(sc, [(ex0[0], y0 - 0.28, ex0[1]), (ex1[0], y1 - 0.28, ex1[1]),
                                 (ex1[0], y1, ex1[1]), (ex0[0], y0, ex0[1])],
                            mat, uv_mode="away", ref_xz=(0.5 * (ex0[0] + ex1[0]), 0.5 * (ex0[1] + ex1[1])))
    return True


def _deck_yellow_strip(sc, ter, lx, ly, Lx, Ly, yaw_deg=None):
    """Raised yellow boarding/tactile strip sitting flush on a terrace deck (local center lx, ly)."""
    wx, wz = _l2w_pt(ter["cx"], ter["cz"], ter["yaw"], lx, ly)
    if sc.is_asphalt(wx, wz):
        return False
    yaw = ter["yaw"] if yaw_deg is None else yaw_deg
    top = float(ter["top"])
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw, 0.0, 0.0,
                            top - 0.004, top + 0.024, float(Lx), float(Ly), "SafetyYellowDE", uv_scale=0.9)
    return True


def _terrace_top_at(terraces, wx, wz):
    for ter in terraces or ():
        dx, dz = wx - ter["cx"], wz - ter["cz"]
        a = math.radians(float(ter["yaw"]))
        c, s = math.cos(a), math.sin(a)
        lx = dx * c - dz * s
        ly = -dx * s - dz * c
        if _point_in_poly((lx, ly), ter["poly"]):
            return float(ter["top"])
    return None


def _emit_block_terrace(sc, spec):
    cx, cz, yaw = float(spec["cx"]), float(spec["cz"]), float(spec["yaw"])
    poly = list(spec["poly"])
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    gmax = -1e9
    gmin = 1e9
    for i in range(25):
        lx = min(xs) + (max(xs) - min(xs)) * i / 24.0
        for j in range(21):
            ly = min(ys) + (max(ys) - min(ys)) * j / 20.0
            if not _point_in_poly((lx, ly), poly):
                continue
            wx, wz = _l2w_pt(cx, cz, yaw, lx, ly)
            if sc.is_asphalt(wx, wz):
                print(f"  [terrace abort] asphalt inside terrace @ {wx:.1f},{wz:.1f}")
                return None
            g = float(sc.ground_y(wx, wz))
            gmax = max(gmax, g)
            gmin = min(gmin, g)
    if gmax < -1e8:
        return None
    top_y = round(gmax + float(spec.get("lift", 0.035)), 3)
    bot_y = round(gmin - 0.45, 3)
    _emit_terrace_poly(sc, cx, cz, yaw, poly, top_y, bot_y)
    # tactile boarding / guidance strips on deck (local coords relative to terrace frame)
    c_l = _poly_centroid2(poly)
    for tspec in spec.get("tactile", ()):
        lx_c, ly_c, Lx, Ly, ribs = tspec[:5]
        t_yaw = float(tspec[5]) if len(tspec) > 5 else yaw
        wx, wz = _l2w_pt(cx, cz, yaw, lx_c, ly_c)
        if sc.is_asphalt(wx, wz):
            continue
        _emit_tactile_pad(sc, wx, wz, t_yaw, top_y - 0.002, Lx, Ly, ribs=ribs)
    return {"cx": cx, "cz": cz, "yaw": yaw, "poly": poly, "top": top_y, "bot": bot_y, "centroid": c_l}


def _settle_prop(sc, pos_w, v0, a0, c0, terraces=None, min_dy=0.025, trim=0.0):
    """Lift a freshly placed prop to the live FSB max ground / terrace top so it never sinks."""
    if a0 >= len(sc.prop_anchors):
        return 0.0
    kind = str(sc.prop_anchors[-1].get("kind", ""))
    if kind in ("pedestrian_refuge", "bus_shelter_base"):
        return 0.0
    ty = _terrace_top_at(terraces, pos_w[0], pos_w[1])
    target = ty if ty is not None else float(sc.ground_y(pos_w[0], pos_w[1]))
    a = sc.prop_anchors[-1]
    rec = float(a.get("min_ground_y", target))
    dy = (target - trim) - rec
    if dy <= min_dy:
        return 0.0
    for i in range(v0, len(sc.mesh.verts)):
        x, y, z = sc.mesh.verts[i]
        sc.mesh.verts[i] = (x, y, z + dy)
    for k in range(a0, len(sc.prop_anchors)):
        ak = sc.prop_anchors[k]
        ak["min_ground_y"] = round(float(ak.get("min_ground_y", target)) + dy, 3)
        ak["anchor_y"] = round(float(ak.get("anchor_y", target)) + dy, 3)
        ak["bottom_y"] = round(float(ak.get("bottom_y", target)) + dy, 3)
    for k in range(c0, len(sc.collision_boxes)):
        cb = sc.collision_boxes[k]
        cb["baseY"] = round(float(cb.get("baseY", target)) + dy, 3)
    return dy


def _lift_new_geom(sc, v0, a0, bottom_target, ground_target=None):
    """Lift freshly added geometry so its bottom sits at bottom_target (world Y)."""
    if a0 >= len(sc.prop_anchors):
        return 0.0
    a = sc.prop_anchors[-1]
    cur_b = float(a.get("bottom_y", bottom_target))
    dy = float(bottom_target) - cur_b
    if abs(dy) < 1e-4:
        return 0.0
    for i in range(v0, len(sc.mesh.verts)):
        x, y, z = sc.mesh.verts[i]
        sc.mesh.verts[i] = (x, y, z + dy)
    a["bottom_y"] = round(cur_b + dy, 3)
    a["anchor_y"] = round(float(a.get("anchor_y", cur_b)) + dy, 3)
    if ground_target is not None:
        a["min_ground_y"] = round(float(ground_target), 3)
    else:
        a["min_ground_y"] = round(float(a.get("min_ground_y", bottom_target)), 3)
    return dy


def _min_ground_rect(sc, wx, wz, yaw_deg, L, W, margin=0.05):
    a = math.radians(float(yaw_deg))
    c, s = math.cos(a), math.sin(a)
    gs = []
    for i in range(5):
        lx = -(L * 0.5 - margin) + (L - 2.0 * margin) * i / 4.0
        for j in range(3):
            ly = -(W * 0.5 - margin) + (W - 2.0 * margin) * j / 2.0
            px = wx + c * lx - s * ly
            pz = wz - (s * lx + c * ly)
            gs.append(float(sc.ground_y(px, pz)))
    return min(gs) if gs else float(sc.ground_y(wx, wz))


def _add_semi_trailer(sc, wx, wz, yaw_deg, body_mat="TrailerWhiteDE", accent_mat="TrailerBlueDE", L=9.2, W=2.46):
    """Low-poly European 3-axle box semi-trailer parked in an industrial yard."""
    gmin = _min_ground_rect(sc, wx, wz, yaw_deg, L, W)
    base_y = gmin - 0.012
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.05, 0.0, 1.22, 3.30, 8.45, 2.44, body_mat, uv_scale=2.4)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.05, 0.0, 3.30, 3.37, 8.50, 2.48, "RibLightGrayDE", uv_scale=2.0)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.30, 0.0, 0.98, 1.22, 8.00, 2.00, "DarkMetalFrameDE", uv_scale=2.0)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.30, 0.0, 2.22, 2.72, 7.40, 2.49, accent_mat, uv_scale=2.2)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, -4.20, 0.0, 1.24, 3.29, 0.10, 2.28, "ShutterGreyDE", uv_scale=1.6)
    for sy in (-0.66, 0.66):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, -4.27, sy, 1.30, 3.24, 0.05, 0.08, "GalvSteelDE", uv_scale=1.0)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 4.26, 0.0, 1.00, 1.15, 0.18, 1.10, "DarkMetalFrameDE")
    for sy in (-0.92, 0.92):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 1.85, sy, 0.06, 1.02, 0.13, 0.13, "GalvSteelDE", uv_scale=1.2)
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 1.85, sy, 0.02, 0.08, 0.30, 0.24, "DarkMetalFrameDE", uv_scale=1.0)
    for sy in (-1.13, 1.13):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, -0.25, sy, 0.46, 0.60, 4.20, 0.07, "GalvSteelDE", uv_scale=1.4)
        for sx in (-1.90, -0.20, 1.50):
            _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, sx, sy * 0.97, 0.60, 0.98, 0.07, 0.07, "DarkMetalFrameDE")
    for sy in (-1.235, 1.235):
        for sx in (-3.80, -3.00, 3.20):
            _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, sx, sy, 0.78, 0.88, 0.16, 0.03, "SafetyYellowDE", uv_scale=1.0)
    for sy in (-0.72, 0.72):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, -3.30, sy, 0.18, 0.72, 0.04, 0.46, "DockRubberDE", uv_scale=1.0)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, -4.33, 0.0, 0.50, 0.64, 0.08, 2.20, "GalvSteelDE", uv_scale=1.4)
    wr, ww = 0.50, 0.30
    for ax in (-4.15, -3.30, -2.45):
        for side in (-1.0, 1.0):
            _add_wheel(sc, wx, wz, base_y, yaw_deg, ax, side * (W * 0.5 - 0.15), 0.50, wr, ww, segs=8)
    sc.prop_anchors.append({
        "kind": "semi_trailer", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(base_y, 3), "bottom_y": round(base_y, 3),
        "embed_m": 0.012,
    })
    sc.register_collision_box(
        f"{sc.name}_trailer_{len(sc.collision_boxes)+1:02d}", "semi_trailer",
        wx, wz, float(L), float(W), -float(yaw_deg), base_y, 3.40,
    )
    return True


def _add_skip(sc, wx, wz, yaw_deg, mat="SkipSteelDE", L=3.6, W=1.9):
    """Open-top steel waste / rubble skip (Mulde) with skid runners and lifting lugs."""
    gmin = _min_ground_rect(sc, wx, wz, yaw_deg, L, W)
    base_y = gmin - 0.010
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.0, 0.0, 0.14, 1.42, 3.30, 1.72, mat, uv_scale=1.6)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.0, 0.0, 1.42, 1.448, 3.06, 1.58, "plinth_dark_de", uv_scale=1.2)
    for sy in (-0.86, 0.86):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.0, sy, 1.42, 1.50, 3.42, 0.14, mat, uv_scale=1.6)
    for sx in (-1.62, 1.62):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, sx, 0.0, 1.42, 1.50, 0.18, 1.58, mat, uv_scale=1.6)
    for sy in (-0.62, 0.62):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, 0.0, sy, 0.0, 0.15, 3.36, 0.16, "DarkMetalFrameDE", uv_scale=1.4)
    for sx in (-1.10, 0.0, 1.10):
        _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, sx, 0.0, 0.16, 1.44, 0.10, 1.78, "DarkMetalFrameDE", uv_scale=1.4)
    for sx in (-1.45, 1.45):
        for sy in (-0.70, 0.70):
            _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, sx, sy, 1.50, 1.66, 0.12, 0.10, "GalvSteelDE", uv_scale=0.8)
    _add_oriented_box_world(sc, wx, wz, base_y, yaw_deg, -1.69, 0.0, 0.98, 1.14, 0.03, 1.40, "SafetyYellowDE", uv_scale=1.0)
    sc.prop_anchors.append({
        "kind": "waste_skip", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(base_y, 3), "bottom_y": round(base_y, 3),
        "embed_m": 0.010,
    })
    sc.register_collision_box(
        f"{sc.name}_skip_{len(sc.collision_boxes)+1:02d}", "waste_skip",
        wx, wz, float(L), float(W), -float(yaw_deg), base_y, 1.70,
    )
    return True


def _add_loading_dock(sc, wx, wz, yaw_deg, width=3.2, depth=2.0, sign_key=None):
    """Industrial loading dock bay against a wall (local +Y faces wall at y=+depth/2)."""
    gmin = _min_ground_rect(sc, wx, wz, yaw_deg, width, depth)
    base_y = gmin - 0.30
    gmax = max(float(sc.ground_y(*_l2w_pt(wx, wz, yaw_deg, lx, ly)))
               for lx in (-width * 0.4, 0.0, width * 0.4) for ly in (-0.6, 0.0, 0.6))
    g_top = gmax + 0.20
    # raised concrete dock apron / platform (buried skirt)
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, 0.32, base_y, g_top, width - 0.14, 1.30, "concrete_conc", uv_scale=1.4)
    # dark roll-up door panel + rubber dock seals
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, 0.93, g_top - 0.02, g_top + 2.42, width - 0.96, 0.05, "ShutterGreyDE", uv_scale=1.4)
    for lx in (-(width * 0.5 - 0.30), width * 0.5 - 0.30):
        _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, lx, 0.74, g_top + 0.02, g_top + 2.55, 0.30, 0.32, "DockRubberDE", uv_scale=1.0)
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, 0.74, g_top + 2.40, g_top + 2.74, width - 0.92, 0.32, "DockRubberDE", uv_scale=1.0)
    # dock bumpers + steel leveler plate + yellow tread strips
    for lx in (-(width * 0.5 - 0.44), width * 0.5 - 0.44):
        _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, lx, -0.34, g_top - 0.28, g_top + 0.20, 0.34, 0.14, "DockRubberDE", uv_scale=1.0)
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, -0.18, g_top + 0.005, g_top + 0.038, width - 0.72, 0.62, "GalvSteelDE", uv_scale=1.2)
    for ly in (-0.38, -0.18, 0.02):
        _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, ly, g_top + 0.038, g_top + 0.052, width - 0.84, 0.06, "SafetyYellowDE", uv_scale=0.9)
    # yellow steel guard bollards at front corners (with black band)
    for lx in (-(width * 0.5 - 0.14), width * 0.5 - 0.14):
        _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, lx, -0.78, base_y, base_y + 1.02, 0.18, 0.18, "SafetyYellowDE", uv_scale=1.2)
        _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, lx, -0.78, base_y + 0.58, base_y + 0.72, 0.20, 0.20, "DockRubberDE", uv_scale=1.0)
    # header beam + optional bay sign facing approach (-local Y)
    _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, 0.66, g_top + 2.78, g_top + 2.98, 2.10, 0.10, "DarkMetalFrameDE", uv_scale=1.2)
    if sign_key:
        uv_rect = (0.0, 0.0, 1.0, 1.0)
        if isinstance(sign_key, (tuple, list)) and len(sign_key) == 2 and isinstance(sign_key[1], (tuple, list)):
            sign_key, uv_rect = sign_key[0], sign_key[1]
        _add_oriented_box_world(sc, wx, wz, 0.0, yaw_deg, 0.0, 0.60, g_top + 2.80, g_top + 2.96, 1.86, 0.04, "DarkMetalFrameDE", uv_scale=1.0)
        pts_s = [_xform_point(wx, wz, 0.0, yaw_deg, -0.91, 0.56, g_top + 2.81),
                 _xform_point(wx, wz, 0.0, yaw_deg, 0.91, 0.56, g_top + 2.81),
                 _xform_point(wx, wz, 0.0, yaw_deg, 0.91, 0.56, g_top + 2.95),
                 _xform_point(wx, wz, 0.0, yaw_deg, -0.91, 0.56, g_top + 2.95)]
        _emit_wquad(sc, pts_s, sign_key, uv_mode="away", ref_xz=(wx, wz), uv_rect=uv_rect)
    sc.prop_anchors.append({
        "kind": "loading_dock", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(base_y, 3), "bottom_y": round(base_y, 3),
        "embed_m": 0.30,
    })
    sc.register_collision_box(
        f"{sc.name}_dock_{len(sc.collision_boxes)+1:02d}", "loading_dock",
        wx, wz, float(width), float(depth), -float(yaw_deg), base_y, 3.05,
    )
    return True


def _add_tree_pit_safe(sc, wx, wz, size=1.30, edge_w=0.10):
    """Granite-bordered Baumscheibe soil pit with buried outer skirt (slope-safe, 0 levitation)."""
    # Cycle 6: never weld a flat granite tree-pit frame to a sloped sidewalk component
    # (would create a curb_wavy step at the pit/sidewalk junction); keep >= 2.2 m clearance.
    import numpy as _np
    for cp in getattr(sc, "curb_profiles", ()) or ():
        pp = cp.get("pts_xz")
        if pp is None or len(pp) == 0:
            continue
        arr = _np.asarray(pp, dtype=_np.float64)
        d2 = (arr[:, 0] - wx) ** 2 + (arr[:, 1] - wz) ** 2
        if float(d2.min()) < 2.2 * 2.2:
            return False
    half = 0.5 * float(size)
    ew = float(edge_w)
    outer = half + ew
    for dx in (-outer - 0.05, 0.0, outer + 0.05):
        for dz in (-outer - 0.05, 0.0, outer + 0.05):
            if sc.is_asphalt(wx + dx, wz + dz):
                return False
    gs = []
    for dx in (-outer, 0.0, outer):
        for dz in (-outer, 0.0, outer):
            gs.append(float(sc.ground_y(wx + dx, wz + dz)))
    gmax, gmin = max(gs), min(gs)
    y_top = gmax + 0.032
    y_soil = y_top - 0.038
    y_bot = gmin - 0.16
    ctr = (wx, wz)
    o0, o1, i0, i1 = -outer, outer, -half, half
    # top granite frame (4 strips)
    for (xa, xb, za, zb) in ((o0, i0, o0, o1), (i1, o1, o0, o1), (i0, i1, o0, i0), (i0, i1, i1, o1)):
        _emit_wquad(sc, [(wx + xa, y_top, wz + za), (wx + xb, y_top, wz + za),
                         (wx + xb, y_top, wz + zb), (wx + xa, y_top, wz + zb)],
                    "BordsteinGranitDE", uv_mode="up")
    # outer buried skirt (concrete)
    for (ax, az, bx, bz) in ((o0, o0, o1, o0), (o1, o0, o1, o1), (o1, o1, o0, o1), (o0, o1, o0, o0)):
        _emit_wquad(sc, [(wx + ax, y_bot, wz + az), (wx + bx, y_bot, wz + bz),
                         (wx + bx, y_top, wz + bz), (wx + ax, y_top, wz + az)],
                    "concrete_conc", uv_mode="away", ref_xz=ctr)
    # inner vertical faces down to soil
    for (ax, az, bx, bz) in ((i0, i0, i1, i0), (i1, i0, i1, i1), (i1, i1, i0, i1), (i0, i1, i0, i0)):
        _emit_wquad(sc, [(wx + ax, y_soil, wz + az), (wx + bx, y_soil, wz + bz),
                         (wx + bx, y_top, wz + bz), (wx + ax, y_top, wz + az)],
                    "BordsteinGranitDE", uv_mode="toward", ref_xz=ctr)
    # dark soil bed
    _emit_wquad(sc, [(wx + i0, y_soil, wz + i0), (wx + i1, y_soil, wz + i0),
                     (wx + i1, y_soil, wz + i1), (wx + i0, y_soil, wz + i1)],
                "BaumscheibeSoilDE", uv_mode="up")
    return True


def _nearest_asphalt_dist(sc, x, z, max_r=5.6):
    for k in range(1, 5):
        r = 0.6 * k
        for a in range(8):
            ang = a * math.pi / 4.0
            if sc.is_asphalt(x + r * math.cos(ang), z + r * math.sin(ang)):
                return r
    d = 2.4
    while d <= max_r + 1e-6:
        for a in range(16):
            ang = a * math.pi / 8.0
            if sc.is_asphalt(x + d * math.cos(ang), z + d * math.sin(ang)):
                return d
        d += 0.4
    return 99.0


def _tree_prop_clear(sc, x, z, r=1.05):
    for a in sc.prop_anchors:
        k = str(a.get("kind", ""))
        if k in ("lamp", "pedestrian_refuge"):
            continue
        px, pz = a.get("pos_xz", (0.0, 0.0))
        if math.hypot(px - x, pz - z) < r:
            return False
    return True


def _add_tree_guard(sc, wx, wz):
    """Lean galvanized iron tree guard (3 posts + 2 ring hoops) around a street tree trunk."""
    pts = []
    for k in range(3):
        a = k * 2.0 * math.pi / 3.0 + 0.35
        pts.append((wx + 0.36 * math.cos(a), wz + 0.36 * math.sin(a)))
    gs = [float(sc.ground_y(wx, wz))] + [float(sc.ground_y(px, pz)) for (px, pz) in pts]
    gmax, gmin = max(gs), min(gs)
    y_bot = gmin - 0.14
    y_top = gmax + 1.28
    for (px, pz) in pts:
        b = sc.to_local(px, y_bot, pz)
        t = sc.to_local(px, y_top, pz)
        sc.mesh.add_cylinder_world(b[0], b[1], b[2], t[2], 0.022, "GalvSteelDE", segs=6, cap_top=True)
    for yh in (gmax + 0.46, gmax + 1.10):
        for k in range(3):
            ax, az = pts[k]
            bx, bz = pts[(k + 1) % 3]
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            seg = math.hypot(bx - ax, bz - az)
            ang = math.degrees(math.atan2(-(bz - az), bx - ax))
            _add_oriented_box_world(sc, mx, mz, 0.0, ang, 0.0, 0.0, yh - 0.018, yh + 0.018,
                                    seg, 0.036, "GalvSteelDE", uv_scale=1.1)
    return True


def _obb_corners_geom(wx, wz, yaw_deg, L, W):
    a = math.radians(float(yaw_deg))
    c, s = math.cos(a), math.sin(a)
    return [(wx + c * lx - s * ly, wz - (s * lx + c * ly))
            for (lx, ly) in ((-L * 0.5, -W * 0.5), (L * 0.5, -W * 0.5), (L * 0.5, W * 0.5), (-L * 0.5, W * 0.5))]


def _yard_spot_ok(sc, bounds, placed_fps, wx, wz, yaw_deg, L, W):
    x0, x1, z0, z1 = bounds
    cs = _obb_corners_geom(wx, wz, yaw_deg, L, W)
    xs = [p[0] for p in cs]
    zs = [p[1] for p in cs]
    if not (x0 + 1.9 <= min(xs) and max(xs) <= x1 - 1.9 and z0 + 1.9 <= min(zs) and max(zs) <= z1 - 1.9):
        return False
    a = math.radians(float(yaw_deg))
    c, s = math.cos(a), math.sin(a)
    for i in range(5):
        for j in range(3):
            lx = -(L * 0.45) + L * 0.90 * i / 4.0
            ly = -(W * 0.45) + W * 0.90 * j / 2.0
            px = wx + c * lx - s * ly
            pz = wz - (s * lx + c * ly)
            if sc.is_asphalt(px, pz):
                return False
    for (zl, wl) in ((L + 0.50, W + 0.50), (L + 0.20, W + 0.20)):
        for (px, pz) in _obb_corners_geom(wx, wz, yaw_deg, zl, wl):
            if sc.is_asphalt(px, pz):
                return False
        for k in range(4):
            p0 = _obb_corners_geom(wx, wz, yaw_deg, zl, wl)[k]
            p1 = _obb_corners_geom(wx, wz, yaw_deg, zl, wl)[(k + 1) % 4]
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            if sc.is_asphalt(mx, mz):
                return False
    rect_poly = _ensure_ccw_pts(cs)
    for fp in placed_fps:
        if _poly_intersects(rect_poly, fp):
            return False
    for an in sc.prop_anchors:
        px, pz = an.get("pos_xz", (0.0, 0.0))
        if min(xs) - 0.45 <= px <= max(xs) + 0.45 and min(zs) - 0.45 <= pz <= max(zs) + 0.45:
            return False
    return True


def _add_yard_props(sc, cfg, bounds, placed_fps, prop_obstacles, veg_obstacles):
    n_yard = 0
    sign_key = None
    for spec in cfg.get("yards", ()):
        kind = spec[0]
        wx, wz, yaw = float(spec[1]), float(spec[2]), float(spec[3])
        if kind == "trailer":
            L, W = 9.2, 2.46
            if not _yard_spot_ok(sc, bounds, placed_fps, wx, wz, yaw, L, W):
                print(f"  [yard reject] trailer @ ({wx:.1f},{wz:.1f})")
                continue
            body = spec[4] if len(spec) > 4 else "TrailerWhiteDE"
            accent = spec[5] if len(spec) > 5 else "TrailerBlueDE"
            _add_semi_trailer(sc, wx, wz, yaw, body_mat=body, accent_mat=accent, L=L, W=W)
        elif kind in ("van", "sedan", "wagon"):
            if kind == "van":
                L, W = 4.95, 1.92
            elif kind == "wagon":
                L, W = 4.62, 1.80
            else:
                L, W = 4.46, 1.78
            if not _yard_spot_ok(sc, bounds, placed_fps, wx, wz, yaw, L, W):
                print(f"  [yard reject] {kind} @ ({wx:.1f},{wz:.1f})")
                continue
            # require flat ground across footprint (avoid wheel sink / levitation)
            gs = []
            for iu in range(5):
                for iv in range(3):
                    lx_ = -(L * 0.44) + (L * 0.88) * iu / 4.0
                    ly_ = -(W * 0.42) + (W * 0.84) * iv / 2.0
                    pxy = _l2w_pt(wx, wz, yaw, lx_, ly_)
                    gs.append(float(sc.ground_y(pxy[0], pxy[1])))
            if max(gs) - min(gs) > 0.055:
                print(f"  [yard reject] {kind} slope @ ({wx:.1f},{wz:.1f}) spread={max(gs)-min(gs):.3f}")
                continue
            color = spec[4] if len(spec) > 4 else (214, 216, 218)
            add_parked_car(sc, (wx, wz), yaw, style=kind, color=color)
            # keep collision OBB aligned with true vehicle footprint
            if sc.collision_boxes and sc.collision_boxes[-1].get("kind") == "vehicle":
                cb = sc.collision_boxes[-1]
                cb["yawDeg"] = round(-yaw, 2)
                rad = math.radians(-yaw)
                ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
                hx = 0.5 * L * ca + 0.5 * W * sa
                hz = 0.5 * L * sa + 0.5 * W * ca
                cb["aabb"] = [round(wx - hx, 2), round(wx + hx, 2), round(wz - hz, 2), round(wz + hz, 2)]
            # ensure wheel bottoms sit flush on min ground (no float/sink)
            if sc.prop_anchors and str(sc.prop_anchors[-1].get("kind", "")).startswith("car_"):
                pa = sc.prop_anchors[-1]
                gc = float(sc.ground_y(wx, wz))
                if float(pa.get("bottom_y", gc)) - gc > 0.045:
                    print(f"  [yard reject] {kind} float @ ({wx:.1f},{wz:.1f})")
        elif kind == "skip":
            L, W = 3.6, 1.9
            if not _yard_spot_ok(sc, bounds, placed_fps, wx, wz, yaw, L, W):
                print(f"  [yard reject] skip @ ({wx:.1f},{wz:.1f})")
                continue
            _add_skip(sc, wx, wz, yaw)
        elif kind == "dock":
            L, W = 3.2, 2.0
            if not _yard_spot_ok(sc, bounds, placed_fps, wx, wz, yaw, L, W):
                print(f"  [yard reject] dock @ ({wx:.1f},{wz:.1f})")
                continue
            if sign_key is None:
                sign_key = _sign_for(sc, "RAMPE 1-5")
            _add_loading_dock(sc, wx, wz, yaw, width=L, depth=W, sign_key=sign_key)
        else:
            continue
        n_yard += 1
        cs = _obb_corners_geom(wx, wz, yaw, L, W)
        xs = [p[0] for p in cs]
        zs = [p[1] for p in cs]
        bx = (min(xs) - 0.35, max(xs) + 0.35, min(zs) - 0.35, max(zs) + 0.35)
        prop_obstacles.append(bx)
        veg_obstacles.append(bx)
    return n_yard


# ---------------------------------------------------------------------------
# Block detail application
# ---------------------------------------------------------------------------

def _collect_street_candidates(streets_osm, bounds, extra_segs=()):
    x0, x1, z0, z1 = bounds
    cands = []
    for nm, hw, pa, pb in extra_segs:
        ax, az, bx, bz = float(pa[0]), float(pa[1]), float(pb[0]), float(pb[1])
        L0 = math.hypot(bx - ax, bz - az)
        nseg0 = max(1, int(math.ceil(L0 / 28.0)))
        for k in range(nseg0):
            cands.append((nm, hw,
                          (ax + (bx - ax) * k / float(nseg0), az + (bz - az) * k / float(nseg0)),
                          (ax + (bx - ax) * (k + 1) / float(nseg0), az + (bz - az) * (k + 1) / float(nseg0))))
    for st in streets_osm:
        hw = (st.get("highway") or "").lower()
        if hw not in ("primary", "secondary", "tertiary", "residential", "unclassified"):
            continue
        pts = st.get("geometry_world") or []
        if len(pts) < 2:
            continue
        nm = st.get("name") or st.get("id") or "street"
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            ax, az, bx, bz = float(a[0]), float(a[1]), float(b[0]), float(b[1])
            L = math.hypot(bx - ax, bz - az)
            if L < 9.0:
                continue
            # only keep segments whose midpoint or endpoints are near this block
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (x0 - 8.0 <= mx <= x1 + 8.0 and z0 - 8.0 <= mz <= z1 + 8.0):
                continue
            nseg = max(1, int(math.ceil(L / 28.0)))
            for k in range(nseg):
                pa = (ax + (bx - ax) * k / float(nseg), az + (bz - az) * k / float(nseg))
                pb = (ax + (bx - ax) * (k + 1) / float(nseg), az + (bz - az) * (k + 1) / float(nseg))
                cands.append((nm, hw, pa, pb))
    # prioritize primary/secondary/tertiary, then residential
    rank = {"primary": 0, "secondary": 1, "tertiary": 2, "unclassified": 3, "residential": 4}
    cands.sort(key=lambda c: (rank.get(c[1], 5), -math.hypot(c[3][0] - c[2][0], c[3][1] - c[2][1])))
    return cands


def _apply_block_details(sc, cfg, bounds, streets_osm, placed_fps, landmark_polys, landmark_veg_boxes,
                         placed_trees, placed_bboxes):
    key = cfg["key"]
    prop_obstacles = [(a - 0.25, b + 0.25, c - 0.25, d + 0.25) for (a, b, c, d) in placed_bboxes]
    veg_obstacles = [(a - 1.25, b + 1.25, c - 1.25, d + 1.25) for (a, b, c, d) in placed_bboxes] + list(landmark_veg_boxes)
    avoid_bboxes = []
    for poly in list(placed_fps) + list(landmark_polys):
        bx = _poly_bbox(poly)
        avoid_bboxes.append((bx[0], bx[1], bx[2], bx[3], poly))

    # 0) Cycle 5: raised, bevel-edged hard waiting aprons / bus stop terraces
    terraces = []
    n_ramps = 0
    n_strips = 0
    for tspec in cfg.get("terraces", ()):
        ter = _emit_block_terrace(sc, tspec)
        if ter is not None:
            terraces.append(ter)
            cs = [_l2w_pt(ter["cx"], ter["cz"], ter["yaw"], p[0], p[1]) for p in ter["poly"]]
            tbx = (min(q[0] for q in cs) - 0.3, max(q[0] for q in cs) + 0.3,
                   min(q[1] for q in cs) - 0.3, max(q[1] for q in cs) + 0.3)
            veg_obstacles.append(tbx)
            # Cycle 6: sloped concrete/granite road-side taper ramps + yellow boarding strips
            for rspec in tspec.get("ramps", ()):
                p0, p1, rwid = rspec[0], rspec[1], float(rspec[2])
                yfrac = rspec[3] if len(rspec) > 3 else None
                if _emit_taper_ramp(sc, ter, p0, p1, rwid, yellow_frac=yfrac):
                    n_ramps += 1
                    if _DBG_PLACE:
                        print(f"  [dbg] {key} ramp OK {p0}->{p1}")
                else:
                    print(f"  [ramp skip] {key} ramp {p0}->{p1}")
            for sspec in tspec.get("strips", ()):
                lx, ly, Lx, Ly, syaw = sspec[:5]
                if _deck_yellow_strip(sc, ter, lx, ly, Lx, Ly, syaw):
                    n_strips += 1
                    if _DBG_PLACE:
                        print(f"  [dbg] {key} strip OK ({lx},{ly}) {Lx}x{Ly}")
            for gspec in tspec.get("gstrips", ()):
                lx0, ly0, lx1, ly1, sw = gspec[:5]
                if _emit_tactile_strip(sc, ter["cx"], ter["cz"], ter["yaw"], lx0, ly0, lx1, ly1, sw):
                    n_strips += 1

    # 1) sidewalks (grade-adaptive expanded coverage)
    cands = _collect_street_candidates(streets_osm, bounds, extra_segs=cfg.get("extra_streets", ()))
    n_sw = 0
    tried = 0
    curb_pts = []
    for (nm, hw, pa, pb) in cands:
        if n_sw >= cfg.get("n_sidewalk", 2):
            break
        if tried >= cfg.get("sw_tried", 220):
            break
        tried += 1
        if _add_smart_sidewalk(sc, pa, pb, bounds, cfg.get("sidewalk_width", 1.85), avoid_bboxes, curb_pts):
            n_sw += 1
            if _DBG_PLACE:
                print(f"  [dbg] {key} sw#{n_sw} ({pa[0]:.1f},{pa[1]:.1f})->({pb[0]:.1f},{pb[1]:.1f}) {nm}")

    # 2) crosswalks (RM_ZebraStripeDE, auto-aligned to actual asphalt corridors)
    n_zw = 0
    for spec in cfg.get("crosswalks", ()):
        try:
            if spec and spec[0] == "auto":
                n_zw += _add_auto_zebra(sc, spec[1], spec[2], width=spec[3] if len(spec) > 3 else 2.7)
            else:
                p0, p1, w = spec
                n_zw += _add_rm_zebra(sc, p0, p1, width=w)
        except Exception:
            pass

    # 2b) pedestrian refuge islands (kerbed Querungshilfe islands, strictly off asphalt)
    n_isl = 0
    for isl in cfg.get("islands", ()):
        cx_i, cz_i, Li, Wi, degi = isl[0], isl[1], isl[2], isl[3], isl[4]
        isigns = isl[5] if len(isl) > 5 else ()
        if _add_refuge_island(sc, cx_i, cz_i, Li, Wi, degi, bounds, prop_obstacles, signs=isigns):
            n_isl += 1
            a_r = math.radians(float(degi))
            ux_i, uz_i = math.cos(a_r), math.sin(a_r)
            vx_i, vz_i = -uz_i, ux_i
            bx_pts = [(cx_i + ux_i * s + vz_i * t, cz_i + uz_i * s + vx_i * t)
                      for s in (-Li * 0.5, Li * 0.5) for t in (-Wi * 0.5, Wi * 0.5)]
            ibox = (min(p[0] for p in bx_pts) - 0.35, max(p[0] for p in bx_pts) + 0.35,
                    min(p[1] for p in bx_pts) - 0.35, max(p[1] for p in bx_pts) + 0.35)
            prop_obstacles.append(ibox)
            veg_obstacles.append(ibox)

    # 3) streetlamps
    n_lamps = 0
    for row in cfg.get("lamp_groups", (cfg.get("lamps", ()),)):
        n_lamps += _safe_lamp_row(sc, list(row), bounds, obstacles=prop_obstacles)

    # 4) hedges
    hedge_segs = []
    for (seg, hgt, wd, sd) in cfg.get("hedges", ()):
        res = _safe_hedge(sc, seg, bounds, prop_obstacles, sd, height=hgt, width=wd)
        if res is not None:
            hedge_segs.append(res)

    # 5) props (Cycle 5: lifted onto live FSB max ground / waiting terrace so nothing sinks)
    def add_obs(px, pz, r=0.45):
        prop_obstacles.append((px - r, px + r, pz - r, pz + r))

    def _begin_prop():
        return len(sc.mesh.verts), len(sc.prop_anchors), len(sc.collision_boxes)

    def _finish_prop(pos_w, marks, trim=0.015):
        v0, a0, c0 = marks
        if len(sc.prop_anchors) > a0:
            _settle_prop(sc, pos_w, v0, a0, c0, terraces=terraces, min_dy=0.015, trim=trim)

    for spec in cfg.get("props", ()):
        kind = spec[0]
        wx, wz = spec[1], spec[2]
        yaw = spec[3] if len(spec) > 3 else 0.0
        if kind == "planter":
            seed = spec[4] if len(spec) > 4 else 11
            p = _safe_spot(sc, wx, wz, bounds, radius_check=1.1, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    furniture_de.add_hex_concrete_planter(sc, p, yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=seed)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.75)
                except Exception as e:
                    print(f"  [prop warn] planter @ {p}: {e}")
        elif kind == "bench":
            p = _safe_spot(sc, wx, wz, bounds, radius_check=1.25, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    furniture_de.add_german_park_bench(sc, p, yaw=yaw, length=1.8)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.95)
                except Exception as e:
                    print(f"  [prop warn] bench @ {p}: {e}")
        elif kind == "post":
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.8, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    furniture_de.add_deutsche_post_box(sc, p, yaw=yaw)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.6)
                except Exception as e:
                    print(f"  [prop warn] post @ {p}: {e}")
        elif kind == "bollard":
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.55, obstacles=prop_obstacles)
            if p is not None:
                try:
                    style = spec[4] if len(spec) > 4 else "drop_post"
                    marks = _begin_prop()
                    furniture_de.add_stvo_bollard(sc, p, yaw=yaw, style=style)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.35)
                except Exception as e:
                    print(f"  [prop warn] bollard @ {p}: {e}")
        elif kind == "sign":
            code = spec[4] if len(spec) > 4 else "Z205"
            hgt = 2.35 if code == "H" else 2.2
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.75, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    sc.add_stvo_sign(p, yaw=yaw, code=code, height=hgt)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.45)
                except Exception as e:
                    print(f"  [sc prop warn] sign {code} @ {p}: {e}")
        elif kind == "pylon":
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.75, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    furniture_de.add_nvv_stop_pylon(sc, p, yaw=yaw)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.65)
                except Exception as e:
                    print(f"  [prop warn] pylon @ {p}: {e}")
        elif kind == "shelter":
            bays = spec[4] if len(spec) > 4 else 2
            p = _safe_spot(sc, wx, wz, bounds, radius_check=2.65, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    sc.add_bus_shelter(p, yaw=yaw, bays=bays, style="de_glass_dark")
                    _finish_prop(p, marks, trim=0.026)
                    add_obs(p[0], p[1], 2.6)
                except Exception as e:
                    print(f"  [sc prop warn] shelter @ {p}: {e}")
        elif kind == "recycle":
            bins = spec[4] if len(spec) > 4 else ("weiss", "braun", "gruen")
            p = _safe_spot(sc, wx, wz, bounds, radius_check=1.65, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    furniture_de.add_glass_recycling_bank(sc, p, yaw=yaw, bins=bins)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 1.5)
                except Exception as e:
                    print(f"  [prop warn] recycle @ {p}: {e}")
        elif kind == "meter":
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.72, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    furniture_de.add_parking_meter_de(sc, p, yaw=yaw)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.5)
                except Exception as e:
                    print(f"  [prop warn] meter @ {p}: {e}")
        elif kind == "bin":
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.55, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    _add_litter_bin(sc, p[0], p[1], yaw=yaw)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 0.35)
                except Exception as e:
                    print(f"  [prop warn] bin @ {p}: {e}")
        elif kind == "wheelbin":
            cidx = int(spec[4]) if len(spec) > 4 else 0
            bmat = ("SkipSteelDE", "DarkMetalFrameDE", "TrailerBlueDE")[cidx % 3]
            p = _safe_spot(sc, wx, wz, bounds, radius_check=0.65, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    _add_wheelie_bin(sc, p[0], p[1], yaw=yaw, color_mat=bmat)
                    add_obs(p[0], p[1], 0.42)
                except Exception as e:
                    print(f"  [prop warn] wheelbin @ {p}: {e}")
        elif kind == "rack":
            hoops = int(spec[4]) if len(spec) > 4 else 3
            p = _safe_spot(sc, wx, wz, bounds, radius_check=1.35, obstacles=prop_obstacles)
            if p is not None:
                try:
                    marks = _begin_prop()
                    _add_bike_rack(sc, p[0], p[1], yaw=yaw, hoops=hoops)
                    _finish_prop(p, marks)
                    add_obs(p[0], p[1], 1.2)
                except Exception as e:
                    print(f"  [prop warn] rack @ {p}: {e}")

    # 5b) Cycle 5: industrial yard life (trailers, delivery vans, waste skips, loading docks)
    n_yard = _add_yard_props(sc, cfg, bounds, placed_fps, prop_obstacles, veg_obstacles)

    # 6) trees: explicit + scatter; Cycle 5 pairs street trees with granite Baumscheiben + iron guards
    n_tr = 0
    n_pits = 0
    n_guards = 0
    placed_pits = []
    placed_guards = []
    keep_treepits = bool(cfg.get("keep_treepits", False))
    for i, (tx, tz, sp, scv) in enumerate(cfg.get("trees", ())):
        pre = len(sc.tree_instances)
        if _safe_tree(sc, tx, tz, bounds, placed_trees, obstacles=veg_obstacles, hedge_segs=hedge_segs,
                      species=sp, scale=scv, yaw=(int(tx) * 13 + i * 23) % 360, min_sep=7.4):
            n_tr += 1
            if len(sc.tree_instances) > pre:
                t_ent = sc.tree_instances[-1]
                px_t, pz_t = float(t_ent["x"]), float(t_ent["z"])
                d_road = _nearest_asphalt_dist(sc, px_t, pz_t, max_r=4.6)
                if d_road >= 1.0 and _tree_prop_clear(sc, px_t, pz_t, r=1.05):
                    if all(math.hypot(px_t - q[0], pz_t - q[1]) > 2.4 for q in placed_pits):
                        if _add_tree_pit_safe(sc, px_t, pz_t, size=1.30):
                            n_pits += 1
                            placed_pits.append((px_t, pz_t))
                            if _DBG_PLACE:
                                print(f"  [dbg] {key} explicit pit @ ({px_t:.1f},{pz_t:.1f}) d={d_road:.2f} i={i}")
                            if d_road <= cfg.get("guard_road_max", 4.2) and n_guards < cfg.get("max_guards", 6):
                                try:
                                    if _add_tree_guard(sc, px_t, pz_t):
                                        n_guards += 1
                                        placed_guards.append((px_t, pz_t))
                                        if _DBG_PLACE:
                                            print(f"  [dbg] {key} explicit GUARD @ ({px_t:.1f},{pz_t:.1f}) d={d_road:.2f} i={i} n={n_guards}")
                                except Exception:
                                    pass
                        elif _DBG_PLACE:
                            print(f"  [dbg] {key} explicit pit FAIL @ ({px_t:.1f},{pz_t:.1f}) d={d_road:.2f} i={i}")
    sc_cnt, sc_seed = cfg.get("scatter", (22, 3000))
    n_tr += _scatter_trees(sc, bounds, placed_trees, sc_cnt, sc_seed, veg_obstacles, hedge_segs, min_sep=7.5)
    # Cycle 6: extend Baumscheiben + iron tree guards onto kerbside scatter trees (d_road <= guard_road_max)
    if cfg.get("guard_scatter", True) and n_guards < cfg.get("max_guards", 6):
        for (tx_s, tz_s) in list(placed_trees):
            if n_guards >= cfg.get("max_guards", 6):
                break
            if any(math.hypot(tx_s - q[0], tz_s - q[1]) < 3.0 for q in placed_pits):
                continue
            d_r = _nearest_asphalt_dist(sc, tx_s, tz_s, max_r=4.6)
            if not (1.05 <= d_r <= cfg.get("guard_road_max", 4.2)):
                continue
            if not _tree_prop_clear(sc, tx_s, tz_s, r=1.05):
                continue
            pit_ok = _add_tree_pit_safe(sc, tx_s, tz_s, size=1.30)
            if pit_ok:
                n_pits += 1
                placed_pits.append((tx_s, tz_s))
                if _DBG_PLACE:
                    print(f"  [dbg] {key} scatter pit @ ({tx_s:.1f},{tz_s:.1f}) d={d_r:.2f}")
                try:
                    if _add_tree_guard(sc, tx_s, tz_s):
                        n_guards += 1
                        placed_guards.append((tx_s, tz_s))
                        if _DBG_PLACE:
                            print(f"  [dbg] {key} scatter GUARD @ ({tx_s:.1f},{tz_s:.1f}) d={d_r:.2f} n={n_guards}")
                except Exception:
                    pass
            elif _DBG_PLACE:
                print(f"  [dbg] {key} scatter pit FAIL @ ({tx_s:.1f},{tz_s:.1f}) d={d_r:.2f}")
    # Cycle 7: SV-camera-biased iron tree guards + Baumscheiben on validated in-frame street trees
    for tgt in cfg.get("sv_guard_trees", ()):
        gx, gz = float(tgt[0]), float(tgt[1])
        best = None
        bd = 2.6
        for (tx_s, tz_s) in placed_trees:
            d_q = math.hypot(tx_s - gx, tz_s - gz)
            if d_q < bd:
                bd = d_q
                best = (tx_s, tz_s)
        if best is None:
            continue
        tx_s, tz_s = best
        if any(math.hypot(tx_s - q[0], tz_s - q[1]) < 1.2 for q in placed_guards):
            continue
        if not any(math.hypot(tx_s - q[0], tz_s - q[1]) < 2.4 for q in placed_pits):
            if _add_tree_pit_safe(sc, tx_s, tz_s, size=1.30):
                n_pits += 1
                placed_pits.append((tx_s, tz_s))
                if _DBG_PLACE:
                    print(f"  [dbg] {key} sv pit @ ({tx_s:.1f},{tz_s:.1f})")
        if n_guards < cfg.get("max_guards_hard", 14) and _tree_prop_clear(sc, tx_s, tz_s, r=1.05):
            try:
                if _add_tree_guard(sc, tx_s, tz_s):
                    n_guards += 1
                    placed_guards.append((tx_s, tz_s))
                    if _DBG_PLACE:
                        print(f"  [dbg] {key} sv GUARD @ ({tx_s:.1f},{tz_s:.1f}) n={n_guards}")
            except Exception:
                pass
    return {"sidewalks": n_sw, "zebra_bars": n_zw, "lamps": n_lamps, "hedges": len(hedge_segs),
            "islands": n_isl, "trees": n_tr, "terraces": len(terraces), "yard": n_yard,
            "treepits": n_pits, "guards": n_guards, "ramps": n_ramps, "strips": n_strips}


# ---------------------------------------------------------------------------
# Block configurations (8 disjoint partition of KS-096 bbox)
# ---------------------------------------------------------------------------

SHOTS_N = [
    ((8014.2, -10771.8), (8025.1, -10771.8), 2.8),
    ((8018.4, -10747.4), (8029.6, -10747.4), 2.8),
    ((8012.0, -10770.0), (8012.0, -10664.7), 2.7),  # guarded: placed 0 if not fully asphalt
]


def _block_configs():
    return [
        {
            "key": "wgs", "id": "ks096_w_gewerbe_south",
            "name": "KS-096 Ihringshausen West Gewerbe / Tischlerei & Wiesental",
            "bounds": (7400.0, 7875.0, -10850.0, -10320.0), "anchor": (7637.5, -10585.0),
            "n_sidewalk": 16, "sw_tried": 360, "guard_road_max": 4.6,
            "extra_streets": [
                ("Moenchswiese yard", "residential", (7760.0, -10698.0), (7788.0, -10712.0)),
                ("Werkstrasse NW", "residential", (7528.0, -10804.0), (7562.0, -10732.0)),
                ("Werkstrasse S", "residential", (7658.0, -10492.0), (7748.0, -10464.0)),
                ("Moenchswiese S", "residential", (7612.0, -10742.0), (7646.0, -10676.0)),
            ],
            "crosswalks": [],
            "lamps": [(7612.0, -10742.0), (7644.0, -10674.0), (7686.0, -10608.0), (7592.0, -10486.0), (7726.0, -10538.0), (7538.0, -10710.0)],
            "hedges": [
                (((7538.0, -10542.0), (7558.0, -10542.0)), 1.05, 0.78, 301),
                (((7692.0, -10488.0), (7712.0, -10488.0)), 1.08, 0.78, 303),
                (((7562.0, -10806.0), (7582.0, -10806.0)), 1.10, 0.78, 305),
                (((7790.0, -10642.0), (7810.0, -10642.0)), 1.10, 0.78, 307),
                (((7610.0, -10536.0), (7610.0, -10520.0)), 1.08, 0.78, 308),
            ],
            "props": [
                ("planter", 7768.0, -10698.0, 0.2, 11), ("planter", 7568.0, -10530.0, 0.0, 12),
                ("planter", 7610.0, -10536.0, 0.0, 13), ("planter", 7718.0, -10530.0, 0.2, 14),
                ("bench", 7591.8, -10487.0, 0.0), ("bench", 7752.0, -10718.0, 90.0),
                ("bench", 7710.0, -10500.0, 0.0),
                ("post", 7726.0, -10634.0, 0.0),
                ("bollard", 7750.0, -10720.0, 0.0), ("bollard", 7755.0, -10720.0, 0.0),
                ("bollard", 7628.0, -10710.0, 0.0, "urban_bollard"), ("bollard", 7740.0, -10705.0, 0.0, "urban_bollard"),
                ("sign", 7624.0, -10762.0, 0.0, "Z205"), ("sign", 7714.0, -10476.0, 90.0, "Z274-30"),
                ("sign", 7700.0, -10706.0, 180.0, "Z283"), ("sign", 7648.7, -10533.75, 180.0, "Z215"),
                ("bin", 7600.0, -10740.0, 0.0), ("bin", 7660.0, -10690.0, 0.0), ("bin", 7595.0, -10485.0, 0.0),
                ("wheelbin", 7601.0, -10739.2, 0.0, 0), ("wheelbin", 7598.9, -10739.8, 0.0, 1),
                ("wheelbin", 7661.0, -10689.4, 90.0, 2), ("wheelbin", 7596.0, -10484.2, 0.0, 0),
                ("rack", 7628.0, -10706.0, 0.0, 3), ("rack", 7740.0, -10701.0, 0.0, 3),
                ("treepit", 7660.0, -10690.0, 0.0, 1.35), ("treepit", 7592.0, -10510.0, 0.0, 1.35),
            ],
            "trees": [
                (7456.0, -10816.0, "oak", 0.96), (7492.0, -10768.0, "linden", 0.92),
                (7532.0, -10822.0, "birch", 0.88), (7514.0, -10546.0, "linden", 0.90),
                (7618.0, -10526.0, "oak", 0.94), (7658.0, -10464.0, "linden", 0.90),
                (7510.0, -10362.0, "oak", 0.94), (7688.0, -10352.0, "linden", 0.90),
                (7452.0, -10654.0, "birch", 0.88), (7748.0, -10354.0, "linden", 0.88),
                (7792.0, -10612.0, "oak", 0.92), (7822.0, -10492.0, "linden", 0.90),
                (7484.0, -10424.0, "conifer", 0.94), (7732.0, -10502.0, "birch", 0.88),
                (7672.0, -10424.0, "oak", 0.92), (7594.0, -10442.0, "conifer", 0.90),
            ],
            "scatter": (28, 3096),
            "yards": [
                ("trailer", 7590.8, -10357.3, -111.0, "TrailerWhiteDE", "TrailerBlueDE"),
                ("trailer", 7837.6, -10654.7, 69.7, "TrailerWhiteDE", "TrailerRedDE"),
                ("van", 7763.4, -10717.7, -110.1, (206, 208, 212)),
                ("van", 7811.3, -10628.8, -20.2, (232, 234, 236)),
                ("skip", 7636.9, -10347.1, 161.4),
                ("skip", 7863.5, -10616.7, -110.0),
                ("dock", 7853.1, -10766.5, -21.2),
                ("dock", 7627.3, -10333.7, -108.6),
                ("sedan", 7586.0, -10466.0, 180.0, (172, 180, 186)),
                ("wagon", 7576.0, -10472.0, 0.0, (70, 84, 100)),
            ],
            "max_guards": 6,
        },
        {
            "key": "wfm", "id": "ks096_w_fasan_mid",
            "name": "KS-096 Fasanenhof West Mid / Simmershaeuser Strasse",
            "bounds": (7400.0, 7875.0, -10320.0, -10185.0), "anchor": (7637.5, -10252.5),
            "n_sidewalk": 18, "sw_tried": 320, "guard_road_max": 4.6, "max_guards_hard": 8,
            "sv_guard_trees": [(7578.0, -10245.0), (7570.0, -10249.0)],
            "extra_streets": [
                ("Simmershaeuser Str N", "residential", (7557.8, -10272.9), (7561.9, -10207.7)),
                ("Simmershaeuser Str S", "residential", (7555.0, -10308.0), (7557.8, -10272.9)),
            ],
            "crosswalks": [],
            "lamps": [(7558.0, -10306.0), (7560.0, -10276.0), (7562.0, -10242.0), (7564.0, -10206.0), (7678.0, -10256.0), (7762.0, -10242.0)],
            "hedges": [
                (((7540.0, -10260.0), (7560.0, -10260.0)), 1.12, 0.78, 311),
                (((7622.0, -10312.0), (7642.0, -10312.0)), 1.08, 0.78, 313),
                (((7728.0, -10168.0), (7748.0, -10168.0)), 1.10, 0.78, 315),
                (((7492.0, -10216.0), (7512.0, -10216.0)), 1.06, 0.78, 317),
                (((7568.0, -10258.0), (7568.0, -10240.0)), 1.08, 0.78, 318),
                (((7736.0, -10246.0), (7736.0, -10230.0)), 1.10, 0.78, 319),
            ],
            "props": [
                ("planter", 7554.0, -10268.0, 0.0, 21), ("planter", 7716.0, -10240.0, 0.3, 22),
                ("planter", 7568.0, -10286.0, 0.1, 23), ("planter", 7742.0, -10252.0, 0.0, 24),
                ("bench", 7570.0, -10292.0, 0.0), ("post", 7626.0, -10298.0, 0.0),
                ("bench", 7700.0, -10268.0, 90.0), ("bench", 7568.0, -10258.0, 0.0),
                ("bollard", 7558.0, -10208.0, 0.0), ("bollard", 7562.0, -10204.0, 0.0),
                ("bollard", 7608.0, -10290.0, 0.0, "urban_bollard"), ("bollard", 7780.0, -10240.0, 0.0, "urban_bollard"),
                ("sign", 7556.0, -10274.0, 0.0, "Z205"), ("sign", 7560.0, -10236.0, 180.0, "Z205"),
                ("sign", 7630.0, -10246.0, 90.0, "Z274-30"), ("sign", 7748.0, -10218.0, 180.0, "Z215"),
                ("bin", 7568.0, -10258.0, 0.0), ("bin", 7780.0, -10240.0, 0.0), ("bin", 7572.0, -10212.0, 0.0),
                ("wheelbin", 7567.2, -10257.2, 180.0, 0), ("wheelbin", 7779.0, -10239.2, 270.0, 1),
                ("wheelbin", 7554.2, -10270.4, 90.0, 0), ("wheelbin", 7567.8, -10215.0, 0.0, 2),
                ("wheelbin", 7574.0, -10243.0, 30.0, 0), ("wheelbin", 7574.0, -10247.0, 30.0, 1),
                ("wheelbin", 7572.0, -10251.0, 30.0, 2),
                ("rack", 7605.0, -10286.0, 0.0, 3), ("rack", 7716.0, -10236.0, 0.0, 3),
                ("treepit", 7568.0, -10258.0, 0.0, 1.35), ("treepit", 7608.0, -10286.0, 0.0, 1.35),
            ],
            "trees": [
                (7432.0, -10234.0, "linden", 0.90), (7498.0, -10206.0, "oak", 0.94),
                (7553.38, -10291.48, "linden", 0.88), (7614.0, -10306.0, "linden", 0.90),
                (7662.0, -10252.0, "birch", 0.88), (7712.0, -10288.0, "linden", 0.90),
                (7768.0, -10214.0, "linden", 0.90), (7822.0, -10208.0, "oak", 0.94),
                (7582.0, -10313.7, "oak", 0.92), (7684.0, -10224.0, "linden", 0.90),
                (7742.0, -10196.0, "birch", 0.88), (7816.0, -10286.0, "linden", 0.90),
                (7540.0, -10196.0, "linden", 0.90), (7482.0, -10282.0, "conifer", 0.92),
                (7784.0, -10264.0, "oak", 0.92), (7628.0, -10228.0, "birch", 0.86),
                (7578.0, -10245.0, "linden", 0.88), (7570.0, -10249.0, "linden", 0.86),
            ],
            "scatter": (32, 3296),
            "yards": [
                ("skip", 7702.8, -10229.2, 159.6),
                ("van", 7704.0, -10197.9, -110.5, (220, 222, 224)),
                ("sedan", 7554.0, -10281.0, 270.0, (168, 174, 182)),
                ("wagon", 7566.0, -10279.0, 90.0, (62, 76, 92)),
            ],
            "max_guards": 6,
        },
        {
            "key": "wfn", "id": "ks096_w_fasan_north",
            "name": "KS-096 Fasanenhof Nord West / Halbe Hecke & Bergmannsstrasse",
            "bounds": (7400.0, 7875.0, -10185.0, -10050.0), "anchor": (7637.5, -10117.5),
            "n_sidewalk": 16, "sw_tried": 320,
            "extra_streets": [
                ("Halbe Hecke mid", "residential", (7822.7, -10076.7), (7776.5, -10088.3)),
                ("Bergmannsstr W", "residential", (7859.1, -10136.6), (7833.0, -10139.4)),
                ("Halbe Hecke S", "residential", (7750.0, -10100.0), (7720.0, -10140.0)),
            ],
            "crosswalks": [],
            "lamps": [(7838.0, -10130.0), (7808.0, -10090.0), (7768.0, -10108.0), (7718.0, -10158.0), (7550.0, -10124.0)],
            "hedges": [
                (((7478.0, -10142.0), (7498.0, -10142.0)), 1.10, 0.78, 321),
                (((7690.0, -10116.0), (7710.0, -10116.0)), 1.08, 0.78, 323),
                (((7812.0, -10164.0), (7832.0, -10164.0)), 1.12, 0.78, 325),
                (((7808.0, -10102.0), (7828.0, -10102.0)), 1.12, 0.78, 326),
                (((7760.0, -10136.0), (7780.0, -10136.0)), 1.06, 0.78, 327),
            ],
            "props": [
                ("planter", 7822.0, -10144.0, 0.0, 31), ("planter", 7650.0, -10096.0, 0.2, 32),
                ("planter", 7818.0, -10090.0, 0.1, 33), ("planter", 7732.0, -10132.0, 0.0, 34),
                ("bench", 7762.0, -10119.5, 90.0), ("post", 7730.0, -10140.0, 0.0),
                ("bench", 7818.0, -10086.0, 0.0),
                ("bollard", 7832.0, -10138.0, 0.0), ("bollard", 7836.0, -10134.0, 0.0),
                ("bollard", 7732.0, -10128.0, 0.0, "urban_bollard"), ("bollard", 7585.0, -10176.0, 0.0, "urban_bollard"),
                ("sign", 7846.0, -10136.0, 0.0, "Z205"), ("sign", 7782.0, -10092.0, 180.0, "Z274-30"),
                ("sign", 7560.0, -10170.0, 0.0, "Z215"),
                ("bin", 7818.0, -10086.0, 0.0), ("bin", 7732.0, -10131.0, 0.0), ("bin", 7762.0, -10120.0, 0.0),
                ("wheelbin", 7819.0, -10085.2, 0.0, 0), ("wheelbin", 7733.0, -10130.2, 90.0, 1),
                ("wheelbin", 7763.0, -10119.2, 0.0, 2), ("wheelbin", 7567.5, -10162.5, 0.0, 0),
                ("rack", 7816.0, -10094.0, 0.0, 3), ("rack", 7732.0, -10136.0, 0.0, 3),
                ("treepit", 7732.0, -10132.0, 0.0, 1.35), ("treepit", 7585.0, -10176.0, 0.0, 1.35),
            ],
            "trees": [
                (7432.0, -10116.0, "linden", 0.90), (7492.0, -10168.0, "oak", 0.94),
                (7575.15, -10086.41, "linden", 0.90), (7717.13, -10106.87, "birch", 0.88),
                (7792.0, -10084.0, "linden", 0.92), (7541.9, -10065.68, "linden", 0.90),
                (7632.0, -10142.0, "oak", 0.94), (7693.98, -10078.79, "linden", 0.90),
                (7766.0, -10156.0, "linden", 0.90), (7832.0, -10084.0, "birch", 0.88),
                (7834.0, -10172.0, "linden", 0.90), (7550.0, -10156.0, "oak", 0.92),
                (7502.0, -10096.0, "conifer", 0.94), (7668.0, -10176.0, "birch", 0.88),
                (7794.0, -10122.0, "oak", 0.92), (7624.0, -10086.0, "conifer", 0.92),
            ],
            "scatter": (28, 3496),
            "yards": [
                ("van", 7772.0, -10145.5, -109.0, (216, 218, 220)),
                ("skip", 7848.3, -10087.5, 160.6),
                ("skip", 7713.4, -10171.4, 160.2),
                ("sedan", 7560.0, -10160.0, 0.0, (150, 156, 164)),
                ("wagon", 7562.0, -10132.0, 0.0, (92, 104, 118)),
            ],
            "max_guards": 7,
        },
        {
            "key": "egsw", "id": "ks096_e_gewerbe_sw",
            "name": "KS-096 Ihringshausen Gewerbe SW / Rohloff AG, Juette GmbH & Gewerbegebiet Stop",
            "bounds": (7875.0, 8110.0, -10850.0, -10585.0), "anchor": (7992.5, -10717.5),
            "n_sidewalk": 15, "sw_tried": 340, "max_guards_hard": 7,
            "sv_guard_trees": [(7890.0, -10758.0)],
            "extra_streets": [
                ("Gewerbegebiet Dornberg", "residential", (7909.6, -10795.1), (7893.6, -10810.1)),
                ("Rohloff east access", "residential", (8018.0, -10716.0), (8024.0, -10682.0)),
                ("Dornberg main N", "secondary", (8018.0, -10766.0), (8026.0, -10740.0)),
                ("Juette west street", "residential", (7886.0, -10736.0), (7892.0, -10704.0)),
            ],
            "crosswalks": [
                ("auto", 8020.4, -10771.83, 2.7),
                ("auto", 8023.16, -10747.44, 2.7),
                ("auto", 8011.01, -10759.31, 2.4),
                ("auto", 8012.04, -10766.32, 2.4),
            ],
            "islands": [
                (8005.5, -10765.2, 3.2, 1.15, 45.0, (("Z205", 1.25, 135.0, 2.2), ("Z274-30", -1.25, -45.0, 2.2))),
            ],
            "lamps": [(7922.0, -10802.0), (7948.0, -10758.0), (7982.0, -10734.0), (8008.0, -10766.0), (8042.0, -10710.0), (8076.0, -10646.0)],
            "hedges": [
                (((7936.0, -10784.0), (7956.0, -10784.0)), 1.15, 0.78, 331),
                (((8062.0, -10636.0), (8082.0, -10636.0)), 1.12, 0.78, 333),
                (((7906.0, -10834.0), (7926.0, -10834.0)), 1.10, 0.78, 335),
                (((7920.0, -10822.0), (7938.0, -10828.0)), 1.14, 0.78, 336),
            ],
            "props": [
                ("shelter", 7906.2, -10795.2, 166.0),
                ("pylon", 7893.6, -10810.1, 166.0), ("pylon", 7904.5, -10798.5, 346.0),
                ("sign", 7891.0, -10812.0, 166.0, "H"), ("sign", 7908.5, -10796.5, 346.0, "H"),
                ("bench", 7900.5, -10798.5, 160.0), ("bench", 7902.6, -10797.2, 160.0),
                ("planter", 7900.0, -10797.0, 0.0, 41), ("planter", 7896.8, -10796.0, 0.0, 42),
                ("planter", 7902.0, -10807.0, 0.0, 43),
                ("post", 7966.0, -10704.0, 0.0),
                ("recycle", 7946.0, -10794.0, 14.0, ("weiss", "gruen")),
                ("bollard", 7896.0, -10815.0, 0.0), ("bollard", 7899.0, -10815.5, 0.0),
                ("bollard", 7904.5, -10814.0, 0.0), ("bollard", 7912.5, -10796.0, 0.0),
                ("sign", 8014.0, -10774.0, 0.0, "Z205"), ("sign", 8017.7, -10743.25, 180.0, "Z205"),
                ("sign", 7954.0, -10640.0, 90.0, "Z274-30"),
                ("bin", 7902.5, -10797.7, 0.0), ("bin", 7908.5, -10795.3, 0.0), ("bin", 7899.0, -10800.5, 0.0),
                ("wheelbin", 7903.4, -10797.0, 166.0, 0), ("wheelbin", 7907.6, -10796.3, 166.0, 1),
                ("wheelbin", 7952.5, -10792.2, 20.0, 0),
                ("rack", 7897.0, -10809.0, 0.0, 3),
                ("treepit", 7890.0, -10758.0, 0.0, 1.35),
            ],
            "trees": [
                (7890.0, -10758.0, "linden", 0.90), (7938.0, -10618.0, "conifer", 0.94),
                (7972.0, -10602.0, "oak", 0.92), (8034.0, -10674.0, "birch", 0.88),
                (8064.28, -10629.48, "linden", 0.90), (7984.0, -10828.0, "oak", 0.92),
                (7936.0, -10842.0, "conifer", 0.94), (8046.0, -10814.0, "birch", 0.88),
                (8082.0, -10606.0, "oak", 0.92), (7906.0, -10620.0, "birch", 0.88),
                (8012.0, -10836.0, "linden", 0.90), (7954.0, -10820.0, "conifer", 0.94),
                (8058.0, -10682.0, "oak", 0.92),
            ],
            "scatter": (24, 4096),
            "terraces": [
                {
                    "cx": 7906.2, "cz": -10795.2, "yaw": 166.0,
                    "poly": [(-3.5, -1.7), (1.8, -1.7), (1.8, -2.3), (7.2, -2.3), (7.2, 2.3), (-3.5, 2.3)],
                    "tactile": [
                        (0.0, -0.92, 4.20, 0.44, 6, 166.0),
                        (2.65, -1.22, 1.05, 0.72, 3, 166.0),
                        (5.65, 0.10, 0.42, 1.60, 3, 256.0),
                    ],
                    "ramps": [
                        ((-3.5, 2.3), (7.2, 2.3), 2.60, (0.66, 1.0)),
                        ((7.2, -2.3), (7.2, 2.3), 2.40, (0.68, 1.0)),
                    ],
                    "strips": [
                        (-0.8, 2.02, 5.4, 0.26, 166.0),
                        (4.5, -1.52, 5.0, 0.24, 166.0),
                        (6.82, 0.2, 0.26, 3.6, 256.0),
                    ],
                },
            ],
            "yards": [
                ("trailer", 7987.6, -10808.3, 77.7, "TrailerWhiteDE", "TrailerGreenDE"),
                ("van", 7956.5, -10698.1, 68.9, (212, 214, 216)),
                ("van", 7945.8, -10736.7, -111.0, (230, 231, 233)),
                ("skip", 7968.4, -10676.8, -111.9),
                ("skip", 8105.9, -10742.4, -22.8),
                ("dock", 8094.2, -10779.6, -112.8),
                ("dock", 7988.4, -10815.4, 77.7),
                ("sedan", 7924.0, -10799.0, 0.0, (176, 182, 190)),
                ("wagon", 7936.0, -10781.0, 10.0, (58, 72, 96)),
            ],
            "max_guards": 5,
        },
        {
            "key": "egse", "id": "ks096_e_gewerbe_se",
            "name": "KS-096 Ihringshausen Gewerbe SE / Logistics Megahalls",
            "bounds": (8110.0, 8350.0, -10850.0, -10585.0), "anchor": (8230.0, -10717.5),
            "n_sidewalk": 15, "sw_tried": 380,
            "extra_streets": [
                ("Dornberg megahall", "residential", (8308.3, -10641.2), (8287.7, -10648.9)),
                ("Moencheberg S", "residential", (8322.7, -10608.1), (8309.4, -10590.6)),
                ("Dornberg SE link", "residential", (8152.0, -10772.0), (8192.0, -10734.0)),
            ],
            "crosswalks": [],
            "lamps": [(8152.0, -10772.0), (8192.0, -10734.0), (8238.0, -10704.0), (8284.0, -10666.0), (8320.0, -10644.0)],
            "hedges": [
                (((8118.0, -10706.0), (8138.0, -10706.0)), 1.12, 0.78, 341),
                (((8218.0, -10620.0), (8238.0, -10620.0)), 1.10, 0.78, 343),
                (((8324.0, -10804.0), (8344.0, -10804.0)), 1.14, 0.78, 345),
                (((8260.0, -10690.0), (8288.0, -10690.0)), 1.10, 0.78, 346),
            ],
            "props": [
                ("planter", 8273.0, -10702.0, 0.0, 51), ("planter", 8164.0, -10612.0, 0.2, 52),
                ("planter", 8214.0, -10726.0, 0.1, 53), ("planter", 8174.0, -10616.0, 0.0, 54),
                ("bench", 8266.0, -10682.0, 0.0), ("post", 8329.2, -10632.6, 0.0),
                ("bench", 8266.0, -10684.0, 90.0),
                ("bollard", 8330.0, -10640.0, 0.0), ("bollard", 8334.0, -10636.0, 0.0),
                ("bollard", 8164.6, -10761.4, 0.0, "urban_bollard"),
                ("sign", 8168.0, -10646.0, 0.0, "Z274-30"), ("sign", 8273.0, -10680.0, 90.0, "Z205"),
                ("sign", 8312.0, -10655.0, 180.0, "Z215"),
                ("bin", 8214.0, -10726.0, 0.0), ("bin", 8174.0, -10616.0, 0.0), ("bin", 8270.0, -10700.0, 0.0),
                ("wheelbin", 8215.0, -10725.2, 90.0, 0), ("wheelbin", 8175.0, -10615.4, 0.0, 1),
                ("wheelbin", 8253.0, -10755.0, 0.0, 2),
                ("rack", 8216.0, -10722.0, 0.0, 3),
                ("treepit", 8214.0, -10726.0, 0.0, 1.35), ("treepit", 8164.0, -10762.0, 0.0, 1.35),
            ],
            "trees": [
                (8338.0, -10806.0, "linden", 0.92), (8306.0, -10762.0, "oak", 0.94),
                (8262.0, -10824.0, "birch", 0.88), (8198.0, -10834.0, "linden", 0.90),
                (8232.0, -10704.0, "linden", 0.90), (8272.0, -10650.0, "oak", 0.94),
                (8318.0, -10686.0, "linden", 0.92), (8336.0, -10740.0, "linden", 0.90),
                (8162.0, -10836.0, "linden", 0.90), (8214.0, -10788.0, "oak", 0.92),
                (8290.0, -10830.0, "linden", 0.90),
            ],
            "scatter": (26, 4296),
            "yards": [
                ("trailer", 8305.9, -10706.0, 67.6, "TrailerWhiteDE", "TrailerBlueDE"),
                ("trailer", 8126.7, -10628.2, 55.6, "TrailerWhiteDE", "TrailerRedDE"),
                ("trailer", 8217.4, -10791.3, 68.0, "TrailerWhiteDE", "TrailerGreenDE"),
                ("van", 8252.0, -10730.3, 159.7, (204, 206, 210)),
                ("van", 8126.7, -10741.1, -93.9, (232, 233, 235)),
                ("van", 8198.4, -10649.4, 55.3, (216, 218, 220)),
                ("skip", 8186.9, -10632.7, 55.3),
                ("skip", 8201.4, -10634.1, -35.9),
                ("dock", 8116.6, -10663.1, -124.4),
                ("dock", 8183.4, -10717.8, -105.2),
                ("dock", 8192.9, -10642.3, 55.3),
                ("sedan", 8254.0, -10754.0, 0.0, (160, 166, 176)),
            ],
            "max_guards": 3,
        },
        {
            "key": "egm", "id": "ks096_e_gewerbe_mid",
            "name": "KS-096 Ihringshausen Gewerbe Mid / Ihringshaeuser Strasse Corridor",
            "bounds": (7875.0, 8350.0, -10585.0, -10320.0), "anchor": (8112.5, -10452.5),
            "n_sidewalk": 16, "sw_tried": 320, "guard_road_max": 4.6,
            "extra_streets": [
                ("Ihringshaeuser primary", "primary", (8188.0, -10345.4), (8180.7, -10363.6)),
                ("Corridor SW", "residential", (7962.0, -10492.0), (8032.0, -10462.0)),
                ("Corridor SE", "residential", (8182.8, -10349.6), (8153.4, -10414.5)),
            ],
            "crosswalks": [
                ("auto", 8190.0, -10352.0, 2.6),
                ("auto", 8188.0, -10335.0, 2.6),
                ("auto", 8160.0, -10420.0, 2.6),
            ],
            "lamps": [(7932.0, -10562.0), (8022.0, -10520.0), (8188.0, -10348.0), (8162.0, -10410.0), (8236.0, -10452.0), (8296.0, -10368.0)],
            "hedges": [
                (((7932.0, -10498.0), (7952.0, -10498.0)), 1.12, 0.78, 351),
                (((8108.0, -10370.0), (8128.0, -10370.0)), 1.10, 0.78, 353),
                (((8288.0, -10538.0), (8308.0, -10518.0)), 1.10, 0.78, 355),
            ],
            "props": [
                ("planter", 8040.0, -10552.0, 0.0, 61), ("planter", 8148.5, -10432.0, 0.2, 62),
                ("planter", 8044.0, -10554.0, 0.0, 63), ("planter", 8104.0, -10490.0, 0.1, 64),
                ("bench", 8014.0, -10508.0, 90.0), ("bench", 8262.0, -10414.0, 0.0),
                ("post", 8060.38, -10581.28, 0.0),
                ("bench", 7992.0, -10532.0, 0.0), ("bench", 8162.0, -10412.0, 90.0),
                ("bollard", 8192.0, -10346.0, 0.0), ("bollard", 8188.0, -10342.0, 0.0),
                ("bollard", 7938.0, -10568.0, 0.0, "urban_bollard"), ("bollard", 8262.0, -10432.0, 0.0, "urban_bollard"),
                ("sign", 8190.0, -10356.0, 0.0, "Z205"), ("sign", 8176.0, -10392.0, 0.0, "Z274-30"),
                ("sign", 8050.0, -10510.0, 90.0, "Z215"), ("sign", 8298.0, -10420.0, 180.0, "Z283"),
                ("bin", 7938.0, -10568.0, 0.0), ("bin", 8044.0, -10554.0, 0.0), ("bin", 8104.0, -10490.0, 0.0),
                ("wheelbin", 7939.0, -10567.2, 0.0, 0), ("wheelbin", 8045.0, -10553.3, 90.0, 1),
                ("wheelbin", 8105.0, -10489.4, 180.0, 2),
                ("rack", 7938.0, -10564.0, 0.0, 3), ("rack", 8262.0, -10428.0, 0.0, 3),
                ("treepit", 8044.0, -10554.0, 0.0, 1.35), ("treepit", 8104.0, -10490.0, 0.0, 1.35),
            ],
            "trees": [
                (7932.0, -10478.0, "linden", 0.90), (7992.0, -10436.0, "oak", 0.94),
                (8046.0, -10518.0, "linden", 0.90), (8100.78, -10485.52, "birch", 0.88),
                (8132.24, -10430.39, "linden", 0.90), (8186.0, -10524.0, "linden", 0.90),
                (8246.0, -10476.0, "oak", 0.94), (8292.0, -10424.0, "linden", 0.90),
                (8322.0, -10486.0, "birch", 0.88), (7898.0, -10368.0, "linden", 0.90),
                (8122.0, -10546.0, "oak", 0.92), (8258.0, -10546.0, "linden", 0.90),
                (8034.0, -10556.0, "conifer", 0.94), (8156.0, -10542.0, "birch", 0.86),
            ],
            "scatter": (26, 4496),
            "yards": [
                ("skip", 8299.75, -10541.4, -20.5),
                ("skip", 8344.14, -10392.99, 54.5),
                ("van", 8323.2, -10452.7, 159.1, (214, 216, 218)),
                ("van", 8296.6, -10528.0, 160.4, (226, 228, 230)),
                ("van", 8314.1, -10545.3, 69.5, (202, 206, 214)),
                ("sedan", 8152.0, -10370.0, 0.0, (196, 202, 208)),
            ],
            "max_guards": 5,
        },
        {
            "key": "efa", "id": "ks096_e_fasan_aldi",
            "name": "KS-096 Fasanenhof East ALDI / Stockbreite Stop & Ziegelei",
            "bounds": (7875.0, 8350.0, -10320.0, -10150.0), "anchor": (8112.5, -10235.0),
            "n_sidewalk": 12, "sw_tried": 320, "guard_road_max": 4.6, "max_guards_hard": 12,
            "sv_guard_trees": [(8262.0, -10194.0), (8278.0, -10240.3), (8253.2, -10165.3), (8247.0, -10238.2),
                               (8260.0, -10183.0), (8302.0, -10239.0), (8306.0, -10246.0), (8280.0, -10175.0)],
            "extra_streets": [
                ("Stockbreite stop S", "residential", (8282.0, -10190.0), (8293.5, -10210.0)),
                ("Stockbreite stop N", "residential", (8293.5, -10210.0), (8300.0, -10224.0)),
                ("Ihringshaeuser primary N", "primary", (8196.4, -10262.6), (8198.1, -10242.1)),
                ("Ziegelei mid", "residential", (8139.0, -10244.0), (8141.0, -10230.0)),
            ],
            "crosswalks": [
                ("auto", 8212.99, -10109.61, 2.7),
                ("auto", 8291.67, -10206.74, 2.6),
                ("auto", 8190.0, -10292.0, 2.6),
                ("auto", 8196.0, -10266.0, 2.6),
                ("auto", 8258.0, -10164.0, 2.6),
                ("auto", 8287.0, -10197.0, 2.6),
                ("auto", 8302.0, -10222.0, 2.6),
                ("auto", 8140.0, -10235.0, 2.6),
            ],
            "lamps": [(8282.0, -10186.0), (8288.0, -10200.0), (8296.0, -10214.0), (8190.0, -10282.0), (8198.0, -10248.0), (8138.0, -10228.0)],
            "hedges": [
                (((8262.0, -10230.0), (8262.0, -10210.0)), 1.10, 0.78, 361),
                (((8079.6, -10234.4), (8098.4, -10227.6)), 1.20, 0.80, 369),
            ],
            "props": [
                ("shelter", 8284.0, -10211.0, 62.0),
                ("pylon", 8283.9, -10208.2, 62.0), ("pylon", 8299.0, -10206.0, 242.0),
                ("sign", 8281.5, -10205.5, 62.0, "H"), ("sign", 8301.0, -10204.0, 242.0, "H"),
                ("bench", 8276.0, -10202.5, 62.0), ("bench", 8268.0, -10216.0, 0.0),
                ("planter", 8280.0, -10196.0, 0.0, 71),
                ("planter", 8266.0, -10222.0, 0.1, 74),
                ("planter", 8284.0, -10214.0, 0.0, 75), ("planter", 8146.0, -10242.0, 0.2, 76),
                ("post", 8262.0, -10198.0, 0.0),
                ("recycle", 8109.8, -10224.0, 68.0, ("weiss", "gruen")),
                ("meter", 8064.0, -10238.0, 70.0),
                ("bollard", 8274.0, -10208.0, 0.0), ("bollard", 8278.0, -10209.0, 0.0),
                ("bollard", 8068.0, -10236.0, 0.0), ("bollard", 8256.0, -10204.0, 0.0, "urban_bollard"),
                ("sign", 8278.0, -10212.0, 62.0, "Z205"), ("sign", 8298.0, -10210.0, 242.0, "Z205"),
                ("sign", 8192.0, -10272.0, 0.0, "Z274-30"), ("sign", 8142.0, -10240.0, 90.0, "Z215"),
                ("bin", 8280.0, -10214.0, 0.0), ("bin", 8279.1, -10194.0, 0.0), ("bin", 8146.0, -10242.0, 0.0),
                ("wheelbin", 8278.4, -10213.1, 62.0, 0), ("wheelbin", 8281.2, -10214.4, 62.0, 1),
                ("wheelbin", 8042.6, -10220.4, 62.0, 0), ("wheelbin", 8098.8, -10182.6, 62.0, 2),
                ("wheelbin", 8300.0, -10233.0, 63.0, 0), ("wheelbin", 8302.0, -10237.0, 63.0, 1),
                ("wheelbin", 8300.0, -10244.0, 63.0, 2), ("wheelbin", 8262.0, -10187.0, 62.0, 0),
                ("wheelbin", 8266.0, -10187.0, 62.0, 1),
                ("rack", 8276.0, -10204.0, 0.0, 3),
                ("treepit", 8146.0, -10242.0, 0.0, 1.35),
            ],
            "trees": [
                (7932.0, -10276.0, "linden", 0.90), (7996.0, -10298.0, "oak", 0.94),
                (8018.0, -10218.0, "birch", 0.88), (8128.0, -10188.0, "linden", 0.90),
                (8152.0, -10202.0, "oak", 0.94), (8208.0, -10178.0, "linden", 0.90),
                (8262.0, -10194.0, "linden", 0.90), (8304.0, -10188.0, "oak", 0.92),
                (8336.0, -10294.0, "birch", 0.88), (7898.0, -10176.0, "linden", 0.90),
                (8246.0, -10284.0, "linden", 0.90), (8318.0, -10244.0, "oak", 0.92),
                (8182.0, -10302.0, "birch", 0.88), (8056.0, -10272.0, "conifer", 0.92),
                (8128.0, -10296.0, "oak", 0.92),
                (8260.0, -10183.0, "linden", 0.86), (8302.0, -10239.0, "linden", 0.88),
                (8306.0, -10246.0, "linden", 0.86), (8280.0, -10175.0, "oak", 0.90),
            ],
            "scatter": (27, 6196),
            "terraces": [
                {
                    "cx": 8284.0, "cz": -10211.0, "yaw": 62.0,
                    "poly": [(-4.4, -4.7), (4.4, -4.7), (4.4, 2.5), (-4.4, 2.5)],
                    "tactile": [
                        (0.0, -1.18, 4.40, 0.44, 6, 62.0),
                        (-1.30, -3.05, 1.30, 1.30, 4, 62.0),
                        (-3.45, -3.15, 0.42, 2.10, 3, 152.0),
                    ],
                    "ramps": [
                        ((4.4, -4.4), (4.4, 2.5), 2.00, (0.68, 1.0)),
                        ((-4.4, -4.7), (0.6, -4.7), 0.42, (0.42, 1.0)),
                    ],
                    "strips": [
                        (4.06, -1.0, 0.26, 5.6, 62.0),
                        (-1.8, -4.32, 4.0, 0.26, 62.0),
                    ],
                },
            ],
            "yards": [
                ("van", 8077.9, -10227.8, 160.1, (236, 236, 234)),
                ("skip", 8021.3, -10253.9, 55.9),
                ("van", 8102.7, -10194.1, 70.0, (206, 214, 226)),
                ("skip", 8092.2, -10222.6, 160.1),
                ("sedan", 7991.0, -10226.0, 0.0, (188, 194, 198)),
            ],
            "max_guards": 5,
        },
        {
            "key": "efn", "id": "ks096_e_fasan_north",
            "name": "KS-096 Fasanenhof North / Veckerhagener Strasse & Grenzweg",
            "bounds": (7875.0, 8350.0, -10150.0, -10050.0), "anchor": (8112.5, -10100.0),
            "n_sidewalk": 18, "sw_tried": 320,
            "extra_streets": [
                ("Veckerhagener N", "tertiary", (8222.6, -10084.9), (8211.0, -10066.3)),
                ("Herderstr", "residential", (8244.7, -10109.0), (8270.3, -10103.9)),
                ("Veckerhagener mid", "tertiary", (8242.4, -10133.1), (8226.2, -10126.2)),
            ],
            "crosswalks": [
                ("auto", 8226.73, -10135.5, 2.7),
                ("auto", 8246.0, -10142.0, 2.6),
                ("auto", 8232.0, -10112.0, 2.6),
                ("auto", 8226.0, -10102.0, 2.6),
                ("auto", 8220.0, -10088.0, 2.6),
                ("auto", 8215.0, -10062.0, 2.6),
                ("auto", 8254.0, -10110.0, 2.6),
                ("auto", 8290.0, -10102.0, 2.6),
                ("auto", 8326.0, -10094.0, 2.6),
                ("auto", 8085.0, -10112.0, 2.6),
                ("auto", 8165.0, -10140.0, 2.6),
            ],
            "islands": [
                (8209.2, -10129.5, 3.2, 1.15, 90.0, (("Z205", 1.25, 180.0, 2.2), ("Z274-30", -1.25, 0.0, 2.2))),
            ],
            "lamps": [(8224.0, -10126.0), (8234.0, -10100.0), (8216.0, -10076.0), (8276.0, -10100.0), (8144.0, -10120.0), (7988.0, -10094.0)],
            "hedges": [
                (((7988.0, -10128.0), (8008.0, -10128.0)), 1.10, 0.78, 371),
                (((8134.0, -10102.0), (8154.0, -10102.0)), 1.08, 0.78, 373),
                (((8288.0, -10128.0), (8308.0, -10128.0)), 1.12, 0.78, 375),
                (((8240.0, -10098.0), (8262.0, -10096.0)), 1.08, 0.78, 376),
            ],
            "props": [
                ("planter", 8282.0, -10112.0, 0.0, 81), ("planter", 8186.0, -10134.0, 0.2, 82),
                ("planter", 8252.0, -10115.8, 0.0, 83), ("planter", 8290.0, -10102.0, 0.1, 84),
                ("bench", 8256.0, -10116.0, 90.0), ("post", 8120.0, -10116.0, 0.0),
                ("bench", 8294.38, -10106.12, 90.0), ("bench", 8234.0, -10108.0, 0.0),
                ("bollard", 8231.5, -10139.0, 0.0), ("bollard", 8224.75, -10131.7, 0.0),
                ("bollard", 8236.0, -10140.0, 0.0, "urban_bollard"), ("bollard", 8246.0, -10106.0, 0.0, "urban_bollard"),
                ("sign", 8228.0, -10122.0, 180.0, "Z205"), ("sign", 8238.0, -10110.0, 0.0, "Z274-30"),
                ("sign", 8194.0, -10084.0, 0.0, "Z215"), ("sign", 8300.0, -10116.0, 90.0, "Z283"),
                ("bin", 8246.0, -10106.0, 0.0), ("bin", 8306.12, -10102.12, 0.0), ("bin", 8224.0, -10120.0, 0.0),
                ("wheelbin", 8245.0, -10105.0, 0.0, 0), ("wheelbin", 8305.0, -10101.2, 90.0, 1),
                ("wheelbin", 8225.0, -10119.2, 180.0, 2), ("wheelbin", 8233.4, -10143.6, 0.0, 0),
                ("rack", 8246.0, -10102.0, 0.0, 3), ("rack", 8224.0, -10116.0, 0.0, 3),
                ("treepit", 8246.0, -10106.0, 0.0, 1.35), ("treepit", 8224.0, -10122.0, 0.0, 1.35),
            ],
            "trees": [
                (7918.0, -10136.0, "linden", 0.90), (7967.82, -10084.42, "linden", 0.90),
                (8038.3, -10073.99, "oak", 0.94), (8112.24, -10114.39, "birch", 0.88),
                (8152.0, -10094.0, "linden", 0.90), (8216.0, -10142.0, "oak", 0.94),
                (8268.0, -10086.0, "linden", 0.90), (8322.0, -10106.0, "linden", 0.90),
                (8342.0, -10144.0, "birch", 0.88), (7992.0, -10114.0, "linden", 0.90),
                (8198.0, -10068.0, "oak", 0.92), (8302.0, -10082.0, "linden", 0.90),
                (8122.0, -10072.0, "linden", 0.90), (8108.0, -10130.0, "conifer", 0.92),
                (8022.0, -10090.0, "birch", 0.88),
            ],
            "scatter": (27, 6396),
            "yards": [
                ("van", 7936.2, -10112.6, -18.4, (222, 224, 226)),
                ("skip", 8096.9, -10055.0, -19.5),
                ("skip", 8040.6, -10058.9, 159.8),
                ("wagon", 8232.0, -10147.0, 0.0, (66, 80, 96)),
            ],
            "max_guards": 7,
        },
    ]


# ---------------------------------------------------------------------------
# Block preparation (also callable from dry-run audit harness without bpy)
# ---------------------------------------------------------------------------

def _prepare_block(cfg, deduped, streets_osm, landmark_blds, gt, small_infill=()):
    bounds = cfg["bounds"]
    x0, x1, z0, z1 = bounds
    sc = MapScene(
        name=cfg["id"],
        tiles=SECTOR_TILES,
        anchor_xz=cfg["anchor"],
        radius=640.0,
        mask_bounds=[x0, x1, z0, z1],
        cell_size=8.0,
    )
    register_mats(sc)
    _make_sign_atlas(sc, cfg["key"])
    landmark_polys = [_landmark_poly(b) for b in landmark_blds]
    placed_fps = []
    placed_bboxes = []
    placed_trees = []
    landmark_veg_boxes = []
    lm_stats = {}

    # bespoke landmarks first (same block)
    for b in landmark_blds:
        nm = (b.get("name") or "").strip()
        cx_b, cz_b = float(b["cx"]), float(b["cz"])
        if not (x0 <= cx_b < x1 and z0 <= cz_b < z1):
            continue
        try:
            if nm == "Rohloff AG":
                bh, fp = _build_rohloff_impl(sc, b, bounds, landmark_veg_boxes)
                placed_fps.append(fp)
                bx = _poly_bbox(fp)
                placed_bboxes.append(bx)
                lm_stats[nm] = {"tris": sc.mesh.triangle_count(), "faces": bh.n_edges}
            elif nm == "Juette GmbH":
                bh, fp = _build_juette_impl(sc, b, bounds, landmark_veg_boxes)
                placed_fps.append(fp)
                bx = _poly_bbox(fp)
                placed_bboxes.append(bx)
                lm_stats[nm] = {"tris": sc.mesh.triangle_count(), "faces": bh.n_edges}
            elif nm == "ALDI Nord":
                bh, fp, fr3 = _build_aldi_impl(sc, b, bounds, landmark_veg_boxes)
                placed_fps.append(fp)
                bx = _poly_bbox(fp)
                placed_bboxes.append(bx)
                lm_stats[nm] = {"tris": sc.mesh.triangle_count(), "faces": bh.n_edges}
        except Exception as e:
            print(f"  [LANDMARK FAIL] {nm}: {e}")
            import traceback
            traceback.print_exc()

    # generic matched buildings for this block
    block_blds = [b for b in deduped if x0 <= float(b["cx"]) < x1 and z0 <= float(b["cz"]) < z1]
    added = 0
    for idx, bld in enumerate(block_blds):
        try:
            res = _build_fast_building(sc, bld, bounds, idx, cfg["key"], landmark_polys, placed_fps, placed_bboxes)
            if res is not None:
                added += 1
        except Exception as e:
            print(f"  [bld warn] {cfg['key']} {idx} {bld.get('id')}: {e}")

    # Cycle 4: small-shed / garage infill near residential hillside lots (strictly clear of asphalt/buildings)
    infill_added = 0
    max_inf = int(cfg.get("max_infill", 3))
    local_small = [b for b in small_infill
                   if x0 + 1.8 <= float(b["cx"]) <= x1 - 1.8 and z0 + 1.8 <= float(b["cz"]) <= z1 - 1.8]
    # Prioritize sheds closest to asphalt edges / residential streets
    def _near_road(b):
        bx, bz = float(b["cx"]), float(b["cz"])
        for r in (4.0, 7.0, 10.0, 14.0):
            for k in range(12):
                ang = k * math.pi / 6.0
                if sc.is_asphalt(bx + r * math.cos(ang), bz + r * math.sin(ang)):
                    return r
        return 99.0
    local_small.sort(key=lambda b: (_near_road(b), -abs(_poly_area(b.get("polygon_world") or []))))
    for j, bld in enumerate(local_small):
        if infill_added >= max_inf:
            break
        try:
            res = _build_fast_building(sc, bld, bounds, 500 + j, cfg["key"], landmark_polys,
                                       placed_fps, placed_bboxes, is_infill=True)
            if res is not None:
                infill_added += 1
                added += 1
        except Exception as e:
            print(f"  [infill warn] {cfg['key']} {j} {bld.get('id')}: {e}")

    # flush deferred building facades now so tri counts and detail placement are exact
    for bh in sc.building_records:
        try:
            bh.flush_faces()
        except Exception as e:
            print(f"  [flush warn] {getattr(bh, 'name', '?')}: {e}")

    # details
    det = _apply_block_details(sc, cfg, bounds, streets_osm, placed_fps, landmark_polys,
                               landmark_veg_boxes, placed_trees, placed_bboxes)
    info = {
        "id": cfg["id"], "blds_generic": added - infill_added, "blds_infill": infill_added,
        "blds_total": added + len(lm_stats),
        "blds_expected": len(block_blds), "landmarks": lm_stats,
        "tris": sc.mesh.triangle_count(), "verts": len(sc.mesh.verts),
        "trees": len(sc.tree_instances), "details": det,
        "lamps": sc.lamp_positions,
    }
    return sc, info



# ---------------------------------------------------------------------------
# Cycle 6: Smart baseline-SOF0 GLB compactor (texture policy + PNG shrink +
# shared plaster dedupe + shared sign atlas + glTF rebuild)
# ---------------------------------------------------------------------------

_SMART_TEX_CFG = {
    "stvo_w": 512, "stvo_h": 256,
    "alpha_side": 320,
    "nor_side": 136, "nor_q": 60,
    "rough_side": 96, "rough_q": 54,
    "diff_side": 216, "diff_q": 72,
    "keep_small_bytes": 2400,
}

# Cycle 7: raise diffuse texture side 216 -> 232 only on blocks with proven headroom
_SMART_TEX_OVERRIDES = {
    "egse": {"diff_side": 232},
    "wfn": {"diff_side": 232},
    "efn": {"diff_side": 232},
    "wgs": {"diff_side": 232},
}


def _smart_parse_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, total = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and ver == 2, "Invalid GLB header"
    jl, jt = struct.unpack_from("<II", data, 12)
    assert jt == 0x4E4F534A, "Missing GLB JSON chunk"
    g = json.loads(data[20:20 + jl].decode("utf-8"))
    bo = 20 + jl
    bl, bt = struct.unpack_from("<II", data, bo)
    assert bt == 0x004E4942, "Missing GLB BIN chunk"
    return g, data[bo + 8:bo + 8 + bl], len(data)


def _smart_img_roles(g):
    imgs = g.get("images", []) or []
    texs = g.get("textures", []) or []
    roles = {i: {"alpha": False, "roles": set()} for i in range(len(imgs))}

    def add_ti(tinfo, role, am):
        if not isinstance(tinfo, dict):
            return
        ti = tinfo.get("index")
        if ti is None or ti < 0 or ti >= len(texs):
            return
        src = texs[ti].get("source")
        if src is None or src >= len(imgs):
            return
        e = roles[src]
        e["roles"].add(role)
        if am in ("MASK", "BLEND"):
            e["alpha"] = True

    for m in g.get("materials", []) or []:
        am = m.get("alphaMode")
        pbr = m.get("pbrMetallicRoughness", {}) or {}
        add_ti(pbr.get("baseColorTexture"), "base", am)
        add_ti(m.get("normalTexture"), "normal", am)
        add_ti(pbr.get("metallicRoughnessTexture"), "mr", am)
        add_ti(m.get("occlusionTexture"), "occ", am)
        add_ti(m.get("emissiveTexture"), "emissive", am)
    return roles


def _smart_compress_image(raw, name, role, alpha, cfg, disk_cache=None):
    """Return (bytes, mime) recompressed as baseline SOF0 JPEG or compact PNG."""
    low = name.lower()
    # crisp regenerate of StVO atlas from 1024x512 binary-alpha source via NEAREST
    if alpha and "stvo" in low and disk_cache:
        src_p = os.path.join(disk_cache, "mk_stvo_signs_atlas.png")
        if os.path.exists(src_p):
            im = Image.open(src_p).convert("RGBA").resize((cfg["stvo_w"], cfg["stvo_h"]), Image.Resampling.NEAREST)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True, compress_level=9)
            out = buf.getvalue()
            assert b"RIFF" not in out[:12]
            return out, "image/png"
    if alpha and "privet_leaf_mask" in low and disk_cache:
        src_p = os.path.join(disk_cache, "mk_botanical_privet_leaf_mask.png")
        if os.path.exists(src_p):
            ms = cfg["alpha_side"]
            im = Image.open(src_p).convert("RGBA")
            arr = np.asarray(im).copy()
            arr[..., 3] = np.where(arr[..., 3] >= 112, 255, 0)
            im = Image.fromarray(arr, "RGBA")
            if max(im.size) > ms:
                im = im.resize((ms, ms), Image.Resampling.NEAREST)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True, compress_level=9)
            return buf.getvalue(), "image/png"
    if alpha and "planter_shrub_card" in low and disk_cache:
        src_p = os.path.join(disk_cache, "furnde_v2_planter_shrub_card.png")
        if os.path.exists(src_p):
            ms = cfg["alpha_side"]
            im = Image.open(src_p).convert("RGBA")
            arr = np.asarray(im).copy()
            arr[..., 3] = np.where(arr[..., 3] >= 112, 255, 0)
            im = Image.fromarray(arr, "RGBA")
            if max(im.size) > ms:
                im = im.resize((ms, ms), Image.Resampling.NEAREST)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True, compress_level=9)
            return buf.getvalue(), "image/png"
    im = Image.open(io.BytesIO(raw))
    if alpha:
        im = im.convert("RGBA")
        ms = cfg["alpha_side"]
        if max(im.size) > ms:
            im.thumbnail((ms, ms), Image.Resampling.NEAREST)
        arr = np.asarray(im).copy()
        arr[..., 3] = np.where(arr[..., 3] >= 112, 255, 0)
        im = Image.fromarray(arr, "RGBA")
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True, compress_level=9)
        out = buf.getvalue()
        assert b"RIFF" not in out[:12]
        return out, "image/png"
    im = im.convert("RGB")
    mx = max(im.size)
    if role == "normal":
        ms, q = cfg["nor_side"], cfg["nor_q"]
    elif role in ("mr", "occ"):
        ms, q = cfg["rough_side"], cfg["rough_q"]
    else:
        ms, q = cfg["diff_side"], cfg["diff_q"]
    if mx <= ms and len(raw) <= cfg.get("keep_small_bytes", 2400) and raw[:2] == b"\xff\xd8":
        return raw, "image/jpeg"
    if mx > ms:
        sc_f = ms / float(mx)
        im = im.resize((max(1, int(round(im.size[0] * sc_f))), max(1, int(round(im.size[1] * sc_f)))),
                       Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=int(q), optimize=True, progressive=False, subsampling=2)
    out = buf.getvalue()
    assert b"\xff\xc2" not in out, "SOF2 progressive JPEG produced"
    return out, "image/jpeg"


def _compact_glb_smart(src_path, dst_path, max_mib=2.18, tag="", cfg=None):
    """Rebuild GLB with role-aware texture downscale, deduped plaster maps and shared sign atlas."""
    cfg = cfg or dict(_SMART_TEX_CFG, **_SMART_TEX_OVERRIDES.get(tag, {}))
    g, bin_data, orig_len = _smart_parse_glb(src_path)
    imgs = g.get("images", []) or []
    texs = g.get("textures", []) or []
    bvs = g.get("bufferViews", []) or []
    roles = _smart_img_roles(g)
    raw_imgs = []
    for im in imgs:
        bv = bvs[im["bufferView"]]
        off = int(bv.get("byteOffset", 0))
        raw_imgs.append(bin_data[off:off + int(bv["byteLength"])])
    try:
        import mapkit.core as _mkc
        disk_cache = _mkc.TEX_CACHE_DIR
    except Exception:
        disk_cache = None
    name_to_img = {im.get("name", ""): i for i, im in enumerate(imgs)}
    # 1) Deduplicate base plaster maps: warm + grey -> cream base texture + linear baseColorFactor tint
    cream_idx = None
    for nm, i in name_to_img.items():
        if "painted_plaster_wall_diff" in nm and "_t122_114_99" in nm:
            cream_idx = i
            break
    mat_remap = {}
    if cream_idx is not None:
        for m in g.get("materials", []) or []:
            mn = m.get("name", "")
            pbr = m.get("pbrMetallicRoughness", {}) or {}
            bt = pbr.get("baseColorTexture")
            if not isinstance(bt, dict):
                continue
            ti = bt.get("index")
            if ti is None or ti < 0 or ti >= len(texs):
                continue
            src_im = texs[ti].get("source")
            if src_im is None or src_im >= len(imgs) or src_im == cream_idx:
                continue
            inm = imgs[src_im].get("name", "")
            if "painted_plaster_wall_diff" in inm:
                if mn == "plaster_warm_de":
                    mat_remap[mn] = (cream_idx, [0.83, 0.70, 0.74, 1.0])
                elif mn == "plaster_grey_de":
                    mat_remap[mn] = (cream_idx, [0.45, 0.53, 0.77, 1.0])
    new_textures = [dict(t) for t in texs]
    for m in g.get("materials", []) or []:
        mn = m.get("name", "")
        if mn in mat_remap:
            cream_im, fac = mat_remap[mn]
            new_ti = None
            for k, t in enumerate(new_textures):
                if t.get("source") == cream_im:
                    new_ti = k
                    break
            if new_ti is None:
                new_ti = len(new_textures)
                new_textures.append({"sampler": 0, "source": cream_im})
            pbr = m.setdefault("pbrMetallicRoughness", {})
            pbr["baseColorTexture"] = {"index": new_ti}
            pbr["baseColorFactor"] = fac
    # 2) compress all images per role
    img_payload = []
    for i, im in enumerate(imgs):
        nm = im.get("name", "") or f"img{i}"
        r = roles.get(i, {"alpha": False, "roles": set()})
        alpha = bool(r["alpha"])
        if not alpha and str(im.get("mimeType", "")) == "image/png":
            if any(tok in nm.lower() for tok in ("stvo", "leaf", "shrub", "mask", "glass")):
                alpha = True
        role = "base"
        for rr in ("normal", "mr", "occ", "base"):
            if rr in r["roles"]:
                role = rr
                break
        raw_out, mime = _smart_compress_image(raw_imgs[i], nm, role, alpha, cfg, disk_cache=disk_cache)
        img_payload.append((raw_out, mime, nm))
    # 3) keep only textures/images referenced by materials
    used_tex = set()

    def mark_ti(info):
        if isinstance(info, dict) and info.get("index") is not None:
            used_tex.add(info["index"])

    for m in g.get("materials", []) or []:
        pbr = m.get("pbrMetallicRoughness", {}) or {}
        mark_ti(pbr.get("baseColorTexture"))
        mark_ti(m.get("normalTexture"))
        mark_ti(pbr.get("metallicRoughnessTexture"))
        mark_ti(m.get("occlusionTexture"))
        mark_ti(m.get("emissiveTexture"))
    old_tex_to_new = {}
    kept_textures = []
    old_img_to_new = {}
    new_images = []
    for ti, t in enumerate(new_textures):
        if ti not in used_tex:
            continue
        si = t.get("source")
        if si is None:
            old_tex_to_new[ti] = len(kept_textures)
            kept_textures.append(dict(t))
            continue
        if si not in old_img_to_new:
            raw_out, mime, nm = img_payload[si]
            old_img_to_new[si] = len(new_images)
            new_images.append({"mimeType": mime, "name": nm, "bytes": raw_out})
        nt = dict(t)
        nt["source"] = old_img_to_new[si]
        old_tex_to_new[ti] = len(kept_textures)
        kept_textures.append(nt)

    def remap_ti(info):
        if isinstance(info, dict) and info.get("index") is not None:
            info["index"] = old_tex_to_new[info["index"]]

    for m in g.get("materials", []) or []:
        pbr = m.get("pbrMetallicRoughness", {}) or {}
        remap_ti(pbr.get("baseColorTexture"))
        remap_ti(m.get("normalTexture"))
        remap_ti(pbr.get("metallicRoughnessTexture"))
        remap_ti(m.get("occlusionTexture"))
        remap_ti(m.get("emissiveTexture"))
    # 4) rebuild binary buffer: geometry accessors + new image payloads
    # Cycle 7: quantize unit-vector NORMAL attributes to normalized int16 (core glTF 2.0)
    accs = g.get("accessors", []) or []
    nor_acc_ids = set()
    for mesh in g.get("meshes", []) or []:
        for pj in mesh.get("primitives", []) or []:
            at = pj.get("attributes", {}) or {}
            if at.get("NORMAL") is not None:
                nor_acc_ids.add(int(at["NORMAL"]))
    _ct_sz = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    _ty_nc = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    new_bin = bytearray()
    new_bvs = []
    n_norm_q = 0
    for ai, acc in enumerate(accs):
        if "bufferView" not in acc:
            continue
        obv = acc["bufferView"]
        bv = bvs[obv]
        off = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
        cnt = int(acc.get("count", 0))
        ctype = int(acc.get("componentType", 5126))
        nc = _ty_nc.get(acc.get("type", "SCALAR"), 1)
        if ai in nor_acc_ids and acc.get("type") == "VEC3" and ctype == 5126 and cnt > 0:
            arr = np.frombuffer(bin_data, dtype="<f4", count=cnt * 3, offset=off).reshape(cnt, 3).astype(np.float64)
            ln = np.linalg.norm(arr, axis=1, keepdims=True)
            ln[ln < 1e-9] = 1.0
            arr = arr / ln
            q = np.clip(np.rint(arr * 32767.0), -32767.0, 32767.0).astype("<i2")
            raw = q.tobytes()
            acc["componentType"] = 5122
            acc["normalized"] = True
            n_norm_q += 1
        else:
            raw = bin_data[off:off + cnt * nc * _ct_sz.get(ctype, 4)]
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        nb = dict(bv)
        nb["byteOffset"] = len(new_bin)
        nb["byteLength"] = len(raw)
        nb.pop("byteStride", None)
        new_bin.extend(raw)
        acc["byteOffset"] = 0
        acc["bufferView"] = len(new_bvs)
        new_bvs.append(nb)
    images_out = []
    tex_bytes = 0
    for im in new_images:
        raw = im["bytes"]
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bvs.append({"buffer": 0, "byteOffset": len(new_bin), "byteLength": len(raw)})
        new_bin.extend(raw)
        tex_bytes += len(raw)
        images_out.append({"bufferView": len(new_bvs) - 1, "mimeType": im["mimeType"], "name": im["name"]})
    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    geom_bytes = len(new_bin) - tex_bytes
    g["bufferViews"] = new_bvs
    g["images"] = images_out
    g["textures"] = kept_textures
    if g.get("buffers"):
        g["buffers"][0]["byteLength"] = len(new_bin)
    jb = json.dumps(g, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(jb) % 4 != 0:
        jb += b" "
    total = 12 + 8 + len(jb) + 8 + len(new_bin)
    size_mib = total / 1048576.0
    print(f"    [smart {tag}] {os.path.basename(src_path)}: {orig_len / 1048576:.3f} -> {size_mib:.3f} MiB "
          f"(geom={geom_bytes / 1048576:.2f} json={len(jb) / 1024:.0f}K tex={tex_bytes / 1048576:.2f} "
          f"imgs={len(imgs)}->{len(images_out)} mats={len(g.get('materials', []))} nq={n_norm_q} ds={cfg['diff_side']})", flush=True)
    assert size_mib <= max_mib + 1e-6, f"{os.path.basename(dst_path)} exceeds {max_mib} MiB: {size_mib:.3f}"
    tmp_p = dst_path + ".smart.tmp"
    with open(tmp_p, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A))
        f.write(jb)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_p, dst_path)
    return orig_len, total



def build_sector():
    gt = kbk.load_sector_gt(SECTOR_ID)
    buildings = gt["buildings"]
    streets_osm = gt.get("osm", {}).get("streets") or []
    deduped = _dedupe_buildings(buildings)
    small_infill = _collect_small_infill(buildings, deduped)
    landmark_blds = [b for b in deduped if (b.get("name") or "").strip() in ("Rohloff AG", "Juette GmbH", "ALDI Nord")]
    print(f"[KS-096 Cycle 7] raw={len(buildings)} deduped={len(deduped)} small_infill_cands={len(small_infill)} landmarks={[b['name'] for b in landmark_blds]}")
    cfgs = _block_configs()
    scene_specs = []
    total_trees_inst = 0

    for cfg in cfgs:
        sc, info = _prepare_block(cfg, deduped, streets_osm, landmark_blds, gt, small_infill=small_infill)
        print(f"  [{cfg['id']}] pre-export blds={info['blds_total']} (generic={info['blds_generic']} infill={info['blds_infill']})/{info['blds_expected']} "
              f"tris={info['tris']} verts={info['verts']} trees={info['trees']} details={info['details']}")
        glb_path = os.path.join(LANDMARKS_DIR, f"{cfg['id']}.glb")
        ok, rep = sc.build_and_verify(glb_path, max_mib=3.45, raise_on_fail=False)
        try:
            _compact_glb_smart(glb_path, glb_path, max_mib=2.18, tag=cfg["key"])
            _sz_after = os.path.getsize(glb_path) / 1048576.0
            if isinstance(rep, dict):
                rep["size_mib"] = round(_sz_after, 4)
        except Exception as e:
            print(f"  [smart compact WARN] {cfg['id']}: {e}")
            import traceback
            traceback.print_exc()
        size_mib = os.path.getsize(glb_path) / (1024 * 1024) if os.path.exists(glb_path) else 0.0
        print(f"  [{cfg['id']}] exported ok={ok} smart_size={size_mib:.3f}MiB tris={info['tris']} "
              f"blds={info['blds_total']}/{info['blds_expected']} trees={info['trees']}")
        if not ok:
            print("    issues:", {k: rep.get(k) for k in ("errors", "issues", "road_hits", "max_levitation_m",
                                                          "wheel_sink_m", "wavy_curb_max_curv") if k in rep})
        total_trees_inst += len(sc.tree_instances)
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep if isinstance(rep, dict) else {},
        })

    supersedes = list(gt.get("sector", {}).get("existing_landmark_ids") or [])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    print("[KS-096] register_sector_scenes:", {k: v for k, v in res.items() if k in ("ok", "n_entries", "n_trees", "n_masks", "overlaps", "total_masks")} if isinstance(res, dict) else res)
    print(f"DONE KS-096 Cycle 7 build. scene_glbs={len(scene_specs)} tree_instances={total_trees_inst}")


if __name__ == "__main__":
    build_sector()
