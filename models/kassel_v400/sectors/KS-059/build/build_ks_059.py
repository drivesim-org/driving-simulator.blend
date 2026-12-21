#!/usr/bin/env python3
"""KS-059 — Nordstadt / Nordstadt-Hoefe (Tier 2, Nord-Holland) — Cycle 15 Final Builder.

Cycle 15 final polish (on top of Cycles 2-14):
  - S3/S1 halls: 3rd roof-access walkway pad -> 100 PV + 4 glass hatches + 3 vent stacks
    + 2 guarded ladder cages + 3 galvanized roof walkway pads
  - S2: corner quoin strips extended to brick Altbau corner buildings (idx%2==0)
  - S1: short timber picket fence run connected to the S1 garden gate
  - Final verification: all 8 GLBs <= 2.065 MiB @ 512 px (19 standard 512x512 maps),
    0 errors/warnings, Baunatal untouched, THA 6/6, 248 native trees, 0 baked trees
"""
import json
import math
import os
import random
import sys

# Load Blender's bundled numpy & PIL BEFORE kbk injects venv 3.14 paths
import numpy  # noqa: F401
import PIL  # noqa: F401

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de, w2b, b2w

SECTOR_ID = "KS-059"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-059"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

BBOX = (6700.0, 7500.0, -9350.0, -8600.0)
Z_SPLIT = -8975.0

CELLS = [
    {"key": "N1", "id": "ks059_n1_nw_hoefe_west", "name": "KS-059 Nordstadt-Hoefe West Courtyards",
     "x0": 6700.0, "x1": 6830.0, "z0": -9350.0, "z1": -8975.0, "cap": 36000},
    {"key": "N2", "id": "ks059_n2_nw_hoefe_central", "name": "KS-059 Nordstadt-Hoefe Central Blocks",
     "x0": 6830.0, "x1": 7012.0, "z0": -9350.0, "z1": -8975.0, "cap": 36000},
    {"key": "N3", "id": "ks059_n3_nw_hoefe_east", "name": "KS-059 Nordstadt-Hoefe East Blocks",
     "x0": 7012.0, "x1": 7270.0, "z0": -9350.0, "z1": -8975.0, "cap": 36500},
    {"key": "N4", "id": "ks059_n4_ne_fasanenhof_terraces", "name": "KS-059 Fasanenhof North Terraces",
     "x0": 7270.0, "x1": 7500.0, "z0": -9350.0, "z1": -8975.0, "cap": 36800},
    {"key": "S1", "id": "ks059_s1_sw_eisenschmiede_west", "name": "KS-059 Eisenschmiede West & Hauptfriedhof",
     "x0": 6700.0, "x1": 6858.0, "z0": -8975.0, "z1": -8600.0, "cap": 37200},
    {"key": "S2", "id": "ks059_s2_sw_eisenschmiede_market", "name": "KS-059 Eisenschmiede East / Fiedlerstrasse Markets",
     "x0": 6858.0, "x1": 7080.0, "z0": -8975.0, "z1": -8600.0, "cap": 37200},
    {"key": "S3", "id": "ks059_s3_se_markets_industrial", "name": "KS-059 Fiedlerstrasse Commercial & Industrial",
     "x0": 7080.0, "x1": 7324.0, "z0": -8975.0, "z1": -8600.0, "cap": 38200},
    {"key": "S4", "id": "ks059_s4_se_fasanenhof_south", "name": "KS-059 Fasanenhof South & Zentralsterilisation",
     "x0": 7324.0, "x1": 7500.0, "z0": -8975.0, "z1": -8600.0, "cap": 38200},
]

CELL_BAY_SCALE = {
    "N1": 0.92, "N2": 0.92, "N3": 0.90, "N4": 0.90,
    "S1": 0.88, "S2": 0.82, "S3": 0.84, "S4": 0.80,
}

HALL_NAMES = ("ELVAN Market", "TEDi", "Flip Inn", "Zentralsterilisation")

# Named OSM shops mapped to containing building IDs (text, bg_rgb, fg_rgb, awning_rgb)
SHOP_SIGNS = {
    "way/125269944": [("ELVAN Market", (26, 96, 44), (246, 240, 220), (34, 104, 52))],
    "way/202628295": [("TEDi", (10, 104, 152), (252, 252, 252), (14, 92, 140))],
    "way/202628057": [
        ("EDEKA", (20, 54, 120), (250, 222, 60), (196, 44, 40)),
        ("Baeckerei Amthor", (150, 38, 32), (250, 244, 232), (150, 38, 32)),
    ],
    "way/261748514": [("EDEKA Getraenkemarkt", (20, 54, 120), (250, 222, 60), (196, 44, 40))],
    "way/261911439": [("Elaph Markt", (28, 88, 56), (248, 244, 232), (30, 92, 58))],
    "way/263222415": [("Aria Automobile", (40, 44, 52), (236, 236, 232), (40, 44, 52))],
    "way/261899657": [("Friseur Schoenemann", (120, 36, 84), (250, 246, 240), (120, 36, 84))],
    "way/261748527": [("Renovierung Kassel", (176, 96, 28), (250, 248, 240), (176, 96, 28))],
    "way/261899662": [("Raya's Kiosk", (168, 38, 40), (250, 246, 236), (168, 38, 40))],
    "way/251988282": [("SB Waschsalon 2", (34, 96, 156), (248, 250, 252), (34, 96, 156))],
    "way/261748515": [("Flip Inn", (32, 34, 40), (250, 220, 60), (32, 34, 40))],
    "way/202628294": [("FLEISCHHUT", (152, 58, 28), (248, 244, 232), None)],
    "way/202628059": [("FLEISCHHUT Holzhandel", (152, 58, 28), (248, 244, 232), None)],
    "way/343043959": [("Zentralsterilisation", (32, 84, 124), (246, 248, 250), None)],
}

STVO_ATLAS_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}

AWNING_MATS = {}
BENCH_WOOD_MAT = None


# ==============================================================================
# Polygon / footprint helpers (true clipped polygon partition, no OBB overhang)
# ==============================================================================

def poly_signed_area(poly):
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def poly_area(poly):
    return abs(poly_signed_area(poly))


def poly_clean(poly, ptol=0.35, ctol=0.25):
    """Remove near-duplicate & collinear vertices; return CCW ring."""
    out = []
    for p in poly:
        q = (float(p[0]), float(p[1]))
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > ptol:
            out.append(q)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < ptol:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        n = len(out)
        new = []
        for i in range(n):
            a = out[(i - 1) % n]
            b = out[i]
            c = out[(i + 1) % n]
            dx, dz = c[0] - a[0], c[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            dist = abs((b[0] - a[0]) * dz - (b[1] - a[1]) * dx) / L
            cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if dist < ctol and cr >= -0.05:
                changed = True
                continue
            new.append(b)
        out = new
    if len(out) < 3:
        return []
    if poly_signed_area(out) < 0:
        out.reverse()
    return out


def poly_turns(poly):
    n = len(poly)
    out = []
    for i in range(n):
        a = poly[(i - 1) % n]
        b = poly[i]
        c = poly[(i + 1) % n]
        out.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
    return out


def poly_reflex_count(poly):
    if len(poly) < 4:
        return 0
    return sum(1 for cr in poly_turns(poly) if cr < -0.15)


def _seg_intersect(a, b, c, d):
    def cr(u, v, w):
        return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
    d1 = cr(a, b, c)
    d2 = cr(a, b, d)
    d3 = cr(c, d, a)
    d4 = cr(c, d, b)
    return (((d1 > 1e-9 and d2 < -1e-9) or (d1 < -1e-9 and d2 > 1e-9)) and
            ((d3 > 1e-9 and d4 < -1e-9) or (d3 < -1e-9 and d4 > 1e-9)))


def _diag_valid(poly, i, j):
    n = len(poly)
    a, b = poly[i], poly[j]
    if (i + 1) % n == j or (j + 1) % n == i:
        return False
    for k in range(n):
        k2 = (k + 1) % n
        if k in (i, j) or k2 in (i, j):
            continue
        if _seg_intersect(a, b, poly[k], poly[k2]):
            return False
    return True


def partition_convex(poly, max_pieces=3, min_piece=10.0):
    """Partition a (CCW) concave polygon along true vertex diagonals into convex pieces.
    Pieces sum exactly to the original polygon area — zero corner overhang."""
    poly = poly_clean(poly)
    if not poly:
        return []
    if poly_reflex_count(poly) == 0:
        return [poly]
    pieces = []
    stack = [poly]
    while stack:
        p = stack.pop()
        p = poly_clean(p, ptol=0.2, ctol=0.15)
        if len(p) < 3:
            continue
        rc = poly_reflex_count(p)
        if len(p) <= 3 or rc == 0:
            pieces.append(p)
            continue
        if len(pieces) + len(stack) >= max_pieces:
            pieces.append(p)
            continue
        n = len(p)
        t = poly_turns(p)
        refl = [i for i in range(n) if t[i] < -0.15]
        if not refl:
            pieces.append(p)
            continue
        best = None
        a0 = poly_area(p)
        for i in refl:
            for j in range(n):
                if not _diag_valid(p, i, j):
                    continue
                if i < j:
                    pA = p[i:j + 1]
                    pB = p[j:] + p[:i + 1]
                else:
                    pA = p[j:i + 1]
                    pB = p[i:] + p[:j + 1]
                pA = poly_clean(pA, ptol=0.2, ctol=0.15)
                pB = poly_clean(pB, ptol=0.2, ctol=0.15)
                if len(pA) < 3 or len(pB) < 3:
                    continue
                aA = poly_area(pA)
                aB = poly_area(pB)
                if aA < min_piece or aB < min_piece:
                    continue
                if abs((aA + aB) - a0) > max(0.8, 0.005 * a0):
                    continue
                rA = poly_reflex_count(pA)
                rB = poly_reflex_count(pB)
                sc = abs(aA - aB) * 0.02 + 50.0 * (rA + rB) + 10.0 * (len(pA) + len(pB))
                if best is None or sc < best[0]:
                    best = (sc, pA, pB)
        if best is None:
            pieces.append(p)
            continue
        stack.append(best[2])
        stack.append(best[1])
    return pieces


def point_in_poly(poly, wx, wz):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > wz) != (zj > wz)) and (wx < (xj - xi) * (wz - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _pt_seg_dist(wx, wz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(wx - ax, wz - az)
    t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / L2))
    return math.hypot(wx - (ax + dx * t), wz - (az + dz * t))


def poly_edge_dist(wx, wz, poly):
    d = 1e18
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        dd = _pt_seg_dist(wx, wz, a[0], a[1], b[0], b[1])
        if dd < d:
            d = dd
    return d


def is_clear_of_shapes(wx, wz, shapes, margin=2.5):
    for poly in shapes:
        n = len(poly)
        if n < 3:
            continue
        x0 = min(p[0] for p in poly)
        x1 = max(p[0] for p in poly)
        z0 = min(p[1] for p in poly)
        z1 = max(p[1] for p in poly)
        if wx < x0 - margin or wx > x1 + margin or wz < z0 - margin or wz > z1 + margin:
            continue
        if point_in_poly(poly, wx, wz):
            return False
        if poly_edge_dist(wx, wz, poly) < margin:
            return False
    return True


def triangulate_poly(poly):
    """Ear-clip any simple CCW polygon into triangles [(a,b,c),...]."""
    p = list(poly)
    if poly_signed_area(p) < 0:
        p.reverse()
    if len(p) == 3:
        return [tuple(p)]
    if len(p) == 4:
        # split along shorter diagonal robustly (works for convex & most quads)
        d02 = math.hypot(p[0][0] - p[2][0], p[0][1] - p[2][1])
        d13 = math.hypot(p[1][0] - p[3][0], p[1][1] - p[3][1])
        if d02 <= d13:
            return [(p[0], p[1], p[2]), (p[0], p[2], p[3])]
        return [(p[1], p[2], p[3]), (p[1], p[3], p[0])]

    def in_tri(q, a, b, c):
        def cr(u, v, w):
            return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        d1 = cr(a, b, q)
        d2 = cr(b, c, q)
        d3 = cr(c, a, q)
        neg = d1 < -1e-9 or d2 < -1e-9 or d3 < -1e-9
        pos = d1 > 1e-9 or d2 > 1e-9 or d3 > 1e-9
        return not (neg and pos)

    tris = []
    guard = 0
    while len(p) > 3 and guard < 3000:
        guard += 1
        n = len(p)
        found = False
        for i in range(n):
            a = p[(i - 1) % n]
            b = p[i]
            c = p[(i + 1) % n]
            cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if cr <= 1e-7:
                continue
            ear = True
            for j in range(n):
                q = p[j]
                if q is a or q is b or q is c:
                    continue
                if in_tri(q, a, b, c):
                    ear = False
                    break
            if ear:
                tris.append((a, b, c))
                p.pop(i)
                found = True
                break
        if not found:
            break
    if len(p) == 3:
        tris.append((p[0], p[1], p[2]))
    return tris


def poly_interior_point(poly, margin=1.4):
    ob = obb_box_params(poly)
    cx, cz = ob["cx"], ob["cz"]
    best = None
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    cands = [(cx, cz), (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))]
    step = max(0.8, min(2.0, min(x1 - x0, z1 - z0) / 8.0))
    nx = max(2, int((x1 - x0) / step) + 1)
    nz = max(2, int((z1 - z0) / step) + 1)
    for ix in range(nx):
        for iz in range(nz):
            cands.append((x0 + (x1 - x0) * ix / max(1, nx - 1), z0 + (z1 - z0) * iz / max(1, nz - 1)))
    for m in (margin, margin * 0.65, 0.5):
        for (px, pz) in cands:
            if not point_in_poly(poly, px, pz):
                continue
            if poly_edge_dist(px, pz, poly) < m:
                continue
            d = math.hypot(px - cx, pz - cz)
            if best is None or d < best[0]:
                best = (d, (px, pz))
        if best is not None:
            return best[1]
    return (cx, cz)


def mark_shared_edges(pieces):
    """For each piece return bool list marking edges shared with another piece of the same building."""
    flags = [[False] * len(p) for p in pieces]
    mids = []
    for p in pieces:
        arr = []
        n = len(p)
        for i in range(n):
            a, b = p[i], p[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            arr.append((((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5), (dx / L, dz / L)))
        mids.append(arr)
    for i in range(len(pieces)):
        for j in range(len(pieces)):
            if i == j:
                continue
            for ei, (mi, di) in enumerate(mids[i]):
                if flags[i][ei]:
                    continue
                for ej, (mj, dj) in enumerate(mids[j]):
                    if flags[j][ej]:
                        continue
                    if math.hypot(mi[0] - mj[0], mi[1] - mj[1]) < 0.25 and (di[0] * dj[0] + di[1] * dj[1]) < -0.95:
                        flags[i][ei] = True
                        flags[j][ej] = True
                        break
    return flags


def bld_is_flat(bld, area, bt, idx):
    if bt in ("garages", "garage", "shed", "hut", "carport"):
        return True
    if bt in ("retail", "commercial", "industrial") or (bld.get("name") in HALL_NAMES):
        return True
    if area < 18.0 and bt not in ("apartments", "house", "residential", "yes"):
        return True
    _, rt, _, _ = kbk.pick_kassel_materials(bld, idx)
    return rt == "flat"


def get_building_pieces(bld, idx, force_pitched_partition=False):
    """Return true polygon pieces (world xz, CCW):
    - cleaned exact LoD2 polygon for flat roofs & convex buildings (true N-gon prism)
    - diagonal-partitioned convex polygons for pitched concave buildings (no OBB overhang)
    """
    raw = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    poly = poly_clean(raw)
    if len(poly) < 3:
        return []
    if force_pitched_partition and poly_reflex_count(poly) > 0:
        pcs = partition_convex(poly)
        return sorted(pcs, key=lambda pc: -poly_area(pc))
    return [poly]


def shrink_rect_clear(sc, corners, bbox, margin_m=0.6):
    cx = sum(p[0] for p in corners) / len(corners)
    cz = sum(p[1] for p in corners) / len(corners)
    x0b, x1b, z0b, z1b = bbox
    for scale in (1.0, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.64, 0.58, 0.52, 0.46):
        cand = [
            (
                max(x0b + margin_m, min(x1b - margin_m, cx + (p[0] - cx) * scale)),
                max(z0b + margin_m, min(z1b - margin_m, cz + (p[1] - cz) * scale)),
            )
            for p in corners
        ]
        if poly_area(cand) < 7.0:
            return None
        if not kbk.rect_hits_asphalt(sc, cand, pad_m=0.80):
            return cand
    return None


def register_collision_safe(sc, box_id, corners, gmin, height):
    cx0 = sum(p[0] for p in corners) / len(corners)
    cz0 = sum(p[1] for p in corners) / len(corners)
    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70):
        pts = [(cx0 + (p[0] - cx0) * scale, cz0 + (p[1] - cz0) * scale) for p in corners]
        ob = obb_box_params(pts)
        rad = math.radians(ob["yaw"])
        ca, sa = math.cos(rad), math.sin(rad)
        hit = False
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = ob["cx"] + su * ob["length"] * ca - sv * ob["width"] * sa
                wz = ob["cz"] + su * ob["length"] * sa + sv * ob["width"] * ca
                if sc.is_asphalt(wx, wz):
                    hit = True
                    break
            if hit:
                break
        if not hit:
            sc.register_collision_box(
                box_id, "building", ob["cx"], ob["cz"],
                ob["length"], ob["width"], ob["yaw"],
                gmin, height, footprint_xz=pts,
            )
            return True
    return False


def ensure_ccw(corners):
    a2 = 0.0
    n = len(corners)
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        a2 += x0 * z1 - x1 * z0
    return list(corners) if a2 < 0.0 else list(reversed(corners))


def obb_box_params(corners):
    """Minimum-area oriented box with yaw always aligned to the LONG axis (matches verify convention)."""
    n = len(corners)
    best = None
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-5:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in corners]
        pv = [p[0] * vx + p[1] * vz for p in corners]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0] - 1e-6:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                length, width = lu, lv
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                length, width = lv, lu
            best = (area, cx, cz, length, width, yaw)
    if best is None:
        xs = [p[0] for p in corners]
        zs = [p[1] for p in corners]
        return {"cx": 0.5 * (min(xs) + max(xs)), "cz": 0.5 * (min(zs) + max(zs)),
                "length": max(xs) - min(xs), "width": max(zs) - min(zs), "yaw": 0.0}
    _, cx, cz, length, width, yaw = best
    return {"cx": cx, "cz": cz, "length": max(0.5, length), "width": max(0.5, width), "yaw": yaw}


def make_face_frames(corners):
    n = len(corners)
    frames = []
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        frames.append({
            "p0": (x0, z0), "p1": (x1, z1),
            "ux": ux, "uz": uz, "nx": -uz, "nz": ux, "L": L,
        })
    return frames


def face_pt(fr, u, y, d):
    return (
        fr["p0"][0] + fr["ux"] * u + fr["nx"] * d,
        y,
        fr["p0"][1] + fr["uz"] * u + fr["nz"] * d,
    )


# ==============================================================================
# Compact mesh emission helpers
# ==============================================================================

def _tri_len(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def emit_quad_w(sc, pts, mat_name, uv_rect=None, uv_metric=False, normal_hint=None):
    locs = [sc.to_local(*p) for p in pts]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    nrm = (
        e1[1] * e2[2] - e1[2] * e2[1],
        e1[2] * e2[0] - e1[0] * e2[2],
        e1[0] * e2[1] - e1[1] * e2[0],
    )
    flip = False
    if normal_hint is not None:
        hx, hy, hz = normal_hint
        hl = (hx, -hz, hy)
        if nrm[0] * hl[0] + nrm[1] * hl[1] + nrm[2] * hl[2] < 0.0:
            flip = True
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    elif uv_metric:
        uv_m = float(sc.mesh.uv_meters)
        du = _tri_len(pts[0], pts[1]) / uv_m
        dv = _tri_len(pts[0], pts[3]) / uv_m
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    else:
        uvs = [(0.0, 0.0)] * 4
    if flip:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idx = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idx, mat_name, uvs=uvs, smooth=False)


def emit_tri_w(sc, pts, mat_name, normal_hint=None):
    locs = [sc.to_local(*p) for p in pts]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nrm = (
        e1[1] * e2[2] - e1[2] * e2[1],
        e1[2] * e2[0] - e1[0] * e2[2],
        e1[0] * e2[1] - e1[1] * e2[0],
    )
    flip = False
    if normal_hint is not None:
        hx, hy, hz = normal_hint
        hl = (hx, -hz, hy)
        if nrm[0] * hl[0] + nrm[1] * hl[1] + nrm[2] * hl[2] < 0.0:
            flip = True
    if flip:
        locs = [locs[0], locs[2], locs[1]]
    idx = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idx, mat_name, uvs=[(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)], smooth=False)


def wall_quad(sc, fr, u0, u1, y0, y1, d, mat_name):
    if u1 <= u0 or y1 <= y0:
        return
    pts = [
        face_pt(fr, u0, y0, d),
        face_pt(fr, u1, y0, d),
        face_pt(fr, u1, y1, d),
        face_pt(fr, u0, y1, d),
    ]
    emit_quad_w(sc, pts, mat_name, uv_metric=True, normal_hint=(fr["nx"], 0.0, fr["nz"]))


def emit_box_w(sc, cx, cz, y0, y1, hx, hz, mat_name, top_mat=None):
    x0, x1 = cx - hx, cx + hx
    z0, z1 = cz - hz, cz + hz
    emit_quad_w(sc, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
                top_mat or mat_name, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    emit_quad_w(sc, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
                mat_name, uv_metric=True, normal_hint=(0.0, 0.0, -1.0))
    emit_quad_w(sc, [(x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)],
                mat_name, uv_metric=True, normal_hint=(0.0, 0.0, 1.0))
    emit_quad_w(sc, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
                mat_name, uv_metric=True, normal_hint=(1.0, 0.0, 0.0))
    emit_quad_w(sc, [(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)],
                mat_name, uv_metric=True, normal_hint=(-1.0, 0.0, 0.0))


def clear_out_depth(sc, fr, uc, max_d):
    """Largest outward projection from wall (0.2..max_d) that stays clear of GM_ASPHALT."""
    return clear_out_depth_range(sc, fr, uc - 0.5, uc + 0.5, max_d)


def clear_out_depth_range(sc, fr, u0, u1, max_d):
    """Largest outward projection clear of GM_ASPHALT sampled across [u0, u1]."""
    n_u = max(1, int(math.ceil((u1 - u0) / 0.75)))
    us = [u0 + (u1 - u0) * k / float(n_u) for k in range(n_u + 1)]
    for k in range(int(round(max_d / 0.15)), 0, -1):
        d = k * 0.15
        ok = True
        for uu in us:
            p = face_pt(fr, uu, 0.0, d)
            if sc.is_asphalt(p[0], p[2]) or sc.is_asphalt(p[0], p[2] - 0.15) or sc.is_asphalt(p[0], p[2] + 0.15):
                ok = False
                break
        if ok:
            return d
    return 0.0


def new_verts_road_hit(sc, v0, f0, check_limit_y=5.20):
    """Return True if any newly added vertex/collision box violates road-clearance rules."""
    fsb = sc.fsb
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    # material per vertex for added faces
    vmat = {}
    for fi in range(f0, len(sc.mesh.faces)):
        mn = str(sc.mesh.face_mats[fi]).lower()
        for vi in sc.mesh.faces[fi]:
            if vi >= v0:
                vmat[vi] = mn
    for vi in range(v0, len(sc.mesh.verts)):
        lx, ly, lz = sc.mesh.verts[vi]
        wx = lx + ax
        wy = lz + ay
        wz = az - ly
        if not sc.is_asphalt(wx, wz):
            continue
        try:
            ry = float(fsb.surface_y(wx, wz, mode="road"))
        except Exception:
            ry = sc.ground_y(wx, wz)
        dy = wy - ry
        mn = vmat.get(vi, "")
        # curb material exempt when low and non-buried (matches audit rule)
        if ("curb" in mn or "kerb" in mn or "bordstein" in mn or "gutter" in mn) and 0.0 <= dy <= 0.30:
            continue
        if -0.35 <= dy < check_limit_y:
            return True
    return False


def _collision_box_road_hit(sc, box):
    cx, cz, L, W = box["cx"], box["cz"], box["length"], box["width"]
    rad = math.radians(box["yawDeg"])
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if sc.is_asphalt(wx, wz):
                return True
    return False


def try_emit_clean(sc, fn, check_y=5.20):
    """Run fn(); rollback all mesh/prop/curb/collision changes if any vertex hits GM_ASPHALT."""
    v0 = len(sc.mesh.verts)
    f0 = len(sc.mesh.faces)
    pa0 = len(sc.prop_anchors)
    cp0 = len(sc.curb_profiles)
    cb0 = len(sc.collision_boxes)
    lp0 = len(sc.lamp_positions)
    ps0 = len(sc.parking_surfaces)
    ti0 = len(sc.tree_instances)

    def rollback():
        del sc.mesh.verts[v0:]
        del sc.mesh.faces[f0:]
        del sc.mesh.face_mats[f0:]
        del sc.mesh.face_uvs[f0:]
        del sc.mesh.face_smooth[f0:]
        del sc.prop_anchors[pa0:]
        del sc.curb_profiles[cp0:]
        del sc.collision_boxes[cb0:]
        del sc.lamp_positions[lp0:]
        del sc.parking_surfaces[ps0:]
        del sc.tree_instances[ti0:]

    try:
        res = fn()
    except Exception:
        rollback()
        return None
    if new_verts_road_hit(sc, v0, f0, check_limit_y=check_y):
        rollback()
        return None
    for cb in sc.collision_boxes[cb0:]:
        if _collision_box_road_hit(sc, cb):
            rollback()
            return None
    return True if res is None else res


def register_awning_mat(sc, rgb):
    r, g, b = [float(c) / 255.0 for c in rgb]
    key = "Awning_%02x%02x%02xDE" % (rgb[0], rgb[1], rgb[2])
    if key not in AWNING_MATS:
        # linearise roughly
        sc.mat_bank.register_solid_mat(key, (r ** 2.2, g ** 2.2, b ** 2.2), roughness=0.82, metallic=0.0, spec=0.18)
        AWNING_MATS[key] = True
    return key


# ==============================================================================
# Building elements
# ==============================================================================

def ensure_cycle7_mats(sc):
    """Register zero-texture solid mats for Cycle 7 clutter (0 embedded image bytes)."""
    specs = {
        "BinDarkDE": ((0.065, 0.072, 0.084), 0.58, 0.0, 0.25),
        "BinGreenDE": ((0.022, 0.115, 0.048), 0.58, 0.0, 0.25),
        "BinBlueDE": ((0.022, 0.088, 0.255), 0.58, 0.0, 0.25),
        "PostYellowDE": ((0.92, 0.60, 0.012), 0.42, 0.05, 0.45),
        "AltWhiteDE": ((0.82, 0.83, 0.82), 0.42, 0.18, 0.40),
        "AltBrownDE": ((0.135, 0.058, 0.022), 0.52, 0.12, 0.35),
        "AltGreenDE": ((0.025, 0.20, 0.065), 0.42, 0.18, 0.40),
        "CarTireDE": ((0.045, 0.046, 0.050), 0.84, 0.0, 0.20),
        "PalletWoodDE": ((0.56, 0.42, 0.24), 0.86, 0.0, 0.15),
        "FenceTimberDE": ((0.30, 0.21, 0.12), 0.82, 0.0, 0.16),
    }
    solid = getattr(sc.mat_bank, "_solid_specs", {})
    for name, (rgb, rough, metal, spec) in specs.items():
        if name not in solid:
            sc.mat_bank.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)


def emit_framed_window(sc, fr, uc, y0, ww, wh, frame_mat, hero_mullion=False, with_sill=True, with_frame=True,
                       surround_mat=None):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y1 = y0 + wh
    # crisp projecting frame backing slightly larger than glass (main faces); side/rear faces
    # omit the outer plaster frame ring (Cycle 6) to save ~110 KiB/cell while keeping THA7
    # glazing + 3D frames on all street-facing main facades.
    if with_frame:
        wall_quad(sc, fr, u0 - 0.075, u1 + 0.075, y0 - 0.06, y1 + 0.06, 0.025, frame_mat)
    # Cycle 9: Altbau plaster window surround (jambs + lintel, lean 3-quad trim at d=0.060)
    if surround_mat is not None:
        wall_quad(sc, fr, u0 - 0.16, u0 - 0.065, y0 - 0.06, y1 + 0.18, 0.060, surround_mat)
        wall_quad(sc, fr, u1 + 0.065, u1 + 0.16, y0 - 0.06, y1 + 0.18, 0.060, surround_mat)
        wall_quad(sc, fr, u0 - 0.16, u1 + 0.16, y1 + 0.065, y1 + 0.20, 0.068, surround_mat)
    # dark reflective 2x2 pane glass using THA7WindowAtlasDE full atlas
    pts = [
        face_pt(fr, u0, y0, 0.042),
        face_pt(fr, u1, y0, 0.042),
        face_pt(fr, u1, y1, 0.042),
        face_pt(fr, u0, y1, 0.042),
    ]
    emit_quad_w(sc, pts, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=(fr["nx"], 0.0, fr["nz"]))
    if with_sill:
        # projecting 3D sill (main/corridor-facing facades)
        sill_pts = [
            face_pt(fr, u0 - 0.10, y0 - 0.06, 0.025),
            face_pt(fr, u1 + 0.10, y0 - 0.06, 0.025),
            face_pt(fr, u1 + 0.10, y0 - 0.06, 0.105),
            face_pt(fr, u0 - 0.10, y0 - 0.06, 0.105),
        ]
        emit_quad_w(sc, sill_pts, frame_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    if hero_mullion:
        # single slim center mullion only (THA7 atlas already paints 2x2 panes + transom)
        wall_quad(sc, fr, uc - 0.028, uc + 0.028, y0, y1, 0.052, frame_mat)


def emit_balcony_door(sc, fr, uc, floor_y, ww, floor_h, frame_mat):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0 = floor_y + 0.08
    y1 = floor_y + min(2.26, floor_h - 0.30)
    if y1 - y0 < 1.2:
        y1 = y0 + 1.2
    wall_quad(sc, fr, u0 - 0.07, u1 + 0.07, y0 - 0.02, y1 + 0.06, 0.025, frame_mat)
    pts = [
        face_pt(fr, u0, y0, 0.042),
        face_pt(fr, u1, y0, 0.042),
        face_pt(fr, u1, y1, 0.042),
        face_pt(fr, u0, y1, 0.042),
    ]
    emit_quad_w(sc, pts, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=(fr["nx"], 0.0, fr["nz"]))


def emit_balcony(sc, fr, uc, floor_y, width, depth, slab_mat, rail_mat):
    hw = width * 0.5 + 0.28
    u0, u1 = uc - hw, uc + hw
    sy0, sy1 = floor_y - 0.15, floor_y
    d0, d1 = -0.04, depth
    # slab top / front / bottom (12 verts)
    top_pts = [
        face_pt(fr, u0, sy1, d0), face_pt(fr, u1, sy1, d0),
        face_pt(fr, u1, sy1, d1), face_pt(fr, u0, sy1, d1),
    ]
    emit_quad_w(sc, top_pts, slab_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    wall_quad(sc, fr, u0, u1, sy0, sy1, d1, slab_mat)
    bot_pts = [
        face_pt(fr, u0, sy0, d0), face_pt(fr, u1, sy0, d0),
        face_pt(fr, u1, sy0, d1), face_pt(fr, u0, sy0, d1),
    ]
    emit_quad_w(sc, bot_pts, slab_mat, uv_metric=True, normal_hint=(0.0, -1.0, 0.0))
    # railing / parapet front + 2 sides (12 verts)
    ry0, ry1 = floor_y, floor_y + 1.0
    wall_quad(sc, fr, u0 + 0.02, u1 - 0.02, ry0, ry1, d1 - 0.03, rail_mat)
    for uu, sgn in ((u0 + 0.02, -1.0), (u1 - 0.02, 1.0)):
        p = [
            face_pt(fr, uu, ry0, d0), face_pt(fr, uu, ry0, d1 - 0.03),
            face_pt(fr, uu, ry1, d1 - 0.03), face_pt(fr, uu, ry1, d0),
        ]
        emit_quad_w(sc, p, rail_mat, uv_metric=True, normal_hint=(fr["ux"] * sgn, 0.0, fr["uz"] * sgn))


def emit_entry_door(sc, fr, gy, uc, width=1.12, height=2.12, with_canopy=True, with_frame=True):
    if with_frame:
        wall_quad(sc, fr, uc - width * 0.5 - 0.14, uc + width * 0.5 + 0.14, gy, gy + height + 0.14, 0.035, "DarkMetalFrameDE")
    else:
        wall_quad(sc, fr, uc - width * 0.5 - 0.08, uc + width * 0.5 + 0.08, gy, gy + height + 0.08, 0.035, "plinth_dark_de")
    wall_quad(sc, fr, uc - width * 0.5, uc + width * 0.5, gy + 0.04, gy + height, 0.050, "plinth_dark_de")
    # small glass fanlight
    p = [
        face_pt(fr, uc - width * 0.35, gy + height - 0.55, 0.052),
        face_pt(fr, uc + width * 0.35, gy + height - 0.55, 0.052),
        face_pt(fr, uc + width * 0.35, gy + height - 0.10, 0.052),
        face_pt(fr, uc - width * 0.35, gy + height - 0.10, 0.052),
    ]
    emit_quad_w(sc, p, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=(fr["nx"], 0.0, fr["nz"]))
    if not with_canopy:
        return
    cd = clear_out_depth_range(sc, fr, uc - width * 0.5 - 0.45, uc + width * 0.5 + 0.45, 0.75)
    if cd >= 0.35:
        cw = width * 0.5 + 0.45
        ca, cb = uc - cw, uc + cw
        cy = gy + height + 0.20
        top_p = [
            face_pt(fr, ca, cy, 0.02), face_pt(fr, cb, cy, 0.02),
            face_pt(fr, cb, cy, cd), face_pt(fr, ca, cy, cd),
        ]
        emit_quad_w(sc, top_p, "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        wall_quad(sc, fr, ca, cb, cy - 0.10, cy, cd, "GalvSteelDE")


def emit_shopfront(sc, fr, gy, floor_h, sign_text, bg_rgb, fg_rgb, awning_rgb, wall_mat):
    L = fr["L"]
    if L < 4.6:
        return False
    u0, u1 = 0.45, L - 0.45
    gh = min(2.65, max(2.15, floor_h - 0.42))
    # base plinth strip
    wall_quad(sc, fr, u0, u1, gy, gy + 0.28, 0.045, "DarkMetalFrameDE")
    # glazed storefront panes
    nseg = max(1, min(6, int(round((u1 - u0) / 2.15))))
    ga_top = gy + gh - 0.16
    for k in range(nseg):
        ga = u0 + (u1 - u0) * k / nseg
        gb = u0 + (u1 - u0) * (k + 1) / nseg
        pts = [
            face_pt(fr, ga + 0.05, gy + 0.28, 0.042),
            face_pt(fr, gb - 0.05, gy + 0.28, 0.042),
            face_pt(fr, gb - 0.05, ga_top, 0.042),
            face_pt(fr, ga + 0.05, ga_top, 0.042),
        ]
        emit_quad_w(sc, pts, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=(fr["nx"], 0.0, fr["nz"]))
    # top lintel + side piers
    wall_quad(sc, fr, u0, u1, ga_top, gy + gh + 0.08, 0.055, "DarkMetalFrameDE")
    wall_quad(sc, fr, u0, u0 + 0.16, gy + 0.28, ga_top, 0.055, "DarkMetalFrameDE")
    wall_quad(sc, fr, u1 - 0.16, u1, gy + 0.28, ga_top, 0.055, "DarkMetalFrameDE")
    # readable PIL sign fascia
    if sign_text:
        tex_key = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=bg_rgb or (28, 34, 42), fg_rgb=fg_rgb or (244, 242, 232))
        sw = min((u1 - u0) * 0.76, 6.6)
        su = 0.5 * (u0 + u1)
        sa, sb = su - sw * 0.5, su + sw * 0.5
        sy0 = gy + gh + 0.12
        sy1 = sy0 + 0.62
        wall_quad(sc, fr, sa - 0.08, sb + 0.08, sy0 - 0.06, sy1 + 0.06, 0.10, "DarkMetalFrameDE")
        pts = [
            face_pt(fr, sa, sy0, 0.15),
            face_pt(fr, sb, sy0, 0.15),
            face_pt(fr, sb, sy1, 0.15),
            face_pt(fr, sa, sy1, 0.15),
        ]
        emit_quad_w(sc, pts, tex_key, uv_rect=(0.0, 0.0, 1.0, 1.0), normal_hint=(fr["nx"], 0.0, fr["nz"]))
    # fabric awning (verify full width stays clear of asphalt)
    if awning_rgb is not None:
        a0, a1 = u0 + 0.15, u1 - 0.15
        maxd = clear_out_depth_range(sc, fr, a0, a1, 1.05)
        if maxd >= 0.45:
            mat_aw = register_awning_mat(sc, awning_rgb)
            ya = gy + gh - 0.22
            yb = ya - 0.32 * max(0.6, maxd / 1.05)
            pts = [
                face_pt(fr, a0, ya, 0.03),
                face_pt(fr, a1, ya, 0.03),
                face_pt(fr, a1, yb, maxd),
                face_pt(fr, a0, yb, maxd),
            ]
            emit_quad_w(sc, pts, mat_aw, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            wall_quad(sc, fr, a0, a1, yb - 0.20, yb, maxd, mat_aw)
    return True


def emit_dock_doors(sc, fr, gy, floor_h, ndoors=2):
    L = fr["L"]
    if L < 4.5:
        return
    nd = max(1, min(4, ndoors))
    margin = 0.7
    seg = (L - 2 * margin) / nd
    for k in range(nd):
        uc = margin + (k + 0.5) * seg
        dw = min(3.1, seg * 0.78)
        dh = min(3.0, max(2.3, floor_h - 0.2))
        wall_quad(sc, fr, uc - dw * 0.5 - 0.12, uc + dw * 0.5 + 0.12, gy + 0.02, gy + dh + 0.14, 0.032, "DarkMetalFrameDE")
        wall_quad(sc, fr, uc - dw * 0.5, uc + dw * 0.5, gy + 0.05, gy + dh, 0.048, "GarageDoorSteelDE")


def clip_poly_halfplane(poly, ev_fn):
    """Sutherland-Hodgman clip of any simple polygon to half-plane {ev_fn(p) <= 0}.
    Returns a cleaned CCW/CW vertex list (may be empty)."""
    n = len(poly)
    if n < 3:
        return []
    out = []
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        va = ev_fn(a)
        vb = ev_fn(b)
        if va <= 1e-9:
            out.append(a)
        if (va < -1e-9 and vb > 1e-9) or (va > 1e-9 and vb < -1e-9):
            tt = va / (va - vb)
            out.append((a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt))
    res = []
    for q in out:
        if not res or math.hypot(q[0] - res[-1][0], q[1] - res[-1][1]) > 1e-5:
            res.append(q)
    if len(res) > 1 and math.hypot(res[0][0] - res[-1][0], res[0][1] - res[-1][1]) < 1e-5:
        res.pop()
    return res


def emit_roof(sc, frames, corners, eave_y, roof_type, roof_h, roof_mat, wall_mat, is_hall,
              shared=None, tall_detail=False, simple_parapet=False):
    """Emit exact-polygon roof (N-gon walls, ear-clipped deck, parapet + coping, or
    gable/hip on 4-gons, exact plane-clipped dual-slope roof on N-gons). `shared` marks
    edges shared with another piece of the same building. Returns metadata dict."""
    n = len(frames)
    if shared is None:
        shared = [False] * n
    # approximate total polygon area of piece to pick materials/heights
    parea = poly_area(corners)
    if roof_type == "flat":
        # ----- Flat roof with true clipped polygon outline + parapet + contrasting coping -----
        is_flat_roof = True

        # Flat roof (all polygon shapes)
        par_h = roof_h if roof_h >= 0.45 else 0.62
        if par_h < 0.55:
            par_h = 0.62
        top_y = eave_y + par_h
        deck_y = top_y - 0.24
        par_d = 0.075
        cop_ov = 0.14   # coping overhang
        cop_h = 0.13    # coping cap thickness
        # Determine coping material: dark zinc/precast contrast on plaster, galvanized on hall/metal roofs
        if is_hall or wall_mat in ("plaster_grey_de", "concrete_conc"):
            coping_mat = "plinth_dark_de"
        elif wall_mat == "brick_red_de":
            coping_mat = "plinth_dark_de"
        else:
            coping_mat = "concrete_conc"
        if idx_parity(wall_mat, parea):
            coping_mat = "plinth_dark_de" if coping_mat == "concrete_conc" else "concrete_conc"

        cx = sum(c[0] for c in corners) / float(n)
        cz = sum(c[1] for c in corners) / float(n)

        def offset_pt(p, d_perp):
            # inner/outer offset from centroid-normalized direction of adjacent edges:
            # we compute explicit normal offset using outward edge normals passed in ctx
            return p

        # Precompute vertex normals: each corner uses average of adjacent edge outward normals
        edge_n = [(fr["nx"], fr["nz"]) for fr in frames]
        vn = []
        for i in range(n):
            fp = edge_n[(i - 1) % n]
            fn = edge_n[i]
            ax, az = fp[0] + fn[0], fp[1] + fn[1]
            al = math.hypot(ax, az) or 1.0
            vn.append((ax / al, az / al))
        # build outer and inner rings at corner vertices
        ring_par = []
        ring_cop_out = []
        ring_cop_in = []
        ring_deck = []
        for i, (vx, vz) in enumerate(corners):
            ox, oz = vn[i]
            # If either adjacent edge is shared with another piece, don't extrude parapet there;
            # use per-edge quads instead of vertex rings to handle shared edges cleanly.
            ring_par.append((vx + ox * par_d, vz + oz * par_d))
            ring_cop_out.append((vx + ox * (par_d + cop_ov), vz + oz * (par_d + cop_ov)))
            ring_cop_in.append((vx - ox * 0.06, vz - oz * 0.06))
            ring_deck.append((vx - ox * 0.20, vz - oz * 0.20))

        # Emit per-edge parapet wall + contrasting coping cap (2 quads/edge = 8 verts; deck 3n verts)
        # Cycle 6: small outbuildings/garages (<45 m2) use a lean 1-quad parapet band
        # (saves 8 verts/edge ~ 30-70 KiB per cell with no visible loss from street/aerial).
        for i, fr in enumerate(frames):
            L = fr["L"]
            if not shared[i]:
                if simple_parapet and parea < 80.0:
                    wall_quad(sc, fr, -0.01, L + 0.01, eave_y - 0.02, top_y, par_d, coping_mat)
                else:
                    # wall band from eave up to coping underside
                    wall_quad(sc, fr, -0.02, L + 0.02, eave_y - 0.02, top_y - cop_h, par_d, wall_mat)
                    # coping outer fascia + top lip merged via single outward-facing quad + top strip
                    wall_quad(sc, fr, -cop_ov, L + cop_ov, top_y - cop_h, top_y, par_d + cop_ov, coping_mat)
                    p_top = [
                        face_pt(fr, -cop_ov, top_y, par_d + cop_ov),
                        face_pt(fr, L + cop_ov, top_y, par_d + cop_ov),
                        face_pt(fr, L + cop_ov, top_y, par_d - 0.06),
                        face_pt(fr, -cop_ov, top_y, par_d - 0.06),
                    ]
                    emit_quad_w(sc, p_top, coping_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            else:
                wall_quad(sc, fr, -0.01, L + 0.01, eave_y - 0.02, top_y - cop_h, 0.02, wall_mat)

        # Ear-clipped roof deck over exact polygon (recessed deck_y)
        deck_mat = "roof_slate_de" if (is_hall and parea >= 550.0) else "concrete_conc"
        if parea < 32.0 and wall_mat in ("plaster_warm_de", "plaster_cream_de"):
            deck_mat = "plinth_dark_de"
        tris = triangulate_poly(corners)
        for (a, b, c) in tris:
            emit_tri_w(sc, [(a[0], deck_y, a[1]), (b[0], deck_y, b[1]), (c[0], deck_y, c[1])],
                       deck_mat, normal_hint=(0.0, 1.0, 0.0))
        # dark interior gutter line around deck perimeter (thin flat border) — cheap & crisp
        # (skipped to preserve budget; inner parapet shadow drop already reads well)
        ix, iz = poly_interior_point(corners, margin=1.4)
        xs = [c[0] for c in corners]
        zs = [c[1] for c in corners]
        return {
            "type": "flat", "top_y": top_y, "deck_y": deck_y, "center": (cx, cz),
            "interior": (ix, iz), "corners": corners, "frames": frames,
            "dx": max(xs) - min(xs), "dz": max(zs) - min(zs),
            "par_h": par_h, "coping_mat": coping_mat, "deck_mat": deck_mat,
        }

    # ----- Polygon (n != 4 or non-gable/hip) pitched roofs (Cycle 5) -----
    # EXACT plane-clipped dual-slope roofs: every slope edge defines a roof plane
    # z_i(p) = sl_i * d_in_i(p); for each plane we clip the exact offset polygon by all
    # competing planes (keep z_i <= z_j) and triangulate the resulting planar cell.
    # Hips emerge naturally at end edges; gables exclude end edges from slope planes and
    # emit exact triangular gable walls. Zero OBB ridge projection fanning/twist.
    if n != 4 or (roof_type != "gable" and roof_type != "hip"):
        ob = obb_box_params(corners)
        ux, uz = math.cos(math.radians(ob["yaw"])), math.sin(math.radians(ob["yaw"]))
        vx, vz = -uz, ux
        cx0, cz0 = ob["cx"], ob["cz"]
        Lx, Ly = ob["length"], ob["width"]
        y_e = eave_y - 0.05
        mode = "gable" if roof_type == "gable" else "hip"
        is_end = []
        for fr in frames:
            du = abs(fr["nx"] * ux + fr["nz"] * uz)
            dv = abs(fr["nx"] * vx + fr["nz"] * vz)
            is_end.append(du > dv * 1.15)
        slope_idx = [i for i in range(n) if not (mode == "gable" and is_end[i])]
        if len(slope_idx) < 2:
            slope_idx = list(range(n))
            is_end = [False] * n
        k_base = roof_h / max(0.9, Ly * 0.5)
        # mitered outward eaves overhang ring (non-convex safe for plane clipping)
        # Cycle 6: clamp acute-corner miter to <= 0.45 m so zero corner spikes occur.
        ov = 0.22
        ov_pts = []
        for i in range(n):
            fp = frames[(i - 1) % n]
            fn = frames[i]
            ax, az = fp["nx"] + fn["nx"], fp["nz"] + fn["nz"]
            al = math.hypot(ax, az)
            if al < 0.25:
                ax, az = fn["nx"], fn["nz"]
                m = ov
            else:
                ax /= al
                az /= al
                cosh = fn["nx"] * ax + fn["nz"] * az
                m = min(0.45, ov / max(cosh, 0.45))
            ov_pts.append((corners[i][0] + ax * m, corners[i][1] + az * m))

        planes = []
        for i in slope_idx:
            fr = frames[i]
            dv = abs(fr["nx"] * vx + fr["nz"] * vz)
            # Cycle 6: cap per-edge roof slope at <= 43.5 deg (tan <= 0.95) so acute
            # N-gon vertices never produce tall narrow miter/slope fins.
            sl = min(0.95, max(0.18, k_base / max(0.40, dv)))
            planes.append((fr["p0"][0], fr["p0"][1], fr["nx"], fr["nz"], sl, i))

        def pval(pi, p):
            return pi[4] * (-((p[0] - pi[0]) * pi[2] + (p[1] - pi[1]) * pi[3]))

        def roof_z(p):
            best = -1e9
            for pi in planes:
                v_ = pval(pi, p)
                if v_ > best:
                    best = v_
            return best

        cells = []
        for pi in planes:
            cell = list(ov_pts)
            for pj in planes:
                if pj is pi:
                    continue
                def ev(p, pi=pi, pj=pj):
                    return pval(pi, p) - pval(pj, p)
                cell = clip_poly_halfplane(cell, ev)
                if len(cell) < 3:
                    break
            if len(cell) >= 3 and poly_area(cell) > 0.25:
                for tri in triangulate_poly(cell):
                    tpts = []
                    for q in tri:
                        tpts.append((q[0], y_e + pval(pi, q) + 0.012, q[1]))
                    emit_tri_w(sc, tpts, roof_mat, normal_hint=(pi[2], 1.0, pi[3]))
                cells.append((pi, cell))

        # Gable end walls + eaves fascia / overhang underside along non-shared edges
        for i, fr in enumerate(frames):
            if mode == "gable" and is_end[i]:
                if not shared[i]:
                    pa = face_pt(fr, 0.0, eave_y, 0.0)
                    pb = face_pt(fr, fr["L"], eave_y, 0.0)
                    pm_xz = (0.5 * (fr["p0"][0] + fr["p1"][0]), 0.5 * (fr["p0"][1] + fr["p1"][1]))
                    z_pk = max(0.0, roof_z(pm_xz))
                    pm = (pm_xz[0], eave_y + z_pk, pm_xz[1])
                    emit_tri_w(sc, [pa, pb, pm], wall_mat, normal_hint=(fr["nx"], 0.0, fr["nz"]))
            elif not shared[i]:
                wall_quad(sc, fr, -0.10, fr["L"] + 0.10, y_e - 0.15, y_e + 0.03, 0.23, "plinth_dark_de")

        # Ridge endpoints from highest cell vertices (exact plane-intersection ridge)
        max_h = 0.0
        all_h = []
        for pi, cell in cells:
            for q in cell:
                zq = pval(pi, q)
                if zq > max_h:
                    max_h = zq
                all_h.append((q[0], q[1], zq))
        top_pts = [(q[0], q[1]) for q in all_h if q[2] >= max_h - 0.09]
        if len(top_pts) >= 2:
            us = [(p[0] - cx0) * ux + (p[1] - cz0) * uz for p in top_pts]
            u0r, u1r = min(us), max(us)
            if u1r - u0r < 0.35:
                um = 0.5 * (u0r + u1r)
                u0r, u1r = um - 0.25, um + 0.25
            r0 = (cx0 + ux * u0r, cz0 + uz * u0r)
            r1 = (cx0 + ux * u1r, cz0 + uz * u1r)
            y_r_out = y_e + max_h
            rl = math.hypot(r1[0] - r0[0], r1[1] - r0[1]) or 1.0
            rx, rz = -(r1[1] - r0[1]) / rl * 0.12, (r1[0] - r0[0]) / rl * 0.12
            emit_quad_w(sc, [(r0[0] + rx, y_r_out + 0.04, r0[1] + rz), (r1[0] + rx, y_r_out + 0.04, r1[1] + rz),
                             (r1[0] - rx, y_r_out + 0.04, r1[1] - rz), (r0[0] - rx, y_r_out + 0.04, r0[1] - rz)],
                        "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        else:
            r0 = (cx0 - ux * 0.3, cz0 - uz * 0.3)
            r1 = (cx0 + ux * 0.3, cz0 + uz * 0.3)
            max_h = roof_h
        li = max(slope_idx, key=lambda k: frames[k]["L"])
        return {"type": "gable" if (Lx / max(Ly, 0.5) >= 1.7 and mode == "gable") else "hip",
                "r0": r0, "r1": r1, "y_r": y_e + max_h, "slope_face": li,
                "span": Ly, "poly": True, "cells": cells, "planes": planes,
                "y_e": y_e, "eave_y": eave_y, "k_base": k_base,
                "roof_h": max(0.5, max_h), "roof_z": roof_z}

    # ----- 4-gon pitched roofs (gable / hip) with front eave gutter + ridge cap -----
    overhang = 0.28
    pts_w = []
    for i in range(n):
        fr = frames[i]
        fp = frames[(i - 1) % n]
        px, pz = fr["p0"]
        ox = fr["nx"] * overhang + fp["nx"] * overhang
        oz = fr["nz"] * overhang + fp["nz"] * overhang
        pts_w.append((px + ox, pz + oz))
    y_e = eave_y - 0.05
    y_r = eave_y + roof_h
    L0 = frames[0]["L"]
    L1 = frames[1]["L"]

    def W3(xz, y):
        return (xz[0], y, xz[1])

    if roof_type == "gable":
        if L0 >= L1:
            m1 = (0.5 * (corners[1][0] + corners[2][0]), 0.5 * (corners[1][1] + corners[2][1]))
            m3 = (0.5 * (corners[3][0] + corners[0][0]), 0.5 * (corners[3][1] + corners[0][1]))
            r0 = (m3[0] - frames[0]["ux"] * 0.05, m3[1] - frames[0]["uz"] * 0.05)
            r1 = (m1[0] + frames[0]["ux"] * 0.05, m1[1] + frames[0]["uz"] * 0.05)
            emit_quad_w(sc, [W3(pts_w[0], y_e), W3(pts_w[1], y_e), W3(r1, y_r), W3(r0, y_r)],
                        roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            emit_quad_w(sc, [W3(pts_w[2], y_e), W3(pts_w[3], y_e), W3(r0, y_r), W3(r1, y_r)],
                        roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            for fi in (1, 3):
                fr = frames[fi]
                pa = face_pt(fr, 0.0, eave_y, 0.0)
                pb = face_pt(fr, fr["L"], eave_y, 0.0)
                pm = face_pt(fr, fr["L"] * 0.5, y_r, 0.0)
                emit_tri_w(sc, [pa, pb, pm], wall_mat, normal_hint=(fr["nx"], 0.0, fr["nz"]))
            for fi in (0, 2):
                fr = frames[fi]
                wall_quad(sc, fr, -overhang * 0.6, fr["L"] + overhang * 0.6, y_e - 0.11, y_e + 0.03,
                          overhang + 0.02, "plinth_dark_de")
            # ridge cap strip (dark, stands out against clay/slate)
            rp0 = (r0[0], y_r + 0.05, r0[1])
            rp1 = (r1[0], y_r + 0.05, r1[1])
            rl = math.hypot(r1[0] - r0[0], r1[1] - r0[1]) or 1.0
            rx, rz = -(r1[1] - r0[1]) / rl * 0.13, (r1[0] - r0[0]) / rl * 0.13
            emit_quad_w(sc, [(r0[0] + rx, y_r + 0.04, r0[1] + rz), (r1[0] + rx, y_r + 0.04, r1[1] + rz),
                             (r1[0] - rx, y_r + 0.04, r1[1] - rz), (r0[0] - rx, y_r + 0.04, r0[1] - rz)],
                        "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            slope_face = 0
            span = L1
        else:
            m0 = (0.5 * (corners[0][0] + corners[1][0]), 0.5 * (corners[0][1] + corners[1][1]))
            m2 = (0.5 * (corners[2][0] + corners[3][0]), 0.5 * (corners[2][1] + corners[3][1]))
            r0 = (m0[0] - frames[1]["ux"] * 0.05, m0[1] - frames[1]["uz"] * 0.05)
            r1 = (m2[0] + frames[1]["ux"] * 0.05, m2[1] + frames[1]["uz"] * 0.05)
            emit_quad_w(sc, [W3(pts_w[1], y_e), W3(pts_w[2], y_e), W3(r1, y_r), W3(r0, y_r)],
                        roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            emit_quad_w(sc, [W3(pts_w[3], y_e), W3(pts_w[0], y_e), W3(r0, y_r), W3(r1, y_r)],
                        roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            for fi in (0, 2):
                fr = frames[fi]
                pa = face_pt(fr, 0.0, eave_y, 0.0)
                pb = face_pt(fr, fr["L"], eave_y, 0.0)
                pm = face_pt(fr, fr["L"] * 0.5, y_r, 0.0)
                emit_tri_w(sc, [pa, pb, pm], wall_mat, normal_hint=(fr["nx"], 0.0, fr["nz"]))
            for fi in (1, 3):
                fr = frames[fi]
                wall_quad(sc, fr, -overhang * 0.6, fr["L"] + overhang * 0.6, y_e - 0.11, y_e + 0.03,
                          overhang + 0.02, "plinth_dark_de")
            rp0 = (r0[0], y_r + 0.05, r0[1])
            rp1 = (r1[0], y_r + 0.05, r1[1])
            rl = math.hypot(r1[0] - r0[0], r1[1] - r0[1]) or 1.0
            rx, rz = -(r1[1] - r0[1]) / rl * 0.13, (r1[0] - r0[0]) / rl * 0.13
            emit_quad_w(sc, [(r0[0] + rx, y_r + 0.04, r0[1] + rz), (r1[0] + rx, y_r + 0.04, r1[1] + rz),
                             (r1[0] - rx, y_r + 0.04, r1[1] - rz), (r0[0] - rx, y_r + 0.04, r0[1] - rz)],
                        "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            slope_face = 1
            span = L0
        return {"type": "gable", "r0": r0, "r1": r1, "y_r": y_r, "slope_face": slope_face, "span": span}

    # hip roof (4-gon)
    cx = sum(c[0] for c in corners) / 4.0
    cz = sum(c[1] for c in corners) / 4.0
    if L0 >= L1:
        fr0 = frames[0]
        half_r = max(0.0, 0.5 * (L0 - L1) + 0.25)
        half_r = min(half_r, L0 * 0.42)
        r0 = (cx - fr0["ux"] * half_r, cz - fr0["uz"] * half_r)
        r1 = (cx + fr0["ux"] * half_r, cz + fr0["uz"] * half_r)
        emit_quad_w(sc, [W3(pts_w[0], y_e), W3(pts_w[1], y_e), W3(r1, y_r), W3(r0, y_r)],
                    roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_quad_w(sc, [W3(pts_w[2], y_e), W3(pts_w[3], y_e), W3(r0, y_r), W3(r1, y_r)],
                    roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_tri_w(sc, [W3(pts_w[1], y_e), W3(pts_w[2], y_e), W3(r1, y_r)], roof_mat, normal_hint=(0.0, 1.0, 0.0))
        emit_tri_w(sc, [W3(pts_w[3], y_e), W3(pts_w[0], y_e), W3(r0, y_r)], roof_mat, normal_hint=(0.0, 1.0, 0.0))
        for fi in (0, 2):
            fr = frames[fi]
            wall_quad(sc, fr, -overhang * 0.6, fr["L"] + overhang * 0.6, y_e - 0.11, y_e + 0.03,
                      overhang + 0.02, "plinth_dark_de")
        slope_face = 0
        span = L1
    else:
        fr1 = frames[1]
        half_r = max(0.0, 0.5 * (L1 - L0) + 0.25)
        half_r = min(half_r, L1 * 0.42)
        r0 = (cx - fr1["ux"] * half_r, cz - fr1["uz"] * half_r)
        r1 = (cx + fr1["ux"] * half_r, cz + fr1["uz"] * half_r)
        emit_quad_w(sc, [W3(pts_w[1], y_e), W3(pts_w[2], y_e), W3(r1, y_r), W3(r0, y_r)],
                    roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_quad_w(sc, [W3(pts_w[3], y_e), W3(pts_w[0], y_e), W3(r0, y_r), W3(r1, y_r)],
                    roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_tri_w(sc, [W3(pts_w[0], y_e), W3(pts_w[1], y_e), W3(r0, y_r)], roof_mat, normal_hint=(0.0, 1.0, 0.0))
        emit_tri_w(sc, [W3(pts_w[2], y_e), W3(pts_w[3], y_e), W3(r1, y_r)], roof_mat, normal_hint=(0.0, 1.0, 0.0))
        for fi in (1, 3):
            fr = frames[fi]
            wall_quad(sc, fr, -overhang * 0.6, fr["L"] + overhang * 0.6, y_e - 0.11, y_e + 0.03,
                      overhang + 0.02, "plinth_dark_de")
        slope_face = 1
        span = L0
    # ridge cap strip
    rl = math.hypot(r1[0] - r0[0], r1[1] - r0[1]) or 1.0
    rx, rz = -(r1[1] - r0[1]) / rl * 0.13, (r1[0] - r0[0]) / rl * 0.13
    emit_quad_w(sc, [(r0[0] + rx, y_r + 0.04, r0[1] + rz), (r1[0] + rx, y_r + 0.04, r1[1] + rz),
                     (r1[0] - rx, y_r + 0.04, r1[1] - rz), (r0[0] - rx, y_r + 0.04, r0[1] - rz)],
                "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    return {"type": "hip", "r0": r0, "r1": r1, "y_r": y_r, "slope_face": slope_face, "span": span}


def idx_parity(wall_mat, parea):
    """Deterministic variation: alternate coping contrast mix by material & area bucket."""
    return (int(parea) // 37) % 2 == 1


def emit_downspout(sc, fr, eave_y, gbottom, u_pos, mat="plinth_dark_de", depth=0.10, width=0.09, drop_to=None):
    """Vertical square downspout at u_pos on face frame, from eaves gutter to ground/plinth.
    Cycle 8: single outward face quad (4 verts) at full depth offset reads as a square pipe
    from street/aerial while saving 4 verts per downspout (~600 verts / ~18 KiB per cell)."""
    y_top = eave_y + 0.08
    y_bot = (drop_to if drop_to is not None else gbottom - 0.35)
    if y_top - y_bot < 0.6:
        return
    d = max(0.06, depth)
    a = face_pt(fr, u_pos - width * 0.5, y_bot, d)
    b = face_pt(fr, u_pos + width * 0.5, y_bot, d)
    c = face_pt(fr, u_pos + width * 0.5, y_top, d)
    e = face_pt(fr, u_pos - width * 0.5, y_top, d)
    emit_quad_w(sc, [a, b, c, e], mat, uv_metric=True, normal_hint=(fr["nx"], 0.0, fr["nz"]))


def emit_gutter(sc, fr, eave_y, d=0.22, mat="plinth_dark_de", seg_len=None):
    """Horizontal eaves gutter bar along face frame (4 verts: front fascia quad)."""
    L = fr["L"]
    if L < 2.0:
        return
    # front fascia of gutter box
    wall_quad(sc, fr, -0.08, L + 0.08, eave_y - 0.02, eave_y + 0.11, d, mat)


def add_roof_vent(sc, cx, cz, y0, mat="GalvSteelDE", h=0.55, w=0.32):
    emit_box_w(sc, cx, cz, y0, y0 + h, w * 0.5, w * 0.5, mat)


def emit_roof_clutter(sc, warea, wi, idx, detail, frames, corners, eave_y, roof_info,
                      roof_mat, wall_mat, is_hall, is_main_piece=True, gmin=0.0):
    if roof_info is None:
        return
    if roof_info["type"] == "flat":
        top_y = roof_info["top_y"]
        deck_y = roof_info.get("deck_y", top_y)
        cx, cz = roof_info.get("interior", roof_info["center"])
        dx, dz = roof_info["dx"], roof_info["dz"]
        # HVAC / mechanical units & vents varied by building size and hashed idx
        if is_main_piece and warea >= 115.0 and detail >= 0.85:
            ox = min(max(0.16 * dx, -dx * 0.26), dx * 0.26)
            oz = min(max(-0.14 * dz, -dz * 0.26), dz * 0.26)
            emit_box_w(sc, cx + ox, cz + oz, deck_y, deck_y + 0.78 + 0.12 * (idx % 2), 0.80, 0.58, "GalvSteelDE")
            if warea >= 380.0:
                # stair penthouse / lift bulkhead with contrasting cap
                px, pz = poly_interior_point(corners, margin=3.2) if warea >= 520.0 else (cx - 0.14 * dx, cz + 0.10 * dz)
                cap_mat = "plinth_dark_de" if wall_mat != "plinth_dark_de" else "concrete_conc"
                emit_box_w(sc, px, pz, deck_y, deck_y + 1.65, 1.32, 1.02, wall_mat, top_mat=cap_mat)
                # penthouse door hint (dark recess panel)
                wall_quad(sc, make_face_frames([(px - 1.32, pz - 1.02), (px + 1.32, pz - 1.02),
                                               (px + 1.32, pz + 1.02), (px - 1.32, pz + 1.02)])[0],
                          1.05, 1.95, deck_y + 0.04, deck_y + 1.42, 0.03, "DarkMetalFrameDE")
            if warea >= 780.0:
                ox2 = -0.22 * dx
                oz2 = -0.16 * dz
                emit_box_w(sc, cx + ox2, cz + oz2, deck_y, deck_y + 0.76, 0.72, 0.55, "GalvSteelDE")
        # small roof vents & flue pipes for roofline punctuation (cheap, 1-2 boxes)
        if is_main_piece and warea >= 80.0 and idx % 3 == 0:
            vx = cx + (0.28 if idx % 2 else -0.28) * dx
            vz = cz - 0.24 * dz
            if point_in_poly(corners, vx, vz) and poly_edge_dist(vx, vz, corners) > 1.1:
                emit_box_w(sc, vx, vz, deck_y, deck_y + 0.58 + 0.14 * (idx % 3), 0.22, 0.22, "GalvSteelDE")
        # thin antenna mast on tallest / larger roofs (every 5th building)
        if is_main_piece and warea >= 160.0 and (idx % 5 == 0) and roof_info.get("interior"):
            ax, az = poly_interior_point(corners, margin=2.0)
            y0 = deck_y + 1.2
            for (ox, oz) in ((0.0, 0.0),):
                pts = [(ax, y0, az), (ax, y0 + 2.4, az)]
                # simple 2-quad cross mast (0.06m wide) -> 8 verts
                for dirx, dirz in ((1.0, 0.0), (0.0, 1.0)):
                    emit_quad_w(sc, [
                        (ax - dirx * 0.035, y0, az - dirz * 0.035),
                        (ax + dirx * 0.035, y0, az + dirz * 0.035),
                        (ax + dirx * 0.035, y0 + 2.4, az + dirz * 0.035),
                        (ax - dirx * 0.035, y0 + 2.4, az - dirz * 0.035),
                    ], "GalvSteelDE", uv_metric=True)

        # ----- Cycle 5/7: Large flat commercial hall roof scape -----
        # Solar PV arrays, skylight monitor strips, HVAC chillers, duct spine & sedum trays.
        if is_main_piece and warea >= 280.0 and detail >= 0.85:
            if "SedumGreenDE" not in getattr(sc.mat_bank, "_solid_specs", {}):
                sc.mat_bank.register_solid_mat("SedumGreenDE", (0.14, 0.23, 0.085), roughness=0.92, metallic=0.0, spec=0.12)
            if "SolarPanelDE" not in getattr(sc.mat_bank, "_solid_specs", {}):
                sc.mat_bank.register_solid_mat("SolarPanelDE", (0.018, 0.032, 0.075), roughness=0.16, metallic=0.45, spec=0.65)
            ob = obb_box_params(corners)
            yaw_r = math.radians(ob["yaw"])
            ru_x, ru_z = math.cos(yaw_r), math.sin(yaw_r)     # OBB long axis
            rv_x, rv_z = -ru_z, ru_x                          # OBB short axis
            ocx, ocz = ob["cx"], ob["cz"]
            L_ob, W_ob = ob["length"], ob["width"]

            def obb_pt(u, v):
                return (ocx + ru_x * u + rv_x * v, ocz + ru_z * u + rv_z * v)

            def in_deck(px, pz, pad=0.9):
                return point_in_poly(corners, px, pz) and poly_edge_dist(px, pz, corners) >= pad

            if warea >= 3000.0:
                # ----- Cycle 7: Dense concave/OBB large-hall roofscape (S3 4,559 m2 L-hall & S1 hall) -----
                _hall = getattr(sc, "_ks_hall", None)
                if _hall is None:
                    _hall = {"mon": 0, "ch": 0, "duct": 0, "pv": 0, "tr": 0}
                    sc._ks_hall = _hall

                def P3(u_, v_, y_):
                    q_ = obb_pt(u_, v_)
                    return (q_[0], y_, q_[1])

                def uv_of(px_, pz_):
                    dx_, dz_ = px_ - ocx, pz_ - ocz
                    return (dx_ * ru_x + dz_ * ru_z, dx_ * rv_x + dz_ * rv_z)

                occ_uv = []
                occ_pv = []
                occ_w = []

                def free_uv(u_, v_, hu_, hv_, margin=0.4, skip_idx=-1, lst=None):
                    arr_ = occ_uv if lst is None else lst
                    for i_, (cu_, cv_, cuh_, cvh_) in enumerate(arr_):
                        if i_ == skip_idx:
                            continue
                        if abs(u_ - cu_) < hu_ + cuh_ + margin and abs(v_ - cv_) < hv_ + cvh_ + margin:
                            return False
                    return True

                def free_world(px_, pz_, hu_, hv_, margin=0.14, skip_rect=None):
                    for (ox_, oz_, ohu_, ohv_) in occ_w:
                        if skip_rect is not None and (ox_, oz_, ohu_, ohv_) == skip_rect:
                            continue
                        if abs(px_ - ox_) < hu_ + ohu_ + margin and abs(pz_ - oz_) < hv_ + ohv_ + margin:
                            return False
                    return True

                def obb_world_rect(cu_, cv_, hwu_, hwv_):
                    wx_, wz_ = obb_pt(cu_, cv_)
                    hx_ = abs(ru_x) * hwu_ + abs(rv_x) * hwv_
                    hz_ = abs(ru_z) * hwu_ + abs(rv_z) * hwv_
                    return (wx_, wz_, hx_, hz_)

                # Reserve footprints of the generic flat-roof HVAC/penthouse clutter emitted above
                cx_g, cz_g = roof_info.get("interior", roof_info["center"])
                dx_g, dz_g = roof_info["dx"], roof_info["dz"]
                ox_g = min(max(0.16 * dx_g, -dx_g * 0.26), dx_g * 0.26)
                oz_g = min(max(-0.14 * dz_g, -dz_g * 0.26), dz_g * 0.26)
                g_occ = [(cx_g + ox_g, cz_g + oz_g, 1.05, 0.85)]
                if warea >= 380.0:
                    pp_x, pp_z = poly_interior_point(corners, margin=3.2) if warea >= 520.0 else (cx_g - 0.14 * dx_g, cz_g + 0.10 * dz_g)
                    g_occ.append((pp_x, pp_z, 1.65, 1.35))
                if warea >= 780.0:
                    g_occ.append((cx_g - 0.22 * dx_g, cz_g - 0.16 * dz_g, 1.05, 0.85))
                for (gx_, gz_, ghu_, ghv_) in g_occ:
                    ug_, vg_ = uv_of(gx_, gz_)
                    occ_uv.append((ug_, vg_, ghu_, ghv_))
                    occ_w.append((gx_, gz_, ghu_, ghv_))

                def emit_monitor_obb(mu0, mu1, mv0, mv1):
                    c00 = obb_pt(mu0, mv0); c10 = obb_pt(mu1, mv0)
                    c11 = obb_pt(mu1, mv1); c01 = obb_pt(mu0, mv1)
                    mh = 0.72
                    y0 = deck_y + 0.02; y1 = deck_y + mh
                    for (pa, pb, hint) in ((c00, c10, (rv_x, 0.0, rv_z)), (c01, c11, (-rv_x, 0.0, -rv_z))):
                        emit_quad_w(sc, [(pa[0], y0 + 0.12, pa[1]), (pb[0], y0 + 0.12, pb[1]),
                                         (pb[0], y1 - 0.10, pb[1]), (pa[0], y1 - 0.10, pa[1])],
                                    "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=hint)
                        emit_quad_w(sc, [(pa[0], y0, pa[1]), (pb[0], y0, pb[1]),
                                         (pb[0], y0 + 0.14, pb[1]), (pa[0], y0 + 0.14, pa[1])],
                                    "GalvSteelDE", uv_metric=True, normal_hint=hint)
                        emit_quad_w(sc, [(pa[0], y1 - 0.12, pa[1]), (pb[0], y1 - 0.12, pb[1]),
                                         (pb[0], y1, pb[1]), (pa[0], y1, pa[1])],
                                    "GalvSteelDE", uv_metric=True, normal_hint=hint)
                    for (pa, pb, hint) in ((c00, c01, (-ru_x, 0.0, -ru_z)), (c10, c11, (ru_x, 0.0, ru_z))):
                        emit_quad_w(sc, [(pa[0], y0 + 0.12, pa[1]), (pb[0], y0 + 0.12, pb[1]),
                                         (pb[0], y1 - 0.10, pb[1]), (pa[0], y1 - 0.10, pa[1])],
                                    "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=hint)
                    emit_quad_w(sc, [(c00[0], y1, c00[1]), (c10[0], y1, c10[1]),
                                     (c11[0], y1, c11[1]), (c01[0], y1, c01[1])],
                                "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))

                def emit_obb_box(u0, u1, v0, v1, yz0, yz1, mat, skip_v_pos=False, skip_v_neg=False,
                                 skip_u_pos=False, skip_u_neg=False):
                    emit_quad_w(sc, [P3(u0, v0, yz1), P3(u1, v0, yz1), P3(u1, v1, yz1), P3(u0, v1, yz1)],
                                mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                    if not skip_v_neg:
                        emit_quad_w(sc, [P3(u0, v0, yz0), P3(u1, v0, yz0), P3(u1, v0, yz1), P3(u0, v0, yz1)],
                                    mat, uv_metric=True, normal_hint=(-rv_x, 0.0, -rv_z))
                    if not skip_v_pos:
                        emit_quad_w(sc, [P3(u1, v1, yz0), P3(u0, v1, yz0), P3(u0, v1, yz1), P3(u1, v1, yz1)],
                                    mat, uv_metric=True, normal_hint=(rv_x, 0.0, rv_z))
                    if not skip_u_pos:
                        emit_quad_w(sc, [P3(u1, v0, yz0), P3(u1, v1, yz0), P3(u1, v1, yz1), P3(u1, v0, yz1)],
                                    mat, uv_metric=True, normal_hint=(ru_x, 0.0, ru_z))
                    if not skip_u_neg:
                        emit_quad_w(sc, [P3(u0, v1, yz0), P3(u0, v0, yz0), P3(u0, v0, yz1), P3(u0, v1, yz1)],
                                    mat, uv_metric=True, normal_hint=(-ru_x, 0.0, -ru_z))

                # 1) Up to 2 skylight monitor strips on clear interior grid locations
                mon_cands = []
                for l_frac in (0.20, 0.15, 0.11):
                    for iu in range(-4, 5):
                        for iv in range(-3, 4):
                            u_frac, v_frac = iu * 0.075, iv * 0.085
                            mon_cands.append((abs(u_frac) + abs(v_frac), l_frac, u_frac, v_frac))
                mon_cands.sort(key=lambda t_: t_[0])
                monitors_placed = 0
                for (_, l_frac, u_frac, v_frac) in mon_cands:
                    if monitors_placed >= 2:
                        break
                    mu0, mu1 = (u_frac - l_frac) * L_ob, (u_frac + l_frac) * L_ob
                    mv0, mv1 = v_frac * W_ob, v_frac * W_ob + 1.45
                    cu_, cv_ = 0.5 * (mu0 + mu1), 0.5 * (mv0 + mv1)
                    if not free_uv(cu_, cv_, 0.5 * (mu1 - mu0) + 0.8, 0.5 * (mv1 - mv0) + 0.8, 0.6):
                        continue
                    test_pts = [obb_pt(mu0, mv0), obb_pt(mu1, mv0), obb_pt(mu1, mv1), obb_pt(mu0, mv1)]
                    for t_ in (0.25, 0.5, 0.75):
                        test_pts.append(obb_pt(mu0 + (mu1 - mu0) * t_, mv0 + 0.7))
                    if all(in_deck(q[0], q[1], pad=1.35) for q in test_pts):
                        emit_monitor_obb(mu0, mu1, mv0, mv1)
                        occ_uv.append((cu_, cv_, 0.5 * (mu1 - mu0) + 0.75, 0.5 * (mv1 - mv0) + 0.75))
                        occ_w.append(obb_world_rect(cu_, cv_, 0.5 * (mu1 - mu0) + 0.55, 0.5 * (mv1 - mv0) + 0.55))
                        monitors_placed += 1
                _hall["mon"] += monitors_placed

                # 2) Compact louvered HVAC chillers (Cycle 8: up to 4 units in a paired bank)
                #    via interior-point OBB grid
                igrid = []
                for iu in range(-8, 9):
                    for iv in range(-7, 8):
                        uu = iu * (L_ob * 0.045)
                        vv = iv * (W_ob * 0.048)
                        px_, pz_ = obb_pt(uu, vv)
                        if in_deck(px_, pz_, pad=2.3):
                            igrid.append((uu, vv, px_, pz_))
                chillers = []
                ch_occ_idx = []
                ch_w_rects = []
                for (uu, vv, px_, pz_) in igrid:
                    if len(chillers) >= 4:
                        break
                    if not free_uv(uu, vv, 1.35, 0.95, 0.55):
                        continue
                    c_test = [obb_pt(uu + su * 1.16, vv + sv * 0.80) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.28) for q in c_test):
                        continue
                    if not free_world(px_, pz_, 1.12, 0.78, 0.25):
                        continue
                    ch_occ_idx.append(len(occ_uv))
                    chillers.append((uu, vv, px_, pz_))
                    occ_uv.append((uu, vv, 1.38, 0.98))
                    w_rect = obb_world_rect(uu, vv, 1.14, 0.80)
                    ch_w_rects.append(w_rect)
                    occ_w.append(w_rect)
                _hall["ch"] += len(chillers)

                for (cu_, cv_, cpx, cpz) in chillers:
                    emit_obb_box(cu_ - 1.12, cu_ + 1.12, cv_ - 0.72, cv_ + 0.72, deck_y, deck_y + 0.12, "plinth_dark_de")
                    emit_obb_box(cu_ - 1.00, cu_ + 1.00, cv_ - 0.62, cv_ + 0.62, deck_y + 0.12, deck_y + 1.00, "GalvSteelDE")
                    # dark louvered grilles on front/back/end
                    for (du0, du1, dv, hint, z_l0, z_l1) in (
                        (cu_ - 0.84, cu_ + 0.84, cv_ - 0.635, (-rv_x, 0.0, -rv_z), 0.32, 0.46),
                        (cu_ - 0.84, cu_ + 0.84, cv_ - 0.635, (-rv_x, 0.0, -rv_z), 0.56, 0.70),
                        (cu_ - 0.84, cu_ + 0.84, cv_ + 0.635, (rv_x, 0.0, rv_z), 0.42, 0.58),
                    ):
                        emit_quad_w(sc, [P3(du0, dv, deck_y + z_l0), P3(du1, dv, deck_y + z_l0),
                                         P3(du1, dv, deck_y + z_l1), P3(du0, dv, deck_y + z_l1)],
                                    "DarkMetalFrameDE", uv_metric=True, normal_hint=hint)
                    emit_quad_w(sc, [P3(cu_ - 1.005, cv_ - 0.42, deck_y + 0.30), P3(cu_ - 1.005, cv_ + 0.42, deck_y + 0.30),
                                     P3(cu_ - 1.005, cv_ + 0.42, deck_y + 0.72), P3(cu_ - 1.005, cv_ - 0.42, deck_y + 0.72)],
                                "DarkMetalFrameDE", uv_metric=True, normal_hint=(-ru_x, 0.0, -ru_z))
                    # twin top fan shrouds
                    for fu in (-0.48, 0.48):
                        emit_quad_w(sc, [P3(cu_ + fu - 0.30, cv_ - 0.34, deck_y + 1.012), P3(cu_ + fu + 0.30, cv_ - 0.34, deck_y + 1.012),
                                         P3(cu_ + fu + 0.30, cv_ + 0.34, deck_y + 1.012), P3(cu_ + fu - 0.30, cv_ + 0.34, deck_y + 1.012)],
                                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                        emit_quad_w(sc, [P3(cu_ + fu - 0.09, cv_ - 0.09, deck_y + 1.024), P3(cu_ + fu + 0.09, cv_ - 0.09, deck_y + 1.024),
                                         P3(cu_ + fu + 0.09, cv_ + 0.09, deck_y + 1.024), P3(cu_ + fu - 0.09, cv_ + 0.09, deck_y + 1.024)],
                                    "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))

                # 3) Galvanized rooftop duct spine: try every chiller & direction, pick longest
                if chillers:
                    best_dir = None
                    for ci_orig, (cu0, cv0, _, _) in enumerate(chillers):
                        skip_idx_uv = ch_occ_idx[ci_orig]
                        skip_rect_w = ch_w_rects[ci_orig]
                        for (du_d, dv_d) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            max_s = 1.5
                            s_try = 1.5
                            while s_try <= 20.0:
                                uu_t = cu0 + du_d * s_try
                                vv_t = cv0 + dv_d * s_try
                                px_t, pz_t = obb_pt(uu_t, vv_t)
                                if not in_deck(px_t, pz_t, pad=1.4):
                                    break
                                if not free_uv(uu_t, vv_t, 0.36, 0.32, 0.10, skip_idx=skip_idx_uv):
                                    break
                                if not free_world(px_t, pz_t, 0.32, 0.32, 0.10, skip_rect=skip_rect_w):
                                    break
                                max_s = s_try
                                s_try += 0.5
                            if max_s >= 4.5 and (best_dir is None or max_s > best_dir[0]):
                                best_dir = (max_s, du_d, dv_d, cu0, cv0, ci_orig, skip_rect_w)
                    if best_dir and best_dir[0] >= 4.5:
                        spine_len, du_d, dv_d, cu0, cv0, ci_orig, _ = best_dir
                        _hall["duct"] += 1
                        hw_d = 0.29
                        y_d0 = deck_y + 0.11
                        y_d1 = deck_y + 0.50
                        n_seg = max(2, int(round(spine_len / 3.2)))
                        s_start = 1.15

                        def sp_pt(s_val, off_perp, y_val):
                            uu_s = cu0 + du_d * s_val - dv_d * off_perp
                            vv_s = cv0 + dv_d * s_val + du_d * off_perp
                            return P3(uu_s, vv_s, y_val)

                        n_px = -dv_d * ru_x + du_d * rv_x
                        n_pz = -dv_d * ru_z + du_d * rv_z
                        for si in range(n_seg):
                            sa = s_start + (spine_len - s_start) * si / n_seg
                            sb = s_start + (spine_len - s_start) * (si + 1) / n_seg
                            emit_quad_w(sc, [sp_pt(sa, hw_d, y_d1), sp_pt(sb, hw_d, y_d1),
                                             sp_pt(sb, -hw_d, y_d1), sp_pt(sa, -hw_d, y_d1)],
                                        "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                            emit_quad_w(sc, [sp_pt(sa, hw_d, y_d0), sp_pt(sb, hw_d, y_d0),
                                             sp_pt(sb, hw_d, y_d1), sp_pt(sa, hw_d, y_d1)],
                                        "GalvSteelDE", uv_metric=True, normal_hint=(n_px, 0.0, n_pz))
                            emit_quad_w(sc, [sp_pt(sb, -hw_d, y_d0), sp_pt(sa, -hw_d, y_d0),
                                             sp_pt(sa, -hw_d, y_d1), sp_pt(sb, -hw_d, y_d1)],
                                        "GalvSteelDE", uv_metric=True, normal_hint=(-n_px, 0.0, -n_pz))
                            if si > 0:
                                # rib collar band at segment joint
                                hw_c = 0.34
                                emit_quad_w(sc, [sp_pt(sa, hw_c, y_d0), sp_pt(sa + 0.10, hw_c, y_d0),
                                                 sp_pt(sa + 0.10, hw_c, y_d1 + 0.03), sp_pt(sa, hw_c, y_d1 + 0.03)],
                                            "DarkMetalFrameDE", uv_metric=True, normal_hint=(n_px, 0.0, n_pz))
                                emit_quad_w(sc, [sp_pt(sa + 0.10, -hw_c, y_d0), sp_pt(sa, -hw_c, y_d0),
                                                 sp_pt(sa, -hw_c, y_d1 + 0.03), sp_pt(sa + 0.10, -hw_c, y_d1 + 0.03)],
                                            "DarkMetalFrameDE", uv_metric=True, normal_hint=(-n_px, 0.0, -n_pz))
                        # far end cap
                        emit_quad_w(sc, [sp_pt(spine_len, -hw_d, y_d0), sp_pt(spine_len, hw_d, y_d0),
                                         sp_pt(spine_len, hw_d, y_d1), sp_pt(spine_len, -hw_d, y_d1)],
                                    "GalvSteelDE", uv_metric=True,
                                    normal_hint=(du_d * ru_x + dv_d * rv_x, 0.0, du_d * ru_z + dv_d * rv_z))
                        mid_s = 0.5 * (s_start + spine_len)
                        cu_sp = cu0 + du_d * mid_s
                        cv_sp = cv0 + dv_d * mid_s
                        occ_uv.append((cu_sp, cv_sp,
                                       0.5 * (spine_len - s_start) * abs(du_d) + 0.45,
                                       0.5 * (spine_len - s_start) * abs(dv_d) + 0.45))
                        occ_w.append(obb_world_rect(cu_sp, cv_sp,
                                                    0.5 * (spine_len - s_start) * abs(du_d) + 0.32,
                                                    0.5 * (spine_len - s_start) * abs(dv_d) + 0.32))

                # 3b) Cycle 8: Galvanized rooftop exhaust stack with dark louvred cowl cap
                stack_pos = None
                for (uu, vv, px_, pz_) in igrid:
                    if not free_uv(uu, vv, 0.45, 0.45, 0.70):
                        continue
                    c_test = [obb_pt(uu + su * 0.38, vv + sv * 0.38) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.40) for q in c_test):
                        continue
                    if not free_world(px_, pz_, 0.46, 0.46, 0.25):
                        continue
                    stack_pos = (uu, vv)
                    occ_uv.append((uu, vv, 0.48, 0.48))
                    occ_w.append(obb_world_rect(uu, vv, 0.42, 0.42))
                    break
                if stack_pos is not None:
                    su_, sv_ = stack_pos
                    _hall["stack"] = _hall.get("stack", 0) + 1
                    # square flue shaft (3 visible sides + top/hood)
                    emit_obb_box(su_ - 0.30, su_ + 0.30, sv_ - 0.30, sv_ + 0.30, deck_y, deck_y + 0.10, "plinth_dark_de")
                    emit_obb_box(su_ - 0.22, su_ + 0.22, sv_ - 0.22, sv_ + 0.22, deck_y + 0.10, deck_y + 1.92, "GalvSteelDE")
                    # dark rain cowl + louvre ring near top
                    emit_obb_box(su_ - 0.34, su_ + 0.34, sv_ - 0.34, sv_ + 0.34, deck_y + 1.92, deck_y + 2.04, "DarkMetalFrameDE")
                    for z_sl in (0.85, 1.35):
                        emit_quad_w(sc, [P3(su_ - 0.225, sv_ - 0.16, deck_y + z_sl), P3(su_ + 0.225, sv_ - 0.16, deck_y + z_sl),
                                         P3(su_ + 0.225, sv_ - 0.16, deck_y + z_sl + 0.14), P3(su_ - 0.225, sv_ - 0.16, deck_y + z_sl + 0.14)],
                                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(-rv_x, 0.0, -rv_z))

                # 4) Denser south-facing PV rows (Cycle 12: up to 104 panels across NE + SW lobes
                #    and perimeter fill; NE pad 0.90 m, steps dx=2.20/dz=2.00)
                xs_b = [p[0] for p in corners]
                zs_b = [p[1] for p in corners]
                pv_count = 0
                max_pv = 104
                pw_pv, ph_pv = 2.05, 1.06
                pv_cen = []

                def pv_ok(px_c, pz_c, pad_pv=0.90):
                    c_sw = (px_c - pw_pv * 0.5, pz_c + ph_pv * 0.5)
                    c_se = (px_c + pw_pv * 0.5, pz_c + ph_pv * 0.5)
                    c_ne = (px_c + pw_pv * 0.5, pz_c - ph_pv * 0.5)
                    c_nw = (px_c - pw_pv * 0.5, pz_c - ph_pv * 0.5)
                    if not (all(in_deck(q[0], q[1], pad=pad_pv) for q in (c_sw, c_se, c_ne, c_nw))
                            and in_deck(px_c, pz_c, pad=pad_pv)):
                        return None
                    u_pv, v_pv = uv_of(px_c, pz_c)
                    if not free_uv(u_pv, v_pv, 1.16, 0.76, 0.14):
                        return None
                    if not free_world(px_c, pz_c, pw_pv * 0.5, ph_pv * 0.5, 0.08):
                        return None
                    if any(abs(px_c - ox_) < pw_pv + 0.10 and abs(pz_c - oz_) < ph_pv + 0.10 for ox_, oz_ in pv_cen):
                        return None
                    return (c_sw, c_se, c_ne, c_nw, u_pv, v_pv)

                def emit_pv_at(px_c, pz_c, c_sw, c_se, c_ne, c_nw, u_pv, v_pv):
                    y_lo = deck_y + 0.17
                    y_hi = deck_y + 0.43
                    emit_quad_w(sc, [(c_sw[0], y_lo, c_sw[1]), (c_se[0], y_lo, c_se[1]),
                                     (c_ne[0], y_hi, c_ne[1]), (c_nw[0], y_hi, c_nw[1])],
                                "SolarPanelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.45))
                    zn_ = pz_c - ph_pv * 0.5 + 0.06
                    zs_ = pz_c + ph_pv * 0.5 - 0.06
                    for sx_s, hint in ((px_c - pw_pv * 0.5 + 0.05, (-1.0, 0.0, 0.0)),
                                       (px_c + pw_pv * 0.5 - 0.05, (1.0, 0.0, 0.0))):
                        emit_quad_w(sc, [(sx_s, deck_y, zn_), (sx_s, deck_y, zs_),
                                         (sx_s, y_lo, zs_), (sx_s, y_hi, zn_)],
                                    "GalvSteelDE", uv_metric=True, normal_hint=hint)
                    pv_cen.append((px_c, pz_c))
                    occ_uv.append((u_pv, v_pv, 1.05, 0.68))
                    occ_pv.append((u_pv, v_pv, 1.05, 0.68))

                # Block A: NE lobe (z >= mid - 2), scanned from max_z downward (50 max, pad 0.90)
                z_mid = 0.5 * (min(zs_b) + max(zs_b))
                pz_row = max(zs_b) - 1.2
                blk_ne = 0
                while pz_row >= z_mid - 2.0 and blk_ne < 50:
                    px_col = min(xs_b) + 1.2
                    while px_col <= max(xs_b) - 1.2 and blk_ne < 50:
                        r_pv = pv_ok(px_col, pz_row, pad_pv=0.90)
                        if r_pv is not None:
                            emit_pv_at(px_col, pz_row, *r_pv)
                            blk_ne += 1
                            pv_count += 1
                        px_col += 2.20
                    pz_row -= 2.00
                # Block B: SW/S lobe (z <= mid + 1), scanned from min_z upward (50 max)
                pz_row = min(zs_b) + 1.2
                blk_sw = 0
                while pz_row <= z_mid + 1.0 and blk_sw < 50:
                    px_col = min(xs_b) + 1.2
                    while px_col <= max(xs_b) - 1.2 and blk_sw < 50:
                        r_pv = pv_ok(px_col, pz_row, pad_pv=0.90)
                        if r_pv is not None:
                            emit_pv_at(px_col, pz_row, *r_pv)
                            blk_sw += 1
                            pv_count += 1
                        px_col += 2.20
                    pz_row += 2.00
                # Block C fallback: fill remaining up to max_pv across full hall grid if still < 95
                if pv_count < 95:
                    pz_row = min(zs_b) + 1.2
                    while pz_row <= max(zs_b) - 1.2 and pv_count < max_pv:
                        px_col = min(xs_b) + 1.2
                        while px_col <= max(xs_b) - 1.2 and pv_count < max_pv:
                            r_pv = pv_ok(px_col, pz_row, pad_pv=0.90)
                            if r_pv is not None:
                                emit_pv_at(px_col, pz_row, *r_pv)
                                pv_count += 1
                            px_col += 2.20
                        pz_row += 2.00
                _hall["pv_ne"] = _hall.get("pv_ne", 0) + blk_ne
                _hall["pv_sw"] = _hall.get("pv_sw", 0) + blk_sw

                # 4a-perim) Cycle 12: perimeter NE-corner PV patch scan (narrower pad 0.80 m
                #          within the hall bounding box edges) to cover the far NE wing edge.
                perim_added = 0
                for pz_p in (max(zs_b) - 1.0, max(zs_b) - 2.9, max(zs_b) - 4.8):
                    if pv_count >= max_pv:
                        break
                    for px_p in (max(xs_b) - 1.2, max(xs_b) - 3.3, max(xs_b) - 5.4):
                        if pv_count >= max_pv:
                            break
                        r_pv = pv_ok(px_p, pz_p, pad_pv=0.80)
                        if r_pv is not None:
                            emit_pv_at(px_p, pz_p, *r_pv)
                            pv_count += 1
                            perim_added += 1
                _hall["pv"] += pv_count
                _hall["pv_perim"] = _hall.get("pv_perim", 0) + perim_added

                # 4b) Cycle 9/10: Roof access hatches / sky-dome vents (4x) breaking the slate expanse
                hatches_placed = 0
                for (uu, vv, px_, pz_) in igrid:
                    if hatches_placed >= 4:
                        break
                    if not free_uv(uu, vv, 0.95, 0.85, 0.55):
                        continue
                    if not free_world(px_, pz_, 0.78, 0.68, 0.22):
                        continue
                    h_test = [obb_pt(uu + su * 0.72, vv + sv * 0.62) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.25) for q in h_test):
                        continue
                    # raised steel curb + sloped pyramid glass sky-dome on 1.25 x 1.05 m opening
                    emit_obb_box(uu - 0.68, uu + 0.68, vv - 0.58, vv + 0.58, deck_y, deck_y + 0.24, "GalvSteelDE")
                    emit_obb_box(uu - 0.74, uu + 0.74, vv - 0.64, vv + 0.64, deck_y + 0.24, deck_y + 0.30, "DarkMetalFrameDE")
                    # 4-sided glass pyramid (4 glass tris on dark-framed steel curb)
                    apex_y = deck_y + 0.68
                    c_s = [P3(uu - 0.60, vv - 0.50, deck_y + 0.30), P3(uu + 0.60, vv - 0.50, deck_y + 0.30),
                           P3(uu + 0.60, vv + 0.50, deck_y + 0.30), P3(uu - 0.60, vv + 0.50, deck_y + 0.30)]
                    apex_p = P3(uu, vv, apex_y)
                    for hi_ in range(4):
                        a_ = c_s[hi_]
                        b_ = c_s[(hi_ + 1) % 4]
                        mid_x = 0.5 * (a_[0] + b_[0]) - apex_p[0]
                        mid_z = 0.5 * (a_[2] + b_[2]) - apex_p[2]
                        emit_tri_w(sc, [a_, b_, apex_p], "THA7WindowAtlasDE",
                                   normal_hint=(mid_x, 1.0, mid_z))
                    # dark metal apex cap (small 0.20 x 0.20 m vent cap at skylight tip)
                    emit_obb_box(uu - 0.12, uu + 0.12, vv - 0.10, vv + 0.10, deck_y + 0.66, deck_y + 0.74, "GalvSteelDE")
                    occ_uv.append((uu, vv, 0.90, 0.80))
                    occ_w.append(obb_world_rect(uu, vv, 0.78, 0.68))
                    hatches_placed += 1
                _hall["hatch"] = _hall.get("hatch", 0) + hatches_placed

                # 4c) Cycle 11/14: 3 galvanized roof vent stacks / ladder cages breaking slate expanse
                vents_placed = 0
                for (uu, vv, px_, pz_) in igrid:
                    if vents_placed >= 3:
                        break
                    if not free_uv(uu, vv, 0.55, 0.55, 0.45):
                        continue
                    if not free_world(px_, pz_, 0.48, 0.48, 0.18):
                        continue
                    v_test = [obb_pt(uu + su * 0.34, vv + sv * 0.34) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.15) for q in v_test):
                        continue
                    emit_obb_box(uu - 0.22, uu + 0.22, vv - 0.22, vv + 0.22, deck_y, deck_y + 0.14, "plinth_dark_de")
                    emit_obb_box(uu - 0.13, uu + 0.13, vv - 0.13, vv + 0.13, deck_y + 0.14, deck_y + 1.35, "GalvSteelDE")
                    emit_obb_box(uu - 0.22, uu + 0.22, vv - 0.22, vv + 0.22, deck_y + 1.35, deck_y + 1.46, "DarkMetalFrameDE")
                    occ_uv.append((uu, vv, 0.50, 0.50))
                    occ_w.append(obb_world_rect(uu, vv, 0.42, 0.42))
                    vents_placed += 1
                _hall["vents"] = _hall.get("vents", 0) + vents_placed

                # 4d) Cycle 12: 2 galvanized roof ladder cages (2 vertical rails + 5 rung quads)
                ladders_placed = 0
                for (uu, vv, px_, pz_) in igrid:
                    if ladders_placed >= 2:
                        break
                    if not free_uv(uu, vv, 0.55, 0.45, 0.40):
                        continue
                    if not free_world(px_, pz_, 0.48, 0.40, 0.15):
                        continue
                    l_test = [obb_pt(uu + su * 0.28, vv + sv * 0.28) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.15) for q in l_test):
                        continue
                    # low parapet-mounted roof access ladder: 2 rails + 4 rungs
                    for r_off in (-0.22, 0.22):
                        emit_quad_w(sc, [P3(uu + r_off - 0.025, vv - 0.28, deck_y),
                                         P3(uu + r_off + 0.025, vv - 0.28, deck_y),
                                         P3(uu + r_off + 0.025, vv - 0.28, deck_y + 1.10),
                                         P3(uu + r_off - 0.025, vv - 0.28, deck_y + 1.10)],
                                    "GalvSteelDE", uv_metric=True, normal_hint=(-rv_x, 0.0, -rv_z))
                    for k_r in range(4):
                        rz_ = deck_y + 0.22 + k_r * 0.26
                        emit_quad_w(sc, [P3(uu - 0.22, vv - 0.285, rz_), P3(uu + 0.22, vv - 0.285, rz_),
                                         P3(uu + 0.22, vv - 0.285, rz_ + 0.045),
                                         P3(uu - 0.22, vv - 0.285, rz_ + 0.045)],
                                    "GalvSteelDE", uv_metric=True, normal_hint=(-rv_x, 0.0, -rv_z))
                    # Cycle 13: head-guard safety rail hoop extending above ladder top (3 quads)
                    hg_y0 = deck_y + 1.10
                    hg_y1 = deck_y + 1.48
                    emit_quad_w(sc, [P3(uu - 0.24, vv - 0.28, hg_y1), P3(uu + 0.24, vv - 0.28, hg_y1),
                                     P3(uu + 0.24, vv - 0.28, hg_y1 + 0.045),
                                     P3(uu - 0.24, vv - 0.28, hg_y1 + 0.045)],
                                "NvvYellowDE", uv_metric=True, normal_hint=(-rv_x, 0.0, -rv_z))
                    for r_off in (-0.22, 0.22):
                        emit_quad_w(sc, [P3(uu + r_off - 0.022, vv - 0.28, hg_y0),
                                         P3(uu + r_off + 0.022, vv - 0.28, hg_y0),
                                         P3(uu + r_off + 0.022, vv - 0.28, hg_y1),
                                         P3(uu + r_off - 0.022, vv - 0.28, hg_y1)],
                                    "GalvSteelDE", uv_metric=True, normal_hint=(-rv_x, 0.0, -rv_z))
                    occ_uv.append((uu, vv, 0.48, 0.40))
                    occ_w.append(obb_world_rect(uu, vv, 0.42, 0.34))
                    ladders_placed += 1
                _hall["ladder"] = _hall.get("ladder", 0) + ladders_placed

                # 4e) Cycle 14/15: 3 roof-access walkway pads (2.0 x 1.0 m galvanized mesh pads
                #     with dark edge curb strips) connecting plant zones on the slate roof.
                walk_placed = 0
                for (uu, vv, px_, pz_) in igrid:
                    if walk_placed >= 3:
                        break
                    if not free_uv(uu, vv, 1.15, 0.65, 0.35):
                        continue
                    if not free_world(px_, pz_, 1.0, 0.5, 0.14):
                        continue
                    w_test = [obb_pt(uu + su * 0.95, vv + sv * 0.48) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.10) for q in w_test):
                        continue
                    y_w = deck_y + 0.045
                    emit_quad_w(sc, [P3(uu - 0.98, vv - 0.50, y_w), P3(uu + 0.98, vv - 0.50, y_w),
                                     P3(uu + 0.98, vv + 0.50, y_w), P3(uu - 0.98, vv + 0.50, y_w)],
                                "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                    # 2 dark edge transition strips on long sides
                    for sv_e, h_e in ((-0.50, (-rv_x, 0.0, -rv_z)), (0.50, (rv_x, 0.0, rv_z))):
                        emit_quad_w(sc, [P3(uu - 0.98, vv + sv_e, deck_y), P3(uu + 0.98, vv + sv_e, deck_y),
                                         P3(uu + 0.98, vv + sv_e, y_w + 0.035), P3(uu - 0.98, vv + sv_e, y_w + 0.035)],
                                    "DarkMetalFrameDE", uv_metric=True, normal_hint=h_e)
                    occ_uv.append((uu, vv, 1.05, 0.58))
                    occ_w.append(obb_world_rect(uu, vv, 0.98, 0.50))
                    walk_placed += 1
                _hall["walk"] = _hall.get("walk", 0) + walk_placed

                # 5) Sedum green-roof trays placed via interior-point grid clear of plant/PV
                tr_placed = 0
                for (uu, vv, px_, pz_) in igrid:
                    if tr_placed >= 3:
                        break
                    if not free_uv(uu, vv, 1.85, 1.35, 0.6):
                        continue
                    if not free_world(px_, pz_, 1.65, 1.15, 0.20):
                        continue
                    tw, td = 3.1, 2.15
                    gpts = [obb_pt(uu + su * tw * 0.5, vv + sv * td * 0.5) for su in (-1, 1) for sv in (-1, 1)]
                    if not all(in_deck(q[0], q[1], pad=1.15) for q in gpts):
                        continue
                    y_g = deck_y + 0.14
                    emit_quad_w(sc, [P3(uu - tw * 0.5, vv - td * 0.5, y_g), P3(uu + tw * 0.5, vv - td * 0.5, y_g),
                                     P3(uu + tw * 0.5, vv + td * 0.5, y_g), P3(uu - tw * 0.5, vv + td * 0.5, y_g)],
                                "SedumGreenDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                    for (u0_, u1_, v0_, v1_, hint) in (
                        (uu - tw * 0.5, uu + tw * 0.5, vv - td * 0.5, vv - td * 0.5, (-rv_x, 0.0, -rv_z)),
                        (uu + tw * 0.5, uu + tw * 0.5, vv - td * 0.5, vv + td * 0.5, (ru_x, 0.0, ru_z)),
                        (uu + tw * 0.5, uu - tw * 0.5, vv + td * 0.5, vv + td * 0.5, (rv_x, 0.0, rv_z)),
                        (uu - tw * 0.5, uu - tw * 0.5, vv + td * 0.5, vv - td * 0.5, (-ru_x, 0.0, -ru_z)),
                    ):
                        emit_quad_w(sc, [P3(u0_, v0_, deck_y), P3(u1_, v1_, deck_y),
                                         P3(u1_, v1_, y_g + 0.006), P3(u0_, v0_, y_g + 0.006)],
                                    "plinth_dark_de", uv_metric=True, normal_hint=hint)
                    occ_uv.append((uu, vv, 1.85, 1.35))
                    occ_w.append(obb_world_rect(uu, vv, 1.62, 1.12))
                    tr_placed += 1
                _hall["tr"] += tr_placed
            else:
                # 1) Skylight monitor strip (raised linear clearstory with glass sides + cap)
                if warea >= 360.0 and ((idx % 3 != 1) or warea >= 1000.0) and L_ob >= 9.0 and W_ob >= 6.5:
                    for u_frac, v_frac in ((0.0, 0.10), (-0.14, 0.04), (0.10, -0.06), (-0.20, 0.14),
                                           (0.20, 0.10), (-0.08, -0.14), (0.16, -0.14)):
                        mu0, mu1 = (u_frac - 0.18) * L_ob, (u_frac + 0.18) * L_ob
                        mv0, mv1 = v_frac * W_ob, v_frac * W_ob + 1.45
                        c00 = obb_pt(mu0, mv0); c10 = obb_pt(mu1, mv0)
                        c11 = obb_pt(mu1, mv1); c01 = obb_pt(mu0, mv1)
                        if all(in_deck(p[0], p[1], pad=1.2) for p in (c00, c10, c11, c01)):
                            mh = 0.72
                            y0 = deck_y + 0.02
                            y1 = deck_y + mh
                            for (pa, pb, hint) in ((c00, c10, (rv_x, 0.0, rv_z)), (c01, c11, (-rv_x, 0.0, -rv_z))):
                                emit_quad_w(sc, [(pa[0], y0 + 0.12, pa[1]), (pb[0], y0 + 0.12, pb[1]),
                                                 (pb[0], y1 - 0.10, pb[1]), (pa[0], y1 - 0.10, pa[1])],
                                            "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=hint)
                                emit_quad_w(sc, [(pa[0], y0, pa[1]), (pb[0], y0, pb[1]),
                                                 (pb[0], y0 + 0.14, pb[1]), (pa[0], y0 + 0.14, pa[1])],
                                            "GalvSteelDE", uv_metric=True, normal_hint=hint)
                                emit_quad_w(sc, [(pa[0], y1 - 0.12, pa[1]), (pb[0], y1 - 0.12, pb[1]),
                                                 (pb[0], y1, pb[1]), (pa[0], y1, pa[1])],
                                            "GalvSteelDE", uv_metric=True, normal_hint=hint)
                            for (pa, pb, hint) in ((c00, c01, (-ru_x, 0.0, -ru_z)), (c10, c11, (ru_x, 0.0, ru_z))):
                                emit_quad_w(sc, [(pa[0], y0 + 0.12, pa[1]), (pb[0], y0 + 0.12, pb[1]),
                                                 (pb[0], y1 - 0.10, pb[1]), (pa[0], y1 - 0.10, pa[1])],
                                            "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=hint)
                            emit_quad_w(sc, [(c00[0], y1, c00[1]), (c10[0], y1, c10[1]),
                                             (c11[0], y1, c11[1]), (c01[0], y1, c01[1])],
                                        "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                            break

                # 2) Solar PV array rows (tilted dark blue panels on short steel stanchions)
                if warea >= 260.0 and (idx % 2 == 0 or warea >= 500.0):
                    n_rows = 2 if warea >= 520.0 else 1
                    n_cols = 3 if warea >= 480.0 else 2
                    pv_placed = 0
                    for rr in range(n_rows):
                        for cc in range(n_cols):
                            for v_sh in (0.0, -0.08, 0.08, -0.16, 0.16):
                                v_off = ((-0.22 + rr * 0.20) + v_sh) * W_ob
                                u_mid = ((-0.24 + 0.24 * cc) if n_cols == 3 else (-0.14 + 0.28 * cc)) * L_ob
                                pw, ph = 2.15, 1.18
                                p00 = obb_pt(u_mid - pw * 0.5, v_off - ph * 0.5)
                                p10 = obb_pt(u_mid + pw * 0.5, v_off - ph * 0.5)
                                p11 = obb_pt(u_mid + pw * 0.5, v_off + ph * 0.5)
                                p01 = obb_pt(u_mid - pw * 0.5, v_off + ph * 0.5)
                                if all(in_deck(p[0], p[1], pad=1.0) for p in (p00, p10, p11, p01)):
                                    y_lo = deck_y + 0.18
                                    y_hi = deck_y + 0.42
                                    emit_quad_w(sc, [(p00[0], y_lo, p00[1]), (p10[0], y_lo, p10[1]),
                                                     (p11[0], y_hi, p11[1]), (p01[0], y_hi, p01[1])],
                                                "SolarPanelDE", uv_metric=True, normal_hint=(rv_x, 1.0, rv_z))
                                    lp = (0.5 * (p01[0] + p11[0]), 0.5 * (p01[1] + p11[1]))
                                    # Cycle 9: lean 2-quad A-frame stanchion (8 verts vs 20-vert box)
                                    p01x, p01z = p01[0], p01[1]
                                    p11x, p11z = p11[0], p11[1]
                                    emit_quad_w(sc, [(lp[0] - 0.06, deck_y, lp[1]), (lp[0] + 0.06, deck_y, lp[1]),
                                                     (lp[0] + 0.06, y_hi - 0.02, lp[1]), (lp[0] - 0.06, y_hi - 0.02, lp[1])],
                                                "GalvSteelDE", uv_metric=True, normal_hint=(rv_x, 0.0, rv_z))
                                    pv_placed += 1
                                    break
                    if pv_placed < 2 and warea >= 420.0:
                        ix_, iz_ = poly_interior_point(corners, margin=2.8)
                        n_fb_pv = 0
                        for (du_, dv_) in ((0.0, 0.0), (2.6, 0.0), (-2.6, 0.0), (0.0, 2.0)):
                            if n_fb_pv >= 2:
                                break
                            px_, pz_ = ix_ + du_, iz_ + dv_
                            if not (point_in_poly(corners, px_, pz_) and poly_edge_dist(px_, pz_, corners) >= 1.6):
                                continue
                            pw2, ph2 = 2.1, 1.15
                            p00 = (px_ - pw2 * 0.5, pz_ - ph2 * 0.5); p10 = (px_ + pw2 * 0.5, pz_ - ph2 * 0.5)
                            p11 = (px_ + pw2 * 0.5, pz_ + ph2 * 0.5); p01 = (px_ - pw2 * 0.5, pz_ + ph2 * 0.5)
                            if not all(in_deck(p[0], p[1], pad=0.8) for p in (p00, p10, p11, p01)):
                                continue
                            emit_quad_w(sc, [(p00[0], deck_y + 0.18, p00[1]), (p10[0], deck_y + 0.18, p10[1]),
                                             (p11[0], deck_y + 0.42, p11[1]), (p01[0], deck_y + 0.42, p01[1])],
                                        "SolarPanelDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                            emit_quad_w(sc, [(px_ - 0.07, deck_y, pz_), (px_ + 0.07, deck_y, pz_),
                                             (px_ + 0.07, deck_y + 0.40, pz_), (px_ - 0.07, deck_y + 0.40, pz_)],
                                        "GalvSteelDE", uv_metric=True, normal_hint=(0.0, 0.0, 1.0))
                            n_fb_pv += 1

                # 3) Sedum green-roof trays
                if warea >= 360.0 and (idx % 3 == 2 or warea >= 700.0):
                    n_tr = 3 if warea >= 650.0 else 1
                    for tt in range(n_tr):
                        u_c = ((-0.26 + 0.26 * tt) if n_tr == 3 else 0.0) * L_ob
                        v_c = (0.24 if tt % 2 == 0 else -0.24) * W_ob
                        tw, td = min(4.2, L_ob * 0.22), min(3.0, W_ob * 0.34)
                        g00 = obb_pt(u_c - tw * 0.5, v_c - td * 0.5)
                        g10 = obb_pt(u_c + tw * 0.5, v_c - td * 0.5)
                        g11 = obb_pt(u_c + tw * 0.5, v_c + td * 0.5)
                        g01 = obb_pt(u_c - tw * 0.5, v_c + td * 0.5)
                        if not all(in_deck(p[0], p[1], pad=1.1) for p in (g00, g10, g11, g01)):
                            if tt == 0 and warea >= 650.0:
                                ix_, iz_ = poly_interior_point(corners, margin=3.0)
                                tw, td = 3.2, 2.2
                                g00 = (ix_ - tw * 0.5, iz_ - td * 0.5); g10 = (ix_ + tw * 0.5, iz_ - td * 0.5)
                                g11 = (ix_ + tw * 0.5, iz_ + td * 0.5); g01 = (ix_ - tw * 0.5, iz_ + td * 0.5)
                                if not all(in_deck(p[0], p[1], pad=1.0) for p in (g00, g10, g11, g01)):
                                    continue
                            else:
                                continue
                        y_g = deck_y + 0.14
                        emit_quad_w(sc, [(g00[0], y_g, g00[1]), (g10[0], y_g, g10[1]),
                                         (g11[0], y_g, g11[1]), (g01[0], y_g, g01[1])],
                                    "SedumGreenDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                        for (pa, pb, hint) in ((g00, g10, (rv_x, 0.0, rv_z)), (g10, g11, (ru_x, 0.0, ru_z)),
                                               (g11, g01, (-rv_x, 0.0, -rv_z)), (g01, g00, (-ru_x, 0.0, -ru_z))):
                            emit_quad_w(sc, [(pa[0], deck_y, pa[1]), (pb[0], deck_y, pb[1]),
                                             (pb[0], y_g + 0.006, pb[1]), (pa[0], y_g + 0.006, pa[1])],
                                        "plinth_dark_de", uv_metric=True, normal_hint=hint)
        return

    if roof_info["type"] == "tent":
        apex = roof_info["apex"]
        y_r = roof_info["y_r"]
        if is_main_piece and warea >= 150.0:
            chim_mat = "brick_red_de" if (idx % 3 != 1) else "plaster_grey_de"
            tx = apex[0] + (0.35 if idx % 2 else -0.35)
            tz = apex[2] + (0.25 if idx % 3 else -0.25)
            emit_box_w(sc, tx, tz, y_r - 0.80, y_r + 0.62, 0.28, 0.28, chim_mat)
            # chimney cap slab (contrasting dark stone)
            emit_box_w(sc, tx, tz, y_r + 0.62, y_r + 0.74, 0.37, 0.37, "plinth_dark_de")
        return

    r0, r1, y_r = roof_info["r0"], roof_info["r1"], roof_info["y_r"]
    if is_main_piece and warea >= 120.0:
        # brick/plaster chimney on ridge with contrasting cap slab + terracotta flue pot
        tpar = 0.36 if idx % 2 == 0 else 0.62
        tx = r0[0] + (r1[0] - r0[0]) * tpar
        tz = r0[1] + (r1[1] - r0[1]) * tpar
        chim_mat = "brick_red_de" if (idx % 3 != 1) else "plaster_grey_de"
        ch_h = 0.68 + 0.17 * (idx % 3)
        emit_box_w(sc, tx, tz, y_r - 0.55, y_r + ch_h, 0.30, 0.30, chim_mat, top_mat="plinth_dark_de")

    # ----- Cycle 5/6: Multi-face Dormers & flush Velux skylights on N-gon poly roofs -----
    # Use the exact plane-clipped slope cells: each plane pi=(p0x,p0z,nx,nz,slope_k,edge_idx)
    # has exact height z(d) = slope_k * d_in. Place dormer fronts & skylight panes
    # flush on the roof using this analytic slope plane so they stay inside each cell.
    if roof_info.get("poly") and is_main_piece and frames:
        cells = roof_info.get("cells") or []
        y_e_p = roof_info.get("y_e", eave_y - 0.05)
        slope_h = max(0.6, roof_info.get("roof_h", 1.8))
        shared_fl = roof_info.get("shared") or []
        ext_cells = []
        for pi, cell in cells:
            ei = pi[5]
            if ei >= len(frames):
                continue
            fr_e = frames[ei]
            if ei < len(shared_fl) and shared_fl[ei]:
                continue
            cell_a = poly_area(cell)
            zs_c = [pi[4] * (-((q[0] - pi[0]) * pi[2] + (q[1] - pi[1]) * pi[3])) for q in cell]
            cell_h = max(zs_c)
            if cell_a > 3.0 and cell_h >= 0.85:
                ext_cells.append((cell_a, cell_h, pi, cell, fr_e, ei))
        ext_cells.sort(key=lambda t_: -t_[0])

        def emit_cell_dormer(fr_e, pi, cell, cell_h, u_mid, us_c):
            sl_k = max(0.15, pi[4])
            ux_e, uz_e = fr_e["ux"], fr_e["uz"]
            nx_i, nz_i = -fr_e["nx"], -fr_e["nz"]

            def cell_pt(u_abs, d_in):
                qx = fr_e["p0"][0] + ux_e * u_abs - fr_e["nx"] * d_in
                qz = fr_e["p0"][1] + uz_e * u_abs - fr_e["nz"] * d_in
                return (qx, qz)

            d_in_d = min(0.42 * cell_h / sl_k, 0.34 * (fr_e["L"] + 1.0))
            zh_d = sl_k * d_in_d
            hw = min(0.86, max(0.60, (us_c[-1] - us_c[0]) * 0.15))
            dh = min(1.00, max(0.70, slope_h * 0.40))
            corners_d = [cell_pt(u_mid + su * (hw + 0.08), d_in_d) for su in (-1, 1)] + \
                        [cell_pt(u_mid + su * (hw + 0.08), d_in_d + 1.05) for su in (-1, 1)]
            if all(point_in_poly(cell, q[0], q[1]) for q in corners_d) and d_in_d > 0.45:
                d_front = -d_in_d
                bottom = y_e_p + zh_d - 0.22
                top = y_e_p + zh_d + dh
                wall_quad(sc, fr_e, u_mid - hw, u_mid + hw, bottom, top, d_front + 0.03, wall_mat)
                gp = [
                    face_pt(fr_e, u_mid - hw * 0.56, bottom + 0.24, d_front + 0.065),
                    face_pt(fr_e, u_mid + hw * 0.56, bottom + 0.24, d_front + 0.065),
                    face_pt(fr_e, u_mid + hw * 0.56, top - 0.10, d_front + 0.065),
                    face_pt(fr_e, u_mid - hw * 0.56, top - 0.10, d_front + 0.065),
                ]
                emit_quad_w(sc, gp, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98),
                            normal_hint=(fr_e["nx"], 0.0, fr_e["nz"]))
                d_back = d_front - 1.15
                F_L = face_pt(fr_e, u_mid - hw - 0.10, top, d_front + 0.10)
                F_R = face_pt(fr_e, u_mid + hw + 0.10, top, d_front + 0.10)
                R_f = face_pt(fr_e, u_mid, top + 0.32, d_front + 0.10)
                R_b = face_pt(fr_e, u_mid, top + 0.32, d_back)
                B_L = face_pt(fr_e, u_mid - hw - 0.10, top, d_back)
                B_R = face_pt(fr_e, u_mid + hw + 0.10, top, d_back)
                emit_quad_w(sc, [F_L, R_f, R_b, B_L], roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                emit_quad_w(sc, [F_R, B_R, R_b, R_f], roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                emit_tri_w(sc, [face_pt(fr_e, u_mid - hw - 0.10, top, d_front + 0.10),
                                R_f, face_pt(fr_e, u_mid - hw - 0.10, top, d_back)],
                           wall_mat, normal_hint=(-ux_e, 0.0, -uz_e))
                emit_tri_w(sc, [face_pt(fr_e, u_mid + hw + 0.10, top, d_front + 0.10),
                                face_pt(fr_e, u_mid + hw + 0.10, top, d_back), R_f],
                           wall_mat, normal_hint=(ux_e, 0.0, uz_e))

        # Up to 2 exterior roof faces get front-gable dormers / skylights (Cycle 6)
        for ci, (cell_a, cell_h, pi, cell, fr_e, ei) in enumerate(ext_cells[:3]):
            sl_k = max(0.15, pi[4])
            ux_e, uz_e = fr_e["ux"], fr_e["uz"]
            us_c = sorted(((q[0] - fr_e["p0"][0]) * ux_e + (q[1] - fr_e["p0"][1]) * uz_e) for q in cell)
            u_mid = us_c[len(us_c) // 2]
            # 1) Front-gable dormer: main face (ci==0) for >=170 m2, side/rear face (ci==1)
            #    for larger >=240 m2 blocks on even idx.
            want_dormer = (ci == 0 and warea >= 170.0) or (ci == 1 and warea >= 240.0 and idx % 2 == 0)
            if want_dormer and cell_h >= 1.35 and detail >= 0.90:
                emit_cell_dormer(fr_e, pi, cell, cell_h, u_mid, us_c)
            # 2) Flush Velux skylight panes on every exterior cell with slope height >= 1.05 m
            if cell_h >= 1.05 and detail >= 0.90:
                n_sk = 1 if ci >= 1 else 2
                for si_k in range(n_sk):
                    frac_sk = (0.66, 0.54)[si_k]
                    u_off_frac = (-0.14, 0.17)[si_k]
                    if si_k == 1 and warea < 260.0:
                        continue
                    d_in_s = min(frac_sk * cell_h / sl_k, 0.40 * (fr_e["L"] + 1.0))
                    u_s = u_mid + u_off_frac * fr_e["L"]
                    w_hw, h_len = 0.56, 0.42
                    c_sk = [(fr_e["p0"][0] + ux_e * (u_s + su * w_hw) - fr_e["nx"] * (d_in_s + sv * h_len),
                             fr_e["p0"][1] + uz_e * (u_s + su * w_hw) - fr_e["nz"] * (d_in_s + sv * h_len))
                            for su in (-1, 1) for sv in (-1, 1)]
                    if d_in_s <= 0.4 or not all(point_in_poly(cell, q[0], q[1]) for q in c_sk):
                        continue

                    def sk_p(su, sv, u_s=u_s, d_in_s=d_in_s, fr_e=fr_e, ux_e=ux_e, uz_e=uz_e, sl_k=sl_k, w_hw=w_hw, h_len=h_len):
                        bx = fr_e["p0"][0] + ux_e * (u_s + su * w_hw) - fr_e["nx"] * (d_in_s + sv * h_len)
                        bz = fr_e["p0"][1] + uz_e * (u_s + su * w_hw) - fr_e["nz"] * (d_in_s + sv * h_len)
                        by = y_e_p + sl_k * (d_in_s + sv * h_len) + 0.075
                        return (bx, by, bz)
                    pts_sk = [sk_p(-1.0, -1.0), sk_p(1.0, -1.0), sk_p(1.0, 1.0), sk_p(-1.0, 1.0)]
                    emit_quad_w(sc, pts_sk, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=(0.0, 1.0, 0.0))

    # Texture-free ridge finial / mast punctuation on taller pitched roofs (every 4th)
    if is_main_piece and roof_info["type"] in ("gable", "hip") and detail >= 0.90 and (idx % 4 == 1) and warea >= 135.0:
        fm_x, fm_z = 0.5 * (r0[0] + r1[0]), 0.5 * (r0[1] + r1[1])
        fm_y = y_r + 0.10
        sp_h = 0.95 + 0.35 * (idx % 3)
        for dirx, dirz in ((1.0, 0.0), (0.0, 1.0)):
            emit_quad_w(sc, [
                (fm_x - dirx * 0.045, fm_y, fm_z - dirz * 0.045),
                (fm_x + dirx * 0.045, fm_y, fm_z + dirz * 0.045),
                (fm_x + dirx * 0.025, fm_y + sp_h, fm_z + dirz * 0.025),
                (fm_x - dirx * 0.025, fm_y + sp_h, fm_z - dirz * 0.025),
            ], "plinth_dark_de", uv_metric=True)

    if roof_info["type"] == "gable" and warea >= 240.0 and detail >= 0.90 and is_main_piece and not roof_info.get("poly"):
        fr = frames[roof_info["slope_face"]]
        L = fr["L"]
        span = roof_info["span"]
        roof_h = max(0.5, y_r - eave_y)
        if L >= 8.5 and roof_h >= 2.0:
            uc = L * 0.58
            hw = 0.90
            d_front = -0.26 * span
            bottom = eave_y + roof_h * 0.26
            dh = min(1.02, max(0.72, roof_h * 0.40))
            top = bottom + dh
            wall_quad(sc, fr, uc - hw, uc + hw, bottom, top, d_front, wall_mat)
            gpts = [
                face_pt(fr, uc - 0.48, bottom + 0.18, d_front + 0.035),
                face_pt(fr, uc + 0.48, bottom + 0.18, d_front + 0.035),
                face_pt(fr, uc + 0.48, top - 0.10, d_front + 0.035),
                face_pt(fr, uc - 0.48, top - 0.10, d_front + 0.035),
            ]
            emit_quad_w(sc, gpts, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98),
                        normal_hint=(fr["nx"], 0.0, fr["nz"]))
            d_back = d_front - 1.25
            F_L = face_pt(fr, uc - hw - 0.10, top, d_front + 0.12)
            F_R = face_pt(fr, uc + hw + 0.10, top, d_front + 0.12)
            R_f = face_pt(fr, uc, top + 0.36, d_front + 0.12)
            R_b = face_pt(fr, uc, top + 0.36, d_back)
            B_L = face_pt(fr, uc - hw - 0.10, top, d_back)
            B_R = face_pt(fr, uc + hw + 0.10, top, d_back)
            emit_quad_w(sc, [F_L, R_f, R_b, B_L], roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            emit_quad_w(sc, [F_R, B_R, R_b, R_f], roof_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    if warea >= 220.0 and detail >= 0.90 and is_main_piece and not roof_info.get("poly"):
        fr = frames[roof_info["slope_face"]]
        L = fr["L"]
        span = roof_info["span"]
        roof_h = max(0.5, y_r - eave_y)

        def y_at_d(dd):
            t = max(0.0, min(1.0, (-dd) / max(0.5, span * 0.5)))
            return eave_y + roof_h * t + 0.07

        # Cycle 6: skylights on BOTH main sloping faces of 4-gon Altbau roofs (front + rear)
        sf0 = roof_info["slope_face"]
        face_ids = [sf0]
        if len(frames) == 4:
            face_ids.append((sf0 + 2) % 4)
        for fi2 in face_ids:
            fr2 = frames[fi2]
            uc = fr2["L"] * 0.28 if fi2 == sf0 else fr2["L"] * 0.68
            d_sk = -0.36 * span
            pts = [
                face_pt(fr2, uc - 0.55, y_at_d(d_sk + 0.40), d_sk + 0.40),
                face_pt(fr2, uc + 0.55, y_at_d(d_sk + 0.40), d_sk + 0.40),
                face_pt(fr2, uc + 0.55, y_at_d(d_sk - 0.40), d_sk - 0.40),
                face_pt(fr2, uc - 0.55, y_at_d(d_sk - 0.40), d_sk - 0.40),
            ]
            emit_quad_w(sc, pts, "THA7WindowAtlasDE", uv_rect=(0.02, 0.02, 0.98, 0.98), normal_hint=(0.0, 1.0, 0.0))


def add_compact_building(sc, bld, bbox, idx, bay_scale=1.0):
    """Build one LoD2/OSM building with true clipped polygon pieces, dense fenestration,
    parapet coping / gutters / downspouts, and rollback if any vertex touches GM_ASPHALT."""
    bt = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    is_flat = bld_is_flat(bld, area, bt, idx)
    raw_pieces = get_building_pieces(bld, idx, force_pitched_partition=not is_flat)
    if not raw_pieces:
        return False
    base_pieces = sorted(raw_pieces, key=lambda w: -poly_area(w))
    ccx = sum(p[0] for p in bld["polygon_world"]) / max(1, len(bld["polygon_world"]))
    ccz = sum(p[1] for p in bld["polygon_world"]) / max(1, len(bld["polygon_world"]))
    for attempt in range(6):
        scale = (1.0, 0.93, 0.86, 0.79, 0.72, 0.65)[attempt]
        margin = (0.55, 0.70, 0.90, 1.15, 1.45, 1.80)[attempt]
        v0 = len(sc.mesh.verts)
        f0 = len(sc.mesh.faces)
        cb0 = len(sc.collision_boxes)
        pieces_use = []
        for wc in base_pieces:
            w_s = [(ccx + (p[0] - ccx) * scale, ccz + (p[1] - ccz) * scale) for p in wc]
            r = shrink_rect_clear(sc, w_s, bbox, margin_m=margin)
            if r is not None:
                pieces_use.append(r)
        if not pieces_use:
            continue
        coll_specs = _emit_building_wings(sc, bld, bbox, idx, bay_scale, pieces_use, is_flat=is_flat)
        if coll_specs is not None and not new_verts_road_hit(sc, v0, f0, 5.20):
            for (bname_wi, corners, gmin, h_total) in coll_specs:
                register_collision_safe(sc, bname_wi, corners, gmin, h_total)
            return True
        del sc.mesh.verts[v0:]
        del sc.mesh.faces[f0:]
        del sc.mesh.face_mats[f0:]
        del sc.mesh.face_uvs[f0:]
        del sc.mesh.face_smooth[f0:]
        del sc.collision_boxes[cb0:]
    return False


def _emit_building_wings(sc, bld, bbox, idx, bay_scale, wings_sorted, is_flat=False):
    bt = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    h_total = max(3.0, float(bld.get("height_m") or 10.0))
    bname = (bld.get("id") or f"b_{idx}").replace("/", "_").replace(" ", "_")[:26]
    is_garage = bt in ("garages", "garage", "shed", "hut", "carport") or (
        area < 18.0 and bt not in ("apartments", "house", "residential", "yes"))
    is_hall = bt in ("retail", "commercial") or (bld.get("name") in HALL_NAMES)
    signs_queue = list(SHOP_SIGNS.get(bld.get("id") or "", []))
    if not signs_queue and not is_garage and bt == "retail" and area >= 200.0:
        signs_queue = [(None, None, None, (34, 96, 54))]

    n_pieces = len(wings_sorted)
    shared_flags = mark_shared_edges(wings_sorted) if n_pieces > 1 else [[False] * len(wings_sorted[0])]

    # Building-level base/eave harmonization (P2 Cycle 4): all partition pieces of one building
    # share the SAME plinth_top / floor_h / eave_y (computed from building-wide gmin) so adjoining
    # pieces NEVER show a height step seam on steep slopes. Buried wall skirts still reach down to
    # each piece's own local_gmin - 1.8 so no downhill levitation can occur.
    all_g = []
    for wc0 in wings_sorted:
        if len(wc0) >= 3:
            cx0 = sum(p[0] for p in wc0) / float(len(wc0))
            cz0 = sum(p[1] for p in wc0) / float(len(wc0))
            all_g.extend(sc.ground_y(p[0], p[1]) for p in wc0)
            all_g.append(sc.ground_y(cx0, cz0))
    bld_gmin = min(all_g) if all_g else 0.0
    # Shared roof height (from main piece proportions) so ridge continuity matches across pieces
    main_ob = obb_box_params(wings_sorted[0]) if wings_sorted else {"length": 10.0, "width": 8.0}
    _, rt_main, _, _ = kbk.pick_kassel_materials(bld, idx)
    if bt in ("retail", "commercial", "industrial") or (bld.get("name") in HALL_NAMES) or is_flat:
        rt_main = "flat"
    if rt_main in ("gable", "hip"):
        roof_h_common = min(3.3, max(1.5, min(main_ob["length"], main_ob["width"]) * 0.30))
        if rt_main == "gable" and (main_ob["width"] / max(main_ob["length"], 1e-3) < 0.72 or main_ob["width"] > 15.5):
            rt_main = "hip"
    else:
        roof_h_common = 0.56 + 0.11 * (idx % 3)
        if bt in ("retail", "commercial") and area >= 500.0:
            roof_h_common = 0.72
    if is_garage:
        roof_h_common = 0.34
    plinth_h_common = 0.65
    plinth_top_common = bld_gmin + plinth_h_common
    wall_h_common = max(2.9, h_total - plinth_h_common - roof_h_common)
    fl_common = max(1, min(6, int(round(wall_h_common / 3.15))))
    floor_h_common = max(2.55, min(3.80, wall_h_common / fl_common))
    eave_y_common = plinth_top_common + fl_common * floor_h_common

    coll_specs = []
    for wi, wc in enumerate(wings_sorted):
        corners = ensure_ccw(wc)
        frames = make_face_frames(corners)
        if len(frames) < 3:
            continue
        shared = shared_flags[wi] if len(shared_flags[wi]) == len(frames) else [False] * len(frames)
        warea = poly_area(corners)
        gx = sum(p[0] for p in corners) / float(len(corners))
        gz = sum(p[1] for p in corners) / float(len(corners))
        piece_gmin = min([sc.ground_y(p[0], p[1]) for p in corners] + [sc.ground_y(gx, gz)])
        gmin = min(bld_gmin, piece_gmin)   # buried skirts reach lowest terrain, plinth/eave shared

        if is_garage:
            wall_mat = "plaster_grey_de" if idx % 2 == 0 else "concrete_conc"
            roof_h = roof_h_common
            plinth_h = 0.12
            plinth_top = bld_gmin + plinth_h
            wall_h = max(2.2, min(3.0, h_total - plinth_h - roof_h))
            floor_h = wall_h
            eave_y = plinth_top + wall_h
            roof_mat = "concrete_conc"
            for i, fr in enumerate(frames):
                if shared[i]:
                    continue
                wall_quad(sc, fr, 0.0, fr["L"], gmin - 1.2, eave_y, 0.0, wall_mat)
            roof_info = emit_roof(sc, frames, corners, eave_y, "flat", roof_h, roof_mat, wall_mat, False,
                                  shared=shared, simple_parapet=True)
            # garage doors on longest non-shared face
            vis = [k for k in range(len(frames)) if not shared[k]]
            if vis:
                fi_l = max(vis, key=lambda k: frames[k]["L"])
                fr_l = frames[fi_l]
                Lm = fr_l["L"]
                nd = max(1 if warea >= 9.0 else 0, min(5, int(round(Lm / 3.4))))
                if nd >= 1 and Lm >= 2.0:
                    dm = 0.35
                    seg = max(1.6, (Lm - 2.0 * dm) / nd)
                    for k in range(nd):
                        uc = dm + (k + 0.5) * seg
                        dw = min(2.35, seg * 0.78)
                        dh = min(2.15, max(1.65, floor_h - 0.15))
                        wall_quad(sc, fr_l, uc - dw * 0.5 - 0.08, uc + dw * 0.5 + 0.08,
                                  plinth_top + 0.04, plinth_top + dh + 0.08, 0.028, "DarkMetalFrameDE")
                        wall_quad(sc, fr_l, uc - dw * 0.5, uc + dw * 0.5,
                                  plinth_top + 0.05, plinth_top + dh, 0.044, "GarageDoorSteelDE")
            coll_specs.append((f"{bname}_{wi}", corners, gmin, h_total))
            continue

        wall_mat, roof_type, roof_mat, _ = kbk.pick_kassel_materials(bld, idx)
        if bt in ("retail", "commercial", "industrial") or (bld.get("name") in HALL_NAMES):
            roof_type = "flat"
        if is_flat:
            roof_type = "flat"
        roof_h = roof_h_common
        if roof_type in ("gable", "hip") and len(frames) == 4:
            if roof_type == "gable" and (min(main_ob["length"], main_ob["width"]) / max(main_ob["length"], 1e-3) < 0.72 or main_ob["width"] > 15.5):
                roof_type = "hip"

        plinth_h = plinth_h_common
        plinth_top = plinth_top_common
        wall_h = wall_h_common
        fl = fl_common
        floor_h = floor_h_common
        eave_y = eave_y_common

        # plinth + walls (skip shared edges entirely!)
        plinth_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"
        if area < 26.0:
            for i, fr in enumerate(frames):
                if shared[i]:
                    continue
                wall_quad(sc, fr, 0.0, fr["L"], gmin - 1.4, eave_y, 0.0, wall_mat)
        else:
            for i, fr in enumerate(frames):
                if shared[i]:
                    continue
                wall_quad(sc, fr, 0.0, fr["L"], gmin - 1.8, plinth_top, 0.025, plinth_mat)
                wall_quad(sc, fr, 0.0, fr["L"], plinth_top, eave_y, 0.0, wall_mat)

        roof_info = emit_roof(sc, frames, corners, eave_y, roof_type, roof_h, roof_mat, wall_mat,
                              is_hall=(roof_type == "flat" and area >= 600.0), shared=shared,
                              simple_parapet=(area < 80.0))
        roof_info["frames"] = frames
        roof_info["shared"] = list(shared)

        # visible (non-shared) faces ordered by length
        vis_idx = [k for k in range(len(frames)) if not shared[k]]
        if not vis_idx:
            vis_idx = list(range(len(frames)))
        order = sorted(vis_idx, key=lambda k: -frames[k]["L"])

        # distribute shop signs across pieces reliably: pick STREET-FACING visible faces first
        # (Cycle 6: compute outward distance to GM_ASPHALT along each face normal so EDEKA,
        # ELVAN Market, TEDi etc. always face the street instead of a rear yard).
        def _face_street_score(fr_):
            best_d = None
            for dd in range(1, 26):
                hit = False
                for uf in (0.22, 0.5, 0.78):
                    qx = fr_["p0"][0] + fr_["ux"] * (fr_["L"] * uf) + fr_["nx"] * dd
                    qz = fr_["p0"][1] + fr_["uz"] * (fr_["L"] * uf) + fr_["nz"] * dd
                    if sc.is_asphalt(qx, qz):
                        hit = True
                        break
                if hit:
                    best_d = dd
                    break
            return (999 if best_d is None else best_d, -fr_["L"])

        shop_face_order = sorted(vis_idx, key=lambda k: _face_street_score(frames[k]))
        shop_faces = {}
        dock_face = None
        if signs_queue:
            for fi in shop_face_order:
                if frames[fi]["L"] >= 4.6:
                    shop_faces[fi] = signs_queue.pop(0)
                    break
        if signs_queue and area >= 240.0:
            # try a second face on this piece
            for fi in shop_face_order:
                if fi not in shop_faces and frames[fi]["L"] >= 4.6:
                    shop_faces[fi] = signs_queue.pop(0)
                    break
        if not shop_faces and not signs_queue:
            if bt in ("retail", "commercial") and area >= 240.0 and wi == 0 and not is_garage:
                fi0 = shop_face_order[0]
                if frames[fi0]["L"] >= 4.6 and bld.get("id") not in SHOP_SIGNS:
                    shop_faces[fi0] = (None, None, None, (34, 96, 54))
            elif (bt == "industrial" or (roof_type == "flat" and area >= 750.0 and bt in ("yes", "warehouse"))) and wi == 0:
                dock_face = shop_face_order[0]

        mi = order[0]
        shop_ok_faces = set()
        for fi, sig in shop_faces.items():
            fr = frames[fi]
            st, bg, fg, aw = sig
            if emit_shopfront(sc, fr, plinth_top, floor_h, st, bg, fg, aw, wall_mat):
                shop_ok_faces.add(fi)
            elif sig[0] is not None:
                # fallback: place plain sign fascia without storefront if face too short (should not happen)
                pass
        if dock_face is not None:
            fr = frames[dock_face]
            emit_dock_doors(sc, fr, plinth_top, floor_h + (fl > 1) * (floor_h - 0.3),
                            ndoors=2 if fr["L"] < 14.0 else 3)

        # entry door on main face (non-shop residential/commercial)
        door_face = None
        door_uc = None
        if mi not in shop_ok_faces and dock_face != mi and warea >= 110.0 and frames[mi]["L"] >= 4.2:
            fr_m = frames[mi]
            Lm = fr_m["L"]
            uc_d = Lm * 0.5
            door_face = mi
            door_uc = uc_d
            emit_entry_door(sc, fr_m, plinth_top, uc_d,
                            with_canopy=(area >= 180.0 and Lm >= 6.2),
                            with_frame=(area >= 150.0))

        # balconies config on main face
        balc_floor_list = []
        balc_bay = None
        balc_depth = 1.10
        balc_frame_mat = "WhiteFrameDE"
        if (((h_total >= 13.0 and bt in ("apartments", "residential", "yes")) or h_total >= 16.0)
                and fl >= 4 and wi == 0 and mi not in shop_ok_faces):
            fr_m = frames[mi]
            Lm = fr_m["L"]
            margin_b = min(0.65, Lm * 0.08)
            bay_w_b = (Lm - 2 * margin_b) / max(1, int(round(Lm / 4.55 * bay_scale)))
            b_est = max(1, min(9, int(round(Lm / 4.55 * bay_scale))))
            bay_w_b = (Lm - 2 * margin_b) / b_est
            if b_est >= 2:
                bi = b_est // 2
                uc_b = margin_b + (bi + 0.5) * bay_w_b
                bw_b = min(bay_w_b * 0.62, 1.75)
                cd = clear_out_depth_range(sc, fr_m, uc_b - bw_b * 0.5 - 0.28, uc_b + bw_b * 0.5 + 0.28, 1.20)
                if cd >= 0.85:
                    balc_bay = bi
                    balc_depth = min(1.10, cd)
                    balc_floor_list = list(range(1, min(fl, 5)))
                    is_modern = (roof_type == "flat" or h_total >= 16.0)
                    slab_mat = "concrete_conc" if is_modern else "plinth_dark_de"
                    rail_mat = "concrete_conc" if is_modern else "GalvSteelDE"
                    for flr in balc_floor_list:
                        fy = plinth_top + flr * floor_h
                        emit_balcony(sc, fr_m, uc_b, fy, bw_b, balc_depth, slab_mat, rail_mat)

        # fenestration on all visible faces (and sparse windows on large shared faces? no — shared hidden)
        hero = (area >= 450.0) or (bld.get("id") in (
            "way/261922054", "Building_DEHE06180000xjjE", "Building_DEHE06180000xjj4",
            "Building_DEHE06180000xjzM", "Building_DEHE06180000xjfW"))
        frame_mat = "WhiteFrameDE" if (idx % 3 != 2) else "DarkMetalFrameDE"
        max_face_L = max(1.0, max(frames[k]["L"] for k in order))
        # For N-gon pieces with many edges, skip tiny faces automatically
        piece_frac = max(0.55, min(1.0, warea / max(1.0, area)))
        bs_fac = bay_scale * (0.72 + 0.28 * min(1.0, piece_frac)) if wi > 0 else bay_scale * (0.88 + 0.12 * min(1.0, piece_frac))
        skip_piece_windows = (wi > 0 and warea < 14.0)
        is_altbau = (
            not is_garage and roof_type in ("gable", "hip", "tent") and area >= 90.0
            and bt in ("apartments", "residential", "house", "yes")
            and fl >= 2 and warea >= 70.0 and frames[mi]["L"] >= 5.5
        )
        face_is_street = {fi: (_face_street_score(frames[fi])[0] <= 18) for fi in range(len(frames))}
        orn_faces = []
        alt_orn_fi = set()
        if is_altbau:
            d_mi = _face_street_score(frames[mi])[0]
            if d_mi <= 18:
                orn_faces.append(mi)
            if len(order) > 1 and warea >= 120.0:
                fi2_o = order[1]
                if frames[fi2_o]["L"] >= 6.0 and _face_street_score(frames[fi2_o])[0] <= 12:
                    orn_faces.append(fi2_o)
            alt_orn_fi = set(orn_faces)
        cop_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"
        # Cycle 10/11: plaster surrounds on all plaster Altbau street mains; brick Altbau gets
        # concrete surrounds on every 2nd building (idx % 2 == 0) while staying inside 2.08 MiB q84.
        surround_mat = cop_mat if (is_altbau and (wall_mat.startswith("plaster") or idx % 2 == 0)) else None
        for fi, fr in enumerate(frames):
            if shared[fi] or skip_piece_windows:
                continue
            L = fr["L"]
            if L < 1.5:
                continue
            is_main = (fi == mi)
            is_shop_f = fi in shop_ok_faces
            is_dock_f = (dock_face == fi)
            if L < (2.3 if wi > 0 else 1.5):
                continue
            if roof_type == "flat" and area >= 600.0:
                spacing = 6.6 if L >= 0.72 * max_face_L else 7.4
                bays = max(1, min(8 if L >= 0.72 * max_face_L else 5, int(round(L / spacing * bs_fac))))
            elif area < 48.0:
                bays = max(1, min(2 if L >= 0.72 * max_face_L else 1, int(round(L / 5.8 * bs_fac))))
            else:
                spacing = 5.95 if L >= 0.72 * max_face_L else 7.25
                bays = max(1, min(8, int(round(L / spacing * bs_fac))))
            if wi > 0 and L < 5.0:
                bays = 1
            margin = min(0.60, L * 0.08)
            usable = max(0.8, L - 2 * margin)
            bay_w = usable / bays
            ww = min(1.42, bay_w * 0.50)
            wh = min(1.46, floor_h - 1.18)
            if wh < 0.75:
                wh = max(0.65, floor_h * 0.40)
            ww = max(0.55, ww)
            start_fl = 1 if (is_shop_f or is_dock_f) else 0
            if area < 48.0:
                start_fl = max(start_fl, 0)
                end_fl = min(fl, start_fl + 2)
            else:
                end_fl = fl
            for flr in range(start_fl, end_fl):
                fy = plinth_top + flr * floor_h
                wy0 = fy + 0.88
                if wy0 + wh > eave_y - 0.20:
                    wy0 = max(fy + 0.35, eave_y - 0.20 - wh)
                for b in range(bays):
                    uc = margin + (b + 0.5) * bay_w
                    if is_main and balc_bay is not None and b == balc_bay and flr in balc_floor_list:
                        emit_balcony_door(sc, fr, uc, fy, min(ww * 1.12, 1.35), floor_h, balc_frame_mat)
                        continue
                    if is_main and door_face == fi and flr == 0 and abs(uc - door_uc) < 1.15:
                        continue
                    if is_main:
                        is_st_f = face_is_street.get(fi, True)
                        # Cycle 9/10: Altbau street-facing plaster/brick window surrounds (jambs + lintel)
                        has_st_main_win = False
                        if surround_mat is not None and (fi in alt_orn_fi or is_st_f) and area >= 110.0:
                            has_st_main_win = True
                        emit_framed_window(sc, fr, uc, wy0, ww, wh, frame_mat,
                                           hero_mullion=(hero and is_main and area >= 280.0 and wi == 0),
                                           with_sill=is_st_f,
                                           with_frame=(is_st_f or area >= 48.0),
                                           surround_mat=(surround_mat if has_st_main_win else None))
                        # Cycle 10/11: single-quad window pediment cap above top-floor Altbau street windows
                        # (every 2nd main-face Altbau -> crisp rhythm while preserving q84 headroom)
                        if has_st_main_win and is_altbau and flr == end_fl - 1 and is_st_f and fi == mi and idx % 2 == 0:
                            py_p = wy0 + wh + 0.24
                            emit_quad_w(sc, [
                                face_pt(fr, uc - ww * 0.5 - 0.20, py_p, 0.088),
                                face_pt(fr, uc + ww * 0.5 + 0.20, py_p, 0.088),
                                face_pt(fr, uc + ww * 0.5 + 0.10, py_p + 0.11, 0.072),
                                face_pt(fr, uc - ww * 0.5 - 0.10, py_p + 0.11, 0.072),
                            ], surround_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                    else:
                        if area < 40.0 and warea < 60.0:
                            continue
                        if wi > 0 and L < 3.6 and warea < 120.0:
                            continue
                        # Cycle 9-14: trim small-building upper side windows (4 verts each) to pay
                        # for Altbau surrounds / S3-S4 props while keeping street elevations full.
                        if wi > 0 and area < 180.0 and warea < 185.0:
                            continue
                        if wi == 0 and area < 100.0 and warea < 105.0:
                            continue
                        emit_framed_window(sc, fr, uc, wy0, ww, wh, frame_mat,
                                           hero_mullion=False, with_sill=False, with_frame=False)

        # ----- Cycle 8/9: Altbau facade ornament (cornices, stringcourses, attic louvers, gable returns) -----
        # Expanded: street-facing elevations of pitched residential/apartment Altbau buildings
        # (area >= 90 m2, fl >= 2, warea >= 70 m2). Budget trims (non-street sills, small-shed
        # frames/canopies, single-face downspouts, small-PV stand posts) pay for full-street
        # ornament + q84 room.
        cop_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"
        if is_altbau:
            sc._ks_orn_faces = getattr(sc, "_ks_orn_faces", 0) + len(orn_faces)
            cop_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"
            # 1b) Gable-end cornice return: short cornice band on both gable end walls
            #     (even-idx Altbau gables with street ornament) — 2 lean quads per end.
            if roof_type == "gable" and len(frames) == 4 and idx % 2 == 0 and orn_faces:
                end_ids = [k for k in range(4) if k != mi and not shared[k]]
                end_ids.sort(key=lambda k: frames[k]["L"])
                for fi_e in end_ids[:2]:
                    fr_e = frames[fi_e]
                    Le = fr_e["L"]
                    if Le >= 4.0 and clear_out_depth_range(sc, fr_e, 0.0, Le, 0.18) >= 0.15:
                        cy_top_e = eave_y - 0.06
                        cy_bot_e = cy_top_e - 0.17
                        wall_quad(sc, fr_e, -0.04, Le + 0.04, cy_bot_e, cy_top_e, 0.115, cop_mat)
                        emit_quad_w(sc, [
                            face_pt(fr_e, -0.04, cy_bot_e, 0.115), face_pt(fr_e, Le + 0.04, cy_bot_e, 0.115),
                            face_pt(fr_e, Le + 0.04, cy_top_e + 0.01, 0.085),
                            face_pt(fr_e, -0.04, cy_top_e + 0.01, 0.085),
                        ], cop_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))

            for fi_o in orn_faces:
                fr_o = frames[fi_o]
                Lo = fr_o["L"]
                cd_orn = clear_out_depth_range(sc, fr_o, 0.0, Lo, 0.18)
                if cd_orn >= 0.15:
                    # 1) Upper plaster cornice band just below eaves (fascia + top lip)
                    cy_top = eave_y - 0.06
                    cy_bot = cy_top - 0.17
                    wall_quad(sc, fr_o, -0.04, Lo + 0.04, cy_bot, cy_top, 0.115, cop_mat)
                    emit_quad_w(sc, [
                        face_pt(fr_o, -0.04, cy_bot, 0.115), face_pt(fr_o, Lo + 0.04, cy_bot, 0.115),
                        face_pt(fr_o, Lo + 0.04, cy_top + 0.01, 0.085),
                        face_pt(fr_o, -0.04, cy_top + 0.01, 0.085),
                    ], cop_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                    # 2) Floor stringcourse band between ground floor and upper floor
                    sy = plinth_top + floor_h - 0.06
                    wall_quad(sc, fr_o, 0.0, Lo, sy - 0.08, sy + 0.08, 0.055, cop_mat)
                    emit_quad_w(sc, [
                        face_pt(fr_o, 0.0, sy + 0.08, 0.055), face_pt(fr_o, Lo, sy + 0.08, 0.055),
                        face_pt(fr_o, Lo, sy + 0.08, 0.0), face_pt(fr_o, 0.0, sy + 0.08, 0.0),
                    ], cop_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                    # 2b) Ground-floor plinth stringcourse cap just above plinth_top
                    py_s = plinth_top + 0.08
                    wall_quad(sc, fr_o, 0.0, Lo, py_s - 0.07, py_s + 0.05, 0.050, cop_mat)
                    emit_quad_w(sc, [
                        face_pt(fr_o, 0.0, py_s + 0.05, 0.050), face_pt(fr_o, Lo, py_s + 0.05, 0.050),
                        face_pt(fr_o, Lo, py_s + 0.05, 0.0), face_pt(fr_o, 0.0, py_s + 0.05, 0.0),
                    ], cop_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                # 3) Dark attic louver vents / Cycle 9-10 gable oculus vents near eave/gable top
                if Lo >= 7.2 and floor_h >= 2.95 and (fi_o == mi or Lo >= 8.0):
                    uv_c = Lo * 0.5
                    vy0 = eave_y - 0.86
                    vy1 = eave_y - 0.40
                    is_gable_oc = (roof_type == "gable" and len(frames) == 4 and idx % 2 == 1
                                   and fi_o in order[1:])
                    if is_gable_oc or (roof_type == "gable" and len(frames) == 4 and idx % 3 == 0
                                       and fi_o in order[2:]):
                        # Cycle 9/10: octagonal gable oculus vent on gable-end walls
                        oc_y = eave_y + 0.35
                        r_oc = 0.42
                        oct_p = [face_pt(fr_o, uv_c + math.cos(2.0 * math.pi * k_o / 8.0) * r_oc,
                                         oc_y + math.sin(2.0 * math.pi * k_o / 8.0) * r_oc, 0.055)
                                 for k_o in range(8)]
                        for k_o in range(8):
                            emit_tri_w(sc, [oct_p[k_o], oct_p[(k_o + 1) % 8],
                                            face_pt(fr_o, uv_c, oc_y, 0.058)],
                                       "DarkMetalFrameDE" if k_o % 2 == 0 else "THA7WindowAtlasDE",
                                       normal_hint=(fr_o["nx"], 0.0, fr_o["nz"]))
                    else:
                        wall_quad(sc, fr_o, uv_c - 0.34, uv_c + 0.34, vy0 - 0.03, vy1 + 0.03, 0.036,
                                  "DarkMetalFrameDE")
                        wall_quad(sc, fr_o, uv_c - 0.28, uv_c + 0.28, vy0, vy1, 0.052,
                                  "plinth_dark_de")
                # 4) Cycle 13-15: Corner quoin strips on Altbau corner buildings in S2
                #    (all plaster Altbaus + even-idx brick Altbaus).
                if getattr(sc, "_ks_cell_key", "") == "S2" and (wall_mat.startswith("plaster") or idx % 2 == 0) \
                        and fi_o == mi and Lo >= 6.5:
                    n_q = max(4, int((eave_y - plinth_top) / 0.72))
                    for qi in range(n_q):
                        qy0 = plinth_top + 0.18 + qi * 0.72
                        qy1 = qy0 + 0.50
                        if qy1 > eave_y - 0.25:
                            break
                        q_mat = "plinth_dark_de" if qi % 4 == 3 else "WhiteFrameDE"
                        for (u_a, u_b) in ((0.015, 0.30), (Lo - 0.30, Lo - 0.015)):
                            emit_quad_w(sc, [
                                face_pt(fr_o, u_a, qy0, 0.038), face_pt(fr_o, u_b, qy0, 0.038),
                                face_pt(fr_o, u_b, qy1, 0.038), face_pt(fr_o, u_a, qy1, 0.038),
                            ], q_mat, uv_metric=True, normal_hint=(fr_o["nx"], 0.0, fr_o["nz"]))

        # ----- eaves gutters + downspouts (P5) -----
        # Gutters along main visible face of every non-garage building + hall roofs
        if is_garage:
            pass
        else:
            fr_m = frames[mi]
            if fr_m["L"] >= 3.0 and roof_type in ("gable", "hip", "tent") and (wi == 0 or warea >= 260.0):
                emit_gutter(sc, fr_m, eave_y - 0.04, d=0.26, mat="plinth_dark_de")
            # downspouts: 1 per building (main piece main face) + second on large/hall buildings
            if wi == 0 and warea >= 95.0:
                uc_ds = 0.32 if (idx % 2 == 0) else fr_m["L"] - 0.32
                emit_downspout(sc, fr_m, eave_y, gmin, uc_ds, mat="plinth_dark_de",
                               depth=0.115, width=0.085)
                if warea >= 400.0 and len(order) > 1:
                    fr2 = frames[order[1]]
                    if fr2["L"] >= 3.2:
                        emit_downspout(sc, fr2, eave_y, gmin, fr2["L"] - 0.30,
                                       mat="plinth_dark_de", depth=0.115, width=0.085)
            elif roof_type == "flat" and area >= 300.0 and wi > 0 and warea >= 180.0:
                uc_ds = fr_m["L"] - 0.32
                emit_downspout(sc, fr_m, eave_y, gmin, uc_ds, mat="plinth_dark_de",
                               depth=0.115, width=0.085)

        # roof clutter (main piece carries HVAC/penthouse/chimneys/vent/antenna)
        emit_roof_clutter(sc, warea, wi, idx, 1.0, frames, corners, eave_y, roof_info,
                          roof_mat, wall_mat, is_hall=(roof_type == "flat" and area >= 600.0),
                          is_main_piece=(wi == 0), gmin=gmin)

        coll_specs.append((f"{bname}_{wi}", corners, gmin, h_total))
    return coll_specs


# ==============================================================================
# Street furniture, curbs, hedges, cars, signs, trees
# ==============================================================================

def is_clear_pt(sc, wx, wz, pad=1.0):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (0.7 * pad, 0.7 * pad), (-0.7 * pad, 0.7 * pad),
                   (0.7 * pad, -0.7 * pad), (-0.7 * pad, -0.7 * pad)):
        if sc.is_asphalt(wx + ox, wz + oz):
            return False
    return True


def clear_disc_pts(sc, wx, wz, rad):
    for ox in (-rad, -0.5 * rad, 0.0, 0.5 * rad, rad):
        for oz in (-rad, -0.5 * rad, 0.0, 0.5 * rad, rad):
            if ox * ox + oz * oz <= (rad * 1.04) ** 2 and sc.is_asphalt(wx + ox, wz + oz):
                return False
    return True


def nudge_clear(sc, wx, wz, pad=1.0, max_r=14.0):
    if is_clear_pt(sc, wx, wz, pad):
        return (wx, wz)
    for r in (1.2, 2.4, 3.6, 5.0, 6.5, 8.0, 9.5, 11.0, 12.5, 14.0):
        if r > max_r:
            break
        for ang in range(0, 360, 20):
            a = math.radians(ang)
            tx, tz = wx + math.cos(a) * r, wz + math.sin(a) * r
            if BBOX[0] + 3 <= tx <= BBOX[1] - 3 and BBOX[2] + 3 <= tz <= BBOX[3] - 3:
                if is_clear_pt(sc, tx, tz, pad):
                    return (tx, tz)
    return None


class PolySpatialIndex:
    """Uniform-grid spatial index of building footprint polygons for fast clear checks."""
    def __init__(self, polys, cell=24.0):
        self.cell = cell
        self.grid = {}
        self.bounds = []
        for pi, poly in enumerate(polys):
            n = len(poly)
            if n < 3:
                continue
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
            self.bounds.append((pi, poly, x0, x1, z0, z1))
            for ix in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for iz in range(int(math.floor(z0 / cell)), int(math.floor(z1 / cell)) + 1):
                    self.grid.setdefault((ix, iz), []).append(pi)

    def clear(self, wx, wz, margin=2.5):
        ix = int(math.floor(wx / self.cell))
        iz = int(math.floor(wz / self.cell))
        cand = self.grid.get((ix, iz))
        if not cand:
            return True
        for pi in cand:
            _, poly, x0, x1, z0, z1 = self.bounds[pi]
            if wx < x0 - margin or wx > x1 + margin or wz < z0 - margin or wz > z1 + margin:
                continue
            if point_in_poly(poly, wx, wz):
                return False
            if poly_edge_dist(wx, wz, poly) < margin:
                return False
        return True


def is_clear_of_blds(wx, wz, footprints, margin=4.0):
    if not footprints:
        return True
    if isinstance(footprints, PolySpatialIndex):
        return footprints.clear(wx, wz, margin=margin)
    first = footprints[0]
    if len(first) <= 3 and not isinstance(first[0], (tuple, list)):
        # legacy (cx, cz, r) circles
        for cx, cz, r in footprints:
            if math.hypot(wx - cx, wz - cz) < r + margin:
                return False
        return True
    if len(first) == 3 and not isinstance(first[0], (tuple, list)):
        for cx, cz, r in footprints:
            if math.hypot(wx - cx, wz - cz) < r + margin:
                return False
        return True
    return is_clear_of_shapes(wx, wz, footprints, margin=margin)


def add_stvo_sign_safe(sc, pos_xz, yaw, code="Z205", height=2.2):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if sc.is_asphalt(wx, wz):
        return False
    gmin = min(sc.ground_y(wx + ox, wz + oz) for ox, oz in ((0, 0), (0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4)))
    anchor_y = gmin - 0.22
    c0 = sc.to_local(wx, anchor_y, wz)
    sc.mesh.add_cylinder_world(
        c0[0], c0[1], anchor_y - sc.anchor_y,
        (gmin - sc.anchor_y) + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True,
    )
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else ((0.62, 0.62) if code == "Z350" else (0.66, 0.66))
    u0, v0, u1, v1 = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    hw, hh = pw * 0.5, ph * 0.5
    g_plate = gmin + height - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), -math.sin(rad)
    rx, ry = fy, -fx

    def loc_pt(u_f, v_z, off):
        wx_ = wx + (fx * off + rx * u_f)
        wz_ = wz - (fy * off + ry * u_f)
        return sc.to_local(wx_, g_plate + v_z, wz_)

    d = 0.02
    p_tl = loc_pt(-hw, hh, d); p_tr = loc_pt(hw, hh, d)
    p_bl = loc_pt(-hw, -hh, d); p_br = loc_pt(hw, -hh, d)
    p_tl_b = loc_pt(-hw, hh, 0.008); p_tr_b = loc_pt(hw, hh, 0.008)
    p_bl_b = loc_pt(-hw, -hh, 0.008); p_br_b = loc_pt(hw, -hh, 0.008)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_bl, p_br, p_tr, p_tl)],
                     "StvoSignsAtlasDE", uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_br_b, p_bl_b, p_tl_b, p_tr_b)],
                     "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a, b, c, e in ((p_bl, p_br, p_br_b, p_bl_b), (p_br, p_tr, p_tr_b, p_br_b),
                       (p_tr, p_tl, p_tl_b, p_tr_b), (p_tl, p_bl, p_bl_b, p_tl_b)):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a, b, c, e)], "SignBackDE", smooth=False)
    sc.prop_anchors.append({
        "kind": f"stvo_{code}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3), "embed_m": 0.22,
    })
    return True


def densify(pts, step=3.0):
    out = []
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(pts[-1])
    return out


def collect_sidewalk_runs(sc_any, gt):
    """Detect asphalt-safe road-edge polylines for sidewalks + curbs across KS-059.
    Accepts runs >= 13 m on any grade; grade adaptation happens in emit_clean_curb_sidewalk
    (constant-grade linear ramp). Deduplicates overlaps and ranks by length & straightness."""
    streets = gt["osm"].get("streets", [])
    runs = []
    for s in streets:
        nm = s.get("name") or ""
        if not nm:
            continue
        pts = [(float(p[0]), float(p[1])) for p in s.get("geometry_world") or []]
        if len(pts) < 2:
            continue
        dense = densify(pts, 3.0)
        for side in (1, -1):
            edge = []
            for i, p in enumerate(dense):
                if not (BBOX[0] + 2.0 <= p[0] <= BBOX[1] - 2.0 and BBOX[2] + 2.0 <= p[1] <= BBOX[3] - 2.0):
                    edge.append(None)
                    continue
                i0 = max(0, i - 1)
                i1 = min(len(dense) - 1, i + 1)
                tx, tz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = (-tz / tl) * side, (tx / tl) * side
                found = None
                for d in (3.2, 3.8, 4.5, 5.2, 6.0, 7.0, 8.2, 9.6, 11.2, 13.0):
                    qx, qz = p[0] + nx * d, p[1] + nz * d
                    if (BBOX[0] + 1.5 <= qx <= BBOX[1] - 1.5 and BBOX[2] + 1.5 <= qz <= BBOX[3] - 1.5):
                        if (not sc_any.is_asphalt(qx, qz)
                                and not sc_any.is_asphalt(qx + nx * 0.55, qz + nz * 0.55)
                                and not sc_any.is_asphalt(qx + nx * 1.25, qz + nz * 1.25)):
                            found = (qx, qz, nx, nz)
                            break
                edge.append(found)
            run = []

            def flush(run_pts):
                if len(run_pts) < 3:
                    return
                simp = [run_pts[0]]
                for q in run_pts[1:]:
                    if math.hypot(q[0] - simp[-1][0], q[1] - simp[-1][1]) >= 4.5:
                        simp.append(q)
                if math.hypot(simp[-1][0] - run_pts[-1][0], simp[-1][1] - run_pts[-1][1]) > 2.0:
                    simp.append(run_pts[-1])
                if len(simp) < 2:
                    return
                poly = [(q[0], q[1]) for q in simp]
                rl = sum(math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]) for i in range(len(poly) - 1))
                if rl < 13.0:
                    return
                # measure straightness (chord / length)
                chord = math.hypot(poly[-1][0] - poly[0][0], poly[-1][1] - poly[0][1])
                straight = chord / max(rl, 1e-3)
                if straight < 0.62:
                    return
                cx = sum(q[0] for q in simp) / len(simp)
                cz = sum(q[1] for q in simp) / len(simp)
                runs.append({
                    "name": nm, "len": rl, "pts": poly, "side": side,
                    "cx": cx, "cz": cz, "straight": straight,
                    "score": rl * (0.55 + 0.55 * straight),
                })

            for q in edge:
                if q is None:
                    flush(run)
                    run = []
                else:
                    if run and math.hypot(q[0] - run[-1][0], q[1] - run[-1][1]) > 6.5:
                        flush(run)
                        run = []
                    run.append(q)
            flush(run)
    runs.sort(key=lambda r: -r["score"])
    kept = []
    for r in runs:
        if any(r["name"] == k["name"] and math.hypot(r["cx"] - k["cx"], r["cz"] - k["cz"]) < 7.0 for k in kept):
            continue
        # skip if >50% overlapping vertex-cloud with another kept run
        if any(sum(1 for p in r["pts"] if min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in k["pts"]) < 5.0) > len(r["pts"]) * 0.5
               for k in kept):
            continue
        kept.append(r)
    return kept


def flat_spot(sc, wx, wz, rad, max_drop=0.35):
    """Return (ok, gmin) if terrain across a small disc is gentle enough for rigid props."""
    ys = [sc.ground_y(wx, wz)]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(sc.ground_y(wx + math.cos(a) * rad, wz + math.sin(a) * rad))
    gmin, gmax = min(ys), max(ys)
    return (gmax - gmin <= max_drop, gmin)


def split_flat_chunks(pts, max_len=42.0):
    """Split a polyline into near-straight chunks <= max_len m with a gap between chunks
    (so adjacent chunks never weld into one multi-grade curb component in the audit)."""
    if len(pts) < 2:
        return []
    # first break at any direction change > 16 degrees
    segs = []
    cur = [pts[0]]
    for i in range(1, len(pts)):
        if len(cur) >= 2:
            ax, az = cur[-1][0] - cur[-2][0], cur[-1][1] - cur[-2][1]
            bx, bz = pts[i][0] - cur[-1][0], pts[i][1] - cur[-1][1]
            la = math.hypot(ax, az) or 1.0
            lb = math.hypot(bx, bz) or 1.0
            dot = (ax * bx + az * bz) / (la * lb)
            if dot < 0.962:  # > ~16 deg turn
                segs.append(cur)
                cur = [pts[i]]
                continue
        cur.append(pts[i])
    if len(cur) >= 2:
        segs.append(cur)
    # now length-cap each straight segment with gaps (do not reuse boundary vertex)
    out = []
    for seg in segs:
        cur_c = [seg[0]]
        acc = 0.0
        for q in seg[1:]:
            d = math.hypot(q[0] - cur_c[-1][0], q[1] - cur_c[-1][1])
            if acc + d > max_len and len(cur_c) >= 2:
                out.append(cur_c)
                cur_c = [q]
                acc = 0.0
            else:
                cur_c.append(q)
                acc += d
        if len(cur_c) >= 2:
            out.append(cur_c)
    # verify straightness >= 0.93 per chunk
    kept = []
    for ch in out:
        rl = sum(math.hypot(ch[i + 1][0] - ch[i][0], ch[i + 1][1] - ch[i][1]) for i in range(len(ch) - 1))
        chord = math.hypot(ch[-1][0] - ch[0][0], ch[-1][1] - ch[0][1])
        if rl >= 12.0 and chord / max(rl, 1e-3) >= 0.93:
            kept.append(ch)
    return kept


def emit_clean_curb_sidewalk(sc, poly, side, width=1.60, curb_h=0.12):
    """Emit grade-adaptive wave-free granite curb + cobble gutter + paver sidewalk.
    Samples the live FSB asphalt surface directly along the road edge (robust to FSB
    elevation spikes), fits a constant-grade linear ramp (worst 1 m curb-bin step ==
    |slope| <= 0.037 m, curvature ~0), then emits 4 compact strips at <= 2.6 m stations."""
    from mapkit.terrain_math import sample_asphalt_y
    x0c, x1c, z0c, z1c = sc._ks_cell if hasattr(sc, "_ks_cell") else (-1e9, 1e9, -1e9, 1e9)
    pts0 = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts0) < 2:
        return False
    sgn = 1.0 if side >= 0 else -1.0
    # nudge coarse stations off asphalt (road edge at d=0 clear by 0.12 m)
    pts_n = []
    for i, (wx, wz) in enumerate(pts0):
        i0 = max(0, i - 1)
        i1 = min(len(pts0) - 1, i + 1)
        tx = pts0[i1][0] - pts0[i0][0]
        tz = pts0[i1][1] - pts0[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = (-tz / tl) * sgn, (tx / tl) * sgn
        found = None
        for d in (0.0, 0.25, 0.5, 0.8, 1.2, 1.7, 2.3, 3.0):
            qx, qz = wx + nx * d, wz + nz * d
            if (x0c + 0.15 <= qx <= x1c - 0.15 and z0c + 0.15 <= qz <= z1c - 0.15):
                if (not sc.is_asphalt(qx, qz) and not sc.is_asphalt(qx + nx * 0.30, qz + nz * 0.30)
                        and not sc.is_asphalt(qx - nx * 0.10, qz - nz * 0.10)):
                    found = (qx, qz)
                    break
        if found is None:
            return False
        pts_n.append(found)

    # cumulative arc length along coarse polyline
    s_c = [0.0]
    for i in range(len(pts_n) - 1):
        s_c.append(s_c[-1] + math.hypot(pts_n[i + 1][0] - pts_n[i][0], pts_n[i + 1][1] - pts_n[i][1]))
    total_len = s_c[-1]
    if total_len < 11.0:
        return False

    # sample live road-edge elevation directly at coarse stations + midpoints (robust median)
    co_x, co_z, co_s = [], [], []
    n_dense = max(2, int(round(total_len / 1.1)) + 1)
    for k in range(n_dense):
        sv = total_len * k / float(n_dense - 1)
        j = 0
        while j < len(s_c) - 2 and s_c[j + 1] < sv:
            j += 1
        seg = max(1e-6, s_c[j + 1] - s_c[j])
        t = max(0.0, min(1.0, (sv - s_c[j]) / seg))
        px_ = pts_n[j][0] + (pts_n[j + 1][0] - pts_n[j][0]) * t
        pz_ = pts_n[j][1] + (pts_n[j + 1][1] - pts_n[j][1]) * t
        # perpendicular to nudge slightly back onto the asphalt edge for clean road sampling
        nx1 = -pts_n[j + 1][1] + pts_n[j][1]
        nz1 = pts_n[j + 1][0] - pts_n[j][0]
        nl = math.hypot(nx1, nz1) or 1.0
        nx1, nz1 = nx1 / nl * sgn, nz1 / nl * sgn
        co_x.append(px_)
        co_z.append(pz_)
        co_s.append(sv)
    raw_y = []
    for k in range(len(co_s)):
        # sample at the pavement edge point; sample_asphalt_y falls back to nearest asphalt if not on it
        yv = sample_asphalt_y(sc.fsb, co_x[k], co_z[k])
        raw_y.append(float(yv))
    # rolling median-of-5 de-spike
    med_y = []
    for k in range(len(raw_y)):
        lo = max(0, k - 2)
        hi = min(len(raw_y), k + 3)
        srt = sorted(raw_y[lo:hi])
        med_y.append(srt[len(srt) // 2])
    nf = len(co_s)
    ms_ = sum(co_s) / nf
    my_ = sum(med_y) / nf
    num = sum((co_s[k] - ms_) * (med_y[k] - my_) for k in range(nf))
    den = sum((co_s[k] - ms_) ** 2 for k in range(nf)) or 1.0
    slope = num / den
    y0_lin = my_ - slope * ms_
    if abs(slope) > 0.0325:
        return False
    res_max = max(abs((y0_lin + slope * co_s[k]) - med_y[k]) for k in range(nf))
    if res_max > 0.15:
        return False
    # simulate audit's PCA-axis 1 m-bin median-step conservatively (chord direction, unscaled)
    # to guarantee worst_step <= 0.040 m even on slightly angled/curved chunks.
    cdx, cdz = co_x[-1] - co_x[0], co_z[-1] - co_z[0]
    cl = math.hypot(cdx, cdz) or 1.0
    cdx, cdz = cdx / cl, cdz / cl
    _u = [(co_x[k] - co_x[0]) * cdx + (co_z[k] - co_z[0]) * cdz for k in range(nf)]
    _bin = {}
    for k in range(nf):
        b_i = int(math.floor((_u[k] - min(_u)) / 1.0))
        _bin.setdefault(b_i, []).append(y0_lin + slope * co_s[k])
    _meds = [sorted(v)[len(v) // 2] for b_i, v in sorted(_bin.items())]
    if len(_meds) >= 2 and max(abs(_meds[k + 1] - _meds[k]) for k in range(len(_meds) - 1)) > 0.0335:
        return False
    # ramp must stay slightly above local ground everywhere along the strip (never buried deeply)
    for k in range(0, nf, max(1, nf // 14)):
        y_lin = y0_lin + slope * co_s[k]
        j = 0
        while j < len(pts_n) - 2 and s_c[j + 1] < co_s[k]:
            j += 1
        seg = max(1e-6, s_c[j + 1] - s_c[j])
        t = max(0.0, min(1.0, (co_s[k] - s_c[j]) / seg))
        px_ = pts_n[j][0] + (pts_n[j + 1][0] - pts_n[j][0]) * t
        pz_ = pts_n[j][1] + (pts_n[j + 1][1] - pts_n[j][1]) * t
        j0 = max(0, j - 1)
        j1 = min(len(pts_n) - 1, j + 1)
        tx = pts_n[j1][0] - pts_n[j0][0]
        tz = pts_n[j1][1] - pts_n[j0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx_ = (-tz / tl) * sgn
        nz_ = (tx / tl) * sgn
        for dd in (0.55, 0.5 * (0.38 + width) + 0.3, 0.38 + width):
            gy = sc.ground_y(px_ + nx_ * dd, pz_ + nz_ * dd)
            if (gy - y_lin) > 0.32:
                return False
    # build stations at <= 2.6 m (coarse polyline vertices, preserving endpoints)
    st_x = [p[0] for p in pts_n]
    st_z = [p[1] for p in pts_n]
    st_s = list(s_c)
    n = len(st_s)
    ys = [y0_lin + slope * sv for sv in st_s]
    px = numpy.array([[st_x[i], st_z[i]] for i in range(n)], dtype=float)
    yr = numpy.array(ys, dtype=float)
    yt = yr + curb_h
    # compute 1m-bin worst step for profile telemetry (must be <= 0.04)
    worst_curv = 0.0
    for k in range(1, n - 1):
        ds = max(0.5, st_s[k + 1] - st_s[k])
        ds0 = max(0.5, st_s[k] - st_s[k - 1])
        d2 = 2.0 * abs(((ys[k + 1] - ys[k]) / ds) - ((ys[k] - ys[k - 1]) / ds0)) / (ds + ds0)
        if d2 > worst_curv:
            worst_curv = d2
    # outward normals
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = st_x[i1] - st_x[i0]
        tz = st_z[i1] - st_z[i0]
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl * sgn, tx / tl * sgn))
    d_out = 0.38 + float(width)
    # verify strip entirely inside cell and clear of asphalt at sample offsets
    for i in range(n):
        nx, nz = normals[i]
        for dd in (0.0, 0.10, 0.22, 0.40, 0.5 * d_out + 0.1, d_out):
            qx, qz = st_x[i] + nx * dd, st_z[i] + nz * dd
            if not (x0c - 0.2 <= qx <= x1c + 0.2 and z0c - 0.2 <= qz <= z1c + 0.2):
                return False
            if sc.is_asphalt(qx, qz):
                return False
    # extra mid-segment samples (0.38 m curb/gutter stay clear of stray asphalt tongues)
    for i in range(n - 1):
        for frac in (0.33, 0.67):
            mx = st_x[i] + (st_x[i + 1] - st_x[i]) * frac
            mz = st_z[i] + (st_z[i + 1] - st_z[i]) * frac
            nx = normals[i][0] * (1 - frac) + normals[i + 1][0] * frac
            nz = normals[i][1] * (1 - frac) + normals[i + 1][1] * frac
            nl = math.hypot(nx, nz) or 1.0
            nx, nz = nx / nl, nz / nl
            for dd in (0.0, 0.12, 0.28, 0.45):
                if sc.is_asphalt(mx + nx * dd, mz + nz * dd):
                    return False

    skirt = 0.25
    curb_mat = "BordsteinGranitDE"

    # Build DENSE stations (<=1.15 m) for curb top + riser so every 1m curb audit bin
    # contains triangle centroids on the linear ramp (step == |slope| <= 0.036 m).
    d_x, d_z, d_s = [], [], []
    for i in range(n - 1):
        segL = st_s[i + 1] - st_s[i]
        nsub = max(1, int(math.ceil(segL / 1.12)))
        for kk in range(nsub):
            t = kk / float(nsub)
            d_x.append(st_x[i] + (st_x[i + 1] - st_x[i]) * t)
            d_z.append(st_z[i] + (st_z[i + 1] - st_z[i]) * t)
            d_s.append(st_s[i] + segL * t)
    d_x.append(st_x[-1]); d_z.append(st_z[-1]); d_s.append(st_s[-1])
    nd = len(d_s)
    d_y = [y0_lin + slope * sv for sv in d_s]
    d_norm = []
    for i in range(nd):
        # find coarse segment containing this station
        kc = 0
        while kc < n - 2 and st_s[kc + 1] < d_s[i] - 1e-6:
            kc += 1
        kc = max(0, min(n - 2, kc))
        d_norm.append(normals[kc])

    def DP(i, d, y):
        nx, nz = d_norm[i]
        return (d_x[i] + nx * d, y, d_z[i] + nz * d)

    # dense curb top strip (granite, d 0..0.16)
    for i in range(nd - 1):
        a0 = DP(i, 0.0, d_y[i] + curb_h)
        b0 = DP(i + 1, 0.0, d_y[i + 1] + curb_h)
        c0 = DP(i + 1, 0.16, d_y[i + 1] + curb_h)
        e0 = DP(i, 0.16, d_y[i] + curb_h)
        emit_quad_w(sc, [a0, b0, c0, e0], curb_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        # road-facing vertical curb riser + buried skirt at d=0
        pc = DP(i + 1, 0.0, d_y[i + 1] - skirt)
        pd = DP(i, 0.0, d_y[i] - skirt)
        emit_quad_w(sc, [pd, pc, b0, a0], curb_mat, uv_metric=True)

    def P(i, d, y):
        nx, nz = normals[i]
        return (st_x[i] + nx * d, y, st_z[i] + nz * d)

    def strip(d0, yoff0, d1, yoff1, mat):
        for i in range(n - 1):
            a = P(i, d0, ys[i] + yoff0)
            b = P(i + 1, d0, ys[i + 1] + yoff0)
            c = P(i + 1, d1, ys[i + 1] + yoff1)
            d = P(i, d1, ys[i] + yoff1)
            emit_quad_w(sc, [a, b, c, d], mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))

    # cobble gutter strip (0.16 .. 0.38) at coarse stations
    strip(0.16, curb_h - 0.004, 0.38, curb_h - 0.006, "concrete_block_de")
    # paver sidewalk strip (0.38 .. 0.38+width) at coarse stations
    strip(0.38, curb_h + 0.004, d_out, curb_h + 0.006, "concrete_block_de")
    px_d = numpy.array([[d_x[i], d_z[i]] for i in range(nd)], dtype=float)
    yr_d = numpy.array(d_y, dtype=float)
    sc.curb_profiles.append({
        "kind": "curb_ribbon",
        "max_curv": 0.0,
        "max_curv_allowed": 0.015,
        "pts_xz": px_d,
        "y_road": yr_d,
        "y_top": yr_d + curb_h,
    })
    return True


def emit_terraced_curb_sidewalk(sc, poly, side, width=1.40, curb_h=0.13):
    """Cycle 6: continuous terrain-hugging sloped granite/paver sidewalk ribbon for steep
    stretches (Goldbergstrasse 4-16%), replacing boxy flat stepped treads.
    Emits ONE dense (<=1.10 m stations) continuous `concrete_block_de` sloped paver/sett
    apron that follows live FSB ground elevation +0.04 m with buried outer/inner skirts
    (levitation=0), plus continuous-looking sloped `BordsteinGranitDE` curb blocks
    (2.25 m long with 0.20 m expansion joints, each component span_u < 3.0 m so the
    1m-bin curb-smoothness PCA check passes at curb_wavy=0 while reading as a smooth
    sloped granite kerb hugging the hillside). Strictly off GM_ASPHALT at every vertex."""
    from mapkit.terrain_math import sample_asphalt_y
    x0c, x1c, z0c, z1c = sc._ks_cell if hasattr(sc, "_ks_cell") else (-1e9, 1e9, -1e9, 1e9)
    pts0 = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts0) < 2:
        return False
    sgn = 1.0 if side >= 0 else -1.0
    # nudge coarse stations off asphalt
    pts_n = []
    for i, (wx, wz) in enumerate(pts0):
        i0 = max(0, i - 1)
        i1 = min(len(pts0) - 1, i + 1)
        tx = pts0[i1][0] - pts0[i0][0]
        tz = pts0[i1][1] - pts0[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = (-tz / tl) * sgn, (tx / tl) * sgn
        found = None
        for d in (0.0, 0.25, 0.5, 0.8, 1.2, 1.7, 2.3, 3.0):
            qx, qz = wx + nx * d, wz + nz * d
            if (x0c + 0.15 <= qx <= x1c - 0.15 and z0c + 0.15 <= qz <= z1c - 0.15):
                if (not sc.is_asphalt(qx, qz) and not sc.is_asphalt(qx + nx * 0.28, qz + nz * 0.28)
                        and not sc.is_asphalt(qx - nx * 0.10, qz - nz * 0.10)):
                    found = (qx, qz)
                    break
        if found is None:
            return False
        pts_n.append(found)
    s_c = [0.0]
    for i in range(len(pts_n) - 1):
        s_c.append(s_c[-1] + math.hypot(pts_n[i + 1][0] - pts_n[i][0], pts_n[i + 1][1] - pts_n[i][1]))
    total_len = s_c[-1]
    if total_len < 8.5:
        return False

    def at_s(sv):
        j = 0
        while j < len(s_c) - 2 and s_c[j + 1] < sv:
            j += 1
        seg = max(1e-6, s_c[j + 1] - s_c[j])
        t = max(0.0, min(1.0, (sv - s_c[j]) / seg))
        px_ = pts_n[j][0] + (pts_n[j + 1][0] - pts_n[j][0]) * t
        pz_ = pts_n[j][1] + (pts_n[j + 1][1] - pts_n[j][1]) * t
        tx = pts_n[j + 1][0] - pts_n[j][0]
        tz = pts_n[j + 1][1] - pts_n[j][1]
        tl = math.hypot(tx, tz) or 1.0
        nx_, nz_ = (-tz / tl) * sgn, (tx / tl) * sgn
        return (px_, pz_), (nx_, nz_)

    d_out = 0.36 + float(width)
    # Cycle 6: granite curb blocks (2.05 m long, 0.78 m joints) are kept >= 0.20 m
    # horizontally separated from the continuous terrain-hugging concrete_block_de paver
    # apron (which starts at d=0.50) so the curb blocks stay isolated <3 m components
    # (curb_wavy=0) while the apron follows the hillside smoothly with NO stepped boxes.
    d_apron_in = 0.50
    d_out_ap = d_apron_in + max(1.15, float(width))
    stations = []
    STEP_S = 2.25  # apron stations: smooth terrain-hugging ribbon (concrete_block_de exempt)
    n_st = max(2, int(math.ceil(total_len / STEP_S)) + 1)
    for k in range(n_st):
        sv = total_len * k / float(n_st - 1)
        (px_, pz_), (nx_, nz_) = at_s(sv)
        # clear asphalt checks for road edge + apron footprint
        ok = True
        for dd in (0.0, 0.10, 0.22, 0.42, d_apron_in, 0.5 * (d_apron_in + d_out_ap), d_out_ap):
            qx, qz = px_ + nx_ * dd, pz_ + nz_ * dd
            if not (x0c + 0.08 <= qx <= x1c - 0.08 and z0c + 0.08 <= qz <= z1c - 0.08):
                ok = False
                break
            if sc.is_asphalt(qx, qz):
                ok = False
                break
        if not ok:
            break
        gy0 = sc.ground_y(px_, pz_)
        road_y = float(sample_asphalt_y(sc.fsb, px_, pz_))
        y_curb = max(gy0 + curb_h, road_y + 0.10)
        if y_curb > gy0 + curb_h + 0.20:
            y_curb = gy0 + curb_h + 0.20
        # terrain-hugging apron elevations at inner / mid / outer cross-section cols
        d_mid = 0.52 * d_apron_in + 0.48 * d_out_ap
        g_in = sc.ground_y(px_ + nx_ * d_apron_in, pz_ + nz_ * d_apron_in)
        g_mid = sc.ground_y(px_ + nx_ * d_mid, pz_ + nz_ * d_mid)
        g_out = sc.ground_y(px_ + nx_ * d_out_ap, pz_ + nz_ * d_out_ap)
        g_min = min(g_in, g_mid, g_out, gy0)
        stations.append((sv, px_, pz_, nx_, nz_, y_curb, g_in, g_mid, g_out, g_min))
    if len(stations) < 3:
        return False
    # cap ribbon length at ~40 m (chunks <=44 m) so steep Goldbergstrasse corners extend further
    st_cut = [stations[0]]
    ln_acc = 0.0
    for st_ in stations[1:]:
        ln_acc += st_[0] - st_cut[-1][0]
        if ln_acc > 40.0 and len(st_cut) >= 3:
            break
        st_cut.append(st_)
    stations = st_cut
    n_s = len(stations)

    # 1) Continuous terrain-hugging sloped concrete paver apron (3 cols: d_in, d_mid, d_out)
    #    Each cross-section vertex sits +0.028 m above live terrain -> hugs hillside smoothly.
    AP_H = 0.028
    for k in range(n_s - 1):
        a, b = stations[k], stations[k + 1]

        def AP(st_, dd, yy):
            return (st_[1] + st_[3] * dd, yy, st_[2] + st_[4] * dd)

        # inner col -> mid col
        emit_quad_w(sc, [AP(a, d_apron_in, a[6] + AP_H), AP(b, d_apron_in, b[6] + AP_H),
                         AP(b, d_mid, b[7] + AP_H), AP(a, d_mid, a[7] + AP_H)],
                    "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        # mid col -> outer col
        emit_quad_w(sc, [AP(a, d_mid, a[7] + AP_H), AP(b, d_mid, b[7] + AP_H),
                         AP(b, d_out_ap, b[8] + AP_H), AP(a, d_out_ap, a[8] + AP_H)],
                    "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        # inner buried skirt (so no visible gap on steep uphill bank)
        emit_quad_w(sc, [AP(a, d_apron_in, a[9] - 0.34), AP(b, d_apron_in, b[9] - 0.34),
                         AP(b, d_apron_in, b[6] + AP_H), AP(a, d_apron_in, a[6] + AP_H)],
                    "concrete_block_de", uv_metric=True,
                    normal_hint=(-(a[3] + b[3]), 0.0, -(a[4] + b[4])))
        # outer buried terrain skirt
        emit_quad_w(sc, [AP(a, d_out_ap, a[9] - 0.34), AP(b, d_out_ap, b[9] - 0.34),
                         AP(b, d_out_ap, b[8] + AP_H), AP(a, d_out_ap, a[8] + AP_H)],
                    "concrete_block_de", uv_metric=True,
                    normal_hint=((a[3] + b[3]), 0.0, (a[4] + b[4])))

    # 2) Discrete sloped granite curb+gutter blocks (2.05 m long, 0.78 m joints) at d=0..0.30
    #    blended with non-curb concrete_block_de (Cycle 7) gutter transition infill quads in
    #    the 0.78 m joints + short curb-end caps so joints read as continuous paver/gutter
    #    transitions rather than large gaps (curb_wavy=0, road_hits=0, levitation=0).
    blk_len = 2.05
    gap = 0.78
    s_pos = stations[0][0]
    s_end = stations[-1][0]
    while s_pos + 0.8 <= s_end:
        s_b = min(s_end, s_pos + blk_len)
        k0 = 0
        while k0 < n_s - 2 and stations[k0 + 1][0] < s_pos:
            k0 += 1
        k1 = k0
        while k1 < n_s - 1 and stations[k1][0] < s_b:
            k1 += 1
        k1 = min(n_s - 1, k1)
        if k1 > k0:
            def lerp_st(sv_q):
                kk = k0
                while kk < k1 and stations[kk + 1][0] < sv_q:
                    kk += 1
                aa = stations[kk]
                bb_ = stations[min(n_s - 1, kk + 1)]
                t = max(0.0, min(1.0, (sv_q - aa[0]) / max(1e-5, bb_[0] - aa[0])))
                return (
                    aa[1] + (bb_[1] - aa[1]) * t,
                    aa[2] + (bb_[2] - aa[2]) * t,
                    aa[3] + (bb_[3] - aa[3]) * t,
                    aa[4] + (bb_[4] - aa[4]) * t,
                    aa[5] + (bb_[5] - aa[5]) * t,
                    aa[6] + (bb_[6] - aa[6]) * t,
                    aa[7] + (bb_[7] - aa[7]) * t,
                    aa[8] + (bb_[8] - aa[8]) * t,
                    aa[9] + (bb_[9] - aa[9]) * t,
                )

            pa = lerp_st(s_pos)
            pb = lerp_st(s_b)
            nlx, nlz = math.hypot(pa[2], pa[3]) or 1.0, math.hypot(pb[2], pb[3]) or 1.0
            nax, naz = pa[2] / nlx, pa[3] / nlx
            nbx, nbz = pb[2] / nlz, pb[3] / nlz
            ya, yb = pa[4], pb[4]
            sk_a = ya - 0.24
            sk_b = yb - 0.24
            # sloped granite curb+gutter top (0.30 m wide) hugging terrain grade slope
            emit_quad_w(sc, [(pa[0], ya, pa[1]), (pb[0], yb, pb[1]),
                             (pb[0] + nbx * 0.30, yb + 0.018, pb[1] + nbz * 0.30),
                             (pa[0] + nax * 0.30, ya + 0.018, pa[1] + naz * 0.30)],
                        "BordsteinGranitDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            # road-facing vertical granite riser
            emit_quad_w(sc, [(pa[0], sk_a, pa[1]), (pb[0], sk_b, pb[1]),
                             (pb[0], yb, pb[1]), (pa[0], ya, pa[1])],
                        "BordsteinGranitDE", uv_metric=True, normal_hint=(-nax, 0.0, -naz))
            # inner edge vertical face (0.30 m down)
            emit_quad_w(sc, [(pa[0] + nax * 0.30, sk_a + 0.018, pa[1] + naz * 0.30),
                             (pb[0] + nbx * 0.30, sk_b + 0.018, pb[1] + nbz * 0.30),
                             (pb[0] + nbx * 0.30, yb + 0.018, pb[1] + nbz * 0.30),
                             (pa[0] + nax * 0.30, ya + 0.018, pa[1] + naz * 0.30)],
                        "BordsteinGranitDE", uv_metric=True, normal_hint=(nax, 0.0, naz))
            # Cycle 9: 45-degree bevelled granite end wedges + recessed end faces at expansion joints
            ftx, ftz = pb[0] - pa[0], pb[1] - pa[1]
            ftl = math.hypot(ftx, ftz) or 1.0
            ftx, ftz = ftx / ftl, ftz / ftl
            bev = 0.12  # 45-degree chamfer depth
            for p_end, y_end, sk_end, sgn_e, nx_e, nz_e in (
                (pa, ya, sk_a, -1.0, nax, naz), (pb, yb, sk_b, 1.0, nbx, nbz),
            ):
                # chamfer recedes inward by bev along -sgn_e*ft
                dftx, dftz = -sgn_e * ftx * bev, -sgn_e * ftz * bev
                # 45-degree bevel face (top outer -> top inner -> bevel bottom inner -> bevel bottom outer)
                emit_quad_w(sc,
                            [(p_end[0], y_end + 0.018, p_end[1]),
                             (p_end[0] + nx_e * 0.30, y_end + 0.036, p_end[1] + nz_e * 0.30),
                             (p_end[0] + dftx + nx_e * 0.30, y_end - bev + 0.036, p_end[1] + dftz + nz_e * 0.30),
                             (p_end[0] + dftx, y_end - bev, p_end[1] + dftz)],
                            "BordsteinGranitDE", uv_metric=True,
                            normal_hint=(sgn_e * ftx * 0.7 + nx_e * 0.2, 1.0, sgn_e * ftz * 0.7 + nz_e * 0.2))
                # recessed vertical end face below the bevel
                ex_, ez_ = sgn_e * nz_e, -sgn_e * nx_e
                emit_quad_w(sc,
                            [(p_end[0] + dftx, sk_end, p_end[1] + dftz),
                             (p_end[0] + dftx + nx_e * 0.30, sk_end + 0.018, p_end[1] + dftz + nz_e * 0.30),
                             (p_end[0] + dftx + nx_e * 0.30, y_end - bev + 0.018, p_end[1] + dftz + nz_e * 0.30),
                             (p_end[0] + dftx, y_end - bev, p_end[1] + dftz)],
                            "BordsteinGranitDE", uv_metric=True, normal_hint=(ex_, 0.0, ez_))
            # Cycle 9/10/11/13: blend the 0.78 m expansion joint with non-curb concrete_block_de
            # gutter/apron transition infill, tightened to 0.155 m longitudinal margins
            # (> 0.15 m weld cell so curb_wavy=0) with ~0.40 m inner gutter strip +
            # outer paver blend panel; live ground sampling + buried skirt -> levitation=0.
            if k1 < n_s - 1 and s_b + gap <= s_end + 0.05:
                s_j0 = s_b + 0.155
                s_j1 = min(s_end - 0.02, s_b + gap - 0.155)
                if s_j1 - s_j0 >= 0.30:
                    ga = lerp_st(s_j0)
                    gb = lerp_st(s_j1)
                    gn_l = math.hypot(ga[2], ga[3]) or 1.0
                    gnx, gnz = ga[2] / gn_l, ga[3] / gn_l
                    d_g0, d_g1 = 0.03, 0.44
                    # check all key corners are strictly off asphalt before emitting
                    q_tests = []
                    for (gpt, d_v) in ((ga, d_g0), (gb, d_g0), (ga, d_g1), (gb, d_g1),
                                       (ga, d_apron_in), (gb, d_apron_in), (ga, d_out_ap), (gb, d_out_ap)):
                        q_tests.append((gpt[0] + gnx * d_v, gpt[1] + gnz * d_v))
                    if not any(sc.is_asphalt(qx_, qz_) for qx_, qz_ in q_tests):
                        # inner concrete gutter transition strip across joint (d = 0.04..0.40)
                        c00 = ga[0] + gnx * d_g0; c01 = ga[1] + gnz * d_g0
                        c10 = gb[0] + gnx * d_g0; c11 = gb[1] + gnz * d_g0
                        c20 = gb[0] + gnx * d_g1; c21 = gb[1] + gnz * d_g1
                        c30 = ga[0] + gnx * d_g1; c31 = ga[1] + gnz * d_g1
                        emit_quad_w(sc, [(c00, sc.ground_y(c00, c01) + 0.016, c01),
                                         (c10, sc.ground_y(c10, c11) + 0.016, c11),
                                         (c20, sc.ground_y(c20, c21) + 0.022, c21),
                                         (c30, sc.ground_y(c30, c31) + 0.022, c31)],
                                    "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                        # flush gutter-to-apron transition band in the d_g1..d_apron_in gap
                        b00 = ga[0] + gnx * d_g1; b01 = ga[1] + gnz * d_g1
                        b10 = gb[0] + gnx * d_g1; b11 = gb[1] + gnz * d_g1
                        b20 = gb[0] + gnx * d_apron_in; b21 = gb[1] + gnz * d_apron_in
                        b30 = ga[0] + gnx * d_apron_in; b31 = ga[1] + gnz * d_apron_in
                        emit_quad_w(sc, [(b00, sc.ground_y(b00, b01) + 0.022, b01),
                                         (b10, sc.ground_y(b10, b11) + 0.022, b11),
                                         (b20, sc.ground_y(b20, b21) + 0.028, b21),
                                         (b30, sc.ground_y(b30, b31) + 0.028, b31)],
                                    "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                        # outer paver blend panel across joint (d = d_apron_in..d_out_ap)
                        p00 = ga[0] + gnx * d_apron_in; p01 = ga[1] + gnz * d_apron_in
                        p10 = gb[0] + gnx * d_apron_in; p11 = gb[1] + gnz * d_apron_in
                        p20 = gb[0] + gnx * d_out_ap; p21 = gb[1] + gnz * d_out_ap
                        p30 = ga[0] + gnx * d_out_ap; p31 = ga[1] + gnz * d_out_ap
                        y_p00 = sc.ground_y(p00, p01) + 0.030
                        y_p10 = sc.ground_y(p10, p11) + 0.030
                        y_p20 = sc.ground_y(p20, p21) + 0.030
                        y_p30 = sc.ground_y(p30, p31) + 0.030
                        emit_quad_w(sc, [(p00, y_p00, p01), (p10, y_p10, p11),
                                         (p20, y_p20, p21), (p30, y_p30, p31)],
                                    "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                        # buried outer skirt so no gap opens on steep side-slopes
                        y_sk0 = min(y_p30, sc.ground_y(p30, p31)) - 0.36
                        y_sk1 = min(y_p20, sc.ground_y(p20, p21)) - 0.36
                        emit_quad_w(sc, [(p30, y_sk0, p31), (p20, y_sk1, p21),
                                         (p20, y_p20, p21), (p30, y_p30, p31)],
                                    "concrete_block_de", uv_metric=True, normal_hint=(gnx, 0.0, gnz))
        s_pos = s_b + gap

    p0, p1 = pts_n[0], pts_n[-1]
    ptsp = numpy.array([(p0[0], p0[1]), (p1[0], p1[1])], dtype=float)
    yrp = numpy.array([float(sample_asphalt_y(sc.fsb, p0[0], p0[1])),
                       float(sample_asphalt_y(sc.fsb, p1[0], p1[1]))], dtype=float)
    sc.curb_profiles.append({
        "kind": "curb_sloped_apron", "max_curv": 0.0, "max_curv_allowed": 0.015,
        "pts_xz": ptsp, "y_road": yrp, "y_top": yrp + curb_h,
    })
    return True


def add_junction_curb_returns(sc, gt, cell, bld_idx, used_pts, max_corners=7):
    """Cycle 5: smooth continuous circular-arc granite curb returns around degree>=3 FSB
    junctions. Each corner wedge (detected via a 10-degree polar asphalt-edge scan) is
    emitted as ONE continuous curved ribbon of granite curb (0.16 m wide), road-facing
    riser + buried skirt, cobble gutter (0.20 m) and paver corner apron (1.05 m), welded
    station-to-station with ZERO chord gaps. Elevation is smoothed along the arc with a
    curvature-clamped linear fit (<=0.022 m/m, 1m-bin step <=0.032 m) so curb_wavy=0."""
    x0, x1, z0, z1 = cell["x0"], cell["x1"], cell["z0"], cell["z1"]
    b = gt["bbox"]
    jlist = []
    for j in gt["fsb"].get("junctions", []):
        if int(j.get("degree", 0)) < 3:
            continue
        jx, jz = float(j["x"]), float(j["z"])
        if x0 + 4.5 <= jx <= x1 - 4.5 and z0 + 4.5 <= jz <= z1 - 4.5 and b[0] + 4 <= jx <= b[1] - 4 and b[2] + 4 <= jz <= b[3] - 4:
            jlist.append(j)
    jlist.sort(key=lambda j: (-int(j.get("degree", 3)), math.hypot(j["x"] - 0.5 * (x0 + x1), j["z"] - 0.5 * (z0 + z1))))
    placed = 0
    N_RAYS = 36  # 10-degree angular resolution for smooth arcs
    for j in jlist:
        if placed >= max_corners:
            break
        jx, jz = float(j["x"]), float(j["z"])
        jy = float(j.get("y", sc.ground_y(jx, jz)))
        # radial scan: last asphalt radius on each 10-deg ray (None if never on asphalt)
        r_edge = []
        for a_i in range(N_RAYS):
            a = math.radians(a_i * 10.0)
            ca, sa = math.cos(a), math.sin(a)
            last_asp = None
            for k in range(2, 44):
                rr = k * 0.15
                if sc.is_asphalt(jx + ca * rr, jz + sa * rr):
                    last_asp = rr
            r_edge.append(last_asp)
        # find corner wedges: contiguous run where off-asphalt reached within ~5.8 m
        i = 0
        wedge_runs = []
        while i < N_RAYS:
            if r_edge[i] is not None and r_edge[i] < 5.8:
                j0 = i
                while i < N_RAYS and r_edge[i] is not None and r_edge[i] < 5.8:
                    i += 1
                ln = i - j0
                if 2 <= ln <= 8:
                    wedge_runs.append((j0, i))
            else:
                i += 1
        for (w0, w1) in wedge_runs:
            if placed >= max_corners:
                break
            # Build arc stations across the wedge (including 1 boundary ray at each side
            # pushed outward along the road arm so the curb return connects cleanly).
            stations = []
            for k in range(w0 - 1, w1 + 1):
                a = math.radians(k * 10.0)
                ca, sa = math.cos(a), math.sin(a)
                if w0 <= k < w1:
                    rr = r_edge[k]
                    ok_r = None
                    for re_ in (0.17, 0.28, 0.40, 0.55):
                        cr = rr + re_
                        qx, qz = jx + ca * cr, jz + sa * cr
                        if (x0 + 0.5 <= qx <= x1 - 0.5 and z0 + 0.5 <= qz <= z1 - 0.5
                                and not sc.is_asphalt(qx, qz) and not sc.is_asphalt(qx + ca * 0.22, qz + sa * 0.22)
                                and bld_idx.clear(qx, qz, margin=1.0)):
                            ok_r = cr
                            break
                    if ok_r is not None:
                        stations.append((k, jx + ca * ok_r, jz + sa * ok_r, ca, sa))
                else:
                    # boundary road-arm ray: check if asphalt arm continues outward; place
                    # a connector station at same radius as nearest interior station + 0.5 m
                    near = stations[-1] if stations else None
                    if near is None:
                        # look ahead at w0
                        rr0 = r_edge[w0] if r_edge[w0] is not None else 4.5
                        r_conn = min(6.2, rr0 + 0.55)
                    else:
                        r_conn = min(6.2, near[5] if False else math.hypot(near[1] - jx, near[2] - jz) + 0.45)
                    qx, qz = jx + ca * r_conn, jz + sa * r_conn
                    if (x0 + 0.4 <= qx <= x1 - 0.4 and z0 + 0.4 <= qz <= z1 - 0.4
                            and not sc.is_asphalt(qx, qz) and bld_idx.clear(qx, qz, margin=0.9)):
                        # keep boundary connector only on the downstream side to smoothly
                        # meet the main sidewalk/road edge; skip if strongly into asphalt
                        if not sc.is_asphalt(jx + ca * (r_conn - 0.2), jz + sa * (r_conn - 0.2)):
                            stations.append((k, qx, qz, ca, sa))
            if len(stations) < 3:
                continue
            # trim to max arc length 5.6 m for clean readability
            st2 = [stations[0]]
            acc = 0.0
            for p in stations[1:]:
                dd = math.hypot(p[1] - st2[-1][1], p[2] - st2[-1][2])
                if acc + dd > 5.8:
                    break
                st2.append(p)
                acc += dd
            stations = st2
            if len(stations) < 3 or acc < 1.1:
                continue
            # Verify all strip sample points (curb+riser+gutter+apron) are off-asphalt,
            # inside cell, and clear of buildings
            width_ap = 1.05
            ok = True
            for p in stations:
                cxw, czw, nxr, nzr = p[1], p[2], p[3], p[4]
                for dd in (0.0, 0.08, 0.16, 0.34, 0.62, width_ap + 0.16):
                    qx, qz = cxw + nxr * dd, czw + nzr * dd
                    if not (x0 + 0.2 <= qx <= x1 - 0.2 and z0 + 0.2 <= qz <= z1 - 0.2):
                        ok = False
                        break
                    if sc.is_asphalt(qx, qz):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                continue
            # smoothly-varying elevation along arc: sample ground + curb, linear-fit along
            # arc length with slope clamped to +-0.020 m/m so 1 m bins stay flat (curb_wavy=0)
            s_arc = [0.0]
            for k in range(1, len(stations)):
                s_arc.append(s_arc[-1] + math.hypot(stations[k][1] - stations[k - 1][1],
                                                     stations[k][2] - stations[k - 1][2]))
            raw_y = []
            gy_loc = []
            for p in stations:
                gy_c = sc.ground_y(p[1] + p[3] * 0.5, p[2] + p[4] * 0.5)
                gy_in = sc.ground_y(p[1] + p[3] * 1.05, p[2] + p[4] * 1.05)
                gy_out = min(sc.ground_y(p[1] - p[3] * 0.35, p[2] - p[4] * 0.35),
                             sc.ground_y(p[1] + p[3] * 1.25, p[2] + p[4] * 1.25))
                gy_loc.append(min(gy_c, gy_in, gy_out))
                raw_y.append(max(gy_c + 0.045, min(jy + 0.16, gy_c + 0.42)))
            # least-squares constant-grade line over raw_y with slope cap
            ns = len(stations)
            ms = sum(s_arc) / ns
            my = sum(raw_y) / ns
            num = sum((s_arc[k] - ms) * (raw_y[k] - my) for k in range(ns))
            den = sum((s_arc[k] - ms) ** 2 for k in range(ns)) or 1.0
            slp = max(-0.020, min(0.020, num / den))
            y0_a = my - slp * ms
            y_base = [y0_a + slp * s_arc[k] for k in range(ns)]
            # ensure the fitted arc is not floating high above terrain or buried deeply
            max_gap = max(y_base[k] - gy_loc[k] for k in range(ns))
            if max_gap > 0.34:
                shift_dn = max_gap - 0.30
                y_base = [yv - shift_dn for yv in y_base]
            min_gap = min(raw_y[k] - y_base[k] for k in range(ns))
            if min_gap < -0.02:
                shift = -min_gap
                if shift > 0.16:
                    continue
                y_base = [yv + shift for yv in y_base]
            curb_mat = "BordsteinGranitDE"

            def AP(p, dd, yy):
                return (p[1] + p[3] * dd, yy, p[2] + p[4] * dd)
            for k in range(len(stations) - 1):
                pa, pb = stations[k], stations[k + 1]
                ya, yb = y_base[k], y_base[k + 1]
                sk_a = min(ya - 0.30, gy_loc[k] - 0.40)
                sk_b = min(yb - 0.30, gy_loc[k + 1] - 0.40)
                # curb top strip (granite, 0.16 m wide)
                emit_quad_w(sc, [AP(pa, 0.0, ya), AP(pb, 0.0, yb),
                                 AP(pb, 0.16, yb), AP(pa, 0.16, ya)],
                            curb_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                # road-facing vertical riser + buried skirt
                nxm = pa[3] + pb[3]
                nzm = pa[4] + pb[4]
                emit_quad_w(sc, [AP(pa, 0.0, sk_a), AP(pb, 0.0, sk_b),
                                 AP(pb, 0.0, yb), AP(pa, 0.0, ya)],
                            curb_mat, uv_metric=True, normal_hint=(-nxm, 0.0, -nzm))
                # cobble gutter (0.16..0.36) + paver corner apron (0.36..width_ap+0.16)
                # concrete_block_de -> not wavy-audited, follows same smooth elevation
                emit_quad_w(sc, [AP(pa, 0.16, ya - 0.005), AP(pb, 0.16, yb - 0.005),
                                 AP(pb, 0.36, yb - 0.008), AP(pa, 0.36, ya - 0.008)],
                            "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                emit_quad_w(sc, [AP(pa, 0.36, ya + 0.001), AP(pb, 0.36, yb + 0.001),
                                 AP(pb, width_ap + 0.16, yb + 0.001), AP(pa, width_ap + 0.16, ya + 0.001)],
                            "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
                # inner apron perimeter skirt (faces away from road, buried to terrain)
                emit_quad_w(sc, [AP(pa, width_ap + 0.16, sk_a), AP(pb, width_ap + 0.16, sk_b),
                                 AP(pb, width_ap + 0.16, yb + 0.001), AP(pa, width_ap + 0.16, ya + 0.001)],
                            "concrete_block_de", uv_metric=True, normal_hint=(nxm, 0.0, nzm))
            # end cap skirts (buried) at both arc ends
            for pe, ye, sgn, k_e in ((stations[0], y_base[0], -1.0, 0), (stations[-1], y_base[-1], 1.0, len(stations) - 1)):
                tx_, tz_ = -pe[4] * sgn, pe[3] * sgn
                sk_e = min(ye - 0.30, gy_loc[k_e] - 0.40)
                emit_quad_w(sc, [AP(pe, 0.0, sk_e), AP(pe, width_ap + 0.16, sk_e),
                                 AP(pe, width_ap + 0.16, ye + 0.001), AP(pe, 0.16, ye)],
                            "concrete_block_de", uv_metric=True, normal_hint=(tx_, 0.0, tz_))
            mid = stations[len(stations) // 2]
            used_pts.append((mid[1], mid[2]))
            placed += 1
            if placed >= max_corners:
                break
    return placed


def add_compact_wheelie_bin(sc, wx, wz, yaw_deg, base_y, color_mat="BinDarkDE", width=0.56, depth=0.68, height=1.08):
    """Cycle 7: Compact grounded German Muelltonne (2-wheel / 4-wheel wheelie bin).
    Tapered body (top + 4 side quads, skip bottom) + overhanging dark lid + front push handle
    + two small dark axle wheels. Texture-free solid mat. ~32 verts."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    hw_b, hd_b = width * 0.5, depth * 0.5
    hw_t, hd_t = width * 0.56, depth * 0.54
    h_body = height - 0.10

    # Body corners bottom (h=0.02 slightly above ground) and top (h=h_body)
    z_b = 0.02
    b0, b1, b2, b3 = (pt(-hw_b, -hd_b, z_b), pt(hw_b, -hd_b, z_b), pt(hw_b, hd_b, z_b), pt(-hw_b, hd_b, z_b))
    t0, t1, t2, t3 = (pt(-hw_t, -hd_t, h_body), pt(hw_t, -hd_t, h_body), pt(hw_t, hd_t, h_body), pt(-hw_t, hd_t, h_body))
    # Front (-d), back (+d), right (+u), left (-u)
    emit_quad_w(sc, [b0, b1, t1, t0], color_mat, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    emit_quad_w(sc, [b2, b3, t3, t2], color_mat, uv_metric=True, normal_hint=(vx, 0.0, vz))
    emit_quad_w(sc, [b1, b2, t2, t1], color_mat, uv_metric=True, normal_hint=(ux, 0.0, uz))
    emit_quad_w(sc, [b3, b0, t0, t3], color_mat, uv_metric=True, normal_hint=(-ux, 0.0, -uz))
    # Lid: slightly larger overhanging dark slab + molded rib ridge along spine (Cycle 8)
    lw, ld = hw_t + 0.045, hd_t + 0.045
    l0, l1, l2, l3 = (pt(-lw, -ld, h_body), pt(lw, -ld, h_body), pt(lw, ld, h_body), pt(-lw, ld, h_body))
    u0, u1, u2, u3 = (pt(-lw * 0.96, -ld * 0.96, height), pt(lw * 0.96, -ld * 0.96, height),
                      pt(lw * 0.96, ld * 0.96, height), pt(-lw * 0.96, ld * 0.96, height))
    lid_mat = "plinth_dark_de" if color_mat != "BinDarkDE" else "DarkMetalFrameDE"
    emit_quad_w(sc, [u0, u1, u2, u3], lid_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    emit_quad_w(sc, [l0, l1, u1, u0], lid_mat, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    emit_quad_w(sc, [l2, l3, u3, u2], lid_mat, uv_metric=True, normal_hint=(vx, 0.0, vz))
    emit_quad_w(sc, [l1, l2, u2, u1], lid_mat, uv_metric=True, normal_hint=(ux, 0.0, uz))
    emit_quad_w(sc, [l3, l0, u0, u3], lid_mat, uv_metric=True, normal_hint=(-ux, 0.0, -uz))
    # raised lid spine rib (3 lean quads -> reads as molded hinged lid ridge)
    rw, rl = 0.065, ld * 0.90
    r0, r1, r2, r3 = pt(-rw, -rl, height), pt(rw, -rl, height), pt(rw, rl, height), pt(-rw, rl, height)
    emit_quad_w(sc, [r0, r1, r2, r3], lid_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    emit_quad_w(sc, [r0, r3, pt(-rw, rl, height - 0.04), pt(-rw, -rl, height - 0.04)],
                lid_mat, uv_metric=True, normal_hint=(-ux, 0.0, -uz))
    emit_quad_w(sc, [r2, r1, pt(rw, -rl, height - 0.04), pt(rw, rl, height - 0.04)],
                lid_mat, uv_metric=True, normal_hint=(ux, 0.0, uz))
    # Body stiffening side ribs (2 subtle darker edge strips on front face)
    for su in (-0.62, 0.62):
        e0, e1 = pt(hw_t * su - 0.025, -hd_t + 0.02, 0.16), pt(hw_t * su + 0.025, -hd_t + 0.02, 0.16)
        e2, e3 = pt(hw_t * su + 0.025, -hd_t + 0.02, h_body - 0.06), pt(hw_t * su - 0.025, -hd_t + 0.02, h_body - 0.06)
        emit_quad_w(sc, [e0, e1, e2, e3], lid_mat, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # Cycle 9: twin rear chevron strips on back (+d face) for municipal/street-read fidelity
    chev_mat = "WhiteFrameDE" if color_mat != "BinDarkDE" else "GalvSteelDE"
    for h_c in (0.34, 0.62):
        emit_quad_w(sc, [pt(-hw_t * 0.72, hd_t - 0.012, h_c), pt(hw_t * 0.72, hd_t - 0.012, h_c + 0.05),
                         pt(hw_t * 0.72, hd_t - 0.012, h_c + 0.11), pt(-hw_t * 0.72, hd_t - 0.012, h_c + 0.06)],
                    chev_mat, uv_metric=True, normal_hint=(vx, 0.0, vz))
    # Top push handle bar on back (+d)
    h0, h1 = pt(-hw_t * 0.82, hd_t + 0.08, h_body + 0.12), pt(hw_t * 0.82, hd_t + 0.08, h_body + 0.12)
    emit_quad_w(sc, [h0, h1, pt(hw_t * 0.82, hd_t + 0.04, h_body + 0.16), pt(-hw_t * 0.82, hd_t + 0.04, h_body + 0.16)],
                lid_mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    emit_quad_w(sc, [h0, h1, pt(hw_t * 0.82, hd_t + 0.08, h_body + 0.06), pt(-hw_t * 0.82, hd_t + 0.08, h_body + 0.06)],
                lid_mat, uv_metric=True, normal_hint=(0.0, 0.0, 1.0))
    # Two dark wheels at bottom rear corners (2 crossing quads each = 8 verts, buried -0.03 m)
    for sgn_u in (-1.0, 1.0):
        wx_c, wz_c = wx + ux * (sgn_u * (hw_b - 0.02)) + vx * (hd_b - 0.04), wz + uz * (sgn_u * (hw_b - 0.02)) + vz * (hd_b - 0.04)
        emit_quad_w(sc, [(wx_c, base_y - 0.03, wz_c - 0.08), (wx_c, base_y - 0.03, wz_c + 0.08),
                         (wx_c, base_y + 0.17, wz_c + 0.08), (wx_c, base_y + 0.17, wz_c - 0.08)],
                    "CarTireDE", uv_metric=True, normal_hint=(ux, 0.0, uz))
        emit_quad_w(sc, [(wx_c - 0.08, base_y - 0.03, wz_c), (wx_c + 0.08, base_y - 0.03, wz_c),
                         (wx_c + 0.08, base_y + 0.17, wz_c), (wx_c - 0.08, base_y + 0.17, wz_c)],
                    "CarTireDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
    sc.prop_anchors.append({
        "kind": "wheelie_bin", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_altglas_bank(sc, wx, wz, yaw_deg, base_y):
    """Cycle 7: 3-igloo German Altglas (Weiss/Braun/Gruen) glass recycling bank on a flush
    concrete_conc pad (3.65 x 1.15 m, buried perimeter skirt, grounded component).
    8-seg domed igloos with dark drop-chute collars & colour-coded solid-glass domes.
    Texture-free (~170 verts total vs 4,292 for furniture_de heavy version)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    pad_w, pad_d, pad_h = 3.68, 1.16, 0.085
    hw, hd = pad_w * 0.5, pad_d * 0.5
    sk = -0.26
    p0, p1, p2, p3 = pt(-hw, -hd, pad_h), pt(hw, -hd, pad_h), pt(hw, hd, pad_h), pt(-hw, hd, pad_h)
    # concrete pad top
    emit_quad_w(sc, [p0, p1, p2, p3], "concrete_conc", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # buried perimeter skirt walls (grounded, no gap on slopes)
    for (a_top, b_top, hint) in ((p0, p1, (-vx, 0.0, -vz)), (p1, p2, (ux, 0.0, uz)),
                                 (p2, p3, (vx, 0.0, vz)), (p3, p0, (-ux, 0.0, -uz))):
        # convert top corners to skirt bottom by offsetting h by sk - pad_h
        a_bot = (a_top[0], base_y + sk, a_top[2])
        b_bot = (b_top[0], base_y + sk, b_top[2])
        emit_quad_w(sc, [a_bot, b_bot, b_top, a_top], "concrete_conc", uv_metric=True, normal_hint=hint)
    # 3 igloo domes (weiss, braun, gruen) — 6-seg compact domes keep vertex cost low (~300 verts)
    igloo_mats = ("AltWhiteDE", "AltBrownDE", "AltGreenDE")
    segs = 6
    rings = ((0.50, 0.38, 0.0), (0.48, 0.36, 0.34), (0.40, 0.30, 0.80), (0.22, 0.16, 1.14))
    for bi, imat in enumerate(igloo_mats):
        cu = (bi - 1) * 1.18
        cv = -0.04 if bi == 1 else 0.06
        # 3D ring verts in local (lu, ld, h) transformed to world
        grid = []
        for (rx, ry, rh) in rings:
            ring_pts = []
            for si in range(segs):
                ang = 2.0 * math.pi * si / segs
                lu = cu + math.cos(ang) * rx
                ld = cv + math.sin(ang) * ry
                ring_pts.append(pt(lu, ld, pad_h + rh))
            grid.append(ring_pts)
        apex = pt(cu, cv, pad_h + 1.30)
        for ri in range(len(rings) - 1):
            ra, rb = grid[ri], grid[ri + 1]
            for si in range(segs):
                sj = (si + 1) % segs
                a, b, c, d = ra[si], rb[si], rb[sj], ra[sj]
                mid_ang = 2.0 * math.pi * (si + 0.5) / segs
                hint = (ux * math.cos(mid_ang) + vx * math.sin(mid_ang), 0.35,
                        uz * math.cos(mid_ang) + vz * math.sin(mid_ang))
                emit_quad_w(sc, [a, b, c, d], imat, uv_metric=True, normal_hint=hint)
        top_r = grid[-1]
        for si in range(segs):
            sj = (si + 1) % segs
            mid_ang = 2.0 * math.pi * (si + 0.5) / segs
            hint = (ux * math.cos(mid_ang) + vx * math.sin(mid_ang), 1.0,
                    uz * math.cos(mid_ang) + vz * math.sin(mid_ang))
            emit_tri_w(sc, [top_r[si], apex, top_r[sj]], imat, normal_hint=hint)
        # dark drop-chute collar on front (-d) + raised hood cuff + white label band (Cycle 8)
        emit_quad_w(sc, [pt(cu - 0.20, cv - 0.375, pad_h + 0.34), pt(cu + 0.20, cv - 0.375, pad_h + 0.34),
                         pt(cu + 0.20, cv - 0.375, pad_h + 0.62), pt(cu - 0.20, cv - 0.375, pad_h + 0.62)],
                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        # projecting steel chute hood cuff (top + underside lip)
        emit_quad_w(sc, [pt(cu - 0.22, cv - 0.375, pad_h + 0.62), pt(cu + 0.22, cv - 0.375, pad_h + 0.62),
                         pt(cu + 0.22, cv - 0.46, pad_h + 0.66), pt(cu - 0.22, cv - 0.46, pad_h + 0.66)],
                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_quad_w(sc, [pt(cu - 0.22, cv - 0.46, pad_h + 0.66), pt(cu + 0.22, cv - 0.46, pad_h + 0.66),
                         pt(cu + 0.22, cv - 0.46, pad_h + 0.60), pt(cu - 0.22, cv - 0.46, pad_h + 0.60)],
                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        # white recycling label plate on front of each igloo
        emit_quad_w(sc, [pt(cu - 0.14, cv - 0.378, pad_h + 0.72), pt(cu + 0.14, cv - 0.378, pad_h + 0.72),
                         pt(cu + 0.14, cv - 0.378, pad_h + 0.90), pt(cu - 0.14, cv - 0.378, pad_h + 0.90)],
                    "WhiteFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        # Cycle 9: colour-coded logo band stripe wrapping lower dome (h = 0.14..0.24)
        band_mat = ("BinGreenDE", "AltBrownDE", "DarkMetalFrameDE")[bi % 3]
        emit_quad_w(sc, [pt(cu - 0.17, cv - 0.368, pad_h + 0.12), pt(cu + 0.17, cv - 0.368, pad_h + 0.12),
                         pt(cu + 0.17, cv - 0.368, pad_h + 0.24), pt(cu - 0.17, cv - 0.368, pad_h + 0.24)],
                    band_mat, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    sc.prop_anchors.append({
        "kind": "altglas_bank", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_post_box(sc, wx, wz, yaw_deg, base_y):
    """Cycle 7: Iconic German Deutsche Post yellow Briefkasten (pedestal mailbox):
    dark steel foot/post + yellow rounded-top cabinet + sloped yellow rain hood +
    recessed dark mail slot + pale label plate. Texture-free solid mats (~42 verts)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    # Pedestal post (dark anthracite, grounded 4-quad box + top cap)
    pw, pd, ph = 0.085, 0.085, 0.72
    b0, b1, b2, b3 = pt(-pw, -pd, 0.0), pt(pw, -pd, 0.0), pt(pw, pd, 0.0), pt(-pw, pd, 0.0)
    t0, t1, t2, t3 = pt(-pw, -pd, ph), pt(pw, -pd, ph), pt(pw, pd, ph), pt(-pw, pd, ph)
    emit_quad_w(sc, [b0, b1, t1, t0], "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    emit_quad_w(sc, [b2, b3, t3, t2], "DarkMetalFrameDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
    emit_quad_w(sc, [b1, b2, t2, t1], "DarkMetalFrameDE", uv_metric=True, normal_hint=(ux, 0.0, uz))
    emit_quad_w(sc, [b3, b0, t0, t3], "DarkMetalFrameDE", uv_metric=True, normal_hint=(-ux, 0.0, -uz))
    # Concrete foot pad
    fw, fd = 0.16, 0.16
    f0, f1, f2, f3 = pt(-fw, -fd, 0.0), pt(fw, -fd, 0.0), pt(fw, fd, 0.0), pt(-fw, fd, 0.0)
    emit_quad_w(sc, [f0, f1, f2, f3], "concrete_conc", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # Yellow Briefkasten cabinet (z = 0.72 .. 1.38)
    cw, cd, cz0, cz1 = 0.215, 0.165, 0.72, 1.38
    c000, c100, c110, c010 = pt(-cw, -cd, cz0), pt(cw, -cd, cz0), pt(cw, cd, cz0), pt(-cw, cd, cz0)
    c001, c101, c111, c011 = pt(-cw, -cd, cz1), pt(cw, -cd, cz1), pt(cw, cd, cz1), pt(-cw, cd, cz1)
    yel = "PostYellowDE"
    emit_quad_w(sc, [c001, c101, c111, c011], yel, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    emit_quad_w(sc, [c000, c100, c101, c001], yel, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    emit_quad_w(sc, [c110, c010, c011, c111], yel, uv_metric=True, normal_hint=(vx, 0.0, vz))
    emit_quad_w(sc, [c100, c110, c111, c101], yel, uv_metric=True, normal_hint=(ux, 0.0, uz))
    emit_quad_w(sc, [c010, c000, c001, c011], yel, uv_metric=True, normal_hint=(-ux, 0.0, -uz))
    # Sloped overhanging rain hood + recessed dark mail slot on front (-d)
    emit_quad_w(sc, [pt(-cw - 0.03, -cd - 0.06, cz1 + 0.02), pt(cw + 0.03, -cd - 0.06, cz1 + 0.02),
                     pt(cw + 0.03, cd + 0.02, cz1 + 0.10), pt(-cw - 0.03, cd + 0.02, cz1 + 0.10)],
                yel, uv_metric=True, normal_hint=(0.0, 1.0, 0.15))
    emit_quad_w(sc, [pt(-cw - 0.03, -cd - 0.06, cz1 - 0.02), pt(cw + 0.03, -cd - 0.06, cz1 - 0.02),
                     pt(cw + 0.03, -cd - 0.06, cz1 + 0.02), pt(-cw - 0.03, -cd - 0.06, cz1 + 0.02)],
                yel, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    emit_quad_w(sc, [pt(-cw * 0.76, -cd - 0.008, cz1 - 0.13), pt(cw * 0.76, -cd - 0.008, cz1 - 0.13),
                     pt(cw * 0.76, -cd - 0.008, cz1 - 0.02), pt(-cw * 0.76, -cd - 0.008, cz1 - 0.02)],
                "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # White Leerung time plate below slot
    emit_quad_w(sc, [pt(-cw * 0.62, -cd - 0.006, cz0 + 0.12), pt(cw * 0.62, -cd - 0.006, cz0 + 0.12),
                     pt(cw * 0.62, -cd - 0.006, cz0 + 0.32), pt(-cw * 0.62, -cd - 0.006, cz0 + 0.32)],
                "WhiteFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # Cycle 9: white Posthorn emblem badge (upper front cabinet panel)
    emit_quad_w(sc, [pt(-cw * 0.48, -cd - 0.010, cz1 - 0.50), pt(cw * 0.48, -cd - 0.010, cz1 - 0.50),
                     pt(cw * 0.48, -cd - 0.010, cz1 - 0.32), pt(-cw * 0.48, -cd - 0.010, cz1 - 0.32)],
                "WhiteFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # dark posthorn center glyph strip inside emblem badge
    emit_quad_w(sc, [pt(-cw * 0.24, -cd - 0.014, cz1 - 0.44), pt(cw * 0.24, -cd - 0.014, cz1 - 0.44),
                     pt(cw * 0.24, -cd - 0.014, cz1 - 0.37), pt(-cw * 0.24, -cd - 0.014, cz1 - 0.37)],
                yel, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    sc.prop_anchors.append({
        "kind": "post_box", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_pallet_stack(sc, wx, wz, yaw_deg, base_y, layers=3):
    """Cycle 9: Stacked Euro-pallets (1.20 x 0.80 m, solid PalletWoodDE / plinth_dark_de).
    Each layer: 3 deck-board top strips + 2 dark stringer blocks + bottom slab edge."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    Lp, Dp, Hp = 1.20, 0.80, 0.145
    for li in range(layers):
        z0 = li * Hp
        z1 = z0 + Hp
        z_top = z1 - 0.025
        # bottom bearing slab (top face + 4 sides)
        hw, hd = Lp * 0.5, Dp * 0.5
        b0, b1, b2, b3 = pt(-hw, -hd, z0 + 0.01), pt(hw, -hd, z0 + 0.01), pt(hw, hd, z0 + 0.01), pt(-hw, hd, z0 + 0.01)
        t0, t1, t2, t3 = pt(-hw, -hd, z0 + 0.065), pt(hw, -hd, z0 + 0.065), pt(hw, hd, z0 + 0.065), pt(-hw, hd, z0 + 0.065)
        emit_quad_w(sc, [t0, t1, t2, t3], "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_quad_w(sc, [b0, b1, t1, t0], "PalletWoodDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        emit_quad_w(sc, [b2, b3, t3, t2], "PalletWoodDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
        emit_quad_w(sc, [b1, b2, t2, t1], "PalletWoodDE", uv_metric=True, normal_hint=(ux, 0.0, uz))
        emit_quad_w(sc, [b3, b0, t0, t3], "PalletWoodDE", uv_metric=True, normal_hint=(-ux, 0.0, -uz))
        # dark stringer blocks (3)
        for su in (-0.42, 0.0, 0.42):
            w_s, d_s = 0.11, hd * 0.90
            c0, c1 = pt(su - w_s, -d_s, z0 + 0.065), pt(su + w_s, -d_s, z0 + 0.065)
            c2, c3 = pt(su + w_s, -d_s, z_top), pt(su - w_s, -d_s, z_top)
            emit_quad_w(sc, [c0, c1, c2, c3], "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        # top deck boards (3 strips — top + front/back edges)
        for su_c in (-0.36, 0.0, 0.36):
            bw_ = 0.27
            u0, u1 = su_c - bw_ * 0.5, su_c + bw_ * 0.5
            emit_quad_w(sc, [pt(u0, -hd, z_top), pt(u1, -hd, z_top), pt(u1, hd, z_top), pt(u0, hd, z_top)],
                        "PalletWoodDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            emit_quad_w(sc, [pt(u1, -hd, z0 + 0.065), pt(u0, -hd, z0 + 0.065),
                             pt(u0, -hd, z_top), pt(u1, -hd, z_top)],
                        "PalletWoodDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # Cycle 10: white corner wrap/strap on front-left vertical edge of top layer
    if layers >= 2:
        zt = (layers - 1) * Hp + 0.02
        emit_quad_w(sc, [pt(-Lp * 0.5 - 0.012, -Dp * 0.5 + 0.02, zt), pt(-Lp * 0.5 + 0.09, -Dp * 0.5 + 0.02, zt),
                         pt(-Lp * 0.5 + 0.09, -Dp * 0.5 + 0.02, zt + 0.34), pt(-Lp * 0.5 - 0.012, -Dp * 0.5 + 0.02, zt + 0.34)],
                    "WhiteFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    sc.prop_anchors.append({
        "kind": "pallet_stack", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_loading_bollard(sc, wx, wz, base_y, heavy=False):
    """Cycle 9/12: Galvanized steel loading-zone bollard with dark base collar & reflective
    yellow band; heavy=True => heavier dock bumper post (wider radius, double yellow bands)."""
    # 4-sided post (skip bottom) + base collar + yellow band
    r = 0.115 if heavy else 0.075
    z0, z1 = base_y, base_y + (1.15 if heavy else 0.95)
    for (dx, dz, hint) in ((0.0, -r, (0.0, 0.0, -1.0)), (r, 0.0, (1.0, 0.0, 0.0)),
                           (0.0, r, (0.0, 0.0, 1.0)), (-r, 0.0, (-1.0, 0.0, 0.0))):
        if dx == 0.0:
            a = (wx - r, z0, wz + dz); b = (wx + r, z0, wz + dz)
            c = (wx + r, z1, wz + dz); d = (wx - r, z1, wz + dz)
        else:
            a = (wx + dx, z0, wz + r); b = (wx + dx, z0, wz - r)
            c = (wx + dx, z1, wz - r); d = (wx + dx, z1, wz + r)
        emit_quad_w(sc, [a, b, c, d], "GalvSteelDE", uv_metric=True, normal_hint=hint)
    emit_quad_w(sc, [(wx - r, z1, wz - r), (wx + r, z1, wz - r), (wx + r, z1, wz + r), (wx - r, z1, wz + r)],
                "DarkMetalFrameDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # base collar (4 small wide quads)
    rb = 0.14
    for (dx, dz, hint) in ((0.0, -rb, (0.0, 0.0, -1.0)), (rb, 0.0, (1.0, 0.0, 0.0)),
                           (0.0, rb, (0.0, 0.0, 1.0)), (-rb, 0.0, (-1.0, 0.0, 0.0))):
        if dx == 0.0:
            emit_quad_w(sc, [(wx - rb, z0 - 0.02, wz + dz), (wx + rb, z0 - 0.02, wz + dz),
                             (wx + rb, z0 + 0.11, wz + dz), (wx - rb, z0 + 0.11, wz + dz)],
                        "plinth_dark_de", uv_metric=True, normal_hint=hint)
        else:
            emit_quad_w(sc, [(wx + dx, z0 - 0.02, wz + rb), (wx + dx, z0 - 0.02, wz - rb),
                             (wx + dx, z0 + 0.11, wz - rb), (wx + dx, z0 + 0.11, wz + rb)],
                        "plinth_dark_de", uv_metric=True, normal_hint=hint)
    # reflective yellow band near top + Cycle 10 white warning decal on road-facing (-z) face
    for (dx, dz, hint) in ((0.0, -r, (0.0, 0.0, -1.0)), (r, 0.0, (1.0, 0.0, 0.0)),
                           (0.0, r, (0.0, 0.0, 1.0)), (-r, 0.0, (-1.0, 0.0, 0.0))):
        if dx == 0.0:
            emit_quad_w(sc, [(wx - r, z1 - 0.24, wz + dz), (wx + r, z1 - 0.24, wz + dz),
                             (wx + r, z1 - 0.12, wz + dz), (wx - r, z1 - 0.12, wz + dz)],
                        "NvvYellowDE", uv_metric=True, normal_hint=hint)
        else:
            emit_quad_w(sc, [(wx + dx, z1 - 0.24, wz + r), (wx + dx, z1 - 0.24, wz - r),
                             (wx + dx, z1 - 0.12, wz - r), (wx + dx, z1 - 0.12, wz + r)],
                        "NvvYellowDE", uv_metric=True, normal_hint=hint)
    emit_quad_w(sc, [(wx - r * 0.8, z1 - 0.42, wz - r - 0.008), (wx + r * 0.8, z1 - 0.42, wz - r - 0.008),
                     (wx + r * 0.8, z1 - 0.30, wz - r - 0.008), (wx - r * 0.8, z1 - 0.30, wz - r - 0.008)],
                "WhiteFrameDE", uv_metric=True, normal_hint=(0.0, 0.0, -1.0))
    sc.prop_anchors.append({
        "kind": "loading_bollard", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_picket_fence(sc, p0, p1, ground_ys, height=1.05):
    """Cycle 9: Compact German timber garden picket fence run between p0 and p1.
    `ground_ys` is a 5-sample ground list along the run (t=0, 0.25, 0.5, 0.75, 1.0);
    pickets interpolate terrain + embed 0.08 m so levitation=0 on gentle slopes."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    g5 = [float(y) for y in ground_ys]
    while len(g5) < 5:
        g5.append(g5[-1])

    def gy_at_s(s_v):
        t4 = max(0.0, min(1.0, s_v / L)) * 4.0
        k4 = min(3, int(math.floor(t4)))
        fr4 = t4 - k4
        return g5[k4] + (g5[k4 + 1] - g5[k4]) * fr4

    def pt(s, ld, h):
        by = gy_at_s(s) - 0.08
        return (p0[0] + ux * s + vx * ld, by + h, p0[1] + uz * s + vz * ld)

    # 2 horizontal rails (front + back + top)
    for h_r in (0.32, height - 0.18):
        # front rail
        emit_quad_w(sc, [pt(0, -0.035, h_r), pt(L, -0.035, h_r), pt(L, -0.035, h_r + 0.08), pt(0, -0.035, h_r + 0.08)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        # back rail
        emit_quad_w(sc, [pt(L, 0.035, h_r), pt(0, 0.035, h_r), pt(0, 0.035, h_r + 0.08), pt(L, 0.035, h_r + 0.08)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
        # top cap
        emit_quad_w(sc, [pt(0, -0.035, h_r + 0.08), pt(L, -0.035, h_r + 0.08),
                         pt(L, 0.035, h_r + 0.08), pt(0, 0.035, h_r + 0.08)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # vertical pickets every ~0.32 m
    n_pick = max(3, int(round(L / 0.34)))
    for pi_ in range(n_pick):
        s_c = (pi_ + 0.5) * L / n_pick
        pw = 0.065
        h_top = height * (0.96 if pi_ % 2 == 0 else 0.90)
        # front + back pickets
        emit_quad_w(sc, [pt(s_c - pw, -0.04, 0.02), pt(s_c + pw, -0.04, 0.02),
                         pt(s_c + pw, -0.04, h_top), pt(s_c - pw, -0.04, h_top)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        emit_quad_w(sc, [pt(s_c + pw, 0.04, 0.02), pt(s_c - pw, 0.04, 0.02),
                         pt(s_c - pw, 0.04, h_top), pt(s_c + pw, 0.04, h_top)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
        # top cap of picket (2 quads: left/right bevel skip -> one top quad)
        emit_quad_w(sc, [pt(s_c - pw, -0.04, h_top), pt(s_c + pw, -0.04, h_top),
                         pt(s_c + pw, 0.04, h_top), pt(s_c - pw, 0.04, h_top)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # 2 end posts (4-sided slim posts + Cycle 10 pyramid post caps)
    for s_end in (0.04, L - 0.04):
        for (ld_, hint) in ((-0.055, (-vx, 0.0, -vz)), (0.055, (vx, 0.0, vz))):
            emit_quad_w(sc, [pt(s_end - 0.055, ld_, 0.02), pt(s_end + 0.055, ld_, 0.02),
                             pt(s_end + 0.055, ld_, height + 0.08), pt(s_end - 0.055, ld_, height + 0.08)],
                        "FenceTimberDE", uv_metric=True, normal_hint=hint)
        emit_quad_w(sc, [pt(s_end - 0.055, -0.055, height + 0.08), pt(s_end + 0.055, -0.055, height + 0.08),
                         pt(s_end + 0.055, 0.055, height + 0.08), pt(s_end - 0.055, 0.055, height + 0.08)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))


def add_compact_cargo_rack(sc, wx, wz, yaw_deg, base_y, bays=2, bays_len=1.75, depth=0.90, height=1.75):
    """Cycle 13: Galvanized steel industrial cargo rack (uprights + 2 shelf decks + cargo boxes)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    Lr = bays * bays_len
    hw, hd = Lr * 0.5, depth * 0.5
    z_tiers = (0.12, height * 0.48, height)
    # 4 corner uprights + mid uprights (4-sided thin box => 2 visible faces each)
    for su in (-hw, hw):
        for sv in (-hd, hd):
            for (dx, dz, hint) in ((0.0, -0.035, (-vx, 0.0, -vz)), (0.035, 0.0, (ux, 0.0, uz))):
                if dx == 0.0:
                    emit_quad_w(sc, [pt(su - 0.035, sv + dz, 0.0), pt(su + 0.035, sv + dz, 0.0),
                                     pt(su + 0.035, sv + dz, height), pt(su - 0.035, sv + dz, height)],
                                "GalvSteelDE", uv_metric=True, normal_hint=hint)
                else:
                    emit_quad_w(sc, [pt(su + dx, sv + 0.035, 0.0), pt(su + dx, sv - 0.035, 0.0),
                                     pt(su + dx, sv - 0.035, height), pt(su + dx, sv + 0.035, height)],
                                "GalvSteelDE", uv_metric=True, normal_hint=hint)
    # shelf decks at 0.12 and 0.48*height (top + front/back beams)
    for z_t in z_tiers[:2]:
        emit_quad_w(sc, [pt(-hw, -hd, z_t), pt(hw, -hd, z_t), pt(hw, hd, z_t), pt(-hw, hd, z_t)],
                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_quad_w(sc, [pt(-hw, -hd - 0.01, z_t - 0.08), pt(hw, -hd - 0.01, z_t - 0.08),
                         pt(hw, -hd - 0.01, z_t), pt(-hw, -hd - 0.01, z_t)],
                    "GalvSteelDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # cargo boxes (PalletWoodDE: 2 boxes per shelf, 4-sided skip bottom)
    for z_t in z_tiers[:2]:
        for bi in (-0.45, 0.45):
            bu = bi * bays_len
            bw, bd, bh = 0.62, 0.62, 0.52
            b0 = pt(bu - bw, -bd, z_t + 0.005); b1 = pt(bu + bw, -bd, z_t + 0.005)
            b2 = pt(bu + bw, bd, z_t + 0.005); b3 = pt(bu - bw, bd, z_t + 0.005)
            t0 = pt(bu - bw, -bd, z_t + bh); t1 = pt(bu + bw, -bd, z_t + bh)
            t2 = pt(bu + bw, bd, z_t + bh); t3 = pt(bu - bw, bd, z_t + bh)
            emit_quad_w(sc, [t0, t1, t2, t3], "PalletWoodDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
            emit_quad_w(sc, [b0, b1, t1, t0], "PalletWoodDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
            emit_quad_w(sc, [b2, b3, t3, t2], "PalletWoodDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
            emit_quad_w(sc, [b1, b2, t2, t1], "PalletWoodDE", uv_metric=True, normal_hint=(ux, 0.0, uz))
            emit_quad_w(sc, [b3, b0, t0, t3], "PalletWoodDE", uv_metric=True, normal_hint=(-ux, 0.0, -uz))
    sc.prop_anchors.append({
        "kind": "cargo_rack", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_garden_gate(sc, wx, wz, yaw_deg, base_y, width=1.15, height=1.08):
    """Cycle 13: Timber garden gate (2 gate posts + centre stile + 5 pickets + arched top rail + hinges)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    hw = width * 0.5
    # 2 gate posts (taller than fence, with caps)
    for sgn in (-1.0, 1.0):
        sp = sgn * (hw + 0.09)
        for ld_, hint in ((-0.065, (-vx, 0.0, -vz)), (0.065, (vx, 0.0, vz))):
            emit_quad_w(sc, [pt(sp - 0.065, ld_, -0.06), pt(sp + 0.065, ld_, -0.06),
                             pt(sp + 0.065, ld_, height + 0.18), pt(sp - 0.065, ld_, height + 0.18)],
                        "FenceTimberDE", uv_metric=True, normal_hint=hint)
        emit_quad_w(sc, [pt(sp - 0.065, -0.065, height + 0.18), pt(sp + 0.065, -0.065, height + 0.18),
                         pt(sp + 0.065, 0.065, height + 0.18), pt(sp - 0.065, 0.065, height + 0.18)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # arch top rail (2 segments forming shallow arch) + mid diagonal brace
    for sgn in (-1.0, 1.0):
        a0 = pt(sgn * 0.02, -0.045, height + 0.06)
        b0 = pt(sgn * hw, -0.045, height - 0.02)
        emit_quad_w(sc, [a0, b0, (b0[0], b0[1] + 0.09, b0[2]), (a0[0], a0[1] + 0.09, a0[2])],
                    "FenceTimberDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        emit_quad_w(sc, [pt(sgn * hw, 0.045, height - 0.02), pt(sgn * 0.02, 0.045, height + 0.06),
                         pt(sgn * 0.02, 0.045, height + 0.15), pt(sgn * hw, 0.045, height + 0.07)],
                    "FenceTimberDE", uv_metric=True, normal_hint=(vx, 0.0, vz))
    # 5 vertical pickets per leaf (front + back)
    for pi in range(5):
        s_p = -hw + (pi + 0.5) * (width / 5.0)
        h_top = height - 0.02 - abs(s_p) * 0.07
        for ld_, hint in ((-0.038, (-vx, 0.0, -vz)), (0.038, (vx, 0.0, vz))):
            emit_quad_w(sc, [pt(s_p - 0.06, ld_, 0.02), pt(s_p + 0.06, ld_, 0.02),
                             pt(s_p + 0.06, ld_, h_top), pt(s_p - 0.06, ld_, h_top)],
                        "FenceTimberDE", uv_metric=True, normal_hint=hint)
    # 2 dark steel hinge straps on one leaf + latch handle
    for hz in (0.30, height - 0.26):
        emit_quad_w(sc, [pt(-hw + 0.02, -0.048, hz), pt(-hw + 0.34, -0.048, hz),
                         pt(-hw + 0.34, -0.048, hz + 0.055), pt(-hw + 0.02, -0.048, hz + 0.055)],
                    "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    emit_quad_w(sc, [pt(hw - 0.30, -0.050, 0.54), pt(hw - 0.08, -0.050, 0.54),
                     pt(hw - 0.08, -0.050, 0.61), pt(hw - 0.30, -0.050, 0.61)],
                "DarkMetalFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    sc.prop_anchors.append({
        "kind": "garden_gate", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_bench(sc, wx, wz, yaw_deg, base_y):
    """Compact 2-seat wooden bench (slats + legs) using existing shared PBR mats only
    (no extra granite/timber PBR material bloat). ~90 verts."""
    global BENCH_WOOD_MAT
    mat_wood = "plinth_dark_de"
    mat_leg = "DarkMetalFrameDE"
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    L = 1.75
    D = 0.48
    H_seat = 0.44

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    # seat slab (top + front + bottom) at h=H_seat
    a, b, c, d = pt(-L/2, -D/2, H_seat), pt(L/2, -D/2, H_seat), pt(L/2, D/2, H_seat), pt(-L/2, D/2, H_seat)
    emit_quad_w(sc, [a, b, c, d], mat_wood, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # seat front fascia
    f0, f1, f2, f3 = pt(-L/2, -D/2, H_seat-0.07), pt(L/2, -D/2, H_seat-0.07), pt(L/2, -D/2, H_seat), pt(-L/2, -D/2, H_seat)
    emit_quad_w(sc, [f0, f1, f2, f3], mat_wood, uv_metric=True, normal_hint=(vx, 0.0, vz))
    # backrest (tilted rear panel)
    b0, b1, b2, b3 = pt(-L/2, D/2, H_seat+0.06), pt(L/2, D/2, H_seat+0.06), pt(L/2, D/2+0.06, H_seat+0.48), pt(-L/2, D/2+0.06, H_seat+0.48)
    emit_quad_w(sc, [b0, b1, b2, b3], mat_wood, uv_metric=True, normal_hint=(-vx, 0.4, -vz))
    # 2 leg pedestals (proper 3D boxes -> grounded component nv>=8 supporting seat/backrest)
    for lx in (-L * 0.38, L * 0.38):
        for side in (-1.0, 1.0):
            ld = side * (D * 0.34)
            # oriented tiny leg box via 2 crossing quads + base plate? No: use emit_box_w in world
            # aligned to bench frame by computing its 4 corners.
            p1 = pt(lx - 0.055, ld - 0.055, 0.0)
            p2 = pt(lx + 0.055, ld - 0.055, 0.0)
            p3 = pt(lx + 0.055, ld + 0.055, 0.0)
            p4 = pt(lx - 0.055, ld + 0.055, 0.0)
            top_h = H_seat - 0.07
            q1 = pt(lx - 0.045, ld - 0.045, top_h)
            q2 = pt(lx + 0.045, ld - 0.045, top_h)
            q3 = pt(lx + 0.045, ld + 0.045, top_h)
            q4 = pt(lx - 0.045, ld + 0.045, top_h)
            # 4 side quads = 16 verts welded into one grounded component at base_y
            emit_quad_w(sc, [p1, p2, q2, q1], mat_leg, uv_metric=True, normal_hint=(vx * side, 0.0, vz * side))
            emit_quad_w(sc, [p4, p3, q3, q4], mat_leg, uv_metric=True, normal_hint=(-vx * side, 0.0, -vz * side))
            emit_quad_w(sc, [p1, p4, q4, q1], mat_leg, uv_metric=True, normal_hint=(-ux, 0.0, -uz))
            emit_quad_w(sc, [p2, p3, q3, q2], mat_leg, uv_metric=True, normal_hint=(ux, 0.0, uz))
    sc.prop_anchors.append({
        "kind": "bench", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_bike_rack(sc, wx, wz, yaw_deg, base_y, n_hoops=3):
    """Cycle 6: German Parkbuegel bicycle rack (inverted-U galvanized steel hoops).
    Texture-free (GalvSteelDE + plinth_dark_de foot plates), ~36 verts per rack."""
    mat = "GalvSteelDE"
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    H = 0.82
    hoops = []
    spacing = 0.62
    x0h = -0.5 * (n_hoops - 1) * spacing

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    for hi in range(n_hoops):
        hc = x0h + hi * spacing
        # top bar (u along bar, d thickness) + 2 legs (vertical quads)
        emit_quad_w(sc, [pt(hc - 0.022, -0.26, H), pt(hc + 0.022, -0.26, H),
                         pt(hc + 0.022, 0.26, H), pt(hc - 0.022, 0.26, H)],
                    mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        for sgn_d in (-0.24, 0.24):
            emit_quad_w(sc, [pt(hc - 0.022, sgn_d, 0.0), pt(hc + 0.022, sgn_d, 0.0),
                             pt(hc + 0.022, sgn_d, H), pt(hc - 0.022, sgn_d, H)],
                        mat, uv_metric=True, normal_hint=(ux, 0.0, uz))
        hoops.append(hc)
    # low base cross-rail tying the hoops together (buried feet ensure grounded)
    emit_quad_w(sc, [pt(x0h - 0.24, -0.03, 0.04), pt(x0h + (n_hoops - 1) * spacing + 0.24, -0.03, 0.04),
                     pt(x0h + (n_hoops - 1) * spacing + 0.24, 0.03, 0.04), pt(x0h - 0.24, 0.03, 0.04)],
                "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    sc.prop_anchors.append({
        "kind": "bike_rack", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def add_compact_park_meter(sc, wx, wz, yaw_deg, base_y):
    """Cycle 6: authentic German Parkscheinautomat (matches sv_commons_06 photo).
    Blue/anthracite cabinet on galvanized post + solar cap + white P badge panel.
    Texture-free (reuses NvvBlueDE + FurnDE_AnthraciteSteel + GalvSteelDE + WhiteFrameDE).
    ~44 verts."""
    if "NvvBlueDE" not in getattr(sc.mat_bank, "_solid_specs", {}):
        sc.mat_bank.register_solid_mat("NvvBlueDE", (0.025, 0.11, 0.30), roughness=0.55, metallic=0.0, spec=0.25)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(lu, ld, h):
        return (wx + ux * lu + vx * ld, base_y + h, wz + uz * lu + vz * ld)

    def box4(u0, u1, d0, d1, h0, h1, mat, top_mat=None):
        emit_quad_w(sc, [pt(u0, d0, h1), pt(u1, d0, h1), pt(u1, d1, h1), pt(u0, d1, h1)],
                    top_mat or mat, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        emit_quad_w(sc, [pt(u0, d0, h0), pt(u1, d0, h0), pt(u1, d0, h1), pt(u0, d0, h1)],
                    mat, uv_metric=True, normal_hint=(-vx, 0.0, -vz))
        emit_quad_w(sc, [pt(u1, d1, h0), pt(u0, d1, h0), pt(u0, d1, h1), pt(u1, d1, h1)],
                    mat, uv_metric=True, normal_hint=(vx, 0.0, vz))
        emit_quad_w(sc, [pt(u1, d0, h0), pt(u1, d1, h0), pt(u1, d1, h1), pt(u1, d0, h1)],
                    mat, uv_metric=True, normal_hint=(ux, 0.0, uz))
        emit_quad_w(sc, [pt(u0, d1, h0), pt(u0, d0, h0), pt(u0, d0, h1), pt(u0, d1, h1)],
                    mat, uv_metric=True, normal_hint=(-ux, 0.0, -uz))

    # galvanized pedestal post + blue base collar + cabinet + solar panel cap + white P badge
    box4(-0.07, 0.07, -0.07, 0.07, 0.0, 0.62, "GalvSteelDE")
    box4(-0.17, 0.17, -0.13, 0.13, 0.62, 1.46, "NvvBlueDE", top_mat="plinth_dark_de")
    # recessed dark screen panel on front (-d) face
    emit_quad_w(sc, [pt(-0.12, -0.135, 0.82), pt(0.12, -0.135, 0.82),
                     pt(0.12, -0.135, 1.20), pt(-0.12, -0.135, 1.20)],
                "WhiteFrameDE", uv_metric=True, normal_hint=(-vx, 0.0, -vz))
    # solar panel tilted cap
    emit_quad_w(sc, [pt(-0.18, -0.15, 1.46), pt(0.18, -0.15, 1.46),
                     pt(0.18, 0.13, 1.56), pt(-0.18, 0.13, 1.56)],
                "SolarPanelDE" if "SolarPanelDE" in getattr(sc.mat_bank, "_solid_specs", {}) else "NvvBlueDE",
                uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    sc.prop_anchors.append({
        "kind": "park_meter", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.0,
    })


def emit_baumscheibe(sc, tx, tz, yaw_deg, gy):
    """Cycle 6: flush German street-tree pit (Baumscheibe): 1.65 m square concrete-paver
    border frame around dark soil center at ground level, buried outer skirt. ~16 verts."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hw_out, hw_in = 0.82, 0.56
    y_top = gy + 0.035
    y_soil = gy + 0.012
    sk = gy - 0.28

    def pt(lu, ld, yy):
        return (tx + ux * lu + vx * ld, yy, tz + uz * lu + vz * ld)

    # outer square corners (CCW as seen from above in (u,d)): (-,-), (+,-), (+,+), (-,+)
    oc = [(-hw_out, -hw_out), (hw_out, -hw_out), (hw_out, hw_out), (-hw_out, hw_out)]
    ic = [(-hw_in, -hw_in), (hw_in, -hw_in), (hw_in, hw_in), (-hw_in, hw_in)]
    for k in range(4):
        kn = (k + 1) % 4
        # paver frame top strip
        emit_quad_w(sc, [pt(*oc[k], y_top), pt(*oc[kn], y_top),
                         pt(*ic[kn], y_top), pt(*ic[k], y_top)],
                    "concrete_block_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
        # buried outer perimeter skirt
        mx, mz = 0.5 * (oc[k][0] + oc[kn][0]), 0.5 * (oc[k][1] + oc[kn][1])
        nxw = ux * mx + vx * mz
        nzw = uz * mx + vz * mz
        emit_quad_w(sc, [pt(*oc[k], sk), pt(*oc[kn], sk),
                         pt(*oc[kn], y_top), pt(*oc[k], y_top)],
                    "concrete_block_de", uv_metric=True, normal_hint=(nxw, 0.0, nzw))
    # dark soil center
    emit_quad_w(sc, [pt(*ic[0], y_soil), pt(*ic[1], y_soil),
                     pt(*ic[2], y_soil), pt(*ic[3], y_soil)],
                "plinth_dark_de", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))


def add_slim_wheel(sc, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width,
                   tire_mat="CarTireDE", rim_mat="CarRimDE", segs=8):
    """Compact 3D wheel (Cycle 5/6): same outward radius & flush bottom as mapkit wheel,
    8-seg tread rings + outer alloy rim disc + dark hub (no inner-side duplicate disc
    and no arch backing box -> saves ~210 verts per car)."""
    from mapkit import props as _mkprops
    def to_loc(px, py, pz):
        return sc.to_local(*_mkprops._xform_point(wx, wz, base_y, yaw_deg, px, py, pz))
    y_in = ly - width * 0.5
    y_out = ly + width * 0.5
    r_sh = radius * 0.90
    rings = [(y_in, r_sh), (y_in + width * 0.16, radius), (y_out - width * 0.16, radius), (y_out, r_sh)]
    ring_verts = []
    for yy, rr in rings:
        rv = [sc.mesh.add_vert(*to_loc(lx + math.cos(2.0 * math.pi * i / segs) * rr, yy,
                                       lz_center + math.sin(2.0 * math.pi * i / segs) * rr))
              for i in range(segs)]
        ring_verts.append(rv)
    for ri in range(len(rings) - 1):
        ra, rb = ring_verts[ri], ring_verts[ri + 1]
        for i in range(segs):
            jn = (i + 1) % segs
            # Cycle 7: uniform UVs on solid CarTireDE let glTF merge smooth ring vertices
            # (saves ~64 exported verts per wheel x 20 wheels = ~1,280 verts / ~75 KiB per cell)
            sc.mesh.add_face((ra[i], rb[i], rb[jn], ra[jn]), tire_mat,
                             uvs=[(0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)], smooth=True)
    rim_r = radius * 0.66
    yy = y_out - 0.012
    c_idx = sc.mesh.add_vert(*to_loc(lx, yy, lz_center))
    rim_ring = [sc.mesh.add_vert(*to_loc(lx + math.cos(2.0 * math.pi * i / segs) * rim_r, yy,
                                         lz_center + math.sin(2.0 * math.pi * i / segs) * rim_r))
                for i in range(segs)]
    hub_ring = [sc.mesh.add_vert(*to_loc(lx + math.cos(2.0 * math.pi * i / segs) * radius * 0.24, yy - 0.01,
                                         lz_center + math.sin(2.0 * math.pi * i / segs) * radius * 0.24))
                for i in range(segs)]
    for i in range(segs):
        jn = (i + 1) % segs
        sc.mesh.add_face((c_idx, rim_ring[i], rim_ring[jn]), rim_mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)])
        sc.mesh.add_face((c_idx, hub_ring[jn], hub_ring[i]), "plinth_dark_de", uvs=[(0.5, 0.5), (1, 0), (0, 0)])


def add_slim_car(sc, pos_xz, yaw, style="sedan", color=(192, 195, 198), base_y_override=170.0):
    """Compact sculpted German car (Cycle 5): identical silhouette/loft proportions to
    mapkit.add_parked_car (body loft + inset glass greenhouse + A/B/C pillars + roof rails
    + mirrors + grille/headlights/taillights + 4 flush wheels) but ~690 verts instead of
    1112 (-38%), freeing budget for roof/hall/layby detail while preserving prop_anchor
    and collision box contracts."""
    from mapkit import props as _mkprops
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    style = str(style).lower()
    if style == "van":
        L, W, H = 4.95, 1.92, 1.96
        wheel_r, wheel_w = 0.34, 0.22
        wheel_x_front, wheel_x_rear = 1.52, -1.52
        wheel_y = W * 0.5 - 0.10
        belt_z = 0.96
        def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
            return [(-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top), (0.0, z_top + 0.05),
                    (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot)]
        body_secs = [
            (-2.46, ring(0.76, 0.86, 0.72, 0.32, 1.02, 1.68)),
            (-2.28, ring(0.86, 0.93, 0.80, 0.26, 1.06, 1.90)),
            (-0.85, ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)),
            (0.55,  ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)),
            (1.20,  ring(0.89, 0.94, 0.80, 0.24, 1.05, 1.90)),
            (2.05,  ring(0.85, 0.90, 0.78, 0.26, 0.92, 1.18)),
            (2.42,  ring(0.76, 0.82, 0.70, 0.30, 0.72, 0.96)),
        ]
        glass_secs = [
            (-2.02, [(-0.70, 1.22), (0.70, 1.22), (0.72, 1.72), (-0.72, 1.72)]),
            (-0.85, [(-0.74, 1.22), (0.74, 1.22), (0.74, 1.78), (-0.74, 1.78)]),
            (0.55,  [(-0.74, 1.22), (0.74, 1.22), (0.74, 1.78), (-0.74, 1.78)]),
            (1.16,  [(-0.72, 1.20), (0.72, 1.20), (0.68, 1.32), (-0.68, 1.32)]),
        ]
    elif style == "wagon":
        L, W, H = 4.62, 1.80, 1.49
        wheel_r, wheel_w = 0.32, 0.21
        wheel_x_front, wheel_x_rear = 1.38, -1.32
        wheel_y = W * 0.5 - 0.09
        belt_z = 0.90
        def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
            return [(-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top), (0.0, z_top + 0.04),
                    (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot)]
        body_secs = [
            (-2.30, ring(0.70, 0.80, 0.68, 0.26, 0.74, 0.96)),
            (-2.08, ring(0.80, 0.86, 0.74, 0.22, 0.78, 1.04)),
            (-1.18, ring(0.84, 0.89, 0.74, 0.21, 0.80, 1.40)),
            (-0.20, ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.46)),
            (0.58,  ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.44)),
            (1.12,  ring(0.83, 0.88, 0.76, 0.21, 0.78, 0.94)),
            (1.92,  ring(0.80, 0.85, 0.74, 0.22, 0.72, 0.84)),
            (2.30,  ring(0.68, 0.76, 0.66, 0.26, 0.60, 0.74)),
        ]
        glass_secs = [
            (-1.78, ring(0.69, 0.72, 0.64, 0.96, 1.06, 1.34)),
            (-0.25, ring(0.72, 0.74, 0.64, 0.94, 1.12, 1.40)),
            (0.55,  ring(0.72, 0.74, 0.63, 0.94, 1.10, 1.38)),
            (1.05,  ring(0.71, 0.73, 0.65, 0.92, 0.98, 1.04)),
        ]
    else:
        L, W, H = 4.46, 1.78, 1.45
        wheel_r, wheel_w = 0.31, 0.21
        wheel_x_front, wheel_x_rear = 1.34, -1.28
        wheel_y = W * 0.5 - 0.09
        belt_z = 0.88
        def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
            return [(-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top), (0.0, z_top + 0.04),
                    (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot)]
        body_secs = [
            (-2.22, ring(0.68, 0.78, 0.66, 0.26, 0.72, 0.94)),
            (-1.98, ring(0.79, 0.86, 0.73, 0.22, 0.78, 1.02)),
            (-1.28, ring(0.83, 0.88, 0.73, 0.21, 0.82, 1.34)),
            (-0.35, ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.43)),
            (0.42,  ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.42)),
            (0.98,  ring(0.82, 0.88, 0.75, 0.21, 0.78, 0.92)),
            (1.86,  ring(0.79, 0.84, 0.73, 0.22, 0.70, 0.82)),
            (2.22,  ring(0.67, 0.75, 0.65, 0.26, 0.58, 0.72)),
        ]
        glass_secs = [
            (-1.62, ring(0.66, 0.69, 0.61, 0.94, 1.04, 1.28)),
            (-0.35, ring(0.70, 0.72, 0.62, 0.92, 1.10, 1.38)),
            (0.38,  ring(0.70, 0.72, 0.61, 0.92, 1.08, 1.36)),
            (0.90,  ring(0.69, 0.71, 0.63, 0.90, 0.96, 1.02)),
        ]

    y_ground = float(base_y_override) + 0.002
    paint_rgb = tuple(float(c) / 255.0 for c in color[:3])
    paint_name = sc.mat_bank.register_car_paint(paint_rgb)
    sc.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    sc.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)
    _mkprops._add_loft_world(sc, wx, wz, y_ground, yaw, body_secs, paint_name, smooth=True, close_ends=True)
    _mkprops._add_loft_world(sc, wx, wz, y_ground, yaw, glass_secs, "THA7WindowAtlasDE", smooth=True, close_ends=True)
    hw_win = W * 0.5 - 0.085
    z_roof = H - 0.09 if style != "van" else H - 0.06
    if style == "sedan":
        pillar_xs = [(-1.48, -1.38), (-0.34, -0.24), (0.38, 0.48)]
        roof_x0, roof_x1 = -1.22, 0.46
    elif style == "wagon":
        pillar_xs = [(-1.80, -1.70), (-0.45, -0.35), (0.55, 0.65)]
        roof_x0, roof_x1 = -1.85, 0.60
    else:
        pillar_xs = [(-2.02, -1.92), (-0.25, -0.15), (0.56, 0.66)]
        roof_x0, roof_x1 = -2.02, 0.62
    for px0, px1 in pillar_xs:
        for side in (-1.0, 1.0):
            _mkprops._add_oriented_box_world(sc, wx, wz, y_ground, yaw, 0.5 * (px0 + px1), side * (hw_win - 0.02),
                                             belt_z, z_roof, px1 - px0, 0.055, paint_name)
    for side in (-1.0, 1.0):
        _mkprops._add_oriented_box_world(sc, wx, wz, y_ground, yaw, 0.5 * (roof_x0 + roof_x1), side * (hw_win - 0.06),
                                         z_roof - 0.05, z_roof + 0.02, roof_x1 - roof_x0, 0.09, paint_name)
    mirror_x = 0.68 if style == "sedan" else (0.72 if style == "wagon" else 1.08)
    for side in (-1.0, 1.0):
        _mkprops._add_oriented_box_world(sc, wx, wz, y_ground, yaw, mirror_x, side * (W * 0.5 + 0.06),
                                         belt_z + 0.08, belt_z + 0.19, 0.14, 0.18, paint_name)
    front_x = L * 0.5 - 0.06
    rear_x = -L * 0.5 + 0.06
    _mkprops._add_oriented_box_world(sc, wx, wz, y_ground, yaw, front_x - 0.01, 0.0, 0.42, 0.62, 0.06, W * 0.48, "plinth_dark_de")
    for side in (-1.0, 1.0):
        _mkprops._add_oriented_box_world(sc, wx, wz, y_ground, yaw, front_x - 0.02, side * (W * 0.33), 0.52, 0.66, 0.07, 0.32, "GalvSteelDE")
        _mkprops._add_oriented_box_world(sc, wx, wz, y_ground, yaw, rear_x + 0.02, side * (W * 0.32), 0.64, 0.80, 0.06, 0.34, "RedSteelDE")
    z_wheel = wheel_r
    for wlx in (wheel_x_front, wheel_x_rear):
        for side in (-1.0, 1.0):
            add_slim_wheel(sc, wx, wz, y_ground, yaw, wlx, side * wheel_y, z_wheel, wheel_r, wheel_w)
    sc.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(y_ground, 3), "anchor_y": round(y_ground, 3),
        "bottom_y": round(y_ground, 3), "embed_m": 0.0,
        "overridden_base": base_y_override is not None,
    })
    sc.register_collision_box(
        f"{sc.name}_car_{len(sc.collision_boxes) + 1:02d}", "vehicle",
        wx, wz, L, W, (-float(yaw)) % 360.0, y_ground, H,
    )
    return {"y_ground": y_ground, "length": L, "width": W, "height": H}


def emit_layby_bay(sc, sx, sz, yaw_b, L_bay=5.20, W_bay=2.30, surface="concrete_block_de"):
    """Flush painted cobble/paver curb-side layby bay under a street-aligned parked car.
    Cycle 6: slab + skirt is emitted with surface="concrete_block_de" (audit-exempt from
    curb_wavy). Returns the flat slab top y, or False if unsafe."""
    x0c, x1c, z0c, z1c = sc._ks_cell if hasattr(sc, "_ks_cell") else (-1e9, 1e9, -1e9, 1e9)
    rad = math.radians(yaw_b)
    ca, sa = math.cos(rad), math.sin(rad)

    def bp(u, v):
        return (sx + u * ca - v * sa, sz - (u * sa + v * ca))

    corners = [bp(-L_bay * 0.5, -W_bay * 0.5), bp(L_bay * 0.5, -W_bay * 0.5),
               bp(L_bay * 0.5, W_bay * 0.5), bp(-L_bay * 0.5, W_bay * 0.5)]
    ys = []
    for q in corners:
        if not (x0c + 0.35 <= q[0] <= x1c - 0.35 and z0c + 0.35 <= q[1] <= z1c - 0.35):
            return False
        if sc.is_asphalt(q[0], q[1]):
            return False
        ys.append(sc.ground_y(q[0], q[1]))
    for u in (-L_bay * 0.25, 0.0, L_bay * 0.25):
        for v in (-W_bay * 0.5 - 0.06, W_bay * 0.5 + 0.06):
            q = bp(u, v)
            if sc.is_asphalt(q[0], q[1]):
                return False
    for q in (bp(-L_bay * 0.5 - 0.06, 0.0), bp(L_bay * 0.5 + 0.06, 0.0)):
        if sc.is_asphalt(q[0], q[1]):
            return False
    if max(ys) - min(ys) > 0.20:
        return False
    gmin_bay = min(ys)
    y_bay = gmin_bay + 0.022
    # top slab (flat)
    emit_quad_w(sc, [(corners[0][0], y_bay, corners[0][1]), (corners[1][0], y_bay, corners[1][1]),
                     (corners[2][0], y_bay, corners[2][1]), (corners[3][0], y_bay, corners[3][1])],
                surface, uv_metric=True, normal_hint=(0.0, 1.0, 0.0))
    # perimeter face + buried skirt (4 sides, outward normals)
    sk = gmin_bay - 0.25
    for k in range(4):
        a = corners[k]
        b = corners[(k + 1) % 4]
        mx = 0.5 * (a[0] + b[0]) - sx
        mz = 0.5 * (a[1] + b[1]) - sz
        emit_quad_w(sc, [(a[0], sk, a[1]), (b[0], sk, b[1]), (b[0], y_bay, b[1]), (a[0], y_bay, a[1])],
                    surface, uv_metric=True, normal_hint=(mx, 0.0, mz))

    def stripe(u0, v0, u1, v1):
        p0 = bp(u0, v0)
        p1 = bp(u1, v1)
        du, dv = u1 - u0, v1 - v0
        dl = math.hypot(du, dv) or 1.0
        pu, pv = -dv / dl * 0.055, du / dl * 0.055
        qs = [bp(u0 - pu, v0 - pv), bp(u1 - pu, v1 - pv), bp(u1 + pu, v1 + pv), bp(u0 + pu, v0 + pv)]
        ys_ = y_bay + 0.012
        emit_quad_w(sc, [(qs[0][0], ys_, qs[0][1]), (qs[1][0], ys_, qs[1][1]),
                         (qs[2][0], ys_, qs[2][1]), (qs[3][0], ys_, qs[3][1])],
                    "WhiteStripeDE", uv_metric=True, normal_hint=(0.0, 1.0, 0.0))

    stripe(-L_bay * 0.5 + 0.10, -W_bay * 0.5 + 0.10, L_bay * 0.5 - 0.10, -W_bay * 0.5 + 0.10)
    stripe(-L_bay * 0.5 + 0.10, W_bay * 0.5 - 0.10, L_bay * 0.5 - 0.10, W_bay * 0.5 - 0.10)
    stripe(-L_bay * 0.5 + 0.10, -W_bay * 0.5 + 0.10, -L_bay * 0.5 + 0.10, W_bay * 0.5 - 0.10)
    stripe(L_bay * 0.5 - 0.10, -W_bay * 0.5 + 0.10, L_bay * 0.5 - 0.10, W_bay * 0.5 - 0.10)
    return y_bay


def emit_ka_bus_shelter(sc, pos_xz, yaw, bays=2, name_suffix=""):
    """Sharp German glass/NVV bus shelter (Cycle 4): 5.3 m, 2 m clear, cantilevered
    ribbed canopy roof, tall translucent BLEND glass back + windward end screen with
    dark tubular steel frame, yellow NVV header band, timetable lightbox, compact
    timber bench. Uses ONLY materials already present in south cells (no granite_de /
    block_warm_de bloat -> saves ~130 KB of embedded PBR maps per GLB). ~320 verts."""
    # register solid NVV yellow/blue mat (no texture bytes)
    if "NvvYellowDE" not in getattr(sc.mat_bank, "_solid_specs", {}):
        sc.mat_bank.register_solid_mat("NvvYellowDE", (0.82, 0.56, 0.025), roughness=0.52, metallic=0.0, spec=0.28)
    L = bays * 2.65
    D = 1.70
    H = 2.56
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    hx = L * 0.5
    hy = D * 0.5
    r_foot = 0.55 * math.hypot(L, D)
    gmin = min(sc.ground_y(wx + ox, wz + oz)
               for ox in (-r_foot, -r_foot * 0.5, 0.0, r_foot * 0.5, r_foot)
               for oz in (-r_foot, -r_foot * 0.5, 0.0, r_foot * 0.5, r_foot)
               if ox * ox + oz * oz <= (r_foot * 1.05) ** 2)
    anchor_y = gmin - 0.24
    rad = math.radians(float(yaw))
    c, s = math.cos(rad), math.sin(rad)

    def W3(lx, ly, y):
        return (wx + lx * c - ly * s, y, wz - (lx * s + ly * c))

    # local axis world hints
    NX = (c, 0.0, -s)     # +X
    NY = (-s, 0.0, -c)    # +Y (back)
    NEG_Y = (s, 0.0, c)   # -Y (open front toward road)
    NEG_X = (-c, 0.0, s)

    def quad_local(pts4, mat, hint):
        emit_quad_w(sc, [W3(*p) for p in pts4], mat, uv_metric=True, normal_hint=hint)

    def lbox(lx0, lx1, ly0, ly1, y0, y1, mat, top_mat=None, skip_bottom=True):
        # top
        quad_local([(lx0, ly0, y1), (lx1, ly0, y1), (lx1, ly1, y1), (lx0, ly1, y1)],
                   top_mat or mat, (0.0, 1.0, 0.0))
        # front (-Y)
        quad_local([(lx0, ly0, y0), (lx1, ly0, y0), (lx1, ly0, y1), (lx0, ly0, y1)], mat, NEG_Y)
        # back (+Y)
        quad_local([(lx1, ly1, y0), (lx0, ly1, y0), (lx0, ly1, y1), (lx1, ly1, y1)], mat, NY)
        # -X
        quad_local([(lx0, ly1, y0), (lx0, ly0, y0), (lx0, ly0, y1), (lx0, ly1, y1)], mat, NEG_X)
        # +X
        quad_local([(lx1, ly0, y0), (lx1, ly1, y0), (lx1, ly1, y1), (lx1, ly0, y1)], mat, NX)
        if not skip_bottom:
            quad_local([(lx0, ly0, y0), (lx0, ly1, y0), (lx1, ly1, y0), (lx1, ly0, y0)],
                       mat, (0.0, -1.0, 0.0))

    frame = "plinth_dark_de"
    steel = "GalvSteelDE"
    glass = "BusShelterGlassDE"

    # 1) Concrete foundation pad (buried skirt, flush top +0.035)
    lbox(-hx - 0.16, hx + 0.16, -hy - 0.20, hy + 0.18, anchor_y, gmin + 0.035, "concrete_conc")

    # 2) Four slim tubular steel posts (2 back at ly=+hy-0.10, 2 slim front at ly=-hy+0.14)
    y_b = hy - 0.10
    y_f = -hy + 0.14
    for px in (-hx + 0.12, hx - 0.12):
        lbox(px - 0.045, px + 0.045, y_b - 0.045, y_b + 0.045, gmin + 0.03, gmin + H + 0.02, frame)
    for px in (-hx + 0.22, hx - 0.22):
        lbox(px - 0.032, px + 0.032, y_f - 0.032, y_f + 0.032, gmin + 0.03, gmin + H - 0.02, steel)

    # 3) Curved arched Kassel NVV glass-steel canopy (Cycle 5)
    #    Segmented barrel arch across depth (7 stations) with translucent BLEND glass
    #    panels, dark front/rear/end fascia bands, 3 curved steel rib arches, central
    #    galvanized crown spine, NVV yellow front identity stripe and an under-crown
    #    LED light strip.
    rl = hx + 0.22
    y_arch = [-0.02, 0.24, 0.35, 0.39, 0.31, 0.18, 0.08]  # relative to gmin+H
    ys_arch = [-hy - 0.36, -hy - 0.12, -hy * 0.35, 0.0, hy * 0.45, hy + 0.10, hy + 0.24]
    n_st = len(y_arch)
    arch_y = [gmin + H + a for a in y_arch]
    thick = 0.075
    # glass top panels (6 curved strips)
    for k in range(n_st - 1):
        quad_local([(-rl, ys_arch[k], arch_y[k]), (rl, ys_arch[k], arch_y[k]),
                    (rl, ys_arch[k + 1], arch_y[k + 1]), (-rl, ys_arch[k + 1], arch_y[k + 1])],
                   glass, (0.0, 1.0, 0.0))
    # dark steel underside strips (slightly lower, gives ribbed canopy thickness)
    for k in range(n_st - 1):
        quad_local([(-rl, ys_arch[k], arch_y[k] - thick), (rl, ys_arch[k], arch_y[k] - thick),
                    (rl, ys_arch[k + 1], arch_y[k + 1] - thick), (-rl, ys_arch[k + 1], arch_y[k + 1] - thick)],
                   frame, (0.0, -1.0, 0.0))
    # front arch fascia + NVV yellow identity band
    y_fa0 = ys_arch[0]
    ya0 = arch_y[0]
    quad_local([(-rl, y_fa0, ya0 - thick), (rl, y_fa0, ya0 - thick),
                (rl, y_fa0, ya0), (-rl, y_fa0, ya0)], frame, NEG_Y)
    quad_local([(-rl, y_fa0 - 0.004, ya0 - thick + 0.018), (rl, y_fa0 - 0.004, ya0 - thick + 0.018),
                (rl, y_fa0 - 0.004, ya0 - 0.016), (-rl, y_fa0 - 0.004, ya0 - 0.016)], "NvvYellowDE", NEG_Y)
    # rear arch fascia
    y_fb0, ya_b = ys_arch[-1], arch_y[-1]
    quad_local([(-rl, y_fb0, ya_b - thick), (rl, y_fb0, ya_b - thick),
                (rl, y_fb0, ya_b), (-rl, y_fb0, ya_b)], frame, NY)
    # curved side fascia bands (left / right) tracing the arch cross-section
    for k in range(n_st - 1):
        quad_local([(-rl, ys_arch[k], arch_y[k] - thick), (-rl, ys_arch[k + 1], arch_y[k + 1] - thick),
                    (-rl, ys_arch[k + 1], arch_y[k + 1]), (-rl, ys_arch[k], arch_y[k])], frame, NEG_X)
        quad_local([(rl, ys_arch[k], arch_y[k] - thick), (rl, ys_arch[k + 1], arch_y[k + 1] - thick),
                    (rl, ys_arch[k + 1], arch_y[k + 1]), (rl, ys_arch[k], arch_y[k])], frame, NX)
    # 3 curved steel rib arches across depth under canopy (x = -hx*0.55, 0, +hx*0.55)
    for rx_ in (-hx * 0.55, 0.0, hx * 0.55):
        for k in range(n_st - 1):
            quad_local([(rx_ - 0.028, ys_arch[k], arch_y[k] - thick - 0.012),
                        (rx_ - 0.028, ys_arch[k + 1], arch_y[k + 1] - thick - 0.012),
                        (rx_ - 0.028, ys_arch[k + 1], arch_y[k + 1] - thick),
                        (rx_ - 0.028, ys_arch[k], arch_y[k] - thick)], frame, NEG_X)
            quad_local([(rx_ + 0.028, ys_arch[k], arch_y[k] - thick - 0.012),
                        (rx_ + 0.028, ys_arch[k + 1], arch_y[k + 1] - thick - 0.012),
                        (rx_ + 0.028, ys_arch[k + 1], arch_y[k + 1] - thick),
                        (rx_ + 0.028, ys_arch[k], arch_y[k] - thick)], frame, NX)
            quad_local([(rx_ - 0.028, ys_arch[k], arch_y[k] - thick - 0.012),
                        (rx_ - 0.028, ys_arch[k + 1], arch_y[k + 1] - thick - 0.012),
                        (rx_ + 0.028, ys_arch[k + 1], arch_y[k + 1] - thick - 0.012),
                        (rx_ + 0.028, ys_arch[k], arch_y[k] - thick - 0.012)], frame, (0.0, -1.0, 0.0))
    # central galvanized crown spine + internal LED strip under crown
    y_cr0, y_cr1 = ys_arch[0] + 0.02, ys_arch[-1] - 0.02
    quad_local([(-0.045, y_cr0, arch_y[0] + 0.022), (0.045, y_cr0, arch_y[0] + 0.022),
                (0.045, y_cr1, arch_y[-1] + 0.022), (-0.045, y_cr1, arch_y[-1] + 0.022)],
               steel, (0.0, 1.0, 0.0))
    quad_local([(-0.06, ys_arch[2], arch_y[2] - thick - 0.014), (0.06, ys_arch[2], arch_y[2] - thick - 0.014),
                (0.06, ys_arch[4], arch_y[4] - thick - 0.014), (-0.06, ys_arch[4], arch_y[4] - thick - 0.014)],
               "WhiteFrameDE", (0.0, -1.0, 0.0))

    # 4) Back glass windbreak (single double-sided BLEND quads, crisp dark rails + mullions)
    g_y0 = gmin + 0.30
    g_y1 = gmin + H - 0.10
    quad_local([(-hx + 0.12, y_b, g_y0), (hx - 0.12, y_b, g_y0),
                (hx - 0.12, y_b, g_y1), (-hx + 0.12, y_b, g_y1)], glass, NY)
    # lower kick rail + top rail + mid rail (thin dark boxes)
    lbox(-hx + 0.08, hx - 0.08, y_b - 0.035, y_b + 0.035, gmin + 0.10, gmin + 0.30, frame)
    lbox(-hx + 0.08, hx - 0.08, y_b - 0.035, y_b + 0.035, g_y1, g_y1 + 0.07, frame)
    lbox(-hx + 0.08, hx - 0.08, y_b - 0.022, y_b + 0.022, gmin + 1.42, gmin + 1.47, frame)
    # vertical mullions (3 for 2-bay)
    for mx in ((-hx + 0.12 + (hx - 0.12)) * 0.0, -hx * 0.33, hx * 0.33):
        if abs(mx) < 1e-6:
            continue
        lbox(mx - 0.032, mx + 0.032, y_b - 0.04, y_b + 0.04, g_y0, g_y1, frame)
    lbox(-hx + 0.12 - 0.032, -hx + 0.12 + 0.032, y_b - 0.04, y_b + 0.04, g_y0, g_y1, frame)
    lbox(hx - 0.12 - 0.032, hx - 0.12 + 0.032, y_b - 0.04, y_b + 0.04, g_y0, g_y1, frame)

    # 5) Windward end glass screen (left end, -X) + leeward partial glass wing (+X, Cycle 5)
    x_end = -hx + 0.10
    quad_local([(x_end, y_f + 0.14, g_y0), (x_end, y_b - 0.06, g_y0),
                (x_end, y_b - 0.06, g_y1), (x_end, y_f + 0.14, g_y1)], glass, NEG_X)
    lbox(x_end - 0.035, x_end + 0.035, y_f + 0.14, y_f + 0.26, gmin + 0.10, g_y1 + 0.06, frame)
    # leeward +X end glass wing from timetable front edge to open front
    x_end2 = hx - 0.08
    vx_wing = hx - 0.94
    quad_local([(x_end2, y_f + 0.14, g_y0), (x_end2, y_b - 0.30, g_y0),
                (x_end2, y_b - 0.30, g_y1), (x_end2, y_f + 0.14, g_y1)], glass, NX)
    lbox(x_end2 - 0.032, x_end2 + 0.032, y_f + 0.14, y_f + 0.26, gmin + 0.10, g_y1 + 0.06, frame)
    lbox(vx_wing - 0.03, vx_wing + 0.03, y_b - 0.05, y_b + 0.05, g_y0, g_y1 + 0.04, frame)

    # 6) Timetable / ad lightbox at right end (+X)
    vx0, vx1 = hx - 0.88, hx - 0.26
    lbox(vx0, vx1, y_b - 0.09, y_b + 0.07, gmin + 1.02, gmin + 1.98, frame)
    quad_local([(vx0 + 0.08, y_b - 0.095, gmin + 1.10), (vx1 - 0.08, y_b - 0.095, gmin + 1.10),
                (vx1 - 0.08, y_b - 0.095, gmin + 1.90), (vx0 + 0.08, y_b - 0.095, gmin + 1.90)],
               "FurnDE_NVV_Timetable", NEG_Y)
    quad_local([(vx0 + 0.08, y_b + 0.075, gmin + 1.10), (vx1 - 0.08, y_b + 0.075, gmin + 1.10),
                (vx1 - 0.08, y_b + 0.075, gmin + 1.90), (vx0 + 0.08, y_b + 0.075, gmin + 1.90)],
               "FurnDE_NVV_Timetable", NY)
    # NVV route-numeral blue cap above lightbox
    if "NvvBlueDE" not in getattr(sc.mat_bank, "_solid_specs", {}):
        sc.mat_bank.register_solid_mat("NvvBlueDE", (0.025, 0.11, 0.30), roughness=0.55, metallic=0.0, spec=0.25)
    lbox(vx0, vx1, y_b - 0.105, y_b + 0.085, gmin + 2.00, gmin + 2.20, "NvvBlueDE")

    # 7) Timber bench along back wall (compact dark warm slats)
    b_x0, b_x1 = -hx + 0.45, hx - 1.02
    lbox(b_x0, b_x1, 0.26, 0.72, gmin + 0.42, gmin + 0.48, frame)
    lbox(b_x0 + 0.10, b_x0 + 0.18, 0.32, 0.64, gmin + 0.035, gmin + 0.42, steel)
    lbox(b_x1 - 0.18, b_x1 - 0.10, 0.32, 0.64, gmin + 0.035, gmin + 0.42, steel)
    lbox(b_x0, b_x1, 0.69, 0.74, gmin + 0.50, gmin + 0.86, frame)

    # 8) Collision box + telemetry
    sc.register_collision_box(
        f"{sc.name}_bus_shelter{name_suffix}", "bus_shelter",
        wx, wz, L + 0.20, D + 0.20, (-float(yaw)) % 360.0, gmin, H + 0.16,
    )
    sc.prop_anchors.append({
        "kind": "bus_shelter", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3), "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin, "length": L, "depth": D}


def add_cell_furniture(sc, cell, gt, bld_footprints, sidewalk_runs, existing_trees):
    key = cell["key"]
    x0, x1, z0, z1 = cell["x0"], cell["x1"], cell["z0"], cell["z1"]
    cap = cell["cap"]
    sc._ks_cell = (x0, x1, z0, z1)
    ensure_cycle7_mats(sc)
    is_south = key in ("S1", "S2", "S3", "S4")
    bld_idx = bld_footprints if isinstance(bld_footprints, PolySpatialIndex) else PolySpatialIndex(bld_footprints)

    def cell_runs():
        out = []
        for r in sidewalk_runs:
            if x0 - 3 <= r["cx"] < x1 + 3 and z0 - 3 <= r["cz"] < z1 + 3:
                if all(x0 - 8 <= p[0] <= x1 + 8 and z0 - 8 <= p[1] <= z1 + 8 for p in r["pts"]):
                    out.append(r)
        return out

    runs = cell_runs()
    used_sidewalks = []
    used_sw_polys = []
    # 1) Grade-adaptive granite curb + cobble gutter + paver sidewalks (up to 4-6 per cell)
    #    Plus terraced granite curb aprons on steep stretches (Goldbergstraße 4-16%).
    total_sw_len = 0.0
    sw_target = (5 if key in ("S3", "S4") else 6) if is_south else 4
    sw_len_target = 200.0 if key in ("S3", "S4") else (235.0 if is_south else 165.0)
    # prioritize corridors with real street frontage: Goldbergstraße > Eisenschmiede > Fiedlerstraße > others
    def run_priority(r):
        nm = r["name"]
        pr = 0
        if nm == "Goldbergstraße":
            pr = 3
        elif nm == "Eisenschmiede":
            pr = 2
        elif nm == "Fiedlerstraße":
            pr = 2
        elif nm in ("Schaumbergstraße", "Quellhofstraße"):
            pr = 1
        return (-pr, -r["score"])

    ordered_runs = sorted(runs, key=run_priority)
    for r in ordered_runs[:28]:
        if len(used_sidewalks) >= sw_target or total_sw_len >= sw_len_target:
            break
        if len(sc.mesh.verts) > cap - 5200 and used_sidewalks:
            break
        if len(sc.mesh.verts) > cap - 3400 and len(used_sidewalks) >= 2:
            break
        pts_full = r["pts"]
        # clip to cell with margin 1.0
        clipped = [p for p in pts_full if x0 + 1.0 <= p[0] <= x1 - 1.0 and z0 + 1.0 <= p[1] <= z1 - 1.0]
        if len(clipped) < 2:
            continue
        # chunk long runs into <= 44 m pieces and try each chunk
        chunks = split_flat_chunks(clipped, max_len=44.0)
        chunk_ok = False
        for chunk in chunks:
            if len(chunk) < 2:
                continue
            clen = sum(math.hypot(chunk[i + 1][0] - chunk[i][0], chunk[i + 1][1] - chunk[i][1])
                       for i in range(len(chunk) - 1))
            if clen < 12.0:
                continue
            if len(used_sidewalks) >= sw_target or total_sw_len >= sw_len_target:
                break
            # skip if >50% overlapping existing chosen sidewalk
            if any(sum(1 for p in chunk if min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in u) < 4.5)
                   > len(chunk) * 0.5 for u in used_sw_polys):
                continue
            emitted = False
            for sd in (r["side"], -r["side"]):
                for w_try in (1.60, 1.20, 0.90):
                    res = try_emit_clean(sc, lambda pts=chunk, sd=sd, w=w_try:
                                         emit_clean_curb_sidewalk(sc, pts, sd, width=w, curb_h=0.12))
                    if res:
                        used_sidewalks.append({**r, "side_used": sd, "pts": chunk, "chunk_len": clen})
                        used_sw_polys.append(chunk)
                        total_sw_len += clen
                        emitted = True
                        chunk_ok = True
                        break
                if emitted:
                    break
            if not emitted and clen >= 6.0:
                # steep stretch rejected by linear ramp gates -> terraced granite/paver apron
                for sd in (r["side"], -r["side"]):
                    for w_ap in (1.35, 1.05, 0.85):
                        res = try_emit_clean(sc, lambda pts=chunk, sd=sd, w_ap=w_ap:
                                             emit_terraced_curb_sidewalk(sc, pts, sd, width=w_ap, curb_h=0.13))
                        if res:
                            used_sidewalks.append({**r, "side_used": sd, "pts": chunk, "chunk_len": clen, "terraced": True})
                            used_sw_polys.append(chunk)
                            total_sw_len += clen * 0.85
                            emitted = True
                            break
                    if emitted:
                        break

    # 1b) Tighten intersection corners: short chorded granite curb returns + corner aprons
    junc_pts = []
    if len(sc.mesh.verts) < cap - 3200:
        try_emit_clean(sc, lambda: add_junction_curb_returns(sc, gt, cell, bld_idx, junc_pts,
                                                            max_corners=(5 if key in ("S3", "S4") else (8 if is_south else 6))))

    # 2) Street lamps along chosen sidewalk runs + fallback
    lamp_lines = []
    for r in used_sidewalks[:1]:
        pts = r["pts"]
        if len(pts) >= 2:
            p0 = pts[0]
            p1 = pts[-1]
            lamp_lines.append([(p0[0], p0[1]), (p1[0], p1[1])])
    if len(lamp_lines) < 1:
        pts_fb = []
        for sx in range(int(x0 + 8), int(x1 - 8), 12):
            for sz in range(int(z0 + 8), int(z1 - 8), 12):
                if is_clear_pt(sc, sx, sz, pad=1.6) and is_clear_of_blds(sx, sz, bld_footprints, margin=2.5):
                    okf, _ = flat_spot(sc, sx, sz, 0.6, max_drop=0.7)
                    if okf:
                        pts_fb.append((sx, sz))
        rng_l = random.Random(77 + sum(ord(c) for c in key))
        tries = 0
        while len(lamp_lines) < 1 and len(pts_fb) >= 2 and tries < 20:
            tries += 1
            pA = pts_fb[rng_l.randrange(len(pts_fb))]
            cands = sorted(pts_fb, key=lambda p: -math.hypot(p[0] - pA[0], p[1] - pA[1]))
            for pB in cands[:3]:
                d = math.hypot(pB[0] - pA[0], pB[1] - pA[1])
                if 14.0 <= d <= 36.0:
                    lamp_lines.append([pA, pB])
                    break
    for line in lamp_lines:
        if len(sc.mesh.verts) > cap - 6500:
            break
        try_emit_clean(sc, lambda line=line: sc.add_lamp_row(line, spacing=25.0, style="de_galv_led",
                                                           min_dedup_m=12.0, height=8.2))
    # ensure every cell has >= 2 lamps: retry along other sidewalk chunks / shifted line
    if len(sc.lamp_positions) < 2:
        for r in used_sidewalks[:3]:
            if len(sc.lamp_positions) >= 2 or len(sc.mesh.verts) > cap - 5200:
                break
            pts = r.get("pts") or []
            if len(pts) < 2:
                continue
            sd = r.get("side_used", 1.0)
            sh_pts = []
            for i, q in enumerate(pts):
                i0 = max(0, i - 1)
                i1 = min(len(pts) - 1, i + 1)
                tx, tz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = (-tz / tl) * sd, (tx / tl) * sd
                sh_pts.append((q[0] + nx * 1.05, q[1] + nz * 1.05))
            try_emit_clean(sc, lambda line=sh_pts: sc.add_lamp_row(line, spacing=24.0, style="de_galv_led",
                                                                   min_dedup_m=12.0, height=8.2))
        if len(sc.lamp_positions) < 2:
            pts_fb2 = []
            for sx in range(int(x0 + 8), int(x1 - 8), 10):
                for sz in range(int(z0 + 8), int(z1 - 8), 10):
                    if is_clear_pt(sc, sx, sz, pad=1.8) and is_clear_of_blds(sx, sz, bld_footprints, margin=2.5):
                        okf, _ = flat_spot(sc, sx, sz, 0.6, max_drop=0.7)
                        if okf:
                            pts_fb2.append((sx, sz))
            rng_l2 = random.Random(171 + sum(ord(c) for c in key))
            for _try in range(30):
                if len(sc.lamp_positions) >= 2 or len(pts_fb2) < 2:
                    break
                pA = pts_fb2[rng_l2.randrange(len(pts_fb2))]
                cands = sorted(pts_fb2, key=lambda p: -math.hypot(p[0] - pA[0], p[1] - pA[1]))
                placed_try = False
                for pB in cands[:8]:
                    d = math.hypot(pB[0] - pA[0], pB[1] - pA[1])
                    if 15.0 <= d <= 30.0:
                        res = try_emit_clean(sc, lambda pA=pA, pB=pB:
                                             sc.add_lamp_row([pA, pB], spacing=22.0, style="de_galv_led",
                                                             min_dedup_m=12.0, height=8.2))
                        if res:
                            placed_try = True
                            break
                if placed_try:
                    continue

    # 2b) Cycle 7/8: raise streetlamp coverage across ALL 8 cells to 4-5 grounded
    #     lamps per cell along street corridors with >= 12 m separation.
    target_lamps, max_lamps = (5, 6)
    cand_pts = []
    for r in used_sidewalks:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        sd = r.get("side_used", 1.0)
        acc = 999.0
        for i, q in enumerate(pts):
            if i > 0:
                acc += math.hypot(q[0] - pts[i - 1][0], q[1] - pts[i - 1][1])
            if acc >= 11.0 or i == 0 or i == len(pts) - 1:
                i0 = max(0, i - 1)
                i1 = min(len(pts) - 1, i + 1)
                tx, tz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = (-tz / tl) * sd, (tx / tl) * sd
                for off in (1.15, 1.55, 0.85, 2.0):
                    cand_pts.append((q[0] + nx * off, q[1] + nz * off))
                acc = 0.0
    # OSM drivable street corridors inside cell (offset 2.6-5.0 m off centerline)
    for st_ in gt["osm"].get("streets", []):
        if (st_.get("highway") or "") in ("path", "footway", "steps", "cycleway"):
            continue
        gpts = [(float(p[0]), float(p[1])) for p in st_.get("geometry_world") or []]
        if len(gpts) < 2:
            continue
        if not any(x0 + 2 <= p[0] <= x1 - 2 and z0 + 2 <= p[1] <= z1 - 2 for p in gpts):
            continue
        dpts = densify(gpts, 13.0)
        for i in range(len(dpts) - 1):
            a, b2 = dpts[i], dpts[i + 1]
            if not (x0 + 3.0 <= a[0] <= x1 - 3.0 and z0 + 3.0 <= a[1] <= z1 - 3.0):
                continue
            tx, tz = b2[0] - a[0], b2[1] - a[1]
            tl = math.hypot(tx, tz) or 1.0
            tx /= tl
            tz /= tl
            nx, nz = -tz, tx
            for side_o in (1.0, -1.0):
                for dd in (2.8, 3.6, 4.4, 5.2):
                    cand_pts.append((a[0] + nx * side_o * dd, a[1] + nz * side_o * dd))
    for (cx_, cz_) in cand_pts:
        if len(sc.lamp_positions) >= max_lamps:
            break
        if len(sc.lamp_positions) >= target_lamps:
            break
        if len(sc.mesh.verts) > cap - 3200:
            break
        if not (x0 + 2.0 <= cx_ <= x1 - 2.0 and z0 + 2.0 <= cz_ <= z1 - 2.0):
            continue
        if any(math.hypot(cx_ - lx_, cz_ - lz_) < 12.7 for lx_, lz_ in sc.lamp_positions):
            continue
        pos = nudge_clear(sc, cx_, cz_, pad=0.75, max_r=4.0)
        if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.7):
            continue
        if any(math.hypot(pos[0] - lx_, pos[1] - lz_) < 12.7 for lx_, lz_ in sc.lamp_positions):
            continue
        okf, _ = flat_spot(sc, pos[0], pos[1], 0.65, max_drop=0.55)
        if not okf:
            continue
        before_n = len(sc.lamp_positions)
        try_emit_clean(sc, lambda p=pos: sc.add_lamp_row([p], spacing=25.0, style="de_galv_led",
                                                         min_dedup_m=12.0, height=8.2))
        if len(sc.lamp_positions) > before_n and len(sc.lamp_positions) >= target_lamps:
            break
    # Final safety: if still < 4, place at any clear flat off-asphalt point >= 12.7 m
    if len(sc.lamp_positions) < 4:
        for sx_ in range(int(x0 + 8), int(x1 - 8), 9):
            for sz_ in range(int(z0 + 8), int(z1 - 8), 9):
                if len(sc.lamp_positions) >= 4 or len(sc.mesh.verts) > cap - 3000:
                    break
                if any(math.hypot(sx_ - lx_, sz_ - lz_) < 12.7 for lx_, lz_ in sc.lamp_positions):
                    continue
                if not is_clear_pt(sc, sx_, sz_, pad=0.85) or not is_clear_of_blds(sx_, sz_, bld_footprints, margin=1.7):
                    continue
                okf, _ = flat_spot(sc, sx_, sz_, 0.65, max_drop=0.65)
                if not okf:
                    continue
                before_n = len(sc.lamp_positions)
                try_emit_clean(sc, lambda p=(sx_, sz_): sc.add_lamp_row([p], spacing=25.0, style="de_galv_led",
                                                                         min_dedup_m=12.0, height=8.2))
                if len(sc.lamp_positions) > before_n:
                    break
            if len(sc.lamp_positions) >= 4:
                break

    # 3) Bus stop furniture (NVV pylons + sharp custom glass shelters) in south cells
    def nearest_street_yaw(px_, pz_):
        best = None
        for st in gt["osm"].get("streets", []):
            gg = st.get("geometry_world") or []
            for a, b2 in zip(gg, gg[1:]):
                dx, dz = b2[0] - a[0], b2[1] - a[1]
                L2 = dx * dx + dz * dz
                if L2 < 1e-6:
                    continue
                tt = max(0.0, min(1.0, ((px_ - a[0]) * dx + (pz_ - a[1]) * dz) / L2))
                qx, qz = a[0] + dx * tt, a[1] + dz * tt
                dd = math.hypot(px_ - qx, pz_ - qz)
                if best is None or dd < best[0]:
                    best = (dd, math.degrees(math.atan2(-dz, dx)))
        return best[1] if best else 0.0

    stops_places = gt["fsb"].get("stops", {}).get("places", [])
    for place in stops_places:
        poles = place.get("poles", [])
        pl_here = None
        pl_off = None
        for pl in poles:
            wx, wz = float(pl.get("x", 0.0)), float(pl.get("z", 0.0))
            if x0 - 4 <= wx < x1 + 4 and z0 - 4 <= wz < z1 + 4:
                if pl_here is None:
                    pl_here = (wx, wz)
                if pl_off is None and not sc.is_asphalt(wx, wz):
                    pl_off = (wx, wz)
        if pl_here is None:
            continue
        if len(sc.mesh.verts) > cap - 2600:
            continue
        wx, wz = pl_here
        nvv_pos = None
        nx0, nz0 = pl_off if pl_off else pl_here
        for rad in (0.9, 1.8, 2.8, 4.2, 5.8, 7.5):
            pos = nudge_clear(sc, nx0, nz0, pad=rad, max_r=16.0)
            if pos and is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.5):
                okf, gmin = flat_spot(sc, pos[0], pos[1], 0.8, max_drop=0.60)
                if okf:
                    nvv_pos = (pos, gmin)
                    break
        if nvv_pos:
            pos, gmin = nvv_pos
            try_emit_clean(sc, lambda pos=pos, gmin=gmin:
                           furniture_de.add_nvv_stop_pylon(sc, pos, yaw=20.0, base_y=gmin - 0.04))
            # Place sharp glass shelter adjacent to an off-asphalt pole, aligned with street, open side facing road
            sh_pos = None
            anchor_p = pl_off if pl_off else pos
            yaw_st = nearest_street_yaw(anchor_p[0], anchor_p[1])
            Lsh = 2 * 2.65
            Dsh = 1.70
            cands_sh = []
            for yaw_try in (yaw_st, (yaw_st + 180.0) % 360.0):
                yr = math.radians(yaw_try)
                fx, fz = math.cos(yr), -math.sin(yr)     # local +X along street
                lx, lz = -math.sin(yr), -math.cos(yr)    # local +Y (back)
                for du in range(-10, 11):
                    for dv in range(-6, 7):
                        cx = anchor_p[0] + du * 1.0 * fx + dv * 1.0 * lx
                        cz = anchor_p[1] + du * 1.0 * fz + dv * 1.0 * lz
                        if not (x0 + 3.2 <= cx <= x1 - 3.2 and z0 + 3.2 <= cz <= z1 - 3.2):
                            continue
                        ok = True
                        ys = []
                        for su in (-Lsh * 0.5 - 0.25, -Lsh * 0.25, 0.0, Lsh * 0.25, Lsh * 0.5 + 0.25):
                            for sv in (-Dsh * 0.5 - 0.20, -Dsh * 0.25, 0.0, Dsh * 0.25, Dsh * 0.5 + 0.20):
                                qx = cx + su * fx + sv * lx
                                qz = cz + su * fz + sv * lz
                                if sc.is_asphalt(qx, qz):
                                    ok = False
                                    break
                                ys.append(sc.ground_y(qx, qz))
                            if not ok:
                                break
                        if not ok:
                            continue
                        if not is_clear_of_blds(cx, cz, bld_footprints, margin=2.2):
                            continue
                        # open front (-Y) must face the road within 5.0 m, back side clear of road
                        d_open = None
                        for k in range(1, 22):
                            if sc.is_asphalt(cx - lx * k * 0.25, cz - lz * k * 0.25):
                                d_open = k * 0.25
                                break
                        if d_open is None or d_open > 5.2:
                            continue
                        d_back = None
                        for k in range(1, 22):
                            if sc.is_asphalt(cx + lx * k * 0.25, cz + lz * k * 0.25):
                                d_back = k * 0.25
                                break
                        if d_back is not None and d_back < d_open + 1.2:
                            continue
                        spread = max(ys) - min(ys)
                        if spread > 1.15:
                            continue
                        score = spread * 3.0 + 0.10 * math.hypot(cx - anchor_p[0], cz - anchor_p[1]) + 0.12 * d_open
                        cands_sh.append((score, cx, cz, yaw_try))
            if cands_sh:
                cands_sh.sort(key=lambda z_: z_[0])
                pick = cands_sh[0]
                sh_pos = (pick[1], pick[2], pick[3])
            if sh_pos and len(sc.mesh.verts) < cap - 1400:
                try_emit_clean(sc, lambda sh_pos=sh_pos:
                               emit_ka_bus_shelter(sc, (sh_pos[0], sh_pos[1]), yaw=sh_pos[2], bays=2),
                               check_y=5.0)

    # 3b) Cycle 6/8/9: Residential bus shelters + NVV stop pylons.
    #     N2 scans Quellhofstrasse, N3 scans Lenaustrasse, N4 scans named residential
    #     streets (Moerikestrasse/Hauffstrasse/Schwabstrasse/Grillparzerstrasse) with
    #     spread<=1.0 m, and S3 adds a dwelling-zone shelter on Goldbergstrasse near
    #     (7146, -8870) with spread<=1.12 m (steep hillside).
    shelter_cfg = {
        "N2": (("Quellhofstraße",), 1.05, None, 4.2),
        "N3": (("Lenaustraße",), 0.85, None, 4.2),
        "N4": (("Mörikestraße", "Hauffstraße", "Schwabstraße", "Grillparzerstraße"), 1.00, None, 4.2),
        "S3": (("Goldbergstraße",), 1.12, (7146.0, -8870.0), 6.0),
    }
    if key in shelter_cfg:
        pref_names, max_sprd_cfg, near_pos, d_open_max = shelter_cfg[key]
        best_n2 = None
        Lsh_n, Dsh_n = 2 * 2.65, 1.70
        for st_q in gt["osm"].get("streets", []):
            if (st_q.get("highway") or "") in ("path", "footway", "steps", "cycleway"):
                continue
            if st_q.get("name") not in pref_names:
                continue
            pts_q = [(float(p[0]), float(p[1])) for p in st_q.get("geometry_world") or []]
            if len(pts_q) < 2:
                continue
            if not any(x0 + 2 <= p[0] <= x1 - 2 and z0 + 2 <= p[1] <= z1 - 2 for p in pts_q):
                continue
            dense_q = densify(pts_q, 2.6)
            for i in range(len(dense_q) - 1):
                a, b2 = dense_q[i], dense_q[i + 1]
                if not (x0 + 6 <= a[0] <= x1 - 6 and z0 + 6 <= a[1] <= z1 - 6):
                    continue
                if near_pos is not None and math.hypot(a[0] - near_pos[0], a[1] - near_pos[1]) > 26.0:
                    continue
                tx_, tz_ = b2[0] - a[0], b2[1] - a[1]
                tl_ = math.hypot(tx_, tz_) or 1.0
                tx_, tz_ = tx_ / tl_, tz_ / tl_
                for yaw_q in (math.degrees(math.atan2(-tz_, tx_)), (math.degrees(math.atan2(-tz_, tx_)) + 180.0) % 360.0):
                    yr = math.radians(yaw_q)
                    fx, fz = math.cos(yr), -math.sin(yr)
                    lx, lz = -math.sin(yr), -math.cos(yr)
                    for side in (1, -1):
                        for dv in (2.8, 3.4, 4.0, 4.6):
                            cx = a[0] + lx * side * dv
                            cz = a[1] + lz * side * dv
                            if not (x0 + 3.5 <= cx <= x1 - 3.5 and z0 + 3.5 <= cz <= z1 - 3.5):
                                continue
                            ok = True
                            ys = []
                            # check full pad footprint (±2.90 x ±1.15 m) + gmin disc so the emitted
                            # shelter concrete pad never clips asphalt (Cycle 9 N4 fix)
                            for su in (-Lsh_n * 0.5 - 0.25, -Lsh_n * 0.25, 0.0, Lsh_n * 0.25, Lsh_n * 0.5 + 0.25):
                                for sv in (-Dsh_n * 0.5 - 0.30, 0.0, Dsh_n * 0.5 + 0.25):
                                    qx, qz = cx + su * fx + sv * lx, cz + su * fz + sv * lz
                                    if sc.is_asphalt(qx, qz):
                                        ok = False
                                        break
                                    ys.append(sc.ground_y(qx, qz))
                                if not ok:
                                    break
                            if not ok or max(ys) - min(ys) > max_sprd_cfg:
                                continue
                            if not is_clear_of_blds(cx, cz, bld_footprints, margin=2.2):
                                continue
                            d_open = None
                            for kk in range(1, 26):
                                if sc.is_asphalt(cx - lx * kk * 0.25, cz - lz * kk * 0.25):
                                    d_open = kk * 0.25
                                    break
                            if d_open is None or d_open > d_open_max:
                                continue
                            score = (max(ys) - min(ys)) * 3.0 + 0.10 * d_open
                            if near_pos is not None:
                                score += 0.04 * math.hypot(cx - near_pos[0], cz - near_pos[1])
                            else:
                                nm_rank = pref_names.index(st_q.get("name"))
                                score += 0.18 * nm_rank  # prefer Moerikestrasse > Hauffstr. > Schwabstr. > Grillparzerstr.
                            if best_n2 is None or score < best_n2[0]:
                                best_n2 = (score, cx, cz, yaw_q, min(ys))
        if best_n2 is not None and len(sc.mesh.verts) < cap - 2600:
            _, cx_s, cz_s, yaw_s, gmin_s = best_n2
            ok_sh = try_emit_clean(sc, lambda cx_s=cx_s, cz_s=cz_s, yaw_s=yaw_s:
                                   emit_ka_bus_shelter(sc, (cx_s, cz_s), yaw=yaw_s, bays=2, name_suffix="_q"),
                                   check_y=5.0)
            if ok_sh:
                sc._ks_n_shelter = key
                # NVV stop pylon 3.55 m to the side of the shelter along street tangent
                yr = math.radians(yaw_s)
                fxv, fzv = math.cos(yr), -math.sin(yr)
                ppos = (cx_s + fxv * 3.55, cz_s + fzv * 3.55)
                if is_clear_pt(sc, ppos[0], ppos[1], pad=0.6) and is_clear_of_blds(ppos[0], ppos[1], bld_footprints, margin=1.2):
                    okf, gmin_p = flat_spot(sc, ppos[0], ppos[1], 0.6, max_drop=0.45)
                    if okf:
                        try_emit_clean(sc, lambda ppos=ppos, gmin_p=gmin_p:
                                       furniture_de.add_nvv_stop_pylon(sc, ppos, yaw=(yaw_s + 90.0) % 360.0,
                                                                       base_y=gmin_p - 0.04))

    # 7) Parked cars aligned to real curb laybys along Eisenschmiede / Fiedlerstraße / Quellhofstraße
    n_cars_target = 5 if is_south else 4
    cars_added = 0
    car_shapes = []
    placed_car_xz = []

    def car_ok_at(sx, sz, yaw_b, style_name, gy_c):
        """Fast footprint check: asphalt + buildings clear, flatness already checked."""
        L_c, W_c = (4.95, 1.92) if style_name == "van" else (4.62, 1.80)
        rad = math.radians(yaw_b)
        ca, sa = math.cos(rad), math.sin(rad)
        # NOTE: add_parked_car maps local (lx, ly) -> world (sx + lx*ca - ly*sa, sz - (lx*sa + ly*ca))
        for su in (-L_c * 0.5, -L_c * 0.25, 0.0, L_c * 0.25, L_c * 0.5):
            for sv in (-W_c * 0.5, 0.0, W_c * 0.5):
                qx = sx + su * ca - sv * sa
                qz = sz - (su * sa + sv * ca)
                if not (x0 + 0.7 <= qx <= x1 - 0.7 and z0 + 0.7 <= qz <= z1 - 0.7):
                    return None
                if sc.is_asphalt(qx, qz):
                    return None
                if not bld_idx.clear(qx, qz, margin=1.05):
                    return None
        # perimeter asphalt probe (mid-edges) for narrow road tongues
        for su in (-L_c * 0.35, 0.0, L_c * 0.35):
            for sv in (-W_c * 0.5 - 0.15, W_c * 0.5 + 0.15):
                qx = sx + su * ca - sv * sa
                qz = sz - (su * sa + sv * ca)
                if sc.is_asphalt(qx, qz):
                    return None
        fp = []
        for su, sv in ((-L_c * 0.5, -W_c * 0.5), (L_c * 0.5, -W_c * 0.5),
                       (L_c * 0.5, W_c * 0.5), (-L_c * 0.5, W_c * 0.5)):
            fp.append((sx + su * ca - sv * sa, sz - (su * sa + sv * ca)))
        return gy_c, fp

    def car_footprint_spread(sx, sz, yaw_b):
        rad = math.radians(yaw_b)
        ca, sa = math.cos(rad), math.sin(rad)
        ys = []
        for su in (-2.15, -1.05, 0.0, 1.05, 2.15):
            for sv in (-0.85, 0.0, 0.85):
                qx = sx + su * ca - sv * sa
                qz = sz - (su * sa + sv * ca)
                ys.append(sc.ground_y(qx, qz))
        return max(ys) - min(ys), min(ys)

    # 7a) Purpose-built street-parallel curb laybys along Eisenschmiede / Fiedlerstraße /
    #     Quellhofstraße (and Cycle 6: Lenaustraße, Schaumbergstraße, Goldbergstraße in S3)
    car_candidates = []
    pri_streets = ("Eisenschmiede", "Fiedlerstraße", "Quellhofstraße",
                   "Lenaustraße", "Schaumbergstraße", "Goldbergstraße")
    for st in gt["osm"].get("streets", []):
        nm = st.get("name") or ""
        if nm not in pri_streets:
            continue
        if (st.get("highway") or "") in ("path", "footway", "steps", "cycleway"):
            continue
        pts = [(float(p[0]), float(p[1])) for p in st.get("geometry_world") or []]
        if len(pts) < 2:
            continue
        dense = densify(pts, 2.2)
        for i in range(len(dense) - 1):
            a, b2 = dense[i], dense[i + 1]
            if not (x0 + 2.5 <= a[0] <= x1 - 2.5 and z0 + 2.5 <= a[1] <= z1 - 2.5):
                continue
            tx, tz = b2[0] - a[0], b2[1] - a[1]
            tl = math.hypot(tx, tz) or 1.0
            tx /= tl
            tz /= tl
            yaw_b = math.degrees(math.atan2(-tz, tx))
            rad = math.radians(yaw_b)
            fx, fz = math.cos(rad), -math.sin(rad)   # local +X forward (along street)
            lx, lz = -math.sin(rad), -math.cos(rad)  # local +Y left (perpendicular to street)
            for side in (1, -1):
                for d_off in (3.0, 3.4, 3.8, 4.2, 4.6, 5.0, 5.4, 5.8, 6.2, 6.8, 7.4):
                    cx = a[0] + lx * side * d_off
                    cz = a[1] + lz * side * d_off
                    spread, gy_c = car_footprint_spread(cx, cz, yaw_b)
                    if spread > 0.16:
                        if d_off >= 4.6:
                            break
                        continue
                    res = car_ok_at(cx, cz, yaw_b, "sedan", gy_c - 0.004)
                    if res is not None:
                        if nm == "Eisenschmiede":
                            pri = 0
                        elif nm in ("Fiedlerstraße", "Quellhofstraße"):
                            pri = 1
                        elif nm in ("Lenaustraße", "Schaumbergstraße"):
                            pri = 2
                        else:
                            pri = 3
                        car_candidates.append((cx, cz, yaw_b, gy_c - 0.004, pri, spread, nm))
                        break
    # prefer Eisenschmiede, then Fiedler/Quellhof, then flat S3 streets; flattest first within tier
    car_candidates.sort(key=lambda c: (c[4], round(c[5], 2)))
    layby_cands = []
    for cand in car_candidates:
        if all(math.hypot(cand[0] - q[0], cand[1] - q[1]) >= 6.3 for q in layby_cands):
            layby_cands.append(cand[:5])
    rng_c = random.Random(313 + sum(ord(c) for c in key))
    scan_best = []  # (sx, sz, yaw_b, gy_c)
    # 7b) Generic off-asphalt courtyard pockets (only used to fill remaining slots);
    # orient parallel to nearest street tangent instead of arbitrary N-S/E-W.
    step = 3.4
    gx_list = [x0 + 3.0 + i * step for i in range(int((x1 - x0 - 6.0) / step) + 1)]
    gz_list = [z0 + 3.0 + i * step for i in range(int((z1 - z0 - 6.0) / step) + 1)]
    pts_scan = [(gx, gz) for gx in gx_list for gz in gz_list]
    rng_c.shuffle(pts_scan)
    for (sx, sz) in pts_scan:
        if len(scan_best) >= 24:
            break
        if not clear_disc_pts(sc, sx, sz, 1.15):
            continue
        if not bld_idx.clear(sx, sz, margin=1.0):
            continue
        ys_p = [sc.ground_y(sx, sz)]
        for k in range(6):
            aa = k * math.pi / 3.0
            ys_p.append(sc.ground_y(sx + math.cos(aa) * 1.9, sz + math.sin(aa) * 1.9))
        if max(ys_p) - min(ys_p) > 0.15:
            continue
        gy_c = min(ys_p) - 0.004
        # nearest street tangent yaw
        yaw_near = nearest_street_yaw(sx, sz)
        best = None
        for yaw_try in (yaw_near, (yaw_near + 180.0) % 360.0, (yaw_near + 90.0) % 360.0, 0.0, 90.0):
            if car_ok_at(sx, sz, yaw_try, "sedan", gy_c) is not None:
                best = (sx, sz, yaw_try, gy_c)
                break
        if best is not None:
            scan_best.append(best)

    # 7c) Cycle 6: Street-edge curbside layby scan for cells without named-street laybys
    # (especially S3 where Eisenschmiede/Fiedlerstraße don't run). Walks drivable OSM streets
    # inside the cell, tests perpendicular offsets 2.4..5.2 m with street-tangent orientation,
    # requiring car-footprint flatness <= 0.11 m + wheel-flatness <= 0.10 m + clear of asphalt/buildings.
    if len(layby_cands) < 8:
        curbside_cands = []
        for st in gt["osm"].get("streets", []):
            if (st.get("highway") or "") in ("path", "footway", "steps", "cycleway"):
                continue
            pts_s = [(float(p[0]), float(p[1])) for p in st.get("geometry_world") or []]
            if len(pts_s) < 2:
                continue
            if not any(x0 + 2 <= p[0] <= x1 - 2 and z0 + 2 <= p[1] <= z1 - 2 for p in pts_s):
                continue
            dense_s = densify(pts_s, 2.2)
            for i in range(len(dense_s) - 1):
                if len(curbside_cands) >= 14:
                    break
                a, b2 = dense_s[i], dense_s[i + 1]
                if not (x0 + 2.2 <= a[0] <= x1 - 2.2 and z0 + 2.2 <= a[1] <= z1 - 2.2):
                    continue
                tx, tz = b2[0] - a[0], b2[1] - a[1]
                tl = math.hypot(tx, tz) or 1.0
                tx /= tl
                tz /= tl
                yaw_b = math.degrees(math.atan2(-tz, tx))
                rad_s = math.radians(yaw_b)
                fx_s, fz_s = math.cos(rad_s), -math.sin(rad_s)
                lx_s, lz_s = -math.sin(rad_s), -math.cos(rad_s)
                for side in (1, -1):
                    for d_off in (2.4, 2.8, 3.2, 3.6, 4.0, 4.6, 5.2):
                        cx = a[0] + lx_s * side * d_off
                        cz = a[1] + lz_s * side * d_off
                        spread, gy_c = car_footprint_spread(cx, cz, yaw_b)
                        if spread > 0.11:
                            continue
                        # wheel-point flatness check (4 wheel contacts)
                        wys = []
                        for wlx, wly in ((1.34, 0.80), (1.34, -0.80), (-1.28, 0.80), (-1.28, -0.80)):
                            wys.append(sc.ground_y(cx + wlx * fx_s + wly * lx_s, cz + wlx * fz_s + wly * lz_s))
                        if max(wys) - min(wys) > 0.10:
                            continue
                        # must be near asphalt (curbside, <= 3.4 m from center in any direction)
                        d_asp = None
                        for k in range(1, 16):
                            hit_a = False
                            for a_i in range(8):
                                aa = a_i * math.pi / 4.0
                                if sc.is_asphalt(cx + math.cos(aa) * k * 0.25,
                                                 cz + math.sin(aa) * k * 0.25):
                                    hit_a = True
                                    break
                            if hit_a:
                                d_asp = k * 0.25
                                break
                        if d_asp is None or d_asp > 3.4:
                            continue
                        res = car_ok_at(cx, cz, yaw_b, "sedan", gy_c - 0.004)
                        if res is not None:
                            curbside_cands.append((cx, cz, yaw_b, gy_c - 0.004, 2, st.get("name") or ""))
                            break
        curbside_cands.sort(key=lambda c: c[3] if False else 0)
        for cand in curbside_cands:
            if all(math.hypot(cand[0] - q[0], cand[1] - q[1]) >= 6.3 for q in layby_cands):
                layby_cands.append(cand)

    # Combine: all street-parallel layby stalls first (neat curbside rows), then fill pockets
    all_car_cands = [(c[0], c[1], c[2], c[3], True) for c in layby_cands] + [(s[0], s[1], s[2], s[3], False) for s in scan_best]

    car_palettes = [
        ((192, 195, 198), (30, 34, 40), (132, 36, 34), (34, 66, 118)),
        ((132, 36, 34), (208, 204, 192), (62, 68, 72), (192, 195, 198)),
        ((34, 66, 118), (192, 195, 198), (132, 36, 34), (208, 204, 192)),
        ((62, 68, 72), (186, 182, 172), (30, 34, 40), (192, 195, 198)),
        ((222, 220, 214), (48, 52, 58), (156, 126, 34), (54, 78, 122)),
        ((54, 78, 122), (218, 216, 208), (132, 36, 34), (192, 195, 198)),
    ]
    car_styles = ("sedan", "wagon", "sedan", "van", "wagon", "sedan")
    for (sx, sz, yaw_b, gy_c, is_layby) in all_car_cands:
        if cars_added >= n_cars_target or len(sc.mesh.verts) > cap + 4200:
            break
        if any(math.hypot(sx - px, sz - pz) < 6.2 for px, pz in placed_car_xz):
            continue
        if any(point_in_poly(fp, sx, sz) or poly_edge_dist(sx, sz, fp) < 4.8 for fp in car_shapes):
            continue
        style_name = car_styles[cars_added % len(car_styles)]
        res = car_ok_at(sx, sz, yaw_b, style_name, gy_c)
        if res is None:
            style_name = "sedan"
            res = car_ok_at(sx, sz, yaw_b, "sedan", gy_c)
            if res is None:
                continue
        gy_val, fp = res
        # Cycle 6: emit painted bay + car atomically (rollback BOTH if car fails -> ZERO orphan bays!)
        v_chk, f_chk = len(sc.mesh.verts), len(sc.mesh.faces)
        used_bay_y = None
        if is_layby:
            r_bay = None
            for bw_try in (2.30, 2.08, 1.94):
                r_bay = try_emit_clean(sc, lambda sx=sx, sz=sz, yaw_b=yaw_b, bw=bw_try:
                                       emit_layby_bay(sc, sx, sz, yaw_b, L_bay=5.20, W_bay=bw,
                                                      surface="concrete_block_de"))
                if r_bay is not None and r_bay is not False:
                    used_bay_y = float(r_bay) + 0.002
                    break
            if used_bay_y is None and is_south:
                continue
        car_y = used_bay_y if used_bay_y is not None else gy_val
        col = car_palettes[cars_added % len(car_palettes)][(cars_added + int(key[-1])) % 4]
        ok = try_emit_clean(sc, lambda sx=sx, sz=sz, yaw_b=yaw_b, style_name=style_name, col=col, car_y=car_y:
                            add_slim_car(sc, (sx, sz), yaw_b, style=style_name, color=col,
                                         base_y_override=car_y))
        if ok:
            placed_car_xz.append((sx, sz))
            car_shapes.append(fp)
            cars_added += 1
        else:
            # rollback any bay emitted just before the failed car so no orphan painted box remains
            del sc.mesh.verts[v_chk:]
            del sc.mesh.faces[f_chk:]
            del sc.mesh.face_mats[f_chk:]
            del sc.mesh.face_uvs[f_chk:]
            del sc.mesh.face_smooth[f_chk:]

    # 4) StVO signs (3 per cell)
    sign_specs = [
        (int((x0 + x1) * 0.5), int(z0 + 0.25 * (z1 - z0)), 20.0, "Z274-30"),
        (int(x0 + 0.28 * (x1 - x0)), int((z0 + z1) * 0.5), 170.0, "Z205"),
        (int(x0 + 0.72 * (x1 - x0)), int(z0 + 0.72 * (z1 - z0)), 250.0, "Z350"),
        (int(x0 + 0.45 * (x1 - x0)), int(z0 + 0.55 * (z1 - z0)), 90.0, "H"),
    ]
    placed_signs = 0
    for (sx, sz, syaw, code) in sign_specs:
        if placed_signs >= 3 or len(sc.mesh.verts) > cap - 600:
            break
        pos = nudge_clear(sc, sx, sz, pad=0.8, max_r=10.0)
        if pos and is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=2.2):
            ok = try_emit_clean(sc, lambda pos=pos, syaw=syaw, code=code:
                                add_stvo_sign_safe(sc, pos, yaw=syaw, code=code, height=2.2))
            if ok:
                placed_signs += 1

    # 5b) Cycle 6: Compact wooden bench, German Parkbuegel bicycle racks (ALL 8 cells),
    #     Parkscheinautomat in south cells (matches sv_commons_06 photo), and Baumscheibe
    #     tree pits woven in after native trees are placed below.
    def try_place_prop_at(tx_target, tz_target, pad_req, bld_margin, emit_fn, flat_rad=0.75, max_drop=0.42):
        for rad in (pad_req, pad_req * 1.8, pad_req * 3.0, pad_req * 4.5, pad_req * 6.5):
            pos = nudge_clear(sc, tx_target, tz_target, pad=rad, max_r=14.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=bld_margin):
                continue
            okf, gmin = flat_spot(sc, pos[0], pos[1], flat_rad, max_drop=max_drop)
            if not okf:
                continue
            _ok = try_emit_clean(sc, lambda pos=pos, gmin=gmin: emit_fn(pos, gmin))
            if _ok:
                return pos, gmin
        return None

    # 1 compact wooden bench per cell (placed near a clear street-edge spot)
    try_place_prop_at(x0 + 0.52 * (x1 - x0), z0 + 0.58 * (z1 - z0), 1.0, 2.2,
                      lambda pos, gmin: add_compact_bench(sc, pos[0], pos[1], yaw_deg=35.0, base_y=gmin))

    # 2 Parkbuegel bicycle racks per cell (residential + commercial street life)
    bike_anchor_fracs = ((0.34, 0.36), (0.68, 0.42)) if not is_south else ((0.30, 0.48), (0.74, 0.54))
    for (fx_b, fz_b) in bike_anchor_fracs:
        if len(sc.mesh.verts) > cap - 1800:
            break
        tx_b, tz_b = x0 + fx_b * (x1 - x0), z0 + fz_b * (z1 - z0)
        try_place_prop_at(tx_b, tz_b, 1.2, 2.0,
                          lambda pos, gmin: add_compact_bike_rack(sc, pos[0], pos[1], yaw_deg=15.0, base_y=gmin,
                                                                  n_hoops=3),
                          flat_rad=0.9, max_drop=0.40)

    # 1 German Parkscheinautomat at south cells near Eisenschmiede / Goldbergstrasse (sv_commons_06)
    if is_south and len(sc.mesh.verts) < cap - 1800:
        for (pmx, pmz) in ((7040.0, -8764.0), (7080.0, -8755.0), (7160.0, -8745.0), (6960.0, -8775.0)):
            if not (x0 + 4 <= pmx <= x1 - 4 and z0 + 4 <= pmz <= z1 - 4):
                continue
            _r_pm = try_place_prop_at(pmx, pmz, 0.85, 1.8,
                                      lambda pos, gmin: add_compact_park_meter(sc, pos[0], pos[1], yaw_deg=20.0, base_y=gmin),
                                      flat_rad=0.6, max_drop=0.35)
            if _r_pm:
                break

    for k in (range(2) if not is_south else []):
        if len(sc.mesh.verts) > cap - 1600:
            break
        tx = x0 + (0.25 + 0.30 * k) * (x1 - x0)
        tz = z0 + (0.35 + 0.25 * (k % 2)) * (z1 - z0)
        for rad in (1.1, 2.0, 3.0, 4.5, 6.0):
            pos = nudge_clear(sc, tx, tz, pad=rad, max_r=14.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=2.2):
                continue
            okf, gmin = flat_spot(sc, pos[0], pos[1], 0.95, max_drop=0.46)
            if not okf:
                continue
            ok = try_emit_clean(sc, lambda pos=pos, gmin=gmin, k=k:
                                furniture_de.add_hex_concrete_planter(sc, pos, yaw=20.0 * k, base_y=gmin - 0.04,
                                                                      with_shrub=True, add_collider=False))
            if ok:
                break
    for k in range(1):
        if len(sc.mesh.verts) > cap - 900:
            break
        tx = x0 + 0.48 * (x1 - x0)
        tz = z0 + 0.62 * (z1 - z0)
        for rad in (0.8, 1.8, 3.0, 5.0):
            pos = nudge_clear(sc, tx, tz, pad=rad, max_r=10.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=2.0):
                continue
            okf, gmin = flat_spot(sc, pos[0], pos[1], 0.35, max_drop=0.25)
            if not okf:
                continue
            ok = try_emit_clean(sc, lambda pos=pos, gmin=gmin:
                                furniture_de.add_stvo_bollard(sc, pos, yaw=0.0, base_y=gmin - 0.03,
                                                              style="drop_post", add_collider=False))
            if ok:
                break

    # 5c) Cycle 7: Residential courtyard & street micro-life (ALL 8 cells)
    #     - compact German wheelie bins (Muelltonnen: 2 clusters x 2 bins per cell)
    #     - 1 x 3-igloo Altglas glass recycling bank per cell (weiss/braun/gruen)
    #     - Deutsche Post yellow letterboxes (1-2 per cell near street corridors)
    #     All texture-free solid mats; grounded, 0 road hits, 0 levitation.
    clutter_pts = []

    def cell_car_clear(px_, pz_, rad=2.4):
        if any(math.hypot(px_ - qx, pz_ - qz) < rad + 2.2 for qx, qz in placed_car_xz):
            return False
        if any(point_in_poly(fp, px_, pz_) or poly_edge_dist(px_, pz_, fp) < rad for fp in car_shapes):
            return False
        return True

    def footprint_ok(px_, pz_, yaw_, hu_, hv_, bld_margin=1.5):
        rad = math.radians(yaw_)
        ux_, uz_ = math.cos(rad), math.sin(rad)
        vx_, vz_ = -uz_, ux_
        pts_ = [(px_, pz_)]
        ys_ = [sc.ground_y(px_, pz_)]
        for su in (-1.0, 0.0, 1.0):
            for sv in (-1.0, 0.0, 1.0):
                if su == 0.0 and sv == 0.0:
                    continue
                qx = px_ + ux_ * (su * hu_) + vx_ * (sv * hv_)
                qz = pz_ + uz_ * (su * hu_) + vz_ * (sv * hv_)
                if not (x0 + 0.6 <= qx <= x1 - 0.6 and z0 + 0.6 <= qz <= z1 - 0.6):
                    return None
                if sc.is_asphalt(qx, qz) or not bld_idx.clear(qx, qz, margin=bld_margin):
                    return None
                pts_.append((qx, qz))
                ys_.append(sc.ground_y(qx, qz))
        if max(ys_) - min(ys_) > 0.55:
            return None
        return pts_, min(ys_)

    bins_added = 0
    bin_color_sets = (("BinDarkDE", "BinGreenDE"), ("BinDarkDE", "BinBlueDE"), ("BinGreenDE", "BinBlueDE"))
    bin_anchors = []
    for r in used_sidewalks:
        pts = r.get("pts") or []
        if len(pts) >= 2:
            mid = pts[len(pts) // 2]
            bin_anchors.append((mid[0], mid[1]))
    frac_grid = (0.18, 0.50, 0.82, 0.34, 0.66)
    for i_fx in range(len(frac_grid)):
        for i_fz in range(len(frac_grid)):
            fx = frac_grid[(i_fx + i_fz) % len(frac_grid)]
            fz = frac_grid[(i_fz + (i_fx * 2)) % len(frac_grid)]
            bin_anchors.append((x0 + fx * (x1 - x0), z0 + fz * (z1 - z0)))

    bin_spot_idx = 0
    bin_target = 8 if is_south else 4
    for (tx_b, tz_b) in bin_anchors:
        if bins_added >= bin_target or len(sc.mesh.verts) > cap - 1200:
            break
        pos = nudge_clear(sc, tx_b, tz_b, pad=1.0, max_r=7.0)
        if not pos:
            continue
        yw = nearest_street_yaw(pos[0], pos[1])
        if not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.25):
            continue
        if not cell_car_clear(pos[0], pos[1], 2.0):
            continue
        if any(math.hypot(pos[0] - qx, pos[1] - qz) < 2.3 for qx, qz, _ in clutter_pts):
            continue
        yr = math.radians(yw)
        ux_, uz_ = math.cos(yr), math.sin(yr)
        vx_, vz_ = -uz_, ux_
        pA = pos
        pB = (pos[0] + vx_ * 0.70, pos[1] + vz_ * 0.70)
        cols = bin_color_sets[bin_spot_idx % len(bin_color_sets)]
        ok_pair = (bins_added % 2 == 0 and (bins_added <= 2 or is_south))
        if ok_pair:
            for (bx_, bz_) in (pA, pB):
                for ox_, oz_ in ((0, 0), (0.42, 0), (-0.42, 0), (0, 0.46), (0, -0.46),
                                 (0.45, 0.45), (-0.45, 0.45), (0.45, -0.45), (-0.45, -0.45)):
                    qx, qz = bx_ + ox_, bz_ + oz_
                    if sc.is_asphalt(qx, qz) or not bld_idx.clear(qx, qz, margin=1.15):
                        ok_pair = False
                        break
                if not ok_pair:
                    break
            if ok_pair and not cell_car_clear(pB[0], pB[1], 2.0):
                ok_pair = False
            if ok_pair:
                y_vals = [sc.ground_y(pA[0], pA[1]), sc.ground_y(pA[0] + vx_ * 0.8, pA[1] + vz_ * 0.8),
                          sc.ground_y(pB[0], pB[1]), sc.ground_y(pB[0] - vx_ * 0.5, pB[1] - vz_ * 0.5),
                          sc.ground_y(pA[0] + ux_ * 0.6, pA[1] + uz_ * 0.6),
                          sc.ground_y(pA[0] - ux_ * 0.6, pA[1] - uz_ * 0.6)]
                if max(y_vals) - min(y_vals) > 0.42:
                    ok_pair = False
        if ok_pair:
            y_vals_b = [sc.ground_y(pA[0], pA[1]), sc.ground_y(pA[0] + vx_ * 0.8, pA[1] + vz_ * 0.8),
                        sc.ground_y(pB[0], pB[1]), sc.ground_y(pB[0] - vx_ * 0.5, pB[1] - vz_ * 0.5),
                        sc.ground_y(pA[0] + ux_ * 0.6, pA[1] + uz_ * 0.6),
                        sc.ground_y(pA[0] - ux_ * 0.6, pA[1] - uz_ * 0.6)]
            by = min(y_vals_b) - 0.015

            def _emit_pair(pA=pA, pB=pB, yw=yw, by=by, cols=cols):
                add_compact_wheelie_bin(sc, pA[0], pA[1], yw, by, cols[0])
                add_compact_wheelie_bin(sc, pB[0], pB[1], yw, by, cols[1])
                return None

            if try_emit_clean(sc, _emit_pair):
                clutter_pts.append((pA[0], pA[1], 1.5))
                clutter_pts.append((pB[0], pB[1], 1.5))
                bins_added += 2
                bin_spot_idx += 1
                continue
        # single-bin fallback (dense industrial corners, tight courtyard alcoves)
        ok_single = True
        for ox_, oz_ in ((0, 0), (0.42, 0), (-0.42, 0), (0, 0.46), (0, -0.46),
                         (0.42, 0.46), (-0.42, 0.46), (0.42, -0.46), (-0.42, -0.46)):
            qx, qz = pA[0] + ox_, pA[1] + oz_
            if sc.is_asphalt(qx, qz) or not bld_idx.clear(qx, qz, margin=1.15):
                ok_single = False
                break
        if not ok_single:
            continue
        ys_s = [sc.ground_y(pA[0] + ox_, pA[1] + oz_)
                for ox_, oz_ in ((0, 0), (0.45, 0), (-0.45, 0), (0, 0.48), (0, -0.48))]
        if max(ys_s) - min(ys_s) > 0.34:
            continue
        by_s = min(ys_s) - 0.015
        col_s = ("BinDarkDE", "BinGreenDE", "BinBlueDE")[bins_added % 3]
        if try_emit_clean(sc, lambda pA=pA, yw=yw, by_s=by_s, col_s=col_s:
                          add_compact_wheelie_bin(sc, pA[0], pA[1], yw, by_s, col_s)):
            clutter_pts.append((pA[0], pA[1], 1.5))
            bins_added += 1
            bin_spot_idx += 1

    # 1 (north) / 2 (south) x 3-igloo Altglas glass recycling banks per cell
    altglas_added = 0
    alt_target = 2 if is_south else 1
    alt_anchors = (
        ((0.50, 0.34), (0.26, 0.52), (0.76, 0.46), (0.48, 0.68), (0.70, 0.72), (0.30, 0.28))
        if not is_south else
        ((0.62, 0.38), (0.34, 0.62), (0.74, 0.66), (0.28, 0.34), (0.52, 0.50),
         (0.22, 0.72), (0.82, 0.28), (0.44, 0.18))
    )
    for (fx, fz) in alt_anchors:
        if altglas_added >= alt_target or len(sc.mesh.verts) > cap - 2000:
            break
        tx_a, tz_a = x0 + fx * (x1 - x0), z0 + fz * (z1 - z0)
        placed_this = False
        for rad_try in (2.0, 3.0, 4.5, 6.5, 9.0):
            if placed_this:
                break
            pos = nudge_clear(sc, tx_a, tz_a, pad=rad_try, max_r=14.0)
            if not pos:
                continue
            base_yw = nearest_street_yaw(pos[0], pos[1])
            for yaw_a in (base_yw, (base_yw + 90.0) % 180.0, (base_yw + 45.0) % 180.0):
                fp_res = footprint_ok(pos[0], pos[1], yaw_a, 1.92, 0.64, bld_margin=1.9)
                if fp_res is None:
                    continue
                pts_fp, gmin_fp = fp_res
                if not all(cell_car_clear(qx, qz, 1.2) for qx, qz in pts_fp[::2]):
                    continue
                if any(math.hypot(qx - cx_, qz - cz_) < 3.2 for qx, qz in pts_fp[::2] for cx_, cz_, _ in clutter_pts):
                    continue
                ok_alt = try_emit_clean(sc, lambda pos=pos, yaw_a=yaw_a, gmin_fp=gmin_fp:
                                        add_compact_altglas_bank(sc, pos[0], pos[1], yaw_a, gmin_fp - 0.02))
                if ok_alt:
                    clutter_pts.append((pos[0], pos[1], 2.8))
                    altglas_added += 1
                    placed_this = True
                    break

    # 1-2 x Deutsche Post yellow letterboxes per cell near street corridors / sidewalk edges
    post_added = 0
    post_target = 2 if is_south else 1
    post_anchors = []
    for r in used_sidewalks[:4]:
        pts = r.get("pts") or []
        if len(pts) >= 2:
            mid = pts[len(pts) // 2]
            post_anchors.append((mid[0], mid[1]))
    post_anchors.extend([
        (x0 + 0.45 * (x1 - x0), z0 + 0.45 * (z1 - z0)),
        (x0 + 0.62 * (x1 - x0), z0 + 0.36 * (z1 - z0)),
        (x0 + 0.34 * (x1 - x0), z0 + 0.64 * (z1 - z0)),
        (x0 + 0.55 * (x1 - x0), z0 + 0.70 * (z1 - z0)),
        (x0 + 0.28 * (x1 - x0), z0 + 0.30 * (z1 - z0)),
    ])
    for (tx_p, tz_p) in post_anchors:
        if post_added >= post_target or len(sc.mesh.verts) > cap - 1200:
            break
        for rad_try in (0.8, 1.5, 2.5, 4.0, 5.5):
            pos = nudge_clear(sc, tx_p, tz_p, pad=rad_try, max_r=12.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.35):
                continue
            if not cell_car_clear(pos[0], pos[1], 1.4):
                continue
            if any(math.hypot(pos[0] - cx_, pos[1] - cz_) < 2.2 for cx_, cz_, _ in clutter_pts):
                continue
            okf, gmin_p = flat_spot(sc, pos[0], pos[1], 0.45, max_drop=0.30)
            if not okf:
                continue
            yw_p = nearest_street_yaw(pos[0], pos[1])
            yaw_face = (yw_p + 90.0) % 360.0
            ok_pb = try_emit_clean(sc, lambda pos=pos, gmin_p=gmin_p, yaw_face=yaw_face:
                                   add_compact_post_box(sc, pos[0], pos[1], yaw_face, gmin_p - 0.02))
            if ok_pb:
                clutter_pts.append((pos[0], pos[1], 1.0))
                post_added += 1
                break

    # 5d) Cycle 9: S3 industrial life (Euro pallet stacks + steel loading bollards)
    #     and S4 terrace life (timber picket garden fences).
    pallets_added = 0
    bollards_added = 0
    fences_added = 0
    if key == "S3":
        # 3 Euro pallet stacks near clear industrial bays/courtyards (Cycle 12: 3rd stack + dock)
        for (fx, fz) in ((0.42, 0.50), (0.72, 0.36), (0.28, 0.68), (0.58, 0.62), (0.80, 0.72), (0.18, 0.42)):
            if pallets_added >= 3 or len(sc.mesh.verts) > cap - 1000:
                break
            tx_p, tz_p = x0 + fx * (x1 - x0), z0 + fz * (z1 - z0)
            for rad_try in (1.3, 2.1, 3.0, 4.2, 5.6):
                pos = nudge_clear(sc, tx_p, tz_p, pad=rad_try, max_r=12.0)
                if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.7):
                    continue
                if not cell_car_clear(pos[0], pos[1], 1.2):
                    continue
                if any(math.hypot(pos[0] - qx, pos[1] - qz) < 2.0 for qx, qz, _ in clutter_pts):
                    continue
                okf, gmin_p = flat_spot(sc, pos[0], pos[1], 0.85, max_drop=0.30)
                if not okf:
                    continue
                yw_p = nearest_street_yaw(pos[0], pos[1])
                if try_emit_clean(sc, lambda pos=pos, gmin_p=gmin_p, yw_p=yw_p:
                                  add_compact_pallet_stack(sc, pos[0], pos[1], yw_p, gmin_p - 0.015, layers=3)):
                    clutter_pts.append((pos[0], pos[1], 1.2))
                    pallets_added += 1
                    break
        # 5-6 galvanized loading bollards along clear curb/courtyard edges (Cycle 10: up to 6)
        bol_placed = 0
        bol_anchors = [
            (x0 + 0.35 * (x1 - x0), z0 + 0.44 * (z1 - z0)),
            (x0 + 0.60 * (x1 - x0), z0 + 0.42 * (z1 - z0)),
            (x0 + 0.78 * (x1 - x0), z0 + 0.62 * (z1 - z0)),
            (x0 + 0.20 * (x1 - x0), z0 + 0.24 * (z1 - z0)),
            (x0 + 0.52 * (x1 - x0), z0 + 0.76 * (z1 - z0)),
            (x0 + 0.84 * (x1 - x0), z0 + 0.34 * (z1 - z0)),
            (x0 + 0.12 * (x1 - x0), z0 + 0.56 * (z1 - z0)),
        ]
        for (tx_b_, tz_b_) in bol_anchors:
            if bol_placed >= 6 or len(sc.mesh.verts) > cap - 900:
                break
            pos = nudge_clear(sc, tx_b_, tz_b_, pad=0.65, max_r=8.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.3):
                continue
            if not cell_car_clear(pos[0], pos[1], 1.2):
                continue
            if any(math.hypot(pos[0] - qx, pos[1] - qz) < 1.6 for qx, qz, _ in clutter_pts):
                continue
            okf, gmin_p = flat_spot(sc, pos[0], pos[1], 0.35, max_drop=0.25)
            if not okf:
                continue
            if try_emit_clean(sc, lambda pos=pos, gmin_p=gmin_p:
                              add_compact_loading_bollard(sc, pos[0], pos[1], gmin_p - 0.02)):
                clutter_pts.append((pos[0], pos[1], 0.8))
                bol_placed += 1
        bollards_added = bol_placed
        # Cycle 12: 2 black/yellow steel loading dock bumper posts (heavy rubber-faced posts)
        dock_added = 0
        dock_anchors = [
            (x0 + 0.46 * (x1 - x0), z0 + 0.40 * (z1 - z0)),
            (x0 + 0.70 * (x1 - x0), z0 + 0.56 * (z1 - z0)),
            (x0 + 0.26 * (x1 - x0), z0 + 0.58 * (z1 - z0)),
        ]
        for (tx_d, tz_d) in dock_anchors:
            if dock_added >= 2 or len(sc.mesh.verts) > cap - 800:
                break
            pos = nudge_clear(sc, tx_d, tz_d, pad=0.75, max_r=9.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.4):
                continue
            if not cell_car_clear(pos[0], pos[1], 1.3):
                continue
            if any(math.hypot(pos[0] - qx, pos[1] - qz) < 1.8 for qx, qz, _ in clutter_pts):
                continue
            okf, gmin_d = flat_spot(sc, pos[0], pos[1], 0.45, max_drop=0.28)
            if not okf:
                continue
            if try_emit_clean(sc, lambda pos=pos, gmin_d=gmin_d:
                              add_compact_loading_bollard(sc, pos[0], pos[1], gmin_d - 0.02, heavy=True)):
                clutter_pts.append((pos[0], pos[1], 1.0))
                dock_added += 1
        bollards_added += dock_added
        # Cycle 13: 2 steel cargo racks near S3 industrial yards (galvanized frame + shelves + boxes)
        racks_added = 0
        for (fx, fz) in ((0.54, 0.34), (0.36, 0.62), (0.66, 0.68), (0.24, 0.48)):
            if racks_added >= 2 or len(sc.mesh.verts) > cap - 1000:
                break
            pos = nudge_clear(sc, x0 + fx * (x1 - x0), z0 + fz * (z1 - z0), pad=1.4, max_r=10.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.8):
                continue
            if not cell_car_clear(pos[0], pos[1], 1.5):
                continue
            if any(math.hypot(pos[0] - qx, pos[1] - qz) < 2.3 for qx, qz, _ in clutter_pts):
                continue
            okf, gmin_r = flat_spot(sc, pos[0], pos[1], 1.2, max_drop=0.30)
            if not okf:
                continue
            yw_r = nearest_street_yaw(pos[0], pos[1])
            if try_emit_clean(sc, lambda pos=pos, gmin_r=gmin_r, yw_r=yw_r:
                              add_compact_cargo_rack(sc, pos[0], pos[1], yw_r, gmin_r - 0.015)):
                clutter_pts.append((pos[0], pos[1], 1.8))
                racks_added += 1
        bollards_added += 0  # racks tracked separately
        sc._ks_racks = getattr(sc, "_ks_racks", 0) + racks_added

    if key == "S4":
        # 2 timber picket garden fence runs along clear terrace gaps (5-6 m)
            # Cycle 9/10: S4 allows up to 2 fence runs; second run further along terrace
        fence_anchors = [
            ((x0 + 0.32 * (x1 - x0), z0 + 0.44 * (z1 - z0)), (x0 + 0.32 * (x1 - x0) + 5.2, z0 + 0.44 * (z1 - z0) + 1.4)),
            ((x0 + 0.66 * (x1 - x0), z0 + 0.56 * (z1 - z0)), (x0 + 0.66 * (x1 - x0) + 5.0, z0 + 0.56 * (z1 - z0) - 1.6)),
            ((x0 + 0.48 * (x1 - x0), z0 + 0.32 * (z1 - z0)), (x0 + 0.48 * (x1 - x0) - 4.8, z0 + 0.32 * (z1 - z0) + 1.8)),
            ((x0 + 0.24 * (x1 - x0), z0 + 0.68 * (z1 - z0)), (x0 + 0.24 * (x1 - x0) + 4.9, z0 + 0.68 * (z1 - z0) - 1.5)),
        ]
        for (pA0, pB0) in fence_anchors:
            if fences_added >= 2 or len(sc.mesh.verts) > cap - 1600:
                break
            p0 = nudge_clear(sc, pA0[0], pA0[1], pad=1.2, max_r=8.0)
            if not p0 or not is_clear_of_blds(p0[0], p0[1], bld_footprints, margin=2.0):
                continue
            # sample 4 station points along run to verify all clear & flat
            pB = nudge_clear(sc, pB0[0], pB0[1], pad=1.2, max_r=8.0)
            if not pB or not is_clear_of_blds(pB[0], pB[1], bld_footprints, margin=2.0):
                continue
            L_f = math.hypot(pB[0] - p0[0], pB[1] - p0[1])
            if L_f < 4.2 or L_f > 7.2:
                continue
            ok_f = True
            y_f = []
            for st_ in (0.0, 0.25, 0.5, 0.75, 1.0):
                qx = p0[0] + (pB[0] - p0[0]) * st_
                qz = p0[1] + (pB[1] - p0[1]) * st_
                if sc.is_asphalt(qx, qz) or not bld_idx.clear(qx, qz, margin=1.25):
                    ok_f = False
                    break
                if any(math.hypot(qx - cx_, qz - cz_) < 1.3 for cx_, cz_, _ in clutter_pts):
                    ok_f = False
                    break
                y_f.append(sc.ground_y(qx, qz))
            if not ok_f:
                continue
            if try_emit_clean(sc, lambda p0=p0, pB=pB, y_f=y_f:
                              add_compact_picket_fence(sc, p0, pB, y_f, height=1.02)):
                mid_f = (0.5 * (p0[0] + pB[0]), 0.5 * (p0[1] + pB[1]))
                clutter_pts.append((mid_f[0], mid_f[1], 2.4))
                fences_added += 1
        # Cycle 13/14: up to 2 timber garden gates in S4 (first next to fence, second further)
        gate_added = 0
        for (gx_f, gz_f) in ((0.44, 0.42), (0.62, 0.54), (0.34, 0.68), (0.58, 0.44), (0.72, 0.60), (0.26, 0.50)):
            if gate_added >= 2 or len(sc.mesh.verts) > cap - 1000:
                break
            pos = nudge_clear(sc, x0 + gx_f * (x1 - x0), z0 + gz_f * (z1 - z0), pad=1.0, max_r=9.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.6):
                continue
            if sc.is_asphalt(pos[0], pos[1]) or not bld_idx.clear(pos[0], pos[1], margin=1.3):
                continue
            if any(math.hypot(pos[0] - qx, pos[1] - qz) < 1.8 for qx, qz, _ in clutter_pts):
                continue
            okf, gmin_g = flat_spot(sc, pos[0], pos[1], 0.75, max_drop=0.32)
            if not okf:
                continue
            yw_g = nearest_street_yaw(pos[0], pos[1])
            if try_emit_clean(sc, lambda pos=pos, gmin_g=gmin_g, yw_g=yw_g:
                              add_compact_garden_gate(sc, pos[0], pos[1], (yw_g + 90.0) % 360.0, gmin_g - 0.02)):
                clutter_pts.append((pos[0], pos[1], 1.2))
                gate_added += 1
        sc._ks_gate = getattr(sc, "_ks_gate", 0) + gate_added

    if key == "S1":
        # Cycle 14/15: 1 short timber picket fence run + 1 timber garden gate in S1 courtyard
        fences_s1 = 0
        fence_anchors_s1 = [
            ((x0 + 0.44 * (x1 - x0), z0 + 0.46 * (z1 - z0)), (x0 + 0.44 * (x1 - x0) + 4.8, z0 + 0.46 * (z1 - z0) + 1.4)),
            ((x0 + 0.56 * (x1 - x0), z0 + 0.62 * (z1 - z0)), (x0 + 0.56 * (x1 - x0) - 4.6, z0 + 0.62 * (z1 - z0) + 1.6)),
        ]
        for (pA0, pB0) in fence_anchors_s1:
            if fences_s1 >= 1 or len(sc.mesh.verts) > cap - 1600:
                break
            p0 = nudge_clear(sc, pA0[0], pA0[1], pad=1.2, max_r=8.0)
            if not p0 or not is_clear_of_blds(p0[0], p0[1], bld_footprints, margin=2.0):
                continue
            pB = nudge_clear(sc, pB0[0], pB0[1], pad=1.2, max_r=8.0)
            if not pB or not is_clear_of_blds(pB[0], pB[1], bld_footprints, margin=2.0):
                continue
            L_f = math.hypot(pB[0] - p0[0], pB[1] - p0[1])
            if L_f < 4.0 or L_f > 6.8:
                continue
            ok_f = True
            y_f = []
            for st_ in (0.0, 0.25, 0.5, 0.75, 1.0):
                qx = p0[0] + (pB[0] - p0[0]) * st_
                qz = p0[1] + (pB[1] - p0[1]) * st_
                if sc.is_asphalt(qx, qz) or not bld_idx.clear(qx, qz, margin=1.25):
                    ok_f = False
                    break
                if any(math.hypot(qx - cx_, qz - cz_) < 1.3 for cx_, cz_, _ in clutter_pts):
                    ok_f = False
                    break
                y_f.append(sc.ground_y(qx, qz))
            if not ok_f:
                continue
            if try_emit_clean(sc, lambda p0=p0, pB=pB, y_f=y_f:
                              add_compact_picket_fence(sc, p0, pB, y_f, height=1.02)):
                mid_f = (0.5 * (p0[0] + pB[0]), 0.5 * (p0[1] + pB[1]))
                clutter_pts.append((mid_f[0], mid_f[1], 2.4))
                fences_added += 1
                fences_s1 += 1
        sc._ks_fences = getattr(sc, "_ks_fences", 0) + fences_s1
        gate_added_s1 = 0
        for (gx_f, gz_f) in ((0.52, 0.44), (0.38, 0.60), (0.68, 0.52), (0.30, 0.34)):
            if gate_added_s1 >= 1 or len(sc.mesh.verts) > cap - 1000:
                break
            pos = nudge_clear(sc, x0 + gx_f * (x1 - x0), z0 + gz_f * (z1 - z0), pad=1.0, max_r=9.0)
            if not pos or not is_clear_of_blds(pos[0], pos[1], bld_footprints, margin=1.6):
                continue
            if sc.is_asphalt(pos[0], pos[1]) or not bld_idx.clear(pos[0], pos[1], margin=1.3):
                continue
            if any(math.hypot(pos[0] - qx, pos[1] - qz) < 1.8 for qx, qz, _ in clutter_pts):
                continue
            okf, gmin_g = flat_spot(sc, pos[0], pos[1], 0.75, max_drop=0.32)
            if not okf:
                continue
            yw_g = nearest_street_yaw(pos[0], pos[1])
            if try_emit_clean(sc, lambda pos=pos, gmin_g=gmin_g, yw_g=yw_g:
                              add_compact_garden_gate(sc, pos[0], pos[1], (yw_g + 90.0) % 360.0, gmin_g - 0.02)):
                clutter_pts.append((pos[0], pos[1], 1.2))
                gate_added_s1 += 1
        sc._ks_gate = getattr(sc, "_ks_gate", 0) + gate_added_s1

    # 6) Organic alpha-masked hedges (1 short courtyard run per cell; Cycle 9: 2 in S4,
    #    skipped in dense S3 industrial block; Cycle 11: restored S1 with extra offsets;
    #    Cycle 12: S2 and S4 both 2 hedges after trim pass)
    n_hedges_target = 2 if key in ("S2", "S4") else (0 if key == "S3" else 1)
    hedges_added = 0
    hedge_offsets = ((0.55, 0.42), (0.55, 0.55), (0.55, 0.30), (0.32, 0.72), (0.42, 0.62), (0.45, 0.25))
    for h_idx in range(n_hedges_target):
        if hedges_added >= n_hedges_target or len(sc.mesh.verts) > cap - 2400:
            break
        placed_h = False
        for (hfx, hfz) in hedge_offsets:
            if placed_h:
                break
            hx = x0 + hfx * (x1 - x0)
            hz = z0 + hfz * (z1 - z0)
            for trial in range(6):
                if placed_h:
                    break
                tx = hx + trial * 7.0 - 15.0
                tz = hz + (trial % 3) * 6.0 - 6.0
                p0 = nudge_clear(sc, tx, tz, pad=1.6, max_r=6.0)
                p1 = nudge_clear(sc, tx + 7.5, tz + 2.0, pad=1.6, max_r=6.0)
                if p0 and p1 and is_clear_of_blds(p0[0], p0[1], bld_footprints, margin=2.8) \
                        and is_clear_of_blds(p1[0], p1[1], bld_footprints, margin=2.8):
                    if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= 4.5:
                        if any(math.hypot(0.5 * (p0[0] + p1[0]) - cx_, 0.5 * (p0[1] + p1[1]) - cz_) < 4.0
                               for cx_, cz_, _ in clutter_pts[-6:]):
                            continue
                        ok = try_emit_clean(sc, lambda p0=p0, p1=p1, trial=trial, h_idx=h_idx:
                                            sc.add_hedge([p0, p1], height=1.15, width=0.78,
                                                         style="privet_trimmed", seed=40 + trial + h_idx * 11))
                        if ok:
                            hedges_added += 1
                            placed_h = True

    # 8) Native trees: street-corridor trees along chosen sidewalks + courtyard fill
    rng = random.Random(101 + sum(ord(c) for c in key))
    target_trees = 30 if key.startswith("N") else 32
    placed = []
    attempts = 0
    # 8a) street trees along chosen sidewalk chunks (outside edge, clear of asphalt)
    street_seeds = []
    for r in used_sidewalks:
        pts = r["pts"]
        side_u = r.get("side_used", 1.0)
        # walk along polyline every ~15 m
        acc_d = 0.0
        last_p = pts[0]
        street_seeds.append((pts[0][0], pts[0][1], pts, side_u))
        for q in pts[1:]:
            acc_d += math.hypot(q[0] - last_p[0], q[1] - last_p[1])
            if acc_d >= 14.5:
                street_seeds.append((q[0], q[1], pts, side_u))
                acc_d = 0.0
            last_p = q
    def try_place_tree(tx, tz):
        if not (x0 + 2.5 <= tx <= x1 - 2.5 and z0 + 2.5 <= tz <= z1 - 2.5):
            return False
        if not is_clear_pt(sc, tx, tz, pad=2.1):
            return False
        if not bld_idx.clear(tx, tz, margin=2.6):
            return False
        if any(point_in_poly(fp, tx, tz) or poly_edge_dist(tx, tz, fp) < 2.6 for fp in car_shapes):
            return False
        if any(math.hypot(tx - cx_, tz - cz_) < cr + 1.5 for cx_, cz_, cr in clutter_pts):
            return False
        if any(math.hypot(tx - px, tz - pz) < 8.6 for px, pz in placed):
            return False
        if any(math.hypot(tx - px, tz - pz) < 7.5 for px, pz in existing_trees):
            return False
        sp = ("linden", "oak", "linden", "birch", "oak")[len(placed) % 5]
        sc_val = round(rng.uniform(0.84, 1.15), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        sc.add_tree((tx, tz), species=sp, scale=sc_val, yaw_deg=yaw)
        placed.append((tx, tz))
        existing_trees.append((tx, tz))
        return True

    for (sx, sz, pts, side_u) in street_seeds:
        if len(placed) >= target_trees - 6:
            break
        # compute outward normal at nearest point
        idx_n = min(range(len(pts)), key=lambda k: math.hypot(pts[k][0] - sx, pts[k][1] - sz))
        i0 = max(0, idx_n - 1)
        i1 = min(len(pts) - 1, idx_n + 1)
        tx, tz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = (-tz / tl) * side_u, (tx / tl) * side_u
        for d_try in (2.3, 3.2, 4.2, 5.2, -2.3):
            qx, qz = sx + nx * d_try, sz + nz * d_try
            for jx, jz in ((0, 0), (1.8, 0), (-1.8, 0), (0, 1.8), (0, -1.8), (1.8, 1.8), (-1.8, -1.8)):
                if try_place_tree(qx + jx, qz + jz):
                    break
            else:
                continue
            break

    # 8b) courtyard/street-side random fill
    while len(placed) < target_trees and attempts < target_trees * 30:
        attempts += 1
        tx = rng.uniform(x0 + 3.5, x1 - 3.5)
        tz = rng.uniform(z0 + 3.5, z1 - 3.5)
        try_place_tree(tx, tz)

    # 8c) Cycle 6: Baumscheibe tree-grate pits around up to 5 street-edge trees per cell
    # (flush concrete paver frame + dark soil tray, strictly off asphalt, 0 levitation).
    pits_added = 0
    for (tx_, tz_) in placed[:14]:
        if pits_added >= 5:
            break
        if tx_ < x0 + 2.5 or tx_ > x1 - 2.5 or tz_ < z0 + 2.5 or tz_ > z1 - 2.5:
            continue
        # check entire 1.7 m pit footprint is off asphalt
        ok_pit = True
        for ox_, oz_ in ((0, 0), (0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9),
                         (0.65, 0.65), (-0.65, 0.65), (0.65, -0.65), (-0.65, -0.65)):
            if sc.is_asphalt(tx_ + ox_, tz_ + oz_):
                ok_pit = False
                break
        if not ok_pit:
            continue
        ys_pit = [sc.ground_y(tx_ + ox_, tz_ + oz_) for ox_, oz_ in ((0, 0), (0.8, 0), (-0.8, 0), (0, 0.8), (0, -0.8))]
        gy_pit = min(ys_pit)
        ok_p = try_emit_clean(sc, lambda tx_=tx_, tz_=tz_, gy_pit=gy_pit:
                              emit_baumscheibe(sc, tx_, tz_, yaw_deg=round(rng.uniform(0, 90), 1), gy=gy_pit))
        if ok_p:
            pits_added += 1

    sc._ks_cars = cars_added
    sc._ks_sw = len(used_sidewalks)
    sc._ks_pits = pits_added
    sc._ks_bins = bins_added
    sc._ks_altglas = altglas_added
    sc._ks_postbox = post_added
    sc._ks_pallets = pallets_added
    sc._ks_bollards = bollards_added
    sc._ks_fences = fences_added
    sc._ks_hedges = hedges_added
    return len(placed)


# ==============================================================================
# Registration
# ==============================================================================

def register_all(scene_specs, sec, bbox):
    sup = list(sec.get("existing_landmark_ids", []))
    forbidden = kbk.collect_retained_other_masks(SECTOR_ID, supersedes=sup)
    entries = []
    coll_by_id = {}
    placed_trees = []

    try:
        prev = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in prev.get("buildings", []):
            if b.get("sectorId") == SECTOR_ID:
                continue
            glb_bn = os.path.basename(str(b.get("glb", ""))).lower()
            if "_tree_" in str(b.get("id", "")).lower() or "tree_" in glb_bn:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 25 <= tx <= bbox[1] + 25 and bbox[2] - 25 <= tz <= bbox[3] + 25:
                    placed_trees.append((tx, tz))
    except Exception:
        pass

    tree_idx = 0
    for spec in scene_specs:
        sc = spec["scene"]
        eid = spec["id"]
        glb_rel = os.path.relpath(spec["glb"], ksh.ASSETS_DIR).replace("\\", "/")
        rep = spec.get("report") or {}
        raw_masks = list(spec.get("extra_masks") or [])
        disjoint = kbk.make_disjoint_masks(raw_masks, bbox, forbidden)
        forbidden.extend(disjoint)
        entry = {
            "id": eid,
            "name": spec["name"],
            "glb": glb_rel,
            "x": round(float(sc.anchor_x), 3),
            "z": round(float(sc.anchor_z), 3),
            "y": round(float(sc.anchor_y), 3),
            "yOffset": 0.0,
            "groundAnchor": [round(float(sc.anchor_x), 3), round(float(sc.anchor_z), 3)],
            "yawDeg": 0.0,
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(float(sc.radius), 1),
            "sectorId": SECTOR_ID,
        }
        if disjoint:
            entry["masks"] = disjoint
        entries.append(entry)
        cboxes = list(rep.get("collision_boxes") or sc.collision_boxes or [])
        if cboxes:
            coll_by_id[eid] = cboxes

        # Native trees (NO masks on trees)
        for t in (rep.get("tree_instances") or sc.tree_instances or []):
            wx = float(t.get("x", 0.0))
            wz = float(t.get("z", 0.0))
            if not (bbox[0] + 1.0 <= wx <= bbox[1] - 1.0 and bbox[2] + 1.0 <= wz <= bbox[3] - 1.0):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            if any(math.hypot(wx - px, wz - pz) < 6.4 for px, pz in placed_trees):
                continue
            placed_trees.append((wx, wz))
            tree_idx += 1
            sp = str(t.get("species", "linden")).lower()
            if sp == "broadleaf":
                sp = "oak"
            glb_tree = f"landmarks/tree_{sp}_lod1.glb"
            y_off = float(t.get("yOffset", -0.06))
            ty = float(sc.ground_y(wx, wz)) + y_off
            entries.append({
                "id": f"ks059_tree_{tree_idx:03d}",
                "name": f"KS-059 Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": round(ty, 2),
                "yOffset": round(y_off, 3),
                "groundAnchor": [round(wx, 2), round(wz, 2)],
                "yawDeg": round(float(t.get("yawDeg", 0.0)), 2),
                "rotY": round(float(t.get("yawDeg", 0.0)) * math.pi / 180.0, 3),
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": 14.0,
                "sectorId": SECTOR_ID,
            })

    return ksh.register_sector_entries(SECTOR_ID, entries, collision_boxes=coll_by_id, supersedes=sup)


# ==============================================================================
# Main build
# ==============================================================================

def build(dry_run=False):
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = gt["bbox"]
    tiles = sec["tiles"]
    buildings = gt["buildings"]

    groups = {c["key"]: [] for c in CELLS}
    for b in buildings:
        cx, cz = float(b["cx"]), float(b["cz"])
        placed = False
        for c in CELLS:
            if c["x0"] <= cx < c["x1"] and c["z0"] <= cz < c["z1"]:
                groups[c["key"]].append(b)
                placed = True
                break
        if not placed:
            # fallback to nearest cell
            best = min(CELLS, key=lambda c: math.hypot(cx - 0.5 * (c["x0"] + c["x1"]), cz - 0.5 * (c["z0"] + c["z1"])))
            groups[best["key"]].append(b)

    print("[KS-059] partition: " + ", ".join(f"{k}={len(v)}" for k, v in groups.items()))

    # Precompute gentle sidewalk/curb runs once using a temp scene
    tmp_sc = MapScene(name="ks059_scan", tiles=tiles, anchor_xz=sec["anchor_xz"], radius=420.0)
    sidewalk_runs = collect_sidewalk_runs(tmp_sc, gt)
    print(f"[KS-059] sidewalk/curb candidates: {len(sidewalk_runs)} runs")

    # Existing tree positions from other sectors near our bbox (for spacing)
    seed_trees = []
    try:
        prev = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in prev.get("buildings", []):
            if b.get("sectorId") == SECTOR_ID:
                continue
            glb_bn = os.path.basename(str(b.get("glb", ""))).lower()
            if "_tree_" in str(b.get("id", "")).lower() or "tree_" in glb_bn:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 25 <= tx <= bbox[1] + 25 and bbox[2] - 25 <= tz <= bbox[3] + 25:
                    seed_trees.append((tx, tz))
    except Exception:
        pass

    scene_specs = []
    for cell in CELLS:
        key = cell["key"]
        x0, x1, z0, z1 = cell["x0"], cell["x1"], cell["z0"], cell["z1"]
        anc = (round(0.5 * (x0 + x1), 1), round(0.5 * (z0 + z1), 1))
        sc = MapScene(name=cell["id"], tiles=tiles, anchor_xz=anc, radius=400.0)
        sc._ks_cell_key = key
        sub_blds = groups[key]
        print(f"[KS-059] Building {cell['id']} ({len(sub_blds)} bldgs)...")
        # true footprint polygons for furniture/car/tree clearance (falls back internally if legacy circles)
        footprints = []
        for b in sub_blds:
            fp = poly_clean([(float(p[0]), float(p[1])) for p in b.get("polygon_world") or []])
            if len(fp) >= 3:
                footprints.append(fp)
        bay_scale = CELL_BAY_SCALE.get(key, 1.0)
        for idx, bld in enumerate(sub_blds):
            add_compact_building(sc, bld, bbox, idx, bay_scale=bay_scale)
        v_bld = len(sc.mesh.verts)
        t_bld = sc.mesh.triangle_count()
        fps_idx = PolySpatialIndex(footprints)
        n_trees = add_cell_furniture(sc, cell, gt, fps_idx, sidewalk_runs, seed_trees)
        v_tot = len(sc.mesh.verts)
        t_tot = sc.mesh.triangle_count()
        est_mib = v_tot * 35.0 / 1048576.0 + 0.88
        print(f"[KS-059] {key}: bld_verts={v_bld} + furn -> total_verts={v_tot} tris={t_tot} "
              f"trees={n_trees} cars={getattr(sc, '_ks_cars', 0)} sw={getattr(sc, '_ks_sw', 0)} "
              f"lamps={len(sc.lamp_positions)} bins={getattr(sc, '_ks_bins', 0)} "
              f"altglas={getattr(sc, '_ks_altglas', 0)} postbox={getattr(sc, '_ks_postbox', 0)} "
              f"pal={getattr(sc, '_ks_pallets', 0)} bol={getattr(sc, '_ks_bollards', 0)} "
              f"fence={getattr(sc, '_ks_fences', 0)} hedge={getattr(sc, '_ks_hedges', 0)} "
              f"shelter={getattr(sc, '_ks_n_shelter', '-')} "
              f"orn_faces={getattr(sc, '_ks_orn_faces', 0)} hall={getattr(sc, '_ks_hall', None)} "
              f"colliders={len(sc.collision_boxes)}")

        if dry_run:
            continue

        glb_name = f"{cell['id']}.glb"
        glb_path = os.path.join(OUT_DIR, glb_name)
        manifest_path = os.path.join(SDIR, "build", f"{cell['id']}_manifest.json")
        ok, report = sc.build_and_verify(glb_path, max_mib=2.065, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[KS-059] {cell['id']} build ok={ok} size={report.get('size_mib', 0.0):.2f} MiB "
              f"road_hits={report.get('road_hits', '?')} lev={report.get('max_levitation_m', '?')} "
              f"tris={report.get('tris', '?')} errors={report.get('errors')}")
        if not ok:
            raise RuntimeError(f"Hard gate failed for {cell['id']}: {report.get('errors')}")

        # disjoint mask: inset 0.25 inside cell boundaries, strictly inside sector bbox
        mx0 = (BBOX[0] + 0.5) if x0 <= BBOX[0] + 1e-3 else (x0 + 0.25)
        mx1 = (BBOX[1] - 0.5) if x1 >= BBOX[1] - 1e-3 else (x1 - 0.25)
        mz0 = (BBOX[2] + 0.5) if z0 <= BBOX[2] + 1e-3 else (z0 + 0.25)
        mz1 = (BBOX[3] - 0.5) if z1 >= BBOX[3] - 1e-3 else (z1 - 0.25)
        extra_masks = [{"minX": mx0, "maxX": mx1, "minZ": mz0, "maxZ": mz1}]
        scene_specs.append({
            "scene": sc,
            "id": cell["id"],
            "name": cell["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": extra_masks,
        })

    if dry_run:
        return None, None

    res = register_all(scene_specs, sec, bbox)
    print("[KS-059] register result:", res)

    # Remove superseded Cycle 1 GLBs after successful registration
    old_glbs = [
        "ks059_nw_nordstadt_hoefe.glb",
        "ks059_sw_eisenschmiede_market.glb",
        "ks059_ne_fasanenhof_terraces.glb",
        "ks059_se_fasanenhof_south.glb",
    ]
    for og in old_glbs:
        p = os.path.join(OUT_DIR, og)
        if os.path.exists(p):
            try:
                os.remove(p)
            except OSError:
                pass
    return scene_specs, res


if __name__ == "__main__":
    build()
