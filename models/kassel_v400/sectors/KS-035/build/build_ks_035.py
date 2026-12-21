#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-035 -- Schloss Schoenfeld / Botanischer Garten (Tier 2, Wehlheiden, Cycle 1 Builder)
Splits KS-035 [4650, 5300, -5450, -4850] into 5 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  1. ks035_garten_hero       : x < 4955, -5330 <= z < -5000  -- Botanischer Garten glasshouses (2501m2 range, Kakteenschauhaus,
                                 6 pavilions, Schulbiologiezentrum), formal beds, Seerosenbecken, service buildings
  2. ks035_sued_wehlheiden   : x < 4955, z < -5330            -- SW Wehlheiden residential blocks, south garden services
  3. ks035_schloss_hero      : x >= 4955, -5290 <= z < -4980  -- Bespoke Schloss Schoenfeld (H-plan, hipped slate roof, dormers,
                                 pediment, portico) + Schlossbrunnen fountain statue + park forecourt + NE apartment/Hochhaus blocks
  4. ks035_wehlheiden_ost    : x >= 4955, z < -5290            -- SE Wehlheiden residential perimeter blocks, Eberhard-Wildermuth-Strasse stop
  5. ks035_auefeld_seebuehne : x >= 4955, -4980 <= z < -4850  -- Seebuehne Park Schoenfeld amphitheater/lake stage + Vereinshaus allotments

All buildings matched to cleaned Hesse INSPIRE LoD2 footprints/height + OSM metadata and grounded on live FSB.
Strictly ASCII / English (zero Cyrillic).
"""
from __future__ import annotations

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
from mapkit.terrain_math import sample_ground_y, is_asphalt
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu

SECTOR_ID = "KS-035"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-035"
EXPORTS_DIR = SDIR + "/exports"
LANDMARK_OUT = ROOT + "/docs/game_assets/landmarks"
os.makedirs(EXPORTS_DIR, exist_ok=True)
os.makedirs(LANDMARK_OUT, exist_ok=True)

TILES = [(409, 389), (409, 390), (410, 389), (410, 390)]
SECTOR_BBOX = (4650.0, 5300.0, -5450.0, -4850.0)

BLOCKS = {
    "ks035_garten_hero": {
        "name": "KS-035 Botanischer Garten Glasshouses & Formal Beds",
        "anchor": (4802.0, -5165.0),
        "domain": (4650.5, 4954.5, -5329.5, -5000.5),
        "masks": [{"minX": 4651.0, "maxX": 4954.0, "minZ": -5329.0, "maxZ": -5001.0}],
        "radius": 420.0,
    },
    "ks035_sued_wehlheiden": {
        "name": "KS-035 Southwest Wehlheiden Residential Blocks",
        "anchor": (4802.0, -5390.0),
        "domain": (4650.5, 4954.5, -5449.5, -5330.5),
        "masks": [{"minX": 4651.0, "maxX": 4954.0, "minZ": -5449.0, "maxZ": -5331.0}],
        "radius": 420.0,
    },
    "ks035_schloss_hero": {
        "name": "KS-035 Schloss Schoenfeld Palace & Forecourt",
        "anchor": (5070.0, -5120.0),
        "domain": (4955.5, 5299.5, -5289.5, -4980.5),
        "masks": [{"minX": 4956.0, "maxX": 5299.0, "minZ": -5289.0, "maxZ": -4981.0}],
        "radius": 440.0,
    },
    "ks035_wehlheiden_ost": {
        "name": "KS-035 Southeast Wehlheiden Residential Quarter",
        "anchor": (5127.0, -5370.0),
        "domain": (4955.5, 5299.5, -5449.5, -5290.5),
        "masks": [{"minX": 4956.0, "maxX": 5299.0, "minZ": -5449.0, "maxZ": -5291.0}],
        "radius": 440.0,
    },
    "ks035_auefeld_seebuehne": {
        "name": "KS-035 Auefeld Park & Seebuehne Lake Stage",
        "anchor": (5127.0, -4915.0),
        "domain": (4955.5, 5299.5, -4979.5, -4850.5),
        "masks": [{"minX": 4956.0, "maxX": 5299.0, "minZ": -4979.0, "maxZ": -4851.0}],
        "radius": 420.0,
    },
}

FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE"]

# Right-sized heights for small SE Wehlheiden OSM way/* houses carrying 10.10-10.65m defaults
SMALL_HOUSE_HEIGHTS = {
    "way/155331245": 7.1, "way/155331249": 7.2, "way/160536447": 7.8,
    "way/160536452": 7.6, "way/160536455": 7.0, "way/160536456": 7.4,
    "way/257328841": 7.6, "way/257328842": 8.6, "way/257328843": 7.2,
    "way/257328849": 7.2, "way/257328854": 7.8, "way/257328855": 7.2,
    "way/257328860": 7.2, "way/257328869": 7.2, "way/257328916": 7.8,
    "way/1223261218": 7.4, "way/150821767": 8.4,
}

# Explicit architectural overrides by OSM id
HERO_OVERRIDES = {
    # Vereinshaus Kleingaertnerverein Schoenfeld (north allotments)
    "way/171866025": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=False),
    # Large East apartment/angled blocks
    "way/75574606": dict(wall="plaster_warm_de", roof="flat", roof_mat="roof_slate_de", win_style="casement_de", shop=None, balc=True),
    "way/147930245": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/1552794919": dict(wall="plaster_cream_de", roof="flat", roof_mat="FlatRoofGravelDE", win_style="casement_de", shop=None, balc=True),
    # Tall residential blocks around Bosestrasse
    "way/196974177": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/196974174": dict(wall="plaster_warm_de", roof="flat", roof_mat="FlatRoofGravelDE", win_style="ribbon", shop=None, balc=False),
    "way/196974170": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/196974171": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_slate_de", win_style="casement_de", shop=None, balc=True),
    "way/196974173": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/199890318": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/199890319": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/199890322": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_slate_de", win_style="casement_de", shop=None, balc=True),
    "way/257176769": dict(wall="plaster_cream_de", roof="hip", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/1223261219": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "Building_DEHE06180000ZaRI": dict(wall="plaster_cream_de", roof="flat", roof_mat="FlatRoofGravelDE", win_style="casement_de", shop=None, balc=True),
    "Building_DEHE06180000tnKO": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/150821776": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/150821782": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_slate_de", win_style="casement_de", shop=None, balc=True),
    "way/150821791": dict(wall="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    "way/150821792": dict(wall="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win_style="casement_de", shop=None, balc=True),
    # Greenhouse service / support buildings
    "Building_DEHE061800010j4z": dict(wall="plaster_cream_de", roof="hip", roof_mat="roof_slate_de", win_style="casement_de", shop=None, balc=False),  # Schulbiologiezentrum
    "Building_DEHE061800010j4x": dict(wall="brick_sand_de", roof="gable", roof_mat="roof_slate_de", win_style="casement_de", shop=None, balc=False),
    "Building_DEHE06180000toY7": dict(wall="brick_sand_de", roof="gable", roof_mat="roof_metal_de", win_style="ribbon", shop=None, balc=False),
}


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x1, z1 = float(pts[i][0]), float(pts[i][1])
        x2, z2 = float(pts[(i + 1) % len(pts)][0]), float(pts[(i + 1) % len(pts)][1])
        s += x1 * z2 - x2 * z1
    return 0.5 * s


def poly_centroid(pts):
    if len(pts) == 0:
        return 0.0, 0.0
    if len(pts) < 3 or abs(poly_signed_area(pts)) < 1e-4:
        return sum(float(p[0]) for p in pts) / len(pts), sum(float(p[1]) for p in pts) / len(pts)
    a2 = 0.0
    cx = 0.0
    cz = 0.0
    n = len(pts)
    for i in range(n):
        x1, z1 = float(pts[i][0]), float(pts[i][1])
        x2, z2 = float(pts[(i + 1) % n][0]), float(pts[(i + 1) % n][1])
        cr = x1 * z2 - x2 * z1
        a2 += cr
        cx += (x1 + x2) * cr
        cz += (z1 + z2) * cr
    if abs(a2) < 1e-6:
        return sum(float(p[0]) for p in pts) / n, sum(float(p[1]) for p in pts) / n
    return cx / (3.0 * a2), cz / (3.0 * a2)


def ensure_ccw(pts):
    # In world (X East, Z South), physical CCW has shoelace area < 0
    if poly_signed_area(pts) > 0.0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (float(p[0]) - cx) * factor, cz + (float(p[1]) - cz) * factor) for p in pts]


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=14, cap_top=True, cap_bottom=False):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(wx - ax, -(wz - az), y0 - ay, y1 - ay, radius, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_wall_quad(scene, p0, p1, y0, y1, mat):
    """Emit a vertical quad from world xz segment p0->p1 between y0..y1 with outward normal."""
    ux = float(p1[0]) - float(p0[0])
    uz = float(p1[1]) - float(p0[1])
    L = math.hypot(ux, uz)
    if L < 1e-3:
        return
    ux /= L
    uz /= L
    nx, nz = -uz, ux
    la = scene.to_local(float(p0[0]), y0, float(p0[1]))
    lb = scene.to_local(float(p1[0]), y0, float(p1[1]))
    lc = scene.to_local(float(p1[0]), y1, float(p1[1]))
    ld = scene.to_local(float(p0[0]), y1, float(p0[1]))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    onx, ony = nx, -nz
    if cnx * onx + cny * ony >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], mat)


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat, style="casement", y_ground_base=None):
    """Lightweight 3D proud-framed German window with glass, 3D frame, sill, mullion, and hidden grounded spine."""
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

    # Hidden vertical grounded spine welded to bottom-left corner inside wall so zero levitation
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
    # 3D outer frame strips
    fw = 0.085
    fd = 0.075
    quad(u0, u0 + fw, y0, y1, fd, frame_mat)
    quad(u1 - fw, u1, y0, y1, fd, frame_mat)
    quad(u0, u1, y1 - fw, y1, fd, frame_mat)
    quad(u0, u1, y0, y0 + fw, fd, frame_mat)
    # Center mullion
    if style != "simple":
        um = uc
        quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.045, "RedSteelDE")
        quad(u0 - 0.05, u1 + 0.05, y1, y1 + 0.18, fd + 0.03, "RedSteelDE")
    # Projecting sill
    quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.14, frame_mat)


def emit_face_uv_quad(scene, fr, u0, u1, y0, y1, out_d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    """Emit a vertical quad on face frame `fr` at depth `out_d` with explicit UV rect."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    def pt(u, y):
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)
    la, lb, lc, ld = pt(u0, y0), pt(u1, y0), pt(u1, y1), pt(u0, y1)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    onx, ony = nx, -nz
    if cnx * onx + cny * ony >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    u0_, v0_, u1_, v1_ = uv
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)


def emit_face_vol_box(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Emit a proud 3D box attached to face frame `fr` between depths d0..d1."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    def P(u, y, d):
        return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    # Outward front face
    p0, p1, p2, p3 = P(u0, y0, d1), P(u1, y0, d1), P(u1, y1, d1), P(u0, y1, d1)
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    onx, ony = nx, -nz
    if cnx * onx + cny * ony < 0.0:
        p0, p1, p2, p3 = p0, p3, p2, p1
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], mat,
                        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # Top, bottom, left, right
    t0, t1, t2, t3 = P(u0, y1, d0), P(u1, y1, d0), P(u1, y1, d1), P(u0, y1, d1)
    scene.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, force_up=True)
    b0, b1, b2, b3 = P(u0, y0, d0), P(u1, y0, d0), P(u1, y0, d1), P(u0, y0, d1)
    scene.mesh.add_quad_auto_uv(b0, b1, b2, b3, mat)
    l0, l1, l2, l3 = P(u0, y0, d0), P(u0, y0, d1), P(u0, y1, d1), P(u0, y1, d0)
    scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, mat)
    r0, r1, r2, r3 = P(u1, y0, d0), P(u1, y0, d1), P(u1, y1, d1), P(u1, y1, d0)
    scene.mesh.add_quad_auto_uv(r0, r1, r2, r3, mat)


def add_inset_roof_dormer(scene, fr, uc, eave_y, roof_h, short_span, wall_mat, roof_mat, frame_mat):
    """3D gabled dormer nestled into a pitched roof slope above the eave."""
    if roof_h < 1.45:
        return
    dw = min(1.45, max(1.05, short_span * 0.13))
    dh = min(1.10, roof_h * 0.46)
    y0 = eave_y + roof_h * 0.14
    d_back = -min(1.30, short_span * 0.17 + 0.35)
    d_front = 0.04
    # Dormer body + side cheeks
    emit_face_vol_box(scene, fr, uc - dw * 0.5, uc + dw * 0.5, y0, y0 + dh, d_back, d_front, wall_mat)
    # Dormer window glass + mullion + sill
    gw = dw * 0.32
    emit_face_uv_quad(scene, fr, uc - gw, uc + gw, y0 + 0.14, y0 + dh - 0.10, d_front + 0.018,
                      "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    add_wall_quad_shifted(scene, fr, uc - 0.035, uc + 0.035, y0 + 0.14, y0 + dh - 0.10, d_front + 0.032, frame_mat)
    add_wall_quad_shifted(scene, fr, uc - gw - 0.05, uc + gw + 0.05, y0 + 0.10, y0 + 0.15, d_front + 0.07, frame_mat)
    # Dormer little pitched-overhang roof cap
    emit_face_vol_box(scene, fr, uc - dw * 0.60, uc + dw * 0.60, y0 + dh, y0 + dh + 0.24, d_back, d_front + 0.20, roof_mat)


def add_face_awning(scene, fr, u0, u1, y_attach, proj=1.0, drop=0.24, mat="DarkMetalFrameDE"):
    """Projecting 3D sloped shop awning with front valance."""
    if u1 - u0 < 1.0:
        return
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    def pt(u, y, d):
        return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    p_in_l = pt(u0, y_attach, 0.04)
    p_in_r = pt(u1, y_attach, 0.04)
    p_out_l = pt(u0, y_attach - drop, proj)
    p_out_r = pt(u1, y_attach - drop, proj)
    scene.mesh.add_quad_auto_uv(p_in_l, p_in_r, p_out_r, p_out_l, mat)
    v_l = pt(u0, y_attach - drop - 0.20, proj)
    v_r = pt(u1, y_attach - drop - 0.20, proj)
    scene.mesh.add_quad_auto_uv(p_out_l, p_out_r, v_r, v_l, mat)
    # Side gusset triangles
    scene.mesh.add_face([scene.mesh.add_vert(*p_in_l), scene.mesh.add_vert(*p_out_l), scene.mesh.add_vert(*v_l)], mat)
    scene.mesh.add_face([scene.mesh.add_vert(*p_in_r), scene.mesh.add_vert(*v_r), scene.mesh.add_vert(*p_out_r)], mat)


def add_roof_clutter(scene, bld, seed=1, add_hvac=True, add_chimney=True, is_hall=False):
    rng = random.Random(seed)
    fp = bld.footprint
    fp_area = abs(poly_signed_area([(float(p[0]), float(p[1])) for p in fp]))
    cx, cz = poly_centroid([(float(p[0]), float(p[1])) for p in fp])
    y_top = bld.eave_y + (0.16 if bld.roof == "flat" else bld.roof_h * 0.55)
    if bld.roof == "flat" and add_hvac:
        n_units = 4 if is_hall else (2 if fp_area >= 500.0 else 1)
        for k in range(n_units):
            w = rng.uniform(3.0, 4.8) if is_hall else rng.uniform(1.8, 2.8)
            h = rng.uniform(1.0, 1.8)
            d = rng.uniform(2.4, 3.6) if is_hall else rng.uniform(1.8, 2.6)
            ox = (k - (n_units - 1) * 0.5) * (w + 2.6)
            oz = rng.uniform(-2.4, 2.4)
            add_world_box(scene, cx + ox - w * 0.5, bld.eave_y, cz + oz - d * 0.5,
                          cx + ox + w * 0.5, bld.eave_y + 0.16 + h, cz + oz + d * 0.5, "concrete_conc")
        # Cycle 4: rooftop stair bulkhead penthouse + perimeter parapet trim on flat-roof blocks
        fp_xs = [float(p[0]) for p in fp]
        fp_zs = [float(p[1]) for p in fp]
        bx0_, bx1_, bz0_, bz1_ = min(fp_xs), max(fp_xs), min(fp_zs), max(fp_zs)
        if (fp_area >= 220.0) and (bx1_ - bx0_) > 6.0 and (bz1_ - bz0_) > 6.0:
            # Perimeter parapet trim (4 thin slab strips around roof edge)
            ph = 0.34
            pt = 0.20
            add_world_box(scene, bx0_, bld.eave_y, bz0_, bx1_, bld.eave_y + ph, bz0_ + pt, "plaster_grey_de")
            add_world_box(scene, bx0_, bld.eave_y, bz1_ - pt, bx1_, bld.eave_y + ph, bz1_, "plaster_grey_de")
            add_world_box(scene, bx0_, bld.eave_y, bz0_, bx0_ + pt, bld.eave_y + ph, bz1_, "plaster_grey_de")
            add_world_box(scene, bx1_ - pt, bld.eave_y, bz0_, bx1_, bld.eave_y + ph, bz1_, "plaster_grey_de")
            # Rooftop stair access bulkhead / elevator penthouse
            sb_w, sb_d, sb_h = 3.4, 2.9, 2.35
            sx_ = bx0_ + min(sb_w * 0.5 + 1.6, (bx1_ - bx0_) * 0.24)
            sz_ = bz0_ + min(sb_d * 0.5 + 1.6, (bz1_ - bz0_) * 0.26)
            add_world_box(scene, sx_ - sb_w * 0.5, bld.eave_y, sz_ - sb_d * 0.5,
                          sx_ + sb_w * 0.5, bld.eave_y + sb_h, sz_ + sb_d * 0.5, "plaster_grey_de")
            add_world_box(scene, sx_ - sb_w * 0.5 - 0.14, bld.eave_y + sb_h, sz_ - sb_d * 0.5 - 0.14,
                          sx_ + sb_w * 0.5 + 0.14, bld.eave_y + sb_h + 0.18, sz_ + sb_d * 0.5 + 0.14, "concrete_conc")
            add_world_box(scene, sx_ - 0.48, bld.eave_y + 0.06, sz_ + sb_d * 0.5,
                          sx_ + 0.48, bld.eave_y + 2.08, sz_ + sb_d * 0.5 + 0.08, "DarkMetalFrameDE")
        # Cycle 12: residential flat-roof gravel/slate membrane cap over mapkit's default concrete deck (alternating 2 tones)
        if not is_hall:
            nE = len(fp)
            if nE >= 3:
                fr_list = [bld.faces[str(i)] for i in range(nE)]
                inset_c = 0.27
                inner_pts = []
                for i in range(nE):
                    fr = fr_list[i]
                    fprev = fr_list[(i - 1) % nE]
                    px, pz = fr["p0"]
                    inner_pts.append((px - fr["nx"] * inset_c - fprev["nx"] * inset_c,
                                      pz - fr["nz"] * inset_c - fprev["nz"] * inset_c))
                tris_cap = _ear_clip_triangles(inner_pts)
                if not tris_cap:
                    tris_cap = _ear_clip_triangles([(float(p[0]), float(p[1])) for p in fp])
                cap_mat = "FlatRoofGravelDE" if (seed % 3 != 0) else "FlatRoofGravelAltDE"
                y_cap = bld.eave_y + 0.182
                for (a_t, b_t, c_t) in tris_cap:
                    emit_tri_w(scene, [(a_t[0], y_cap, a_t[1]), (b_t[0], y_cap, b_t[1]), (c_t[0], y_cap, c_t[1])],
                               cap_mat, force_up=True)
    elif add_chimney:
        nch = 2 if abs(poly_signed_area([(float(p[0]), float(p[1])) for p in fp])) >= 180 else 1
        for k in range(nch):
            ox = rng.uniform(-2.0, 2.0) if k == 0 else rng.uniform(-1.5, 1.5)
            oz = rng.uniform(-1.8, 1.8)
            add_world_box(scene, cx + ox - 0.42, y_top - 1.3, cz + oz - 0.42,
                          cx + ox + 0.42, y_top + 1.12, cz + oz + 0.42, "brick_red_de")
            # Cycle 11: sandstone weathering band + overhanging crown cap slab + twin terracotta chimney pots
            add_world_box(scene, cx + ox - 0.46, y_top + 1.08, cz + oz - 0.46,
                          cx + ox + 0.46, y_top + 1.20, cz + oz + 0.46, "SandstoneBuffDE")
            add_world_box(scene, cx + ox - 0.52, y_top + 1.20, cz + oz - 0.52,
                          cx + ox + 0.52, y_top + 1.34, cz + oz + 0.52, "plinth_dark_de")
            for pox in (-0.20, 0.20):
                add_world_cyl(scene, cx + ox + pox, cz + oz, y_top + 1.32, y_top + 1.58, 0.115, "TerracottaDE", segs=6, cap_top=True)
                add_world_cyl(scene, cx + ox + pox, cz + oz, y_top + 1.56, y_top + 1.63, 0.135, "TerracottaDE", segs=6, cap_top=True)
        # Cycle 13: residential pitched-roof details — skylight roof windows, slim vent pipe & TV aerial mast
        if bld.roof in ("gable", "hip") and fp_area >= 60.0:
            # skylight windows on the roof slope (2 alternating positions along ridge axis)
            n_sky = 2 if fp_area >= 150.0 else 1
            for k_s in range(n_sky):
                sx_k = cx + rng.uniform(-2.6, 2.6)
                sz_k = cz + rng.uniform(-2.2, 2.2)
                # small dark-blue skylight with metal frame sitting on roof slope
                add_world_box(scene, sx_k - 0.52, y_top + 0.02, sz_k - 0.68, sx_k + 0.52, y_top + 0.16, sz_k + 0.68, "DarkMetalFrameDE")
                add_world_box(scene, sx_k - 0.44, y_top + 0.145, sz_k - 0.60, sx_k + 0.44, y_top + 0.185, sz_k + 0.60, "RoofSkylightDE")
                add_world_box(scene, sx_k - 0.025, y_top + 0.18, sz_k - 0.60, sx_k + 0.025, y_top + 0.195, sz_k + 0.60, "DarkMetalFrameDE")
            # slim roof vent pipe + television aerial mast (every other building)
            if seed % 2 == 0:
                vx = cx + rng.uniform(-2.2, 2.2)
                vz = cz + rng.uniform(-1.8, 1.8)
                add_world_cyl(scene, vx, vz, y_top - 0.3, y_top + 0.72, 0.11, "RoofVentMetalDE", segs=6, cap_top=True)
                add_world_cyl(scene, vx, vz, y_top + 0.70, y_top + 0.82, 0.17, "RoofVentMetalDE", segs=6, cap_top=True)
            if seed % 3 == 0:
                ax_m = cx + rng.uniform(-2.5, 2.5)
                az_m = cz + rng.uniform(-2.0, 2.0)
                add_world_cyl(scene, ax_m, az_m, y_top - 0.2, y_top + 2.35, 0.028, "RoofVentMetalDE", segs=5, cap_top=False)
                for y_arm, w_arm in ((y_top + 2.25, 0.62), (y_top + 2.00, 0.50), (y_top + 1.75, 0.42)):
                    add_oriented_bar(scene, ax_m, y_arm, az_m, rng.uniform(0, 3.14), w_arm, 0.035, 0.035, "RoofVentMetalDE")


def _override_for(bld):
    bid = str(bld.get("id") or "")
    if bid in HERO_OVERRIDES:
        return HERO_OVERRIDES[bid]
    return None


def _pick_wall_roof(scene, bld, idx, ov=None, block_id=""):
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    mat = (bld.get("building_material") or "").lower()
    wall_col = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()

    if ov:
        return ov.get("wall", "plaster_cream_de"), ov.get("roof", "gable"), ov.get("roof_mat", "roof_clay_de"), ov.get("win_style", "casement_de"), ov.get("shop"), ov.get("balc", False)

    shop = bld.get("shop_name") or None
    bid_s = str(bld.get("id") or "")
    if shop == "kurz oder lang" or (bid_s == "way/257176775" and not shop):
        shop = "KURZ ODER LANG"

    # Greenhouses: handled with bespoke glasshouse builder; here fallback if a small greenhouse reaches here
    if btype == "greenhouse":
        return "brick_sand_de", "gable", "roof_slate_de", "casement_de", None, False

    # Allotment huts / sheds
    if btype in ("hut", "shed"):
        return ("brick_sand_de" if idx % 2 == 0 else "plaster_warm_de"), "gable", "roof_slate_de", "casement_de", None, False

    # Warm Kassel plastered residential fabric
    if "brick" in mat or "red" in wall_col:
        wall = "brick_red_de" if idx % 3 != 0 else "brick_sand_de"
    elif "stone" in mat:
        wall = "stone_wall_de"
    elif btype in ("retail", "commercial", "office"):
        wall = "plaster_cream_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
                   "plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE",
                   "plaster_grey_de", "brick_sand_de"]
        wall = palette[idx % len(palette)]

    if "flat" in rshp:
        roof, rmat = "flat", ("roof_slate_de" if h > 12.0 else "FlatRoofGravelDE")
    elif "hip" in rshp:
        roof = "hip"
        rmat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else "roof_clay_de"
    elif btype in ("retail", "commercial", "warehouse"):
        roof, rmat = "flat", "roof_metal_de"
    elif "garage" in btype:
        roof, rmat = "flat", "FlatRoofGravelDE"
    else:
        roof = "gable"
        rmat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"

    win_style = "casement_de"
    return wall, roof, rmat, win_style, shop, False


def build_lod2_building(scene, bld, idx, block_id, domain=None):
    """Build matched LoD2/OSM building with clean footprint and grounded 4-sided windows."""
    poly = [(float(p[0]), float(p[1])) for p in (bld.get("polygon_world") or [])]
    if len(poly) < 3:
        return None
    # Remove duplicate closing vertex if present
    if len(poly) > 3 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 0.15:
        poly = poly[:-1]
    if len(poly) < 3:
        return None
    if str(bld.get("id") or "") == "way/1552794919":
        # Cycle 5: built bespoke with ear-clipped concave flat roof, ribbon glazing, loading bays & signage in add_ne_hall()
        return None
    if domain is not None:
        cx0, cz0 = poly_centroid(poly)
        if not (domain[0] <= cx0 <= domain[1] and domain[2] <= cz0 <= domain[3]):
            return None
    fp = _poly_shrink_clear_asphalt(scene, poly, min_area=12.0)
    if fp is None:
        return None

    cx, cz = poly_centroid(fp)
    h_total = max(3.2, float(bld.get("height_m") or 10.0))
    nm = (bld.get("name") or "").strip()
    btype = (bld.get("building_type") or "").lower()
    area = abs(poly_signed_area(fp))

    # Clamp height for small garages/huts that carry default OSM 10.65 m height
    if btype in ("hut", "shed") and h_total > 4.0:
        h_total = 3.2
    if btype in ("garages", "garage") and h_total > 5.5:
        h_total = 3.4
    # Right-size small SE Wehlheiden OSM default-height residential houses
    bid_str = str(bld.get("id") or "")
    if bid_str in SMALL_HOUSE_HEIGHTS:
        h_total = SMALL_HOUSE_HEIGHTS[bid_str]
    elif (block_id == "ks035_wehlheiden_ost" and btype in ("house", "apartments", "yes")
          and area < 96.0 and h_total >= 9.8 and not bid_str.startswith("Building_DE")):
        h_total = 7.4

    wall_mat, roof, roof_mat, win_style, shop_name, want_balc = _pick_wall_roof(scene, bld, idx, ov=_override_for(bld), block_id=block_id)

    roof_allowance = 2.4 if roof in ("gable", "hip") else 0.55
    if roof == "flat" or len(fp) > 4:
        roof = "flat" if len(fp) > 4 else roof
        floor_h = 3.2
        floors = max(1, min(8, int(round(max(1.0, (h_total - 0.65 - 0.55)) / floor_h))))
        floor_h = max(2.75, (max(2.6, h_total - 0.65 - 0.55)) / floors)
    else:
        floor_h = 3.05 if h_total > 8 else 2.85
        floors = max(1, min(6, int(round(max(1.0, (h_total - 0.65 - roof_allowance)) / floor_h))))
        floor_h = max(2.70, (max(2.6, h_total - 0.65 - roof_allowance)) / floors)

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
        name=f"{block_id}_b{idx:03d}",
    )
    n_edges = len(fp)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]

    edge_lens = [(i, bld_handle.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    has_shop = (shop_name is not None) and floors >= 1 and edge_lens[0][1] >= 6.5
    if has_shop:
        sign = "".join(ch for ch in str(shop_name) if 32 <= ord(ch) < 127)[:24]
        try:
            bld_handle.add_shopfront(
                str(main_edge), ground_h=min(3.4, floor_h * 1.02), sign_text=sign,
                awning_color=(34, 96, 54), frame_mat="DarkMetalFrameDE", margin_ratio=0.08,
            )
        except Exception:
            has_shop = False

    for ei in range(n_edges):
        fr = bld_handle.faces[str(ei)]
        L = fr["L"]
        if L < 3.2:
            continue
        is_main = (ei == main_edge)
        u_off = min(0.95, L * 0.10) if L >= 4.5 else 0.35
        usable = max(0.8, L - 2.0 * u_off)

        if win_style == "ribbon":
            bay_w = 7.0 if is_main else 8.0
            nb = max(1, min(6, int(round(usable / bay_w))))
            ww = min(4.4, (usable / nb) * 0.74)
            wh = min(1.35, floor_h - 1.15)
            wstyle = "simple" if (not is_main) else "casement"
        else:
            bay_w = 4.2 if is_main else 4.8
            nb = max(1, min(6, int(round(usable / bay_w))))
            ww = min(1.42 if is_main else 1.26, (usable / nb) * 0.50)
            wh = min(1.52, floor_h - 1.05)
            wstyle = "simple" if (not is_main and idx % 2 == 0) else "casement"

        start_fl = 1 if (has_shop and ei == main_edge) else 0
        if floors <= start_fl:
            continue
        wy_base = 0.85 if win_style != "ribbon" else 1.05
        for fl in range(start_fl, floors):
            if len(bld_handle.faces) and hasattr(bld_handle, "plinth_top_y"):
                fl_y0 = bld_handle.plinth_top_y + fl * floor_h
                wy0 = fl_y0 + wy_base
                if wy0 + wh > bld_handle.eave_y - 0.20:
                    wy0 = max(fl_y0 + 0.35, bld_handle.eave_y - 0.20 - wh)
            else:
                gy_ref = sample_ground_y(scene.fsb, cx, cz) + 0.65
                wy0 = gy_ref + fl * floor_h + wy_base
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                 style=wstyle, y_ground_base=bld_handle.y_base + 0.15)

    # Entry door on secondary edge for larger non-shop buildings
    if ((not has_shop) and floors >= 2 and edge_lens[1][1] >= 7.0
            and area >= 130.0 and btype not in ("garages", "hut", "shed")):
        try:
            bld_handle.add_entry_door(
                str(second_edge), center_u=bld_handle.faces[str(second_edge)]["L"] * 0.5,
                width=1.05, height=2.10, frame_mat="DarkMetalFrameDE",
                door_mat="plinth_dark_de", with_canopy=True,
            )
        except Exception:
            pass

    # Balconies on selected tall residential blocks
    if ((want_balc or (floors >= 3 and area >= 140 and idx % 4 == 1 and btype in ("apartments", "yes", "residential")))
            and btype not in ("retail", "warehouse")):
        fr_m = bld_handle.faces[str(main_edge)]
        yaw_f = math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        nxb, nzb = fr_m["nx"], fr_m["nz"]
        uxf, uzf = fr_m["ux"], fr_m["uz"]
        for fl in range(1, min(floors, 4)):
            wy_b = bld_handle.plinth_top_y + fl * floor_h
            for uc in (L_m * 0.30, L_m * 0.70):
                if L_m < 8.0:
                    continue
                wx_b = fr_m["p0"][0] + uxf * uc + nxb * 0.55
                wz_b = fr_m["p0"][1] + uzf * uc + nzb * 0.55
                # balcony slab (2.0 m long along wall, 0.95 m deep)
                add_oriented_bar(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 2.0, 0.95, 0.12, "concrete_conc")
                # Cycle 13: proper railing — front handrail + top rail, side rails, vertical balusters & flower box on every other balcony
                wx_r = fr_m["p0"][0] + uxf * uc + nxb * 0.96
                wz_r = fr_m["p0"][1] + uzf * uc + nzb * 0.96
                add_oriented_bar(scene, wx_r, wy_b + 0.86, wz_r, yaw_f, 2.0, 0.06, 0.06, "GalvSteelDE")
                add_oriented_bar(scene, wx_r, wy_b + 0.46, wz_r, yaw_f, 2.0, 0.04, 0.04, "GalvSteelDE")
                # vertical balusters along front edge (6 posts)
                for ub in (-0.9, -0.54, -0.18, 0.18, 0.54, 0.9):
                    bx_b = wx_r + uxf * ub
                    bz_b = wz_r + uzf * ub
                    add_world_cyl(scene, bx_b, bz_b, wy_b + 0.02, wy_b + 0.86, 0.022, "GalvSteelDE", segs=5, cap_top=True)
                # side rails (left & right)
                for ub_s in (-1.0, 1.0):
                    sx_s = fr_m["p0"][0] + uxf * (uc + ub_s) + nxb * 0.78
                    sz_s = fr_m["p0"][1] + uzf * (uc + ub_s) + nzb * 0.78
                    add_oriented_bar(scene, sx_s, wy_b + 0.86, sz_s, yaw_f + math.pi * 0.5, 0.86, 0.05, 0.05, "GalvSteelDE")
                    add_world_cyl(scene, fr_m["p0"][0] + uxf * (uc + ub_s) + nxb * 0.58,
                                  fr_m["p0"][1] + uzf * (uc + ub_s) + nzb * 0.58,
                                  wy_b + 0.02, wy_b + 0.86, 0.022, "GalvSteelDE", segs=5, cap_top=True)
                # balcony flower box on front rail (alternating balconies)
                if (idx + fl + int(uc)) % 2 == 0:
                    add_oriented_bar(scene, wx_r - nxb * 0.06, wy_b + 0.62, wz_r - nzb * 0.06, yaw_f, 1.35, 0.20, 0.16, "WindowBoxWoodDE")
                    add_oriented_bar(scene, wx_r - nxb * 0.06, wy_b + 0.78, wz_r - nzb * 0.06, yaw_f, 1.24, 0.19, 0.13,
                                     "AwningCanvasRedDE" if (idx + fl) % 2 == 0 else "RoseBorderPinkDE")

    # Rooftop clutter (chimneys / HVAC)
    if area >= 95.0 and btype not in ("garage", "garages", "hut", "shed"):
        add_roof_clutter(scene, bld_handle, seed=idx * 97 + 5,
                         add_hvac=(roof == "flat"), add_chimney=(roof != "flat"),
                         is_hall=(area >= 500.0 and roof == "flat"))

    # Cycle 3/11: Inset roof dormers on large gabled/hip apartment blocks in SW/SE Wehlheiden
    if (block_id in ("ks035_sued_wehlheiden", "ks035_wehlheiden_ost")
            and n_edges == 4 and roof in ("gable", "hip") and floors >= 2
            and area >= 105.0 and btype not in ("garage", "garages", "hut", "shed", "greenhouse")):
        L0 = bld_handle.faces["0"]["L"]
        L1 = bld_handle.faces["1"]["L"]
        long_e = 0 if L0 >= L1 else 1
        short_span = min(L0, L1)
        # Pick street/main slope: main_edge if it is a long face, else both long slopes (1 dormer each)
        slopes = [main_edge] if main_edge in (long_e, (long_e + 2) % 4) else [long_e, (long_e + 2) % 4]
        for si_s, se in enumerate(slopes):
            if (idx + si_s) % 4 == 3:
                continue
            fr_s = bld_handle.faces[str(se)]
            Ls = fr_s["L"]
            if Ls < 8.0:
                continue
            nd = 2 if (Ls >= 11.5 and area >= 160.0) else 1
            for di in range(nd):
                uc_d = Ls * (di + 1) / (nd + 1)
                add_inset_roof_dormer(scene, fr_s, uc_d, bld_handle.eave_y, bld_handle.roof_h,
                                      short_span, wall_mat, roof_mat, frame_mat)
        # Cycle 11: small gable-end attic vent / oculus panel near gable apex on hip roof blocks
        if roof == "gable" and floors >= 2 and bld_handle.roof_h >= 1.9:
            for se in (long_e, (long_e + 2) % 4):
                fr_g = bld_handle.faces[str(se)]
                if fr_g["L"] < 5.0:
                    continue
                uc_g = fr_g["L"] * 0.5
                y_g0 = bld_handle.eave_y + bld_handle.roof_h * 0.30
                emit_face_vol_box(scene, fr_g, uc_g - 0.42, uc_g + 0.42, y_g0, y_g0 + 0.62, -0.10, 0.045, "WindowBoxWoodDE")
                emit_face_uv_quad(scene, fr_g, uc_g - 0.32, uc_g + 0.32, y_g0 + 0.08, y_g0 + 0.54, 0.055,
                                  "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))

    # Cycle 3: Subtle fabric awnings on ground-floor street frontage of Bosestrasse blocks
    if block_id == "ks035_wehlheiden_ost" and n_edges == 4 and bid_str in (
        "way/150821776", "way/150821780", "way/150821782", "way/150821791", "way/150821792"
    ) and edge_lens[0][1] >= 9.0:
        fr_a = bld_handle.faces[str(main_edge)]
        La = fr_a["L"]
        aw_mat = "DarkMetalFrameDE" if idx % 2 == 0 else "plaster_grey_de"
        for aw_u in (La * 0.28, La * 0.72):
            add_face_awning(scene, fr_a, max(1.2, aw_u - 1.45), min(La - 0.5, aw_u + 1.45),
                            bld_handle.plinth_top_y + 2.62, 1.05, 0.24, aw_mat)

    # Cycle 10: Residential corridor facade variety (SW/SE Wehlheiden) — varied canvas awnings, ground-floor plinth band
    # and projecting window flower boxes on selected street-facing apartment blocks
    if (block_id in ("ks035_sued_wehlheiden", "ks035_wehlheiden_ost") and n_edges == 4
            and btype not in ("garage", "garages", "hut", "shed", "greenhouse", "retail", "warehouse")
            and edge_lens[0][1] >= 8.0):
        fr_main = bld_handle.faces[str(main_edge)]
        Lm = fr_main["L"]
        # Subtle contrasting plinth / ground-floor wainscot band
        if idx % 3 == 0 and Lm >= 9.0:
            add_wall_quad_shifted(scene, fr_main, 0.0, Lm, bld_handle.plinth_top_y - 0.58, bld_handle.plinth_top_y + 0.86, 0.055, "ResidentialPlinthGreyDE")
        # Fabric canvas awnings on alternating blocks (green / wine-red / slate blue)
        if idx % 3 == 1 and (not has_shop) and Lm >= 10.0:
            aw_mat10 = ("AwningCanvasGreenDE", "AwningCanvasRedDE", "AwningCanvasBlueDE")[(idx // 3) % 3]
            for aw_u in (Lm * 0.26, Lm * 0.74):
                add_face_awning(scene, fr_main, max(1.0, aw_u - 1.35), min(Lm - 0.5, aw_u + 1.35),
                                bld_handle.plinth_top_y + 2.35, 0.92, 0.22, aw_mat10)
        # Cycle 10/11: Window flower boxes aligned exactly to the emitted window bay grid (main facade, plus secondary facade
        # on every 4th block). Uses the same u_off/usable/nb layout as emit_fast_window so boxes sit precisely under each sill.
        if idx % 2 == 0 and floors >= 2:
            for side_e in ([main_edge] + ([second_edge] if idx % 4 == 0 and second_edge != main_edge else [])):
                fr_wb = bld_handle.faces[str(side_e)]
                L_wb = fr_wb["L"]
                if L_wb < 6.0:
                    continue
                u_off_wb = min(0.95, L_wb * 0.10) if L_wb >= 4.5 else 0.35
                usable_wb = max(0.8, L_wb - 2.0 * u_off_wb)
                nb_wb = max(1, min(6, int(round(usable_wb / (4.2 if side_e == main_edge else 4.8)))))
                ww_wb = min(1.42 if side_e == main_edge else 1.26, (usable_wb / nb_wb) * 0.50)
                bw_wb = min(1.20, ww_wb * 0.86)
                fbx = fr_wb["p0"][0]; fbz = fr_wb["p0"][1]
                fux, fuz, fnx, fnz = fr_wb["ux"], fr_wb["uz"], fr_wb["nx"], fr_wb["nz"]
                yaw_wb = math.atan2(fuz, fux)
                for b_wb in range(nb_wb):
                    if (b_wb + idx + side_e) % 2 == 1:
                        continue
                    uc_wb = u_off_wb + usable_wb * (b_wb + 0.5) / nb_wb
                    for fl_wb in (1, 2):
                        if fl_wb >= floors:
                            continue
                        # window sill bottom sits at floor_y + 0.85 - 0.10 = floor_y + 0.75; box top just below sill
                        y_sill = bld_handle.plinth_top_y + fl_wb * floor_h + 0.75
                        yb_wb = y_sill - 0.20
                        cx_wb = fbx + fux * uc_wb + fnx * 0.15
                        cz_wb = fbz + fuz * uc_wb + fnz * 0.15
                        add_oriented_bar(scene, cx_wb, yb_wb, cz_wb, yaw_wb, bw_wb, 0.16, 0.16, "WindowBoxWoodDE")
                        add_oriented_bar(scene, cx_wb + fnx * 0.01, yb_wb + 0.14, cz_wb + fnz * 0.01, yaw_wb, bw_wb - 0.10, 0.14, 0.12,
                                         "AwningCanvasRedDE" if (idx + b_wb + side_e) % 2 == 0 else "RoseBorderPinkDE")

    # Cycle 4: Rooftop photovoltaic solar panel array on the huge NE flat-roof block way/1552794919 (2489 m2)
    if block_id == "ks035_schloss_hero" and bid_str == "way/1552794919" and roof == "flat":
        y_sr = bld_handle.eave_y + 0.36  # sits just atop flat roof slab/parapet inside footprint
        ys_fp = [float(p[0]) for p in fp]
        zs_fp = [float(p[1]) for p in fp]
        fx0, fx1, fz0, fz1 = min(ys_fp), max(ys_fp), min(zs_fp), max(zs_fp)
        for si_r in range(4):
            sx0 = fx0 + 14.0 + si_r * 12.0
            if sx0 + 9.0 > min(fx1, 5300.0) - 4.0:
                continue
            for sz_row in (fz0 + 12.0, fz0 + 24.0, fz0 + 36.0):
                if sz_row + 1.5 > fz1 - 4.0:
                    continue
                add_world_box(scene, sx0, y_sr, sz_row - 1.4, sx0 + 9.0, y_sr + 0.14, sz_row + 1.4, "SolarPanelDE")
                add_world_box(scene, sx0, y_sr + 0.12, sz_row - 0.06, sx0 + 9.0, y_sr + 0.18, sz_row + 0.06, "GalvSteelDE")
                add_world_box(scene, sx0 + 4.45, y_sr + 0.12, sz_row - 1.4, sx0 + 4.56, y_sr + 0.18, sz_row + 1.4, "GalvSteelDE")

    return bld_handle


# ---------------------------------------------------------------------------
# Bounding-box / domain safety checks
# ---------------------------------------------------------------------------

def _in_domain(domain, x, z, margin=1.5):
    return domain[0] + margin <= x <= domain[1] - margin and domain[2] + margin <= z <= domain[3] - margin


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = float(poly[i][0]), float(poly[i][1])
        xj, zj = float(poly[j][0]), float(poly[j][1])
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def _clear_of_polys(x, z, polys, pad=1.2):
    for poly, x0, x1, z0, z1 in polys:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            if _point_in_poly(x, z, poly):
                return False
    return True


def safe_prop(scene, domain, polys, wx, wz, fn, **kwargs):
    if not _in_domain(domain, wx, wz, 1.5):
        return False
    if _has_asphalt_pad(scene, wx, wz, pad=0.6):
        return False
    if _is_water_cell_pad(wx, wz, 0.8):
        return False
    if not _clear_of_polys(wx, wz, polys, pad=1.2):
        return False
    try:
        fn(scene, (wx, wz), **kwargs)
        return True
    except Exception:
        return False


def _has_asphalt_pad(scene, wx, wz, pad=0.8):
    f = scene.fsb
    if f.has_asphalt(wx, wz) or is_asphalt(f, wx, wz):
        return True
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if f.has_asphalt(wx + ox, wz + oz):
            return True
    return False


def _poly_shrink_clear_asphalt(scene, pts, min_area=12.0):
    cur = ensure_ccw(pts)
    for fac in (1.0, 0.985, 0.965, 0.94, 0.91, 0.88, 0.84, 0.78, 0.72, 0.64, 0.55):
        test = shrink_toward_centroid(cur, fac) if fac < 1.0 else list(cur)
        if abs(poly_signed_area(test)) < min_area:
            return None
        ok = True
        n = len(test)
        for i in range(n):
            a = test[i]
            b = test[(i + 1) % n]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 1.0)))
            for k in range(ns + 1):
                t = k / float(ns)
                x = a[0] + (b[0] - a[0]) * t
                z = a[1] + (b[1] - a[1]) * t
                if scene.fsb.has_asphalt(x, z) or scene.fsb.has_asphalt(x + 0.25, z) or scene.fsb.has_asphalt(x - 0.25, z) or scene.fsb.has_asphalt(x, z + 0.25) or scene.fsb.has_asphalt(x, z - 0.25):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            cx, cz = poly_centroid(test)
            if not scene.fsb.has_asphalt(cx, cz):
                return test
    return None


# ---------------------------------------------------------------------------
# Exact live COVER_WATER (cover==17) lookup from cached FSB tiles (Cycle 5)
# ---------------------------------------------------------------------------
_WATER_COVER_TILES = None


def _water_cover_tiles():
    global _WATER_COVER_TILES
    if _WATER_COVER_TILES is not None:
        return _WATER_COVER_TILES
    _WATER_COVER_TILES = []
    try:
        import numpy as np
        for t in TILES:
            fp_ = os.path.join(fsu.FSB_CACHE, f"{t[0]}_{t[1]}.fsb")
            if not os.path.exists(fp_):
                continue
            hdr_, pay_ = fsu._read_fsb(fp_)
            cov_ = fsu._decode_section(pay_, hdr_["sections"]["cov"]).astype(np.uint8).reshape(hdr_["coverN"], hdr_["coverN"])
            _WATER_COVER_TILES.append((float(hdr_["cx"]) - 250.0, float(hdr_["cz"]) - 250.0, float(hdr_.get("size", 500.0)), cov_))
    except Exception:
        _WATER_COVER_TILES = []
    return _WATER_COVER_TILES


def is_live_water(wx, wz):
    """True if (wx, wz) lies on a live Sierra Water COVER_WATER (cover==17) cell."""
    cx_ = int(math.floor(wx / 2.0) * 2.0 + 1.0)
    cz_ = int(math.floor(wz / 2.0) * 2.0 + 1.0)
    for x0_, z0_, sz_, cov_ in _water_cover_tiles():
        if x0_ <= cx_ < x0_ + sz_ and z0_ <= cz_ < z0_ + sz_:
            n_ = cov_.shape[0]
            cell_ = sz_ / n_
            ix_ = max(0, min(n_ - 1, int((cx_ - x0_) / cell_)))
            iz_ = max(0, min(n_ - 1, int((cz_ - z0_) / cell_)))
            return int(cov_[iz_, ix_]) == 17
    return False


def _is_water_cell_pad(wx, wz, pad=1.5):
    if is_live_water(wx, wz):
        return True
    for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if is_live_water(wx + ox, wz + oz):
            return True
    return False


def safe_tree(scene, domain, polys, wx, wz, species="linden", scale=0.88, placed_trees=None):
    if not _in_domain(domain, wx, wz, 2.0):
        return False
    if _has_asphalt_pad(scene, wx, wz, pad=0.8):
        return False
    if _is_water_cell_pad(wx, wz, 1.6):
        return False
    if not _clear_of_polys(wx, wz, polys, pad=2.2):
        return False
    if placed_trees is not None:
        for tx, tz in placed_trees:
            if (wx - tx) ** 2 + (wz - tz) ** 2 < 7.2 ** 2:
                return False
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=(wx * 37.0 + wz * 13.0) % 360.0)
        if placed_trees is not None:
            placed_trees.append((wx, wz))
        return True
    except Exception:
        return False


def _densify_polyline(pts, step=0.5):
    out = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        ns = max(1, int(math.ceil(seg / step)))
        for k in range(ns + (1 if i == len(pts) - 2 else 0)):
            t = k / float(ns)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def safe_hedge(scene, domain, polys, pts, height=1.1, width=0.8, seed=42, style="privet_trimmed"):
    dense = _densify_polyline(pts, step=0.5)
    for px, pz in dense:
        if not _in_domain(domain, px, pz, 2.2):
            return False
        if is_asphalt(scene.fsb, px, pz):
            return False
        if not _clear_of_polys(px, pz, polys, pad=1.3):
            return False
    try:
        scene.add_hedge(dense, height=height, width=width, style=style, seed=seed)
        return True
    except Exception:
        return False


def safe_sidewalk(scene, domain, polys, pts, side=1):
    dense = _densify_polyline(pts, step=1.0)
    if len(dense) < 2:
        return
    # Chunk long polylines into <= 18m runs so terrain step over a single sidewalk run stays < 0.04m
    chunks = []
    cur = [dense[0]]
    acc = 0.0
    for i in range(1, len(dense)):
        dseg = math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1])
        acc += dseg
        cur.append(dense[i])
        if acc >= 18.0:
            chunks.append(cur)
            cur = [dense[i]]
            acc = 0.0
    if len(cur) >= 2:
        chunks.append(cur)
    for ch in chunks:
        if len(ch) < 2:
            continue
        ok = True
        gy_list = []
        for i, (px, pz) in enumerate(ch):
            if not _in_domain(domain, px, pz, 2.5):
                ok = False
                break
            if _has_asphalt_pad(scene, px, pz, pad=2.4):
                ok = False
                break
            if not _clear_of_polys(px, pz, polys, pad=1.6):
                ok = False
                break
            gy_list.append(sample_ground_y(scene.fsb, px, pz))
            # Check perpendicular offsets to cover full 1.8m sidewalk + curb width
            if i < len(ch) - 1:
                dx_, dz_ = ch[i + 1][0] - px, ch[i + 1][1] - pz
                L_ = math.hypot(dx_, dz_) or 1.0
                nx_, nz_ = -dz_ / L_, dx_ / L_
                for sgn_ in (1, -1):
                    for off_ in (1.2, 2.0):
                        if _has_asphalt_pad(scene, px + nx_ * off_ * sgn_ * side, pz + nz_ * off_ * sgn_ * side, pad=0.6):
                            ok = False
                            break
                    if not ok:
                        break
            if not ok:
                break
        if not ok:
            continue
        # Reject chunk if terrain grade/step across chunk could make curb_wavy > 0.04m
        if len(gy_list) >= 2:
            if (max(gy_list) - min(gy_list)) > 0.048:
                continue
            if any(abs(gy_list[i + 1] - gy_list[i]) > 0.025 for i in range(len(gy_list) - 1)):
                continue
        try:
            scene.add_sidewalk(ch, side=side, width=1.8, curb_h=0.12,
                               paver="concrete_block_de", sett_gutter=0.20, curb_style="granite_de", guard_asphalt=True)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# BESPOKE HEROES: Glasshouses, Schloss Schoenfeld, Schlossbrunnen, Seebuehne
# ---------------------------------------------------------------------------

def register_extra_mats(scene, block_id=""):
    mb = scene.mat_bank
    mb.register_solid_mat("SandstoneBuffDE", (0.74, 0.65, 0.50), 0.82, 0.0, 0.25)
    mb.register_solid_mat("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22)
    mb.register_solid_mat("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22)
    mb.register_solid_mat("BronzeStatueDE", (0.11, 0.15, 0.10), 0.45, 0.65, 0.40)
    # Cycle 11: wider 3-tone verdigris patina gradient (deep undercut / mid body / bright highlights)
    mb.register_solid_mat("VerdigrisBronzeDE", (0.092, 0.256, 0.180), 0.55, 0.45, 0.34)
    mb.register_solid_mat("VerdigrisBronzeLightDE", (0.265, 0.495, 0.355), 0.46, 0.36, 0.42)
    mb.register_solid_mat("VerdigrisBronzeDarkDE", (0.024, 0.082, 0.066), 0.52, 0.58, 0.34)
    mb.register_solid_mat("GlasshouseTrussDE", (0.20, 0.24, 0.26), 0.44, 0.58, 0.40)
    # Cycle 12: calmer warm-slate/tar-gravel flat roof surface (replaces chalky bright concrete_conc on residential flat roofs)
    # and a lighter warm-grey pale roof for the NE commercial hall (matches pale flat roof in DOP20 without chalky glare)
    mb.register_solid_mat("FlatRoofGravelDE", (0.255, 0.270, 0.290), 0.88, 0.04, 0.18)
    mb.register_solid_mat("FlatRoofGravelAltDE", (0.325, 0.305, 0.270), 0.88, 0.02, 0.18)
    mb.register_solid_mat("FlatRoofPaleDE", (0.560, 0.555, 0.535), 0.86, 0.02, 0.20)
    mb.register_solid_mat("WalkwayTileDE", (0.52, 0.49, 0.43), 0.78, 0.0, 0.20)
    # Cycle 13: roof skylight glass & roof vent/aerial metal
    mb.register_solid_mat("RoofSkylightDE", (0.18, 0.30, 0.38), 0.12, 0.32, 0.65)
    mb.register_solid_mat("RoofVentMetalDE", (0.34, 0.36, 0.38), 0.42, 0.62, 0.40)
    mb.register_solid_mat("WindowBoxWoodDE", (0.24, 0.17, 0.11), 0.86, 0.0, 0.16)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.20)
    mb.register_solid_mat("TerracottaDE", (0.58, 0.27, 0.14), 0.86, 0.0, 0.16)
    mb.register_solid_mat("GarageDoorPanelDE", (0.52, 0.55, 0.56), 0.46, 0.42, 0.40)
    # Cycle 8: warmer sunlit ochre-cream palace plaster to counter blue sky shade, deeper ochre tympanum, warm carved relief,
    # crisp neutral white frames/raking cornice, dedicated chimney brick & lead/steel flue materials
    mb.register_solid_mat("SchlossWhitePlasterDE", (0.98, 0.86, 0.60), 0.86, 0.0, 0.20)
    mb.register_solid_mat("PedimentTympanumDE", (0.60, 0.46, 0.22), 0.88, 0.0, 0.16)
    mb.register_solid_mat("TympanumShadeDE", (0.38, 0.28, 0.12), 0.90, 0.0, 0.14)
    mb.register_solid_mat("RoseFoliageDE", (0.075, 0.185, 0.075), 0.88, 0.0, 0.12)
    mb.register_solid_mat("ResidentialPlinthGreyDE", (0.42, 0.41, 0.39), 0.86, 0.0, 0.16)
    mb.register_solid_mat("AwningCanvasGreenDE", (0.14, 0.34, 0.22), 0.86, 0.0, 0.16)
    mb.register_solid_mat("AwningCanvasRedDE", (0.46, 0.16, 0.14), 0.86, 0.0, 0.16)
    mb.register_solid_mat("AwningCanvasBlueDE", (0.16, 0.24, 0.42), 0.86, 0.0, 0.16)
    # Cycle 13: rose border blossom tints registered globally (used by SW/SE balcony flower boxes too)
    mb.register_solid_mat("RoseBorderPinkDE", (0.62, 0.30, 0.36), 0.86, 0.0, 0.14)
    mb.register_solid_mat("RoseBorderWhiteDE", (0.76, 0.72, 0.64), 0.86, 0.0, 0.14)
    mb.register_solid_mat("SageShutterGreenDE", (0.18, 0.27, 0.19), 0.72, 0.0, 0.22)
    mb.register_solid_mat("SchlossFrameWhiteDE", (0.93, 0.93, 0.91), 0.42, 0.02, 0.34)
    mb.register_solid_mat("SchlossShutterSageDE", (0.18, 0.27, 0.19), 0.72, 0.0, 0.22)
    mb.register_solid_mat("SchlossChimneyDE", (0.46, 0.23, 0.14), 0.86, 0.0, 0.16)
    mb.register_solid_mat("SchlossFlueMetalDE", (0.30, 0.33, 0.36), 0.42, 0.65, 0.42)
    # Cycle 8: bright near-white glasshouse mullions/ridge cresting for crisp contrast against deeper teal roof glass
    mb.register_solid_mat("GlasshouseHeroMullionDE", (0.98, 0.98, 0.99), 0.28, 0.08, 0.55)
    mb.register_solid_mat("FountainBuffStoneDE", (0.46, 0.34, 0.21), 0.82, 0.0, 0.25)
    mb.register_solid_mat("FountainBuffDarkDE", (0.38, 0.28, 0.16), 0.84, 0.0, 0.22)
    mb.register_solid_mat("FountainBuffRimDE", (0.58, 0.45, 0.28), 0.80, 0.0, 0.25)
    mb.register_solid_mat("SolarPanelDE", (0.06, 0.10, 0.20), 0.25, 0.55, 0.60)
    # Cycle 5: flush dielectric water-jet look (bright pale aerated water, very LOW metallic, crisp spec)
    mb.register_solid_mat("PlanterStoneDE", (0.56, 0.54, 0.50), 0.86, 0.0, 0.18)
    mb.register_solid_mat("PlanterSoilDE", (0.18, 0.13, 0.085), 0.94, 0.0, 0.10)
    mb.register_solid_mat("PlanterShrubDE", (0.09, 0.24, 0.09), 0.88, 0.0, 0.12)
    mb.register_solid_mat("WaterJetDE", (0.82, 0.92, 0.97), 0.10, 0.0, 0.35)
    # Cycle 5: park heritage lamps, meadow wildflowers, wooden wayfinding trail posts
    mb.register_solid_mat("ParkLampGlassDE", (0.86, 0.88, 0.80), 0.24, 0.05, 0.55)
    mb.register_solid_mat("ParkIronGreenDE", (0.055, 0.115, 0.085), 0.55, 0.35, 0.32)
    mb.register_solid_mat("MeadowGrassDE", (0.16, 0.33, 0.10), 0.90, 0.0, 0.12)
    mb.register_solid_mat("MeadowBlueDE", (0.20, 0.30, 0.68), 0.86, 0.0, 0.14)
    mb.register_solid_mat("WayfindSignDE", (0.90, 0.88, 0.82), 0.68, 0.0, 0.22)
    mb.register_solid_mat("GlasshouseGlazingDeepDE", (0.11, 0.30, 0.32), 0.15, 0.24, 0.70)
    if block_id in ("", "ks035_garten_hero"):
        # Rich botanical glasshouse glazing + lush interior greenery + floral parterre palette
        mb.register_solid_mat("GlasshouseGlazingDE", (0.20, 0.43, 0.43), 0.15, 0.22, 0.68)
        mb.register_solid_mat("GlasshouseRoofGlassDE", (0.38, 0.60, 0.64), 0.14, 0.22, 0.70)
        mb.register_solid_mat("GlasshouseInteriorGreenDE", (0.04, 0.16, 0.075), 0.88, 0.0, 0.12)
        mb.register_solid_mat("GlasshouseFoliageDE", (0.09, 0.34, 0.10), 0.84, 0.0, 0.14)
        mb.register_solid_mat("GlasshouseFoliageLightDE", (0.22, 0.52, 0.14), 0.82, 0.0, 0.16)
        mb.register_solid_mat("GlasshouseFoliageCanopyDE", (0.06, 0.26, 0.09), 0.86, 0.0, 0.12)
        mb.register_solid_mat("GlasshousePalmTrunkDE", (0.24, 0.16, 0.09), 0.88, 0.0, 0.10)
        mb.register_solid_mat("GlasshouseMullionDE", (0.92, 0.93, 0.95), 0.30, 0.18, 0.52)
        mb.register_solid_mat("GardenGravelDE", (0.70, 0.64, 0.52), 0.92, 0.0, 0.15)
        mb.register_solid_mat("GardenBedSoilDE", (0.20, 0.14, 0.09), 0.95, 0.0, 0.10)
        mb.register_solid_mat("BoxwoodTrimDE", (0.09, 0.23, 0.09), 0.88, 0.0, 0.12)
        mb.register_solid_mat("ShutterGreenDE", (0.08, 0.21, 0.12), 0.68, 0.0, 0.22)
        mb.register_solid_mat("FloralBedCrimsonDE", (0.64, 0.09, 0.11), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedGoldDE", (0.86, 0.66, 0.10), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedPurpleDE", (0.38, 0.15, 0.56), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedPinkDE", (0.82, 0.34, 0.46), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedWhiteDE", (0.88, 0.86, 0.80), 0.84, 0.0, 0.16)
        mb.register_solid_mat("LakeWaterDE", (0.08, 0.19, 0.22), 0.08, 0.25, 0.75)
        mb.register_solid_mat("LilyPadGreenDE", (0.11, 0.26, 0.10), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FlowerRedDE", (0.72, 0.14, 0.14), 0.80, 0.0, 0.15)
        mb.register_solid_mat("FlowerYellowDE", (0.86, 0.72, 0.16), 0.80, 0.0, 0.15)
    if block_id in ("", "ks035_schloss_hero"):
        # Cycle 8: warm portico stone/soffit to neutralize blue sky bounce on shaded columns; calm warm buff-grey honed
        # limestone forecourt paving (target rendered RGB ~135-150, not chalky white) + subtle darker stone joint grid &
        # perimeter border band; darker granite rings vs warm field stone; muted rose borders
        mb.register_solid_mat("PorticoCreamDE", (0.99, 0.88, 0.66), 0.72, 0.0, 0.24)
        mb.register_solid_mat("PorticoSoffitDE", (1.00, 0.93, 0.74), 0.76, 0.0, 0.22)
        mb.register_solid_mat("StoneUrnDE", (0.84, 0.75, 0.60), 0.80, 0.0, 0.22)
        mb.register_solid_mat("SchlossForecourtPavingDE", (0.400, 0.355, 0.265), 0.86, 0.0, 0.16)
        mb.register_solid_mat("SchlossForecourtPavingAltDE", (0.355, 0.315, 0.235), 0.86, 0.0, 0.16)
        mb.register_solid_mat("SchlossForecourtEdgeDE", (0.270, 0.240, 0.180), 0.84, 0.0, 0.20)
        mb.register_solid_mat("SchlossForecourtJointDE", (0.185, 0.165, 0.125), 0.90, 0.0, 0.12)
        mb.register_solid_mat("FountainRingGraniteDE", (0.200, 0.190, 0.165), 0.80, 0.0, 0.22)
        mb.register_solid_mat("FountainFieldStoneDE", (0.335, 0.300, 0.225), 0.86, 0.0, 0.16)
        mb.register_solid_mat("RoseBorderPinkDE", (0.62, 0.30, 0.36), 0.86, 0.0, 0.14)
        mb.register_solid_mat("RoseBorderWhiteDE", (0.76, 0.72, 0.64), 0.86, 0.0, 0.14)
        mb.register_solid_mat("GardenGravelDE", (0.70, 0.64, 0.52), 0.92, 0.0, 0.15)
        mb.register_solid_mat("GardenBedSoilDE", (0.20, 0.14, 0.09), 0.95, 0.0, 0.10)
        mb.register_solid_mat("BoxwoodTrimDE", (0.09, 0.23, 0.09), 0.88, 0.0, 0.12)
        mb.register_solid_mat("ShutterGreenDE", (0.08, 0.21, 0.12), 0.68, 0.0, 0.22)
        mb.register_solid_mat("ShutterGreenDE", (0.08, 0.21, 0.12), 0.68, 0.0, 0.22)
        mb.register_solid_mat("FloralBedCrimsonDE", (0.64, 0.09, 0.11), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedGoldDE", (0.86, 0.66, 0.10), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedPurpleDE", (0.38, 0.15, 0.56), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedPinkDE", (0.82, 0.34, 0.46), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedWhiteDE", (0.88, 0.86, 0.80), 0.84, 0.0, 0.16)
        mb.register_solid_mat("LakeWaterDE", (0.08, 0.19, 0.22), 0.08, 0.25, 0.75)
        mb.register_solid_mat("StageDarkTrussDE", (0.10, 0.12, 0.14), 0.45, 0.60, 0.40)
    if block_id in ("", "ks035_auefeld_seebuehne"):
        mb.register_solid_mat("GardenGravelDE", (0.70, 0.64, 0.52), 0.92, 0.0, 0.15)
        mb.register_solid_mat("GardenBedSoilDE", (0.20, 0.14, 0.09), 0.95, 0.0, 0.10)
        mb.register_solid_mat("StageTimberDE", (0.36, 0.25, 0.15), 0.82, 0.0, 0.20)
        mb.register_solid_mat("StageDarkTrussDE", (0.10, 0.12, 0.14), 0.45, 0.60, 0.40)
        mb.register_solid_mat("StageCanopyMembraneDE", (0.54, 0.57, 0.60), 0.52, 0.28, 0.42)
        mb.register_solid_mat("ReedBladeDE", (0.42, 0.46, 0.17), 0.86, 0.0, 0.12)
        mb.register_solid_mat("ReedDarkDE", (0.20, 0.31, 0.12), 0.88, 0.0, 0.12)
        mb.register_solid_mat("CattailBrownDE", (0.26, 0.15, 0.08), 0.90, 0.0, 0.10)
        # Cycle 5: wildflower meadow palette + boxwood trail badge in Auefeld
        mb.register_solid_mat("FloralBedCrimsonDE", (0.64, 0.09, 0.11), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedGoldDE", (0.86, 0.66, 0.10), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedPurpleDE", (0.38, 0.15, 0.56), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedPinkDE", (0.82, 0.34, 0.46), 0.84, 0.0, 0.16)
        mb.register_solid_mat("FloralBedWhiteDE", (0.88, 0.86, 0.80), 0.84, 0.0, 0.16)
        mb.register_solid_mat("BoxwoodTrimDE", (0.09, 0.23, 0.09), 0.88, 0.0, 0.12)
    if block_id == "ks035_schloss_hero":
        mb.register_solid_mat("StageTimberDE", (0.36, 0.25, 0.15), 0.82, 0.0, 0.20)
        # Cycle 5: NE hall skylight roof monitors (aluminum frame + solar glass)
        mb.register_solid_mat("GlasshouseMullionDE", (0.92, 0.93, 0.95), 0.30, 0.18, 0.52)
        mb.register_solid_mat("GlasshouseRoofGlassDE", (0.38, 0.60, 0.64), 0.14, 0.22, 0.70)


# ---------------------------------------------------------------------------
# Cycle 5: Heritage park lamp, wooden wayfinding trail post & wildflower meadow helpers
# ---------------------------------------------------------------------------

def add_park_heritage_lamp(scene, wx, wz, height=3.6, yaw=0.0):
    """Kassel park promenade heritage lamppost: deep-grounded cast iron green post, decorative collar, lantern housing & frosted glass globe."""
    gy = scene.ground_y(wx, wz)
    # Buried foundation pier + stepped octagonal cast-iron base
    add_world_cyl(scene, wx, wz, gy - 1.2, gy + 0.12, 0.14, "DarkMetalFrameDE", segs=8, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 0.10, gy + 0.34, 0.11, "ParkIronGreenDE", segs=8, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.34, gy + 0.56, 0.075, "ParkIronGreenDE", segs=8, cap_top=True)
    # Tapered cast-iron post shaft up to lantern collar
    add_world_cyl(scene, wx, wz, gy + 0.54, gy + height - 0.42, 0.042, "ParkIronGreenDE", segs=6, cap_top=False)
    # Decorative ring collar below lantern
    add_world_cyl(scene, wx, wz, gy + height - 0.44, gy + height - 0.34, 0.085, "ParkIronGreenDE", segs=8, cap_top=True)
    # Lantern base cup + glowing frosted glass lantern body (slightly wider) + metal corner frame ribs + pagoda cap
    add_world_cyl(scene, wx, wz, gy + height - 0.34, gy + height - 0.20, 0.14, "ParkIronGreenDE", segs=8, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + height - 0.20, gy + height + 0.16, 0.17, "ParkLampGlassDE", segs=8, cap_top=True)
    # 4 fine vertical lantern mullions + top cap & finial spike
    for ang_k in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        mx_ = wx + math.cos(ang_k) * 0.175
        mz_ = wz + math.sin(ang_k) * 0.175
        add_world_box(scene, mx_ - 0.018, gy + height - 0.22, mz_ - 0.018, mx_ + 0.018, gy + height + 0.18, mz_ + 0.018, "ParkIronGreenDE")
    add_world_cyl(scene, wx, wz, gy + height + 0.16, gy + height + 0.26, 0.215, "ParkIronGreenDE", segs=8, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + height + 0.26, gy + height + 0.44, 0.055, "ParkIronGreenDE", segs=6, cap_top=True)


def add_wayfinding_post(scene, wx, wz, yaw=0.0, with_accent="WayfindSignDE"):
    """Rustic German park trail wayfinding wooden trail post with chamfered cap, white direction blade signs & small route badge."""
    gy = scene.ground_y(wx, wz)
    ca, sa = math.cos(yaw), math.sin(yaw)
    # Deep grounded square oak post (buried -0.9m so zero levitation on slopes)
    add_world_box(scene, wx - 0.095, gy - 0.9, wz - 0.095, wx + 0.095, gy + 1.62, wz + 0.095, "StageTimberDE")
    # Small chamfered cap block + dark metal collar
    add_world_box(scene, wx - 0.13, gy + 1.62, wz - 0.13, wx + 0.13, gy + 1.69, wz + 0.13, "plinth_dark_de")
    add_world_box(scene, wx - 0.11, gy + 1.48, wz - 0.11, wx + 0.11, gy + 1.56, wz + 0.11, "ParkIronGreenDE")
    # Two directional wooden/white trail arrow sign blades pointing perpendicular directions
    for sgn_b, y_blade in ((1.0, gy + 1.34), (-1.0, gy + 1.16)):
        bx_dir, bz_dir = ca * sgn_b, sa * sgn_b
        nx_p, nz_p = -sa, ca
        p_in_x, p_in_z = wx + bx_dir * 0.08, wz + bz_dir * 0.08
        p_out_x, p_out_z = wx + bx_dir * 0.44, wz + bz_dir * 0.44
        # thin 3D white trail sign blade with pointing chevron tip
        add_world_box(scene, min(p_in_x, p_out_x) - abs(nx_p) * 0.055, y_blade - 0.085, min(p_in_z, p_out_z) - abs(nz_p) * 0.055,
                      max(p_in_x, p_out_x) + abs(nx_p) * 0.055, y_blade + 0.085, max(p_in_z, p_out_z) + abs(nz_p) * 0.055, with_accent)
    # Small dark route-number square badge plate below blades
    add_world_box(scene, wx - 0.065, gy + 0.90, wz - 0.065, wx + 0.065, gy + 1.02, wz + 0.065, "DarkMetalFrameDE")


def add_wildflower_meadow_patch(scene, cx, cz, radius=2.4, seed=1, accent_a="FloralBedPurpleDE", accent_b="FloralBedGoldDE"):
    """Low ground-hugging lush wildflower meadow patch (organic irregular low grass base + layered flower dots, zero levitation)."""
    rng_m = random.Random(seed * 97 + 17)
    # Sample center ground; check patch does not overlap water or asphalt before emitting
    for a_i in range(10):
        ang = 2.0 * math.pi * a_i / 10.0
        px_, pz_ = cx + math.cos(ang) * radius * 0.85, cz + math.sin(ang) * radius * 0.85
        if is_live_water(px_, pz_) or _has_asphalt_pad(scene, px_, pz_, pad=0.5):
            return False
    # Irregular low meadow grass skirt (conforms to terrain per vertex, buried 0.18m edge)
    n_rim = 10
    rim_pts = []
    for k in range(n_rim):
        ang = 2.0 * math.pi * k / n_rim
        rr = radius * (0.78 + 0.30 * rng_m.random())
        px_, pz_ = cx + math.cos(ang) * rr, cz + math.sin(ang) * rr
        rpm = radius * (0.36 + 0.18 * rng_m.random())
        rim_pts.append((px_, pz_, px_ * 0.65 + cx * 0.35, pz_ * 0.65 + cz * 0.35, rpm))
    cy_ = scene.ground_y(cx, cz)
    c_top = scene.to_local(cx, cy_ + 0.14, cz)
    for k in range(n_rim):
        k2 = (k + 1) % n_rim
        x1, z1, ix1, iz1, r1 = rim_pts[k]
        x2, z2, ix2, iz2, r2 = rim_pts[k2]
        y1 = scene.ground_y(x1, z1)
        y2 = scene.ground_y(x2, z2)
        y_mid = 0.5 * (y1 + y2)
        # Outer buried ground-hugging rim strip (grass) + raised lush inner mound (meadow green)
        o1 = scene.to_local(x1, y1 - 0.14, z1)
        o2 = scene.to_local(x2, y2 - 0.14, z2)
        t1 = scene.to_local(ix1, y1 + 0.16, iz1)
        t2 = scene.to_local(ix2, y2 + 0.16, iz2)
        scene.mesh.add_quad_auto_uv(o1, o2, t2, t1, "MeadowGrassDE", force_up=True)
        scene.mesh.add_quad_auto_uv(t1, t2, c_top, c_top, "MeadowGrassDE", force_up=True)
        # A tiny low flower cushion cluster on each rim sector alternating purple/gold/white/crimson
        if k % 2 == 0:
            f_ang = 2.0 * math.pi * (k + 0.5) / n_rim
            fx_ = cx + math.cos(f_ang) * radius * 0.48
            fz_ = cz + math.sin(f_ang) * radius * 0.48
            fy_ = scene.ground_y(fx_, fz_)
            fmat = (accent_a, accent_b, "FloralBedWhiteDE", "FloralBedCrimsonDE")[(k // 2 + seed) % 4]
            add_world_cyl(scene, fx_, fz_, fy_ - 0.08, fy_ + 0.24 + 0.06 * (k % 2), 0.42 + 0.08 * (k % 2), fmat, segs=6, cap_top=True)
    return True


# ---------------------------------------------------------------------------
# Cycle 5: Bespoke NE 2,489 m2 commercial hall (way/1552794919) with ear-clipped concave flat roof,
# ribbon glazing, loading bays, fascia signage & rooftop solar/HVAC
# ---------------------------------------------------------------------------

def _face_frame(p0_xz, p1_xz, y_base, y_top):
    """Local facade coordinate frame for vertical wall face (matches mapkit.architecture)."""
    x0, z0 = float(p0_xz[0]), float(p0_xz[1])
    dx = float(p1_xz[0]) - x0
    dz = float(p1_xz[1]) - z0
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx_out, nz_out = -uz, ux
    return {"p0": (x0, z0), "ux": ux, "uz": uz, "nx": nx_out, "nz": nz_out, "L": L,
            "y_base": float(y_base), "y_top": float(y_top)}


def _face_pt(frame, u, y, out_d=0.0):
    p0x, p0z = frame["p0"]
    return (p0x + frame["ux"] * u + frame["nx"] * out_d, float(y),
            p0z + frame["uz"] * u + frame["nz"] * out_d)


def _emit_face_quad(scene, frame, u0, u1, y0, y1, out_d, mat_name, uv_rect=None, smooth=False):
    """Emit wall-plane quad with guaranteed outward normal (+n_out)."""
    p_bl_w = _face_pt(frame, u0, y0, out_d)
    p_br_w = _face_pt(frame, u1, y0, out_d)
    p_tr_w = _face_pt(frame, u1, y1, out_d)
    p_tl_w = _face_pt(frame, u0, y1, out_d)
    bl = scene.to_local(*p_bl_w)
    br = scene.to_local(*p_br_w)
    tr = scene.to_local(*p_tr_w)
    tl = scene.to_local(*p_tl_w)
    onx = frame["nx"]
    ony = -frame["nz"]
    e1 = (br[0] - bl[0], br[1] - bl[1], br[2] - bl[2])
    e2 = (tl[0] - bl[0], tl[1] - bl[1], tl[2] - bl[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    uv_m = float(scene.mesh.uv_meters)
    du = (u1 - u0) / uv_m
    dv = (y1 - y0) / uv_m
    if uv_rect is None:
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    else:
        uu0, vv0, uu1, vv1 = uv_rect
        uvs = [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)]
    if fnx * onx + fny * ony >= 0.0:
        pts = (bl, br, tr, tl)
    else:
        pts = (bl, tl, tr, br)
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=smooth)


def _ear_clip_triangles(poly_xz):
    """Ear-clipping triangulation for simple concave polygon in world XZ."""
    pts_ = [(x, -z, i) for i, (x, z) in enumerate(poly_xz)]
    a2 = sum(pts_[i][0] * pts_[(i + 1) % len(pts_)][1] - pts_[(i + 1) % len(pts_)][0] * pts_[i][1] for i in range(len(pts_)))
    if a2 < 0:
        pts_ = list(reversed(pts_))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def in_tri(p, a, b, c):
        return cross(a, b, p) >= -1e-7 and cross(b, c, p) >= -1e-7 and cross(c, a, p) >= -1e-7

    V = list(range(len(pts_)))
    tris = []
    guard = 0
    while len(V) > 3 and guard < 1000:
        guard += 1
        m = len(V)
        ear = False
        for i in range(m):
            i0, i1, i2 = V[(i - 1) % m], V[i], V[(i + 1) % m]
            a, b, c = pts_[i0], pts_[i1], pts_[i2]
            if cross(a, b, c) <= 1e-7:
                continue
            ok = True
            for j in V:
                if j in (i0, i1, i2):
                    continue
                if in_tri(pts_[j], a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((poly_xz[pts_[i0][2]], poly_xz[pts_[i1][2]], poly_xz[pts_[i2][2]]))
                V.pop(i)
                ear = True
                break
        if not ear:
            return []
    if len(V) == 3:
        tris.append((poly_xz[pts_[V[0]][2]], poly_xz[pts_[V[1]][2]], poly_xz[pts_[V[2]][2]]))
    return tris


def add_ne_hall(scene):
    """Cycle 5: bespoke 2,489 m2 NE commercial hall (way/1552794919, 13-vertex concave U-courtyard plan):
    buried stepped base, true ear-clipped concave flat roof with perimeter parapet, ribbon glazing bands,
    loading dock bays with roller doors & bollards, rooftop solar array, chiller/HVAC units, stair bulkhead & signage."""
    poly_w = [
        (5219.13, -5280.88), (5275.01, -5281.91), (5275.06, -5279.07), (5314.19, -5279.78),
        (5337.65, -5267.50), (5321.82, -5237.43), (5306.22, -5245.61), (5315.54, -5263.30),
        (5274.28, -5262.55), (5274.19, -5267.58), (5233.21, -5266.83), (5233.71, -5240.16),
        (5219.87, -5239.92),
    ]
    ar = ensure_ccw(poly_w)
    n = len(ar)
    cx, cz = 5276.91, -5262.50
    # Lowest ground under footprint ~157.4m; eave ~168.8m (~11.4m visible wall on downhill side, 8.2m on uphill west)
    gy_min = 157.40
    y_skirt = gy_min - 1.6
    y_plinth_top = 159.90  # ~158.0..160.8 local ground averaged
    y_eave = 168.75
    y_parapet = y_eave + 0.55
    y_deck = y_eave + 0.16

    # Build face frames matching BuildingHandle convention
    faces = []
    for i in range(n):
        fr = _face_frame(ar[i], ar[(i + 1) % n], y_plinth_top, y_eave)
        faces.append(fr)

    # 1. Buried stepped foundation plinth & solid hall wall shell (plinth dark concrete base to gy_min-1.6)
    for i in range(n):
        fr = faces[i]
        _emit_face_quad(scene, fr, -0.04, fr["L"] + 0.04, y_skirt, y_plinth_top, 0.04, "concrete_conc")
        _emit_face_quad(scene, fr, 0.0, fr["L"], y_plinth_top, y_eave, 0.0, "plaster_cream_de")
        # Vertical expansion-joint / precast concrete pilaster bands every ~7m along hall walls
        L_e = fr["L"]
        n_bays = max(1, int(round(L_e / 7.2)))
        for k in range(n_bays + 1):
            uk = L_e * k / n_bays
            u0_ = max(0.0, uk - 0.22)
            u1_ = min(L_e, uk + 0.22)
            if u1_ - u0_ < 0.1:
                continue
            _emit_face_quad(scene, fr, u0_, u1_, y_plinth_top, y_eave, 0.09, "plaster_grey_de")
        # Dark metal roof cornice / gutter fascia band
        _emit_face_quad(scene, fr, 0.0, L_e, y_eave - 0.16, y_eave, 0.10, "plinth_dark_de")
        # Concrete water-table / plinth cap band
        _emit_face_quad(scene, fr, 0.0, L_e, y_plinth_top - 0.14, y_plinth_top + 0.10, 0.07, "plaster_grey_de")

    # 2. Flat roof parapet & TRUE ear-clipped concave roof deck (fixes Cycle 4 concave fan gap!)
    inset = 0.28
    inner_pts = []
    for i in range(n):
        fr = faces[i]
        fprev = faces[(i - 1) % n]
        px, pz = fr["p0"]
        inner_pts.append((px - fr["nx"] * inset - fprev["nx"] * inset, pz - fr["nz"] * inset - fprev["nz"] * inset))
    for i in range(n):
        fr = faces[i]
        _emit_face_quad(scene, fr, 0.0, fr["L"], y_eave, y_parapet, 0.14, "plaster_grey_de")
        # metal parapet coping cap strip
        p0_o = _face_pt(fr, 0.0, y_parapet, 0.14)
        p1_o = _face_pt(fr, fr["L"], y_parapet, 0.14)
        p0_i = _face_pt(fr, 0.0, y_parapet, -inset + 0.02)
        p1_i = _face_pt(fr, fr["L"], y_parapet, -inset + 0.02)
        lo0 = scene.to_local(*p0_o); lo1 = scene.to_local(*p1_o)
        li1 = scene.to_local(*p1_i); li0 = scene.to_local(*p0_i)
        e1 = (lo1[0] - lo0[0], lo1[1] - lo0[1])
        e2 = (li0[0] - lo0[0], li0[1] - lo0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts = (lo0, lo1, li1, li0)
        else:
            pts = (lo0, li0, li1, lo1)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "plinth_dark_de", smooth=False)
        _emit_face_quad(scene, fr, -inset + 0.02, fr["L"] + inset - 0.02, y_deck, y_parapet, -inset + 0.02, "plaster_grey_de")
    # Ear-clipped concave flat roof deck triangles
    tris = _ear_clip_triangles(inner_pts)
    if not tris:
        tris = _ear_clip_triangles(ar)
    for (a, b, c) in tris:
        la = scene.to_local(a[0], y_deck, a[1])
        lb = scene.to_local(b[0], y_deck, b[1])
        lc = scene.to_local(c[0], y_deck, c[1])
        # Check upward winding (in Blender local Z-up: (lb-la) x (lc-la) z component)
        e1 = (lb[0] - la[0], lb[1] - la[1])
        e2 = (lc[0] - la[0], lc[1] - la[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts_t = (la, lb, lc)
        else:
            pts_t = (la, lc, lb)
        idxs = [scene.mesh.add_vert(*p) for p in pts_t]
        uvs_t = [(p[0] / 2.5, p[1] / 2.5) for p in pts_t]
        scene.mesh.add_face(idxs, "FlatRoofPaleDE", uvs=uvs_t, smooth=False)

    # 3. Street-level & courtyard facade articulation: ribbon glazing, loading bays, signage
    # Street-facing N edge (idx 11: L=55.9m along z~-5281 facing North toward Bosestrasse/Lily-Braun; downhill visible from nursery)
    # Courtyard faces: edge 2 (south-facing wall of north wing, z~-5267), edge 4 (south-facing wall of south wing, z~-5262.5),
    # edge 12 (west street-facing wall along Lily-Braun, x~5219.5, facing West).
    # Also edge 0 (short south/SE wall x 5219.9..5233.7), edge 1 (inner courtyard east-facing wall x~5233.6).
    def _emit_ribbon_glazing(fr, u_start, u_end, y_lo, y_hi, n_bays):
        """Modern commercial ribbon glazing strip with dark-metal frame surround, 3D mullions & reflective THA7 panes."""
        if u_end - u_start < 1.2:
            return
        # Dark metal recessed frame outer surround
        _emit_face_quad(scene, fr, u_start - 0.12, u_end + 0.12, y_lo - 0.14, y_hi + 0.14, 0.07, "DarkMetalFrameDE")
        # Glass panes
        _emit_face_quad(scene, fr, u_start, u_end, y_lo, y_hi, 0.09, "THA7WindowAtlasDE")
        # Top & bottom aluminum frame rails
        _emit_face_quad(scene, fr, u_start, u_end, y_hi - 0.09, y_hi + 0.04, 0.12, "WhiteFrameDE")
        _emit_face_quad(scene, fr, u_start, u_end, y_lo - 0.04, y_lo + 0.09, 0.12, "WhiteFrameDE")
        # Vertical mullions dividing ribbon panes
        for k in range(n_bays + 1):
            uk = u_start + (u_end - u_start) * k / max(1, n_bays)
            _emit_face_quad(scene, fr, max(u_start, uk - 0.06), min(u_end, uk + 0.06), y_lo, y_hi, 0.13, "WhiteFrameDE")
        # Horizontal mid transom
        ym = 0.5 * (y_lo + y_hi)
        _emit_face_quad(scene, fr, u_start, u_end, ym - 0.045, ym + 0.045, 0.12, "WhiteFrameDE")

    def _emit_loading_bay(fr, uc, y_lo):
        """Commercial loading bay: steel roller shutter door, concrete frame pilasters, yellow/black dock bumper, concrete apron & bollard shield."""
        bw = 1.75
        bh = 2.75
        u0_, u1_ = uc - bw * 0.5, uc + bw * 0.5
        # Concrete door surround frame
        _emit_face_quad(scene, fr, u0_ - 0.24, u1_ + 0.24, y_lo - 0.10, y_lo + bh + 0.28, 0.08, "concrete_conc")
        # Steel roller shutter panel (GarageDoorPanelDE)
        _emit_face_quad(scene, fr, u0_, u1_, y_lo, y_lo + bh, 0.11, "GarageDoorPanelDE")
        # Horizontal slat ribs across shutter
        for si in range(7):
            ys_ = y_lo + 0.22 + si * 0.37
            _emit_face_quad(scene, fr, u0_ + 0.03, u1_ - 0.03, ys_, ys_ + 0.055, 0.145, "DarkMetalFrameDE")
        # Concrete dock apron slab extending 1.8m out at ground level (buried -0.35m)
        apr_cx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 1.15
        apr_cz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 1.15
        gy_ap = scene.ground_y(apr_cx, apr_cz)
        # oriented apron using face frame orientation
        c_pts = []
        for du, dd in ((-bw * 0.72, 0.05), (bw * 0.72, 0.05), (bw * 0.72, 1.85), (-bw * 0.72, 1.85)):
            wx_ = fr["p0"][0] + fr["ux"] * (uc + du) + fr["nx"] * dd
            wz_ = fr["p0"][1] + fr["uz"] * (uc + du) + fr["nz"] * dd
            c_pts.append((wx_, wz_, scene.ground_y(wx_, wz_)))
        ctr_ap = scene.to_local(apr_cx, gy_ap + 0.10, apr_cz)
        for k in range(4):
            a_ = c_pts[k]; b_ = c_pts[(k + 1) % 4]
            p0_ = scene.to_local(a_[0], a_[2] + 0.10, a_[1])
            p1_ = scene.to_local(b_[0], b_[2] + 0.10, b_[1])
            scene.mesh.add_quad_auto_uv(p0_, p1_, ctr_ap, ctr_ap, "concrete_conc", force_up=True)
            # skirt edge down
            p0b_ = scene.to_local(a_[0], a_[2] - 0.35, a_[1])
            p1b_ = scene.to_local(b_[0], b_[2] - 0.35, b_[1])
            scene.mesh.add_quad_auto_uv(p0b_, p1b_, p1_, p0_, "concrete_conc")
        # Yellow-and-black rubber dock bumper pads at u0+0.15 & u1-0.15 at y_lo+0.75
        for du_b in (u0_ + 0.22, u1_ - 0.22):
            _emit_face_quad(scene, fr, du_b - 0.14, du_b + 0.14, y_lo + 0.55, y_lo + 0.62, 0.17, "RM_ZebraWhiteDE")
        # Small yellow warning stripe strip header above roller shutter
        _emit_face_quad(scene, fr, u0_ - 0.15, u1_ + 0.15, y_lo + bh + 0.08, y_lo + bh + 0.20, 0.12, "FloralBedGoldDE")

    # --- Edge 11 (North street-facing wall along z~-5281, L=55.9m): continuous ribbon glazing upper + loading bays east/center + main entry canopy ---
    fr11 = faces[11]
    L11 = fr11["L"]
    # Upper ribbon glazing band across north wall
    _emit_ribbon_glazing(fr11, 2.5, L11 - 2.5, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=8)
    # Lower ribbon glazing band on west half (3.0..22.5m)
    _emit_ribbon_glazing(fr11, 3.0, 21.5, y_plinth_top + 1.35, y_plinth_top + 2.85, n_bays=4)
    # Three loading dock bays along north street frontage east of entry (u = 26..48m)
    gy_north = scene.ground_y(5250.0, -5281.5)
    for u_bay in (27.5, 35.5, 43.5):
        _emit_loading_bay(fr11, u_bay, gy_north + 0.12)
    # Main commercial entrance vestibule & projecting steel canopy + fascia signboard at u=11.5m (facing Bosestrasse/nurseys)
    u_ent = 11.5
    y_ent_lo = gy_north + 0.10
    # glazed double-door portal
    _emit_face_quad(scene, fr11, u_ent - 1.65, u_ent + 1.65, y_ent_lo - 0.05, y_ent_lo + 2.85, 0.10, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr11, u_ent - 1.45, u_ent + 1.45, y_ent_lo + 0.06, y_ent_lo + 2.65, 0.12, "THA7WindowAtlasDE")
    _emit_face_quad(scene, fr11, u_ent - 0.05, u_ent + 0.05, y_ent_lo + 0.06, y_ent_lo + 2.65, 0.15, "WhiteFrameDE")
    _emit_face_quad(scene, fr11, u_ent - 1.45, u_ent + 1.45, y_ent_lo + 2.10, y_ent_lo + 2.22, 0.15, "WhiteFrameDE")
    # projecting entrance canopy slab (4.8m wide x 1.7m deep)
    p_can0 = scene.to_local(fr11["p0"][0] + fr11["ux"] * (u_ent - 2.3) + fr11["nx"] * 0.05,
                            y_ent_lo + 3.35, fr11["p0"][1] + fr11["uz"] * (u_ent - 2.3) + fr11["nz"] * 0.05)
    p_can1 = scene.to_local(fr11["p0"][0] + fr11["ux"] * (u_ent + 2.3) + fr11["nx"] * 0.05,
                            y_ent_lo + 3.35, fr11["p0"][1] + fr11["uz"] * (u_ent + 2.3) + fr11["nz"] * 0.05)
    p_can2 = scene.to_local(fr11["p0"][0] + fr11["ux"] * (u_ent + 2.3) + fr11["nx"] * 1.75,
                            y_ent_lo + 3.18, fr11["p0"][1] + fr11["uz"] * (u_ent + 2.3) + fr11["nz"] * 1.75)
    p_can3 = scene.to_local(fr11["p0"][0] + fr11["ux"] * (u_ent - 2.3) + fr11["nx"] * 1.75,
                            y_ent_lo + 3.18, fr11["p0"][1] + fr11["uz"] * (u_ent - 2.3) + fr11["nz"] * 1.75)
    scene.mesh.add_quad_auto_uv(p_can0, p_can1, p_can2, p_can3, "plaster_grey_de", force_up=True)
    # canopy front fascia strip + 2 slim steel support posts
    scene.mesh.add_quad_auto_uv(p_can3, p_can2, p_can2, p_can3, "DarkMetalFrameDE")
    for u_post in (u_ent - 2.05, u_ent + 2.05):
        px_p = fr11["p0"][0] + fr11["ux"] * u_post + fr11["nx"] * 1.55
        pz_p = fr11["p0"][1] + fr11["uz"] * u_post + fr11["nz"] * 1.55
        gy_p = scene.ground_y(px_p, pz_p)
        add_world_cyl(scene, px_p, pz_p, gy_p - 0.9, y_ent_lo + 3.20, 0.055, "DarkMetalFrameDE", segs=6, cap_top=False)
    # Fascia signage band across north street frontage above entrance / bays (texture via make_shop_sign_tex)
    sign_key = scene.mat_bank.make_shop_sign_tex("GARTEN- & HANDELSHOF", bg_rgb=(26, 52, 44), fg_rgb=(244, 244, 236))
    # 11m long x 1.0m tall sign fascia projecting 0.18m proud above entrance bay (u 6.5..18.5m)
    _emit_face_quad(scene, fr11, 6.5, 18.5, y_ent_lo + 3.55, y_ent_lo + 4.55, 0.16, sign_key)
    _emit_face_quad(scene, fr11, 6.4, 18.6, y_ent_lo + 3.47, y_ent_lo + 3.55, 0.20, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr11, 6.4, 18.6, y_ent_lo + 4.55, y_ent_lo + 4.63, 0.20, "DarkMetalFrameDE")
    # secondary warehouse sign over loading bays (u 24.5..47.5m)
    sign_key2 = scene.mat_bank.make_shop_sign_tex("LOGISTIK NORD", bg_rgb=(42, 46, 52), fg_rgb=(242, 240, 232))
    _emit_face_quad(scene, fr11, 24.5, 47.5, y_ent_lo + 4.15, y_ent_lo + 4.95, 0.15, sign_key2)

    # --- Edge 12 (West street-facing wall along Lily-Braun-Str, L=41.0m): ribbon glazing bands + 2 loading bays + side entry ---
    fr12 = faces[12]
    L12 = fr12["L"]
    _emit_ribbon_glazing(fr12, 2.2, L12 - 2.2, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=6)
    _emit_ribbon_glazing(fr12, 9.0, 32.0, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=5)
    _emit_ribbon_glazing(fr12, 2.5, 7.5, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=1)
    # side service loading door near south-west downhill corner
    gy_west = scene.ground_y(5219.0, -5272.0)
    _emit_loading_bay(fr12, 35.0, gy_west + 0.12)

    # --- Edge 4 (Inner courtyard south-facing wall of east wing, L=41.3m along z~-5262.5): loading bays + ribbon glazing ---
    fr4 = faces[4]
    L4 = fr4["L"]
    _emit_ribbon_glazing(fr4, 2.2, L4 - 2.2, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=6)
    _emit_ribbon_glazing(fr4, 2.5, 13.0, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=2)
    gy_ctr = scene.ground_y(5294.0, -5261.0)
    for u_cbay in (18.0, 26.0, 34.0):
        _emit_loading_bay(fr4, u_cbay, gy_ctr + 0.12)

    # --- Edge 2 (Inner courtyard south-facing wall of north wing, L=41.0m along z~-5267.1): ribbon glazing + 2 bays ---
    fr2 = faces[2]
    L2 = fr2["L"]
    _emit_ribbon_glazing(fr2, 2.2, L2 - 2.2, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=6)
    _emit_ribbon_glazing(fr2, 3.0, 18.0, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=3)
    gy_ctr2 = scene.ground_y(5254.0, -5266.5)
    for u_nbay in (26.0, 34.0):
        _emit_loading_bay(fr2, u_nbay, gy_ctr2 + 0.12)

    # --- Edge 0 (short south-facing wall x 5219.9..5233.7): ribbon glazing + side door ---
    fr0 = faces[0]
    L0 = fr0["L"]
    _emit_ribbon_glazing(fr0, 1.8, L0 - 1.8, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=2)
    _emit_ribbon_glazing(fr0, 2.0, L0 - 2.0, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=2)

    # --- Edge 1 (inner courtyard west wing east-facing wall x~5233.6): ribbon glazing ---
    fr1 = faces[1]
    L1 = fr1["L"]
    _emit_ribbon_glazing(fr1, 2.2, L1 - 2.2, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=4)
    _emit_ribbon_glazing(fr1, 3.0, L1 - 3.0, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=3)

    # --- Edge 6 & 7 (east/southeast outer facades): ribbon glazing + 1 loading bay on edge 7 ---
    for ei_o in (6, 7):
        fro = faces[ei_o]
        Lo = fro["L"]
        _emit_ribbon_glazing(fro, 2.0, Lo - 2.0, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=max(2, int(round(Lo / 6.5))))
        _emit_ribbon_glazing(fro, 2.5, Lo - 2.5, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=max(2, int(round(Lo / 7.5))))

    # --- Edge 8 & 9 (north-east outer facades): ribbon glazing ---
    for ei_n in (8, 9):
        frn = faces[ei_n]
        Ln = frn["L"]
        _emit_ribbon_glazing(frn, 2.0, Ln - 2.0, y_plinth_top + 4.45, y_plinth_top + 6.15, n_bays=max(2, int(round(Ln / 6.5))))
        _emit_ribbon_glazing(frn, 2.5, Ln - 2.5, y_plinth_top + 1.45, y_plinth_top + 2.95, n_bays=max(2, int(round(Ln / 8.0))))

    # 4. Rooftop equipment strictly inside the ear-clipped concave deck polygon (verified):
    #    - 14 tilted-panel photovoltaic solar arrays in 2 rows along the long south wing roof
    #    - 5 rooftop skylight strips
    #    - 4 commercial HVAC chiller/air-handling units + rooftop stair-access bulkhead penthouse
    y_sr = y_deck + 0.16
    def _roof_rect(xc, zc, w, d):
        x0_, x1_ = xc - w * 0.5, xc + w * 0.5
        z0_, z1_ = zc - d * 0.5, zc + d * 0.5
        return x0_, z0_, x1_, z1_
    # Solar arrays row A (9 panels) and row B (7 panels) on the south wing & west wing roofs
    for (sx_c, sz_c) in (
        [(5240, -5276.4), (5250, -5276.4), (5298, -5276.4), (5308, -5276.4)]
        + [(5240 + 10 * k, -5272.9) for k in range(7)]
    ):
        x0_, z0_, x1_, z1_ = _roof_rect(sx_c, sz_c, 7.6, 1.85)
        # dark solar panel plate + galvanized frame rails & mid divider
        add_world_box(scene, x0_, y_sr, z0_, x1_, y_sr + 0.14, z1_, "SolarPanelDE")
        add_world_box(scene, x0_, y_sr + 0.12, z0_ - 0.05, x1_, y_sr + 0.20, z0_ + 0.05, "GalvSteelDE")
        add_world_box(scene, x0_, y_sr + 0.12, z1_ - 0.05, x1_, y_sr + 0.20, z1_ + 0.05, "GalvSteelDE")
        add_world_box(scene, sx_c - 0.04, y_sr + 0.12, z0_, sx_c + 0.04, y_sr + 0.20, z1_, "GalvSteelDE")
    # Skylight roof monitors (glass prism strips with white aluminum frames)
    for (kx_c, kz_c, kw, kd) in ((5262, -5276.4, 3.0, 1.4), (5276, -5276.4, 3.0, 1.4),
                                 (5284, -5257.5, 3.2, 1.6), (5294, -5257.5, 3.2, 1.6), (5304, -5257.5, 3.2, 1.6)):
        x0_, z0_, x1_, z1_ = _roof_rect(kx_c, kz_c, kw, kd)
        add_world_box(scene, x0_, y_deck, z0_, x1_, y_deck + 0.32, z1_, "GlasshouseMullionDE")
        add_world_box(scene, x0_ + 0.16, y_deck + 0.32, z0_ + 0.14, x1_ - 0.16, y_deck + 0.44, z1_ - 0.14, "GlasshouseRoofGlassDE")
    # HVAC / chiller plant units (ribbed rooftop housings + fan grilles)
    for (hx_c, hz_c, hw, hd) in ((5226.2, -5268.0, 3.0, 2.4), (5226.2, -5260.0, 3.0, 2.4),
                                 (5226.2, -5252.0, 3.0, 2.4), (5318.0, -5262.5, 2.8, 2.2)):
        x0_, z0_, x1_, z1_ = _roof_rect(hx_c, hz_c, hw, hd)
        add_world_box(scene, x0_, y_deck, z0_, x1_, y_deck + 1.38, z1_, "plaster_grey_de")
        add_world_box(scene, x0_ - 0.08, y_deck + 1.38, z0_ - 0.08, x1_ + 0.08, y_deck + 1.48, z1_ + 0.08, "DarkMetalFrameDE")
        # twin circular fan exhaust rings on top
        for fxo in (-0.72, 0.72):
            add_world_cyl(scene, hx_c + fxo, hz_c, y_deck + 1.48, y_deck + 1.58, 0.46, "DarkMetalFrameDE", segs=8, cap_top=True)
    # Stair-access roof bulkhead penthouse on west wing
    add_world_box(scene, 5224.5, y_deck, -5247.4, 5228.0, y_deck + 2.55, -5242.2, "plaster_cream_de")
    add_world_box(scene, 5224.2, y_deck + 2.55, -5247.7, 5228.3, y_deck + 2.74, -5241.9, "concrete_conc")
    add_world_box(scene, 5227.95, y_deck + 0.04, -5245.5, 5228.15, y_deck + 2.14, -5244.1, "DarkMetalFrameDE")

    # 5. Ground-level perimeter loading dock apron / bollard line along north + courtyard bays
    for bx_d in (5234.5, 5243.5, 5251.5, 5259.5, 5267.5, 5275.5, 5283.5):
        gy_b = scene.ground_y(bx_d, -5283.4)
        add_world_cyl(scene, bx_d, -5283.4, gy_b - 0.6, gy_b + 0.92, 0.085, "DarkMetalFrameDE", segs=6, cap_top=True)
        add_world_cyl(scene, bx_d, -5283.4, gy_b + 0.72, gy_b + 0.92, 0.095, "RM_ZebraWhiteDE", segs=6, cap_top=True)

    # Register collision box (exact footprint)
    scene.register_collision_box(
        box_id="ks035_ne_hall",
        kind="building",
        cx=cx, cz=cz,
        length=118.27, width=45.28, yaw_deg=-0.99,
        base_y=gy_min, height=(y_parapet - gy_min),
        footprint_xz=[[float(p[0]), float(p[1])] for p in ar],
    )


def add_glasshouse(scene, poly_w, height_m=4.4, ridge_h=2.1, wall_h=1.15, kind="range", seed=1):
    """Bespoke historic Botanischer Garten glasshouse: masonry plinth, deep botanical glazing, interior foliage silhouettes & pale steel mullions."""
    mull_mat = "GlasshouseHeroMullionDE" if kind in ("range", "kaktus") else "GlasshouseMullionDE"
    poly = ensure_ccw([(float(p[0]), float(p[1])) for p in poly_w])
    if len(poly) > 3 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 0.15:
        poly = poly[:-1]
    if len(poly) < 3:
        return
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    gy = sample_ground_y(scene.fsb, cx, cz)
    y_skirt = gy - 1.4
    y_wall_top = gy + wall_h
    y_eave = gy + height_m
    y_ridge = y_eave + ridge_h
    rng_gh = random.Random(seed * 131 + 7)

    # Buried masonry plinth + brick base course (grounded to -1.4m)
    add_world_box(scene, x0, y_skirt, z0, x1, y_wall_top, z1, "brick_sand_de")
    # Cycle 5: recess interior core deeper behind translucent glazing so tropical foliage silhouettes read in 3D
    inset_core = 1.15 if (x1 - x0) > 16.0 else 0.65
    add_world_box(scene, x0 + inset_core, y_wall_top - 0.05, z0 + inset_core,
                  x1 - inset_core, y_eave - 0.35, z1 - inset_core, "GlasshouseInteriorGreenDE")
    # Deeper lush emerald canopy layer inside upper interior (visible behind palm silhouettes)
    add_world_box(scene, x0 + inset_core + 0.45, y_wall_top + 0.85, z0 + inset_core + 0.45,
                  x1 - inset_core - 0.45, y_eave - 0.45, z1 - inset_core - 0.45, "GlasshouseFoliageDE")
    # Glazed upper walls along all 4 sides (deep botanical blue-green glass)
    n_x = max(2, int((x1 - x0) / 3.2))
    n_z = max(2, int((z1 - z0) / 3.2))
    for zface in (z0, z1):
        add_wall_quad(scene, (x0, zface), (x1, zface), y_wall_top, y_eave, "GlasshouseGlazingDE")
    for xface in (x0, x1):
        add_wall_quad(scene, (xface, z0), (xface, z1), y_wall_top, y_eave, "GlasshouseGlazingDE")

    # Cycle 5: dense, taller 3D tropical palm / broadleaf silhouettes visible inside main glasshouse glazing bays
    def _add_palm_silhouette(px, pz, h_tr, h_crown, n_fr, fr_len, mat_tr, mat_lf, leaf_seed=0):
        """Slender palm trunk + arching radiating frond blades inside glasshouse bay."""
        rng_p = random.Random(leaf_seed * 71 + 13)
        add_world_cyl(scene, px, pz, y_wall_top - 0.06, y_wall_top + h_tr + h_crown * 0.85,
                      0.085 if h_tr > 1.3 else 0.065, mat_tr, segs=5, cap_top=False)
        # Frond crown apex slightly arched
        y_cr = y_wall_top + min(h_tr + h_crown * 0.80, (y_eave - y_wall_top) * 0.92)
        for fi in range(n_fr):
            ang = 2.0 * math.pi * (fi + 0.35 * rng_p.random()) / n_fr
            ca, sa = math.cos(ang), math.sin(ang)
            nx_f, nz_f = -sa, ca
            fl = fr_len * (0.78 + 0.34 * rng_p.random())
            droop = 0.34 * fl
            # Frond mid-rib + tapered diamond blade (quad split into tapered kite) in vertical-horizontal plane
            p0 = scene.to_local(px, y_cr, pz)
            p_mid = scene.to_local(px + ca * fl * 0.52, y_cr + 0.16 * fl, pz + sa * fl * 0.52)
            p_tip = scene.to_local(px + ca * fl, y_cr + 0.16 * fl - droop, pz + sa * fl)
            w_f = 0.24 * fl * 0.42
            p_l = scene.to_local(px + ca * fl * 0.46 + nx_f * w_f, y_cr + 0.08 * fl, pz + sa * fl * 0.46 + nz_f * w_f)
            p_r = scene.to_local(px + ca * fl * 0.46 - nx_f * w_f, y_cr + 0.08 * fl, pz + sa * fl * 0.46 - nz_f * w_f)
            idxs = [scene.mesh.add_vert(p[0], p[1], p[2]) for p in (p0, p_l, p_mid, p_r, p_tip)]
            scene.mesh.add_face((idxs[0], idxs[1], idxs[2]), mat_lf, uvs=[(0.5, 0.0), (0.0, 0.55), (0.5, 0.6)])
            scene.mesh.add_face((idxs[0], idxs[2], idxs[3]), mat_lf, uvs=[(0.5, 0.0), (0.5, 0.6), (1.0, 0.55)])
            scene.mesh.add_face((idxs[1], idxs[4], idxs[2]), mat_lf, uvs=[(0.0, 0.55), (0.5, 1.0), (0.5, 0.6)])
            scene.mesh.add_face((idxs[2], idxs[4], idxs[3]), mat_lf, uvs=[(0.5, 0.6), (0.5, 1.0), (1.0, 0.55)])

    if kind == "range":
        # 26 tall interior palms lining north & south glazing walls plus staggered inner double row
        n_palm = 26
        for pi in range(n_palm):
            fx_p = x0 + 1.6 + (x1 - x0 - 3.2) * pi / max(1, n_palm - 1)
            # main outer row right behind glazing (alternating N/S walls) + inner staggers
            pz_p = (z1 - 1.25) if (pi % 2 == 0) else (z0 + 1.25)
            lf_mat = "GlasshouseFoliageLightDE" if pi % 3 != 0 else "GlasshouseFoliageCanopyDE"
            _add_palm_silhouette(fx_p, pz_p, h_tr=1.55 + 0.35 * (pi % 2), h_crown=1.35, n_fr=6,
                                 fr_len=1.15 + 0.18 * (pi % 3), mat_tr="GlasshousePalmTrunkDE",
                                 mat_lf=lf_mat, leaf_seed=pi + seed * 37)
        # 8 lower lush tropical understory broadleaf clusters behind glazing bays
        for ui in range(8):
            ux_p = x0 + 4.0 + (x1 - x0 - 8.0) * ui / 7.0
            uz_p = (z1 - 0.85) if (ui % 2 == 0) else (z0 + 0.85)
            add_world_cyl(scene, ux_p, uz_p, y_wall_top - 0.04, y_wall_top + 1.25, 0.42 + 0.08 * (ui % 2),
                          "GlasshouseFoliageDE" if ui % 2 == 0 else "GlasshouseFoliageLightDE", segs=6, cap_top=True)
            add_world_cyl(scene, ux_p + 0.45, uz_p, y_wall_top - 0.04, y_wall_top + 0.92, 0.34,
                          "GlasshouseFoliageCanopyDE", segs=6, cap_top=True)
        # Cycle 10: denser staggered interior palm canopy (inner row + tall central crown palms visible through roofs & walls)
        for pi in range(16):
            fx_i = x0 + 3.2 + (x1 - x0 - 6.4) * pi / 15.0
            pz_i = (z1 - 3.0) if (pi % 2 == 0) else (z0 + 3.0)
            lf_mat = "GlasshouseFoliageLightDE" if pi % 2 == 0 else "GlasshouseFoliageCanopyDE"
            _add_palm_silhouette(fx_i, pz_i, h_tr=2.15 + 0.35 * (pi % 2), h_crown=1.65, n_fr=7,
                                 fr_len=1.35 + 0.18 * (pi % 3), mat_tr="GlasshousePalmTrunkDE",
                                 mat_lf=lf_mat, leaf_seed=pi + 900 + seed * 41)
        for pi in range(8):
            fx_c = x0 + 5.5 + (x1 - x0 - 11.0) * pi / 7.0
            pz_c = (z1 - 4.2) if (pi % 2 == 0) else (z0 + 4.2)
            _add_palm_silhouette(fx_c, pz_c, h_tr=2.45 + 0.3 * (pi % 2), h_crown=1.75, n_fr=8,
                                 fr_len=1.45 + 0.15 * (pi % 2), mat_tr="GlasshousePalmTrunkDE",
                                 mat_lf="GlasshouseFoliageLightDE" if pi % 3 == 0 else "GlasshouseFoliageDE",
                                 leaf_seed=pi + 1200 + seed * 47)
        # Cycle 12: visible interior visitor walkway along the inside of the glazing ledge (North & South bays + central cross-aisle)
        # plus row of potted terracotta/boxwood planter silhouettes lining the aisle
        y_wk = y_wall_top + 0.028
        for (za_, zb_) in ((z1 - 1.08, z1 - 0.14), (z0 + 0.14, z0 + 1.08)):
            x_k = x0 + 0.45
            while x_k < x1 - 0.65:
                x_next = min(x_k + 1.85, x1 - 0.45)
                add_world_box(scene, x_k, y_wk - 0.03, za_, x_next - 0.06, y_wk, zb_, "WalkwayTileDE")
                x_k = x_next
        xc_ent = 0.5 * (x0 + x1)
        add_world_box(scene, xc_ent - 0.62, y_wk - 0.03, z1 - 4.4, xc_ent + 0.62, y_wk, z1 - 1.08, "WalkwayTileDE")
        # Potted botanical planters along the interior walkway edge (terracotta pot + clipped boxwood/tropical mound)
        for pi_p in range(10):
            px_p = x0 + 4.2 + (x1 - x0 - 8.4) * pi_p / 9.0
            if abs(px_p - xc_ent) < 1.5:
                continue
            pz_p = (z1 - 1.25) if (pi_p % 2 == 0) else (z0 + 1.25)
            add_tapered_cyl_local(scene, px_p, pz_p, y_wall_top - 0.04, y_wall_top + 0.38, 0.20, 0.27, "TerracottaDE", segs=7, smooth=True)
            add_tapered_cyl_local(scene, px_p, pz_p, y_wall_top + 0.38, y_wall_top + 0.78, 0.30, 0.21, "GlasshouseFoliageLightDE" if pi_p % 2 == 0 else "GlasshouseFoliageDE", segs=7, smooth=True)
            add_tapered_cyl_local(scene, px_p, pz_p, y_wall_top + 0.76, y_wall_top + 0.98, 0.19, 0.08, "GlasshouseFoliageDE", segs=6, smooth=True)
    else:
        # Smaller glasshouses: dense tall palm silhouettes around perimeter
        n_foliage = max(6, int((x1 - x0 + z1 - z0) / 4.8))
        if n_foliage > 20:
            n_foliage = 20
        for fi in range(n_foliage):
            fx = x0 + 0.95 + (x1 - x0 - 1.9) * (fi + 0.5) / n_foliage
            fz = (z0 + 0.85) if (fi % 2 == 0) else (z1 - 0.85)
            fmat = "GlasshouseFoliageLightDE" if fi % 3 == 0 else "GlasshouseFoliageDE"
            if (z1 - z0) >= 7.0:
                _add_palm_silhouette(fx, fz, h_tr=1.15 + 0.25 * (fi % 2), h_crown=1.05, n_fr=5,
                                     fr_len=0.85 + 0.12 * (fi % 2), mat_tr="GlasshousePalmTrunkDE",
                                     mat_lf=fmat, leaf_seed=fi + seed * 53)
            else:
                fh = min(1.85, (y_eave - y_wall_top) * 0.80)
                add_world_cyl(scene, fx, fz, y_wall_top - 0.05, y_wall_top + fh, 0.28 + 0.10 * (fi % 2), fmat, segs=6, cap_top=True)

    # White steel glasshouse mullions on all 4 sides (Cycle 7: primary structural mullions + thinner sub-bay mullions + twin transoms)
    mw = 0.085
    for k in range(n_x + 1):
        xm = x0 + (x1 - x0) * k / n_x
        for zface in (z0 - 0.04, z1 + 0.04):
            add_world_box(scene, xm - mw * 0.5, y_wall_top, zface - 0.05, xm + mw * 0.5, y_eave, zface + 0.05, mull_mat)
    for k in range(n_z + 1):
        zm = z0 + (z1 - z0) * k / n_z
        for xface in (x0 - 0.04, x1 + 0.04):
            add_world_box(scene, xface - 0.05, y_wall_top, zm - mw * 0.5, xface + 0.05, y_eave, zm + mw * 0.5, mull_mat)
    # Cycle 7: finer intermediate vertical mullions subdividing each glazing bay on the two display hero glasshouses only (budget-aware)
    if kind in ("range", "kaktus"):
        for k in range(n_x):
            xm_s = x0 + (x1 - x0) * (k + 0.5) / n_x
            for zface in (z0 - 0.035, z1 + 0.035):
                add_world_box(scene, xm_s - 0.028, y_wall_top, zface - 0.042, xm_s + 0.028, y_eave, zface + 0.042, mull_mat)
        for k in range(n_z):
            zm_s = z0 + (z1 - z0) * (k + 0.5) / n_z
            for xface in (x0 - 0.035, x1 + 0.035):
                add_world_box(scene, xface - 0.042, y_wall_top, zm_s - 0.028, xface + 0.042, y_eave, zm_s + 0.028, mull_mat)
    # Horizontal transom rails (mid transom + slender upper rail)
    y_mid = 0.5 * (y_wall_top + y_eave)
    for zface in (z0, z1):
        add_wall_quad(scene, (x0, zface), (x1, zface), y_mid - 0.04, y_mid + 0.04, mull_mat)
    for xface in (x0, x1):
        add_wall_quad(scene, (xface, z0), (xface, z1), y_mid - 0.04, y_mid + 0.04, mull_mat)
    y_up = y_wall_top + (y_eave - y_wall_top) * 0.80
    for zface in (z0 - 0.012, z1 + 0.012):
        add_wall_quad(scene, (x0, zface), (x1, zface), y_up - 0.028, y_up + 0.028, mull_mat)
    for xface in (x0 - 0.012, x1 + 0.012):
        add_wall_quad(scene, (xface, z0), (xface, z1), y_up - 0.028, y_up + 0.028, mull_mat)

    # Pitched glazed roof (ridge along longer axis)
    along_x = (x1 - x0) >= (z1 - z0)
    if along_x:
        zm = 0.5 * (z0 + z1)
        for sign_z in (-1, 1):
            e0 = scene.to_local(x0 - 0.08, y_eave, zm + sign_z * (z1 - z0) * 0.5)
            e1 = scene.to_local(x1 + 0.08, y_eave, zm + sign_z * (z1 - z0) * 0.5)
            r1 = scene.to_local(x1 + 0.08, y_ridge, zm)
            r0 = scene.to_local(x0 - 0.08, y_ridge, zm)
            ex = (e1[0] - e0[0], e1[1] - e0[1], e1[2] - e0[2])
            ey = (r0[0] - e0[0], r0[1] - e0[1], r0[2] - e0[2])
            nz_up = ex[0] * ey[1] - ex[1] * ey[0]
            if nz_up < 0:
                pts = (e0, r0, r1, e1)
            else:
                pts = (e0, e1, r1, r0)
            scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], "GlasshouseRoofGlassDE", force_up=True)
        add_world_box(scene, x0 - 0.1, y_ridge - 0.08, zm - 0.14, x1 + 0.1, y_ridge + 0.10, zm + 0.14, mull_mat)
        for xg in (x0, x1):
            pa_ = scene.to_local(xg, y_eave, z0)
            pb_ = scene.to_local(xg, y_eave, z1)
            pt_ = scene.to_local(xg, y_ridge, zm)
            scene.mesh.add_face([scene.mesh.add_vert(*pa_), scene.mesh.add_vert(*pb_), scene.mesh.add_vert(*pt_)],
                                "GlasshouseGlazingDE", uvs=[(0.0, 0.0), (2.0, 0.0), (1.0, 1.2)], smooth=False)
        # Clean 3D pitched roof ribs across ridge (sloped thin quads) + horizontal purlin
        rib_w = 0.075 if kind == "range" else 0.06
        for k in range(n_x + 1):
            xm = x0 + (x1 - x0) * k / n_x
            for sign_z in (-1, 1):
                z_edge = zm + sign_z * (z1 - z0) * 0.5
                add_rafter_rib(scene, xm, y_eave + 0.04, z_edge, y_ridge + 0.05, zm, rib_w, 0.07, mull_mat)
        # Cycle 7: finer intermediate sloped glazing bars on the two display hero glasshouses only (budget-aware)
        if kind in ("range", "kaktus"):
            for k in range(n_x):
                xm_i = x0 + (x1 - x0) * (k + 0.5) / n_x
                for sign_z in (-1, 1):
                    z_edge = zm + sign_z * (z1 - z0) * 0.5
                    add_rafter_rib(scene, xm_i, y_eave + 0.035, z_edge, y_ridge + 0.045, zm, 0.044, 0.052, mull_mat)
        for sign_z in (-1, 1):
            z_purlin = zm + sign_z * (z1 - z0) * 0.25
            y_purlin = y_eave + 0.5 * (y_ridge - y_eave)
            add_world_box(scene, min(x0, x1) - 0.04, y_purlin - 0.03, z_purlin - 0.04,
                          max(x0, x1) + 0.04, y_purlin + 0.05, z_purlin + 0.04, mull_mat)
            # Cycle 7: upper purlin near ridge + eave gutter rail
            z_pur2 = zm + sign_z * (z1 - z0) * 0.125
            y_pur2 = y_eave + 0.75 * (y_ridge - y_eave)
            add_world_box(scene, min(x0, x1) - 0.03, y_pur2 - 0.025, z_pur2 - 0.032,
                          max(x0, x1) + 0.03, y_pur2 + 0.042, z_pur2 + 0.032, mull_mat)
            z_eav = zm + sign_z * (z1 - z0) * 0.50
            add_world_box(scene, min(x0, x1) - 0.06, y_eave - 0.02, z_eav - 0.055,
                          max(x0, x1) + 0.06, y_eave + 0.065, z_eav + 0.055, mull_mat)
        # Cycle 11: internal dark-steel arch trusses & ridge chord visible beneath the translucent roof glass (high-oblique contrast)
        if kind == "range":
            n_tr = max(4, int(round((x1 - x0) / 5.4)))
            for ti in range(n_tr + 1):
                xt = x0 + 1.3 + (x1 - x0 - 2.6) * ti / n_tr
                for sign_z in (-1, 1):
                    z_in = zm + sign_z * ((z1 - z0) * 0.5 - 1.75)
                    add_rafter_rib(scene, xt, y_eave - 0.36, z_in, y_ridge - 0.38, zm, 0.105, 0.10, "GlasshouseTrussDE")
                # horizontal tension tie beam under truss + short vertical king post to ridge
                add_world_box(scene, xt - 0.055, y_eave - 0.44, z0 + 1.75, xt + 0.055, y_eave - 0.35, z1 - 1.75, "GlasshouseTrussDE")
                add_world_box(scene, xt - 0.05, y_eave - 0.40, zm - 0.05, xt + 0.05, y_ridge - 0.40, zm + 0.05, "GlasshouseTrussDE")
            # longitudinal ridge spine chord + two mid-slope purlin chords inside the roof void
            add_world_box(scene, x0 + 0.9, y_ridge - 0.50, zm - 0.06, x1 - 0.9, y_ridge - 0.40, zm + 0.06, "GlasshouseTrussDE")
            for sign_z in (-1, 1):
                z_mc = zm + sign_z * (z1 - z0) * 0.26
                y_mc = y_eave + 0.46 * (y_ridge - y_eave) - 0.42
                add_world_box(scene, x0 + 0.9, y_mc - 0.045, z_mc - 0.055, x1 - 0.9, y_mc + 0.045, z_mc + 0.055, "GlasshouseTrussDE")
        # Cycle 3/7: Historic Victorian ridge cresting finials (alternating hoops, crossbars, spear finials + ball tips) along main glasshouse ridge
        crest_step = 2.6 if kind == "range" else 3.4
        n_crest = max(3, min(28, int((x1 - x0) / crest_step)))
        for ci in range(n_crest + 1):
            xc_f = x0 + 0.45 + (x1 - x0 - 0.9) * ci / max(1, n_crest)
            yc_b = y_ridge + 0.08
            add_world_box(scene, xc_f - 0.032, yc_b, zm - 0.028, xc_f + 0.032, yc_b + 0.36, zm + 0.028, mull_mat)
            add_world_box(scene, xc_f - 0.16, yc_b + 0.22, zm - 0.024, xc_f + 0.16, yc_b + 0.27, zm + 0.024, mull_mat)
            # Alternating arched cresting hoop (top bar + 2 short legs)
            if ci % 2 == 0:
                add_world_box(scene, xc_f - 0.24, yc_b + 0.46, zm - 0.022, xc_f + 0.24, yc_b + 0.50, zm + 0.022, mull_mat)
                add_world_box(scene, xc_f - 0.235, yc_b + 0.36, zm - 0.020, xc_f - 0.195, yc_b + 0.47, zm + 0.020, mull_mat)
                add_world_box(scene, xc_f + 0.195, yc_b + 0.36, zm - 0.020, xc_f + 0.235, yc_b + 0.47, zm + 0.020, mull_mat)
            # Cycle 7: slender spear finials with ball tips at regular intervals & both ridge ends
            if ci % 3 == 0 or ci == n_crest:
                add_world_box(scene, xc_f - 0.022, yc_b + 0.50, zm - 0.022, xc_f + 0.022, yc_b + 0.72, zm + 0.022, mull_mat)
                add_world_cyl(scene, xc_f, zm, yc_b + 0.70, yc_b + 0.80, 0.052, mull_mat, segs=6, cap_top=True)
                add_world_box(scene, xc_f - 0.085, yc_b + 0.585, zm - 0.018, xc_f + 0.085, yc_b + 0.615, zm + 0.018, mull_mat)
        # Roof monitor cupolas / ridge lanterns on the huge 2501m2 main glasshouse range
        if kind == "range" and (x1 - x0) >= 30.0:
            for frac_l in (0.28, 0.72):
                xl = x0 + (x1 - x0) * frac_l
                add_world_box(scene, xl - 2.2, y_ridge - 0.28, zm - 1.05, xl + 2.2, y_ridge + 0.82, zm + 1.05, mull_mat)
                add_world_box(scene, xl - 1.95, y_ridge + 0.05, zm - 0.85, xl + 1.95, y_ridge + 0.68, zm + 0.85, "GlasshouseRoofGlassDE")
                add_world_box(scene, xl - 2.40, y_ridge + 0.82, zm - 1.20, xl + 2.40, y_ridge + 0.96, zm + 1.20, mull_mat)
                # Cycle 7: louvre slats + corner lantern pinnacles on cupola monitors
                for xs_c in (xl - 2.32, xl + 2.32):
                    add_world_box(scene, xs_c - 0.06, y_ridge + 0.94, zm - 0.06, xs_c + 0.06, y_ridge + 1.18, zm + 0.06, mull_mat)
                    add_world_cyl(scene, xs_c, zm, y_ridge + 1.16, y_ridge + 1.26, 0.058, mull_mat, segs=6, cap_top=True)
                for zs_c in (-0.65, -0.22, 0.22, 0.65):
                    add_world_box(scene, xl - 2.21, y_ridge + 0.18, zm + zs_c - 0.035, xl + 2.21, y_ridge + 0.62, zm + zs_c + 0.035, mull_mat)
        # Cycle 4/7: Kakteenschauhaus north slope Victorian ridge cresting finials & sloped glass purlin ribs
        if kind == "kaktus":
            n_ck = max(6, int((x1 - x0) / 2.1))
            for ci in range(n_ck + 1):
                xc_f = x0 + 0.4 + (x1 - x0 - 0.8) * ci / max(1, n_ck)
                yc_b = y_ridge + 0.10
                add_world_box(scene, xc_f - 0.032, yc_b, zm - 0.028, xc_f + 0.032, yc_b + 0.42, zm + 0.028, mull_mat)
                add_world_box(scene, xc_f - 0.18, yc_b + 0.24, zm - 0.024, xc_f + 0.18, yc_b + 0.30, zm + 0.024, mull_mat)
                add_world_box(scene, xc_f - 0.28, yc_b + 0.50, zm - 0.022, xc_f + 0.28, yc_b + 0.55, zm + 0.022, mull_mat)
                if ci % 3 == 0 or ci == n_ck:
                    add_world_box(scene, xc_f - 0.020, yc_b + 0.54, zm - 0.020, xc_f + 0.020, yc_b + 0.74, zm + 0.020, mull_mat)
                    add_world_cyl(scene, xc_f, zm, yc_b + 0.72, yc_b + 0.81, 0.048, mull_mat, segs=6, cap_top=True)
    else:
        xm = 0.5 * (x0 + x1)
        for sign_x in (-1, 1):
            e0 = scene.to_local(xm + sign_x * (x1 - x0) * 0.5, y_eave, z0 - 0.08)
            e1 = scene.to_local(xm + sign_x * (x1 - x0) * 0.5, y_eave, z1 + 0.08)
            r1 = scene.to_local(xm, y_ridge, z1 + 0.08)
            r0 = scene.to_local(xm, y_ridge, z0 - 0.08)
            ex = (e1[0] - e0[0], e1[1] - e0[1], e1[2] - e0[2])
            ey = (r0[0] - e0[0], r0[1] - e0[1], r0[2] - e0[2])
            nz_up = ex[0] * ey[1] - ex[1] * ey[0]
            if nz_up < 0:
                pts = (e0, r0, r1, e1)
            else:
                pts = (e0, e1, r1, r0)
            scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], "GlasshouseRoofGlassDE", force_up=True)
        add_world_box(scene, xm - 0.14, y_ridge - 0.08, z0 - 0.1, xm + 0.14, y_ridge + 0.10, z1 + 0.1, mull_mat)
        for zg in (z0, z1):
            pa_ = scene.to_local(x0, y_eave, zg)
            pb_ = scene.to_local(x1, y_eave, zg)
            pt_ = scene.to_local(xm, y_ridge, zg)
            scene.mesh.add_face([scene.mesh.add_vert(*pa_), scene.mesh.add_vert(*pb_), scene.mesh.add_vert(*pt_)],
                                "GlasshouseGlazingDE", uvs=[(0.0, 0.0), (2.0, 0.0), (1.0, 1.2)], smooth=False)
        # Cycle 4/7: Sloped ridge ribs (both roof slopes per bay + intermediate bars) + Victorian cresting on along-Z glasshouses
        for k in range(n_z + 1):
            zm_r = z0 + (z1 - z0) * k / n_z
            for sign_x in (-1, 1):
                x_edge = xm + sign_x * (x1 - x0) * 0.5
                add_slope_rib_z(scene, zm_r, x_edge, y_eave + 0.04, xm, y_ridge + 0.05, 0.068, 0.07, mull_mat)
        for sign_x in (-1, 1):
            x_pur = xm + sign_x * (x1 - x0) * 0.25
            y_pur = y_eave + 0.5 * (y_ridge - y_eave)
            add_world_box(scene, x_pur - 0.04, y_pur - 0.03, min(z0, z1) - 0.04, x_pur + 0.04, y_pur + 0.05, max(z0, z1) + 0.04, mull_mat)
            x_eav = xm + sign_x * (x1 - x0) * 0.50
            add_world_box(scene, x_eav - 0.055, y_eave - 0.02, min(z0, z1) - 0.06, x_eav + 0.055, y_eave + 0.065, max(z0, z1) + 0.06, mull_mat)
        n_crest_z = max(3, min(18, int((z1 - z0) / 3.2)))
        for ci in range(n_crest_z + 1):
            zc_f = z0 + 0.45 + (z1 - z0 - 0.9) * ci / max(1, n_crest_z)
            yc_b = y_ridge + 0.08
            add_world_box(scene, xm - 0.028, yc_b, zc_f - 0.032, xm + 0.028, yc_b + 0.36, zc_f + 0.032, mull_mat)
            add_world_box(scene, xm - 0.024, yc_b + 0.22, zc_f - 0.16, xm + 0.024, yc_b + 0.27, zc_f + 0.16, mull_mat)
            if ci % 2 == 0:
                add_world_box(scene, xm - 0.022, yc_b + 0.46, zc_f - 0.24, xm + 0.022, yc_b + 0.50, zc_f + 0.24, mull_mat)
            if ci % 3 == 0 or ci == n_crest_z:
                add_world_box(scene, xm - 0.022, yc_b + 0.50, zc_f - 0.022, xm + 0.022, yc_b + 0.72, zc_f + 0.022, mull_mat)
                add_world_cyl(scene, xm, zc_f, yc_b + 0.70, yc_b + 0.80, 0.052, mull_mat, segs=6, cap_top=True)

    # Optional central entrance porch on Kakteenschauhaus
    if kind == "kaktus":
        zs_side = z1 if (z1 - cz) > 0 else z0
        sgn_s = 1.0 if zs_side == z1 else -1.0
        # Classical white arched entrance porch & glazed doorway
        add_world_box(scene, cx - 2.4, gy - 1.2, zs_side - 0.45, cx + 2.4, y_eave + 0.55, zs_side + 0.85, mull_mat)
        add_world_box(scene, cx - 1.55, gy + 0.12, zs_side + 0.86, cx + 1.55, y_eave - 0.45, zs_side + 0.95, "GlasshouseGlazingDE")
        # Arched gable pediment over porch
        pa = scene.to_local(cx - 2.4, y_eave + 0.55, zs_side + 0.85 * sgn_s)
        pb = scene.to_local(cx + 2.4, y_eave + 0.55, zs_side + 0.85 * sgn_s)
        pt = scene.to_local(cx, y_eave + 1.45, zs_side + 0.85 * sgn_s)
        scene.mesh.add_face([scene.mesh.add_vert(*pa), scene.mesh.add_vert(*pb), scene.mesh.add_vert(*pt)],
                            "GlasshouseRoofGlassDE", smooth=False)
        # Steps down from porch
        for st in range(2):
            add_world_box(scene, cx - 1.9, gy - 1.0, zs_side + 0.85 + 0.35 * st,
                          cx + 1.9, gy + 0.18 - 0.16 * (st + 1), zs_side + 0.95 + 0.35 * (st + 1), "SandstoneBuffDE")
        # Cycle 12: entrance signage over Kakteenschauhaus porch (textured fascia board with dark-metal frame, 2.4 m x 0.44 m)
        sign_k = scene.mat_bank.make_shop_sign_tex("KAKTEEN-SCHAUHAUS", bg_rgb=(22, 62, 42), fg_rgb=(246, 244, 232))
        z_sg = zs_side + 0.90 * sgn_s
        y_sg0 = y_eave + 0.08
        y_sg1 = y_eave + 0.52
        _emit_face_quad(scene, _face_frame((cx - 1.20, z_sg), (cx + 1.20, z_sg), y_sg0, y_sg1), 0.0, 2.40, y_sg0, y_sg1, 0.0, sign_k, uv_rect=(0.0, 0.0, 1.0, 1.0))
        add_world_box(scene, cx - 1.27, y_sg0 - 0.07, zs_side + (0.86 if sgn_s > 0 else -0.94), cx + 1.27, y_sg0, zs_side + (0.94 if sgn_s > 0 else -0.86), "DarkMetalFrameDE")
        add_world_box(scene, cx - 1.27, y_sg1, zs_side + (0.86 if sgn_s > 0 else -0.94), cx + 1.27, y_sg1 + 0.07, zs_side + (0.94 if sgn_s > 0 else -0.86), "DarkMetalFrameDE")

    # Collision box + building record mask kept aligned to footprint
    scene.register_collision_box(
        box_id=f"{scene.name}_gh_{seed}",
        kind="building",
        cx=cx, cz=cz,
        length=max(2.0, x1 - x0), width=max(2.0, z1 - z0),
        yaw_deg=0.0, base_y=gy, height=height_m + ridge_h,
        footprint_xz=[[float(p[0]), float(p[1])] for p in poly],
    )


def add_rafter_rib(scene, x_fixed, y_a, z_a, y_b, z_b, width, thick, mat):
    """Thin sloped 3D rafter rib from (x_fixed, y_a, z_a) to (x_fixed, y_b, z_b) along Z."""
    hw = width * 0.5
    dz = z_b - z_a
    dy = y_b - y_a
    L = math.hypot(dz, dy) or 1.0
    # Normal in (Y,Z) plane pointing up
    nz_, ny_ = -dy / L, dz / L
    if ny_ < 0:
        nz_, ny_ = -nz_, -ny_
    p0 = scene.to_local(x_fixed - hw, y_a, z_a)
    p1 = scene.to_local(x_fixed + hw, y_a, z_a)
    p2 = scene.to_local(x_fixed + hw, y_b, z_b)
    p3 = scene.to_local(x_fixed - hw, y_b, z_b)
    p0t = scene.to_local(x_fixed - hw, y_a + ny_ * thick, z_a + nz_ * thick)
    p1t = scene.to_local(x_fixed + hw, y_a + ny_ * thick, z_a + nz_ * thick)
    p2t = scene.to_local(x_fixed + hw, y_b + ny_ * thick, z_b + nz_ * thick)
    p3t = scene.to_local(x_fixed - hw, y_b + ny_ * thick, z_b + nz_ * thick)
    # Top face
    scene.mesh.add_quad_auto_uv(p0t, p1t, p2t, p3t, mat, force_up=True)
    # Sides
    scene.mesh.add_quad_auto_uv(p0, p0t, p3t, p3, mat)
    scene.mesh.add_quad_auto_uv(p1, p2, p2t, p1t, mat)


# ---- Cycle 6 helpers (rotated palace frame, clean architecture, benches, urns, pond) ----

SCHLOSS_FOOTPRINT = [
    (4964.87, -5088.71), (4972.88, -5087.19), (4971.90, -5082.05), (4975.62, -5081.25),
    (4975.78, -5082.13), (4977.21, -5083.09), (4981.83, -5082.13), (4982.74, -5080.75),
    (4982.57, -5079.75), (4985.85, -5079.01), (4986.93, -5084.30), (4994.64, -5082.73),
    (4991.94, -5069.58), (4984.24, -5071.15), (4985.33, -5076.46), (4981.93, -5077.24),
    (4981.70, -5076.11), (4980.29, -5075.21), (4975.79, -5076.15), (4974.86, -5077.53),
    (4974.95, -5078.38), (4971.34, -5079.09), (4970.36, -5073.95), (4962.37, -5075.53),
]
SCHLOSS_OX = SCHLOSS_FOOTPRINT[0][0]
SCHLOSS_OZ = SCHLOSS_FOOTPRINT[0][1]
SCHLOSS_ANG = math.atan2(SCHLOSS_FOOTPRINT[1][1] - SCHLOSS_FOOTPRINT[0][1],
                         SCHLOSS_FOOTPRINT[1][0] - SCHLOSS_FOOTPRINT[0][0])
SCHLOSS_CA = math.cos(SCHLOSS_ANG)
SCHLOSS_SA = math.sin(SCHLOSS_ANG)
SCHLOSS_CENTER_UV = (15.47, 6.90)
FOUNTAIN_WX, FOUNTAIN_WZ = 4981.9, -5095.5
FOUNTAIN_UV = (15.46, -9.82)


def schloss_uv_to_world(u, v):
    return (SCHLOSS_OX + u * SCHLOSS_CA - v * SCHLOSS_SA,
            SCHLOSS_OZ + u * SCHLOSS_SA + v * SCHLOSS_CA)


def schloss_world_to_uv(wx, wz):
    dx, dz = wx - SCHLOSS_OX, wz - SCHLOSS_OZ
    return (dx * SCHLOSS_CA + dz * SCHLOSS_SA, -dx * SCHLOSS_SA + dz * SCHLOSS_CA)


def emit_quad_w(scene, pts_w, mat, out_w=None, force_up=False, smooth=False, uv_rect=None):
    """Emit world-space quad with guaranteed upward/outward winding and meter-scaled planar UVs."""
    locs = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = nz < 0.0
    elif out_w is not None:
        ox, oy, oz = out_w[0], out_w[1], out_w[2]
        # world (x east, y up, z south) -> local (x, -z, y)
        flip = (nx * ox + ny * (-oz) + nz * oy) < 0.0
    if flip:
        locs = [locs[0], locs[3], locs[2], locs[1]]
    if uv_rect is not None:
        u0_, v0_, u1_, v1_ = uv_rect
        uvs = [(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)]
    else:
        uv_m = float(scene.mesh.uv_meters)
        eu = math.dist(locs[0], locs[1]) / uv_m
        ev = math.dist(locs[0], locs[3]) / uv_m
        uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_tri_w(scene, pts_w, mat, out_w=None, force_up=False, smooth=False):
    locs = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = nz < 0.0
    elif out_w is not None:
        ox, oy, oz = out_w[0], out_w[1], out_w[2]
        flip = (nx * ox + ny * (-oz) + nz * oy) < 0.0
    if flip:
        locs = [locs[0], locs[2], locs[1]]
    uv_m = float(scene.mesh.uv_meters)
    eu = math.dist(locs[0], locs[1]) / uv_m
    ev = math.dist(locs[0], locs[2]) / uv_m
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (eu, 0.0), (0.0, ev)], smooth=smooth)


def add_uv_box(scene, u0, u1, v0, v1, y0, y1, mat, skip_bottom=False):
    """Axis-aligned box in the palace's rotated (u,v) frame."""
    if u1 < u0:
        u0, u1 = u1, u0
    if v1 < v0:
        v0, v1 = v1, v0
    if y1 < y0:
        y0, y1 = y1, y0
    corners = [schloss_uv_to_world(u0, v0), schloss_uv_to_world(u1, v0),
               schloss_uv_to_world(u1, v1), schloss_uv_to_world(u0, v1)]
    ctr = (sum(c[0] for c in corners) * 0.25, 0.5 * (y0 + y1), sum(c[1] for c in corners) * 0.25)
    top = [(c[0], y1, c[1]) for c in corners]
    bot = [(c[0], y0, c[1]) for c in corners]
    emit_quad_w(scene, top, mat, force_up=True)
    if not skip_bottom:
        emit_quad_w(scene, bot, mat, out_w=(0.0, -1.0, 0.0))
    for i in range(4):
        j = (i + 1) % 4
        q = [bot[i], bot[j], top[j], top[i]]
        fc = (sum(p[0] for p in q) * 0.25, 0.5 * (y0 + y1), sum(p[2] for p in q) * 0.25)
        emit_quad_w(scene, q, mat, out_w=(fc[0] - ctr[0], 0.0, fc[2] - ctr[2]))


def add_tapered_cyl_local(scene, wx, wz, y0, y1, r0, r1, mat, segs=12, smooth=True):
    """Smooth tapered vertical cylinder using shared ring vertices."""
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lx = float(wx) - ax
    ly = -(float(wz) - az)
    z0 = float(y0) - ay
    z1 = float(y1) - ay
    cb, ct = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        cb.append(scene.mesh.add_vert(lx + ca * r0, ly + sa * r0, z0))
        ct.append(scene.mesh.add_vert(lx + ca * r1, ly + sa * r1, z1))
    uv_m = float(scene.mesh.uv_meters)
    circ = 2.0 * math.pi * max(r0, r1) / uv_m
    h_uv = (y1 - y0) / uv_m
    for i in range(segs):
        j = (i + 1) % segs
        ua = circ * i / segs
        ub = circ * (i + 1) / segs
        scene.mesh.add_face((cb[i], cb[j], ct[j], ct[i]), mat,
                            uvs=[(ua, 0.0), (ub, 0.0), (ub, h_uv), (ua, h_uv)], smooth=smooth)


def add_planar_disc(scene, wx, wz, y, radius, mat, segs=24):
    """Ground-hugging horizontal disc with true planar UVs (no radial streak artifacts on cylinder caps)."""
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lx = float(wx) - ax
    ly = -(float(wz) - az)
    zz = float(y) - ay
    uv_m = float(scene.mesh.uv_meters)
    c_idx = scene.mesh.add_vert(lx, ly, zz)
    ring = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring.append(scene.mesh.add_vert(lx + ca * radius, ly + sa * radius, zz))
    for i in range(segs):
        j = (i + 1) % segs
        # ring CCW viewed from +z; (center, ring[i], ring[j]) gives +z normal
        vc = (c_idx, ring[i], ring[j])
        uvs = [((lx) / uv_m, (ly) / uv_m)]
        # compute world local planar UV directly from stored verts for each corner
        uvs = []
        for vi in vc:
            vx, vy, vz = scene.mesh.verts[vi]
            uvs.append((vx / uv_m, vy / uv_m))
        scene.mesh.add_face(vc, mat, uvs=uvs, smooth=False)


def add_annulus_ring(scene, wx, wz, y0, y1, r_in, r_out, mat, segs=24, cap_top=True, cap_bot=False, smooth=True):
    """Crisp circular stone annulus / basin rim with correct outward & inward walls and flat caps (zero z-fighting)."""
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lx = float(wx) - ax
    ly = -(float(wz) - az)
    z0 = float(y0) - ay
    z1 = float(y1) - ay
    uv_m = float(scene.mesh.uv_meters)
    n = segs
    ob, ot, ib, it = [], [], [], []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        ob.append(scene.mesh.add_vert(lx + ca * r_out, ly + sa * r_out, z0))
        ot.append(scene.mesh.add_vert(lx + ca * r_out, ly + sa * r_out, z1))
        ib.append(scene.mesh.add_vert(lx + ca * r_in, ly + sa * r_in, z0))
        it.append(scene.mesh.add_vert(lx + ca * r_in, ly + sa * r_in, z1))
    circ_o = 2.0 * math.pi * r_out / uv_m
    circ_i = 2.0 * math.pi * r_in / uv_m
    hv = abs(z1 - z0) / uv_m
    for i in range(n):
        j = (i + 1) % n
        uo0 = circ_o * i / n
        uo1 = circ_o * (i + 1) / n
        ui0 = circ_i * i / n
        ui1 = circ_i * (i + 1) / n
        # local coords: x=lx+cos*r, y=ly+sin*r, z up. A ring CCW in xy viewed from +z: (i -> j) is CCW.
        # outer wall outward: normal = (cos, sin, 0) -> cross of (tangent, up) points inward for CCW?
        # Check at i=0: tangent=(0,1,0), up=(0,0,1) -> tangent x up = (1,0,0) outward. So (ob[i],ob[j],ot[j],ot[i]) has normal outward. good.
        scene.mesh.add_face((ob[i], ob[j], ot[j], ot[i]), mat,
                            uvs=[(uo0, 0.0), (uo1, 0.0), (uo1, hv), (uo0, hv)], smooth=smooth)
        scene.mesh.add_face((ib[j], ib[i], it[i], it[j]), mat,
                            uvs=[(ui1, 0.0), (ui0, 0.0), (ui0, hv), (ui1, hv)], smooth=smooth)
        if cap_top:
            # top face normal +z: CCW viewed from above = (it[i], ot[i], ot[j], it[j])? i=0: it0=(r_in,0), ot0=(r_out,0), ot1~up along y. (ot0-it0)=(+x), (it1-it0)=(+y) => +x x +y = +z. so (it0,ot0,ot1,it1) good.
            scene.mesh.add_face((it[i], ot[i], ot[j], it[j]), mat,
                                uvs=[(ui0, 0.0), (uo0, 0.0), (uo1, hv), (ui1, hv)], smooth=False)
        if cap_bot:
            scene.mesh.add_face((ib[i], ib[j], ob[j], ob[i]), mat,
                                uvs=[(ui0, 0.0), (ui1, 0.0), (uo1, hv), (uo0, hv)], smooth=False)


def add_slope_bar_uv(scene, u0, y0, u1, y1, v0, v1, thick, mat):
    """Sloped raking cornice bar in the rotated palace (u,y) plane, extruded along v."""
    du, dy = u1 - u0, y1 - y0
    L = math.hypot(du, dy) or 1.0
    nu, ny = -dy / L, du / L
    if ny < 0:
        nu, ny = -nu, -ny
    ht = 0.5 * thick
    # build 8 corners: 4 at start, 4 at end (offset along u,y by normal and along u sign? use segment endpoints)
    a0 = (u0 - nu * ht, y0 - ny * ht)
    a1 = (u0 + nu * ht, y0 + ny * ht)
    b0 = (u1 - nu * ht, y1 - ny * ht)
    b1 = (u1 + nu * ht, y1 + ny * ht)
    def wpt(uu, yy, vv):
        x, z = schloss_uv_to_world(uu, vv)
        return (x, yy, z)
    # front face at v0 (outward towards -v)
    q_f = [wpt(a0[0], a0[1], v0), wpt(b0[0], b0[1], v0), wpt(b1[0], b1[1], v0), wpt(a1[0], a1[1], v0)]
    emit_quad_w(scene, q_f, mat, out_w=(-(-SCHLOSS_SA), 0.0, -(SCHLOSS_CA)))
    # top face
    q_t = [wpt(a1[0], a1[1], v0), wpt(b1[0], b1[1], v0), wpt(b1[0], b1[1], v1), wpt(a1[0], a1[1], v1)]
    emit_quad_w(scene, q_t, mat, out_w=(nu * SCHLOSS_CA, ny, nu * SCHLOSS_SA))
    # bottom face
    q_b = [wpt(a0[0], a0[1], v0), wpt(a0[0], a0[1], v1), wpt(b0[0], b0[1], v1), wpt(b0[0], b0[1], v0)]
    emit_quad_w(scene, q_b, mat, out_w=(-nu * SCHLOSS_CA, -ny, -nu * SCHLOSS_SA))
    # top/back edge at v1
    q_k = [wpt(a0[0], a0[1], v1), wpt(a1[0], a1[1], v1), wpt(b1[0], b1[1], v1), wpt(b0[0], b0[1], v1)]
    emit_quad_w(scene, q_k, mat, out_w=(-SCHLOSS_SA, 0.0, SCHLOSS_CA))
    # end caps at a and b
    q_ea = [wpt(a0[0], a0[1], v0), wpt(a0[0], a0[1], v1), wpt(a1[0], a1[1], v1), wpt(a1[0], a1[1], v0)]
    emit_quad_w(scene, q_ea, mat, out_w=(-du * SCHLOSS_CA, -dy, -du * SCHLOSS_SA))
    q_eb = [wpt(b0[0], b0[1], v0), wpt(b1[0], b1[1], v0), wpt(b1[0], b1[1], v1), wpt(b0[0], b0[1], v1)]
    emit_quad_w(scene, q_eb, mat, out_w=(du * SCHLOSS_CA, dy, du * SCHLOSS_SA))


def add_slope_rib_z(scene, z_fixed, x_a, y_a, x_b, y_b, width, thick, mat):
    """Thin sloped 3D rafter rib from (x_a, y_a, z_fixed) to (x_b, y_b, z_fixed) along X (Cycle 7 along-Z roof fix)."""
    hw = width * 0.5
    dx = x_b - x_a
    dy = y_b - y_a
    L = math.hypot(dx, dy) or 1.0
    nx_, ny_ = -dy / L, dx / L
    if ny_ < 0:
        nx_, ny_ = -nx_, -ny_
    p0 = scene.to_local(x_a, y_a, z_fixed - hw)
    p1 = scene.to_local(x_a, y_a, z_fixed + hw)
    p2 = scene.to_local(x_b, y_b, z_fixed + hw)
    p3 = scene.to_local(x_b, y_b, z_fixed - hw)
    p0t = scene.to_local(x_a + nx_ * thick, y_a + ny_ * thick, z_fixed - hw)
    p1t = scene.to_local(x_a + nx_ * thick, y_a + ny_ * thick, z_fixed + hw)
    p2t = scene.to_local(x_b + nx_ * thick, y_b + ny_ * thick, z_fixed + hw)
    p3t = scene.to_local(x_b + nx_ * thick, y_b + ny_ * thick, z_fixed - hw)
    scene.mesh.add_quad_auto_uv(p0t, p1t, p2t, p3t, mat, force_up=True)
    scene.mesh.add_quad_auto_uv(p0, p3, p3t, p0t, mat)
    scene.mesh.add_quad_auto_uv(p1, p1t, p2t, p2, mat)


def add_hip_roof_uv(scene, u0, u1, v0, v1, eave_y, ridge_h, mat, ridge_axis="u", hip_inset=None):
    """Clean hipped roof fitted to an arbitrary rectangle in the rotated palace frame."""
    ry = eave_y + ridge_h
    if ridge_axis == "u":
        half_w = 0.5 * (v1 - v0)
        inset = half_w if hip_inset is None else min(hip_inset, max(0.2, (u1 - u0) * 0.5 - 0.25))
        rv = 0.5 * (v0 + v1)
        ru0, ru1 = u0 + inset, u1 - inset
        r0w = schloss_uv_to_world(ru0, rv)
        r1w = schloss_uv_to_world(ru1, rv)
        p00 = schloss_uv_to_world(u0, v0); p10 = schloss_uv_to_world(u1, v0)
        p11 = schloss_uv_to_world(u1, v1); p01 = schloss_uv_to_world(u0, v1)
        # north slope (v0 side, faces -v)
        emit_quad_w(scene, [(p00[0], eave_y, p00[1]), (p10[0], eave_y, p10[1]),
                            (r1w[0], ry, r1w[1]), (r0w[0], ry, r0w[1])], mat, force_up=True)
        # south slope (v1 side)
        emit_quad_w(scene, [(p11[0], eave_y, p11[1]), (p01[0], eave_y, p01[1]),
                            (r0w[0], ry, r0w[1]), (r1w[0], ry, r1w[1])], mat, force_up=True)
        # west hip triangle
        emit_tri_w(scene, [(p00[0], eave_y, p00[1]), (p01[0], eave_y, p01[1]), (r0w[0], ry, r0w[1])], mat, force_up=True)
        # east hip triangle
        emit_tri_w(scene, [(p11[0], eave_y, p11[1]), (p10[0], eave_y, p10[1]), (r1w[0], ry, r1w[1])], mat, force_up=True)
        # subtle ridge cap
        cap_h = 0.10
        add_uv_box(scene, ru0, ru1, rv - 0.10, rv + 0.10, ry - 0.02, ry + cap_h, mat)
    else:
        half_w = 0.5 * (u1 - u0)
        inset = half_w if hip_inset is None else min(hip_inset, max(0.2, (v1 - v0) * 0.5 - 0.25))
        ru = 0.5 * (u0 + u1)
        rv0, rv1 = v0 + inset, v1 - inset
        r0w = schloss_uv_to_world(ru, rv0)
        r1w = schloss_uv_to_world(ru, rv1)
        p00 = schloss_uv_to_world(u0, v0); p10 = schloss_uv_to_world(u1, v0)
        p11 = schloss_uv_to_world(u1, v1); p01 = schloss_uv_to_world(u0, v1)
        # west slope (u0 side)
        emit_quad_w(scene, [(p00[0], eave_y, p00[1]), (p01[0], eave_y, p01[1]),
                            (r1w[0], ry, r1w[1]), (r0w[0], ry, r0w[1])], mat, force_up=True)
        # east slope (u1 side)
        emit_quad_w(scene, [(p11[0], eave_y, p11[1]), (p10[0], eave_y, p10[1]),
                            (r0w[0], ry, r0w[1]), (r1w[0], ry, r1w[1])], mat, force_up=True)
        # north hip triangle (v0)
        emit_tri_w(scene, [(p00[0], eave_y, p00[1]), (p10[0], eave_y, p10[1]), (r0w[0], ry, r0w[1])], mat, force_up=True)
        # south hip triangle (v1)
        emit_tri_w(scene, [(p11[0], eave_y, p11[1]), (p01[0], eave_y, p01[1]), (r1w[0], ry, r1w[1])], mat, force_up=True)
        add_uv_box(scene, ru - 0.10, ru + 0.10, rv0, rv1, ry - 0.02, ry + 0.10, mat)


def emit_schloss_window(scene, fr, uc, wy0, ww, wh, frame_mat="SchlossFrameWhiteDE", wall_mat="SchlossWhitePlasterDE", y_ground_base=None):
    """Historic multi-pane white-mullioned palace window with THA7 glass, 3D frame, muntins, sill and hidden shadow spine."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wpt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    out_w = (nx, 0.0, nz)

    def q(u_a, u_b, y_a, y_b, d, mat, uv=None):
        emit_quad_w(scene, [wpt(u_a, y_a, d), wpt(u_b, y_a, d), wpt(u_b, y_b, d), wpt(u_a, y_b, d)],
                    mat, out_w=out_w, uv_rect=uv)

    # glass pane slightly recessed
    q(u0, u1, y0, y1, 0.030, "THA7WindowAtlasDE", uv=(0.04, 0.04, 0.96, 0.96))
    # outer white frame
    fw, fd = 0.12, 0.085
    q(u0, u0 + fw, y0, y1, fd, frame_mat)
    q(u1 - fw, u1, y0, y1, fd, frame_mat)
    q(u0, u1, y1 - fw, y1, fd, frame_mat)
    q(u0, u1, y0, y0 + fw, fd, frame_mat)
    # center double mullions + two horizontal transoms -> 3x3 historic panes
    for u_m in (uc - ww * 0.165, uc + ww * 0.165):
        q(u_m - 0.045, u_m + 0.045, y0 + fw, y1 - fw, 0.078, frame_mat)
    for y_m in (y0 + wh * 0.345, y0 + wh * 0.675):
        q(u0 + fw, u1 - fw, y_m - 0.042, y_m + 0.042, 0.075, frame_mat)
    # projecting sill
    q(u0 - 0.09, u1 + 0.09, y0 - 0.11, y0 - 0.045, 0.15, frame_mat)


def add_clean_park_bench(scene, wx, wz, yaw_deg, base_y=None, length=1.75):
    """Lightweight, properly seated classical park bench: iron side frames, concrete footings, timber slats (no buried parts)."""
    if base_y is None:
        base_y = scene.ground_y(wx, wz) + 0.035
    yaw = math.radians(float(yaw_deg))
    # bench axes: length along (cos yaw, sin yaw) in world XZ; front faces (sin yaw, -cos yaw)
    lx, lz = math.cos(yaw), math.sin(yaw)
    fx, fz = math.sin(yaw), -math.cos(yaw)

    def wp(along, fwd, y):
        return (wx + lx * along + fx * fwd, y, wz + lz * along + fz * fwd)

    def obox(a0, a1, f0, f1, y0, y1, mat):
        c = [wp(a0, f0, y0), wp(a1, f0, y0), wp(a1, f1, y0), wp(a0, f1, y0)]
        top = [wp(a0, f0, y1), wp(a1, f0, y1), wp(a1, f1, y1), wp(a0, f1, y1)]
        ctr = (wx, 0.5 * (y0 + y1), wz)
        # top
        emit_quad_w(scene, top, mat, force_up=True)
        emit_quad_w(scene, c, mat, out_w=(0.0, -1.0, 0.0))
        for i in range(4):
            j = (i + 1) % 4
            q = [c[i], c[j], top[j], top[i]]
            fcx = sum(p[0] for p in q) * 0.25 - wx
            fcz = sum(p[2] for p in q) * 0.25 - wz
            emit_quad_w(scene, q, mat, out_w=(fcx, 0.0, fcz))

    hl = length * 0.5
    yb = base_y
    # concrete footings buried into paving (guarantees seat is never floating)
    for a_g in (-hl + 0.22, hl - 0.22):
        obox(a_g - 0.09, a_g + 0.09, 0.22, 0.38, yb - 0.28, yb + 0.14, "concrete_conc")
        obox(a_g - 0.09, a_g + 0.09, -0.32, -0.16, yb - 0.28, yb + 0.14, "concrete_conc")
        # iron legs
        obox(a_g - 0.035, a_g + 0.035, 0.24, 0.34, yb + 0.14, yb + 0.43, "ParkIronGreenDE")
        obox(a_g - 0.035, a_g + 0.035, -0.30, -0.20, yb + 0.14, yb + 0.43, "ParkIronGreenDE")
        # seat rail
        obox(a_g - 0.035, a_g + 0.035, -0.30, 0.34, yb + 0.38, yb + 0.44, "ParkIronGreenDE")
        # back upright tilted geometry approximated by two boxes
        obox(a_g - 0.032, a_g + 0.032, -0.34, -0.26, yb + 0.42, yb + 0.96, "ParkIronGreenDE")
    # timber seat slats (4)
    for k, f0 in enumerate((-0.27, -0.12, 0.03, 0.18)):
        obox(-hl + 0.07, hl - 0.07, f0, f0 + 0.11, yb + 0.43, yb + 0.475, "FurnDE_Timber")
    # timber back slats (3) slightly proud on back side
    for k, yy in enumerate((0.56, 0.72, 0.88)):
        obox(-hl + 0.07, hl - 0.07, -0.37 - 0.015 * k, -0.325 - 0.015 * k, yb + yy, yb + yy + 0.11, "FurnDE_Timber")


def add_stone_urn(scene, wx, wz, base_y, half=0.33, total_h=1.55, mat="StoneUrnDE"):
    """Carved pale-sandstone classical urn on square pedestal (proper profile, no bright cones)."""
    # pedestal
    add_world_box(scene, wx - half, base_y - 0.6, wz - half, wx + half, base_y + 0.32, wz + half, "SandstoneBuffDE")
    add_world_box(scene, wx - half - 0.06, base_y + 0.30, wz - half - 0.06, wx + half + 0.06, base_y + 0.42, wz + half + 0.06, mat)
    y = base_y + 0.42
    add_tapered_cyl_local(scene, wx, wz, y, y + 0.10, 0.20, 0.15, mat, segs=8)
    y += 0.10
    add_tapered_cyl_local(scene, wx, wz, y, y + 0.14, 0.14, 0.12, mat, segs=8)
    y += 0.14
    # flared urn body
    add_tapered_cyl_local(scene, wx, wz, y, y + 0.20, 0.13, 0.25, mat, segs=10)
    y += 0.20
    add_tapered_cyl_local(scene, wx, wz, y, y + 0.26, 0.25, 0.32, mat, segs=10)
    y += 0.26
    # lip rim
    add_tapered_cyl_local(scene, wx, wz, y, y + 0.09, 0.32, 0.39, mat, segs=10)
    add_world_cyl(scene, wx, wz, y + 0.02, y + 0.09, 0.385, mat, segs=10, cap_top=True)
    y += 0.09
    # subtle dark soil dish + low boxwood topiary ball (no bright red/gold cone)
    add_world_cyl(scene, wx, wz, y, y + 0.03, 0.27, "GardenBedSoilDE", segs=8, cap_top=True)
    add_world_cyl(scene, wx, wz, y + 0.03, y + 0.20, 0.20, "BoxwoodTrimDE", segs=8, cap_top=True)


def add_wall_quad_shifted(scene, fr, u0, u1, y0, y1, out_d, mat):
    """Emit a proud horizontal band quad on a face frame (for cornices, string courses)."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def pt(u, y):
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    la, lb, lc, ld = pt(u0, y0), pt(u1, y0), pt(u1, y1), pt(u0, y1)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    onx, ony = nx, -nz
    if cnx * onx + cny * ony >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], mat)


def add_schloss_schoenfeld(scene, block_id):
    """Bespoke Cycle 6 Schloss Schoenfeld: cream-white H-plan neoclassical palace with fitted multi-volume terracotta hip roofs,
    seated pedimented dormers, true classical Tuscan portico columns, multi-pane white-mullioned THA7 windows & green shutters."""
    schloss_poly = list(SCHLOSS_FOOTPRINT)
    cx, cz = 4978.7, -5079.1
    gy = sample_ground_y(scene.fsb, cx, cz)  # ~174.70 m

    floors = 2
    floor_h = 3.75
    plinth_h = 0.85
    bld = scene.add_building(
        footprint_xz=schloss_poly,
        floors=floors,
        floor_h=floor_h,
        roof="flat",
        roof_mat="roof_clay_de",
        wall_mat="SchlossWhitePlasterDE",
        plinth_h=plinth_h,
        mask=False,
        collider=True,
        name="schloss_schoenfeld_main",
    )
    eave_y = bld.eave_y  # gmin + 0.85 + 7.5
    plinth_top = bld.plinth_top_y
    terrace_y = plinth_top + 0.06
    portico_u = 15.47

    # --- Facade windows: historic multi-pane white-mullioned THA7 glass with green shutters & sandstone surrounds ---
    for ei in range(bld.n_edges):
        fr = bld.faces[str(ei)]
        L = fr["L"]
        if L < 2.6:
            continue
        nb = max(1, min(3, int(round(L / 3.3))))
        u_off = 0.72 if L < 5.0 else 0.95
        usable = max(0.8, L - 2.0 * u_off)
        ww = min(1.28, (usable / nb) * 0.52)
        wh = 2.05 if L >= 4.0 else 1.82
        out_w = (fr["nx"], 0.0, fr["nz"])

        def _squad(u_a, u_b, y_a, y_b, d, mat):
            def wp(u, y):
                return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y,
                        fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)
            emit_quad_w(scene, [wp(u_a, y_a), wp(u_b, y_a), wp(u_b, y_b), wp(u_a, y_b)], mat, out_w=out_w)

        for fl in range(floors):
            fl_y0 = plinth_top + fl * floor_h
            wy0 = fl_y0 + (0.78 if fl == 0 else 0.72)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_schloss_window(scene, fr, uc, wy0, ww, wh, "SchlossFrameWhiteDE", "SchlossWhitePlasterDE",
                                    y_ground_base=bld.y_base + 0.15)
                # sandstone sill + architrave header & keystone
                _squad(uc - ww * 0.5 - 0.18, uc + ww * 0.5 + 0.18, wy0 - 0.17, wy0 - 0.08, 0.10, "SandstoneBuffDE")
                _squad(uc - ww * 0.5 - 0.16, uc + ww * 0.5 + 0.16, wy0 + wh, wy0 + wh + 0.22, 0.11, "SchlossFrameWhiteDE")
                _squad(uc - 0.16, uc + 0.16, wy0 + wh + 0.02, wy0 + wh + 0.28, 0.14, "SandstoneBuffDE")
                # sage-green wooden shutters flanking windows
                if b in (0, nb - 1) or (ei % 4 == 0):
                    sw = 0.50
                    _squad(uc - ww * 0.5 - sw - 0.05, uc - ww * 0.5 - 0.05, wy0 + 0.02, wy0 + wh - 0.02, 0.085, "SchlossShutterSageDE")
                    _squad(uc + ww * 0.5 + 0.05, uc + ww * 0.5 + sw + 0.05, wy0 + 0.02, wy0 + wh - 0.02, 0.085, "SchlossShutterSageDE")
                    # shutter top/bottom rail shadow slots
                    _squad(uc - ww * 0.5 - sw - 0.02, uc - ww * 0.5 - 0.08, wy0 + wh * 0.48, wy0 + wh * 0.52, 0.10, "PedimentTympanumDE")
                    _squad(uc + ww * 0.5 + 0.08, uc + ww * 0.5 + sw + 0.02, wy0 + wh * 0.48, wy0 + wh * 0.52, 0.10, "PedimentTympanumDE")

    # --- Plinth / cornice bands, classical pilaster strips & rusticated quoins ---
    for i in range(bld.n_edges):
        fr = bld.faces[str(i)]
        L = fr["L"]
        add_wall_quad_shifted(scene, fr, 0.0, L, eave_y - 0.46, eave_y, 0.20, "SchlossFrameWhiteDE")
        add_wall_quad_shifted(scene, fr, 0.0, L, eave_y - 0.64, eave_y - 0.46, 0.13, "SandstoneBuffDE")
        add_wall_quad_shifted(scene, fr, 0.0, L, plinth_top + floor_h - 0.14, plinth_top + floor_h + 0.08, 0.11, "SchlossFrameWhiteDE")
        add_wall_quad_shifted(scene, fr, 0.0, L, plinth_top - 0.10, plinth_top + 0.14, 0.13, "SandstoneBuffDE")
        if L >= 3.0:
            pw = min(0.44, L * 0.11)
            add_wall_quad_shifted(scene, fr, 0.10, 0.10 + pw, plinth_top + 0.12, eave_y - 0.46, 0.095, "SchlossFrameWhiteDE")
            add_wall_quad_shifted(scene, fr, max(0.56, L - 0.10 - pw), L - 0.10, plinth_top + 0.12, eave_y - 0.46, 0.095, "SchlossFrameWhiteDE")
        if L >= 9.0:
            um = 0.5 * L
            add_wall_quad_shifted(scene, fr, um - 0.22, um + 0.22, plinth_top + 0.12, eave_y - 0.46, 0.095, "SchlossFrameWhiteDE")
        if L >= 6.0:
            for qi in range(4):
                yq0 = plinth_top + 0.30 + qi * (floor_h * 1.95 / 4.0)
                qw = 0.54 if qi % 2 == 0 else 0.42
                add_wall_quad_shifted(scene, fr, 0.03, qw, yq0, yq0 + 0.58, 0.13, "SandstoneBuffDE")
                add_wall_quad_shifted(scene, fr, L - qw, L - 0.03, yq0, yq0 + 0.58, 0.13, "SandstoneBuffDE")

    # --- Fitted multi-volume H-plan terracotta hip roof (no bounding-box overhang into notches) ---
    eave_w = eave_y + 0.58
    # west wing full depth (u -0.02..8.10, v 0..13.5)
    add_hip_roof_uv(scene, -0.45, 8.25, -0.42, 13.95, eave_w, 2.60, "roof_clay_de", ridge_axis="v", hip_inset=4.25)
    # east wing full depth
    add_hip_roof_uv(scene, 22.15, 30.68, 0.10, 14.22, eave_w, 2.60, "roof_clay_de", ridge_axis="v", hip_inset=4.25)
    # central projecting pavilion (slightly taller)
    add_hip_roof_uv(scene, 11.55, 19.35, 2.86, 10.70, eave_y + 0.56, 2.95, "roof_clay_de", ridge_axis="u", hip_inset=2.15)
    # narrow connecting links between wings and central pavilion (low hipped connectors)
    add_hip_roof_uv(scene, 7.55, 12.20, 4.95, 8.85, eave_y + 0.42, 1.75, "roof_clay_de", ridge_axis="u", hip_inset=1.35)
    add_hip_roof_uv(scene, 18.75, 22.75, 5.10, 8.75, eave_y + 0.42, 1.75, "roof_clay_de", ridge_axis="u", hip_inset=1.35)

    # --- Seated pedimented dormers recessed cleanly into the north & south roof slopes ---
    def add_dormer(u_c, v_roof0, v_roof1, ridge_v, eave_r, ridge_r, facing=-1.0):
        # facing=-1: faces -v (north/forecourt); +1 faces +v
        if facing < 0:
            v_front = v_roof0 + 0.95
            v_back = v_roof0 + 3.20
            slope_t = max(0.0, min(1.0, (v_front - v_roof0) / max(0.1, (ridge_v - v_roof0))))
        else:
            v_front = v_roof1 - 0.95
            v_back = v_roof1 - 3.20
            slope_t = max(0.0, min(1.0, (v_roof1 - v_front) / max(0.1, (v_roof1 - ridge_v))))
        y_slope = eave_r + (ridge_r - eave_r) * slope_t
        y_base = y_slope - 0.22
        dw = 1.22
        y_wall = y_slope + 1.08
        vf = v_front
        vb = v_back
        # body white cheeks extending back into the roof
        va, vb_ = (vf, vb) if facing < 0 else (vb, vf)
        add_uv_box(scene, u_c - dw * 0.5, u_c + dw * 0.5, min(va, vb_), max(va, vb_), y_base, y_wall, "SchlossWhitePlasterDE")
        # front window + frame (outward = -v when facing=-1, +v when facing=+1)
        out_w = (-SCHLOSS_SA * facing, 0.0, SCHLOSS_CA * facing)
        v_face = vf + facing * 0.025
        def dq(u0_, u1_, y0_, y1_, vv, mat, uv=None):
            pts = [(schloss_uv_to_world(u0_, vv)[0], y0_, schloss_uv_to_world(u0_, vv)[1]),
                   (schloss_uv_to_world(u1_, vv)[0], y0_, schloss_uv_to_world(u1_, vv)[1]),
                   (schloss_uv_to_world(u1_, vv)[0], y1_, schloss_uv_to_world(u1_, vv)[1]),
                   (schloss_uv_to_world(u0_, vv)[0], y1_, schloss_uv_to_world(u0_, vv)[1])]
            emit_quad_w(scene, pts, mat, out_w=out_w, uv_rect=uv)
        dq(u_c - 0.36, u_c + 0.36, y_slope + 0.22, y_wall - 0.16, v_face, "THA7WindowAtlasDE", uv=(0.04, 0.04, 0.96, 0.96))
        dq(u_c - 0.42, u_c - 0.34, y_slope + 0.16, y_wall - 0.10, v_face + facing * 0.05, "SchlossFrameWhiteDE")
        dq(u_c + 0.34, u_c + 0.42, y_slope + 0.16, y_wall - 0.10, v_face + facing * 0.05, "SchlossFrameWhiteDE")
        dq(u_c - 0.42, u_c + 0.42, y_wall - 0.20, y_wall - 0.12, v_face + facing * 0.05, "SchlossFrameWhiteDE")
        dq(u_c - 0.42, u_c + 0.42, y_slope + 0.10, y_slope + 0.18, v_face + facing * 0.05, "SchlossFrameWhiteDE")
        dq(u_c - 0.025, u_c + 0.025, y_slope + 0.18, y_wall - 0.12, v_face + facing * 0.045, "SchlossFrameWhiteDE")
        dq(u_c - 0.42, u_c + 0.42, (y_slope + y_wall) * 0.5 - 0.025, (y_slope + y_wall) * 0.5 + 0.025, v_face + facing * 0.045, "SchlossFrameWhiteDE")
        # front gable pediment triangle
        p_l = (schloss_uv_to_world(u_c - dw * 0.55, v_face)[0], y_wall - 0.02, schloss_uv_to_world(u_c - dw * 0.55, v_face)[1])
        p_r = (schloss_uv_to_world(u_c + dw * 0.55, v_face)[0], y_wall - 0.02, schloss_uv_to_world(u_c + dw * 0.55, v_face)[1])
        p_t = (schloss_uv_to_world(u_c, v_face)[0], y_wall + 0.58, schloss_uv_to_world(u_c, v_face)[1])
        emit_tri_w(scene, [p_l, p_r, p_t], "SchlossWhitePlasterDE", out_w=out_w)
        # Cycle 7: crisp pediment cornice returns (horizontal base cornice + raking white moldings + apex cap)
        v_out = v_face + facing * 0.15
        v_bk = v_face - facing * 0.05
        vv0, vv1 = min(v_out, v_bk), max(v_out, v_bk)
        add_uv_box(scene, u_c - dw * 0.66, u_c + dw * 0.66, vv0, vv1, y_wall - 0.13, y_wall + 0.01, "SchlossFrameWhiteDE")
        add_uv_box(scene, u_c - 0.085, u_c + 0.085, vv0, vv1, y_wall + 0.54, y_wall + 0.68, "SchlossFrameWhiteDE")
        if facing < 0:
            add_slope_bar_uv(scene, u_c - dw * 0.60, y_wall + 0.00, u_c, y_wall + 0.60, vv0, vv1 + 0.34, 0.115, "SchlossFrameWhiteDE")
            add_slope_bar_uv(scene, u_c + dw * 0.60, y_wall + 0.00, u_c, y_wall + 0.60, vv0, vv1 + 0.34, 0.115, "SchlossFrameWhiteDE")
        else:
            add_slope_bar_uv(scene, u_c - dw * 0.60, y_wall + 0.00, u_c, y_wall + 0.60, vv0 - 0.34, vv1, 0.115, "SchlossFrameWhiteDE")
            add_slope_bar_uv(scene, u_c + dw * 0.60, y_wall + 0.00, u_c, y_wall + 0.60, vv0 - 0.34, vv1, 0.115, "SchlossFrameWhiteDE")
        # dormer roof slopes extending back into main roof
        y_e = y_wall + 0.02
        y_a = y_wall + 0.62
        v_ov_f = v_front + facing * 0.18
        def d_pt(uu, yy, vv):
            x, z = schloss_uv_to_world(uu, vv)
            return (x, yy, z)
        for sgn in (-1.0, 1.0):
            pts = [d_pt(u_c + sgn * (dw * 0.62), y_e, v_ov_f),
                   d_pt(u_c + sgn * (dw * 0.62), y_e, v_back),
                   d_pt(u_c, y_a, v_back),
                   d_pt(u_c, y_a, v_ov_f)]
            emit_quad_w(scene, pts, "roof_clay_de", force_up=True)
        # little white ridge/gable cap bars
        add_uv_box(scene, u_c - 0.07, u_c + 0.07, min(v_ov_f, v_back), max(v_ov_f, v_back), y_a - 0.03, y_a + 0.06, "SchlossFrameWhiteDE")

    # north/forecourt-facing dormers (2 per wing for balanced symmetry + 1 central)
    add_dormer(2.05, -0.42, 13.95, 3.83, eave_w, eave_w + 2.60, facing=-1.0)
    add_dormer(5.85, -0.42, 13.95, 3.83, eave_w, eave_w + 2.60, facing=-1.0)
    add_dormer(24.48, 0.10, 14.22, 4.35, eave_w, eave_w + 2.60, facing=-1.0)
    add_dormer(28.36, 0.10, 14.22, 4.35, eave_w, eave_w + 2.60, facing=-1.0)
    add_dormer(15.47, 2.86, 10.70, 6.78, eave_y + 0.56, eave_y + 0.56 + 2.95, facing=-1.0)
    # explicit rear dormers on south-facing slopes
    def add_rear_dormer(u_c, v_eave_top, v_ridge, eave_r, ridge_r):
        v_front = v_eave_top - 0.95
        v_back = v_eave_top - 3.20
        slope_t = max(0.0, min(1.0, (v_eave_top - v_front) / max(0.1, (v_eave_top - v_ridge))))
        y_slope = eave_r + (ridge_r - eave_r) * slope_t
        out_w = (-SCHLOSS_SA, 0.0, SCHLOSS_CA)
        vf, vb = v_front, v_back
        dw = 1.22
        y_base = y_slope - 0.22
        y_wall = y_slope + 1.08
        add_uv_box(scene, u_c - dw * 0.5, u_c + dw * 0.5, min(vf, vb), max(vf, vb), y_base, y_wall, "SchlossWhitePlasterDE")
        v_face = vf + 0.025
        def dq(u0_, u1_, y0_, y1_, vv, mat, uv=None):
            pts = [(schloss_uv_to_world(u0_, vv)[0], y0_, schloss_uv_to_world(u0_, vv)[1]),
                   (schloss_uv_to_world(u1_, vv)[0], y0_, schloss_uv_to_world(u1_, vv)[1]),
                   (schloss_uv_to_world(u1_, vv)[0], y1_, schloss_uv_to_world(u1_, vv)[1]),
                   (schloss_uv_to_world(u0_, vv)[0], y1_, schloss_uv_to_world(u0_, vv)[1])]
            emit_quad_w(scene, pts, mat, out_w=out_w, uv_rect=uv)
        dq(u_c - 0.36, u_c + 0.36, y_slope + 0.22, y_wall - 0.16, v_face, "THA7WindowAtlasDE", uv=(0.04, 0.04, 0.96, 0.96))
        dq(u_c - 0.42, u_c + 0.42, y_wall - 0.20, y_wall - 0.12, v_face + 0.05, "SchlossFrameWhiteDE")
        dq(u_c - 0.42, u_c + 0.42, y_slope + 0.10, y_slope + 0.18, v_face + 0.05, "SchlossFrameWhiteDE")
        dq(u_c - 0.025, u_c + 0.025, y_slope + 0.18, y_wall - 0.12, v_face + 0.045, "SchlossFrameWhiteDE")
        p_l = (schloss_uv_to_world(u_c - dw * 0.55, v_face)[0], y_wall - 0.02, schloss_uv_to_world(u_c - dw * 0.55, v_face)[1])
        p_r = (schloss_uv_to_world(u_c + dw * 0.55, v_face)[0], y_wall - 0.02, schloss_uv_to_world(u_c + dw * 0.55, v_face)[1])
        p_t = (schloss_uv_to_world(u_c, v_face)[0], y_wall + 0.58, schloss_uv_to_world(u_c, v_face)[1])
        emit_tri_w(scene, [p_l, p_r, p_t], "SchlossWhitePlasterDE", out_w=out_w)
        y_e, y_a = y_wall + 0.02, y_wall + 0.62
        v_ov_f = v_front - 0.18
        def d_pt(uu, yy, vv):
            x, z = schloss_uv_to_world(uu, vv)
            return (x, yy, z)
        for sgn in (-1.0, 1.0):
            pts = [d_pt(u_c + sgn * (dw * 0.62), y_e, v_ov_f), d_pt(u_c + sgn * (dw * 0.62), y_e, v_back),
                   d_pt(u_c, y_a, v_back), d_pt(u_c, y_a, v_ov_f)]
            emit_quad_w(scene, pts, "roof_clay_de", force_up=True)

    add_rear_dormer(2.05, 13.95, 9.70, eave_w, eave_w + 2.60)
    add_rear_dormer(5.85, 13.95, 9.70, eave_w, eave_w + 2.60)
    add_rear_dormer(24.48, 14.22, 9.97, eave_w, eave_w + 2.60)
    add_rear_dormer(28.36, 14.22, 9.97, eave_w, eave_w + 2.60)
    add_rear_dormer(15.47, 10.70, 7.20, eave_y + 0.56, eave_y + 0.56 + 2.95)

    # --- Brick/stone chimneys with caps ---
    for (cu_, cv_) in ((2.6, 6.6), (5.3, 8.1), (25.0, 7.2), (27.8, 5.6), (15.47, 6.78)):
        rx_w, rz_w = schloss_uv_to_world(cu_, cv_)
        y_ch0 = eave_y + 1.2
        y_ch1 = eave_y + 4.55
        add_world_box(scene, rx_w - 0.48, y_ch0, rz_w - 0.48, rx_w + 0.48, y_ch1, rz_w + 0.48, "brick_sand_de")
        add_world_box(scene, rx_w - 0.60, y_ch1, rz_w - 0.60, rx_w + 0.60, y_ch1 + 0.22, rz_w + 0.60, "SandstoneBuffDE")
        for ox_c in (-0.24, 0.24):
            add_world_cyl(scene, rx_w + ox_c, rz_w, y_ch1 + 0.22, y_ch1 + 0.52, 0.13, "TerracottaDE", segs=8, cap_top=True)

    # --- Central classical portico aligned to palace rotated frame: terrace, 4 true Tuscan columns, entablature & pediment ---
    # raised terrace below portico (top flush to plinth + 0.06, buried 1.6m)
    add_uv_box(scene, portico_u - 3.15, portico_u + 3.15, -0.62, 3.35, gy - 1.8, terrace_y, "SandstoneBuffDE", skip_bottom=True)
    # front approach steps descending toward forecourt
    for st in range(4):
        su = 2.55
        sv0 = -0.62 - 0.32 * (st + 1)
        sv1 = -0.62 - 0.32 * st
        sy = terrace_y - 0.22 * (st + 1)
        add_uv_box(scene, portico_u - su, portico_u + su, sv0, sv1, gy - 1.4, sy, "SandstoneBuffDE", skip_bottom=True)

    # columns: 4 true cylindrical Tuscan columns with plinth, torus base, entasis shaft, echinus capital & square abacus
    col_v = -0.18
    col_top = eave_y - 0.64
    for du_col in (-2.28, -0.78, 0.78, 2.28):
        cu_ = portico_u + du_col
        cwx, cwz = schloss_uv_to_world(cu_, col_v)
        # square plinth (0.74m)
        add_uv_box(scene, cu_ - 0.37, cu_ + 0.37, col_v - 0.37, col_v + 0.37, terrace_y - 0.1, terrace_y + 0.22, "PorticoCreamDE")
        # molded torus base rings
        add_tapered_cyl_local(scene, cwx, cwz, terrace_y + 0.22, terrace_y + 0.32, 0.36, 0.36, "PorticoCreamDE", segs=12)
        add_tapered_cyl_local(scene, cwx, cwz, terrace_y + 0.32, terrace_y + 0.40, 0.34, 0.29, "PorticoCreamDE", segs=12)
        # tapered shaft with subtle entasis (three stacked tapered sections -> smooth antique profile)
        y_s0 = terrace_y + 0.40
        y_cap0 = col_top - 0.34
        seg_h = (y_cap0 - y_s0) / 3.0
        radii = (0.285, 0.272, 0.258, 0.242)
        for k_s in range(3):
            ya = y_s0 + seg_h * k_s
            yb = ya + seg_h
            add_tapered_cyl_local(scene, cwx, cwz, ya, yb, radii[k_s], radii[k_s + 1], "PorticoCreamDE", segs=12)
        # echinus capital flaring to abacus
        add_tapered_cyl_local(scene, cwx, cwz, y_cap0, y_cap0 + 0.14, 0.242, 0.31, "PorticoCreamDE", segs=12)
        add_tapered_cyl_local(scene, cwx, cwz, y_cap0 + 0.14, y_cap0 + 0.24, 0.31, 0.36, "PorticoCreamDE", segs=12)
        # square abacus
        add_uv_box(scene, cu_ - 0.40, cu_ + 0.40, col_v - 0.40, col_v + 0.40, y_cap0 + 0.24, col_top, "PorticoCreamDE")

    # profiled neoclassical entablature (architrave / frieze / cornice) supported squarely on column abaci
    add_uv_box(scene, portico_u - 3.05, portico_u + 3.05, -0.58, 3.35, col_top, col_top + 0.30, "PorticoCreamDE", skip_bottom=True)
    add_uv_box(scene, portico_u - 2.96, portico_u + 2.96, -0.42, 3.35, col_top + 0.30, col_top + 0.82, "PorticoCreamDE", skip_bottom=True)
    add_uv_box(scene, portico_u - 3.25, portico_u + 3.25, -0.72, 3.35, col_top + 0.82, col_top + 1.00, "SchlossFrameWhiteDE", skip_bottom=True)
    add_uv_box(scene, portico_u - 3.36, portico_u + 3.36, -0.88, 3.35, col_top + 1.00, col_top + 1.12, "PorticoCreamDE", skip_bottom=True)
    # Cycle 7: bright warm soffit panel under the architrave so the shaded portico underside stays legible
    add_uv_box(scene, portico_u - 3.00, portico_u + 3.00, -0.54, 3.25, col_top - 0.035, col_top - 0.005, "PorticoSoffitDE", skip_bottom=False)

    # triangular pediment with recessed ochre tympanum & white raking cornices
    ped_base = col_top + 1.12
    ped_apex = ped_base + 2.05
    ped_vf = -0.80
    ped_vb = 2.35
    hw = 3.32
    # front tympanum triangle (ochre shadow recess)
    def wpt_uv(uu, yy, vv):
        x, z = schloss_uv_to_world(uu, vv)
        return (x, yy, z)
    emit_tri_w(scene, [wpt_uv(portico_u - hw, ped_base, ped_vf), wpt_uv(portico_u + hw, ped_base, ped_vf),
                       wpt_uv(portico_u, ped_apex, ped_vf)], "PedimentTympanumDE",
               out_w=(SCHLOSS_SA, 0.0, -SCHLOSS_CA))
    # Cycle 10: deeper shaded tympanum field (inner recessed triangle) + lighter relief triangle around the white medallion
    emit_tri_w(scene, [wpt_uv(portico_u - hw * 0.86, ped_base + 0.10, ped_vf + 0.015), wpt_uv(portico_u + hw * 0.86, ped_base + 0.10, ped_vf + 0.015),
                       wpt_uv(portico_u, ped_apex - 0.16, ped_vf + 0.015)], "TympanumShadeDE",
               out_w=(SCHLOSS_SA, 0.0, -SCHLOSS_CA))
    emit_tri_w(scene, [wpt_uv(portico_u - hw * 0.50, ped_base + 0.24, ped_vf + 0.030), wpt_uv(portico_u + hw * 0.50, ped_base + 0.24, ped_vf + 0.030),
                       wpt_uv(portico_u, ped_apex - 0.44, ped_vf + 0.030)], "PedimentTympanumDE",
               out_w=(SCHLOSS_SA, 0.0, -SCHLOSS_CA))
    # pediment depth body (side cheeks & back)
    add_uv_box(scene, portico_u - hw, portico_u + hw, ped_vf, ped_vb, ped_base - 0.12, ped_base, "PorticoCreamDE", skip_bottom=True)
    # Cycle 7: crisp pediment cornice returns — horizontal base return blocks under raking bars + slim raking white cornice + apex cap
    for su_ in (-1.0, 1.0):
        u_ret = portico_u + su_ * hw
        add_uv_box(scene, min(u_ret - 0.30 * su_, u_ret + 0.30 * su_), max(u_ret - 0.30 * su_, u_ret + 0.30 * su_),
                   ped_vf - 0.24, ped_vf + 0.10, ped_base - 0.02, ped_base + 0.11, "SchlossFrameWhiteDE")
    add_uv_box(scene, portico_u - 0.19, portico_u + 0.19, ped_vf - 0.24, ped_vf + 0.10, ped_apex - 0.02, ped_apex + 0.15, "SchlossFrameWhiteDE")
    # white raking cornice bars on both slopes, tidy flush return projecting past apex/base
    add_slope_bar_uv(scene, portico_u - hw - 0.03, ped_base + 0.05, portico_u, ped_apex + 0.07, ped_vf - 0.19, ped_vf + 0.04, 0.24, "SchlossFrameWhiteDE")
    add_slope_bar_uv(scene, portico_u + hw + 0.03, ped_base + 0.05, portico_u, ped_apex + 0.07, ped_vf - 0.19, ped_vf + 0.04, 0.24, "SchlossFrameWhiteDE")
    # tympanum inner frame / carved pilasters and round medallion
    for su_ in (-1.0, 1.0):
        px_, pz_ = schloss_uv_to_world(portico_u + su_ * (hw - 0.42), ped_vf + 0.08)
        add_world_box(scene, px_ - 0.12, ped_base + 0.05, pz_ - 0.12, px_ + 0.12, ped_base + 1.15, pz_ + 0.12, "SchlossFrameWhiteDE")
    # small carved tympanum medallion as 12-gon vertical polygon
    med_ring = []
    for k_m in range(14):
        ang_m = 2.0 * math.pi * k_m / 14.0
        uu_m = portico_u + math.cos(ang_m) * 0.38
        yy_m = ped_base + 0.76 + math.sin(ang_m) * 0.38
        med_ring.append(wpt_uv(uu_m, yy_m, ped_vf - 0.070))
    for k_m in range(1, 13):
        emit_tri_w(scene, [med_ring[0], med_ring[k_m], med_ring[k_m + 1]], "SchlossFrameWhiteDE",
                   out_w=(SCHLOSS_SA, 0.0, -SCHLOSS_CA))

    # --- Ornate sandstone-framed entrance portal with fanlight & carved hood ---
    pv_wall = 3.27
    def pq(u0_, u1_, y0_, y1_, vv, mat):
        pts = [wpt_uv(u0_, y0_, vv), wpt_uv(u1_, y0_, vv), wpt_uv(u1_, y1_, vv), wpt_uv(u0_, y1_, vv)]
        emit_quad_w(scene, pts, mat, out_w=(SCHLOSS_SA, 0.0, -SCHLOSS_CA))
    pq(portico_u - 1.10, portico_u + 1.10, terrace_y, terrace_y + 2.72, pv_wall - 0.12, "SandstoneBuffDE")
    pq(portico_u - 0.86, portico_u + 0.86, terrace_y, terrace_y + 2.45, pv_wall - 0.16, "ShutterGreenDE")
    pq(portico_u - 0.68, portico_u + 0.68, terrace_y, terrace_y + 2.30, pv_wall - 0.19, "StageTimberDE")
    pq(portico_u - 0.06, portico_u + 0.06, terrace_y + 0.72, terrace_y + 1.55, pv_wall - 0.23, "BronzeStatueDE")
    pq(portico_u - 0.78, portico_u + 0.78, terrace_y + 2.48, terrace_y + 2.68, pv_wall - 0.16, "THA7WindowAtlasDE",)
    add_uv_box(scene, portico_u - 1.28, portico_u + 1.28, pv_wall - 0.38, pv_wall + 0.05, terrace_y + 2.72, terrace_y + 2.95, "SchlossFrameWhiteDE")

    # --- Ground-floor plinth windows with iron grilles & sills on wide wing faces ---
    for ei_b in range(bld.n_edges):
        fr_b = bld.faces[str(ei_b)]
        Lb = fr_b["L"]
        if Lb < 6.5:
            continue
        nb_b = max(1, min(2, int(round(Lb / 5.0))))
        u_off_b = min(1.2, Lb * 0.16)
        usable_b = max(1.0, Lb - 2.0 * u_off_b)
        for bi_w in range(nb_b):
            if (ei_b + bi_w) % 2 == 1:
                continue
            uc_b = u_off_b + usable_b * (bi_w + 0.5) / nb_b
            yb_lo = plinth_top - 0.56
            yb_hi = plinth_top - 0.14
            add_wall_quad_shifted(scene, fr_b, uc_b - 0.42, uc_b + 0.42, yb_lo, yb_hi, 0.055, "plinth_dark_de")
            add_wall_quad_shifted(scene, fr_b, uc_b - 0.50, uc_b + 0.50, yb_lo - 0.07, yb_lo, 0.14, "SandstoneBuffDE")
            for gb_off in (-0.22, 0.0, 0.22):
                add_wall_quad_shifted(scene, fr_b, uc_b + gb_off - 0.025, uc_b + gb_off + 0.025, yb_lo, yb_hi, 0.095, "GalvSteelDE")

    # --- Carved pale-sandstone classical urns flanking the portico terrace (replaces low-poly red cones) ---
    for du_u in (-3.45, 3.45):
        ux_w, uz_w = schloss_uv_to_world(portico_u + du_u, -0.55)
        gy_u = scene.ground_y(ux_w, uz_w)
        add_stone_urn(scene, ux_w, uz_w, gy_u + 0.05, half=0.34, total_h=1.7, mat="PorticoCreamDE")

    # --- Two classical stone urns at the forecourt/fountain approach axis ---
    for (uu_, vv_) in ((portico_u - 3.2, -6.2), (portico_u + 3.2, -6.2)):
        ux_w, uz_w = schloss_uv_to_world(uu_, vv_)
        gy_u = scene.ground_y(ux_w, uz_w)
        add_stone_urn(scene, ux_w, uz_w, gy_u + 0.04, half=0.31, total_h=1.55, mat="StoneUrnDE")



def add_bronze_tube(scene, p0, p1, r0, r1, mat="VerdigrisBronzeDE", segs=6, cap_end=True):
    """Sloped tapered bronze limb / drapery tube between two world points with guaranteed outward winding."""
    dx_, dy_, dz_ = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L_ = math.sqrt(dx_ * dx_ + dy_ * dy_ + dz_ * dz_) or 1e-4
    ux_, uy_, uz_ = dx_ / L_, dy_ / L_, dz_ / L_
    if abs(uy_) < 0.9:
        ax_, ay_, az_ = uz_, 0.0, -ux_
    else:
        ax_, ay_, az_ = 1.0, 0.0, 0.0
    al_ = math.sqrt(ax_ * ax_ + ay_ * ay_ + az_ * az_) or 1e-4
    ax_, ay_, az_ = ax_ / al_, ay_ / al_, az_ / al_
    bx_ = uy_ * az_ - uz_ * ay_
    by_ = uz_ * ax_ - ux_ * az_
    bz_ = ux_ * ay_ - uy_ * ax_
    rb, rt = [], []
    for k in range(segs):
        th = 2.0 * math.pi * k / segs
        ca, sa = math.cos(th), math.sin(th)
        nx_, ny_, nz_ = ax_ * ca + bx_ * sa, ay_ * ca + by_ * sa, az_ * ca + bz_ * sa
        rb.append(scene.to_local(p0[0] + nx_ * r0, p0[1] + ny_ * r0, p0[2] + nz_ * r0))
        rt.append(scene.to_local(p1[0] + nx_ * r1, p1[1] + ny_ * r1, p1[2] + nz_ * r1))
    mid_l = scene.to_local(0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2]))
    for k in range(segs):
        kn = (k + 1) % segs
        a_l, b_l, c_l, d_l = rb[k], rb[kn], rt[kn], rt[k]
        e1 = (b_l[0] - a_l[0], b_l[1] - a_l[1], b_l[2] - a_l[2])
        e2 = (d_l[0] - a_l[0], d_l[1] - a_l[1], d_l[2] - a_l[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        qc = (0.25 * (a_l[0] + b_l[0] + c_l[0] + d_l[0]), 0.25 * (a_l[1] + b_l[1] + c_l[1] + d_l[1]), 0.25 * (a_l[2] + b_l[2] + c_l[2] + d_l[2]))
        if nx * (qc[0] - mid_l[0]) + ny * (qc[1] - mid_l[1]) + nz * (qc[2] - mid_l[2]) < 0.0:
            scene.mesh.add_quad_auto_uv(b_l, a_l, d_l, c_l, mat, smooth=True)
        else:
            scene.mesh.add_quad_auto_uv(a_l, b_l, c_l, d_l, mat, smooth=True)


def _ensure_forecourt_grid(scene):
    """Build/cache the exact terrain-conforming forecourt paving height grid used by both paving mesh and fountain rings."""
    grid = getattr(scene, "_ks035_fc_grid", None)
    if grid is not None:
        return grid
    fx0, fx1 = 4968.7, 4990.3
    fz0, fz1 = -5104.1, -5084.0
    nxf, nzf = 14, 13
    gy_grid = {}
    for ix in range(nxf + 1):
        wxg = fx0 + (fx1 - fx0) * ix / nxf
        for iz in range(nzf + 1):
            wzg = fz0 + (fz1 - fz0) * iz / nzf
            gy_grid[(ix, iz)] = scene.ground_y(wxg, wzg) + 0.080
    grid = (fx0, fx1, fz0, fz1, nxf, nzf, gy_grid)
    scene._ks035_fc_grid = grid
    return grid


def forecourt_surface_y(scene, wx, wz):
    """Cycle 7: exact height of the rendered Schloss forecourt paving (bilinear grid) or live terrain outside paving."""
    grid = _ensure_forecourt_grid(scene)
    gy = scene.ground_y(wx, wz)
    fx0, fx1, fz0, fz1, nxf, nzf, gy_grid = grid
    if fx0 <= wx <= fx1 and fz0 <= wz <= fz1:
        fx = (wx - fx0) / (fx1 - fx0) * nxf
        fz = (wz - fz0) / (fz1 - fz0) * nzf
        ix = min(nxf - 1, max(0, int(fx)))
        iz = min(nzf - 1, max(0, int(fz)))
        tx = fx - ix
        tz = fz - iz
        y00 = gy_grid[(ix, iz)]
        y10 = gy_grid[(ix + 1, iz)]
        y01 = gy_grid[(ix, iz + 1)]
        y11 = gy_grid[(ix + 1, iz + 1)]
        return (y00 * (1.0 - tx) + y10 * tx) * (1.0 - tz) + (y01 * (1.0 - tx) + y11 * tx) * tz
    return gy


def _terrain_ring_band(scene, wx, wz, r_in, r_out, lift_in, lift_out, mat, segs=64, y_mode="fc", smooth=True, y_add_in=0.0, y_add_out=0.0):
    """Clean smooth circular band whose vertices follow exact paving/terrain height (no gaps or wavy seams)."""
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    base_fn = (lambda x, z: forecourt_surface_y(scene, x, z)) if y_mode == "fc" else (lambda x, z: scene.ground_y(x, z))
    ri_idx, ro_idx = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        if r_in > 1e-4:
            xi, zi = wx + ca * r_in, wz + sa * r_in
            yi = base_fn(xi, zi) + lift_in + y_add_in
            ri_idx.append(scene.mesh.add_vert(xi - ax, -(zi - az), yi - ay))
        xo, zo = wx + ca * r_out, wz + sa * r_out
        yo = base_fn(xo, zo) + lift_out + y_add_out
        ro_idx.append(scene.mesh.add_vert(xo - ax, -(zo - az), yo - ay))
    if r_in <= 1e-4:
        yc = base_fn(wx, wz) + lift_in + y_add_in
        c_idx = scene.mesh.add_vert(wx - ax, -(wz - az), yc - ay)
        for i in range(segs):
            j = (i + 1) % segs
            # world +sin(angle) maps to local -Y, so CCW-from-above winding is (center, ring[j], ring[i])
            scene.mesh.add_face((c_idx, ro_idx[j], ro_idx[i]), mat,
                                uvs=[(0.5, 0.5), (0.5, 0.5), (0.5, 0.5)], smooth=False)
        return
    for i in range(segs):
        j = (i + 1) % segs
        # top face +Z normal in local up coords (world +sin -> local -Y reverses ring order)
        scene.mesh.add_face((ri_idx[i], ri_idx[j], ro_idx[j], ro_idx[i]), mat,
                            uvs=[(0.0, 0.0), (0.0, 0.1), (0.1, 0.1), (0.1, 0.0)], smooth=smooth)


def _terrain_wall_skirt(scene, wx, wz, r, depth, mat, segs=64, y_mode="fc", top_lift=0.0):
    """Outer buried cylindrical skirt following terrain so circular ring has no visible gap edge."""
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    base_fn = (lambda x, z: forecourt_surface_y(scene, x, z)) if y_mode == "fc" else (lambda x, z: scene.ground_y(x, z))
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        x0, z0 = wx + math.cos(a0) * r, wz + math.sin(a0) * r
        x1, z1 = wx + math.cos(a1) * r, wz + math.sin(a1) * r
        y0 = base_fn(x0, z0) + top_lift
        y1 = base_fn(x1, z1) + top_lift
        pts_w = [(x0, y0, z0), (x1, y1, z1), (x1, y1 - depth, z1), (x0, y0 - depth, z0)]
        emit_quad_w(scene, pts_w, mat, out_w=(math.cos(0.5 * (a0 + a1)), 0.0, math.sin(0.5 * (a0 + a1))))


def add_schlossbrunnen(scene, wx=FOUNTAIN_WX, wz=FOUNTAIN_WZ):
    """Cycle 7 real-photo-matched Schlossbrunnen: smooth 64-seg terrain-flush circular fan-cobble plaza with clean beveled
    granite ring transition (ZERO wavy dark seam), 48-seg level molded sandstone basin, reflective pool, rotated square
    sandstone plinth & refined classical patinated verdigris 3-figure draped Figurengruppe with delicate water streams."""
    gy = sample_ground_y(scene.fsb, wx, wz)  # ~174.34 m
    y_base = gy - 1.35

    # 1. Smooth 64-seg circular plaza flush with exact paving surface; clean beveled granite ring transition
    #    inner ring around basin collar (r 2.855..3.36), calm stone field (r 3.36..4.95), beveled outer granite ring (4.95..5.48),
    #    thin outer flush fillet (5.48..5.72) blending into rectangular plaza pavers with zero wave.
    _terrain_ring_band(scene, wx, wz, 2.855, 3.40, 0.046, 0.046, "FountainRingGraniteDE", segs=64, smooth=False)
    _terrain_ring_band(scene, wx, wz, 3.40, 4.90, 0.040, 0.040, "FountainFieldStoneDE", segs=64, smooth=False)
    _terrain_ring_band(scene, wx, wz, 4.90, 5.52, 0.048, 0.048, "FountainRingGraniteDE", segs=64, smooth=False)
    _terrain_ring_band(scene, wx, wz, 5.52, 5.72, 0.044, 0.008, "FountainRingGraniteDE", segs=64, smooth=False)
    _terrain_wall_skirt(scene, wx, wz, 5.72, 0.55, "FountainRingGraniteDE", segs=64, top_lift=0.008)

    # 2. Clean single cylindrical basin: 48-seg annular wall from deep skirt to +0.80, molded overhanging rim (smooth, no z-fighting)
    sb = 48
    add_annulus_ring(scene, wx, wz, y_base, gy + 0.80, 2.345, 2.62, "FountainBuffStoneDE", segs=sb,
                     cap_top=False, cap_bot=False, smooth=True)
    # inner basin floor & reflective water surface (slightly below rim, clean radius inside wall)
    add_world_cyl(scene, wx, wz, gy + 0.02, gy + 0.10, 2.335, "FountainBuffDarkDE", segs=sb, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.56, gy + 0.62, 2.330, "LakeWaterDE", segs=40, cap_top=True)
    # overhanging molded rim: wide lower lip ring + upper narrower collar ring (crisp level annuli)
    add_annulus_ring(scene, wx, wz, gy + 0.74, gy + 0.90, 2.27, 2.80, "FountainBuffRimDE", segs=sb,
                     cap_top=True, cap_bot=True, smooth=True)
    add_annulus_ring(scene, wx, wz, gy + 0.90, gy + 0.965, 2.36, 2.70, "FountainBuffRimDE", segs=sb,
                     cap_top=True, cap_bot=False, smooth=True)
    # dark plinth collar ring where basin meets cobble plaza (meets inner granite ring at r=2.86)
    add_annulus_ring(scene, wx, wz, gy - 0.35, gy + 0.170, 2.62, 2.865, "FountainBuffDarkDE", segs=sb,
                     cap_top=True, cap_bot=False, smooth=True)

    # 3. stepped square buff-sandstone central plinth in palace rotation
    fu, fv = FOUNTAIN_UV
    add_uv_box(scene, fu - 0.68, fu + 0.68, fv - 0.68, fv + 0.68, gy - 0.15, gy + 0.96, "FountainBuffStoneDE", skip_bottom=True)
    add_uv_box(scene, fu - 0.80, fu + 0.80, fv - 0.80, fv + 0.80, gy + 0.96, gy + 1.10, "FountainBuffRimDE", skip_bottom=True)
    add_uv_box(scene, fu - 0.60, fu + 0.60, fv - 0.60, fv + 0.60, gy + 1.10, gy + 1.16, "FountainBuffDarkDE", skip_bottom=True)

    # 4. patinated verdigris green-bronze Figurengruppe: smooth lofted classical draped figures with layered robes & refined heads/limbs
    y_sc = gy + 1.16
    # bronze foot ring on plinth top
    add_tapered_cyl_local(scene, wx, wz, y_sc, y_sc + 0.085, 0.58, 0.54, "FountainBuffDarkDE", segs=20)
    # NOTE: foot ring rendered as dark bronze-tinted plinth collar; figures rise from y_sc + 0.07
    y_f = y_sc + 0.06

    def _loft_fig(prof, segs=10, mat="VerdigrisBronzeDE", cap_top=True, cap_bot=False):
        """Smooth lofted sculptural figure from stations [(y, rx, rz, ox, oz), ...] relative to (wx, wz, y_f)."""
        rings = []
        for (yy, rx, rz, ox, oz) in prof:
            ring = []
            cx_, cz_ = wx + ox, wz + oz
            for k in range(segs):
                th = 2.0 * math.pi * k / segs
                px_ = cx_ + math.cos(th) * rx
                pz_ = cz_ + math.sin(th) * rz
                ring.append(scene.to_local(px_, y_f + yy, pz_))
            rings.append(ring)
        n_r = len(rings)
        for si in range(n_r - 1):
            p0, p1 = prof[si], prof[si + 1]
            c0 = scene.to_local(wx + p0[3], y_f + p0[0], wz + p0[4])
            c1 = scene.to_local(wx + p1[3], y_f + p1[0], wz + p1[4])
            mid = (0.5 * (c0[0] + c1[0]), 0.5 * (c0[1] + c1[1]), 0.5 * (c0[2] + c1[2]))
            ra, rb_ = rings[si], rings[si + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                a_l, b_l, c_l, d_l = ra[k], ra[kn], rb_[kn], rb_[k]
                e1 = (b_l[0] - a_l[0], b_l[1] - a_l[1], b_l[2] - a_l[2])
                e2 = (d_l[0] - a_l[0], d_l[1] - a_l[1], d_l[2] - a_l[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                nz = e1[0] * e2[1] - e1[1] * e2[0]
                qc = (0.25 * (a_l[0] + b_l[0] + c_l[0] + d_l[0]), 0.25 * (a_l[1] + b_l[1] + c_l[1] + d_l[1]), 0.25 * (a_l[2] + b_l[2] + c_l[2] + d_l[2]))
                uv0 = (k / segs, si / max(1, n_r - 1))
                uv1 = ((k + 1) / segs, (si + 1) / max(1, n_r - 1))
                if nx * (qc[0] - mid[0]) + ny * (qc[1] - mid[1]) + nz * (qc[2] - mid[2]) < 0.0:
                    scene.mesh.add_quad_auto_uv(b_l, a_l, d_l, c_l, mat, smooth=True)
                else:
                    scene.mesh.add_quad_auto_uv(a_l, b_l, c_l, d_l, mat, smooth=True)
        if cap_top:
            lt = prof[-1]
            c_l = scene.to_local(wx + lt[3], y_f + lt[0], wz + lt[4])
            ct = scene.mesh.add_vert(*c_l)
            for k in range(segs):
                kn = (k + 1) % segs
                scene.mesh.add_face([ct, scene.mesh.add_vert(*rings[-1][kn]), scene.mesh.add_vert(*rings[-1][k])], mat,
                                    uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=True)
        if cap_bot:
            lb = prof[0]
            c_l = scene.to_local(wx + lb[3], y_f + lb[0], wz + lb[4])
            cb = scene.mesh.add_vert(*c_l)
            for k in range(segs):
                kn = (k + 1) % segs
                scene.mesh.add_face([cb, scene.mesh.add_vert(*rings[0][k]), scene.mesh.add_vert(*rings[0][kn])], mat,
                                    uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=True)

    def _head(cx_off, cz_off, y0, size=1.0, mat="VerdigrisBronzeDE"):
        """Cycle 10: finely sculpted classical head with cranium, brow ridge, cheek/jaw plane, sculpted nose, ears, chin & hair/veil bun."""
        prof = [
            (y0 - 0.06, 0.068 * size, 0.074 * size, cx_off, cz_off + 0.008),
            (y0 + 0.01, 0.088 * size, 0.102 * size, cx_off, cz_off + 0.004),
            (y0 + 0.07, 0.112 * size, 0.130 * size, cx_off, cz_off),
            (y0 + 0.13, 0.126 * size, 0.140 * size, cx_off, cz_off + 0.008),
            (y0 + 0.19, 0.124 * size, 0.136 * size, cx_off, cz_off + 0.012),
            (y0 + 0.25, 0.104 * size, 0.114 * size, cx_off, cz_off + 0.016),
            (y0 + 0.30, 0.064 * size, 0.074 * size, cx_off, cz_off + 0.02),
            (y0 + 0.34, 0.024 * size, 0.030 * size, cx_off, cz_off + 0.02),
        ]
        _loft_fig(prof, segs=10, mat=mat, cap_top=True, cap_bot=False)
        # Cycle 11: deep-patina eye sockets + cheek planes + lighter patina brow/nose ridge highlight
        for sgn_eye in (-1.0, 1.0):
            _loft_fig([(y0 + 0.145 * size, 0.024 * size, 0.020 * size, cx_off + sgn_eye * 0.048 * size, cz_off - 0.116 * size),
                       (y0 + 0.168 * size, 0.030 * size, 0.024 * size, cx_off + sgn_eye * 0.048 * size, cz_off - 0.118 * size),
                       (y0 + 0.186 * size, 0.022 * size, 0.018 * size, cx_off + sgn_eye * 0.048 * size, cz_off - 0.114 * size)],
                      segs=5, mat="VerdigrisBronzeDarkDE", cap_top=True, cap_bot=True)
            # Cycle 12: upper & lower eyelid rims + mid-patina eyeball slit (classical statue gaze)
            add_bronze_tube(scene, (wx + cx_off + sgn_eye * 0.026 * size, y_f + y0 + 0.183, wz + cz_off - 0.116 * size),
                            (wx + cx_off + sgn_eye * 0.070 * size, y_f + y0 + 0.176, wz + cz_off - 0.108 * size),
                            0.012 * size, 0.010 * size, mat, segs=4)
            add_bronze_tube(scene, (wx + cx_off + sgn_eye * 0.028 * size, y_f + y0 + 0.150, wz + cz_off - 0.118 * size),
                            (wx + cx_off + sgn_eye * 0.068 * size, y_f + y0 + 0.154, wz + cz_off - 0.110 * size),
                            0.010 * size, 0.009 * size, mat, segs=4)
            # cheekbone highlight ridge (light patina)
            add_bronze_tube(scene, (wx + cx_off + sgn_eye * 0.058 * size, y_f + y0 + 0.126, wz + cz_off - 0.108 * size),
                            (wx + cx_off + sgn_eye * 0.096 * size, y_f + y0 + 0.108, wz + cz_off - 0.064 * size),
                            0.020 * size, 0.018 * size, "VerdigrisBronzeLightDE", segs=5)
        # forehead / hair-line patina highlight band
        add_bronze_tube(scene, (wx + cx_off - 0.070 * size, y_f + y0 + 0.240, wz + cz_off - 0.056 * size),
                        (wx + cx_off + 0.070 * size, y_f + y0 + 0.240, wz + cz_off - 0.056 * size),
                        0.018 * size, 0.018 * size, "VerdigrisBronzeLightDE", segs=5)
        # brow ridge & orbital plane shadow line
        add_bronze_tube(scene, (wx + cx_off - 0.086 * size, y_f + y0 + 0.178, wz + cz_off - 0.102 * size),
                        (wx + cx_off + 0.086 * size, y_f + y0 + 0.178, wz + cz_off - 0.102 * size),
                        0.026 * size, 0.026 * size, "VerdigrisBronzeLightDE", segs=6)
        # sculpted nose bridge -> tip -> philtrum (lighter rim highlight on bridge)
        add_bronze_tube(scene, (wx + cx_off, y_f + y0 + 0.180, wz + cz_off - 0.108 * size),
                        (wx + cx_off, y_f + y0 + 0.118, wz + cz_off - 0.152 * size),
                        0.028 * size, 0.032 * size, "VerdigrisBronzeLightDE", segs=6)
        add_bronze_tube(scene, (wx + cx_off, y_f + y0 + 0.118, wz + cz_off - 0.152 * size),
                        (wx + cx_off, y_f + y0 + 0.072, wz + cz_off - 0.128 * size),
                        0.032 * size, 0.021 * size, mat, segs=6)
        # nostril shadow under nose tip
        add_bronze_tube(scene, (wx + cx_off - 0.028 * size, y_f + y0 + 0.070, wz + cz_off - 0.134 * size),
                        (wx + cx_off + 0.028 * size, y_f + y0 + 0.070, wz + cz_off - 0.134 * size),
                        0.016 * size, 0.016 * size, "VerdigrisBronzeDarkDE", segs=5)
        # lips / mouth bar + dimpled chin
        add_bronze_tube(scene, (wx + cx_off - 0.040 * size, y_f + y0 + 0.046, wz + cz_off - 0.118 * size),
                        (wx + cx_off + 0.040 * size, y_f + y0 + 0.046, wz + cz_off - 0.118 * size),
                        0.018 * size, 0.018 * size, "VerdigrisBronzeDarkDE", segs=5)
        _loft_fig([(y0 - 0.055, 0.038 * size, 0.040 * size, cx_off, cz_off - 0.072 * size),
                   (y0 - 0.018, 0.054 * size, 0.050 * size, cx_off, cz_off - 0.066 * size),
                   (y0 + 0.022, 0.056 * size, 0.044 * size, cx_off, cz_off - 0.056 * size)],
                  segs=6, mat=mat, cap_top=True, cap_bot=True)
        # ears (left & right sculpted ovals)
        for sgn_e in (-1.0, 1.0):
            _loft_fig([(y0 + 0.05, 0.028 * size, 0.038 * size, cx_off + sgn_e * 0.127 * size, cz_off + 0.018),
                       (y0 + 0.115, 0.030 * size, 0.044 * size, cx_off + sgn_e * 0.132 * size, cz_off + 0.020),
                       (y0 + 0.178, 0.022 * size, 0.032 * size, cx_off + sgn_e * 0.122 * size, cz_off + 0.018)],
                      segs=5, mat=mat, cap_top=True, cap_bot=True)
        # hair / veil mass & Classical topknot bun at back
        add_bronze_tube(scene, (wx + cx_off, y_f + y0 + 0.19, wz + cz_off + 0.085 * size),
                        (wx + cx_off, y_f + y0 + 0.245, wz + cz_off + 0.175 * size), 0.082 * size, 0.056 * size,
                        "VerdigrisBronzeDarkDE" if mat == "VerdigrisBronzeDE" else mat, segs=7)
        add_bronze_tube(scene, (wx + cx_off - 0.075 * size, y_f + y0 + 0.135, wz + cz_off + 0.115 * size),
                        (wx + cx_off + 0.075 * size, y_f + y0 + 0.135, wz + cz_off + 0.115 * size),
                        0.045 * size, 0.045 * size, "VerdigrisBronzeDarkDE", segs=6)

    def _limb_chain(pts, radii, mat="VerdigrisBronzeDE", segs=7):
        for i_ in range(len(pts) - 1):
            add_bronze_tube(scene, pts[i_], pts[i_ + 1], radii[i_], radii[i_ + 1], mat, segs=segs)

    def _hand(px_, py_, pz_, mat="VerdigrisBronzeDE"):
        """Cycle 10: sculpted palm with thumb and three fanned fingers (reads at extreme closeup)."""
        _loft_fig([(py_ - y_f - 0.024, 0.046, 0.038, px_ - wx, pz_ - wz),
                   (py_ - y_f + 0.010, 0.060, 0.046, px_ - wx, pz_ - wz),
                   (py_ - y_f + 0.055, 0.058, 0.042, px_ - wx, pz_ - wz),
                   (py_ - y_f + 0.082, 0.040, 0.032, px_ - wx, pz_ - wz)],
                  segs=7, mat=mat, cap_top=True, cap_bot=True)
        # thumb sweeping outward-forward (with rounded knuckle + light-patina nail tip)
        add_bronze_tube(scene, (px_ - 0.036, py_ + 0.012, pz_ - 0.018),
                        (px_ - 0.064, py_ + 0.036, pz_ - 0.030), 0.023, 0.020, mat, segs=5)
        add_bronze_tube(scene, (px_ - 0.064, py_ + 0.036, pz_ - 0.030),
                        (px_ - 0.088, py_ + 0.056, pz_ - 0.042), 0.019, 0.013, mat, segs=5)
        add_bronze_tube(scene, (px_ - 0.090, py_ + 0.058, pz_ - 0.044),
                        (px_ - 0.096, py_ + 0.062, pz_ - 0.047), 0.012, 0.008, "VerdigrisBronzeLightDE", segs=4)
        # three gently fanned fingers (index, middle, ring) with knuckle swell, second joint bend & light-patina nail tips
        for fi_h, (ox_f, upl_f, fw_f) in enumerate(((-0.030, 0.118, 0.028), (0.000, 0.132, 0.008), (0.030, 0.110, -0.016))):
            p_kn = (px_ + ox_f * 0.88, py_ + 0.072, pz_ - 0.006)
            p_midj = (px_ + ox_f * 1.08, py_ + 0.072 + (upl_f - 0.072) * 0.52, pz_ + fw_f * 0.48)
            p_tip = (px_ + ox_f * 1.25, py_ + upl_f, pz_ + fw_f)
            p_end = (px_ + ox_f * 1.38, py_ + upl_f + 0.034, pz_ + fw_f - 0.016)
            add_bronze_tube(scene, p_kn, p_midj, 0.020, 0.017, mat, segs=5)
            # knuckle bump
            add_bronze_tube(scene, (p_midj[0] - 0.008, p_midj[1] - 0.006, p_midj[2] - 0.006),
                            (p_midj[0] + 0.008, p_midj[1] + 0.004, p_midj[2] + 0.004), 0.021, 0.019, mat, segs=5)
            add_bronze_tube(scene, p_midj, p_tip, 0.016, 0.011, mat, segs=5)
            add_bronze_tube(scene, p_tip, p_end, 0.011, 0.006, mat, segs=4)
            add_bronze_tube(scene, (p_end[0] - ox_f * 0.06, p_end[1] - 0.012, p_end[2] + 0.006),
                            (p_end[0] - ox_f * 0.02, p_end[1] - 0.004, p_end[2] + 0.002), 0.007, 0.004, "VerdigrisBronzeLightDE", segs=4)

    # --- Central draped figure (heroic robed figure with raised arm toward the west) ---
    prof_c = [
        (0.00, 0.50, 0.43, 0.00, 0.04),
        (0.16, 0.49, 0.41, -0.01, 0.04),
        (0.38, 0.41, 0.34, -0.02, 0.05),
        (0.60, 0.31, 0.25, -0.04, 0.06),
        (0.74, 0.275, 0.225, -0.045, 0.065),
        (0.90, 0.285, 0.225, -0.05, 0.065),
        (1.06, 0.355, 0.235, -0.05, 0.065),
        (1.18, 0.355, 0.230, -0.045, 0.07),
        (1.26, 0.250, 0.185, -0.04, 0.075),
        (1.31, 0.115, 0.110, -0.035, 0.08),
    ]
    _loft_fig(prof_c, segs=12, mat="VerdigrisBronzeDE", cap_top=True, cap_bot=False)
    # overlapping draped mantle / diagonal robe fold (layered drapery silhouette with deeper patina)
    prof_cloak = [
        (0.08, 0.545, 0.455, -0.035, 0.035),
        (0.28, 0.455, 0.365, -0.045, 0.045),
        (0.52, 0.355, 0.280, -0.060, 0.055),
        (0.78, 0.300, 0.230, -0.070, 0.060),
        (1.02, 0.300, 0.215, -0.075, 0.060),
        (1.14, 0.220, 0.180, -0.065, 0.060),
    ]
    _loft_fig(prof_cloak, segs=12, mat="VerdigrisBronzeDarkDE", cap_top=True, cap_bot=False)
    # sash fold wrapping right hip down to hem
    prof_sash = [
        (0.02, 0.18, 0.12, 0.23, 0.12),
        (0.30, 0.19, 0.13, 0.20, 0.14),
        (0.60, 0.16, 0.11, 0.15, 0.15),
        (0.86, 0.12, 0.09, 0.08, 0.13),
    ]
    _loft_fig(prof_sash, segs=8, mat="VerdigrisBronzeDE", cap_top=True, cap_bot=False)
    # neck + head
    add_bronze_tube(scene, (wx - 0.035, y_f + 1.27, wz + 0.078), (wx - 0.035, y_f + 1.38, wz + 0.085), 0.086, 0.078, "VerdigrisBronzeDE", segs=8)
    _head(-0.035, 0.095, 1.33, size=1.08, mat="VerdigrisBronzeDE")
    # Cycle 8: sculpted vertical drapery folds cascading down the central mantle (alternating light/dark patina ridges)
    _fold_angs = (0.35, 1.45, 2.55, 3.65, 4.75, 5.75)
    for fi_, th_f in enumerate(_fold_angs):
        cf, sf = math.cos(th_f), math.sin(th_f)
        fmat = "VerdigrisBronzeLightDE" if fi_ % 2 == 0 else "VerdigrisBronzeDarkDE"
        p_top = (wx - 0.07 + cf * 0.265, y_f + 0.98, wz + 0.060 + sf * 0.195)
        p_mid = (wx - 0.05 + cf * 0.355, y_f + 0.52, wz + 0.050 + sf * 0.275)
        p_bot = (wx - 0.03 + cf * 0.520, y_f + 0.03, wz + 0.035 + sf * 0.430)
        add_bronze_tube(scene, p_top, p_mid, 0.044, 0.066, fmat, segs=6, cap_end=False)
        add_bronze_tube(scene, p_mid, p_bot, 0.066, 0.088, fmat, segs=6, cap_end=True)
    # diagonal chest/hip sash fold in lighter patina across the front of the robe
    add_bronze_tube(scene, (wx + 0.24, y_f + 1.02, wz - 0.09), (wx - 0.05, y_f + 0.72, wz - 0.17), 0.060, 0.078, "VerdigrisBronzeLightDE", segs=7)
    add_bronze_tube(scene, (wx - 0.05, y_f + 0.72, wz - 0.17), (wx - 0.30, y_f + 0.44, wz - 0.14), 0.078, 0.060, "VerdigrisBronzeLightDE", segs=7)
    # bold raised west arm & open hand gesturing skyward (stronger silhouette)
    _limb_chain([(wx - 0.30, y_f + 1.14, wz + 0.06), (wx - 0.54, y_f + 1.28, wz - 0.05), (wx - 0.67, y_f + 1.58, wz - 0.22)],
                [0.108, 0.090, 0.068, 0.054], "VerdigrisBronzeDE", segs=8)
    _hand(wx - 0.69, y_f + 1.63, wz - 0.25, "VerdigrisBronzeDE")
    # fluttering sleeve drapery hanging from raised west elbow
    add_bronze_tube(scene, (wx - 0.50, y_f + 1.26, wz - 0.02), (wx - 0.56, y_f + 0.96, wz + 0.04), 0.085, 0.115, "VerdigrisBronzeDarkDE", segs=7)
    # east arm extended outward & down with hanging drapery mass
    _limb_chain([(wx + 0.28, y_f + 1.13, wz + 0.06), (wx + 0.50, y_f + 1.04, wz - 0.06), (wx + 0.64, y_f + 1.25, wz - 0.24)],
                [0.102, 0.086, 0.066, 0.052], "VerdigrisBronzeDE", segs=8)
    _hand(wx + 0.67, y_f + 1.30, wz - 0.27, "VerdigrisBronzeDE")
    # hanging sleeve drapery under east arm (with extra vertical fold ridge)
    prof_sleeve = [
        (0.24, 0.16, 0.13, 0.34, 0.00),
        (0.60, 0.18, 0.14, 0.30, 0.02),
        (0.88, 0.16, 0.12, 0.28, 0.04),
        (1.06, 0.12, 0.10, 0.30, 0.04),
    ]
    _loft_fig(prof_sleeve, segs=8, mat="VerdigrisBronzeDarkDE", cap_top=True, cap_bot=False)
    add_bronze_tube(scene, (wx + 0.33, y_f + 1.00, wz - 0.05), (wx + 0.29, y_f + 0.28, wz - 0.08), 0.055, 0.075, "VerdigrisBronzeLightDE", segs=6)

    # --- East companion draped figure (graceful standing figure leaning toward central group) ---
    fxl, fzl = 0.46, 0.00
    prof_e = [
        (0.00, 0.255, 0.225, fxl + 0.08, fzl - 0.02),
        (0.14, 0.245, 0.215, fxl + 0.07, fzl - 0.02),
        (0.36, 0.185, 0.165, fxl + 0.04, fzl - 0.015),
        (0.58, 0.140, 0.125, fxl + 0.01, fzl - 0.005),
        (0.68, 0.125, 0.112, fxl - 0.01, fzl),
        (0.82, 0.165, 0.135, fxl - 0.035, fzl + 0.005),
        (0.94, 0.165, 0.130, fxl - 0.05, fzl + 0.01),
        (1.02, 0.105, 0.095, fxl - 0.055, fzl + 0.012),
        (1.06, 0.060, 0.062, fxl - 0.055, fzl + 0.012),
    ]
    _loft_fig(prof_e, segs=10, mat="VerdigrisBronzeDE", cap_top=True, cap_bot=False)
    add_bronze_tube(scene, (wx + fxl - 0.055, y_f + 1.04, wz + fzl + 0.012), (wx + fxl - 0.062, y_f + 1.11, wz + fzl + 0.015), 0.056, 0.050, "VerdigrisBronzeDE", segs=7)
    _head(fxl - 0.065, fzl + 0.012, 1.065, size=0.96, mat="VerdigrisBronzeDE")
    # arms: inner arm reaching toward central figure, outer arm lifted gracefully outward & up (clearer silhouette)
    _limb_chain([(wx + fxl - 0.12, y_f + 0.90, wz + fzl), (wx + fxl - 0.28, y_f + 0.82, wz + fzl - 0.06), (wx + fxl - 0.42, y_f + 0.94, wz + fzl - 0.12)],
                [0.065, 0.055, 0.042], "VerdigrisBronzeDE", segs=6)
    _hand(wx + fxl - 0.44, y_f + 0.96, wz + fzl - 0.13, "VerdigrisBronzeDE")
    _limb_chain([(wx + fxl + 0.10, y_f + 0.88, wz + fzl + 0.005), (wx + fxl + 0.24, y_f + 0.82, wz + fzl - 0.05), (wx + fxl + 0.33, y_f + 0.98, wz + fzl - 0.13)],
                [0.062, 0.052, 0.040], "VerdigrisBronzeDE", segs=6)
    _hand(wx + fxl + 0.35, y_f + 1.02, wz + fzl - 0.14, "VerdigrisBronzeDE")
    # companion robe folds (dark + light patina ridges)
    _loft_fig([(0.02, 0.19, 0.17, fxl + 0.10, fzl - 0.05), (0.30, 0.15, 0.135, fxl + 0.07, fzl - 0.05), (0.55, 0.10, 0.09, fxl + 0.03, fzl - 0.04)],
              segs=8, mat="VerdigrisBronzeDarkDE", cap_top=True, cap_bot=False)
    add_bronze_tube(scene, (wx + fxl + 0.00, y_f + 0.60, wz + fzl - 0.11), (wx + fxl + 0.05, y_f + 0.05, wz + fzl - 0.19), 0.042, 0.072, "VerdigrisBronzeLightDE", segs=6)
    add_bronze_tube(scene, (wx + fxl + 0.13, y_f + 0.56, wz + fzl - 0.02), (wx + fxl + 0.19, y_f + 0.04, wz + fzl - 0.12), 0.040, 0.068, "VerdigrisBronzeDarkDE", segs=6)

    # --- West companion draped figure (mirrored, leaning east toward central group) ---
    fxr, fzr = -0.46, -0.08
    prof_w = [
        (0.00, 0.245, 0.220, fxr - 0.07, fzr + 0.02),
        (0.14, 0.235, 0.210, fxr - 0.06, fzr + 0.02),
        (0.34, 0.180, 0.160, fxr - 0.035, fzr + 0.015),
        (0.54, 0.135, 0.122, fxr - 0.005, fzr + 0.01),
        (0.64, 0.120, 0.108, fxr + 0.01, fzr + 0.005),
        (0.78, 0.158, 0.130, fxr + 0.035, fzr),
        (0.90, 0.158, 0.126, fxr + 0.045, fzr - 0.005),
        (0.98, 0.100, 0.090, fxr + 0.05, fzr - 0.005),
        (1.02, 0.058, 0.060, fxr + 0.05, fzr - 0.005),
    ]
    _loft_fig(prof_w, segs=10, mat="VerdigrisBronzeDE", cap_top=True, cap_bot=False)
    add_bronze_tube(scene, (wx + fxr + 0.050, y_f + 1.00, wz + fzr - 0.005), (wx + fxr + 0.058, y_f + 1.07, wz + fzr - 0.008), 0.054, 0.048, "VerdigrisBronzeDE", segs=7)
    _head(fxr + 0.060, fzr - 0.008, 1.020, size=0.94, mat="VerdigrisBronzeDE")
    _limb_chain([(wx + fxr + 0.12, y_f + 0.87, wz + fzr), (wx + fxr + 0.28, y_f + 0.80, wz + fzr + 0.05), (wx + fxr + 0.41, y_f + 0.92, wz + fzr + 0.10)],
                [0.062, 0.052, 0.040], "VerdigrisBronzeDE", segs=6)
    _hand(wx + fxr + 0.43, y_f + 0.94, wz + fzr + 0.11, "VerdigrisBronzeDE")
    _limb_chain([(wx + fxr - 0.10, y_f + 0.85, wz + fzr - 0.01), (wx + fxr - 0.24, y_f + 0.80, wz + fzr + 0.03), (wx + fxr - 0.31, y_f + 0.94, wz + fzr + 0.10)],
                [0.060, 0.050, 0.038], "VerdigrisBronzeDE", segs=6)
    _hand(wx + fxr - 0.33, y_f + 0.98, wz + fzr + 0.11, "VerdigrisBronzeDE")
    _loft_fig([(0.02, 0.18, 0.16, fxr - 0.09, fzr + 0.05), (0.28, 0.145, 0.13, fxr - 0.06, fzr + 0.05), (0.52, 0.095, 0.085, fxr - 0.02, fzr + 0.04)],
              segs=8, mat="VerdigrisBronzeDarkDE", cap_top=True, cap_bot=False)
    add_bronze_tube(scene, (wx + fxr + 0.01, y_f + 0.58, wz + fzr - 0.10), (wx + fxr - 0.04, y_f + 0.05, wz + fzr - 0.18), 0.040, 0.070, "VerdigrisBronzeLightDE", segs=6)
    add_bronze_tube(scene, (wx + fxr - 0.12, y_f + 0.54, wz + fzr - 0.01), (wx + fxr - 0.18, y_f + 0.04, wz + fzr - 0.10), 0.038, 0.066, "VerdigrisBronzeDarkDE", segs=6)

    # 5. strengthened twin pale parabolic water-jet arcs spilling from the raised hands into the circular basin pool
    def _add_water_arc(pts_xy, r_start, r_end, mat="WaterJetDE"):
        n_p = len(pts_xy)
        rings = []
        for i, (px_, py_, pz_) in enumerate(pts_xy):
            t_ = i / max(1, n_p - 1)
            rr = r_start + (r_end - r_start) * (t_ ** 1.25)
            ring = [scene.to_local(px_ + math.cos(2 * math.pi * k / 6) * rr, py_, pz_ + math.sin(2 * math.pi * k / 6) * rr) for k in range(6)]
            rings.append(ring)
        for i in range(n_p - 1):
            for k in range(6):
                kn = (k + 1) % 6
                scene.mesh.add_quad_auto_uv(rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k], mat, smooth=True)
        # small spray splash crown at landing
        lx_, ly_, lz_ = pts_xy[-1]
        add_tapered_cyl_local(scene, lx_, lz_, ly_ - 0.03, ly_ + 0.16, 0.11, 0.055, mat, segs=8)

    def stream(hand, land, out_bias, r0, r1, n_seg=12):
        pts = []
        for k_a in range(n_seg):
            t_a = k_a / float(n_seg - 1)
            px_ = hand[0] + (land[0] - hand[0]) * (1.0 - (1.0 - t_a) ** 1.7)
            pz_ = hand[2] + (land[2] - hand[2]) * t_a + out_bias * math.sin(math.pi * t_a)
            py_ = hand[1] + (land[1] - hand[1]) * (t_a ** 1.85)
            pts.append((px_, py_, pz_))
        _add_water_arc(pts, r0, r1, "WaterJetDE")
    stream((wx - 0.69, y_f + 1.65, wz - 0.25), (wx - 1.18, gy + 0.630, wz - 0.78), -0.12, 0.016, 0.034)
    stream((wx + 0.67, y_f + 1.32, wz - 0.28), (wx + 1.08, gy + 0.630, wz - 0.72), 0.10, 0.014, 0.030)

    # collision box for fountain
    scene.register_collision_box(
        box_id="schlossbrunnen",
        kind="structure",
        cx=wx, cz=wz,
        length=5.6, width=5.6, yaw_deg=0.0,
        base_y=gy, height=4.1,
        footprint_xz=[[wx - 2.8, wz - 2.8], [wx + 2.8, wz - 2.8], [wx + 2.8, wz + 2.8], [wx - 2.8, wz + 2.8]],
    )


def add_seebuehne(scene):
    """Bespoke Seebuehne Park Schoenfeld: open-air lakeside amphitheater stage with light truss canopy, lakeside reed fringe (NO opaque water!) & bench tiers."""
    cx, cz = 5023.5, -4999.5
    y_bot = 147.6        # deep buried foundation base (below min terrain 149.6m in lake basin)
    y_deck = 152.3       # stage deck height (~2.5m above lake, 3m cut into back hill)

    # Stepped concrete stage podium (buried deep to avoid any levitation on slope)
    add_world_box(scene, 5012.5, y_bot, -5013.5, 5035.0, y_deck, -4986.0, "concrete_conc")
    add_world_box(scene, 5014.0, y_deck, -5012.0, 5033.5, y_deck + 0.28, -4987.5, "StageTimberDE")
    # Stage apron lip facing the lake meadow
    add_world_box(scene, 5013.6, y_bot, -4987.2, 5033.9, y_deck + 0.14, -4985.6, "concrete_conc")
    # Stage back wall / acoustic shell at south edge (z ~ -5013)
    add_world_box(scene, 5014.6, y_bot, -5014.0, 5033.4, y_deck + 5.4, -5012.4, "StageDarkTrussDE")
    # Side stage wing walls
    add_world_box(scene, 5013.0, y_bot, -5013.4, 5014.6, y_deck + 4.4, -4989.2, "StageDarkTrussDE")
    add_world_box(scene, 5033.4, y_bot, -5013.4, 5035.0, y_deck + 4.4, -4989.2, "StageDarkTrussDE")

    # Curved arch truss canopy over stage (lighter open truss ribs + longitudinal purlins + paver/membrane roof skin)
    n_ribs = 5
    seg_z = [
        (-4987.0, y_deck + 4.35),
        (-4993.8, y_deck + 5.75),
        (-5000.5, y_deck + 6.45),
        (-5007.5, y_deck + 5.90),
        (-5013.2, y_deck + 5.05),
    ]
    for ri in range(n_ribs):
        xr = 5014.5 + (5033.5 - 5014.5) * ri / (n_ribs - 1)
        # Upper & lower truss chords + vertical/diagonal web bracing (open lattice look)
        for k in range(len(seg_z) - 1):
            za, ya = seg_z[k]
            zb, yb = seg_z[k + 1]
            add_rafter_rib(scene, xr, ya + 0.04, za, yb + 0.04, zb, 0.09, 0.09, "StageDarkTrussDE")
            # Lower chord chord 0.55m below arch
            add_rafter_rib(scene, xr, ya - 0.52, za, yb - 0.52, zb, 0.07, 0.07, "StageDarkTrussDE")
            # Web diagonal strut midway
            add_world_cyl(scene, xr, 0.5 * (za + zb), 0.5 * (ya + yb) - 0.50, 0.5 * (ya + yb) + 0.02, 0.045, "StageDarkTrussDE", segs=6)
        # Vertical support columns front & back extending deep to buried base
        for zc_ in (-4987.0, -5012.6):
            add_world_cyl(scene, xr, zc_, y_bot, y_deck + 4.75, 0.11, "StageDarkTrussDE", segs=8)
        # Front catwalk guardrail along lakeside edge
        add_world_cyl(scene, xr, -4987.4, y_deck + 0.2, y_deck + 1.25, 0.035, "StageDarkTrussDE", segs=6)
    # Longitudinal steel purlins crossing the arch ribs
    for za, ya in seg_z:
        add_world_box(scene, 5014.3, ya - 0.06, za - 0.06, 5033.7, ya + 0.06, za + 0.06, "StageDarkTrussDE")
    # Light grey tensioned canopy membrane roof skin over the arch ribs (replaces heavy dark timber)
    for ri in range(n_ribs - 1):
        xa = 5014.5 + (5033.5 - 5014.5) * ri / (n_ribs - 1)
        xb = 5014.5 + (5033.5 - 5014.5) * (ri + 1) / (n_ribs - 1)
        for k in range(len(seg_z) - 1):
            za, ya = seg_z[k]
            zb, yb = seg_z[k + 1]
            p0 = scene.to_local(xa, ya + 0.09, za)
            p1 = scene.to_local(xb, ya + 0.09, za)
            p2 = scene.to_local(xb, yb + 0.09, zb)
            p3 = scene.to_local(xa, yb + 0.09, zb)
            e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
            e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                pts = (p0, p3, p2, p1)
            else:
                pts = (p0, p1, p2, p3)
            scene.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], "StageCanopyMembraneDE", force_up=True)
    # Stage front performance truss bar + 2 small PA speaker line-arrays hanging from front corners
    add_world_box(scene, 5015.2, y_deck + 3.55, -4987.35, 5032.8, y_deck + 3.80, -4987.12, "StageDarkTrussDE")
    for xsp in (5016.2, 5031.8):
        add_world_box(scene, xsp - 0.32, y_deck + 2.25, -4987.55, xsp + 0.32, y_deck + 3.55, -4986.95, "StageDarkTrussDE")

    # Amphitheater raked seating rows on the south / uphill side (z -5016..-5034) stepping up the hill
    for row in range(5):
        zr0 = -5016.0 - row * 3.2
        zr1 = zr0 - 2.2
        zmid = 0.5 * (zr0 + zr1)
        gy_row = scene.ground_y(5023.0, zmid)
        y_tread = gy_row + 0.42
        add_world_box(scene, 5015.5, gy_row - 2.6, zr1, 5031.5, y_tread, zr0, "concrete_conc")
        add_world_box(scene, 5016.2, y_tread, zr1 + 0.45, 5030.8, y_tread + 0.42, zr1 + 1.0, "StageTimberDE")

    scene.register_collision_box(
        box_id="seebuehne_main",
        kind="structure",
        cx=cx, cz=cz,
        length=22.5, width=28.0, yaw_deg=0.0,
        base_y=y_bot, height=y_deck + 6.6 - y_bot,
        footprint_xz=[[5012.0, -5014.5], [5035.0, -5014.5], [5035.0, -4986.0], [5012.0, -4986.0]],
    )


def add_lakeside_reeds_and_auefeld(scene, domain, polys):
    """Lakeside wooden viewing deck & denser reed fringe (ZERO opaque water quads!) + Auefeld gravel footpaths & Klangpfad plinths."""
    rng = random.Random(3501)
    gy_lake = scene.ground_y(5025.0, -4981.0)  # 149.70 m flat lake basin
    # 0. Cycle 3: Lakeside wooden viewing deck & boardwalk pier north-west of Seebuehne stage (grounded on lake shore, NO water quads)
    # Deck platform x 5014.0..5027.5, z -4984.2..-4975.6, deck top y = gy_lake + 0.42 m
    y_dk_top = gy_lake + 0.42
    y_dk_bot = gy_lake - 1.15
    # Main timber deck slab
    add_world_box(scene, 5014.2, y_dk_bot, -4983.8, 5027.8, y_dk_top, -4976.0, "StageTimberDE")
    # Plank rim fascia + surrounding wooden seating bench rail along outer lake-facing edge
    add_world_box(scene, 5013.8, y_dk_top - 0.18, -4984.0, 5028.2, y_dk_top + 0.02, -4975.6, "StageTimberDE")
    # Timber walkway ramp/steps from shore promenade up onto deck (west & east ends)
    for rx_ in (5009.6, 5028.4):
        add_world_box(scene, rx_, y_dk_bot, -4981.8, rx_ + 4.4, gy_lake + 0.16, -4978.0, "StageTimberDE")
    # Low timber balustrade posts & handrail along west/east deck sides
    for bx_p in (5014.4, 5017.8, 5021.2, 5024.6, 5027.6):
        add_world_cyl(scene, bx_p, -4976.2, y_dk_top, y_dk_top + 0.92, 0.06, "StageTimberDE", segs=6)
        add_world_cyl(scene, bx_p, -4975.7, y_dk_top, y_dk_top + 0.92, 0.06, "StageTimberDE", segs=6)
    for z_rail in (-4976.2, -4975.7):
        add_world_box(scene, 5014.2, y_dk_top + 0.86, z_rail - 0.04, 5027.8, y_dk_top + 0.96, z_rail + 0.04, "StageTimberDE")
    # Wooden viewing benches / built-in seating along lakeside edge
    for bs_x in (5017.2, 5021.0, 5024.8):
        add_world_box(scene, bs_x - 1.1, y_dk_top, -4978.0, bs_x + 1.1, y_dk_top + 0.44, -4977.35, "StageTimberDE")
    # Support pylons driven down into lake basin (-1.2m)
    for px_s in (5015.0, 5020.0, 5025.0):
        for pz_s in (-4982.8, -4976.8):
            add_world_cyl(scene, px_s, pz_s, y_dk_bot - 0.5, y_dk_top - 0.05, 0.14, "StageTimberDE", segs=6, cap_top=False)
    # Cycle 5: Timber pier approach walkway & landing steps connecting the lakeside viewing deck to the dry north shore
    # (deck top y=150.10 at z=-4976.0, dry north shore at z~-4958 gy~150.45..150.55)
    # Flat deck jetty from deck z=-4976.0 out to z=-4964.0 (pylons deep into lake basin)
    y_jt_top = y_dk_top
    add_world_box(scene, 5020.3, y_dk_bot - 0.4, -4976.2, 5024.9, y_jt_top, -4964.0, "StageTimberDE")
    for pz_j in (-4972.0, -4967.0):
        for px_j in (5020.8, 5024.4):
            add_world_cyl(scene, px_j, pz_j, y_dk_bot - 0.8, y_jt_top - 0.04, 0.13, "StageTimberDE", segs=6, cap_top=False)
    # Rising timber landing steps from jetty end (z=-4964, y=150.10) up to dry shore (z=-4958.0, gy~150.45)
    for st_i in range(4):
        z_hi = -4964.0 + st_i * 1.45
        y_st = y_jt_top + (st_i + 1) * 0.12
        add_world_box(scene, 5020.3, y_dk_bot - 0.2, z_hi, 5024.9, y_st, z_hi + 1.55, "StageTimberDE")
    # Low timber handrail posts along jetty sides
    for pz_r in (-4974.0, -4970.0, -4966.0, -4962.5, -4959.5):
        for px_r in (5020.45, 5024.75):
            add_world_cyl(scene, px_r, pz_r, y_jt_top - 0.05, y_jt_top + 0.95 + max(0.0, (pz_r + 4964.0) * 0.08), 0.055, "StageTimberDE", segs=6)
    for px_r in (5020.45, 5024.75):
        # sloped top rail approximated by 2 straight handrail segments
        add_world_box(scene, px_r - 0.035, y_jt_top + 0.88, -4975.8, px_r + 0.035, y_jt_top + 0.96, -4964.0, "StageTimberDE")
        add_world_box(scene, px_r - 0.035, y_jt_top + 0.98, -4964.0, px_r + 0.035, y_jt_top + 1.44, -4958.6, "StageTimberDE")

    # 1. Denser Reed bed colonies along the flat lake basin shoreline (z -4987..-4970, x 5007..5044), leaving central stage sightline open
    reed_zones = [
        (5007.5, 5013.5, -4986.2, -4983.2, 34),
        (5032.8, 5043.5, -4986.4, -4972.0, 62),
        (5006.8, 5013.8, -4979.5, -4971.8, 46),
        (5028.5, 5043.8, -4981.2, -4972.5, 52),
        (5013.5, 5030.5, -4974.2, -4970.8, 40),
        (5008.0, 5044.0, -4985.5, -4980.5, 44),
    ]
    for zx0, zx1, zz0, zz1, count in reed_zones:
        for i in range(count):
            rx = rng.uniform(zx0, zx1)
            rz = rng.uniform(zz0, zz1)
            if 5014.0 <= rx <= 5028.0 and -4984.0 <= rz <= -4975.4:
                continue
            if _has_asphalt_pad(scene, rx, rz, pad=1.2):
                continue
            if not _clear_of_polys(rx, rz, polys, pad=1.0):
                continue
            gy_r = scene.ground_y(rx, rz)
            rh = rng.uniform(1.35, 2.25)
            rw = rng.uniform(0.055, 0.095)
            rm = "ReedBladeDE" if i % 3 != 0 else "ReedDarkDE"
            yaw = rng.uniform(0.0, math.pi)
            for ang_d in (0.0, math.pi * 0.5):
                ca2, sa2 = math.cos(yaw + ang_d), math.sin(yaw + ang_d)
                dx_, dz_ = ca2 * rw, sa2 * rw
                p_bl = scene.to_local(rx - dx_, gy_r - 0.55, rz - dz_)
                p_br = scene.to_local(rx + dx_, gy_r - 0.55, rz + dz_)
                p_tr = scene.to_local(rx + dx_ * 0.65, gy_r + rh, rz + dz_ * 0.65)
                p_tl = scene.to_local(rx - dx_ * 0.65, gy_r + rh, rz - dz_ * 0.65)
                scene.mesh.add_quad_auto_uv(p_bl, p_br, p_tr, p_tl, rm)
            if i % 4 == 0:
                add_world_cyl(scene, rx, rz, gy_r + rh * 0.68, gy_r + rh * 0.96, 0.065, "CattailBrownDE", segs=5, cap_top=True)

    # 2. Cycle 5: Dry-shore Auefeld promenade & 3 gravel connectors (strictly on COVER_WATER dry cells; NO gravel slabs over lake!)
    def _add_conformal_gravel_path(pts_w, hw=0.95):
        """Terrain-conforming segmented crushed-gravel path (2m sample spacing, buried side skirts, zero water/asphalt & zero levitation)."""
        for si_ in range(len(pts_w) - 1):
            ax_, az_ = float(pts_w[si_][0]), float(pts_w[si_][1])
            bx_, bz_ = float(pts_w[si_ + 1][0]), float(pts_w[si_ + 1][1])
            Lp_ = math.hypot(bx_ - ax_, bz_ - az_)
            if Lp_ < 0.6:
                continue
            ns_ = max(1, int(math.ceil(Lp_ / 2.0)))
            ux_, uz_ = (bx_ - ax_) / Lp_, (bz_ - az_) / Lp_
            nx_, nz_ = -uz_ * hw, ux_ * hw
            prev_c = prev_l = prev_r = None
            for k_ in range(ns_ + 1):
                t_ = k_ / float(ns_)
                px_ = ax_ + (bx_ - ax_) * t_
                pz_ = az_ + (bz_ - az_) * t_
                if is_live_water(px_, pz_) or _has_asphalt_pad(scene, px_, pz_, pad=0.5):
                    prev_c = prev_l = prev_r = None
                    continue
                yc_ = scene.ground_y(px_, pz_)
                yl_ = scene.ground_y(px_ + nx_, pz_ + nz_)
                yr_ = scene.ground_y(px_ - nx_, pz_ - nz_)
                cur_c = scene.to_local(px_, yc_ + 0.055, pz_)
                cur_l = scene.to_local(px_ + nx_, yl_ + 0.045, pz_ + nz_)
                cur_r = scene.to_local(px_ - nx_, yr_ + 0.045, pz_ - nz_)
                cur_lb = scene.to_local(px_ + nx_, yl_ - 0.35, pz_ + nz_)
                cur_rb = scene.to_local(px_ - nx_, yr_ - 0.35, pz_ - nz_)
                if prev_c is not None:
                    # Top surface two strips (left-center, center-right) for terrain conformality
                    scene.mesh.add_quad_auto_uv(prev_l, cur_l, cur_c, prev_c, "GardenGravelDE", force_up=True)
                    scene.mesh.add_quad_auto_uv(prev_c, cur_c, cur_r, prev_r, "GardenGravelDE", force_up=True)
                    # Buried side skirts
                    scene.mesh.add_quad_auto_uv(prev_l, prev_lb, cur_lb, cur_l, "GardenGravelDE")
                    scene.mesh.add_quad_auto_uv(prev_r, cur_r, cur_rb, prev_rb, "GardenGravelDE")
                prev_c, prev_l, prev_r, prev_lb, prev_rb = cur_c, cur_l, cur_r, cur_lb, cur_rb

    promenade_pts = [
        (4970.0, -4967.5), (4978.0, -4963.0), (4988.0, -4958.8), (4998.0, -4955.5),
        (5010.0, -4951.8), (5022.0, -4948.2), (5034.0, -4944.5), (5046.0, -4940.8),
        (5058.0, -4936.8), (5070.0, -4932.8), (5084.0, -4929.5), (5098.0, -4927.0),
        (5112.0, -4926.0), (5126.0, -4926.0), (5138.0, -4925.5),
    ]
    _add_conformal_gravel_path(promenade_pts, hw=0.95)
    auefeld_paths = [
        [(5010.0, -4951.8), (5014.0, -4946.0), (5020.0, -4940.0), (5028.0, -4936.0)],
        [(5034.0, -4944.5), (5040.0, -4939.5), (5048.0, -4934.0), (5056.0, -4929.0)],
        [(5058.0, -4936.8), (5066.0, -4931.5), (5074.0, -4927.5), (5084.0, -4925.0)],
    ]
    for poly_p in auefeld_paths:
        _add_conformal_gravel_path(poly_p, hw=0.80)

    # 3. Klangpfad (interactive sound-art trail) plinths relocated onto dry Auefeld meadow edges (zero water-cell overlap!)
    for kp_x, kp_z, kp_yaw in [(4998.0, -4958.4, 0.4), (5024.0, -4951.0, -0.5), (5050.0, -4943.4, 0.9)]:
        if not _clear_of_polys(kp_x, kp_z, polys, pad=1.5) or _has_asphalt_pad(scene, kp_x, kp_z, pad=1.2):
            continue
        if is_live_water(kp_x, kp_z):
            continue
        gy_k = scene.ground_y(kp_x, kp_z)
        add_world_box(scene, kp_x - 0.85, gy_k - 0.8, kp_z - 0.85, kp_x + 0.85, gy_k + 0.34, kp_z + 0.85, "SandstoneBuffDE")
        add_world_box(scene, kp_x - 0.55, gy_k + 0.34, kp_z - 0.25, kp_x + 0.55, gy_k + 1.38, kp_z + 0.25, "StageTimberDE")
        for tx_off in (-0.32, 0.0, 0.32):
            add_world_cyl(scene, kp_x + tx_off, kp_z, gy_k + 1.15, gy_k + 2.02 + 0.18 * abs(tx_off), 0.065, "BronzeStatueDE", segs=6, cap_top=True)

    # 4. Cycle 5: Park promenade heritage lampposts along dry Auefeld shoreline (6 verified dry spots)
    for lx_, lz_ in [
        (4978.0, -4962.5), (5000.0, -4954.5), (5028.0, -4946.8),
        (5054.0, -4938.2), (5082.0, -4931.0), (5108.0, -4927.8),
    ]:
        add_park_heritage_lamp(scene, lx_, lz_, height=3.65)

    # 5. Wooden trail wayfinding posts along the dry Auefeld lakeside promenade (6 verified spots)
    for px_, pz_, yw_ in [
        (4984.0, -4959.8, 0.25), (5014.0, -4950.4, -0.35), (5040.0, -4942.6, 0.15),
        (5064.0, -4934.8, 0.50), (5096.0, -4927.6, -0.20), (5124.0, -4929.4, 0.05),
    ]:
        add_wayfinding_post(scene, px_, pz_, yaw=yw_)

    # 6. Wildflower meadow patches in dry Auefeld parkland (8 verified dry patches, off paths & trees)
    for wi_, (wx_m, wz_m) in enumerate([
        (4978, -4946), (5000, -4940), (5030, -4930), (5050, -4928),
        (5038, -4933), (5074, -4920), (5094, -4918), (4994, -4928),
    ]):
        add_wildflower_meadow_patch(scene, wx_m, wz_m, radius=2.35, seed=310 + wi_,
                                    accent_a="FloralBedPurpleDE" if wi_ % 2 == 0 else "FloralBedGoldDE",
                                    accent_b="FloralBedWhiteDE" if wi_ % 2 == 0 else "FloralBedPinkDE")


# Alias used by Cycle 1 references if any
def add_potting_house(scene, x0, z0, x1, z1):
    """Bespoke historic garden potting house / cold-frame shed with Veranda porch, glazed gable & terracotta pots."""
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    gy = sample_ground_y(scene.fsb, cx, cz)
    # Main brick-and-cream potting shed body
    add_world_box(scene, x0, gy - 1.3, z0, x1, gy + 2.65, z1, "brick_sand_de")
    # Raised cream gable roof + ridge beam
    z_mid = 0.5 * (z0 + z1)
    add_world_box(scene, x0 - 0.22, gy + 2.62, z0 - 0.22, x1 + 0.22, gy + 2.78, z1 + 0.22, "roof_slate_de")
    for sgn_z in (-1, 1):
        e0 = scene.to_local(x0 - 0.25, gy + 2.74, z_mid + sgn_z * (z1 - z0) * 0.5)
        e1 = scene.to_local(x1 + 0.25, gy + 2.74, z_mid + sgn_z * (z1 - z0) * 0.5)
        r1 = scene.to_local(x1 + 0.25, gy + 3.78, z_mid)
        r0 = scene.to_local(x0 - 0.25, gy + 3.78, z_mid)
        scene.mesh.add_quad_auto_uv(e0, e1, r1, r0, "roof_slate_de", force_up=True)
    # Tri-gable pointed end walls
    for xg in (x0, x1):
        pa = scene.to_local(xg, gy + 2.65, z0)
        pb = scene.to_local(xg, gy + 2.65, z1)
        pt = scene.to_local(xg, gy + 3.76, z_mid)
        scene.mesh.add_face([scene.mesh.add_vert(*pa), scene.mesh.add_vert(*pb), scene.mesh.add_vert(*pt)],
                            "plaster_cream_de", uvs=[(0.0, 0.0), (2.0, 0.0), (1.0, 1.0)], smooth=False)
    # Front timber double doors + multi-pane work window + terracotta plant pots
    add_world_box(scene, 0.5 * (x0 + x1) - 0.52, gy, z1 - 0.04, 0.5 * (x0 + x1) + 0.52, gy + 2.18, z1 + 0.06, "ShutterGreenDE")
    add_world_box(scene, 0.5 * (x0 + x1) - 0.56, gy + 2.20, z1 - 0.02, 0.5 * (x0 + x1) + 0.56, gy + 2.36, z1 + 0.14, "WhiteFrameDE")
    add_world_box(scene, x0 + 0.55, gy + 1.18, z1 - 0.04, x0 + 2.05, gy + 2.12, z1 + 0.05, "WhiteFrameDE")
    add_world_box(scene, x0 + 0.64, gy + 1.27, z1 - 0.04, x0 + 1.96, gy + 2.03, z1 + 0.08, "THA7WindowAtlasDE")
    # Small brick chimney + terracotta pots outside door
    add_world_box(scene, x0 + 0.45, gy + 3.05, z_mid - 0.32, x0 + 1.09, gy + 4.28, z_mid + 0.32, "brick_red_de")
    for px_p in (x0 + 2.1, x0 + 2.8, x0 + 3.5):
        add_world_cyl(scene, px_p, z1 + 0.55, gy - 0.15, gy + 0.42, 0.24, "TerracottaDE", segs=8, cap_top=True)
        add_world_cyl(scene, px_p, z1 + 0.55, gy + 0.42, gy + 0.68, 0.26, "BoxwoodTrimDE", segs=8, cap_top=True)
    scene.register_collision_box(
        box_id="ks035_potting_house", kind="building", cx=cx, cz=cz,
        length=x1 - x0, width=z1 - z0, yaw_deg=0.0, base_y=gy, height=3.8,
        footprint_xz=[[x0, z0], [x1, z0], [x1, z1], [x0, z1]],
    )


def add_gravel_path(scene, pts, hw=1.0):
    """Ground-hugging crushed gravel garden walkway along world XZ polyline with low weathered timber edging boards."""
    for i in range(len(pts) - 1):
        ax_, az_ = float(pts[i][0]), float(pts[i][1])
        bx_, bz_ = float(pts[i + 1][0]), float(pts[i + 1][1])
        Lp_ = math.hypot(bx_ - ax_, bz_ - az_)
        if Lp_ < 0.8:
            continue
        ux_, uz_ = (bx_ - ax_) / Lp_, (bz_ - az_) / Lp_
        nx_, nz_ = -uz_ * hw, ux_ * hw
        y0_ = scene.ground_y(ax_, az_)
        y1_ = scene.ground_y(bx_, bz_)
        # Top walkway surface
        t0_ = scene.to_local(ax_ - nx_, y0_ + 0.04, az_ - nz_)
        t1_ = scene.to_local(ax_ + nx_, y0_ + 0.04, az_ + nz_)
        t2_ = scene.to_local(bx_ + nx_, y1_ + 0.04, bz_ + nz_)
        t3_ = scene.to_local(bx_ - nx_, y1_ + 0.04, bz_ - nz_)
        scene.mesh.add_quad_auto_uv(t0_, t1_, t2_, t3_, "GardenGravelDE", force_up=True)
        # Buried edge skirt to prevent any edge gap on slopes
        for side_n in (-1.0, 1.0):
            e0_ = scene.to_local(ax_ + nx_ * side_n, y0_ - 0.35, az_ + nz_ * side_n)
            e1_ = scene.to_local(ax_ + nx_ * side_n, y0_ + 0.04, az_ + nz_ * side_n)
            e2_ = scene.to_local(bx_ + nx_ * side_n, y1_ + 0.04, bz_ + nz_ * side_n)
            e3_ = scene.to_local(bx_ + nx_ * side_n, y1_ - 0.35, bz_ + nz_ * side_n)
            scene.mesh.add_quad_auto_uv(e0_, e1_, e2_, e3_, "GardenGravelDE")
        # Cycle 13: low weathered timber edging boards along both gravel path edges (buried 0.30 m, proud 0.15 m)
        for side_n in (-1.0, 1.0):
            ox_a = ax_ + nx_ * side_n * (hw + 0.095)
            oz_a = az_ + nz_ * side_n * (hw + 0.095)
            ox_b = bx_ + nx_ * side_n * (hw + 0.095)
            oz_b = bz_ + nz_ * side_n * (hw + 0.095)
            ya_ = scene.ground_y(ox_a, oz_a)
            yb_ = scene.ground_y(ox_b, oz_b)
            ew = 0.052
            pi0 = (ox_a - nx_ * side_n * ew, ya_, oz_a - nz_ * side_n * ew)
            pi1 = (ox_a + nx_ * side_n * ew, ya_, oz_a + nz_ * side_n * ew)
            pj0 = (ox_b - nx_ * side_n * ew, yb_, oz_b - nz_ * side_n * ew)
            pj1 = (ox_b + nx_ * side_n * ew, yb_, oz_b + nz_ * side_n * ew)
            # top face
            emit_quad_w(scene, [(pi0[0], ya_ + 0.155, pi0[2]), (pi1[0], ya_ + 0.155, pi1[2]),
                                (pj1[0], yb_ + 0.155, pj1[2]), (pj0[0], yb_ + 0.155, pj0[2])],
                        "WindowBoxWoodDE", force_up=True)
            if side_n > 0:
                outer0, outer1, inner0, inner1 = pi1, pj1, pi0, pj0
            else:
                outer0, outer1, inner0, inner1 = pi0, pj0, pi1, pj1
            emit_quad_w(scene, [(outer0[0], ya_ + 0.155, outer0[2]), (outer1[0], yb_ + 0.155, outer1[2]),
                                (outer1[0], yb_ - 0.30, outer1[2]), (outer0[0], ya_ - 0.30, outer0[2])],
                        "WindowBoxWoodDE", out_w=(nx_ * side_n, 0.0, nz_ * side_n))
            emit_quad_w(scene, [(inner0[0], ya_ + 0.155, inner0[2]), (inner1[0], yb_ + 0.155, inner1[2]),
                                (inner1[0], yb_ - 0.05, inner1[2]), (inner0[0], ya_ - 0.05, inner0[2])],
                        "WindowBoxWoodDE", out_w=(-nx_ * side_n, 0.0, -nz_ * side_n))


def add_garden_label_plaque(scene, wx, wz, yaw=0.0):
    """Botanical garden plant label plaque on short weathered iron stake."""
    gy = scene.ground_y(wx, wz)
    add_world_cyl(scene, wx, wz, gy - 0.25, gy + 0.56, 0.022, "DarkMetalFrameDE", segs=5, cap_top=False)
    add_world_box(scene, wx - 0.16, gy + 0.52, wz - 0.04, wx + 0.16, gy + 0.72, wz + 0.04, "WhiteFrameDE")
    add_world_box(scene, wx - 0.13, gy + 0.71, wz - 0.03, wx + 0.13, gy + 0.86, wz + 0.03, "DarkMetalFrameDE")


def add_formal_garden_beds(scene, domain, polys, placed_trees):
    """Formal Botanischer Garten parterre beds: lush multi-color floral beds, low boxwood borders, gravel promenades, Seerosenbecken pond & specimen trees."""
    # 1. Central formal gravel promenade & multi-tier colorful parterre beds between major glasshouses (x 4794..4894, z -5163.5..-5144.5)
    gy_parterre = scene.ground_y(4845.0, -5155.0)
    add_world_box(scene, 4794.0, gy_parterre - 1.2, -5163.2, 4894.0, gy_parterre + 0.06, -5144.8, "GardenGravelDE")
    # Low clipped boxwood parterre border strips framing each bed
    for bz_bx in (-5163.4, -5144.6):
        add_world_box(scene, 4796.0, gy_parterre - 0.5, bz_bx - 0.35, 4892.0, gy_parterre + 0.36, bz_bx + 0.35, "BoxwoodTrimDE")
    # 10 symmetrical rectangular floral beds with raised stone edging, boxwood inner rim & lush 2-tone flower cushions
    bed_specs = [
        (4798, 4812.5, -5161.4, -5155.0, "FloralBedCrimsonDE", "FloralBedGoldDE"),
        (4818.0, 4832.5, -5161.4, -5155.0, "FloralBedGoldDE", "FloralBedPinkDE"),
        (4838.0, 4852.5, -5161.4, -5155.0, "FloralBedPurpleDE", "FloralBedWhiteDE"),
        (4858.0, 4872.5, -5161.4, -5155.0, "FloralBedCrimsonDE", "FloralBedGoldDE"),
        (4878.0, 4891.5, -5161.4, -5155.0, "FloralBedPurpleDE", "FloralBedPinkDE"),
        (4798, 4812.5, -5153.0, -5146.6, "FloralBedGoldDE", "FloralBedCrimsonDE"),
        (4818.0, 4832.5, -5153.0, -5146.6, "FloralBedPurpleDE", "FloralBedWhiteDE"),
        (4838.0, 4852.5, -5153.0, -5146.6, "FloralBedGoldDE", "FloralBedPinkDE"),
        (4858.0, 4872.5, -5153.0, -5146.6, "FloralBedCrimsonDE", "FloralBedPurpleDE"),
        (4878.0, 4891.5, -5153.0, -5146.6, "FloralBedGoldDE", "FloralBedWhiteDE"),
    ]
    for bi, (bx0, bx1, bz0, bz1, fmat, facc) in enumerate(bed_specs):
        gy_b = scene.ground_y(0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1))
        # Raised carved sandstone edging
        add_world_box(scene, bx0, gy_b - 0.5, bz0, bx1, gy_b + 0.32, bz1, "SandstoneBuffDE")
        # Rich soil + lower floral mattress
        add_world_box(scene, bx0 + 0.18, gy_b + 0.30, bz0 + 0.18, bx1 - 0.18, gy_b + 0.46, bz1 - 0.18, "GardenBedSoilDE")
        # Tall lush primary flower cushion + contrasting accent inner mound (volumetric floral look from street/DOP20)
        add_world_box(scene, bx0 + 0.30, gy_b + 0.44, bz0 + 0.30, bx1 - 0.30, gy_b + 0.78, bz1 - 0.30, fmat)
        cx_b, cz_b = 0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1)
        add_world_box(scene, cx_b - 2.2, gy_b + 0.76, cz_b - 1.45, cx_b + 2.2, gy_b + 0.98, cz_b + 1.45, facc)
        # Low boxwood corner posts / border dividers
        if bi % 2 == 0:
            add_world_box(scene, bx1 + 0.25, gy_b - 0.4, bz0, bx1 + 0.72, gy_b + 0.58, bz1, "BoxwoodTrimDE")

    # 1b. Additional warm colorful planting borders south & west of the glasshouse range
    for bx0, bx1, bz0, bz1, fmat in [
        (4808.0, 4820.0, -5186.5, -5182.5, "FloralBedPinkDE"),
        (4826.0, 4838.0, -5186.5, -5182.5, "FloralBedGoldDE"),
        (4844.0, 4856.0, -5186.5, -5182.5, "FloralBedCrimsonDE"),
        (4862.0, 4876.0, -5186.5, -5182.5, "FloralBedPurpleDE"),
        (4905.0, 4914.5, -5158.0, -5149.0, "FloralBedGoldDE"),
    ]:
        gy_x = scene.ground_y(0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1))
        if _has_asphalt_pad(scene, 0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1), pad=1.5):
            continue
        if not _clear_of_polys(0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1), polys, pad=1.5):
            continue
        add_world_box(scene, bx0, gy_x - 0.6, bz0, bx1, gy_x + 0.34, bz1, "SandstoneBuffDE")
        add_world_box(scene, bx0 + 0.22, gy_x + 0.32, bz0 + 0.22, bx1 - 0.22, gy_x + 0.72, bz1 - 0.22, fmat)

    # 2. Rosengarten & Staudengarten formal beds near (4739..4770, -5171) and (4828.8, -5132.8)
    for label, rcx, rcz, r in [
        ("rosengarten", 4739.4, -5171.0, 6.5),
        ("staudengarten", 4828.8, -5132.8, 5.5),
        ("blumenrondell", 4701.9, -5175.1, 4.8),
    ]:
        if not _in_domain(domain, rcx, rcz, 4.0):
            continue
        if not _clear_of_polys(rcx, rcz, polys, pad=2.0):
            continue
        gy_g = scene.ground_y(rcx, rcz)
        add_world_cyl(scene, rcx, rcz, gy_g - 1.0, gy_g + 0.08, r + 0.8, "GardenGravelDE", segs=14, cap_top=True)
        add_world_cyl(scene, rcx, rcz, gy_g - 0.5, gy_g + 0.34, r, "SandstoneBuffDE", segs=14, cap_top=True)
        add_world_cyl(scene, rcx, rcz, gy_g + 0.32, gy_g + 0.68, r - 0.25, "FloralBedCrimsonDE" if label == "rosengarten" else "FloralBedPurpleDE", segs=14, cap_top=True)
        add_world_cyl(scene, rcx, rcz, gy_g + 0.66, gy_g + 0.88, r * 0.52, "FloralBedGoldDE", segs=12, cap_top=True)
        # Cycle 4: Rosengarten & Staudengarten benches and botanical plaques around circular beds
        if label == "rosengarten":
            for ang_b, yaw_b in ((-0.6, -110.0), (0.8, 35.0), (2.4, 165.0)):
                bx_r = rcx + math.cos(ang_b) * (r + 1.7)
                bz_r = rcz + math.sin(ang_b) * (r + 1.7)
                safe_prop(scene, domain, polys, bx_r, bz_r, furniture_de.add_german_park_bench, yaw=yaw_b, length=1.8)
            for ang_p in (-0.1, 0.9, 1.9, 3.0):
                px_r = rcx + math.cos(ang_p) * (r + 0.95)
                pz_r = rcz + math.sin(ang_p) * (r + 0.95)
                if _clear_of_polys(px_r, pz_r, polys, pad=1.2) and not _has_asphalt_pad(scene, px_r, pz_r, pad=1.0):
                    add_garden_label_plaque(scene, px_r, pz_r, yaw=ang_p)
        elif label == "staudengarten":
            safe_prop(scene, domain, polys, rcx - 1.0, rcz + r + 1.4, furniture_de.add_german_park_bench, yaw=0.0, length=1.8)
            add_garden_label_plaque(scene, rcx + 1.2, rcz + r + 0.85, yaw=0.4)

    # 3. Seerosenbecken pond (water lily basin at 4786.3, -5116.5)
    # Cycle 6: removed opaque bright-blue LakeWaterDE sheet; live Sierra Water COVER_WATER cells are left fully open.
    # Add a few dark-green grounded lily pad discs (deep grounded stems) only on dry cells outside live water.
    if _in_domain(domain, 4786.3, -5116.5, 6.0) and _clear_of_polys(4786.3, -5116.5, polys, pad=2.5):
        for ox, oz, rr in ((-3.4, -2.6, 0.42), (3.2, -2.2, 0.38), (2.8, 3.0, 0.40), (-2.9, 3.2, 0.36)):
            lx_ = 4786.3 + ox; lz_ = -5116.5 + oz
            if is_live_water(lx_, lz_):
                continue
            gy_l = scene.ground_y(lx_, lz_)
            add_world_cyl(scene, lx_, lz_, gy_l - 0.45, gy_l + 0.12, rr, "LilyPadGreenDE", segs=8, cap_top=True)

    # 4. Specimen garden trees interspersed around parterre & park
    garden_trees = [
        (4792, -5142, "linden"), (4820, -5144, "oak"), (4848, -5143, "linden"),
        (4876, -5142, "conifer"), (4708, -5152, "linden"), (4724, -5148, "birch"),
        (4762, -5158, "oak"), (4790, -5122, "linden"), (4812, -5118, "birch"),
        (4852, -5112, "linden"), (4874, -5108, "conifer"), (4912, -5144, "linden"),
        (4900, -5078, "oak"), (4872, -5062, "linden"), (4842, -5066, "linden"),
        (4810, -5060, "oak"), (4775, -5078, "birch"), (4740, -5095, "linden"),
        (4720, -5135, "conifer"), (4768, -5148, "linden"), (4815, -5168, "conifer"),
        (4932, -5132, "linden"), (4924, -5098, "oak"), (4898, -5138, "birch"),
        (4734, -5192, "linden"), (4828, -5194, "oak"), (4898, -5218, "linden"),
        (4792, -5184, "linden"), (4862, -5152, "birch"), (4910, -5204, "linden"),
        (4745, -5220, "oak"), (4712, -5168, "birch"), (4752, -5092, "linden"),
        (4864, -5092, "linden"), (4928, -5064, "birch"), (4704, -5208, "linden"),
        (4884, -5228, "oak"), (4918, -5102, "conifer"), (4856, -5198, "linden"),
        (4780, -5138, "oak"), (4836, -5136, "linden"),
    ]
    for tx, tz, sp in garden_trees:
        safe_tree(scene, domain, polys, tx, tz, species=sp, scale=0.84, placed_trees=placed_trees)


def add_schloss_park_forecourt(scene, domain, polys, placed_trees):
    """Cycle 6 Park forecourt around Schloss Schoenfeld & Schlossbrunnen: terrain-conforming textured paving,
    low clipped boxwood framing, clean properly seated timber benches, classical stone urns, open sunlit clearing."""
    sx, sz = 4978.7, -5079.1
    portico_u = 15.47
    # 1. Terrain-conforming forecourt paved mesh (shared bilinear height grid; Cycle 8: calm warm buff-grey honed limestone
    #    panels ~RGB 135-150, subtle 2x2 tonal panels, darker perimeter border band + fine stone joint grid at panel seams)
    fx0, fx1, fz0, fz1, nx_f, nz_f, grid_y = _ensure_forecourt_grid(scene)
    def gpw(ix, iz):
        return (fx0 + (fx1 - fx0) * ix / nx_f, grid_y[(ix, iz)], fz0 + (fz1 - fz0) * iz / nz_f)
    for ix in range(nx_f):
        for iz in range(nz_f):
            p00 = gpw(ix, iz); p10 = gpw(ix + 1, iz); p11 = gpw(ix + 1, iz + 1); p01 = gpw(ix, iz + 1)
            # Cycle 8: darker warm granite border band along perimeter, subtle 2x2 alternating panel tone inside
            if ix in (0, nx_f - 1) or iz in (0, nz_f - 1):
                pmat = "SchlossForecourtEdgeDE"
            else:
                pmat = "SchlossForecourtPavingDE" if ((ix // 2 + iz // 2) % 2 == 0) else "SchlossForecourtPavingAltDE"
            emit_quad_w(scene, [p00, p10, p11, p01], pmat, force_up=True)
    # Cycle 8: subtle recessed stone joint lines at 2-cell panel boundaries (5.6 cm wide, hugging the exact bilinear paving height)
    jw = 0.030
    j_lift = 0.008
    def _jq(p_a, p_b, p_c, p_d):
        emit_quad_w(scene, [(p[0], p[1] + j_lift, p[2]) for p in (p_a, p_b, p_c, p_d)], "SchlossForecourtJointDE", force_up=True)
    for ix in range(2, nx_f, 2):
        x_j = fx0 + (fx1 - fx0) * ix / nx_f
        for iz in range(nz_f):
            z0_ = fz0 + (fz1 - fz0) * iz / nz_f
            z1_ = fz0 + (fz1 - fz0) * (iz + 1) / nz_f
            y0_ = grid_y[(ix, iz)]
            y1_ = grid_y[(ix, iz + 1)]
            _jq((x_j - jw, y0_, z0_), (x_j + jw, y0_, z0_), (x_j + jw, y1_, z1_), (x_j - jw, y1_, z1_))
    for iz in range(2, nz_f, 2):
        z_j = fz0 + (fz1 - fz0) * iz / nz_f
        for ix in range(nx_f):
            x0_ = fx0 + (fx1 - fx0) * ix / nx_f
            x1_ = fx0 + (fx1 - fx0) * (ix + 1) / nx_f
            y0_ = grid_y[(ix, iz)]
            y1_ = grid_y[(ix + 1, iz)]
            _jq((x0_, y0_, z_j - jw), (x1_, y1_, z_j - jw), (x1_, y1_, z_j + jw), (x0_, y0_, z_j + jw))
    # buried perimeter skirt so paving never shows gap/levitation on slopes
    for ix in range(nx_f):
        for iz_edge in (0, nz_f):
            a = gpw(ix, iz_edge); b = gpw(ix + 1, iz_edge)
            out_z = -1.0 if iz_edge == 0 else 1.0
            emit_quad_w(scene, [(a[0], a[1], a[2]), (b[0], b[1], b[2]),
                                (b[0], b[1] - 0.55, b[2]), (a[0], a[1] - 0.55, a[2])],
                        "SchlossForecourtPavingAltDE", out_w=(0.0, 0.0, out_z))
    for iz in range(nz_f):
        for ix_edge in (0, nx_f):
            a = gpw(ix_edge, iz); b = gpw(ix_edge, iz + 1)
            out_x = -1.0 if ix_edge == 0 else 1.0
            emit_quad_w(scene, [(a[0], a[1], a[2]), (b[0], b[1], b[2]),
                                (b[0], b[1] - 0.55, b[2]), (a[0], a[1] - 0.55, a[2])],
                        "SchlossForecourtPavingAltDE", out_w=(out_x, 0.0, 0.0))

    # 1b. Central stone promenade runner linking portico steps to Schlossbrunnen (follows exact paving surface + subtle proud slab lift)
    def run_strip(u_a, u_b, v_start, v_end, mat, lift, step_len=1.5):
        nseg = max(2, int(abs(v_end - v_start) / step_len))
        for k in range(nseg):
            va = v_start + (v_end - v_start) * k / nseg
            vb = v_start + (v_end - v_start) * (k + 1) / nseg
            pts = []
            for (uu, vv) in ((u_a, va), (u_b, va), (u_b, vb), (u_a, vb)):
                wx_, wz_ = schloss_uv_to_world(uu, vv)
                pts.append((wx_, forecourt_surface_y(scene, wx_, wz_) + lift, wz_))
            emit_quad_w(scene, pts, mat, force_up=True)
    # 3.2 cm proud honed granite slab runner + sandstone kerb borders; stops cleanly at the circular fountain plaza edge
    for (va_s, vb_s) in ((-0.55, -3.95), (-15.75, -16.8)):
        run_strip(portico_u - 1.45, portico_u + 1.45, va_s, vb_s, "granite_de", 0.030, step_len=1.4)
        run_strip(portico_u - 1.78, portico_u - 1.50, va_s, vb_s, "SandstoneBuffDE", 0.024, step_len=1.8)
        run_strip(portico_u + 1.50, portico_u + 1.78, va_s, vb_s, "SandstoneBuffDE", 0.024, step_len=1.8)

    # 2. Low clipped boxwood framing hedges along outer sides (kept short & open sightline)
    hedge_segs = [
        [(4969.8, -5086.8), (4969.8, -5094.5)],
        [(4989.2, -5086.8), (4989.2, -5094.5)],
    ]
    for hs in hedge_segs:
        safe_hedge(scene, domain, polys, hs, height=0.58, width=0.58, seed=71)

    # 3. Open sunlit clearing: keep park trees well clear of palace & forecourt (sun access & clean vistas)
    schloss_trees = [
        (4948, -5082, "linden"), (4946, -5064, "oak"), (4948, -5105, "linden"),
        (5018, -5098, "linden"), (5020, -5080, "oak"), (5016, -5060, "linden"),
        (4950, -5122, "linden"), (5018, -5120, "linden"),
        (4962, -5050, "linden"), (4978, -5046, "oak"), (4994, -5050, "linden"),
        (5008, -5040, "birch"), (4958, -5038, "birch"), (4974, -5030, "linden"),
        (4992, -5026, "oak"), (4966, -5016, "linden"), (4988, -5012, "linden"),
        (5004, -5020, "oak"), (4960, -4996, "linden"), (4980, -4992, "linden"),
        (4998, -4994, "birch"), (5012, -5000, "linden"),
        (4948, -5128, "linden"), (4972, -5136, "oak"), (5004, -5132, "linden"),
        (4942, -5108, "oak"),
    ]
    for tx, tz, sp in schloss_trees:
        if math.hypot(tx - sx, tz - sz) < 36.0:
            continue
        safe_tree(scene, domain, polys, tx, tz, species=sp, scale=0.88, placed_trees=placed_trees)

    # 4. Clean classical park benches seated on exact paving/terrain height (no buried/sliced benches)
    bench_specs = [
        (6.9, -6.2, 0.0),    # left mid, facing -> center (+u)
        (23.5, -6.2, 180.0), # right mid, facing center (-u)
        (6.9, -12.2, 0.0),   # left foreground
        (22.9, -12.2, 180.0) # right foreground
    ]
    for bu, bv, facing_deg in bench_specs:
        bx_w, bz_w = schloss_uv_to_world(bu, bv)
        # bench length along v-axis; yaw so local X length aligns with v, front faces +/-u
        # local bench front = (sin yaw, -cos yaw) should equal desired facing world vector.
        want_u_dir = 1.0 if facing_deg < 90.0 else -1.0
        fx_dir, fz_dir = want_u_dir * SCHLOSS_CA, want_u_dir * SCHLOSS_SA
        # facing vector = (sin yaw, -cos yaw) => yaw = atan2(fx_dir, -fz_dir)
        yaw_b = math.degrees(math.atan2(fx_dir, -fz_dir))
        # Cycle 7: seat bench footings on exact rendered paving height (not raw terrain)
        by_w = forecourt_surface_y(scene, bx_w, bz_w) + 0.028
        add_clean_park_bench(scene, bx_w, bz_w, yaw_b, base_y=by_w, length=1.75)

    # 5. No bright crimson rectangle / no red-gold cones: low boxwood borders + gravel garden parterre purely subdued
    #    (subtle low boxwood-edged planting strips at outer flanks, replaced the stark red slab entirely)
    for bu0, bu1, bv0, bv1 in [(4.8, 5.2, -15.0, -3.2), (24.9, 25.3, -15.0, -3.2)]:
        p0 = schloss_uv_to_world(bu0, bv0); p1 = schloss_uv_to_world(bu1, bv1)
        # low clipped boxwood kerb hedge strips via safe_hedge
        safe_hedge(scene, domain, polys, [(p0[0], p0[1]), (p1[0], p1[1])], height=0.42, width=0.45, seed=73)

    # 5b. Cycle 7/10: low clipped boxwood & muted rose border beds along the palace plinth (lower-profile domed rose cushions with dark foliage bases)
    def _bed_rose_cushions(ua, ub, va, vb, gyb, seed_b, si, mat_pink="RoseBorderPinkDE", mat_white="RoseBorderWhiteDE"):
        rmat = mat_pink if (si + seed_b) % 2 == 0 else mat_white
        for frac_r, rr in ((0.28, 0.25), (0.52, 0.22), (0.76, 0.24)):
            ur = ua + (ub - ua) * frac_r
            vr = 0.5 * (va + vb)
            wxr, wzr = schloss_uv_to_world(ur, vr)
            gyr = forecourt_surface_y(scene, wxr, wzr)
            # dark foliage base mound (grounded below soil surface)
            add_tapered_cyl_local(scene, wxr, wzr, gyr - 0.25, gyb + 0.27, rr * 1.08, rr * 0.92, "RoseFoliageDE", segs=8, smooth=True)
            # lower-profile domed rose blossom cluster
            add_tapered_cyl_local(scene, wxr, wzr, gyb + 0.24, gyb + 0.35, rr * 0.86, rr * 0.66, rmat, segs=8, smooth=True)
            add_tapered_cyl_local(scene, wxr, wzr, gyb + 0.34, gyb + 0.41, rr * 0.65, rr * 0.38, rmat, segs=8, smooth=True)

    def add_plinth_border_bed_u(u0, u1, v_far, v_wall, seg_len=2.0, seed_b=0):
        """Border bed running along U in front of a north-facing palace facade (plinth at v_wall)."""
        L_bed = u1 - u0
        n_seg = max(1, int(round(L_bed / seg_len)))
        for si in range(n_seg):
            ua = u0 + L_bed * si / n_seg + 0.04
            ub = u0 + L_bed * (si + 1) / n_seg - 0.04
            um = 0.5 * (ua + ub)
            vw = v_wall(um) if callable(v_wall) else v_wall
            vf = v_far(um) if callable(v_far) else v_far
            wxm, wzm = schloss_uv_to_world(um, 0.5 * (vw + vf))
            gyb = forecourt_surface_y(scene, wxm, wzm)
            # low carved sandstone outer kerb edging
            add_uv_box(scene, ua, ub, vf, vf + 0.13, gyb - 0.40, gyb + 0.15, "SandstoneBuffDE", skip_bottom=True)
            # dark soil planting strip
            add_uv_box(scene, ua, ub, vf + 0.13, vw - 0.08, gyb - 0.45, gyb + 0.10, "GardenBedSoilDE", skip_bottom=True)
            # clipped low boxwood hedge along plinth (buried 0.35m, top 0.46m above bed)
            add_uv_box(scene, ua, ub, vw - 0.54, vw - 0.10, gyb - 0.35, gyb + 0.46, "BoxwoodTrimDE")
            # muted rose cushions in front of boxwood
            _bed_rose_cushions(ua, ub, vf + 0.16, vw - 0.54, gyb, seed_b, si)

    def add_plinth_border_bed_v(v0, v1, u_far, u_wall, seg_len=1.3, seed_b=0):
        """Border bed running along V beside an east/west-facing palace notch wall."""
        L_bed = v1 - v0
        n_seg = max(1, int(round(L_bed / seg_len)))
        u_lo_w, u_hi_w = min(u_far, u_wall), max(u_far, u_wall)
        for si in range(n_seg):
            va = v0 + L_bed * si / n_seg + 0.04
            vb = v0 + L_bed * (si + 1) / n_seg - 0.04
            vm = 0.5 * (va + vb)
            wxm, wzm = schloss_uv_to_world(0.5 * (u_lo_w + u_hi_w), vm)
            gyb = forecourt_surface_y(scene, wxm, wzm)
            u_wall_eff = u_wall(vm) if callable(u_wall) else u_wall
            # low carved sandstone outer kerb edging on far side
            add_uv_box(scene, u_far, u_far + 0.13, va, vb, gyb - 0.40, gyb + 0.15, "SandstoneBuffDE", skip_bottom=True)
            add_uv_box(scene, u_far + 0.13, u_wall_eff - 0.08, va, vb, gyb - 0.45, gyb + 0.10, "GardenBedSoilDE", skip_bottom=True)
            add_uv_box(scene, u_wall_eff - 0.54, u_wall_eff - 0.10, va, vb, gyb - 0.35, gyb + 0.46, "BoxwoodTrimDE")
            rmat = "RoseBorderPinkDE" if (si + seed_b) % 2 == 0 else "RoseBorderWhiteDE"
            for frac_r, rr in ((0.28, 0.24), (0.52, 0.21), (0.76, 0.23)):
                vr = va + (vb - va) * frac_r
                ur = 0.5 * (u_far + 0.16 + (u_wall_eff - 0.54))
                wxr, wzr = schloss_uv_to_world(ur, vr)
                gyr = forecourt_surface_y(scene, wxr, wzr)
                add_tapered_cyl_local(scene, wxr, wzr, gyr - 0.25, gyb + 0.27, rr * 1.08, rr * 0.92, "RoseFoliageDE", segs=8, smooth=True)
                add_tapered_cyl_local(scene, wxr, wzr, gyb + 0.24, gyb + 0.35, rr * 0.86, rr * 0.66, rmat, segs=8, smooth=True)
                add_tapered_cyl_local(scene, wxr, wzr, gyb + 0.34, gyb + 0.41, rr * 0.65, rr * 0.38, rmat, segs=8, smooth=True)

    # west wing north facade bed (u 0.95..7.75), east wing north facade bed (u 22.75..29.85)
    add_plinth_border_bed_u(0.95, 7.75, -1.18, -0.04, seg_len=2.0, seed_b=0)
    add_plinth_border_bed_u(22.72, 29.85, lambda u: 0.22 + 0.0125 * (u - 22.5) - 1.16,
                            lambda u: 0.22 + 0.0125 * (u - 22.5) - 0.04, seg_len=2.05, seed_b=1)
    # inner H-notch beds along the recessed side returns (west notch wall u=8.15 faces +u; east notch wall u=22.42 faces -u)
    add_plinth_border_bed_v(1.15, 4.75, 9.36, 8.22, seg_len=1.30, seed_b=2)
    add_plinth_border_bed_v(1.15, 4.75, 21.22, 22.36, seg_len=1.30, seed_b=3)

    # 6. Low stone perimeter kerb around forecourt edges (subtle, ground-hugging with buried skirt)
    def kerb_seg(ua0, va0, ua1, va1, hw=0.16, top_off=0.14):
        L_ = math.hypot(ua1 - ua0, va1 - va0)
        if L_ < 0.2:
            return
        steps = max(1, int(L_ / 1.8))
        for k in range(steps):
            t0, t1 = k / steps, (k + 1) / steps
            u0_ = ua0 + (ua1 - ua0) * t0; u1_ = ua0 + (ua1 - ua0) * t1
            v0_ = va0 + (va1 - va0) * t0; v1_ = va0 + (va1 - va0) * t1
            w0 = schloss_uv_to_world(u0_, v0_); w1 = schloss_uv_to_world(u1_, v1_)
            gy0 = scene.ground_y(w0[0], w0[1]) + top_off
            gy1 = scene.ground_y(w1[0], w1[1]) + top_off
            # 3D ground-hugging kerb strip: emit top + outer faces oriented
            # build local simple box using world points along segment, with hw perpendicular
            dx_, dz_ = w1[0] - w0[0], w1[1] - w0[1]
            Ld = math.hypot(dx_, dz_) or 1.0
            nx_, nz_ = -dz_ / Ld * hw, dx_ / Ld * hw
            a0 = (w0[0] - nx_, gy0, w0[1] - nz_); a1 = (w0[0] + nx_, gy0, w0[1] + nz_)
            b0 = (w1[0] - nx_, gy1, w1[1] - nz_); b1 = (w1[0] + nx_, gy1, w1[1] + nz_)
            emit_quad_w(scene, [a0, a1, b1, b0], "SandstoneBuffDE", force_up=True)
            for (p_, q_, oz_s) in ((a0, b0, -1), (a1, b1, 1)):
                p_b = (p_[0], p_[1] - 0.35, p_[2]); q_b = (q_[0], q_[1] - 0.35, q_[2])
                emit_quad_w(scene, [p_, q_, q_b, p_b], "SandstoneBuffDE", out_w=(nx_ * oz_s, 0.0, nz_ * oz_s))
    # outer edges of paved plaza (u/v extent roughly mapped through world grid bounds)
    kerb_seg(1.0, 0.9, 1.0, 17.6)
    kerb_seg(24.7, 0.9, 24.7, 17.6)
    kerb_seg(1.0, 0.9, 24.7, 0.9)

    # 7. Park specimen trees framing outer park (already placed above) + extra north canopy grove kept clear of palace clearing
    park_canopy_targets = []
    for gx in range(4948, 5032, 13):
        for gz in range(-5068, -5018, 12):
            park_canopy_targets.append((gx + ((gx * 7 + gz) % 5) - 2, gz + ((gx + gz * 3) % 5) - 2))
    for gz in range(-5120, -5068, 11):
        for gx in (4942, 4954):
            park_canopy_targets.append((gx + (gz % 3), gz + (gx % 5) - 2))
        for gx in (5008, 5020):
            park_canopy_targets.append((gx + (gz % 3), gz + (gx % 5) - 2))
    for gx in range(4944, 5032, 12):
        for gz in (-5137, -5128):
            park_canopy_targets.append((gx + (gz % 4), gz + ((gx // 6) % 3) - 1))
    for gx in range(4998, 5064, 11):
        for gz in range(-5074, -5016, 10):
            park_canopy_targets.append((gx + ((gx + gz) % 5) - 2, gz + ((gx // 3 + gz) % 5) - 2))
    species_cycle = ["linden", "oak", "linden", "birch", "oak", "linden", "conifer"]
    added_canopy = 0
    for ci_t, (tx_, tz_) in enumerate(park_canopy_targets):
        # Keep a wide sunlit clearing around Schloss & forecourt (36m radius) and open palace-fountain vista
        if math.hypot(tx_ - 4978.7, tz_ - (-5079.1)) < 36.0:
            continue
        if 4962.0 <= tx_ <= 4998.0 and -5110.0 <= tz_ <= -5072.0:
            continue
        sp = species_cycle[ci_t % len(species_cycle)]
        sc_t = 0.94 if (ci_t % 3 != 0) else 0.88
        if safe_tree(scene, domain, polys, tx_, tz_, species=sp, scale=sc_t, placed_trees=placed_trees):
            added_canopy += 1
    print(f"  [CANOPY] schloss_hero extra mature park canopy trees added={added_canopy}", flush=True)

    # 8. Heritage promenade lamps (4 kept around outer forecourt & park paths; reduced count frees geometry budget)
    for lx_, lz_ in [
        (4964.2, -5106.0), (4995.2, -5104.8),
        (4961.8, -5087.0), (4997.2, -5085.0),
        (4960.0, -5054.0), (4975.0, -5043.0), (4993.0, -5048.0), (4972.0, -5030.0),
    ]:
        add_park_heritage_lamp(scene, lx_, lz_, height=3.65)
    for px_, pz_, yw_ in [
        (4958.0, -5060.0, 0.35), (4968.0, -5047.0, -0.25), (4983.0, -5035.0, 0.60),
        (4969.0, -5021.0, 0.15), (4990.0, -5008.0, 0.85),
    ]:
        add_wayfinding_post(scene, px_, pz_, yaw=yw_)
    for wi_, (wx_m, wz_m) in enumerate([
        (4950, -5056), (4970, -5044), (4996, -5058), (4978, -5024),
        (4956, -5028), (4992, -5018), (4966, -5058),
    ]):
        add_wildflower_meadow_patch(scene, wx_m, wz_m, radius=2.35, seed=210 + wi_,
                                    accent_a="FloralBedPurpleDE" if wi_ % 2 == 0 else "FloralBedGoldDE",
                                    accent_b="FloralBedWhiteDE" if wi_ % 2 == 0 else "FloralBedPinkDE")



# ---------------------------------------------------------------------------
# Street details and props per block
# ---------------------------------------------------------------------------

def add_streetscape_and_props(scene, block_id, cfg, gt, placed_trees):
    domain = cfg["domain"]
    polys = []
    for b in gt["buildings"]:
        p = b.get("polygon_world") or []
        if len(p) >= 3:
            xs = [float(q[0]) for q in p]
            zs = [float(q[1]) for q in p]
            polys.append((p, min(xs), max(xs), min(zs), max(zs)))

    # 1. Sidewalks along major residential streets (where strictly non-asphalt)
    KEY_STREETS = {
        "Bosestraße", "Eberhard-Wildermuth-Straße", "Erna-Paul-Straße", "Lily-Braun-Straße",
        "Georg-Thöne-Straße", "Quiddestraße", "Barthstraße", "Ljuba-Senderowna-Straße",
        "Bantzerstraße", "Helene-Lange-Straße",
    }
    streets = gt["osm"].get("streets") or []
    for st in streets:
        nm = st.get("name") or ""
        if nm not in KEY_STREETS:
            continue
        geom = st.get("geometry_world") or []
        if len(geom) < 2:
            continue
        segs = []
        cur = []
        for p in geom:
            wx, wz = float(p[0]), float(p[1])
            if domain[0] + 2.0 <= wx <= domain[1] - 2.0 and domain[2] + 2.0 <= wz <= domain[3] - 2.0:
                cur.append((wx, wz))
            else:
                if len(cur) >= 2:
                    segs.append(cur)
                cur = []
        if len(cur) >= 2:
            segs.append(cur)
        for seg in segs[:6]:
            clean = [seg[0]]
            for p in seg[1:]:
                if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 3.0:
                    clean.append(p)
            if len(clean) >= 2:
                safe_sidewalk(scene, domain, polys, clean, side=1)
                if st.get("sidewalk") == "both":
                    safe_sidewalk(scene, domain, polys, clean, side=-1)

    # 2. Native trees along residential streets & park edges
    for st in streets:
        nm = st.get("name") or ""
        if nm not in KEY_STREETS:
            continue
        geom = st.get("geometry_world") or []
        for i in range(1, len(geom)):
            p0, p1 = geom[i - 1], geom[i]
            if not (_in_domain(domain, p0[0], p0[1], 6.0) and _in_domain(domain, p1[0], p1[1], 6.0)):
                continue
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz)
            if L < 14.0:
                continue
            steps = max(1, int(L // 22.0))
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            for k in range(steps):
                t = (k + 0.5) / steps
                bx_, bz_ = p0[0] + dx * t, p0[1] + dz * t
                for side in (1, -1):
                    tx, tz = bx_ + nx * 4.4 * side, bz_ + nz * 4.4 * side
                    sp = ["linden", "linden", "oak", "birch", "linden"][(k + i) % 5]
                    if safe_tree(scene, domain, polys, tx, tz, species=sp, scale=0.84, placed_trees=placed_trees):
                        break

    # 3. Open-space / park / meadow trees for Auefeld & Wehlheiden blocks
    extra_trees = []
    if block_id == "ks035_auefeld_seebuehne":
        # Auefeld park / Seebuehne lakeside & allotment edge trees
        extra_trees = [
            (4968, -5012, "linden"), (4982, -5018, "oak"), (4998, -5024, "linden"),
            (5010, -5032, "birch"), (5028, -5038, "linden"), (5046, -5032, "oak"),
            (5064, -5022, "linden"), (5082, -5008, "linden"), (5100, -4996, "birch"),
            (5120, -4988, "linden"), (5140, -4970, "oak"), (5118, -4962, "linden"),
            (5096, -4958, "linden"), (5074, -4956, "oak"), (5052, -4968, "linden"),
            (5038, -4960, "birch"), (5044, -4944, "linden"), (5066, -4938, "linden"),
            (5090, -4930, "oak"), (5112, -4922, "linden"), (5136, -4932, "linden"),
            (5154, -4912, "linden"), (5168, -4938, "oak"), (5186, -4922, "linden"),
            (5204, -4904, "birch"), (5224, -4894, "linden"), (5210, -4928, "linden"),
            (5238, -4944, "oak"), (5254, -4922, "linden"), (5272, -4896, "linden"),
            (5012, -4932, "linden"), (5006, -4964, "oak"), (5020, -4978, "birch"),
            (5038, -4984, "linden"), (5056, -4994, "linden"), (5162, -4972, "oak"),
            (5104, -4898, "linden"), (5130, -4892, "linden"), (5148, -4900, "birch"),
            (5190, -4898, "linden"), (5040, -4908, "linden"), (5060, -4896, "linden"),
            (5088, -4884, "conifer"), (5112, -4872, "linden"), (5144, -4870, "oak"),
            (5178, -4866, "linden"), (5206, -4868, "birch"), (4988, -4994, "linden"),
            (5002, -4992, "linden"), (5022, -4956, "linden"),
        ]
        # Cycle 4: Extra lush mature Park Schoenfeld canopy across Auefeld lakeside & perimeter groves (keep Seebuehne open meadow clear)
        for gx in range(4962, 5290, 14):
            for gz in (-4972, -4956, -4936, -4916, -4896, -4872):
                tx_ = gx + ((gx * 5 + gz * 3) % 7) - 3
                tz_ = gz + ((gx + gz * 2) % 7) - 3
                # Keep open meadow & viewing apron north of Seebuehne clear (x 5006..5040, z -4975..-4944)
                if 5006.0 <= tx_ <= 5040.0 and -4975.0 <= tz_ <= -4944.0:
                    continue
                sp_ = ["linden", "oak", "linden", "birch", "oak", "linden", "conifer"][(gx + gz) % 7]
                extra_trees.append((tx_, tz_, sp_))
        # Cycle 5: dry replacement trees for any Auefeld trees rejected by water cells, plus extra dry Auefeld meadow grove
        for rtx, rtz, rsp in [
            (5012, -4954, "linden"), (5028, -4950, "oak"), (5052, -4946, "linden"),
            (4972, -4962, "linden"), (5032, -4926, "oak"), (5056, -4926, "linden"),
            (5004, -4942, "linden"), (4980, -4926, "oak"), (5020, -4910, "birch"),
            (5044, -4926, "linden"), (5084, -4910, "linden"), (5096, -4910, "oak"),
            (5132, -4962, "linden"), (5144, -4962, "oak"), (5148, -4946, "linden"),
            (5148, -4926, "linden"), (5080, -4966, "birch"), (5068, -4926, "linden"),
            (5012, -4954, "linden"), (5028, -4950, "linden"), (5052, -4946, "oak"),
        ]:
            safe_tree(scene, domain, polys, rtx, rtz, species=rsp, scale=0.86, placed_trees=placed_trees)
        # Allotment hedges along Vereinsweg / Fliederweg (north) -- short segments
        for seg in [
            [(5026.0, -4890.0), (5038.0, -4884.0)],
            [(5098.0, -4878.0), (5110.0, -4872.0)],
            [(5146.0, -4886.0), (5158.0, -4878.0)],
        ]:
            safe_hedge(scene, domain, polys, seg, height=1.15, width=0.75, seed=91)
    elif block_id == "ks035_wehlheiden_ost":
        extra_trees = [
            (4966, -5366, "linden"), (4988, -5372, "oak"), (5012, -5368, "linden"),
            (5036, -5362, "linden"), (5060, -5396, "birch"), (5088, -5402, "linden"),
            (5112, -5412, "linden"), (5168, -5414, "oak"), (5192, -5406, "linden"),
            (5218, -5418, "linden"), (5268, -5408, "birch"), (5284, -5384, "linden"),
            (5290, -5348, "linden"), (5292, -5314, "oak"), (5014, -5332, "linden"),
            (5042, -5318, "linden"), (5068, -5332, "birch"), (5098, -5322, "linden"),
            (5124, -5332, "oak"), (5152, -5322, "linden"), (5176, -5318, "linden"),
            (5204, -5316, "linden"), (5228, -5328, "oak"), (5252, -5314, "linden"),
            (5018, -5428, "linden"), (5044, -5438, "oak"), (5076, -5428, "linden"),
            (5102, -5436, "linden"), (5214, -5348, "linden"), (5246, -5342, "birch"),
            (5088, -5362, "linden"), (5138, -5392, "linden"), (5184, -5382, "oak"),
            (5220, -5378, "linden"), (5254, -5368, "linden"), (5278, -5352, "birch"),
        ]
    elif block_id == "ks035_sued_wehlheiden":
        extra_trees = [
            (4712, -5352, "linden"), (4742, -5348, "oak"), (4770, -5356, "linden"),
            (4802, -5346, "linden"), (4836, -5358, "birch"), (4864, -5348, "linden"),
            (4902, -5346, "linden"), (4932, -5358, "oak"), (4724, -5384, "linden"),
            (4758, -5392, "linden"), (4792, -5382, "birch"), (4828, -5392, "linden"),
            (4862, -5384, "oak"), (4898, -5392, "linden"), (4926, -5402, "linden"),
            (4708, -5416, "linden"), (4740, -5424, "oak"), (4778, -5420, "linden"),
            (4812, -5412, "linden"), (4846, -5424, "birch"), (4882, -5412, "linden"),
            (4916, -5424, "linden"), (4944, -5436, "oak"), (4946, -5368, "linden"),
        ]
    elif block_id == "ks035_schloss_hero":
        extra_trees = [
            (5008, -5148, "linden"), (5036, -5162, "linden"), (5054, -5192, "oak"),
            (5024, -5236, "linden"), (5058, -5210, "linden"), (5104, -5196, "birch"),
            (5188, -5196, "linden"), (5204, -5176, "linden"), (5222, -5152, "oak"),
            (5198, -5126, "linden"), (5216, -5098, "linden"), (5204, -5068, "linden"),
            (5188, -5042, "oak"), (5206, -5018, "birch"), (5188, -4998, "linden"),
            (5168, -5018, "linden"), (5156, -5062, "oak"), (5176, -5092, "linden"),
            (5168, -5126, "birch"), (5138, -5192, "linden"), (5126, -5232, "oak"),
            (5082, -5034, "linden"), (5056, -5022, "linden"), (5038, -5012, "oak"),
            (5022, -5032, "linden"), (5064, -5060, "linden"), (5104, -5034, "linden"),
            (5142, -5014, "linden"), (5068, -5102, "linden"), (5122, -5088, "oak"),
            (5056, -5088, "linden"), (5044, -5124, "linden"), (5124, -5132, "birch"),
            (5208, -5232, "linden"), (5236, -5212, "linden"), (5252, -5176, "oak"),
            (5234, -5134, "linden"), (5256, -5104, "birch"), (5278, -5072, "linden"),
            (5284, -5034, "linden"), (5256, -5302, "linden"), (5262, -5346, "oak"),
            (5232, -5384, "linden"), (5184, -5374, "linden"), (5156, -5342, "birch"),
            (5122, -5352, "linden"), (5086, -5346, "linden"), (5048, -5356, "oak"),
            (5014, -5346, "linden"), (5004, -5308, "linden"), (5032, -5278, "linden"),
            (5062, -5252, "oak"), (5094, -5248, "linden"), (5116, -5266, "linden"),
            (5074, -5298, "birch"), (5102, -5324, "linden"), (5142, -5298, "linden"),
            (5176, -5284, "linden"), (5208, -5296, "oak"), (5224, -5246, "linden"),
            (5002, -5264, "linden"), (5008, -5242, "oak"), (5004, -5222, "linden"),
            (5014, -5196, "linden"), (5002, -5174, "birch"), (5046, -5244, "linden"),
            (5082, -5224, "linden"), (5146, -5226, "oak"), (5172, -5216, "linden"),
            (5214, -5208, "linden"), (5244, -5192, "linden"), (5276, -5162, "birch"),
            (5278, -5136, "linden"), (5284, -5104, "oak"), (5272, -5052, "linden"),
            (5258, -4994, "linden"), (5234, -5002, "linden"), (5178, -4988, "linden"),
            (5152, -4996, "oak"), (5136, -4988, "birch"), (5112, -4996, "linden"),
            (5090, -4984, "linden"), (5068, -4998, "linden"), (5046, -5004, "oak"),
            (5032, -4994, "linden"), (5252, -5384, "linden"), (5286, -5416, "linden"),
        ]
    for tx, tz, sp in extra_trees:
        safe_tree(scene, domain, polys, tx, tz, species=sp, scale=0.88, placed_trees=placed_trees)

    # 4. Hedge accents along residential frontages (kept short ~8-12m and max 3 per block)
    hedge_count = 0
    if block_id in ("ks035_wehlheiden_ost", "ks035_schloss_hero", "ks035_sued_wehlheiden"):
        for st in streets:
            if hedge_count >= 3:
                break
            nm = st.get("name") or ""
            if nm not in KEY_STREETS:
                continue
            geom = st.get("geometry_world") or []
            for i in range(1, len(geom)):
                if hedge_count >= 3:
                    break
                p0, p1 = geom[i - 1], geom[i]
                if not (_in_domain(domain, p0[0], p0[1], 8.0) and _in_domain(domain, p1[0], p1[1], 8.0)):
                    continue
                dx, dz = p1[0] - p0[0], p1[1] - p0[1]
                L = math.hypot(dx, dz)
                if L < 10.0 or L > 65.0:
                    continue
                ux, uz = dx / L, dz / L
                nx, nz = -uz, ux
                for side in (1, -1):
                    ox, oz = nx * 4.4 * side, nz * 4.4 * side
                    hpts = [(p0[0] + ox + dx * t, p0[1] + oz + dz * t) for t in (0.12, 0.20, 0.27, 0.34)]
                    if safe_hedge(scene, domain, polys, hpts, height=1.10, width=0.78, seed=55 + hedge_count):
                        hedge_count += 1
                        break

    # 5. Bus stops (NVV stop pylons + shelters + benches) near Botanischer Garten and Eberhard-Wildermuth-Strasse
    if block_id == "ks035_schloss_hero":
        # Stop Botanischer Garten (5012.1, -5280.1) & (4968.3, -5318.6): place pylon safely on non-asphalt
        for sx_, sz_ in [(5012.1, -5280.1), (4968.3, -5318.6)]:
            # nudge off asphalt if needed
            cand = None
            for dx_, dz_ in ((0, 0), (-2.5, 0), (2.5, 0), (0, -2.5), (0, 2.5), (-3.0, -2.0), (3.0, 2.0), (-3.5, 0), (3.5, 0)):
                tx_, tz_ = sx_ + dx_, sz_ + dz_
                if not _has_asphalt_pad(scene, tx_, tz_, pad=1.2) and _clear_of_polys(tx_, tz_, polys, pad=1.0) and _in_domain(domain, tx_, tz_, 2.0):
                    cand = (tx_, tz_)
                    break
            if cand:
                safe_prop(scene, domain, polys, cand[0], cand[1], furniture_de.add_nvv_stop_pylon, yaw=0.0)
                if not _has_asphalt_pad(scene, cand[0] - 2.2, cand[1], pad=1.0):
                    safe_prop(scene, domain, polys, cand[0] - 2.2, cand[1], furniture_de.add_german_park_bench, yaw=0.0, length=1.8)
    elif block_id == "ks035_wehlheiden_ost":
        # Stop Eberhard-Wildermuth-Strasse (5245.8,-5432.2) and (5260.9,-5449.5): find safe off-asphalt pocket for pylon + sheltered bay
        for sx_, sz_ in [(5245.8, -5432.2), (5260.9, -5449.5)]:
            cand = None
            for dx_, dz_ in ((0, 0), (-2.5, 0), (2.5, 0), (0, -2.5), (0, 2.5), (-3.5, -1.5), (-3.5, 1.5), (3.5, 1.5), (-4.5, 0), (4.5, 0)):
                tx_, tz_ = sx_ + dx_, sz_ + dz_
                if (not _has_asphalt_pad(scene, tx_, tz_, pad=1.5) and _clear_of_polys(tx_, tz_, polys, pad=1.2)
                        and _in_domain(domain, tx_, tz_, 3.0)):
                    cand = (tx_, tz_)
                    break
            if not cand:
                continue
            safe_prop(scene, domain, polys, cand[0], cand[1], furniture_de.add_nvv_stop_pylon, yaw=0.0)
            # Place shelter only where entire 3.5m x 1.6m footprint is strictly off asphalt
            for dx_, dz_ in ((3.0, 0.0), (-3.0, 0.0), (3.0, 2.0), (-3.0, -2.0), (0.0, 2.8), (0.0, -2.8)):
                scx, scz = cand[0] + dx_, cand[1] + dz_
                ok_sh = (not _has_asphalt_pad(scene, scx, scz, pad=2.2)
                         and _clear_of_polys(scx, scz, polys, pad=2.0)
                         and _in_domain(domain, scx, scz, 3.0))
                if ok_sh:
                    try:
                        scene.add_bus_shelter((scx, scz), yaw=0.0, bays=2, style="de_glass_dark")
                    except Exception:
                        pass
                    break

    # 6. Street furniture: bollards, concrete planters, post box, StVO signs
    fb_items = []
    if block_id == "ks035_schloss_hero":
        fb_items = [
            (4966.0, -5080.0, "bollard"), (4966.0, -5087.0, "bollard"),
            (4992.0, -5082.0, "bollard"), (4992.0, -5088.0, "planter"),
            (5015.0, -5120.0, "bench"), (5045.0, -5122.0, "bollard"),
            (5046.0, -5136.0, "planter"), (5120.0, -5174.0, "bollard"),
            (5140.0, -5252.0, "post"), (4984.0, -5240.0, "planter"),
            (5018.0, -5276.0, "bench"), (5002.0, -5290.0, "sign"),
            (5058.0, -5296.5, "sign"), (4972.0, -5342.0, "bollard"),
            (4908.0, -5334.0, "sign"), (4992.0, -5244.0, "bollard"),
        ]
    elif block_id == "ks035_wehlheiden_ost":
        fb_items = [
            (5060.0, -5372.0, "planter"), (5086.0, -5378.0, "bollard"),
            (5128.0, -5420.0, "planter"), (5196.0, -5430.0, "bench"),
            (5228.0, -5412.0, "bollard"), (5214.0, -5362.0, "planter"),
            (5020.0, -5352.0, "sign"), (5142.0, -5352.0, "sign"),
            (5048.0, -5388.0, "bench"), (5104.0, -5386.0, "bench"),
            (5178.0, -5392.0, "bollard"), (5238.0, -5424.0, "sign"),
            # Cycle 4: extra SE StVO signs along Quiddestrasse / Eberhard-Wildermuth-Strasse
            (5116.0, -5342.0, "sign"), (5232.0, -5346.0, "sign"), (5202.0, -5444.0, "sign"),
            # Cycle 10: corridor 03 (Steubenstrasse / Bantzerstrasse) residential street furniture
            (5034.5, -5441.7, "bench"), (5043.7, -5442.3, "sign"), (5035.4, -5427.7, "bench"),
            (5044.6, -5428.4, "bollard"), (5036.4, -5413.8, "sign"), (5045.5, -5414.4, "planter"),
            (5040.1, -5360.8, "bench"), (5049.2, -5361.5, "sign"), (5038.8, -5382.8, "bollard"),
        ]
    elif block_id == "ks035_sued_wehlheiden":
        fb_items = [
            (4862.0, -5432.0, "bench"), (4806.0, -5431.5, "bench"),
            (4924.0, -5338.0, "sign"), (4880.0, -5337.0, "sign"),
            (4790.0, -5336.5, "bollard"), (4844.0, -5416.0, "planter"),
            # Cycle 10: corridor 02 (Georg-Thoene-Strasse / Helene-Lange-Strasse) residential street furniture
            (4834.0, -5342.3, "bench"), (4820.0, -5342.2, "sign"), (4806.0, -5332.8, "bollard"),
            (4792.0, -5342.0, "planter"), (4820.0, -5431.5, "bench"), (4790.0, -5430.4, "planter"),
            (4762.0, -5429.8, "bench"), (4764.0, -5420.6, "sign"),
        ]
    elif block_id == "ks035_garten_hero":
        fb_items = [
            (4908.0, -5136.0, "bench"), (4906.0, -5102.0, "bench"),
            (4752.0, -5172.0, "bench"), (4845.0, -5144.0, "bench"),
            (4932.0, -5172.0, "planter"), (4780.0, -5194.0, "bollard"),
            (4806.0, -5145.0, "bench"), (4828.5, -5134.0, "bench"),
            (4804.0, -5126.0, "sign"), (4882.0, -5145.0, "bench"),
        ]
    for fx, fz, kind in fb_items:
        if is_asphalt(scene.fsb, fx, fz):
            continue
        if kind == "bollard":
            safe_prop(scene, domain, polys, fx, fz, furniture_de.add_stvo_bollard, yaw=0.0, style="drop_post")
        elif kind == "planter":
            if block_id == "ks035_schloss_hero":
                # Cycle 8: custom deep-grounded hex concrete planter (protected materials so bowl/soil/shrub never separate under decimation)
                if _in_domain(domain, fx, fz, 1.5) and not _has_asphalt_pad(scene, fx, fz, pad=0.6) and _clear_of_polys(fx, fz, polys, pad=1.2):
                    gy_p = scene.ground_y(fx, fz)
                    add_world_cyl(scene, fx, fz, gy_p - 0.45, gy_p + 0.58, 0.54, "PlanterStoneDE", segs=6, cap_top=True)
                    add_world_cyl(scene, fx, fz, gy_p + 0.56, gy_p + 0.63, 0.49, "PlanterSoilDE", segs=6, cap_top=True)
                    add_world_cyl(scene, fx, fz, gy_p + 0.61, gy_p + 0.96, 0.36, "PlanterShrubDE", segs=8, cap_top=True)
                    add_world_cyl(scene, fx, fz, gy_p + 0.94, gy_p + 1.04, 0.22, "PlanterShrubDE", segs=8, cap_top=True)
            else:
                safe_prop(scene, domain, polys, fx, fz, furniture_de.add_hex_concrete_planter, yaw=0.0, with_shrub=True)
        elif kind == "bench":
            safe_prop(scene, domain, polys, fx, fz, furniture_de.add_german_park_bench, yaw=0.0, length=1.8)
        elif kind == "post":
            safe_prop(scene, domain, polys, fx, fz, furniture_de.add_deutsche_post_box, yaw=0.3)
        elif kind == "sign":
            safe_prop(scene, domain, polys, fx, fz, scene.add_stvo_sign, yaw=0.0, code="Z274-30", height=2.2)

    # 6b. Cycle 3: RM_ZebraWhiteDE flush pedestrian crossings on verified FSB road spans
    if block_id == "ks035_schloss_hero":
        emit_rm_zebra_crosswalk(scene, (5006.0, -5282.2), (5006.5, -5278.8), (5005.5, -5285.6), width=2.9)
        emit_rm_zebra_crosswalk(scene, (5087.9, -5297.5), (5087.9, -5295.2), (5087.9, -5299.8), width=2.8)
    elif block_id == "ks035_sued_wehlheiden":
        emit_rm_zebra_crosswalk(scene, (4910.1, -5338.5), (4910.2, -5336.2), (4910.0, -5340.8), width=2.8)
        emit_rm_zebra_crosswalk(scene, (4904.9, -5437.5), (4904.9, -5435.0), (4904.9, -5440.0), width=2.8)
    elif block_id == "ks035_wehlheiden_ost":
        emit_rm_zebra_crosswalk(scene, (5122.8, -5346.5), (5122.8, -5344.2), (5122.8, -5348.8), width=2.8)
        emit_rm_zebra_crosswalk(scene, (5284.2, -5402.0), (5285.4, -5399.1), (5283.0, -5404.9), width=3.0)

    # 6a2. Cycle 10: Heritage park-style cast-iron street lamps along residential corridors 02 & 03
    if block_id in ("ks035_sued_wehlheiden", "ks035_wehlheiden_ost"):
        lamp_sites = (
            [(4834.0, -5340.0), (4820.0, -5334.6), (4806.0, -5340.6), (4848.0, -5334.0),
             (4820.0, -5429.0), (4790.0, -5428.0), (4762.0, -5427.8)]
            if block_id == "ks035_sued_wehlheiden" else
            [(5034.8, -5440.8), (5036.0, -5425.2), (5045.4, -5425.6), (5037.2, -5398.0),
             (5040.8, -5358.6), (5049.8, -5359.2), (5051.0, -5377.4)]
        )
        for lx_, lz_ in lamp_sites:
            if not _in_domain(domain, lx_, lz_, 1.5) or _has_asphalt_pad(scene, lx_, lz_, pad=0.7):
                continue
            if not _clear_of_polys(lx_, lz_, polys, pad=1.4):
                continue
            if any((lx_ - tx_) ** 2 + (lz_ - tz_) ** 2 < 2.0 ** 2 for tx_, tz_ in placed_trees):
                continue
            add_park_heritage_lamp(scene, lx_, lz_, height=4.4)

    # 6c. Cycle 3: Strict curb+sidewalk modules along flat SW/SE Wehlheiden corridors (0 road hits, 0 wavy)
    if block_id in ("ks035_sued_wehlheiden", "ks035_wehlheiden_ost"):
        added_sw, _ = add_strict_sidewalk_modules(scene, block_id, domain, gt, polys, placed_trees, max_mod=14, max_verts=720)
        print(f"  [SW] {block_id}: strict sidewalk modules={added_sw}", flush=True)

    # 7. (Curb ribbons omitted: add_sidewalk above already builds grounded sidewalks+curbs with zero wavy steps.)


def emit_rm_zebra_crosswalk(scene, ctr_xz, p0_xz, p1_xz, width=2.8):
    """Emit flush RM_ZebraWhiteDE bars across a verified FSB asphalt span (+0.018m above live road)."""
    x0, z0 = float(p0_xz[0]), float(p0_xz[1])
    x1, z1 = float(p1_xz[0]), float(p1_xz[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return False
    # Verify center and inner span lie on asphalt
    cx, cz = float(ctr_xz[0]), float(ctr_xz[1])
    if not scene.is_asphalt(cx, cz):
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w_u, gap_u = 0.46, 0.44
    margin_u = max(0.25, (L - 3.6) * 0.22)
    usable_u = max(1.6, L - 2.0 * margin_u)
    n_bars = max(3, min(7, int(usable_u / (bar_w_u + gap_u))))
    pitch_u = usable_u / n_bars

    def flat_quad(xa, za, xb, zb, xc, zc, xd, zd):
        pts_w = [(xa, za), (xb, zb), (xc, zc), (xd, zd)]
        l_pts = []
        for (wx, wz) in pts_w:
            ry = scene.road_y(wx, wz) if scene.is_asphalt(wx, wz) else scene.ground_y(wx, wz)
            l_pts.append(scene.to_local(wx, ry + 0.018, wz))
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_ZebraWhiteDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    for b in range(n_bars):
        u_c = margin_u + (b + 0.5) * pitch_u
        u_a = max(0.02, u_c - bar_w_u * 0.5)
        u_b = min(L - 0.02, u_c + bar_w_u * 0.5)
        v_a, v_b = -W * 0.5, W * 0.5
        um = 0.5 * (u_a + u_b)
        for ua_, ub_ in ((u_a, um), (um, u_b)):
            pa_x, pa_z = x0 + ux * ua_ + vx * v_a, z0 + uz * ua_ + vz * v_a
            pb_x, pb_z = x0 + ux * ua_ + vx * v_b, z0 + uz * ua_ + vz * v_b
            pc_x, pc_z = x0 + ux * ub_ + vx * v_b, z0 + uz * ub_ + vz * v_b
            pd_x, pd_z = x0 + ux * ub_ + vx * v_a, z0 + uz * ub_ + vz * v_a
            flat_quad(pa_x, pa_z, pb_x, pb_z, pc_x, pc_z, pd_x, pd_z)
    return True


def _sw_chunk_curb_ok(scene, v0, f0):
    """Verify newly added curb faces pass audit 1m-step (<0.04m) and curvature (<0.08 1/m)."""
    import numpy as np
    pool = []
    for fi in range(f0, len(scene.mesh.faces)):
        if scene.mesh.face_mats[fi] != "BordsteinGranitDE":
            continue
        pl = [scene.mesh.verts[vi] for vi in scene.mesh.faces[fi]]
        if len(pl) < 3:
            continue
        a, b, c = pl[0], pl[1], pl[2]
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx_ = u[1] * v[2] - u[2] * v[1]
        ny_ = u[2] * v[0] - u[0] * v[2]
        nz_ = u[0] * v[1] - u[1] * v[0]
        ln = math.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_)
        if ln < 1e-9 or nz_ / ln <= 0.78:
            continue
        wpts = [(q[0] + scene.anchor_x, q[2] + scene.anchor_y, -q[1] + scene.anchor_z) for q in pl]
        ys = [q[1] for q in wpts]
        if max(ys) - min(ys) > 0.45:
            continue
        pool.append((sum(q[0] for q in wpts) / len(wpts), sum(q[1] for q in wpts) / len(wpts),
                     sum(q[2] for q in wpts) / len(wpts)))
    if len(pool) < 4:
        return True
    arr = np.array([(q[0], q[2]) for q in pool])
    yv = np.array([q[1] for q in pool])
    xzc = arr - arr.mean(axis=0)
    cov = xzc.T @ xzc
    _vals, vecs = np.linalg.eigh(cov)
    axis = vecs[:, -1]
    uu = xzc @ axis
    u0 = float(uu.min())
    bins = {}
    for k in range(len(uu)):
        bins.setdefault(int(math.floor((uu[k] - u0) / 1.0)), []).append(yv[k])
    by = [float(np.median(bins[b])) for b in sorted(bins)]
    step_max = max((abs(by[k + 1] - by[k]) for k in range(len(by) - 1)), default=0.0)
    curv_max = max((2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0 for k in range(1, len(by) - 1)), default=0.0)
    return step_max <= 0.039 and curv_max <= 0.078


def add_strict_sidewalk_modules(scene, block_id, domain, gt, polys, placed_trees, max_mod=12, max_verts=720):
    """Place short straight, pre-verified curb+sidewalk modules along flat SW/SE Wehlheiden streets."""
    x0d, x1d, z0d, z1d = domain
    added = 0
    verts = 0

    def _clr(px, pz, pad=0.08):
        for ox in (-pad, 0.0, pad):
            for oz in (-pad, 0.0, pad):
                if scene.is_asphalt(px + ox, pz + oz):
                    return False
        return True

    def _bclr(px, pz, pad=0.25):
        for poly, p0, p1, q0, q1 in polys:
            if p0 - pad <= px <= p1 + pad and q0 - pad <= pz <= q1 + pad:
                if _point_in_poly(px, pz, poly):
                    return False
        return True

    for st in (gt["osm"].get("streets") or []):
        if added >= max_mod or verts >= max_verts:
            break
        hw = (st.get("highway") or "").lower()
        if hw in ("footway", "path", "steps", "cycleway", "track", "pedestrian", "bridleway"):
            continue
        geom = st.get("geometry_world") or []
        for i in range(len(geom) - 1):
            if added >= max_mod or verts >= max_verts:
                break
            a = (float(geom[i][0]), float(geom[i][1]))
            b = (float(geom[i + 1][0]), float(geom[i + 1][1]))
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if not (x0d + 4.0 <= mx <= x1d - 4.0 and z0d + 4.0 <= mz <= z1d - 4.0):
                continue
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            if L < 10.0:
                continue
            tx, tz = dx / L, dz / L
            for side in (1, -1):
                if added >= max_mod or verts >= max_verts:
                    break
                nx, nz = -tz * side, tx * side
                best_d = None
                for d in [2.0 + 0.2 * k for k in range(28)]:
                    ok = True
                    for k in range(7):
                        t = 0.05 + 0.9 * k / 6.0
                        x_, z_ = a[0] + dx * t, a[1] + dz * t
                        qx, qz = x_ + nx * d, z_ + nz * d
                        ox_, oz_ = x_ + nx * (d + 1.75), z_ + nz * (d + 1.75)
                        if not (x0d + 2.2 < qx < x1d - 2.2 and z0d + 2.2 < qz < z1d - 2.2
                                and x0d + 2.2 < ox_ < x1d - 2.2 and z0d + 2.2 < oz_ < z1d - 2.2):
                            ok = False
                            break
                        if not _clr(qx, qz) or not _clr(ox_, oz_) or not _bclr(qx, qz) or not _bclr(ox_, oz_):
                            ok = False
                            break
                    if ok:
                        best_d = d
                        break
                if best_d is None:
                    continue
                nmod = int((L - 4.0) // 4.75)
                if nmod < 1:
                    continue
                n_pass = 0
                for mi in range(nmod):
                    if added >= max_mod or verts >= max_verts:
                        break
                    t0 = 2.0 + mi * 4.75
                    a2 = (a[0] + tx * t0, a[1] + tz * t0)
                    b2 = (a[0] + tx * (t0 + 4.3), a[1] + tz * (t0 + 4.3))
                    near_tree = False
                    for frac in (0.0, 0.5, 1.0):
                        px = a2[0] + (b2[0] - a2[0]) * frac
                        pz = a2[1] + (b2[1] - a2[1]) * frac
                        for toff in (0.0, 0.85, 1.70):
                            sx = px + nx * (best_d + toff)
                            sz = pz + nz * (best_d + toff)
                            if any((tx_ - sx) ** 2 + (tz_ - sz) ** 2 < 1.8 ** 2 for tx_, tz_ in placed_trees):
                                near_tree = True
                                break
                        if near_tree:
                            break
                    if near_tree:
                        continue
                    for nsub in (2, 4):
                        edge = [(a2[0] + (b2[0] - a2[0]) * k / nsub + nx * best_d,
                                 a2[1] + (b2[1] - a2[1]) * k / nsub + nz * best_d) for k in range(nsub + 1)]
                        v0 = len(scene.mesh.verts)
                        f0 = len(scene.mesh.faces)
                        try:
                            scene.add_sidewalk(edge, side=side, width=1.60, curb_h=0.12,
                                               paver="granite_de", sett_gutter=0.0, curb_style="granite_de", guard_asphalt=False)
                            cp = scene.curb_profiles[-1]
                            ok_c = float(cp.get("max_curv", 0.0)) <= 0.014
                            ok_a = not any(scene.is_asphalt(float(x_), float(z_)) for x_, z_ in cp["pts_xz"])
                            bad = 0
                            for ii in range(v0, len(scene.mesh.verts)):
                                lx, ly, lz = scene.mesh.verts[ii]
                                wx = scene.anchor_x + lx
                                wz = scene.anchor_z - ly
                                wy = scene.anchor_y + lz
                                if scene.is_asphalt(wx, wz):
                                    ry = scene.road_y(wx, wz)
                                    if -0.35 <= wy - ry < 5.2:
                                        bad += 1
                                        break
                            if ok_a and bad == 0 and ok_c and _sw_chunk_curb_ok(scene, v0, f0):
                                nv = len(scene.mesh.verts) - v0
                                if not hasattr(scene, "_c3_sw_verts"):
                                    scene._c3_sw_verts = []
                                scene._c3_sw_verts.extend(range(v0, len(scene.mesh.verts)))
                                added += 1
                                verts += nv
                                n_pass += 1
                                break
                        except Exception:
                            pass
                        del scene.mesh.faces[f0:]
                        del scene.mesh.face_mats[f0:]
                        del scene.mesh.face_uvs[f0:]
                        del scene.mesh.face_smooth[f0:]
                        del scene.mesh.verts[v0:]
                        if scene.curb_profiles:
                            scene.curb_profiles.pop()
                if n_pass > 0:
                    break
            if added >= max_mod or verts >= max_verts:
                break
    return added, verts


def add_bespoke_hero_details(scene, block_id, cfg, gt, placed_trees):
    domain = cfg["domain"]
    polys = []
    for b in gt["buildings"]:
        p = b.get("polygon_world") or []
        if len(p) >= 3:
            xs = [float(q[0]) for q in p]
            zs = [float(q[1]) for q in p]
            polys.append((p, min(xs), max(xs), min(zs), max(zs)))

    if block_id == "ks035_garten_hero":
        # 1) Main elongated glasshouse range (idx 122, 2501 m2; pulled 0.5m north clear of FSB garden track at z=-5191.8)
        add_glasshouse(scene, [(4800.4, -5191.15), (4894.9, -5190.75), (4894.9, -5163.8), (4800.4, -5163.5)],
                       height_m=4.6, ridge_h=2.2, wall_h=1.20, kind="range", seed=1)
        # 2) Kakteenschauhaus (4903.2, -5114.7, 317 m2)
        add_glasshouse(scene, [(4891.4, -5108.2), (4914.6, -5108.2), (4914.6, -5122.1), (4891.4, -5122.1)],
                       height_m=4.35, ridge_h=2.05, wall_h=1.25, kind="kaktus", seed=2)
        # 3) Row of 6 narrow pitched-roof pavilions (OSM way/1204576828..833, x 4750..4817, z -5204)
        for pi, (px0, px1) in enumerate([
            (4750.2, 4759.0), (4760.5, 4769.2), (4771.0, 4779.8),
            (4781.4, 4790.1), (4798.8, 4807.4), (4808.7, 4817.4),
        ]):
            add_glasshouse(scene, [(px0, -5215.5), (px1, -5215.5), (px1, -5192.8), (px0, -5192.8)],
                           height_m=4.1, ridge_h=2.0, wall_h=1.10, kind="pavilion", seed=10 + pi)
        # 4) Service greenhouse (Building_DEHE061800010j4J; north edge pulled 0.6m south clear of FSB track at z=-5220.4)
        add_glasshouse(scene, [(4758.1, -5238.7), (4817.7, -5238.7), (4817.7, -5221.2), (4758.1, -5221.2)],
                       height_m=3.8, ridge_h=1.8, wall_h=1.05, kind="service", seed=20)
        # 5) Small teaching greenhouse (Building_DEHE061800010j4y, 4880.8, -5090.6)
        add_glasshouse(scene, [(4878.4, -5096.6), (4882.9, -5096.6), (4882.9, -5083.3), (4878.4, -5083.3)],
                       height_m=3.2, ridge_h=1.4, wall_h=1.0, kind="teaching", seed=21)
        # 6) Formal parterre beds, Seerosenbecken pond & specimen trees
        add_formal_garden_beds(scene, domain, polys, placed_trees)
        # 6b) Cycle 3: Historic potting house, gravel walkways, botanical label plaques & specimen beds
        add_potting_house(scene, 4825.5, -5124.2, 4833.0, -5119.4)
        add_gravel_path(scene, [(4827.6, -5144.8), (4827.6, -5137.0), (4828.2, -5130.0), (4829.0, -5125.0)], hw=1.05)
        add_gravel_path(scene, [(4798.4, -5144.8), (4798.6, -5136.0), (4798.8, -5127.0), (4798.2, -5120.0), (4794.0, -5116.5)], hw=0.95)
        add_gravel_path(scene, [(4795.0, -5152.2), (4786.5, -5153.2), (4777.0, -5155.8), (4767.0, -5160.2), (4757.0, -5164.2), (4748.5, -5167.2)], hw=0.95)
        add_gravel_path(scene, [(4894.2, -5144.2), (4887.0, -5137.8), (4885.0, -5128.5), (4885.2, -5119.0), (4886.8, -5110.5), (4890.5, -5104.5), (4896.0, -5103.8), (4903.0, -5104.2), (4904.0, -5106.5)], hw=0.90)
        # Cycle 13: seasonal floral accent beds & stone-edged planters flanking the Kakteenschauhaus approach & porch
        def _accent_bed(bx0_, bx1_, bz0_, bz1_, main_mat, acc_mat, kerb=True):
            cx_a, cz_a = 0.5 * (bx0_ + bx1_), 0.5 * (bz0_ + bz1_)
            if not _in_domain(domain, cx_a, cz_a, 1.0):
                return
            if _has_asphalt_pad(scene, cx_a, cz_a, pad=0.5):
                return
            if not _clear_of_polys(cx_a, cz_a, polys, pad=1.0):
                return
            gy_a = scene.ground_y(cx_a, cz_a)
            # low boxwood surround + soil + domed two-tone blossom cushions
            add_world_box(scene, bx0_, gy_a - 0.4, bz0_, bx1_, gy_a + 0.20, bz1_, "BoxwoodTrimDE")
            add_world_box(scene, bx0_ + 0.16, gy_a - 0.4, bz0_ + 0.16, bx1_ - 0.16, gy_a + 0.26, bz1_ - 0.16, "GardenBedSoilDE")
            add_world_box(scene, bx0_ + 0.24, gy_a + 0.24, bz0_ + 0.24, bx1_ - 0.24, gy_a + 0.46, bz1_ - 0.24, main_mat)
            hx_, hz_ = 0.5 * (bx1_ - bx0_) * 0.42, 0.5 * (bz1_ - bz0_) * 0.42
            add_world_box(scene, cx_a - hx_, gy_a + 0.44, cz_a - hz_, cx_a + hx_, gy_a + 0.60, cz_a + hz_, acc_mat)
            if kerb:
                for (kx0, kx1, kz0, kz1) in ((bx0_ - 0.12, bx1_ + 0.12, bz0_ - 0.12, bz0_), (bx0_ - 0.12, bx1_ + 0.12, bz1_, bz1_ + 0.12),
                                             (bx0_ - 0.12, bx0_, bz0_, bz1_), (bx1_, bx1_ + 0.12, bz0_, bz1_)):
                    add_world_box(scene, kx0, gy_a - 0.40, kz0, kx1, gy_a + 0.24, kz1, "SandstoneBuffDE")
        # Cycladic seasonal flower borders flanking the Kakteenschauhaus entrance porch (N), rear wall (S) & gravel approach
        for (bx0_, bx1_, bz0_, bz1_, mmat, amat) in [
            (4896.0, 4899.2, -5107.2, -5106.3, "FloralBedGoldDE", "FloralBedPurpleDE"),
            (4906.8, 4910.0, -5107.2, -5106.3, "FloralBedCrimsonDE", "FloralBedPinkDE"),
            (4895.5, 4899.5, -5123.5, -5122.4, "FloralBedPurpleDE", "FloralBedGoldDE"),
            (4906.5, 4910.5, -5123.5, -5122.4, "FloralBedPinkDE", "FloralBedWhiteDE"),
            (4888.0, 4891.5, -5138.5, -5136.8, "FloralBedGoldDE", "FloralBedCrimsonDE"),
            (4883.2, 4884.8, -5141.0, -5138.2, "FloralBedCrimsonDE", "FloralBedWhiteDE"),
        ]:
            _accent_bed(bx0_, bx1_, bz0_, bz1_, mmat, amat)
        # Stone-rimmed terracotta urn planters with seasonal blooms flanking the Kakteenschauhaus approach
        for (ax_p, az_p, bmat) in ((4894.6, -5105.4, "FloralBedGoldDE"), (4911.4, -5105.4, "FloralBedCrimsonDE")):
            if _in_domain(domain, ax_p, az_p, 1.0) and not _has_asphalt_pad(scene, ax_p, az_p, pad=0.5) and _clear_of_polys(ax_p, az_p, polys, pad=1.2):
                gyp = scene.ground_y(ax_p, az_p)
                add_world_cyl(scene, ax_p, az_p, gyp - 0.30, gyp + 0.52, 0.42, "SandstoneBuffDE", segs=8, cap_top=True)
                add_world_cyl(scene, ax_p, az_p, gyp + 0.50, gyp + 0.56, 0.36, "GardenBedSoilDE", segs=8, cap_top=True)
                add_tapered_cyl_local(scene, ax_p, az_p, gyp + 0.54, gyp + 0.80, 0.34, 0.26, "BoxwoodTrimDE", segs=8, smooth=True)
                add_tapered_cyl_local(scene, ax_p, az_p, gyp + 0.78, gyp + 0.98, 0.27, 0.12, bmat, segs=8, smooth=True)
        for pl_x, pl_z, pl_yaw in [
            (4796.2, -5154.2, 0.0), (4815.2, -5154.2, 0.0), (4835.2, -5154.2, 0.0),
            (4855.2, -5154.2, 0.0), (4875.2, -5154.2, 0.0), (4894.0, -5154.2, 0.0),
            (4832.0, -5126.2, 0.35), (4887.2, -5125.0, -0.45),
        ]:
            add_garden_label_plaque(scene, pl_x, pl_z, pl_yaw)
        # 7) Greenhouse compact path curbs/hedges (kept short 10-12m to save triangle budget)
        for seg in [
            [(4802.0, -5161.0), (4814.0, -5161.0)],
            [(4824.0, -5161.0), (4836.0, -5161.0)],
            [(4755.0, -5190.5), (4767.0, -5190.5)],
        ]:
            safe_hedge(scene, domain, polys, seg, height=0.70, width=0.60, seed=43)
        # Cycle 12: Botanischer Garten entrance signage boards (textured green timber posts + framed header boards)
        sign_g_key = scene.mat_bank.make_shop_sign_tex("BOTANISCHER GARTEN KASSEL", bg_rgb=(22, 66, 44), fg_rgb=(246, 244, 232))
        for (gx_s, gz_s, gyaw_s) in ((4896.6, -5102.6, 205.0), (4791.6, -5149.0, 100.0)):
            if not _in_domain(domain, gx_s, gz_s, 1.5):
                continue
            if _has_asphalt_pad(scene, gx_s, gz_s, pad=0.7):
                continue
            if not _clear_of_polys(gx_s, gz_s, polys, pad=1.4):
                continue
            gy_sg = scene.ground_y(gx_s, gz_s)
            yaw_s = math.radians(gyaw_s)
            ca_s, sa_s = math.cos(yaw_s), math.sin(yaw_s)
            # two deep-grounded timber posts (buried -0.8m)
            for off_s in (-1.05, 1.05):
                px_s = gx_s + ca_s * off_s
                pz_s = gz_s + sa_s * off_s
                add_world_box(scene, px_s - 0.075, gy_sg - 0.8, pz_s - 0.075, px_s + 0.075, gy_sg + 2.32, pz_s + 0.075, "WindowBoxWoodDE")
                add_world_box(scene, px_s - 0.115, gy_sg + 2.30, pz_s - 0.115, px_s + 0.115, gy_sg + 2.40, pz_s + 0.115, "DarkMetalFrameDE")
            # sign board frame & textured face (facing perpendicular to post line)
            nx_s, nz_s = -sa_s, ca_s
            bx0_s = gx_s - ca_s * 1.10
            bz0_s = gz_s - sa_s * 1.10
            bx1_s = gx_s + ca_s * 1.10
            bz1_s = gz_s + sa_s * 1.10
            yb0_s, yb1_s = gy_sg + 1.72, gy_sg + 2.24
            fr_sg = _face_frame((bx0_s, bz0_s), (bx1_s, bz1_s), yb0_s, yb1_s)
            # pick frame direction so normal faces the requested side (+n)
            _emit_face_quad(scene, fr_sg, 0.0, 2.20, yb0_s, yb1_s, 0.045, sign_g_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            _emit_face_quad(scene, fr_sg, 0.0, 2.20, yb0_s, yb1_s, -0.045, "WindowBoxWoodDE", uv_rect=(0.0, 0.0, 1.0, 1.0))
            # dark metal top/bottom trim bars
            for yb_tr in (yb0_s - 0.05, yb1_s):
                p0t = (bx0_s - nx_s * 0.03, yb_tr, bz0_s - nz_s * 0.03)
                p1t = (bx1_s - nx_s * 0.03, yb_tr, bz1_s - nz_s * 0.03)
                p2t = (bx1_s + nx_s * 0.07, yb_tr, bz1_s + nz_s * 0.07)
                p3t = (bx0_s + nx_s * 0.07, yb_tr, bz0_s + nz_s * 0.07)
                emit_quad_w(scene, [p0t, p1t, p2t, p3t], "DarkMetalFrameDE", force_up=(yb_tr > yb0_s))
        # Cycle 4: Sectional steel garage doors on the long service garage court (Building_DEHE06180000tp0N, x 4861..4899.2, z -5296.5..-5287.4)
        gy_gc = scene.ground_y(4880.0, -5296.5)
        n_doors = 9
        for di in range(n_doors):
            dx0 = 4862.4 + di * 4.05
            dx1 = dx0 + 3.10
            # Flush sectional steel garage door panel with horizontal slat ribs + concrete lintel
            add_world_box(scene, dx0, gy_gc + 0.12, -5296.62, dx1, gy_gc + 2.38, -5296.45, "GarageDoorPanelDE")
            for slat_y in (gy_gc + 0.62, gy_gc + 1.12, gy_gc + 1.62, gy_gc + 2.12):
                add_world_box(scene, dx0 + 0.04, slat_y, -5296.66, dx1 - 0.04, slat_y + 0.06, -5296.58, "DarkMetalFrameDE")
            add_world_box(scene, dx0 - 0.14, gy_gc + 2.38, -5296.72, dx1 + 0.14, gy_gc + 2.58, -5296.42, "concrete_conc")

    elif block_id == "ks035_schloss_hero":
        # Cycle 5: bespoke NE 2489m2 commercial hall (ear-clipped concave roof, ribbon glazing, loading bays, signage, solar array)
        add_ne_hall(scene)
        # Bespoke Schloss Schoenfeld + Schlossbrunnen + park forecourt
        add_schloss_schoenfeld(scene, block_id)
        add_schlossbrunnen(scene, 4981.9, -5095.5)
        add_schloss_park_forecourt(scene, domain, polys, placed_trees)

    elif block_id == "ks035_auefeld_seebuehne":
        # Bespoke Seebuehne Park Schoenfeld open-air lakeside stage + lakeside viewing deck & reed fringe (NO opaque water!) + Auefeld footpaths & Klangpfad
        add_seebuehne(scene)
        add_lakeside_reeds_and_auefeld(scene, domain, polys)
        # Park benches along dry Auefeld promenade & clang trail (Cycle 5: relocated off COVER_WATER cells!)
        for bx_, bz_, yaw_ in [
            (5038.0, -4947.5, 180.0), (5014.0, -4954.5, 180.0),
            (4990.0, -4992.0, 135.0), (4958.0, -4952.0, 90.0),
            (4914.0, -4996.0, 0.0), (4976.0, -4965.0, 90.0),
            (5008.0, -4936.0, 45.0), (5015.6, -4934.0, 180.0),
        ]:
            safe_prop(scene, domain, polys, bx_, bz_, furniture_de.add_german_park_bench, yaw=yaw_, length=1.8)
        # Allotment garden low hedges near Vereinshaus (5075.9, -4869.6) -- short segments
        for seg in [
            [(5062.0, -4874.0), (5074.0, -4868.0)],
            [(5080.0, -4872.0), (5090.0, -4866.0)],
        ]:
            safe_hedge(scene, domain, polys, seg, height=1.05, width=0.75, seed=77)


def _install_blend_glazing_mats(scene):
    """Cycle 5: create translucent BLEND botanical glass so interior palm silhouettes & dark-green core read through glazing."""
    if "GlasshouseGlazingDE" not in getattr(scene.mesh, "face_mats", []):
        return
    for mname, rgb, alpha, rough, metal, spec_v in (
        ("GlasshouseGlazingDE", (0.14, 0.39, 0.42), 0.48, 0.14, 0.16, 0.62),
        ("GlasshouseRoofGlassDE", (0.25, 0.48, 0.54), 0.56, 0.12, 0.18, 0.68),
    ):
        if mname in bpy.data.materials:
            continue
        mat = bpy.data.materials.new(name=mname)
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
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = float(rough)
        bsdf.inputs["Metallic"].default_value = float(metal)
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = float(spec_v)
        bsdf.inputs["Alpha"].default_value = float(alpha)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def export_scene(scene, out_glb, max_mib=2.15):
    """Flush facades, decimate buildings while protecting props/curbs/hedges, export & compact."""
    for bld in scene.building_records:
        bld.flush_faces()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    _install_blend_glazing_mats(scene)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    tris_est = scene.mesh.triangle_count()
    print(f"  [build] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {tris_est} tris", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if tris_est > 24000:
        mod = obj.modifiers.new(name="BudgetDecimate", type="DECIMATE")
        # Protect only compact street props (NEVER huge hedge foliage / building components!)
        # Cycle 6: protect compact props + new palace/fountain custom materials (avoid broad shared mats that bloat size)
        protect_prefixes = (
            "FurnDE_Timber", "FurnDE_AnthraciteSteel", "FurnDE_PostYellow", "FurnDE_WhiteReflective", "FurnDE_RedReflective", "SignBackDE", "BordsteinGranitDE",
            "RedSteelDE", "BronzeStatueDE",
            "VerdigrisBronze", "ParkLampGlassDE", "ParkIronGreenDE",
            "WayfindSignDE", "ShopSign_", "SolarPanelDE", "GarageDoorPanelDE",
            "GlasshouseFoliage", "GlasshousePalmTrunkDE", "GlasshouseInteriorGreenDE",
            "GlasshouseGlazingDE", "GlasshouseRoofGlassDE",
            "MeadowGrassDE", "MeadowBlueDE", "WaterJetDE", "StageTimberDE", "LilyPadGreenDE",
            "PorticoCreamDE", "StoneUrnDE", "SchlossWhitePlasterDE", "SchlossFrameWhiteDE", "SchlossShutterSageDE", "GlasshouseHeroMullionDE",
            "FountainBuffStoneDE", "FountainBuffDarkDE", "FountainBuffRimDE", "FountainRingGraniteDE",
            "PedimentTympanumDE",
            "RoseBorderPinkDE", "RoseBorderWhiteDE",
            "PorticoSoffitDE", "SchlossForecourtJointDE", "PlanterStoneDE", "PlanterSoilDE", "PlanterShrubDE",
            "RoseFoliageDE", "ResidentialPlinthGreyDE", "AwningCanvasGreenDE", "AwningCanvasRedDE", "AwningCanvasBlueDE",
            "WindowBoxWoodDE", "GlasshouseTrussDE", "WalkwayTileDE", "FlatRoofGravelDE", "FlatRoofGravelAltDE",
            "RoofSkylightDE", "RoofVentMetalDE",
        )
        mesh = obj.data
        verts = mesh.vertices
        mat_names = [m.name if m else "" for m in mesh.materials]
        protect_verts = set()
        for poly in mesh.polygons:
            mn = mat_names[poly.material_index] if 0 <= poly.material_index < len(mat_names) else ""
            is_prop_mat = any(mn.startswith(p) or p in mn for p in protect_prefixes)
            if is_prop_mat:
                protect_verts.update(poly.vertices)
        c3_sw = getattr(scene, "_c3_sw_verts", None)
        if c3_sw:
            # MeshAccumulator keeps one vertex per face corner; Blender mesh from_pydata keeps 1:1 order before triangulation/decimal
            # Protect newly added strict sidewalk+curb vertices by rounding-match world coords
            sw_set = set(c3_sw)
            n_raw = min(len(mesh.vertices), len(scene.mesh.verts))
            if n_raw == len(mesh.vertices):
                protect_verts.update(i for i in sw_set if i < n_raw)
        total_v = len(mesh.vertices)
        # Ensure ratio leaves ample unprotected headroom so buildings NEVER collapse!
        target_ratio = min(0.88, max(0.10, 18500.0 / max(1.0, tris_est)))
        min_safe_ratio = min(0.90, (len(protect_verts) * 1.6 + 3600.0) / max(1.0, float(total_v)))
        mod.ratio = max(target_ratio, min_safe_ratio)
        mod.use_collapse_triangulate = True
        if protect_verts and len(protect_verts) < total_v * 0.35:
            vg = obj.vertex_groups.new(name="ProtectProps")
            vg.add(sorted(protect_verts), 1.0, 'REPLACE')
            mod.vertex_group = "ProtectProps"
            mod.invert_vertex_group = True
            mod.vertex_group_factor = 10.0
            print(f"  [build] protecting {len(protect_verts)}/{total_v} prop verts, ratio={mod.ratio:.3f}", flush=True)
        else:
            print(f"  [build] ratio={mod.ratio:.3f} (no prop protection)", flush=True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        print(f"  [build] decimated {tris_est} -> {len(obj.data.polygons)} polys", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((78, 448), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print(f"  [build] compacted {os.path.basename(out_glb)}: {f / 1048576.0:.3f} MiB (jq={jq}, side={max_op})", flush=True)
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


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    buildings = gt["buildings"]

    # Filter out tiny outbuildings, keep named & greenhouse hero buildings
    kept = []
    ordered = sorted(buildings, key=lambda b: (-(b.get("area_m2") or 0.0), -(b.get("height_m") or 0.0)))
    for b in ordered:
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (SECTOR_BBOX[0] + 0.2 <= cx <= SECTOR_BBOX[1] - 0.2 and SECTOR_BBOX[2] + 0.2 <= cz <= SECTOR_BBOX[3] - 0.2):
            continue
        btype = (b.get("building_type") or "").lower()
        area = float(b.get("area_m2") or 0.0)
        if btype in ("greenhouse", "roof", "garage", "garages", "carport", "shed", "hut", "transformers", "substation") and area < 120.0:
            continue
        if area < 34.0 and float(b.get("height_m") or 0.0) < 5.0 and not b.get("name"):
            continue
        if any(math.hypot(cx - k["cx"], cz - k["cz"]) < 8.0 for k in kept):
            continue
        # Skip Schloss (bespoke), greenhouses (bespoke), and Seebuehne polygon if present as building
        if b["id"] == "way/131543130":
            continue
        if btype == "greenhouse":
            continue
        kept.append(b)

    assigned = {k: [] for k in BLOCKS}
    for b in kept:
        cx, cz = float(b["cx"]), float(b["cz"])
        if cx < 4955.0:
            if cz < -5330.0:
                key = "ks035_sued_wehlheiden"
            elif cz < -5000.0:
                key = "ks035_garten_hero"
            else:
                # Very few / zero buildings in west Auefeld; keep inside garten if any
                key = "ks035_garten_hero"
        else:
            if cz < -5290.0:
                key = "ks035_wehlheiden_ost"
            elif cz < -4980.0:
                key = "ks035_schloss_hero"
            else:
                key = "ks035_auefeld_seebuehne"
        assigned[key].append(b)

    print(f"[KS-035] GT={len(buildings)} kept={len(kept)} "
          f"blocks={ {k: len(v) for k, v in assigned.items()} }", flush=True)

    specs = []
    summary = {}
    all_placed_trees = []
    for key, cfg in BLOCKS.items():
        scene = MapScene(name=key, tiles=TILES, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        register_extra_mats(scene, block_id=key)
        domain = cfg["domain"]

        blist = [b for b in assigned[key]
                 if domain[0] <= float(b["cx"]) <= domain[1] and domain[2] <= float(b["cz"]) <= domain[3]]

        added = 0
        for idx, b in enumerate(blist):
            bh = build_lod2_building(scene, b, idx, key, domain=domain)
            if bh is not None:
                added += 1
        for bld_rec in scene.building_records:
            bld_rec.flush_faces()
        n_bld_verts = len(scene.mesh.verts)

        placed_trees = all_placed_trees
        add_streetscape_and_props(scene, key, cfg, gt, placed_trees)
        add_bespoke_hero_details(scene, key, cfg, gt, placed_trees)

        glb_path = os.path.join(LANDMARK_OUT, f"{key}.glb")
        manifest_path = os.path.join(EXPORTS_DIR, f"{key}_manifest.json")
        ok, rep = export_scene(scene, glb_path, max_mib=2.15)
        size_mib = rep.get("size_mib", os.path.getsize(glb_path) / (1024 * 1024))
        print(f"[{key}] ok={ok} size={size_mib:.2f} MiB blds={added}/{len(blist)} "
              f"trees={len(rep.get('tree_instances', []))} road_hits={len(rep.get('road_hits', []))} "
              f"errs={rep.get('errors', [])[:3]}", flush=True)
        try:
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(rep, f, indent=2)
        except Exception:
            pass

        specs.append({
            "scene": scene,
            "id": key,
            "name": cfg["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": cfg["masks"],
        })
        summary[key] = {
            "ok": ok, "size_mib": round(float(size_mib), 3),
            "buildings_added": added, "buildings_total": len(blist),
            "trees": len(rep.get("tree_instances", [])),
            "collision_boxes": len(rep.get("collision_boxes", [])),
        }

    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=gt["sector"].get("existing_landmark_ids") or [])
    print(f"[REGISTER] keys={list(reg.keys())} n={reg.get('num_entries', reg.get('entries', '?'))}", flush=True)
    with open(os.path.join(EXPORTS_DIR, "build_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"blocks": summary, "register": {k: v for k, v in reg.items() if k != "entries"}}, f, indent=2)


if __name__ == "__main__":
    main()
