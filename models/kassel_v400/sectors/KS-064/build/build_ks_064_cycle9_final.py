#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-064 -- Kirchditmold Ost / Rothenditmold Sued (Tier 2) -- Cycle 2 Builder.

8 disjoint sub-block GLBs (<= 2.20 MiB each) covering the sector bbox
[3350, 3850] x [-8250, -6950]:
  1. ks064_nw_orthodox           x[3350,3620] z[-7400,-6950]  Rum.-Orthodoxe Kirche, ESV Jahn
  2. ks064_ne_aschrott           x[3620,3850] z[-7400,-6950]  Aschrott Altersheim (7 wings), Haus P, Wintershall
  3. ks064_midw_kirchditmold     x[3350,3640] z[-7750,-7400]  Aerztehaus, Teichstr. stop, Harleshaeuser Kurve W
  4. ks064_mide_breitscheid      x[3640,3850] z[-7750,-7400]  Breitscheidstr. stop, rail curve E, high-rises
  5. ks064_midw_teichstrasse     x[3350,3600] z[-7950,-7750]  DRK Rettungswache, Kirchditmold S-Bahn N
  6. ks064_mide_uffelmann        x[3600,3850] z[-7950,-7750]  Gaertnerei Uffelmann + glasshouses, Brotladen, S-Bahn S
  7. ks064_sw_daspel             x[3350,3620] z[-8250,-7950]  SW residential fabric & mainline
  8. ks064_se_daspel             x[3620,3850] z[-8250,-7950]  SE Daspel border residential & commercial halls

Features:
  - ~500+ matched LoD2/OSM buildings with 4-sided compact framed windows, shopfronts,
    balconies, stairwells, roof plant/chimneys.
  - Continuous smooth granite curbs + paver sidewalks along main corridors
    (Friedrich-Ebert-Str., Zentgrafenstr., Breitscheidstr., Teichstr., etc.).
  - Full rail/tram corridor: Harleshaeuser Kurve, Main-Weser-Bahn, embedded tram
    rails, ballast beds, sleepers, steel rails, catenary masts & wires, raised
    platforms at Kassel-Kirchditmold, Wintershall, Breitscheidstr. & Teichstr.
  - Upgraded hero landmarks: Orthodox church (sandstone nave, arched windows, apse,
    belfry tower, copper onion cupola + cross), full 7-wing Aschrott Altersheim
    with courtyard, Uffelmann garden centre with glasshouse ranges, tower slabs.
  - 280+ native `tree_*_lod1.glb` instances, parked cars, lamps, crosswalks,
    StVO signs, hedges, benches, planters, pylons, shelters & post boxes.

Strictly ASCII. Never runs bare blender (invoked via sector_pipeline.py).
"""
from __future__ import annotations

import math
import os
import random
import sys

try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
except Exception:
    pass

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de, terrain_math as tm

SECTOR_ID = "KS-064"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-064"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
TILES = [[406, 383], [406, 384], [406, 385], [406, 386],
         [407, 383], [407, 384], [407, 385], [407, 386]]

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "plaster_cream_de", "PlasterOchreDE",
    "brick_sand_de", "plaster_cream_de", "PlasterOchreDE",
    "PlasterRoseDE", "brick_red_de", "PlasterSageDE", "ConcreteLightDE",
]
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

# Global building polygons (populated in build()) for clearance tests
GT_POLY_BBOX: list[tuple[float, float, float, float, list[tuple[float, float]]]] = []
GT_BLD_LIST: list[dict] = []
COMMERCIAL_CORRIDOR_SEGS: dict[str, list[tuple[tuple[float, float], tuple[float, float]]]] = {}


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def _register_custom_mats(sc: MapScene, tex_dim: int = 192) -> None:
    mb = sc.mat_bank
    specs = [
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.52, 0.12, 0.12), 0.50, 0.45, 0.35),
        ("DarkMetalFrameDE", (0.11, 0.12, 0.13), 0.42, 0.72, 0.42),
        ("WhiteFrameDE", (0.88, 0.87, 0.84), 0.46, 0.05, 0.35),
        ("CopperPatinaDE", (0.28, 0.50, 0.44), 0.60, 0.25, 0.35),
        ("GoldFinialDE", (0.82, 0.66, 0.22), 0.34, 0.85, 0.45),
        ("CatenaryWireDE", (0.06, 0.06, 0.07), 0.50, 0.60, 0.30),
        ("CatenaryMastGreenDE", (0.16, 0.25, 0.19), 0.55, 0.45, 0.32),
        ("TramRailSteelDE", (0.28, 0.30, 0.32), 0.34, 0.85, 0.48),
        ("RM_TramRailSteel", (0.26, 0.28, 0.30), 0.36, 0.82, 0.46),
        ("RM_zebra_stripe", (0.88, 0.88, 0.86), 0.72, 0.0, 0.20),
        ("TactileYellowDE", (0.82, 0.68, 0.16), 0.78, 0.0, 0.22),
        ("GlassHouseGreenFrameDE", (0.16, 0.32, 0.20), 0.45, 0.30, 0.34),
        ("OrthodoxBlueDE", (0.07, 0.18, 0.44), 0.62, 0.05, 0.25),
        ("OrthodoxGoldDE", (0.82, 0.66, 0.22), 0.30, 0.86, 0.45),
        ("SignalRedDE", (0.82, 0.08, 0.06), 0.35, 0.0, 0.40),
        ("SignalGreenDE", (0.08, 0.72, 0.22), 0.35, 0.0, 0.40),
        ("IconOchreDE", (0.76, 0.56, 0.22), 0.55, 0.15, 0.30),
        ("StoneFlagDE", (0.56, 0.54, 0.50), 0.84, 0.0, 0.22),
        ("FlowerBoxGreenDE", (0.10, 0.32, 0.12), 0.86, 0.0, 0.20),
        ("FlowerBoxRedDE", (0.72, 0.10, 0.16), 0.82, 0.0, 0.22),
        ("ShutterGreenDE", (0.12, 0.26, 0.18), 0.72, 0.0, 0.22),
        ("AwningCreamDE", (0.82, 0.78, 0.66), 0.80, 0.0, 0.22),
    ]
    for name, rgb, rough, metal, spec in specs:
        try:
            mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Cap Poly Haven texture maps at tex_dim so every GLB sits <= 2.14 MiB while boosted blocks
    # reclaim texture fidelity headroom (256 px) alongside extra geometry.
    _td = int(tex_dim)
    for _tk, _sp in list(mb._tex_specs.items()):
        try:
            _sp["max_dim"] = min(int(_sp.get("max_dim", 512)), _td)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Polygon & world/local helpers
# ---------------------------------------------------------------------------

def _poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _ensure_ccw(pts):
    # physical CCW in world (X East, Z South) has signed area < 0
    if _poly_signed_area(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def _poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def _clean_poly(pts, eps=0.35, col_tol=0.04, max_pts=12):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    changed = True
    while changed and len(cl) > 4:
        changed = False
        n = len(cl)
        for i in range(n):
            a = cl[(i - 1) % n]
            m = cl[i]
            c = cl[(i + 1) % n]
            v1 = (m[0] - a[0], m[1] - a[1])
            v2 = (c[0] - m[0], c[1] - m[1])
            l1 = math.hypot(v1[0], v1[1])
            l2 = math.hypot(v2[0], v2[1])
            if l1 < 0.45 or l2 < 0.45 or abs(v1[0] * v2[1] - v1[1] * v2[0]) / (l1 * l2 + 1e-9) < col_tol:
                cl.pop(i)
                changed = True
                break
    if len(cl) > max_pts:
        # keep corners with largest turning angles + evenly spaced remainder
        n = len(cl)
        angles = []
        for i in range(n):
            a = cl[(i - 1) % n]
            m = cl[i]
            c = cl[(i + 1) % n]
            v1 = (m[0] - a[0], m[1] - a[1])
            v2 = (c[0] - m[0], c[1] - m[1])
            l1 = math.hypot(v1[0], v1[1]) or 1.0
            l2 = math.hypot(v2[0], v2[1]) or 1.0
            dot = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))
            angles.append((math.acos(dot), i))
        angles.sort(reverse=True)
        keep = sorted(i for _, i in angles[:max_pts])
        cl = [cl[i] for i in keep]
    return _ensure_ccw(cl)


def _rect_ccw(x0, x1, z0, z1):
    return [(float(x0), float(z1)), (float(x1), float(z1)), (float(x1), float(z0)), (float(x0), float(z0))]


def _dist_pt_poly(x, z, poly):
    inside = False
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        if ((az > z) != (bz > z)) and (x < (bx - ax) * (z - az) / (bz - az + 1e-12) + ax):
            inside = not inside
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / max(1e-9, L2)))
        d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
        if d < best:
            best = d
    return -best if inside else best


def _near_any_building(x, z, min_d, exclude_centers=None):
    for x0, x1, z0, z1, poly in GT_POLY_BBOX:
        if x0 - min_d <= x <= x1 + min_d and z0 - min_d <= z <= z1 + min_d:
            if _dist_pt_poly(x, z, poly) < min_d:
                return True
    return False


def _pt_in_any_building(sc: MapScene, x, z, pad=0.12):
    for x0, x1, z0, z1, poly in GT_POLY_BBOX:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            if _dist_pt_poly(x, z, poly) <= pad:
                return True
    return False


def _obb_clear(sc: MapScene, pts) -> bool:
    n = len(pts)
    best = None
    for i in range(n):
        dx = pts[(i + 1) % n][0] - pts[i][0]
        dz = pts[(i + 1) % n][1] - pts[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in pts]
        pv = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.atan2(uz, ux)
                L_b, W_b = lu, lv
            else:
                yaw = math.atan2(vz, vx)
                L_b, W_b = lv, lu
            best = (area, cx, cz, L_b, W_b, yaw)
    if best is None:
        return True
    _, cx, cz, lu, lv, yaw = best
    ca, sa = math.cos(yaw), math.sin(yaw)
    for su in (-0.46, -0.23, 0.0, 0.23, 0.46):
        for sv in (-0.46, -0.23, 0.0, 0.23, 0.46):
            wx = cx + su * lu * ca - sv * lv * sa
            wz = cz + su * lu * sa + sv * lv * ca
            if sc.is_asphalt(wx, wz):
                return False
    return True


def _check_fp_clear(sc: MapScene, pts_ccw, buf: float, min_area: float = 14.0) -> bool:
    if len(pts_ccw) < 3 or abs(_poly_signed_area(pts_ccw)) < min_area:
        return False
    cx, cz = _poly_centroid(pts_ccw)
    if sc.is_asphalt(cx, cz):
        return False
    n = len(pts_ccw)
    # Precompute outward outward direction per vertex (angle bisector) & edge normals
    for i in range(n):
        a = pts_ccw[i]
        b = pts_ccw[(i + 1) % n]
        dx = b[0] - a[0]
        dz = b[1] - a[1]
        el = math.hypot(dx, dz) or 1.0
        nxo, nzo = -dz / el, dx / el
        ns = max(1, int(math.ceil(el / 0.9)))
        for k in range(ns + 1):
            t = k / float(ns)
            x = a[0] + dx * t
            z = a[1] + dz * t
            if sc.is_asphalt(x, z):
                return False
            for d in (0.06, min(0.12, buf * 0.5), min(0.25, buf), buf, buf + 0.12):
                if sc.is_asphalt(x + nxo * d, z + nzo * d):
                    return False
    # Vertex-cone tests: fan around each corner (catches roof overhang corners & plinth bevels)
    for i in range(n):
        px, pz = pts_ccw[i]
        pa = pts_ccw[(i - 1) % n]
        pb = pts_ccw[(i + 1) % n]
        ux1, uz1 = px - pa[0], pz - pa[1]
        l1 = math.hypot(ux1, uz1) or 1.0
        ux1, uz1 = ux1 / l1, uz1 / l1
        ux2, uz2 = pb[0] - px, pb[1] - pz
        l2 = math.hypot(ux2, uz2) or 1.0
        ux2, uz2 = ux2 / l2, uz2 / l2
        # outward bisector = opposite of normalized sum of outward edge normals
        n1x, n1z = -uz1, ux1
        n2x, n2z = -uz2, ux2
        bx_, bz_ = n1x + n2x, n1z + n2z
        bl = math.hypot(bx_, bz_)
        if bl < 1e-4:
            bx_, bz_ = n1x, n1z
            bl = 1.0
        bx_, bz_ = bx_ / bl, bz_ / bl
        # corner fan offsets
        for d in (0.10, min(0.30, buf + 0.06), buf + 0.14):
            for ang in (-0.55, -0.28, 0.0, 0.28, 0.55):
                ca, sa = math.cos(ang), math.sin(ang)
                ox = bx_ * ca - bz_ * sa
                oz = bx_ * sa + bz_ * ca
                if sc.is_asphalt(px + ox * d, pz + oz * d):
                    return False
    # interior edge-mid rays
    for ia in range(n):
        pa = pts_ccw[ia]
        pb = pts_ccw[(ia + 1) % n]
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        for tt in (0.25, 0.5, 0.75):
            if sc.is_asphalt(cx + (mx - cx) * tt, cz + (mz - cz) * tt):
                return False
    return _obb_clear(sc, pts_ccw)


def _safe_fp(sc: MapScene, poly, buf: float, min_area: float = 14.0, max_pts: int = 12):
    pts = _clean_poly(poly, max_pts=max_pts)
    if len(pts) < 3 or abs(_poly_signed_area(pts)) < min_area:
        return None
    cx, cz = _poly_centroid(pts)
    for fac in (1.0, 0.985, 0.97, 0.955, 0.94, 0.92, 0.895, 0.87, 0.84, 0.80, 0.76, 0.72, 0.68, 0.63, 0.58, 0.52, 0.46, 0.40, 0.34):
        test = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if _check_fp_clear(sc, test, buf, min_area):
            return test
    return None


def _face_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, float(y), fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _face_clear_out(sc: MapScene, fr, u0: float, u1: float, d_max: float = 1.15, step_u: float = 1.0) -> bool:
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    span = max(0.2, u1 - u0)
    ns = max(2, int(math.ceil(span / step_u)) + 1)
    for k in range(ns):
        u = u0 + span * k / float(ns - 1)
        for d in (0.05, d_max * 0.4, d_max * 0.75, d_max):
            if sc.is_asphalt(p0x + ux * u + nx * d, p0z + uz * u + nz * d):
                return False
    return True


def _wpt(sc: MapScene, wx, wy, wz):
    return sc.to_local(wx, wy, wz)


def _local_n(wx_v, wy_v, wz_v):
    # world normal (x,y,z) -> Blender local (x, -z, y)
    return (wx_v, -wz_v, wy_v)


def _add_world_quad(sc: MapScene, wpts, mat: str, uvs=None, expect_n=None, force_up=False, uv_scale=1.5):
    lp = [sc.to_local(*p) for p in wpts]
    a, b, c, d = lp
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = nz < 0.0
    elif expect_n is not None:
        en = _local_n(*expect_n)
        flip = (nx * en[0] + ny * en[1] + nz * en[2]) < 0.0
    if flip:
        lp = [a, d, c, b]
        if uvs is not None:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    if uvs is None:
        p0, p1, p2, p3 = lp
        u_len = math.sqrt((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2 + (p1[2] - p0[2]) ** 2) / uv_scale
        v_len = math.sqrt((p3[0] - p0[0]) ** 2 + (p3[1] - p0[1]) ** 2 + (p3[2] - p0[2]) ** 2) / uv_scale
        uvs = [(0.0, 0.0), (u_len, 0.0), (u_len, v_len), (0.0, v_len)]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    sc.mesh.add_face(idxs, mat, uvs=list(uvs), smooth=False)


def _add_world_tri(sc: MapScene, wpts, mat: str, expect_n=None, uv_scale=1.5):
    lp = [sc.to_local(*p) for p in wpts]
    a, b, c = lp
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if expect_n is not None:
        en = _local_n(*expect_n)
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            lp = [a, c, b]
    uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    idxs = [sc.mesh.add_vert(*p) for p in lp]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _add_face_quad(sc: MapScene, fr, u0, u1, y0, y1, d, mat, uv_rect=None, force_up=False):
    w = [_face_pt(fr, u0, y0, d), _face_pt(fr, u1, y0, d), _face_pt(fr, u1, y1, d), _face_pt(fr, u0, y1, d)]
    uvs = None
    if uv_rect is not None:
        uvs = [(uv_rect[0], uv_rect[1]), (uv_rect[2], uv_rect[1]), (uv_rect[2], uv_rect[3]), (uv_rect[0], uv_rect[3])]
    exp_n = None if force_up else (fr["nx"], 0.0, fr["nz"])
    _add_world_quad(sc, w, mat, uvs=uvs, expect_n=exp_n, force_up=force_up, uv_scale=2.0)


def _add_face_box(sc: MapScene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Oriented box protruding from a facade frame between u0..u1, y0..y1, d0..d1."""
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    # front face
    _add_face_quad(sc, fr, u0, u1, y0, y1, d1, mat)
    # top face
    _add_world_quad(sc, [_face_pt(fr, u0, y1, d0), _face_pt(fr, u0, y1, d1),
                         _face_pt(fr, u1, y1, d1), _face_pt(fr, u1, y1, d0)],
                    mat, force_up=True, uv_scale=2.0)
    # bottom face
    _add_world_quad(sc, [_face_pt(fr, u0, y0, d0), _face_pt(fr, u1, y0, d0),
                         _face_pt(fr, u1, y0, d1), _face_pt(fr, u0, y0, d1)],
                    mat, expect_n=(0.0, -1.0, 0.0), uv_scale=2.0)
    # left/right end faces along u
    _add_world_quad(sc, [_face_pt(fr, u0, y0, d0), _face_pt(fr, u0, y0, d1),
                         _face_pt(fr, u0, y1, d1), _face_pt(fr, u0, y1, d0)],
                    mat, expect_n=(-ux, 0.0, -uz), uv_scale=2.0)
    _add_world_quad(sc, [_face_pt(fr, u1, y0, d1), _face_pt(fr, u1, y0, d0),
                         _face_pt(fr, u1, y1, d0), _face_pt(fr, u1, y1, d1)],
                    mat, expect_n=(ux, 0.0, uz), uv_scale=2.0)


def _add_world_box(sc: MapScene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=True):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    sc.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def _add_oriented_box(sc: MapScene, cx, cy, cz, yaw, sx, sy, sz, mat):
    """Oriented box centered at (cx,cy,cz), local yaw around Blender Z (yaw=0 along +X), sx length, sy height, sz width."""
    hx, hz, hy = sx * 0.5, sz * 0.5, sy * 0.5
    c, s = math.cos(yaw), math.sin(yaw)
    # world XZ axes: u=(c,s), v=(-s,c) (90deg CCW in XZ)
    ux, uz = c, s
    vx, vz = -s, c
    corners = [
        (cx - ux * hx - vx * hz, cz - uz * hx - vz * hz),
        (cx + ux * hx - vx * hz, cz + uz * hx - vz * hz),
        (cx + ux * hx + vx * hz, cz + uz * hx + vz * hz),
        (cx - ux * hx + vx * hz, cz - uz * hx + vz * hz),
    ]
    y0, y1 = cy - hy, cy + hy
    top = [(p[0], y1, p[1]) for p in corners]
    bot = [(p[0], y0, p[1]) for p in corners]
    _add_world_quad(sc, top, mat, force_up=True)
    _add_world_quad(sc, [bot[0], bot[3], bot[2], bot[1]], mat, force_up=False, expect_n=(0.0, -1.0, 0.0))
    for i in range(4):
        j = (i + 1) % 4
        # outward normal in XZ = perpendicular to edge corner i->j
        ex, ez = corners[j][0] - corners[i][0], corners[j][1] - corners[i][1]
        el = math.hypot(ex, ez) or 1.0
        nxo, nzo = ez / el, -ex / el  # check: for CCW corners in (X,Z)? verify below via center
        # dot with vector from center to edge midpoint
        mx = 0.5 * (corners[i][0] + corners[j][0]) - cx
        mz = 0.5 * (corners[i][1] + corners[j][1]) - cz
        if nxo * mx + nzo * mz < 0.0:
            nxo, nzo = -nxo, -nzo
        _add_world_quad(sc, [bot[i], bot[j], top[j], top[i]], mat, expect_n=(nxo, 0.0, nzo))


def _add_world_cyl(sc: MapScene, wx, wz, y0, y1, radius, mat, segs=6, cap_top=False):
    lx, ly, z0 = sc.to_local(wx, y0, wz)
    _, _, z1 = sc.to_local(wx, y1, wz)
    sc.mesh.add_cylinder_world(lx, ly, z0, z1, radius, mat, segs=segs, cap_top=cap_top, cap_bottom=False)


def _add_world_beam(sc: MapScene, p0, p1, radius, mat, segs=4):
    a = sc.to_local(*p0)
    b = sc.to_local(*p1)
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    if abs(uy) < 0.9:
        rx, ry, rz = -uz, 0.0, ux
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    rl = math.sqrt(rx * rx + ry * ry + rz * rz) or 1.0
    rx, ry, rz = rx / rl, ry / rl, rz / rl
    sx, sy, sz = (uy * rz - uz * ry, uz * rx - ux * rz, ux * ry - uy * rx)
    ra, rb = [], []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
        ox, oy, oz = rx * ca + sx * sa, ry * ca + sy * sa, rz * ca + sz * sa
        ra.append(sc.mesh.add_vert(a[0] + ox, a[1] + oy, a[2] + oz))
        rb.append(sc.mesh.add_vert(b[0] + ox, b[1] + oy, b[2] + oz))
    for k in range(segs):
        j = (k + 1) % segs
        sc.mesh.add_face((ra[k], ra[j], rb[j], rb[k]), mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)


def _add_wire_polyline(sc: MapScene, wpts, radius, mat, segs=3):
    if len(wpts) < 2:
        return
    locs = [sc.to_local(*p) for p in wpts]
    n = len(locs)
    rings = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = locs[i1][0] - locs[i0][0]
        ty = locs[i1][1] - locs[i0][1]
        tz = locs[i1][2] - locs[i0][2]
        tl = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        tx, ty, tz = tx / tl, ty / tl, tz / tl
        # side vector horizontal perpendicular
        sxl, syl, szl = tz, 0.0, -tx
        sl = math.sqrt(sxl * sxl + szl * szl) or 1.0
        sxl, szl = sxl / sl, szl / sl
        # up-ish perpendicular = tangent x side
        uxl = ty * szl - tz * syl
        uyl = tz * sxl - tx * szl
        uzl = tx * syl - ty * sxl
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
            px = locs[i][0] + sxl * ca + uxl * sa
            py = locs[i][1] + syl * ca + uyl * sa
            pz = locs[i][2] + szl * ca + uzl * sa
            ring.append(sc.mesh.add_vert(px, py, pz))
        rings.append((ring, (sxl, syl, szl), (uxl, uyl, uzl), locs[i]))
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.dist(locs[i], locs[i - 1]))
    for i in range(n - 1):
        r0 = rings[i][0]
        r1 = rings[i + 1][0]
        u0, u1 = cum[i] / 2.0, cum[i + 1] / 2.0
        for k in range(segs):
            j = (k + 1) % segs
            sc.mesh.add_face((r0[k], r0[j], r1[j], r1[k]), mat, uvs=[(u0, k / segs), (u0, (k + 1) / segs), (u1, (k + 1) / segs), (u1, k / segs)], smooth=True)


# ---------------------------------------------------------------------------
# Compact windows, doors, balconies, high-rise details
# ---------------------------------------------------------------------------

def _emit_window_compact(sc: MapScene, fr, uc, wy0, ww, wh, frame_mat, with_sill=True, with_mullion=False):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    # Frame quad (+0.025)
    _add_face_quad(sc, fr, u0 - 0.07, u1 + 0.07, y0 - 0.05, y1 + 0.05, 0.025, frame_mat)
    # Glass pane (+0.042) THA7WindowAtlasDE
    _add_face_quad(sc, fr, u0, u1, y0, y1, 0.042, "THA7WindowAtlasDE",
                   uv_rect=(0.05, 0.05, 0.45, 0.95))
    if with_mullion:
        um = uc
        _add_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.068, frame_mat)
    if with_sill:
        _add_world_quad(
            sc,
            [_face_pt(fr, u0 - 0.09, y0 - 0.05, 0.025), _face_pt(fr, u1 + 0.09, y0 - 0.05, 0.025),
             _face_pt(fr, u1 + 0.09, y0 - 0.05, 0.095), _face_pt(fr, u0 - 0.09, y0 - 0.05, 0.095)],
            frame_mat, force_up=True, uv_scale=2.0,
        )


