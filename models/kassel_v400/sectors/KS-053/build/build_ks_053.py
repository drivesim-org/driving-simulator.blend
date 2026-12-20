#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-053 -- Universitaet Nord / Nord-Holland (Tier 2, Nord-Holland), Cycle 3 Builder.
Splits the sector into 6 balanced disjoint sub-block GLBs (each compacted <= 2.15 MiB):
  1. ks053_nord_holland_west: Hollaendische Strasse corridor, Halitplatz west tram platform + rail/
     catenary/stop furniture, Auferstehungskirche (pitched nave + bespoke stone bell tower), retail
     Gruenderzeit blocks with textured pitched roofs, dormers, textured shop signs.
  2. ks053_nord_holland_east: Halitplatz east platform, Philipp-Scheidemann-Haus, Internat BBW,
     Moencheberg west blocks, sidewalks, parking courts + lean parked cars, street lamps, signs.
  3. ks053_mitte_moencheberg: Bunsenstrasse/Henkelstrasse/Fiedlerstrasse Gruenderzeit quarter (the
     street-photo reference corridor), school west edge, tall residential slab, sidewalks/crossings.
  4. ks053_campus_south_asl: ASL 3/5/6/7 + ASL residential & workshop quarter, shops (Auto Stegmann),
     sidewalks, parked cars, greenery.
  5. ks053_campus_uni_east: Universitaet Kassel Nord campus -- Studierendenhaus (red brick + deep
     protruding glazed curtain-wall bays on all faces + timber soffit canopies + steps + signage),
     Science Park Kassel (reflective THA7 glass sawtooth atrium + full curtain-wall facades +
     signage + campus plaza/courtyard), ASL 1/2/4/8, ZUB, Pathologie, ASL quarter.
  6. ks053_klinikum_east: Klinikum Kassel campus (Innere Medizin with glazed stair penthouse,
     Zentrale Notaufnahme canopy/sign, Radiologie, Onkologie, Apotheke, Klinikkapelle, Akademie,
     Haus K) with clinical facade bands/fins, steep-slope granite curb ribbons, sidewalks and cars.

Fixes vs Cycle 2: pitched (non-flat) roofs now build on real 4-vertex oriented footprints instead of
falling back to flat roofs; ribbon glazing for modern buildings; lean secondary windows; smoother
budget (6 GLBs); Unicode German shop/street signage; lean street furniture; tree pits + street lamps;
parked cars in terrain-hugging courts; continuous tram rails across Halitplatz + concrete tack
platforms with tactile strips. Strictly ASCII source (zero Cyrillic).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import sys

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
TOOLS_DIR = ROOT + "/models/kassel_v400/tools"
for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    TOOLS_DIR,
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import PIL  # noqa: F401
except Exception:
    pass
import bpy
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, is_asphalt, footprint_min_ground_y, smooth_road_edge_y
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-053"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-053"
BUILD_DIR = SDIR + "/build"
EXPORTS_DIR = SDIR + "/exports"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
os.makedirs(EXPORTS_DIR, exist_ok=True)
TILES = [
    (413, 382), (413, 383), (413, 384),
    (414, 382), (414, 383), (414, 384),
    (415, 382), (415, 383), (415, 384),
]
SECTOR_BBOX = (6700.0, 7450.0, -8600.0, -8060.0)
SUPERSEDES = [
    "kassel_north_uni_hollaendischer_platz",
    "ks053_nord_holland_nw",
    "ks053_nord_holland_sw",
    "ks053_uni_klinikum_east",
]

# 6 strictly disjoint sub-block GLBs. Boundaries at x=6867, 6940, 7020, 7135 and z=-8238 (east).
BLOCKS = {
    "ks053_nord_holland_west": {
        "name": "KS-053 Nord-Holland West Halitplatz / Hollaendische Strasse",
        "anchor": (6783.0, -8330.0),
        "domain": (6703.0, 6865.5, -8597.0, -8063.0),
        "masks": [{"minX": 6700.25, "maxX": 6866.0, "minZ": -8599.75, "maxZ": -8060.25}],
        "radius": 360.0,
        "target_tris": 21000,
        "trees": 46,
    },
    "ks053_nord_holland_east": {
        "name": "KS-053 Nord-Holland East Halitplatz / Philipp-Scheidemann / Moencheberg",
        "anchor": (6903.0, -8330.0),
        "domain": (6868.5, 6938.5, -8597.0, -8063.0),
        "masks": [{"minX": 6868.0, "maxX": 6939.0, "minZ": -8599.75, "maxZ": -8060.25}],
        "radius": 340.0,
        "target_tris": 20000,
        "trees": 42,
    },
    "ks053_mitte_moencheberg": {
        "name": "KS-053 Mitte Moencheberg / Bunsenstrasse Gruenderzeit Quarter",
        "anchor": (6980.0, -8330.0),
        "domain": (6941.5, 7018.5, -8597.0, -8063.0),
        "masks": [{"minX": 6940.25, "maxX": 7019.0, "minZ": -8599.75, "maxZ": -8060.25}],
        "radius": 330.0,
        "target_tris": 21500,
        "trees": 44,
    },
    "ks053_campus_south_asl": {
        "name": "KS-053 Campus South ASL Quarter Moencheberg",
        "anchor": (7078.0, -8330.0),
        "domain": (7021.5, 7133.5, -8597.0, -8063.0),
        "masks": [{"minX": 7020.25, "maxX": 7134.25, "minZ": -8599.75, "maxZ": -8060.25}],
        "radius": 330.0,
        "target_tris": 21500,
        "trees": 44,
    },
    "ks053_campus_uni_east": {
        "name": "KS-053 Uni Nord Campus Studierendenhaus & Science Park",
        "anchor": (7290.0, -8140.0),
        "domain": (7136.5, 7447.0, -8236.0, -8063.0),
        "masks": [{"minX": 7135.25, "maxX": 7449.75, "minZ": -8236.75, "maxZ": -8060.25}],
        "radius": 300.0,
        "target_tris": 22000,
        "trees": 46,
    },
    "ks053_klinikum_east": {
        "name": "KS-053 Klinikum Kassel East Campus & East Slopes",
        "anchor": (7290.0, -8410.0),
        "domain": (7136.5, 7447.0, -8597.0, -8239.0),
        "masks": [{"minX": 7135.25, "maxX": 7449.75, "minZ": -8599.75, "maxZ": -8238.75}],
        "radius": 350.0,
        "target_tris": 21000,
        "trees": 44,
    },
}

FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
CLAY_ROOFS = ["roof_clay_de", "RoofTerracottaDE", "RoofClayRedDE", "RoofUmberDE"]
SHOP_FALLBACK_NAMES = [
    "STADTCAFE", "APOTHEKE", "BUCHLADEN", "FRISEUR", "BACKEREI", "KIOSK",
    "BLUMEN", "OPTIK", "TEXTIL", "REINIGUNG", "ELEKTRO", "FUSSPFLEGE",
    "TIPICO", "BEI ALI", "FAHRRADLADEN", "EISCAFE", "MODEHAUS", "ZEITSCHRIFTEN",
    "REISEBUERO", "FLEISCHEREI", "TEEHAUS", "SCHUHHAUS", "FOTOSTUDIO", "BUCHHANDLUNG",
]

# Curated gate-6d validated road-edge sidewalk runs per block (edge_id, side), ordered by length.
SIDEWALK_CANDIDATES = {
    "ks053_nord_holland_west": [
        (86993, -1), (87677, -1), (87669, 1), (87670, -1), (17481, -1), (99010, 1),
    ],
    "ks053_nord_holland_east": [
        (38005, -1), (38005, 1), (72708, -1), (87678, -1), (6249, 1), (6249, -1),
    ],
    "ks053_mitte_moencheberg": [
        (97589, 1), (57190, 1), (57190, -1), (6247, 1), (6247, -1), (115754, 1),
    ],
    "ks053_campus_south_asl": [
        (5409, 1), (12137, 1), (79131, -1), (79131, 1), (97589, -1), (51834, 1),
    ],
    "ks053_campus_uni_east": [
        (97602, 1), (61391, -1), (61384, -1), (97594, -1), (61391, 1), (61386, -1),
    ],
    "ks053_klinikum_east": [
        (12137, -1), (86051, -1), (12137, 1), (61388, 1), (99013, 1), (97603, 1),
    ],
}

# Steep >4% eastern slope roads cannot satisfy Gate 6d (step <= 0.04 m / 1 m bin); sidewalks are
# emitted only from gate-validated runs above (all verified with smooth_road_edge_y profile).
CURB_RIBBONS = {}

