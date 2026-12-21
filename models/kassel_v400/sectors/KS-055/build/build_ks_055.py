#!/usr/bin/env python3
"""KS-055 -- Nord-Holland / Schillerstrasse (Tier 2) -- Cycle 14 Builder (6 balanced sub-block GLBs <= 2.15 MiB).

Sub-blocks:
  1. ks055_schiller_west        [6000..6256] x [-7860..-7480]
  2. ks055_nh_center_west       [6256..6344] x [-7860..-7480]   (Erzberger tram hub / west platform)
  3. ks055_nh_center_east       [6344..6472] x [-7860..-7480]   (Erzberger tram hub / east platform + ASB/Safran)
  4. ks055_schillertor_east     [6472..6700] x [-7860..-7480]
  5. ks055_nordstadtpark_mid    [6000..6700] x [-8062..-7860]
  6. ks055_south_mombach        [6000..6700] x [-8400..-8062]

Cycle 3 upgrades vs Cycle 2:
- Balanced 6-way split eliminates 2.196 MiB center cap; full Gruenderzeit ornament cadence (cornices,
  string courses, pilasters, pedimented window surrounds + sills/lintels, 3D balconies, roof dormers/chimneys)
- Hub: asymmetric asphalt-clipped platform slabs (no road hits), clean non-overlapping nosing strips
  (+0.03/0.045 m height separation), authentic NVV glass shelters on both platforms, hub benches/bins/NVV totems
- Catenary: masts rebuilt & grounded off asphalt/platforms; all cross-span wires anchored to mast head
  brackets or longitudinal tension wire with ceramic insulators (zero floating wire ends)
- Nordstadtpark: terrain-conforming subdivided lawn mesh (5 m triangles tiny 0.9 m micro-grid near slopes),
  winding gravel paths + connectors, path-edge benches/raised flower beds, thicker alpha-MASK hedges
- Sidewalks: full continuous Mombach/Wolfhager corridors, smoothed east[1], steep runs filtered
- Streets: 12 curbside parked cars (0 road hits) + 12 grounded bike racks across 6 blocks
"""
import json
import math
import os
import random
import sys
import unicodedata

import numpy
import PIL
import PIL.Image
import PIL.ImageDraw
import PIL.ImageFont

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
from mapkit.terrain_math import is_asphalt, sample_ground_y, footprint_min_ground_y

SECTOR_ID = "KS-055"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-055"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"

SKIP_TYPES = ("garages", "garage", "greenhouse", "roof", "shed", "carport")
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

SIGN_RULES = [
    ("bamboo", "bam"),
    ("norgall", "norgall"),
    ("brillux", "brillux"),
    ("hafner", "haefner"),
    ("strunk", "haefner"),
    ("safran", "safran"),
    ("teamsport", "teamsports"),
    ("rettungswache", "asb"),
    ("asb", "asb"),
    ("schillertor", "schillertor"),
    ("jobcenter", "jobcenter"),
    ("sporthalle", "sporthalle"),
    ("chassalla", "chassalla"),
    ("fabrik", "chassalla"),
    ("hartmann", "hartmann"),
    ("schroeder", "hartmann"),
    ("vitos", "vitos"),
    ("kampfsport", "fit"),
    ("fit & sicher", "fit"),
    ("fit und sicher", "fit"),
    ("erva", "erva"),
    ("regina", "salon"),
    ("salon", "salon"),
    ("baeckerei", "baeckerei"),
    ("backerei", "baeckerei"),
    ("bft", "bft"),
]

HERO_KEYS = ("asb", "rettungswache", "berufsschul", "bauteil", "sporthalle",
             "reuter", "schillertor", "jobcenter", "fabrik", "chassalla",
             "safran", "teamsport", "norgall", "brillux", "erva", "hafner",
             "vitos", "hartmann", "bam")

DATA = None
_QCOUNT = {}
_PLACED_ABB = []


def _ascii_low(s):
    try:
        s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    except Exception:
        pass
    return s.lower()


def _poly_bbox(poly):
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    return min(xs), max(xs), min(zs), max(zs)


def _bbox_overlap_ratio(a, b):
    ax0, ax1, az0, az1 = _poly_bbox(a["polygon_world"])
    bx0, bx1, bz0, bz1 = _poly_bbox(b["polygon_world"])
    ox = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    oz = max(0.0, min(az1, bz1) - max(az0, bz0))
    aa = max(1.0, (ax1 - ax0) * (az1 - az0))
    ab = max(1.0, (bx1 - bx0) * (bz1 - bz0))
    return (ox * oz) / min(aa, ab)


def _is_clear_of_asphalt(scene, wx, wz, pad=1.5):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def _is_clear_of_buildings(wx, wz, footprints, margin=3.2):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def _oriented_clear(scene, cx, cz, yaw_deg, L, D, pad=0.0, nx=5, ny=3):
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    for i in range(nx):
        u = -L * 0.5 + L * i / float(max(1, nx - 1))
        for j in range(ny):
            v = -D * 0.5 + D * j / float(max(1, ny - 1))
            wx = cx + u * c - v * s
            wz = cz - u * s - v * c
            for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
                if is_asphalt(scene.fsb, wx + ox, wz + oz):
                    return False
    return True


def _in_any_box(wx, wz, boxes, pad=0.0):
    for (bx0, bx1, bz0, bz1) in boxes:
        if (bx0 - pad) <= wx <= (bx1 + pad) and (bz0 - pad) <= wz <= (bz1 + pad):
            return True
    return False


def _safe_spot(scene, cx, cz, footprints, pad=1.6, rmax=36.0, bld_margin=2.8, avoid=()):
    for rad in range(3, int(rmax) + 1, 2):
        for deg in range(0, 360, 20):
            a = math.radians(deg)
            wx = cx + rad * math.cos(a)
            wz = cz + rad * math.sin(a)
            if avoid and _in_any_box(wx, wz, avoid, pad=1.4):
                continue
            if _is_clear_of_asphalt(scene, wx, wz, pad=pad) and _is_clear_of_buildings(wx, wz, footprints, margin=bld_margin):
                return (round(wx, 2), round(wz, 2))
    return None


def _emit_world_quad(scene, p0, p1, p2, p3, mat, normal_ref, uv=(0.0, 0.0, 1.0, 1.0)):
    """Emit arbitrary 3D quad, flipping winding so normal aligns with world normal_ref (nx, ny_up, nz)."""
    la = scene.to_local(*p0)
    lb = scene.to_local(*p1)
    lc = scene.to_local(*p2)
    ld = scene.to_local(*p3)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    # world vector (nx, ny_up, nz) -> local (nx, -nz, ny_up) because local y = -world z and local z = world y
    nr = (normal_ref[0], -normal_ref[2], normal_ref[1])
    if cn[0] * nr[0] + cn[1] * nr[1] + cn[2] * nr[2] >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def _emit_compact_balcony(scene, fr, uc, y_base, width=2.1, depth=0.82):
    """Lightweight projecting Gruenderzeit balcony: slab + front rail + 4 posts (~11 quads, 22 tris)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    for u in (u0, uc, u1):
        for d in (0.12, depth * 0.5, depth):
            wx = p0x + ux * u + nx * d
            wz = p0z + uz * u + nz * d
            if is_asphalt(scene.fsb, wx, wz):
                return 0

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    ym = y_base + 0.14
    scene.mesh.add_quad_auto_uv(
        scene.to_local(*pt(u0, ym, depth)), scene.to_local(*pt(u1, ym, depth)),
        scene.to_local(*pt(u1, ym, 0.04)), scene.to_local(*pt(u0, ym, 0.04)),
        "BalconySlabDE", uv_scale=1.5, force_up=True)
    # front slab fascia
    _emit_world_quad(scene, pt(u0, y_base, depth), pt(u1, y_base, depth), pt(u1, ym, depth), pt(u0, ym, depth),
                     "BalconySlabDE", (nx, 0.0, nz))
    # outer rail top band + lower band
    for (ya, yb) in ((y_base + 0.98, y_base + 1.06), (y_base + 0.50, y_base + 0.56)):
        _emit_world_quad(scene, pt(u0, ya, depth), pt(u1, ya, depth), pt(u1, yb, depth), pt(u0, yb, depth),
                         "BalconyRailDE", (nx, 0.0, nz))
    # 3 vertical posts (ends + centre)
    for i in range(3):
        up = u0 + (u1 - u0) * i / 2.0
        wp = 0.045 if i in (0, 2) else 0.030
        _emit_world_quad(scene, pt(up - wp, y_base + 0.14, depth), pt(up + wp, y_base + 0.14, depth),
                         pt(up + wp, y_base + 1.02, depth), pt(up - wp, y_base + 1.02, depth),
                         "BalconyRailDE", (nx, 0.0, nz))
    return 1


def _emit_dormer(scene, bh, fr, uc, roof_mat, wall_mat):
    """Small gabled roof dormer on a pitched roof above wall face `fr`."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    # Half-span of roof from face toward ridge
    if bh.n_edges != 4:
        return
    e0 = bh.faces["0"]["L"]
    e1 = bh.faces["1"]["L"]
    span = min(e0, e1)
    # depth from wall toward ridge midpoint
    d0 = 0.42
    d1 = min(span * 0.34, 2.6)
    if d1 - d0 < 0.6:
        return
    half_w = 0.78
    u0, u1 = uc - half_w, uc + half_w
    # reject if base near/asphalt (projection check)
    for u in (u0, uc, u1):
        wx = p0x + ux * u + nx * (d0 + d1) * 0.5
        wz = p0z + uz * u + nz * (d0 + d1) * 0.5
        if is_asphalt(scene.fsb, wx, wz):
            return
    eave = bh.eave_y
    ridge = eave + bh.roof_h
    # geometry: front gable wall at d0, pitched mini-roof along ridge direction
    y0 = eave + 0.18
    y_gable = eave + min(1.55, 0.42 * (ridge - eave))
    y_back = eave + min(1.95, 0.50 * (ridge - eave))
    y_roof_top = y_back + 0.30

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Dormer front wall (facing facade normal) + small window
    _emit_world_quad(scene, pt(u0, y0, d0), pt(u1, y0, d0), pt(u1, y_gable, d0), pt(u0, y_gable, d0),
                     wall_mat, (nx, 0.0, nz))
    _emit_world_quad(scene, pt(uc - 0.36, y0 + 0.24, d0 + 0.035), pt(uc + 0.36, y0 + 0.24, d0 + 0.035),
                     pt(uc + 0.36, y0 + 0.92, d0 + 0.035), pt(uc - 0.36, y0 + 0.92, d0 + 0.035),
                     "THA7WindowAtlasDE", (nx, 0.0, nz), uv=(0.05, 0.05, 0.45, 0.95))
    # Side cheeks
    _emit_world_quad(scene, pt(u0, y0, d0), pt(u0, y_back, d1), pt(u0, y_back + 0.30, d1), pt(u0, y_gable, d0),
                     wall_mat, (-ux, 0.0, -uz))
    _emit_world_quad(scene, pt(u1, y0, d0), pt(u1, y_back, d1), pt(u1, y_back + 0.30, d1), pt(u1, y_gable, d0),
                     wall_mat, (ux, 0.0, uz))
    # Mini gable roof slopes (left & right) from front gable edges up to back ridge
    _emit_world_quad(scene, pt(u0 - 0.10, y_gable - 0.04, d0 - 0.05), pt(uc, y_roof_top, d0 - 0.05),
                     pt(uc, y_roof_top, d1 + 0.10), pt(u0 - 0.10, y_back + 0.30, d1 + 0.10),
                     roof_mat, (-0.6, 0.8, 0.0))
    _emit_world_quad(scene, pt(u1 + 0.10, y_gable - 0.04, d0 - 0.05), pt(uc, y_roof_top, d0 - 0.05),
                     pt(uc, y_roof_top, d1 + 0.10), pt(u1 + 0.10, y_back + 0.30, d1 + 0.10),
                     roof_mat, (0.6, 0.8, 0.0))
    # Back slope connecting down to main roof (simple rear cap)
    _emit_world_quad(scene, pt(uc - 0.06, y_roof_top, d1), pt(uc + 0.06, y_roof_top, d1),
                     pt(uc + 0.06, y_back - 0.12, d1 + 0.10), pt(uc - 0.06, y_back - 0.12, d1 + 0.10),
                     wall_mat, (nx, 0.0, nz))


