#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-061 -- Suesterfeld / documenta urbana (Tier 2, Suesterfeld-Helleboehn)
Cycle 7 Builder:
  - 8 strictly disjoint sub-block GLBs (<= 2.14 MiB each), ZERO destructive decimation.
  - Full coverage of 738/738 matched LoD2/OSM buildings (exact footprints, pitched/flat roofs),
    incl. asphalt-clipped recovery of way/372590589 & way/372590593.
  - HDR streaming radius so ALL 8 sub-block GLBs stream in during the 45-degree overview.
  - Iconic 1982 documenta urbana sculpting deepened: dual-tone weathered architectural Sichtbeton
    PBR (KS061_FormworkConcreteDE + KS061_FormworkConcreteWarmDE with 1.0 m panel joints &
    tie-holes) alternating across terraces, fins, towers & deck bridges with thin dark
    expansion-joint reveal strips between bands; teal-steel/terracotta balcony accents;
    hanging terracotta planter troughs + foliage; glazed skylight crown lanterns & roof vents;
    glazed stairwell bay cylinders; rooftop timber pergolas; elevated pedestrian deck bridges;
    stepped towers; DOP20 open-space playgrounds (timber sandbox + swing frame) & bicycle hoops.
  - Dreifaltigkeitskirche & Rhoenplatz civic polish: matched south-gable Gothic rose window
    tracery + projecting sill & chancel/nave pointed windows, dual slate gable roofs with
    ridge caps & gold gable crosses, SE L-notch lead valley flashing on both east & west seams
    + gable cheeks, full-length chancel ridge cap + bargeboards, SW campanile belfry/clock
    spire, iron-picket churchyard fence, gravel walkways, benches, notice board, forecourt
    planters; dedicated rose/portal diagnostic camera (`diag_kirche_rose_portal`); Rhoenplatz
    retail walk with wrap-around shopfronts, striped awnings, legible fascia signs, bike racks.
  - Tram corridor: embedded RM_TramRailSteel twin rails + textured RM_TramCobbleBed snapped
    strictly onto live GM_ASPHALT centerline (per-vertex crowned) with 15 curb-anchored masts.
  - Sidewalks & transit: 56 break-jointed 9-14.5 m adaptive granite-curb runs (7/block, 15
    newly extended flat 14.5 m runs), 17 flush RM_ZebraWhiteDE crossings, 13 oriented curbside
    NVV shelters with vitrines/benches/bins, 58-60 grounded parked cars, 278 mixed native trees
    with enriched western Suesterfeld, Suesterfeld East & Helleboehn South conifer/birch clusters.
  - Cycle 7: Dreifaltigkeitskirche raised Gothic south rose framed above a recessed stone main
    portal arch (stepped archivolts, hood mould, keystone) with dark timber double doors, iron
    strap hinges & pull rings on 3 grounded granite entry steps; south churchyard gate opening
    with capped stone piers aligned to the portal axis; churchyard notice board nudged 2.7 m
    west; single-quad iron fence pickets; lite timber park benches; toddler slide + spring-rider
    + 2 shade benches at the blk4/7/8 play pockets; curbside bike-hoop pairs in blk2/blk5;
    painted timber louvered attic vent gables + ridge-end finials on pitched-roof homes.
Strictly ASCII / English (zero Cyrillic).
"""
from __future__ import annotations

import json
import hashlib
import math
import os
import random
import sys

# Load Blender's bundled Python 3.13 numpy & PIL BEFORE ksh/kbk inject venv 3.14 paths
import numpy as np  # noqa: F401
from PIL import Image, ImageDraw, ImageFont  # noqa: F401

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
TOOLS_DIR = ROOT + "/models/kassel_v400/tools"
for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    TOOLS_DIR,
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy
from mapkit import MapScene, furniture_de
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.terrain_math import sample_ground_y, is_asphalt, footprint_min_ground_y
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-061"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-061"
BUILD_DIR = SDIR + "/build"
EXPORTS_DIR = SDIR + "/exports"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
LANDMARKS_JSON = ROOT + "/docs/game_assets/landmarks.json"
os.makedirs(EXPORTS_DIR, exist_ok=True)

# Cycle 3: HDR radius >= 900 m so every KS-061 GLB streams in during the 45-degree overview
# (QA overview camera sits ~750-1000 m from mid/far anchors; effR = radius * 1.15 at High).
HDR_RADIUS = 1050.0
BLOCKS = {
    "ks061_blk1_susterfeld_w": {
        "name": "KS-061 Block 1 Suesterfeld West & Jean-Paul-Schule",
        "anchor": (2465.0, -4975.0),
        "domain": (2200.0, 2730.0, -5650.0, -4300.0),
        "masks": [{"minX": 2204.0, "maxX": 2726.0, "minZ": -5646.0, "maxZ": -4304.0}],
        "radius": HDR_RADIUS,
        "theme": "suesterfeld",
    },
    "ks061_blk2_susterfeld_e": {
        "name": "KS-061 Block 2 Suesterfeld East & DWD Station",
        "anchor": (2865.0, -4975.0),
        "domain": (2730.0, 3000.0, -5650.0, -4300.0),
        "masks": [{"minX": 2734.0, "maxX": 2996.0, "minZ": -5646.0, "maxZ": -4304.0}],
        "radius": HDR_RADIUS,
        "theme": "suesterfeld",
    },
    "ks061_blk3_mid_s": {
        "name": "KS-061 Block 3 Kita Nils Holgersson & Mid-South",
        "anchor": (3150.0, -5200.0),
        "domain": (3000.0, 3300.0, -5650.0, -4750.0),
        "masks": [{"minX": 3004.0, "maxX": 3296.0, "minZ": -5646.0, "maxZ": -4754.0}],
        "radius": HDR_RADIUS,
        "theme": "documenta",
    },
    "ks061_blk4_mid_n": {
        "name": "KS-061 Block 4 Documenta West Towers & Terraced Housing",
        "anchor": (3150.0, -4525.0),
        "domain": (3000.0, 3300.0, -4750.0, -4300.0),
        "masks": [{"minX": 3004.0, "maxX": 3296.0, "minZ": -4746.0, "maxZ": -4304.0}],
        "radius": HDR_RADIUS,
        "theme": "documenta",
    },
    "ks061_blk5_hellboehn_s": {
        "name": "KS-061 Block 5 Helleboehn South Residential",
        "anchor": (3450.0, -5515.0),
        "domain": (3300.0, 3600.0, -5650.0, -5380.0),
        "masks": [{"minX": 3304.0, "maxX": 3596.0, "minZ": -5646.0, "maxZ": -5384.0}],
        "radius": HDR_RADIUS,
        "theme": "hellboehn",
    },
    "ks061_blk6_hellboehn_ch": {
        "name": "KS-061 Block 6 Helleboehn Church Quarter & Dreifaltigkeitskirche",
        "anchor": (3450.0, -5215.0),
        "domain": (3300.0, 3600.0, -5380.0, -5050.0),
        "masks": [{"minX": 3304.0, "maxX": 3596.0, "minZ": -5376.0, "maxZ": -5054.0}],
        "radius": HDR_RADIUS,
        "theme": "hellboehn",
    },
    "ks061_blk7_doc_urbana_s": {
        "name": "KS-061 Block 7 Documenta Urbana South & Rhoenplatz",
        "anchor": (3450.0, -4850.0),
        "domain": (3300.0, 3600.0, -5050.0, -4650.0),
        "masks": [{"minX": 3304.0, "maxX": 3596.0, "minZ": -5046.0, "maxZ": -4654.0}],
        "radius": HDR_RADIUS,
        "theme": "documenta",
    },
    "ks061_blk8_doc_urbana_n": {
        "name": "KS-061 Block 8 Documenta Urbana North & Leuschnerstrasse",
        "anchor": (3450.0, -4475.0),
        "domain": (3300.0, 3600.0, -4650.0, -4300.0),
        "masks": [{"minX": 3304.0, "maxX": 3596.0, "minZ": -4646.0, "maxZ": -4304.0}],
        "radius": HDR_RADIUS,
        "theme": "documenta",
    },
}

SKIP_TYPES = ("garages", "garage", "greenhouse", "roof", "shed", "carport")
WALL_MATS_SUE = [
    "plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_grey_de",
    "PlasterRoseDE", "brick_sand_de", "plaster_warm_de", "PlasterOchreDE",
]
WALL_MATS_DOC = [
    "SandstoneBuffDE", "PlasterOchreDE", "plaster_warm_de", "plaster_cream_de",
    "PlasterSageDE", "PlasterRoseDE",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]
TRI_TARGET_MAX = 27400

# Dev-only probe filter: set KS061_PROBE_ONLY=ks061_blk6_hellboehn_ch (comma-separated block keys)
# and KS061_PROBE_DIR=/tmp/ks061_probe to export only selected blocks for fast budget/diff probing
# without touching landmarks.json or the registered sector GLBs. No effect in normal pipeline runs.
PROBE_ONLY = os.environ.get("KS061_PROBE_ONLY", "").strip()
PROBE_DIR = os.environ.get("KS061_PROBE_DIR", "/tmp/ks061_probe").strip()

# Church bell tower / porch (authentic SW campanile over OSM church annex footprint)
CHURCH_TOWER_XZ = (3422.8, -5086.0)
CHURCH_PORCH_XZ = (3422.8, -5082.5)
CHURCH_ANNEX_ID = "way/361869198"


# ---------------------------------------------------------------------------
# Geometry & terrain helpers
# ---------------------------------------------------------------------------

def _is_clear_of_asphalt(scene, wx, wz, pad=1.5):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def _is_clear_of_buildings(wx, wz, footprints, margin=3.0):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def _safe_spot(scene, cx, cz, footprints, pad=1.6, rmax=30.0, bld_margin=2.6):
    for rad in range(3, int(rmax) + 1, 2):
        for deg in range(0, 360, 20):
            a = math.radians(deg)
            wx = cx + rad * math.cos(a)
            wz = cz + rad * math.sin(a)
            if _is_clear_of_asphalt(scene, wx, wz, pad=pad) and _is_clear_of_buildings(wx, wz, footprints, margin=bld_margin):
                return (round(wx, 2), round(wz, 2))
    return None


def _dense_hits_poly(scene, corners, pad=0.70):
    """True if any edge OR its outward perpendicular buffer (pad) touches GM_ASPHALT."""
    n = len(corners)
    if n < 3:
        return True
    # Signed area determines winding so outward normal is well-defined
    a2 = 0.0
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        a2 += x0 * z1 - x1 * z0
    sgn = 1.0 if a2 < 0 else -1.0  # physical CCW in (X,Z-south) has a2 < 0
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        seg = math.hypot(x1 - x0, z1 - z0)
        if seg < 1e-6:
            continue
        tx, tz = (x1 - x0) / seg, (z1 - z0) / seg
        nx, nz = sgn * (-tz), sgn * tx
        ns = max(1, int(math.ceil(seg / 0.45)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for d in (0.0, pad * 0.5, pad):
                if is_asphalt(scene.fsb, ex + nx * d, ez + nz * d):
                    return True
    return False


def _clean_poly(poly):
    pts = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > 0.05:
            pts.append((x, z))
    if len(pts) > 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.05:
        pts = pts[:-1]
    return pts


def _poly_area(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    a = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def _poly_clean_world(poly):
    """Drop duplicate closing / sub-0.25 m vertices and enforce physical CCW (area2 < 0)."""
    pts = []
    for q in poly:
        x, z = float(q[0]), float(q[1])
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > 0.25:
            pts.append((x, z))
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.25:
        pts = pts[:-1]
    a2 = 0.0
    n = len(pts)
    for i in range(n):
        a2 += pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
    if a2 > 0.0:
        pts = pts[::-1]
    return pts


def _poly_area_centroid(poly):
    pts = _poly_clean_world(poly)
    n = len(pts)
    a = 0.0
    cx = 0.0
    cz = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        cr = x0 * z1 - x1 * z0
        a += cr
        cx += (x0 + x1) * cr
        cz += (z0 + z1) * cr
    if abs(a) < 1e-6:
        return pts, sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    return pts, cx / (3.0 * a), cz / (3.0 * a)


def _pip_xz(x, z, poly):
    inside = False
    m = len(poly)
    for i in range(m):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % m]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _poly_cover_rects_local(pts_world, pcx, pcz, yaw, inset=0.0, cell=0.7, min_run=2, min_col=2):
    """Cover an arbitrary (possibly stair-stepped) footprint polygon with axis-aligned rectangles
    in its OBB-aligned local (u, v) frame, inset strictly inside the polygon. Returns list of
    [u0, u1, v0, v1] guaranteed inside the original footprint (used for polygon-shaped tower crowns)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    loc = []
    for x, z in pts_world:
        dx, dz = x - pcx, z - pcz
        loc.append((dx * ca + dz * sa, -dx * sa + dz * ca))
    umin = min(p[0] for p in loc)
    umax = max(p[0] for p in loc)
    vmin = min(p[1] for p in loc)
    vmax = max(p[1] for p in loc)
    nu = int(math.floor((umax - umin) / cell))
    nv = int(math.floor((vmax - vmin) / cell))
    if nu < 2 or nv < 2:
        return []
    u0g = 0.5 * (umin + umax) - nu * cell * 0.5
    v0g = 0.5 * (vmin + vmax) - nv * cell * 0.5
    occ = [[0] * nv for _ in range(nu)]
    half = 0.5 * cell
    for i in range(nu):
        for j in range(nv):
            uc = u0g + (i + 0.5) * cell
            vc = v0g + (j + 0.5) * cell
            if all(_pip_xz(ux, vz, loc) for ux, vz in ((uc, vc), (uc - half, vc - half), (uc + half, vc - half),
                                                      (uc + half, vc + half), (uc - half, vc + half))):
                occ[i][j] = 1
    k = int(round(inset / cell))
    cur = occ
    for _ in range(k):
        nxt = [[0] * nv for _ in range(nu)]
        for i in range(nu):
            for j in range(nv):
                if (cur[i][j] and 0 < i < nu - 1 and 0 < j < nv - 1
                        and cur[i - 1][j] and cur[i + 1][j] and cur[i][j - 1] and cur[i][j + 1]):
                    nxt[i][j] = 1
        cur = nxt
    spans = {}
    for i in range(nu):
        run = None
        runs = []
        for j in range(nv + 1):
            on = (j < nv and cur[i][j] == 1)
            if on and run is None:
                run = j
            elif not on and run is not None:
                if j - run >= min_run:
                    runs.append((run, j))
                run = None
        spans[i] = runs
    rects = []
    active = {}
    for i in range(nu):
        new_active = {}
        for sp in spans[i]:
            if sp in active:
                new_active[sp] = [active[sp][0], i + 1, sp[0], sp[1]]
            else:
                new_active[sp] = [i, i + 1, sp[0], sp[1]]
        for sp, (i0, i1, j0, j1) in active.items():
            if sp not in new_active and (i1 - i0) >= min_col:
                rects.append([u0g + i0 * cell, u0g + i1 * cell, v0g + j0 * cell, v0g + j1 * cell])
        active = new_active
    for sp, (i0, i1, j0, j1) in active.items():
        if (i1 - i0) >= min_col:
            rects.append([u0g + i0 * cell, u0g + i1 * cell, v0g + j0 * cell, v0g + j1 * cell])
    return rects


def _clear_poly_off_asphalt(scene, poly, pad=0.70):
    """Return polygon (exact or gently shrunk toward centroid) with >= pad m clearance off GM_ASPHALT, else None."""
    if _dense_hits_poly(scene, poly, pad=pad):
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        found = None
        for fac in (0.96, 0.92, 0.88, 0.84, 0.80, 0.74, 0.68, 0.62, 0.56):
            cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in poly]
            if _poly_area(cand) < 14.0:
                return None
            if not _dense_hits_poly(scene, cand, pad=pad):
                found = cand
                break
        if found is None:
            return None
        poly = found
    return poly


def _strip_clear_of_asphalt(scene, wpt, L, v0, v1, pad=0.35):
    """Return True if the oriented strip [u in -L/2..L/2, v in v0..v1] is clear of GM_ASPHALT."""
    nl = max(2, int(math.ceil(L / 2.5)))
    nv = max(1, int(math.ceil(abs(v1 - v0) / 1.0)))
    for i in range(nl + 1):
        u = -L * 0.5 + L * i / float(nl)
        for j in range(nv + 1):
            v = v0 + (v1 - v0) * j / float(nv)
            wx, wz = wpt(u, v)
            for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if is_asphalt(scene.fsb, wx + ox, wz + oz):
                    return False
    return True


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_oriented_box(scene, wx, wy, wz, yaw, dx, dz, dy, mat, top_only=False):
    """Oriented box centered at (wx, wy, wz), length dx along yaw axis, depth dz across, height dy."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    if not top_only:
        for i in range(4):
            j = (i + 1) % 4
            scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def quad_face(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple", with_sill=True):
    """Crisp low-tri 3D window: frame quad + glass pane (+ mullion bar + sill). 2-6 tris total."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    fd = 0.075 if style != "simple" else 0.045
    fw = 0.075 if style != "simple" else 0.045
    quad_face(scene, fr, u0 - fw, u1 + fw, y0 - fw, y1 + fw, fd - 0.03, frame_mat)
    quad_face(scene, fr, u0, u1, y0, y1, fd, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style in ("casement", "raffstore", "ribbon"):
        quad_face(scene, fr, uc - 0.035, uc + 0.035, y0, y1, fd + 0.015, frame_mat)
    if with_sill:
        quad_face(scene, fr, u0 - fw - 0.05, u1 + fw + 0.05, y0 - fw - 0.06, y0 - fw, fd + 0.06, frame_mat)


def _ensure_formwork_concrete_tex(mat_bank, warm=False):
    """Generate a 512x512 baseline SOF0 JPEG architectural board-marked Sichtbeton texture
    with 1.0-1.2 m formwork panel joints, tie-holes, vertical board grain and subtle weather streaks.
    warm=True gives a subtle warm-ochre sandstone-buff concrete variant for alternating documenta bands."""
    tex_path = os.path.join(BUILD_DIR, "ks061_formwork_concrete_warm_de.jpg" if warm else "ks061_formwork_concrete_de.jpg")
    if os.path.exists(tex_path):
        return tex_path
    S = 512
    rng = np.random.default_rng(6108 if warm else 6104)
    # Base weathered architectural concrete tone
    base_rgb = [207.0, 194.0, 174.0] if warm else [191.0, 189.0, 184.0]
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    base = np.full((S, S, 3), base_rgb, dtype=np.float32)
    # Subtle large-scale blotchy weathering mottling
    f1 = 0.12 * np.sin(xx / 37.0 + 0.5) * np.cos(yy / 43.0)
    f2 = 0.07 * np.sin((xx + yy) / 71.0 + 1.1)
    f3 = 0.05 * np.cos((xx - 2.0 * yy) / 53.0)
    arr = base + (f1 + f2 + f3)[..., None] * np.array([16.0, 15.0, 13.0], dtype=np.float32)
    # Vertical formwork board striping grain
    col_noise = rng.normal(0.0, 3.2, size=(1, S, 1)).astype(np.float32)
    row_noise = rng.normal(0.0, 1.8, size=(S, 1, 1)).astype(np.float32)
    pix_noise = rng.normal(0.0, 2.2, size=(S, S, 1)).astype(np.float32)
    arr = arr + col_noise * np.array([1.0, 0.98, 0.95], dtype=np.float32) + row_noise + pix_noise
    # Subtle vertical rain/weather streaks descending from panel joints
    for sx in (64, 130, 200, 320, 390, 450):
        length = int(rng.integers(90, 210))
        y0 = int(rng.integers(0, 120))
        streak = np.linspace(0.0, 1.0, length, dtype=np.float32)[:, None] * rng.uniform(6.0, 14.0)
        arr[y0:y0 + length, max(0, sx):min(S, sx + 3)] -= streak[:, :, None] if streak.ndim == 2 else streak
    # 2x2 formwork panel grid (each panel = 256px = 1.0 m at default 2m UV scale)
    panel = S // 2
    for j in (0, panel, S - 1, panel - 4, panel + 2, S - 5):
        if 0 <= j < S:
            if j in (panel - 4, panel + 2, S - 5):
                arr[:, j:j + 2, :] += 9.0
            else:
                arr[:, j:j + 4, :] *= 0.72
    for j in (0, panel, S - 1, panel - 4, panel + 2, S - 5):
        if 0 <= j < S:
            if j in (panel - 4, panel + 2, S - 5):
                arr[j:j + 2, :, :] += 9.0
            else:
                arr[j:j + 4, :, :] *= 0.72
    # Formwork tie-hole pips (8 per 2x2 panel grid)
    for py in (38, 118, 166, 246, 294, 374, 422, 500):
        for px in (36, 112, 164, 240, 292, 368, 420, 496):
            yy0, yy1 = max(0, py - 5), min(S, py + 6)
            xx0, xx1 = max(0, px - 5), min(S, px + 6)
            dy = yy - py
            dx = xx - px
            r2 = dx * dx + dy * dy
            hole = np.exp(-r2 / 7.5)
            arr[yy0:yy1, xx0:xx1] -= hole[yy0:yy1, xx0:xx1, None] * 42.0
    arr = np.clip(arr, 78.0, 238.0).astype(np.uint8)
    im = Image.fromarray(arr, mode="RGB")
    _save_baseline_jpeg(im, tex_path, quality=86)
    return tex_path


def _ensure_cobble_bed_tex(mat_bank):
    """Generate a 256x256 baseline SOF0 dark granite/basalt cobblestone tile for embedded RM tram bed."""
    tex_path = os.path.join(BUILD_DIR, "ks061_tram_cobble_bed.jpg")
    if os.path.exists(tex_path):
        return tex_path
    src_p = None
    try:
        pbr_dir = os.path.join(ROOT, "models/baunatal_redzone_v300/pbr_lib")
        cand = os.path.join(pbr_dir, "cobblestone_03_diff.jpg")
        if os.path.exists(cand):
            src_p = cand
    except Exception:
        pass
    if src_p:
        im = Image.open(src_p).convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float32)
        # Dark slate/granite cobble tint matching Kassel embedded tram trackbed
        arr[:, :, 0] *= 0.46
        arr[:, :, 1] *= 0.47
        arr[:, :, 2] *= 0.50
        arr = np.clip(arr, 28.0, 150.0).astype(np.uint8)
        im = Image.fromarray(arr, mode="RGB")
    else:
        arr = np.full((256, 256, 3), [74.0, 76.0, 80.0], dtype=np.float32)
        rng = np.random.default_rng(6111)
        arr = np.clip(arr + rng.normal(0.0, 7.0, size=arr.shape), 30, 130).astype(np.uint8)
        im = Image.fromarray(arr, mode="RGB")
    _save_baseline_jpeg(im, tex_path, quality=84)
    return tex_path


