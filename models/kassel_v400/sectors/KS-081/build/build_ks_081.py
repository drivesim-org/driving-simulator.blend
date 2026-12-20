#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-081 - Nordstadt West / Wolfhager Strasse Sued (Tier 3)
Cycle 3 builder: 5 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  A. ks081_west_kraftzentrale   (x 5100..5281, z -7900..-7480)
  B. ks081_west_heilhaus_works  (x 5281..5500, z -7900..-7480)
  C. ks081_north_henschel_halls (x 5500..5840, z -7900..-7755)
  D. ks081_mid_rothenditmold    (x 5500..5840, z -7755..-7480)
  E. ks081_east_iee_diakom      (x 5840..6000, z -7900..-7480)

Cycle 3 upgrades:
  - Splits the over-budget west zone on the clean 5275.6..5283.1 gap into
    Kraftzentrale and Heilhaus/Works blocks (5 strictly disjoint GLBs).
  - Unifies the split uLl7 Kraftzentrale complex with an elevated steel-truss
    and insulated steam-pipe bridge spanning service road #39 at y>=172.55
    (>=5.7 m above road asphalt, 0 road hits), plus rooftop boiler-house pipe
    racks, vents and bold high-visibility HENSCHEL WERK / KRAFTZENTRALE
    lettering scaled for the 130 m factory halls.
  - Expands the parked vehicle fleet to 30 flush-seated cars/vans on verified
    flat off-asphalt laybys across all zones, plus concrete loading-dock
    aprons, freestanding dock canopies, yellow dock bumpers, stacked pallets
    and steel shipping containers beside the major Henschel halls.
  - Closes sidewalk gaps with terrain-following beveled granite curb/sidewalk
    segments (subdivided polylines) around the Fraunhofer IEE stop,
    Rothenditmold station edge and the 4-arm junction (junction_curb_01).
  - Deepens brick pilaster / string-course shadow relief, adds parapet coping
    bands on the major halls, and rooftop hatches + brick stacks on smaller
    flat-roofed shells.