def quad_face(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    _QCOUNT[mat] = _QCOUNT.get(mat, 0) + 1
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


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    """Lightweight 3D German window (glass pane + optional frame/mullion/sill)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.05, 0.05, 0.45, 0.95)):
        la = scene.to_local(*pt(ua, ya, d))
        lb = scene.to_local(*pt(ub, ya, d))
        lc = scene.to_local(*pt(ub, yb, d))
        ld = scene.to_local(*pt(ua, yb, d))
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

    _QCOUNT['WIN_'+style] = _QCOUNT.get('WIN_'+style, 0) + 1
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE")
    if style == "casement":
        # centre mullion + projecting stone sill (3 quads total)
        quad(uc - 0.028, uc + 0.028, y0, y1, 0.055, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.08, u1 + 0.08, y0 - 0.09, y0 - 0.03, 0.115, frame_mat, uv=(0, 0, 1, 1))
    elif style == "shutter":
        # glass + paired louvred shutters (3 quads total)
        quad(u0 - 0.34, u0 - 0.03, y0 + 0.03, y1 - 0.03, 0.070, frame_mat, uv=(0, 0, 1, 1))
        quad(u1 + 0.03, u1 + 0.34, y0 + 0.03, y1 - 0.03, 0.070, frame_mat, uv=(0, 0, 1, 1))
    elif style == "frame":
        fw = 0.07
        fd = 0.06
        quad(u0, u0 + fw, y0, y1, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u1 - fw, u1, y0, y1, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u0, u1, y1 - fw, y1, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u0, u1, y0, y0 + fw, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.08, y0 - 0.03, 0.12, frame_mat, uv=(0, 0, 1, 1))


def _dense_hits_asphalt(scene, corners, pad=0.45):
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    for i in range(n):
        x0, z0 = corners[i]
        x1, z1 = corners[(i + 1) % n]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg / 0.5)))
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            vx, vz = ex - cx, ez - cz
            vl = math.hypot(vx, vz) or 1.0
            for dx2, dz2 in ((0.0, 0.0), (vx / vl * pad, vz / vl * pad)):
                if is_asphalt(scene.fsb, ex + dx2, ez + dz2):
                    return True
    return False


def _fit_rect_clear(scene, corners_raw, bbox, step=0.45, max_iters=90, min_dim=1.2):
    """Per-side inset fit of an oriented building rect: trims only sides that touch asphalt / leave the box."""
    x0, x1, z0, z1 = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
    margin = 0.6
    p0, p1, p3 = corners_raw[0], corners_raw[1], corners_raw[3]
    ex = (p1[0] - p0[0], p1[1] - p0[1]); L = math.hypot(*ex)
    ey = (p3[0] - p0[0], p3[1] - p0[1]); W = math.hypot(*ey)
    if L < 0.5 or W < 0.5:
        return None
    ux, uz = ex[0] / L, ex[1] / L
    vx, vz = ey[0] / W, ey[1] / W
    cx = sum(p[0] for p in corners_raw) / 4.0
    cz = sum(p[1] for p in corners_raw) / 4.0
    u0, u1 = -L * 0.5, L * 0.5
    v0, v1 = -W * 0.5, W * 0.5

    def corner(u, v):
        wx = cx + ux * u + vx * v
        wz = cz + uz * u + vz * v
        return (max(x0 + margin, min(x1 - margin, wx)), max(z0 + margin, min(z1 - margin, wz)))

    def corners_of(a0, a1, b0, b1):
        return [corner(a0, b0), corner(a1, b0), corner(a1, b1), corner(a0, b1)]

    def world_pt(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    def side_hits(side, a0, a1, b0, b1):
        n = 12
        if side in (0, 1):
            uu = a0 if side == 0 else a1
            sg = -1.0 if side == 0 else 1.0
            for i in range(n + 1):
                vv = b0 + (b1 - b0) * i / n
                for d in (0.0, 0.12, 0.24, 0.36):
                    wx, wz = world_pt(uu + sg * d, vv)
                    if is_asphalt(scene.fsb, wx, wz) or not (x0 + margin <= wx <= x1 - margin and z0 + margin <= wz <= z1 - margin):
                        return True
        else:
            vv = b0 if side == 2 else b1
            sg = -1.0 if side == 2 else 1.0
            for i in range(n + 1):
                uu = a0 + (a1 - a0) * i / n
                for d in (0.0, 0.12, 0.24, 0.36):
                    wx, wz = world_pt(uu, vv + sg * d)
                    if is_asphalt(scene.fsb, wx, wz) or not (x0 + margin <= wx <= x1 - margin and z0 + margin <= wz <= z1 - margin):
                        return True
        return False

    for _it in range(max_iters):
        hits = [s_ for s_ in (0, 1, 2, 3) if side_hits(s_, u0, u1, v0, v1)]
        cand = corners_of(u0, u1, v0, v1)
        if not hits:
            if _dense_hits_asphalt(scene, cand, pad=0.32) or kbk.rect_hits_asphalt(scene, cand, pad_m=0.0):
                hits = [0, 1, 2, 3]
        if not hits:
            return cand
        for s_ in hits:
            if s_ == 0:
                u0 += step
            elif s_ == 1:
                u1 -= step
            elif s_ == 2:
                v0 += step
            else:
                v1 -= step
        if (u1 - u0) < min_dim or (v1 - v0) < min_dim:
            return None
    return None


def _clean_bld_poly(poly):
    pts = []
    for p in poly:
        q = (float(p[0]), float(p[1]))
        if not pts or math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) > 0.15:
            pts.append(q)
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.15:
        pts = pts[:-1]
    return pts


def _poly_edge_ok(scene, a, b, nrm, bbox, pad=0.28, margin=0.6):
    x0, x1, z0, z1 = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    nb = max(1, int(L / 0.6))
    for k in range(nb + 1):
        t = k / nb
        x = a[0] + (b[0] - a[0]) * t
        z = a[1] + (b[1] - a[1]) * t
        if not (x0 + margin <= x <= x1 - margin and z0 + margin <= z <= z1 - margin):
            return False
        for d in (-pad, 0.0, pad):
            if is_asphalt(scene.fsb, x + nrm[0] * d, z + nrm[1] * d):
                return False
        if is_asphalt(scene.fsb, a[0], a[1]) or is_asphalt(scene.fsb, b[0], b[1]):
            return False
    return True


def _fit_poly_clear(scene, poly_raw, bbox, max_iters=140, step=0.40, min_area_frac=0.20, pad=0.26, min_area=70.0):
    """Polygon-clipped footprint recovery: push offending vertices toward centroid until every edge
    clears GM_ASPHALT (and stays inside sector box). Used for large irregular LoD2 footprints whose
    OBB cannot fit, returning a clean n-gon usable directly by BuildingHandle."""
    poly = _clean_bld_poly(poly_raw)
    if len(poly) < 4:
        return None
    orig = kbk._poly_area_xz(poly)
    for _it in range(max_iters):
        n = len(poly)
        cx = sum(p[0] for p in poly) / n
        cz = sum(p[1] for p in poly) / n
        bad_v = [False] * n
        for i in range(n):
            a = poly[i]
            b = poly[(i + 1) % n]
            ex, ez = (a[0] + b[0]) * 0.5 - cx, (a[1] + b[1]) * 0.5 - cz
            el = math.hypot(ex, ez) or 1.0
            if not _poly_edge_ok(scene, a, b, (ex / el, ez / el), bbox, pad=pad):
                bad_v[i] = True
                bad_v[(i + 1) % n] = True
        if not any(bad_v):
            if kbk._poly_area_xz(poly) < min_area:
                return None
            if _dense_hits_asphalt(scene, poly, pad=0.30) or kbk.rect_hits_asphalt(scene, poly, pad_m=0.0):
                return None
            # Also verify the auto-derived OBB 3x3 collision samples clear GM_ASPHALT (verify.py road-hit gate)
            n_p = len(poly)
            best_o = None
            for i_o in range(n_p):
                dxo = poly[(i_o + 1) % n_p][0] - poly[i_o][0]
                dzo = poly[(i_o + 1) % n_p][1] - poly[i_o][1]
                Lo = math.hypot(dxo, dzo)
                if Lo < 1e-4:
                    continue
                uxo, uzo = dxo / Lo, dzo / Lo
                vxo, vzo = -uzo, uxo
                pu = [p[0] * uxo + p[1] * uzo for p in poly]
                pv = [p[0] * vxo + p[1] * vzo for p in poly]
                u0o, u1o = min(pu), max(pu)
                v0o, v1o = min(pv), max(pv)
                luo, lvo = u1o - u0o, v1o - v0o
                area_o = luo * lvo
                if best_o is None or area_o < best_o[0]:
                    uco, vco = 0.5 * (u0o + u1o), 0.5 * (v0o + v1o)
                    cxo = uco * uxo + vco * vxo
                    czo = uco * uzo + vco * vzo
                    if luo >= lvo:
                        yaw_o = math.atan2(uzo, uxo)
                        best_o = (area_o, cxo, czo, luo, lvo, yaw_o)
                    else:
                        yaw_o = math.atan2(vzo, vxo)
                        best_o = (area_o, cxo, czo, lvo, luo, yaw_o)
            if best_o is not None:
                _, cxo, czo, Lo, Wo, yaw_o = best_o
                cao, sao = math.cos(yaw_o), math.sin(yaw_o)
                obb_ok = True
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        wx_o = cxo + su * Lo * cao - sv * Wo * sao
                        wz_o = czo + su * Lo * sao + sv * Wo * cao
                        if is_asphalt(scene.fsb, wx_o, wz_o):
                            obb_ok = False
                            break
                    if not obb_ok:
                        break
                if not obb_ok:
                    # shrink toward centroid gently until OBB samples clear
                    cxp = sum(p[0] for p in poly) / n_p
                    czp = sum(p[1] for p in poly) / n_p
                    for fac_o in (0.94, 0.88, 0.82):
                        poly = [(cxp + (p[0] - cxp) * fac_o, czp + (p[1] - czp) * fac_o) for p in poly]
                        if kbk._poly_area_xz(poly) < min_area:
                            return None
                        _, cx2, cz2, L2, W2, y2 = best_o
                        cx2 = cxp + (cx2 - cxp) * fac_o
                        cz2 = czp + (cz2 - czp) * fac_o
                        L2 *= fac_o; W2 *= fac_o
                        c2, s2 = math.cos(y2), math.sin(y2)
                        obb_ok = True
                        for su in (-0.42, 0.0, 0.42):
                            for sv in (-0.42, 0.0, 0.42):
                                if is_asphalt(scene.fsb, cx2 + su * L2 * c2 - sv * W2 * s2, cz2 + su * L2 * s2 + sv * W2 * c2):
                                    obb_ok = False
                                    break
                            if not obb_ok:
                                break
                        if obb_ok:
                            break
                    if not obb_ok:
                        return None
                    if _dense_hits_asphalt(scene, poly, pad=0.30) or kbk.rect_hits_asphalt(scene, poly, pad_m=0.0):
                        return None
            return poly
        new = []
        for i, p in enumerate(poly):
            if bad_v[i]:
                vx, vz = cx - p[0], cz - p[1]
                vl = math.hypot(vx, vz) or 1.0
                new.append((p[0] + vx / vl * step, p[1] + vz / vl * step))
            else:
                new.append(p)
        poly = new
        if kbk._poly_area_xz(poly) < orig * min_area_frac:
            return None
    return None


def add_lite_building(scene, bld, bbox, idx, sign_mat=None, deco_stride=1, ornament_all=True, tier="full", street=False):
    """Budget-safe detailed building: oriented footprint clipped off asphalt (with per-side recovery fit), 4-sided windows + full Gruenderzeit ornament."""
    corners_raw, _ = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.6)
    rec_fit = False
    if corners is None:
        corners = _fit_rect_clear(scene, corners_raw, bbox)
        rec_fit = True
    elif _dense_hits_asphalt(scene, corners, pad=0.45):
        cx = sum(p[0] for p in corners) / 4.0
        cz = sum(p[1] for p in corners) / 4.0
        found = None
        for fac in (0.94, 0.88, 0.82, 0.75, 0.68, 0.60):
            cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in corners]
            if kbk._poly_area_xz(cand) < 12.0:
                break
            if not _dense_hits_asphalt(scene, cand, pad=0.45):
                found = cand
                break
        if found is None:
            # Per-side inset recovery: trim only the touching sides rather than shrinking all around.
            corners = _fit_rect_clear(scene, corners_raw, bbox)
            rec_fit = True
        else:
            corners = found
    poly_clipped = False
    if corners is None or rec_fit:
        # First try per-side recovery fit; if that fails (e.g. huge irregular industrial hall crossing a road),
        # fall back to polygon-clipped n-gon footprint recovery.
        poly_ok = None
        if corners is None or kbk._poly_area_xz(corners) < 30.0 or float(bld.get("area_m2", 0.0)) < 30.0 \
                or _dense_hits_asphalt(scene, corners, pad=0.30) or kbk.rect_hits_asphalt(scene, corners, pad_m=0.0):
            orig_a = float(bld.get("area_m2") or 0.0)
            # For big halls require larger clipped area so we don't build a tiny shard from a 3000 m2 hall;
            # small road-touching slivers (<125 m2 clipped) are skipped to protect GLB budget.
            min_a = 900.0 if orig_a >= 2000.0 else 125.0
            poly_ok = _fit_poly_clear(scene, bld.get("polygon_world") or [], bbox, min_area=min_a)
        if poly_ok is not None:
            corners = poly_ok
            poly_clipped = True
            rec_fit = False
    if corners is None:
        return None
    if rec_fit:
        fit_area = kbk._poly_area_xz(corners)
        # Only recover meaningful footprints (skip sub-30 m2 slivers and duplicate polygons already placed)
        if fit_area < 30.0 or float(bld.get("area_m2", 0.0)) < 30.0:
            return None
        if _dense_hits_asphalt(scene, corners, pad=0.30) or kbk.rect_hits_asphalt(scene, corners, pad_m=0.0):
            return None
    if rec_fit or poly_clipped:
        xs_c = [p[0] for p in corners]; zs_c = [p[1] for p in corners]
        ax0, ax1, az0, az1 = min(xs_c), max(xs_c), min(zs_c), max(zs_c)
        a_area = max(1e-6, (ax1 - ax0) * (az1 - az0))
        for (px0, px1, pz0, pz1) in _PLACED_ABB:
            ox = max(0.0, min(ax1, px1) - max(ax0, px0))
            oz = max(0.0, min(az1, pz1) - max(az0, pz0))
            if (ox * oz) / a_area > 0.35 or (ox * oz) / max(1e-6, (px1 - px0) * (pz1 - pz0)) > 0.35:
                return None
    if corners is not None and not kbk._poly_area_xz(corners) < 0.1:
        xs_c = [p[0] for p in corners]; zs_c = [p[1] for p in corners]
        _PLACED_ABB.append((min(xs_c), max(xs_c), min(zs_c), max(zs_c)))

    w_mat, r_type, r_mat, _ = kbk.pick_kassel_materials(bld, idx)
    h_total = max(4.2, float(bld.get("height_m") or 10.0))
    area = float(bld.get("area_m2") or 100.0)
    btype = (bld.get("building_type") or "").lower()
    bname_raw = _ascii_low(bld.get("name") or "")
    shop_raw = _ascii_low(bld.get("shop_name") or "")
    is_garage = btype in ("garages", "garage", "shed", "hut", "carport")
    is_jobcenter = "jobcenter" in bname_raw
    is_hero = h_total >= 17.0 or any(k in bname_raw or k in shop_raw for k in HERO_KEYS)
    is_school = any(k in bname_raw for k in ("berufsschul", "bauteil", "sporthalle", "reuter", "schillertor", "schule"))

    if is_garage:
        roof = "flat"
        roof_mat = "concrete_conc"
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "concrete_conc"
        floors = 1
        floor_h = max(2.3, min(3.1, h_total - 0.4))
    else:
        roof = r_type
        roof_mat = r_mat
        wall_mat = w_mat
        roof_allow = 2.6 if roof in ("gable", "hip") else 0.4
        wall_h = max(3.2, h_total - roof_allow)
        floors = max(1, min(10, int(round(wall_h / 3.15))))
        floor_h = max(2.7, min(3.85, wall_h / floors))

    is_gruender = (
        (not is_garage) and (not is_hero) and (not is_school) and (not is_jobcenter)
        and roof in ("gable", "hip")
        and 2 <= floors <= 5
        and btype in ("yes", "apartments", "residential", "")
        and area >= 48.0 and h_total >= 6.3
    )
    # Full ornament on street-facing Gruenderzeit blocks; mid/lite tiers get progressive subsets.
    if poly_clipped:
        tier = "lite"
    deco_on = is_gruender and tier in ("full", "mid", "lite")

    bname = (bld.get("id") or f"b_{idx}").replace("/", "_").replace(" ", "_")[:28]
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"b_{idx:03d}_{bname}",
    )

    if is_garage:
        long_fk = None
        best_L = 0.0
        for k in bh.faces.keys():
            if str(k).isdigit() and bh.faces[k]["L"] > best_L:
                best_L = bh.faces[k]["L"]
                long_fk = k
        if long_fk is not None and best_L >= 2.5:
            fr = bh.faces[long_fk]
            u0, u1 = fr["L"] * 0.12, fr["L"] * 0.88
            ya = bh.plinth_top_y + 0.10
            yb = bh.plinth_top_y + min(2.25, floor_h - 0.15)
            quad_face(scene, fr, u0, u1, ya, yb, 0.04, "GarageDoorSteelDE")
        return bh

    faces = [k for k in bh.faces.keys() if str(k).isdigit()]
    face_lens = [(k, bh.faces[k]["L"]) for k in faces]
    face_lens.sort(key=lambda t: -t[1])
    longest_fk = face_lens[0][0] if face_lens else None

    has_shop = bool(bld.get("shop_name")) or btype in ("retail", "commercial") or is_school or any(
        k in bname_raw or k in shop_raw for k in HERO_KEYS
    )

    # ---- primary fenestration ----
    if is_jobcenter:
        for fk, L in face_lens:
            if L < 5.5:
                continue
            fr = bh.faces[fk]
            for fl in range(1, floors):
                wy0 = bh.plinth_top_y + fl * floor_h + 1.00
                wy1 = min(bh.eave_y - 0.30, wy0 + min(1.50, floor_h - 1.05))
                if wy1 - wy0 < 0.55:
                    continue
                quad_face(scene, fr, 0.75, L - 0.75, wy0, wy1, 0.04, "THA7WindowAtlasDE",
                          uv=(0.05, 0.05, 0.45, 0.95))
                n_m = max(1, int((L - 1.5) / 3.2))
                for m in range(n_m + 1):
                    um = 0.75 + (L - 1.5) * m / float(n_m)
                    quad_face(scene, fr, um - 0.04, um + 0.04, wy0, wy1, 0.07, "DarkMetalFrameDE",
                              uv=(0, 0, 1, 1))
    else:
        for rank, (fk, L) in enumerate(face_lens):
            fr = bh.faces[fk]
            if L < 4.2:
                continue
            is_main = (fk == longest_fk)
            if is_hero and is_main:
                bays = max(2, min(3, int(round(L / 6.0))))
                w_style = "frame"
            elif is_main and tier == "full":
                bays = 1 if L < 11.0 else 2
                w_style = "shutter" if idx % 2 == 0 else "casement"
            elif is_main and tier == "lite":
                bays = 1 if L < 13.5 else 2
                w_style = "casement" if idx % 2 == 0 else "simple"
            elif is_main:
                bays = 1 if L < 15.0 else 2
                w_style = "simple"
            else:
                if tier == "none":
                    # Rear/side lightweight window strips on ALL tier-none blocks (L >= 8.5 m, alternating floors)
                    min_sec = 8.5
                else:
                    min_sec = 8.0 if (deco_on and tier in ("full", "mid")) else 12.5
                if L < min_sec:
                    continue
                bays = 1 if L < 18.0 else 2
                w_style = "simple"
            usable = max(1.0, L - 1.5)
            bay_w = usable / bays
            ww = min(1.30, bay_w * 0.46)
            wh = min(1.42, max(0.9, floor_h - 1.18))
            wy_base = 0.90
            start_fl = 1 if (is_main and has_shop and floors >= 2) else 0
            if floors <= start_fl:
                continue
            frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
            for fl in range(start_fl, floors):
                if (not is_main) and (fl % 2 == 1):
                    continue
                wy0 = bh.plinth_top_y + fl * floor_h + wy_base
                if wy0 + wh > bh.eave_y - 0.22:
                    wy0 = max(bh.plinth_top_y + fl * floor_h + 0.35, bh.eave_y - 0.22 - wh)
                for b in range(bays):
                    uc = 0.75 + bay_w * (b + 0.5)
                    emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=w_style)
                    if deco_on and tier == "full" and is_main and (fl - start_fl) <= 2:
                        # stone/stucco window lintel + projecting sill on street floors
                        quad_face(scene, fr, uc - ww * 0.5 - 0.11, uc + ww * 0.5 + 0.11,
                                  wy0 + wh + 0.02, wy0 + wh + 0.17, 0.060, "StuccoTrimDE", uv=(0, 0, 1, 1))
                        quad_face(scene, fr, uc - ww * 0.5 - 0.09, uc + ww * 0.5 + 0.09,
                                  wy0 - 0.09, wy0 - 0.02, 0.080, "StuccoShadowDE", uv=(0, 0, 1, 1))

    # ---- Gruenderzeit architectural ornament ----
    if deco_on:
        if tier == "full":
            # Eave cornice + soffit shadow on main and secondary long face
            for rank, (fk, L) in enumerate(face_lens):
                if rank > 0 or L < 5.0:
                    break
                fr = bh.faces[fk]
                quad_face(scene, fr, 0.04, L - 0.04, bh.eave_y - 0.28, bh.eave_y - 0.05,
                          0.080, "StuccoTrimDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr, 0.04, L - 0.04, bh.eave_y - 0.36, bh.eave_y - 0.28,
                          0.115, "StuccoShadowDE", uv=(0, 0, 1, 1))
            if longest_fk is not None:
                fr = bh.faces[longest_fk]
                L = fr["L"]
                # base string course + mid floor string course (trim + shadow baked into 2 quads)
                quad_face(scene, fr, 0.04, L - 0.04, bh.plinth_top_y + 0.02, bh.plinth_top_y + 0.16,
                          0.065, "StuccoTrimDE", uv=(0, 0, 1, 1))
                fl_mid = [fl for fl in range(1, floors) if bh.plinth_top_y + fl * floor_h < bh.eave_y - 0.9]
                if fl_mid:
                    ym = bh.plinth_top_y + fl_mid[len(fl_mid) // 2] * floor_h
                    quad_face(scene, fr, 0.04, L - 0.04, ym - 0.10, ym + 0.07, 0.062,
                              "StuccoTrimDE", uv=(0, 0, 1, 1))
                # corner pilasters on main face + second face
                for (pa, pb) in ((0.03, 0.32), (L - 0.32, L - 0.03)):
                    quad_face(scene, fr, pa, pb, bh.plinth_top_y + 0.16, bh.eave_y - 0.34,
                              0.052, "StuccoTrimDE", uv=(0, 0, 1, 1))
                # projecting balcony: 1 main bay (2nd on wide even-indexed fronts)
                if floors >= 2 and L >= 6.0:
                    n_b = 2 if (L >= 14.0 and idx % 3 == 0) else 1
                    for bi in range(n_b):
                        ucb = L * ((bi + 0.5) / n_b)
                        _emit_compact_balcony(scene, fr, ucb, bh.plinth_top_y + floor_h + 0.28,
                                              width=min(2.20, L * (0.24 if n_b == 2 else 0.30)), depth=0.86)
                # roof dormer + chimney
                if roof in ("gable", "hip") and bh.roof_h > 1.15 and L >= 8.0:
                    _emit_dormer(scene, bh, fr, L * 0.5, roof_mat, wall_mat)
                if roof in ("gable", "hip") and bh.roof_h > 1.0 and idx % 2 == 0:
                    cx = sum(p[0] for p in bh.footprint) / len(bh.footprint)
                    cz = sum(p[1] for p in bh.footprint) / len(bh.footprint)
                    ch_y = bh.eave_y + bh.roof_h * 0.50
                    p0 = scene.to_local(cx - 0.36, ch_y, cz - 0.36)
                    p1 = scene.to_local(cx + 0.36, ch_y + 1.05, cz + 0.36)
                    scene.mesh.add_box_world(
                        (min(p0[0], p1[0]), min(p0[1], p1[1]), min(p0[2], p1[2])),
                        (max(p0[0], p1[0]), max(p0[1], p1[1]), max(p0[2], p1[2])),
                        "brick_red_de", uv_scale=1.4,
                    )
        elif tier == "mid":
            # mid tier: eave cornice + string course + pilasters on main face + dormer on alternate blocks
            if longest_fk is not None:
                fr = bh.faces[longest_fk]
                L = fr["L"]
                quad_face(scene, fr, 0.04, L - 0.04, bh.eave_y - 0.27, bh.eave_y - 0.05,
                          0.078, "StuccoTrimDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr, 0.04, L - 0.04, bh.plinth_top_y + 0.03, bh.plinth_top_y + 0.15,
                          0.062, "StuccoTrimDE", uv=(0, 0, 1, 1))
                for (pa, pb) in ((0.03, 0.30), (L - 0.30, L - 0.03)):
                    quad_face(scene, fr, pa, pb, bh.plinth_top_y + 0.15, bh.eave_y - 0.33,
                              0.050, "StuccoTrimDE", uv=(0, 0, 1, 1))
                if len(face_lens) > 1 and face_lens[1][1] >= 9.5:
                    fk2, L2 = face_lens[1]
                    fr2 = bh.faces[fk2]
                    quad_face(scene, fr2, 0.04, L2 - 0.04, bh.eave_y - 0.25, bh.eave_y - 0.05,
                              0.070, "StuccoTrimDE", uv=(0, 0, 1, 1))
                    for (pa, pb) in ((0.03, 0.28), (L2 - 0.28, L2 - 0.03)):
                        quad_face(scene, fr2, pa, pb, bh.plinth_top_y + 0.15, bh.eave_y - 0.32,
                                  0.048, "StuccoTrimDE", uv=(0, 0, 1, 1))
                if floors >= 2 and L >= 7.5 and idx % 2 == 0:
                    _emit_compact_balcony(scene, fr, L * 0.5, bh.plinth_top_y + floor_h + 0.28,
                                          width=min(2.05, L * 0.27), depth=0.84)
                if roof in ("gable", "hip") and bh.roof_h > 1.2 and L >= 9.0 and idx % 2 == 1:
                    _emit_dormer(scene, bh, fr, L * 0.5, roof_mat, wall_mat)
        elif tier == "lite":
            # cheaper variant for dense non-tagged blocks: eave cornice + 1 pilaster pair + 1 balcony half the time
            if longest_fk is not None:
                fr = bh.faces[longest_fk]
                L = fr["L"]
                quad_face(scene, fr, 0.04, L - 0.04, bh.eave_y - 0.26, bh.eave_y - 0.05,
                          0.075, "StuccoTrimDE", uv=(0, 0, 1, 1))
                for (pa, pb) in ((0.03, 0.30), (L - 0.30, L - 0.03)):
                    quad_face(scene, fr, pa, pb, bh.plinth_top_y + 0.16, bh.eave_y - 0.32,
                              0.048, "StuccoTrimDE", uv=(0, 0, 1, 1))
                if floors >= 2 and L >= 7.0 and idx % 4 == 0:
                    _emit_compact_balcony(scene, fr, L * 0.5, bh.plinth_top_y + floor_h + 0.28,
                                          width=min(2.0, L * 0.27), depth=0.82)
                if roof in ("gable", "hip") and bh.roof_h > 1.3 and L >= 10.0 and idx % 3 == 0:
                    _emit_dormer(scene, bh, fr, L * 0.5, roof_mat, wall_mat)

    # ---- shopfront / entrance glazing ----
    if has_shop and longest_fk is not None:
        fr = bh.faces[longest_fk]
        L = fr["L"]
        if L >= 6.0:
            u0, u1 = L * 0.08, L * 0.92
            gy = bh.plinth_top_y
            gh = min(2.85, max(1.8, floor_h - 0.35))
            quad_face(scene, fr, u0, u1, gy + 0.15, gy + gh, 0.05, "THA7WindowAtlasDE",
                      uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(scene, fr, u0, u1, gy + gh, gy + gh + 0.24, 0.08, "DarkMetalFrameDE")
            quad_face(scene, fr, u0, u0 + 0.12, gy + 0.15, gy + gh, 0.08, "DarkMetalFrameDE")
            quad_face(scene, fr, u1 - 0.12, u1, gy + 0.15, gy + gh, 0.08, "DarkMetalFrameDE")
            if sign_mat and L >= 5.0:
                sw = min(L * 0.55, 5.2)
                sc_x = L * 0.5
                sy0 = gy + gh + 0.34
                sy1 = sy0 + 0.44
                quad_face(scene, fr, sc_x - sw * 0.5, sc_x + sw * 0.5, sy0, sy1, 0.16,
                          sign_mat, uv=(0.0, 0.0, 1.0, 1.0))
            # Retractable fabric awning over shopfront (tier full/mid): sloped canopy + valance + side cheeks
            if tier in ("full", "mid") and L >= 6.5 and (bld.get("shop_name") or tier == "full"):
                _aw_variants = ("AwningClothDE", "AwningClothBurgundyDE", "AwningClothCreamDE",
                                "AwningClothSlateDE", "AwningClothStripeDE")
                _skey = _ascii_low(bld.get("shop_name") or "")
                if "bam" in _skey or "chassalla" in _skey:
                    aw_mat = "AwningClothBurgundyDE"
                elif "safran" in _skey or "baeckerei" in _skey or "back" in _skey:
                    aw_mat = "AwningClothCreamDE"
                elif "teamsport" in _skey or "brillux" in _skey or "bft" in _skey:
                    aw_mat = "AwningClothSlateDE"
                elif "haefner" in _skey or "norgall" in _skey or "erva" in _skey:
                    aw_mat = "AwningClothStripeDE"
                elif "asb" in _skey or "hartmann" in _skey or "vitos" in _skey:
                    aw_mat = "AwningClothBurgundyDE"
                else:
                    aw_mat = _aw_variants[int(abs(idx * 7 + len(_skey))) % len(_aw_variants)]
                aw0, aw1 = u0 + 0.15, u1 - 0.15
                ay_top = gy + gh + 0.30
                ay_front = ay_top - 0.55
                adepth = 1.05
                ux_, uz_, nx_, nz_ = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
                p0x_, p0z_ = fr["p0"]
                def _ap(u_, y_, d_):
                    return (p0x_ + ux_ * u_ + nx_ * d_, y_, p0z_ + uz_ * u_ + nz_ * d_)
                # slope canopy (cloth)
                _emit_world_quad(scene, _ap(aw0, ay_top, 0.10), _ap(aw1, ay_top, 0.10),
                                 _ap(aw1, ay_front, adepth), _ap(aw0, ay_front, adepth),
                                 aw_mat, (nx_, 0.85, nz_))
                # front valance hanging down 0.22 m
                _emit_world_quad(scene, _ap(aw0, ay_front - 0.22, adepth), _ap(aw1, ay_front - 0.22, adepth),
                                 _ap(aw1, ay_front, adepth), _ap(aw0, ay_front, adepth),
                                 aw_mat, (nx_, 0.0, nz_))
                # 2 side triangular-ish cheeks
                for us_, sn_ in ((aw0, -1.0), (aw1, 1.0)):
                    _emit_world_quad(scene, _ap(us_, ay_front, adepth), _ap(us_, ay_top, 0.10),
                                     _ap(us_, ay_front, 0.10), _ap(us_, ay_front, adepth),
                                     aw_mat, (ux_ * sn_, 0.0, uz_ * sn_))

    if has_shop and sign_mat and len(face_lens) > 1:
        fk2, L2 = face_lens[1]
        if L2 >= 8.0 and fk2 != longest_fk:
            fr2 = bh.faces[fk2]
            gy2 = bh.plinth_top_y
            gh2 = min(2.85, max(1.8, floor_h - 0.35))
            quad_face(scene, fr2, L2 * 0.12, L2 * 0.88, gy2 + 0.15, gy2 + gh2, 0.045,
                      "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(scene, fr2, L2 * 0.12, L2 * 0.88, gy2 + gh2, gy2 + gh2 + 0.22, 0.07,
                      "DarkMetalFrameDE")
            if L2 >= 9.0:
                sw2 = min(L2 * 0.42, 4.4)
                quad_face(scene, fr2, L2 * 0.5 - sw2 * 0.5, L2 * 0.5 + sw2 * 0.5,
                          gy2 + gh2 + 0.32, gy2 + gh2 + 0.72, 0.13, sign_mat, uv=(0, 0, 1, 1))

    # ---- lightweight rooftop clutter for hero/tall buildings ----
    if is_hero and not is_garage:
        cx = sum(p[0] for p in bh.footprint) / len(bh.footprint)
        cz = sum(p[1] for p in bh.footprint) / len(bh.footprint)
        if bh.roof == "flat":
            loc0 = scene.to_local(cx - 1.1, bh.eave_y + 0.15, cz - 0.9)
            loc1 = scene.to_local(cx + 1.1, bh.eave_y + 1.55, cz + 0.9)
            scene.mesh.add_box_world(
                (min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                "plaster_grey_de", uv_scale=1.5,
            )
            if is_jobcenter or is_school:
                loc0 = scene.to_local(cx + 2.5, bh.eave_y + 0.15, cz + 1.8)
                loc1 = scene.to_local(cx + 4.2, bh.eave_y + 1.25, cz + 3.0)
                scene.mesh.add_box_world(
                    (min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                    (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                    "plaster_grey_de", uv_scale=1.5,
                )
        else:
            gy_top = bh.eave_y + bh.roof_h * 0.45
            loc0 = scene.to_local(cx - 0.40, gy_top, cz - 0.40)
            loc1 = scene.to_local(cx + 0.40, gy_top + 0.9, cz + 0.40)
            scene.mesh.add_box_world(
                (min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                "brick_red_de", uv_scale=1.5,
            )

    return bh


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}


def _add_stvo_sign_safe(scene, pos_xz, yaw, code="Z205", height=2.20):
    """Grounded German StVO sign on galvanized post (no floating clamp boxes)."""
    if code not in STVO_UV:
        code = "Z205"
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        return False
    gmin = float(scene.ground_y(wx, wz))
    c_loc = scene.to_local(wx, gmin, wz)
    lx, ly, z_g = c_loc[0], c_loc[1], c_loc[2]
    scene.mesh.add_cylinder_world(lx, ly, z_g - 0.26, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    plate_cz = z_g + height - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = STVO_UV[code]
    front_d, back_d = 0.025, 0.008
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def _clip_seg_rect(ax, az, bx, bz, x0, x1, z0, z1):
    dx, dz = bx - ax, bz - az
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dz, az - z0), (dz, z1 - az)):
        if abs(p) < 1e-12:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return None
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return None
                if r < t1:
                    t1 = r
    if t1 - t0 < 1e-6:
        return None
    return (ax + t0 * dx, az + t0 * dz, ax + t1 * dx, az + t1 * dz)


def _add_tram_rails(scene, rails, x0, x1, z0, z1):
    """Embed high-contrast standard-gauge twin RM_TramRailSteel strips (+0.018 m) on live asphalt."""
    n_seg = 0
    half_gauge = 0.7175
    hw = 0.055
    for rail in rails:
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            ax, _ay, az = pts[i]
            bx, _by, bz = pts[i + 1]
            cl = _clip_seg_rect(ax, az, bx, bz, x0, x1, z0, z1)
            if cl is None:
                continue
            ax, az, bx, bz = cl
            L = math.hypot(bx - ax, bz - az)
            if L < 0.35:
                continue
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (is_asphalt(scene.fsb, ax, az) and is_asphalt(scene.fsb, mx, mz) and is_asphalt(scene.fsb, bx, bz)):
                continue
            tx, tz = (bx - ax) / L, (bz - az) / L
            nx, nz = -tz, tx

            def _emit_strip(off, half_w):
                corners = []
                for (ex, ez) in ((ax, az), (bx, bz)):
                    row = []
                    for sgn in (-1.0, 1.0):
                        wx = ex + nx * (off + sgn * half_w)
                        wz = ez + nz * (off + sgn * half_w)
                        y = float(scene.fsb.surface_y(wx, wz, mode="road")) + 0.018
                        row.append(scene.to_local(wx, y, wz))
                    corners.append(row)
                la0, la1 = corners[0]
                lb0, lb1 = corners[1]
                scene.mesh.add_quad_auto_uv(la0, la1, lb1, lb0, "RM_TramRailSteel", force_up=True)

            emitted = False
            for sgn in (-1.0, 1.0):
                off = sgn * half_gauge
                ok = True
                for (ex, ez) in ((ax, az), (mx, mz), (bx, bz)):
                    for sidel in (-1.0, 0.0, 1.0):
                        wx = ex + nx * (off + sidel * hw)
                        wz = ez + nz * (off + sidel * hw)
                        if not is_asphalt(scene.fsb, wx, wz):
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    _emit_strip(off, hw)
                    n_seg += 1
                    emitted = True
            if not emitted:
                ok = True
                for (ex, ez) in ((ax, az), (mx, mz), (bx, bz)):
                    for sidel in (-1.0, 0.0, 1.0):
                        wx = ex + nx * sidel * hw
                        wz = ez + nz * sidel * hw
                        if not is_asphalt(scene.fsb, wx, wz):
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    _emit_strip(0.0, hw)
                    n_seg += 1
    return n_seg


def _emit_rod(scene, p0, p1, radius, mat, sides=6):
    """Emit an arbitrary-orientation 3D prism rod (world points p0,p1) with shared end rings."""
    ax, ay, az = float(p0[0]), float(p0[1]), float(p0[2])
    bx, by, bz = float(p1[0]), float(p1[1]), float(p1[2])
    dx, dy, dz = bx - ax, by - ay, bz - az
    dl = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    dx, dy, dz = dx / dl, dy / dl, dz / dl
    # pick reference perpendicular vector
    rx, ry, rz = (0.0, 1.0, 0.0) if abs(dy) < 0.8 else (1.0, 0.0, 0.0)
    ux = dy * rz - dz * ry
    uy = dz * rx - dx * rz
    uz = dx * ry - dy * rx
    ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    vx = dy * uz - dz * uy
    vy = dz * ux - dx * uz
    vz = dx * uy - dy * ux
    r0, r1 = [], []
    for k in range(sides):
        ang = math.tau * k / sides
        ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
        ox = ux * ca + vx * sa
        oy = uy * ca + vy * sa
        oz = uz * ca + vz * sa
        r0.append(scene.to_local(ax + ox, ay + oy, az + oz))
        r1.append(scene.to_local(bx + ox, by + oy, bz + oz))
    for k in range(sides):
        kn = (k + 1) % sides
        idxs = [scene.mesh.add_vert(*p) for p in (r0[k], r0[kn], r1[kn], r1[k])]
        scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])


def _emit_local_box(scene, lx, ly, z0, z1, sx, sy, yaw_rad, mat, uv_scale=None):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hx, hy = sx * 0.5, sy * 0.5
    corners = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    bot, top = [], []
    for x, y in corners:
        px = lx + x * c - y * s
        py = ly + x * s + y * c
        bot.append((px, py, z0))
        top.append((px, py, z1))

    def quad(pts):
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    quad([top[0], top[1], top[2], top[3]])
    quad([bot[3], bot[2], bot[1], bot[0]])
    quad([bot[0], bot[1], top[1], top[0]])
    quad([bot[1], bot[2], top[2], top[1]])
    quad([bot[2], bot[3], top[3], top[2]])
    quad([bot[3], bot[0], top[0], top[3]])


def _add_platform_ribbon(scene, plat, mat="granite_de", tactile=True):
    """Terrain-following asymmetric raised tram platform ribbon built from stations.
    Clean non-overlapping nosing lip; top clear above local ground & road.
    """
    st = plat["stations"]
    if len(st) < 2:
        return 0
    ts = int(plat.get("track_side", 1))
    n = len(st)
    ax = float(scene.anchor_x)
    ay = float(scene.anchor_y)
    az = float(scene.anchor_z)

    def local(wx, wy, wz):
        return (wx - ax, -(wz - az), wy - ay)

    # Build left/right edge nodes (edge at +/- hw_pos/neg) and buried bottom
    top_L, top_R, bot_L, bot_R = [], [], [], []
    for s in st:
        cx, cz = s["c"]
        nx, nz = s["n"]
        hp, hn = float(s["hw_pos"]), float(s["hw_neg"])
        ty = float(s["top_y"])
        yb = ty - 0.62
        top_L.append((cx + nx * hp, ty, cz + nz * hp))
        top_R.append((cx - nx * hn, ty, cz - nz * hn))
        bot_L.append((cx + nx * hp, yb, cz + nz * hp))
        bot_R.append((cx - nx * hn, yb, cz - nz * hn))

    def strip(arrA, arrB, mat_name, flip=False, uv_s=2.0):
        for i in range(n - 1):
            a0 = local(*arrA[i])
            b0 = local(*arrB[i])
            a1 = local(*arrA[i + 1])
            b1 = local(*arrB[i + 1])
            idxs = [scene.mesh.add_vert(*p) for p in (a0, a1, b1, b0)]
            scene.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (uv_s, 0), (uv_s, 1), (0, 1)], smooth=False)

    # Side walls (track side & building side) + end caps
    strip(bot_L, top_L, mat)
    strip(top_R, bot_R, mat)
    # Top deck (granite) — ensure upward facing via add_quad_auto_uv(force_up=True)
    for i in range(n - 1):
        p0 = local(*top_L[i])
        p1 = local(*top_L[i + 1])
        p2 = local(*top_R[i + 1])
        p3 = local(*top_R[i])
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=0.5, force_up=True)
    # End caps
    for idx_e, rev in ((0, False), (n - 1, True)):
        tl = local(*top_L[idx_e]); tr = local(*top_R[idx_e])
        bl = local(*bot_L[idx_e]); br = local(*bot_R[idx_e])
        pts = [tl, tr, br, bl]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (2, 0), (2, 1), (0, 1)], smooth=False)

    # Nosing lip on track-side edge: single strip 0.14 m wide inset from edge, top +0.022 m
    # and a clean light trim cap at the very edge +0.012 m (no overlapping boxes).
    edge_top = []
    edge_bot = []
    for s in st:
        cx, cz = s["c"]
        nx, nz = s["n"]
        hp, hn = float(s["hw_pos"]), float(s["hw_neg"])
        ty = float(s["top_y"])
        # track side edge
        if ts > 0:
            ex, ez = cx + nx * hp, cz + nz * hp
            ix, iz = cx + nx * (hp - 0.16), cz + nz * (hp - 0.16)
        else:
            ex, ez = cx - nx * hn, cz - nz * hn
            ix, iz = cx - nx * (hn - 0.16), cz - nz * (hn - 0.16)
        edge_top.append(((ix, ty + 0.022, iz), (ex, ty + 0.022, ez)))
    for i in range(n - 1):
        (i0, o0) = edge_top[i]
        (i1, o1) = edge_top[i + 1]
        # nosing top (warm light granite trim)
        la = local(*i0); lb = local(*i1); lc = local(*o1); ld = local(*o0)
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "StuccoTrimDE", uv_scale=4.0, force_up=True)
        # outer riser 0.022 -> deck top edge clean
        e_low0 = (o0[0], o0[1] - 0.022, o0[2])
        e_low1 = (o1[0], o1[1] - 0.022, o1[2])
        la2 = local(*e_low0); lb2 = local(*e_low1); lc2 = local(*o1); ld2 = local(*o0)
        idxs2 = [scene.mesh.add_vert(*p) for p in (la2, lb2, lc2, ld2)]
        scene.mesh.add_face(idxs2, "StuccoTrimDE", uvs=[(0, 0), (1, 0), (1, 0.1), (0, 0.1)], smooth=False)

    # Tactile guiding strip (yellow) inset 0.42 m from track edge, +0.010 m above deck
    if tactile:
        tL, tR = [], []
        for s in st:
            cx, cz = s["c"]
            nx, nz = s["n"]
            hp, hn = float(s["hw_pos"]), float(s["hw_neg"])
            ty = float(s["top_y"]) + 0.010
            if ts > 0:
                d0 = hp - 0.62
                d1 = hp - 0.26
                tL.append((cx + nx * d1, ty, cz + nz * d1))
                tR.append((cx + nx * d0, ty, cz + nz * d0))
            else:
                d0 = hn - 0.62
                d1 = hn - 0.26
                tL.append((cx - nx * d1, ty, cz - nz * d1))
                tR.append((cx - nx * d0, ty, cz - nz * d0))
        for i in range(n - 1):
            la = local(*tL[i]); lb = local(*tL[i + 1]); lc = local(*tR[i + 1]); ld = local(*tR[i])
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, "TactilePavingDE", uv_scale=0.5, force_up=True)
    return 1


def _nearest_rail_pt(rails, px, pz):
    best = None
    bd = 1e18
    for rail in rails:
        for p in (rail.get("pts") or []):
            d = math.hypot(p[0] - px, p[2] - pz)
            if d < bd:
                bd = d
                best = (p[0], p[2])
    return best


def _add_catenary_mast(scene, px, pz, rails, height=8.8, arm_len=3.6):
    if not _is_clear_of_asphalt(scene, px, pz, pad=0.42):
        return False
    gy = float(scene.ground_y(px, pz))
    c_loc = scene.to_local(px, gy, pz)
    lx, ly, z_g = c_loc[0], c_loc[1], c_loc[2]
    scene.mesh.add_cylinder_world(lx, ly, z_g - 0.45, z_g + height, 0.13, "DarkMetalFrameDE", segs=8,
                                  cap_top=True, cap_bottom=False)
    _emit_local_box(scene, lx, ly, z_g - 0.40, z_g + 0.32, 0.62, 0.62, 0.0, "concrete_conc")
    # top cap finial + cross-arm toward nearest rail
    tgt = _nearest_rail_pt(rails, px, pz)
    arm_tip = None
    if tgt is not None:
        dx = tgt[0] - px
        dz = tgt[1] - pz
        dl = math.hypot(dx, dz)
        if dl > 0.5:
            yaw_l = math.atan2(-dz, dx)  # local X axis toward target in local coords (dx, -dz)
            ux_l, uy_l = dx / dl, -dz / dl
            acx = lx + ux_l * (arm_len * 0.5)
            acy = ly + uy_l * (arm_len * 0.5)
            z_arm = z_g + height - 0.65
            _emit_local_box(scene, acx, acy, z_arm - 0.06, z_arm + 0.06, arm_len, 0.10, yaw_l, "DarkMetalFrameDE")
            _emit_local_box(scene, acx - ux_l * 0.35, acy - uy_l * 0.35,
                            z_arm - 0.18, z_arm - 0.06, 0.45, 0.22, yaw_l, "DarkMetalFrameDE")
            # ceramic insulator stack hanging under arm tip + top bracket eye
            tipx, tipy = lx + ux_l * arm_len, ly + uy_l * arm_len
            arm_tip = (tipx, tipy, z_arm)
            scene.mesh.add_cylinder_world(tipx, tipy, z_arm - 0.20, z_arm - 0.04, 0.055, "StuccoTrimDE", segs=8, cap_top=True)
            scene.mesh.add_cylinder_world(tipx, tipy, z_arm - 0.34, z_arm - 0.22, 0.075, "StuccoTrimDE", segs=8, cap_top=True)
            scene.mesh.add_cylinder_world(lx, ly, z_g + height, z_g + height + 0.24, 0.07, "GalvSteelDE", segs=8, cap_top=True)
    return True


def _add_catenary_wire(scene, rails, x0, x1, z0, z1, height=5.85):
    n = 0
    for rail in rails:
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            ax, _ay, az = pts[i]
            bx, _by, bz = pts[i + 1]
            cl = _clip_seg_rect(ax, az, bx, bz, x0, x1, z0, z1)
            if cl is None:
                continue
            ax, az, bx, bz = cl
            dl = math.hypot(bx - ax, bz - az)
            if dl < 0.6:
                continue

            def _wy(x, z):
                try:
                    return float(scene.fsb.surface_y(x, z, mode="road")) + height
                except Exception:
                    return float(scene.ground_y(x, z)) + height

            ya, yb = _wy(ax, az), _wy(bx, bz)
            nx, nz = -(bz - az) / dl * 0.030, (bx - ax) / dl * 0.030
            p0 = scene.to_local(ax - nx, ya, az - nz)
            p1 = scene.to_local(ax + nx, ya, az + nz)
            p2 = scene.to_local(bx + nx, yb, bz + nz)
            p3 = scene.to_local(bx - nx, yb, bz - nz)
            scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "CatenaryWireDE")
            n += 1
    return n


def _add_cross_span_wires(scene, rails, x0, x1, z0, z1, masts_pts, spacing=16.0, terminal=True, margin=1.5):
    """Cross-span wires anchored to grounded mast pairs; every wire end terminates on a mast arm tip
    (or on a grounded pole/bracket), with ceramic insulator cylinders at both ends. Zero floating ends.
    """
    n = 0
    seen = []
    term_seen = []
    # build list of mast arm tips: for each mast, point toward nearest rail
    mast_anchors = []
    for (mx, mz) in masts_pts:
        gy = float(scene.ground_y(mx, mz))
        # Anchor cross-span tension wires to the grounded pole-top brackets (at arm height);
        # cantilever arms visually support the bracket at the same height.
        mast_anchors.append((mx, mz, gy + 8.8 - 0.65, mx, mz))

    def best_pair_anchors(px, pz, nx, nz, max_d=26.0):
        """Pick two distinct grounded mast-arm tips near the cross-span offsets p +/- 3.8*n.
        Prefers opposite lateral sides of the track; returns (pos_anchor, neg_anchor) tuples."""
        qpx, qpz = px + nx * 3.8, pz + nz * 3.8
        qnx, qnz = px - nx * 3.8, pz - nz * 3.8
        best = None
        for ia, a in enumerate(mast_anchors):
            da = math.hypot(a[0] - qpx, a[1] - qpz)
            if da > max_d:
                continue
            la = (a[0] - px) * nx + (a[1] - pz) * nz
            for ib, b in enumerate(mast_anchors):
                if ib == ia:
                    continue
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 2.0:
                    continue
                db = math.hypot(b[0] - qnx, b[1] - qnz)
                if db > max_d:
                    continue
                lb = (b[0] - px) * nx + (b[1] - pz) * nz
                score = da + db - (1.8 if (la * lb < 0.0) else 0.0)
                if best is None or score < best[0]:
                    best = (score, (a[0], a[1], a[2]), (b[0], b[1], b[2]))
        if best is None:
            return None
        return best[1], best[2]

    for rail in rails:
        pts = rail.get("pts") or []
        acc = 0.0
        nxt = 6.0
        for i in range(len(pts) - 1):
            ax, _ay, az = pts[i]
            bx, _by, bz = pts[i + 1]
            raw_dl = math.hypot(bx - ax, bz - az)
            cl = _clip_seg_rect(ax, az, bx, bz, x0 + margin, x1 - margin, z0 + margin, z1 - margin)
            if cl is None:
                acc += raw_dl
                continue
            cax, caz, cbx, cbz = cl
            dl = math.hypot(cbx - cax, cbz - caz)
            if dl < 0.5:
                acc += raw_dl
                continue
            tx, tz = (cbx - cax) / dl, (cbz - caz) / dl
            nx, nz = -tz, tx
            s_hit = nxt - acc
            if s_hit < 0.0:
                s_hit = 0.0
            while s_hit <= dl + 1e-6:
                px = cax + tx * s_hit
                pz = caz + tz * s_hit
                s_hit += spacing
                nxt = acc + s_hit
                if any(math.hypot(px - sx, pz - sz) < 2.5 for sx, sz in seen):
                    continue
                # anchor each side to nearest grounded mast arm tip (also over reserved trackbed)
                e_pos = None
                e_neg = None
                bp = best_pair_anchors(px, pz, nx, nz, 26.0)
                if bp is not None:
                    e_pos, e_neg = bp
                else:
                    continue
                seen.append((px, pz))
                try:
                    ry_c = float(scene.fsb.surface_y(px, pz, mode="road"))
                except Exception:
                    ry_c = float(scene.ground_y(px, pz))
                if is_asphalt(scene.fsb, px, pz):
                    y_base = ry_c
                else:
                    y_base = max(ry_c, float(scene.ground_y(px, pz)))
                y_hi = y_base + 6.55
                y_lo = y_base + 5.88
                (x1w, z1w, y1w) = e_pos
                (x2w, z2w, y2w) = e_neg
                # align wire endpoints to anchor heads (slightly below arm)
                y1w = min(y1w, y_hi)
                y2w = min(y2w, y_hi)
                ox, oz = tx * 0.032, tz * 0.032
                p0 = scene.to_local(x1w - ox, y1w, z1w - oz)
                p1 = scene.to_local(x1w + ox, y1w, z1w + oz)
                p2 = scene.to_local(x2w + ox, y2w, z2w + oz)
                p3 = scene.to_local(x2w - ox, y2w, z2w - oz)
                scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "CatenaryWireDE")
                # dropper
                d0 = scene.to_local(px - tx * 0.026, y_lo, pz - tz * 0.026)
                d1 = scene.to_local(px + tx * 0.026, y_lo, pz + tz * 0.026)
                d2 = scene.to_local(px + tx * 0.026, y_hi, pz + tz * 0.026)
                d3 = scene.to_local(px - tx * 0.026, y_hi, pz - tz * 0.026)
                scene.mesh.add_quad_auto_uv(d0, d1, d2, d3, "CatenaryWireDE")
                # insulator sleeves + steel hanger from arm tip down to the wire end
                for (ex, ez, ey) in ((x1w, z1w, y1w), (x2w, z2w, y2w)):
                    lc = scene.to_local(ex, ey, ez)
                    # hanger rod from wire level up to arm tip (~8.15 above ground)
                    gy_a = float(scene.ground_y(ex, ez))
                    arm_y = gy_a + 8.80 - 0.65
                    top_y = max(ey + 0.45, arm_y + 0.02)
                    scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] - 0.06, top_y - scene.anchor_y, 0.020, "GalvSteelDE", segs=6, cap_top=False)
                    scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] - 0.34, lc[2] + 0.06, 0.060, "StuccoTrimDE", segs=8, cap_top=True)
                    scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + 0.10, lc[2] + 0.20, 0.075, "StuccoTrimDE", segs=8, cap_top=True)
                n += 2
            # Terminal span: anchor the clipped segment end to the nearest grounded mast pair so corridor seams are covered.
            if terminal and dl > 4.5:
                tpx = cbx - tx * 0.9
                tpz = cbz - tz * 0.9
                if (not any(math.hypot(tpx - sx, tpz - sz) < 7.5 for sx, sz in seen)
                        and not any(math.hypot(tpx - sx, tpz - sz) < 14.0 for sx, sz in term_seen)):
                    bp_t = best_pair_anchors(tpx, tpz, nx, nz, 26.0)
                    if bp_t is not None:
                        e_pos, e_neg = bp_t
                        seen.append((tpx, tpz))
                        term_seen.append((tpx, tpz))
                        try:
                            ry_c = float(scene.fsb.surface_y(tpx, tpz, mode="road"))
                        except Exception:
                            ry_c = float(scene.ground_y(tpx, tpz))
                        if is_asphalt(scene.fsb, tpx, tpz):
                            y_base = ry_c
                        else:
                            y_base = max(ry_c, float(scene.ground_y(tpx, tpz)))
                        y_hi = y_base + 6.55
                        y_lo = y_base + 5.88
                        (x1w, z1w, y1w) = e_pos
                        (x2w, z2w, y2w) = e_neg
                        y1w = min(y1w, y_hi)
                        y2w = min(y2w, y_hi)
                        ox, oz = tx * 0.032, tz * 0.032
                        p0 = scene.to_local(x1w - ox, y1w, z1w - oz)
                        p1 = scene.to_local(x1w + ox, y1w, z1w + oz)
                        p2 = scene.to_local(x2w + ox, y2w, z2w + oz)
                        p3 = scene.to_local(x2w - ox, y2w, z2w - oz)
                        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "CatenaryWireDE")
                        d0 = scene.to_local(tpx - tx * 0.026, y_lo, tpz - tz * 0.026)
                        d1 = scene.to_local(tpx + tx * 0.026, y_lo, tpz + tz * 0.026)
                        d2 = scene.to_local(tpx + tx * 0.026, y_hi, tpz + tz * 0.026)
                        d3 = scene.to_local(tpx - tx * 0.026, y_hi, tpz - tz * 0.026)
                        scene.mesh.add_quad_auto_uv(d0, d1, d2, d3, "CatenaryWireDE")
                        for (ex, ez, ey) in ((x1w, z1w, y1w), (x2w, z2w, y2w)):
                            lc = scene.to_local(ex, ey, ez)
                            gy_a = float(scene.ground_y(ex, ez))
                            arm_y = gy_a + 8.80 - 0.65
                            top_y = max(ey + 0.45, arm_y + 0.02)
                            scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] - 0.06, top_y - scene.anchor_y, 0.020, "GalvSteelDE", segs=6, cap_top=False)
                            scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] - 0.34, lc[2] + 0.06, 0.060, "StuccoTrimDE", segs=8, cap_top=True)
                            scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + 0.10, lc[2] + 0.20, 0.075, "StuccoTrimDE", segs=8, cap_top=True)
                        n += 2
            acc += raw_dl
    return n


def _add_lawn_conform(scene, cells, lift=0.032, sub=1):
    """Terrain-hugging grass mesh from validated 6 m cells (2 triangles per patch, shared corners).
    Steep cells (corner dy > 0.55 m) are split 2x2 (~3 m micro-patches hugging the west slope); cliff cells >3.6 m skipped.
    """
    n_pieces = 0

    def gy(px, pz):
        try:
            return float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        except Exception:
            return float(scene.ground_y(px, pz))

    def emit_patch(x0, x1, z0, z1, y00, y10, y11, y01, grass_mat=None):
        nonlocal n_pieces
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if (is_asphalt(scene.fsb, x0, z0) or is_asphalt(scene.fsb, x1, z0)
                or is_asphalt(scene.fsb, x1, z1) or is_asphalt(scene.fsb, x0, z1)
                or is_asphalt(scene.fsb, mx, mz)):
            return
        if grass_mat is None:
            # deterministic lawn colour variation: sunlit / base / shaded patches
            hsh = int(abs(mx * 13.7 + mz * 7.3 + 0.5)) % 7
            if hsh in (0, 3):
                grass_mat = "GrassSunlitDE"
            else:
                grass_mat = "grass"
        p00 = scene.to_local(x0, y00 + lift, z0)
        p10 = scene.to_local(x1, y10 + lift, z0)
        p11 = scene.to_local(x1, y11 + lift, z1)
        p01 = scene.to_local(x0, y01 + lift, z1)
        # Cycle 11: shared 4-vertex terrain patch (2 tris) instead of 6 duplicated verts -> saves ~62 KiB
        e1 = (p10[0] - p00[0], p10[1] - p00[1], p10[2] - p00[2])
        e2 = (p11[0] - p00[0], p11[1] - p00[1], p11[2] - p00[2])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            ring = (p00, p10, p11, p01)
        else:
            ring = (p00, p01, p11, p10)
        vi = [scene.mesh.add_vert(*p) for p in ring]
        uvs4 = [(0.0, 0.0), (0.9, 0.0), (0.9, 0.9), (0.0, 0.9)]
        # ensure winding matches terrain-up check above
        scene.mesh.add_face([vi[0], vi[1], vi[2]], grass_mat, uvs=[uvs4[0], uvs4[1], uvs4[2]], smooth=True)
        scene.mesh.add_face([vi[0], vi[2], vi[3]], grass_mat, uvs=[uvs4[0], uvs4[2], uvs4[3]], smooth=True)
        n_pieces += 1

    for (x0, x1, z0, z1) in cells:
        cx0, cx1, cz0, cz1 = float(x0), float(x1), float(z0), float(z1)
        if cx1 - cx0 < 1.0 or cz1 - cz0 < 1.0:
            continue
        h00 = float(scene.fsb.hgt_at(cx0, cz0))
        h10 = float(scene.fsb.hgt_at(cx1, cz0))
        h11 = float(scene.fsb.hgt_at(cx1, cz1))
        h01 = float(scene.fsb.hgt_at(cx0, cz1))
        dy = max(h00, h10, h11, h01) - min(h00, h10, h11, h01)
        if dy > 3.6:
            # Cliff cells: 3x3 terrain-hugging sub-patches for the steepest banks (dy > 5 m), else 2x2
            n_s = 3 if dy > 5.0 else 2
            xs = [cx0 + (cx1 - cx0) * i / n_s for i in range(n_s + 1)]
            zs = [cz0 + (cz1 - cz0) * j / n_s for j in range(n_s + 1)]
            hs = [[float(scene.fsb.hgt_at(xs[i], zs[j])) for i in range(n_s + 1)] for j in range(n_s + 1)]
            for i in range(n_s):
                for j in range(n_s):
                    emit_patch(xs[i], xs[i + 1], zs[j], zs[j + 1],
                               hs[j][i], hs[j][i + 1], hs[j + 1][i + 1], hs[j + 1][i])
            continue
        if dy > 0.90:
            # 2x2 subdivision (~3 m) with midpoint heights sampled on FSB
            mx, mz = 0.5 * (cx0 + cx1), 0.5 * (cz0 + cz1)
            hm0 = float(scene.fsb.hgt_at(mx, cz0)); hm1 = float(scene.fsb.hgt_at(mx, cz1))
            h0m = float(scene.fsb.hgt_at(cx0, mz)); h1m = float(scene.fsb.hgt_at(cx1, mz))
            hmm = float(scene.fsb.hgt_at(mx, mz))
            xs = (cx0, mx, cx1); zs = (cz0, mz, cz1)
            hs = ((h00, hm0, h10), (h0m, hmm, h1m), (h01, hm1, h11))
            for i in range(2):
                for j in range(2):
                    emit_patch(xs[i], xs[i + 1], zs[j], zs[j + 1],
                               hs[j][i], hs[j][i + 1], hs[j + 1][i + 1], hs[j + 1][i])
        else:
            emit_patch(cx0, cx1, cz0, cz1, h00, h10, h11, h01)
    return n_pieces


def _emit_gravel_paths(scene, paths, half_w=1.0, lift=0.036):
    """Winding terrain-hugging park gravel walkways (smooth ribbons, 0 asphalt hits)."""
    n_seg = 0
    for path in paths:
        dens = _resample_polyline(path, step=2.2)
        n = len(dens)
        rows = []
        ok_pts = True
        for i in range(n):
            i0 = max(0, i - 1)
            i1 = min(n - 1, i + 1)
            dx = dens[i1][0] - dens[i0][0]
            dz = dens[i1][1] - dens[i0][1]
            dl = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / dl, dx / dl
            wx, wz = dens[i]
            left = (wx + nx * half_w, wz + nz * half_w)
            right = (wx - nx * half_w, wz - nz * half_w)
            if (is_asphalt(scene.fsb, wx, wz) or is_asphalt(scene.fsb, left[0], left[1])
                    or is_asphalt(scene.fsb, right[0], right[1])):
                ok_pts = False
                break
            yl = float(sample_ground_y(scene.fsb, left[0], left[1])) + lift
            yr = float(sample_ground_y(scene.fsb, right[0], right[1])) + lift
            rows.append((scene.to_local(left[0], yl, left[1]), scene.to_local(right[0], yr, right[1])))
        if not ok_pts or len(rows) < 2:
            continue
        for i in range(len(rows) - 1):
            l0, r0 = rows[i]
            l1, r1 = rows[i + 1]
            scene.mesh.add_quad_auto_uv(l0, r0, r1, l1, "KS055_GravelPathDE", force_up=True)
            n_seg += 1
        # Low rough-stone retaining edging on the uphill side where the bank rises > 0.75 m over 1.55 m
        for i in range(n - 1):
            am, bm = dens[i], dens[i + 1]
            dxm, dzm = bm[0] - am[0], bm[1] - am[1]
            dlm = math.hypot(dxm, dzm) or 1.0
            txm, tzm = dxm / dlm, dzm / dlm
            nxm, nzm = -tzm, txm
            mpx, mpz = 0.5 * (am[0] + bm[0]), 0.5 * (am[1] + bm[1])
            if is_asphalt(scene.fsb, mpx, mpz):
                continue
            gcm = 0.5 * (float(sample_ground_y(scene.fsb, am[0], am[1])) + float(sample_ground_y(scene.fsb, bm[0], bm[1])))
            glm = 0.5 * (float(sample_ground_y(scene.fsb, am[0] + nxm * 1.55, am[1] + nzm * 1.55))
                         + float(sample_ground_y(scene.fsb, bm[0] + nxm * 1.55, bm[1] + nzm * 1.55)))
            grm = 0.5 * (float(sample_ground_y(scene.fsb, am[0] - nxm * 1.55, am[1] - nzm * 1.55))
                         + float(sample_ground_y(scene.fsb, bm[0] - nxm * 1.55, bm[1] - nzm * 1.55)))
            side_w = None
            if glm - gcm > 0.75:
                side_w = 1.0
            elif grm - gcm > 0.75:
                side_w = -1.0
            if side_w is None:
                continue
            oxw, ozw = nxm * side_w * 1.18, nzm * side_w * 1.18
            # check wall footprint clear of asphalt
            ok_w = True
            for (wx_, wz_) in ((am[0] + oxw, am[1] + ozw), (bm[0] + oxw, bm[1] + ozw), (mpx + oxw, mpz + ozw)):
                if is_asphalt(scene.fsb, wx_, wz_):
                    ok_w = False
                    break
            if not ok_w:
                continue
            wx_w, wz_w = mpx + oxw, mpz + ozw
            gy_mid = 0.5 * (float(sample_ground_y(scene.fsb, wx_w, wz_w)) + gcm)
            lc0 = scene.to_local(wx_w, gy_mid, wz_w)
            yaw_l = math.atan2(tzm, txm)  # local X along path tangent in local coords (wx-ax, -(wz-az))
            # rough-stone block ~2.3 m long x 0.34 m thick x 0.42 m tall (mostly buried)
            _emit_local_box(scene, lc0[0], lc0[1], lc0[2] - 0.22, lc0[2] + 0.20, dlm + 0.08, 0.34, yaw_l, "concrete_conc")
            n_seg += 1
    return n_seg


def _resample_polyline(pts, step=2.5):
    out = []
    for i in range(len(pts) - 1):
        ax, az = float(pts[i][0]), float(pts[i][1])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    out.append((float(pts[-1][0]), float(pts[-1][1])))
    return out


def _add_zebra_site(scene, site):
    """RM_CrosswalkWhiteDE stripes at asphalt +0.020 m (RM decal exempt; clipped to valid asphalt)."""
    cx, cz = float(site["center"][0]), float(site["center"][1])
    a = math.radians(float(site["yaw"]))
    ux, uz = math.cos(a), math.sin(a)
    nx, nz = -uz, ux
    lo, hi = int(site["range"][0]), int(site["range"][1])
    n_bars = 0
    for kk in range(lo, hi + 1):
        scx = cx + nx * kk
        scz = cz + nz * kk
        if not is_asphalt(scene.fsb, scx, scz):
            continue
        pts = []
        ok = True
        for su, sv in ((1.0, 1.0), (1.0, -1.0), (-1.0, -1.0), (-1.0, 1.0)):
            wx = scx + ux * su * 1.75 + nx * sv * 0.25
            wz = scz + uz * su * 1.75 + nz * sv * 0.25
            if not is_asphalt(scene.fsb, wx, wz):
                ok = False
                break
            y = float(scene.fsb.surface_y(wx, wz, mode="road")) + 0.020
            pts.append((wx, y, wz))
        if ok:
            xs = [p[0] for p in pts]
            zs = [p[2] for p in pts]
            ys = [p[1] for p in pts]
            by = min(ys)
            bot = [p for p in pts if p[1] <= by + 0.05]
            sx = [p[0] for p in bot] + [min(xs), max(xs), min(xs), max(xs), (min(xs) + max(xs)) * 0.5]
            sz = [p[2] for p in bot] + [min(zs), max(zs), max(zs), min(zs), (min(zs) + max(zs)) * 0.5]
            fsb_min = min(float(scene.fsb.surface_y(qx, qz, mode="max_ground")) for qx, qz in zip(sx, sz))
            if by - fsb_min > 0.042:
                continue
            scene.mesh.add_quad_auto_uv(scene.to_local(*pts[0]), scene.to_local(*pts[1]),
                                       scene.to_local(*pts[2]), scene.to_local(*pts[3]),
                                       "RM_CrosswalkWhiteDE", force_up=True)
            n_bars += 1
    return n_bars


def _hedge_card(scene, px, py, pz, yaw_rad, tilt_rad, size, mat_c="BotanicalLeafMaskDE"):
    cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
    u_vec = (cy * ct, sy * ct, st)
    v_vec = (-sy, cy * 0.92, 0.92)
    c_loc = scene.to_local(px, py, pz)
    scene.add_foliage_card(c_loc, u_vec, v_vec, size * 0.56, size * 0.52, mat_name=mat_c)


def _add_hedge_light(scene, h, height=1.20, width=1.36):
    """Budget-conscious organic alphaMode=MASK hedge (buried dark core + leaf cards) along one clear segment.
    Conforms to FSB terrain along its length; core buried 0.22 m with leaf cards overlapping top.
    """
    x0, z0, x1, z1 = float(h["x0"]), float(h["z0"]), float(h["x1"]), float(h["z1"])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1.0:
        return 0
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = -uz, ux
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        wx = x0 + (x1 - x0) * t
        wz = z0 + (z1 - z0) * t
        if is_asphalt(scene.fsb, wx, wz):
            return 0
    rng = random.Random(int(abs(float(h["cx"]) * 13.0 + float(h["cz"]) * 7.0)) % 9973)
    core_w = width * 0.52
    hl = 0.5 * core_w
    n_st = max(3, int(round(L / 1.25)) + 1)
    stations = []
    for i in range(n_st):
        t = i / float(n_st - 1)
        wx = x0 + (x1 - x0) * t
        wz = z0 + (z1 - z0) * t
        gy = float(sample_ground_y(scene.fsb, wx, wz))
        h_cur = height * (0.95 + rng.uniform(-0.03, 0.03))
        y_bot = gy - 0.22
        y_top = gy + h_cur * 0.80
        stations.append((
            wx, wz, gy, h_cur,
            [(wx + nx * hl, y_bot, wz + nz * hl),
             (wx - nx * hl, y_bot, wz - nz * hl),
             (wx - nx * hl * 0.82, y_top, wz - nz * hl * 0.82),
             (wx + nx * hl * 0.82, y_top, wz + nz * hl * 0.82)],
        ))
    for i in range(len(stations) - 1):
        a0, b0, c0, d0 = stations[i][4]
        a1, b1, c1, d1 = stations[i + 1][4]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            la0 = scene.to_local(*pa0)
            lb0 = scene.to_local(*pb0)
            la1 = scene.to_local(*pa1)
            lb1 = scene.to_local(*pb1)
            idxs = [scene.mesh.add_vert(*p) for p in (la0, la1, lb1, lb0)]
            scene.mesh.add_face(idxs, "BotanicalLeafDarkDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    n_ct = max(2, int(round(L / 1.15)))
    for c in range(n_ct):
        t = (c + 0.5) / float(n_ct)
        wx = x0 + (x1 - x0) * t
        wz = z0 + (z1 - z0) * t
        gy = float(sample_ground_y(scene.fsb, wx, wz))
        for side in (-1.0, 1.0):
            for tier in (0.32, 0.74):
                lat = side * (0.5 * width * (1.0 - 0.12 * max(0.0, tier - 0.7) / 0.3) + rng.uniform(-0.04, 0.06))
                y_cur = gy + height * tier + rng.uniform(-0.04, 0.05)
                px = wx + nx * lat + ux * rng.uniform(-0.16, 0.16)
                pz = wz + nz * lat + uz * rng.uniform(-0.16, 0.16)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.55, 0.55)
                tilt_c = rng.uniform(-0.38, 0.38)
                mc = "BotanicalLeafMaskDE" if ((c + int(side + 2) + int(tier * 10)) % 4 != 0) else "BotanicalLeafDarkDE"
                _hedge_card(scene, px, y_cur, pz, yaw_c, tilt_c, 0.58 * rng.uniform(0.9, 1.12), mc)
        for frac in (-0.24, 0.24):
            lat = frac * width
            px = wx + nx * lat + ux * rng.uniform(-0.18, 0.18)
            pz = wz + nz * lat + uz * rng.uniform(-0.18, 0.18)
            y_cur = gy + height + rng.uniform(-0.03, 0.05)
            _hedge_card(scene, px, y_cur, pz, rng.uniform(0.0, math.tau),
                        math.pi * 0.5 + rng.uniform(-0.55, 0.55), 0.60 * rng.uniform(0.9, 1.12),
                        "BotanicalLeafMaskDE")
    for (ex, ez, sgn) in ((x0, z0, -1.0), (x1, z1, 1.0)):
        gy = float(sample_ground_y(scene.fsb, ex, ez))
        for iw in (-0.24, 0.0, 0.24):
            px = ex + ux * sgn * 0.08 + nx * iw * width
            pz = ez + uz * sgn * 0.08 + nz * iw * width
            for ih in (0.34, 0.78):
                _hedge_card(scene, px, gy + height * ih, pz,
                            math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.45, 0.45),
                            rng.uniform(-0.30, 0.30), 0.54, "BotanicalLeafMaskDE")
    return 1


def _make_nvv_roundel_tex(mat_bank):
    """Create a crisp 192x192 blue/white NVV roundel plate texture (baseline SOF0 JPEG) for the
    ticket cabinet side panels; registers it on the MatBank as a procedural ShopSign material."""
    key = "ShopSign_nvvroundel"
    path = os.path.join(mat_bank.cache_dir, "mk_ShopSign_nvvroundel.jpg")
    if not os.path.exists(path):
        os.makedirs(mat_bank.cache_dir, exist_ok=True)
        W = H = 192
        im = PIL.Image.new("RGB", (W, H), (246, 248, 250))
        dr = PIL.ImageDraw.Draw(im)
        dr.ellipse([8, 8, W - 9, H - 9], fill=(14, 68, 152))
        dr.ellipse([20, 20, W - 21, H - 21], outline=(250, 250, 250), width=4)
        try:
            font = PIL.ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 58)
        except Exception:
            font = PIL.ImageFont.load_default()
        txt = "NVV"
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) / 2.0 - bb[0], (H - th) / 2.0 - bb[1]), txt, font=font, fill=(250, 250, 250))
        im.save(path, format="JPEG", quality=86, optimize=True, progressive=False)
    mat_bank._proc_files[key] = path
    return key


def _add_facade_bracket(scene, wx, wz, nx, nz, y_beam, arm_len=5.0):
    """Cantilevered steel facade wall bracket: mounting plate on facade, twin-chord truss arm with
    vertical lattice struts, top finial + ceramic insulators and hanger rod at the tip (anchors the
    overhead catenary line onto the building wall at the rail-end portal)."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    yaw_l = math.atan2(-nz, nx)
    midx, midz = wx + nx * arm_len * 0.5, wz + nz * arm_len * 0.5
    tipx, tipz = wx + nx * arm_len, wz + nz * arm_len

    def lp(px, pz):
        c_ = scene.to_local(px, y_beam, pz)
        return c_[0], c_[1], c_[2]

    mc = lp(midx, midz)
    lc_wp = lp(wx, wz)
    # wall mounting plate (straddles facade: 0.04 inside wall .. 0.08 outside) + 4 anchor bolts
    lc_pl = lp(wx + nx * 0.02, wz + nz * 0.02)
    _emit_local_box(scene, lc_pl[0], lc_pl[1], lc_wp[2] - 0.36, lc_wp[2] + 0.76, 0.12, 0.34, yaw_l, "DarkMetalFrameDE")
    for (by_off, bz_off) in ((-0.12, 0.62), (0.12, 0.62), (-0.12, -0.22), (0.12, -0.22)):
        bxw = wx + nx * 0.095 - nz * by_off
        bzw = wz + nz * 0.095 + nx * by_off
        bc = lp(bxw, bzw)
        _emit_local_box(scene, bc[0], bc[1], bc[2] + bz_off - 0.025, bc[2] + bz_off + 0.025, 0.035, 0.045, yaw_l, "GalvSteelDE")
    # main lower chord at beam height + upper chord + vertical lattice struts
    _emit_local_box(scene, mc[0], mc[1], mc[2] - 0.065, mc[2] + 0.065, arm_len, 0.10, yaw_l, "DarkMetalFrameDE")
    _emit_local_box(scene, mc[0], mc[1], mc[2] + 0.55, mc[2] + 0.64, arm_len, 0.08, yaw_l, "DarkMetalFrameDE")
    for fr in (0.22, 0.46, 0.70, 0.90):
        px_, pz_ = wx + nx * arm_len * fr, wz + nz * arm_len * fr
        sc_ = lp(px_, pz_)
        _emit_local_box(scene, sc_[0], sc_[1], sc_[2] + 0.065, sc_[2] + 0.55, 0.06, 0.07, yaw_l, "DarkMetalFrameDE")
    # top finial + ceramic insulator stack + hanger rod at the arm tip
    tc = lp(tipx, tipz)
    scene.mesh.add_cylinder_world(tc[0], tc[1], tc[2] + 0.64, tc[2] + 0.84, 0.055, "GalvSteelDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(tc[0], tc[1], tc[2] - 0.34, tc[2] - 0.06, 0.060, "StuccoTrimDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(tc[0], tc[1], tc[2] - 0.46, tc[2] - 0.34, 0.075, "StuccoTrimDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(tc[0], tc[1], tc[2] - 0.95, tc[2] - 0.44, 0.018, "GalvSteelDE", segs=6, cap_top=False)
    # Cycle 11: diagonal galvanized guy wire from a high wall anchor down to the upper arm chord (0.62*arm_len)
    anc_y = lc_wp[2] + 2.35
    anc_x, anc_z = wx + nx * 0.10, wz + nz * 0.10
    arm_x, arm_z = wx + nx * arm_len * 0.62, wz + nz * arm_len * 0.62
    arm_y_w = y_beam + 0.62
    ac = lp(anc_x, anc_z)
    _emit_local_box(scene, ac[0], ac[1], anc_y - 0.10, anc_y + 0.10, 0.10, 0.28, yaw_l, "DarkMetalFrameDE")
    _emit_rod(scene, (anc_x, anc_y - 0.06, anc_z), (arm_x, arm_y_w, arm_z), 0.022, "GalvSteelDE", sides=6)
    _emit_local_box(scene, ac[0], ac[1], anc_y + 0.10, anc_y + 0.19, 0.09, 0.09, yaw_l, "FurnDE_AnthraciteSteel")
    # Cycle 12: mid-span turnbuckle sleeve + end collars on the diagonal guy wire
    g0 = (anc_x, anc_y - 0.06, anc_z)
    g1 = (arm_x, arm_y_w, arm_z)
    gdx, gdy, gdz = g1[0] - g0[0], g1[1] - g0[1], g1[2] - g0[2]
    gl = math.sqrt(gdx * gdx + gdy * gdy + gdz * gdz) or 1.0
    gux, guy, guz = gdx / gl, gdy / gl, gdz / gl
    gmx, gmy, gmz = 0.5 * (g0[0] + g1[0]), 0.5 * (g0[1] + g1[1]), 0.5 * (g0[2] + g1[2])

    def _gp(t_off):
        return (gmx + gux * t_off, gmy + guy * t_off, gmz + guz * t_off)

    _emit_rod(scene, _gp(-0.21), _gp(0.21), 0.050, "FurnDE_AnthraciteSteel", sides=6)
    for _to0, _to1 in ((-0.25, -0.19), (0.19, 0.25)):
        _emit_rod(scene, _gp(_to0), _gp(_to1), 0.068, "GalvSteelDE", sides=6)
    return 1


def _make_nvv_liniennetz_tex(mat_bank):
    """Create a crisp labelled NVV Liniennetz / platform-map board texture (176x235 baseline SOF0 JPEG)
    with colour-coded tram routes 1/4/5/6/7, route numeral badges, Erzbergerstr. station label and footer."""
    key = "ShopSign_nvvliniennetz"
    path = os.path.join(mat_bank.cache_dir, "mk_ShopSign_nvvliniennetz.jpg")
    if not os.path.exists(path):
        os.makedirs(mat_bank.cache_dir, exist_ok=True)
        W, H = 176, 235
        im = PIL.Image.new("RGB", (W, H), (246, 248, 250))
        dr = PIL.ImageDraw.Draw(im)

        def _fnt(sz):
            try:
                return PIL.ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
            except Exception:
                return PIL.ImageFont.load_default()

        dr.rectangle([0, 0, W, 30], fill=(14, 68, 152))
        dr.text((6, 5), "NVV LINIENNETZ", font=_fnt(13), fill=(250, 250, 250))
        lines = [
            ((230, 40, 40), "1", [(14, 56), (86, 56), (160, 56)]),
            ((20, 140, 60), "4", [(14, 86), (100, 86), (100, 126), (160, 126)]),
            ((235, 135, 20), "5", [(14, 114), (62, 114), (62, 162), (160, 162)]),
            ((20, 90, 200), "6", [(14, 142), (42, 142), (42, 190), (160, 190)]),
            ((130, 50, 170), "7", [(14, 170), (104, 170), (104, 208), (160, 208)]),
        ]
        for col, num, pts in lines:
            dr.line(pts, fill=col, width=5, joint="curve")
            bx, by = pts[0]
            r = 10
            dr.ellipse([bx - r, by - r, bx + r, by + r], fill=(250, 250, 250), outline=col, width=2)
            f = _fnt(12)
            bb = dr.textbbox((0, 0), num, font=f)
            dr.text((bx - (bb[2] - bb[0]) / 2.0 - bb[0], by - (bb[3] - bb[1]) / 2.0 - bb[1]),
                    num, font=f, fill=col)
        dr.rectangle([58, 40, 146, 66], fill=(255, 255, 255), outline=(14, 68, 152), width=2)
        dr.text((63, 45), "Erzbergerstr.", font=_fnt(10), fill=(20, 28, 40))
        dr.ellipse([76, 48, 85, 57], fill=(14, 68, 152))
        dr.rectangle([0, H - 15, W, H], fill=(14, 68, 152))
        dr.text((6, H - 14), "NVV Kassel  Tram 1-8", font=_fnt(9), fill=(250, 250, 250))
        im.save(path, format="JPEG", quality=78, optimize=True, progressive=False, subsampling=2)
    mat_bank._proc_files[key] = path
    return key


def _add_small_boulder(scene, x, z, yaw_deg, base_y, sx=0.46, sy=0.38, height=0.34):
    """Low off-path rough granite boulder: buried concrete skirt + rotated granite cap stone."""
    rad = math.radians(float(yaw_deg))
    cc = scene.to_local(x, base_y, z)
    yaw_l = math.atan2(math.sin(rad), math.cos(rad))
    _emit_local_box(scene, cc[0], cc[1], cc[2] - 0.18, cc[2] + height * 0.55, sx, sy, yaw_l, "concrete_conc")
    _emit_local_box(scene, cc[0] + 0.04, cc[1] - 0.03, cc[2] + 0.02, cc[2] + height, sx * 0.72, sy * 0.72,
                    yaw_l + 0.22, "granite_de")
    return 1


def _add_ticket_cabinet(scene, cx, cz, along_yaw_deg, base_y, nvv_mat=None, roundel_mat=None, nfc_mat=None, map_mat=None):
    """Grounded NVV ticket machine cabinet on plat0: anthracite pedestal, sloped weather hood,
    recessed NFV/blue ticket graphic + yellow validator pad + coin/ticket slots on both faces,
    NVV header plates and blue NVV roundel service panels on the side faces."""
    rad = math.radians(float(along_yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    z0 = float(base_y)
    cc = scene.to_local(cx, z0, cz)
    lx, ly, zg = cc[0], cc[1], cc[2]
    c0, s0 = c, s
    yaw_local = math.atan2(s, c)
    # buried plinth + widening concrete base step + cabinet body (0.54 wide, 0.40 deep, 1.58 m tall)
    _emit_local_box(scene, lx, ly, zg - 0.14, zg + 0.06, 0.62, 0.48, yaw_local, "concrete_conc", uv_scale=1.6)
    # Cycle 11: low accessible concrete step (0.74 x 0.60 x 0.14 m rim, top 0.035 m above platform)
    _emit_local_box(scene, lx, ly, zg - 0.12, zg + 0.035, 0.74, 0.60, yaw_local, "granite_de", uv_scale=1.4)
    _emit_local_box(scene, lx, ly, zg + 0.035, zg + 0.06, 0.64, 0.50, yaw_local, "granite_de", uv_scale=1.4)
    _emit_local_box(scene, lx, ly, zg + 0.05, zg + 1.58, 0.54, 0.40, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    # Cycle 10: four-sided sloped burgundy hood (rim 0.70x0.60 at 1.58 -> ridge 0.58x0.46 at 1.74) + anthracite cap
    _rx0, _ry0, _rx1, _ry1 = 0.35, 0.30, 0.29, 0.23
    _hlo, _hhi = 1.58, 1.74

    def _hpt(ax, ay, dz):
        return (lx + ax * c0 - ay * s0, ly + ax * s0 + ay * c0, zg + dz)

    def _hn(nxl, nyl, nz):
        return (nxl * c0 - nyl * s0, nxl * s0 + nyl * c0, nz)

    def _hquad(pts, mat, nref):
        e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
        e2 = (pts[3][0] - pts[0][0], pts[3][1] - pts[0][1], pts[3][2] - pts[0][2])
        cn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        if cn[0] * nref[0] + cn[1] * nref[1] + cn[2] * nref[2] < 0.0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    _A = [_hpt(-_rx0, -_ry0, _hlo), _hpt(_rx0, -_ry0, _hlo), _hpt(_rx0, _ry0, _hlo), _hpt(-_rx0, _ry0, _hlo)]
    _B = [_hpt(-_rx1, -_ry1, _hhi), _hpt(_rx1, -_ry1, _hhi), _hpt(_rx1, _ry1, _hhi), _hpt(-_rx1, _ry1, _hhi)]
    _hquad([_A[0], _A[1], _B[1], _B[0]], "FurnDE_BurgundySteel", _hn(0, -1, 0.5))
    _hquad([_A[1], _A[2], _B[2], _B[1]], "FurnDE_BurgundySteel", _hn(1, 0, 0.5))
    _hquad([_A[2], _A[3], _B[3], _B[2]], "FurnDE_BurgundySteel", _hn(0, 1, 0.5))
    _hquad([_A[3], _A[0], _B[0], _B[3]], "FurnDE_BurgundySteel", _hn(-1, 0, 0.5))
    _hquad([_B[0], _B[1], _B[2], _B[3]], "FurnDE_AnthraciteSteel", (0.0, 0.0, 1.0))
    _emit_local_box(scene, lx, ly, zg + 1.38, zg + 1.56, 0.56, 0.42, yaw_local, "SignBackDE", uv_scale=1.0)
    # side service panels (protruding 0.010 m on +-X side faces) + roundel plates
    for sgn in (1.0, -1.0):
        _emit_local_box(scene, lx + sgn * 0.28 * c0, ly + sgn * 0.28 * s0,
                        zg + 0.30, zg + 1.36, 0.020, 0.30, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.2)
        # screen recess (blue-grey glass) + yellow tactile ticket slot strip + validator pad
        ly_off = sgn * (0.20 + 0.006)
        nrm = (-s * sgn, 0.0, -c * sgn)
        for (u0, u1, v0, v1, mat, dz_lo, dz_hi) in (
            (-0.20, 0.20, 0.0, 0.0, "THA7WindowAtlasDE", 1.02, 1.34),
            (-0.21, 0.21, 0.0, 0.0, "TactilePavingDE", 0.90, 0.97),
            (-0.15, 0.15, 0.0, 0.0, "GalvSteelDE", 0.66, 0.76),
        ):
            wpts = []
            for (ul, zl) in ((u0, base_y + dz_lo), (u1, base_y + dz_lo), (u1, base_y + dz_hi), (u0, base_y + dz_hi)):
                wx = cx + ul * c - ly_off * s
                wz = cz - (ul * s + ly_off * c)
                wpts.append((wx, zl, wz))
            _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], mat, nrm)
        # Cycle 11: raised anthracite slot bezel framing the GalvSteel coin/ticket plate + dark coin-return recess
        ly_b = sgn * (0.20 + 0.016)
        for (bu0, bu1, bz0, bz1) in (
            (-0.175, 0.175, 0.775, 0.800),
            (-0.175, 0.175, 0.620, 0.645),
            (-0.175, -0.150, 0.645, 0.775),
            (0.150, 0.175, 0.645, 0.775),
        ):
            bpts = []
            for (ul, zl) in ((bu0, base_y + bz0), (bu1, base_y + bz0), (bu1, base_y + bz1), (bu0, base_y + bz1)):
                wx = cx + ul * c - ly_b * s
                wz = cz - (ul * s + ly_b * c)
                bpts.append((wx, zl, wz))
            _emit_world_quad(scene, bpts[0], bpts[1], bpts[2], bpts[3], "FurnDE_AnthraciteSteel", nrm)
        # coin-return recess + instruction strip below validator pad
        ly_r = sgn * (0.20 + 0.010)
        for (ru0, ru1, rz0, rz1, rmat) in ((-0.10, 0.10, 0.455, 0.545, "plinth_dark_de"),
                                           (-0.12, 0.12, 0.410, 0.435, "GalvSteelDE")):
            rpts = []
            for (ul, zl) in ((ru0, base_y + rz0), (ru1, base_y + rz0), (ru1, base_y + rz1), (ru0, base_y + rz1)):
                wx = cx + ul * c - ly_r * s
                wz = cz - (ul * s + ly_r * c)
                rpts.append((wx, zl, wz))
            _emit_world_quad(scene, rpts[0], rpts[1], rpts[2], rpts[3], rmat, nrm)
        # Cycle 12: contactless/NFC decal strip ("NVV KONTAKTLOS") below the bezel on both faces
        if nfc_mat is not None:
            ly_n = sgn * (0.20 + 0.013)
            npts = []
            for (ul, zl) in ((-0.15, base_y + 0.812), (0.15, base_y + 0.812), (0.15, base_y + 0.885), (-0.15, base_y + 0.885)):
                wx = cx + ul * c - ly_n * s
                wz = cz - (ul * s + ly_n * c)
                npts.append((wx, zl, wz))
            _emit_world_quad(scene, npts[0], npts[1], npts[2], npts[3], nfc_mat, nrm)
        # Cycle 12/13: Liniennetz / platform map board on both side service panels (below the NVV roundel)
        ax_m = sgn * 0.293

        def _mp(ay, dz):
            return (cx + ax_m * c - ay * s, base_y + dz, cz - (ax_m * s + ay * c))

        nmap = (sgn * c, 0.0, -sgn * s)
        if map_mat is not None:
            # Cycle 14: thin dark mounting frame around the map panel (4 bezel strips + 4 corner fasteners, proud of the board)
            ax_f = sgn * 0.2965

            def _mf(ay, dz):
                return (cx + ax_f * c - ay * s, base_y + dz, cz - (ax_f * s + ay * c))

            for (ay0, ay1, dz0, dz1) in (
                (-0.135, 0.135, 0.704, 0.722),   # top rail
                (-0.135, 0.135, 0.348, 0.366),   # bottom rail
                (-0.135, -0.117, 0.366, 0.704),  # left rail
                (0.117, 0.135, 0.366, 0.704),    # right rail
            ):
                if sgn > 0:
                    _emit_world_quad(scene, _mf(ay0, dz0), _mf(ay1, dz0), _mf(ay1, dz1), _mf(ay0, dz1), "FurnDE_AnthraciteSteel", nmap)
                else:
                    _emit_world_quad(scene, _mf(ay1, dz0), _mf(ay0, dz0), _mf(ay0, dz1), _mf(ay1, dz1), "FurnDE_AnthraciteSteel", nmap)
            ax_g = sgn * 0.299

            def _mg(ay, dz):
                return (cx + ax_g * c - ay * s, base_y + dz, cz - (ax_g * s + ay * c))

            for (ca_y, ca_z) in ((-0.126, 0.713), (0.126, 0.713), (-0.126, 0.357), (0.126, 0.357)):
                p_a = _mg(ca_y - 0.010, ca_z - 0.010)
                p_b = _mg(ca_y + 0.010, ca_z - 0.010)
                p_c = _mg(ca_y + 0.010, ca_z + 0.010)
                p_d = _mg(ca_y - 0.010, ca_z + 0.010)
                if sgn > 0:
                    _emit_world_quad(scene, p_a, p_b, p_c, p_d, "GalvSteelDE", nmap)
                else:
                    _emit_world_quad(scene, p_b, p_a, p_d, p_c, "GalvSteelDE", nmap)
            # labelled NVV Liniennetz graphic texture (route badges 1/4/5/6/7 + Erzbergerstr. label)
            if sgn > 0:
                _emit_world_quad(scene, _mp(-0.12, 0.36), _mp(0.12, 0.36), _mp(0.12, 0.68), _mp(-0.12, 0.68),
                                 map_mat, nmap, uv=(0.0, 0.0, 1.0, 1.0))
            else:
                _emit_world_quad(scene, _mp(0.12, 0.36), _mp(-0.12, 0.36), _mp(-0.12, 0.68), _mp(0.12, 0.68),
                                 map_mat, nmap, uv=(0.0, 0.0, 1.0, 1.0))
        else:
            # fallback schematic white board + blue header + route bars
            if sgn > 0:
                _emit_world_quad(scene, _mp(-0.12, 0.36), _mp(0.12, 0.36), _mp(0.12, 0.68), _mp(-0.12, 0.68), "StuccoTrimDE", nmap)
            else:
                _emit_world_quad(scene, _mp(0.12, 0.36), _mp(-0.12, 0.36), _mp(-0.12, 0.68), _mp(0.12, 0.68), "StuccoTrimDE", nmap)
            ax_d = sgn * 0.297

            def _md(ay, dz):
                return (cx + ax_d * c - ay * s, base_y + dz, cz - (ax_d * s + ay * c))

            for (ay0, ay1, dz0, dz1, dmat) in (
                (-0.12, 0.12, 0.62, 0.68, "NVVBlueDE"),
                (-0.10, 0.10, 0.50, 0.515, "NVVBlueDE"),
                (-0.04, 0.04, 0.39, 0.61, "TactilePavingDE"),
                (0.05, 0.05, 0.39, 0.52, "RedSteelDE"),
                (-0.09, 0.09, 0.43, 0.445, "GalvSteelDE"),
            ):
                if sgn > 0:
                    _emit_world_quad(scene, _md(ay0, dz0), _md(ay1, dz0), _md(ay1, dz1), _md(ay0, dz1), dmat, nmap)
                else:
                    _emit_world_quad(scene, _md(ay1, dz0), _md(ay0, dz0), _md(ay0, dz1), _md(ay1, dz1), dmat, nmap)
        # blue NVV header plate above screen on both faces (proud of the SignBack fascia to avoid z-fighting)
        if nvv_mat is not None:
            ly_off = sgn * (0.20 + 0.017)
            wpts = []
            for (ul, zl) in ((-0.17, base_y + 1.40), (0.17, base_y + 1.40), (0.17, base_y + 1.52), (-0.17, base_y + 1.52)):
                wx = cx + ul * c - ly_off * s
                wz = cz - (ul * s + ly_off * c)
                wpts.append((wx, zl, wz))
            _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], nvv_mat, nrm)
        # Cycle 10: blue NVV roundel plate on both side service panels
        if roundel_mat is not None:
            hy_r = 0.145
            ax_r = sgn * 0.292
            dz_a, dz_b = 1.04, 1.33

            def _rpt(ay, dz):
                wx = cx + ax_r * c - ay * s
                wz = cz - (ax_r * s + ay * c)
                return (wx, base_y + dz, wz)

            if sgn > 0:
                ay_l, ay_r = -hy_r, hy_r
            else:
                ay_l, ay_r = hy_r, -hy_r
            p0 = _rpt(ay_l, dz_a)
            p1 = _rpt(ay_r, dz_a)
            p2 = _rpt(ay_r, dz_b)
            p3 = _rpt(ay_l, dz_b)
            _emit_world_quad(scene, p0, p1, p2, p3, roundel_mat, (sgn * c, 0.0, -sgn * s))
    scene.prop_anchors.append({
        "kind": "ticket_cabinet", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(z0, 3), "anchor_y": round(z0, 3),
        "bottom_y": round(z0 - 0.14, 3), "embed_m": 0.14,
    })
    scene.register_collision_box(
        f"{scene.name}_cab_{len(scene.collision_boxes) + 1:02d}", "ticket_cabinet",
        cx, cz, 0.76, 0.62, float(along_yaw_deg), z0 - 0.02, 1.76,
    )
    return 1


def _ensure_fountain_water_mat(mat_bank):
    """Create translucent blue water material (glTF alphaMode=BLEND, alpha 0.62) so fountain water
    is never exported opaque; registered on MatBank so every scene reuses the same Blender material."""
    try:
        import bpy
    except Exception:
        return
    if "FountainWaterDE" in bpy.data.materials:
        mat_bank._blender_mats["FountainWaterDE"] = "FountainWaterDE"
        return
    mat = bpy.data.materials.new(name="FountainWaterDE")
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "show_transparent_back"):
        mat.show_transparent_back = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.12, 0.42, 0.56, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Metallic"].default_value = 0.16
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.85
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.8
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    bsdf.inputs["Alpha"].default_value = 0.62
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat_bank._blender_mats["FountainWaterDE"] = "FountainWaterDE"


def _add_departure_display(scene, cx, cz, along_yaw_deg, base_y, header_mat, board_w=1.10, board_h=0.86):
    """Grounded single-post live departure display on plat1: anthracite casing, burgundy rain hood,
    blue ABFAHRTEN header strip + NVV timetable screen faces on both sides."""
    rad = math.radians(float(along_yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    z0 = float(base_y)
    cc = scene.to_local(cx, z0, cz)
    lx, ly, zg = cc[0], cc[1], cc[2]
    yaw_local = math.atan2(s, c)
    # buried concrete collar + steel post
    _emit_local_box(scene, lx, ly, zg - 0.16, zg + 0.08, 0.44, 0.44, yaw_local, "concrete_conc", uv_scale=1.4)
    _emit_local_box(scene, lx, ly, zg + 0.02, zg + 2.24, 0.11, 0.11, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.2)
    bz_a = z0 + 1.04
    bz_b = bz_a + board_h
    # casing box + burgundy hood
    _emit_local_box(scene, lx, ly, zg + (bz_a - z0), zg + (bz_b - z0), board_w + 0.07, 0.16, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    _emit_local_box(scene, lx, ly, zg + (bz_b - z0), zg + (bz_b - z0) + 0.055, board_w + 0.17, 0.27, yaw_local, "FurnDE_BurgundySteel", uv_scale=1.0)
    hw_b = board_w * 0.5 - 0.035
    for sgn in (1.0, -1.0):
        ly_off = sgn * (0.08 + 0.006)
        nrm = (-s * sgn, 0.0, -c * sgn)
        # header strip (blue ABFAHRTEN)
        for (z_lo, z_hi, mat, uv) in (
            (bz_b - 0.30, bz_b - 0.075, header_mat, (0.0, 0.0, 1.0, 1.0)),
            (bz_a + 0.055, bz_b - 0.33, "FurnDE_NVV_Timetable", (0.0, 0.0, 1.0, 1.0)),
        ):
            wpts = []
            for lxb, lzb in ((-hw_b, z_lo), (hw_b, z_lo), (hw_b, z_hi), (-hw_b, z_hi)):
                wx = cx + lxb * c - ly_off * s
                wz = cz - (lxb * s + ly_off * c)
                wpts.append((wx, lzb, wz))
            _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], mat, nrm, uv=uv)
    scene.prop_anchors.append({
        "kind": "departure_display", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(z0, 3), "anchor_y": round(z0, 3),
        "bottom_y": round(z0 - 0.16, 3), "embed_m": 0.16,
    })
    scene.register_collision_box(
        f"{scene.name}_dep_{len(scene.collision_boxes) + 1:02d}", "departure_display",
        cx, cz, 0.34, 1.12, float(along_yaw_deg), z0, 2.28,
    )
    return 1


def _add_fountain(scene, fx, fz, base_y, radius=1.02):
    """Grounded octagonal stone drinking fountain: granite-rimmed basin with water, central pedestal,
    upper dish and thin jet (water = solid FountainWaterDE; basin = concrete_conc + granite rim)."""
    n_seg = 8
    y_bot = base_y - 0.12
    y_rim = base_y + 0.44
    y_water = base_y + 0.34
    y_in = base_y + 0.04
    off = math.pi / 8.0
    angs = [off + math.tau * k / n_seg for k in range(n_seg)]

    def wp(rad_, y, la):
        return scene.to_local(fx + math.cos(la) * rad_, y, fz - math.sin(la) * rad_)

    ro, ri = radius, radius - 0.16
    outer_b = [wp(ro, y_bot, a) for a in angs]
    outer_t = [wp(ro, y_rim, a) for a in angs]
    inner_t = [wp(ri, y_rim, a) for a in angs]
    inner_b = [wp(ri - 0.01, y_in, a) for a in angs]
    water_v = [wp(ri, y_water, a) for a in angs]
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        idxs = [scene.mesh.add_vert(*p) for p in (outer_b[k], outer_b[kn], outer_t[kn], outer_t[k])]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=[(0, 0), (0.7, 0), (0.7, 0.25), (0, 0.25)])
        scene.mesh.add_quad_auto_uv(outer_t[k], outer_t[kn], inner_t[kn], inner_t[k], "granite_de", uv_scale=1.2, force_up=True)
        idxs = [scene.mesh.add_vert(*p) for p in (inner_t[k], inner_t[kn], inner_b[kn], inner_b[k])]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=[(0, 0), (0.5, 0), (0.5, 0.18), (0, 0.18)])
    # dark submerged basin floor (0.24 m below water surface, above ground) then translucent water disc
    floor_v = [wp(ri, y_water - 0.24, a) for a in angs]
    f_idx = [scene.mesh.add_vert(*p) for p in floor_v]
    scene.mesh.add_face(f_idx, "plinth_dark_de", uvs=[(0.5 + 0.42 * math.cos(a), 0.5 + 0.42 * math.sin(a)) for a in angs])
    w_idx = [scene.mesh.add_vert(*p) for p in water_v]
    w_uv = [(0.5 + 0.46 * math.cos(a), 0.5 + 0.46 * math.sin(a)) for a in angs]
    scene.mesh.add_face(w_idx, "FountainWaterDE", uvs=w_uv)
    # central octagonal pedestal + upper dish + jet
    ctr = scene.to_local(fx, base_y, fz)
    lx, ly, zg = ctr[0], ctr[1], ctr[2]
    scene.mesh.add_cylinder_world(lx, ly, zg - 0.18, zg + 1.00, 0.22, "granite_de", segs=8, cap_top=True, cap_bottom=False)
    y_dish_b = base_y + 0.94
    y_dish_t = base_y + 1.06
    y_dish_w = base_y + 1.03
    dr_o, dr_i = 0.44, 0.33
    d_out_b = [wp(dr_o, y_dish_b, a) for a in angs]
    d_out_t = [wp(dr_o, y_dish_t, a) for a in angs]
    d_in_t = [wp(dr_i, y_dish_t, a) for a in angs]
    d_water = [wp(dr_i, y_dish_w, a) for a in angs]
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        idxs = [scene.mesh.add_vert(*p) for p in (d_out_b[k], d_out_b[kn], d_out_t[kn], d_out_t[k])]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=[(0, 0), (0.3, 0), (0.3, 0.12), (0, 0.12)])
        scene.mesh.add_quad_auto_uv(d_out_t[k], d_out_t[kn], d_in_t[kn], d_in_t[k], "granite_de", uv_scale=1.4, force_up=True)
    dw_idx = [scene.mesh.add_vert(*p) for p in d_water]
    dw_uv = [(0.5 + 0.46 * math.cos(a), 0.5 + 0.46 * math.sin(a)) for a in angs]
    scene.mesh.add_face(dw_idx, "FountainWaterDE", uvs=dw_uv)
    scene.mesh.add_cylinder_world(lx, ly, zg + 1.03, zg + 1.52, 0.045, "FountainWaterDE", segs=6, cap_top=True, cap_bottom=False)
    # Cycle 9: bronze drinking spout arm (+X), drip tip, valve knob and jet collar
    _emit_local_box(scene, lx + 0.34, ly, zg + 0.80, zg + 0.845, 0.28, 0.045, 0.0, "BronzeSpoutDE", uv_scale=1.5)
    scene.mesh.add_cylinder_world(lx + 0.47, ly, zg + 0.72, zg + 0.84, 0.018, "BronzeSpoutDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx + 0.20, ly, zg + 0.845, zg + 0.93, 0.030, "BronzeSpoutDE", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, zg + 1.03, zg + 1.075, 0.072, "BronzeSpoutDE", segs=10, cap_top=True)
    scene.prop_anchors.append({
        "kind": "fountain", "pos_xz": (round(fx, 2), round(fz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y - 0.12, 3), "embed_m": 0.12,
    })
    scene.register_collision_box(
        f"{scene.name}_fountain_{len(scene.collision_boxes) + 1:02d}", "fountain",
        fx, fz, 2.0 * radius + 0.06, 2.0 * radius + 0.06, 0.0, base_y, 1.56,
    )
    return 1


def _add_park_totem(scene, fx, fz, yaw_deg, base_y, sign_mat, width=1.00):
    """Grounded Nordstadtpark wayfinding totem: concrete foot, anthracite post, burgundy header board
    with readable double-sided NORDSTADTPARK sign faces and dark cap."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    cc = scene.to_local(fx, base_y, fz)
    lx, ly, zg = cc[0], cc[1], cc[2]
    yaw_local = math.atan2(s, c)
    _emit_local_box(scene, lx, ly, zg - 0.12, zg + 0.05, 0.32, 0.32, yaw_local, "concrete_conc", uv_scale=1.4)
    _emit_local_box(scene, lx, ly, zg - 0.02, zg + 2.06, 0.085, 0.085, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.2)
    _emit_local_box(scene, lx, ly, zg + 1.74, zg + 2.06, width, 0.10, yaw_local, "FurnDE_BurgundySteel", uv_scale=0.9)
    _emit_local_box(scene, lx, ly, zg + 2.06, zg + 2.11, width + 0.06, 0.14, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    hw = width * 0.5 - 0.04
    z_lo, z_hi = base_y + 1.78, base_y + 2.02
    for sgn in (1.0, -1.0):
        ly_off = sgn * (0.05 + 0.006)
        wpts = []
        for lxb, lzb in ((-hw, z_lo), (hw, z_lo), (hw, z_hi), (-hw, z_hi)):
            wx = fx + lxb * c - ly_off * s
            wz = fz - (lxb * s + ly_off * c)
            wpts.append((wx, lzb, wz))
        _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], sign_mat, (-s * sgn, 0.0, -c * sgn))
    scene.prop_anchors.append({
        "kind": "wayfinding_totem", "pos_xz": (round(fx, 2), round(fz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y - 0.12, 3), "embed_m": 0.12,
    })
    scene.register_collision_box(
        f"{scene.name}_parktot_{len(scene.collision_boxes) + 1:02d}", "wayfinding_totem",
        fx, fz, 0.32, 0.32, float(yaw_deg), base_y, 2.11,
    )
    return 1


def _add_fountain_plaque(scene, fx, fz, yaw_deg, base_y, sign_mat, width=0.62):
    """Compact grounded drinking-spout plaque beside the park fountain: concrete foot, anthracite
    post, burgundy board with readable double-sided TRINKBRUNNEN sign faces and dark cap."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    cc = scene.to_local(fx, base_y, fz)
    lx, ly, zg = cc[0], cc[1], cc[2]
    yaw_local = math.atan2(s, c)
    _emit_local_box(scene, lx, ly, zg - 0.12, zg + 0.05, 0.26, 0.26, yaw_local, "concrete_conc", uv_scale=1.4)
    _emit_local_box(scene, lx, ly, zg - 0.02, zg + 0.86, 0.075, 0.075, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.2)
    _emit_local_box(scene, lx, ly, zg + 0.82, zg + 1.04, width, 0.075, yaw_local, "FurnDE_BurgundySteel", uv_scale=0.9)
    _emit_local_box(scene, lx, ly, zg + 1.04, zg + 1.08, width + 0.04, 0.105, yaw_local, "FurnDE_AnthraciteSteel", uv_scale=1.0)
    hw = width * 0.5 - 0.03
    z_lo, z_hi = base_y + 0.87, base_y + 1.00
    for sgn in (1.0, -1.0):
        ly_off = sgn * (0.0375 + 0.006)
        wpts = []
        for lxb, lzb in ((-hw, z_lo), (hw, z_lo), (hw, z_hi), (-hw, z_hi)):
            wx = fx + lxb * c - ly_off * s
            wz = fz - (lxb * s + ly_off * c)
            wpts.append((wx, lzb, wz))
        _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], sign_mat, (-s * sgn, 0.0, -c * sgn))
    scene.prop_anchors.append({
        "kind": "fountain_plaque", "pos_xz": (round(fx, 2), round(fz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y - 0.12, 3), "embed_m": 0.12,
    })
    scene.register_collision_box(
        f"{scene.name}_plq_{len(scene.collision_boxes) + 1:02d}", "fountain_plaque",
        fx, fz, width + 0.06, 0.14, float(yaw_deg), base_y, 1.08,
    )
    return 1


def _add_station_sign(scene, cx, cz, along_yaw_deg, base_y, sign_mat, board_w=1.52, board_h=0.44):
    """Grounded Erzbergerstrasse station name board: 2 galvanized posts + burgundy steel header with readable sign faces."""
    rad = math.radians(float(along_yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def pt(lx, ly, lz):
        wx = cx + lx * c - ly * s
        wz = cz - (lx * s + ly * c)
        return scene.to_local(wx, lz, wz)

    z0 = float(base_y)
    hw_b = board_w * 0.5
    post_h = 2.62
    for px in (-hw_b + 0.16, hw_b - 0.16):
        lp = pt(px, 0.0, z0 - 0.18)
        scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.18 + post_h, 0.038, "GalvSteelDE", segs=8, cap_top=True)
        # foot collar
        scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.07, 0.075, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
        lp2 = pt(px, 0.0, z0 - 0.16)
        scene.mesh.add_cylinder_world(lp2[0], lp2[1], lp2[2], lp2[2] + 0.16, 0.090, "concrete_conc", segs=8, cap_top=True)
    # header casing box (burgundy steel)
    bz_a = z0 + 1.98
    bz_b = bz_a + board_h
    t = 0.055
    pA = pt(-hw_b, -t, bz_a); pB = pt(hw_b, t, bz_b)
    scene.mesh.add_box_world(
        (min(pA[0], pB[0]), min(pA[1], pB[1]), min(pA[2], pB[2])),
        (max(pA[0], pB[0]), max(pA[1], pB[1]), max(pA[2], pB[2])),
        "FurnDE_BurgundySteel", uv_scale=0.8,
    )
    # readable sign faces on both sides (viewer at +Y local looks -Y; and reverse)
    for ly_off, sgn in ((t + 0.004, 1.0), (-t - 0.004, -1.0)):
        tp_f = [pt(-hw_b + 0.05, ly_off, bz_a + 0.04), pt(hw_b - 0.05, ly_off, bz_a + 0.04),
                pt(hw_b - 0.05, ly_off, bz_b - 0.04), pt(-hw_b + 0.05, ly_off, bz_b - 0.04)]
        if sgn > 0:
            pts_ = (tp_f[1], tp_f[0], tp_f[3], tp_f[2])
            uvs_ = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        else:
            pts_ = (tp_f[0], tp_f[1], tp_f[2], tp_f[3])
            uvs_ = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        # orient normal outward using world normal
        nwx, nwz = s * sgn, c * sgn
        nref = (nwx, 0.0, -nwz) if False else (s * sgn, 0.0, c * sgn)
        # compute world pts manually for _emit_world_quad (world y = lz, world x/wz)
        wpts = []
        for ly_off2, lx, lz in ((ly_off, -hw_b + 0.05, bz_a + 0.04), (ly_off, hw_b - 0.05, bz_a + 0.04),
                                (ly_off, hw_b - 0.05, bz_b - 0.04), (ly_off, -hw_b + 0.05, bz_b - 0.04)):
            wx = cx + lx * c - ly_off2 * s
            wz = cz - (lx * s + ly_off2 * c)
            wpts.append((wx, lz, wz))
        # world normal of local +Y is (-s, 0, -c) in world XZ since world z = -local y... verify:
        # local point (0, ly, 0) -> wx = cx - ly*s, wz = cz - ly*c => normal = (-s, -c)
        nrm = (-s * sgn, 0.0, -c * sgn)
        _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], sign_mat, nrm)
    scene.prop_anchors.append({
        "kind": "station_sign", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(z0, 3), "anchor_y": round(z0, 3),
        "bottom_y": round(z0, 3), "embed_m": 0.16,
    })
    scene.register_collision_box(
        f"{scene.name}_sign_{len(scene.collision_boxes) + 1:02d}", "sign",
        cx, cz, 0.35, 0.18, float(along_yaw_deg), z0, 2.55,
    )
    return 1