def _build_ks061_formwork_mat(mat_bank, name="KS061_FormworkConcreteDE"):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    tpath = _ensure_formwork_concrete_tex(mat_bank, warm=(name == "KS061_FormworkConcreteWarmDE"))
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if tpath and os.path.exists(tpath):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(tpath, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _build_rm_tram_cobble_mat(mat_bank):
    import bpy
    if "RM_TramCobbleBed" in bpy.data.materials:
        return bpy.data.materials["RM_TramCobbleBed"]
    cpath = _ensure_cobble_bed_tex(mat_bank)
    mat = bpy.data.materials.new(name="RM_TramCobbleBed")
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Metallic"].default_value = 0.02
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if cpath and os.path.exists(cpath):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(cpath, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _bind_textured_concrete_and_tram_mats(mat_bank):
    """Ensure KS061_FormworkConcreteDE, KS061_FormworkConcreteWarmDE and RM_TramCobbleBed
    resolve cleanly even after Blender factory-settings resets."""
    import bpy
    _build_ks061_formwork_mat(mat_bank, "KS061_FormworkConcreteDE")
    _build_ks061_formwork_mat(mat_bank, "KS061_FormworkConcreteWarmDE")
    _build_rm_tram_cobble_mat(mat_bank)
    if getattr(mat_bank, "_ks061_mat_wrapped", False):
        return
    orig_get = mat_bank.get

    def _ks061_get(name):
        if name in ("KS061_FormworkConcreteDE", "KS061_FormworkConcreteWarmDE"):
            return _build_ks061_formwork_mat(mat_bank, name)
        if name == "RM_TramCobbleBed":
            return _build_rm_tram_cobble_mat(mat_bank)
        return orig_get(name)

    mat_bank.get = _ks061_get
    mat_bank._ks061_mat_wrapped = True


def register_extra_mats(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25)
    mb.register_solid_mat("PlasterSageDE", (0.52, 0.60, 0.48), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.74, 0.56, 0.50), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.76, 0.55, 0.30), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    mb.register_solid_mat("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.5)
    # Cycle 3: documenta urbana 1982 accent palette (grounded linear RGB solids)
    mb.register_solid_mat("TealSteelDE", (0.09, 0.42, 0.43), 0.42, 0.55, 0.40)
    mb.register_solid_mat("TerracottaDE", (0.56, 0.20, 0.11), 0.74, 0.0, 0.22)
    mb.register_solid_mat("PlanterGreenDE", (0.14, 0.36, 0.10), 0.90, 0.0, 0.12)
    mb.register_solid_mat("TimberPergolaDE", (0.42, 0.29, 0.16), 0.76, 0.0, 0.22)
    # Cycle 3: flush RM road decals (audited for +0.005..+0.040 m lift on GM_ASPHALT)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.89, 0.89, 0.87), 0.72, 0.0, 0.20)
    mb.register_solid_mat("RM_TramRailSteel", (0.30, 0.31, 0.33), 0.30, 0.86, 0.50)
    # Cycle 3: compact lite parked car paints + striped awning accent
    mb.register_solid_mat("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarBlueLiteDE", (0.10, 0.19, 0.35), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarRedLiteDE", (0.38, 0.07, 0.06), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarWhiteLiteDE", (0.72, 0.72, 0.69), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarGraphiteLiteDE", (0.10, 0.11, 0.12), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarGreenLiteDE", (0.09, 0.22, 0.14), 0.28, 0.42, 0.42)
    mb.register_solid_mat("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34, 0.38)
    mb.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.12)
    mb.register_solid_mat("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.42)
    mb.register_solid_mat("AwningCreamDE", (0.80, 0.74, 0.62), 0.82, 0.0, 0.24)
    mb.register_solid_mat("AwningRedDE", (0.56, 0.11, 0.10), 0.82, 0.0, 0.24)
    mb.register_solid_mat("AwningGreenDE", (0.12, 0.34, 0.20), 0.82, 0.0, 0.24)
    # Cycle 3: tram trackbed & catenary wire
    mb.register_solid_mat("RM_TramCobbleBed", (0.23, 0.23, 0.24), 0.84, 0.0, 0.18)
    mb.register_solid_mat("CatenaryWireDE", (0.10, 0.11, 0.12), 0.55, 0.75, 0.35)
    # Cycle 4: architectural board-marked Sichtbeton & textured RM tram cobble bed
    try:
        _bind_textured_concrete_and_tram_mats(mb)
    except Exception as exc:
        print(f"[KS-061] formwork concrete mat warn: {exc}", flush=True)
    # Cycle 3: bind furnished-Germany prop materials (timber, anthracite/burgundy steel) for shelter enrichment
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass
    # Cycle 3: warm terracotta-tinted roof tile variant for varied Suesterfeld/Helleboehn roofscape
    try:
        base_spec = dict(mb._tex_specs.get("roof_clay_de") or {})
        if base_spec:
            base_spec["tint"] = (0.98, 0.62, 0.46)
            mb._tex_specs["roof_clay_warm_de"] = base_spec
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Material selection
# ---------------------------------------------------------------------------

def _pick_wall_roof(bld, idx, theme):
    nm = (bld.get("name") or "").strip()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    shop = (bld.get("shop_name") or "").strip()

    if nm == "Dreifaltigkeitskirche" or btype == "church":
        return "stone_wall_de", "flat", "roof_slate_de"
    if nm == "Jean-Paul-Schule" or btype == "school":
        return "plaster_warm_de", "flat", "roof_slate_de"
    if nm == "Kita Nils Holgersson" or btype == "kindergarten":
        return "plaster_cream_de", "flat", "roof_metal_de"
    if shop == "Kauver" or btype == "commercial":
        return "plaster_grey_de", "flat", "roof_metal_de"
    if "Wetterdienst" in nm or btype in ("government", "ruins"):
        return "plaster_grey_de", "flat", "roof_metal_de"
    if btype in SKIP_TYPES:
        return "concrete_conc", "flat", "concrete_conc"

    if bld["cx"] >= 3040.0 and bld["cz"] >= -4850.0:
        wall = WALL_MATS_DOC[idx % len(WALL_MATS_DOC)]
        if h >= 20.0:
            return wall, "flat", "roof_metal_de"
        if btype == "terrace":
            return wall, "flat", "concrete_conc"
        if h >= 12.0:
            return wall, "flat", "roof_metal_de"
        if "gabled" in rshp or (h <= 8.2 and "flat" not in rshp and area < 220.0):
            return wall, "gable", "roof_clay_de"
        return wall, "flat", "roof_metal_de"

    wall = WALL_MATS_SUE[idx % len(WALL_MATS_SUE)]
    if "flat" in rshp or btype in ("commercial", "retail") or h >= 17.0:
        if idx % 4 == 1:
            return wall, "flat", "roof_clay_warm_de"
        return wall, "flat", "roof_slate_de"
    if h >= 11.0:
        if idx % 3 == 0:
            return wall, "gable", "roof_slate_de"
        return wall, "gable", "roof_clay_warm_de" if idx % 3 == 1 else "roof_clay_de"
    return wall, "gable", "roof_clay_warm_de" if idx % 4 == 2 else "roof_clay_de"


# ---------------------------------------------------------------------------
# Facade windows / shopfronts / balconies
# ---------------------------------------------------------------------------

def _emit_building_facade(scene, bh, bld, idx, wall_mat, roof, is_doc, density="high"):
    nm = (bld.get("name") or "").strip()
    btype = (bld.get("building_type") or "").lower()
    shop = (bld.get("shop_name") or "").strip()
    h_total = float(bld.get("height_m") or 10.0)
    is_church = (nm == "Dreifaltigkeitskirche" or btype == "church")
    is_civic = (btype in ("school", "kindergarten", "commercial", "retail", "government", "ruins"))

    faces = []
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        if fr["L"] >= 3.2:
            faces.append((i, fr))
    if not faces:
        return
    faces.sort(key=lambda t: -t[1]["L"])
    main_i, main_fr = faces[0]

    shop_map = {
        "Kauver": "KAUVER",
        "Baeckerei Doehne": "BAECKEREI DOEHNE",
        "Bäckerei Döhne": "BAECKEREI DOEHNE",
        "Textilpflege Henke": "TEXTILPFLEGE HENKE",
        "Stern-Auto": "STERN-AUTO",
        "Kiosk am Helleboehn": "KIOSK AM HELLEBOEHN",
        "Kiosk am Helleböhn": "KIOSK AM HELLEBOEHN",
        "Dönche-Lädchen": "DOENCHE-LAEDCHEN",
        "Diana May-Bärthel": "HAARSTUDIO DIANA",
    }
    bid = str(bld.get("id") or "")
    # Cycle 4: enrich unnamed retail/apartment shopfronts at OSM shop POIs so secondary faces have signage/awnings
    shop_poi_map = {
        "way/189038484": "DOENCHE-LAEDCHEN",
        "Building_DEHE06180000K4o7": "HAARSTUDIO DIANA",
        "way/299675743": "FRISEUR RHONPLATZ",
        "way/299675639": "KIOSK LEUSCHNER",
        "way/527841586": "RHONPLATZ SERVICE",
    }
    ascii_shop = shop_poi_map.get(bid, "")
    awning_mat = "AwningCreamDE"
    for k, v in shop_map.items():
        if k.lower() in (shop + " " + nm).lower():
            ascii_shop = v
            break
    low_shop = (shop + " " + nm + " " + ascii_shop).lower()
    if "kauver" in low_shop or "henke" in low_shop or "diana" in low_shop:
        awning_mat = "AwningRedDE"
    elif "doehne" in low_shop or "doehne" in low_shop.replace("oe", "o") or "kiosk" in low_shop or "doenche" in low_shop:
        awning_mat = "AwningGreenDE"
    else:
        awning_mat = "AwningCreamDE"

    shops_placed = 0
    max_shop_faces = 2 if ascii_shop else 0
    for fi, fr in faces:
        L = fr["L"]
        is_main = (fi == main_i)
        if L < 4.2:
            continue
        if not is_main:
            if density == "low" and shops_placed == 0:
                pass
            if density == "low" and not ascii_shop:
                if not is_doc and h_total > 6.0:
                    # Cycle 8: keep 1-sided fenestration on gable-end faces of low-density homes
                    # so the 4-sided silhouette reads inhabited from oblique views
                    if L < 7.2:
                        continue
                else:
                    continue
            if density == "medium" and L < 7.8:
                continue
            if L < 6.2:
                continue
        fr_m = FRAME_MATS[(idx + fi) % len(FRAME_MATS)]
        is_ribbon = is_civic or (is_doc and h_total >= 15.5)
        is_stone = is_church
        has_shop = bool(ascii_shop) and bh.floors >= 1 and L >= 6.8 and (shops_placed < max_shop_faces)
        start_fl = 1 if (has_shop and bh.floors > 1) else 0
        # NOTE Cycle 3/4: single-storey retail buildings (floors == 1) emit glazed shopfront, sign fascia
        # and awning; Cycle 4 allows a wrap-around second clear shopfront face on retail buildings.
        if has_shop:
            shop_clear = True
            for kk in range(7):
                uu_ = L * (0.08 + 0.84 * kk / 6.0)
                for dd_ in (0.18, 0.60, 1.05, 1.35):
                    if is_asphalt(scene.fsb, fr["p0"][0] + fr["ux"] * uu_ + fr["nx"] * dd_,
                                  fr["p0"][1] + fr["uz"] * uu_ + fr["nz"] * dd_):
                        shop_clear = False
                        break
                if not shop_clear:
                    break
            if not shop_clear:
                has_shop = False
                start_fl = 0

        if is_main:
            bays = 1 if L < 8.0 else (2 if L < 16.0 else (3 if L < 26.0 else 4))
            if density == "medium":
                bays = min(bays, 3)
            elif density == "low":
                bays = min(bays, 2)
        else:
            bays = 1 if (L < 14.0 or density == "medium") else 2
        if is_stone:
            bays = max(2, min(4, int(round(L / 6.5))))
        u_off = min(1.0, L * 0.12) if L >= 5.0 else 0.45
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = usable / float(bays)
        if is_ribbon or is_stone:
            ww = min(2.30 if is_ribbon else 1.05, bay_w * (0.68 if is_ribbon else 0.42))
            wh = min(1.45 if is_ribbon else 2.55, max(0.95, bh.floor_h - 1.15))
        else:
            ww = min(1.42 if is_main else 1.22, bay_w * 0.46)
            wh = min(1.45, max(0.85, bh.floor_h - 1.25))
        wy_base = 0.92 if not is_ribbon else 1.02
        if is_stone:
            wy_base = 1.35
        style = "simple"
        if is_stone:
            style = "casement"
        elif is_ribbon:
            style = "ribbon"
        elif density == "low":
            style = "simple"
        elif idx % 4 == 0 and is_main:
            style = "raffstore"
        elif is_main or (idx % 2 == 0):
            style = "casement"

        for fl in range(start_fl, bh.floors):
            wy0 = bh.plinth_top_y + fl * bh.floor_h + wy_base
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(bh.plinth_top_y + fl * bh.floor_h + 0.35, bh.eave_y - 0.24 - wh)
            if is_stone and fl == 0:
                # tall pointed nave windows
                wy0 = bh.plinth_top_y + 1.15
                wh_use = min(4.6, bh.floor_h * bh.floors - 2.4)
            else:
                wh_use = wh
            for b in range(bays):
                uc = u_off + bay_w * (b + 0.5)
                with_sill = (is_main and bays <= 2 and density != "low" and style != "ribbon")
                emit_fast_window(scene, fr, uc, wy0, ww, wh_use, fr_m, style=style, with_sill=with_sill)

        if has_shop:
            u0, u1 = L * 0.08, L * 0.92
            gy_f = bh.plinth_top_y
            wall_avail = max(2.0, bh.eave_y - bh.plinth_top_y)
            gh = min(2.85, max(1.9, min(bh.floor_h - 0.35, wall_avail - 0.72)))
            quad_face(scene, fr, u0, u1, gy_f + 0.14, gy_f + gh, 0.04, "DarkMetalFrameDE")
            quad_face(scene, fr, u0 + 0.10, u1 - 0.10, gy_f + 0.20, gy_f + gh - 0.06, 0.07, "THA7WindowAtlasDE",
                      uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(scene, fr, u0 + 0.05, u1 - 0.05, gy_f + gh + 0.02, gy_f + gh + 0.60, 0.12, "DarkMetalFrameDE")
            try:
                sign_key = scene.mat_bank.make_shop_sign_tex(ascii_shop, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236))
                quad_face(scene, fr, u0 + 0.22, u1 - 0.22, gy_f + gh + 0.10, gy_f + gh + 0.52, 0.16, sign_key)
            except Exception:
                pass
            # Cycle 3: striped fabric awning canopy (sloped, alternating colored stripes) above shopfront
            try:
                n_st = 9
                awn_u0, awn_u1 = u0 + 0.18, u1 - 0.18
                st_w = (awn_u1 - awn_u0) / float(n_st)
                col_mats = {
                    "AwningRedDE": ("AwningRedDE", "AwningCreamDE"),
                    "AwningGreenDE": ("AwningGreenDE", "AwningCreamDE"),
                }
                cm = col_mats.get(awning_mat, ("AwningCreamDE", "AwningCreamDE"))
                # verify canopy strip outward 1.15 m stays completely off asphalt
                awn_ok = True
                for kk in range(7):
                    uu_ = awn_u0 + (awn_u1 - awn_u0) * kk / 6.0
                    for dd_ in (0.25, 0.70, 1.12):
                        px_ = fr["p0"][0] + fr["ux"] * uu_ + fr["nx"] * dd_
                        pz_ = fr["p0"][1] + fr["uz"] * uu_ + fr["nz"] * dd_
                        if is_asphalt(scene.fsb, px_, pz_):
                            awn_ok = False
                            break
                    if not awn_ok:
                        break
                if awn_ok:
                    y_hi_a = gy_f + gh + 0.02
                    y_lo_a = gy_f + gh - 0.46
                    d_hi, d_lo = 0.06, 1.12
                    for kst in range(n_st):
                        ua = awn_u0 + st_w * kst
                        ub = ua + st_w
                        mat_st = cm[kst % 2]
                        # top sloped face (two triangles via quad auto uv)
                        pa = (fr["p0"][0] + fr["ux"] * ua + fr["nx"] * d_hi, y_hi_a, fr["p0"][1] + fr["uz"] * ua + fr["nz"] * d_hi)
                        pb = (fr["p0"][0] + fr["ux"] * ub + fr["nx"] * d_hi, y_hi_a, fr["p0"][1] + fr["uz"] * ub + fr["nz"] * d_hi)
                        pc = (fr["p0"][0] + fr["ux"] * ub + fr["nx"] * d_lo, y_lo_a, fr["p0"][1] + fr["uz"] * ub + fr["nz"] * d_lo)
                        pd = (fr["p0"][0] + fr["ux"] * ua + fr["nx"] * d_lo, y_lo_a, fr["p0"][1] + fr["uz"] * ua + fr["nz"] * d_lo)
                        _quad_world_pts(scene, pa, pb, pc, pd, mat_st)
                        # front valance hanging 0.22 m below outer lip
                        pe = (pd[0], y_lo_a - 0.22, pd[2])
                        pf = (pc[0], y_lo_a - 0.22, pc[2])
                        _quad_world_pts(scene, pd, pc, pf, pe, mat_st)
            except Exception:
                pass
            shops_placed += 1

    # Lightweight balconies on selected residential / documenta slabs (only when clear of asphalt)
    if density == "high" and bh.floors >= 2 and not is_church and not is_civic and bh.n_edges == 4:
        fr_m = main_fr
        L_m = fr_m["L"]
        if L_m >= 8.0 and (idx % 2 == 0):
            yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
            ucs = [L_m * 0.28, L_m * 0.72] if L_m >= 14.0 else [L_m * 0.5]
            # verify balcony strip (1.2m outward) clear of GM_ASPHALT along whole face
            nb_chk = max(3, int(L_m / 2.0))
            balc_ok = True
            for k in range(nb_chk + 1):
                uu = L_m * k / float(nb_chk)
                for dd in (0.3, 0.8, 1.25):
                    wx_c = fr_m["p0"][0] + fr_m["ux"] * uu + fr_m["nx"] * dd
                    wz_c = fr_m["p0"][1] + fr_m["uz"] * uu + fr_m["nz"] * dd
                    if is_asphalt(scene.fsb, wx_c, wz_c):
                        balc_ok = False
                        break
                if not balc_ok:
                    break
            if balc_ok:
                max_fl = min(bh.floors, 3)
                for fl in range(1, max_fl):
                    wy_b = bh.plinth_top_y + fl * bh.floor_h
                    for uc in ucs:
                        wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.55
                        wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.55
                        add_oriented_box(scene, wx_b, wy_b - 0.09, wz_b, yaw_f, 2.1, 0.95, 0.14, "concrete_conc")
                        wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.98
                        wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.98
                        add_oriented_box(scene, wx_r, wy_b + 0.80, wz_r, yaw_f, 2.1, 0.06, 0.80, "GalvSteelDE")


# ---------------------------------------------------------------------------
# Documenta urbana 1982 sculpting
# ---------------------------------------------------------------------------

def _quad_world_pts(scene, w0, w1, w2, w3, mat):
    p0 = scene.to_local(*w0)
    p1 = scene.to_local(*w1)
    p2 = scene.to_local(*w2)
    p3 = scene.to_local(*w3)
    scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat)


def _wpt_ld(cx, cz, yaw, u, v):
    """Local (u along yaw, v across +z-like right) -> world XZ (matches add_oriented_box)."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    return (cx + u * ca - v * sa, cz + u * sa + v * ca)


def add_face_accent_stack(scene, fr, uc, wy_b, yaw_f, w=1.9, d=0.95, style=0, slab_mat="KS061_FormworkConcreteDE"):
    """1982 documenta urbana balcony stack with contrasting steel railing plate + terracotta planter trough."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    cx = p0x + ux * uc + nx * (d * 0.5)
    cz = p0z + uz * uc + nz * (d * 0.5)
    # concrete/stone slab
    add_oriented_box(scene, cx, wy_b - 0.09, cz, yaw_f, w, d, 0.16, slab_mat)
    # contrasting steel plate balustrade: teal / white / terracotta accents
    rail_mat = ("TealSteelDE", "WhiteFrameDE", "TerracottaDE", "DarkMetalFrameDE")[style % 4]
    cx_r = p0x + ux * uc + nx * (d - 0.05)
    cz_r = p0z + uz * uc + nz * (d - 0.05)
    add_oriented_box(scene, cx_r, wy_b + 0.52, cz_r, yaw_f, w * 0.98, 0.06, 0.86, rail_mat)
    # slender handrail
    add_oriented_box(scene, cx_r, wy_b + 0.99, cz_r, yaw_f, w * 1.02, 0.10, 0.07, "DarkMetalFrameDE")
    # terracotta planter trough with green planting along outer edge
    if style % 2 == 0:
        cx_p = p0x + ux * uc + nx * (d - 0.02)
        cz_p = p0z + uz * uc + nz * (d - 0.02)
        add_oriented_box(scene, cx_p, wy_b + 1.10, cz_p, yaw_f, w * 0.72, 0.26, 0.24, "TerracottaDE")
        add_oriented_box(scene, cx_p, wy_b + 1.32, cz_p, yaw_f, w * 0.68, 0.24, 0.22, "PlanterGreenDE")


def add_stairwell_cylinder(scene, fr, uc, y0, y1, radius=1.12, bands=4, wall_mat="KS061_FormworkConcreteDE"):
    """Glazed cylindrical stairwell bay turret (postmodern documenta urbana feature)."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    embed = radius * 0.42
    wx = p0x + ux * uc + nx * embed
    wz = p0z + uz * uc + nz * embed
    loc = scene.to_local(wx, y0, wz)
    z0 = y0 - scene.anchor_y
    z1 = y1 - scene.anchor_y
    if z1 - z0 < 2.0:
        return
    scene.mesh.add_cylinder_world(loc[0], loc[1], z0, z1, radius, "THA7WindowAtlasDE",
                                  segs=10, cap_top=False, uv_scale=0.6)
    # concrete floor band rings around glazed turret
    for k in range(bands + 1):
        yy = y0 + (y1 - y0) * k / float(bands)
        scene.mesh.add_cylinder_world(loc[0], loc[1], yy - scene.anchor_y - 0.10,
                                      yy - scene.anchor_y + 0.10, radius + 0.07, wall_mat,
                                      segs=10, cap_top=(k == bands), uv_scale=0.5)


def add_rooftop_pergola(scene, cx, cz, yaw, L, W, y_base, idx=0):
    """Rooftop timber pergola with green vine troughs on documenta urbana flat roofs."""
    mat = "TimberPergolaDE"
    if L < 3.5 or W < 2.6:
        return
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px, pz = _wpt_ld(cx, cz, yaw, su * L * 0.42, sv * W * 0.40)
            add_oriented_box(scene, px, y_base + 1.15, pz, yaw, 0.16, 0.16, 2.30, mat)
    for sv in (-1.0, 1.0):
        px, pz = _wpt_ld(cx, cz, yaw, 0.0, sv * W * 0.40)
        add_oriented_box(scene, px, y_base + 2.36, pz, yaw, L * 0.90, 0.15, 0.20, mat)
    for i in range(5):
        u = -L * 0.38 + i * (L * 0.76 / 4.0)
        px, pz = _wpt_ld(cx, cz, yaw, u, 0.0)
        add_oriented_box(scene, px, y_base + 2.50, pz, yaw, 0.10, W * 0.92, 0.10, mat)
    # green planter trough + vines
    px, pz = _wpt_ld(cx, cz, yaw, -L * 0.32, W * 0.26)
    add_oriented_box(scene, px, y_base + 0.30, pz, yaw, L * 0.34, 0.55, 0.58, "TerracottaDE")
    add_oriented_box(scene, px, y_base + 0.74, pz, yaw, L * 0.31, 0.46, 0.44, "PlanterGreenDE")


def add_doc_deck_bridge(scene, pA, pB, deck_y, width=2.2, style=0):
    """Elevated pedestrian deck bridge with glass/teal balustrades linking documenta urbana buildings."""
    dx, dz = pB[0] - pA[0], pB[1] - pA[1]
    L = math.hypot(dx, dz)
    if L < 4.0:
        return False
    yaw = math.atan2(dz, dx)
    mx, mz = 0.5 * (pA[0] + pB[0]), 0.5 * (pA[1] + pB[1])
    deck_mat = "KS061_FormworkConcreteWarmDE" if style % 2 == 1 else "KS061_FormworkConcreteDE"
    add_oriented_box(scene, mx, deck_y - 0.12, mz, yaw, L + 1.3, width, 0.24, deck_mat)
    ca, sa = math.cos(yaw), math.sin(yaw)
    bal_mat = "TealSteelDE" if style % 2 == 0 else "WhiteFrameDE"
    for s in (-1.0, 1.0):
        ox, oz = -sa * (width * 0.5 - 0.06) * s, ca * (width * 0.5 - 0.06) * s
        sx, sz = mx + ox, mz + oz
        add_oriented_box(scene, sx, deck_y - 0.32, sz, yaw, L + 1.1, 0.14, 0.26, "SandstoneBuffDE")
        add_oriented_box(scene, sx, deck_y + 0.50, sz, yaw, L + 1.15, 0.06, 0.92, bal_mat)
        add_oriented_box(scene, sx, deck_y + 1.00, sz, yaw, L + 1.20, 0.10, 0.08, "DarkMetalFrameDE")
    # support piers at thirds (only where clear of asphalt)
    for t in (0.32, 0.68):
        px, pz = pA[0] + dx * t, pA[1] + dz * t
        if _is_clear_of_asphalt(scene, px, pz, pad=0.55):
            gy = footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.6) - 0.35
            h_p = max(1.0, deck_y - 0.24 - gy)
            add_oriented_box(scene, px, gy + h_p * 0.5, pz, yaw, 0.42, width * 0.55, h_p, "KS061_FormworkConcreteDE")
    return True


def add_cycle3_tower_details(scene, bh, bld, idx):
    """Add glazed stairwell bay cylinder + contrasting 1982 balcony stack + rooftop pergola on documenta towers."""
    if not getattr(bh, "faces", None):
        return
    # pick clear faces (strip outward 2.2m dry)
    clear = []
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        if fr["L"] < 6.2:
            continue
        ok = True
        for fu in (0.12, 0.3, 0.5, 0.7, 0.88):
            u = fr["L"] * fu
            for dd in (0.0, 0.7, 1.4, 2.1, 2.4):
                px = fr["p0"][0] + fr["ux"] * u + fr["nx"] * dd
                pz = fr["p0"][1] + fr["uz"] * u + fr["nz"] * dd
                if is_asphalt(scene.fsb, px, pz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            clear.append((i, fr))
    if not clear:
        return
    # 1) glazed cylindrical stairwell bay on longest clear face
    clear.sort(key=lambda t: -t[1]["L"])
    fi, fr = clear[0]
    y0 = bh.plinth_top_y
    y1 = bh.eave_y
    add_stairwell_cylinder(scene, fr, fr["L"] * 0.50, y0 + 0.2, y1 + 0.15,
                           radius=1.15, bands=5, wall_mat="KS061_FormworkConcreteDE")
    # 2) contrasting balcony stacks on next clear face(s) across floors 2..5
    for k in range(1, min(3, len(clear))):
        fi2, fr2 = clear[k]
        yaw_f = math.atan2(fr2["uz"], fr2["ux"])
        n_st = 1 if fr2["L"] < 9.0 else 2
        for b in range(n_st):
            uc = fr2["L"] * (0.5 if n_st == 1 else (0.28 + 0.44 * b))
            for fl in range(2, min(bh.floors, 6)):
                wy_b = bh.plinth_top_y + fl * bh.floor_h + 0.05
                if wy_b > bh.eave_y - 1.2:
                    break
                add_face_accent_stack(scene, fr2, uc, wy_b, yaw_f, w=2.0, d=0.92,
                                      style=(idx + fl + k) % 4,
                                      slab_mat=("KS061_FormworkConcreteDE" if (fl + k) % 2 == 0 else "SandstoneBuffDE"))
                # Cycle 4: hanging terracotta planter trough below every other balcony slab
                if (fl + k) % 2 == 0:
                    hx = fr2["p0"][0] + fr2["ux"] * uc + fr2["nx"] * 0.50
                    hz = fr2["p0"][1] + fr2["uz"] * uc + fr2["nz"] * 0.50
                    add_oriented_box(scene, hx, wy_b - 0.32, hz, yaw_f, 1.25, 0.24, 0.22, "TerracottaDE")
                    add_oriented_box(scene, hx, wy_b - 0.48, hz, yaw_f, 1.15, 0.22, 0.18, "PlanterGreenDE")
    # 3) Cycle 8: tower crowns are built with polygon-conforming tier rectangles in add_doc_tower_crown();
    # no rooftop pergola here (it clipped the stepped crown on the 25.6 m / 31.8 m towers).
    return


def add_doc_tower_crown(scene, bh, bld, idx):
    """Cycle 8: polygon-conforming stepped setback crown on documenta urbana towers (25.6 m / 31.8 m).
    Each setback tier is assembled from axis-aligned rectangles strictly inside the true stair-stepped
    footprint (grid-eroded inset), alternating cool/warm board-marked Sichtbeton with dark expansion-joint
    reveal strips, glazed ribbon bands, a glazed skylight lantern, mechanical penthouse & antenna."""
    raw_poly = bld["polygon_world"]
    pts, pcx, pcz = _poly_area_centroid(raw_poly)
    try:
        corners, met = kbk.oriented_rect_from_poly(pts)
        yaw = float(met["yaw_rad"])
        L_obb, W_obb = float(met["length"]), float(met["width"])
    except Exception:
        yaw = 0.0
        L_obb, W_obb = 24.0, 20.0
    h_total = float(bld.get("height_m") or 20.0)
    eave_y = float(bh.eave_y)
    c_mat = "KS061_FormworkConcreteWarmDE" if idx % 2 == 0 else "KS061_FormworkConcreteDE"
    c_alt = "KS061_FormworkConcreteDE" if idx % 2 == 0 else "KS061_FormworkConcreteWarmDE"
    ca, sa = math.cos(yaw), math.sin(yaw)

    def box_local(u, v, yc, h, du, dv, mat):
        wx = pcx + u * ca - v * sa
        wz = pcz + u * sa + v * ca
        if not _is_clear_of_asphalt(scene, wx, wz, pad=0.45):
            return False
        add_oriented_box(scene, wx, yc, wz, yaw, du, dv, h, mat)
        return True

    # 3 progressively stepped-back tiers: (inset, height, base_y, mat)
    tiers = [
        (1.15, 2.00, eave_y, c_mat),
        (2.55, 1.55, eave_y + 2.00, c_alt),
        (3.95, 1.25, eave_y + 3.55, c_mat),
    ]
    top_rect = None
    for ti, (inset, h_t, y0_t, mat_t) in enumerate(tiers):
        rects = _poly_cover_rects_local(pts, pcx, pcz, yaw, inset=inset, cell=0.70, min_run=2, min_col=2)
        rects.sort(key=lambda r: -((r[1] - r[0]) * (r[3] - r[2])))
        if ti == 2 and len(rects) > 4:
            rects = rects[:4]
        if ti == 1 and len(rects) > 8:
            rects = rects[:8]
        placed_any = False
        for ri, (u0, u1, v0, v1) in enumerate(rects):
            du, dv = u1 - u0, v1 - v0
            if du < 0.8 or dv < 0.8:
                continue
            um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            yc = y0_t + h_t * 0.5
            m_use = mat_t if (ri % 2 == 0 or ti == 2) else (c_mat if mat_t == c_alt else c_alt)
            if not box_local(um, vm, yc, h_t, du, dv, m_use):
                continue
            placed_any = True
            if ti >= 1:
                box_local(um, vm, y0_t + 0.05, 0.10, du + 0.06, dv + 0.06, "plinth_dark_de")
            if ti in (0, 1) and max(du, dv) >= 6.5 and ri < 4:
                y_g0, y_g1 = y0_t + h_t * 0.30, y0_t + h_t * 0.78
                if dv >= du:
                    # long faces are at u = u0 / u1
                    for side_u in (-1.0, 1.0):
                        uu = um + side_u * (du * 0.5 + 0.035)
                        for a_v, b_v in ((v0 + 0.45, v1 - 0.45),):
                            gx0, gz0 = pcx + uu * ca - a_v * sa, pcz + uu * sa + a_v * ca
                            gx1, gz1 = pcx + uu * ca - b_v * sa, pcz + uu * sa + b_v * ca
                            if not (is_asphalt(scene.fsb, gx0, gz0) or is_asphalt(scene.fsb, gx1, gz1)):
                                _quad_world_pts(scene, (gx0, y_g0, gz0), (gx1, y_g0, gz1),
                                                (gx1, y_g1, gz1), (gx0, y_g1, gz0), "THA7WindowAtlasDE")
                else:
                    for side_v in (1.0, -1.0):
                        vv = vm + side_v * (dv * 0.5 + 0.035)
                        gx0, gz0 = pcx + (u0 + 0.45) * ca - vv * sa, pcz + (u0 + 0.45) * sa + vv * ca
                        gx1, gz1 = pcx + (u1 - 0.45) * ca - vv * sa, pcz + (u1 - 0.45) * sa + vv * ca
                        if not (is_asphalt(scene.fsb, gx0, gz0) or is_asphalt(scene.fsb, gx1, gz1)):
                            _quad_world_pts(scene, (gx0, y_g0, gz0), (gx1, y_g0, gz1),
                                            (gx1, y_g1, gz1), (gx0, y_g1, gz0), "THA7WindowAtlasDE")
            if ti == 2 and (top_rect is None or du * dv > (top_rect[1] - top_rect[0]) * (top_rect[3] - top_rect[2])):
                top_rect = [u0, u1, v0, v1]
        if not placed_any and ti == 0:
            box_local(0.0, 0.0, y0_t + h_t * 0.5, h_t, L_obb * 0.68, W_obb * 0.68, mat_t)

    if top_rect is not None:
        u0, u1, v0, v1 = top_rect
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        du, dv = u1 - u0, v1 - v0
        y_top = eave_y + 4.80
        box_local(um, vm, y_top + 0.06, 0.12, min(du * 0.72, 5.2), min(dv * 0.66, 3.4), "plinth_dark_de")
        box_local(um, vm, y_top + 0.28, 0.32, min(du * 0.60, 4.4), min(dv * 0.54, 2.8), "THA7WindowAtlasDE")
        box_local(um, vm, y_top + 0.50, 0.12, min(du * 0.68, 5.0), min(dv * 0.62, 3.2), "DarkMetalFrameDE")

    if h_total >= 30.0:
        wpx = pcx + 0.4 * ca - 0.2 * sa
        wpz = pcz + 0.4 * sa + 0.2 * ca
        if _is_clear_of_asphalt(scene, wpx, wpz, pad=0.45):
            add_oriented_box(scene, wpx, eave_y + 4.80 + 1.15, wpz, yaw, 5.0, 3.4, 2.3, "concrete_conc")
            add_oriented_box(scene, wpx, eave_y + 4.80 + 2.02, wpz, yaw, 5.06, 3.46, 0.22, "plinth_dark_de")
            add_oriented_box(scene, wpx, eave_y + 4.80 + 2.48, wpz, yaw, 3.6, 2.2, 0.72, "DarkMetalFrameDE")
            add_oriented_box(scene, wpx, eave_y + 4.80 + 2.3 + 3.1, wpz, yaw, 0.22, 0.22, 6.2, "GalvSteelDE")
            add_oriented_box(scene, wpx, eave_y + 4.80 + 2.3 + 4.5, wpz, yaw + math.pi * 0.5, 1.6, 0.10, 0.10, "GalvSteelDE")
            add_oriented_box(scene, wpx, eave_y + 4.80 + 2.3 + 5.3, wpz, yaw + math.pi * 0.5, 1.1, 0.10, 0.10, "GalvSteelDE")
    else:
        if top_rect is not None:
            u0, u1, v0, v1 = top_rect
            um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            y_top = eave_y + 4.80 + 0.56
            box_local(um, vm, y_top + 0.34, 0.68, min(2.6, (u1 - u0) * 0.42), min(2.0, (v1 - v0) * 0.42), "concrete_conc")
            box_local(um, vm, y_top + 0.72, 0.10, min(2.75, (u1 - u0) * 0.45), min(2.15, (v1 - v0) * 0.45), "plinth_dark_de")


def add_doc_terrace_sculpt(scene, bh, corners, h_total, idx):
    """Iconic 1982 documenta urbana terraced housing: stepped upper tiers + folded roofs + loggia frames."""
    met = kbk.oriented_rect_from_poly(corners)[1]
    cx, cz = float(met["cx"]), float(met["cz"])
    L, W = float(met["length"]), float(met["width"])
    yaw = float(met["yaw_rad"])
    ca, sa = math.cos(yaw), math.sin(yaw)
    gy = bh.ground_y_min
    eave_y = bh.eave_y
    wall = bh.wall_mat
    # Cycle 5: alternate cool & warm-ochre board-marked Sichtbeton across terrace rows for tonal richness
    c_mat = "KS061_FormworkConcreteWarmDE" if idx % 2 == 0 else "KS061_FormworkConcreteDE"

    # Local (u along length, v across width) -> world XZ
    def wpt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    # 1) Stepped upper attic tiers (4 segments stepping UP along the long axis)
    n_seg = 4
    seg_l = L / n_seg
    h_base = min(2.05, max(1.35, h_total * 0.22))
    for k in range(n_seg):
        u_mid = -L * 0.5 + seg_l * (k + 0.5)
        step_h = h_base * (0.68 + 0.22 * k)
        depth_v = W * (0.62 - 0.07 * k)
        v_back = -(W * 0.5 - depth_v * 0.5 - 0.15)
        # ensure tier + canopy strip stays off asphalt; shrink canopy if tight
        scale_can = 1.0
        if not _strip_clear_of_asphalt(scene, wpt, L * 0.52, v_back - depth_v * 0.5 - 0.30,
                                       v_back + depth_v * 0.5 + 0.65, pad=0.45):
            if _strip_clear_of_asphalt(scene, wpt, L * 0.52, v_back - depth_v * 0.5 - 0.05,
                                       v_back + depth_v * 0.5 + 0.05, pad=0.2):
                scale_can = 0.0
            else:
                continue
        wx, wz = wpt(u_mid, v_back)
        y_mid = eave_y + step_h * 0.5
        add_oriented_box(scene, wx, y_mid, wz, yaw, seg_l * 0.97, depth_v, step_h, c_mat if k % 2 == 0 else wall)
        if scale_can > 0.0:
            # Folded / slanted concrete roof canopy on top of each tier
            y_hi = eave_y + step_h + 0.55
            y_lo = eave_y + step_h + 0.15
            v_f = v_back + depth_v * 0.5 + 0.55
            v_b = v_back - depth_v * 0.5 - 0.25
            ax, az = wpt(u_mid - seg_l * 0.52, v_f)
            bx, bz = wpt(u_mid + seg_l * 0.52, v_f)
            dx_, dz_ = wpt(u_mid + seg_l * 0.52, v_b)
            ex_, ez_ = wpt(u_mid - seg_l * 0.52, v_b)
            _quad_world_pts(scene, (ax, y_lo, az), (bx, y_lo, bz), (dx_, y_hi, dz_), (ex_, y_hi, ez_), "roof_metal_de")
            # front fascia of folded canopy
            _quad_world_pts(scene, (ax, y_lo - 0.22, az), (bx, y_lo - 0.22, bz), (bx, y_lo, bz), (ax, y_lo, az), c_mat)
        # recessed loggia glazing on upper tier front
        lv = v_back + depth_v * 0.5 + 0.02
        gx0, gz0 = wpt(u_mid - seg_l * 0.34, lv)
        gx1, gz1 = wpt(u_mid + seg_l * 0.34, lv)
        _quad_world_pts(scene, (gx0, eave_y + 0.45, gz0), (gx1, eave_y + 0.45, gz1),
                        (gx1, eave_y + step_h - 0.18, gz1), (gx0, eave_y + step_h - 0.18, gz0), "THA7WindowAtlasDE")
        # pergola slats over front terraces
        for j in range(3):
            uu = u_mid - seg_l * 0.35 + j * seg_l * 0.35
            px, pz = wpt(uu, v_back + depth_v * 0.5 + 0.45)
            if not is_asphalt(scene.fsb, px, pz):
                add_oriented_box(scene, px, eave_y + 0.28, pz, yaw, 0.14, 1.25, 0.12, c_mat)
        # Cycle 4: hanging terracotta planter trough + vine foliage trailing under upper tier edge
        px_h, pz_h = wpt(u_mid, v_back + depth_v * 0.5 + 0.25)
        if not is_asphalt(scene.fsb, px_h, pz_h):
            add_oriented_box(scene, px_h, eave_y - 0.08, pz_h, yaw, seg_l * 0.56, 0.28, 0.26, "TerracottaDE")
            if k % 2 == 0:
                add_oriented_box(scene, px_h, eave_y - 0.30, pz_h, yaw, seg_l * 0.50, 0.24, 0.20, "PlanterGreenDE")
        # Cycle 6: thin dark expansion-joint reveal strip between alternating warm/cool Sichtbeton tiers
        px_j, pz_j = wpt(u_mid, v_back + depth_v * 0.5 + 0.015)
        if scale_can > 0.0 and not is_asphalt(scene.fsb, px_j, pz_j):
            add_oriented_box(scene, px_j, eave_y + 0.06, pz_j, yaw, seg_l * 0.96, 0.06, 0.10, "plinth_dark_de")

    # 2) Deep folded concrete loggia frames along the main (front, +v) facade at eave level
    v_front = W * 0.5
    front_ok = _strip_clear_of_asphalt(scene, wpt, L + 0.5, v_front - 0.05, v_front + 1.58, pad=0.45)
    if front_ok:
        for k in range(n_seg + 1):
            u_fin = -L * 0.5 + seg_l * k
            px, pz = wpt(u_fin, v_front + 0.72)
            add_oriented_box(scene, px, eave_y - 1.05, pz, yaw, 0.30, 1.55, 2.25, c_mat)
        # continuous overhanging concrete canopy slab along full front
        mx, mz = wpt(0.0, v_front + 0.72)
        add_oriented_box(scene, mx, eave_y + 0.12, mz, yaw, L + 0.5, 1.60, 0.24, c_mat)
    # recessed continuous loggia balcony shadow band on upper floor (flush with wall, always safe)
    p_l0 = wpt(-L * 0.5 + 1.2, v_front + 0.05)
    p_l1 = wpt(L * 0.5 - 1.2, v_front + 0.05)
    _quad_world_pts(scene, (p_l0[0], eave_y - 2.05, p_l0[1]), (p_l1[0], eave_y - 2.05, p_l1[1]),
                    (p_l1[0], eave_y - 0.35, p_l1[1]), (p_l0[0], eave_y - 0.35, p_l0[1]), "THA7WindowAtlasDE")
    # Cycle 3: organic curving terracotta planter troughs + teal-steel balcony accent plates + vine pergolas
    if front_ok:
        for k in range(n_seg):
            u_c = -L * 0.5 + seg_l * (k + 0.5)
            # curved/angled planter troughs (3 angled boxes form organic curve on terrace lip)
            for ang_off, dv in ((-0.22, 1.20), (0.0, 1.42), (0.22, 1.20)):
                px, pz = wpt(u_c + ang_off * seg_l * 0.32, v_front + dv)
                if not is_asphalt(scene.fsb, px, pz):
                    add_oriented_box(scene, px, eave_y - 0.62, pz, yaw + ang_off, seg_l * 0.34, 0.34, 0.42, "TerracottaDE")
                    if k % 2 == 0 and ang_off == 0.0:
                        add_oriented_box(scene, px, eave_y - 0.34, pz, yaw, seg_l * 0.28, 0.30, 0.26, "PlanterGreenDE")
            # contrasting teal-steel / white balcony plate at 1st floor front
            px2, pz2 = wpt(u_c, v_front + 0.42)
            if not is_asphalt(scene.fsb, px2, pz2):
                rmat = "TealSteelDE" if (k + idx) % 2 == 0 else "WhiteFrameDE"
                add_oriented_box(scene, px2, bh.plinth_top_y + bh.floor_h + 0.52, pz2, yaw,
                                 seg_l * 0.74, 0.06, 0.82, rmat)
    # rooftop timber pergola with green vine trough (folded upper terrace roof)
    add_rooftop_pergola(scene, cx, cz, yaw, min(5.2, L * 0.16), min(3.6, W * 0.34), eave_y + h_base * 0.72, idx)


def add_doc_slab_sculpt(scene, bh, corners, h_total, idx):
    """Sculpted concrete loggia fins + stepped roof pavilions on documenta urbana 10-16m slabs."""
    met = kbk.oriented_rect_from_poly(corners)[1]
    cx, cz = float(met["cx"]), float(met["cz"])
    L, W = float(met["length"]), float(met["width"])
    yaw = float(met["yaw_rad"])
    ca, sa = math.cos(yaw), math.sin(yaw)
    eave_y = bh.eave_y
    wall = bh.wall_mat
    # Cycle 5: alternate cool & warm-ochre board-marked Sichtbeton on slab loggia fins/bands
    c_mat = "KS061_FormworkConcreteWarmDE" if idx % 2 == 0 else "KS061_FormworkConcreteDE"

    def wpt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    v_front = W * 0.5 + 0.03
    front_ok = _strip_clear_of_asphalt(scene, wpt, L + 0.4, W * 0.5 - 0.05, W * 0.5 + 1.22, pad=0.45)
    if front_ok:
        # vertical concrete loggia fins across main facade
        n_fin = 4 if L < 22.0 else 6
        for k in range(n_fin + 1):
            u_f = -L * 0.5 + (L * k / n_fin)
            px, pz = wpt(u_f, W * 0.5 + 0.55)
            # ground the fin base to local terrain
            f_gy = footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.4) - 0.35
            f_top = eave_y + 0.45
            add_oriented_box(scene, px, (f_gy + f_top) * 0.5, pz, yaw, 0.32, 1.15, max(1.0, f_top - f_gy), c_mat)
        # continuous loggia slab band at each floor + thin dark expansion-joint reveal on outer lip
        for fl in range(1, bh.floors + 1):
            yy = min(eave_y + 0.20, bh.plinth_top_y + fl * bh.floor_h)
            px, pz = wpt(0.0, W * 0.5 + 0.58)
            add_oriented_box(scene, px, yy, pz, yaw, L + 0.4, 1.25, 0.20, c_mat)
            if fl == 1 or fl == bh.floors:
                pjx, pjz = wpt(0.0, W * 0.5 + 1.21)
                if not is_asphalt(scene.fsb, pjx, pjz):
                    add_oriented_box(scene, pjx, yy, pjz, yaw, L + 0.36, 0.06, 0.12, "plinth_dark_de")
    # Cycle 4: glazed skylight vent boxes atop roof pavilion
    pav_sk_x, pav_sk_z = wpt(-L * 0.12, W * 0.05)
    if not is_asphalt(scene.fsb, pav_sk_x, pav_sk_z):
        add_oriented_box(scene, pav_sk_x, eave_y + 1.25 + 0.10 + 0.16, pav_sk_z, yaw,
                         min(2.4, L * 0.12), min(1.4, W * 0.14), 0.32, "THA7WindowAtlasDE")
    # deep shadow recess glazing strip on upper floor behind fins (flush with wall)
    p0 = wpt(-L * 0.5 + 0.8, v_front)
    p1 = wpt(L * 0.5 - 0.8, v_front)
    _quad_world_pts(scene, (p0[0], eave_y - 1.9, p0[1]), (p1[0], eave_y - 1.9, p1[1]),
                    (p1[0], eave_y - 0.45, p1[1]), (p0[0], eave_y - 0.45, p0[1]), "THA7WindowAtlasDE")
    # stepped roof pavilion (1-2 setbacks) -- strictly inside footprint
    pav_h = 1.25 if h_total >= 13.0 else 0.85
    add_oriented_box(scene, cx, eave_y + pav_h * 0.5, cz, yaw, L * 0.56, W * 0.42, pav_h, wall)
    if L >= 24.0:
        px2, pz2 = wpt(-L * 0.14, -W * 0.08)
        add_oriented_box(scene, px2, eave_y + pav_h + 0.55, pz2, yaw, L * 0.26, W * 0.24, 1.1, c_mat)
    # Cycle 3: teal-steel & terracotta balcony accent band + rooftop vine pergola on 14-16m slabs
    if front_ok and h_total >= 12.5:
        rmat = "TealSteelDE" if idx % 2 == 0 else "TerracottaDE"
        for k in range(n_fin // 2):
            u_c = -L * 0.38 + (L * 0.76) * (k + 0.5) / max(1, n_fin // 2)
            pxb, pzb = wpt(u_c, W * 0.5 + 0.66)
            yy = bh.plinth_top_y + bh.floor_h + 0.42
            if not is_asphalt(scene.fsb, pxb, pzb):
                add_oriented_box(scene, pxb, yy, pzb, yaw, min(2.4, L * 0.14), 0.07, 0.76, rmat)
        pxp, pzp = wpt(L * 0.12, -W * 0.04)
        add_oriented_box(scene, pxp, eave_y + pav_h + 0.26, pzp, yaw, min(3.6, L * 0.16), 0.45, 0.42, "TerracottaDE")
        add_oriented_box(scene, pxp, eave_y + pav_h + 0.62, pzp, yaw, min(3.3, L * 0.145), 0.38, 0.36, "PlanterGreenDE")


# ---------------------------------------------------------------------------
# Dulles / standard building emitter
# ---------------------------------------------------------------------------

ROOF_ENRICH_MAX = {
    "ks061_blk1_susterfeld_w": 11,
    "ks061_blk2_susterfeld_e": 13,
    "ks061_blk3_mid_s": 16,
    "ks061_blk5_hellboehn_s": 24,
    "ks061_blk6_hellboehn_ch": 12,
}
_ROOF_ENRICH_USED = {}
_PORCH_ENRICH_MAX = {
    "ks061_blk1_susterfeld_w": 5,
    "ks061_blk2_susterfeld_e": 5,
    "ks061_blk3_mid_s": 5,
    "ks061_blk5_hellboehn_s": 6,
}
_PORCH_ENRICH_USED = {}


def add_entry_porch_canopy(scene, bh, footprint, idx=0):
    """Cycle 8: compact bespoke entry porch canopy on a pitched-roof Suesterfeld/Helleboehn home.
    Timber door leaf, slim steel posts, concrete porch slab + flat projecting canopy roof (~60 tris)."""
    if len(footprint) != 4:
        return False
    p = [(float(q[0]), float(q[1])) for q in footprint]
    e0x, e0z = p[1][0] - p[0][0], p[1][1] - p[0][1]
    e1x, e1z = p[2][0] - p[1][0], p[2][1] - p[1][1]
    l0, l1 = math.hypot(e0x, e0z), math.hypot(e1x, e1z)
    if l0 >= l1:
        fi, fl = 0, l0
        ux, uz = e0x / l0, e0z / l0
    else:
        fi, fl = 1, l1
        ux, uz = e1x / l1, e1z / l1
    if fl < 6.0:
        return False
    fr = bh.faces[str(fi)]
    nx, nz = fr["nx"], fr["nz"]
    uc = fl * (0.34 if idx % 2 == 0 else 0.66)
    p0x, p0z = fr["p0"]
    cx = p0x + fr["ux"] * uc + nx * 0.52
    cz = p0z + fr["uz"] * uc + nz * 0.52
    # verify outward 1.05 m strip clear of asphalt
    for du_ in (-1.05, 0.0, 1.05):
        for dd_ in (0.15, 0.60, 1.05):
            qx = p0x + fr["ux"] * (uc + du_) + nx * dd_
            qz = p0z + fr["uz"] * (uc + du_) + nz * dd_
            if is_asphalt(scene.fsb, qx, qz):
                return False
    qx0 = p0x + fr["ux"] * (uc - 1.05) + nx * 0.05
    qz0 = p0z + fr["uz"] * (uc - 1.05) + nz * 0.05
    qx1 = p0x + fr["ux"] * (uc + 1.05) + nx * 0.05
    qz1 = p0z + fr["uz"] * (uc + 1.05) + nz * 0.05
    gy = footprint_min_ground_y(scene.fsb, 0.5 * (qx0 + qx1), 0.5 * (qz0 + qz1), footprint_r=0.6)
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    y_can = bh.plinth_top_y + 2.38
    # projecting flat canopy slab + dark fascia lip + 2 slim galvanized posts + timber door + concrete step
    add_oriented_box(scene, cx, y_can, cz, yaw_f, 2.25, 1.05, 0.14, "concrete_conc")
    add_oriented_box(scene, cx + nx * 0.48, y_can - 0.05, cz + nz * 0.48, yaw_f, 2.25, 0.10, 0.18, "plinth_dark_de")
    for su in (-0.96, 0.96):
        px_ = p0x + fr["ux"] * (uc + su) + nx * 0.94
        pz_ = p0z + fr["uz"] * (uc + su) + nz * 0.94
        pgy = footprint_min_ground_y(scene.fsb, px_, pz_, footprint_r=0.3) - 0.25
        hpt = max(0.8, y_can - 0.10 - pgy)
        add_oriented_box(scene, px_, pgy + hpt * 0.5, pz_, yaw_f, 0.075, 0.075, hpt, "GalvSteelDE")
    # recessed doorway trim + timber leaf flush on face
    quad_face(scene, fr, uc - 0.52, uc + 0.52, bh.plinth_top_y + 0.02, bh.plinth_top_y + 2.12, 0.035, "DarkMetalFrameDE")
    quad_face(scene, fr, uc - 0.42, uc + 0.42, bh.plinth_top_y + 0.08, bh.plinth_top_y + 2.04, 0.06, "FurnDE_Timber")
    # concrete step slab at ground
    stx = p0x + fr["ux"] * uc + nx * 0.38
    stz = p0z + fr["uz"] * uc + nz * 0.38
    add_oriented_box(scene, stx, gy + 0.12, stz, yaw_f, 1.55, 0.72, 0.34, "granite_de")
    return True


def add_roof_finial_and_gable_vent(scene, bh, footprint, roof_mat="roof_slate_de", variant=0):
    """Cycle 7: painted timber louvered attic vent gables on both short gable ends + an
    ornamental ridge-end finial rod (doubleSided materials, ~36-48 tris per home)."""
    if len(footprint) != 4:
        return False
    p = [(float(q[0]), float(q[1])) for q in footprint]
    e0x, e0z = p[1][0] - p[0][0], p[1][1] - p[0][1]
    e1x, e1z = p[2][0] - p[1][0], p[2][1] - p[1][1]
    l0, l1 = math.hypot(e0x, e0z), math.hypot(e1x, e1z)
    if l0 < 5.0 or l1 < 4.0:
        return False
    if l0 >= l1:
        rx, rz = e0x / l0, e0z / l0
        ridge_len, span = l0, l1
    else:
        rx, rz = e1x / l1, e1z / l1
        ridge_len, span = l1, l0
    if bh.roof_h < 1.0 or span < 4.0:
        return False
    cx = 0.25 * sum(q[0] for q in p)
    cz = 0.25 * sum(q[1] for q in p)
    y_eave = bh.eave_y
    y_ridge = y_eave + bh.roof_h

    def W(u, v, y):
        return (cx + rx * u - rz * v, float(y), cz + rz * u + rx * v)

    # 1) Painted timber attic vent gables on both short gable ends
    f0, f1 = 0.20, 0.64
    hw0 = min(0.48, span * 0.5 * 0.66)
    hw1 = min(0.26, span * 0.5 * 0.30)
    y0 = y_eave + bh.roof_h * f0
    y1 = y_eave + bh.roof_h * f1
    for sgn in (-1.0, 1.0):
        ue = sgn * (ridge_len * 0.5 + 0.03)
        _quad_world_pts(scene, W(ue, -hw0, y0), W(ue, hw0, y0), W(ue, hw1, y1), W(ue, -hw1, y1), "TimberPergolaDE")
        ue2 = sgn * (ridge_len * 0.5 + 0.055)
        _quad_world_pts(scene, W(ue2, -hw0 * 0.70, y0 + 0.09), W(ue2, hw0 * 0.70, y0 + 0.09),
                        W(ue2, hw1 * 0.62, y1 - 0.09), W(ue2, -hw1 * 0.62, y1 - 0.09), "plinth_dark_de")
        ue3 = sgn * (ridge_len * 0.5 + 0.068)
        _quad_world_pts(scene, W(ue3, -0.05, y0 + 0.11), W(ue3, 0.05, y0 + 0.11),
                        W(ue3, 0.05, y1 - 0.11), W(ue3, -0.05, y1 - 0.11), "TimberPergolaDE")
    # 2) Ridge-end ornamental finial (iron rod + cap + occasional wind-vane arm)
    u_end = (ridge_len * 0.5 + 0.02) * (1.0 if variant % 2 == 0 else -1.0)
    fx, _, fz = W(u_end, 0.0, y_ridge)
    yaw_r = math.atan2(rz, rx)
    add_oriented_box(scene, fx, y_ridge + 0.36, fz, yaw_r, 0.065, 0.065, 0.82, "DarkMetalFrameDE")
    add_oriented_box(scene, fx, y_ridge + 0.82, fz, yaw_r, 0.15, 0.15, 0.16, "plinth_dark_de")
    if variant % 3 == 0:
        add_oriented_box(scene, fx, y_ridge + 0.58, fz, yaw_r + math.pi * 0.5, 0.32, 0.035, 0.035, "DarkMetalFrameDE")
    return True


def add_cycle2_building(scene, bld, bbox, idx, theme, placed_footprints, density="high", ultra_light=False):
    poly = _clean_poly(bld["polygon_world"])
    if len(poly) < 3:
        return None
    # Cycle 3: asphalt-clipped recovery footprints for 2 previously skipped edge-overlap buildings
    CLIP_RECOVER = {
        "way/372590589": [(2961.1, -4583.5), (2966.6, -4574.0), (2958.8, -4569.5), (2953.3, -4579.0)],
        "way/372590593": [(2989.9, -4619.3), (2994.7, -4606.2), (2987.2, -4603.5), (2982.4, -4616.6)],
    }
    if (bld.get("id") in CLIP_RECOVER) and _dense_hits_poly(scene, poly, pad=0.70):
        poly = [(float(p[0]), float(p[1])) for p in CLIP_RECOVER[bld.get("id")]]
    # Clip polygon inside sector bbox (margin 1.0m)
    cx0 = sum(p[0] for p in poly) / len(poly)
    cz0 = sum(p[1] for p in poly) / len(poly)
    if not (bbox[0] + 0.5 <= cx0 <= bbox[1] - 0.5 and bbox[2] + 0.5 <= cz0 <= bbox[3] - 0.5):
        return None

    nm = (bld.get("name") or "").strip()
    btype = (bld.get("building_type") or "").lower()
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    area = float(bld.get("area_m2") or 100.0)
    is_church = (nm == "Dreifaltigkeitskirche" or btype == "church")
    is_doc_geo = (bld["cx"] >= 3040.0 and bld["cz"] >= -4850.0)

    if is_church:
        return None  # handled by bespoke add_dreifaltigkeitskirche

    poly_clear = _clear_poly_off_asphalt(scene, poly)
    if poly_clear is None:
        return None

    wall_mat, roof, roof_mat = _pick_wall_roof(bld, idx, theme)
    nv = len(poly_clear)
    poly_area = _poly_area(poly_clear)

    # Decide footprint & roof type: exact polygons only for 4-verts, civic/hero landmarks,
    # and iconic documenta urbana towers/slabs; others use clean oriented rect.
    corners = None
    met = None
    ratio = 9.9
    try:
        corners_raw, met = kbk.oriented_rect_from_poly(poly_clear)
        corners = corners_raw
        ratio = float(met["area"]) / max(1.0, poly_area)
    except Exception:
        ratio = 9.9

    is_civic = btype in ("school", "kindergarten", "commercial", "retail", "government", "ruins")
    is_doc_hero = is_doc_geo and (h_total >= 20.0)
    # Cycle 8: bespoke documenta urbana stair-stepped footprints use the CLEANED exact polygon
    # (eliminates oversized OBB blank party walls on 23-34-vertex stepped slabs & towers), while
    # true diagonal/diamond residential blocks keep their oriented rect to avoid non-rectilinear shells.
    is_doc_stepped = (is_doc_geo and btype != "terrace" and 5 <= nv <= 14 and density != "low"
                      and ratio >= 1.45 and area >= 180.0)
    use_exact = (nv <= 4) or is_civic or is_doc_hero or is_doc_stepped or (ratio > 1.65 and area >= 240.0)
    if not use_exact and corners is not None:
        cr = _clear_poly_off_asphalt(scene, corners)
        if cr is not None and _poly_area(cr) >= 16.0:
            footprint = cr
            use_exact = False
        else:
            footprint = poly_clear
            use_exact = True
    else:
        footprint = _poly_clean_world(poly_clear) if is_doc_stepped else poly_clear
        use_exact = True

    n_fp = len(footprint)
    if roof == "gable" and n_fp != 4:
        roof = "flat"
        roof_mat = "roof_metal_de" if is_doc_geo else "roof_slate_de"

    # Documenta towers (>=20m) use a shorter shell + stepped crown
    is_doc_tower = is_doc_geo and h_total >= 20.0
    is_doc_terr = is_doc_geo and btype == "terrace" and n_fp == 4
    if is_doc_tower:
        roof = "flat"

    # Floors / floor_h to match exact h_total
    if is_doc_tower:
        crown_h = 4.8
        shell_h = max(6.0, h_total - crown_h - 0.65)
        floors = max(3, int(round(shell_h / 3.1)))
        floor_h = max(2.65, shell_h / floors)
    elif is_doc_terr:
        # Main shell = 2 floors (or 1 for very low 3.9m terraces); upper stepped tiers added on top
        if h_total <= 5.2:
            floors = 1
            floor_h = max(2.3, h_total - 0.65 - 1.0)
        else:
            floors = 2
            floor_h = max(2.65, (h_total - 0.65 - 2.0) / 2.0)
        roof = "flat"
        roof_mat = "concrete_conc"
    elif roof == "flat":
        roof_allow = 0.55
        floors = max(1, min(12, int(round(max(1.0, (h_total - 0.65 - roof_allow)) / 3.1))))
        floor_h = max(2.15, (max(2.0, h_total - 0.65 - roof_allow)) / floors)
    else:
        if n_fp == 4:
            W_span = min(
                math.hypot(footprint[1][0] - footprint[0][0], footprint[1][1] - footprint[0][1]),
                math.hypot(footprint[2][0] - footprint[1][0], footprint[2][1] - footprint[1][1]),
            )
            roof_allow = min(3.6, max(1.6, W_span * 0.30))
        else:
            roof_allow = 2.0
        floors = max(1, min(8, int(round(max(1.0, (h_total - 0.65 - roof_allow)) / 3.0))))
        floor_h = max(2.35, (max(2.0, h_total - 0.65 - roof_allow)) / floors)

    bname = (bld.get("id") or f"b_{idx}").replace("/", "_").replace(" ", "_")[:26]
    bh = scene.add_building(
        footprint, floors=floors, floor_h=round(floor_h, 3), roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"b_{idx:03d}_{bname}",
    )
    bh.flush_faces()

    if not ultra_light:
        _emit_building_facade(scene, bh, bld, idx, wall_mat, roof, is_doc_geo, density=density)
    else:
        # Ultra-light fallback for final tail of dense blocks: keep full 4-sided shell + roof + plinth,
        # add 1 window bay on longest face so every building still reads as inhabited while preserving car budget.
        try:
            fr0 = bh.faces["0"]
            if fr0["L"] >= 3.5:
                uc0 = fr0["L"] * 0.5
                wy0 = bh.plinth_top_y + 0.95
                wh0 = min(1.35, max(0.85, bh.floor_h - 1.25))
                emit_fast_window(scene, fr0, uc0, wy0, 1.15, wh0, "WhiteFrameDE", style="simple", with_sill=False)
        except Exception:
            pass

    # Documenta sculpting
    if is_doc_geo and h_total >= 20.0 and PROBE_ONLY:
        print(f"[doc] {bld.get('id')} dens={density} ultra={ultra_light} use_exact={use_exact} nfp={n_fp}", flush=True)
    if is_doc_stepped and PROBE_ONLY:
        print(f"[stepped] {bld.get('id')} nv={nv} ratio={ratio:.2f} area={area:.0f} nfp={n_fp}", flush=True)
    if is_doc_geo and not ultra_light:
        if is_doc_tower:
            add_doc_tower_crown(scene, bh, bld, idx)
            add_cycle3_tower_details(scene, bh, bld, idx)
        elif is_doc_terr:
            add_doc_terrace_sculpt(scene, bh, footprint, h_total, idx)
        elif h_total >= 10.0 and area >= 150.0 and density != "low" and n_fp == 4 and _budget(scene, 3600) > 400:
            add_doc_slab_sculpt(scene, bh, footprint, h_total, idx)

    # Lightweight rooftop chimney / HVAC
    if density != "low" and area >= 140.0 and not is_doc_geo and btype not in SKIP_TYPES and n_fp <= 6:
        cx = sum(p[0] for p in footprint) / n_fp
        cz = sum(p[1] for p in footprint) / n_fp
        if roof == "flat":
            add_world_box(scene, cx - 1.0, bh.eave_y + 0.15, cz - 0.8,
                          cx + 1.0, bh.eave_y + 1.25, cz + 0.8, "plaster_grey_de")
        else:
            gy_top = bh.eave_y + bh.roof_h * 0.45
            add_world_box(scene, cx - 0.36, gy_top, cz - 0.36,
                          cx + 0.36, gy_top + 0.80, cz + 0.36, "brick_red_de")
            # Cycle 3: gable dormer on selected pitched-roof Suesterfeld/Helleboehn homes
            if density != "low" and area >= 95.0 and n_fp == 4 and (idx % 3 == 0) and bh.floors >= 2:
                dw = ("plaster_cream_de", "plaster_warm_de", "PlasterRoseDE", "PlasterOchreDE")[idx % 4]
                dr = "roof_clay_de" if roof_mat != "roof_clay_de" else "roof_slate_de"
                add_roof_dormer(scene, bh, footprint, idx=idx, wall_mat=dw, roof_mat=dr)

    # Cycle 7/8: painted timber attic vent gables + ridge-end finials on selected pitched-roof homes
    if (roof == "gable" and n_fp == 4 and not is_doc_geo and density != "low" and not ultra_light
            and area >= 68.0 and bh.floors <= 4 and (idx % 2 == 0 or idx % 3 == 1)):
        used_re = _ROOF_ENRICH_USED.get(scene.name, 0)
        if used_re < ROOF_ENRICH_MAX.get(scene.name, 0) and _budget(scene, 1900) > 180:
            if add_roof_finial_and_gable_vent(scene, bh, footprint, roof_mat=roof_mat, variant=idx):
                _ROOF_ENRICH_USED[scene.name] = used_re + 1

    # Cycle 8: compact entry porch canopies (timber door, steel posts, concrete slab/canopy) on selected homes
    if (roof == "gable" and n_fp == 4 and not is_doc_geo and density != "low" and not ultra_light
            and area >= 80.0 and bh.floors <= 4 and scene.name in _PORCH_ENRICH_MAX
            and (idx % 3 == 1)):
        used_po = _PORCH_ENRICH_USED.get(scene.name, 0)
        if used_po < _PORCH_ENRICH_MAX.get(scene.name, 0) and _budget(scene, 1500) > 160:
            if add_entry_porch_canopy(scene, bh, footprint, idx=idx):
                _PORCH_ENRICH_USED[scene.name] = used_po + 1

    return bh


# ---------------------------------------------------------------------------
# Dreifaltigkeitskirche bespoke hero (nave + slate roof + SW campanile + churchyard)
# ---------------------------------------------------------------------------

def add_dreifaltigkeitskirche(scene, bld, placed_footprints=None):
    if placed_footprints is None:
        placed_footprints = []
    poly = _clean_poly(bld["polygon_world"])
    if _dense_hits_poly(scene, poly, pad=0.70):
        poly = _clear_poly_off_asphalt(scene, poly, pad=0.70)
        if poly is None:
            return
    h_nave = 11.2
    floors = 3
    floor_h = (h_nave - 0.70 - 1.2) / floors
    bh = scene.add_building(
        poly, floors=floors, floor_h=round(floor_h, 3), roof="flat", roof_mat="roof_slate_de",
        wall_mat="stone_wall_de", plinth_h=0.70, mask=False, collider=True,
        name="dreifaltigkeitskirche_nave",
    )
    bh.flush_faces()
    eave_y = bh.eave_y
    ridge_y = eave_y + 3.35

    # 1) Main nave slate gable roof: ridge runs E-W at z=-5108.6, x from 3420.6 to 3447.6
    mx0, mx1 = 3420.6, 3447.6
    mz_n, mz_s = -5100.2, -5117.4  # north & south eave lines
    mrz = -5108.6
    over = 0.45
    # north slope:
    p_n0 = (mx0 - over, eave_y - 0.18, mz_n - over * 0.4)
    p_n1 = (mx1 + over, eave_y - 0.18, mz_n - over * 0.4)
    r_w = (mx0 - over, ridge_y, mrz)
    r_e = (mx1 + over, ridge_y, mrz)
    _quad_world_pts(scene, p_n0, p_n1, r_e, r_w, "roof_slate_de")
    # south slope:
    p_s0 = (mx0 - over, eave_y - 0.18, mz_s + over * 0.4)
    p_s1 = (mx1 + over, eave_y - 0.18, mz_s + over * 0.4)
    _quad_world_pts(scene, p_s1, p_s0, r_w, r_e, "roof_slate_de")
    # Cycle 4: crisp slate ridge cap along entire main nave ridge
    add_oriented_box(scene, 0.5 * (mx0 + mx1), ridge_y + 0.10, mrz,
                     0.0, (mx1 - mx0) + 2 * over + 0.12, 0.34, 0.22, "roof_slate_de")
    # gable end triangles (west & east) in stone
    for gx_, sgn in ((mx0, 1.0), (mx1, -1.0)):
        # cover full wall span z mz_n..mz_s up to ridge; split into north/south halves
        tri_n = [scene.to_local(gx_, eave_y, mz_n), scene.to_local(gx_, eave_y, mrz), scene.to_local(gx_, ridge_y, mrz)]
        tri_s = [scene.to_local(gx_, eave_y, mrz), scene.to_local(gx_, eave_y, mz_s), scene.to_local(gx_, ridge_y, mrz)]
        scene.mesh.add_tri_world(*tri_n, "stone_wall_de")
        scene.mesh.add_tri_world(*tri_s, "stone_wall_de")
    # Cycle 4: gold cross finial on main nave east gable skyline
    add_world_box(scene, mx1 - 0.02, ridge_y + 0.10, mrz - 0.07,
                  mx1 + 0.14, ridge_y + 1.55, mrz + 0.07, "GoldCrossDE")
    add_world_box(scene, mx1 - 0.14, ridge_y + 1.02, mrz - 0.18,
                  mx1 + 0.14, ridge_y + 1.18, mrz + 0.18, "GoldCrossDE")
    # Cycle 4: SE L-notch courtyard bay roof joinery -- clean lower lean-to slate wing meeting main south slope
    # Main footprint notch: (3440.13,-5117.0)->(3440.06,-5119.39)->(3431.67,-5119.15)->(3431.67,-5116.89)
    notch_y = eave_y - 0.22
    notch_ridge_y = eave_y + 1.25
    n_rx0, n_rx1 = 3432.0, 3440.15
    n_rz = -5118.30
    # north slope of L-notch bay (lower pitch rising southward to its own ridge)
    _quad_world_pts(scene, (n_rx0, notch_y, -5116.95), (n_rx1, notch_y, -5117.05),
                    (n_rx1, notch_ridge_y, n_rz), (n_rx0, notch_ridge_y, n_rz), "roof_slate_de")
    # south slope of L-notch bay descending to courtyard south wall
    _quad_world_pts(scene, (n_rx0, notch_y, -5119.35), (n_rx1, notch_y, -5119.42),
                    (n_rx1, notch_ridge_y, n_rz), (n_rx0, notch_ridge_y, n_rz), "roof_slate_de")
    # Crisp metal lead valley flashing along junction where L-notch north slope tucks under main south slope
    add_oriented_box(scene, 0.5 * (n_rx0 + n_rx1) + 0.15, notch_ridge_y + 0.04, n_rz,
                     0.0, (n_rx1 - n_rx0) + 0.25, 0.18, 0.14, "plinth_dark_de")
    # Valley gutter strip along east valley line (x~3440.1, z -5117.0..-5119.4)
    add_oriented_box(scene, 3440.08, 0.5 * (notch_y + notch_ridge_y) + 0.08, -5118.18,
                     math.atan2(-2.35, 0.1), 2.45, 0.22, 0.12, "plinth_dark_de")
    # east & west slate rake fascia boards of notch bay
    add_world_box(scene, n_rx1 - 0.06, notch_y - 0.09, -5119.42,
                  n_rx1 + 0.04, notch_y + 0.04, -5117.0, "plinth_dark_de")
    add_world_box(scene, n_rx0 - 0.04, notch_y - 0.09, -5119.36,
                  n_rx0 + 0.06, notch_y + 0.04, -5116.94, "plinth_dark_de")
    # east end gable triangle of notch wing (stone cheek up to L-notch ridge)
    scene.mesh.add_tri_world(scene.to_local(3440.15, eave_y, -5117.0), scene.to_local(3440.15, eave_y, -5119.42),
                             scene.to_local(3440.15, notch_ridge_y, -5118.30), "stone_wall_de")
    # west end gable triangle of notch wing
    scene.mesh.add_tri_world(scene.to_local(3431.70, eave_y, -5116.9), scene.to_local(3431.70, eave_y, -5119.15),
                             scene.to_local(3432.0, notch_ridge_y, -5118.30), "stone_wall_de")
    # small gold cross at east gable apex of L-notch bay
    add_world_box(scene, 3440.02, notch_ridge_y, -5118.42,
                  3440.16, notch_ridge_y + 1.10, -5118.14, "GoldCrossDE")
    add_world_box(scene, 3439.94, notch_ridge_y + 0.66, -5118.54,
                  3440.22, notch_ridge_y + 0.80, -5118.02, "GoldCrossDE")
    # small roof overhang fascia along north/south eaves
    add_world_box(scene, mx0 - over, eave_y - 0.32, mz_n - over * 0.4 - 0.10,
                  mx1 + over, eave_y - 0.10, mz_n - over * 0.4 + 0.08, "plinth_dark_de")
    add_world_box(scene, mx0 - over, eave_y - 0.32, mz_s + over * 0.4 - 0.08,
                  mx1 + over, eave_y - 0.10, mz_s + over * 0.4 + 0.10, "plinth_dark_de")

    # 2) North wing / chancel gable roof: ridge N-S at x=3423.4, z from -5100 to -5087.8
    wx_c = 3423.4
    wz_n, wz_s = -5088.0, -5100.2
    w_ridge_y = eave_y + 2.55
    for sx_, sgn_ in ((3421.55, 1.0), (3425.25, -1.0)):
        p_a = (sx_, eave_y - 0.15, wz_n - 0.35)
        p_b = (sx_, eave_y - 0.15, wz_s)
        p_r1 = (wx_c, w_ridge_y, wz_n - 0.35)
        p_r2 = (wx_c, w_ridge_y, wz_s)
        if sx_ < wx_c:
            _quad_world_pts(scene, p_a, p_b, p_r2, p_r1, "roof_slate_de")
        else:
            _quad_world_pts(scene, p_b, p_a, p_r1, p_r2, "roof_slate_de")
    # north gable triangle of wing
    tri_wing = [scene.to_local(3421.55, eave_y, -5088.0), scene.to_local(3425.25, eave_y, -5088.0),
                scene.to_local(3423.4, w_ridge_y, -5088.0)]
    scene.mesh.add_tri_world(*tri_wing, "stone_wall_de")
    # small slate ridge caps / full-length chancel ridge cap + gold cross finial
    add_world_box(scene, wx_c - 0.15, w_ridge_y - 0.08, wz_s, wx_c + 0.15, w_ridge_y + 0.16, wz_n - 0.38, "roof_slate_de")
    add_world_box(scene, wx_c - 0.12, w_ridge_y + 0.16, wz_n - 0.25, wx_c + 0.12, w_ridge_y + 1.25, wz_n - 0.02, "GoldCrossDE")
    add_world_box(scene, wx_c - 0.42, w_ridge_y + 0.74, wz_n - 0.14, wx_c + 0.42, w_ridge_y + 0.92, wz_n - 0.06, "GoldCrossDE")
    # Cycle 5: west & east bargeboard verge caps along chancel gable roof slopes (exact slope vectors)
    _bd_dx = wx_c - 3421.55
    _bd_dz = wz_s - (wz_n - 0.35)
    _bd_len = math.hypot(_bd_dx, _bd_dz)
    _bd_yaw_w = math.atan2(_bd_dz, _bd_dx)
    _bd_yaw_e = math.atan2(_bd_dz, -_bd_dx)
    _bd_zc = 0.5 * ((wz_n - 0.35) + wz_s)
    _bd_yc = 0.5 * ((eave_y - 0.15) + w_ridge_y)
    add_oriented_box(scene, wx_c - 0.5 * abs(_bd_dx), _bd_yc, _bd_zc, _bd_yaw_w, _bd_len, 0.14, 0.14, "plinth_dark_de")
    add_oriented_box(scene, wx_c + 0.5 * abs(_bd_dx), _bd_yc, _bd_zc, _bd_yaw_e, _bd_len, 0.14, 0.14, "plinth_dark_de")

    # Eave fascia band around footprint
    n = len(poly)
    for i in range(n):
        fr = bh.faces[str(i)]
        quad_face(scene, fr, 0.0, fr["L"], eave_y - 0.16, eave_y, 0.06, "plinth_dark_de")

    # Nave windows on the exterior long walls (north edge ~21m, south edge ~13m, west wing ~20m)
    for i in range(n):
        fr = bh.faces[str(i)]
        L = fr["L"]
        ax, az = fr["p0"]
        bx, bz = ax + fr["ux"] * L, az + fr["uz"] * L
        midx, midz = 0.5 * (ax + bx), 0.5 * (az + bz)
        # exterior long walls only (skip internal courtyard edges near x 3440 / z -5117 courtyard notch)
        exterior = (L >= 12.0 and (midx < 3427.0 or abs(midz + 5100.3) < 1.2 or abs(midz + 5116.8) < 1.2))
        if not exterior:
            continue
        nb = max(2, min(5, int(round(L / 4.4))))
        u_off = L * 0.11
        bay_w = (L - 2 * u_off) / nb
        is_south_gable = (abs(midz + 5116.8) < 1.2 and L >= 11.5 and midz < -5115.0)
        for b in range(nb):
            # Cycle 7: leave the south gable centre bay clear for the raised rose window + stone portal
            if is_south_gable and nb == 3 and b == 1:
                continue
            uc = u_off + bay_w * (b + 0.5)
            emit_fast_window(scene, fr, uc, bh.plinth_top_y + 1.65, 1.12, 4.35, "DarkMetalFrameDE",
                             style="casement", with_sill=True)
    # South gable rose window with deep Gothic stone tracery surround (Cycle 5 fix: match south wall by uz+midz, not p0[1])
    for i in range(n):
        fr = bh.faces[str(i)]
        L = fr["L"]
        ax, az = fr["p0"]
        bx, bz = ax + fr["ux"] * L, az + fr["uz"] * L
        midz = 0.5 * (az + bz)
        if abs(fr["uz"]) < 0.30 and L >= 11.5 and midz < -5115.0 and midz > -5118.5:
            uc0 = L * 0.5
            # Cycle 7: raise rose high in the south gable so it frames above a recessed main portal arch
            rb0 = bh.plinth_top_y + 4.56
            # concentric recessed stone frame rings + outer hood mould + gothic stone mullions
            quad_face(scene, fr, uc0 - 1.48, uc0 + 1.48, rb0 - 0.42, rb0 + 3.88, 0.10, "stone_wall_de")
            quad_face(scene, fr, uc0 - 1.28, uc0 + 1.28, rb0 - 0.24, rb0 + 3.70, 0.15, "DarkMetalFrameDE")
            quad_face(scene, fr, uc0 - 1.12, uc0 + 1.12, rb0 - 0.10, rb0 + 3.56, 0.19, "stone_wall_de")
            quad_face(scene, fr, uc0 - 0.94, uc0 + 0.94, rb0 + 0.06, rb0 + 3.40, 0.23, "DarkMetalFrameDE")
            quad_face(scene, fr, uc0 - 0.80, uc0 + 0.80, rb0 + 0.20, rb0 + 3.26, 0.26, "THA7WindowAtlasDE",
                      uv=(0.05, 0.05, 0.45, 0.95))
            # Gothic cross-mullion tracery bars + side lancet bars inside the rose
            quad_face(scene, fr, uc0 - 0.055, uc0 + 0.055, rb0 + 0.24, rb0 + 3.22, 0.30, "stone_wall_de")
            quad_face(scene, fr, uc0 - 0.78, uc0 + 0.78, rb0 + 1.65, rb0 + 1.81, 0.30, "stone_wall_de")
            quad_face(scene, fr, uc0 - 0.44, uc0 + 0.44, rb0 + 2.48, rb0 + 2.64, 0.30, "stone_wall_de")
            quad_face(scene, fr, uc0 - 0.44, uc0 + 0.44, rb0 + 0.82, rb0 + 0.98, 0.30, "stone_wall_de")
            quad_face(scene, fr, uc0 - 0.44, uc0 - 0.28, rb0 + 0.98, rb0 + 1.65, 0.30, "stone_wall_de")
            quad_face(scene, fr, uc0 + 0.28, uc0 + 0.44, rb0 + 0.98, rb0 + 1.65, 0.30, "stone_wall_de")
            # projecting stone sill below rose
            quad_face(scene, fr, uc0 - 1.62, uc0 + 1.62, rb0 - 0.54, rb0 - 0.38, 0.22, "stone_wall_de")

            # ------------------------------------------------------------------
            # Cycle 7: recessed Gothic stone main portal arch + timber double doors
            # + iron strap hinges/rings + 3 grounded granite entry steps below the rose
            # ------------------------------------------------------------------
            p0x, p0z = fr["p0"]
            ux_f, uz_f, nx_f, nz_f = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            yaw_wall = math.atan2(uz_f, ux_f)

            def PW(u_off, y, d):
                u = uc0 + u_off
                return (p0x + ux_f * u + nx_f * d, float(y), p0z + uz_f * u + nz_f * d)

            def wall_box(u_off, y0, y1, d0, d1, du, dd, mat):
                cx_, cy_, cz_ = PW(u_off, 0.5 * (y0 + y1), 0.5 * (d0 + d1))
                add_oriented_box(scene, cx_, cy_, cz_, yaw_wall, du, dd, max(0.05, y1 - y0), mat)

            def wall_quad(pts_uy, d, mat):
                wp = [PW(u, y, d) for u, y in pts_uy]
                _quad_world_pts(scene, wp[0], wp[1], wp[2], wp[3], mat)

            def arch_bar(ua, ya, ub, yb, d_mid, depth, thick, mat):
                """Sloped stone archivolt / hood-mould bar in wall plane, extruded outward."""
                du_, dy_ = ub - ua, yb - ya
                ln_ = math.hypot(du_, dy_) or 1.0
                # in-plane normal (du,dy) -> (-dy, du)
                nu_, ny_ = -dy_ / ln_ * (thick * 0.5), du_ / ln_ * (thick * 0.5)
                def corner(u, y, d):
                    return PW(u, y, d)
                d0_, d1_ = d_mid - depth * 0.5, d_mid + depth * 0.5
                a0 = (ua - nu_, ya - ny_); a1 = (ua + nu_, ya + ny_)
                b0 = (ub - nu_, yb - ny_); b1 = (ub + nu_, yb + ny_)
                # outward front face, inner reveal face, outer rim face (doubleSided stone/metal mats)
                _quad_world_pts(scene,
                                corner(a0[0], a0[1], d1_), corner(b0[0], b0[1], d1_),
                                corner(b1[0], b1[1], d1_), corner(a1[0], a1[1], d1_), mat)
                _quad_world_pts(scene,
                                corner(a0[0], a0[1], d1_), corner(b0[0], b0[1], d1_),
                                corner(b0[0], b0[1], d0_), corner(a0[0], a0[1], d0_), mat)
                _quad_world_pts(scene,
                                corner(a1[0], a1[1], d1_), corner(b1[0], b1[1], d1_),
                                corner(b1[0], b1[1], d0_), corner(a1[0], a1[1], d0_), mat)

            y_thr = 199.50   # top of landing / door threshold
            # 1) Recessed dark doorway back-fill + pointed tympanum shadow
            wall_quad([(-0.60, y_thr - 0.02), (0.60, y_thr - 0.02), (0.60, 201.06), (-0.60, 201.06)], 0.035, "plinth_dark_de")
            scene.mesh.add_tri_world(*[scene.to_local(*PW(-0.60, 201.06, 0.035)),
                                       scene.to_local(*PW(0.60, 201.06, 0.035)),
                                       scene.to_local(*PW(0.0, 201.74, 0.035))], "plinth_dark_de")
            # 2) Timber double doors (warm oak leaves) + iron strap hinges & pull rings
            for sgn_leaf in (-1.0, 1.0):
                u_in, u_out = sgn_leaf * 0.025, sgn_leaf * 0.545
                ua_, ub_ = min(u_in, u_out), max(u_in, u_out)
                wall_quad([(ua_, y_thr), (ub_, y_thr), (ub_, 201.02), (ua_, 201.02)], 0.075, "FurnDE_Timber")
                # vertical plank reveals (dark joints) on each leaf
                for frac_ in (0.34, 0.67):
                    uj_ = ua_ + (ub_ - ua_) * frac_
                    wall_quad([(uj_ - 0.018, y_thr + 0.02), (uj_ + 0.018, y_thr + 0.02),
                               (uj_ + 0.018, 201.00), (uj_ - 0.018, 201.00)], 0.085, "plinth_dark_de")
                # three wrought-iron strap hinges per leaf
                for hy_ in (199.82, 200.26, 200.70):
                    wall_quad([(ua_ + 0.03, hy_ - 0.035), (ub_ - 0.06, hy_ - 0.035),
                               (ub_ - 0.06, hy_ + 0.035), (ua_ + 0.03, hy_ + 0.035)], 0.095, "DarkMetalFrameDE")
                # iron ring pull near centre stile
                ur_ = sgn_leaf * 0.115
                wall_quad([(ur_ - 0.055, 200.15), (ur_ + 0.055, 200.15), (ur_ + 0.055, 200.29), (ur_ - 0.055, 200.29)], 0.10, "DarkMetalFrameDE")
                wall_quad([(ur_ - 0.032, 200.19), (ur_ + 0.032, 200.19), (ur_ + 0.032, 200.255), (ur_ - 0.032, 200.255)], 0.105, "GoldCrossDE")
            # centre meeting stile
            wall_box(0.0, y_thr - 0.02, 201.14, 0.03, 0.14, 0.07, 0.11, "plinth_dark_de")
            # dark crescent glass/stone transom spandrel detail inside pointed head
            scene.mesh.add_tri_world(*[scene.to_local(*PW(-0.42, 201.12, 0.07)),
                                       scene.to_local(*PW(0.42, 201.12, 0.07)),
                                       scene.to_local(*PW(0.0, 201.62, 0.07))], "DarkMetalFrameDE")
            # 3) Stone portal surround: plinth bases + jamb pilasters + archivolt bands + hood mould + keystone
            for sgn_j in (-1.0, 1.0):
                # stepped plinth base + moulded capital block
                wall_box(sgn_j * 0.74, 198.85, 199.74, -0.05, 0.42, 0.34, 0.47, "stone_wall_de")
                wall_box(sgn_j * 0.74, 199.74, 201.10, -0.02, 0.30, 0.24, 0.32, "stone_wall_de")
                wall_box(sgn_j * 0.74, 201.02, 201.18, -0.02, 0.38, 0.33, 0.42, "SandstoneBuffDE")
                # outer pointed stone archivolt band + inner dark reveal line + projecting hood mould
                arch_bar(sgn_j * 0.60, 201.12, 0.0, 201.78, 0.17, 0.34, 0.28, "stone_wall_de")
                arch_bar(sgn_j * 0.86, 201.08, 0.0, 201.98, 0.23, 0.42, 0.26, "SandstoneBuffDE")
                arch_bar(sgn_j * 0.53, 201.06, 0.0, 201.72, 0.26, 0.20, 0.08, "plinth_dark_de")
                arch_bar(sgn_j * 0.98, 201.12, 0.0, 202.12, 0.30, 0.34, 0.11, "plinth_dark_de")
            # keystone with carved gold cross emblem
            wall_box(0.0, 201.90, 202.26, 0.02, 0.40, 0.26, 0.38, "SandstoneBuffDE")
            wall_quad([(-0.035, 201.96), (0.035, 201.96), (0.035, 202.20), (-0.035, 202.20)], 0.415, "GoldCrossDE")
            wall_quad([(-0.085, 202.06), (0.085, 202.06), (0.085, 202.125), (-0.085, 202.125)], 0.415, "GoldCrossDE")
            # 4) Grounded granite entrance steps + flared stone cheek blocks (verified GM_ASPHALT-free)
            wall_box(0.0, 198.55, 199.50, 0.02, 1.22, 3.05, 1.20, "granite_de")       # top landing
            wall_box(0.0, 198.55, 199.36, 1.22, 1.92, 3.30, 0.72, "granite_de")       # 2nd step
            wall_box(0.0, 198.55, 199.22, 1.92, 2.64, 3.56, 0.74, "granite_de")       # 1st step
            for sgn_s in (-1.0, 1.0):
                wall_box(sgn_s * 1.69, 198.55, 200.02, 0.02, 1.50, 0.36, 1.48, "stone_wall_de")
                wall_box(sgn_s * 1.69, 200.02, 200.14, 0.00, 1.54, 0.44, 1.56, "SandstoneBuffDE")
            # 5) Cycle 8: flanking Gothic lancet sidelights with pointed stone hood moulds, mullions & sills
            for sgn_l in (-1.0, 1.0):
                ul = sgn_l * 2.25
                # outer stone surround + dark reveal + glazing pane + pointing triangle
                wall_quad([(ul - 0.46, 199.98), (ul + 0.46, 199.98), (ul + 0.46, 203.84), (ul - 0.46, 203.84)], 0.07, "stone_wall_de")
                wall_quad([(ul - 0.35, 200.12), (ul + 0.35, 200.12), (ul + 0.35, 203.68), (ul - 0.35, 203.68)], 0.12, "DarkMetalFrameDE")
                wall_quad([(ul - 0.27, 200.26), (ul + 0.27, 200.26), (ul + 0.27, 203.52), (ul - 0.27, 203.52)], 0.15, "THA7WindowAtlasDE")
                scene.mesh.add_tri_world(*[scene.to_local(*PW(ul - 0.27, 203.52, 0.15)),
                                           scene.to_local(*PW(ul + 0.27, 203.52, 0.15)),
                                           scene.to_local(*PW(ul, 203.90, 0.15))], "THA7WindowAtlasDE")
                # stone mullion + quatrefoil transom bar inside lancet
                wall_box(ul, 200.26, 203.52, 0.12, 0.19, 0.085, 0.08, "stone_wall_de")
                wall_box(ul, 202.05, 202.18, 0.12, 0.20, 0.56, 0.08, "stone_wall_de")
                # pointed hood mould chevrons (outer buff + inner dark reveal)
                arch_bar(ul - 0.44, 203.60, ul, 204.12, 0.22, 0.30, 0.20, "SandstoneBuffDE")
                arch_bar(ul + 0.44, 203.60, ul, 204.12, 0.22, 0.30, 0.20, "SandstoneBuffDE")
                arch_bar(ul - 0.36, 203.55, ul, 204.00, 0.27, 0.16, 0.07, "plinth_dark_de")
                arch_bar(ul + 0.36, 203.55, ul, 204.00, 0.27, 0.16, 0.07, "plinth_dark_de")
                # projecting stone sill
                wall_box(ul, 199.86, 200.02, 0.0, 0.28, 1.02, 0.28, "stone_wall_de")
    # Chancel / north wing windows with pointed Gothic hood arches & east nave tall window
    for i in range(n):
        fr = bh.faces[str(i)]
        L = fr["L"]
        ax, az = fr["p0"]
        bx, bz = ax + fr["ux"] * L, az + fr["uz"] * L
        midz = 0.5 * (az + bz)
        midx = 0.5 * (ax + bx)
        # North chancel gable (e10: midz~-5089.1, L~3.55) and courtyard-facing east chancel wall (e12: midx~3424.9, L~6.97)
        is_chan_n = (3.0 <= L <= 5.5 and -5093.5 < midz < -5087.5 and abs(fr["uz"]) < 0.35)
        is_chan_e = (5.5 <= L <= 8.0 and 3422.0 < midx < 3427.0 and -5100.0 < midz < -5092.0 and abs(fr["ux"]) < 0.35)
        if is_chan_n or is_chan_e:
            uc_w = L * 0.5
            quad_face(scene, fr, uc_w - 0.78, uc_w + 0.78, bh.plinth_top_y + 1.20, bh.plinth_top_y + 4.85, 0.06, "stone_wall_de")
            emit_fast_window(scene, fr, uc_w, bh.plinth_top_y + 1.42, 0.98, 3.05, "DarkMetalFrameDE",
                             style="casement", with_sill=True)
            # pointed hood-mould stone lintel chevron (two angled slabs)
            add_oriented_box(scene, ax + fr["ux"] * uc_w + fr["nx"] * 0.16, bh.plinth_top_y + 4.78,
                             az + fr["uz"] * uc_w + fr["nz"] * 0.16,
                             math.atan2(fr["uz"], fr["ux"]) + 0.48, 0.98, 0.16, 0.18, "stone_wall_de")
            add_oriented_box(scene, ax + fr["ux"] * uc_w + fr["nx"] * 0.16, bh.plinth_top_y + 4.78,
                             az + fr["uz"] * uc_w + fr["nz"] * 0.16,
                             math.atan2(fr["uz"], fr["ux"]) - 0.48, 0.98, 0.16, 0.18, "stone_wall_de")
    # East nave gable wall tall pointed Gothic window & rose accent (e2: midx~3446.9, L~7.70)
    for i in range(n):
        fr = bh.faces[str(i)]
        L = fr["L"]
        ax, az = fr["p0"]
        bx, bz = ax + fr["ux"] * L, az + fr["uz"] * L
        midx = 0.5 * (ax + bx)
        midz = 0.5 * (az + bz)
        if abs(fr["ux"]) < 0.35 and 6.5 <= L <= 9.0 and midx > 3445.0 and -5116.5 < midz < -5110.0:
            uc_e = L * 0.5
            quad_face(scene, fr, uc_e - 0.95, uc_e + 0.95, bh.plinth_top_y + 1.25, bh.plinth_top_y + 4.95, 0.07, "stone_wall_de")
            emit_fast_window(scene, fr, uc_e, bh.plinth_top_y + 1.48, 1.15, 3.15, "DarkMetalFrameDE",
                             style="casement", with_sill=True)
            add_oriented_box(scene, ax + fr["ux"] * uc_e + fr["nx"] * 0.16, bh.plinth_top_y + 4.88,
                             az + fr["uz"] * uc_e + fr["nz"] * 0.16,
                             math.atan2(fr["uz"], fr["ux"]) + 0.48, 1.12, 0.16, 0.18, "stone_wall_de")
            add_oriented_box(scene, ax + fr["ux"] * uc_e + fr["nx"] * 0.16, bh.plinth_top_y + 4.88,
                             az + fr["uz"] * uc_e + fr["nz"] * 0.16,
                             math.atan2(fr["uz"], fr["ux"]) - 0.48, 1.12, 0.16, 0.18, "stone_wall_de")

    # Stone buttresses along east & west walls (grounded)
    gy = bh.ground_y_min
    for bz in (-5112.5, -5106.5, -5100.5):
        for sx, bx in ((1.0, 3447.9), (-1.0, 3416.0)):
            if _is_clear_of_asphalt(scene, bx + sx * 0.4, bz, pad=0.35):
                add_world_box(scene, bx - 0.28, gy - 0.5, bz - 0.32,
                              bx + 0.28, bh.plinth_top_y + 4.2, bz + 0.32, "stone_wall_de")
                # sloped buttress cap (small triangle prism approximated by thin slab)
                add_world_box(scene, bx - 0.35, bh.plinth_top_y + 4.2, bz - 0.36,
                              bx + 0.35, bh.plinth_top_y + 4.65, bz + 0.36, "roof_slate_de")

    # SW Campanile (bell tower) + lower annex wing on authentic OSM annex footprint
    tx, tz = CHURCH_TOWER_XZ
    half = 2.15
    t_gy = footprint_min_ground_y(scene.fsb, tx, tz, footprint_r=2.4)
    t_shaft_top = t_gy + 15.6
    tower_poly = [(tx - half, tz - half), (tx + half, tz - half),
                  (tx + half, tz + half), (tx - half, tz + half)]
    tw = scene.add_building(
        tower_poly, floors=5, floor_h=(t_shaft_top - t_gy - 0.55) / 5.0, roof="flat",
        roof_mat="roof_slate_de", wall_mat="stone_wall_de", plinth_h=0.60,
        mask=False, collider=True, name="dreifaltigkeitskirche_campanile",
    )
    tw.flush_faces()
    # Belfry louvre openings + deep clock face surround on all 4 faces
    for i in range(4):
        fr = tw.faces[str(i)]
        L = fr["L"]
        uc = L * 0.5
        emit_fast_window(scene, fr, uc, tw.eave_y - 3.05, 1.25, 2.05, "DarkMetalFrameDE", style="casement", with_sill=False)
        quad_face(scene, fr, uc - 0.70, uc + 0.70, tw.eave_y - 2.80, tw.eave_y - 1.72, 0.07, "plinth_dark_de")
        quad_face(scene, fr, uc - 0.62, uc + 0.62, tw.eave_y - 2.72, tw.eave_y - 1.80, 0.11, "stone_wall_de")
        quad_face(scene, fr, uc - 0.60, uc + 0.60, tw.eave_y - 2.65, tw.eave_y - 2.57, 0.14, "plinth_dark_de")
        quad_face(scene, fr, uc - 0.60, uc + 0.60, tw.eave_y - 1.95, tw.eave_y - 1.87, 0.14, "plinth_dark_de")
        # clock face: deep recessed stone surround + brass-gold hands
        ccy = tw.eave_y - 5.35
        quad_face(scene, fr, uc - 0.72, uc + 0.72, ccy - 0.72, ccy + 0.72, 0.07, "stone_wall_de")
        quad_face(scene, fr, uc - 0.56, uc + 0.56, ccy - 0.56, ccy + 0.56, 0.12, "WhiteFrameDE")
        quad_face(scene, fr, uc - 0.06, uc + 0.06, ccy - 0.03, ccy + 0.42, 0.16, "GoldCrossDE")
        quad_face(scene, fr, uc + 0.02, uc + 0.36, ccy - 0.04, ccy + 0.04, 0.17, "GoldCrossDE")
        # louvre slats across belfry opening
        for k in range(4):
            quad_face(scene, fr, uc - 0.54, uc + 0.54, tw.eave_y - 2.86 + k * 0.44, tw.eave_y - 2.76 + k * 0.44,
                      0.15, "plinth_dark_de")
    # Slate pyramidal spire + gold cross + corner pinnacles
    top_y = tw.eave_y + 0.45
    spire_h = 6.4
    hw = 2.35
    b0 = scene.to_local(tx - hw, top_y, tz + hw)
    b1 = scene.to_local(tx + hw, top_y, tz + hw)
    b2 = scene.to_local(tx + hw, top_y, tz - hw)
    b3 = scene.to_local(tx - hw, top_y, tz - hw)
    apex = scene.to_local(tx, top_y + spire_h, tz)
    for q in ((b0, b1, apex), (b1, b2, apex), (b2, b3, apex), (b3, b0, apex)):
        scene.mesh.add_tri_world(*q, "roof_slate_de")
    for px, pz in ((tx - hw + 0.16, tz - hw + 0.16), (tx + hw - 0.16, tz - hw + 0.16),
                   (tx + hw - 0.16, tz + hw - 0.16), (tx - hw + 0.16, tz + hw - 0.16)):
        add_world_box(scene, px - 0.15, top_y - 0.1, pz - 0.15, px + 0.15, top_y + 0.95, pz + 0.15, "stone_wall_de")
    add_world_box(scene, tx - 0.11, top_y + spire_h - 0.1, tz - 0.11,
                  tx + 0.11, top_y + spire_h + 2.1, tz + 0.11, "GoldCrossDE")
    add_world_box(scene, tx - 0.60, top_y + spire_h + 1.15, tz - 0.10,
                  tx + 0.60, top_y + spire_h + 1.40, tz + 0.10, "GoldCrossDE")

    # Lower sacristy / porch wing at southern half of annex footprint
    px, pz = CHURCH_PORCH_XZ
    porch_pts = [(px - 2.05, pz - 1.85), (px + 2.05, pz - 1.85), (px + 2.05, pz + 1.85), (px - 2.05, pz + 1.85)]
    if not _dense_hits_poly(scene, porch_pts, pad=0.70):
        ph_b = scene.add_building(
            porch_pts, floors=1, floor_h=3.6, roof="flat", roof_mat="roof_slate_de",
            wall_mat="stone_wall_de", plinth_h=0.45, mask=False, collider=True, name="kirche_porch",
        )
        ph_b.flush_faces()
        for i in range(4):
            fr = ph_b.faces[str(i)]
            if abs(fr["nz"]) > 0.7:
                if 0.5 * (fr["p0"][1] + fr["p0"][1] + fr["uz"] * fr["L"]) > pz:
                    quad_face(scene, fr, fr["L"] * 0.5 - 0.72, fr["L"] * 0.5 + 0.72,
                              ph_b.plinth_top_y + 0.05, ph_b.plinth_top_y + 2.45, 0.07, "plinth_dark_de")
                    quad_face(scene, fr, fr["L"] * 0.5 - 0.52, fr["L"] * 0.5 + 0.52,
                              ph_b.plinth_top_y + 0.15, ph_b.plinth_top_y + 2.35, 0.10, "FurnDE_Timber")
                    quad_face(scene, fr, fr["L"] * 0.5 - 1.02, fr["L"] * 0.5 + 1.02,
                              ph_b.plinth_top_y + 2.45, ph_b.plinth_top_y + 2.78, 0.12, "stone_wall_de")

    # Churchyard stone plinth wall + iron fence rails (only on clear segments)
    gy_yard = min(bh.ground_y_min, t_gy)
    fence_lines = [
        ((3414.8, -5121.0), (3414.8, -5100.0)),
        ((3414.8, -5100.0), (3414.8, -5089.0)),
        # Cycle 7: south fence splits around a 3.8 m churchyard gate aligned to the main portal axis
        ((3416.5, -5121.6), (3423.05, -5121.6)),
        ((3426.90, -5121.6), (3432.0, -5121.6)),
        ((3432.0, -5121.6), (3445.0, -5121.2)),
        ((3448.2, -5118.0), (3448.2, -5104.0)),
        ((3448.2, -5104.0), (3448.2, -5092.0)),
        ((3426.2, -5076.4), (3438.0, -5076.4)),
        ((3438.0, -5076.4), (3447.6, -5076.8)),
    ]
    for (ax, az), (bx, bz) in fence_lines:
        seg_len = math.hypot(bx - ax, bz - az)
        steps = max(2, int(seg_len / 2.2))
        for k in range(steps):
            t0 = k / float(steps)
            t1 = (k + 1) / float(steps)
            x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
            x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if not (_is_clear_of_asphalt(scene, x0, z0, pad=0.95)
                    and _is_clear_of_asphalt(scene, x1, z1, pad=0.95)
                    and _is_clear_of_asphalt(scene, mx, mz, pad=0.95)):
                continue
            f_bld_ok = True
            for fx_, fz_, fr_ in placed_footprints:
                if fr_ >= 15.0:
                    continue
                if math.hypot(mx - fx_, mz - fz_) < fr_ + 0.9:
                    f_bld_ok = False
                    break
            if not f_bld_ok:
                continue
            fy = footprint_min_ground_y(scene.fsb, mx, mz, footprint_r=0.6)
            yaw_f = math.atan2(z1 - z0, x1 - x0)
            sub_len = math.hypot(x1 - x0, z1 - z0)
            # low stone plinth + top iron rail bar + mid rail + gothic picket rods
            add_oriented_box(scene, mx, fy + 0.32, mz, yaw_f, sub_len * 1.02, 0.34, 0.85, "stone_wall_de")
            add_oriented_box(scene, mx, fy + 1.42, mz, yaw_f, sub_len * 1.02, 0.06, 0.07, "DarkMetalFrameDE")
            add_oriented_box(scene, mx, fy + 1.05, mz, yaw_f, sub_len * 1.02, 0.05, 0.05, "DarkMetalFrameDE")
            # Cycle 7: single-quad doubleSided iron picket bars (6 tris/bar incl. spear tip vs 12) to free blk6 car budget
            n_pk = max(2, int(sub_len / 0.72))
            for kp in range(n_pk):
                tp = (kp + 0.5) / float(n_pk)
                qx = x0 + (x1 - x0) * tp
                qz = z0 + (z1 - z0) * tp
                txp, tzp = (x1 - x0) / max(1e-4, sub_len), (z1 - z0) / max(1e-4, sub_len)
                hw_p = 0.032
                p_bot = (qx - txp * hw_p, fy + 0.66, qz - tzp * hw_p)
                p_bot2 = (qx + txp * hw_p, fy + 0.66, qz + tzp * hw_p)
                p_top2 = (qx + txp * hw_p, fy + 1.80, qz + tzp * hw_p)
                p_top = (qx - txp * hw_p, fy + 1.80, qz - tzp * hw_p)
                _quad_world_pts(scene, p_bot, p_bot2, p_top2, p_top, "DarkMetalFrameDE")
                if kp % 2 == 0:
                    # diamond spear tip above picket
                    tA = scene.to_local(qx - txp * 0.07, fy + 1.80, qz - tzp * 0.07)
                    tB = scene.to_local(qx + txp * 0.07, fy + 1.80, qz + tzp * 0.07)
                    tC = scene.to_local(qx, fy + 1.98, qz)
                    scene.mesh.add_tri_world(tA, tB, tC, "DarkMetalFrameDE")
                    scene.mesh.add_tri_world(tB, tA, tC, "DarkMetalFrameDE")
    # Cycle 7: south churchyard gateway piers flanking the portal axis (validated clear of non-church buildings)
    for gx_, gz_ in ((3423.05, -5121.6), (3426.90, -5121.6)):
        g_ok = True
        for fx_, fz_, fr_ in placed_footprints:
            if fr_ >= 15.0:
                continue
            if math.hypot(gx_ - fx_, gz_ - fz_) < fr_ + 0.8:
                g_ok = False
                break
        if g_ok and _is_clear_of_asphalt(scene, gx_, gz_, pad=0.45):
            gg = footprint_min_ground_y(scene.fsb, gx_, gz_, footprint_r=0.4)
            add_world_box(scene, gx_ - 0.30, gg - 0.35, gz_ - 0.30, gx_ + 0.30, gg + 2.18, gz_ + 0.30, "stone_wall_de")
            add_world_box(scene, gx_ - 0.36, gg + 2.18, gz_ - 0.36, gx_ + 0.36, gg + 2.36, gz_ + 0.36, "SandstoneBuffDE")
            add_world_box(scene, gx_ - 0.19, gg + 2.36, gz_ - 0.19, gx_ + 0.19, gg + 2.58, gz_ + 0.19, "stone_wall_de")
            # spear finial ball
            add_world_box(scene, gx_ - 0.08, gg + 2.58, gz_ - 0.08, gx_ + 0.08, gg + 2.86, gz_ + 0.08, "DarkMetalFrameDE")
    # Entrance portal arch (two stone piers + iron arch beam) at forecourt approach
    for (px_, pz_) in ((3419.2, -5075.8), (3424.2, -5075.8)):
        if not _is_clear_of_asphalt(scene, px_, pz_, pad=0.6) and not _is_clear_of_buildings(px_, pz_, placed_footprints, margin=1.0):
            py_g = footprint_min_ground_y(scene.fsb, px_, pz_, footprint_r=0.5)
            add_world_box(scene, px_ - 0.32, py_g - 0.3, pz_ - 0.32,
                          px_ + 0.32, py_g + 2.55, pz_ + 0.32, "stone_wall_de")
    if not _is_clear_of_asphalt(scene, 3421.7, -5075.8, pad=0.6):
        pg = footprint_min_ground_y(scene.fsb, 3421.7, -5075.8, footprint_r=0.5)
        add_world_box(scene, 3418.8, pg + 2.55, -5076.05,
                      3424.6, pg + 2.98, -5075.55, "DarkMetalFrameDE")
        # ornamental stone capstones + iron finial cross on portal arch
        add_world_box(scene, 3418.6, pg + 2.98, -5076.12,
                      3424.8, pg + 3.14, -5075.48, "stone_wall_de")
        add_world_box(scene, 3421.55, pg + 3.14, -5075.90,
                      3421.85, pg + 4.05, -5075.70, "DarkMetalFrameDE")
        add_world_box(scene, 3421.10, pg + 3.72, -5075.86,
                      3422.30, pg + 3.92, -5075.74, "DarkMetalFrameDE")

    # Cycle 3: Churchyard gravel walkways, timber benches, notice board & planter box (all validated clear)
    def churchyard_path(pts, width=1.45, mat="block_warm_de"):
        """Grounded gravel/paver walkway strip with buried edge curbs following terrain (strictly dry)."""
        for i in range(len(pts) - 1):
            ax_, az_ = pts[i]
            bx_, bz_ = pts[i + 1]
            L_ = math.hypot(bx_ - ax_, bz_ - az_)
            if L_ < 0.5:
                continue
            n_ = max(2, int(math.ceil(L_ / 2.2)))
            tx, tz = (bx_ - ax_) / L_, (bz_ - az_) / L_
            nx_, nz_ = -tz, tx
            hw = width * 0.5
            for k in range(n_):
                t0 = k / float(n_)
                t1 = (k + 1) / float(n_)
                p0x, p0z = ax_ + (bx_ - ax_) * t0, az_ + (bz_ - az_) * t0
                p1x, p1z = ax_ + (bx_ - ax_) * t1, az_ + (bz_ - az_) * t1
                # check all 4 corners clear of asphalt and buildings (ignore coarse 16 m church circle)
                corners = [(p0x + nx_ * hw, p0z + nz_ * hw), (p0x - nx_ * hw, p0z - nz_ * hw),
                           (p1x - nx_ * hw, p1z - nz_ * hw), (p1x + nx_ * hw, p1z + nz_ * hw)]
                if any(is_asphalt(scene.fsb, cx_, cz_) for cx_, cz_ in corners):
                    continue
                path_bld_ok = True
                for cx_, cz_ in corners:
                    for fx_, fz_, fr_ in placed_footprints:
                        if fr_ >= 15.0:
                            continue
                        if math.hypot(cx_ - fx_, cz_ - fz_) < fr_ + 0.25:
                            path_bld_ok = False
                            break
                    if not path_bld_ok:
                        break
                if not path_bld_ok:
                    continue
                ys = [float(scene.fsb.surface_y(cx_, cz_, mode="max_ground")) for cx_, cz_ in corners]
                y0, y1 = min(ys) + 0.045, max(ys) + 0.065
                y_top = 0.5 * (y0 + y1)
                # top face
                la = scene.to_local(corners[0][0], y_top, corners[0][1])
                lb = scene.to_local(corners[1][0], y_top, corners[1][1])
                lc = scene.to_local(corners[2][0], y_top, corners[2][1])
                ld = scene.to_local(corners[3][0], y_top, corners[3][1])
                scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)
                # buried side skirts (stone edge)
                for ca_, cb_ in ((corners[0], corners[1]), (corners[1], corners[2]), (corners[2], corners[3]), (corners[3], corners[0])):
                    ya_bot = float(scene.fsb.surface_y(ca_[0], ca_[1], mode="max_ground")) - 0.18
                    yb_bot = float(scene.fsb.surface_y(cb_[0], cb_[1], mode="max_ground")) - 0.18
                    q0 = scene.to_local(ca_[0], y_top - 0.03, ca_[1])
                    q1 = scene.to_local(cb_[0], y_top - 0.03, cb_[1])
                    q2 = scene.to_local(cb_[0], yb_bot, cb_[1])
                    q3 = scene.to_local(ca_[0], ya_bot, ca_[1])
                    scene.mesh.add_quad_auto_uv(q0, q1, q2, q3, "granite_de")

    churchyard_path([(3422.5, -5122.4), (3448.8, -5122.4)], width=1.45, mat="block_warm_de")
    churchyard_path([(3424.97, -5121.9), (3424.97, -5118.95)], width=1.70, mat="block_warm_de")
    churchyard_path([(3428.2, -5086.2), (3445.2, -5086.2)], width=1.40, mat="block_warm_de")
    churchyard_path([(3449.0, -5118.4), (3449.0, -5105.8)], width=1.45, mat="block_warm_de")
    churchyard_path([(3449.0, -5118.2), (3449.0, -5122.4)], width=1.45, mat="block_warm_de")
    # Cycle 5/7: Forecourt & churchyard flower planters + extra lite benches (validated dry flat spots)
    for kind, px_, pz_, pyaw in (
        ("planter", 3427.4, -5078.6, 0.0),
        ("planter", 3438.5, -5080.2, 0.0),
        ("planter", 3446.2, -5081.8, 0.0),
        ("planter", 3451.2, -5118.8, 0.0),
        ("planter", 3429.2, -5123.8, 0.0),
        ("planter", 3439.5, -5123.8, 0.0),
        ("bench", 3444.5, -5084.2, 90.0),
        ("bench", 3417.4, -5079.5, 180.0),
    ):
        if _is_clear_of_asphalt(scene, px_, pz_, pad=0.55) and (kind == "bench" or _is_clear_of_buildings(px_, pz_, placed_footprints, margin=0.75)):
            by_ = _furniture_base(scene, px_, pz_, r=0.80 if kind == "planter" else 0.95, max_relief=0.45)
            if by_ is not None:
                try:
                    if kind == "planter":
                        furniture_de.add_hex_concrete_planter(scene, pos_xz=(px_, pz_), yaw=pyaw, with_shrub=True, base_y=by_)
                    else:
                        add_lite_bench(scene, px_, pz_, yaw_deg=pyaw, length=1.8, base_y=by_)
                except Exception:
                    pass

    # Churchyard benches (Cycle 7: lite timber-slat benches on galvanized steel frames + concrete feet)
    for bx_, bz_, byaw in ((3452.7, -5108.0, 90.0), (3452.7, -5114.5, 90.0), (3436.0, -5124.2, 180.0), (3443.0, -5124.2, 180.0)):
        if _is_clear_of_asphalt(scene, bx_, bz_, pad=0.55):
            by_b = _furniture_base(scene, bx_, bz_, r=0.95, max_relief=0.45)
            if by_b is not None:
                try:
                    add_lite_bench(scene, bx_, bz_, yaw_deg=byaw, length=1.8, base_y=by_b)
                except Exception:
                    pass
    # Church notice board (nudged 2.7 m west in Cycle 7 to clear the main portal entrance axis)
    nb_x, nb_z = 3425.3, -5124.9
    if _is_clear_of_asphalt(scene, nb_x, nb_z, pad=0.5) and _is_clear_of_buildings(nb_x, nb_z, placed_footprints, margin=0.6):
        nb_g = footprint_min_ground_y(scene.fsb, nb_x, nb_z, footprint_r=0.5)
        for dxp in (-0.62, 0.62):
            add_world_box(scene, nb_x + dxp - 0.07, nb_g - 0.35, nb_z - 0.07,
                          nb_x + dxp + 0.07, nb_g + 2.15, nb_z + 0.07, "TimberPergolaDE")
        add_world_box(scene, nb_x - 0.74, nb_g + 1.18, nb_z - 0.06,
                      nb_x + 0.74, nb_g + 2.02, nb_z + 0.06, "FurnDE_Timber")
        add_world_box(scene, nb_x - 0.60, nb_g + 1.30, nb_z - 0.075,
                      nb_x + 0.60, nb_g + 1.90, nb_z - 0.06, "WhiteStripeDE")
        add_world_box(scene, nb_x - 0.84, nb_g + 2.05, nb_z - 0.18,
                      nb_x + 0.84, nb_g + 2.20, nb_z + 0.18, "roof_slate_de")


# ---------------------------------------------------------------------------
# Street furniture / shelters / hedges / lamps / signs / curbs / trees
# ---------------------------------------------------------------------------

def add_litter_bin(scene, wx, wz, yaw_deg=0.0):
    """Cycle 8: grounded German municipal litter bin (anthracite steel body, burgundy lid, galv post) ~150 tris."""
    gy = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.35) - 0.025
    yaw = -math.radians(float(yaw_deg))
    # post + bracket + bin drum + lid + front opening slot
    add_oriented_box(scene, wx, gy + 0.62, wz, yaw, 0.075, 0.075, 1.30, "GalvSteelDE")
    rad = math.radians(float(yaw_deg))
    ox, oz = 0.20 * math.cos(rad), 0.20 * math.sin(rad)
    add_oriented_box(scene, wx + ox, gy + 0.58, wz + oz, yaw, 0.34, 0.34, 0.56, "FurnDE_AnthraciteSteel")
    add_oriented_box(scene, wx + ox, gy + 0.88, wz + oz, yaw, 0.38, 0.38, 0.08, "FurnDE_BurgundySteel")
    add_oriented_box(scene, wx + ox + 0.175 * math.cos(rad), gy + 0.74, wz + oz + 0.175 * math.sin(rad),
                     yaw, 0.22, 0.02, 0.10, "plinth_dark_de")
    try:
        if hasattr(scene, "prop_anchors"):
            scene.prop_anchors.append({
                "kind": "litter_bin", "pos_xz": (round(wx, 2), round(wz, 2)),
                "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3),
                "bottom_y": round(gy, 3), "embed_m": 0.0, "local_base_z": 0.0,
            })
        scene.register_collision_box(
            f"{scene.name}_litter_bin_{len(scene.collision_boxes) + 1:02d}",
            "litter_bin", wx, wz, 0.42, 0.42, float(yaw_deg), gy, 0.96,
        )
    except Exception:
        pass
    return True


def add_pilz_lamp(scene, wx, wz):
    """Cycle 8: classic German pedestrian Pilzleuchte (mushroom-head umbrella lamp, ~166 tris) grounded on slab."""
    gy = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45) - 0.02
    loc = scene.to_local(wx, gy, wz)
    lx, ly = loc[0], loc[1]
    z_bot = gy - scene.anchor_y - 0.28
    z_top = gy - scene.anchor_y + 4.35
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.42, 0.135, "plinth_dark_de", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.34, z_top, 0.062, "GalvSteelDE", segs=8, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, z_top - 0.04, z_top + 0.16, 0.34, "plinth_dark_de", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_top - 0.24, z_top - 0.04, 0.25, "SpandrelPanelDE", segs=10, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, z_top + 0.16, z_top + 0.28, 0.13, "GalvSteelDE", segs=8, cap_top=True)
    try:
        scene.register_lamp(wx, wz, min_dedup_m=9.0)
        if hasattr(scene, "prop_anchors"):
            scene.prop_anchors.append({
                "kind": "lamp", "pos_xz": (round(wx, 2), round(wz, 2)),
                "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3),
                "bottom_y": round(gy, 3), "embed_m": 0.28,
            })
        scene.register_collision_box(
            f"{scene.name}_lamp_{len(scene.collision_boxes) + 1:02d}",
            "lamp", wx, wz, 0.30, 0.30, 0.0, gy, 4.40,
        )
    except Exception:
        pass
    return True


def _furniture_base(scene, wx, wz, r=0.6, max_relief=0.50):
    f = scene.fsb
    pts = [(wx, wz), (wx + r, wz), (wx - r, wz), (wx, wz + r), (wx, wz - r)]
    ys = [float(f.hgt_at(x, z)) for x, z in pts]
    if (max(ys) - min(ys)) > max_relief:
        return None
    return min(ys) - 0.025


def add_lite_bench(scene, wx, wz, yaw_deg=0.0, length=1.80, base_y=None):
    """Cycle 7: compact grounded German park bench (120 tris vs 632) with concrete feet,
    galvanized steel legs/armrests and warm timber slat seat + backrest. Matches
    furniture_de.add_german_park_bench yaw convention and registers the same kind collider."""
    if base_y is None:
        base_y = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.9) - 0.025
    by = float(base_y)
    L = float(length)
    w = -math.radians(float(yaw_deg))
    ca, sa = math.cos(w), math.sin(w)

    def bpt(u, v):
        # v > 0 is bench front (same direction as furniture_de local +Y at yaw)
        return (wx + u * ca + v * sa, wz + u * sa - v * ca)

    def box(dx, dy, dz, u, yrel, v, mat):
        cx_, cz_ = bpt(u, v)
        add_oriented_box(scene, cx_, by + yrel, cz_, w, dx, dz, dy, mat)

    hl = L * 0.5
    for fu in (-hl + 0.22, hl - 0.22):
        box(0.19, 0.14, 0.46, fu, 0.035, -0.02, "concrete_conc")        # concrete footing
        box(0.06, 0.40, 0.36, fu, 0.29, 0.01, "GalvSteelDE")           # leg frame
        box(0.06, 0.46, 0.065, fu, 0.66, -0.235, "GalvSteelDE")        # back upright
        box(0.055, 0.05, 0.48, fu, 0.675, 0.0, "GalvSteelDE")          # armrest
    for sv in (-0.07, 0.13):
        box(L - 0.04, 0.055, 0.18, 0.0, 0.49, sv, "FurnDE_Timber")    # 2 seat slats
    for sy in (0.61, 0.77):
        box(L - 0.04, 0.13, 0.055, 0.0, sy, -0.255, "FurnDE_Timber")  # 2 backrest slats
    try:
        if hasattr(scene, "prop_anchors"):
            scene.prop_anchors.append({
                "kind": "german_park_bench",
                "pos_xz": (round(wx, 2), round(wz, 2)),
                "min_ground_y": round(by, 3),
                "anchor_y": round(by, 3),
                "bottom_y": round(by, 3),
                "embed_m": 0.0,
                "local_base_z": 0.0,
            })
        scene.register_collision_box(
            f"{scene.name}_german_park_bench_{len(scene.collision_boxes) + 1:02d}",
            "german_park_bench", wx, wz, L, 0.62, float(yaw_deg), by, 0.94,
        )
    except Exception:
        pass
    return by


def _budget(scene, reserve=0):
    return (TRI_TARGET_MAX - reserve) - scene.mesh.triangle_count()


def place_bus_shelter(scene, pos_xz, footprints, yaw=0.0, bays=2, exact_pos=False):
    if _budget(scene, 700) < 350:
        return None
    cx, cz = float(pos_xz[0]), float(pos_xz[1])
    L_sh, D_sh = bays * 2.65, 1.65
    if exact_pos:
        # Cycle 5: curated curbside oriented placement (validated off-asphalt with exact yaw)
        rad = math.radians(float(yaw))
        ca, sa = math.cos(rad), math.sin(rad)
        hl, hd = L_sh * 0.5 + 0.35, D_sh * 0.5 + 0.35
        ok = True
        for iu in (-hl, -hl * 0.5, 0.0, hl * 0.5, hl):
            for iv in (-hd, 0.0, hd):
                px = cx + iu * ca - iv * sa
                pz = cz - (iu * sa + iv * ca)
                if scene.is_asphalt(px, pz):
                    ok = False
                    break
            if not ok:
                break
        if ok and _is_clear_of_buildings(cx, cz, footprints, margin=2.6):
            n_faces = len(scene.mesh.faces)
            n_colls = len(scene.collision_boxes)
            try:
                scene.add_bus_shelter((round(cx, 2), round(cz, 2)), yaw=float(yaw), bays=bays, style="de_glass_dark")
                _enrich_bus_shelter(scene, round(cx, 2), round(cz, 2), float(yaw), bays)
                return (round(cx, 2), round(cz, 2))
            except Exception as exc:
                print(f"[KS-061] shelter warn (exact): {exc}")
                del scene.mesh.faces[n_faces:]
                del scene.mesh.face_mats[n_faces:]
                del scene.mesh.face_uvs[n_faces:]
                del scene.mesh.face_smooth[n_faces:]
                del scene.collision_boxes[n_colls:]
                return None
    r_corner = 1.20 * math.hypot(L_sh, D_sh) + 0.8
    for rad in (2, 4, 6, 8, 10, 13, 16, 19):
        for deg in range(0, 360, 30):
            ang = math.radians(deg)
            wx, wz = cx + rad * math.cos(ang), cz + rad * math.sin(ang)
            if not (2210.0 <= wx <= 3590.0 and -5640.0 <= wz <= -4310.0):
                continue
            if not _is_clear_of_asphalt(scene, wx, wz, pad=r_corner):
                continue
            if not _is_clear_of_buildings(wx, wz, footprints, margin=r_corner + 0.6):
                continue
            before = scene.mesh.triangle_count()
            n_faces = len(scene.mesh.faces)
            n_colls = len(scene.collision_boxes)
            try:
                scene.add_bus_shelter((round(wx, 2), round(wz, 2)), yaw=yaw, bays=bays, style="de_glass_dark")
                # Cycle 3: enrich every NVV shelter bay with a timetable board, bench and waste bin
                _enrich_bus_shelter(scene, wx, wz, yaw, bays)
                return (round(wx, 2), round(wz, 2))
            except Exception as exc:
                print(f"[KS-061] shelter warn: {exc}")
                del scene.mesh.faces[n_faces:]
                del scene.mesh.face_mats[n_faces:]
                del scene.mesh.face_uvs[n_faces:]
                del scene.mesh.face_smooth[n_faces:]
                del scene.collision_boxes[n_colls:]
                return None
    return None


def _enrich_bus_shelter(scene, wx, wz, yaw_deg, bays=2):
    """Add a timetable board with PIL schedule texture, timber bench and waste bin at each NVV shelter bay."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    # local prop frame: L along +X, D across +Y (props.add_bus_shelter convention)
    L = bays * 2.65
    D = 1.65
    H = 2.55
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.55 * math.hypot(L, D))
    g_loc = gmin - scene.anchor_y

    def pt(lx, ly, lz):
        dx = lx * c - ly * s
        dz = -(lx * s + ly * c)
        # lz is local Z relative to anchor_y (callers pass g_loc + z_offset where g_loc = gmin-anchor_y)
        return scene.to_local(wx + dx, scene.anchor_y + lz, wz + dz)

    def box(cx_l, cy_l, z0_l, z1_l, dx_l, dy_l, mat):
        x0, x1 = cx_l - 0.5 * dx_l, cx_l + 0.5 * dx_l
        y0, y1 = cy_l - 0.5 * dy_l, cy_l + 0.5 * dy_l
        c000 = pt(x0, y0, z0_l); c100 = pt(x1, y0, z0_l); c110 = pt(x1, y1, z0_l); c010 = pt(x0, y1, z0_l)
        c001 = pt(x0, y0, z1_l); c101 = pt(x1, y0, z1_l); c111 = pt(x1, y1, z1_l); c011 = pt(x0, y1, z1_l)
        ctr = pt(cx_l, cy_l, 0.5 * (z0_l + z1_l))

        def quad(a, b, cc, d):
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (cc[0] - a[0], cc[1] - a[1], cc[2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = 0.25 * (a[0] + b[0] + cc[0] + d[0]); qy = 0.25 * (a[1] + b[1] + cc[1] + d[1]); qz = 0.25 * (a[2] + b[2] + cc[2] + d[2])
            if nx * (qx - ctr[0]) + ny * (qy - ctr[1]) + nz * (qz - ctr[2]) >= 0.0:
                pts = (a, b, cc, d)
            else:
                pts = (a, d, cc, b)
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

        quad(c001, c101, c111, c011)  # top
        quad(c000, c010, c110, c100)  # bottom
        quad(c000, c100, c101, c001)  # -Y
        quad(c110, c010, c011, c111)  # +Y
        quad(c010, c000, c001, c011)  # -X
        quad(c100, c110, c111, c101)  # +X

    # timetable vitrine at right bay post inside shelter (double-faced panel with white frame)
    tx = L * 0.5 - 0.42
    box(tx, D * 0.5 - 0.14, g_loc + 0.18, g_loc + 0.30, 0.14, 0.14, "GalvSteelDE")
    box(tx, D * 0.5 - 0.14, g_loc + 0.75, g_loc + 1.72, 0.56, 0.12, "DarkMetalFrameDE")
    box(tx, D * 0.5 - 0.09, g_loc + 0.81, g_loc + 1.66, 0.46, 0.03, "WhiteStripeDE")
    # small waste bin mounted at left bay post
    bx = -L * 0.5 + 0.34
    box(bx, D * 0.5 - 0.16, g_loc + 0.42, g_loc + 0.88, 0.32, 0.28, "FurnDE_AnthraciteSteel")
    box(bx, D * 0.5 - 0.16, g_loc + 0.88, g_loc + 0.94, 0.35, 0.31, "FurnDE_BurgundySteel")
    # bench seat inside bay (warm timber slats on steel legs)
    box(0.0, D * 0.5 - 0.36, g_loc + 0.43, g_loc + 0.49, L - 0.95, 0.42, "FurnDE_Timber")
    box(0.0, D * 0.5 - 0.56, g_loc + 0.68, g_loc + 0.82, L - 0.95, 0.06, "FurnDE_Timber")
    for lx_b in (-L * 0.5 + 0.75, L * 0.5 - 0.75):
        box(lx_b, D * 0.5 - 0.36, g_loc + 0.02, g_loc + 0.43, 0.08, 0.36, "GalvSteelDE")


def place_furniture_item(scene, kind, wx, wz, footprints, extra=None):
    extra = extra or {}
    bm = 2.4 if kind != "hedge" else 3.0
    pos = _safe_spot(scene, wx, wz, footprints, pad=1.5, rmax=extra.get("rmax", 24.0), bld_margin=bm)
    if pos is None:
        return False
    px, pz = pos
    try:
        if kind == "pylon":
            by = _furniture_base(scene, px, pz, r=0.25, max_relief=0.35)
            if by is not None:
                furniture_de.add_nvv_stop_pylon(scene, pos_xz=(px, pz), yaw=extra.get("yaw", 0.0), base_y=by)
                return True
        elif kind == "bench":
            by = _furniture_base(scene, px, pz, r=0.95, max_relief=0.45)
            if by is not None:
                add_lite_bench(scene, px, pz, yaw_deg=extra.get("yaw", 0.0), length=1.8, base_y=by)
                return True
        elif kind == "bollard":
            by = _furniture_base(scene, px, pz, r=0.20, max_relief=0.30)
            if by is not None:
                furniture_de.add_stvo_bollard(scene, pos_xz=(px, pz), yaw=extra.get("yaw", 0.0), base_y=by)
                return True
        elif kind == "planter":
            by = _furniture_base(scene, px, pz, r=0.78, max_relief=0.35)
            if by is not None:
                furniture_de.add_hex_concrete_planter(scene, pos_xz=(px, pz), yaw=extra.get("yaw", 0.0), with_shrub=True, base_y=by)
                return True
        elif kind == "postbox":
            by = _furniture_base(scene, px, pz, r=0.35, max_relief=0.35)
            if by is not None:
                furniture_de.add_deutsche_post_box(scene, pos_xz=(px, pz), yaw=extra.get("yaw", 0.0), base_y=by)
                return True
        elif kind == "recycling":
            by = _furniture_base(scene, px, pz, r=1.9, max_relief=0.35)
            if by is not None:
                furniture_de.add_glass_recycling_bank(scene, pos_xz=(px, pz), yaw=extra.get("yaw", 0.0), base_y=by)
                return True
        elif kind == "sign":
            scene.add_stvo_sign((px, pz), yaw=extra.get("yaw", 0.0), code=extra.get("code", "Z205"), height=2.2)
            return True
        elif kind == "hedge":
            p0 = (px - 1.9, pz)
            p1 = (px + 1.9, pz)
            if _is_clear_of_asphalt(scene, p0[0], p0[1], pad=1.1) and _is_clear_of_asphalt(scene, p1[0], p1[1], pad=1.1):
                is_wild = (int(abs(px * 7 + pz * 3)) % 3 == 0)
                scene.add_hedge([p0, (px, pz), p1],
                                height=1.46 if is_wild else 1.14,
                                width=0.92 if is_wild else 0.74,
                                style="wild_shrub_slope" if is_wild else "privet_trimmed",
                                seed=int(abs(px * 3 + pz)) % 997)
                return True
        elif kind == "litter_bin":
            return add_litter_bin(scene, px, pz, yaw_deg=extra.get("yaw", 0.0))
        elif kind == "lamp":
            return add_pilz_lamp(scene, px, pz)
    except Exception as exc:
        print(f"[KS-061] furniture {kind} warn: {exc}")
    return False


def place_road_streetscape(scene, street_pts, footprints, shelter_xz=None, max_hedges=10, max_lamps=10, sign_codes=None):
    """Place hedges + lamps + signs along a real OSM road polyline strictly off asphalt."""
    if not street_pts or len(street_pts) < 2:
        return
    # Resample at 6m spacing
    samples = []
    acc = 0.0
    step = 7.0
    next_s = 0.0
    for i in range(len(street_pts) - 1):
        ax, az = float(street_pts[i][0]), float(street_pts[i][1])
        bx, bz = float(street_pts[i + 1][0]), float(street_pts[i + 1][1])
        seg = math.hypot(bx - ax, bz - az)
        if seg < 0.5:
            continue
        tx, tz = (bx - ax) / seg, (bz - az) / seg
        nx, nz = -tz, tx
        while next_s <= acc + seg:
            t = (next_s - acc) / seg
            samples.append((ax + (bx - ax) * t, az + (bz - az) * t, tx, tz, nx, nz))
            next_s += step
        acc += seg
    if not samples:
        return

    # Lamps: 1.9m off asphalt on either side
    lamp_pts = []
    for sx, sz, tx, tz, nx, nz in samples:
        for side in (1.0, -1.0):
            for dist in (2.15, 2.7, 3.3):
                lx, lz = sx + nx * side * dist, sz + nz * side * dist
                if (2200.0 <= lx <= 3600.0 and -5650.0 <= lz <= -4300.0
                        and _is_clear_of_asphalt(scene, lx, lz, pad=1.25)
                        and _is_clear_of_buildings(lx, lz, footprints, margin=1.8)):
                    lamp_pts.append((round(lx, 2), round(lz, 2)))
                    break
            else:
                continue
            break
    if len(lamp_pts) >= 2 and _budget(scene, 800) > 300:
        try:
            scene.add_lamp_row(lamp_pts[:max_lamps], spacing=30.0, style="de_galv_led", min_dedup_m=14.0, height=8.2)
        except Exception:
            pass

    # Hedges: 3.8m segments parallel to street ~2.2-3.4m off asphalt, spaced >= 14m
    hedges_done = 0
    last_h = None
    for sx, sz, tx, tz, nx, nz in samples:
        if hedges_done >= max_hedges:
            break
        if last_h is not None and math.hypot(sx - last_h[0], sz - last_h[1]) < 15.0:
            continue
        if _budget(scene, 900) < 420:
            break
        placed = False
        for side in (1.0, -1.0):
            for dist in (2.7, 3.3, 4.0):
                hx, hz = sx + nx * side * dist, sz + nz * side * dist
                if not _is_clear_of_asphalt(scene, hx, hz, pad=1.5):
                    continue
                if not _is_clear_of_buildings(hx, hz, footprints, margin=2.4):
                    continue
                p0 = (hx - tx * 1.9, hz - tz * 1.9)
                p1 = (hx + tx * 1.9, hz + tz * 1.9)
                if not (_is_clear_of_asphalt(scene, p0[0], p0[1], pad=1.2) and _is_clear_of_asphalt(scene, p1[0], p1[1], pad=1.2)):
                    continue
                if not (_is_clear_of_buildings(p0[0], p0[1], footprints, margin=2.1) and _is_clear_of_buildings(p1[0], p1[1], footprints, margin=2.1)):
                    continue
                try:
                    is_wild_h = ((hedges_done + int(abs(hx * 3 + hz))) % 4 == 0)
                    scene.add_hedge([p0, (hx, hz), p1],
                                    height=1.48 if is_wild_h else 1.16,
                                    width=0.92 if is_wild_h else 0.78,
                                    style="wild_shrub_slope" if is_wild_h else "privet_trimmed",
                                    seed=int(abs(hx * 5 + hz)) % 991)
                    hedges_done += 1
                    last_h = (hx, hz)
                    placed = True
                except Exception:
                    pass
                if placed:
                    break
            if placed:
                break

    # StVO signs near samples
    if sign_codes:
        si = 0
        for sx, sz, tx, tz, nx, nz in samples[::3]:
            if si >= len(sign_codes):
                break
            if _budget(scene, 500) < 120:
                break
            code = sign_codes[si]
            for side in (1.0, -1.0):
                px, pz = sx + nx * side * 1.9, sz + nz * side * 1.9
                if (_is_clear_of_asphalt(scene, px, pz, pad=1.1)
                        and _is_clear_of_buildings(px, pz, footprints, margin=1.8)):
                    try:
                        scene.add_stvo_sign((round(px, 2), round(pz, 2)), yaw=math.atan2(tz, tx), code=code, height=2.2)
                        si += 1
                    except Exception:
                        pass
                    break


def _curbs_for_block(scene, cfg, roads):
    x0, x1, z0, z1 = cfg["domain"]
    cands = []
    for r in roads:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        rc = r.get("road_class", "")
        wm = float(r.get("width_m") or 6.0)
        lm = float(r.get("length_m") or 0.0)
        if rc in ("service", "track") or wm < 4.8 or lm < 35.0:
            continue
        mx = sum(p[0] for p in pts) / len(pts)
        mz = sum(p[2] for p in pts) / len(pts)
        if (x0 + 10.0) <= mx <= (x1 - 10.0) and (z0 + 10.0) <= mz <= (z1 - 10.0):
            cands.append((lm, pts))
    cands.sort(key=lambda t: -t[0])
    done = 0
    for lm, pts in cands[:3]:
        for i in range(len(pts) - 1):
            if done >= 2:
                break
            if _budget(scene, 400) < 250:
                return
            ax, _ay, az = pts[i]
            bx, _by, bz = pts[i + 1]
            seg = math.hypot(bx - ax, bz - az)
            if seg < 12.0 or seg > 52.0:
                continue
            if not (x0 + 5.0 <= ax <= x1 - 5.0 and z0 + 5.0 <= az <= z1 - 5.0):
                continue
            if not (x0 + 5.0 <= bx <= x1 - 5.0 and z0 + 5.0 <= bz <= z1 - 5.0):
                continue
            if not (_is_clear_of_asphalt(scene, ax, az, pad=1.4) and _is_clear_of_asphalt(scene, bx, bz, pad=1.4)):
                continue
            n = max(2, int(math.ceil(seg / 4.0)))
            dense = []
            ys = []
            ok = True
            for k in range(n + 1):
                t = k / float(n)
                x = round(ax + (bx - ax) * t, 2)
                z = round(az + (bz - az) * t, 2)
                if not _is_clear_of_asphalt(scene, x, z, pad=1.4):
                    ok = False
                    break
                ys.append(float(scene.ground_y(x, z)))
                dense.append((x, z))
            if not ok or (max(ys) - min(ys)) > 0.85:
                continue
            max_slope = 0.0
            for k in range(len(dense) - 1):
                ds = max(1.0, math.hypot(dense[k + 1][0] - dense[k][0], dense[k + 1][1] - dense[k][1]))
                max_slope = max(max_slope, abs(ys[k + 1] - ys[k]) / ds)
            if max_slope > 0.018:
                continue
            try:
                scene.add_curb_ribbon(dense, curb_h=0.12, width=0.20, skirt_depth=0.30,
                                      style="granite_de", guard_asphalt=True)
                done += 1
            except Exception:
                pass


def _scatter_trees(scene, footprints, count, box, seed, min_sep=9.0):
    rng = random.Random(seed)
    species_cycle = ("linden", "oak", "linden", "birch", "linden", "conifer", "oak", "birch")
    x0, x1, z0, z1 = box
    placed = []
    attempts = 0
    while len(placed) < count and attempts < count * 45:
        attempts += 1
        tx = rng.uniform(x0 + 6, x1 - 6)
        tz = rng.uniform(z0 + 6, z1 - 6)
        if not _is_clear_of_asphalt(scene, tx, tz, pad=2.4):
            continue
        if not _is_clear_of_buildings(tx, tz, footprints, margin=5.0):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        sp = species_cycle[len(placed) % len(species_cycle)]
        sc = round(rng.uniform(0.82, 1.15), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        scene.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=sc, yaw_deg=yaw)
        placed.append((tx, tz))
    return placed


# ---------------------------------------------------------------------------
# Cycle 3 street-level additions: parked cars, RM zebra crosswalks, tram
# corridor (rails + trackbed + catenary masts/wires), bike racks, dormers,
# garden fences, documenta deck bridges
# ---------------------------------------------------------------------------

def add_parked_car_lite(scene, wx, wz, yaw_deg, style="sedan", paint_mat="CarSilverLiteDE", yg_override=None):
    """Compact sculpted German passenger car (~280 tris) with flush 8-seg wheels.
    All tire bottoms sit at y_ground -> grounded, 0 levitation, 0 wheel sink."""
    style = str(style).lower()
    if style == "van":
        L, W, r_w = 4.72, 1.88, 0.33
        stations = [(-2.34, 0.76, 0.32, 0.78), (-2.10, 0.90, 0.24, 0.98), (-0.78, 0.95, 0.22, 1.06),
                    (0.58, 0.95, 0.22, 1.06), (1.24, 0.93, 0.23, 1.02), (1.98, 0.88, 0.26, 0.88), (2.32, 0.78, 0.30, 0.74)]
        roof_z = 1.86
        glass_x0, glass_x1 = -1.98, 1.16
        wheel_x = (-1.48, 1.49)
    elif style == "wagon":
        L, W, r_w = 4.56, 1.80, 0.32
        stations = [(-2.25, 0.72, 0.30, 0.70), (-2.03, 0.86, 0.24, 0.86), (-0.68, 0.90, 0.22, 0.94),
                    (0.53, 0.90, 0.22, 0.94), (1.28, 0.88, 0.24, 0.88), (1.96, 0.82, 0.26, 0.78), (2.22, 0.72, 0.30, 0.66)]
        roof_z = 1.47
        glass_x0, glass_x1 = -1.90, 1.16
        wheel_x = (-1.38, 1.40)
    else:
        L, W, r_w = 4.38, 1.76, 0.31
        stations = [(-2.13, 0.70, 0.30, 0.70), (-1.96, 0.84, 0.24, 0.84), (-0.92, 0.88, 0.22, 0.92),
                    (0.44, 0.88, 0.22, 0.92), (1.12, 0.86, 0.24, 0.86), (1.76, 0.80, 0.26, 0.74), (2.13, 0.70, 0.30, 0.64)]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.42, 1.04
        wheel_x = (-1.32, 1.34)
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    if yg_override is not None:
        yg = float(yg_override) + 0.004
    else:
        ys = [float(scene.fsb.surface_y(wx, wz, mode="max_ground"))]
        for lx in (-1.65, 0.0, 1.65):
            for lz in (-0.82, 0.82):
                ys.append(float(scene.fsb.surface_y(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca, mode="max_ground")))
        yg = min(ys) + 0.006

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz + lx * sa + lz * ca)

    def quad(pts, mat, uv=(0, 0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    belt = stations[2][2] - 0.02
    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            quad((r0[ka], r1[ka], r1[kb], r0[kb]), paint_mat, exp_c=(mid_x, 0.45, 0.0))
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.30), (rings[-1], stations[-1][0] + 0.30)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.6, 0.0))
    gl = []
    for gx_, hw_c, zt in ((glass_x0, 0.64, roof_z), (glass_x0 + 0.38, 0.74, roof_z),
                          (glass_x1 - 0.50, 0.74, roof_z), (glass_x1, 0.64, roof_z - 0.06)):
        gl.append(((gx_, belt + 0.02, -0.74 if abs(gx_) < 1.9 else -0.66),
                   (gx_, belt + 0.02, 0.74 if abs(gx_) < 1.9 else 0.66),
                   (gx_, zt, -hw_c), (gx_, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        quad((a0[0], a1[0], a1[2], a0[2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, -1.0))
        quad((a0[1], a1[1], a1[3], a0[3]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, 1.0))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    # 4 octagonal wheels (flush at bottom = yg)
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            sgn = 1 if wz_l > 0 else -1
            for k in range(segs):
                ang = math.tau * k / segs
                cx_ = wx_l + math.cos(ang) * r_w
                cy_ = math.sin(ang) * r_w + r_w
                outer.append((cx_, cy_, wz_l + 0.10 * sgn))
                inner.append((cx_, cy_, wz_l - 0.10 * sgn))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            lpts = [WL(*pp) for pp in outer]
            for aa, bb, cc, dd in ((lpts[0], lpts[1], lpts[2], lpts[3]), (lpts[0], lpts[3], lpts[4], lpts[6])):
                idxs = [scene.mesh.add_vert(*pp) for pp in (aa, bb, cc, dd)]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            rl = []
            for k in range(4):
                ang = math.tau * k / 4 + math.pi * 0.25
                rl.append((wx_l + math.cos(ang) * r_w * 0.56, math.sin(ang) * r_w * 0.56 + r_w, wz_l + 0.104 * sgn))
            quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))
    try:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L, W, yaw_deg, yg, 1.45,
        )
    except Exception:
        pass
    return yg


def add_crosswalk_rm_de(scene, p0, p1, width=3.0):
    """Crisp German zebra crossing flush on GM_ASPHALT (+0.018 m) using RM_ZebraWhiteDE."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_u = 0.50
    pitch = 1.00
    n_stripes = max(2, min(6, int(L / pitch)))
    placed = 0
    for si in range(n_stripes):
        t = (si + 0.5) / n_stripes
        cx_ = x0 + dx * t
        cz_ = z0 + dz * t
        if not scene.is_asphalt(cx_, cz_):
            continue
        half_ext = width * 0.5
        for sgn in (1.0, -1.0):
            d = 0.0
            while d < width * 0.5 + 0.25:
                if not scene.is_asphalt(cx_ + vx * d * sgn, cz_ + vz * d * sgn):
                    break
                d += 0.14
            half_ext = d if sgn > 0 else min(half_ext, d)
        bar_v_half = min(width * 0.44, half_ext - 0.25)
        if bar_v_half < 0.50:
            continue
        # 2x3 grid per zebra bar (finer v cells -> no levitation corner gap > 0.05 m)
        def road_lift(xq, zq):
            return float(scene.fsb.surface_y(xq, zq, mode="road")) + 0.018
        nu, nv = 2, 3
        all_ok = True
        for su in (-bar_u * 0.5, bar_u * 0.5):
            for sv in (-bar_v_half, bar_v_half):
                if not scene.is_asphalt(cx_ + ux * su + vx * sv, cz_ + uz * su + vz * sv):
                    all_ok = False
        if not all_ok:
            continue
        for iu in range(nu):
            for iv in range(nv):
                ua = -bar_u * 0.5 + bar_u * iu / float(nu)
                ub = ua + bar_u / float(nu)
                va = -bar_v_half + 2.0 * bar_v_half * iv / float(nv)
                vb = va + 2.0 * bar_v_half / float(nv)
                corners = []
                for su in (ua, ub):
                    for sv in (va, vb):
                        px = cx_ + ux * su + vx * sv
                        pz = cz_ + uz * su + vz * sv
                        corners.append(scene.to_local(px, road_lift(px, pz), pz))
                scene.mesh.add_quad_auto_uv(corners[0], corners[1], corners[3], corners[2],
                                            "RM_ZebraWhiteDE", uv_scale=0.6, force_up=True)
        placed += 1
    return placed


def add_tram_corridor(scene, cfg, tram_rails, masts, centerline=None):
    """Embed RM_TramRailSteel twin rails & RM_TramCobbleBed snapped strictly onto the
    live GM_ASPHALT corridor centerline within block domain, plus catenary masts & wires.
    Cycle 4: centerline is traced directly along live GM_ASPHALT centerline (0 off-road drift);
    all RM decal vertices lifted +0.014 m (bed) / +0.025 m (rails) -> strictly inside +0.005..+0.040 m."""
    x0, x1, z0, z1 = cfg["domain"]
    added_rail = 0
    added_bed = 0
    # Build source polyline: prefer curated live-asphalt centerline
    src_pts = []
    if centerline and len(centerline) >= 3:
        for pt in centerline:
            px, pz = float(pt[0]), float(pt[1])
            if (x0 + 0.5) <= px <= (x1 - 0.5) and (z0 + 0.5) <= pz <= (z1 - 0.5):
                src_pts.append((px, pz))
    else:
        # fallback to FSB tram polyline
        for rail in tram_rails:
            if int(rail.get("rail_idx", -1)) not in (843, 866):
                continue
            pts = rail.get("pts") or []
            ins = [(float(p[0]), float(p[2])) for p in pts if x0 <= float(p[0]) <= x1 and z0 <= float(p[2]) <= z1]
            if len(ins) >= len(src_pts):
                src_pts = ins

    if len(src_pts) >= 2:
        # Resample at ~2.2 m spacing and keep contiguous runs strictly on live asphalt
        thin = [src_pts[0]]
        for p in src_pts[1:]:
            if math.hypot(p[0] - thin[-1][0], p[1] - thin[-1][1]) >= 2.2:
                thin.append(p)
        if math.hypot(src_pts[-1][0] - thin[-1][0], src_pts[-1][1] - thin[-1][1]) > 0.6:
            thin.append(src_pts[-1])

        def _strip_between(p0, p1, hw, lift, mat, n_lat=2, n_sub_long=3):
            ax_, az_ = p0
            bx_, bz_ = p1
            dx_, dz_ = bx_ - ax_, bz_ - az_
            L_ = math.hypot(dx_, dz_)
            if L_ < 0.35:
                return 0
            ux_, uz_ = dx_ / L_, dz_ / L_
            nx_, nz_ = -uz_, ux_
            # Verify asphalt coverage across full strip width + 0.10 m margin at start, mid, end
            for tt in (0.0, 0.5, 1.0):
                px_ = ax_ + dx_ * tt
                pz_ = az_ + dz_ * tt
                for off_ in (-hw - 0.10, -hw, 0.0, hw, hw + 0.10):
                    if not scene.is_asphalt(px_ + nx_ * off_, pz_ + nz_ * off_):
                        return 0
            # Reject segments spanning a lateral road elevation cliff (diverges strongly across width)
            x_q, z_q = ax_ + dx_ * 0.5, az_ + dz_ * 0.5
            lat_ys = [float(scene.fsb.surface_y(x_q + nx_ * o, z_q + nz_ * o, mode="road"))
                      for o in (-hw, -hw * 0.5, 0.0, hw * 0.5, hw)]
            if max(lat_ys) - min(lat_ys) > 0.085:
                return 0
            # Longitudinal steps x lateral crowning vertices: every vertex uses exact per-vertex road_y + lift
            cols = [-hw + (2.0 * hw * l / float(n_lat)) for l in range(n_lat + 1)]
            rows = []
            for kk in range(n_sub_long + 1):
                tt = kk / float(n_sub_long)
                qx_ = ax_ + dx_ * tt
                qz_ = az_ + dz_ * tt
                row = []
                for off_ in cols:
                    vx_ = qx_ + nx_ * off_
                    vz_ = qz_ + nz_ * off_
                    if scene.is_asphalt(vx_, vz_):
                        vy_ = float(scene.fsb.surface_y(vx_, vz_, mode="road")) + lift
                    else:
                        vy_ = float(scene.fsb.surface_y(qx_, qz_, mode="road")) + lift
                    row.append(scene.to_local(vx_, vy_, vz_))
                rows.append(row)
            for kk in range(n_sub_long):
                r0, r1 = rows[kk], rows[kk + 1]
                for l in range(n_lat):
                    # split quad r0[l], r0[l+1], r1[l+1], r1[l] into 2 triangles with force_up
                    scene.mesh.add_quad_auto_uv(r0[l], r0[l + 1], r1[l + 1], r1[l], mat,
                                                uv_scale=0.75, force_up=True)
            return 1

        for i in range(len(thin) - 1):
            ax_, az_ = thin[i]
            bx_, bz_ = thin[i + 1]
            dx, dz = bx_ - ax_, bz_ - az_
            L = math.hypot(dx, dz)
            if L < 0.5:
                continue
            nx, nz = -dz / L, dx / L
            # Validate asphalt along entire segment width (bed half-width 0.86 m)
            ok_seg = True
            for tt in (0.0, 0.25, 0.5, 0.75, 1.0):
                px = ax_ + dx * tt
                pz = az_ + dz * tt
                for off in (-0.98, -0.86, -0.72, 0.0, 0.72, 0.86, 0.98):
                    if not scene.is_asphalt(px + nx * off, pz + nz * off):
                        ok_seg = False
                        break
                if not ok_seg:
                    break
            if not ok_seg:
                continue
            # Sample road elevation smoothness
            ys = [float(scene.fsb.surface_y(ax_ + dx * tt, az_ + dz * tt, mode="road")) for tt in (0.0, 0.5, 1.0)]
            if max(ys) - min(ys) > 0.25:
                continue
            # Embed cobble trackbed (+0.022 m above GM_ASPHALT -> comfortably inside 0.005..0.040)
            added_bed += _strip_between((ax_, az_), (bx_, bz_), 0.88, 0.022, "RM_TramCobbleBed",
                                        n_lat=2, n_sub_long=3)
            # Twin steel rail heads at +-0.7175 m (standard 1.435 m gauge) at +0.029 m lift
            for off in (-0.7175, 0.7175):
                p0r = (ax_ + nx * off, az_ + nz * off)
                p1r = (bx_ + nx * off, bz_ + nz * off)
                m0r = (0.5 * (p0r[0] + p1r[0]), 0.5 * (p0r[1] + p1r[1]))
                if (scene.is_asphalt(p0r[0], p0r[1]) and scene.is_asphalt(p1r[0], p1r[1])
                        and scene.is_asphalt(m0r[0], m0r[1])):
                    added_rail += _strip_between(p0r, p1r, 0.046, 0.029, "RM_TramRailSteel",
                                                 n_lat=1, n_sub_long=3)

    # Catenary masts & contact wires
    mast_pts = []
    for m in masts or []:
        mx, mz = float(m["x"]), float(m["z"])
        if not ((x0 + 0.5) <= mx <= (x1 - 0.5) and (z0 + 0.5) <= mz <= (z1 - 0.5)):
            continue
        mg = float(scene.fsb.surface_y(mx, mz, mode="max_ground"))
        lx, ly, lz = scene.to_local(mx, mg, mz)
        # concrete foundation collar + steel mast + cantilever arm toward rail
        scene.mesh.add_cylinder_world(lx, ly, lz - 0.7, lz + 0.30, 0.24, "concrete_conc", segs=6, cap_top=True)
        scene.mesh.add_cylinder_world(lx, ly, lz + 0.25, lz + 7.75, 0.085, "DarkMetalFrameDE", segs=6, cap_top=True)
        side = float(m.get("side", 1.0))
        ux, uz = float(m.get("ux", 1.0)), float(m.get("uz", 0.0))
        off = float(m.get("off", 3.2))
        # direction from mast back to rail: -side * n where n = (-uz, ux)
        dirx, dirz = side * uz, -side * ux
        arm_len = off + 0.55
        ca_ = mx + dirx * arm_len * 0.5
        cz_ = mz + dirz * arm_len * 0.5
        arm_yaw = math.atan2(dirz, dirx)
        add_oriented_box(scene, ca_, mg + 7.25, cz_, arm_yaw, arm_len, 0.08, 0.085, "DarkMetalFrameDE")
        # diagonal stay strut
        add_oriented_box(scene, mx + dirx * arm_len * 0.20, mg + 6.65, mz + dirz * arm_len * 0.20,
                         arm_yaw + 0.55, 1.65, 0.055, 0.055, "DarkMetalFrameDE")
        # registration drop near rail
        rx_ = mx + dirx * (off - 0.20)
        rz_ = mz + dirz * (off - 0.20)
        add_oriented_box(scene, rx_, mg + 6.85, rz_, arm_yaw, 0.06, 0.06, 0.72, "DarkMetalFrameDE")
        mast_pts.append((rx_, mg + 6.28, rz_))
    # contact wire span between consecutive masts along corridor
    for i in range(len(mast_pts) - 1):
        ax_, ay_, az_ = mast_pts[i]
        bx_, by_, bz_ = mast_pts[i + 1]
        gap = math.hypot(bx_ - ax_, bz_ - az_)
        if gap < 4.0 or gap > 80.0:
            continue
        dx, dz = bx_ - ax_, bz_ - az_
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        nx, nz = -uz * 0.022, ux * 0.022
        # horizontal thin ribbon + vertical thin ribbon (reads as wire from all angles)
        pa0 = scene.to_local(ax_ - nx, ay_, az_ - nz)
        pb0 = scene.to_local(bx_ - nx, by_, bz_ - nz)
        pb1 = scene.to_local(bx_ + nx, by_, bz_ + nz)
        pa1 = scene.to_local(ax_ + nx, ay_, az_ + nz)
        scene.mesh.add_quad_auto_uv(pa0, pb0, pb1, pa1, "CatenaryWireDE", uv_scale=0.4)
        va0 = scene.to_local(ax_, ay_ - 0.022, az_)
        vb0 = scene.to_local(bx_, by_ - 0.022, bz_)
        vb1 = scene.to_local(bx_, by_ + 0.022, bz_)
        va1 = scene.to_local(ax_, ay_ + 0.022, az_)
        scene.mesh.add_quad_auto_uv(va0, vb0, vb1, va1, "CatenaryWireDE", uv_scale=0.4)
    return added_rail, added_bed, len(mast_pts)


def add_bike_rack_hoops(scene, cx, cz, yaw_deg=90.0, hoops=5, spacing=0.72):
    """Row of galvanised inverted-U bicycle hoops rooted into the pavement."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    ys = [float(scene.fsb.surface_y(cx + dx, cz + dz, mode="max_ground"))
          for dx in (-1.5, 0.0, 1.5) for dz in (-0.5, 0.0, 0.5)]
    gy = min(ys) - 0.02
    for h in range(hoops):
        u = (h - (hoops - 1) * 0.5) * spacing
        bx = cx + u * ca
        bz = cz + u * sa
        # two vertical legs + top crossbar (U hoop in plane across yaw)
        for sgn in (-1.0, 1.0):
            lx, ly, lz = scene.to_local(bx - sgn * 0.32 * sa, gy, bz + sgn * 0.32 * ca)
            scene.mesh.add_cylinder_world(lx, ly, lz - 0.15, lz + 0.80, 0.029, "GalvSteelDE", segs=6, cap_top=True)
        mx_ = bx
        mz_ = bz
        add_oriented_box(scene, mx_, gy + 0.80, mz_, a + math.pi * 0.5, 0.68, 0.058, 0.058, "GalvSteelDE", top_only=False)


def add_playground_pocket(scene, cx, cz, yaw_deg=0.0):
    """Compact DOP20-style residential courtyard playground: timber-framed sandbox,
    toddler swing set (2 swings) and small timber play deck with pitched roof -- fully grounded."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    def pt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)
    ys = []
    for u in (-3.2, 0.0, 3.2):
        for v in (-2.6, 0.0, 2.6):
            px, pz = pt(u, v)
            ys.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
    gy = min(ys) - 0.04
    # 1) Timber-framed sandbox (2.4 m x 2.4 m) at local (-1.2, +0.3)
    sb_x, sb_z = pt(-1.2, 0.3)
    sb_y = float(scene.fsb.surface_y(sb_x, sb_z, mode="max_ground"))
    # sand fill slab (flush +0.10 m above base at interior)
    add_oriented_box(scene, sb_x, sb_y + 0.06, sb_z, a, 2.15, 2.15, 0.16, "SandstoneBuffDE")
    for du, dv, lx, lz in ((0, -1.15, 2.5, 0.18), (0, 1.15, 2.5, 0.18), (-1.15, 0, 0.18, 2.5), (1.15, 0, 0.18, 2.5)):
        px, pz = pt(-1.2 + du, 0.3 + dv)
        add_oriented_box(scene, px, sb_y + 0.14, pz, a, lx, lz, 0.32, "TimberPergolaDE")
    # 2) Timber swing frame (two A-frame legs + top beam + 2 suspended swings) at local (+1.4, -0.2)
    sw_u, sw_v = 1.4, -0.2
    sx_, sz_ = pt(sw_u, sw_v)
    sy_ = float(scene.fsb.surface_y(sx_, sz_, mode="max_ground"))
    for su in (-1.35, 1.35):
        for sv in (-0.85, 0.85):
            px, pz = pt(sw_u + su, sw_v + sv)
            add_oriented_box(scene, px, sy_ + 1.05, pz, a, 0.11, 0.11, 2.15, "TimberPergolaDE")
    add_oriented_box(scene, sx_, sy_ + 2.10, sz_, a, 3.05, 0.12, 0.14, "TimberPergolaDE")
    for du in (-0.58, 0.58):
        for sgn in (-1.0, 1.0):
            px, pz = pt(sw_u + du + sgn * 0.20, sw_v)
            add_oriented_box(scene, px, sy_ + 1.28, pz, a, 0.025, 0.025, 1.62, "DarkMetalFrameDE")
        p_sx, p_sz = pt(sw_u + du, sw_v)
        add_oriented_box(scene, p_sx, sy_ + 0.52, p_sz, a, 0.48, 0.22, 0.06, "TerracottaDE")
    # 3) Small timber play deck with teal-steel pitched canopy at local (+0.1, +1.55)
    pk_x, pk_z = pt(0.1, 1.55)
    pk_y = float(scene.fsb.surface_y(pk_x, pk_z, mode="max_ground"))
    for du, dv in ((-0.75, -0.75), (0.75, -0.75), (0.75, 0.75), (-0.75, 0.75)):
        px, pz = pt(0.1 + du, 1.55 + dv)
        add_oriented_box(scene, px, pk_y + 0.72, pz, a, 0.12, 0.12, 1.55, "TimberPergolaDE")
    add_oriented_box(scene, pk_x, pk_y + 1.42, pk_z, a, 1.95, 1.95, 0.12, "TealSteelDE")
    add_oriented_box(scene, pk_x, pk_y + 0.38, pk_z, a, 1.45, 1.45, 0.10, "TimberPergolaDE")
    # safety perimeter timber edging posts (grounded)
    for u, v in ((-2.4, -2.0), (-2.4, 2.0), (2.4, -2.0), (2.4, 2.0)):
        px, pz = pt(u, v)
        py_ = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        add_oriented_box(scene, px, py_ + 0.36, pz, a, 0.12, 0.12, 0.72, "TimberPergolaDE")


def add_playground_play_furniture(scene, cx, cz, yaw_deg=0.0):
    """Cycle 7: toddler slide, spring-rider and 2 shade lite-benches around a DOP20 play pocket.
    Local pocket frame: u along yaw, v across (+v behind pocket center); slide at (-1.2, -1.6),
    spring-rider at (1.8, 1.40), benches at (-3.6, 0.5) and (4.0, 0.5) facing inward."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    # --- 1) Toddler slide (low teal-steel platform, 4 posts, 2 ladder rungs, angled slide chute) ---
    sl_x, sl_z = pt(-1.24, -1.59)
    sl_ys = [float(scene.fsb.surface_y(pt(u, v)[0], pt(u, v)[1], mode="max_ground"))
             for u in (-2.38, -1.8, -1.24, -0.68, -0.10) for v in (-1.94, -1.59, -1.24)]
    sy = min(sl_ys) - 0.03
    for du in (-0.44, 0.44):
        for dv in (-0.28, 0.28):
            px_, pz_ = pt(-1.24 + du, -1.59 + dv)
            add_oriented_box(scene, px_, sy + 0.68, pz_, a, 0.085, 0.085, 1.42, "TealSteelDE")
    add_oriented_box(scene, sl_x, sy + 1.02, sl_z, a, 1.05, 0.72, 0.10, "TealSteelDE")      # play platform
    add_oriented_box(scene, sl_x, sy + 0.64, sl_z, a, 0.95, 0.62, 0.58, "TimberPergolaDE")  # timber guard skirt
    # platform guard rails (upper two sides)
    for dv in (-0.34, 0.34):
        gx_, gz_ = pt(-1.24, -1.59 + dv)
        add_oriented_box(scene, gx_, sy + 1.34, gz_, a, 1.02, 0.05, 0.06, "TealSteelDE")
    gx_, gz_ = pt(-1.70, -1.59)
    add_oriented_box(scene, gx_, sy + 1.34, gz_, a, 0.06, 0.70, 0.06, "TealSteelDE")
    # ladder on +u side (3 rungs between two stiles)
    for dv in (-0.20, 0.20):
        lx_, lz_ = pt(-0.62, -1.59 + dv)
        add_oriented_box(scene, lx_, sy + 0.54, lz_, a + math.pi * 0.5, 1.12, 0.055, 0.055, "GalvSteelDE")
    for rk in range(3):
        rx_, rz_ = pt(-0.60 - rk * 0.20, -1.59)
        add_oriented_box(scene, rx_, sy + 0.32 + rk * 0.28, rz_, a + math.pi * 0.5, 0.44, 0.045, 0.045, "GalvSteelDE")
    # slide chute sloping from platform down toward -u side (-v side exit), teal steel with side lips
    top_c = pt(-1.72, -1.59)
    bot_c = pt(-2.36, -1.59)
    y_top = sy + 1.08
    y_bot = sy + 0.34
    hw = 0.30
    nx_, nz_ = -sa, ca  # pocket v direction
    tl_ = scene.to_local(top_c[0] - nx_ * hw, y_top, top_c[1] - nz_ * hw)
    tr_ = scene.to_local(top_c[0] + nx_ * hw, y_top, top_c[1] + nz_ * hw)
    br_ = scene.to_local(bot_c[0] + nx_ * hw, y_bot, bot_c[1] + nz_ * hw)
    bl_ = scene.to_local(bot_c[0] - nx_ * hw, y_bot, bot_c[1] - nz_ * hw)
    scene.mesh.add_quad_auto_uv(tl_, tr_, br_, bl_, "TealSteelDE")
    # chute raised side lips (doubleSided sheets visible both sides)
    for sgn_ in (-1.0, 1.0):
        l0 = scene.to_local(top_c[0] + nx_ * hw * sgn_, y_top, top_c[1] + nz_ * hw * sgn_)
        l1 = scene.to_local(bot_c[0] + nx_ * hw * sgn_, y_bot, bot_c[1] + nz_ * hw * sgn_)
        l2 = scene.to_local(bot_c[0] + nx_ * hw * sgn_, y_bot + 0.13, bot_c[1] + nz_ * hw * sgn_)
        l3 = scene.to_local(top_c[0] + nx_ * hw * sgn_, y_top + 0.13, top_c[1] + nz_ * hw * sgn_)
        scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "GalvSteelDE")
    # chute support legs
    for du_ in (-2.26, -1.82):
        px_, pz_ = pt(du_, -1.59)
        add_oriented_box(scene, px_, sy + 0.36, pz_, a, 0.07, 0.65, 0.72, "TealSteelDE")

    # --- 2) Spring-rider (terracotta whale/rocket body on galv coil spring + concrete pad) ---
    sr_x, sr_z = pt(1.78, 1.40)
    srg = float(scene.fsb.surface_y(sr_x, sr_z, mode="max_ground")) - 0.02
    add_oriented_box(scene, sr_x, srg + 0.035, sr_z, a + 0.35, 0.56, 0.56, 0.07, "concrete_conc")
    add_oriented_box(scene, sr_x, srg + 0.20, sr_z, a, 0.10, 0.10, 0.30, "GalvSteelDE")       # coil spring
    add_oriented_box(scene, sr_x, srg + 0.175, sr_z, a, 0.22, 0.22, 0.04, "DarkMetalFrameDE")
    add_oriented_box(scene, sr_x, srg + 0.225, sr_z, a, 0.22, 0.22, 0.04, "DarkMetalFrameDE")
    add_oriented_box(scene, sr_x, srg + 0.42, sr_z, a, 0.78, 0.24, 0.25, "TerracottaDE")       # body
    add_oriented_box(scene, sr_x, srg + 0.58, sr_z, a, 0.56, 0.18, 0.14, "TealSteelDE")        # saddle
    hx_, hz_ = pt(1.78 + 0.36, 1.40)
    add_oriented_box(scene, hx_, srg + 0.47, hz_, a, 0.22, 0.20, 0.24, "TerracottaDE")          # head
    tx_, tz_ = pt(1.78, 1.40 + 0.22)
    add_oriented_box(scene, tx_, srg + 0.46, tz_, a, 0.055, 0.26, 0.055, "GalvSteelDE")        # handle bar
    for du_ in (-0.18, 0.20):
        fx_, fz_ = pt(1.78 + du_, 1.40 + 0.12)
        add_oriented_box(scene, fx_, srg + 0.32, fz_, a, 0.055, 0.055, 0.20, "GalvSteelDE")

    # --- 2b) Cycle 8: timber-slat picnic table with attached benches at pocket corner (+3.78, +2.70) ---
    pt_x, pt_z = pt(3.78, 2.70)
    try:
        add_picnic_table(scene, pt_x, pt_z, yaw_deg=yaw_deg + 90.0)
    except Exception:
        pass

    # --- 3) Two timber-slat shade benches flanking the pocket ---
    for bu, byaw_off in ((-3.60, 90.0), (4.00, -90.0)):
        bx_, bz_ = pt(bu, 0.50)
        by_ = _furniture_base(scene, bx_, bz_, r=0.75, max_relief=0.45)
        if by_ is not None and _is_clear_of_asphalt(scene, bx_, bz_, pad=0.35):
            try:
                add_lite_bench(scene, bx_, bz_, yaw_deg=yaw_deg + byaw_off, length=1.8, base_y=by_)
            except Exception:
                pass