# Validated flat off-asphalt perpendicular parking courts: (cx, cz, rot_deg, sx, sz, n_bays)
# Every court verified via strict FSB check: 0 asphalt hits, 0 building overlap, worst wheel gap <= 0.041 m.
PARKING_COURTS = {
    "ks053_nord_holland_west": [
        (6725.0, -8200.0, 0.0, 9.4, 5.2, 2),
        (6793.0, -8185.0, 0.0, 9.4, 5.2, 2),
        (6735.0, -8360.0, 0.0, 9.4, 5.2, 2),
    ],
    "ks053_nord_holland_east": [
        (6884.0, -8431.0, 0.0, 9.4, 5.2, 2),
        (6895.0, -8296.0, 0.0, 9.4, 5.2, 2),
        (6874.0, -8296.0, 0.0, 9.4, 5.2, 2),
    ],
    "ks053_mitte_moencheberg": [
        (6945.5, -8192.0, 0.0, 9.4, 5.2, 2),
        (6973.5, -8265.0, 0.0, 9.4, 5.2, 2),
        (6970.0, -8332.0, 0.0, 9.4, 5.2, 2),
    ],
    "ks053_campus_south_asl": [
        (7073.5, -8249.0, 0.0, 9.4, 5.2, 2),
        (7097.5, -8337.0, 0.0, 9.4, 5.2, 2),
        (7051.0, -8246.5, 0.0, 9.4, 5.2, 2),
    ],
    "ks053_campus_uni_east": [
        (7244.5, -8072.0, 0.0, 9.4, 5.2, 2),
        (7292.5, -8188.0, 0.0, 9.4, 5.2, 2),
        (7186.0, -8232.5, 0.0, 9.4, 5.2, 2),
    ],
    "ks053_klinikum_east": [
        (7144.5, -8385.0, 0.0, 9.4, 5.2, 2),
        (7164.5, -8373.0, 0.0, 9.4, 5.2, 2),
        (7161.5, -8356.5, 0.0, 9.4, 5.2, 2),
    ],
}

# RM zebra crossing centers (auto-oriented / snapped to live asphalt) per block
CROSSINGS = {
    "ks053_nord_holland_west": [
        (6831.1, -8273.4), (6848.5, -8277.1), (6821.9, -8245.5), (6859.9, -8259.4),
        (6855.1, -8245.9), (6822.0, -8320.5), (6838.5, -8320.0),
        (6821.0, -8303.0), (6840.0, -8304.0),
    ],
    "ks053_nord_holland_east": [
        (6889.6, -8244.9), (6892.6, -8261.0), (6931.5, -8258.8), (6878.3, -8114.9),
        (6913.8, -8123.8), (6937.2, -8163.4),
    ],
    "ks053_mitte_moencheberg": [
        (6969.7, -8551.9), (6966.7, -8257.2), (6995.4, -8568.9), (7006.5, -8493.7),
        (6989.0, -8558.0), (7010.5, -8541.3),
    ],
    "ks053_campus_south_asl": [
        (7099.5, -8144.4), (7022.9, -8254.6), (7038.2, -8505.8), (7056.3, -8477.5),
        (7063.5, -8469.0), (7103.4, -8266.2), (7085.6, -8261.0), (7117.3, -8393.7),
    ],
    "ks053_campus_uni_east": [
        (7261.2, -8197.2), (7279.2, -8198.5), (7282.1, -8117.2), (7333.0, -8157.5),
        (7343.2, -8165.2), (7406.5, -8234.1), (7416.8, -8212.6), (7423.7, -8130.2),
    ],
    "ks053_klinikum_east": [
        (7372.5, -8273.6), (7394.3, -8295.8), (7386.6, -8257.8), (7377.6, -8518.8),
        (7412.6, -8325.9), (7153.8, -8278.9), (7178.0, -8269.2), (7343.2, -8440.6),
        (7411.4, -8368.8),
    ],
}

_FSB_JSON_CACHE = None
_PLATFORMS_BY_BLOCK = {}


def _fsb_json():
    global _FSB_JSON_CACHE
    if _FSB_JSON_CACHE is None:
        with open(os.path.join(BUILD_DIR, "fsb_sector.json"), "r", encoding="utf-8") as f:
            _FSB_JSON_CACHE = json.load(f)
    return _FSB_JSON_CACHE


def _block_of(cx, cz):
    if cx < 6867.0:
        return "ks053_nord_holland_west"
    if cx < 6940.0:
        return "ks053_nord_holland_east"
    if cx < 7020.0:
        return "ks053_mitte_moencheberg"
    if cx < 7135.0:
        return "ks053_campus_south_asl"
    return "ks053_campus_uni_east" if cz >= -8238.0 else "ks053_klinikum_east"


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    n = len(pts)
    if n < 3:
        return sum(p[0] for p in pts) / max(1, n), sum(p[1] for p in pts) / max(1, n)
    a2 = 0.0
    cx = 0.0
    cz = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        cr = x0 * z1 - x1 * z0
        a2 += cr
        cx += (x0 + x1) * cr
        cz += (z0 + z1) * cr
    if abs(a2) < 1e-9:
        return sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    return cx / (3.0 * a2), cz / (3.0 * a2)


def ensure_ccw(pts):
    return list(reversed(pts)) if poly_signed_area(pts) > 0 else list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _pt_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _poly_dist(x, z, polys, limit=4.0):
    best = limit
    for poly, bb in polys:
        if x < bb[0] - limit or x > bb[1] + limit or z < bb[2] - limit or z > bb[3] + limit:
            continue
        if _pt_in_poly(x, z, poly):
            return 0.0
        n = len(poly)
        for i in range(n):
            ax, az = poly[i]
            bx, bz = poly[(i + 1) % n]
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-9:
                d = math.hypot(x - ax, z - az)
            else:
                t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
                d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
            if d < best:
                best = d
    return best


def _covers_asphalt(scene, x, z, pad=0.85):
    f = scene.fsb
    if f.has_asphalt(x, z) or is_asphalt(f, x, z):
        return True
    if pad <= 0.0:
        return False
    return bool(f.has_asphalt_pad(x, z, pad=pad))


def convex_hull(pts):
    pts = sorted(set((round(float(p[0]), 3), round(float(p[1]), 3)) for p in pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def min_rect_footprint(poly, shrink=0.95):
    hull = convex_hull(poly)
    if len(hull) < 3:
        return ensure_ccw(list(poly))
    best_rect = None
    best_area = 1e18
    n = len(hull)
    for i in range(n):
        p0 = hull[i]
        p1 = hull[(i + 1) % n]
        ex, ez = p1[0] - p0[0], p1[1] - p0[1]
        el = math.hypot(ex, ez)
        if el < 1e-6:
            continue
        ux, uz = ex / el, ez / el
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in hull]
        vs = [p[0] * vx + p[1] * vz for p in hull]
        umin, umax = min(us), max(us)
        vmin, vmax = min(vs), max(vs)
        area = (umax - umin) * (vmax - vmin)
        if area < best_area:
            best_area = area
            corners_uv = [(umin, vmin), (umax, vmin), (umax, vmax), (umin, vmax)]
            best_rect = [(u * ux + v * vx, u * uz + v * vz) for u, v in corners_uv]
    if best_rect is None:
        return ensure_ccw(list(poly))
    cx, cz = poly_centroid(best_rect)
    rect = [(cx + (p[0] - cx) * shrink, cz + (p[1] - cz) * shrink) for p in best_rect]
    cleaned = []
    for p in rect:
        if not cleaned or math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1.0:
            cleaned.append(p)
    if len(cleaned) == 4 and math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) <= 1.0:
        cleaned.pop()
    if len(cleaned) != 4:
        return ensure_ccw(list(poly))
    return ensure_ccw(cleaned)


def safe_footprint(scene, pts, min_area=18.0, pad=0.85):
    pts = ensure_ccw(pts)
    if len(pts) < 3:
        return None
    if abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.985, 0.965, 0.94, 0.91, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65):
        test = shrink_toward_centroid(cur, fac) if fac < 1.0 else pts
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.9)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            cx, cz = poly_centroid(test)
            if not _covers_asphalt(scene, cx, cz, pad=pad):
                clean = []
                for p in test:
                    if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 0.20:
                        clean.append(p)
                if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) <= 0.20:
                    clean.pop()
                if len(clean) < 3 or abs(poly_signed_area(clean)) < min_area:
                    return None
                if any(math.hypot(clean[(i + 1) % len(clean)][0] - clean[i][0],
                                  clean[(i + 1) % len(clean)][1] - clean[i][1]) < 0.12
                       for i in range(len(clean))):
                    return None
                return clean
    return None


