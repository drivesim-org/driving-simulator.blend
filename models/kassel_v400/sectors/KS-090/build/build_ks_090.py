#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-090 — Habichtswald Ost / Dornberg Foothills (Tier 3) Cycle 2 Builder.

Builds 5 clean sub-block GLBs (<= 2.20 MiB each, NO heavy decimation):
  1. ks090_marstall_palace       — Bespoke 3-wing slate-roofed Marstall (dormers, pedimented
                                    courtyard risalit, chimneys) + bespoke mansard Kavalierhaus
                                    + Gartnerhaus / Reithalle / outbuildings.
  2. ks090_gewaechshaus_anzucht  — Bespoke historic glass-lattice Grosses Gewaechshaus
                                    (pilasters, dense mullion ribs, glazed gable, cresting,
                                    central lantern/finial) + Anzuchtgartnerei twin glasshouses.
  3. ks090_hotel_ensemble        — Bespoke 6-part Schlosshotel with grand portico, slate roofs,
                                    dormers + Oekonomiegebaude, Remise, Wachhaus, Alte Post.
  4. ks090_daspel_residential    — 73 matched hillside homes, balconies, hillside curb ribbons,
                                    stone retaining walls, street lamps, hedges & 110 trees.
  5. ks090_habichtswald_foothills — Habichtswald East woodland: bespoke Aquaedukt stone arcade,
                                    Merkurtempel octagonal portico, stone castle towers,
                                    Hexenhauschen + 400+ mixed-species native trees.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import PIL  # noqa: F401
except Exception:
    pass
import bpy
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_ground_y, is_asphalt
from mapkit.props import STVO_ATLAS_UV, footprint_min_ground_y
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-090"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-090"
ASSETS_DIR = ksh.ASSETS_DIR
LABEL_DIR = os.path.join(ASSETS_DIR, "landmarks")
EXPORT_DIR = os.path.join(SDIR, "exports")
os.makedirs(LABEL_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

BBOX = [200.0, 1500.0, -8250.0, -7100.0]
# Cycle 5 stock FSB building cover masks (each <= ~46 m per axis so the engine coverOf() treats every
# box as an exact whole-cover box instead of a 5 m rasterized cover grid). Covers the full stock
# Marstall, Schlosshotel, Grosses Gewaechshaus, Anzuchtgaertnerei, Aquaedukt ruin chain & small
# hillside outbuildings so zero raw grey-rubble stock walls leak beside bespoke landmarks.
COVER_MASKS = {
    "ks090_marstall_palace": [
        (874.39, 911.44, -7257.55, -7224.03),
        (874.39, 911.44, -7224.03, -7190.51),
        (911.44, 948.49, -7257.55, -7224.03),
        (911.44, 948.49, -7224.03, -7190.51),
    ],
    "ks090_gewaechshaus_anzucht": [
        (856.07, 895.70, -7141.85, -7123.69),
        (895.70, 935.33, -7141.85, -7123.69),
        (979.87, 991.43, -7101.50, -7100.10),
        (815.70, 873.20, -7284.30, -7245.30),      # full stock Anzuchtgaertnerei footprint
    ],
    "ks090_hotel_ensemble": [
        (960.40, 1005.74, -7272.90, -7238.17),
        (960.40, 1005.74, -7238.17, -7203.40),
        (1005.74, 1051.45, -7272.90, -7238.17),
        (1005.74, 1051.45, -7238.17, -7203.40),
    ],
    "ks090_daspel_west": [
        (1142.95, 1148.63, -7751.55, -7748.03),
        (1257.03, 1262.41, -7679.05, -7675.35),
        (1231.39, 1234.87, -7669.01, -7664.93),
        (1198.15, 1206.70, -7685.80, -7678.90),
        (1092.71, 1097.65, -7381.05, -7377.31),
        (1203.89, 1207.41, -7380.79, -7376.47),
    ],
    "ks090_daspel_east": [
        (1413.05, 1417.59, -7614.63, -7609.95),
        (1338.11, 1342.21, -7589.81, -7585.35),
        (1298.27, 1304.03, -7657.01, -7652.07),
        (1395.05, 1399.89, -7618.63, -7615.49),
        (1307.89, 1313.15, -7283.89, -7279.53),
        (1330.05, 1335.39, -7273.13, -7267.67),
        (1311.21, 1315.97, -7228.39, -7222.77),
        (1347.75, 1353.09, -7230.87, -7225.97),
        (1329.23, 1332.91, -7177.85, -7174.99),
    ],
    "ks090_habichtswald_foothills": [
        (406.60, 413.10, -7235.50, -7228.30),      # full stock Merkurtempel footprint
        (488.35, 501.80, -7140.00, -7127.05),      # stock t9VK Aquaedukt hull
        (497.50, 505.20, -7128.90, -7122.30),      # stock t9VM hull (+ margin)
        (501.00, 510.55, -7124.80, -7115.80),      # stock t9VN hull (+ margin for arcade bay)
        (510.90, 517.20, -7122.90, -7116.30),      # stock t9VO tower hull (+ margin)
    ],
}
# Species supported by BOTH mapkit MapScene.register_tree AND kbk.NATIVE_TREE_GLBS
VALID_TREE_SPECIES = {"linden", "oak", "birch", "conifer"}
SPECIES_GLB = {
    "linden": "tree_linden_lod1.glb",
    "oak": "tree_oak_lod1.glb",
    "birch": "tree_birch_lod1.glb",
    "conifer": "tree_conifer_lod1.glb",
}


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def poly_centroid(pts):
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    return cx, cz


def ensure_ccw(pts):
    return list(pts) if poly_signed_area(pts) >= 0.0 else list(reversed(pts))


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def _covers_asphalt(scene, x, z, pad=0.85):
    f = scene.fsb
    if is_asphalt(f, x, z):
        return True
    if pad <= 0.0:
        return False
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if is_asphalt(f, x + ox, z + oz):
            return True
    return False


def safe_footprint(scene, pts, min_area=12.0, pad=0.45):
    pts = ensure_ccw(pts)
    if len(pts) < 3:
        return None
    if abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.97, 0.94, 0.91, 0.88, 0.84, 0.80, 0.75, 0.70, 0.65):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.8)))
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
                                  clean[(i + 1) % len(clean)][1] - clean[i][1]) < 0.12 for i in range(len(clean))):
                    return None
                return clean
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def _vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def emit_quad_n(sc, pts_w, mat, expect_n_w, uv_scale=None, smooth=False):
    """Emit a quad (world coords) guaranteed facing expect_n_w (world vector)."""
    locs = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    n1 = _vcross(_vsub(locs[1], locs[0]), _vsub(locs[2], locs[0]))
    n2 = _vcross(_vsub(locs[2], locs[0]), _vsub(locs[3], locs[0]))
    nl = (n1[0] + n2[0], n1[1] + n2[1], n1[2] + n2[2])
    ex = (expect_n_w[0], -expect_n_w[2], expect_n_w[1])
    if nl[0] * ex[0] + nl[1] * ex[1] + nl[2] * ex[2] < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=uv_scale, smooth=smooth)


def emit_tri_n(sc, pts_w, mat, expect_n_w, uv_scale=None):
    locs = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    n1 = _vcross(_vsub(locs[1], locs[0]), _vsub(locs[2], locs[0]))
    ex = (expect_n_w[0], -expect_n_w[2], expect_n_w[1])
    if n1[0] * ex[0] + n1[1] * ex[1] + n1[2] * ex[2] < 0.0:
        locs = [locs[0], locs[2], locs[1]]
    u0 = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
    e_u = math.sqrt(sum((locs[1][k] - locs[0][k]) ** 2 for k in range(3))) * u0
    e_v = math.sqrt(sum((locs[2][k] - locs[0][k]) ** 2 for k in range(3))) * u0
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (e_u, 0.0), (e_u * 0.5, e_v)], smooth=False)


def add_obox(sc, cx, cz, yaw_deg, length, width, y0, y1, mat, top=True, bottom=False):
    """Oriented box in world XZ (yaw measured from +X toward +Z)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hl, hw = length * 0.5, width * 0.5
    pts = [
        (cx + ux * (-hl) + vx * (-hw), cz + uz * (-hl) + vz * (-hw)),
        (cx + ux * (hl) + vx * (-hw), cz + uz * (hl) + vz * (-hw)),
        (cx + ux * (hl) + vx * (hw), cz + uz * (hl) + vz * (hw)),
        (cx + ux * (-hl) + vx * (hw), cz + uz * (-hl) + vz * (hw)),
    ]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx, nz = mx - cx, mz - cz
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        emit_quad_n(sc, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])],
                    mat, (nx, 0.0, nz))
    if top:
        emit_quad_n(sc, [(p[0], y1, p[1]) for p in pts], mat, (0.0, 1.0, 0.0))
    if bottom:
        emit_quad_n(sc, [(p[0], y0, p[1]) for p in pts], mat, (0.0, -1.0, 0.0))


def add_cylin(sc, wx, wz, y0, y1, radius, mat, segs=12, cap_top=True, cap_bottom=False):
    c = sc.to_local(wx, y0, wz)
    sc.mesh.add_cylinder_world(c[0], c[1], y0 - sc.anchor_y, y1 - sc.anchor_y, radius, mat,
                               segs=segs, cap_top=cap_top, cap_bottom=cap_bottom)


def add_dormer(sc, wx, wz, y_base, nx, nz, width=1.45, out_d=0.18, back_d=1.85, height=1.62,
               wall_mat="roof_slate_de", frame_mat="WhiteFrameDE", glass_mat="THA7WindowAtlasDE",
               roof_mat="roof_slate_de"):
    """Classic slate Dachgaube with white-framed glazed front & pitched cap."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw = width * 0.5
    y0, y1 = y_base, y_base + height

    def P(u, d, y):
        return (wx + tx * u + nx * d, y, wz + tz * u + nz * d)

    # Cheek walls (sides)
    for sgn in (-1.0, 1.0):
        u = sgn * hw
        emit_quad_n(sc, [P(u, -back_d, y0), P(u, out_d, y0), P(u, out_d, y1), P(u, -back_d, y1)],
                    wall_mat, (tx * sgn, 0.0, tz * sgn))
    # Front gable triangle / wall above window
    emit_quad_n(sc, [P(-hw, out_d, y1 - 0.02), P(hw, out_d, y1 - 0.02), P(0.0, out_d, y1 + 0.50), P(0.0, out_d, y1 + 0.50)],
                wall_mat, (nx, 0.0, nz))
    # Glass pane
    emit_quad_n(sc, [P(-hw * 0.72, out_d, y0 + 0.30), P(hw * 0.72, out_d, y0 + 0.30),
                     P(hw * 0.72, out_d, y1 - 0.22), P(-hw * 0.72, out_d, y1 - 0.22)],
                glass_mat, (nx, 0.0, nz))
    # White 3D frame + mullion
    fd = out_d + 0.055
    fw = 0.085
    bars = [
        (-hw, -hw + fw, y0, y1), (hw - fw, hw, y0, y1),
        (-hw, hw, y1 - fw, y1), (-hw, hw, y0, y0 + fw),
        (-0.035, 0.035, y0 + fw, y1 - fw),
        (-hw * 0.72, hw * 0.72, y0 + 0.30 + (y1 - y0) * 0.42 - 0.03, y0 + 0.30 + (y1 - y0) * 0.42 + 0.03),
    ]
    for (u0, u1, ya, yb) in bars:
        emit_quad_n(sc, [P(u0, fd, ya), P(u1, fd, ya), P(u1, fd, yb), P(u0, fd, yb)],
                    frame_mat, (nx, 0.0, nz))
    # Sill
    emit_quad_n(sc, [P(-hw - 0.08, out_d + 0.10, y0 + 0.22), P(hw + 0.08, out_d + 0.10, y0 + 0.22),
                     P(hw + 0.08, fd, y0 + 0.30), P(-hw - 0.08, fd, y0 + 0.30)],
                frame_mat, (0.0, 1.0, -0.2))
    # Pitched dormer roof slopes
    y_e = y1 - 0.03
    y_r = y1 + 0.58
    for sgn in (-1.0, 1.0):
        u_e = sgn * (hw + 0.13)
        pts = [P(u_e, -back_d, y_e), P(u_e, out_d + 0.16, y_e), P(0.0, out_d + 0.16, y_r), P(0.0, -back_d, y_r)]
        emit_quad_n(sc, pts, roof_mat, (tx * sgn * 0.5, 0.85, tz * sgn * 0.5))


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="casement", y_ground_base=None, with_spine=True):
    """Lightweight 3D proud-framed German window with glass, frame, mullion, sill, optional grounded spine."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        onx, ony = nx, -nz
        if cnx * onx + cny * ony >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])

    # Grounded spine welded to bottom-left corner (keeps standalone window comp anchored)
    if with_spine:
        yb = y_ground_base
        a_gl = scene.to_local(*pt(u0 + 0.01, y0, 0.03))
        b_in = scene.to_local(*pt(u0 + 0.01, y0, -0.06))
        c_in = scene.to_local(*pt(u0 + 0.01, yb, -0.06))
        d_in = scene.to_local(*pt(u0 + 0.05, yb, -0.06))
        e_top = scene.to_local(*pt(u0 + 0.05, y0, -0.06))
        f_back = scene.to_local(*pt(u0 + 0.05, y0, 0.03))
        scene.mesh.add_quad_auto_uv(a_gl, b_in, c_in, d_in, wall_mat)
        scene.mesh.add_quad_auto_uv(a_gl, d_in, e_top, f_back, wall_mat)

    # Glass pane
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if style == "lite":
        # Compact painted white frame surround (single fascia quad) + sill for dense hillside suburbs
        quad(u0 - 0.06, u0 + 0.04, y0, y1 + 0.04, 0.062, frame_mat)
        quad(u1 - 0.04, u1 + 0.06, y0, y1 + 0.04, 0.062, frame_mat)
        quad(u0 - 0.06, u1 + 0.06, y1 - 0.04, y1 + 0.05, 0.062, frame_mat)
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.09, y0 - 0.045, 0.12, frame_mat)
        return
    # 3D outer frame
    fw = 0.085
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple":
        um = uc
        quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.045, "DarkMetalFrameDE")
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.14, frame_mat)


def add_roof_clutter(scene, bld, seed=1, add_hvac=False, add_chimney=True, brick_mat="brick_chimney_de"):
    rng = random.Random(seed)
    fp = bld.footprint
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    y_top = bld.eave_y + (0.16 if bld.roof == "flat" else bld.roof_h * 0.55)
    if bld.roof == "flat" and add_hvac:
        for k in range(rng.randint(1, 2)):
            w = rng.uniform(2.0, 3.4)
            h = rng.uniform(0.9, 1.5)
            d = rng.uniform(2.0, 3.0)
            ox = (k - 0.5) * 4.0
            add_world_box(scene, cx + ox - w * 0.5, bld.eave_y, cz - d * 0.5,
                          cx + ox + w * 0.5, bld.eave_y + 0.16 + h, cz + d * 0.5, "concrete_conc")
    elif add_chimney:
        area = abs(poly_signed_area([(float(p[0]), float(p[1])) for p in fp]))
        nch = max(2, min(6, int(area / 320.0) + 1))
        for _ in range(nch):
            ox = rng.uniform(-3.0, 3.0)
            oz = rng.uniform(-2.5, 2.5)
            add_world_box(scene, cx + ox - 0.42, y_top - 1.5, cz + oz - 0.42,
                          cx + ox + 0.42, y_top + 1.35, cz + oz + 0.42, brick_mat)


def _ensure_ks090_proc_tex(mb):
    """Generate Cycle 5 baseline-SOF0 procedural JPEG textures once per cache dir:
    ConservatoryGlassDE (luminous sky-reflective glazing + botanical silhouettes) and crisp
    clipped boxwood side/top foliage tiles."""
    import numpy as np
    from PIL import Image
    cdir = mb.cache_dir
    os.makedirs(cdir, exist_ok=True)

    def _save(im, fn, q=88):
        p = os.path.join(cdir, fn)
        if not os.path.exists(p):
            im.convert("RGB").save(p, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=0)
            with open(p, "rb") as f:
                assert b"\xff\xc2" not in f.read(), "progressive JPEG rejected"
        return p

    # ---- ConservatoryGlassDE (384x384, Cycle 6): luminous sky-cyan reflective glazing with
    # richer botanical interior silhouettes incl. tall palm crowns & radiating fronds that read
    # clearly in the central pavilion gable and lift the lower wing glass bases.
    cg_path = os.path.join(cdir, "ks090_conservatory_glass_de_c6.jpg")
    if not os.path.exists(cg_path):
        W = 384
        rng = np.random.default_rng(9096)
        yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
        v = yy / (W - 1.0)
        top = np.array([194.0, 230.0, 248.0], dtype=np.float32)
        mid = np.array([150.0, 208.0, 232.0], dtype=np.float32)
        bot = np.array([92.0, 150.0, 108.0], dtype=np.float32)
        t1 = np.clip(v / 0.56, 0.0, 1.0)[..., None]
        t2 = np.clip((v - 0.56) / 0.44, 0.0, 1.0)[..., None]
        arr = top[None, None, :] * (1 - t1) + mid[None, None, :] * t1
        arr = arr * (1 - t2) + bot[None, None, :] * t2
        # Soft diagonal sky reflection streaks (stronger near the upper panes)
        diag = (xx * 0.78 + yy * 0.62) / W
        streak = np.zeros_like(v)
        for c0, wd, amp in ((0.13, 0.06, 44.0), (0.31, 0.05, 36.0), (0.52, 0.085, 30.0), (0.76, 0.055, 20.0)):
            d = (diag - c0) / wd
            streak += amp * np.exp(-d * d)
        streak *= (1.0 - 0.66 * v)
        arr += streak[..., None] * np.array([0.84, 0.97, 1.06], dtype=np.float32)
        # Gently lift the very bottom interior glass (bounce light from the pale gravel forecourt)
        arr += (0.38 * np.clip((v - 0.55) / 0.45, 0.0, 1.0)[..., None]) * np.array([26.0, 34.0, 30.0], dtype=np.float32)
        foliage = np.zeros((W, W), dtype=np.float32)

        def add_blob(cx_, cy_, rx_, ry_, ang_, strength):
            ca, sa = math.cos(ang_), math.sin(ang_)
            dx = xx - cx_
            dy = yy - cy_
            u_ = dx * ca + dy * sa
            v_ = -dx * sa + dy * ca
            blob = np.exp(-((u_ / rx_) ** 2 + (v_ / ry_) ** 2) * 1.55)
            return np.maximum(foliage, blob * strength)

        # Broad tropical foliage clumps across lower 55% of glazing
        for _ in range(46):
            cx_ = rng.uniform(0, W)
            cy_ = rng.uniform(W * 0.46, W * 1.04)
            foliage = add_blob(cx_, cy_, rng.uniform(13, 34), rng.uniform(9, 22),
                               rng.uniform(-0.9, 0.9), rng.uniform(0.45, 0.86))
        # Curved fern fronds rising from the floor
        for _k in range(12):
            fx = rng.uniform(W * 0.05, W * 0.95)
            bend = rng.uniform(-0.34, 0.34) * W
            fh = rng.uniform(0.34, 0.56) * W
            for st in range(8):
                frac = st / 7.0
                px_ = fx + bend * frac * frac + rng.uniform(-5, 5)
                py_ = W * 1.01 - frac * fh
                foliage = add_blob(px_, py_, 8.0 + 5.0 * (1.0 - frac), 10.0 + 6.0 * (1.0 - frac),
                                   rng.uniform(-0.3, 0.3), 0.58)
        # Tall greenhouse palm crowns (trunk + radiating feather fronds) centred & flanking so they
        # frame the central pavilion gable and read through the wing bays.
        palm_specs = [(0.50, 0.305, 1.00), (0.20, 0.355, 0.88), (0.80, 0.355, 0.88),
                      (0.345, 0.395, 0.72), (0.655, 0.395, 0.72)]
        for (pxf, pyf, pscale) in palm_specs:
            pcx, pcy = pxf * W, pyf * W
            # trunk (tapered, gently curved) down to the bottom
            ntr = 16
            for st in range(ntr):
                frac = st / (ntr - 1.0)
                tx_ = pcx + 7.0 * pscale * math.sin(frac * 1.8) + 2.0 * pscale * frac
                ty_ = pcy + frac * (W * 1.02 - pcy)
                foliage = add_blob(tx_, ty_, (6.2 - 2.2 * frac) * pscale, 11.0 * pscale, 0.0, 0.90)
            # crown heart
            foliage = add_blob(pcx, pcy, 22.0 * pscale, 16.0 * pscale, 0.0, 0.95)
            # 11 arching fronds with paired leaflets
            for fr_i in range(11):
                ang = -math.pi * 0.96 + (math.pi * 1.92) * fr_i / 10.0
                droop = 0.55 + 0.28 * abs(math.cos(ang))
                flen = (50.0 + 18.0 * abs(math.sin(ang))) * pscale
                nx_fr = math.cos(ang)
                ny_fr = math.sin(ang) * 0.55 - droop * 0.35
                for st in range(11):
                    frac = (st + 0.5) / 11.0
                    # parabola arching out then drooping
                    fxp = pcx + nx_fr * flen * frac
                    fyp = pcy + ny_fr * flen * frac + (droop * 34.0 * pscale) * frac * frac
                    rr = (3.2 + 6.2 * math.sin(math.pi * min(1.0, frac * 1.15))) * pscale
                    foliage = add_blob(fxp, fyp, rr * 1.15, rr * 0.78, ang + 0.4, 0.88)
        leaf_col = np.array([34.0, 92.0, 54.0], dtype=np.float32)
        leaf_hi = np.array([118.0, 170.0, 108.0], dtype=np.float32)
        lc = leaf_col[None, None, :] * (1 - 0.38 * foliage[..., None]) + leaf_hi[None, None, :] * (0.38 * foliage[..., None])
        blend = np.clip(foliage * 0.86, 0.0, 0.84)[..., None]
        arr = arr * (1 - blend) + lc * blend
        # Subtle painted iron glazing-bar shadows (1 m panes inside each 2 m UV tile)
        for gpos in (0.0, 0.5, 1.0):
            gx = int(round(gpos * (W - 1)))
            arr[:, max(0, gx - 1):min(W, gx + 2), :] *= 0.84
            arr[max(0, gx - 1):min(W, gx + 2), :, :] *= 0.86
        arr[:, 3:6, :] = np.clip(arr[:, 3:6, :] * 1.08 + 8.0, 0, 255)
        arr[3:6, :, :] = np.clip(arr[3:6, :, :] * 1.07 + 8.0, 0, 255)
        arr += rng.normal(0.0, 1.8, size=arr.shape)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        cg_path = _save(im, "ks090_conservatory_glass_de_c6.jpg", q=90)
    mb._proc_files["ConservatoryGlassDE"] = cg_path

    # ---- BoxwoodSideDE (192x192): dense dark boxwood leaf speckle
    bs_path = os.path.join(cdir, "ks090_boxwood_side_de.jpg")
    if not os.path.exists(bs_path):
        W = 192
        rng = np.random.default_rng(9096)
        arr = np.full((W, W, 3), [22.0, 46.0, 19.0], dtype=np.float32)
        yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
        for _ in range(260):
            cx = rng.uniform(0, W)
            cy = rng.uniform(0, W)
            ang = rng.uniform(0, math.pi)
            rx_ = rng.uniform(3.0, 6.2)
            ry_ = rx_ * rng.uniform(0.45, 0.66)
            ca, sa = math.cos(ang), math.sin(ang)
            dx = (xx - cx + W * 0.5) % W - W * 0.5
            dy = (yy - cy + W * 0.5) % W - W * 0.5
            u_ = dx * ca + dy * sa
            v_ = -dx * sa + dy * ca
            m = (u_ / rx_) ** 2 + (v_ / ry_) ** 2 <= 1.0
            tone = rng.uniform(0.62, 1.38)
            col = np.array([34.0, 72.0, 27.0], dtype=np.float32) * tone
            col[1] += rng.uniform(-6.0, 14.0)
            arr[m] = col
        arr += rng.normal(0.0, 5.5, size=arr.shape)
        arr[:, :, 1] += rng.normal(0.0, 4.0, size=(W, W))
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        bs_path = _save(im, "ks090_boxwood_side_de.jpg", q=86)
    mb._proc_files["BoxwoodSideDE"] = bs_path

    # ---- BoxwoodTopDE (192x192): brighter sunlit clipped boxwood crown
    bt_path = os.path.join(cdir, "ks090_boxwood_top_de.jpg")
    if not os.path.exists(bt_path):
        W = 192
        rng = np.random.default_rng(9097)
        arr = np.full((W, W, 3), [42.0, 82.0, 31.0], dtype=np.float32)
        yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
        for _ in range(300):
            cx = rng.uniform(0, W)
            cy = rng.uniform(0, W)
            ang = rng.uniform(0, math.pi)
            rx_ = rng.uniform(2.6, 5.2)
            ry_ = rx_ * rng.uniform(0.45, 0.62)
            ca, sa = math.cos(ang), math.sin(ang)
            dx = (xx - cx + W * 0.5) % W - W * 0.5
            dy = (yy - cy + W * 0.5) % W - W * 0.5
            u_ = dx * ca + dy * sa
            v_ = -dx * sa + dy * ca
            m = (u_ / rx_) ** 2 + (v_ / ry_) ** 2 <= 1.0
            tone = rng.uniform(0.74, 1.42)
            arr[m] = np.array([60.0, 106.0, 41.0], dtype=np.float32) * tone
        arr += rng.normal(0.0, 5.0, size=arr.shape)
        arr[:, :, 1] += rng.normal(0.0, 4.0, size=(W, W))
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        bt_path = _save(im, "ks090_boxwood_top_de.jpg", q=86)
    mb._proc_files["BoxwoodTopDE"] = bt_path

    # ---- StreetNameSignDE (512x128): crisp legible blue/white German enamel street-name sign
    sn_path = os.path.join(cdir, "ks090_street_name_sign_de.jpg")
    if not os.path.exists(sn_path):
        from PIL import ImageDraw, ImageFont
        Wt, Ht = 512, 128
        im = Image.new("RGB", (Wt, Ht), (16, 54, 116))
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle([3, 3, Wt - 4, Ht - 4], radius=10, outline=(246, 248, 250), width=4)
        txt = "Hermann-Schafft-Weg"
        try:
            fnt = ImageFont.load_default(size=50)
        except Exception:
            fnt = ImageFont.load_default()
        bb = dr.textbbox((0, 0), txt, font=fnt)
        tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((Wt - tw_) // 2 - bb[0], (Ht - th_) // 2 - bb[1]), txt, font=fnt, fill=(248, 250, 252))
        sn_path = _save(im, "ks090_street_name_sign_de.jpg", q=92)
    mb._proc_files["StreetNameSignDE"] = sn_path


def register_extra_mats(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25)
    mb.register_solid_mat("SandstonePaleDE", (0.80, 0.74, 0.61), 0.80, 0.0, 0.25)
    mb.register_solid_mat("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22)
    # Cycle 4 bespoke solid materials (0 image bytes): dark basalt plaza paving, glossy fountain water,
    # bright crisp white glasshouse roof mullions/crests.
    mb.register_solid_mat("BasaltPaveDE", (0.185, 0.195, 0.215), 0.76, 0.0, 0.30)
    mb.register_solid_mat("FountainWaterDE", (0.10, 0.24, 0.34), 0.08, 0.04, 0.72)
    mb.register_solid_mat("GlasshouseWhiteDE", (0.96, 0.97, 0.96), 0.30, 0.0, 0.50)
    mb.register_solid_mat("FountainShimmerDE", (0.72, 0.86, 0.90), 0.10, 0.04, 0.75)
    mb.register_solid_mat("ForecourtGravelDE", (0.54, 0.51, 0.44), 0.90, 0.0, 0.18)
    mb.register_solid_mat("BrickWarmDE", (0.60, 0.44, 0.34), 0.86, 0.0, 0.22)
    # Subtle terracotta/slate roof tint variants for Daspel residential blocks (diff-only 256px, ~20 KB each)
    mb._tex_specs["roof_clay_auburn_de"] = {
        "diff": "clay_roof_tiles_02_diff.jpg", "tint": (0.70, 0.52, 0.44),
        "roughness": 0.80, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["roof_clay_light_de"] = {
        "diff": "clay_roof_tiles_02_diff.jpg", "tint": (1.02, 0.92, 0.82),
        "roughness": 0.80, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["roof_slate_cool_de"] = {
        "diff": "roof_slates_02_diff.jpg", "tint": (0.72, 0.78, 0.90),
        "roughness": 0.70, "metallic": 0.04, "max_dim": 256,
    }
    # Cycle 5: warm sunlit Wilhelmshoehe sandstone palace plaster + lightweight diff-only roof/wall
    # variants reclaiming ~50-115 KB per material for rich Cycle 5 geometry headroom.
    mb._tex_specs["MarstallSandstoneDE"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.30, 1.14, 0.84),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.50, "max_dim": 384,
    }
    mb._tex_specs["roof_clay_tile_de"] = {
        "diff": "clay_roof_tiles_02_diff.jpg", "tint": (0.86, 0.70, 0.62),
        "roughness": 0.80, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["roof_slate_blue_de"] = {
        "diff": "roof_slates_02_diff.jpg", "tint": (0.82, 0.84, 0.88),
        "roughness": 0.70, "metallic": 0.04, "max_dim": 256,
    }
    mb._tex_specs["stone_wall_lite_de"] = {
        "diff": "sandstone_blocks_05_diff.jpg", "tint": (0.84, 0.82, 0.78),
        "roughness": 0.88, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["brick_chimney_de"] = {
        "diff": "red_brick_03_diff.jpg", "tint": (0.95, 0.88, 0.82),
        "roughness": 0.84, "metallic": 0.0, "max_dim": 192,
    }
    # Cycle 6: lightweight concrete_conc (diff-only 256 px) & granite_de (384 px PBR) save ~50 KB
    # per block so even the expanded Marstall risalit/architrave & Daspel W1 hedges stay <= 2.14 MiB.
    mb._tex_specs["concrete_conc"] = {
        "diff": "concrete_wall_006_diff.jpg", "tint": (0.92, 0.92, 0.93),
        "roughness": 0.86, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["granite_de"] = {
        "diff": "granite_tile_02_diff.jpg", "nor": "granite_tile_02_nor.jpg",
        "rough": "granite_tile_02_rough.jpg", "roughness": 0.78, "metallic": 0.02,
        "nor_strength": 0.70, "max_dim": 384,
    }
    # Cycle 6: lite diff-only 256 px plaster + roof_metal variants for the Marstall block's service
    # buildings & entry canopies (frees ~60 KB so expanded risalit detailing stays <= 2.13 MiB).
    mb._tex_specs["plaster_cream_m_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "tint": (1.22, 1.15, 0.99),
        "roughness": 0.86, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["plaster_warm_m_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "tint": (1.12, 0.98, 0.86),
        "roughness": 0.86, "metallic": 0.0, "max_dim": 256,
    }
    mb._tex_specs["roof_metal_de"] = {
        "diff": "corrugated_iron_diff.jpg", "tint": (0.66, 0.68, 0.72),
        "roughness": 0.62, "metallic": 0.35, "max_dim": 256,
    }
    # Cycle 5 bespoke procedural textures (baseline SOF0 JPEG) + builder-local material wrapper
    try:
        _ensure_ks090_proc_tex(mb)
    except Exception as e:
        print(f"[warn] KS-090 proc tex: {e}", flush=True)
    _cust = {"ConservatoryGlassDE": (0.16, 0.12, 0.68), "BoxwoodSideDE": (0.88, 0.0, 0.16),
             "BoxwoodTopDE": (0.84, 0.0, 0.18), "StreetNameSignDE": (0.38, 0.08, 0.32)}
    if not getattr(mb, "_ks090_get_patched", False):
        _orig_get = mb.get

        def _ks090_get(name, _orig=_orig_get, _mb=mb, _cust=_cust):
            if name == "MarstallSandstoneDE":
                mat = _orig(name)
                # Cycle 6: subtle warm sky/ground bounce fill on the shaded afternoon north-facing
                # Marstall courtyard wings & risalit (linear emissive < 0.25 threshold so daylight
                # shader adds gentle bounce without triggering night-glow emissive classification).
                for nd in mat.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        if "Emission Color" in nd.inputs:
                            nd.inputs["Emission Color"].default_value = (0.068, 0.056, 0.040, 1.0)
                        if "Emission Strength" in nd.inputs:
                            nd.inputs["Emission Strength"].default_value = 1.0
                        break
                return mat
            if name in _cust:
                if name in bpy.data.materials:
                    return bpy.data.materials[name]
                mat = _mb._build_proc_mat(name)
                mat.use_backface_culling = True
                rg, mt, sp = _cust[name]
                for nd in mat.node_tree.nodes:
                    if nd.type == "BSDF_PRINCIPLED":
                        nd.inputs["Roughness"].default_value = float(rg)
                        nd.inputs["Metallic"].default_value = float(mt)
                        if "Specular IOR Level" in nd.inputs:
                            nd.inputs["Specular IOR Level"].default_value = float(sp)
                        if "Emission Strength" in nd.inputs:
                            nd.inputs["Emission Strength"].default_value = 0.0
                        break
                return mat
            return _orig(name)

        mb.get = _ks090_get
        mb._ks090_get_patched = True
    # Ensure furniture materials (FurnDE_Timber etc.) are bound for every sub-block (even if no furniture_de helper called)
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception:
        pass


def _pick_wall_roof(bld, idx, block_kind):
    nm = (bld.get("name") or "").strip().lower()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    mat = (bld.get("building_material") or "").lower()
    wall_col = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()

    if "marstall" in nm or "oekonomie" in nm or "kavalierhaus" in nm:
        return "MarstallSandstoneDE", "hip", ("roof_slate_blue_de" if block_kind == "marstall_palace" else "roof_slate_de")
    if "wachhaus" in nm or "alte post" in nm or "remise" in nm or "reithalle" in nm:
        if block_kind == "marstall_palace":
            return "plaster_cream_m_de", "hip", "roof_slate_blue_de"
        return "plaster_cream_de", "hip", "roof_slate_de"
    if "obstgarten" in nm or "gaertnerhaus" in nm:
        if block_kind == "hotel":
            return "plaster_warm_de", "hip", "roof_slate_de"
        if block_kind == "marstall_palace":
            return "plaster_warm_m_de", "hip", "roof_slate_blue_de"
        return "plaster_warm_de", "hip", "roof_clay_tile_de"
    if "hexen" in nm:
        return "plaster_warm_de", "gable", "roof_clay_tile_de"
    if btype == "hotel" or area > 2500.0:
        return "plaster_warm_de", "hip", "roof_slate_de"
    # Stone castle towers in forest (Lion Castle / ruins around Aquaedukt)
    if block_kind == "forest" and not nm and h >= 12.0 and area < 90.0:
        return "stone_wall_de", "hip", "roof_slate_blue_de"
    # Cycle 4: keep Schlosshotel service ensemble on a tight slate/plaster palette (frees ~0.25 MiB of
    # duplicate PBR textures for full casement windows & cornices on all bespoke hotel wings).
    if block_kind == "hotel":
        wall = ("plaster_cream_de", "plaster_warm_de", "plaster_grey_de")[idx % 3]
        roof = "hip" if ("flat" not in rshp) else "hip"
        return wall, roof, "roof_slate_de"

    if block_kind == "marstall_palace":
        # Palace ensemble service buildings: warm sandstone / ochre / cream lite-plaster walls on slate roofs only
        palette = ["SandstoneBuffDE", "PlasterOchreDE", "plaster_cream_m_de", "SandstonePaleDE", "plaster_warm_m_de"]
        wall = palette[idx % len(palette)]
        return wall, "hip", "roof_slate_blue_de"

    if "brick" in mat or "red" in wall_col:
        wall = "plaster_cream_de" if idx % 2 != 0 else "plaster_warm_de"
    elif "stone" in mat:
        wall = "plaster_grey_de" if block_kind != "forest" else "stone_wall_lite_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
                   "PlasterOchreDE", "PlasterSageDE", "plaster_grey_de"]
        wall = palette[idx % len(palette)]

    # Cycle 4/5: subtle terracotta/slate roof variation across the Daspel hillside homes using
    # lightweight diff-only 256 px roof variants (zero high-cost 3-map roof PBRs in Daspel blocks).
    if block_kind in ("daspel_west", "daspel_east") and "flat" not in rshp:
        if "hip" in rshp or "mansard" in rshp:
            roof = "hip"
            roof_mat = "roof_slate_blue_de" if idx % 2 == 0 else "roof_slate_cool_de"
        else:
            roof = "gable"
            roof_variants = ("roof_clay_tile_de", "roof_clay_auburn_de", "roof_clay_tile_de", "roof_slate_blue_de",
                             "roof_clay_light_de", "roof_clay_tile_de", "roof_slate_cool_de")
            roof_mat = roof_variants[idx % len(roof_variants)]
        return wall, roof, roof_mat

    if "flat" in rshp or (h >= 18.0 and block_kind not in ("marstall_palace", "hotel", "gewaechshaus")):
        roof, roof_mat = "flat", "concrete_conc"
    elif "hip" in rshp or "mansard" in rshp:
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 2 == 0) else "roof_clay_tile_de"
    else:
        roof = "gable"
        roof_mat = "roof_clay_tile_de" if idx % 3 != 0 else "roof_slate_blue_de"
    return wall, roof, roof_mat


def build_lod2_building(scene, bld, idx, block_kind):
    """Build lightweight 4-sided detailed LoD2/OSM building matching real height & footprint."""
    poly = [(float(p[0]), float(p[1])) for p in bld.get("polygon_world") or []]
    if len(poly) < 3:
        return None
    min_area = 10.0
    fp = safe_footprint(scene, poly, min_area=min_area, pad=0.36)
    if fp is None:
        fp = safe_footprint(scene, poly, min_area=min_area, pad=0.16)
    if fp is None:
        try:
            corners_raw, _ = kbk.oriented_rect_from_poly(poly)
            fp = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, BBOX, margin_m=0.4)
        except Exception:
            fp = None
    if fp is None:
        return None
    clear = False
    clear_pad = 0.34
    for _try in range(8):
        clear = True
        for i in range(len(fp)):
            a = fp[i]
            b = fp[(i + 1) % len(fp)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 0.7)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if _covers_asphalt(scene, x, z, pad=clear_pad):
                    clear = False
                    break
            if not clear:
                break
        if clear:
            break
        nxt = shrink_toward_centroid(fp, 0.93)
        if abs(poly_signed_area(nxt)) < min_area:
            break
        fp = nxt
    if not clear:
        fp2 = safe_footprint(scene, poly, min_area=8.0, pad=0.10)
        if fp2 is not None:
            clearance = True
            for i in range(len(fp2)):
                a = fp2[i]
                b = fp2[(i + 1) % len(fp2)]
                for k in range(5):
                    t = k / 4.0
                    if _covers_asphalt(scene, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, pad=0.08):
                        clearance = False
                        break
                if not clearance:
                    break
            if clearance:
                fp = fp2
                clear = True
    if not clear:
        return None
    if len(fp) > 12:
        fp = fp[:12]
    area = abs(poly_signed_area(fp))
    if area < 8.0:
        return None
    cx, cz = poly_centroid(fp)
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    nm = (bld.get("name") or "").strip().lower()
    btype = (bld.get("building_type") or "").lower()
    is_palace = (nm in ("marstall", "oekonomiegebaeude", "kavalierhaus", "wachhaus", "alte post",
                        "remise", "reithalle", "haus im obstgarten", "gaertnerhaus")
                 or btype == "hotel")
    is_stone = ("hexen" in nm) or (block_kind == "forest" and not nm and h_total >= 12.0 and area < 90.0)

    wall_mat, roof, roof_mat = _pick_wall_roof(bld, idx, block_kind)

    roof_allowance = 2.6 if roof in ("gable", "hip") else (2.0 if roof == "mansard" else 0.55)
    if is_stone and roof == "flat":
        roof_allowance = 0.55
    if roof == "flat":
        floor_h = 3.2 if h_total > 15 else 3.0
        floors = max(1, min(10, int(round(max(1.0, (h_total - 0.65 - 0.55)) / floor_h))))
        floor_h = max(2.55, (max(2.6, h_total - 0.65 - 0.55)) / floors)
    else:
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round(max(1.0, (h_total - 0.65 - roof_allowance)) / floor_h))))
        floor_h = max(2.55, (max(2.6, h_total - 0.65 - roof_allowance)) / floors)

    bld_handle = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_kind}_b{idx:03d}",
    )
    n_edges = len(fp)
    frame_mat = "WhiteFrameDE" if (is_palace or idx % 3 != 0) else "DarkMetalFrameDE"

    if is_stone:
        style = "casement_de"
    elif h_total >= 18.0 and area > 900:
        style = "ribbon"
    elif idx % 6 == 0:
        style = "raffstore_burgundy"
    else:
        style = "casement_de"

    edge_lens = [(i, bld_handle.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    for ei in range(n_edges):
        fr = bld_handle.faces[str(ei)]
        L = fr["L"]
        if L < 3.2:
            continue
        u_off = min(1.0, L * 0.12) if L >= 4.5 else 0.35
        usable = max(0.8, L - 2.0 * u_off)
        is_main = (ei == main_edge)
        is_daspel = block_kind.startswith("daspel")
        if is_daspel:
            bay_w = 4.7 if is_main else 6.2
        elif h_total >= 20.0 or area > 600.0:
            bay_w = 5.4 if is_main else 6.2
        else:
            bay_w = 4.5 if is_main else 5.2
        nb = max(1, min(9, int(round(usable / bay_w))))
        ww = min(1.5 if is_main else 1.35, (usable / nb) * 0.52)
        wh = min(1.6 if style != "ribbon" else 1.25, floor_h - 1.05)
        wy_base = 0.86
        if is_daspel:
            if ei == main_edge:
                wstyle = "casement"
                ww = min(1.45, (usable / nb) * 0.54)
            elif ei == second_edge:
                wstyle = "raffstore" if style == "raffstore_burgundy" else "casement"
                ww = min(1.32, (usable / nb) * 0.52)
            else:
                wstyle = "lite"
                ww = min(1.22, (usable / nb) * 0.50)
            if ei not in (main_edge, second_edge) and L < 6.2:
                continue
        else:
            wstyle = "raffstore" if (style == "raffstore_burgundy" and is_main) else ("casement" if (is_main or floors <= 4) else "simple")
            if block_kind == "hotel":
                wstyle = "casement" if is_main else ("lite" if floors > 2 else "casement")
                ww = min(1.34 if is_main else 1.22, (usable / nb) * 0.5)
        for fl in range(floors):
            fl_y0 = bld_handle.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld_handle.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_handle.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                if is_stone:
                    emit_fast_window(scene, fr, uc, wy0, ww * 0.85, min(1.5, wh),
                                     frame_mat, wall_mat, style="simple", y_ground_base=bld_handle.y_base + 0.15, with_spine=False)
                else:
                    emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                     style=wstyle, y_ground_base=bld_handle.y_base + 0.15, with_spine=False)

    if floors >= 2 and edge_lens[1][1] >= 7.0 and not is_stone:
        fr2 = bld_handle.faces[str(second_edge)]
        u_mid = fr2["L"] * 0.5
        px_d = fr2["p0"][0] + fr2["ux"] * u_mid + fr2["nx"] * 1.6
        pz_d = fr2["p0"][1] + fr2["uz"] * u_mid + fr2["nz"] * 1.6
        if not _covers_asphalt(scene, px_d, pz_d, pad=0.5):
            try:
                bld_handle.add_entry_door(
                    str(second_edge), center_u=u_mid,
                    width=1.15, height=2.25, frame_mat="DarkMetalFrameDE",
                    door_mat="plinth_dark_de", with_canopy=is_palace,
                )
            except Exception:
                pass

    if (block_kind.startswith("daspel") and 2 <= floors <= 4 and area >= 68 and idx % 4 == 2):
        fr_m = bld_handle.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        uc = L_m * 0.5
        px_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.4
        pz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.4
        if not _covers_asphalt(scene, px_b, pz_b, pad=0.4):
            for fl in range(1, floors):
                wy_b = bld_handle.plinth_top_y + fl * floor_h
                wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.58
                wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.58
                add_obox(scene, wx_b, wz_b, math.degrees(yaw_f), 2.0, 0.95, wy_b - 0.14, wy_b - 0.02, "concrete_conc")
                wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.0
                wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.0
                # balustrade front & sides (compact single top rail + mid rail)
                add_obox(scene, wx_r, wz_r, math.degrees(yaw_f), 2.0, 0.06, wy_b + 0.78, wy_b + 0.84, "DarkMetalFrameDE")
                tx = fr_m["p0"][0] + fr_m["ux"] * (uc + 0.98) + fr_m["nx"] * 0.78
                tz = fr_m["p0"][1] + fr_m["uz"] * (uc + 0.98) + fr_m["nz"] * 0.78
                add_obox(scene, tx, tz, math.degrees(yaw_f) + 90.0, 0.85, 0.06, wy_b + 0.78, wy_b + 0.84, "DarkMetalFrameDE")

    if area >= 110.0:
        add_roof_clutter(scene, bld_handle, seed=idx * 97 + 5,
                         add_hvac=(roof == "flat" and h_total > 7.0),
                         add_chimney=(roof != "flat" and not is_stone),
                         brick_mat="brick_chimney_de")
    return bld_handle


def export_scene(scene, out_glb, max_mib=2.20):
    """Flush facades, export GLB & compact within budget (avoid crushing geometry)."""
    for bld in scene.building_records:
        bld.flush_faces()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if tris_est > 28000:
        mod = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
        mod.ratio = max(0.78, 24500.0 / max(1.0, tris_est))
        mod.use_collapse_triangulate = False
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(f"  [build] safety decimate {tris_est} -> {len(obj.data.polygons)} polys", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((82, 448), (76, 448), (72, 384), (66, 384), (60, 320), (54, 320),
                       (48, 256), (42, 256), (36, 224), (30, 192)):
        try:
            _, f_sz = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f_sz/1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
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
# Placement & street furniture helpers
# ---------------------------------------------------------------------------

def add_retaining_segment(sc, cx, cz, yaw_deg, length, width, ybot, ymid, ytop, wall_mat="stone_wall_lite_de", cap_mat="granite_de"):
    """Single connected retaining wall + granite coping sharing ring vertices (never splits into floating cap)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hl, hw = length * 0.5, width * 0.5
    pts = [
        (cx + ux * (-hl) + vx * (-hw), cz + uz * (-hl) + vz * (-hw)),
        (cx + ux * (hl) + vx * (-hw), cz + uz * (hl) + vz * (-hw)),
        (cx + ux * (hl) + vx * (hw), cz + uz * (hl) + vz * (hw)),
        (cx + ux * (-hl) + vx * (hw), cz + uz * (-hl) + vz * (hw)),
    ]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx, nz = mx - cx, mz - cz
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        emit_quad_n(sc, [(a[0], ybot, a[1]), (b[0], ybot, b[1]), (b[0], ymid, b[1]), (a[0], ymid, a[1])], wall_mat, (nx, 0.0, nz))
        emit_quad_n(sc, [(a[0], ymid, a[1]), (b[0], ymid, b[1]), (b[0], ytop, b[1]), (a[0], ytop, a[1])], cap_mat, (nx, 0.0, nz))