def add_picnic_table(scene, cx, cz, yaw_deg=0.0):
    """Cycle 8: grounded timber-slat picnic table with attached benches on teal steel trestle frames
    (~145 tris). Local frame: table length across v, benches at local u = +-0.62."""
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def pt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    pts_y = []
    for du in (-0.92, 0.0, 0.92):
        for dv in (-0.84, 0.0, 0.84):
            px_, pz_ = pt(du, dv)
            pts_y.append(float(scene.fsb.surface_y(px_, pz_, mode="max_ground")))
    gy = min(pts_y) - 0.03
    # 2 concrete foot skids + 2 steel A-frame trestles
    for du in (-0.52, 0.52):
        px_, pz_ = pt(du, 0.0)
        add_oriented_box(scene, px_, gy + 0.07, pz_, a, 0.34, 1.62, 0.14, "concrete_conc")
        add_oriented_box(scene, px_, gy + 0.44, pz_, a, 0.11, 1.44, 0.10, "TealSteelDE")
        for dv in (-0.62, 0.62):
            lx_, lz_ = pt(du, dv)
            add_oriented_box(scene, lx_, gy + 0.42, lz_, a, 0.09, 0.09, 0.76, "TealSteelDE")
    # tabletop: 3 timber slats (top y = gy + 0.76) + 2 support rails
    for dv in (-0.25, 0.0, 0.25):
        tx_, tz_ = pt(0.0, dv)
        add_oriented_box(scene, tx_, gy + 0.75, tz_, a, 0.82, 0.22, 0.055, "TimberPergolaDE")
    # attached benches: 2 slats each side at y = gy + 0.46
    for sgn in (-1.0, 1.0):
        for dv in (0.48, 0.72):
            bx_, bz_ = pt(sgn * 0.64, dv - 0.60)
            # bench slats run along v (dv is across bench width 0.24 each; offset centered at v=0)
            bx_, bz_ = pt(sgn * 0.64, 0.0)
            ox_, oz_ = pt(sgn * 0.64, -0.13 if dv < 0.6 else 0.13)
            add_oriented_box(scene, ox_, gy + 0.45, oz_, a, 0.23, 1.42, 0.05, "TimberPergolaDE")
        # bench support bracket arms
        for du_ in (-0.52, 0.52):
            ax_, az_ = pt(sgn * 0.50, 0.0)
            add_oriented_box(scene, ax_, gy + 0.40, az_, a, 0.46, 0.09, 0.07, "TealSteelDE")
    try:
        if hasattr(scene, "prop_anchors"):
            scene.prop_anchors.append({
                "kind": "picnic_table", "pos_xz": (round(cx, 2), round(cz, 2)),
                "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3),
                "bottom_y": round(gy, 3), "embed_m": 0.0, "local_base_z": 0.0,
            })
        scene.register_collision_box(
            f"{scene.name}_picnic_table_{len(scene.collision_boxes) + 1:02d}",
            "picnic_table", cx, cz, 1.85, 1.80, float(yaw_deg), gy, 0.80,
        )
    except Exception:
        pass
    return gy