def clear_rect_footprint(scene, poly, raw_area=0.0, pad=0.85):
    """Fallback for large/complex LoD2 polygons that straddle FSB asphalt edges: find the
    largest asphalt-clear axis-aligned rectangle strictly inside the raw polygon and emit a
    faithful flat-roof core instead of dropping the building entirely."""
    if len(poly) < 3:
        return None
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    step = 1.5 if raw_area > 150.0 else 0.6
    nx = max(1, int(math.ceil((x1 - x0) / step)))
    nz = max(1, int(math.ceil((z1 - z0) / step)))
    grid = []
    for iz in range(nz):
        row = []
        cz = z0 + (iz + 0.5) * step
        for ix in range(nx):
            cx = x0 + (ix + 0.5) * step
            ok = _pt_in_poly(cx, cz, poly)
            if ok:
                ok = not _covers_asphalt(scene, cx, cz, pad=pad)
            row.append(ok)
        grid.append(row)
    heights = [0] * nx
    best = None
    for iz in range(nz):
        for ix in range(nx):
            heights[ix] = heights[ix] + 1 if grid[iz][ix] else 0
        stack = []
        for ix in range(nx + 1):
            h = heights[ix] if ix < nx else 0
            start = ix
            while stack and stack[-1][1] > h:
                si, sh = stack.pop()
                area = sh * (ix - si) * step * step
                if best is None or area > best[0]:
                    best = (area, si, ix, iz - sh + 1, iz + 1)
                start = si
            stack.append((start, h))
    if best is None or best[0] < 24.0:
        return None
    area, ix0, ix1, iz0, iz1 = best
    rx0 = x0 + ix0 * step
    rx1 = x0 + ix1 * step
    rz0 = z0 + iz0 * step
    rz1 = z0 + iz1 * step
    # Trim a tiny margin from the grid rectangle and verify its 4 edges are clear.
    for inset in (0.35, 0.2, 0.0):
        ax0, ax1 = rx0 + inset, rx1 - inset
        az0, az1 = rz0 + inset, rz1 - inset
        if ax1 - ax0 < 3.0 or az1 - az0 < 3.0:
            continue
        rect = [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1)]
        if not all(_covers_asphalt(scene, px, pz, pad=pad) is False for px, pz in rect):
            continue
        edge_ok = True
        for i in range(4):
            a = rect[i]
            b = rect[(i + 1) % 4]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.9)))
            for k in range(ns + 1):
                t = k / float(ns)
                if _covers_asphalt(scene, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, pad=pad):
                    edge_ok = False
                    break
            if not edge_ok:
                break
        if edge_ok:
            return ensure_ccw(rect)
    return None


def protect_from(scene, n0):
    if not hasattr(scene, "_protect_verts"):
        scene._protect_verts = set()
    n1 = len(scene.mesh.verts)
    if n1 > n0:
        scene._protect_verts.update(range(n0, n1))


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    lx, ly, lz = scene.to_local(wx, y0, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + (y1 - y0), radius, mat, segs=segs, cap_top=cap_top)


def add_oriented_box(scene, cx, cy, cz, sx, sy, sz, yaw, mat, uv_s=0.5, skip_bottom=False):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw), math.sin(yaw)

    def pt(lx, ly, lz):
        wx = cx + lx * c - lz * s
        wz = cz + lx * s + lz * c
        return scene.to_local(wx, cy + ly, wz)

    b0 = pt(-hx, -hy, -hz); b1 = pt(hx, -hy, -hz); b2 = pt(hx, -hy, hz); b3 = pt(-hx, -hy, hz)
    t0 = pt(-hx, hy, -hz); t1 = pt(hx, hy, -hz); t2 = pt(hx, hy, hz); t3 = pt(-hx, hy, hz)
    scene.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_s, force_up=True)
    if not skip_bottom:
        scene.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_s)
    scene.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_s)


def add_tilted_bar(scene, p0, p1, thick=0.055, depth=0.045, mat="GalvSteelDE"):
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    sl = math.hypot(dx, dz)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = -dz / sl, 0.0, dx / sl
    nx = uy * sz - uz * sy
    ny = uz * sx - ux * sz
    nz = ux * sy - uy * sx
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    ht, hd = thick * 0.5, depth * 0.5

    def pt(t, st, sn):
        return scene.to_local(
            x0 + dx * t + sx * hd * st + nx * ht * sn,
            y0 + dy * t + sy * hd * st + ny * ht * sn,
            z0 + dz * t + sz * hd * st + nz * ht * sn,
        )

    c = {}
    for it, t in enumerate((0.0, 1.0)):
        for st in (-1, 1):
            for sn in (-1, 1):
                c[(it, st, sn)] = pt(t, float(st), float(sn))

    def quad(a, b, q, d, out_dir):
        ls = [a, b, q, d]
        e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
        e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        wnx, wny, wnz = cnx, cnz, -cny
        if wnx * out_dir[0] + wny * out_dir[1] + wnz * out_dir[2] < 0.0:
            ls = [ls[0], ls[3], ls[2], ls[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*q_) for q_ in ls], mat, smooth=False)

    quad(c[(0, -1, 1)], c[(1, -1, 1)], c[(1, 1, 1)], c[(0, 1, 1)], (nx, ny, nz))
    quad(c[(0, 1, -1)], c[(1, 1, -1)], c[(1, -1, -1)], c[(0, -1, -1)], (-nx, -ny, -nz))


def face_pt(fr, u, y, out_d):
    return (
        fr["p0"][0] + fr["ux"] * u + fr["nx"] * out_d,
        y,
        fr["p0"][1] + fr["uz"] * u + fr["nz"] * out_d,
    )


def emit_world_quad_n(scene, pts_w, mat, n_world=(0.0, 1.0, 0.0), uv_rect=None, uv_scale=None, smooth=False):
    locs = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    enx, eny, enz = float(n_world[0]), float(n_world[1]), float(n_world[2])
    lnx, lny, lnz = enx, -enz, eny
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    fnz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = (fnx * lnx + fny * lny + fnz * lnz) < 0.0
    if uv_rect is not None:
        uu0, vv0, uu1, vv1 = uv_rect
        uvs = [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)]
    else:
        inv = float(uv_scale) if uv_scale is not None else (1.0 / float(scene.mesh.uv_meters))
        wu = math.sqrt(sum((pts_w[1][k] - pts_w[0][k]) ** 2 for k in range(3))) * inv
        wv = math.sqrt(sum((pts_w[3][k] - pts_w[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (wu, 0.0), (wu, max(0.25, wv)), (0.0, max(0.25, wv))]
    if flip:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=smooth)


def emit_face_quad(scene, fr, u0, u1, y0, y1, out_d, mat, uv_rect=None):
    if u1 - u0 < 0.03 or y1 - y0 < 0.03:
        return
    pts = [
        face_pt(fr, u0, y0, out_d),
        face_pt(fr, u1, y0, out_d),
        face_pt(fr, u1, y1, out_d),
        face_pt(fr, u0, y1, out_d),
    ]
    emit_world_quad_n(scene, pts, mat, n_world=(fr["nx"], 0.0, fr["nz"]), uv_rect=uv_rect)


def emit_oriented_box(scene, fr, u0, u1, d0, d1, y0, y1, mat_top, mat_side=None, mat_front=None, add_bottom=False):
    if d1 < d0:
        d0, d1 = d1, d0
    mat_side = mat_side or mat_top
    mat_front = mat_front or mat_side
    emit_world_quad_n(scene, [face_pt(fr, u0, y1, d0), face_pt(fr, u1, y1, d0),
                              face_pt(fr, u1, y1, d1), face_pt(fr, u0, y1, d1)], mat_top, (0.0, 1.0, 0.0))
    if add_bottom:
        emit_world_quad_n(scene, [face_pt(fr, u0, y0, d0), face_pt(fr, u1, y0, d0),
                                  face_pt(fr, u1, y0, d1), face_pt(fr, u0, y0, d1)], mat_front, (0.0, -1.0, 0.0))
    if d1 > d0 + 1e-4:
        emit_world_quad_n(scene, [face_pt(fr, u0, y0, d1), face_pt(fr, u1, y0, d1),
                                  face_pt(fr, u1, y1, d1), face_pt(fr, u0, y1, d1)], mat_front,
                          (fr["nx"], 0.0, fr["nz"]))
    emit_world_quad_n(scene, [face_pt(fr, u0, y0, d0), face_pt(fr, u0, y0, d1),
                              face_pt(fr, u0, y1, d1), face_pt(fr, u0, y1, d0)], mat_side,
                      (-fr["ux"], 0.0, -fr["uz"]))
    emit_world_quad_n(scene, [face_pt(fr, u1, y0, d0), face_pt(fr, u1, y0, d1),
                              face_pt(fr, u1, y1, d1), face_pt(fr, u1, y1, d0)], mat_side,
                      (fr["ux"], 0.0, fr["uz"]))


def emit_proj_rib(scene, fr, u0, u1, y0, y1, d1, mat):
    """Projecting facade ribbon: front face + thin top/bottom reveals."""
    emit_face_quad(scene, fr, u0, u1, y0, y1, d1, mat)
    emit_world_quad_n(scene, [face_pt(fr, u0, y1, 0.02), face_pt(fr, u1, y1, 0.02),
                              face_pt(fr, u1, y1, d1), face_pt(fr, u0, y1, d1)], mat, (0.0, 1.0, 0.0))
    emit_world_quad_n(scene, [face_pt(fr, u0, y0, 0.02), face_pt(fr, u1, y0, 0.02),
                              face_pt(fr, u1, y0, d1), face_pt(fr, u0, y0, d1)], mat, (0.0, -1.0, 0.0))


def add_quad_world_normal(scene, pts_w, normal_xz, mat, uvs=None):
    ls = [scene.to_local(*p) for p in pts_w]
    nx_l, ny_l = normal_xz[0], -normal_xz[1]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if uvs is None:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[3], ls[2], ls[1]]
        qu = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in q], mat, uvs=qu, smooth=False)