def _safe_pt(scene, wx, wz, pad=2.2):
    if not (BBOX[0] + 4.0 <= wx <= BBOX[1] - 4.0 and BBOX[2] + 4.0 <= wz <= BBOX[3] - 4.0):
        return False
    if is_asphalt(scene.fsb, wx, wz):
        return False
    for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
        if is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def add_grounded_stvo_sign(sc, pos_xz, yaw_deg, code="Z274-30", height=2.2):
    """Self-contained grounded StVO sign (single connected component welded at plate center)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45))
    anchor_y = gmin - 0.24
    c = sc.to_local(wx, anchor_y, wz)
    lx, ly = c[0], c[1]
    z_bot = anchor_y - sc.anchor_y
    z_top = (gmin + height + 0.08) - sc.anchor_y
    plate_y = gmin + height - 0.40
    pz = plate_y - sc.anchor_y

    def add_quad(pts, mat, uvs):
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    hw_p = 0.032
    p_lo = [(lx - hw_p, ly - hw_p), (lx + hw_p, ly - hw_p), (lx + hw_p, ly + hw_p), (lx - hw_p, ly + hw_p)]
    for i in range(4):
        j = (i + 1) % 4
        for (z0, z1) in ((z_bot, pz), (pz, z_top)):
            add_quad([
                (p_lo[i][0], p_lo[i][1], z0),
                (p_lo[j][0], p_lo[j][1], z0),
                (p_lo[j][0], p_lo[j][1], z1),
                (p_lo[i][0], p_lo[i][1], z1),
            ], "GalvSteelDE", [(0.0, 0.0), (0.2, 0.0), (0.2, 0.5), (0.0, 0.5)])
    add_quad([(p_lo[i][0], p_lo[i][1], z_top) for i in (0, 1, 2, 3)], "GalvSteelDE",
             [(0.0, 0.0), (0.1, 0.0), (0.1, 0.1), (0.0, 0.1)])

    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z274-30"])

    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw, hh = pw * 0.5, ph * 0.5

    p_f = [
        (lx + fx * 0.021 - rx * hw, ly + fy * 0.021 - ry * hw, pz - hh),
        (lx + fx * 0.021 + rx * hw, ly + fy * 0.021 + ry * hw, pz - hh),
        (lx + fx * 0.021 + rx * hw, ly + fy * 0.021 + ry * hw, pz + hh),
        (lx + fx * 0.021 - rx * hw, ly + fy * 0.021 - ry * hw, pz + hh),
    ]
    ctr_f = (lx, ly, pz)
    uv_corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    uv_ctr = (0.5 * (u0 + u1), 0.5 * (v0 + v1))
    for k in range(4):
        a = p_f[k]
        b = p_f[(k + 1) % 4]
        ua, va = uv_corners[k]
        ub, vb = uv_corners[(k + 1) % 4]
        idxs = [sc.mesh.add_vert(*pt) for pt in (ctr_f, b, a)]
        sc.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=[uv_ctr, (ub, vb), (ua, va)], smooth=False)
    ctr_b = (lx, ly, pz)
    p_b = [
        (lx + fx * 0.008 - rx * hw, ly + fy * 0.008 - ry * hw, pz - hh),
        (lx + fx * 0.008 + rx * hw, ly + fy * 0.008 + ry * hw, pz - hh),
        (lx + fx * 0.008 + rx * hw, ly + fy * 0.008 + ry * hw, pz + hh),
        (lx + fx * 0.008 - rx * hw, ly + fy * 0.008 - ry * hw, pz + hh),
    ]
    for k in range(4):
        a = p_b[k]
        b = p_b[(k + 1) % 4]
        add_quad([ctr_b, a, b, ctr_b], "SignBackDE", [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0), (0.5, 0.5)])


def _quad_pts_uv(sc, pts_w, mat, expect_n_w, uvs=None):
    """Emit a world-space quad with custom UVs, guaranteed facing expect_n_w."""
    locs = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    n1 = _vcross(_vsub(locs[1], locs[0]), _vsub(locs[2], locs[0]))
    n2 = _vcross(_vsub(locs[2], locs[0]), _vsub(locs[3], locs[0]))
    nl = (n1[0] + n2[0], n1[1] + n2[1], n1[2] + n2[2])
    ex = (expect_n_w[0], -expect_n_w[2], expect_n_w[1])
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if nl[0] * ex[0] + nl[1] * ex[1] + nl[2] * ex[2] < 0.0:
        locs = [locs[0], locs[3], locs[2], locs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=list(uvs), smooth=False)


def _tri_pts_uv(sc, pts_w, mat, expect_n_w, uvs=None):
    """Emit a world-space triangle with custom UVs, guaranteed facing expect_n_w."""
    locs = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    n1 = _vcross(_vsub(locs[1], locs[0]), _vsub(locs[2], locs[0]))
    ex = (expect_n_w[0], -expect_n_w[2], expect_n_w[1])
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    if n1[0] * ex[0] + n1[1] * ex[1] + n1[2] * ex[2] < 0.0:
        locs = [locs[0], locs[2], locs[1]]
        uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat, uvs=list(uvs), smooth=False)


def emit_proud_quad(sc, fr, u0, u1, y0, y1, d, mat):
    """Emit a proud facade detail quad (lintel/hood/rib) at offset d along face normal."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def P(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    _quad_pts_uv(sc, [P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1)], mat, (nx, 0.0, nz))


def add_foliage_card_world(sc, cx, cy, cz, yaw_rad, tilt_rad, half_u, half_v,
                           mat_name="BotanicalLeafMaskDE"):
    """Double-sided alpha-MASK botanical leaf card in world coords (2 tris)."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
    ux, uy, uz = ca, 0.0, sa
    vx, vy, vz = -sa * st, ct, ca * st
    p0 = sc.to_local(cx - ux * half_u - vx * half_v, cy - vy * half_v, cz - uz * half_u - vz * half_v)
    p1 = sc.to_local(cx + ux * half_u - vx * half_v, cy - vy * half_v, cz + uz * half_u - vz * half_v)
    p2 = sc.to_local(cx + ux * half_u + vx * half_v, cy + vy * half_v, cz + uz * half_u + vz * half_v)
    p3 = sc.to_local(cx - ux * half_u + vx * half_v, cy + vy * half_v, cz - uz * half_u + vz * half_v)
    idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
    sc.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_park_bench_lite(sc, wx, wz, yaw_deg=0.0, length=1.8, base_y=None):
    """Lightweight grounded German timber-slat / concrete-cheek park bench (~90 tris vs 632)."""
    wx, wz = float(wx), float(wz)
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hl, hw = length * 0.5, 0.45
    pts = []
    for su in (-1.0, 0.0, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            pts.append((wx + ux * su * hl + vx * sv * hw, wz + uz * su * hl + vz * sv * hw))
    gmin = min(float(sc.fsb.hgt_at(px, pz)) for px, pz in pts)
    yb = (gmin - 0.28) if base_y is None else (float(base_y) - 0.28)
    y_seat = gmin + 0.45
    # Two concrete side cheeks
    for su in (-1.0, 1.0):
        px = wx + ux * su * (hl - 0.30)
        pz = wz + uz * su * (hl - 0.30)
        add_obox(sc, px, pz, yaw_deg + 90.0, 0.48, 0.16, yb, y_seat - 0.04, "concrete_conc")
        # dark steel back post
        bpx = px + vx * 0.21
        bpz = pz + vz * 0.21
        add_obox(sc, bpx, bpz, yaw_deg + 90.0, 0.075, 0.075, yb, y_seat + 0.50, "DarkMetalFrameDE")
    # Three timber seat slats
    for voff in (-0.16, 0.0, 0.16):
        add_obox(sc, wx + vx * voff, wz + vz * voff, yaw_deg, length - 0.06, 0.11,
                 y_seat - 0.05, y_seat, "FurnDE_Timber")
    # Two timber backrest slats
    for (yb0, yb1) in ((y_seat + 0.16, y_seat + 0.29), (y_seat + 0.36, y_seat + 0.49)):
        add_obox(sc, wx + vx * 0.255, wz + vz * 0.255, yaw_deg, length - 0.06, 0.045,
                 yb0, yb1, "FurnDE_Timber")


def add_terraced_planter(sc, wx, wz, yaw_deg=0.0, length=3.2, width=1.45, wall_h=0.55,
                         upper=True, seed=1):
    """Grounded 1-2 tier stone/granite terraced hillside planter with soil + alpha-MASK shrubs."""
    wx, wz = float(wx), float(wz)
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    rng = random.Random(int(seed))

    def corners_for(hl, hw):
        return [(wx + ux * su * hl + vx * sv * hw, wz + uz * su * hl + vz * sv * hw)
                for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    def build_tier(hl, hw, ybot, ytop, card_count, card_base_y, card_h_max):
        outer = corners_for(hl, hw)
        inner = corners_for(max(0.25, hl - 0.14), max(0.20, hw - 0.14))
        y_wall_top = ytop - 0.05
        for i in range(4):
            a, b = outer[i], outer[(i + 1) % 4]
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            nx, nz = mx - wx, mz - wz
            nl = math.hypot(nx, nz) or 1.0
            nx, nz = nx / nl, nz / nl
            emit_quad_n(sc, [(a[0], ybot, a[1]), (b[0], ybot, b[1]),
                             (b[0], y_wall_top, b[1]), (a[0], y_wall_top, a[1])],
                        "stone_wall_lite_de", (nx, 0.0, nz))
            emit_quad_n(sc, [(a[0], y_wall_top, a[1]), (b[0], y_wall_top, b[1]),
                             (b[0], ytop, b[1]), (a[0], ytop, a[1])],
                        "granite_de", (nx, 0.0, nz))
            # Granite cap top rim
            emit_quad_n(sc, [(a[0], ytop, a[1]), (b[0], ytop, b[1]),
                             (inner[(i + 1) % 4][0], ytop, inner[(i + 1) % 4][1]),
                             (inner[i][0], ytop, inner[i][1])],
                        "granite_de", (0.0, 1.0, 0.0))
            # Inner cheek wall of bowl (dark stone)
            emit_quad_n(sc, [(inner[i][0], ytop - 0.10, inner[i][1]), (inner[(i + 1) % 4][0], ytop - 0.10, inner[(i + 1) % 4][1]),
                             (inner[(i + 1) % 4][0], ytop, inner[(i + 1) % 4][1]), (inner[i][0], ytop, inner[i][1])],
                        "plinth_dark_de", (-nx * 0.5, 0.5, -nz * 0.5))
        # Dark soil bed
        emit_quad_n(sc, [(p[0], ytop - 0.10, p[1]) for p in inner], "FurnDE_SoilTex", (0.0, 1.0, 0.0))
        # Alpha-MASK organic shrub cards (double-sided, 2 tris each)
        for k in range(card_count):
            fu = rng.uniform(-0.72, 0.72) * hl
            fv = rng.uniform(-0.55, 0.55) * hw
            cx = wx + ux * fu + vx * fv
            cz = wz + uz * fu + vz * fv
            hu = rng.uniform(0.45, 0.72) * min(1.25, max(0.6, hl * 0.65))
            hv = rng.uniform(0.34, 0.52) * min(1.15, card_h_max)
            cy = card_base_y + hv * 0.72
            mat_c = "BotanicalLeafMaskDE" if k % 3 != 0 else "BotanicalLeafDarkDE"
            add_foliage_card_world(sc, cx, cy, cz, rng.uniform(0.0, math.tau),
                                   rng.uniform(-0.42, 0.42), hu, hv, mat_c)

    hl, hw = length * 0.5, width * 0.5
    outer_c = corners_for(hl, hw)
    gmin = min([float(sc.fsb.hgt_at(px, pz)) for px, pz in outer_c] + [float(sc.fsb.hgt_at(wx, wz))])
    yb = gmin - 0.50
    yt = gmin + wall_h
    build_tier(hl, hw, yb, yt, 6, yt - 0.10, 0.75)
    if upper:
        y2 = yt + 0.40
        build_tier(hl * 0.62, hw * 0.68, yt - 0.03, y2, 4, y2 - 0.10, 0.60)


def add_weather_vane(sc, wx, wz, y_ridge, vane_yaw_deg=0.0, scale=1.0,
                     mat="GalvSteelDE", dark_mat="DarkMetalFrameDE"):
    """Crisp forged ridge weather vane: forged rod/orb, compass arms, arrow, upright rooster silhouette."""
    wx, wz = float(wx), float(wz)
    s = float(scale)
    rad = math.radians(float(vane_yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    # Rod buried into ridge + spherical orb collar + upper spindle
    add_cylin(sc, wx, wz, y_ridge - 0.55, y_ridge + 0.18 * s, 0.055 * s, dark_mat, segs=6, cap_top=True)
    add_cylin(sc, wx, wz, y_ridge + 0.14 * s, y_ridge + 0.34 * s, 0.12 * s, mat, segs=8, cap_top=True)
    add_cylin(sc, wx, wz, y_ridge + 0.34 * s, y_ridge + 1.58 * s, 0.028 * s, dark_mat, segs=6, cap_top=True)
    # Compass cross arms
    y_arm = y_ridge + 0.92 * s
    add_obox(sc, wx, wz, 0.0, 0.98 * s, 0.048 * s, y_arm - 0.024 * s, y_arm + 0.024 * s, dark_mat)
    add_obox(sc, wx, wz, 90.0, 0.98 * s, 0.048 * s, y_arm - 0.024 * s, y_arm + 0.024 * s, dark_mat)
    # Arrow shaft
    y_arr = y_ridge + 1.20 * s
    add_obox(sc, wx, wz, vane_yaw_deg, 1.26 * s, 0.048 * s, y_arr - 0.03 * s, y_arr + 0.03 * s, mat)
    # Arrowhead barbs
    tip_u = 0.63 * s
    for ang_off in (-38.0, 38.0):
        cu = tip_u - 0.17 * s
        cv = 0.17 * s * (1.0 if ang_off > 0 else -1.0)
        bx = wx + ux * cu + vx * cv
        bz = wz + uz * cu + vz * cv
        add_obox(sc, bx, bz, vane_yaw_deg + ang_off, 0.38 * s, 0.042 * s,
                 y_arr - 0.028 * s, y_arr + 0.028 * s, mat)
    # Upright tail fin
    tail_u = -0.54 * s
    add_obox(sc, wx + ux * tail_u, wz + uz * tail_u, vane_yaw_deg, 0.34 * s, 0.042 * s,
             y_arr - 0.16 * s, y_arr + 0.20 * s, mat)
    # Stylised upright rooster silhouette (body, neck, head+beak, fanned tail)
    add_obox(sc, wx + ux * (-0.05 * s), wz + uz * (-0.05 * s), vane_yaw_deg, 0.40 * s, 0.040 * s,
             y_arr + 0.03 * s, y_arr + 0.24 * s, dark_mat)
    add_obox(sc, wx + ux * (0.15 * s), wz + uz * (0.15 * s), vane_yaw_deg, 0.14 * s, 0.040 * s,
             y_arr + 0.24 * s, y_arr + 0.46 * s, dark_mat)
    add_obox(sc, wx + ux * (0.19 * s), wz + uz * (0.19 * s), vane_yaw_deg, 0.22 * s, 0.038 * s,
             y_arr + 0.44 * s, y_arr + 0.54 * s, dark_mat)
    add_obox(sc, wx + ux * (-0.17 * s), wz + uz * (-0.17 * s), vane_yaw_deg, 0.18 * s, 0.042 * s,
             y_arr + 0.22 * s, y_arr + 0.52 * s, dark_mat)


def get_hip_ridge(bh, frac=0.5):
    """Exact ridge point of a 4-edge hip-roof BuildingHandle matching mapkit _build_pitched_roof."""
    pts_w = []
    for i in range(4):
        fr = bh.faces[str(i)]
        fr_prev = bh.faces[str((i - 1) % 4)]
        px, pz = fr["p0"]
        pts_w.append((px + fr["nx"] * 0.32 + fr_prev["nx"] * 0.32,
                      pz + fr["nz"] * 0.32 + fr_prev["nz"] * 0.32))
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    cx = 0.25 * sum(p[0] for p in pts_w)
    cz = 0.25 * sum(p[1] for p in pts_w)
    half_r = max(0.0, max(L0, L1) * 0.5 - min(L0, L1) * 0.5 + 0.4)
    fr = bh.faces["0"] if L0 >= L1 else bh.faces["1"]
    r0 = (cx - fr["ux"] * half_r, cz - fr["uz"] * half_r)
    r1 = (cx + fr["ux"] * half_r, cz + fr["uz"] * half_r)
    wx = r0[0] + (r1[0] - r0[0]) * frac
    wz = r0[1] + (r1[1] - r0[1]) * frac
    return wx, wz, bh.eave_y + bh.roof_h, r0, r1


def add_sloped_transition_wall(sc, p0, p1, h0=0.16, h1=0.92, width=0.40,
                               mat="stone_wall_lite_de", cap_mat="granite_de"):
    """Connected grounded sloped stone wing wall with granite coping blending flat curb to retaining wall."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.4:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hw = width * 0.5
    a0 = (x0 - nx * hw, z0 - nz * hw)
    a1 = (x0 + nx * hw, z0 + nz * hw)
    b0 = (x1 - nx * hw, z1 - nz * hw)
    b1 = (x1 + nx * hw, z1 + nz * hw)
    mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    gvals = [float(sc.fsb.hgt_at(px, pz)) for (px, pz) in (a0, a1, b0, b1, (mx, mz))]
    gmin_all = min(gvals)
    ga0, ga1, gb0, gb1, _ = gvals
    # Smooth top follows local ground + ramped wall height
    ta0 = ga0 + h0
    ta1 = ga1 + h0
    tb0 = gb0 + h1
    tb1 = gb1 + h1
    bot = gmin_all - 0.55
    strip = 0.07
    # Outer sides (stone body up to top-strip, then granite coping strip)
    for (pa, pb, sgn) in ((a0, b0, -1.0), (a1, b1, 1.0)):
        ya = ta0 if pa is a0 else ta1
        yb = tb0 if pa is a0 else tb1
        nxw, nzw = nx * sgn, nz * sgn
        emit_quad_n(sc, [(pa[0], bot, pa[1]), (pb[0], bot, pb[1]),
                         (pb[0], yb - strip, pb[1]), (pa[0], ya - strip, pa[1])],
                    mat, (nxw, 0.0, nzw))
        emit_quad_n(sc, [(pa[0], ya - strip, pa[1]), (pb[0], yb - strip, pb[1]),
                         (pb[0], yb, pb[1]), (pa[0], ya, pa[1])],
                    cap_mat, (nxw, 0.0, nzw))
    # End caps
    emit_quad_n(sc, [(a0[0], bot, a0[1]), (a1[0], bot, a1[1]),
                     (a1[0], ta1, a1[1]), (a0[0], ta0, a0[1])], mat, (-ux, 0.0, -uz))
    emit_quad_n(sc, [(b0[0], bot, b0[1]), (b1[0], bot, b1[1]),
                     (b1[0], tb1, b1[1]), (b0[0], tb0, b0[1])], mat, (ux, 0.0, uz))
    # Top granite cap
    emit_quad_n(sc, [(a0[0], ta0, a0[1]), (a1[0], ta1, a1[1]),
                     (b1[0], tb1, b1[1]), (b0[0], tb0, b0[1])], cap_mat, (0.0, 1.0, 0.0))