def add_roof_dormer(scene, bh, footprint, idx=0, wall_mat="plaster_cream_de", roof_mat="roof_slate_de"):
    """Gable-roof dormer clamped strictly inside the roof slope (no asphalt overhang)."""
    try:
        met = kbk.oriented_rect_from_poly(footprint)[1]
    except Exception:
        return False
    cx, cz = float(met["cx"]), float(met["cz"])
    L, W = float(met["length"]), float(met["width"])
    yaw = float(met["yaw_rad"])
    if W < 4.8 or L < 6.0:
        return False
    side_v = 1.0 if (idx % 3 != 0) else -1.0
    v_off = side_v * (W * 0.19)
    u_off = (L * 0.16) * (1.0 if (idx % 2 == 0) else -1.0)
    ca, sa = math.cos(yaw), math.sin(yaw)
    px = cx + u_off * ca - v_off * sa
    pz = cz + u_off * sa + v_off * ca
    # roof surface height at v_off (linear between eave and ridge)
    frac_up = 1.0 - abs(v_off) / (W * 0.5 + 0.32)
    frac_up = max(0.18, min(0.80, frac_up))
    y_base = bh.eave_y + bh.roof_h * frac_up * 0.72
    dh = max(0.75, bh.roof_h * 0.46)
    # dormer body + hipped cap
    add_oriented_box(scene, px, y_base + dh * 0.5, pz, yaw, 1.35, 1.15, dh, wall_mat)
    add_oriented_box(scene, px, y_base + dh + 0.07, pz, yaw, 1.55, 1.32, 0.14, roof_mat, top_only=False)
    # front window facing outward (+v rotated face)
    nx, nz = -sa * side_v, ca * side_v
    tx, tz = ca, sa
    wx_ = px + nx * 0.60
    wz_ = pz + nz * 0.60
    yw0 = y_base + 0.20
    yw1 = y_base + dh - 0.14
    half_w = 0.42
    p0 = (wx_ - tx * half_w, yw0, wz_ - tz * half_w)
    p1 = (wx_ + tx * half_w, yw0, wz_ + tz * half_w)
    p2 = (wx_ + tx * half_w, yw1, wz_ + tz * half_w)
    p3 = (wx_ - tx * half_w, yw1, wz_ - tz * half_w)
    _quad_world_pts(scene, p0, p1, p2, p3, "THA7WindowAtlasDE")
    # slim frame surround slightly proud of the wall
    f0 = (p0[0] + nx * 0.02, p0[1] - 0.06, p0[2] + nz * 0.02)
    f1 = (p1[0] + nx * 0.02, p1[1] - 0.06, p1[2] + nz * 0.02)
    f2 = (p2[0] + nx * 0.02, p2[1] + 0.06, p2[2] + nz * 0.02)
    f3 = (p3[0] + nx * 0.02, p3[1] + 0.06, p3[2] + nz * 0.02)
    _quad_world_pts(scene, f0, f1, f2, f3, "WhiteFrameDE")
    return True