def add_sign_quad_oriented(scene, cx, cz, cy, width, height, depth_off, yaw_rad, mat,
                           u0=0.0, v0=0.0, u1=1.0, v1=1.0):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hw, hh = width * 0.5, height * 0.5
    rx, rz = s, -c

    def P(right, y):
        return cx + depth_off * c + right * rx, y, cz + depth_off * s + right * rz

    p_f = [P(-hw, cy - hh), P(hw, cy - hh), P(hw, cy + hh), P(-hw, cy + hh)]
    ls = [scene.to_local(*p) for p in p_f]
    nx_l, ny_l = c, -s
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[3][0] - ls[0][0], ls[3][1] - ls[0][1], ls[3][2] - ls[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if cnx * nx_l + cny * ny_l >= 0.0:
        q, qu = ls, uvs
    else:
        q = [ls[0], ls[3], ls[2], ls[1]]
        qu = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*pp) for pp in q], mat, uvs=qu, smooth=False)


def german_sign_key(scene, text, bg_rgb=(28, 34, 42), fg_rgb=(244, 242, 236)):
    """Return (and lazily create) a cached baseline-JPEG shop fascia sign material key."""
    return scene.mat_bank.make_shop_sign_tex(str(text), bg_rgb=tuple(bg_rgb), fg_rgb=tuple(fg_rgb))


def _shop_sign_style(text):
    tl = (text or "").lower()
    if "blumen" in tl:
        return (24, 92, 52), (250, 248, 238)
    if "kiosk" in tl or "bei ali" in tl or "sahra" in tl or "elif" in tl:
        return (168, 30, 32), (252, 246, 226)
    if "tipico" in tl:
        return (16, 74, 48), (246, 248, 244)
    if "barber" in tl or "gentle" in tl:
        return (24, 24, 28), (236, 198, 112)
    if "optic" in tl or "m\u00fchlhof" in tl:
        return (22, 58, 112), (244, 248, 252)
    if "reifen" in tl or "auto" in tl:
        return (26, 32, 42), (238, 240, 242)
    if "pfl\u00fcger" in tl:
        return (28, 34, 42), (244, 242, 236)
    if "bistro" in tl or "flip" in tl:
        return (128, 28, 34), (250, 242, 226)
    if "friseur" in tl or "hair" in tl:
        return (76, 26, 62), (248, 240, 244)
    if "k&t" in tl:
        return (32, 74, 96), (244, 248, 250)
    return (28, 34, 42), (244, 242, 236)


# ---------------------------------------------------------------------------
# Facade fragments
# ---------------------------------------------------------------------------