def add_garden_gate(sc, wx, wz, yaw_deg=0.0, width=1.42, height=1.22,
                    post_mat="plaster_cream_de", gate_mat="FurnDE_Timber", cap_mat="SandstoneBuffDE"):
    """Grounded Daspel residential garden gate: two plastered piers with sandstone caps and a
    framed vertical-picket timber leaf (buried piers & grounded pickets -> zero levitation)."""
    wx, wz = float(wx), float(wz)
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hl = width * 0.5 + 0.43
    hw = 0.40
    gvals = [float(sc.fsb.hgt_at(wx + ux * a + vx * c, wz + uz * a + vz * c))
             for a in (-hl, -0.5, 0.0, 0.5, hl) for c in (-hw, 0.0, hw)]
    gmin = min(gvals)
    yb = gmin - 0.48
    y_top = gmin + height
    # Two grounded stone/plaster piers with dark plinth collar & sandstone cap
    for su in (-1.0, 1.0):
        px = wx + ux * su * (width * 0.5 + 0.18)
        pz = wz + uz * su * (width * 0.5 + 0.18)
        add_obox(sc, px, pz, yaw_deg, 0.34, 0.34, yb, y_top, post_mat)
        add_obox(sc, px, pz, yaw_deg, 0.40, 0.40, gmin + 0.02, gmin + 0.17, "plinth_dark_de")
        add_obox(sc, px, pz, yaw_deg, 0.44, 0.44, y_top, y_top + 0.13, cap_mat)
        add_obox(sc, px, pz, yaw_deg, 0.28, 0.28, y_top + 0.13, y_top + 0.21, cap_mat)
    # Horizontal timber rails
    for (ry0, ry1) in ((gmin + 0.07, gmin + 0.16), (gmin + 0.97, gmin + 1.06)):
        add_obox(sc, wx, wz, yaw_deg, width - 0.04, 0.050, ry0, ry1, gate_mat)
    # Vertical timber pickets (grounded through gmin-0.02)
    ns = 5
    for i in range(ns):
        uc = -width * 0.5 + 0.06 + (width - 0.12) * i / float(ns - 1)
        gx = wx + ux * uc
        gz = wz + uz * uc
        add_obox(sc, gx, gz, yaw_deg, 0.078, 0.038, gmin - 0.02, gmin + height - 0.08, gate_mat)
    # Dark forged hinge straps & latch plate for crisp contrast
    for su in (-1.0, 1.0):
        px = wx + ux * su * (width * 0.5 - 0.02)
        pz = wz + uz * su * (width * 0.5 - 0.02)
        add_obox(sc, px, pz, yaw_deg, 0.20, 0.058, gmin + 0.86, gmin + 0.92, "DarkMetalFrameDE")


def add_street_name_sign(sc, wx, wz, yaw_deg=0.0, text="Hermann-Schafft-Weg", height=2.65, plate_w=1.95, plate_h=0.46, mat_override=None):
    """Grounded German blue/white enamel street-name sign on galvanized pole."""
    wx, wz = float(wx), float(wz)
    gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45))
    # Pole
    add_cylin(sc, wx, wz, gmin - 0.35, gmin + height, 0.036, "GalvSteelDE", segs=6, cap_top=True)
    sign_mat = mat_override if mat_override else sc.mat_bank.make_shop_sign_tex(text, bg_rgb=(18, 62, 128), fg_rgb=(248, 248, 248))
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    ph = float(plate_h)
    y_c = gmin + height - 0.26
    # Dark backing plate (thin oriented box) + bracket welded onto pole
    add_obox(sc, wx, wz, yaw_deg, plate_w, 0.035, y_c - ph * 0.5, y_c + ph * 0.5, "SignBackDE")
    add_obox(sc, wx, wz, yaw_deg + 90.0, 0.12, 0.10, y_c - ph * 0.5 - 0.04, y_c + ph * 0.5 + 0.04, "GalvSteelDE")
    # Front & back printed faces slightly proud
    for sgn in (1.0, -1.0):
        n_dist = sgn * 0.023
        cx_f = wx + vx * n_dist
        cz_f = wz + vz * n_dist
        p_a = (cx_f - ux * plate_w * 0.5 + vx * (-0.004 * sgn), y_c - ph * 0.48,
               cz_f - uz * plate_w * 0.5 + vz * (-0.004 * sgn))
        p_b = (cx_f + ux * plate_w * 0.5 + vx * (-0.004 * sgn), y_c - ph * 0.48,
               cz_f + uz * plate_w * 0.5 + vz * (-0.004 * sgn))
        p_c = (cx_f + ux * plate_w * 0.5 + vx * (-0.004 * sgn), y_c + ph * 0.48,
               cz_f + uz * plate_w * 0.5 + vz * (-0.004 * sgn))
        p_d = (cx_f - ux * plate_w * 0.5 + vx * (-0.004 * sgn), y_c + ph * 0.48,
               cz_f - uz * plate_w * 0.5 + vz * (-0.004 * sgn))
        if sgn > 0:
            _quad_pts_uv(sc, [p_a, p_b, p_c, p_d], sign_mat, (vx, 0.0, vz))
        else:
            # mirror u so text reads correctly from opposite side
            _quad_pts_uv(sc, [p_b, p_a, p_d, p_c], sign_mat, (-vx, 0.0, -vz))
    return sign_mat


def _road_edge_runs(scene, roads, box, max_grade=0.028, min_len=4.5):
    """Extract strictly-off-asphalt road-edge polyline runs suitable for curb ribbons / walls."""
    x0, x1, z0, z1 = box
    runs = []
    for r in roads:
        w = float(r.get("width_m") or 4.0)
        if w < 3.4:
            continue
        pts = [(float(p[0]), float(p[1]), float(p[2])) for p in r["pts"]]
        if len(pts) < 2:
            continue
        half_off = w * 0.5 + 0.72
        for side in (1.0, -1.0):
            cur = []
            cur_len = 0.0
            for i in range(len(pts) - 1):
                ax_, ay_, az_ = pts[i]
                bx_, by_, bz_ = pts[i + 1]
                dx, dz = bx_ - ax_, bz_ - az_
                ds = math.hypot(dx, dz)
                if ds < 1.0 or ds > 80.0:
                    if len(cur) >= 2 and cur_len >= min_len:
                        runs.append(list(cur))
                    cur, cur_len = [], 0.0
                    continue
                grade = abs(by_ - ay_) / ds
                mx, mz = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
                if grade > max_grade:
                    if len(cur) >= 2 and cur_len >= min_len:
                        runs.append(list(cur))
                    cur, cur_len = [], 0.0
                    continue
                if not (x0 <= mx <= x1 and z0 <= mz <= z1):
                    if len(cur) >= 2 and cur_len >= min_len:
                        runs.append(list(cur))
                    cur, cur_len = [], 0.0
                    continue
                nx, nz = -dz / ds, dx / ds
                if not cur:
                    p_a = (ax_ + nx * half_off * side, az_ + nz * half_off * side)
                    if is_asphalt(scene.fsb, p_a[0], p_a[1]):
                        continue
                    cur = [p_a]
                    cur_len = 0.0
                p_b = (bx_ + nx * half_off * side, bz_ + nz * half_off * side)
                if is_asphalt(scene.fsb, p_b[0], p_b[1]):
                    if len(cur) >= 2 and cur_len >= min_len:
                        runs.append(list(cur))
                    cur, cur_len = [], 0.0
                    continue
                cur.append(p_b)
                cur_len += ds
            if len(cur) >= 2 and cur_len >= min_len:
                runs.append(list(cur))
    return runs


def _resample_polyline(pts, spacing=0.8):
    out = [pts[0]]
    acc = 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 1e-6:
            continue
        n = max(1, int(round(d / spacing)))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _add_curbs(scene, roads, box, max_chunks=26, max_grade=0.027, chunk_len=9.0):
    runs = _road_edge_runs(scene, roads, box, max_grade=max_grade, min_len=4.5)
    runs.sort(key=lambda rr: -sum(math.hypot(rr[i + 1][0] - rr[i][0], rr[i + 1][1] - rr[i][1]) for i in range(len(rr) - 1)))
    added = 0
    seen_mid = []
    for run in runs:
        if added >= max_chunks:
            break
        dense = _resample_polyline(run, spacing=0.62)
        if len(dense) < 5:
            continue
        i = 0
        n = len(dense)
        while i < n - 4 and added < max_chunks:
            j = i + 1
            acc = 0.0
            while j < n:
                step = math.hypot(dense[j][0] - dense[j - 1][0], dense[j][1] - dense[j - 1][1])
                if acc + step > chunk_len and j - i >= 4:
                    break
                acc += step
                j += 1
            seg = dense[i:j]
            if len(seg) >= 5:
                # Trim endpoints so adjacent chunks stay disconnected (> 0.15m weld cell)
                trim = seg[1:-1]
                mid = trim[len(trim) // 2]
                if len(trim) >= 3 and all(math.hypot(mid[0] - mx, mid[1] - mz) > 5.0 for mx, mz in seen_mid):
                    if not all(_safe_pt(scene, p[0], p[1], 0.95) for p in trim):
                        i = j
                        continue
                    # Also verify ribbon width (0.18m curb + 0.35m buried skirt) stays strictly off asphalt
                    # along the actual curve normal (curved lanes can approach asphalt obliquely).
                    ribbon_safe = True
                    for k in range(len(trim)):
                        a = trim[max(0, k - 1)]
                        b = trim[min(len(trim) - 1, k + 1)]
                        dx, dz = b[0] - a[0], b[1] - a[1]
                        ds = math.hypot(dx, dz) or 1.0
                        nx, nz = -dz / ds, dx / ds
                        for off in (-0.28, -0.16, 0.0, 0.16, 0.28, -0.45, 0.45):
                            px, pz = trim[k][0] + nx * off, trim[k][1] + nz * off
                            if is_asphalt(scene.fsb, px, pz):
                                ribbon_safe = False
                                break
                        if not ribbon_safe:
                            break
                    if not ribbon_safe:
                        i = j
                        continue
                    try:
                        scene.add_curb_ribbon(
                            trim, curb_h=0.12, width=0.18, skirt_depth=0.35,
                            style="granite_de", guard_asphalt=True, gutter_w=0.0,
                        )
                        added += 1
                        seen_mid.append(mid)
                    except Exception as e:
                        print(f"[warn] curb skipped: {e}", flush=True)
            i = j
    return added


def _add_retaining_walls(sc, roads, box, bld_boxes, max_segs=34):
    """Hillside granite/stone retaining walls along steep road edges (grounded, off-asphalt)."""
    runs = _road_edge_runs(sc, roads, box, max_grade=0.085, min_len=8.0)
    added = 0
    used_mid = []
    for run in runs:
        if added >= max_segs:
            break
        dense = _resample_polyline(run, spacing=3.6)
        if len(dense) < 3:
            continue
        for k in range(len(dense) - 1):
            if added >= max_segs:
                break
            a, b = dense[k], dense[k + 1]
            dx, dz = b[0] - a[0], b[1] - a[1]
            ds = math.hypot(dx, dz)
            if ds < 1.8:
                continue
            nx, nz = -dz / ds, dx / ds
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            cands = []
            for sgn in (1.0, -1.0):
                pa = (a[0] + nx * sgn * 1.25, a[1] + nz * sgn * 1.25)
                pb = (b[0] + nx * sgn * 1.25, b[1] + nz * sgn * 1.25)
                pm = (mx + nx * sgn * 1.25, mz + nz * sgn * 1.25)
                if not (_safe_pt(sc, pa[0], pa[1], pad=0.5) and _safe_pt(sc, pb[0], pb[1], pad=0.5)
                        and _safe_pt(sc, pm[0], pm[1], pad=0.5)):
                    continue
                if any(x0 - 1.0 <= pm[0] <= x1 + 1.0 and z0 - 1.0 <= pm[1] <= z1 + 1.0 for (x0, x1, z0, z1) in bld_boxes):
                    continue
                if any(math.hypot(pm[0] - ux_, pm[1] - uz_) < 4.2 for (ux_, uz_) in used_mid):
                    continue
                ga = float(sc.fsb.hgt_at(pa[0], pa[1]))
                gb = float(sc.fsb.hgt_at(pb[0], pb[1]))
                cands.append((0.5 * (ga + gb), pa, pb, ga, gb))
            if not cands:
                continue
            cands.sort(key=lambda t: -t[0])  # prefer uphill side
            _, pa, pb, ga, gb = cands[0]
            ytop = max(ga, gb) + 0.48
            ymid = ytop - 0.14
            ybot = min(ga, gb) - 1.35
            yaw_w = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
            Lw = math.hypot(pb[0] - pa[0], pb[1] - pa[1]) + 0.08
            cxw, czw = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
            add_retaining_segment(sc, cxw, czw, yaw_w, Lw, 0.50, ybot, ymid, ytop + 0.10)
            used_mid.append((mx, mz))
            added += 1
    return added


def _safe_tree(scene, x, z, species, scale, yaw, bld_boxes, placed_trees, pad=4.5, sep=6.7):
    if species not in VALID_TREE_SPECIES:
        species = "conifer"
    if not _safe_pt(scene, x, z, pad):
        return False
    for x0, x1, z0, z1 in bld_boxes:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return False
    for tx, tz in placed_trees:
        if math.hypot(x - tx, z - tz) < sep:
            return False
    try:
        ent = scene.add_tree((x, z), species=species, scale=scale, yaw_deg=yaw, y_offset=-0.08)
        # IMPORTANT: kbk.register_sector_scenes reads t["species"], so patch it in place!
        ent["species"] = species
        ent["glb"] = SPECIES_GLB[species]
        placed_trees.append((x, z))
        return True
    except Exception:
        return False


def _poly_bbox(poly):
    xs = [float(p[0]) for p in poly]
    zs = [float(p[1]) for p in poly]
    return min(xs), max(xs), min(zs), max(zs)


# ---------------------------------------------------------------------------
# Bespoke hero landmark builders
# ---------------------------------------------------------------------------

def _flush_faces_skip(bh, skip_edges):
    """Flush facade walls of a BuildingHandle while skipping fully hidden contact faces."""
    if bh._flushed:
        return
    bh._flushed = True
    for i in range(bh.n_edges):
        if i in skip_edges:
            continue
        fr = bh.faces[str(i)]
        bh._build_single_face(fr, id(fr))


def _face_vis_ranges(vis_fn, ei, fr):
    """Return list of visible u-ranges [ (u0,u1) ] along face; None = whole face visible."""
    if vis_fn is None:
        return None
    return vis_fn(ei, fr)


def _centers_in_ranges(ranges, L, spacing):
    centers = []
    if ranges is None:
        nb = max(1, int(round(L / spacing))) if spacing else 1
        return [L * (k + 0.5) / nb for k in range(nb)]
    for (u0, u1) in ranges:
        span = u1 - u0
        if span < 1.7:
            continue
        n = max(1, int(round(span / spacing)))
        for k in range(n):
            centers.append(u0 + span * (k + 0.5) / n)
    return centers


def _add_windows_all(sc, bh, ww=1.35, wh=1.62, bay=4.1, frame_mat="WhiteFrameDE", style="casement", compact=False,
                     vis_fn=None, skip_edges=None, side_bay=None):
    floors = bh.floors
    fh = bh.floor_h
    longest = max(range(bh.n_edges), key=lambda i: bh.faces[str(i)]["L"]) if bh.n_edges else 0
    skip_edges = skip_edges or set()
    for ei in range(bh.n_edges):
        if ei in skip_edges:
            continue
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 2.8:
            continue
        ranges = _face_vis_ranges(vis_fn, ei, fr)
        if ranges is not None and len(ranges) == 0:
            continue
        is_main = (ei == longest)
        if compact:
            b = bay if is_main else max(4.6, bay * 1.15)
            w_st = style if is_main else "lite"
        else:
            b = bay if (is_main or side_bay is None) else side_bay
            w_st = style
        if ranges is None:
            nb = max(1, min(16, int(round(L / b))))
            centers = [L * (bi + 0.5) / nb for bi in range(nb)]
        else:
            centers = []
            for (u0, u1) in ranges:
                span = u1 - u0
                if span < 1.65:
                    continue
                nb = max(1, min(16, int(round(span / b))))
                for bi in range(nb):
                    centers.append(u0 + span * (bi + 0.5) / nb)
        for fl in range(floors):
            fl_y0 = bh.plinth_top_y + fl * fh
            wy0 = fl_y0 + 0.92
            if wy0 + wh > bh.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.30, bh.eave_y - 0.20 - wh)
            for uc in centers:
                emit_fast_window(sc, fr, uc, wy0, ww, wh, frame_mat, bh.wall_mat,
                                 style=w_st, y_ground_base=bh.y_base + 0.15,
                                 with_spine=False)


def _add_wing_dormers_and_chimneys(sc, bh, seed=1, dormer_spacing=8.5, min_face_len=10.0, side_dormers=True,
                                   ski_edges=None, max_chimneys=None, vis_fn=None, skip_edges=None,
                                   roof_mat="roof_slate_de"):
    rng = random.Random(seed)
    skip_edges = skip_edges or set()
    for ei in range(bh.n_edges):
        if ei in skip_edges:
            continue
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < min_face_len:
            continue
        if not side_dormers and L < 20.0:
            continue
        ranges = _face_vis_ranges(vis_fn, ei, fr)
        if ranges is not None and len(ranges) == 0:
            continue
        if ranges is None:
            nd = max(1, int(L // dormer_spacing))
            centers = [L * (k + 0.5) / nd for k in range(nd)]
        else:
            centers = []
            for (u0, u1) in ranges:
                span = u1 - u0
                if span < dormer_spacing * 0.55:
                    continue
                nd = max(1, int(round(span / dormer_spacing)))
                for k in range(nd):
                    centers.append(u0 + span * (k + 0.5) / nd)
        for uc in centers:
            wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.18
            wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.18
            add_dormer(sc, wx, wz, bh.eave_y + 0.02, fr["nx"], fr["nz"],
                       width=1.42, out_d=0.18, back_d=1.95, height=1.60,
                       wall_mat=roof_mat, roof_mat=roof_mat)
    # Golden-or-steel ridge finials & vane anchors are added explicitly by hero builders.
    # Chimneys along roof ridge
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in bh.footprint])
    y_top = bh.eave_y + bh.roof_h * 0.45
    nc = max(2, min(5, int(bh.n_edges * 1 + 1))) if max_chimneys is None else int(max_chimneys)
    for _ in range(nc):
        ox = rng.uniform(-3.5, 3.5)
        oz = rng.uniform(-3.0, 3.0)
        add_world_box(sc, cx + ox - 0.45, y_top - 1.8, cz + oz - 0.45,
                      cx + ox + 0.45, y_top + 1.55, cz + oz + 0.45, "brick_chimney_de")
        add_world_box(sc, cx + ox - 0.55, y_top + 1.55, cz + oz - 0.55,
                      cx + ox + 0.55, y_top + 1.72, cz + oz + 0.55, "SandstoneBuffDE")


def _add_ridge_vanes(sc, bh, fracs, yaw_list=None, scale=1.0):
    """Add crisp forged weather vanes along exact hip-roof ridge positions."""
    for idx, frc in enumerate(fracs):
        wx, wz, yr, _, _ = get_hip_ridge(bh, frc)
        vyaw = float(yaw_list[idx]) if yaw_list and idx < len(yaw_list) else 0.0
        add_weather_vane(sc, wx, wz, yr, vane_yaw_deg=vyaw, scale=scale)


def _circle_pts(cx, cz, R, segs, phase=0.0):
    return [(cx + R * math.cos(2.0 * math.pi * k / segs + phase),
             cz + R * math.sin(2.0 * math.pi * k / segs + phase)) for k in range(segs)]


def _ring_prism(sc, cx, cz, r_in, r_out, y0, y1, mat, segs=16, phase=0.0,
                top=True, bottom=False, outer=True, inner=False, r_in_top=None, r_out_top=None):
    ri_t = r_in if r_in_top is None else r_in_top
    ro_t = r_out if r_out_top is None else r_out_top
    o0 = _circle_pts(cx, cz, r_out, segs, phase)
    o1 = _circle_pts(cx, cz, ro_t, segs, phase)
    i0 = _circle_pts(cx, cz, r_in, segs, phase)
    i1 = _circle_pts(cx, cz, ri_t, segs, phase)
    for k in range(segs):
        j = (k + 1) % segs
        ang = 2.0 * math.pi * (k + 0.5) / segs + phase
        nr = (math.cos(ang), 0.0, math.sin(ang))
        if outer:
            emit_quad_n(sc, [(o0[k][0], y0, o0[k][1]), (o0[j][0], y0, o0[j][1]),
                             (o1[j][0], y1, o1[j][1]), (o1[k][0], y1, o1[k][1])], mat, nr)
        if inner and r_in > 0.01:
            emit_quad_n(sc, [(i0[k][0], y0, i0[k][1]), (i0[j][0], y0, i0[j][1]),
                             (i1[j][0], y1, i1[j][1]), (i1[k][0], y1, i1[k][1])], mat, (-nr[0], 0.0, -nr[2]))
        if top:
            if r_in > 0.01 or ri_t > 0.01:
                emit_quad_n(sc, [(i1[k][0], y1, i1[k][1]), (o1[k][0], y1, o1[k][1]),
                                 (o1[j][0], y1, o1[j][1]), (i1[j][0], y1, i1[j][1])], mat, (0.0, 1.0, 0.0))
            else:
                emit_tri_n(sc, [(cx, y1, cz), (o1[k][0], y1, o1[k][1]), (o1[j][0], y1, o1[j][1])], mat, (0.0, 1.0, 0.0))
        if bottom:
            if r_in > 0.01:
                emit_quad_n(sc, [(i0[k][0], y0, i0[k][1]), (i0[j][0], y0, i0[j][1]),
                                 (o0[j][0], y0, o0[j][1]), (o0[k][0], y0, o0[k][1])], mat, (0.0, -1.0, 0.0))


def _terrain_disc(sc, cx, cz, R, lift, skirt, mat, segs=16, phase=0.0):
    """Circular paving terrace conforming to live FSB terrain with a buried perimeter skirt."""
    ring = _circle_pts(cx, cz, R, segs, phase)
    gs = [float(sc.fsb.hgt_at(p[0], p[1])) for p in ring]
    gc = float(sc.fsb.hgt_at(cx, cz))
    for k in range(segs):
        j = (k + 1) % segs
        a, b = ring[k], ring[j]
        emit_tri_n(sc, [(cx, gc + lift, cz), (a[0], gs[k] + lift, a[1]), (b[0], gs[j] + lift, b[1])],
                   mat, (0.0, 1.0, 0.0))
        ang = math.atan2(0.5 * (a[1] + b[1]) - cz, 0.5 * (a[0] + b[0]) - cx)
        nr = (math.cos(ang), 0.0, math.sin(ang))
        emit_quad_n(sc, [(a[0], gs[k] - skirt, a[1]), (b[0], gs[j] - skirt, b[1]),
                         (b[0], gs[j] + lift, b[1]), (a[0], gs[k] + lift, a[1])], mat, nr)


def _terrain_ring_band(sc, cx, cz, r_in, r_out, lift, skirt, mat, segs=16, phase=0.0,
                       skirt_outer=True, skirt_inner=True, skirt_bottom=True):
    """Circular inlaid paving band draping over terrain, with buried side skirts."""
    op = _circle_pts(cx, cz, r_out, segs, phase)
    ip = _circle_pts(cx, cz, r_in, segs, phase)
    go = [float(sc.fsb.hgt_at(p[0], p[1])) for p in op]
    gi = [float(sc.fsb.hgt_at(p[0], p[1])) for p in ip]
    for k in range(segs):
        j = (k + 1) % segs
        emit_quad_n(sc, [(ip[k][0], gi[k] + lift, ip[k][1]), (op[k][0], go[k] + lift, op[k][1]),
                         (op[j][0], go[j] + lift, op[j][1]), (ip[j][0], gi[j] + lift, ip[j][1])],
                    mat, (0.0, 1.0, 0.0))
        ang = 2.0 * math.pi * (k + 0.5) / segs + phase
        nr = (math.cos(ang), 0.0, math.sin(ang))
        if skirt_outer:
            emit_quad_n(sc, [(op[k][0], go[k] - skirt, op[k][1]), (op[j][0], go[j] - skirt, op[j][1]),
                             (op[j][0], go[j] + lift, op[j][1]), (op[k][0], go[k] + lift, op[k][1])], mat, nr)
        if skirt_inner:
            emit_quad_n(sc, [(ip[k][0], gi[k] - skirt, ip[k][1]), (ip[j][0], gi[j] - skirt, ip[j][1]),
                             (ip[j][0], gi[j] + lift, ip[j][1]), (ip[k][0], gi[k] + lift, ip[k][1])],
                        mat, (-nr[0], 0.0, -nr[2]))
        if skirt_bottom:
            emit_quad_n(sc, [(ip[k][0], gi[k] - skirt, ip[k][1]), (ip[j][0], gi[j] - skirt, ip[j][1]),
                             (op[j][0], go[j] - skirt, op[j][1]), (op[k][0], go[k] - skirt, op[k][1])],
                        mat, (0.0, -1.0, 0.0))


def _terrain_radial_band(sc, cx, cz, r0, r1, ang, half_w, lift, skirt, mat, stations=3):
    """Terrain-draping radial sandstone spoke band of constant width (buried skirt)."""
    ca, sa = math.cos(ang), math.sin(ang)
    tx, tz = -sa, ca
    rs = [r0 + (r1 - r0) * i / float(stations) for i in range(stations + 1)]
    L = []
    R = []
    for r in rs:
        for sgn, acc in ((-1.0, L), (1.0, R)):
            px = cx + ca * r + tx * sgn * half_w
            pz = cz + sa * r + tz * sgn * half_w
            acc.append((px, pz, float(sc.fsb.hgt_at(px, pz))))
    for i in range(stations):
        l0, r0p, l1, r1p = L[i], R[i], L[i + 1], R[i + 1]
        emit_quad_n(sc, [(l0[0], l0[2] + lift, l0[1]), (r0p[0], r0p[2] + lift, r0p[1]),
                         (r1p[0], r1p[2] + lift, r1p[1]), (l1[0], l1[2] + lift, l1[1])],
                    mat, (0.0, 1.0, 0.0))
    for side, sgn in ((L, -1.0), (R, 1.0)):
        nx, nz = tx * sgn, tz * sgn
        for i in range(stations):
            a, b = side[i], side[i + 1]
            emit_quad_n(sc, [(a[0], a[2] - skirt, a[1]), (b[0], b[2] - skirt, b[1]),
                             (b[0], b[2] + lift, b[1]), (a[0], a[2] + lift, a[1])], mat, (nx, 0.0, nz))
    # End caps buried
    for i, nsgn in ((0, -1.0), (stations, 1.0)):
        a, b = L[i], R[i]
        emit_quad_n(sc, [(a[0], a[2] - skirt, a[1]), (b[0], b[2] - skirt, b[1]),
                         (b[0], b[2] + lift, b[1]), (a[0], a[2] + lift, a[1])],
                    mat, (ca * nsgn, 0.0, sa * nsgn))