def _add_timetable_board(scene, cx, cz, along_yaw_deg, base_y, board_w=1.06, board_h=1.42):
    """Grounded double-post NVV timetable vitrine (FurnDE_NVV_Timetable face both sides)."""
    rad = math.radians(float(along_yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    z0 = float(base_y)
    hw_b = board_w * 0.5
    for px in (-hw_b + 0.12, hw_b - 0.12):
        wx = cx + px * c
        wz = cz - px * s
        lp = scene.to_local(wx, z0 - 0.16, wz)
        lp_foot = scene.to_local(wx, z0 - 0.14, wz)
        scene.mesh.add_cylinder_world(lp_foot[0], lp_foot[1], lp_foot[2], lp_foot[2] + 0.14, 0.085, "concrete_conc", segs=8, cap_top=True)
        scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], z0 + 2.42 - scene.anchor_y, 0.034, "GalvSteelDE", segs=8, cap_top=True)
    bz_a = z0 + 0.92
    bz_b = bz_a + board_h
    t = 0.085
    # casing box (anthracite)
    lc0 = scene.to_local(cx - hw_b, bz_a, cz - hw_b)
    lc1 = scene.to_local(cx + hw_b, bz_b, cz + hw_b)
    # use oriented local box via _emit_local_box in scene local coords around item centre
    cc = scene.to_local(cx, z0, cz)
    yaw_l = -math.atan2(-s, c)  # local X direction for world (c, -s) is (c, s_local=-(-s)?) compute directly:
    # world dir along board = (c, -s); in local coords (lx=wx-ax, ly=-(wz-az)) => (c, s)
    yaw_local = math.atan2(s, c)
    _emit_local_box(scene, cc[0], cc[1], cc[2] + (bz_a - z0), cc[2] + (bz_b - z0), board_w, t, yaw_local, "FurnDE_AnthraciteSteel")
    # small rain hood
    _emit_local_box(scene, cc[0], cc[1], cc[2] + (bz_b - z0), cc[2] + (bz_b - z0) + 0.045, board_w + 0.10, t + 0.14, yaw_local, "FurnDE_BurgundySteel")
    # timetable faces both sides
    for sgn in (1.0, -1.0):
        ly_off = sgn * (t * 0.5 + 0.006)
        wpts = []
        for lx, lz in ((-hw_b + 0.055, bz_a + 0.05), (hw_b - 0.055, bz_a + 0.05),
                       (hw_b - 0.055, bz_b - 0.05), (-hw_b + 0.055, bz_b - 0.05)):
            wx = cx + lx * c - ly_off * s
            wz = cz - (lx * s + ly_off * c)
            wpts.append((wx, lz, wz))
        nrm = (-s * sgn, 0.0, -c * sgn)
        _emit_world_quad(scene, wpts[0], wpts[1], wpts[2], wpts[3], "FurnDE_NVV_Timetable", nrm)
    scene.prop_anchors.append({
        "kind": "timetable_board", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(z0, 3), "anchor_y": round(z0, 3),
        "bottom_y": round(z0, 3), "embed_m": 0.14,
    })
    scene.register_collision_box(
        f"{scene.name}_tt_{len(scene.collision_boxes) + 1:02d}", "sign",
        cx, cz, 0.30, 1.10, float(along_yaw_deg), z0, 2.40,
    )
    return 1


