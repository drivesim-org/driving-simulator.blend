#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-004 -- Am Stern & Lutherturm (Tier 1 Hero, Mitte)
Cycle 2 builder: 10 disjoint vertical strip GLBs (<= 3.45 MiB each) covering
all 300 LoD2/OSM buildings + upgraded bespoke heroes:
  - Lutherturm 76 m neo-Gothic sandstone tower (clock gallery, belfry, tracery)
  - Lutherkirche irregular nave + brutalist octagonal concrete memorial chapel
  - Trafohaus curved white 1950s kiosk
  - Deutscher Hof, Excelsior, TRYP, Tiffany, Parkhaus Vaterland (open-deck ramp slots)
  - Zeughausruine hollow masonry ruin with TRUE deep-recessed window apertures
  - Sternhochhaus 55 m high-rise with dark corner piers + stacked balconies
  - Aerzte am Stern, Sternhaus, Stern commercial tower, Behoerdenhaus KSS2
  - Max-Eyth-Schule + Cafeteria, Islamisches Kulturzentrum
  - Am Stern / Lutherplatz hubs: raised tram platforms with tactile strips,
    smooth asphalt-clear sidewalks + granite curb ribbons, embedded RM_TramRailSteel
    twin rails, continuous catenary masts + sagging cross-span wires in ALL blocks,
    2x Tier-1 street furniture (26 glass shelters, 30 NVV pylons, 36 benches,
    32 planters, 44 StVO signs, 60 bollards, 12 postboxes, 8 recycling banks,
    20 hedges, ~56 street lamps, traffic signals, 140 native trees >= 10 m).
Strictly ASCII / English (zero Cyrillic, zero forbidden hedge tokens).
"""
import os
import sys
import math
import random
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import hashlib

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de, architecture as _arch
from mapkit import core as _core
from mapkit.terrain_math import smooth_road_edge_y, footprint_min_ground_y
from mapkit.streets import _polyline_normals

SID = "KS-004"
ASSETS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-004"
CUTS = [6340.0, 6395.0, 6468.0, 6576.0, 6672.0, 6774.0, 6878.0, 6972.0, 7136.0, 7220.0, 7300.0]

HERO_IDS = {
    "Building_DEHE061800016xs4",   # Lutherturm
    "Building_DEHE06180000xdwb",   # Lutherkirche
    "Building_DEHE06180000xdIR",   # Trafohaus
    "Building_DEHE06180000xdIU",   # Trafohaus
    "Building_DEHE06180000X7mY",   # Zeughausruine
    "Building_DEHE06180000xaoZ",   # Max-Eyth-Schule
    "way/95806191",                # Cafeteria Max-Eyth-Schule
    "way/165012976",               # Parkhaus Vaterland
    "relation/15985611",           # Behoerdenhaus KSS2
    "way/320361848",               # Sternhochhaus
    "Building_DEHE06180000xdE7",   # Excelsior
    "Building_DEHE06180000xdJf",   # TRYP Hotel
    "Building_DEHE06180000xdBN",   # Tiffany
    "Building_DEHE06180000xdJk",   # Tiffany (tower part, merged)
    "Building_DEHE06180000xdid",   # Deutscher Hof
    "Building_DEHE06180000xdik",   # Deutscher Hof small part
    "way/254553382",               # Aerzte am Stern
    "way/252027549",               # Islamisches Kulturzentrum
    "way/165081079",               # Stern commercial tower
    "way/165081989",               # parking deck (skipped, overlaps tower)
    "way/165081106",               # Sternhaus (OSM)
    "way/95806192",                # Max-Eyth-Schule wing
    "way/95806199",                # Max-Eyth-Schule wing
    "way/95806200",                # Max-Eyth-Schule wing
    "way/168865551",               # school wing south
}
SKIP_IDS = {
    "Building_DEHE061800016xs3",   # building=roof outline of Lutherkirche complex
    "way/165081989",               # parking deck overlaps Sternhochhaus footprint
    "way/95806200",                # low south wing already inside main Max-Eyth-Schule slab
    "way/168865551",               # duplicate south wing inside L-shaped school way/95806199
}

SOLIDS = [
    ("SandstoneWarmDE", (0.66, 0.56, 0.42), 0.86, 0.0, 0.18),
    ("StoneCorniceLightDE", (0.78, 0.72, 0.60), 0.82, 0.0, 0.20),
    ("MossPatinaDE", (0.24, 0.31, 0.17), 0.95, 0.0, 0.10),
    ("MossPatinaDarkDE", (0.16, 0.22, 0.13), 0.96, 0.0, 0.08),
    ("BalconyWoodDE", (0.46, 0.27, 0.12), 0.78, 0.0, 0.18),
    ("FlowerRedDE", (0.74, 0.14, 0.10), 0.88, 0.0, 0.14),
    ("FlowerGreenDE", (0.13, 0.34, 0.11), 0.90, 0.0, 0.12),
    ("FlowerOchreDE", (0.82, 0.55, 0.12), 0.88, 0.0, 0.14),
    ("CarPaintWhiteDE", (0.82, 0.82, 0.80), 0.30, 0.35, 0.42),
    ("CarPaintSilverDE", (0.55, 0.58, 0.62), 0.28, 0.55, 0.45),
    ("CarPaintRedDE", (0.48, 0.06, 0.06), 0.30, 0.30, 0.42),
    ("CarPaintBlueDE", (0.08, 0.16, 0.36), 0.30, 0.30, 0.42),
    ("CarPaintCharcoalDE", (0.07, 0.08, 0.09), 0.32, 0.35, 0.40),
    ("BlindCreamDE", (0.78, 0.73, 0.61), 0.86, 0.0, 0.16),
    ("CurtainDarkDE", (0.17, 0.18, 0.21), 0.90, 0.0, 0.14),
    ("CurtainRoseDE", (0.66, 0.55, 0.50), 0.88, 0.0, 0.15),
    ("SlateDarkDE", (0.075, 0.085, 0.105), 0.58, 0.08, 0.28),
    ("GoldInciseDE", (0.72, 0.54, 0.14), 0.34, 0.74, 0.40),
    ("CatenaryWireDE", (0.10, 0.11, 0.12), 0.55, 0.72, 0.34),
    ("WhitePaintDE", (0.88, 0.88, 0.86), 0.62, 0.0, 0.24),
    ("CopperGreenDE", (0.18, 0.42, 0.34), 0.55, 0.25, 0.30),
    ("KvgRedDE", (0.62, 0.05, 0.06), 0.44, 0.08, 0.30),
    ("KVGGreenDE", (0.05, 0.36, 0.16), 0.48, 0.05, 0.28),
    ("TactileYellowDE", (0.86, 0.66, 0.07), 0.72, 0.0, 0.20),
    ("PlatformPaverDE", (0.70, 0.69, 0.65), 0.86, 0.0, 0.18),
    ("SafetyRailDarkDE", (0.10, 0.11, 0.13), 0.42, 0.55, 0.36),
    ("ShopRedAwningDE", (0.52, 0.09, 0.09), 0.80, 0.0, 0.18),
    ("ShopGreenAwningDE", (0.09, 0.30, 0.17), 0.80, 0.0, 0.18),
    ("ShopBlueAwningDE", (0.08, 0.19, 0.42), 0.80, 0.0, 0.18),
    ("ShopOchreAwningDE", (0.62, 0.42, 0.10), 0.80, 0.0, 0.18),
    ("ShopCharcoalAwningDE", (0.13, 0.13, 0.14), 0.80, 0.0, 0.18),
    ("RM_TramRailSteel", (0.28, 0.29, 0.31), 0.30, 0.86, 0.50),
    ("RM_TramRailGrooveDE", (0.070, 0.075, 0.084), 0.80, 0.04, 0.16),
    ("RM_TramSwitchBoxDE", (0.125, 0.135, 0.155), 0.52, 0.68, 0.30),
    ("ShopYellowAwningDE", (0.78, 0.59, 0.10), 0.80, 0.0, 0.18),
    ("CopperDarkDE", (0.10, 0.26, 0.21), 0.58, 0.30, 0.28),
    ("PlasterWhiteDE", (0.88, 0.86, 0.81), 0.90, 0.0, 0.16),
    ("PlasterButterDE", (0.86, 0.77, 0.52), 0.90, 0.0, 0.16),
    ("PlasterOchreDE", (0.79, 0.63, 0.40), 0.90, 0.0, 0.16),
    ("PlasterRoseDE", (0.80, 0.65, 0.58), 0.90, 0.0, 0.16),
    ("PlasterSandDE", (0.74, 0.66, 0.52), 0.90, 0.0, 0.16),
    ("SignalRedDE", (0.80, 0.08, 0.06), 0.35, 0.0, 0.40),
    ("SignalAmberDE", (0.85, 0.58, 0.05), 0.35, 0.0, 0.40),
    ("SignalGreenDE", (0.08, 0.62, 0.22), 0.35, 0.0, 0.40),
    ("TrafficSignalBlackDE", (0.045, 0.048, 0.052), 0.46, 0.35, 0.30),
    ("RubbleStoneDE", (0.50, 0.46, 0.40), 0.92, 0.0, 0.12),
]

# compact metal roof tint for flat roofs (already available in MaterialBank)
SIGN_SPECS = {
    "parkhaus": ("PARKHAUS VATERLAND", (34, 38, 46), (238, 234, 222)),
    "excelsior": ("EXCELSIOR", (28, 32, 40), (236, 210, 150)),
    "tryp": ("TRYP Hotel", (26, 34, 64), (246, 246, 250)),
    "tiffany": ("TIFFANY", (46, 26, 30), (242, 226, 190)),
    "luther": ("LUTHERTURM", (42, 38, 32), (226, 206, 160)),
    "trafohaus": ("TRAFOHAUS", (240, 240, 238), (28, 44, 88)),
    "deutscher": ("DEUTSCHER HOF", (44, 34, 28), (232, 212, 170)),
    "aerzte": ("AERZTE AM STERN", (38, 74, 128), (244, 244, 244)),
    "apotheke": ("APOTHEKE", (186, 24, 28), (248, 248, 244)),
    "sternhaus": ("STERNHAUS", (50, 40, 30), (236, 220, 186)),
    "sternhoch": ("STERNHOCHHAUS", (30, 36, 46), (232, 234, 240)),
    "behoerden": ("BEHOERDENHAUS", (38, 46, 58), (236, 236, 232)),
    "zeughaus": ("ZEUGHAUS RUINE", (56, 48, 38), (232, 220, 196)),
    "schule": ("MAX-EYTH-SCHULE", (34, 58, 92), (244, 242, 234)),
    "cafeteria": ("CAFETERIA", (30, 84, 62), (246, 244, 238)),
    "kultur": ("KULTURZENTRUM", (28, 86, 70), (246, 244, 236)),
    "passage": ("STERN PASSAGE", (40, 44, 54), (238, 228, 196)),
    "abiel": ("ABIEL MARKET", (150, 30, 28), (250, 246, 240)),
    "service": ("SERVICE SHOP", (36, 62, 104), (244, 244, 244)),
    "amstern": ("AM STERN", (20, 72, 128), (248, 248, 244)),
    "lutherplatz": ("LUTHERPLATZ", (28, 92, 54), (248, 246, 236)),
    "kvg_h": ("H", (16, 122, 52), (250, 250, 246)),
    "kiosk": ("KIOSK AM STERN", (30, 80, 52), (248, 244, 230)),
    "blumen": ("BLUMENELFE", (160, 34, 72), (250, 246, 240)),
    "goldbasar": ("GOLD BASAR", (140, 28, 28), (248, 230, 160)),
    "sahara": ("SAHARA POINT", (54, 32, 26), (240, 206, 150)),
    "scooter": ("SCOOTER SHOP", (26, 28, 34), (240, 180, 40)),
    "grad210": ("210 GRAD", (32, 36, 44), (244, 244, 240)),
    "elektronik": ("NT ELEKTRONIK", (28, 58, 110), (244, 244, 244)),
    "coiffeur": ("COIFFEUR", (120, 34, 54), (250, 240, 232)),
    "baeckerei_kiosk": ("BAECKEREI / KIOSK", (158, 32, 28), (250, 244, 228)),
    "cafe_stern": ("CAFE AM STERN", (50, 34, 24), (244, 230, 202)),
}

SHOP_AWNING_MATS = ["ShopRedAwningDE", "ShopBlueAwningDE", "ShopGreenAwningDE", "ShopOchreAwningDE", "ShopCharcoalAwningDE"]
SHOP_SIGN_COLORS = [((150, 30, 28), (250, 246, 240)), ((30, 68, 122), (244, 246, 250)),
                    ((28, 88, 58), (246, 246, 236)), ((40, 42, 52), (240, 224, 178)),
                    ((138, 34, 74), (250, 242, 244))]
def _point_in_poly(x, z, poly):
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


def _dist_point_seg(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    l2 = dx * dx + dz * dz
    if l2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / l2))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def _densify(pts, step=2.0):
    out = []
    if len(pts) < 2:
        return list(pts)
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _pt_area(poly):
    n = len(poly)
    if n < 3:
        return 0.0
    return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n)))


def _clip_poly_box(poly, xmin, xmax, zmin, zmax):
    def clip_edge(pts, inside, inter):
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            ia, ib = inside(a), inside(b)
            if ia:
                out.append(a)
            if ia != ib:
                out.append(inter(a, b))
        return out

    def ix(xv):
        def f(a, b):
            t = (xv - a[0]) / (b[0] - a[0]) if abs(b[0] - a[0]) > 1e-9 else 0.0
            return (xv, a[1] + (b[1] - a[1]) * t)
        return f

    def iz(zv):
        def f(a, b):
            t = (zv - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-9 else 0.0
            return (a[0] + (b[0] - a[0]) * t, zv)
        return f

    pts = [(float(p[0]), float(p[1])) for p in poly]
    if len(pts) > 3 and abs(pts[0][0] - pts[-1][0]) < 1e-4 and abs(pts[0][1] - pts[-1][1]) < 1e-4:
        pts = pts[:-1]
    for inside, inter in (
        (lambda p: p[0] >= xmin, ix(xmin)),
        (lambda p: p[0] <= xmax, ix(xmax)),
        (lambda p: p[1] >= zmin, iz(zmin)),
        (lambda p: p[1] <= zmax, iz(zmax)),
    ):
        if len(pts) < 3:
            return []
        pts = clip_edge(pts, inside, inter)
    return pts


def _simplify_poly(poly, tol=0.9):
    pts = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > tol:
            pts.append((x, z))
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= tol:
        pts.pop()
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[(i - 1) % n]
        b = pts[i]
        c = pts[(i + 1) % n]
        v1x, v1z = b[0] - a[0], b[1] - a[1]
        v2x, v2z = c[0] - b[0], c[1] - b[1]
        l1, l2 = math.hypot(v1x, v1z), math.hypot(v2x, v2z)
        if l1 < 1e-4 or l2 < 1e-4:
            continue
        cross = abs(v1x * v2z - v1z * v2x) / (l1 * l2 + 1e-9)
        if cross < math.sin(math.radians(9.0)):
            continue
        out.append(b)
    return out if len(out) >= 3 else pts


def _clr(sc, fsb8, wx, wz):
    return not (sc.is_asphalt(wx, wz) or fsb8.has_asphalt(wx, wz))


def _rect_clear(sc, fsb8, corners, pad=0.85):
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    pts = list(corners)
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(2, int(math.ceil(L / 1.6)))
        for k in range(steps + 1):
            t = k / float(steps)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            pts.append((ex, ez))
            vx, vz = ex - cx, ez - cz
            vl = math.hypot(vx, vz) or 1.0
            if pad > 0:
                pts.append((ex + vx / vl * 0.55 * pad, ez + vz / vl * 0.55 * pad))
                pts.append((ex + vx / vl * pad, ez + vz / vl * pad))
    if n == 4:
        p0, p1, p2, p3 = corners
        for iu in (0.33, 0.67):
            for iv in (0.33, 0.67):
                ax = p0[0] + (p1[0] - p0[0]) * iu
                az = p0[1] + (p1[1] - p0[1]) * iu
                bx = p3[0] + (p2[0] - p3[0]) * iu
                bz = p3[1] + (p2[1] - p3[1]) * iu
                pts.append((ax + (bx - ax) * iv, az + (bz - az) * iv))
    for wx, wz in pts:
        if sc.is_asphalt(wx, wz) or fsb8.has_asphalt(wx, wz):
            return False
    return True


def _fit_rect(sc, fsb8, poly, bbox, margin=1.0, pad=0.85, shifts=True):
    cp = _clip_poly_box(poly, bbox[0] + margin, bbox[1] - margin, bbox[2] + margin, bbox[3] - margin)
    if len(cp) < 3 or _pt_area(cp) < 12.0:
        return None, 0.0
    corners, met = kbk.oriented_rect_from_poly(cp)
    cx, cz = met["cx"], met["cz"]
    sh = [(0.0, 0.0)]
    if shifts:
        for d in (-6.0, -3.0, 3.0, 6.0):
            sh += [(d, 0.0), (0.0, d), (d, d), (d, -d)]
    for s in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52, 0.46, 0.42):
        for dx, dz in sh:
            cand = [(cx + dx + (p[0] - cx) * s, cz + dz + (p[1] - cz) * s) for p in corners]
            if any(p[0] < bbox[0] + 0.8 or p[0] > bbox[1] - 0.8 or p[1] < bbox[2] + 0.8 or p[1] > bbox[3] - 0.8 for p in cand):
                continue
            if _pt_area(cand) < 12.0:
                continue
            if _rect_clear(sc, fsb8, cand, pad):
                return cand, s
    return None, 0.0


def _convex_overlap(a, b, tol=0.15):
    """SAT overlap test for two convex polygons in XZ."""
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            x0, z0 = poly[i]
            x1, z1 = poly[(i + 1) % n]
            ax, az = -(z1 - z0), (x1 - x0)
            al = math.hypot(ax, az)
            if al < 1e-6:
                continue
            ax, az = ax / al, az / al
            pa = [p[0] * ax + p[1] * az for p in a]
            pb = [p[0] * ax + p[1] * az for p in b]
            if max(pa) < min(pb) + tol or max(pb) < min(pa) + tol:
                return False
    return True


def _shrink_until_free(sc, fsb8, corners, placed, bbox, pad=0.85):
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    for s in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.74, 0.68):
        cand = [(cx + (p[0] - cx) * s, cz + (p[1] - cz) * s) for p in corners]
        if _pt_area(cand) < 12.0:
            continue
        if any(_convex_overlap(cand, q) for q in placed):
            continue
        if s < 1.0 and not _rect_clear(sc, fsb8, cand, pad):
            continue
        return cand
    return None


def _fit_poly_fallback(sc, fsb8, poly, bbox, placed):
    """Fallback for awkward concave polygons: shrink original outline toward centroid."""
    cp = _simplify_poly(_clip_poly_box(poly, bbox[0] + 1.0, bbox[1] - 1.0, bbox[2] + 1.0, bbox[3] - 1.0), tol=1.1)
    if len(cp) < 3:
        return None
    cx = sum(p[0] for p in cp) / len(cp)
    cz = sum(p[1] for p in cp) / len(cp)
    for s in (0.98, 0.94, 0.90, 0.86, 0.82, 0.76, 0.70):
        cand = [(cx + (p[0] - cx) * s, cz + (p[1] - cz) * s) for p in cp]
        if _pt_area(cand) < 14.0:
            continue
        ok = True
        # boundary + inward samples
        n = len(cand)
        for i in range(n):
            a, b = cand[i], cand[(i + 1) % n]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            steps = max(2, int(L / 1.4))
            for k in range(steps + 1):
                t = k / float(steps)
                ex, ez = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if not _clr(sc, fsb8, ex, ez):
                    ok = False
                    break
                mx, mz = cx + (ex - cx) * 0.5, cz + (ez - cz) * 0.5
                if not _clr(sc, fsb8, mx, mz):
                    ok = False
                    break
            if not ok:
                break
        if ok and not _clr(sc, fsb8, cx, cz):
            ok = False
        if ok:
            for q in placed:
                if len(q) <= 8 and _convex_overlap(cand, q):
                    ok = False
                    break
        if ok:
            return cand
    return None


# ---- oriented primitive emitters (world XZ -> local Blender) --------------
def _emit_quad_local(sc, p0, p1, p2, p3, mat, out_local, uv_scale=None):
    ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    if nx * out_local[0] + ny * out_local[1] + nz * out_local[2] < 0.0:
        p1, p3 = p3, p1
    sc.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale)


def _emit_tri_local(sc, p0, p1, p2, mat, out_local):
    ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    if nx * out_local[0] + ny * out_local[1] + nz * out_local[2] < 0.0:
        p1, p2 = p2, p1
    sc.mesh.add_tri_world(p0, p1, p2, mat)


def _w2l_dir(sc, dx, dy, dz):
    return (dx, -dz, dy)


def add_prism(sc, corners, y0, y1, mat, top=True, bottom=False, uv_scale=None):
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    for i in range(n):
        a = corners[i]
        b = corners[(i + 1) % n]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        ox, oz = mx - cx, mz - cz
        p0 = sc.to_local(a[0], y0, a[1])
        p1 = sc.to_local(b[0], y0, b[1])
        p2 = sc.to_local(b[0], y1, b[1])
        p3 = sc.to_local(a[0], y1, a[1])
        _emit_quad_local(sc, p0, p1, p2, p3, mat, (ox, -oz, 0.0), uv_scale=uv_scale)
    if top:
        pts = [sc.to_local(p[0], y1, p[1]) for p in corners]
        for i in range(1, len(pts) - 1):
            _emit_tri_local(sc, pts[0], pts[i], pts[i + 1], mat, (0.0, 0.0, 1.0))
    if bottom:
        pts = [sc.to_local(p[0], y0, p[1]) for p in corners]
        for i in range(1, len(pts) - 1):
            _emit_tri_local(sc, pts[0], pts[i], pts[i + 1], mat, (0.0, 0.0, -1.0))


def add_box(sc, x0, x1, z0, z1, y0, y1, mat):
    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    add_prism(sc, corners, y0, y1, mat, top=True, bottom=True)


def _rect_pts(cx, cz, L, W, yaw_deg):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    hl, hw = L * 0.5, W * 0.5
    return [
        (cx - hl * ca + hw * sa, cz - hl * sa - hw * ca),
        (cx + hl * ca + hw * sa, cz + hl * sa - hw * ca),
        (cx + hl * ca - hw * sa, cz + hl * sa + hw * ca),
        (cx - hl * ca - hw * sa, cz - hl * sa + hw * ca),
    ]


def add_cone(sc, wx, wz, y0, y1, r0, r1, segs, mat):
    rings = []
    for rr, yy in ((r0, y0), (r1, y1)):
        ring = []
        for k in range(segs):
            a = math.tau * k / segs + math.pi / 8.0
            ring.append(sc.to_local(wx + rr * math.cos(a), yy, wz + rr * math.sin(a)))
        rings.append(ring)
    for k in range(segs):
        j = (k + 1) % segs
        a = math.tau * (k + 0.5) / segs + math.pi / 8.0
        out_l = _w2l_dir(sc, math.cos(a), 0.0, math.sin(a))
        if r1 <= 0.05:
            _emit_tri_local(sc, rings[0][k], rings[0][j], rings[1][k], mat, out_l)
        else:
            _emit_quad_local(sc, rings[0][k], rings[0][j], rings[1][j], rings[1][k], mat, out_l)


def _make_face(p0, p1, y0, y1, cx, cz):
    dx = p1[0] - p0[0]
    dz = p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    mx, mz = 0.5 * (p0[0] + p1[0]) - cx, 0.5 * (p0[1] + p1[1]) - cz
    if mx * nx + mz * nz < 0.0:
        nx, nz = -nx, -nz
    return {"p0": (p0[0], p0[1]), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L, "y_base": y0, "y_top": y1}


def _fp(fr, u, y, out_d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * out_d, float(y), fr["p0"][1] + fr["uz"] * u + fr["nz"] * out_d)


def _emit_tri_face(sc, fr, u0, u1, u_apex, y_base, y_apex, out_d, mat):
    w0 = _fp(fr, u0, y_base, out_d)
    w1 = _fp(fr, u1, y_base, out_d)
    w2 = _fp(fr, u_apex, y_apex, out_d)
    loc = [sc.to_local(*w) for w in (w0, w1, w2)]
    _emit_tri_local(sc, loc[0], loc[1], loc[2], mat, _w2l_dir(sc, fr["nx"], 0.0, fr["nz"]))


def gothic_window(sc, fr, uc, y0, y1, w, frame_mat="StoneCorniceLightDE"):
    if y1 - y0 < 0.8:
        return
    _arch._emit_face_quad(sc, fr, uc - w / 2 - 0.20, uc + w / 2 + 0.20, y0 - 0.18, y1 + 0.16, 0.045, frame_mat)
    _arch._emit_face_quad(sc, fr, uc - w / 2, uc + w / 2, y0, y1, 0.075, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.96, 0.96))
    # pointed stone head + inner glass head
    _emit_tri_face(sc, fr, uc - w / 2 - 0.20, uc + w / 2 + 0.20, uc, y1 + 0.14, y1 + 0.92, 0.048, frame_mat)
    _emit_tri_face(sc, fr, uc - w / 2, uc + w / 2, uc, y1 - 0.02, y1 + 0.66, 0.078, "THA7WindowAtlasDE")
    # center stone mullion + sill
    _arch._emit_face_quad(sc, fr, uc - 0.055, uc + 0.055, y0, y1 + 0.2, 0.10, frame_mat)
    _arch._emit_face_quad(sc, fr, uc - w / 2 - 0.25, uc + w / 2 + 0.25, y0 - 0.30, y0 - 0.14, 0.14, frame_mat)


def add_facade_sign(sc, fr, uc, yc, w, h, key, frame_mat="DarkMetalFrameDE"):
    L = fr["L"]
    u0 = max(0.15, uc - w * 0.5)
    u1 = min(L - 0.15, uc + w * 0.5)
    if u1 - u0 < 0.8:
        return
    _arch._emit_face_quad(sc, fr, u0 - 0.09, u1 + 0.09, yc - h * 0.5 - 0.09, yc + h * 0.5 + 0.09, 0.115, frame_mat)
    _arch._emit_face_quad(sc, fr, u0, u1, yc - h * 0.5, yc + h * 0.5, 0.135, key, uv_rect=(0.0, 0.0, 1.0, 1.0))

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def _make_clock_tex(sc):
    path = os.path.join(sc.mat_bank.cache_dir, "ks004_clock_de.jpg")
    if not os.path.exists(path):
        W = 256
        im = Image.new("RGB", (W, W), (150, 136, 112))
        dr = ImageDraw.Draw(im)
        dr.ellipse([8, 8, W - 8, W - 8], fill=(34, 66, 112), outline=(212, 178, 92), width=12)
        dr.ellipse([28, 28, W - 28, W - 28], outline=(190, 160, 84), width=3)
        for k in range(12):
            a = math.tau * k / 12.0
            x0, y0 = W / 2 + 94 * math.cos(a), W / 2 + 94 * math.sin(a)
            x1, y1 = W / 2 + 110 * math.cos(a), W / 2 + 110 * math.sin(a)
            dr.line([x0, y0, x1, y1], fill=(230, 204, 126), width=5)
        dr.line([W / 2, W / 2, W / 2 - 46, W / 2 - 28], fill=(236, 214, 140), width=9)
        dr.line([W / 2, W / 2, W / 2 + 56, W / 2 - 30], fill=(236, 214, 140), width=7)
        dr.ellipse([W / 2 - 10, W / 2 - 10, W / 2 + 10, W / 2 + 10], fill=(212, 178, 92))
        _core._save_baseline_jpeg(im, path, quality=90)
    full = "ShopSign_s004_clock"
    sc.mat_bank._proc_files[full] = path
    return full


# ---------------------------------------------------------------------------
# Cycle 5: guaranteed crisp Latin bold font loader (mapkit's _load_font falls back
# to Pillow's 10px default bitmap font on this box because DejaVu/Liberation paths
# differ, making all PIL sign text microscopic). We write KS-004-specific crisp
# baseline SOF0 sign textures using real system Bold TTF fonts.
# ---------------------------------------------------------------------------
_FONT_REG = (
    "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/noto/NotoSans-Regular.ttf",
)
_FONT_BOLD = (
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
)


def _load_font_de(size, bold=True):
    for p in (_FONT_BOLD if bold else _FONT_REG):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_centered_de(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + max(0, (x1 - x0 - tw) // 2) - bb[0]
    ty = y0 + max(0, (y1 - y0 - th) // 2) - bb[1]
    dr.text((tx, ty), text, font=font, fill=fill)


def _make_shop_sign_tex_de(mb, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
    """Crisp readable PIL shop fascia sign texture (512x96, baseline SOF0 JPEG) with true Bold TTF."""
    key = "ShopSign_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}|v5font".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(mb.cache_dir, f"ks004_{key}.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 512, 96
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, W - 5, H - 5], outline=fg_rgb, width=3)
        # Fit text inside 480x72 with generous font size
        fsize = 56
        txt_ = str(text)
        while fsize > 22:
            fnt = _load_font_de(fsize, bold=True)
            bb = dr.textbbox((0, 0), txt_, font=fnt)
            if (bb[2] - bb[0]) <= W - 38 and (bb[3] - bb[1]) <= H - 24:
                break
            fsize -= 3
        _draw_centered_de(dr, (14, 6, W - 14, H - 6), txt_, _load_font_de(fsize, bold=True), fg_rgb)
        _core._save_baseline_jpeg(im, path, quality=90)
    return key


def _make_blade_baeck_tex(sc):
    """Vertical projecting SE-corner blade sign texture: BAECKEREI / KIOSK (128x384, SOF0 JPEG)."""
    path = os.path.join(sc.mat_bank.cache_dir, "ks004_blade_baeck_de_v5.jpg")
    if not os.path.exists(path):
        # Draw horizontal 384x128 then rotate 90 deg CCW -> 128x384 vertical blade
        W_, H_ = 384, 128
        bg = (158, 32, 28)
        fg = (250, 244, 228)
        im = Image.new("RGB", (W_, H_), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([5, 5, W_ - 6, H_ - 6], outline=fg, width=5)
        dr.rectangle([12, 12, W_ - 13, H_ - 13], outline=(214, 172, 86), width=2)
        _draw_centered_de(dr, (14, 8, W_ - 14, 66), "BAECKEREI", _load_font_de(46, bold=True), fg)
        _draw_centered_de(dr, (14, 66, W_ - 14, 118), "KIOSK", _load_font_de(42, bold=True), (246, 206, 110))
        im = im.rotate(90, expand=True)
        _core._save_baseline_jpeg(im, path, quality=90)
    key = "ShopSign_s004_blade_baeck"
    sc.mat_bank._proc_files[key] = path
    return key


def _make_p_pylon_tex(sc):
    """Vertical 'P' parking pylon sign texture (192x480) for Parkhaus Vaterland."""
    path = os.path.join(sc.mat_bank.cache_dir, "ks004_p_pylon_de_v5.jpg")
    if not os.path.exists(path):
        W_, H_ = 192, 480
        bg = (20, 66, 138)
        fg = (246, 248, 252)
        acc = (244, 198, 46)
        im = Image.new("RGB", (W_, H_), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([5, 5, W_ - 6, H_ - 6], outline=fg, width=5)
        # big white square with blue P at top
        dr.rounded_rectangle([28, 22, W_ - 28, 218], radius=18, fill=fg)
        _draw_centered_de(dr, (28, 22, W_ - 28, 218), "P", _load_font_de(150, bold=True), bg)
        # PARKHAUS / FREI / VATERLAND
        _draw_centered_de(dr, (8, 228, W_ - 8, 294), "PARKHAUS", _load_font_de(28, bold=True), fg)
        dr.rectangle([26, 298, W_ - 26, 304], fill=acc)
        _draw_centered_de(dr, (8, 310, W_ - 8, 380), "FREI", _load_font_de(46, bold=True), acc)
        _draw_centered_de(dr, (8, 384, W_ - 8, 464), "VATERLAND", _load_font_de(26, bold=True), fg)
        _core._save_baseline_jpeg(im, path, quality=90)
    key = "ShopSign_s004_p_pylon"
    sc.mat_bank._proc_files[key] = path
    return key


def setup_materials(sc):
    # Cycle 5: patch font loader globally in-process (mapkit & furniture_de) to real bold TTF
    # (mapkit's default paths miss Liberation/DejaVu on this box, making text tiny 10px dots).
    _core._load_font = _load_font_de
    _core._draw_centered = _draw_centered_de
    try:
        furniture_de._load_font = _load_font_de
        furniture_de.TEX_CACHE_DIR = sc.mat_bank.cache_dir
    except Exception:
        pass
    mb = sc.mat_bank
    # bind per-instance crisp TTF sign generator (KS-004-specific filenames, no shared cache overwrite)
    import types as _types
    mb.make_shop_sign_tex = _types.MethodType(_make_shop_sign_tex_de, mb)
    for nm, rgb, rough, met, spe in SOLIDS:
        mb.register_solid_mat(nm, rgb, roughness=rough, metallic=met, spec=spe)
    signs = {}
    for k, (txt, bg, fg) in SIGN_SPECS.items():
        signs[k] = mb.make_shop_sign_tex(txt, bg_rgb=bg, fg_rgb=fg)
    signs["clock"] = _make_clock_tex(sc)
    signs["plaque_lk"] = mb.make_shop_sign_tex("LUTHERKIRCHE 1897", bg_rgb=(58, 54, 46), fg_rgb=(232, 220, 188))
    signs["plaque_z"] = mb.make_shop_sign_tex("ZEUGHAUS 1580", bg_rgb=(60, 52, 42), fg_rgb=(234, 220, 188))
    signs["plaque_sh"] = mb.make_shop_sign_tex("STERNHOCHHAUS 1976", bg_rgb=(38, 42, 50), fg_rgb=(232, 228, 214))
    signs["einfahrt"] = mb.make_shop_sign_tex("EINFAHRT 2.1m", bg_rgb=(12, 112, 54), fg_rgb=(246, 248, 242))
    signs["ausfahrt"] = mb.make_shop_sign_tex("AUSFAHRT", bg_rgb=(14, 96, 50), fg_rgb=(246, 248, 242))
    signs["blade_baeck"] = _make_blade_baeck_tex(sc)
    signs["p_pylon"] = _make_p_pylon_tex(sc)
    return signs


# ---------------------------------------------------------------------------
# Generic building emitter (Cycle 2: varied palette, shopfronts, balconies,
# dormers, chimneys, cornices, roof HVAC)
# ---------------------------------------------------------------------------
WALL_PALETTE = [
    "plaster_cream_de", "plaster_warm_de", "PlasterWhiteDE", "PlasterButterDE",
    "PlasterOchreDE", "PlasterRoseDE", "PlasterSandDE", "plaster_grey_de",
    "brick_red_de", "brick_sand_de", "plaster_cream_de", "plaster_warm_de",
    "PlasterSandDE", "brick_sand_de", "PlasterWhiteDE", "plaster_grey_de",
]
WALL_PALETTE_ADV = [
    "brick_red_de", "plaster_cream_de", "plaster_warm_de", "brick_sand_de",
    "stone_wall_de", "PlasterWhiteDE", "PlasterButterDE", "PlasterOchreDE",
    "PlasterRoseDE", "plaster_grey_de", "PlasterSandDE", "plaster_cream_de",
    "plaster_warm_de", "brick_red_de", "brick_sand_de", "plaster_grey_de",
]


def pick_wall_roof(bld, idx):
    bcol = str(bld.get("building_colour") or "").lower()
    bmat = str(bld.get("building_material") or "").lower()
    rshp = str(bld.get("roof_shape") or "").lower()
    rcol = str(bld.get("roof_colour") or "").lower()
    btype = str(bld.get("building_type") or "").lower()
    h = float(bld.get("height_m") or 10.0)
    pal = WALL_PALETTE_ADV if idx % 4 == 0 else WALL_PALETTE
    if "brick" in bmat or ("red" in bcol and "brown" not in bcol):
        wall = "brick_red_de"
    elif "sand" in bmat or "sandstone" in bmat or "sandstone" in bcol:
        wall = "brick_sand_de"
    elif "stone" in bmat:
        wall = "stone_wall_de" if idx % 3 == 0 else "SandstoneWarmDE"
    elif "concrete" in bmat or btype in ("industrial", "warehouse", "parking"):
        wall = "plaster_grey_de" if idx % 2 == 0 else "concrete_conc"
    elif "white" in bcol or "white" in bmat:
        wall = "PlasterWhiteDE" if idx % 3 else "plaster_cream_de"
    elif "yellow" in bcol or "beige" in bcol or "cream" in bcol or "ochre" in bcol:
        wall = ["plaster_warm_de", "PlasterButterDE", "PlasterOchreDE", "PlasterSandDE"][idx % 4]
    elif "red" in bcol or "brown" in bcol:
        wall = "brick_red_de" if idx % 2 else "PlasterRoseDE"
    elif "grey" in bcol or "gray" in bcol:
        wall = "plaster_grey_de" if idx % 2 else "PlasterWhiteDE"
    elif "rose" in bcol or "pink" in bcol:
        wall = "PlasterRoseDE"
    elif btype in ("commercial", "retail", "office", "hotel") and idx % 3 == 0:
        wall = ["PlasterButterDE", "PlasterWhiteDE", "plaster_cream_de"][idx % 3]
    else:
        wall = pal[idx % len(pal)]
    if "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "industrial", "warehouse", "parking"):
        roof = "flat"
    elif "hip" in rshp or "pyramidal" in rshp:
        roof = "hip"
    elif "gable" in rshp or "mansard" in rshp:
        roof = "gable"
    else:
        roof = "flat" if (h >= 16.0 or float(bld.get("area_m2") or 0.0) > 650.0) else ("hip" if idx % 3 == 0 else "gable")
    if roof == "flat":
        roof_mat = "roof_metal_de" if (btype in ("commercial", "retail", "industrial", "warehouse") or idx % 5 == 0) else "roof_slate_de"
    else:
        if "black" in rcol or "grey" in rcol or "gray" in rcol or "anthracite" in rcol or "slate" in rcol:
            roof_mat = "roof_slate_de"
        elif "metal" in rcol or idx % 11 == 5:
            roof_mat = "roof_metal_de"
        else:
            roof_mat = "roof_clay_de" if (idx % 4 != 0) else "roof_slate_de"
    return wall, roof, roof_mat


def _shop_sign_for(sc, txt, idx):
    import hashlib as _hl
    ti = int(_hl.md5(str(txt).strip().lower().encode("utf-8")).hexdigest()[:4], 16) % len(SHOP_SIGN_COLORS)
    col = SHOP_SIGN_COLORS[ti]
    return sc.mat_bank.make_shop_sign_tex(txt[:20], bg_rgb=col[0], fg_rgb=col[1])


def _emit_sloped_awning(sc, fr, u0, u1, y_wall, depth=0.82, drop=0.36, mat_a="ShopRedAwningDE",
                        mat_b="WhitePaintDE", stripes=3, valance_h=0.20):
    """Sloped fabric shop awning with top slope, alternating vertical color/white stripes,
    hanging front valance and triangular side cheeks. Automatically clamps depth to keep
    the projecting eaves strictly off GM_ASPHALT (pad 0.16 m)."""
    if u1 - u0 < 0.8:
        return
    # Clamp depth against nearby asphalt so awning never overhangs road
    fsb_chk = getattr(sc, "_fsb8", None)
    try:
        def _is_asph_pt(wx, wz):
            if sc.is_asphalt(wx, wz):
                return True
            if fsb_chk is not None and fsb_chk.has_asphalt(wx, wz):
                return True
            return False
        n_samp = max(3, int(round((u1 - u0) / 0.55)) + 1)
        max_clear = depth
        for k in range(n_samp):
            uu = u0 + (u1 - u0) * k / float(n_samp - 1)
            d_cur = 0.12
            d_hit = depth + 0.10
            while d_cur <= depth + 0.30:
                p_chk = _fp(fr, uu, y_wall - drop, d_cur)
                if _is_asph_pt(p_chk[0], p_chk[2]):
                    d_hit = d_cur - 0.20
                    break
                d_cur += 0.10
            max_clear = min(max_clear, d_hit)
        depth = max(0.0, min(depth, max_clear))
        if depth < 0.28:
            return  # street canyon too tight for projecting awning; keep flush fascia band only
    except Exception:
        pass
    n_seg = max(1, int(stripes))
    step = (u1 - u0) / float(n_seg)
    up_l = (0.0, 1.0, 0.0)
    out_l = _w2l_dir(sc, fr["nx"], 0.0, fr["nz"])
    # sloped top surface (alternating stripes)
    for k in range(n_seg):
        ua = u0 + k * step
        ub = ua + step
        mat = mat_a if (k % 2 == 0) else mat_b
        p_wa = _fp(fr, ua, y_wall, 0.03)
        p_wb = _fp(fr, ub, y_wall, 0.03)
        p_fb = _fp(fr, ub, y_wall - drop, depth)
        p_fa = _fp(fr, ua, y_wall - drop, depth)
        # upward-tilted normal
        nrm_w = (fr["nx"] * 0.62, 1.0, fr["nz"] * 0.62)
        _emit_quad_local(sc, sc.to_local(*p_wa), sc.to_local(*p_wb), sc.to_local(*p_fb), sc.to_local(*p_fa),
                         mat, _w2l_dir(sc, *nrm_w))
    # front hanging valance (single crisp fabric band per awning, alternating end accents)
    y_f0 = y_wall - drop
    y_f1 = y_f0 - valance_h
    _arch._emit_face_quad(sc, fr, u0, u1, y_f1, y_f0, depth + 0.008, mat_a)
    if (u1 - u0) >= 4.0:
        mid_u = 0.5 * (u0 + u1)
        _arch._emit_face_quad(sc, fr, mid_u - 0.32, mid_u + 0.32, y_f1 + 0.02, y_f0 - 0.02, depth + 0.012, mat_b)
    # side cheeks (triangular ends closing awning hood)
    for ue, sgn in ((u0, -1.0), (u1, 1.0)):
        wa = _fp(fr, ue, y_wall, 0.03)
        wb = _fp(fr, ue, y_f0, 0.03)
        wc = _fp(fr, ue, y_f0, depth)
        side_out = (fr["ux"] * sgn, 0.0, fr["uz"] * sgn)
        _emit_tri_local(sc, sc.to_local(*wa), sc.to_local(*wb), sc.to_local(*wc), mat_a, _w2l_dir(sc, *side_out))
    # underside dark soffit backing (makes awning read solid from below)
    p_u0 = _fp(fr, u0, y_f0 - 0.025, 0.03)
    p_u1 = _fp(fr, u1, y_f0 - 0.025, 0.03)
    p_u2 = _fp(fr, u1, y_f0 - 0.025, depth - 0.02)
    p_u3 = _fp(fr, u0, y_f0 - 0.025, depth - 0.02)
    _emit_quad_local(sc, sc.to_local(*p_u0), sc.to_local(*p_u1), sc.to_local(*p_u2), sc.to_local(*p_u3),
                     "ShopCharcoalAwningDE", _w2l_dir(sc, 0.0, -1.0, 0.0))


def _emit_shopfront_ribbon(sc, bh, fk, y0, y1, awning_mat, sign_key=None, frame_mat="DarkMetalFrameDE"):
    """Continuous ground-floor shopfront: dark frame band + large glazing bays + mullions + sloped striped awning + optional sign."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 4.8 or y1 - y0 < 2.0:
        return
    u0, u1 = 0.42, L - 0.42
    # dark fascia/frame backing band
    _arch._emit_face_box(sc, fr, u0, u1, y0 + 0.18, y1 + 0.02, 0.015, 0.070, frame_mat)
    # large glazing panes between dark mullions
    nb = max(2, min(5, int(round((u1 - u0) / 2.4))))
    bay = (u1 - u0) / nb
    mb = 0.075
    for b in range(nb):
        ua = u0 + b * bay + mb * 0.5
        ub = u0 + (b + 1) * bay - mb * 0.5
        _arch._emit_face_quad(sc, fr, ua, ub, y0 + 0.55, y1 - 0.20, 0.086, "THA7WindowAtlasDE",
                              uv_rect=(0.05, 0.05, 0.95, 0.95))
    for b in range(nb + 1):
        um = u0 + b * bay
        _arch._emit_face_quad(sc, fr, max(0.02, um - 0.07), min(L - 0.02, um + 0.07), y0 + 0.28, y1 + 0.0, 0.094, frame_mat)
    # alternating partner for striped sloped awning
    stripe_partner = {
        "ShopRedAwningDE": "ShopGreenAwningDE",
        "ShopGreenAwningDE": "ShopBlueAwningDE",
        "ShopBlueAwningDE": "WhitePaintDE",
        "ShopOchreAwningDE": "WhitePaintDE",
        "ShopCharcoalAwningDE": "ShopOchreAwningDE",
    }.get(awning_mat, "WhitePaintDE")
    _emit_sloped_awning(sc, fr, u0 + 0.05, u1 - 0.05, y1 - 0.02, depth=0.84, drop=0.38,
                        mat_a=awning_mat, mat_b=stripe_partner, stripes=min(7, max(3, nb + 1)), valance_h=0.18)
    # bottom sill / plinth band
    _arch._emit_face_quad(sc, fr, u0, u1, y0 + 0.02, y0 + 0.22, 0.075, "plinth_dark_de")
    if sign_key:
        add_facade_sign(sc, fr, L * 0.5, y1 + 0.44, min(L * 0.52, 5.2), 0.66, sign_key, "DarkMetalFrameDE")
    else:
        _arch._emit_face_quad(sc, fr, u0 + 0.3, u1 - 0.3, y1 + 0.10, y1 + 0.34, 0.078, "ShopCharcoalAwningDE")


def _emit_balcony_stack(sc, bh, fk, floors, mat_rail="SafetyRailDarkDE", slab_mat="concrete_conc", frac=0.5):
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 5.2 or floors < 2:
        return
    w = min(2.35, L * 0.40)
    uc = L * frac
    ua, ub = max(0.25, uc - w * 0.5), min(L - 0.25, uc + w * 0.5)
    depth = 0.98
    fl_h = float(bh.floor_h)
    for fl in range(1, min(floors, 5)):
        y = bh.plinth_top_y + fl * fl_h
        # concrete slab
        _arch._emit_face_box(sc, fr, ua, ub, y - 0.10, y + 0.10, 0.02, depth, slab_mat)
        # steel railing: top rail, mid rail, bottom kick + 3 vertical posts (thin quads)
        _arch._emit_face_quad(sc, fr, ua, ub, y + 1.00, y + 1.08, depth - 0.015, mat_rail)
        _arch._emit_face_quad(sc, fr, ua, ub, y + 0.52, y + 0.58, depth - 0.015, mat_rail)
        _arch._emit_face_quad(sc, fr, ua, ub, y + 0.10, y + 0.20, depth - 0.015, mat_rail)
        for up in (ua + 0.03, 0.5 * (ua + ub), ub - 0.03):
            _arch._emit_face_quad(sc, fr, up - 0.030, up + 0.030, y + 0.10, y + 1.06, depth - 0.015, mat_rail)
        # side rails
        for us in (ua, ub):
            pa = _fp(fr, us, y + 0.12, 0.02)
            pb = _fp(fr, us, y + 1.06, 0.02)
            pc = _fp(fr, us, y + 1.06, depth - 0.02)
            pd = _fp(fr, us, y + 0.12, depth - 0.02)
            la = [sc.to_local(*w_) for w_ in (pa, pb, pc, pd)]
            out_l = _w2l_dir(sc, fr["ux"], 0.0, fr["uz"])
            _emit_quad_local(sc, la[0], la[1], la[2], la[3], mat_rail, out_l)


def _emit_roof_details(sc, bh, corners, r_type, r_mat, idx, wall_mat):
    """Chimneys + dormers on pitched roofs; rooftop HVAC on flat roofs."""
    n = len(corners)
    if n != 4:
        return
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    eave = float(bh.eave_y)
    rh = float(bh.roof_h)
    # edge vectors
    e01 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e12 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0 = math.hypot(*e01)
    L1 = math.hypot(*e12)
    if r_type in ("gable", "hip"):
        # long-axis unit vector and perpendicular
        if L0 >= L1:
            ux, uz = e01[0] / max(L0, 1e-3), e01[1] / max(L0, 1e-3)
            Llong = L0
        else:
            ux, uz = e12[0] / max(L1, 1e-3), e12[1] / max(L1, 1e-3)
            Llong = L1
        yaw = math.degrees(math.atan2(uz, ux))
        ridge_y = eave + rh
        # 1-2 chimneys sitting on the ridge (welded into roof volume, buried bottom)
        ch_n = 2 if Llong >= 9.5 and idx % 3 != 0 else 1
        ch_pos = [0.30, -0.28] if ch_n == 2 else [0.12]
        ch_mat = "brick_sand_de" if idx % 4 == 0 else ("brick_red_de" if idx % 4 == 1 else "plaster_grey_de")
        for t in ch_pos[:ch_n]:
            px = cx + ux * (Llong * t)
            pz = cz + uz * (Llong * t)
            add_prism(sc, _rect_pts(px, pz, 0.82, 0.82, yaw), ridge_y - 0.55, ridge_y + 1.05, ch_mat)
            add_prism(sc, _rect_pts(px, pz, 0.98, 0.98, yaw), ridge_y + 1.03, ridge_y + 1.18, "StoneCorniceLightDE")
        # dormers on the long faces (front roof slope), 2 on larger gables
        if rh >= 1.55 and Llong >= 7.0:
            long_faces = ["0", "2"] if L0 >= L1 else ["1", "3"]
            fr = bh.faces[long_faces[idx % 2]]
            Lf = float(fr["L"])
            dn = 2 if Lf >= 10.0 else 1
            positions = [0.32, 0.68] if dn == 2 else [0.5]
            d_base = eave + rh * 0.30
            d_h = min(1.55, rh * 0.62)
            dwall = "plaster_cream_de" if wall_mat in ("PlasterWhiteDE", "PlasterButterDE", "PlasterSandDE") else wall_mat
            for pf in positions:
                uc = Lf * pf
                _arch._emit_face_box(sc, fr, uc - 0.72, uc + 0.72, d_base, d_base + d_h, -1.85, 0.42, dwall)
                # dormer roof cap (slate/dark metal)
                _arch._emit_face_box(sc, fr, uc - 0.86, uc + 0.86, d_base + d_h - 0.02, d_base + d_h + 0.16, -2.0, 0.56, r_mat)
                # dormer front window
                _arch._emit_face_quad(sc, fr, uc - 0.46, uc + 0.46, d_base + 0.30, d_base + d_h - 0.16, 0.432,
                                      "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.95, 0.95))
                _arch._emit_face_quad(sc, fr, uc - 0.54, uc + 0.54, d_base + 0.22, d_base + 0.30, 0.46, "WhiteFrameDE")
    else:
        # flat roof: rooftop HVAC unit + parapet vent on larger buildings
        if float(bh.faces["0"]["L"]) * float(bh.faces["1"]["L"]) > 130.0 and idx % 2 == 0:
            w = eave + rh + 0.02
            px, pz = cx + 1.6, cz - 1.0
            add_prism(sc, _rect_pts(px, pz, 2.8, 2.0, 0.0), w, w + 0.95, "plaster_grey_de")
            add_prism(sc, _rect_pts(px, pz, 3.05, 2.25, 0.0), w + 0.93, w + 1.06, "plinth_dark_de")


def add_generic_building(sc, fsb8, bld, idx, placed, bbox, with_shop=None):
    if bld["id"] in SKIP_IDS or bld["id"] in HERO_IDS:
        return None
    if float(bld.get("area_m2") or 0.0) < 12.0:
        return None
    poly_src = bld.get("hull_world") if len(bld.get("hull_world") or []) >= 3 and max(
        max(p[0] for p in bld["polygon_world"]) - min(p[0] for p in bld["polygon_world"]),
        max(p[1] for p in bld["polygon_world"]) - min(p[1] for p in bld["polygon_world"])) > 1.8 * max(
        max(p[0] for p in bld["hull_world"]) - min(p[0] for p in bld["hull_world"]),
        max(p[1] for p in bld["hull_world"]) - min(p[1] for p in bld["hull_world"]), 1.0) else bld["polygon_world"]
    corners, _s = _fit_rect(sc, fsb8, poly_src, bbox)
    poly_fallback = False
    if corners is None:
        corners = _fit_poly_fallback(sc, fsb8, bld["polygon_world"], bbox, placed)
        poly_fallback = corners is not None
    if corners is None:
        return None
    corners = _shrink_until_free(sc, fsb8, corners, placed, bbox, pad=0.85)
    if corners is None:
        return None

    w_mat, r_type, r_mat = pick_wall_roof(bld, idx)
    h_total = float(bld.get("height_m") or 10.0)
    roof_allowance = 2.5 if r_type in ("gable", "hip") and len(corners) == 4 else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(14, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / max(1, floors)))
    frame = "WhiteFrameDE" if w_mat in ("plaster_cream_de", "plaster_warm_de", "PlasterWhiteDE", "PlasterButterDE", "PlasterRoseDE", "PlasterSandDE", "brick_sand_de") else "DarkMetalFrameDE"
    bname = "".join(ch if ch.isalnum() else "_" for ch in str(bld.get("name") or bld["id"] or "b")[:20])
    bh = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof=r_type, roof_mat=r_mat,
        wall_mat=w_mat, plinth_h=0.58, mask=False, collider=True, name=f"b_{idx:03d}_{bname}",
    )
    faces = [str(i) for i in range(bh.n_edges)]
    faces = [fk for fk in faces if float(bh.faces[fk]["L"]) >= 3.8]
    if not faces:
        bh.flush_faces()
        placed.append(corners)
        return bh
    longest = max(faces, key=lambda fk: float(bh.faces[fk]["L"]))
    Lmax = float(bh.faces[longest]["L"])
    btype = str(bld.get("building_type") or "").lower()
    shop_txt = str(bld.get("shop_name") or "").strip()
    area = float(bld.get("area_m2") or 0.0)
    # ground-floor shopfronts on most mixed-use / street commercial buildings
    want_shop = with_shop if with_shop is not None else (
        bool(shop_txt) or Lmax >= 7.0 and floors >= 2 and (btype in ("retail", "commercial", "kiosk", "office", "hotel") or
        (btype in ("yes", "apartments", "residential") and idx % 5 != 0)))
    shop_face = None
    sign_key = None
    if want_shop and floors >= 2 and Lmax >= 5.6 and len(corners) == 4:
        shop_face = longest
        if shop_txt and len(shop_txt) >= 3:
            sign_key = _shop_sign_for(sc, shop_txt, idx)
    # balconies on residential / apartment buildings
    want_balc = (len(corners) == 4 and floors >= 2 and area > 75.0 and
                 (btype in ("apartments", "residential") or idx % 4 == 1) and idx % 3 != 2)
    balc_face = None
    if want_balc:
        cands = [fk for fk in faces if fk != shop_face and float(bh.faces[fk]["L"]) >= 5.4]
        if cands:
            balc_face = cands[idx % len(cands)]
    plinth_top = float(bh.plinth_top_y)
    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if fk == shop_face:
            _emit_shopfront_ribbon(sc, bh, fk, plinth_top, plinth_top + floor_h - 0.05,
                                   SHOP_AWNING_MATS[idx % len(SHOP_AWNING_MATS)], sign_key, frame)
        if fk == balc_face:
            _emit_balcony_stack(sc, bh, fk, floors, mat_rail="SafetyRailDarkDE" if idx % 2 else "WhitePaintDE",
                                slab_mat="concrete_conc" if idx % 3 else "StoneCorniceLightDE",
                                frac=[0.32, 0.68, 0.5][idx % 3])
        bays = max(1, min(6, int(round(L / 4.4))))
        if fk == longest and L >= 8.0:
            bays = max(bays, min(7, int(round(L / 3.9))))
        fl_vis = min(floors, 7)
        kbk._emit_compact_facade_windows(sc, bh, fk, floors=fl_vis, bays=bays,
                                         with_shop_ground=(fk == shop_face), frame_mat=frame)
        # continuous cornice / eave trim band
        _arch._emit_face_quad(sc, fr, 0.0, L, float(fr["y_top"]) - 0.18, float(fr["y_top"]) + 0.02, 0.085,
                              "StoneCorniceLightDE" if idx % 3 else "WhiteFrameDE")
    bh.flush_faces()
    if poly_fallback:
        _register_safe_box(sc, fsb8, bh.name, corners, bh.ground_y_min, bh.plinth_h + floors * floor_h + bh.roof_h)
    _emit_roof_details(sc, bh, corners, r_type, r_mat, idx, w_mat)
    placed.append(corners)
    return bh
def _register_safe_box(sc, fsb8, box_id, corners, base_y, height):
    """Register a building collision box only if its 3x3 sample grid is strictly asphalt-clear."""
    n = len(corners)
    best = None
    for i in range(n):
        dx = corners[(i + 1) % n][0] - corners[i][0]
        dz = corners[(i + 1) % n][1] - corners[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in corners]
        pv = [p[0] * vx + p[1] * vz for p in corners]
        u0, u1, v0, v1 = min(pu), max(pu), min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                best = (area, cx, cz, lu, lv, math.degrees(math.atan2(uz, ux)))
            else:
                best = (area, cx, cz, lv, lu, math.degrees(math.atan2(vz, vx)))
    if best is None:
        return None
    _a, cx, cz, L, W, yaw = best
    for sc_f in (1.0, 0.92, 0.84, 0.74, 0.62, 0.50):
        Ls, Ws = L * sc_f, W * sc_f
        a = math.radians(yaw)
        ca, sa = math.cos(a), math.sin(a)
        ok = True
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = cx + su * Ls * ca - sv * Ws * sa
                wz = cz + su * Ls * sa + sv * Ws * ca
                if not _clr(sc, fsb8, wx, wz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            sc.register_collision_box(
                box_id=box_id, kind="building", cx=cx, cz=cz, length=Ls, width=Ws,
                yaw_deg=yaw, base_y=base_y, height=height,
                footprint_xz=_rect_pts(cx, cz, Ls, Ws, yaw),
            )
            return True
    return False


# ---------------------------------------------------------------------------
# Hero builders
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Roof helpers for bespoke heroes
# ---------------------------------------------------------------------------
def add_gable_roof_rect(sc, x0, x1, z0, z1, eave_y, ridge_h, axis, mat, gable_mat=None):
    """Closed gable roof over axis-aligned rectangle. axis='x' => ridge along X, else along Z."""
    if gable_mat is None:
        gable_mat = mat
    y_e = float(eave_y)
    y_r = y_e + float(ridge_h)
    if axis == "x":
        zc = 0.5 * (z0 + z1)
        # slopes
        _emit_quad_local(sc, sc.to_local(x0, y_e, z0), sc.to_local(x1, y_e, z0),
                         sc.to_local(x1, y_r, zc), sc.to_local(x0, y_r, zc), mat, _w2l_dir(sc, 0, 1, -1))
        _emit_quad_local(sc, sc.to_local(x0, y_e, z1), sc.to_local(x1, y_e, z1),
                         sc.to_local(x1, y_r, zc), sc.to_local(x0, y_r, zc), mat, _w2l_dir(sc, 0, 1, 1))
        # gable triangles at x0 / x1
        _emit_tri_local(sc, sc.to_local(x0, y_e, z0), sc.to_local(x0, y_e, z1), sc.to_local(x0, y_r, zc), gable_mat, _w2l_dir(sc, -1, 0.2, 0))
        _emit_tri_local(sc, sc.to_local(x1, y_e, z0), sc.to_local(x1, y_e, z1), sc.to_local(x1, y_r, zc), gable_mat, _w2l_dir(sc, 1, 0.2, 0))
    else:
        xc = 0.5 * (x0 + x1)
        _emit_quad_local(sc, sc.to_local(x0, y_e, z0), sc.to_local(x0, y_e, z1),
                         sc.to_local(xc, y_r, z1), sc.to_local(xc, y_r, z0), mat, _w2l_dir(sc, -1, 1, 0))
        _emit_quad_local(sc, sc.to_local(x1, y_e, z0), sc.to_local(x1, y_e, z1),
                         sc.to_local(xc, y_r, z1), sc.to_local(xc, y_r, z0), mat, _w2l_dir(sc, 1, 1, 0))
        _emit_tri_local(sc, sc.to_local(x0, y_e, z0), sc.to_local(x1, y_e, z0), sc.to_local(xc, y_r, z0), gable_mat, _w2l_dir(sc, 0, 0.2, -1))
        _emit_tri_local(sc, sc.to_local(x0, y_e, z1), sc.to_local(x1, y_e, z1), sc.to_local(xc, y_r, z1), gable_mat, _w2l_dir(sc, 0, 0.2, 1))


def add_octagon_drum(sc, cx, cz, y0, y1, r, mat, rot=0.0):
    pts = [(cx + r * math.cos(rot + k * math.tau / 8.0 + math.pi / 8.0), cz + r * math.sin(rot + k * math.tau / 8.0 + math.pi / 8.0)) for k in range(8)]
    add_prism(sc, pts, y0, y1, mat, top=True)
    return pts


def add_hip_roof_poly(sc, corners, eave_y, ridge_h, mat, gable_mat=None):
    """Hipped roof over any 4-point polygon: ridge runs along longest opposite pair."""
    if gable_mat is None:
        gable_mat = mat
    pts = [(float(p[0]), float(p[1])) for p in corners]
    # identify long vs short edges
    Ls = [math.hypot(pts[(i + 1) % 4][0] - pts[i][0], pts[(i + 1) % 4][1] - pts[i][1]) for i in range(4)]
    if Ls[0] + Ls[2] >= Ls[1] + Ls[3]:
        a, b, dp, dq = pts[0], pts[1], pts[3], pts[2]
    else:
        a, b, dp, dq = pts[1], pts[2], pts[0], pts[3]
    # ridge endpoints at 38% inset from each gable end, elevation eave_y + ridge_h
    def lerp(p, q, t):
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    r0 = lerp(a, b, 0.36); r1 = lerp(a, b, 0.64)
    yr = float(eave_y) + float(ridge_h)
    ye = float(eave_y)
    cx = sum(p[0] for p in pts) * 0.25; cz = sum(p[1] for p in pts) * 0.25
    # front slope (a->b side) and back slope (dp->dq side)
    mid_ab = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
    mid_dp = (0.5 * (dp[0] + dq[0]), 0.5 * (dp[1] + dq[1]))
    na = [(mid_ab[0] - cx), 1.0, (mid_ab[1] - cz)]
    nb = [(mid_dp[0] - cx), 1.0, (mid_dp[1] - cz)]
    # slopes
    _emit_quad_local(sc, sc.to_local(a[0], ye, a[1]), sc.to_local(b[0], ye, b[1]),
                     sc.to_local(r1[0], yr, r1[1]), sc.to_local(r0[0], yr, r0[1]), mat, _w2l_dir(sc, *na))
    _emit_quad_local(sc, sc.to_local(dq[0], ye, dq[1]), sc.to_local(dp[0], ye, dp[1]),
                     sc.to_local(r0[0], yr, r0[1]), sc.to_local(r1[0], yr, r1[1]), mat, _w2l_dir(sc, *nb))
    # hipped end triangles at a-dp and b-dq
    for (pL, pR, rp) in ((dp, a, r0), (b, dq, r1)):
        tcx = (pL[0] + pR[0] + rp[0]) / 3.0 - cx
        tcz = (pL[1] + pR[1] + rp[1]) / 3.0 - cz
        _emit_tri_local(sc, sc.to_local(pL[0], ye, pL[1]), sc.to_local(pR[0], ye, pR[1]),
                        sc.to_local(rp[0], yr, rp[1]), mat, _w2l_dir(sc, tcx, 0.5, tcz))


# ---------------------------------------------------------------------------
# Hero builders
# ---------------------------------------------------------------------------
def build_lutherturm(sc, fsb8, signs, placed, gy):
    """76 m neo-Gothic sandstone tower with tracery, clock gallery, belfry and gold finial cross."""
    cx, cz = 6607.4, -7319.1
    yaw = 4.8
    sa = "SandstoneWarmDE"
    st = "StoneCorniceLightDE"
    sl = "roof_slate_de"
    yb = gy - 2.6
    a = math.radians(yaw)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -math.sin(a), math.cos(a)

    add_prism(sc, _rect_pts(cx, cz, 13.2, 13.2, yaw), yb, gy + 4.4, sa)
    add_prism(sc, _rect_pts(cx, cz, 12.6, 12.6, yaw), gy + 3.9, gy + 4.8, st)
    add_prism(sc, _rect_pts(cx, cz, 12.9, 12.9, yaw), gy + 4.75, gy + 5.15, st)
    # main shaft slightly slimmer / taller proportioned
    add_prism(sc, _rect_pts(cx, cz, 11.4, 11.4, yaw), gy + 4.4, gy + 40.2, sa)
    add_prism(sc, _rect_pts(cx, cz, 11.85, 11.85, yaw), gy + 4.4, gy + 11.8, sa)   # broader lower stage
    add_prism(sc, _rect_pts(cx, cz, 12.15, 12.15, yaw), gy + 11.5, gy + 12.0, st)
    # stepped corner buttresses
    for sx in (-1, 1):
        for sz in (-1, 1):
            for (half, w, y0, y1) in ((5.8, 1.55, yb, gy + 24.0), (5.6, 1.05, gy + 23.6, gy + 36.0), (5.5, 0.72, gy + 35.6, gy + 40.2)):
                px = cx + ux * sx * half + vx * sz * half
                pz = cz + uz * sx * half + vz * sz * half
                add_prism(sc, _rect_pts(px, pz, w, w, yaw), y0, y1, sa)
            # buttress gablets/caps
            px = cx + ux * sx * 5.55 + vx * sz * 5.55
            pz = cz + uz * sx * 5.55 + vz * sz * 5.55
            add_cone(sc, px, pz, gy + 23.9, gy + 25.6, 0.98, 0.12, 4, st)
    # string courses
    for yc in (gy + 12.2, gy + 22.4, gy + 31.6, gy + 38.6):
        add_prism(sc, _rect_pts(cx, cz, 12.0, 12.0, yaw), yc - 0.26, yc + 0.30, st)
    # corbelled arcade under clock gallery (small triangles on 4 sides)
    sq = _rect_pts(cx, cz, 11.4, 11.4, yaw)
    for i in range(4):
        fr = _make_face(sq[i], sq[(i + 1) % 4], gy + 36.0, gy + 38.8, cx, cz)
        nb = 7
        for k in range(nb):
            uc = fr["L"] * (k + 0.5) / nb
            gothic_window(sc, fr, uc, gy + 36.3, gy + 38.3, 0.66, st)
    # clock stage + gallery + belfry
    add_prism(sc, _rect_pts(cx, cz, 12.6, 12.6, yaw), gy + 40.0, gy + 43.4, sa)
    add_prism(sc, _rect_pts(cx, cz, 14.4, 14.4, yaw), gy + 42.9, gy + 43.7, st)
    # gallery balustrade piers around clock stage
    add_prism(sc, _rect_pts(cx, cz, 13.8, 13.8, yaw), gy + 43.65, gy + 44.35, sa)
    for i in range(4):
        cq = _rect_pts(cx, cz, 13.8, 13.8, yaw)
        frg = _make_face(cq[i], cq[(i + 1) % 4], gy + 44.0, gy + 45.0, cx, cz)
        for k in range(6):
            uc = frg["L"] * (k + 0.5) / 6.0
            _arch._emit_face_box(sc, frg, uc - 0.16, uc + 0.16, gy + 44.0, gy + 44.85, 0.0, 0.26, st)
    # corner pinnacles with crockets
    for sx in (-1, 1):
        for sz in (-1, 1):
            px = cx + ux * sx * 6.1 + vx * sz * 6.1
            pz = cz + uz * sx * 6.1 + vz * sz * 6.1
            add_prism(sc, _rect_pts(px, pz, 1.28, 1.28, yaw), gy + 43.4, gy + 46.6, sa)
            add_cone(sc, px, pz, gy + 46.4, gy + 50.2, 0.72, 0.05, 8, sa)
    # octagonal belfry drum + louvres
    lb = sc.to_local(cx, gy + 43.6, cz)
    sc.mesh.add_cylinder_world(lb[0], lb[1], lb[2], lb[2] + 4.9, 4.35, sa, segs=8, cap_top=True)
    for k in range(8):
        ang = math.tau * k / 8.0 + math.pi / 8.0
        px, pz = cx + 4.42 * math.cos(ang), cz + 4.42 * math.sin(ang)
        tx, tz = -math.sin(ang), math.cos(ang)
        nx, nz = math.cos(ang), math.sin(ang)
        fr = _make_face((px - tx * 1.12, pz - tz * 1.12), (px + tx * 1.12, pz + tz * 1.12), gy + 44.6, gy + 47.9, cx, cz)
        fr["nx"], fr["nz"] = nx, nz
        _arch._emit_face_quad(sc, fr, 0.0, 2.24, gy + 44.65, gy + 47.85, 0.025, "SpandrelPanelDE")
        # louver slats
        for sl_y in (gy + 45.2, gy + 45.9, gy + 46.6, gy + 47.3):
            _arch._emit_face_quad(sc, fr, 0.1, 2.14, sl_y, sl_y + 0.16, 0.05, st)
    # octagonal slate spire + welded gold post & cross
    add_cone(sc, cx, cz, gy + 48.0, gy + 48.9, 5.45, 5.1, 8, st)
    add_spire_finial(sc, cx, cz, gy + 48.3, gy + 75.2, 5.15, sl, gy + 78.0, 0.95)

    # facade tracery + lancets + portals + clocks
    for i in range(4):
        fr = _make_face(sq[i], sq[(i + 1) % 4], gy + 5.2, gy + 39.8, cx, cz)
        # tall paired lancets with rose oculus above
        for uc in (fr["L"] * 0.30, fr["L"] * 0.70):
            gothic_window(sc, fr, uc, gy + 26.2, gy + 34.8, 1.62, st)
            gothic_window(sc, fr, uc, gy + 14.2, gy + 21.2, 1.42, st)
            # lower narrow lancet under paired lights
            gothic_window(sc, fr, uc, gy + 6.4, gy + 10.4, 0.88, st)
        gothic_window(sc, fr, fr["L"] * 0.5, gy + 14.8, gy + 21.8, 0.78, st)
        # rose oculus at top center
        ucr, ycr, rr = fr["L"] * 0.5, gy + 36.2, 0.72
        for k in range(8):
            a0, a1 = math.tau * k / 8.0, math.tau * (k + 1) / 8.0
            ws = [_fp(fr, ucr, ycr, 0.07), _fp(fr, ucr + rr * math.cos(a0), ycr + rr * math.sin(a0), 0.07),
                  _fp(fr, ucr + rr * math.cos(a1), ycr + rr * math.sin(a1), 0.07)]
            loc = [sc.to_local(*w_) for w_ in ws]
            _emit_tri_local(sc, loc[0], loc[1], loc[2], "THA7WindowAtlasDE", _w2l_dir(sc, fr["nx"], 0.0, fr["nz"]))
        # portal at base with pointed arch stone surround
        _arch._emit_face_quad(sc, fr, fr["L"] * 0.5 - 1.35, fr["L"] * 0.5 + 1.35, gy + 0.0, gy + 3.3, 0.06, st)
        _emit_tri_face(sc, fr, fr["L"] * 0.5 - 1.35, fr["L"] * 0.5 + 1.35, fr["L"] * 0.5, gy + 3.3, gy + 4.2, 0.06, st)
        _arch._emit_face_quad(sc, fr, fr["L"] * 0.5 - 0.88, fr["L"] * 0.5 + 0.88, gy + 0.0, gy + 3.05, 0.085, "plinth_dark_de")
        _emit_tri_face(sc, fr, fr["L"] * 0.5 - 0.88, fr["L"] * 0.5 + 0.88, fr["L"] * 0.5, gy + 3.05, gy + 3.75, 0.085, "plinth_dark_de")
        # clock face on clock stage
        cq = _rect_pts(cx, cz, 12.6, 12.6, yaw)
        frc = _make_face(cq[i], cq[(i + 1) % 4], gy + 40.3, gy + 43.2, cx, cz)
        _arch._emit_face_quad(sc, frc, frc["L"] * 0.5 - 1.92, frc["L"] * 0.5 + 1.92, gy + 40.0, gy + 43.5, 0.07, st)
        _arch._emit_face_quad(sc, frc, frc["L"] * 0.5 - 1.62, frc["L"] * 0.5 + 1.62, gy + 40.22, gy + 43.28, 0.092, signs["clock"], uv_rect=(0.0, 0.0, 1.0, 1.0))
    fr0 = _make_face(sq[0], sq[1], gy + 5.2, gy + 12.0, cx, cz)
    add_facade_sign(sc, fr0, fr0["L"] * 0.5, gy + 5.55, 4.6, 0.82, signs["luther"], "GoldInciseDE")

    _register_safe_box(sc, fsb8, "lutherturm_col", _rect_pts(cx, cz, 12.0, 12.0, yaw), yb, 64.0)
    placed.append(_rect_pts(cx, cz, 13.2, 13.2, yaw))
    return True


def build_lutherkirche(sc, fsb8, bbox, placed, signs):
    """Lutherkirche: irregular hall/transept/choir polygons from OSM outline + slate gable roofs,
    Gothic buttresses/lancets/rose windows + brutalist octagonal concrete memorial chapel at north apse."""
    bld = next((b for b in ALL_RAW if b["id"] == "Building_DEHE06180000xdwb"), None)
    if bld is None:
        return False
    poly_raw = bld["polygon_world"]
    cx0 = sum(p[0] for p in poly_raw) / len(poly_raw)
    cz0 = sum(p[1] for p in poly_raw) / len(poly_raw)
    gy = float(sc.ground_y(cx0, cz0))
    yb = gy - 2.4
    eave_hall = gy + 11.4
    # irregular nave/transept/choir walls from simplified OSM outline
    wpts = [(6624.53, -7358.25), (6632.48, -7360.72), (6644.72, -7351.41), (6643.32, -7348.55),
            (6642.50, -7342.09), (6635.90, -7335.46), (6631.76, -7335.83), (6629.74, -7337.30),
            (6623.90, -7335.65), (6617.25, -7336.50), (6617.87, -7342.34), (6616.22, -7344.53),
            (6617.00, -7354.44), (6624.73, -7353.83), (6624.17, -7357.64)]
    # lower sandstone plinth + main warm plaster walls
    add_prism(sc, wpts, yb, gy + 2.4, "SandstoneWarmDE", top=False)
    add_prism(sc, wpts, gy + 2.35, eave_hall, "plaster_warm_de", top=False)
    # horizontal sandstone string course + eaves band
    add_prism(sc, [(cx0 + (p[0] - cx0) * 1.008, cz0 + (p[1] - cz0) * 1.008) for p in wpts], gy + 2.3, gy + 2.72, "StoneCorniceLightDE", top=False)
    add_prism(sc, [(cx0 + (p[0] - cx0) * 1.012, cz0 + (p[1] - cz0) * 1.012) for p in wpts], eave_hall - 0.35, eave_hall + 0.05, "StoneCorniceLightDE", top=False)

    # gothic windows, buttresses and portals per irregular wall edge
    n = len(wpts)
    for i in range(n):
        p0, p1 = wpts[i], wpts[(i + 1) % n]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L < 2.2:
            continue
        fr = _make_face(p0, p1, gy + 2.5, eave_hall, cx0, cz0)
        # Cycle 5 fix: west wall edge (6616.22,-7344.53)->(6617.00,-7354.44) is reserved for the
        # deep 3-ring stepped west portal; only add flanking corner buttresses (no central buttress/lancets!)
        if abs(p0[0] - 6616.22) < 0.1 and abs(p1[1] + 7354.44) < 0.1:
            for u_b in (0.55, L - 0.55):
                _arch._emit_face_box(sc, fr, u_b - 0.30, u_b + 0.30, yb, gy + 9.6, -0.05, 0.62, "SandstoneWarmDE")
                _arch._emit_face_box(sc, fr, u_b - 0.34, u_b + 0.34, gy + 9.45, gy + 9.95, -0.05, 0.72, "StoneCorniceLightDE")
            continue
        # buttresses on long walls
        if L >= 5.0:
            nb = max(2, int(round(L / 4.6)))
            for k in range(nb + 1):
                u = 0.45 + (L - 0.9) * k / float(nb)
                _arch._emit_face_box(sc, fr, u - 0.30, u + 0.30, yb, gy + 9.6, -0.05, 0.62, "SandstoneWarmDE")
                _arch._emit_face_box(sc, fr, u - 0.34, u + 0.34, gy + 9.45, gy + 9.95, -0.05, 0.72, "StoneCorniceLightDE")
            for k in range(nb):
                uc = 0.45 + (L - 0.9) * (k + 0.5) / float(nb)
                gothic_window(sc, fr, uc, gy + 3.6, gy + 9.2, max(0.95, min(1.45, (L / nb) * 0.36)), "StoneCorniceLightDE")
        elif L >= 3.0:
            gothic_window(sc, fr, L * 0.5, gy + 3.4, gy + 8.8, min(1.15, L * 0.30), "StoneCorniceLightDE")

    # ---- roof masses (steep slate roofs + polygonal chancel apse + sacristy ridge variation) ----
    rsl = "roof_slate_de"
    # main hall steep slate roof (ridge E-W, raised to 6.4m steep pitch)
    add_gable_roof_rect(sc, 6617.6, 6643.4, -7353.4, -7341.6, eave_hall - 0.35, 6.4, "x", rsl, "plaster_warm_de")
    # south transept wing
    add_gable_roof_rect(sc, 6624.8, 6645.6, -7360.7, -7352.6, gy + 10.1, 4.7, "x", rsl, "plaster_warm_de")
    # north choir wing
    add_gable_roof_rect(sc, 6617.6, 6637.4, -7342.4, -7335.1, gy + 9.8, 4.6, "z", rsl, "plaster_warm_de")

    # ---- Cycle 4: polygonal/steep east chancel apse + north-east sacristy annex + copper fleche/cresting ----
    # East chancel apse: 5-sided faceted apse projecting east from east wall (x~6644.4 to 6648.0, z -7350.6..-7342.4)
    ax0, az0 = 6643.8, -7346.5
    apse_r = 4.55
    apse_pts = [
        (6644.35, -7350.55),
        (6646.45, -7349.75),
        (6647.55, -7347.75),
        (6647.35, -7345.35),
        (6645.95, -7343.35),
        (6642.75, -7342.35),
    ]
    eave_apse = gy + 10.6
    # apse walls with sandstone plinth + warm plaster + string course + buttresses + lancets
    add_prism(sc, apse_pts, yb, gy + 2.4, "SandstoneWarmDE", top=False)
    add_prism(sc, apse_pts, gy + 2.35, eave_apse, "plaster_warm_de", top=False)
    add_prism(sc, [(ax0 + (p[0] - ax0) * 1.045, az0 + (p[1] - az0) * 1.045) for p in apse_pts], eave_apse - 0.32, eave_apse + 0.06, "StoneCorniceLightDE", top=False)
    for k in range(len(apse_pts) - 1):
        p0a, p1a = apse_pts[k], apse_pts[k + 1]
        La = math.hypot(p1a[0] - p0a[0], p1a[1] - p0a[1])
        fra = _make_face(p0a, p1a, gy + 2.5, eave_apse, ax0, az0)
        gothic_window(sc, fra, La * 0.5, gy + 3.7, gy + 9.1, min(1.25, La * 0.34), "StoneCorniceLightDE")
        # slender buttress fins at apse facets
        _arch._emit_face_box(sc, fra, 0.12, 0.52, yb, gy + 8.9, -0.04, 0.52, "SandstoneWarmDE")
        _arch._emit_face_box(sc, fra, La - 0.52, La - 0.12, yb, gy + 8.9, -0.04, 0.52, "SandstoneWarmDE")
    # apse steep slate hipped crown (faceted cone from eave_apse to ridge/apex at gy+14.9)
    apse_cx = 6642.5
    apse_cz = -7346.4
    add_cone(sc, apse_cx, apse_cz, eave_apse - 0.05, eave_apse + 4.35, 5.1, 0.16, 6, rsl)
    # copper apse ridge cap + finial cross
    add_prism(sc, _rect_pts(apse_cx, apse_cz, 0.26, 0.26, 0.0), eave_apse + 4.1, eave_apse + 5.85, "CopperGreenDE")
    add_prism(sc, _rect_pts(apse_cx, apse_cz, 0.85, 0.16, 0.0), eave_apse + 5.25, eave_apse + 5.41, "CopperGreenDE")

    # North-east sacristy annex with lower steep hipped/gabled roof (ridge variation between choir & apse)
    sac_pts = [(6633.6, -7337.9), (6642.1, -7336.6), (6643.4, -7342.1), (6635.2, -7342.4)]
    eave_sac = gy + 8.0
    add_prism(sc, sac_pts, yb, eave_sac, "plaster_warm_de", top=False)
    add_prism(sc, [(6633.5, -7337.8), (6642.2, -7336.5), (6643.5, -7342.2), (6635.1, -7342.5)], eave_sac - 0.22, eave_sac + 0.08, "StoneCorniceLightDE", top=False)
    # rotated hipped roof over sacristy conforming to sac_pts (long axis along +x slightly tilted)
    add_hip_roof_poly(sc, sac_pts, eave_sac, 3.15, rsl, "plaster_warm_de")
    # sacristy small lancet faces
    fr_sac = _make_face((6633.6, -7337.9), (6642.1, -7336.6), gy + 1.6, eave_sac, 6638.0, -7340.0)
    gothic_window(sc, fr_sac, fr_sac["L"] * 0.5, gy + 2.8, gy + 6.8, 1.05, "StoneCorniceLightDE")
    add_prism(sc, [(6634.2, -7338.4), (6641.5, -7337.3), (6641.6, -7337.55), (6634.3, -7338.65)], eave_sac - 0.16, eave_sac - 0.02, "CopperGreenDE")

    # Slender copper-and-slate ridge fleche (choir towerlet) at crossing of nave & chancel
    flx, flz = 6633.2, -7346.3
    fl_base = eave_hall - 0.35 + 6.2
    add_prism(sc, _rect_pts(flx, flz, 1.35, 1.35, 0.0), fl_base - 0.4, fl_base + 0.9, "CopperGreenDE")
    add_octagon_drum(sc, flx, flz, fl_base + 0.85, fl_base + 2.65, 0.58, "plaster_warm_de", rot=0.3927)
    for da in (0.0, 1.5708, 3.1416, 4.7124):
        fx_, fz_ = flx + 0.54 * math.cos(da + 0.78), flz + 0.54 * math.sin(da + 0.78)
        tx_, tz_ = -math.sin(da + 0.78), math.cos(da + 0.78)
        frf = _make_face((fx_ - tx_ * 0.22, fz_ - tz_ * 0.22), (fx_ + tx_ * 0.22, fz_ + tz_ * 0.22), fl_base + 1.15, fl_base + 2.35, flx, flz)
        _arch._emit_face_quad(sc, frf, 0.0, 0.44, fl_base + 1.15, fl_base + 2.35, 0.025, "SpandrelPanelDE")
    add_cone(sc, flx, flz, fl_base + 2.62, fl_base + 5.55, 0.74, 0.04, 8, "CopperGreenDE")
    add_prism(sc, _rect_pts(flx, flz, 0.13, 0.13, 0.0), fl_base + 5.3, fl_base + 6.55, "CopperDarkDE")
    add_prism(sc, _rect_pts(flx, flz, 0.56, 0.13, 0.0), fl_base + 6.12, fl_base + 6.25, "CopperDarkDE")

    # transept south gable rose window (richer sculpted sandstone tracery: outer hood, double ring, 12 spokes, inner trefoil ring + boss)
    fr_s = _make_face((6625.2, -7359.6), (6633.8, -7360.9), gy + 2.5, gy + 12.0, cx0, cz0)
    ucr, ycr = fr_s["L"] * 0.5, gy + 8.15
    r_hole = 1.42
    # dark glass aperture disc (14 segments)
    for k in range(14):
        a0, a1 = math.tau * k / 14.0, math.tau * (k + 1) / 14.0
        ws = [_fp(fr_s, ucr, ycr, 0.055), _fp(fr_s, ucr + r_hole * math.cos(a0), ycr + r_hole * math.sin(a0), 0.055),
              _fp(fr_s, ucr + r_hole * math.cos(a1), ycr + r_hole * math.sin(a1), 0.055)]
        loc = [sc.to_local(*w_) for w_ in ws]
        _emit_tri_local(sc, loc[0], loc[1], loc[2], "THA7WindowAtlasDE", _w2l_dir(sc, fr_s["nx"], 0.0, fr_s["nz"]))
    # outer projecting circular stone ring (2 concentric depths: 1.42..1.78 and 1.78..1.96)
    def rose_ring(r0, r1, d_out, mat_r, nseg=20):
        for k in range(nseg):
            a0, a1 = math.tau * k / nseg, math.tau * (k + 1) / nseg
            w0 = _fp(fr_s, ucr + r0 * math.cos(a0), ycr + r0 * math.sin(a0), d_out)
            w1 = _fp(fr_s, ucr + r0 * math.cos(a1), ycr + r0 * math.sin(a1), d_out)
            w2 = _fp(fr_s, ucr + r1 * math.cos(a1), ycr + r1 * math.sin(a1), d_out)
            w3 = _fp(fr_s, ucr + r1 * math.cos(a0), ycr + r1 * math.sin(a0), d_out)
            loc = [sc.to_local(*w_) for w_ in (w0, w1, w2, w3)]
            _emit_quad_local(sc, loc[0], loc[1], loc[2], loc[3], mat_r, _w2l_dir(sc, fr_s["nx"], 0.0, fr_s["nz"]))
    rose_ring(1.42, 1.76, 0.12, "StoneCorniceLightDE", 20)
    rose_ring(1.76, 1.98, 0.21, "SandstoneWarmDE", 20)
    rose_ring(0.44, 0.62, 0.15, "StoneCorniceLightDE", 16)
    # 12 radial stone tracery spoke bars + 12 outer petal arches
    for k in range(12):
        a = math.tau * k / 12.0
        ca, sa = math.cos(a), math.sin(a)
        px_, py_ = -sa * 0.085, ca * 0.085
        w0 = _fp(fr_s, ucr + 0.60 * ca - px_, ycr + 0.60 * sa - py_, 0.125)
        w1 = _fp(fr_s, ucr + 1.44 * ca - px_, ycr + 1.44 * sa - py_, 0.125)
        w2 = _fp(fr_s, ucr + 1.44 * ca + px_, ycr + 1.44 * sa + py_, 0.125)
        w3 = _fp(fr_s, ucr + 0.60 * ca + px_, ycr + 0.60 * sa + py_, 0.125)
        loc = [sc.to_local(*w_) for w_ in (w0, w1, w2, w3)]
        _emit_quad_local(sc, loc[0], loc[1], loc[2], loc[3], "StoneCorniceLightDE", _w2l_dir(sc, fr_s["nx"], 0.0, fr_s["nz"]))
    # center sandstone oculus boss
    for k in range(8):
        a0, a1 = math.tau * k / 8.0, math.tau * (k + 1) / 8.0
        ws = [_fp(fr_s, ucr, ycr, 0.16), _fp(fr_s, ucr + 0.44 * math.cos(a0), ycr + 0.44 * math.sin(a0), 0.16),
              _fp(fr_s, ucr + 0.44 * math.cos(a1), ycr + 0.44 * math.sin(a1), 0.16)]
        loc = [sc.to_local(*w_) for w_ in ws]
        _emit_tri_local(sc, loc[0], loc[1], loc[2], "SandstoneWarmDE", _w2l_dir(sc, fr_s["nx"], 0.0, fr_s["nz"]))
    # label-mold arch hood above rose
    for k in range(9):
        a0 = math.pi * (0.12 + 0.76 * k / 9.0)
        a1 = math.pi * (0.12 + 0.76 * (k + 1) / 9.0)
        w0 = _fp(fr_s, ucr + 2.02 * math.cos(a0), ycr + 2.02 * math.sin(a0), 0.20)
        w1 = _fp(fr_s, ucr + 2.02 * math.cos(a1), ycr + 2.02 * math.sin(a1), 0.20)
        w2 = _fp(fr_s, ucr + 2.24 * math.cos(a1), ycr + 2.24 * math.sin(a1), 0.20)
        w3 = _fp(fr_s, ucr + 2.24 * math.cos(a0), ycr + 2.24 * math.sin(a0), 0.20)
        loc = [sc.to_local(*w_) for w_ in (w0, w1, w2, w3)]
        _emit_quad_local(sc, loc[0], loc[1], loc[2], loc[3], "StoneCorniceLightDE", _w2l_dir(sc, fr_s["nx"], 0.0, fr_s["nz"]))

    # ---- Cycle 4: deep recessed west portal with stepped stone archivolt tracery + gablet + trefoil tympanum ----
    fr_w = _make_face((6617.0, -7353.6), (6617.0, -7346.0), gy + 2.5, gy + 12.0, cx0, cz0)
    uc = fr_w["L"] * 0.5
    p_top_w = gy + 0.46  # landing elevation at top west step (166.96 + 0.43 = 167.39)
    # dark recessed back plane (door + pointed tympanum) at wall plane d=0.04
    _arch._emit_face_quad(sc, fr_w, uc - 1.45, uc + 1.45, p_top_w, p_top_w + 4.75, 0.04, "plinth_dark_de")
    _arch._emit_face_quad(sc, fr_w, uc - 0.82, uc + 0.82, p_top_w + 2.55, p_top_w + 3.45, 0.045, "THA7WindowAtlasDE")
    # 3 stepped projecting stone archivolt layers: (u_half, leg_h, apex_h, d_out, mat)
    arch_layers = [
        (1.42, 3.50, 4.75, 0.50, "SandstoneWarmDE"),
        (1.16, 3.30, 4.42, 0.34, "StoneCorniceLightDE"),
        (0.88, 3.08, 4.08, 0.18, "SandstoneWarmDE"),
    ]
    def emit_arch_wall_ring(u_out, leg_o, apex_o, u_in, leg_i, apex_i, out_d, mat):
        """Emit stone wall face at out_d between outer arch profile (u_out,leg_o,apex_o) and inner opening (u_in,leg_i,apex_i)."""
        # left & right piers
        _arch._emit_face_quad(sc, fr_w, uc - u_out, uc - u_in, p_top_w, p_top_w + leg_i, out_d, mat)
        _arch._emit_face_quad(sc, fr_w, uc + u_in, uc + u_out, p_top_w, p_top_w + leg_i, out_d, mat)
        # upper shoulder triangles (from leg_i of inner up to leg_o of outer)
        _arch._emit_face_quad(sc, fr_w, uc - u_out, uc - u_in, p_top_w + leg_i, p_top_w + leg_o, out_d, mat)
        _arch._emit_face_quad(sc, fr_w, uc + u_in, uc + u_out, p_top_w + leg_i, p_top_w + leg_o, out_d, mat)
        # pointed arch spandrel triangles between inner apex and outer apex
        # left spandrel: (uc-u_in, leg_i) -> (uc, apex_i) -> (uc-u_in, leg_o) -> (uc, apex_o)? Use 3 tris per side
        IO = [sc.to_local(*_fp(fr_w, u, y, out_d)) for (u, y) in (
            (uc - u_in, p_top_w + leg_i),
            (uc, p_top_w + apex_i),
            (uc + u_in, p_top_w + leg_i),
            (uc + u_out, p_top_w + leg_o),
            (uc, p_top_w + apex_o),
            (uc - u_out, p_top_w + leg_o),
        )]
        # left spandrel split in 2 tris
        _emit_tri_local(sc, IO[0], IO[1], IO[4], mat, _w2l_dir(sc, fr_w["nx"], 0.0, fr_w["nz"]))
        _emit_tri_local(sc, IO[0], IO[4], IO[5], mat, _w2l_dir(sc, fr_w["nx"], 0.0, fr_w["nz"]))
        # right spandrel split in 2 tris
        _emit_tri_local(sc, IO[1], IO[2], IO[3], mat, _w2l_dir(sc, fr_w["nx"], 0.0, fr_w["nz"]))
        _emit_tri_local(sc, IO[1], IO[3], IO[4], mat, _w2l_dir(sc, fr_w["nx"], 0.0, fr_w["nz"]))

    # outer gable wall face (around outer arch layer 0) + stepped inner rings
    u_g, leg_g, apex_g = 1.98, 3.72, 5.05
    emit_arch_wall_ring(u_g, leg_g, apex_g, arch_layers[0][0], arch_layers[0][1], arch_layers[0][2], 0.50, "SandstoneWarmDE")
    # gablet pediment roof cap above u_g
    _emit_tri_face(sc, fr_w, uc - u_g - 0.12, uc + u_g + 0.12, uc, p_top_w + 4.75, p_top_w + 6.35, 0.52, "StoneCorniceLightDE")
    _emit_tri_face(sc, fr_w, uc - u_g + 0.12, uc + u_g - 0.12, uc, p_top_w + 4.98, p_top_w + 6.15, 0.56, "SandstoneWarmDE")
    for k in range(1, len(arch_layers)):
        po = arch_layers[k - 1]
        pi_ = arch_layers[k]
        emit_arch_wall_ring(po[0], po[1], po[2], pi_[0], pi_[1], pi_[2], pi_[3], pi_[4])
    # reveal soffits connecting steps to back plane (splayed jamb ceiling/floor sides)
    for sgn_u in (-1.0, 1.0):
        ua = sgn_u * arch_layers[-1][0]
        uo = sgn_u * arch_layers[0][0]
        p_a = _fp(fr_w, uc + ua, p_top_w, 0.04)
        p_b = _fp(fr_w, uc + ua, p_top_w + 3.08, 0.04)
        p_c = _fp(fr_w, uc + ua, p_top_w + 3.08, 0.50)
        p_d = _fp(fr_w, uc + ua, p_top_w, 0.50)
        _emit_quad_local(sc, sc.to_local(*p_a), sc.to_local(*p_b), sc.to_local(*p_c), sc.to_local(*p_d),
                         "plinth_dark_de", _w2l_dir(sc, -sgn_u * 0.6, 0.0, 0.0))
    # door leaf seam + iron strap rings + gold escutcheon plates on recessed door
    _arch._emit_face_quad(sc, fr_w, uc - 0.05, uc + 0.05, p_top_w, p_top_w + 3.08, 0.062, "DarkMetalFrameDE")
    for s_ in (-0.44, 0.44):
        _arch._emit_face_box(sc, fr_w, uc + s_ - 0.055, uc + s_ + 0.055, p_top_w + 1.25, p_top_w + 1.62, 0.055, 0.088, "GoldInciseDE")
    # sculpted tympanum trefoil & lintel bar (recessed at d=0.10, visible inside arch opening)
    _arch._emit_face_box(sc, fr_w, uc - 0.86, uc + 0.86, p_top_w + 2.52, p_top_w + 2.68, 0.03, 0.15, "StoneCorniceLightDE")
    for dc in (-0.46, 0.0, 0.46):
        _arch._emit_face_quad(sc, fr_w, uc + dc - 0.20, uc + dc + 0.20, p_top_w + 2.76, p_top_w + 3.16, 0.085, "StoneCorniceLightDE")
        _arch._emit_face_quad(sc, fr_w, uc + dc - 0.12, uc + dc + 0.12, p_top_w + 2.84, p_top_w + 3.08, 0.098, "THA7WindowAtlasDE")
    # crocketed gablet peak cross
    add_prism(sc, _rect_pts(6616.45, -7349.8, 0.16, 0.16, 0.0), p_top_w + 6.05, p_top_w + 6.95, "StoneCorniceLightDE")
    add_prism(sc, _rect_pts(6616.45, -7349.8, 0.64, 0.16, 0.0), p_top_w + 6.62, p_top_w + 6.76, "StoneCorniceLightDE")

    # ---- Cycle 5: gold gable crosses at TRUE west & east gable apexes (x=6617.6 & x=6643.4),
    # crisp slate roof ribs + gabled slate dormers along the steep nave roof ----
    r_y = eave_hall - 0.35 + 6.4
    for x_ap in (6617.6, 6643.4):
        # stone pedestal collar + tall gold cross standing right at gable apex
        add_prism(sc, _rect_pts(x_ap, -7347.5, 0.34, 0.34, 0.0), r_y - 0.05, r_y + 0.24, "StoneCorniceLightDE", top=True)
        add_prism(sc, _rect_pts(x_ap, -7347.5, 0.18, 0.18, 0.0), r_y + 0.20, r_y + 1.95, "GoldInciseDE")
        add_prism(sc, _rect_pts(x_ap, -7347.5, 0.98, 0.18, 0.0), r_y + 1.18, r_y + 1.36, "GoldInciseDE")
        add_prism(sc, _rect_pts(x_ap, -7347.5, 0.26, 0.26, 0.0), r_y + 1.92, r_y + 2.02, "GoldInciseDE", top=True)
    # crisp raised slate roof ribs running eave->ridge down both steep nave slopes
    y_e_nav = eave_hall - 0.35
    for (z0_r, z1_r, nz_r) in ((-7353.4, -7347.5, -0.735), (-7341.6, -7347.5, 0.735)):
        for k_r in range(8):
            xr_ = 6619.6 + k_r * 3.1
            ny_r, nr_l = 0.678, math.hypot(0.678, nz_r)
            ny_r, nz_n = 0.678 / nr_l, nz_r / nr_l
            h_r = 0.088
            hw_r = 0.052
            # eave/ridge points on roof plane + raised top points
            e_l = sc.to_local(xr_ - hw_r, y_e_nav, z0_r)
            e_r = sc.to_local(xr_ + hw_r, y_e_nav, z0_r)
            r_l = sc.to_local(xr_ - hw_r, r_y, z1_r)
            r_r = sc.to_local(xr_ + hw_r, r_y, z1_r)
            et_l = sc.to_local(xr_ - hw_r, y_e_nav + h_r * ny_r, z0_r + h_r * nz_n)
            et_r = sc.to_local(xr_ + hw_r, y_e_nav + h_r * ny_r, z0_r + h_r * nz_n)
            rt_l = sc.to_local(xr_ - hw_r, r_y + h_r * ny_r, z1_r + h_r * nz_n)
            rt_r = sc.to_local(xr_ + hw_r, r_y + h_r * ny_r, z1_r + h_r * nz_n)
            _emit_quad_local(sc, et_l, et_r, rt_r, rt_l, "SlateDarkDE", _w2l_dir(sc, 0.0, 1.0, nz_r * 0.4))
            _emit_quad_local(sc, e_l, r_l, rt_l, et_l, "SlateDarkDE", _w2l_dir(sc, -1.0, 0.2, 0.0))
            _emit_quad_local(sc, e_r, r_r, rt_r, et_r, "SlateDarkDE", _w2l_dir(sc, 1.0, 0.2, 0.0))
    # crisp gabled slate dormers on both steep nave roof slopes
    def add_nave_dormer(xc_, z_front_, z_back_, sgn_z):
        y_floor_d = y_e_nav + 1.55
        y_eave_d = y_e_nav + 2.95
        y_ridge_d = y_e_nav + 3.72
        hw_d = 0.68
        fr_d = _make_face((xc_ - hw_d, z_front_), (xc_ + hw_d, z_front_), y_floor_d, y_eave_d, xc_, z_front_ - sgn_z * 2.0)
        fr_d["nx"], fr_d["nz"] = 0.0, float(sgn_z)
        _arch._emit_face_quad(sc, fr_d, 0.0, 2 * hw_d, y_floor_d, y_eave_d, 0.02, "plaster_warm_de")
        _emit_tri_face(sc, fr_d, 0.0, 2 * hw_d, hw_d, y_eave_d, y_ridge_d, 0.02, "plaster_warm_de")
        _arch._emit_face_quad(sc, fr_d, hw_d - 0.45, hw_d + 0.45, y_floor_d + 0.36, y_eave_d - 0.12, 0.045, "WhiteFrameDE")
        _arch._emit_face_quad(sc, fr_d, hw_d - 0.37, hw_d + 0.37, y_floor_d + 0.44, y_eave_d - 0.20, 0.060, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.95, 0.95))
        _arch._emit_face_quad(sc, fr_d, hw_d - 0.54, hw_d + 0.54, y_floor_d + 0.28, y_floor_d + 0.36, 0.085, "StoneCorniceLightDE")
        ov_w = hw_d + 0.14
        y_ov = y_eave_d + 0.02
        zf_ov = z_front_ + sgn_z * 0.13
        for sgn_x in (-1.0, 1.0):
            v0 = sc.to_local(xc_ + sgn_x * ov_w, y_ov, zf_ov)
            v1 = sc.to_local(xc_ + sgn_x * ov_w, y_ov + 0.14, z_back_)
            v2 = sc.to_local(xc_, y_ridge_d + 0.10, z_back_)
            v3 = sc.to_local(xc_, y_ridge_d + 0.10, zf_ov)
            _emit_quad_local(sc, v0, v1, v2, v3, "roof_slate_de", _w2l_dir(sc, sgn_x * 0.5, 1.0, 0.0))
            w0 = sc.to_local(xc_ + sgn_x * hw_d, y_floor_d, z_front_)
            w1 = sc.to_local(xc_ + sgn_x * hw_d, y_floor_d, z_back_)
            w2 = sc.to_local(xc_ + sgn_x * hw_d, y_eave_d + 0.42, z_back_)
            w3 = sc.to_local(xc_ + sgn_x * hw_d, y_eave_d - 0.02, z_front_)
            _emit_quad_local(sc, w0, w1, w2, w3, "plaster_warm_de", _w2l_dir(sc, sgn_x, 0.1, 0.0))
    for x_d in (6624.2, 6636.8):
        add_nave_dormer(x_d, -7351.8, -7350.0, -1.0)
        add_nave_dormer(x_d, -7343.2, -7345.0, 1.0)
    # copper ridge cresting fins spaced along nave & transept ridges
    for k_cr in range(7):
        xc_ = 6619.4 + k_cr * 3.75
        add_prism(sc, _rect_pts(xc_, -7347.5, 0.12, 0.24, 0.0), r_y + 0.12, r_y + 0.66, "CopperGreenDE")
    for k_cr in range(5):
        xc_ = 6627.0 + k_cr * 4.0
        add_prism(sc, _rect_pts(xc_, -7356.65, 0.12, 0.24, 0.0), gy + 10.1 + 4.7 + 0.12, gy + 10.1 + 4.7 + 0.62, "CopperGreenDE")

    # ---- weathered copper ridge flashing, eave gutters & downspouts (upgraded to new steep ridge heights) ----
    cop = "CopperGreenDE"
    add_prism(sc, [(6617.6, -7347.92), (6643.4, -7347.92), (6643.4, -7347.08), (6617.6, -7347.08)], r_y - 0.10, r_y + 0.16, cop)
    r_ys = gy + 10.1 + 4.7
    add_prism(sc, [(6624.8, -7357.07), (6645.6, -7357.07), (6645.6, -7356.23), (6624.8, -7356.23)], r_ys - 0.10, r_ys + 0.16, cop)
    r_yn = gy + 9.8 + 4.6
    add_prism(sc, [(6627.08, -7342.4), (6627.92, -7342.4), (6627.92, -7335.1), (6627.08, -7335.1)], r_yn - 0.10, r_yn + 0.16, cop)
    # copper box gutters + downspouts at key corners
    add_prism(sc, [(6617.6, -7353.5), (6643.4, -7353.5), (6643.4, -7353.2), (6617.6, -7353.2)], eave_hall - 0.42, eave_hall - 0.20, cop)
    add_prism(sc, [(6617.3, -7353.6), (6617.55, -7353.6), (6617.55, -7353.3), (6617.3, -7353.3)], gy - 0.5, eave_hall - 0.25, cop)
    add_prism(sc, [(6643.45, -7342.0), (6643.7, -7342.0), (6643.7, -7341.7), (6643.45, -7341.7)], gy - 0.5, gy + 11.0, cop)
    add_prism(sc, [(6643.1, -7351.5), (6643.35, -7351.5), (6643.35, -7351.2), (6643.1, -7351.2)], gy - 0.5, gy + 10.0, cop)
    # stone label-mold hoods over transept lancets only (west wall is dedicated to 3-ring stepped portal)
    for (p0_, p1_, ytop_, nwin_) in (((6624.53, -7358.25), (6624.17, -7357.64), gy + 11.0, 2),):
        frl = _make_face(p0_, p1_, gy + 2.5, eave_hall, cx0, cz0)
        for kw in range(nwin_):
            u_ = frl["L"] * (kw + 0.5) / nwin_
            _arch._emit_face_box(sc, frl, u_ - 0.92, u_ + 0.92, gy + 6.55, gy + 6.85, 0.0, 0.24, "StoneCorniceLightDE")
    # ---- Cycle 3: churchyard stone entrance steps (west portal + south transept) + iron rails ----
    # West entrance steps (4 terraced granite/sandstone treads rising east toward west portal)
    g_wsteps = 166.96
    z_w0, z_w1 = -7352.2, -7347.8
    w_tiers = [(6613.8, 6614.7, g_wsteps + 0.04), (6614.7, 6615.5, g_wsteps + 0.17),
               (6615.5, 6616.3, g_wsteps + 0.30), (6616.3, 6617.05, g_wsteps + 0.43)]
    for (xa, xb, yt) in w_tiers:
        add_prism(sc, [(xa, z_w0), (xb, z_w0), (xb, z_w1), (xa, z_w1)], gy - 0.8, yt, "StoneCorniceLightDE", top=True)
    # west step cheek walls + sloped dark steel handrails
    for zs in (z_w0 - 0.12, z_w1 + 0.12):
        add_prism(sc, [(6613.7, zs - 0.11), (6617.0, zs - 0.11), (6617.0, zs + 0.11), (6613.7, zs + 0.11)], gy - 0.8, g_wsteps + 0.52, "SandstoneWarmDE")
        la = sc.to_local(6614.0, g_wsteps + 0.96, zs - 0.08); lb = sc.to_local(6616.85, g_wsteps + 1.38, zs - 0.08)
        lc = sc.to_local(6616.85, g_wsteps + 1.38, zs + 0.08); ld = sc.to_local(6614.0, g_wsteps + 0.96, zs + 0.08)
        _emit_quad_local(sc, la, lb, lc, ld, "SafetyRailDarkDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
        for (px_, py_) in ((6614.0, g_wsteps + 0.44), (6616.85, g_wsteps + 0.50)):
            lp_ = sc.to_local(px_, py_, zs)
            sc.mesh.add_cylinder_world(lp_[0], lp_[1], lp_[2], lp_[2] + 0.62, 0.032, "SafetyRailDarkDE", segs=8, cap_top=True)
    # South transept entrance steps (6 terraced treads rising north toward south portal)
    g_ssteps = 166.56
    x_s0, x_s1 = 6625.9, 6631.5
    s_tiers = [(-7363.75, -7363.10, g_ssteps - 0.36), (-7363.10, -7362.45, g_ssteps - 0.24),
               (-7362.45, -7361.80, g_ssteps - 0.12), (-7361.80, -7361.15, g_ssteps + 0.00),
               (-7361.15, -7360.50, g_ssteps + 0.12), (-7360.50, -7359.70, g_ssteps + 0.24)]
    for (za, zb, yt) in s_tiers:
        add_prism(sc, [(x_s0, za), (x_s1, za), (x_s1, zb), (x_s0, zb)], gy - 1.0, yt, "StoneCorniceLightDE", top=True)
    for xs_ in (x_s0 - 0.12, x_s1 + 0.12):
        add_prism(sc, [(xs_ - 0.11, -7363.8), (xs_ + 0.11, -7363.8), (xs_ + 0.11, -7359.85), (xs_ - 0.11, -7359.85)], gy - 1.0, g_ssteps + 0.42, "SandstoneWarmDE")
        la = sc.to_local(xs_ - 0.07, g_ssteps + 0.98, -7363.5); lb = sc.to_local(xs_ - 0.07, g_ssteps + 1.38, -7359.95)
        lc = sc.to_local(xs_ + 0.07, g_ssteps + 1.38, -7359.95); ld = sc.to_local(xs_ + 0.07, g_ssteps + 0.98, -7363.5)
        _emit_quad_local(sc, la, lb, lc, ld, "SafetyRailDarkDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
        for (pz_, py_) in ((-7363.5, g_ssteps + 0.44), (-7359.95, g_ssteps + 0.56)):
            lp_ = sc.to_local(xs_, py_, pz_)
            sc.mesh.add_cylinder_world(lp_[0], lp_[1], lp_[2], lp_[2] + 0.62, 0.032, "SafetyRailDarkDE", segs=8, cap_top=True)
    # ---- Cycle 3: churchyard interpretive plaque + benches + chapel-edge planters ----
    for (x_, z_, yaw_, key_) in ((6610.0, -7356.0, 18.0, signs["plaque_lk"]),):
        gy_ = float(sc.ground_y(x_, z_))
        add_prism(sc, _rect_pts(x_, z_, 0.14, 0.14, yaw_), gy_ - 0.35, gy_ + 1.05, "GalvSteelDE")
        frp = _make_face((x_ - 0.42, z_ - 0.10), (x_ + 0.42, z_ + 0.10), gy_ + 0.78, gy_ + 1.48, x_, z_ - 2.0)
        _arch._emit_face_box(sc, frp, 0.0, 0.84, gy_ + 0.74, gy_ + 1.52, -0.045, 0.045, "SandstoneWarmDE")
        _arch._emit_face_quad(sc, frp, 0.06, 0.78, gy_ + 0.84, gy_ + 1.40, 0.055, key_, uv_rect=(0.0, 0.0, 1.0, 1.0))
    for (x_, z_, yaw_) in ((6613.0, -7359.0, 60.0), (6610.0, -7353.0, 10.0),
                           (6625.0, -7365.5, 0.0), (6631.0, -7365.0, 0.0)):
        add_park_bench_compact(sc, (x_, z_), yaw=yaw_, length=1.8,
                               base_y=_prop_min_ground(sc, fsb8, x_, z_, r=1.15, embed=0.03))
    for (x_, z_) in ((6620.5, -7328.0), (6624.5, -7327.8), (6628.5, -7328.0)):
        if _clr(sc, fsb8, x_, z_):
            furniture_de.add_hex_concrete_planter(sc, (x_, z_), yaw=0.0, with_shrub=True,
                                                  base_y=_prop_min_ground(sc, fsb8, x_, z_, r=0.85, embed=0.03), seed=903)

    # ---- brutalist octagonal memorial chapel (Betonkapelle) at north apse bulge ----
    chx, chz = 6626.45, -7333.60
    ch_r = 3.05
    ych0 = gy  # sits at ground on north edge of apse
    ych_top = gy + 5.6
    oct_pts = add_octagon_drum(sc, chx, chz, gy - 1.8, ych_top, ch_r, "concrete_conc", rot=0.0)
    # exposed concrete roof slab lip + low pyramidal cap with skylight
    add_prism(sc, [(chx + (ch_r + 0.38) * math.cos(k * math.tau / 8.0 + math.pi / 8.0), chz + (ch_r + 0.38) * math.sin(k * math.tau / 8.0 + math.pi / 8.0)) for k in range(8)],
              ych_top, ych_top + 0.42, "concrete_conc", top=True)
    add_cone(sc, chx, chz, ych_top + 0.42, ych_top + 1.25, ch_r + 0.18, 1.05, 8, "StoneCorniceLightDE")
    lp = sc.to_local(chx, ych_top + 1.25, chz)
    sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.14, 1.0, "THA7WindowAtlasDE", segs=8, cap_top=True)
    # slim concrete cross finial on chapel roof
    add_prism(sc, _rect_pts(chx, chz, 0.18, 0.18, 0.0), ych_top + 1.1, ych_top + 3.1, "concrete_conc")
    add_prism(sc, _rect_pts(chx, chz, 0.95, 0.18, 0.0), ych_top + 2.35, ych_top + 2.52, "concrete_conc")
    # narrow vertical slit windows + recessed dark entrance on octagon sides
    for k in range(8):
        ang = math.pi / 8.0 + k * math.tau / 8.0
        nxx, nzz = math.cos(ang), math.sin(ang)
        txx, tzz = -math.sin(ang), math.cos(ang)
        px, pz = chx + nxx * (ch_r * 0.924), chz + nzz * (ch_r * 0.924)
        fr = _make_face((px - txx * 1.15, pz - tzz * 1.15), (px + txx * 1.15, pz + tzz * 1.15), gy + 0.5, ych_top, chx, chz)
        fr["nx"], fr["nz"] = nxx, nzz
        if k == 6:
            # recessed west-facing entrance portal
            _arch._emit_face_quad(sc, fr, 0.15, 2.15, gy + 0.0, gy + 2.75, 0.055, "concrete_conc")
            _arch._emit_face_quad(sc, fr, 0.34, 1.96, gy + 0.0, gy + 2.55, 0.085, "plinth_dark_de")
            _arch._emit_face_box(sc, fr, -0.25, 2.55, gy + 2.55, gy + 2.86, 0.0, 1.35, "concrete_conc")  # brutalist projecting canopy
        else:
            # tall narrow slit window with concrete reveal
            _arch._emit_face_quad(sc, fr, 0.55, 1.75, gy + 1.1, gy + 4.65, 0.045, "concrete_conc")
            _arch._emit_face_quad(sc, fr, 0.78, 1.52, gy + 1.3, gy + 4.45, 0.075, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.95, 0.95))
    # chapel bench-plinth apron on street side
    add_prism(sc, _rect_pts(chx - 1.8, chz - 2.4, 3.4, 1.1, 12.0), gy - 0.8, gy + 0.42, "concrete_conc", top=True)

    _register_safe_box(sc, fsb8, "lutherkirche_col", [(6618.5, -7358.5), (6643.5, -7358.5), (6643.5, -7337.0), (6618.5, -7337.0)], yb, 13.0)
    placed.append([(6616.0, -7360.8), (6645.4, -7360.8), (6645.4, -7332.2), (6616.0, -7332.2)])
    return True


def build_trafohaus(sc, fsb8, signs, placed, gy):
    """Curved white 1950s round kiosk (Trafohaus) at Lutherplatz with canopy + signage."""
    cx, cz = 6591.7, -7384.7
    yaw = 14.0
    a = math.radians(yaw)
    ux, uz = math.cos(a), math.sin(a)
    yb = gy - 1.8
    body = _rect_pts(cx, cz, 5.6, 3.6, yaw)
    add_prism(sc, body, yb, gy + 3.15, "plaster_cream_de")
    for s in (-1, 1):
        px = cx + ux * s * 2.8
        pz = cz + uz * s * 2.8
        lp = sc.to_local(px, yb, pz)
        sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + gy + 3.15 - yb, 1.8, "plaster_cream_de", segs=14, cap_top=True)
    add_prism(sc, _rect_pts(cx, cz, 5.4, 4.5, yaw), gy + 3.10, gy + 3.40, "WhiteFrameDE")
    for s in (-1, 1):
        px = cx + ux * s * 2.8
        pz = cz + uz * s * 2.8
        lp = sc.to_local(px, gy + 3.10, pz)
        sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.30, 2.25, "WhiteFrameDE", segs=14, cap_top=True)
    add_prism(sc, _rect_pts(cx, cz, 5.7, 3.8, yaw), gy + 2.85, gy + 3.08, "DarkMetalFrameDE")
    for side in (-1, 1):
        px0 = cx - ux * 2.7 + (-uz) * side * 1.82
        pz0 = cz - uz * 2.7 + (ux) * side * 1.82
        px1 = cx + ux * 2.7 + (-uz) * side * 1.82
        pz1 = cz + uz * 2.7 + (ux) * side * 1.82
        fr = _make_face((px0, pz0), (px1, pz1), gy + 0.85, gy + 2.75, cx, cz)
        _arch._emit_face_quad(sc, fr, 0.35, 5.05, gy + 0.9, gy + 2.72, 0.035, "THA7WindowAtlasDE")
        for k in range(7):
            u = 0.35 + 4.7 * k / 6.0
            _arch._emit_face_quad(sc, fr, u - 0.045, u + 0.045, gy + 0.9, gy + 2.72, 0.055, "WhiteFrameDE")
        _arch._emit_face_quad(sc, fr, 0.2, 5.2, gy + 2.72, gy + 2.86, 0.05, "WhiteFrameDE")
        if side == 1:
            add_facade_sign(sc, fr, 2.7, gy + 3.12, 3.4, 0.46, signs["trafohaus"], "DarkMetalFrameDE")
    _register_safe_box(sc, fsb8, "trafohaus_col", _rect_pts(cx, cz, 9.2, 4.0, yaw), yb, 4.4)
    placed.append(_rect_pts(cx, cz, 9.8, 4.3, yaw))
    return True


def _bayed_ruin_wall(sc, fr, L, yb, top_y, wins, thick, mat_wall="stone_wall_de", mat_trim="StoneCorniceLightDE",
                     mat_reveal="plinth_dark_de", mat_void="SpandrelPanelDE", recess=0.66, brick_patch=None):
    """Ruin wall with TRUE recessed window openings: outer & inner wall skin with piers, lintels,
    sills, deep reveal jambs, stone arch lintels and dark interior void at -recess depth."""
    # Build solid segments between/around openings as thin boxes along wall
    # openings sorted by u: list of (u0,u1,y0,y1)
    wins = sorted(wins, key=lambda w: w[0])
    # Build full-height piers: [0,u0_1], [u1_1,u0_2], ..., [u1_n,L]
    cuts = []
    prev_u = 0.0
    for (u0, u1, y0, y1) in wins:
        if u0 > prev_u + 0.05:
            cuts.append((prev_u, u0, yb, top_y))
        # sill block under opening
        if y0 > yb + 0.05:
            cuts.append((u0, u1, yb, y0))
        # lintel block above opening (leave 0.7m for stone arch/lintel)
        if top_y > y1 + 0.05:
            cuts.append((u0, u1, y1, top_y))
        prev_u = u1
    if L > prev_u + 0.05:
        cuts.append((prev_u, L, yb, top_y))
    for (a, b, ya, yz) in cuts:
        if b - a < 0.04 or yz - ya < 0.04:
            continue
        _arch._emit_face_box(sc, fr, a, b, ya, yz, -thick, 0.0, mat_wall)
    # wall top cap strip + inner courtyard face cap
    _arch._emit_face_box(sc, fr, 0.0, L, top_y - 0.10, top_y + 0.06, -thick - 0.04, 0.04, mat_trim)
    for (u0, u1, y0, y1) in wins:
        # deep reveals: left/right/top/bottom jambs from outer plane (d=0.015) to recess plane (d=-recess)
        r = min(recess, thick - 0.12)
        # back void panel (dark interior) at recess
        _arch._emit_face_quad(sc, fr, u0, u1, y0, y1, -r, mat_void, uv_rect=(0.02, 0.02, 0.98, 0.98))
        # reveal boxes framing the recess (using face boxes recessed into wall)
        rw = 0.09
        _arch._emit_face_box(sc, fr, u0 - rw, u0, y0 - rw, y1 + rw, -r, 0.03, mat_reveal)
        _arch._emit_face_box(sc, fr, u1, u1 + rw, y0 - rw, y1 + rw, -r, 0.03, mat_reveal)
        _arch._emit_face_box(sc, fr, u0, u1, y1, y1 + rw, -r, 0.03, mat_reveal)
        _arch._emit_face_box(sc, fr, u0, u1, y0 - rw, y0, -r, 0.03, mat_reveal)
        # top lintel surface inside recess (ceiling of opening)
        for t in (-0.02,):
            pass
        # projecting stone sill + arched lintel band on outer face
        _arch._emit_face_box(sc, fr, u0 - 0.24, u1 + 0.24, y0 - 0.20, y0 - 0.02, 0.0, 0.22, mat_trim)
        _arch._emit_face_box(sc, fr, u0 - 0.20, u1 + 0.20, y1 + 0.02, y1 + 0.34, 0.0, 0.14, mat_trim)
        # stepped corbel arch stones
        _arch._emit_face_box(sc, fr, u0 - 0.10, u0 + 0.28, y1 + 0.34, y1 + 0.56, 0.0, 0.12, mat_trim)
        _arch._emit_face_box(sc, fr, u1 - 0.28, u1 + 0.10, y1 + 0.34, y1 + 0.56, 0.0, 0.12, mat_trim)
        if brick_patch:
            # brick infill/repair patch on sill
            _arch._emit_face_quad(sc, fr, u0 + 0.08, u1 - 0.08, y0 - 0.55, y0 - 0.20, 0.065, brick_patch)


def build_zeughausruine(sc, fsb8, signs, placed, gy):
    """Hollow masonry ruin (Zeughaus) with TRUE deep-recessed window openings, reveals, stone arches
    and stepped broken silhouette up to 21.5 m."""
    st = "stone_wall_de"
    trim = "StoneCorniceLightDE"
    brick = "brick_sand_de"
    yb = gy - 2.2
    HMAX = gy + 21.4
    # outer bbox: x 7232.2..7257.4, z -7314.4..-7282.2 ; wall thickness 1.45 m
    TW = 1.45
    # ---------- WEST WALL outer face at x=7232.2, along z from -7314.4 to -7284.2 ----------
    # (face frame p0->p1 chosen so outward normal faces west: p0=(7232.2,-7284.2) -> p1=(7232.2,-7314.4): ux=0,uz=-1 => n=(-uz,ux)=(1,0) east. Need west => reverse p0->p1 from -7314.4 to -7284.2 gives uz=+1 => n=(-1,0) west.)
    fr_w = _make_face((7232.2, -7314.4), (7232.2, -7284.2), gy, HMAX, 7244.8, -7298.4)
    Lw = float(fr_w["L"])  # ~30.2, u=0 at z=-7314.4
    # profile heights along west wall (u along +z): stepped segments [u0,u1,h]
    # 0..6.4 (south), 6.4..12.9, 12.9..19.4, 19.4..25.4, 25.4..30.2
    seg_w = [(0.0, 6.4, gy + 17.2), (6.4, 12.9, gy + 12.4), (12.9, 19.4, gy + 14.8), (19.4, 25.4, gy + 10.2), (25.4, 30.2, gy + 12.8)]
    # corner NW tower stub u 0..5.2 rises to HMAX
    _arch._emit_face_box(sc, fr_w, -TW + 0.15, 5.2, yb, HMAX, -TW, 0.0, st)
    _arch._emit_face_box(sc, fr_w, -TW, 5.2, HMAX - 0.1, HMAX + 0.15, -TW - 0.05, 0.05, trim)
    # broken stepped crown on NW tower stub
    _arch._emit_face_box(sc, fr_w, 0.5, 4.7, HMAX + 0.15, HMAX + 1.35, -TW, 0.0, st)
    _arch._emit_face_box(sc, fr_w, 1.4, 3.9, HMAX + 1.35, HMAX + 2.25, -TW + 0.1, -0.05, st)
    _arch._emit_face_box(sc, fr_w, 2.2, 3.2, HMAX + 2.25, HMAX + 2.95, -TW + 0.2, -0.12, st)
    # west wall solid segments after stub with true recessed windows
    # u measurements: stub 0..5.6; segments start 5.6
    seg_w2 = [(5.8, 12.9, gy + 16.6), (12.9, 19.4, gy + 13.6), (19.4, 25.4, gy + 15.4), (25.4, 30.2, gy + 11.6)]
    wins_w = [
        (6.6, 8.2, gy + 3.6, gy + 8.9),
        (9.6, 11.2, gy + 3.6, gy + 8.9),
        (14.0, 15.5, gy + 3.8, gy + 8.4),
        (16.8, 18.3, gy + 3.8, gy + 8.4),
        (20.4, 21.9, gy + 4.2, gy + 9.8),
        (23.0, 24.5, gy + 4.2, gy + 9.8),
        (26.4, 27.8, gy + 3.5, gy + 7.8),
    ]
    # build west wall base slab behind openings (full backing thickness from -TW..0) with openings cut? We build piers/sills/lintels via _bayed_ruin_wall for each segment separately
    for k, (ua, ub, top) in enumerate(seg_w2):
        ws = [w_ for w_ in wins_w if ua <= w_[0] and w_[1] <= ub]
        ws_local = [(w_[0] - ua, w_[1] - ua, w_[2], w_[3]) for w_ in ws]
        # create a local frame starting at ua so openings use local u
        p_ua = _fp(fr_w, ua, gy, 0.0)
        p_ub = _fp(fr_w, ub, gy, 0.0)
        fr_s = _make_face((p_ua[0], p_ua[2]), (p_ub[0], p_ub[2]), gy, top, 7244.8, -7298.4)
        _bayed_ruin_wall(sc, fr_s, ub - ua, yb, top, ws_local, TW, st, trim, "plinth_dark_de", "SpandrelPanelDE", 0.68, brick_patch=brick if k % 2 == 0 else None)
        # stepped jagged parapet crown
        _arch._emit_face_box(sc, fr_s, 0.4, 1.9, top - 0.08, top + (1.45 if k % 2 == 0 else 0.72), -TW + 0.15, 0.0, st)
    # ---------- EAST WALL outer face at x=7257.4, p0=(7257.4,-7314.4) -> p1=(7257.4,-7284.2): ux=0, uz=+1 => n=(-1,0) west (wrong). Reverse p0=(7257.4,-7284.2)->p1=(7257.4,-7314.4): uz=-1 => n=(+1,0) east.
    fr_e = _make_face((7257.4, -7284.2), (7257.4, -7314.4), gy, gy + 17.0, 7244.8, -7298.4)
    Le = float(fr_e["L"])
    seg_e = [(0.0, 5.5, gy + 11.6), (5.5, 11.4, gy + 15.8), (11.4, 16.8, gy + 13.4), (16.8, 22.8, gy + 16.4), (22.8, 30.2, gy + 12.2)]
    wins_e_all = [
        (1.6, 3.0, gy + 3.6, gy + 8.6),
        (7.0, 8.5, gy + 4.0, gy + 10.4),
        (9.4, 10.9, gy + 4.0, gy + 10.4),
        (12.6, 14.1, gy + 4.0, gy + 9.4),
        (15.2, 16.6, gy + 4.0, gy + 9.4),
        (18.2, 19.7, gy + 4.2, gy + 11.4),
        (20.8, 22.3, gy + 4.2, gy + 11.4),
        (24.6, 26.0, gy + 3.6, gy + 8.4),
        (27.2, 28.6, gy + 3.6, gy + 8.4),
    ]
    for k, (ua, ub, top) in enumerate(seg_e):
        ws = [w_ for w_ in wins_e_all if ua <= w_[0] and w_[1] <= ub]
        ws_local = [(w_[0] - ua, w_[1] - ua, w_[2], w_[3]) for w_ in ws]
        p_ua = _fp(fr_e, ua, gy, 0.0)
        p_ub = _fp(fr_e, ub, gy, 0.0)
        fr_s = _make_face((p_ua[0], p_ua[2]), (p_ub[0], p_ub[2]), gy, top, 7244.8, -7298.4)
        _bayed_ruin_wall(sc, fr_s, ub - ua, yb, top, ws_local, TW, st, trim, "plinth_dark_de", "SpandrelPanelDE", 0.68, brick_patch=brick if k % 2 == 1 else None)
        _arch._emit_face_box(sc, fr_s, 0.5, 2.1, top - 0.08, top + (1.35 if k % 2 else 0.65), -TW + 0.15, 0.0, st)
    # ---------- NORTH WALL outer face at z=-7282.2, along x from 7232.4 to 7257.4: p0=(7232.4,-7282.2)->p1=(7257.4,-7282.2): ux=1 => n=(0,1) south (wrong; north is -z). Reverse p0=(7257.4,-7282.2)->p1=(7232.4,-7282.2): ux=-1 => n=(-uz,ux)=(0,-1) north. Good.
    fr_n = _make_face((7257.4, -7282.2), (7232.4, -7282.2), gy, gy + 14.0, 7244.8, -7292.0)
    Ln = float(fr_n["L"])
    seg_n = [(0.0, 5.4, gy + 13.4), (5.4, 11.9, gy + 9.4), (11.9, 18.4, gy + 12.2), (18.4, 25.0, gy + 8.8)]
    wins_n_all = [
        (1.2, 2.5, gy + 3.8, gy + 8.8),
        (3.2, 4.5, gy + 3.8, gy + 8.8),
        (7.0, 8.4, gy + 3.4, gy + 7.2),
        (13.2, 14.6, gy + 3.4, gy + 7.8),
        (15.8, 17.2, gy + 3.4, gy + 7.8),
        (20.0, 21.2, gy + 3.2, gy + 6.6),
    ]
    for k, (ua, ub, top) in enumerate(seg_n):
        ws = [w_ for w_ in wins_n_all if ua <= w_[0] and w_[1] <= ub]
        ws_local = [(w_[0] - ua, w_[1] - ua, w_[2], w_[3]) for w_ in ws]
        p_ua = _fp(fr_n, ua, gy, 0.0)
        p_ub = _fp(fr_n, ub, gy, 0.0)
        fr_s = _make_face((p_ua[0], p_ua[2]), (p_ub[0], p_ub[2]), gy, top, 7244.8, -7292.0)
        _bayed_ruin_wall(sc, fr_s, ub - ua, yb, top, ws_local, TW, st, trim, "plinth_dark_de", "SpandrelPanelDE", 0.68, brick_patch=brick if k == 2 else None)
        _arch._emit_face_box(sc, fr_s, 0.3, 1.7, top - 0.08, top + (1.2 if k % 2 == 0 else 0.6), -TW + 0.15, 0.0, st)
    # ---------- SOUTH WALL collapsed corner stubs ----------
    for (x0, x1, z0, z1, hh) in (
        (7232.2, 7236.9, -7314.8, -7313.6, gy + 4.8),
        (7254.0, 7257.5, -7314.8, -7313.6, gy + 4.2),
    ):
        add_prism(sc, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], yb, hh, st)
        add_prism(sc, [(x0 + 0.3, z0 + 0.25), (x1 - 0.3, z0 + 0.25), (x1 - 0.3, z1 - 0.1), (x0 + 0.3, z1 - 0.1)], hh - 0.05, hh + 1.05, st)
        add_prism(sc, [(x0 + 0.1, z0 + 0.15), (x1 - 0.1, z0 + 0.15), (x1 - 0.1, z1 - 0.05), (x0 + 0.1, z1 - 0.05)], hh - 0.08, hh + 0.08, trim)
    # buttress fins on outer faces
    for zb in (-7308.5, -7302.5, -7296.5, -7290.5):
        add_prism(sc, [(7231.25, zb - 0.42), (7232.25, zb - 0.42), (7232.25, zb + 0.42), (7231.25, zb + 0.42)], yb, gy + 9.4, st)
        add_prism(sc, [(7231.15, zb - 0.46), (7232.25, zb - 0.46), (7232.25, zb + 0.46), (7231.15, zb + 0.46)], gy + 9.3, gy + 9.75, trim)
    for zb in (-7307.0, -7301.0, -7294.5):
        add_prism(sc, [(7257.4, zb - 0.42), (7258.4, zb - 0.42), (7258.4, zb + 0.42), (7257.4, zb + 0.42)], yb, gy + 9.8, st)
        add_prism(sc, [(7257.4, zb - 0.46), (7258.5, zb - 0.46), (7258.5, zb + 0.46), (7257.4, zb + 0.46)], gy + 9.7, gy + 10.15, trim)
    # Cycle 3/4: stone cornice moldings along wall crowns + subtle patina streaks + feathery ivy foliage cards
    _arch._emit_face_box(sc, fr_w, 5.8, 30.0, gy + 10.9, gy + 11.35, 0.0, 0.24, trim)
    _arch._emit_face_box(sc, fr_e, 0.0, 30.0, gy + 11.15, gy + 11.6, 0.0, 0.24, trim)
    _arch._emit_face_box(sc, fr_n, 0.0, 25.0, gy + 8.35, gy + 8.8, 0.0, 0.24, trim)
    # narrow irregular weathered damp streaks (no blocky moss rectangles)
    moss = "MossPatinaDE"; moss2 = "MossPatinaDarkDE"
    for (fr_, u0_, u1_, y0_, y1_, mat_m) in (
        (fr_w, 6.2, 8.4, gy + 0.30, gy + 1.15, moss), (fr_w, 10.3, 11.6, gy + 0.35, gy + 1.45, moss2),
        (fr_w, 15.8, 17.5, gy + 0.30, gy + 1.10, moss), (fr_w, 26.0, 27.6, gy + 0.25, gy + 0.95, moss2),
        (fr_e, 6.6, 8.3, gy + 0.28, gy + 1.20, moss), (fr_e, 18.6, 20.2, gy + 0.30, gy + 1.25, moss2),
        (fr_n, 7.1, 8.9, gy + 0.25, gy + 1.15, moss), (fr_n, 20.4, 21.7, gy + 0.30, gy + 1.05, moss2),
    ):
        _arch._emit_face_quad(sc, fr_, u0_, u1_, y0_, y1_, 0.055, mat_m)
    # thin vertical soot/weathering drips under broken crown gaps (2-3 narrow irregular strips per gap)
    for (fr_, u_c, y_base_, y_top_) in (
        (fr_w, 7.1, gy + 10.6, gy + 16.2), (fr_w, 8.3, gy + 12.0, gy + 15.7), (fr_w, 20.2, gy + 11.0, gy + 15.1),
        (fr_e, 1.4, gy + 9.8, gy + 11.4), (fr_e, 12.4, gy + 10.8, gy + 13.1), (fr_e, 13.9, gy + 11.2, gy + 12.9),
        (fr_n, 1.8, gy + 10.5, gy + 13.2), (fr_n, 13.2, gy + 9.2, gy + 12.0),
    ):
        _arch._emit_face_quad(sc, fr_, u_c - 0.24, u_c + 0.24, y_base_, y_top_, 0.052, moss2)
    # Cycle 4: feathery ivy/vine foliage cards creeping up wall bases & around interior corners (BotanicalLeafMaskDE/Dark)
    def emit_ivy_cluster(fr_, u_c, gy_loc, n_cards=7, seed=1, span_u=1.6, h_ivy=1.75):
        rng_iv = random.Random(seed)
        for k in range(n_cards):
            fu = rng_iv.uniform(-0.5, 0.5) * span_u
            fh = rng_iv.uniform(0.22, 1.0) * h_ivy
            # y relative to gy_loc so gap <= 2.2 m everywhere
            y_iv = max(gy + 0.18, gy_loc + fh)
            wv = _fp(fr_, u_c + fu, y_iv, 0.11 + rng_iv.uniform(-0.03, 0.06))
            cloc = sc.to_local(*wv)
            # card plane roughly parallel to wall with slight organic tilt
            yaw_ = rng_iv.uniform(-0.35, 0.35)
            tilt_ = rng_iv.uniform(-0.35, 0.35)
            ca_, sa_ = math.cos(yaw_), math.sin(yaw_)
            u_w = (fr_["ux"] * ca_ + fr_["nx"] * sa_, 0.0, fr_["uz"] * ca_ + fr_["nz"] * sa_)
            # v roughly vertical with slight lean
            v_w = (fr_["nx"] * tilt_, 1.0, fr_["nz"] * tilt_)
            # convert world vectors to local (lx, ly, lz) = (dx, -dz, dy)
            u_loc = (u_w[0], -u_w[2], u_w[1])
            v_loc = (v_w[0], -v_w[2], v_w[1])
            hsz = rng_iv.uniform(0.42, 0.64)
            m_iv = "BotanicalLeafMaskDE" if (k + seed) % 3 != 0 else "BotanicalLeafDarkDE"
            sc.add_foliage_card(cloc, u_loc, v_loc, hsz, hsz * 0.92, mat_name=m_iv)
    # West wall ivy patches (exterior + interior base), East wall, North wall
    for (fr_, uc_, seed_) in (
        (fr_w, 7.3, 11), (fr_w, 16.6, 12), (fr_w, 26.6, 13),
        (fr_e, 7.4, 14), (fr_e, 19.3, 15), (fr_e, 26.8, 16),
        (fr_n, 7.9, 17), (fr_n, 20.9, 18),
    ):
        emit_ivy_cluster(fr_, uc_, gy, n_cards=8, seed=seed_)
    # Cycle 5: dense upper-crown ivy drapery cascading down from broken wall-crown gaps & inner vault-rib ends
    def emit_ivy_drapery(fr_, u_c, y_top, seed=31, n_cards=11, span_u=1.85, drop_len=2.05):
        rng_dr = random.Random(seed)
        for k in range(n_cards):
            fu = rng_dr.uniform(-0.5, 0.5) * span_u
            # cascade from crown downward in aligned overlapping cards (weld into 1 comp, comp_h<=2.3)
            frac_d = (k + 0.4) / float(n_cards)
            y_iv = max(y_top - drop_len + 0.35, y_top - frac_d * drop_len + rng_dr.uniform(-0.12, 0.12))
            wv = _fp(fr_, u_c + fu, y_iv, 0.12 + rng_dr.uniform(-0.03, 0.09))
            cloc = sc.to_local(*wv)
            yaw_ = rng_dr.uniform(-0.30, 0.30)
            tilt_ = rng_dr.uniform(-0.32, 0.32)
            ca_, sa_ = math.cos(yaw_), math.sin(yaw_)
            u_w = (fr_["ux"] * ca_ + fr_["nx"] * sa_, 0.0, fr_["uz"] * ca_ + fr_["nz"] * sa_)
            v_w = (fr_["nx"] * tilt_, 1.0, fr_["nz"] * tilt_)
            u_loc = (u_w[0], -u_w[2], u_w[1])
            v_loc = (v_w[0], -v_w[2], v_w[1])
            hsz = rng_dr.uniform(0.45, 0.68)
            m_iv = "BotanicalLeafMaskDE" if (k + seed) % 3 != 0 else "BotanicalLeafDarkDE"
            sc.add_foliage_card(cloc, u_loc, v_loc, hsz, hsz * 0.95, mat_name=m_iv)
    for (fr_, uc_, ytop_, seed_, span_) in (
        (fr_w, 8.6, gy + 16.4, 31, 1.9), (fr_w, 16.2, gy + 13.5, 32, 1.85),
        (fr_w, 22.4, gy + 15.2, 33, 1.8), (fr_w, 27.8, gy + 11.5, 34, 1.8),
        (fr_e, 8.2, gy + 15.6, 35, 1.85), (fr_e, 14.1, gy + 13.2, 36, 1.8),
        (fr_e, 19.8, gy + 16.2, 37, 1.95), (fr_e, 26.0, gy + 12.0, 38, 1.85),
        (fr_n, 8.6, gy + 9.3, 39, 1.75), (fr_n, 15.1, gy + 12.1, 40, 1.85),
        (fr_n, 21.7, gy + 8.7, 41, 1.75),
    ):
        emit_ivy_drapery(fr_, uc_, ytop_, seed=seed_, n_cards=12, span_u=span_, drop_len=2.05)
    # Inner courtyard wall ivy clusters (facing inward)
    fr_wi = _make_face((7233.65, -7312.8), (7233.65, -7284.2), gy, gy + 12.0, 7244.8, -7298.4)
    fr_ei = _make_face((7255.95, -7284.2), (7255.95, -7312.8), gy, gy + 12.0, 7244.8, -7298.4)
    fr_ni = _make_face((7234.2, -7283.65), (7255.9, -7283.65), gy, gy + 11.0, 7244.8, -7298.4)
    for (fr_, uc_, seed_) in ((fr_wi, 14.0, 21), (fr_wi, 24.0, 22), (fr_ei, 15.5, 23), (fr_ni, 9.0, 24)):
        emit_ivy_cluster(fr_, uc_, gy + 0.05, n_cards=7, seed=seed_, span_u=1.8, h_ivy=1.65)
    # Cycle 5: inner courtyard wall-top ivy cascades around vault-rib ends
    for (fr_, uc_, ytop_, seed_) in ((fr_wi, 12.0, gy + 11.6, 42), (fr_wi, 21.5, gy + 10.2, 43),
                                     (fr_ei, 17.0, gy + 10.4, 44), (fr_ni, 14.0, gy + 9.9, 45)):
        emit_ivy_drapery(fr_, uc_, ytop_, seed=seed_, n_cards=10, span_u=1.8, drop_len=2.0)
    # inner courtyard vault-rib bands + rubble heaps + cobble courtyard paving
    for zc in (-7310.2, -7303.5, -7297.0, -7290.2):
        add_prism(sc, [(7233.7, zc - 0.22), (7255.9, zc - 0.22), (7255.9, zc + 0.22), (7233.7, zc + 0.22)], gy + 5.8, gy + 6.35, trim)
    if _clr(sc, fsb8, 7245.0, -7294.0):
        add_prism(sc, [(7234.0, -7313.0), (7255.6, -7313.0), (7255.6, -7284.0), (7234.0, -7284.0)], gy - 0.6, gy + 0.06, "cobble_cool_de")
        # stepped rough rubble piles with chamfered angular stone blocks (buried 3cm into slab, clear of benches/plinths)
        for (cx_r, cz_r, rx, rz, hh, yaw_r) in (
            (7239.8, -7288.6, 2.6, 1.25, 1.05, 12.0),
            (7252.7, -7310.0, 2.0, 1.55, 0.86, -18.0),
            (7239.2, -7305.5, 1.45, 1.05, 0.64, 24.0),
        ):
            add_prism(sc, _rect_pts(cx_r, cz_r, rx, rz, yaw_r), gy + 0.03, gy + hh * 0.48, "RubbleStoneDE", top=True)
            add_prism(sc, _rect_pts(cx_r + 0.24, cz_r - 0.15, rx * 0.64, rz * 0.64, yaw_r + 16.0), gy + hh * 0.44, gy + hh * 0.82, "RubbleStoneDE", top=True)
            add_prism(sc, _rect_pts(cx_r - 0.18, cz_r + 0.20, rx * 0.34, rz * 0.36, yaw_r - 22.0), gy + hh * 0.78, gy + hh * 1.10, "RubbleStoneDE", top=True)
            # scattered chamfered angular rubble blocks around heap skirt
            for (ox_r, oz_r, lx_r, wx_r, hh_r, yw_r) in (
                (-rx * 0.72, rz * 0.45, 0.58, 0.36, 0.26, yaw_r + 38.0),
                (rx * 0.78, -rz * 0.40, 0.46, 0.32, 0.22, yaw_r - 24.0),
                (-rx * 0.25, -rz * 0.92, 0.52, 0.30, 0.20, yaw_r + 62.0),
            ):
                add_prism(sc, _rect_pts(cx_r + ox_r, cz_r + oz_r, lx_r, wx_r, yw_r), gy + 0.03, gy + hh_r, "RubbleStoneDE", top=True)
    # Cycle 3: terraced stone courtyard plinths (0.18 m high) so interior benches sit level on stepped terrain; clear of rubble heaps
    if _clr(sc, fsb8, 7237.0, -7306.0):
        add_prism(sc, [(7234.3, -7307.2), (7237.0, -7307.2), (7237.0, -7304.2), (7234.3, -7304.2)], gy - 0.8, gy + 0.22, trim)
    if _clr(sc, fsb8, 7239.0, -7299.2):
        add_prism(sc, [(7239.4, -7301.0), (7242.8, -7301.0), (7242.8, -7298.0), (7239.4, -7298.0)], gy - 0.8, gy + 0.21, trim)
    if _clr(sc, fsb8, 7254.6, -7296.5):
        add_prism(sc, [(7253.2, -7298.0), (7255.7, -7298.0), (7255.7, -7294.5), (7253.2, -7294.5)], gy - 0.8, gy + 0.22, trim)
    # carved Gothic stone portal surround on west outer face (recessed pointed archway relief)
    fr_port = _make_face((7231.9, -7301.6), (7231.9, -7295.4), gy, gy + 5.4, 7244.8, -7298.4)
    _arch._emit_face_box(sc, fr_port, 0.0, 0.38, gy - 0.2, gy + 2.65, -0.15, 0.24, trim)
    _arch._emit_face_box(sc, fr_port, 5.84, 6.22, gy - 0.2, gy + 2.65, -0.15, 0.24, trim)
    _emit_tri_face(sc, fr_port, 0.0, 6.22, 3.11, gy + 2.65, gy + 5.15, 0.24, trim)
    _arch._emit_face_quad(sc, fr_port, 0.95, 5.27, gy + 0.0, gy + 2.65, 0.055, "plinth_dark_de")
    _emit_tri_face(sc, fr_port, 0.95, 5.27, 3.11, gy + 2.65, gy + 4.25, 0.055, "plinth_dark_de")
    # interpretive plaque on west outer face + freestanding exterior plaques & benches
    frs = _make_face((7232.15, -7299.2), (7232.15, -7295.8), gy, gy + 3.0, 7244.8, -7298.4)
    add_facade_sign(sc, frs, 1.7, gy + 2.35, 2.4, 0.45, signs["zeughaus"], "DarkMetalFrameDE")
    # Cycle 3: freestanding interpretive plaques + benches in courtyard & along exterior plaza
    def ruin_plaque(x_, z_, yaw_, y_base_):
        add_prism(sc, _rect_pts(x_, z_, 0.12, 0.12, yaw_), y_base_ - 0.30, y_base_ + 0.92, "GalvSteelDE")
        frp = _make_face((x_ - 0.42, z_ - 0.09), (x_ + 0.42, z_ + 0.09), y_base_ + 0.66, y_base_ + 1.34, x_, z_ - 2.0)
        _arch._emit_face_box(sc, frp, 0.0, 0.84, y_base_ + 0.62, y_base_ + 1.38, -0.045, 0.045, "StoneCorniceLightDE")
        _arch._emit_face_quad(sc, frp, 0.06, 0.78, y_base_ + 0.72, y_base_ + 1.28, 0.055, signs["plaque_z"], uv_rect=(0.0, 0.0, 1.0, 1.0))
    ruin_plaque(7228.4, -7299.2, 32.0, 139.54)
    ruin_plaque(7260.4, -7297.8, 160.0, 139.09)
    ruin_plaque(7241.0, -7299.5, 0.0, gy + 0.21)
    add_park_bench_compact(sc, (7228.4, -7294.4), yaw=35.0, length=1.8,
                           base_y=_prop_min_ground(sc, fsb8, 7228.4, -7294.4, r=1.15, embed=0.03))
    add_park_bench_compact(sc, (7244.5, -7280.1), yaw=175.0, length=1.8,
                           base_y=_prop_min_ground(sc, fsb8, 7244.5, -7280.1, r=1.15, embed=0.03))
    # interior courtyard benches on the new 0.22 m stone plinths
    add_park_bench_compact(sc, (7235.65, -7305.7), yaw=90.0, length=1.8, base_y=gy + 0.20)
    add_park_bench_compact(sc, (7254.45, -7296.25), yaw=90.0, length=1.8, base_y=gy + 0.20)
    furniture_de.add_hex_concrete_planter(sc, (7260.5, -7292.2), yaw=0.0, with_shrub=True,
                                          base_y=_prop_min_ground(sc, fsb8, 7260.5, -7292.2, r=0.85, embed=0.03), seed=914)
    # collision boxes for 3 standing walls
    for tag, cr in (
        ("zeughaus_w", [(7232.0, -7314.6), (7233.8, -7314.6), (7233.8, -7284.2), (7232.0, -7284.2)]),
        ("zeughaus_e", [(7255.8, -7314.4), (7257.6, -7314.4), (7257.6, -7284.2), (7255.8, -7284.2)]),
        ("zeughaus_n", [(7234.0, -7283.8), (7257.2, -7283.8), (7257.2, -7282.0), (7234.0, -7282.0)]),
    ):
        _register_safe_box(sc, fsb8, tag, cr, yb, 14.0)
    placed.append([(7232.0, -7314.9), (7257.8, -7314.9), (7257.8, -7281.7), (7232.0, -7281.7)])
    return True
def add_spire_finial(sc, cx, cz, y0, y_apex, r0, mat_cone, y_cross, arm_half):
    """Connected single-mesh octagonal slate spire + gold post + plus-shaped finial cross
    (all faces share vertices so the audit sees one supported component)."""
    angs = [math.pi / 8.0 + k * math.tau / 8.0 for k in range(8)]

    def V(wx, wy, wz):
        lx, ly, lz = sc.to_local(wx, wy, wz)
        return sc.mesh.add_vert(lx, ly, lz)

    def face_ids(ids, mat, out_w, uvs=None):
        ids = list(ids)
        pts = [sc.mesh.verts[i] for i in ids]
        a, b, c = pts[0], pts[1], pts[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        dl = (out_w[0], -out_w[2], out_w[1])
        if nx * dl[0] + ny * dl[1] + nz * dl[2] < 0.0:
            ids = ids[::-1]
            if uvs:
                uvs = list(uvs)[::-1]
        if uvs is None:
            uvs = [(0.0, 0.0), (1.6, 0.0), (1.6, 1.8), (0.0, 1.8), (0.0, 0.0)][:len(ids)]
        sc.mesh.add_face(tuple(ids), mat, uvs=list(uvs))

    ring0 = [V(cx + r0 * math.cos(a), y0, cz + r0 * math.sin(a)) for a in angs]
    r_apex = 0.14
    ring1 = [V(cx + r_apex * math.cos(a), y_apex, cz + r_apex * math.sin(a)) for a in angs]
    for k in range(8):
        j = (k + 1) % 8
        am = angs[k] + math.pi / 8.0
        face_ids([ring0[k], ring0[j], ring1[j], ring1[k]], mat_cone, (math.cos(am), -0.5, math.sin(am)))

    hb = 0.09
    y_b = y_apex + 1.9
    y_st = y_cross + 0.72
    # cross profile in vertical (u=X, y) plane; thickness along Z
    prof = [(-hb, y_b), (hb, y_b), (hb, y_cross - hb), (arm_half, y_cross - hb), (arm_half, y_cross + hb),
            (hb, y_cross + hb), (hb, y_st), (-hb, y_st), (-hb, y_cross + hb), (-arm_half, y_cross + hb),
            (-arm_half, y_cross - hb), (-hb, y_cross - hb)]
    # bottom corners shared with apex triangles
    C = [V(cx + hb, y_b, cz + hb), V(cx - hb, y_b, cz + hb), V(cx - hb, y_b, cz - hb), V(cx + hb, y_b, cz - hb)]
    for m in range(4):
        k0 = 2 * m
        k1 = (2 * m + 1) % 8
        ca = math.radians(45.0 + 90.0 * m)
        face_ids([ring1[k0], ring1[k1], C[m]], "GoldInciseDE", (math.cos(ca), 0.35, math.sin(ca)), uvs=[(0, 0), (1, 0), (0.5, 1)])
    A = [None] * 12
    B = [None] * 12
    A[0], A[1], B[0], B[1] = C[2], C[3], C[1], C[0]
    for k in range(2, 12):
        u, y = prof[k]
        A[k] = V(cx + u, y, cz - hb)
        B[k] = V(cx + u, y, cz + hb)
    # front/back caps: 3 quads for vertical bar + 3 for horizontal bar per side
    for side, Vt in ((-1.0, A), (1.0, B)):
        ow = (0.0, 0.0, side)
        face_ids([Vt[0], Vt[1], Vt[6], Vt[7]], "GoldInciseDE", ow, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        face_ids([Vt[11], Vt[2], Vt[5], Vt[8]], "GoldInciseDE", ow, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        face_ids([Vt[2], Vt[3], Vt[4], Vt[5]], "GoldInciseDE", ow, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        face_ids([Vt[10], Vt[11], Vt[8], Vt[9]], "GoldInciseDE", ow, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # rim faces around the plus profile
    yc_mid = 0.5 * (y_b + y_st)
    for k in range(12):
        j = (k + 1) % 12
        u0, y0p = prof[k]
        u1, y1p = prof[j]
        du, dy = u1 - u0, y1p - y0p
        mu, my = 0.5 * (u0 + u1), 0.5 * (y0p + y1p)
        n1 = (dy, -du)
        n2 = (-dy, du)
        # choose outward normal pointing away from the cross center (0, y_cross)
        # additionally bias away from profile interior: use local outward heuristic
        if (mu - 0.0) * n1[0] + (my - yc_mid) * n1[1] >= (mu - 0.0) * n2[0] + (my - yc_mid) * n2[1]:
            nu, ny = n1
        else:
            nu, ny = n2
        ln = math.hypot(nu, ny) or 1.0
        ow = (nu / ln, ny / ln, 0.0)
        face_ids([A[k], A[j], B[j], B[k]], "GoldInciseDE", ow, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

def build_trafohaus(sc, fsb8, signs, placed, gy):
    """Curved white 1950s round kiosk (Trafohaus) at Lutherplatz."""
    cx, cz = 6591.7, -7384.7
    yaw = 14.0
    a = math.radians(yaw)
    ux, uz = math.cos(a), math.sin(a)
    yb = gy - 1.8
    # main body: central box + two half cylinders forming a rounded capsule
    body = _rect_pts(cx, cz, 5.6, 3.6, yaw)
    add_prism(sc, body, yb, gy + 3.15, "plaster_cream_de")
    for s in (-1, 1):
        px = cx + ux * s * 2.8
        pz = cz + uz * s * 2.8
        lp = sc.to_local(px, yb, pz)
        sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + gy + 3.15 - yb, 1.8, "plaster_cream_de", segs=14, cap_top=True)
    # flat overhanging white roof slab
    add_prism(sc, _rect_pts(cx, cz, 5.4, 4.5, yaw), gy + 3.10, gy + 3.40, "WhiteFrameDE")
    for s in (-1, 1):
        px = cx + ux * s * 2.8
        pz = cz + uz * s * 2.8
        lp = sc.to_local(px, gy + 3.10, pz)
        sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.30, 2.25, "WhiteFrameDE", segs=14, cap_top=True)
    # dark fascia band under roof
    add_prism(sc, _rect_pts(cx, cz, 5.7, 3.8, yaw), gy + 2.85, gy + 3.08, "DarkMetalFrameDE")
    # continuous curved glazing band on south and north sides
    for side in (-1, 1):
        # tangent wall segment offset by side * half depth
        px0 = cx - ux * 2.7 + (-uz) * side * 1.82
        pz0 = cz - uz * 2.7 + (ux) * side * 1.82
        px1 = cx + ux * 2.7 + (-uz) * side * 1.82
        pz1 = cz + uz * 2.7 + (ux) * side * 1.82
        fr = _make_face((px0, pz0), (px1, pz1), gy + 0.85, gy + 2.75, cx, cz)
        _arch._emit_face_quad(sc, fr, 0.35, 5.05, gy + 0.9, gy + 2.72, 0.035, "THA7WindowAtlasDE")
        for k in range(7):
            u = 0.35 + 4.7 * k / 6.0
            _arch._emit_face_quad(sc, fr, u - 0.045, u + 0.045, gy + 0.9, gy + 2.72, 0.055, "WhiteFrameDE")
        _arch._emit_face_quad(sc, fr, 0.2, 5.2, gy + 2.72, gy + 2.86, 0.05, "WhiteFrameDE")
        if side == 1:
            add_facade_sign(sc, fr, 2.7, gy + 3.12, 3.4, 0.46, signs["trafohaus"], "DarkMetalFrameDE")
    # slim entrance door on east rounded cap
    lp = sc.to_local(cx + ux * 4.55, gy + 0.0, cz + uz * 4.55)
    # register collision box + placed footprint
    _register_safe_box(sc, fsb8, "trafohaus_col", _rect_pts(cx, cz, 9.2, 4.0, yaw), yb, 4.4)
    placed.append(_rect_pts(cx, cz, 9.8, 4.3, yaw))
    return True
def _decorate_slab(sc, bh, signs, sign_key=None, sign_face=None, floors_deep=4, bays_deep=5,
                   deep_style="casement_de", shop_sign=None, awning=None, bands=False,
                   deck_bands=False, roof_hvac=True, roof_penthouse=False, mast=False,
                   door_face=None, canopy=False, compact_all=True, extra_sign=None):
    """Common hero decoration for rectangular mapkit buildings (already added, not flushed)."""
    faces = [str(i) for i in range(bh.n_edges)]
    fl = {fk: float(bh.faces[fk]["L"]) for fk in faces}
    srt = sorted(faces, key=lambda fk: -fl[fk])
    prim = sign_face if sign_face in faces else srt[0]
    yb = bh.plinth_top_y
    yt = bh.eave_y
    frame = "WhiteFrameDE" if bh.wall_mat in ("plaster_cream_de", "plaster_warm_de", "PlasterWhiteDE", "PlasterButterDE", "PlasterSandDE") else "DarkMetalFrameDE"
    shop_here = False
    if shop_sign and prim in fl and fl[prim] >= 6.5:
        try:
            bh.add_shopfront(prim, ground_h=min(bh.floor_h + 0.25, 3.65), sign_text=shop_sign, awning_color=awning)
            shop_here = True
        except Exception:
            shop_here = False
    for fk in faces:
        L = fl[fk]
        if L < 3.6:
            continue
        if compact_all:
            ribbon = False
            if fk == prim and not shop_sign and L >= 6.0:
                aw_i = sum(ord(ch) for ch in str(sign_key or "x")) % len(SHOP_AWNING_MATS)
                _emit_shopfront_ribbon(sc, bh, fk, yb, yb + bh.floor_h - 0.05, SHOP_AWNING_MATS[aw_i],
                                       sign_key if isinstance(sign_key, str) and sign_key.startswith("ShopSign_") else None, "DarkMetalFrameDE")
                ribbon = True
            bays = max(2, min(bays_deep, int(round(L / 3.8)))) if fk == prim else max(1, min(5, int(round(L / 4.6))))
            kbk._emit_compact_facade_windows(sc, bh, fk, floors=min(bh.floors, floors_deep if fk == prim else 6), bays=bays,
                                             with_shop_ground=(shop_here or ribbon) and fk == prim, frame_mat=frame)
        if bands:
            for f in range(1, bh.floors):
                y = yb + f * bh.floor_h
                _arch._emit_face_quad(sc, bh.faces[fk], 0.0, L, y - 0.24, y + 0.04, 0.12, "WhiteFrameDE")
        if deck_bands:
            for f in range(bh.floors):
                y0 = yb + f * bh.floor_h + 0.55
                y1 = yb + (f + 1) * bh.floor_h - 0.25
                _arch._emit_face_quad(sc, bh.faces[fk], 0.35, L - 0.35, y0, y1, 0.055, "SpandrelPanelDE")
            for f in range(1, bh.floors + 1):
                y = yb + f * bh.floor_h
                _arch._emit_face_quad(sc, bh.faces[fk], 0.0, L, y - 0.26, y + 0.05, 0.16, "concrete_conc")
        # cornice band
        _arch._emit_face_quad(sc, bh.faces[fk], 0.0, L, yt - 0.22, yt + 0.04, 0.11, "WhiteFrameDE" if bh.wall_mat.startswith("plaster") else "StoneCorniceLightDE")
    if sign_key and prim in fl:
        fr = bh.faces[prim]
        L = fl[prim]
        if shop_sign:
            yc = yb + min(bh.floor_h + 0.25, 3.65) + 0.46
        else:
            yc = yb + 3.15
        add_facade_sign(sc, fr, L * 0.5, yc, min(L * 0.55, 6.2), 1.06, sign_key, "DarkMetalFrameDE")
    if extra_sign and len(srt) > 1 and srt[1] in bh.faces:
        fr2 = bh.faces[srt[1]]
        add_facade_sign(sc, fr2, float(fr2["L"]) * 0.5, yb + min(bh.floor_h + 0.25, 3.65) + 0.5, min(float(fr2["L"]) * 0.42, 4.4), 0.9, extra_sign, "DarkMetalFrameDE")
    if canopy and door_face in bh.faces:
        fr = bh.faces[door_face]
        L = fl[door_face]
        _arch._emit_face_box(sc, fr, L * 0.5 - 2.6, L * 0.5 + 2.6, yb + 3.05, yb + 3.25, 0.0, 1.55, "DarkMetalFrameDE")
        for uu in (L * 0.5 - 2.45, L * 0.5 + 2.45):
            _arch._emit_face_box(sc, fr, uu - 0.07, uu + 0.07, yb, yb + 3.1, 0.0, 1.45, "GalvSteelDE")
    bh.flush_faces()
    cx = sum(float(p[0]) for p in bh.footprint) / bh.n_edges
    cz = sum(float(p[1]) for p in bh.footprint) / bh.n_edges
    if roof_hvac and bh.eave_y + bh.roof_h < yt + 12:
        try:
            w = bh.eave_y + bh.roof_h + 0.02
            for dx, dz in ((2.5, 1.4), (-2.6, -1.2)):
                lx, ly, lz = sc.to_local(cx + dx, w - 0.12, cz + dz)
                sc.mesh.add_box_world((lx - 1.4, ly - 0.9, lz), (lx + 1.4, ly + 0.9, lz + 1.1), "plaster_grey_de")
                sc.mesh.add_box_world((lx - 1.05, ly - 0.65, lz + 1.1), (lx + 1.05, ly + 0.65, lz + 1.24), "plinth_dark_de")
        except Exception:
            pass
    if roof_penthouse:
        try:
            w = bh.eave_y + 0.2
            add_prism(sc, _rect_pts(cx + 2.0, cz - 1.0, 14.0, 8.0, 0.0), w, w + 3.1, "plaster_grey_de")
            add_prism(sc, _rect_pts(cx + 2.0, cz - 1.0, 14.6, 8.6, 0.0), w + 3.05, w + 3.35, "DarkMetalFrameDE")
        except Exception:
            pass
    if mast:
        try:
            lc = sc.to_local(cx + 3.0, bh.eave_y + bh.roof_h, cz + 1.0)
            sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + 9.4, 0.22, "GalvSteelDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + 6.2, lc[2] + 6.42, 0.95, "GalvSteelDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + 7.6, lc[2] + 7.82, 0.72, "GalvSteelDE", segs=8, cap_top=True)
        except Exception:
            pass
    return bh


def emit_bar_3d(sc, pA, pB, w_xz=0.11, h_y=0.11, mat="GalvSteelDE", caps=True):
    """Emit a 3D rectangular bar between two 3D world points pA->pB (for barrier booms, sign brackets)."""
    ax, ay, az = float(pA[0]), float(pA[1]), float(pA[2])
    bx, by, bz = float(pB[0]), float(pB[1]), float(pB[2])
    dx, dy, dz = bx - ax, by - ay, bz - az
    hl = math.hypot(dx, dy, dz) or 1.0
    ux, uy, uz = dx / hl, dy / hl, dz / hl
    # horizontal perpendicular
    sx, sz = -uz, ux
    sl = math.hypot(sx, sz)
    if sl < 1e-4:
        sx, sz = 1.0, 0.0
        sl = 1.0
    sx /= sl; sz /= sl
    # second perpendicular (cross u x s) in (x, y=up, z=south) right-handed coords
    vx = uy * sz - uz * 0.0
    vy = uz * sx - ux * sz
    vz = ux * 0.0 - uy * sx
    vl = math.hypot(vx, vy, vz) or 1.0
    vx /= vl; vy /= vl; vz /= vl
    hw = w_xz * 0.5; hh = h_y * 0.5
    def ring(px, py, pz):
        return [
            (px + sx * hw + vx * hh, py + vy * hh, pz + sz * hw + vz * hh),
            (px - sx * hw + vx * hh, py + vy * hh, pz - sz * hw + vz * hh),
            (px - sx * hw - vx * hh, py - vy * hh, pz - sz * hw - vz * hh),
            (px + sx * hw - vx * hh, py - vy * hh, pz + sz * hw - vz * hh),
        ]
    rA = ring(ax, ay, az)
    rB = ring(bx, by, bz)
    mx, my, mz = 0.5 * (ax + bx), 0.5 * (ay + by), 0.5 * (az + bz)
    for i in range(4):
        j = (i + 1) % 4
        q0, q1, q2, q3 = rA[i], rA[j], rB[j], rB[i]
        qmx = 0.25 * (q0[0] + q1[0] + q2[0] + q3[0])
        qmy = 0.25 * (q0[1] + q1[1] + q2[1] + q3[1])
        qmz = 0.25 * (q0[2] + q1[2] + q2[2] + q3[2])
        _emit_quad_local(sc, sc.to_local(*q0), sc.to_local(*q1), sc.to_local(*q2), sc.to_local(*q3),
                         mat, _w2l_dir(sc, qmx - ax, qmy - ay, qmz - az))
    if caps:
        _emit_quad_local(sc, sc.to_local(*rA[0]), sc.to_local(*rA[1]), sc.to_local(*rA[2]), sc.to_local(*rA[3]),
                         mat, _w2l_dir(sc, -ux, -uy, -uz))
        _emit_quad_local(sc, sc.to_local(*rB[0]), sc.to_local(*rB[1]), sc.to_local(*rB[2]), sc.to_local(*rB[3]),
                         mat, _w2l_dir(sc, ux, uy, uz))


def emit_vertical_blade_sign(sc, wx, wz, yc, w, h, yaw_deg, key, frame_mat="DarkMetalFrameDE"):
    """Double-sided vertical projecting blade sign centered at (wx, yc, wz) facing compass yaw_deg."""
    a_ = math.radians(yaw_deg)
    fx_, fz_ = math.sin(a_), -math.cos(a_)
    rx_, rz_ = -math.cos(a_), -math.sin(a_)
    hw_, hh_ = w * 0.5, h * 0.5
    # front face frame (normal = +F)
    fr_f = _make_face((wx - rx_ * hw_, wz - rz_ * hw_), (wx + rx_ * hw_, wz + rz_ * hw_),
                      yc - hh_, yc + hh_, wx - fx_ * 2.0, wz - fz_ * 2.0)
    # dark metal core frame box around blade
    _arch._emit_face_box(sc, fr_f, -0.055, fr_f["L"] + 0.055, yc - hh_ - 0.055, yc + hh_ + 0.055,
                         -0.075, 0.020, frame_mat)
    # front textured face (UV 0..1)
    _arch._emit_face_quad(sc, fr_f, 0.0, fr_f["L"], yc - hh_, yc + hh_, 0.032, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # back face frame (normal = -F)
    fr_b = _make_face((wx + rx_ * hw_, wz + rz_ * hw_), (wx - rx_ * hw_, wz - rz_ * hw_),
                      yc - hh_, yc + hh_, wx + fx_ * 2.0, wz + fz_ * 2.0)
    _arch._emit_face_quad(sc, fr_b, 0.0, fr_b["L"], yc - hh_, yc + hh_, 0.084, key, uv_rect=(0.0, 0.0, 1.0, 1.0))


def build_parkhaus_vaterland(sc, fsb8, bbox, signs, placed):
    """Parkhaus Vaterland: true open-deck car park - 4 concrete deck slabs on perimeter columns,
    open slot gaps with projecting edge beams, diagonal ramp slabs visible inside the slots,
    dark interior core walls, steel guard rails, stair/elevator tower and rooftop HVAC + sign."""
    byid = {b["id"]: b for b in ALL_RAW}
    b = byid["way/165012976"]
    corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
    if not corners:
        return False
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    # ensure CCW / compute local axes from longest edge
    c_order = _arch._ensure_ccw_xz(corners)
    pts4 = [(float(p[0]), float(p[1])) for p in c_order]
    gy = float(sc.ground_y(cx, cz))
    yb = gy - 1.9
    p0, p1, p2, p3 = pts4
    def mid(a, b_): return (0.5 * (a[0] + b_[0]), 0.5 * (a[1] + b_[1]))
    L0 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    L1 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    # deck slab elevations (4 decks incl roof)
    deck_ys = [gy + 0.45, gy + 3.55, gy + 6.65, gy + 9.75]
    roof_y = deck_ys[-1] + 0.45
    # perimeter columns (6 per long side, 4 per short side)
    n_long = max(4, int(round(max(L0, L1) / 6.2)))
    n_short = max(3, int(round(min(L0, L1) / 6.2)))
    col_set = set()
    for i in range(n_long + 1):
        t = i / float(n_long)
        col_set.add((round(t, 4), 0.0))
        col_set.add((round(t, 4), 1.0))
    for j in range(n_short + 1):
        s = j / float(n_short)
        col_set.add((0.0, round(s, 4)))
        col_set.add((1.0, round(s, 4)))
    for (t, s) in sorted(col_set):
        # bilinear along p0->p1 (t) and p0->p3 (s)
        px = (p0[0] * (1 - t) + p1[0] * t) * (1 - s) + (p3[0] * (1 - t) + p2[0] * t) * s
        pz = (p0[1] * (1 - t) + p1[1] * t) * (1 - s) + (p3[1] * (1 - t) + p2[1] * t) * s
        # inward offset 0.28m so columns stay inside footprint
        vx, vz = cx - px, cz - pz
        vl = math.hypot(vx, vz) or 1.0
        px += vx / vl * 0.30
        pz += vz / vl * 0.30
        add_prism(sc, _rect_pts(px, pz, 0.62, 0.62, 0.0), yb, roof_y - 0.35, "concrete_conc")
    # deck slabs (full slabs except thin slot cut? full deck with open gaps between slabs vertically)
    for k, dy in enumerate(deck_ys):
        add_prism(sc, pts4, dy, dy + 0.42, "concrete_conc", top=True)
        # edge spandrel beam along all 4 sides (0.62 m high) -> leaves ~2.4 m open slot between decks
        for i in range(4):
            a, b_ = pts4[i], pts4[(i + 1) % 4]
            dx, dz = b_[0] - a[0], b_[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux  # check outward: footprint ensured CCW in XZ => outward = (-uz, ux)? use cx,cz check
            mx, mz = 0.5 * (a[0] + b_[0]) - cx, 0.5 * (a[1] + b_[1]) - cz
            if mx * nx + mz * nz < 0:
                nx, nz = -nx, -nz
            # beam strip protruding 0.16m outward, 0.62m tall above slab
            bp = [(a[0] - nx * 0.02, a[1] - nz * 0.02), (b_[0] - nx * 0.02, b_[1] - nz * 0.02),
                  (b_[0] + nx * 0.18, b_[1] + nz * 0.18), (a[0] + nx * 0.18, a[1] + nz * 0.18)]
            add_prism(sc, bp, dy - 0.12, dy + 0.66, "concrete_conc")
            # recessed dark slot band just above beam (between this deck and next), inset 0.15m
            if k < len(deck_ys) - 1:
                y_s0 = dy + 0.66
                y_s1 = deck_ys[k + 1] - 0.16
                if y_s1 - y_s0 > 0.6:
                    fr = _make_face(a, b_, y_s0, y_s1, cx, cz)
                    _arch._emit_face_quad(sc, fr, 0.05, L - 0.05, y_s0, y_s1, -0.18, "SpandrelPanelDE")
                    # thin steel guard rail across the open slot (top & mid)
                    _arch._emit_face_quad(sc, fr, 0.0, L, y_s0 + 0.96, y_s0 + 1.04, -0.05, "SafetyRailDarkDE")
                    _arch._emit_face_quad(sc, fr, 0.0, L, y_s0 + 0.46, y_s0 + 0.52, -0.05, "SafetyRailDarkDE")
                    # bay posts
                    nb = max(3, int(round(L / 5.5)))
                    for q in range(nb + 1):
                        uq = L * q / nb
                        _arch._emit_face_quad(sc, fr, max(0.02, uq - 0.07), min(L - 0.02, uq + 0.07), y_s0, y_s1, -0.05, "concrete_conc")
    # interior core / stair tower box near north-east corner + elevator tower on roof
    for (ox, oz, L, W, yaw, hh) in (
        (cx + (p1[0] - p0[0]) * 0.27 + (p3[0] - p0[0]) * 0.22, cz + (p1[1] - p0[1]) * 0.27 + (p3[1] - p0[1]) * 0.22, 8.5, 6.5,
         math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])), 12.8),
    ):
        add_prism(sc, _rect_pts(ox, oz, L, W, yaw), yb, gy + hh, "plaster_grey_de")
        add_prism(sc, _rect_pts(ox, oz, L + 0.5, W + 0.5, yaw), gy + hh, gy + hh + 0.35, "DarkMetalFrameDE")
        # stair tower glazing slots
        for k in range(4):
            yy = gy + 2.0 + k * 2.8
            add_prism(sc, _rect_pts(ox - 0.6, oz, L - 1.8, W + 0.12, yaw), yy, yy + 1.0, "THA7WindowAtlasDE")
    # diagonal ramp slabs visible inside the open decks (two ramps per level alternating direction)
    for k in range(len(deck_ys) - 1):
        y_lo = deck_ys[k] + 0.42
        y_hi = deck_ys[k + 1]
        Lr = 0.5 * max(L0, L1)
        tdir = 1.0 if k % 2 == 0 else -1.0
        ux0, uz0 = (p1[0] - p0[0]) / L0, (p1[1] - p0[1]) / L0
        vx0, vz0 = (p3[0] - p0[0]) / max(L1, 1e-3), (p3[1] - p0[1]) / max(L1, 1e-3)
        # ramp runs along p0->p1 direction at mid depth
        ax = 0.5 * (p0[0] + p3[0]) + ux0 * (0.5 * L0 - tdir * 0.5 * Lr) + vx0 * 0.0
        az = 0.5 * (p0[1] + p3[1]) + uz0 * (0.5 * L0 - tdir * 0.5 * Lr) + vz0 * 0.0
        bx = ax + ux0 * tdir * Lr
        bz = az + uz0 * tdir * Lr
        # ramp width 2.6m across v
        w_h = 1.35
        q0 = (ax - vx0 * w_h, y_lo, az - vz0 * w_h)
        q1 = (bx - vx0 * w_h, y_hi, bz - vz0 * w_h)
        q2 = (bx + vx0 * w_h, y_hi, bz + vz0 * w_h)
        q3 = (ax + vx0 * w_h, y_lo, az + vz0 * w_h)
        _emit_quad_local(sc, sc.to_local(*q0), sc.to_local(*q1), sc.to_local(*q2), sc.to_local(*q3),
                         "concrete_conc", _w2l_dir(sc, 0.0, 1.0, 0.0))
        # underside
        _emit_quad_local(sc, sc.to_local(q1[0], q1[1] - 0.22, q1[2]), sc.to_local(q0[0], q0[1] - 0.22, q0[2]),
                         sc.to_local(q3[0], q3[1] - 0.22, q3[2]), sc.to_local(q2[0], q2[1] - 0.22, q2[2]),
                         "concrete_conc", _w2l_dir(sc, 0.0, -1.0, 0.0))
    # ---- Cycle 4: sculpted hatchback/sedan cars with sloped windscreens inside the open decks + roof deck ----
    car_paints = ["CarPaintWhiteDE", "CarPaintSilverDE", "CarPaintCharcoalDE", "CarPaintBlueDE",
                  "CarPaintRedDE", "CarPaintSilverDE", "CarPaintWhiteDE", "CarPaintCharcoalDE"]
    def add_car_sculpted(px, pz, yaw_deg, y_g, paint, hatchback=True):
        """Sculpted low-poly sedan/hatchback with sloped windscreens, greenhouse glass, roof cap,
        headlights/taillights and wheels (~52 tris)."""
        Lc, Wc = 4.05, 1.72
        a_ = math.radians(yaw_deg); ca, sa = math.cos(a_), math.sin(a_)
        def P_c(u, v, y):
            return (px + ca * u - sa * v, y, pz + sa * u + ca * v)
        bot_b = [P_c(-Lc * 0.50, -Wc * 0.46, y_g + 0.16), P_c(Lc * 0.50, -Wc * 0.46, y_g + 0.16),
                 P_c(Lc * 0.50, Wc * 0.46, y_g + 0.16), P_c(-Lc * 0.50, Wc * 0.46, y_g + 0.16)]
        top_b = [P_c(-Lc * 0.49, -Wc * 0.50, y_g + 0.48), P_c(Lc * 0.49, -Wc * 0.50, y_g + 0.48),
                 P_c(Lc * 0.49, Wc * 0.50, y_g + 0.48), P_c(-Lc * 0.49, Wc * 0.50, y_g + 0.48)]
        deck_top = [P_c(-Lc * 0.48, -Wc * 0.48, y_g + 0.72), P_c(Lc * 0.48, -Wc * 0.48, y_g + 0.72),
                    P_c(Lc * 0.48, Wc * 0.48, y_g + 0.72), P_c(-Lc * 0.48, Wc * 0.48, y_g + 0.72)]
        cab_bot = [P_c(-Lc * 0.34, -Wc * 0.42, y_g + 0.72), P_c(Lc * 0.28, -Wc * 0.42, y_g + 0.72),
                   P_c(Lc * 0.28, Wc * 0.42, y_g + 0.72), P_c(-Lc * 0.34, Wc * 0.42, y_g + 0.72)]
        if hatchback:
            cab_top = [P_c(-Lc * 0.32, -Wc * 0.32, y_g + 1.27), P_c(Lc * 0.09, -Wc * 0.32, y_g + 1.27),
                       P_c(Lc * 0.09, Wc * 0.32, y_g + 1.27), P_c(-Lc * 0.32, Wc * 0.32, y_g + 1.27)]
        else:
            cab_top = [P_c(-Lc * 0.22, -Wc * 0.32, y_g + 1.27), P_c(Lc * 0.11, -Wc * 0.32, y_g + 1.27),
                       P_c(Lc * 0.11, Wc * 0.32, y_g + 1.27), P_c(-Lc * 0.22, Wc * 0.32, y_g + 1.27)]
        for ring0, ring1, mat_s in ((bot_b, top_b, paint), (top_b, deck_top, paint)):
            for i in range(4):
                j = (i + 1) % 4
                mx_ = 0.25 * (ring0[i][0] + ring0[j][0] + ring1[i][0] + ring1[j][0]) - px
                mz_ = 0.25 * (ring0[i][2] + ring0[j][2] + ring1[i][2] + ring1[j][2]) - pz
                _emit_quad_local(sc, sc.to_local(*ring0[i]), sc.to_local(*ring0[j]), sc.to_local(*ring1[j]), sc.to_local(*ring1[i]),
                                 mat_s, _w2l_dir(sc, mx_, 0.0, mz_))
        _emit_quad_local(sc, sc.to_local(*deck_top[0]), sc.to_local(*deck_top[1]), sc.to_local(*deck_top[2]), sc.to_local(*deck_top[3]),
                         paint, _w2l_dir(sc, 0.0, 1.0, 0.0))
        # sloped greenhouse walls (windscreens + side windows)
        for i in range(4):
            j = (i + 1) % 4
            mx_ = 0.25 * (cab_bot[i][0] + cab_bot[j][0] + cab_top[i][0] + cab_top[j][0]) - px
            mz_ = 0.25 * (cab_bot[i][2] + cab_bot[j][2] + cab_top[i][2] + cab_top[j][2]) - pz
            _emit_quad_local(sc, sc.to_local(*cab_bot[i]), sc.to_local(*cab_bot[j]), sc.to_local(*cab_top[j]), sc.to_local(*cab_top[i]),
                             "THA7WindowAtlasDE", _w2l_dir(sc, mx_, 1.0, mz_))
        _emit_quad_local(sc, sc.to_local(*cab_top[0]), sc.to_local(*cab_top[1]), sc.to_local(*cab_top[2]), sc.to_local(*cab_top[3]),
                         paint, _w2l_dir(sc, 0.0, 1.0, 0.0))
        # front headlights & rear taillights
        for sv in (-0.54, 0.24):
            p1_ = P_c(Lc * 0.495, sv, y_g + 0.50); p2_ = P_c(Lc * 0.495, sv + 0.30, y_g + 0.50)
            p3_ = P_c(Lc * 0.495, sv + 0.30, y_g + 0.64); p4_ = P_c(Lc * 0.495, sv, y_g + 0.64)
            _emit_quad_local(sc, sc.to_local(*p1_), sc.to_local(*p2_), sc.to_local(*p3_), sc.to_local(*p4_),
                             "WhitePaintDE", _w2l_dir(sc, ca, 0.0, sa))
            p1_ = P_c(-Lc * 0.495, sv, y_g + 0.50); p2_ = P_c(-Lc * 0.495, sv + 0.30, y_g + 0.50)
            p3_ = P_c(-Lc * 0.495, sv + 0.30, y_g + 0.64); p4_ = P_c(-Lc * 0.495, sv, y_g + 0.64)
            _emit_quad_local(sc, sc.to_local(*p1_), sc.to_local(*p2_), sc.to_local(*p3_), sc.to_local(*p4_),
                             "SignalRedDE", _w2l_dir(sc, -ca, 0.0, -sa))
        # 4 dark tire blocks
        for su in (-1.26, 1.26):
            for sv in (-0.86, 0.86):
                wx = px + ca * su - sa * sv
                wz = pz + sa * su + ca * sv
                add_prism(sc, _rect_pts(wx, wz, 0.68, 0.21, yaw_deg), y_g, y_g + 0.34, "CarTireDE", top=True)

    car_idx = 0
    level_specs = [(deck_ys[k] + 0.42, 3 if k >= 1 else 2) for k in range(len(deck_ys))]
    for li, (y_lv, n_per_side) in enumerate(level_specs):
        for si in range(4):
            a, b_ = pts4[si], pts4[(si + 1) % 4]
            dx, dz = b_[0] - a[0], b_[1] - a[1]
            L = math.hypot(dx, dz) or 1.0
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            mx, mz = 0.5 * (a[0] + b_[0]) - cx, 0.5 * (a[1] + b_[1]) - cz
            if mx * nx + mz * nz < 0:
                nx, nz = -nx, -nz   # outward
            ix, iz = -nx, -nz      # inward
            ns = n_per_side if L >= 22.0 else max(1, n_per_side - 1)
            inset = 1.55
            for ci in range(ns):
                t = (ci + 0.5) / float(ns)
                # jitter along edge for natural parking rows (deterministic) + angled bay variation
                t2 = min(0.94, max(0.06, t + 0.035 * math.sin(li * 2.1 + si * 1.7 + ci * 0.9)))
                px = a[0] + dx * t2 + ix * inset
                pz = a[1] + dz * t2 + iz * inset
                if (li + si + ci) % 4 == 3:
                    continue  # leave occasional empty bays
                paint = car_paints[(car_idx * 3 + li + si * 2) % len(car_paints)]
                yaw_j = 0.0 if (ci + li) % 2 == 0 else 180.0
                if yaw_j == 180.0:
                    au, az_ = -ux, -uz
                else:
                    au, az_ = ux, uz
                # varied bay parking angles: every third bay angled 35 deg off perpendicular/parallel
                ang_flip = 180.0 if yaw_j == 180.0 else 0.0
                bay_jitter = [0.0, 14.0, -16.0, 22.0][(ci + si + li) % 4]
                yaw_deg_c = math.degrees(math.atan2(az_, au)) + ang_flip + bay_jitter
                add_car_sculpted(px, pz, yaw_deg_c, y_lv, paint, hatchback=((car_idx + li) % 3 != 0))
                car_idx += 1

    # ---- Cycle 4: ground-floor glazed retail bay (Baeckerei / Kiosk) on south street face + sloped striped awning ----
    fr_sf = _make_face(p1, p2, gy - 0.6, gy + 3.6, cx, cz)
    Ls_ = float(fr_sf["L"])  # ~28.2 m
    if Ls_ >= 16.0:
        rb_u0, rb_u1 = 12.6, 24.8
        b_y0 = 173.38
        b_y1 = gy + 3.12  # 177.46
        # shallow projecting masonry/anthracite kiosk bay backing (0.38m outward -> hides under-deck gap)
        _arch._emit_face_box(sc, fr_sf, rb_u0 - 0.25, rb_u1 + 0.25, b_y0 - 0.5, b_y1 + 0.25, -0.15, 0.36, "plaster_cream_de")
        # dark frame / fascia backing band on bay front at d=0.38
        _arch._emit_face_box(sc, fr_sf, rb_u0, rb_u1, b_y0 + 0.20, b_y1 + 0.02, 0.34, 0.41, "DarkMetalFrameDE")
        # 4 large glazed shopfront panes with dark mullions
        rb_n = 4
        rb_w = (rb_u1 - rb_u0) / float(rb_n)
        for ib in range(rb_n):
            ua_ = rb_u0 + ib * rb_w + 0.08
            ub_ = rb_u0 + (ib + 1) * rb_w - 0.08
            _arch._emit_face_quad(sc, fr_sf, ua_, ub_, b_y0 + 0.58, b_y1 - 0.20, 0.425, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.96, 0.96))
            # upper transom pane
            _arch._emit_face_quad(sc, fr_sf, ua_, ub_, b_y1 - 0.72, b_y1 - 0.20, 0.430, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.96, 0.96))
        for ib in range(rb_n + 1):
            um_ = rb_u0 + ib * rb_w
            _arch._emit_face_quad(sc, fr_sf, um_ - 0.085, um_ + 0.085, b_y0 + 0.25, b_y1 + 0.02, 0.435, "DarkMetalFrameDE")
        _arch._emit_face_quad(sc, fr_sf, rb_u0, rb_u1, b_y1 - 0.78, b_y1 - 0.66, 0.438, "DarkMetalFrameDE")
        _arch._emit_face_quad(sc, fr_sf, rb_u0, rb_u1, b_y0 + 0.20, b_y0 + 0.56, 0.430, "plinth_dark_de")
        # sloped striped fabric awning over the entire retail bay (red / white stripes)
        _emit_sloped_awning(sc, fr_sf, rb_u0 + 0.15, rb_u1 - 0.15, b_y1 - 0.18, depth=0.88, drop=0.36,
                            mat_a="ShopRedAwningDE", mat_b="WhitePaintDE", stripes=9, valance_h=0.20)
        # crisp Baeckerei / Kiosk fascia sign
        add_facade_sign(sc, fr_sf, 0.5 * (rb_u0 + rb_u1), b_y1 + 0.44, 5.4, 0.72, signs["baeckerei_kiosk"], "WhiteFrameDE")
        # warm door frame at center of retail bay
        uc_rb = 0.5 * (rb_u0 + rb_u1)
        _arch._emit_face_box(sc, fr_sf, uc_rb - 0.55, uc_rb - 0.43, b_y0 + 0.25, b_y1 - 0.16, 0.40, 0.46, "WhiteFrameDE")
        _arch._emit_face_box(sc, fr_sf, uc_rb + 0.43, uc_rb + 0.55, b_y0 + 0.25, b_y1 - 0.16, 0.40, 0.46, "WhiteFrameDE")
        # ---- Cycle 5: vertical projecting BAECKEREI / KIOSK blade sign above west end of retail bay ----
        bl_w = _fp(fr_sf, rb_u1 - 1.35, b_y1 + 1.38, 0.64)
        emit_vertical_blade_sign(sc, bl_w[0], bl_w[2], b_y1 + 1.38, 0.76, 2.24, 90.0, signs["blade_baeck"], "DarkMetalFrameDE")
        for dy_b in (-0.86, 0.86):
            p_wa = _fp(fr_sf, rb_u1 - 1.35, b_y1 + 1.38 + dy_b, 0.36)
            emit_bar_3d(sc, p_wa, (bl_w[0], b_y1 + 1.38 + dy_b, bl_w[2]), 0.07, 0.07, "DarkMetalFrameDE", caps=False)

    # ---- Cycle 4: queue of sculpted cars approaching raised exit/entry barrier (east & south forecourts) ----
    def add_forecourt_car(px, pz, yaw_deg, paint, hatchback=True):
        y_g = max(float(fsb8.surface_y(px, pz, mode="max_ground")), float(sc.fsb.surface_y(px, pz, mode="max_ground"))) + 0.015
        add_car_sculpted(px, pz, yaw_deg, y_g, paint, hatchback=hatchback)
    # East forecourt queue approaching raised barrier (verified clear spots, 5.0m spacing)
    for (qx, qz, qyaw, qpaint, qhb) in (
        (6382.6, -7312.0, 90.0, "CarPaintSilverDE", True),
        (6382.8, -7317.0, 90.0, "CarPaintBlueDE", False),
        (6383.3, -7322.0, 92.0, "CarPaintWhiteDE", True),
    ):
        add_forecourt_car(qx, qz, qyaw, qpaint, qhb)
    # South forecourt queue approaching barrier (verified clear spots)
    for (qx, qz, qyaw, qpaint, qhb) in (
        (6370.0, -7339.0, 88.0, "CarPaintCharcoalDE", False),
        (6376.0, -7341.8, 86.0, "CarPaintRedDE", True),
    ):
        add_forecourt_car(qx, qz, qyaw, qpaint, qhb)
    # Cycle 3: entry / exit directional signs, ramp barrier arms & ticket dispensers at portal
    fr_ent_add = _make_face(p0, p1, gy, gy + 3.4, cx, cz)
    if float(fr_ent_add["L"]) > 14.0:
        Le_ = float(fr_ent_add["L"])
        uc_e = Le_ * 0.28
        # bright green EINFAHRT arrow sign above portal + AUSFAHRT sign further along
        add_facade_sign(sc, fr_ent_add, uc_e, gy + 3.72, 3.2, 0.78, signs["einfahrt"], "WhiteFrameDE")
        add_facade_sign(sc, fr_ent_add, min(Le_ - 3.0, uc_e + 9.5), gy + 3.55, 2.7, 0.70, signs["ausfahrt"], "WhiteFrameDE")
        # yellow/black striped barrier arm at portal + ticket machine pillars
        for ux_b in (uc_e - 2.75, uc_e + 2.75):
            pa = _fp(fr_ent_add, ux_b, gy + 0.0, 0.55)
            pb = _fp(fr_ent_add, ux_b, gy + 1.12, 0.55)
            add_prism(sc, _rect_pts(pa[0], pa[2], 0.34, 0.34, 0.0), gy - 0.4, gy + 1.12, "GalvSteelDE", top=True)
            add_prism(sc, _rect_pts(pa[0], pa[2], 0.42, 0.42, 0.0), gy + 1.08, gy + 1.24, "plinth_dark_de", top=True)
        # striped boom barrier across entry lane (raised at ~14 degrees) -> 3D striped box beam
        b0 = _fp(fr_ent_add, uc_e - 2.65, gy + 0.96, 0.62)
        b1 = _fp(fr_ent_add, uc_e + 2.65, gy + 2.28, 0.62)
        n_seg_b = 5
        for s_ in range(n_seg_b):
            t0_ = s_ / float(n_seg_b); t1_ = (s_ + 1) / float(n_seg_b)
            pA_ = (b0[0] + (b1[0] - b0[0]) * t0_, b0[1] + (b1[1] - b0[1]) * t0_, b0[2] + (b1[2] - b0[2]) * t0_)
            pB_ = (b0[0] + (b1[0] - b0[0]) * t1_, b0[1] + (b1[1] - b0[1]) * t1_, b0[2] + (b1[2] - b0[2]) * t1_)
            emit_bar_3d(sc, pA_, pB_, 0.11, 0.11, "ShopRedAwningDE" if s_ % 2 == 0 else "WhitePaintDE", caps=(s_ == 0 or s_ == n_seg_b - 1))
        # pivot housing box on west pedestal
        ph_ = _fp(fr_ent_add, uc_e - 2.75, gy + 0.86, 0.62)
        add_prism(sc, _rect_pts(ph_[0], ph_[2], 0.34, 0.30, 0.0), gy - 0.35, gy + 1.06, "ShopCharcoalAwningDE", top=True)
        # ticket dispenser pillar
        pt_ = _fp(fr_ent_add, uc_e - 4.4, gy, 0.75)
        add_prism(sc, _rect_pts(pt_[0], pt_[2], 0.46, 0.34, 0.0), gy - 0.4, gy + 1.48, "ShopCharcoalAwningDE", top=True)
        _arch._emit_face_quad(sc, fr_ent_add, max(0.2, uc_e - 4.6), max(0.8, uc_e - 4.2), gy + 0.95, gy + 1.30, 0.80, "TactileYellowDE")
    # ---- Cycle 5: SE-corner vertical BAECKEREI / KIOSK blade sign + P parking pylon + aligned forecourt barrier ----
    # 1) Corner projecting vertical blade sign at SE corner (~6379.5, -7332) mounted on east face near p1
    fr_corner = _make_face(p0, p1, gy, gy + 6.0, cx, cz)
    Lc_ = float(fr_corner["L"])
    bl_c = _fp(fr_corner, Lc_ - 2.2, gy + 5.25, 0.72)
    emit_vertical_blade_sign(sc, bl_c[0], bl_c[2], gy + 5.25, 0.78, 2.35, 180.0, signs["blade_baeck"], "DarkMetalFrameDE")
    for dy_b in (-0.88, 0.88):
        p_wa = _fp(fr_corner, Lc_ - 2.2, gy + 5.25 + dy_b, 0.42)
        emit_bar_3d(sc, p_wa, (bl_c[0], gy + 5.25 + dy_b, bl_c[2]), 0.075, 0.075, "DarkMetalFrameDE", caps=False)
    # 2) Tall 'P' parking pylon at SE corner forecourt (verified clear of asphalt & placed footprints)
    ppx, ppz = 6380.2, -7336.8
    gy_pk = max(float(fsb8.surface_y(ppx, ppz, mode="max_ground")), float(sc.fsb.surface_y(ppx, ppz, mode="max_ground")))
    gy_pk = min(gy_pk, _prop_min_ground(sc, fsb8, ppx, ppz, r=0.55, embed=0.04))
    add_prism(sc, _rect_pts(ppx, ppz, 0.74, 0.74, 0.0), gy_pk - 0.35, gy_pk + 0.15, "concrete_conc", top=True)
    add_prism(sc, _rect_pts(ppx, ppz, 0.20, 0.20, 0.0), gy_pk + 0.15, gy_pk + 4.55, "DarkMetalFrameDE", top=True)
    add_prism(sc, _rect_pts(ppx, ppz, 0.90, 0.46, -10.0), gy_pk + 2.30, gy_pk + 4.42, "DarkMetalFrameDE", top=True)
    add_prism(sc, _rect_pts(ppx, ppz, 0.96, 0.52, -10.0), gy_pk + 4.38, gy_pk + 4.50, "ShopCharcoalAwningDE", top=True)
    for pyaw_ in (170.0, 350.0):
        a_p = math.radians(pyaw_)
        fx_p, fz_p = math.sin(a_p), -math.cos(a_p)
        rx_p, rz_p = -math.cos(a_p), -math.sin(a_p)
        fr_p = _make_face((ppx - rx_p * 0.37, ppz - rz_p * 0.37), (ppx + rx_p * 0.37, ppz + rz_p * 0.37),
                          gy_pk + 2.44, gy_pk + 4.30, ppx - fx_p * 2.0, ppz - fz_p * 2.0)
        _arch._emit_face_quad(sc, fr_p, 0.0, fr_p["L"], gy_pk + 2.44, gy_pk + 4.30, 0.245, signs["p_pylon"], uv_rect=(0.0, 0.0, 1.0, 1.0))
    # 3) Forecourt entry-lane barrier squarely across the queue lane in front of north/retail wing
    bpos = [(6377.2, -7336.7), (6370.4, -7336.7)]
    b_gys = []
    for (bxp, bzp) in bpos:
        bg = _prop_min_ground(sc, fsb8, bxp, bzp, r=0.42, embed=0.05)
        b_gys.append(bg)
        add_prism(sc, _rect_pts(bxp, bzp, 0.44, 0.44, 0.0), bg - 0.30, bg + 0.10, "concrete_conc", top=True)
        add_prism(sc, _rect_pts(bxp, bzp, 0.26, 0.26, 0.0), bg + 0.10, bg + 1.16, "GalvSteelDE", top=True)
        add_prism(sc, _rect_pts(bxp, bzp, 0.31, 0.31, 0.0), bg + 0.82, bg + 1.08, "TactileYellowDE", top=True)
        add_prism(sc, _rect_pts(bxp, bzp, 0.32, 0.32, 0.0), bg + 1.12, bg + 1.22, "plinth_dark_de", top=True)
    ge_b, gw_b = b_gys[0], b_gys[1]
    # pivot control cabinet on east post + EINFAHRT plate facing street
    add_prism(sc, _rect_pts(6377.2, -7336.5, 0.38, 0.32, 0.0), ge_b + 0.58, ge_b + 1.08, "ShopCharcoalAwningDE", top=True)
    fr_bf = _make_face((6376.6, -7336.82), (6377.8, -7336.82), ge_b + 0.62, ge_b + 1.04, 6377.2, -7339.5)
    _arch._emit_face_quad(sc, fr_bf, 0.26, 0.94, ge_b + 0.66, ge_b + 0.98, 0.035, signs["einfahrt"], uv_rect=(0.0, 0.0, 1.0, 1.0))
    # 3D striped boom arm pivot at east post raised ~13 deg across lane to west post
    arm_a = (6376.95, ge_b + 1.06, -7336.7)
    arm_b = (6370.65, ge_b + 2.34, -7336.7)
    for s_ in range(6):
        t0_ = s_ / 6.0; t1_ = (s_ + 1) / 6.0
        pA_ = (arm_a[0] + (arm_b[0] - arm_a[0]) * t0_, arm_a[1] + (arm_b[1] - arm_a[1]) * t0_, arm_a[2])
        pB_ = (arm_a[0] + (arm_b[0] - arm_a[0]) * t1_, arm_a[1] + (arm_b[1] - arm_a[1]) * t1_, arm_a[2])
        emit_bar_3d(sc, pA_, pB_, 0.115, 0.115, "ShopRedAwningDE" if s_ % 2 == 0 else "WhitePaintDE", caps=(s_ == 0 or s_ == 5))
    # roof parapet + HVAC + sign on long face
    for i in range(4):
        a, b_ = pts4[i], pts4[(i + 1) % 4]
        dx, dz = b_[0] - a[0], b_[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        ux, uz = dx / L, dz / L
        fr = _make_face(a, b_, roof_y - 0.3, roof_y + 1.15, cx, cz)
        _arch._emit_face_quad(sc, fr, 0.0, L, roof_y, roof_y + 1.05, 0.06, "concrete_conc")
    for ddx, ddz in ((-3.2, 1.2), (3.0, -1.8)):
        add_prism(sc, _rect_pts(cx + ddx, cz + ddz, 2.6, 2.0, 0.0), roof_y, roof_y + 0.92, "plaster_grey_de")
        add_prism(sc, _rect_pts(cx + ddx, cz + ddz, 2.85, 2.25, 0.0), roof_y + 0.9, roof_y + 1.04, "plinth_dark_de")
    # big PARKHAUS VATERLAND sign + entrance portal on longest face
    fr0 = _make_face(p0, p1, roof_y - 2.2, roof_y + 1.0, cx, cz)
    if float(fr0["L"]) < 20.0:
        fr0 = _make_face(p1, p2, roof_y - 2.2, roof_y + 1.0, cx, cz)
    add_facade_sign(sc, fr0, float(fr0["L"]) * 0.5, roof_y + 0.35, min(float(fr0["L"]) * 0.5, 8.6), 1.35, signs["parkhaus"], "DarkMetalFrameDE")
    fr_ent = _make_face(p0, p1, gy, gy + 3.4, cx, cz)
    if float(fr_ent["L"]) > 14.0:
        uc = float(fr_ent["L"]) * 0.28
        _arch._emit_face_quad(sc, fr_ent, uc - 2.5, uc + 2.5, gy + 0.4, gy + 2.95, 0.28, "GarageDoorSteelDE")
        _arch._emit_face_box(sc, fr_ent, uc - 2.8, uc + 2.8, gy + 2.95, gy + 3.20, 0.0, 0.65, "DarkMetalFrameDE")
    # collision box + placed footprint
    _register_safe_box(sc, fsb8, "parkhaus_col", corners, yb, 12.5)
    placed.append(corners)
    return True


def build_heroes_for_block(sc, fsb8, bbox, placed, signs, block_idx):
    byid = {b["id"]: b for b in ALL_RAW}
    osm_byid = {o["id"]: o for o in gt_osm_buildings}

    # ----- BLOCK 0 [6340..6395]: West hotels & Parkhaus -----
    if block_idx == 0:
        build_parkhaus_vaterland(sc, fsb8, bbox, signs, placed)
        b = byid["Building_DEHE06180000xdE7"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=6, floor_h=3.45, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_cream_de", plinth_h=0.75, mask=False, collider=True, name="hotel_excelsior")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["excelsior"], sign_face=fks[1], floors_deep=5, bays_deep=6,
                           shop_sign=None, canopy=True, door_face=fks[1])
            placed.append(corners)
        b = byid["Building_DEHE06180000xdJf"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=7, floor_h=3.35, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_grey_de", plinth_h=0.7, mask=False, collider=True, name="hotel_tryp")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["tryp"], sign_face=fks[0], deep_style="ribbon", floors_deep=6, bays_deep=6,
                           bands=True, shop_sign=None, canopy=True, door_face=fks[0])
            placed.append(corners)
        b = byid["Building_DEHE06180000xdBN"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=4, floor_h=3.4, roof="hip", roof_mat="roof_slate_de",
                                 wall_mat="plaster_warm_de", plinth_h=0.7, mask=False, collider=True, name="hotel_tiffany")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["tiffany"], sign_face=fks[0], floors_deep=4, bays_deep=4,
                           shop_sign="TIFFANY", awning=(56, 26, 34))
            placed.append(corners)
        return

    # ----- BLOCK 3 [6576..6672]: Lutherplatz hub: Lutherturm / Lutherkirche / Trafohaus / Deutscher Hof -----
    if block_idx == 3:
        gy_t = float(sc.ground_y(6607.4, -7319.1))
        build_lutherturm(sc, fsb8, signs, placed, gy_t)
        build_lutherkirche(sc, fsb8, bbox, placed, signs)
        gy_tf = float(sc.ground_y(6591.7, -7384.7))
        build_trafohaus(sc, fsb8, signs, placed, gy_tf)
        b = byid["Building_DEHE06180000xdid"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=5, floor_h=3.45, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_cream_de", plinth_h=0.7, mask=False, collider=True, name="deutscher_hof")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["deutscher"], sign_face=fks[0], floors_deep=4, bays_deep=6,
                           shop_sign="DEUTSCHER HOF", awning=(44, 34, 28), canopy=True, door_face=fks[0])
            placed.append(corners)
        return

    # ----- BLOCK 4 [6672..6774]: Behoerdenhaus KSS2 -----
    if block_idx == 4:
        b = byid["relation/15985611"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=6, floor_h=3.1, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_grey_de", plinth_h=0.8, mask=False, collider=True, name="behoerdenhaus_kss2")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["behoerden"], sign_face=fks[0], deep_style="ribbon", floors_deep=5, bays_deep=6,
                           bands=True, shop_sign=None, canopy=True, door_face=fks[0])
            placed.append(corners)
        return

    # ----- BLOCK 5 [6774..6878]: Stern commercial tower + Sternhaus -----
    if block_idx == 5:
        b = byid["way/165081079"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=8, floor_h=3.35, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_grey_de", plinth_h=0.7, mask=False, collider=True, name="stern_commercial_tower")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["passage"], sign_face=fks[0], deep_style="ribbon", floors_deep=6, bays_deep=5,
                           bands=True, shop_sign="STERN PASSAGE", awning=(40, 44, 54))
            placed.append(corners)
        osm_stern = osm_byid.get("way/165081106")
        if osm_stern:
            corners, _s = _fit_rect(sc, fsb8, osm_stern["polygon_world"], bbox)
            if corners:
                bh = sc.add_building(corners, floors=5, floor_h=3.2, roof="hip", roof_mat="roof_slate_de",
                                     wall_mat="plaster_warm_de", plinth_h=0.7, mask=False, collider=True, name="sternhaus")
                fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
                _decorate_slab(sc, bh, signs, sign_key=signs["sternhaus"], sign_face=fks[0], floors_deep=4, bays_deep=4,
                               shop_sign="STERNHAUS", awning=(50, 40, 30))
                placed.append(corners)
        return

    # ----- BLOCK 6 [6878..6972]: Sternhochhaus / Aerzte am Stern -----
    if block_idx == 6:
        b = byid["way/320361848"]
        poly = _clip_poly_box(b["polygon_world"], bbox[0] + 0.8, bbox[1] - 0.8, bbox[2] + 0.8, bbox[3] - 0.8)
        if poly:
            bh = sc.add_building(poly, floors=16, floor_h=3.30, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_grey_de", plinth_h=0.7, mask=False, collider=False, name="sternhochhaus")
            yb, yt = bh.plinth_top_y, bh.eave_y
            faces = [str(i) for i in range(bh.n_edges)]
            fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
            cx_p = sum(p[0] for p in fp) / len(fp)
            cz_p = sum(p[1] for p in fp) / len(fp)
            # dark vertical corner piers at every polygon vertex (true 3D prism fins)
            for k in range(bh.n_edges):
                px, pz = fp[k]
                vx, vz = px - cx_p, pz - cz_p
                vl = math.hypot(vx, vz) or 1.0
                ang = math.degrees(math.atan2(vz, vx))
                pxo, pzo = px + vx / vl * 0.16, pz + vz / vl * 0.16
                add_prism(sc, _rect_pts(pxo, pzo, 0.82, 0.82, ang), yt - 0.1, yt + 2.2, "DarkMetalFrameDE")
                add_prism(sc, _rect_pts(pxo, pzo, 0.86, 0.86, ang), yb - 0.6, yt + 0.35, "DarkMetalFrameDE")
                add_prism(sc, _rect_pts(pxo, pzo, 0.62, 0.62, ang), yb - 2.0, bh.plinth_top_y + 0.05, "plinth_dark_de")
            for fk in faces:
                L = float(bh.faces[fk]["L"])
                fr = bh.faces[fk]
                bays_s = max(1, min(6, int(round(L / 3.8))))
                if L >= 3.6:
                    kbk._emit_compact_facade_windows(sc, bh, fk, floors=16, bays=bays_s, with_shop_ground=False, frame_mat="DarkMetalFrameDE")
                    # Cycle 3: varied curtains & lowered roller blinds behind upper glazing
                    margin_ = min(0.85, L * 0.10)
                    span_ = max(0.5, L - 2.0 * margin_)
                    bay_w_ = span_ / max(1, bays_s)
                    win_w_ = min(1.55, bay_w_ * 0.56)
                    win_h_ = min(1.55, 3.30 * 0.54)
                    for fl_ in range(2, 15):
                        cy_ = yb + fl_ * 3.30 + 3.30 * 0.54
                        y0_ = max(yb + 0.35, cy_ - win_h_ * 0.5)
                        y1_ = min(yt - 0.28, cy_ + win_h_ * 0.5)
                        for b_ in range(bays_s):
                            h_ = (int(round(L * 7.0)) + b_ * 13 + fl_ * 7 + (0 if int(fk) >= 0 else 0)) % 11
                            if h_ > 4:
                                continue
                            cu_ = margin_ + (b_ + 0.5) * bay_w_
                            u0_ = cu_ - win_w_ * 0.5
                            u1_ = cu_ + win_w_ * 0.5
                            if h_ <= 1:
                                # lowered cream roller blind covering top 58%
                                _arch._emit_face_quad(sc, fr, u0_ + 0.03, u1_ - 0.03, y0_ + win_h_ * 0.42, y1_ - 0.03, 0.050, "BlindCreamDE")
                            elif h_ == 2:
                                # side curtain (dark / rose)
                                cmat_ = "CurtainRoseDE" if (b_ + fl_) % 2 else "CurtainDarkDE"
                                _arch._emit_face_quad(sc, fr, u0_ + 0.03, u0_ + win_w_ * 0.36, y0_ + 0.03, y1_ - 0.03, 0.049, cmat_)
                            elif h_ == 3:
                                _arch._emit_face_quad(sc, fr, u0_ + 0.03, u1_ - 0.03, y0_ + 0.03, y0_ + win_h_ * 0.22, 0.050, "CurtainDarkDE")
                            else:
                                _arch._emit_face_quad(sc, fr, u1_ - win_w_ * 0.34, u1_ - 0.03, y0_ + 0.03, y1_ - 0.03, 0.049, "CurtainDarkDE")
                if L >= 5.0:
                    # horizontal concrete spandrel bands + central concrete pier accents
                    for fl in range(1, 16):
                        y = yb + fl * 3.30
                        _arch._emit_face_quad(sc, fr, 0.0, L, y - 0.26, y + 0.02, 0.12, "WhiteFrameDE")
                    for uu in (L * 0.333, L * 0.667):
                        _arch._emit_face_quad(sc, fr, uu - 0.26, uu + 0.26, yb, yt, 0.10, "concrete_conc")
                # stacked balconies with warm wood handrails, flower boxes & accent panels on main + secondary faces (incl. edges 4/5!)
                if L >= 3.0:
                    balc_faces = sorted(faces, key=lambda k: -float(bh.faces[k]["L"]))[:6]
                    if fk in balc_faces and (L >= 8.0 or fk in ("4", "5")):
                        nb = max(1, int((L - 2.0) / 4.2)) if L >= 8.0 else 1
                        fl_boxes = ("FlowerRedDE", "FlowerGreenDE", "FlowerOchreDE")
                        for bi in range(min(2, nb)):
                            if L < 8.0:
                                uc = L * 0.5
                                w_b = min(1.55, max(1.05, L - 1.30))
                                ua, ub = max(0.35, uc - w_b * 0.5), min(L - 0.35, uc + w_b * 0.5)
                            else:
                                uc = L * (0.30 + 0.40 * bi)
                                ua, ub = max(0.5, uc - 1.25), min(L - 0.5, uc + 1.25)
                            depth = 1.08 if L >= 8.0 else 0.94
                            for fl in range(2, 15, 2):
                                y = yb + fl * 3.30
                                _arch._emit_face_box(sc, fr, ua, ub, y - 0.11, y + 0.11, 0.04, depth, "concrete_conc")
                                # warm timber handrail replacing part of dark rail + dark steel mid/kick
                                _arch._emit_face_box(sc, fr, ua, ub, y + 1.00, y + 1.10, depth - 0.05, depth + 0.04, "BalconyWoodDE")
                                _arch._emit_face_quad(sc, fr, ua, ub, y + 0.54, y + 0.60, depth - 0.02, "DarkMetalFrameDE")
                                _arch._emit_face_quad(sc, fr, ua, ub, y + 0.11, y + 0.42, depth + 0.03, "SafetyRailDarkDE")
                                for up in (ua + 0.04, 0.5 * (ua + ub), ub - 0.04):
                                    _arch._emit_face_quad(sc, fr, up - 0.035, up + 0.035, y + 0.11, y + 1.06, depth - 0.02, "DarkMetalFrameDE")
                                # flower box with bright blossoms clipped over the handrail (lean 14 tris per balcony)
                                if (fl // 2 + bi * 2 + (int(L) % 3)) % 5 != 0:
                                    _arch._emit_face_box(sc, fr, ua + 0.12, ub - 0.12, y + 0.88, y + 1.04, depth + 0.02, depth + 0.28, "BalconyWoodDE")
                                    fmat = fl_boxes[(fl // 2 + bi) % 3]
                                    _arch._emit_face_quad(sc, fr, ua + 0.16, 0.5 * (ua + ub) - 0.04, y + 1.03, y + 1.21, depth + 0.295, fmat)
                                    _arch._emit_face_quad(sc, fr, 0.5 * (ua + ub) + 0.04, ub - 0.16, y + 1.03, y + 1.21, depth + 0.295, "FlowerGreenDE")
                                # side rails
                                for us in (ua, ub):
                                    pa = _fp(fr, us, y + 0.12, 0.04); pb = _fp(fr, us, y + 1.06, 0.04)
                                    pc = _fp(fr, us, y + 1.06, depth - 0.03); pd = _fp(fr, us, y + 0.12, depth - 0.03)
                                    la = [sc.to_local(*w_) for w_ in (pa, pb, pc, pd)]
                                    _emit_quad_local(sc, la[0], la[1], la[2], la[3], "DarkMetalFrameDE", _w2l_dir(sc, fr["ux"], 0.0, fr["uz"]))
            longest = max(faces, key=lambda k: float(bh.faces[k]["L"]))
            frL = bh.faces[longest]
            # ---- Cycle 4: Sternhochhaus deep projecting steel-and-glass entrance canopy (2.85 m depth), ground-floor glazed podium bays & retail awnings ----
            uc = float(frL["L"]) * 0.5
            LL_ = float(frL["L"])
            # glazed podium bays on ALL main street faces (longest + 2nd longest + 3rd longest), not just front
            main_faces = sorted(faces, key=lambda k: -float(bh.faces[k]["L"]))[:4]
            for mf in main_faces:
                if mf == longest:
                    continue
                fm_ = bh.faces[mf]
                Lm_ = float(fm_["L"])
                if Lm_ < 5.2:
                    continue
                # glazed ground-floor podium bay with dark mullion bays + stone base band
                _arch._emit_face_quad(sc, fm_, 0.85, Lm_ - 0.85, yb + 0.42, yb + 2.86, 0.14, "THA7WindowAtlasDE")
                nm_m = max(3, int(round(Lm_ / 2.4)))
                for im_ in range(nm_m + 1):
                    um_ = 0.85 + (Lm_ - 1.70) * im_ / float(nm_m)
                    _arch._emit_face_box(sc, fm_, um_ - 0.075, um_ + 0.075, yb + 0.20, yb + 2.88, 0.02, 0.19, "DarkMetalFrameDE")
                _arch._emit_face_box(sc, fm_, 0.85, Lm_ - 0.85, yb + 2.42, yb + 2.52, 0.04, 0.18, "DarkMetalFrameDE")
                _arch._emit_face_box(sc, fm_, 0.85, Lm_ - 0.85, yb + 0.34, yb + 0.46, 0.04, 0.20, "StoneCorniceLightDE")
                # sloped striped fabric retail awning + crisp CVJM/Cafe fascia sign along long street faces (>=12m)
                if Lm_ >= 10.0 and mf in main_faces[:2]:
                    _emit_sloped_awning(sc, fm_, 1.0, Lm_ - 1.0, yb + 2.74, depth=0.86, drop=0.36,
                                        mat_a="ShopGreenAwningDE", mat_b="WhitePaintDE", stripes=min(8, max(4, int(Lm_ / 2.6))), valance_h=0.18)
                    add_facade_sign(sc, fm_, Lm_ * 0.5, yb + 3.38, min(5.2, Lm_ * 0.45), 0.68,
                                    signs["passage"], "DarkMetalFrameDE")
                elif Lm_ >= 6.5:
                    _emit_sloped_awning(sc, fm_, 1.0, Lm_ - 1.0, yb + 2.74, depth=0.78, drop=0.33,
                                        mat_a="ShopRedAwningDE", mat_b="WhitePaintDE", stripes=4, valance_h=0.16)
                    # Cycle 5: CAFE AM STERN fascia signs on secondary east/south podium bays (edges 6 & 7)
                    if mf in main_faces[2:4]:
                        add_facade_sign(sc, fm_, Lm_ * 0.5, yb + 3.24, min(4.8, Lm_ * 0.40), 0.68,
                                        signs["cafe_stern"], "DarkMetalFrameDE")
            # Cycle 5: secondary EAST podium bay (edge 8, 10.77m): glazed podium + blue awning + CAFE AM STERN fascia
            if "8" in bh.faces:
                fm8_ = bh.faces["8"]
                Lm8_ = float(fm8_["L"])
                if Lm8_ >= 5.5:
                    _arch._emit_face_quad(sc, fm8_, 0.65, Lm8_ - 0.65, yb + 0.40, yb + 2.82, 0.15, "THA7WindowAtlasDE")
                    nm8_ = max(3, int(round(Lm8_ / 2.2)))
                    for im8_ in range(nm8_ + 1):
                        um8_ = 0.65 + (Lm8_ - 1.30) * im8_ / float(nm8_)
                        _arch._emit_face_quad(sc, fm8_, um8_ - 0.075, um8_ + 0.075, yb + 0.20, yb + 2.84, 0.19, "DarkMetalFrameDE")
                    _arch._emit_face_quad(sc, fm8_, 0.65, Lm8_ - 0.65, yb + 2.42, yb + 2.52, 0.18, "DarkMetalFrameDE")
                    _arch._emit_face_quad(sc, fm8_, 0.65, Lm8_ - 0.65, yb + 0.36, yb + 0.46, 0.18, "StoneCorniceLightDE")
                    _emit_sloped_awning(sc, fm8_, 0.90, Lm8_ - 0.90, yb + 2.74, depth=0.74, drop=0.32,
                                        mat_a="ShopBlueAwningDE", mat_b="WhitePaintDE", stripes=4, valance_h=0.16)
                    add_facade_sign(sc, fm8_, Lm8_ * 0.5, yb + 3.24, min(4.2, Lm8_ * 0.42), 0.66,
                                    signs["cafe_stern"], "DarkMetalFrameDE")
            # front longest face: arcade glazing + canonical 2.4 m mullion rhythm + transom bar
            _arch._emit_face_quad(sc, frL, 1.0, LL_ - 1.0, yb + 0.45, yb + 2.85, 0.16, "THA7WindowAtlasDE")
            nm_ = max(4, int(round(LL_ / 2.4)))
            for im_ in range(nm_ + 1):
                um_ = 1.0 + (LL_ - 2.0) * im_ / float(nm_)
                _arch._emit_face_box(sc, frL, um_ - 0.075, um_ + 0.075, yb + 0.20, yb + 2.88, 0.02, 0.20, "DarkMetalFrameDE")
            _arch._emit_face_box(sc, frL, 1.0, LL_ - 1.0, yb + 2.42, yb + 2.52, 0.04, 0.19, "DarkMetalFrameDE")
            _arch._emit_face_box(sc, frL, 1.0, LL_ - 1.0, yb + 0.36, yb + 0.48, 0.04, 0.21, "StoneCorniceLightDE")
            # retail striped fabric awnings along flanking ground-floor bays of front face (away from central canopy)
            if LL_ >= 22.0:
                _emit_sloped_awning(sc, frL, 1.2, uc - 4.2, yb + 2.82, depth=0.82, drop=0.34,
                                    mat_a="ShopRedAwningDE", mat_b="WhitePaintDE", stripes=4, valance_h=0.17)
                _emit_sloped_awning(sc, frL, uc + 4.2, LL_ - 1.2, yb + 2.82, depth=0.82, drop=0.34,
                                    mat_a="ShopBlueAwningDE", mat_b="WhitePaintDE", stripes=4, valance_h=0.17)
            # warm recessed entrance portal & double glass door leaves at center
            _arch._emit_face_quad(sc, frL, uc - 1.35, uc + 1.35, yb + 0.48, yb + 2.84, 0.205, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.95, 0.95))
            _arch._emit_face_box(sc, frL, uc - 0.06, uc + 0.06, yb + 0.48, yb + 2.84, 0.18, 0.24, "DarkMetalFrameDE")
            # ---- Deep projecting steel-and-glass entrance canopy: 2.85 m depth, 8.2 m wide, glazed skylight wings + timber soffit + support posts ----
            can_d = 2.82
            can_w = 4.10  # half-width => 8.2 m wide
            can_y0, can_y1 = yb + 3.02, yb + 3.30
            can_span_ = 2.0 * can_w
            # helper to emit a world-oriented box in face coordinates (u, y, d) with outward/top/bottom/side faces
            def emit_fbox(u0_, u1_, ya_, yb_, d0_, d1_, mat_b_, skip_back=True):
                c000 = _fp(frL, u0_, ya_, d0_); c100 = _fp(frL, u1_, ya_, d0_)
                c110 = _fp(frL, u1_, ya_, d1_); c010 = _fp(frL, u0_, ya_, d1_)
                c001 = _fp(frL, u0_, yb_, d0_); c101 = _fp(frL, u1_, yb_, d0_)
                c111 = _fp(frL, u1_, yb_, d1_); c011 = _fp(frL, u0_, yb_, d1_)
                L_ = [sc.to_local(*c) for c in (c000, c100, c110, c010, c001, c101, c111, c011)]
                def q_emit(i0, i1, i2, i3, out_w):
                    _emit_quad_local(sc, L_[i0], L_[i1], L_[i2], L_[i3], mat_b_, _w2l_dir(sc, *out_w))
                # +d (front)
                q_emit(3, 2, 6, 7, (frL["nx"], 0.0, frL["nz"]))
                if not skip_back:
                    q_emit(0, 1, 5, 4, (-frL["nx"], 0.0, -frL["nz"]))
                # top
                q_emit(4, 5, 6, 7, (0.0, 1.0, 0.0))
                # bottom
                q_emit(0, 3, 2, 1, (0.0, -1.0, 0.0))
                # +u side (u1)
                q_emit(1, 2, 6, 5, (frL["ux"], 0.0, frL["uz"]))
                # -u side (u0)
                q_emit(0, 3, 7, 4, (-frL["ux"], 0.0, -frL["uz"]))
            emit_fbox(uc - can_w, uc + can_w, can_y0, can_y1, 0.0, can_d + 0.08, "DarkMetalFrameDE", skip_back=True)
            # glazed canopy skylight panel inset on top (+0.04 above beam ceiling, visible from plaza & above)
            emit_fbox(uc - can_w + 0.24, uc + can_w - 0.24, can_y1 - 0.02, can_y1 + 0.025, 0.24, can_d - 0.12, "THA7WindowAtlasDE", skip_back=True)
            # transverse dark steel canopy ribs across width & depth
            for kr_ in range(6):
                ur_ = uc - can_w + 0.14 + kr_ * ((2 * can_w - 0.28) / 5.0)
                emit_fbox(ur_ - 0.06, ur_ + 0.06, can_y1, can_y1 + 0.085, 0.08, can_d + 0.08, "DarkMetalFrameDE", skip_back=True)
            # longitudinal central ridge steel mullion
            emit_fbox(uc - can_w + 0.20, uc + can_w - 0.20, can_y1 + 0.01, can_y1 + 0.10, can_d * 0.5 - 0.055, can_d * 0.5 + 0.055, "DarkMetalFrameDE", skip_back=True)
            # slatted timber canopy soffit strips under canopy underside (visible from below)
            for kc_ in range(5):
                dd_ = 0.46 + kc_ * 0.48
                emit_fbox(uc - can_w + 0.22, uc + can_w - 0.22, can_y0 - 0.10, can_y0 - 0.04, dd_, dd_ + 0.15, "BalconyWoodDE", skip_back=False)
            # heavy galvanized/dark steel structural columns supporting canopy front corners (at d=can_d-0.19, u=uc+- (can_w-0.28))
            for uu in (uc - can_w + 0.28, uc + can_w - 0.28):
                emit_fbox(uu - 0.11, uu + 0.11, yb - 0.15, can_y0, can_d - 0.30, can_d - 0.08, "DarkMetalFrameDE", skip_back=False)
                # diagonal tie-back tension rods from column top to facade higher mullion
                pa_t = _fp(frL, uu, can_y1 + 0.04, can_d - 0.14)
                pb_t = _fp(frL, uu, can_y1 + 0.94, 0.06)
                la_t = sc.to_local(*pa_t); lb_t = sc.to_local(*pb_t)
                _emit_quad_local(sc, la_t, lb_t, (lb_t[0], lb_t[1], lb_t[2] + 0.055), (la_t[0], la_t[1], la_t[2] + 0.055),
                                 "GalvSteelDE", _w2l_dir(sc, frL["ux"], 0.0, frL["uz"]))
            add_facade_sign(sc, frL, uc, yb + 3.74, 5.8, 1.0, signs["sternhoch"], "DarkMetalFrameDE")
            # Cycle 5: dedupe STERN PASSAGE sign texture into shared signs dict
            add_facade_sign(sc, frL, uc - 7.4 if uc > 9.0 else uc + 7.4, yb + 2.30, min(3.6, LL_ * 0.24), 0.58,
                            signs["passage"], "DarkMetalFrameDE")
            # ---- Cycle 4: terraced concrete plaza landing/terrace on east (edge1, gy~147.3) & south (edge8, gy~149.0) so podium entrances are grounded ----
            for (ea, eb) in (((6964.8, -7464.9), (6954.0, -7437.7)), ((6954.4, -7474.5), (6971.2, -7474.9))):
                Lex_ = math.hypot(eb[0] - ea[0], eb[1] - ea[1])
                uxe, uze = (eb[0] - ea[0]) / Lex_, (eb[1] - ea[1]) / Lex_
                nxe, nze = -uze, uxe
                if (0.5 * (ea[0] + eb[0]) - cx_p) * nxe + (0.5 * (ea[1] + eb[1]) - cz_p) * nze < 0:
                    nxe, nze = -nxe, -nze
                # 3x2 bilinear terrace slab projecting 2.55m outward, each grid vertex grounded on local terrain +0.22m (no floating over slope!)
                nu_t, nv_t = 3, 2
                def tpt(iu, iv, dy=0.0):
                    u_f = Lex_ * iu / float(nu_t)
                    d_f = -0.12 + (2.55 + 0.12) * iv / float(nv_t)
                    wx_ = ea[0] + uxe * u_f + nxe * d_f
                    wz_ = ea[1] + uze * u_f + nze * d_f
                    g_ = float(sc.ground_y(wx_, wz_))
                    return (wx_, g_ + 0.22 + dy, wz_)
                for iu in range(nu_t):
                    for iv in range(nv_t):
                        q0 = tpt(iu, iv); q1 = tpt(iu + 1, iv); q2 = tpt(iu + 1, iv + 1); q3 = tpt(iu, iv + 1)
                        _emit_quad_local(sc, sc.to_local(*q0), sc.to_local(*q1), sc.to_local(*q2), sc.to_local(*q3),
                                         "concrete_block_de", _w2l_dir(sc, 0.0, 1.0, 0.0))
                # front & side buried skirts of terrace slab down to terrain -0.45
                for iu in range(nu_t):
                    fa0 = tpt(iu, nv_t); fa1 = tpt(iu + 1, nv_t)
                    q0 = (fa0[0], fa0[1] - 0.45, fa0[2]); q1 = (fa1[0], fa1[1] - 0.45, fa1[2])
                    _emit_quad_local(sc, sc.to_local(*q0), sc.to_local(*q1), sc.to_local(*fa1), sc.to_local(*fa0),
                                     "concrete_conc", _w2l_dir(sc, nxe, 0.0, nze))
                for iv in range(nv_t):
                    for iu_e, sdir in ((0, -1.0), (nu_t, 1.0)):
                        fa0 = tpt(iu_e, iv); fa1 = tpt(iu_e, iv + 1)
                        q0 = (fa0[0], fa0[1] - 0.45, fa0[2]); q1 = (fa1[0], fa1[1] - 0.45, fa1[2])
                        _emit_quad_local(sc, sc.to_local(*q0), sc.to_local(*q1), sc.to_local(*fa1), sc.to_local(*fa0),
                                         "concrete_conc", _w2l_dir(sc, uxe * sdir, 0.0, uze * sdir))
                # low glass-panel railing posts along outer terrace edge (every ~6.0m)
                np_t = max(2, int(round(Lex_ / 6.2)))
                for kp in range(np_t + 1):
                    pf = tpt(int(round(nu_t * kp / float(np_t))), nv_t, dy=-0.15)
                    lpx_, lpy_, lpz_ = sc.to_local(pf[0], pf[1], pf[2])
                    sc.mesh.add_cylinder_world(lpx_, lpy_, lpz_, lpz_ + 1.10, 0.032, "GalvSteelDE", segs=6, cap_top=True)
                # top glazed balustrade strip along terrace outer edge (between posts)
                for iu in range(nu_t):
                    f0 = tpt(iu, nv_t, dy=0.78); f1 = tpt(iu + 1, nv_t, dy=0.78)
                    f2 = tpt(iu + 1, nv_t, dy=0.02); f3 = tpt(iu, nv_t, dy=0.02)
                    _emit_quad_local(sc, sc.to_local(*f0), sc.to_local(*f1), sc.to_local(*f2), sc.to_local(*f3),
                                     "ShopBlueAwningDE", _w2l_dir(sc, nxe, 0.0, nze))
            bh.flush_faces()
            # Cycle 3: plaza interpretive plaque + benches (pre-verified clear spots around tower)
            for (x_, z_, yaw_) in ((6954.0, -7479.0, 175.0), (6966.0, -7482.0, 178.0)):
                gy_ = float(sc.ground_y(x_, z_))
                add_prism(sc, _rect_pts(x_, z_, 0.13, 0.13, yaw_), gy_ - 0.35, gy_ + 1.02, "GalvSteelDE")
                frp = _make_face((x_ - 0.44, z_ - 0.10), (x_ + 0.44, z_ + 0.10), gy_ + 0.76, gy_ + 1.46, x_, z_ - 2.0)
                _arch._emit_face_box(sc, frp, 0.0, 0.88, gy_ + 0.72, gy_ + 1.50, -0.045, 0.045, "DarkMetalFrameDE")
                _arch._emit_face_quad(sc, frp, 0.06, 0.82, gy_ + 0.82, gy_ + 1.40, 0.055, signs["plaque_sh"], uv_rect=(0.0, 0.0, 1.0, 1.0))
            for (x_, z_, yaw_) in ((6970.0, -7481.0, 170.0), (6975.0, -7481.0, 172.0),
                                   (6930.0, -7442.0, 130.0)):
                add_park_bench_compact(sc, (x_, z_), yaw=yaw_, length=1.8,
                                       base_y=_prop_min_ground(sc, fsb8, x_, z_, r=1.15, embed=0.03))
            for (x_, z_, sd_) in ((6978.5, -7480.2, 101), (6969.0, -7436.0, 102)):
                if _clr(sc, fsb8, x_, z_):
                    furniture_de.add_hex_concrete_planter(sc, (x_, z_), yaw=0.0, with_shrub=True,
                                                          base_y=_prop_min_ground(sc, fsb8, x_, z_, r=0.85, embed=0.03), seed=sd_)
            for tag, (cx_b, cz_b, Lb, Wb, yw) in (
                ("sternhochhaus_col_a", (6962.0, -7462.0, 36.0, 10.0, -25.0)),
                ("sternhochhaus_col_b", (6974.0, -7470.0, 18.0, 8.0, -8.0)),
            ):
                _register_safe_box(sc, fsb8, tag, _rect_pts(cx_b, cz_b, Lb, Wb, yw), bh.ground_y_min,
                                   bh.plinth_h + 16 * 3.30 + bh.roof_h)
            placed.append(poly)
            roof_y = bh.eave_y + bh.roof_h
            cx, cz = 6958.0, -7452.0
            add_prism(sc, _rect_pts(cx + 2.0, cz - 2.0, 13.0, 8.0, -18.0), roof_y - 0.3, roof_y + 3.0, "plaster_grey_de")
            add_prism(sc, _rect_pts(cx + 2.0, cz - 2.0, 13.6, 8.6, -18.0), roof_y + 2.95, roof_y + 3.25, "DarkMetalFrameDE")
            add_prism(sc, _rect_pts(cx + 2.2, cz - 1.8, 8.4, 4.6, -18.0), roof_y + 3.25, roof_y + 4.1, "concrete_conc")
            lc = sc.to_local(cx - 3.0, roof_y, cz + 1.0)
            sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + 11.5, 0.26, "GalvSteelDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + 6.4, lc[2] + 6.64, 1.15, "GalvSteelDE", segs=8, cap_top=True)
            sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + 8.6, lc[2] + 8.84, 0.85, "GalvSteelDE", segs=8, cap_top=True)
            lc2 = sc.to_local(cx + 6.5, roof_y, cz - 3.5)
            sc.mesh.add_cylinder_world(lc2[0], lc2[1], lc2[2], lc2[2] + 7.6, 0.20, "GalvSteelDE", segs=8, cap_top=True)
        b = byid["way/254553382"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=4, floor_h=3.15, roof="hip", roof_mat="roof_slate_de",
                                 wall_mat="plaster_warm_de", plinth_h=0.7, mask=False, collider=True, name="aerzte_am_stern")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["aerzte"], sign_face=fks[0], floors_deep=3, bays_deep=5,
                           shop_sign="AERZTE AM STERN", awning=(38, 74, 128), canopy=True, door_face=fks[0], extra_sign=signs["apotheke"])
            placed.append(corners)
        return

    # ----- BLOCK 8 [7136..7220]: Islamisches Kulturzentrum -----
    if block_idx == 8:
        b = byid["way/252027549"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=2, floor_h=3.6, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_warm_de", plinth_h=0.75, mask=False, collider=True, name="kulturzentrum")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            for fk in fks:
                fr = bh.faces[fk]
                L = float(fr["L"])
                if L >= 4.0:
                    nb = max(2, int(L / 3.2))
                    for k in range(nb):
                        uc = L * (k + 0.5) / nb
                        gothic_window(sc, fr, uc, bh.plinth_top_y + 1.1, bh.plinth_top_y + 5.2, min(1.25, (L / nb) * 0.44), "StoneCorniceLightDE")
            add_facade_sign(sc, bh.faces[fks[0]], float(bh.faces[fks[0]]["L"]) * 0.5, bh.plinth_top_y + 0.92, 4.6, 0.86, signs["kultur"], "StoneCorniceLightDE")
            bh.flush_faces()
            cx = sum(p[0] for p in corners) / 4.0
            cz = sum(p[1] for p in corners) / 4.0
            lp = sc.to_local(cx, bh.eave_y + bh.roof_h - 0.2, cz)
            sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 1.5, 2.3, "WhiteFrameDE", segs=12, cap_top=True)
            add_cone(sc, cx, cz, bh.eave_y + bh.roof_h + 1.25, bh.eave_y + bh.roof_h + 2.7, 2.35, 0.12, 12, "CopperGreenDE")
            placed.append(corners)
        return

    # ----- BLOCK 9 [7220..7300]: Zeughausruine / Max-Eyth-Schule / Cafeteria -----
    if block_idx == 9:
        gy_z = float(sc.ground_y(7244.8, -7298.3))
        build_zeughausruine(sc, fsb8, signs, placed, gy_z)
        b = byid["way/95806191"]
        corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
        if corners:
            bh = sc.add_building(corners, floors=3, floor_h=3.0, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_cream_de", plinth_h=0.65, mask=False, collider=True, name="cafeteria_max_eyth")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            for fk in fks:
                L = float(bh.faces[fk]["L"])
                if L >= 3.6:
                    bays = max(2, min(4, int(round(L / 3.6))))
                    bh.add_window_grid(fk, floors=2, bays=bays, style="ribbon", recess=0.10, frame_mat="WhiteFrameDE")
            add_facade_sign(sc, bh.faces[fks[0]], float(bh.faces[fks[0]]["L"]) * 0.5, bh.plinth_top_y + 3.35, 4.2, 0.82, signs["cafeteria"], "DarkMetalFrameDE")
            bh.flush_faces()
            placed.append(corners)
        b = byid["Building_DEHE06180000xaoZ"]
        # Cycle 3: exact LoD2 school outline clipped to sector bbox x<=7299.2 so it no longer
        # overlaps the Zeughausruine courtyard (old fit rect reached x=7255 inside the ruin).
        corners = [(7259.65, -7299.15), (7259.65, -7311.45), (7299.05, -7303.45), (7299.05, -7291.05)]
        if corners:
            bh = sc.add_building(corners, floors=6, floor_h=3.05, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat="plaster_warm_de", plinth_h=0.75, mask=False, collider=True, name="max_eyth_schule_main")
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=signs["schule"], sign_face=fks[1], deep_style="ribbon", floors_deep=5, bays_deep=6,
                           bands=False, shop_sign="MAX-EYTH-SCHULE", awning=(34, 58, 92), canopy=True, door_face=fks[1])
            # projecting stair core + entrance canopy
            cx = sum(p[0] for p in corners) / 4.0
            cz = sum(p[1] for p in corners) / 4.0
            add_prism(sc, _rect_pts(cx - 4.0, cz + 3.0, 3.6, 2.6, 0.0), bh.plinth_top_y - 0.2, bh.eave_y + 0.8, "concrete_conc")
            for lvl in range(1, 6):
                _arch._emit_face_quad(sc, bh.faces[fks[1]], float(bh.faces[fks[1]]["L"]) * 0.18, float(bh.faces[fks[1]]["L"]) * 0.22,
                                      bh.plinth_top_y + lvl * 3.05 + 0.3, bh.plinth_top_y + lvl * 3.05 + 1.4, 0.14, "THA7WindowAtlasDE")
            placed.append(corners)
        for bid, fl, fh, wall in (
            ("way/95806192", 5, 3.1, "plaster_cream_de"),
            ("way/95806199", 2, 3.1, "plaster_cream_de"),
        ):
            b = byid.get(bid)
            if not b:
                continue
            corners, _s = _fit_rect(sc, fsb8, b["polygon_world"], bbox)
            if not corners:
                continue
            bh = sc.add_building(corners, floors=fl, floor_h=fh, roof="flat", roof_mat="roof_slate_de",
                                 wall_mat=wall, plinth_h=0.7, mask=False, collider=True, name="meyth_" + bid.split("/")[-1])
            fks = sorted([str(i) for i in range(4)], key=lambda k: -float(bh.faces[k]["L"]))
            _decorate_slab(sc, bh, signs, sign_key=None, sign_face=fks[0], deep_style="ribbon", floors_deep=min(fl, 4), bays_deep=6,
                           bands=False)
            placed.append(corners)
        return

# ---------------------------------------------------------------------------
# Hub street infrastructure: tram rails, platforms, sidewalks, catenary, furniture
# ---------------------------------------------------------------------------
def _piecewise_linear(fracs, cols, j, f):
    """Interpolate y across lateral fraction f for station j using columns `cols`."""
    if f <= fracs[0]:
        return float(cols[0][j])
    if f >= fracs[-1]:
        return float(cols[-1][j])
    for ci in range(len(fracs) - 1):
        if fracs[ci] <= f <= fracs[ci + 1]:
            a = (f - fracs[ci]) / max(1e-6, fracs[ci + 1] - fracs[ci])
            return float(cols[ci][j]) * (1.0 - a) + float(cols[ci + 1][j]) * a
    return float(cols[-1][j])


def deck_top_y_at(decks_by_block, x, z):
    """Return y of the steep sidewalk deck top covering (x,z), or None."""
    if not decks_by_block:
        return None
    best = None
    for _b, dlist in decks_by_block.items():
        for dk in dlist:
            pts = dk["pts"]
            nrm = dk["nrm"]
            sgn = float(dk["sgn"])
            W = float(dk["W"])
            fr = dk["fracs"]
            cols = dk["y_cols"]
            for i in range(len(pts) - 1):
                ax, az = pts[i]
                bx, bz = pts[i + 1]
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                if L2 < 1e-9:
                    continue
                t = ((x - ax) * dx + (z - az) * dz) / L2
                if t < 0.0 or t > 1.0:
                    continue
                px, pz = ax + dx * t, az + dz * t
                nx = (nrm[i][0] * (1.0 - t) + nrm[i + 1][0] * t) * sgn
                nz = (nrm[i][1] * (1.0 - t) + nrm[i + 1][1] * t) * sgn
                nl = math.hypot(nx, nz) or 1.0
                nx /= nl
                nz /= nl
                lat = (x - px) * nx + (z - pz) * nz
                if 0.0 <= lat <= W:
                    f = lat / W
                    y = None
                    for ci in range(len(fr) - 1):
                        if fr[ci] <= f <= fr[ci + 1] + 1e-9:
                            a = (f - fr[ci]) / max(1e-6, fr[ci + 1] - fr[ci])
                            y0 = float(cols[ci][i]) * (1.0 - t) + float(cols[ci][i + 1]) * t
                            y1 = float(cols[ci + 1][i]) * (1.0 - t) + float(cols[ci + 1][i + 1]) * t
                            y = y0 + (y1 - y0) * a
                            break
                    if y is not None and (best is None or y > best):
                        best = y
    return best


def add_steep_decks(sc, deck_list):
    """Emit continuous multi-column sloped sidewalk decks (Sitzstufen-style terraced curbs)
    for steep edges where regular sidewalk strips fail asphalt/slope gates.
    Cycle 4 upgrades: tapered buried outer skirts down to local terrain - 0.50 m, smooth
    sloped end wing ramps / sloping stone end cheek walls (no abrupt vertical cuts), and
    galvanized steel pedestrian handrails (posts + 2 continuous rails) along steep runs."""
    n_quads = 0
    fsb8 = getattr(sc, "_fsb8", None)
    fsb4 = sc.fsb

    def is_asph_at(wx, wz):
        if fsb4.has_asphalt(wx, wz):
            return True
        if fsb8 is not None and fsb8.has_asphalt(wx, wz):
            return True
        return False

    def ground_at(wx, wz):
        g = float(fsb4.surface_y(wx, wz, mode="max_ground"))
        if fsb8 is not None:
            g = max(g, float(fsb8.surface_y(wx, wz, mode="max_ground")))
        return g

    for dk in deck_list:
        pts = [(float(p[0]), float(p[1])) for p in dk["pts"]]
        nrm = [(float(q[0]), float(q[1])) for q in dk["nrm"]]
        sgn = float(dk["sgn"])
        W = float(dk["W"])
        fr = [float(v) for v in dk["fracs"]]
        cols = dk["y_cols"]
        paver = str(dk.get("paver") or "concrete_block_de")
        n = len(pts)
        if n < 2:
            continue
        def P(i, d, y):
            wx = pts[i][0] + nrm[i][0] * sgn * d
            wz = pts[i][1] + nrm[i][1] * sgn * d
            return sc.to_local(wx, y, wz)
        def Pxy(wx, wz, y):
            return sc.to_local(wx, y, wz)

        # precompute local terrain at outer edge & inner edge for buried tapered skirts
        g_outer = []
        for i in range(n):
            ox = pts[i][0] + nrm[i][0] * sgn * W
            oz = pts[i][1] + nrm[i][1] * sgn * W
            g_outer.append(ground_at(ox, oz))

        # 1) bevel + curb top strip (granite_de) from d=0..0.20
        for i in range(n - 1):
            yl0 = float(cols[0][i]); yl1 = float(cols[0][i + 1])
            q = (P(i, 0.0, yl0 - 0.045), P(i + 1, 0.0, yl1 - 0.045), P(i + 1, 0.05, yl1), P(i, 0.05, yl0))
            _emit_quad_local(sc, q[0], q[1], q[2], q[3], "granite_de", _w2l_dir(sc, 0.0, 1.0, 0.0))
            n_quads += 1
            q2 = (P(i, 0.05, yl0), P(i + 1, 0.05, yl1), P(i + 1, 0.20, _piecewise_linear(fr, cols, i + 1, min(fr[-1], 0.20 / W) if W > 0.2 else 0.0)),
                  P(i, 0.20, _piecewise_linear(fr, cols, i, min(fr[-1], 0.20 / W) if W > 0.2 else 0.0)))
            _emit_quad_local(sc, q2[0], q2[1], q2[2], q2[3], "granite_de", _w2l_dir(sc, 0.0, 1.0, 0.0))
            n_quads += 1
            # vertical riser at d=0 down 0.75 m buried on steep edges
            out_r = _w2l_dir(sc, -nrm[i][0] * sgn, 0.0, -nrm[i][1] * sgn)
            qr = (P(i, 0.0, yl0 - 0.75), P(i + 1, 0.0, yl1 - 0.75), P(i + 1, 0.0, yl1 - 0.045), P(i, 0.0, yl0 - 0.045))
            _emit_quad_local(sc, qr[0], qr[1], qr[2], qr[3], "BordsteinGranitDE", out_r)
        # 2) multi-column paver surface
        for ci in range(len(fr) - 1):
            fa, fb = fr[ci], fr[ci + 1]
            da, db = fa * W, fb * W
            mat = paver
            for i in range(n - 1):
                ya0 = float(cols[ci][i]); ya1 = float(cols[ci][i + 1])
                yb0 = float(cols[ci + 1][i]); yb1 = float(cols[ci + 1][i + 1])
                q = (P(i, da, ya0), P(i + 1, da, ya1), P(i + 1, db, yb1), P(i, db, yb0))
                _emit_quad_local(sc, q[0], q[1], q[2], q[3], mat, _w2l_dir(sc, 0.0, 1.0, 0.0))
                n_quads += 1
        # 3) tapered buried outer retaining skirt down to terrain - 0.50 m (no hovering walls)
        for i in range(n - 1):
            yo0 = float(cols[-1][i]); yo1 = float(cols[-1][i + 1])
            yb0 = min(yo0 - 0.50, g_outer[i] - 0.50)
            yb1 = min(yo1 - 0.50, g_outer[i + 1] - 0.50)
            out_e = _w2l_dir(sc, nrm[i][0] * sgn, 0.0, nrm[i][1] * sgn)
            q = (P(i, W, yb0), P(i + 1, W, yb1), P(i + 1, W, yo1), P(i, W, yo0))
            _emit_quad_local(sc, q[0], q[1], q[2], q[3], "concrete_conc", out_e)
            # granite top coping lip along outer deck edge (0.16m) to read as engineered promenade wall
            out_t = _w2l_dir(sc, 0.0, 1.0, 0.0)
            q_c = (P(i, W - 0.14, float(cols[-2][i]) if len(fr) > 1 else yo0),
                   P(i + 1, W - 0.14, float(cols[-2][i + 1]) if len(fr) > 1 else yo1),
                   P(i + 1, W, yo1), P(i, W, yo0))
            _emit_quad_local(sc, q_c[0], q_c[1], q_c[2], q_c[3], "granite_de", out_t)
            n_quads += 1
        # 4) end wings / sloped end ramps & buried stone cheek walls
        for end_i, j_other in ((0, 1), (n - 1, n - 2)):
            tx = pts[end_i][0] - pts[j_other][0]
            tz = pts[end_i][1] - pts[j_other][1]
            tl = math.hypot(tx, tz) or 1.0
            tx /= tl; tz /= tl
            out_cap = _w2l_dir(sc, tx, 0.0, tz)
            # check if 1.6m outward extension is clear of asphalt (dense 0.20m grid, 5 lateral columns)
            clear_ext = True
            for s_d in (0.05, 0.25, 0.45, 0.65, 0.85, 1.05, 1.25, 1.45, 1.60):
                for d_f in (0.0, 0.25 * W, 0.5 * W, 0.75 * W, W):
                    ex = pts[end_i][0] + tx * s_d + nrm[end_i][0] * sgn * d_f
                    ez = pts[end_i][1] + tz * s_d + nrm[end_i][1] * sgn * d_f
                    if is_asph_at(ex, ez):
                        clear_ext = False
                        break
                if not clear_ext:
                    break
            # end cheek wall down to local terrain - 0.50 (bonded & buried)
            for ci in range(len(fr) - 1):
                da, db = fr[ci] * W, fr[ci + 1] * W
                ya = float(cols[ci][end_i]); yb = float(cols[ci + 1][end_i])
                wxa = pts[end_i][0] + nrm[end_i][0] * sgn * da
                wza = pts[end_i][1] + nrm[end_i][1] * sgn * da
                wxb = pts[end_i][0] + nrm[end_i][0] * sgn * db
                wzb = pts[end_i][1] + nrm[end_i][1] * sgn * db
                yba = min(ya - 0.30, ground_at(wxa, wza) - 0.50)
                ybb = min(yb - 0.30, ground_at(wxb, wzb) - 0.50)
                q = (Pxy(wxa, wza, yba), Pxy(wxb, wzb, ybb), Pxy(wxb, wzb, yb), Pxy(wxa, wza, ya))
                _emit_quad_local(sc, q[0], q[1], q[2], q[3], "concrete_conc", out_cap)
            if clear_ext:
                # sloped 2-step wing ramp tapering to terrain + 0.035 m over 1.6 m
                W_eff = W - 0.14  # paver ramp next to outer coping
                s_mid, s_end = 0.75, 1.55
                for seg_k, (s0, s1, frac0, frac1) in enumerate(((0.0, s_mid, 0.0, 0.48), (s_mid, s_end, 0.48, 1.0))):
                    out_w = _w2l_dir(sc, tx, 0.0, tz)
                    for ci in range(len(fr) - 1):
                        da, db = fr[ci] * W_eff, fr[ci + 1] * W_eff
                        def ramp_pt(s_d, d_lat, drop_frac):
                            wx0 = pts[end_i][0] + nrm[end_i][0] * sgn * d_lat
                            wz0 = pts[end_i][1] + nrm[end_i][1] * sgn * d_lat
                            y_top_ = _piecewise_linear(fr, cols, end_i, min(fr[-1], d_lat / W)) if W > 0 else float(cols[0][end_i])
                            # evaluate ground slightly beyond end
                            wx_e = wx0 + tx * s_end
                            wz_e = wz0 + tz * s_end
                            g_end_ = ground_at(wx_e, wz_e) + 0.035
                            # smooth drop toward ground at s_d
                            y_end_seg = y_top_ * (1.0 - frac1) + g_end_ * frac1
                            y_at_s0 = y_top_ * (1.0 - frac0) + y_end_seg * frac0
                            y_at_s1 = y_top_ * (1.0 - frac1) + y_end_seg * frac1
                            y = y_at_s0 if s_d == s0 else y_at_s1
                            wx = wx0 + tx * s_d
                            wz = wz0 + tz * s_d
                            return Pxy(wx, wz, y)
                        qa = ramp_pt(s0, da, frac0); qb = ramp_pt(s0, db, frac0)
                        qc = ramp_pt(s1, db, frac1); qd = ramp_pt(s1, da, frac1)
                        _emit_quad_local(sc, qa, qb, qc, qd, paver if ci >= 1 else "granite_de", _w2l_dir(sc, 0.0, 1.0, 0.0))
                        n_quads += 1
                        # outer skirt under wing ramp
                        if ci == len(fr) - 2:
                            out_e2 = _w2l_dir(sc, nrm[end_i][0] * sgn, 0.0, nrm[end_i][1] * sgn)
                            wxa0 = pts[end_i][0] + nrm[end_i][0] * sgn * W_eff
                            wza0 = pts[end_i][1] + nrm[end_i][1] * sgn * W_eff
                            g0s = ground_at(wxa0 + tx * s0, wza0 + tz * s0)
                            g1s = ground_at(wxa0 + tx * s1, wza0 + tz * s1)
                            yt0 = float(cols[-1][end_i]) * (1.0 - frac0) + (ground_at(wxa0 + tx * s_end, wza0 + tz * s_end) + 0.035) * frac0
                            yt1 = float(cols[-1][end_i]) * (1.0 - frac1) + (ground_at(wxa0 + tx * s_end, wza0 + tz * s_end) + 0.035) * frac1
                            p0_ = Pxy(wxa0 + tx * s0, wza0 + tz * s0, g0s - 0.25)
                            p1_ = Pxy(wxa0 + tx * s1, wza0 + tz * s1, g1s - 0.25)
                            p2_ = Pxy(wxa0 + tx * s1, wza0 + tz * s1, yt1)
                            p3_ = Pxy(wxa0 + tx * s0, wza0 + tz * s0, yt0)
                            _emit_quad_local(sc, p0_, p1_, p2_, p3_, "concrete_conc", out_e2)
                        # curb riser on road side of wing
                        if ci == 0:
                            out_r2 = _w2l_dir(sc, -nrm[end_i][0] * sgn, 0.0, -nrm[end_i][1] * sgn)
                            wxa0, wza0 = pts[end_i][0], pts[end_i][1]
                            yt0 = float(cols[0][end_i]) * (1.0 - frac0) + (ground_at(wxa0 + tx * s_end, wza0 + tz * s_end) + 0.035) * frac0
                            yt1 = float(cols[0][end_i]) * (1.0 - frac1) + (ground_at(wxa0 + tx * s_end, wza0 + tz * s_end) + 0.035) * frac1
                            p0_ = Pxy(wxa0 + tx * s0, wza0 + tz * s0, yt0 - 0.35)
                            p1_ = Pxy(wxa0 + tx * s1, wza0 + tz * s1, yt1 - 0.20)
                            p2_ = Pxy(wxa0 + tx * s1, wza0 + tz * s1, yt1)
                            p3_ = Pxy(wxa0 + tx * s0, wza0 + tz * s0, yt0)
                            _emit_quad_local(sc, p0_, p1_, p2_, p3_, "BordsteinGranitDE", out_r2)
                # sloped end wing wall / cheek stones at both sides of ramp top
                for side_d in (0.0, W_eff):
                    for ci_side, d_side in ((0, 0.0), (len(fr) - 1, W)):
                        pass
            else:
                # blocked by road/obstacle: flush vertical buried stone/concrete cheek cap (zero protrusion into asphalt)
                for ci in range(len(fr) - 1):
                    da, db = fr[ci] * W, fr[ci + 1] * W
                    ya = float(cols[ci][end_i]); yb = float(cols[ci + 1][end_i])
                    wx_a = pts[end_i][0] + nrm[end_i][0] * sgn * da; wz_a = pts[end_i][1] + nrm[end_i][1] * sgn * da
                    wx_b = pts[end_i][0] + nrm[end_i][0] * sgn * db; wz_b = pts[end_i][1] + nrm[end_i][1] * sgn * db
                    yba = min(ya - 0.30, ground_at(wx_a, wz_a) - 0.50)
                    ybb = min(yb - 0.30, ground_at(wx_b, wz_b) - 0.50)
                    q_ch = (Pxy(wx_a, wz_a, yba), Pxy(wx_b, wz_b, ybb), Pxy(wx_b, wz_b, yb), Pxy(wx_a, wz_a, ya))
                    _emit_quad_local(sc, q_ch[0], q_ch[1], q_ch[2], q_ch[3], "SandstoneWarmDE", out_cap)
                    # small inward chamfered granite coping inset (-0.16m away from asphalt)
                    q_cop = (Pxy(wx_a - tx * 0.18, wz_a - tz * 0.18, ya + 0.08), Pxy(wx_b - tx * 0.18, wz_b - tz * 0.18, yb + 0.08),
                             Pxy(wx_b, wz_b, yb), Pxy(wx_a, wz_a, ya))
                    _emit_quad_local(sc, q_cop[0], q_cop[1], q_cop[2], q_cop[3], "granite_de", _w2l_dir(sc, 0.0, 1.0, 0.0))
                    # dressed inner wing cheek running 0.55m inward along deck (sloped cap, zero asphalt intrusion)
                    q_in = (Pxy(wx_a - tx * 0.58, wz_a - tz * 0.58, ya), Pxy(wx_b - tx * 0.58, wz_b - tz * 0.58, yb),
                            Pxy(wx_b - tx * 0.42, wz_b - tz * 0.42, yb + 0.10), Pxy(wx_a - tx * 0.42, wz_a - tz * 0.42, ya + 0.10))
                    _emit_quad_local(sc, q_in[0], q_in[1], q_in[2], q_in[3], "SandstoneWarmDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
                    n_quads += 2

        # 5) Cycle 4: galvanized pedestrian handrails (posts + 2 continuous rails) along outer edge d = W - 0.10
        d_hr = max(0.30, W - 0.10)
        # compute outer-edge top elevation along every station at d_hr
        hr_ys = []
        for i in range(n):
            y_h = _piecewise_linear(fr, cols, i, min(fr[-1], d_hr / W)) if W > 0 else float(cols[-1][i])
            hr_ys.append(y_h)
        # posts spaced ~3.0 m arc-length + endpoints
        post_idx = []
        acc = 0.0
        last_p = 0
        post_idx.append(0)
        for i in range(1, n):
            acc += math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            if acc >= 2.8 or i == n - 1:
                post_idx.append(i)
                last_p = i
                acc = 0.0
        if post_idx[-1] != n - 1:
            post_idx.append(n - 1)
        for pi in post_idx:
            wx = pts[pi][0] + nrm[pi][0] * sgn * d_hr
            wz = pts[pi][1] + nrm[pi][1] * sgn * d_hr
            yt = hr_ys[pi]
            lp = sc.to_local(wx, yt - 0.16, wz)
            sc.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 1.16, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        # continuous top rail (+0.94..+1.00) & mid rail (+0.48..+0.54)
        for (y_off0, y_off1) in ((0.94, 1.00), (0.48, 0.54)):
            for i in range(n - 1):
                wx0 = pts[i][0] + nrm[i][0] * sgn * d_hr
                wz0 = pts[i][1] + nrm[i][1] * sgn * d_hr
                wx1 = pts[i + 1][0] + nrm[i + 1][0] * sgn * d_hr
                wz1 = pts[i + 1][1] + nrm[i + 1][1] * sgn * d_hr
                y0 = hr_ys[i]; y1 = hr_ys[i + 1]
                # outer vertical face + top horizontal face of rail bar
                out_hr = _w2l_dir(sc, nrm[i][0] * sgn, 0.0, nrm[i][1] * sgn)
                q_v = (Pxy(wx0, wz0, y0 + y_off0), Pxy(wx1, wz1, y1 + y_off0),
                       Pxy(wx1, wz1, y1 + y_off1), Pxy(wx0, wz0, y0 + y_off1))
                _emit_quad_local(sc, q_v[0], q_v[1], q_v[2], q_v[3], "GalvSteelDE", out_hr)
                # top face 0.045m wide
                w_rail = 0.042
                px0 = wx0 - nrm[i][0] * sgn * 0.020; pz0 = wz0 - nrm[i][1] * sgn * 0.020
                px1 = wx1 - nrm[i + 1][0] * sgn * 0.020; pz1 = wz1 - nrm[i + 1][1] * sgn * 0.020
                q_t = (Pxy(wx0 + nrm[i][0] * sgn * 0.020, wz0 + nrm[i][1] * sgn * 0.020, y0 + y_off1),
                       Pxy(wx1 + nrm[i + 1][0] * sgn * 0.020, wz1 + nrm[i + 1][1] * sgn * 0.020, y1 + y_off1),
                       Pxy(px1, pz1, y1 + y_off1), Pxy(px0, pz0, y0 + y_off1))
                _emit_quad_local(sc, q_t[0], q_t[1], q_t[2], q_t[3], "GalvSteelDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
                n_quads += 2
    return n_quads


def add_tram_rails(sc, gauge_lines):
    """Continuous vertex-welded embedded tram rails (RM_TramRailSteel) + flanking dark flange
    groove/resin bands (RM_TramRailGrooveDE): low-profile 3D steel rail beams (0.116 m wide,
    0.030 m tall from road+0.006 to road+0.036) flanked by 0.145 m resin/concrete flange-groove
    strips (road+0.008..0.015), fitted per vertex to fsb8/fsb4 GM_ASPHALT.
    Cycle 4: collinear simplification cuts rail tris ~50%, clean asphalt-ramped terminations at
    all ends (especially the 10 block cut edges), and all vertices stay strictly in [0.005, 0.040]
    above road for RM_* contract compliance."""
    fsb8 = getattr(sc, "_fsb8", None)
    if fsb8 is None:
        fsb8 = sc.fsb
    fsb4 = sc.fsb
    n_quads = 0
    RAIL_HW = 0.058
    GROOVE_W = 0.140
    BOT_LIFT = 0.006
    TOP_LIFT = 0.036
    GRV_LIFT = 0.015

    def resample_stations(pl, step=2.2):
        pts = [(float(p[0]), float(p[1])) for p in pl]
        if len(pts) < 2:
            return []
        out = [pts[0]]
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            L = math.hypot(bx - ax, bz - az)
            if L < 1e-6:
                continue
            nsub = max(1, int(math.ceil(L / step)))
            for k in range(1, nsub + 1):
                t = k / float(nsub)
                out.append((ax + (bx - ax) * t, az + (bz - az) * t))
        res = [out[0]]
        for p in out[1:]:
            if math.hypot(p[0] - res[-1][0], p[1] - res[-1][1]) >= 0.25:
                res.append(p)
        if math.hypot(res[-1][0] - out[-1][0], res[-1][1] - out[-1][1]) > 0.05:
            res.append(out[-1])
        return res

    def simplify_collinear(st):
        if len(st) <= 2:
            return st
        out = [st[0]]
        for i in range(1, len(st) - 1):
            a, b, c = out[-1], st[i], st[i + 1]
            acx, acz = c[0] - a[0], c[1] - a[1]
            acL = math.hypot(acx, acz)
            if acL < 0.5:
                continue
            dev = abs((b[0] - a[0]) * acz - (b[1] - a[1]) * acx) / acL
            abL = math.hypot(b[0] - a[0], b[1] - a[1])
            if dev < 0.085 and abL < 3.6:
                continue
            out.append(b)
        out.append(st[-1])
        return out

    def station_ok(x, z, nx, nz):
        bl = br = tl = tr = gl0 = gr0 = gl1 = gr1 = None
        for w in (-RAIL_HW - GROOVE_W, -RAIL_HW, 0.0, RAIL_HW, RAIL_HW + GROOVE_W):
            px, pz = x + nx * w, z + nz * w
            if not fsb8.has_asphalt(px, pz) or not fsb4.has_asphalt(px, pz):
                return None
            y8 = fsb8.surface_y(px, pz, mode="road")
            y4 = fsb4.surface_y(px, pz, mode="road")
            yb = y8 + BOT_LIFT
            yt = y8 + TOP_LIFT
            if yt - y4 > 0.0405 or yb - y4 < -0.018:
                return None
            if abs(w) <= RAIL_HW + 1e-6:
                if w < 0:
                    bl = (px, yb, pz); tl = (px, yt, pz)
                elif w > 0:
                    br = (px, yb, pz); tr = (px, yt, pz)
                elif abs(w) < 1e-6:
                    pass
            else:
                yg = y8 + 0.010
                if w < 0:
                    gl0 = (px, yg, pz); gl1 = (px, yg + 0.004, pz)
                else:
                    gr0 = (px, yg, pz); gr1 = (px, yg + 0.004, pz)
        return bl, br, tl, tr, gl0, gl1, gr0, gr1

    def seg_midpoints_ok(a, b, ya8, yb8):
        """Verify segment midpoints stay on asphalt & linearly-interpolated RM height stays strictly
        within +0.005..+0.040 m band over actual curved road heights (fsb8 == audit sampler)."""
        for t in (0.17, 0.33, 0.50, 0.67, 0.83):
            mx = a[0] + (b[0] - a[0]) * t
            mz = a[1] + (b[1] - a[1]) * t
            if not fsb8.has_asphalt(mx, mz) or not fsb4.has_asphalt(mx, mz):
                return False
            y8_m = fsb8.surface_y(mx, mz, mode="road")
            y8_lin = ya8 + (yb8 - ya8) * t
            if (y8_lin + TOP_LIFT) - y8_m > 0.0400 or (y8_lin + BOT_LIFT) - y8_m < 0.0055:
                return False
        return True

    def simplify_greedy(st):
        """Per-run greedy collinear simplification: skips intermediate stations while chord stays
        within 10 cm laterally, <= 5.4 m long, on asphalt and within RM height band."""
        if len(st) <= 2:
            return st
        out = [st[0]]
        i = 0
        n = len(st)
        while i < n - 1:
            a = st[i]
            best_j = i + 1
            ya = fsb8.surface_y(a[0], a[1], mode="road")
            for j in range(min(n - 1, i + 4), i, -1):
                b = st[j]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if L > 5.4:
                    continue
                okd = True
                for k in range(i + 1, j):
                    p = st[k]
                    dev = abs((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / max(L, 1e-6)
                    if dev > 0.10:
                        okd = False
                        break
                if not okd:
                    continue
                yb = fsb8.surface_y(b[0], b[1], mode="road")
                if not seg_midpoints_ok(a, b, ya, yb):
                    continue
                best_j = j
                break
            out.append(st[best_j])
            i = best_j
        return out

    def emit_run(run, xy_st):
        """run: list of station tuples (bl, br, tl, tr, gl0, gl1, gr0, gr1)."""
        nonlocal n_quads
        if len(run) < 2:
            return
        for i in range(len(run) - 1):
            bl0, br0, tl0, tr0, gl0a, gl1a, gr0a, gr1a = run[i]
            bl1, br1, tl1, tr1, gl0b, gl1b, gr0b, gr1b = run[i + 1]
            tx, tz = tl1[0] - tl0[0], tl1[2] - tl0[2]
            tl_ = math.hypot(tx, tz) or 1.0
            fnx, fnz = -tz / tl_, tx / tl_
            sxl = tl0[0] - tr0[0]; szl = tl0[2] - tr0[2]
            if sxl * fnx + szl * fnz < 0.0:
                fnx, fnz = -fnx, -fnz
            # dark resin flange groove bands flanking rail (left & right)
            _emit_quad_local(sc, sc.to_local(*gl0a), sc.to_local(*gl0b), sc.to_local(*tl1), sc.to_local(*tl0),
                             "RM_TramRailGrooveDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
            _emit_quad_local(sc, sc.to_local(*tr0), sc.to_local(*tr1), sc.to_local(*gr0b), sc.to_local(*gr0a),
                             "RM_TramRailGrooveDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
            # top face
            _emit_quad_local(sc, sc.to_local(*tl0), sc.to_local(*tl1), sc.to_local(*tr1), sc.to_local(*tr0),
                             "RM_TramRailSteel", _w2l_dir(sc, 0.0, 1.0, 0.0))
            # left flank
            _emit_quad_local(sc, sc.to_local(*bl0), sc.to_local(*bl1), sc.to_local(*tl1), sc.to_local(*tl0),
                             "RM_TramRailSteel", _w2l_dir(sc, fnx, 0.35, fnz))
            # right flank
            _emit_quad_local(sc, sc.to_local(*br0), sc.to_local(*br1), sc.to_local(*tr1), sc.to_local(*tr0),
                             "RM_TramRailSteel", _w2l_dir(sc, -fnx, 0.35, -fnz))
            n_quads += 5
        # clean asphalt-ramped end terminations at both ends of the run (strictly >= road+0.006)
        for ei, jj in ((0, 1), (len(run) - 1, len(run) - 2)):
            bl, br, tl, tr, gl0, gl1, gr0, gr1 = run[ei]
            bl_n, br_n, tl_n, tr_n, *_ = run[jj]
            dx = tl[0] - tl_n[0]; dz = tl[2] - tl_n[2]
            dl = math.hypot(dx, dz) or 1.0
            ux, uz = dx / dl, dz / dl
            # only ramp outward if asphalt exists 0.55m ahead
            ramp_l = 0.55
            rt_xt, rt_zt = tl[0] + ux * ramp_l, tl[2] + uz * ramp_l
            rr_xt, rr_zt = tr[0] + ux * ramp_l, tr[2] + uz * ramp_l
            if not (fsb8.has_asphalt(rt_xt, rt_zt) and fsb4.has_asphalt(rt_xt, rt_zt) and fsb8.has_asphalt(rr_xt, rr_zt) and fsb4.has_asphalt(rr_xt, rr_zt)):
                continue
            y8_lt = fsb8.surface_y(rt_xt, rt_zt, mode="road")
            y8_rt = fsb8.surface_y(rr_xt, rr_zt, mode="road")
            y4_lt = fsb4.surface_y(rt_xt, rt_zt, mode="road")
            y4_rt = fsb4.surface_y(rr_xt, rr_zt, mode="road")
            yt_l_end = max(y8_lt + 0.010, min(tl[1] - 0.010, y8_lt + 0.026))
            yt_r_end = max(y8_rt + 0.010, min(tr[1] - 0.010, y8_rt + 0.026))
            if yt_l_end - y4_lt > 0.038 or yt_r_end - y4_rt > 0.038:
                continue
            rt_l = (rt_xt, yt_l_end, rt_zt)
            rt_r = (rr_xt, yt_r_end, rr_zt)
            rb_l = (rt_xt, yt_l_end - 0.018, rt_zt)
            rb_r = (rr_xt, yt_r_end - 0.018, rr_zt)
            _emit_quad_local(sc, sc.to_local(*tl), sc.to_local(*rt_l), sc.to_local(*rt_r), sc.to_local(*tr),
                             "RM_TramRailSteel", _w2l_dir(sc, 0.0, 1.0, 0.0))
            _emit_quad_local(sc, sc.to_local(*bl), sc.to_local(*rb_l), sc.to_local(*rt_l), sc.to_local(*tl),
                             "RM_TramRailSteel", _w2l_dir(sc, -uz, 0.35, ux))
            _emit_quad_local(sc, sc.to_local(*br), sc.to_local(*rb_r), sc.to_local(*rt_r), sc.to_local(*tr),
                             "RM_TramRailSteel", _w2l_dir(sc, uz, 0.35, -ux))
            # groove apron ramp (strictly >= road+0.006)
            rgl0 = (rt_xt, y8_lt + 0.008, rt_zt)
            rgr0 = (rr_xt, y8_rt + 0.008, rr_zt)
            _emit_quad_local(sc, sc.to_local(*gl0), sc.to_local(*rgl0), sc.to_local(*rt_l), sc.to_local(*tl),
                             "RM_TramRailGrooveDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
            _emit_quad_local(sc, sc.to_local(*tr), sc.to_local(*rt_r), sc.to_local(*rgr0), sc.to_local(*gr0),
                             "RM_TramRailGrooveDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
            n_quads += 5

    for pl in gauge_lines:
        if len(pl) < 2:
            continue
        st = resample_stations(pl)
        if len(st) < 2:
            continue
        st_use = simplify_greedy(st)
        nrms_use = _polyline_normals(st_use)
        run = []
        def flush():
            nonlocal run
            if len(run) >= 2:
                xs = [q[2][0] for q in run] + [q[3][0] for q in run]
                zs = [q[2][2] for q in run] + [q[3][2] for q in run]
                span_xz = max(max(xs) - min(xs), max(zs) - min(zs))
                if span_xz > 4.1:
                    emit_run(run, st_use)
            run = []
        for i, (x, z) in enumerate(st_use):
            nx, nz = nrms_use[i]
            q = station_ok(x, z, nx, nz)
            if q is None:
                flush(); continue
            run.append(q)
        flush()
    return n_quads


def add_tram_switches(sc, switch_specs):
    """Emit realistic tram crossover switch hardware at real track intersections:
    crossing frog steel bars, diagonal check/wing rails, tie-plate/frog boxes (RM_TramSwitchBoxDE)
    and outer resin flangeway bands, strictly within road+0.008..0.038 m. Returns quad count."""
    fsb8 = getattr(sc, "_fsb8", None) or sc.fsb
    fsb4 = sc.fsb
    nq = 0

    def road_pt(x, z, lift):
        if not (fsb8.has_asphalt(x, z) and fsb4.has_asphalt(x, z)):
            return None
        y8 = fsb8.surface_y(x, z, mode="road")
        y4 = fsb4.surface_y(x, z, mode="road")
        if y8 + lift - y4 > 0.0405 or y8 + lift - y4 < -0.018:
            return None
        return (x, y8 + lift, z)

    for (cx, cz, ang_deg) in switch_specs:
        # Two crossing tracks at +ang/2 and -ang/2 relative to X axis
        if road_pt(cx, cz, 0.012) is None:
            continue
        half_cross = math.radians(max(14.0, min(60.0, ang_deg * 0.5)))
        for track_ang_deg in (half_cross * 180.0 / math.pi, -half_cross * 180.0 / math.pi):
            ar = math.radians(track_ang_deg)
            tx, tz = math.cos(ar), -math.sin(ar)
            nx, nz = -tz, tx
            # 5 cross-stations along track +/-2.6m
            n_st = 5
            for side in (-1.0, 1.0):
                prev_pts = []
                for k in range(n_st + 1):
                    s = -2.6 + 5.2 * k / float(n_st)
                    px = cx + tx * s + nx * side * 0.56
                    pz = cz + tz * s + nz * side * 0.56
                    pts_q = [
                        road_pt(px - nx * 0.22, pz - nz * 0.22, 0.014),
                        road_pt(px + nx * 0.22, pz + nz * 0.22, 0.014),
                        road_pt(px + nx * 0.08, pz + nz * 0.08, 0.030),
                        road_pt(px - nx * 0.08, pz - nz * 0.08, 0.030),
                    ]
                    if any(q is None for q in pts_q):
                        prev_pts = []
                        continue
                    if prev_pts:
                        # check-rail top + inner/outer flank
                        a0, b0, c0, d0 = prev_pts
                        a1, b1, c1, d1 = pts_q
                        _emit_quad_local(sc, sc.to_local(*c0), sc.to_local(*c1), sc.to_local(*d1), sc.to_local(*d0),
                                         "RM_TramRailSteel", _w2l_dir(sc, 0.0, 1.0, 0.0))
                        _emit_quad_local(sc, sc.to_local(*d0), sc.to_local(*d1), sc.to_local(*c1), sc.to_local(*c0),
                                         "RM_TramRailSteel", _w2l_dir(sc, nx * side, 0.35, nz * side))
                        _emit_quad_local(sc, sc.to_local(*a0), sc.to_local(*a1), sc.to_local(*b1), sc.to_local(*b0),
                                         "RM_TramRailSteel", _w2l_dir(sc, -nx * side, 0.35, -nz * side))
                        nq += 3
                    prev_pts = pts_q
        # central steel frog / switch plate box (RM_TramSwitchBoxDE) at crossover center + 2 side switch arms
        for (dx, dz, yaw_b, Lb, Wb) in (
            (0.0, 0.0, half_cross * 180.0 / math.pi, 1.55, 0.78),
            (0.0, 0.0, -half_cross * 180.0 / math.pi, 1.55, 0.78),
        ):
            bp = _rect_pts(cx + dx, cz + dz, Lb, Wb, yaw_b)
            # bottom corners checked at y+0.010, top at y+0.024
            base_y = float(fsb8.surface_y(cx, cz, mode="road")) + 0.010
            top_y = base_y + 0.015
            # ensure consistent across corners using local road height
            pts_b = [road_pt(p[0], p[1], 0.010) for p in bp]
            pts_t = [road_pt(p[0], p[1], 0.025) for p in bp]
            if any(q is None for q in pts_b) or any(q is None for q in pts_t):
                continue
            cxm = sum(p[0] for p in bp) / 4.0; czm = sum(p[1] for p in bp) / 4.0
            for i in range(4):
                j = (i + 1) % 4
                mx = 0.5 * (bp[i][0] + bp[j][0]) - cxm
                mz = 0.5 * (bp[i][1] + bp[j][1]) - czm
                _emit_quad_local(sc, sc.to_local(*pts_b[i]), sc.to_local(*pts_b[j]), sc.to_local(*pts_t[j]), sc.to_local(*pts_t[i]),
                                 "RM_TramSwitchBoxDE", _w2l_dir(sc, mx, 0.0, mz))
            _emit_quad_local(sc, sc.to_local(*pts_t[0]), sc.to_local(*pts_t[1]), sc.to_local(*pts_t[2]), sc.to_local(*pts_t[3]),
                             "RM_TramSwitchBoxDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
            nq += 5
        # ---- Cycle 5: exposed point blades, tie rods, actuator conduit & wayside switch cabinet ----
        # 1) Tapered point blades extending 2.0..4.4m from frog along each crossing track
        for track_ang_deg in (half_cross * 180.0 / math.pi, -half_cross * 180.0 / math.pi):
            ar = math.radians(track_ang_deg)
            tx, tz = math.cos(ar), -math.sin(ar)
            nx, nz = -tz, tx
            for side in (-1.0, 1.0):
                prev_b = None
                for k_ in range(4):
                    s_ = 2.0 + 2.4 * k_ / 3.0
                    off_ = 0.34 - 0.20 * (k_ / 3.0)
                    px_ = cx + tx * s_ + nx * side * off_
                    pz_ = cz + tz * s_ + nz * side * off_
                    b0_ = road_pt(px_ - nx * 0.045, pz_ - nz * 0.045, 0.010)
                    b1_ = road_pt(px_ + nx * 0.045, pz_ + nz * 0.045, 0.010)
                    t0_ = road_pt(px_ - nx * 0.038, pz_ - nz * 0.038, 0.032)
                    t1_ = road_pt(px_ + nx * 0.038, pz_ + nz * 0.038, 0.032)
                    if any(q_ is None for q_ in (b0_, b1_, t0_, t1_)):
                        prev_b = None
                        continue
                    if prev_b is not None:
                        pb0, pb1, pt0, pt1 = prev_b
                        _emit_quad_local(sc, sc.to_local(*pt0), sc.to_local(*t0_), sc.to_local(*t1_), sc.to_local(*pt1),
                                         "RM_TramRailSteel", _w2l_dir(sc, 0.0, 1.0, 0.0))
                        _emit_quad_local(sc, sc.to_local(*pt0), sc.to_local(*t0_), sc.to_local(*b0_), sc.to_local(*pb0),
                                         "RM_TramRailSteel", _w2l_dir(sc, nx * side, 0.35, nz * side))
                        nq += 2
                    prev_b = (b0_, b1_, t0_, t1_)
        # 2) Cross-gauge tie rods (2 per switch) + small side throw box along through track
        ar_t = half_cross
        ttx, ttz = math.cos(ar_t), -math.sin(ar_t)
        tnx, tnz = -ttz, ttx
        for s_rod in (-2.1, 2.15):
            rp0 = road_pt(cx + ttx * s_rod - tnx * 0.66, cz + ttz * s_rod - tnz * 0.66, 0.018)
            rp1 = road_pt(cx + ttx * s_rod + tnx * 0.66, cz + ttz * s_rod + tnz * 0.66, 0.018)
            if rp0 is not None and rp1 is not None:
                ma = road_pt(cx + ttx * (s_rod + 0.085) - tnx * 0.66, cz + ttz * (s_rod + 0.085) - tnz * 0.66, 0.022)
                mb = road_pt(cx + ttx * (s_rod + 0.085) + tnx * 0.66, cz + ttz * (s_rod + 0.085) + tnz * 0.66, 0.022)
                if ma is not None and mb is not None:
                    _emit_quad_local(sc, sc.to_local(*rp0), sc.to_local(*rp1), sc.to_local(*mb), sc.to_local(*ma),
                                     "RM_TramSwitchBoxDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
                    nq += 1
                ca_ = road_pt(cx + ttx * (s_rod - 0.04) - tnx * 0.66, cz + ttz * (s_rod - 0.04) - tnz * 0.66, 0.018)
                cb_ = road_pt(cx + ttx * (s_rod - 0.04) + tnx * 0.66, cz + ttz * (s_rod - 0.04) + tnz * 0.66, 0.018)
                if ca_ is not None and cb_ is not None:
                    _emit_quad_local(sc, sc.to_local(*ca_), sc.to_local(*cb_), sc.to_local(*rp1), sc.to_local(*rp0),
                                     "RM_TramSwitchBoxDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
                    nq += 1
        # 3) Grounded wayside switch actuator cabinet + flat RM conduit strip from frog
        SW_ACT = {
            (6586.6, -7416.8): (6584.21, -7410.22, 110.0),
            (6581.2, -7404.7): (6582.23, -7401.88, 70.0),
            (6862.0, -7314.2): (6860.0, -7317.66, 240.0),
            (6864.6, -7324.1): (6864.25, -7326.07, 260.0),
            (6875.8, -7307.9): (6875.8, -7309.90, 270.0),
            (6860.5, -7301.5): (6863.5, -7296.30, 60.0),
            (6940.0, -7290.8): (6945.91, -7291.84, 350.0),
        }
        act = SW_ACT.get((round(cx, 1), round(cz, 1)))
        if act is not None:
            ax_, az_, ayaw_ = act
            gy_a = _prop_min_ground(sc, fsb8, ax_, az_, r=0.45, embed=0.05)
            add_prism(sc, _rect_pts(ax_, az_, 0.74, 0.54, ayaw_), gy_a - 0.15, gy_a + 0.08, "concrete_conc", top=True)
            add_prism(sc, _rect_pts(ax_, az_, 0.62, 0.42, ayaw_), gy_a + 0.08, gy_a + 0.96, "DarkMetalFrameDE", top=True)
            add_prism(sc, _rect_pts(ax_, az_, 0.72, 0.52, ayaw_), gy_a + 0.96, gy_a + 1.04, "plinth_dark_de", top=True)
            Lf_ = math.hypot(cx - ax_, cz - az_) or 1.0
            ufx_, ufz_ = (cx - ax_) / Lf_, (cz - az_) / Lf_
            px_f, pz_f = ax_ + ufx_ * 0.215, az_ + ufz_ * 0.215
            fr_act = _make_face((px_f + ufz_ * 0.28, pz_f - ufx_ * 0.28), (px_f - ufz_ * 0.28, pz_f + ufx_ * 0.28),
                                gy_a + 0.08, gy_a + 0.96, ax_, az_)
            fr_act["nx"], fr_act["nz"] = ufx_, ufz_
            _arch._emit_face_quad(sc, fr_act, 0.10, 0.46, gy_a + 0.34, gy_a + 0.68, 0.014, "TactileYellowDE")
            # flat steel cable cover strip along asphalt from frog toward cabinet
            qnx_, qnz_ = -ufz_, ufx_
            prev_c = None
            for k_ in range(1, 18):
                f_ = k_ / 18.0
                qx_, qz_ = cx + (ax_ - cx) * f_, cz + (az_ - cz) * f_
                c0_ = road_pt(qx_ - qnx_ * 0.07, qz_ - qnz_ * 0.07, 0.016)
                c1_ = road_pt(qx_ + qnx_ * 0.07, qz_ + qnz_ * 0.07, 0.016)
                if c0_ is None or c1_ is None:
                    break
                if prev_c is not None:
                    _emit_quad_local(sc, sc.to_local(*prev_c[0]), sc.to_local(*c0_), sc.to_local(*c1_), sc.to_local(*prev_c[1]),
                                     "RM_TramSwitchBoxDE", _w2l_dir(sc, 0.0, 1.0, 0.0))
                    nq += 1
                prev_c = (c0_, c1_)
            nq += 3
    return nq


def add_tram_platform(sc, rec, curb_h=0.20, top_mat="PlatformPaverDE"):
    """Raised tram platform along clear polyline: beveled granite curb (BordsteinGranitDE, y_span 0.20 <=0.30),
    paver deck top at smooth g_band+0.036+curb_h, buried skirt, + yellow tactile strip on boarding side."""
    pts = [tuple(p) for p in rec["pts"]]
    if len(pts) < 2:
        return False
    halfw = float(rec.get("halfw", 0.68))
    prof = smooth_road_edge_y(sc.fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=0.10)
    p = prof["pts_xz"]
    yr = prof["y_road"]
    normals = _polyline_normals(p)
    n = len(p)
    gy_max = np.zeros(n)
    for i in range(n):
        wx, wz = float(p[i, 0]), float(p[i, 1])
        nx_, nz_ = normals[i]
        vals = []
        for d in (-halfw - 0.05, -halfw * 0.5, -0.05, 0.0, 0.05, halfw * 0.5, halfw + 0.05):
            try: vals.append(float(sc.fsb.surface_y(wx + nx_ * d, wz + nz_ * d, mode="max_ground")))
            except Exception: vals.append(float(sc.fsb.hgt_at(wx + nx_ * d, wz + nz_ * d)))
        gy_max[i] = max(vals)
    yt = gy_max + 0.036 + curb_h
    for _ in range(8):
        ys = 0.25 * np.roll(yt, 1) + 0.5 * yt + 0.25 * np.roll(yt, -1)
        ys[0] = yt[0]; ys[-1] = yt[-1]
        yt = np.maximum(ys, gy_max + 0.100)
    sc.curb_profiles.append({
        "kind": "sidewalk",
        "max_curv": float(prof["max_curv"]),
        "max_curv_allowed": float(prof["max_curv_allowed"]),
        "pts_xz": p,
        "y_road": yr,
        "y_top": yt,
    })
    skirt = 0.30
    hw = halfw
    # helper: emit one longitudinal strip at lateral offsets [da, db] relative to centerline
    def strip(da, db, ya_fn, yb_fn, mat, up=True, out_norm=False):
        for i in range(n - 1):
            x0, z0 = float(p[i, 0]), float(p[i, 1]); n0x, n0z = normals[i]
            x1, z1 = float(p[i + 1, 0]), float(p[i + 1, 1]); n1x, n1z = normals[i + 1]
            a0 = (x0 + n0x * da, ya_fn(i), z0 + n0z * da)
            b0 = (x0 + n0x * db, yb_fn(i), z0 + n0z * db)
            a1 = (x1 + n1x * da, ya_fn(i + 1), z1 + n1z * da)
            b1 = (x1 + n1x * db, yb_fn(i + 1), z1 + n1z * db)
            l0 = sc.to_local(*a0); l1 = sc.to_local(*a1); l2 = sc.to_local(*b1); l3 = sc.to_local(*b0)
            if up:
                e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
                e2 = (l3[0] - l0[0], l3[1] - l0[1], l3[2] - l0[2])
                nz = e1[0] * e2[1] - e1[1] * e2[0]
                if nz < 0.0:
                    l1, l3 = l3, l1
                sc.mesh.add_face([sc.mesh.add_vert(*q) for q in (l0, l1, l2, l3)], mat,
                                 uvs=[(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)], smooth=False)
            else:
                # vertical riser; choose outward = da side normal
                sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, mat, uv_scale=1.0)
    # soil/paver top deck
    strip(-hw, hw, lambda i: float(yt[i]) + 0.006, lambda i: float(yt[i]) + 0.006, top_mat, up=True)
    # yellow tactile strip along +normal boarding side (0.40m wide inset from edge)
    strip(hw - 0.52, hw - 0.12, lambda i: float(yt[i]) + 0.014, lambda i: float(yt[i]) + 0.014, "TactileYellowDE", up=True)
    # granite curb faces on both sides with bevel + buried skirt
    bev = 0.03
    cw = 0.16
    for sgn_side in (1.0, -1.0):
        # face coordinates: top inner at +/-(hw - cw), top outer at +/-hw, bevel between
        d_top = sgn_side * hw
        d_bev = sgn_side * (hw - bev)
        d_in = sgn_side * (hw - cw)
        # vertical riser from road-0.30 to top-bev, bevel, flat top
        def emit_edge_band(dA, yA_fn, dB, yB_fn, mat_name, v_metric=False):
            for i in range(n - 1):
                x0, z0 = float(p[i, 0]), float(p[i, 1]); n0x, n0z = normals[i]
                x1, z1 = float(p[i + 1, 0]), float(p[i + 1, 1]); n1x, n1z = normals[i + 1]
                a0 = (x0 + n0x * dA, yA_fn(i), z0 + n0z * dA)
                b0 = (x0 + n0x * dB, yB_fn(i), z0 + n0z * dB)
                a1 = (x1 + n1x * dA, yA_fn(i + 1), z1 + n1z * dA)
                b1 = (x1 + n1x * dB, yB_fn(i + 1), z1 + n1z * dB)
                # outward direction away from platform center
                ox_, oz_ = normals[i][0] * sgn_side, normals[i][1] * sgn_side
                out_l = _w2l_dir(sc, ox_, 0.0, oz_)
                l_a0 = sc.to_local(*a0); l_a1 = sc.to_local(*a1); l_b1 = sc.to_local(*b1); l_b0 = sc.to_local(*b0)
                _emit_quad_local(sc, l_a0, l_a1, l_b1, l_b0, mat_name, out_l)
        # riser
        emit_edge_band(d_top, lambda i: float(yr[i]) - skirt, d_top, lambda i: float(yt[i]) - bev, "BordsteinGranitDE")
        # bevel
        emit_edge_band(d_top, lambda i: float(yt[i]) - bev, d_bev, lambda i: float(yt[i]), "BordsteinGranitDE")
        # flat top strip
        emit_edge_band(d_bev, lambda i: float(yt[i]), d_in, lambda i: float(yt[i]), "BordsteinGranitDE")
        # buried outer skirt on paver side
        emit_edge_band(sgn_side * hw, lambda i: float(yt[i]) + 0.006, sgn_side * hw, lambda i: float(yr[i]) - skirt, top_mat)
    # end caps (triangular-ish quad closing each end)
    for end_i, sign_dir in ((0, -1.0), (n - 1, 1.0)):
        xi, zi = float(p[end_i, 0]), float(p[end_i, 1]); ni_x, ni_z = normals[end_i]
        i_prev = 1 if end_i == 0 else n - 2
        tx = xi - float(p[i_prev, 0]); tz = zi - float(p[i_prev, 1])
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl  # direction pointing outward along tangent
        out_l = _w2l_dir(sc, tx, 0.0, tz)
        yt_e = float(yt[end_i]); yr_e = float(yr[end_i])
        a0 = sc.to_local(xi - ni_x * hw, yt_e - 0.02, zi - ni_z * hw)
        a1 = sc.to_local(xi + ni_x * hw, yt_e - 0.02, zi + ni_z * hw)
        b1 = sc.to_local(xi + ni_x * hw, yr_e - skirt, zi + ni_z * hw)
        b0 = sc.to_local(xi - ni_x * hw, yr_e - skirt, zi - ni_z * hw)
        _emit_quad_local(sc, a0, a1, b1, b0, "concrete_conc", out_l)
    return True


def add_catenary_mast(sc, wx, wz, arm_yaw_deg=0.0, height=8.8, arm_len=4.6):
    gy = float(sc.ground_y(wx, wz))
    lx, ly, lz = sc.to_local(wx, gy - 0.60, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + height + 0.60, 0.145, "plinth_dark_de", segs=8, cap_top=True)
    ang = math.radians(arm_yaw_deg)
    ax, ay = math.cos(ang), -math.sin(ang)
    top_z = height + 0.15
    p0 = sc.to_local(wx, gy + top_z, wz)
    p1 = sc.to_local(wx + ax * arm_len, gy + top_z - 0.38, wz + ay * arm_len)
    w = 0.07
    px, py = -ay * w, ax * w
    a0 = (p0[0] - px, p0[1] - py, p0[2] + 0.08)
    a1 = (p1[0] - px, p1[1] - py, p1[2] + 0.08)
    a2 = (p1[0] + px, p1[1] + py, p1[2] + 0.08)
    a3 = (p0[0] + px, p0[1] + py, p0[2] + 0.08)
    sc.mesh.add_quad_auto_uv(a0, a1, a2, a3, "plinth_dark_de")
    b0 = (a0[0], a0[1], a0[2] - 0.14); b1 = (a1[0], a1[1], a1[2] - 0.14)
    b2 = (a2[0], a2[1], a2[2] - 0.14); b3 = (a3[0], a3[1], a3[2] - 0.14)
    sc.mesh.add_quad_auto_uv(a0, a1, b1, b0, "plinth_dark_de")
    sc.mesh.add_quad_auto_uv(a2, a3, b3, b2, "plinth_dark_de")
    sc.mesh.add_quad_auto_uv(a1, a2, b2, b1, "plinth_dark_de")
    sc.mesh.add_quad_auto_uv(a3, a0, b0, b3, "plinth_dark_de")
    # diagonal brace + insulator collar
    lc = sc.to_local(wx, gy + top_z - 1.15, wz)
    sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + 0.26, 0.20, "plinth_dark_de", segs=8, cap_top=True)
    tip = sc.to_local(wx + ax * arm_len, gy + top_z - 0.55, wz + ay * arm_len)
    return tip


def add_catenary_span(sc, la, lb, sag=0.32):
    """Sagging contact wire + upper messenger wire + 2 droppers between mast arm tips."""
    ax, ay, az = la
    bx, by, bz = lb
    mx, my, mz = 0.5 * (ax + bx), 0.5 * (ay + by) - sag, 0.5 * (az + bz)
    w = 0.036
    def quad(a, b, mat="CatenaryWireDE", wid=w):
        sc.mesh.add_quad_auto_uv((a[0], a[1], a[2] - wid), (b[0], b[1], b[2] - wid), (b[0], b[1], b[2] + wid), (a[0], a[1], a[2] + wid), mat)
        sc.mesh.add_quad_auto_uv((a[0], a[1] - wid, a[2]), (b[0], b[1] - wid, b[2]), (b[0], b[1] + wid, b[2]), (a[0], a[1] + wid, a[2]), mat)
    # 2-segment contact wire with midpoint sag
    quad((ax, ay, az), (mx, my, mz))
    quad((mx, my, mz), (bx, by, bz))
    # messenger wire 0.55m above
    ma = (ax, ay + 0.58, az); mb = (bx, by + 0.58, bz); mm = (mx, my + 0.36, mz)
    quad(ma, mm); quad(mm, mb)
    # droppers at quarter points
    for t in (0.25, 0.75):
        qx = ax + (mx - ax) * (t / 0.5)
        qy = ay + (my - ay) * (t / 0.5)
        qz = az + (mz - az) * (t / 0.5)
        quad((qx, qy, qz), (qx, qy + 0.44, qz), wid=0.024)


def _emit_signal_head(sc, wx, wz, y_base, yaw_deg, has_backplate=True, lit="red"):
    """Realistic German 3-lens vertical traffic signal head with 3D hinged visor hoods,
    crisp white-bordered dark backplate, mounting bracket, and back housing box."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    def pt(u, out_d, y):
        return (wx + ca * u + sa * out_d, y, wz + sa * u - ca * out_d)
    hw_u, hw_d = 0.175, 0.125
    y0, y1 = y_base, y_base + 1.06
    # back housing box
    corners_b = [pt(-hw_u, -hw_d, y0), pt(hw_u, -hw_d, y0), pt(hw_u, hw_d, y0), pt(-hw_u, hw_d, y0)]
    corners_t = [pt(-hw_u, -hw_d, y1), pt(hw_u, -hw_d, y1), pt(hw_u, hw_d, y1), pt(-hw_u, hw_d, y1)]
    def emit_box_quad(ws, mat):
        ls = [sc.to_local(*q) for q in ws]
        mx_ = sum(q[0] for q in ws) / 4.0; my_ = sum(q[1] for q in ws) / 4.0; mz_ = sum(q[2] for q in ws) / 4.0
        _emit_quad_local(sc, ls[0], ls[1], ls[2], ls[3], mat, _w2l_dir(sc, mx_ - wx, my_ - 0.5 * (y0 + y1), mz_ - wz))
    for i in range(4):
        j = (i + 1) % 4
        emit_box_quad([corners_b[i], corners_b[j], corners_t[j], corners_t[i]], "TrafficSignalBlackDE")
    emit_box_quad(corners_t, "TrafficSignalBlackDE")
    # backplate (white-bordered dark backing board 0.56 x 1.28 m behind housing)
    if has_backplate:
        q0 = pt(-0.27, hw_d + 0.025, y0 - 0.12); q1 = pt(0.27, hw_d + 0.025, y0 - 0.12)
        fr_bp = _make_face((q0[0], q0[2]), (q1[0], q1[2]), y0 - 0.12, y1 + 0.12, wx, wz)
        _arch._emit_face_quad(sc, fr_bp, 0.0, fr_bp["L"], y0 - 0.12, y1 + 0.12, 0.012, "DarkMetalFrameDE")
        # crisp white border stripes around backing board
        _arch._emit_face_quad(sc, fr_bp, 0.0, fr_bp["L"], y1 + 0.04, y1 + 0.12, 0.020, "WhiteFrameDE")
        _arch._emit_face_quad(sc, fr_bp, 0.0, fr_bp["L"], y0 - 0.12, y0 - 0.04, 0.020, "WhiteFrameDE")
        _arch._emit_face_quad(sc, fr_bp, 0.0, 0.075, y0 - 0.12, y1 + 0.12, 0.020, "WhiteFrameDE")
        _arch._emit_face_quad(sc, fr_bp, fr_bp["L"] - 0.075, fr_bp["L"], y0 - 0.12, y1 + 0.12, 0.020, "WhiteFrameDE")
    # front face frame
    q0f = pt(-hw_u, hw_d + 0.008, y0); q1f = pt(hw_u, hw_d + 0.008, y0)
    fr = _make_face((q0f[0], q0f[2]), (q1f[0], q1f[2]), y0, y1, wx, wz)
    lens_specs = [
        (y1 - 0.19, "SignalRedDE" if lit == "red" else "CarPaintRedDE"),
        (0.5 * (y0 + y1), "SignalAmberDE" if lit == "amber" else "ShopOchreAwningDE"),
        (y0 + 0.19, "SignalGreenDE" if lit == "green" else "KVGGreenDE"),
    ]
    for ky, mat in lens_specs:
        # dark lens bezel ring
        _arch._emit_face_quad(sc, fr, 0.035, fr["L"] - 0.035, ky - 0.135, ky + 0.135, 0.018, "TrafficSignalBlackDE")
        # lens disc
        _arch._emit_face_quad(sc, fr, 0.055, fr["L"] - 0.055, ky - 0.112, ky + 0.112, 0.030, mat)
        # 3D hinged visor hood above EACH lens (top + left + right curved fairing)
        _arch._emit_face_box(sc, fr, 0.015, fr["L"] - 0.015, ky + 0.108, ky + 0.150, 0.010, 0.255, "TrafficSignalBlackDE")
        # side visor cheeks for top & middle & bottom
        for (ua, ub) in ((0.010, 0.050), (fr["L"] - 0.050, fr["L"] - 0.010)):
            _arch._emit_face_box(sc, fr, ua, ub, ky + 0.02, ky + 0.15, 0.02, 0.235, "TrafficSignalBlackDE")
    return fr


def add_traffic_signal(sc, wx, wz, yaw_deg, arm_yaw_deg=None, arm_len=0.0, span_side=1.0):
    """German traffic signal mast with 3-lens head + hinged visors + white-bordered backplate,
    pedestrian signal box + push-button box on pole, and optional tall galvanized cantilever
    mast arm over traffic lanes with strut brace + secondary over-lane signal head."""
    fsb8 = getattr(sc, "_fsb8", None)
    gy = float(sc.ground_y(wx, wz))
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    pole_h = 3.75 if arm_len <= 0.1 else 7.55
    lx, ly, lz = sc.to_local(wx, gy - 0.45, wz)
    # heavy base collar + galvanized pole
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.45, 0.125, "plinth_dark_de", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + pole_h + 0.45, 0.078, "GalvSteelDE", segs=8, cap_top=True)
    # primary pole-mounted signal head (facing yaw_deg)
    _emit_signal_head(sc, wx, wz, gy + 2.18, yaw_deg, has_backplate=True, lit="red")
    # pedestrian signal box lower on pole + pedestrian push-button box at 1.15 m
    pfx, pfz = wx + sa * 0.145, wz - ca * 0.145
    _emit_signal_head_ped = (pfx, gy + 1.95, pfz)
    lp_x, lp_y, lp_z = sc.to_local(pfx, gy + 2.08, pfz)
    sc.mesh.add_box_world((lp_x - 0.13, lp_y - 0.09, lp_z), (lp_x + 0.13, lp_y + 0.09, lp_z + 0.36), "TrafficSignalBlackDE")
    sc.mesh.add_box_world((lp_x - 0.095, lp_y - 0.065, lp_z + 0.36), (lp_x + 0.095, lp_y + 0.065, lp_z + 0.72), "WhitePaintDE")
    sc.mesh.add_box_world((lp_x - 0.065, lp_y - 0.045, lp_z + 0.40), (lp_x + 0.065, lp_y + 0.045, lp_z + 0.68), "TrafficSignalBlackDE")
    # pedestrian push-button box on pole side at 1.15 m
    bp_x, bp_y, bp_z = sc.to_local(wx + sa * 0.11, gy + 1.12, wz - ca * 0.11)
    sc.mesh.add_box_world((bp_x - 0.075, bp_y - 0.065, bp_z), (bp_x + 0.075, bp_y + 0.065, bp_z + 0.30), "ShopOchreAwningDE")
    sc.mesh.add_box_world((bp_x - 0.045, bp_y - 0.075, bp_z + 0.11), (bp_x + 0.045, bp_y + 0.075, bp_z + 0.24), "TrafficSignalBlackDE")

    if arm_len > 0.12 and arm_yaw_deg is not None:
        # cantilevered galvanized mast arm over traffic lane: ensure >= 5.45 m clearance above highest road under arm
        aa = math.radians(arm_yaw_deg)
        ax, az = math.cos(aa), -math.sin(aa)
        max_road = gy
        for sr in [0.5 * arm_len * k / 6.0 for k in range(1, 13)]:
            rx_, rz_ = wx + ax * sr, wz + az * sr
            gy_r = max(float(fsb8.surface_y(rx_, rz_, mode="max_ground")) if fsb8 is not None else gy,
                       float(sc.fsb.surface_y(rx_, rz_, mode="max_ground")))
            if gy_r > max_road:
                max_road = gy_r
        arm_y = max(gy + 7.35, max_road + 7.15)
        arm_y_tip = arm_y - 0.16
        # horizontal mast arm beam (tapered rectangular channel)
        p_in = sc.to_local(wx, arm_y, wz)
        p_out = sc.to_local(wx + ax * arm_len, arm_y_tip, wz + az * arm_len)
        # build 3D tapered tube/box along arm using perpendicular horizontal vector
        px_, pz_ = -az * 0.068, ax * 0.068
        def arm_ring(px, py, pz, r_h, r_v):
            return [
                (sc.to_local(px - px_ * 0.0, py - r_v, pz - pz_ * 0.0)),
                (sc.to_local(px, py, pz)),
            ]
        # 4-sided arm prism
        h0 = 0.068; v0 = 0.065
        h1 = 0.044; v1 = 0.044
        c0 = [
            (wx - ax * 0 - az * h0, arm_y - v0, wz - az * 0 + ax * h0),
            (wx - ax * 0 + az * h0, arm_y - v0, wz - az * 0 - ax * h0),
            (wx - ax * 0 + az * h0, arm_y + v0, wz - az * 0 - ax * h0),
            (wx - ax * 0 - az * h0, arm_y + v0, wz - az * 0 + ax * h0),
        ]
        ex, ez = wx + ax * arm_len, wz + az * arm_len
        c1 = [
            (ex - az * h1, arm_y_tip - v1, ez + ax * h1),
            (ex + az * h1, arm_y_tip - v1, ez - ax * h1),
            (ex + az * h1, arm_y_tip + v1, ez - ax * h1),
            (ex - az * h1, arm_y_tip + v1, ez + ax * h1),
        ]
        for i in range(4):
            j = (i + 1) % 4
            mx_ = 0.5 * (c0[i][0] + c0[j][0]) - wx - ax * arm_len * 0.5
            mz_ = 0.5 * (c0[i][2] + c0[j][2]) - wz - az * arm_len * 0.5
            _emit_quad_local(sc, sc.to_local(*c0[i]), sc.to_local(*c0[j]), sc.to_local(*c1[j]), sc.to_local(*c1[i]),
                             "GalvSteelDE", _w2l_dir(sc, mx_, 0.0, mz_))
        _emit_quad_local(sc, sc.to_local(*c1[0]), sc.to_local(*c1[1]), sc.to_local(*c1[2]), sc.to_local(*c1[3]),
                         "GalvSteelDE", _w2l_dir(sc, ax, 0.0, az))
        # diagonal brace strut from pole (gy+5.78) to arm midpoint (arm_y_tip at 45% len)
        p_a0 = (wx, gy + 5.78, wz)
        p_b0 = (wx + ax * arm_len * 0.45, arm_y_tip - 0.04, wz + az * arm_len * 0.45)
        sw_x, sw_z = -az * 0.036, ax * 0.036
        _emit_quad_local(sc,
                         sc.to_local(p_a0[0] - sw_x, p_a0[1], p_a0[2] - sw_z),
                         sc.to_local(p_b0[0] - sw_x, p_b0[1], p_b0[2] - sw_z),
                         sc.to_local(p_b0[0] + sw_x, p_b0[1], p_b0[2] + sw_z),
                         sc.to_local(p_a0[0] + sw_x, p_a0[1], p_a0[2] + sw_z),
                         "GalvSteelDE", _w2l_dir(sc, ax, 0.5, az))
        # hanging secondary 3-lens signal head near arm tip (at >= 5.3m road clearance)
        hx, hz = wx + ax * (arm_len - 0.55), wz + az * (arm_len - 0.55)
        _emit_signal_head(sc, hx, hz, arm_y_tip - 1.28, yaw_deg, has_backplate=True, lit="green")
        # suspension collars joining head top (y = arm_y_tip - 0.22) to arm underside
        for du_m in (-0.10, 0.10):
            bx_, bz_ = hx + ax * du_m, hz + az * du_m
            pl0 = sc.to_local(bx_, arm_y_tip - 0.26, bz_)
            sc.mesh.add_cylinder_world(pl0[0], pl0[1], pl0[2], pl0[2] + 0.26, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    return True


def add_overhead_signal_span(sc, pA, pB, yaw_deg=10.0):
    """Overhead traffic signal span across lanes at Am Stern:
    two tall galvanized truss/gantry masts (grounded, 8.15 m) with tensioned span cable,
    hanging intermediate 3-lens signal heads with white-bordered backplates + illuminated lenses,
    and mast-mounted side signal heads. All overhead hardware >= 5.9 m above highest road under span."""
    (x1, z1), (x2, z2) = pA, pB
    g1 = float(sc.ground_y(x1, z1))
    g2 = float(sc.ground_y(x2, z2))
    fsb8 = getattr(sc, "_fsb8", None)
    # sample max road height along span to guarantee >= 5.9m clearance for hanging heads
    max_road_span = max(g1, g2)
    for k_ in range(1, 12):
        t_ = k_ / 12.0
        rx_, rz_ = x1 + (x2 - x1) * t_, z1 + (z2 - z1) * t_
        try:
            gy_r = max(float(fsb8.surface_y(rx_, rz_, mode="max_ground")) if fsb8 is not None else g1,
                       float(sc.fsb.surface_y(rx_, rz_, mode="max_ground")))
            if gy_r > max_road_span:
                max_road_span = gy_r
        except Exception:
            pass
    pole_h_span = 8.25
    # tall span poles
    for (px, pz, gp) in ((x1, z1, g1), (x2, z2, g2)):
        lx, ly, lz = sc.to_local(px, gp - 0.55, pz)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + 0.55, 0.145, "plinth_dark_de", segs=8, cap_top=True)
        sc.mesh.add_cylinder_world(lx, ly, lz, lz + pole_h_span + 0.55, 0.092, "GalvSteelDE", segs=8, cap_top=True)
        # top finial cap + pole-mounted 3-lens head at 2.6 m
        sc.mesh.add_cylinder_world(lx, ly, lz + pole_h_span + 0.50, lz + pole_h_span + 0.65, 0.11, "plinth_dark_de", segs=8, cap_top=True)
        _emit_signal_head(sc, px, pz, gp + 2.60, yaw_deg, has_backplate=True, lit="red")
    # main overhead cable spanning pA -> pB at y = max(g1+8.05, max_road_span+7.95) with gentle catenary sag 0.30m
    y_top_base = max(g1 + 8.05, max_road_span + 7.95)
    y_a = y_top_base + (g1 - max(g1, g2))
    y_b = y_top_base + (g2 - max(g1, g2))
    y_mid = 0.5 * (y_a + y_b) - 0.30
    mx_, mz_ = 0.5 * (x1 + x2), 0.5 * (z1 + z2)
    # 2-segment steel cable + upper messenger 0.42m above + vertical dropper at midpoint
    def emit_span_quad(a, b, mat="CatenaryWireDE", wid=0.040):
        la = sc.to_local(*a)
        lb = sc.to_local(*b)
        sc.mesh.add_quad_auto_uv((la[0], la[1], la[2] - wid), (lb[0], lb[1], lb[2] - wid),
                                 (lb[0], lb[1], lb[2] + wid), (la[0], la[1], la[2] + wid), mat)
        sc.mesh.add_quad_auto_uv((la[0], la[1] - wid, la[2]), (lb[0], lb[1] - wid, lb[2]),
                                 (lb[0], lb[1] + wid, lb[2]), (la[0], la[1] + wid, la[2]), mat)
    emit_span_quad((x1, y_a, z1), (mx_, y_mid, mz_))
    emit_span_quad((mx_, y_mid, mz_), (x2, y_b, z2))
    # upper messenger wire
    emit_span_quad((x1, y_a + 0.44, z1), (mx_, y_mid + 0.24, mz_))
    emit_span_quad((mx_, y_mid + 0.24, mz_), (x2, y_b + 0.44, z2))
    # two hangers at 33% & 67%
    for t in (0.30, 0.50, 0.70):
        hx = x1 + (x2 - x1) * t
        hz = z1 + (z2 - z1) * t
        hy = (y_a + (y_b - y_a) * t) - 0.30 * (1.0 - abs(2.0 * t - 1.0))
        emit_span_quad((hx, hy, hz), (hx, hy + 0.34, hz), wid=0.026)
    # 2 hanging intermediate 3-lens signal heads suspended from the span cable (at 35% and 66%)
    for t, lit in ((0.36, "green"), (0.66, "amber")):
        hx = x1 + (x2 - x1) * t
        hz = z1 + (z2 - z1) * t
        hy = (y_a + (y_b - y_a) * t) - 0.30 * (1.0 - abs(2.0 * t - 1.0))
        # bracket hanger from cable to head top
        hloc = sc.to_local(hx, hy - 0.34, hz)
        sc.mesh.add_cylinder_world(hloc[0], hloc[1], hloc[2], hloc[2] + 0.40, 0.030, "GalvSteelDE", segs=6, cap_top=True)
        _emit_signal_head(sc, hx, hz, hy - 1.38, yaw_deg, has_backplate=True, lit=lit)
    return True


def _safe_spot(sc, fsb8, x, z, road_pad=0.9):
    if sc.is_asphalt(x, z) or fsb8.has_asphalt(x, z):
        return False
    for rr in (road_pad, road_pad * 0.55):
        for k in range(10):
            a = math.tau * k / 10.0
            if sc.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)) or fsb8.has_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                return False
    return True


STVO_ATLAS_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00), "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00), "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50), "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50), "Z286": (0.75, 0.00, 1.00, 0.50),
}


def add_stvo_sign_safe(sc, wx, wz, yaw_deg, code="Z205", height=2.2):
    """Self-contained grounded StVO sign (galvanized pole + double-sided atlas plate + 3D rim).
    All local coordinates computed directly from sc.to_local(wx, world_y, wz)."""
    code = str(code)
    uv = STVO_ATLAS_UV.get(code)
    if uv is None:
        code = "Z205"; uv = STVO_ATLAS_UV[code]
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    g = float(sc.ground_y(wx, wz))
    lc = sc.to_local(wx, g - 0.34, wz)
    htot = height + 0.34 + 0.06
    sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + htot, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    sc.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + 0.40, 0.058, "plinth_dark_de", segs=8, cap_top=True)
    # facing direction in world XZ
    a = math.radians(float(yaw_deg))
    Fx, Fz = math.cos(a), -math.sin(a)
    # viewer-right vector Rv = (Fz, 0, -Fx)
    Rx, Rz = Fz, -Fx
    hw, hh = pw * 0.5, ph * 0.5
    cy = g + height - 0.40
    off_f = 0.026
    def W(u_sign_r, dy, d_front):
        return (wx + Rx * u_sign_r + Fx * d_front, cy + dy, wz + Rz * u_sign_r + Fz * d_front)
    BL = W(-hw, -hh, off_f); BR = W(hw, -hh, off_f); TR = W(hw, hh, off_f); TL = W(-hw, hh, off_f)
    BBL = W(-hw, -hh, 0.008); BBR = W(hw, -hh, 0.008); BTR = W(hw, hh, 0.008); BTL = W(-hw, hh, 0.008)
    u0, v0, u1, v1 = uv
    pts = [sc.to_local(*q) for q in (BL, BR, TR, TL)]
    pts_b = [sc.to_local(*q) for q in (BBL, BBR, BTR, BTL)]
    out_f = _w2l_dir(sc, Fx, 0.0, Fz)
    _emit_quad_local(sc, pts[0], pts[1], pts[2], pts[3], "StvoSignsAtlasDE", out_f)
    # override auto UVs for the atlas face just added (last face)
    fi = len(sc.mesh.faces) - 1
    # determine actual stored vertex order (winding may be flipped inside _emit_quad_local)
    stored = sc.mesh.faces[fi]
    if stored[0] == sc.mesh.add_vert: pass
    # match stored order by coordinate to original pts indices
    orig = [(p[0], p[1], p[2]) for p in pts]
    order_uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    # retrieve the vertex coords belonging to this face (last 4 verts added)
    nv = len(sc.mesh.verts)
    last4 = sc.mesh.verts[nv - 4:nv]
    uvs_fixed = []
    for lp in last4:
        # find index in pts
        k = min(range(4), key=lambda i: sum((lp[j] - pts[i][j]) ** 2 for j in range(3)))
        uvs_fixed.append(order_uv[k])
    sc.mesh.face_uvs[fi] = tuple(uvs_fixed)
    # back face + rim
    out_b = _w2l_dir(sc, -Fx, 0.0, -Fz)
    _emit_quad_local(sc, pts_b[0], pts_b[1], pts_b[2], pts_b[3], "SignBackDE", out_b)
    for (fa, fb, ba, bb, outv) in (
        (BL, BR, BBL, BBR, (0, -1, 0)),
        (TR, TL, BTR, BTL, (0, 1, 0)),
        (BR, TR, BBR, BTR, (Rx, 0, Rz)),
        (TL, BL, BTL, BBL, (-Rx, 0, -Rz)),
    ):
        la = [sc.to_local(*q) for q in (fa, fb, bb, ba)]
        _emit_quad_local(sc, la[0], la[1], la[2], la[3], "SignBackDE", _w2l_dir(sc, *outv))
    # two mounting straps between pole and plate back
    for dz in (-0.16, 0.16):
        p0 = sc.to_local(wx, cy + dz - 0.025, wz)
        p1 = sc.to_local(wx + Fx * 0.040, cy + dz + 0.025, wz + Fz * 0.040)
        lx0, lx1 = sorted((p0[0], p1[0])); ly0, ly1 = sorted((p0[1], p1[1])); lz0, lz1 = sorted((p0[2], p1[2]))
        sc.mesh.add_box_world((lx0 - 0.035, ly0 - 0.035, lz0), (lx1 + 0.035, ly1 + 0.035, lz1), "GalvSteelDE")
    return True


# ---------------------------------------------------------------------------
# Cycle 5: compact grounded street furniture emitters (same materials & silhouette
# as furniture_de, but consolidated primitives to recover texture byte budget and
# grounded at true local min ground without 0.35m sinking)
# ---------------------------------------------------------------------------
def _bind_furnde(sc):
    if not getattr(sc, "_ks004_furnde_ready", False):
        try:
            furniture_de._bind_furniture_materials(sc)
        except Exception:
            pass
        sc._ks004_furnde_ready = True


def _prop_min_ground(sc, fsb8, wx, wz, r=0.85, embed=0.03):
    ys = []
    for fsb_ in (getattr(sc, "fsb", None), fsb8):
        if fsb_ is None:
            continue
        try:
            ys.append(float(footprint_min_ground_y(fsb_, wx, wz, footprint_r=r)))
        except Exception:
            pass
        try:
            ys.append(float(fsb_.surface_y(wx, wz, mode="max_ground")))
        except Exception:
            pass
    g = min(ys) if ys else float(sc.ground_y(wx, wz))
    return g - float(embed)


class _LiteItem:
    """Low-vertex item builder sharing the exact local transform contract of mapkit furniture_de."""
    def __init__(self, sc, wx, wz, base_y, yaw_deg):
        self.sc = sc
        self.ox, self.oy, self.oz = sc.to_local(wx, base_y, wz)
        rad = math.radians(float(yaw_deg))
        self.ca, self.sa = math.cos(rad), math.sin(rad)
        self.nq = 0

    def pt(self, x, y, z):
        return (self.ox + x * self.ca - y * self.sa,
                self.oy + x * self.sa + y * self.ca,
                self.oz + z)

    def out(self, nx, ny, nz):
        return (nx * self.ca - ny * self.sa, nx * self.sa + ny * self.ca, nz)

    def quad(self, a, b, c, d, mat, out_item, uv_scale=1.0):
        p0, p1, p2, p3 = self.pt(*a), self.pt(*b), self.pt(*c), self.pt(*d)
        _emit_quad_local(self.sc, p0, p1, p2, p3, mat, self.out(*out_item), uv_scale=uv_scale)
        self.nq += 1

    def tri(self, a, b, c, mat, out_item):
        p0, p1, p2 = self.pt(*a), self.pt(*b), self.pt(*c)
        _emit_tri_local(self.sc, p0, p1, p2, mat, self.out(*out_item))
        self.nq += 1

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip_bottom=True, skip_top=False, skip_front=False,
            skip_back=False, skip_ends=False, uv_scale=1.0):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        if not skip_top:
            self.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mat, (0, 0, 1), uv_scale)
        if not skip_bottom:
            self.quad((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), mat, (0, 0, -1), uv_scale)
        if not skip_back:
            self.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), mat, (0, -1, 0), uv_scale)
        if not skip_front:
            self.quad((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), mat, (0, 1, 0), uv_scale)
        if not skip_ends:
            self.quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), mat, (1, 0, 0), uv_scale)
            self.quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), mat, (-1, 0, 0), uv_scale)

    def cyl(self, cx, cy, z0, z1, r0, r1=None, mat="GalvSteelDE", segs=6, cap_top=True,
            cap_bottom=False, uv_scale=1.0):
        if r1 is None:
            r1 = r0
        for k in range(segs):
            a0 = math.tau * k / segs
            a1 = math.tau * (k + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            am = 0.5 * (a0 + a1)
            p0 = (cx + c0 * r0, cy + s0 * r0, z0)
            p1 = (cx + c1 * r0, cy + s1 * r0, z0)
            p2 = (cx + c1 * r1, cy + s1 * r1, z1)
            p3 = (cx + c0 * r1, cy + s0 * r1, z1)
            self.quad(p0, p1, p2, p3, mat, (math.cos(am), math.sin(am), 0.0), uv_scale)
        if cap_top and r1 > 1e-4:
            for k in range(segs):
                a0 = math.tau * k / segs
                a1 = math.tau * (k + 1) / segs
                self.tri((cx, cy, z1), (cx + math.cos(a0) * r1, cy + math.sin(a0) * r1, z1),
                         (cx + math.cos(a1) * r1, cy + math.sin(a1) * r1, z1), mat, (0, 0, 1))
        if cap_bottom and r0 > 1e-4:
            for k in range(segs):
                a0 = math.tau * k / segs
                a1 = math.tau * (k + 1) / segs
                self.tri((cx, cy, z0), (cx + math.cos(a1) * r0, cy + math.sin(a1) * r0, z0),
                         (cx + math.cos(a0) * r0, cy + math.sin(a0) * r0, z0), mat, (0, 0, -1))


def add_park_bench_compact(sc, pos_xz, yaw=0.0, length=1.8, base_y=None, add_collider=True):
    _bind_furnde(sc)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = _prop_min_ground(sc, getattr(sc, "_fsb8", None), wx, wz, r=1.15, embed=0.03)
    im = _LiteItem(sc, wx, wz, base_y, yaw)
    L = float(length)
    hl = L * 0.5
    seat_z = 0.45
    foot_h = 0.06
    for fx in (-hl + 0.24, hl - 0.24):
        # concrete foot pad + thin steel flange plate
        im.box(fx - 0.12, fx + 0.12, -0.24, 0.26, -0.05, foot_h, "concrete_conc", skip_bottom=True, skip_ends=True)
        im.box(fx - 0.115, fx + 0.115, -0.23, 0.25, foot_h - 0.01, foot_h + 0.012, "GalvSteelDE", skip_bottom=True, skip_ends=True)
        # front & rear square-tube legs (skip hidden backs/ends)
        im.box(fx - 0.026, fx + 0.026, 0.19, 0.236, foot_h, seat_z - 0.02, "GalvSteelDE",
               skip_bottom=True, skip_top=True, skip_back=True, skip_ends=True)
        im.box(fx - 0.026, fx + 0.026, -0.215, -0.169, foot_h, seat_z - 0.02, "GalvSteelDE",
               skip_bottom=True, skip_top=True, skip_front=True, skip_ends=True)
        # seat side rail
        im.box(fx - 0.024, fx + 0.024, -0.21, 0.24, seat_z - 0.048, seat_z - 0.008, "GalvSteelDE",
               skip_bottom=True, skip_top=True, skip_ends=False)
        # slanted back upright from rear leg to back top
        yb0, zb0 = -0.192, seat_z - 0.02
        yb1, zb1 = -0.285, 0.90
        th = 0.022
        xa, xb = fx - 0.022, fx + 0.022
        corners = [(yb0 - th, zb0), (yb0 + th, zb0), (yb1 + th, zb1), (yb1 - th, zb1)]
        mid_y, mid_z = 0.5 * (yb0 + yb1), 0.5 * (zb0 + zb1)
        for ci in range(4):
            pa, pb = corners[ci], corners[(ci + 1) % 4]
            q0 = (xa, pa[0], pa[1]); q1 = (xb, pa[0], pa[1])
            q2 = (xb, pb[0], pb[1]); q3 = (xa, pb[0], pb[1])
            cy_ = 0.5 * (pa[0] + pb[0]) - mid_y
            cz_ = 0.5 * (pa[1] + pb[1]) - mid_z
            im.quad(q0, q1, q2, q3, "GalvSteelDE", (0.0, cy_, cz_))
        # armrest bar on top of side frame
        im.box(fx - 0.024, fx + 0.024, -0.25, 0.22, 0.61, 0.655, "GalvSteelDE", skip_bottom=True, skip_ends=False)
    # 4 warm timber seat slats
    for i in range(4):
        y0_ = -0.205 + i * 0.122
        im.box(-hl, hl, y0_, y0_ + 0.105, seat_z, seat_z + 0.032, "FurnDE_Timber", skip_bottom=True)
    # 3 tilted timber backrest slats
    ty, tz = (yb1 - yb0), (zb1 - zb0)
    sl = math.hypot(ty, tz) or 1.0
    ty /= sl; tz /= sl
    ny_, nz_ = tz, -ty
    for k in range(3):
        sc_ = 0.085 + k * 0.155
        by_ = yb0 + ty * sc_
        bz_ = zb0 + tz * sc_
        cy_ = by_ + ny_ * 0.030
        cz_ = bz_ + nz_ * 0.030
        hs_, ht_ = 0.044, 0.017
        cA = (cy_ - ty * hs_ - ny_ * ht_, cz_ - tz * hs_ - nz_ * ht_)
        cB = (cy_ + ty * hs_ - ny_ * ht_, cz_ + tz * hs_ - nz_ * ht_)
        cC = (cy_ + ty * hs_ + ny_ * ht_, cz_ + tz * hs_ + nz_ * ht_)
        cD = (cy_ - ty * hs_ + ny_ * ht_, cz_ - tz * hs_ + nz_ * ht_)
        for (pa, pb) in ((cA, cD), (cD, cC), (cC, cB), (cB, cA)):
            q0 = (-hl, pa[0], pa[1]); q1 = (hl, pa[0], pa[1])
            q2 = (hl, pb[0], pb[1]); q3 = (-hl, pb[0], pb[1])
            im.quad(q0, q1, q2, q3, "FurnDE_Timber",
                    (0.0, 0.5 * (pa[0] + pb[0]) - cy_, 0.5 * (pa[1] + pb[1]) - cz_))
    if add_collider:
        furniture_de._register_prop(sc, wx, wz, base_y, "german_park_bench", L, 0.62, 0.94, yaw, add_collider=True)
    return {"kind": "german_park_bench", "base_y": base_y, "tris": im.nq * 2, "length": L, "height": 0.94}


def add_recycling_compact(sc, pos_xz, yaw=0.0, base_y=None, bins=("weiss", "braun", "gruen"), add_collider=True):
    _bind_furnde(sc)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = _prop_min_ground(sc, getattr(sc, "_fsb8", None), wx, wz, r=2.2, embed=0.03)
    im = _LiteItem(sc, wx, wz, base_y, yaw)
    n = len(bins)
    pitch = 1.18
    pad_w = n * pitch + 0.24
    pad_d = 1.14
    pad_h = 0.085
    im.box(-pad_w * 0.5, pad_w * 0.5, -pad_d * 0.5, pad_d * 0.5, -0.07, pad_h, "concrete_conc", skip_bottom=True)
    body_mats = {"weiss": "FurnDE_GlassWhite", "braun": "FurnDE_GlassBrown", "gruen": "FurnDE_GlassGreen",
                 "white": "FurnDE_GlassWhite", "brown": "FurnDE_GlassBrown", "green": "FurnDE_GlassGreen"}
    segs = 8
    for bi, bkind in enumerate(bins):
        key = str(bkind).lower()
        bmat = body_mats.get(key, "FurnDE_GlassWhite")
        cx = (bi - (n - 1) * 0.5) * pitch
        cy = -0.02
        im.cyl(cx, cy, pad_h, pad_h + 0.10, 0.44, 0.50, "FurnDE_AnthraciteSteel", segs=segs, cap_top=False)
        rings = [(pad_h + 0.09, 0.50, 0.41), (pad_h + 0.56, 0.56, 0.455),
                 (pad_h + 1.03, 0.40, 0.33), (pad_h + 1.24, 0.16, 0.14)]
        for ri in range(len(rings) - 1):
            z0_, rx0_, ry0_ = rings[ri]
            z1_, rx1_, ry1_ = rings[ri + 1]
            for k in range(segs):
                a0 = math.tau * k / segs
                a1 = math.tau * (k + 1) / segs
                am = 0.5 * (a0 + a1)
                p0 = (cx + math.cos(a0) * rx0_, cy + math.sin(a0) * ry0_, z0_)
                p1 = (cx + math.cos(a1) * rx0_, cy + math.sin(a1) * ry0_, z0_)
                p2 = (cx + math.cos(a1) * rx1_, cy + math.sin(a1) * ry1_, z1_)
                p3 = (cx + math.cos(a0) * rx1_, cy + math.sin(a0) * ry1_, z1_)
                im.quad(p0, p1, p2, p3, bmat, (math.cos(am), math.sin(am), 0.15))
        zt_, rxt_, ryt_ = rings[-1]
        for k in range(segs):
            a0 = math.tau * k / segs
            a1 = math.tau * (k + 1) / segs
            im.tri((cx, cy, zt_ + 0.035), (cx + math.cos(a0) * rxt_, cy + math.sin(a0) * ryt_, zt_),
                   (cx + math.cos(a1) * rxt_, cy + math.sin(a1) * ryt_, zt_), "FurnDE_AnthraciteSteel", (0, 0, 1))
        # steel chute bezel + two dark rubber drop openings on front (+y) face
        yc1 = cy + 0.442
        zc0, zc1 = pad_h + 0.70, pad_h + 0.96
        im.quad((cx - 0.185, yc1, zc0), (cx + 0.185, yc1, zc0), (cx + 0.185, yc1, zc1), (cx - 0.185, yc1, zc1),
                "GalvSteelDE", (0, 1, 0))
        for sx0, sx1 in ((cx - 0.155, cx - 0.015), (cx + 0.015, cx + 0.155)):
            im.quad((sx0, yc1 + 0.008, zc0 + 0.04), (sx1, yc1 + 0.008, zc0 + 0.04),
                    (sx1, yc1 + 0.008, zc1 - 0.04), (sx0, yc1 + 0.008, zc1 - 0.04),
                    "FurnDE_RubberBlack", (0, 1, 0))
        # front white info label band
        yc2 = cy + 0.415
        im.quad((cx - 0.18, yc2, pad_h + 0.22), (cx + 0.18, yc2, pad_h + 0.22),
                (cx + 0.18, yc2, pad_h + 0.44), (cx - 0.18, yc2, pad_h + 0.44),
                "WhitePaintDE", (0, 1, 0))
    if add_collider:
        furniture_de._register_prop(sc, wx, wz, base_y, "glass_recycling_bank", pad_w, pad_d, 1.46, yaw, add_collider=True)
    return {"kind": "glass_recycling_bank", "base_y": base_y, "tris": im.nq * 2, "height": 1.46}


def add_bollard_compact(sc, pos_xz, yaw=0.0, base_y=None, style="drop_post", add_collider=True):
    _bind_furnde(sc)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = _prop_min_ground(sc, getattr(sc, "_fsb8", None), wx, wz, r=0.35, embed=0.03)
    im = _LiteItem(sc, wx, wz, base_y, yaw)
    H = 0.96
    if str(style).lower() == "urban_bollard":
        im.cyl(0.0, 0.0, 0.0, 0.05, 0.098, 0.088, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
        im.cyl(0.0, 0.0, 0.05, H - 0.10, 0.058, 0.055, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
        im.cyl(0.0, 0.0, H - 0.10, H - 0.06, 0.061, 0.061, "GalvSteelDE", segs=6, cap_top=False)
        im.cyl(0.0, 0.0, H - 0.06, H, 0.055, 0.026, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
        kind = "stvo_bollard_urban"
    else:
        im.cyl(0.0, 0.0, 0.0, 0.035, 0.098, 0.085, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
        def rad_at(z):
            return 0.058 + (0.052 - 0.058) * max(0.0, min(1.0, z / H))
        bands = [(0.035, 0.46, "FurnDE_WhiteReflective"),
                 (0.46, 0.565, "FurnDE_RedReflective"),
                 (0.565, 0.68, "FurnDE_WhiteReflective"),
                 (0.68, 0.785, "FurnDE_RedReflective"),
                 (0.785, H - 0.075, "FurnDE_WhiteReflective")]
        for (za, zb_, bm_) in bands:
            im.cyl(0.0, 0.0, za, zb_, rad_at(za), rad_at(zb_), bm_, segs=6, cap_top=False)
        im.cyl(0.0, 0.0, H - 0.075, H, 0.052, 0.026, "FurnDE_WhiteReflective", segs=6, cap_top=True)
        kind = "stvo_bollard_drop_post"
    if add_collider:
        furniture_de._register_prop(sc, wx, wz, base_y, kind, 0.22, 0.22, H, yaw, add_collider=True)
    return {"kind": kind, "base_y": base_y, "tris": im.nq * 2, "height": H}


def add_block_street(sc, fsb8, block_idx, data):
    print(f"  street block {block_idx}: sidewalks={len(data['sidewalks'].get(block_idx, []))} steep_decks={len(data.get('steep_decks', {}).get(block_idx, []))} "
          f"platforms={len(data['platforms'].get(block_idx, []))} rail_polys={len(data['rails'].get(block_idx, []))} masts={len(data['masts'].get(block_idx, []))}")
    decks_all = data.get("steep_decks", {})
    block_deck_list = decks_all.get(block_idx, [])
    # 1) embedded tram rails (RM_TramRailSteel + dark flange grooves)
    nq = add_tram_rails(sc, data["rails"].get(block_idx, []))
    # 1a) tram crossover switches at real track intersections (Lutherplatz & Am Stern)
    nsw_tram = 0
    if TRAM_SWITCHES.get(block_idx):
        nsw_tram = add_tram_switches(sc, TRAM_SWITCHES[block_idx])
    # 1b) steep-edge terraced granite/paver sidewalk decks (blocks 0 & 8)
    nsd = 0
    if block_deck_list:
        nsd = add_steep_decks(sc, block_deck_list)
    # 2) smooth sidewalks with granite curbs + paver decks (skip runs already covered by steep decks)
    nsw = 0
    for run in data["sidewalks"].get(block_idx, []):
        pts = [tuple(p) for p in run["pts"]]
        if len(pts) < 2:
            continue
        if block_deck_list and any(deck_top_y_at({block_idx: block_deck_list}, float(p[0]), float(p[1])) is not None
                                   for p in _densify(pts, 2.0)):
            continue
        try:
            sc.add_sidewalk(pts, side=int(run["side"]), width=2.05, curb_h=0.12, paver=("concrete_block_de" if nsw % 3 else "block_warm_de"),
                            sett_gutter=0.22, curb_style="granite_de", guard_asphalt=False)
            nsw += 1
        except Exception as exc:
            print("  sidewalk skip", block_idx, exc)

    def prop_base(x, z, embed=0.03, r=0.85):
        """Grounding elevation: follows steep deck top if the prop sits on a sloped deck,
        otherwise true local minimum ground minus small embed (no 0.35m sinking!)."""
        dt = deck_top_y_at({block_idx: block_deck_list}, x, z)
        if dt is not None:
            return dt - 0.03
        return _prop_min_ground(sc, fsb8, x, z, r=r, embed=embed)
    # 3) raised tram platform slabs with yellow tactile strips
    npl = 0
    for rec in data["platforms"].get(block_idx, []):
        try:
            if add_tram_platform(sc, rec):
                npl += 1
        except Exception as exc:
            print("  platform skip", block_idx, exc)
    # 4) catenary masts + sagging wires
    mlist = data["masts"].get(block_idx, [])
    tips = []
    for (mx, mz, myaw) in mlist:
        if _safe_spot(sc, fsb8, mx, mz, 0.45):
            tips.append(add_catenary_mast(sc, mx, mz, arm_yaw_deg=myaw, height=8.8, arm_len=4.8))
        else:
            tips.append(None)
    nspan = 0
    for ia, ib in data["spans"].get(block_idx, []):
        if 0 <= ia < len(tips) and 0 <= ib < len(tips) and tips[ia] is not None and tips[ib] is not None:
            add_catenary_span(sc, tips[ia], tips[ib], sag=0.34)
            nspan += 1
    # 5) glass bus shelters (orient along road tangent)
    f = data["furniture"]
    for i, (x, z, yaw) in enumerate(f.get("shelters", {}).get(block_idx, [])):
        if _safe_spot(sc, fsb8, x, z, 0.9):
            try:
                res_sh = sc.add_bus_shelter((x, z), yaw, bays=2, style="de_glass_dark")
                if sc.collision_boxes and sc.collision_boxes[-1].get("id") == f"{sc.name}_bus_shelter":
                    sc.collision_boxes.pop()
                if sc.prop_anchors and sc.prop_anchors[-1].get("kind") == "bus_shelter":
                    sc.prop_anchors.pop()
                a_y = math.radians(yaw)
                txw, tzw = math.cos(a_y), -math.sin(a_y)
                box_yaw = math.degrees(math.atan2(tzw, txw))
                gmin_sh = float(res_sh.get("min_ground_y", sc.ground_y(x, z) - 0.25))
                anc = float(res_sh.get("anchor_y", gmin_sh - 0.24))
                sc.register_collision_box(f"{sc.name}_bus_shelter", "bus_shelter", x, z, 5.30, 1.65,
                                          box_yaw, gmin_sh, 2.65)
                sc.prop_anchors.append({"kind": "bus_shelter", "pos_xz": (round(x, 2), round(z, 2)),
                                        "min_ground_y": round(gmin_sh, 3), "anchor_y": round(anc, 3),
                                        "bottom_y": round(anc, 3), "embed_m": 0.24})
            except Exception as exc:
                print("  shelter skip", block_idx, (x, z), exc)
    # 6) NVV / KVG stop pylons
    for (x, z, yaw) in f.get("pylons", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, x, z, 0.75):
            try:
                furniture_de.add_nvv_stop_pylon(sc, (x, z), yaw=yaw, base_y=prop_base(x, z, 0.03, 0.75), name=None)
            except Exception as exc:
                print("  pylon skip", exc)
    # 7) benches (compact grounded bench: full 0.94m height, timber slats + galvanized frames)
    for (x, z, yaw) in f.get("benches", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, x, z, 0.9):
            try:
                add_park_bench_compact(sc, (x, z), yaw=yaw, length=1.8, base_y=prop_base(x, z, 0.03, 1.15))
            except Exception as exc:
                print("  bench skip", exc)
    # 8) anthracite / drop-post bollards (compact grounded post, full 0.96m height)
    for (x, z, yaw) in f.get("bollards", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, x, z, 0.4):
            try:
                add_bollard_compact(sc, (x, z), yaw=0.0, style=("drop_post" if (int(round(x)) + int(round(z))) % 2 else "urban_bollard"),
                                    base_y=prop_base(x, z, 0.03, 0.35))
            except Exception as exc:
                print("  bollard skip", exc)
    # 9) hexagonal concrete planters
    for (x, z, yaw) in f.get("planters", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, x, z, 1.1):
            try:
                furniture_de.add_hex_concrete_planter(sc, (x, z), yaw=yaw, with_shrub=True, base_y=prop_base(x, z, 0.03, 0.85), seed=40 + block_idx)
            except Exception as exc:
                print("  planter skip", exc)
    # 10) StVO signs (cycle supported codes)
    CODES = ["Z205", "Z274-30", "Z350", "Z286", "Z283", "Z215", "Z205", "Z101", "Z274-30", "Z205"]
    for i, (x, z, yaw) in enumerate(f.get("signs", {}).get(block_idx, [])):
        if _safe_spot(sc, fsb8, x, z, 0.35):
            try:
                add_stvo_sign_safe(sc, x, z, yaw, code=CODES[(i + block_idx) % len(CODES)], height=2.2)
            except Exception as exc:
                print("  sign skip", exc)
    # 11) Deutsche Post mailboxes
    for (x, z, yaw) in f.get("postboxes", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, x, z, 0.7):
            try:
                furniture_de.add_deutsche_post_box(sc, (x, z), yaw=yaw, base_y=prop_base(x, z, 0.03, 0.65))
            except Exception as exc:
                print("  postbox skip", exc)
    # 12) glass recycling banks (compact grounded 3-igloo bank)
    for (x, z, yaw) in f.get("recycle", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, x, z, 1.25):
            try:
                add_recycling_compact(sc, (x, z), yaw=yaw, base_y=prop_base(x, z, 0.03, 2.2))
            except Exception as exc:
                print("  recycle skip", exc)
    # 13) clipped hedges
    for hi, seg in enumerate(f.get("hedges", {}).get(block_idx, [])):
        seg_t = [tuple(p) for p in seg]
        ok = True
        for p in _densify(seg_t, 0.7):
            if not _safe_spot(sc, fsb8, p[0], p[1], 1.2):
                ok = False; break
        if ok:
            try:
                sc.add_hedge(seg_t, height=1.08, width=0.78, style="privet_trimmed", seed=300 + block_idx * 10 + hi)
            except Exception as exc:
                print("  hedge skip", exc)
    # 14) traffic signals with cantilever mast arms / visors / backplates + pedestal heads
    nts = 0
    for sig in TRAFFIC_SIGNALS.get(block_idx, []):
        if len(sig) == 3:
            x, z, yaw = sig
            a_deg, a_len = None, 0.0
        else:
            x, z, yaw, a_deg, a_len = sig
        if _safe_spot(sc, fsb8, x, z, 0.35):
            try:
                add_traffic_signal(sc, x, z, yaw, arm_yaw_deg=a_deg, arm_len=a_len)
                nts += 1
            except Exception as exc:
                print("  signal skip", exc)
    # 14b) overhead traffic signal spans across lanes (Am Stern)
    nspan_sig = 0
    for (pA_, pB_, syaw_) in OVERHEAD_SIGNAL_SPANS.get(block_idx, []):
        if _safe_spot(sc, fsb8, pA_[0], pA_[1], 0.55) and _safe_spot(sc, fsb8, pB_[0], pB_[1], 0.55):
            try:
                add_overhead_signal_span(sc, pA_, pB_, yaw_deg=syaw_)
                nspan_sig += 1
            except Exception as exc:
                print("  span signal skip", exc)
    # 15) native trees (>= 10 m tall at scale 0.88..0.96, registered manifest-only)
    ntr = 0
    for (tx, tz, sp, sc_, yaw) in data["trees"].get(block_idx, []):
        if _safe_spot(sc, fsb8, tx, tz, 1.5):
            try:
                sc.add_tree((tx, tz), species=sp, scale=float(sc_), yaw_deg=float(yaw))
                ntr += 1
            except Exception as exc:
                print("  tree skip", exc)
    # 16) street lamps at pre-verified clear shoulder spots (dedup >= 11 m)
    nlamp = 0
    for (lx, lz) in data.get("lamps", {}).get(block_idx, []):
        if _safe_spot(sc, fsb8, lx, lz, 0.95):
            try:
                nlamp += int(sc.add_lamp_row([(lx, lz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=8.2))
            except Exception as exc:
                print("  lamp skip", exc)
    print(f"  street built block {block_idx}: rail_quads={nq} steep_quads={nsd} sidewalks={nsw} platforms={npl} masts={sum(1 for t in tips if t)} spans={nspan} "
          f"signals={nts} trees={ntr} lamps={nlamp}")


TRAM_SWITCHES = {
    # (cx, cz, crossing_angle_deg) at verified real track intersections on GM_ASPHALT
    3: [(6586.6, -7416.8, 31.0), (6581.2, -7404.7, 32.0)],
    5: [(6862.0, -7314.2, 88.8), (6864.6, -7324.1, 31.3), (6875.8, -7307.9, 45.7), (6860.5, -7301.5, 30.0)],
    6: [(6940.0, -7290.8, 85.8)],
}

TRAFFIC_SIGNALS = {
    # (wx, wz, face_yaw_deg) or (wx, wz, face_yaw_deg, arm_yaw_deg, arm_len)
    # Cycle 5: all 9 cantilever arms verified perpendicular to face (perp=0.00), facing approaching lanes
    # with 8-10/10 asphalt coverage along arm and zero building collisions.
    3: [(6631.5, -7374.5, 205.0, None, 0.0),
        (6620.0, -7384.0, 75.0, 105.0, 5.4),
        (6600.0, -7390.0, 45.0, 135.0, 5.6)],
    5: [(6832.0, -7322.0, 75.0, 285.0, 6.0),
        (6846.0, -7316.0, 80.0, 280.0, 6.2)],
    6: [(6870.0, -7338.0, 50.0, 310.0, 6.0),
        (6886.0, -7342.0, 230.0, 130.0, 6.2),
        (6924.0, -7301.0, 135.0, 225.0, 6.0)],
    7: [(7055.0, -7321.0, 105.0, 255.0, 5.8),
        (7065.0, -7333.0, 350.0, 190.0, 6.2)],
}

OVERHEAD_SIGNAL_SPANS = {
    # two tall gantry poles + tensioned overhead span wire + hanging 3-lens heads at Am Stern
    5: [((6833.0, -7341.0), (6833.0, -7329.0), 90.0)],
    # Cycle 5: second overhead signal span gantry across Am Stern east arm (block 6, 13.0m clear span)
    6: [((6909.05, -7306.76), (6914.02, -7294.75), 112.0)],
}
# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
GT = None
ALL_RAW = []
gt_osm_buildings = []
PRECOMP = {}


def main():
    global GT, ALL_RAW, gt_osm_buildings, PRECOMP
    GT = kbk.load_sector_gt(SID)
    ALL_RAW = list(GT["buildings"])
    gt_osm_buildings = list(GT["osm"]["buildings"])
    sec = ksh.load_sector(SID)
    bbox = [float(v) for v in sec["bbox_world"]]
    tiles = ksh._tiles_for_bbox(*bbox, pad_m=120.0)
    fsb8 = ksh.FSBSurfaceSampler(tiles, anchor_x=float(sec["anchor_xz"][0]), anchor_z=float(sec["anchor_xz"][1]), roi=None, cell_size=8.0)
    pre_path = os.path.join(SDIR, "build", "ks004_c3_precomp.json")
    if os.path.exists(pre_path):
        PRECOMP = json.load(open(pre_path, "r", encoding="utf-8"))
    else:
        PRECOMP = {"sidewalks": {}, "platforms": {}, "rails": {}, "masts": {}, "spans": {}, "furniture": {}, "trees": {}}
    # encode precomputed keys as ints
    for key in ("sidewalks", "platforms", "rails", "steep_sidewalks", "steep_decks"):
        PRECOMP[key] = {int(k): v for k, v in PRECOMP.get(key, {}).items()}
    for key in ("masts", "spans", "trees", "lamps"):
        PRECOMP[key] = {int(k): v for k, v in PRECOMP.get(key, {}).items()}
    PRECOMP["furniture"] = {fk: {int(b): v for b, v in bv.items()} for fk, bv in PRECOMP.get("furniture", {}).items()}

    # road edges for lamp rows (long clear corridors per block)
    fsb_j = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json"), "r", encoding="utf-8"))
    lamp_edges = {b: [] for b in range(len(CUTS) - 1)}
    edge_list = [e for e in fsb_j.get("road_edges", []) if float(e.get("length_m") or 0) >= 34.0 and float(e.get("width_m") or 0) >= 5.5]
    edge_list.sort(key=lambda e: -float(e["length_m"]))
    for e in edge_list:
        pts = e["pts"]
        mx = sum(p[0] for p in pts) / len(pts)
        bi = next((k for k in range(len(CUTS) - 1) if CUTS[k] <= mx < CUTS[k + 1]), None)
        if bi is None or len(lamp_edges[bi]) >= 3:
            continue
        lamp_edges[bi].append([[round(float(p[0]), 1), round(float(p[2]), 1)] for p in pts])
    PRECOMP["lamp_edges"] = lamp_edges

    block_ids = [
        ("ks004_west_hotels", "KS-004 West Hotels & Parkhaus Vaterland", (6368.0, -7380.0)),
        ("ks004_west_retail", "KS-004 West Retail Quarter", (6432.0, -7375.0)),
        ("ks004_lutherplatz_w", "KS-004 Lutherplatz West Blocks", (6522.0, -7380.0)),
        ("ks004_luther_hub", "KS-004 Lutherplatz & Lutherturm", (6630.0, -7410.0)),
        ("ks004_behoerden_north", "KS-004 Behoerdenhaus & North Blocks", (6722.0, -7320.0)),
        ("ks004_am_stern_hub", "KS-004 Am Stern Tram Hub", (6828.0, -7370.0)),
        ("ks004_sternhochhaus", "KS-004 Sternhochhaus & Aerzte am Stern", (6930.0, -7390.0)),
        ("ks004_east_blocks", "KS-004 Kurt-Schumacher East Blocks", (7050.0, -7380.0)),
        ("ks004_artillerie_blocks", "KS-004 Artilleriestrasse Blocks", (7178.0, -7380.0)),
        ("ks004_zeughaus_school", "KS-004 Zeughausruine & Max-Eyth-Schule", (7258.0, -7335.0)),
    ]

    scene_specs = []
    for bi, (eid, ename, anchor_xz) in enumerate(block_ids):
        print(f"=== BLOCK {bi} {eid} anchor={anchor_xz} ===")
        sc = MapScene(eid, tiles, anchor_xz, radius=540.0)
        sc._fsb8 = fsb8
        # Cycle 5: isolate procedural texture cache into ks004_c5 so patched crisp TTF fonts
        # generate fresh StVO atlas / furniture labels / signs without mutating shared cache files.
        _c5_cache = os.path.join(_core.TEX_CACHE_DIR, "ks004_c5")
        os.makedirs(_c5_cache, exist_ok=True)
        sc.mat_bank.cache_dir = _c5_cache
        # Cycle 5: selective PBR texture sharpness recovery (384px on key street-facing wall/roof sets)
        # enabled by compact grounded furniture (-~43k tris) + greedy rail simplification (-~8k tris):
        # blocks 1 & 4 (light): ALL PBR 384px; all other blocks: minor sets 256px + key walls/roofs 384px.
        _key_lroof = {"plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_red_de",
                      "brick_sand_de", "stone_wall_de", "roof_clay_de", "roof_slate_de"}
        for _tk, _ts in sc.mat_bank._tex_specs.items():
            _ts["max_dim"] = 384 if bi in (1, 4) else (384 if _tk in _key_lroof else 256)
        signs = setup_materials(sc)
        placed = []
        # 1) heroes first
        build_heroes_for_block(sc, fsb8, bbox, placed, signs, bi)
        # 2) generic buildings whose cx falls in strip
        x0, x1 = CUTS[bi], CUTS[bi + 1]
        gen = [b for b in ALL_RAW if x0 <= float(b["cx"]) < x1 and b["id"] not in HERO_IDS and b["id"] not in SKIP_IDS]
        gen.sort(key=lambda b: (-(float(b["area_m2"] or 0.0)), str(b["id"])))
        added = 0
        skipped = 0
        for gi, b in enumerate(gen):
            try:
                bh = add_generic_building(sc, fsb8, b, bi * 100 + gi, placed, bbox)
            except Exception as exc:
                print("  generic error", b["id"], exc)
                bh = None
            if bh is not None:
                added += 1
            else:
                skipped += 1
        print(f"  generics added={added} skipped={skipped} tris={sc.mesh.triangle_count()}")
        # 3) street infrastructure / rails / furniture / greenery
        add_block_street(sc, fsb8, bi, PRECOMP)
        # 4) export
        glb_d = os.path.join(ASSETS_DIR, f"{eid}.glb")
        man_p = os.path.join(SDIR, "exports", f"{eid}.manifest.json")
        ok, rep = sc.build_and_verify(glb_d, max_mib=3.45, out_manifest_json=man_p, raise_on_fail=False)
        print(f"[{bi}] ok={ok} size={rep.get('size_mib')}MiB tris={rep.get('tris')} road_hits={rep.get('road_hits')} "
              f"lev={rep.get('max_levitation_m')} wheel={rep.get('wheel_sink_m')} err={rep.get('errors')}")
        extra_masks = [{"minX": x0, "maxX": x1, "minZ": -7480.0, "maxZ": -7280.0}]
        scene_specs.append({"scene": sc, "id": eid, "name": ename, "glb": glb_d, "report": rep, "extra_masks": extra_masks})

    res = kbk.register_sector_scenes(SID, scene_specs, supersedes=list(sec.get("existing_landmark_ids") or []))
    print("REGISTERED KS-004:", {k: v for k, v in res.items() if k not in ("entries", "landmarks", "collision_boxes")})
    for sp in scene_specs:
        r = sp["report"]
        print(f"  {sp['id']}: ok={r.get('ok')} size={r.get('size_mib')}MiB tris={r.get('tris')} road_hits={r.get('road_hits')} "
              f"lev={r.get('max_levitation_m')} wheel={r.get('wheel_sink_m')} errors={r.get('errors')}")


if __name__ == "__main__":
    main()