"""
import math
import os
import random
import sys

# Load Blender's bundled numpy/PIL before kbk alters sys.path
import numpy as _np_preloaded  # noqa: F401
import PIL as _pil_preloaded  # noqa: F401

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de

SID = "KS-081"
DRY = "--dry" in sys.argv
OUT_DIR = os.path.join(ksh.ASSETS_DIR, "landmarks")

ZONE_A = ("ks081_west_kraftzentrale", (5100.0, 5281.0, -7900.0, -7480.0), "KS-081 West Henschel Kraftzentrale & Yards")
ZONE_B = ("ks081_west_heilhaus_works", (5281.0, 5500.0, -7900.0, -7480.0), "KS-081 West Heilhaus & Works Junction")
ZONE_C = ("ks081_north_henschel_halls", (5500.0, 5840.0, -7900.0, -7755.0), "KS-081 North Henschel Halls & Tower")
ZONE_D = ("ks081_mid_rothenditmold", (5500.0, 5840.0, -7755.0, -7480.0), "KS-081 Mid Rothenditmold & Fraunhofer Stop")
ZONE_E = ("ks081_east_iee_diakom", (5840.0, 6000.0, -7900.0, -7480.0), "KS-081 East Fraunhofer IEE & DIAkom")

# Verified asphalt-clear split wings for uLl7 (FSB service road crosses at z~-7804)
ULL7_NORTH = [(5155.0, -7796.0), (5155.4, -7799.4), (5267.2, -7799.4), (5263.6, -7740.2), (5157.0, -7746.3)]
ULL7_SOUTH = [(5160.0, -7842.0), (5266.0, -7842.0), (5266.0, -7808.0), (5160.0, -7808.0)]

# Malformed or duplicate LoD2/OSM records in sector ground truth (dropped)
DROP_IDS = {
    "Building_DEHE06180000xnf2",
    "Building_DEHE06180000xnfn",
    "Building_DEHE06180000uL0G",
    "Building_DEHE06180000uKXc",
    "Building_DEHE06180000xnLh",
    "Building_DEHE06180000xnm2",
    "Building_DEHE06180000xnfU",
    "Building_DEHE06180000xneR",
    "Building_DEHE06180000xnf9",
}

# Per-zone triangle budgets (keeps each compacted GLB <= 2.20 MiB)
ZONE_TRI_BUDGET = {0: 16500, 1: 16200, 2: 18400, 3: 16200, 4: 16200}


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def _poly_contains(px, pz, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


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


def _poly_area(poly):
    s = 0.0
    n = len(poly)
    for i in range(n):
        x0, z0 = float(poly[i][0]), float(poly[i][1])
        x1, z1 = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def _clean_poly(poly):
    out = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not out or math.hypot(x - out[-1][0], z - out[-1][1]) > 0.55:
            out.append((x, z))
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 0.55:
        out.pop()
    return out


def _pt_in_tri(p, a, b, c):
    def sgn(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = sgn(p, a, b), sgn(p, b, c), sgn(p, c, a)
    neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (neg and pos)


def _simplify_poly(poly, tol):
    pts = list(poly)
    if len(pts) <= 4:
        return pts
    guard = 0
    while len(pts) > 4 and guard < 200:
        guard += 1
        n = len(pts)
        best = None
        for i in range(n):
            a, b, c = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
            d = _dist_point_seg(b[0], b[1], a[0], a[1], c[0], c[1])
            if d > tol:
                continue
            bad = False
            for j, p in enumerate(pts):
                if j in (i, (i - 1) % n, (i + 1) % n):
                    continue
                if _pt_in_tri(p, a, b, c):
                    bad = True
                    break
            if not bad and (best is None or d < best[0]):
                best = (d, i)
        if best is None:
            break
        pts.pop(best[1])
    return pts


def _poly_hits_asphalt(sc, poly, pad=1.35):
    n = len(poly)
    if n < 3:
        return True
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    minx, maxx, minz, maxz = min(xs), max(xs), min(zs), max(zs)
    for i in range(5):
        for j in range(5):
            px = minx + (maxx - minx) * (i + 0.5) / 5.0
            pz = minz + (maxz - minz) * (j + 0.5) / 5.0
            if _poly_contains(px, pz, poly) and sc.is_asphalt(px, pz):
                return True
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.05:
            continue
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = uz, -ux
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        steps = max(2, int(math.ceil(L / 2.5)))
        for k in range(steps + 1):
            t = k / float(steps)
            ex, ez = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            for d in (0.0, pad * 0.5, pad):
                if sc.is_asphalt(ex + nx * d, ez + nz * d):
                    return True
    return False


def _obb_hits_asphalt(sc, poly):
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
    if best is None:
        return False
    _, cx, cz, L, W, yaw = best
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def _shrink_poly_clear(sc, poly_raw, qbbox, pad=1.35):
    poly = _clean_poly(poly_raw)
    if len(poly) < 3:
        return None
    a0 = _poly_area(poly)
    simp = poly
    for tol in (1.4, 2.0, 2.8):
        cand = _simplify_poly(poly, tol)
        if len(cand) >= 3 and _poly_area(cand) >= 0.88 * a0:
            simp = cand
            if len(simp) <= 8:
                break
    poly = simp
    x0, x1, z0, z1 = qbbox
    n = len(poly)
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    for s in (1.0, 0.99, 0.98, 0.965, 0.95, 0.93, 0.90, 0.86, 0.82, 0.77, 0.72, 0.66, 0.60, 0.52):
        cand = [
            (max(x0 + 1.2, min(x1 - 1.2, cx + (p[0] - cx) * s)),
             max(z0 + 1.2, min(z1 - 1.2, cz + (p[1] - cz) * s)))
            for p in poly
        ]
        if _poly_area(cand) < 14.0:
            return None
        if not _poly_hits_asphalt(sc, cand, pad) and not _obb_hits_asphalt(sc, cand):
            return cand
    return None


def _spot_clear(sc, fx, fz, qbbox, bld_polys, clear_r, near_asphalt_r=3.0, slope_max=0.55, margin=9.0):
    x0, x1, z0, z1 = qbbox
    if not (x0 + margin <= fx <= x1 - margin and z0 + margin <= fz <= z1 - margin):
        return False
    for poly in bld_polys:
        if _dist_to_poly(fx, fz, poly) < clear_r + 1.3:
            return False
    if sc.is_asphalt(fx, fz):
        return False
    for ang in range(0, 360, 45):
        r = math.radians(ang)
        for rr in (near_asphalt_r * 0.5, near_asphalt_r):
            if sc.is_asphalt(fx + math.cos(r) * rr, fz + math.sin(r) * rr):
                return False
    fsb = sc.fsb
    try:
        h0 = float(fsb.hgt_at(fx, fz))
        sg = float(fsb.surface_y(fx, fz, mode="max_ground"))
        if abs(sg - h0) > 0.85:
            return False
        ys = [h0]
        for dx, dz in ((2.0, 0.0), (-2.0, 0.0), (0.0, 2.0), (0.0, -2.0)):
            ys.append(float(fsb.hgt_at(fx + dx, fz + dz)))
        if max(ys) - min(ys) > slope_max:
            return False
    except Exception:
        pass
    return True


# ---------------------------------------------------------------------------
# Materials & bespoke geometry primitives
# ---------------------------------------------------------------------------
def ensure_mats(sc):
    mb = sc.mat_bank
    for name, rgb, rough, metal, spec in (
        ("KS081_BrickDarkDE", (0.23, 0.09, 0.07), 0.88, 0.0, 0.15),
        ("KS081_BrickTrimDE", (0.58, 0.42, 0.30), 0.82, 0.0, 0.18),
        ("KS081_ConcreteDarkDE", (0.30, 0.31, 0.32), 0.82, 0.0, 0.18),
        ("KS081_ConcreteLightDE", (0.58, 0.58, 0.56), 0.84, 0.0, 0.18),
        ("KS081_SteelDarkDE", (0.16, 0.17, 0.19), 0.44, 0.72, 0.42),
        ("KS081_MonitorRoofDE", (0.36, 0.37, 0.38), 0.70, 0.15, 0.26),
        ("KS081_SolarDE", (0.06, 0.09, 0.14), 0.28, 0.35, 0.55),
        ("KS081_SignBlueDE", (0.05, 0.18, 0.44), 0.42, 0.10, 0.35),
        ("KS081_RailGalvDE", (0.55, 0.57, 0.60), 0.36, 0.78, 0.45),
        ("KS081_BridgeSteelDE", (0.17, 0.19, 0.21), 0.46, 0.66, 0.42),
        ("KS081_BridgePipeDE", (0.47, 0.49, 0.52), 0.34, 0.58, 0.45),
        ("KS081_BridgeTrimDE", (0.52, 0.40, 0.28), 0.78, 0.10, 0.20),
        ("KS081_BridgeRoofDE", (0.30, 0.32, 0.35), 0.62, 0.28, 0.35),
        ("KS081_DockYellowDE", (0.78, 0.58, 0.06), 0.55, 0.10, 0.25),
        ("KS081_WoodPalletDE", (0.52, 0.40, 0.26), 0.86, 0.0, 0.15),
        ("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.20),
        # Cycle 4: sunlit concrete apron, steel plant cabinet, delivery lorry body & red fleet accent
        ("KS081_ApronConcreteDE", (0.68, 0.66, 0.62), 0.88, 0.0, 0.18),
        ("KS081_CabinetGreenDE", (0.28, 0.37, 0.32), 0.52, 0.38, 0.34),
        ("KS081_TruckBodyDE", (0.82, 0.83, 0.81), 0.44, 0.16, 0.34),
        ("KS081_TruckRedDE", (0.62, 0.15, 0.12), 0.42, 0.24, 0.36),
        ("KS081_RoofDeckDE", (0.115, 0.125, 0.140), 0.90, 0.0, 0.14),
        ("KS081_RoofDeckLightDE", (0.205, 0.215, 0.230), 0.90, 0.0, 0.15),
        ("KS081_SawRoofDE", (0.165, 0.175, 0.190), 0.72, 0.18, 0.24),
        ("KS081_CabinetGreyDE", (0.40, 0.42, 0.43), 0.52, 0.36, 0.32),
        # Cycle 5: concrete plinth for pipe-bridge piers, warning stripe paint, steel boiler stack, fork truck orange
        ("KS081_PlinthConcreteDE", (0.72, 0.71, 0.67), 0.86, 0.0, 0.18),
        ("KS081_WarnStripeDE", (0.86, 0.70, 0.08), 0.58, 0.08, 0.28),
        ("KS081_StackSteelDE", (0.36, 0.38, 0.41), 0.48, 0.42, 0.38),
        ("KS081_ForkOrangeDE", (0.82, 0.42, 0.06), 0.50, 0.22, 0.34),
        # Cycle 6: warm lamp glow for bridge floodlights, dark crate wood
        ("KS081_LampGlowDE", (0.98, 0.95, 0.84), 0.30, 0.0, 0.55),
        ("KS081_CrateWoodDE", (0.58, 0.45, 0.28), 0.86, 0.0, 0.14),
    ):
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)


def add_wbox(sc, x0, x1, z0, z1, y_bot, y_top, mat_name, uv_scale=4.0, skip_bottom=False):
    p0 = sc.to_local(min(x0, x1), min(y_bot, y_top), min(z0, z1))
    p1 = sc.to_local(max(x0, x1), max(y_bot, y_top), max(z0, z1))
    pmin = (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2]))
    pmax = (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2]))
    sc.mesh.add_box_world(pmin, pmax, mat_name, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_wcyl(sc, wx, wz, y_bot, y_top, radius, mat_name, segs=14, cap_top=True):
    lx, ly, lz0 = sc.to_local(wx, y_bot, wz)
    _, _, lz1 = sc.to_local(wx, y_top, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat_name, segs=segs, cap_top=cap_top, cap_bottom=False)


def add_quad_w(sc, pts_w, mat, uv_scale=2.0, expected_n=None, smooth=False):
    """Emit a world-space quad, flipping winding to match expected_n (world X, Y_up, Z)."""
    pts = list(pts_w)
    locs = [sc.to_local(*p) for p in pts]
    if expected_n is not None:
        en = (expected_n[0], -expected_n[2], expected_n[1])
        p0, p1, p2 = locs[0], locs[1], locs[2]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
            locs = [sc.to_local(*p) for p in pts]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=uv_scale, smooth=smooth)


def add_tri_w(sc, a, b, c, mat, uv_scale=2.0, expected_n=None):
    pts = [a, b, c]
    locs = [sc.to_local(*p) for p in pts]
    if expected_n is not None:
        en = (expected_n[0], -expected_n[2], expected_n[1])
        p0, p1, p2 = locs
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [a, c, b]
            locs = [sc.to_local(*p) for p in pts]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    inv = 1.0 / max(0.1, float(uv_scale))
    d01 = math.dist(pts[0], pts[1]) * inv
    d02 = math.dist(pts[0], pts[2]) * inv
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (d01, 0.0), (d02, d01)], smooth=False)


def _face_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def add_face_panel(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_scale=0.5):
    """Face-parallel panel at depth d1, plus top ledge if d1-d0 > 0.16."""
    if u1 - u0 < 0.22 or y1 - y0 < 0.22:
        return
    nx, nz = float(fr["nx"]), float(fr["nz"])
    segs = max(1, int(math.ceil((u1 - u0) / 8.0)))
    for s in range(segs):
        a = u0 + (u1 - u0) * s / segs
        b = u0 + (u1 - u0) * (s + 1) / segs
        add_quad_w(sc, [_face_pt(fr, a, y0, d1), _face_pt(fr, b, y0, d1), _face_pt(fr, b, y1, d1), _face_pt(fr, a, y1, d1)],
                   mat, uv_scale=uv_scale, expected_n=(nx, 0.0, nz))
        if d1 - d0 > 0.16:
            add_quad_w(sc, [_face_pt(fr, a, y1, d0), _face_pt(fr, b, y1, d0), _face_pt(fr, b, y1, d1), _face_pt(fr, a, y1, d1)],
                       mat, uv_scale=uv_scale, expected_n=(0.0, 1.0, 0.0))


def add_face_box(sc, fr, u0, u1, y0, y1, d0, d1, mat, uv_scale=2.0, skip_bottom=False):
    """Projecting box attached to a building face (pilasters, jamb trims, cornices)."""
    if u1 - u0 < 0.05 or y1 - y0 < 0.05 or d1 - d0 < 0.01:
        return
    nx, nz = float(fr["nx"]), float(fr["nz"])
    cx, cz = -nz, nx  # u direction in world XZ
    # front (+n)
    add_quad_w(sc, [_face_pt(fr, u0, y0, d1), _face_pt(fr, u1, y0, d1), _face_pt(fr, u1, y1, d1), _face_pt(fr, u0, y1, d1)],
               mat, uv_scale=uv_scale, expected_n=(nx, 0.0, nz))
    # top (+up)
    add_quad_w(sc, [_face_pt(fr, u0, y1, d0), _face_pt(fr, u1, y1, d0), _face_pt(fr, u1, y1, d1), _face_pt(fr, u0, y1, d1)],
               mat, uv_scale=uv_scale, expected_n=(0.0, 1.0, 0.0))
    if not skip_bottom:
        add_quad_w(sc, [_face_pt(fr, u0, y0, d0), _face_pt(fr, u1, y0, d0), _face_pt(fr, u1, y0, d1), _face_pt(fr, u0, y0, d1)],
                   mat, uv_scale=uv_scale, expected_n=(0.0, -1.0, 0.0))
    # left side (-u)
    add_quad_w(sc, [_face_pt(fr, u0, y0, d0), _face_pt(fr, u0, y1, d0), _face_pt(fr, u0, y1, d1), _face_pt(fr, u0, y0, d1)],
               mat, uv_scale=uv_scale, expected_n=(cx, 0.0, cz))
    # right side (+u)
    add_quad_w(sc, [_face_pt(fr, u1, y0, d0), _face_pt(fr, u1, y1, d0), _face_pt(fr, u1, y1, d1), _face_pt(fr, u1, y0, d1)],
               mat, uv_scale=uv_scale, expected_n=(-cx, 0.0, -cz))


def _canonical_face_items(bh):
    uniq = []
    for k, fr in bh.faces.items():
        if isinstance(k, str) and k.isdigit():
            uniq.append((k, fr))
    uniq.sort(key=lambda kv: -float(kv[1]["L"]))
    return uniq


def _canonical_faces(bh):
    return [fr for _, fr in _canonical_face_items(bh)]


def _box_inside_poly(cx, cz, hx, hz, poly):
    for dx, dz in ((1, 1), (1, -1), (-1, 1), (-1, -1), (0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        if not _poly_contains(cx + dx * hx, cz + dz * hz, poly):
            return False
    return True


def _find_tower_spot(poly, hw, sector_spot=None):
    if sector_spot is not None:
        tx, tz = sector_spot
        if _box_inside_poly(tx, tz, hw, hw, poly):
            return (tx, tz)
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx = sum(xs) / len(xs)
    cz = sum(zs) / len(zs)
    best = None
    if _box_inside_poly(cx, cz, hw, hw, poly):
        best = (cx, cz, 0.0)
    step = max(2.0, hw)
    gx = min(xs) + hw
    while gx <= max(xs) - hw:
        gz = min(zs) + hw
        while gz <= max(zs) - hw:
            if _box_inside_poly(gx, gz, hw, hw, poly):
                n = len(poly)
                ed = min(_dist_point_seg(gx, gz, poly[i][0], poly[i][1], poly[(i + 1) % n][0], poly[(i + 1) % n][1]) for i in range(n))
                if best is None or ed > best[2]:
                    best = (gx, gz, ed)
            gz += step
        gx += step
    if best is not None:
        return (round(best[0], 2), round(best[1], 2))
    return None


def add_lettering_band(sc, bh, text, face_key=None, u_frac=0.5, hm=5.6, y_frac=0.50,
                       bg_rgb=(138, 48, 36), fg_rgb=(246, 240, 228)):
    """Giant painted-brick lettering band spanning a long sunlit industrial wall (aspect 512x96).
    Sits slightly proud of the brick (0.07 m) between window rows with thin dark trim rails."""
    if bh is None:
        return False
    fr = bh.faces.get(str(face_key)) if face_key is not None else None
    if fr is None:
        items = _canonical_face_items(bh)
        if not items:
            return False
        fr = items[0][1]
    L = float(fr["L"])
    yb = float(fr["y_base"])
    yt = float(fr["y_top"])
    H = max(2.0, yt - yb)
    aspect = 512.0 / 96.0
    hm = float(hm)
    wm = hm * aspect
    max_w = max(6.0, L - 2.4)
    if wm > max_w:
        wm = max_w
        hm = wm / aspect
    uc = max(1.2 + wm * 0.5, min(L - 1.2 - wm * 0.5, L * float(u_frac)))
    u0, u1 = uc - wm * 0.5, uc + wm * 0.5
    yc = yb + H * float(y_frac)
    y0 = max(yb + 1.0, min(yt - 0.9 - hm, yc - hm * 0.5))
    y1 = y0 + hm
    try:
        mat = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        mat = "KS081_SignBlueDE"
    # thin dark brick/steel trim rails top & bottom (painted border) + textured band
    for yy0, yy1 in ((y0 - 0.26, y0 - 0.02), (y1 + 0.02, y1 + 0.26)):
        add_quad_w(sc, [_face_pt(fr, u0 - 0.25, yy0, 0.09), _face_pt(fr, u1 + 0.25, yy0, 0.09),
                        _face_pt(fr, u1 + 0.25, yy1, 0.09), _face_pt(fr, u0 - 0.25, yy1, 0.09)],
                   "KS081_SteelDarkDE", uv_scale=1.2, expected_n=(fr["nx"], 0.0, fr["nz"]))
    locs = [sc.to_local(*_face_pt(fr, u0, y0, 0.10)), sc.to_local(*_face_pt(fr, u1, y0, 0.10)),
            sc.to_local(*_face_pt(fr, u1, y1, 0.10)), sc.to_local(*_face_pt(fr, u0, y1, 0.10))]
    nx, nz = float(fr["nx"]), float(fr["nz"])
    p0, p1, p2 = locs[0], locs[1], locs[2]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if fn[0] * nx + fn[1] * (-nz) >= 0.0:
        pts = locs
    else:
        pts, uvs = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=False)
    return True


def add_complex_shell_trim(sc, bh, wall_mat="plaster_cream_de", n_corners_max=10, floor_h=None):
    """Corner pilasters + plinth string band + iron French balcony for complex-hull (5-10 edge) residential shells."""
    if bh is None:
        return
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    n = len(fp)
    if n < 4:
        return
    yb = float(bh.plinth_top_y)
    yt = float(bh.eave_y)
    trim_mat = "KS081_ConcreteLightDE" if "plaster" in wall_mat else "KS081_ConcreteDarkDE"
    pil_mat = "KS081_ConcreteDarkDE" if "plaster" in wall_mat else "KS081_BrickDarkDE"
    # corner pilasters (8-vert shared oriented boxes; buried below ground so never floating)
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    step = max(1, n // max(1, min(n, n_corners_max)))
    for i in range(0, n, step):
        px, pz = fp[i]
        yaw = math.degrees(math.atan2(pz - cz, px - cx)) + 90.0
        _emit_oriented_box_fast(sc, px, pz, yaw, -0.20, 0.20, -0.20, 0.20, yb - 0.78, yt + 0.22, pil_mat, uv_scale=2.0)
    # plinth string band + cornice band on every face
    for fk, fr in _canonical_face_items(bh):
        L = float(fr["L"])
        if L < 2.5:
            continue
        for yy0, yy1, mat in ((yb - 0.08, yb + 0.22, trim_mat), (yt - 0.34, yt - 0.06, trim_mat)):
            add_quad_w(sc, [_face_pt(fr, 0.0, yy0, 0.07), _face_pt(fr, L, yy0, 0.07),
                            _face_pt(fr, L, yy1, 0.07), _face_pt(fr, 0.0, yy1, 0.07)],
                       mat, uv_scale=2.0, expected_n=(fr["nx"], 0.0, fr["nz"]))
            add_quad_w(sc, [_face_pt(fr, 0.0, yy1, 0.0), _face_pt(fr, L, yy1, 0.0),
                            _face_pt(fr, L, yy1, 0.07), _face_pt(fr, 0.0, yy1, 0.07)],
                       mat, uv_scale=2.0, expected_n=(0.0, 1.0, 0.0))
    # iron French balcony on the longest face at first-floor height
    items = _canonical_face_items(bh)
    if items:
        fr = items[0][1]
        L = float(fr["L"])
        h_tot = yt - yb
        if L >= 4.5 and h_tot >= 5.4:
            if floor_h is not None:
                ybal = yb + 1.23 * float(floor_h) - 0.10
            else:
                ybal = yb + min(3.35, h_tot * 0.42)
            ybal = min(yt - 1.18, max(yb + 2.35, ybal))
            u0, u1 = L * 0.36, L * 0.64
            d_out = 0.52
            # deck slab + top rail + 4 vertical bars + 2 side rails
            add_quad_w(sc, [_face_pt(fr, u0, ybal, 0.0), _face_pt(fr, u1, ybal, 0.0),
                            _face_pt(fr, u1, ybal, d_out), _face_pt(fr, u0, ybal, d_out)],
                       "KS081_RailGalvDE", uv_scale=1.5, expected_n=(0.0, 1.0, 0.0))
            add_quad_w(sc, [_face_pt(fr, u0, ybal - 0.10, 0.0), _face_pt(fr, u1, ybal - 0.10, 0.0),
                            _face_pt(fr, u1, ybal - 0.10, d_out), _face_pt(fr, u0, ybal - 0.10, d_out)],
                       "KS081_SteelDarkDE", uv_scale=1.5, expected_n=(0.0, -1.0, 0.0))
            add_quad_w(sc, [_face_pt(fr, u0, ybal + 0.95, d_out), _face_pt(fr, u1, ybal + 0.95, d_out),
                            _face_pt(fr, u1, ybal + 1.04, d_out), _face_pt(fr, u0, ybal + 1.04, d_out)],
                       "KS081_SteelDarkDE", uv_scale=1.2, expected_n=(fr["nx"], 0.0, fr["nz"]))
            nbars = 5
            for k in range(nbars):
                ub = u0 + (u1 - u0) * k / (nbars - 1)
                add_quad_w(sc, [_face_pt(fr, ub - 0.025, ybal, d_out), _face_pt(fr, ub + 0.025, ybal, d_out),
                                _face_pt(fr, ub + 0.025, ybal + 0.98, d_out), _face_pt(fr, ub - 0.025, ybal + 0.98, d_out)],
                           "KS081_SteelDarkDE", uv_scale=1.2, expected_n=(fr["nx"], 0.0, fr["nz"]))
            for ue in (u0, u1):
                add_quad_w(sc, [_face_pt(fr, ue - 0.02, ybal, 0.02), _face_pt(fr, ue + 0.02, ybal, 0.02),
                                _face_pt(fr, ue + 0.02, ybal + 1.0, d_out), _face_pt(fr, ue - 0.02, ybal + 1.0, d_out)],
                           "KS081_SteelDarkDE", uv_scale=1.2, expected_n=(fr["ux"], 0.0, fr["uz"]))
    return True


def add_sign_text_board(sc, bh, text, wm=9.0, hm=None, bg_rgb=(20, 52, 110), fg_rgb=(244, 244, 240), face_key=None):
    """Bold fascia signboard scaled properly to hall length & wall height (512x96 texture aspect)."""
    items = _canonical_face_items(bh)
    if not items:
        return False
    fr = items[0][1]
    if face_key is not None:
        cand = bh.faces.get(str(face_key))
        if cand is not None:
            fr = cand
    L = float(fr["L"])
    yb = float(fr["y_base"])
    yt = float(fr["y_top"])
    avail_h = max(1.2, yt - yb)
    aspect = 512.0 / 96.0
    if hm is None:
        hm = max(1.3, min(4.4, wm * 0.19))
    hm = float(hm)
    hm = min(hm, max(1.2, avail_h * 0.36))
    wm = float(wm)
    wm = min(wm, max(4.0, L - 2.2))
    if hm * aspect > wm:
        hm = wm / aspect
    else:
        wm = hm * aspect
    wm = max(4.0, wm)
    hm = wm / aspect
    sy = min(yt - hm - 0.35, max(yb + 1.8, yb + (yt - yb) * 0.56))
    if sy < yb + 0.6:
        sy = yb + 0.6
    uc = L * 0.5
    try:
        mat = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        mat = "KS081_SignBlueDE"
    frame_mat = "KS081_SteelDarkDE" if int(bg_rgb[2]) < 80 else "KS081_SignBlueDE"
    u0, u1 = uc - wm * 0.5, uc + wm * 0.5
    add_face_box(sc, fr, u0 - 0.16, u1 + 0.16, sy - 0.16, sy + hm + 0.16, 0.02, 0.15, frame_mat, uv_scale=1.5)
    locs = [sc.to_local(*_face_pt(fr, u0, sy, 0.175)), sc.to_local(*_face_pt(fr, u1, sy, 0.175)),
            sc.to_local(*_face_pt(fr, u1, sy + hm, 0.175)), sc.to_local(*_face_pt(fr, u0, sy + hm, 0.175))]
    nx, nz = float(fr["nx"]), float(fr["nz"])
    p0, p1, p2 = locs[0], locs[1], locs[2]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if fn[0] * nx + fn[1] * (-nz) >= 0.0:
        pts = locs
    else:
        pts, uvs = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=False)
    return True


# ---------------------------------------------------------------------------
# Hero towers (octagonal tapered flues) & industrial facade / roofs
# ---------------------------------------------------------------------------
def add_oct_prism(sc, wx, wz, y0, y1, r0, r1, mat, uv_scale=2.6, cap_top=False, offset=math.pi / 8.0):
    n = 8
    for k in range(n):
        a0 = offset + k * math.pi / 4.0
        a1 = offset + (k + 1) * math.pi / 4.0
        am = 0.5 * (a0 + a1)
        p0 = (wx + r0 * math.cos(a0), y0, wz + r0 * math.sin(a0))
        p1 = (wx + r0 * math.cos(a1), y0, wz + r0 * math.sin(a1))
        p2 = (wx + r1 * math.cos(a1), y1, wz + r1 * math.sin(a1))
        p3 = (wx + r1 * math.cos(a0), y1, wz + r1 * math.sin(a0))
        add_quad_w(sc, [p0, p1, p2, p3], mat, uv_scale=uv_scale, expected_n=(math.cos(am), 0.0, math.sin(am)))
    if cap_top:
        c = (wx, y1, wz)
        for k in range(n):
            a0 = offset + k * math.pi / 4.0
            a1 = offset + (k + 1) * math.pi / 4.0
            pa = (wx + r1 * math.cos(a0), y1, wz + r1 * math.sin(a0))
            pb = (wx + r1 * math.cos(a1), y1, wz + r1 * math.sin(a1))
            add_tri_w(sc, c, pa, pb, mat, uv_scale=uv_scale, expected_n=(0.0, 1.0, 0.0))


def _oct_face_pt(wx, wz, r_at_y, k, t_u, y, out=0.0):
    am = math.pi / 8.0 + k * math.pi / 4.0 + math.pi / 8.0
    r = r_at_y + out
    cx, cz = wx + r * math.cos(am), wz + r * math.sin(am)
    tx, tz = -math.sin(am), math.cos(am)
    half_w = r * math.tan(math.pi / 8.0)
    return (cx + tx * t_u * half_w, y, cz + tz * t_u * half_w)


def add_tapered_tower(sc, wx, wz, y_base, y_top, r_base=4.6, r_top=2.6,
                      wall_mat="KS081_BrickDarkDE", trim_mat="KS081_BrickTrimDE",
                      pedestal_h=0.0, pedestal_r=7.0, n_bands=5, lancets=True,
                      glass_mat="THA7WindowAtlasDE", steel_mat="KS081_SteelDarkDE"):
    """Sculpted octagonal tapered industrial chimney / tower with bracing bands,
    ribs, lancet windows, stepped pedestal and steel lantern crown."""
    y_shaft = y_base
    if pedestal_h > 0:
        hw = pedestal_r * 0.80
        yp0 = y_base - 0.8
        yp1 = y_base + pedestal_h
        add_wbox(sc, wx - hw, wx + hw, wz - hw, wz + hw, yp0, yp1, wall_mat, uv_scale=2.8)
        for frac in (0.42, 0.78, 1.0):
            yy = y_base + pedestal_h * frac
            add_wbox(sc, wx - hw - 0.22, wx + hw + 0.22, wz - hw - 0.22, wz + hw + 0.22, yy - 0.34, yy, trim_mat, uv_scale=2.0)
        # Tall lancet windows on 4 pedestal faces
        for sgn_x, sgn_z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for off_u in (-0.45, 0.45):
                for off_y in (2.5, pedestal_h * 0.62):
                    y_lo = y_base + off_y
                    y_hi = min(yp1 - 1.2, y_lo + min(4.6, pedestal_h * 0.30))
                    if y_hi - y_lo < 1.4:
                        continue
                    if sgn_x != 0:
                        ux, uz = 0.0, 1.0
                        cx0 = wx + sgn_x * (hw + 0.06)
                        cz0 = wz + off_u * (hw * 0.55)
                        nx, nz = sgn_x, 0.0
                    else:
                        ux, uz = 1.0, 0.0
                        cz0 = wz + sgn_z * (hw + 0.06)
                        cx0 = wx + off_u * (hw * 0.55)
                        nx, nz = 0.0, sgn_z
                    hw_l = 0.62
                    add_quad_w(sc, [(cx0 - ux * hw_l, y_lo, cz0 - uz * hw_l),
                                    (cx0 + ux * hw_l, y_lo, cz0 + uz * hw_l),
                                    (cx0 + ux * hw_l, y_hi, cz0 + uz * hw_l),
                                    (cx0 - ux * hw_l, y_hi, cz0 - uz * hw_l)],
                               glass_mat, uv_scale=1.2, expected_n=(nx, 0.0, nz))
                    # lintel + mullion
                    add_quad_w(sc, [(cx0 - ux * 0.82 - nx * 0.02, y_hi + 0.02, cz0 - uz * 0.82 - nz * 0.02),
                                    (cx0 + ux * 0.82 - nx * 0.02, y_hi + 0.02, cz0 + uz * 0.82 - nz * 0.02),
                                    (cx0 + ux * 0.82 + nx * 0.10, y_hi + 0.16, cz0 + uz * 0.82 + nz * 0.10),
                                    (cx0 - ux * 0.82 + nx * 0.10, y_hi + 0.16, cz0 - uz * 0.82 + nz * 0.10)],
                               trim_mat, uv_scale=1.8, expected_n=(nx, 0.0, nz))
        # Stepped octagonal boiler-house shoulder above pedestal
        add_oct_prism(sc, wx, wz, yp1 - 0.2, yp1 + 4.0, pedestal_r * 0.92, r_base, wall_mat, uv_scale=2.6)
        add_oct_prism(sc, wx, wz, yp1 + 3.7, yp1 + 4.25, r_base + 0.30, r_base + 0.30, trim_mat, uv_scale=2.0, cap_top=True)
        y_shaft = yp1 + 4.2

    y_crown = y_top - 3.4
    n_seg = 3

    def r_at(y):
        if y_crown <= y_shaft:
            return r_top
        f = max(0.0, min(1.0, (y - y_shaft) / (y_crown - y_shaft)))
        return r_base + (r_top - r_base) * f

    for s in range(n_seg):
        ya = y_shaft + (y_crown - y_shaft) * s / n_seg
        yb = y_shaft + (y_crown - y_shaft) * (s + 1) / n_seg
        add_oct_prism(sc, wx, wz, ya, yb, r_at(ya), r_at(yb), wall_mat, uv_scale=2.8)

    # Steel / stone bracing bands
    for k in range(n_bands):
        frac = (k + 0.65) / (n_bands + 0.35)
        yy = y_shaft + (y_crown - y_shaft) * frac
        rr = r_at(yy) + 0.24
        add_oct_prism(sc, wx, wz, yy - 0.20, yy + 0.20, rr, rr, trim_mat, uv_scale=2.0, cap_top=True)

    # Vertical brick piers / ribs on 4 cardinal faces + 4 diagonal faces (narrow strips)
    for k in range(0, 8, 2):
        am = math.pi / 8.0 + k * math.pi / 4.0 + math.pi / 8.0
        nx, nz = math.cos(am), math.sin(am)
        tx, tz = -math.sin(am), math.cos(am)
        for s in range(n_seg):
            ya = y_shaft + (y_crown - y_shaft) * s / n_seg
            yb = y_shaft + (y_crown - y_shaft) * (s + 1) / n_seg
            ra = r_at(ya) + 0.14
            rb = r_at(yb) + 0.14
            hw_a = max(0.32, ra * 0.14)
            hw_b = max(0.28, rb * 0.14)
            ca = (wx + ra * nx, wz + ra * nz)
            cb = (wx + rb * nx, wz + rb * nz)
            add_quad_w(sc, [(ca[0] - tx * hw_a, ya, ca[1] - tz * hw_a),
                            (ca[0] + tx * hw_a, ya, ca[1] + tz * hw_a),
                            (cb[0] + tx * hw_b, yb, cb[1] + tz * hw_b),
                            (cb[0] - tx * hw_b, yb, cb[1] - tz * hw_b)],
                       trim_mat, uv_scale=2.2, expected_n=(nx, 0.0, nz))

    # Tall narrow vertical lancet slots on 4 cardinal faces
    if lancets:
        n_l = 3
        for k in (1, 3, 5, 7):
            am = math.pi / 8.0 + k * math.pi / 4.0 + math.pi / 8.0
            nx, nz = math.cos(am), math.sin(am)
            for li in range(n_l):
                frac = 0.14 + li * (0.72 / max(1, n_l - 0.3))
                ylo = y_shaft + (y_crown - y_shaft) * frac
                yhi = ylo + (y_crown - y_shaft) * 0.135
                if yhi > y_crown - 0.5:
                    continue
                pa = _oct_face_pt(wx, wz, r_at(ylo), k, 0.0, ylo, out=0.09)
                pb = _oct_face_pt(wx, wz, r_at(yhi), k, 0.0, yhi, out=0.09)
                tx, tz = -nz, nx
                hw_lo = max(0.45, r_at(ylo) * 0.16)
                hw_hi = max(0.42, r_at(yhi) * 0.16)
                add_quad_w(sc, [(pa[0] - tx * hw_lo, ylo, pa[2] - tz * hw_lo),
                                (pa[0] + tx * hw_lo, ylo, pa[2] + tz * hw_lo),
                                (pb[0] + tx * hw_hi, yhi, pb[2] + tz * hw_hi),
                                (pb[0] - tx * hw_hi, yhi, pb[2] - tz * hw_hi)],
                           glass_mat, uv_scale=1.4, expected_n=(nx, 0.0, nz))

    # Cornice + steel lantern crown + flue pipe
    add_oct_prism(sc, wx, wz, y_crown - 0.25, y_crown + 0.85, r_top + 0.38, r_top + 0.46, trim_mat, cap_top=True)
    add_oct_prism(sc, wx, wz, y_crown + 0.85, y_top - 1.4, r_top * 0.86, r_top * 0.70, steel_mat, uv_scale=2.2)
    add_oct_prism(sc, wx, wz, y_top - 1.4, y_top - 0.35, r_top * 0.70, r_top * 0.52, steel_mat, cap_top=True)
    add_wcyl(sc, wx, wz, y_top - 0.6, y_top + 1.35, max(0.26, r_top * 0.15), steel_mat, segs=10)


def add_framed_window(sc, fr, cu, yc, ww=1.7, wh=2.0, glass_mat="THA7WindowAtlasDE", frame_mat="DarkMetalFrameDE", sill_mat="KS081_ConcreteLightDE", budget=None):
    u0, u1 = cu - ww * 0.5, cu + ww * 0.5
    y0, y1 = yc - wh * 0.5, yc + wh * 0.5
    # glass pane
    add_face_panel(sc, fr, u0, u1, y0, y1, 0.02, 0.07, glass_mat, uv_scale=0.8)
    # vertical central mullion + horizontal transom (proud framed bars)
    add_face_panel(sc, fr, cu - 0.045, cu + 0.045, y0, y1, 0.04, 0.13, frame_mat)
    add_face_panel(sc, fr, u0, u1, yc - 0.045, yc + 0.045, 0.04, 0.13, frame_mat)
    # projecting 3D sill (front + top ledge via add_face_panel)
    add_face_panel(sc, fr, u0 - 0.10, u1 + 0.10, y0 - 0.15, y0, 0.01, 0.21, sill_mat)
    # lintel band
    add_face_panel(sc, fr, u0 - 0.08, u1 + 0.08, y1, y1 + 0.16, 0.01, 0.12, sill_mat)
    if budget is not None:
        budget[0] -= 16


def add_window_row(sc, fr, yc, margin, usable, bays, ww=1.45, wh=1.95, frame_mat="KS081_BrickDarkDE",
                   glass_mat="THA7WindowAtlasDE"):
    """Shared-vertex industrial window band (1 quad + 5 verts per window, no sills) for dense storage hall grids."""
    if bays < 1 or usable < 1.0:
        return 0
    bay = usable / float(bays)
    w2 = min(ww, bay * 0.56) * 0.5
    h2 = wh * 0.5
    y0, y1 = yc - h2, yc + h2
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    v0, v1 = y0 - 0.13, y1 + 0.13

    def pt(u, y, d):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    n = 0
    for b in range(bays):
        cu = margin + (b + 0.5) * bay
        u0, u1 = cu - w2, cu + w2
        # single shared-vertex frame quad (dark trim) + proud glass quad
        v = [sc.mesh.add_vert(*pt(u0 - 0.11, v0, 0.045)),
             sc.mesh.add_vert(*pt(u1 + 0.11, v0, 0.045)),
             sc.mesh.add_vert(*pt(u1 + 0.11, v1, 0.045)),
             sc.mesh.add_vert(*pt(u0 - 0.11, v1, 0.045))]
        if (pt(u1 + 0.11, v0, 0.045)[0] - pt(u0 - 0.11, v0, 0.045)[0]) * (ux * nz - uz * nx) or True:
            sc.mesh.add_face((v[0], v[1], v[2], v[3]), frame_mat,
                             uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        v = [sc.mesh.add_vert(*pt(u0, y0, 0.075)),
             sc.mesh.add_vert(*pt(u1, y0, 0.075)),
             sc.mesh.add_vert(*pt(u1, y1, 0.075)),
             sc.mesh.add_vert(*pt(u0, y1, 0.075))]
        sc.mesh.add_face((v[0], v[1], v[2], v[3]), glass_mat,
                         uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
        n += 1
    return n


def add_industrial_boiler_stack(sc, wx, wz, y_base, height=9.5, r_bot=1.05, r_top=0.74,
                                mat="KS081_StackSteelDE", trim_mat="KS081_PlinthConcreteDE",
                                brick_mat="KS081_BrickDarkDE"):
    """Rooftop industrial boiler / exhaust stack: stepped brick coned base, tapered steel flue,
    two bracing rings and a flared rain crown. Grounded into the roof deck (y_base)."""
    # concrete/brick pedestal footing
    add_oct_prism(sc, wx, wz, y_base - 0.45, y_base + 1.45, r_bot * 1.42, r_bot * 1.24, brick_mat, uv_scale=2.4, cap_top=True)
    add_oct_prism(sc, wx, wz, y_base + 1.45, y_base + 1.72, r_bot * 1.34, r_bot * 1.34, trim_mat, uv_scale=2.2, cap_top=True)
    # tapered steel flue in two sections
    mid_h = y_base + 1.72 + (height - 1.72) * 0.58
    r_mid = (r_bot + r_top) * 0.5 * 1.04
    add_oct_prism(sc, wx, wz, y_base + 1.70, mid_h, r_bot, r_mid, mat, uv_scale=2.2, cap_top=False)
    add_oct_prism(sc, wx, wz, mid_h, y_base + height, r_mid, r_top, mat, uv_scale=2.2, cap_top=False)
    # bracing rings + crown
    for frac, rr in ((0.36, r_bot * 0.92), (0.74, r_mid * 0.92)):
        yy = y_base + 1.72 + (height - 1.72) * frac
        add_oct_prism(sc, wx, wz, yy - 0.13, yy + 0.13, rr * 1.10, rr * 1.10, trim_mat, uv_scale=2.0, cap_top=True)
    add_oct_prism(sc, wx, wz, y_base + height - 0.06, y_base + height + 0.26, r_top * 1.22, r_top * 1.28, "KS081_BridgeSteelDE", uv_scale=2.0, cap_top=True)
    add_oct_prism(sc, wx, wz, y_base + height + 0.26, y_base + height + 0.62, r_top * 0.86, r_top * 0.80, mat, uv_scale=2.0, cap_top=True)


def add_industrial_facade(sc, bh, wall_mat="brick_red_de", tri_cap=999999, rows=2, max_faces=5,
                          bay_w=3.9, max_bays=11, pilasters=True, stringcourses=True,
                          trim_mat="KS081_ConcreteLightDE", pil_mat="KS081_BrickDarkDE"):
    items = _canonical_face_items(bh)
    if not items:
        return
    if "brick" in wall_mat:
        trim_mat = "KS081_ConcreteLightDE"
        pil_mat = "KS081_BrickDarkDE"
    else:
        trim_mat = "KS081_ConcreteLightDE"
        pil_mat = "KS081_ConcreteDarkDE"
    for fi, (fk, fr) in enumerate(items[:max_faces]):
        L = float(fr["L"])
        if L < 6.5 or sc.mesh.triangle_count() >= tri_cap:
            continue
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        H = yt - yb
        margin = min(1.8, max(0.75, L * 0.055))
        usable = max(2.0, L - 2.0 * margin)
        bays = max(2, min(max_bays, int(usable / bay_w)))
        bay = usable / bays
        ww = min(1.85, max(1.15, bay * 0.48))
        n_rows = rows
        wh = 2.05 if H >= 12.0 else 1.75
        if n_rows >= 2 and H < 2.0 * wh + 2.6:
            n_rows = 1
        top_m = 1.35 if H >= 10.0 else 1.0
        bot_m = 1.25 if H >= 10.0 else 0.85
        if n_rows == 1:
            row_ys = [0.5 * (yb + bot_m + yt - top_m)]
        else:
            y_lo = yb + bot_m + wh * 0.5
            y_hi = yt - top_m - wh * 0.5
            row_ys = [y_lo + (y_hi - y_lo) * r / (n_rows - 1) for r in range(n_rows)]
        for yc in row_ys:
            for b in range(bays):
                if sc.mesh.triangle_count() >= tri_cap:
                    break
                cu = margin + (b + 0.5) * bay
                add_framed_window(sc, fr, cu, yc, ww=ww, wh=wh, sill_mat=trim_mat)
        if pilasters and sc.mesh.triangle_count() < tri_cap + 120:
            n_pil = max(2, bays // 2 + 1)
            for p in range(n_pil):
                u = margin - 0.2 if p == 0 else (L - margin + 0.2 if p == n_pil - 1 else margin + usable * p / (n_pil - 1))
                add_face_box(sc, fr, u - 0.40, u + 0.40, yb, yt + 0.38, 0.0, 0.40, pil_mat, uv_scale=2.4, skip_bottom=True)
        if stringcourses and sc.mesh.triangle_count() < tri_cap + 120:
            fracs = (0.31, 0.69, 0.965) if n_rows >= 2 else (0.94,)
            for frc in fracs:
                yy = yb + H * frc
                add_face_panel(sc, fr, 0.15, L - 0.15, yy, yy + 0.36, 0.01, 0.30, trim_mat)


def add_ribbon_glazing(sc, bh, tri_cap=999999, max_faces=8, spandrel_mat="SpandrelPanelDE", frame_mat="DarkMetalFrameDE", glass_mat="THA7WindowAtlasDE"):
    """Modern office curtain-wall ribbon glazing with spandrel strips & mullions."""
    items = _canonical_face_items(bh)
    floors = int(bh.floors)
    fh = float(bh.floor_h)
    for fk, fr in items[:max_faces]:
        L = float(fr["L"])
        if L < 4.5 or sc.mesh.triangle_count() >= tri_cap:
            continue
        yb = float(fr["y_base"])
        yt = float(fr["y_top"])
        margin = min(1.2, max(0.45, L * 0.04))
        for fl in range(floors):
            if sc.mesh.triangle_count() >= tri_cap:
                break
            y_lo = yb + fl * fh + 0.78
            y_hi = y_lo + min(1.45, fh - 1.25)
            if y_hi > yt - 0.35:
                y_hi = yt - 0.35
            if y_hi - y_lo < 0.6:
                continue
            add_face_panel(sc, fr, margin, L - margin, y_lo - 0.42, y_lo - 0.06, 0.02, 0.07, spandrel_mat)
            add_face_panel(sc, fr, margin, L - margin, y_lo, y_hi, 0.02, 0.085, glass_mat, uv_scale=0.6)
            n_m = max(2, int(L / 3.0))
            for m_i in range(n_m + 1):
                um = margin + (L - 2.0 * margin) * m_i / n_m
                add_face_panel(sc, fr, um - 0.05, um + 0.05, y_lo, y_hi, 0.04, 0.12, frame_mat)
            add_face_panel(sc, fr, margin, L - margin, y_hi, y_hi + 0.10, 0.02, 0.12, frame_mat)


def add_sawtooth_rows(sc, bh, n_rows=7, row_w=5.6, height=2.0, mat="KS081_SawRoofDE",
                      glass_mat="THA7WindowAtlasDE", frac_w=0.52, span_frac=0.36):
    """North-light sawtooth roof rows with vertical glazed risers facing north (-Z).
    Each row adapts its x-span to stay strictly inside the (possibly non-convex) footprint."""
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    Lx, Lz = max(xs) - min(xs), max(zs) - min(zs)
    y_deck = float(bh.eave_y) + 0.14
    if Lz < 14.0 or Lx < 10.0:
        return
    total = min(Lz * frac_w, n_rows * row_w)

    def row_inside(x0, x1, zn, zs_e):
        eps = 0.15
        test_pts = [(x0, zn + eps), (x1, zn + eps), (x0, zs_e - eps), (x1, zs_e - eps),
                    (0.5 * (x0 + x1), zn + eps), (0.5 * (x0 + x1), zs_e - eps),
                    (0.5 * (x0 + x1), 0.5 * (zn + zs_e))]
        for dx in (0.25, 0.75):
            for dz in (0.25, 0.75):
                test_pts.append((x0 + (x1 - x0) * dx, zn + (zs_e - zn) * dz))
        return all(_poly_contains(px, pz, fp) for px, pz in test_pts)

    span_base = Lx * span_frac
    n_eff = max(1, int(total / row_w))
    z_start = cz - (n_eff * row_w - 0.18) * 0.5
    for k in range(n_eff):
        zn = z_start + k * row_w
        zs_e = zn + row_w - 0.18
        # Find the widest safe x-span for this row (try base half-span then shrink).
        x0 = x1 = None
        for sc_f in (1.0, 0.92, 0.84, 0.76, 0.68, 0.60, 0.52, 0.44, 0.36):
            hx = span_base * sc_f
            if row_inside(cx - hx, cx + hx, zn, zs_e):
                x0, x1 = cx - hx, cx + hx
                break
        if x0 is None:
            continue
        # sloped south-facing roof plane rising northward
        add_quad_w(sc, [(x0, y_deck + 0.06, zs_e), (x1, y_deck + 0.06, zs_e), (x1, y_deck + height, zn), (x0, y_deck + height, zn)],
                   mat, uv_scale=3.0, expected_n=(0.0, 0.9, 0.45))
        # vertical glazed riser facing north (-Z)
        add_quad_w(sc, [(x0, y_deck + 0.10, zn - 0.03), (x1, y_deck + 0.10, zn - 0.03), (x1, y_deck + height, zn - 0.03), (x0, y_deck + height, zn - 0.03)],
                   glass_mat, uv_scale=0.8, expected_n=(0.0, 0.0, -1.0))
        # gable end triangles (west & east)
        add_tri_w(sc, (x0, y_deck + 0.06, zs_e), (x0, y_deck + 0.06, zn), (x0, y_deck + height, zn),
                  mat, uv_scale=3.0, expected_n=(-1.0, 0.0, 0.0))
        add_tri_w(sc, (x1, y_deck + 0.06, zs_e), (x1, y_deck + 0.06, zn), (x1, y_deck + height, zn),
                  mat, uv_scale=3.0, expected_n=(1.0, 0.0, 0.0))


def add_roof_monitors(sc, bh, n_monitors, mat="KS081_MonitorRoofDE"):
    if bh is None:
        return
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    roof_y = float(bh.eave_y) + 0.16 - 0.12
    long_x = (max(xs) - min(xs)) >= (max(zs) - min(zs))
    L = max(max(xs) - min(xs), max(zs) - min(zs))
    W = min(max(xs) - min(xs), max(zs) - min(zs))
    usable_L = L * 0.56
    for k in range(n_monitors):
        if n_monitors > 1:
            off = (k - (n_monitors - 1) * 0.5) * (W * 0.55 / max(1, n_monitors - 0.2))
        else:
            off = 0.0
        mh = 1.6 if L > 55 else 1.1
        if long_x:
            mx0, mx1 = cx - usable_L * 0.5, cx + usable_L * 0.5
            mz0, mz1 = cz + off - 1.3, cz + off + 1.3
        else:
            mx0, mx1 = cx + off - 1.3, cx + off + 1.3
            mz0, mz1 = cz - usable_L * 0.5, cz + usable_L * 0.5
        if not _box_inside_poly(0.5 * (mx0 + mx1), 0.5 * (mz0 + mz1), 0.5 * (mx1 - mx0), 0.5 * (mz1 - mz0), fp):
            continue
        if mx1 - mx0 < 2.0 or mz1 - mz0 < 1.4:
            continue
        add_wbox(sc, mx0, mx1, mz0, mz1, roof_y - 0.35, roof_y + mh, mat, uv_scale=4.0)
        if long_x:
            add_wbox(sc, mx0 + 0.4, mx1 - 0.4, mz0 - 0.07, mz0 + 0.04, roof_y + 0.22, roof_y + mh - 0.18, "THA7WindowAtlasDE", uv_scale=1.2)
            add_wbox(sc, mx0 + 0.4, mx1 - 0.4, mz1 - 0.04, mz1 + 0.07, roof_y + 0.22, roof_y + mh - 0.18, "THA7WindowAtlasDE", uv_scale=1.2)
        else:
            add_wbox(sc, mx0 - 0.07, mx0 + 0.04, mz0 + 0.4, mz1 - 0.4, roof_y + 0.22, roof_y + mh - 0.18, "THA7WindowAtlasDE", uv_scale=1.2)
            add_wbox(sc, mx1 - 0.04, mx1 + 0.07, mz0 + 0.4, mz1 - 0.4, roof_y + 0.22, roof_y + mh - 0.18, "THA7WindowAtlasDE", uv_scale=1.2)


def add_roof_hvac(sc, bh, n=3, mat="KS081_ConcreteLightDE"):
    if bh is None:
        return
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    roof_y = float(bh.eave_y) + 0.16 - 0.12
    span_x = max(3.0, (max(xs) - min(xs)) * 0.28)
    span_z = max(3.0, (max(zs) - min(zs)) * 0.28)
    for k in range(n):
        ox = ((k % 2) - 0.5) * span_x
        oz = ((k // 2) - 0.25) * span_z
        hx, hz = cx + ox, cz + oz
        if not _box_inside_poly(hx, hz, 1.3, 1.0, fp):
            continue
        add_wbox(sc, hx - 1.25, hx + 1.25, hz - 0.95, hz + 0.95, roof_y - 0.35, roof_y + 1.1, mat, uv_scale=2.0)


def add_roof_solar(sc, bh, n_strips=2, frac_x=0.30, mat="KS081_SolarDE"):
    """Add dark blue tilted solar panel arrays on a flat roof."""
    if bh is None:
        return
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    roof_y = float(bh.eave_y) + 0.20
    long_x = (max(xs) - min(xs)) >= (max(zs) - min(zs))
    L = max(max(xs) - min(xs), max(zs) - min(zs))
    hw_len = max(4.0, L * frac_x)
    for k in range(n_strips):
        off = (k - (n_strips - 1) * 0.5) * 6.0
        if long_x:
            cx0, cz0 = cx, cz + off
            hz = 1.6
        else:
            cx0, cz0 = cx + off, cz
            hz = 1.6
        if long_x:
            if not _box_inside_poly(cx0, cz0, hw_len, hz, fp):
                continue
            add_wbox(sc, cx0 - hw_len, cx0 + hw_len, cz0 - hz, cz0 + hz, roof_y - 0.2, roof_y + 0.22, mat, uv_scale=3.0)
        else:
            if not _box_inside_poly(cx0, cz0, hz, hw_len, fp):
                continue
            add_wbox(sc, cx0 - hz, cx0 + hz, cz0 - hw_len, cz0 + hw_len, roof_y - 0.2, roof_y + 0.22, mat, uv_scale=3.0)


def add_roof_vents(sc, bh, n=4, mat="KS081_SteelDarkDE"):
    if bh is None:
        return
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    roof_y = float(bh.eave_y) + 0.16
    span_x = max(3.0, (max(xs) - min(xs)) * 0.22)
    span_z = max(3.0, (max(zs) - min(zs)) * 0.22)
    for k in range(n):
        hx = cx + (((k % 2) * 2 - 1) * span_x)
        hz = cz + (((k // 2) * 2 - 1) * span_z * 0.8)
        if not _box_inside_poly(hx, hz, 0.6, 0.6, fp):
            continue
        add_wcyl(sc, hx, hz, roof_y - 0.2, roof_y + 1.55, 0.34, mat, segs=8)
        add_wbox(sc, hx - 0.48, hx + 0.48, hz - 0.48, hz + 0.48, roof_y + 1.55, roof_y + 1.72, mat, uv_scale=1.8)


def add_loading_docks(sc, bh, n_docks=3):
    faces = _canonical_faces(bh)
    if not faces:
        return
    fr = faces[0]
    L = float(fr["L"])
    if L < 14.0:
        return
    yb = float(fr["y_base"])
    margin = min(5.0, L * 0.14)
    usable = max(4.0, L - 2.0 * margin)
    for k in range(n_docks):
        uc = margin + usable * ((k + 0.5) / n_docks)
        dw = min(3.2, max(2.2, usable / n_docks * 0.42))
        dh = 3.3
        add_face_panel(sc, fr, uc - dw * 0.5, uc + dw * 0.5, yb, yb + dh, 0.02, 0.12, "KS081_ConcreteDarkDE")
        add_face_panel(sc, fr, uc - dw * 0.65, uc + dw * 0.65, yb + dh + 0.25, yb + dh + 0.65, 0.02, 0.80, "KS081_MonitorRoofDE")


def _pitched_ridge_geom(bh):
    """Return (R0, R1, pairs) where pairs=[(face_key, pa, pb)] with pa aligned to R0."""
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    if len(fp) != 4:
        return None
    mid = lambda a, b: (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
    L0 = float(bh.faces["0"]["L"])
    L1 = float(bh.faces["1"]["L"])
    if L0 >= L1:
        R0 = mid(fp[3], fp[0])
        R1 = mid(fp[1], fp[2])
        edges = [("0", fp[0], fp[1]), ("2", fp[2], fp[3])]
    else:
        R0 = mid(fp[0], fp[1])
        R1 = mid(fp[2], fp[3])
        edges = [("1", fp[1], fp[2]), ("3", fp[3], fp[0])]
    pairs = []
    for fk, pa, pb in edges:
        if math.hypot(pa[0] - R0[0], pa[1] - R0[1]) > math.hypot(pb[0] - R0[0], pb[1] - R0[1]):
            pa, pb = pb, pa
        pairs.append((fk, pa, pb))
    return R0, R1, pairs


def _add_chimneys(sc, bh, n=2, mat="KS081_BrickDarkDE", trim="KS081_ConcreteLightDE"):
    geom = _pitched_ridge_geom(bh)
    if geom is None:
        return
    R0, R1, _ = geom
    y_ridge = float(bh.eave_y) + float(bh.roof_h)
    ts = [0.5] if n == 1 else [0.30, 0.70] if n == 2 else [0.22, 0.5, 0.78]
    for t in ts[:n]:
        cx = R0[0] + (R1[0] - R0[0]) * t
        cz = R0[1] + (R1[1] - R0[1]) * t
        hw = 0.42
        add_wbox(sc, cx - hw, cx + hw, cz - hw, cz + hw, y_ridge - float(bh.roof_h) * 0.45, y_ridge + 0.85, mat, uv_scale=2.2)
        add_wbox(sc, cx - hw - 0.12, cx + hw + 0.12, cz - hw - 0.12, cz + hw + 0.12, y_ridge + 0.85, y_ridge + 1.02, trim, uv_scale=2.0)
        add_wbox(sc, cx - hw * 0.55, cx + hw * 0.55, cz - hw * 0.55, cz + hw * 0.55, y_ridge + 1.02, y_ridge + 1.24, "KS081_SteelDarkDE", uv_scale=2.0)


def _add_dormers(sc, bh, n_per_side=1, wall_mat="plaster_cream_de", roof_mat="roof_slate_de", trim="WhiteFrameDE"):
    geom = _pitched_ridge_geom(bh)
    if geom is None:
        return
    R0, R1, pairs = geom
    y_eave = float(bh.eave_y) - 0.08
    rh = float(bh.roof_h)
    if rh < 1.4:
        return
    for fk, pa, pb in pairs:
        fr = bh.faces[fk]
        ux, uz, nx, nz = float(fr["ux"]), float(fr["uz"]), float(fr["nx"]), float(fr["nz"])
        Lside = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        if Lside < 7.5:
            continue
        ts = [0.5] if n_per_side == 1 else [0.32 + 0.36 * i / max(1, n_per_side - 1) for i in range(n_per_side)]
        for t in ts:
            Rx = R0[0] + (R1[0] - R0[0]) * t
            Rz = R0[1] + (R1[1] - R0[1]) * t
            Ex = pa[0] + (pb[0] - pa[0]) * t
            Ez = pa[1] + (pb[1] - pa[1]) * t
            s = 0.48
            Cx = Rx + (Ex - Rx) * s
            Cz = Rz + (Ez - Rz) * s
            yc = y_eave + (1.0 - s) * rh
            hw_w, dep = 0.92, 1.55
            y0 = yc - 0.30
            y1 = yc + 1.15
            # Front wall (proud of slope)
            fx = Cx + nx * 0.58
            fz = Cz + nz * 0.58
            # Front wall face
            add_quad_w(sc, [(fx - ux * hw_w, y0, fz - uz * hw_w), (fx + ux * hw_w, y0, fz + uz * hw_w),
                            (fx + ux * hw_w, y1, fz + uz * hw_w), (fx - ux * hw_w, y1, fz - uz * hw_w)],
                       wall_mat, uv_scale=2.0, expected_n=(nx, 0.0, nz))
            # Side walls connecting front wall back to roof slope
            bx, bz = fx - nx * dep, fz - nz * dep
            for sgn in (-1.0, 1.0):
                sx, sz = fx + ux * hw_w * sgn, fz + uz * hw_w * sgn
                tx_, tz_ = bx + ux * hw_w * sgn, bz + uz * hw_w * sgn
                add_quad_w(sc, [(sx, y0, sz), (tx_, y0, tz_), (tx_, y1, tz_), (sx, y1, sz)],
                           wall_mat, uv_scale=2.0, expected_n=(ux * sgn, 0.0, uz * sgn))
            # Mini pitched roof: front eave y1, ridge back at y1 + 0.42 along normal mid-depth
            ridge_x, ridge_z = fx - nx * (dep * 0.55), fz - nz * (dep * 0.55)
            ry = y1 + 0.44
            add_quad_w(sc, [(fx - ux * (hw_w + 0.16), y1 - 0.04, fz - uz * (hw_w + 0.16)),
                            (fx + ux * (hw_w + 0.16), y1 - 0.04, fz + uz * (hw_w + 0.16)),
                            (ridge_x + ux * (hw_w + 0.16), ry, ridge_z + uz * (hw_w + 0.16)),
                            (ridge_x - ux * (hw_w + 0.16), ry, ridge_z - uz * (hw_w + 0.16))],
                       roof_mat, uv_scale=2.4, expected_n=(nx, 0.72, nz))
            # tiny window in front wall
            add_quad_w(sc, [(fx - ux * 0.46 + nx * 0.03, y0 + 0.22, fz - uz * 0.46 + nz * 0.03),
                            (fx + ux * 0.46 + nx * 0.03, y0 + 0.22, fz + uz * 0.46 + nz * 0.03),
                            (fx + ux * 0.46 + nx * 0.03, y0 + 1.22, fz + uz * 0.46 + nz * 0.03),
                            (fx - ux * 0.46 + nx * 0.03, y0 + 1.22, fz - uz * 0.46 + nz * 0.03)],
                       "THA7WindowAtlasDE", uv_scale=0.9, expected_n=(nx, 0.0, nz))
            add_quad_w(sc, [(fx - ux * 0.54 + nx * 0.06, y0 + 0.12, fz - uz * 0.54 + nz * 0.06),
                            (fx + ux * 0.54 + nx * 0.06, y0 + 0.12, fz + uz * 0.54 + nz * 0.06),
                            (fx + ux * 0.54 + nx * 0.06, y0 + 0.18, fz + uz * 0.54 + nz * 0.06),
                            (fx - ux * 0.54 + nx * 0.06, y0 + 0.18, fz - uz * 0.54 + nz * 0.06)],
                       trim, uv_scale=2.0, expected_n=(nx, 0.3, nz))


def _add_ridge_cap(sc, bh, mat="KS081_ConcreteDarkDE"):
    geom = _pitched_ridge_geom(bh)
    if geom is None:
        return
    R0, R1, _ = geom
    y_ridge = float(bh.eave_y) + float(bh.roof_h)
    dx, dz = R1[0] - R0[0], R1[1] - R0[1]
    Lr = math.hypot(dx, dz)
    if Lr < 3.0:
        return
    ux, uz = dx / Lr, dz / Lr
    nx, nz = -uz, ux
    hw = 0.18
    # thin ridge cap box (top + two slopes)
    add_quad_w(sc, [(R0[0] - nx * hw, y_ridge + 0.10, R0[1] - nz * hw), (R1[0] - nx * hw, y_ridge + 0.10, R1[1] - nz * hw),
                    (R1[0], y_ridge + 0.14, R1[1]), (R0[0], y_ridge + 0.14, R0[1])],
               mat, uv_scale=2.0, expected_n=(-nx, 0.8, -nz))
    add_quad_w(sc, [(R0[0] + nx * hw, y_ridge + 0.10, R0[1] + nz * hw), (R1[0] + nx * hw, y_ridge + 0.10, R1[1] + nz * hw),
                    (R1[0], y_ridge + 0.14, R1[1]), (R0[0], y_ridge + 0.14, R0[1])],
               mat, uv_scale=2.0, expected_n=(nx, 0.8, nz))


# ---------------------------------------------------------------------------
# Curbs, sidewalks, crossings, yards, props
# ---------------------------------------------------------------------------
def _curb_profile_ok(sc, p0, p1, curb_h=0.10):
    try:
        from mapkit.streets import smooth_road_edge_y
        import numpy as _np
        prof = smooth_road_edge_y(sc.fsb, [p0, p1], sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
        pts = prof["pts_xz"]
        y = _np.array(prof["y_top"], dtype=float)
        xz = _np.array(pts, dtype=float)
        xzc = xz - xz.mean(axis=0)
        cov = xzc.T @ xzc
        ev, evec = _np.linalg.eigh(cov)
        axis = evec[:, -1]
        u = xzc @ axis
        span_u = float(u.max() - u.min())
        if span_u < 3.0:
            return False
        nb = max(1, int(math.ceil(span_u / 1.0)) + 1)
        u0 = float(u.min())
        bins = {}
        for k in range(len(u)):
            b = int(math.floor((u[k] - u0) / 1.0))
            bins.setdefault(b, []).append(float(y[k]))
        by = [float(_np.median(bins[b])) for b in sorted(bins)]
        step = max([abs(by[k + 1] - by[k]) for k in range(len(by) - 1)] or [0.0])
        curv = 0.0
        for k in range(1, len(by) - 1):
            d2y = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
            curv = max(curv, d2y)
        return step <= 0.032 and curv <= 0.05
    except Exception:
        return False


def add_safe_curbs_from_fsb(sc, gt, qbbox, bld_polys, max_segs=4):
    x0, x1, z0, z1 = qbbox
    cands = []
    for r in gt["fsb"].get("roads", []):
        pts = r.get("pts", [])
        if len(pts) < 2:
            continue
        w = float(r.get("width_m") or 6.0)
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            L = math.hypot(bx - ax, bz - az)
            if L < 16.0 or L > 130.0:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            nx, nz = uz, -ux
            for sgn in (1.0, -1.0):
                off = 0.5 * w + 0.65
                p0 = (ax + nx * off * sgn, az + nz * off * sgn)
                p1 = (bx + nx * off * sgn, bz + nz * off * sgn)
                if not (x0 + 3.0 <= p0[0] <= x1 - 3.0 and z0 + 3.0 <= p0[1] <= z1 - 3.0
                        and x0 + 3.0 <= p1[0] <= x1 - 3.0 and z0 + 3.0 <= p1[1] <= z1 - 3.0):
                    continue
                ok = True
                ys = []
                for k in range(13):
                    t = k / 12.0
                    px = p0[0] + (p1[0] - p0[0]) * t
                    pz = p0[1] + (p1[1] - p0[1]) * t
                    if sc.is_asphalt(px, pz):
                        ok = False
                        break
                    for dn in (0.0, 0.35):
                        if sc.is_asphalt(px + nx * dn, pz + nz * dn):
                            ok = False
                            break
                    if not ok:
                        break
                    if any(_dist_to_poly(px, pz, poly) < 0.9 for poly in bld_polys):
                        ok = False
                        break
                    try:
                        ys.append(sc.ground_y(px, pz))
                    except Exception:
                        pass
                if not ok or len(ys) < 4:
                    continue
                if max(ys) - min(ys) > 1.1:
                    continue
                cands.append((L, p0, p1))
    cands.sort(key=lambda c: -c[0])
    picked = []
    for L, p0, p1 in cands:
        if any(math.hypot(0.5 * (p0[0] + p1[0]) - q[0], 0.5 * (p0[1] + p1[1]) - q[1]) < 28.0 for q in picked):
            continue
        if not _curb_profile_ok(sc, p0, p1, curb_h=0.10):
            continue
        try:
            sc.add_curb_ribbon([p0, p1], curb_h=0.10, width=0.18, skirt_depth=0.35, style="granite_de", guard_asphalt=True)
            picked.append((0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])))
        except Exception:
            pass
        if len(picked) >= max_segs:
            break
    return len(picked)


def add_sidewalks_from_fsb(sc, gt, qbbox, bld_polys, max_segs=3, width=2.1):
    """Add full paved sidewalks + granite curbs where the corridor is clear & flat."""
    x0, x1, z0, z1 = qbbox
    cands = []
    for r in gt["fsb"].get("roads", []):
        pts = r.get("pts", [])
        w = float(r.get("width_m") or 6.0)
        if w < 4.2:
            continue
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            L = math.hypot(bx - ax, bz - az)
            if L < 20.0 or L > 120.0:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            lx, lz = -uz, ux  # left normal (same as add_sidewalk side=+1)
            for sgn in (1.0, -1.0):
                off = 0.5 * w + 0.55
                p0 = (ax + lx * off * sgn, az + lz * off * sgn)
                p1 = (bx + lx * off * sgn, bz + lz * off * sgn)
                if not (x0 + 4.0 <= p0[0] <= x1 - 4.0 and z0 + 4.0 <= p0[1] <= z1 - 4.0
                        and x0 + 4.0 <= p1[0] <= x1 - 4.0 and z0 + 4.0 <= p1[1] <= z1 - 4.0):
                    continue
                ok = True
                ys = []
                for k in range(13):
                    t = k / 12.0
                    ex = p0[0] + (p1[0] - p0[0]) * t
                    ez = p0[1] + (p1[1] - p0[1]) * t
                    for d in (0.0, 0.35, 0.85, 1.4, 1.9, 2.45):
                        if sc.is_asphalt(ex + lx * d * sgn, ez + lz * d * sgn):
                            ok = False
                            break
                    if not ok:
                        break
                    if any(_dist_to_poly(ex, ez, poly) < 1.45 for poly in bld_polys):
                        ok = False
                        break
                    ys.append(sc.ground_y(ex, ez))
                if not ok or len(ys) < 4:
                    continue
                if max(ys) - min(ys) > 1.6:
                    continue
                cands.append((L, p0, p1, sgn))
    cands.sort(key=lambda c: -c[0])
    picked = []
    for L, p0, p1, sgn in cands:
        if any(math.hypot(0.5 * (p0[0] + p1[0]) - q[0], 0.5 * (p0[1] + p1[1]) - q[1]) < 14.0 for q in picked):
            continue
        if not _curb_profile_ok(sc, p0, p1, curb_h=0.12):
            continue
        try:
            sc.add_sidewalk([p0, p1], side=int(sgn), width=width, curb_h=0.12, paver="granite_de",
                            sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
            picked.append((0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])))
        except Exception:
            pass
        if len(picked) >= max_segs:
            break
    return len(picked)


def add_zebra_auto(sc, center, road_dir, half_w=1.9, max_span=11.0, bounds=None):
    """Flush RM_ZebraWhiteDE stripes at +0.018m above live GM_ASPHALT.
    Stripes run parallel to traffic (road_dir) and repeat along the pedestrian path."""
    cx, cz = float(center[0]), float(center[1])
    L = math.hypot(road_dir[0], road_dir[1])
    if L < 1e-6 or not sc.is_asphalt(cx, cz):
        return 0
    rx, rz = road_dir[0] / L, road_dir[1] / L
    px, pz = -rz, rx  # pedestrian crossing direction
    # find largest contiguous asphalt half-span along p
    S = 0.0
    step = 0.35
    while S + step <= max_span:
        ns = S + step
        ok = True
        for sgn_s in (-1.0, 1.0):
            for sgn_r in (-half_w, -half_w * 0.5, 0.0, half_w * 0.5, half_w):
                qx = cx + px * ns * sgn_s + rx * sgn_r
                qz = cz + pz * ns * sgn_s + rz * sgn_r
                if bounds is not None:
                    bx0, bx1, bz0, bz1 = bounds
                    if not (bx0 <= qx <= bx1 and bz0 <= qz <= bz1):
                        ok = False
                        break
                if not sc.is_asphalt(qx, qz):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            break
        S = ns
    if S < 2.6:
        return 0
    n_stripes = int((2.0 * S) / 1.0)
    if n_stripes < 3:
        return 0
    n_emit = 0
    start = -S + (S - (n_stripes * 0.5 + (n_stripes - 1) * 0.5)) * 0.0
    total_w = n_stripes * 0.5 + (n_stripes - 1) * 0.5
    base = -total_w * 0.5
    for k in range(n_stripes):
        s0 = base + k * 1.0
        s1 = s0 + 0.5
        corners = []
        for ss in (s0, s1):
            for rr in (-half_w, half_w):
                corners.append((cx + px * ss + rx * rr, cz + pz * ss + rz * rr))
        if not all(sc.is_asphalt(x, z) for x, z in corners):
            continue
        def ry(x, z):
            try:
                return float(sc.road_y(x, z)) + 0.018
            except Exception:
                return float(sc.fsb.surface_y(x, z, mode="road")) + 0.018
        a, b, c, d = corners[0], corners[2], corners[3], corners[1]  # (s0,-hw),(s0,+hw),(s1,+hw),(s1,-hw)
        pa = (a[0], ry(*a), a[1])
        pb = (b[0], ry(*b), b[1])
        pc = (c[0], ry(*c), c[1])
        pd = (d[0], ry(*d), d[1])
        add_quad_w(sc, [pa, pb, pc, pd], "RM_ZebraWhiteDE", uv_scale=2.0, expected_n=(0.0, 1.0, 0.0))
        n_emit += 1
    return n_emit


def _edge_dist_poly(px, pz, poly):
    """Distance from point to nearest polygon boundary edge (works inside and outside)."""
    d = 1e18
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        d = min(d, _dist_point_seg(px, pz, float(a[0]), float(a[1]), float(b[0]), float(b[1])))
    return d


def _point_in_tri_2d(p, a, b, c):
    """True if 2D point p lies inside CCW triangle (a, b, c) (inclusive)."""
    def _cr(u, v, w):
        return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
    return _cr(a, b, p) >= -1e-7 and _cr(b, c, p) >= -1e-7 and _cr(c, a, p) >= -1e-7


def _ear_clip_2d(poly):
    """Triangulate a simple (possibly non-convex) 2D polygon via ear clipping."""
    pts = [(float(p[0]), float(p[1])) for p in poly]
    n0 = len(pts)
    if n0 < 3:
        return []
    sa = sum(pts[i][0] * pts[(i + 1) % n0][1] - pts[(i + 1) % n0][0] * pts[i][1] for i in range(n0))
    if abs(sa) < 1e-4:
        return []
    if sa < 0.0:
        pts.reverse()
    tris = []
    guard = 0
    while len(pts) > 3 and guard < 400:
        guard += 1
        n = len(pts)
        ear_found = False
        for i in range(n):
            a = pts[(i - 1) % n]
            b = pts[i]
            c = pts[(i + 1) % n]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-6:
                continue
            bad = False
            for j in range(n):
                if j in ((i - 1) % n, i, (i + 1) % n):
                    continue
                if _point_in_tri_2d(pts[j], a, b, c):
                    bad = True
                    break
            if bad:
                continue
            tris.append((a, b, c))
            pts.pop(i)
            ear_found = True
            break
        if not ear_found:
            break
    if len(pts) == 3:
        tris.append((pts[0], pts[1], pts[2]))
    elif len(pts) > 3:
        # Degenerate remainder fallback: fan from centroid
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        c = (cx, cz)
        for i in range(len(pts)):
            tris.append((c, pts[i], pts[(i + 1) % len(pts)]))
    return tris


def add_roof_deck(sc, bh, mat="KS081_RoofDeckDE", inset=0.72):
    """Dark bitumen/gravel flat-roof deck overlay inside the parapet (replaces pale slab).
    Uses miter-inset footprint + ear-clipping so concave/irregular roofs are fully covered."""
    if bh is None:
        return False
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    n = len(fp)
    if n < 3:
        return False
    a0 = abs(_poly_area(fp))
    y = float(bh.eave_y) + 0.195
    inner = None
    sa0 = sum(fp[i][0] * fp[(i + 1) % n][1] - fp[(i + 1) % n][0] * fp[i][1] for i in range(n))
    sgn = 1.0 if sa0 >= 0.0 else -1.0
    for ins in (inset, inset * 0.7, inset * 0.45):
        # outward edge normals (mapkit hulls are usually CW in x,z -> flip by signed-area sign)
        outs = []
        for i in range(n):
            p0, p1 = fp[i], fp[(i + 1) % n]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz) or 1.0
            outs.append((sgn * dz / L, -sgn * dx / L))
        cand = []
        for i in range(n):
            ox = outs[i][0] + outs[(i - 1) % n][0]
            oz = outs[i][1] + outs[(i - 1) % n][1]
            # clamp miter length at sharp corners
            ml = math.hypot(ox, oz) or 1.0
            if ml > 1.6:
                ox *= 1.6 / ml
                oz *= 1.6 / ml
            cand.append((fp[i][0] - ox * ins, fp[i][1] - oz * ins))
        if abs(_poly_area(cand)) < 0.72 * a0:
            continue
        if not all(_poly_contains(px, pz, fp) for px, pz in cand):
            continue
        inner = cand
        break
    if inner is None:
        return False
    tris = _ear_clip_2d(inner)
    if not tris:
        return False
    for a, b, c in tris:
        if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 0.01:
            continue
        add_tri_w(sc, (a[0], y, a[1]), (b[0], y, b[1]), (c[0], y, c[1]), mat, uv_scale=4.0,
                  expected_n=(0.0, 1.0, 0.0))
    return True


def add_roof_hatch_boxes(sc, bh, spots, mat="KS081_MonitorRoofDE", hump_h=0.95):
    """Small rooftop skylight / freight elevator housings positioned inside footprint (u,v fractions)."""
    if bh is None:
        return 0
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    y = float(bh.eave_y) + 0.16
    n_add = 0
    for (uf, vf, hw, hd) in spots:
        px = x0 + (x1 - x0) * uf
        pz = z0 + (z1 - z0) * vf
        if not _box_inside_poly(px, pz, hw + 0.6, hd + 0.6, fp):
            continue
        add_wbox(sc, px - hw, px + hw, pz - hd, pz + hd, y - 0.25, y + hump_h, mat, uv_scale=2.4)
        add_wbox(sc, px - hw * 0.55, px + hw * 0.55, pz - hd * 0.55, pz + hd * 0.55, y + hump_h, y + hump_h + 0.18,
                 "KS081_SteelDarkDE", uv_scale=1.8)
        n_add += 1
    return n_add


def add_rooftop_sign(sc, bh, text, face_key=None, u_frac=0.5, hm=3.0, lift=1.05,
                     bg_rgb=(96, 28, 22), fg_rgb=(244, 240, 232), frame_mat="KS081_SteelDarkDE"):
    """Bold rooftop steel-frame hall sign standing on the parapet with lattice posts and braces."""
    if bh is None:
        return False
    items = _canonical_face_items(bh)
    if not items:
        return False
    fr = None
    if face_key is not None:
        cand = bh.faces.get(str(face_key))
        if cand is not None:
            fr = cand
    if fr is None:
        fr = items[0][1]
    L = float(fr["L"])
    if L < 6.0:
        return False
    aspect = 512.0 / 96.0
    wm = float(hm) * aspect
    max_w = max(5.0, L - 2.6)
    if wm > max_w:
        wm = max_w
        hm = wm / aspect
    uc = L * float(u_frac)
    u0 = max(1.1, min(L - 1.1 - wm, uc - wm * 0.5))
    u1 = u0 + wm
    uc = 0.5 * (u0 + u1)
    yt = float(fr["y_top"])
    eave = float(getattr(bh, "eave_y", yt))
    y0 = eave + float(lift)
    y1 = y0 + float(hm)
    d_board = 0.18
    # dark steel backing box + frame
    add_face_box(sc, fr, u0 - 0.14, u1 + 0.14, y0 - 0.12, y1 + 0.12, 0.01, d_board, frame_mat, uv_scale=1.6)
    # textured text face
    try:
        mat = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception:
        mat = "KS081_SignBlueDE"
    locs = [sc.to_local(*_face_pt(fr, u0, y0, d_board + 0.02)), sc.to_local(*_face_pt(fr, u1, y0, d_board + 0.02)),
            sc.to_local(*_face_pt(fr, u1, y1, d_board + 0.02)), sc.to_local(*_face_pt(fr, u0, y1, d_board + 0.02))]
    nx, nz = float(fr["nx"]), float(fr["nz"])
    p0, p1, p2 = locs[0], locs[1], locs[2]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if fn[0] * nx + fn[1] * (-nz) >= 0.0:
        pts = locs
    else:
        pts, uvs = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], mat, uvs=uvs, smooth=False)
    # roof-mounted steel lattice legs + struts + top/bottom rails + diagonal braces
    y_roof = eave + 0.02
    for k in range(3):
        lu = u0 + 0.55 + (u1 - u0 - 1.10) * k * 0.5
        pl = _face_pt(fr, lu, y_roof, -0.34)
        add_wbox(sc, pl[0] - 0.085, pl[0] + 0.085, pl[2] - 0.085, pl[2] + 0.085, y_roof - 0.30, y1 + 0.16,
                 frame_mat, uv_scale=2.0)
        for yy in (y0 + 0.16, y1 - 0.16):
            add_beam(sc, _face_pt(fr, lu, yy, -0.28), _face_pt(fr, lu, yy, 0.08), 0.07, 0.07, frame_mat)
    for yy in (y0 - 0.04, y1 + 0.06):
        add_beam(sc, _face_pt(fr, u0 - 0.18, yy, -0.22), _face_pt(fr, u1 + 0.18, yy, -0.22), 0.10, 0.10, frame_mat)
    for (bu, tu) in ((u0 + 0.55, u0 + 2.6), (u1 - 0.55, u1 - 2.6)):
        add_beam(sc, _face_pt(fr, bu, y_roof + 0.10, -0.32), _face_pt(fr, tu, y1 + 0.04, -0.18), 0.065, 0.065, frame_mat)
    return True


def _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, y0, y1, mat, uv_scale=1.0, skip_bottom=True):
    """Shared-vertex oriented box: 8 verts + 5/6 faces."""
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


def add_wheel_fast(sc, wx, wz, yaw_deg, lx, ly, y_center, radius, width,
                   tire_mat="CarTireDE", rim_mat="CarRimDE", segs=8):
    """Low-poly truck wheel (axis along local Y) seated flush on ground."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def loc(ax, ay, az):
        # local vehicle frame (X forward, Y left/north at yaw=0, Z up) -> world
        wx_ = wx + ax * c - ay * s
        wz_ = wz - (ax * s + ay * c)
        return sc.to_local(wx_, float(az), wz_)

    y_in, y_out = ly - width * 0.5, ly + width * 0.5
    ring_in, ring_out = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        dx, dz = math.cos(ang) * radius, math.sin(ang) * radius
        ring_in.append(sc.mesh.add_vert(*loc(lx + dx, y_in, y_center + dz)))
        ring_out.append(sc.mesh.add_vert(*loc(lx + dx, y_out, y_center + dz)))
    for i in range(segs):
        jn = (i + 1) % segs
        sc.mesh.add_face((ring_in[i], ring_out[i], ring_out[jn], ring_in[jn]), tire_mat,
                         uvs=[(0, 0), (0.2, 0), (0.2, 0.3), (0, 0.3)], smooth=True)
    # outer & inner cap discs (rim-colored ring + dark hub center omitted for compactness)
    rim_r = radius * 0.62
    for yy, sign in ((y_out, 1.0), (y_in, -1.0)):
        hub = sc.mesh.add_vert(*loc(lx, yy, y_center))
        outer_ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            outer_ring.append(sc.mesh.add_vert(*loc(lx + math.cos(ang) * radius, yy, y_center + math.sin(ang) * radius)))
        for i in range(segs):
            jn = (i + 1) % segs
            tri = (hub, outer_ring[i], outer_ring[jn]) if sign > 0 else (hub, outer_ring[jn], outer_ring[i])
            sc.mesh.add_face(tri, tire_mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
        rim_disc = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            rim_disc.append(sc.mesh.add_vert(*loc(lx + math.cos(ang) * rim_r, yy + sign * 0.012,
                                                   y_center + math.sin(ang) * rim_r)))
        rc = sc.mesh.add_vert(*loc(lx, yy + sign * 0.016, y_center))
        for i in range(segs):
            jn = (i + 1) % segs
            tri = (rc, rim_disc[i], rim_disc[jn]) if sign > 0 else (rc, rim_disc[jn], rim_disc[i])
            sc.mesh.add_face(tri, rim_mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)


def add_wheel_lite(sc, wx, wz, yaw_deg, lx, ly, y_center, radius, width, segs=6):
    """Compact grounded truck/forklift wheel: 6-seg tire band + one outer rim disc (28 tris)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def loc(ax, ay, az):
        wx_ = wx + ax * c - ay * s
        wz_ = wz - (ax * s + ay * c)
        return sc.to_local(wx_, float(az), wz_)

    y_in, y_out = ly - width * 0.5, ly + width * 0.5
    ring_in, ring_out = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        dx, dz = math.cos(ang) * radius, math.sin(ang) * radius
        ring_in.append(sc.mesh.add_vert(*loc(lx + dx, y_out, y_center + dz)))
        ring_out.append(sc.mesh.add_vert(*loc(lx + dx, y_in, y_center + dz)))
    for i in range(segs):
        jn = (i + 1) % segs
        sc.mesh.add_face((ring_in[i], ring_out[i], ring_out[jn], ring_in[jn]), "CarTireDE",
                         uvs=[(0, 0), (0.2, 0), (0.2, 0.3), (0, 0.3)], smooth=True)
    # outer face: rim disc (fan) inside tire ring (ring-to-rim quad band)
    rim_r = radius * 0.60
    hub = sc.mesh.add_vert(*loc(lx, y_out, y_center))
    rim_ring = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        rim_ring.append(sc.mesh.add_vert(*loc(lx + math.cos(ang) * rim_r, y_out, y_center + math.sin(ang) * rim_r)))
        if i == 0:
            pass
    # tire sidewall band: ring_in_i -> ring_in_{i+1} -> rim_{i+1} -> rim_i
    for i in range(segs):
        jn = (i + 1) % segs
        sc.mesh.add_face((ring_in[i], rim_ring[i], rim_ring[jn], ring_in[jn]), "CarTireDE",
                         uvs=[(0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)], smooth=False)
        sc.mesh.add_face((hub, rim_ring[jn], rim_ring[i]), "CarRimDE",
                         uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
    # inner cap disc (tire color) for closure
    hub_in = sc.mesh.add_vert(*loc(lx, y_in, y_center))
    for i in range(segs):
        jn = (i + 1) % segs
        sc.mesh.add_face((hub_in, ring_out[i], ring_out[jn]), "CarTireDE",
                         uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)


def add_box_truck(sc, wx, wz, yaw_deg, box_mat="KS081_TruckBodyDE", cab_mat="KS081_TruckRedDE",
                  L=7.0, W=2.36, H=3.28, eid="truck", lite_wheels=True):
    """Sculpted German industrial box truck / delivery lorry seated flush on a concrete pad.
    yaw_deg uses mapkit parked-car convention (local +X -> world (cos, -sin))."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wpt(lx, ly):
        return (wx + lx * c - ly * s, wz - (lx * s + ly * c))

    # Guard: strictly off live asphalt and inside clear yard
    for lx in (-L * 0.5, -1.0, 0.5, 1.5, L * 0.5):
        for ly in (-W * 0.5, 0.0, W * 0.5):
            px, pz = wpt(lx, ly)
            if sc.is_asphalt(px, pz):
                return False
    # Wheel contact elevations
    r_w, w_w = 0.44, 0.30
    axles = [(2.55, 0.0, 1.00), (-1.70, 0.0, 1.00), (-2.55, 0.0, 1.00)]
    wheel_ys = []
    for lx, side_off, _ in axles:
        for side in (-1.0, 1.0):
            px, pz = wpt(lx, side * (W * 0.5 - w_w * 0.52 + side_off))
            wheel_ys.append(float(sc.ground_y(px, pz)))
    base_y = max(wheel_ys) + 0.012
    y_wc = base_y - 0.022 + r_w  # slight embed eliminates any gap; wheel bottom sits at pad level
    # chassis rails & underbody skirt
    for ly0, ly1 in ((-0.86, 0.86),):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -L * 0.5 + 0.12, L * 0.5 - 0.20, ly0, ly1,
                                base_y + 0.52, base_y + 0.96, "KS081_SteelDarkDE", uv_scale=0.9)
    # rear under-run bumper + tail lights
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -L * 0.5 - 0.06, -L * 0.5 + 0.10, -W * 0.46, W * 0.46,
                            base_y + 0.42, base_y + 0.68, "KS081_SteelDarkDE", uv_scale=0.9)
    # cargo box
    box_l0, box_l1 = -L * 0.5, 0.62
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, box_l0, box_l1, -W * 0.5, W * 0.5,
                            base_y + 0.98, base_y + H, box_mat, uv_scale=0.55)
    # rear roll-up door panel + frame
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, box_l0 - 0.035, box_l0 + 0.02, -W * 0.44, W * 0.44,
                            base_y + 1.10, base_y + H - 0.16, "KS081_MonitorRoofDE", uv_scale=0.8)
    # roof ribs across cargo box
    for rx in (-2.8, -1.8, -0.8, 0.15):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, rx - 0.06, rx + 0.06, -W * 0.48, W * 0.48,
                                base_y + H, base_y + H + 0.06, "KS081_SteelDarkDE", uv_scale=1.0)
    # side accent stripe band
    for side in (-1.0, 1.0):
        y_in, y_out = sorted((side * (W * 0.5 - 0.005), side * (W * 0.5 + 0.025)))
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, box_l0 + 0.28, box_l1 - 0.28, y_in, y_out,
                                base_y + 1.38, base_y + 1.82, cab_mat, uv_scale=0.8)
    # cab lower + upper cabin
    cab_l0, cab_l1 = 0.72, L * 0.5 - 0.02
    cab_w = W * 0.5 - 0.055
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, cab_l0, cab_l1, -cab_w, cab_w,
                            base_y + 0.80, base_y + 2.98, cab_mat, uv_scale=0.55)
    # cab roof air deflector wedge (sloped beam slab above cab)
    add_beam(sc, (wpt(0.95, 0.0)[0], base_y + 3.36, wpt(0.95, 0.0)[1]),
             (wpt(L * 0.5 - 0.12, 0.0)[0], base_y + 2.98, wpt(L * 0.5 - 0.12, 0.0)[1]),
             cab_w * 2.0 - 0.12, 0.16, box_mat)
    # windshield (proud dark glass box on front face)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, cab_l1 - 0.02, cab_l1 + 0.05, -cab_w + 0.12, cab_w - 0.12,
                            base_y + 1.96, base_y + 2.72, "THA7WindowAtlasDE", uv_scale=0.5)
    # side door windows
    for side in (-1.0, 1.0):
        y_a, y_b = sorted((side * (cab_w - 0.01), side * (cab_w + 0.025)))
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, 1.72, 2.96, y_a, y_b,
                                base_y + 1.98, base_y + 2.62, "THA7WindowAtlasDE", uv_scale=0.5)
    # front grille + bumper + headlights
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, cab_l1 - 0.01, cab_l1 + 0.05, -cab_w * 0.72, cab_w * 0.72,
                            base_y + 1.02, base_y + 1.58, "KS081_SteelDarkDE", uv_scale=0.9)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, cab_l1 - 0.04, cab_l1 + 0.10, -cab_w - 0.03, cab_w + 0.03,
                            base_y + 0.44, base_y + 0.78, "KS081_SteelDarkDE", uv_scale=0.9)
    for side in (-1.0, 1.0):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, cab_l1, cab_l1 + 0.06,
                                side * cab_w * 0.78 - 0.20, side * cab_w * 0.78 + 0.20,
                                base_y + 0.88, base_y + 1.10, "GalvSteelDE", uv_scale=1.0)
    # mirrors
    for side in (-1.0, 1.0):
        mx0, mx1 = sorted((side * (cab_w + 0.02), side * (cab_w + 0.26)))
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, 2.92, 3.04, mx0, mx1,
                                base_y + 2.10, base_y + 2.62, "KS081_SteelDarkDE", uv_scale=1.0)
    # wheels: 2 front single + 4 rear twin (compact lite discs by default)
    _wf = add_wheel_lite if lite_wheels else add_wheel_fast
    for lx, side_off, _ in axles:
        for side in (-1.0, 1.0):
            ly = side * (W * 0.5 - w_w * 0.52)
            _wf(sc, wx, wz, yaw_deg, lx, ly, y_wc, r_w, w_w)
            if lx < -1.5:
                _wf(sc, wx, wz, yaw_deg, lx, ly - side * (w_w + 0.05), y_wc, r_w, w_w)
    # collision box (same convention as mapkit parked cars: yaw + 90)
    try:
        sc.register_collision_box(f"{sc.name}_{eid}_{len(sc.collision_boxes)+1:02d}", "vehicle",
                                  wx, wz, L, W, float(yaw_deg) + 90.0, max(wheel_ys) - 0.02, H + 0.10)
    except Exception:
        pass
    return True