def _emit_arched_window(sc: MapScene, fr, uc, wy0, ww, wh_rect, arch_h, frame_mat="WhiteFrameDE", trim_mat="stone_wall_de"):
    """Tall church window with rectangular lower pane + semicircular arched top."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, float(y), p0z + uz * u + nz * d)

    def quad(w_pts, mat, uv=None):
        _add_world_quad(sc, w_pts, mat, uvs=uv, expect_n=(nx, 0.0, nz), uv_scale=1.5)

    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y_top_rect = wy0 + wh_rect
    y_apex = y_top_rect + arch_h
    # Lower glass
    quad([pt(u0, wy0, 0.035), pt(u1, wy0, 0.035), pt(u1, y_top_rect, 0.035), pt(u0, y_top_rect, 0.035)],
         "THA7WindowAtlasDE", uv=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # Arch fan (4 segments) glass
    r = ww * 0.5
    n_seg = 5
    for k in range(n_seg):
        a0 = math.pi * (1.0 - k / n_seg)
        a1 = math.pi * (1.0 - (k + 1) / n_seg)
        # point0 at left->right across top semicircle; radius arch_h vertical vs r horizontal? use elliptical arch r_u=ww/2, r_y=arch_h
        pu0, py0 = uc + math.cos(a0) * r, y_top_rect + math.sin(a0) * arch_h
        pu1, py1 = uc + math.cos(a1) * r, y_top_rect + math.sin(a1) * arch_h
        _add_world_tri(sc, [pt(uc, y_top_rect, 0.035), pt(pu1, py1, 0.035), pt(pu0, py0, 0.035)],
                       "THA7WindowAtlasDE", expect_n=(nx, 0.0, nz))
    # Arch trim / frame: left/right jambs, sill, arch ring stones
    fw = 0.14
    for su in (u0 - fw * 0.5, u1 + fw * 0.5):
        quad([pt(su - fw * 0.5, wy0 - 0.12, 0.075), pt(su + fw * 0.5, wy0 - 0.12, 0.075),
              pt(su + fw * 0.5, y_top_rect, 0.075), pt(su - fw * 0.5, y_top_rect, 0.075)], trim_mat)
    # inner thin frame (white)
    fwi = 0.05
    for su in (u0 + fwi * 0.5, u1 - fwi * 0.5):
        quad([pt(su - fwi * 0.5, wy0, 0.052), pt(su + fwi * 0.5, wy0, 0.052),
              pt(su + fwi * 0.5, y_top_rect, 0.052), pt(su - fwi * 0.5, y_top_rect, 0.052)], frame_mat)
    # mullion + transom
    quad([pt(uc - 0.03, wy0, 0.055), pt(uc + 0.03, wy0, 0.055), pt(uc + 0.03, y_apex - 0.08, 0.055), pt(uc - 0.03, y_apex - 0.08, 0.055)], frame_mat)
    quad([pt(u0, y_top_rect - 0.03, 0.055), pt(u1, y_top_rect - 0.03, 0.055), pt(u1, y_top_rect + 0.03, 0.055), pt(u0, y_top_rect + 0.03, 0.055)], frame_mat)
    # Arch voussoirs (trim segments around outer arch)
    n_arch = 6
    for k in range(n_arch):
        a0 = math.pi * (1.0 - k / n_arch)
        a1 = math.pi * (1.0 - (k + 1) / n_arch)
        ri_u, ri_y = r + 0.02, arch_h + 0.02
        ro_u, ro_y = r + fw, arch_h + fw
        u_in0, y_in0 = uc + math.cos(a0) * ri_u, y_top_rect + math.sin(a0) * ri_y
        u_in1, y_in1 = uc + math.cos(a1) * ri_u, y_top_rect + math.sin(a1) * ri_y
        u_out0, y_out0 = uc + math.cos(a0) * ro_u, y_top_rect + math.sin(a0) * ro_y
        u_out1, y_out1 = uc + math.cos(a1) * ro_u, y_top_rect + math.sin(a1) * ro_y
        quad([pt(u_in0, y_in0, 0.070), pt(u_out0, y_out0, 0.070), pt(u_out1, y_out1, 0.070), pt(u_in1, y_in1, 0.070)], trim_mat)
    # Projecting sill
    _add_world_quad(sc, [pt(u0 - 0.16, wy0 - 0.12, 0.06), pt(u1 + 0.16, wy0 - 0.12, 0.06),
                         pt(u1 + 0.16, wy0 - 0.12, 0.18), pt(u0 - 0.16, wy0 - 0.12, 0.18)],
                    trim_mat, force_up=True)


def _emit_window_flowerbox(sc: MapScene, fr, uc, wy0, ww):
    """Cheap 3-quad window flower box (planter trough + green foliage + red blooms) on a sill."""
    if not _face_clear_out(sc, fr, uc - ww * 0.5 - 0.10, uc + ww * 0.5 + 0.10, d_max=0.28, step_u=0.7):
        return
    hw = min(0.62, ww * 0.55)
    u0, u1 = uc - hw, uc + hw
    yb = wy0 - 0.19
    # trough front
    _add_face_quad(sc, fr, u0, u1, yb, yb + 0.17, 0.20, "plinth_dark_de")
    # green foliage top/front band
    _add_face_quad(sc, fr, u0 - 0.03, u1 + 0.03, yb + 0.14, yb + 0.33, 0.235, "FlowerBoxGreenDE")
    # red blooms crest (sparse accent boxes)
    _add_face_quad(sc, fr, u0 + 0.08, u1 - 0.08, yb + 0.29, yb + 0.40, 0.255, "FlowerBoxRedDE")


def _emit_window_shutters(sc: MapScene, fr, u0, u1, y0, y1):
    """Pair of louvered green shutters flanking a window frame."""
    sw = 0.26
    _add_face_quad(sc, fr, u0 - 0.09 - sw, u0 - 0.09, y0 - 0.04, y1 + 0.04, 0.036, "ShutterGreenDE")
    _add_face_quad(sc, fr, u1 + 0.09, u1 + 0.09 + sw, y0 - 0.04, y1 + 0.04, 0.036, "ShutterGreenDE")


def _add_roof_dormers(sc: MapScene, bh, idx: int, roof_mat: str = "roof_clay_de"):
    """Simple grounded gabled gable-box dormers on pitched roof slopes (buried into roof, no floating)."""
    if bh.n_edges != 4:
        return 0
    fr0 = bh.faces["0"]
    fr1 = bh.faces["1"]
    # Slopes are on faces 0/2 when L0 >= L1, else faces 1/3 (matches mapkit _build_pitched_roof)
    slope_ids = (0, 2) if fr0["L"] >= fr1["L"] else (1, 3)
    cx, cz = _poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    added = 0
    for rank, ei in enumerate(slope_ids):
        if rank == 1 and idx % 2 == 1:
            continue
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 8.0:
            continue
        # perpendicular distance from face to centroid = half roof span
        half_span = abs((cx - fr["p0"][0]) * fr["nx"] + (cz - fr["p0"][1]) * fr["nz"])
        if half_span < 2.6:
            continue
        roof_h = float(bh.roof_h)
        over = 0.32
        d_front = -0.28 * half_span
        dep = 1.05
        d_back = d_front - dep
        y_rf = bh.eave_y + roof_h * ((over - d_front) / (over + half_span))
        y0 = y_rf - 0.12
        y1 = y_rf + 0.92
        uc = L * (0.30 if (ei + idx) % 2 == 0 else 0.70)
        hw = 0.78
        # dormer body (front wall + side cheeks + top), embedded into roof at back
        _add_face_quad(sc, fr, uc - hw, uc + hw, y0, y1, d_front, "plaster_cream_de")
        _add_world_quad(sc, [_face_pt(fr, uc - hw, y1, d_front), _face_pt(fr, uc - hw, y1, d_back),
                             _face_pt(fr, uc + hw, y1, d_back), _face_pt(fr, uc + hw, y1, d_front)],
                        roof_mat, force_up=True, uv_scale=1.5)
        _add_world_quad(sc, [_face_pt(fr, uc - hw, y0, d_back), _face_pt(fr, uc - hw, y0, d_front),
                             _face_pt(fr, uc - hw, y1, d_front), _face_pt(fr, uc - hw, y1, d_back)],
                        "plaster_cream_de", expect_n=(fr["ux"] * -1.0, 0.0, fr["uz"] * -1.0), uv_scale=1.5)
        _add_world_quad(sc, [_face_pt(fr, uc + hw, y0, d_front), _face_pt(fr, uc + hw, y0, d_back),
                             _face_pt(fr, uc + hw, y1, d_back), _face_pt(fr, uc + hw, y1, d_front)],
                        "plaster_cream_de", expect_n=(fr["ux"], 0.0, fr["uz"]), uv_scale=1.5)
        # roof cap overhang lip + gable mini ridge
        cap_y = y1 + 0.02
        _add_world_quad(sc, [_face_pt(fr, uc - hw - 0.10, cap_y, d_front + 0.12), _face_pt(fr, uc - hw - 0.10, cap_y, d_back),
                             _face_pt(fr, uc + hw + 0.10, cap_y, d_back), _face_pt(fr, uc + hw + 0.10, cap_y, d_front + 0.12)],
                        roof_mat, force_up=True, uv_scale=1.5)
        # dark-framed THA7 window in dormer front
        _add_face_quad(sc, fr, uc - 0.50, uc + 0.50, y0 + 0.22, y0 + 0.86, d_front + 0.025, "WhiteFrameDE")
        _add_face_quad(sc, fr, uc - 0.43, uc + 0.43, y0 + 0.28, y0 + 0.80, d_front + 0.042, "THA7WindowAtlasDE",
                       uv_rect=(0.05, 0.05, 0.45, 0.95))
        added += 1
    return added


def _emit_windows_v2(sc: MapScene, bh, idx: int, highrise: bool = False, tiny: bool = False, compact: bool = False, max_main_bays=None, boost: int = 0):
    n_edges = bh.n_edges
    edge_lens = [(i, bh.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    fl_h = bh.floor_h
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if tiny and L < 4.0:
            continue
        if L < 4.2:
            continue
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        if tiny:
            margin = 0.6
            usable = max(1.0, L - 2.0 * margin)
            nb = max(1, min(2 if is_main else 1, int(round(usable / 7.0))))
            bw = usable / nb
            ww = min(1.15, bw * 0.48)
            wh = min(1.30, fl_h - 1.05)
            if wh < 0.55:
                continue
            fl_max = min(bh.floors, 2 if is_main else 1)
            for fl in range(0, fl_max):
                fl_y0 = bh.plinth_top_y + fl * fl_h
                wy0 = fl_y0 + 0.85
                if wy0 + wh > bh.eave_y - 0.16:
                    wy0 = max(fl_y0 + 0.28, bh.eave_y - 0.16 - wh)
                if wy0 + wh - fl_y0 < 0.45:
                    continue
                for b in range(nb):
                    uc = margin + bw * (b + 0.5)
                    _emit_window_compact(sc, fr, uc, wy0, ww, wh, frame_mat, with_sill=False, with_mullion=False)
            continue
        margin = 0.52 if is_main else 0.72
        usable = max(1.0, L - 2.0 * margin)
        if compact:
            bay_w = 6.2 if is_main else (7.8 if is_second else 8.8)
            if highrise:
                max_bays = 4 if is_main else 2
            else:
                max_bays = 5 if is_main else (3 if is_second else 2)
        elif boost == 2:
            bay_w = 4.5 if is_main else (4.8 if is_second else 5.4)
            if highrise:
                max_bays = 7 if is_main else 5
            else:
                max_bays = 10 if is_main else (6 if is_second else 5)
        elif boost == 1:
            bay_w = (4.6 if is_main else 6.2) if is_second else (4.6 if is_main else 7.2)
            if highrise:
                max_bays = 7 if is_main else 3
            else:
                max_bays = 10 if is_main else (4 if is_second else 3)
        else:
            bay_w = 4.7 if is_main else (6.2 if is_second else 7.2)
            if highrise:
                max_bays = 6 if is_main else 3
            else:
                max_bays = 9 if is_main else (4 if is_second else 3)
        if max_main_bays is not None and is_main:
            max_bays = int(max_main_bays)
        nb = max(1, min(max_bays, int(round(usable / bay_w))))
        bw = usable / nb
        if highrise:
            ww = min(1.80 if is_main else 1.40, bw * 0.60)
            wh = min(1.28, fl_h - 1.08)
        else:
            ww = min(1.28 if is_main else 1.12, bw * 0.52)
            wh = min(1.40, fl_h - 1.04)
        if wh < 0.55:
            continue
        if compact:
            fl_max = min(bh.floors, 3 if (highrise and is_main) else (2 if highrise else (2 if is_main else 1)))
        elif boost == 2:
            fl_max = min(bh.floors, 7 if (highrise and is_main) else (4 if highrise else (4 if is_main else 3)))
        elif boost == 1:
            fl_max = min(bh.floors, 7 if (highrise and is_main) else (3 if highrise else (4 if is_main else 2)))
        else:
            fl_max = min(bh.floors, 6 if (highrise and is_main) else (3 if highrise else (3 if is_main else 2)))
        start_fl = 1 if (getattr(bh, "_has_shop_main", False) and is_main) else 0
        w_style_mullion = (not highrise) and (is_main or (boost and is_second)) and (idx % (2 if boost else 4) == 0) and (ww > 0.85)
        for fl in range(start_fl, fl_max):
            fl_y0 = bh.plinth_top_y + fl * fl_h
            wy0 = fl_y0 + 0.86
            if wy0 + wh > bh.eave_y - 0.16:
                wy0 = max(fl_y0 + 0.28, bh.eave_y - 0.16 - wh)
            if wy0 + wh - fl_y0 < 0.45:
                continue
            for b in range(nb):
                uc = margin + bw * (b + 0.5)
                _emit_window_compact(
                    sc, fr, uc, wy0, ww, wh, frame_mat,
                    with_sill=(is_main or (boost and is_second)),
                    with_mullion=(w_style_mullion and (fl < 2)),
                )
                if boost and (not highrise) and (ww > 0.85):
                    if boost == 2:
                        if (b + fl * 2 + idx + ei) % 4 == 1:
                            _emit_window_flowerbox(sc, fr, uc, wy0, ww)
                        if (b + idx + ei) % 5 == 0:
                            _emit_window_shutters(sc, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh)
                    elif is_main:
                        if (b + fl + idx) % 5 == 0:
                            _emit_window_flowerbox(sc, fr, uc, wy0, ww)
                        if idx % 3 == 0 and (b + fl + ei) % 3 == 0:
                            _emit_window_shutters(sc, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh)


def _emit_simple_door(sc: MapScene, fr, uc, y0, w=1.05, h=2.15, frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de"):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    _add_face_quad(sc, fr, u0 - 0.10, u1 + 0.10, y0, y0 + h + 0.10, 0.032, frame_mat)
    _add_face_quad(sc, fr, u0, u1, y0, y0 + h, 0.050, door_mat)


def _near_commercial_corridor(cx: float, cz: float, max_d: float = 22.0) -> str:
    """Return matched named commercial corridor within max_d meters of (cx, cz), else ''."""
    best_d = float(max_d)
    best_nm = ""
    for nm, segs in COMMERCIAL_CORRIDOR_SEGS.items():
        for a, c in segs:
            dx, dz = c[0] - a[0], c[1] - a[1]
            L2 = dx * dx + dz * dz
            if L2 < 1e-4:
                continue
            t = max(0.0, min(1.0, ((cx - a[0]) * dx + (cz - a[1]) * dz) / L2))
            d = math.hypot(cx - (a[0] + dx * t), cz - (a[1] + dz * t))
            if d < best_d:
                best_d = d
                best_nm = nm
    return best_nm


def _emit_framed_shopfront(sc: MapScene, fr, y0: float, ground_h: float = 2.75,
                           sign_text: str = "", awning_mat: str = "",
                           frame_mat: str = "DarkMetalFrameDE"):
    """Lightweight multi-bay glazed corner shopfront: kick plinth, THA7 glass bays,
    dark aluminum jambs/transom/mullions, fascia sign band, and optional slim canopy."""
    L = fr["L"]
    if L < 5.2:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    u0, u1 = 0.28, L - 0.28
    sh = min(2.50, max(2.05, ground_h - 0.35))
    # 1) recessed dark kick plinth
    _add_face_quad(sc, fr, u0, u1, y0, y0 + 0.36, 0.030, "plinth_dark_de")
    # 2) continuous multi-bay glazed facade band (THA7WindowAtlasDE)
    _add_face_quad(sc, fr, u0, u1, y0 + 0.36, y0 + sh, 0.038, "THA7WindowAtlasDE",
                   uv_rect=(0.05, 0.05, 0.45, 0.95))
    # 3) dark aluminum jambs & top transom
    _add_face_quad(sc, fr, u0 - 0.06, u0 + 0.08, y0, y0 + sh + 0.08, 0.068, frame_mat)
    _add_face_quad(sc, fr, u1 - 0.08, u1 + 0.06, y0, y0 + sh + 0.08, 0.068, frame_mat)
    _add_face_quad(sc, fr, u0, u1, y0 + sh - 0.06, y0 + sh + 0.08, 0.070, frame_mat)
    # 4) vertical mullions every ~2.1m
    nv = max(2, int(round((u1 - u0) / 2.1)))
    for k in range(1, nv):
        um = u0 + (u1 - u0) * k / nv
        _add_face_quad(sc, fr, um - 0.045, um + 0.045, y0 + 0.36, y0 + sh, 0.066, frame_mat)
    # 5) crisp sign fascia band
    fy0, fy1 = y0 + sh + 0.08, y0 + sh + 0.58
    if sign_text:
        try:
            sign_key = sc.mat_bank.make_shop_sign_tex(sign_text[:20], bg_rgb=(24, 34, 42), fg_rgb=(244, 242, 236))
            _add_face_quad(sc, fr, u0, u1, fy0, fy1, 0.078, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        except Exception:
            _add_face_quad(sc, fr, u0, u1, fy0, fy1, 0.078, "DarkMetalFrameDE")
    else:
        _add_face_quad(sc, fr, u0, u1, fy0, fy1, 0.074, "DarkMetalFrameDE")
    # 6) slim projecting canopy/awning kept within <=0.86m footprint clearance
    if awning_mat and _face_clear_out(sc, fr, u0, u1, d_max=0.96, step_u=1.3):
        ay = fy0 - 0.02
        d_out = 0.86
        _add_world_quad(sc, [_face_pt(fr, u0, ay, 0.08), _face_pt(fr, u0, ay, d_out),
                             _face_pt(fr, u1, ay, d_out), _face_pt(fr, u1, ay, 0.08)],
                        awning_mat, force_up=True, uv_scale=1.5)
        _add_world_quad(sc, [_face_pt(fr, u0, ay - 0.08, 0.08), _face_pt(fr, u0, ay - 0.24, d_out),
                             _face_pt(fr, u1, ay - 0.24, d_out), _face_pt(fr, u1, ay - 0.08, 0.08)],
                        awning_mat, force_up=True, uv_scale=1.5)
        _add_world_quad(sc, [_face_pt(fr, u0, ay - 0.24, d_out), _face_pt(fr, u1, ay - 0.24, d_out),
                             _face_pt(fr, u1, ay - 0.40, d_out), _face_pt(fr, u0, ay - 0.40, d_out)],
                        awning_mat, expect_n=(nx, 0.0, nz), uv_scale=1.5)
    return True


def _emit_balcony(sc: MapScene, fr, uc, foot_y, width=2.1, depth=1.02):
    if not _face_clear_out(sc, fr, uc - width * 0.5 - 0.15, uc + width * 0.5 + 0.15, d_max=depth + 0.15, step_u=0.6):
        return
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, float(y), p0z + uz * u + nz * d)

    u0, u1 = uc - width * 0.5, uc + width * 0.5
    # slab top & bottom & front fascia
    _add_world_quad(sc, [pt(u0, foot_y, 0.0), pt(u0, foot_y, depth), pt(u1, foot_y, depth), pt(u1, foot_y, 0.0)],
                    "concrete_conc", force_up=True, uv_scale=1.2)
    _add_world_quad(sc, [pt(u0, foot_y - 0.12, 0.0), pt(u1, foot_y - 0.12, 0.0), pt(u1, foot_y - 0.12, depth), pt(u0, foot_y - 0.12, depth)],
                    "concrete_conc", expect_n=(0.0, -1.0, 0.0), uv_scale=1.2)
    _add_world_quad(sc, [pt(u0, foot_y - 0.12, depth), pt(u1, foot_y - 0.12, depth), pt(u1, foot_y, depth), pt(u0, foot_y, depth)],
                    "concrete_conc", expect_n=(nx, 0.0, nz), uv_scale=1.2)
    # rail front face + top bar + side returns for true 3D volume
    rh = 0.95
    _add_world_quad(sc, [pt(u0, foot_y, depth), pt(u1, foot_y, depth), pt(u1, foot_y + rh, depth), pt(u0, foot_y + rh, depth)],
                    "GalvSteelDE", expect_n=(nx, 0.0, nz), uv_scale=0.6)
    _add_world_quad(sc, [pt(u0, foot_y + rh, depth - 0.04), pt(u1, foot_y + rh, depth - 0.04), pt(u1, foot_y + rh, depth + 0.02), pt(u0, foot_y + rh, depth + 0.02)],
                    "GalvSteelDE", force_up=True, uv_scale=0.6)
    _add_world_quad(sc, [pt(u0, foot_y, 0.02), pt(u0, foot_y, depth), pt(u0, foot_y + rh, depth), pt(u0, foot_y + rh, 0.02)],
                    "GalvSteelDE", expect_n=(-ux, 0.0, -uz), uv_scale=0.6)
    _add_world_quad(sc, [pt(u1, foot_y, depth), pt(u1, foot_y, 0.02), pt(u1, foot_y + rh, 0.02), pt(u1, foot_y + rh, depth)],
                    "GalvSteelDE", expect_n=(ux, 0.0, uz), uv_scale=0.6)


def _add_highrise_details(sc: MapScene, bh, idx: int, highrise: bool, cx: float, cz: float, roof_top: float):
    if not highrise:
        return
    edge_lens = sorted([(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)], key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    fr_m = bh.faces[str(main_edge)]
    # 1) Stairwell glazing strip on main face (if length >= 9m)
    if fr_m["L"] >= 8.5:
        uc = fr_m["L"] * (0.5 if idx % 2 == 0 else 0.32)
        sw = 2.4
        ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
        p0x, p0z = fr_m["p0"]

        def pt(u, y, d):
            return (p0x + ux * u + nx * d, float(y), p0z + uz * u + nz * d)

        u0, u1 = uc - sw * 0.5, uc + sw * 0.5
        y0, y1 = bh.plinth_top_y, bh.eave_y - 0.15
        _add_face_quad(sc, fr_m, u0, u1, y0, y1, 0.045, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        # white side fins & simplified floor transoms
        _add_face_quad(sc, fr_m, u0 - 0.14, u0, y0, y1, 0.10, "ConcreteLightDE")
        _add_face_quad(sc, fr_m, u1, u1 + 0.14, y0, y1, 0.10, "ConcreteLightDE")
        for fl in range(1, min(bh.floors + 1, 7)):
            yy = y0 + fl * bh.floor_h
            if yy < y1 - 0.1:
                _add_face_quad(sc, fr_m, u0, u1, yy - 0.10, yy + 0.10, 0.085, "WhiteFrameDE")
        # projecting stair tower cap above eave
        ycap = bh.eave_y + 0.2
        w_cap = [pt(u0 - 0.35, ycap, 0.0), pt(u0 - 0.35, ycap, 0.85), pt(u1 + 0.35, ycap, 0.85), pt(u1 + 0.35, ycap, 0.0)]
        _add_world_quad(sc, w_cap, "concrete_conc", force_up=True)
        _add_world_quad(sc, [pt(u0 - 0.35, ycap - 0.16, 0.85), pt(u1 + 0.35, ycap - 0.16, 0.85), pt(u1 + 0.35, ycap, 0.85), pt(u0 - 0.35, ycap, 0.85)],
                        "concrete_conc", expect_n=(nx, 0.0, nz))
        _add_world_quad(sc, [pt(u0 - 0.35, ycap - 0.16, 0.0), pt(u1 + 0.35, ycap - 0.16, 0.0), pt(u1 + 0.35, ycap - 0.16, 0.85), pt(u0 - 0.35, ycap - 0.16, 0.85)],
                        "concrete_conc", expect_n=(0.0, -1.0, 0.0))
        # 2) Single balcony stack (floors 1..min(4, floors)) beside stairwell
        uc_b = fr_m["L"] * 0.22 if uc > fr_m["L"] * 0.5 else fr_m["L"] * 0.78
        if abs(uc_b - uc) < sw * 0.75:
            uc_b = fr_m["L"] * (0.75 if uc < fr_m["L"] * 0.5 else 0.25)
        for fl in range(1, min(bh.floors, 4)):
            _emit_balcony(sc, fr_m, uc_b, bh.plinth_top_y + fl * bh.floor_h, width=2.2, depth=1.05)
        # 3) Entrance canopy on main face
        u_can = fr_m["L"] * 0.5
        if _face_clear_out(sc, fr_m, u_can - 1.6, u_can + 1.6, d_max=1.55, step_u=0.8):
            yc = bh.plinth_top_y + 2.65
            _add_world_quad(sc, [pt(u_can - 1.6, yc, 0.1), pt(u_can - 1.6, yc, 1.45), pt(u_can + 1.6, yc, 1.45), pt(u_can + 1.6, yc, 0.1)],
                            "concrete_conc", force_up=True)
            _add_world_quad(sc, [pt(u_can - 1.6, yc - 0.14, 1.45), pt(u_can + 1.6, yc - 0.14, 1.45), pt(u_can + 1.6, yc, 1.45), pt(u_can - 1.6, yc, 1.45)],
                            "concrete_conc", expect_n=(nx, 0.0, nz))
    # 4) Roof lift overrun + HVAC + antenna
    lx0, ly0, lz0 = sc.to_local(cx - 1.8, roof_top, cz - 1.6)
    lx1, ly1, lz1 = sc.to_local(cx + 1.8, roof_top + 2.2, cz + 1.6)
    sc.mesh.add_box_world((min(lx0, lx1), min(ly0, ly1), min(lz0, lz1)),
                          (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1)), "plaster_grey_de", skip_bottom=True)
    _add_world_box(sc, cx - 3.2, roof_top, cz + 1.5, cx - 1.5, roof_top + 1.0, cz + 2.8, "GalvSteelDE")
    if bh.floors >= 7:
        _add_world_cyl(sc, cx + 2.3, cz - 1.8, roof_top, roof_top + 4.6, 0.045, "GalvSteelDE", segs=5, cap_top=True)
        _add_world_beam(sc, (cx + 1.7, roof_top + 3.7, cz - 1.8), (cx + 2.9, roof_top + 3.7, cz - 1.8), 0.025, "GalvSteelDE", segs=4)


# ---------------------------------------------------------------------------
# Generic matched building builder (Cycle 2 dense)
# ---------------------------------------------------------------------------

def _build_tiny_box(sc: MapScene, bld: dict, idx: int, block_id: str, wall_mat: str):
    """Lightweight detailed box for garages, sheds, greenhouses & small infill houses:
    - crisp plinths, low-pitch gable roofs + eaves fascias on short quad sheds/garages,
    - sectional steel garage doors (GarageDoorSteelDE, non-emissive) on garages/sheds,
    - tall stacked THA7 window bays on narrow infill apartment blocks (h >= 7 m).
    """
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    if len(poly) < 3:
        return None
    tags = bld.get("tags") or {}
    btype = str(bld.get("building_type") or tags.get("building") or "").lower()
    h_raw = float(bld.get("height_m") or 3.0)
    h_total = max(2.3, h_raw)
    fp = None
    for mbuf, mpts in ((0.34, 6), (0.20, 6), (0.12, 6), (0.06, 4)):
        fp = _safe_fp(sc, poly, buf=mbuf, min_area=3.0, max_pts=mpts)
        if fp is not None:
            break
    if fp is None:
        return None
    if _poly_signed_area(fp) > 0.0:
        fp = list(reversed(fp))
    n = len(fp)
    cx, cz = _poly_centroid(fp)
    gs = [float(sc.fsb.surface_y(cx, cz, mode="max_ground"))]
    for p in fp:
        gs.append(float(sc.fsb.hgt_at(p[0], p[1])))
    gmin = min(gs)
    y_base = gmin - 1.35
    plinth_top = gmin + 0.28
    is_tall_infill = (h_total >= 6.8 and btype in ("apartments", "house", "detached", "terrace", "semidetached_house", "residential", "yes", ""))
    eave_y = (gmin + min(h_total, 18.5)) if is_tall_infill else max(gmin + 2.35, gmin + min(h_total, 5.2))
    is_garage_like = btype in ("garages", "garage", "shed", "carport")
    is_allotment = btype in ("allotment_house", "greenhouse")
    roof_mat = "roof_clay_de" if (is_allotment or btype in ("house", "yes") and idx % 3 == 0) else ("concrete_conc" if idx % 2 == 0 else "roof_metal_de")
    gable_mat = "plaster_cream_de"
    # Decide low-pitch gable roof for 4-sided short sheds/garages/allotments (within buf=0.34 clearance!)
    e_lens = sorted([(math.hypot(fp[(i + 1) % n][0] - fp[i][0], fp[(i + 1) % n][1] - fp[i][1]), i) for i in range(n)], reverse=True)
    L_max, ei = e_lens[0]
    L_2nd, ei2 = e_lens[1] if n > 1 else (0.0, ei)
    use_low_gable = (n == 4 and not is_tall_infill and L_max >= 2.6 and L_2nd >= 2.0 and idx % 5 != 0)
    # walls (outward normals for physical CCW: n=(-uz, ux))
    plinth_mat = "plinth_dark_de" if (wall_mat.startswith("plaster") or is_garage_like) else "concrete_conc"
    for i in range(n):
        a = fp[i]
        b = fp[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.05:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        _add_world_quad(sc, [(a[0], y_base, a[1]), (b[0], y_base, b[1]),
                             (b[0], plinth_top, b[1]), (a[0], plinth_top, a[1])],
                        plinth_mat,
                        expect_n=(nx, 0.0, nz), uv_scale=1.5)
        _add_world_quad(sc, [(a[0], plinth_top, a[1]), (b[0], plinth_top, b[1]),
                             (b[0], eave_y, b[1]), (a[0], eave_y, a[1])],
                        wall_mat, expect_n=(nx, 0.0, nz), uv_scale=2.0)
    # Roof: low-pitch gable with slight eave overhang (<=0.16m inside buf=0.34m) or flat cap
    if use_low_gable:
        a0 = fp[ei]
        b0 = fp[(ei + 1) % n]
        # ridge runs parallel to longest edge ei, at mid-distance between edge ei and opposite edge
        opp = fp[(ei + 2) % n]
        opp2 = fp[(ei + 3) % n]
        rm_x = 0.5 * (opp[0] + opp2[0])
        rm_z = 0.5 * (opp[1] + opp2[1])
        ridge_h = min(1.15, max(0.55, L_2nd * 0.24))
        yr = eave_y + ridge_h
        # overhang 0.15m along edge tangent; cap at midpoint edges to stay strictly inside buf 0.34
        ov = 0.15
        dx, dz = b0[0] - a0[0], b0[1] - a0[1]
        dl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / dl, dz / dl
        r_a = (a0[0] - ux * ov, yr, a0[1] - uz * ov)
        r_b = (b0[0] + ux * ov, yr, b0[1] + uz * ov)
        e_a = (a0[0] - ux * ov, eave_y, a0[1] - uz * ov)
        e_b = (b0[0] + ux * ov, eave_y, b0[1] + uz * ov)
        _add_world_quad(sc, [e_a, e_b, r_b, r_a], roof_mat, force_up=True, uv_scale=2.0)
        # opposite slope (edge opp2 -> opp)
        c0, d0 = fp[(ei + 2) % n], fp[(ei + 3) % n]
        e_c = (c0[0] + ux * ov, eave_y, c0[1] + uz * ov)
        e_d = (d0[0] - ux * ov, eave_y, d0[1] - uz * ov)
        _add_world_quad(sc, [e_d, e_c, r_b, r_a], roof_mat, force_up=True, uv_scale=2.0)
        # gable triangles at both ends (reuse wall/gable material)
        _add_world_tri(sc, [(a0[0], eave_y, a0[1]), (fp[(ei + 3) % n][0], eave_y, fp[(ei + 3) % n][1]), (r_a[0], yr, r_a[2])],
                       gable_mat, expect_n=(-ux, 0.0, -uz))
        _add_world_tri(sc, [(b0[0], eave_y, b0[1]), (fp[(ei + 2) % n][0], eave_y, fp[(ei + 2) % n][1]), (r_b[0], yr, r_b[2])],
                       gable_mat, expect_n=(ux, 0.0, uz))
        # front eaves fascia trim bar along main edge
        _add_world_quad(sc, [(a0[0], eave_y - 0.10, a0[1]), (b0[0], eave_y - 0.10, b0[1]),
                             (b0[0], eave_y + 0.02, b0[1]), (a0[0], eave_y + 0.02, a0[1])],
                        "plinth_dark_de", expect_n=(-uz, 0.0, ux), uv_scale=2.0)
    else:
        # flat roof deck cap (inset slightly inside footprint) + raised parapet lip on main edge
        ins = 0.08
        roof_pts = []
        for p in fp:
            vx, vz = p[0] - cx, p[1] - cz
            vl = math.hypot(vx, vz) or 1.0
            roof_pts.append((p[0] - vx / vl * ins, eave_y + 0.06, p[1] - vz / vl * ins))
        if n == 4 and not is_tall_infill:
            # low-slope mono-pitch shed deck (+0.42m rise toward back) for visual depth
            a0 = fp[ei]
            b0 = fp[(ei + 1) % n]
            dx, dz = b0[0] - a0[0], b0[1] - a0[1]
            dl = math.hypot(dx, dz) or 1.0
            ux, uz = dx / dl, dz / dl
            nx, nz = -uz, ux
            c0, d0 = fp[(ei + 2) % n], fp[(ei + 3) % n]
            yr_f = eave_y + 0.05
            yr_b = eave_y + 0.42
            _add_world_quad(sc, [(a0[0], yr_f, a0[1]), (b0[0], yr_f, b0[1]),
                                 (c0[0], yr_b, c0[1]), (d0[0], yr_b, d0[1])],
                            roof_mat, force_up=True, uv_scale=2.0)
            # back fascia/coping trim
            _add_world_quad(sc, [(d0[0], yr_b - 0.12, d0[1]), (c0[0], yr_b - 0.12, c0[1]),
                                 (c0[0], yr_b, c0[1]), (d0[0], yr_b, d0[1])],
                            "plinth_dark_de", expect_n=(-nx, 0.0, -nz), uv_scale=2.0)
        elif n == 4:
            _add_world_quad(sc, roof_pts, roof_mat, force_up=True, uv_scale=1.5)
        else:
            for k in range(1, n - 1):
                _add_world_tri(sc, [roof_pts[0], roof_pts[k], roof_pts[k + 1]], roof_mat, expect_n=(0.0, 1.0, 0.0))
    # Main wall details: sectional steel garage door OR stacked windows for tall infill
    if L_max >= 3.0:
        a = fp[ei]
        b = fp[(ei + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        fr = {"p0": a, "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}
        if is_garage_like and L >= 2.4 and not is_tall_infill:
            # Crisp sectional steel garage door (non-emissive GarageDoorSteelDE) + lintel
            dw = min(2.55, L * 0.72)
            dh = min(2.15, max(1.75, eave_y - plinth_top - 0.28))
            uc = L * 0.5
            _add_face_quad(sc, fr, uc - dw * 0.5, uc + dw * 0.5, plinth_top, plinth_top + dh, 0.042, "GarageDoorSteelDE")
            # door surround frame (dark steel jambs & lintel)
            _add_face_quad(sc, fr, uc - dw * 0.5 - 0.09, uc - dw * 0.5, plinth_top, plinth_top + dh + 0.09, 0.055, "DarkMetalFrameDE")
            _add_face_quad(sc, fr, uc + dw * 0.5, uc + dw * 0.5 + 0.09, plinth_top, plinth_top + dh + 0.09, 0.055, "DarkMetalFrameDE")
            _add_face_quad(sc, fr, uc - dw * 0.5, uc + dw * 0.5, plinth_top + dh, plinth_top + dh + 0.09, 0.055, "DarkMetalFrameDE")
        elif is_tall_infill and L >= 4.0:
            # Stacked multi-floor THA7 windows on narrow infill apartment blocks
            n_fl = max(2, min(7, int(round((eave_y - plinth_top) / 2.95))))
            fl_h = (eave_y - plinth_top) / n_fl
            nw = 1 if L < 7.5 else 2
            for f in range(n_fl):
                wy0 = plinth_top + f * fl_h + 0.85
                wh = min(1.32, fl_h - 0.72)
                if wh < 0.55:
                    continue
                for bi in range(nw):
                    uc = 0.55 + (L - 1.1) * (bi + 0.5) / nw
                    try:
                        _emit_window_compact(sc, fr, uc, wy0, min(1.12, L / (nw * 2.4)), wh,
                                             FRAME_MATS[idx % len(FRAME_MATS)], with_sill=(f == 0), with_mullion=(f < 2 and idx % 2 == 0))
                    except Exception:
                        pass
        elif L >= 4.2:
            nw = 1 if L < 7.5 else 2
            for bi in range(nw):
                uc = L * (bi + 0.5) / nw
                try:
                    _emit_window_compact(sc, fr, uc, plinth_top + 0.72, min(1.05, L / (nw * 2.3)), 1.05,
                                         FRAME_MATS[idx % len(FRAME_MATS)], with_sill=True, with_mullion=False)
                except Exception:
                    pass
        # Secondary compact window on opposite side for tall infill & larger sheds
        if (is_tall_infill or L_max >= 6.2) and L_2nd >= 3.8:
            a2 = fp[ei2]
            b2 = fp[(ei2 + 1) % n]
            dx2, dz2 = b2[0] - a2[0], b2[1] - a2[1]
            L2 = math.hypot(dx2, dz2)
            ux2, uz2 = dx2 / L2, dz2 / L2
            nx2, nz2 = -uz2, ux2
            fr2 = {"p0": a2, "ux": ux2, "uz": uz2, "nx": nx2, "nz": nz2, "L": L2}
            n_fl2 = max(1, min(4, int(round((eave_y - plinth_top) / 2.95)))) if is_tall_infill else 1
            fl_h2 = (eave_y - plinth_top) / n_fl2
            for f2 in range(n_fl2):
                wy0_2 = plinth_top + f2 * fl_h2 + 0.85
                wh2 = min(1.15, fl_h2 - 0.72)
                if wh2 < 0.55:
                    continue
                try:
                    _emit_window_compact(sc, fr2, L2 * 0.5, wy0_2, min(1.0, L2 * 0.34), wh2,
                                         FRAME_MATS[(idx + 1) % len(FRAME_MATS)], with_sill=(f2 == 0), with_mullion=False)
                except Exception:
                    pass
    # collision box (min-area OBB, slightly inset so audit grid never touches asphalt)
    best = None
    for i in range(n):
        dx = fp[(i + 1) % n][0] - fp[i][0]
        dz = fp[(i + 1) % n][1] - fp[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in fp]
        pv = [p[0] * vx + p[1] * vz for p in fp]
        u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        ar = lu * lv
        if best is None or ar < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cxx = uc * ux + vc * vx
            czz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                Lb, Wb = lu, lv
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                Lb, Wb = lv, lu
            best = (ar, cxx, czz, Lb, Wb, yaw)
    if best is not None:
        _, bcx, bcz, Lb, Wb, yaw = best
        try:
            sc.register_collision_box(f"{block_id}_tiny{idx:03d}", "building",
                                      bcx, bcz, round(Lb * 0.96, 2), round(Wb * 0.96, 2),
                                      yaw, gmin, round(eave_y - gmin + 0.3, 2))
        except Exception:
            pass
    return {"tiny": True}


def _build_building_v2(sc: MapScene, bld: dict, idx: int, block_id: str, compact: bool = False, boost: int = 0):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    if not poly:
        return None
    name = str(bld.get("name") or "").strip()
    shop_name = str(bld.get("shop_name") or "").strip()
    tags = bld.get("tags") or {}
    btype = str(bld.get("building_type") or tags.get("building") or "").lower()
    rshape = str(bld.get("roof_shape") or tags.get("roof:shape") or "").lower()
    rcol = str(bld.get("roof_colour") or tags.get("roof:colour") or "").lower()
    h_total = max(3.2, float(bld.get("height_m") or 9.5))
    cleaned = _clean_poly(poly, max_pts=12)
    n_cl = len(cleaned)
    area_est = abs(_poly_signed_area(cleaned)) if n_cl >= 3 else float(bld.get("area_m2") or 0.0)

    # Choose roof type & wall/roof materials
    want_pitched = False
    wall_mat = None
    roof = "flat"
    roof_mat = "concrete_conc"

    if "ESV Jahn" in name:
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    elif "Aerzte" in name or "\u00c4rzte" in name:
        wall_mat, roof, roof_mat = "plaster_grey_de", "flat", "roof_metal_de"
    elif "DRK" in name:
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "roof_metal_de"
    elif "Haus P" in name:
        wall_mat, roof, roof_mat = "plaster_warm_de", "hip", "roof_clay_de"
    elif "Brotladen" in shop_name or "Brotladen" in name:
        wall_mat, roof, roof_mat = "plaster_cream_de", "flat", "concrete_conc"
    elif h_total >= 18.0 and btype in ("apartments", "yes", ""):
        wall_mat = ["plaster_grey_de", "plaster_cream_de", "ConcreteLightDE", "plaster_warm_de"][idx % 4]
        roof, roof_mat = "flat", "concrete_conc"
    elif "flat" in rshape or (h_total >= 13.5 and area_est > 220.0 and btype in ("commercial", "retail", "industrial")):
        wall_mat = ["plaster_cream_de", "plaster_grey_de", "plaster_warm_de", "ConcreteLightDE"][idx % 4]
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 3 == 0 else "concrete_conc"
    elif ("hip" in rshape or "half-hipped" in rshape or "pyramidal" in rshape) and n_cl == 4:
        wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 2 == 0) else "roof_clay_de"
        want_pitched = True
    elif "gab" in rshape and n_cl == 4:
        wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
        roof = "gable"
        roof_mat = "roof_slate_de" if (idx % 3 == 0 or "slate" in rcol) else "roof_clay_de"
        want_pitched = True
    elif n_cl == 4 and rshape == "" and h_total >= 7.0 and idx % 5 != 0:
        wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
        roof = "hip" if idx % 4 == 0 else "gable"
        roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"
        want_pitched = True
    elif area_est >= 400.0 and btype in ("commercial", "retail", "industrial"):
        wall_mat, roof, roof_mat = ("plaster_grey_de" if idx % 2 == 0 else "brick_sand_de"), "flat", "roof_metal_de"
    else:
        wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
        roof = "flat"
        roof_mat = "concrete_conc" if idx % 3 != 0 else "roof_metal_de"

    tiny_pre = (area_est < 78.0 or btype in ("allotment_house", "garages", "garage", "shed", "carport", "greenhouse"))
    if tiny_pre:
        return _build_tiny_box(sc, bld, idx, block_id, wall_mat=wall_mat or "plaster_cream_de")
    # Footprint clearance: pitched roofs need 0.44m overhang buffer; flat roofs 0.24m
    fp = None
    if want_pitched and not tiny_pre:
        fp = _safe_fp(sc, poly, buf=0.44, min_area=14.0, max_pts=12)
        if fp is None or len(fp) != 4:
            roof, roof_mat = "flat", ("roof_metal_de" if idx % 3 == 0 else "concrete_conc")
            fp = _safe_fp(sc, poly, buf=0.24, min_area=14.0, max_pts=12)
    elif tiny_pre:
        # very small sheds/garages: allow tiny footprint area and tighter buffer fallback.
        # Tiny buildings always use flat roofs (0.32m pitched overhang would intrude onto asphalt).
        roof, roof_mat = "flat", ("concrete_conc" if idx % 2 == 0 else "roof_metal_de")
        for mbuf, mmin, mpts in ((0.34, 3.0, 8), (0.20, 3.0, 8), (0.12, 3.0, 8), (0.06, 3.0, 6)):
            fp = _safe_fp(sc, poly, buf=mbuf, min_area=mmin, max_pts=mpts)
            if fp is not None:
                break
        if fp is not None and len(fp) != 4:
            roof, roof_mat = "flat", ("concrete_conc" if idx % 2 == 0 else "roof_metal_de")
    else:
        fp = _safe_fp(sc, poly, buf=0.24, min_area=14.0, max_pts=12)
    if fp is None:
        return None
    if len(fp) != 4:
        roof = "flat"
    if roof in ("gable", "hip") and not want_pitched and len(fp) == 4:
        roof = "flat"

    # Plinth/floor math matched to LoD2 height
    if tiny_pre:
        p_h = 0.26
        fl_h = 2.85
        if roof == "flat":
            roof_add = 0.30
            floors = 1
            floor_h = max(2.2, h_total - p_h - roof_add)
        else:
            e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short_span = min(e0, e1)
            roof_add = min(2.0, max(0.9, short_span * 0.26)) if roof == "gable" else min(1.9, max(0.85, short_span * 0.24))
            floors = max(1, min(2, int(round((h_total - p_h - roof_add) / fl_h))))
            floor_h = max(2.35, (h_total - p_h - roof_add) / floors)
    else:
        p_h = 0.65 if h_total >= 6.0 else 0.32
        if roof == "flat":
            roof_add = 0.55 if h_total >= 6.0 else 0.35
            fl_h = 3.20 if h_total > 15 else 3.0
            floors = max(1, min(11, int(round((h_total - p_h - roof_add) / fl_h))))
            floor_h = max(2.5, (h_total - p_h - roof_add) / floors)
        else:
            e0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
            e1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
            short_span = min(e0, e1)
            roof_add = min(3.6, max(1.6, short_span * 0.30)) if roof == "gable" else min(3.4, max(1.5, short_span * 0.28))
            fl_h = 3.0
            floors = max(1, min(8, int(round((h_total - p_h - roof_add) / fl_h))))
            floor_h = max(2.65, (h_total - p_h - roof_add) / floors)

    highrise = (h_total >= 18.0 and roof == "flat" and area_est >= 120.0)
    bname = f"{block_id}_b{idx:03d}"
    bh = sc.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
        roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
        plinth_h=p_h, mask=False, collider=True, name=bname,
    )
    if bh is None:
        return None

    # Named/shop/commercial ground-floor shopfront
    edge_lens = sorted([(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)], key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    shop_text = ""
    is_shop_candidate = False
    if shop_name:
        shop_text = kbk._ascii_clean(shop_name, 22)
        is_shop_candidate = True
    elif "Brotladen" in name:
        shop_text, is_shop_candidate = "SCHWAELMER BROTLADEN", True
    elif "Aerzte" in name or "\u00c4rzte" in name:
        shop_text, is_shop_candidate = "AERZTEHAUS", True
    elif "DRK" in name:
        shop_text, is_shop_candidate = "DRK RETTUNGSWACHE", True
    elif "ESV Jahn" in name:
        shop_text, is_shop_candidate = "ESV JAHN KASSEL", True

    bh._has_shop_main = False
    fr_main = bh.faces[str(main_edge)]
    # Corridor proximity for commercial ground floors (Breitscheid, Teich, Uffelmann, Hohnemann, Zentgrafen, Friedrich-Ebert)
    corridor_nm = _near_commercial_corridor(float(bld.get("cx") or 0.0), float(bld.get("cz") or 0.0), max_d=(28.0 if not boost else 22.0))
    is_corridor_commercial = False
    if is_shop_candidate and fr_main["L"] >= 6.2 and floors >= 1 and _face_clear_out(sc, fr_main, 0.2, fr_main["L"] - 0.2, d_max=1.04, step_u=1.2):
        aw_colors = [(152, 34, 34), (28, 68, 128), (34, 96, 54), None]
        aw = aw_colors[idx % len(aw_colors)]
        try:
            bh.add_shopfront(
                str(main_edge), ground_h=min(3.55, floor_h * 1.06),
                sign_text=shop_text[:22] or None,
                awning_color=aw, frame_mat="DarkMetalFrameDE", margin_ratio=0.07,
            )
            bh._has_shop_main = True
        except Exception:
            bh._has_shop_main = False

    # Commercial/retail generic ground-floor shopfront for commercial blocks without a named shop
    if (not bh._has_shop_main) and btype in ("commercial", "retail", "industrial", "office", "kiosk", "service") and area_est >= 110.0 and fr_main["L"] >= 6.5 and floors >= 1:
        if _face_clear_out(sc, fr_main, 0.2, fr_main["L"] - 0.2, d_max=1.04, step_u=1.4):
            try:
                shop_labels = ["LAGER", "HANDEL", "WERKSTATT", "KANZLEI", "MARKT", "GEWERBE"]
                aw_opt = ((152, 34, 34) if idx % 3 == 0 else ((28, 68, 128) if idx % 3 == 1 else None))
                bh.add_shopfront(str(main_edge), ground_h=min(3.45, max(2.6, floor_h * 1.05)),
                                 sign_text=shop_labels[idx % len(shop_labels)],
                                 awning_color=aw_opt, frame_mat="DarkMetalFrameDE", margin_ratio=0.07)
                bh._has_shop_main = True
            except Exception:
                pass

    # Corner commercial / mixed-use glazed multi-bay portals along main corridors (Breitscheid, Teich, Uffelmann, etc.)
    if (not bh._has_shop_main) and (not compact) and corridor_nm and area_est >= 110.0 and fr_main["L"] >= 6.2 and floors >= 1:
        if btype in ("retail", "commercial", "office", "service", "kiosk", "apartments", "yes", "") and _face_clear_out(sc, fr_main, 0.25, fr_main["L"] - 0.25, d_max=0.92, step_u=1.3):
            corridor_signs = [
                "BUECKEREI", "APOTHEKE", "BACKEREI", "FRISEUR", "PRAXIS", "CAFE",
                "FLEISCHEREI", "STUDIO", "BUERO", "KANZLEI", "FOTOHANDEL", "RADHAUS",
            ]
            s_lbl = ""
            if idx % 3 != 2:
                if "Breitscheid" in corridor_nm or "Friedrich-Ebert" in corridor_nm:
                    s_lbl = ["RADHAUS", "PRAXIS", "BUECKEREI", "CAFE", "STUDIO"][idx % 5]
                elif "Teich" in corridor_nm or "Zentgrafen" in corridor_nm:
                    s_lbl = ["APOTHEKE", "BACKEREI", "FRISEUR", "MARKT", "BUERO"][idx % 5]
                else:
                    s_lbl = ["FOTOHANDEL", "WERKSTATT", "GARTENMARKT", "KANZLEI", "LADEN"][idx % 5]
            aw_m = "RedSteelDE" if idx % 4 == 0 else ("DarkMetalFrameDE" if idx % 4 == 1 else "")
            if _emit_framed_shopfront(sc, fr_main, bh.plinth_top_y, ground_h=min(3.25, max(2.65, floor_h)), sign_text=s_lbl, awning_mat=aw_m):
                bh._has_shop_main = True
                is_corridor_commercial = True
                # subtle concrete cornice band separating ground-floor glazing from upper floors
                _add_face_quad(sc, fr_main, 0.18, fr_main["L"] - 0.18, bh.plinth_top_y + 3.38, bh.plinth_top_y + 3.56, 0.085, "ConcreteLightDE")

    # Cycle 6: lightweight multi-bay glazed shop portals on non-boosted corner/secondary faces
    # (plain dark fascia + THA7 glass band, no new sign texture -> near-zero texture cost).
    _corner_portal_ok = (floors >= 2 and edge_lens[1][1] >= 6.0 and (not compact) and (not tiny_pre) and boost == 0
                         and btype in ("apartments", "yes", "", "residential", "retail", "commercial", "office", "service", "detached", "semidetached_house", "house"))
    _want_corner_portal = (corridor_nm and idx % 2 == 0) or (not corridor_nm and idx % 6 == 1)
    if (not compact) and (not tiny_pre) and boost == 0 and floors >= 2 and edge_lens[1][1] >= 6.0 and _want_corner_portal:
        if btype in ("apartments", "yes", "", "residential", "retail", "commercial", "office", "service", "detached", "semidetached_house", "house"):
            fr_sec = bh.faces[str(second_edge)]
            if fr_sec["L"] >= 6.0 and _face_clear_out(sc, fr_sec, 0.25, fr_sec["L"] - 0.25, d_max=0.92, step_u=1.3):
                c_lbl = ""
                if idx % 4 == 0:
                    c_lbl = ["LADEN", "MARKT", "STUDIO", "GALERIE", "BUERO", "WERKSTATT"][idx % 6]
                if _emit_framed_shopfront(sc, fr_sec, bh.plinth_top_y, ground_h=min(3.25, max(2.65, floor_h)),
                                          sign_text=c_lbl, awning_mat=("AwningCreamDE" if idx % 4 == 0 else "")):
                    _add_quad = _add_face_quad(sc, fr_sec, 0.18, fr_sec["L"] - 0.18, bh.plinth_top_y + 3.38, bh.plinth_top_y + 3.56, 0.085, "ConcreteLightDE")
                    # do not suppress the main-face corridor shopfront: corner portals complement later broadside fronts

    bh.flush_faces()
    tiny_b = tiny_pre
    _emit_windows_v2(sc, bh, idx, highrise=highrise, tiny=tiny_b, compact=compact, boost=(boost if not compact else 0))

    # Corridor ground-floor stone sills / facade trim & balcony stacks (non-compact, within headroom)
    if (not tiny_b) and (not compact) and corridor_nm and floors >= 2 and fr_main["L"] >= 6.5:
        # Concrete/stone belt course above ground floor on corridor buildings
        if not is_corridor_commercial and not bh._has_shop_main:
            _add_face_quad(sc, fr_main, 0.15, fr_main["L"] - 0.15, bh.plinth_top_y + floor_h - 0.06, bh.plinth_top_y + floor_h + 0.08, 0.062, "ConcreteLightDE")
        # Extra balconies on upper floors for corridor-facing apartments
        if 2 <= floors <= 8 and btype in ("apartments", "yes", "residential", "") and idx % 2 == 0:
            uc_b = fr_main["L"] * (0.28 if idx % 4 == 0 else 0.72)
            if not bh._has_shop_main or True:
                for fl in range(1, min(floors, 4)):
                    _emit_balcony(sc, fr_main, uc_b, bh.plinth_top_y + fl * floor_h, width=2.2, depth=1.0)

    # Entry door on secondary face for non-shop residential buildings (lightweight)
    if (not tiny_b) and (not bh._has_shop_main) and floors >= 2 and edge_lens[1][1] >= 5.5 and (idx % 2 == 0 or corridor_nm):
        fr_d = bh.faces[str(second_edge)]
        c_u = fr_d["L"] * 0.5
        if _face_clear_out(sc, fr_d, c_u - 0.7, c_u + 0.7, d_max=0.15, step_u=0.5):
            _emit_simple_door(sc, fr_d, c_u, bh.plinth_top_y)

    # High-rise details vs regular apartments
    if highrise:
        roof_top = bh.eave_y + 0.16
        if not compact:
            _add_highrise_details(sc, bh, idx, True, float(bld["cx"]), float(bld["cz"]), roof_top)
    elif (not tiny_b) and (not compact):
        # Lightweight balcony floor/bars on some apartments
        if floors >= 3 and floors <= 7 and area_est >= 150.0 and (idx % 4 == 0 or (boost and idx % 2 == 0)) and btype in ("apartments", "yes", "residential"):
            uc = fr_main["L"] * 0.5
            for fl in range(1, min(floors, 3)):
                _emit_balcony(sc, fr_main, uc, bh.plinth_top_y + fl * floor_h)
        # Boosted blocks: side/rear balconies + pitched-roof dormers
        if boost:
            fr_sec = bh.faces[str(second_edge)]
            bmod = 2 if boost == 2 else 3
            if floors >= 2 and fr_sec["L"] >= 5.6 and idx % bmod == 0 and btype in ("apartments", "yes", "residential", "detached", "semidetached_house", "house"):
                uc_s = fr_sec["L"] * (0.35 if idx % 4 == 0 else 0.65)
                _emit_balcony(sc, fr_sec, uc_s, bh.plinth_top_y + floor_h * (1 if floors > 2 else 0) + 0.05, width=1.9, depth=0.95)
            if roof == "gable" and len(fp) == 4 and edge_lens[0][1] >= 8.0 and idx % bmod == 0:
                _add_roof_dormers(sc, bh, idx, roof_mat)
        # Rooftop HVAC / chimney accents
        cx, cz = _poly_centroid(fp)
        roof_top = bh.eave_y + (0.16 if roof == "flat" else roof_add)
        if roof == "flat" and area_est > 120.0 and idx % 3 == 0:
            _add_world_box(sc, cx - 1.3, roof_top, cz - 1.0, cx + 1.3, roof_top + 1.3, cz + 1.0, "plaster_grey_de")
        elif roof in ("gable", "hip") and idx % 3 == 0:
            _add_world_box(sc, cx - 0.32, bh.eave_y + roof_add * 0.18, cz - 0.32,
                           cx + 0.32, bh.eave_y + roof_add + 0.65, cz + 0.32, "brick_red_de")

    # DRK emergency red stripe on main face / rooftop antenna
    if "DRK" in name:
        fr = bh.faces[str(main_edge)]
        _add_face_quad(sc, fr, 0.3, fr["L"] - 0.3, bh.eave_y - 0.95, bh.eave_y - 0.42, 0.045, "RedSteelDE")
        cx, cz = _poly_centroid(fp)
        _add_world_cyl(sc, cx, cz, bh.eave_y + 0.16, bh.eave_y + 5.4, 0.055, "GalvSteelDE", segs=5, cap_top=True)

    return bh


# ---------------------------------------------------------------------------
# Hero landmarks
# ---------------------------------------------------------------------------

def _build_hero_church(sc: MapScene, bld: dict):
    """Rum.-Orthodoxe Kirche Kassel: sandstone nave, arched windows, apse, bell tower, copper onion cupola."""
    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    fp = _safe_fp(sc, [(float(p[0]), float(p[1])) for p in corners_raw], buf=0.44, min_area=80.0, max_pts=4)
    if fp is None:
        fp = _safe_fp(sc, [(float(p[0]), float(p[1])) for p in corners_raw], buf=0.24, min_area=80.0, max_pts=4)
    if fp is None or len(fp) != 4:
        return _build_building_v2(sc, bld, 0, "church")
    h_total = 10.65
    p_h = 0.72
    roof_h_est = min(3.6, max(1.6, min(_dist_e(fp, 0), _dist_e(fp, 1)) * 0.32))
    floors = 2
    floor_h = max(2.9, (h_total - p_h - roof_h_est) / floors)
    bh = sc.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
        roof="gable", roof_mat="roof_slate_de", wall_mat="stone_wall_de",
        plinth_h=p_h, mask=False, collider=True, name="ks064_orthodox_church",
    )
    bh.flush_faces()
    cx, cz = _poly_centroid(fp)
    eave_y = bh.eave_y
    ridge_y = eave_y + bh.roof_h
    # Arched windows on all 4 faces
    edge_lens = sorted([(i, bh.faces[str(i)]["L"]) for i in range(4)], key=lambda t: -t[1])
    for rank, (ei, L) in enumerate(edge_lens):
        fr = bh.faces[str(ei)]
        if rank < 2:
            # Long sides: 3 tall arched windows
            nb = 3
            ww = 1.35
            for b in range(nb):
                uc = fr["L"] * (b + 0.5) / nb
                _emit_arched_window(sc, fr, uc, bh.plinth_top_y + 0.75, ww, 2.65, 0.78)
        else:
            # Gable ends: 1 tall arched window + round oculus
            uc = fr["L"] * 0.5
            if fr["L"] >= 8.0:
                _emit_arched_window(sc, fr, uc, bh.plinth_top_y + 0.85, 1.5, 2.55, 0.85)
    # Main entrance portal: crisp blue/gold painted Iconostasis portal on South face (+ East stone portal)
    fr_s = bh.faces.get("S")
    if fr_s is None:
        fr_s = max([bh.faces[str(k)] for k in range(4)], key=lambda f: f["nz"])
    if fr_s is not None and fr_s["L"] >= 8.0:
        uc = fr_s["L"] * 0.5
        yp = bh.plinth_top_y
        pw, ph = 2.15, 3.15
        # Proud royal-blue painted iconostasis portal surround (OrthodoxBlueDE)
        _add_face_quad(sc, fr_s, uc - pw * 0.5, uc + pw * 0.5, yp, yp + ph, 0.14, "OrthodoxBlueDE")
        # Inner gold arched frame
        _add_face_quad(sc, fr_s, uc - pw * 0.5 + 0.16, uc + pw * 0.5 - 0.16, yp + 0.16, yp + ph - 0.22, 0.17, "OrthodoxGoldDE")
        # Recessed dark iconostasis double doors + glass transom
        _add_face_quad(sc, fr_s, uc - pw * 0.5 + 0.28, uc + pw * 0.5 - 0.28, yp + 0.16, yp + 2.45, 0.19, "plinth_dark_de")
        _add_face_quad(sc, fr_s, uc - 0.045, uc + 0.045, yp + 0.20, yp + 2.45, 0.215, "OrthodoxGoldDE")
        # Gold-painted icon panels on both door leaves & flanking jambs (IconOchreDE + Gold medallions)
        for du in (uc - 0.52, uc + 0.52):
            _add_face_quad(sc, fr_s, du - 0.30, du + 0.30, yp + 0.58, yp + 1.95, 0.215, "IconOchreDE")
            _add_face_quad(sc, fr_s, du - 0.15, du + 0.15, yp + 1.95, yp + 2.25, 0.218, "OrthodoxBlueDE")
        # Painted icon panel in gable/entablature above portal (triangular/staged blue/gold crest)
        _add_face_quad(sc, fr_s, uc - 0.85, uc + 0.85, yp + 2.55, yp + 3.45, 0.16, "OrthodoxBlueDE")
        _add_face_quad(sc, fr_s, uc - 0.58, uc + 0.58, yp + 2.74, yp + 3.26, 0.185, "IconOchreDE")
        _add_face_quad(sc, fr_s, uc - 0.24, uc + 0.24, yp + 2.86, yp + 3.16, 0.21, "OrthodoxGoldDE")
        # Projecting stone + blue/gold portal canopy hood with gilded finial cross
        _add_face_box(sc, fr_s, uc - 1.38, uc + 1.38, yp + 3.55, yp + 3.98, 0.0, 0.55, "stone_wall_de")
        _add_face_quad(sc, fr_s, uc - 1.30, uc + 1.30, yp + 3.98, yp + 4.14, 0.52, "OrthodoxBlueDE")
        _add_face_quad(sc, fr_s, uc - 1.22, uc + 1.22, yp + 3.58, yp + 3.96, 0.56, "OrthodoxGoldDE")
        # Small gilded Orthodox cross above portal hood
        cross_pt = _face_pt(fr_s, uc, yp + 4.55, 0.42)
        _add_world_box(sc, cross_pt[0] - 0.035, yp + 4.12, cross_pt[2] - 0.035,
                       cross_pt[0] + 0.035, yp + 5.10, cross_pt[2] + 0.035, "OrthodoxGoldDE")
        _add_world_box(sc, cross_pt[0] - 0.28, yp + 4.82, cross_pt[2] - 0.03,
                       cross_pt[0] + 0.28, yp + 4.90, cross_pt[2] + 0.03, "OrthodoxGoldDE")
        _add_world_box(sc, cross_pt[0] - 0.17, yp + 4.54, cross_pt[2] - 0.03,
                       cross_pt[0] + 0.17, yp + 4.60, cross_pt[2] + 0.03, "OrthodoxGoldDE")
        # Stone portico canopy
        _add_face_quad(sc, fr_s, uc - 1.25, uc + 1.25, yp + 2.95, yp + 3.35, 0.42, "stone_wall_de")
    # East side stone arched portal with blue/gold trim
    for ei, L in edge_lens[:2]:
        fr = bh.faces[str(ei)]
        if fr["nx"] > 0.35 and fr["L"] >= 10.0:
            uc = fr["L"] * 0.5
            yp = bh.plinth_top_y
            _add_face_quad(sc, fr, uc - 1.0, uc + 1.0, yp, yp + 3.05, 0.12, "stone_wall_de")
            _add_face_quad(sc, fr, uc - 0.82, uc + 0.82, yp + 0.05, yp + 2.90, 0.15, "OrthodoxBlueDE")
            _emit_simple_door(sc, fr, uc, yp, w=1.45, h=2.55, frame_mat="OrthodoxGoldDE", door_mat="plinth_dark_de")
            _add_face_quad(sc, fr, uc - 1.25, uc + 1.25, yp + 2.95, yp + 3.35, 0.42, "stone_wall_de")
            break
    # Corner bell tower rising through NE corner of nave (structurally grounded inside nave)
    fr_long = bh.faces[str(edge_lens[0][0])]
    ux, uz = fr_long["ux"], fr_long["uz"]
    best_c = min(fp, key=lambda p: (p[1] - p[0] * 0.25))
    dvec_x, dvec_z = cx - best_c[0], cz - best_c[1]
    dv_l = math.hypot(dvec_x, dvec_z) or 1.0
    t_cx = best_c[0] + (dvec_x / dv_l) * 2.9
    t_cz = best_c[1] + (dvec_z / dv_l) * 2.9
    yaw = math.atan2(uz, ux)
    t_w = 3.0
    # Tower shaft from gmin-0.5 to eave+2.0 (grounded into nave)
    gmin = bh.ground_y_min
    t_top = eave_y + 2.2
    # Main shaft walls (4-sided shaft using oriented box)
    _add_oriented_box(sc, t_cx, 0.5 * (gmin - 1.2 + t_top), t_cz, yaw, t_w, t_top - (gmin - 1.2), t_w, "stone_wall_de")
    # Belfry upper stage (white/cream plaster)
    bf_h = 2.7
    _add_oriented_box(sc, t_cx, t_top + bf_h * 0.5, t_cz, yaw, t_w + 0.25, bf_h, t_w + 0.25, "plaster_cream_de")
    # Dark louvered belfry openings on 4 sides
    for ang in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        ca, sa = math.cos(yaw + ang), math.sin(yaw + ang)
        nx_o, nz_o = -sa, ca
        # check outward
        # face center at t_cx + nx*(t_w/2+0.14), t_cz + nz*(t_w/2+0.14)
        fc_x = t_cx + nx_o * (t_w * 0.5 + 0.135)
        fc_z = t_cz + nz_o * (t_w * 0.5 + 0.135)
        tx_o, tz_o = ca, sa
        hw_o = 0.52
        y0b, y1b = t_top + 0.55, t_top + bf_h - 0.35
        p = [(fc_x - tx_o * hw_o, y0b, fc_z - tz_o * hw_o), (fc_x + tx_o * hw_o, y0b, fc_z + tz_o * hw_o),
             (fc_x + tx_o * hw_o, y1b, fc_z + tz_o * hw_o), (fc_x - tx_o * hw_o, y1b, fc_z - tz_o * hw_o)]
        _add_world_quad(sc, p, "THA7WindowAtlasDE", expect_n=(nx_o, 0.0, nz_o), uv_scale=1.0)
    # Tower cornice + octagonal slate spire with copper/gold collar ribs & gilded cross
    corn_y = t_top + bf_h
    _add_oriented_box(sc, t_cx, corn_y + 0.15, t_cz, yaw, t_w + 0.75, 0.30, t_w + 0.75, "plinth_dark_de")
    _add_world_cyl(sc, t_cx, t_cz, corn_y + 0.25, corn_y + 1.15, 1.78, "CopperPatinaDE", segs=8, cap_top=True)
    _add_world_cyl(sc, t_cx, t_cz, corn_y + 1.15, corn_y + 3.30, 1.45, "roof_slate_de", segs=8, cap_top=True)
    # small corner copper finial pinnacles
    for k in range(4):
        ang_p = yaw + k * math.pi * 0.5
        px_p = t_cx + math.cos(ang_p) * 1.45
        pz_p = t_cz + math.sin(ang_p) * 1.45
        _add_world_cyl(sc, px_p, pz_p, corn_y + 0.25, corn_y + 1.15, 0.22, "CopperPatinaDE", segs=6, cap_top=True)
    _add_world_cyl(sc, t_cx, t_cz, corn_y + 3.30, corn_y + 4.0, 0.28, "GoldFinialDE", segs=6, cap_top=True)
    _add_world_cyl(sc, t_cx, t_cz, corn_y + 4.0, corn_y + 4.25, 0.42, "GoldFinialDE", segs=6, cap_top=True)
    # Orthodox cross on bell tower (3-bar prostration cross)
    _add_world_box(sc, t_cx - 0.05, corn_y + 4.25, t_cz - 0.05, t_cx + 0.05, corn_y + 5.65, t_cz + 0.05, "GoldFinialDE")
    _add_world_box(sc, t_cx - 0.44, corn_y + 5.22, t_cz - 0.04, t_cx + 0.44, corn_y + 5.34, t_cz + 0.04, "GoldFinialDE")
    _add_world_box(sc, t_cx - 0.26, corn_y + 4.78, t_cz - 0.04, t_cx + 0.26, corn_y + 4.88, t_cz + 0.04, "GoldFinialDE")
    _add_world_box(sc, t_cx - 0.18, corn_y + 4.42, t_cz - 0.04, t_cx + 0.02, corn_y + 4.50, t_cz + 0.04, "GoldFinialDE")

    # Main roof cupola (copper onion dome) at ridge center with ribbed collar & gilded band
    _add_world_cyl(sc, cx, cz, ridge_y - 1.5, ridge_y + 0.35, 1.45, "roof_slate_de", segs=8, cap_top=True)
    _add_world_cyl(sc, cx, cz, ridge_y + 0.35, ridge_y + 0.85, 1.15, "plaster_cream_de", segs=8, cap_top=True)
    _add_world_cyl(sc, cx, cz, ridge_y + 0.78, ridge_y + 0.94, 1.22, "OrthodoxGoldDE", segs=8, cap_top=True)
    # Onion profile stack (CopperPatinaDE) with gold collar ring
    onion = [
        (0.85, 1.45, 1.42),
        (1.45, 1.54, 1.50),
        (1.54, 1.94, 1.60),
        (1.94, 2.48, 1.28),
        (2.48, 3.05, 0.72),
        (3.05, 3.65, 0.20),
    ]
    for oi_o, (z0o, z1o, ro) in enumerate(onion):
        omat = "OrthodoxGoldDE" if oi_o == 1 else "CopperPatinaDE"
        _add_world_cyl(sc, cx, cz, ridge_y + z0o, ridge_y + z1o, ro, omat, segs=8, cap_top=True)
    # 4 miniature copper corner turrets hugging the cupola drum
    for k in range(4):
        ang_t = k * math.pi * 0.5 + math.pi * 0.25
        tx_t = cx + math.cos(ang_t) * 1.38
        tz_t = cz + math.sin(ang_t) * 1.38
        _add_world_cyl(sc, tx_t, tz_t, ridge_y - 0.75, ridge_y + 0.95, 0.26, "roof_slate_de", segs=6, cap_top=True)
        _add_world_cyl(sc, tx_t, tz_t, ridge_y + 0.95, ridge_y + 1.45, 0.24, "CopperPatinaDE", segs=6, cap_top=True)
        _add_world_cyl(sc, tx_t, tz_t, ridge_y + 1.45, ridge_y + 1.95, 0.12, "CopperPatinaDE", segs=6, cap_top=True)
        _add_world_box(sc, tx_t - 0.03, ridge_y + 1.90, tz_t - 0.03, tx_t + 0.03, ridge_y + 2.40, tz_t + 0.03, "OrthodoxGoldDE")
        _add_world_box(sc, tx_t - 0.15, ridge_y + 2.18, tz_t - 0.025, tx_t + 0.15, ridge_y + 2.23, tz_t + 0.025, "OrthodoxGoldDE")
    # Gold sphere & orthodox cross on main cupola
    _add_world_cyl(sc, cx, cz, ridge_y + 3.65, ridge_y + 3.95, 0.32, "GoldFinialDE", segs=6, cap_top=True)
    _add_world_box(sc, cx - 0.055, ridge_y + 3.95, cz - 0.055, cx + 0.055, ridge_y + 5.65, cz + 0.055, "GoldFinialDE")
    _add_world_box(sc, cx - 0.48, ridge_y + 5.18, cz - 0.045, cx + 0.48, ridge_y + 5.32, cz + 0.045, "GoldFinialDE")
    _add_world_box(sc, cx - 0.28, ridge_y + 4.68, cz - 0.045, cx + 0.28, ridge_y + 4.80, cz + 0.045, "GoldFinialDE")
    _add_world_box(sc, cx - 0.20, ridge_y + 4.30, cz - 0.045, cx + 0.02, ridge_y + 4.38, cz + 0.045, "GoldFinialDE")

    # Apse on north/west short end (pick clear candidate)
    apse_centers = [(3568.5, -6975.2, 2.6), (3555.8, -6988.5, 2.4), (3581.0, -6988.5, 2.3)]
    for ax, az, ar in apse_centers:
        ok = True
        for r_q in (0.4, ar * 0.65, ar):
            for k in range(8):
                ang = k * math.pi / 4.0
                if sc.is_asphalt(ax + math.cos(ang) * r_q, az + math.sin(ang) * r_q):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        g_ap = tm.footprint_min_ground_y(sc.fsb, ax, az, footprint_r=ar * 0.6)
        _add_world_cyl(sc, ax, az, g_ap - 0.8, bh.eave_y - 0.5, ar * 0.82, "stone_wall_de", segs=7, cap_top=False)
        _add_world_cyl(sc, ax, az, bh.eave_y - 0.5, bh.eave_y + 1.45, ar * 0.60, "roof_slate_de", segs=7, cap_top=True)
        # apse narrow arched windows (simplified tall glass strips)
        for k in range(3):
            ang = 2.0 * math.pi * k / 3.0 - 0.5
            wx_a = ax + math.cos(ang) * (ar * 0.80)
            wz_a = az + math.sin(ang) * (ar * 0.80)
            tx_a, tz_a = -math.sin(ang), math.cos(ang)
            nx_a, nz_a = math.cos(ang), math.sin(ang)
            wq = 0.36
            yw0 = bh.plinth_top_y + 1.2
            yw1 = bh.eave_y - 1.0
            _add_world_quad(sc, [
                (wx_a - tx_a * wq, yw0, wz_a - tz_a * wq),
                (wx_a + tx_a * wq, yw0, wz_a + tz_a * wq),
                (wx_a + tx_a * wq, yw1, wz_a + tz_a * wq),
                (wx_a - tx_a * wq, yw1, wz_a - tz_a * wq),
            ], "THA7WindowAtlasDE", expect_n=(nx_a, 0.0, nz_a))
        break
    print(f"[KS-064] Orthodox church built at ({cx:.1f},{cz:.1f}) eave={eave_y:.1f} ridge={ridge_y:.1f}")
    return bh


def _dist_e(fp, i):
    p0 = fp[i]
    p1 = fp[(i + 1) % len(fp)]
    return math.hypot(p1[0] - p0[0], p1[1] - p0[1])


def _add_gable_roof(sc: MapScene, fp, eave_y: float, ridge_h: float, ridge_along_x: bool, wall_mat: str, roof_mat: str, overhang=0.28, gable_mat="plaster_cream_de"):
    """Emit a clean gable roof over a 4-point CCW rectangle footprint."""
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    ye = eave_y - 0.06
    yr = eave_y + ridge_h
    if ridge_along_x:
        xm0, xm1 = x0 - overhang, x1 + overhang
        zm = 0.5 * (z0 + z1)
        nw = [(xm0, ye, z0 - overhang), (xm1, ye, z0 - overhang), (xm1, yr, zm), (xm0, yr, zm)]
        swp = [(xm1, ye, z1 + overhang), (xm0, ye, z1 + overhang), (xm0, yr, zm), (xm1, yr, zm)]
        _add_world_quad(sc, nw, roof_mat, force_up=True, uv_scale=2.0)
        _add_world_quad(sc, swp, roof_mat, force_up=True, uv_scale=2.0)
        # gable triangles
        _add_world_tri(sc, [(x0, ye, z0), (x0, ye, z1), (x0, yr, zm)], gable_mat, expect_n=(-1.0, 0.0, 0.0))
        _add_world_tri(sc, [(x1, ye, z1), (x1, ye, z0), (x1, yr, zm)], gable_mat, expect_n=(1.0, 0.0, 0.0))
    else:
        zm0, zm1 = z0 - overhang, z1 + overhang
        xm = 0.5 * (x0 + x1)
        ww = [(x0 - overhang, ye, zm0), (x0 - overhang, ye, zm1), (xm, yr, zm1), (xm, yr, zm0)]
        ee = [(x1 + overhang, ye, zm1), (x1 + overhang, ye, zm0), (xm, yr, zm0), (xm, yr, zm1)]
        _add_world_quad(sc, ww, roof_mat, force_up=True, uv_scale=2.0)
        _add_world_quad(sc, ee, roof_mat, force_up=True, uv_scale=2.0)
        _add_world_tri(sc, [(x0, ye, z1), (x1, ye, z1), (xm, yr, z1)], gable_mat, expect_n=(0.0, 0.0, 1.0))
        _add_world_tri(sc, [(x1, ye, z0), (x0, ye, z0), (xm, yr, z0)], gable_mat, expect_n=(0.0, 0.0, -1.0))


def _build_hero_aschrott(sc: MapScene):
    """Aschrott Altersheim: verified-built stepped 9-wing senior home complex with courtyard, gabled/hip roofs, dormers & portico."""
    # (name, x0, x1, z0, z1, wall_mat, roof, roof_mat, ridge_along_x)
    wings = [
        ("north_main",   3606.6, 3658.4, -7117.9, -7102.1, "plaster_cream_de", "gable", "roof_clay_de", True),
        ("north_ne",     3658.5, 3666.1, -7101.8, -7090.9, "plaster_warm_de",  "hip",   "roof_clay_de", True),
        ("north_e_strip", 3666.2, 3669.7, -7115.8, -7101.8, "plaster_cream_de", "flat", "concrete_conc", True),
        ("east_wing",    3658.5, 3668.1, -7153.7, -7118.0, "plaster_cream_de", "gable", "roof_clay_de", False),
        ("east_tip",     3668.1, 3669.9, -7153.9, -7115.8, "plaster_warm_de",  "flat",  "concrete_conc", False),
        ("south_main",   3605.7, 3669.1, -7161.4, -7153.6, "plaster_cream_de", "gable", "roof_clay_de", True),
        ("north_stub_w", 3605.6, 3606.4, -7112.2, -7102.1, "plaster_cream_de", "flat",  "concrete_conc", True),
        ("sw_terrace",   3610.0, 3621.9, -7164.0, -7161.5, "plaster_warm_de",  "flat",  "concrete_conc", True),
        ("sw_wing",      3621.9, 3628.5, -7190.2, -7169.2, "plaster_cream_de", "hip",   "roof_slate_de", True),
        ("se_court",     3637.1, 3653.6, -7178.5, -7169.2, "plaster_cream_de", "gable", "roof_clay_de", True),
        ("se_stub",      3662.0, 3669.1, -7164.2, -7161.5, "plaster_warm_de",  "flat",  "concrete_conc", True),
    ]
    built = 0
    h_total = 10.65
    for wi, (wname, x0, x1, z0, z1, wmat, roof, rmat, rx) in enumerate(wings):
        fp = _rect_ccw(x0, x1, z0, z1)
        if not _check_fp_clear(sc, fp, buf=0.36 if roof == "flat" else 0.30, min_area=4.0):
            fp2 = _safe_fp(sc, fp, buf=0.24, min_area=4.0, max_pts=6)
            if fp2 is None:
                print(f"[KS-064] Aschrott wing {wname} skipped (clearance)")
                continue
            fp = fp2
            roof = "flat" if len(fp) != 4 else roof
            if len(fp) != 4:
                rmat = "concrete_conc"
        p_h = 0.75
        e0 = abs(x1 - x0)
        e1 = abs(z1 - z0)
        short_s = min(e0, e1)
        if roof == "flat":
            roof_h_est = 0.55
            floors = 3
            floor_h = max(2.75, min(3.25, (h_total - p_h - roof_h_est) / floors))
        else:
            roof_h_est = min(3.4, max(1.5, short_s * 0.28))
            floors = 3
            floor_h = max(2.80, min(3.25, (h_total - p_h - roof_h_est) / floors))
        bh = sc.add_building(
            footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
            roof=roof if len(fp) == 4 else "flat",
            roof_mat=rmat, wall_mat=wmat,
            plinth_h=p_h, mask=False, collider=True, name=f"ks064_aschrott_{wname}",
        )
        if bh is None:
            continue
        if wname == "south_main":
            # Entrance portico + sign on the south face facing the courtyard/street
            fr_s = None
            for fk in ("S", "0", "1", "2", "3"):
                if fk in bh.faces:
                    cand = bh.faces[fk]
                    if cand["nz"] > 0.5:
                        fr_s = cand
                        break
            if fr_s is None:
                fr_s = max([bh.faces[str(k)] for k in range(bh.n_edges)], key=lambda f: f["nz"])
            if _face_clear_out(sc, fr_s, 0.3, fr_s["L"] - 0.3, d_max=1.75, step_u=1.0):
                uc = fr_s["L"] * 0.5
                sign_key = sc.mat_bank.make_shop_sign_tex("ASCHROTT ALTERSHEIM", bg_rgb=(30, 52, 44), fg_rgb=(240, 238, 228))
                _add_face_quad(sc, fr_s, uc - 2.8, uc + 2.8, bh.plinth_top_y + 2.55, bh.plinth_top_y + 3.25, 1.25, sign_key, uv_rect=(0, 0, 1, 1))
                _add_world_quad(sc, [
                    _face_pt(fr_s, uc - 3.2, bh.plinth_top_y + 3.36, 0.05),
                    _face_pt(fr_s, uc - 3.2, bh.plinth_top_y + 3.36, 1.75),
                    _face_pt(fr_s, uc + 3.2, bh.plinth_top_y + 3.36, 1.75),
                    _face_pt(fr_s, uc + 3.2, bh.plinth_top_y + 3.36, 0.05),
                ], "concrete_conc", force_up=True)
                for su in (uc - 2.85, uc + 2.85):
                    px, py, pz = _face_pt(fr_s, su, bh.plinth_top_y, 1.55)
                    _add_world_cyl(sc, px, pz, bh.ground_y_min - 0.5, py + 0.1, 0.11, "ConcreteLightDE", segs=6)
                _emit_simple_door(sc, fr_s, uc, bh.plinth_top_y, w=1.9, h=2.45, frame_mat="DarkMetalFrameDE", door_mat="DarkMetalFrameDE")
        bh.flush_faces()
        _emit_windows_v2(sc, bh, 10 + wi, max_main_bays=5)
        cx, cz = _poly_centroid(fp)
        roof_top = bh.eave_y + (bh.roof_h if roof != "flat" else 0.16)
        # Dormers on pitched roofs (front and back slope)
        if roof in ("gable", "hip") and max(e0, e1) >= 14.0 and wname in ("north_main", "south_main", "east_wing", "sw_wing"):
            if roof == "gable" and len(fp) == 4:
                xs_f = [p[0] for p in fp]
                zs_f = [p[1] for p in fp]
                fx0, fx1, fz0, fz1 = min(xs_f), max(xs_f), min(zs_f), max(zs_f)
                fcx, fcz = 0.5 * (fx0 + fx1), 0.5 * (fz0 + fz1)
                r_half = 0.5 * ((fz1 - fz0) if rx else (fx1 - fx0)) if False else 0.5 * ((fz1 - fz0) if rx else (fx1 - fx0))
                for di, frac in enumerate((0.28, 0.72)):
                    u_len = (fx1 - fx0) if rx else (fz1 - fz0)
                    u_c = -(0.5 - frac) * u_len
                    for side in (-1.0, 1.0):
                        d_off = side * 0.5 * ((fz1 - fz0) if rx else (fx1 - fx0)) * 0.42
                        if rx:
                            dx_c, dz_c = fcx + u_c, fcz + d_off
                        else:
                            dx_c, dz_c = fcx + d_off, fcz + u_c
                        base_dy = bh.eave_y + roof_h_est * (0.42 * 0.5)
                        h_d = 1.15
                        w_d = 1.75
                        dep_d = 2.0
                        yaw_d = 0.0 if rx else math.pi * 0.5
                        # box dormer body (small white box + dark front + mini roof ridge)
                        _add_oriented_box(sc, dx_c, base_dy + h_d * 0.5, dz_c, yaw_d, w_d, h_d, dep_d, "plaster_cream_de")
                        # front dark window on outer side
                        if rx:
                            fz_o = dz_c + side * (dep_d * 0.5 + 0.012)
                            _add_world_quad(sc, [(dx_c - 0.55, base_dy + 0.22, fz_o), (dx_c + 0.55, base_dy + 0.22, fz_o),
                                                 (dx_c + 0.55, base_dy + 0.95, fz_o), (dx_c - 0.55, base_dy + 0.95, fz_o)],
                                            "THA7WindowAtlasDE", expect_n=(0.0, 0.0, side), uv_scale=1.0)
                            for sgn_r in (-1.0, 1.0):
                                z_a = dz_c + sgn_r * (dep_d * 0.5 + 0.12)
                                _add_world_tri(sc, [(dx_c - w_d * 0.5 - 0.12, base_dy + h_d - 0.05, z_a),
                                                    (dx_c + w_d * 0.5 + 0.12, base_dy + h_d - 0.05, z_a),
                                                    (dx_c, base_dy + h_d + 0.58, dz_c)],
                                               "roof_slate_de", expect_n=(0.0, 1.0, sgn_r * 0.5))
                        else:
                            fx_o = dx_c + side * (dep_d * 0.5 + 0.012)
                            _add_world_quad(sc, [(fx_o, base_dy + 0.22, dz_c - 0.55), (fx_o, base_dy + 0.22, dz_c + 0.55),
                                                 (fx_o, base_dy + 0.95, dz_c + 0.55), (fx_o, base_dy + 0.95, dz_c - 0.55)],
                                            "THA7WindowAtlasDE", expect_n=(side, 0.0, 0.0), uv_scale=1.0)
                            for sgn_r in (-1.0, 1.0):
                                x_a = dx_c + sgn_r * (dep_d * 0.5 + 0.12)
                                _add_world_tri(sc, [(x_a, base_dy + h_d - 0.05, dz_c - w_d * 0.5 - 0.12),
                                                    (x_a, base_dy + h_d - 0.05, dz_c + w_d * 0.5 + 0.12),
                                                    (dx_c, base_dy + h_d + 0.58, dz_c)],
                                               "roof_slate_de", expect_n=(sgn_r * 0.5, 1.0, 0.0))
        # Chimneys
        if wname in ("north_main", "east_wing", "south_main", "sw_wing", "se_court"):
            _add_world_box(sc, cx - 0.45, bh.eave_y + roof_h_est * 0.15, cz - 0.45,
                           cx + 0.45, roof_top + 0.85, cz + 0.45, "brick_red_de")
            if max(e0, e1) >= 20.0:
                _add_world_box(sc, cx + 4.0 - 0.4, bh.eave_y + roof_h_est * 0.15, cz - 0.4,
                               cx + 4.0 + 0.4, roof_top + 0.75, cz + 0.4, "brick_red_de")
        built += 1
    # Courtyard paving (concrete_block_de pad) inside the central courtyard, safely clearied
    try:
        court = [(3610.0, -7150.0), (3655.0, -7150.0), (3655.0, -7120.0), (3610.0, -7120.0)]
        ys = [float(sc.fsb.surface_y(px, pz, mode="max_ground")) for px, pz in court]
        y_c = max(ys) + 0.06
        _add_world_quad(sc, [(p[0], y_c, p[1]) for p in court], "concrete_block_de", force_up=True, uv_scale=1.5)
    except Exception:
        pass
    print(f"[KS-064] Aschrott Altersheim built {built} wings")
    return built


def _build_glasshouse(sc: MapScene, cx: float, cz: float, yaw: float, L: float, W: float, wall_h: float = 2.5, roof_h: float = 1.25):
    """Detailed multi-bay glasshouse with green metal frame, glazed walls & pitched glass roof."""
    ca, sa = math.cos(yaw), math.sin(yaw)

    def wpt(u, v, y):
        return (cx + u * ca - v * sa, y, cz + u * sa + v * ca)

    # ground sample
    gs = []
    for u in (-L * 0.5, 0.0, L * 0.5):
        for v in (-W * 0.5, 0.0, W * 0.5):
            px, py, pz = wpt(u, v, 0.0)
            gs.append(float(sc.ground_y(px, pz)))
    gmax, gmin = max(gs), min(gs)
    floor_y = gmax + 0.06
    knee_top = floor_y + 0.55
    eave_y = knee_top + wall_h
    ridge_y = eave_y + roof_h
    mat_frame = "GlassHouseGreenFrameDE"
    mat_glass = "THA7WindowAtlasDE"
    # 1) Concrete/plinth knee walls (4 sides)
    for side in (-1.0, 1.0):
        _add_world_quad(sc, [wpt(-L * 0.5, side * W * 0.5, gmin - 0.6), wpt(L * 0.5, side * W * 0.5, gmin - 0.6),
                             wpt(L * 0.5, side * W * 0.5, knee_top), wpt(-L * 0.5, side * W * 0.5, knee_top)],
                        "brick_sand_de", expect_n=(-side * sa, 0.0, side * ca))
        _add_world_quad(sc, [wpt(-L * 0.5, side * W * 0.5, knee_top + 0.001), wpt(L * 0.5, side * W * 0.5, knee_top + 0.001),
                             wpt(L * 0.5, side * W * 0.5, knee_top + 0.001), wpt(-L * 0.5, side * W * 0.5, knee_top + 0.001)],
                        "concrete_conc", force_up=True)
    for side in (-1.0, 1.0):
        _add_world_quad(sc, [wpt(side * L * 0.5, -W * 0.5, gmin - 0.6), wpt(side * L * 0.5, W * 0.5, gmin - 0.6),
                             wpt(side * L * 0.5, W * 0.5, knee_top), wpt(side * L * 0.5, -W * 0.5, knee_top)],
                        "brick_sand_de", expect_n=(side * ca, 0.0, side * sa))
    # 2) Glazed side walls (above knee wall)
    for side in (-1.0, 1.0):
        nx_o, nz_o = -side * sa, side * ca
        # glass plane
        _add_world_quad(sc, [wpt(-L * 0.5, side * W * 0.5, knee_top), wpt(L * 0.5, side * W * 0.5, knee_top),
                             wpt(L * 0.5, side * W * 0.5, eave_y), wpt(-L * 0.5, side * W * 0.5, eave_y)],
                        mat_glass, expect_n=(nx_o, 0.0, nz_o), uv_scale=2.2)
        # posts every ~2.5m
        nb = max(2, int(round(L / 2.5)))
        for k in range(nb + 1):
            u = -L * 0.5 + L * k / nb
            _add_world_beam(sc, wpt(u, side * W * 0.5, gmin - 0.4), wpt(u, side * W * 0.5, eave_y), 0.045, mat_frame, segs=4)
        # top eave beam & mid transom
        _add_world_beam(sc, wpt(-L * 0.5, side * W * 0.5, eave_y), wpt(L * 0.5, side * W * 0.5, eave_y), 0.05, mat_frame, segs=4)
        _add_world_beam(sc, wpt(-L * 0.5, side * W * 0.5, knee_top + (wall_h * 0.52)), wpt(L * 0.5, side * W * 0.5, knee_top + (wall_h * 0.52)), 0.035, mat_frame, segs=4)
    # 3) Gable end walls (triangular gable glass + knee wall)
    for side in (-1.0, 1.0):
        nx_o, nz_o = side * ca, side * sa
        # knee wall
        _add_world_quad(sc, [wpt(side * L * 0.5, -W * 0.5, gmin - 0.6), wpt(side * L * 0.5, W * 0.5, gmin - 0.6),
                             wpt(side * L * 0.5, W * 0.5, knee_top), wpt(side * L * 0.5, -W * 0.5, knee_top)],
                        "brick_sand_de", expect_n=(nx_o, 0.0, nz_o))
        # gable triangle glass (fan from ridge to corners) - two quads split at mid height
        _add_world_quad(sc, [wpt(side * L * 0.5, -W * 0.5, knee_top), wpt(side * L * 0.5, W * 0.5, knee_top),
                             wpt(side * L * 0.5, W * 0.28, eave_y), wpt(side * L * 0.5, -W * 0.28, eave_y)],
                        mat_glass, expect_n=(nx_o, 0.0, nz_o), uv_scale=2.2)
        _add_world_quad(sc, [wpt(side * L * 0.5, -W * 0.28, eave_y), wpt(side * L * 0.5, 0.0, ridge_y),
                             wpt(side * L * 0.5, 0.0, ridge_y), wpt(side * L * 0.5, W * 0.28, eave_y)],
                        mat_glass, expect_n=(nx_o, 0.0, nz_o))
        # corner/end posts + ridge finial
        for sv in (-W * 0.5, W * 0.5):
            _add_world_beam(sc, wpt(side * L * 0.5, sv, gmin - 0.4), wpt(side * L * 0.5, sv, eave_y), 0.045, mat_frame, segs=4)
        _add_world_beam(sc, wpt(side * L * 0.5, 0.0, eave_y), wpt(side * L * 0.5, 0.0, ridge_y + 0.15), 0.045, mat_frame, segs=4)
    # 4) Pitched glass roof slopes + ridge beam + purlins
    for side in (-1.0, 1.0):
        nx_o, nz_o = -side * sa, side * ca
        # slope outward normal has upward + side component
        _add_world_quad(sc, [wpt(-L * 0.5, side * W * 0.5, eave_y), wpt(L * 0.5, side * W * 0.5, eave_y),
                             wpt(L * 0.5, 0.0, ridge_y), wpt(-L * 0.5, 0.0, ridge_y)],
                        mat_glass, expect_n=(nx_o * 0.65, 0.75, nz_o * 0.65), uv_scale=2.2)
    _add_world_beam(sc, wpt(-L * 0.5 - 0.1, 0.0, ridge_y + 0.05), wpt(L * 0.5 + 0.1, 0.0, ridge_y + 0.05), 0.055, mat_frame, segs=4)
    # roof rafters along length
    nb_r = max(2, int(round(L / 2.5)))
    for k in range(nb_r + 1):
        u = -L * 0.5 + L * k / nb_r
        _add_world_beam(sc, wpt(u, 0.0, ridge_y), wpt(u, -W * 0.5, eave_y), 0.032, mat_frame, segs=3)
        _add_world_beam(sc, wpt(u, 0.0, ridge_y), wpt(u, W * 0.5, eave_y), 0.032, mat_frame, segs=3)
    # registration collision box
    try:
        sc.register_collision_box(
            f"{sc.name}_gh_{len(sc.collision_boxes) + 1:02d}", "structure",
            cx, cz, L, W, math.degrees(yaw), gmin, ridge_y - gmin,
        )
    except Exception:
        pass


def _build_hero_uffelmann(sc: MapScene, bld: dict):
    """Gaertnerei Uffelmann: U-shaped main hall + glazed roof lights + 2 glasshouse ranges."""
    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    pts = [(float(p[0]), float(p[1])) for p in corners_raw]
    # outer oriented rect frame
    c0 = pts[0]
    p1 = pts[1]
    L = math.hypot(p1[0] - c0[0], p1[1] - c0[1])
    ux, uz = (p1[0] - c0[0]) / L, (p1[1] - c0[1]) / L
    # inward normal to rect center
    cx, cz = _poly_centroid(pts)
    nx, nz = -uz, ux
    if (cx - (c0[0] + ux * L * 0.5)) * nx + (cz - (c0[1] + uz * L * 0.5)) * nz < 0.0:
        nx, nz = -nx, -nz
    W = metrics["width"]

    def rect_in_frame(u0, u1, r0, r1):
        # u along length from c0, r distance inward from long edge c0->p1
        return [
            (c0[0] + ux * u0 + nx * r0, c0[1] + uz * u0 + nz * r0),
            (c0[0] + ux * u1 + nx * r0, c0[1] + uz * u1 + nz * r0),
            (c0[0] + ux * u1 + nx * r1, c0[1] + uz * u1 + nz * r1),
            (c0[0] + ux * u0 + nx * r1, c0[1] + uz * u0 + nz * r1),
        ]

    # South main hall (full length, 16.5m deep from south edge inward), plus west wing & east stub
    wing_defs = [
        ("south_hall", rect_in_frame(0.0, L, 0.0, 16.5), "plaster_warm_de", "roof_metal_de"),
        ("west_wing", rect_in_frame(0.0, 10.6, 16.4, W), "plaster_cream_de", "roof_metal_de"),
        ("east_wing", rect_in_frame(L - 7.0, L - 0.6, 16.4, W - 0.8), "plaster_warm_de", "roof_metal_de"),
        ("mid_bay", rect_in_frame(10.5, L - 6.4, 16.5, 21.0), "brick_sand_de", "roof_metal_de"),
    ]
    built = 0
    main_h = 7.6
    for wi, (wname, fp, wmat, rmat) in enumerate(wing_defs):
        fp_ccw = _ensure_ccw(fp)
        if not _check_fp_clear(sc, fp_ccw, buf=0.26, min_area=20.0):
            continue
        p_h = 0.65
        floor_h = 3.35
        floors = 2
        bh = sc.add_building(
            footprint_xz=fp_ccw, floors=floors, floor_h=floor_h,
            roof="flat", roof_mat=rmat, wall_mat=wmat,
            plinth_h=p_h, mask=False, collider=True, name=f"ks064_uffelmann_{wname}",
        )
        if bh is None:
            continue
        edge_lens = sorted([(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)], key=lambda t: -t[1])
        main_edge = edge_lens[0][0]
        fr_main = bh.faces[str(main_edge)]
        # Shopfront on south main hall facing parking lot / Hohnemannstr. (north face)
        if wname == "south_hall":
            # find face most facing north (-z) or with clear 1.05m
            for fk in ("N", "S", "E", "W", "0", "1", "2", "3"):
                if fk not in bh.faces:
                    continue
                fr = bh.faces[fk]
                if fr["L"] >= 14.0 and abs(fr["nz"] + 1.0) < 0.5 and _face_clear_out(sc, fr, 0.3, fr["L"] - 0.3, d_max=1.04, step_u=1.6):
                    bh.add_shopfront(fk, ground_h=3.45, sign_text="GAERTNEREI UFFELMANN",
                                     awning_color=(24, 92, 52), frame_mat="DarkMetalFrameDE", margin_ratio=0.06)
                    bh._has_shop_main = True
                    break
        bh.flush_faces()
        _emit_windows_v2(sc, bh, 60 + wi)
        # Glazed roof skylight ridges on south hall & wings
        ux_f, uz_f, nx_f, nz_f = fr_main["ux"], fr_main["uz"], fr_main["nx"], fr_main["nz"]
        p0x, p0z = fr_main["p0"]
        roof_y = bh.eave_y + 0.65
        # 3 long skylights parallel to long axis on south hall
        if wname == "south_hall":
            bcx, bcz = _poly_centroid(fp_ccw)
            yaw_b = math.atan2(fr_main["uz"], fr_main["ux"])
            for off_r in (-3.8, 0.0, 3.8):
                s_cx = bcx + nx_f * off_r
                s_cz = bcz + nz_f * off_r
                _add_oriented_box(sc, s_cx, roof_y + 0.16, s_cz, yaw_b, fr_main["L"] * 0.78, 0.34, 1.5, "WhiteFrameDE")
                _add_oriented_box(sc, s_cx, roof_y + 0.37, s_cz, yaw_b, fr_main["L"] * 0.74, 0.10, 1.2, "THA7WindowAtlasDE")
            # Loading bay door on west end
            for fk in ("W",):
                if fk in bh.faces:
                    fr = bh.faces[fk]
                    uc = fr["L"] * 0.5
                    if _face_clear_out(sc, fr, uc - 1.8, uc + 1.8, d_max=0.18, step_u=0.8):
                        _add_face_quad(sc, fr, uc - 1.6, uc + 1.6, bh.plinth_top_y, bh.plinth_top_y + 2.85, 0.06, "plinth_dark_de")
                        for k in range(1, 4):
                            yk = bh.plinth_top_y + k * 0.72
                            _add_face_quad(sc, fr, uc - 1.6, uc + 1.6, yk - 0.03, yk + 0.03, 0.075, "GalvSteelDE")
        built += 1

    # Loading bay / dock canopies on west, east & north flanks of the main hall
    for dnm, dcx, dcz, dyaw in (("west", 3721.5, -7836.0, 1.57), ("east", 3771.0, -7836.0, 1.57), ("north", 3746.0, -7816.0, 0.0)):
        ok_d = True
        ca_d, sa_d = math.cos(dyaw), math.sin(dyaw)
        for u in (-4.0, -2.0, 0.0, 2.0, 4.0):
            for v in (-1.3, 0.0, 1.3):
                px, pz = dcx + u * ca_d - v * sa_d, dcz + u * sa_d + v * ca_d
                if sc.is_asphalt(px, pz) or _pt_in_any_building(sc, px, pz, 0.15):
                    ok_d = False
                    break
            if not ok_d:
                break
        if not ok_d:
            continue
        gd = float(sc.fsb.surface_y(dcx, dcz, mode="max_ground"))
        # dock deck slab
        _add_oriented_box(sc, dcx, gd + 0.14, dcz, dyaw, 8.0, 0.28, 2.6, "concrete_conc")
        # steel canopy roof on 4 posts
        _add_oriented_box(sc, dcx, gd + 3.55, dcz, dyaw, 8.4, 0.16, 3.0, "roof_metal_de")
        for su in (-3.8, -1.3, 1.3, 3.8):
            for sv in (-1.15, 1.15):
                px, pz = dcx + su * ca_d - sv * sa_d, dcz + su * sa_d + sv * ca_d
                _add_world_cyl(sc, px, pz, gd - 0.4, gd + 3.50, 0.075, "GalvSteelDE", segs=6)
        try:
            sc.register_collision_box(
                f"{sc.name}_dock_{dnm}", "structure",
                dcx, dcz, 8.2, 2.8, math.degrees(dyaw), gd, 3.6,
            )
        except Exception:
            pass
    # Long glasshouses in the garden yard (verified clear sites inside northern Uffelmann block z >= -7870)
    gh_candidates = [
        (3782.0, -7812.0, -0.02),
        (3772.0, -7804.0, -0.02),
        (3752.0, -7810.0, 0.0),
        (3690.0, -7790.0, 0.0),
        (3776.0, -7808.0, -0.02),
        (3758.0, -7826.0, 0.0),
    ]
    gh_built = 0
    for gx, gz, gyaw in gh_candidates:
        if gh_built >= 3:
            break
        L_gh, W_gh = 14.5, 4.6
        # clearance check against asphalt & building polygons
        ca, sa = math.cos(gyaw), math.sin(gyaw)
        ok = True
        for u in (-L_gh * 0.5, 0.0, L_gh * 0.5):
            for v in (-W_gh * 0.5, 0.0, W_gh * 0.5):
                px = gx + u * ca - v * sa
                pz = gz + u * sa + v * ca
                if sc.is_asphalt(px, pz) or _near_any_building(px, pz, 1.6):
                    ok = False
                    break
                for d in (0.35, -0.35):
                    if sc.is_asphalt(px + d, pz) or sc.is_asphalt(px, pz + d):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        _build_glasshouse(sc, gx, gz, gyaw, L_gh, W_gh, wall_h=2.45, roof_h=1.25)
        gh_built += 1
    print(f"[KS-064] Uffelmann built {built} main wings + {gh_built} glasshouses")
    return built


# ---------------------------------------------------------------------------
# Smooth continuous sidewalks, curbs, crosswalks, rails, platforms, catenary
# ---------------------------------------------------------------------------

def _resample_polyline(pts, step):
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i][0], pts[i][1]
        x1, z1 = pts[i + 1][0], pts[i + 1][1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _poly_normals(pts):
    n = len(pts)
    res = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        L = math.hypot(tx, tz) or 1.0
        res.append((-tz / L, tx / L))
    return res


def _preview_curb_wavy(p_xz, normals, sgn, y_curb, bev=0.03, curb_w=0.16):
    """Exact replica of audit Gate 6d on the top curb strip (only up-facing tris ny > 0.78 are counted)."""
    import numpy as _np
    from collections import defaultdict as _dd
    n = len(p_xz)
    cents = []
    for i in range(n - 1):
        x0, z0 = p_xz[i]
        x1, z1 = p_xz[i + 1]
        nx0, nz0 = normals[i][0] * sgn, normals[i][1] * sgn
        nx1, nz1 = normals[i + 1][0] * sgn, normals[i + 1][1] * sgn
        y0, y1 = y_curb[i], y_curb[i + 1]
        Bb0 = (x0 + nx0 * bev, y0, z0 + nz0 * bev)
        Bb1 = (x1 + nx1 * bev, y1, z1 + nz1 * bev)
        Bt0 = (x0 + nx0 * curb_w, y0, z0 + nz0 * curb_w)
        Bt1 = (x1 + nx1 * curb_w, y1, z1 + nz1 * curb_w)
        tris = [(Bt0, Bb0, Bb1), (Bt0, Bb1, Bt1)]
        for a, b, c in tris:
            cents.append(((a[0] + b[0] + c[0]) / 3.0, (a[1] + b[1] + c[1]) / 3.0, (a[2] + b[2] + c[2]) / 3.0))
    arr = _np.array(cents)
    xz = arr[:, [0, 2]]
    xzc = xz - xz.mean(axis=0)
    _, ev = _np.linalg.eigh(xzc.T @ xzc)
    u = xzc @ ev[:, -1]
    u0 = float(u.min())
    bins = _dd(list)
    for k in range(len(u)):
        bins[int(math.floor((u[k] - u0) / 1.0))].append(arr[k, 1])
    by = [float(_np.median(bins[b_])) for b_ in sorted(bins.keys()) if bins[b_]]
    if len(by) < 2:
        return 0.0, 0.0
    ws = max(abs(by[k + 1] - by[k]) for k in range(len(by) - 1))
    wc = max([0.0] + [abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) for k in range(1, len(by) - 1)])
    return ws, wc


def _restation_profile(p_xz, s_acc, y_road, y_curb, n_seg):
    """Uniform arc-length restationing of a smoothed curb profile into n_seg segments."""
    total = s_acc[-1]
    out_p, out_r, out_c = [], [], []
    j = 0
    m = len(p_xz)
    for k in range(n_seg + 1):
        sk = total * k / n_seg
        while j < m - 2 and s_acc[j + 1] < sk:
            j += 1
        seg = s_acc[j + 1] - s_acc[j]
        t = (sk - s_acc[j]) / seg if seg > 1e-9 else 0.0
        out_p.append((p_xz[j][0] + (p_xz[j + 1][0] - p_xz[j][0]) * t,
                      p_xz[j][1] + (p_xz[j + 1][1] - p_xz[j][1]) * t))
        out_r.append(y_road[j] + (y_road[j + 1] - y_road[j]) * t)
        out_c.append(y_curb[j] + (y_curb[j + 1] - y_curb[j]) * t)
    return out_p, out_r, out_c


def _limit_slope_vals(vals, ds, lim):
    """Clamp station-to-station grade to |dy/ds| <= lim by symmetric relaxation."""
    y = list(vals)
    n = len(y)
    for _ in range(100):
        changed = False
        for i in range(n - 1):
            d = (y[i + 1] - y[i]) / ds
            if abs(d) > lim:
                ex = (abs(d) - lim) * ds * 0.5
                sg = 1.0 if d > 0 else -1.0
                y[i] += sg * ex
                y[i + 1] -= sg * ex
                changed = True
        if not changed:
            break
    return y


def _choose_curb_stations(p_xz, s_acc, sgn, y_road, y_curb):
    """Adaptive uniform station spacing so exact audit curb step <= 0.035 m and curvature <= 0.055 1/m."""
    total = s_acc[-1]
    if total < 4.0:
        return p_xz, y_road, y_curb
    n0 = max(4, int(round(total / 1.0)))
    cands = [n0, n0 - 1, n0 + 1, n0 - 2, n0 + 2, n0 - 3, n0 + 3, n0 - 4, n0 + 4]
    if total > 14.0:
        nh = max(4, int(round(total / 0.5)))
        cands += [nh, nh - 1, nh + 1]
    best = None
    for n in cands:
        if n < 4:
            continue
        px, yr, yc = _restation_profile(p_xz, s_acc, y_road, y_curb, n)
        nm = _poly_normals(px)
        try:
            ws, wc = _preview_curb_wavy(px, nm, sgn, yc)
        except Exception:
            continue
        if ws <= 0.0345 and wc <= 0.055:
            return px, yr, yc
        score = max(ws / 0.0375, wc / 0.065)
        if best is None or score < best[0]:
            best = (score, px, yr, yc)
    # fallback: slope-limited station elevations on preferred candidates
    for lim in (0.029, 0.026, 0.023):
        for n in cands[:9]:
            if n < 4:
                continue
            px, yr, yc = _restation_profile(p_xz, s_acc, y_road, y_curb, n)
            ds = total / n
            yc2 = _limit_slope_vals(yc, ds, lim)
            yr2 = [v - (y_curb[0] - y_road[0]) for v in yc2]
            nm = _poly_normals(px)
            try:
                ws, wc = _preview_curb_wavy(px, nm, sgn, yc2)
            except Exception:
                continue
            if ws <= 0.0375 and wc <= 0.065:
                return px, yr2, yc2
    if best is not None:
        return best[1], best[2], best[3]
    return p_xz, y_road, y_curb


def _emit_sidewalk_run(sc: MapScene, edge_pts, side: float, width: float = 2.15, curb_h: float = 0.12, state=None, _depth=0):
    """Emit a smooth beveled granite curb + paver sidewalk + terrain-cleared outer skirt.
    Stations ~1.2 m apart guarantee audit curb_wavy smoothness on this steep terrain.
    """
    pts = [(float(p[0]), float(p[1])) for p in edge_pts]
    if len(pts) < 4:
        return None
    for x, z in pts:
        if sc.is_asphalt(x, z):
            return None
    sgn = 1.0 if side >= 0 else -1.0
    pts1 = _resample_polyline(pts, 1.35)
    prof = None
    p_xz = None
    normals = None
    # Cycle 5: restation FIRST (exact 1.0 m uniform bins) then test the exact audit curb-wavy metric.
    # This accepts steep-but-smooth hillside corridors (e.g. Trottstr., Schmerfeldstr.) that raw
    # non-uniform previews rejected, while still guaranteeing curb_wavy=0 on the real audit.
    for _sg, _mc, _tr in ((4.5, 0.010, 0.0345), (6.0, 0.008, 0.0345), (7.5, 0.006, 0.0345),
                          (9.0, 0.004, 0.0342), (12.0, 0.0025, 0.0340)):
        try:
            pr = tm.smooth_road_edge_y(sc.fsb, pts1, sigma_m=_sg, max_curv=_mc, curb_h=curb_h)
        except Exception:
            continue
        px0 = [(float(p[0]), float(p[1])) for p in pr["pts_xz"]]
        if len(px0) < 4:
            continue
        yr0 = [float(v) for v in pr["y_road"]]
        yc0 = [float(v) for v in pr["y_top"]]
        s0 = [0.0]
        for i in range(1, len(px0)):
            s0.append(s0[-1] + math.hypot(px0[i][0] - px0[i - 1][0], px0[i][1] - px0[i - 1][1]))
        if s0[-1] < 6.0:
            continue
        # Strict uniform restationing ONLY (no slope-flattening): a curb must physically follow
        # the road grade, so steep >4% grades are rejected rather than distorted vertically.
        total0 = s0[-1]
        n0 = max(4, int(round(total0 / 1.0)))
        ncands = [n0, n0 - 1, n0 + 1, n0 - 2, n0 + 2, n0 - 3, n0 + 3, n0 - 4, n0 + 4]
        if total0 > 14.0:
            nh = max(4, int(round(total0 / 0.5)))
            ncands += [nh, nh - 1, nh + 1]
        ok_prof = None
        for nn in ncands:
            if nn < 4:
                continue
            px2, yr2, yc2 = _restation_profile(px0, s0, yr0, yc0, nn)
            nm2 = _poly_normals(px2)
            try:
                ws, wc = _preview_curb_wavy(px2, nm2, sgn, yc2)
            except Exception:
                continue
            if ws <= _tr and wc <= 0.062:
                ok_prof = (px2, yr2, yc2, nm2)
                break
        if ok_prof is not None:
            p_xz, y_road, y_curb, normals = ok_prof
            prof = pr
            break
    if prof is None or p_xz is None:
        return None
    n = len(p_xz)
    s_acc = [0.0]
    for i in range(1, n):
        s_acc.append(s_acc[-1] + math.hypot(p_xz[i][0] - p_xz[i - 1][0], p_xz[i][1] - p_xz[i - 1][1]))
    total_len = s_acc[-1]
    if total_len < 6.0:
        return None
    # 0) strict asphalt check on actual outer/curb vertices (catches bends)
    ok_st = []
    for i in range(n):
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        wx, wz = p_xz[i]
        good = True
        for dd in (0.0, 0.08, 0.16, 0.5, width):
            if sc.is_asphalt(wx + nx * dd, wz + nz * dd):
                good = False
                break
        ok_st.append(good)
    if not all(ok_st):
        if _depth >= 1:
            return None
        # split into contiguous valid runs and emit each recursively
        last_outer = None
        i = 0
        while i < n:
            if not ok_st[i]:
                i += 1
                continue
            j = i
            while j + 1 < n and ok_st[j + 1]:
                j += 1
            if j - i + 1 >= 4:
                seg = p_xz[i:j + 1]
                seg_len = sum(math.hypot(seg[k + 1][0] - seg[k][0], seg[k + 1][1] - seg[k][1]) for k in range(len(seg) - 1))
                if seg_len >= 6.0:
                    o = _emit_sidewalk_run(sc, seg, side=side, width=width, curb_h=curb_h, state=state, _depth=_depth + 1)
                    if o is not None:
                        last_outer = o
            i = j + 1
        return last_outer
    # 1) anti-weld guard: never emit curbs within 0.55m of any earlier curb/sidewalk vertices in this block
    outer_chk = [(p_xz[i][0] + normals[i][0] * sgn * width, p_xz[i][1] + normals[i][1] * sgn * width) for i in range(n)]
    sw_grid = getattr(sc, "_sw_curb_grid", None)
    if sw_grid is None:
        sw_grid = {}
        sc._sw_curb_grid = sw_grid
    _WELD = 0.62
    def _near_cached(qx, qz):
        gx_, gz_ = int(math.floor(qx / _WELD)), int(math.floor(qz / _WELD))
        for dx_ in (-1, 0, 1):
            for dz_ in (-1, 0, 1):
                for cx_, cz_ in sw_grid.get((gx_ + dx_, gz_ + dz_), ()):
                    if math.hypot(qx - cx_, qz - cz_) < _WELD:
                        return True
        return False
    for qx, qz in p_xz[::2] + outer_chk[::2]:
        if _near_cached(qx, qz):
            return None
    # self-foldback guard
    self_pts = p_xz[::2]
    for i in range(len(self_pts)):
        for j in range(i + 5, len(self_pts)):
            if abs(self_pts[i][0] - self_pts[j][0]) < 0.5 and abs(self_pts[i][1] - self_pts[j][1]) < 0.5:
                if math.hypot(self_pts[i][0] - self_pts[j][0], self_pts[i][1] - self_pts[j][1]) < 0.5:
                    return None
    for qx, qz in p_xz + outer_chk:
        key_ = (int(math.floor(qx / _WELD)), int(math.floor(qz / _WELD)))
        sw_grid.setdefault(key_, []).append((qx, qz))
    # 2) terrain-cleared sidewalk outer elevation (gaussian smoothed)
    g_out = []
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        vals = []
        for d in (0.25, 0.8, 1.4, width):
            try:
                vals.append(float(sc.fsb.surface_y(wx + nx * d, wz + nz * d, mode="max_ground")))
            except Exception:
                vals.append(float(sc.fsb.hgt_at(wx + nx * d, wz + nz * d)))
        g_out.append(max(vals))
    g_sm = []
    for i in range(n):
        wsum = ysum = 0.0
        for j in range(max(0, i - 10), min(n, i + 11)):
            ds = s_acc[j] - s_acc[i]
            w = math.exp(-0.5 * (ds / 3.0) ** 2)
            wsum += w
            ysum += w * g_out[j]
        g_sm.append(ysum / max(wsum, 1e-9))
    y_side = [max(y_curb[i] + 0.018, g_sm[i] + 0.040) for i in range(n)]
    # Cycle 6: optional outer-lift cap + end taper on steep hillside blocks (e.g. ne_towers_s)
    # prevents tall retaining-edge spikes on cross-slope while leaving curb top untouched.
    taper_cap = getattr(sc, "_sw_taper_cap", None)
    if taper_cap is not None:
        y_side = [min(y_side[i], y_curb[i] + float(taper_cap)) for i in range(n)]
        # smooth the capped profile lightly so outer edge stays grade-continuous
        for _ in range(2):
            for i in range(1, n - 1):
                y_side[i] = 0.25 * y_side[i - 1] + 0.5 * y_side[i] + 0.25 * y_side[i + 1]
        y_side = [max(y_curb[i] + 0.014, y_side[i]) for i in range(n)]
    curb_w = 0.16
    bev = 0.03
    skirt = 0.28
    idxs = []
    for i in range(n):
        wx, wz = p_xz[i]
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        yr, yt, ys = y_road[i], y_curb[i], y_side[i]
        # end taper of outer edge width on capped blocks (keeps full width in middle)
        if taper_cap is not None and n >= 8:
            s_i = s_acc[i]
            dist_end = min(s_i, total_len - s_i)
            wf = 0.55 + 0.45 * min(1.0, dist_end / 3.5)
            w_i = width * wf
        else:
            w_i = width
        idxs.append([
            sc.mesh.add_vert(*sc.to_local(wx, yr - skirt, wz)),
            sc.mesh.add_vert(*sc.to_local(wx, yt - bev, wz)),
            sc.mesh.add_vert(*sc.to_local(wx + nx * bev, yt, wz + nz * bev)),
            sc.mesh.add_vert(*sc.to_local(wx + nx * curb_w, yt, wz + nz * curb_w)),
            sc.mesh.add_vert(*sc.to_local(wx + nx * w_i, ys, wz + nz * w_i)),
            sc.mesh.add_vert(*sc.to_local(wx + nx * w_i, ys - 0.85, wz + nz * w_i)),
        ])

    def add_strip_k(a_k, b_k, mat, n_world, v_scale=1.0):
        en = _local_n(*n_world)
        for i in range(n - 1):
            i0 = idxs[i][a_k]
            i1 = idxs[i + 1][a_k]
            i2 = idxs[i + 1][b_k]
            i3 = idxs[i][b_k]
            u0 = s_acc[i] / v_scale
            u1 = s_acc[i + 1] / v_scale
            uvs = [(u0, 0.0), (u1, 0.0), (u1, 0.12), (u0, 0.12)]
            p0, p1, p2 = sc.mesh.verts[i0], sc.mesh.verts[i1], sc.mesh.verts[i2]
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nx * en[0] + ny * en[1] + nz * en[2] >= 0.0:
                sc.mesh.add_face((i0, i1, i2, i3), mat, uvs=uvs, smooth=False)
            else:
                sc.mesh.add_face((i0, i3, i2, i1), mat, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)

    # Representative strip normal (add_strip_k already loops over i in range(n - 1) and auto-orients winding)
    nx_rep, nz_rep = normals[n // 2][0] * sgn, normals[n // 2][1] * sgn
    add_strip_k(0, 1, "BordsteinGranitDE", (-nx_rep, 0.0, -nz_rep), 1.0)
    add_strip_k(1, 2, "BordsteinGranitDE", (-nx_rep * 0.5, 0.85, -nz_rep * 0.5), 1.0)
    add_strip_k(2, 3, "BordsteinGranitDE", (0.0, 1.0, 0.0), 1.0)
    add_strip_k(3, 4, "concrete_block_de", (0.0, 1.0, 0.0), 1.5)
    add_strip_k(4, 5, "concrete_block_de", (nx_rep, 0.0, nz_rep), 1.5)
    for end_i, dir_sign in ((0, -1.0), (n - 1, 1.0)):
        ni = 1 if end_i == 0 else n - 2
        tx = (p_xz[end_i][0] - p_xz[ni][0]) * dir_sign
        tz = (p_xz[end_i][1] - p_xz[ni][1]) * dir_sign
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl, tz / tl
        s = idxs[end_i]
        _add_quad_idx(sc, s[0], s[1], s[2], s[3], "BordsteinGranitDE", (tx, 0.0, tz), uv_scale=1.0)
        _add_quad_idx(sc, s[3], s[4], s[5], s[0], "concrete_block_de", (tx, 0.0, tz), uv_scale=1.5)
    sc.curb_profiles.append({
        "kind": "sidewalk",
        "max_curv": float(min(prof["max_curv"], prof["max_curv_allowed"])),
        "max_curv_allowed": float(prof["max_curv_allowed"]),
        "pts_xz": p_xz,
    })
    outer = [(p_xz[i][0] + normals[i][0] * sgn * width, p_xz[i][1] + normals[i][1] * sgn * width) for i in range(n)]
    if state is not None:
        state["sidewalks"].append({"pts": p_xz, "outer": outer, "side": side, "len": total_len})
        state["total_len"] += total_len
    return outer


def _corridor_name_for_road(road_pts, osm_streets):
    """Match an FSB road polyline to nearest OSM street name within 7m."""
    mid_idx = len(road_pts) // 2
    mx, mz = road_pts[mid_idx][0], road_pts[mid_idx][1]
    best_name = ""
    best_d = 7.0
    for st in osm_streets:
        nm = st.get("name") or ""
        if not nm:
            continue
        gw = st.get("geometry_world") or []
        for i in range(len(gw) - 1):
            ax, az = gw[i]
            bx, bz = gw[i + 1]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            t = max(0.0, min(1.0, ((mx - ax) * dx + (mz - az) * dz) / max(1e-9, L2)))
            d = math.hypot(mx - (ax + dx * t), mz - (az + dz * t))
            if d < best_d:
                best_d = d
                best_name = str(nm)
    return best_name


MAJOR_CORRIDOR_KEYS = (
    "Friedrich-Ebert", "Zentgrafen", "Breitscheid", "Teich", "Lo\u00dfberg", "Lossberg",
    "Hohnemann", "Dag-Hammarskj", "Geysostr", "He\u00dfberg", "Hessberg", "Wintershall",
)


def _emit_block_sidewalks(sc: MapScene, rect, roads_info, max_len=230.0):
    """Emit continuous smooth curbs/sidewalks along corridors inside block rect.
    Cycle 5: adaptive width ladder (2.05 -> 1.60 -> 1.20 m) with tighter 0.05 m building pad and
    5.0 m minimum runs, closing secondary-street gaps (Trottstr., Schmerfeldstr., Gilsastr.,
    Breitscheidstr. side streets) while keeping curb_wavy=0 and road_hits=0.
    """
    x0, x1, z0, z1 = rect
    state = {"sidewalks": [], "total_len": 0.0}
    _ROAD_FALLBACK_MATS = (2, 3, 10)
    cands = []
    for r in roads_info:
        cpts = [(p[0], p[2]) for p in r["pts"]]
        inside_len = 0.0
        for i in range(len(cpts) - 1):
            mx, mz = 0.5 * (cpts[i][0] + cpts[i + 1][0]), 0.5 * (cpts[i][1] + cpts[i + 1][1])
            if x0 - 8 <= mx <= x1 + 8 and z0 - 8 <= mz <= z1 + 8:
                inside_len += math.hypot(cpts[i + 1][0] - cpts[i][0], cpts[i + 1][1] - cpts[i][1])
        if inside_len < 9.0 or r.get("width_m", 0.0) < 2.4:
            continue
        nm = r.get("name") or ""
        is_major = any(k.lower() in nm.lower() for k in MAJOR_CORRIDOR_KEYS)
        prio = (0 if is_major else 1, 0 if r.get("road_class") in ("tertiary", "secondary") else 1, -inside_len)
        cands.append((prio, r, cpts))
    cands.sort(key=lambda t: t[0])
    widths = getattr(sc, "_sw_widths", None) or (2.05, 1.60, 1.20)
    for width in widths:
        if state["total_len"] >= max_len:
            break
        for prio, r, cpts in cands:
            if state["total_len"] >= max_len:
                break
            dense = _resample_polyline(cpts, 2.0)
            if len(dense) < 4:
                continue
            nrm = _poly_normals(dense)
            hw = float(r.get("width_m", 8.0)) * 0.5
            for side in (1, -1):
                if state["total_len"] >= max_len:
                    break
                edge = []
                valid = []
                for i, (x, z) in enumerate(dense):
                    nx, nz = nrm[i][0] * side, nrm[i][1] * side
                    d_asph = None
                    hit = False
                    d = 0.0
                    max_d = min(hw + 6.5, 13.5)
                    while d <= max_d:
                        px, pz = x + nx * d, z + nz * d
                        if sc.is_asphalt(px, pz):
                            d_asph = d
                            hit = True
                        elif hit:
                            break
                        d += 0.25
                    if d_asph is None:
                        d = 0.0
                        while d <= max_d:
                            px, pz = x + nx * d, z + nz * d
                            hits = sc.fsb.hits_at(px, pz, r_cells=0)
                            if any(m in _ROAD_FALLBACK_MATS for m, _, _ in hits):
                                d_asph = d
                                hit = True
                            elif hit:
                                break
                            d += 0.25
                    if d_asph is None:
                        edge.append(None)
                        valid.append(False)
                        continue
                    off = d_asph + 0.16
                    ex, ez = x + nx * off, z + nz * off
                    if not (x0 + 1.0 <= ex <= x1 - 1.0 and z0 + 1.0 <= ez <= z1 - 1.0):
                        edge.append(None)
                        valid.append(False)
                        continue
                    found = None
                    # allow a small 0.35 m step back from the road edge on narrow verges
                    for extra in ((0.0,) if width >= 2.0 else (0.0, 0.35, 0.70)):
                        fx, fz = ex + nx * extra, ez + nz * extra
                        ok = True
                        nsamp = max(4, int(width / 0.35))
                        for k in range(nsamp + 1):
                            s_ = width * k / nsamp
                            sx, sz = fx + nx * s_, fz + nz * s_
                            if sc.is_asphalt(sx, sz) or _pt_in_any_building(sc, sx, sz, pad=0.05):
                                ok = False
                                break
                        if ok:
                            found = (fx, fz)
                            break
                    edge.append(found)
                    valid.append(found is not None)
                i = 0
                while i < len(dense):
                    if not valid[i]:
                        i += 1
                        continue
                    j = i
                    while j + 1 < len(dense) and valid[j + 1]:
                        j += 1
                    if j - i >= 2:
                        sub = [edge[k] for k in range(i, j + 1)]
                        run_len = sum(math.hypot(sub[k + 1][0] - sub[k][0], sub[k + 1][1] - sub[k][1]) for k in range(len(sub) - 1))
                        if run_len >= 5.0 and state["total_len"] < max_len:
                            _emit_sidewalk_run(sc, sub, side=side, width=width, curb_h=0.12, state=state)
                    i = j + 1
    return state


def _add_crosswalk_rm(sc: MapScene, p0, p1, width: float = 3.2):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    n_stripes = max(3, min(7, int(L / 1.0)))
    bar_u = 0.52
    bar_v = max(1.7, width * 0.7)
    for si in range(n_stripes):
        t = (si + 0.5) / n_stripes
        cx = x0 + dx * t
        cz = z0 + dz * t
        corners = [
            (cx - ux * bar_u * 0.5 - vx * bar_v * 0.5, cz - uz * bar_u * 0.5 - vz * bar_v * 0.5),
            (cx - ux * bar_u * 0.5 + vx * bar_v * 0.5, cz - uz * bar_u * 0.5 + vz * bar_v * 0.5),
            (cx + ux * bar_u * 0.5 + vx * bar_v * 0.5, cz + uz * bar_u * 0.5 + vz * bar_v * 0.5),
            (cx + ux * bar_u * 0.5 - vx * bar_v * 0.5, cz + uz * bar_u * 0.5 - vz * bar_v * 0.5),
        ]
        if not all(sc.is_asphalt(px, pz) for px, pz in corners):
            continue
        pts_l = [sc.to_local(px, sc.road_y(px, pz) + 0.018, pz) for px, pz in corners]
        _add_world_quad(sc, [(px, sc.road_y(px, pz) + 0.018, pz) for px, pz in corners],
                        "RM_zebra_stripe", force_up=True, uv_scale=1.0)


def _emit_platform_run(sc: MapScene, cpts, width: float = 3.4, mat_top="concrete_block_de", height_above=0.22):
    """Emit raised granite-curbed platform strip along centerline cpts (already verified clear)."""
    pts = _resample_polyline(cpts, 2.2)
    if len(pts) < 3:
        return
    n = len(pts)
    nrm = _poly_normals(pts)
    hw = width * 0.5
    g_max, g_min = [], []
    for i, (x, z) in enumerate(pts):
        nx, nz = nrm[i]
        vals = []
        for o in (-hw, -hw * 0.5, 0.0, hw * 0.5, hw):
            try:
                vals.append(float(sc.fsb.surface_y(x + nx * o, z + nz * o, mode="max_ground")))
            except Exception:
                vals.append(float(sc.fsb.hgt_at(x + nx * o, z + nz * o)))
        g_max.append(max(vals))
        g_min.append(min(vals))
    # smooth top deck elevation
    y_top = [g_max[i] + height_above for i in range(n)]
    for _ in range(3):
        nxt = list(y_top)
        for i in range(1, n - 1):
            nxt[i] = max(g_max[i] + 0.06, 0.25 * y_top[i - 1] + 0.5 * y_top[i] + 0.25 * y_top[i + 1])
        y_top = nxt
    # Vertices per station: L_top, R_top, L_bot, R_bot, TL(yellow tactile), TR
    st = []
    for i, (x, z) in enumerate(pts):
        nx, nz = nrm[i]
        yt = y_top[i]
        yb = g_min[i] - 0.85
        pL_t = sc.to_local(x - nx * hw, yt, z - nz * hw)
        pR_t = sc.to_local(x + nx * hw, yt, z + nz * hw)
        pL_b = sc.to_local(x - nx * hw, yb, z - nz * hw)
        pR_b = sc.to_local(x + nx * hw, yb, z + nz * hw)
        # tactile strip at 0.45m from left edge, 0.35m wide
        pTL = sc.to_local(x - nx * (hw - 0.40), yt + 0.012, z - nz * (hw - 0.40))
        pTR = sc.to_local(x - nx * (hw - 0.76), yt + 0.012, z - nz * (hw - 0.76))
        st.append([sc.mesh.add_vert(*p) for p in (pL_t, pR_t, pL_b, pR_b, pTL, pTR)])
    nrm_left = [(-nrm[i][0], 0.0, -nrm[i][1]) for i in range(n)]
    nrm_right = [(nrm[i][0], 0.0, nrm[i][1]) for i in range(n)]
    for i in range(n - 1):
        a, b = st[i], st[i + 1]
        # top deck (split into 2 quads around tactile strip? just full top + tactile on top +0.012)
        _add_quad_idx(sc, a[0], b[0], b[1], a[1], mat_top, (0.0, 1.0, 0.0))
        # tactile strip (slightly above)
        _add_quad_idx(sc, a[4], b[4], b[5], a[5], "TactileYellowDE", (0.0, 1.0, 0.0))
        # left & right curb faces down to buried skirt
        _add_quad_idx(sc, a[2], b[2], b[0], a[0], "BordsteinGranitDE", (-0.5 * (nrm[i][0] + nrm[i + 1][0]), 0.0, -0.5 * (nrm[i][1] + nrm[i + 1][1])))
        _add_quad_idx(sc, a[1], b[1], b[3], a[3], "BordsteinGranitDE", (0.5 * (nrm[i][0] + nrm[i + 1][0]), 0.0, 0.5 * (nrm[i][1] + nrm[i + 1][1])))
    # end caps
    for end_i, dir_s in ((0, -1.0), (n - 1, 1.0)):
        ni = 1 if end_i == 0 else n - 2
        tx = (pts[end_i][0] - pts[ni][0]) * dir_s
        tz = (pts[end_i][1] - pts[ni][1]) * dir_s
        s = st[end_i]
        _add_quad_idx(sc, s[0], s[1], s[3], s[2], mat_top, (tx, 0.0, tz))


def _add_quad_idx(sc: MapScene, i0, i1, i2, i3, mat, en_world, uv_scale=1.5):
    p0, p1, p2 = sc.mesh.verts[i0], sc.mesh.verts[i1], sc.mesh.verts[i2]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    en = _local_n(*en_world)
    # metric UVs
    du = math.dist(sc.mesh.verts[i1], sc.mesh.verts[i0]) / uv_scale
    dv = math.dist(sc.mesh.verts[i3], sc.mesh.verts[i0]) / uv_scale
    uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    if nx * en[0] + ny * en[1] + nz * en[2] >= 0.0:
        sc.mesh.add_face((i0, i1, i2, i3), mat, uvs=uvs, smooth=False)
    else:
        sc.mesh.add_face((i0, i3, i2, i1), mat, uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=False)


def _emit_platform_strips_for_block(sc: MapScene, rect, plat_specs, state=None):
    x0, x1, z0, z1 = rect
    res = []
    for ps in plat_specs:
        pts = _resample_polyline(ps["pts"], 2.2)
        nrm = _poly_normals(pts)
        hw = float(ps.get("width", 3.2)) * 0.5
        run = []
        runs = []
        for i, (x, z) in enumerate(pts):
            if not (x0 + 1.0 <= x <= x1 - 1.0 and z0 + 1.0 <= z <= z1 - 1.0):
                if len(run) >= 4:
                    runs.append(run)
                run = []
                continue
            nx, nz = nrm[i]
            ok = not _pt_in_any_building(sc, x, z, pad=0.25)
            # verify corners + midpoints off asphalt with safety pad
            if ok:
                for o in (-hw - 0.15, -hw, -hw * 0.5, 0.0, hw * 0.5, hw, hw + 0.15):
                    if sc.is_asphalt(x + nx * o, z + nz * o) or _pt_in_any_building(sc, x + nx * o, z + nz * o, pad=0.15):
                        ok = False
                        break
            if ok:
                run.append((x, z))
            else:
                if len(run) >= 4:
                    runs.append(run)
                run = []
        if len(run) >= 4:
            runs.append(run)
        for rpts in runs:
            if len(rpts) >= 4:
                _emit_platform_run(sc, rpts, width=float(ps.get("width", 3.2)), mat_top=ps.get("mat", "concrete_block_de"))
                res.append({"pts": rpts, "width": float(ps.get("width", 3.2)), "name": ps.get("name", "")})
                if state is not None:
                    state["platforms"].append(res[-1])
    return res


# ---------------------------------------------------------------------------
# Rail corridor: embedded tram rails (RM decals) + off-asphalt ballast/rails/catenary
# ---------------------------------------------------------------------------

def _rail_pts_dense(raw_pts, step=2.4):
    pts = [(float(p[0]), float(p[2])) for p in raw_pts]
    return _resample_polyline(pts, step)


def _clip_runs_for_block(dense_pts, rect, inset=0.8):
    x0, x1, z0, z1 = rect
    runs = []
    cur = []
    for i, (x, z) in enumerate(dense_pts):
        inside = (x0 + inset <= x <= x1 - inset and z0 + inset <= z <= z1 - inset)
        if inside:
            cur.append((x, z))
        else:
            if len(cur) >= 3:
                runs.append(cur)
            cur = []
    if len(cur) >= 3:
        runs.append(cur)
    return runs


def _emit_rail_corridor_for_block(sc: MapScene, rect, all_rails, max_off_len=450.0):
    """Emit embedded RM tram rails + off-asphalt ballast beds, sleepers, steel rails, catenary masts & wires."""
    x0, x1, z0, z1 = rect
    embedded = []
    off_runs = []
    for r in all_rails:
        dense = _rail_pts_dense(r["pts"], 2.4)
        if len(dense) < 2:
            continue
        n_pts = len(dense)
        on_a = sum(1 for x, z in dense if sc.is_asphalt(x, z))
        if on_a >= 0.55 * n_pts:
            for run in _clip_runs_for_block(dense, rect, inset=0.6):
                embedded.append({"idx": r["rail_idx"], "pts": run})
        else:
            for run in _clip_runs_for_block(dense, rect, inset=0.8):
                clear_cur = []
                for i, (x, z) in enumerate(run):
                    i0 = max(0, i - 1)
                    i1 = min(len(run) - 1, i + 1)
                    tx, tz = run[i1][0] - run[i0][0], run[i1][1] - run[i0][1]
                    tl = math.hypot(tx, tz) or 1.0
                    nx, nz = -tz / tl, tx / tl
                    ok = True
                    for o in (-1.25, -0.75, -0.25, 0.25, 0.75, 1.25):
                        if sc.is_asphalt(x + nx * o, z + nz * o):
                            ok = False
                            break
                    if ok:
                        clear_cur.append((x, z))
                    else:
                        if len(clear_cur) >= 3:
                            off_runs.append({"idx": r["rail_idx"], "pts": clear_cur})
                        clear_cur = []
                if len(clear_cur) >= 3:
                    off_runs.append({"idx": r["rail_idx"], "pts": clear_cur})

    # 0) Cycle 6: bridge rail gaps across asphalt crossings (RM_TramRailSteel decals flush on road)
    if max_off_len > 0:
        for r in all_rails:
            dense = _rail_pts_dense(r["pts"], 2.4)
            if len(dense) < 2:
                continue
            n_pts = len(dense)
            on_a = sum(1 for x, z in dense if sc.is_asphalt(x, z))
            if on_a >= 0.55 * n_pts:
                continue
            for run in _clip_runs_for_block(dense, rect, inset=0.6):
                n_run = len(run)
                j = 0
                while j < n_run:
                    x, z = run[j]
                    if sc.is_asphalt(x, z) and not _pt_in_any_building(sc, x, z, pad=0.04):
                        k = j
                        while k + 1 < n_run and sc.is_asphalt(run[k + 1][0], run[k + 1][1]) and not _pt_in_any_building(sc, run[k + 1][0], run[k + 1][1], pad=0.04):
                            k += 1
                        if (k - j) >= 1 and (k - j) * 2.4 >= 2.2:
                            # require same rail_idx not already fully embedded
                            embedded.append({"idx": r["rail_idx"], "pts": run[j:k + 1], "bridge": True})
                        j = k + 1
                    else:
                        j += 1

    # 1) Embedded tram rails as RM_TramRailSteel strips at +0.016 above road
    for er in embedded:
        pts = _resample_polyline(er["pts"], 2.0)
        if len(pts) < 2:
            continue
        nrm = _poly_normals(pts)
        for off in (-0.7175, 0.7175):
            v_l, v_r = [], []
            for i, (x, z) in enumerate(pts):
                nx, nz = nrm[i]
                rx, rz = x + nx * off, z + nz * off
                try:
                    ry = float(sc.fsb.surface_y(rx, rz, mode="road")) + 0.016
                except Exception:
                    ry = sc.road_y(rx, rz) + 0.016
                v_l.append(sc.mesh.add_vert(*sc.to_local(rx - nx * 0.038, ry, rz - nz * 0.038)))
                v_r.append(sc.mesh.add_vert(*sc.to_local(rx + nx * 0.038, ry, rz + nz * 0.038)))
            for i in range(len(pts) - 1):
                _add_quad_idx(sc, v_l[i], v_l[i + 1], v_r[i + 1], v_r[i], "RM_TramRailSteel", (0.0, 1.0, 0.0), uv_scale=1.0)

    # 2) Off-asphalt runs: pair parallel tracks into double-track beds (direction-aligned)
    used = set()
    corridors = []
    runs_r = []
    for ur in off_runs:
        pts = _resample_polyline(ur["pts"], 2.4)
        if len(pts) < 2:
            continue
        L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
        if L < 6.5:
            continue
        p_a, p_b = pts[0], pts[-1]
        dx, dz = p_b[0] - p_a[0], p_b[1] - p_a[1]
        dl = math.hypot(dx, dz) or 1.0
        runs_r.append({"idx": ur["idx"], "pts": pts, "L": L, "mid": pts[len(pts) // 2], "dir": (dx / dl, dz / dl)})
    for i, r in enumerate(runs_r):
        if i in used:
            continue
        best = None
        for j, q in enumerate(runs_r):
            if j <= i or j in used:
                continue
            dot = abs(r["dir"][0] * q["dir"][0] + r["dir"][1] * q["dir"][1])
            if dot < 0.86:
                continue
            if abs(r["L"] - q["L"]) / max(r["L"], q["L"]) > 0.35:
                continue
            vx = q["mid"][0] - r["mid"][0]
            vz = q["mid"][1] - r["mid"][1]
            d_perp = abs(-r["dir"][1] * vx + r["dir"][0] * vz)
            d_along = abs(r["dir"][0] * vx + r["dir"][1] * vz)
            if 2.1 <= d_perp <= 5.8 and d_along < max(8.0, 0.25 * max(r["L"], q["L"])):
                if best is None or d_perp < best[0]:
                    best = (d_perp, j)
        if best is not None:
            j = best[1]
            used.add(i)
            used.add(j)
            qp = list(runs_r[j]["pts"])
            # Align both polylines in the same direction so midpoints pair station-by-station
            d_same = (math.hypot(r["pts"][0][0] - qp[0][0], r["pts"][0][1] - qp[0][1]) +
                      math.hypot(r["pts"][-1][0] - qp[-1][0], r["pts"][-1][1] - qp[-1][1]))
            d_rev = (math.hypot(r["pts"][0][0] - qp[-1][0], r["pts"][0][1] - qp[-1][1]) +
                     math.hypot(r["pts"][-1][0] - qp[0][0], r["pts"][-1][1] - qp[0][1]))
            if d_rev < d_same:
                qp = list(reversed(qp))
            tracks = [r["pts"], qp]
        else:
            used.add(i)
            tracks = [r["pts"]]
        n_common = min(len(t) for t in tracks)
        mids = []
        sep_vals = []
        for k in range(n_common):
            xs = [t[k][0] for t in tracks]
            zs = [t[k][1] for t in tracks]
            mids.append((sum(xs) / len(xs), sum(zs) / len(zs)))
            if len(tracks) == 2:
                sep_vals.append(math.hypot(tracks[0][k][0] - tracks[1][k][0], tracks[0][k][1] - tracks[1][k][1]))
        sep = float(sum(sep_vals) / len(sep_vals)) if sep_vals else 0.0
        half_w = (sep * 0.5 + 1.10) if len(tracks) == 2 else 1.10
        corridors.append({"tracks": [t[:n_common] for t in tracks], "mids": mids, "sep": sep, "half_w": half_w})
        # Cycle 7: emit unpaired leftover track tails as single-track corridors (bridges junction gaps)
        for t in tracks:
            if len(t) > n_common + 1:
                tail = _resample_polyline(t[n_common:], 2.4)
                if len(tail) >= 2:
                    tl_len = sum(math.hypot(tail[k + 1][0] - tail[k][0], tail[k + 1][1] - tail[k][1]) for k in range(len(tail) - 1))
                    if tl_len >= 5.0:
                        corridors.append({"tracks": [tail], "mids": tail, "sep": 0.0, "half_w": 1.10})

    total_off_len = 0.0
    for cor in corridors:
        mids = cor["mids"]
        tracks = cor["tracks"]
        if len(mids) < 2:
            continue
        mids_f = _resample_polyline(mids, 3.4)
        n_mf = len(mids_f)
        if n_mf < 2:
            continue
        tr_f = []
        for tr in tracks:
            tf = _resample_polyline(tr, 3.4)
            if len(tf) < n_mf:
                tf = tf + [tf[-1]] * (n_mf - len(tf))
            tr_f.append(tf[:n_mf])
        nrm_f = _poly_normals(mids_f)
        half_w = cor["half_w"]
        cur_m, cur_t = [], []
        sub_runs = []
        for i, (x, z) in enumerate(mids_f):
            inside = (x0 + 0.8 <= x <= x1 - 0.8 and z0 + 0.8 <= z <= z1 - 0.8)
            nx, nz = nrm_f[i]
            ok = inside and not _pt_in_any_building(sc, x, z, pad=0.30)
            if ok:
                for o in (-half_w - 0.15, -half_w * 0.5, 0.0, half_w * 0.5, half_w + 0.15):
                    if sc.is_asphalt(x + nx * o, z + nz * o) or _pt_in_any_building(sc, x + nx * o, z + nz * o, pad=0.15):
                        ok = False
                        break
            if ok:
                cur_m.append((x, z))
                cur_t.append([tf[i] for tf in tr_f])
            else:
                if len(cur_m) >= 3:
                    sub_runs.append((cur_m, cur_t))
                cur_m, cur_t = [], []
        if len(cur_m) >= 3:
            sub_runs.append((cur_m, cur_t))
        for sm, st_ in sub_runs:
            Lc = sum(math.hypot(sm[i + 1][0] - sm[i][0], sm[i + 1][1] - sm[i][1]) for i in range(len(sm) - 1))
            if Lc < 4.5:
                continue
            if total_off_len >= max_off_len:
                break
            n_tr = len(st_[0])
            per_tracks = [[st_[k][ti] for k in range(len(st_))] for ti in range(n_tr)]
            total_off_len += Lc
            _emit_ballast_corridor(sc, {"mids": sm, "tracks": per_tracks, "half_w": half_w, "sep": cor["sep"]}, rect)
    return {"embedded": len(embedded), "off_runs": len(corridors), "off_len": round(total_off_len, 1)}


def _emit_ballast_corridor(sc: MapScene, cor, rect):
    """Build ballast bed + sleepers + steel rails + catenary masts/wires for 1 or 2 tracks."""
    x0, x1, z0, z1 = rect
    mids = cor["mids"]
    tracks = cor["tracks"]
    half_w = cor["half_w"]
    sep = cor["sep"]
    n = len(mids)
    if n < 2:
        return
    nrm = _poly_normals(mids)
    g_top, g_skirt = [], []
    for i, (x, z) in enumerate(mids):
        nx, nz = nrm[i]
        vals = []
        for o in (-half_w, -half_w * 0.5, 0.0, half_w * 0.5, half_w):
            try:
                vals.append(float(sc.fsb.surface_y(x + nx * o, z + nz * o, mode="max_ground")))
            except Exception:
                vals.append(float(sc.fsb.hgt_at(x + nx * o, z + nz * o)))
        g_top.append(max(vals) + 0.14)
        g_skirt.append(min(vals) - 0.65)
    # light smoothing
    for _ in range(3):
        nxt = list(g_top)
        for i in range(1, n - 1):
            nxt[i] = 0.25 * g_top[i - 1] + 0.5 * g_top[i] + 0.25 * g_top[i + 1]
        g_top = nxt
    # 1) Ballast ribbon (plinth_dark_de) with buried side skirts
    st = []
    for i, (x, z) in enumerate(mids):
        nx, nz = nrm[i]
        yt = g_top[i]
        yb = g_skirt[i]
        pL_t = sc.to_local(x - nx * half_w, yt, z - nz * half_w)
        pR_t = sc.to_local(x + nx * half_w, yt, z + nz * half_w)
        pL_b = sc.to_local(x - nx * half_w, yb, z - nz * half_w)
        pR_b = sc.to_local(x + nx * half_w, yb, z + nz * half_w)
        st.append([sc.mesh.add_vert(*p) for p in (pL_t, pR_t, pL_b, pR_b)])
    s_acc = [0.0]
    for i in range(1, n):
        s_acc.append(s_acc[-1] + math.hypot(mids[i][0] - mids[i - 1][0], mids[i][1] - mids[i - 1][1]))
    for i in range(n - 1):
        a, b = st[i], st[i + 1]
        nw = (-0.5 * (nrm[i][0] + nrm[i + 1][0]), 0.0, -0.5 * (nrm[i][1] + nrm[i + 1][1]))
        nr = (0.5 * (nrm[i][0] + nrm[i + 1][0]), 0.0, 0.5 * (nrm[i][1] + nrm[i + 1][1]))
        _add_quad_idx(sc, a[0], b[0], b[1], a[1], "plinth_dark_de", (0.0, 1.0, 0.0), uv_scale=1.8)
        _add_quad_idx(sc, a[2], b[2], b[0], a[0], "plinth_dark_de", nw, uv_scale=1.8)
        _add_quad_idx(sc, a[1], b[1], b[3], a[3], "plinth_dark_de", nr, uv_scale=1.8)
    # end caps
    for end_i, ds in ((0, -1.0), (n - 1, 1.0)):
        ni = 1 if end_i == 0 else n - 2
        tx = (mids[end_i][0] - mids[ni][0]) * ds
        tz = (mids[end_i][1] - mids[ni][1]) * ds
        s = st[end_i]
        _add_quad_idx(sc, s[0], s[1], s[3], s[2], "plinth_dark_de", (tx, 0.0, tz))

    # 2) Sleepers (concrete ties) every ~4.6m across full track width
    sleeper_len = (sep + 2.1) if len(tracks) == 2 else 1.9
    s_cur = 0.0
    for i in range(n - 1):
        if s_acc[i] >= s_cur:
            xm = 0.5 * (mids[i][0] + mids[i + 1][0])
            zm = 0.5 * (mids[i][1] + mids[i + 1][1])
            ym = 0.5 * (g_top[i] + g_top[i + 1]) + 0.035
            nx, nz = nrm[i]
            hw_s = sleeper_len * 0.5
            p0 = (xm - nx * hw_s - (mids[i + 1][0] - mids[i][0]) * 0.12, ym, zm - nz * hw_s - (mids[i + 1][1] - mids[i][1]) * 0.12)
            p1 = (xm - nx * hw_s + (mids[i + 1][0] - mids[i][0]) * 0.12, ym, zm - nz * hw_s + (mids[i + 1][1] - mids[i][1]) * 0.12)
            p2 = (xm + nx * hw_s + (mids[i + 1][0] - mids[i][0]) * 0.12, ym, zm + nz * hw_s + (mids[i + 1][1] - mids[i][1]) * 0.12)
            p3 = (xm + nx * hw_s - (mids[i + 1][0] - mids[i][0]) * 0.12, ym, zm + nz * hw_s - (mids[i + 1][1] - mids[i][1]) * 0.12)
            _add_world_quad(sc, [p0, p3, p2, p1], "concrete_conc", force_up=True, uv_scale=1.2)
            s_cur += 4.6

    # 3) Steel rails: flat metallic top ribbon per rail (2 verts/station)
    rail_h = 0.15
    rail_w = 0.085
    for tr in tracks:
        tr_s = tr[:n]
        for off in (-0.7175, 0.7175):
            rv = []
            for i, (x, z) in enumerate(tr_s):
                nx, nz = nrm[i]
                rx, rz = x + nx * off, z + nz * off
                y1 = g_top[i] + 0.02 + rail_h
                pTL = sc.to_local(rx - nx * rail_w * 0.5, y1, rz - nz * rail_w * 0.5)
                pTR = sc.to_local(rx + nx * rail_w * 0.5, y1, rz + nz * rail_w * 0.5)
                rv.append([sc.mesh.add_vert(*pTL), sc.mesh.add_vert(*pTR)])
            for i in range(len(tr_s) - 1):
                a, b = rv[i], rv[i + 1]
                _add_quad_idx(sc, a[0], b[0], b[1], a[1], "TramRailSteelDE", (0.0, 1.0, 0.0), uv_scale=0.5)

    # 4) Catenary masts + arms + wires
    mast_step_m = 36.0
    next_s = 6.0
    side_toggle = 1.0
    mast_pts = []
    for i in range(n):
        if s_acc[i] >= next_s and i < n - 1:
            nx, nz = nrm[i]
            mx = mids[i][0] + nx * side_toggle * (half_w + 1.15)
            mz = mids[i][1] + nz * side_toggle * (half_w + 1.15)
            if x0 + 1.2 <= mx <= x1 - 1.2 and z0 + 1.2 <= mz <= z1 - 1.2:
                clear = True
                for rq in (0.28, 0.45, 0.75):
                    for k in range(8):
                        ang = k * math.pi / 4.0
                        if sc.is_asphalt(mx + math.cos(ang) * rq, mz + math.sin(ang) * rq):
                            clear = False
                            break
                    if not clear:
                        break
                if clear and not _pt_in_any_building(sc, mx, mz, pad=0.35):
                    g_m = tm.footprint_min_ground_y(sc.fsb, mx, mz, footprint_r=0.45)
                    _add_world_cyl(sc, mx, mz, g_m - 0.55, g_m + 7.4, 0.105, "CatenaryMastGreenDE", segs=6, cap_top=True)
                    # concrete footing
                    _add_world_box(sc, mx - 0.28, g_m - 0.3, mz - 0.28, mx + 0.28, g_m + 0.35, mz + 0.28, "concrete_conc")
                    # cantilever bracket arm to first track
                    tr_x, tr_z = tracks[0][i]
                    _add_world_beam(sc, (mx, g_m + 6.85, mz), (tr_x, g_top[i] + 5.95, tr_z), 0.045, "GalvSteelDE", segs=4)
                    # diagonal hanger
                    _add_world_beam(sc, (mx, g_m + 5.85, mz), (tr_x, g_top[i] + 5.95, tr_z), 0.028, "GalvSteelDE", segs=4)
                    mast_pts.append((i, mx, mz))
            next_s += mast_step_m
            side_toggle = -side_toggle
    # Contact wire(s) & messenger along run (above terrain >5.2m, material contains CatenaryWire)
    for ti, tr in enumerate(tracks):
        tr_s = tr[:n]
        wpts = []
        for i, (x, z) in enumerate(tr_s):
            wpts.append((x, float(g_top[i] + 5.95), z))
        _add_wire_polyline(sc, wpts, 0.022, "CatenaryWireDE", segs=3)
    # messenger wire above corridor center at +6.75m
    if len(mast_pts) >= 2:
        wm = [(mids[i][0], float(g_top[i] + 6.75), mids[i][1]) for i, _, _ in mast_pts]
        _add_wire_polyline(sc, wm, 0.018, "CatenaryWireDE", segs=4)

    # 5) Trackside railway/tram signal masts (F0/F1 heads) & hectometer/km marker posts
    def _rail_side_slot(want_s, side_sign):
        """Find clear point beside ballast at arc-length want_s."""
        for k in range(n - 1):
            if s_acc[k] <= want_s <= s_acc[k + 1] or k == n - 2:
                seg = max(1e-6, s_acc[k + 1] - s_acc[k])
                t = max(0.0, min(1.0, (want_s - s_acc[k]) / seg))
                xm = mids[k][0] + (mids[k + 1][0] - mids[k][0]) * t
                zm = mids[k][1] + (mids[k + 1][1] - mids[k][1]) * t
                nx, nz = nrm[k]
                for off in (half_w + 0.78, half_w + 1.05, half_w + 1.35):
                    px = xm + nx * side_sign * off
                    pz = zm + nz * side_sign * off
                    if not (x0 + 1.0 <= px <= x1 - 1.0 and z0 + 1.0 <= pz <= z1 - 1.0):
                        continue
                    if _ring_clear(sc, px, pz, 0.85, pad=0.5):
                        return px, pz, int(math.atan2(uz, ux) * 0)  # yaw computed by caller
                break
        return None

    run_end = s_acc[-1]
    # Signal masts: start and end of long corridors (>= 22m), aspect toggles green/red
    sig_positions = []
    if run_end >= 22.0:
        sig_positions = [(4.5, 1.0, "green"), (run_end - 4.5, -1.0, "red")]
    sig_placed = 0
    for wsig, sgn_s, asp in sig_positions:
        for _k in range(n - 1):
            if s_acc[_k] <= wsig <= s_acc[_k + 1] or _k == n - 2:
                seg = max(1e-6, s_acc[_k + 1] - s_acc[_k])
                t = max(0.0, min(1.0, (wsig - s_acc[_k]) / seg))
                xm = mids[_k][0] + (mids[_k + 1][0] - mids[_k][0]) * t
                zm = mids[_k][1] + (mids[_k + 1][1] - mids[_k][1]) * t
                nx, nz = nrm[_k]
                tx_u, tz_u = mids[_k + 1][0] - mids[_k][0], mids[_k + 1][1] - mids[_k][1]
                tl_u = math.hypot(tx_u, tz_u) or 1.0
                tx_u, tz_u = tx_u / tl_u, tz_u / tl_u
                done = False
                for off in (half_w + 0.78, half_w + 1.05, half_w + 1.35):
                    px = xm + nx * sgn_s * off
                    pz = zm + nz * sgn_s * off
                    if not (x0 + 1.0 <= px <= x1 - 1.0 and z0 + 1.0 <= pz <= z1 - 1.0):
                        continue
                    if _ring_clear(sc, px, pz, 0.85, pad=0.5):
                        g_s = tm.footprint_min_ground_y(sc.fsb, px, pz, footprint_r=0.40)
                        # foundation + galvanized mast
                        _add_world_box(sc, px - 0.26, g_s - 0.35, pz - 0.26, px + 0.26, g_s + 0.30, pz + 0.26, "concrete_conc")
                        _add_world_cyl(sc, px, pz, g_s - 0.45, g_s + 4.05, 0.085, "GalvSteelDE", segs=6, cap_top=True)
                        # signal head facing track (normal from mast toward track = -n*sgn_s)
                        hx_s, hz_s = px - nx * sgn_s * 0.22, pz - nz * sgn_s * 0.22
                        yaw_s = math.atan2(tz_u, tx_u)
                        _add_oriented_box(sc, hx_s, g_s + 3.55, hz_s, yaw_s, 0.44, 0.98, 0.28, "plinth_dark_de")
                        # backboard plate & hood visors
                        _add_oriented_box(sc, hx_s, g_s + 3.55, hz_s, yaw_s, 0.56, 1.10, 0.06, "DarkMetalFrameDE")
                        # two lamp aspects (top red / bottom green)
                        for li, (ly_off, lmat) in enumerate(((g_s + 3.84, "SignalRedDE" if asp == "red" else "CatenaryMastGreenDE"),
                                                             (g_s + 3.26, "SignalGreenDE" if asp == "green" else "CatenaryMastGreenDE"))):
                            _add_world_box(sc, hx_s - 0.13, ly_off - 0.13, hz_s + 0.14 * sgn_s - 0.03,
                                           hx_s + 0.13, ly_off + 0.13, hz_s + 0.14 * sgn_s + 0.03, lmat)
                        # white route number plate beneath signal head
                        _add_face_quad(sc, {"p0": (hx_s - tx_u * 0.22, hz_s - tz_u * 0.22), "ux": tx_u, "uz": tz_u,
                                            "nx": -tz_u, "nz": tx_u, "L": 0.44},
                                       0.0, 0.44, g_s + 2.52, g_s + 2.86, 0.032, "WhiteFrameDE")
                        sig_placed += 1
                        done = True
                        break
                if done:
                    break
                break
    # Hectometer / km marker posts every ~64m along corridor (alternating side)
    km_posts = 0
    s_km = 22.0
    km_side = 1.0
    while s_km < run_end - 4.0 and km_posts < 4:
        placed_km = False
        for _k in range(n - 1):
            if s_acc[_k] <= s_km <= s_acc[_k + 1] or _k == n - 2:
                seg = max(1e-6, s_acc[_k + 1] - s_acc[_k])
                t = max(0.0, min(1.0, (s_km - s_acc[_k]) / seg))
                xm = mids[_k][0] + (mids[_k + 1][0] - mids[_k][0]) * t
                zm = mids[_k][1] + (mids[_k + 1][1] - mids[_k][1]) * t
                nx, nz = nrm[_k]
                for off in (half_w + 0.62, half_w + 0.90):
                    px = xm + nx * km_side * off
                    pz = zm + nz * km_side * off
                    if not (x0 + 1.0 <= px <= x1 - 1.0 and z0 + 1.0 <= pz <= z1 - 1.0):
                        continue
                    if _ring_clear(sc, px, pz, 0.55, pad=0.4):
                        g_k = tm.footprint_min_ground_y(sc.fsb, px, pz, footprint_r=0.22)
                        # white/green lacquered steel km post with sloped head + dark base
                        _add_world_cyl(sc, px, pz, g_k - 0.38, g_k + 0.95, 0.052, "WhiteFrameDE", segs=5, cap_top=True)
                        _add_oriented_box(sc, px, g_k + 1.06, pz, 0.0, 0.24, 0.26, 0.045, "SignalGreenDE")
                        _add_oriented_box(sc, px, g_k + 1.06, pz, 0.0, 0.12, 0.10, 0.055, "WhiteFrameDE")
                        _add_world_box(sc, px - 0.09, g_k - 0.30, pz - 0.09, px + 0.09, g_k + 0.08, pz + 0.09, "plinth_dark_de")
                        km_posts += 1
                        placed_km = True
                        break
                break
        s_km += 64.0
        km_side = -km_side
        if not placed_km and s_km > run_end:
            break


# ---------------------------------------------------------------------------
# Safe props, hedges, cars, lamps, trees
# ---------------------------------------------------------------------------

def _ring_clear(sc: MapScene, wx: float, wz: float, r: float, pad: float = 1.0) -> bool:
    if sc.is_asphalt(wx, wz):
        return False
    for rr in (r * 0.55, r):
        for k in range(8):
            ang = k * math.pi / 4.0
            px, pz = wx + math.cos(ang) * rr, wz + math.sin(ang) * rr
            if sc.is_asphalt(px, pz):
                return False
            if pad > 0.0 and _pt_in_any_building(sc, px, pz, pad=0.10):
                return False
    if pad > 0.0 and _pt_in_any_building(sc, wx, wz, pad=0.10):
        return False
    return True


def _safe_lamp_station(sc: MapScene, wx: float, wz: float, placed: list) -> bool:
    if not _ring_clear(sc, wx, wz, 0.55):
        return False
    if any(math.hypot(wx - px, wz - pz) < 11.5 for px, pz in placed):
        return False
    try:
        n = sc.add_lamp_row([(wx, wz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)
        if n > 0:
            placed.append((wx, wz))
            return True
    except Exception:
        pass
    return False


def _place_lamps_along(sc: MapScene, edge_pts, spacing: float, placed: list, max_add: int = 8):
    if len(edge_pts) < 2:
        return 0
    cum = [0.0]
    for i in range(1, len(edge_pts)):
        cum.append(cum[-1] + math.hypot(edge_pts[i][0] - edge_pts[i - 1][0], edge_pts[i][1] - edge_pts[i - 1][1]))
    total = cum[-1]
    if total < 12.0:
        return 0
    n_st = max(1, int(total / spacing))
    added = 0
    for k in range(n_st + 1):
        if added >= max_add:
            break
        s_t = k * total / max(1, n_st)
        for i in range(len(edge_pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(edge_pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                x = edge_pts[i][0] + (edge_pts[i + 1][0] - edge_pts[i][0]) * t
                z = edge_pts[i][1] + (edge_pts[i + 1][1] - edge_pts[i][1]) * t
                # try center then slight outward offset 0.45m
                for cand in ((x, z), (x + 0.45, z), (x - 0.45, z), (x, z + 0.45), (x, z - 0.45)):
                    if _safe_lamp_station(sc, cand[0], cand[1], placed):
                        added += 1
                        break
                break
    return added


def _safe_tree(sc: MapScene, wx: float, wz: float, placed_all: list, min_sep: float = 7.0, min_bld_d: float = 1.0) -> bool:
    if sc.is_asphalt(wx, wz):
        return False
    for r in (1.0, 2.2):
        for k in range(6):
            ang = k * math.pi / 3.0
            if sc.is_asphalt(wx + math.cos(ang) * r, wz + math.sin(ang) * r):
                return False
    if _pt_in_any_building(sc, wx, wz, pad=min_bld_d):
        return False
    if any(math.hypot(wx - px, wz - pz) < min_sep for px, pz in placed_all):
        return False
    return True


def _add_tree_checked(sc: MapScene, wx: float, wz: float, species: str, scale: float, yaw: float, placed_all: list) -> bool:
    if not _safe_tree(sc, wx, wz, placed_all, min_sep=7.0, min_bld_d=1.0):
        return False
    try:
        sc.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw)
        placed_all.append((wx, wz))
        return True
    except Exception:
        return False


def _safe_hedge(sc: MapScene, pts, seed: int, height: float = 1.10, width: float = 0.66, placed_all=None):
    if len(pts) < 2:
        return False
    lat = 0.5 * float(width) + 0.55
    end_pad = 0.50
    # Terrain-flatness guard: reject hedges on steep cross-slopes so bbox fsb_min never drops >0.05m below leaves
    gys = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        for t in (0.0, 0.5, 1.0):
            x = ax + dx * t
            z = az + dz * t
            for o in (-lat, 0.0, lat):
                try:
                    gys.append(float(tm.sample_ground_y(sc.fsb, x + nx * o, z + nz * o)))
                except Exception:
                    gys.append(float(sc.ground_y(x + nx * o, z + nz * o)))
    if gys and (max(gys) - min(gys)) > 0.14:
        return False
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.3:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n = max(2, int(math.ceil(L / 0.6)) + 1)
        for k in range(n):
            t = k / float(n - 1)
            x = ax + dx * t
            z = az + dz * t
            cap = (-end_pad if (i == 0 and k == 0) else (end_pad if (i == len(pts) - 2 and k == n - 1) else 0.0))
            cx_ = x + ux * cap
            cz_ = z + uz * cap
            if _pt_in_any_building(sc, cx_, cz_, pad=1.2):
                return False
            for o in (-lat, -0.45 * lat, 0.0, 0.45 * lat, lat):
                if sc.is_asphalt(cx_ + nx * o, cz_ + nz * o):
                    return False
    try:
        sc.add_hedge(pts, height=height, width=width, style="privet_trimmed", seed=seed)
        if placed_all is not None:
            for p in pts:
                placed_all.append((p[0], p[1]))
        return True
    except Exception:
        return False


def _safe_planter(sc: MapScene, wx: float, wz: float, seed: int = 42) -> bool:
    if not _ring_clear(sc, wx, wz, 1.35):
        return False
    hs = [sc.ground_y(wx, wz)]
    for r in (0.8, 1.4):
        for k in range(8):
            a = k * math.pi / 4.0
            hs.append(sc.ground_y(wx + r * math.cos(a), wz + r * math.sin(a)))
    if max(hs) - min(hs) > 0.18:
        return False
    base_y = min(hs) - 0.08
    try:
        furniture_de.add_hex_concrete_planter(sc, (wx, wz), yaw=0.0, base_y=base_y, with_shrub=True, seed=seed, add_collider=False)
        return True
    except Exception:
        return False


def _safe_bench(sc: MapScene, wx: float, wz: float, yaw: float = 0.0) -> bool:
    if not _ring_clear(sc, wx, wz, 1.35):
        return False
    try:
        furniture_de.add_german_park_bench(sc, (wx, wz), yaw=yaw, length=1.8, add_collider=False)
        return True
    except Exception:
        return False


def _safe_bollard(sc: MapScene, wx: float, wz: float) -> bool:
    if not _ring_clear(sc, wx, wz, 0.55):
        return False
    try:
        furniture_de.add_stvo_bollard(sc, (wx, wz), yaw=0.0, style="drop_post", add_collider=False)
        return True
    except Exception:
        return False


def _safe_pylon(sc: MapScene, wx: float, wz: float, yaw: float = 0.0) -> bool:
    if not _ring_clear(sc, wx, wz, 0.9):
        return False
    try:
        furniture_de.add_nvv_stop_pylon(sc, (wx, wz), yaw=yaw, add_collider=False)
        return True
    except Exception:
        return False


def _safe_shelter(sc: MapScene, wx: float, wz: float, yaw: float = 0.0) -> bool:
    # Check rotated shelter footprint 6.4 x 2.4m clear of asphalt & buildings
    r = yaw
    c, s = math.cos(r), math.sin(r)
    for u in (-3.1, -1.5, 0.0, 1.5, 3.1):
        for v in (-1.15, 0.0, 1.15):
            px = wx + u * c - v * s
            pz = wz + u * s + v * c
            if sc.is_asphalt(px, pz) or _pt_in_any_building(sc, px, pz, pad=0.2):
                return False
    try:
        sc.add_bus_shelter((wx, wz), yaw=yaw, bays=2, style="de_glass_dark")
        return True
    except Exception:
        return False


def _safe_prop_small(sc: MapScene, wx: float, wz: float, fn, radius: float = 0.9) -> bool:
    if not _ring_clear(sc, wx, wz, radius):
        return False
    try:
        fn(sc, (wx, wz))
        return True
    except Exception:
        return False


def _safe_stvo_sign(sc: MapScene, wx: float, wz: float, yaw_deg: float, code: str) -> bool:
    if not _ring_clear(sc, wx, wz, 0.65):
        return False
    try:
        sc.add_stvo_sign((wx, wz), yaw_math(yaw_deg), code=code, height=2.2)
        return True
    except Exception:
        return False


def yaw_math(deg):
    return math.radians(float(deg))


def _add_car_spot(sc: MapScene, wx: float, wz: float, yaw_deg: float, style: str, color, placed_cars: list, hedge_segs=None) -> bool:
    if any(math.hypot(wx - px, wz - pz) < 4.8 for px, pz in placed_cars):
        return False
    if hedge_segs and _dist_to_polylines(wx, wz, hedge_segs) < 2.8:
        return False
    if not _car_ok_spot(sc, wx, wz, yaw_deg, style=style, pad=0.22):
        return False
    gy = tm.footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=1.7)
    try:
        sc.add_parked_car((wx, wz), float(yaw_deg), style=style, color=color, base_y_override=gy)
        placed_cars.append((wx, wz))
        return True
    except Exception:
        return False


CAR_DIM = {"sedan": (4.46, 1.78, 0.15), "wagon": (4.62, 1.80, 0.16), "van": (4.95, 1.92, 0.19)}


def _car_ok_spot(sc: MapScene, wx: float, wz: float, yaw_deg: float, style: str = "sedan", pad: float = 0.22, sw_lines=None) -> bool:
    """Exact collision-only clearance for parked car (body + mirrors + 0.22m pad + verify 3x3 grid)."""
    L, W, mx = CAR_DIM.get(style, CAR_DIM["sedan"])
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    hw = W * 0.5 + mx + pad
    hl = L * 0.5 + pad
    nu = max(2, int(round(2 * hl / 0.5)))
    nv = max(2, int(round(2 * hw / 0.4)))
    for i in range(nu + 1):
        u = -hl + 2 * hl * i / nu
        for j in range(nv + 1):
            v = -hw + 2 * hw * j / nv
            px = wx + u * c - v * s
            pz = wz - (u * s + v * c)
            if sc.is_asphalt(px, pz) or _pt_in_any_building(sc, px, pz, 0.20):
                return False
    # Exact audit verify_scene collision grid (box yawDeg = yaw + 90, L, W)
    rad_b = math.radians(yaw_deg + 90.0)
    cb, sb = math.cos(rad_b), math.sin(rad_b)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            qx = wx + su * L * cb - sv * W * sb
            qz = wz + su * L * sb + sv * W * cb
            if sc.is_asphalt(qx, qz):
                return False
    if _pt_in_any_building(sc, wx, wz, 0.25):
        return False
    # slope check (car sits flush on local ground)
    ys = []
    for u in (-2.3, -1.2, 0.0, 1.2, 2.3):
        for v in (-0.9, 0.0, 0.9):
            ys.append(float(sc.fsb.hgt_at(wx + u * c - v * s, wz - (u * s + v * c))))
    if max(ys) - min(ys) > 0.35:
        return False
    if sw_lines:
        for pl in sw_lines:
            for i in range(len(pl) - 1):
                ax, az = pl[i]
                bx, bz = pl[i + 1]
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / max(1e-9, L2)))
                if math.hypot(wx - (ax + dx * t), wz - (az + dz * t)) < 3.30:
                    return False
    return True


def _find_lot_car_spots(sc: MapScene, osm_amenities, rect, sw_lines=None):
    """Find exact-clear parked-car spots inside OSM parking lots clipped to block rect (0.22m pad)."""
    x0, x1, z0, z1 = rect
    spots = []
    for a in osm_amenities:
        if a.get("amenity") != "parking":
            continue
        gw = a.get("geometry_world") or []
        if len(gw) < 4:
            continue
        xs = [q[0] for q in gw]
        zs = [q[1] for q in gw]
        if max(xs) < x0 + 2.5 or min(xs) > x1 - 2.5 or max(zs) < z0 + 2.5 or min(zs) > z1 - 2.5:
            continue
        yaws = set()
        for i in range(len(gw) - 1):
            ax, az = gw[i]
            bx, bz = gw[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L > 3.5:
                yaws.add(round(math.degrees(math.atan2(bz - az, bx - ax)) % 180 / 15) * 15)
        yaws = list(yaws) + [0, 90, 45, 135, 30, 60, 120, 150]
        gx0, gx1 = max(x0 + 2.5, min(xs)), min(x1 - 2.5, max(xs))
        gz0, gz1 = max(z0 + 2.5, min(zs)), min(z1 - 2.5, max(zs))
        if gx1 - gx0 < 2.4 or gz1 - gz0 < 2.4:
            continue
        gx = gx0 + 1.8
        while gx <= gx1 - 1.8:
            gz = gz0 + 1.8
            while gz <= gz1 - 1.8:
                if _dist_pt_poly(gx, gz, gw) < 0.1:
                    for yw in yaws:
                        if _car_ok_spot(sc, gx, gz, yw, style="sedan", pad=0.22, sw_lines=sw_lines):
                            spots.append((round(gx, 2), round(gz, 2), float(yw)))
                            break
                gz += 2.3
            gx += 2.5
    return spots


def _find_curb_car_spots(sc: MapScene, roads_info, rect, sw_lines=None):
    """Scan quiet road edges for clear on-street parking pockets."""
    x0, x1, z0, z1 = rect
    spots = []
    for r in roads_info:
        if r.get("length_m", 0) < 12.0 or r.get("width_m", 0) > 16.0:
            continue
        cpts = [(p[0], p[2]) for p in r["pts"]]
        dense = _resample_polyline(cpts, 2.8)
        if len(dense) < 4:
            continue
        nrm = _poly_normals(dense)
        for side in (1, -1):
            for i in range(1, len(dense) - 1):
                x, z = dense[i]
                if not (x0 + 4.0 <= x <= x1 - 4.0 and z0 + 4.0 <= z <= z1 - 4.0):
                    continue
                nx, nz = nrm[i][0] * side, nrm[i][1] * side
                d = 0.0
                d_asph = None
                hit = False
                while d < float(r.get("width_m", 6.0)) * 0.5 + 3.2:
                    if sc.is_asphalt(x + nx * d, z + nz * d):
                        d_asph = d
                        hit = True
                    elif hit:
                        break
                    d += 0.25
                if d_asph is None:
                    continue
                px, pz = x + nx * (d_asph + 1.30), z + nz * (d_asph + 1.30)
                tx, tz = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
                yaw_road = math.degrees(math.atan2(tz, tx))
                placed_c = False
                for d_off in (0.0, 0.30, 0.60, 0.95):
                    for yw in (yaw_road, yaw_road + 180.0, yaw_road + 15.0, yaw_road - 15.0):
                        qx_c, qz_c = px + nx * d_off, pz + nz * d_off
                        if _car_ok_spot(sc, qx_c, qz_c, yw, style="sedan", pad=0.20, sw_lines=sw_lines):
                            spots.append((round(qx_c, 2), round(qz_c, 2), float(yw)))
                            placed_c = True
                            break
                    if placed_c:
                        break
    return spots


def _dist_to_polylines(x: float, z: float, lines) -> float:
    best = 1e9
    for pl in (lines or []):
        for i in range(len(pl) - 1):
            ax, az = pl[i]
            bx, bz = pl[i + 1]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / max(1e-9, L2)))
            d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
            if d < best:
                best = d
    return best


def _add_churchyard_wall(sc: MapScene, cx: float, cz: float, radius: float = 16.8, height: float = 0.92, n_seg: int = 40, gate_angles=None):
    """Low sandstone churchyard ring wall (0.34m thick) with piers, optional gate opening(s), grounded to terrain."""
    n = n_seg
    gates = list(gate_angles or [])
    ring = []
    for i in range(n + 1):
        a = 2.0 * math.pi * i / n
        ring.append((cx + math.cos(a) * radius, cz + math.sin(a) * radius))
    # Which segments are open gates?
    gate_segs = set()
    if gates:
        for gi in range(n):
            a_mid = 2.0 * math.pi * (gi + 0.5) / n
            for ga in gates:
                d_ang = abs((a_mid - ga + math.pi) % (2 * math.pi) - math.pi)
                if d_ang < (2.0 * math.pi / n) * 0.62:
                    gate_segs.add(gi)
    for i in range(n):
        if i in gate_segs:
            continue
        for k in range(3):
            t = k / 2.0
            px = ring[i][0] + (ring[i + 1][0] - ring[i][0]) * t
            pz = ring[i][1] + (ring[i + 1][1] - ring[i][1]) * t
            if sc.is_asphalt(px, pz) or _pt_in_any_building(sc, px, pz, 0.6):
                return 0
    thick = 0.34
    for i in range(n):
        if i in gate_segs:
            continue
        ax, az = ring[i]
        bx, bz = ring[i + 1]
        dx, dz = bx - ax, bz - az
        seg_len = math.hypot(dx, dz)
        if seg_len < 0.05:
            continue
        ux, uz = dx / seg_len, dz / seg_len
        nx, nz = -uz, ux  # inward normal
        ox, oz = -nx * thick, -nz * thick  # outward offset
        ga = float(sc.fsb.surface_y(ax, az, mode="max_ground"))
        gb = float(sc.fsb.surface_y(bx, bz, mode="max_ground"))
        ba, bb = ga - 0.4, gb - 0.4
        ta, tb = ga + height, gb + height
        # inner face (on ring line, facing inward +n)
        _add_world_quad(sc, [(ax, ba, az), (bx, bb, bz), (bx, tb, bz), (ax, ta, az)],
                        "stone_wall_de", expect_n=(nx, 0.0, nz), uv_scale=1.5)
        # outer face (offset outward, facing -n)
        _add_world_quad(sc, [(ax + ox, ba, az + oz), (bx + ox, bb, bz + oz), (bx + ox, tb, bz + oz), (ax + ox, ta, az + oz)],
                        "stone_wall_de", expect_n=(-nx, 0.0, -nz), uv_scale=1.5)
        # top cap
        _add_world_quad(sc, [(ax, ta, az), (bx, tb, bz), (bx + ox, tb, bz + oz), (ax + ox, ta, az + oz)],
                        "stone_wall_de", force_up=True, uv_scale=1.5)
        # mortar pier every 4 segments (centered on wall thickness)
        if i % 4 == 0:
            pcx, pcz = ax + ox * 0.5, az + oz * 0.5
            _add_oriented_box(sc, pcx, 0.5 * ((ga - 0.4) + (ga + height + 0.24)), pcz,
                              math.atan2(uz, ux), 0.54, height + 0.64, 0.54, "stone_wall_de")
    # Gate piers flanking any gate opening
    for gi in sorted(gate_segs):
        for end_i in (gi, (gi + 1) % n):
            ax, az = ring[end_i]
            # tangent direction of ring at point
            px_t, pz_t = ax - cx, az - cz
            tl = math.hypot(px_t, pz_t) or 1.0
            ux_g, uz_g = px_t / tl, pz_t / tl
            pcx, pcz = ax - ux_g * 0.20, az - uz_g * 0.20
            ga = float(sc.fsb.surface_y(pcx, pcz, mode="max_ground"))
            _add_oriented_box(sc, pcx, ga + 0.85, pcz, math.atan2(uz_g, ux_g), 0.62, 2.15, 0.62, "stone_wall_de")
            _add_oriented_box(sc, pcx, ga + 1.98, pcz, math.atan2(uz_g, ux_g), 0.72, 0.14, 0.72, "ConcreteLightDE")
            _add_oriented_box(sc, pcx, ga + 2.16, pcz, math.atan2(uz_g, ux_g), 0.36, 0.26, 0.36, "stone_wall_de")
    return n - len(gate_segs)


def _add_paved_walkway(sc: MapScene, ax: float, az: float, bx: float, bz: float, width: float = 1.85, mat: str = "StoneFlagDE", step: float = 0.95):
    """Terrain-conforming paved stone churchyard/garden walkway with buried edge skirts (no levitation)."""
    L = math.hypot(bx - ax, bz - az)
    if L < 1.5:
        return False
    ux, uz = (bx - ax) / L, (bz - az) / L
    nx, nz = -uz, ux
    # Verify centerline clear of asphalt & buildings
    ns = max(2, int(math.ceil(L / step)))
    for k in range(ns + 1):
        t = k / float(ns)
        px, pz = ax + (bx - ax) * t, az + (bz - az) * t
        for o in (-width * 0.5, 0.0, width * 0.5):
            qx, qz = px + nx * o, pz + nz * o
            if sc.is_asphalt(qx, qz) or _pt_in_any_building(sc, qx, qz, 0.28):
                return False
    hw = width * 0.5
    rows = []
    for k in range(ns + 1):
        t = k / float(ns)
        px, pz = ax + (bx - ax) * t, az + (bz - az) * t
        gL = float(sc.fsb.surface_y(px - nx * hw, pz - nz * hw, mode="max_ground"))
        gR = float(sc.fsb.surface_y(px + nx * hw, pz + nz * hw, mode="max_ground"))
        gC = float(sc.fsb.surface_y(px, pz, mode="max_ground"))
        # raise walkway slightly above local ground with subtle crown, buried side skirts
        yL = max(gL, gC * 0.5 + gL * 0.5) + 0.035
        yR = max(gR, gC * 0.5 + gR * 0.5) + 0.035
        yL_b = gL - 0.28
        yR_b = gR - 0.28
        rows.append([
            sc.mesh.add_vert(*sc.to_local(px - nx * hw, yL, pz - nz * hw)),
            sc.mesh.add_vert(*sc.to_local(px + nx * hw, yR, pz + nz * hw)),
            sc.mesh.add_vert(*sc.to_local(px - nx * hw, yL_b, pz - nz * hw)),
            sc.mesh.add_vert(*sc.to_local(px + nx * hw, yR_b, pz + nz * hw)),
        ])
    for k in range(ns):
        a, b = rows[k], rows[k + 1]
        # top deck strip
        _add_quad_idx(sc, a[0], b[0], b[1], a[1], mat, (0.0, 1.0, 0.0), uv_scale=1.2)
        # left & right skirts
        _add_quad_idx(sc, a[2], b[2], b[0], a[0], mat, (-nx, 0.0, -nz), uv_scale=1.2)
        _add_quad_idx(sc, a[1], b[1], b[3], a[3], mat, (nx, 0.0, nz), uv_scale=1.2)
    # End caps
    for end_i, ds in ((0, -1.0), (ns, 1.0)):
        s = rows[end_i]
        _add_quad_idx(sc, s[0], s[1], s[3], s[2], mat, (ux * ds, 0.0, uz * ds), uv_scale=1.2)
    return True


def _add_garden_wall_seg(sc: MapScene, ax: float, az: float, bx: float, bz: float,
                         height: float = 0.72, thick: float = 0.24, mat: str = "stone_wall_de"):
    """Low front-garden stone wall segment grounded to local terrain."""
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1.2:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    ga = float(sc.fsb.surface_y(ax, az, mode="max_ground"))
    gb = float(sc.fsb.surface_y(bx, bz, mode="max_ground"))
    ba, bb = ga - 0.40, gb - 0.40
    ta, tb = ga + height, gb + height
    ht = thick * 0.5
    # outer (+n) and inner (-n) faces
    _add_world_quad(sc, [(ax + nx * ht, ba, az + nz * ht), (bx + nx * ht, bb, bz + nz * ht),
                         (bx + nx * ht, tb, bz + nz * ht), (ax + nx * ht, ta, az + nz * ht)],
                    mat, expect_n=(nx, 0.0, nz), uv_scale=1.5)
    _add_world_quad(sc, [(ax - nx * ht, ba, az - nz * ht), (bx - nx * ht, bb, bz - nz * ht),
                         (bx - nx * ht, tb, bz - nz * ht), (ax - nx * ht, ta, az - nz * ht)],
                    mat, expect_n=(-nx, 0.0, -nz), uv_scale=1.5)
    # top cap + end caps
    _add_world_quad(sc, [(ax - nx * ht, ta, az - nz * ht), (ax + nx * ht, ta, az + nz * ht),
                         (bx + nx * ht, tb, bz + nz * ht), (bx - nx * ht, tb, bz - nz * ht)],
                    mat, force_up=True, uv_scale=1.5)
    _add_world_quad(sc, [(ax - nx * ht, ba, az - nz * ht), (ax + nx * ht, ba, az + nz * ht),
                         (ax + nx * ht, ta, az + nz * ht), (ax - nx * ht, ta, az - nz * ht)],
                    mat, expect_n=(-ux, 0.0, -uz), uv_scale=1.5)
    _add_world_quad(sc, [(bx - nx * ht, bb, bz - nz * ht), (bx + nx * ht, bb, bz + nz * ht),
                         (bx + nx * ht, tb, bz + nz * ht), (bx - nx * ht, tb, bz - nz * ht)],
                    mat, expect_n=(ux, 0.0, uz), uv_scale=1.5)
    return True


def _church_gate_segs(cx: float, cz: float, gate_angles, n_seg: int = 40):
    segs = set()
    for gi in range(n_seg):
        a_mid = 2.0 * math.pi * (gi + 0.5) / n_seg
        for ga in (gate_angles or []):
            d_ang = abs((a_mid - ga + math.pi) % (2 * math.pi) - math.pi)
            if d_ang < (2.0 * math.pi / n_seg) * 0.62:
                segs.add(gi)
    return segs


def _wall_collider_segments(sc: MapScene, cx: float, cz: float, radius: float, n_seg: int = 40, gate_segs=None):
    gskip = set(gate_segs or ())
    for i in range(n_seg):
        if i in gskip:
            continue
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        ax, az = cx + math.cos(a0) * radius, cz + math.sin(a0) * radius
        bx, bz = cx + math.cos(a1) * radius, cz + math.sin(a1) * radius
        dx, dz = bx - ax, bz - az
        ln = math.hypot(dx, dz)
        if ln < 0.05:
            continue
        ux, uz = dx / ln, dz / ln
        nx, nz = -uz, ux
        pcx, pcz = 0.5 * (ax + bx) - nx * 0.17, 0.5 * (az + bz) - nz * 0.17
        yaw = math.degrees(math.atan2(uz, ux))
        g = float(sc.fsb.surface_y(pcx, pcz, mode="max_ground"))
        try:
            sc.register_collision_box(f"{sc.name}_cy_wall_{i:02d}", "wall", pcx, pcz,
                                      round(ln, 2), 0.44, yaw, g, 0.95)
        except Exception:
            pass


def _add_info_board(sc: MapScene, wx: float, wz: float, yaw_rad: float, text: str,
                    width: float = 2.0, height: float = 0.46, center_y_off: float = 2.18,
                    n_posts: int = 2, post_h: float = 2.55, add_collider: bool = True):
    """Grounded station/info sign board with 1 or 2 galvanized posts and double-sided sign texture."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    t_x, t_z = c, s
    n_x, n_z = -s, c
    post_off = (width * 0.5 - 0.28) if n_posts >= 2 else 0.0
    check_pts = [(wx - t_x * post_off, wz - t_z * post_off), (wx + t_x * post_off, wz + t_z * post_off), (wx, wz)]
    gs = []
    for px, pz in check_pts:
        try:
            gs.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
        except Exception:
            gs.append(float(sc.fsb.hgt_at(px, pz)))
    gmin = min(gs)
    yb = gmin - 0.32
    post_xs = (-post_off, post_off) if n_posts >= 2 else (0.0,)
    for su in post_xs:
        _add_world_cyl(sc, wx + t_x * su, wz + t_z * su, yb, gmin + post_h, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    cy = gmin + center_y_off
    _add_oriented_box(sc, wx, cy, wz, yaw_rad, width + 0.06, height + 0.06, 0.07, "DarkMetalFrameDE")
    try:
        sign_key = sc.mat_bank.make_shop_sign_tex(text[:22], bg_rgb=(22, 60, 128), fg_rgb=(250, 250, 248))
    except Exception:
        sign_key = "RM_zebra_stripe"
    for sgn in (1.0, -1.0):
        off = sgn * 0.042
        # front (+n) runs left->right along +tangent; back (-n) runs along -tangent
        if sgn > 0:
            p0 = (wx - t_x * width * 0.5 + n_x * off, cy - height * 0.5, wz - t_z * width * 0.5 + n_z * off)
            p1 = (wx + t_x * width * 0.5 + n_x * off, cy - height * 0.5, wz + t_z * width * 0.5 + n_z * off)
            p2 = (wx + t_x * width * 0.5 + n_x * off, cy + height * 0.5, wz + t_z * width * 0.5 + n_z * off)
            p3 = (wx - t_x * width * 0.5 + n_x * off, cy + height * 0.5, wz - t_z * width * 0.5 + n_z * off)
        else:
            p0 = (wx + t_x * width * 0.5 + n_x * off, cy - height * 0.5, wz + t_z * width * 0.5 + n_z * off)
            p1 = (wx - t_x * width * 0.5 + n_x * off, cy - height * 0.5, wz - t_z * width * 0.5 + n_z * off)
            p2 = (wx - t_x * width * 0.5 + n_x * off, cy + height * 0.5, wz - t_z * width * 0.5 + n_z * off)
            p3 = (wx + t_x * width * 0.5 + n_x * off, cy + height * 0.5, wz + t_z * width * 0.5 + n_z * off)
        _add_world_quad(sc, [p0, p1, p2, p3], sign_key,
                        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
                        expect_n=(sgn * n_x, 0.0, sgn * n_z), uv_scale=1.0)
    if add_collider:
        try:
            sc.register_collision_box(f"{sc.name}_info_{len(sc.collision_boxes) + 1:02d}", "sign",
                                      wx, wz, width, 0.28, math.degrees(yaw_rad), gmin, post_h)
        except Exception:
            pass
    sc.prop_anchors.append({
        "kind": "info_board",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(yb, 3),
        "bottom_y": round(yb, 3),
        "embed_m": 0.32,
    })


def _place_platform_furniture(sc: MapScene, pl: dict, station_name: str, budget_left_fn=None):
    """Place glass shelter, stop pylon, station name sign and timetable board beside a platform strip."""
    pts = pl["pts"]
    width = float(pl.get("width", 2.4))
    hw = width * 0.5
    nrm = _poly_normals(pts)
    placed = {"shelter": 0, "pylon": 0, "sign": 0, "board": 0}
    if len(pts) < 4:
        return placed
    # candidate indices: center, thirds, quarters
    n_pts = len(pts)
    cand_idxs = []
    for frac in (0.5, 0.35, 0.65, 0.22, 0.78, 0.12, 0.88):
        i = max(1, min(n_pts - 2, int(round(frac * (n_pts - 1)))))
        if i not in cand_idxs:
            cand_idxs.append(i)

    def tangent_yaw(i):
        i0 = max(0, i - 1)
        i1 = min(n_pts - 1, i + 1)
        return math.atan2(pts[i1][1] - pts[i0][1], pts[i1][0] - pts[i0][0])

    skip_shelter = bool(pl.get("skip_shelter", False))

    def try_place(kind, need_room):
        if kind == "shelter" and skip_shelter:
            return False
        if budget_left_fn is not None and budget_left_fn() < need_room:
            return False
        for i in cand_idxs:
            x, z = pts[i]
            nx, nz = nrm[i]
            tyaw = tangent_yaw(i)
            for side in (1.0, -1.0):
                if kind == "sign":
                    offs = (hw + 0.62, hw + 0.95, hw + 1.35)
                elif kind == "board":
                    offs = (hw + 0.95, hw + 1.3, hw + 1.7)
                elif kind == "pylon":
                    offs = (hw + 0.55, hw + 0.85, hw + 1.25)
                else:
                    offs = (hw + 1.55, hw + 1.95, hw + 2.35)
                for off in offs:
                    px = x + nx * side * off
                    pz = z + nz * side * off
                    off_ok = False
                    if kind == "sign":
                        tx, tz = math.cos(tyaw), math.sin(tyaw)
                        if all(_ring_clear(sc, px + tx * su, pz + tz * su, 0.42) for su in (-0.75, 0.0, 0.75)):
                            _add_info_board(sc, px, pz, tyaw, station_name, width=2.0, height=0.46,
                                            center_y_off=2.18, n_posts=2, post_h=2.55, add_collider=True)
                            placed["sign"] += 1
                            off_ok = True
                    elif kind == "board":
                        if _ring_clear(sc, px, pz, 0.55):
                            _add_info_board(sc, px, pz, tyaw, "FAHRPLAN", width=1.25, height=0.36,
                                            center_y_off=1.62, n_posts=1, post_h=1.9, add_collider=False)
                            placed["board"] += 1
                            off_ok = True
                    elif kind == "pylon":
                        if _safe_pylon(sc, px, pz, yaw=tyaw):
                            placed["pylon"] += 1
                            off_ok = True
                    else:
                        if _safe_shelter(sc, px, pz, yaw=tyaw):
                            placed["shelter"] += 1
                            off_ok = True
                    if off_ok:
                        return True
        return False

    try_place("sign", 120)
    try_place("shelter", 520)
    try_place("pylon", 900)
    try_place("board", 80)
    return placed


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def build() -> None:
    global GT_POLY_BBOX, GT_BLD_LIST, COMMERCIAL_CORRIDOR_SEGS
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = gt["sector"].get("tiles") or TILES
    osm = gt.get("osm") or {}
    fsb = gt["fsb"]
    GT_BLD_LIST = gt["buildings"]

    GT_POLY_BBOX = []
    for b in GT_BLD_LIST:
        poly = b.get("polygon_world") or b.get("hull_world") or []
        if len(poly) < 3:
            continue
        pts = [(float(p[0]), float(p[1])) for p in poly]
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        GT_POLY_BBOX.append((min(xs), max(xs), min(zs), max(zs), pts))

    # Attach street names to FSB roads once (use proper (x,z) midpoint)
    osm_streets = osm.get("streets") or []
    COMMERCIAL_CORRIDOR_SEGS = {}
    for st in osm_streets:
        nm = str(st.get("name") or "")
        low = nm.lower()
        if any(k in low for k in ("breitscheid", "teich", "zentgrafen", "hohnemann", "friedrich-ebert", "uffelmann")):
            gw = st.get("geometry_world") or []
            segs = COMMERCIAL_CORRIDOR_SEGS.setdefault(nm, [])
            for i in range(len(gw) - 1):
                segs.append(((float(gw[i][0]), float(gw[i][1])), (float(gw[i + 1][0]), float(gw[i + 1][1]))))
    roads_info = []
    for r in fsb.get("roads", []):
        nm = _corridor_name_for_road([(p[0], p[2]) for p in r["pts"]], osm_streets)
        roads_info.append({
            "edge_id": r.get("edge_id"),
            "road_class": r.get("road_class", ""),
            "width_m": float(r.get("width_m", 6.0)),
            "length_m": float(r.get("length_m", 0.0)),
            "pts": r["pts"],
            "name": nm,
        })

    all_rails = fsb.get("tram_rails") or []
    osm_amenities = osm.get("amenities") or []
    osm_crossings = osm.get("crossings") or []

    # 19 disjoint sub-blocks (all <= 2.14 MiB) strictly tiling bbox [3350,3850] x [-8250,-6950].
    # Cycle 5: per-block v_cap sized to the 2.10-2.13 MiB ceiling, boost=True on blocks with
    # detail headroom (denser 4-sided windows, flowerboxes/shutters, side/rear balconies, roof dormers),
    # tex=256 on roomy blocks, higher sw_max on secondary streets, extended off-asphalt rail lengths.
    subblocks = [
        {"key": "nw_west", "id": "ks064_nw_west",
         "name": "KS-064 NW West Kirchditmold / Hillside & Bussesweg",
         "rect": (3350.0, 3480.0, -7400.0, -6950.0), "sw_max": 500.0, "rail_max": 0.0, "v_cap": 40000,
         "hedges": 9, "cars": 4, "boost": 1, "tex": 256},
        {"key": "nw_orthodox", "id": "ks064_nw_orthodox",
         "name": "KS-064 NW Kirchditmold / Rum.-Orthodoxe Kirche & ESV Jahn",
         "rect": (3480.0, 3600.0, -7400.0, -6950.0), "sw_max": 520.0, "rail_max": 0.0, "v_cap": 39500,
         "hedges": 9, "cars": 5, "boost": 1, "tex": 256},
        {"key": "ne_aschrott_w", "id": "ks064_ne_aschrott_w",
         "name": "KS-064 NE Aschrott Altersheim West / Wintershall & Courtyard",
         "rect": (3600.0, 3690.0, -7400.0, -6950.0), "sw_max": 560.0, "rail_max": 40.0, "v_cap": 39200,
         "hedges": 7, "cars": 5, "boost": 0, "tex": 192},
        {"key": "ne_aschrott_e", "id": "ks064_ne_aschrott_e",
         "name": "KS-064 NE Aschrott East / Haus P, Neustadt & Wintershall",
         "rect": (3690.0, 3755.0, -7400.0, -6950.0), "sw_max": 450.0, "rail_max": 60.0, "v_cap": 39400,
         "hedges": 7, "cars": 4, "boost": 0, "tex": 192},
        {"key": "ne_towers_n", "id": "ks064_ne_towers_n",
         "name": "KS-064 NE Towers North / Hochhauser & Wintershall",
         "rect": (3755.0, 3850.0, -7180.0, -6950.0), "sw_max": 395.0, "rail_max": 80.0, "v_cap": 42400,
         "hedges": 7, "cars": 5, "boost": 0, "tex": 192},
        {"key": "ne_towers_s", "id": "ks064_ne_towers_s",
         "name": "KS-064 NE Towers South / Breitscheidstrasse & Gliwiczweg",
         "rect": (3755.0, 3850.0, -7400.0, -7180.0), "sw_max": 420.0, "rail_max": 80.0, "v_cap": 38000,
         "hedges": 9, "cars": 6, "boost": 2, "tex": 256},
        {"key": "midw_west_n", "id": "ks064_midw_west_n",
         "name": "KS-064 Mid-West North / Aerztehaus, Teichstrasse & Rail Curve",
         "rect": (3350.0, 3500.0, -7750.0, -7600.0), "sw_max": 590.0, "rail_max": 110.0, "v_cap": 37500,
         "hedges": 10, "cars": 5, "boost": 0, "tex": 192},
        {"key": "midw_west_s", "id": "ks064_midw_west_s",
         "name": "KS-064 Mid-West South / Kirchditmold Centre & Teichstrasse Sud",
         "rect": (3350.0, 3500.0, -7600.0, -7400.0), "sw_max": 610.0, "rail_max": 80.0, "v_cap": 38500,
         "hedges": 10, "cars": 5, "boost": 0, "tex": 192},
        {"key": "midw_east", "id": "ks064_midw_east",
         "name": "KS-064 Mid-Central Kirchditmold / Dag-Hammarskjold & Kurve",
         "rect": (3500.0, 3640.0, -7750.0, -7400.0), "sw_max": 480.0, "rail_max": 135.0, "v_cap": 38200,
         "hedges": 9, "cars": 6, "boost": 0, "tex": 192},
        {"key": "mide_breitscheid_w", "id": "ks064_mide_breitscheid_w",
         "name": "KS-064 Mid-East Breitscheid West / Kurve & High-rises",
         "rect": (3640.0, 3755.0, -7750.0, -7400.0), "sw_max": 490.0, "rail_max": 120.0, "v_cap": 37500,
         "hedges": 9, "cars": 6, "boost": 0, "tex": 192},
        {"key": "mide_breitscheid_e", "id": "ks064_mide_breitscheid_e",
         "name": "KS-064 Mid-East Breitscheid East / Breitscheidstrasse",
         "rect": (3755.0, 3850.0, -7750.0, -7400.0), "sw_max": 580.0, "rail_max": 200.0, "v_cap": 39500,
         "hedges": 9, "cars": 5, "boost": 2, "tex": 256},
        {"key": "midw_teichstrasse_w", "id": "ks064_midw_teichstrasse_w",
         "name": "KS-064 Mid-West Teichstrasse West / DRK Rettungswache & S-Bahn N",
         "rect": (3350.0, 3470.0, -7960.0, -7750.0), "sw_max": 580.0, "rail_max": 40.0, "v_cap": 39200,
         "hedges": 9, "cars": 5, "boost": 0, "tex": 192},
        {"key": "midw_teichstrasse_e", "id": "ks064_midw_teichstrasse_e",
         "name": "KS-064 Mid-West Teichstrasse East / Schmerfeldstrasse & Kurve",
         "rect": (3470.0, 3600.0, -7960.0, -7750.0), "sw_max": 370.0, "rail_max": 110.0, "v_cap": 39500,
         "hedges": 8, "cars": 4, "boost": 2, "tex": 256},
        {"key": "mide_uffelmann_n", "id": "ks064_mide_uffelmann_n",
         "name": "KS-064 Mid-East Uffelmann North / Gaertnerei, Brotladen & Tram",
         "rect": (3600.0, 3850.0, -7870.0, -7750.0), "sw_max": 375.0, "rail_max": 90.0, "v_cap": 38900,
         "hedges": 7, "cars": 5, "boost": 0, "tex": 192},
        {"key": "mide_uffelmann_s", "id": "ks064_mide_uffelmann_s",
         "name": "KS-064 Mid-East Uffelmann South / Garden Centres & S-Bahn S",
         "rect": (3600.0, 3850.0, -7960.0, -7870.0), "sw_max": 515.0, "rail_max": 80.0, "v_cap": 40000,
         "hedges": 9, "cars": 5, "boost": 0, "tex": 192},
        {"key": "sw_daspel_w", "id": "ks064_sw_daspel_w",
         "name": "KS-064 SW Daspel West / Kassel-Kirchditmold S-Bahn & mainline",
         "rect": (3350.0, 3480.0, -8250.0, -7960.0), "sw_max": 630.0, "rail_max": 130.0, "v_cap": 37800,
         "hedges": 9, "cars": 5, "boost": 0, "tex": 192},
        {"key": "sw_daspel_e", "id": "ks064_sw_daspel_e",
         "name": "KS-064 SW Daspel East / Kassel-Kirchditmold S-Bahn platforms",
         "rect": (3480.0, 3620.0, -8250.0, -7960.0), "sw_max": 590.0, "rail_max": 110.0, "v_cap": 37500,
         "hedges": 9, "cars": 4, "boost": 0, "tex": 192},
        {"key": "se_daspel_w", "id": "ks064_se_daspel_w",
         "name": "KS-064 SE Daspel West / Zentgrafenstrasse residential & commercial",
         "rect": (3620.0, 3735.0, -8250.0, -7960.0), "sw_max": 680.0, "rail_max": 0.0, "v_cap": 39200,
         "hedges": 9, "cars": 5, "boost": 0, "tex": 192},
        {"key": "se_daspel_e", "id": "ks064_se_daspel_e",
         "name": "KS-064 SE Daspel East / Zentgrafenstrasse Sud & Hohnemann",
         "rect": (3735.0, 3850.0, -8250.0, -7960.0), "sw_max": 600.0, "rail_max": 0.0, "v_cap": 39200,
         "hedges": 9, "cars": 5, "boost": 0, "tex": 192},
    ]

    # Platforms (all 2.4m clear sub-runs) mapped to blocks
    platform_specs = [
        {"blocks": ("midw_west_n",), "name": "Teichstrasse", "station": "TEICHSTRASSE",
         "pts": [(3368.0, -7666.0), (3383.9, -7645.0), (3393.6, -7634.4), (3406.2, -7625.0), (3423.2, -7618.2), (3439.6, -7613.5)], "width": 2.4},
        {"blocks": ("ne_towers_s",), "name": "Breitscheidstrasse_N", "station": "BREITSCHEIDSTRASSE",
         "pts": [(3818.45, -7374.11), (3797.05, -7376.21), (3779.45, -7377.91), (3767.25, -7379.31)], "width": 2.4},
        {"blocks": ("ne_towers_s",), "name": "Breitscheidstrasse_S", "station": "BREITSCHEIDSTRASSE",
         "pts": [(3800.04, -7386.79), (3775.14, -7389.00), (3768.34, -7389.70), (3756.14, -7390.70), (3752.34, -7391.30)], "width": 2.4},
        {"blocks": ("ne_towers_n",), "name": "Wintershall_0", "station": "WINTERSHALL",
         "pts": [(3789.2, -7081.2), (3810.7, -7081.2), (3832.2, -7081.2)], "width": 2.4},
        {"blocks": ("ne_aschrott_e",), "name": "Wintershall_1", "station": "WINTERSHALL",
         "pts": [(3693.4, -7027.6), (3709.3, -7042.2), (3725.0, -7056.2)], "width": 2.4},
        {"blocks": ("sw_daspel_e",), "name": "Kassel-Kirchditmold_p2", "station": "KASSEL-KIRCHDITMOLD",
         "pts": [(3494.0, -8063.3), (3496.4, -8050.5), (3497.6, -8048.2), (3503.4, -8040.0), (3504.5, -8037.8), (3507.2, -8022.3),
                 (3521.6, -7996.0), (3522.8, -7993.8), (3534.5, -7974.5), (3535.6, -7972.3), (3542.3, -7961.7), (3543.5, -7959.5), (3551.5, -7946.7)], "width": 2.4},
        {"blocks": ("sw_daspel_e",), "name": "Kassel-Kirchditmold_p3", "station": "KASSEL-KIRCHDITMOLD",
         "pts": [(3485.7, -8042.7), (3485.3, -8039.6), (3486.5, -8037.4), (3491.1, -8028.5), (3492.4, -8026.4), (3500.6, -8013.9),
                 (3516.5, -7985.6), (3526.5, -7968.3), (3527.8, -7966.1), (3542.5, -7942.9)], "width": 2.4},
    ]

    # Harleshaeuser Kurve tram line 1179: raised Uffelmann stop platforms (2.4m clear sub-runs)
    _r79 = None
    for _r in all_rails:
        try:
            if int(_r.get("rail_idx", -1)) == 1179:
                _r79 = _r
                break
        except Exception:
            pass
    if _r79 is not None:
        _dens79 = _resample_polyline([(float(p[0]), float(p[2])) for p in _r79["pts"]], 2.2)
        _nrm79 = _poly_normals(_dens79)
        for _sgn79, _nm79 in ((1, "Uffelmann_N"), (-1, "Uffelmann_S")):
            _pts79 = [(_dens79[i][0] + _nrm79[i][0] * _sgn79 * 2.6,
                       _dens79[i][1] + _nrm79[i][1] * _sgn79 * 2.6) for i in range(len(_dens79))]
            platform_specs.append({"blocks": ("mide_uffelmann_n",), "name": _nm79,
                                    "station": "UFFELMANN", "pts": _pts79, "width": 2.4})

    hero_names = ("Rumaenisch", "Aschrott", "Uffelmann", "Gaertnerei")
    # Only way/180228327 is skipped: its footprint permanently straddles GM_ASPHALT along western boundary
    skip_ids = {"way/180228327"}

    by_key = {sb["key"]: [] for sb in subblocks}
    for b in GT_BLD_LIST:
        if str(b.get("id", "")) in skip_ids:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        nm = str(b.get("name") or "")
        if any(h in nm for h in hero_names):
            continue
        for sb in subblocks:
            x0, x1, z0, z1 = sb["rect"]
            if x0 <= cx < x1 and z0 <= cz < z1:
                by_key[sb["key"]].append(b)
                break

    for sb in subblocks:
        key = sb["key"]
        lst = by_key[key]
        lst.sort(key=lambda b: (
            0 if (b.get("name") or b.get("shop_name")) else 1,
            0 if float(b.get("height_m") or 0.0) >= 18.0 else 1,
            -(float(b.get("height_m") or 0.0) * float(b.get("area_m2") or 1.0)),
        ))
        by_key[key] = lst

    placed_trees_xz: list[tuple[float, float]] = []
    placed_lamps_xz: list[tuple[float, float]] = []
    placed_cars_xz: list[tuple[float, float]] = []
    placed_hedge_segs: list[list[tuple[float, float]]] = []
    placed_fence_segs: list[list[tuple[float, float]]] = []

    built_specs = []
    for bi, sb in enumerate(subblocks):
        key = sb["key"]
        eid = sb["id"]
        x0, x1, z0, z1 = sb["rect"]
        rect = (x0, x1, z0, z1)
        anc_x = round(0.5 * (x0 + x1), 2)
        anc_z = round(0.5 * (z0 + z1), 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.60 + 110.0, 1)
        v_cap = sb["v_cap"]

        sc = MapScene(name=eid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
        sc._ks_bbox = bbox
        _register_custom_mats(sc, tex_dim=int(sb.get("tex", 192)))
        boost_b = int(sb.get("boost", 0) or 0)
        if key == "ne_towers_s":
            sc._sw_taper_cap = 0.22  # tames retaining-edge spikes on steep Breitscheid/Gilsastr. verges
            sc._sw_widths = (1.75, 1.40, 1.05)  # slightly narrower hillside sidewalks

        def _room(reserve=0):
            return len(sc.mesh.verts) < v_cap - reserve
        def _prop_floor():
            # reserve space for all target cars + small props/lamps/signs so hedges never starve them
            _gres = 1600 if key in {"ne_aschrott_w", "ne_aschrott_e", "ne_towers_n", "ne_towers_s", "mide_breitscheid_e"} else 0
            return int(sb.get("cars", 4)) * 1140 + 2300 + _gres
        car_target_b = int(sb.get("cars", 4))

        # ---------------------------------------------------------------
        # A) Bespoke hero landmarks + churchyard
        # ---------------------------------------------------------------
        built_hero = 0
        church_cx = church_cz = None
        church_gates = [1.443, -0.110] if key == "nw_orthodox" else []
        if key == "nw_orthodox":
            for b in GT_BLD_LIST:
                if "Rumaenisch" in (b.get("name") or ""):
                    if _build_hero_church(sc, b) is not None:
                        built_hero += 1
                    church_cx, church_cz = float(b["cx"]), float(b["cz"])
                    break
        elif key == "ne_aschrott_w":
            built_hero += _build_hero_aschrott(sc)
        elif key == "mide_uffelmann_n":
            for b in GT_BLD_LIST:
                if "Uffelmann" in (b.get("name") or "") or "Gaertnerei" in (b.get("name") or ""):
                    built_hero += _build_hero_uffelmann(sc, b)
                    break
        cy_wall_segs = 0
        if church_cx is not None and _room(2600):
            cy_wall_segs = _add_churchyard_wall(sc, church_cx, church_cz, radius=16.8, height=0.92, n_seg=40, gate_angles=church_gates)
            if cy_wall_segs > 0:
                _gsegs = _church_gate_segs(church_cx, church_cz, church_gates, 40)
                _wall_collider_segments(sc, church_cx, church_cz, 16.8, n_seg=40, gate_segs=_gsegs)
            # Paved stone churchyard walkways from South & East portals to ring-wall gates
            if _room(1200):
                _add_paved_walkway(sc, church_cx + 1.76, church_cz + 13.65, church_cx + 2.12, church_cz + 16.52, width=2.1)
                _add_paved_walkway(sc, church_cx + 9.72, church_cz + 0.90, church_cx + 16.26, church_cz + 0.08, width=1.85)
                # small stone forecourt apron outside South portal
                _add_paved_walkway(sc, church_cx + 1.55, church_cz + 11.90, church_cx + 1.76, church_cz + 13.70, width=3.6)
            # churchyard planters
            for ang_deg, rr in ((180, 14.55), (270, 14.55), (30, 14.55)):
                px_c = church_cx + math.cos(math.radians(ang_deg)) * rr
                pz_c = church_cz + math.sin(math.radians(ang_deg)) * rr
                if _room(700):
                    _safe_planter(sc, px_c, pz_c, seed=710 + ang_deg)

        # ---------------------------------------------------------------
        # B) Continuous smooth sidewalks / granite curbs
        # ---------------------------------------------------------------
        sw_state = _emit_block_sidewalks(sc, rect, roads_info, max_len=sb["sw_max"])
        sw_lines = [s["pts"] for s in sw_state["sidewalks"]]

        # ---------------------------------------------------------------
        # C) Rail corridor & platforms
        # ---------------------------------------------------------------
        rail_stat = _emit_rail_corridor_for_block(sc, rect, all_rails, max_off_len=sb["rail_max"]) if sb["rail_max"] > 0 else {"embedded": 0, "off_runs": 0, "off_len": 0.0}
        my_plats = [ps for ps in platform_specs if key in ps["blocks"]]
        plat_state = {"platforms": []}
        for ps in my_plats:
            sub_state = {"platforms": []}
            _emit_platform_strips_for_block(sc, rect, [ps], state=sub_state)
            for plr in sub_state["platforms"]:
                plr["station"] = ps.get("station", "HALTESTELLE")
                plat_state["platforms"].append(plr)

        v_after_infra = len(sc.mesh.verts)

        # ---------------------------------------------------------------
        # D) Context buildings (all unique footprints; tiny sheds via detailed tiny builder)
        # ---------------------------------------------------------------
        BENCH_BLOCKS = {"nw_west", "nw_orthodox", "ne_aschrott_w", "ne_aschrott_e", "ne_towers_n", "ne_towers_s",
                        "midw_west_n", "midw_west_s", "midw_east", "mide_breitscheid_w", "mide_breitscheid_e",
                        "midw_teichstrasse_w", "midw_teichstrasse_e", "se_daspel_w", "se_daspel_e",
                        "mide_uffelmann_n", "mide_uffelmann_s", "sw_daspel_w", "sw_daspel_e"}
        METER_BLOCKS = {"nw_west", "nw_orthodox", "midw_west_n", "midw_west_s", "ne_towers_s", "mide_breitscheid_w",
                        "mide_breitscheid_e", "se_daspel_e", "midw_teichstrasse_w", "sw_daspel_w", "sw_daspel_e",
                        "mide_uffelmann_n", "mide_uffelmann_s", "midw_east", "ne_aschrott_w", "ne_towers_n", "se_daspel_w"}
        GLASS_BLOCKS = {"nw_west", "nw_orthodox", "ne_aschrott_w", "ne_aschrott_e", "ne_towers_n", "ne_towers_s",
                        "midw_west_n", "midw_west_s", "midw_east", "midw_teichstrasse_w", "midw_teichstrasse_e",
                        "se_daspel_w", "se_daspel_e", "mide_breitscheid_w", "mide_breitscheid_e",
                        "mide_uffelmann_n", "mide_uffelmann_s", "sw_daspel_w", "sw_daspel_e"}
        n_plat_est = sum(1 for _ps in platform_specs if key in _ps["blocks"])
        if key == "midw_teichstrasse_w":
            plat_res = 0
        elif n_plat_est > 0:
            plat_res = 1800 + 1600 * max(0, n_plat_est - 1)
        else:
            plat_res = 0
        hedge_target_r = int(sb.get("hedges", 6))
        extra_car_res = car_target_b * 1140
        glass_res = 1600 if key in {"ne_aschrott_w", "ne_aschrott_e", "ne_towers_n", "ne_towers_s", "mide_breitscheid_e"} else 0
        prop_reserve = (2300 + extra_car_res + hedge_target_r * 560 + glass_res + plat_res
                        + (1400 if key in BENCH_BLOCKS else 0)
                        + (850 if key in METER_BLOCKS else 0)
                        + (1500 if key in GLASS_BLOCKS else 0))
        v_bld_cap = v_cap - prop_reserve
        added = 0
        failed_ids = []
        n_ctx = len(by_key[key])
        for i, b in enumerate(by_key[key]):
            left_budget = v_bld_cap - len(sc.mesh.verts)
            left_n = n_ctx - i
            _cthr = 360 if boost_b >= 2 else (300 if boost_b == 1 else 260)
            compact_now = (left_budget < _cthr * left_n) or (left_budget < 240)
            if compact_now and left_budget < 70:
                failed_ids.append(str(b.get("id", "")))
                continue
            bh = _build_building_v2(sc, b, i, eid, compact=compact_now, boost=boost_b)
            if bh is not None:
                added += 1
            else:
                failed_ids.append(str(b.get("id", "")))
        v_after_blds = len(sc.mesh.verts)

        # ---------------------------------------------------------------
        # E) Crosswalks (RM zebra decals)
        # ---------------------------------------------------------------
        cw_added = 0
        for c in osm_crossings:
            if cw_added >= 3:
                break
            wx, wz = float(c.get("wx", 0.0)), float(c.get("wz", 0.0))
            if not (x0 + 5 <= wx <= x1 - 5 and z0 + 5 <= wz <= z1 - 5):
                continue
            if c.get("crossing") in ("unmarked", None):
                continue
            best = None
            for r in roads_info:
                pts = r["pts"]
                for k in range(len(pts) - 1):
                    ax, az = pts[k][0], pts[k][2]
                    bx, bz = pts[k + 1][0], pts[k + 1][2]
                    dx, dz = bx - ax, bz - az
                    L2 = dx * dx + dz * dz
                    if L2 < 1e-4:
                        continue
                    t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
                    qx, qz = ax + dx * t, az + dz * t
                    d = math.hypot(wx - qx, wz - qz)
                    if best is None or d < best[0]:
                        dl = math.sqrt(L2)
                        best = (d, qx, qz, dx / dl, dz / dl, r["width_m"])
            if best is None or best[0] > 4.5:
                continue
            d, qx, qz, tx, tz, rw = best
            nx, nz = -tz, tx
            half = max(2.4, min(6.2, rw * 0.38))
            if not all(sc.is_asphalt(qx + nx * half * f, qz + nz * half * f) for f in (0.0, 0.35, 0.7)):
                continue
            _add_crosswalk_rm(sc, (qx - nx * half, qz - nz * half), (qx + nx * half, qz + nz * half), width=3.2)
            cw_added += 1

        # ---------------------------------------------------------------
        # F) Platform furniture: glass shelters, pylons, station signs, timetable boards
        # ---------------------------------------------------------------
        plat_furn = {"shelter": 0, "pylon": 0, "sign": 0, "board": 0}
        for pl in plat_state["platforms"]:
            run_len_pl = 0.0
            for _k in range(len(pl["pts"]) - 1):
                run_len_pl += math.hypot(pl["pts"][_k + 1][0] - pl["pts"][_k][0], pl["pts"][_k + 1][1] - pl["pts"][_k][1])
            if run_len_pl < 25.0:
                continue
            # Every platform run >= 25m gets its own glass NVV/KVG shelter, station sign, pylon & timetable board
            pf = _place_platform_furniture(sc, pl, pl.get("station", "HALTESTELLE"), budget_left_fn=lambda: v_cap - len(sc.mesh.verts))
            for k2 in plat_furn:
                plat_furn[k2] += pf.get(k2, 0)

        # ---------------------------------------------------------------
        # G) Hedges (alpha-MASK, clipped lateral clearance; sidewalk/car-safe)
        # ---------------------------------------------------------------
        lat_h = 0.5 * 0.66 + 0.58

        def _hedge_seg_ok(ax, az, bx, bz, width=0.66, check_sw=True):
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 2.6 or L > 5.6:
                return False
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            lat = 0.5 * width + 0.58
            n = max(3, int(L / 0.6) + 1)
            for k in range(n):
                t = k / (n - 1.0)
                x = ax + dx * t
                z = az + dz * t
                cap = (-0.5 if k == 0 else (0.5 if k == n - 1 else 0.0))
                cx_ = x + ux * cap
                cz_ = z + uz * cap
                if _pt_in_any_building(sc, cx_, cz_, 1.15):
                    return False
                for o in (-lat, -lat * 0.5, 0.0, lat * 0.5, lat):
                    qx = cx_ + nx * o
                    qz = cz_ + nz * o
                    if sc.is_asphalt(qx, qz):
                        return False
                    if check_sw and sw_lines and _dist_to_polylines(qx, qz, sw_lines) < 2.30:
                        return False
                if placed_fence_segs and _dist_to_polylines(cx_, cz_, placed_fence_segs) < 1.9:
                    return False
            return True

        hedge_added = 0
        hedge_target = int(sb.get("hedges", 6))
        rng_h = random.Random(67000 + bi * 19)
        # 1) along sidewalk outer edges (3-4 points = ~3.6-4.8m)
        for swo in sw_state["sidewalks"]:
            if hedge_added >= hedge_target or not _room(_prop_floor() + 480):
                break
            out = swo["outer"]
            if len(out) < 8:
                continue
            import math as _m
            onrm = _poly_normals(out)
            # outward normal = side of pts sgn * normal; pick sign that moves away from curb line
            sgn_out = 1.0 if swo.get("side", 1) >= 0 else -1.0
            out_shift = []
            for k in range(len(out)):
                nxo, nzo = onrm[k][0] * sgn_out, onrm[k][1] * sgn_out
                out_shift.append((out[k][0] + nxo * 1.25, out[k][1] + nzo * 1.25))
            cum = [0.0]
            for k in range(1, len(out_shift)):
                cum.append(cum[-1] + _m.hypot(out_shift[k][0] - out_shift[k - 1][0], out_shift[k][1] - out_shift[k - 1][1]))
            total = cum[-1]
            if total < 8.0:
                continue
            for frac in (0.22, 0.62):
                if hedge_added >= hedge_target or not _room(_prop_floor() + 480):
                    break
                s_t = total * frac
                seg = []
                for k in range(len(out_shift)):
                    if s_t - 1e-6 <= cum[k] <= s_t + 3.2:
                        seg.append(out_shift[k])
                if len(seg) < 3:
                    i0 = min(range(len(out_shift)), key=lambda k: abs(cum[k] - s_t))
                    seg = out_shift[i0:i0 + 3]
                if len(seg) < 2:
                    continue
                # check every lateral sample stays off sidewalk: our _hedge_seg_ok checks; pass check_sw=True
                if _hedge_seg_ok(seg[0][0], seg[0][1], seg[-1][0], seg[-1][1], check_sw=True):
                    if _safe_hedge(sc, [seg[0], seg[-1]], seed=800 + bi * 23 + hedge_added, height=1.08, width=0.66):
                        hedge_added += 1
                        placed_hedge_segs.append([seg[0], seg[-1]])
        # 2) random courtyard/garden hedges
        for attempt in range(420):
            if hedge_added >= hedge_target or not _room(_prop_floor() + 480):
                break
            hx = rng_h.uniform(x0 + 4.0, x1 - 9.0)
            hz = rng_h.uniform(z0 + 4.0, z1 - 5.0)
            ang = rng_h.choice([0.0, math.pi * 0.5, rng_h.uniform(0.0, math.pi)])
            hlen = rng_h.uniform(3.0, 4.6)
            p1h = (hx + math.cos(ang) * hlen, hz + math.sin(ang) * hlen)
            if p1h[0] > x1 - 3.0 or p1h[1] > z1 - 3.0 or p1h[0] < x0 + 3.0 or p1h[1] < z0 + 3.0:
                continue
            if not _hedge_seg_ok(hx, hz, p1h[0], p1h[1], check_sw=True):
                continue
            if _safe_hedge(sc, [(hx, hz), p1h], seed=900 + bi * 31 + attempt, height=rng_h.uniform(1.0, 1.22), width=0.66):
                hedge_added += 1
                placed_hedge_segs.append([(hx, hz), p1h])

        # ---------------------------------------------------------------
        # H) Parked cars (OSM lots + curbside pockets, exact 0.25m collision clearance)
        # ---------------------------------------------------------------
        cars_added = 0
        car_target = int(sb.get("cars", 4))
        car_colors = [
            (192, 195, 198), (36, 40, 46), (132, 36, 34), (34, 66, 118),
            (210, 206, 194), (62, 68, 72), (154, 124, 32), (54, 78, 122),
        ]
        car_styles = ["sedan", "wagon", "sedan", "van", "sedan", "wagon"]
        lot_spots = _find_lot_car_spots(sc, osm_amenities, rect, sw_lines=sw_lines)
        curb_spots = _find_curb_car_spots(sc, roads_info, rect, sw_lines=sw_lines)
        rng_c = random.Random(68000 + bi * 29)
        all_spots = lot_spots + curb_spots
        rng_c.shuffle(all_spots)
        for (sx, sz, syaw) in all_spots:
            if cars_added >= car_target or len(sc.mesh.verts) >= v_cap - 2100:
                break
            col = car_colors[(cars_added + bi) % len(car_colors)]
            sty = car_styles[(cars_added + bi) % len(car_styles)]
            if _add_car_spot(sc, sx, sz, syaw, sty, col, placed_cars_xz, hedge_segs=placed_hedge_segs):
                cars_added += 1

        # ---------------------------------------------------------------
        # I) Lamps along sidewalk outer edges + fallback
        # ---------------------------------------------------------------
        lamps_block_pre = len(placed_lamps_xz)
        for swo in sw_state["sidewalks"]:
            if not _room(450):
                break
            _place_lamps_along(sc, swo["outer"], spacing=30.0, placed=placed_lamps_xz, max_add=2)
        if len([1 for px, pz in placed_lamps_xz if x0 <= px <= x1 and z0 <= pz <= z1]) < 8:
            rng_l = random.Random(64000 + bi * 17)
            for _ in range(180):
                if not _room(300):
                    break
                lx = rng_l.uniform(x0 + 5.0, x1 - 5.0)
                lz = rng_l.uniform(z0 + 5.0, z1 - 5.0)
                _safe_lamp_station(sc, lx, lz, placed_lamps_xz)
                cnt_blk = sum(1 for px, pz in placed_lamps_xz if x0 <= px <= x1 and z0 <= pz <= z1)
                if cnt_blk >= 10:
                    break
        lamps_added = sum(1 for px, pz in placed_lamps_xz if x0 <= px <= x1 and z0 <= pz <= z1)

        # ---------------------------------------------------------------
        # J) StVO signs near crossings
        # ---------------------------------------------------------------
        rng_s = random.Random(65000 + bi * 13)
        sign_added = 0
        sign_codes = ["Z205", "Z274-30", "Z350", "H", "Z101", "Z205"]
        for c in osm_crossings:
            if sign_added >= 4 or not _room(250):
                break
            wx, wz = float(c.get("wx", 0.0)), float(c.get("wz", 0.0))
            if not (x0 + 4 <= wx <= x1 - 4 and z0 + 4 <= wz <= z1 - 4):
                continue
            code = sign_codes[(sign_added + bi) % len(sign_codes)]
            for ox, oz in ((2.2, 0.0), (-2.2, 0.0), (0.0, 2.2), (0.0, -2.2), (3.0, 2.0), (-3.0, -2.0)):
                if _safe_stvo_sign(sc, wx + ox, wz + oz, (sign_added * 73 + bi * 31) % 360, code):
                    sign_added += 1
                    break

        # ---------------------------------------------------------------
        # K) Small street furniture: post boxes, planters, bollards, parking meters, benches, glass banks
        # ---------------------------------------------------------------
        cand_pts = []
        for swo in sw_state["sidewalks"]:
            out_pts = swo["outer"]
            for k in range(3, len(out_pts) - 3, max(3, len(out_pts) // 5)):
                cand_pts.append(out_pts[k])
        rng_f = random.Random(66000 + bi * 7)
        for _ in range(44):
            cand_pts.append((rng_f.uniform(x0 + 7.0, x1 - 7.0), rng_f.uniform(z0 + 7.0, z1 - 7.0)))

        # Post box (all blocks if room)
        post_added = 0
        if _room(860):
            for px, pz in cand_pts[:18]:
                if _safe_prop_small(sc, px, pz, lambda s, p: furniture_de.add_deutsche_post_box(s, p, yaw=0.0, add_collider=False), 0.72):
                    post_added += 1
                    break
        # Planters
        plants = 0
        plant_max = 1 if church_cx is not None else 2
        for px, pz in cand_pts:
            if plants >= plant_max or not _room(320):
                break
            if _safe_planter(sc, px, pz, seed=700 + bi * 11 + plants):
                plants += 1
        # Bollards
        bolls = 0
        for px, pz in cand_pts[:16]:
            if bolls >= 1 or not _room(500):
                break
            if _safe_bollard(sc, px + 0.8, pz + 0.4):
                bolls += 1
        # Bench (1 per block where room; churchyard gets priority in nw)
        benches = 0
        if key in BENCH_BLOCKS:
            if church_cx is not None:
                for ang_deg, rr in ((150, 13.8), (210, 13.8)):
                    if benches >= 1 or not _room(1400):
                        break
                    a = math.radians(ang_deg)
                    bx_c = church_cx + math.cos(a) * rr
                    bz_c = church_cz + math.sin(a) * rr
                    if _safe_bench(sc, bx_c, bz_c, yaw=math.radians(90 + ang_deg)):
                        benches += 1
            if benches == 0 and _room(1400):
                for px, pz in cand_pts[::3]:
                    if _safe_bench(sc, px + 0.5, pz - 0.5, yaw=0.3 * bi):
                        benches += 1
                        break
        # Parking meter on selected blocks
        meter_added = 0
        if key in METER_BLOCKS and _room(850):
            for px, pz in cand_pts[2:18]:
                if _safe_prop_small(sc, px, pz, lambda s, p: furniture_de.add_parking_meter_de(s, p, yaw=0.0, add_collider=False), 0.62):
                    meter_added += 1
                    break
        # Glass recycling bank (1-bin igloo where room; selected blocks)
        glass_added = 0
        if key in GLASS_BLOCKS and _room(1550):
            for px, pz in cand_pts[:20]:
                if _safe_prop_small(sc, px, pz,
                                    lambda s, p: furniture_de.add_glass_recycling_bank(s, p, yaw=0.0, bins=("weiss",), add_collider=False),
                                    0.95):
                    glass_added += 1
                    break


        # Front-garden stone walls along sidewalk outer edges (alternating sides/positions)
        fences_added = 0
        fence_cap = 5 if key.startswith("ne_aschrott") else 6
        if _room(240):
            rng_gw = random.Random(71500 + bi * 37)
            for swo in sw_state["sidewalks"]:
                if fences_added >= fence_cap or not _room(110):
                    break
                out = swo["outer"]
                if len(out) < 10:
                    continue
                onrm = _poly_normals(out)
                sgn_out = 1.0 if swo.get("side", 1) >= 0 else -1.0
                for frac in (0.40, 0.80):
                    if fences_added >= fence_cap or not _room(110):
                        break
                    i0 = max(2, min(len(out) - 6, int(frac * len(out))))
                    i1 = min(len(out) - 1, i0 + 3)
                    ax, az = out[i0]
                    bx, bz = out[i1]
                    n0x, n0z = onrm[i0][0] * sgn_out, onrm[i0][1] * sgn_out
                    n1x, n1z = onrm[i1][0] * sgn_out, onrm[i1][1] * sgn_out
                    ax, az = ax + n0x * 1.12, az + n0z * 1.12
                    bx, bz = bx + n1x * 1.12, bz + n1z * 1.12
                    Lg = math.hypot(bx - ax, bz - az)
                    if Lg < 2.6 or Lg > 6.5:
                        continue
                    # clearance along wall: no asphalt/buildings/hedges/cars
                    ux_, uz_ = (bx - ax) / Lg, (bz - az) / Lg
                    nx_, nz_ = -uz_, ux_
                    ok_g = True
                    for kk in range(7):
                        tt = kk / 6.0
                        qx, qz = ax + (bx - ax) * tt, az + (bz - az) * tt
                        if _pt_in_any_building(sc, qx, qz, 0.55):
                            ok_g = False
                            break
                        for off_ in (-0.25, 0.0, 0.25):
                            if sc.is_asphalt(qx + nx_ * off_, qz + nz_ * off_):
                                ok_g = False
                                break
                        if not ok_g:
                            break
                    if not ok_g:
                        continue
                    if placed_hedge_segs and _dist_to_polylines(0.5 * (ax + bx), 0.5 * (az + bz), placed_hedge_segs) < 2.2:
                        continue
                    if placed_cars_xz and any(math.hypot(0.5 * (ax + bx) - px, 0.5 * (az + bz) - pz) < 3.6 for px, pz in placed_cars_xz):
                        continue
                    if _add_garden_wall_seg(sc, ax, az, bx, bz, height=rng_gw.uniform(0.62, 0.82), thick=0.24):
                        fences_added += 1
                        placed_fence_segs.append([(ax, az), (bx, bz)])
        # Bonus hedges if budget remains (denser greening in sparse blocks & ne_aschrott / ne_towers)
        bonus_hedges = 0
        bonus_cap = 6 if key == "ne_towers_s" else (10 if boost_b else 6)
        if _room(3200):
            rng_hb = random.Random(77000 + bi * 41)
            for attempt in range(360):
                if bonus_hedges >= bonus_cap or not _room(1200 + 480):
                    break
                hx = rng_hb.uniform(x0 + 4.0, x1 - 9.0)
                hz = rng_hb.uniform(z0 + 4.0, z1 - 5.0)
                ang = rng_hb.choice([0.0, math.pi * 0.5, rng_hb.uniform(0.0, math.pi)])
                hlen = rng_hb.uniform(3.0, 4.4)
                p1h = (hx + math.cos(ang) * hlen, hz + math.sin(ang) * hlen)
                if p1h[0] > x1 - 3.0 or p1h[1] > z1 - 3.0 or p1h[0] < x0 + 3.0 or p1h[1] < z0 + 3.0:
                    continue
                if not _hedge_seg_ok(hx, hz, p1h[0], p1h[1], check_sw=True):
                    continue
                if _safe_hedge(sc, [(hx, hz), p1h], seed=950 + bi * 43 + attempt, height=rng_hb.uniform(1.0, 1.2), width=0.66):
                    bonus_hedges += 1
                    placed_hedge_segs.append([(hx, hz), p1h])
        hedge_added += bonus_hedges

        # ---------------------------------------------------------------
        # L) Native trees (no GLB cost, global min separation >= 7.0m)
        # ---------------------------------------------------------------
        rng_t = random.Random(69000 + bi * 37)
        trees_added = 0
        tree_target = 40
        tree_species_pool = ["linden", "linden", "oak", "oak", "birch", "conifer", "linden", "oak"]
        grid_pts = []
        for gx_i in range(int((x1 - x0 - 8.0) / 9.0) + 1):
            for gz_i in range(int((z1 - z0 - 8.0) / 9.0) + 1):
                tx = x0 + 4.0 + gx_i * 9.0 + rng_t.uniform(-2.6, 2.6)
                tz = z0 + 4.0 + gz_i * 9.0 + rng_t.uniform(-2.6, 2.6)
                if tx < x0 + 3.0 or tx > x1 - 3.0 or tz < z0 + 3.0 or tz > z1 - 3.0:
                    continue
                grid_pts.append((tx, tz))
        rng_t.shuffle(grid_pts)
        for tx, tz in grid_pts:
            if trees_added >= tree_target:
                break
            sp = tree_species_pool[(trees_added + bi) % len(tree_species_pool)]
            sc_t = round(rng_t.uniform(0.84, 1.18), 2)
            yaw_t = round(rng_t.uniform(0.0, 360.0), 1)
            if _add_tree_checked(sc, tx, tz, sp, sc_t, yaw_t, placed_trees_xz):
                trees_added += 1
        if trees_added < tree_target:
            for _ in range(1200):
                if trees_added >= tree_target:
                    break
                tx = rng_t.uniform(x0 + 3.5, x1 - 3.5)
                tz = rng_t.uniform(z0 + 3.5, z1 - 3.5)
                sp = tree_species_pool[(trees_added + bi) % len(tree_species_pool)]
                sc_t = round(rng_t.uniform(0.84, 1.18), 2)
                yaw_t = round(rng_t.uniform(0.0, 360.0), 1)
                if _add_tree_checked(sc, tx, tz, sp, sc_t, yaw_t, placed_trees_xz):
                    trees_added += 1

        # ---------------------------------------------------------------
        # M) Export GLB <= 2.12 MiB (comfortably below Tier-2 2.50 MiB cap)
        # ---------------------------------------------------------------
        glb_path = os.path.join(OUT_DIR, f"{eid}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{eid}_manifest.json")
        ok, rep = sc.build_and_verify(glb_path, max_mib=2.14, out_manifest_json=manifest_path, raise_on_fail=False)
        print(
            f"[KS-064] {eid}: ok={ok} hero={built_hero} blds={added}/{len(by_key[key])} failed={failed_ids} "
            f"v_infra={v_after_infra} v_blds={v_after_blds} verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} size={rep.get('size_mib')} MiB "
            f"sw={len(sw_state['sidewalks'])}({sw_state['total_len']:.0f}m) plats={len(plat_state['platforms'])} pl_furn={plat_furn} "
            f"lamps={lamps_added} cars={cars_added} hedges={hedge_added} trees={trees_added} cw={cw_added} "
            f"signs={sign_added} post={post_added} plants={plants} bolls={bolls} bench={benches} meter={meter_added} glass={glass_added} fences={fences_added} "
            f"rail={rail_stat} road_hits={rep.get('road_hits')} errors={rep.get('errors')}"
        )
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": sb["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": [{"minX": round(x0, 2), "maxX": round(x1, 2),
                             "minZ": round(z0, 2), "maxZ": round(z1, 2)}],
        })

    print("[KS-064] Registering all 19 sub-block GLBs + native trees atomically...")
    res = kbk.register_sector_scenes(
        SECTOR_ID, built_specs,
        supersedes=gt["sector"].get("existing_landmark_ids", []),
    )
    print("[KS-064] Registration result:", res)


if __name__ == "__main__":
    build()