def _add_platform_light(scene, cx, cz, base_y, yaw_deg=0.0):
    """Grounded low platform edge luminaire bollard (0.98 m) with anthracite post + warm diffuser bar."""
    c = scene.to_local(cx, base_y, cz)
    lx, ly, zg = c[0], c[1], c[2]
    # concrete foot collar + post
    scene.mesh.add_box_world((lx - 0.085, ly - 0.085, zg - 0.14), (lx + 0.085, ly + 0.085, zg + 0.04), "concrete_conc", uv_scale=1.6)
    scene.mesh.add_box_world((lx - 0.045, ly - 0.045, zg + 0.02), (lx + 0.045, ly + 0.045, zg + 0.86), "FurnDE_AnthraciteSteel", uv_scale=1.2)
    # luminaire head box (warm diffuser) + cap
    yaw_l = math.radians(float(yaw_deg))
    _emit_local_box(scene, lx, ly, zg + 0.86, zg + 0.96, 0.19, 0.19, yaw_l, "FurnDE_RoofSoffitLight")
    _emit_local_box(scene, lx, ly, zg + 0.96, zg + 1.00, 0.22, 0.22, yaw_l, "FurnDE_AnthraciteSteel")
    scene.prop_anchors.append({
        "kind": "platform_light", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.14,
    })
    return 1