def add_forklift(sc, wx, wz, yaw_deg=0.0, body_mat="KS081_ForkOrangeDE", eid="fork"):
    """Compact grounded counterbalance forklift (mast, forks, overhead guard, lite wheels, prop collider)."""
    if sc.is_asphalt(wx, wz):
        return False
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wpt(lx, ly):
        return (wx + lx * c - ly * s, wz - (lx * s + ly * c))

    gs = [float(sc.ground_y(*wpt(lx, ly))) for lx in (-1.5, 0.2, 1.9) for ly in (-0.55, 0.55)]
    base_y = max(gs) + 0.008
    r_w = 0.30
    y_wc = base_y - 0.02 + r_w
    # chassis counterweight body
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.55, 0.35, -0.55, 0.55, base_y + 0.20, base_y + 0.92, body_mat, uv_scale=0.8)
    # rear counterweight cap + driver seat + overhead guard (4 posts + roof)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.62, -1.30, -0.48, 0.48, base_y + 0.55, base_y + 1.18, "KS081_SteelDarkDE", uv_scale=1.0)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.75, -0.25, -0.30, 0.30, base_y + 0.92, base_y + 1.42, "KS081_SteelDarkDE", uv_scale=1.0)
    for px, py in ((-0.92, -0.46), (-0.92, 0.46), (0.18, -0.46), (0.18, 0.46)):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, px - 0.045, px + 0.045, py - 0.045, py + 0.045,
                                base_y + 0.92, base_y + 2.15, "KS081_SteelDarkDE", uv_scale=1.2)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -1.02, 0.28, -0.54, 0.54, base_y + 2.12, base_y + 2.20, "KS081_SteelDarkDE", uv_scale=1.0)
    # mast (twin uprights + crossbar + lift chains) at front
    for py in (-0.36, 0.36):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, 1.30, 1.46, py - 0.06, py + 0.06, base_y + 0.16, base_y + 3.05, "KS081_SteelDarkDE", uv_scale=1.2)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, 1.30, 1.46, -0.42, 0.42, base_y + 2.82, base_y + 2.96, "KS081_SteelDarkDE", uv_scale=1.2)
    # carriage + two steel forks (L-blades)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, 1.44, 1.54, -0.46, 0.46, base_y + 0.14, base_y + 0.86, "KS081_SteelDarkDE", uv_scale=1.0)
    for py in (-0.26, 0.26):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, 1.50, 2.38, py - 0.07, py + 0.07, base_y + 0.12, base_y + 0.18, "GalvSteelDE", uv_scale=1.0)
    # lite wheels
    for lx in (0.68, -1.08):
        for side in (-1.0, 1.0):
            add_wheel_lite(sc, wx, wz, yaw_deg, lx, side * 0.50, y_wc, r_w, 0.22, segs=6)
    try:
        sc.register_collision_box(f"{sc.name}_{eid}_{len(sc.collision_boxes)+1:02d}", "prop",
                                  wx, wz, 3.9, 1.3, float(yaw_deg), base_y - 0.1, 2.9)
    except Exception:
        pass
    return True


