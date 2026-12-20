#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-084 — Industriepark Ost / Linde & Briefpostzentrum (Cycle 5, 6 sub-block GLBs)

Cycle 5 upgrades (targeting 9.1+/10):
- German cantilevered traffic-signal mast arms (Ampel) at the signalized junction cluster
  with overhead 3-lens red/amber/green heads, white-bordered housings, pole repeater heads,
  yellow/black mast bases; bolder stop bars and enlarged directional lane arrows
- Expanded back-yard galvanized security fencing (3+ spans per block) + yard LED floodlight poles
  + loading-dock rubber bumpers and yellow wheel chocks
- Larger 768x168 high-contrast brand fascia signs (Deutsche Post Posthorn, Hoefner diamond,
  Linde roundel) with bold stroke typography for 80-120 m legibility; all Linde/Post halls signed
- Balanced staggered second-row native tree density across all blocks (including ne)
- Smooth radial granite curb corner returns at industrial junctions (audit-validated, curb_wavy=0)
"""
import numpy as _np_preloaded  # Pre-load Blender's native numpy before ksh alters sys.path
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font
import os
import sys
import math
import random
import hashlib

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene
from mapkit import furniture_de
from mapkit.terrain_math import footprint_min_ground_y

SECTOR_ID = "KS-084"
_GT_CACHE = {}
DRY_RUN = os.environ.get("KS084_DRY_RUN", "0") in ("1", "true", "True")
GT_LIFT_MAX = 0.028  # RM crossing max lift above road+max_ground threshold

# 6 disjoint sub-blocks (x0, x1, z0, z1) partition bbox [6800,7800,-3500,-2400]
BLOCKS = [
    ("nw", "Industriepark NW Wellpappe & Formel D", (6800.0, 7300.0, -3500.0, -2950.0), 0),
    ("nm", "Briefpostzentrum West & DOeKA", (7300.0, 7520.0, -3500.0, -2950.0), 1),
    ("ne", "Alliance Healthcare & Gobietstrasse NE", (7520.0, 7800.0, -3500.0, -2950.0), 2),
    ("sw", "Linde Kuehlhaus & Gartencenter SW", (6800.0, 7100.0, -2950.0, -2400.0), 3),
    ("sc", "Hoefner & Briefpostzentrum Sued", (7100.0, 7355.0, -2950.0, -2400.0), 4),
    ("se", "Briefpostzentrum Ost & Otto-Hahn SE", (7355.0, 7800.0, -2950.0, -2400.0), 5),
]

# Camera positions for detail/tree prioritization (incl. diagnostic street/junction cameras)
CAMERAS = [
    (7376.96, -3003.35),  # c01 Otto-Hahn / Waldau-West
    (7168.81, -3077.65),  # c02
    (6937.90, -3129.90),  # c03
    (7649.80, -2527.40),  # c05 Briefpostzentrum
    (6896.10, -3394.10),  # c07
    (7817.30, -3337.10),  # c08 Gobietstrasse
    (7659.53, -2965.53),  # diag_corridor_01 (ne)
    (7430.50, -2559.47),  # diag_corridor_03 (se)
    (7358.32, -2923.03),  # diag_junction_curb_01 (se junction 56265)
    (7444.62, -2583.80),  # signalized junction 62499 (se)
    (6890.50, -2781.84),  # diag_corridor_02 (sw)
]


def _block_code_for(wx, wz):
    if wz < -2950.0:
        if wx < 7300.0:
            return "nw"
        if wx < 7520.0:
            return "nm"
        return "ne"
    if wx < 7100.0:
        return "sw"
    if wx < 7355.0:
        return "sc"
    return "se"


# ----------------------------------------------------------------------------
# Geometry / polygon helpers
# ----------------------------------------------------------------------------
def _poly_contains(px, pz, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i][0], poly[i][1]
        xj, zj = poly[j][0], poly[j][1]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def _poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i][0], pts[i][1]
        x1, z1 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def _poly_centroid(pts):
    a = 0.0
    cx = 0.0
    cz = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i][0], pts[i][1]
        x1, z1 = pts[(i + 1) % n][0], pts[(i + 1) % n][1]
        cr = x0 * z1 - x1 * z0
        a += cr
        cx += (x0 + x1) * cr
        cz += (z0 + z1) * cr
    if abs(a) < 1e-6:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return (cx / (3.0 * a), cz / (3.0 * a))


def _dist_point_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def _dist_to_poly(px, pz, poly):
    if _poly_contains(px, pz, poly):
        return 0.0
    d = 1e18
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        d = min(d, _dist_point_seg(px, pz, float(a[0]), float(a[1]), float(b[0]), float(b[1])))
    return d


def _clean_poly(poly, min_eps=0.45):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < min_eps:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_eps:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_eps:
        out = out[:-1]
    # remove near-collinear vertices
    changed = True
    while changed and len(out) > 3:
        changed = False
        n = len(out)
        for i in range(n):
            a = out[(i - 1) % n]
            b = out[i]
            c = out[(i + 1) % n]
            ux, uz = b[0] - a[0], b[1] - a[1]
            vx, vz = c[0] - b[0], c[1] - b[1]
            lu = math.hypot(ux, uz)
            lv = math.hypot(vx, vz)
            if lu < 1e-6 or lv < 1e-6:
                out.pop(i)
                changed = True
                break
            cross = abs(ux * vz - uz * vx) / (lu * lv)
            dot = (ux * vx + uz * vz) / (lu * lv)
            if cross < 0.03 and dot > 0.0:
                out.pop(i)
                changed = True
                break
    return out


def _clip_poly_rect(poly, x0, x1, z0, z1):
    def clip(pts, inside, inter):
        out = []
        if not pts:
            return out
        prev = pts[-1]
        pin = inside(prev)
        for cur in pts:
            cin = inside(cur)
            if cin:
                if not pin:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pin:
                out.append(inter(prev, cur))
            prev = cur
            pin = cin
        return out

    def ix(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / ((b[0] - a[0]) or 1e-12))

    def iz(zc):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (zc - a[1]) / ((b[1] - a[1]) or 1e-12), zc)

    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6:
        pts = pts[:-1]
    pts = clip(pts, lambda p: p[0] >= x0, ix(x0))
    pts = clip(pts, lambda p: p[0] <= x1, ix(x1))
    pts = clip(pts, lambda p: p[1] >= z0, iz(z0))
    pts = clip(pts, lambda p: p[1] <= z1, iz(z1))
    return _clean_poly(pts, min_eps=0.35)


def _poly_clear_of_asphalt(sc, poly, pad=0.55, step=2.3):
    """Return (ok, offending_xy) checking boundary +/- pad and interior grid against asphalt."""
    n = len(poly)
    if n < 3:
        return False, (0, 0)
    if _poly_area(poly) < 8.0:
        return False, (0, 0)
    c = _poly_centroid(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        ax, az = float(a[0]), float(a[1])
        bx, bz = float(b[0]), float(b[1])
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-4:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        ns = max(1, int(math.ceil(L / 0.85)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = ax + (bx - ax) * t, az + (bz - az) * t
            for d in (-pad, 0.0, pad):
                px, pz = ex + nx * d, ez + nz * d
                if sc.is_asphalt(px, pz):
                    return False, (px, pz)
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    nx = max(1, int((x1 - x0) / step))
    nz = max(1, int((z1 - z0) / step))
    for i in range(nx + 1):
        for j in range(nz + 1):
            px = x0 + (x1 - x0) * i / nx
            pz = z0 + (z1 - z0) * j / nz
            if _poly_contains(px, pz, poly) and sc.is_asphalt(px, pz):
                return False, (px, pz)
    if sc.is_asphalt(c[0], c[1]):
        return False, c
    return True, None


def _obb_of_poly(poly):
    arr = [(float(p[0]), float(p[1])) for p in poly]
    n = len(arr)
    best = None
    for i in range(n):
        dx = arr[(i + 1) % n][0] - arr[i][0]
        dz = arr[(i + 1) % n][1] - arr[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in arr]
        pv = [p[0] * vx + p[1] * vz for p in arr]
        u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        if best is None or lu * lv < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                best = (lu * lv, cx, cz, lu, lv, yaw)
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = (lu * lv, cx, cz, lv, lu, yaw)
    return best


def _obb_hits_asphalt(sc, cx, cz, L, W, yaw):
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def _safe_collider(sc, box_id, poly, base_y, height):
    """Register a building collider box whose 3x3 verify grid is strictly off asphalt."""
    obb = _obb_of_poly(poly)
    if obb is None:
        return None
    _, cx, cz, L, W, yaw = obb
    for s in (1.0, 0.94, 0.88, 0.82, 0.75, 0.68, 0.60, 0.52, 0.44, 0.36):
        Ls, Ws = L * s, W * s
        if Ls < 1.2 or Ws < 1.2:
            break
        if not _obb_hits_asphalt(sc, cx, cz, Ls, Ws, yaw):
            sc.register_collision_box(
                box_id, "building", cx, cz, Ls, Ws, yaw, float(base_y), float(height),
                footprint_xz=[(float(p[0]), float(p[1])) for p in poly],
            )
            return (cx, cz, Ls, Ws, yaw)
    # fallback: small square around centroid
    cxr, czr = _poly_centroid(poly)
    for s in (4.0, 3.0, 2.2, 1.6):
        if not _obb_hits_asphalt(sc, cxr, czr, s, s, 0.0):
            sc.register_collision_box(
                box_id, "building", cxr, czr, s, s, 0.0, float(base_y), float(height),
                footprint_xz=[(float(p[0]), float(p[1])) for p in poly],
            )
            return (cxr, czr, s, s, 0.0)
    return None


def _fit_bld_poly(sc, poly):
    """Clip-checked polygon fit: keep true footprint, shrink slightly only if asphalt encroaches."""
    poly = _clean_poly(poly, 0.40)
    if len(poly) < 3 or _poly_area(poly) < 9.0:
        return None
    c = _poly_centroid(poly)
    for s in (1.0, 0.97, 0.94, 0.90, 0.86, 0.82, 0.77, 0.72, 0.66, 0.60, 0.54, 0.48, 0.42, 0.36):
        cand = poly if s == 1.0 else [(c[0] + (p[0] - c[0]) * s, c[1] + (p[1] - c[1]) * s) for p in poly]
        if _poly_area(cand) < 9.0:
            continue
        ok, _ = _poly_clear_of_asphalt(sc, cand, pad=0.52, step=2.3)
        if ok:
            return cand
    return None


def _fit_bld_rect(sc, bld, qbbox):
    """Fallback oriented-rectangle edge-pull fitter for oddly shaped footprints."""
    try:
        corners_raw, _m = kbk.oriented_rect_from_poly(bld["polygon_world"])
    except Exception:
        return None
    cur = [(float(p[0]), float(p[1])) for p in corners_raw]
    x0, x1, z0, z1 = qbbox
    cx = sum(p[0] for p in cur) / len(cur)
    cz = sum(p[1] for p in cur) / len(cur)
    for _step in range(26):
        cur = [(max(x0 + 0.6, min(x1 - 0.6, p[0])), max(z0 + 0.6, min(z1 - 0.6, p[1]))) for p in cur]
        if _poly_area(cur) < 10.0:
            return None
        ok, hit = _poly_clear_of_asphalt(sc, cur, pad=0.52, step=2.2)
        if ok:
            return cur
        hx, hz = hit
        dists = [math.hypot(p[0] - hx, p[1] - hz) for p in cur]
        ci = int(min(range(4), key=lambda i: dists[i]))
        if dists[ci] > 6.0:
            cur[ci] = (cx + (cur[ci][0] - cx) * 0.86, cz + (cur[ci][1] - cz) * 0.86)
        else:
            cur = [(cx + (p[0] - cx) * 0.93, cz + (p[1] - cz) * 0.93) for p in cur]
    return None


# ----------------------------------------------------------------------------
# Low-level world / face emitters
# ----------------------------------------------------------------------------
def _to_l(sc, wx, wy, wz):
    return sc.to_local(wx, wy, wz)


def _face_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, float(y), fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _quad_world(sc, p0, p1, p2, p3, mat, outward_w=None, uv_scale=0.5, force_up=False, smooth=False):
    """Emit world-space quad with optional outward orientation check."""
    a = sc.to_local(*p0)
    b = sc.to_local(*p1)
    c = sc.to_local(*p2)
    d = sc.to_local(*p3)
    if force_up:
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        # Blender local coordinates: x East, y North, z Up -> up = +z
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            b, d = d, b
            p1, p3 = p3, p1
    elif outward_w is not None:
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        ow = (outward_w[0], -outward_w[2], outward_w[1])
        if fn[0] * ow[0] + fn[1] * ow[1] + fn[2] * ow[2] < 0.0:
            b, d = d, b
            p1, p3 = p3, p1
    sc.mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=uv_scale, smooth=smooth)


def _quad_world_uv(sc, p0, p1, p2, p3, mat, outward_w, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    a = sc.to_local(*p0)
    b = sc.to_local(*p1)
    c = sc.to_local(*p2)
    d = sc.to_local(*p3)
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ow = (outward_w[0], -outward_w[2], outward_w[1])
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if fn[0] * ow[0] + fn[1] * ow[1] + fn[2] * ow[2] < 0.0:
        b, d = d, b
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*q) for q in (a, b, c, d)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_face_front(sc, fr, u0, u1, y0, y1, d, mat, uv_scale=0.5):
    if u1 - u0 < 0.05 or y1 - y0 < 0.04:
        return
    nx, nz = float(fr["nx"]), float(fr["nz"])
    p0 = sc.to_local(*_face_pt(fr, u0, y0, d))
    p1 = sc.to_local(*_face_pt(fr, u1, y0, d))
    p2 = sc.to_local(*_face_pt(fr, u1, y1, d))
    p3 = sc.to_local(*_face_pt(fr, u0, y1, d))
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if fn[0] * nx + fn[2] * (-nz) < 0.0:
        p1, p3 = p3, p1
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale)


def _emit_face_uv(sc, fr, u0, u1, y0, y1, d, mat):
    nx, nz = float(fr["nx"]), float(fr["nz"])
    pts = [sc.to_local(*_face_pt(fr, u, y, d)) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if fn[0] * nx + fn[2] * (-nz) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_face_uv_rect(sc, fr, u0, u1, y0, y1, d, mat, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Textured vertical quad in building face frame with explicit sub-rect UVs (outward facing)."""
    nx, nz = float(fr["nx"]), float(fr["nz"])
    pts = [sc.to_local(*_face_pt(fr, u, y, d)) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))]
    a0, v0, a1, v1 = uv_rect
    uvs = [(a0, v0), (a1, v0), (a1, v1), (a0, v1)]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if fn[0] * nx + fn[2] * (-nz) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _add_wall_brand_band(sc, bh, edge_idx, text, bg_rgb, fg_rgb, width_max=22.0):
    """Cycle 9: giant brand fascia band on the upper wall of an arterial-facing hall (existing 768x168 texture)."""
    fr = bh.faces.get(str(edge_idx))
    if fr is None:
        return False
    L = float(fr["L"])
    if L < 12.0:
        return False
    try:
        key = _brand_sign_tex(sc, text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        return False
    yt = float(bh.eave_y)
    yb_ = float(bh.plinth_top_y)
    h_avail = max(0.0, yt - 0.85 - (yb_ + 2.05))
    sw = min(float(width_max), max(8.0, L * 0.62))
    sh = sw / 4.571
    if sh > h_avail:
        sh = h_avail
        sw = sh * 4.571
    if sh < 1.85 or sw < 6.5:
        return False
    if sw > L - 1.0:
        sw = L - 1.0
        sh = sw / 4.571
    y1 = yt - 0.85
    y0 = y1 - sh
    uc = L * 0.5
    _emit_face_box_frame(sc, fr, uc - sw * 0.5 - 0.22, uc + sw * 0.5 + 0.22, y0 - 0.22, y1 + 0.22, 0.0, 0.30, "IndSignDark", uv_scale=0.5, skip_bottom=False)
    _emit_face_uv_quad_oriented(sc, fr, uc - sw * 0.5, uc + sw * 0.5, y0, y1, 0.315, key)
    return True


def _add_pallet_cage_prop(sc, wx, wz, yaw_deg, kind="pallets", seed=0, bud=None):
    """Cycle 9 lightweight yard logistics prop: pallet stack (2 tiers) or mesh roll-cage (8-24 verts)."""
    if sc.is_asphalt(wx, wz):
        return False
    for ox, oz in ((0.55, 0.0), (-0.55, 0.0), (0.0, 0.55), (0.0, -0.55)):
        if sc.is_asphalt(wx + ox, wz + oz):
            return False
    try:
        gy = float(sc.fsb.hgt_at(wx, wz))
    except Exception:
        gy = float(sc.anchor_y)
    if kind == "pallets":
        # 2 stacked EUR pallets with cardboard cartons (wrapped white top)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.62, 0.62, -0.42, 0.42, gy - 0.04, gy + 0.15, "IndRailTimber", uv_scale=0.8, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.58, 0.58, -0.38, 0.38, gy + 0.15, gy + 0.62, "IndRailTimber", uv_scale=0.8, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.54, 0.54, -0.35, 0.35, gy + 0.62, gy + 1.12, "IndCladWhite", uv_scale=0.7, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.40, 0.40, -0.30, 0.30, gy + 1.12, gy + 1.48, "IndTrimLight", uv_scale=0.7, skip_bottom=True)
        if bud is not None:
            bud[0] -= 24
    else:
        # galvanized mesh roll-cage trolley
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.40, 0.40, -0.34, 0.34, gy + 0.06, gy + 1.28, "IndFenceSteel", uv_scale=0.9, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.44, 0.44, -0.38, 0.38, gy + 1.28, gy + 1.36, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.42, -0.34, -0.36, 0.36, gy - 0.02, gy + 1.30, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
        if bud is not None:
            bud[0] -= 24
    return True


def _bay_number_atlas(sc):
    """Cycle 9: single shared 1024x64 baseline SOF0 number atlas (8 cells: TOR 01..08), one texture per GLB."""
    key = "ShopSign_K084_BayNums"
    path = os.path.join(sc.mat_bank.cache_dir, "mk_BayNumbersK084.jpg")
    sc.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 1024, 64
    im = _pil_image.new("RGB", (W, H), (240, 190, 18))
    dr = _pil_draw.Draw(im)
    fnt = None
    for fp in ("/usr/share/fonts/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            fnt = _pil_font.truetype(fp, 46)
            break
        except Exception:
            fnt = None
    if fnt is None:
        fnt = _pil_font.load_default()
    for i in range(8):
        x0 = i * 128
        dr.rectangle([x0, 0, x0 + 127, H - 1], outline=(16, 16, 18), width=5)
        dr.rectangle([x0 + 7, 7, x0 + 120, H - 8], outline=(18, 18, 20), width=2)
        txt = f"{i + 1:02d}"
        bb = dr.textbbox((0, 0), txt, font=fnt, stroke_width=2)
        tx = x0 + (128 - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (H - (bb[3] - bb[1])) // 2 - bb[1]
        dr.text((tx, ty), txt, font=fnt, fill=(16, 16, 18), stroke_width=2, stroke_fill=(16, 16, 18))
    im.save(path, format="JPEG", quality=82, optimize=True, progressive=False, subsampling=0)
    return key


def _emit_face_quad_auto(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_scale=0.5):
    """Front face at d1 + top/bottom/end caps when protruding (full 3D applied panel)."""
    if u1 - u0 < 0.08 or y1 - y0 < 0.05:
        return
    _emit_face_front(sc, fr, u0, u1, y0, y1, d1, mat, uv_scale)
    if d1 - d0 > 0.06:
        nx, nz = float(fr["nx"]), float(fr["nz"])
        # top face
        _quad_world(
            sc, _face_pt(fr, u0, y1, d0), _face_pt(fr, u1, y1, d0),
            _face_pt(fr, u1, y1, d1), _face_pt(fr, u0, y1, d1),
            mat, outward_w=(0.0, 1.0, 0.0), uv_scale=uv_scale, force_up=True,
        )
        # bottom face
        _quad_world(
            sc, _face_pt(fr, u0, y0, d0), _face_pt(fr, u1, y0, d0),
            _face_pt(fr, u1, y0, d1), _face_pt(fr, u0, y0, d1),
            mat, outward_w=(0.0, -1.0, 0.0), uv_scale=uv_scale,
        )
        # ends
        for ue, sgn in ((u0, -1.0), (u1, 1.0)):
            ux, uz = float(fr["ux"]), float(fr["uz"])
            _quad_world(
                sc, _face_pt(fr, ue, y0, d0), _face_pt(fr, ue, y0, d1),
                _face_pt(fr, ue, y1, d1), _face_pt(fr, ue, y1, d0),
                mat, outward_w=(ux * sgn, 0.0, uz * sgn), uv_scale=uv_scale,
            )


def _emit_box_local(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, y0, y1, mat, uv_scale=1.0, skip_bottom=False, skip_sides=False):
    # Shared-vertex oriented box (identical outward faces, 3x fewer vertices)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, y0, y1, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, y0, y1, mat, uv_scale=1.0, skip_bottom=True):
    """Shared-vertex oriented box: 8 verts + 5/6 faces (cuts prop/fence/truck cost 3x)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def lp(lx, ly, y):
        wx_ = wx + lx * c - ly * s
        wz_ = wz - (lx * s + ly * c)
        p = sc.to_local(wx_, float(y), wz_)
        return sc.mesh.add_vert(p[0], p[1], p[2])

    v000 = lp(lx0, ly0, y0); v100 = lp(lx1, ly0, y0); v110 = lp(lx1, ly1, y0); v010 = lp(lx0, ly1, y0)
    v001 = lp(lx0, ly0, y1); v101 = lp(lx1, ly0, y1); v111 = lp(lx1, ly1, y1); v011 = lp(lx0, ly1, y1)
    dx = abs(lx1 - lx0) * uv_scale
    dy = abs(ly1 - ly0) * uv_scale
    dz = abs(y1 - y0) * uv_scale

    def q(idxs, uw, vh):
        sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)], smooth=False)

    q((v001, v101, v111, v011), dx, dy)
    if not skip_bottom:
        q((v000, v010, v110, v100), dx, dy)
    q((v000, v100, v101, v001), dx, dz)
    q((v110, v010, v011, v111), dx, dz)
    q((v010, v000, v001, v011), dy, dz)
    q((v100, v110, v111, v101), dy, dz)


def _emit_box_world_fast(sc, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=1.0, skip_bottom=True):
    """Shared-vertex axis-aligned world-space box (8 verts instead of 24)."""
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    cx, cz = 0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1)
    hx, hz = 0.5 * (wx1 - wx0), 0.5 * (wz1 - wz0)
    _emit_oriented_box_fast(sc, cx, cz, 0.0, -hx, hx, -hz, hz, wy0, wy1, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def _emit_face_box_frame(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_scale=1.0, skip_bottom=False):
    """Axis-aligned box expressed in a building face frame (u along face, d outward). Shared-vertex 8 verts."""
    ux, uz = float(fr["ux"]), float(fr["uz"])
    yaw_f = math.degrees(math.atan2(-uz, ux))
    # For this yaw: local +X -> (ux, uz), local +Y -> (uz, -ux) = -n -> negative d is local +Y.
    _emit_oriented_box_fast(sc, float(fr["p0"][0]), float(fr["p0"][1]), yaw_f,
                            u0, u1, -d1, -d0, y0, y1, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def _emit_face_uv_quad_oriented(sc, fr, u0, u1, y0, y1, d, mat, flip_uv=False):
    """Textured quad in a building face frame (outward facing) with explicit 0..1 UVs."""
    nx, nz = float(fr["nx"]), float(fr["nz"])
    pts = [sc.to_local(*_face_pt(fr, u, y, d)) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if flip_uv:
        uvs = [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    a, b, cc, dd = pts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (dd[0] - a[0], dd[1] - a[1], dd[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if fn[0] * nx + fn[2] * (-nz) < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_face_uv_quad_back(sc, fr, u0, u1, y0, y1, d, mat):
    """Textured quad facing opposite the face outward normal (viewed from behind)."""
    nx, nz = float(fr["nx"]), float(fr["nz"])
    # viewer on -n side: left/right reverse relative to outward view
    pts = [sc.to_local(*_face_pt(fr, u1, y0, d)), sc.to_local(*_face_pt(fr, u0, y0, d)),
           sc.to_local(*_face_pt(fr, u0, y1, d)), sc.to_local(*_face_pt(fr, u1, y1, d))]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    a, b, cc, dd = pts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (dd[0] - a[0], dd[1] - a[1], dd[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if fn[0] * (-nx) + fn[2] * nz < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_oriented_quad_uv(sc, wx, wz, yaw_deg, lx0, lx1, ly, y0, y1, mat, uv_rect=(0.0, 0.0, 1.0, 1.0), face_sign=1.0):
    """Textured vertical quad in an oriented local frame (same convention as _emit_oriented_box_fast:
    local +X = (cos, -sin) world, local +Y = (-sin, -cos) world). face_sign=+1 faces local +Y, -1 faces -Y."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly_, y):
        return sc.to_local(wx + lx * c - ly_ * s, float(y), wz - (lx * s + ly_ * c))

    u0, v0, u1, v1 = uv_rect
    if face_sign >= 0.0:
        pts = [wp(lx1, ly, y0), wp(lx0, ly, y0), wp(lx0, ly, y1), wp(lx1, ly, y1)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        ow = (-s, -c)
    else:
        pts = [wp(lx0, ly, y0), wp(lx1, ly, y0), wp(lx1, ly, y1), wp(lx0, ly, y1)]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        ow = (s, c)
    a, b, cc, dd = pts
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (dd[0] - a[0], dd[1] - a[1], dd[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ow_l = (ow[0], -ow[1], 0.0)
    if fn[0] * ow_l[0] + fn[1] * ow_l[1] < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_oriented_disc(sc, wx, wz, yaw_deg, cx_l, ly, cy, radius, mat, segs=10, face_sign=1.0, uv_scale=0.49):
    """Lightweight circular badge (fan of segs triangles) in local XZ plane facing +Y or -Y.
    If uv_scale is not None maps vertices to centered circular UVs (for round sign textures)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def lp(lx, ly_, z):
        return sc.to_local(wx + lx * c - ly_ * s, float(cy + z), wz - (lx * s + ly_ * c))

    ctr = sc.mesh.add_vert(*lp(cx_l, ly, 0.0))
    ring_idx = []
    ring_uv = []
    for k in range(segs):
        ang = math.tau * k / segs
        rx, rz = math.cos(ang), math.sin(ang)
        ring_idx.append(sc.mesh.add_vert(*lp(cx_l + rx * radius, ly, rz * radius)))
        if uv_scale is not None:
            if face_sign >= 0.0:
                u = 0.5 - rx * uv_scale
            else:
                u = 0.5 + rx * uv_scale
            v = 0.5 + rz * uv_scale
            ring_uv.append((u, v))
        else:
            ring_uv.append((0.5 + rx * 0.5, 0.5 + rz * 0.5))
    c_uv = (0.5, 0.5)
    for k in range(segs):
        kn = (k + 1) % segs
        if face_sign >= 0.0:
            ids = (ctr, ring_idx[kn], ring_idx[k])
            uvs = [c_uv, ring_uv[kn], ring_uv[k]]
        else:
            ids = (ctr, ring_idx[k], ring_idx[kn])
            uvs = [c_uv, ring_uv[k], ring_uv[kn]]
        sc.mesh.add_face(list(ids), mat, uvs=uvs, smooth=False)


def _emit_beam_3d(sc, p_a, p_b, w, h, mat, uv_scale=1.0):
    """World-space rectangular beam between 3D points p_a, p_b (w perpendicular, h depth).
    Cycle 6: shared-vertex 8-vert prism (was 16 verts / 4 duplicated quads) with outward normals
    and planar UVs. Supports sloped and vertical beams."""
    ax, ay, az = float(p_a[0]), float(p_a[1]), float(p_a[2])
    bx, by, bz = float(p_b[0]), float(p_b[1]), float(p_b[2])
    dx, dy, dz = bx - ax, by - ay, bz - az
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    hlen = math.hypot(dx, dz)
    if hlen > 1e-6:
        ux, uz = -dz / hlen, dx / hlen
    else:
        ux, uz = 1.0, 0.0
    axn, ayn, azn = dx / L, dy / L, dz / L
    # V = U x axis (perpendicular to both, mostly vertical)
    vx = -uz * ayn
    vy = uz * axn - ux * azn
    vz = ux * ayn
    vl = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
    vx, vy, vz = vx / vl, vy / vl, vz / vl
    uw, vh = w * 0.5, h * 0.5
    corners_off = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    idxs = []
    for end_a in (True, False):
        for su, sv in corners_off:
            ox = ux * su * uw + vx * sv * vh
            oy = vy * sv * vh
            oz = uz * su * uw + vz * sv * vh
            if end_a:
                wx_, wy_, wz_ = ax + ox, ay + oy, az + oz
            else:
                wx_, wy_, wz_ = bx + ox, by + oy, bz + oz
            lp = sc.to_local(wx_, wy_, wz_)
            idxs.append(sc.mesh.add_vert(lp[0], lp[1], lp[2]))
    verts_l = [sc.mesh.verts[i] for i in idxs]
    ctr_l = (
        sum(p[0] for p in verts_l) / 8.0,
        sum(p[1] for p in verts_l) / 8.0,
        sum(p[2] for p in verts_l) / 8.0,
    )
    # Open-ended prism: 4 side faces only (matches Cycle 5 export footprint, saves 1/3 beam tris)
    face_off = [
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    for off in face_off:
        q = [verts_l[k] for k in off]
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        fc = (
            (q[0][0] + q[1][0] + q[2][0] + q[3][0]) * 0.25,
            (q[0][1] + q[1][1] + q[2][1] + q[3][1]) * 0.25,
            (q[0][2] + q[1][2] + q[2][2] + q[3][2]) * 0.25,
        )
        out = (fc[0] - ctr_l[0], fc[1] - ctr_l[1], fc[2] - ctr_l[2])
        flip = (n[0] * out[0] + n[1] * out[1] + n[2] * out[2]) < 0.0
        du = math.sqrt((q[1][0] - q[0][0]) ** 2 + (q[1][1] - q[0][1]) ** 2 + (q[1][2] - q[0][2]) ** 2) * uv_scale
        dv = math.sqrt((q[3][0] - q[0][0]) ** 2 + (q[3][1] - q[0][1]) ** 2 + (q[3][2] - q[0][2]) ** 2) * uv_scale
        ids = [idxs[k] for k in off]
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
        if flip:
            ids = [ids[0], ids[3], ids[2], ids[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        sc.mesh.add_face(ids, mat, uvs=uvs, smooth=False)


def _cyl_world(sc, wx, wz, y0, y1, r, mat, segs=8, cap_top=True):
    lx = float(wx) - sc.anchor_x
    ly = -(float(wz) - sc.anchor_z)
    sc.mesh.add_cylinder_world(lx, ly, float(y0) - sc.anchor_y, float(y1) - sc.anchor_y, float(r), mat, segs=segs, cap_top=cap_top, cap_bottom=False)


def _add_face_panel(sc, fr, u0, u1, y0, y1, d0, d1, mat):
    _emit_face_quad_auto(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_scale=0.5)


# ----------------------------------------------------------------------------
# Materials per sub-block
# ----------------------------------------------------------------------------
def _register_materials(sc):
    mb = sc.mat_bank
    solids = [
        ("IndAccentRed", (0.58, 0.045, 0.032), 0.42, 0.12),
        ("IndAccentYellow", (0.82, 0.58, 0.025), 0.40, 0.12),
        ("IndAccentBlue", (0.035, 0.12, 0.42), 0.42, 0.12),
        ("IndAccentGreen", (0.035, 0.20, 0.10), 0.46, 0.10),
        ("IndAccentOrange", (0.76, 0.24, 0.025), 0.42, 0.12),
        ("IndTrimDark", (0.095, 0.105, 0.12), 0.42, 0.45),
        ("IndTrimLight", (0.66, 0.69, 0.72), 0.44, 0.42),
        ("IndDockDark", (0.10, 0.11, 0.13), 0.62, 0.25),
        ("IndHVACLight", (0.58, 0.61, 0.64), 0.48, 0.38),
        ("IndSkylight", (0.28, 0.38, 0.46), 0.20, 0.15),
        ("IndBollardYellow", (0.80, 0.55, 0.02), 0.46, 0.15),
        ("IndHazardYellow", (0.86, 0.54, 0.006), 0.48, 0.05),  # Cycle 14: brighter hazard yellow (shaded NE apron + gate post sleeves)
        ("IndHazardBlack", (0.018, 0.020, 0.024), 0.66, 0.08),
        ("IndSignDark", (0.055, 0.06, 0.07), 0.46, 0.35),
        ("IndRailTimber", (0.29, 0.19, 0.105), 0.80, 0.0),
        ("IndFrameGreen", (0.030, 0.155, 0.085), 0.34, 0.50),
        ("IndFrameBlue", (0.025, 0.095, 0.28), 0.34, 0.50),
        ("RM_WhiteLine", (0.92, 0.92, 0.88), 0.72, 0.0),
        ("RM_YellowLine", (0.92, 0.72, 0.06), 0.72, 0.0),
        ("RM_BlueZone", (0.12, 0.20, 0.42), 0.72, 0.0),
        ("RM_CycleRed", (0.47, 0.055, 0.045), 0.72, 0.0),
        ("IndTruckWhite", (0.78, 0.80, 0.82), 0.36, 0.25),
        ("IndTruckDark", (0.08, 0.09, 0.11), 0.55, 0.20),
        ("IndTruckRed", (0.55, 0.04, 0.035), 0.36, 0.25),
        ("IndTruckBlue", (0.03, 0.10, 0.34), 0.36, 0.25),
        ("IndTireBlack", (0.025, 0.025, 0.028), 0.88, 0.0),
        ("IndFenceSteel", (0.22, 0.25, 0.28), 0.52, 0.45),
        ("IndPortalSteel", (0.12, 0.135, 0.16), 0.38, 0.55),
        ("IndRampConcrete", (0.52, 0.53, 0.52), 0.82, 0.0),
        ("IndShrubGreen", (0.045, 0.135, 0.042), 0.82, 0.0),
        ("IndShrubLight", (0.090, 0.235, 0.070), 0.80, 0.0),
        ("IndSignalRed", (0.95, 0.035, 0.020), 0.28, 0.05),
        ("IndSignalAmber", (0.98, 0.60, 0.015), 0.28, 0.05),
        ("IndSignalGreen", (0.025, 0.78, 0.20), 0.28, 0.05),
        ("IndYardLight", (0.94, 0.95, 0.92), 0.30, 0.10),
    ]
    for name, rgb, rough, met in solids:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=met, spec=0.35)
    # Trim heavy background PBR textures to 256px (keeps nw/se comfortably <= 2.18 MiB)
    for _tk, _md in (
        ("granite_de", 256),
        ("cobble_cool_de", 256),
        ("concrete_conc", 256),
        ("concrete_block_de", 256),
        ("roof_slate_de", 256),
        ("grass", 256),
        ("plaster_warm_de", 256),
        ("plaster_grey_de", 256),
        ("plaster_cream_de", 256),
    ):
        if _tk in mb._tex_specs:
            _spec2 = dict(mb._tex_specs[_tk])
            _spec2["max_dim"] = _md
            mb._tex_specs[_tk] = _spec2
    # Ribbed light-grey/white corrugated metal cladding + roof decks (Poly Haven corrugated iron maps)
    tmpl = mb._tex_specs.get("roof_metal_de")
    if tmpl is not None:
        def clad(name, tint, rough=0.56, met=0.28):
            spec = dict(tmpl)
            spec["tint"] = tint
            spec["roughness"] = rough
            spec["metallic"] = met
            spec["max_dim"] = 256
            mb._tex_specs[name] = spec
        clad("IndCladLight", (1.02, 1.05, 1.07), 0.54, 0.30)
        clad("IndCladWhite", (1.30, 1.33, 1.33), 0.55, 0.26)
        clad("IndCladCool", (0.84, 0.92, 1.02), 0.54, 0.30)
        clad("IndRoofMetalLight", (0.92, 0.96, 1.00), 0.58, 0.32)
        clad("IndRoofMetalDark", (0.56, 0.60, 0.65), 0.60, 0.34)


# ----------------------------------------------------------------------------
# Building style classification
# ----------------------------------------------------------------------------
def _ascii_upper(text, max_len=22):
    rep = {"ä": "AE", "ö": "OE", "ü": "UE", "Ä": "AE", "Ö": "OE", "Ü": "UE", "ß": "SS"}
    out = []
    for ch in str(text):
        if ch in rep:
            out.append(rep[ch])
        elif 32 <= ord(ch) < 127:
            out.append(ch.upper())
        else:
            out.append(" ")
    s = " ".join("".join(out).split())
    return s[:max_len]


def _brand_sign_tex(sc, text, bg_rgb=(226, 178, 16), fg_rgb=(18, 18, 18)):
    """Crisp high-contrast 768x168 PIL brand sign with Posthorn / Hoefner / Linde badges,
    bold stroke-emboldened typography and high-contrast frame (baseline SOF0 JPEG)."""
    up = _ascii_upper(text, 30)
    key = "ShopSign_K084_" + hashlib.md5(f"v5|{up}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:8]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 768, 168
    lum = 0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2]
    frame_col = (14, 14, 16) if lum > 140 else (246, 246, 242)
    im = _pil_image.new("RGB", (W, H), bg_rgb)
    dr = _pil_draw.Draw(im)
    # Subtle top highlight / bottom shade bands for depth
    top_col = tuple(min(255, int(c * 1.08 + 8)) for c in bg_rgb)
    bot_col = tuple(max(0, int(c * 0.82)) for c in bg_rgb)
    dr.rectangle([0, 0, W, 18], fill=top_col)
    dr.rectangle([0, H - 22, W, H], fill=bot_col)
    # Thick outer border + crisp inner keyline
    dr.rectangle([0, 0, W - 1, H - 1], outline=frame_col, width=9)
    dr.rectangle([11, 11, W - 12, H - 12], outline=bg_rgb, width=3)
    x_text0 = 20
    if "POST" in up or "BRIEF" in up:
        # Big black Posthorn roundel badge on white rim with bold golden Posthorn
        cx, cy, rr = 78, H // 2, 54
        dr.ellipse([cx - rr - 5, cy - rr - 5, cx + rr + 5, cy + rr + 5], fill=(248, 248, 244))
        dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(18, 16, 14))
        dr.ellipse([cx - rr + 7, cy - rr + 7, cx + rr - 7, cy + rr - 7], outline=(246, 194, 12), width=4)
        horn_col = (248, 196, 14)
        dr.arc([cx - 32, cy - 26, cx + 18, cy + 24], start=15, end=315, fill=horn_col, width=9)
        dr.arc([cx - 18, cy - 12, cx + 28, cy + 30], start=80, end=370, fill=horn_col, width=7)
        dr.arc([cx - 40, cy - 12, cx - 8, cy + 22], start=110, end=320, fill=horn_col, width=6)
        dr.line([(cx + 14, cy - 8), (cx + 34, cy - 28)], fill=horn_col, width=11)
        dr.polygon([(cx + 26, cy - 36), (cx + 44, cy - 34), (cx + 36, cy - 16)], fill=horn_col)
        dr.line([(cx - 12, cy + 12), (cx - 12, cy + 34)], fill=horn_col, width=8)
        dr.polygon([(cx - 22, cy + 38), (cx - 2, cy + 38), (cx - 12, cy + 26)], fill=horn_col)
        x_text0 = 146
    elif "HOEFFNER" in up:
        # Bold layered white/red diamond badge
        cx, cy = 78, H // 2
        dr.polygon([(cx, cy - 56), (cx + 56, cy), (cx, cy + 56), (cx - 56, cy)], fill=(250, 248, 242))
        dr.polygon([(cx, cy - 44), (cx + 44, cy), (cx, cy + 44), (cx - 44, cy)], fill=(186, 20, 18))
        dr.polygon([(cx, cy - 28), (cx + 28, cy), (cx, cy + 28), (cx - 28, cy)], fill=(250, 248, 242))
        dr.polygon([(cx, cy - 13), (cx + 13, cy), (cx, cy + 13), (cx - 13, cy)], fill=(186, 20, 18))
        x_text0 = 146
    elif "LINDE" in up:
        # High-contrast Linde roundel: white ring + deep blue disc + crisp white cross
        cx, cy, rr = 78, H // 2, 52
        dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(250, 252, 255))
        dr.ellipse([cx - rr + 8, cy - rr + 8, cx + rr - 8, cy + rr - 8], fill=(10, 60, 160))
        dr.ellipse([cx - rr + 18, cy - rr + 18, cx + rr - 18, cy + rr - 18], outline=(245, 249, 255), width=4)
        dr.rectangle([cx - 24, cy - 6, cx + 24, cy + 6], fill=(248, 251, 255))
        dr.rectangle([cx - 6, cy - 24, cx + 6, cy + 24], fill=(248, 251, 255))
        x_text0 = 144
    else:
        # Bold left accent block with contrasting keyline
        dr.rectangle([18, 20, 40, H - 26], fill=fg_rgb)
        dr.rectangle([44, 20, 50, H - 26], fill=frame_col)
        x_text0 = 64
    base_size = 78 if len(up) <= 13 else (64 if len(up) <= 19 else 50)
    avail_w = W - x_text0 - 18
    font = None
    font_paths = ("/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    for fs in range(base_size, 20, -2):
        fnt = None
        for fp in font_paths:
            try:
                fnt = _pil_font.truetype(fp, fs)
                break
            except Exception:
                fnt = None
        if fnt is None:
            fnt = _pil_font.load_default()
        bb = dr.textbbox((0, 0), up, font=fnt, stroke_width=2)
        if (bb[2] - bb[0]) <= avail_w:
            font = fnt
            break
    if font is None:
        try:
            font = _pil_font.truetype(font_paths[0], 26)
        except Exception:
            font = _pil_font.load_default()
    sw_txt = 2 if len(up) <= 19 else 1
    bb = dr.textbbox((0, 0), up, font=font, stroke_width=sw_txt)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x_text0 + max(0, (W - x_text0 - 18 - tw) // 2)
    ty = (H - th) // 2 - bb[1] - 2
    # Subtle drop shadow for contrast, then bold stroke-emboldened text
    sh_col = (10, 12, 14) if lum > 140 else (246, 246, 242)
    dr.text((tx + 2, ty + 3), up, font=font, fill=sh_col, stroke_width=sw_txt, stroke_fill=sh_col)
    dr.text((tx, ty), up, font=font, fill=fg_rgb, stroke_width=sw_txt, stroke_fill=fg_rgb)
    # strictly baseline SOF0 JPEG
    im.save(path, format="JPEG", quality=90, optimize=True, progressive=False, subsampling=0)
    return key


def _classify_building(bld, pid):
    name_raw = str(bld.get("name") or "").strip()
    name = name_raw.lower()
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 8.0)
    cx = float(bld.get("cx") or 0.0)
    cz = float(bld.get("cz") or 0.0)
    btype = str(bld.get("building_type") or "").lower()
    rid = str(bld.get("id") or "")
    st = {
        "wall": "IndCladLight",
        "roof": "flat",
        "roof_mat": "IndRoofMetalLight",
        "accent": "IndAccentBlue",
        "accent2": "IndAccentRed",
        "sign": None,
        "sign_bg": (20, 60, 140),
        "sign_fg": (245, 245, 240),
        "cladding": True,
        "is_post": False,
        "is_hoeffner": False,
        "is_linde": False,
        "tier": 0,
    }
    hnum = sum(ord(c) for c in rid) % 3
    # default light industrial / commercial palette
    if area >= 350.0:
        st["wall"] = ("IndCladLight", "IndCladWhite", "IndCladCool")[hnum]
        st["roof_mat"] = "IndRoofMetalLight" if hnum != 2 else "roof_metal_de"
        st["accent"] = ("IndAccentBlue", "IndAccentRed", "IndAccentGreen", "IndAccentOrange")[sum(ord(c) for c in rid) % 4]
    else:
        st["cladding"] = False
        st["wall"] = ("plaster_grey_de", "plaster_cream_de", "plaster_warm_de", "brick_sand_de")[hnum]
        st["roof_mat"] = "roof_slate_de"
        st["accent"] = "IndAccentBlue"

    # pitched roof for small low buildings
    rshape = str(bld.get("roof_shape") or "").lower()
    if area < 220.0 and h <= 9.0 and ("gable" in rshape or "hip" in rshape or (hnum == 1 and btype not in ("industrial", "warehouse", "commercial", "retail"))):
        st["roof"] = "gable" if hnum != 2 else "hip"
        st["roof_mat"] = "roof_clay_de" if hnum == 0 else "roof_slate_de"
    else:
        st["roof"] = "flat"

    # Facility identity overrides
    if "post" in name or "brief" in name:
        st["is_post"] = True
        st["wall"] = "IndCladWhite" if hnum != 1 else "IndCladLight"
        st["accent"] = "IndAccentYellow"
        st["accent2"] = "IndAccentBlue"
        st["sign"] = "DEUTSCHE POST"
        st["sign_bg"] = (226, 178, 16)
        st["sign_fg"] = (18, 18, 18)
        st["tier"] = 3
    elif "hoe" in name or "höff" in name:
        st["is_hoeffner"] = True
        st["wall"] = "IndCladWhite"
        st["accent"] = "IndAccentRed"
        st["accent2"] = "IndAccentOrange"
        st["sign"] = "HÖFFNER"
        st["sign_bg"] = (166, 22, 20)
        st["sign_fg"] = (248, 246, 240)
        st["tier"] = 3
    elif "linde" in name:
        st["is_linde"] = True
        st["wall"] = "IndCladWhite"
        st["accent"] = "IndAccentBlue"
        st["accent2"] = "IndCladCool"
        st["sign"] = "LINDE KÜHLHAUS"
        st["sign_bg"] = (18, 52, 132)
        st["sign_fg"] = (245, 246, 248)
        st["tier"] = 3
    else:
        # unnamed halls near the major facilities inherit their logistics accent identity
        if area >= 350.0 or "post" in rid.lower():
            d_post = math.hypot(cx - 7580.0, cz + 2590.0)
            d_linde = math.hypot(cx - 7085.0, cz + 2725.0)
            if d_post < 165.0 and area >= 450.0 and cz > -2950.0:
                st["is_post"] = True
                st["wall"] = "IndCladWhite" if hnum != 2 else "IndCladLight"
                st["accent"] = "IndAccentYellow"
                st["accent2"] = "IndAccentBlue"
                st["sign"] = "DEUTSCHE POST"
                st["sign_bg"] = (226, 178, 16)
                st["sign_fg"] = (18, 18, 18)
                st["tier"] = max(st["tier"], 2)
            elif d_linde < 195.0 and area >= 280.0 and cz > -2950.0:
                st["is_linde"] = True
                st["wall"] = "IndCladWhite" if hnum != 2 else "IndCladCool"
                st["accent"] = "IndAccentBlue"
                st["accent2"] = "IndCladCool"
                if area >= 550.0 or ("linde" in name) or (d_linde < 135.0 and area >= 1200.0):
                    st["sign"] = "LINDE KÜHLHAUS"
                    st["sign_bg"] = (18, 52, 132)
                    st["sign_fg"] = (245, 246, 248)
                st["tier"] = max(st["tier"], 2)

    # named corporate signage
    if name_raw and not st["sign"]:
        sig = _ascii_upper(name_raw, 22)
        st["sign"] = sig
        low = name.lower()
        if "wuerth" in low or "würth" in low:
            st["sign_bg"], st["sign_fg"] = (176, 22, 24), (246, 246, 242)
        elif "bergmann" in low:
            st["sign_bg"], st["sign_fg"] = (16, 62, 138), (246, 246, 242)
        elif "alliance" in low or "gehe" in low:
            st["sign_bg"], st["sign_fg"] = (16, 78, 152), (246, 246, 242)
        elif "gartencenter" in low or "bauhaus" in low:
            st["sign_bg"], st["sign_fg"] = (26, 92, 44), (246, 246, 240)
        elif "wellpappe" in low:
            st["sign_bg"], st["sign_fg"] = (118, 62, 26), (246, 242, 234)
        elif "formel" in low:
            st["sign_bg"], st["sign_fg"] = (24, 32, 48), (230, 56, 32)
        elif "hegro" in low:
            st["sign_bg"], st["sign_fg"] = (24, 32, 42), (244, 196, 32)
        elif "kaut" in low:
            st["sign_bg"], st["sign_fg"] = (22, 34, 72), (244, 244, 240)
        elif "hexagon" in low or "purus" in low:
            st["sign_bg"], st["sign_fg"] = (10, 74, 86), (244, 246, 246)
        elif "doeka" in low or "döka" in low:
            st["sign_bg"], st["sign_fg"] = (188, 26, 22), (248, 248, 244)
        elif "gid" in low:
            st["sign_bg"], st["sign_fg"] = (30, 38, 48), (242, 244, 246)
        elif "biond" in low:
            st["sign_bg"], st["sign_fg"] = (36, 106, 60), (246, 246, 240)
        else:
            st["sign_bg"], st["sign_fg"] = (24, 58, 118), (246, 246, 242)
        st["tier"] = max(st["tier"], 1)
    # Special hero flags by LoD2 id / height
    if rid == "Building_DEHE06180000tRCY":
        st["wall"] = "IndCladWhite"
        st["cladding"] = True
        st["roof_mat"] = "IndRoofMetalLight"
        st["accent"] = "IndAccentBlue"
        st["accent2"] = "IndAccentRed"
        st["tier"] = 3
        st["sign"] = "BUEROZENTRUM OTTO-HAHN"
        st["sign_bg"] = (18, 52, 124)
        st["sign_fg"] = (246, 247, 250)
        st["office"] = True
    if rid == "Building_DEHE06180000tRF4":
        st["wall"] = "IndCladWhite"
        st["accent"] = "IndAccentRed"
        st["accent2"] = "IndAccentOrange"
        st["sign"] = "HÖFFNER LOGISTIK"
        st["sign_bg"] = (166, 22, 20)
        st["sign_fg"] = (248, 246, 240)
        st["tier"] = 3
    if rid == "Building_DEHE06180000tRZp":
        st["wall"] = "IndCladWhite"
        st["accent"] = "IndAccentBlue"
        st["accent2"] = "IndAccentYellow"
        st["tier"] = 3
        st["office"] = True
        st["sign"] = "DEUTSCHE POST"
        st["sign_bg"] = (226, 178, 16)
        st["sign_fg"] = (18, 18, 18)
    if rid == "Building_DEHE06180000tRzo":
        st["wall"] = "IndCladWhite"
        st["accent"] = "IndAccentYellow"
        st["accent2"] = "IndAccentBlue"
        st["sign"] = "DEUTSCHE POST"
        st["sign_bg"] = (226, 178, 16)
        st["sign_fg"] = (18, 18, 18)
        st["tier"] = 3
    if btype in ("office", "commercial", "retail") and area >= 200.0:
        st.setdefault("office", True)
    if area < 350.0 and not st.get("office"):
        st["cladding"] = False
        if st["wall"].startswith("Ind"):
            st["wall"] = ("plaster_grey_de", "plaster_cream_de", "plaster_warm_de", "brick_sand_de")[hnum]
    return st


# ----------------------------------------------------------------------------
# Building shell + detailed facades
# ----------------------------------------------------------------------------
def _sample_poly_ground(sc, poly):
    ys = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        for t in (0.0, 0.5):
            px = float(a[0]) + (float(b[0]) - float(a[0])) * t
            pz = float(a[1]) + (float(b[1]) - float(a[1])) * t
            try:
                ys.append(float(sc.fsb.hgt_at(px, pz)))
            except Exception:
                ys.append(float(sc.anchor_y))
    c = _poly_centroid(poly)
    try:
        ys.append(float(sc.fsb.hgt_at(c[0], c[1])))
    except Exception:
        ys.append(float(sc.anchor_y))
    return min(ys), max(ys)


def _handle_gmin(sc, poly):
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    gmin = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=1.0))
    for i in range(len(poly)):
        a = poly[i]
        b = poly[(i + 1) % len(poly)]
        for px, pz in ((a[0], a[1]), (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))):
            gy = float(footprint_min_ground_y(sc.fsb, float(px), float(pz), footprint_r=0.8))
            if gy < gmin:
                gmin = gy
    return gmin


def _create_building(sc, poly, bld, idx, pid, bname):
    st = _classify_building(bld, pid)
    if bname.startswith("b_se_"):
        st["_trim_se"] = True
    h_total = max(3.0, float(bld.get("height_m") or 8.0))
    gmin, gmax = _sample_poly_ground(sc, poly)
    # match BuildingHandle's gmin calculation for eave target
    hgmin = _handle_gmin(sc, poly)
    plinth_h = 0.65
    roof = st["roof"]
    roof_allow = 0.55 if roof == "flat" else (2.4 if roof in ("gable", "hip") else 0.55)
    target_eave = gmax + h_total - roof_allow
    wall_avail = max(2.8, target_eave - (hgmin + plinth_h))
    floors = max(1, min(12, int(round(wall_avail / 3.25))))
    floor_h = wall_avail / floors
    if floor_h > 4.1:
        floors = int(math.ceil(wall_avail / 4.0))
        floor_h = wall_avail / floors
    elif floor_h < 2.75 and floors > 1:
        floors = max(1, int(math.floor(wall_avail / 2.85)))
        floor_h = wall_avail / floors
    floor_h = max(2.75, min(4.2, floor_h))
    bh = sc.add_building(
        poly, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=st["roof_mat"], wall_mat=st["wall"], plinth_h=plinth_h,
        mask=False, collider=False, name=bname,
    )
    height_tot = plinth_h + floors * floor_h + float(getattr(bh, "roof_h", 0.55))
    _safe_collider(sc, bname, poly, bh.ground_y_min, height_tot)
    return bh, st, gmin, gmax


def _select_faces(bh, max_faces=8):
    n = bh.n_edges
    edges = []
    for i in range(n):
        fr = bh.faces[str(i)]
        edges.append((i, fr))
    edges_sorted = sorted(edges, key=lambda t: -float(t[1]["L"]))
    chosen = []
    seen = set()

    def add(t):
        if t[0] not in seen:
            seen.add(t[0])
            chosen.append(t)

    # ensure at least the longest face in each cardinal direction
    for card in (("N", "S", "E", "W") if n == 4 else ()):
        frc = bh.face_aliases.get(card)
        if frc is not None:
            for t in edges_sorted:
                if id(t[1]) == id(frc):
                    add(t)
                    break
    for t in edges_sorted:
        if len(chosen) >= max_faces:
            break
        if float(t[1]["L"]) < 2.2:
            continue
        add(t)
    chosen.sort(key=lambda t: -float(t[1]["L"]))
    return chosen, edges_sorted


def _face_max_ground(sc, fr, gmin):
    p0x, p0z = fr["p0"]
    L = float(fr["L"])
    ux, uz, nx, nz = float(fr["ux"]), float(fr["uz"]), float(fr["nx"]), float(fr["nz"])
    ys = []
    for t in (0.0, 0.35, 0.7, 1.0):
        for d in (0.0, 1.1):
            px = p0x + ux * L * t + nx * d
            pz = p0z + uz * L * t + nz * d
            try:
                ys.append(float(sc.fsb.hgt_at(px, pz)))
            except Exception:
                pass
    return max([gmin] + ys)


def _window_band(sc, fr, u0, u1, y0, y1, n_bays, frame_mat="IndTrimDark", glass_mat="THA7WindowAtlasDE", bud=None, sill_mat="IndTrimLight", deep=True):
    """Deep 3D recessed curtain-wall / window band: glass set back behind a projecting
    surround frame with shadowed reveal returns (jamb/lintel/sill), full segmented glass,
    mullions and outer wrap faces."""
    if bud is not None and bud[0] <= 0:
        return 0
    if u1 - u0 < 1.6 or y1 - y0 < 0.60:
        return 0
    v0 = len(sc.mesh.verts)
    proj = 0.24 if deep else 0.15
    d_glass = 0.042
    fw_side = 0.115
    fw_top = 0.125
    fw_bot = 0.145
    fw = fw_side
    ux, uz = float(fr["ux"]), float(fr["uz"])
    nx, nz = float(fr["nx"]), float(fr["nz"])
    # Full segmented glass band across the entire opening (fixed missing panes)
    segs = max(1, int(math.ceil((u1 - u0) / 4.8)))
    for s in range(segs):
        ua = u0 + (u1 - u0) * s / segs
        ub = u0 + (u1 - u0) * (s + 1) / segs
        _emit_face_front(sc, fr, ua, ub, y0, y1, d_glass, glass_mat, uv_scale=0.45)
    # Outer frame front faces at d=proj
    _emit_face_front(sc, fr, u0 - fw_side, u1 + fw_side, y1, y1 + fw_top, proj, frame_mat, uv_scale=0.5)
    _emit_face_front(sc, fr, u0 - fw_side, u1 + fw_side, y0 - fw_bot, y0, proj, sill_mat, uv_scale=0.5)
    _emit_face_front(sc, fr, u0 - fw_side, u0, y0, y1, proj, frame_mat, uv_scale=0.5)
    _emit_face_front(sc, fr, u1, u1 + fw_side, y0, y1, proj, frame_mat, uv_scale=0.5)
    # Outer wrap faces (frame perimeter back to wall at d=0)
    _quad_world(sc, _face_pt(fr, u0 - fw_side, y1 + fw_top, 0.0), _face_pt(fr, u1 + fw_side, y1 + fw_top, 0.0),
                _face_pt(fr, u1 + fw_side, y1 + fw_top, proj), _face_pt(fr, u0 - fw_side, y1 + fw_top, proj),
                frame_mat, outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
    _quad_world(sc, _face_pt(fr, u0 - fw_side, y0 - fw_bot, 0.0), _face_pt(fr, u1 + fw_side, y0 - fw_bot, 0.0),
                _face_pt(fr, u1 + fw_side, y0 - fw_bot, proj), _face_pt(fr, u0 - fw_side, y0 - fw_bot, proj),
                sill_mat, outward_w=(0, -1, 0), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u0 - fw_side, y0 - fw_bot, 0.0), _face_pt(fr, u0 - fw_side, y1 + fw_top, 0.0),
                _face_pt(fr, u0 - fw_side, y1 + fw_top, proj), _face_pt(fr, u0 - fw_side, y0 - fw_bot, proj),
                frame_mat, outward_w=(-ux, 0, -uz), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u1 + fw_side, y0 - fw_bot, 0.0), _face_pt(fr, u1 + fw_side, y1 + fw_top, 0.0),
                _face_pt(fr, u1 + fw_side, y1 + fw_top, proj), _face_pt(fr, u1 + fw_side, y0 - fw_bot, proj),
                frame_mat, outward_w=(ux, 0, uz), uv_scale=0.5)
    # Reveal returns (from glass plane to projecting frame inner edge)
    _quad_world(sc, _face_pt(fr, u0, y1, d_glass), _face_pt(fr, u1, y1, d_glass),
                _face_pt(fr, u1, y1, proj), _face_pt(fr, u0, y1, proj),
                frame_mat, outward_w=(0, -1, 0), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u0, y0, d_glass), _face_pt(fr, u1, y0, d_glass),
                _face_pt(fr, u1, y0, proj), _face_pt(fr, u0, y0, proj),
                sill_mat, outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
    _quad_world(sc, _face_pt(fr, u0, y0, d_glass), _face_pt(fr, u0, y1, d_glass),
                _face_pt(fr, u0, y1, proj), _face_pt(fr, u0, y0, proj),
                frame_mat, outward_w=(ux, 0, uz), uv_scale=0.5)
    _quad_world(sc, _face_pt(fr, u1, y0, d_glass), _face_pt(fr, u1, y1, d_glass),
                _face_pt(fr, u1, y1, proj), _face_pt(fr, u1, y0, proj),
                frame_mat, outward_w=(-ux, 0, -uz), uv_scale=0.5)
    # Recessed vertical mullions with subtle side thickness
    n_bays = max(1, int(n_bays))
    bay_w = (u1 - u0) / n_bays
    d_mull = proj - 0.055
    for k in range(1, n_bays):
        uc = u0 + bay_w * k
        _emit_face_front(sc, fr, uc - 0.048, uc + 0.048, y0, y1, d_mull, frame_mat, uv_scale=0.5)
    # Horizontal transom for tall curtain-wall spans
    if (y1 - y0) > 1.85:
        ym = 0.5 * (y0 + y1)
        _emit_face_front(sc, fr, u0, u1, ym - 0.042, ym + 0.042, d_mull, frame_mat, uv_scale=0.5)
    added = len(sc.mesh.verts) - v0
    if bud is not None:
        bud[0] -= added
    return added


def _ground_band_for_face(sc, fr, y_bot_wall, y_top_wall, face_gy_max, height=1.45, bay_target=6.5):
    """Compute ground-floor window band with sill >= +0.90m above local highest ground."""
    L = float(fr["L"])
    margin = max(0.75, min(2.8, L * 0.08))
    u0, u1 = margin, L - margin
    if u1 - u0 < 3.0:
        return None
    y0 = max(y_bot_wall + 0.55, face_gy_max + 1.06)
    y1 = min(y0 + height, y_top_wall - 0.35)
    if y1 - y0 < 0.9:
        return None
    nb = max(1, min(9, int(round((u1 - u0) / bay_target))))
    return u0, u1, y0, y1, nb


def _detail_facade(sc, bh, bld, st, gmin, gmax, bud, is_large):
    if os.environ.get("KS084_DBG_FACES"):
        print(f"[DBGF2] start {bld.get('id')} n_edges={bh.n_edges} area={float(bld.get('area_m2') or 0):.0f} tier={st.get('tier')} cladding={st.get('cladding')} office={st.get('office')} wall={st.get('wall')} bud={bud[0]} eave={float(bh.eave_y):.1f}")
    n_edges = bh.n_edges
    area = float(bld.get("area_m2") or 0.0)
    tier = int(st.get("tier") or 0)
    max_faces = 10 if (area >= 1800.0 or tier >= 2) else (8 if area >= 350.0 else 6)
    faces_sel, faces_all = _select_faces(bh, max_faces=max_faces)
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    wall_h = max(2.2, yt - yb)
    acc = st["accent"]
    acc2 = st["accent2"]

    # 1) Bold accent stripes & color-block cladding panels on selected faces
    stripe_faces = faces_sel if len(faces_all) > 8 else faces_all
    for fi, (_, fr) in enumerate(stripe_faces):
        if bud[0] < 60:
            break
        L = float(fr["L"])
        if L < 3.2:
            continue
        u0, u1 = 0.35, L - 0.35
        if wall_h >= 7.5:
            yy = yt - 1.28
            _emit_face_quad_auto(sc, fr, u0, u1, yy, yy + 0.62, 0.02, 0.07, acc, uv_scale=0.5)
            if wall_h >= 9.0 and len(faces_sel) <= 8:
                _emit_face_quad_auto(sc, fr, u0, u1, yy - 0.32, yy - 0.14, 0.02, 0.065, acc2, uv_scale=0.5)
            # bold color-block entrance/corner cladding bands on large halls
            if area >= 650.0 and fi < 3 and L >= 12.0 and wall_h >= 7.0:
                # lower corner color-block band (left 28% of facade) + dark plinth stripe
                bw = min(11.5, L * 0.28)
                _emit_face_quad_auto(sc, fr, 0.35, 0.35 + bw, yb + 0.15, min(yt - 2.2, yb + 4.4), 0.02, 0.08, acc2, uv_scale=0.45)
                _emit_face_quad_auto(sc, fr, L - 0.35 - bw, L - 0.35, yb + 0.15, min(yt - 2.2, yb + 4.4), 0.02, 0.08, acc, uv_scale=0.45)
                # dark vertical panel-joint dividers across upper cladding (trimmed count in Cycle 7)
                n_div = min(3, max(1, int(L / 22.0)))
                for di in range(1, n_div):
                    ud = L * di / n_div
                    _emit_face_front(sc, fr, ud - 0.045, ud + 0.045, yb + 0.3, yt - 2.1, 0.065, "IndTrimDark", uv_scale=0.5)
                bud[0] -= 42
            bud[0] -= 48
        elif L >= 3.2:
            yy = yb + min(wall_h * 0.72, wall_h - 0.7)
            _emit_face_quad_auto(sc, fr, u0, u1, yy, yy + 0.42, 0.02, 0.065, acc, uv_scale=0.5)
            bud[0] -= 28

    # 2) Window bands
    office_mode = bool(st.get("office")) or (not st.get("cladding") and bh.floors >= 2)
    if office_mode:
        # horizontal office window bands on every floor on main faces
        nb_faces = min(len(faces_sel), 4 if bh.floors <= 4 else 6)
        for fi, (_, fr) in enumerate(faces_sel[:nb_faces]):
            if bud[0] < 120:
                break
            L = float(fr["L"])
            if L < 4.2:
                continue
            fgy = _face_max_ground(sc, fr, gmin)
            for fl in range(bh.floors):
                if bud[0] < 80:
                    break
                fbot = yb + fl * bh.floor_h
                y0 = max(fbot + 0.78, fgy + 1.06) if fl == 0 else fbot + 0.82
                y1 = min(fbot + bh.floor_h - 0.58, y0 + 1.55)
                if fl == bh.floors - 1:
                    y1 = min(y1, yt - 1.55)
                if y1 - y0 < 0.75:
                    continue
                margin = max(0.65, min(2.2, L * 0.055))
                u0, u1 = margin, L - margin
                if u1 - u0 < 2.6:
                    continue
                nb = max(2, min(10, int(round((u1 - u0) / 3.4))))
                _window_band(sc, fr, u0, u1, y0, y1, nb, frame_mat="IndTrimDark", bud=bud, sill_mat="IndTrimLight")
    else:
        # industrial halls: ground-floor office window band on street/camera faces + high clerestory ribbon
        n_street = min(len(faces_sel), 4 if tier >= 2 else (3 if area >= 700.0 else 2))
        for fi, (_, fr) in enumerate(faces_sel[:n_street]):
            if bud[0] < 120:
                break
            L = float(fr["L"])
            if L < 4.5:
                continue
            fgy = _face_max_ground(sc, fr, gmin)
            gb = _ground_band_for_face(sc, fr, yb, yt, fgy, height=1.45, bay_target=6.2)
            if gb is not None:
                u0, u1, y0, y1, nb = gb
                _window_band(sc, fr, u0, u1, y0, y1, nb, frame_mat="IndTrimDark", bud=bud, sill_mat="IndTrimLight")
            # high clerestory ribbon below the accent stripe
            if os.environ.get("KS084_DBG_FACES") and fi < 4:
                print(f"[DBGF3]   {bld.get('id')} face{fi} L={float(fr['L']):.1f} wall_h={wall_h:.1f} bud={bud[0]}")
            if wall_h >= 8.2 and L >= 8.0 and bud[0] > 140:
                y_hi1 = min(yt - 2.05, yt - 0.2)
                y_hi0 = y_hi1 - 0.85
                margin = max(1.2, min(4.0, L * 0.09))
                u0, u1 = margin, L - margin
                if y_hi1 - y_hi0 >= 0.6 and u1 - u0 >= 4.0:
                    nb = max(2, min(10, int(round((u1 - u0) / 4.6))))
                    _window_band(sc, fr, u0, u1, y_hi0, y_hi1, nb, frame_mat="IndTrimDark", bud=bud, sill_mat="IndTrimDark")
        # small buildings: single band on 2 main faces
        if area < 350.0:
            for _, fr in faces_sel[:2]:
                if bud[0] < 80:
                    break
                L = float(fr["L"])
                if L < 3.2:
                    continue
                fgy = _face_max_ground(sc, fr, gmin)
                gb = _ground_band_for_face(sc, fr, yb, yt, fgy, height=1.25, bay_target=3.6)
                if gb is not None:
                    u0, u1, y0, y1, nb = gb
                    _window_band(sc, fr, u0, u1, y0, y1, nb, frame_mat="IndTrimDark", bud=bud, sill_mat="IndTrimLight")


def _add_extra_dock_doors(sc, bh, edge_idx, n_doors=2, bud=None, door_us=None, accent="IndAccentYellow"):
    """Lightweight roll-up dock doors (panel + slat lines + dark frame) on a third hero side face
    where branded box trucks/vans are backed (e.g. Briefpostzentrum side docks, Hoeffner side dock)."""
    fr = bh.faces.get(str(edge_idx))
    if fr is None:
        return 0
    L = float(fr["L"])
    if L < 16.0:
        return 0
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    wall_h = max(2.5, yt - yb)
    dh = min(3.6, max(2.4, wall_h * 0.36))
    n_d = max(1, min(8, int(n_doors)))
    margin = max(2.8, min(6.5, L * 0.13))
    usable = max(3.0, L - 2.0 * margin)
    dw = min(3.15, max(2.65, usable / max(1, n_d) * 0.24))
    done = 0
    us_use = list(door_us) if door_us else [margin + usable * ((k + 0.5) / n_d) for k in range(n_d)]
    for k, uc in enumerate(us_use):
        gmin = float(sc.anchor_y)
        try:
            gmin = float(footprint_min_ground_y(sc.fsb, fr["p0"][0] + float(fr["ux"]) * uc, fr["p0"][1] + float(fr["uz"]) * uc, footprint_r=1.4))
        except Exception:
            pass
        dock_gy = gmin
        for t in (0.0, 0.5, 1.0):
            px = _face_pt(fr, uc - dw * 0.5 + dw * t, 0.0, 0.4)
            try:
                dock_gy = max(dock_gy, float(sc.fsb.hgt_at(px[0], px[2])))
            except Exception:
                pass
        y0 = dock_gy + 0.14
        y1 = y0 + dh
        if y1 > yt - 1.9:
            y1 = yt - 1.9
        if y1 - y0 < 1.8:
            continue
        _emit_face_quad_auto(sc, fr, uc - dw * 0.5, uc + dw * 0.5, y0, y1, 0.02, 0.065, "IndDockDark", uv_scale=0.5)
        for s_ in range(1, 4):
            ys = y0 + (y1 - y0) * s_ / 4.0
            _emit_face_front(sc, fr, uc - dw * 0.5 + 0.08, uc + dw * 0.5 - 0.08, ys - 0.035, ys + 0.035, 0.085, "IndTrimDark", uv_scale=0.5)
        _emit_face_front(sc, fr, uc - dw * 0.53, uc + dw * 0.53, y1, y1 + 0.22, 0.14, "IndTrimDark", uv_scale=0.5)
        _emit_face_front(sc, fr, uc - dw * 0.53, uc - dw * 0.5, y0, y1, 0.14, "IndTrimDark", uv_scale=0.5)
        _emit_face_front(sc, fr, uc + dw * 0.5, uc + dw * 0.53, y0, y1, 0.14, "IndTrimDark", uv_scale=0.5)
        # rubber dock bumpers either side (front face only)
        for sgn in (-1.0, 1.0):
            ub = uc + sgn * (dw * 0.5 + 0.22)
            _emit_face_front(sc, fr, ub - 0.14, ub + 0.14, y0 + 0.26, y0 + 0.74, 0.24, "IndTireBlack", uv_scale=1.0)
        # Cycle 7: cantilevered steel weather canopy projecting over side dock doors / articulated semis
        # Bottom raised to y1 + 1.45 m so it clears 3.78 m parcel semi roofs (top ~ y0+3.7) with margin.
        proj_c = 2.55
        y_can_c = y1 + 1.45
        # ensure any overhanging asphalt still clears 5.35 m
        max_rd_c = -1e9
        over_a = False
        for t_ in (0.0, 0.5, 1.0):
            for dd_ in (0.5, proj_c):
                px_ = _face_pt(fr, uc - dw * 0.62 + dw * 1.24 * t_, 0.0, dd_)
                if sc.is_asphalt(px_[0], px_[2]):
                    over_a = True
                    try:
                        max_rd_c = max(max_rd_c, float(sc.fsb.surface_y(px_[0], px_[2], mode="road")))
                    except Exception:
                        max_rd_c = max(max_rd_c, dock_gy + 4.8)
        if over_a:
            y_can_c = max(y_can_c, max_rd_c + 6.22)
        if y_can_c + 0.50 < yt - 0.45:
            u0c, u1c = uc - dw * 0.64, uc + dw * 0.64
            wc = u1c - u0c
            slab_t = 0.30
            y_top_c = y_can_c + slab_t
            _ux_f, _uz_f = float(fr["ux"]), float(fr["uz"])
            # top steel roof deck (light galv) + deep fascia band + dark top cap trim
            _quad_world(sc, _face_pt(fr, u0c, y_top_c, 0.02), _face_pt(fr, u1c, y_top_c, 0.02),
                        _face_pt(fr, u1c, y_top_c, proj_c), _face_pt(fr, u0c, y_top_c, proj_c),
                        "IndTrimLight", outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
            # ribbed corrugated steel underside: 4 longitudinal strips alternating dark/light decking
            n_rib = 4
            for s_r in range(n_rib):
                ur0 = u0c + wc * s_r / n_rib
                ur1 = u0c + wc * (s_r + 1) / n_rib
                d_e0 = (proj_c - 0.04) if (s_r % 2 == 0) else (proj_c - 0.16)
                mat_u = "IndTrimDark" if (s_r % 2 == 0) else "IndPortalSteel"
                _quad_world(sc, _face_pt(fr, ur0, y_can_c, 0.02), _face_pt(fr, ur1, y_can_c, 0.02),
                            _face_pt(fr, ur1, y_can_c, d_e0), _face_pt(fr, ur0, y_can_c, d_e0),
                            mat_u, outward_w=(0, -1, 0), uv_scale=0.5)
                if s_r > 0:
                    _emit_beam_3d(sc, _face_pt(fr, ur0, y_can_c - 0.05, 0.06), _face_pt(fr, ur0, y_can_c - 0.05, proj_c - 0.10), 0.05, 0.10, "IndTrimLight", uv_scale=0.8)
            # deep front fascia: accent band 0.30 m + dark top cap + light soffit lip
            _emit_face_quad_auto(sc, fr, u0c, u1c, y_can_c, y_can_c + slab_t, proj_c - 0.07, proj_c, accent, uv_scale=0.5)
            _emit_face_front(sc, fr, u0c, u1c, y_can_c + slab_t - 0.02, y_can_c + slab_t + 0.07, proj_c + 0.02, "IndTrimDark", uv_scale=0.5)
            _emit_face_front(sc, fr, u0c, u1c, y_can_c - 0.04, y_can_c + 0.03, proj_c + 0.03, "IndTrimLight", uv_scale=0.5)
            # closed accent end fascias returning to the wall
            for ue, sgn_e in ((u0c, -1.0), (u1c, 1.0)):
                _quad_world(sc, _face_pt(fr, ue, y_can_c, 0.02), _face_pt(fr, ue, y_can_c, proj_c),
                            _face_pt(fr, ue, y_top_c, proj_c), _face_pt(fr, ue, y_top_c, 0.02),
                            accent, outward_w=(_ux_f * sgn_e, 0.0, _uz_f * sgn_e), uv_scale=0.5)
            # heavy diagonal steel outrigger brackets + wall mounting plates
            for uu_r in (u0c + 0.22, u0c + wc * 0.36, u0c + wc * 0.64, u1c - 0.22):
                _emit_beam_3d(sc, _face_pt(fr, uu_r, y_can_c - 1.05, 0.04), _face_pt(fr, uu_r, y_can_c - 0.02, proj_c * 0.74), 0.08, 0.11, "GalvSteelDE", uv_scale=0.8)
                if uu_r in (u0c + 0.22, u1c - 0.22):
                    pw_ = _face_pt(fr, uu_r, y_can_c - 1.13, 0.03)
                    _emit_oriented_box_fast(sc, pw_[0], pw_[2], math.degrees(math.atan2(-_uz_f, _ux_f)), -0.20, 0.20, -0.04, 0.11, y_can_c - 1.32, y_can_c - 0.84, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
            # twin diagonal steel tension rods from canopy front corners back to wall brackets above
            for uu_r in (u0c + 0.16, u1c - 0.16):
                _emit_beam_3d(sc, _face_pt(fr, uu_r, y_top_c - 0.02, proj_c - 0.10), _face_pt(fr, uu_r, y_top_c + 1.05, 0.04), 0.065, 0.075, "GalvSteelDE", uv_scale=0.8)
            # Cycle 9: twin LED bay light strips under the canopy soffit (between ribs)
            for s_ld in (0.30, 0.72):
                _dl_a, _dl_b = u0c + wc * s_ld - wc * 0.11, u0c + wc * s_ld + wc * 0.11
                _ld0, _ld1 = proj_c * 0.42, proj_c * 0.86
                _quad_world(sc, _face_pt(fr, _dl_a, y_can_c - 0.03, _ld0), _face_pt(fr, _dl_b, y_can_c - 0.03, _ld0),
                            _face_pt(fr, _dl_b, y_can_c - 0.03, _ld1), _face_pt(fr, _dl_a, y_can_c - 0.03, _ld1),
                            "IndTrimDark", outward_w=(0, -1, 0), uv_scale=0.5)
                _quad_world(sc, _face_pt(fr, _dl_a + 0.08, y_can_c - 0.045, _ld0 + 0.08), _face_pt(fr, _dl_b - 0.08, y_can_c - 0.045, _ld0 + 0.08),
                            _face_pt(fr, _dl_b - 0.08, y_can_c - 0.045, _ld1 - 0.08), _face_pt(fr, _dl_a + 0.08, y_can_c - 0.045, _ld1 - 0.08),
                            "IndYardLight", outward_w=(0, -1, 0), uv_scale=0.9)
            # Cycle 9: bay number plate on the canopy fascia above each door
            try:
                _bnk2 = _bay_number_atlas(sc)
                _cell2 = (k + (1 if (edge_idx == 11) else 4)) % 8
                _emit_face_uv_rect(sc, fr, uc - 0.46, uc + 0.46, y_can_c + 0.03, y_can_c + 0.27, proj_c + 0.035, _bnk2, (_cell2 / 8.0, 0.0, (_cell2 + 1) / 8.0, 1.0))
            except Exception:
                pass
            # Cycle 9: octagonal convex safety mirror on wall beside the dock door
            _mwx, _mwz = _face_pt(fr, uc + dw * 0.72, y1 + 0.55, 0.14)[0], _face_pt(fr, uc + dw * 0.72, y1 + 0.55, 0.14)[2]
            _yaw_f = math.degrees(math.atan2(-_uz_f, _ux_f))
            _emit_oriented_box_fast(sc, _mwx, _mwz, _yaw_f, -0.30, 0.30, -0.04, 0.10, y1 + 0.24, y1 + 0.84, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
            _emit_oriented_disc(sc, _mwx, _mwz, _yaw_f, 0.0, 0.115, y1 + 0.54, 0.24, "IndSkylight", segs=8, face_sign=-1.0, uv_scale=None)
            _emit_beam_3d(sc, _face_pt(fr, uc + dw * 0.72, y1 + 0.24, 0.06), _face_pt(fr, uc + dw * 0.72, y1 - 0.10, 0.06), 0.07, 0.07, "GalvSteelDE", uv_scale=0.8)
        done += 1
    if bud is not None and done:
        bud[0] -= 26 * done
    return done


def _detail_docks(sc, bh, bld, st, gmin, bud):
    area = float(bld.get("area_m2") or 0.0)
    if area < 380.0 or bud[0] < 220:
        return
    tier = int(st.get("tier") or 0)
    faces_sel, _all = _select_faces(bh, max_faces=8)
    dock_faces = []
    for _, fr in faces_sel:
        L = float(fr["L"])
        if L >= 16.0:
            dock_faces.append(fr)
        if len(dock_faces) >= (2 if (area >= 2400.0 or tier >= 2) else 1):
            break
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    wall_h = max(2.5, yt - yb)
    dh = min(3.6, max(2.4, wall_h * 0.36))
    for fr in dock_faces:
        if bud[0] < 180:
            break
        L = float(fr["L"])
        fgy = _face_max_ground(sc, fr, gmin)
        n_d = max(1, min(8 if tier >= 2 else 5, int((L - 4.0) / 12.5)))
        margin = max(2.8, min(6.5, L * 0.13))
        usable = max(3.0, L - 2.0 * margin)
        dw = min(3.15, max(2.65, usable / max(1, n_d) * 0.24))
        for k in range(n_d):
            if bud[0] < 140:
                break
            uc = margin + usable * ((k + 0.5) / n_d)
            # Dock floor height above local ground (never buried/sunk)
            dock_gy = gmin
            for t in (0.0, 0.5, 1.0):
                px = _face_pt(fr, uc - dw * 0.5 + dw * t, 0.0, 0.4)
                try:
                    dock_gy = max(dock_gy, float(sc.fsb.hgt_at(px[0], px[2])))
                except Exception:
                    pass
            y0 = dock_gy + 0.14
            y1 = y0 + dh
            if y1 > yt - 1.9:
                y1 = yt - 1.9
            if y1 - y0 < 1.8:
                continue
            # roll-up door panel + slat lines + frame
            _emit_face_quad_auto(sc, fr, uc - dw * 0.5, uc + dw * 0.5, y0, y1, 0.02, 0.065, "IndDockDark", uv_scale=0.5)
            for s in range(1, 4):
                ys = y0 + (y1 - y0) * s / 4.0
                _emit_face_front(sc, fr, uc - dw * 0.5 + 0.08, uc + dw * 0.5 - 0.08, ys - 0.035, ys + 0.035, 0.085, "IndTrimDark", uv_scale=0.5)
            _emit_face_front(sc, fr, uc - dw * 0.53, uc + dw * 0.53, y1, y1 + 0.22, 0.14, "IndTrimDark", uv_scale=0.5)
            _emit_face_front(sc, fr, uc - dw * 0.53, uc - dw * 0.5, y0, y1, 0.14, "IndTrimDark", uv_scale=0.5)
            _emit_face_front(sc, fr, uc + dw * 0.5, uc + dw * 0.53, y0, y1, 0.14, "IndTrimDark", uv_scale=0.5)
            # yellow-black square bumper bollards either side of the dock (lightweight 2-box form)
            yaw_b = math.degrees(math.atan2(-float(fr["uz"]), float(fr["ux"])))
            for sgn in (-1.0, 1.0):
                pt = _face_pt(fr, uc + sgn * (dw * 0.5 + 0.42), 0.0, 0.42)
                bx, bz = pt[0], pt[2]
                if not sc.is_asphalt(bx, bz):
                    try:
                        bgy = float(sc.fsb.hgt_at(bx, bz))
                    except Exception:
                        bgy = dock_gy
                    _emit_oriented_box_fast(sc, bx, bz, yaw_b, -0.13, 0.13, -0.13, 0.13, bgy - 0.25, bgy + 0.95, "IndBollardYellow", uv_scale=1.0, skip_bottom=True)
                    _emit_oriented_box_fast(sc, bx, bz, yaw_b, -0.135, 0.135, -0.135, 0.135, bgy + 0.52, bgy + 0.70, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
                    bud[0] -= 24
            # black rubber dock bumpers (Prallelemente) front face + yellow hazard stripe
            for sgn in (-1.0, 1.0):
                ub = uc + sgn * (dw * 0.5 + 0.22)
                _emit_face_front(sc, fr, ub - 0.14, ub + 0.14, y0 + 0.26, y0 + 0.74, 0.24, "IndTireBlack", uv_scale=1.0)
                _emit_face_front(sc, fr, ub - 0.12, ub + 0.12, y0 + 0.42, y0 + 0.58, 0.265, "IndBollardYellow", uv_scale=1.0)
            bud[0] -= 12
            # Cycle 5: yellow dock wheel-chocks on clear off-asphalt apron in front of dock
            apron_ok = True
            for sx in (-dw * 0.42, 0.0, dw * 0.42):
                p_ap = _face_pt(fr, uc + sx, 0.0, 1.90)
                if sc.is_asphalt(p_ap[0], p_ap[2]):
                    apron_ok = False
                    break
            if apron_ok and bud[0] > 120 and (k % 2 == 0):
                yaw_ch = math.degrees(math.atan2(-float(fr["uz"]), float(fr["ux"])))
                for sgn in (-1.0, 1.0):
                    p_ck = _face_pt(fr, uc + sgn * (dw * 0.42), 0.0, 1.90)
                    ckx, ckz = p_ck[0], p_ck[2]
                    if sc.is_asphalt(ckx, ckz):
                        continue
                    try:
                        ckgy = float(sc.fsb.hgt_at(ckx, ckz))
                    except Exception:
                        ckgy = dock_gy
                    _emit_oriented_box_fast(sc, ckx, ckz, yaw_ch, -0.28, 0.28, -0.10, 0.10, ckgy - 0.06, ckgy + 0.16, "IndBollardYellow", uv_scale=1.0, skip_bottom=True)
                bud[0] -= 16
            # dock light above door (dark housing + bright LED lens)
            _emit_face_front(sc, fr, uc - 0.52, uc + 0.52, y1 + 0.26, y1 + 0.50, 0.16, "IndTrimDark", uv_scale=0.5)
            _emit_face_front(sc, fr, uc - 0.42, uc + 0.42, y1 + 0.32, y1 + 0.44, 0.19, "IndYardLight", uv_scale=0.5)
            # Cycle 9: yellow bay number plate (shared TOR 01..08 atlas) above the door
            try:
                _bnk = _bay_number_atlas(sc)
                _cell = (k + (0 if tier < 3 else 2)) % 8
                _emit_face_uv_rect(sc, fr, uc - 0.46, uc + 0.46, y1 + 0.66, y1 + 1.12, 0.14, _bnk, (_cell / 8.0, 0.0, (_cell + 1) / 8.0, 1.0))
            except Exception:
                pass
            # concrete/steel dock leveler ramp + yellow safety edge (off-asphalt apron only)
            if bud[0] > 120:
                if _add_dock_ramp(sc, fr, uc, dw=dw * 0.92, length=1.55, dock_y=y0 + 0.04):
                    bud[0] -= 42
            # Cycle 9: yard logistics props (pallet stack / roll-cage) on off-asphalt apron beside every other bay
            if bud[0] > 150 and (k % 2 == 1):
                for _pk_x, _pk_d in ((dw * 0.5 + 1.35, 2.35), (-dw * 0.5 - 1.35, 2.2)):
                    _pt = _face_pt(fr, uc + _pk_x, 0.0, _pk_d)
                    _pkx, _pkz = _pt[0], _pt[2]
                    if sc.is_asphalt(_pkx, _pkz):
                        continue
                    if any(_dist_to_poly(_pkx, _pkz, p) < 1.1 for p in gt_cache.get("bld_polys", ())):
                        continue
                    _oky = True
                    for _ox, _oz in ((0.75, 0.0), (-0.75, 0.0), (0.0, 0.75), (0.0, -0.75)):
                        if sc.is_asphalt(_pkx + _ox, _pkz + _oz):
                            _oky = False
                            break
                    if not _oky:
                        continue
                    _kindp = "pallets" if ((k + (1 if _pk_x > 0 else 0) + (1 if tier >= 3 else 0)) % 2 == 0) else "cage"
                    if _add_pallet_cage_prop(sc, _pkx, _pkz, yaw_b + (90.0 if _kindp == "cage" else 0.0), kind=_kindp):
                        bud[0] -= 18
                    break
            # cantilevered dock canopy (>= 5.35m above any asphalt it overhangs)
            proj = min(2.5, max(1.2, usable / max(1, n_d) * 0.26))
            y_can = y1 + 0.75
            # check asphalt under outer canopy strip
            over_asph = False
            max_road = -1e9
            for t in (0.0, 0.5, 1.0):
                for dd in (0.5, proj):
                    px = _face_pt(fr, uc - dw * 0.65 + dw * 1.3 * t, 0.0, dd)
                    if sc.is_asphalt(px[0], px[2]):
                        over_asph = True
                        try:
                            max_road = max(max_road, float(sc.fsb.surface_y(px[0], px[2], mode="road")))
                        except Exception:
                            max_road = max(max_road, dock_gy + 4.8)
            if over_asph:
                y_can = max(y_can, max_road + 5.35)
            if y_can + 0.35 < yt - 1.25:
                # top + bottom + front fascia + brackets
                _quad_world(sc, _face_pt(fr, uc - dw * 0.68, y_can + 0.18, 0.02), _face_pt(fr, uc + dw * 0.68, y_can + 0.18, 0.02),
                            _face_pt(fr, uc + dw * 0.68, y_can + 0.18, proj), _face_pt(fr, uc - dw * 0.68, y_can + 0.18, proj),
                            "IndTrimLight", outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
                _quad_world(sc, _face_pt(fr, uc - dw * 0.68, y_can, 0.02), _face_pt(fr, uc + dw * 0.68, y_can, 0.02),
                            _face_pt(fr, uc + dw * 0.68, y_can, proj), _face_pt(fr, uc - dw * 0.68, y_can, proj),
                            "IndTrimDark", outward_w=(0, -1, 0), uv_scale=0.5)
                _emit_face_quad_auto(sc, fr, uc - dw * 0.68, uc + dw * 0.68, y_can, y_can + 0.18, proj - 0.06, proj, st["accent"], uv_scale=0.5)
                for sgn_u in (-dw * 0.5, dw * 0.5):
                    _quad_world(sc, _face_pt(fr, uc + sgn_u - 0.07, y_can - 0.35, 0.03), _face_pt(fr, uc + sgn_u + 0.07, y_can - 0.35, 0.03),
                                _face_pt(fr, uc + sgn_u + 0.07, y_can - 0.35, proj * 0.80), _face_pt(fr, uc + sgn_u - 0.07, y_can - 0.35, proj * 0.80),
                                "IndTrimDark", outward_w=(0, -1, 0), uv_scale=0.5)
                # Cycle 9: linear LED bay light under canopy outer soffit
                if bud[0] > 90:
                    _dl0, _dl1 = uc - dw * 0.42, uc + dw * 0.42
                    _ld = min(proj * 0.72, proj - 0.12)
                    _emit_face_front(sc, fr, _dl0 - 0.05, _dl1 + 0.05, y_can - 0.075, y_can - 0.005, _ld + 0.05, "IndTrimDark", uv_scale=0.5) if False else None
                    _quad_world(sc, _face_pt(fr, _dl0, y_can - 0.035, 0.15), _face_pt(fr, _dl1, y_can - 0.035, 0.15),
                                _face_pt(fr, _dl1, y_can - 0.035, _ld), _face_pt(fr, _dl0, y_can - 0.035, _ld),
                                "IndYardLight", outward_w=(0, -1, 0), uv_scale=0.9)
                    _quad_world(sc, _face_pt(fr, _dl0 - 0.06, y_can - 0.02, 0.12), _face_pt(fr, _dl1 + 0.06, y_can - 0.02, 0.12),
                                _face_pt(fr, _dl1 + 0.06, y_can - 0.02, _ld + 0.06), _face_pt(fr, _dl0 - 0.06, y_can - 0.02, _ld + 0.06),
                                "IndTrimDark", outward_w=(0, -1, 0), uv_scale=0.5)
                    bud[0] -= 8
            bud[0] -= 210


def _detail_roof(sc, bh, bld, st, gmin, bud):
    if bh.roof != "flat" or bud[0] < 120:
        return
    area = float(bld.get("area_m2") or 0.0)
    if area < 45.0:
        return
    fp = bh.footprint
    poly = [(float(p[0]), float(p[1])) for p in fp]
    n = len(poly)
    eave = float(bh.eave_y)
    deck_y = eave + 0.16
    inset = 0.29
    # inner polygon matching BuildingHandle roof deck
    inner_pts_w = []
    for i in range(n):
        fr = bh.faces[str(i)]
        frp = bh.faces[str((i - 1) % n)]
        px, pz = fr["p0"]
        ix_ = -float(fr["nx"]) * inset - float(frp["nx"]) * inset
        iz_ = -float(fr["nz"]) * inset - float(frp["nz"]) * inset
        inner_pts_w.append((px + ix_, pz + iz_))
    inner_local = [sc.to_local(wx, deck_y + 0.026, wz) for wx, wz in inner_pts_w]
    # roof deck metal overlay fan
    c_w = _poly_centroid(inner_pts_w)
    c_l = sc.to_local(c_w[0], deck_y + 0.026, c_w[1])
    roof_mat = st.get("roof_mat") or "IndRoofMetalLight"
    if roof_mat == "roof_metal_de":
        roof_mat = "IndRoofMetalLight"
    uv_m = float(sc.mesh.uv_meters)
    # ensure triangle winding up (+z local): inner polygon local order should be CCW
    def _tri_up(a, b, c):
        cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return cr >= 0.0
    c_idx = sc.mesh.add_vert(*c_l)
    ed_idx = [sc.mesh.add_vert(*p) for p in inner_local]
    for i in range(n):
        j = (i + 1) % n
        pa, pb = inner_local[i], inner_local[j]
        if _tri_up(c_l, pa, pb):
            idxs = (c_idx, ed_idx[i], ed_idx[j])
            uvs = [(c_l[0] / uv_m, c_l[1] / uv_m), (pa[0] / uv_m, pa[1] / uv_m), (pb[0] / uv_m, pb[1] / uv_m)]
        else:
            idxs = (c_idx, ed_idx[j], ed_idx[i])
            uvs = [(c_l[0] / uv_m, c_l[1] / uv_m), (pb[0] / uv_m, pb[1] / uv_m), (pa[0] / uv_m, pa[1] / uv_m)]
        sc.mesh.add_face(idxs, roof_mat, uvs=uvs, smooth=False)
    bud[0] -= 12 * n

    # rooftop equipment placement
    placed = []
    xs = [p[0] for p in inner_pts_w]
    zs = [p[1] for p in inner_pts_w]
    bx0, bx1, bz0, bz1 = min(xs), max(xs), min(zs), max(zs)
    cx0, cz0 = c_w
    main_fr = bh.faces["0"]
    ux, uz = float(main_fr["ux"]), float(main_fr["uz"])
    nx, nz = float(main_fr["nx"]), float(main_fr["nz"])

    def safe_spot(px, pz, margin=1.7):
        if not _poly_contains(px, pz, inner_pts_w):
            return False
        for k in range(n):
            a = inner_pts_w[k]
            b = inner_pts_w[(k + 1) % n]
            if _dist_point_seg(px, pz, a[0], a[1], b[0], b[1]) < margin:
                return False
        for qx, qz, qr in placed:
            if math.hypot(px - qx, pz - qz) < qr:
                return False
        return True

    def find_spot(margin=1.8, want_dir=None):
        for ring in range(1, 8):
            for a_i in range(12):
                ang = a_i * math.tau / 12.0
                rad = ring * 4.6
                px = cx0 + math.cos(ang) * rad
                pz = cz0 + math.sin(ang) * rad
                if safe_spot(px, pz, margin):
                    return px, pz
        # fallback grid scan
        gx = bx0 + 2.2
        while gx <= bx1 - 2.2:
            gz = bz0 + 2.2
            while gz <= bz1 - 2.2:
                if safe_spot(gx, gz, margin):
                    return gx, gz
                gz += 4.4
            gx += 4.4
        return None

    # HVAC units
    n_hvac = 1 + min(4, int(area / 1400.0)) if area >= 300 else 0
    if st.get("is_linde") or st.get("is_post"):
        n_hvac += 2
    for k in range(n_hvac):
        if bud[0] < 80:
            break
        sp = find_spot(margin=1.9)
        if sp is None:
            break
        hx, hz = sp
        placed.append((hx, hz, 3.2))
        sx, sy, sz = 2.0, 1.45, 1.10
        _emit_box_world_fast(sc, hx - sx, hx + sx, deck_y - 0.05, deck_y + sz, hz - sy, hz + sy, "IndHVACLight", uv_scale=1.5)
        # fan housing top
        _emit_box_world_fast(sc, hx - sx * 0.62, hx + sx * 0.62, deck_y + sz, deck_y + sz + 0.24, hz - sy * 0.62, hz + sy * 0.62, "IndTrimDark", uv_scale=1.0)
        bud[0] -= 28
    # Skylight strips oriented along main face axis
    n_sky = (2 + min(4, int(area / 2600.0))) if area >= 700 else (1 if area >= 240 else 0)
    if st.get("_trim_se"):
        n_sky = max(0, n_sky - 1) if area < 1400 else n_sky
    for k in range(n_sky):
        if bud[0] < 60:
            break
        sp = find_spot(margin=2.4)
        if sp is None:
            break
        hx, hz = sp
        placed.append((hx, hz, 5.0))
        half_len = min(5.0, max(1.4, min(bx1 - bx0, bz1 - bz0) * 0.14))
        half_w = 0.75
        # orient along main face u direction
        ax0 = hx - ux * half_len - nx * half_w
        az0 = hz - uz * half_len - nz * half_w
        ax1 = hx + ux * half_len - nx * half_w
        az1 = hz + uz * half_len - nz * half_w
        ax2 = hx + ux * half_len + nx * half_w
        az2 = hz + uz * half_len + nz * half_w
        ax3 = hx - ux * half_len + nx * half_w
        az3 = hz - uz * half_len + nz * half_w
        # check corners inside deck
        ok = all(_poly_contains(qx, qz, inner_pts_w) and all(_dist_point_seg(qx, qz, inner_pts_w[i][0], inner_pts_w[i][1], inner_pts_w[(i + 1) % n][0], inner_pts_w[(i + 1) % n][1]) > 0.6 for i in range(n)) for qx, qz in ((ax0, az0), (ax1, az1), (ax2, az2), (ax3, az3)))
        if not ok:
            half_len *= 0.55
            ax0 = hx - ux * half_len - nx * half_w; az0 = hz - uz * half_len - nz * half_w
            ax1 = hx + ux * half_len - nx * half_w; az1 = hz + uz * half_len - nz * half_w
            ax2 = hx + ux * half_len + nx * half_w; az2 = hz + uz * half_len + nz * half_w
            ax3 = hx - ux * half_len + nx * half_w; az3 = hz - uz * half_len + nz * half_w
        # curb + glass strip
        _quad_world(sc, (ax0, deck_y + 0.02, az0), (ax1, deck_y + 0.02, az1), (ax1, deck_y + 0.32, az1), (ax0, deck_y + 0.32, az0),
                    "IndSkylight", outward_w=(nx, 0.3, nz), uv_scale=0.5)
        _quad_world(sc, (ax1, deck_y + 0.30, az1), (ax2, deck_y + 0.30, az2), (ax3, deck_y + 0.30, az3), (ax0, deck_y + 0.30, az0),
                    "IndSkylight", outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
        _quad_world(sc, (ax2, deck_y + 0.02, az2), (ax3, deck_y + 0.02, az3), (ax3, deck_y + 0.32, az3), (ax2, deck_y + 0.32, az2),
                    "IndSkylight", outward_w=(-nx, 0.3, -nz), uv_scale=0.5)
        bud[0] -= 24
    # Roof access stair penthouse
    if area >= 1600.0 and bud[0] > 160:
        sp = find_spot(margin=3.2)
        if sp is not None:
            hx, hz = sp
            placed.append((hx, hz, 5.0))
            sx, sy, sz = 2.6, 2.0, 2.55
            _emit_box_world_fast(sc, hx - sx, hx + sx, deck_y - 0.05, deck_y + sz, hz - sy, hz + sy, "IndCladLight", uv_scale=0.5)
            # dark door + cap
            _emit_box_world_fast(sc, hx - sx - 0.1, hx + sx + 0.1, deck_y + sz, deck_y + sz + 0.22, hz - sy - 0.1, hz + sy + 0.1, "IndTrimDark", uv_scale=1.0)
            bud[0] -= 30
    # Downspouts on 2-3 building corners
    if bud[0] > 50 and area >= 260.0:
        for i in range(min(3, n)):
            if bud[0] < 30:
                break
            fr = bh.faces[str(i)]
            if float(fr["L"]) < 7.0:
                continue
            frp = bh.faces[str((i - 1) % n)]
            px, pz = fr["p0"]
            ox = (float(fr["nx"]) + float(frp["nx"])) * 0.12
            oz = (float(fr["nz"]) + float(frp["nz"])) * 0.12
            wx, wz = px + ox, pz + oz
            if sc.is_asphalt(wx, wz):
                continue
            _cyl_world(sc, wx, wz, gmin - 0.25, eave + 0.25, 0.085, "GalvSteelDE", segs=6, cap_top=True)
            bud[0] -= 24


def _add_sign(sc, bh, bld, st, bud):
    text = st.get("sign")
    if not text or bud[0] < 160:
        return
    area = float(bld.get("area_m2") or 0.0)
    if area < 30.0:
        return
    # choose main facade facing nearest camera/road or longest
    faces_sel, _all = _select_faces(bh, max_faces=8)
    if not faces_sel:
        return
    tier = int(st.get("tier") or 0)
    try:
        key = _brand_sign_tex(sc, text, bg_rgb=st["sign_bg"], fg_rgb=st["sign_fg"])
    except Exception:
        return
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    wall_h = max(2.6, yt - yb)
    # Corporate/entrance signs enlarged for Cycle 5 (bigger high-contrast fascias for 80-120 m legibility)
    n_sign_faces = 2 if (((tier >= 3 and area >= 400.0) or (tier >= 2 and area >= 900.0)) and len(faces_sel) >= 2) else 1
    for fi in range(n_sign_faces):
        if bud[0] < 140:
            break
        fr = faces_sel[fi][1]
        L = float(fr["L"])
        if L < 6.0:
            continue
        if tier >= 3:
            sw = min(20.0, max(7.2, min(L * 0.64, wall_h * 3.35)))
            sh = min(3.30, max(1.55, sw / 4.9))
            proj = 0.40
        elif tier == 2:
            sw = min(15.0, max(5.2, min(L * 0.54, wall_h * 2.85)))
            sh = min(2.85, max(1.25, sw / 4.9))
            proj = 0.33
        else:
            sw = min(11.2, max(3.8, min(L * 0.45, wall_h * 2.5)))
            sh = min(2.05, max(1.00, sw / 4.9))
            proj = 0.27
        sh = min(sh, max(1.2, wall_h * 0.40))
        sw = min(sw, L - 1.2)
        if sw < 2.6:
            continue
        uc = L * 0.5
        # Mount high on the facade below roof edge when wall is tall enough, else fit cleanly
        sy = yt - sh - 0.58
        if sy < yb + 0.75:
            sy = yb + 0.75
        sy = min(sy, yt - sh - 0.10)
        if sy + sh > yt - 0.05:
            sy = yt - sh - 0.08
        if sy < yb + 0.40:
            continue
        u0, u1 = uc - sw * 0.5, uc + sw * 0.5
        # dark backing box (deep 3D sign cabinet) + light rim accent top/bottom
        _emit_face_quad_auto(sc, fr, u0 - 0.24, u1 + 0.24, sy - 0.17, sy + sh + 0.17, 0.03, proj - 0.02, "IndSignDark", uv_scale=0.5)
        # textured sign face
        _emit_face_uv(sc, fr, u0, u1, sy, sy + sh, proj, key)
        bud[0] -= 64


def _roof_sign_tex(sc, text, bg_rgb, fg_rgb):
    """Cycle 7: 640x112 (5.71:1) baseline SOF0 rooftop board with crisp vector brand emblem
    (Deutsche Posthorn roundel, Höffner layered diamond/crown block, Linde corporate mark)
    and UN-SQUISHED proportional bold typography (automatic 2-line split for long names)."""
    rep = {"ä": "AE", "ö": "OE", "ü": "UE", "Ä": "AE", "Ö": "OE", "Ü": "UE", "ß": "SS"}
    out = []
    for ch in str(text):
        if ch in rep:
            out.append(rep[ch])
        elif 32 <= ord(ch) < 127:
            out.append(ch.upper())
        else:
            out.append(" ")
    up = " ".join("".join(out).split())[:24]
    key = "ShopSign_K084_R" + hashlib.md5(f"v7b|{up}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:7]
    path = os.path.join(sc.mat_bank.cache_dir, f"mk_{key}.jpg")
    sc.mat_bank._proc_files[key] = path
    if os.path.exists(path):
        return key
    W, H = 640, 112
    lum = 0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2]
    frame_col = (12, 12, 14) if lum > 140 else (248, 248, 244)
    im = _pil_image.new("RGB", (W, H), bg_rgb)
    dr = _pil_draw.Draw(im)
    top_col = tuple(min(255, int(c * 1.08 + 8)) for c in bg_rgb)
    bot_col = tuple(max(0, int(c * 0.80)) for c in bg_rgb)
    dr.rectangle([0, 0, W, 8], fill=top_col)
    dr.rectangle([0, H - 11, W, H], fill=bot_col)
    dr.rectangle([0, 0, W - 1, H - 1], outline=frame_col, width=4)
    dr.rectangle([6, 6, W - 7, H - 7], outline=bg_rgb, width=2)
    # Vector brand emblem badge on the left third
    bx, by = 58, H // 2
    x_text0 = 112
    if "POST" in up or "BRIEF" in up:
        rr = 40
        dr.ellipse([bx - rr - 4, by - rr - 4, bx + rr + 4, by + rr + 4], fill=(248, 248, 244))
        dr.ellipse([bx - rr, by - rr, bx + rr, by + rr], fill=(18, 16, 14))
        dr.ellipse([bx - rr + 5, by - rr + 5, bx + rr - 5, by + rr - 5], outline=(246, 194, 12), width=3)
        hc = (248, 196, 14)
        dr.arc([bx - 24, by - 19, bx + 14, by + 17], start=15, end=315, fill=hc, width=7)
        dr.arc([bx - 13, by - 9, bx + 21, by + 22], start=80, end=370, fill=hc, width=5)
        dr.arc([bx - 29, by - 9, bx - 6, by + 16], start=110, end=320, fill=hc, width=4)
        dr.line([(bx + 10, by - 6), (bx + 25, by - 20)], fill=hc, width=8)
        dr.line([(bx - 9, by + 8), (bx - 9, by + 24)], fill=hc, width=6)
    elif "HOEFFNER" in up:
        rr = 38
        dr.polygon([(bx, by - rr), (bx + rr, by), (bx, by + rr), (bx - rr, by)], fill=(250, 248, 242))
        dr.polygon([(bx, by - rr + 8), (bx + rr - 8, by), (bx, by + rr - 8), (bx - rr + 8, by)], fill=(186, 20, 18))
        dr.polygon([(bx, by - rr + 17), (bx + rr - 17, by), (bx, by + rr - 17), (bx - rr + 17, by)], fill=(250, 248, 242))
        dr.polygon([(bx, by - 10), (bx + 10, by), (bx, by + 10), (bx - 10, by)], fill=(186, 20, 18))
    elif "LINDE" in up:
        rr = 37
        dr.ellipse([bx - rr, by - rr, bx + rr, by + rr], fill=(250, 252, 255))
        dr.ellipse([bx - rr + 6, by - rr + 6, bx + rr - 6, by + rr - 6], fill=(10, 60, 160))
        dr.ellipse([bx - rr + 13, by - rr + 13, bx + rr - 13, by + rr - 13], outline=(245, 249, 255), width=3)
        dr.rectangle([bx - 18, by - 4, bx + 18, by + 4], fill=(248, 251, 255))
        dr.rectangle([bx - 4, by - 18, bx + 4, by + 18], fill=(248, 251, 255))
    else:
        dr.rectangle([22, 18, 44, H - 18], fill=fg_rgb)
        dr.rectangle([48, 18, 55, H - 18], fill=frame_col)
        x_text0 = 66
    font_paths = ("/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    words = up.split()
    lines = [up]
    if len(up) > 14 and len(words) >= 2:
        if len(words) == 2 and len(words[1]) <= 2:
            lines = [words[0], words[1]]
        else:
            best_k = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
            lines = [" ".join(words[:best_k]), " ".join(words[best_k:])]
    avail_w = W - x_text0 - 14
    avail_h = H - 12
    font = None
    dims = []
    gap = 7 if len(lines) == 2 else 0
    for fs in range(62 if len(lines) == 1 else 44, 14, -2):
        fnt = None
        for fp in font_paths:
            try:
                fnt = _pil_font.truetype(fp, fs)
                break
            except Exception:
                fnt = None
        if fnt is None:
            fnt = _pil_font.load_default()
        bb_all = [dr.textbbox((0, 0), ln, font=fnt, stroke_width=2) for ln in lines]
        ws = [b[2] - b[0] for b in bb_all]
        hs = [b[3] - b[1] for b in bb_all]
        if max(ws) <= avail_w and (sum(hs) + gap) <= avail_h:
            font = fnt
            dims = bb_all
            break
    if font is None:
        try:
            font = _pil_font.truetype(font_paths[0], 20)
        except Exception:
            font = _pil_font.load_default()
        dims = [dr.textbbox((0, 0), ln, font=font, stroke_width=1) for ln in lines]
    ws = [b[2] - b[0] for b in dims]
    hs = [b[3] - b[1] for b in dims]
    tot_h = sum(hs) + gap
    y_cur = (H - tot_h) // 2
    sh_col = (10, 12, 14) if lum > 140 else (250, 250, 246)
    for ln, bb, wln, hln in zip(lines, dims, ws, hs):
        tx = x_text0 + max(0, (W - x_text0 - 14 - wln) // 2)
        ty = y_cur - bb[1]
        dr.text((tx + 2, ty + 2), ln, font=font, fill=sh_col, stroke_width=2, stroke_fill=sh_col)
        dr.text((tx, ty), ln, font=font, fill=fg_rgb, stroke_width=2, stroke_fill=fg_rgb)
        y_cur += hln + gap
    im.save(path, format="JPEG", quality=80, optimize=True, progressive=False, subsampling=0)
    return key


def _add_roof_sign(sc, bh, edge_idx, text, bg, fg, width=26.0, board_h=None, lift=1.05, sign_key=None, roof_din=1.85):
    """Cycle 6: elevated architectural rooftop giant letter frame (steel lattice towers + twin-faced
    sign cabinet + diagonal cross-bracing) standing on the roof deck inside the parapet, readable
    from 120+ m overview and arterial approaches. All posts stay strictly inside the inner roof polygon."""
    fr = bh.faces.get(str(edge_idx))
    if fr is None:
        return False
    n = bh.n_edges
    if n < 3:
        return False
    inset = 0.32
    inner = []
    for i in range(n):
        fri = bh.faces[str(i)]
        frp = bh.faces[str((i - 1) % n)]
        px, pz = fri["p0"]
        inner.append((px - float(fri["nx"]) * inset - float(frp["nx"]) * inset,
                      pz - float(fri["nz"]) * inset - float(frp["nz"]) * inset))

    def pt_inside(px, pz, margin=0.20):
        if not _poly_contains(px, pz, inner):
            return False
        for k in range(n):
            aa = inner[k]
            bb = inner[(k + 1) % n]
            if _dist_point_seg(px, pz, aa[0], aa[1], bb[0], bb[1]) < margin:
                return False
        return True

    L = float(fr["L"])
    ux, uz, nx, nz = float(fr["ux"]), float(fr["uz"]), float(fr["nx"]), float(fr["nz"])
    a0x, a0z = fr["p0"]
    # Find inner-most clear row center span: scan candidate (d_in, uc) pairs; prefer d_in=roof_din..+0.6
    best = (0.0, L * 0.5, roof_din)
    for d_in in (roof_din, roof_din + 0.25, roof_din + 0.5, roof_din - 0.3, roof_din + 0.9):
        for off in (0.0, L * 0.06, -L * 0.06, L * 0.12, -L * 0.12, L * 0.2, -L * 0.2):
            uc = L * 0.5 + off
            if not (2.2 <= uc <= L - 2.2):
                continue
            cxw = a0x + ux * uc - nx * d_in
            czw = a0z + uz * uc - nz * d_in
            if not pt_inside(cxw, czw, 0.24):
                continue
            hw = 0.0
            for k in range(1, 110):
                t = k * 0.25
                ok = True
                for uu in (uc - t, uc + t):
                    if uu < 0.35 or uu > L - 0.35:
                        ok = False
                        break
                    for dd in (-d_in + 0.34, -d_in, -d_in - 0.36):
                        if not pt_inside(a0x + ux * uu + nx * dd, a0z + uz * uu + nz * dd, 0.16):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
                hw = t
            if hw > best[0]:
                best = (hw, uc, d_in)
        if best[0] >= max(3.5, min(width * 0.5, 6.0)):
            break
    max_hw, uc, d_in = best
    if max_hw < 2.8:
        return False
    W_use = min(float(width), 2.0 * max_hw - 0.7)
    if W_use < 5.5:
        return False
    if board_h is None:
        board_h = max(3.6, min(5.4, W_use / 5.71))
    deck_y = float(bh.eave_y) + 0.16
    parapet_top = float(bh.eave_y) + 0.55
    by0 = parapet_top + float(lift)
    by1 = by0 + float(board_h)
    # horizontal row center in world
    row_cx = a0x + ux * uc - nx * d_in
    row_cz = a0z + uz * uc - nz * d_in
    # Sign virtual face frame (oriented outward along fr normal) at row center
    sfr = {
        "p0": (row_cx - ux * (0.5 * W_use) * 0.0, row_cz),
        "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": W_use,
    }
    # Build row in face coordinates: local u in [-W/2,+W/2] measured from row center, d relative row_cx
    def fpt(u_loc, y, dd=0.0):
        return (row_cx + ux * u_loc + nx * dd, float(y), row_cz + uz * u_loc + nz * dd)

    # Helper to convert face-frame-like local coords into world using row center
    def emit_post(u_loc, d_off=0.0, thick=0.22):
        px_, py_, pz_ = fpt(u_loc, deck_y - 0.42, d_off)
        px2_, py2_, pz2_ = fpt(u_loc, by1 + 0.28, d_off)
        _emit_oriented_box_fast(sc, px_, pz_, _yaw_from_dir(ux, uz), -thick * 0.5, thick * 0.5, -thick * 0.5, thick * 0.5, deck_y - 0.42, by1 + 0.28, "GalvSteelDE", uv_scale=0.8, skip_bottom=True)

    def emit_brace(u0, d0, y0, u1, d1, y1, w=0.13, h=0.13, mat="GalvSteelDE"):
        pa = fpt(u0, y0, d0)
        pb = fpt(u1, y1, d1)
        _emit_beam_3d(sc, pa, pb, w, h, mat, uv_scale=0.8)

    # Steel lattice frame towers: 4 posts across the board width (2 outer + 2 inner) + horizontal rails
    post_fracs = (-0.44, -0.15, 0.15, 0.44)
    for f_u in post_fracs:
        emit_post(f_u * W_use, 0.0, thick=0.24)
    # Top & bottom lattice rails spanning full width
    emit_brace(-0.48 * W_use, 0.0, by0 - 0.12, 0.48 * W_use, 0.0, by0 - 0.12, w=0.18, h=0.20)
    emit_brace(-0.48 * W_use, 0.0, by1 + 0.15, 0.48 * W_use, 0.0, by1 + 0.15, w=0.18, h=0.20)
    # Diagonal lattice cross-bracing in the two outer bays + center bay under the board (open steel trusses)
    brace_bays = [(-0.44, -0.15), (-0.15, 0.15), (0.15, 0.44)]
    for ba, bb in brace_bays:
        u0_, u1_ = ba * W_use, bb * W_use
        emit_brace(u0_, 0.0, deck_y + 0.10, u1_, 0.0, by0 - 0.10, w=0.11, h=0.11)
        emit_brace(u1_, 0.0, deck_y + 0.10, u0_, 0.0, by0 - 0.10, w=0.11, h=0.11)
        emit_brace(u0_, 0.0, by0 - 0.10, u1_, 0.0, by1 + 0.10, w=0.10, h=0.10)
        emit_brace(u1_, 0.0, by0 - 0.10, u0_, 0.0, by1 + 0.10, w=0.10, h=0.10)
    # Sign cabinet (dark extruded steel box) proud of the frame plane on both sides
    cab_d = 0.34
    cab_x0 = row_cx - ux * (0.5 * W_use) - nx * cab_d
    cab_z0 = row_cz - uz * (0.5 * W_use) - nz * cab_d
    cab_x1 = row_cx + ux * (0.5 * W_use) + nx * cab_d
    cab_z1 = row_cz + uz * (0.5 * W_use) + nz * cab_d
    _emit_oriented_box_fast(sc, 0.5 * (cab_x0 + cab_x1), 0.5 * (cab_z0 + cab_z1), _yaw_from_dir(ux, uz),
                            -0.5 * W_use, 0.5 * W_use, -cab_d, cab_d, by0 - 0.12, by1 + 0.12,
                            "IndSignDark", uv_scale=0.4, skip_bottom=False)
    # Textured front face (+n outward) and back face (-n, readable from behind)
    try:
        key = sign_key or _roof_sign_tex(sc, text, bg, fg)
    except Exception:
        key = None
    if key:
        # Front face at d = +cab_d + 0.015
        for face_sgn in (1.0, -1.0):
            dd = (cab_d + 0.015) * face_sgn
            if face_sgn > 0.0:
                p0 = sc.to_local(*fpt(-0.5 * W_use + 0.25, by0 + 0.08, dd))
                p1 = sc.to_local(*fpt(0.5 * W_use - 0.25, by0 + 0.08, dd))
                p2 = sc.to_local(*fpt(0.5 * W_use - 0.25, by1 - 0.08, dd))
                p3 = sc.to_local(*fpt(-0.5 * W_use + 0.25, by1 - 0.08, dd))
                uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
                ow = (nx, 0.0, nz)
            else:
                p0 = sc.to_local(*fpt(0.5 * W_use - 0.25, by0 + 0.08, dd))
                p1 = sc.to_local(*fpt(-0.5 * W_use + 0.25, by0 + 0.08, dd))
                p2 = sc.to_local(*fpt(-0.5 * W_use + 0.25, by1 - 0.08, dd))
                p3 = sc.to_local(*fpt(0.5 * W_use - 0.25, by1 - 0.08, dd))
                uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
                ow = (-nx, 0.0, -nz)
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            ow_l = (ow[0], -ow[2], ow[1])
            if fn[0] * ow_l[0] + fn[1] * ow_l[1] + fn[2] * ow_l[2] < 0.0:
                p1, p3 = p3, p1
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            idxs = [sc.mesh.add_vert(*q) for q in (p0, p1, p2, p3)]
            sc.mesh.add_face(idxs, key, uvs=uvs, smooth=False)
    return True


def _yaw_from_dir(ux, uz):
    return math.degrees(math.atan2(-uz, ux))


def _add_roof_pylon_sign(sc, wx, wz, yaw_deg, text, bg, fg, height=6.8, width=5.2, board_h=1.36):
    """Double-post corporate roadside pylon sign grounded with buried posts."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly, y):
        return (wx + lx * c - ly * s, float(y), wz - (lx * s + ly * c))

    # posts must not stand on asphalt
    for side in (-width * 0.36, width * 0.36):
        pt = wp(side, 0.0, 0.0)
        if sc.is_asphalt(pt[0], pt[2]):
            return
    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=2.4))
    except Exception:
        gmin = float(sc.anchor_y)
    # If board/lower edge overhangs asphalt, raise mast so every vertex clears 5.20m road clearance
    max_road = -1e9
    over_asph = False
    for lx in (-width * 0.5, -width * 0.25, 0.0, width * 0.25, width * 0.5):
        for ly in (-0.3, 0.0, 0.3):
            pt = wp(lx, ly, 0.0)
            if sc.is_asphalt(pt[0], pt[2]):
                over_asph = True
                try:
                    max_road = max(max_road, float(sc.fsb.surface_y(pt[0], pt[2], mode="road")))
                except Exception:
                    max_road = max(max_road, gmin + 4.0)
    top = gmin + height
    if over_asph and max_road > -1e8:
        top = max(top, max_road + 5.38 + board_h)
    by0, by1 = top - board_h, top
    # two steel posts (0.19 square) from buried base to board top — oriented boxes (no rotated-AABB blow-up)
    for side in (-width * 0.36, width * 0.36):
        mid = wp(side, 0.0, 0.0)
        if sc.is_asphalt(mid[0], mid[2]):
            continue
        _emit_oriented_box_fast(sc, mid[0], mid[2], float(yaw_deg), -0.105, 0.105, -0.105, 0.105, gmin - 0.35, top + 0.15, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
    # board cabinet: properly oriented thin slab (Cycle 12 fix: previously axis-aligned AABB of rotated corners -> giant cube blocking the sign)
    _emit_oriented_box_fast(sc, wx, wz, float(yaw_deg), -width * 0.5, width * 0.5, -0.17, 0.17, by0 - 0.03, by1 + 0.03, "IndSignDark", uv_scale=0.5, skip_bottom=False)
    try:
        key = _brand_sign_tex(sc, text, bg_rgb=bg, fg_rgb=fg)
    except Exception:
        return
    # front & back textured faces (Cycle 12 fix: proud of the 0.17 m oriented cabinet so text renders instead of dark slab)
    for face_sgn in (1.0, -1.0):
        ly = 0.181 * face_sgn
        # outward normal along local +/-Y
        out_w = wp(0.0, face_sgn * 3.0, 0.5 * (by0 + by1))
        ctr_w = wp(0.0, 0.0, 0.5 * (by0 + by1))
        out_v = (out_w[0] - ctr_w[0], out_w[1] - ctr_w[1], out_w[2] - ctr_w[2])
        # corners oriented so texture reads left-to-right from front
        p0 = wp(-width * 0.5, ly, by0); p1 = wp(width * 0.5, ly, by0)
        p2 = wp(width * 0.5, ly, by1); p3 = wp(-width * 0.5, ly, by1)
        # Cycle 12 fix: viewed from local +Y, +X is screen-left -> mirror U on the front face so text reads left-to-right
        _uvr = (1.0, 0.0, 0.0, 1.0) if face_sgn > 0.0 else (0.0, 0.0, 1.0, 1.0)
        _quad_world_uv(sc, p0, p1, p2, p3, key, out_v, uv_rect=_uvr)


def _add_gatehouse(sc, wx, wz, yaw_deg, text=None, bg=(16, 58, 128), fg=(245, 245, 240)):
    """Compact guarded industrial entrance: cabin + window + roof overhang + barrier arm post."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly, y):
        return (wx + lx * c - ly * s, float(y), wz - (lx * s + ly * c))

    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=2.8))
    except Exception:
        gmin = float(sc.anchor_y)
    # cabin walls 3.2 x 2.5 x 2.75 (white cladding base, dark glass band)
    lx0, lx1, ly0, ly1 = -1.6, 1.6, -1.25, 1.25
    top = gmin + 2.75
    _emit_box_local(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, gmin - 0.45, gmin + 1.05, "IndCladWhite", uv_scale=0.6, skip_bottom=True)
    _emit_box_local(sc, wx, wz, yaw_deg, lx0 - 0.02, lx1 + 0.02, ly0 - 0.02, ly1 + 0.02, gmin + 1.05, gmin + 1.95, "THA7WindowAtlasDE", uv_scale=0.5, skip_bottom=True, skip_sides=False)
    _emit_box_local(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, gmin + 1.95, top, "IndCladWhite", uv_scale=0.6, skip_bottom=True)
    # dark corner mullions on glass band
    for sx in (lx0 - 0.03, lx1 - 0.05):
        for sy in (ly0 - 0.03, ly1 - 0.08):
            p0 = wp(sx, sy, gmin + 1.02); p1 = wp(sx + 0.08, sy + 0.11, gmin + 1.98)
            _emit_box_world_fast(sc, min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), min(p0[2], p1[2]), max(p0[2], p1[2]), "IndTrimDark", uv_scale=1.0)
    # flat roof slab overhang
    _emit_box_local(sc, wx, wz, yaw_deg, lx0 - 0.45, lx1 + 0.45, ly0 - 0.45, ly1 + 0.45, top, top + 0.22, "IndTrimDark", uv_scale=0.8, skip_bottom=False)
    # sign over cabin front (+Y)
    if text:
        try:
            key = _brand_sign_tex(sc, text, bg_rgb=bg, fg_rgb=fg)
        except Exception:
            key = None
        if key:
            by0, by1 = top + 0.32, top + 0.98
            p0 = wp(-1.65, 1.38, by0); p1 = wp(1.65, 1.38, by0); p2 = wp(1.65, 1.38, by1); p3 = wp(-1.65, 1.38, by1)
            _quad_world(sc, p0, p1, p2, p3, "IndSignDark", outward_w=(s, 0, c), uv_scale=0.5)
            # textured front slightly proud
            out_w = wp(0.0, 2.4, 0.5 * (by0 + by1))
            ctr = wp(0.0, 0.0, 0.5 * (by0 + by1))
            ov = (out_w[0] - ctr[0], out_w[1] - ctr[1], out_w[2] - ctr[2])
            _quad_world_uv(sc, wp(-1.55, 1.40, by0 + 0.05), wp(1.55, 1.40, by0 + 0.05), wp(1.55, 1.40, by1 - 0.05), wp(-1.55, 1.40, by1 - 0.05), key, ov)
    # barrier post + vertical/open boom beside cabin (+X side)
    bx = lx1 + 1.25
    bgy = gmin
    try:
        bgy = float(sc.fsb.hgt_at(wp(bx, 0.4, 0.0)[0], wp(bx, 0.4, 0.0)[2]))
    except Exception:
        pass
    p0 = wp(bx - 0.13, 0.27, bgy - 0.30); p1 = wp(bx + 0.13, 0.53, bgy + 1.05)
    _emit_box_world_fast(sc, min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), min(p0[2], p1[2]), max(p0[2], p1[2]), "IndTrimLight", uv_scale=1.0)
    # raised boom arm (almost vertical, stowed open)
    _emit_beam_3d(sc, wp(bx, 0.40, bgy + 1.05), wp(bx + 0.55, 0.40, bgy + 3.05), 0.09, 0.12, "IndAccentRed", uv_scale=0.8)
    # yellow caution bollards by barrier
    for ox in (-0.9, 0.9):
        pt = wp(bx + ox, 0.2, 0.0)
        if not sc.is_asphalt(pt[0], pt[2]):
            try:
                gy = float(sc.fsb.hgt_at(pt[0], pt[2]))
            except Exception:
                gy = bgy
            _cyl_world(sc, pt[0], pt[2], gy - 0.25, gy + 0.92, 0.115, "IndBollardYellow", segs=8)
    # collision boxes (cabin + barrier post) if 3x3 clear
    for bid, lcx, lcz, L, W in (("cabin", 0.0, 0.0, 3.3, 2.6), ("barrier", bx, 0.4, 0.6, 0.6)):
        pt = wp(lcx, lcz, 0.0)
        ob = _obb_hits_asphalt(sc, pt[0], pt[2], L, W, yaw_deg)
        if not ob:
            sc.register_collision_box(f"{sc.name}_{bid}_{int(wx)}_{int(wz)}", "gatehouse", pt[0], pt[2], L, W, yaw_deg, gmin, 3.0)


# ----------------------------------------------------------------------------
# NVV arched glass bus shelter (green/blue steel frame) + yellow H pole props
# ----------------------------------------------------------------------------
def _add_nvv_shelter(sc, cx, cz, yaw_deg, bays=2):
    """Kassel NVV shelter: arched tinted-glass roof, green/blue steel ribs, glass windbreak,
    timber bench, timetable vitrine, bin, paver pad (all grounded on min local terrain)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    L = bays * 2.25
    hw = L * 0.5
    pad_hx, pad_hy = hw + 0.40, 1.18

    def wp(lx, ly, y):
        return (cx + lx * c - ly * s, float(y), cz - (lx * s + ly * c))

    # ground extents over pad footprint
    ys = []
    for lx in (-pad_hx, 0.0, pad_hx):
        for ly in (-pad_hy, 0.0, pad_hy):
            pt = wp(lx, ly, 0.0)
            try:
                ys.append(float(sc.fsb.hgt_at(pt[0], pt[2])))
            except Exception:
                ys.append(float(sc.anchor_y))
    pad_min, pad_max = min(ys), max(ys)
    pad_y0 = pad_min - 0.30
    pad_top = pad_max + 0.050
    # paver pad slab (concrete_block_de)
    _emit_box_local(sc, cx, cz, yaw_deg, -pad_hx, pad_hx, -pad_hy, pad_hy, pad_y0, pad_top, "concrete_block_de", uv_scale=0.6, skip_bottom=True)
    # dark granite border rim
    rim = 0.12
    for lx0, lx1, ly0, ly1 in (
        (-pad_hx, pad_hx, pad_hy - rim, pad_hy),
        (-pad_hx, pad_hx, -pad_hy, -pad_hy + rim),
        (-pad_hx, -pad_hx + rim, -pad_hy, pad_hy),
        (pad_hx - rim, pad_hx, -pad_hy, pad_hy),
    ):
        _emit_box_local(sc, cx, cz, yaw_deg, lx0, lx1, ly0, ly1, pad_top - 0.005, pad_top + 0.012, "granite_de", uv_scale=1.0, skip_bottom=True)

    def arch_z(ly):
        return pad_top + 2.42 + 0.34 * math.cos(max(-1.15, min(1.15, ly)) * 1.28)

    # rear posts, mid post, front corner posts
    post_xs = [-hw + 0.16, 0.0, hw - 0.16]
    for px in post_xs:
        _emit_box_local(sc, cx, cz, yaw_deg, px - 0.065, px + 0.065, -0.96, -0.83, pad_top - 0.06, arch_z(-0.90) - 0.02, "IndFrameGreen", uv_scale=1.0, skip_bottom=True)
    for px in (-hw + 0.16, hw - 0.16):
        _emit_box_local(sc, cx, cz, yaw_deg, px - 0.048, px + 0.048, 0.54, 0.636, pad_top - 0.06, arch_z(0.60) - 0.02, "IndFrameGreen", uv_scale=1.0, skip_bottom=True)
    # arched roof ribs at rear/mid/front x stations
    arc_ys = [-0.98, -0.52, 0.0, 0.52, 0.98]
    for px in post_xs:
        for k in range(len(arc_ys) - 1):
            pa = wp(px, arc_ys[k], arch_z(arc_ys[k]))
            pb = wp(px, arc_ys[k + 1], arch_z(arc_ys[k + 1]))
            _emit_beam_3d(sc, pa, pb, 0.075, 0.085, "IndFrameBlue", uv_scale=0.8)
    # longitudinal purlins along X
    for ay in (-0.52, 0.0, 0.52):
        az = arch_z(ay)
        _emit_beam_3d(sc, wp(-hw + 0.05, ay, az + 0.045), wp(hw - 0.05, ay, az + 0.045), 0.055, 0.06, "IndFrameGreen", uv_scale=0.8)
    # arched tinted glass roof panels (top + underside for both-sided visibility)
    for bi in range(bays):
        xa = post_xs[bi]
        xb = post_xs[bi + 1]
        for k in range(len(arc_ys) - 1):
            y0_, y1_ = arc_ys[k], arc_ys[k + 1]
            z0_, z1_ = arch_z(y0_) + 0.028, arch_z(y1_) + 0.028
            a0 = wp(xa, y0_, z0_); a1 = wp(xb, y0_, z0_); b1 = wp(xb, y1_, z1_); b0 = wp(xa, y1_, z1_)
            _quad_world(sc, a0, a1, b1, b0, "BusShelterGlassDE", outward_w=(0, 1, 0), uv_scale=0.5)
            _quad_world(sc, (a0[0], a0[1] - 0.012, a0[2]), (a1[0], a1[1] - 0.012, a1[2]), (b1[0], b1[1] - 0.012, b1[2]), (b0[0], b0[1] - 0.012, b0[2]), "BusShelterGlassDE", outward_w=(0, -1, 0), uv_scale=0.5)
    # front eave fascia and rear eave beam
    _emit_beam_3d(sc, wp(-hw - 0.05, 0.98, arch_z(0.98) - 0.02), wp(hw + 0.05, 0.98, arch_z(0.98) - 0.02), 0.07, 0.12, "IndFrameBlue", uv_scale=0.8)
    _emit_beam_3d(sc, wp(-hw - 0.05, -0.98, arch_z(-0.98) - 0.02), wp(hw + 0.05, -0.98, arch_z(-0.98) - 0.02), 0.07, 0.12, "IndFrameGreen", uv_scale=0.8)
    # back glass wall (two panels + mullions) and one side glass screen
    g_y0, g_y1 = pad_top + 0.18, pad_top + 2.32
    _emit_box_local(sc, cx, cz, yaw_deg, -hw + 0.22, hw - 0.22, -0.885, -0.825, g_y0, g_y1, "BusShelterGlassDE", uv_scale=0.5, skip_bottom=True, skip_sides=False)
    for rx in (-hw + 0.22, -0.03, hw - 0.22):
        _emit_box_local(sc, cx, cz, yaw_deg, rx - 0.045, rx + 0.045, -0.90, -0.80, g_y0 - 0.05, g_y1 + 0.05, "IndFrameGreen", uv_scale=1.0, skip_bottom=True)
    for ry, hz in ((-0.86, 0.08), (-0.86, 0.09)):
        y_rail = pad_top + (0.98 if hz < 0.09 else 2.30)
        _emit_beam_3d(sc, wp(-hw + 0.10, -0.86, pad_top + 1.02), wp(hw - 0.10, -0.86, pad_top + 1.02), 0.055, 0.075, "IndFrameGreen", uv_scale=0.8)
        break
    _emit_beam_3d(sc, wp(-hw + 0.10, -0.86, g_y1 + 0.02), wp(hw - 0.10, -0.86, g_y1 + 0.02), 0.06, 0.08, "IndFrameGreen", uv_scale=0.8)
    # side glass windbreak on -X end
    _emit_box_local(sc, cx, cz, yaw_deg, -hw + 0.19, -hw + 0.235, -0.84, 0.52, g_y0, g_y1, "BusShelterGlassDE", uv_scale=0.5, skip_bottom=True)
    _emit_beam_3d(sc, wp(-hw + 0.215, -0.84, pad_top + 1.02), wp(-hw + 0.215, 0.52, pad_top + 1.02), 0.055, 0.075, "IndFrameGreen", uv_scale=0.8)
    # cantilevered timber bench
    seat_y = pad_top + 0.48
    _emit_box_local(sc, cx, cz, yaw_deg, -hw + 0.32, hw - 0.36, -0.74, -0.28, seat_y, seat_y + 0.075, "IndRailTimber", uv_scale=0.8)
    for bx in (-hw + 0.62, 0.0, hw - 0.66):
        _emit_box_local(sc, cx, cz, yaw_deg, bx - 0.045, bx + 0.045, -0.66, -0.40, pad_top - 0.05, seat_y, "IndFrameBlue", uv_scale=1.0, skip_bottom=True)
        _emit_box_local(sc, cx, cz, yaw_deg, bx - 0.035, bx + 0.035, -0.835, -0.775, seat_y, pad_top + 0.94, "IndFrameBlue", uv_scale=1.0, skip_bottom=True)
    for yb0, yb1 in ((pad_top + 0.62, pad_top + 0.70), (pad_top + 0.77, pad_top + 0.85)):
        _emit_box_local(sc, cx, cz, yaw_deg, -hw + 0.36, -0.28, -0.835, -0.795, yb0, yb1, "IndRailTimber", uv_scale=0.8)
    # timetable vitrine on +X end pointing toward open front (+Y)
    vx = hw - 0.82
    _emit_box_local(sc, cx, cz, yaw_deg, vx - 0.42, vx + 0.42, 0.02, 0.16, pad_top + 0.86, pad_top + 2.16, "IndFrameBlue", uv_scale=0.8, skip_bottom=True)
    _emit_box_local(sc, cx, cz, yaw_deg, vx - 0.35, vx + 0.35, 0.16, 0.185, pad_top + 0.94, pad_top + 2.08, "IndTrimLight", uv_scale=1.0, skip_bottom=True)
    _emit_box_local(sc, cx, cz, yaw_deg, vx - 0.35, vx + 0.35, 0.185, 0.195, pad_top + 1.86, pad_top + 2.06, "IndAccentBlue", uv_scale=1.0, skip_bottom=True)
    _emit_box_local(sc, cx, cz, yaw_deg, vx - 0.09, vx + 0.09, 0.03, 0.11, pad_top - 0.08, pad_top + 0.86, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    # litter bin by front corner
    bpt = wp(hw - 0.42, -0.20, 0.0)
    _cyl_world(sc, bpt[0], bpt[2], pad_top - 0.02, pad_top + 0.68, 0.155, "IndTrimDark", segs=8)
    _cyl_world(sc, bpt[0], bpt[2], pad_top + 0.68, pad_top + 0.76, 0.168, "IndAccentRed", segs=8)
    # collision box for shelter footprint
    if not _obb_hits_asphalt(sc, cx, cz, L + 0.55, 2.15, yaw_deg):
        sc.register_collision_box(f"{sc.name}_nvv_shelter_{int(cx)}_{int(cz)}", "bus_shelter", cx, cz, L + 0.55, 2.15, yaw_deg, pad_min, 2.85)


def _add_boundary_rail(sc, p0, p1, n_posts=3):
    """Low timber + galvanised steel roadside/yard boundary rail grounded with buried posts."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    # reject if any point along rail sits on asphalt
    for k in range(11):
        t = k / 10.0
        if sc.is_asphalt(p0[0] + dx * t, p0[1] + dz * t):
            return False
    posts = []
    for i in range(n_posts):
        t = i / float(max(1, n_posts - 1))
        px = p0[0] + dx * t
        pz = p0[1] + dz * t
        try:
            gy = float(sc.fsb.hgt_at(px, pz))
        except Exception:
            gy = float(sc.anchor_y)
        posts.append((px, pz, gy))
        # square timber post
        _emit_box_world_fast(sc, px - 0.085, px + 0.085, gy - 0.32, gy + 0.92, pz - 0.085, pz + 0.085, "IndRailTimber", uv_scale=0.8)
        # steel cap
        _emit_box_world_fast(sc, px - 0.105, px + 0.105, gy + 0.92, gy + 0.985, pz - 0.105, pz + 0.105, "GalvSteelDE", uv_scale=1.0)
    for i in range(len(posts) - 1):
        a = posts[i]
        b = posts[i + 1]
        for h in (0.42, 0.80):
            _emit_beam_3d(sc, (a[0], a[2] + h, a[1]), (b[0], b[2] + h, b[1]), 0.055, 0.10, "IndRailTimber", uv_scale=0.8)
    return True


def _add_grass_island(sc, cx, cz, yaw_deg, length=5.6, width=2.2, bud=None):
    """Raised grassy curb island with granite curb border and buried skirt."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hx, hy = length * 0.5, width * 0.5

    def wp(lx, ly, y):
        return (cx + lx * c - ly * s, float(y), cz - (lx * s + ly * c))

    # footprint + ring must be off asphalt
    ys = []
    for lx in (-hx - 0.3, -hx, 0.0, hx, hx + 0.3):
        for ly in (-hy - 0.3, -hy, 0.0, hy, hy + 0.3):
            pt = wp(lx, ly, 0.0)
            if sc.is_asphalt(pt[0], pt[2]):
                return False
            try:
                ys.append(float(sc.fsb.hgt_at(pt[0], pt[2])))
            except Exception:
                pass
    if not ys:
        return False
    gmin, gmax = min(ys), max(ys)
    if gmax - gmin > 1.1:
        return False
    top = gmax + 0.115
    bot = gmin - 0.30
    # granite curb sides (4 outer faces) + granite curb top rim
    _emit_box_local(sc, cx, cz, yaw_deg, -hx, hx, -hy, hy, bot, top, "granite_de", uv_scale=0.8, skip_bottom=True)
    # grass top slightly inset
    inset = 0.22
    zt = top + 0.012
    pts = [wp(-hx + inset, -hy + inset, zt), wp(hx - inset, -hy + inset, zt), wp(hx - inset, hy - inset, zt), wp(-hx + inset, hy - inset, zt)]
    _quad_world(sc, pts[0], pts[1], pts[2], pts[3], "grass", outward_w=(0, 1, 0), uv_scale=0.35, force_up=True)
    if bud is not None:
        bud[0] -= 34
    return True


# ----------------------------------------------------------------------------
# Cycle 3 specialized builders: cone chimney, traffic signal, crossings,
# glazed canopies, exterior stair tower, semi-trailers, dock ramps, yard fence
# ----------------------------------------------------------------------------
def _add_glazed_canopy_auto(sc, faces_sel, accent="IndAccentBlue", sign_tex=None, width_max=8.5):
    """Try faces & shrinking depths to place a glazed reception canopy on a clear non-asphalt apron."""
    for fi in range(min(len(faces_sel), 4)):
        fr = faces_sel[fi][1]
        L = float(fr["L"])
        w_try = min(width_max, max(3.8, L * 0.42))
        for dp in (3.2, 2.4, 1.7, 1.15):
            if _add_glazed_canopy(sc, fr, L * 0.5, width=w_try, depth=dp, accent=accent, sign_tex=sign_tex):
                return True
    return False


def _cone_world(sc, wx, wz, y0, y1, r0, r1, mat, segs=16, cap_top=True, cap_bottom=False):
    """Smoothly tapered truncated cone in world space (y0..y1, r0 at y0 -> r1 at y1)."""
    lx = float(wx) - sc.anchor_x
    ly = -(float(wz) - sc.anchor_z)
    za = float(y0) - sc.anchor_y
    zb = float(y1) - sc.anchor_y
    ring0, ring1 = [], []
    for k in range(segs):
        ang = math.tau * k / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ring0.append((lx + ca * r0, ly + sa * r0, za))
        ring1.append((lx + ca * r1, ly + sa * r1, zb))
    for k in range(segs):
        kn = (k + 1) % segs
        a0, b0 = ring0[k], ring0[kn]
        a1, b1 = ring1[k], ring1[kn]
        p0 = sc.mesh.add_vert(*a0)
        p1 = sc.mesh.add_vert(*b0)
        p2 = sc.mesh.add_vert(*b1)
        p3 = sc.mesh.add_vert(*a1)
        u0 = k / float(segs) * 2.0
        u1 = (k + 1) / float(segs) * 2.0
        sc.mesh.add_face([p0, p1, p2, p3], mat, uvs=[(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)], smooth=False)
    if cap_top:
        pts = [sc.mesh.add_vert(*p) for p in ring1]
        sc.mesh.add_face(pts, mat, smooth=False)
    if cap_bottom:
        pts = [sc.mesh.add_vert(*p) for p in reversed(ring0)]
        sc.mesh.add_face(pts, mat, smooth=False)


def _add_traffic_signal_mast(sc, wx, wz, yaw_deg=0.0, height=3.85, with_ped_head=True):
    """German traffic signal mast (galvanized pole + black signal housing with bright red/amber/green
    lenses, white backing border + hoods + ped signal + yellow/black base). Strictly off asphalt."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly, y):
        return (wx + lx * c - ly * s, float(y), wz - (lx * s + ly * c))

    # dense check pole + head box footprint off asphalt (incl. hood projecting to ly=0.36)
    for lx in (-0.28, 0.0, 0.28):
        for ly in (-0.18, 0.0, 0.22, 0.38):
            pt = wp(lx, ly, 0.0)
            if sc.is_asphalt(pt[0], pt[2]):
                return False
    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5))
    except Exception:
        gmin = float(sc.anchor_y)
    lx_l, ly_l = wx - sc.anchor_x, -(wz - sc.anchor_z)
    z_bot = gmin - 0.32 - sc.anchor_y
    z_top = gmin + height - sc.anchor_y
    sc.mesh.add_cylinder_world(lx_l, ly_l, z_bot, z_top, 0.070, "GalvSteelDE", segs=8, cap_top=True)
    # yellow/black mast base collar
    _cyl_world(sc, wx, wz, gmin - 0.22, gmin + 0.58, 0.105, "IndBollardYellow", segs=8, cap_top=False)
    _cyl_world(sc, wx, wz, gmin + 0.58, gmin + 0.80, 0.110, "IndTrimDark", segs=8, cap_top=False)
    box_y0 = gmin + height - 1.10
    box_y1 = gmin + height - 0.08
    # white-bordered backing plate + dark housing
    _emit_box_local(sc, wx, wz, yaw_deg, -0.245, 0.245, -0.11, -0.04, box_y0 - 0.05, box_y1 + 0.05, "IndTrimLight", uv_scale=1.0, skip_bottom=True)
    _emit_box_local(sc, wx, wz, yaw_deg, -0.20, 0.20, -0.06, 0.21, box_y0, box_y1, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    for yi, mat in ((box_y1 - 0.17, "IndSignalRed"), (0.5 * (box_y0 + box_y1), "IndSignalAmber"), (box_y0 + 0.17, "IndSignalGreen")):
        _emit_box_local(sc, wx, wz, yaw_deg, -0.135, 0.135, 0.21, 0.245, yi - 0.135, yi + 0.135, mat, uv_scale=1.0, skip_bottom=True)
    for yi in (box_y1, 0.5 * (box_y0 + box_y1) + 0.135, box_y0 + 0.27):
        _emit_box_local(sc, wx, wz, yaw_deg, -0.17, 0.17, 0.20, 0.36, yi, yi + 0.035, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    if with_ped_head:
        _emit_box_local(sc, wx, wz, yaw_deg, -0.15, 0.15, -0.06, 0.18, gmin + 2.05, gmin + 2.62, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
        _emit_box_local(sc, wx, wz, yaw_deg, -0.10, 0.10, 0.18, 0.21, gmin + 2.14, gmin + 2.53, "IndSignalGreen", uv_scale=1.0, skip_bottom=True)
    _emit_box_local(sc, wx, wz, yaw_deg, -0.07, 0.07, -0.02, 0.14, gmin + 1.05, gmin + 1.32, "IndBollardYellow", uv_scale=1.0, skip_bottom=True)
    return True


def _junction_axes(gt, jx, jz):
    """Cluster widest road axes meeting at junction (jx, jz) into orthogonal pair u, v.
    Returns (ux, uz, w1, vx, vz, w2) or None."""
    axes = []
    for r in gt["fsb"]["roads"]:
        w = float(r.get("width_m") or 0.0)
        rc = str(r.get("road_class") or "")
        if rc in ("footpath", "cycleway", "steps", "track", "path") or w < 3.4 or w > 26.0:
            continue
        pts = r["pts"]
        best_d = 1e9
        best_dir = None
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-4:
                continue
            t = max(0.0, min(1.0, ((jx - ax) * dx + (jz - az) * dz) / L2))
            px, pz = ax + dx * t, az + dz * t
            d = math.hypot(jx - px, jz - pz)
            if d < best_d:
                best_d = d
                L = math.sqrt(L2)
                best_dir = (dx / L, dz / L)
        if best_d < 2.4 and best_dir is not None:
            axes.append((w, best_dir[0], best_dir[1]))
    if not axes:
        return None
    axes.sort(key=lambda a: -a[0])
    w1, ux, uz = axes[0]
    best_perp = None
    for w, vx, vz in axes[1:]:
        dot = abs(ux * vx + uz * vz)
        if best_perp is None or dot < best_perp[0]:
            best_perp = (dot, w, vx, vz)
    if best_perp is None:
        return (ux, uz, w1, -uz, ux, w1 * 0.6)
    _dot, w2, vx, vz = best_perp
    vx2 = vx - (vx * ux + vz * uz) * ux
    vz2 = vz - (vx * ux + vz * uz) * uz
    vl = math.hypot(vx2, vz2) or 1.0
    vx, vz = vx2 / vl, vz2 / vl
    return (ux, uz, w1, vx, vz, w2)


def _add_chevron_collar(sc, wx, wz, y0, y1, r=0.155, segs=10, n_bands=7, chev_amp=0.13, n_chev=2):
    """Crisp alternating yellow/black V-chevron warning bands wrapped around an Ampel mast collar.
    Shared-vertex banded cylinder: rings reused between bands (n_bands+1 rings x segs verts);
    band boundaries zig-zag around the circumference to form upward/downward warning chevrons."""
    lx = float(wx) - sc.anchor_x
    ly = -(float(wz) - sc.anchor_z)
    htot = max(0.4, float(y1) - float(y0))
    n_b = max(3, int(n_bands) | 1)
    tri = []
    for k in range(segs):
        frac = ((k / float(segs)) * n_chev) % 1.0
        tri.append(1.0 - 2.0 * abs(frac - 0.5))
    levels = []
    for b in range(n_b + 1):
        base_y = float(y0) + htot * (b / float(n_b))
        # fade zig-zag amplitude at extreme bottom/top rings for clean closure
        edge = min(1.0, min(b, n_b - b) / 1.5)
        yy_b = base_y - sc.anchor_y
        ring = []
        for k in range(segs):
            ang = math.tau * k / float(segs)
            zz = yy_b + chev_amp * edge * (tri[k] - 0.5)
            ring.append(sc.mesh.add_vert(lx + math.cos(ang) * r, ly + math.sin(ang) * r, zz))
        levels.append(ring)
    circ = math.tau * r * 0.5
    for b in range(n_b):
        mat = "IndHazardYellow" if (b % 2 == 0) else "IndHazardBlack"
        lo_r, hi_r = levels[b], levels[b + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            u0 = circ * k / float(segs); u1 = circ * (k + 1) / float(segs)
            v0 = htot * b / float(n_b) * 0.6; v1 = htot * (b + 1) / float(n_b) * 0.6
            sc.mesh.add_face((lo_r[k], lo_r[kn], hi_r[kn], hi_r[k]), mat,
                             uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=True)


def _add_signal_cantilever(sc, wx, wz, adx, adz, fx, fz, arm_len=6.4, height=6.55):
    """German cantilevered traffic-signal mast arm (Ampel):
    galvanized pole (with yellow/black collar) on right-hand shoulder, horizontal cantilever arm
    reaching over approaching lanes, overhead 3-lens signal head (red/amber/green with hoods and
    white backing rim), pole-mounted repeater head + ped signal. All overhead vertices over
    asphalt are guaranteed >= max_road + 5.40 m so audit road_hits stays 0."""
    al = math.hypot(adx, adz) or 1.0
    ax_, az_ = adx / al, adz / al
    yaw_arm = math.degrees(math.atan2(-az_, ax_))
    yaw_face = math.degrees(math.atan2(-fx, -fz))
    rad_a = math.radians(yaw_arm)
    ca, sa = math.cos(rad_a), math.sin(rad_a)

    def wp_a(lx, ly, y):
        return (wx + lx * ca - ly * sa, float(y), wz - (lx * sa + ly * ca))

    # Verify pole spot & base collar clear of asphalt
    for ly_ in (-0.25, 0.0, 0.25):
        for lx_ in (-0.25, 0.0, 0.25):
            p_chk = wp_a(lx_, ly_, 0.0)
            if sc.is_asphalt(p_chk[0], p_chk[2]):
                return False
    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.55))
    except Exception:
        gmin = float(sc.anchor_y)
    # Sample max road elevation under the arm span to guarantee >=5.45m head clearance over asphalt
    max_road = -1e9
    for k in range(1, 14):
        px_, py_, pz_ = wp_a(arm_len * k / 13.0, 0.0, 0.0)
        if sc.is_asphalt(px_, pz_):
            try:
                max_road = max(max_road, float(sc.fsb.surface_y(px_, pz_, mode="road")))
            except Exception:
                max_road = max(max_road, gmin)
    y_arm = max(gmin + height, (max_road + 6.62) if max_road > -1e8 else gmin + height)
    lx_l, ly_l = wx - sc.anchor_x, -(wz - sc.anchor_z)
    z_bot = gmin - 0.40 - sc.anchor_y
    z_top = y_arm + 0.28 - sc.anchor_y
    # Main galvanized steel pole (heavy Ampel mast)
    sc.mesh.add_cylinder_world(lx_l, ly_l, z_bot, z_top, 0.115, "GalvSteelDE", segs=10, cap_top=True)
    # Yellow/black alternating warning chevron collar + service door plate (Cycle 6)
    _cyl_world(sc, wx, wz, gmin - 0.28, gmin - 0.08, 0.150, "IndTrimDark", segs=10, cap_top=False)
    _add_chevron_collar(sc, wx, wz, gmin - 0.08, gmin + 1.06, r=0.175, segs=10, n_bands=9, chev_amp=0.16, n_chev=2)
    _emit_oriented_box_fast(sc, wx, wz, yaw_arm, 0.11, 0.16, -0.10, 0.10, gmin + 0.95, gmin + 1.45, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    # Horizontal cantilever arm beam (from slightly inside pole to arm_len)
    p_arm0 = wp_a(-0.12, 0.0, y_arm)
    p_arm1 = wp_a(arm_len, 0.0, y_arm)
    _emit_beam_3d(sc, p_arm0, p_arm1, 0.17, 0.20, "GalvSteelDE", uv_scale=0.8)
    # Diagonal gusset brace from pole to mid arm
    p_br0 = wp_a(0.05, 0.0, y_arm - 1.25)
    p_br1 = wp_a(min(2.1, arm_len * 0.42), 0.0, y_arm - 0.08)
    _emit_beam_3d(sc, p_br0, p_br1, 0.09, 0.11, "GalvSteelDE", uv_scale=0.8)
    # Pole top finial cap
    _cyl_world(sc, wx, wz, y_arm + 0.20, y_arm + 0.36, 0.14, "IndTrimDark", segs=8, cap_top=True)
    # Cycle 9: second high-vis yellow/black chevron sleeve band wrapped along the cantilever arm
    _n_sl = 8
    for _k in range(_n_sl):
        _t0 = 0.12 + 0.86 * _k / _n_sl
        _t1 = 0.12 + 0.86 * (_k + 1) / _n_sl
        _qa = wp_a(arm_len * _t0, 0.0, y_arm)
        _qb = wp_a(arm_len * _t1, 0.0, y_arm)
        _emit_beam_3d(sc, _qa, _qb, 0.225, 0.255, "IndHazardYellow" if (_k % 2 == 0) else "IndHazardBlack", uv_scale=0.8)
    # reflective white tip cap on outer arm end
    _q_tip = wp_a(arm_len * 0.975, 0.0, y_arm)
    _emit_beam_3d(sc, wp_a(arm_len * 0.965, 0.0, y_arm), _q_tip, 0.24, 0.27, "IndTrimLight", uv_scale=0.8)

    # Overhead 3-lens signal head suspended from arm over approaching lanes
    lx_h = max(2.0, arm_len * 0.70)
    hpt = wp_a(lx_h, 0.0, 0.0)
    hx, hz = hpt[0], hpt[2]
    hb = y_arm - 1.22  # head bottom (>= max_road + 5.40 when over asphalt)
    ht = hb + 0.98
    # Hanger clamp from arm to head top
    _emit_oriented_box_fast(sc, hx, hz, yaw_face, -0.075, 0.075, -0.12, 0.04, ht - 0.02, y_arm + 0.10, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
    # White backing rim plate (behind housing)
    _emit_oriented_box_fast(sc, hx, hz, yaw_face, -0.285, 0.285, -0.17, -0.05, hb - 0.075, ht + 0.075, "IndTrimLight", uv_scale=1.0, skip_bottom=True)
    # Dark signal housing
    _emit_oriented_box_fast(sc, hx, hz, yaw_face, -0.215, 0.215, -0.08, 0.17, hb, ht, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    # Red / Amber / Green lenses (Ø 0.26 m) and sun hoods
    for yc, mat in ((ht - 0.185, "IndSignalRed"), (0.5 * (hb + ht), "IndSignalAmber"), (hb + 0.185, "IndSignalGreen")):
        _emit_oriented_box_fast(sc, hx, hz, yaw_face, -0.145, 0.145, 0.17, 0.205, yc - 0.145, yc + 0.145, mat, uv_scale=1.0, skip_bottom=True)
        _emit_oriented_box_fast(sc, hx, hz, yaw_face, -0.175, 0.175, 0.165, 0.34, yc + 0.13, yc + 0.175, "IndTrimDark", uv_scale=1.0, skip_bottom=True)

    # Pole-mounted secondary 3-lens head (repeater) at ~3.6m
    pb = gmin + 3.15
    pt_ = pb + 0.86
    _emit_oriented_box_fast(sc, wx, wz, yaw_face, -0.185, 0.185, 0.10, 0.31, pb, pt_, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    for yc, mat in ((pt_ - 0.17, "IndSignalRed"), (0.5 * (pb + pt_), "IndSignalAmber"), (pb + 0.17, "IndSignalGreen")):
        _emit_oriented_box_fast(sc, wx, wz, yaw_face, -0.12, 0.12, 0.31, 0.34, yc - 0.12, yc + 0.12, mat, uv_scale=1.0, skip_bottom=True)
    # Pedestrian signal + pushbutton box on pole
    _emit_oriented_box_fast(sc, wx, wz, yaw_face, -0.145, 0.145, 0.10, 0.29, gmin + 2.12, gmin + 2.68, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_face, -0.09, 0.09, 0.29, 0.32, gmin + 2.20, gmin + 2.58, "IndSignalGreen", uv_scale=1.0, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_face, -0.075, 0.075, 0.12, 0.26, gmin + 1.12, gmin + 1.40, "IndBollardYellow", uv_scale=1.0, skip_bottom=True)
    return True


def _place_junction_cantilevers(sc, jx, jz, qbbox, gt):
    """Place German cantilevered Ampel mast arms on the approaches of the signalized junction."""
    x0, x1, z0, z1 = qbbox
    ax = _junction_axes(gt, jx, jz)
    if ax is None:
        return []
    ux, uz, w1, vx, vz, w2 = ax
    hw1 = max(3.2, min(8.0, w1 * 0.5))
    hw2 = max(3.0, min(7.0, w2 * 0.5))
    placed = []
    bld_polys = gt.get("_bld_polys") or []
    # Approaches: travel directions ±u (road 1) and ±v (road 2)
    for (tx, tz, hw_road, other_hw, along_axis_u) in (
        (ux, uz, hw1, hw2, True),
        (-ux, -uz, hw1, hw2, True),
        (vx, vz, hw2, hw1, False),
        (-vx, -vz, hw2, hw1, False),
    ):
        # Right-hand shoulder normal for traffic travelling along (tx, tz): right = (-tz, tx)
        rnx, rnz = -tz, tx
        # Pole placed shortly before the junction on the right shoulder
        picked = None
        for before in (8.6, 6.8, 10.8, 5.4, 12.6):
            base_x = jx - tx * before
            base_z = jz - tz * before
            for extra in (1.1, 1.6, 2.3, 3.1, 4.0, 5.0, 6.2):
                sh_d = hw_road + extra
                qx = base_x + rnx * sh_d
                qz = base_z + rnz * sh_d
                if not (x0 + 2.0 <= qx <= x1 - 2.0 and z0 + 2.0 <= qz <= z1 - 2.0):
                    continue
                if sc.is_asphalt(qx, qz):
                    continue
                ok = True
                for ai in range(8):
                    ang = ai * math.tau / 8.0
                    for rr in (0.55, 1.05):
                        if sc.is_asphalt(qx + math.cos(ang) * rr, qz + math.sin(ang) * rr):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                if any(_poly_contains(qx, qz, p) or _dist_to_poly(qx, qz, p) < 1.8 for p in bld_polys):
                    continue
                # Arm extends left over the approaching lanes: left = (tz, -tx)
                arm_len = max(3.6, min(10.5, sh_d - other_hw * 0.12))
                # Check arm tip stays within block bbox
                tipx = qx + tz * arm_len
                tipz = qz - tx * arm_len
                if not (x0 + 1.0 <= tipx <= x1 - 1.0 and z0 + 1.0 <= tipz <= z1 - 1.0):
                    arm_len = max(2.6, min(arm_len, 8.0))
                picked = (qx, qz, arm_len)
                break
            if picked is not None:
                break
        if picked is None:
            continue
        qx, qz, arm_len = picked
        try:
            if _add_signal_cantilever(sc, qx, qz, tz, -tx, -tx, -tz, arm_len=arm_len):
                placed.append((round(qx, 1), round(qz, 1), round(arm_len, 1)))
        except Exception:
            pass
    return placed


def _add_rm_crossing(sc, cx, cz, yaw_deg, bar_len=3.8, span_len=8.2, style="zebra"):
    """Flush RM_* zebra / red cycle crossing centered at a crossing node.
    Local +X = road traffic axis (bar length along travel = bar_len), local +Y = pedestrian walk direction
    (bars repeat across the road over span_len). All quads subdivided & validated on live asphalt."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly):
        return (cx + lx * c - ly * s, cz - (lx * s + ly * c))

    def safe_quad(p0, p1, p2, p3, mat):
        pts_xz = [p0, p1, p2, p3]
        if not all(sc.is_asphalt(q[0], q[1]) for q in pts_xz):
            return False
        mid = (0.25 * (p0[0] + p1[0] + p2[0] + p3[0]), 0.25 * (p0[1] + p1[1] + p2[1] + p3[1]))
        if not sc.is_asphalt(mid[0], mid[1]):
            return False
        wpts = []
        for qx, qz in pts_xz:
            ry = float(sc.fsb.surface_y(qx, qz, mode="road"))
            gy = float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
            if ry + GT_LIFT_MAX - gy > 0.038:
                return False
            wpts.append((qx, max(ry + 0.016, gy + 0.006), qz))
        # Levitation Gate 6b also samples the 4 AABB corners + center on max_ground;
        # ensure fsb_min there stays within +0.045m of bot_y so gap <= 0.05m.
        xs_ = [q[0] for q in pts_xz]
        zs_ = [q[1] for q in pts_xz]
        lo_x, hi_x, lo_z, hi_z = min(xs_), max(xs_), min(zs_), max(zs_)
        bot_y = min(w[1] for w in wpts)
        for ax_, az_ in ((lo_x, lo_z), (lo_x, hi_z), (hi_x, lo_z), (hi_x, hi_z), (0.5 * (lo_x + hi_x), 0.5 * (lo_z + hi_z))):
            if float(sc.fsb.surface_y(ax_, az_, mode="max_ground")) < bot_y - 0.036:
                return False
        _quad_world(sc, wpts[0], wpts[1], wpts[2], wpts[3], mat, outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
        return True

    placed_q = 0
    if style == "cycle_red":
        # Brick-red cycle crossing strip 2.25 m wide along traffic axis, subdivided along pedestrian span
        strip_hw = 1.12
        n_seg = max(4, int(math.ceil(span_len / 1.4)))
        for k in range(n_seg):
            la = -span_len * 0.5 + span_len * k / n_seg
            lb = -span_len * 0.5 + span_len * (k + 1) / n_seg
            p0 = wp(-strip_hw, la); p1 = wp(strip_hw, la)
            p2 = wp(strip_hw, lb); p3 = wp(-strip_hw, lb)
            if safe_quad(p0, p1, p2, p3, "RM_CycleRed"):
                placed_q += 1
    else:
        bar_w = 0.50
        gap = 0.50
        pitch = bar_w + gap
        n_bars = max(3, int(span_len / pitch))
        start_y = -0.5 * (n_bars * pitch - gap)
        half_bar = bar_len * 0.5
        n_sub = max(2, int(math.ceil(bar_len / 1.1)))
        for b in range(n_bars):
            ya = start_y + b * pitch
            yb = ya + bar_w
            for sb in range(n_sub):
                xa = -half_bar + bar_len * sb / n_sub
                xb = -half_bar + bar_len * (sb + 1) / n_sub
                p0 = wp(xa, ya); p1 = wp(xb, ya)
                p2 = wp(xb, yb); p3 = wp(xa, yb)
                if safe_quad(p0, p1, p2, p3, "RM_WhiteLine"):
                    placed_q += 1
    return placed_q


def _add_glazed_canopy(sc, fr, uc, width=7.0, depth=3.4, y_base=None, y_top=None, accent="IndAccentBlue", sign_tex=None):
    L = float(fr["L"])
    u0 = max(0.5, uc - width * 0.5)
    u1 = min(L - 0.5, uc + width * 0.5)
    if u1 - u0 < 3.0:
        return False
    for u_chk in (u0, 0.5 * (u0 + u1), u1):
        for d_chk in (0.3, depth * 0.55, depth):
            pt = _face_pt(fr, u_chk, 0.0, d_chk)
            if sc.is_asphalt(pt[0], pt[2]):
                return False
    ys = []
    for u_chk in (u0, 0.5 * (u0 + u1), u1):
        for d_chk in (0.0, depth):
            pt = _face_pt(fr, u_chk, 0.0, d_chk)
            try:
                ys.append(float(sc.fsb.hgt_at(pt[0], pt[2])))
            except Exception:
                ys.append(float(sc.anchor_y))
    gmin, gmax = min(ys), max(ys)
    y_roof = (y_top if y_top is not None else gmax + 3.65)
    post_off = 0.22
    for uu in (u0 + post_off, u1 - post_off):
        pt = _face_pt(fr, uu, 0.0, depth - 0.22)
        px, pz = pt[0], pt[2]
        try:
            pgy = float(sc.fsb.hgt_at(px, pz))
        except Exception:
            pgy = gmax
        _cyl_world(sc, px, pz, pgy - 0.35, y_roof, 0.095, "IndPortalSteel", segs=8, cap_top=True)
    f0 = _face_pt(fr, u0, y_roof, depth)
    f1 = _face_pt(fr, u1, y_roof, depth)
    b0 = _face_pt(fr, u0, y_roof, 0.05)
    b1 = _face_pt(fr, u1, y_roof, 0.05)
    _emit_beam_3d(sc, f0, f1, 0.16, 0.28, accent, uv_scale=0.8)
    _emit_beam_3d(sc, f0, b0, 0.14, 0.24, "IndPortalSteel", uv_scale=0.8)
    _emit_beam_3d(sc, f1, b1, 0.14, 0.24, "IndPortalSteel", uv_scale=0.8)
    _quad_world(sc, _face_pt(fr, u0, y_roof + 0.16, 0.04), _face_pt(fr, u1, y_roof + 0.16, 0.04),
                _face_pt(fr, u1, y_roof + 0.16, depth), _face_pt(fr, u0, y_roof + 0.16, depth),
                "THA7WindowAtlasDE", outward_w=(0, 1, 0), uv_scale=0.45, force_up=True)
    _quad_world(sc, _face_pt(fr, u0, y_roof + 0.08, 0.04), _face_pt(fr, u1, y_roof + 0.08, 0.04),
                _face_pt(fr, u1, y_roof + 0.08, depth), _face_pt(fr, u0, y_roof + 0.08, depth),
                "IndPortalSteel", outward_w=(0, -1, 0), uv_scale=0.5)
    door_w = min(3.8, (u1 - u0) - 1.2)
    du0, du1 = uc - door_w * 0.5, uc + door_w * 0.5
    dy0, dy1 = gmax + 0.16, y_roof - 0.42
    _emit_face_quad_auto(sc, fr, du0 - 0.12, du1 + 0.12, dy0 - 0.08, dy1 + 0.12, 0.02, 0.22, "IndPortalSteel", uv_scale=0.5)
    _emit_face_front(sc, fr, du0, du1, dy0, dy1, 0.05, "THA7WindowAtlasDE", uv_scale=0.45)
    for dm in (-door_w * 0.25, 0.0, door_w * 0.25):
        _emit_face_front(sc, fr, uc + dm - 0.045, uc + dm + 0.045, dy0, dy1, 0.10, "IndPortalSteel", uv_scale=0.5)
    if sign_tex:
        _emit_face_uv(sc, fr, u0 + 0.35, u1 - 0.35, y_roof - 0.02, y_roof + 0.30, depth + 0.09, sign_tex)
    return True


def _add_semi_trailer(sc, cx, cz, yaw_deg, length=12.8, width=2.52, height=3.65, cab_color="IndTruckWhite", with_tractor=True, bud=None):
    """Parked logistics semi-trailer (or tractor+trailer) strictly on non-asphalt yard apron."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hl, hw = length * 0.5, width * 0.5
    for lx in (-hl - 0.5, -hl * 0.5, 0.0, hl * 0.5, hl + 0.5):
        for ly in (-hw - 0.4, 0.0, hw + 0.4):
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            if sc.is_asphalt(wx, wz):
                return False
    ys = []
    for lx in (-hl, 0.0, hl):
        for ly in (-hw, hw):
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            try:
                ys.append(float(sc.fsb.hgt_at(wx, wz)))
            except Exception:
                ys.append(float(sc.anchor_y))
    gmin, gmax = min(ys), max(ys)
    gy = gmax + 0.02
    box_x1 = hl - 0.25 if with_tractor else hl
    _emit_box_local(sc, cx, cz, yaw_deg, -hl, box_x1, -hw, hw, gy + 1.08, gy + height, cab_color, uv_scale=0.45, skip_bottom=True, skip_sides=False)
    _emit_box_local(sc, cx, cz, yaw_deg, -hl - 0.04, -hl + 0.06, -hw + 0.08, hw - 0.08, gy + 1.15, gy + height - 0.12, "IndTrimLight", uv_scale=0.8, skip_bottom=True)
    _emit_box_local(sc, cx, cz, yaw_deg, -hl + 0.4, box_x1 - 0.4, -hw - 0.025, hw + 0.025, gy + 1.35, gy + 1.85, "IndAccentBlue", uv_scale=0.8, skip_bottom=True, skip_sides=False)
    _emit_box_local(sc, cx, cz, yaw_deg, -hl + 0.2, box_x1 - 0.2, -hw + 0.25, hw - 0.25, gy + 0.88, gy + 1.10, "IndTruckDark", uv_scale=0.8, skip_bottom=True)
    _emit_box_local(sc, cx, cz, yaw_deg, -hl - 0.08, -hl + 0.06, -hw + 0.10, hw - 0.10, gy + 0.48, gy + 0.72, "IndTireBlack", uv_scale=1.0, skip_bottom=True)
    axles = [-hl + 1.7, -hl + 3.1, box_x1 - 2.1]
    if with_tractor:
        cab_x0, cab_x1 = box_x1 + 0.18, hl
        _emit_box_local(sc, cx, cz, yaw_deg, cab_x0, cab_x1, -hw + 0.04, hw - 0.04, gy + 0.95, gy + 3.05, "IndAccentRed", uv_scale=0.5, skip_bottom=True)
        _emit_box_local(sc, cx, cz, yaw_deg, cab_x1 - 0.05, cab_x1 + 0.04, -hw + 0.16, hw - 0.16, gy + 2.05, gy + 2.82, "THA7WindowAtlasDE", uv_scale=0.45, skip_bottom=True)
        axles.extend([box_x1 + 0.85, hl - 1.35])
    for ax in axles:
        for side in (-1.0, 1.0):
            wy_ = side * (hw - 0.12)
            wx = cx + ax * c - wy_ * s
            wz = cz - (ax * s + wy_ * c)
            try:
                lgy = float(sc.fsb.hgt_at(wx, wz))
            except Exception:
                lgy = gy - 0.02
            wcy = max(lgy + 0.44, gy - 0.04 + 0.44)
            _emit_box_local(sc, cx, cz, yaw_deg, ax - 0.45, ax + 0.45, wy_ - 0.16, wy_ + 0.16, wcy - 0.45, wcy + 0.45, "IndTireBlack", uv_scale=1.0, skip_bottom=True)
    for side in (-1.0, 1.0):
        ly_ = side * (hw - 0.55)
        _emit_box_local(sc, cx, cz, yaw_deg, box_x1 - 2.6, box_x1 - 2.44, ly_ - 0.07, ly_ + 0.07, gmin - 0.15, gy + 0.92, "IndTrimLight", uv_scale=1.0, skip_bottom=True)
    if bud is not None:
        bud[0] -= 140
    return True


def _add_artic_trailer(sc, cx, cz, yaw_deg, total_len=15.8, width=2.52, trailer_len=12.6, height=3.78, box_color="IndAccentYellow", cab_color="IndAccentRed", stripe_color="IndAccentRed", bud=None):
    """Cycle 7: grounded articulated DHL/logistics box semi-trailer (tractor + 12.6 m box trailer,
    total length ~15.8 m, yellow parcel box with red cab/stripe) backed cleanly to a dock door.
    Chassis/trailer/cab pitch smoothly along terrain slope (linear height profile between rear and front
    stations) so sloped aprons like SW Linde align properly while all 6 axles stay wheel_sink=0."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hl, hw = total_len * 0.5, width * 0.5
    for lx in (-hl - 0.5, -hl * 0.5, 0.0, hl * 0.5, hl + 0.5):
        for ly in (-hw - 0.4, 0.0, hw + 0.4):
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            if sc.is_asphalt(wx, wz):
                return False
    # centerline terrain profile at rear, mid, front (for smooth chassis pitch alignment)
    y_st = []
    for lx in (-hl, -hl * 0.35, 0.0, hl * 0.35, hl):
        wx = cx + lx * c
        wz = cz - lx * s
        try:
            y_st.append(float(sc.fsb.hgt_at(wx, wz)))
        except Exception:
            y_st.append(float(sc.anchor_y))
    d_rear = y_st[0]
    d_front = y_st[-1]
    d_mid = y_st[2]
    def y_c(lx):
        t_ = max(0.0, min(1.0, (lx + hl) / max(1e-6, 2.0 * hl)))
        if t_ <= 0.5:
            return d_rear + (d_mid - d_rear) * (t_ / 0.5)
        return d_mid + (d_front - d_mid) * ((t_ - 0.5) / 0.5)

    def pbox(lx0, lx1, ly0, ly1, dy0, dy1, mat, uv_scale=0.8, skip_bottom=True):
        """Pitched shared-vertex oriented box aligned to terrain slope along local X."""
        yl0 = y_c(lx0) + dy0 + 0.02
        yr0 = y_c(lx1) + dy0 + 0.02
        yl1 = y_c(lx0) + dy1 + 0.02
        yr1 = y_c(lx1) + dy1 + 0.02
        def lp_(lx, ly, y):
            wx_ = cx + lx * c - ly * s
            wz_ = cz - (lx * s + ly * c)
            p = sc.to_local(wx_, float(y), wz_)
            return sc.mesh.add_vert(p[0], p[1], p[2])
        v000 = lp_(lx0, ly0, yl0); v100 = lp_(lx1, ly0, yr0); v110 = lp_(lx1, ly1, yr0); v010 = lp_(lx0, ly1, yl0)
        v001 = lp_(lx0, ly0, yl1); v101 = lp_(lx1, ly0, yr1); v111 = lp_(lx1, ly1, yr1); v011 = lp_(lx0, ly1, yl1)
        dx_ = abs(lx1 - lx0) * uv_scale
        dy_ = abs(ly1 - ly0) * uv_scale
        dz_ = abs(dy1 - dy0) * uv_scale
        def q_(idxs, uw, vh):
            sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)], smooth=False)
        q_((v001, v101, v111, v011), dx_, dy_)
        if not skip_bottom:
            q_((v000, v010, v110, v100), dx_, dy_)
        q_((v000, v100, v101, v001), dx_, dz_)
        q_((v110, v010, v011, v111), dx_, dz_)
        q_((v010, v000, v001, v011), dy_, dz_)
        q_((v100, v110, v111, v101), dy_, dz_)

    gmin, gmax = min(y_st), max(y_st)
    gy = gmax + 0.02
    # trailer box occupies [-hl, box_x1]; tractor cab ahead of it
    box_x1 = -hl + trailer_len
    pbox(-hl, box_x1, -hw, hw, 1.10, height, box_color, uv_scale=0.45, skip_bottom=True)
    # rear door frame + white/light rear reveal
    pbox(-hl - 0.04, -hl + 0.06, -hw + 0.08, hw - 0.08, 1.18, height - 0.14, "IndTrimLight", uv_scale=0.8, skip_bottom=True)
    # red logistics stripe along lower trailer sides (DHL parcel look)
    pbox(-hl + 0.35, box_x1 - 0.35, -hw - 0.025, hw + 0.025, 1.38, 1.92, stripe_color, uv_scale=0.8, skip_bottom=True)
    # dark chassis rail + rear bumper
    pbox(-hl + 0.2, box_x1 - 0.15, -hw + 0.25, hw - 0.25, 0.86, 1.12, "IndTruckDark", uv_scale=0.8, skip_bottom=True)
    pbox(-hl - 0.08, -hl + 0.06, -hw + 0.10, hw - 0.10, 0.46, 0.72, "IndTireBlack", uv_scale=1.0, skip_bottom=True)
    # tractor cab with roof fairing, windshield, front bumper
    cab_x0, cab_x1 = box_x1 + 0.18, hl
    pbox(cab_x0, cab_x1, -hw + 0.05, hw - 0.05, 0.95, 2.92, cab_color, uv_scale=0.5, skip_bottom=True)
    pbox(cab_x0 + 0.25, cab_x1 - 0.18, -hw + 0.12, hw - 0.12, 2.92, 3.34, cab_color, uv_scale=0.5, skip_bottom=True)
    pbox(cab_x1 - 0.08, cab_x1 + 0.05, -hw + 0.18, hw - 0.18, 2.08, 2.80, "THA7WindowAtlasDE", uv_scale=0.45, skip_bottom=True)
    # gray/white parcel-livery side panel stripe on cab door + chassis skirt
    pbox(cab_x0 + 0.18, cab_x1 - 0.20, -hw + 0.12, hw - 0.12, 0.50, 0.96, "IndTruckDark", uv_scale=0.8, skip_bottom=True)
    axles = [-hl + 1.7, -hl + 3.15, box_x1 - 2.25, box_x1 - 1.25]
    # tractor steering + drive axles
    axles.extend([box_x1 + 0.80, hl - 1.45])
    for ax in axles:
        for side in (-1.0, 1.0):
            wy_ = side * (hw - 0.12)
            wx = cx + ax * c - wy_ * s
            wz = cz - (ax * s + wy_ * c)
            try:
                lgy = float(sc.fsb.hgt_at(wx, wz))
            except Exception:
                lgy = y_c(ax) - 0.02 + 0.02
            # grounded wheel contact: bottom within ~0.01 m of local terrain
            wcy = lgy + 0.45
            _emit_box_local(sc, cx, cz, yaw_deg, ax - 0.45, ax + 0.45, wy_ - 0.16, wy_ + 0.16, wcy - 0.45, wcy + 0.45, "IndTireBlack", uv_scale=1.0, skip_bottom=True)
    # landing legs under front of trailer (grounded to local terrain at leg station)
    for side in (-1.0, 1.0):
        ly_ = side * (hw - 0.55)
        lx_l = box_x1 - 2.52
        wy_w = cx + lx_l * c - ly_ * s
        wz_w = cz - (lx_l * s + ly_ * c)
        try:
            leg_gy = float(sc.fsb.hgt_at(wy_w, wz_w))
        except Exception:
            leg_gy = gmin
        _emit_box_local(sc, cx, cz, yaw_deg, lx_l - 0.08, lx_l + 0.08, ly_ - 0.07, ly_ + 0.07, leg_gy - 0.15, y_c(lx_l) + 0.94, "IndTrimLight", uv_scale=1.0, skip_bottom=True)
    if bud is not None:
        bud[0] -= 170
    return True


def _add_dock_ramp(sc, fr, uc, dw=2.95, length=1.55, dock_y=None):
    """Concrete/steel dock leveler ramp + yellow safety edge extending from dock door."""
    for t in (0.25, 0.65, 1.0):
        for du in (-dw * 0.55, 0.0, dw * 0.55):
            pt = _face_pt(fr, uc + du, 0.0, length * t)
            if sc.is_asphalt(pt[0], pt[2]):
                return False
    ys = [_face_pt(fr, uc, 0.0, d) for d in (0.2, length)]
    gmin = min(float(sc.fsb.hgt_at(p[0], p[2])) for p in ys)
    gmax = max(float(sc.fsb.hgt_at(p[0], p[2])) for p in ys)
    h_top = dock_y if dock_y is not None else gmax + 1.15
    h_bot = gmin + 0.04
    p_t0l = _face_pt(fr, uc - dw * 0.5, h_top, 0.12)
    p_t0r = _face_pt(fr, uc + dw * 0.5, h_top, 0.12)
    p_t1r = _face_pt(fr, uc + dw * 0.5, h_bot, length)
    p_t1l = _face_pt(fr, uc - dw * 0.5, h_bot, length)
    _quad_world(sc, p_t0l, p_t0r, p_t1r, p_t1l, "IndRampConcrete", outward_w=(0, 1, 0), uv_scale=0.6, force_up=True)
    p_ye0 = _face_pt(fr, uc - dw * 0.5, h_top + 0.015, 0.12)
    p_ye1 = _face_pt(fr, uc - dw * 0.5 + 0.16, h_top + 0.015, 0.12)
    p_ye2 = _face_pt(fr, uc - dw * 0.5 + 0.16, h_bot + 0.015, length)
    p_ye3 = _face_pt(fr, uc - dw * 0.5, h_bot + 0.015, length)
    _quad_world(sc, p_ye0, p_ye1, p_ye2, p_ye3, "IndBollardYellow", outward_w=(0, 1, 0), uv_scale=0.8, force_up=True)
    p_ye0 = _face_pt(fr, uc + dw * 0.5 - 0.16, h_top + 0.015, 0.12)
    p_ye1 = _face_pt(fr, uc + dw * 0.5, h_top + 0.015, 0.12)
    p_ye2 = _face_pt(fr, uc + dw * 0.5, h_bot + 0.015, length)
    p_ye3 = _face_pt(fr, uc + dw * 0.5 - 0.16, h_bot + 0.015, length)
    _quad_world(sc, p_ye0, p_ye1, p_ye2, p_ye3, "IndBollardYellow", outward_w=(0, 1, 0), uv_scale=0.8, force_up=True)
    ux, uz = float(fr["ux"]), float(fr["uz"])
    _quad_world(sc, _face_pt(fr, uc - dw * 0.5, gmin - 0.15, 0.12), _face_pt(fr, uc - dw * 0.5, gmin - 0.15, length),
                _face_pt(fr, uc - dw * 0.5, h_top, 0.12), _face_pt(fr, uc - dw * 0.5, h_bot, length),
                "IndRampConcrete", outward_w=(-ux, 0, -uz), uv_scale=0.6)
    _quad_world(sc, _face_pt(fr, uc + dw * 0.5, gmin - 0.15, 0.12), _face_pt(fr, uc + dw * 0.5, gmin - 0.15, length),
                _face_pt(fr, uc + dw * 0.5, h_top, 0.12), _face_pt(fr, uc + dw * 0.5, h_bot, length),
                "IndRampConcrete", outward_w=(ux, 0, uz), uv_scale=0.6)
    return True


def _add_yard_fence(sc, p0, p1, height=2.25, n_posts=None, bld_polys=None):
    """Galvanized industrial security perimeter fence with posts, top/mid/bottom rails and angled top arm.
    Fast bbox-prefiltered building clearance check + shared-vertex posts for low vertex cost."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 4.0:
        return False
    ux, uz = dx / L, dz / L
    px_n, pz_n = -uz, ux
    # Prefilter nearby building polygons by expanded bbox
    near_polys = []
    if bld_polys:
        sx0 = min(p0[0], p1[0]) - 3.0
        sx1 = max(p0[0], p1[0]) + 3.0
        sz0 = min(p0[1], p1[1]) - 3.0
        sz1 = max(p0[1], p1[1]) + 3.0
        for poly in bld_polys:
            pxs = [q[0] for q in poly]
            pzs = [q[1] for q in poly]
            if max(pxs) < sx0 or min(pxs) > sx1 or max(pzs) < sz0 or min(pzs) > sz1:
                continue
            near_polys.append(poly)
    n_chk = max(6, int(L / 0.8))
    for k in range(n_chk + 1):
        t = k / float(n_chk)
        qx = p0[0] + dx * t
        qz = p0[1] + dz * t
        for off in (-0.40, 0.0, 0.40):
            cx_ = qx + px_n * off
            cz_ = qz + pz_n * off
            if sc.is_asphalt(cx_, cz_):
                return False
            for poly in near_polys:
                if _dist_to_poly(cx_, cz_, poly) < 0.85:
                    return False
    if n_posts is None:
        n_posts = max(2, int(round(L / 8.5)) + 1)
    posts = []
    for i in range(n_posts):
        t = i / float(max(1, n_posts - 1))
        px, pz = p0[0] + dx * t, p0[1] + dz * t
        try:
            gy = float(sc.fsb.hgt_at(px, pz))
        except Exception:
            gy = float(sc.anchor_y)
        posts.append((px, pz, gy))
        _emit_oriented_box_fast(sc, px, pz, 0.0, -0.06, 0.06, -0.06, 0.06, gy - 0.35, gy + height + 0.08, "IndFenceSteel", uv_scale=1.0, skip_bottom=True)
    for i in range(len(posts) - 1):
        a = posts[i]
        b = posts[i + 1]
        for h in (height, height * 0.42):
            _emit_beam_3d(sc, (a[0], a[2] + h, a[1]), (b[0], b[2] + h, b[1]), 0.045, 0.065, "IndFenceSteel", uv_scale=1.0)
        _emit_beam_3d(sc, (a[0], a[2] + height, a[1]), (b[0], b[2] + height + 0.38, b[1]), 0.032, 0.032, "IndFenceSteel", uv_scale=1.0)
    return True


def _yard_fence_line_ok(sc, p0, p1, qbbox, bld_polys=None):
    """Read-only mirror of _add_yard_fence clearance validation."""
    x0, x1, z0, z1 = qbbox
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 4.0:
        return False
    if not all(x0 + 1.2 <= q[0] <= x1 - 1.2 and z0 + 1.2 <= q[1] <= z1 - 1.2 for q in (p0, p1)):
        return False
    ux, uz = dx / L, dz / L
    px_n, pz_n = -uz, ux
    near_polys = []
    if bld_polys:
        sx0 = min(p0[0], p1[0]) - 3.0
        sx1 = max(p0[0], p1[0]) + 3.0
        sz0 = min(p0[1], p1[1]) - 3.0
        sz1 = max(p0[1], p1[1]) + 3.0
        for poly in bld_polys:
            pxs = [q[0] for q in poly]
            pzs = [q[1] for q in poly]
            if max(pxs) < sx0 or min(pxs) > sx1 or max(pzs) < sz0 or min(pzs) > sz1:
                continue
            near_polys.append(poly)
    n_chk = max(6, int(L / 0.8))
    for k in range(n_chk + 1):
        t = k / float(n_chk)
        qx = p0[0] + dx * t
        qz = p0[1] + dz * t
        for off in (-0.40, 0.0, 0.40):
            cx_ = qx + px_n * off
            cz_ = qz + pz_n * off
            if sc.is_asphalt(cx_, cz_):
                return False
            for poly in near_polys:
                if _dist_to_poly(cx_, cz_, poly) < 0.85:
                    return False
    return True


def _add_security_booth(sc, wx, wz, yaw_deg, text=None, bg=(16, 58, 128), fg=(245, 245, 240)):
    """Compact 2.7 x 1.5 m industrial security gate booth: concrete pad, white cladding,
    dark glazing band with corner mullions, overhang roof, twin-sided brand fascia (existing texture key)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly, y):
        return (wx + lx * c - ly * s, float(y), wz - (lx * s + ly * c))

    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=1.5))
    except Exception:
        gmin = float(sc.anchor_y)
    # safety: reject if cabin footprint touches asphalt
    for lx in (-1.38, 0.0, 1.38):
        for ly in (-0.76, 0.0, 0.76):
            pt = wp(lx, ly, 0.0)
            if sc.is_asphalt(pt[0], pt[2]):
                return False
    # concrete pad
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.44, 1.44, -0.82, 0.82, gmin - 0.30, gmin + 0.08, "concrete_conc", uv_scale=0.8, skip_bottom=True)
    # lower cladding + glass band + upper cladding
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.26, 1.26, -0.66, 0.66, gmin + 0.08, gmin + 1.02, "IndCladWhite", uv_scale=0.6, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.275, 1.275, -0.675, 0.675, gmin + 1.02, gmin + 1.74, "THA7WindowAtlasDE", uv_scale=0.5, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.26, 1.26, -0.66, 0.66, gmin + 1.74, gmin + 2.12, "IndCladWhite", uv_scale=0.6, skip_bottom=True)
    # corner mullions on glass band
    for sx in (-1.24, 1.16):
        for sy in (-0.69, 0.61):
            _emit_oriented_box_fast(sc, wx, wz, yaw_deg, sx, sx + 0.08, sy, sy + 0.08, gmin + 0.99, gmin + 1.77, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    # roof overhang slab + sign cabinet fascia
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.36, 1.36, -0.74, 0.74, gmin + 2.12, gmin + 2.27, "IndTrimDark", uv_scale=0.8, skip_bottom=False)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.30, 1.30, -0.70, 0.70, gmin + 2.27, gmin + 2.66, "IndSignDark", uv_scale=0.5, skip_bottom=True)
    # twin-sided brand fascia (reuse existing key)
    if text:
        try:
            key = _brand_sign_tex(sc, text, bg_rgb=bg, fg_rgb=fg)
        except Exception:
            key = None
        if key:
            _emit_oriented_quad_uv(sc, wx, wz, yaw_deg, -1.22, 1.22, 0.712, gmin + 2.32, gmin + 2.61, key, face_sign=1.0)
            _emit_oriented_quad_uv(sc, wx, wz, yaw_deg, -1.22, 1.22, -0.712, gmin + 2.32, gmin + 2.61, key, face_sign=-1.0)
    # collision box if conservative OBB clear of asphalt
    if not _obb_hits_asphalt(sc, wx, wz, 2.9, 1.7, yaw_deg):
        sc.register_collision_box(f"{sc.name}_secbooth_{int(wx)}_{int(wz)}", "gatehouse", wx, wz, 2.7, 1.5, yaw_deg, gmin, 2.66)
    return True


def _add_service_pen(sc, corners, qbbox, gate_side_idx, bld_polys=None):
    """Cycle 9: lightweight closed secondary yard sub-pen (4 fence spans, one split around a 4.2 m
    service gate with twin posts + red/white boom) -- ~450 verts, no booth/apron."""
    x0, x1, z0, z1 = qbbox
    side_info = []
    for i in range(4):
        p0 = corners[i]
        p1 = corners[(i + 1) % 4]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < 8.0:
            return None
        if not _yard_fence_line_ok(sc, p0, p1, qbbox, bld_polys):
            return None
        side_info.append((L, p0, p1))
    Lg, g0, g1 = side_info[gate_side_idx]
    if Lg < 14.0:
        return None
    ux, uz = (g1[0] - g0[0]) / Lg, (g1[1] - g0[1]) / Lg
    nx_, nz_ = -uz, ux
    gc = (0.5 * (g0[0] + g1[0]), 0.5 * (g0[1] + g1[1]))
    gap_half = 2.1
    ga = (gc[0] - ux * gap_half, gc[1] - uz * gap_half)
    gb = (gc[0] + ux * gap_half, gc[1] + uz * gap_half)
    if not _yard_fence_line_ok(sc, g0, ga, qbbox, bld_polys):
        return None
    if not _yard_fence_line_ok(sc, gb, g1, qbbox, bld_polys):
        return None
    for pt in (ga, gb):
        for ox in (-0.18, 0.0, 0.18):
            for oz in (-0.18, 0.0, 0.18):
                if sc.is_asphalt(pt[0] + ox, pt[1] + oz):
                    return None
    snap0 = _snap_scene(sc)
    prev_nv = len(sc.mesh.verts)
    n_spans = 0
    for i, (L, p0, p1) in enumerate(side_info):
        segs = [(p0, ga), (gb, p1)] if i == gate_side_idx else [(p0, p1)]
        for sa, sb in segs:
            Ls = math.hypot(sb[0] - sa[0], sb[1] - sa[1])
            if Ls < 3.0:
                continue
            if not _yard_fence_line_ok(sc, sa, sb, qbbox, bld_polys):
                _rollback_scene(sc, snap0)
                return None
            if _add_yard_fence(sc, sa, sb, height=2.05, bld_polys=bld_polys):
                n_spans += 1
            else:
                _rollback_scene(sc, snap0)
                return None
    # gate posts + short service boom (3.4 m)
    g0y = float(sc.fsb.hgt_at(ga[0], ga[1])) if True else 0.0
    g1y = float(sc.fsb.hgt_at(gb[0], gb[1])) if True else 0.0
    for pt, gy_ in ((ga, g0y), (gb, g1y)):
        _emit_box_world_fast(sc, pt[0] - 0.06, pt[0] + 0.06, gy_ - 0.35, gy_ + 2.15, pt[1] - 0.06, pt[1] + 0.06, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
        _emit_box_world_fast(sc, pt[0] - 0.075, pt[0] + 0.075, gy_ + 2.15, gy_ + 2.25, pt[1] - 0.075, pt[1] + 0.075, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    by0, by1 = g0y + 1.02, g1y + 1.02
    span_b = 3.6
    for dist in (3.6, 3.2, 2.8):
        ok_d = True
        for kk in range(8):
            dd = 0.12 + (dist - 0.12) * kk / 7.0
            if sc.is_asphalt(ga[0] + ux * dd, ga[1] + uz * dd):
                ok_d = False
                break
        if ok_d:
            span_b = dist
            break
    nb = 4
    for k in range(nb):
        t0, t1 = k / float(nb), (k + 1) / float(nb)
        pa = (ga[0] + ux * 0.08 + ux * span_b * t0, by0 + (by1 - by0) * t0, ga[1] + uz * 0.08 + uz * span_b * t0)
        pb = (ga[0] + ux * 0.08 + ux * span_b * t1, by0 + (by1 - by0) * t1, ga[1] + uz * 0.08 + uz * span_b * t1)
        _emit_beam_3d(sc, pa, pb, 0.075, 0.125, "IndAccentRed" if (k % 2 == 0) else "IndCladWhite", uv_scale=0.8)
    return {"spans": n_spans, "gate": (round(gc[0], 1), round(gc[1], 1)), "verts": len(sc.mesh.verts) - prev_nv}


def _add_perimeter_loop(sc, corners, qbbox, gate_side_idx, booth_pos, booth_text, booth_bg, booth_fg, bld_polys=None):
    """Cycle 6: closed rectangular galvanized perimeter security loop with:
    - 4 sides of continuous fence (gate side split around 6.4 m sliding gate opening),
    - 2 heavy gate posts, twin sliding gate leaves parked open along the fence,
    - red/white barrier boom pivoted across the gate opening,
    - compact security booth with brand fascia near the gate.
    All 4 sides + gate segments pre-validated before any geometry is emitted."""
    x0, x1, z0, z1 = qbbox
    # pre-validate all 4 sides
    side_info = []
    for i in range(4):
        p0 = corners[i]
        p1 = corners[(i + 1) % 4]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if not _yard_fence_line_ok(sc, p0, p1, qbbox, bld_polys):
            return None
        side_info.append((L, p0, p1))
    Lg, g0, g1 = side_info[gate_side_idx]
    if Lg < 18.0:
        return None
    ux, uz = (g1[0] - g0[0]) / Lg, (g1[1] - g0[1]) / Lg
    nx_, nz_ = -uz, ux
    gc = (0.5 * (g0[0] + g1[0]), 0.5 * (g0[1] + g1[1]))
    gap_half = 3.2
    ga = (gc[0] - ux * gap_half, gc[1] - uz * gap_half)
    gb = (gc[0] + ux * gap_half, gc[1] + uz * gap_half)
    if not _yard_fence_line_ok(sc, g0, ga, qbbox, bld_polys):
        return None
    if not _yard_fence_line_ok(sc, gb, g1, qbbox, bld_polys):
        return None
    # gate posts: verify 0.2m ring clear of asphalt
    for pt in (ga, gb):
        for ox in (-0.22, 0.0, 0.22):
            for oz in (-0.22, 0.0, 0.22):
                if sc.is_asphalt(pt[0] + ox, pt[1] + oz):
                    return None
    snap0 = _snap_scene(sc)
    prev_nv = len(sc.mesh.verts)
    n_spans = 0
    loop_spans = []
    # 1) fence segments (5)
    for i, (L, p0, p1) in enumerate(side_info):
        if i == gate_side_idx:
            segs = [(p0, ga), (gb, p1)]
        else:
            segs = [(p0, p1)]
        for sa, sb in segs:
            Ls = math.hypot(sb[0] - sa[0], sb[1] - sa[1])
            if Ls < 4.0:
                continue
            if not _yard_fence_line_ok(sc, sa, sb, qbbox, bld_polys):
                _rollback_scene(sc, snap0)
                return None
            if _add_yard_fence(sc, sa, sb, height=2.25, bld_polys=bld_polys):
                n_spans += 1
                loop_spans.append((0.5 * (sa[0] + sb[0]), 0.5 * (sa[1] + sb[1])))
            else:
                _rollback_scene(sc, snap0)
                return None
    # 2) gate posts (galvanized 0.15m posts with dark caps)
    for pt in (ga, gb):
        try:
            gy = float(sc.fsb.hgt_at(pt[0], pt[1]))
        except Exception:
            gy = float(sc.anchor_y)
        _emit_box_world_fast(sc, pt[0] - 0.075, pt[0] + 0.075, gy - 0.35, gy + 2.45, pt[1] - 0.075, pt[1] + 0.075, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
        _emit_box_world_fast(sc, pt[0] - 0.095, pt[0] + 0.095, gy + 2.45, gy + 2.56, pt[1] - 0.095, pt[1] + 0.095, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
        # Cycle 14: taller, bolder yellow/black hazard sleeves on BOTH gate posts (6 x 0.24 m bands + yellow collar)
        for _kb in range(6):
            _yb0 = gy + 0.22 + 0.24 * _kb
            _emit_box_world_fast(sc, pt[0] - 0.105, pt[0] + 0.105, _yb0, _yb0 + 0.24, pt[1] - 0.105, pt[1] + 0.105,
                                 "IndHazardYellow" if (_kb % 2 == 0) else "IndHazardBlack", uv_scale=1.0, skip_bottom=True)
        _emit_box_world_fast(sc, pt[0] - 0.10, pt[0] + 0.10, gy + 2.20, gy + 2.43, pt[1] - 0.10, pt[1] + 0.10, "IndHazardYellow", uv_scale=1.0, skip_bottom=True)
    # 3) sliding gate leaves parked open along the fence line (offset 0.26 m inside yard clearance)
    leaf_len = 2.85
    off_lat = 0.26
    for base, dir_s in ((ga, -1.0), (gb, 1.0)):
        a = (base[0] + dir_s * ux * 0.28 + nx_ * off_lat, base[1] + dir_s * uz * 0.28 + nz_ * off_lat)
        b = (a[0] + dir_s * ux * leaf_len, a[1] + dir_s * uz * leaf_len)
        try:
            gya = float(sc.fsb.hgt_at(a[0], a[1]))
            gyb = float(sc.fsb.hgt_at(b[0], b[1]))
        except Exception:
            gya = gyb = float(sc.anchor_y)
        ym_a = max(gya, gyb) + 0.02
        ym_b = max(gya, gyb) + 0.02
        # top / mid / bottom horizontal rails
        for h_off, w_r, h_r in ((0.24, 0.06, 0.08), (1.08, 0.045, 0.06), (1.92, 0.07, 0.09)):
            _emit_beam_3d(sc, (a[0], ym_a + h_off, a[1]), (b[0], ym_b + h_off, b[1]), w_r, h_r, "IndFenceSteel", uv_scale=1.0)
        # vertical pickets (4 including end stiles)
        for k in range(4):
            t = k / 3.0
            qx = a[0] + (b[0] - a[0]) * t
            qz = a[1] + (b[1] - a[1]) * t
            qy = ym_a + (ym_b - ym_a) * t
            _emit_beam_3d(sc, (qx, qy + 0.08, qz), (qx, qy + 2.08, qz), 0.06, 0.06, "IndFenceSteel", uv_scale=1.0)
        # diagonal brace
        _emit_beam_3d(sc, (a[0], ym_a + 0.28, a[1]), (b[0], ym_b + 1.90, b[1]), 0.045, 0.05, "IndFenceSteel", uv_scale=1.0)
    # 4) red/white barrier boom pivoted on gate post ga across the gate opening (height ~1.12 m)
    try:
        g0y = float(sc.fsb.hgt_at(ga[0], ga[1]))
        g1y = float(sc.fsb.hgt_at(gb[0], gb[1]))
    except Exception:
        g0y = g1y = float(sc.anchor_y)
    boom_y0 = g0y + 1.12
    boom_y1 = g1y + 1.12
    # longest clear boom reach from ga (strictly off asphalt + inside block)
    span_b = 0.0
    for dist in (5.6, 5.2, 4.8, 4.4, 4.0, 3.4, 2.8, 2.2):
        ok_d = True
        for kk in range(12):
            dd = 0.12 + (dist - 0.12) * kk / 11.0
            for off_b in (-0.16, 0.0, 0.16):
                bx_ = ga[0] + ux * dd - nx_ * off_b
                bz_ = ga[1] + uz * dd - nz_ * off_b
                if (not (x0 + 1.0 <= bx_ <= x1 - 1.0 and z0 + 1.0 <= bz_ <= z1 - 1.0)) or sc.is_asphalt(bx_, bz_):
                    ok_d = False
                    break
            if not ok_d:
                break
        if ok_d:
            span_b = dist
            break
    # pivot housing on post ga
    _emit_box_world_fast(sc, ga[0] - 0.15, ga[0] + 0.15, g0y + 0.90, g0y + 1.34, ga[1] - 0.15, ga[1] + 0.15, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
    if span_b >= 2.2:
        n_boom = 6
        bx_a = (ga[0] + ux * 0.10, ga[1] + uz * 0.10)
        for k in range(n_boom):
            t0 = k / float(n_boom)
            t1 = (k + 1) / float(n_boom)
            pa = (bx_a[0] + ux * span_b * t0, boom_y0 + (boom_y1 - boom_y0) * t0, bx_a[1] + uz * span_b * t0)
            pb = (bx_a[0] + ux * span_b * t1, boom_y0 + (boom_y1 - boom_y0) * t1, bx_a[1] + uz * span_b * t1)
            bmat = "IndAccentRed" if (k % 2 == 0) else "IndCladWhite"
            _emit_beam_3d(sc, pa, pb, 0.085, 0.14, bmat, uv_scale=0.8)
    # 5a) Cycle 7: smooth flush concrete gate entrance apron + yellow/black threshold hazard markings
    # Strictly off-asphalt, off-building, audit levitation <= 0.05 m on every vertex/bbox corner/center.
    def _gsurf(px_, pz_):
        """Cycle 14: live FSB ground surface (max of terrain + ground triangles) so apron/paint/curbs
        sit ON TOP of raised paving/verge banks (NE gate yard side rises +0.26 m) instead of under them."""
        try:
            h_ = float(sc.fsb.hgt_at(px_, pz_))
        except Exception:
            h_ = float(sc.anchor_y)
        try:
            s_ = float(sc.fsb.surface_y(px_, pz_, mode="max_ground"))
            if math.isfinite(s_):
                return max(h_, s_)
        except Exception:
            pass
        return h_

    def _add_gate_apron():
        best_ap = None
        for u_half in (3.4, 3.0, 2.6, 2.2):
            for v_lo, v_hi in ((-3.2, 1.0), (-2.6, 1.0), (-2.0, 1.0), (-2.4, 0.4), (-1.8, 0.8), (-1.6, 1.2), (-2.2, 0.2), (-3.4, -0.4), (-1.8, 2.2), (-1.2, 1.2), (-3.2, -0.22), (-2.6, -0.22), (-2.0, -0.22), (-1.4, -0.22)):
                nu = max(3, int(round(2.0 * u_half / 1.05)))
                nv = max(2, int(round((v_hi - v_lo) / 1.0)))
                ok_ap = True
                pts_s = []
                for iu in range(nu + 1):
                    u_ = -u_half + 2.0 * u_half * iu / nu
                    for iv in range(nv + 1):
                        v_ = v_lo + (v_hi - v_lo) * iv / nv
                        px_ = gc[0] + ux * u_ + nx_ * v_
                        pz_ = gc[1] + uz * u_ + nz_ * v_
                        if not (x0 + 1.4 <= px_ <= x1 - 1.4 and z0 + 1.4 <= pz_ <= z1 - 1.4):
                            ok_ap = False
                            break
                        if sc.is_asphalt(px_, pz_):
                            ok_ap = False
                            break
                        if math.hypot(px_ - booth_pos[0], pz_ - booth_pos[1]) < 1.12:
                            ok_ap = False
                            break
                        pts_s.append((px_, pz_))
                    if not ok_ap:
                        break
                if not ok_ap:
                    continue
                # prefiltered building distance check on all grid nodes
                if bld_polys:
                    near_b = []
                    for pp in bld_polys:
                        pxs_ = [q[0] for q in pp]
                        pzs_ = [q[1] for q in pp]
                        if max(pxs_) < gc[0] - u_half - 8 or min(pxs_) > gc[0] + u_half + 8 or max(pzs_) < gc[1] - 8 - abs(v_lo) - abs(v_hi) or min(pzs_) > gc[1] + 8:
                            continue
                        near_b.append(pp)
                    for px_, pz_ in pts_s:
                        for pp in near_b:
                            if _dist_to_poly(px_, pz_, pp) < 0.90:
                                ok_ap = False
                                break
                        if not ok_ap:
                            break
                if not ok_ap:
                    continue
                # audit-exact terrain sample points: grid + bbox corners + center + edge midpoints
                xs_s = [q[0] for q in pts_s]
                zs_s = [q[1] for q in pts_s]
                lo_x, hi_x, lo_z, hi_z = min(xs_s), max(xs_s), min(zs_s), max(zs_s)
                chk = pts_s + [(lo_x, lo_z), (lo_x, hi_z), (hi_x, lo_z), (hi_x, hi_z), (0.5 * (lo_x + hi_x), 0.5 * (lo_z + hi_z)),
                               (lo_x, 0.5 * (lo_z + hi_z)), (hi_x, 0.5 * (lo_z + hi_z)), (0.5 * (lo_x + hi_x), lo_z), (0.5 * (lo_x + hi_x), hi_z)]
                try:
                    mg_vals = [float(sc.fsb.surface_y(q[0], q[1], mode="max_ground")) for q in chk]
                    hg_vals = [float(sc.fsb.hgt_at(q[0], q[1])) for q in pts_s]
                except Exception:
                    mg_vals = [float(sc.anchor_y)]
                    hg_vals = [float(sc.anchor_y)]
                mg_min = min(mg_vals)
                span_y = max(hg_vals) - min(hg_vals)
                if span_y > 1.65:
                    continue
                best_ap = (u_half, v_lo, v_hi, nu, nv, mg_min)
                break
            if best_ap:
                break
        if best_ap is None:
            return False
        u_half, v_lo, v_hi, nu, nv, _ = best_ap
        if os.environ.get("KS084_DBG_FACES"):
            print(f"[DBGAP] {booth_text} gc=({gc[0]:.1f},{gc[1]:.1f}) u_half={u_half} v=[{v_lo:.2f},{v_hi:.2f}] nu={nu} nv={nv}")
        nd = sc.to_local
        yg = []
        for iu in range(nu + 1):
            row = []
            u_ = -u_half + 2.0 * u_half * iu / nu
            for iv in range(nv + 1):
                v_ = v_lo + (v_hi - v_lo) * iv / nv
                px_ = gc[0] + ux * u_ + nx_ * v_
                pz_ = gc[1] + uz * u_ + nz_ * v_
                row.append(_gsurf(px_, pz_))
            yg.append(row)
        top_idx = [[0] * (nv + 1) for _ in range(nu + 1)]
        bot_idx = [[0] * (nv + 1) for _ in range(nu + 1)]
        for iu in range(nu + 1):
            u_ = -u_half + 2.0 * u_half * iu / nu
            for iv in range(nv + 1):
                v_ = v_lo + (v_hi - v_lo) * iv / nv
                px_ = gc[0] + ux * u_ + nx_ * v_
                pz_ = gc[1] + uz * u_ + nz_ * v_
                top_idx[iu][iv] = sc.mesh.add_vert(*nd(px_, yg[iu][iv] + 0.034, pz_))
                bot_idx[iu][iv] = sc.mesh.add_vert(*nd(px_, yg[iu][iv] - 0.075, pz_))

        def _emit_ap_quad(ids, mat, want_up=True):
            pw = [nd(*(gc[0] + ux * (-u_half + 2.0 * u_half * 0) + 0.0), 0, 0)] if False else None
            pts_l = [sc.mesh.verts[k] for k in ids]
            e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
            e2 = (pts_l[3][0] - pts_l[0][0], pts_l[3][1] - pts_l[0][1], pts_l[3][2] - pts_l[0][2])
            # cross(e1,e2).z in blender local (x E, y N, z Up)
            nz_l = e1[0] * e2[1] - e1[1] * e2[0]
            if (want_up and nz_l < 0.0) or ((not want_up) and nz_l > 0.0):
                ids = [ids[0], ids[3], ids[2], ids[1]]
                pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
            # planar world-meter UVs
            pts_w = [(p[0] + sc.anchor_x, -p[1] + sc.anchor_z) for p in pts_l]
            uvs = [(q[0] * 0.55, q[1] * 0.55) for q in pts_w]
            sc.mesh.add_face(ids, mat, uvs=uvs, smooth=False)

        for iu in range(nu):
            for iv in range(nv):
                _emit_ap_quad([top_idx[iu][iv], top_idx[iu + 1][iv], top_idx[iu + 1][iv + 1], top_idx[iu][iv + 1]], "cobble_cool_de", want_up=True)
                _emit_ap_quad([bot_idx[iu][iv], bot_idx[iu][iv + 1], bot_idx[iu + 1][iv + 1], bot_idx[iu + 1][iv]], "concrete_conc", want_up=False)
        # perimeter vertical skirt faces
        for iu in range(nu):
            for iv in (0, nv):
                pts_l = [sc.mesh.verts[k] for k in (top_idx[iu][iv], top_idx[iu + 1][iv], bot_idx[iu + 1][iv], bot_idx[iu][iv])]
                sc.mesh.add_face([top_idx[iu][iv], top_idx[iu + 1][iv], bot_idx[iu + 1][iv], bot_idx[iu][iv]], "concrete_conc",
                                 uvs=[(0, 0), (0.8, 0), (0.8, 0.12), (0, 0.12)], smooth=False)
        for iv in range(nv):
            for iu in (0, nu):
                sc.mesh.add_face([top_idx[iu][iv], top_idx[iu][iv + 1], bot_idx[iu][iv + 1], bot_idx[iu][iv]], "concrete_conc",
                                 uvs=[(0, 0), (0.8, 0), (0.8, 0.12), (0, 0.12)], smooth=False)
        # Cycle 9: yellow/black threshold hazard stripes oriented PERPENDICULAR to travel (travel along v):
        # each band spans full gate width u and is separated along v, segmented across u <=0.85 m.
        n_st = 7
        u0s, u1s = -min(2.8, u_half - 0.25), min(2.8, u_half - 0.25)
        vbar0 = v_lo + 0.18
        vbar1 = vbar0 + 0.42
        v0s = vbar1 + 0.14
        v1s = v_hi - 0.14
        if os.environ.get("KS084_DBG_FACES"):
            print(f"[DBGAP]   stripes u=[{u0s:.2f},{u1s:.2f}] v=[{v0s:.2f},{v1s:.2f}] n_st={n_st}")
        if v1s - v0s >= 1.6 and u1s - u0s >= 1.6:
            n_seg_u = max(2, int(math.ceil((u1s - u0s) / 0.85)))
            band_v = (v1s - v0s) / n_st
            for k_b in range(n_st):
                va = v0s + band_v * k_b
                vb = va + band_v
                mat_h = "IndHazardYellow" if (k_b % 2 == 0) else "IndHazardBlack"
                for su in range(n_seg_u):
                    ua = u0s + (u1s - u0s) * su / n_seg_u
                    ub = u0s + (u1s - u0s) * (su + 1) / n_seg_u
                    qpts = []
                    ok_q = True
                    for uu, vv in ((ua, va), (ub, va), (ub, vb), (ua, vb)):
                        px_ = gc[0] + ux * uu + nx_ * vv
                        pz_ = gc[1] + uz * uu + nz_ * vv
                        if sc.is_asphalt(px_, pz_):
                            ok_q = False
                            break
                        gy_ = _gsurf(px_, pz_)
                        qpts.append((px_, gy_ + 0.052, pz_))
                    if not ok_q:
                        continue
                    _quad_world(sc, qpts[0], qpts[1], qpts[2], qpts[3], mat_h, outward_w=(0, 1, 0), uv_scale=0.8, force_up=True)
        # bright white Haltlinie holding bar across the gate entrance on the flush apron
        vh0 = vbar0
        vh1 = vbar1
        if (u1s - u0s) >= 1.6:
            n_hseg = max(2, int(math.ceil((u1s - u0s) / 0.9)))
            for k_h in range(n_hseg):
                ha = u0s + (u1s - u0s) * k_h / n_hseg
                hb = u0s + (u1s - u0s) * (k_h + 1) / n_hseg
                qpts = []
                ok_q = True
                for uu, vv in ((ha, vh0), (hb, vh0), (hb, vh1), (ha, vh1)):
                    px_ = gc[0] + ux * uu + nx_ * vv
                    pz_ = gc[1] + uz * uu + nz_ * vv
                    if sc.is_asphalt(px_, pz_):
                        ok_q = False
                        break
                    gy_ = _gsurf(px_, pz_)
                    qpts.append((px_, gy_ + 0.050, pz_))
                if not ok_q:
                    continue
                _quad_world(sc, qpts[0], qpts[1], qpts[2], qpts[3], "RM_WhiteLine", outward_w=(0, 1, 0), uv_scale=0.8, force_up=True)
        # Cycle 10/11: lateral-readability yellow/black edge hazard bands along both apron side borders
        # (alternating full edge blocks segmented along travel v <= 0.85 m; deeper RAL-style yellow reads in sun)
        if (u1s - u0s) >= 1.6 and (v1s - v0s) >= 1.6:
            n_ev = max(2, int(math.ceil((v1s - v0s) / 0.85)))
            edge_m = 0.82
            for _side_e, ua_e, ub_e in ((-1.0, max(-u_half + 0.14, u0s - edge_m), u0s),
                                        (1.0, u1s, min(u_half - 0.14, u1s + edge_m))):
                if ub_e - ua_e < 0.32:
                    continue
                for k_e in range(n_ev):
                    va_e = v0s + (v1s - v0s) * k_e / n_ev
                    vb_e = v0s + (v1s - v0s) * (k_e + 1) / n_ev
                    mat_e = "IndHazardYellow" if (k_e % 2 == 0) else "IndHazardBlack"
                    qpts = []
                    ok_q = True
                    for uu, vv in ((ua_e, va_e), (ub_e, va_e), (ub_e, vb_e), (ua_e, vb_e)):
                        px_ = gc[0] + ux * uu + nx_ * vv
                        pz_ = gc[1] + uz * uu + nz_ * vv
                        if sc.is_asphalt(px_, pz_):
                            ok_q = False
                            break
                        gy_ = _gsurf(px_, pz_)
                        qpts.append((px_, gy_ + 0.055, pz_))
                    if not ok_q:
                        continue
                    _quad_world(sc, qpts[0], qpts[1], qpts[2], qpts[3], mat_e, outward_w=(0, 1, 0), uv_scale=0.8, force_up=True)
        # Cycle 9: low granite border curbs framing the flush gate apron (off-asphalt, grounded below terrain)
        def _terr(px_, pz_):
            return _gsurf(px_, pz_)
        curb_w = 0.16
        n_curb = 0
        # long edges along u at v_lo+0.08 and v_hi-0.08 (split into <=2.4 m chunks)
        for v_c in (v_lo + 0.09, v_hi - 0.09):
            n_ch = max(2, int(math.ceil((2.0 * u_half - 0.2) / 2.4)))
            for k_c in range(n_ch):
                ua_, ub_ = -u_half + 0.1 + (2.0 * u_half - 0.2) * k_c / n_ch, -u_half + 0.1 + (2.0 * u_half - 0.2) * (k_c + 1) / n_ch
                pts_c = [gc[0] + ux * uu + nx_ * v_c for uu in (ua_, ub_)]
                pzs_c = [gc[1] + uz * uu + nz_ * v_c for uu in (ua_, ub_)]
                if any(sc.is_asphalt(qx, qz) for qx, qz in zip(pts_c, pzs_c)):
                    continue
                g1, g2 = _terr(pts_c[0], pzs_c[0]), _terr(pts_c[1], pzs_c[1])
                if abs(g1 - g2) > 0.09:
                    continue
                gm_c = min(g1, g2)
                _emit_oriented_box_fast(sc, 0.5 * (pts_c[0] + pts_c[1]), 0.5 * (pzs_c[0] + pzs_c[1]),
                                        math.degrees(math.atan2(-(pzs_c[1] - pzs_c[0]), pts_c[1] - pts_c[0])),
                                        -(ub_ - ua_) * 0.5, (ub_ - ua_) * 0.5, -curb_w * 0.5, curb_w * 0.5,
                                        gm_c - 0.22, gm_c + 0.105, "granite_de", uv_scale=0.8, skip_bottom=True)
                n_curb += 1
        # short side edges along v at u=-u_half+0.08 and u=+u_half-0.08
        for u_c in (-u_half + 0.09, u_half - 0.09):
            n_ch = max(1, int(math.ceil((v_hi - v_lo - 0.2) / 2.2)))
            for k_c in range(n_ch):
                va_, vb_ = v_lo + 0.1 + (v_hi - v_lo - 0.2) * k_c / n_ch, v_lo + 0.1 + (v_hi - v_lo - 0.2) * (k_c + 1) / n_ch
                pts_c = [gc[0] + ux * u_c + nx_ * vv for vv in (va_, vb_)]
                pzs_c = [gc[1] + uz * u_c + nz_ * vv for vv in (va_, vb_)]
                if any(sc.is_asphalt(qx, qz) for qx, qz in zip(pts_c, pzs_c)):
                    continue
                g1, g2 = _terr(pts_c[0], pzs_c[0]), _terr(pts_c[1], pzs_c[1])
                if abs(g1 - g2) > 0.09:
                    continue
                gm_c = min(g1, g2)
                _emit_oriented_box_fast(sc, 0.5 * (pts_c[0] + pts_c[1]), 0.5 * (pzs_c[0] + pzs_c[1]),
                                        math.degrees(math.atan2(-(pzs_c[1] - pzs_c[0]), pts_c[1] - pts_c[0])),
                                        -(vb_ - va_) * 0.5, (vb_ - va_) * 0.5, -curb_w * 0.5, curb_w * 0.5,
                                        gm_c - 0.22, gm_c + 0.105, "granite_de", uv_scale=0.8, skip_bottom=True)
                n_curb += 1
        return True
    apron_ok = False
    try:
        apron_ok = _add_gate_apron()
    except Exception as _e_ap:
        print(f"[KS-084] apron err: {_e_ap}")
        apron_ok = False
    # 5a2) Cycle 14: high-visibility yellow/black banded safety bollards flanking the gate opening
    _n_gb = 0
    for _bu in (-(gap_half + 0.85), (gap_half + 0.85)):
        for _bv in (-0.20, 0.55):
            if _n_gb >= 2:
                break
            _bx = gc[0] + ux * _bu + nx_ * _bv
            _bz = gc[1] + uz * _bu + nz_ * _bv
            if not (x0 + 1.6 <= _bx <= x1 - 1.6 and z0 + 1.6 <= _bz <= z1 - 1.6):
                continue
            if math.hypot(_bx - booth_pos[0], _bz - booth_pos[1]) < 1.55:
                continue
            _ok_b = True
            for _ox in (-0.30, 0.0, 0.30):
                for _oz in (-0.30, 0.0, 0.30):
                    if sc.is_asphalt(_bx + _ox, _bz + _oz):
                        _ok_b = False
            if not _ok_b:
                continue
            _gby = _gsurf(_bx, _bz)
            _by = _gby - 0.25
            _emit_box_world_fast(sc, _bx - 0.12, _bx + 0.12, _by, _by + 0.47, _bz - 0.12, _bz + 0.12, "IndHazardYellow", uv_scale=1.0, skip_bottom=True)
            _by += 0.47
            for _bh_seg, _bm_seg in ((0.22, "IndHazardBlack"), (0.24, "IndHazardYellow"), (0.24, "IndHazardBlack"), (0.24, "IndHazardYellow")):
                _emit_box_world_fast(sc, _bx - 0.12, _bx + 0.12, _by, _by + _bh_seg, _bz - 0.12, _bz + 0.12, _bm_seg, uv_scale=1.0, skip_bottom=True)
                _by += _bh_seg
            _emit_box_world_fast(sc, _bx - 0.16, _bx + 0.16, _by, _by + 0.08, _bz - 0.16, _bz + 0.16, "IndHazardYellow", uv_scale=1.0, skip_bottom=True)
            _n_gb += 1
    # 5b) compact security booth
    booth_yaw = math.degrees(math.atan2(-uz, ux))
    booth_ok = _add_security_booth(sc, booth_pos[0], booth_pos[1], booth_yaw, text=booth_text, bg=booth_bg, fg=booth_fg)
    if os.environ.get("KS084_DBG_FACES"):
        print(f"[DBGA] loop booth={booth_text} gc=({gc[0]:.1f},{gc[1]:.1f}) gate_side={gate_side_idx} apron={apron_ok} booth_ok={booth_ok} verts={len(sc.mesh.verts) - prev_nv}")
    return {
        "spans": n_spans,
        "span_mids": loop_spans,
        "gate": (round(gc[0], 1), round(gc[1], 1)),
        "booth": (round(booth_pos[0], 1), round(booth_pos[1], 1)) if booth_ok else None,
        "apron": apron_ok,
        "verts": len(sc.mesh.verts) - prev_nv,
    }


def _add_yard_light(sc, wx, wz, yaw_deg=90.0, height=7.8):
    """Industrial yard LED floodlight pole (galvanized mast + twin floodlight heads + warning collar)."""
    if sc.is_asphalt(wx, wz):
        return False
    for ai in range(6):
        ang = ai * math.tau / 6.0
        if sc.is_asphalt(wx + math.cos(ang) * 0.55, wz + math.sin(ang) * 0.55):
            return False
    if sc.is_asphalt(wx + 0.6, wz) or sc.is_asphalt(wx - 0.6, wz):
        return False
    try:
        gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5))
    except Exception:
        gmin = float(sc.anchor_y)
    lx_l, ly_l = wx - sc.anchor_x, -(wz - sc.anchor_z)
    z_bot = gmin - 0.35 - sc.anchor_y
    z_top = gmin + height - sc.anchor_y
    sc.mesh.add_cylinder_world(lx_l, ly_l, z_bot, z_top, 0.085, "GalvSteelDE", segs=8, cap_top=True)
    _cyl_world(sc, wx, wz, gmin - 0.25, gmin + 0.55, 0.125, "IndBollardYellow", segs=8, cap_top=False)
    _cyl_world(sc, wx, wz, gmin + 0.55, gmin + 0.76, 0.130, "IndTrimDark", segs=8, cap_top=False)
    # Crossbar + twin tilted floodlight housings with bright lenses
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.58, 0.58, -0.06, 0.06, gmin + height - 0.10, gmin + height + 0.06, "GalvSteelDE", uv_scale=1.0, skip_bottom=True)
    for ox in (-0.38, 0.38):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, ox - 0.21, ox + 0.21, -0.17, 0.14, gmin + height + 0.02, gmin + height + 0.36, "IndTrimDark", uv_scale=1.0, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, ox - 0.17, ox + 0.17, 0.14, 0.20, gmin + height + 0.06, gmin + height + 0.32, "IndYardLight", uv_scale=1.0, skip_bottom=True)
    return True


def _add_curb_corner_arc(sc, pts, existing_curb_pts=None):
    """Smooth radial granite Hochbordstein corner return at an industrial junction.
    Emitted via mapkit add_curb_ribbon (smooth_road_edge_y), then strictly audit-validated
    (all verts off asphalt, no welding to existing curb components, curb smoothness ok)."""
    if len(pts) < 3:
        return False
    # Check all points + small margin clear of asphalt, bounds, buildings, existing curb verts
    for px, pz in pts:
        if not (6802.5 <= px <= 7797.5 and -3497.5 <= pz <= -2402.5):
            return False
        if sc.is_asphalt(px, pz):
            return False
        for ox, oz in ((0.28, 0), (-0.28, 0), (0, 0.28), (0, -0.28), (0.20, 0.20), (-0.20, 0.20), (0.20, -0.20), (-0.20, -0.20)):
            if sc.is_asphalt(px + ox, pz + oz):
                return False
        for poly in gt_cache.get("bld_polys", ()):
            if _dist_to_poly(px, pz, poly) < 1.1:
                return False
    # Check segment midpoints too (no chord cutting into asphalt)
    for i in range(len(pts) - 1):
        mx = 0.5 * (pts[i][0] + pts[i + 1][0])
        mz = 0.5 * (pts[i][1] + pts[i + 1][1])
        if sc.is_asphalt(mx, mz):
            return False
    if existing_curb_pts:
        for px, pz in pts:
            for ex, ez in existing_curb_pts:
                if (px - ex) ** 2 + (pz - ez) ** 2 < 0.55 ** 2:
                    return False
    try:
        ys_g = [float(sc.fsb.surface_y(px, pz, mode="max_ground")) for px, pz in pts]
    except Exception:
        return False
    if max(ys_g) - min(ys_g) > 0.42:
        return False
    s0 = _snap_scene(sc)
    try:
        sc.add_curb_ribbon(pts, curb_h=0.12, width=0.18, skirt_depth=0.55, style="granite_de", guard_asphalt=True)
        bad = 0
        for fi in range(s0["nf"], len(sc.mesh.faces)):
            for vi in sc.mesh.faces[fi]:
                lx, ly, lz = sc.mesh.verts[vi]
                wx = lx + sc.anchor_x
                wz = -ly + sc.anchor_z
                if sc.is_asphalt(wx, wz):
                    bad += 1
                    break
            if bad:
                break
        if bad or not _curb_smooth_audit_ok(sc, s0):
            _rollback_scene(sc, s0)
            return False
        return True
    except Exception:
        _rollback_scene(sc, s0)
        return False


def _trace_corner_curb(sc, jx, jz, r_min=2.2, r_max=11.0, min_span_deg=28.0):
    """Trace the live asphalt boundary around a junction at 4-degree resolution, find a smooth
    non-asphalt corner pocket, and emit a radial granite Hochbordstein corner return hugging it."""
    step_deg = 4
    n_ang = 360 // step_deg
    radii = []
    for k in range(n_ang):
        ang = math.radians(k * step_deg)
        dx, dz = math.cos(ang), math.sin(ang)
        # walk outward from r_min to find first non-asphalt point + 0.55 m curb margin
        found = None
        for ri in range(int((r_max - r_min) / 0.35) + 1):
            rr = r_min + ri * 0.35
            if not sc.is_asphalt(jx + dx * rr, jz + dz * rr):
                # verify next 1.2m stays non-asphalt
                if all(not sc.is_asphalt(jx + dx * (rr + e_), jz + dz * (rr + e_)) for e_ in (0.4, 0.8, 1.2)):
                    found = rr
                break
        radii.append(found)
    # Find longest contiguous angular run where radius is found and >= r_min + 0.4
    best_run = []
    cur = []
    for k in range(n_ang * 2):
        v = radii[k % n_ang]
        if v is not None and v >= r_min + 0.35 and v <= r_max - 0.6:
            cur.append(k)
            if len(cur) > len(best_run) and len(cur) <= n_ang:
                best_run = list(cur)
        else:
            cur = []
    if len(best_run) * step_deg < min_span_deg:
        return False, []
    # Take a centered sub-run (max 70 deg) to form a clean corner return arc
    max_k = min(len(best_run), int(70 / step_deg))
    start_i = (len(best_run) - max_k) // 2
    run = best_run[start_i:start_i + max_k]
    raw_pts = []
    for k in run:
        ang = math.radians((k % n_ang) * step_deg)
        rr = radii[k % n_ang] + 0.62
        raw_pts.append((jx + math.cos(ang) * rr, jz + math.sin(ang) * rr))
    if len(raw_pts) < 5:
        return False, []
    # Sub-sample every 2 steps (~8 deg) for clean smooth polyline
    pts = raw_pts[::2]
    if (raw_pts[-1][0] - pts[-1][0]) ** 2 + (raw_pts[-1][1] - pts[-1][1]) ** 2 > 0.01:
        pts.append(raw_pts[-1])
    # Apply light smoothing to remove radial jitter (preserve endpoints slightly inward)
    for _ in range(2):
        sm = [pts[0]]
        for i in range(1, len(pts) - 1):
            sm.append((0.25 * pts[i - 1][0] + 0.5 * pts[i][0] + 0.25 * pts[i + 1][0],
                       0.25 * pts[i - 1][1] + 0.5 * pts[i][1] + 0.25 * pts[i + 1][1]))
        sm.append(pts[-1])
        pts = sm
    arc_len = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    if arc_len < 2.6:
        return False, []
    return True if _add_curb_corner_arc(sc, pts, existing_curb_pts=None) else False, pts


gt_cache = {}
_CANTI_POLES = []


def _add_exterior_stair_shaft(sc, bh, bld, st):
    """Exterior galvanized/dark-steel stair/elevator shaft + vertical glazing strip + roof plant
    on the tall high-bay tower tRF4."""
    faces_sel, _all = _select_faces(bh, max_faces=4)
    if not faces_sel:
        return False
    fr = faces_sel[0][1]
    L = float(fr["L"])
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    u0, u1 = 1.2, min(L - 1.2, 4.6)
    for u_chk in (u0, 0.5 * (u0 + u1), u1):
        for d_chk in (0.4, 1.5):
            pt = _face_pt(fr, u_chk, 0.0, d_chk)
            if sc.is_asphalt(pt[0], pt[2]):
                return False
    ys = [float(sc.fsb.hgt_at(*_face_pt(fr, u_chk, 0.0, 1.2)[::2])) for u_chk in (u0, u1)]
    gmin = min(ys)
    d_out = 1.25
    _emit_face_quad_auto(sc, fr, u0, u1, gmin - 0.4, yt + 1.15, 0.02, d_out, "IndCladWhite", uv_scale=0.55)
    yy = gmin + 3.0
    while yy < yt + 0.5:
        _emit_face_quad_auto(sc, fr, u0 - 0.08, u1 + 0.08, yy, yy + 0.24, d_out - 0.02, d_out + 0.08, "IndPortalSteel", uv_scale=0.7)
        yy += 3.3
    for uu in (u0, u1 - 0.18):
        _emit_face_quad_auto(sc, fr, uu, uu + 0.18, gmin - 0.4, yt + 1.15, d_out - 0.02, d_out + 0.07, "IndPortalSteel", uv_scale=0.7)
    gu0, gu1 = u1 + 0.35, min(L - 0.8, u1 + 1.95)
    if gu1 - gu0 > 0.9:
        _window_band(sc, fr, gu0, gu1, yb + 1.2, yt - 0.5, 1, frame_mat="IndPortalSteel", sill_mat="IndPortalSteel", deep=True)
        for fl in range(1, bh.floors):
            yfl = yb + fl * bh.floor_h
            if yb + 1.3 < yfl < yt - 0.6:
                _emit_face_front(sc, fr, gu0, gu1, yfl - 0.06, yfl + 0.06, 0.21, "IndPortalSteel", uv_scale=0.5)
    return True


def _add_hero_office_glazing(sc, bh, bld, st):
    """Extra deep floor-to-ceiling curtain-wall glazing + dark spandrel bands + glazed entrance canopy
    on office landmarks tRCY, tRZp."""
    faces_sel, _all = _select_faces(bh, max_faces=6)
    yb = float(bh.plinth_top_y)
    c = _poly_centroid(bh.footprint)
    gmin = float(sc.fsb.hgt_at(c[0], c[1]))
    for _, fr in faces_sel[:3]:
        L = float(fr["L"])
        if L < 6.0:
            continue
        for fl in range(1, bh.floors):
            yb_fl = yb + fl * bh.floor_h
            _emit_face_quad_auto(sc, fr, 0.55, L - 0.55, yb_fl - 0.10, yb_fl + 0.34, 0.02, 0.18, "IndTrimDark", uv_scale=0.6)
    fr0 = faces_sel[0][1]
    L0 = float(fr0["L"])
    try:
        skey = _brand_sign_tex(sc, st.get("sign") or "EMPFANG", bg_rgb=st.get("sign_bg", (18, 52, 124)), fg_rgb=st.get("sign_fg", (246, 247, 250)))
    except Exception:
        skey = None
    _add_glazed_canopy(sc, fr0, L0 * 0.5, width=min(7.5, L0 * 0.42), depth=2.95, accent=st.get("accent", "IndAccentBlue"), sign_tex=skey)
    return True


# ----------------------------------------------------------------------------
# Sidewalk, painted RM markings, trees, layout planning
# ----------------------------------------------------------------------------
def _rm_safe_quad(sc, p0, p1, p2, p3, mat="RM_WhiteLine"):
    """Flush RM_* decal quad on live asphalt with exact audit lift & gap validation."""
    pts_xz = (p0, p1, p2, p3)
    if not all(sc.is_asphalt(q[0], q[1]) for q in pts_xz):
        return False
    mid = (0.25 * sum(q[0] for q in pts_xz), 0.25 * sum(q[1] for q in pts_xz))
    if not sc.is_asphalt(mid[0], mid[1]):
        return False
    try:
        wpts = []
        for qx, qz in pts_xz:
            ry = float(sc.fsb.surface_y(qx, qz, mode="road"))
            gy = float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
            lift = ry + 0.020 - gy
            if lift > 0.038 or lift < -0.08:
                return False
            wpts.append((qx, ry + 0.020, qz))
        ryc = float(sc.fsb.surface_y(mid[0], mid[1], mode="road"))
        gyc = float(sc.fsb.surface_y(mid[0], mid[1], mode="max_ground"))
        if ryc + 0.020 - gyc > 0.038:
            return False
        xs_ = [q[0] for q in wpts]; ys_ = [q[1] for q in wpts]; zs_ = [q[2] for q in wpts]
        lo_x, hi_x, lo_z, hi_z = min(xs_), max(xs_), min(zs_), max(zs_)
        span_xz = max(hi_x - lo_x, hi_z - lo_z)
        bot_y = min(ys_)
        samples = [(q[0], q[2]) for q in wpts] + [
            (lo_x, lo_z), (lo_x, hi_z), (hi_x, lo_z), (hi_x, hi_z),
            (0.5 * (lo_x + hi_x), 0.5 * (lo_z + hi_z)),
        ]
        fsb_min = min(float(sc.fsb.surface_y(qx, qz, mode="max_ground")) for qx, qz in samples)
        gap = bot_y - fsb_min
        if span_xz <= 8.0:
            if gap > 0.038 or gap < -0.12:
                return False
        else:
            if gap > 0.038:
                return False
        _quad_world(sc, wpts[0], wpts[1], wpts[2], wpts[3], mat, outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
        return True
    except Exception:
        return False


def _rm_quad_ok(sc, p0, p1, p2, p3):
    """Read-only mirror of _rm_safe_quad validation (no geometry emitted)."""
    pts_xz = (p0, p1, p2, p3)
    if not all(sc.is_asphalt(q[0], q[1]) for q in pts_xz):
        return False
    mid = (0.25 * sum(q[0] for q in pts_xz), 0.25 * sum(q[1] for q in pts_xz))
    if not sc.is_asphalt(mid[0], mid[1]):
        return False
    try:
        wpts = []
        for qx, qz in pts_xz:
            ry = float(sc.fsb.surface_y(qx, qz, mode="road"))
            gy = float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
            lift = ry + 0.020 - gy
            if lift > 0.038 or lift < -0.08:
                return False
            wpts.append((qx, ry + 0.020, qz))
        ryc = float(sc.fsb.surface_y(mid[0], mid[1], mode="road"))
        gyc = float(sc.fsb.surface_y(mid[0], mid[1], mode="max_ground"))
        if ryc + 0.020 - gyc > 0.038:
            return False
        xs_ = [q[0] for q in wpts]; ys_ = [q[1] for q in wpts]; zs_ = [q[2] for q in wpts]
        lo_x, hi_x, lo_z, hi_z = min(xs_), max(xs_), min(zs_), max(zs_)
        span_xz = max(hi_x - lo_x, hi_z - lo_z)
        bot_y = min(ys_)
        samples = [(q[0], q[2]) for q in wpts] + [
            (lo_x, lo_z), (lo_x, hi_z), (hi_x, lo_z), (hi_x, hi_z),
            (0.5 * (lo_x + hi_x), 0.5 * (lo_z + hi_z)),
        ]
        fsb_min = min(float(sc.fsb.surface_y(qx, qz, mode="max_ground")) for qx, qz in samples)
        gap = bot_y - fsb_min
        if span_xz <= 8.0:
            if gap > 0.038 or gap < -0.12:
                return False
        else:
            if gap > 0.038:
                return False
        return True
    except Exception:
        return False


def _rm_arrow_quads(cx, cz, yaw_deg, shaft_len=2.45, head_len=1.18, shaft_w=0.42, head_w=1.16, step=0.58, head_steps=3):
    """Trapezoid lane arrow split into short <=0.58 m terrain-hugging quads (Cycle 6)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly):
        return (cx + lx * c - ly * s, cz - (lx * s + ly * c))

    total = shaft_len + head_len
    x0 = -0.5 * total
    xm = x0 + shaft_len
    x_end = 0.5 * total
    xs = [x0]
    n_sh = max(1, int(math.ceil(shaft_len / max(0.2, step))))
    for k in range(1, n_sh + 1):
        xs.append(x0 + shaft_len * k / n_sh)
    for k in range(1, max(1, int(head_steps)) + 1):
        xs.append(xm + head_len * k / max(1, int(head_steps)))

    def half_w(x):
        if x <= xm + 1e-9:
            return shaft_w * 0.5
        return head_w * 0.5 * max(0.0, (x_end - x) / max(0.05, head_len))

    quads = []
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        wa, wb = half_w(xa), half_w(xb)
        if wa <= 1e-5 and wb <= 1e-5:
            continue
        quads.append((wp(xa, -wa), wp(xb, -wb), wp(xb, wb), wp(xa, wa)))
    return quads


def _add_rm_arrow(sc, cx, cz, yaw_deg, shaft_len=2.45, head_len=1.18, shaft_w=0.42, head_w=1.16, mat="RM_WhiteLine"):
    """Cycle 6: subdivided terrain-conforming directional arrow (7 shared-station trapezoid quads <=0.58 m)
    so every quad passes strict audit lift/gap validation on crowned/sloped junction asphalt."""
    placed = 0
    for j, (p0, p1, p2, p3) in enumerate(_rm_arrow_quads(cx, cz, yaw_deg, shaft_len, head_len, shaft_w, head_w)):
        if _rm_safe_quad(sc, p0, p1, p2, p3, mat):
            placed += 1
    return placed


def _stop_line_quads(cx, cz, yaw_deg, lane_w=3.1, line_w=0.42):
    """Shared-station stop-bar (Haltlinie) quads <=1.15 m chunks."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly):
        return (cx + lx * c - ly * s, cz - (lx * s + ly * c))

    n_seg = max(2, int(math.ceil(lane_w / 1.15)))
    qs = []
    for k in range(n_seg):
        ya = -lane_w * 0.5 + lane_w * k / n_seg
        yb = -lane_w * 0.5 + lane_w * (k + 1) / n_seg
        qs.append((wp(-line_w * 0.5, ya), wp(line_w * 0.5, ya), wp(line_w * 0.5, yb), wp(-line_w * 0.5, yb)))
    return qs


def _add_stop_line(sc, cx, cz, yaw_deg, lane_w=3.1, line_w=0.42, mat="RM_WhiteLine"):
    """German thick Haltlinie (stop bar) perpendicular to travel, tiled in 1.15m chunks."""
    placed = 0
    for (p0, p1, p2, p3) in _stop_line_quads(cx, cz, yaw_deg, lane_w, line_w):
        if _rm_safe_quad(sc, p0, p1, p2, p3, mat):
            placed += 1
    return placed


_STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _add_stvo_sign_fixed(sc, pos_xz, yaw, code="Z205", height=2.2):
    """Real-proportion German StVO sign on grounded galvanized post with dark backing and atlas face.
    Fixes mapkit props clamp elevation bug (clamps placed at exact local plate height, 0 levitation)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    height = float(height)
    gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - sc.anchor_y
    z_g = gmin - sc.anchor_y
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = _STVO_UV[code]
    plate_cy = height - 0.40
    plate_cz = z_g + plate_cy
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d = 0.025
    back_d = 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    for dz in (-0.16, 0.16):
        wy_c = gmin + plate_cy + dz
        _emit_oriented_box_fast(sc, wx, wz, float(yaw), -0.035, 0.035, -0.035, 0.035, wy_c - 0.02, wy_c + 0.02, "GalvSteelDE", uv_scale=1.0)
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def _find_stvo_spot(sc, gt, tx, tz, qbbox, yaw_deg=0.0, rmax=18.0, plate_hw=0.42):
    """Radial scan for StVO sign post with oriented plate footprint clearance off asphalt."""
    x0, x1, z0, z1 = qbbox
    bld_polys = gt.get("_bld_polys") or []
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)      # Blender local XY facing
    rx, ry = fy, -fx                           # tangent
    for ring in range(0, int(rmax) + 1):
        cands = [(0.0, 0.0)] if ring == 0 else [
            (math.cos(ai * math.tau / 12.0 + ring * 0.41) * ring,
             math.sin(ai * math.tau / 12.0 + ring * 0.41) * ring) for ai in range(12)
        ]
        for ox, oz in cands:
            sx, sz = tx + ox, tz + oz
            if not (x0 + 1.6 <= sx <= x1 - 1.6 and z0 + 1.6 <= sz <= z1 - 1.6):
                continue
            if sc.is_asphalt(sx, sz):
                continue
            ok = True
            # oriented plate footprint: local (lx_pl, ly_pl) -> world (sx+lx, sz-ly)
            for lx_p in (-plate_hw, -plate_hw * 0.5, 0.0, plate_hw * 0.5, plate_hw):
                for ly_p in (-0.14, 0.0, 0.14, 0.26):
                    qlx = fx * 0.02 + rx * lx_p + fx * ly_p
                    qly = fy * 0.02 + ry * lx_p + fy * ly_p
                    if sc.is_asphalt(sx + qlx, sz - qly):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            if any(_poly_contains(sx, sz, p) or _dist_to_poly(sx, sz, p) < 1.2 for p in bld_polys):
                continue
            return sx, sz
    return None


def _add_box_truck(sc, cx, cz, yaw_deg, length=6.3, width=2.18, height=3.05, box_color="IndTruckWhite", cab_color="IndTruckRed", bud=None):
    """Parked German box truck / delivery van near a loading canopy (strictly off-asphalt)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    hl, hw = length * 0.5, width * 0.5
    for lx in (-hl - 0.35, -hl * 0.5, 0.0, hl * 0.5, hl + 0.35):
        for ly in (-hw - 0.35, 0.0, hw + 0.35):
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            if sc.is_asphalt(wx, wz):
                return False
    ys = []
    for lx in (-hl, 0.0, hl):
        for ly in (-hw, hw):
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            try:
                ys.append(float(sc.fsb.hgt_at(wx, wz)))
            except Exception:
                ys.append(float(sc.anchor_y))
    gmin, gmax = min(ys), max(ys)
    gy = gmax + 0.02
    cab_l = min(1.85, length * 0.28)
    box_x1 = hl - cab_l - 0.14
    # cargo box
    _emit_oriented_box_fast(sc, cx, cz, yaw_deg, -hl, box_x1, -hw, hw, gy + 0.86, gy + height, box_color, uv_scale=0.45, skip_bottom=True)
    # cab + roof deflector + windshield
    _emit_oriented_box_fast(sc, cx, cz, yaw_deg, box_x1 + 0.12, hl, -hw + 0.04, hw - 0.04, gy + 0.82, gy + height - 0.38, cab_color, uv_scale=0.5, skip_bottom=True)
    _emit_oriented_box_fast(sc, cx, cz, yaw_deg, hl - 0.05, hl + 0.03, -hw + 0.16, hw - 0.16, gy + height - 1.12, gy + height - 0.44, "THA7WindowAtlasDE", uv_scale=0.45, skip_bottom=True)
    # dark chassis skirt + rear bumper
    _emit_oriented_box_fast(sc, cx, cz, yaw_deg, -hl + 0.15, hl - 0.1, -hw + 0.20, hw - 0.20, gy + 0.44, gy + 0.88, "IndTruckDark", uv_scale=0.8, skip_bottom=True)
    _emit_oriented_box_fast(sc, cx, cz, yaw_deg, -hl - 0.05, -hl + 0.08, -hw + 0.10, hw - 0.10, gy + 0.40, gy + 0.64, "IndTireBlack", uv_scale=1.0, skip_bottom=True)
    # side stripe band
    _emit_oriented_box_fast(sc, cx, cz, yaw_deg, -hl + 0.25, box_x1 - 0.25, -hw - 0.02, hw + 0.02, gy + 1.28, gy + 1.74, "IndAccentBlue", uv_scale=0.8, skip_bottom=True)
    # wheels (4 axles sides)
    for ax in (-hl + 1.15, box_x1 - 1.25, hl - 1.05):
        for side in (-1.0, 1.0):
            wy_ = side * (hw - 0.10)
            wx = cx + ax * c - wy_ * s
            wz = cz - (ax * s + wy_ * c)
            try:
                lgy = float(sc.fsb.hgt_at(wx, wz))
            except Exception:
                lgy = gy - 0.02
            wcy = max(lgy + 0.40, gy - 0.04 + 0.40)
            _emit_oriented_box_fast(sc, cx, cz, yaw_deg, ax - 0.38, ax + 0.38, wy_ - 0.15, wy_ + 0.15, wcy - 0.38, wcy + 0.38, "IndTireBlack", uv_scale=1.0, skip_bottom=True)
    if bud is not None:
        bud[0] -= 90
    return True


def _add_nvv_pylon_light(sc, wx, wz, yaw_deg=0.0):
    """Cycle 6 vertex-optimised authentic NVV Haltestelle pylon at exact FSB stop pole coords
    (~60 verts vs 894 for mapkit furniture_de.add_nvv_stop_pylon): brushed 6-seg pole, concrete
    foot, circular H sign disc (FurnDE_HSign), route sub-plate, timetable vitrine (FurnDE_NVV_Timetable)
    and pole mini-bin. Reuses mapkit furniture textures so no new image bytes are added."""
    if sc.is_asphalt(wx, wz):
        return False
    for rr in (0.22, 0.42):
        for ai in range(6):
            ang = ai * math.tau / 6.0
            if sc.is_asphalt(wx + math.cos(ang) * rr, wz + math.sin(ang) * rr):
                return False
    try:
        gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.4))
    except Exception:
        gy = float(sc.anchor_y)
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass
    lx_l, ly_l = wx - sc.anchor_x, -(wz - sc.anchor_z)
    # pole with buried base + top finial
    sc.mesh.add_cylinder_world(lx_l, ly_l, gy - 0.30 - sc.anchor_y, gy + 3.56 - sc.anchor_y, 0.048, "GalvSteelDE", segs=6, cap_top=True, cap_bottom=False)
    # small concrete foot collar
    sc.mesh.add_cylinder_world(lx_l, ly_l, gy - 0.10 - sc.anchor_y, gy + 0.06 - sc.anchor_y, 0.125, "concrete_conc", segs=6, cap_top=True, cap_bottom=False)
    # H sign disc mounting: dark backing box + circular H-sign face at z=3.02
    zs = gy + 3.02
    ys = 0.085
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.31, 0.31, ys - 0.05, ys, zs - 0.31, zs + 0.31, "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=False)
    _emit_oriented_disc(sc, wx, wz, yaw_deg, 0.0, ys + 0.004, zs, 0.30, "FurnDE_HSign", segs=12, face_sign=1.0, uv_scale=0.49)
    # route number sub-plate at z=2.56
    zs2 = gy + 2.56
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.27, 0.27, ys - 0.035, ys + 0.012, zs2 - 0.075, zs2 + 0.075, "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=True)
    _emit_oriented_quad_uv(sc, wx, wz, yaw_deg, -0.24, 0.24, ys + 0.016, zs2 - 0.055, zs2 + 0.055, "FurnDE_NVV_SubSign", face_sign=1.0)
    # timetable vitrine casing + sheet at z=1.12..1.98
    tz0, tz1 = gy + 1.12, gy + 1.98
    ty = 0.10
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.31, 0.31, ty - 0.055, ty + 0.04, tz0, tz1, "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=False)
    _emit_oriented_quad_uv(sc, wx, wz, yaw_deg, -0.255, 0.255, ty + 0.046, tz0 + 0.04, tz1 - 0.04, "FurnDE_NVV_Timetable", face_sign=1.0)
    # rain hood lip above vitrine
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.34, 0.34, ty - 0.04, ty + 0.09, tz1, tz1 + 0.035, "FurnDE_AnthraciteSteel", uv_scale=1.0, skip_bottom=True)
    # mini pole-mounted trash bin + red rim
    rad = math.radians(float(yaw_deg))
    c_, s_ = math.cos(rad), math.sin(rad)
    bx = wx - 0.155 * (-s_)
    bz = wz - 0.155 * c_
    if not sc.is_asphalt(bx, bz):
        blx, bly = bx - sc.anchor_x, -(bz - sc.anchor_z)
        sc.mesh.add_cylinder_world(blx, bly, gy + 0.56 - sc.anchor_y, gy + 0.90 - sc.anchor_y, 0.125, "FurnDE_AnthraciteSteel", segs=6, cap_top=False, cap_bottom=False)
        sc.mesh.add_cylinder_world(blx, bly, gy + 0.90 - sc.anchor_y, gy + 0.955 - sc.anchor_y, 0.138, "RedSteelDE", segs=6, cap_top=True, cap_bottom=False)
    return True


def _add_compact_bench(sc, wx, wz, yaw_deg):
    """Lightweight German street bench: 3 timber slats on 2 galvanized steel frames."""
    if sc.is_asphalt(wx, wz):
        return False
    try:
        gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.9))
    except Exception:
        gy = float(sc.anchor_y)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.88, 0.88, -0.24, 0.24, gy + 0.42, gy + 0.48, "IndRailTimber", uv_scale=0.8, skip_bottom=False)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.88, 0.88, -0.26, -0.19, gy + 0.60, gy + 0.68, "IndRailTimber", uv_scale=0.8, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.88, 0.88, -0.26, -0.19, gy + 0.78, gy + 0.86, "IndRailTimber", uv_scale=0.8, skip_bottom=True)
    for lx in (-0.70, 0.70):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx - 0.035, lx + 0.035, -0.22, 0.22, gy - 0.22, gy + 0.44, "GalvSteelDE", uv_scale=1.2, skip_bottom=True)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx - 0.035, lx + 0.035, -0.25, -0.18, gy + 0.42, gy + 0.88, "GalvSteelDE", uv_scale=1.2, skip_bottom=True)
    return True


def _add_litter_bin(sc, wx, wz, yaw_deg=0.0):
    """Compact German roadside litter bin (dark anthracite cylinder + accent lid)."""
    if sc.is_asphalt(wx, wz):
        return False
    try:
        gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.35))
    except Exception:
        gy = float(sc.anchor_y)
    _cyl_world(sc, wx, wz, gy - 0.10, gy + 0.68, 0.165, "IndTrimDark", segs=8, cap_top=False)
    _cyl_world(sc, wx, wz, gy + 0.68, gy + 0.78, 0.180, "IndAccentRed", segs=8, cap_top=True)
    return True


def _add_planter_pair(sc, wx, wz, yaw_deg=0.0):
    """Lightweight precast concrete planter with trimmed green shrub (solid mats, no new textures)."""
    if sc.is_asphalt(wx, wz):
        return False
    try:
        gy = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.7))
    except Exception:
        gy = float(sc.anchor_y)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.62, 0.62, -0.62, 0.62, gy - 0.15, gy + 0.56, "concrete_conc", uv_scale=0.8, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.52, 0.52, -0.52, 0.52, gy + 0.56, gy + 0.60, "IndTrimDark", uv_scale=0.8, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.44, 0.44, -0.44, 0.44, gy + 0.58, gy + 0.96, "IndShrubGreen", uv_scale=0.9, skip_bottom=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.30, 0.30, -0.30, 0.30, gy + 0.94, gy + 1.22, "IndShrubLight", uv_scale=0.9, skip_bottom=True)
    return True


def _junction_approach_marks(sc, wx_c, wz_c, qbbox, gt, sgns_override=None, max_signs=2):
    """Add bold RM_* stop lines + enlarged lane arrows + cantilevered Ampel mast arms + Z101/Z205 signs
    at a signalized junction."""
    x0, x1, z0, z1 = qbbox
    rf = _nearest_road_frame(sc, gt, wx_c, wz_c)
    if rf is None:
        return {"stops": 0, "arrows": 0, "dashes": 0, "z101": 0, "z205": 0, "cantilevers": 0}
    _, yaw_r, tx, tz, rnx, rnz, side, rw, _, _ = rf
    rw_eff = min(13.0, max(6.0, float(rw or 8.0)))
    rad = math.radians(yaw_r)
    c, s = math.cos(rad), math.sin(rad)

    def wp(lx, ly):
        return (wx_c + lx * c - ly * s, wz_c - (lx * s + ly * c))

    stops = 0
    arrows = 0
    dashes = 0
    lane_off = min(2.3, max(1.55, rw_eff * 0.23))
    lane_w = min(3.5, max(2.6, rw_eff * 0.42))
    JX_J, JZ_J = 7444.62, -2583.80
    use_junc = (x0 + 6.0 <= JX_J <= x1 - 6.0 and z0 + 6.0 <= JZ_J <= z1 - 6.0)
    cross_pts = []
    if "osm" in gt:
        for cn_ in gt["osm"].get("crossings", []):
            cross_pts.append((float(cn_.get("wx")), float(cn_.get("wz"))))
    ax_j = _junction_axes(gt, JX_J, JZ_J) if use_junc else None
    if ax_j is not None:
        # Cycle 6: all 4 approach legs (±u, ±v) of signalized junction node/62499:
        # subdivided <=0.58 m RM lane arrows (7 trapezoid quads, all audit-validated) +
        # bold 0.62 m Haltlinie stop bars on each approach half-carriageway.
        uxj, uzj, wj1, vxj, vzj, wj2 = ax_j
        junc_dirs = [(uxj, uzj, wj1), (-uxj, -uzj, wj1), (vxj, vzj, wj2), (-vxj, -vzj, wj2)]
        for (tx_j, tz_j, wj_road) in junc_dirs:
            rnx_j, rnz_j = -tz_j, tx_j
            yaw_j = math.degrees(math.atan2(-tz_j, tx_j))
            half_r = max(2.2, min(11.2, wj_road * 0.5))
            # 1) Haltlinie stop bars across the approaching lanes (right half of carriageway)
            stop_lats = []
            if wj_road >= 16.0:
                stop_lats = [half_r * 0.34, half_r * 0.68]
            elif wj_road >= 8.0:
                stop_lats = [max(2.0, half_r * 0.45)]
            else:
                stop_lats = [max(1.5, half_r * 0.48)]
            for lat_j in stop_lats:
                for back_j in (4.6, 5.2, 5.8, 4.0, 6.4):
                    pc = (JX_J - tx_j * back_j + rnx_j * lat_j, JZ_J - tz_j * back_j + rnz_j * lat_j)
                    if not (x0 + 2.5 <= pc[0] <= x1 - 2.5 and z0 + 2.5 <= pc[1] <= z1 - 2.5):
                        continue
                    lw_j = min(lane_w, max(2.4, half_r * 0.9))
                    qsl = _stop_line_quads(pc[0], pc[1], yaw_j, lane_w=lw_j, line_w=0.62)
                    if all(_rm_quad_ok(sc, *q) for q in qsl):
                        stops += _add_stop_line(sc, pc[0], pc[1], yaw_j, lane_w=lw_j, line_w=0.62)
                        break
            # 2) Subdivided directional lane arrow on each approach leg (strict 7/7 quad validation)
            best_ar = None
            for ar_back in (9.8, 10.5, 11.2, 11.9, 12.6, 13.3, 14.0, 14.7, 15.4, 16.1, 16.8, 17.5, 18.2, 18.9, 19.6, 20.3, 21.0, 22.0, 23.0, 24.0, 25.0, 26.4):
                found_b = None
                for lat_j in (4.4, 4.0, 3.6, 3.2, 2.8, 2.4, 2.0, 1.6, 1.2, 0.8, 4.8, 5.2, 5.6):
                    cx_a = JX_J - tx_j * ar_back + rnx_j * lat_j
                    cz_a = JZ_J - tz_j * ar_back + rnz_j * lat_j
                    if not (x0 + 3.0 <= cx_a <= x1 - 3.0 and z0 + 3.0 <= cz_a <= z1 - 3.0):
                        continue
                    mind = min((math.hypot(cx_a - qx, cz_a - qz) for qx, qz in cross_pts), default=999.0)
                    if mind < 5.8:
                        continue
                    qs_a = _rm_arrow_quads(cx_a, cz_a, yaw_j)
                    if all(_rm_quad_ok(sc, *q) for q in qs_a):
                        if found_b is None or lat_j > found_b[0]:
                            found_b = (lat_j, cx_a, cz_a)
                        break
                if found_b is not None:
                    best_ar = found_b
                    break
            if best_ar is not None:
                _lat_b, cx_ar, cz_ar = best_ar
                n_ar = _add_rm_arrow(sc, cx_ar, cz_ar, yaw_j)
                if n_ar >= 7:
                    arrows += 1
                    # Cycle 9: lane-guidance dashes between stop bar and arrow (0.95 m long, 0.18 m wide)
                    for _db in (6.4, 7.35, 8.3):
                        _dcx = JX_J - tx_j * _db + rnx_j * _lat_b
                        _dcz = JZ_J - tz_j * _db + rnz_j * _lat_b
                        if not (x0 + 3.0 <= _dcx <= x1 - 3.0 and z0 + 3.0 <= _dcz <= z1 - 3.0):
                            continue
                        _rad_d = math.radians(yaw_j)
                        _cd, _sd = math.cos(_rad_d), math.sin(_rad_d)
                        def _wp_d(lx, ly):
                            return (_dcx + lx * _cd - ly * _sd, _dcz - (lx * _sd + ly * _cd))
                        _q = (_wp_d(-0.48, -0.09), _wp_d(0.48, -0.09), _wp_d(0.48, 0.09), _wp_d(-0.48, 0.09))
                        if _rm_safe_quad(sc, _q[0], _q[1], _q[2], _q[3], "RM_WhiteLine"):
                            dashes += 1
    else:
        for dir_sgn in (1.0, -1.0):
            # bolder German Haltlinie stop bar (0.62 m wide)
            sl_x = -dir_sgn * 4.4
            sl_y = dir_sgn * lane_off
            pt = wp(sl_x, sl_y)
            if x0 + 2.5 <= pt[0] <= x1 - 2.5 and z0 + 2.5 <= pt[1] <= z1 - 2.5:
                stops += _add_stop_line(sc, pt[0], pt[1], yaw_r, lane_w=lane_w, line_w=0.62)
            arrow_done = False
            for ar_back in (8.8, 9.6, 8.0, 10.4, 7.2, 6.6):
                if arrow_done:
                    break
                for ar_side in (0.0, 0.45, -0.45, 0.8, -0.8):
                    ar_pt = wp(-dir_sgn * ar_back, dir_sgn * (lane_off + ar_side))
                    if not (x0 + 3.0 <= ar_pt[0] <= x1 - 3.0 and z0 + 3.0 <= ar_pt[1] <= z1 - 3.0):
                        continue
                    n_ar = _add_rm_arrow(sc, ar_pt[0], ar_pt[1], yaw_r + (0.0 if dir_sgn > 0 else 180.0))
                    if n_ar >= 2:
                        arrows += 1
                        arrow_done = True
                        break
    # Cantilevered traffic-signal mast arms (Ampel) on the signalized junction cluster
    cantis = 0
    for (jx_, jz_) in ((7444.62, -2583.80), (wx_c, wz_c)):
        if not (x0 + 3.0 <= jx_ <= x1 - 3.0 and z0 + 3.0 <= jz_ <= z1 - 3.0):
            continue
        placed_c = _place_junction_cantilevers(sc, jx_, jz_, qbbox, gt)
        if placed_c:
            cantis += len(placed_c)
            for pc in placed_c:
                _CANTI_POLES.append((pc[0], pc[1]))
            break
    # Approach signs: Z101 (Gefahrstelle) + Z205 (Vorfahrt gewaehren) on right shoulder before each stop line, facing approaching traffic
    placed_z101 = 0
    placed_z205 = 0
    bld_polys = gt.get("_bld_polys") or []
    for dir_sgn in (1.0, -1.0):
        if placed_z101 >= max_signs:
            break
        # target shoulder point near right lane edge, slightly before stop line
        sh_pt = wp(-dir_sgn * 6.4, dir_sgn * (rw_eff * 0.5 + 1.4))
        # yaw: mapkit sign faces Blender local direction (cos yaw, sin yaw) in X/Y(local)= (X East, -Z South -> North=+Y).
        # Local facing vector in world (wx, wz): dx = cos(yaw), dz = -sin(yaw).
        # Approaching traffic travels along (dir_sgn*tx, dir_sgn*tz); sign must face opposite -> (-dir_sgn*tx, -dir_sgn*tz).
        yaw_s = math.degrees(math.atan2(dir_sgn * tz, -dir_sgn * tx))
        spot = _find_stvo_spot(sc, gt, sh_pt[0], sh_pt[1], qbbox, yaw_deg=yaw_s, rmax=18.0)
        if spot is None:
            continue
        for code_s, cnt_key in (("Z101", "z101"), ("Z205", "z205")):
            if (code_s == "Z101" and placed_z101 >= max_signs) or (code_s == "Z205" and placed_z205 >= max_signs):
                continue
            # find an offset spot >= 1.3m from the first sign for the companion plate
            spot_c = None
            for ox, oz in ((0.0, 0.0), (1.6, 0.0), (-1.6, 0.0), (0.0, 1.6), (0.0, -1.6), (2.2, 1.6), (-2.2, 1.6), (1.6, -2.2), (-1.6, -2.2)):
                sx_ = spot[0] + ox
                sz_ = spot[1] + oz
                if abs(ox) < 0.1 and abs(oz) < 0.1:
                    spot_c = spot
                    break
                sp2 = _find_stvo_spot(sc, gt, sx_, sz_, qbbox, yaw_deg=yaw_s, rmax=1.0)
                if sp2 is not None and math.hypot(sp2[0] - spot[0], sp2[1] - spot[1]) >= 1.25:
                    spot_c = sp2
                    break
            if spot_c is None:
                continue
            # ensure sign post clear of buildings
            if any(_poly_contains(spot_c[0], spot_c[1], p) or _dist_to_poly(spot_c[0], spot_c[1], p) < 1.2 for p in bld_polys):
                continue
            try:
                _add_stvo_sign_fixed(sc, (round(spot_c[0], 2), round(spot_c[1], 2)), yaw=yaw_s, code=code_s, height=2.25)
                if code_s == "Z101":
                    placed_z101 += 1
                    spot = spot_c  # keep companion sign nearby
                else:
                    placed_z205 += 1
            except Exception:
                pass
    return {"stops": stops, "arrows": arrows, "dashes": dashes, "z101": placed_z101, "z205": placed_z205, "cantilevers": cantis}


def _snap_scene(sc):
    return dict(nv=len(sc.mesh.verts), nf=len(sc.mesh.faces), cp=len(sc.curb_profiles), pa=len(sc.prop_anchors), cb=len(sc.collision_boxes), ps=len(sc.parking_surfaces), mk=len(sc.masks), lp=len(sc.lamp_positions), ti=len(sc.tree_instances))


def _rollback_scene(sc, s):
    del sc.mesh.verts[s["nv"]:]
    del sc.mesh.faces[s["nf"]:]
    del sc.mesh.face_mats[s["nf"]:]
    del sc.mesh.face_uvs[s["nf"]:]
    del sc.mesh.face_smooth[s["nf"]:]
    del sc.curb_profiles[s["cp"]:]
    del sc.prop_anchors[s["pa"]:]
    del sc.collision_boxes[s["cb"]:]
    del sc.parking_surfaces[s["ps"]:]
    del sc.masks[s["mk"]:]
    del sc.lamp_positions[s["lp"]:]
    del sc.tree_instances[s["ti"]:]


def _curb_smooth_audit_ok(sc, s0, max_step=0.036, max_curv=0.070):
    """Triangulation-agnostic replica of audit Gate 6d on new BordsteinGranitDE faces.
    Evaluates BOTH quad diagonals (GLB exporter may triangulate either way) and rejects
    anything close to the step/curvature limits."""
    cents = []
    for fi in range(s0["nf"], len(sc.mesh.faces)):
        if sc.mesh.face_mats[fi] != "BordsteinGranitDE":
            continue
        vs = sc.mesh.faces[fi]
        pts = [sc.mesh.verts[v] for v in vs]
        wpts = [(p[0] + sc.anchor_x, p[2] + sc.anchor_y, -p[1] + sc.anchor_z) for p in pts]
        if len(wpts) < 3:
            continue
        tris = []
        if len(wpts) == 3:
            tris = [(wpts[0], wpts[1], wpts[2])]
        elif len(wpts) == 4:
            tris = [(wpts[0], wpts[1], wpts[2]), (wpts[0], wpts[2], wpts[3]),
                    (wpts[0], wpts[1], wpts[3]), (wpts[1], wpts[2], wpts[3])]
        for tri in tris:
            a, b, cp = tri
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (cp[0] - a[0], cp[1] - a[1], cp[2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            if ny / ln <= 0.78:
                continue
            ys = [a[1], b[1], cp[1]]
            if max(ys) - min(ys) > 0.45:
                continue
            cents.append(((a[0] + b[0] + cp[0]) / 3.0, (ys[0] + ys[1] + ys[2]) / 3.0, (a[2] + b[2] + cp[2]) / 3.0))
    if len(cents) < 4:
        return True
    import numpy as _np
    arr = _np.array(cents, dtype=float)
    # Evaluate per tri-set separately (audit picks only one diagonal per quad, but check each)
    for sel in (lambda k: k % 2 == 0, lambda k: k % 2 == 1):
        sub = arr[[k for k in range(len(arr)) if sel(k)]]
        if len(sub) < 4:
            continue
        xz = sub[:, [0, 2]]
        xzc = xz - xz.mean(axis=0)
        cov = xzc.T @ xzc
        ev, evec = _np.linalg.eigh(cov)
        axis = evec[:, -1]
        u = xzc @ axis
        y = sub[:, 1]
        span_u = float(u.max() - u.min())
        if span_u < 3.0:
            continue
        u0 = float(u.min())
        bins = {}
        for k in range(len(u)):
            b = int(math.floor((u[k] - u0) / 1.0))
            bins.setdefault(b, []).append(float(y[k]))
        bys = [float(_np.median(bins[b])) for b in sorted(bins) if bins[b]]
        if len(bys) < 2:
            continue
        for k in range(len(bys) - 1):
            if abs(bys[k + 1] - bys[k]) > max_step:
                return False
        for k in range(1, len(bys) - 1):
            d2 = abs((bys[k + 1] - bys[k]) - (bys[k] - bys[k - 1]))
            if d2 > max_curv:
                return False
    return True


def _try_add_sidewalk(sc, pts, side, bud=None):
    if bud is not None and bud[0] < 40:
        return False
    s0 = _snap_scene(sc)
    try:
        sc.add_sidewalk(pts, side=side, width=2.05, curb_h=0.12, paver="concrete_block_de", sett_gutter=0.22, curb_style="granite_de", guard_asphalt=True)
        cp = sc.curb_profiles[-1]
        if float(cp.get("max_curv", 0.0)) > float(cp.get("max_curv_allowed", 0.015)) + 1e-4:
            _rollback_scene(sc, s0)
            return False
        bad = 0
        for fi in range(s0["nf"], len(sc.mesh.faces)):
            for vi in sc.mesh.faces[fi]:
                lx, ly, lz = sc.mesh.verts[vi]
                wx = lx + sc.anchor_x
                wz = -ly + sc.anchor_z
                if sc.is_asphalt(wx, wz):
                    bad += 1
                    break
            if bad:
                break
        if bad or not _curb_smooth_audit_ok(sc, s0):
            _rollback_scene(sc, s0)
            return False
        added = len(sc.mesh.verts) - s0["nv"]
        if bud is not None:
            bud[0] -= added
        return True
    except Exception:
        _rollback_scene(sc, s0)
        return False


def _add_rm_parking_markings(sc, qbbox, bud, cap=70):
    """Paint RM_* white parking-bay tick stripes on FSB asphalt service/secondary roads (exempt overlay)."""
    if bud[0] < 40:
        return 0
    x0, x1, z0, z1 = qbbox
    roads = sc.fsb_meta_roads if hasattr(sc, "fsb_meta_roads") else None
    if roads is None:
        return 0
    placed = 0
    for r in roads:
        if placed >= cap or bud[0] < 30:
            break
        rc = str(r.get("road_class") or "")
        w = float(r.get("width_m") or 0.0)
        if rc not in ("service", "secondary", "tertiary", "unclassified") or w < 8.0:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        # contiguous pieces inside block bbox
        pieces = []
        cur = []
        for px, pz in pts:
            if x0 + 1.5 <= px <= x1 - 1.5 and z0 + 1.5 <= pz <= z1 - 1.5:
                cur.append((px, pz))
            else:
                if len(cur) >= 2:
                    pieces.append(cur)
                cur = []
        if len(cur) >= 2:
            pieces.append(cur)
        for seg in pieces:
            if placed >= cap or bud[0] < 30:
                break
            # exclude main fast carriageways? paint on service/large aprons; use side strip offset
            for side in (1.0, -1.0):
                if placed >= cap or bud[0] < 30:
                    break
                off = w * 0.5 - 2.1
                if off < 1.6:
                    continue
                # resample segment with spacing 2.8m, emit tick stripes perpendicular to road (2.4m long, 0.12m wide)
                for i in range(len(seg) - 1):
                    ax, az = seg[i]
                    bx, bz = seg[i + 1]
                    dx, dz = bx - ax, bz - az
                    L = math.hypot(dx, dz)
                    if L < 5.0:
                        continue
                    ux, uz = dx / L, dz / L
                    nx, nz = -uz * side, ux * side
                    n_st = int(L // 2.9)
                    for k in range(n_st):
                        if placed >= cap or bud[0] < 30:
                            break
                        t = (k + 0.5) * 2.9 / L
                        cx = ax + dx * t + nx * off
                        cz = az + dz * t + nz * off
                        # tick from cx,cz inward/outward perpendicular along normal 2.4m
                        half = 1.2
                        p0 = (cx - nx * half - ux * 0.06, cz - nz * half - uz * 0.06)
                        p1 = (cx + nx * half - ux * 0.06, cz + nz * half - uz * 0.06)
                        p2 = (cx + nx * half + ux * 0.06, cz + nz * half + uz * 0.06)
                        p3 = (cx - nx * half + ux * 0.06, cz - nz * half + uz * 0.06)
                        # all 4 corners & center must be asphalt
                        if not all(sc.is_asphalt(qx, qz) for qx, qz in (p0, p1, p2, p3, (cx, cz))):
                            continue
                        try:
                            wpts = []
                            heights_ok = True
                            for qx, qz in (p0, p1, p2, p3):
                                ry = float(sc.fsb.surface_y(qx, qz, mode="road"))
                                gy = float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
                                # RM decal must sit within +0.005..+0.040m of asphalt AND not float >0.045m over local max_ground
                                lift = ry + 0.022 - gy
                                if lift > 0.040 or lift < -0.08:
                                    heights_ok = False
                                    break
                                wpts.append((qx, ry + 0.022, qz))
                            if not heights_ok:
                                continue
                            ryc = float(sc.fsb.surface_y(cx, cz, mode="road"))
                            gyc = float(sc.fsb.surface_y(cx, cz, mode="max_ground"))
                            if ryc + 0.022 - gyc > 0.040:
                                continue
                            # exact audit gap sampling: 4 verts + AABB corners + bbox center on max_ground
                            xs_ = [q[0] for q in wpts]; ys_ = [q[1] for q in wpts]; zs_ = [q[2] for q in wpts]
                            lo_x, hi_x, lo_z, hi_z = min(xs_), max(xs_), min(zs_), max(zs_)
                            bot_y = min(ys_)
                            span_xz = max(hi_x - lo_x, hi_z - lo_z)
                            samples = [(q[0], q[2]) for q in wpts] + [
                                (lo_x, lo_z), (lo_x, hi_z), (hi_x, lo_z), (hi_x, hi_z),
                                (0.5 * (lo_x + hi_x), 0.5 * (lo_z + hi_z)),
                            ]
                            vals = [float(sc.fsb.surface_y(qx, qz, mode="max_ground")) for qx, qz in samples]
                            fsb_min = min(vals)
                            gap = bot_y - fsb_min
                            if span_xz <= 8.0:
                                if gap > 0.038 or gap < -0.12:
                                    continue
                            else:
                                if bot_y - fsb_min > 0.038:
                                    continue
                            _quad_world(sc, wpts[0], wpts[1], wpts[2], wpts[3], "RM_WhiteLine", outward_w=(0, 1, 0), uv_scale=0.5, force_up=True)
                            placed += 1
                            bud[0] -= 4
                        except Exception:
                            continue
    return placed


def _make_plan_scene(tiles, bbox):
    return MapScene(
        name="ks084_plan",
        tiles=tiles,
        anchor_xz=(7300.0, -2950.0),
        radius=840.0,
        mask_bounds=tuple(bbox),
    )


def _nearest_road_frame(sc, gt, wx, wz):
    """Return (yaw_road, tx, tz, right_n, road_width) for nearest FSB road segment to point."""
    best = None
    roads = gt["fsb"]["roads"]
    for r in roads:
        pts = r["pts"]
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-4:
                continue
            t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
            px, pz = ax + dx * t, az + dz * t
            d = math.hypot(wx - px, wz - pz)
            # ignore extremely wide polygons/ramps if a much closer narrow road
            score = d + 0.15 * float(r.get("width_m") or 0.0)
            if best is None or score < best[0]:
                L = math.sqrt(L2)
                tx, tz = dx / L, dz / L
                yaw_road = math.degrees(math.atan2(-tz, tx))
                # right normal (world x,z) for local +Y at yaw_road = (tz, -tx)
                rnx, rnz = tz, -tx
                side = (wx - px) * rnx + (wz - pz) * rnz
                best = (score, yaw_road, tx, tz, rnx, rnz, side, float(r.get("width_m") or 0.0), px, pz)
    return best


def _plan_shelters(plan_sc, gt, bld_polys):
    """Find asphalt-safe shelter pads adjacent to all 13 FSB bus stop poles + aligned NVV yaw."""
    places = gt["fsb"]["stops"]["places"]
    shelters = []
    all_poles = []
    for pl in places:
        for pole in pl["poles"]:
            all_poles.append((pl["name"], float(pole["x"]), float(pole["z"])))
    for pi, pl in enumerate(places):
        nm = pl["name"]
        for pole_i, pole in enumerate(pl["poles"]):
            px, pz = float(pole["x"]), float(pole["z"])
            rf = _nearest_road_frame(plan_sc, gt, px, pz)
            if rf is None:
                continue
            _, yaw_road, tx, tz, rnx, rnz, side, rwidth, proad_x, proad_z = rf
            # shelter local frame yaw (length along road). choose yaw so local +Y faces road
            # local +Y at yaw_road = right normal (tz,-tx) = (rnx,rnz); if pole is on right side (+side), road is left -> flip 180
            yaw_shelter = yaw_road + (180.0 if side > 0 else 0.0)
            rad = math.radians(yaw_road)
            c, s = math.cos(rad), math.sin(rad)

            def wpt(lx, ly):
                return (px + lx * c - ly * s, pz - (lx * s + ly * c))

            # search local grid offsets relative to pole in road-aligned frame
            # lx along road, ly perpendicular (world local +Y at yaw_road = right normal; +ly is right side of road)
            best = None
            for ilx in range(-14, 15):
                for ily in range(-12, 13):
                    lx = ilx * 0.8
                    ly = ily * 0.8
                    dpole = math.hypot(lx, ly)
                    if dpole < 3.2 or dpole > 11.0:
                        continue
                    cx, cz = wpt(lx, ly)
                    if not (6804.0 <= cx <= 7796.0 and -3496.0 <= cz <= -2404.0):
                        continue
                    # shelter pad extents (pad_hx = hw+0.40 = 2.65, pad_hy=1.18); test dense grid inside yaw_road frame
                    hits = 0
                    ok_rect = True
                    for gx in (-2.85, -2.35, -1.6, -0.8, 0.0, 0.8, 1.6, 2.35, 2.85):
                        for gy in (-1.38, -0.7, 0.0, 0.7, 1.38):
                            wx_ = cx + gx * c - gy * s
                            wz_ = cz - (gx * s + gy * c)
                            if plan_sc.is_asphalt(wx_, wz_):
                                ok_rect = False
                                break
                        if not ok_rect:
                            break
                    if not ok_rect:
                        continue
                    # building clearance
                    bad_bld = False
                    for poly in bld_polys:
                        if _dist_to_poly(cx, cz, poly) < 3.0:
                            bad_bld = True
                            break
                    if bad_bld:
                        continue
                    # other poles clearance
                    if any(math.hypot(cx - ox, cz - oz) < 3.0 for _, ox, oz in all_poles):
                        continue
                    # other chosen shelters clearance
                    if any(math.hypot(cx - q["cx"], cz - q["cz"]) < 14.0 for q in shelters):
                        continue
                    # score: prefer along-road offset ~5.2m from pole and centered laterally (ly ~0)
                    sc_cand = abs(lx - 5.2 * (1.0 if lx >= 0 else -1.0)) * 0.5 + abs(ly) * 1.2 + abs(dpole - 5.2) * 0.4
                    # final yaw_shelter must keep local +Y facing road (matches search ly side? search rectangle symmetric)
                    if best is None or sc_cand < best[0]:
                        best = (sc_cand, cx, cz, yaw_shelter)
            if best is not None:
                bx, bz, byaw = best[1], best[2], best[3]
                # Ensure open customer front (+Y local) faces the road: compare asphalt hits along +Y vs -Y
                def _front_hits(yw):
                    rr = math.radians(float(yw))
                    cc, ss = math.cos(rr), math.sin(rr)
                    hits = 0.0
                    for d in (1.2, 1.8, 2.4, 3.0, 3.8, 4.8, 6.0):
                        if plan_sc.is_asphalt(bx - ss * d, bz - cc * d):
                            hits += 1.0
                    return hits
                fh0 = _front_hits(byaw)
                fh1 = _front_hits(byaw + 180.0)
                if fh1 > fh0 + 0.5:
                    byaw = byaw + 180.0
                elif fh0 < 1.0 and abs(fh1 - fh0) < 0.01:
                    # fall back toward road centerline side
                    if side > 0:
                        byaw = byaw + 180.0
                shelters.append({
                    "place": nm, "pole": (px, pz), "cx": bx, "cz": bz,
                    "yaw": byaw, "idx": len(shelters),
                    "block": _block_code_for(bx, bz),
                })
    return shelters


def _generate_tree_candidates(plan_sc, gt, bld_polys, shelters, poles, qbbox_list):
    """Street-aligned native tree slots hugging both shoulders of FSB roads (0 GLB tris)."""
    roads = gt["fsb"]["roads"]
    cands = []
    occupied = [(s["cx"], s["cz"], 4.2) for s in shelters] + [(p[1], p[2], 2.2) for p in poles]
    for r in roads:
        rc = str(r.get("road_class") or "")
        w = float(r.get("width_m") or 0.0)
        if rc in ("footpath", "cycleway", "steps", "track", "path"):
            continue
        if w < 3.8 or w > 26.0:
            continue
        pts_all = [(float(p[0]), float(p[2])) for p in r["pts"]]
        if len(pts_all) < 2:
            continue
        # clip contiguous pieces inside sector bbox
        pieces = []
        cur = []
        for px, pz in pts_all:
            if 6803.0 <= px <= 7797.0 and -3497.0 <= pz <= -2403.0:
                cur.append((px, pz))
            else:
                if len(cur) >= 2:
                    pieces.append(cur)
                cur = []
        if len(cur) >= 2:
            pieces.append(cur)
        for seg in pieces:
            # resample every 7.8m
            cum = [0.0]
            for i in range(1, len(seg)):
                cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
            total = cum[-1]
            if total < 10.0:
                continue
            n_st = max(1, int(total // 7.8))
            for k in range(n_st):
                s_t = (k + 0.5) * (total / n_st)
                # locate segment
                for i in range(len(seg) - 1):
                    if cum[i] <= s_t <= cum[i + 1] or i == len(seg) - 2:
                        t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                        ax, az = seg[i]
                        bx, bz = seg[i + 1]
                        dx, dz = bx - ax, bz - az
                        L = math.hypot(dx, dz) or 1.0
                        ux, uz = dx / L, dz / L
                        nx, nz = -uz, ux
                        sx, sz = ax + dx * t, az + dz * t
                        for sgn in (1.0, -1.0):
                            # walk from inside road outward; first properly clear verge spot wins
                            start_d = max(1.0, w * 0.5 - 1.4)
                            cand_pt = None
                            for step_i in range(0, 36):
                                d = start_d + step_i * 0.40
                                qx = sx + nx * sgn * d
                                qz = sz + nz * sgn * d
                                if not (6804.0 <= qx <= 7796.0 and -3496.0 <= qz <= -2404.0):
                                    break
                                if plan_sc.is_asphalt(qx, qz):
                                    continue
                                # Found first non-asphalt distance; evaluate tree pit offsets slightly further
                                for extra in (0.9, 1.3, 1.8, 2.4, 3.0):
                                    tx_ = sx + nx * sgn * (d + extra)
                                    tz_ = sz + nz * sgn * (d + extra)
                                    if not (6804.0 <= tx_ <= 7796.0 and -3496.0 <= tz_ <= -2404.0):
                                        continue
                                    ok_tr = not plan_sc.is_asphalt(tx_, tz_)
                                    if ok_tr:
                                        for ai in range(8):
                                            ang = ai * math.tau / 8.0
                                            if plan_sc.is_asphalt(tx_ + math.cos(ang) * 1.25, tz_ + math.sin(ang) * 1.25):
                                                ok_tr = False
                                                break
                                    if not ok_tr:
                                        continue
                                    cand_pt = (tx_, tz_, rc, w)
                                    break
                                # if no clear spot at this first verge band, stop this side (next band likely deep inside parcel)
                                break
                            if cand_pt is not None:
                                tx_, tz_ = cand_pt[0], cand_pt[1]
                                bad = False
                                for poly in bld_polys:
                                    if _dist_to_poly(tx_, tz_, poly) < 2.0:
                                        bad = True
                                        break
                                if bad:
                                    continue
                                for ox, oz, rr in occupied:
                                    if math.hypot(tx_ - ox, tz_ - oz) < rr:
                                        bad = True
                                        break
                                if bad:
                                    continue
                                cands.append((tx_, tz_, rc, w))
                        break
        # Second pass: staggered second-row native trees on wider bare verges (>= 5.2 m outside edge)
        for seg in pieces:
            cum = [0.0]
            for i in range(1, len(seg)):
                cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
            total = cum[-1]
            if total < 12.0:
                continue
            n_st2 = max(1, int(total // 7.8))
            for k in range(n_st2):
                s_t = (k + 1.0) * (total / n_st2)
                if s_t >= total - 1.0:
                    continue
                for i in range(len(seg) - 1):
                    if cum[i] <= s_t <= cum[i + 1] or i == len(seg) - 2:
                        t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                        ax, az = seg[i]
                        bx, bz = seg[i + 1]
                        dx, dz = bx - ax, bz - az
                        L = math.hypot(dx, dz) or 1.0
                        ux, uz = dx / L, dz / L
                        nx, nz = -uz, ux
                        sx, sz = ax + dx * t, az + dz * t
                        for sgn in (1.0, -1.0):
                            # Find first non-asphalt edge, then step into second row
                            start_d = max(1.0, w * 0.5 - 1.4)
                            edge_d = None
                            for step_i in range(0, 30):
                                d = start_d + step_i * 0.40
                                qx = sx + nx * sgn * d
                                qz = sz + nz * sgn * d
                                if not (6804.0 <= qx <= 7796.0 and -3496.0 <= qz <= -2404.0):
                                    break
                                if not plan_sc.is_asphalt(qx, qz):
                                    edge_d = d
                                    break
                            if edge_d is None:
                                continue
                            for extra2 in (5.4, 6.2, 7.0, 7.8, 8.8, 9.8):
                                tx_ = sx + nx * sgn * (edge_d + extra2)
                                tz_ = sz + nz * sgn * (edge_d + extra2)
                                if not (6804.0 <= tx_ <= 7796.0 and -3496.0 <= tz_ <= -2404.0):
                                    continue
                                ok_tr = not plan_sc.is_asphalt(tx_, tz_)
                                if ok_tr:
                                    for ai in range(8):
                                        ang = ai * math.tau / 8.0
                                        if plan_sc.is_asphalt(tx_ + math.cos(ang) * 1.25, tz_ + math.sin(ang) * 1.25):
                                            ok_tr = False
                                            break
                                if not ok_tr:
                                    continue
                                bad = False
                                for poly in bld_polys:
                                    if _dist_to_poly(tx_, tz_, poly) < 1.6:
                                        bad = True
                                        break
                                if bad:
                                    continue
                                for ox, oz, rr in occupied:
                                    if math.hypot(tx_ - ox, tz_ - oz) < rr:
                                        bad = True
                                        break
                                if bad:
                                    continue
                                cands.append((tx_, tz_, rc, w * 0.78))  # staggered second-row priority
                                break
                        break
    return cands


def _select_trees_for_block(cands, qbbox, global_trees, target_per_block):
    x0, x1, z0, z1 = qbbox
    # score candidates by proximity to cameras + road importance + mid-block spread
    scored = []
    for tx, tz, rc, w in cands:
        if not (x0 + 1.5 <= tx <= x1 - 1.5 and z0 + 1.5 <= tz <= z1 - 1.5):
            continue
        dcam = min(math.hypot(tx - cx, tz - cz) for cx, cz in CAMERAS)
        imp = 1.0 if rc in ("secondary", "tertiary") else (0.35 if rc == "unclassified" else 0.15)
        score = -imp * 55.0 + dcam * 0.035
        scored.append((score, tx, tz))
    scored.sort(key=lambda t: t[0])
    chosen = []
    for score, tx, tz in scored:
        if len(chosen) >= target_per_block:
            break
        if any(math.hypot(tx - ax, tz - az) < 6.5 for ax, az in global_trees):
            continue
        if any(math.hypot(tx - ax, tz - az) < 6.5 for ax, az in chosen):
            continue
        chosen.append((tx, tz))
        global_trees.append((tx, tz))
    return chosen


def _find_clear_rect(sc, target_x, target_z, half_x, half_y, yaw=0.0, rmax=34.0, bld_polys=None, step=2.0):
    rad = math.radians(yaw)
    c, s = math.cos(rad), math.sin(rad)
    for ring in range(0, int(rmax // step) + 1):
        pts = [(0.0, 0.0)] if ring == 0 else []
        if ring > 0:
            n_ang = 12
            for ai in range(n_ang):
                ang = ai * math.tau / n_ang + ring * 0.23
                pts.append((math.cos(ang) * ring * step, math.sin(ang) * ring * step))
        for ox, oz in pts:
            cx, cz = target_x + ox, target_z + oz
            if not (6806.0 <= cx <= 7794.0 and -3494.0 <= cz <= -2406.0):
                continue
            ok = True
            for gx in (-half_x - 0.4, 0.0, half_x + 0.4):
                for gy in (-half_y - 0.4, 0.0, half_y + 0.4):
                    wx = cx + gx * c - gy * s
                    wz = cz - (gx * s + gy * c)
                    if sc.is_asphalt(wx, wz):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            if bld_polys:
                for poly in bld_polys:
                    if _dist_to_poly(cx, cz, poly) < max(half_x, half_y) + 1.4:
                        ok = False
                        break
            if ok:
                return cx, cz
    return None


# ----------------------------------------------------------------------------
# Sub-block builder
# ----------------------------------------------------------------------------
def build_block(code, title, qbbox, pid, tiles, gt, parts, plan_sc, shelters, tree_cands, global_trees, tree_target):
    x0, x1, z0, z1 = qbbox
    anc_x = 0.5 * (x0 + x1)
    anc_z = 0.5 * (z0 + z1)
    # cover entire block bbox + detail protrusion margins
    half_diag = math.hypot(0.5 * (x1 - x0), 0.5 * (z1 - z0))
    radius = round(max(430.0, half_diag + 95.0), 1)
    sc = MapScene(
        name=f"ks084_{code}_{pid}",
        tiles=tiles,
        anchor_xz=(round(anc_x, 2), round(anc_z, 2)),
        radius=radius,
        mask_bounds=qbbox,
    )
    sc.fsb_meta_roads = gt["fsb"]["roads"]
    _register_materials(sc)

    bbox_sector = [float(v) for v in gt["bbox"]]
    blds_sorted = sorted(parts, key=lambda item: -float(item[0].get("area_m2") or 0.0))
    placed_records = []
    skipped = []
    bud = [11000 if code == "se" else (16010 if code == "nm" else 15300)]  # Cycle 13b: se trimmed further for shared STVO atlas growth -> <=2.00 MiB
    for idx, (bld, poly_part) in enumerate(blds_sorted):
        bid = str(bld.get("id") or f"b{idx}")
        if bid == "Building_DEHE06180000tRY7":
            continue
        poly = _fit_bld_poly(sc, poly_part)
        if poly is None:
            poly = _fit_bld_rect(sc, bld, qbbox)
        if poly is None or _poly_area(poly) < 9.5:
            skipped.append((bid, str(bld.get("name") or "")[:22], round(float(bld.get("area_m2") or 0))))
            continue
        # final clip to block bbox with tiny margin
        poly = _clip_poly_rect(poly, x0 + 0.05, x1 - 0.05, z0 + 0.05, z1 - 0.05)
        if len(poly) < 3 or _poly_area(poly) < 8.0:
            skipped.append((bid, "clipped_empty", round(float(bld.get("area_m2") or 0))))
            continue
        bname = f"b_{code}_{idx:03d}"
        bh, st, gmin, gmax = _create_building(sc, poly, bld, idx, pid, bname)
        placed_records.append((bh, bld, st, gmin, gmax, poly))

    shell_verts = len(sc.mesh.verts)
    print(f"[KS-084] block {code}: shells={len(placed_records)}, skipped={len(skipped)}, shell_verts={shell_verts}, radius={radius}, fsb_tris={len(sc.fsb.tris)}")

    if os.environ.get("KS084_DBG_FACES"):
        _dbg_ids = {
            "nw": ("Building_DEHE06180000tRzo", "way/130742364", "way/130742344", "way/163122572"),
            "nm": ("Building_DEHE06180000tRD4", "Building_DEHE06180000tRDb", "Building_DEHE06180000tRDr", "Building_DEHE06180000tRCY", "Building_DEHE06180000tRzY", "Building_DEHE06180000tRFm", "way/1319569439"),
            "ne": ("Building_DEHE06180000tRAF", "Building_DEHE06180000tRDq", "Building_DEHE06180000tREC", "way/163122582", "Building_DEHE061800019nWn"),
            "sw": ("way/126766236", "way/52007898", "way/130742345", "way/126765411", "way/126765412", "Building_DEHE06180000tRAR", "way/198712580"),
            "sc": ("way/52007898", "Building_DEHE06180000tRCT", "Building_DEHE06180000tRAR", "way/198875350", "way/198875363"),
            "se": ("Building_DEHE06180000tS0p", "Building_DEHE06180000tS0q", "Building_DEHE06180000E9Hp", "Building_DEHE06180000tRF4", "Building_DEHE06180000tS0w", "Building_DEHE06180000E9HA", "Building_DEHE06180000tRYs"),
        }.get(code, ())
        for _bh_d, _bld_d, _st_d, _gm_d, _gx_d, _poly_d in placed_records:
            _rid_d = str(_bld_d.get("id") or "")
            if _rid_d not in _dbg_ids:
                continue
            print(f"[DBGF] {code} {_rid_d} n={_bh_d.n_edges} eave={float(_bh_d.eave_y):.1f} gmin={float(_bh_d.ground_y_min):.1f}")
            for _ii in range(_bh_d.n_edges):
                _fr = _bh_d.faces[str(_ii)]
                _L = float(_fr["L"]); _mx = float(_fr["p0"][0]) + float(_fr["ux"]) * _L * 0.5; _mz = float(_fr["p0"][1]) + float(_fr["uz"]) * _L * 0.5
                print(f"[DBGF]   e{_ii} L={_L:.1f} mid=({_mx:.1f},{_mz:.1f}) n=({float(_fr['nx']):.2f},{float(_fr['nz']):.2f}) p0=({float(_fr['p0'][0]):.1f},{float(_fr['p0'][1]):.1f})")

    # Priority detail ordering: hero/tier3, named, big area, near camera
    def prio(rec):
        bh, bld, st, gmin, gmax, poly = rec
        c = _poly_centroid(poly)
        dcam = min(math.hypot(c[0] - cx, c[1] - cz) for cx, cz in CAMERAS)
        area = float(bld.get("area_m2") or 0.0)
        return (-(int(st.get("tier", 0)) * 100000.0 + area * 8.0 + (1 if st.get("sign") else 0) * 18000.0 - dcam * 30.0))

    for rec in sorted(placed_records, key=prio):
        if bud[0] < 80:
            break
        bh, bld, st, gmin, gmax, poly = rec
        area = float(bld.get("area_m2") or 0.0)
        # per-building detail quota
        if st.get("tier", 0) >= 3:
            quota = 1190 if code == "se" else 1400
        elif area >= 1800.0:
            quota = 730 if code == "se" else 900
        elif area >= 400.0:
            quota = 440 if code == "se" else 560
        else:
            quota = 140 if code == "se" else 210
        if quota > bud[0]:
            break
        q = quota
        b_local = [q]
        # Cycle 6: reserve dock headroom so roll-up doors + dock furniture are never starved by facade windows
        if area >= 380.0 and q >= 520:
            reserve_d = 1050 if q >= 1400 else (850 if q >= 900 else 520)
            fac_cap = max(80, q - reserve_d)
            fac_tmp = [fac_cap]
            _detail_facade(sc, bh, bld, st, gmin, gmax, fac_tmp, area >= 400.0)
            spent_fac = fac_cap - fac_tmp[0]
            b_local[0] = q - spent_fac
            if b_local[0] > 220:
                _detail_docks(sc, bh, bld, st, gmin, b_local)
        else:
            _detail_facade(sc, bh, bld, st, gmin, gmax, b_local, area >= 400.0)
            if b_local[0] > 120:
                _detail_docks(sc, bh, bld, st, gmin, b_local)
        if b_local[0] > 80:
            _add_sign(sc, bh, bld, st, b_local)
        if b_local[0] > 60 and bh.roof == "flat":
            _detail_roof(sc, bh, bld, st, gmin, b_local)
        bud[0] -= (q - max(0, b_local[0]))

    detail_verts = len(sc.mesh.verts)

    # Hero: tall high-bay tower tRF4 extra pylons/pilasters & large sign (se block)
    hero_notes = []
    # Hero additions: glazed reception canopies on Briefpostzentrum / Höffner + office curtain-wall upgrades
    if code == "se":
        for bh, bld, st, gmin, gmax, poly in placed_records:
            rid_ = str(bld.get("id") or "")
            if rid_ in ("Building_DEHE06180000tRZp",):
                _add_hero_office_glazing(sc, bh, bld, st)
                hero_notes.append("tRZp_glazing")
            if st.get("is_post"):
                faces_sel, _all = _select_faces(bh, max_faces=4)
                if faces_sel:
                    try:
                        skey = _brand_sign_tex(sc, "BRIEFPOSTZENTRUM 34", bg_rgb=(226, 178, 16), fg_rgb=(18, 18, 18))
                    except Exception:
                        skey = None
                    if _add_glazed_canopy_auto(sc, faces_sel, accent="IndAccentYellow", sign_tex=skey, width_max=8.5):
                        hero_notes.append("post_canopy")
                    break
    if code == "sc":
        for bh, bld, st, gmin, gmax, poly in placed_records:
            if st.get("is_hoeffner"):
                faces_sel, _all = _select_faces(bh, max_faces=4)
                if faces_sel:
                    try:
                        skey = _brand_sign_tex(sc, "HÖFFNER KASSEL", bg_rgb=(166, 22, 20), fg_rgb=(248, 246, 240))
                    except Exception:
                        skey = None
                    if _add_glazed_canopy_auto(sc, faces_sel, accent="IndAccentRed", sign_tex=skey, width_max=10.0):
                        hero_notes.append("hoeffner_canopy")
                    break
    if code == "nm":
        for bh, bld, st, gmin, gmax, poly in placed_records:
            if str(bld.get("id") or "") == "Building_DEHE06180000tRCY":
                _add_hero_office_glazing(sc, bh, bld, st)
                hero_notes.append("tRCY_glazing")
                break
    if code == "se":
        # Chimney / stack tRY7 near Briefpostzentrum: smooth tapered concrete chimney with steel rings & red cap
        sxw, szw = 7622.26, -2617.77
        gy = float(sc.fsb.hgt_at(sxw, szw))
        _cone_world(sc, sxw, szw, gy - 0.55, gy + 11.5, 2.75, 2.15, "concrete_conc", segs=18, cap_top=False)
        _cone_world(sc, sxw, szw, gy + 11.5, gy + 17.6, 2.15, 1.85, "plinth_dark_de", segs=18, cap_top=False)
        sc.mesh.add_cylinder_world(sxw - sc.anchor_x, -(szw - sc.anchor_z), gy + 6.1 - sc.anchor_y, gy + 6.45 - sc.anchor_y, 2.68, "IndTrimDark", segs=18, cap_top=False)
        sc.mesh.add_cylinder_world(sxw - sc.anchor_x, -(szw - sc.anchor_z), gy + 11.35 - sc.anchor_y, gy + 11.75 - sc.anchor_y, 2.38, "IndTrimDark", segs=18, cap_top=False)
        sc.mesh.add_cylinder_world(sxw - sc.anchor_x, -(szw - sc.anchor_z), gy + 17.45 - sc.anchor_y, gy + 17.85 - sc.anchor_y, 2.08, "IndTrimDark", segs=18, cap_top=False)
        _cone_world(sc, sxw, szw, gy + 17.6, gy + 18.35, 1.85, 1.76, "IndTrimDark", segs=18, cap_top=False)
        sc.mesh.add_cylinder_world(sxw - sc.anchor_x, -(szw - sc.anchor_z), gy + 18.35 - sc.anchor_y, gy + 18.95 - sc.anchor_y, 1.78, "IndAccentRed", segs=18, cap_top=True)
        hero_notes.append("chimney_tRY7_tapered")
        for bh, bld, st, gmin, gmax, poly in placed_records:
            if str(bld.get("id")) == "Building_DEHE06180000tRF4":
                c = _poly_centroid(poly)
                faces_sel, _all = _select_faces(bh, max_faces=4)
                for _, fr in faces_sel[:2]:
                    L = float(fr["L"])
                    for uu in (0.6, L * 0.5, L - 0.6):
                        _emit_face_quad_auto(sc, fr, uu - 0.35, uu + 0.35, float(bh.plinth_top_y), float(bh.eave_y), 0.02, 0.16, "IndTrimDark", uv_scale=0.5)
                _add_exterior_stair_shaft(sc, bh, bld, st)
                top_m = float(bh.eave_y) + 0.55
                _cyl_world(sc, c[0], c[1], top_m - 0.4, top_m + 6.4, 0.16, "GalvSteelDE", segs=8, cap_top=True)
                _cyl_world(sc, c[0], c[1], top_m + 6.4, top_m + 6.9, 0.20, "IndAccentRed", segs=8, cap_top=True)
                hero_notes.append("highbay_tRF4_stair")
                break

    # Cycle 7: Branded rooftop giant letter frames (steel lattice truss + twin-faced branded board)
    # above hero roof parapets across ALL 6 blocks: BRIEFPOSTZENTRUM 34 / DEUTSCHE POST (nw/se),
    # HOEFFNER KASSEL (sc), LINDE KUEHLHAUS (sw/sc), plus nm (ADOLF WUERTH / DOEKA / OTTO-HAHN)
    # and ne (ALLIANCE HEALTHCARE / DEUTSCHE POST) using their free vertex headroom.
    roof_sign_recs = {}
    for rec in placed_records:
        rid_ = str(rec[1].get("id") or "")
        roof_sign_recs[rid_] = rec

    def _place_roof_sign(rid_, edge_idx, text, bg, fg, width, lift=1.15, tag=None, board_h=None):
        rec_ = roof_sign_recs.get(rid_)
        if rec_ is None:
            return False
        bh_, bld_, st_, gmin_, gmax_, poly_ = rec_
        try:
            skey_ = _roof_sign_tex(sc, text, bg_rgb=bg, fg_rgb=fg)
        except Exception:
            skey_ = None
        ok_rs = _add_roof_sign(sc, bh_, edge_idx, text, bg, fg, width=width, board_h=board_h, lift=lift, sign_key=skey_)
        if not ok_rs:
            ok_rs = _add_roof_sign(sc, bh_, edge_idx, text, bg, fg, width=width, board_h=board_h, lift=lift, sign_key=skey_, roof_din=1.35)
        if not ok_rs:
            ok_rs = _add_roof_sign(sc, bh_, edge_idx, text, bg, fg, width=width, board_h=board_h, lift=lift, sign_key=skey_, roof_din=2.6)
        if ok_rs:
            hero_notes.append(tag or f"roof_sign_{edge_idx}")
            if os.environ.get("KS084_DBG_FACES"):
                _fr_d = bh_.faces.get(str(edge_idx))
                if _fr_d is not None:
                    _L_d = float(_fr_d["L"]); _mx_d = float(_fr_d["p0"][0]) + float(_fr_d["ux"]) * _L_d * 0.5; _mz_d = float(_fr_d["p0"][1]) + float(_fr_d["uz"]) * _L_d * 0.5
                    print(f"[DBGR] {code} {tag} {rid_} e{edge_idx} L={_L_d:.1f} mid=({_mx_d:.1f},{_mz_d:.1f}) n=({float(_fr_d['nx']):.2f},{float(_fr_d['nz']):.2f}) W={width} lift={lift} bh={board_h}")
        return ok_rs

    if code == "nw":
        _place_roof_sign("Building_DEHE06180000tRzo", 2, "BRIEFPOSTZENTRUM 34", (226, 178, 16), (18, 18, 18), 28.0, lift=1.15, tag="roof_BRIEFPOST_34")
        _place_roof_sign("Building_DEHE06180000tRzo", 0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 22.0, lift=1.15, tag="roof_POST_back")
    if code == "nm":
        _place_roof_sign("Building_DEHE06180000tRDb", 0, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 28.0, lift=1.65, tag="roof_WUERTH_nm")
        _place_roof_sign("Building_DEHE06180000tRDb", 2, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 24.0, lift=1.50, tag="roof_WUERTH_nm_back")
        _place_roof_sign("Building_DEHE06180000tRDb", 3, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 22.0, lift=1.65, tag="roof_WUERTH_nm_w")
        _place_roof_sign("Building_DEHE06180000tRDr", 0, "DOEKA FEUERLOESCHER", (188, 26, 22), (248, 248, 244), 28.0, lift=1.60, tag="roof_DOEKA_nm")
        _place_roof_sign("Building_DEHE06180000tRDr", 2, "DOEKA FEUERLOESCHER", (188, 26, 22), (248, 248, 244), 22.0, lift=1.45, tag="roof_DOEKA_nm_side")
        _place_roof_sign("Building_DEHE06180000tRDr", 4, "DOEKA FEUERLOESCHER", (188, 26, 22), (248, 248, 244), 22.0, lift=1.60, tag="roof_DOEKA_nm_s")
        _place_roof_sign("Building_DEHE06180000tRCY", 0, "BUEROZENTRUM", (18, 52, 124), (246, 247, 250), 20.0, lift=1.45, tag="roof_BUERO_nm")
        _place_roof_sign("Building_DEHE06180000tRCY", 17, "BUEROZENTRUM", (18, 52, 124), (246, 247, 250), 16.0, lift=1.65, tag="roof_BUERO_nm_w")
        _place_roof_sign("Building_DEHE06180000tRzY", 2, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 26.0, lift=1.55, tag="roof_WALDAU_nm_s")
        _place_roof_sign("Building_DEHE06180000tRzo", 3, "BRIEFPOSTZENTRUM 34", (226, 178, 16), (18, 18, 18), 26.0, lift=1.65, tag="roof_BRIEFPOST_nm_face")
    if code == "ne":
        _place_roof_sign("Building_DEHE06180000tRAF", 0, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 32.0, lift=1.65, tag="roof_ALLIANCE_ne")
        _place_roof_sign("Building_DEHE06180000tRAF", 8, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 30.0, lift=1.45, tag="roof_ALLIANCE_ne_e")
        _place_roof_sign("Building_DEHE06180000tRAF", 1, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 30.0, lift=1.65, tag="roof_ALLIANCE_ne_s")
        _place_roof_sign("Building_DEHE06180000tRDq", 0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 32.0, lift=1.65, tag="roof_POST_NE")
        _place_roof_sign("Building_DEHE06180000tRDq", 2, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 30.0, lift=1.65, tag="roof_POST_NE_s")
        _place_roof_sign("Building_DEHE06180000tREC", 3, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 30.0, lift=1.35, tag="roof_WALDAU_NE")
        _place_roof_sign("Building_DEHE06180000tREC", 6, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 28.0, lift=1.35, tag="roof_WALDAU_NE_b")
        _place_roof_sign("Building_DEHE06180000tREC", 12, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 28.0, lift=1.60, tag="roof_POST_NE_hall_s")
        _place_roof_sign("Building_DEHE06180000tREC", 16, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 30.0, lift=1.55, tag="roof_WALDAU_NE_w")
    if code == "se":
        _place_roof_sign("Building_DEHE06180000E9Hp", 4, "BRIEFPOSTZENTRUM 34", (226, 178, 16), (18, 18, 18), 28.0, lift=1.15, tag="roof_BRIEFPOST_E9Hp")
        _place_roof_sign("Building_DEHE06180000E9Hp", 0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 22.0, lift=1.15, tag="roof_POST_E9Hp_n")
        _place_roof_sign("Building_DEHE06180000E9Hp", 7, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 16.5, lift=1.15, tag="roof_POST_E9Hp_w")
        _place_roof_sign("Building_DEHE06180000tS0p", 0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 24.0, lift=1.05, tag="roof_POST_tS0p")
        _place_roof_sign("Building_DEHE06180000tS0p", 2, "BRIEFPOSTZENTRUM 34", (226, 178, 16), (18, 18, 18), 34.0, lift=1.60, tag="roof_BRIEFPOST_tS0p_sw")
        _place_roof_sign("Building_DEHE06180000tS0p", 3, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 32.0, lift=1.60, tag="roof_POST_tS0p_nw")
        _place_roof_sign("Building_DEHE06180000tS0q", 3, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 30.0, lift=1.55, tag="roof_POST_tS0q_w")
        _place_roof_sign("Building_DEHE06180000tRF4", 0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 22.0, lift=1.90, tag="roof_POST_tRF4_s")
    if code == "sc":
        _place_roof_sign("way/52007898", 14, "HÖFFNER KASSEL", (166, 22, 20), (248, 246, 240), 30.0, lift=1.25, tag="roof_HOEFFNER_s")
        _place_roof_sign("way/52007898", 15, "HÖFFNER KASSEL", (166, 22, 20), (248, 246, 240), 26.0, lift=1.25, tag="roof_HOEFFNER_w")
        _place_roof_sign("way/52007898", 8, "HÖFFNER KASSEL", (166, 22, 20), (248, 246, 240), 24.0, lift=1.25, tag="roof_HOEFFNER_se")
        _place_roof_sign("way/126765412", 3, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248), 22.0, lift=1.0, tag="roof_LINDE_412")
        _place_roof_sign("way/198875363", 3, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248), 24.0, lift=1.0, tag="roof_LINDE_363")
    if code == "sw":
        _place_roof_sign("way/126766236", 5, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248), 30.0, lift=1.15, tag="roof_LINDE_main_s")
        _place_roof_sign("way/126766236", 11, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248), 26.0, lift=1.15, tag="roof_LINDE_main_dock")
        _place_roof_sign("way/198712580", 0, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248), 22.0, lift=1.0, tag="roof_LINDE_580_ov")
        _place_roof_sign("way/52007898", 3, "HÖFFNER KASSEL", (166, 22, 20), (248, 246, 240), 24.0, lift=1.1, tag="roof_HOEFFNER_sw")

    # Cycle 9: giant brand fascia bands on upper walls of arterial-facing halls (sv_commons_02/06, diag_corridor_01)
    try:
        if code == "nm":
            for rid_b, eidx_b, txt_b, bg_b, fg_b, wmax_b in (
                ("Building_DEHE06180000tRDb", 1, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 19.0),
                ("Building_DEHE06180000tRDb", 3, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 19.0),
                ("Building_DEHE06180000tRDb", 2, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 24.0),
                ("Building_DEHE06180000tRCY", 17, "BUEROZENTRUM", (18, 52, 124), (246, 247, 250), 12.0),
                ("Building_DEHE06180000tRDr", 0, "DOEKA FEUERLOESCHER", (188, 26, 22), (248, 248, 244), 22.0),
                ("Building_DEHE06180000tRzY", 2, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 24.0),
            ):
                rec_b = roof_sign_recs.get(rid_b)
                if rec_b is not None:
                    if _add_wall_brand_band(sc, rec_b[0], eidx_b, txt_b, bg_b, fg_b, width_max=wmax_b):
                        hero_notes.append(f"wallband_{eidx_b}_{rid_b[-4:]}")
        elif code == "ne":
            for rid_b, eidx_b, txt_b, bg_b, fg_b, wmax_b in (
                ("Building_DEHE06180000tRAF", 0, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 24.0),
                ("Building_DEHE06180000tRAF", 1, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 26.0),
                ("Building_DEHE06180000tRAF", 8, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 26.0),
                ("Building_DEHE06180000tRAF", 5, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 26.0),
                ("Building_DEHE06180000tRAF", 4, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 17.0),
                ("Building_DEHE06180000tRDq", 0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 22.0),
                ("Building_DEHE06180000tRDq", 2, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 24.0),
                ("Building_DEHE06180000tREC", 16, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 26.0),
                ("Building_DEHE06180000tREC", 12, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 24.0),
            ):
                rec_b = roof_sign_recs.get(rid_b)
                if rec_b is not None:
                    if _add_wall_brand_band(sc, rec_b[0], eidx_b, txt_b, bg_b, fg_b, width_max=wmax_b):
                        hero_notes.append(f"wallband_{eidx_b}_{rid_b[-4:]}")
        elif code == "se":
            for rid_b, eidx_b, txt_b, bg_b, fg_b, wmax_b in (
                ("Building_DEHE06180000tS0p", 2, "BRIEFPOSTZENTRUM 34", (226, 178, 16), (18, 18, 18), 30.0),
                ("Building_DEHE06180000tS0p", 3, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 28.0),
                ("Building_DEHE06180000tS0q", 3, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 22.0),
            ):
                rec_b = roof_sign_recs.get(rid_b)
                if rec_b is not None:
                    if _add_wall_brand_band(sc, rec_b[0], eidx_b, txt_b, bg_b, fg_b, width_max=wmax_b):
                        hero_notes.append(f"wallband_{eidx_b}_{rid_b[-4:]}")
    except Exception as _e_wb:
        print(f"[KS-084] wallband err {code}: {_e_wb}")

    # Street trees (native forest entries, zero GLB tris) — mixed species: linden / oak / birch
    trees = _select_trees_for_block(tree_cands, qbbox, global_trees, tree_target)
    for i, (tx, tz) in enumerate(trees):
        sel = (i * 7 + pid * 3) % 12
        if sel < 6:
            sp = "linden"
        elif sel < 10:
            sp = "oak"
        else:
            sp = "birch"
        sc_scale = 0.78 + 0.12 * ((i * 3 + pid) % 4)  # 0.78..1.14 wider crown variation
        sc.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=round(sc_scale, 2), yaw_deg=float((i * 53 + pid * 31) % 360))
        if sc.tree_instances:
            sc.tree_instances[-1]["species"] = sp

    # NVV stop pylons at exact FSB pole coordinates inside block
    # Cycle 6: keep 1 rich mapkit stop pylon per block, use vertex-optimised authentic H-Tafel pylons
    # (~60 verts vs 894) for repeated stops so nw/sc/se regain clean vertex headroom.
    poles_here = []
    rich_pylon_used = False
    for pl in gt["fsb"]["stops"]["places"]:
        for pole in pl["poles"]:
            px, pz = float(pole["x"]), float(pole["z"])
            if _block_code_for(px, pz) != code:
                continue
            rf = _nearest_road_frame(sc, gt, px, pz)
            yaw_p = (rf[1] + 90.0) if rf is not None else 0.0
            try:
                if not rich_pylon_used:
                    furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=yaw_p)
                    rich_pylon_used = True
                else:
                    _add_nvv_pylon_light(sc, px, pz, yaw_p)
                poles_here.append((px, pz))
            except Exception as e:
                print(f"[KS-084] pylon err {code} ({px},{pz}): {e}")

    # NVV arched glass shelters assigned to this block
    shelters_here = []
    for s in shelters:
        if s.get("block", _block_code_for(s["cx"], s["cz"])) == code:
            _add_nvv_shelter(sc, s["cx"], s["cz"], s["yaw"], bays=2)
            shelters_here.append(s)

    # Low boundary rails near shelters/poles
    rail_count = 0
    rail_bud = [260]
    for s in shelters_here:
        if rail_bud[0] < 60 or rail_count >= 2:
            break
        # try offset behind shelter (opposite open front) along side
        rad = math.radians(float(s["yaw"]))
        c, syaw = math.cos(rad), math.sin(rad)
        for off_sign in (-1.0, 1.0):
            for along in (-3.2, 3.2, 0.0):
                # behind shelter = local -Y direction -> world (s? local +Y world=(-syaw,-c)); -Y world=(syaw, c)
                bx = s["cx"] + syaw * 2.6 * off_sign + c * along
                bz = s["cz"] + c * 2.6 * off_sign - syaw * along
                p0 = (bx - c * 3.0, bz + syaw * 3.0)
                p1 = (bx + c * 3.0, bz - syaw * 3.0)
                if not all(x0 + 1 <= q[0] <= x1 - 1 and z0 + 1 <= q[1] <= z1 - 1 for q in (p0, p1)):
                    continue
                if _add_boundary_rail(sc, p0, p1, n_posts=3):
                    rail_count += 1
                    rail_bud[0] -= 110
                    break
            if rail_count >= 2:
                break
    # also one rail near a pole if less than 2
    if rail_count < 2 and poles_here:
        px, pz = poles_here[0]
        rf = _nearest_road_frame(sc, gt, px, pz)
        if rf is not None:
            yaw_r = math.radians(rf[1])
            c, s_ = math.cos(yaw_r), math.sin(yaw_r)
            for ogx, ogy in ((5.0, -3.0), (-5.0, -3.0), (5.0, 3.0), (-5.0, 3.0)):
                cx = px + ogx * c - ogy * s_
                cz = pz - (ogx * s_ + ogy * c)
                if not (x0 + 2 <= cx <= x1 - 2 and z0 + 2 <= cz <= z1 - 2):
                    continue
                p0 = (cx - c * 3.0, cz + s_ * 3.0)
                p1 = (cx + c * 3.0, cz - s_ * 3.0)
                if _add_boundary_rail(sc, p0, p1, n_posts=3):
                    rail_count += 1
                    break

    # Grass curb islands near stops (1-2 per block where clear)
    island_count = 0
    isl_bud = [160]
    isl_anchors = [(s["cx"], s["cz"], s["yaw"]) for s in shelters_here] + [(p[0], p[1], 0.0) for p in poles_here]
    for ax_, az_, yaw_s in isl_anchors:
        if island_count >= 2 or isl_bud[0] < 60:
            break
        rad = math.radians(float(yaw_s))
        c, syaw = math.cos(rad), math.sin(rad)
        for ox, oy in ((0.0, -4.8), (0.0, 4.8), (7.0, -4.8), (-7.0, -4.8), (0.0, -7.5)):
            cx = ax_ + ox * c - oy * syaw
            cz = az_ - (ox * syaw + oy * c)
            if not (x0 + 4 <= cx <= x1 - 4 and z0 + 4 <= cz <= z1 - 4):
                continue
            if _add_grass_island(sc, cx, cz, math.degrees(rad), length=5.4, width=2.1, bud=isl_bud):
                island_count += 1
                break

    # Sidewalk/curb ribbons along clear FSB road edges inside this block (chunked <= 55 m, audit-smooth)
    sw_bud = [2200]
    sw_added = 0
    cand_roads = []
    for r in gt["fsb"]["roads"]:
        rc = str(r.get("road_class") or "")
        if rc not in ("secondary", "tertiary", "unclassified", "residential", "service"):
            continue
        if float(r.get("width_m") or 0.0) < 4.2:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        segs_raw = []
        cur = []
        for px, pz in pts:
            if x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2:
                cur.append((px, pz))
            else:
                if len(cur) >= 2:
                    segs_raw.append(cur)
                cur = []
        if len(cur) >= 2:
            segs_raw.append(cur)
        for seg in segs_raw:
            L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
            if L < 24.0:
                continue
            # split into chunks <= 55 m so each curb profile stays audit-smooth
            chunks = []
            cur_c = [seg[0]]
            cl = 0.0
            for i in range(len(seg) - 1):
                a, b = seg[i], seg[i + 1]
                d = math.hypot(b[0] - a[0], b[1] - a[1])
                if d < 1e-6:
                    continue
                nstep = max(1, int(math.ceil(d / 55.0)))
                for k in range(nstep):
                    t0, t1 = k / nstep, (k + 1) / nstep
                    p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                    p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                    if cl + d / nstep > 55.0 and len(cur_c) >= 2:
                        chunks.append(cur_c)
                        cur_c = [p0]
                        cl = 0.0
                    cur_c.append(p1)
                    cl += d / nstep
            if len(cur_c) >= 2:
                chunks.append(cur_c)
            for ch in chunks:
                if len(ch) < 2:
                    continue
                # separate consecutive chunks by >=1.2m so each sidewalk/curb is an isolated smooth component
                if len(chunks) > 1:
                    ch = list(ch)
                    for _trim in range(2):
                        if len(ch) < 2:
                            break
                        a0, a1 = ch[0], ch[1]
                        d0 = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
                        if d0 > 1.6:
                            t = 0.6 / d0
                            ch[0] = (a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t)
                            b0, b1 = ch[-2], ch[-1]
                            d1 = math.hypot(b1[0] - b0[0], b1[1] - b0[1])
                            if d1 > 1.6:
                                t1 = 0.6 / d1
                                ch[-1] = (b1[0] + (b0[0] - b1[0]) * t1, b1[1] + (b0[1] - b1[1]) * t1)
                            break
                        ch.pop(0)
                Lc = sum(math.hypot(ch[i + 1][0] - ch[i][0], ch[i + 1][1] - ch[i][1]) for i in range(len(ch) - 1))
                if Lc < 14.0:
                    continue
                mid = ch[len(ch) // 2]
                dcam = min(math.hypot(mid[0] - cx, mid[1] - cz) for cx, cz in CAMERAS)
                score = -(1 if rc in ("secondary", "tertiary") else 0) * 110.0 + dcam * 0.22 - Lc * 0.15
                cand_roads.append((score, ch, Lc, rc, float(r.get("width_m") or 0.0)))
    cand_roads.sort(key=lambda t: t[0])
    for _sc, ch, Lc, rc, w in cand_roads:
        if sw_added >= 14 or sw_bud[0] < 60:
            break
        if _try_add_sidewalk(sc, ch, side=1, bud=sw_bud):
            sw_added += 1

    # Painted RM_* parking/dock stripes on asphalt aprons
    rm_count = _add_rm_parking_markings(sc, qbbox, [500], cap=(54 if code == "se" else 70))

    # ----------------------------------------------------------------
    # Cycle 3 additions: lamp rows, stop furniture, crossings/signals,
    # parked trucks/trailers, yard perimeter fencing
    # ----------------------------------------------------------------
    lamp_bud = [900]
    lamp_count = 0
    placed_lamp_pts = []
    # 1) Galvanized LED streetlamp rows along main & secondary FSB road shoulders inside block
    lamp_roads = []
    for r in gt["fsb"]["roads"]:
        rc = str(r.get("road_class") or "")
        if rc in ("footpath", "cycleway", "steps", "track", "path"):
            continue
        w = float(r.get("width_m") or 0.0)
        if w < 4.2 or w > 28.0:
            continue
        pts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        segs_raw = []
        cur = []
        for px, pz in pts:
            if x0 + 2.2 <= px <= x1 - 2.2 and z0 + 2.2 <= pz <= z1 - 2.2:
                cur.append((px, pz))
            else:
                if len(cur) >= 2:
                    segs_raw.append(cur)
                cur = []
        if len(cur) >= 2:
            segs_raw.append(cur)
        for seg in segs_raw:
            L = sum(math.hypot(seg[i + 1][0] - seg[i][0], seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
            if L >= 18.0:
                pri = 0 if rc in ("secondary", "tertiary", "tertiary_link") else (1 if rc in ("unclassified", "residential") else 2)
                lamp_roads.append((pri, -L, seg, rc, w))
    lamp_roads.sort(key=lambda t: (t[0], t[1]))
    for _pri, _nL, seg, rc, w in lamp_roads:
        if lamp_count >= 12 or lamp_bud[0] < 60:
            break
        # resample segment at 26 m spacing and place 1 lamp at verified non-asphalt shoulder point
        cum = [0.0]
        for i in range(1, len(seg)):
            cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
        total = cum[-1]
        n_st = max(1, int(total // 26.0))
        for k in range(n_st):
            if lamp_count >= 12 or lamp_bud[0] < 60:
                break
            s_t = (k + 0.5) * (total / n_st)
            for i in range(len(seg) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(seg) - 2:
                    t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                    ax_, az_ = seg[i]
                    bx_, bz_ = seg[i + 1]
                    dx_, dz_ = bx_ - ax_, bz_ - az_
                    Ls = math.hypot(dx_, dz_) or 1.0
                    ux_, uz_ = dx_ / Ls, dz_ / Ls
                    nx_, nz_ = -uz_, ux_
                    sx_, sz_ = ax_ + dx_ * t, az_ + dz_ * t
                    for sgn in (1.0, -1.0):
                        chosen_pt = None
                        start_d = max(0.8, w * 0.5 - 1.8)
                        for step_i in range(0, 30):
                            d = start_d + step_i * 0.45
                            qx = sx_ + nx_ * sgn * d
                            qz = sz_ + nz_ * sgn * d
                            if not (x0 + 2.2 <= qx <= x1 - 2.2 and z0 + 2.2 <= qz <= z1 - 2.2):
                                break
                            if not sc.is_asphalt(qx, qz):
                                # ensure 1.2m around pole clear of asphalt & buildings
                                ok_p = True
                                for ai in range(4):
                                    ang = ai * math.tau / 4.0
                                    if sc.is_asphalt(qx + math.cos(ang) * 0.8, qz + math.sin(ang) * 0.8):
                                        ok_p = False
                                        break
                                if ok_p and "_bld_polys" in gt:
                                    for poly in gt["_bld_polys"]:
                                        if _dist_to_poly(qx, qz, poly) < 1.5:
                                            ok_p = False
                                            break
                                if ok_p:
                                    chosen_pt = (qx, qz)
                                break
                        if chosen_pt is not None:
                            prev_v = len(sc.mesh.verts)
                            added_l = sc.add_lamp_row([chosen_pt], spacing=24.0, style="de_galv_led", min_dedup_m=11.0, height=8.3)
                            if added_l > 0:
                                lamp_count += added_l
                                placed_lamp_pts.append(chosen_pt)
                                lamp_bud[0] -= (len(sc.mesh.verts) - prev_v)
                            break
                    break

    # 2) Verify first non-asphalt shoulder exists before stopping, checking extra pit offsets
    furn_bud = [520]
    furn_counts = {"bench": 0, "planter": 0, "sign": 0, "bollard": 0}
    furn_anchors = [(s["cx"], s["cz"], s["yaw"], s.get("idx", 0)) for s in shelters_here]
    for sx_, sz_, syaw_, sidx_ in furn_anchors:
        if furn_bud[0] < 40:
            break
        rad = math.radians(float(syaw_))
        c_, s_ = math.cos(rad), math.sin(rad)
        # bench on one side of shelter along local +X / -X or beside pole
        if furn_counts["bench"] < 3 and furn_bud[0] > 160:
            for lx_, ly_, yaw_b in ((3.35, -0.35, syaw_ + 180.0), (-3.35, -0.35, syaw_ + 180.0), (3.6, 0.35, syaw_ + 180.0), (-3.6, 0.35, syaw_ + 180.0)):
                bx_ = sx_ + lx_ * c_ - ly_ * s_
                bz_ = sz_ - (lx_ * s_ + ly_ * c_)
                if not (x0 + 1.5 <= bx_ <= x1 - 1.5 and z0 + 1.5 <= bz_ <= z1 - 1.5):
                    continue
                if sc.is_asphalt(bx_, bz_):
                    continue
                if all(sc.is_asphalt(bx_ + gx, bz_ + gz) for gx, gz in ((0.7, 0), (-0.7, 0), (0, 0.5), (0, -0.5))):
                    continue
                # check no asphalt near bench box
                bad_b = False
                for gx in (-0.9, 0.0, 0.9):
                    for gz in (-0.45, 0.0, 0.45):
                        if sc.is_asphalt(bx_ + gx * c_ - gz * s_, bz_ - (gx * s_ + gz * c_)):
                            bad_b = True
                            break
                    if bad_b:
                        break
                if bad_b:
                    continue
                if "_bld_polys" in gt and any(_dist_to_poly(bx_, bz_, p) < 2.2 for p in gt["_bld_polys"]):
                    continue
                try:
                    prev_v = len(sc.mesh.verts)
                    if _add_compact_bench(sc, round(bx_, 2), round(bz_, 2), yaw_b):
                        furn_counts["bench"] += 1
                        furn_bud[0] -= (len(sc.mesh.verts) - prev_v)
                        if not _obb_hits_asphalt(sc, bx_, bz_, 1.8, 0.55, yaw_b):
                            sc.register_collision_box(f"{sc.name}_bench_{int(bx_)}_{int(bz_)}", "bench", bx_, bz_, 1.8, 0.55, yaw_b, float(sc.fsb.hgt_at(bx_, bz_)), 0.9)
                        break
                except Exception:
                    pass
        # hexagonal concrete planter near stop (wider ring scan for clear non-asphalt spot)
        if furn_counts["planter"] < 2 and furn_bud[0] > 140:
            placed_pl = False
            planter_offs = [(-4.7, 0.45), (4.7, 0.45), (-4.7, -0.65), (4.7, -0.65), (0.0, -2.8)]
            for rad_d in (5.8, 7.4, 9.2, 11.0):
                for ai in range(8):
                    ang = ai * math.tau / 8.0
                    planter_offs.append((math.cos(ang) * rad_d, math.sin(ang) * rad_d))
            for lx_, ly_ in planter_offs:
                if placed_pl:
                    break
                bx_ = sx_ + lx_ * c_ - ly_ * s_
                bz_ = sz_ - (lx_ * s_ + ly_ * c_)
                if not (x0 + 2.5 <= bx_ <= x1 - 2.5 and z0 + 2.5 <= bz_ <= z1 - 2.5):
                    continue
                if any(sc.is_asphalt(bx_ + gx, bz_ + gz) for gx, gz in ((0, 0), (0.72, 0), (-0.72, 0), (0, 0.72), (0, -0.72), (0.52, 0.52), (-0.52, 0.52), (0.52, -0.52), (-0.52, -0.52))):
                    continue
                if "_bld_polys" in gt and any(_dist_to_poly(bx_, bz_, p) < 1.4 for p in gt["_bld_polys"]):
                    continue
                if any(math.hypot(bx_ - q["cx"], bz_ - q["cz"]) < 3.4 for q in shelters):
                    continue
                try:
                    prev_v = len(sc.mesh.verts)
                    # Cycle 7: lightweight precast concrete planter bowl (48-vert prism + solid green shrub pair)
                    # replaces 296-vert+texture hex planter -> clean budget headroom in nw/sw & no extra 35 KB shrub map.
                    if _add_planter_pair(sc, round(bx_, 2), round(bz_, 2), yaw=float(syaw_)):
                        furn_counts["planter"] += 1
                        furn_bud[0] -= (len(sc.mesh.verts) - prev_v) + 12
                        placed_pl = True
                        if not _obb_hits_asphalt(sc, bx_, bz_, 1.4, 1.4, float(syaw_)):
                            sc.register_collision_box(f"{sc.name}_planter_{int(bx_)}_{int(bz_)}", "planter", bx_, bz_, 1.2, 1.2, float(syaw_), float(sc.fsb.hgt_at(bx_, bz_)), 1.1)
                except Exception:
                    pass
    # Deutsche Post mailbox near Briefpostzentrum stop / Bollards near shelters
    if code == "se" and furn_bud[0] > 80:
        sp_mb = _find_clear_rect(sc, 7600.0, -2540.0, 0.6, 0.6, yaw=0.0, rmax=40.0, bld_polys=gt.get("_bld_polys"))
        if sp_mb is not None:
            try:
                furniture_de.add_deutsche_post_box(sc, sp_mb, yaw=float(_nearest_road_frame(sc, gt, sp_mb[0], sp_mb[1])[1]))
                furn_counts["bollard"] += 1
            except Exception:
                pass
    # StVO signs: Z350/Z205 at FSB sign positions via radial clear-spot scan (never on asphalt)
    stvo_count = 0
    for r in gt["fsb"]["signs"]:
        if stvo_count >= 5 or furn_bud[0] < 40:
            break
        sx_, sz_ = float(r.get("x")), float(r.get("z"))
        if not (x0 + 3.0 <= sx_ <= x1 - 3.0 and z0 + 3.0 <= sz_ <= z1 - 3.0):
            continue
        codes = [str(c) for c in (r.get("codes") or [])]
        if "205" in codes or "306" in codes or "301" in codes:
            code_s = "Z205"
        elif "350" in codes or "274" in codes:
            code_s = "Z350"
        else:
            continue
        yaw_s = math.degrees(float(r.get("yaw") or 0.0)) + 90.0
        spot = _find_stvo_spot(sc, gt, sx_, sz_, qbbox, yaw_deg=yaw_s, rmax=7.0)
        if spot is None:
            continue
        try:
            prev_v = len(sc.mesh.verts)
            _add_stvo_sign_fixed(sc, (round(spot[0], 2), round(spot[1], 2)), yaw=yaw_s, code=code_s, height=2.2)
            stvo_count += 1
            furn_bud[0] -= (len(sc.mesh.verts) - prev_v) + 10
        except Exception:
            pass

    # 2b) Roadside sidewalk furniture pockets: compact benches, litter bins, planter pairs
    road_furn = {"bench": 0, "bin": 0, "planter": 0}
    rf_bud = [260]
    for _pri, _nL, seg, rc, w in lamp_roads[:4]:
        if rf_bud[0] < 50:
            break
        cum = [0.0]
        for i in range(1, len(seg)):
            cum.append(cum[-1] + math.hypot(seg[i][0] - seg[i - 1][0], seg[i][1] - seg[i - 1][1]))
        total = cum[-1]
        if total < 22.0:
            continue
        n_pk = max(1, int(total // 30.0))
        for k in range(min(3, n_pk)):
            if rf_bud[0] < 50:
                break
            s_t = (k + 0.5) * (total / n_pk)
            for i in range(len(seg) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(seg) - 2:
                    t = (s_t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
                    ax_, az_ = seg[i]
                    bx_, bz_ = seg[i + 1]
                    dx_, dz_ = bx_ - ax_, bz_ - az_
                    Ls = math.hypot(dx_, dz_) or 1.0
                    ux_, uz_ = dx_ / Ls, dz_ / Ls
                    nx_, nz_ = -uz_, ux_
                    yaw_rd = math.degrees(math.atan2(-uz_, ux_))
                    sx_, sz_ = ax_ + dx_ * t, az_ + dz_ * t
                    for sgn in (1.0, -1.0):
                        if rf_bud[0] < 50 or (road_furn["bench"] >= 2 and road_furn["bin"] >= 2 and road_furn["planter"] >= 2):
                            break
                        start_d = max(1.0, w * 0.5 - 1.2)
                        pk_pt = None
                        for step_i in range(0, 26):
                            d = start_d + step_i * 0.45
                            qx = sx_ + nx_ * sgn * d
                            qz = sz_ + nz_ * sgn * d
                            if not (x0 + 2.6 <= qx <= x1 - 2.6 and z0 + 2.6 <= qz <= z1 - 2.6):
                                break
                            if not sc.is_asphalt(qx, qz):
                                # 2.0m clear pocket off asphalt & buildings
                                ok_pk = True
                                for ox in (-1.0, 0.0, 1.0):
                                    for oz in (-1.0, 0.0, 1.0):
                                        if sc.is_asphalt(qx + ox, qz + oz):
                                            ok_pk = False
                                            break
                                    if not ok_pk:
                                        break
                                if ok_pk and "_bld_polys" in gt:
                                    if any(_dist_to_poly(qx, qz, p) < 2.4 for p in gt["_bld_polys"]):
                                        ok_pk = False
                                if ok_pk:
                                    pk_pt = (qx, qz)
                                break
                        if pk_pt is None:
                            continue
                        px_, pz_ = pk_pt
                        if any(math.hypot(px_ - s["cx"], pz_ - s["cz"]) < 4.2 for s in shelters):
                            continue
                        if any(math.hypot(px_ - p[0], pz_ - p[1]) < 2.6 for p in poles_here):
                            continue
                        # Place a planter pair, then bench + bin alongside
                        if road_furn["planter"] < 2 and rf_bud[0] >= 28:
                            if _add_planter_pair(sc, px_, pz_, yaw_rd):
                                road_furn["planter"] += 1
                                rf_bud[0] -= 24
                        bx2 = px_ + nx_ * sgn * 1.55 + ux_ * 2.4
                        bz2 = pz_ + nz_ * sgn * 1.55 + uz_ * 2.4
                        if sc.is_asphalt(bx2, bz2):
                            bx2 = px_ + ux_ * 2.4
                            bz2 = pz_ + uz_ * 2.4
                        if not sc.is_asphalt(bx2, bz2) and rf_bud[0] >= 34:
                            if road_furn["bench"] < 2 and _add_compact_bench(sc, bx2, bz2, yaw_rd + 90.0):
                                road_furn["bench"] += 1
                                rf_bud[0] -= 30
                        bx3 = px_ - ux_ * 2.3
                        bz3 = pz_ - uz_ * 2.3
                        if not sc.is_asphalt(bx3, bz3) and rf_bud[0] >= 16:
                            if road_furn["bin"] < 2 and _add_litter_bin(sc, bx3, bz3):
                                road_furn["bin"] += 1
                                rf_bud[0] -= 14
                        break
    # Fallback roadside pockets adjacent to placed street lamps (guaranteed non-asphalt shoulder)
    for (lx0, lz0) in placed_lamp_pts:
        if rf_bud[0] < 30 or (road_furn["bench"] >= 2 and road_furn["bin"] >= 2 and road_furn["planter"] >= 2):
            break
        rf = _nearest_road_frame(sc, gt, lx0, lz0)
        yaw_rd = rf[1] if rf is not None else 0.0
        for ox, oz in ((2.4, 1.4), (-2.4, 1.4), (2.4, -1.4), (-2.4, -1.4), (0.0, 1.8), (0.0, -1.8)):
            qx, qz = lx0 + ox, lz0 + oz
            if not (x0 + 2.4 <= qx <= x1 - 2.4 and z0 + 2.4 <= qz <= z1 - 2.4):
                continue
            if any(sc.is_asphalt(qx + gx, qz + gz) for gx, gz in ((0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8))):
                continue
            if any(_dist_to_poly(qx, qz, p) < 1.8 for p in gt.get("_bld_polys", [])):
                continue
            if road_furn["planter"] < 2 and rf_bud[0] >= 28:
                if _add_planter_pair(sc, qx, qz, yaw_rd):
                    road_furn["planter"] += 1
                    rf_bud[0] -= 24
            bx2, bz2 = qx + 1.9, qz
            if not sc.is_asphalt(bx2, bz2) and road_furn["bench"] < 2 and rf_bud[0] >= 34:
                if _add_compact_bench(sc, bx2, bz2, yaw_rd + 90.0):
                    road_furn["bench"] += 1
                    rf_bud[0] -= 30
            bx3, bz3 = qx - 1.9, qz
            if not sc.is_asphalt(bx3, bz3) and road_furn["bin"] < 2 and rf_bud[0] >= 16:
                if _add_litter_bin(sc, bx3, bz3):
                    road_furn["bin"] += 1
                    rf_bud[0] -= 14
            break

    # 3) OSM crossing nodes: flush RM_* zebra / red cycle crossings + traffic signal masts
    crossing_notes = []
    cant_poles = _CANTI_POLES
    cross_nodes = []
    if "osm" in gt:
        for cn in gt["osm"].get("crossings", []):
            wx_c, wz_c = float(cn.get("wx")), float(cn.get("wz"))
            if x0 + 3 <= wx_c <= x1 - 3 and z0 + 3 <= wz_c <= z1 - 3:
                cross_nodes.append(cn)
    sig_approach_done = []
    for cn_i, cn in enumerate(cross_nodes):
        wx_c, wz_c = float(cn.get("wx")), float(cn.get("wz"))
        ctype = str(cn.get("crossing") or "unmarked")
        rf = _nearest_road_frame(sc, gt, wx_c, wz_c)
        yaw_r = rf[1] if rf is not None else 0.0
        rw = min(14.0, max(6.0, float(rf[7]) if rf is not None else 8.0))
        if ctype == "traffic_signals":
            # zebra crossing across carriageway (bars parallel to traffic); validate every quad on ground
            q1 = 0
            for bar_l in (3.6, 2.6):
                for span_l in (max(5.0, rw - 0.8), rw * 0.65, rw * 0.48):
                    q1 = _add_rm_crossing(sc, wx_c, wz_c, yaw_r, bar_len=bar_l, span_len=max(3.4, span_l), style="zebra")
                    if q1 >= 2:
                        break
                if q1 >= 2:
                    break
            # Cycle 5: cantilevered German Ampel mast arms + bolder stop bars/lane arrows at signalized junction
            cant_placed = 0
            if not any(math.hypot(wx_c - qx, wz_c - qz) < 45.0 for qx, qz in sig_approach_done):
                ap = _junction_approach_marks(sc, wx_c, wz_c, qbbox, gt, max_signs=2)
                crossing_notes.append(("approach", ap))
                cant_placed = int(ap.get("cantilevers", 0))
                sig_approach_done.append((wx_c, wz_c))
            rq = 0
            rad_r = math.radians(yaw_r)
            c_, s_ = math.cos(rad_r), math.sin(rad_r)
            sig_masts = 0
            max_masts = 1 if cant_placed >= 1 else 2
            for sgn_p in (1.0, -1.0):
                for along in (-2.4, 2.4):
                    if sig_masts >= max_masts:
                        break
                    target_r = rw * 0.5 + 1.2
                    placed_m = False
                    for extra in range(0, 26):
                        d_try = target_r + extra * 0.32
                        qx = wx_c + along * c_ + sgn_p * (-s_) * d_try
                        qz = wz_c - (along * s_ + sgn_p * c_ * d_try)
                        if not (x0 + 2 <= qx <= x1 - 2 and z0 + 2 <= qz <= z1 - 2):
                            break
                        if sc.is_asphalt(qx, qz):
                            continue
                        # check 2.4m clearance off asphalt around pole/head, and building clearance
                        ok_m = True
                        for ai in range(8):
                            ang = ai * math.tau / 8.0
                            for rr_m in (0.55, 1.0):
                                if sc.is_asphalt(qx + math.cos(ang) * rr_m, qz + math.sin(ang) * rr_m):
                                    ok_m = False
                                    break
                            if not ok_m:
                                break
                        if not ok_m:
                            continue
                        if "_bld_polys" in gt and any(_dist_to_poly(qx, qz, p) < 1.8 for p in gt["_bld_polys"]):
                            continue
                        # avoid placing a single mast where a cantilever pole already sits
                        if any(math.hypot(qx - q[0], qz - q[1]) < 2.2 for q in cant_poles):
                            continue
                        # yaw facing road approaching crossing (away from road center)
                        yaw_m = math.degrees(math.atan2(-sgn_p * c_, -sgn_p * (-s_)))
                        for dyaw in (0.0, 90.0, 180.0, 270.0):
                            if _add_traffic_signal_mast(sc, qx, qz, yaw_deg=yaw_m + dyaw, height=3.85):
                                sig_masts += 1
                                placed_m = True
                                break
                        if placed_m:
                            break
            crossing_notes.append((cn.get("id"), "signals", q1, sig_masts, cant_placed))
        else:
            # unmarked / toucan: red cycle crossing + zebra across carriageway (ground-validated sizes)
            q1 = 0
            for span_l in (max(4.6, rw - 0.8), rw * 0.72, rw * 0.52, 4.2):
                q1 = _add_rm_crossing(sc, wx_c, wz_c, yaw_r, bar_len=3.6, span_len=max(3.4, span_l), style="cycle_red")
                if q1 >= 2:
                    break
            rad_r = math.radians(yaw_r)
            c_, s_ = math.cos(rad_r), math.sin(rad_r)
            q2 = 0
            for span_l in (max(4.6, rw - 0.8), rw * 0.7, rw * 0.5, 4.2):
                q2 = _add_rm_crossing(sc, wx_c + 2.8 * c_, wz_c - 2.8 * s_, yaw_r, bar_len=3.4, span_len=max(3.4, span_l), style="zebra")
                if q2 >= 2:
                    break
            crossing_notes.append((cn.get("id"), "unmarked", q1 + q2, 0))

    # 3b) 3 more OSM traffic signal masts at remaining traffic_signals nodes in block
    oms_sig_added = 0
    if "osm" in gt:
        for ts in gt["osm"].get("traffic_signals", []):
            if oms_sig_added >= 2:
                break
            tx_s, tz_s = float(ts.get("wx")), float(ts.get("wz"))
            if not (x0 + 4 <= tx_s <= x1 - 4 and z0 + 4 <= tz_s <= z1 - 4):
                continue
            rf = _nearest_road_frame(sc, gt, tx_s, tz_s)
            if rf is None:
                continue
            yaw_r = rf[1]
            rw = min(14.0, max(6.0, float(rf[7] or 8.0)))
            rad_r = math.radians(yaw_r)
            c_, s_ = math.cos(rad_r), math.sin(rad_r)
            placed_ts = False
            for sgn_p in (1.0, -1.0):
                if placed_ts:
                    break
                for extra in range(0, 24):
                    d_try = rw * 0.5 + 1.1 + extra * 0.35
                    qx = tx_s + sgn_p * (-s_) * d_try
                    qz = tz_s - sgn_p * c_ * d_try
                    if not (x0 + 2 <= qx <= x1 - 2 and z0 + 2 <= qz <= z1 - 2):
                        break
                    if sc.is_asphalt(qx, qz):
                        continue
                    if "_bld_polys" in gt and any(_dist_to_poly(qx, qz, p) < 1.8 for p in gt["_bld_polys"]):
                        continue
                    ok_m = True
                    for ai in range(8):
                        ang = ai * math.tau / 8.0
                        if sc.is_asphalt(qx + math.cos(ang) * 0.9, qz + math.sin(ang) * 0.9):
                            ok_m = False
                            break
                    if not ok_m:
                        continue
                    if _add_traffic_signal_mast(sc, qx, qz, yaw_deg=yaw_r, height=3.8):
                        oms_sig_added += 1
                        placed_ts = True
                        break

    # 4) Cycle 6: Branded logistics vehicles backed cleanly to real loading-dock doors
    #    - Articulated DHL/logistics box semi-trailers (yellow parcel box + red cab, 15.8 m) at Briefpostzentrum / Linde / Hoeffner
    #    - Delivery vans / box trucks backed to dock doors with verified off-asphalt + terrain clearance
    #    Curated spots come from actual fitted building faces (verified with full footprint clearance + slope <= 0.21 m).
    vehicle_count = 0
    box_count = 0
    veh_bud = [1100]
    box_bud = [800]
    dock_veh_notes = []

    fitted_shells_list = []
    for (bh_s, bld_s, st_s, gm_s, gx_s, poly_s) in placed_records:
        rid_s = str(bld_s.get("id") or "")
        pxs_s = [q[0] for q in poly_s]; pzs_s = [q[1] for q in poly_s]
        fitted_shells_list.append((rid_s, poly_s, min(pxs_s), max(pxs_s), min(pzs_s), max(pzs_s)))

    def _try_dock_veh(kind, cx_v, cz_v, yaw_v, host_id=None, box_color="IndTruckWhite", cab_color="IndTruckRed", stripe_color=None):
        nonlocal vehicle_count, box_count
        # hard bbox + footprint clearance (matches probe evaluation)
        hl = 7.9 if kind == "artic" else 3.15
        hw = 1.26 if kind == "artic" else 1.09
        ext_l = hl + (0.5 if kind == "artic" else 0.35)
        ext_w = hw + (0.4 if kind == "artic" else 0.35)
        rad_v = math.radians(float(yaw_v))
        cv, sv = math.cos(rad_v), math.sin(rad_v)
        for lx in (-ext_l, -ext_l * 0.5, 0.0, ext_l * 0.5, ext_l):
            for ly in (-ext_w, 0.0, ext_w):
                qx = cx_v + lx * cv - ly * sv
                qz = cz_v - (lx * sv + ly * cv)
                if not (x0 + 1.2 <= qx <= x1 - 1.2 and z0 + 1.2 <= qz <= z1 - 1.2):
                    return False
                if sc.is_asphalt(qx, qz):
                    return False
                for (orid, opoly, ox0, ox1, oz0, oz1) in fitted_shells_list:
                    if orid == host_id:
                        continue
                    if qx < ox0 - 2.0 or qx > ox1 + 2.0 or qz < oz0 - 2.0 or qz > oz1 + 2.0:
                        continue
                    if _poly_contains(qx, qz, opoly) or _dist_to_poly(qx, qz, opoly) < 0.72:
                        return False
        # terrain slope check
        ys = []
        for lx in (-hl, 0.0, hl):
            for ly in (-hw, hw):
                qx = cx_v + lx * cv - ly * sv
                qz = cz_v - (lx * sv + ly * cv)
                try:
                    ys.append(float(sc.fsb.hgt_at(qx, qz)))
                except Exception:
                    pass
        if ys and (max(ys) - min(ys)) > 0.42:
            return False
        prev_v = len(sc.mesh.verts)
        if kind == "artic":
            ok = _add_artic_trailer(sc, cx_v, cz_v, yaw_v, box_color=box_color, cab_color=cab_color, stripe_color=stripe_color or cab_color, bud=veh_bud)
            if ok:
                vehicle_count += 1
                veh_bud[0] -= (len(sc.mesh.verts) - prev_v)
                if not _obb_hits_asphalt(sc, cx_v, cz_v, 15.4, 2.4, yaw_v):
                    sc.register_collision_box(f"{sc.name}_artic_{int(cx_v)}_{int(cz_v)}", "vehicle", cx_v, cz_v, 15.4, 2.4, yaw_v, float(sc.fsb.hgt_at(cx_v, cz_v)), 3.85)
                return ok
        else:
            ok = _add_box_truck(sc, cx_v, cz_v, yaw_v, box_color=box_color, cab_color=cab_color, bud=box_bud)
            if ok:
                box_count += 1
                box_bud[0] -= (len(sc.mesh.verts) - prev_v)
                if not _obb_hits_asphalt(sc, cx_v, cz_v, 6.2, 2.1, yaw_v):
                    sc.register_collision_box(f"{sc.name}_van_{int(cx_v)}_{int(cz_v)}", "vehicle", cx_v, cz_v, 6.2, 2.1, yaw_v, float(sc.fsb.hgt_at(cx_v, cz_v)), 3.1)
                return ok
        return False

    # Curated dock-backed vehicle slots (center cx, cz, yaw) verified against fitted faces:
    # nw (Briefpostzentrum tRzo): 2 articulated parcel semis on west side face edge1 + 4 dock vans on edge2/0
    # sw (Linde Kuehlhaus): 2 articulated semis on dock edge11 + 4 dock vans on edge5/11 + 2 vans on 198712580
    # se (Briefpostzentrum E9Hp/tS0p/E9Hm): 2 articulated semis on west dock edge7 + 5 dock vans
    # sc (Hoeffner): 2 articulated semis on side dock edge11 + 2 dock vans on edge14
    dock_vehicles = {
        "nw": [
            ("artic", 7220.12, -3223.83, 166.4, "Building_DEHE06180000tRzo", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("artic", 7217.23, -3211.85, 166.4, "Building_DEHE06180000tRzo", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("van", 7242.57, -3175.04, -103.5, "Building_DEHE06180000tRzo", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7264.76, -3169.72, -103.5, "Building_DEHE06180000tRzo", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7286.94, -3164.39, -103.5, "Building_DEHE06180000tRzo", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7278.32, -3227.90, 76.5, "Building_DEHE06180000tRzo", "IndTruckWhite", "IndAccentRed", None),
        ],
        "sw": [
            ("artic", 6974.27, -2683.45, 71.1, "way/126766236", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("artic", 6962.35, -2687.53, 71.1, "way/126766236", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("van", 6948.89, -2687.13, 71.1, "way/126766236", "IndAccentYellow", "IndAccentRed", None),
            ("van", 6925.05, -2695.30, 71.1, "way/126766236", "IndTruckWhite", "IndAccentBlue", None),
            ("van", 6947.78, -2633.36, -108.9, "way/126766236", "IndAccentYellow", "IndAccentRed", None),
            ("van", 6963.17, -2628.08, -108.9, "way/126766236", "IndTruckWhite", "IndAccentBlue", None),
            ("van", 6946.78, -2857.11, 76.5, "way/198712580", "IndAccentYellow", "IndAccentRed", None),
            ("van", 6925.87, -2862.11, 76.5, "way/198712580", "IndTruckWhite", "IndAccentBlue", None),
        ],
        "se": [
            ("artic", 7477.0, -2424.59, 175.1, "Building_DEHE06180000E9Hp", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("artic", 7475.91, -2411.78, 175.1, "Building_DEHE06180000E9Hp", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("van", 7586.35, -2441.60, 85.0, "Building_DEHE06180000E9Hp", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7558.00, -2443.20, 85.0, "Building_DEHE06180000E9Hp", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7518.17, -2487.41, 85.7, "Building_DEHE06180000E9Hm", "IndTruckWhite", "IndAccentRed", None),
            ("van", 7542.42, -2718.24, 149.8, "Building_DEHE06180000tS0p", "IndAccentYellow", "IndAccentRed", None),
        ],
        "sc": [
            ("artic", 7275.54, -2429.37, -21.0, "way/52007898", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("artic", 7280.54, -2442.39, -21.0, "way/52007898", "IndAccentYellow", "IndAccentRed", "IndAccentRed"),
            ("van", 7330.21, -2473.60, 68.0, "way/52007898", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7300.57, -2485.60, 68.0, "way/52007898", "IndAccentYellow", "IndAccentRed", None),
        ],
        "nm": [
            ("van", 7408.60, -2988.80, 76.5, "Building_DEHE06180000tRDb", "IndTruckWhite", "IndAccentRed", None),
            ("van", 7437.27, -2964.83, -13.3, "Building_DEHE06180000tRDb", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7403.55, -3048.27, -13.9, "Building_DEHE06180000tRD4", "IndTruckWhite", "IndAccentRed", None),
        ],
        "ne": [
            ("van", 7590.40, -3181.70, -101.0, "Building_DEHE06180000tRAF", "IndTruckWhite", "IndAccentBlue", None),
            ("van", 7613.20, -3184.60, -101.0, "Building_DEHE06180000tRAF", "IndAccentYellow", "IndAccentRed", None),
            ("van", 7568.21, -3237.21, 79.0, "Building_DEHE06180000tRAF", "IndTruckWhite", "IndAccentRed", None),
        ],
    }
    for (kind, cx_c, cz_c, yaw_c, host_c, box_c, cab_c, stripe_c) in dock_vehicles.get(code, []):
        if _try_dock_veh(kind, cx_c, cz_c, yaw_c, host_id=host_c, box_color=box_c, cab_color=cab_c, stripe_color=stripe_c):
            dock_veh_notes.append((kind, round(cx_c, 1), round(cz_c, 1)))
    # Cycle 10: dressing (bay-number plate + LED lens + pallet/cage props) on nm/ne van dock bays
    if code in ("nm", "ne") and dock_veh_notes:
        # find front-most face of the hosted building nearest each van and add small dock markers
        try:
            _bnk_v = _bay_number_atlas(sc)
        except Exception:
            _bnk_v = None
        for _vi, (_vk, _vx, _vz) in enumerate(dock_veh_notes[:2]):
            _host_rec = None
            _best_d = 1e9
            for _bh_v, _bld_v, _st_v, _gm_v, _gx_v, _poly_v in placed_records:
                _cxv = sum(q[0] for q in _poly_v) / len(_poly_v); _czv = sum(q[1] for q in _poly_v) / len(_poly_v)
                _dd = math.hypot(_vx - _cxv, _vz - _czv)
                if _dd < _best_d and float(_bld_v.get("area_m2") or 0) > 350.0:
                    _best_d = _dd; _host_rec = (_bh_v, _bld_v, _st_v, _gm_v, _gx_v, _poly_v)
            if _host_rec is None:
                continue
            _bh_v, _bld_v, _st_v, _gm_v, _gx_v, _poly_v = _host_rec
            _fsel_v, _ = _select_faces(_bh_v, max_faces=6)
            for _eid_v, _fr_v in _fsel_v[:4]:
                _Lv = float(_fr_v["L"])
                if _Lv < 10.0:
                    continue
                # pick face whose midpoint is closest to the van within 12 m, and whose normal faces the van
                _mxv, _mzv = float(_fr_v["p0"][0]) + float(_fr_v["ux"]) * _Lv * 0.5, float(_fr_v["p0"][1]) + float(_fr_v["uz"]) * _Lv * 0.5
                _d_m = math.hypot(_vx - _mxv, _vz - _mzv)
                _nxv, _nzv = float(_fr_v["nx"]), float(_fr_v["nz"])
                _dot_v = ((_vx - _mxv) * _nxv + (_vz - _mzv) * _nzv) / max(1e-6, _d_m)
                if _d_m > 12.5 or _dot_v < 0.25:
                    continue
                _uc_v = max(2.2, min(_Lv - 2.2, ((_vx - float(_fr_v["p0"][0])) * float(_fr_v["ux"]) + (_vz - float(_fr_v["p0"][1])) * float(_fr_v["uz"]))))
                _gy_v = float(_gm_v)
                _y0_v = _gy_v + 0.20
                # lightweight roll-up door panel + frame + LED + number plate + bumper bollards
                _emit_face_quad_auto(sc, _fr_v, _uc_v - 1.35, _uc_v + 1.35, _y0_v, _y0_v + 2.85, 0.02, 0.065, "IndDockDark", uv_scale=0.5)
                for _s_v in range(1, 4):
                    _ys_v = _y0_v + 2.85 * _s_v / 4.0
                    _emit_face_front(sc, _fr_v, _uc_v - 1.27, _uc_v + 1.27, _ys_v - 0.035, _ys_v + 0.035, 0.085, "IndTrimDark", uv_scale=0.5)
                _emit_face_front(sc, _fr_v, _uc_v - 1.43, _uc_v + 1.43, _y0_v + 2.85, _y0_v + 3.05, 0.12, "IndTrimDark", uv_scale=0.5)
                _emit_face_front(sc, _fr_v, _uc_v - 1.43, _uc_v - 1.35, _y0_v, _y0_v + 2.85, 0.12, "IndTrimDark", uv_scale=0.5)
                _emit_face_front(sc, _fr_v, _uc_v + 1.35, _uc_v + 1.43, _y0_v, _y0_v + 2.85, 0.12, "IndTrimDark", uv_scale=0.5)
                _emit_face_front(sc, _fr_v, _uc_v - 0.50, _uc_v + 0.50, _y0_v + 3.05, _y0_v + 3.26, 0.15, "IndTrimDark", uv_scale=0.5)
                _emit_face_front(sc, _fr_v, _uc_v - 0.42, _uc_v + 0.42, _y0_v + 3.10, _y0_v + 3.21, 0.18, "IndYardLight", uv_scale=0.5)
                if _bnk_v:
                    _cv = (_vi + (2 if code == "nm" else 5)) % 8
                    _emit_face_uv_rect(sc, _fr_v, _uc_v - 0.46, _uc_v + 0.46, _y0_v + 3.38, _y0_v + 3.84, 0.14, _bnk_v, (_cv / 8.0, 0.0, (_cv + 1) / 8.0, 1.0))
                for _sgnv in (-1.0, 1.0):
                    _ptv = _face_pt(_fr_v, _uc_v + _sgnv * 1.78, 0.0, 0.42)
                    if not sc.is_asphalt(_ptv[0], _ptv[2]):
                        _bgyv = float(sc.fsb.hgt_at(_ptv[0], _ptv[2])) if True else _gy_v
                        _yawv = math.degrees(math.atan2(-float(_fr_v["uz"]), float(_fr_v["ux"])))
                        _emit_oriented_box_fast(sc, _ptv[0], _ptv[2], _yawv, -0.13, 0.13, -0.13, 0.13, _bgyv - 0.22, _bgyv + 0.92, "IndHazardYellow", uv_scale=1.0, skip_bottom=True)
                        _emit_oriented_box_fast(sc, _ptv[0], _ptv[2], _yawv, -0.135, 0.135, -0.135, 0.135, _bgyv + 0.46, _bgyv + 0.64, "IndHazardBlack", uv_scale=1.0, skip_bottom=True)
                # one pallet stack or roll cage beside the bay
                _ptp = _face_pt(_fr_v, _uc_v + 2.35, 0.0, 2.25)
                if not sc.is_asphalt(_ptp[0], _ptp[2]):
                    _add_pallet_cage_prop(sc, _ptp[0], _ptp[2], math.degrees(math.atan2(-float(_fr_v["uz"]), float(_fr_v["ux"]))), kind=("cage" if _vi == 1 else "pallets"))
                break
    # Cycle 6: draw lightweight roll-up doors on the side faces where the articulated semis are backed
    extra_dock_notes = []
    for (bh_x, bld_x, st_x, gm_x, gx_x, poly_x) in placed_records:
        rid_x = str(bld_x.get("id") or "")
        if code == "nw" and rid_x == "Building_DEHE06180000tRzo":
            fr_e = bh_x.faces.get("1")
            if fr_e is not None:
                Le = float(fr_e["L"]); nde = max(1, min(8, int((Le - 4.0) / 12.5)))
                me = max(2.8, min(6.5, Le * 0.13)); ue = max(3.0, Le - 2.0 * me)
                us_e = [me + ue * ((k + 0.5) / nde) for k in range(2)]
                extra_dock_notes.append(_add_extra_dock_doors(sc, bh_x, 1, 2, door_us=us_e))
        if code == "se" and rid_x == "Building_DEHE06180000E9Hp":
            extra_dock_notes.append(_add_extra_dock_doors(sc, bh_x, 7, 2))
        if code == "sc" and rid_x == "way/52007898":
            extra_dock_notes.append(_add_extra_dock_doors(sc, bh_x, 11, 2, accent="IndAccentRed"))

    # 4b) Keep 1 light box truck per small block (nm/ne) near yard for logistics activity
    box_targets = {
        "nm": [(7385.0, -3240.0, 18.0), (7445.0, -3095.0, 195.0)],
        "ne": [(7605.0, -3295.0, 22.0), (7670.0, -3130.0, 180.0)],
    }
    box_cols = [("IndAccentYellow", "IndAccentRed"), ("IndTruckWhite", "IndAccentBlue")]
    for bi, (tx_b, tz_b, yaw_b) in enumerate(box_targets.get(code, [])):
        if box_count >= 1 or box_bud[0] < 120:
            break
        placed_b = False
        for ring in range(0, 8):
            if placed_b:
                break
            for ai in range(8):
                ang = ai * math.tau / 8.0 + ring * 0.45
                cx_b = tx_b + math.cos(ang) * ring * 3.0
                cz_b = tz_b + math.sin(ang) * ring * 3.0
                if not (x0 + 5.0 <= cx_b <= x1 - 5.0 and z0 + 5.0 <= cz_b <= z1 - 5.0):
                    continue
                rad_b = math.radians(yaw_b)
                cb_, sb_ = math.cos(rad_b), math.sin(rad_b)
                ok_b = True
                for vx_ in (-3.4, 0.0, 3.4):
                    for vy_ in (-1.35, 0.0, 1.35):
                        qx = cx_b + vx_ * cb_ - vy_ * sb_
                        qz = cz_b - (vx_ * sb_ + vy_ * cb_)
                        if sc.is_asphalt(qx, qz):
                            ok_b = False
                            break
                        if "_bld_polys" in gt and any(_poly_contains(qx, qz, p) or _dist_to_poly(qx, qz, p) < 1.1 for p in gt["_bld_polys"]):
                            ok_b = False
                            break
                    if not ok_b:
                        break
                if not ok_b:
                    continue
                prev_v = len(sc.mesh.verts)
                col_pair = box_cols[bi % len(box_cols)]
                if _add_box_truck(sc, cx_b, cz_b, yaw_b, box_color=col_pair[0], cab_color=col_pair[1], bud=box_bud):
                    box_count += 1
                    box_bud[0] -= (len(sc.mesh.verts) - prev_v) + 20
                    placed_b = True
                    if not _obb_hits_asphalt(sc, cx_b, cz_b, 6.2, 2.1, yaw_b):
                        sc.register_collision_box(f"{sc.name}_boxtruck_{bi}", "vehicle", cx_b, cz_b, 6.2, 2.1, yaw_b, float(sc.fsb.hgt_at(cx_b, cz_b)), 3.1)
                break

    # 4c) Cycle 4: painted dock-lane RM_* directional arrows on apron lanes beside large loading faces
    dock_arrows = 0
    da_bud = [420]
    for bh_d, bld_d, st_d, gmin_d, gmax_d, poly_d in sorted(placed_records, key=lambda r_: -float(r_[1].get("area_m2") or 0.0)):
        if dock_arrows >= 8 or da_bud[0] < 40:
            break
        if float(bld_d.get("area_m2") or 0.0) < 900.0:
            continue
        f_d, _all_d = _select_faces(bh_d, max_faces=4)
        if not f_d:
            continue
        fr_d = f_d[0][1]
        L_d = float(fr_d["L"])
        if L_d < 18.0:
            continue
        ux_d, uz_d = float(fr_d["ux"]), float(fr_d["uz"])
        yaw_along = math.degrees(math.atan2(-uz_d, ux_d))
        for frac in (0.22, 0.38, 0.50, 0.62, 0.78):
            if dock_arrows >= 8 or da_bud[0] < 40:
                break
            u_c = L_d * frac
            placed_a = False
            for d_off in (5.2, 6.4, 4.4, 7.6, 9.0, 10.6, 12.5, 14.5, 3.6, 16.5):
                if dock_arrows >= 8 or da_bud[0] < 40 or placed_a:
                    break
                pt_a = _face_pt(fr_d, u_c, 0.0, d_off)
                if not (x0 + 3.0 <= pt_a[0] <= x1 - 3.0 and z0 + 3.0 <= pt_a[1] <= z1 - 3.0):
                    continue
                if not sc.is_asphalt(pt_a[0], pt_a[1]):
                    continue
                n_pl = _add_rm_arrow(sc, pt_a[0], pt_a[1], yaw_along + (0.0 if frac < 0.5 else 180.0))
                if n_pl >= 2:
                    dock_arrows += 1
                    da_bud[0] -= 16
                    placed_a = True
    # 4c-fallback: dock-lane arrows painted along wide internal service aprons inside the block
    if dock_arrows < 4:
        for r in gt["fsb"]["roads"]:
            if dock_arrows >= 8 or da_bud[0] < 40:
                break
            rc = str(r.get("road_class") or "")
            w = float(r.get("width_m") or 0.0)
            if rc not in ("service", "unclassified", "tertiary", "secondary") or w < 7.5:
                continue
            pts_r = [(float(p[0]), float(p[2])) for p in r["pts"]]
            for pi in range(len(pts_r) - 1):
                if dock_arrows >= 8 or da_bud[0] < 40:
                    break
                ax_r, az_r = pts_r[pi]
                bx_r, bz_r = pts_r[pi + 1]
                dx_r, dz_r = bx_r - ax_r, bz_r - az_r
                L_r = math.hypot(dx_r, dz_r)
                if L_r < 8.0:
                    continue
                mx_r, mz_r = 0.5 * (ax_r + bx_r), 0.5 * (az_r + bz_r)
                if not (x0 + 4.0 <= mx_r <= x1 - 4.0 and z0 + 4.0 <= mz_r <= z1 - 4.0):
                    continue
                yaw_r = math.degrees(math.atan2(-dz_r / L_r, dx_r / L_r))
                if _add_rm_arrow(sc, mx_r, mz_r, yaw_r) >= 2:
                    dock_arrows += 1
                    da_bud[0] -= 16

    # 5) Cycle 6: Closed rectangular perimeter security fence loops with sliding gates, barrier booms & booths
    fence_count = 0
    fence_bud = [2100]
    fence_spans = []
    loop_notes = []
    PERIM_LOOPS = {
        "nw": ([(6946.0, -3320.0), (6924.0, -3241.0), (6888.0, -3251.0), (6910.0, -3330.0)], 2, (6898.2, -3296.7), "WELLPAPPEN", (118, 62, 26), (246, 242, 234)),
        "nm": ([(7396.0, -3089.0), (7445.0, -3078.0), (7434.0, -3031.0), (7385.0, -3042.0)], 2, (7404.4, -3040.1), "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242)),
        "ne": ([(7581.0, -3284.0), (7534.0, -3294.0), (7539.0, -3320.0), (7587.0, -3310.0)], 1, (7533.2, -3309.5), "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242)),
        "sw": ([(6935.0, -2593.0), (6890.0, -2599.0), (6894.0, -2624.0), (6939.0, -2618.0)], 2, (6922.6, -2622.6), "LINDE KUEHLHAUS", (18, 52, 132), (245, 246, 248)),
        "sc": ([(7303.0, -2655.0), (7311.0, -2687.0), (7332.0, -2682.0), (7324.0, -2649.0)], 2, (7329.0, -2659.3), "HÖFFNER LOGISTIK", (166, 22, 20), (248, 246, 240)),
        "se": ([(7634.0, -2537.0), (7566.0, -2560.0), (7579.0, -2598.0), (7647.0, -2574.0)], 2, (7617.7, -2581.8), "DEUTSCHE POST", (226, 178, 16), (18, 18, 18)),
    }
    if code in PERIM_LOOPS and "_bld_polys" in gt:
        lp_corners, lp_gate_idx, lp_booth, lp_text, lp_bg, lp_fg = PERIM_LOOPS[code]
        prev_v = len(sc.mesh.verts)
        res_loop = None
        try:
            res_loop = _add_perimeter_loop(sc, lp_corners, qbbox, lp_gate_idx, lp_booth, lp_text, lp_bg, lp_fg, bld_polys=gt["_bld_polys"])
        except Exception as e:
            print(f"[KS-084] loop err {code}: {e}")
            res_loop = None
        if res_loop is not None:
            fence_count += res_loop["spans"]
            fence_spans.extend(res_loop["span_mids"])
            fence_bud[0] -= (len(sc.mesh.verts) - prev_v) + 30
            loop_notes.append(("loop", res_loop["spans"], res_loop["gate"], res_loop["booth"], res_loop["verts"]))

    # Cycle 8: secondary yard fence returns on adjacent halls (up to 2 extra validated spans per block)
    extra_fence = 0
    if loop_notes and fence_bud[0] > 240:
        extra_bud = [380]
        for bh_e, bld_e, st_e, gmin_e, gmax_e, poly_e in sorted(placed_records, key=lambda r_: -float(r_[1].get("area_m2") or 0.0))[:14]:
            if extra_fence >= 2 or extra_bud[0] < 120:
                break
            if float(bld_e.get("area_m2") or 0.0) < 550.0:
                continue
            f_sel_e, _all_e = _select_faces(bh_e, max_faces=6)
            for _eid_e, fr_e in f_sel_e[:4]:
                if extra_fence >= 2 or extra_bud[0] < 120:
                    break
                Le = float(fr_e["L"])
                if Le < 12.0:
                    continue
                u0e = Le * 0.28
                u1e = min(Le - 1.2, u0e + 12.5)
                if u1e - u0e < 8.0:
                    continue
                placed_x = False
                for d_off in (7.5, 5.5, 9.5, 6.5, 11.5, 13.5, 16.0, 19.0, 5.0, -5.0):
                    if extra_fence >= 2 or extra_bud[0] < 120 or placed_x:
                        break
                    pa_e = _face_pt(fr_e, u0e, 0.0, d_off)
                    pb_e = _face_pt(fr_e, u1e, 0.0, d_off)
                    p0e, p1e = (pa_e[0], pa_e[2]), (pb_e[0], pb_e[2])
                    if not all(x0 + 1.5 <= q[0] <= x1 - 1.5 and z0 + 1.5 <= q[1] <= z1 - 1.5 for q in (p0e, p1e)):
                        continue
                    mid_e = (0.5 * (p0e[0] + p1e[0]), 0.5 * (p0e[1] + p1e[1]))
                    if any(math.hypot(mid_e[0] - m[0], mid_e[1] - m[1]) < 10.0 for m in fence_spans):
                        continue
                    if not _yard_fence_line_ok(sc, p0e, p1e, qbbox, gt.get("_bld_polys")):
                        continue
                    prev_vf = len(sc.mesh.verts)
                    if _add_yard_fence(sc, p0e, p1e, height=2.25, bld_polys=gt.get("_bld_polys")):
                        fence_count += 1
                        extra_fence += 1
                        fence_spans.append(mid_e)
                        spent_f = len(sc.mesh.verts) - prev_vf
                        fence_bud[0] -= spent_f + 30
                        extra_bud[0] -= spent_f
                        loop_notes.append(("extra", round(mid_e[0], 1), round(mid_e[1], 1)))
                        placed_x = True

    # Cycle 9: close a secondary yard sub-pen (4 spans + service gate) on a clear secondary yard
    pen_note = None
    if loop_notes and "_bld_polys" in gt:
        try:
            f_mids = [m for m in fence_spans if isinstance(m, tuple) and len(m) == 2]
            # candidate anchors: every fence midpoint + coarse interior grid
            anchors = list(f_mids)
            for _gx in range(4):
                for _gz in range(4):
                    anchors.append((x0 + (x1 - x0) * (_gx + 0.5) / 4.0, z0 + (z1 - z0) * (_gz + 0.5) / 4.0))
            anchor_used = [False] * len(anchors)
            for (ax_, az_) in anchors:
                if pen_note is not None or fence_bud[0] < 200:
                    break
                for pen_w, pen_d in ((16.0, 12.0), (13.0, 10.0), (11.0, 9.0), (18.0, 11.0), (9.5, 8.0)):
                    if pen_note is not None:
                        break
                    for ring in (0.0, 3.0, -3.0, 6.0, -6.0):
                        if pen_note is not None:
                            break
                        for sgn_a in (0.0, 90.0):
                            cx_p = ax_ + ring * (1.0 if sgn_a == 0.0 else 0.0)
                            cz_p = az_ + ring * (1.0 if sgn_a == 90.0 else 0.0)
                            rad_p = math.radians(sgn_a)
                            cp_, sp_ = math.cos(rad_p), math.sin(rad_p)
                            hw_, hd_ = pen_w * 0.5, pen_d * 0.5
                            corners_p = [
                                (cx_p - hw_ * cp_ + hd_ * sp_, cz_p + hw_ * sp_ + hd_ * cp_),
                                (cx_p + hw_ * cp_ + hd_ * sp_, cz_p - hw_ * sp_ + hd_ * cp_),
                                (cx_p + hw_ * cp_ - hd_ * sp_, cz_p - hw_ * sp_ - hd_ * cp_),
                                (cx_p - hw_ * cp_ - hd_ * sp_, cz_p + hw_ * sp_ - hd_ * cp_),
                            ]
                            if not all(x0 + 2.0 <= q[0] <= x1 - 2.0 and z0 + 2.0 <= q[1] <= z1 - 2.0 for q in corners_p):
                                continue
                            mid_p = (cx_p, cz_p)
                            if any(math.hypot(mid_p[0] - m[0], mid_p[1] - m[1]) < 13.5 for m in fence_spans):
                                continue
                            if any(_dist_to_poly(q[0], q[1], p) < 1.2 for q in corners_p for p in gt.get("_bld_polys", [])):
                                continue
                            prev_vp = len(sc.mesh.verts)
                            res_p = _add_service_pen(sc, corners_p, qbbox, 2, bld_polys=gt["_bld_polys"])
                            if res_p is not None:
                                fence_count += res_p["spans"]
                                fence_bud[0] -= (len(sc.mesh.verts) - prev_vp) + 30
                                pen_note = ("pen", res_p["spans"], res_p["gate"], res_p["verts"])
                                fence_spans.extend([(0.5 * (corners_p[i][0] + corners_p[(i + 1) % 4][0]), 0.5 * (corners_p[i][1] + corners_p[(i + 1) % 4][1])) for i in range(4)])
                            break
        except Exception as _e_pen:
            print(f"[KS-084] pen err {code}: {_e_pen}")
            pen_note = None
    if pen_note is not None:
        loop_notes.append(pen_note)

    # 5 fallback: if perimeter loop failed (never expected), keep legacy mid-block fence scan
    if fence_count == 0 and "_bld_polys" in gt:
        fence_count = 0
        fence_bud = [1900]
        fence_spans = []
        if "_bld_polys" in gt:
            for bh_, bld_, st_, gmin_, gmax_, poly_ in sorted(placed_records, key=lambda r_: -float(r_[1].get("area_m2") or 0.0)):
                if fence_count >= 4 or fence_bud[0] < 160:
                    break
                if float(bld_.get("area_m2") or 0.0) < 480.0:
                    continue
                f_sel, _allf = _select_faces(bh_, max_faces=8)
                for fi_f, (_eid, fr_f) in enumerate(f_sel):
                    if fence_count >= 4 or fence_bud[0] < 160:
                        break
                    Lf = float(fr_f["L"])
                    if Lf < 11.0:
                        continue
                    # try several sub-spans (capped to <=15m each for tight vertex cost) at offsets 5..35 m out into the yard
                    for u_a_f, u_b_f in ((0.12, 0.85), (0.08, 0.52), (0.48, 0.92), (0.22, 0.72)):
                        if fence_count >= 4 or fence_bud[0] < 160:
                            break
                        u_seg0 = max(0.8, Lf * u_a_f)
                        u_seg1 = min(Lf - 0.8, u_seg0 + 15.0)
                        if u_seg1 - u_seg0 < 8.5:
                            continue
                        placed_f = False
                        for d_off in (8.5, 6.5, 10.5, 5.0, 12.5, 14.5, 17.0, 20.0, 23.0, 27.0, 31.0, 35.0, -6.0, -10.0):
                            if fence_count >= 4 or fence_bud[0] < 160 or placed_f:
                                break
                            p_a = _face_pt(fr_f, u_seg0, 0.0, d_off)
                            p_b = _face_pt(fr_f, u_seg1, 0.0, d_off)
                            p0f, p1f = (p_a[0], p_a[2]), (p_b[0], p_b[2])
                            if not all(x0 + 1.2 <= q[0] <= x1 - 1.2 and z0 + 1.2 <= q[1] <= z1 - 1.2 for q in (p0f, p1f)):
                                continue
                            # avoid overlapping/near-duplicate previously placed fences in this block
                            mid_f = (0.5 * (p0f[0] + p1f[0]), 0.5 * (p0f[1] + p1f[1]))
                            if any(math.hypot(mid_f[0] - m[0], mid_f[1] - m[1]) < 7.0 for m in fence_spans):
                                continue
                            prev_v = len(sc.mesh.verts)
                            if _add_yard_fence(sc, p0f, p1f, height=2.25, bld_polys=gt["_bld_polys"]):
                                fence_count += 1
                                fence_spans.append(mid_f)
                                fence_bud[0] -= (len(sc.mesh.verts) - prev_v) + 30
                                placed_f = True
            # Cycle 5 fallback: scan axis-aligned yard lines around building bboxes for extra 10 m fence spans
            if fence_count < 3 and fence_bud[0] >= 160:
                for bh_, bld_, st_, gmin_, gmax_, poly_ in sorted(placed_records, key=lambda r_: -float(r_[1].get("area_m2") or 0.0)):
                    if fence_count >= 3 or fence_bud[0] < 160:
                        break
                    if float(bld_.get("area_m2") or 0.0) < 380.0:
                        continue
                    pxs = [q[0] for q in poly_]; pzs = [q[1] for q in poly_]
                    bx0_, bx1_, bz0_, bz1_ = min(pxs), max(pxs), min(pzs), max(pzs)
                    placed_any = False
                    for off in (5.0, 8.0, 11.0, 15.0, 20.0, 26.0):
                        if fence_count >= 3 or fence_bud[0] < 160 or placed_any:
                            break
                        # try 4 sides; 10 m segments across building bbox span
                        lines = []
                        zN, zS = bz0_ - off, bz1_ + off
                        xW, xE = bx0_ - off, bx1_ + off
                        span_x = bx1_ - bx0_
                        span_z = bz1_ - bz0_
                        if span_x >= 8.0:
                            nseg = max(1, int(span_x // 10.0))
                            for k in range(nseg):
                                xa = bx0_ + k * 10.0
                                if xa + 10.0 <= bx1_ + 0.2:
                                    lines.append(((xa, zN), (xa + 10.0, zN)))
                                    lines.append(((xa, zS), (xa + 10.0, zS)))
                        if span_z >= 8.0:
                            nseg = max(1, int(span_z // 10.0))
                            for k in range(nseg):
                                za = bz0_ + k * 10.0
                                if za + 10.0 <= bz1_ + 0.2:
                                    lines.append(((xW, za), (xW, za + 10.0)))
                                    lines.append(((xE, za), (xE, za + 10.0)))
                        for p0f, p1f in lines:
                            if fence_count >= 3 or fence_bud[0] < 160 or placed_any:
                                break
                            if not all(x0 + 1.2 <= q[0] <= x1 - 1.2 and z0 + 1.2 <= q[1] <= z1 - 1.2 for q in (p0f, p1f)):
                                continue
                            mid_f = (0.5 * (p0f[0] + p1f[0]), 0.5 * (p0f[1] + p1f[1]))
                            if any(math.hypot(mid_f[0] - m[0], mid_f[1] - m[1]) < 7.0 for m in fence_spans):
                                continue
                            prev_v = len(sc.mesh.verts)
                            if _add_yard_fence(sc, p0f, p1f, height=2.25, bld_polys=gt["_bld_polys"]):
                                fence_count += 1
                                fence_spans.append(mid_f)
                                fence_bud[0] -= (len(sc.mesh.verts) - prev_v) + 30
                                placed_any = True

    # 5b) Cycle 5: Yard LED floodlight poles inside fenced yards / aprons (2-3 per block)
    yard_light_count = 0
    yl_bud = [480]
    if fence_spans:
        for m_idx, (mx_, mz_) in enumerate(fence_spans):
            if yard_light_count >= 3 or yl_bud[0] < 120:
                break
            for off_l in (3.8, -3.8, 5.8, -5.8):
                for along_l in (0.0, 4.5, -4.5):
                    if yard_light_count >= 3 or yl_bud[0] < 120:
                        break
                    lx_ = mx_ + along_l
                    lz_ = mz_ + off_l
                    if not (x0 + 2.5 <= lx_ <= x1 - 2.5 and z0 + 2.5 <= lz_ <= z1 - 2.5):
                        continue
                    if any(_dist_to_poly(lx_, lz_, p) < 1.6 for p in gt.get("_bld_polys", [])):
                        continue
                    prev_v = len(sc.mesh.verts)
                    if _add_yard_light(sc, lx_, lz_, yaw_deg=90.0 if (m_idx % 2 == 0) else 0.0, height=7.8):
                        yard_light_count += 1
                        yl_bud[0] -= (len(sc.mesh.verts) - prev_v) + 12
                        break

    # 5c) Cycle 5: smooth radial granite curb corner returns at key industrial junctions
    curb_corners = 0
    cc_bud = [1100]
    existing_curb_pts = []
    for fi in range(len(sc.mesh.faces)):
        if str(sc.mesh.face_mats[fi]) == "BordsteinGranitDE":
            for vi in sc.mesh.faces[fi]:
                lx, ly, lz = sc.mesh.verts[vi]
                existing_curb_pts.append((lx + sc.anchor_x, -ly + sc.anchor_z))
    gt_cache["gt"] = gt
    gt_cache["bld_polys"] = gt.get("_bld_polys", [])
    junc_cands = [j for j in gt["fsb"].get("junctions", []) if x0 + 12.0 <= float(j["x"]) <= x1 - 12.0 and z0 + 12.0 <= float(j["z"]) <= z1 - 12.0 and int(j.get("degree", 0)) >= 3]
    junc_cands.sort(key=lambda j: (-int(j.get("degree", 0)), min(math.hypot(float(j["x"]) - cxx, float(j["z"]) - czz) for cxx, czz in CAMERAS)))
    for j in junc_cands:
        if curb_corners >= 3 or cc_bud[0] < 160:
            break
        jx_, jz_ = float(j["x"]), float(j["z"])
        prev_v = len(sc.mesh.verts)
        ok_arc, pts_arc = _trace_corner_curb(sc, jx_, jz_)
        if ok_arc:
            # record new verts to avoid welding to next corner in same component
            for vi in range(prev_v, len(sc.mesh.verts)):
                lx, ly, lz = sc.mesh.verts[vi]
                existing_curb_pts.append((lx + sc.anchor_x, -ly + sc.anchor_z))
            curb_corners += 1
            cc_bud[0] -= (len(sc.mesh.verts) - prev_v) + 20

    # Gatehouses + corporate pylon signs at key facility approaches (only in blocks owning them)
    gate_notes = []
    pylon_notes = []
    if code in ("sc", "se", "nw", "sw"):
        gate_specs = []
        if code == "sc":
            gate_specs.append((7110.0, -2520.0, "HÖFFNER", (166, 22, 20), (248, 246, 240)))
        if code == "se":
            gate_specs.append((7575.0, -2500.0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18)))
        if code == "sw":
            gate_specs.append((7040.0, -2735.0, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248)))
        if code == "nw":
            gate_specs.append((7135.0, -2940.0, "WELLPAPPEN", (118, 62, 26), (246, 242, 234)))
        for gx, gz, text, bg, fg in gate_specs:
            if not (x0 + 6 <= gx <= x1 - 6 and z0 + 6 <= gz <= z1 - 6):
                continue
            rf = _nearest_road_frame(sc, gt, gx, gz)
            yaw_g = (rf[1] + 180.0) if rf is not None else 0.0
            sp = _find_clear_rect(sc, gx, gz, 2.2, 1.8, yaw=yaw_g, rmax=48.0, bld_polys=[p for p in gt["_bld_polys"]] if "_bld_polys" in gt else None)
            if sp is not None:
                _add_gatehouse(sc, sp[0], sp[1], yaw_g, text=text, bg=bg, fg=fg)
                gate_notes.append((round(sp[0], 1), round(sp[1], 1), text))

    # Corporate roadside pylon signs
    pylon_specs = []
    if code == "sc":
        pylon_specs.append((7140.0, -2495.0, "HÖFFNER", (166, 22, 20), (248, 246, 240), 7.2))
        pylon_specs.append((7210.0, -2565.0, "CL BERGMANN", (16, 62, 138), (246, 246, 242), 6.4))
    if code == "se":
        pylon_specs.append((7590.0, -2494.0, "DEUTSCHE POST", (226, 178, 16), (18, 18, 18), 7.0))
        pylon_specs.append((7451.0, -2668.0, "HÖFFNER LOGISTIK", (166, 22, 20), (248, 246, 240), 6.8))
    if code == "sw":
        pylon_specs.append((7065.0, -2680.0, "LINDE KÜHLHAUS", (18, 52, 132), (245, 246, 248), 6.8))
    if code == "nw":
        pylon_specs.append((7085.0, -3018.0, "WELLPAPPEN", (118, 62, 26), (246, 242, 234), 6.5))
        pylon_specs.append((7350.0 - 120.0, -3050.0, "OTTO-HAHN-STRASSE", (22, 52, 110), (244, 246, 248), 6.0))
    if code == "nm":
        pylon_specs.append((7335.0, -2995.0, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 6.2))
        pylon_specs.append((7368.0, -2958.0, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 8.6))
    if code == "ne":
        pylon_specs.append((7610.0, -3175.0, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 6.4))
        pylon_specs.append((7552.0, -3262.0, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 8.6))
    for gx, gz, text, bg, fg, hgt in pylon_specs:
        if not (x0 + 6 <= gx <= x1 - 6 and z0 + 6 <= gz <= z1 - 6):
            # clamp near block centre if inside sector bbox
            if not (6804 <= gx <= 7796 and -3496 <= gz <= -2404):
                continue
        sp = _find_clear_rect(sc, gx, gz, 2.4, 1.0, yaw=0.0, rmax=45.0, bld_polys=[p for p in gt["_bld_polys"]] if "_bld_polys" in gt else None)
        if sp is not None and x0 + 2 <= sp[0] <= x1 - 2 and z0 + 2 <= sp[1] <= z1 - 2:
            rf = _nearest_road_frame(sc, gt, sp[0], sp[1])
            yaw_p = (rf[1] - 90.0) if rf is not None else 0.0
            _add_roof_pylon_sign(sc, sp[0], sp[1], yaw_p, text, bg, fg, height=hgt)
            # collision box if clear
            if not _obb_hits_asphalt(sc, sp[0], sp[1], 1.4, 1.0, yaw_p):
                sc.register_collision_box(f"{sc.name}_pylon_{len(pylon_notes)}", "sign", sp[0], sp[1], 1.4, 1.0, yaw_p, float(sc.fsb.hgt_at(sp[0], sp[1])), hgt)
            pylon_notes.append((round(sp[0], 1), round(sp[1], 1), text))
            if os.environ.get("KS084_DBG_FACES"):
                print(f"[DBGP] {code} pylon {text} at ({sp[0]:.1f},{sp[1]:.1f}) yaw={yaw_p:.1f} h={hgt}")

    # Cycle 11: large single-line arterial gateway billboard pylons on sv02/sv06/sv08 sightlines
    big_pylon_specs = []
    if code == "nw":
        big_pylon_specs.append((7211.6, -3050.0, 57.1, "ADOLF WUERTH", (176, 22, 24), (246, 246, 242), 10.4, 10.8, 2.36))
    if code == "nm":
        big_pylon_specs.append((7489.0, -3471.4, -21.0, "INDUSTRIEPARK WALDAU", (24, 48, 96), (246, 246, 242), 11.9, 14.0, 3.04))  # Cycle 14: +18% height/width/board
    if code == "ne":
        big_pylon_specs.append((7789.3, -3316.1, -53.1, "ALLIANCE HEALTHCARE", (16, 78, 152), (246, 246, 242), 9.6, 9.6, 2.10))
    for gx, gz, yaw_big, text, bg, fg, hgt, pwid, pbh in big_pylon_specs:
        sp = _find_clear_rect(sc, gx, gz, max(3.2, pwid * 0.42), 1.2, yaw=0.0, rmax=40.0, bld_polys=gt.get("_bld_polys", []))
        if sp is not None and x0 + 2 <= sp[0] <= x1 - 2 and z0 + 2 <= sp[1] <= z1 - 2:
            yaw_p = yaw_big
            _add_roof_pylon_sign(sc, sp[0], sp[1], yaw_p, text, bg, fg, height=hgt, width=pwid, board_h=pbh)
            if not _obb_hits_asphalt(sc, sp[0], sp[1], pwid * 0.34, 1.1, yaw_p):
                sc.register_collision_box(f"{sc.name}_bigpylon_{len(pylon_notes)}", "sign", sp[0], sp[1], pwid * 0.34, 1.1, yaw_p, float(sc.fsb.hgt_at(sp[0], sp[1])), hgt)
            pylon_notes.append((round(sp[0], 1), round(sp[1], 1), text + "_BIG"))
            if os.environ.get("KS084_DBG_FACES"):
                print(f"[DBGB] {code} big pylon {text} at ({sp[0]:.1f},{sp[1]:.1f}) yaw={yaw_p:.1f} h={hgt} w={pwid}")

    # Trim tree selection if close to props? register_sector_scenes enforces >=6.2m against trees only; shelters set occupancy in candidate generation.
    verts = len(sc.mesh.verts)
    if code == "ne":
        pass
    print(f"[KS-084] block {code}: blds={len(placed_records)}, skipped={len(skipped)}, detail_verts={detail_verts-shell_verts}, total_verts={verts}, budget_left={bud[0]}, trees={len(trees)}, shelters={len(shelters_here)}, poles={len(poles_here)}, sidewalks={sw_added}, rm_stripes={rm_count}, rails={rail_count}, islands={island_count}, lamps={lamp_count}, stash=({furn_counts}), road_furn={road_furn}, stvo={stvo_count}, crossings={crossing_notes}, vehicles={vehicle_count}, boxtrucks={box_count}, dock_veh={dock_veh_notes}, extra_docks={extra_dock_notes}, dock_arrows={dock_arrows}, fences={fence_count}, loops={loop_notes}, yard_lights={yard_light_count}, curb_corners={curb_corners}, gates={len(gate_notes)}, pylons={len(pylon_notes)}, heroes={hero_notes}")
    if skipped:
        print(f"[KS-084]   skipped({code}): {skipped[:12]}")

    glb_path = os.path.join(ksh.ASSETS_DIR, "landmarks", f"ks084_{code}.glb")
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    rep = {}
    if DRY_RUN:
        rep = {"size_mib": 0.0, "tris": sc.mesh.triangle_count()}
    else:
        ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
        print(f"[KS-084] {code}: ok={ok}, report={ {k: rep.get(k) for k in ('size_mib','tris','road_hits','max_levitation','errors') if isinstance(rep, dict)} }")
        if not ok:
            errs = rep.get("errors") if isinstance(rep, dict) else None
            print(f"[KS-084] {code}: ERRORS {errs}")
    return {
        "scene": sc,
        "id": f"ks084_{code}",
        "name": f"KS-084 {title}",
        "glb": glb_path,
        "report": rep,
        "debug": {
            "buildings": len(placed_records), "skipped": len(skipped),
            "verts": verts, "trees": len(trees), "shelters": len(shelters_here),
            "poles": len(poles_here), "sidewalks": sw_added, "rm": rm_count,
            "rails": rail_count, "islands": island_count,
            "fences": fence_count, "yard_lights": yard_light_count, "curb_corners": curb_corners,
        },
    }


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    _GT_CACHE["gt"] = gt
    bbox = [float(v) for v in gt["bbox"]]
    tiles = [tuple(t) for t in gt["sector"]["tiles"]]
    blds = gt["buildings"]
    print(f"[KS-084] Cycle 2: loaded {len(blds)} matched buildings, tiles={len(tiles)}, dry_run={DRY_RUN}")

    # build cleaned original building polygons (for clearances) excluding non-building bare tiny items? keep all >=8 m2
    bld_polys = []
    for b in blds:
        if float(b.get("area_m2") or 0.0) < 8.0:
            continue
        poly = _clean_poly(b["polygon_world"], 0.45)
        if len(poly) >= 3:
            bld_polys.append(poly)
    gt["_bld_polys"] = bld_polys
    _GT_CACHE["_bld_polys"] = bld_polys

    # split every building footprint into the 6 blocks that it intersects (seamless coverage, zero duplicate area)
    block_parts = {code: [] for code, _t, _bb, _p in BLOCKS}
    for b in blds:
        area = float(b.get("area_m2") or 0.0)
        if area < 12.0:
            continue
        for code, _title, qbbox, _pid in BLOCKS:
            x0, x1, z0, z1 = qbbox
            part = _clip_poly_rect(b["polygon_world"], x0 + 0.05, x1 - 0.05, z0 + 0.05, z1 - 0.05)
            if len(part) >= 3 and _poly_area(part) >= 8.0:
                block_parts[code].append((b, part))
    print("[KS-084] parts per block:", {k: len(v) for k, v in block_parts.items()})

    # global planning scene (full sector ROI) for shelters, trees, sidewalk checks
    plan_sc = _make_plan_scene(tiles, bbox)
    print(f"[KS-084] plan scene loaded: tris={len(plan_sc.fsb.tris)}, anchor_y={plan_sc.anchor_y:.2f}")
    shelters = _plan_shelters(plan_sc, gt, bld_polys)
    print(f"[KS-084] planned bus shelters: {len(shelters)} / 13 poles")
    for s in shelters:
        print(f"   shelter {s['idx']:02d} {s['place']:24s} ctr=({s['cx']:.1f},{s['cz']:.1f}) yaw={s['yaw']:.1f} pole=({s['pole'][0]:.1f},{s['pole'][1]:.1f})")
    poles_all = [(pl["name"], float(p["x"]), float(p["z"])) for pl in gt["fsb"]["stops"]["places"] for p in pl["poles"]]
    tree_cands = _generate_tree_candidates(plan_sc, gt, bld_polys, shelters, poles_all, [bb for _c, _t, bb, _p in BLOCKS])
    print(f"[KS-084] tree candidates: {len(tree_cands)}")
    # unique-ish candidates (some generated duplicate on adjacent road segments): merge by 2m grid
    seen_t = set()
    uniq_cands = []
    for tx, tz, rc, w in tree_cands:
        key = (int(round(tx / 2.0)), int(round(tz / 2.0)))
        if key in seen_t:
            continue
        seen_t.add(key)
        uniq_cands.append((tx, tz, rc, w))
    print(f"[KS-084] unique tree candidates: {len(uniq_cands)}")

    global_trees = []
    # per-block tree target totals ~265 (balanced across ne and lighter blocks, incl. staggered second row)
    tree_targets = {"nw": 44, "nm": 38, "ne": 46, "sw": 41, "sc": 45, "se": 53}
    scene_specs = []
    for code, title, qbbox, pid in BLOCKS:
        _CANTI_POLES.clear()
        spec = build_block(
            code, title, qbbox, pid, tiles, gt, block_parts[code],
            plan_sc, shelters, uniq_cands, global_trees,
            tree_targets.get(code, 30),
        )
        scene_specs.append(spec)

    print(f"[KS-084] total trees selected: {len(global_trees)}, total shelters: {len(shelters)}")
    if DRY_RUN:
        print("[KS-084] DRY_RUN complete (no GLB export / no registration)")
        return

    out = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=[])
    print(f"[KS-084] registered: {out}")


if __name__ == "__main__":
    main()