def _fences_for_block(scene, block_named, footprints, max_runs=3):
    """Front-yard timber/iron fence runs along named residential streets (validated dry strips)."""
    runs = 0
    for seg in block_named[:3]:
        if runs >= max_runs:
            break
        pts = seg["pts"] if isinstance(seg, dict) else seg
        if len(pts) < 2:
            continue
        # sample up to 4 stations along polyline
        for si in range(1, min(len(pts) - 1, 5)):
            if runs >= max_runs:
                break
            ax_, az_ = float(pts[si][0]), float(pts[si][1])
            bx_, bz_ = float(pts[si + 1][0]), float(pts[si + 1][1])
            dx, dz = bx_ - ax_, bz_ - az_
            Ls = math.hypot(dx, dz)
            if Ls < 7.0:
                continue
            tx, tz = dx / Ls, dz / Ls
            nx, nz = -tz, tx
            placed = False
            for side in (1.0, -1.0):
                for dist in (4.9, 5.8, 6.8, 7.8):
                    fcx = ax_ + dx * 0.5 + nx * side * dist
                    fcz = az_ + dz * 0.5 + nz * side * dist
                    if not (2210.0 <= fcx <= 3585.0 and -5640.0 <= fcz <= -4315.0):
                        continue
                    ok = True
                    gs = []
                    for kk in range(6):
                        uu = (kk / 5.0 - 0.5) * 3.9
                        qx = fcx + tx * uu
                        qz = fcz + tz * uu
                        if not _is_clear_of_asphalt(scene, qx, qz, pad=0.85):
                            ok = False
                            break
                        if not _is_clear_of_buildings(qx, qz, footprints, margin=0.95):
                            ok = False
                            break
                        gs.append(float(scene.fsb.surface_y(qx, qz, mode="max_ground")))
                    if not ok or (max(gs) - min(gs)) > 0.32:
                        continue
                    gy_f = min(gs) - 0.02
                    yaw_f = math.atan2(tz, tx)
                    rail_mat = "TimberPergolaDE" if (runs + 1) % 2 == 0 else "DarkMetalFrameDE"
                    # 3 posts + 2 rails
                    for pu in (-1.85, 0.0, 1.85):
                        px_ = fcx + tx * pu
                        pz_ = fcz + tz * pu
                        add_oriented_box(scene, px_, gy_f + 0.56, pz_, yaw_f,
                                         0.11 if rail_mat == "TimberPergolaDE" else 0.07,
                                         0.11 if rail_mat == "TimberPergolaDE" else 0.07,
                                         1.15, rail_mat)
                    for hy in (0.42, 1.00):
                        add_oriented_box(scene, fcx, gy_f + hy, fcz, yaw_f, 3.9, 0.055, 0.09, rail_mat)
                    runs += 1
                    placed = True
                    break
                if placed:
                    break
    return runs