def add_transformer_cabinet(sc, wx, wz, yaw_deg=0.0, mat="KS081_CabinetGreenDE",
                            L=2.35, W=1.25, H=1.88, eid="cab"):
    """Grounded steel pad-mounted electrical distribution cabinet with cooling fins and warning plate."""
    if sc.is_asphalt(wx, wz):
        return False
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def wpt(lx, ly):
        return (wx + lx * c - ly * s, wz - (lx * s + ly * c))

    gs = [float(sc.ground_y(*wpt(lx, ly))) for lx in (-L * 0.45, L * 0.45) for ly in (-W * 0.45, W * 0.45)]
    gy_max = max(gs)
    gy_min = min(gs)
    base_y = gy_max + 0.02
    # concrete pad + steel cabinet body (bottom buried below lowest ground so it never floats)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -L * 0.5 - 0.10, L * 0.5 + 0.10, -W * 0.5 - 0.10, W * 0.5 + 0.10,
                            gy_min - 0.22, base_y + 0.10, "KS081_ConcreteDarkDE", uv_scale=0.8)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -L * 0.5, L * 0.5, -W * 0.5, W * 0.5,
                            base_y + 0.08, base_y + H, mat, uv_scale=0.7)
    # pitched rain cap
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -L * 0.5 - 0.07, L * 0.5 + 0.07, -W * 0.5 - 0.07, W * 0.5 + 0.07,
                            base_y + H, base_y + H + 0.13, "KS081_SteelDarkDE", uv_scale=0.8)
    # cooling fins (vertical ribs on both long sides)
    for side in (-1.0, 1.0):
        y_a, y_b = sorted((side * (W * 0.5 - 0.01), side * (W * 0.5 + 0.055)))
        for k in range(5):
            lx = -L * 0.36 + k * (L * 0.72 / 4.0)
            _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx - 0.07, lx + 0.07, y_a, y_b,
                                    base_y + 0.28, base_y + H - 0.14, "KS081_SteelDarkDE", uv_scale=2.2)
    # access doors on front (+X side) with handles
    for k, lyc in enumerate((-W * 0.23, W * 0.23)):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, L * 0.5 - 0.01, L * 0.5 + 0.035, lyc - W * 0.19, lyc + W * 0.19,
                                base_y + 0.22, base_y + H - 0.20, "KS081_CabinetGreyDE", uv_scale=0.8)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, L * 0.5 + 0.03, L * 0.5 + 0.07, lyc - 0.05, lyc + 0.05,
                                base_y + 0.95, base_y + 1.20, "KS081_SteelDarkDE", uv_scale=1.0)
    # yellow high-voltage warning plate on front
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, L * 0.5 + 0.035, L * 0.5 + 0.065, -0.16, 0.16,
                            base_y + 1.42, base_y + 1.72, "KS081_DockYellowDE", uv_scale=1.0)
    try:
        sc.register_collision_box(f"{sc.name}_{eid}_{len(sc.collision_boxes)+1:02d}", "prop",
                                  wx, wz, L + 0.2, W + 0.2, float(yaw_deg), gy_min, H + 0.15)
    except Exception:
        pass
    return True


def add_bollard_clean(sc, wx, wz, height=0.95):
    """Lightweight grounded steel dock bollard with two reflective bands."""
    if sc.is_asphalt(wx, wz):
        return False
    gy = float(sc.ground_y(wx, wz))
    add_wcyl(sc, wx, wz, gy - 0.14, gy + height, 0.075, "KS081_SteelDarkDE", segs=8, cap_top=True)
    add_wcyl(sc, wx, wz, gy + height - 0.16, gy + height - 0.04, 0.079, "GalvSteelDE", segs=8, cap_top=False)
    add_wcyl(sc, wx, wz, gy + height - 0.34, gy + height - 0.26, 0.079, "RedSteelDE", segs=8, cap_top=False)
    return True


def add_tex_quad_w(sc, pts_w, mat_name, expected_n=(0.0, 0.0, 1.0)):
    """World-space textured quad mapped 0..1 across the face (for signboards)."""
    pts = list(pts_w)
    locs = [sc.to_local(*p) for p in pts]
    nx, ny, nz = expected_n
    en = (nx, -nz, ny)
    p0, p1, p2 = locs[0], locs[1], locs[2]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if fn[0] * en[0] + fn[1] * en[1] + fn[2] * en[2] >= 0.0:
        p_use, uv_use = locs, uvs
    else:
        p_use, uv_use = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*q) for q in p_use], mat_name, uvs=uv_use, smooth=False)


def add_compact_bench(sc, wx, wz, yaw_deg=0.0, length=1.8):
    """Compact grounded German park bench (~120 verts vs 1344 for the full furniture kit):
    timber slats + galvanized steel frame + buried concrete feet."""
    if sc.is_asphalt(wx, wz):
        return False
    L = float(length)
    hl = 0.5 * L
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)

    def wpt(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))

    gs = [float(sc.ground_y(*wpt(lx, ly))) for lx in (-hl + 0.24, hl - 0.24) for ly in (-0.25, 0.25)]
    gy_max, gy_min = max(gs), min(gs)
    base_y = gy_max + 0.012
    for fx in (-hl + 0.24, hl - 0.24):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, fx - 0.11, fx + 0.11, -0.25, 0.25,
                                gy_min - 0.16, base_y + 0.10, "KS081_PlinthConcreteDE", uv_scale=1.6)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, fx - 0.032, fx + 0.032, 0.16, 0.22,
                                base_y + 0.08, base_y + 0.45, "KS081_RailGalvDE", uv_scale=1.4)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, fx - 0.032, fx + 0.032, -0.22, -0.16,
                                base_y + 0.08, base_y + 0.45, "KS081_RailGalvDE", uv_scale=1.4)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, fx - 0.028, fx + 0.028, -0.22, 0.22,
                                base_y + 0.40, base_y + 0.45, "KS081_RailGalvDE", uv_scale=1.4)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, fx - 0.028, fx + 0.028, -0.27, -0.21,
                                base_y + 0.44, base_y + 0.93, "KS081_RailGalvDE", uv_scale=1.4)
    for lyc in (-0.14, 0.0, 0.14):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.06, hl - 0.06, lyc - 0.055, lyc + 0.055,
                                base_y + 0.45, base_y + 0.49, "KS081_WoodPalletDE", uv_scale=1.4)
    for yy0, yy1 in ((0.64, 0.72), (0.80, 0.88)):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.06, hl - 0.06, -0.31, -0.275,
                                base_y + yy0, base_y + yy1, "KS081_WoodPalletDE", uv_scale=1.4)
    return True


def add_crate_cluster(sc, wx, wz, yaw_deg=0.0, eid="crate"):
    """Stacked wooden industrial cargo crates on a pallet base (~48 verts) with prop collider."""
    if sc.is_asphalt(wx, wz):
        return False
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)

    def wpt(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))

    gs = [float(sc.ground_y(*wpt(lx, ly))) for lx in (-0.78, 0.78) for ly in (-0.56, 0.56)]
    gy_min, gy_max = min(gs), max(gs)
    base_y = gy_max + 0.012
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.78, 0.78, -0.56, 0.56, gy_min - 0.08, base_y + 0.13,
                            "KS081_WoodPalletDE", uv_scale=1.6)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.72, 0.72, -0.50, 0.50, base_y + 0.13, base_y + 0.83,
                            "KS081_CrateWoodDE", uv_scale=1.2)
    for lx in (-0.36, 0.36):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx - 0.035, lx + 0.035, -0.515, 0.515,
                                base_y + 0.13, base_y + 0.835, "KS081_SteelDarkDE", uv_scale=1.4)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.55, 0.15, -0.38, 0.38, base_y + 0.83, base_y + 1.37,
                            "KS081_CrateWoodDE", uv_scale=1.2)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.58, 0.18, -0.41, 0.41, base_y + 1.30, base_y + 1.40,
                            "KS081_SteelDarkDE", uv_scale=1.4)
    try:
        sc.register_collision_box(f"{sc.name}_{eid}_{len(sc.collision_boxes)+1:02d}", "prop",
                                  wx, wz, 1.6, 1.15, float(yaw_deg), gy_min, 1.45)
    except Exception:
        pass
    return True


def add_yard_light_pole(sc, wx, wz, yaw_deg=0.0, height=7.6, eid="ypole"):
    """Grounded industrial yard floodlight mast (concrete footing, tapered galv post, twin LED heads)."""
    if sc.is_asphalt(wx, wz):
        return False
    gy = float(sc.ground_y(wx, wz))
    add_wcyl(sc, wx, wz, gy - 0.25, gy + 0.38, 0.24, "KS081_PlinthConcreteDE", segs=8, cap_top=True)
    add_wcyl(sc, wx, wz, gy + 0.30, gy + height, 0.085, "KS081_RailGalvDE", segs=8, cap_top=True)
    _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -0.05, 1.08, -0.09, 0.09, gy + height - 0.10, gy + height + 0.02,
                            "GalvSteelDE", uv_scale=1.6)
    for lx in (0.55, 1.02):
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx - 0.16, lx + 0.16, -0.13, 0.13, gy + height - 0.03, gy + height + 0.20,
                                "KS081_SteelDarkDE", uv_scale=1.6)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, lx - 0.13, lx + 0.13, -0.10, 0.10, gy + height - 0.11, gy + height - 0.025,
                                "KS081_LampGlowDE", uv_scale=1.2, skip_bottom=False)
    try:
        sc.register_collision_box(f"{sc.name}_{eid}_{len(sc.collision_boxes)+1:02d}", "prop",
                                  wx, wz, 0.5, 0.5, float(yaw_deg), gy - 0.1, height)
    except Exception:
        pass
    return True


def add_lite_vehicle(sc, wx, wz, yaw_deg, style="van", color=(192, 195, 198), eid="lvc"):
    """Compact grounded parked van/hatchback (~190 verts vs ~1100 for the full car loft) for yard fleet
    fill-in; wings 6-seg lite wheels seated flush and registers a vehicle collider."""
    if sc.is_asphalt(wx, wz):
        return False
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w, w_w = 4.95, 1.92, 1.96, 0.34, 0.22
    else:
        L, W, H, r_w, w_w = 4.45, 1.78, 1.46, 0.31, 0.21
    a = math.radians(float(yaw_deg))
    ca, sa = math.cos(a), math.sin(a)

    def wpt(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))

    axles = (L * 0.30, -L * 0.30)
    hw = W * 0.5
    hl = L * 0.5
    w_ys = [float(sc.ground_y(*wpt(lx, side * (hw - w_w * 0.52)))) for lx in axles for side in (-1.0, 1.0)]
    base_y = max(w_ys) + 0.012
    y_wc = base_y - 0.022 + r_w
    paint = sc.mat_bank.register_car_paint(tuple(float(c) / 255.0 for c in color[:3]))
    if style == "van":
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl, hl - 0.02, -hw, hw, base_y + 0.26, base_y + 1.02, paint, uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.04, hl - 1.05, -hw + 0.03, hw - 0.03, base_y + 1.02, base_y + H, paint, uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 1.05, hl - 0.02, -hw + 0.06, hw - 0.06, base_y + 0.86, base_y + 1.16, paint, uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 1.10, hl - 1.01, -hw + 0.14, hw - 0.14, base_y + 1.16, base_y + 1.82, "THA7WindowAtlasDE", uv_scale=0.5)
        for side in (-1.0, 1.0):
            ya, yb = sorted((side * (hw - 0.015), side * (hw + 0.022)))
            _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 1.95, hl - 1.10, ya, yb, base_y + 1.16, base_y + 1.80, "THA7WindowAtlasDE", uv_scale=0.5)
            _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.55, hl - 2.05, ya, yb, base_y + 1.22, base_y + 1.80, "THA7WindowAtlasDE", uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl - 0.025, -hl + 0.05, -hw + 0.22, hw - 0.22, base_y + 1.32, base_y + 1.80, "THA7WindowAtlasDE", uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 0.02, hl + 0.09, -hw + 0.02, hw - 0.02, base_y + 0.30, base_y + 0.60, "KS081_SteelDarkDE", uv_scale=0.9)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl - 0.08, -hl + 0.04, -hw + 0.02, hw - 0.02, base_y + 0.32, base_y + 0.58, "KS081_SteelDarkDE", uv_scale=0.9)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 0.03, hl + 0.045, -hw + 0.42, hw - 0.42, base_y + 0.72, base_y + 0.94, "KS081_SteelDarkDE", uv_scale=0.9)
        for side in (-1.0, 1.0):
            _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 0.015, hl + 0.06,
                                    side * (hw - 0.36) - 0.16, side * (hw - 0.36) + 0.16,
                                    base_y + 0.72, base_y + 0.92, "KS081_LampGlowDE", uv_scale=1.2)
    else:
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl, hl, -hw, hw, base_y + 0.24, base_y + 0.86, paint, uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.42, hl - 0.85, -hw + 0.06, hw - 0.06, base_y + 0.86, base_y + H, paint, uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 0.90, hl - 0.81, -hw + 0.14, hw - 0.14, base_y + 0.92, base_y + H - 0.08, "THA7WindowAtlasDE", uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.38, -hl + 0.46, -hw + 0.16, hw - 0.16, base_y + 0.94, base_y + H - 0.08, "THA7WindowAtlasDE", uv_scale=0.5)
        for side in (-1.0, 1.0):
            ya, yb = sorted((side * (hw - 0.02), side * (hw + 0.024)))
            _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl + 0.55, hl - 0.95, ya, yb, base_y + 0.92, base_y + H - 0.08, "THA7WindowAtlasDE", uv_scale=0.5)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, hl - 0.02, hl + 0.08, -hw + 0.02, hw - 0.02, base_y + 0.26, base_y + 0.50, "KS081_SteelDarkDE", uv_scale=0.9)
        _emit_oriented_box_fast(sc, wx, wz, yaw_deg, -hl - 0.07, -hl + 0.03, -hw + 0.02, hw - 0.02, base_y + 0.28, base_y + 0.50, "KS081_SteelDarkDE", uv_scale=0.9)
    for lx in axles:
        for side in (-1.0, 1.0):
            ly = side * (hw - w_w * 0.52)
            add_wheel_lite(sc, wx, wz, yaw_deg, lx, ly, y_wc, r_w, w_w)
    try:
        sc.register_collision_box(f"{sc.name}_{eid}_{len(sc.collision_boxes)+1:02d}", "vehicle",
                                  wx, wz, L, W, float(yaw_deg) + 90.0, max(w_ys) - 0.02, H + 0.10)
    except Exception:
        pass
    return True


def add_yard_apron(sc, cx, cz, w, d, mat="KS081_ApronConcreteDE"):
    """Conformal sunlit concrete yard apron (5x3 grid) strictly off asphalt, flush with terrain."""
    nx_c, nz_c = 5, 3
    pts = [[None] * (nz_c + 1) for _ in range(nx_c + 1)]
    for i in range(nx_c + 1):
        for j in range(nz_c + 1):
            px = cx - w * 0.5 + w * i / nx_c
            pz = cz - d * 0.5 + d * j / nz_c
            if sc.is_asphalt(px, pz):
                return False
            pts[i][j] = (px, float(sc.ground_y(px, pz)) + 0.028, pz)
    # also check cell centers
    for i in range(nx_c):
        for j in range(nz_c):
            mx = 0.25 * (pts[i][j][0] + pts[i + 1][j][0] + pts[i][j + 1][0] + pts[i + 1][j + 1][0])
            mz = 0.25 * (pts[i][j][2] + pts[i + 1][j][2] + pts[i][j + 1][2] + pts[i + 1][j + 1][2])
            if sc.is_asphalt(mx, mz):
                return False
    for i in range(nx_c):
        for j in range(nz_c):
            p00, p10, p11, p01 = pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]
            add_quad_w(sc, [p00, p10, p11, p01], mat, uv_scale=3.0, expected_n=(0.0, 1.0, 0.0))
    return True


def add_container(sc, wx, wz, yaw_deg, L=5.8, W=2.35, H=2.55, mat="KS081_SignBlueDE"):
    """Grounded steel industrial container (bottom embedded 0.14m below terrain)."""
    gy = float(sc.ground_y(wx, wz))
    if sc.is_asphalt(wx, wz):
        return False
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    def P(u, v, y):
        return (wx + u * ca - v * sa, y, wz + u * sa + v * ca)
    y0, y1 = gy - 0.14, gy + H
    hl, hw = L * 0.5, W * 0.5
    # top & bottom
    add_quad_w(sc, [P(-hl, -hw, y1), P(hl, -hw, y1), P(hl, hw, y1), P(-hl, hw, y1)], mat, 2.0, expected_n=(0, 1, 0))
    # long sides (normals (-sa, ca) and (sa, -ca))
    add_quad_w(sc, [P(-hl, -hw, y0), P(hl, -hw, y0), P(hl, -hw, y1), P(-hl, -hw, y1)], mat, 2.0, expected_n=(sa, 0, -ca))
    add_quad_w(sc, [P(hl, hw, y0), P(-hl, hw, y0), P(-hl, hw, y1), P(hl, hw, y1)], mat, 2.0, expected_n=(-sa, 0, ca))
    # ends (normals (ca, sa) and (-ca, -sa))
    add_quad_w(sc, [P(hl, -hw, y0), P(hl, hw, y0), P(hl, hw, y1), P(hl, -hw, y1)], mat, 2.0, expected_n=(ca, 0, sa))
    add_quad_w(sc, [P(-hl, hw, y0), P(-hl, -hw, y0), P(-hl, -hw, y1), P(-hl, hw, y1)], mat, 2.0, expected_n=(-ca, 0, -sa))
    return True