def build_marstall_court_centerpiece(sc):
    """Cycle 4 Marstall inner-court centerpiece: carved circular sandstone fountain / statue plinth
    with glossy upper & lower water basins, classically layered radial sandstone paving bands over
    dark granite/basalt rings, 4 carved bollard urns, and 4 basin water jets. All components grounded."""
    cx, cz = 912.0, -7233.0
    # Sanity: terrain & clear of asphalt already verified across R<=9.2 (0 asphalt hits)
    # 1) Terrain-conforming formal radial paving parterre (R=7.25 granite disc + dark basalt outer/inner rings)
    _terrain_disc(sc, cx, cz, 7.25, 0.030, 0.42, "granite_de", segs=16, phase=0.0)
    _terrain_ring_band(sc, cx, cz, 6.30, 7.25, 0.062, 0.40, "BasaltPaveDE", segs=16)
    _terrain_ring_band(sc, cx, cz, 2.05, 2.78, 0.070, 0.40, "BasaltPaveDE", segs=16)
    _terrain_ring_band(sc, cx, cz, 7.25, 7.64, 0.075, 0.42, "SandstoneBuffDE", segs=16)
    # 8 contrasting pale sandstone radial spoke bands from inner dark ring to outer dark ring
    for k in range(8):
        ang = math.pi * 0.25 * k
        _terrain_radial_band(sc, cx, cz, 2.72, 6.36, ang, 0.46, 0.088, 0.42, "SandstonePaleDE", stations=3)
    # Thin buff divider ring mid-plaza for extra formal definition
    _terrain_ring_band(sc, cx, cz, 4.46, 4.62, 0.106, 0.42, "SandstoneBuffDE", segs=16, skirt_outer=False, skirt_inner=False, skirt_bottom=False)

    # 2) Carved circular sandstone fountain / statue plinth
    y0 = 280.705  # plaza datum at center
    # Grounded stepped plinth base (buried to well below terrain)
    _ring_prism(sc, cx, cz, 0.0, 2.12, y0 - 0.85, y0 + 0.11, "granite_de", segs=16, top=True)
    _ring_prism(sc, cx, cz, 0.0, 1.90, y0 + 0.11, y0 + 0.30, "SandstoneBuffDE", segs=16, top=True)
    # Outer basin wall (buried overlap into plinth) + bold carved rim ring
    _ring_prism(sc, cx, cz, 1.44, 1.66, y0 + 0.08, y0 + 0.80, "SandstonePaleDE", segs=16, top=False, outer=True, inner=True)
    _ring_prism(sc, cx, cz, 1.40, 1.80, y0 + 0.79, y0 + 0.93, "SandstoneBuffDE", segs=16, top=True, outer=True, inner=True)
    # Inner basin dark floor + glossy lower water surface
    _ring_prism(sc, cx, cz, 0.0, 1.44, y0 + 0.36, y0 + 0.44, "BasaltPaveDE", segs=16, top=True)
    _ring_prism(sc, cx, cz, 0.0, 1.41, y0 + 0.655, y0 + 0.68, "FountainWaterDE", segs=16, top=True)

    # Central carved pedestal column, collar, shaft & capital
    _ring_prism(sc, cx, cz, 0.0, 0.56, y0 + 0.42, y0 + 0.56, "SandstoneBuffDE", segs=12, top=True)
    _ring_prism(sc, cx, cz, 0.0, 0.40, y0 + 0.56, y0 + 1.22, "SandstonePaleDE", segs=12, top=True)
    _ring_prism(sc, cx, cz, 0.0, 0.31, y0 + 1.22, y0 + 1.66, "SandstoneBuffDE", segs=12, top=True)
    # Carved supporting bracket cone under upper bowl
    _ring_prism(sc, cx, cz, 0.29, 0.34, y0 + 1.62, y0 + 1.84, "SandstoneBuffDE", segs=12,
                top=False, outer=True, r_out_top=0.88)
    # Upper carved bowl
    _ring_prism(sc, cx, cz, 0.64, 0.90, y0 + 1.80, y0 + 1.98, "SandstonePaleDE", segs=16, top=True, outer=True, inner=True)
    _ring_prism(sc, cx, cz, 0.0, 0.66, y0 + 1.92, y0 + 1.955, "FountainWaterDE", segs=16, top=True)

    # Sculpted classical urn / obelisk statue finial rising above the bowl
    _ring_prism(sc, cx, cz, 0.0, 0.27, y0 + 1.94, y0 + 2.26, "SandstoneBuffDE", segs=8, top=True, phase=math.pi / 8.0)
    _ring_prism(sc, cx, cz, 0.0, 0.31, y0 + 2.26, y0 + 2.62, "SandstonePaleDE", segs=12, top=True)
    _ring_prism(sc, cx, cz, 0.0, 0.19, y0 + 2.62, y0 + 2.82, "SandstoneBuffDE", segs=10, top=True)
    _ring_prism(sc, cx, cz, 0.0, 0.31, y0 + 2.82, y0 + 2.96, "SandstonePaleDE", segs=12, top=True, r_out_top=0.42)
    _ring_prism(sc, cx, cz, 0.0, 0.16, y0 + 2.96, y0 + 3.22, "SandstoneBuffDE", segs=8, top=True, r_out_top=0.10)
    _ring_prism(sc, cx, cz, 0.0, 0.075, y0 + 3.22, y0 + 3.62, "SandstonePaleDE", segs=8, top=True, r_out_top=0.022)
    # Small bronze/gilt-style orb collar (galvanized steel) at finial neck
    _ring_prism(sc, cx, cz, 0.0, 0.115, y0 + 3.10, y0 + 3.26, "GalvSteelDE", segs=8, top=True)
    # Cycle 5: gentle pale water shimmer bands inside lower & upper basins (glossy pale cyan rings)
    _ring_prism(sc, cx, cz, 1.06, 1.40, y0 + 0.680, y0 + 0.694, "FountainShimmerDE", segs=16, top=True, outer=False)
    _ring_prism(sc, cx, cz, 0.34, 0.66, y0 + 1.955, y0 + 1.968, "FountainShimmerDE", segs=16, top=True, outer=False)

    # 4 subtle vertical water jets in lower basin at diagonals
    for k in range(4):
        ang = math.pi * 0.25 + math.pi * 0.5 * k
        jx = cx + 0.98 * math.cos(ang)
        jz = cz + 0.98 * math.sin(ang)
        add_cylin(sc, jx, jz, y0 + 0.38, y0 + 1.26, 0.030, "FountainShimmerDE", segs=6, cap_top=True)

    # 4 carved sandstone pedestal urns between the radial spokes at 22.5 deg offsets, R=5.95
    for k in range(4):
        ang = math.radians(22.5 + 90.0 * k)
        ux = cx + 5.95 * math.cos(ang)
        uz = cz + 5.95 * math.sin(ang)
        gu = float(sc.fsb.hgt_at(ux, uz))
        add_obox(sc, ux, uz, math.degrees(ang), 0.42, 0.42, gu - 0.48, gu + 0.86, "SandstoneBuffDE")
        add_obox(sc, ux, uz, math.degrees(ang), 0.54, 0.54, gu + 0.86, gu + 0.98, "SandstoneBuffDE")
        add_obox(sc, ux, uz, math.degrees(ang), 0.46, 0.46, gu + 0.98, gu + 1.06, "SandstonePaleDE")
        # Cycle 5: smooth lathe-turned classical urn profile (13 stacked tapered rings, 12 segs each)
        prof = [
            (0.215, 0.215, 1.04, 1.10, "SandstoneBuffDE"),
            (0.205, 0.245, 1.10, 1.16, "SandstonePaleDE"),
            (0.145, 0.185, 1.16, 1.20, "SandstonePaleDE"),
            (0.115, 0.130, 1.20, 1.34, "SandstonePaleDE"),
            (0.130, 0.175, 1.34, 1.41, "SandstoneBuffDE"),
            (0.175, 0.268, 1.41, 1.51, "SandstoneBuffDE"),
            (0.268, 0.295, 1.51, 1.60, "SandstonePaleDE"),
            (0.295, 0.262, 1.60, 1.69, "SandstonePaleDE"),
            (0.262, 0.200, 1.69, 1.78, "SandstoneBuffDE"),
            (0.200, 0.178, 1.78, 1.89, "SandstoneBuffDE"),
            (0.178, 0.225, 1.89, 1.93, "SandstonePaleDE"),
            (0.225, 0.315, 1.93, 2.00, "SandstonePaleDE"),
            (0.315, 0.335, 2.00, 2.045, "SandstoneBuffDE"),
        ]
        for (r0_, r1_, ya, yb, m_) in prof:
            _ring_prism(sc, ux, uz, 0.0, r0_, gu + ya, gu + yb, m_, segs=12, outer=True, top=True, r_out_top=r1_)
        # Dark bronze urn mouth lip & faint water shimmer disc inside the bowl
        _ring_prism(sc, ux, uz, 0.0, 0.275, gu + 2.052, gu + 2.062, "FountainShimmerDE", segs=12, outer=False, top=True)


def build_marstall(sc):
    """Bespoke 4-wing historic Marstall astride exact OSM U-shaped footprint (slate roofs,
    dormers, chimneys, pedimented courtyard risalit), strictly clear of live service lanes."""
    wings = [
        ("marstall_west", [(878.2, -7256.2), (888.0, -7256.2), (888.0, -7204.6), (878.2, -7204.6)], 4, 3.0, 101),
        ("marstall_south_w", [(878.2, -7204.6), (906.0, -7204.6), (906.0, -7193.4), (878.2, -7193.4)], 4, 3.0, 102),
        ("marstall_south_e", [(913.6, -7204.6), (945.6, -7204.6), (945.6, -7193.6), (913.6, -7193.6)], 4, 3.0, 104),
        ("marstall_east", [(936.6, -7252.0), (945.8, -7252.0), (945.8, -7204.6), (936.6, -7204.6)], 4, 3.0, 103),
    ]
    handles = []
    for wname, wfp, wfl, wfh, sd in wings:
        wh = sc.add_building(
            wfp, floors=wfl, floor_h=wfh, roof="hip", roof_mat="roof_slate_blue_de",
            wall_mat="MarstallSandstoneDE", plinth_h=0.82, mask=False, collider=True, name=wname,
        )
        _add_windows_all(sc, wh, ww=1.34, wh=1.62, bay=4.0)
        # Cornice stringcourse band at 1st floor line
        for ei in range(wh.n_edges):
            fr = wh.faces[str(ei)]
            add_obox(sc, fr["p0"][0] + fr["ux"] * fr["L"] * 0.5 + fr["nx"] * 0.09,
                     fr["p0"][1] + fr["uz"] * fr["L"] * 0.5 + fr["nz"] * 0.09,
                     math.degrees(math.atan2(fr["uz"], fr["ux"])), fr["L"], 0.22,
                     wh.plinth_top_y + wh.floor_h - 0.14, wh.plinth_top_y + wh.floor_h + 0.06, "SandstoneBuffDE")
        _add_wing_dormers_and_chimneys(sc, wh, seed=sd, dormer_spacing=8.2, min_face_len=10.0,
                                       roof_mat="roof_slate_blue_de")
        # Crisp ridge weather vane on each Marstall wing
        _add_ridge_vanes(sc, wh, [0.34], yaw_list=[float((sd * 37) % 360 - 180)], scale=1.0)
        handles.append(wh)

    # Grand pedimented courtyard risalit on the west south wing (protruding north into courtyard, clear of asphalt)
    sw = handles[1]
    eave_y = sw.eave_y
    x0_r, x1_r = 893.2, 901.8
    cx_r = 897.5
    z_wall = -7204.6
    z_out = -7208.2
    # risalit body
    add_world_box(sc, x0_r, sw.plinth_top_y - 0.4, z_out, x1_r, eave_y + 0.15, z_wall + 0.05, "MarstallSandstoneDE")
    # pilasters
    for px in (x0_r, cx_r - 1.55, cx_r + 1.55, x1_r):
        add_world_box(sc, px - 0.30, sw.plinth_top_y - 0.2, z_out - 0.20, px + 0.30, eave_y + 0.1, z_wall - 0.1, "SandstoneBuffDE")
    # 3 grand portal bays + windows above
    for k, px in enumerate((cx_r - 2.65, cx_r, cx_r + 2.65)):
        add_world_box(sc, px - 0.80, sw.plinth_top_y, z_out - 0.08, px + 0.80, sw.plinth_top_y + 3.0, z_out + 0.1, "plinth_dark_de")
        # Cycle 6: proud sandstone architrave jambs + lintel with consoles framing each portal bay
        for sj in (-1.0, 1.0):
            add_world_box(sc, px + sj * 0.87 - 0.15, sw.plinth_top_y, z_out - 0.17, px + sj * 0.87 + 0.15, sw.plinth_top_y + 3.10, z_out + 0.08, "SandstonePaleDE")
            add_world_box(sc, px + sj * 0.95 - 0.20, sw.plinth_top_y, z_out - 0.23, px + sj * 0.95 + 0.20, sw.plinth_top_y + 0.42, z_out + 0.08, "SandstoneBuffDE")
        add_world_box(sc, px - 1.02, sw.plinth_top_y + 3.02, z_out - 0.24, px + 1.02, sw.plinth_top_y + 3.26, z_out + 0.1, "SandstonePaleDE")
        add_world_box(sc, px - 0.94, sw.plinth_top_y + 3.26, z_out - 0.17, px + 0.94, sw.plinth_top_y + 3.40, z_out + 0.1, "SandstoneBuffDE")
        for fl in range(1, 4):
            wy0 = sw.plinth_top_y + fl * sw.floor_h + 0.85
            # framed window on risalit face (facing -z)
            emit_fast_window(sc, {"ux": -1.0, "uz": 0.0, "nx": 0.0, "nz": -1.0, "p0": (px + 0.68, z_out - 0.02)},
                             0.68, wy0, 1.36, 1.72, "WhiteFrameDE", "MarstallSandstoneDE", style="casement",
                             y_ground_base=sw.y_base + 0.15)
    # entablature & triangular pediment with Cycle 6 carved architrave, dentil frieze, pediment
    # raking cornice moulding, tympanum oculus medallion & corner/apex acroteria
    add_world_box(sc, x0_r - 0.30, eave_y + 0.15, z_out - 0.30, x1_r + 0.30, eave_y + 0.68, z_wall + 0.1, "SandstoneBuffDE")
    # stepped proud crown cornice & carved architrave fascia band
    add_world_box(sc, x0_r - 0.42, eave_y + 0.64, z_out - 0.42, x1_r + 0.42, eave_y + 0.82, z_wall + 0.06, "SandstonePaleDE")
    emit_proud_quad(sc, {"ux": 1.0, "uz": 0.0, "nx": 0.0, "nz": -1.0, "p0": (x0_r - 0.26, z_out - 0.315)},
                    0.0, (x1_r - x0_r) + 0.52, eave_y + 0.24, eave_y + 0.62, 0.0, "SandstonePaleDE")
    # dentil blocks along the frieze (9 classical dentils)
    for kd in range(9):
        dx_ = x0_r + 0.35 + (x1_r - x0_r - 0.70) * kd / 8.0
        add_world_box(sc, dx_ - 0.13, eave_y + 0.46, z_out - 0.37, dx_ + 0.13, eave_y + 0.62, z_out - 0.26, "SandstonePaleDE")
    ped_y0 = eave_y + 0.82
    ped_y1 = ped_y0 + 1.75
    emit_tri_n(sc, [(x0_r - 0.25, ped_y0, z_out - 0.22), (x1_r + 0.25, ped_y0, z_out - 0.22), (cx_r, ped_y1, z_out - 0.22)],
               "SandstoneBuffDE", (0.0, 0.0, -1.0))
    emit_tri_n(sc, [(x0_r - 0.25, ped_y0, z_wall + 0.08), (x1_r + 0.25, ped_y0, z_wall + 0.08), (cx_r, ped_y1, z_wall + 0.08)],
               "SandstoneBuffDE", (0.0, 0.0, 1.0))
    # proud raking cornice strips following both pediment slopes + horizontal base cornice
    for (xa, xb) in ((x0_r - 0.25, cx_r), (x1_r + 0.25, cx_r)):
        sgn_ = 1.0 if xb > xa else -1.0
        # unit along slope
        sdx, sdy = xb - xa, ped_y1 - ped_y0
        sl_ = math.hypot(sdx, sdy)
        ux_, uy_ = sdx / sl_, sdy / sl_
        px_, py_ = -uy_ * 0.085, ux_ * 0.085
        emit_quad_n(sc, [(xa - px_, ped_y0 - py_, z_out - 0.30), (xb - px_, ped_y1 - py_, z_out - 0.30),
                         (xb + px_, ped_y1 + py_, z_out - 0.30), (xa + px_, ped_y0 + py_, z_out - 0.30)],
                    "SandstonePaleDE", (0.0, 0.0, -1.0))
    add_world_box(sc, x0_r - 0.34, ped_y0 - 0.12, z_out - 0.34, x1_r + 0.34, ped_y0 + 0.06, z_wall + 0.04, "SandstonePaleDE")
    # pediment tympanum carved rosette medallion & flanking moulding frame
    # octagonal sunburst medallion (ring of 12 triangles at z_out-0.255 facing courtyard -z)
    mcx_, mcy_, mr_ = cx_r, ped_y0 + 0.72, 0.34
    for km in range(8):
        a0 = 2 * math.pi * km / 8.0
        a1 = 2 * math.pi * (km + 1) / 8.0
        emit_tri_n(sc, [(mcx_, mcy_, z_out - 0.265),
                        (mcx_ + mr_ * math.cos(a0), mcy_ + mr_ * math.sin(a0), z_out - 0.255),
                        (mcx_ + mr_ * math.cos(a1), mcy_ + mr_ * math.sin(a1), z_out - 0.255)],
                   "SandstonePaleDE", (0.0, 0.0, -1.0))
    # three carved stone acroteria pedestals + urn finials at pediment corners & apex
    for (ax_, ay_, sc_a) in ((x0_r - 0.25, ped_y0, 0.85), (x1_r + 0.25, ped_y0, 0.85), (cx_r, ped_y1 - 0.04, 1.05)):
        add_world_box(sc, ax_ - 0.24 * sc_a, ay_ - 0.08, z_out - 0.44, ax_ + 0.24 * sc_a, ay_ + 0.30 * sc_a, z_out - 0.18, "SandstoneBuffDE")
        add_cylin(sc, ax_, z_out - 0.31, ay_ + 0.30 * sc_a, ay_ + 0.62 * sc_a, 0.16 * sc_a, "SandstonePaleDE", segs=8, cap_top=True)
        add_cylin(sc, ax_, z_out - 0.31, ay_ + 0.62 * sc_a, ay_ + 0.80 * sc_a, 0.055 * sc_a, "SandstoneBuffDE", segs=6, cap_top=True)
    # sloped pediment roof faces
    emit_quad_n(sc, [(x0_r - 0.30, ped_y0, z_wall + 0.12), (x0_r - 0.30, ped_y0, z_out - 0.26),
                     (cx_r, ped_y1, z_out - 0.26), (cx_r, ped_y1, z_wall + 0.12)], "roof_slate_blue_de", (-0.5, 0.8, 0.0))
    emit_quad_n(sc, [(x1_r + 0.30, ped_y0, z_wall + 0.12), (x1_r + 0.30, ped_y0, z_out - 0.26),
                     (cx_r, ped_y1, z_out - 0.26), (cx_r, ped_y1, z_wall + 0.12)], "roof_slate_blue_de", (0.5, 0.8, 0.0))
    # grand double entry doors
    add_world_box(sc, cx_r - 1.20, sw.plinth_top_y, z_out - 0.14, cx_r + 1.20, sw.plinth_top_y + 3.1, z_out + 0.1, "plinth_dark_de")
    add_world_box(sc, cx_r - 1.40, sw.plinth_top_y + 3.1, z_out - 0.24, cx_r + 1.40, sw.plinth_top_y + 3.42, z_out + 0.1, "SandstoneBuffDE")
    return handles


def build_kavalierhaus(sc):
    """Bespoke expanded mansard-roofed Kavalierhaus right up to verified 0.70m asphalt clearance:
    4-story warm plaster, rusticated sandstone corner pilasters, stringcourses, slate mansard
    collar with slate ribs, prominent double dormer front, chimneys & ridge weather vane."""
    # Tapered 4-corner footprint maximally filling OSM polygon while staying >=0.70m off live GM_ASPHALT lane
    fp = [(855.65, -7205.55), (870.45, -7205.55), (870.05, -7195.20), (855.65, -7195.20)]
    kh = sc.add_building(
        fp, floors=4, floor_h=2.92, roof="hip", roof_mat="roof_slate_blue_de",
        wall_mat="MarstallSandstoneDE", plinth_h=0.72, mask=False, collider=True, name="kavalierhaus",
    )
    _add_windows_all(sc, kh, ww=1.08, wh=1.50, bay=2.42, frame_mat="WhiteFrameDE", style="casement", compact=True)
    # Sandstone stringcourses at 1st & 2nd floor lines
    for fl in (1, 2):
        yy = kh.plinth_top_y + fl * kh.floor_h - 0.10
        for ei in range(kh.n_edges):
            fr = kh.faces[str(ei)]
            add_obox(sc, fr["p0"][0] + fr["ux"] * fr["L"] * 0.5 + fr["nx"] * 0.07,
                     fr["p0"][1] + fr["uz"] * fr["L"] * 0.5 + fr["nz"] * 0.07,
                     math.degrees(math.atan2(fr["uz"], fr["ux"])), fr["L"], 0.16, yy, yy + 0.16, "SandstoneBuffDE")
    # Corner quoins / pilaster strips for all footprint corners
    for p in kh.footprint:
        px, pz = float(p[0]), float(p[1])
        add_world_box(sc, px - 0.23, kh.plinth_top_y - 0.2, pz - 0.23, px + 0.23, kh.eave_y, pz + 0.23, "SandstoneBuffDE")
    # Steep slate mansard collar under hip roof (visible steep lower roof apron + slate rib battens)
    xs = [float(p[0]) for p in kh.footprint]
    zs = [float(p[1]) for p in kh.footprint]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    add_world_box(sc, x0 - 0.16, kh.eave_y - 0.05, z0 - 0.16, x1 + 0.16, kh.eave_y + 1.42, z1 + 0.16, "roof_slate_blue_de")
    add_world_box(sc, x0 + 0.28, kh.eave_y + 1.37, z0 + 0.28, x1 - 0.28, kh.eave_y + 1.60, z1 - 0.28, "plinth_dark_de")
    # Vertical slate mansard ribs on south & north faces (dormer-spaced crisp relief)
    for k in range(7):
        rx = x0 + 0.5 + (x1 - x0 - 1.0) * k / 6.0
        for (zf, nz) in ((z0 - 0.19, -1.0), (z1 + 0.19, 1.0)):
            add_world_box(sc, rx - 0.09, kh.eave_y - 0.02, zf - 0.07, rx + 0.09, kh.eave_y + 1.38, zf + 0.07, "plinth_dark_de")
    _add_wing_dormers_and_chimneys(sc, kh, seed=205, dormer_spacing=3.6, min_face_len=8.5,
                                   roof_mat="roof_slate_blue_de")
    # Prominent pair of front mansard dormers on the west side overlooking the Kavalierhaus lawn
    fr_w = kh.faces["W"]
    for uc in (fr_w["L"] * 0.32, fr_w["L"] * 0.68):
        wx = fr_w["p0"][0] + fr_w["ux"] * uc + fr_w["nx"] * 0.24
        wz = fr_w["p0"][1] + fr_w["uz"] * uc + fr_w["nz"] * 0.24
        add_dormer(sc, wx, wz, kh.eave_y + 0.18, fr_w["nx"], fr_w["nz"],
                   width=1.62, out_d=0.26, back_d=1.50, height=1.78,
                   wall_mat="roof_slate_blue_de", roof_mat="roof_slate_blue_de")
    _add_ridge_vanes(sc, kh, [0.5], yaw_list=[125.0], scale=1.0)
    return kh


def _terrain_rect_apron(sc, x0, x1, z0, z1, nx=8, nz=3, lift=0.045, skirt=0.45, mat="ForecourtGravelDE"):
    """Rectangular terrain-draping formal gravel/paved apron with buried perimeter skirt (0 levitation)."""
    xs = [x0 + (x1 - x0) * i / float(nx) for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / float(nz) for j in range(nz + 1)]
    hs = [[float(sc.fsb.hgt_at(x, z)) + lift for z in zs] for x in xs]
    for i in range(nx):
        for j in range(nz):
            a = (xs[i], hs[i][j], zs[j])
            b = (xs[i + 1], hs[i + 1][j], zs[j])
            c = (xs[i + 1], hs[i + 1][j + 1], zs[j + 1])
            d = (xs[i], hs[i][j + 1], zs[j + 1])
            emit_quad_n(sc, [a, b, c, d], mat, (0.0, 1.0, 0.0))
    for j in range(nz):
        emit_quad_n(sc, [(xs[0], hs[0][j] - skirt, zs[j]), (xs[0], hs[0][j + 1] - skirt, zs[j + 1]),
                         (xs[0], hs[0][j + 1], zs[j + 1]), (xs[0], hs[0][j], zs[j])], mat, (-1.0, 0.0, 0.0))
        emit_quad_n(sc, [(xs[-1], hs[-1][j] - skirt, zs[j]), (xs[-1], hs[-1][j + 1] - skirt, zs[j + 1]),
                         (xs[-1], hs[-1][j + 1], zs[j + 1]), (xs[-1], hs[-1][j], zs[j])], mat, (1.0, 0.0, 0.0))
    for i in range(nx):
        emit_quad_n(sc, [(xs[i], hs[i][0] - skirt, zs[0]), (xs[i + 1], hs[i + 1][0] - skirt, zs[0]),
                         (xs[i + 1], hs[i + 1][0], zs[0]), (xs[i], hs[i][0], zs[0])], mat, (0.0, 0.0, -1.0))
        emit_quad_n(sc, [(xs[i], hs[i][-1] - skirt, zs[-1]), (xs[i + 1], hs[i + 1][-1] - skirt, zs[-1]),
                         (xs[i + 1], hs[i + 1][-1], zs[-1]), (xs[i], hs[i][-1], zs[-1])], mat, (0.0, 0.0, 1.0))