def _place_curated_cars(scene, cars_list, max_cars=8):
    """Place validated compact parked cars from curated_cycle4.json (flush wheels)."""
    styles = ("sedan", "wagon", "van", "sedan")
    paints = ("CarSilverLiteDE", "CarWhiteLiteDE", "CarGraphiteLiteDE", "CarBlueLiteDE",
              "CarRedLiteDE", "CarSilverLiteDE", "CarGreenLiteDE", "CarWhiteLiteDE")
    placed = 0
    for ci, car in enumerate(cars_list):
        if placed >= max_cars:
            break
        cx, cz, yaw, gy, relief = float(car[0]), float(car[1]), float(car[2]), float(car[3]), float(car[4])
        # verify still clear of asphalt at 0.15 m pad
        bad = False
        ca_, sa_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for u in (-2.3, 0.0, 2.3):
            for v in (-0.95, 0.0, 0.95):
                qx = cx + u * ca_ - v * sa_
                qz = cz + u * sa_ + v * ca_
                for ox, oz in ((0.0, 0.0), (0.16, 0.0), (-0.16, 0.0), (0.0, 0.16), (0.0, -0.16)):
                    if scene.is_asphalt(qx + ox, qz + oz):
                        bad = True
                        break
                if bad:
                    break
            if bad:
                break
        if bad:
            continue
        if _budget(scene, 750) < 320:
            break
        add_parked_car_lite(scene, cx, cz, yaw, style=styles[(ci + placed) % len(styles)],
                            paint_mat=paints[(ci * 3 + placed) % len(paints)], yg_override=gy)
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Export (ZERO destructive decimation)
# ---------------------------------------------------------------------------