def _add_hanging_shelter_sign(scene, cx, cz, yaw_deg, base_y, sign_mat, width=1.12, height=0.24, ly_loc=0.80, z_ctr=2.20):
    """Double-sided Erzbergerstrasse plaque hung from the shelter roof beam on twin steel rods."""
    c = math.cos(math.radians(float(yaw_deg)))
    sn = math.sin(math.radians(float(yaw_deg)))

    def wpt(u, v, z):
        wx = cx + u * c - v * sn
        wz = cz - (u * sn + v * c)
        return (wx, z, wz)

    hw, hh = width * 0.5, height * 0.5
    z0, z1 = base_y + z_ctr - hh, base_y + z_ctr + hh
    # casing box aligned with shelter local axes (scene-local yaw = atan2(sn, c))
    mc = wpt(0.0, ly_loc, base_y)
    cc = scene.to_local(mc[0], base_y, mc[2])
    yaw_l = math.atan2(sn, c)
    _emit_local_box(scene, cc[0], cc[1], cc[2] + (z_ctr - hh), cc[2] + (z_ctr + hh), width, 0.075, yaw_l, "FurnDE_BurgundySteel")
    # two readable sign faces (local +Y toward track on plat0-style orientation, and mirror side)
    t_off = 0.040
    for sgn in (1.0, -1.0):
        ly = ly_loc + sgn * t_off
        if sgn > 0:
            # viewer at local +Y: left = +X
            pts = (wpt(hw - 0.035, ly, z0 + 0.025), wpt(-hw + 0.035, ly, z0 + 0.025),
                   wpt(-hw + 0.035, ly, z1 - 0.025), wpt(hw - 0.035, ly, z1 - 0.025))
        else:
            pts = (wpt(-hw + 0.035, ly, z0 + 0.025), wpt(hw - 0.035, ly, z0 + 0.025),
                   wpt(hw - 0.035, ly, z1 - 0.025), wpt(-hw + 0.035, ly, z1 - 0.025))
        lidx = [scene.mesh.add_vert(*scene.to_local(*pp)) for pp in pts]
        scene.mesh.add_face(lidx, sign_mat, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # twin hanging rods up to the curved roof (~z 2.60)
    for u in (-hw + 0.14, hw - 0.14):
        wp = wpt(u, ly_loc, z0)
        lc = scene.to_local(wp[0], base_y, wp[2])
        scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2] + (z_ctr - hh) + height - 0.02, lc[2] + 2.66, 0.016, "GalvSteelDE", segs=6, cap_top=False)
    return 1