def _miter_polyline_stations(pts, step=1.25):
    """Resample polyline into stations with mitered lateral normals (single station per joint)."""
    P = []
    for p in pts:
        pp = (float(p[0]), float(p[1]))
        if not P or math.hypot(pp[0] - P[-1][0], pp[1] - P[-1][1]) > 1e-4:
            P.append(pp)
    out = []
    nseg = len(P) - 1
    for i in range(nseg):
        a, b = P[i], P[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        tx, tz = dx / L, dz / L
        n = max(1, int(math.ceil(L / step)))
        for k in range(n + (1 if i == nseg - 1 else 0)):
            if k == 0 and i > 0:
                continue  # joint already emitted with miter at end of previous segment
            t = k / float(n)
            px, pz = a[0] + dx * t, a[1] + dz * t
            nx, nz, sc_n = -tz, tx, 1.0
            is_joint_end = (k == n and i < nseg - 1)
            if is_joint_end:
                dx1, dz1 = P[i + 2][0] - b[0], P[i + 2][1] - b[1]
                L1 = math.hypot(dx1, dz1) or 1.0
                t1x, t1z = dx1 / L1, dz1 / L1
                mx, mz = tx + t1x, tz + t1z
                ml = math.hypot(mx, mz)
                if ml > 1e-4:
                    txm, tzm = mx / ml, mz / ml
                    cosh = max(0.55, txm * tx + tzm * tz)
                    nx, nz, sc_n = -tzm, txm, 1.0 / cosh
            out.append((px, pz, nx, nz, sc_n))
    return out


def add_clipped_boxwood_run(sc, pts, height=0.62, width=0.62, side_mat="BoxwoodSideDE", top_mat="BoxwoodTopDE",
                            step=1.25, embed=0.26):
    """Crisp formal clipped low boxwood border (mitered rectangular blocks, flat crown, zero alpha cards)."""
    st = _miter_polyline_stations(pts, step=step)
    if len(st) < 2:
        return
    hw = width * 0.5
    L = []
    R = []
    for (x, z, nx, nz, sc_n) in st:
        lx, lz = x + nx * hw * sc_n, z + nz * hw * sc_n
        rx, rz = x - nx * hw * sc_n, z - nz * hw * sc_n
        gl = float(sc.fsb.hgt_at(lx, lz))
        gr = float(sc.fsb.hgt_at(rx, rz))
        gc = 0.5 * (gl + gr)
        yt = gc + height
        L.append((lx, lz, gl, yt, nx, nz))
        R.append((rx, rz, gr, yt, nx, nz))
    # Smooth the crown height gently along the run so the clipped top stays crisp & level on slopes
    tops = [0.5 * (a[3] + b[3]) for a, b in zip(L, R)]
    for _ in range(2):
        tops = [tops[0]] + [0.25 * tops[k - 1] + 0.5 * tops[k] + 0.25 * tops[k + 1] for k in range(1, len(tops) - 1)] + [tops[-1]]
    for i in range(len(L) - 1):
        l0, l1 = L[i], L[i + 1]
        r0, r1 = R[i], R[i + 1]
        t0, t1 = tops[i], tops[i + 1]
        # left outer face (+n)
        emit_quad_n(sc, [(l0[0], l0[2] - embed, l0[1]), (l1[0], l1[2] - embed, l1[1]),
                         (l1[0], t1, l1[1]), (l0[0], t0, l0[1])], side_mat, (l0[4], 0.0, l0[5]))
        # right outer face (-n)
        emit_quad_n(sc, [(r0[0], r0[2] - embed, r0[1]), (r1[0], r1[2] - embed, r1[1]),
                         (r1[0], t1, r1[1]), (r0[0], t0, r0[1])], side_mat, (-r0[4], 0.0, -r0[5]))
        # flat clipped crown
        emit_quad_n(sc, [(l0[0], t0, l0[1]), (r0[0], t0, r0[1]),
                         (r1[0], t1, r1[1]), (l1[0], t1, l1[1])], top_mat, (0.0, 1.0, 0.0))
    # End caps
    for (idx, sgn) in ((0, -1.0), (len(L) - 1, 1.0)):
        l_, r_ = L[idx], R[idx]
        t_ = tops[idx]
        tx = (st[min(len(st) - 1, idx + 1)][0] - st[max(0, idx - 1)][0])
        tz = (st[min(len(st) - 1, idx + 1)][1] - st[max(0, idx - 1)][1])
        tl = math.hypot(tx, tz) or 1.0
        emit_quad_n(sc, [(l_[0], l_[2] - embed, l_[1]), (r_[0], r_[2] - embed, r_[1]),
                         (r_[0], t_, r_[1]), (l_[0], t_, l_[1])], side_mat, (sgn * tx / tl, 0.0, sgn * tz / tl))


def add_terrain_kerb_strip(sc, pts, width=0.30, lift=0.16, skirt=0.34, mat="SandstoneBuffDE", step=1.4):
    """Low terrain-conforming sandstone edging curb strip with buried skirt (0 road hits/levitation)."""
    st = _miter_polyline_stations(pts, step=step)
    if len(st) < 2:
        return
    hw = width * 0.5
    Ls = []
    Rs = []
    for (x, z, nx, nz, sc_n) in st:
        lx, lz = x + nx * hw * sc_n, z + nz * hw * sc_n
        rx, rz = x - nx * hw * sc_n, z - nz * hw * sc_n
        gl = float(sc.fsb.hgt_at(lx, lz))
        gr = float(sc.fsb.hgt_at(rx, rz))
        Ls.append((lx, lz, gl + lift, gl - skirt, nx, nz))
        Rs.append((rx, rz, gr + lift, gr - skirt, nx, nz))
    for i in range(len(Ls) - 1):
        l0, l1, r0, r1 = Ls[i], Ls[i + 1], Rs[i], Rs[i + 1]
        emit_quad_n(sc, [(l0[0], l0[2], l0[1]), (r0[0], r0[2], r0[1]),
                         (r1[0], r1[2], r1[1]), (l1[0], l1[2], l1[1])], mat, (0.0, 1.0, 0.0))
        emit_quad_n(sc, [(l0[0], l0[3], l0[1]), (l1[0], l1[3], l1[1]),
                         (l1[0], l1[2], l1[1]), (l0[0], l0[2], l0[1])], mat, (l0[4], 0.0, l0[5]))
        emit_quad_n(sc, [(r0[0], r0[3], r0[1]), (r1[0], r1[3], r1[1]),
                         (r1[0], r1[2], r1[1]), (r0[0], r0[2], r0[1])], mat, (-r0[4], 0.0, -r0[5]))
    for (idx, sgn) in ((0, -1.0), (len(Ls) - 1, 1.0)):
        l_, r_ = Ls[idx], Rs[idx]
        tx = st[min(len(st) - 1, idx + 1)][0] - st[max(0, idx - 1)][0]
        tz = st[min(len(st) - 1, idx + 1)][1] - st[max(0, idx - 1)][1]
        tl = math.hypot(tx, tz) or 1.0
        emit_quad_n(sc, [(l_[0], l_[3], l_[1]), (r_[0], r_[3], r_[1]),
                         (r_[0], r_[2], r_[1]), (l_[0], l_[2], l_[1])], mat, (sgn * tx / tl, 0.0, sgn * tz / tl))


def build_glasshouse_part(sc, x0, x1, z0, z1, plinth_h=1.2, eave_h=6.4, roof_h=3.8,
                          ridge_axis="x", bay_w=3.1, rib_step=0.82, cupola=False,
                          stone_mat="SandstoneBuffDE", frame_mat="WhiteFrameDE",
                          glass_mat="ConservatoryGlassDE", roof_mat="ConservatoryGlassDE",
                          crest_mat="DarkMetalFrameDE", label="glasshouse", cupola_h=2.9,
                          bright_roof_mullions=False, bright_mat="GlasshouseWhiteDE",
                          bright_spacing=1.08, front_drop=0.0, cupola_roof_mat="roof_slate_blue_de",
                          eave_proj=0.16, eave_depth=0.46, roof_ov=0.26):
    """Historic glass-lattice palace/glasshouse wing with stone pilasters, dense mullion ribs,
    glazed roof + ridge cresting + optional central lantern & finial."""
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    g_pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (cx, cz)]
    gmin = min(float(sc.fsb.hgt_at(px, pz)) for px, pz in g_pts)
    y_base = gmin - 1.6
    y_p = gmin + plinth_h
    if front_drop > 0.0:
        # Cycle 5: anchor plinth top cleanly above the sunlit exposed south facade ground so the
        # sandstone base & steps read as a grounded terrace (not buried/undercut on the slope).
        gs_front = [float(sc.fsb.hgt_at(px, z1)) for px in (x0, x0 + 0.25 * (x1 - x0), 0.5 * (x0 + x1),
                                                           x1 - 0.25 * (x1 - x0), x1)]
        y_p = max(y_p, max(gs_front) + front_drop)
    y_e = y_p + eave_h
    y_r = y_e + roof_h

    # 1) Solid sandstone/plinth base (buried skirt)
    add_world_box(sc, x0, y_base, z0, x1, y_p, z1, stone_mat)
    add_world_box(sc, x0 - 0.12, y_p - 0.16, z0 - 0.12, x1 + 0.12, y_p + 0.16, z1 + 0.12, stone_mat)

    # 2) Walls: glass planes, pilasters, mullion ribs, transoms, cornice
    walls = [
        ((x0, z0), (x1, z0), (0.0, -1.0)),
        ((x1, z0), (x1, z1), (1.0, 0.0)),
        ((x1, z1), (x0, z1), (0.0, 1.0)),
        ((x0, z1), (x0, z0), (-1.0, 0.0)),
    ]
    for (a, b, (nx, nz)) in walls:
        ux, uz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(ux, uz)
        ux, uz = ux / L, uz / L
        yaw = math.degrees(math.atan2(uz, ux))
        # Glass pane (slightly inset 0.02) with explicit vertical UVs: sky-reflective top (v=1 at
        # eave in Blender UV) down to botanical interior silhouettes (v=0 at plinth) instead of
        # auto-rotated tiling; horizontally ~1 texture repeat per 8.5 m of facade.
        ai = (a[0] - nx * 0.02, a[1] - nz * 0.02)
        bi = (b[0] - nx * 0.02, b[1] - nz * 0.02)
        u_rep = L / 8.5
        _quad_pts_uv(sc, [(ai[0], y_p, ai[1]), (bi[0], y_p, bi[1]), (bi[0], y_e, bi[1]), (ai[0], y_e, ai[1])],
                     glass_mat, (nx, 0.0, nz), uvs=[(0.0, 0.0), (u_rep, 0.0), (u_rep, 1.0), (0.0, 1.0)])
        # Stone pilasters (incl. corners; skip end station to avoid coincident duplicates)
        n_bay = max(1, int(round(L / bay_w)))
        pil_stations = []
        for k in range(n_bay + (1 if (a[0] == x0 and a[1] == z0) else 0)):
            u = L * k / n_bay
            pil_stations.append(u)
            px = a[0] + ux * u + nx * 0.07
            pz = a[1] + uz * u + nz * 0.07
            add_obox(sc, px, pz, yaw, 0.46, 0.42, y_p - 0.04, y_e + 0.24, stone_mat)
            # pilaster base & capital block
            add_obox(sc, px, pz, yaw, 0.56, 0.50, y_p - 0.04, y_p + 0.24, stone_mat)
            add_obox(sc, px, pz, yaw, 0.54, 0.48, y_e - 0.12, y_e + 0.24, stone_mat)
        # Vertical mullion ribs
        u = rib_step
        while u < L - 0.25:
            if all(abs(u - ps) > 0.30 for ps in pil_stations):
                px = a[0] + ux * u + nx * 0.045
                pz = a[1] + uz * u + nz * 0.045
                add_obox(sc, px, pz, yaw, 0.065, 0.115, y_p + 0.05, y_e - 0.02, frame_mat)
            u += rib_step
        # Horizontal transoms
        yt = y_p + 1.40
        while yt < y_e - 0.30:
            mxw = a[0] + ux * (L * 0.5) + nx * 0.05
            mzw = a[1] + uz * (L * 0.5) + nz * 0.05
            add_obox(sc, mxw, mzw, yaw, L - 0.06, 0.11, yt - 0.035, yt + 0.035, frame_mat)
            yt += 1.42
        # Eave entablature / cornice (Cycle 6: wing eave projection/depth reduced slightly so
        # the sunlit southern glazing bases aren't buried under a deep eave shadow)
        mxw = a[0] + ux * (L * 0.5) + nx * eave_proj
        mzw = a[1] + uz * (L * 0.5) + nz * eave_proj
        add_obox(sc, mxw, mzw, yaw, L + 0.36, eave_depth, y_e - 0.02, y_e + 0.36, stone_mat)

    # 3) Glass roof + ridge cresting + purlins
    if ridge_axis == "x":
        z_mid = cz
        half_z = (z1 - z0) * 0.5
        ov = roof_ov
        rx0, rx1 = x0 - 0.06, x1 + 0.06
        y_e0 = y_e + 0.04
        u_roof = (rx1 - rx0 + 2.0 * ov) / 8.5
        # Slopes: map to the luminous sky-reflection upper band of the glazing texture
        _quad_pts_uv(sc, [(rx0 - ov, y_e0, z0 - ov), (rx1 + ov, y_e0, z0 - ov),
                          (rx1, y_r, z_mid), (rx0, y_r, z_mid)], roof_mat, (0.0, 1.0, -1.0),
                     uvs=[(0.0, 0.60), (u_roof, 0.60), (u_roof, 1.0), (0.0, 1.0)])
        _quad_pts_uv(sc, [(rx0 - ov, y_e0, z1 + ov), (rx1 + ov, y_e0, z1 + ov),
                          (rx1, y_r, z_mid), (rx0, y_r, z_mid)], roof_mat, (0.0, 1.0, 1.0),
                     uvs=[(0.0, 0.60), (u_roof, 0.60), (u_roof, 1.0), (0.0, 1.0)])
        # Glazed gable end triangles (luminous sky field with subtle upper frond silhouettes)
        _tri_pts_uv(sc, [(x0, y_e, z0), (x0, y_e, z1), (x0, y_r, z_mid)], glass_mat, (-1.0, 0.0, 0.0),
                    uvs=[(0.0, 0.55), (1.0, 0.55), (0.5, 1.0)])
        _tri_pts_uv(sc, [(x1, y_e, z0), (x1, y_e, z1), (x1, y_r, z_mid)], glass_mat, (1.0, 0.0, 0.0),
                    uvs=[(0.0, 0.55), (1.0, 0.55), (0.5, 1.0)])
        # Gable vertical mullions
        slope = roof_h / max(0.5, half_z)
        for gx, sgn in ((x0, -1.0), (x1, 1.0)):
            for k in range(1, 6):
                zg = z0 + (z1 - z0) * k / 6.0
                yg = y_r - slope * abs(zg - z_mid) - 0.05
                if yg > y_e + 0.15:
                    add_obox(sc, gx + sgn * 0.05, zg, 0.0, 0.12, 0.075, y_e, yg, frame_mat)
        # Ridge beam & cresting fins
        add_obox(sc, cx, z_mid, 0.0, (rx1 - rx0) + 0.10, 0.24, y_r - 0.14, y_r + 0.16, frame_mat)
        nf = max(2, int((rx1 - rx0) / 1.15))
        for k in range(nf + 1):
            xf = rx0 + (rx1 - rx0) * k / nf
            add_obox(sc, xf, z_mid, 0.0, 0.065, 0.085, y_r + 0.16, y_r + 0.52, crest_mat)
        # Purlins along roof slopes
        purlin_fracs = (0.24, 0.48, 0.72, 0.90) if bright_roof_mullions else (0.34, 0.68)
        for sgn in (-1.0, 1.0):
            for fr_ in purlin_fracs:
                zp = z_mid + sgn * half_z * fr_
                yp = y_e0 + (y_r - y_e0) * (1.0 - abs(zp - z_mid) / (half_z + 0.10)) + 0.04
                add_obox(sc, cx, zp, 0.0, (rx1 - rx0), 0.10, yp - 0.05, yp + 0.06, frame_mat)
        if bright_roof_mullions:
            # Crisp bright white gable verge rafters following both roof slopes on both glazed gables
            for gx in (rx0, rx1):
                for sgn in (-1.0, 1.0):
                    z_e = z_mid + sgn * (half_z + ov)
                    z_m = z_mid + sgn * 0.06
                    emit_quad_n(sc, [(gx - 0.055, y_e0 - 0.055, z_e), (gx + 0.055, y_e0 - 0.055, z_e),
                                     (gx + 0.055, y_r + 0.055, z_m), (gx - 0.055, y_r + 0.055, z_m)],
                                bright_mat, (0.0, 0.85, sgn * 0.52))
    else:
        x_mid = cx
        half_x = (x1 - x0) * 0.5
        ov = roof_ov
        rz0, rz1 = z0 - 0.06, z1 + 0.06
        y_e0 = y_e + 0.04
        u_roof = (rz1 - rz0 + 2.0 * ov) / 8.5
        _quad_pts_uv(sc, [(x0 - ov, y_e0, rz0 - ov), (x0 - ov, y_e0, rz1 + ov),
                          (x_mid, y_r, rz1), (x_mid, y_r, rz0)], roof_mat, (-1.0, 1.0, 0.0),
                     uvs=[(0.0, 0.60), (u_roof, 0.60), (u_roof, 1.0), (0.0, 1.0)])
        _quad_pts_uv(sc, [(x1 + ov, y_e0, rz0 - ov), (x1 + ov, y_e0, rz1 + ov),
                          (x_mid, y_r, rz1), (x_mid, y_r, rz0)], roof_mat, (1.0, 1.0, 0.0),
                     uvs=[(0.0, 0.60), (u_roof, 0.60), (u_roof, 1.0), (0.0, 1.0)])
        # Central gable glazing: map across texture width (centred tall palm crown + flanking palms)
        # with bottom of triangle at botanical crown zone and apex in the luminous sky dome.
        _tri_pts_uv(sc, [(x0, y_e, z0), (x1, y_e, z0), (x_mid, y_r, z0)], glass_mat, (0.0, 0.0, -1.0),
                    uvs=[(0.0, 0.30), (1.0, 0.30), (0.5, 1.0)])
        _tri_pts_uv(sc, [(x0, y_e, z1), (x1, y_e, z1), (x_mid, y_r, z1)], glass_mat, (0.0, 0.0, 1.0),
                    uvs=[(0.0, 0.30), (1.0, 0.30), (0.5, 1.0)])
        slope = roof_h / max(0.5, half_x)
        for gz, sgn in ((z0, -1.0), (z1, 1.0)):
            for k in range(1, 8):
                xg = x0 + (x1 - x0) * k / 8.0
                yg = y_r - slope * abs(xg - x_mid) - 0.05
                if yg > y_e + 0.15:
                    # vertical mullion bar on gable wall (face normal ±z): box aligned along z thin
                    add_obox(sc, xg, gz + sgn * 0.05, 90.0, 0.12, 0.075, y_e, yg, frame_mat)
        add_obox(sc, x_mid, cz, 90.0, (rz1 - rz0) + 0.10, 0.24, y_r - 0.14, y_r + 0.16, frame_mat)
        nf = max(2, int((rz1 - rz0) / 1.15))
        for k in range(nf + 1):
            zf = rz0 + (rz1 - rz0) * k / nf
            add_obox(sc, x_mid, zf, 90.0, 0.065, 0.085, y_r + 0.16, y_r + 0.52, crest_mat)
        purlin_fracs = (0.22, 0.44, 0.66, 0.86) if bright_roof_mullions else (0.34, 0.68)
        for sgn in (-1.0, 1.0):
            for fr_ in purlin_fracs:
                xp = x_mid + sgn * half_x * fr_
                yp = y_e0 + (y_r - y_e0) * (1.0 - abs(xp - x_mid) / (half_x + 0.10)) + 0.04
                add_obox(sc, xp, cz, 90.0, (rz1 - rz0), 0.10, yp - 0.05, yp + 0.06, frame_mat)
        if bright_roof_mullions:
            # Cycle 4: crisp bright white raking roof mullions on BOTH slopes of central pavilion
            slope = roof_h / max(0.5, half_x)
            nx_s = (x_mid - (x0 - ov))
            ny_s = (y_r - y_e0)
            nl_s = math.hypot(nx_s, ny_s) or 1.0
            nnx, nny = -ny_s / nl_s, nx_s / nl_s  # outward normal components for west/-x slope
            nrb = max(3, int(round((rz1 - rz0) / bright_spacing)))
            for k in range(nrb):
                zk = rz0 + (rz1 - rz0) * (k + 0.5) / nrb
                hw = 0.058
                for sgn in (-1.0, 1.0):
                    xe = x_mid + sgn * (half_x + ov)
                    xm = x_mid + sgn * 0.055
                    # outward normal for +x slope has reversed x component
                    onx = nnx * (-sgn)
                    ony = nny
                    off = 0.042
                    p_e0 = (xe + onx * 0.6 * off, y_e0 + ony * 0.6 * off, zk - hw)
                    p_e1 = (xe + onx * 0.6 * off, y_e0 + ony * 0.6 * off, zk + hw)
                    p_m0 = (xm + onx * off, y_r + ony * off, zk - hw)
                    p_m1 = (xm + onx * off, y_r + ony * off, zk + hw)
                    emit_quad_n(sc, [p_e0, p_e1, p_m1, p_m0], bright_mat, (onx, ony, 0.0))
            # Bright white ridge cap bar + gable verge rafters
            add_obox(sc, x_mid, cz, 90.0, (rz1 - rz0) + 0.14, 0.30, y_r + 0.12, y_r + 0.24, bright_mat)
            for gz in (rz0, rz1):
                for sgn in (-1.0, 1.0):
                    x_e = x_mid + sgn * (half_x + ov)
                    x_m = x_mid + sgn * 0.06
                    emit_quad_n(sc, [(x_e, y_e0 - 0.05, gz - 0.055), (x_e, y_e0 - 0.05, gz + 0.055),
                                     (x_m, y_r + 0.05, gz + 0.055), (x_m, y_r + 0.05, gz - 0.055)],
                                bright_mat, (sgn * 0.5, 0.85, 0.0))
            # Extra crisp white ridge cresting fins (above bright cap)
            for k in range(nf + 1):
                zf = rz0 + (rz1 - rz0) * k / nf
                add_obox(sc, x_mid, zf, 90.0, 0.055, 0.075, y_r + 0.24, y_r + 0.64, bright_mat)

    top_y = y_r + 0.52
    # 4) Optional central lantern cupola + finial
    if cupola:
        lw = 2.05
        lx0, lx1 = cx - lw * 0.5, cx + lw * 0.5
        lz0, lz1 = cz - lw * 0.5, cz + lw * 0.5
        ly0 = y_r - 0.10
        ly1 = ly0 + cupola_h
        add_world_box(sc, lx0 - 0.10, ly0 - 0.20, lz0 - 0.10, lx1 + 0.10, ly0 + 0.24, lz1 + 0.10, stone_mat)
        add_world_box(sc, lx0, ly0 + 0.24, lz0, lx1, ly1, lz1, glass_mat)
        for (px, pz) in ((lx0, lz0), (lx1, lz0), (lx1, lz1), (lx0, lz1)):
            add_world_box(sc, px - 0.11, ly0 + 0.24, pz - 0.11, px + 0.11, ly1 + 0.08, pz + 0.11, frame_mat)
        for yy in (ly0 + 0.24 + (ly1 - ly0 - 0.24) * f for f in (0.35, 0.7)):
            add_world_box(sc, lx0 - 0.06, yy - 0.04, lz0 - 0.06, lx1 + 0.06, yy + 0.04, lz1 + 0.06, frame_mat)
        # cornice & pyramid cap
        add_world_box(sc, lx0 - 0.24, ly1, lz0 - 0.24, lx1 + 0.24, ly1 + 0.22, lz1 + 0.24, stone_mat)
        apex = (cx, ly1 + 1.45, cz)
        y_cap0 = ly1 + 0.22
        emit_tri_n(sc, [(lx0 - 0.20, y_cap0, lz0 - 0.20), (lx1 + 0.20, y_cap0, lz0 - 0.20), apex], cupola_roof_mat, (0.0, 0.6, -0.8))
        emit_tri_n(sc, [(lx0 - 0.20, y_cap0, lz1 + 0.20), (lx1 + 0.20, y_cap0, lz1 + 0.20), apex], cupola_roof_mat, (0.0, 0.6, 0.8))
        emit_tri_n(sc, [(lx0 - 0.20, y_cap0, lz0 - 0.20), (lx0 - 0.20, y_cap0, lz1 + 0.20), apex], cupola_roof_mat, (-0.8, 0.6, 0.0))
        emit_tri_n(sc, [(lx1 + 0.20, y_cap0, lz0 - 0.20), (lx1 + 0.20, y_cap0, lz1 + 0.20), apex], cupola_roof_mat, (0.8, 0.6, 0.0))
        # Finial spire
        add_cylin(sc, cx, cz, apex[1] - 0.10, apex[1] + 0.55, 0.09, crest_mat, segs=8, cap_top=True)
        add_cylin(sc, cx, cz, apex[1] + 0.55, apex[1] + 0.85, 0.16, "GalvSteelDE", segs=8, cap_top=True)
        add_cylin(sc, cx, cz, apex[1] + 0.85, apex[1] + 1.35, 0.035, crest_mat, segs=6, cap_top=True)
        top_y = apex[1] + 1.35

    sc.register_collision_box(
        box_id=label, kind="building", cx=cx, cz=cz,
        length=(x1 - x0), width=(z1 - z0), yaw_deg=0.0,
        base_y=y_base, height=(top_y - y_base),
        footprint_xz=[[x0, z0], [x1, z0], [x1, z1], [x0, z1]],
    )


def build_grosses_gewaechshaus(sc):
    """Bespoke Grosses Gewaechshaus: T-shaped historic glass-palace with 2 lower wings,
    towering central glass pavilion with lantern/spire, classical stone pilasters & dense lattice.
    Cycle 5: luminous sky-reflective conservatory glazing with botanical silhouettes, front-grounded
    sandstone plinths, formal gravel forecourt apron, sandstone edging kerb, clipped low boxwood
    parterre borders and south-facing central entrance steps."""
    # West wing (bright white raking roof mullions & ridge cresting)
    build_glasshouse_part(sc, 856.6, 888.7, -7138.4, -7128.3, plinth_h=1.15, eave_h=6.5, roof_h=3.7,
                          ridge_axis="x", bay_w=3.2, rib_step=0.84, cupola=False, label="gg_west",
                          bright_roof_mullions=True, crest_mat="GlasshouseWhiteDE", bright_spacing=1.45,
                          front_drop=0.40, eave_proj=0.10, eave_depth=0.36, roof_ov=0.20)
    # East wing
    build_glasshouse_part(sc, 902.6, 934.8, -7137.6, -7127.5, plinth_h=1.15, eave_h=6.5, roof_h=3.7,
                          ridge_axis="x", bay_w=3.2, rib_step=0.84, cupola=False, label="gg_east",
                          bright_roof_mullions=True, crest_mat="GlasshouseWhiteDE", bright_spacing=1.45,
                          front_drop=0.40, eave_proj=0.10, eave_depth=0.36, roof_ov=0.20)
    # Central tall pavilion (dense crisp white roof mullion lattice & white ridge cresting)
    build_glasshouse_part(sc, 889.1, 902.3, -7140.6, -7124.3, plinth_h=1.45, eave_h=9.65, roof_h=4.75,
                          ridge_axis="z", bay_w=3.3, rib_step=0.88, cupola=True, label="gg_center", cupola_h=2.55,
                          bright_roof_mullions=True, crest_mat="GlasshouseWhiteDE", bright_spacing=0.92,
                          front_drop=0.42)

    # --- Cycle 5 formal forecourt: terrain-draping pale gravel terrace apron around the T-shaped front
    # (West apron, East apron, Centre apron between the wing projections), lifted 0.045 m over live FSB.
    _terrain_rect_apron(sc, 860.4, 888.9, -7128.1, -7116.2, nx=9, nz=4, lift=0.045, skirt=0.45, mat="ForecourtGravelDE")
    _terrain_rect_apron(sc, 902.4, 930.6, -7127.4, -7116.2, nx=9, nz=4, lift=0.045, skirt=0.45, mat="ForecourtGravelDE")
    _terrain_rect_apron(sc, 888.9, 902.4, -7124.1, -7116.2, nx=5, nz=3, lift=0.045, skirt=0.45, mat="ForecourtGravelDE")
    # Axial warm sandstone paved walkway leading from the forecourt to the central entrance steps
    _terrain_rect_apron(sc, 892.7, 898.7, -7124.0, -7116.35, nx=2, nz=2, lift=0.064, skirt=0.24, mat="SandstoneBuffDE")
    # Low sandstone edging kerb framing the sunny south margin and short east/west returns
    for kerb_pts in (
        [(860.4, -7116.05), (930.6, -7116.05)],
        [(860.4, -7128.0), (860.4, -7116.05)],
        [(930.6, -7127.3), (930.6, -7116.05)],
    ):
        add_terrain_kerb_strip(sc, kerb_pts, width=0.30, lift=0.15, skirt=0.36, mat="SandstoneBuffDE", step=1.5)

    # --- Cycle 5 crisp clipped low boxwood parterre borders (formal mirrored L-frames on the forecourt)
    boxwood_runs = [
        [(863.6, -7118.35), (885.6, -7118.35), (885.6, -7122.9)],
        [(905.8, -7122.9), (905.8, -7118.35), (927.8, -7118.35)],
    ]
    for bi, bpts in enumerate(boxwood_runs):
        add_clipped_boxwood_run(sc, bpts, height=0.62, width=0.64, step=1.25)

    # --- South-facing central entrance steps descending from pavilion plinth to forecourt gravel
    y_pc = 288.01
    add_world_box(sc, 892.4, y_pc - 1.5, -7124.35, 899.0, y_pc - 0.16, -7123.55, "SandstoneBuffDE")
    add_world_box(sc, 891.4, y_pc - 1.5, -7123.55, 900.0, y_pc - 0.40, -7122.75, "SandstoneBuffDE")
    add_world_box(sc, 890.4, y_pc - 1.5, -7122.75, 901.0, y_pc - 0.64, -7121.95, "SandstoneBuffDE")
    # low sandstone cheek pedestals framing the central steps
    for cxp in (890.75, 900.65):
        add_world_box(sc, cxp - 0.28, y_pc - 1.2, -7124.3, cxp + 0.28, y_pc - 0.72, -7121.8, "SandstonePaleDE")
        add_world_box(sc, cxp - 0.36, y_pc - 0.72, -7122.3, cxp + 0.36, y_pc - 0.52, -7121.7, "SandstoneBuffDE")
        add_cylin(sc, cxp, -7122.0, y_pc - 0.52, y_pc - 0.22, 0.23, "SandstonePaleDE", segs=10, cap_top=True)
    # North-side rear steps retained (buried to local ground)
    gy = float(sc.fsb.hgt_at(895.7, -7132.0))
    add_world_box(sc, 890.2, gy - 1.4, -7141.2, 901.2, gy + 0.55, -7140.4, "SandstoneBuffDE")
    add_world_box(sc, 891.5, gy - 1.4, -7141.8, 899.9, gy + 0.30, -7141.1, "SandstoneBuffDE")


def build_anzuchtgaertnerei(sc):
    """Bespoke twin glasshouse complex of the Anzuchtgaertnerei (practical production glazing)."""
    build_glasshouse_part(sc, 818.6, 871.2, -7264.6, -7250.3, plinth_h=1.1, eave_h=4.7, roof_h=3.1,
                          ridge_axis="x", bay_w=4.0, rib_step=1.05, stone_mat="BrickWarmDE",
                          frame_mat="WhiteFrameDE", label="anzucht_main")
    build_glasshouse_part(sc, 829.8, 853.0, -7280.5, -7267.4, plinth_h=1.0, eave_h=4.5, roof_h=3.0,
                          ridge_axis="x", bay_w=3.6, rib_step=1.0, stone_mat="BrickWarmDE",
                          frame_mat="WhiteFrameDE", label="anzucht_south")