def add_beam(sc, p0, p1, w, h, mat, uv_scale=2.0):
    """Free 3D oriented steel beam between world points p0 and p1."""
    a = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if L < 0.05:
        return
    a = (a[0] / L, a[1] / L, a[2] / L)
    uh = (1.0, 0.0, 0.0) if abs(a[1]) > 0.9 else (0.0, 1.0, 0.0)
    sx = uh[1] * a[2] - uh[2] * a[1]
    sy = uh[2] * a[0] - uh[0] * a[2]
    sz = uh[0] * a[1] - uh[1] * a[0]
    sl = math.sqrt(sx * sx + sy * sy + sz * sz) or 1.0
    sx, sy, sz = sx / sl, sy / sl, sz / sl
    ux = a[1] * sz - a[2] * sy
    uy = a[2] * sx - a[0] * sz
    uz = a[0] * sy - a[1] * sx
    hw, hh = 0.5 * w, 0.5 * h

    def C(base, sgn_s, sgn_u):
        return (base[0] + sx * hw * sgn_s + ux * hh * sgn_u,
                base[1] + sy * hw * sgn_s + uy * hh * sgn_u,
                base[2] + sz * hw * sgn_s + uz * hh * sgn_u)

    c0 = [C(p0, s, u) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    c1 = [C(p1, s, u) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2]))
    faces = [
        ((0, 1, 2, 3), (-a[0], -a[1], -a[2]), (c0[0], c0[1], c0[2], c0[3])),
        ((0, 1, 2, 3), (a[0], a[1], a[2]), (c1[0], c1[1], c1[2], c1[3])),
        ((0, 1, 2, 3), (-sx, -sy, -sz), (c0[0], c1[0], c1[1], c0[1])),
        ((0, 1, 2, 3), (sx, sy, sz), (c0[2], c1[2], c1[3], c0[3])),
        ((0, 1, 2, 3), (-ux, -uy, -uz), (c0[0], c0[3], c1[3], c1[0])),
        ((0, 1, 2, 3), (ux, uy, uz), (c0[1], c0[2], c1[2], c1[1])),
    ]
    for _, nrm, pts in faces:
        add_quad_w(sc, list(pts), mat, uv_scale=uv_scale, expected_n=nrm)


def add_hcyl(sc, p0, p1, radius, mat, segs=10, cap_ends=False):
    """Horizontal/inclined pipe between two world points (p0, p1)."""
    a = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    L = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if L < 0.05:
        return
    a = (a[0] / L, a[1] / L, a[2] / L)
    uh = (1.0, 0.0, 0.0) if abs(a[1]) > 0.9 else (0.0, 1.0, 0.0)
    sx = uh[1] * a[2] - uh[2] * a[1]
    sy = uh[2] * a[0] - uh[0] * a[2]
    sz = uh[0] * a[1] - uh[1] * a[0]
    sl = math.sqrt(sx * sx + sy * sy + sz * sz) or 1.0
    sx, sy, sz = sx / sl, sy / sl, sz / sl
    ux = a[1] * sz - a[2] * sy
    uy = a[2] * sx - a[0] * sz
    uz = a[0] * sy - a[1] * sx
    ring0, ring1 = [], []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
        ox, oy, oz = sx * ca + ux * sa, sy * ca + uy * sa, sz * ca + uz * sa
        ring0.append((p0[0] + ox, p0[1] + oy, p0[2] + oz))
        ring1.append((p1[0] + ox, p1[1] + oy, p1[2] + oz))
    for k in range(segs):
        kn = (k + 1) % segs
        am = 2.0 * math.pi * (k + 0.5) / segs
        ca, sa = math.cos(am), math.sin(am)
        nrm = (sx * ca + ux * sa, sy * ca + uy * sa, sz * ca + uz * sa)
        add_quad_w(sc, [ring0[k], ring0[kn], ring1[kn], ring1[k]], mat, uv_scale=1.6, expected_n=nrm, smooth=True)
    if cap_ends:
        c0 = (p0[0], p0[1], p0[2]); c1 = (p1[0], p1[1], p1[2])
        for k in range(segs):
            kn = (k + 1) % segs
            add_tri_w(sc, c0, ring0[k], ring0[kn], mat, uv_scale=1.6, expected_n=(-a[0], -a[1], -a[2]))
            add_tri_w(sc, c1, ring1[kn], ring1[k], mat, uv_scale=1.6, expected_n=(a[0], a[1], a[2]))


def add_steam_pipe_bridge(sc, x0=5191.8, x1=5197.8, z_a=-7798.9, z_b=-7808.9,
                          y_bot=172.65, y_top=176.40):
    """Elevated steel-truss / insulated steam pipe bridge linking the two uLl7 wings
    cleanly above FSB service road #39 (underside 172.65 = 5.90 m above road_y 166.75).
    Support piers stand in the clear yard gaps north (-7800.25) and south (-7806.60)
    of the live asphalt band (-7805.2..-7801.1), never inside the wings or on the road."""
    # End concrete plinth pads + vertical steel legs in the clear gaps off the asphalt.
    # Cycle 5: tall light-concrete pier plinths with yellow/black hazard bands + steel sleeves
    # so the underpass reads brightly instead of a dark silhouette.
    for zp, z_wall in ((-7800.25, -7799.4), (-7806.60, -7808.0)):
        gy = float(sc.ground_y(0.5 * (x0 + x1), zp))
        add_wbox(sc, x0 - 0.12, x1 + 0.12, zp - 0.52, zp + 0.52, gy - 0.40, gy + 0.42, "KS081_PlinthConcreteDE", uv_scale=2.0)
        # sloped/chamfered upper plinth body rising 2.1 m up the pier (lit concrete)
        add_wbox(sc, x0 - 0.04, x1 + 0.04, zp - 0.44, zp + 0.44, gy + 0.42, gy + 2.30, "KS081_PlinthConcreteDE", uv_scale=2.2)
        # two hazard stripe bands wrapping the plinth
        for yy in (gy + 0.62, gy + 1.72):
            add_wbox(sc, x0 - 0.075, x1 + 0.075, zp - 0.475, zp + 0.475, yy, yy + 0.34, "KS081_WarnStripeDE", uv_scale=1.4)
        for xc in (x0 + 0.28, x1 - 0.28):
            # galvanized steel leg sleeve above plinth up to the truss
            add_wbox(sc, xc - 0.20, xc + 0.20, zp - 0.20, zp + 0.20, gy + 2.28, y_bot + 0.22, "KS081_RailGalvDE", uv_scale=2.0)
            # upper dark sleeve + cap plate under truss
            add_wbox(sc, xc - 0.27, xc + 0.27, zp - 0.27, zp + 0.27, y_bot - 0.35, y_bot + 0.20, "KS081_SteelDarkDE", uv_scale=2.0)
            # wall anchor stub into the adjacent wing wall
            za_ = z_wall + (-0.25 if z_wall > zp else 0.25)
            add_wbox(sc, xc - 0.14, xc + 0.14, min(zp, za_), max(zp, za_), y_bot + 0.02, y_bot + 0.36,
                     "KS081_SteelDarkDE", uv_scale=2.0)
        # cross braces between legs (galvanized, catching sunlight)
        add_beam(sc, (x0 + 0.28, gy + 2.35, zp), (x1 - 0.28, y_bot - 1.1, zp), 0.15, 0.15, "KS081_RailGalvDE")
        add_beam(sc, (x1 - 0.28, gy + 2.35, zp), (x0 + 0.28, y_bot - 1.1, zp), 0.15, 0.15, "KS081_RailGalvDE")
        # mid horizontal tie beam between leg sleeves
        add_wbox(sc, x0 + 0.28, x1 - 0.28, zp - 0.09, zp + 0.09, y_bot - 1.85, y_bot - 1.67, "KS081_RailGalvDE", uv_scale=1.8)
    # Bottom and top chords along both side trusses
    for xc in (x0 + 0.22, x1 - 0.22):
        add_wbox(sc, xc - 0.16, xc + 0.16, z_a, z_b, y_bot, y_bot + 0.40, "KS081_SteelDarkDE", uv_scale=2.2)
        add_wbox(sc, xc - 0.15, xc + 0.15, z_a, z_b, y_top - 0.38, y_top, "KS081_SteelDarkDE", uv_scale=2.2)
    # Truss verticals, diagonals and cross frames every 1.4 m
    n_pan = 6
    zs_panels = [z_a + (z_b - z_a) * i / n_pan for i in range(n_pan + 1)]
    y_bc = y_bot + 0.40
    y_tc = y_top - 0.38
    for i, zp in enumerate(zs_panels):
        for xc in (x0 + 0.22, x1 - 0.22):
            add_wbox(sc, xc - 0.085, xc + 0.085, zp - 0.085, zp + 0.085, y_bot + 0.35, y_top - 0.30,
                     "KS081_SteelDarkDE", uv_scale=2.0)
        # top cross-frame beam
        add_wbox(sc, x0 + 0.18, x1 - 0.18, zp - 0.075, zp + 0.075, y_top - 0.34, y_top - 0.08,
                 "KS081_SteelDarkDE", uv_scale=2.2)
        if i < n_pan:
            zn = zs_panels[i + 1]
            sgn = 1.0 if i % 2 == 0 else -1.0
            for xc in (x0 + 0.22, x1 - 0.22):
                ya = y_bc if sgn > 0 else y_tc
                yb = y_tc if sgn > 0 else y_bc
                add_beam(sc, (xc, ya, zp + 0.14), (xc, yb, zn - 0.14), 0.11, 0.11, "KS081_SteelDarkDE")
            # bottom cross beam under pipes
            add_wbox(sc, x0 + 0.18, x1 - 0.18, zp - 0.06, zp + 0.06, y_bot + 0.38, y_bot + 0.54,
                     "KS081_SteelDarkDE", uv_scale=2.2)
    # Truss knee braces at corners
    for xc in (x0 + 0.22, x1 - 0.22):
        for zp, zn in ((z_a, zs_panels[1]), (z_b, zs_panels[-2])):
            add_beam(sc, (xc, y_bot + 0.42, zp), (xc, y_top - 0.42, zp + (0.8 if zp == z_a else -0.8)),
                     0.10, 0.10, "KS081_SteelDarkDE")
    # Corrugated-look steel roof deck + bright fascia bands (Cycle 6: lighter cladding + lit trim)
    add_wbox(sc, x0 - 0.28, x1 + 0.28, z_a - 0.25, z_b + 0.25, y_top - 0.03, y_top + 0.22, "KS081_MonitorRoofDE", uv_scale=2.4)
    # bright painted steel fascia bands along both long roof edges and both portals
    for xf0, xf1 in ((x0 - 0.36, x0 - 0.24), (x1 + 0.24, x1 + 0.36)):
        add_wbox(sc, xf0, xf1, z_a - 0.30, z_b + 0.30, y_top - 0.24, y_top + 0.28, "KS081_PlinthConcreteDE", uv_scale=2.0)
        add_wbox(sc, xf0 - 0.015, xf1 + 0.015, z_a - 0.30, z_b + 0.30, y_top + 0.02, y_top + 0.14, "KS081_LampGlowDE", uv_scale=2.0)
    for zf0, zf1 in ((z_a - 0.42, z_a - 0.24), (z_b + 0.24, z_b + 0.42)):
        add_wbox(sc, x0 - 0.34, x1 + 0.34, zf0, zf1, y_top - 0.24, y_top + 0.34, "KS081_PlinthConcreteDE", uv_scale=2.0)
        add_wbox(sc, x0 - 0.34, x1 + 0.34, zf0 - 0.015, zf1 + 0.015, y_top + 0.04, y_top + 0.18, "KS081_LampGlowDE", uv_scale=2.0)
    # under-bridge floodlight fixtures on the bottom chords (warm visible luminaires + brackets)
    for xf in (x0 + 0.22, x1 - 0.22):
        for zf in (z_a + 1.9, 0.5 * (z_a + z_b) - 0.4, z_b - 1.9):
            add_wbox(sc, xf - 0.13, xf + 0.13, zf - 0.24, zf + 0.24, y_bot - 0.10, y_bot + 0.22, "KS081_SteelDarkDE", uv_scale=1.6)
            add_wbox(sc, xf - 0.10, xf + 0.10, zf - 0.20, zf + 0.20, y_bot - 0.155, y_bot - 0.095, "KS081_LampGlowDE", uv_scale=1.2)
    # portal sign band on the west face (visible from service-road approach)
    try:
        mat_b = sc.mat_bank.make_shop_sign_tex("HENSCHEL WERK", bg_rgb=(116, 26, 20), fg_rgb=(246, 240, 228))
        add_tex_quad_w(sc, [(x0 - 0.37, y_top - 0.22, 0.5 * (z_a + z_b) - 2.6),
                            (x0 - 0.37, y_top - 0.22, 0.5 * (z_a + z_b) + 2.6),
                            (x0 - 0.37, y_top + 0.26, 0.5 * (z_a + z_b) + 2.6),
                            (x0 - 0.37, y_top + 0.26, 0.5 * (z_a + z_b) - 2.6)], mat_b, expected_n=(-1.0, 0.0, 0.0))
    except Exception:
        pass
    # Insulated steam mains (3 large pipes) + smaller service pipes
    pipe_defs = [
        (0.5 * (x0 + x1) - 1.55, y_bot + 1.62, 0.46, "KS081_BridgePipeDE"),
        (0.5 * (x0 + x1),        y_bot + 1.48, 0.34, "KS081_BridgeTrimDE"),
        (0.5 * (x0 + x1) + 1.55, y_bot + 1.62, 0.46, "KS081_BridgePipeDE"),
        (0.5 * (x0 + x1) - 2.30, y_bot + 1.22, 0.16, "KS081_BridgePipeDE"),
        (0.5 * (x0 + x1) + 2.30, y_bot + 1.22, 0.16, "KS081_BridgePipeDE"),
    ]
    for px, py, pr, pmat in pipe_defs:
        add_hcyl(sc, (px, py, z_a - 0.35), (px, py, z_b + 0.35), pr, pmat, segs=10)
        # expansion flanges / insulation bands
        for zp in (z_a + 0.8, 0.5 * (z_a + z_b), z_b - 0.8):
            add_hcyl(sc, (px, py, zp - 0.12), (px, py, zp + 0.12), pr + 0.085, "KS081_SteelDarkDE", segs=10, cap_ends=True)
    # Pipe saddle brackets on bottom cross beams
    for zp in (z_a + 0.75, z_a + (z_b - z_a) * 0.37, z_a + (z_b - z_a) * 0.64, z_b - 0.75):
        add_wbox(sc, x0 + 0.35, x1 - 0.35, zp - 0.07, zp + 0.07, y_bot + 0.92, y_bot + 1.02, "KS081_SteelDarkDE", uv_scale=2.2)
        for px in (0.5 * (x0 + x1) - 1.55, 0.5 * (x0 + x1) + 1.55):
            add_wbox(sc, px - 0.50, px + 0.50, zp - 0.10, zp + 0.10, y_bot + 0.98, y_bot + 1.20, "KS081_BridgeTrimDE", uv_scale=2.0)


def add_roof_pipe_rack(sc, bh, cx, cz, length=13.0, along_x=True, mat_pipe="KS081_BridgePipeDE"):
    """Rooftop boiler-house steam pipe rack with steel supports on a flat roof."""
    eave = float(bh.eave_y)
    base = eave + 0.04
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    n_sup = max(2, int(length / 3.4) + 1)
    for i in range(n_sup):
        t = (i / (n_sup - 1) - 0.5) if n_sup > 1 else 0.0
        if along_x:
            px, pz = cx + t * length, cz
            if not _box_inside_poly(px, pz, 0.75, 0.75, fp):
                continue
            for dz in (-0.55, 0.55):
                add_wbox(sc, px - 0.085, px + 0.085, pz + dz - 0.085, pz + dz + 0.085, base - 0.25, base + 1.38,
                         "KS081_BridgeSteelDE", uv_scale=2.0)
            add_wbox(sc, px - 0.12, px + 0.12, pz - 0.66, pz + 0.66, base + 1.34, base + 1.48, "KS081_BridgeSteelDE", uv_scale=2.0)
        else:
            px, pz = cx, cz + t * length
            if not _box_inside_poly(px, pz, 0.75, 0.75, fp):
                continue
            for dx in (-0.55, 0.55):
                add_wbox(sc, px + dx - 0.085, px + dx + 0.085, pz - 0.085, pz + 0.085, base - 0.25, base + 1.38,
                         "KS081_BridgeSteelDE", uv_scale=2.0)
            add_wbox(sc, px - 0.66, px + 0.66, pz - 0.12, pz + 0.12, base + 1.34, base + 1.48, "KS081_BridgeSteelDE", uv_scale=2.0)
    if along_x:
        if not _box_inside_poly(cx, cz, length * 0.5, 0.7, fp):
            return
        for dz, pr, pm in ((-0.30, 0.27, mat_pipe), (0.30, 0.23, "KS081_BridgeTrimDE")):
            add_hcyl(sc, (cx - length * 0.5, base + 1.78, cz + dz), (cx + length * 0.5, base + 1.78, cz + dz), pr, pm, segs=8)
    else:
        if not _box_inside_poly(cx, cz, 0.7, length * 0.5, fp):
            return
        for dx, pr, pm in ((-0.30, 0.27, mat_pipe), (0.30, 0.23, "KS081_BridgeTrimDE")):
            add_hcyl(sc, (cx + dx, base + 1.78, cz - length * 0.5), (cx + dx, base + 1.78, cz + length * 0.5), pr, pm, segs=8)


def add_wall_dock_canopies(sc, bh, n=2, height=4.7, out=3.1, mat="KS081_MonitorRoofDE", bounds=None):
    """Freestanding-attached loading-dock canopy slabs projecting from the longest hall face."""
    items = _canonical_face_items(bh)
    if not items:
        return
    fr = items[0][1]
    L = float(fr["L"])
    if L < 10.0:
        return
    yb = float(fr["y_base"])
    wseg = min(5.4, (L - 2.0) / max(1, n) - 0.5)
    margin = min(4.5, L * 0.15)
    usable = max(4.0, L - 2.0 * margin)
    for k in range(n):
        uc = margin + usable * ((k + 0.5) / n)
        u0, u1 = uc - wseg * 0.5, uc + wseg * 0.5
        # Guard: never project canopy over live GM_ASPHALT or outside zone bounds
        blocked = False
        for uu in (u0, uc, u1):
            for dd in (0.6, 1.4, 2.1, out - 0.2, out + 0.12):
                pp = _face_pt(fr, uu, yb, dd)
                try:
                    if sc.is_asphalt(pp[0], pp[2]):
                        blocked = True
                        break
                    if bounds is not None:
                        bx0, bx1, bz0, bz1 = bounds
                        if not (bx0 + 0.6 <= pp[0] <= bx1 - 0.6 and bz0 + 0.6 <= pp[2] <= bz1 - 0.6):
                            blocked = True
                            break
                except Exception:
                    pass
            if blocked:
                break
        if blocked:
            continue
        # canopy slab projecting out 3 m from the wall (lower face 4.7 m above ground, embedded at wall d=0.01)
        add_face_box(sc, fr, u0, u1, yb + height, yb + height + 0.22, 0.01, out, mat, uv_scale=3.0)
        # outer steel fascia beam
        add_face_box(sc, fr, u0 - 0.06, u1 + 0.06, yb + height - 0.20, yb + height + 0.02, out - 0.07, out + 0.11,
                     "KS081_SteelDarkDE", uv_scale=2.0)
        # two steel tie rods back to wall above canopy
        for uu in (u0 + 0.35, u1 - 0.35):
            p_wall = _face_pt(fr, uu, yb + height + 1.45, 0.05)
            p_edge = _face_pt(fr, uu, yb + height + 0.18, out - 0.18)
            add_beam(sc, p_wall, p_edge, 0.075, 0.075, "KS081_SteelDarkDE")


def add_parapet_coping(sc, bh, mat="KS081_ConcreteLightDE"):
    """Projecting parapet coping band around a flat-roofed building."""
    for fk, fr in _canonical_face_items(bh):
        L = float(fr["L"])
        if L < 4.0:
            continue
        yt = float(fr["y_top"])
        add_face_box(sc, fr, 0.0, L, yt + 0.28, yt + 0.68, 0.10, 0.36, mat, uv_scale=2.2)


def add_flat_roof_kit(sc, bh, wall_mat="plaster_grey_de"):
    """Rooftop hatch, exhaust stack/chimney and parapet coping on smaller flat-roofed shells."""
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    roof_y = float(bh.eave_y) + 0.04
    # roof hatch
    if _box_inside_poly(cx + 0.9, cz - 0.5, 0.65, 0.55, fp):
        add_wbox(sc, cx + 0.25, cx + 1.55, cz - 1.05, cz + 0.05, roof_y - 0.35, roof_y + 0.52, "KS081_SteelDarkDE", uv_scale=2.0)
    # brick / steel stack with cap
    sx_, sz_ = cx - 0.8, cz + 0.6
    if _box_inside_poly(sx_, sz_, 0.42, 0.42, fp):
        mat = "KS081_BrickDarkDE" if "brick" in wall_mat else "KS081_ConcreteDarkDE"
        add_wbox(sc, sx_ - 0.36, sx_ + 0.36, sz_ - 0.36, sz_ + 0.36, roof_y - 0.35, roof_y + 1.55, mat, uv_scale=2.2)
        add_wbox(sc, sx_ - 0.48, sx_ + 0.48, sz_ - 0.48, sz_ + 0.48, roof_y + 1.55, roof_y + 1.72, "KS081_ConcreteLightDE", uv_scale=2.0)
        add_wbox(sc, sx_ - 0.22, sx_ + 0.22, sz_ - 0.22, sz_ + 0.22, roof_y + 1.72, roof_y + 1.95, "KS081_SteelDarkDE", uv_scale=2.0)


def add_pallet_stack(sc, wx, wz, yaw_deg=0.0):
    """Grounded wooden pallet + stacked cargo crates."""
    gy = float(sc.ground_y(wx, wz))
    if sc.is_asphalt(wx, wz):
        return False
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def P(u, v, y):
        return (wx + u * ca - v * sa, y, wz + u * sa + v * ca)

    def box(u0, u1, v0, v1, y0, y1, mat):
        hw_u, hw_v = 0.5 * (u1 - u0), 0.5 * (v1 - v0)
        cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        pts = [P(cu - hw_u, cv - hw_v, y0), P(cu + hw_u, cv - hw_v, y0), P(cu + hw_u, cv + hw_v, y0), P(cu - hw_u, cv + hw_v, y0)]
        add_quad_w(sc, [(p[0], y1, p[2]) for p in pts], mat, 2.0, expected_n=(0, 1, 0))
        sides = [
            (pts[0], pts[1], (sa, 0, -ca)), (pts[1], pts[2], (ca, 0, sa)),
            (pts[2], pts[3], (-sa, 0, ca)), (pts[3], pts[0], (-ca, 0, -sa)),
        ]
        for p_a, p_b, nrm in sides:
            add_quad_w(sc, [(p_a[0], y0, p_a[2]), (p_b[0], y0, p_b[2]), (p_b[0], y1, p_b[2]), (p_a[0], y1, p_a[2])],
                       mat, 2.0, expected_n=nrm)

    box(-0.62, 0.62, -0.50, 0.50, gy - 0.07, gy + 0.14, "KS081_WoodPalletDE")
    box(-0.56, 0.56, -0.44, 0.44, gy + 0.14, gy + 0.58, "KS081_WoodPalletDE")
    box(-0.50, 0.50, -0.38, 0.38, gy + 0.58, gy + 1.02, "KS081_MonitorRoofDE")
    return True


def add_yellow_bumper(sc, wx, wz, yaw_deg=0.0, length=1.45):
    """Yellow dock safety bumper block sitting flush on an apron."""
    gy = float(sc.ground_y(wx, wz))
    if sc.is_asphalt(wx, wz):
        return False
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    hl, hw = 0.5 * length, 0.17
    pts = [(wx - hl * ca + hw * sa, wz - hl * sa - hw * ca), (wx + hl * ca + hw * sa, wz + hl * sa - hw * ca),
           (wx + hl * ca - hw * sa, wz + hl * sa + hw * ca), (wx - hl * ca - hw * sa, wz - hl * sa + hw * ca)]
    y0, y1 = gy - 0.06, gy + 0.24
    add_quad_w(sc, [(p[0], y1, p[1]) for p in pts], "KS081_DockYellowDE", 1.6, expected_n=(0, 1, 0))
    for i in range(4):
        j = (i + 1) % 4
        ex, ez = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
        L = math.hypot(ex, ez) or 1.0
        # outward normal of side edge for CCW order in XZ? compute from center
        nrm = (ez / L, 0.0, -ex / L)
        cxq, czq = wx - 0.5 * (pts[i][0] + pts[j][0]), wz - 0.5 * (pts[i][1] + pts[j][1])
        if nrm[0] * cxq + nrm[2] * czq > 0.0:
            nrm = (-nrm[0], 0.0, -nrm[2])
        add_quad_w(sc, [(pts[i][0], y0, pts[i][1]), (pts[j][0], y0, pts[j][1]), (pts[j][0], y1, pts[j][1]), (pts[i][0], y1, pts[i][1])],
                   "KS081_DockYellowDE", 1.6, expected_n=nrm)
    return True