def _add_tall_platform_light(scene, cx, cz, base_y, yaw_deg=0.0, height=2.65):
    """Taller platform-end luminaire: 2.65 m steel column with warm diffuser head and cap."""
    c = scene.to_local(cx, base_y, cz)
    lx, ly, zg = c[0], c[1], c[2]
    scene.mesh.add_box_world((lx - 0.11, ly - 0.11, zg - 0.16), (lx + 0.11, ly + 0.11, zg + 0.05), "concrete_conc", uv_scale=1.6)
    scene.mesh.add_box_world((lx - 0.048, ly - 0.048, zg + 0.03), (lx + 0.048, ly + 0.048, zg + height), "FurnDE_AnthraciteSteel", uv_scale=1.2)
    yaw_l = math.radians(float(yaw_deg))
    _emit_local_box(scene, lx, ly, zg + height, zg + height + 0.13, 0.44, 0.22, yaw_l, "FurnDE_RoofSoffitLight")
    _emit_local_box(scene, lx, ly, zg + height + 0.13, zg + height + 0.18, 0.48, 0.26, yaw_l, "FurnDE_AnthraciteSteel")
    scene.prop_anchors.append({
        "kind": "platform_light", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.16,
    })
    return 1


def _add_catenary_portal(scene, ax, az, bx, bz, beam_h=8.15, contact_drop=1.62):
    """Twin grounded steel portal posts joined by an overhead lattice beam carrying cross-span insulators
    and a contact-wire dropper over the tram track (closes corridor seam gaps visually)."""
    ga = float(scene.ground_y(ax, az))
    gb = float(scene.ground_y(bx, bz))
    for (px, pz, g) in ((ax, az, ga), (bx, bz, gb)):
        c = scene.to_local(px, g, pz)
        lx, ly, zg = c[0], c[1], c[2]
        scene.mesh.add_cylinder_world(lx, ly, zg - 0.45, zg + beam_h + 0.45, 0.13, "DarkMetalFrameDE", segs=8, cap_top=True, cap_bottom=False)
        _emit_local_box(scene, lx, ly, zg - 0.40, zg + 0.32, 0.62, 0.62, 0.0, "concrete_conc")
        scene.mesh.add_cylinder_world(lx, ly, zg + beam_h + 0.45, zg + beam_h + 0.68, 0.07, "GalvSteelDE", segs=8, cap_top=True)
    gmax = max(ga, gb)
    dx, dz = bx - ax, bz - az
    dl = math.hypot(dx, dz) or 1.0
    mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
    cc = scene.to_local(mx, gmax, mz)
    yaw_l = math.atan2(-dz, dx)
    z_beam = cc[2] + beam_h - 0.10
    # main overhead beam (box) + upper chord for lattice look
    _emit_local_box(scene, cc[0], cc[1], z_beam - 0.07, z_beam + 0.07, dl, 0.13, yaw_l, "DarkMetalFrameDE")
    _emit_local_box(scene, cc[0], cc[1], z_beam + 0.42, z_beam + 0.52, dl, 0.10, yaw_l, "DarkMetalFrameDE")
    # vertical lattice struts
    for fr in (-0.42, -0.21, 0.0, 0.21, 0.42):
        wx = mx + dx * fr
        wz = mz + dz * fr
        lcs = scene.to_local(wx, gmax, wz)
        _emit_local_box(scene, lcs[0], lcs[1], z_beam + 0.07, z_beam + 0.42, 0.07, 0.08, yaw_l, "DarkMetalFrameDE")
    # ceramic insulators + hanger rod at two points across the beam
    for fr in (-0.16, 0.16):
        wx = mx + dx * fr
        wz = mz + dz * fr
        lcs = scene.to_local(wx, gmax, wz)
        scene.mesh.add_cylinder_world(lcs[0], lcs[1], z_beam - 0.34, z_beam - 0.07, 0.060, "StuccoTrimDE", segs=8, cap_top=True)
        scene.mesh.add_cylinder_world(lcs[0], lcs[1], z_beam - 0.46, z_beam - 0.34, 0.075, "StuccoTrimDE", segs=8, cap_top=True)
        scene.mesh.add_cylinder_world(lcs[0], lcs[1], z_beam - 0.95, z_beam - 0.44, 0.018, "GalvSteelDE", segs=6, cap_top=False)
    # contact-wire dropper strip down over track midpoint
    if is_asphalt(scene.fsb, mx, mz):
        y_hi = gmax + beam_h - 0.50
        y_lo = gmax + beam_h - contact_drop
        p0 = scene.to_local(mx - 0.026, y_lo, mz - 0.026)
        p1 = scene.to_local(mx + 0.026, y_lo, mz + 0.026)
        p2 = scene.to_local(mx + 0.026, y_hi, mz + 0.026)
        p3 = scene.to_local(mx - 0.026, y_hi, mz - 0.026)
        scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "CatenaryWireDE")
    return 1


def _add_auth_shelter(scene, cx, cz, yaw, base_y, bays=1):
    """Authentic Kassel/Baunatal burgundy-steel & timber glass shelter (furniture_de)."""
    try:
        res = furniture_de.add_baunatal_bus_shelter(scene, pos_xz=(cx, cz), yaw=yaw, base_y=base_y, bays=bays)
        return res
    except Exception as exc:
        print(f"[KS-055] auth shelter warn {cx},{cz}: {exc}")
        return None


def _add_hub_bin(scene, cx, cz, base_y):
    """Grounded German cylindrical public waste bin (anthracite body, red rim, 0.95 m)."""
    c = scene.to_local(cx, base_y, cz)
    lx, ly, zg = c[0], c[1], c[2]
    scene.mesh.add_cylinder_world(lx, ly, zg - 0.16, zg + 0.05, 0.135, "plinth_dark_de", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, zg + 0.04, zg + 0.84, 0.125, "FurnDE_AnthraciteSteel", segs=10, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, zg + 0.84, zg + 0.90, 0.145, "RedSteelDE", segs=10, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, zg + 0.90, zg + 0.96, 0.12, "FurnDE_AnthraciteSteel", segs=10, cap_top=True)
    scene.prop_anchors.append({
        "kind": "waste_bin", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.16,
    })
    scene.register_collision_box(
        f"{scene.name}_bin_{len(scene.collision_boxes) + 1:02d}", "waste_bin",
        cx, cz, 0.30, 0.30, 0.0, base_y, 0.96,
    )
    return 1