def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="casement",
                     with_mullion=True, lean=False):
    """3D German window; full 5-quad (10 tri) on street faces, lean 2-3 quad (4-6 tri) on side/rear."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    fw = 0.085
    # frame backplate (creates crisp 3D border around proud glass)
    emit_face_quad(scene, fr, u0 - fw, u1 + fw, y0 - fw, y1 + fw, 0.026, frame_mat)
    # glass pane
    npanes = max(1, int(round((u1 - u0) / 1.15))) if (u1 - u0) > 1.25 else 1
    rows = max(1, int(round((y1 - y0) / 1.15))) if (y1 - y0) > 1.25 else 1
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.044, "THA7WindowAtlasDE",
                   uv_rect=(0.05, 0.05, 0.05 + npanes * 0.45, 0.05 + rows * 0.45))
    if style == "raffstore":
        emit_face_quad(scene, fr, u0, u1, y1 - wh * 0.26, y1, 0.052, "PlasterCreamTrimDE")
    if lean:
        # lean 2-quad window (frame backplate + proud glass); keeps rear/side facades crisp & cheap
        return
    if with_mullion and style != "simple":
        emit_face_quad(scene, fr, uc - 0.032, uc + 0.032, y0, y1, 0.056, frame_mat)
    if style == "arch" and wh > 1.9:
        ym = y0 + wh * 0.66
        emit_face_quad(scene, fr, u0, u1, ym - 0.035, ym + 0.035, 0.056, frame_mat)
    sy = y0 - fw
    emit_world_quad_n(scene, [
        face_pt(fr, u0 - 0.08, sy, 0.026), face_pt(fr, u1 + 0.08, sy, 0.026),
        face_pt(fr, u1 + 0.08, sy, 0.17), face_pt(fr, u0 - 0.08, sy, 0.17),
    ], frame_mat, (0.0, 1.0, 0.0))
    # (sill front lip omitted: projecting sill top + frame backplate keep depth with 1 fewer quad)


def emit_ribbon_band(scene, fr, y0, y1, frame_mat="DarkMetalFrameDE", margin=0.45, mullion_step=3.2):
    """Continuous modern ribbon glazing: one tiled THA7 glass band + header/sill + mullions."""
    L = fr["L"]
    u0, u1 = margin, L - margin
    if u1 - u0 < 1.2 or y1 - y0 < 0.35:
        return
    npanes = max(2, int(round((u1 - u0) / 1.7)))
    rows = max(1, int(round((y1 - y0) / 1.15)))
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.035, "THA7WindowAtlasDE",
                   uv_rect=(0.0, 0.0, npanes * 0.5, rows * 0.5))
    emit_face_quad(scene, fr, u0, u1, y1, y1 + 0.13, 0.085, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0 - 0.13, y0, 0.095, frame_mat)
    nm = max(2, int(round((u1 - u0) / float(mullion_step))))
    nm = min(nm, 7)
    for k in range(nm + 1):
        um = u0 + (u1 - u0) * k / float(nm)
        emit_face_quad(scene, fr, max(u0, um - 0.055), min(u1, um + 0.055), y0, y1, 0.072, frame_mat)


def emit_curtain_bay(scene, fr, u0, u1, y0, y1, ncols, nrows, proud=0.28,
                     frame_mat="DarkMetalFrameDE", glass_mat="THA7WindowAtlasDE"):
    """Deep protruding glazed curtain-wall bay with 3D reveals, dark surround and pane grid."""
    if u1 - u0 < 1.2 or y1 - y0 < 1.5:
        return
    # dark surround frame plate proud of the wall
    emit_face_quad(scene, fr, u0, u1, y0 - 0.16, y1 + 0.22, proud, frame_mat)
    # reveals: top, bottom, left, right
    emit_world_quad_n(scene, [face_pt(fr, u0, y1 + 0.22, 0.02), face_pt(fr, u1, y1 + 0.22, 0.02),
                              face_pt(fr, u1, y1 + 0.22, proud), face_pt(fr, u0, y1 + 0.22, proud)],
                      frame_mat if frame_mat != "DarkMetalFrameDE" else "UniMullionAluDE", (0.0, 1.0, 0.0))
    emit_world_quad_n(scene, [face_pt(fr, u0, y0 - 0.16, 0.02), face_pt(fr, u1, y0 - 0.16, 0.02),
                              face_pt(fr, u1, y0 - 0.16, proud), face_pt(fr, u0, y0 - 0.16, proud)],
                      frame_mat, (0.0, -1.0, 0.0))
    emit_world_quad_n(scene, [face_pt(fr, u0, y0 - 0.16, 0.02), face_pt(fr, u0, y0 - 0.16, proud),
                              face_pt(fr, u0, y1 + 0.22, proud), face_pt(fr, u0, y1 + 0.22, 0.02)],
                      frame_mat, (-fr["ux"], 0.0, -fr["uz"]))
    emit_world_quad_n(scene, [face_pt(fr, u1, y0 - 0.16, 0.02), face_pt(fr, u1, y0 - 0.16, proud),
                              face_pt(fr, u1, y1 + 0.22, proud), face_pt(fr, u1, y1 + 0.22, 0.02)],
                      "UniMullionAluDE", (fr["ux"], 0.0, fr["uz"]))
    g = 0.10
    pw = (u1 - u0 - g * (ncols + 1)) / float(ncols)
    ph = (y1 - y0 - g * (nrows + 1)) / float(nrows)
    if pw <= 0.18 or ph <= 0.18:
        return
    d_g = proud + 0.022
    for c in range(ncols):
        ua = u0 + g + c * (pw + g)
        ub = ua + pw
        for r in range(nrows):
            ya = y0 + g + r * (ph + g)
            yb = ya + ph
            emit_face_quad(scene, fr, ua, ub, ya, yb, d_g, glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.45))
    # slim vertical mullion fins proud of glass every column edge
    for c in range(ncols + 1):
        uc = u0 + g * 0.5 + c * (pw + g)
        emit_face_quad(scene, fr, max(u0, uc - 0.035), min(u1, uc + 0.035), y0, y1, d_g + 0.025, frame_mat)


def emit_lean_shopfront(scene, fr, ground_h, sign_text, idx, has_awning=True, awning_mats=None):
    L = fr["L"]
    if L < 6.2:
        return False
    mx = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * 0.7
    mz = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * 0.7
    gmin = footprint_min_ground_y(scene.fsb, mx, mz, footprint_r=0.6)
    y0 = max(fr["y_base"] + 0.26, float(gmin) + 0.10)
    sh = min(2.62, max(2.0, float(ground_h) - 0.62))
    y1 = y0 + sh
    if y1 + 0.80 > fr["y_top"] - 0.20:
        return False
    u_m = min(1.0, L * 0.06)
    u0, u1 = u_m, L - u_m
    # Dark surround backplate + recessed shop glazing
    emit_face_quad(scene, fr, u0, u1, y0 - 0.12, y1 + 0.12, 0.040, "DarkMetalFrameDE")
    emit_face_quad(scene, fr, u0 + 0.14, u1 - 0.14, y0, y1 - 0.30, 0.060, "THA7WindowAtlasDE",
                   uv_rect=(0.02, 0.02, 0.48, 0.98))
    # Transom + mullions
    emit_face_quad(scene, fr, u0 + 0.14, u1 - 0.14, y1 - 0.32, y1, 0.070, "DarkMetalFrameDE")
    span = u1 - u0 - 0.28
    nm = max(2, min(3, int(round(span / 2.8))))
    for k in range(1, nm):
        um = u0 + 0.14 + span * k / nm
        emit_face_quad(scene, fr, um - 0.045, um + 0.045, y0, y1 - 0.30, 0.072, "DarkMetalFrameDE")
    # Fascia sign (textured, authentic Unicode)
    if sign_text:
        bg, fg = _shop_sign_style(sign_text)
        sign_key = german_sign_key(scene, sign_text, bg_rgb=bg, fg_rgb=fg)
        fy0 = y1 + 0.14
        fy1 = fy0 + 0.56
        emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, fy0 - 0.05, fy1 + 0.05, 0.066, "DarkMetalFrameDE")
        emit_face_quad(scene, fr, u0, u1, fy0, fy1, 0.082, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Fabric awning (sloped canopy + valance), 9-material palette; never projects over asphalt
    if has_awning:
        mats = awning_mats or [
            "AwningRedDE", "AwningGreenDE", "AwningBlueDE", "AwningOchreDE",
            "AwningBurgundyDE", "AwningTealDE", "AwningStripeRedDE", "AwningStripeGreenDE",
            "AwningStripeBlueDE",
        ]
        amat = mats[(idx * 5 + 2) % len(mats)]
        ay = y1 + 0.07
        drop, proj = 0.36, 0.92
        _aw_ok = True
        for _uu in (u0 + 0.12, 0.5 * (u0 + u1), u1 - 0.12):
            _wx, _wy, _wz = face_pt(fr, _uu, ay - drop, proj + 0.08)
            if _covers_asphalt(scene, _wx, _wz, pad=0.06):
                _aw_ok = False
                break
        if not _aw_ok:
            has_awning = False
    if has_awning:
        pts_top = [
            face_pt(fr, u0 + 0.12, ay, 0.075),
            face_pt(fr, u1 - 0.12, ay, 0.075),
            face_pt(fr, u1 - 0.12, ay - drop, proj),
            face_pt(fr, u0 + 0.12, ay - drop, proj),
        ]
        emit_world_quad_n(scene, pts_top, amat, (fr["nx"] * 0.35, 0.94, fr["nz"] * 0.35))
        pts_val = [
            face_pt(fr, u0 + 0.12, ay - drop, proj),
            face_pt(fr, u1 - 0.12, ay - drop, proj),
            face_pt(fr, u1 - 0.12, ay - drop - 0.22, proj),
            face_pt(fr, u0 + 0.12, ay - drop - 0.22, proj),
        ]
        emit_world_quad_n(scene, pts_val, amat, (fr["nx"], 0.0, fr["nz"]))
    return True


def emit_lean_entry_door(scene, fr, uc, idx):
    if uc < 1.4 or uc > fr["L"] - 1.4:
        return
    w, h = 1.12, 2.18
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    mx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.6
    mz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.6
    gmin = float(footprint_min_ground_y(scene.fsb, mx, mz, footprint_r=0.55))
    y0 = max(fr["y_base"] + 0.10, gmin + 0.08)
    y1 = y0 + h
    if y1 > fr["y_top"] - 0.5:
        return
    emit_face_quad(scene, fr, u0 - 0.17, u1 + 0.17, y0 - 0.08, y1 + 0.16, 0.042, "granite_de")
    emit_face_quad(scene, fr, u0, u1 - 0.28, y0, y1, 0.060, "plinth_dark_de")
    emit_face_quad(scene, fr, u1 - 0.24, u1, y0, y1, 0.058, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    emit_face_quad(scene, fr, u1 - 0.27, u1 - 0.23, y0, y1, 0.070, "DarkMetalFrameDE")
    cy = y1 + 0.22
    emit_oriented_box(scene, fr, u0 - 0.30, u1 + 0.30, 0.02, 0.92, cy, cy + 0.11, "roof_metal_de",
                      mat_side="DarkMetalFrameDE", mat_front="DarkMetalFrameDE", add_bottom=True)
    emit_oriented_box(scene, fr, u0 - 0.22, u1 + 0.22, 0.02, 0.62, gmin - 0.55, gmin + 0.11, "granite_de",
                      mat_side="granite_de", mat_front="granite_de", add_bottom=False)


def emit_modern_entrance(scene, fr, floor_h, idx, sign_mat=None, sign_text=None):
    """Projecting modern entrance: concrete canopy on alu columns, glazed doors, optional sign."""
    L = fr["L"]
    if L < 4.5:
        return False
    uc = L * 0.5
    hw = min(L * 0.30, 2.4)
    u0, u1 = uc - hw, uc + hw
    mx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 1.6
    mz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 1.6
    gy = float(footprint_min_ground_y(scene.fsb, mx, mz, footprint_r=1.2))
    y_door = max(fr["y_base"] + 0.12, gy + 0.10)
    door_h = min(2.55, floor_h - 0.45)
    if y_door + door_h + 0.5 > fr["y_top"] - 0.3:
        return False
    # recessed dark frame + glass doors
    emit_face_quad(scene, fr, u0, u1, y_door - 0.06, y_door + door_h + 0.08, 0.045, "DarkMetalFrameDE")
    emit_face_quad(scene, fr, u0 + 0.14, u1 - 0.14, y_door, y_door + door_h, 0.062, "THA7WindowAtlasDE",
                   uv_rect=(0.02, 0.02, 0.48, 0.98))
    emit_face_quad(scene, fr, uc - 0.04, uc + 0.04, y_door, y_door + door_h, 0.074, "DarkMetalFrameDE")
    # canopy slab (guarded so canopy/columns never project over live asphalt)
    depth = 2.15
    while depth > 0.95:
        _can_ok = True
        for _frac in (0.0, 0.5, 1.0):
            _uu = (u0 - 0.35) + ((u1 + 0.35) - (u0 - 0.35)) * _frac
            _wx, _wy, _wz = face_pt(fr, _uu, y_door, depth + 0.10)
            if _covers_asphalt(scene, _wx, _wz, pad=0.10):
                _can_ok = False
                break
        if _can_ok:
            break
        depth -= 0.30
    y_can = y_door + door_h + 0.34
    emit_world_quad_n(scene, [face_pt(fr, u0 - 0.35, y_can + 0.22, 0.02), face_pt(fr, u1 + 0.35, y_can + 0.22, 0.02),
                              face_pt(fr, u1 + 0.35, y_can + 0.22, depth), face_pt(fr, u0 - 0.35, y_can + 0.22, depth)],
                      "concrete_conc", (0.0, 1.0, 0.0))
    emit_world_quad_n(scene, [face_pt(fr, u0 - 0.35, y_can, 0.02), face_pt(fr, u1 + 0.35, y_can, 0.02),
                              face_pt(fr, u1 + 0.35, y_can, depth), face_pt(fr, u0 - 0.35, y_can, depth)],
                      "PlasterCreamTrimDE", (0.0, -1.0, 0.0))
    emit_world_quad_n(scene, [face_pt(fr, u0 - 0.35, y_can, depth), face_pt(fr, u1 + 0.35, y_can, depth),
                              face_pt(fr, u1 + 0.35, y_can + 0.22, depth), face_pt(fr, u0 - 0.35, y_can + 0.22, depth)],
                      "UniMullionAluDE", (fr["nx"], 0.0, fr["nz"]))
    # two grounded alu columns (only if the column foot is off asphalt)
    for frac in (0.08, 0.92):
        uc_c = u0 + (u1 - u0) * frac
        cxp, cyp, czp = face_pt(fr, uc_c, y_can, depth - 0.28)
        if _covers_asphalt(scene, cxp, czp, pad=0.10):
            continue
        gcol = float(footprint_min_ground_y(scene.fsb, cxp, czp, footprint_r=0.5))
        add_world_cyl(scene, cxp, czp, gcol - 0.65, y_can, 0.085, "UniMullionAluDE", segs=8)
    # optional sign on canopy fascia
    sm = sign_mat
    if sm is None and sign_text:
        sm = german_sign_key(scene, sign_text, bg_rgb=(26, 62, 96), fg_rgb=(248, 250, 252))
    if sm is not None:
        sw = (u1 - u0) * 0.78
        emit_face_quad(scene, fr, uc - sw * 0.5 - 0.05, uc + sw * 0.5 + 0.05,
                       y_can + 0.24, y_can + 0.76, depth + 0.04, "DarkMetalFrameDE")
        emit_face_quad(scene, fr, uc - sw * 0.5, uc + sw * 0.5,
                       y_can + 0.28, y_can + 0.72, depth + 0.055, sm, uv_rect=(0.0, 0.0, 1.0, 1.0))
    return True


# ---------------------------------------------------------------------------
# Historic Gruenderzeit relief, dormers, roof clutter
# ---------------------------------------------------------------------------

def add_hist_cornice_trim(scene, bh, main_edges, trim_mat, floor_h):
    y_top = bh.eave_y
    y_base = bh.plinth_top_y
    n_edges = len(bh.footprint)
    for ei in range(n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 3.6:
            continue
        # eave crown cornice (fascia band; soffit underside only on main street edges)
        emit_face_quad(scene, fr, -0.12, L + 0.12, y_top - 0.32, y_top + 0.06, 0.18, trim_mat)
        if ei in main_edges:
            emit_world_quad_n(scene, [
                face_pt(fr, -0.12, y_top - 0.32, 0.0), face_pt(fr, L + 0.12, y_top - 0.32, 0.0),
                face_pt(fr, L + 0.12, y_top - 0.32, 0.18), face_pt(fr, -0.12, y_top - 0.32, 0.18),
            ], trim_mat, (0.0, -1.0, 0.0))
        if ei in main_edges and L >= 5.5:
            # floor stringcourses
            for fl_i in (1, 2):
                ys = y_base + floor_h * fl_i
                if y_base + 0.9 < ys < y_top - 0.6:
                    emit_face_quad(scene, fr, 0.0, L, ys - 0.08, ys + 0.10, 0.075, trim_mat)
            # corner pilasters
            qw = 0.38
            emit_face_quad(scene, fr, 0.0, qw, y_base, y_top - 0.30, 0.045, trim_mat)
            emit_face_quad(scene, fr, L - qw, L, y_base, y_top - 0.30, 0.045, trim_mat)


def add_hist_dormer(scene, bh, fr, uc, roof_mat, wall_mat, roof_h):
    L = fr["L"]
    if L < 8.0 or roof_h < 1.5:
        return
    dw = min(1.38, max(1.02, L * 0.11))
    dh = min(1.18, max(0.86, roof_h * 0.46))
    u0, u1 = uc - dw * 0.5, uc + dw * 0.5
    y0 = bh.eave_y - 0.08
    y1 = y0 + dh
    d_front, d_back = -0.12, -1.35
    ridge_y = y1 + 0.36
    # Front cheek wall + gable peak quad (lean 6-quad dormer: front, 2 roof slopes, 2 cheeks, window)
    emit_face_quad(scene, fr, u0, u1, y0, y1, d_front, wall_mat)
    emit_world_quad_n(scene, [face_pt(fr, u0, y1, d_front), face_pt(fr, u1, y1, d_front),
                              face_pt(fr, uc, ridge_y, d_front), face_pt(fr, uc, ridge_y, d_front)],
                      wall_mat, (fr["nx"], 0.0, fr["nz"]))
    emit_world_quad_n(scene, [
        face_pt(fr, u0 - 0.10, y1, d_front + 0.06),
        face_pt(fr, uc, ridge_y, d_front - 0.40),
        face_pt(fr, uc, ridge_y, d_back - 0.10),
        face_pt(fr, u0 - 0.10, y1, d_back - 0.10),
    ], roof_mat, (-fr["ux"] * 0.5, 0.85, -fr["uz"] * 0.5))
    emit_world_quad_n(scene, [
        face_pt(fr, u1 + 0.10, y1, d_front + 0.06),
        face_pt(fr, uc, ridge_y, d_front - 0.40),
        face_pt(fr, uc, ridge_y, d_back - 0.10),
        face_pt(fr, u1 + 0.10, y1, d_back - 0.10),
    ], roof_mat, (fr["ux"] * 0.5, 0.85, fr["uz"] * 0.5))
    for us, sgn in ((u0, -1.0), (u1, 1.0)):
        emit_world_quad_n(scene, [
            face_pt(fr, us, y1, d_front), face_pt(fr, us, y1, d_back),
            face_pt(fr, us, ridge_y, d_back), face_pt(fr, uc, ridge_y, d_front),
        ], wall_mat, (fr["ux"] * sgn, 0.0, fr["uz"] * sgn))
    # dormer window (frame backplate + proud glass)
    ww = dw * 0.58
    wh = dh * 0.62
    wy0 = y0 + (dh - wh) * 0.48
    emit_face_quad(scene, fr, uc - ww * 0.5 - 0.06, uc + ww * 0.5 + 0.06, wy0 - 0.06, wy0 + wh + 0.06,
                   d_front + 0.012, "WhiteFrameDE")
    emit_face_quad(scene, fr, uc - ww * 0.5, uc + ww * 0.5, wy0, wy0 + wh, d_front + 0.025,
                   "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))


def add_roof_clutter(scene, bld, seed=1, add_hvac=True, add_chimney=True):
    rng = random.Random(seed)
    fp = [(float(p[0]), float(p[1])) for p in bld.footprint]
    cx, cz = poly_centroid(fp)
    area = abs(poly_signed_area(fp))
    if bld.roof == "flat":
        if add_hvac and area >= 110.0:
            xs = [p[0] for p in fp]
            zs = [p[1] for p in fp]
            n = 2 if area >= 850.0 else 1
            for k in range(n):
                w = min(3.8, max(2.0, 2.4 + 0.004 * area * (0.6 if k == 0 else 0.4)))
                d = rng.uniform(1.8, 2.9)
                h = rng.uniform(0.85, 1.55) if k == 0 else rng.uniform(0.7, 1.15)
                for _try in range(10):
                    ox = rng.uniform(-0.30, 0.30) * (max(xs) - min(xs))
                    oz = rng.uniform(-0.30, 0.30) * (max(zs) - min(zs))
                    qx, qz = cx + ox, cz + oz
                    if all(_pt_in_poly(qx + sx * w * 0.52, qz + sz * d * 0.52, fp)
                           for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))):
                        add_world_box(scene, qx - w * 0.5, bld.eave_y - 0.05, qz - d * 0.5,
                                      qx + w * 0.5, bld.eave_y + 0.16 + h, qz + d * 0.5,
                                      "GalvSteelDE" if k else "concrete_conc", skip_bottom=True)
                        break
    elif add_chimney:
        edges = [(i, bld.faces[str(i)]["L"]) for i in range(len(fp)) if str(i) in bld.faces]
        if not edges:
            return
        mi = max(edges, key=lambda t: t[1])[0]
        fr = bld.faces[str(mi)]
        ridge_y = bld.eave_y + bld.roof_h
        inward = max(1.2, min(3.6, 0.5 * area / max(fr["L"], 1.0)))
        nch = 1 if area < 420.0 else 2
        for k in range(nch):
            s = fr["L"] * (0.5 if nch == 1 else (0.30 + 0.40 * k))
            px = fr["p0"][0] + fr["ux"] * s - fr["nx"] * inward
            pz = fr["p0"][1] + fr["uz"] * s - fr["nz"] * inward
            add_world_box(scene, px - 0.42, bld.eave_y - 0.55, pz - 0.42,
                          px + 0.42, ridge_y + 1.15, pz + 0.42,
                          "brick_red_de" if k == 0 else "plaster_grey_de", skip_bottom=True)


# ---------------------------------------------------------------------------
# LoD2/OSM building
# ---------------------------------------------------------------------------

def _pick_wall_roof(bld, idx, block_id):
    nm = (bld.get("name") or "").strip().lower()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    mat = (bld.get("building_material") or "").lower()
    wall_col = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    clay = CLAY_ROOFS[idx % len(CLAY_ROOFS)]

    if "innere medizin" in nm:
        return "brick_red_de", "flat", "concrete_conc"
    if "zentrale notaufnahme" in nm:
        return "PlasterWhiteDE", "flat", "roof_metal_de"
    if "radiologie" in nm:
        return "plaster_cream_de", "flat", "concrete_conc"
    if "onkologie" in nm:
        return "brick_sand_de", "flat", "roof_metal_de"
    if "pathologie" in nm:
        return "plaster_grey_de", "flat", "concrete_conc"
    if "apotheke" in nm:
        return "plaster_warm_de", "flat", "roof_metal_de"
    if "cardiangiographie" in nm or "haus k" in nm:
        return "plaster_cream_de", "flat", "concrete_conc"
    if "klinikkapelle" in nm:
        return "brick_red_de", "gable", "roof_slate_de"
    if "akademie f" in nm:
        return "PlasterIvoryDE", "flat", "concrete_conc"
    if "studihaus" in nm:
        return "brick_red_de", "flat", "roof_metal_de"
    if "science park" in nm:
        return "concrete_conc", "flat", "concrete_conc"
    if "asl 1" in nm:
        return "plaster_grey_de", "flat", "roof_metal_de"
    if "asl 2" in nm:
        return "brick_red_de", "gable", "roof_slate_de"
    if "asl 3" in nm:
        return "plaster_cream_de", "hip", "roof_clay_de"
    if "asl 4" in nm:
        return "brick_red_de", "gable", "roof_metal_de"
    if "asl 5" in nm:
        return "brick_sand_de", "hip", "roof_slate_de"
    if "asl 6" in nm:
        return "brick_red_de", "gable", "roof_clay_de"
    if "asl 7" in nm:
        return "brick_sand_de", "gable", "roof_slate_de"
    if "asl 8" in nm:
        return "brick_red_de", "gable", "roof_clay_de"
    if "zub" in nm:
        return "plaster_cream_de", "flat", "concrete_conc"
    if "auferstehungskirche" in nm:
        return "stone_wall_de", "gable", "roof_slate_de"
    if "philipp-scheidemann" in nm:
        return ("plaster_cream_de", "hip", "roof_clay_de") if area < 1200 else ("SandstoneBuffDE", "flat", "roof_slate_de")
    if "internat des bbw" in nm:
        return "plaster_warm_de", "gable", "roof_clay_de"
    if "k&t" in nm:
        return "PlasterIvoryDE", "flat", "concrete_conc"

    if btype == "school":
        return "brick_sand_de", "flat", "roof_metal_de"
    if btype == "hospital":
        return "plaster_grey_de", "flat", "concrete_conc"
    if btype == "university":
        return "plaster_cream_de", "flat", "concrete_conc"
    if btype in ("church", "chapel"):
        return "stone_wall_de", "gable", "roof_slate_de"
    if btype in ("industrial", "warehouse"):
        return ("brick_red_de" if idx % 2 == 0 else "plaster_grey_de"), ("gable" if "gable" in rshp else "flat"), "roof_metal_de"

    if "brick" in mat or "red" in wall_col:
        wall = ["brick_red_de", "BrickDarkDE", "brick_sand_de"][idx % 3]
    elif "stone" in mat or btype in ("public", "civic"):
        wall = "stone_wall_de"
    elif btype in ("office", "commercial", "retail", "supermarket"):
        wall = ["plaster_cream_de", "PlasterWhiteDE", "PlasterIvoryDE"][idx % 3]
    else:
        palette = [
            "PlasterIvoryDE", "plaster_cream_de", "PlasterOchreDE", "PlasterRoseDE",
            "PlasterSageDE", "plaster_warm_de", "BrickDarkDE", "brick_red_de",
            "PlasterWhiteDE", "brick_sand_de", "plaster_grey_de", "PlasterIvoryDE",
        ]
        wall = palette[(idx * 5 + 1) % len(palette)]

    if btype in ("commercial", "retail", "office", "supermarket", "parking", "school", "sports_hall", "hospital", "university") or h >= 19.0 or "flat" in rshp:
        roof = "flat"
        roof_mat = "concrete_conc" if btype in ("hospital", "university", "school", "parking") else ("roof_slate_de" if h > 12.0 else "roof_metal_de")
    elif "hip" in rshp and h < 18.0:
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else clay
    elif h < 8.0 and btype == "garage":
        roof, roof_mat = "flat", "concrete_conc"
    else:
        roof = "gable"
        roof_mat = clay if idx % 3 != 0 else "roof_slate_de"

    # Nord-Holland Gruenderzeit: steep clay/slate pitched roofs on 3-5 story perimeter blocks
    if (block_id in ("ks053_nord_holland_west", "ks053_nord_holland_east",
                     "ks053_mitte_moencheberg", "ks053_campus_south_asl")
            and roof == "flat" and 8.2 <= h <= 16.8 and 95.0 <= area <= 560.0
            and btype not in ("school", "hospital", "university", "garage")):
        roof = "hip" if (idx % 6 == 0 and area < 260.0) else "gable"
        roof_mat = "roof_slate_de" if idx % 3 == 0 else clay
    return wall, roof, roof_mat


NAMED_SIGNS = {
    "Studihaus": "ShopSign_ks053_studihaus",
    "Science Park Kassel": "ShopSign_ks053_sciencepark",
    "Innere Medizin": "ShopSign_ks053_innere",
    "Zentrale Notaufnahme": "ShopSign_ks053_notaufnahme",
    "Radiologie I": "ShopSign_ks053_radiologie",
    "Onkologie IV": "ShopSign_ks053_onkologie",
    "Apotheke/Zentrallager": "ShopSign_ks053_apotheke",
    "Pathologie": "ShopSign_ks053_pathologie",
    "Philipp-Scheidemann-Haus": "ShopSign_ks053_psh",
    "ASL 1 - Architektur Stadtplanung Lan": "ShopSign_ks053_asl1",
    "ASL 2 - Kolben-Seeger": "ShopSign_ks053_asl2",
    "ASL 4 - Produktionshalle": "ShopSign_ks053_asl4",
    "ZUB": "ShopSign_ks053_zub",
    "Akademie fuer Bildung & Betriebsrat": "ShopSign_ks053_akademie",
}


def build_lod2_building(scene, bld, idx, block_id, domain=None):
    poly_raw = [(float(p[0]), float(p[1])) for p in bld.get("polygon_world") or []]
    if len(poly_raw) < 3:
        return None
    if len(poly_raw) >= 2 and math.hypot(poly_raw[0][0] - poly_raw[-1][0], poly_raw[0][1] - poly_raw[-1][1]) <= 0.15:
        poly_raw = poly_raw[:-1]
    if domain is not None:
        cx0 = float(bld.get("cx", poly_centroid(poly_raw)[0]))
        cz0 = float(bld.get("cz", poly_centroid(poly_raw)[1]))
        if not (domain[0] <= cx0 <= domain[1] and domain[2] <= cz0 <= domain[3]):
            return None
    nm = (bld.get("name") or "").strip()
    nm_l = nm.lower()
    btype = (bld.get("building_type") or "").lower()
    h_total = max(3.0, float(bld.get("height_m") or 10.0))
    wall_mat, roof, roof_mat = _pick_wall_roof(bld, idx, block_id)

    # Footprint: pitched roofs need exactly 4 vertices -> fit oriented rectangle.
    # Modern flat buildings keep their faithful LoD2 polygon; tiny flat sheds use rect.
    raw_area = abs(poly_signed_area(poly_raw))
    fp = None
    if roof in ("gable", "hip"):
        for shr in (0.945, 0.915, 0.885):
            rect = min_rect_footprint(poly_raw, shrink=shr)
            if len(rect) == 4:
                fp = safe_footprint(scene, rect, min_area=16.0, pad=1.0)
                if fp is not None and len(fp) == 4:
                    break
                fp = None
        if fp is None:
            # fallback: keep raw polygon and flat roof (honest height)
            roof = "flat"
            roof_mat = "roof_slate_de" if h_total > 12.0 else "concrete_conc"
            fp = safe_footprint(scene, poly_raw[:12], min_area=16.0, pad=1.0)
    else:
        poly_use = poly_raw
        if raw_area < 130.0 and len(poly_raw) > 4:
            rect = min_rect_footprint(poly_raw, shrink=0.95)
            if len(rect) == 4:
                fp = safe_footprint(scene, rect, min_area=16.0, pad=1.0)
        if fp is None:
            poly_use = []
            for p in ensure_ccw(poly_raw):
                if not poly_use or math.hypot(p[0] - poly_use[-1][0], p[1] - poly_use[-1][1]) > 0.18:
                    poly_use.append(p)
            if len(poly_use) > 2 and math.hypot(poly_use[0][0] - poly_use[-1][0], poly_use[0][1] - poly_use[-1][1]) <= 0.18:
                poly_use.pop()
            if len(poly_use) > 14:
                step = len(poly_use) / 14.0
                poly_use = [poly_use[int(i * step)] for i in range(14)]
            fp = safe_footprint(scene, poly_use, min_area=16.0, pad=1.0)
    if fp is None:
        fp = clear_rect_footprint(scene, poly_raw, raw_area=raw_area)
        if fp is not None:
            roof = "flat"
            roof_mat = "roof_slate_de" if h_total > 12.0 else "concrete_conc"
    if fp is None:
        return None
    area = abs(poly_signed_area(fp))
    if area < 16.0:
        return None
    cx, cz = poly_centroid(fp)
    if area < 40.0 and _covers_asphalt(scene, cx, cz, pad=1.3):
        return None

    is_named_hero = bool(nm) and (nm in NAMED_SIGNS or nm_l in ("auferstehungskirche", "klinikkapelle", "internat des bbw nordhessen", "klinikum"))
    # floors / floor_h consistent with MapScene roof height
    if roof == "flat":
        roof_h = 0.55
        available = max(2.6, h_total - 0.65 - 0.55)
        floor_h = 3.2 if h_total > 15.0 else 3.0
        floors = max(1, min(12, int(round(available / floor_h))))
        floor_h = max(2.55, available / floors)
    else:
        lens = sorted(math.hypot(fp[(i + 1) % len(fp)][0] - fp[i][0], fp[(i + 1) % len(fp)][1] - fp[i][1])
                      for i in range(len(fp)))
        short_span = lens[0] if lens else 8.0
        roof_h = min(3.6, max(1.6, short_span * 0.30)) if roof == "gable" else min(3.4, max(1.5, short_span * 0.28))
        available = max(2.6, h_total - 0.65 - roof_h)
        floor_h = 3.0 if h_total > 8.5 else 2.85
        floors = max(1, min(8, int(round(available / floor_h))))
        floor_h = max(2.55, available / floors)

    bld_handle = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3), roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"{block_id}_b{idx:03d}",
    )
    bld_handle._ks_name = nm
    n_edges = len(fp)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    edge_lens = sorted(((i, bld_handle.faces[str(i)]["L"]) for i in range(n_edges)), key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    main_edges = {main_edge, second_edge}

    is_historic = (
        roof in ("gable", "hip")
        and btype not in ("church", "chapel", "garage", "industrial", "warehouse", "hospital", "university", "school", "public")
        and 7.0 <= h_total <= 19.0 and area >= 68.0
    )
    modern_flat = (
        roof == "flat" and area >= 42.0
        and (btype in ("hospital", "university", "school", "office", "commercial", "retail",
                       "supermarket", "public", "civic", "parking", "warehouse")
             or h_total >= 17.5
             or area >= 900.0
             or nm_l in ("studihaus", "science park kassel", "zub"))
    )
    has_shop = (
        floors >= 2 and edge_lens[0][1] >= 7.0 and h_total >= 7.5
        and not modern_flat
        and btype not in ("church", "chapel", "garage", "hospital", "university", "public", "school", "industrial")
        and not is_named_hero
    )
    explicit_shop = bool((bld.get("shop_name") or "").strip())
    if explicit_shop and floors >= 1 and edge_lens[0][1] >= 5.5 and btype not in ("church", "chapel", "hospital", "university", "public", "school"):
        has_shop = True
    shop_name = (bld.get("shop_name") or "").strip()
    if not shop_name and has_shop:
        shop_name = SHOP_FALLBACK_NAMES[(idx * 7 + 3) % len(SHOP_FALLBACK_NAMES)]
    shop_edges = set()

    if modern_flat:
        # Modern clinical/academic/commercial building: continuous ribbon glazing per floor
        f_frame = "DarkMetalFrameDE" if (btype in ("hospital", "university", "school", "office", "parking") or idx % 2 == 0) else "WhiteFrameDE"
        for ei in range(n_edges):
            fr = bld_handle.faces[str(ei)]
            L = fr["L"]
            if L < 4.2:
                continue
            has_ent = False
            nm_sign = NAMED_SIGNS.get(nm) if nm else None
            if ei == main_edge and not (nm_l in ("studihaus", "science park kassel")):
                has_ent = emit_modern_entrance(scene, fr, floor_h, idx, sign_mat=nm_sign)
            start_fl = 1 if (has_ent and floors >= 2) else 0
            for fl in range(start_fl, floors):
                fl_y0 = bld_handle.plinth_top_y + fl * floor_h
                band_h = min(1.48, max(0.95, floor_h - 1.15))
                y0 = fl_y0 + (floor_h - band_h) * 0.52
                if y0 + band_h > bld_handle.eave_y - 0.26:
                    y0 = max(fl_y0 + 0.32, bld_handle.eave_y - 0.26 - band_h)
                if y0 + band_h <= y0 + 0.3:
                    continue
                emit_ribbon_band(scene, fr, y0, y0 + band_h, frame_mat=f_frame,
                                 margin=0.45, mullion_step=5.2 if h_total > 15 else 4.0)
        # Ground-floor commercial glazing for retail/commercial flat buildings
        if explicit_shop or btype in ("commercial", "retail", "supermarket"):
            fr_m = bld_handle.faces[str(main_edge)]
            if emit_lean_shopfront(scene, fr_m, floor_h, shop_name or SHOP_FALLBACK_NAMES[idx % len(SHOP_FALLBACK_NAMES)],
                                   idx, has_awning=(idx % 3 != 1)):
                shop_edges.add(main_edge)
    else:
        # Individual 3D German windows on all faces (zero blank walls)
        style = "casement"
        if btype in ("church", "chapel") or nm_l in ("auferstehungskirche", "klinikkapelle", "asl 3"):
            style = "arch"
        elif idx % 5 == 0:
            style = "raffstore"
        # shopfronts: main edge + corner secondary edge for commercial buildings
        if has_shop:
            fr_m = bld_handle.faces[str(main_edge)]
            if emit_lean_shopfront(scene, fr_m, floor_h, shop_name, idx, has_awning=(idx % 4 != 1)):
                shop_edges.add(main_edge)
            else:
                has_shop = False
        if floors >= 2 and edge_lens[1][1] >= 8.2 and h_total >= 8.0 and btype not in (
                "church", "chapel", "garage", "hospital", "university", "public", "school") and not is_named_hero:
            if explicit_shop or (idx % 3 == 0):
                fr_s = bld_handle.faces[str(second_edge)]
                s_name = shop_name if explicit_shop else SHOP_FALLBACK_NAMES[(idx * 11 + 5) % len(SHOP_FALLBACK_NAMES)]
                if emit_lean_shopfront(scene, fr_s, floor_h, s_name, idx + 5, has_awning=(idx % 2 == 0)):
                    shop_edges.add(second_edge)

        for ei in range(n_edges):
            fr = bld_handle.faces[str(ei)]
            L = fr["L"]
            if L < 3.3:
                continue
            is_main = (ei == main_edge) or (ei == second_edge and L >= 8.0)
            is_shop_edge = ei in shop_edges
            u_off = min(1.0, L * 0.12) if L >= 4.5 else 0.35
            usable = max(0.8, L - 2.0 * u_off)
            if area < 35.0:
                bay_w = 5.6
            elif style == "arch":
                bay_w = 4.8
            elif is_historic:
                bay_w = 5.05 if is_main else 6.5
            elif area > 650.0:
                bay_w = 5.15 if is_main else 7.0
            else:
                bay_w = 5.2 if is_main else 6.4
            nb_cap = 11 if (is_main and area > 450.0) else (7 if is_main else 5)
            nb = max(1, min(nb_cap, int(round(usable / bay_w))))
            start_fl = 1 if is_shop_edge else 0
            if floors <= start_fl:
                continue
            ww = min(1.55 if is_main else 1.34, (usable / nb) * 0.52)
            wh = min(1.62, floor_h - 1.02)
            if style == "arch":
                wh = min(2.05, floor_h - 0.82)
            elif is_historic:
                wh = min(1.78, floor_h - 0.94)
            wy_base = 0.84 if is_historic else 0.88
            if style == "arch":
                wy_base = 0.78
            wstyle = "raffstore" if (style == "raffstore" and is_main) else "casement"
            if style == "arch":
                wstyle = "arch"
            if area < 30.0:
                nb = max(1, min(2, nb))
            lean = (not is_main) or (area > 950.0) or (area < 185.0)
            with_mullion = is_main and L >= 6.0 and not lean
            for fl in range(start_fl, floors):
                fl_y0 = bld_handle.plinth_top_y + fl * floor_h
                wy0 = fl_y0 + wy_base
                if wy0 + wh > bld_handle.eave_y - 0.22:
                    wy0 = max(fl_y0 + 0.35, bld_handle.eave_y - 0.22 - wh)
                for b in range(nb):
                    uc = u_off + usable * (b + 0.5) / nb
                    emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                     style=wstyle, with_mullion=with_mullion, lean=lean)

        # Historic Gruenderzeit trim & dormers
        if is_historic:
            if wall_mat in ("brick_red_de", "BrickDarkDE", "brick_sand_de", "stone_wall_de"):
                trim_mat = "SandstoneTrimDE" if wall_mat != "stone_wall_de" else "ConcreteLightDE"
            else:
                trim_mat = "PlasterCreamTrimDE" if idx % 2 == 0 else "SandstoneTrimDE"
            add_hist_cornice_trim(scene, bld_handle, main_edges, trim_mat, floor_h)
            if roof == "gable" and edge_lens[0][1] >= 8.0 and bld_handle.roof_h >= 1.5:
                fr_main = bld_handle.faces[str(main_edge)]
                L_m = fr_main["L"]
                n_dorm = 2 if L_m >= 18.0 else (1 if L_m >= 9.0 else 0)
                for k in range(n_dorm):
                    uc = L_m * (0.33 + 0.34 * k) if n_dorm == 2 else L_m * 0.5
                    add_hist_dormer(scene, bld_handle, fr_main, uc, roof_mat, wall_mat, bld_handle.roof_h)
        elif roof == "hip" and edge_lens[0][1] >= 9.0 and btype not in ("church", "chapel", "garage"):
            add_hist_cornice_trim(scene, bld_handle, main_edges, "PlasterCreamTrimDE", floor_h)

        # Lean entry door portal on secondary face
        if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 6.5 and not is_named_hero and btype not in (
                "church", "chapel", "garage", "hospital", "university", "public", "school") and idx % 2 == 0:
            fr_s = bld_handle.faces[str(second_edge)]
            emit_lean_entry_door(scene, fr_s, fr_s["L"] * 0.5, idx)

    # Slim balconies on selected modern residential slabs
    if (not modern_flat and floors >= 3 and floors <= 6 and area >= 140 and idx % 5 == 2
            and not is_historic and btype not in ("church", "school", "office", "hospital", "university", "chapel")):
        fr_m = bld_handle.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for fl in range(1, floors):
            wy_b = bld_handle.plinth_top_y + fl * floor_h
            for uc in (L_m * 0.30, L_m * 0.70):
                wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.62
                wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.62
                add_oriented_box(scene, wx_b, wy_b - 0.08, wz_b, 2.1, 0.12, 1.0, yaw_f, "concrete_conc", uv_s=0.5)
                wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.06
                wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.06
                emit_face_quad(scene, fr_m, uc - 1.0, uc + 1.0, wy_b - 0.02, wy_b + 0.86, 1.07, "GalvSteelDE")

    # Roof clutter
    if area >= 105.0 and btype not in ("church", "chapel", "garage") and not is_named_hero:
        add_roof_clutter(scene, bld_handle, seed=idx * 97 + 5,
                         add_hvac=(roof == "flat"), add_chimney=(roof != "flat"))
    return bld_handle