def build_hotel_bespoke(sc):
    """Bespoke 6-part Grand Hotel (Schlosshotel) matching exact concave 29-vertex OSM footprint,
    with grand portico, slate hip roofs, dormers, chimneys. Cycle 4: ALL 6 wings receive full
    multi-pane casement windows with sills & sandstone cornice moldings, while hidden inter-wing
    contact faces/windows/dormers are trimmed for zero-decimation budget headroom."""
    parts = [
        ("hotel_A_westn", [(968.0, -7272.1), (983.8, -7272.1), (983.8, -7252.3), (968.0, -7252.3)], 4, 3.30, 301),
        ("hotel_E_eastn", [(1012.9, -7265.7), (1031.8, -7265.7), (1031.8, -7252.3), (1012.9, -7252.3)], 4, 3.30, 302),
        ("hotel_A2_mid", [(968.0, -7252.3), (1031.8, -7252.3), (1031.8, -7244.3), (968.0, -7244.3)], 4, 3.45, 303),
        ("hotel_B_grand", [(962.1, -7244.3), (1049.9, -7244.3), (1049.9, -7224.3), (962.1, -7224.3)], 4, 3.50, 304),
        ("hotel_C_wests", [(966.6, -7224.3), (976.7, -7224.3), (976.7, -7205.1), (966.6, -7205.1)], 4, 3.30, 305),
        ("hotel_D_easts", [(1013.9, -7224.3), (1031.7, -7224.3), (1031.7, -7213.5), (1013.9, -7213.5)], 4, 3.30, 306),
    ]

    def _x_ranges_for_face(fr, x_ranges, L):
        if abs(fr["nz"]) < 0.7:
            return None
        x0 = fr["p0"][0]
        ux = fr["ux"]
        out = []
        for (xa, xb) in x_ranges:
            ua = (xa - x0) / ux if abs(ux) > 1e-6 else 0.0
            ub = (xb - x0) / ux if abs(ux) > 1e-6 else L
            if ua > ub:
                ua, ub = ub, ua
            ua = max(0.35, min(L - 0.35, ua))
            ub = max(0.35, min(L - 0.35, ub))
            if ub - ua >= 1.6:
                out.append((ua, ub))
        return out

    def _make_vis(pname):
        def vis(ei, fr):
            L = fr["L"]
            nx, nz = fr["nx"], fr["nz"]
            zc = fr["p0"][1] + fr["uz"] * (L * 0.5) + fr["nz"] * 0.0
            if pname == "hotel_A_westn":
                if nz > 0.7 and abs(zc + 7252.3) < 0.2:
                    return []  # south contact face buried against A2
            elif pname == "hotel_E_eastn":
                if nz > 0.7 and abs(zc + 7252.3) < 0.2:
                    return []  # south contact face buried against A2
            elif pname == "hotel_A2_mid":
                if nz > 0.7 and abs(zc + 7244.3) < 0.2:
                    return []  # south contact face buried against B grand
                if nz < -0.7 and abs(zc + 7252.3) < 0.2:
                    # north face: exposed bay only between A_westn and E_eastn
                    return _x_ranges_for_face(fr, [(984.2, 1012.5)], L)
            elif pname == "hotel_B_grand":
                if nz < -0.7 and abs(zc + 7244.3) < 0.2:
                    # north face: exposed west & east returns beyond A2
                    return _x_ranges_for_face(fr, [(962.7, 967.4), (1032.4, 1049.3)], L)
                if nz > 0.7 and abs(zc + 7224.3) < 0.2:
                    # south face: exposed center (portico axis) + ends beyond C/D wings
                    return _x_ranges_for_face(fr, [(962.7, 966.1), (977.2, 1013.4), (1032.2, 1049.3)], L)
            elif pname == "hotel_C_wests":
                if nz < -0.7 and abs(zc + 7224.3) < 0.2:
                    return []  # north contact face buried against B grand
            elif pname == "hotel_D_easts":
                if nz < -0.7 and abs(zc + 7224.3) < 0.2:
                    return []  # north contact face buried against B grand
            return None
        return vis

    def _add_cornice(sc, bh, vis_fn, y0, y1, depth=0.10, width=0.24, mat="SandstoneBuffDE", extra_len=0.0):
        for ei in range(bh.n_edges):
            fr = bh.faces[str(ei)]
            ranges = _face_vis_ranges(vis_fn, ei, fr)
            if ranges is not None and len(ranges) == 0:
                continue
            yaw_f = math.degrees(math.atan2(fr["uz"], fr["ux"]))
            if ranges is None:
                segs = [(0.0, fr["L"])]
            else:
                segs = ranges
            for (u0, u1) in segs:
                uc = 0.5 * (u0 + u1)
                ln = (u1 - u0) + extra_len
                if ln < 0.6:
                    continue
                px = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * depth
                pz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * depth
                add_obox(sc, px, pz, yaw_f, ln, width, y0, y1, mat)

    main_bh = None
    for pname, pfp, pfl, pfh, sd in parts:
        bh = sc.add_building(
            pfp, floors=pfl, floor_h=pfh, roof="hip", roof_mat="roof_slate_de",
            wall_mat="plaster_warm_de", plinth_h=0.72, mask=False, collider=True, name=pname,
        )
        vis_fn = _make_vis(pname)
        hidden_edges = []
        for ei in range(bh.n_edges):
            rr = _face_vis_ranges(vis_fn, ei, bh.faces[str(ei)])
            if rr is not None and len(rr) == 0:
                hidden_edges.append(ei)
        bay = 4.2 if pname == "hotel_B_grand" else 4.1
        n_bays_est = {
            "hotel_A_westn": 46, "hotel_E_eastn": 40, "hotel_A2_mid": 30,
            "hotel_B_grand": 22, "hotel_C_wests": 46, "hotel_D_easts": 46,
        }.get(pname, 30)
        # Cycle 4: EVERY Schlosshotel wing gets full crisp casement windows (no lite!)
        _add_windows_all(sc, bh, ww=1.30, wh=1.64, bay=bay, compact=False, vis_fn=vis_fn, skip_edges=set(hidden_edges))
        max_ch = 4 if pname == "hotel_B_grand" else 2
        _add_wing_dormers_and_chimneys(sc, bh, seed=sd, dormer_spacing=8.2 if pname != "hotel_B_grand" else 8.8,
                                       min_face_len=9.0, skip_edges=set(hidden_edges), max_chimneys=max_ch, vis_fn=vis_fn)
        # Sandstone eave cornice molding on all visible faces of every wing
        _add_cornice(sc, bh, vis_fn, bh.eave_y - 0.22, bh.eave_y + 0.06, depth=0.10, width=0.26, extra_len=0.06)
        # Ridge weather vanes on grand hall bar & outer wings
        if pname == "hotel_B_grand":
            _add_ridge_vanes(sc, bh, [0.22, 0.78], yaw_list=[20.0, 200.0], scale=1.1)
        elif pname in ("hotel_C_wests", "hotel_D_easts"):
            _add_ridge_vanes(sc, bh, [0.5], yaw_list=[65.0], scale=1.0)
        if pname == "hotel_B_grand":
            main_bh = bh
            # Grand stone stringcourse along exposed ranges
            _add_cornice(sc, bh, vis_fn, bh.plinth_top_y + bh.floor_h - 0.14,
                         bh.plinth_top_y + bh.floor_h + 0.08, depth=0.09, width=0.24, extra_len=0.12)
        # Flush facades now, skipping fully buried inter-wing contact faces
        _flush_faces_skip(bh, set(hidden_edges))
    # Grand portico projecting into the courtyard recess (+z face of B bar at z=-7224.3)
    if main_bh is not None:
        bh = main_bh
        z0p = -7224.3
        z1p = -7220.9
        px0, px1 = 1000.6, 1011.4
        gy = float(sc.fsb.hgt_at(1006.0, -7222.4))
        y_top = bh.plinth_top_y + 2.0 * bh.floor_h + 0.4
        # podium steps
        add_world_box(sc, px0 - 0.9, gy - 1.5, z0p, px1 + 0.9, gy + 0.45, z1p + 0.8, "SandstoneBuffDE")
        add_world_box(sc, px0 - 0.4, gy - 1.5, z0p, px1 + 0.4, gy + 0.85, z1p + 0.35, "SandstoneBuffDE")
        # portico roof slab & entablature
        add_world_box(sc, px0 - 0.4, y_top, z0p, px1 + 0.4, y_top + 0.85, z1p + 0.1, "SandstoneBuffDE")
        # 4 grand columns
        for cxp in (px0 + 0.55, px0 + 2.65, px1 - 2.65, px1 - 0.55):
            add_cylin(sc, cxp, z1p - 0.35, gy + 0.45, y_top, 0.36, "SandstonePaleDE", segs=12, cap_top=True)
            add_world_box(sc, cxp - 0.48, y_top - 0.22, z1p - 0.83, cxp + 0.48, y_top + 0.02, z1p + 0.13, "SandstoneBuffDE")
            add_world_box(sc, cxp - 0.48, gy + 0.40, z1p - 0.83, cxp + 0.48, gy + 0.72, z1p + 0.13, "SandstoneBuffDE")
        # side returns
        add_world_box(sc, px0 - 0.1, gy + 0.45, z0p, px0 + 0.45, y_top, z1p - 0.1, "plaster_warm_de")
        add_world_box(sc, px1 - 0.45, gy + 0.45, z0p, px1 + 0.1, y_top, z1p - 0.1, "plaster_warm_de")
        # triangular pediment
        p_y0 = y_top + 0.85
        p_y1 = p_y0 + 1.65
        cx_p = 0.5 * (px0 + px1)
        emit_tri_n(sc, [(px0 - 0.2, p_y0, z1p + 0.12), (px1 + 0.2, p_y0, z1p + 0.12), (cx_p, p_y1, z1p + 0.12)],
                   "SandstoneBuffDE", (0.0, 0.0, 1.0))
        emit_quad_n(sc, [(px0 - 0.25, p_y0, z0p), (px0 - 0.25, p_y0, z1p + 0.12),
                         (cx_p, p_y1, z1p + 0.12), (cx_p, p_y1, z0p)], "roof_slate_de", (-0.5, 0.8, 0.0))
        emit_quad_n(sc, [(px1 + 0.25, p_y0, z0p), (px1 + 0.25, p_y0, z1p + 0.12),
                         (cx_p, p_y1, z1p + 0.12), (cx_p, p_y1, z0p)], "roof_slate_de", (0.5, 0.8, 0.0))
        add_world_box(sc, px0 - 0.25, p_y0, z0p, px1 + 0.25, p_y0 + 0.18, z1p + 0.14, "SandstoneBuffDE")
        # grand dark entry doors + flanking glazed fanlights
        for dxp in (px0 + 1.6, px1 - 1.6):
            add_world_box(sc, dxp - 1.0, gy + 0.45, z0p - 0.05, dxp + 1.0, gy + 3.35, z0p + 0.16, "plinth_dark_de")
            add_world_box(sc, dxp - 1.18, gy + 3.35, z0p - 0.14, dxp + 1.18, gy + 3.62, z0p + 0.18, "SandstoneBuffDE")

        # --- Cycle 5: broad descending sandstone portico steps framed by classical sandstone cheek
        # walls, stepped balustrade piers & carved urn finials (all buried deep below terrain).
        cx_p = 0.5 * (px0 + px1)
        for (sx0, sx1, z_a, z_b, y_top_s) in (
            (px0 - 1.20, px1 + 1.20, z1p + 0.80, z1p + 1.50, gy + 0.45),
            (px0 - 1.65, px1 + 1.65, z1p + 1.50, z1p + 2.15, gy + 0.24),
            (px0 - 2.05, px1 + 2.05, z1p + 2.15, z1p + 2.65, gy + 0.06),
        ):
            add_world_box(sc, sx0, gy - 1.6, z_a, sx1, y_top_s, z_b, "SandstonePaleDE")
        # flanking carved sandstone cheek walls with stepped granite/sandstone balustrade caps
        for side_x in (px0 - 2.30, px1 + 2.30):
            # chevron outer cheek wall (stepped descending profile)
            add_world_box(sc, side_x - 0.36, gy - 1.6, z1p + 0.80, side_x + 0.36, gy + 1.05, z1p + 1.85, "SandstoneBuffDE")
            add_world_box(sc, side_x - 0.44, gy + 1.05, z1p + 0.72, side_x + 0.44, gy + 1.24, z1p + 1.93, "SandstonePaleDE")
            add_world_box(sc, side_x - 0.36, gy - 1.6, z1p + 1.85, side_x + 0.36, gy + 0.70, z1p + 2.70, "SandstoneBuffDE")
            add_world_box(sc, side_x - 0.44, gy + 0.70, z1p + 1.80, side_x + 0.44, gy + 0.88, z1p + 2.78, "SandstonePaleDE")
            # terminal newel piers with caps & turned urn finials
            for (pz_, y_cap) in ((z1p + 0.78, gy + 1.24), (z1p + 2.76, gy + 0.88)):
                add_world_box(sc, side_x - 0.44, gy - 1.6, pz_ - 0.42, side_x + 0.44, y_cap + 0.34, pz_ + 0.42, "SandstoneBuffDE")
                add_world_box(sc, side_x - 0.52, y_cap + 0.34, pz_ - 0.50, side_x + 0.52, y_cap + 0.52, pz_ + 0.50, "SandstonePaleDE")
                add_cylin(sc, side_x, pz_, y_cap + 0.52, y_cap + 0.72, 0.18, "SandstonePaleDE", segs=10, cap_top=True)
                add_cylin(sc, side_x, pz_, y_cap + 0.72, y_cap + 1.04, 0.27, "SandstoneBuffDE", segs=10, cap_top=True)
                add_cylin(sc, side_x, pz_, y_cap + 1.04, y_cap + 1.16, 0.17, "SandstonePaleDE", segs=10, cap_top=True)
                add_cylin(sc, side_x, pz_, y_cap + 1.16, y_cap + 1.24, 0.22, "SandstonePaleDE", segs=10, cap_top=True)
        # low flanking stone plinth walls running from cheek newels back to the hotel facade
        for (wx0_, wx1_) in ((px0 - 2.86, px0 - 2.34), (px1 + 2.34, px1 + 2.86)):
            add_world_box(sc, wx0_, gy - 1.6, z0p, wx1_, gy + 0.92, z1p + 0.90, "SandstoneBuffDE")
            add_world_box(sc, wx0_ - 0.06, gy + 0.92, z0p, wx1_ + 0.06, gy + 1.08, z1p + 0.96, "SandstonePaleDE")
            # 3 short baluster posts + top rail
            for k in range(3):
                bz = z0p + 0.35 + (z1p + 0.55 - z0p) * k / 2.0
                add_world_box(sc, 0.5 * (wx0_ + wx1_) - 0.16, gy + 1.08, bz - 0.16,
                              0.5 * (wx0_ + wx1_) + 0.16, gy + 1.62, bz + 0.16, "SandstonePaleDE")
            add_world_box(sc, 0.5 * (wx0_ + wx1_) - 0.14, gy + 1.62, z0p + 0.10,
                          0.5 * (wx0_ + wx1_) + 0.14, gy + 1.74, z1p + 0.70, "SandstoneBuffDE")


def build_aquaedukt(sc):
    """Bespoke Aquaedukt artificial ruin, Cycle 5: re-aligned to the true Hesse LoD2 / OSM ruin
    chain heading ESE (+51.55 deg) matching all four digitized ruin hulls (VK/VM/VN/VO) that share
    the level ~333.6 m aqueduct top.  Long 8-bay Roman-style sandstone arcade with 3 surviving bays
    over VK, collapsed arch gaps at the stock VM/VN breaks, jagged ruined crowns, protruding
    voussoir arch rings, impost cornices, putlog holes & parapet channel remnants, plus a detached
    14 m tall quadrangle tower ruin at VO with sandstone corner quoins, arrow-slit windows and
    stepped broken parapet.  Fallen voussoirs & ashlar blocks scattered along the foot."""
    # True ruin chain origin (stock t9VK centroid) & axis toward t9VM / t9VN
    ox, oz = 496.06, -7132.30
    yaw = 51.55  # atan2(t9VM.dz - t9VK.dz, dx) along the LoD2 ruin chain
    rad = math.radians(yaw)
    ux, uz = math.cos(rad), math.sin(rad)
    wx_dir, wz_dir = -uz, ux  # lateral (+w = slightly uphill SW side)

    def Wp(u, w, y):
        return (ox + ux * u + wx_dir * w, y, oz + uz * u + wz_dir * w)

    D = 3.10
    WC = -0.30  # wall centerline lateral offset
    u0 = -5.05
    pier_w = 0.95
    arch_w = 1.95
    n_arch = 8
    # bay layout: pier, arch, pier, ... pier (9 piers, 8 arches)
    piers = []
    arches = []
    pos = u0
    for k in range(n_arch + 1):
        piers.append((pos + pier_w * 0.5, pier_w))
        pos += pier_w
        if k < n_arch:
            arches.append((pos + arch_w * 0.5, arch_w))
            pos += arch_w
    u_end = pos  # 19.10

    # Arch geometry: level aqueduct conduit top (matches LoD2 roof_z 333.5-334.6 across all hulls)
    r_in = arch_w * 0.5 - 0.02      # 0.955
    ring_t = 0.46
    r_out = r_in + ring_t
    top_y = 333.78
    corn_h = 0.62
    crown_y = top_y - corn_h - 0.42  # upper spandrel underside above outer arch ring
    spring_y = crown_y - r_out       # arch springing line
    # local ground helpers
    def g_at(u, w=WC):
        x, z = Wp(u, w, 0.0)[0], Wp(u, w, 0.0)[2]
        return float(sc.fsb.hgt_at(x, z))

    g_min_chain = min(g_at(u) for u in (-4.6, -2.0, 0.0, 2.0, 4.0, 8.0, 12.0, 16.0, 18.8))
    y_base = g_min_chain - 1.7

    # arch status:
    #   "full"  : complete bay with voussoir ring + spandrel to top_y + cornice
    #   "ruin"  : collapsed bay: springing stubs + jagged haunch fragments, no spandrel
    #   "low"   : mostly collapsed low jagged remnant
    arch_state = ["full", "full", "full", "ruin", "full", "ruin", "full", "full"]
    # spandrel segments above arches: (u_start, u_end, y_top)
    # VK block (-5.05..4.65): 3 full bays with grand cornice & central carved frieze panel
    # VM/VN block: bays 4,6,7 full & broken stubs around gaps
    seg_vk = (u0, piers[3][0] + pier_w * 0.5)             # -5.05 .. 4.65
    seg_vm_mid = (piers[4][0] - pier_w * 0.5, piers[5][0] + pier_w * 0.5)  # 6.60 .. 10.45
    seg_vn = (piers[6][0] - pier_w * 0.5, u_end)          # 12.40 .. 19.10

    # -- 1) Piers with base plinths, impost bands & jagged broken heights ----------------
    for pi, (uc, pw) in enumerate(piers):
        px, pz = Wp(uc, WC, 0.0)[0], Wp(uc, WC, 0.0)[2]
        gl = g_at(uc)
        # Is this pier a jagged ruin stub? (piers flanking collapsed bays 3 & 5)
        is_stub_l = (pi == 3)   # end of VK block
        is_stub_m = (pi == 4)   # start of VM block
        is_stub_5 = (pi == 5)   # end of VM block
        is_stub_6 = (pi == 6)   # start of VN block
        if is_stub_l:
            ptop = top_y - 1.35
        elif is_stub_m:
            ptop = top_y - 0.55
        elif is_stub_5:
            ptop = top_y - 0.85
        elif is_stub_6:
            ptop = top_y - 0.25
        elif pi == 8:
            ptop = top_y - 2.10  # broken east end of VN
        else:
            ptop = spring_y + r_out + 0.15
        add_obox(sc, px, pz, yaw, pw, D, y_base, ptop, "stone_wall_de")
        # Wider weathered base plinth (buried into slope)
        add_obox(sc, px, pz, yaw, pw + 0.26, D + 0.28, gl - 1.15, gl + 0.62, "SandstoneBuffDE")
        # Impost cornice band at springing
        if not is_stub_l or True:
            band_top = min(ptop + 0.16, spring_y + 0.10)
            if band_top > spring_y - 0.40:
                add_obox(sc, px, pz, yaw, pw + 0.16, D + 0.20, spring_y - 0.30, spring_y + 0.10, "SandstoneBuffDE")
        # Jagged crown blocks on broken piers
        if pi in (3, 5, 8) and ptop < top_y - 0.5:
            add_obox(sc, px + 0.15, pz - 0.10, yaw + 7.0, pw * 0.72, D * 0.76, ptop, ptop + 0.72, "stone_wall_de")
            add_obox(sc, px - 0.18, pz + 0.14, yaw - 9.0, pw * 0.48, D * 0.58, ptop + 0.70, ptop + 1.10, "stone_wall_de")
            if pi == 8:
                add_obox(sc, px + 0.35, pz, yaw + 16.0, pw * 0.55, D * 0.62, ptop + 1.02, ptop + 1.55, "SandstoneBuffDE")
        if pi in (4, 6) and ptop < top_y:
            add_obox(sc, px - 0.12, pz + 0.08, yaw - 12.0, pw * 0.7, D * 0.72, ptop, ptop + 0.62, "stone_wall_de")
            add_obox(sc, px + 0.16, pz - 0.10, yaw + 14.0, pw * 0.5, D * 0.55, ptop + 0.58, ptop + 0.95, "SandstoneBuffDE")
        # Vertical masonry pilaster strips on the main surviving piers (face relief)
        if pi in (0, 1, 2, 7):
            for sgnw in (-1.0, 1.0):
                bx, bz = Wp(uc, WC + sgnw * (D * 0.5 + 0.05), 0.0)[0], Wp(uc, WC + sgnw * (D * 0.5 + 0.05), 0.0)[2]
                add_obox(sc, bx, bz, yaw, pw * 0.62, 0.10, gl + 0.55, spring_y - 0.35, "SandstoneBuffDE")

    # -- 2) Voussoir arch rings, intrados & soffits on surviving arches -------------------
    D_ring = D + 0.16
    n_seg = 10
    for ai, (uc, aw) in enumerate(arches):
        st = arch_state[ai]
        if st == "full":
            segs = [(0.0, 1.0, r_in, r_out, "SandstoneBuffDE")]
        else:
            # collapsed arch: only haunch stubs near springing remain on both sides
            segs = [(0.0, 0.16, r_in, r_out, "SandstoneBuffDE"),
                    (0.84, 1.0, r_in, r_out, "SandstoneBuffDE")]
        for (t_lo, t_hi, ra, rb, matv) in segs:
            a0 = int(round(t_lo * n_seg))
            a1 = int(round(t_hi * n_seg))
            for si in range(a0, a1):
                th0 = math.pi * si / n_seg
                th1 = math.pi * (si + 1) / n_seg
                def AP(r, th, w):
                    return Wp(uc + r * math.cos(th), WC + w, spring_y + r * math.sin(th))
                emit_quad_n(sc, [AP(ra, th0, D_ring * 0.5), AP(ra, th1, D_ring * 0.5),
                                 AP(rb, th1, D_ring * 0.5), AP(rb, th0, D_ring * 0.5)],
                            matv, (wx_dir, 0.0, wz_dir))
                emit_quad_n(sc, [AP(ra, th0, -D_ring * 0.5), AP(ra, th1, -D_ring * 0.5),
                                 AP(rb, th1, -D_ring * 0.5), AP(rb, th0, -D_ring * 0.5)],
                            matv, (-wx_dir, 0.0, -wz_dir))
                # Pale archivolt outer trim strip
                emit_quad_n(sc, [AP(rb, th0, D_ring * 0.5 + 0.015), AP(rb, th1, D_ring * 0.5 + 0.015),
                                 AP(rb + 0.13, th1, D_ring * 0.5 + 0.015), AP(rb + 0.13, th0, D_ring * 0.5 + 0.015)],
                            "SandstonePaleDE", (wx_dir, 0.0, wz_dir))
                emit_quad_n(sc, [AP(rb, th0, -D_ring * 0.5 - 0.015), AP(rb, th1, -D_ring * 0.5 - 0.015),
                                 AP(rb + 0.13, th1, -D_ring * 0.5 - 0.015), AP(rb + 0.13, th0, -D_ring * 0.5 - 0.015)],
                            "SandstonePaleDE", (-wx_dir, 0.0, -wz_dir))
                # Intrados underside
                thm = 0.5 * (th0 + th1)
                nu = -math.cos(thm)
                ny = -math.sin(thm)
                n_int = (ux * nu, ny, uz * nu)
                emit_quad_n(sc, [AP(ra, th0, -D_ring * 0.5), AP(ra, th0, D_ring * 0.5),
                                 AP(ra, th1, D_ring * 0.5), AP(ra, th1, -D_ring * 0.5)],
                            "stone_wall_de", n_int)
                emit_quad_n(sc, [AP(rb, th0, -D_ring * 0.5), AP(rb, th0, D_ring * 0.5),
                                 AP(rb, th1, D_ring * 0.5), AP(rb, th1, -D_ring * 0.5)],
                            "stone_wall_de", (ux * math.cos(thm), math.sin(thm), uz * math.cos(thm)))
            # projecting sculpted keystone at crown of full arches
            if st == "full":
                kx, kz = Wp(uc, WC, spring_y + r_out + 0.20)[0], Wp(uc, WC, spring_y + r_out + 0.20)[2]
                add_obox(sc, kx, kz, yaw, 0.46, D_ring + 0.24, spring_y + r_out - 0.10, spring_y + r_out + 0.58, "SandstonePaleDE")
        if st == "ruin":
            # jagged broken stone teeth hanging from springing stubs
            for sgnu in (-1.0, 1.0):
                tx_, tz_ = Wp(uc + sgnu * (aw * 0.5 - 0.12), WC, 0.0)[0], Wp(uc + sgnu * (aw * 0.5 - 0.12), WC, 0.0)[2]
                add_obox(sc, tx_, tz_, yaw + sgnu * 11.0, 0.46, D * 0.8, spring_y - 0.15, spring_y + 0.92, "stone_wall_de")
                add_obox(sc, tx_ + sgnu * 0.22, tz_ - sgnu * 0.15, yaw - sgnu * 8.0, 0.34, D * 0.62, spring_y + 0.88, spring_y + 1.42, "SandstoneBuffDE")

    # -- 3) Spandrel walls, cornice/coping, parapet channel & carved frieze --------------
    D_sp = D - 0.06
    for (ua, ub, yt_seg, broken_ends) in (
        (seg_vk[0], seg_vk[1], top_y, (False, True)),
        (seg_vm_mid[0], seg_vm_mid[1], top_y - 0.12, (True, True)),
        (seg_vn[0], seg_vn[1], top_y - 0.06, (True, True)),
    ):
        uc = 0.5 * (ua + ub)
        ln = ub - ua
        px, pz = Wp(uc, WC, 0.0)[0], Wp(uc, WC, 0.0)[2]
        add_obox(sc, px, pz, yaw, ln, D_sp, crown_y - 0.16, yt_seg, "stone_wall_de")
        # Continuous classical cornice & coping projecting on both faces
        add_obox(sc, px, pz, yaw, ln + (0.16 if not broken_ends[0] else 0.0) + (0.16 if not broken_ends[1] else 0.0),
                 D_sp + 0.30, yt_seg - 0.30, yt_seg + 0.10, "SandstoneBuffDE")
        add_obox(sc, px, pz, yaw, ln, D_sp + 0.14, yt_seg + 0.10, yt_seg + 0.26, "SandstonePaleDE")
        # Low parapet remnants bounding the aqueduct water channel on top
        for sgnw in (-1.0, 1.0):
            bx, bz = Wp(uc, WC + sgnw * (D_sp * 0.5 - 0.20), 0.0)[0], Wp(uc, WC + sgnw * (D_sp * 0.5 - 0.20), 0.0)[2]
            plen = ln * 0.86
            add_obox(sc, bx, bz, yaw, plen, 0.34, yt_seg + 0.26, yt_seg + 0.72, "stone_wall_de")
            add_obox(sc, bx, bz, yaw, plen, 0.40, yt_seg + 0.72, yt_seg + 0.84, "SandstoneBuffDE")
        # Putlog holes / frieze relief panels along the upper spandrel face (both sides)
        n_holes = max(1, int(ln / 2.6))
        for k in range(n_holes):
            hu = ua + ln * (k + 0.5) / n_holes
            for sgnw in (-1.0, 1.0):
                hx, hz = Wp(hu, WC + sgnw * (D_sp * 0.5 + 0.025), 0.0)[0], Wp(hu, WC + sgnw * (D_sp * 0.5 + 0.025), 0.0)[2]
                add_obox(sc, hx, hz, yaw, 0.26, 0.05, yt_seg - 1.02, yt_seg - 0.74, "plinth_dark_de")
    # Central sculpted frieze / keystone panel above VK central bay (faces both sides)
    for sgnw in (-1.0, 1.0):
        fx, fz = Wp(-0.62, WC + sgnw * (D_sp * 0.5 + 0.06), 0.0)[0], Wp(-0.62, WC + sgnw * (D_sp * 0.5 + 0.06), 0.0)[2]
        add_obox(sc, fx, fz, yaw, 2.5, 0.14, top_y - 1.28, top_y - 0.52, "SandstonePaleDE")
        # carved rosette disc in the frieze panel
        add_cylin(sc, fx, fz, top_y - 1.08, top_y - 0.72, 0.30, "SandstoneBuffDE", segs=8, cap_top=True)

    # -- 4) Detached tall quadrangle tower ruin at stock t9VO (u=21.05, w=-6.17) ---------
    tu, tw = 21.05, -6.17
    tcx, tcz = Wp(tu, tw, 0.0)[0], Wp(tu, tw, 0.0)[2]
    tL, tW = 5.65, 5.45
    t_grounds = [float(sc.fsb.hgt_at(Wp(tu + du, tw + dw, 0.0)[0], Wp(tu + du, tw + dw, 0.0)[2]))
                 for du in (-tL * 0.5, 0.0, tL * 0.5) for dw in (-tW * 0.5, 0.0, tW * 0.5)]
    tg_min = min(t_grounds)
    t_base = tg_min - 2.0
    t_top = 333.42
    add_obox(sc, tcx, tcz, yaw, tL, tW, t_base, t_top, "stone_wall_de")
    # Battered base plinth & moulded sandstone stringcourse bands at two levels
    add_obox(sc, tcx, tcz, yaw, tL + 0.50, tW + 0.50, t_base, tg_min + 1.25, "SandstoneBuffDE")
    add_obox(sc, tcx, tcz, yaw, tL + 0.32, tW + 0.32, tg_min + 6.05, tg_min + 6.38, "SandstoneBuffDE")
    add_obox(sc, tcx, tcz, yaw, tL + 0.42, tW + 0.42, t_top - 0.46, t_top + 0.04, "SandstoneBuffDE")
    add_obox(sc, tcx, tcz, yaw, tL + 0.26, tW + 0.26, t_top + 0.04, t_top + 0.22, "SandstonePaleDE")
    # Sandstone corner quoins (alternating long/short blocks) on all 4 corners
    for su in (-1.0, 1.0):
        for sw in (-1.0, 1.0):
            for kq in range(7):
                yq = tg_min + 1.55 + kq * 1.48
                if yq + 0.75 > t_top - 0.45:
                    break
                ql = 1.02 if kq % 2 == 0 else 0.72
                qd = 0.62 if kq % 2 == 0 else 0.90
                qx, qz = Wp(tu + su * (tL * 0.5 - ql * 0.5 + 0.05), tw + sw * (tW * 0.5 - 0.30), 0.0)[0], Wp(tu + su * (tL * 0.5 - ql * 0.5 + 0.05), tw + sw * (tW * 0.5 - 0.30), 0.0)[2]
                add_obox(sc, qx, qz, yaw, ql, 0.72, yq, yq + 0.68, "SandstoneBuffDE")
                qx2, qz2 = Wp(tu + su * (tL * 0.5 - 0.32), tw + sw * (tW * 0.5 - qd * 0.5 + 0.05), 0.0)[0], Wp(tu + su * (tL * 0.5 - 0.32), tw + sw * (tW * 0.5 - qd * 0.5 + 0.05), 0.0)[2]
                add_obox(sc, qx2, qz2, yaw, 0.72, qd, yq, yq + 0.68, "SandstoneBuffDE")
    # Stepped broken crenellated parapet crowns: intact south-west crown vs collapsed NE crest
    for (du, dw, ln, wd, ytopc) in ((-0.6, -tW * 0.5 + 0.30, tL * 0.82, 0.52, t_top + 0.95),
                                   (tL * 0.5 - 0.30, 0.55, 0.52, tW * 0.74, t_top + 0.88),
                                   (-tL * 0.5 + 0.30, 0.35, 0.52, tW * 0.62, t_top + 0.72)):
        bx, bz = Wp(tu + du, tw + dw, 0.0)[0], Wp(tu + du, tw + dw, 0.0)[2]
        add_obox(sc, bx, bz, yaw, ln, wd, t_top + 0.22, ytopc, "stone_wall_de")
        # merlons
        nm = max(2, int(ln / 1.1)) if ln > wd else max(2, int(wd / 1.1))
        for km in range(nm):
            if ln > wd:
                mu = du - ln * 0.5 + ln * (km + 0.5) / nm
                mw = dw
            else:
                mu = du
                mw = dw - wd * 0.5 + wd * (km + 0.5) / nm
            mx_, mz_ = Wp(tu + mu, tw + mw, 0.0)[0], Wp(tu + mu, tw + mw, 0.0)[2]
            add_obox(sc, mx_, mz_, yaw, 0.46 if ln > wd else wd * 0.9, wd * 0.9 if ln > wd else 0.46,
                     ytopc, ytopc + 0.42, "SandstoneBuffDE")
    # collapsed NE corner stepped down
    cx_n, cz_n = Wp(tu + tL * 0.5 - 0.9, tw - tW * 0.5 + 0.9, 0.0)[0], Wp(tu + tL * 0.5 - 0.9, tw - tW * 0.5 + 0.9, 0.0)[2]
    add_obox(sc, cx_n, cz_n, yaw + 8.0, 1.9, 1.9, t_top, t_top + 0.9, "stone_wall_de")
    add_obox(sc, cx_n + 0.3, cz_n - 0.25, yaw - 12.0, 1.1, 1.1, t_top + 0.85, t_top + 1.45, "SandstoneBuffDE")
    # Tall narrow arched window slits on all 4 tower faces (dark recesses + sandstone sills/heads)
    for (du, dw, n_u, n_w) in ((0.0, tW * 0.5 + 0.03, 0.0, 1.0), (0.0, -tW * 0.5 - 0.03, 0.0, -1.0),
                               (tL * 0.5 + 0.03, 0.0, 1.0, 0.0), (-tL * 0.5 - 0.03, 0.0, -1.0, 0.0)):
        for ylo in (tg_min + 4.3, tg_min + 8.8):
            wx_, wz_ = Wp(tu + du, tw + dw, 0.0)[0], Wp(tu + du, tw + dw, 0.0)[2]
            if abs(n_w) > 0.5:
                add_obox(sc, wx_, wz_, yaw, 0.62, 0.14, ylo, ylo + 1.55, "plinth_dark_de")
                add_obox(sc, wx_, wz_, yaw, 0.84, 0.22, ylo - 0.14, ylo + 0.10, "SandstonePaleDE")
                add_obox(sc, wx_, wz_, yaw, 0.84, 0.22, ylo + 1.55, ylo + 1.78, "SandstoneBuffDE")
            else:
                add_obox(sc, wx_, wz_, yaw, 0.14, 0.62, ylo, ylo + 1.55, "plinth_dark_de")
                add_obox(sc, wx_, wz_, yaw, 0.22, 0.84, ylo - 0.14, ylo + 0.10, "SandstonePaleDE")
                add_obox(sc, wx_, wz_, yaw, 0.22, 0.84, ylo + 1.55, ylo + 1.78, "SandstoneBuffDE")
    # Stepped battered buttress tying the VN arcade end to the tower ruin flank
    bx_l, bz_l = Wp(19.65, WC - 2.35, 0.0)[0], Wp(19.65, WC - 2.35, 0.0)[2]
    g_link = g_at(19.65, WC - 2.35)
    add_obox(sc, bx_l, bz_l, yaw, 2.6, 2.4, y_base, g_link + 6.8, "stone_wall_de")
    add_obox(sc, bx_l, bz_l, yaw, 1.9, 1.7, g_link + 6.8, g_link + 8.1, "stone_wall_de")
    add_obox(sc, bx_l, bz_l, yaw + 5.0, 1.1, 1.0, g_link + 8.0, g_link + 9.0, "SandstoneBuffDE")

    # -- 5) Fallen voussoirs & sandstone ashlar blocks along both sides of the arcade -----
    fallen = [
        # (u, w, length, depth, height, yaw_off_deg, mat)
        (-4.5, 2.55, 1.42, 0.90, 0.60, 22.0, "SandstoneBuffDE"),
        (-3.6, 2.95, 1.05, 0.72, 0.54, -38.0, "SandstonePaleDE"),
        (-2.2, 2.70, 1.68, 0.78, 0.58, 48.0, "SandstoneBuffDE"),
        (-0.7, 3.05, 1.22, 0.86, 0.50, -14.0, "SandstonePaleDE"),
        (0.9, 2.60, 1.52, 0.90, 0.64, 76.0, "SandstoneBuffDE"),
        (2.6, 3.15, 1.06, 0.68, 0.50, 30.0, "stone_wall_de"),
        (4.2, 2.85, 1.46, 0.82, 0.58, -44.0, "SandstoneBuffDE"),
        # rubble spill beneath collapsed arch 3 (u~5.6)
        (5.2, 2.35, 1.35, 0.80, 0.66, 12.0, "stone_wall_de"),
        (5.75, 2.85, 1.10, 0.72, 0.52, -62.0, "SandstoneBuffDE"),
        (6.1, 2.30, 0.86, 0.62, 0.44, 38.0, "SandstonePaleDE"),
        (7.6, 2.75, 1.52, 0.86, 0.56, -18.0, "SandstoneBuffDE"),
        (9.4, 2.65, 1.26, 0.76, 0.50, 58.0, "SandstonePaleDE"),
        # rubble spill beneath collapsed arch 5 (u~11.4)
        (10.9, 2.55, 1.40, 0.84, 0.62, -26.0, "SandstoneBuffDE"),
        (11.5, 2.95, 1.18, 0.70, 0.54, 42.0, "stone_wall_de"),
        (12.0, 2.40, 0.92, 0.64, 0.46, -54.0, "SandstonePaleDE"),
        (13.6, 2.70, 1.56, 0.86, 0.58, 16.0, "SandstoneBuffDE"),
        (15.4, 2.95, 1.24, 0.74, 0.50, -46.0, "SandstonePaleDE"),
        (17.3, 2.65, 1.50, 0.84, 0.60, 66.0, "SandstoneBuffDE"),
        (18.8, 2.85, 1.08, 0.70, 0.48, 24.0, "stone_wall_de"),
        # short uphill/NW side (-w) rubble at pier feet & tower base
        (-3.5, -3.05, 1.30, 0.78, 0.50, 26.0, "SandstoneBuffDE"),
        (-0.4, -3.15, 1.10, 0.72, 0.46, -42.0, "stone_wall_de"),
        (3.0, -3.10, 1.36, 0.80, 0.54, 52.0, "SandstonePaleDE"),
        (8.6, -3.05, 1.24, 0.76, 0.50, -22.0, "SandstoneBuffDE"),
        (11.6, -3.20, 1.44, 0.82, 0.58, 34.0, "SandstoneBuffDE"),
        (16.2, -3.10, 1.18, 0.74, 0.48, -56.0, "stone_wall_de"),
        (20.6, -3.55, 1.32, 0.80, 0.58, 18.0, "SandstoneBuffDE"),
        (22.4, -8.4, 1.48, 0.86, 0.60, -30.0, "SandstoneBuffDE"),
        (19.4, -7.6, 1.15, 0.72, 0.50, 44.0, "SandstonePaleDE"),
        (23.1, -5.9, 1.00, 0.66, 0.46, 72.0, "stone_wall_de"),
        # Cycle 6: additional fallen voussoirs & ashlar spill around detached tower ruin foot and
        # east end of the arcade (camera-facing SW & uphill NW aprons, all verified off GM_ASPHALT)
        (16.9, -4.60, 1.34, 0.80, 0.58, 16.0, "SandstoneBuffDE"),
        (17.2, -6.40, 1.12, 0.72, 0.48, -44.0, "SandstonePaleDE"),
        (17.1, -8.10, 1.40, 0.84, 0.62, 62.0, "stone_wall_de"),
        (18.6, -9.70, 0.98, 0.64, 0.46, -16.0, "SandstoneBuffDE"),
        (21.4, -10.0, 1.28, 0.76, 0.52, 38.0, "SandstonePaleDE"),
        (24.5, -9.40, 1.05, 0.68, 0.44, -58.0, "SandstoneBuffDE"),
        (25.1, -6.40, 1.22, 0.74, 0.50, 28.0, "stone_wall_de"),
        (24.8, -4.30, 1.38, 0.82, 0.56, -24.0, "SandstoneBuffDE"),
        (22.0, -2.90, 1.16, 0.72, 0.48, 46.0, "SandstonePaleDE"),
        (17.3, -3.60, 1.24, 0.76, 0.52, 10.0, "SandstoneBuffDE"),
        (24.6, -2.80, 1.10, 0.70, 0.48, -40.0, "SandstonePaleDE"),
        (25.6, -7.80, 1.20, 0.74, 0.52, 34.0, "stone_wall_de"),
        (18.8, 2.95, 1.30, 0.78, 0.56, 22.0, "SandstoneBuffDE"),
        (20.5, 3.25, 1.04, 0.68, 0.46, -36.0, "SandstonePaleDE"),
        (22.3, 2.85, 1.42, 0.82, 0.60, 54.0, "SandstoneBuffDE"),
        (23.9, 3.20, 0.98, 0.64, 0.44, -18.0, "stone_wall_de"),
    ]
    for (uf, wf, ln, dp, ht, yo, matf) in fallen:
        xf, zf = Wp(uf, wf, 0.0)[0], Wp(uf, wf, 0.0)[2]
        gf = float(sc.fsb.hgt_at(xf, zf))
        add_obox(sc, xf, zf, yaw + yo, ln, dp, gf - 0.50, gf + ht, matf, top=True)

    # -- 6) Collision boxes & masks (3 bespoke ruin pieces along true axis) --------------
    def _aabb_of(u_c, w_c, len_u, wid_w, yaw_local=yaw):
        rr = math.radians(yaw_local)
        c_, s_ = math.cos(rr), math.sin(rr)
        ccx, ccz = Wp(u_c, w_c, 0.0)[0], Wp(u_c, w_c, 0.0)[2]
        ul, ul2 = c_, s_
        vl, vl2 = -s_, c_
        pts = []
        for su in (-0.5, 0.5):
            for sv in (-0.5, 0.5):
                pts.append((ccx + ul * su * len_u + vl * sv * wid_w, ccz + ul2 * su * len_u + vl2 * sv * wid_w))
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        return ccx, ccz, [[round(p[0], 2), round(p[1], 2)] for p in pts], (min(xs), max(xs), min(zs), max(zs))

    boxes_out = []
    for (bid, u_c, len_u, wid_w, h_extra) in (
        ("aquaedukt_vk", 0.15, 10.4, D + 0.5, 1.05),
        ("aquaedukt_arcade", 12.85, 13.4, D + 0.5, 1.05),
    ):
        ccx, ccz, aabb, bb = _aabb_of(u_c, WC, len_u, wid_w)
        sc.register_collision_box(
            box_id=bid, kind="building", cx=ccx, cz=ccz,
            length=len_u, width=wid_w, yaw_deg=yaw, base_y=y_base, height=(top_y + h_extra - y_base),
            footprint_xz=aabb,
        )
        boxes_out.append(bb)
    ccx, ccz, aabb, bb = _aabb_of(tu, tw, tL + 0.4, tW + 0.4)
    sc.register_collision_box(
        box_id="aquaedukt_tower", kind="building", cx=ccx, cz=ccz,
        length=tL + 0.4, width=tW + 0.4, yaw_deg=yaw, base_y=t_base, height=(t_top + 1.5 - t_base),
        footprint_xz=aabb,
    )
    boxes_out.append(bb)
    return boxes_out