def decorate_dock_apron(sc, apx, apz, aw, ad, pid, idx, bld_polys):
    """Populate a verified concrete apron with steel containers, pallets, yellow bumpers & crates.
    Returns the list of placed prop (x,z) points for tree/lamp/car keepout reservation."""
    used = []
    long_x = aw >= ad
    Ldim = aw if long_x else ad
    Sdim = ad if long_x else aw
    yaw_c = 0.0 if long_x else 90.0
    containers = []  # (cx, cz, half_L_along_x, half_W_along_z)
    # steel shipping containers rolled along long dimension
    ncont = max(0, min(2, int((Ldim - 0.5) // 6.0)))
    n_placed = 0
    if Sdim >= 2.75 and Ldim >= 6.2:
        total_span = ncont * 5.8 + max(0, ncont - 1) * 0.35
        start = -0.5 * total_span + 2.9
        for k in range(ncont):
            off = start + k * (5.8 + 0.35)
            cx_ = apx + (off if long_x else 0.0)
            cz_ = apz + (0.0 if long_x else off)
            ok = True
            for du, dv in ((-2.9, -1.2), (2.9, -1.2), (2.9, 1.2), (-2.9, 1.2)):
                if long_x:
                    qx, qz = cx_ + du, cz_ + dv
                else:
                    qx, qz = cx_ + dv, cz_ + du
                if sc.is_asphalt(qx, qz) or any(_dist_to_poly(qx, qz, p) < 0.7 for p in bld_polys):
                    ok = False
                    break
            if not ok:
                continue
            mats = ("KS081_SignBlueDE", "KS081_MonitorRoofDE", "KS081_BridgeTrimDE")
            mat = mats[(pid + idx + k) % 3]
            if add_container(sc, cx_, cz_, yaw_deg=yaw_c, mat=mat):
                n_placed += 1
                containers.append((cx_, cz_, 3.05 if long_x else 1.35, 1.35 if long_x else 3.05))
                used.append((cx_, cz_))
        # yellow wheel-stop / dock bumpers along outer edge of apron
        for k in range(2):
            off = (-0.28 + 0.52 * k) * Ldim
            b_off = 0.5 * Sdim - 0.42
            bx_ = apx + (off if long_x else b_off)
            bz_ = apz + (b_off if long_x else off)
            if all(_dist_to_poly(bx_ + dx, bz_ + dz, p) > 0.8 for p in bld_polys for dx, dz in ((0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8))) and not sc.is_asphalt(bx_, bz_):
                if add_yellow_bumper(sc, bx_, bz_, yaw_deg=(0.0 if long_x else 90.0), length=1.45):
                    used.append((bx_, bz_))
    # pallet stacks placed in the clear side strips of the apron (clear of containers & bumpers)
    pal_cands = []
    if long_x:
        edge_z = 0.5 * ad - 0.78
        for sx in (apx - 0.5 * aw + 1.25, apx + 0.5 * aw - 1.25, apx - 0.5 * aw + 2.55, apx + 0.5 * aw - 2.55):
            for sz in (apz - edge_z, apz + edge_z):
                pal_cands.append((sx, sz))
    else:
        edge_x = 0.5 * aw - 0.78
        for sz in (apz - 0.5 * ad + 1.25, apz + 0.5 * ad - 1.25, apz - 0.5 * ad + 2.55, apz + 0.5 * ad - 2.55):
            for sx in (apx - edge_x, apx + edge_x):
                pal_cands.append((sx, sz))
    placed_pal = 0
    for (px, pz) in pal_cands:
        if placed_pal >= 2:
            break
        if not (abs(px - apx) <= aw * 0.5 - 0.72 and abs(pz - apz) <= ad * 0.5 - 0.72):
            continue
        if sc.is_asphalt(px, pz) or any(_dist_to_poly(px, pz, p) < 0.85 for p in bld_polys):
            continue
        clash = False
        for (cx_, cz_, hx, hz) in containers:
            if abs(px - cx_) < hx + 0.72 and abs(pz - cz_) < hz + 0.72:
                clash = True
                break
        if clash:
            continue
        if any(abs(px - ux) < 1.25 and abs(pz - uz) < 1.0 for (ux, uz) in used):
            continue
        if add_pallet_stack(sc, px, pz, yaw_deg=(pid * 29.0 + idx * 17.0) % 180.0):
            placed_pal += 1
            used.append((px, pz))
    return used


def _poly_profile_ok(sc, pts, side=1, curb_h=0.12):
    """Exact guard simulating mapkit add_sidewalk's post-bump y_top and audit 1m-binned curb step."""
    try:
        from mapkit.streets import smooth_road_edge_y, _polyline_normals
        import numpy as _np
        prof = smooth_road_edge_y(sc.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=curb_h)
        p_xz = prof["pts_xz"]
        y_top = _np.array(prof["y_top"], dtype=float).copy()
        normals = _polyline_normals(p_xz)
        sgn = 1.0 if float(side) >= 0.0 else -1.0
        n = len(p_xz)
        if n < 3:
            return False
        g_band = _np.zeros(n, dtype=float)
        for i in range(n):
            wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
            nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
            vals = []
            for d in (0.0, 0.08, 0.16, 0.30):
                px, pz = wx + nx * d, wz + nz * d
                try:
                    vals.append(float(sc.fsb.surface_y(px, pz, mode="max_ground")))
                except Exception:
                    vals.append(float(sc.fsb.hgt_at(px, pz)))
            g_band[i] = max(vals)
        y_target = _np.maximum(y_top, g_band + 0.036)
        if float(_np.max(y_target - y_top)) > 1e-4:
            s_arr = _np.concatenate([[0.0], _np.cumsum(_np.hypot(_np.diff(p_xz[:, 0]), _np.diff(p_xz[:, 1])))])
            ys = _np.interp(s_arr, s_arr, y_target)
            y_sm = ys.copy()
            for _ in range(3):
                y_sm = 0.25 * _np.roll(y_sm, 1) + 0.5 * y_sm + 0.25 * _np.roll(y_sm, -1)
                y_sm[0] = y_target[0]
                y_sm[-1] = y_target[-1]
                y_sm = _np.maximum(y_sm, g_band + 0.035)
            y_top = y_sm
        # Simulate flat curb-top strip quad centroids
        cxs = []
        czs = []
        cy = []
        for i in range(n - 1):
            nx = 0.5 * (normals[i][0] + normals[i + 1][0]) * sgn
            nz = 0.5 * (normals[i][1] + normals[i + 1][1]) * sgn
            cxs.append(0.5 * (p_xz[i, 0] + p_xz[i + 1, 0]) + nx * 0.095)
            czs.append(0.5 * (p_xz[i, 1] + p_xz[i + 1, 1]) + nz * 0.095)
            cy.append(0.5 * (y_top[i] + y_top[i + 1]))
        xz = _np.column_stack([cxs, czs])
        y = _np.array(cy, dtype=float)
        xzc = xz - xz.mean(axis=0)
        cov = xzc.T @ xzc
        ev, evec = _np.linalg.eigh(cov)
        axis = evec[:, -1]
        u = xzc @ axis
        span_u = float(u.max() - u.min())
        if span_u < 3.0:
            return False
        bins = {}
        u0 = float(u.min())
        for k in range(len(u)):
            b = int(math.floor((u[k] - u0) / 1.0))
            bins.setdefault(b, []).append(float(y[k]))
        by = [float(_np.median(bins[b])) for b in sorted(bins)]
        if len(by) < 2:
            return False
        step = max([abs(by[k + 1] - by[k]) for k in range(len(by) - 1)] or [0.0])
        curv = 0.0
        for k in range(1, len(by) - 1):
            d2y = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
            curv = max(curv, d2y)
        return step <= 0.033 and curv <= 0.060
    except Exception:
        return False


def add_manual_sidewalks(sc, strips, qbbox, bld_polys, width=1.9, curb_h=0.12):
    """Add verified short terrain-following granite curb + sidewalk strips with strict guards."""
    x0, x1, z0, z1 = qbbox
    n_added = 0
    for (p0, p1, side) in strips:
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 2.5:
            continue
        ux, uz = dx / L, dz / L
        lx, lz = -uz, ux
        sgn = 1.0 if side >= 0 else -1.0
        n_sub = max(3, int(math.ceil(L / 1.1)) + 1)
        pts = [(p0[0] + dx * i / (n_sub - 1), p0[1] + dz * i / (n_sub - 1)) for i in range(n_sub)]
        ok = True
        d_far = min(1.65, width + 0.08)
        for (px, pz) in pts:
            for dd in (0.0, 0.25, 0.7, 1.2, d_far):
                qx, qz = px + lx * sgn * dd, pz + lz * sgn * dd
                if not (x0 + 0.4 <= qx <= x1 - 0.4 and z0 + 0.4 <= qz <= z1 - 0.4):
                    ok = False
                    break
                if sc.is_asphalt(qx, qz):
                    ok = False
                    break
            if not ok:
                break
            if any(_dist_to_poly(px, pz, poly) < 0.65 for poly in bld_polys):
                ok = False
                break
        if not ok:
            continue
        if not _poly_profile_ok(sc, pts, side=side, curb_h=curb_h):
            continue
        try:
            sc.add_sidewalk(pts, side=int(side), width=width, curb_h=curb_h, paver="concrete_block_de",
                            sett_gutter=0.0, curb_style="granite_de", guard_asphalt=True)
            n_added += 1
        except Exception:
            pass
    return n_added


def add_fire_escape(sc, bh, bounds=None, max_landings=5, face_key=None, u_frac=0.5, cage=True):
    """External galvanized steel fire escape with projecting landings, railings, diagonal
    stair flights and a vertical caged access ladder (vertex-lean so all 5 GLBs stay <= 2.20 MiB)."""
    items = _canonical_face_items(bh)
    if not items:
        return False
    floors = int(getattr(bh, "floors", 0))
    fh = float(getattr(bh, "floor_h", 3.1))
    if floors < 2 or fh < 2.2:
        return False
    cand_faces = []
    if face_key is not None:
        fr_p = bh.faces.get(str(face_key))
        if fr_p is not None:
            cand_faces.append((str(face_key), fr_p))
    for fk, fr in items:
        if all(fr is not f2 for _, f2 in cand_faces):
            cand_faces.append((fk, fr))
    for fk, fr in cand_faces:
        L = float(fr["L"])
        if L < 7.5:
            continue
        span_u = 3.7
        uc = max(2.15, min(L - 2.15, L * float(u_frac)))
        u0, u1 = uc - span_u * 0.5, uc + span_u * 0.5
        if u0 < 0.6 or u1 > L - 0.6:
            continue
        yb = float(fr["y_base"])
        ok = True
        for uu in (u0, uc, u1):
            for dd in (0.12, 0.55, 1.04, 1.30, 1.60):
                p = _face_pt(fr, uu, yb, dd)
                if sc.is_asphalt(p[0], p[2]):
                    ok = False
                    break
                if bounds is not None:
                    bx0, bx1, bz0, bz1 = bounds
                    if not (bx0 + 0.7 <= p[0] <= bx1 - 0.7 and bz0 + 0.7 <= p[2] <= bz1 - 0.7):
                        ok = False
                        break
            if not ok:
                break
        if not ok:
            continue
        y_top_land = yb + (floors - 1) * fh
        # vertical hanger stringers at outer corners down to ground
        for ue in (u0 + 0.10, u1 - 0.10):
            pg = _face_pt(fr, ue, yb, 0.90)
            try:
                gy = float(sc.ground_y(pg[0], pg[2]))
            except Exception:
                gy = yb - 0.6
            add_beam(sc, (pg[0], min(gy - 0.20, yb - 0.5), pg[2]),
                     (pg[0], y_top_land + 1.12, pg[2]), 0.14, 0.14, "KS081_SteelDarkDE")
        # --- caged vertical access ladder (side of landing, from ground to roof edge) ---
        lu = (u0 + 0.42) if (int(round(float(u_frac) * 10)) % 2 == 0) else (u1 - 0.42)
        d_lad = 1.14
        # ladder side rails as slim proud panels in face plane
        for du in (-0.24, 0.24):
            add_face_panel(sc, fr, lu + du - 0.043, lu + du + 0.043, yb - 0.55, y_top_land + 1.15, d_lad, d_lad + 0.035,
                           "KS081_SteelDarkDE")
        # ladder rungs every ~0.52 m (cheap quads)
        n_rungs = max(3, int((y_top_land - yb + 0.4) / 0.52))
        for r_i in range(n_rungs + 1):
            yr = yb + 0.10 + (y_top_land - yb) * r_i / max(1, n_rungs)
            add_face_panel(sc, fr, lu - 0.255, lu + 0.255, yr - 0.036, yr + 0.036, d_lad + 0.035, d_lad + 0.065,
                           "KS081_RailGalvDE")
        if cage:
            # four slim vertical cage hoops ribs (outer cage wall at d=1.60)
            d_cage = 1.60
            for du in (-0.30, -0.10, 0.10, 0.30):
                add_face_panel(sc, fr, lu + du - 0.035, lu + du + 0.035, yb + 0.25, y_top_land + 0.95,
                               d_cage + 0.02, d_cage + 0.052, "KS081_RailGalvDE")
            # horizontal cage hoops (3 flat strips per hoop wrapping around ladder)
            n_hoops = max(3, int((y_top_land - yb + 0.2) / 1.25))
            for h_i in range(n_hoops + 1):
                yh = yb + 0.55 + (y_top_land - yb - 0.35) * h_i / max(1, n_hoops)
                # back strip + two short side strips
                add_quad_w(sc, [_face_pt(fr, lu - 0.40, yh, d_cage), _face_pt(fr, lu + 0.40, yh, d_cage),
                                _face_pt(fr, lu + 0.40, yh + 0.085, d_cage), _face_pt(fr, lu - 0.40, yh + 0.085, d_cage)],
                           "KS081_RailGalvDE", uv_scale=1.0, expected_n=(fr["nx"], 0.0, fr["nz"]))
                for s_du in (-1.0, 1.0):
                    add_quad_w(sc, [_face_pt(fr, lu + s_du * 0.40, yh, d_cage), _face_pt(fr, lu + s_du * 0.30, yh, d_lad),
                                    _face_pt(fr, lu + s_du * 0.30, yh + 0.085, d_lad), _face_pt(fr, lu + s_du * 0.40, yh + 0.085, d_cage)],
                               "KS081_RailGalvDE", uv_scale=1.0, expected_n=(fr["nx"] + s_du * fr["ux"], 0.0, fr["nz"] + s_du * fr["uz"]))
        # --- landings, rails and stair flights ---
        for k in range(1, floors):
            yk = yb + k * fh
            # landing deck (6-face box) + outer + middle grey steel rail quads
            add_face_box(sc, fr, u0, u1, yk - 0.10, yk, 0.04, 0.96, "KS081_RailGalvDE", uv_scale=2.0)
            add_face_panel(sc, fr, u0, u1, yk + 0.98, yk + 1.13, 0.90, 0.99, "KS081_SteelDarkDE")
            add_face_panel(sc, fr, u0, u1, yk + 0.48, yk + 0.59, 0.90, 0.99, "KS081_SteelDarkDE")
            add_face_panel(sc, fr, u0, u1, yk + 0.02, yk + 0.16, 0.90, 0.99, "KS081_SteelDarkDE")
            # landing side handrails back to wall
            for ue in (u0 + 0.04, u1 - 0.04):
                add_beam(sc, _face_pt(fr, ue, yk + 1.05, 0.06), _face_pt(fr, ue, yk + 1.05, 0.96), 0.11, 0.11, "KS081_SteelDarkDE")
            # diagonal stair flight with outer handrail
            if k % 2 == 0:
                ua, ub = u1 - 0.35, u0 + 0.35
            else:
                ua, ub = u0 + 0.35, u1 - 0.35
            p_hi = _face_pt(fr, ua, yk - 0.04, 0.58)
            p_lo = _face_pt(fr, ub, yk - fh - 0.04, 0.58)
            add_beam(sc, p_hi, p_lo, 0.96, 0.105, "KS081_RailGalvDE")
            add_beam(sc, _face_pt(fr, ua, yk + 0.90, 0.94), _face_pt(fr, ub, yk - fh + 0.90, 0.94),
                     0.11, 0.11, "KS081_SteelDarkDE")
            if k == 1:
                p_g = _face_pt(fr, ub, yb - 0.42, 0.58)
                add_beam(sc, _face_pt(fr, ua, yk - fh - 0.04, 0.58), p_g, 0.96, 0.105, "KS081_RailGalvDE")
        return True
    return False


def _add_edge_roof_rack(sc, bh, length_max=22.0, mat_pipe="KS081_BridgePipeDE"):
    """Rooftop boiler-house steam pipe rack placed in the clear roof margin beside sawtooth rows."""
    if bh is None:
        return False
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    xs = [p[0] for p in fp]
    zs = [p[1] for p in fp]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    Lx, Lz = max(xs) - min(xs), max(zs) - min(zs)
    cands = []
    if Lz >= 16.0:
        length_z = min(length_max, Lz * 0.46)
        for xoff in (min(xs) + 8.2, max(xs) - 8.2, min(xs) + 6.5, max(xs) - 6.5):
            if _box_inside_poly(xoff, cz, 0.95, length_z * 0.5 + 0.2, fp):
                cands.append((xoff, cz, length_z, False))
    if Lx >= 24.0:
        length_x = min(length_max, Lx * 0.36)
        for zoff in (min(zs) + 7.0, max(zs) - 7.0):
            if _box_inside_poly(cx, zoff, length_x * 0.5 + 0.2, 0.95, fp):
                cands.append((cx, zoff, length_x, True))
    if not cands:
        return False
    rx, rz, rlen, along_x = cands[0]
    add_roof_pipe_rack(sc, bh, rx, rz, length=rlen, along_x=along_x, mat_pipe=mat_pipe)
    return True


STVO_UV = {
    "Z205": (0.0, 0.5, 0.25, 1.0), "Z215": (0.25, 0.5, 0.5, 1.0),
    "Z274-30": (0.5, 0.5, 0.75, 1.0), "Z283": (0.75, 0.5, 1.0, 1.0),
    "Z350": (0.0, 0.0, 0.25, 0.5), "H": (0.25, 0.0, 0.5, 0.5),
    "Z101": (0.5, 0.0, 0.75, 0.5), "Z286": (0.75, 0.0, 1.0, 0.5),
}


def add_stvo_sign_clean(sc, pos_xz, yaw, code="Z205", height=2.3):
    """Grounded German StVO traffic sign (pole + plate + clamps in consistent world Y)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gy = float(sc.ground_y(wx, wz))
    # pole: buried 0.24 m, top at height + 0.08
    add_wcyl(sc, wx, wz, gy - 0.24, gy + height + 0.08, 0.034, "GalvSteelDE", segs=8)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = STVO_UV.get(code, STVO_UV["Z205"])
    plate_cy = gy + height - 0.40
    rad = math.radians(float(yaw))
    fx, fz = math.cos(rad), math.sin(rad)       # facing vector in world XZ
    rx, rz = -fz, fx                            # right vector
    hw, hh = pw * 0.5, ph * 0.5
    f_off, b_off = 0.030, 0.010
    # front face (StvoSignsAtlasDE) faces +facing
    pf = [
        (wx + fx * f_off - rx * hw, plate_cy - hh, wz + fz * f_off - rz * hw),
        (wx + fx * f_off + rx * hw, plate_cy - hh, wz + fz * f_off + rz * hw),
        (wx + fx * f_off + rx * hw, plate_cy + hh, wz + fz * f_off + rz * hw),
        (wx + fx * f_off - rx * hw, plate_cy + hh, wz + fz * f_off - rz * hw),
    ]
    locs = [sc.to_local(*p) for p in pf]
    # ensure outward normal = (fx, 0, fz)
    en = (fx, -fz)
    p0, p1, p2 = locs[0], locs[1], locs[2]
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if nx * en[0] + nz * en[1] >= 0.0:
        pts, uvs_f = locs, uvs
    else:
        pts, uvs_f = [locs[0], locs[3], locs[2], locs[1]], [uvs[0], uvs[3], uvs[2], uvs[1]]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "StvoSignsAtlasDE", uvs=uvs_f, smooth=False)
    # back face + rim
    pb = [
        (wx + fx * b_off - rx * hw, plate_cy - hh, wz + fz * b_off - rz * hw),
        (wx + fx * b_off + rx * hw, plate_cy - hh, wz + fz * b_off + rz * hw),
        (wx + fx * b_off + rx * hw, plate_cy + hh, wz + fz * b_off + rz * hw),
        (wx + fx * b_off - rx * hw, plate_cy + hh, wz + fz * b_off - rz * hw),
    ]
    add_quad_w(sc, [pb[0], pb[1], pb[2], pb[3]], "SignBackDE", uv_scale=1.0, expected_n=(-fx, 0.0, -fz))
    for k in range(4):
        k2 = (k + 1) % 4
        ck = 0.5 * (pf[k][0] + pf[k2][0]) - wx
        czk = 0.5 * (pf[k][2] + pf[k2][2]) - wz
        add_quad_w(sc, [pb[k], pb[k2], pf[k2], pf[k]], "SignBackDE", uv_scale=1.0, expected_n=(ck, 0.0, czk))
    # Two grounded mounting clamps on the pole (world coordinates, strictly at plate height)
    for dy in (-0.16, 0.16):
        add_wbox(sc, wx - 0.045, wx + 0.045, wz - 0.045, wz + 0.045, plate_cy + dy - 0.025, plate_cy + dy + 0.025, "GalvSteelDE", uv_scale=2.0)
    return True


def _zone_props(sc, gt, qbbox, bld_polys, pid, global_props, cfg):
    """Place mixed native trees, lamps, furniture, hedges, parked cars, parking bays & tree pits."""
    rng = random.Random(8170 + pid * 37)
    x0, x1, z0, z1 = qbbox
    placed = list(global_props)
    keepout_segs = list(cfg.get("keepout_segs", []))

    def _near_keepout(px, pz, r=3.1):
        for (a, b, _sd) in keepout_segs:
            if _dist_point_seg(px, pz, a[0], a[1], b[0], b[1]) < r:
                return True
        return False
    # Reserve explicit parked-vehicle spots before placing trees/lamps/furniture
    for (qx, qz, _yaw) in cfg.get("car_spots", []):
        placed.append((float(qx), float(qz)))
    roadside = []
    for r in gt["fsb"].get("roads", []):
        pts = r.get("pts", [])
        if len(pts) < 2:
            continue
        w = float(r.get("width_m") or 6.0)
        if w > 22.0 or w < 3.2:
            continue
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            L = math.hypot(bx - ax, bz - az)
            if L < 6.0:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            lx, lz = -uz, ux
            n_s = max(1, int(L / 9.0))
            for k in range(n_s):
                t = (k + 0.5) / n_s
                cx, cz = ax + (bx - ax) * t, az + (bz - az) * t
                yaw = -math.degrees(math.atan2(uz, ux))
                for sgn in (1.0, -1.0):
                    for off in (0.5 * w + 1.5, 0.5 * w + 3.4, 0.5 * w + 4.8):
                        px, pz = cx + lx * off * sgn, cz + lz * off * sgn
                        roadside.append((px, pz, sgn, yaw, off - 0.5 * w))
    rng.shuffle(roadside)
    seen = []
    trees, lamps, furn, pits = [], [], [], []

    def free_pt(px, pz, min_asph, min_bld=3.6, margin=6.0):
        if not (x0 + margin <= px <= x1 - margin and z0 + margin <= pz <= z1 - margin):
            return False
        if sc.is_asphalt(px, pz):
            return False
        if any(_dist_to_poly(px, pz, poly) < min_bld for poly in bld_polys):
            return False
        if _near_keepout(px, pz, 3.3):
            return False
        for ang in range(0, 360, 45):
            rr = math.radians(ang)
            if sc.is_asphalt(px + math.cos(rr) * min_asph, pz + math.sin(rr) * min_asph):
                return False
        for qx, qz in placed:
            if math.hypot(px - qx, pz - qz) < 5.5:
                return False
        return True

    # 1) Roadside trees
    target_trees = cfg["trees"]
    for px, pz, sgn, yaw, lat in roadside:
        if len(trees) >= target_trees:
            break
        if lat < 2.2 or lat > 6.0:
            continue
        if not free_pt(px, pz, 1.7, min_bld=3.2, margin=6.0):
            continue
        if any(math.hypot(px - tx, pz - tz) < 8.2 for tx, tz in trees):
            continue
        try:
            h0 = float(sc.fsb.hgt_at(px, pz))
            sg = float(sc.fsb.surface_y(px, pz, mode="max_ground"))
            if abs(sg - h0) > 0.85:
                continue
        except Exception:
            pass
        trees.append((px, pz))
        placed.append((px, pz))

    # 2) Fill remaining trees from grid scan (yards / green pockets)
    if len(trees) < target_trees:
        gx = list(range(int(x0) + 10, int(x1) - 9, 8))
        gz = list(range(int(z0) + 10, int(z1) - 9, 8))
        rng.shuffle(gx)
        rng.shuffle(gz)
        for x in gx:
            for z in gz:
                if len(trees) >= target_trees:
                    break
                px, pz = float(x) + rng.uniform(-1.5, 1.5), float(z) + rng.uniform(-1.5, 1.5)
                if not free_pt(px, pz, 1.9, min_bld=3.8, margin=6.0):
                    continue
                if any(math.hypot(px - tx, pz - tz) < 8.2 for tx, tz in trees):
                    continue
                try:
                    ys = [float(sc.fsb.hgt_at(px + dx, pz + dz)) for dx, dz in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2))]
                    if max(ys) - min(ys) > 0.85:
                        continue
                except Exception:
                    continue
                trees.append((px, pz))
                placed.append((px, pz))
            if len(trees) >= target_trees:
                break

    species_seq = ["linden", "oak", "linden", "birch", "linden", "oak", "conifer", "birch",
                   "linden", "oak", "birch", "linden", "conifer", "oak", "linden", "birch"]
    for i, (tx, tz) in enumerate(trees):
        sp = species_seq[(i + pid * 3) % len(species_seq)]
        sca = round(0.80 + 0.06 * ((i * 3 + pid) % 5), 2)
        try:
            te = sc.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=sca, yaw_deg=float((i * 53 + pid * 31) % 360))
            te["species"] = sp
        except Exception:
            pass
        # Tree pit (Baumscheibe) for first N trees on flat clear ground (strict max_ground flatness guard)
        if len(pits) < cfg.get("pits", 6) and i % 2 == 0:
            try:
                pit_off = []
                for rr in (0.0, 0.55, 0.90):
                    if rr == 0.0:
                        pit_off.append((0.0, 0.0))
                    else:
                        for ang in range(0, 360, 45):
                            r_a = math.radians(ang)
                            pit_off.append((math.cos(r_a) * rr, math.sin(r_a) * rr))
                ys = [float(sc.fsb.surface_y(tx + dx, tz + dz, mode="max_ground")) for dx, dz in pit_off]
                if max(ys) - min(ys) < 0.09 and not sc.is_asphalt(tx, tz) and not _near_keepout(tx, tz, 3.6):
                    sc.add_tree_pit_baumscheibe(tx, tz, size=1.35)
                    pits.append((tx, tz))
            except Exception:
                pass

    # 3) Lamps along roadside (closer to curb)
    for px, pz, sgn, yaw, lat in roadside:
        if len(lamps) >= cfg["lamps"]:
            break
        if lat < 1.1 or lat > 3.6:
            continue
        if not free_pt(px, pz, 1.1, min_bld=2.2, margin=5.0):
            continue
        if any(math.hypot(px - qx, pz - qz) < 26.0 for qx, qz in lamps):
            continue
        try:
            sc.add_lamp_row([(px, pz)], spacing=30.0, style="de_galv_led", min_dedup_m=14.0, height=8.0)
            lamps.append((px, pz))
            placed.append((px, pz))
            global_props.append((px, pz))
        except Exception:
            pass

    # 4) Furniture mix (signs, planters, bollards, benches)
    want_signs = cfg.get("signs", 3)
    want_misc = cfg.get("misc", 3)
    sign_codes = ["Z205", "Z274-30", "Z350", "Z286", "H", "Z101"]
    for px, pz, sgn, yaw, lat in roadside:
        if len(furn) >= want_signs + want_misc:
            break
        if lat < 1.0 or lat > 3.2:
            continue
        if not free_pt(px, pz, 0.9, min_bld=2.0, margin=5.5):
            continue
        if any(math.hypot(px - qx, pz - qz) < 14.0 for qx, qz in furn):
            continue
        kind = len(furn)
        try:
            if kind < want_signs:
                code = sign_codes[(kind + pid) % len(sign_codes)]
                add_stvo_sign_clean(sc, (px, pz), yaw + (180.0 if sgn > 0 else 0.0), code=code, height=2.3)
            elif kind % 2 == 0:
                furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=float((kind * 37) % 360), with_shrub=True)
            else:
                furniture_de.add_stvo_bollard(sc, (px, pz), yaw=0.0, style="drop_post")
            furn.append((px, pz))
            placed.append((px, pz))
            global_props.append((px, pz))
        except Exception:
            pass

    # 5) Short trimmed hedges on verified clear strips
    hedge_pts = trees + lamps
    hedges = 0
    for (hx, hz) in hedge_pts:
        if hedges >= cfg.get("hedges", 3):
            break
        for dx, dz in ((1.0, 0.0), (0.0, 1.0), (0.707, 0.707), (0.707, -0.707)):
            hlen = 3.0
            p0 = (hx - dx * hlen + 2.2 * (-dz), hz - dz * hlen + 2.2 * dx)
            p1 = (hx + dx * hlen + 2.2 * (-dz), hz + dz * hlen + 2.2 * dx)
            ok = True
            ys = []
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                px = p0[0] + (p1[0] - p0[0]) * t
                pz = p0[1] + (p1[1] - p0[1]) * t
                if sc.is_asphalt(px, pz) or any(_dist_to_poly(px, pz, poly) < 1.6 for poly in bld_polys):
                    ok = False
                    break
                for sx, sz in ((0.75, 0.0), (0.0, 0.75)):
                    if sc.is_asphalt(px + sx, pz + sz) or sc.is_asphalt(px - sx, pz + sz):
                        ok = False
                        break
                if not ok:
                    break
                if not (x0 + 3.0 <= px <= x1 - 3.0 and z0 + 3.0 <= pz <= z1 - 3.0):
                    ok = False
                    break
                try:
                    ys.append(sc.ground_y(px, pz))
                except Exception:
                    pass
            if ok and len(ys) >= 3 and max(ys) - min(ys) <= 1.0:
                try:
                    sc.add_hedge([p0, (hx, hz), p1], height=1.08, width=0.74, style="privet_trimmed", seed=42 + pid * 11 + hedges)
                    hedges += 1
                except Exception:
                    pass
                break

    # 6) Parked vehicles: explicit verified fleet first, then automatic fill spots
    cars = 0
    bays = 0
    car_colors = [(192, 195, 198), (32, 36, 42), (132, 36, 36), (34, 68, 124),
                  (214, 210, 200), (58, 82, 66), (140, 145, 150)]
    car_styles = ["sedan", "wagon", "sedan", "van", "wagon"]
    explicit_cars = cfg.get("car_spots", [])
    cand_car = []
    for x in range(int(x0) + 14, int(x1) - 13, 10):
        for z in range(int(z0) + 14, int(z1) - 13, 10):
            px, pz = float(x) + rng.uniform(-3.0, 3.0), float(z) + rng.uniform(-3.0, 3.0)
            cand_car.append((px, pz))

    def _car_yaw_from_road(px, pz):
        best_d, best_yaw = 1e9, 0.0
        for r in gt["fsb"].get("roads", []):
            pts = r.get("pts", [])
            for i in range(len(pts) - 1):
                ax_, az_ = float(pts[i][0]), float(pts[i][2])
                bx_, bz_ = float(pts[i + 1][0]), float(pts[i + 1][2])
                dd = _dist_point_seg(px, pz, ax_, az_, bx_, bz_)
                if dd < best_d and math.hypot(bx_ - ax_, bz_ - az_) > 3.0:
                    best_d = dd
                    best_yaw = -math.degrees(math.atan2(bz_ - az_, bx_ - ax_))
        return best_yaw

    def _accept_car(px, pz, myaw):
        nonlocal cars
        if cars >= cfg.get("cars", 6):
            return False
        if not (x0 + 5.0 <= px <= x1 - 5.0 and z0 + 5.0 <= pz <= z1 - 5.0):
            return False
        if any(0.08 < math.hypot(px - qx, pz - qz) < 5.4 for qx, qz in placed):
            return False
        if sc.is_asphalt(px, pz):
            return False
        if any(_dist_to_poly(px, pz, poly) < 4.2 for poly in bld_polys):
            return False
        if _near_keepout(px, pz, 3.6):
            return False
        rad = math.radians(float(myaw))
        fx, fz = math.cos(rad), -math.sin(rad)
        sx, sz = math.sin(rad), math.cos(rad)
        for su in (-2.7, -1.35, 0.0, 1.35, 2.7):
            for sv in (-1.05, 0.0, 1.05):
                qx = px + fx * su + sx * sv
                qz = pz + fz * su + sz * sv
                if not (x0 + 2.5 <= qx <= x1 - 2.5 and z0 + 2.5 <= qz <= z1 - 2.5):
                    return False
                if sc.is_asphalt(qx, qz):
                    return False
        for ang in range(0, 360, 30):
            rr = math.radians(ang)
            if sc.is_asphalt(px + math.cos(rr) * 3.0, pz + math.sin(rr) * 3.0):
                return False
        ys = [float(sc.ground_y(px + dx, pz + dz)) for dx, dz in ((2.6, 0), (-2.6, 0), (0, 1.2), (0, -1.2), (0, 0))]
        if max(ys) - min(ys) > 0.05:
            return False
        gy = float(sc.ground_y(px, pz))
        try:
            style = car_styles[cars % len(car_styles)]
            col = car_colors[(cars * 2 + pid) % len(car_colors)]
            # myaw follows mapkit _xform_point: forward (+X local) -> world (cos, -sin)
            sc.add_parked_car((round(px, 2), round(pz, 2)), round(float(myaw), 1), style=style, color=col, base_y_override=gy)
            placed.append((px, pz))
            global_props.append((px, pz))
            cars += 1
            return True
        except Exception:
            return False

    # Explicit verified fleet first
    for (px, pz, myaw) in explicit_cars:
        if cars >= cfg.get("cars", 6):
            break
        _accept_car(px, pz, myaw)
    # Automatic fill on flat clear spots (limited)
    if cars < cfg.get("cars", 6) and cfg.get("auto_cars", True):
        rng.shuffle(cand_car)
        for (px, pz) in cand_car:
            if cars >= cfg.get("cars", 6):
                break
            if any(math.hypot(px - qx, pz - qz) < 9.0 for qx, qz in placed):
                continue
            wyaw = _car_yaw_from_road(px, pz)
            if _accept_car(px, pz, wyaw):
                pass

    # Parallel curbside parking bays under/around up to cfg['bays'] explicit car spots
    max_bays = cfg.get("bays", 0)
    for (px, pz, myaw) in explicit_cars:
        if bays >= max_bays:
            break
        try:
            rad = math.radians(float(myaw))
            fx, fz = math.cos(rad), -math.sin(rad)
            sx, sz = math.sin(rad), math.cos(rad)
            hl, hw = 3.15, 1.35
            corners = [
                (px + fx * hl + sx * hw, pz + fz * hl + sz * hw),
                (px + fx * hl - sx * hw, pz + fz * hl - sz * hw),
                (px - fx * hl - sx * hw, pz - fz * hl - sz * hw),
                (px - fx * hl + sx * hw, pz - fz * hl + sz * hw),
            ]
            ok_bay = True
            for (qx, qz) in corners + [(px, pz)]:
                if sc.is_asphalt(qx, qz) or not (x0 + 1.0 <= qx <= x1 - 1.0 and z0 + 1.0 <= qz <= z1 - 1.0):
                    ok_bay = False
                    break
                if any(_dist_to_poly(qx, qz, poly) < 1.0 for poly in bld_polys):
                    ok_bay = False
                    break
            if ok_bay:
                sc.add_parking_bay(corners, bays=1, angle_deg=0, surface="concrete_block_de", with_cars=False)
                bays += 1
        except Exception:
            pass

    return len(trees), len(lamps), len(furn), hedges, cars, len(pits)


# ---------------------------------------------------------------------------
# Building palette & helper
# ---------------------------------------------------------------------------
def pick_palette(bld, idx, pid):
    area = float(bld.get("area_m2") or 0.0)
    h = float(bld.get("height_m") or 8.0)
    btype = str(bld.get("building_type") or "").lower()
    bmat = str(bld.get("building_material") or "").lower()
    bcol = str(bld.get("building_colour") or "").lower()
    if "brick" in bmat or "red" in bcol or "brown" in bcol:
        wall = "brick_red_de"
    elif "concrete" in bmat or "grey" in bcol or "gray" in bcol or btype in ("industrial", "warehouse", "service"):
        wall = "plaster_grey_de"
    elif "yellow" in bcol or "cream" in bcol or "beige" in bcol:
        wall = "plaster_warm_de"
    else:
        pal = ["plaster_grey_de", "plaster_cream_de", "brick_red_de", "plaster_warm_de"]
        wall = pal[(idx + pid * 2) % len(pal)]
    is_industrial = area >= 600.0 or btype in ("industrial", "warehouse", "commercial", "service", "garages") or h >= 16.0
    if is_industrial:
        return wall, "flat", "roof_slate_de", False
    if btype == "office":
        return "plaster_grey_de", "flat", "roof_slate_de", False
    roof = "hip" if (idx % 4 == 0) else "gable"
    rmat = "roof_slate_de" if (idx % 2 == 0) else "roof_clay_de"
    return wall, roof, rmat, True


# ---------------------------------------------------------------------------
# Sub-block builder
# ---------------------------------------------------------------------------
def build_subblock(spec, blds, gt, pid, global_props):
    eid, qbbox, ename = spec
    x0, x1, z0, z1 = qbbox
    ax, az = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    tiles = [tuple(t) for t in gt["sector"].get("tiles", [[410, 384], [410, 385], [411, 384], [411, 385]])]
    sc = MapScene(
        name=eid,
        tiles=tiles,
        anchor_xz=(round(ax, 2), round(az, 2)),
        radius=370.0,
        mask_bounds=[x0, x1, z0, z1],
    )
    ensure_mats(sc)
    blds_sorted = sorted(blds, key=lambda b: -float(b.get("area_m2") or 0.0))
    bld_polys = []
    added = 0
    hero_cache = {}
    limit = ZONE_TRI_BUDGET[pid]
    budget = [limit]

    def tris_left(reserve=0):
        return limit - reserve - sc.mesh.triangle_count()

    for idx, bld in enumerate(blds_sorted):
        area = float(bld.get("area_m2") or 0.0)
        if area < 28.0:
            continue
        bid = str(bld.get("id") or "")
        if bid in DROP_IDS:
            continue

        # Special case: uLl7 split into two verified asphalt-clear wings
        shell_specs = []
        if bid.endswith("00uLl7"):
            shell_specs = [
                ("Building_DEHE06180000uLl7_N", dict(bld), ULL7_NORTH, 15.5, "brick_red_de", "flat", "roof_slate_de", False),
                ("Building_DEHE06180000uLl7_S", dict(bld), ULL7_SOUTH, 12.5, "brick_red_de", "flat", "roof_slate_de", False),
            ]
        else:
            poly = _shrink_poly_clear(sc, bld["polygon_world"], qbbox, pad=1.35)
            if poly is None:
                continue
            wall_mat, roof, roof_mat, is_small = pick_palette(bld, idx, pid)
            use_bld = dict(bld)
            if bid.endswith("00xnfM"):
                use_bld["height_m"] = 13.85
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("00uLih"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("00xneZ"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("00xneX"):
                wall_mat, roof, roof_mat, is_small = "plaster_grey_de", "flat", "roof_slate_de", False
            elif bid.endswith("00xneY"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("00xnf0"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("019LiU"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("00uLhG"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("00uLhH"):
                wall_mat, roof, roof_mat, is_small = "brick_red_de", "flat", "roof_slate_de", False
            elif bid.endswith("way/984724352") or bid.endswith("way/165013634"):
                wall_mat, roof, roof_mat, is_small = "plaster_grey_de", "flat", "roof_slate_de", False
            shell_specs = [(bid, use_bld, poly, None, wall_mat, roof, roof_mat, is_small)]

        for sh_id, use_bld, poly, h_override, wall_mat, roof, roof_mat, is_small in shell_specs:
            n_edges = len(poly)
            h_total = float(h_override if h_override is not None else (use_bld.get("height_m") or 8.0))
            roof_allowance = 2.6 if roof in ("gable", "hip") else 0.4
            wall_h = max(3.2, h_total - roof_allowance)
            floors = max(1, min(12, int(round(wall_h / 3.15))))
            floor_h = max(2.75, min(3.85, wall_h / floors))
            if roof in ("gable", "hip") and n_edges != 4:
                roof, roof_mat, is_small = "flat", "roof_slate_de", False
            # Truly small residential shells
            small_res = is_small and n_edges == 4 and area < 650.0 and roof in ("gable", "hip")
            try:
                bh = sc.add_building(
                    poly,
                    floors=floors,
                    floor_h=floor_h,
                    roof=roof,
                    roof_mat=roof_mat,
                    wall_mat=wall_mat,
                    plinth_h=0.65,
                    mask=False,
                    collider=True,
                    name=f"b_{idx:03d}_{pid}_{added}",
                )
            except Exception as e:
                print(f"[KS-081] add_building failed {sh_id}: {e}")
                continue
            added += 1
            fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
            bld_polys.append(fp + [fp[0]])
            hero_cache[sh_id] = (bh, use_bld)
            # Reserve triangle headroom for hero towers, signs, yards, streetscape
            reserve = {0: 1500, 1: 1200, 2: 850, 3: 900}.get(pid, 800)
            cap_full = limit - reserve
            budget[0] = cap_full - sc.mesh.triangle_count()

            # ---------------- Facade treatment ----------------
            if small_res:
                frame_mat = "WhiteFrameDE" if wall_mat.startswith("plaster") else "DarkMetalFrameDE"
                win_floors = min(floors, 3)
                # Hero shopfront signs on verified named landmarks
                shop_done = False
                hero_res = (pid == 0 and sh_id.endswith("00uLmy")) or (pid == 3 and sh_id.endswith("00xnfZ"))
                if not (hero_res and tris_left(reserve) > 1700):
                    face_list = _canonical_face_items(bh)[:4]
                    # Determine shopfront first so compact windows skip ground floor there
                    shop_face = None
                    if not hero_res and tris_left(reserve) > 750:
                        if sh_id.endswith("0X7hG") or sh_id.endswith("00uLmy") or sh_id.endswith("00uLmw"):
                            txt = "CAFE KASTANIE" if sh_id.endswith("0X7hG") else ("HAUSGERAETE" if sh_id.endswith("00uLmw") else "HEILHAUS")
                            awc = (46, 88, 52) if sh_id.endswith("0X7hG") else (150, 32, 32)
                            try:
                                bh.add_shopfront("0", ground_h=min(floor_h + 0.35, 3.35), sign_text=txt, awning_color=awc)
                                shop_done = True
                                shop_face = "0"
                            except Exception:
                                pass
                        elif sh_id.endswith("way/1540111331") or sh_id.endswith("00xnfZ") or sh_id.endswith("00xng2"):
                            txt = "FEINKOST" if sh_id.endswith("way/1540111331") else "BISTRO"
                            try:
                                bh.add_shopfront("0", ground_h=min(floor_h + 0.35, 3.35), sign_text=txt, awning_color=(28, 68, 128))
                                shop_done = True
                                shop_face = "0"
                            except Exception:
                                pass
                    for fi, (fk, fr) in enumerate(face_list):
                        if fi >= 3 and area < 200:
                            break
                        if tris_left(0) < 180:
                            break
                        L = float(fr["L"])
                        if L < 4.2:
                            continue
                        bays = max(1, min(4 if pid == 3 else 10, int(round(L / 4.8))))
                        kbk._emit_compact_facade_windows(sc, bh, fk, floors=win_floors, bays=bays,
                                                         with_shop_ground=(shop_done and fk == "0"), frame_mat=frame_mat)
                else:
                    # Deep 3D recessed wall-opening windows + balcony on 1 hero residential per zone
                    try:
                        for fk, fr in _canonical_face_items(bh)[:2]:
                            L = float(fr["L"])
                            if L < 8.0:
                                continue
                            bays = max(2, min(3, int(round(L / 4.8))))
                            if sh_id.endswith("00uLmy"):
                                bh.add_window_grid(fk, floors=min(floors, 3), bays=bays, style="casement_de", recess=0.11, frame_mat=frame_mat)
                        if sh_id.endswith("00uLmy") and floors >= 3:
                            bh.add_balcony_stack("0", bay_indices=[1], floors=[1, 2], depth=1.12, style="metal_railing", parapet_h=1.02, flowers="lush")
                    except Exception:
                        pass
                # Entry door on hero residentials
                if tris_left(reserve) > 650 and not shop_done and sh_id[-4:] in ("uLmy", "X7hG", "xnel", "xneu", "uLmw", "uLmc"):
                    try:
                        bh.add_entry_door("0", center_u=None, width=1.12, height=2.25, with_canopy=True)
                    except Exception:
                        pass
                # Chimneys + ridge cap + dormers (cheap, signature Nordstadt roof silhouette)
                _add_ridge_cap(sc, bh)
                _add_chimneys(sc, bh, n=2 if area > 260 else 1)
                if area >= 230.0 and floors >= 2 and tris_left(0) > 120:
                    _add_dormers(sc, bh, n_per_side=1, wall_mat=wall_mat, roof_mat=roof_mat, trim=frame_mat)
                bh.flush_faces()
            else:
                # Industrial / commercial / office building
                is_office = sh_id.endswith("way/984724352") or sh_id.endswith("way/165013634")
                is_med_hall = (area >= 300.0 and area < 1200.0 and not is_office)
                if is_office:
                    add_ribbon_glazing(sc, bh, tri_cap=cap_full, max_faces=10)
                    add_roof_hvac(sc, bh, 4)
                    add_roof_solar(sc, bh, n_strips=4, frac_x=0.34)
                    add_roof_vents(sc, bh, 4)
                    add_loading_docks(sc, bh, 3)
                    bh.flush_faces()
                elif sh_id.endswith("00uLl7_N") or sh_id.endswith("00uLl7_S"):
                    # Hero Kraftzentrale wings
                    bh.flush_faces()
                    rows = 2 if sh_id.endswith("_N") else 1
                    add_industrial_facade(sc, bh, wall_mat="brick_red_de", tri_cap=cap_full, rows=rows, max_faces=6,
                                          bay_w=4.4, max_bays=9, trim_mat="KS081_ConcreteLightDE", pil_mat="KS081_BrickDarkDE")
                    add_sawtooth_rows(sc, bh, n_rows=12 if sh_id.endswith("_N") else 7, row_w=5.4, height=2.1,
                                      frac_w=0.92, span_frac=0.44)
                    add_roof_deck(sc, bh, mat="KS081_RoofDeckDE")
                    add_roof_hvac(sc, bh, 3)
                    add_roof_vents(sc, bh, 3)
                    add_parapet_coping(sc, bh, mat="KS081_ConcreteLightDE")
                elif sh_id.endswith("00xnfM"):
                    bh.flush_faces()
                    add_industrial_facade(sc, bh, wall_mat="brick_red_de", tri_cap=cap_full, rows=1, max_faces=6,
                                          bay_w=4.4, max_bays=6, trim_mat="KS081_ConcreteLightDE", pil_mat="KS081_BrickDarkDE")
                    add_roof_deck(sc, bh, mat="KS081_RoofDeckDE")
                elif area >= 1200.0:
                    # Huge Henschel/Rothenditmold halls
                    bh.flush_faces()
                    hi_rows = 3 if (h_total >= 16.0 and tris_left(reserve) > 900) else 2
                    add_industrial_facade(sc, bh, wall_mat=wall_mat, tri_cap=cap_full, rows=hi_rows,
                                          max_faces=8, bay_w=4.3, max_bays=11)
                    add_sawtooth_rows(sc, bh, n_rows=11, row_w=5.2, height=2.0, frac_w=0.90, span_frac=0.36)
                    add_roof_deck(sc, bh, mat="KS081_RoofDeckDE")
                    add_loading_docks(sc, bh, 4)
                    add_roof_hvac(sc, bh, 4)
                    add_roof_vents(sc, bh, 4)
                    add_roof_solar(sc, bh, n_strips=2, frac_x=0.24)
                    add_parapet_coping(sc, bh, mat=("KS081_ConcreteLightDE" if "brick" in wall_mat else "KS081_ConcreteDarkDE"))
                    if tris_left(0) > 320:
                        add_wall_dock_canopies(sc, bh, n=2, out=2.9, bounds=(x0, x1, z0, z1))
                elif area >= 550.0 or h_total >= 12.0:
                    bh.flush_faces()
                    if is_med_hall and area < 1250.0 and h_total <= 12.5 and not sh_id.endswith("00xneN") and not sh_id.endswith("00xneY"):
                        if tris_left(reserve) > 260:
                            for fk, fr in _canonical_face_items(bh)[:5]:
                                if sc.mesh.triangle_count() >= cap_full:
                                    break
                                L = float(fr["L"])
                                if L < 4.5:
                                    continue
                                bays = max(2, min(7 if pid == 3 else 10, int(round(L / 4.3))))
                                kbk._emit_compact_facade_windows(sc, bh, fk, floors=min(floors, 3), bays=bays, frame_mat="DarkMetalFrameDE")
                            add_roof_hvac(sc, bh, 2)
                            add_roof_solar(sc, bh, n_strips=1, frac_x=0.24)
                    else:
                        add_industrial_facade(sc, bh, wall_mat=wall_mat, tri_cap=cap_full,
                                              rows=2 if (h_total >= 11.5 and tris_left(reserve) > 420) else 1,
                                              max_faces=8, bay_w=4.4, max_bays=(6 if pid == 3 else 8))
                        add_sawtooth_rows(sc, bh, n_rows=9, row_w=5.2, height=1.9, frac_w=0.88, span_frac=0.34)
                        add_roof_deck(sc, bh, mat="KS081_RoofDeckLightDE" if "plaster" in wall_mat else "KS081_RoofDeckDE")
                        add_loading_docks(sc, bh, 3 if area >= 900.0 else 2)
                        add_roof_hvac(sc, bh, 2)
                        add_roof_vents(sc, bh, 2)
                        if tris_left(0) > 210:
                            add_parapet_coping(sc, bh, mat=("KS081_ConcreteLightDE" if "brick" in wall_mat else "KS081_ConcreteDarkDE"))
                        if tris_left(0) > 260:
                            add_wall_dock_canopies(sc, bh, n=2, out=2.8, bounds=(x0, x1, z0, z1))
                else:
                    # Small flat-roofed buildings / garages / commercial
                    bh.flush_faces()
                    frame_mat = "DarkMetalFrameDE"
                    if tris_left(reserve) > 130:
                        for fk, fr in _canonical_face_items(bh)[:5]:
                            if sc.mesh.triangle_count() >= cap_full:
                                break
                            L = float(fr["L"])
                            if L < 3.8:
                                continue
                            bays = max(1, min(4 if pid == 3 else 10, int(round(L / 4.4))))
                            kbk._emit_compact_facade_windows(sc, bh, fk, floors=min(floors, 3), bays=bays, frame_mat=frame_mat)
                        add_roof_hvac(sc, bh, 1)
                        add_roof_vents(sc, bh, 1)
                        if area >= 100.0 and (added % 2 == 0) and tris_left(0) > 150:
                            add_flat_roof_kit(sc, bh, wall_mat=wall_mat)
                        elif area >= 65.0:
                            add_roof_deck(sc, bh, mat="KS081_RoofDeckLightDE")

    # --- Bespoke hero landmarks -------------------------------------------
    # 1) uLl7 Kraftzentrale: 61.08 m tapered octagonal chimney on north wing
    if "Building_DEHE06180000uLl7_N" in hero_cache:
        bh_n = hero_cache["Building_DEHE06180000uLl7_N"][0]
        bh_s = hero_cache["Building_DEHE06180000uLl7_S"][0] if "Building_DEHE06180000uLl7_S" in hero_cache else None
        tx, tz = 5210.0, -7772.0
        g_y = float(sc.ground_y(tx, tz))
        add_tapered_tower(sc, tx, tz, g_y, g_y + 61.08, r_base=4.7, r_top=2.6,
                          wall_mat="KS081_BrickDarkDE", trim_mat="KS081_BrickTrimDE",
                          pedestal_h=10.5, pedestal_r=6.4, n_bands=5, lancets=True)
        add_sign_text_board(sc, bh_n, "HENSCHEL WERK", wm=22.0, bg_rgb=(96, 28, 22), face_key="2")
        add_rooftop_sign(sc, bh_n, "HENSCHEL WERK", face_key="2", u_frac=0.56, hm=3.6, lift=1.25, bg_rgb=(96, 28, 22))
        add_rooftop_sign(sc, bh_n, "HENSCHEL WERK", face_key="4", u_frac=0.50, hm=3.1, lift=1.10, bg_rgb=(96, 28, 22))
        add_rooftop_sign(sc, bh_n, "HENSCHEL WERK", face_key="0", u_frac=0.30, hm=3.3, lift=1.15, bg_rgb=(96, 28, 22))
        if bh_s is not None and tris_left(0) > 140:
            add_sign_text_board(sc, bh_s, "KRAFTZENTRALE", wm=21.0, bg_rgb=(28, 32, 38), face_key="0")
            add_rooftop_sign(sc, bh_s, "KRAFTZENTRALE", face_key="0", u_frac=0.42, hm=3.4, lift=1.15, bg_rgb=(34, 40, 48))
            add_rooftop_sign(sc, bh_s, "KRAFTZENTRALE", face_key="2", u_frac=0.58, hm=3.2, lift=1.10, bg_rgb=(34, 40, 48))
        # Unified Kraftzentrale complex: elevated steel-truss + insulated steam-pipe bridge over service road #39
        add_steam_pipe_bridge(sc, x0=5191.8, x1=5197.8, z_a=-7798.9, z_b=-7808.9, y_bot=172.65, y_top=176.40)
        # Rooftop boiler-house steam pipe racks on both wings
        _add_edge_roof_rack(sc, bh_n, length_max=20.0)
        if bh_s is not None:
            _add_edge_roof_rack(sc, bh_s, length_max=15.0)
        # Rooftop furnace stacks (distinctive vertical silhouettes + smoke/flue accent)
        add_industrial_boiler_stack(sc, 5259.0, -7787.0, bh_n.eave_y + 0.18, height=10.5, r_bot=1.08, r_top=0.74)
        add_industrial_boiler_stack(sc, 5259.0, -7747.0, bh_n.eave_y + 0.18, height=8.8, r_bot=0.98, r_top=0.68)
        if bh_s is not None:
            add_industrial_boiler_stack(sc, 5259.0, -7835.0, bh_s.eave_y + 0.18, height=9.6, r_bot=1.02, r_top=0.70)
        # External steel fire escapes with caged ladders (west wall + service road south face)
        add_fire_escape(sc, bh_n, bounds=(x0, x1, z0, z1), face_key="4", u_frac=0.50)
        add_fire_escape(sc, bh_n, bounds=(x0, x1, z0, z1), face_key="2", u_frac=0.36)
        if bh_s is not None:
            add_fire_escape(sc, bh_s, bounds=(x0, x1, z0, z1), face_key="0", u_frac=0.30)

    # 2) xnfM 46.12 m North tower on 13.85 m base
    if "Building_DEHE06180000xnfM" in hero_cache:
        bh, bld = hero_cache["Building_DEHE06180000xnfM"]
        fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
        spot = _find_tower_spot(fp, 4.2, (5703.0, -7811.0))
        if spot is not None:
            tx, tz = spot
            g_y = float(sc.ground_y(tx, tz))
            roof_y = float(bh.eave_y) + 0.16 - 0.22
            add_tapered_tower(sc, tx, tz, roof_y, g_y + 46.12, r_base=3.9, r_top=2.35,
                              wall_mat="KS081_BrickDarkDE", trim_mat="KS081_BrickTrimDE",
                              pedestal_h=0.0, n_bands=4, lancets=True)

    # 3) uLih huge North Henschel hall
    if "Building_DEHE06180000uLih" in hero_cache and tris_left(0) > 120:
        bh = hero_cache["Building_DEHE06180000uLih"][0]
        add_sign_text_board(sc, bh, "HENSCHEL", wm=22.0, bg_rgb=(116, 26, 20), face_key="1")
        add_rooftop_sign(sc, bh, "HENSCHEL", face_key="1", u_frac=0.50, hm=4.1, lift=1.30, bg_rgb=(116, 26, 20))
        add_rooftop_sign(sc, bh, "HENSCHEL", face_key="2", u_frac=0.42, hm=3.8, lift=1.25, bg_rgb=(116, 26, 20))
        add_rooftop_sign(sc, bh, "HENSCHEL", face_key="4", u_frac=0.50, hm=3.8, lift=1.25, bg_rgb=(116, 26, 20))
        _add_edge_roof_rack(sc, bh, length_max=22.0)
        add_roof_hatch_boxes(sc, bh, [(0.16, 0.56, 3.2, 1.9), (0.80, 0.44, 2.8, 1.8)], hump_h=1.15)
        add_industrial_boiler_stack(sc, 5742.0, -7890.0, bh.eave_y + 0.18, height=9.2, r_bot=1.04, r_top=0.72)
        add_industrial_boiler_stack(sc, 5620.0, -7890.0, bh.eave_y + 0.18, height=7.8, r_bot=0.94, r_top=0.66)
        add_fire_escape(sc, bh, bounds=(x0, x1, z0, z1), face_key="1", u_frac=0.55)
    # 4) xneZ giant Rothenditmold brick assembly hall
    if "Building_DEHE06180000xneZ" in hero_cache and tris_left(0) > 120:
        bh = hero_cache["Building_DEHE06180000xneZ"][0]
        add_sign_text_board(sc, bh, "ROTHENDITMOLD", wm=22.0, bg_rgb=(116, 26, 20), face_key="1")
        add_rooftop_sign(sc, bh, "ROTHENDITMOLD", face_key="1", u_frac=0.50, hm=4.3, lift=1.30, bg_rgb=(116, 26, 20))
        add_rooftop_sign(sc, bh, "ROTHENDITMOLD", face_key="4", u_frac=0.30, hm=3.9, lift=1.25, bg_rgb=(116, 26, 20))
        _add_edge_roof_rack(sc, bh, length_max=22.0)
        add_roof_hatch_boxes(sc, bh, [(0.24, 0.62, 3.0, 2.0), (0.72, 0.36, 2.6, 1.8)], hump_h=1.15)
        add_industrial_boiler_stack(sc, 5675.0, -7736.0, bh.eave_y + 0.18, height=9.4, r_bot=1.04, r_top=0.72)
        add_fire_escape(sc, bh, bounds=(x0, x1, z0, z1), face_key="1", u_frac=0.50)
        add_fire_escape(sc, bh, bounds=(x0, x1, z0, z1), face_key="4", u_frac=0.30)
    # 5) 019LiU hall
    if "Building_DEHE061800019LiU" in hero_cache and tris_left(0) > 120:
        bh = hero_cache["Building_DEHE061800019LiU"][0]
        add_sign_text_board(sc, bh, "WERK SUED", wm=17.0, bg_rgb=(26, 32, 40), face_key="3")
        add_rooftop_sign(sc, bh, "WERK SUED", face_key="1", u_frac=0.50, hm=2.9, lift=0.95, bg_rgb=(26, 32, 40))
        add_rooftop_sign(sc, bh, "WERK SUED", face_key="3", u_frac=0.50, hm=2.9, lift=0.95, bg_rgb=(26, 32, 40))
        add_fire_escape(sc, bh, bounds=(x0, x1, z0, z1), face_key="3", u_frac=0.50)
        add_fire_escape(sc, bh, bounds=(x0, x1, z0, z1), face_key="2", u_frac=0.50)
        add_industrial_boiler_stack(sc, 5630.0, -7793.0, bh.eave_y + 0.18, height=6.6, r_bot=0.86, r_top=0.62)
    # 5b) Supporting Henschel / Rothenditmold annex boiler stacks
    for st_id, sx_, sz_, sh_, sr0, sr1 in (
        ("Building_DEHE06180000xnf0", 5586.0, -7760.5, 8.6, 1.00, 0.70),
        ("Building_DEHE06180000xnfO", 5745.0, -7795.0, 8.2, 0.96, 0.68),
        ("Building_DEHE06180000xnfO", 5690.0, -7771.0, 7.0, 0.88, 0.62),
        ("Building_DEHE06180000xnfw", 5608.0, -7760.0, 8.8, 1.02, 0.70),
        ("Building_DEHE06180000xnf0", 5586.0, -7772.0, 0.0, 0.0, 0.0),
    ):
        if sh_ <= 0.0:
            continue
        if st_id in hero_cache and tris_left(0) > 160:
            _bh_st = hero_cache[st_id][0]
            add_industrial_boiler_stack(sc, sx_, sz_, _bh_st.eave_y + 0.18, height=sh_, r_bot=sr0, r_top=sr1)
    # 6) Fraunhofer IEE office & DIAkom Kassel
    if "way/984724352" in hero_cache and tris_left(0) > 140:
        bh = hero_cache["way/984724352"][0]
        add_sign_text_board(sc, bh, "Fraunhofer IEE", wm=16.0, bg_rgb=(16, 58, 122), face_key="4")
        add_rooftop_sign(sc, bh, "Fraunhofer IEE", face_key="4", u_frac=0.50, hm=2.9, lift=1.1, bg_rgb=(16, 58, 122))
        add_roof_deck(sc, bh, mat="KS081_RoofDeckLightDE")
        add_roof_hvac(sc, bh, 3)
        add_roof_solar(sc, bh, n_strips=4, frac_x=0.34)
    if "way/165013634" in hero_cache and tris_left(0) > 140:
        bh = hero_cache["way/165013634"][0]
        add_sign_text_board(sc, bh, "DIAkom Kassel", wm=14.0, bg_rgb=(34, 44, 56), face_key="4")
        add_rooftop_sign(sc, bh, "DIAkom Kassel", face_key="4", u_frac=0.50, hm=2.7, lift=1.0, bg_rgb=(34, 44, 56))
        add_roof_deck(sc, bh, mat="KS081_RoofDeckLightDE")
        add_roof_hvac(sc, bh, 2)
        add_roof_solar(sc, bh, n_strips=3, frac_x=0.30)
    # 7) Heilhaus hospice sign
    if "Building_DEHE06180001hDMX" in hero_cache and tris_left(0) > 110:
        bh = hero_cache["Building_DEHE06180001hDMX"][0]
        add_sign_text_board(sc, bh, "HEILHAUS HOSPIZ", wm=10.0, bg_rgb=(34, 84, 66))
    if "Building_DEHE06180000uLmy" in hero_cache and tris_left(0) > 110:
        bh = hero_cache["Building_DEHE06180000uLmy"][0]
        add_sign_text_board(sc, bh, "HEILHAUS", wm=11.0, bg_rgb=(34, 84, 66))

    # External steel fire escapes on tall mid-zone production buildings
    for fe_id, fe_face, fe_u in (("Building_DEHE06180000uLhH", "0", 0.5), ("Building_DEHE06180000xneY", "0", 0.35),
                                 ("Building_DEHE06180000xneX", "1", 0.50),
                                 ("Building_DEHE06180000xng3", "3", 0.42)):
        if fe_id in hero_cache and tris_left(0) > 260:
            try:
                add_fire_escape(sc, hero_cache[fe_id][0], bounds=(x0, x1, z0, z1), face_key=fe_face, u_frac=fe_u)
            except Exception:
                pass

    # --- Bus shelter + NVV pylon + benches near Fraunhofer Institut stop (mid Rothenditmold, zone D / pid 3)
    if pid == 3:
        shelter_pt = (5670.0, -7545.0)
        try:
            sc.add_bus_shelter(shelter_pt, yaw=166.0, bays=2, style="de_glass_dark")
            global_props.append(shelter_pt)
        except Exception:
            pass
        for cand, kind in (((5675.5, -7548.5), "pylon"), ((5665.0, -7541.0), "bench"), ((5673.0, -7542.5), "bench")):
            try:
                if sc.is_asphalt(*cand):
                    continue
                if kind == "pylon":
                    furniture_de.add_nvv_stop_pylon(sc, cand, yaw=166.0)
                else:
                    furniture_de.add_german_park_bench(sc, cand, yaw=76.0, length=1.8)
                global_props.append(cand)
            except Exception:
                pass
        # Additional verified Fraunhofer intersection furniture (benches, postbox, planter)
        for cand, kind, cyaw in (
            ((5661.0, -7539.5), "bench", 166.0),
            ((5668.0, -7539.0), "planter", 0.0),
            ((5662.0, -7547.0), "postbox", 76.0),
        ):
            try:
                if sc.is_asphalt(*cand):
                    continue
                if kind == "bench":
                    furniture_de.add_german_park_bench(sc, cand, yaw=cyaw, length=1.8)
                elif kind == "planter":
                    furniture_de.add_hex_concrete_planter(sc, cand, yaw=cyaw, with_shrub=True)
                elif kind == "postbox":
                    furniture_de.add_deutsche_post_box(sc, cand, yaw=cyaw)
                global_props.append(cand)
            except Exception:
                pass
    # Additional junction furniture near Schillerstrasse / Heilhaus junction (zone B / pid 1)
    if pid == 1:
        for cand, kind, cyaw in (
            ((5435.5, -7730.2), "bench", 0.0),
            ((5448.7, -7733.0), "planter", 35.0),
            ((5445.7, -7732.3), "bollard", 0.0),
        ):
            try:
                if sc.is_asphalt(*cand):
                    continue
                if kind == "bench":
                    furniture_de.add_german_park_bench(sc, cand, yaw=cyaw, length=1.8)
                elif kind == "planter":
                    furniture_de.add_hex_concrete_planter(sc, cand, yaw=cyaw, with_shrub=True)
                else:
                    furniture_de.add_stvo_bollard(sc, cand, yaw=cyaw, style="drop_post")
                global_props.append(cand)
            except Exception:
                pass

    # --- Yards, containers, crosswalks, sidewalks, curbs -----------------
    # Crosswalks (auto-shrunk flush RM_ZebraWhiteDE, clipped to zone bounds)
    cross_specs = {
        0: [((5151.2, -7735.3), (1.0, 0.014)), ((5154.9, -7713.5), (-0.993, 0.117)), ((5158.6, -7887.3), (0.151, -0.989))],
        1: [((5413.3, -7722.0), (-0.999, 0.040)), ((5436.4, -7674.2), (-0.997, 0.080)), ((5440.0, -7739.0), (0.0, 1.0))],
        2: [],
        3: [],
        4: [((5931.0, -7692.4), (-0.997, 0.072)), ((5976.9, -7695.7), (-0.997, 0.072))],
    }
    for center, rdir in cross_specs.get(pid, []):
        try:
            add_zebra_auto(sc, center, rdir, half_w=1.6, max_span=8.5, bounds=qbbox)
        except Exception:
            pass

    # Verified short terrain-following granite curb + sidewalk strips closing Zone B/C gaps
    manual_sidewalks = {
        0: [((5264.8, -7745.0), (5267.6, -7794.0), 1), ((5267.3, -7840.0), (5267.3, -7809.5), -1),
            ((5158.5, -7809.5), (5158.5, -7840.5), -1), ((5118.0, -7794.0), (5138.0, -7796.5), -1),
            ((5227.4, -7851.6), (5267.3, -7843.4), 1), ((5139.9, -7821.5), (5109.8, -7827.2), -1),
            ((5144.3, -7710.8), (5149.0, -7723.7), 1), ((5132.0, -7715.2), (5136.7, -7728.2), -1)],
        1: [((5435.3, -7741.2), (5422.8, -7741.1), 1), ((5421.8, -7741.1), (5409.3, -7741.0), 1),
            ((5410.3, -7741.0), (5397.8, -7740.9), 1), ((5435.3, -7734.9), (5422.9, -7734.7), -1),
            ((5421.9, -7734.7), (5409.4, -7734.6), -1), ((5410.4, -7734.6), (5397.9, -7734.5), -1),
            ((5436.1, -7726.1), (5421.2, -7725.5), 1), ((5436.3, -7719.7), (5421.5, -7719.1), -1),
            ((5424.4, -7759.9), (5427.6, -7755.9), 1), ((5427.8, -7755.6), (5430.9, -7751.7), 1),
            ((5430.7, -7752.0), (5433.8, -7748.0), 1), ((5431.2, -7765.3), (5434.4, -7761.3), -1),
            ((5434.6, -7761.0), (5437.7, -7757.1), -1), ((5437.5, -7757.4), (5440.7, -7753.4), -1)],
        2: [((5837.6, -7848.8), (5825.3, -7837.3), -1), ((5823.9, -7836.1), (5810.8, -7823.8), -1),
            ((5782.7, -7822.3), (5773.1, -7807.1), 1)],
        3: [((5673.9, -7549.8), (5656.7, -7554.0), -1), ((5654.9, -7554.4), (5637.7, -7558.6), -1),
            ((5676.4, -7560.3), (5659.2, -7564.5), 1), ((5633.3, -7548.0), (5649.5, -7545.1), 1),
            ((5650.5, -7544.9), (5663.6, -7542.5), 1), ((5630.5, -7542.6), (5650.2, -7538.9), 1)],
    }
    has_manual_sw = len(manual_sidewalks.get(pid, [])) > 0
    n_sw_manual = add_manual_sidewalks(sc, manual_sidewalks.get(pid, []), qbbox, bld_polys, width=1.9, curb_h=0.12)
    if has_manual_sw:
        # Manual granite-curb sidewalks already cover every target corridor; skip overlapping auto ribbons.
        n_sw_auto = 0
        n_curbs = 0
    else:
        n_sw_auto = add_sidewalks_from_fsb(sc, gt, qbbox, bld_polys, max_segs={0: 1, 4: 4}.get(pid, 1), width=2.1)
        n_curbs = add_safe_curbs_from_fsb(sc, gt, qbbox, bld_polys, max_segs=4)
    n_sw = n_sw_manual + n_sw_auto

    # Industrial yard aprons + containers/pallets/dock bumpers (verified clear spots per 5 zones)
    apron_spots = {
        0: [(5272.0, -7782.0, 8.0, 10.0), (5272.5, -7824.0, 8.0, 12.0), (5212.0, -7847.5, 16.0, 4.5),
            (5273.2, -7771.0, 7.2, 4.8)],
        1: [(5424.0, -7829.5, 10.0, 3.8), (5474.0, -7804.5, 10.0, 4.0), (5472.0, -7828.0, 8.0, 3.8),
            (5436.0, -7840.0, 4.0, 7.0), (5445.0, -7858.0, 9.0, 4.8)],
        2: [(5688.0, -7850.5, 14.0, 5.0), (5630.0, -7850.0, 10.0, 4.5), (5700.0, -7835.0, 10.0, 4.0),
            (5765.0, -7868.0, 16.0, 4.6), (5676.0, -7846.5, 10.0, 5.0)],
        3: [(5540.0, -7734.0, 10.0, 4.2), (5628.0, -7642.0, 8.0, 4.0), (5632.0, -7750.0, 6.0, 8.0),
            (5525.0, -7713.0, 10.0, 4.8)],
        4: [(5930.0, -7539.5, 14.0, 4.5), (5890.0, -7518.0, 4.5, 12.0), (5948.0, -7766.5, 12.0, 4.5),
            (5935.0, -7770.0, 9.0, 4.8)],
    }
    # Aprons used purely as truck hardstand pads (no containers; trucks park on them)
    no_decor_pads = {(0, 3), (1, 4), (2, 4), (3, 3), (4, 3)}
    apron_centers = []
    for ai, (apx, apz, aw, ad) in enumerate(apron_spots.get(pid, [])):
        try:
            ok_ap = True
            for poly in bld_polys:
                if _dist_to_poly(apx, apz, poly) < 1.2:
                    ok_ap = False
                    break
            if ok_ap and add_yard_apron(sc, apx, apz, aw, ad):
                used_pts = []
                if (pid, ai) not in no_decor_pads:
                    used_pts = decorate_dock_apron(sc, apx, apz, aw, ad, pid, ai, bld_polys) or []
                else:
                    # a couple of low yellow wheel-stops at the pad outer edge for truck bays
                    long_x = aw >= ad
                    for k in (-0.25, 0.25):
                        bx_ = apx + (k * aw if long_x else 0.5 * aw - 0.45)
                        bz_ = apz + (0.5 * ad - 0.45 if long_x else k * ad)
                        if not sc.is_asphalt(bx_, bz_) and all(_dist_to_poly(bx_ + dx, bz_ + dz, p) > 0.8 for p in bld_polys for dx, dz in ((0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8))):
                            if add_yellow_bumper(sc, bx_, bz_, yaw_deg=(0.0 if long_x else 90.0), length=1.45):
                                used_pts.append((bx_, bz_))
                apron_centers.append((apx, apz))
                global_props.append((apx, apz))
                for q in used_pts:
                    global_props.append(q)
        except Exception:
            pass

    # Sculpted commercial box trucks / delivery lorries at loading yards (strictly off-asphalt).
    truck_specs = {
        0: [(5273.2, -7771.0, -90.0, "KS081_TruckBodyDE", "KS081_TruckRedDE")],
        1: [(5445.0, -7858.0, 0.0, "KS081_TruckBodyDE", "KS081_TruckRedDE")],
        2: [(5676.0, -7846.5, 0.0, "KS081_TruckBodyDE", "KS081_TruckRedDE")],
        3: [(5525.0, -7713.0, 0.0, "KS081_TruckBodyDE", "KS081_TruckRedDE")],
        4: [(5935.0, -7770.0, 0.0, "KS081_TruckBodyDE", "KS081_TruckRedDE")],
    }
    n_trucks = 0
    for ti, (tx, tz, tyaw, bmat, cmat) in enumerate(truck_specs.get(pid, [])):
        try:
            if not sc.is_asphalt(tx, tz) and add_box_truck(sc, tx, tz, tyaw, box_mat=bmat, cab_mat=cmat,
                                                           eid=f"truck{ti}"):
                n_trucks += 1
                # reserve lengthwise truck footprint for trees / lamps / parked cars
                rad_t = math.radians(tyaw)
                fx_t, fz_t = math.cos(rad_t), -math.sin(rad_t)
                for off in (-3.2, -1.6, 0.0, 1.6, 3.2):
                    global_props.append((tx + fx_t * off, tz + fz_t * off))
        except Exception:
            pass

    # Cycle 5: stacked ISO containers on verified concrete pads + forklift at the Zone D loading apron.
    stack_specs = {
        3: [((5632.0, -7748.0), 0.0, "KS081_SignBlueDE"), ((5632.0, -7748.0), 0.0, "KS081_MonitorRoofDE", 2.62)],
        0: [((5212.0, -7848.6), 0.0, "KS081_SignBlueDE")],
        2: [((5765.0, -7868.6), 0.0, "KS081_SignBlueDE")],
        4: [((5948.0, -7767.1), 0.0, "KS081_SignBlueDE")],
    }
    n_stack = 0
    for _sp_ in stack_specs.get(pid, []):
        try:
            cx_, cz_, cyaw, cmat = _sp_[:4]
            lift_y = _sp_[4] if len(_sp_) > 4 else 0.0
            if sc.is_asphalt(cx_, cz_):
                continue
            if lift_y:
                # upper stacked container lifted by lift_y over the bottom one
                ok0 = sc.ground_y(cx_, cz_)
                # emulate add_container but offset vertically
                a = math.radians(cyaw)
                ca, sa = math.cos(a), math.sin(a)
                hl, hw = 5.8 * 0.5, 2.35 * 0.5
                y0, y1 = float(ok0) - 0.14 + lift_y, float(ok0) + 2.55 + lift_y

                def P_(u, v, y):
                    return (cx_ + u * ca - v * sa, y, cz_ + u * sa + v * ca)
                add_quad_w(sc, [P_(-hl, -hw, y1), P_(hl, -hw, y1), P_(hl, hw, y1), P_(-hl, hw, y1)], cmat, 2.0, expected_n=(0, 1, 0))
                add_quad_w(sc, [P_(-hl, -hw, y0), P_(hl, -hw, y0), P_(hl, -hw, y1), P_(-hl, -hw, y1)], cmat, 2.0, expected_n=(sa, 0, -ca))
                add_quad_w(sc, [P_(hl, hw, y0), P_(-hl, hw, y0), P_(-hl, hw, y1), P_(hl, hw, y1)], cmat, 2.0, expected_n=(-sa, 0, ca))
                add_quad_w(sc, [P_(hl, -hw, y0), P_(hl, hw, y0), P_(hl, hw, y1), P_(hl, -hw, y1)], cmat, 2.0, expected_n=(ca, 0, sa))
                add_quad_w(sc, [P_(-hl, hw, y0), P_(-hl, -hw, y0), P_(-hl, -hw, y1), P_(-hl, hw, y1)], cmat, 2.0, expected_n=(-ca, 0, -sa))
                n_stack += 1
                global_props.append((cx_, cz_))
            elif add_container(sc, cx_, cz_, yaw_deg=cyaw, mat=cmat):
                n_stack += 1
                global_props.append((cx_, cz_))
        except Exception:
            pass

    fork_specs = {3: [(5537.6, -7714.6, 180.0)]}
    n_fork = 0
    for fi_, (fx_, fz_, fyaw) in enumerate(fork_specs.get(pid, [])):
        try:
            if add_forklift(sc, fx_, fz_, fyaw, eid=f"fork{fi_}"):
                n_fork += 1
                global_props.append((fx_, fz_))
        except Exception:
            pass

    # Pad-mounted electrical transformer cabinets & dock bollards + industrial warning signs.
    cabinet_specs = {
        0: [(5278.6, -7782.0, 90.0), (5278.6, -7824.0, 90.0)],
        1: [(5431.0, -7829.5, 90.0), (5463.0, -7828.0, 90.0)],
        2: [(5696.8, -7850.5, 90.0), (5636.5, -7850.0, 90.0)],
        3: [(5546.5, -7734.0, 90.0), (5519.8, -7714.1, 90.0), (5536.8, -7710.6, 90.0)],
        4: [(5938.8, -7539.5, 90.0), (5940.5, -7766.5, 90.0)],
    }
    n_cab = 0
    for ci, (cx_, cz_, cyaw) in enumerate(cabinet_specs.get(pid, [])):
        try:
            if not sc.is_asphalt(cx_, cz_) and add_transformer_cabinet(sc, cx_, cz_, cyaw, eid=f"cab{ci}"):
                n_cab += 1
                global_props.append((cx_, cz_))
        except Exception:
            pass
    bollard_specs = {
        0: [(5270.5, -7787.5), (5212.0, -7844.5)],
        1: [(5468.5, -7804.5), (5469.0, -7830.5)],
        2: [(5681.0, -7854.0), (5695.0, -7854.0), (5625.0, -7854.0), (5635.0, -7854.0),
            (5681.0, -7846.5), (5651.5, -7847.0)],
        3: [(5534.5, -7731.5), (5628.0, -7745.5), (5520.6, -7710.7), (5530.6, -7715.7), (5518.4, -7716.2), (5534.2, -7716.4)],
        4: [(5938.0, -7542.5), (5954.5, -7769.0)],
    }
    n_boll = 0
    for (bx_, bz_) in bollard_specs.get(pid, []):
        try:
            if add_bollard_clean(sc, bx_, bz_):
                n_boll += 1
                global_props.append((bx_, bz_))
        except Exception:
            pass
    warn_specs = {
        0: [(5266.0, -7743.2, 180.0), (5224.0, -7848.0, 90.0)],
        1: [(5440.0, -7834.5, 180.0), (5436.0, -7845.0, 60.0)],
        2: [(5640.5, -7841.0, 180.0), (5636.5, -7847.0, 170.0), (5758.0, -7871.5, 180.0)],
        3: [(5545.5, -7736.5, 180.0), (5624.0, -7639.0, 0.0), (5534.6, -7709.6, 180.0), (5542.4, -7722.8, 330.0)],
        4: [(5922.0, -7536.5, 180.0), (5892.5, -7525.0, 0.0)],
    }
    n_warn = 0
    for (wx_, wz_, wyaw) in warn_specs.get(pid, []):
        try:
            if not sc.is_asphalt(wx_, wz_):
                add_stvo_sign_clean(sc, (wx_, wz_), wyaw, code="Z101", height=2.35)
                n_warn += 1
                global_props.append((wx_, wz_))
        except Exception:
            pass

    # Streetscape props / trees
    # Explicit verified flat off-asphalt parked vehicle fleet: (x, z, mapkit_yaw)
    # mapkit yaw = -atan2(dz, dx) world-angle so vehicle aligns along its street edge.
    car_spots = {
        0: [(5273.3, -7802.7, -94.1), (5232.0, -7882.0, -76.4), (5208.0, -7882.0, -76.8), (5235.0, -7687.0, 165.4),
            (5247.0, -7690.0, 165.4), (5214.0, -7693.0, 165.4), (5199.0, -7891.0, -85.3)],
        1: [(5420.5, -7652.5, 171.3), (5478.1, -7658.4, -165.6), (5369.4, -7752.5, 14.9), (5402.1, -7776.1, 14.9),
            (5476.0, -7813.0, -126.7), (5302.0, -7717.0, -164.8), (5443.0, -7789.0, -143.1), (5314.0, -7723.0, -164.8),
            (5335.0, -7807.0, 178.9), (5422.0, -7672.0, 175.4), (5350.0, -7750.0, 14.9), (5491.0, -7837.0, 157.4)],
        2: [(5804.9, -7861.0, -136.9), (5769.8, -7786.0, 36.4), (5768.2, -7800.8, 36.4), (5511.3, -7881.9, -98.4),
            (5522.3, -7880.3, -98.4), (5510.1, -7874.3, -98.4), (5521.2, -7872.7, -98.4), (5521.3, -7864.9, -98.4),
            (5551.0, -7837.0, 3.8), (5617.0, -7807.0, 142.6), (5785.0, -7798.0, 105.3), (5740.0, -7774.0, 16.8)],
        3: [(5749.3, -7733.2, 16.6), (5757.2, -7735.5, 16.6), (5763.9, -7741.7, -90.7), (5752.7, -7721.8, 16.6),
            (5760.6, -7724.1, 16.6), (5614.0, -7548.0, 9.1), (5608.0, -7557.0, 61.6), (5629.0, -7566.0, -166.4),
            (5596.0, -7746.0, 164.7), (5563.0, -7737.0, 164.7), (5740.0, -7719.0, 16.6), (5517.5, -7709.5, 164.8),
            (5570.0, -7739.0, 164.7), (5566.0, -7730.0, 164.7)],
        4: [(5925.0, -7843.9, 1.2), (5940.3, -7843.1, 1.2), (5948.0, -7843.2, 1.2), (5955.7, -7843.4, 1.2),
            (5963.3, -7843.6, 1.2), (5963.7, -7827.6, 1.2), (5971.4, -7827.7, 1.2), (5964.9, -7788.5, -177.3),
            (5858.0, -7501.8, 163.8), (5941.2, -7714.2, 2.1), (5909.0, -7570.0, 73.4), (5955.5, -7786.5, -177.3),
            (5945.0, -7726.0, 177.5), (5930.0, -7624.0, -163.6), (5978.0, -7840.0, -1.2), (5852.0, -7861.0, 167.8)],
    }
    cfg = {
        "trees": {0: 24, 1: 32, 2: 26, 3: 32, 4: 26}.get(pid, 20),
        "lamps": {0: 4, 1: 5, 2: 4, 3: 5, 4: 4}.get(pid, 4),
        "signs": {0: 2, 1: 2, 2: 2, 3: 3, 4: 2}.get(pid, 2),
        "misc": {0: 2, 1: 3, 2: 2, 3: 3, 4: 2}.get(pid, 2),
        "hedges": {0: 2, 1: 2, 2: 1, 3: 1, 4: 2}.get(pid, 2),
        "cars": {0: 5, 1: 8, 2: 6, 3: 5, 4: 8}.get(pid, 5),
        "bays": {0: 3, 1: 4, 2: 3, 3: 3, 4: 4}.get(pid, 2),
        "pits": {0: 8, 1: 8, 2: 6, 3: 8, 4: 6}.get(pid, 6),
        "auto_cars": False,
        "car_spots": car_spots.get(pid, []),
        "keepout_segs": manual_sidewalks.get(pid, []),
    }
    nt, nl, nf, nh, nc_cars, n_pits = _zone_props(sc, gt, qbbox, bld_polys, pid, global_props, cfg)

    if DRY:
        print(f"[KS-081][DRY] {eid}: blds={added}/{len(blds)} tris={sc.mesh.triangle_count()} verts={len(sc.mesh.verts)} "
              f"faces={len(sc.mesh.faces)} mats={len(set(sc.mesh.face_mats))} trees={nt} lamps={nl} furn={nf} hedges={nh} "
              f"cars={nc_cars} pits={n_pits} sidewalks={n_sw} curbs={n_curbs} trucks={n_trucks} cabs={n_cab} bolls={n_boll} "
              f"warns={n_warn} aprons={len(apron_centers)} budget_left={budget[0]}")
        return None

    glb_path = os.path.join(OUT_DIR, f"{eid}.glb")
    os.makedirs(OUT_DIR, exist_ok=True)
    res = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    if isinstance(res, tuple):
        ok, rep = res
    else:
        rep = res
        ok = bool(rep.get("ok", True))
    print(f"[KS-081] {eid}: ok={ok} blds={added}/{len(blds)} tris={sc.mesh.triangle_count()} size={rep.get('size_mib', 0):.2f}MiB "
          f"trees={nt} lamps={nl} furn={nf} hedges={nh} cars={nc_cars} pits={n_pits} sidewalks={n_sw} curbs={n_curbs} errs={rep.get('errors', [])[:4]}")
    return {
        "scene": sc,
        "id": eid,
        "name": ename,
        "glb": glb_path,
        "report": rep,
        "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
    }


# ---------------------------------------------------------------------------
# Ground-truth filtering & zoning
# ---------------------------------------------------------------------------
def _bbox_overlap_frac(w, d):
    wx0, wx1 = min(p[0] for p in w["polygon_world"]), max(p[0] for p in w["polygon_world"])
    wz0, wz1 = min(p[1] for p in w["polygon_world"]), max(p[1] for p in w["polygon_world"])
    dx0, dx1 = min(p[0] for p in d["polygon_world"]), max(p[0] for p in d["polygon_world"])
    dz0, dz1 = min(p[1] for p in d["polygon_world"]), max(p[1] for p in d["polygon_world"])
    ox = min(wx1, dx1) - max(wx0, dx0)
    oz = min(wz1, dz1) - max(wz0, dz0)
    if ox <= 0 or oz <= 0:
        return 0.0
    return (ox * oz) / max(float(w.get("area_m2") or 0.0), 1.0)


def clean_buildings(gt):
    bbox = gt["bbox"]
    blds = [b for b in gt["buildings"] if float(b.get("area_m2") or 0.0) >= 28.0]
    blds = [b for b in blds if bbox[0] <= b["cx"] <= bbox[1] and bbox[2] <= b["cz"] <= bbox[3]]
    blds = [b for b in blds if str(b["id"]) not in DROP_IDS]
    dehe = [b for b in blds if str(b["id"]).startswith("Building_")]
    ways = [b for b in blds if not str(b["id"]).startswith("Building_")]
    keep = []
    for b in sorted(dehe, key=lambda x: -float(x["area_m2"])):
        bx0, bx1 = min(p[0] for p in b["polygon_world"]), max(p[0] for p in b["polygon_world"])
        bz0, bz1 = min(p[1] for p in b["polygon_world"]), max(p[1] for p in b["polygon_world"])
        dup = False
        for k in keep:
            d = math.hypot(b["cx"] - k["cx"], b["cz"] - k["cz"])
            if d < 8.0 and 0.5 < b["area_m2"] / max(k["area_m2"], 1.0) < 2.0:
                dup = True
                break
            kx0, kx1 = min(p[0] for p in k["polygon_world"]), max(p[0] for p in k["polygon_world"])
            kz0, kz1 = min(p[1] for p in k["polygon_world"]), max(p[1] for p in k["polygon_world"])
            if bx0 >= kx0 - 2.0 and bx1 <= kx1 + 2.0 and bz0 >= kz0 - 2.0 and bz1 <= kz1 + 2.0 and b["area_m2"] < k["area_m2"] * 0.85:
                dup = True
                break
        if not dup:
            keep.append(b)
    kept_ways = []
    for w in sorted(ways, key=lambda x: -float(x["area_m2"])):
        if str(w.get("building_type") or "").lower() == "roof":
            continue
        if any(_bbox_overlap_frac(w, d) > 0.25 for d in dehe):
            continue
        kept_ways.append(w)
    final_dehe = []
    for d in keep:
        inside = False
        for w in kept_ways:
            if _poly_contains(d["cx"], d["cz"], w["polygon_world"]) and d["area_m2"] < w["area_m2"] * 0.60:
                inside = True
                break
        if not inside:
            final_dehe.append(d)
    all_keep = final_dehe + kept_ways
    print(f"[KS-081] cleaned buildings: {len(all_keep)} (dehe={len(final_dehe)}, ways={len(kept_ways)}) from {len(gt['buildings'])}")
    return all_keep


def zone_of(cx, cz):
    if cx < 5281.0:
        return 0
    if cx < 5500.0:
        return 1
    if cx >= 5840.0:
        return 4
    if cz < -7755.0:
        return 2
    return 3


def main():
    gt = kbk.load_sector_gt(SID)
    keep = clean_buildings(gt)
    buckets = {0: [], 1: [], 2: [], 3: [], 4: []}
    for b in keep:
        buckets[zone_of(b["cx"], b["cz"])].append(b)
    print("[KS-081] zone counts:", {k: len(v) for k, v in buckets.items()})

    specs_def = [ZONE_A, ZONE_B, ZONE_C, ZONE_D, ZONE_E]
    scene_specs = []
    global_props = []
    for pid, spec in enumerate(specs_def):
        out = build_subblock(spec, buckets[pid], gt, pid, global_props)
        if out is not None:
            scene_specs.append(out)

    if DRY:
        return
    out = kbk.register_sector_scenes(SID, scene_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print(f"[KS-081] registered sector scenes: {out}")


if __name__ == "__main__":
    main()