def _add_park_bench_lite(scene, x, z, yaw_deg, base_y, length=1.65):
    """Compact budget-safe timber & galvanized park bench (17 boxes, same local frame & materials as
    furniture_de.add_german_park_bench): concrete feet, steel legs/rails/back posts, 3 seat slats,
    2 backrest slats and armrests, grounded at base_y with collision box + prop anchor."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    cc = scene.to_local(x, base_y, z)
    lx, ly, zg = cc[0], cc[1], cc[2]
    yaw_local = math.atan2(s, c)
    hl = float(length) * 0.5
    fx = hl - 0.22
    # concrete footings + buried embed
    for sx_f in (-fx, fx):
        _emit_local_box(scene, lx + sx_f * c, ly + sx_f * s, zg - 0.10, zg + 0.015, 0.36, 0.38, yaw_local, "concrete_conc")
    # 4 steel legs
    for sx_f in (-fx, fx):
        for sy_f in (-0.17, 0.17):
            _emit_local_box(scene, lx + sx_f * c - sy_f * s, ly + sx_f * s + sy_f * c,
                            zg + 0.015, zg + 0.44, 0.06, 0.06, yaw_local, "GalvSteelDE")
    # seat rails + back uprights
    for sy_f in (-0.14, 0.14):
        _emit_local_box(scene, lx - sy_f * s, ly + sy_f * c, zg + 0.39, zg + 0.44,
                        length - 0.30, 0.05, yaw_local, "GalvSteelDE")
    for sx_f in (-fx, fx):
        _emit_local_box(scene, lx + sx_f * c + 0.235 * s, ly + sx_f * s - 0.235 * c,
                        zg + 0.44, zg + 0.90, 0.06, 0.06, yaw_local, "GalvSteelDE")
        # armrest
        _emit_local_box(scene, lx + sx_f * c + 0.02 * s, ly + sx_f * s - 0.02 * c,
                        zg + 0.655, zg + 0.695, 0.07, 0.44, yaw_local, "GalvSteelDE")
    # timber seat slats (3) + back slats (2)
    for sy_f in (-0.13, 0.0, 0.13):
        _emit_local_box(scene, lx - sy_f * s, ly + sy_f * c, zg + 0.44, zg + 0.475,
                        length, 0.11, yaw_local, "FurnDE_Timber")
    for dz_b in (0.62, 0.77):
        _emit_local_box(scene, lx + 0.19 * s, ly - 0.19 * c, zg + dz_b, zg + dz_b + 0.12,
                        length, 0.045, yaw_local, "FurnDE_Timber")
    scene.prop_anchors.append({
        "kind": "german_park_bench", "pos_xz": (round(x, 2), round(z, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y - 0.10, 3), "embed_m": 0.10,
    })
    scene.register_collision_box(
        f"{scene.name}_bench_{len(scene.collision_boxes) + 1:02d}", "german_park_bench",
        x, z, length, 0.62, float(yaw_deg), base_y, 0.94,
    )
    return 1


def _add_bike_rack(scene, x, z, yaw_deg, base_y):
    """Grounded steel bicycle hoops (2 hoops) with painted concrete pad."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def pt(lx, ly, lz):
        wx = x + lx * c - ly * s
        wz = z - (lx * s + ly * c)
        return scene.to_local(wx, lz, wz)

    # pad (1.9 x 0.55, 0.06 m high, buried 0.10)
    z_g = float(base_y)
    pad = [pt(-0.95, -0.30, z_g - 0.10), pt(0.95, -0.30, z_g - 0.10), pt(0.95, 0.30, z_g - 0.10), pt(-0.95, 0.30, z_g - 0.10),
           pt(-0.95, -0.30, z_g + 0.05), pt(0.95, -0.30, z_g + 0.05), pt(0.95, 0.30, z_g + 0.05), pt(-0.95, 0.30, z_g + 0.05)]
    for quad in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        idxs = [scene.mesh.add_vert(*pad[i]) for i in quad]
        scene.mesh.add_face(idxs, "granite_de", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # 2 inverted-U steel hoops (galvanized tube as 8-seg cylinders)
    for hx in (-0.55, 0.55):
        for (ly, segs) in ((-0.26, 1), (0.26, 1)):
            lc = pt(hx, ly, z_g + 0.05)
            scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + 0.78, 0.024, "GalvSteelDE", segs=6, cap_top=False)
        # top cross-bar
        a0 = pt(hx, -0.26, z_g + 0.05 + 0.78)
        a1 = pt(hx, 0.26, z_g + 0.05 + 0.78)
        e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        # thin box along local y at top: approximate with oriented box via 4-quad prism
        # use small cylinder pair vertical? simpler: add_face quad strips along local Y
        b0 = pt(hx, -0.26, z_g + 0.05 + 0.82)
        b1 = pt(hx, 0.26, z_g + 0.05 + 0.82)
        # top bar prism: 4 side faces
        p_a = pt(hx - 0.022, -0.26, z_g + 0.05 + 0.78)
        p_b = pt(hx + 0.022, -0.26, z_g + 0.05 + 0.78)
        p_c = pt(hx + 0.022, -0.26, z_g + 0.05 + 0.82)
        p_d = pt(hx - 0.022, -0.26, z_g + 0.05 + 0.82)
        q_a = pt(hx - 0.022, 0.26, z_g + 0.05 + 0.78)
        q_b = pt(hx + 0.022, 0.26, z_g + 0.05 + 0.78)
        q_c = pt(hx + 0.022, 0.26, z_g + 0.05 + 0.82)
        q_d = pt(hx - 0.022, 0.26, z_g + 0.05 + 0.82)
        for quad in ((p_a, q_a, q_b, p_b), (p_b, q_b, q_c, p_c), (p_c, q_c, q_d, p_d), (p_d, q_d, q_a, p_a)):
            idxs = [scene.mesh.add_vert(*p) for p in quad]
            scene.mesh.add_face(idxs, "GalvSteelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    scene.prop_anchors.append({
        "kind": "bike_rack", "pos_xz": (round(x, 2), round(z, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.10,
    })
    scene.register_collision_box(
        f"{scene.name}_bike_{len(scene.collision_boxes) + 1:02d}", "bike_rack",
        x, z, 2.05, 0.72, float(yaw_deg), base_y, 0.92,
    )
    return 1


def _add_flower_bed(scene, fx, fz, radius, base_y):
    """Grounded circular raised flower bed: low stone rim, dark soil, alpha-MASK botanical/colour cards."""
    n_seg = 10
    top_y = base_y + 0.28
    # low octagonal/decagonal stone rim ring (outer wall + rim top + inner wall) + soil
    outer_t, outer_b, inner_t = [], [], []
    soil = []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        ox, oz = math.cos(ang) * radius, math.sin(ang) * radius
        ix, iz = math.cos(ang) * (radius - 0.14), math.sin(ang) * (radius - 0.14)
        outer_t.append(scene.to_local(fx + ox, top_y, fz + oz))
        outer_b.append(scene.to_local(fx + ox, base_y - 0.10, fz + oz))
        inner_t.append(scene.to_local(fx + ix, top_y, fz + iz))
        soil.append(scene.to_local(fx + ix * 0.99, top_y - 0.06, fz + iz * 0.99))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        # outer wall
        idxs = [scene.mesh.add_vert(*p) for p in (outer_b[k], outer_b[kn], outer_t[kn], outer_t[k])]
        scene.mesh.add_face(idxs, "concrete_conc", uvs=[(0, 0), (0.5, 0), (0.5, 0.3), (0, 0.3)])
        # rim top
        idxs = [scene.mesh.add_vert(*p) for p in (outer_t[k], outer_t[kn], inner_t[kn], inner_t[k])]
        scene.mesh.add_face(idxs, "granite_de", uvs=[(0, 0), (0.5, 0), (0.4, 0.14), (0.1, 0.14)])
        # soil fan
        idxs = [scene.mesh.add_vert(*p) for p in (soil[k], soil[kn], scene.to_local(fx, top_y - 0.05, fz))]
        scene.mesh.add_face(idxs, "FurnDE_Soil", uvs=[(0, 0), (1, 0), (0.5, 0.5)])
    # botanical flower/shrub cards (alpha MASK)
    rng = random.Random(int(abs(fx * 37 + fz * 19)) % 9973)
    for k in range(12):
        ang = rng.uniform(0, math.tau)
        rr = rng.uniform(0.15, radius * 0.72)
        px, pz = fx + math.cos(ang) * rr, fz + math.sin(ang) * rr
        hh = rng.uniform(0.28, 0.44)
        _hedge_card(scene, px, top_y + hh * 0.45, pz, rng.uniform(0, math.tau),
                    rng.uniform(-0.35, 0.35), 0.56 * rng.uniform(0.9, 1.15),
                    "FurnDE_PlanterShrub" if k % 3 else "BotanicalLeafMaskDE")
    scene.prop_anchors.append({
        "kind": "flower_bed", "pos_xz": (round(fx, 2), round(fz, 2)),
        "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
        "bottom_y": round(base_y, 3), "embed_m": 0.10,
    })
    return 1


def _add_rockery_block(scene, x0, z0, x1, z1, offset, base_embed=0.22, height=0.36):
    """Low rough-stone rockery block along the uphill edge of a steep gravel park path:
    rotated rough granite/concrete boulder box + smaller overlapping cap stone."""
    dx, dz = float(x1) - float(x0), float(z1) - float(z0)
    L = math.hypot(dx, dz) or 1.0
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    mx, mz = 0.5 * (float(x0) + float(x1)) + nx * offset, 0.5 * (float(z0) + float(z1)) + nz * offset
    if is_asphalt(scene.fsb, mx, mz):
        return 0
    gy = float(sample_ground_y(scene.fsb, mx, mz))
    c_loc = scene.to_local(mx, gy, mz)
    yaw_l = math.atan2(-tz, tx)
    # main block: 1.25 m along path x 0.40 m thick, buried 0.22 m, protruding ~0.20 m
    _emit_local_box(scene, c_loc[0], c_loc[1], c_loc[2] - base_embed, c_loc[2] + height * 0.62,
                    L * 0.92, 0.40, yaw_l, "concrete_conc")
    # upper cap stone rotated slightly
    c2 = scene.to_local(mx + tx * 0.12, gy, mz + tz * 0.12)
    _emit_local_box(scene, c2[0], c2[1], c2[2] + 0.02, c2[2] + height * 0.92,
                    L * 0.56, 0.30, yaw_l + 0.16, "granite_de")
    return 1


def _add_rockery_slab(scene, x, z, yaw_deg, base_y, sx=0.62, sy=0.46):
    """Flat rough-stone rockery slab embedded into the slope (top ~0.055 m proud of ground, buried 0.14 m)."""
    rad = math.radians(float(yaw_deg))
    cc = scene.to_local(x, base_y, z)
    yaw_l = math.atan2(math.sin(rad), math.cos(rad))
    _emit_local_box(scene, cc[0], cc[1], cc[2] - 0.14, cc[2] + 0.055, sx, sy, yaw_l, "granite_de")
    # small dark stone lip on two sides for segmented look
    _emit_local_box(scene, cc[0] + 0.02, cc[1] - 0.02, cc[2] - 0.10, cc[2] + 0.032, sx * 0.62, sy * 0.55,
                    yaw_l + 0.34, "concrete_conc")
    return 1


def _add_car(scene, car):
    x, z, yaw, gy, st = car[0], car[1], car[2], car[3], car[4]
    palette = [(186, 190, 196), (54, 58, 64), (122, 128, 134), (38, 62, 112), (156, 42, 40), (232, 232, 228), (44, 78, 62)]
    col = palette[int(abs(x * 3 + z * 5)) % len(palette)]
    try:
        scene.add_parked_car((float(x), float(z)), float(yaw), style=st, color=col, base_y_override=float(gy))
        return 1
    except Exception as exc:
        print(f"[KS-055] car warn {x},{z}: {exc}")
        return 0


def _add_zebra_bar_guard(scene, site):
    return _add_zebra_site(scene, site)


def _add_platform(scene, plat):
    return _add_platform_ribbon(scene, plat)


def _emit_merged_lawn_compat(scene, quads, lift=0.040):
    """Legacy compatibility alias (Cycle 2 callers) -> terrain-conforming lawn mesh."""
    return _add_lawn_conform(scene, quads, lift=0.032)


def build():
    global DATA
    DATA = json.load(open(os.path.join(SDIR, "build", "ks055_cycle3_run.json"), "r", encoding="utf-8"))
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = gt["bbox"]
    tiles = sec.get("tiles") or [[412, 383], [412, 384], [412, 385], [413, 383], [413, 384], [413, 385]]
    rails = gt["fsb"].get("tram_rails") or []

    lod2_raw = json.load(open(os.path.join(SDIR, "refs", "lod2_ground_truth.json"))).get("buildings", [])
    lod2_ids = {str(b["id"]) for b in lod2_raw}
    all_b = gt["buildings"]
    lod2_bs = [b for b in all_b if b["id"] in lod2_ids]
    extras = []
    for b in all_b:
        if b["id"] in lod2_ids:
            continue
        if (b.get("building_type") or "") in SKIP_TYPES:
            continue
        if float(b.get("area_m2", 0.0)) < 14.0:
            continue
        if any(_bbox_overlap_ratio(b, l) > 0.25 for l in lod2_bs):
            continue
        extras.append(b)
    selected = lod2_bs + extras
    print(f"[KS-055] selected {len(selected)} buildings (lod2={len(lod2_bs)} + osm_extra={len(extras)})")

    def assign_key(b):
        cx, cz = b["cx"], b["cz"]
        if cz >= -7860.0:
            if cx < 6256.0:
                return "west"
            if cx < 6344.0:
                return "center_w"
            if cx < 6472.0:
                return "center_e"
            return "east"
        if cz >= -8062.0:
            return "mid"
        return "south"

    groups = {"west": [], "center_w": [], "center_e": [], "east": [], "mid": [], "south": []}
    for b in selected:
        groups[assign_key(b)].append(b)

    def _prio(b):
        nm = _ascii_low((b.get("name") or "") + " " + (b.get("shop_name") or ""))
        hero = any(k in nm for k in HERO_KEYS)
        return (
            1 if hero else 0,
            1 if (b.get("shop_name") or "") else 0,
            float(b.get("height_m", 0.0)),
            float(b.get("area_m2", 0.0)),
        )

    for k in groups:
        groups[k].sort(key=_prio, reverse=True)

    specs_cfg = [
        {
            "key": "west",
            "id": "ks055_schiller_west",
            "name": "KS-055 NW Schillerstrasse West / Gruener Weg / Reuterstrasse Stop",
            "anchor": (6134.0, -7670.0),
            "box": (6000.0, 6256.0, -7860.0, -7480.0),
        },
        {
            "key": "center_w",
            "id": "ks055_nh_center_west",
            "name": "KS-055 Nord-Holland Center West / Erzberger KVG Tram Hub",
            "anchor": (6300.0, -7670.0),
            "box": (6256.0, 6344.0, -7860.0, -7480.0),
        },
        {
            "key": "center_e",
            "id": "ks055_nh_center_east",
            "name": "KS-055 Nord-Holland Center East / Erzbergerstrasse / Rothenditmolder",
            "anchor": (6408.0, -7670.0),
            "box": (6344.0, 6472.0, -7860.0, -7480.0),
        },
        {
            "key": "east",
            "id": "ks055_schillertor_east",
            "name": "KS-055 East Schillertor / Berufsschulzentrum / Sporthalle",
            "anchor": (6586.0, -7670.0),
            "box": (6472.0, 6700.0, -7860.0, -7480.0),
        },
        {
            "key": "mid",
            "id": "ks055_nordstadtpark_mid",
            "name": "KS-055 Mid Nordstadtpark / Jobcenter Kassel / Mombachstrasse North",
            "anchor": (6350.0, -7940.0),
            "box": (6000.0, 6700.0, -8062.0, -7860.0),
        },
        {
            "key": "south",
            "id": "ks055_south_mombach",
            "name": "KS-055 South Mombachstrasse / Heckershaeuser & Ziegenhainer",
            "anchor": (6350.0, -8241.0),
            "box": (6000.0, 6700.0, -8400.0, -8062.0),
        },
    ]

    sign_texts = {
        "jobcenter": ("JOBCENTER KASSEL", (18, 74, 128), (248, 250, 252)),
        "schillertor": ("SCHULE AM SCHILLERTOR", (36, 92, 64), (248, 250, 244)),
        "asb": ("ASB RETTUNGSWACHE", (196, 34, 26), (250, 250, 250)),
        "norgall": ("AUTO-NORGALL", (26, 38, 56), (242, 244, 248)),
        "safran": ("SAFRAN MARKT", (20, 116, 54), (250, 250, 240)),
        "teamsports": ("11 TEAMSPORTS", (22, 24, 30), (246, 206, 52)),
        "sporthalle": ("SPORTHALLE", (32, 76, 132), (246, 248, 252)),
        "haefner": ("HAEFNER & STRUNK", (30, 32, 38), (240, 206, 36)),
        "chassalla": ("FABRIK CHASSALLA", (24, 30, 42), (236, 224, 190)),
        "hartmann": ("HARTMANN & SCHROEDER", (36, 48, 70), (244, 246, 250)),
        "vitos": ("VITOS REHA", (18, 104, 112), (246, 250, 250)),
        "fit": ("FIT & SICHER KAMPFSPORT", (26, 24, 28), (236, 86, 32)),
        "erva": ("ERVA MOTORS", (30, 34, 44), (244, 210, 60)),
        "brillux": ("BRILLUX", (190, 32, 34), (250, 248, 244)),
        "bam": ("CLUB BAR BAMBOO", (16, 84, 52), (246, 232, 160)),
        "salon": ("SALON REGINA WAGNER", (62, 38, 78), (248, 238, 248)),
        "baeckerei": ("S & S BAECKEREI", (110, 62, 28), (250, 240, 214)),
        "bft": ("BFT TANKSTELLE", (18, 70, 146), (250, 250, 250)),
        "erzberger": ("ERZBERGERSTRASSE", (14, 54, 96), (250, 250, 250)),
        "abfahrt": ("ABFAHRTEN", (14, 68, 152), (250, 250, 250)),
        "park": ("NORDSTADTPARK", (26, 84, 52), (248, 250, 244)),
        "nvv": ("NVV", (14, 68, 152), (250, 250, 250)),
        "nfc": ("NVV KONTAKTLOS", (14, 68, 152), (250, 250, 250)),
    }

    # Per-box sidewalk/hedge avoidance footprints computed from full building polygons for all boxes
    # Builder furniture candidate spots from Cycle 2 configs (re-validated on line).

    scene_specs = []
    for cfg in specs_cfg:
        key = cfg["key"]
        sc = MapScene(
            name=cfg["id"],
            tiles=tiles,
            anchor_xz=cfg["anchor"],
            radius=560.0,
        )
        mb = sc.mat_bank
        # Translucent BLEND water: exported GLBs reset bpy.data between scenes (factory settings),
        # so re-create the material on demand inside MatBank.get.
        _orig_mb_get = mb.get
        def _mb_get_water(name, _orig=_orig_mb_get, _mb=mb):
            if name == "FountainWaterDE":
                _ensure_fountain_water_mat(_mb)
                import bpy as _bpy
                return _bpy.data.materials["FountainWaterDE"]
            return _orig(name)
        mb.get = _mb_get_water
        mb.register_solid_mat("FountainWaterDE", (0.12, 0.42, 0.56), 0.06, 0.16, 0.85)
        mb.register_solid_mat("BronzeSpoutDE", (0.42, 0.28, 0.12), 0.35, 0.85, 0.60)
        mb.register_solid_mat("NVVBlueDE", (0.05, 0.27, 0.60), 0.50, 0.05, 0.22)
        mb.register_solid_mat("RM_TramRailSteel", (0.62, 0.64, 0.68), 0.26, 0.94, 0.50)
        mb.register_solid_mat("RM_CrosswalkWhiteDE", (0.86, 0.86, 0.84), 0.62, 0.0, 0.26)
        mb.register_solid_mat("CatenaryWireDE", (0.09, 0.09, 0.10), 0.52, 0.55, 0.30)
        mb.register_solid_mat("TactilePavingDE", (0.80, 0.68, 0.20), 0.78, 0.0, 0.24)
        mb.register_solid_mat("StuccoTrimDE", (0.88, 0.84, 0.76), 0.86, 0.0, 0.25)
        mb.register_solid_mat("StuccoShadowDE", (0.68, 0.64, 0.56), 0.88, 0.0, 0.20)
        mb.register_solid_mat("BalconySlabDE", (0.62, 0.60, 0.56), 0.90, 0.0, 0.20)
        mb.register_solid_mat("BalconyRailDE", (0.14, 0.15, 0.16), 0.45, 0.75, 0.35)
        mb.register_solid_mat("KS055_GravelPathDE", (0.64, 0.59, 0.50), 0.94, 0.0, 0.20)
        mb.register_solid_mat("AwningClothDE", (0.13, 0.32, 0.24), 0.88, 0.0, 0.16)
        mb.register_solid_mat("AwningClothBurgundyDE", (0.40, 0.09, 0.11), 0.88, 0.0, 0.16)
        mb.register_solid_mat("AwningClothCreamDE", (0.80, 0.72, 0.54), 0.90, 0.0, 0.14)
        mb.register_solid_mat("AwningClothSlateDE", (0.16, 0.21, 0.30), 0.88, 0.0, 0.16)
        mb.register_solid_mat("AwningClothStripeDE", (0.72, 0.34, 0.12), 0.88, 0.0, 0.16)
        mb._tex_specs["GrassSunlitDE"] = {
            "diff": "park_grass_diff.jpg", "nor": "park_grass_nor.jpg", "rough": None,
            "tint": (0.98, 1.08, 0.72), "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.50, "max_dim": 256,
        }
        mb._tex_specs["GrassShadeDE"] = {
            "diff": "park_grass_diff.jpg", "nor": "park_grass_nor.jpg", "rough": None,
            "tint": (0.70, 0.86, 0.58), "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.50, "max_dim": 256,
        }
        # Cycle 5 budget rebalance: downscale heavy roof/brick/wall/conc textures that dominate GLB bytes
        # (roof/brick/conc -> 256 px; plaster walls -> 384 px) freeing ~200-260 KiB per GLB for geometry.
        for _tname in ("roof_clay_de", "roof_slate_de", "red_brick_03_de", "brick_red_de", "concrete_conc"):
            if _tname in mb._tex_specs:
                mb._tex_specs[_tname]["max_dim"] = 256
        for _tname, _m in (("roof_clay_de", 256), ("roof_slate_de", 256), ("brick_red_de", 256),
                           ("concrete_conc", 256), ("cobble_cool_de", 256)):
            if _tname in mb._tex_specs:
                mb._tex_specs[_tname]["max_dim"] = _m
        # Cycle 6: restore 384 px clay roof sharpness in west/east using headroom
        if key in ("west", "east") and "roof_clay_de" in mb._tex_specs:
            mb._tex_specs["roof_clay_de"]["max_dim"] = 384
        # Cycle 7/8: sharp slate roof tiles (384 px) in center_e/east + center_w/mid/south
        # Cycle 10: add west -> all 6 GLBs carry 384 px roof_slate
        if key in ("west", "center_e", "east", "center_w", "mid", "south") and "roof_slate_de" in mb._tex_specs:
            mb._tex_specs["roof_slate_de"]["max_dim"] = 384
        # Cycle 8 budget: compact low-visibility secondary textures (cobble gutter 160, brick/concrete 160,
        # granite 320) in west/cw/mid/south to fund 384 px roof_slate + new hub/park/street props under 2.15 MiB.
        if key in ("west", "center_w", "mid", "south"):
            for _tn, _md in (("cobble_cool_de", 160), ("brick_red_de", 160), ("concrete_conc", 160), ("granite_de", 320)):
                if _tn in mb._tex_specs:
                    mb._tex_specs[_tn]["max_dim"] = _md
        # Cycle 9: restore 384 px granite in west/south (clear headroom) and compact mid/cw textures for new props
        if key in ("west", "south") and "granite_de" in mb._tex_specs:
            mb._tex_specs["granite_de"]["max_dim"] = 384
        if key == "mid":
            for _tn, _md in (("grass", 256), ("GrassSunlitDE", 224), ("roof_clay_de", 224),
                             ("concrete_block_de", 320), ("granite_de", 256), ("plaster_cream_de", 320),
                             ("plaster_warm_de", 320), ("plaster_grey_de", 320), ("brick_red_de", 128)):
                if _tn in mb._tex_specs:
                    mb._tex_specs[_tn]["max_dim"] = _md
        if key == "center_w" and "roof_clay_de" in mb._tex_specs:
            mb._tex_specs["roof_clay_de"]["max_dim"] = 224
        # Cycle 10: restore 384 px granite in cw & mid + west roof_slate 384, funded by low-value trims
        if key == "west":
            for _tn, _md in (("cobble_cool_de", 96), ("brick_red_de", 96), ("plinth_dark_de", 160)):
                if _tn in mb._tex_specs:
                    mb._tex_specs[_tn]["max_dim"] = _md
        if key == "center_w":
            # Cycle 14: extra cw headroom for map frame + fasteners (brick 80, clay 192 optional keep 224? use cobble/brick 96->80, plinth 144)
            for _tn, _md in (("granite_de", 384), ("cobble_cool_de", 80), ("brick_red_de", 80), ("plinth_dark_de", 144),
                             ("plaster_cream_de", 320), ("plaster_warm_de", 320), ("plaster_grey_de", 320),
                             ("concrete_block_de", 320)):
                if _tn in mb._tex_specs:
                    mb._tex_specs[_tn]["max_dim"] = _md
        if key == "mid":
            # Cycle 13: restore 256 px plaster, 288 px paving and 96 px brick around restored 224 px clay & 256 px grass
            for _tn, _md in (("granite_de", 384), ("grass", 256), ("GrassSunlitDE", 256),
                             ("cobble_cool_de", 96), ("brick_red_de", 96), ("concrete_conc", 96),
                             ("plinth_dark_de", 160), ("roof_clay_de", 224),
                             ("concrete_block_de", 288), ("rectangular_paving", 288),
                             ("plaster_cream_de", 256), ("plaster_warm_de", 256), ("plaster_grey_de", 256)):
                if _tn in mb._tex_specs:
                    mb._tex_specs[_tn]["max_dim"] = _md

        sign_mats = {}
        for sk, (txt, bg, fg) in sign_texts.items():
            try:
                sign_mats[sk] = mb.make_shop_sign_tex(txt, bg_rgb=bg, fg_rgb=fg)
            except Exception as exc:
                print(f"[KS-055] sign tex warn {sk}: {exc}")
        if key == "center_w":
            try:
                sign_mats["nvvroundel"] = _make_nvv_roundel_tex(mb)
                sign_mats["nvvmap"] = _make_nvv_liniennetz_tex(mb)
            except Exception as exc:
                print(f"[KS-055] roundel tex warn: {exc}")
        if key == "mid":
            try:
                sign_mats["plaque"] = mb.make_shop_sign_tex("TRINKBRUNNEN", bg_rgb=(14, 68, 152), fg_rgb=(250, 250, 250))
            except Exception as exc:
                print(f"[KS-055] plaque tex warn: {exc}")

        _QCOUNT.clear()
        _PLACED_ABB.clear()
        PRIMARY_STREETS_N = ("schillerstr", "mombachstr", "erzbergerstr", "wolfhager str",
                             "rothenditmolder str", "hoffmann-von-fallersleben", "sickingenstr")
        sub_blds = groups[key]
        print(f"[KS-055] Building {cfg['id']} ({len(sub_blds)} buildings)...")

        footprints = []
        placed_blds = 0
        # Cadence: full ornament on ALL qualifying Gruenderzeit blocks in every box (2 MiB budget now ample in 6-block split)
        # Restrict mid box near Jobcenter/huge flat roofs naturally excluded by heuristic.
        KEY_STREETS = ("Schillerstraße", "Schillerstrasse", "Mombachstraße", "Mombachstrasse",
                       "Erzbergerstraße", "Erzbergerstrasse", "Wolfhager Straße", "Wolfhager Strasse",
                       "Rothenditmolder Straße", "Sickingenstraße", "Grüner Weg", "Grüner Weg",
                       "Reuterstraße", "Heckershäuser Straße", "Ziegenhainer Straße",
                       "Altmüllerstraße", "Scheffelstraße", "Hoffmann-von-Fallersleben-Straße")
        for idx, bld in enumerate(sub_blds):
            sk = _sign_key_for(bld)
            tags_ = bld.get("tags") or {}
            addr_st = str(tags_.get("addr:street") or "")
            addr_n = addr_st.lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
            KEY_STREETS_N = tuple(k.lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue") for k in KEY_STREETS)
            is_street = any(k in addr_n for k in KEY_STREETS_N)
            is_primary = any(k in addr_n for k in PRIMARY_STREETS_N)
            if is_primary:
                tier_ = "full"
            elif is_street:
                tier_ = "mid" if (idx % 3 == 0) else ("lite" if (idx % 3 == 1) else "none")
            elif key in ("center_w", "center_e") and (idx % 3 == 0):
                tier_ = "full" if (idx % 6 == 0) else "mid"
            elif key in ("center_w", "center_e") and (idx % 3 == 1):
                tier_ = "lite"
            elif idx % 2 == 0:
                tier_ = "lite"
            else:
                tier_ = "none"
            bh = add_lite_building(sc, bld, bbox, idx, sign_mat=sign_mats.get(sk) if sk else None,
                                   deco_stride=1, ornament_all=True, tier=tier_, street=is_street)
            if bh is not None:
                placed_blds += 1
            r = math.sqrt(max(float(bld.get("area_m2", 9.0)), 9.0) / math.pi)
            footprints.append((float(bld["cx"]), float(bld["cz"]), r))
        print(f"[KS-055] {cfg['id']}: placed {placed_blds}/{len(sub_blds)} blds, tris so far={sc.mesh.triangle_count()}")
        if os.environ.get('KS055_PROFILE'):
            print('[KS-055] QCOUNT_BLD:', sorted(_QCOUNT.items(), key=lambda t: -t[1]))

        x0, x1, z0, z1 = cfg["box"]
        n_rails = _add_tram_rails(sc, rails, x0, x1, z0, z1)
        n_wire = 0
        n_span = 0
        if key == "center_w":
            # platforms (asymmetric slabs, 2 ribbons)
            n_pl = 0
            for nm in ("plat0", "plat1"):
                if DATA["hub_plats"].get(nm, {}).get("stations"):
                    n_pl += _add_platform(sc, DATA["hub_plats"][nm])
            # masts grounded + cross-span wires anchored to mast arms
            mast_pts = []
            for mp in DATA["masts"].get("center_w", []):
                for s in ("m_a", "m_b"):
                    mx, mz = mp[s]
                    if _add_catenary_mast(sc, mx, mz, rails, height=8.8, arm_len=3.6):
                        mast_pts.append((mx, mz))
            n_wire = _add_catenary_wire(sc, rails, x0, x1, z0, z1)
            _pp = DATA.get("portal_posts", {}).get("center_w") or [[6256.0, -7568.0], [6256.0, -7544.0]]
            _span_anc = list(mast_pts) + [(float(_q[0]), float(_q[1])) for _q in _pp]
            n_span = _add_cross_span_wires(sc, rails, x0, x1, z0, z1, _span_anc, spacing=16.0, margin=0.8)
            _add_catenary_portal(sc, _pp[0][0], _pp[0][1], _pp[1][0], _pp[1][1])
        elif key == "center_e":
            n_pl = 0
            mast_pts = []
            for mp in DATA["masts"].get("center_e", []):
                for s in ("m_a", "m_b"):
                    mx, mz = mp[s]
                    if _add_catenary_mast(sc, mx, mz, rails, height=8.8, arm_len=3.6):
                        mast_pts.append((mx, mz))
            n_wire = _add_catenary_wire(sc, rails, x0, x1, z0, z1)
            _pp = DATA.get("portal_posts", {}).get("center_e") or [[6440.5, -7482.0], [6446.5, -7497.0]]
            # Cycle 9: twin-post lattice gantry at the rail end (6444.5,-7481)-(6448.0,-7492) + anchors over final stub
            # Cycle 10: align gantry beam world height with portal beam (beam_h 7.98 vs portal 8.15 at higher ground)
            _gantry = ((6444.5, -7481.0), (6448.0, -7492.0))
            _add_catenary_portal(sc, _gantry[0][0], _gantry[0][1], _gantry[1][0], _gantry[1][1], beam_h=7.98, contact_drop=1.62)
            # Cycle 10: cantilevered facade wall bracket on north facade of b_069 (6447.33,-7502.18), outward normal (-0.41,0.91)
            # reaching 5.0 m toward the gantry at the aligned portal beam height (~171.84 world)
            _wb_w, _wb_n, _wb_len = (6447.33, -7502.18), (-0.4108, 0.9117), 5.0
            _wb_tip = (_wb_w[0] + _wb_n[0] * _wb_len, _wb_w[1] + _wb_n[1] * _wb_len)
            _wb_gmax = max(float(sc.ground_y(_pp[0][0], _pp[0][1])), float(sc.ground_y(_pp[1][0], _pp[1][1])))
            _wb_y = _wb_gmax + 8.15 - 0.10
            _add_facade_bracket(sc, _wb_w[0], _wb_w[1], _wb_n[0], _wb_n[1], _wb_y, arm_len=_wb_len)
            _span_anc = list(mast_pts) + [(float(_q[0]), float(_q[1])) for _q in _pp] + list(_gantry) + [_wb_tip]
            n_span = _add_cross_span_wires(sc, rails, x0, x1, z0, z1, _span_anc, spacing=16.0, margin=0.8)
            _add_catenary_portal(sc, _pp[0][0], _pp[0][1], _pp[1][0], _pp[1][1])
        elif key == "west":
            n_pl = 0
            mast_pts = []
            for mp in DATA["masts"].get("west", []):
                for s in ("m_a", "m_b"):
                    mx, mz = mp[s]
                    if _add_catenary_mast(sc, mx, mz, rails, height=8.8, arm_len=3.6):
                        mast_pts.append((mx, mz))
            n_wire = _add_catenary_wire(sc, rails, x0, x1, z0, z1)
            n_span = _add_cross_span_wires(sc, rails, x0, x1, z0, z1, mast_pts, spacing=16.0, terminal=False)
        else:
            n_pl = 0

        # Zebras
        n_zb = 0
        for zsite in DATA["zebras"].get(key, []):
            n_zb += _add_zebra_site(sc, zsite)

        # Sidewalks (skip steep runs > 0.032 slope for curb smoothness / zero wavy curb)
        n_sw = 0
        for ri_s, run in enumerate(DATA["sidewalks"].get(key, [])):
            try:
                sw_pts = [tuple(p) for p in run["pts"]]
                gys = [sample_ground_y(sc.fsb, p[0], p[1]) for p in sw_pts]
                sl = [abs(gys[j + 1] - gys[j]) / max(0.3, math.hypot(sw_pts[j + 1][0] - sw_pts[j][0], sw_pts[j + 1][1] - sw_pts[j][1]))
                      for j in range(len(sw_pts) - 1)]
                steep_split = None
                if max(sl) > 0.032:
                    # Split steep runs into contiguous <=0.030 slope segments (>=4 pts, >=6 m) so curbs stay smooth.
                    segs = []
                    cur = [sw_pts[0]]
                    for j in range(len(sw_pts) - 1):
                        if sl[j] <= 0.030:
                            cur.append(sw_pts[j + 1])
                        else:
                            if len(cur) >= 4:
                                segs.append(cur)
                            cur = [sw_pts[j + 1]]
                    if len(cur) >= 4:
                        segs.append(cur)
                    kept = []
                    for sg_ in segs:
                        L_sg = sum(math.hypot(sg_[j + 1][0] - sg_[j][0], sg_[j + 1][1] - sg_[j][1]) for j in range(len(sg_) - 1))
                        if L_sg >= 6.0:
                            kept.append(sg_)
                    if not kept:
                        print(f"[KS-055] skip steep sidewalk {key} {run.get('src')} maxSlope={max(sl):.3f}")
                        continue
                    steep_split = kept
                def _resample_uniform(pts_in, step_m):
                    nseg_ = max(1, int(math.ceil(sum(math.hypot(pts_in[j + 1][0] - pts_in[j][0], pts_in[j + 1][1] - pts_in[j][1])
                                                     for j in range(len(pts_in) - 1)) / float(step_m))))
                    cums = [0.0]
                    for j in range(len(pts_in) - 1):
                        cums.append(cums[-1] + math.hypot(pts_in[j + 1][0] - pts_in[j][0], pts_in[j + 1][1] - pts_in[j][1]))
                    totalL = cums[-1]
                    dense_ = []
                    for k_ in range(nseg_ + 1):
                        tgt_ = totalL * k_ / float(nseg_)
                        jj = 0
                        while jj < len(cums) - 2 and cums[jj + 1] < tgt_:
                            jj += 1
                        segL = max(1e-6, cums[jj + 1] - cums[jj])
                        tt_ = max(0.0, min(1.0, (tgt_ - cums[jj]) / segL))
                        dense_.append((round(pts_in[jj][0] + (pts_in[jj + 1][0] - pts_in[jj][0]) * tt_, 2),
                                       round(pts_in[jj][1] + (pts_in[jj + 1][1] - pts_in[jj][1]) * tt_, 2)))
                    return dense_
                src_nm = str(run.get("src", ""))
                if key == "mid":
                    if src_nm == "edge69283s1":
                        sw_pts = _resample_uniform(sw_pts, 2.0)  # keep fine sampling (curb step >0.04 when coarsened)
                    elif src_nm in ("mid[0]", "mid[1]", "mid[3]", "mid[9]", "edge15167", "edge114569"):
                        sw_pts = _resample_uniform(sw_pts, 3.2)
                    else:
                        dense = []
                        acc_d = 0.0
                        dense.append(sw_pts[0])
                        for j in range(1, len(sw_pts)):
                            ax_, az_ = sw_pts[j - 1]
                            bx_, bz_ = sw_pts[j]
                            L_ = math.hypot(bx_ - ax_, bz_ - az_)
                            acc_d += L_
                            if acc_d >= (3.2 if src_nm == "edge116550s1" else 5.0) and j < len(sw_pts) - 1:
                                dense.append((round(bx_, 2), round(bz_, 2)))
                                acc_d = 0.0
                        if dense[-1] != sw_pts[-1]:
                            dense.append(sw_pts[-1])
                        if len(dense) >= 4:
                            sw_pts = dense
                elif key == "east":
                    if src_nm in ("edge72703s1", "edge36070s1", "edge72704s1"):
                        sw_pts = _resample_uniform(sw_pts, 2.0)
                    elif ri_s == 1:
                        sw_pts = _resample_uniform(sw_pts, 1.6)
                runs_emit = steep_split if steep_split is not None else [sw_pts]
                src_nm0 = str(run.get("src", ""))
                for sg_ in runs_emit:
                    pts_e = sg_
                    L_e = sum(math.hypot(pts_e[j + 1][0] - pts_e[j][0], pts_e[j + 1][1] - pts_e[j][1]) for j in range(len(pts_e) - 1))
                    if steep_split is not None:
                        # Keep steep mountain-edge frontage short & smooth; skip wavy micro-cliffs.
                        if key == "mid" and src_nm0 == "edge20750s1":
                            continue
                        if key == "mid" and L_e > 150.0 and src_nm0 == "edge62887":
                            continue
                        if key == "mid" and L_e > 150.0 and src_nm0 == "edge62887s1":
                            continue
                        if key == "mid" and src_nm0 in ("edge111533s-1", "edge62886s-1"):
                            continue
                        pts_e = _resample_uniform(pts_e, 2.0 if key == "mid" else 1.9)
                    sc.add_sidewalk(pts_e, side=run["side"], width=run["width"], curb_h=0.12,
                                    paver="concrete_block_de", sett_gutter=run["gutter"],
                                    curb_style="granite_de", guard_asphalt=False)
                    n_sw += 1
            except Exception as exc:
                print(f"[KS-055] sidewalk warn {key}: {exc}")

        # Nordstadtpark lawn conform + gravel paths + benches/flowers
        n_lawn = 0
        n_path = 0
        if key == "mid":
            n_lawn = _add_lawn_conform(sc, DATA.get("lawn_cells", []), lift=0.032)
            n_path = _emit_gravel_paths(sc, DATA.get("park_paths", []), half_w=1.0, lift=0.036)
            print(f"[KS-055] park lawn pieces={n_lawn} path segs={n_path}")
            # park benches (base_y from precompute: 9 core path benches)
            for b in DATA.get("benches", [])[:9]:
                try:
                    furniture_de.add_german_park_bench(sc, pos_xz=(b[0], b[1]), yaw=float(b[2]),
                                                       base_y=float(b[3]), length=1.8)
                except Exception as exc:
                    print(f"[KS-055] bench warn: {exc}")
            # Cycle 11: east-exit full bench (index 11, previously culled by [:9] slice) + compact north-trail bench
            try:
                _bl = DATA.get("benches", [])
                _eb = _bl[11] if len(_bl) > 11 else [6234.0, -7900.0, 320.1, 162.975]
                furniture_de.add_german_park_bench(sc, pos_xz=(_eb[0], _eb[1]), yaw=float(_eb[2]),
                                                   base_y=float(_eb[3]), length=1.8)
                _add_park_bench_lite(sc, 6108.5, -7909.5, 100.0, 165.024, length=1.65)
            except Exception as exc:
                print(f"[KS-055] extra bench warn: {exc}")
            # flower beds (raised stone rims + soil + annual color)
            for fl in DATA.get("flowers", [])[:6]:
                try:
                    _add_flower_bed(sc, float(fl[0]), float(fl[1]), float(fl[2]), float(fl[3]))
                except Exception as exc:
                    print(f"[KS-055] flower warn: {exc}")
            # Cycle 7: stone drinking fountain near mid path junction + NORDSTADTPARK wayfinding totem at west trail link
            try:
                _fx_, _fz_ = 6120.0, -7938.0
                _fby = float(footprint_min_ground_y(sc.fsb, _fx_, _fz_, footprint_r=1.45)) - 0.02
                _add_fountain(sc, _fx_, _fz_, _fby)
                _tx_, _tz_ = 6068.0, -7910.0
                _tby = float(footprint_min_ground_y(sc.fsb, _tx_, _tz_, footprint_r=0.45)) - 0.02
                _pmat = sign_mats.get("park")
                if _pmat is not None:
                    _add_park_totem(sc, _tx_, _tz_, 63.4, _tby, _pmat)
                # Cycle 8: park waste bin beside fountain + second NORDSTADTPARK wayfinding totem at east path exit
                _bx_, _bz_ = 6118.0, -7936.0
                _bby = float(footprint_min_ground_y(sc.fsb, _bx_, _bz_, footprint_r=0.30)) - 0.02
                _add_hub_bin(sc, _bx_, _bz_, _bby)
                _tx2_, _tz2_ = 6240.0, -7900.0
                _tby2 = float(footprint_min_ground_y(sc.fsb, _tx2_, _tz2_, footprint_r=0.45)) - 0.02
                if _pmat is not None:
                    _add_park_totem(sc, _tx2_, _tz2_, 56.4, _tby2, _pmat)
                # Cycle 10: third NORDSTADTPARK wayfinding totem at north trail exit + drinking-spout plaque beside fountain
                _tx3_, _tz3_ = 6099.0, -7899.0
                _tby3 = float(footprint_min_ground_y(sc.fsb, _tx3_, _tz3_, footprint_r=0.42)) - 0.02
                if _pmat is not None:
                    _add_park_totem(sc, _tx3_, _tz3_, 62.0, _tby3, _pmat)
                _plq_mat = sign_mats.get("plaque")
                if _plq_mat is not None:
                    _pqx_, _pqz_ = 6122.0, -7938.0
                    _pqby = float(footprint_min_ground_y(sc.fsb, _pqx_, _pqz_, footprint_r=0.30)) - 0.02
                    _add_fountain_plaque(sc, _pqx_, _pqz_, 56.0, _pqby, _plq_mat)
            except Exception as exc:
                print(f"[KS-055] park accent warn: {exc}")
            # Cycle 12: 7th flower bed on north trail lawn + low rough-stone rockery blocks along uphill path edge
            try:
                _add_flower_bed(sc, 6101.0, -7902.5, 0.85, 164.86)
                _nrock = 0
                _p7_ = DATA.get("park_paths", [])[7] if len(DATA.get("park_paths", [])) > 7 else []
                for _ia in range(len(_p7_) - 1):
                    _a_, _b_ = _p7_[_ia], _p7_[_ia + 1]
                    if not (6093.0 <= _a_[0] <= 6101.0 and -7903.0 <= _a_[1] <= -7899.5):
                        continue
                    _dx_, _dz_ = _b_[0] - _a_[0], _b_[1] - _a_[1]
                    _L_ = math.hypot(_dx_, _dz_) or 1.0
                    _nx_, _nz_ = -_dz_ / _L_, _dx_ / _L_
                    _mx_, _mz_ = 0.5 * (_a_[0] + _b_[0]), 0.5 * (_a_[1] + _b_[1])
                    # uphill side is +n (north-west, higher terrain)
                    if float(sample_ground_y(sc.fsb, _mx_ + _nx_ * 1.45, _mz_ + _nz_ * 1.45)) >= float(sample_ground_y(sc.fsb, _mx_ - _nx_ * 1.45, _mz_ - _nz_ * 1.45)):
                        _nrock += _add_rockery_block(sc, _a_[0], _a_[1], _b_[0], _b_[1], 1.48)
                    else:
                        _nrock += _add_rockery_block(sc, _a_[0], _a_[1], _b_[0], _b_[1], -1.48)
                print(f"[KS-055] north rockery blocks={_nrock}")
                # Cycle 13: 3 off-path rough boulders scattered on the north-exit lawn near the rockery
                _nb = 0
                for (_bxp, _bzp, _byaw, _bsx, _bsy, _bsy_h) in (
                    (6104.0, -7898.5, 24.0, 0.48, 0.40, 0.36),
                    (6100.0, -7905.5, -38.0, 0.42, 0.34, 0.30),
                    (6096.5, -7906.0, 68.0, 0.50, 0.36, 0.32),
                ):
                    if not is_asphalt(sc.fsb, _bxp, _bzp):
                        _bby = float(footprint_min_ground_y(sc.fsb, _bxp, _bzp, footprint_r=0.30)) - 0.03
                        _nb += _add_small_boulder(sc, _bxp, _bzp, _byaw, _bby, sx=_bsx, sy=_bsy, height=_bsy_h)
                print(f"[KS-055] north off-path boulders={_nb}")
                # Cycle 14: 4 flat embedded rockery slabs / stepping stones integrated into the north slope edge
                _ns = 0
                for (_sx_, _sz_, _syaw_, _ssx_, _ssy_) in (
                    (6090.0, -7904.5, 18.0, 0.64, 0.48),
                    (6102.5, -7905.0, -32.0, 0.58, 0.44),
                    (6095.5, -7898.5, 64.0, 0.60, 0.46),
                    (6091.5, -7907.5, -12.0, 0.66, 0.50),
                ):
                    if not is_asphalt(sc.fsb, _sx_, _sz_):
                        _sby = float(footprint_min_ground_y(sc.fsb, _sx_, _sz_, footprint_r=0.30)) - 0.02
                        _ns += _add_rockery_slab(sc, _sx_, _sz_, _syaw_, _sby, sx=_ssx_, sy=_ssy_)
                print(f"[KS-055] north rockery slabs={_ns}")
            except Exception as exc:
                print(f"[KS-055] north park accent warn: {exc}")

        # Bus shelters & hub furniture
        n_sh = 0
        avoid_boxes = []
        if key == "west":
            # two authentic shelters near Reuterstrasse stop (validated clear)
            for (sx_, sz_, sy_) in ((6174.0, -7852.0, 90.0), (6174.0, -7857.6, 90.0)):
                if is_asphalt(sc.fsb, sx_, sz_):
                    continue
                gy = min(float(sample_ground_y(sc.fsb, sx_ + ox, sz_ + oz)) for ox in (-1.3, 0, 1.3) for oz in (-1.0, 0, 1.0)) - 0.02
                if _add_auth_shelter(sc, sx_, sz_, sy_, gy, bays=2) is not None:
                    n_sh += 1
        elif key == "center_w":
            for hs in DATA.get("hub_shelters", []):
                if _add_auth_shelter(sc, hs["cx"], hs["cz"], hs["yaw"], float(hs["top_y"]) - 0.03, bays=1) is not None:
                    n_sh += 1
            hub_blist = list(DATA.get("hub_benches", []))
            hub_blist.append({"plat": "plat0", "i": 7, "cx": 6318.26, "cz": -7545.54,
                              "yaw": 155.5, "base_y": 163.083, "facing": -1})
            for hb in hub_blist:
                try:
                    furniture_de.add_german_park_bench(sc, pos_xz=(hb["cx"], hb["cz"]), yaw=float(hb["yaw"]),
                                                       base_y=float(hb["base_y"]), length=1.65)
                except Exception as exc:
                    print(f"[KS-055] hub bench warn: {exc}")
            for hb in DATA.get("hub_bins", []):
                _add_hub_bin(sc, hb["cx"], hb["cz"], float(hb["base_y"]))
            for htot in DATA.get("hub_totems", []):
                try:
                    furniture_de.add_nvv_stop_pylon(sc, pos_xz=(htot["cx"], htot["cz"]), yaw=float(htot["yaw"]),
                                                    base_y=float(htot["base_y"]), add_collider=True)
                except Exception as exc:
                    print(f"[KS-055] totem warn: {exc}")
            # --- Erzbergerstrasse hub station identity: name boards, timetable vitrines, edge lighting ---
            p0_st = DATA["hub_plats"]["plat0"]["stations"]
            p1_st = DATA["hub_plats"]["plat1"]["stations"]
            def _plat_pt(st_list, idx, lat):
                s_ = st_list[idx]
                return (s_["c"][0] + s_["n"][0] * lat, s_["c"][1] + s_["n"][1] * lat, float(s_["top_y"]), s_)
            erzb_mat = sign_mats.get("erzberger") or mb.make_shop_sign_tex("ERZBERGERSTRASSE", bg_rgb=(14, 54, 96), fg_rgb=(250, 250, 250))
            # Platform 0: station name board mid-platform + timetable near south end
            s_ = p0_st[20]
            bx_, bz_, ty_, _s = _plat_pt(p0_st, 20, s_["hw_pos"] - 0.86)
            _add_station_sign(sc, bx_, bz_, math.degrees(math.atan2(-_s["t"][1], _s["t"][0])), ty_ - 0.01, erzb_mat)
            s_ = p0_st[26]
            bx_, bz_, ty_, _s = _plat_pt(p0_st, 26, s_["hw_pos"] - 0.78)
            _add_timetable_board(sc, bx_, bz_, math.degrees(math.atan2(-_s["t"][1], _s["t"][0])), ty_ - 0.01)
            # Platform 1: station name board north end + timetable near south end
            s_ = p1_st[0]
            bx_, bz_, ty_, _s = _plat_pt(p1_st, 0, -(s_["hw_neg"] - 1.13))
            _add_station_sign(sc, bx_, bz_, math.degrees(math.atan2(-_s["t"][1], _s["t"][0])), ty_ - 0.01, erzb_mat)
            s_ = p1_st[13]
            bx_, bz_, ty_, _s = _plat_pt(p1_st, 13, -(s_["hw_neg"] - 0.78))
            _add_timetable_board(sc, bx_, bz_, math.degrees(math.atan2(-_s["t"][1], _s["t"][0])), ty_ - 0.01)
            # Low platform edge luminaires (non-track kerb line): plat0 at st 2, 6, 20; plat1 at st 5, 9, 13
            for idx_l, off_l in ((2, 0.30), (6, 0.34), (20, 0.30)):
                s_l = p0_st[idx_l]
                lx_, lz_, ty_l, _s = _plat_pt(p0_st, idx_l, s_l["hw_pos"] - off_l)
                _add_platform_light(sc, lx_, lz_, ty_l - 0.01, yaw_deg=math.degrees(math.atan2(-_s["t"][1], _s["t"][0])))
            for idx_l, off_l in ((0, 0.34), (5, 0.30), (9, 0.30), (13, 0.30)):
                s_l = p1_st[idx_l]
                lx_, lz_, ty_l, _s = _plat_pt(p1_st, idx_l, -(s_l["hw_neg"] - off_l))
                _add_platform_light(sc, lx_, lz_, ty_l - 0.01, yaw_deg=math.degrees(math.atan2(-_s["t"][1], _s["t"][0])))
            # Taller platform-end luminaires: plat0 north end (st 0) + south end (st 28), plat1 south end (st 12)
            for idx_t, non_t, off_t in ((0, 1, 0.36), (28, 1, 0.36)):
                s_t = p0_st[idx_t]
                hw_t = s_t["hw_pos"] if non_t > 0 else s_t["hw_neg"]
                tx_, tz_, ty_t, _s = _plat_pt(p0_st, idx_t, non_t * (hw_t - off_t))
                _add_tall_platform_light(sc, tx_, tz_, ty_t - 0.01, yaw_deg=math.degrees(math.atan2(-_s["t"][1], _s["t"][0])))
            s_t = p1_st[12]
            tx_, tz_, ty_t, _s = _plat_pt(p1_st, 12, -(s_t["hw_neg"] - 0.36))
            _add_tall_platform_light(sc, tx_, tz_, ty_t - 0.01, yaw_deg=math.degrees(math.atan2(-_s["t"][1], _s["t"][0])))
            # Hanging station-name plaques under both shelter roofs
            for hs_ in DATA.get("hub_shelters", []):
                _add_hanging_shelter_sign(sc, float(hs_["cx"]), float(hs_["cz"]), float(hs_["yaw"]), float(hs_["top_y"]) - 0.03, erzb_mat)
            # Platform 1 live departure display (Cycle 7): blue ABFAHRTEN header + timetable screen, grounded anthracite pylon
            s_d = p1_st[9]
            dx_, dz_, dty_, _sd = _plat_pt(p1_st, 9, -1.05)
            _dep_mat = sign_mats.get("abfahrt")
            if _dep_mat is not None:
                _add_departure_display(sc, dx_, dz_, math.degrees(math.atan2(-_sd["t"][1], _sd["t"][0])), dty_ - 0.01, _dep_mat)
            # Cycle 8: NVV ticket machine cabinet on plat0 at st 4 non-track edge (6322.36,-7543.91)
            s_c = p0_st[4]
            cx_, cz_, cty_, _sc = _plat_pt(p0_st, 4, s_c["hw_pos"] - 0.42)
            _add_ticket_cabinet(sc, cx_, cz_, math.degrees(math.atan2(-_sc["t"][1], _sc["t"][0])), cty_ - 0.01,
                                sign_mats.get("nvv"), sign_mats.get("nvvroundel"), sign_mats.get("nfc"),
                                sign_mats.get("nvvmap"))
        elif key == "center_e":
            # Safran/ASB stop shelter (validated clear)
            for (sx_, sz_, sy_) in ((6462.0, -7856.0, 90.0),):
                if not is_asphalt(sc.fsb, sx_, sz_):
                    gy = min(float(sample_ground_y(sc.fsb, sx_ + ox, sz_ + oz)) for ox in (-1.3, 0, 1.3) for oz in (-1.0, 0, 1.0)) - 0.02
                    if _add_auth_shelter(sc, sx_, sz_, sy_, gy, bays=2) is not None:
                        n_sh += 1
        elif key == "east":
            for (sx_, sz_, sy_) in ((6474.0, -7855.0, 270.0),):
                if not is_asphalt(sc.fsb, sx_, sz_):
                    gy = min(float(sample_ground_y(sc.fsb, sx_ + ox, sz_ + oz)) for ox in (-1.3, 0, 1.3) for oz in (-1.0, 0, 1.0)) - 0.02
                    if _add_auth_shelter(sc, sx_, sz_, sy_, gy, bays=2) is not None:
                        n_sh += 1
        avoid_boxes = [tuple(cb["aabb"]) for cb in sc.collision_boxes if cb.get("kind") == "bus_shelter"]

        # Street furniture (pylons/planters/postbox/bollard/meter/signs) — grounded base_y from footprint min
        furn_cfg = {
            "west": [
                ("pylon", 6171.0, -7858.0, {"yaw": 1.57, "rmax": 14.0}),
                ("bench", 6178.0, -7848.0, {"yaw": 90.0, "rmax": 16.0}),
                ("planter", 6178.0, -7861.0, {"yaw": 0.0}),
                ("bollard", 6170.0, -7862.0, {"yaw": 0.0}),
                ("postbox", 6150.0, -7708.0, {"yaw": 0.0}),
                ("meter", 6090.0, -7706.0, {"yaw": 0.0}),
                ("sign", 6105.0, -7708.0, {"yaw": 0.0, "code": "Z205"}),
                ("sign", 6176.0, -7866.0, {"yaw": 1.57, "code": "H"}),
                ("sign", 6180.0, -7566.0, {"yaw": 0.0, "code": "Z274-30"}),
            ],
            "center_w": [
                ("pylon", 6315.0, -7551.0, {"yaw": 152.9, "rmax": 10.0}),
                ("postbox", 6285.0, -7650.0, {"yaw": 0.0}),
                ("planter", 6320.0, -7635.0, {"yaw": 0.0}),
                ("sign", 6325.0, -7540.0, {"yaw": 2.67, "code": "H"}),
            ],
            "center_e": [
                ("pylon", 6448.0, -7848.0, {"yaw": 1.57, "rmax": 16.0}),
                ("bench", 6460.0, -7835.0, {"yaw": 0.0, "rmax": 16.0}),
                ("planter", 6400.0, -7700.0, {"yaw": 0.0}),
                ("sign", 6375.0, -7560.0, {"yaw": 0.0, "code": "Z205"}),
                ("sign", 6440.0, -7760.0, {"yaw": 0.0, "code": "Z215"}),
            ],
            "east": [
                ("pylon", 6459.0 + 20.0, -7848.0, {"yaw": 1.57, "rmax": 16.0}),
                ("bench", 6505.0, -7840.0, {"yaw": 0.0, "rmax": 16.0}),
                ("planter", 6557.0, -7703.0, {"yaw": 0.0, "rmax": 6.0}),
                ("planter", 6520.0, -7740.0, {"yaw": 0.0}),
                ("planter", 6600.0, -7590.0, {"yaw": 0.0}),
                ("bench", 6620.0, -7760.0, {"yaw": 0.0}),
                ("bollard", 6640.0, -7560.0, {"yaw": 0.0}),
                ("postbox", 6560.0, -7720.0, {"yaw": 0.0}),
                ("sign", 6525.0, -7585.0, {"yaw": 0.0, "code": "Z205"}),
                ("sign", 6635.0, -7690.0, {"yaw": 0.0, "code": "Z215"}),
            ],
            "mid": [
                ("bench", 6138.55, -7957.77, {"yaw": 210.0, "rmax": 8.0}),
                ("bench", 6150.25, -7963.31, {"yaw": 206.1, "rmax": 8.0}),
                ("bench", 6136.5, -7984.11, {"yaw": 24.5, "rmax": 8.0}),
                ("bench", 6113.81, -7970.97, {"yaw": 26.6, "rmax": 8.0}),
                ("bench", 6110.82, -7957.97, {"yaw": 192.0, "rmax": 8.0}),
                ("sign", 6085.0, -7905.0, {"yaw": 0.0, "code": "Z205"}),
                ("sign", 6450.0, -7866.0, {"yaw": 1.57, "code": "H"}),
            ],
            "south": [
                ("bench", 6120.0, -8205.0, {"yaw": 0.0}),
                ("bench", 6480.0, -8205.0, {"yaw": 0.0}),
                ("planter", 6170.0, -8208.0, {"yaw": 0.0}),
                ("planter", 6520.0, -8208.0, {"yaw": 0.0}),
                ("postbox", 6150.0, -8200.0, {"yaw": 0.0}),
                ("recycling", 6420.0, -8200.0, {"yaw": 0.0}),
                ("sign", 6125.0, -8215.0, {"yaw": 0.0, "code": "Z205"}),
                ("sign", 6460.0, -8215.0, {"yaw": 0.0, "code": "Z215"}),
            ],
        }[key]
        extra_avoid = list(avoid_boxes)
        for it in furn_cfg:
            kind, cx, cz = it[0], it[1], it[2]
            extra = it[3] if len(it) > 3 else {}
            if kind == "bench" and key == "mid":
                continue  # park benches already placed from precompute (grounded base_y)
            if kind in ("shelter", "hedge"):
                continue
            pos = _safe_spot(sc, cx, cz, footprints, pad=1.4, rmax=extra.get("rmax", 26.0), bld_margin=2.6, avoid=extra_avoid)
            if pos is None:
                continue
            wx, wz = pos
            # grounded base_y = min ground across footprint - small embed
            if kind == "bench":
                r_f = 1.0
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=r_f) - 0.025
                try:
                    furniture_de.add_german_park_bench(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by, length=1.8)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "planter":
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.82) - 0.02
                try:
                    furniture_de.add_hex_concrete_planter(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by, with_shrub=True)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "pylon":
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.34) - 0.01
                try:
                    furniture_de.add_nvv_stop_pylon(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "bollard":
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.25) - 0.01
                try:
                    furniture_de.add_stvo_bollard(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "postbox":
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.42) - 0.02
                try:
                    furniture_de.add_deutsche_post_box(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "meter":
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.30) - 0.01
                try:
                    furniture_de.add_parking_meter_de(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "recycling":
                by = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=1.15) - 0.02
                try:
                    furniture_de.add_glass_recycling_bank(sc, pos_xz=(wx, wz), yaw=extra.get("yaw", 0.0), base_y=by)
                except Exception as exc:
                    print(f"[KS-055] furniture {kind} warn: {exc}")
            elif kind == "sign":
                _add_stvo_sign_safe(sc, (wx, wz), extra.get("yaw", 0.0), code=extra.get("code", "Z205"))

        # Hedges (thicker alpha-MASK)
        n_hed = 0
        for h in DATA["hedges"].get(key, []):
            n_hed += _add_hedge_light(sc, h, height=float(h.get("height", 1.20)), width=float(h.get("width", 1.34)))

        # Curbside tree-pit grates (Baumscheibe) around street trees
        n_pits = 0
        for tp in DATA.get("tree_pits", {}).get(key, []):
            try:
                streets.add_tree_pit_baumscheibe(sc, float(tp[0]), float(tp[1]), size=1.24, depth=0.04, edge_w=0.10)
                n_pits += 1
            except Exception as exc:
                print(f"[KS-055] tree pit warn {key} {tp}: {exc}")

        # Parked cars & grounded bike racks
        n_cars = 0
        for car in DATA["cars"].get(key, []):
            n_cars += _add_car(sc, car)
        n_bikes = 0
        for bk_ in DATA["bikes"].get(key, []):
            bx_, bz_, byaw, bgy = bk_
            n_bikes += _add_bike_rack(sc, float(bx_), float(bz_), float(byaw), float(bgy))

        # Lamps
        n_lp = 0
        for px, pz in DATA["lamps"].get(key, []):
            if is_asphalt(sc.fsb, px, pz):
                continue
            n_before = len(sc.lamp_positions)
            try:
                sc.add_lamp_row([(px, pz)], spacing=500.0, style="de_galv_led", min_dedup_m=16.0, height=8.0)
            except Exception as exc:
                print(f"[KS-055] lamp warn: {exc}")
            if len(sc.lamp_positions) > n_before:
                n_lp += 1

        # Native trees from precomputed species list
        n_trees = 0
        for t in DATA["trees"].get(key, []):
            try:
                sc.add_tree((float(t["x"]), float(t["z"])), species=str(t.get("species", "linden")),
                            scale=float(t.get("scale", 1.0)), yaw_deg=float(t.get("yawDeg", 0.0)))
                n_trees += 1
            except Exception as exc:
                print(f"[KS-055] tree warn: {exc}")

        # ---- export & verify ----
        glb_name = f"{cfg['id']}.glb"
        glb_path = os.path.join(OUT_DIR, glb_name)
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        # Cycle 11: enforce the 2.15 MiB sector cap directly at compaction so the (68,384) tier always runs
        ok, report = sc.build_and_verify(glb_path, max_mib=2.15, out_manifest_json=manifest_path, raise_on_fail=False)
        print(
            f"[KS-055] {cfg['id']}: ok={ok} size={report.get('size_mib', 0.0):.3f} MiB "
            f"verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} road_hits={report.get('road_hits', '?')} "
            f"lev={report.get('max_levitation_m', '?')} sink={report.get('wheel_sink_m', '?')} curb={report.get('wavy_curb_ok', '?')} "
            f"trees={n_trees} rails={n_rails} plats={n_pl} zebra={n_zb} wires={n_wire}+{n_span} sw={n_sw} sh={n_sh} "
            f"hed={n_hed} pits={n_pits} lp={n_lp} cars={n_cars} bikes={n_bikes} lawn={n_lawn} path={n_path} "
            f"errors={report.get('errors', [])[:4]}"
        )
        scene_specs.append({
            "scene": sc,
            "key": key,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [],
        })

    res = kbk.register_sector_scenes(
        SECTOR_ID,
        scene_specs,
        supersedes=list(sec.get("existing_landmark_ids") or []),
    )
    # Pin groundAnchor to exact scene anchor so audit/engine placement matches MapScene anchor_y.
    lm_path = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks.json"
    lm_data = json.load(open(lm_path, "r", encoding="utf-8"))
    my_entries = [b for b in lm_data.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
    changed = False
    for e in my_entries:
        if "_tree_" not in str(e.get("id", "")):
            e["groundAnchor"] = [round(float(e["x"]), 3), round(float(e["z"]), 3)]
            e["yOffset"] = 0.0
            changed = True
    if changed:
        ksh.register_sector_entries(SECTOR_ID, my_entries, supersedes=list(sec.get("existing_landmark_ids") or []))
        obs = {e["id"]: e for e in my_entries if "_tree_" not in e["id"]}
        for e in my_entries:
            if "_tree_" not in e["id"]:
                obs[e["id"]].update(e)
        for spec in scene_specs:
            rp = spec["report"]
            eid = spec["id"]
            if eid in obs:
                print(f"[KS-055] REGISTERED {eid}: size={rp.get('size_mib')} verts={rp.get('verts')} road_hits={rp.get('road_hits')} "
                      f"lev={rp.get('max_levitation_m')} sink={rp.get('wheel_sink_m')} curb={rp.get('wavy_curb_ok')} "
                      f"masks={len(obs[eid].get('masks', []))} cbs={len(obs[eid].get('collisionBoxes', []))}")
    else:
        for spec in scene_specs:
            rp = spec["report"]
            print(f"[KS-055] REGISTERED {spec['id']}: size={rp.get('size_mib')} verts={rp.get('verts')} road_hits={rp.get('road_hits')} "
                  f"lev={rp.get('max_levitation_m')} sink={rp.get('wheel_sink_m')} curb={rp.get('wavy_curb_ok')}")
    print("[KS-055] register_sector_scenes result:", res)
    return scene_specs, res


def _sign_key_for(bld):
    s = _ascii_low((bld.get("name") or "") + " " + (bld.get("shop_name") or ""))
    for pat, key in SIGN_RULES:
        if pat in s:
            return key
    return None


if __name__ == "__main__":
    build()