def build_merkurtempel(sc):
    """Bespoke octagonal Merkurtempel monopteros: stepped stylobate, 8 columns, entablature,
    shallow dome & finial."""
    cx, cz = 409.8, -7233.2
    gy = float(sc.fsb.hgt_at(cx, cz))
    R_test = 3.2
    gmin = min(float(sc.fsb.hgt_at(cx + R_test * math.cos(2 * math.pi * k / 8),
                                   cz + R_test * math.sin(2 * math.pi * k / 8))) for k in range(8))
    y_base = gmin - 1.5

    def oct_prism(R, y0, y1, mat, rot=math.pi / 8):
        pts = [(cx + R * math.cos(2 * math.pi * i / 8 + rot), cz + R * math.sin(2 * math.pi * i / 8 + rot)) for i in range(8)]
        for i in range(8):
            a, b = pts[i], pts[(i + 1) % 8]
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            nx, nz = mx - cx, mz - cz
            nl = math.hypot(nx, nz) or 1.0
            emit_quad_n(sc, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])],
                        mat, (nx / nl, 0.0, nz / nl))
        emit_quad_n(sc, [(p[0], y1, p[1]) for p in pts], mat, (0.0, 1.0, 0.0))
        return pts

    # Stepped octagonal stylobate + broad paved octagonal viewing terrace skirt (not levitating!)
    # Outer 8-sided stone terrace apron grounded securely
    outer_pts = [(cx + 4.55 * math.cos(2 * math.pi * i / 8 + math.pi / 8),
                  cz + 4.55 * math.sin(2 * math.pi * i / 8 + math.pi / 8)) for i in range(8)]
    inner_pts = [(cx + 3.35 * math.cos(2 * math.pi * i / 8 + math.pi / 8),
                  cz + 3.35 * math.sin(2 * math.pi * i / 8 + math.pi / 8)) for i in range(8)]
    y_terr = gy + 0.12
    y_t_skirt = gmin - 0.75
    for i in range(8):
        j = (i + 1) % 8
        mx, mz = 0.5 * (outer_pts[i][0] + outer_pts[j][0]), 0.5 * (outer_pts[i][1] + outer_pts[j][1])
        nx, nz = mx - cx, mz - cz
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        gi = float(sc.fsb.hgt_at(0.5 * (outer_pts[i][0] + inner_pts[i][0]), 0.5 * (outer_pts[i][1] + inner_pts[i][1])))
        emit_quad_n(sc, [(outer_pts[i][0], y_t_skirt, outer_pts[i][1]), (outer_pts[j][0], y_t_skirt, outer_pts[j][1]),
                         (outer_pts[j][0], y_terr, outer_pts[j][1]), (outer_pts[i][0], y_terr, outer_pts[i][1])],
                    "stone_wall_de", (nx, 0.0, nz))
        emit_quad_n(sc, [(outer_pts[i][0], y_terr, outer_pts[i][1]), (outer_pts[j][0], y_terr, outer_pts[j][1]),
                         (inner_pts[j][0], y_terr + 0.02, inner_pts[j][1]), (inner_pts[i][0], y_terr + 0.02, inner_pts[i][1])],
                    "granite_de", (0.0, 1.0, 0.0))
    oct_prism(3.35, y_t_skirt, gy + 0.30, "stone_wall_de")
    oct_prism(2.85, gy + 0.30, gy + 0.62, "SandstoneBuffDE")
    # 8 columns
    y_col0 = gy + 0.62
    y_col1 = gy + 4.35
    for k in range(8):
        ang = 2 * math.pi * k / 8 + math.pi / 8
        px, pz = cx + 2.12 * math.cos(ang), cz + 2.12 * math.sin(ang)
        add_cylin(sc, px, pz, y_col0 - 0.05, y_col1, 0.23, "SandstonePaleDE", segs=10, cap_top=True)
        add_world_box(sc, px - 0.34, y_col1 - 0.20, pz - 0.34, px + 0.34, y_col1 + 0.02, pz + 0.34, "SandstoneBuffDE")
        add_world_box(sc, px - 0.32, y_col0 - 0.02, pz - 0.32, px + 0.32, y_col0 + 0.18, pz + 0.32, "SandstoneBuffDE")
    # Entablature, cornice, dome
    y_ent = gy + 4.37
    oct_prism(2.62, y_ent, y_ent + 0.52, "SandstoneBuffDE")
    oct_prism(2.88, y_ent + 0.52, y_ent + 0.74, "SandstonePaleDE")
    # Shallow octagonal dome
    y_d0 = y_ent + 0.74
    y_d1 = gy + 5.92
    pts_low = [(cx + 2.55 * math.cos(2 * math.pi * i / 8 + math.pi / 8),
                cz + 2.55 * math.sin(2 * math.pi * i / 8 + math.pi / 8)) for i in range(8)]
    pts_hi = [(cx + 0.95 * math.cos(2 * math.pi * i / 8 + math.pi / 8),
               cz + 0.95 * math.sin(2 * math.pi * i / 8 + math.pi / 8)) for i in range(8)]
    for i in range(8):
        j = (i + 1) % 8
        a, b = pts_low[i], pts_low[j]
        c, d = pts_hi[j], pts_hi[i]
        mx, mz = 0.25 * (a[0] + b[0] + c[0] + d[0]), 0.25 * (a[1] + b[1] + c[1] + d[1])
        nx, nz = mx - cx, mz - cz
        emit_quad_n(sc, [(a[0], y_d0, a[1]), (b[0], y_d0, b[1]), (c[0], y_d1, c[1]), (d[0], y_d1, d[1])],
                    "roof_metal_de", (nx * 0.6, 0.8, nz * 0.6))
    emit_quad_n(sc, [(p[0], y_d1, p[1]) for p in pts_hi], "roof_metal_de", (0.0, 1.0, 0.0))
    # Finial urn + spire
    add_cylin(sc, cx, cz, y_d1 - 0.08, y_d1 + 0.55, 0.16, "SandstoneBuffDE", segs=8, cap_top=True)
    add_cylin(sc, cx, cz, y_d1 + 0.55, y_d1 + 1.15, 0.035, "DarkMetalFrameDE", segs=6, cap_top=True)

    sc.register_collision_box(
        box_id="merkurtempel", kind="building", cx=cx, cz=cz,
        length=6.6, width=6.6, yaw_deg=0.0, base_y=y_base, height=(y_d1 + 1.15 - y_base),
        footprint_xz=[[cx - 3.3, cz - 3.3], [cx + 3.3, cz - 3.3], [cx + 3.3, cz + 3.3], [cx - 3.3, cz + 3.3]],
    )
    return [(cx - 3.4, cx + 3.4, cz - 3.4, cz + 3.4)]


# ---------------------------------------------------------------------------
# Sub-block builders
# ---------------------------------------------------------------------------

def _curb_grade_runs(sc, roads, box, max_grade=0.025, min_len=10.0, limit=3):
    runs = _road_edge_runs(sc, roads, box, max_grade=max_grade, min_len=min_len)
    runs.sort(key=lambda rr: -sum(math.hypot(rr[i + 1][0] - rr[i][0], rr[i + 1][1] - rr[i][1]) for i in range(len(rr) - 1)))
    return runs[:limit]