def export_scene(scene, out_glb, max_mib=2.20):
    for bld in scene.building_records:
        bld.flush_faces()
    # Patch species field so kbk registers mixed native tree species correctly
    for t in getattr(scene, "tree_instances", []) or []:
        g = str(t.get("glb", "tree_linden_lod1.glb"))
        sp = g.replace("tree_", "").replace("_lod1.glb", "")
        if sp in ("linden", "oak", "birch", "conifer", "broadleaf", "spruce"):
            t["species"] = sp
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    # NO decimation: preserve crisp facade geometry & sculpted documenta urbana detail
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((76, 448), (70, 384), (64, 320), (58, 288), (52, 256), (46, 224), (40, 192), (34, 160)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f/1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    rep = {
        "ok": True,
        "size_mib": round(os.path.getsize(out_glb) / (1024 * 1024), 4),
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": list(getattr(scene, "tree_instances", []) or []),
        "masks": [],
        "road_hits": [],
        "errors": [],
    }
    return True, rep


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = gt["bbox"]
    tiles = sec["tiles"]
    all_blds = gt["buildings"]
    roads = gt["fsb"].get("roads", [])
    stops = gt["fsb"].get("stops", {})
    benches = gt["osm"].get("benches", [])
    osm_streets = gt["osm"].get("streets", [])
    osm_stops = gt["osm"].get("transit_stops", [])

    # Keep all non-skip buildings >= 24 m2 (full LoD2 + OSM coverage)
    kept = []
    for b in all_blds:
        if (b.get("building_type") or "").lower() in SKIP_TYPES:
            continue
        if float(b.get("area_m2") or 0.0) < 24.0:
            continue
        kept.append(b)
    print(f"[KS-061] candidate buildings kept: {len(kept)} / {len(all_blds)}", flush=True)

    def assign_key(b):
        cx, cz = float(b["cx"]), float(b["cz"])
        for k, cfg in BLOCKS.items():
            d = cfg["domain"]
            if d[0] <= cx < d[1] and d[2] <= cz < d[3]:
                return k
        return min(BLOCKS.keys(), key=lambda k: (BLOCKS[k]["anchor"][0] - cx) ** 2 + (BLOCKS[k]["anchor"][1] - cz) ** 2)

    groups = {k: [] for k in BLOCKS}
    for b in kept:
        groups[assign_key(b)].append(b)

    def _prio(b):
        nm = (b.get("name") or b.get("shop_name") or "")
        btype = (b.get("building_type") or "").lower()
        is_comm = 1 if btype in ("church", "school", "kindergarten", "commercial", "retail", "government") else 0
        is_doc_hero = 1 if (float(b.get("height_m") or 0) >= 20.0 or btype == "terrace") else 0
        return (1 if nm else 0, is_comm, is_doc_hero, float(b.get("height_m") or 0.0), float(b.get("area_m2") or 0.0))

    for k in BLOCKS:
        groups[k].sort(key=_prio, reverse=True)

    # Named OSM roads for streetscape enrichment
    named_road_geoms = {}
    for st in osm_streets:
        nm = st.get("name") or ""
        if any(k in nm for k in ("Leuschner", "Heiligenberg", "Rhönstra", "Rhönplatz", "Süsterfeld", "Helleböhn")):
            g = st.get("geometry_world") or []
            in_s = [(float(p[0]), float(p[-1])) for p in g if 2200.0 <= float(p[0]) <= 3600.0 and -5650.0 <= float(p[-1]) <= -4300.0]
            if len(in_s) >= 2:
                named_road_geoms.setdefault(nm, []).append(in_s)

    def _roads_in_block(domain):
        x0, x1, z0, z1 = domain
        out = []
        for nm, segs in named_road_geoms.items():
            for seg in segs:
                s2 = [p for p in seg if x0 - 2 <= p[0] <= x1 + 2 and z0 - 2 <= p[1] <= z1 + 2]
                if len(s2) >= 2:
                    out.append(s2)
        return out

    # Shelters requested from real OSM stops with shelter=yes
    shelters_by_block = {k: [] for k in BLOCKS}
    for st in osm_stops:
        if str((st.get("tags") or {}).get("shelter", "")).lower() != "yes":
            continue
        wx, wz = float(st.get("wx") or 0.0), float(st.get("wz") or 0.0)
        if not (2200.0 <= wx <= 3600.0 and -5650.0 <= wz <= -4300.0):
            continue
        k = assign_key({"cx": wx, "cz": wz})
        # limit max 2 shelters per block
        if len(shelters_by_block[k]) < 2:
            shelters_by_block[k].append((wx, wz))

    # Cycle 4 curated street-level data (validated off-asphalt sidewalks, crossings, cars, masts, live-asphalt tram centerline)
    cur4_path = os.path.join(BUILD_DIR, "curated_cycle4.json")
    cur3_path = os.path.join(BUILD_DIR, "curated_cycle3.json")
    cur4 = {}
    for cpath in (cur4_path, cur3_path):
        if os.path.exists(cpath):
            try:
                cur4 = json.load(open(cpath, "r", encoding="utf-8"))
                break
            except Exception as exc:
                print(f"[KS-061] curated json warn ({cpath}): {exc}", flush=True)
    if not cur4:
        cur4 = {}
    tram_rails = (gt.get("fsb") or {}).get("tram_rails") or []

    scene_specs = []
    summary = {}

    for bi, (key, cfg) in enumerate(BLOCKS.items()):
        if PROBE_ONLY and key not in PROBE_ONLY.split(","):
            continue
        sc = MapScene(name=key, tiles=tiles, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        register_extra_mats(sc)
        blds = groups[key]
        theme = cfg["theme"]
        x0, x1, z0, z1 = cfg["domain"]
        print(f"[KS-061] {key}: building {len(blds)} buildings...", flush=True)

        footprints = []
        placed_blds = 0
        church_bld = None
        # Adaptive density reserve: keep ~4500 tris for streetscape/trees/furniture
        n_b = max(1, len(blds))
        for idx, bld in enumerate(blds):
            nm = (bld.get("name") or "").strip()
            btype = (bld.get("building_type") or "").lower()
            if nm == "Dreifaltigkeitskirche":
                church_bld = bld
                footprints.append((float(bld["cx"]), float(bld["cz"]), 16.0))
                continue
            if bld["id"] == CHURCH_ANNEX_ID:
                footprints.append((CHURCH_TOWER_XZ[0], CHURCH_TOWER_XZ[1], 3.2))
                footprints.append((CHURCH_PORCH_XZ[0], CHURCH_PORCH_XZ[1], 2.8))
                continue
            # Reserve extra tris on dense/tram blocks so every block gets 5-8 parked cars + tram trackbed + shelters.
            # blk6 also builds the ~9,200-tri Dreifaltigkeitskirche hero AFTER the building loop, so its shell reserve is higher.
            if key == "ks061_blk6_hellboehn_ch":
                res_bld = 19000
            elif key == "ks061_blk4_mid_n":
                res_bld = 10600
            elif key in ("ks061_blk3_mid_s", "ks061_blk7_doc_urbana_s"):
                res_bld = 9000
            else:
                res_bld = 8000
            rem = _budget(sc, res_bld)
            ultra_light = False
            if rem <= 500:
                # already at shell budget; emit minimal 4-sided shell + roof + plinth preserving full footprint & car budget
                dens = "low"
                ultra_light = True
            else:
                frac = rem / max(900.0, float(TRI_TARGET_MAX - res_bld))
                # high for first 35% of budget, medium in middle, low for dense tail
                if frac > 0.58 and idx < n_b * 0.45:
                    dens = "high"
                elif frac > 0.24:
                    dens = "medium"
                else:
                    dens = "low"
            bh = add_cycle2_building(sc, bld, bbox, idx, theme, footprints, density=dens, ultra_light=ultra_light)
            if bh is not None:
                placed_blds += 1
            r = math.sqrt(max(float(bld.get("area_m2") or 9.0), 9.0) / math.pi)
            footprints.append((float(bld["cx"]), float(bld["cz"]), r))

        if church_bld is not None:
            add_dreifaltigkeitskirche(sc, church_bld, placed_footprints=footprints)
            placed_blds += 1
            print(f"[{key}] Dreifaltigkeitskirche nave + campanile + churchyard built (tris={sc.mesh.triangle_count()})", flush=True)
        print(f"[{key}] tris after buildings/church: {sc.mesh.triangle_count()}", flush=True)

        # --- Street-level enrichment ---
        # 1) Bus shelters at real OSM stops (Cycle 5: prefer curated curbside oriented placements)
        shelters_placed = 0
        cur_shelters = (cur4.get("shelters") or {}).get(key, [])
        if cur_shelters:
            for sh in cur_shelters:
                res = place_bus_shelter(
                    sc, (float(sh["x"]), float(sh["z"])), footprints,
                    yaw=float(sh.get("yaw", 0.0)), bays=int(sh.get("bays", 2)), exact_pos=True,
                )
                if res is not None:
                    shelters_placed += 1
                else:
                    sx0, sz0 = float(sh["x"]), float(sh["z"])
                    if place_bus_shelter(sc, (sx0, sz0), footprints, yaw=0.0, bays=2) is not None:
                        shelters_placed += 1
                    else:
                        place_furniture_item(sc, "pylon", sx0, sz0, footprints)
        else:
            for (sx, sz) in shelters_by_block[key]:
                res = place_bus_shelter(sc, (sx, sz), footprints, yaw=0.0, bays=2)
                if res is not None:
                    shelters_placed += 1
                else:
                    place_furniture_item(sc, "pylon", sx, sz, footprints)
        # NVV stop pylons at FSB poles inside block
        for pl in stops.get("poles", []):
            px, pz = float(pl.get("x", 0.0)), float(pl.get("z", 0.0))
            if (x0 + 4) <= px <= (x1 - 4) and (z0 + 4) <= pz <= (z1 - 4):
                if _budget(sc, 1500) > 450:
                    place_furniture_item(sc, "pylon", px, pz, footprints)

        # 2) Curbs + lamps on main roads
        _curbs_for_block(sc, cfg, roads)

        # 2b) Cycle 4: break-jointed adaptive beveled granite curb + paver sidewalk aprons (curated, audit-verified)
        sw_ok = 0
        for sw_run in (cur4.get("sidewalks") or {}).get(key, []):
            if _budget(sc, 1800) < 260:
                break
            try:
                raw_pts = [(float(p[0]), float(p[1])) for p in sw_run["pts"]]
                # densify to <= 0.45 m station spacing so audit 1 m-bin curb profile stays smooth
                dense_pts = [raw_pts[0]]
                for p in raw_pts[1:]:
                    lx_, lz_ = dense_pts[-1]
                    seg = math.hypot(p[0] - lx_, p[1] - lz_)
                    nsub_ = max(1, int(round(seg / 0.45)))
                    for kk in range(1, nsub_ + 1):
                        tt = kk / float(nsub_)
                        dense_pts.append((round(lx_ + (p[0] - lx_) * tt, 2),
                                          round(lz_ + (p[1] - lz_) * tt, 2)))
                sc.add_sidewalk(
                    dense_pts,
                    side=int(sw_run["side"]), width=2.1, curb_h=0.12,
                    paver="concrete_block_de", sett_gutter=0.0,
                    curb_style="granite_de", guard_asphalt=True,
                )
                sw_ok += 1
            except Exception as exc:
                print(f"[{key}] sidewalk warn: {exc}", flush=True)

        # 2c) Cycle 3/4: crisp flush RM_ZebraWhiteDE pedestrian crossings at OSM crossings
        cw_ok = 0
        for cw in (cur4.get("crosswalks") or {}).get(key, []):
            try:
                cw_ok += add_crosswalk_rm_de(sc, cw["p0"], cw["p1"], width=3.0)
            except Exception as exc:
                print(f"[{key}] crosswalk warn: {exc}", flush=True)

        # 2d) Cycle 4: tram corridor snapped strictly onto live GM_ASPHALT centerline
        tr_rail, tr_bed, tr_mast = (0, 0, 0)
        if key in ("ks061_blk3_mid_s", "ks061_blk6_hellboehn_ch", "ks061_blk7_doc_urbana_s"):
            tr_rail, tr_bed, tr_mast = add_tram_corridor(
                sc, cfg, tram_rails,
                (cur4.get("masts") or {}).get(key, []),
                centerline=cur4.get("tram_centerline"),
            )
            print(f"[{key}] tram corridor: rails={tr_rail} bed={tr_bed} masts={tr_mast}", flush=True)

        # 2e) Cycle 4: place grounded parked cars early (right after tram/sidewalks) so every block gets 5-8 cars
        print(f"[{key}] tris before cars: {sc.mesh.triangle_count()} (budget w/750 reserve={_budget(sc, 750)})", flush=True)
        cars_ok = _place_curated_cars(sc, (cur4.get("cars") or {}).get(key, []), max_cars=8)
        print(f"[{key}] parked cars placed: {cars_ok} (tris={sc.mesh.triangle_count()})", flush=True)

        # 5b) Cycle 8: sidewalk litter bins, pedestrian Pilzleuchte lamps, porch/hedge variation & extra native trees
        ped_furn = {
            "ks061_blk1_susterfeld_w": [
                ("litter_bin", 2497.2, -4992.0, 90.0), ("lamp", 2484.5, -5004.0, 0.0),
            ],
            "ks061_blk2_susterfeld_e": [
                ("litter_bin", 2938.0, -5049.5, 90.0), ("litter_bin", 2936.6, -5057.5, 0.0),
                ("lamp", 2934.5, -5060.0, 0.0), ("lamp", 2889.5, -4957.0, 0.0),
                ("lamp", 2929.5, -5064.5, 0.0),
            ],
            "ks061_blk3_mid_s": [
                ("litter_bin", 3243.2, -5482.0, 90.0), ("litter_bin", 3254.8, -5519.2, 0.0),
                ("lamp", 3242.5, -5478.0, 0.0), ("lamp", 3258.0, -5514.0, 0.0),
            ],
            "ks061_blk5_hellboehn_s": [
                ("litter_bin", 3393.2, -5562.0, 90.0), ("litter_bin", 3463.2, -5569.2, 0.0),
                ("lamp", 3392.5, -5558.0, 0.0), ("lamp", 3466.5, -5564.0, 0.0),
            ],
        }
        for fkind, fwx, fwz, fyaw in ped_furn.get(key, []):
            if _budget(sc, 250) < 150:
                break
            if _is_clear_of_asphalt(sc, fwx, fwz, pad=0.50) and _is_clear_of_buildings(fwx, fwz, footprints, margin=1.6):
                try:
                    if fkind == "litter_bin":
                        add_litter_bin(sc, fwx, fwz, yaw_deg=fyaw)
                    else:
                        add_pilz_lamp(sc, fwx, fwz)
                except Exception as exc:
                    print(f"[{key}] ped {fkind} warn: {exc}", flush=True)
        # extra curb-line mixed tree spots (validated off-asphalt, >= 8 m from existing trees)
        curb_trees_by_block = {
            "ks061_blk2_susterfeld_e": ((2750.0, -4934.0, "linden"), (2744.0, -4892.0, "conifer"), (2762.0, -4952.0, "birch")),
            "ks061_blk5_hellboehn_s": ((3314.0, -5440.0, "conifer"), (3360.0, -5640.0, "conifer"),
                                       (3480.0, -5560.0, "birch"), (3320.0, -5480.0, "birch"),
                                       (3440.0, -5480.0, "conifer"), (3314.0, -5402.0, "linden")),
        }
        for ti_e, (tx_e, tz_e, sp_e) in enumerate(curb_trees_by_block.get(key, ())):
            if _is_clear_of_asphalt(sc, tx_e, tz_e, pad=2.4) and _is_clear_of_buildings(tx_e, tz_e, footprints, margin=5.0):
                sc.add_tree((tx_e, tz_e), species=sp_e, scale=round(0.96 + 0.07 * (ti_e % 3), 2), yaw_deg=round(41.0 * ti_e, 1))


        # 3) Hedges/lamps/signs along real named roads (Leuschnerstr., Heiligenbergstr., etc.)
        block_named = _roads_in_block(cfg["domain"])
        sign_default = ["Z274-30", "Z205", "Z350"] if theme == "documenta" else ["Z205", "Z274-30", "Z215"]
        for si_r, seg in enumerate(block_named[:3]):
            place_road_streetscape(sc, seg, footprints,
                                   max_hedges=5 if si_r == 0 else 3,
                                   max_lamps=8,
                                   sign_codes=[sign_default[(si_r + j) % len(sign_default)] for j in range(2)])
        # Extra hedges in residential blocks along open spaces
        if theme != "documenta" or key in ("ks061_blk3_mid_s", "ks061_blk4_mid_n"):
            for hi in range(6):
                if _budget(sc, 1200) < 450:
                    break
                ang = (hi * 61 + bi * 23) % 360
                rad = 40 + (hi * 17) % 90
                cx_h = cfg["anchor"][0] + rad * math.cos(math.radians(ang))
                cz_h = cfg["anchor"][1] + rad * math.sin(math.radians(ang))
                if (x0 + 8) <= cx_h <= (x1 - 8) and (z0 + 8) <= cz_h <= (z1 - 8):
                    place_furniture_item(sc, "hedge", cx_h, cz_h, footprints)

        # 4) District furniture & anchors
        anchors = []
        if key == "ks061_blk7_doc_urbana_s":
            anchors = [
                ("planter", 3528.0, -4724.0), ("planter", 3536.0, -4758.0),
                ("planter", 3512.0, -4740.0), ("recycling", 3530.0, -4718.0),
                ("postbox", 3508.0, -4728.0), ("bench", 3520.0, -4718.0),
                ("bollard", 3506.0, -4732.0), ("bollard", 3510.0, -4750.0),
                ("bench", 3546.0, -4800.0),
                ("bench", 3552.0, -4778.0), ("planter", 3564.0, -4758.0), ("planter", 3540.0, -4742.0),
            ]
        elif key == "ks061_blk4_mid_n":
            anchors = [
                ("planter", 3094.0, -4592.0), ("planter", 3128.0, -4540.0),
                ("planter", 3190.0, -4548.0), ("postbox", 3108.0, -4556.0),
                ("bench", 3140.0, -4552.0), ("bollard", 3100.0, -4570.0),
                ("recycling", 3148.0, -4524.0), ("bench", 3168.0, -4584.0),
            ]
        elif key == "ks061_blk3_mid_s":
            anchors = [
                ("bench", 3238.0, -5482.0), ("planter", 3254.0, -5518.0), ("bench", 3222.0, -5478.0),
            ]
        elif key == "ks061_blk5_hellboehn_s":
            anchors = [
                ("bench", 3388.0, -5562.0), ("planter", 3462.0, -5568.0),
            ]
        elif key == "ks061_blk6_hellboehn_ch":
            anchors = [
                ("planter", 3424.0, -5072.0), ("bench", 3432.0, -5072.0),
                ("bollard", 3419.0, -5077.5), ("bollard", 3424.2, -5075.2),
                ("postbox", 3396.0, -5118.0),
                ("planter", 3437.2, -5077.5), ("bench", 3445.5, -5076.8),
            ]
        elif key == "ks061_blk8_doc_urbana_n":
            anchors = [
                ("bench", 3472.0, -4342.0), ("planter", 3510.0, -4404.0),
                ("bench", 3520.0, -4440.0), ("planter", 3466.0, -4380.0),
                ("bollard", 3494.0, -4384.0), ("postbox", 3524.0, -4352.0),
                ("bench", 3492.0, -4340.0), ("planter", 3440.0, -4384.0),
            ]
        elif key == "ks061_blk1_susterfeld_w":
            anchors = [
                ("bench", 2492.0, -4992.0), ("planter", 2486.0, -5000.0),
                ("bench", 2504.0, -5002.0), ("planter", 2530.0, -5024.0),
                ("bollard", 2518.0, -5012.0), ("postbox", 2544.0, -5036.0),
            ]
        elif key == "ks061_blk2_susterfeld_e":
            anchors = [
                ("bench", 2942.0, -5048.0), ("planter", 2936.0, -5056.0),
                ("planter", 2882.0, -4952.0), ("bench", 2890.0, -4964.0),
                ("bollard", 2924.0, -5012.0), ("postbox", 2952.0, -5072.0),
            ]
        else:
            ax0, az0 = cfg["anchor"]
            anchors = [
                ("planter", ax0 + 12.0, az0 + 8.0),
                ("bench", ax0 - 14.0, az0 + 10.0),
                ("bollard", ax0 + 6.0, az0 - 12.0),
                ("postbox", ax0 - 10.0, az0 - 8.0),
                ("planter", ax0 - 24.0, az0 - 18.0),
                ("bollard", ax0 + 18.0, az0 + 14.0),
            ]
        for kind, ax, az in anchors:
            if not ((x0 + 6) <= ax <= (x1 - 6) and (z0 + 6) <= az <= (z1 - 6)):
                continue
            if _budget(sc, 800) < 420:
                break
            place_furniture_item(sc, kind, ax, az, footprints)

        # OSM benches inside block (up to 3)
        b_added = 0
        for bn in benches:
            if b_added >= 3 or _budget(sc, 700) < 700:
                break
            bx, bz = float(bn.get("wx", 0.0)), float(bn.get("wz", 0.0))
            if (x0 + 6) <= bx <= (x1 - 6) and (z0 + 6) <= bz <= (z1 - 6):
                if place_furniture_item(sc, "bench", bx, bz, footprints):
                    b_added += 1

        # 5) Native trees (mixed species: linden, oak, birch, conifer)
        t_cnt = 34 if theme == "documenta" else 32
        _scatter_trees(sc, footprints, t_cnt, cfg["domain"], seed=6200 + bi * 41)
        # Cycle 6/7: enrich Suesterfeld & Helleboehn with extra native conifer/birch clusters
        if key == "ks061_blk1_susterfeld_w":
            for ti_e, (tx_e, tz_e, sp_e) in enumerate((
                (2214.0, -5600.0, "conifer"),
                (2214.0, -5584.0, "birch"),
                (2214.0, -5568.0, "conifer"),
                (2214.0, -5552.0, "conifer"),
            )):
                if _is_clear_of_asphalt(sc, tx_e, tz_e, pad=2.4) and _is_clear_of_buildings(tx_e, tz_e, footprints, margin=5.0):
                    sc.add_tree((tx_e, tz_e), species=sp_e, scale=round(0.95 + 0.08 * (ti_e % 3), 2), yaw_deg=round(25.0 * ti_e, 1))
        extra_trees_by_block = {
            "ks061_blk2_susterfeld_e": (
                (2746.0, -5610.0, "conifer"), (2746.0, -5584.0, "birch"),
                (2746.0, -5556.0, "conifer"), (2748.0, -5240.0, "birch"), (2760.0, -5598.0, "birch"),
            ),
            "ks061_blk5_hellboehn_s": (
                (3316.0, -5554.0, "conifer"), (3316.0, -5502.0, "birch"),
                (3356.0, -5502.0, "conifer"), (3336.0, -5632.0, "birch"), (3356.0, -5606.0, "birch"),
            ),
        }
        for ti_e, (tx_e, tz_e, sp_e) in enumerate(extra_trees_by_block.get(key, ())):
            if _is_clear_of_asphalt(sc, tx_e, tz_e, pad=2.4) and _is_clear_of_buildings(tx_e, tz_e, footprints, margin=5.0):
                sc.add_tree((tx_e, tz_e), species=sp_e, scale=round(0.98 + 0.08 * (ti_e % 3), 2), yaw_deg=round(37.0 * ti_e, 1))

        # 6) Cycle 4/5/6/7: bike racks, courtyard playgrounds (+ slide/spring-rider/benches), fences, bridges
        bike_hoops_by_block = {
            "ks061_blk7_doc_urbana_s": [(3511.0, -4748.0, 90.0), (3314.0, -4934.0, 90.0)],
            "ks061_blk4_mid_n": [(3014.0, -4736.0, 90.0)],
            "ks061_blk8_doc_urbana_n": [(3314.0, -4594.0, 90.0)],
            "ks061_blk2_susterfeld_e": [(2936.0, -5070.0, 90.0), (2870.0, -4964.0, 90.0)],
            "ks061_blk5_hellboehn_s": [(3396.0, -5552.0, 90.0), (3478.0, -5586.0, 90.0),
                                       (3330.5, -5521.5, 90.0), (3480.0, -5520.0, 90.0)],
        }
        for (bhx, bhz, bhyaw) in bike_hoops_by_block.get(key, []):
            try:
                add_bike_rack_hoops(sc, bhx, bhz, yaw_deg=bhyaw, hoops=5, spacing=0.72)
            except Exception as exc:
                print(f"[{key}] bike rack warn: {exc}", flush=True)
        playground_by_block = {
            "ks061_blk4_mid_n": (3016.0, -4724.0, 15.0),
            "ks061_blk7_doc_urbana_s": (3316.0, -4974.0, 20.0),
            "ks061_blk8_doc_urbana_n": (3316.0, -4574.0, -15.0),
        }
        if key in playground_by_block:
            pgx, pgz, pgyaw = playground_by_block[key]
            try:
                add_playground_pocket(sc, pgx, pgz, yaw_deg=pgyaw)
                add_playground_play_furniture(sc, pgx, pgz, yaw_deg=pgyaw)
            except Exception as exc:
                print(f"[{key}] playground warn: {exc}", flush=True)
        if theme != "documenta":
            try:
                _fences_for_block(sc, block_named, footprints, max_runs=3)
            except Exception as exc:
                print(f"[{key}] fence warn: {exc}", flush=True)
        if key == "ks061_blk8_doc_urbana_n":
            # 1982 documenta urbana elevated pedestrian deck bridges between stepped slabs
            br_ok = 0
            for (pA, pB, dy_deck, st_br) in (
                ((3448.76, -4594.43), (3443.74, -4609.88), 7.8, 0),
                ((3357.28, -4566.32), (3365.08, -4551.73), 7.6, 1),
            ):
                gA = float(sc.fsb.surface_y(pA[0], pA[1], mode="max_ground"))
                gB = float(sc.fsb.surface_y(pB[0], pB[1], mode="max_ground"))
                if add_doc_deck_bridge(sc, pA, pB, 0.5 * (gA + gB) + dy_deck, width=2.1, style=st_br):
                    br_ok += 1
        if key == "ks061_blk4_mid_n":
            gA = float(sc.fsb.surface_y(3217.8, -4423.7, mode="max_ground"))
            gB = float(sc.fsb.surface_y(3223.5, -4413.6, mode="max_ground"))
            add_doc_deck_bridge(sc, (3217.8, -4423.7), (3223.5, -4413.6), 0.5 * (gA + gB) + 7.4, width=2.1, style=0)

        glb_path = os.path.join(PROBE_DIR if PROBE_ONLY else LANDMARK_OUT, f"{key}.glb")
        if PROBE_ONLY:
            os.makedirs(PROBE_DIR, exist_ok=True)
        ok, rep = export_scene(sc, glb_path, max_mib=2.15)
        print(f"[{key}] ok={ok} size={rep['size_mib']:.2f} MiB blds={placed_blds}/{len(blds)} "
              f"shelters={shelters_placed} trees={len(rep.get('tree_instances', []))} tris={sc.mesh.triangle_count()}", flush=True)
        scene_specs.append({
            "scene": sc,
            "id": key,
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": cfg["masks"],
        })
        summary[key] = {
            "ok": ok, "size_mib": rep["size_mib"], "buildings_added": placed_blds,
            "buildings_total": len(blds), "shelters": shelters_placed,
            "trees": len(rep.get("tree_instances", [])), "tris": sc.mesh.triangle_count(),
            "tri_breakdown": {
                "granite_de": 0,
            },
        }

    # Atomic registration (masks strictly disjoint by construction, collision boxes attached)
    if PROBE_ONLY:
        print(f"[PROBE] blocks {PROBE_ONLY} exported to {PROBE_DIR}; skipping registration", flush=True)
        return
    res = kbk.register_sector_scenes(
        SECTOR_ID, scene_specs,
        supersedes=sec.get("existing_landmark_ids") or ["kassel_suesterfeld_hellboehn"],
    )
    print(f"[REGISTER] keys={list(res.keys()) if isinstance(res, dict) else res}", flush=True)
    with open(os.path.join(EXPORTS_DIR, "ks061_manifest.json"), "w") as f:
        json.dump({"blocks": summary}, f, indent=2)


if __name__ == "__main__":
    main()