def build_block(block_id, block_name, block_kind, anchor_xz, radius, domain_box, bld_list, gt, seed):
    sc = MapScene(name=block_id, tiles=gt["sector"]["tiles"], anchor_xz=anchor_xz, radius=radius)
    if block_kind in ("daspel_west", "daspel_east"):
        # Audit Gate 6a uses cell_size=8.0 FSB sampler; widen ROI to full sector and force 8m cell grid
        # so every curb/curb-skirt/prop obeys the exact same conservative GM_ASPHALT grid!
        minx = min(anchor_xz[0] - radius, domain_box[0])
        maxx = max(anchor_xz[0] + radius, domain_box[1])
        minz = min(anchor_xz[1] - radius, domain_box[2])
        maxz = max(anchor_xz[1] + radius, domain_box[3])
        sc.fsb = type(sc.fsb)(gt["sector"]["tiles"], anchor_x=anchor_xz[0], anchor_z=anchor_xz[1],
                              roi=(minx, maxx, minz, maxz), cell_size=8.0)
        sc.anchor_y = float(sc.fsb.hgt_at(sc.anchor_x, sc.anchor_z))
    register_extra_mats(sc)
    bld_boxes = []
    built = 0

    def _keep_boxes(bh_or_boxes):
        if bh_or_boxes is None:
            return
        if isinstance(bh_or_boxes, list):
            bld_boxes.extend(bh_or_boxes)
        else:
            fp = bh_or_boxes.footprint
            xs = [float(p[0]) for p in fp]
            zs = [float(p[1]) for p in fp]
            bld_boxes.append((min(xs), max(xs), min(zs), max(zs)))

    # ---- Bespoke landmarks first ----
    if block_kind == "marstall_palace":
        for bh in build_marstall(sc):
            _keep_boxes(bh); built += 1
        _keep_boxes(build_kavalierhaus(sc)); built += 1
        build_marstall_court_centerpiece(sc)
    elif block_kind == "gewaechshaus":
        build_grosses_gewaechshaus(sc); built += 2
        build_anzuchtgaertnerei(sc); built += 2
        bld_boxes.extend([(855.5, 935.9, -7142.4, -7123.3), (817.5, 872.5, -7282.8, -7245.6)])
    elif block_kind == "hotel":
        build_hotel_bespoke(sc); built += 1
        bld_boxes.extend([(961.5, 1050.5, -7272.7, -7204.5)])
    elif block_kind == "forest":
        _keep_boxes(build_aquaedukt(sc)); built += 1
        _keep_boxes(build_merkurtempel(sc)); built += 1

    # ---- Generic matched LoD2/OSM buildings ----
    for idx, b in enumerate(bld_list):
        nm = (b.get("name") or "").strip().lower()
        if block_kind == "marstall_palace" and ("marstall" in nm or "kavalierhaus" in nm):
            continue
        if block_kind == "gewaechshaus":
            continue  # both GT greenhouses rebuilt bespoke above (removes duplicate beige stock box!)
        if block_kind == "forest" and ("aquaedukt" in nm or "merkurtempel" in nm):
            continue
        if block_kind == "forest" and b.get("id") in (
                "Building_DEHE06180000t9VM", "Building_DEHE06180000t9VN", "Building_DEHE06180000t9VO"):
            continue  # rebuilt bespoke as the true extended Aquaedukt ruin arcade & tower (Cycle 5)
        if block_kind == "hotel" and b["id"] in ("Building_DEHE06180001bXVm", "Building_DEHE06180001xOGy"):
            continue  # duplicate footprint pair -> rebuilt bespoke above
        try:
            bh = build_lod2_building(sc, b, idx, block_kind)
            if bh is not None:
                built += 1
                _keep_boxes(bh)
            else:
                print(f"[skip] {block_kind} {b['id']} ctr=({b['cx']:.0f},{b['cz']:.0f}) area={b['area_m2']:.0f}", flush=True)
        except Exception as e:
            print(f"[warn] building {b['id']}: {e}", flush=True)

    # ---- Curbs + retaining walls ----
    max_chunks = {"marstall_palace": 26, "gewaechshaus": 8, "hotel": 24, "daspel_west": 18, "daspel_east": 18, "forest": 36}.get(block_kind, 20)
    curbs = _add_curbs(sc, gt["fsb"]["roads"], domain_box, max_chunks=max_chunks, max_grade=0.026, chunk_len=9.0)
    ret_walls = 0
    if block_kind in ("daspel_west", "daspel_east", "forest", "hotel", "marstall_palace"):
        ret_max = {"daspel_west": 11, "daspel_east": 11, "forest": 24, "hotel": 14, "marstall_palace": 14}.get(block_kind, 0)
        ret_walls += _add_retaining_walls(sc, gt["fsb"]["roads"], domain_box, bld_boxes, max_segs=ret_max)

    rng = random.Random(seed)
    placed_trees = []

    if block_kind == "marstall_palace":
        # Grand Marstall inner courtyard parterre framing the Cycle 4 radial plaza & courtyard fountain:
        # clipped privet hedges form a formal 19x19 m quadrangle with axial openings N/S/E/W.
        court_hedges = [
            [(902.5, -7242.5), (902.5, -7235.3)],
            [(902.5, -7230.7), (902.5, -7223.5)],
            [(921.5, -7242.5), (921.5, -7235.3)],
            [(921.5, -7230.7), (921.5, -7223.5)],
            [(902.5, -7242.5), (909.9, -7242.5)],
            [(914.1, -7242.5), (921.5, -7242.5)],
            [(902.5, -7223.5), (909.9, -7223.5)],
            [(914.1, -7223.5), (921.5, -7223.5)],
            [(897.2, -7221.0), (897.2, -7227.5)],
        ]
        for hi, pts in enumerate(court_hedges):
            if all(_safe_pt(sc, p[0], p[1], 1.55) for p in pts):
                try:
                    sc.add_hedge(pts, height=1.02, width=0.78, style="privet_trimmed", seed=512 + hi)
                except Exception:
                    pass
        # Courtyard corner planters & four inward-facing benches on the formal plaza perimeter
        for (fx, fz, kind) in (
            (896.5, -7219.5, "planter"), (923.5, -7219.5, "planter"),
            (897.5, -7241.0, "planter"), (923.5, -7241.0, "planter"),
            (912.0, -7241.25, "bench_s"),
            (912.0, -7224.75, "bench_n"),
            (903.75, -7233.0, "bench_w"),
            (920.25, -7233.0, "bench_e"),
        ):
            if _safe_pt(sc, fx, fz, 1.25):
                try:
                    by = float(footprint_min_ground_y(sc.fsb, fx, fz, footprint_r=0.95)) - 0.04
                    if kind == "planter":
                        furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=30.0, with_shrub=True, base_y=by)
                    else:
                        # Benches face inward toward the courtyard fountain
                        byaw = {"bench_s": 180.0, "bench_n": 0.0, "bench_w": 270.0, "bench_e": 90.0}[kind]
                        add_park_bench_lite(sc, fx, fz, yaw_deg=byaw, length=1.8, base_y=by)
                except Exception:
                    pass
        user_props = [
            (872.0, -7218.0), (858.0, -7212.0), (884.0, -7202.0), (896.0, -7238.0),
            (918.0, -7226.0), (926.0, -7196.0), (860.0, -7274.0), (892.0, -7284.0),
        ]
        for i, (px, pz) in enumerate(user_props):
            if _safe_pt(sc, px, pz, 1.6):
                try:
                    if i % 2 == 0:
                        add_park_bench_lite(sc, px, pz, yaw_deg=float((i * 43) % 180), length=1.8)
                    else:
                        furniture_de.add_stvo_bollard(sc, (px, pz), yaw=0.0, style="drop_post")
                except Exception:
                    pass
        hedges = [
            [(864.0, -7212.0), (880.0, -7214.0)],
            [(858.0, -7286.0), (880.0, -7288.0)],
        ]
        for hi, pts in enumerate(hedges):
            # Split hedge polyline into strictly off-asphalt contiguous sub-runs
            sub = []
            cur = []
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                nseg = max(2, int(math.ceil(L / 1.0)))
                for k in range(nseg + 1):
                    t = k / float(nseg)
                    px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    if _safe_pt(sc, px, pz, 1.75):
                        cur.append((px, pz))
                    else:
                        if len(cur) >= 2 and math.hypot(cur[-1][0] - cur[0][0], cur[-1][1] - cur[0][1]) >= 2.0:
                            sub.append(list(cur))
                        cur = []
            if len(cur) >= 2 and math.hypot(cur[-1][0] - cur[0][0], cur[-1][1] - cur[0][1]) >= 2.0:
                sub.append(list(cur))
            for si, seg_h in enumerate(sub):
                try:
                    sc.add_hedge(seg_h, height=1.12, width=0.82, style="privet_trimmed", seed=110 + hi * 5 + si)
                except Exception:
                    pass
        # Kavalierhaus terrace planter box & garden bench
        for (fx, fz, kind) in ((852.0, -7200.5, "planter"), (852.2, -7206.5, "bench")):
            if _safe_pt(sc, fx, fz, 1.2):
                try:
                    by = float(footprint_min_ground_y(sc.fsb, fx, fz, footprint_r=1.0)) - 0.04
                    if kind == "planter":
                        furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=15.0, with_shrub=True, base_y=by)
                    else:
                        add_park_bench_lite(sc, fx, fz, yaw_deg=180.0, length=1.8, base_y=by)
                except Exception:
                    pass
        # Street lamps along verified safe flat lane points
        for run in _curb_grade_runs(sc, gt["fsb"]["roads"], domain_box, max_grade=0.03, min_len=10.0, limit=1):
            if all(_safe_pt(sc, p[0], p[1], 1.1) for p in run):
                try:
                    sc.add_lamp_row(run, spacing=24.0, style="de_galv_led", height=7.6)
                except Exception:
                    pass
        cands = [
            (866.0, -7230.0), (878.0, -7198.0), (890.0, -7210.0), (902.0, -7256.0),
            (926.0, -7188.5), (930.0, -7206.0), (928.0, -7238.0), (852.0, -7260.0),
            (868.0, -7290.0), (898.0, -7290.0), (906.0, -7280.0), (844.0, -7212.0),
            (820.0, -7200.0), (848.0, -7202.0), (940.0, -7262.0), (948.0, -7236.0),
            (926.0, -7362.0), (906.0, -7358.0), (862.0, -7320.0), (872.0, -7180.0),
            (890.0, -7176.0), (912.0, -7176.0), (928.0, -7178.0), (856.0, -7240.0),
            (878.0, -7236.0), (894.0, -7270.0), (900.0, -7252.0), (916.0, -7260.0),
        ]
        sp_cycle = ["linden", "oak", "linden", "birch", "oak", "linden"]
        for i, (tx, tz) in enumerate(cands):
            _safe_tree(sc, tx, tz, sp_cycle[i % len(sp_cycle)], round(rng.uniform(0.95, 1.28), 2),
                       float((i * 67) % 360), bld_boxes, placed_trees, pad=3.4, sep=6.8)

    elif block_kind == "gewaechshaus":
        # Courtyard-lining clipped beech/privet hedges & hex planters framing Grosses Gewaechshaus forecourt & Anzucht
        # Cycle 5: north/rear clipped privet runs only (south forecourt now uses crisp clipped low
        # boxwood parterre borders built in build_grosses_gewaechshaus).
        gh_hedges = [
            [(865.5, -7144.5), (881.5, -7144.5)],
            [(909.0, -7144.5), (925.5, -7144.5)],
        ]
        for hi, pts in enumerate(gh_hedges):
            if all(_safe_pt(sc, p[0], p[1], 1.42) for p in pts):
                try:
                    sc.add_hedge(pts, height=1.08, width=0.82, style="privet_trimmed", seed=620 + hi)
                except Exception:
                    pass
        # Hex planters & terraced beds along forecourt/courtyard margins + Anzucht front yard
        gh_planters = [
            (884.0, -7143.8), (906.5, -7143.8), (866.0, -7129.0), (926.0, -7129.0),
            (815.0, -7244.0), (875.0, -7256.0), (860.0, -7284.0), (845.0, -7286.0),
            (861.2, -7114.6), (929.8, -7114.6), (938.0, -7133.0),
        ]
        for (fx, fz) in gh_planters:
            if _safe_pt(sc, fx, fz, 1.15):
                try:
                    by = float(footprint_min_ground_y(sc.fsb, fx, fz, footprint_r=0.95)) - 0.04
                    furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=30.0, with_shrub=True, base_y=by)
                except Exception:
                    pass
        # Low terraced planter bed beside Anzucht forecourt
        if _safe_pt(sc, 872.0, -7245.5, 1.4):
            try:
                add_terraced_planter(sc, 872.0, -7245.5, yaw_deg=0.0, length=3.4, width=1.4, wall_h=0.50, seed=631)
            except Exception:
                pass
        cands = [
            (842.0, -7134.0), (948.0, -7130.0), (942.0, -7148.0), (868.0, -7150.0),
            (832.0, -7136.0), (952.0, -7112.0), (950.0, -7160.0), (800.0, -7240.0),
            (806.0, -7288.0), (880.0, -7292.0), (866.0, -7238.0), (812.0, -7200.0),
        ]
        sp_cycle = ["linden", "oak", "linden", "birch"]
        for i, (tx, tz) in enumerate(cands):
            _safe_tree(sc, tx, tz, sp_cycle[i % len(sp_cycle)], round(rng.uniform(0.95, 1.25), 2),
                       float((i * 61) % 360), bld_boxes, placed_trees, pad=3.2, sep=7.0)
        # Park benches: rear courtyard pair + two sunny forecourt benches facing the glass palace
        for (bx, bz, yaw) in ((873.5, -7142.2, 180.0), (917.5, -7142.2, 180.0),
                              (868.5, -7119.68, 0.0), (923.0, -7119.68, 0.0)):
            if _safe_pt(sc, bx, bz, 0.8):
                try:
                    add_park_bench_lite(sc, bx, bz, yaw_deg=yaw, length=1.8)
                except Exception:
                    pass

    elif block_kind == "hotel":
        hedges = [
            [(979.0, -7198.0), (991.0, -7198.0)],
            [(986.0, -7200.0), (998.0, -7200.0)],
            [(1052.0, -7228.0), (1052.0, -7242.0)],
            [(956.0, -7228.0), (956.0, -7242.0)],
        ]
        for hi, pts in enumerate(hedges):
            if all(_safe_pt(sc, p[0], p[1], 1.45) for p in pts):
                try:
                    sc.add_hedge(pts, height=1.14, width=0.82, style="privet_trimmed", seed=130 + hi)
                except Exception:
                    pass
        # Courtyard planters around Schlosshotel portico forecourt & gardens
        for (fx, fz) in ((978.0, -7196.0), (988.0, -7196.0), (1020.0, -7196.0),
                         (962.0, -7212.0), (1050.0, -7212.0)):
            if _safe_pt(sc, fx, fz, 1.15):
                try:
                    by = float(footprint_min_ground_y(sc.fsb, fx, fz, footprint_r=0.95)) - 0.04
                    furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=30.0, with_shrub=True, base_y=by)
                except Exception:
                    pass
        for sp in gt["fsb"].get("stops", {}).get("poles", []):
            sx, sz = float(sp["x"]), float(sp["z"])
            if _safe_pt(sc, sx + 1.8, sz, 1.5):
                try:
                    furniture_de.add_nvv_stop_pylon(sc, (sx + 1.8, sz), yaw=0.0)
                except Exception:
                    pass
        if _safe_pt(sc, 984.0, -7156.0, 2.5):
            try:
                sc.add_bus_shelter((984.0, -7156.0), yaw=0.2, bays=2, style="de_glass_dark")
            except Exception:
                pass
        benches = [
            (962.0, -7202.0), (988.0, -7202.0), (1040.0, -7204.0), (1040.0, -7220.0),
            (956.0, -7274.0), (1002.0, -7278.0), (1040.0, -7280.0), (960.0, -7268.0),
            (1018.0, -7328.0), (1060.0, -7200.0), (1070.0, -7215.0), (1048.0, -7298.0),
        ]
        for i, (bx, bz) in enumerate(benches):
            if _safe_pt(sc, bx, bz, 1.5):
                try:
                    add_park_bench_lite(sc, bx, bz, yaw_deg=float((i * 47) % 180), length=1.8)
                except Exception:
                    pass
        for run in _curb_grade_runs(sc, gt["fsb"]["roads"], domain_box, max_grade=0.03, min_len=10.0, limit=2):
            if all(_safe_pt(sc, p[0], p[1], 1.1) for p in run):
                try:
                    sc.add_lamp_row(run, spacing=24.0, style="de_galv_led", height=7.6)
                except Exception:
                    pass
        cands = [
            (958.0, -7200.0), (952.0, -7240.0), (954.0, -7288.0), (982.0, -7264.0),
            (1010.0, -7294.0), (1036.0, -7306.0), (1046.0, -7286.0), (1058.0, -7240.0),
            (1064.0, -7208.0), (1030.0, -7198.0), (1000.0, -7192.0), (974.0, -7190.0),
            (962.0, -7180.0), (1002.0, -7182.0), (1040.0, -7186.0), (1072.0, -7182.0),
            (1076.0, -7236.0), (1064.0, -7276.0), (1026.0, -7340.0), (994.0, -7358.0),
            (964.0, -7344.0), (942.0, -7322.0), (946.0, -7368.0), (1006.0, -7386.0),
            (1044.0, -7368.0), (1074.0, -7332.0), (1094.0, -7236.0), (1102.0, -7186.0),
            (1128.0, -7228.0), (1146.0, -7262.0), (1154.0, -7302.0), (1126.0, -7332.0),
            (1104.0, -7352.0), (1014.0, -7424.0), (966.0, -7420.0), (1068.0, -7424.0),
            (1132.0, -7402.0), (1172.0, -7372.0), (1202.0, -7388.0), (1136.0, -7166.0),
            (1152.0, -7186.0), (1166.0, -7248.0), (1190.0, -7300.0), (1032.0, -7422.0),
            (986.0, -7440.0), (1086.0, -7442.0), (1146.0, -7438.0), (950.0, -7400.0),
            (1092.0, -7292.0), (1116.0, -7240.0), (1178.0, -7262.0), (1054.0, -7392.0),
            (996.0, -7392.0), (1164.0, -7312.0), (1182.0, -7342.0), (1066.0, -7300.0),
            (1120.0, -7370.0), (966.0, -7372.0), (960.0, -7404.0), (1010.0, -7458.0),
            (1060.0, -7462.0), (1110.0, -7464.0), (1158.0, -7456.0), (1206.0, -7450.0),
            (938.0, -7392.0), (958.0, -7358.0), (1038.0, -7332.0), (982.0, -7328.0),
            (1014.0, -7316.0), (1058.0, -7322.0), (972.0, -7312.0), (1034.0, -7192.0),
        ]
        sp_cycle = ["linden", "oak", "linden", "birch", "oak", "linden"]
        for i, (tx, tz) in enumerate(cands):
            _safe_tree(sc, tx, tz, sp_cycle[i % len(sp_cycle)], round(rng.uniform(0.95, 1.30), 2),
                       float((i * 67) % 360), bld_boxes, placed_trees, pad=3.2, sep=6.8)

    elif block_kind in ("daspel_west", "daspel_east"):
        is_west = (block_kind == "daspel_west")
        if is_west:
            hedges = [
                [(1142.0, -7774.0), (1142.0, -7788.0)],
                [(1168.0, -7764.0), (1190.0, -7754.0)],
                [(1196.0, -7714.0), (1214.0, -7706.0)],
                [(1228.0, -7830.0), (1248.0, -7822.0)],
                [(1196.0, -7644.0), (1218.0, -7638.0)],
                [(1262.0, -7662.0), (1278.0, -7648.0)],
                [(1244.0, -7618.0), (1262.0, -7614.0)],
                [(1220.0, -7680.0), (1238.0, -7674.0)],
                [(1152.0, -7744.0), (1170.0, -7738.0)],
            ]
            # Terraced stone planter boxes along steep-to-flat Daspel West lanes
            terraced = [
                (1146.3, -7800.5, 332.0, 3.2, 1.4),
                (1199.5, -7681.7, 263.0, 3.0, 1.35),
                (1303.9, -7876.9, 8.0, 3.2, 1.4),
                (1201.3, -8162.4, 195.0, 3.0, 1.35),
                (1272.8, -8169.0, 180.0, 3.0, 1.35),
                (1226.8, -8106.9, 171.0, 3.0, 1.35),
                (1162.6, -8081.5, 252.0, 3.0, 1.35),
                (1263.3, -7860.9, 330.0, 3.0, 1.35),
            ]
            signs = [
                (1143.3, -7806.0, 335.0, "Nussallee"),
                (1200.5, -8161.3, 185.0, "Schanzenstrasse"),
                (1226.8, -8106.9, 160.0, "Fritz-Follmann-Pfad"),
                (1238.3, -7559.0, 318.0, "Hermann-Schafft-Weg"),
                # Cycle 4 additional enamel street-name signs at bends/branches
                (1221.8, -7845.5, -116.4, "Nussallee"),
                (1155.2, -7706.5, 154.4, "Hermann-Schafft-Weg"),
                (1104.4, -7790.2, -115.4, "Schanzenstrasse"),
            ]
            gates = [
                (1153.6, -8181.9, -63.0, "plaster_cream_de", "FurnDE_Timber"),
                (1274.0, -7690.9, -6.0, "plaster_warm_de", "DarkMetalFrameDE"),
                (1193.6, -7823.5, 63.6, "plaster_cream_de", "FurnDE_Timber"),
            ]
            # Cycle 6: clipped low privet hedge runs flanking the W1 Hermann-Schafft-Weg garden gate
            # along the lane-edge fence line for residential enclosure (clear of gate, sign & road).
            w1_hedges = [
                [(1262.4, -7689.7), (1267.1, -7690.2), (1272.1, -7690.7)],
                [(1278.3, -7691.35), (1281.8, -7691.72), (1285.6, -7692.12)],
            ]
            # Low sloped transition wing walls blending steep retaining walls into flat curb runs
            transitions = [
                ((1121.5, -7792.5), (1114.0, -7786.5), 0.85, 0.16),
                ((1143.5, -7803.8), (1150.5, -7807.8), 0.16, 0.80),
                ((1220.0, -8109.5), (1229.5, -8105.3), 0.78, 0.16),
                ((1274.5, -8167.8), (1282.0, -8167.1), 0.16, 0.78),
                ((1299.5, -7875.5), (1306.0, -7877.8), 0.78, 0.16),
                ((1197.5, -7681.0), (1204.0, -7682.2), 0.16, 0.78),
            ]
            props = [
                (1140.0, -7798.0), (1178.0, -7688.0), (1210.0, -7662.0), (1244.0, -7826.0),
                (1302.0, -7880.0), (1166.0, -7734.0), (1108.0, -7648.0), (1240.0, -7748.0),
                (1198.0, -7700.0),
            ]
            extra_planters = [(1216.0, -7648.0), (1296.0, -7750.0), (1252.0, -7614.0)]
            bench_spots = [(1234.0, -7654.0), (1186.0, -7766.0)]
            tree_count = 55
            tx_lo, tx_hi = 1095.0, 1299.0
        else:
            hedges = [
                [(1298.0, -7700.0), (1318.0, -7694.0)],
                [(1330.0, -7720.0), (1352.0, -7712.0)],
                [(1364.0, -7660.0), (1386.0, -7654.0)],
                [(1326.0, -7608.0), (1346.0, -7602.0)],
                [(1404.0, -7642.0), (1422.0, -7636.0)],
                [(1368.0, -7846.0), (1390.0, -7840.0)],
            ]
            terraced = [
                (1357.3, -7901.5, 8.0, 3.2, 1.4),
                (1466.7, -7919.2, 10.0, 3.0, 1.35),
                (1367.7, -7700.8, 258.0, 3.0, 1.35),
                (1392.2, -8154.0, 185.0, 3.0, 1.35),
                (1338.5, -8166.6, 180.0, 3.0, 1.35),
                (1464.6, -8140.5, 175.0, 3.0, 1.35),
                (1326.0, -7634.0, 270.0, 3.0, 1.35),
            ]
            signs = [
                (1309.0, -7372.5, 325.0, "Hermann-Schafft-Weg"),
                (1392.8, -7181.3, 288.0, "Hermann-Schafft-Weg"),
                (1358.5, -7232.3, 357.0, "Hermann-Schafft-Weg"),
                (1391.3, -8150.4, 185.0, "Schanzenstrasse"),
                (1442.0, -8048.0, 280.0, "Fritz-Follmann-Pfad"),
                (1352.0, -7650.0, 260.0, "Nussallee"),
                # Cycle 4 additional enamel street-name signs at bends/branches
                (1317.3, -7883.7, 65.4, "Nussallee"),
                (1411.6, -7911.9, 82.0, "Schanzenstrasse"),
                (1477.9, -7234.0, -124.9, "Fritz-Follmann-Pfad"),
            ]
            w1_hedges = []
            gates = [
                (1383.9, -7918.2, -101.4, "plaster_cream_de", "DarkMetalFrameDE"),
                (1476.5, -7917.8, 95.3, "plaster_warm_de", "FurnDE_Timber"),
                (1376.4, -8158.2, -76.7, "plaster_cream_de", "FurnDE_Timber"),
            ]
            transitions = [
                ((1369.0, -7698.5), (1362.0, -7697.2), 0.80, 0.16),
                ((1355.0, -7899.5), (1348.5, -7897.0), 0.16, 0.80),
                ((1391.0, -8150.5), (1398.5, -8149.5), 0.16, 0.80),
                ((1338.0, -8166.0), (1331.0, -8166.8), 0.80, 0.16),
            ]
            props = [
                (1346.0, -7938.0), (1336.0, -7822.0), (1384.0, -7684.0),
                (1412.0, -7646.0), (1262.0, -7602.0), (1326.0, -7634.0),
            ]
            extra_planters = [(1328.0, -7634.0), (1372.0, -7680.0)]
            bench_spots = [(1318.0, -7688.0), (1352.0, -7716.0), (1406.0, -7654.0)]
            tree_count = 55
            tx_lo, tx_hi = 1300.0, 1475.0

        for hi, pts in enumerate(hedges):
            safe = [p for p in pts if _safe_pt(sc, p[0], p[1], 1.4)]
            if len(safe) >= 2:
                try:
                    sc.add_hedge(safe, height=1.35, width=1.0, style="beech_natural", seed=200 + hi + (50 if not is_west else 0))
                except Exception as e:
                    print(f"[warn] daspel hedge: {e}", flush=True)
        # Cycle 6: crisply trimmed low privet garden hedges flanking the W1 gate
        for whi, hpts in enumerate(w1_hedges):
            if all(_safe_pt(sc, p[0], p[1], 1.4) for p in hpts):
                try:
                    sc.add_hedge(hpts, height=1.12, width=0.82, style="privet_trimmed", seed=960 + whi)
                except Exception as e:
                    print(f"[warn] daspel W1 hedge: {e}", flush=True)

        # Terraced stone planter boxes (grounded, buried skirt, alpha-MASK shrubs)
        for ti, (tx, tz, tyaw, tlen, twid) in enumerate(terraced):
            if _safe_pt(sc, tx, tz, 1.45):
                try:
                    add_terraced_planter(sc, tx, tz, yaw_deg=tyaw, length=tlen, width=twid,
                                         wall_h=0.50, upper=(ti % 2 == 0), seed=720 + ti + (40 if not is_west else 0))
                except Exception as e:
                    print(f"[warn] terraced planter: {e}", flush=True)

        # Residential street-name enamel signs at Daspel switchbacks & entries
        for si, (sx, sz, syaw, stext) in enumerate(signs):
            if _safe_pt(sc, sx, sz, 1.35):
                try:
                    add_street_name_sign(sc, sx, sz, yaw_deg=syaw, text=stext, height=2.65)
                except Exception as e:
                    print(f"[warn] street sign: {e}", flush=True)

        # Cycle 5: bespoke legible enamel street-name sign right beside the W1 masonry garden gate
        if is_west and _safe_pt(sc, 1276.6, -7691.3, 1.35):
            try:
                add_street_name_sign(sc, 1276.6, -7691.3, yaw_deg=16.0, text="Hermann-Schafft-Weg",
                                     height=2.65, plate_h=0.46, mat_override="StreetNameSignDE")
            except Exception as e:
                print(f"[warn] daspel W1 hero sign: {e}", flush=True)

        # Cycle 4 residential garden gates at hillside yard/lane branches
        for gi, (gx, gz, gyaw, gpost, ggatemat) in enumerate(gates):
            rad_g = math.radians(gyaw)
            gux, guz = math.cos(rad_g), math.sin(rad_g)
            gvx, gvz = -guz, gux
            gpts = [(gx + gux * a + gvx * c, gz + guz * a + gvz * c)
                    for a in (-0.92, -0.45, 0.0, 0.45, 0.92) for c in (-0.30, 0.0, 0.30)]
            if all(_safe_pt(sc, p[0], p[1], 0.1) for p in gpts) and _safe_pt(sc, gx, gz, 1.0):
                try:
                    add_garden_gate(sc, gx, gz, yaw_deg=gyaw, width=1.42, height=1.22,
                                    post_mat=gpost, gate_mat=ggatemat)
                except Exception as e:
                    print(f"[warn] garden gate: {e}", flush=True)

        # Sloped transition wing walls blending retaining walls into curb level
        for (pa, pb, h0, h1) in transitions:
            if _safe_pt(sc, pa[0], pa[1], 0.55) and _safe_pt(sc, pb[0], pb[1], 0.55) and _safe_pt(sc, 0.5*(pa[0]+pb[0]), 0.5*(pa[1]+pb[1]), 0.55):
                try:
                    add_sloped_transition_wall(sc, pa, pb, h0=h0, h1=h1, width=0.42)
                except Exception as e:
                    print(f"[warn] transition wall: {e}", flush=True)

        # Street furniture along hillside lanes
        for i, (px, pz) in enumerate(props):
            if _safe_pt(sc, px, pz, 1.25):
                try:
                    if i % 3 == 0:
                        add_grounded_stvo_sign(sc, (px, pz), float((i * 45 + (90 if not is_west else 0)) % 360), code="Z274-30", height=2.2)
                    elif i % 3 == 1:
                        by = float(footprint_min_ground_y(sc.fsb, px, pz, footprint_r=0.95)) - 0.04
                        furniture_de.add_stvo_bollard(sc, (px, pz), yaw=0.0, style="drop_post", base_y=by)
                    else:
                        add_park_bench_lite(sc, px, pz, yaw_deg=float((i * 37) % 180), length=1.8)
                except Exception:
                    pass
        for (fx, fz) in extra_planters:
            if _safe_pt(sc, fx, fz, 1.15):
                try:
                    by = float(footprint_min_ground_y(sc.fsb, fx, fz, footprint_r=1.0)) - 0.04
                    furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=30.0, with_shrub=True, base_y=by)
                except Exception:
                    pass
        for (fx, fz) in bench_spots:
            if _safe_pt(sc, fx, fz, 1.15):
                try:
                    add_park_bench_lite(sc, fx, fz, yaw_deg=float((fx * 13) % 180), length=1.8)
                except Exception:
                    pass

        # Street lamps along verified safe Daspel road runs
        for run in _curb_grade_runs(sc, gt["fsb"]["roads"], domain_box, max_grade=0.045, min_len=10.0, limit=2):
            if all(_safe_pt(sc, p[0], p[1], 1.1) for p in run):
                try:
                    sc.add_lamp_row(run, spacing=26.0, style="de_galv_led", height=7.4)
                except Exception:
                    pass

        # Native orchard/street trees (55 per sub-block = 110 total)
        added = 0
        tries = 0
        sparse = ["linden", "oak", "birch", "conifer", "linden", "oak", "birch", "linden"]
        while added < tree_count and tries < 1800:
            tries += 1
            tx = rng.uniform(tx_lo, tx_hi)
            tz = rng.uniform(-8200.0, -7530.0)
            if _safe_tree(sc, tx, tz, sparse[added % len(sparse)], round(rng.uniform(0.82, 1.26), 2),
                          float((added * 59) % 360), bld_boxes, placed_trees, pad=3.6, sep=6.7):
                added += 1

    elif block_kind == "forest":
        hedges = [
            [(896.0, -7634.0), (912.0, -7628.0), (928.0, -7632.0)],
            [(938.0, -7656.0), (958.0, -7664.0)],
            [(764.0, -7716.0), (778.0, -7732.0)],
            [(528.0, -7768.0), (546.0, -7782.0)],
            [(472.0, -7106.0), (488.0, -7104.0)],
        ]
        for hi, pts in enumerate(hedges):
            safe = [p for p in pts if _safe_pt(sc, p[0], p[1], 1.5)]
            if len(safe) >= 2:
                try:
                    sc.add_hedge(safe, height=1.45, width=1.15, style="beech_natural", seed=300 + hi)
                except Exception as e:
                    print(f"[warn] forest hedge: {e}", flush=True)
        props = [
            (910.0, -7622.0), (948.0, -7702.0), (784.0, -7760.0), (538.0, -7830.0),
            (418.0, -7224.0), (396.0, -7234.0), (486.0, -7124.0), (524.0, -7124.0),
        ]
        for i, (px, pz) in enumerate(props):
            if _safe_pt(sc, px, pz, 1.8):
                try:
                    if i % 2 == 0:
                        add_grounded_stvo_sign(sc, (px, pz), float((i * 53) % 360), code="Z350", height=2.2)
                    else:
                        add_park_bench_lite(sc, px, pz, yaw_deg=float((i * 37) % 180), length=1.8)
                except Exception:
                    pass
        # Trailhead benches / markers near Aquaedukt & Merkurtempel clearings
        for (px, pz, yaw) in ((486.0, -7141.5, 128.0), (500.8, -7139.8, 310.0), (508.6, -7128.2, 255.0),
                              (401.5, -7227.8, 60.0), (416.5, -7227.0, 315.0)):
            if _safe_pt(sc, px, pz, 1.1):
                try:
                    add_park_bench_lite(sc, px, pz, yaw_deg=yaw, length=1.8)
                except Exception:
                    pass

        # Dense mixed-species Habichtswald native forest (400 trees, >= ~10 m, 0 GLB tris)
        added = 0
        tries = 0
        sp_weights = ["oak", "conifer", "birch", "linden", "oak", "conifer", "birch", "conifer", "oak", "linden"]
        while added < 400 and tries < 22000:
            tries += 1
            u = rng.random()
            if u < 0.72:
                tx = rng.uniform(210.0, 860.0)
                tz = rng.uniform(-8240.0, -7108.0)
            else:
                tx = rng.uniform(210.0, 1075.0)
                tz = rng.uniform(-8240.0, -7118.0)
            if 780.0 <= tx <= 1160.0 and -7480.0 <= tz <= -7100.0:
                continue
            if tx > 1040.0 and tz < -7440.0:
                continue
            # Keep woodland clearings open around Aquaedukt & Merkurtempel (Cycle 5: widened glade
            # for the extended SE-aligned ruin chain + unobstructed elevated hero camera corridors)
            if 464.0 <= tx <= 544.0 and -7174.0 <= tz <= -7102.0:
                continue
            if 394.0 <= tx <= 426.0 and -7247.0 <= tz <= -7214.0:
                continue
            if _safe_tree(sc, tx, tz, sp_weights[added % len(sp_weights)], round(rng.uniform(1.02, 1.52), 2),
                          float((added * 71) % 360), bld_boxes, placed_trees, pad=4.8, sep=6.7):
                added += 1
        print(f"  [forest] trees placed={added} in {tries} tries", flush=True)

    glb_path = os.path.join(LABEL_DIR, f"{block_id}.glb")
    man_path = os.path.join(EXPORT_DIR, f"{block_id}_manifest.json")
    ok, rep = export_scene(sc, glb_path, max_mib=2.20)
    print(f"[{block_id}] built={built}/{len(bld_list)} curbs={curbs} ret_walls={ret_walls} trees={len(sc.tree_instances)} ok={ok} size={rep['size_mib']:.2f} MiB", flush=True)
    return {"scene": sc, "id": block_id, "name": block_name, "glb": glb_path, "report": rep}


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    blds = gt["buildings"]

    def classify(b):
        nm = (b.get("name") or "").lower()
        bt = (b.get("building_type") or "").lower()
        bid = b["id"]
        x, z = b["cx"], b["cz"]
        if bid == "Building_DEHE06180001xOGy":
            return "skip_dup"
        if "gewaechshaus" in nm or "anzucht" in nm or bt == "greenhouse":
            return "gewaechshaus"
        if "marstall" in nm:
            return "marstall_raw"  # rebuilt bespoke
        if bid.startswith("way/9962330") and z < -7100.0:
            return "daspel_west" if x < 1300.0 else "daspel_east"
        if 1080.0 <= x <= 1500.0 and -8250.0 <= z < -7450.0:
            return "daspel_west" if x < 1300.0 else "daspel_east"
        if 740.0 <= x < 955.0 and z >= -7385.0:
            return "marstall_palace"
        if x >= 955.0 and x < 1220.0 and z >= -7450.0:
            return "hotel"
        return "forest"

    groups = {"marstall_palace": [], "gewaechshaus": [], "hotel": [], "daspel_west": [], "daspel_east": [],
              "forest": [], "marstall_raw": [], "skip_dup": []}
    for b in blds:
        groups[classify(b)].append(b)
    counts = {k: len(v) for k, v in groups.items() if k not in ("marstall_raw", "skip_dup")}
    print(f"KS-090 partition: {counts} (marstall_raw={len(groups['marstall_raw'])}, dup_skipped={len(groups['skip_dup'])})", flush=True)
    assert not groups["marstall_raw"] or len(groups["marstall_raw"]) == 1
    assert sum(len(v) for k, v in groups.items() if k not in ("marstall_raw", "skip_dup")) == len(blds) - 2, "partition mismatch"

    specs = [
        build_block(
            "ks090_marstall_palace", "KS-090 Marstall & Kavalierhaus Palace Ensemble", "marstall_palace",
            anchor_xz=(890.0, -7252.0), radius=165.0, domain_box=(800.0, 955.0, -7385.0, -7100.0),
            bld_list=groups["marstall_palace"], gt=gt, seed=9091,
        ),
        build_block(
            "ks090_gewaechshaus_anzucht", "KS-090 Grosses Gewaechshaus & Anzuchtgaertnerei", "gewaechshaus",
            anchor_xz=(870.0, -7195.0), radius=140.0, domain_box=(800.0, 955.0, -7300.0, -7100.0),
            bld_list=groups["gewaechshaus"], gt=gt, seed=9085,
        ),
        build_block(
            "ks090_hotel_ensemble", "KS-090 Schlosshotel & Bergpark Service Buildings", "hotel",
            anchor_xz=(1010.0, -7250.0), radius=235.0, domain_box=(955.0, 1210.0, -7450.0, -7100.0),
            bld_list=groups["hotel"], gt=gt, seed=9084,
        ),
        build_block(
            "ks090_daspel_west", "KS-090 Daspel Residential Hillside West", "daspel_west",
            anchor_xz=(1165.0, -7580.0), radius=700.0, domain_box=(1080.0, 1300.0, -8250.0, -7100.0),
            bld_list=groups["daspel_west"], gt=gt, seed=19091,
        ),
        build_block(
            "ks090_daspel_east", "KS-090 Daspel Residential Hillside East", "daspel_east",
            anchor_xz=(1370.0, -7530.0), radius=750.0, domain_box=(1300.0, 1500.0, -8250.0, -7100.0),
            bld_list=groups["daspel_east"], gt=gt, seed=19092,
        ),
        build_block(
            "ks090_habichtswald_foothills", "KS-090 Habichtswald East Forest & Ruins", "forest",
            anchor_xz=(540.0, -7650.0), radius=570.0, domain_box=(200.0, 1080.0, -8250.0, -7100.0),
            bld_list=groups["forest"], gt=gt, seed=59090,
        ),
    ]

    # Cycle 5: attach explicit disjoint masks (collision-derived masks + stock FSB building cover
    # masks, every box split to <= ~52 m so coverOf() never rasterizes gaps).  Needed so the stock
    # grey-rubble Marstall / Schlosshotel / Gewaechshaus walls are 100% hidden behind bespoke models.
    for spec in specs:
        rep = spec.get("report") or {}
        raw = []
        # Stock cover masks FIRST so they claim the full stock footprints; collision-derived masks
        # then fill the remaining (unclaimed) prop/planter footprints.
        for (mx0, mx1, mz0, mz1) in COVER_MASKS.get(spec["id"], []):
            raw.append({"minX": round(mx0, 2), "maxX": round(mx1, 2), "minZ": round(mz0, 2), "maxZ": round(mz1, 2)})
        for cb in (rep.get("collision_boxes") or []):
            if cb.get("kind") in ("building", "structure", "wall", None):
                cx = float(cb.get("cx", 0.0))
                cz = float(cb.get("cz", 0.0))
                fpxz = cb.get("footprint_xz") or []
                if fpxz:
                    xs = [float(p[0]) for p in fpxz]
                    zs = [float(p[1]) for p in fpxz]
                    bx0, bx1, bz0, bz1 = min(xs) - 0.5, max(xs) + 0.5, min(zs) - 0.5, max(zs) + 0.5
                else:
                    hx = max(float(cb.get("length", 6.0)), float(cb.get("width", 6.0))) * 0.52
                    bx0, bx1, bz0, bz1 = cx - hx, cx + hx, cz - hx, cz + hx
                # split any long axis > 52 m into two halves (keeps exact whole-box cover semantics)
                def _split_axis(a0, a1, lim=52.0):
                    if a1 - a0 <= lim:
                        return [(a0, a1)]
                    n = int(math.ceil((a1 - a0) / (lim - 2.0)))
                    st = (a1 - a0) / n
                    return [(a0 + i * st, a0 + (i + 1) * st) for i in range(n)]
                if (bx1 - bx0) >= (bz1 - bz0):
                    for (sx0, sx1) in _split_axis(bx0, bx1):
                        raw.append({"minX": round(sx0, 2), "maxX": round(sx1, 2), "minZ": round(bz0, 2), "maxZ": round(bz1, 2)})
                else:
                    for (sz0, sz1) in _split_axis(bz0, bz1):
                        raw.append({"minX": round(bx0, 2), "maxX": round(bx1, 2), "minZ": round(sz0, 2), "maxZ": round(sz1, 2)})
        spec["extra_masks"] = raw

    res = kbk.register_sector_scenes(
        SECTOR_ID, specs, supersedes=gt["sector"].get("existing_landmark_ids") or []
    )
    # Cycle 4: attach engine `clearTrees` suppression boxes so stock FSB ambient OSM trees do not
    # occlude hero facades/forecourts (Marstall inner court & wings, Grosses Gewaechshaus forecourt,
    # Aquaedukt NW glade extended ~3m, Merkurtempel clearing, Schlosshotel forecourt).
    try:
        lm_path = ksh.LANDMARKS_JSON
        with open(lm_path, "r", encoding="utf-8") as f:
            lm_data = json.load(f)
        ks_entries = [e for e in lm_data.get("buildings", []) if e.get("sectorId") == SECTOR_ID]
        clear_map = {
            "ks090_marstall_palace": [
                {"minX": 852.0, "maxX": 951.0, "minZ": -7262.0, "maxZ": -7185.0},  # Marstall court, wings & Kavalierhaus lawn
                {"minX": 946.0, "maxX": 955.0, "minZ": -7260.0, "maxZ": -7200.0},  # East wing gap
            ],
            "ks090_gewaechshaus_anzucht": [
                {"minX": 852.0, "maxX": 942.0, "minZ": -7164.0, "maxZ": -7123.0},  # Grosses Gewaechshaus forecourt & wings
                {"minX": 890.0, "maxX": 902.0, "minZ": -7176.0, "maxZ": -7123.0},  # Hero camera axial forecourt corridor
                {"minX": 854.0, "maxX": 938.0, "minZ": -7127.0, "maxZ": -7103.0},  # Cycle 5: sunny south forecourt & raised hero camera
            ],
            "ks090_hotel_ensemble": [
                {"minX": 958.0, "maxX": 1054.0, "minZ": -7276.0, "maxZ": -7200.0},  # Schlosshotel ensemble & portico court
                {"minX": 988.0, "maxX": 1024.0, "minZ": -7206.0, "maxZ": -7166.0},  # Portico hero forecourt + drone axis
                {"minX": 952.0, "maxX": 1074.0, "minZ": -7208.0, "maxZ": -7158.0},  # Cycle 5: clear right-edge trees & forecourt
            ],
            "ks090_habichtswald_foothills": [
                {"minX": 464.0, "maxX": 544.0, "minZ": -7174.0, "maxZ": -7102.0},  # Aquaedukt glade (widened Cycle 5) & hero corridors
                {"minX": 391.0, "maxX": 429.0, "minZ": -7250.0, "maxZ": -7211.0},  # Merkurtempel clearing
            ],
            "ks090_daspel_west": [
                {"minX": 1262.0, "maxX": 1292.0, "minZ": -7700.0, "maxZ": -7678.0},  # Daspel W1 gate + enamel street sign
            ],
            "ks090_daspel_east": [
                {"minX": 1372.0, "maxX": 1396.0, "minZ": -7928.0, "maxZ": -7908.0},  # Daspel E1 gate clearing
            ],
        }
        for e in ks_entries:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res2 = ksh.register_sector_entries(SECTOR_ID, ks_entries, supersedes=gt["sector"].get("existing_landmark_ids") or [])
        print("KS-090 clearTrees attached:", {k: len(v) for k, v in clear_map.items()},
              "total=", res2.get("total_buildings"), "sacred_tha=", res2.get("sacred_tha_intact"), flush=True)
    except Exception as e:
        print(f"[KS-090] clearTrees patch failed: {e}", flush=True)
    print("KS-090 registered entries:", len(res.get("entries", [])), flush=True)


if __name__ == "__main__":
    main()
