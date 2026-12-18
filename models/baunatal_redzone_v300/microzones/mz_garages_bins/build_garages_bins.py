#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_garages_bins.py -- Blender builder for Baunatal Red-Zone German
Fertiggaragen rows (GarageDoorSteelDE), Muelltonnenboxen (4-color German
waste-bin slatted enclosures), and Fahrrad-Anlehnbuegel (galvanized bicycle
hoops) deployed across Z1, Z2, Z3, Z4, Z6, Z7.

Landmarks ID: bz_redzone_garages_bins_de
Output GLB  : models/baunatal_redzone_v300/microzones/mz_garages_bins/exports/bz_redzone_garages_bins_de.glb

Strictly ASCII/English identifiers and zero Cyrillic.
Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_garages_bins/build_garages_bins.py
"""

import json
import math
import os
import struct
import sys
import time

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
CROSS_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSS_DIR, REDZONE_DIR, V300_DIR):
    sys.path.insert(0, _p)

import redzone_common as rc
import fsb_exact as fx

LID = "bz_redzone_garages_bins_de"
ANCHOR_X, ANCHOR_Z = 389.25, -222.55
RADIUS = 2500.0

PLAN_JSON = os.path.join(BASE_DIR, "garages_bins_plan.json")
TEX_DIR = os.path.join(BASE_DIR, "textures")
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "garages_bins_manifest.json")

FOOTING_DEPTH = 0.95
UP = (0.0, 1.0, 0.0)


def wdir(dx, dz_up):
    """World (east, up/south, north) -> Blender local direction (x, y_north, z_up).
    Here dx=east, dz_up=south/z-world? Our convention: world tuple is (wx, wy_up, wz_south).
    Blender local = (wx, -wz_south, wy_up)."""
    return (dx, -dz_up, 0.0)


class MeshAcc:
    def __init__(self, ax, ay, az):
        self.ax = float(ax)
        self.ay = float(ay)
        self.az = float(az)
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = []
        self.face_smooth = []
        self.stats = {"verts": 0, "tris": 0}

    def w2l(self, wx, wy, wz):
        return (float(wx) - self.ax, -(float(wz) - self.az), float(wy) - self.ay)

    def add_face_w(self, pts_w, mat_name, uvs=None, smooth=False):
        idxs = []
        for p in pts_w:
            idxs.append(len(self.verts))
            self.verts.append(self.w2l(*p))
        self.faces.append(tuple(idxs))
        self.face_mats.append(str(mat_name))
        if uvs is None:
            uvs = [(0.0, 0.0)] * len(pts_w)
        self.face_uvs.append(tuple((float(u), float(v)) for u, v in uvs))
        self.face_smooth.append(bool(smooth))
        self.stats["verts"] += len(pts_w)
        self.stats["tris"] += max(1, len(pts_w) - 2)

    def add_quad_dir(self, p0, p1, p2, p3, normal_hint_w, mat_name, uvs=None, smooth=False):
        lp = [self.w2l(*pp) for pp in (p0, p1, p2, p3)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
        if uvs is None:
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        if dot >= 0.0:
            self.add_face_w([p0, p1, p2, p3], mat_name, uvs, smooth=smooth)
        else:
            self.add_face_w([p0, p3, p2, p1], mat_name, list(reversed(uvs)), smooth=smooth)

    def add_tri_dir(self, p0, p1, p2, normal_hint_w, mat_name, uvs=None, smooth=False):
        lp = [self.w2l(*pp) for pp in (p0, p1, p2)]
        lh = (normal_hint_w[0], -normal_hint_w[2], normal_hint_w[1])
        le1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        le2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
        cx = le1[1] * le2[2] - le1[2] * le2[1]
        cy = le1[2] * le2[0] - le1[0] * le2[2]
        cz = le1[0] * le2[1] - le1[1] * le2[0]
        dot = cx * lh[0] + cy * lh[1] + cz * lh[2]
        if uvs is None:
            uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
        if dot >= 0.0:
            self.add_face_w([p0, p1, p2], mat_name, uvs, smooth=smooth)
        else:
            self.add_face_w([p0, p2, p1], mat_name, list(reversed(uvs)), smooth=smooth)


def emit_box(mb, center_w, bx, by, bz, hx, hy, hz, mat_name, uv_scale=1.0, skip_faces=()):
    """Emit oriented box centered at center_w (wx,wy_up,wz) with orthonormal basis
    bx, by, bz in world (wx,wy,wz) coords (right-handed in Blender local frame).
    Note: bx/by/bz here are given in world (dx, dy_up, dz_south) coordinates."""
    cx, cy, cz = center_w
    ex = (bx[0] * hx, bx[1] * hx, bx[2] * hx)
    ey = (by[0] * hy, by[1] * hy, by[2] * hy)
    ez = (bz[0] * hz, bz[1] * hz, bz[2] * hz)

    def P(sx, sy, sz):
        return (
            cx + sx * ex[0] + sy * ey[0] + sz * ez[0],
            cy + sx * ex[1] + sy * ey[1] + sz * ez[1],
            cz + sx * ex[2] + sy * ey[2] + sz * ez[2],
        )

    faces = [
        ("px", P(1, -1, -1), P(1, 1, -1), P(1, 1, 1), P(1, -1, 1), bx),
        ("nx", P(-1, -1, -1), P(-1, 1, -1), P(-1, 1, 1), P(-1, -1, 1), (-bx[0], -bx[1], -bx[2])),
        ("py", P(-1, 1, -1), P(1, 1, -1), P(1, 1, 1), P(-1, 1, 1), by),
        ("ny", P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1), (-by[0], -by[1], -by[2])),
        ("pz", P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), bz),
        ("nz", P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1), (-bz[0], -bz[1], -bz[2])),
    ]
    u = uv_scale
    for key, p0, p1, p2, p3, nh in faces:
        if key in skip_faces:
            continue
        mb.add_quad_dir(p0, p1, p2, p3, nh, mat_name,
                        [(0.0, 0.0), (u, 0.0), (u, u), (0.0, u)])


def emit_tube(mb, p0_w, p1_w, radius, mat_name, segs=6, uv_scale=1.0, cap_ends=False):
    """Emit a 3D tube between two world points (wx, wy_up, wz_south)."""
    dx = p1_w[0] - p0_w[0]
    dy = p1_w[1] - p0_w[1]
    dz = p1_w[2] - p0_w[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-5:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    # pick reference axis not parallel to tube
    if abs(uy) < 0.9:
        ax, ay, az = 0.0, 1.0, 0.0
    else:
        ax, ay, az = 1.0, 0.0, 0.0
    # side1 = cross(u, ref)
    s1x = uy * az - uz * ay
    s1y = uz * ax - ux * az
    s1z = ux * ay - uy * ax
    s1l = math.sqrt(s1x * s1x + s1y * s1y + s1z * s1z) or 1.0
    s1x /= s1l; s1y /= s1l; s1z /= s1l
    # side2 = cross(u, s1)
    s2x = uy * s1z - uz * s1y
    s2y = uz * s1x - ux * s1z
    s2z = ux * s1y - uy * s1x

    def ring(pt, k):
        ang = 2.0 * math.pi * k / segs
        ca, sa = math.cos(ang), math.sin(ang)
        return (
            pt[0] + radius * (ca * s1x + sa * s2x),
            pt[1] + radius * (ca * s1y + sa * s2y),
            pt[2] + radius * (ca * s1z + sa * s2z),
        )

    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        nx = math.cos(am) * s1x + math.sin(am) * s2x
        ny = math.cos(am) * s1y + math.sin(am) * s2y
        nz = math.cos(am) * s1z + math.sin(am) * s2z
        q0 = ring(p0_w, k)
        q1 = ring(p0_w, (k + 1) % segs)
        q2 = ring(p1_w, (k + 1) % segs)
        q3 = ring(p1_w, k)
        mb.add_quad_dir(q0, q1, q2, q3, (nx, ny, nz), mat_name,
                        [(k / segs, 0.0), ((k + 1) / segs, 0.0), ((k + 1) / segs, L * uv_scale), (k / segs, L * uv_scale)],
                        smooth=True)
    if cap_ends:
        for pt, nrm in ((p0_w, (-ux, -uy, -uz)), (p1_w, (ux, uy, uz))):
            for k in range(segs):
                q0 = pt
                q1 = ring(pt, k)
                q2 = ring(pt, (k + 1) % segs)
                mb.add_tri_dir(q0, q1, q2, nrm, mat_name, [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)


def emit_arched_hoop(mb, cx, cz, y_bot, y_pad, ux, uz, vx, vz, half_w, height, radius, mat_name):
    """Emit a galvanized German Fahrrad-Anlehnbuegel U-hoop: two buried legs,
    vertical posts up to height - half_w, semicircular top arch of outer radius half_w.
    All in world (wx, wy_up, wz_south) coordinates."""
    h_straight = height - half_w
    # Two vertical legs buried to y_bot (overlap 1.2 cm into arch to seal joint)
    for side in (-1.0, 1.0):
        px = cx + vx * side * half_w
        pz = cz + vz * side * half_w
        emit_tube(mb, (px, y_bot, pz), (px, y_pad + h_straight + 0.012, pz), radius, mat_name, segs=6, uv_scale=1.2, cap_ends=False)
        # Base flange collar at pad top (embedded 9cm into pad so it is never a floating shell)
        emit_box(mb, (px, y_pad - 0.038, pz), (vx, 0, vz), (ux, 0, uz), (0, 1, 0),
                 0.085, 0.085, 0.052, "GB_Galv", uv_scale=0.5)
    # Semicircular arch (5 segments) in the (v, up) plane
    n_seg = 5
    pts = []
    for i in range(n_seg + 1):
        ang = math.pi * (1.0 - i / float(n_seg))  # from +v (left) over top to -v (right)
        dv = math.cos(ang) * half_w
        dz = math.sin(ang) * half_w
        pts.append((cx + vx * dv, y_pad + h_straight + dz, cz + vz * dv))
    for i in range(n_seg):
        p0, p1 = pts[i], pts[i + 1]
        ddx, ddy, ddz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        dl = math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz) or 1.0
        ov = 0.010
        q0 = (p0[0] - ddx / dl * ov, p0[1] - ddy / dl * ov, p0[2] - ddz / dl * ov)
        q1 = (p1[0] + ddx / dl * ov, p1[1] + ddy / dl * ov, p1[2] + ddz / dl * ov)
        emit_tube(mb, q0, q1, radius, mat_name, segs=6, uv_scale=1.2, cap_ends=False)


def surface_y(idx, wx, wz):
    """Visible FSB ground surface height (highest rendered ground_pos triangle,
    clamped to the terrain envelope, else terrain heightAt)."""
    hy = float(idx.hgt_at(wx, wz))
    hits = idx.hits_at(wx, wz, r_cells=1)
    if hits:
        ys = [float(y) for m, y, t in hits if (hy - 2.0) <= float(y) <= (hy + 1.2)]
        if ys:
            return max(max(ys), hy)
    return hy


def sample_item_ground(idx, cx, cz, L, W, yaw, apron_cols=None, door=None, pad_u=0.08, pad_v=0.06, shear=0.0):
    rad = math.radians(yaw)
    ca, sa = math.cos(rad), math.sin(rad)
    vx, vz = -sa, ca
    if door is not None:
        sgn = 1.0 if (vx * door[0] + vz * door[1]) >= 0.0 else -1.0
        fnx, fnz = vx * sgn, vz * sgn
    else:
        fnx, fnz = vx, vz
    rtx, rtz = fnz, -fnx
    hl, hw = 0.5 * L, 0.5 * W
    hs_foot = []
    for su in np.linspace(-1.0, 1.0, 7):
        for sv in np.linspace(-1.0, 1.0, 5):
            px = cx + rtx * (su * (hl + pad_u)) + fnx * (sv * (hw + pad_v))
            pz = cz + rtz * (su * (hl + pad_u)) + fnz * (sv * (hw + pad_v))
            hs_foot.append(surface_y(idx, float(px), float(pz)))
    hs = list(hs_foot)
    if apron_cols:
        for uu, dd in apron_cols:
            nv = max(4, int(math.ceil(dd / 0.35)) + 1)
            for d in np.linspace(hw - 0.16, hw + float(dd), nv):
                sh = shear * (float(d) - (hw - 0.18))
                ax = cx + rtx * (float(uu) + sh) + fnx * float(d)
                az = cz + rtz * (float(uu) + sh) + fnz * float(d)
                hs.append(surface_y(idx, float(ax), float(az)))
    gmin = min(hs)
    gmax = max(hs)
    y_bot = gmin - FOOTING_DEPTH
    # Threshold/floor level keyed to the ground profile along the door plane (v = hw - 0.18),
    # then the whole garage body is vertically sheared by the same profile so that the
    # door threshold stays <= 0.025 m above live FSB ground along the full door row.
    dl_v = hw - 0.18
    us_dl = np.linspace(-hl, hl, 17)
    hs_dl = np.array([
        surface_y(idx, float(cx + rtx * float(u) + fnx * dl_v), float(cz + rtz * float(u) + fnz * dl_v))
        for u in us_dl
    ], dtype=np.float64)
    ref_dl = float(np.max(hs_dl))
    y_floor = ref_dl + 0.015
    return gmin, gmax, y_bot, y_floor, (us_dl, hs_dl, ref_dl)


def emit_flush_apron(mb, cx, cz, L, W, fnx, fnz, rtx, rtz, hw, apron_cols, y_bot, idx, shear=0.0, y_seam=None):
    """Terrain-conforming flush cobble apron/driveway grid (max +0.016 m above live
    visible FSB ground surface), following per-column road-edge depth so the apron
    reaches right up to 0.45 m before GM_ASPHALT with zero grass strip, grounded
    down to y_bot with buried perimeter skirts. When y_seam is given, the door-seam
    row (j=0) is held at the horizontal threshold height and blended linearly into
    the terrain over the apron depth (gentle cobble ramp right in front of the doors)."""
    if not apron_cols:
        return
    # resample columns to a uniform grid for clean quad connectivity
    cols = [(float(u), float(d)) for u, d in apron_cols]
    nu = len(cols) - 1
    v0 = hw - 0.18
    nv = 6
    # per-column seam lift relative to terrain+0.016 at row 0
    lifts = []
    for (uu, dd) in cols:
        if y_seam is None:
            lifts.append(0.0)
        else:
            wx0 = cx + rtx * uu + fnx * v0
            wz0 = cz + rtz * uu + fnz * v0
            ty0 = surface_y(idx, float(wx0), float(wz0)) + 0.016
            lifts.append(float(y_seam) - ty0)
    P = []
    for j in range(nv + 1):
        t = j / float(nv)
        w_lift = 1.0 - t
        row = []
        for ci, (uu, dd) in enumerate(cols):
            vv = v0 + t * ((hw + dd) - v0)
            sh = shear * (vv - v0)
            wx = cx + rtx * (uu + sh) + fnx * vv
            wz = cz + rtz * (uu + sh) + fnz * vv
            wy = surface_y(idx, float(wx), float(wz)) + 0.016 + w_lift * lifts[ci]
            row.append((float(wx), float(wy), float(wz)))
        P.append(row)
    inv = 1.0 / 2.8
    for j in range(nv):
        for i in range(nu):
            p00 = P[j][i]
            p10 = P[j][i + 1]
            p11 = P[j + 1][i + 1]
            p01 = P[j + 1][i]
            if j == 0 and i == 0:
                # pick winding once; add_quad_dir handles orientation
                pass
            uvs = [(p00[0] * inv, p00[2] * inv), (p10[0] * inv, p10[2] * inv),
                   (p11[0] * inv, p11[2] * inv), (p01[0] * inv, p01[2] * inv)]
            mb.add_quad_dir(p00, p10, p11, p01, (0.0, 1.0, 0.0), "GB_CobbleApron", uvs)
    invc = 1.0 / 2.2
    # Front skirt (j = nv) down to y_bot
    for i in range(nu):
        a = P[nv][i]
        b = P[nv][i + 1]
        ab = (a[0], y_bot, a[2])
        bb = (b[0], y_bot, b[2])
        mb.add_quad_dir(a, b, bb, ab, (fnx, 0.0, fnz), "GB_PrecastConc",
                        [(0.0, 0.0), (1.0 * invc, 0.0), (1.0 * invc, 1.0), (0.0, 1.0)])
    # Left/right side skirts (i = 0 and i = nu)
    for j in range(nv):
        a = P[j][0]
        b = P[j + 1][0]
        ab = (a[0], y_bot, a[2])
        bb = (b[0], y_bot, b[2])
        mb.add_quad_dir(a, b, bb, ab, (-rtx, 0.0, -rtz), "GB_PrecastConc",
                        [(0.0, 0.0), (1.0 * invc, 0.0), (1.0 * invc, 1.0), (0.0, 1.0)])
        c = P[j][nu]
        d = P[j + 1][nu]
        cb = (c[0], y_bot, c[2])
        db = (d[0], y_bot, d[2])
        mb.add_quad_dir(c, d, db, cb, (rtx, 0.0, rtz), "GB_PrecastConc",
                        [(0.0, 0.0), (1.0 * invc, 0.0), (1.0 * invc, 1.0), (0.0, 1.0)])
    # Back skirt (j = 0) down to y_bot
    for i in range(nu):
        a = P[0][i]
        b = P[0][i + 1]
        ab = (a[0], y_bot, a[2])
        bb = (b[0], y_bot, b[2])
        mb.add_quad_dir(a, b, bb, ab, (-fnx, 0.0, -fnz), "GB_PrecastConc",
                        [(0.0, 0.0), (1.0 * invc, 0.0), (1.0 * invc, 1.0), (0.0, 1.0)])


def emit_garage_row(mb, item, idx):
    cx, cz = item["cx"], item["cz"]
    L, W = float(item["L"]), float(item["W"])
    yaw = float(item["yaw"])
    dx_face, dz_face = item["door"]
    apron_cols = item.get("apron_cols") or []
    apron_shear = float(item.get("apron_shear", 0.0))
    gmin, gmax, y_bot, y_floor, dl_info = sample_item_ground(idx, cx, cz, L, W, yaw, apron_cols=apron_cols, door=(dx_face, dz_face), pad_u=0.08, pad_v=0.06, shear=apron_shear)
    y_ground_apron_min, y_ground_apron_max = gmin, gmax
    us_dl, hs_dl, ref_dl = dl_info

    rad = math.radians(yaw)
    ux, uz = math.cos(rad), math.sin(rad)       # along length L
    vx, vz = -math.sin(rad), math.cos(rad)      # perpendicular (depth W)
    # Choose front normal fn pointing toward door_dir
    sgn = 1.0 if (vx * dx_face + vz * dz_face) >= 0.0 else -1.0
    fnx, fnz = vx * sgn, vz * sgn
    # Right axis along door row: rt = (fn_z, -fn_x) so cross(rt, fn) points UP in xz?
    rtx, rtz = fnz, -fnx
    # Keep bay numbering going left-to-right when viewed from outside: left is -rt
    bx_v = (rtx, 0.0, rtz)
    by_n = (fnx, 0.0, fnz)
    bz_u = (0.0, 1.0, 0.0)

    hl, hw = 0.5 * L, 0.5 * W
    n_bays = int(round(L / 3.15))
    bay_w = L / float(n_bays)

    # 1. Terrain-conforming flush cobble apron / driveway from GarageDoorSteelDE threshold (v = hw - 0.18)
    #    to live FSB road/paved edge. Rigid horizontal garage body (0 deg shear): the apron
    #    door-seam row is held at y_seam and blended smoothly into terrain over apron depth.
    y_seam = y_floor + 0.003
    emit_flush_apron(mb, cx, cz, L, W, fnx, fnz, rtx, rtz, hw, apron_cols, y_bot, idx, shear=apron_shear, y_seam=y_seam)
    v_body_start = len(mb.verts)

    # 2. Concrete foundation / plinth slab (under the garage body up to the door threshold, top at y_floor)
    pad_hl = hl + 0.08
    pad_hw = hw - 0.18 + 0.01
    sink = y_floor - y_bot
    emit_box(mb, (cx, 0.5 * (y_bot + y_floor), cz), bx_v, by_n, bz_u,
             pad_hl, pad_hw, 0.5 * sink, "GB_PrecastConc", uv_scale=2.2, skip_faces=("nz",))

    # Heights relative to y_floor
    h_front = 2.68
    h_back = 2.52
    wall_t = 0.26
    pier_w = 0.36
    lintel_bot = 2.12
    door_rec = 0.18

    # 3. Back concrete wall (full length, thickness 0.26, from y_bot to h_back)
    back_v = -hw + wall_t * 0.5
    back_cx = cx + fnx * back_v
    back_cz = cz + fnz * back_v
    back_h = (y_floor + h_back) - y_bot
    emit_box(mb, (back_cx, 0.5 * (y_bot + y_floor + h_back), back_cz), bx_v, by_n, bz_u,
             hl, wall_t * 0.5, 0.5 * back_h, "GB_PrecastConc", uv_scale=2.4)

    # 4. Left and right end concrete walls (thickness 0.26, full depth)
    end_w = 0.26
    for side in (-1.0, 1.0):
        s_cx = cx + rtx * side * (hl - end_w * 0.5)
        s_cz = cz + rtz * side * (hl - end_w * 0.5)
        end_h = (y_floor + 0.5 * (h_front + h_back)) - y_bot
        emit_box(mb, (s_cx, 0.5 * (y_bot + y_floor + 0.5 * (h_front + h_back)), s_cz), bx_v, by_n, bz_u,
                 end_w * 0.5, hw - 0.06, 0.5 * end_h, "GB_PrecastConc", uv_scale=2.4)

    # 5. Front concrete wall piers + lintel + recessed door jamb reveal
    # Piers at each bay boundary i = 0..n_bays
    for i in range(n_bays + 1):
        u_center = -hl + i * bay_w
        if i == 0:
            u_c = -hl + pier_w * 0.5
            hw_p = pier_w * 0.5
        elif i == n_bays:
            u_c = hl - pier_w * 0.5
            hw_p = pier_w * 0.5
        else:
            u_c = u_center
            hw_p = pier_w * 0.5
        p_cx = cx + rtx * u_c + fnx * (hw - wall_t * 0.5)
        p_cz = cz + rtz * u_c + fnz * (hw - wall_t * 0.5)
        p_h = (y_floor + h_front) - y_bot
        emit_box(mb, (p_cx, 0.5 * (y_bot + y_floor + h_front), p_cz), bx_v, by_n, bz_u,
                 hw_p, wall_t * 0.5, 0.5 * p_h, "GB_PrecastConc", uv_scale=2.2)
        # Subtle protruding concrete pilaster face strip on front face of each pier
        pc2x = p_cx + fnx * (wall_t * 0.5 + 0.015)
        pc2z = p_cz + fnz * (wall_t * 0.5 + 0.015)
        emit_box(mb, (pc2x, 0.5 * (y_floor + 0.05 + y_floor + h_front), pc2z), bx_v, by_n, bz_u,
                 hw_p * 0.85, 0.016, 0.5 * (h_front - 0.05), "GB_ConcreteCoping", uv_scale=1.8)

    # Front lintel beam above door openings
    lintel_cx = cx + fnx * (hw - wall_t * 0.5)
    lintel_cz = cz + fnz * (hw - wall_t * 0.5)
    lintel_h = h_front - lintel_bot
    emit_box(mb, (lintel_cx, y_floor + lintel_bot + lintel_h * 0.5, lintel_cz), bx_v, by_n, bz_u,
             hl - 0.01, wall_t * 0.5, lintel_h * 0.5, "GB_PrecastConc", uv_scale=2.4)
    # Front fascia lip above lintel (clean precast band)
    emit_box(mb, (cx + fnx * (hw + 0.008), y_floor + h_front - 0.09, cz + fnz * (hw + 0.008)), bx_v, by_n, bz_u,
             hl + 0.05, 0.032, 0.10, "GB_ConcreteCoping", uv_scale=2.0)

    # 6. Sloped bitumen/gravel roof cap + anthracite parapet coping rim
    y_rf = y_floor + h_front + 0.02
    y_rb = y_floor + h_back + 0.02
    # Roof deck quad (sloped from front to back)
    rf_fl = (cx - rtx * (hl - 0.04) + fnx * (hw - 0.04), y_rf, cz - rtz * (hl - 0.04) + fnz * (hw - 0.04))
    rf_fr = (cx + rtx * (hl - 0.04) + fnx * (hw - 0.04), y_rf, cz + rtz * (hl - 0.04) + fnz * (hw - 0.04))
    rf_br = (cx + rtx * (hl - 0.04) - fnx * (hw - 0.04), y_rb, cz + rtz * (hl - 0.04) - fnz * (hw - 0.04))
    rf_bl = (cx - rtx * (hl - 0.04) - fnx * (hw - 0.04), y_rb, cz - rtz * (hl - 0.04) - fnz * (hw - 0.04))
    mb.add_quad_dir(rf_bl, rf_br, rf_fr, rf_fl, (0.0, 1.0, 0.0), "GB_BitumenRoof",
                    [(0.0, 0.0), (L / 2.4, 0.0), (L / 2.4, W / 2.4), (0.0, W / 2.4)])
    # Parapet roof edge trim (front & back sloped strips, left/right end caps)
    emit_box(mb, (cx + fnx * (hw - 0.04), y_floor + h_front + 0.06, cz + fnz * (hw - 0.04)), bx_v, by_n, bz_u,
             hl + 0.06, 0.08, 0.085, "GB_AnthraciteTrim", uv_scale=2.0)
    emit_box(mb, (cx - fnx * (hw - 0.04), y_floor + h_back + 0.06, cz - fnz * (hw - 0.04)), bx_v, by_n, bz_u,
             hl + 0.06, 0.08, 0.085, "GB_AnthraciteTrim", uv_scale=2.0)
    for side in (-1.0, 1.0):
        # sloped side parapet approximated as anthracite box from back to front (slightly lower)
        y_mid = y_floor + 0.5 * (h_front + h_back) + 0.055
        emit_box(mb, (cx + rtx * side * (hl - 0.04), y_mid, cz + rtz * side * (hl - 0.04)), bx_v, by_n, bz_u,
                 0.08, hw - 0.02, 0.085, "GB_AnthraciteTrim", uv_scale=2.0)

    # 7. Per-bay steel sectional doors (GarageDoorSteelDE, emissive=[0,0,0]) in 18 cm concrete reveal
    door_y0 = y_floor + 0.005
    door_h = lintel_bot - 0.03
    door_y1 = y_floor + lintel_bot - 0.02
    for i in range(n_bays):
        u0 = -hl + i * bay_w + pier_w * 0.5 + 0.02
        u1 = -hl + (i + 1) * bay_w - pier_w * 0.5 - 0.02
        u_mid = 0.5 * (u0 + u1)
        door_w = u1 - u0
        # Door plane recessed at v = hw - door_rec
        v_p = hw - door_rec
        dcx = cx + rtx * u_mid + fnx * v_p
        dcz = cz + rtz * u_mid + fnz * v_p
        # Door quad facing +fn
        p_bl = (dcx - rtx * door_w * 0.5, door_y0, dcz - rtz * door_w * 0.5)
        p_br = (dcx + rtx * door_w * 0.5, door_y0, dcz + rtz * door_w * 0.5)
        p_tr = (dcx + rtx * door_w * 0.5, door_y1, dcz + rtz * door_w * 0.5)
        p_tl = (dcx - rtx * door_w * 0.5, door_y1, dcz - rtz * door_w * 0.5)
        mb.add_quad_dir(p_bl, p_br, p_tr, p_tl, (fnx, 0.0, fnz), "GarageDoorSteelDE",
                        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])

        # Concrete reveal jamb returns (left, right, top) connecting recessed door plane to front face
        v_f = hw
        # Left jamb
        jl_bl = (cx + rtx * u0 + fnx * v_p, door_y0, cz + rtz * u0 + fnz * v_p)
        jl_tl = (cx + rtx * u0 + fnx * v_p, door_y1, cz + rtz * u0 + fnz * v_p)
        jl_tr = (cx + rtx * u0 + fnx * v_f, door_y1, cz + rtz * u0 + fnz * v_f)
        jl_br = (cx + rtx * u0 + fnx * v_f, door_y0, cz + rtz * u0 + fnz * v_f)
        mb.add_quad_dir(jl_br, jl_tr, jl_tl, jl_bl, (rtx, 0.0, rtz), "GB_PrecastConc",
                        [(0.0, 0.0), (0.25, 0.0), (0.25, door_h), (0.0, door_h)])
        # Right jamb
        jr_bl = (cx + rtx * u1 + fnx * v_f, door_y0, cz + rtz * u1 + fnz * v_f)
        jr_tl = (cx + rtx * u1 + fnx * v_f, door_y1, cz + rtz * u1 + fnz * v_f)
        jr_tr = (cx + rtx * u1 + fnx * v_p, door_y1, cz + rtz * u1 + fnz * v_p)
        jr_br = (cx + rtx * u1 + fnx * v_p, door_y0, cz + rtz * u1 + fnz * v_p)
        mb.add_quad_dir(jr_bl, jr_tl, jr_tr, jr_br, (-rtx, 0.0, -rtz), "GB_PrecastConc",
                        [(0.0, 0.0), (0.0, door_h), (0.25, door_h), (0.25, 0.0)])
        # Top jamb soffit
        jtop_fl = (cx + rtx * u0 + fnx * v_f, door_y1, cz + rtz * u0 + fnz * v_f)
        jtop_fr = (cx + rtx * u1 + fnx * v_f, door_y1, cz + rtz * u1 + fnz * v_f)
        jtop_br = (cx + rtx * u1 + fnx * v_p, door_y1, cz + rtz * u1 + fnz * v_p)
        jtop_bl = (cx + rtx * u0 + fnx * v_p, door_y1, cz + rtz * u0 + fnz * v_p)
        mb.add_quad_dir(jtop_bl, jtop_br, jtop_fr, jtop_fl, (0.0, -1.0, 0.0), "GB_PrecastConc",
                        [(0.0, 0.0), (0.0, 0.18), (door_w, 0.18), (door_w, 0.0)])

        # White PVC/steel door frame strips (left, right, top) slightly proud of door plane
        fr_x = dcx + fnx * 0.025
        fr_z = dcz + fnz * 0.025
        emit_box(mb, (fr_x, door_y0 + door_h * 0.5, fr_z), bx_v, by_n, bz_u,
                 door_w * 0.5 + 0.03, 0.032, 0.032, "GB_WhiteTrim", uv_scale=1.0)
        for side in (-1.0, 1.0):
            sx = fr_x + rtx * side * (door_w * 0.5 - 0.02)
            sz = fr_z + rtz * side * (door_w * 0.5 - 0.02)
            emit_box(mb, (sx, door_y0 + door_h * 0.5, sz), bx_v, by_n, bz_u,
                     0.034, 0.032, door_h * 0.5, "GB_WhiteTrim", uv_scale=1.0)
        # Bottom dark threshold rubber strip
        emit_box(mb, (dcx + fnx * 0.015, door_y0 + 0.02, dcz + fnz * 0.015), bx_v, by_n, bz_u,
                 door_w * 0.5 - 0.04, 0.03, 0.02, "GB_AnthraciteTrim", uv_scale=1.0)

        # T-handle + lock escutcheon plate at center of door
        th_x = dcx + fnx * 0.035
        th_z = dcz + fnz * 0.035
        th_y = door_y0 + 0.68
        # Center vertical escutcheon
        emit_box(mb, (th_x, th_y, th_z), bx_v, by_n, bz_u, 0.05, 0.018, 0.085, "GB_AnthraciteTrim", uv_scale=0.5)
        # Horizontal T-bar
        emit_box(mb, (th_x + fnx * 0.028, th_y, th_z + fnz * 0.028), bx_v, by_n, bz_u, 0.11, 0.018, 0.022, "GB_AnthraciteTrim", uv_scale=0.5)

        # Ventilation louvre grille panel near top-left & top-right corners of door
        for side in (-1.0, 1.0):
            lv_y = door_y1 - 0.20
            lv_x = dcx + fnx * 0.012 + rtx * side * (door_w * 0.5 - 0.26)
            lv_z = dcz + fnz * 0.012 + rtz * side * (door_w * 0.5 - 0.26)
            emit_box(mb, (lv_x, lv_y, lv_z), bx_v, by_n, bz_u, 0.15, 0.014, 0.055, "SpandrelPanelDE", uv_scale=0.5)

        # Concrete lintel plaque strip above each door (white/dark subtle bay number plate)
        pl_x = cx + rtx * u_mid + fnx * (hw + 0.028)
        pl_z = cz + rtz * u_mid + fnz * (hw + 0.028)
        pl_y = y_floor + 0.5 * (lintel_bot + h_front)
        emit_box(mb, (pl_x, pl_y, pl_z), bx_v, by_n, bz_u, 0.11, 0.012, 0.08, "GB_WhiteTrim", uv_scale=0.5)
        emit_box(mb, (pl_x + fnx * 0.015, pl_y, pl_z + fnz * 0.015), bx_v, by_n, bz_u, 0.07, 0.010, 0.045, "GB_AnthraciteTrim", uv_scale=0.5)

    # 8. Rear galvanized gutter + downspouts at both rear corners + side service box
    back_edge_v = -hw - 0.06
    ga = (cx - rtx * (hl - 0.06) + fnx * back_edge_v, y_floor + h_back - 0.02, cz - rtz * (hl - 0.06) + fnz * back_edge_v)
    gb = (cx + rtx * (hl - 0.06) + fnx * back_edge_v, y_floor + h_back - 0.02, cz + rtz * (hl - 0.06) + fnz * back_edge_v)
    emit_tube(mb, ga, gb, 0.055, "GB_Galv", segs=5, uv_scale=1.0, cap_ends=True)
    for side in (-1.0, 1.0):
        dpx = cx + rtx * side * (hl + 0.02) + fnx * (-hw + 0.10)
        dpz = cz + rtz * side * (hl + 0.02) + fnz * (-hw + 0.10)
        emit_tube(mb, (dpx, y_bot, dpz), (dpx, y_floor + h_back - 0.08, dpz), 0.045, "GB_Galv", segs=5, uv_scale=1.0)
        # Downspout shoe bend + vertical footing drain pipe buried to y_bot (-0.95m)
        shx = dpx + fnx * 0.18
        shz = dpz + fnz * 0.18
        emit_tube(mb, (dpx, y_floor + 0.22, dpz), (shx, y_floor + 0.22, shz), 0.045, "GB_Galv", segs=5, uv_scale=1.0)
        emit_tube(mb, (shx, y_floor + 0.22, shz), (shx, y_bot, shz), 0.040, "GB_Galv", segs=5, uv_scale=1.0)

    # Small anthracite electrical / meter box on outer left end wall
    mb_x = cx - rtx * (hl + 0.055)
    mb_z = cz - rtz * (hl + 0.055)
    emit_box(mb, (mb_x, y_floor + 1.35, mb_z), bx_v, by_n, bz_u, 0.06, 0.16, 0.22, "GB_AnthraciteTrim", uv_scale=0.6)

    # 9. Rigid horizontal garage body: NO vertical shear. All GarageDoorSteelDE panels,
    #    frames, jambs and lintel stay strictly rectangular/horizontal (0 deg slope).
    #    The foundation plinth extends down to y_bot and the sloped cobble apron ramps
    #    up to y_seam right in front of the threshold to absorb the terrain slope.


def emit_muelltonnenbox(mb, item, idx):
    cx, cz = item["cx"], item["cz"]
    L, W = float(item["L"]), float(item["W"])
    yaw = float(item["yaw"])
    dx_face, dz_face = item["door"]
    gmin, gmax, y_bot, y_floor, _dl = sample_item_ground(idx, cx, cz, L, W, yaw, door=(dx_face, dz_face), pad_u=0.10, pad_v=0.10)

    rad = math.radians(yaw)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -math.sin(rad), math.cos(rad)
    sgn = 1.0 if (vx * dx_face + vz * dz_face) >= 0.0 else -1.0
    fnx, fnz = vx * sgn, vz * sgn
    rtx, rtz = fnz, -fnx
    bx_v = (rtx, 0.0, rtz)
    by_n = (fnx, 0.0, fnz)
    bz_u = (0.0, 1.0, 0.0)

    hl = L * 0.5
    hw = W * 0.5

    # 1. Concrete/anthracite base pad (bordered by thin concrete curb apron, grounded to y_bot)
    pad_hl = hl + 0.10
    pad_hw = hw + 0.10
    pad_top = gmax + 0.025
    emit_box(mb, (cx, 0.5 * (y_bot + pad_top), cz), bx_v, by_n, bz_u,
             pad_hl, pad_hw, 0.5 * (pad_top - y_bot), "GB_PadBaseAnthracite", uv_scale=2.2, skip_faces=("nz",))
    # Concrete border curb rim on back & sides
    for side in (-1.0, 1.0):
        emit_box(mb, (cx + rtx * side * pad_hl, pad_top + 0.025, cz + rtz * side * pad_hl),
                 bx_v, by_n, bz_u, 0.045, pad_hw, 0.03, "GB_ConcreteCoping", uv_scale=1.2)

    # Box inner dimensions: 4 German 240L bins arranged along u
    box_hl = hl - 0.10   # half length of box carcass (~1.50 for L=3.2)
    box_hw = hw - 0.08   # half depth (~0.545)
    z_slat_lo = 0.09     # slat base height above pad_top
    z_slat_hi = 0.92     # top of slatted zone (open viewing band above to 1.14 so bin lids glimpse clearly!)
    z_rail = 0.96        # top horizontal rail
    z_roof_bot = 1.16
    z_roof_top = 1.24
    y_pad = pad_top

    n_slats = 6
    slat_t = 0.028
    gap_band = (z_slat_hi - z_slat_lo) / float(n_slats)
    slat_h = gap_band - 0.032   # 3.2 cm air gap between slats

    # 2. Corner posts (4x) from y_pad up to z_roof_bot
    post_h = z_roof_bot - 0.0
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            pcx = cx + rtx * su * (box_hl - 0.025) + fnx * sv * (box_hw - 0.025)
            pcz = cz + rtz * su * (box_hl - 0.025) + fnz * sv * (box_hw - 0.025)
            emit_box(mb, (pcx, y_pad + post_h * 0.5 + 0.015, pcz), bx_v, by_n, bz_u,
                     0.045, 0.045, post_h * 0.5, "GB_AnthraciteTrim", uv_scale=0.8)

    # 3. Horizontal slats on BACK, LEFT, RIGHT walls (real 3D slats with air gaps showing bins!)
    def add_slat_wall(center_u, center_v, span_half, thick_half, wall_dir_x, wall_dir_z):
        """Wall runs along wall_dir=(wall_dir_x, wall_dir_z); slats extend along wall_dir by span_half,
        thickness along perpendicular."""
        for si in range(n_slats):
            zc = y_pad + z_slat_lo + (si + 0.5) * gap_band
            # Slat box aligned with wall: local bx along wall_dir, by perpendicular
            wx_bx = (wall_dir_x, 0.0, wall_dir_z)
            wx_by = (-wall_dir_z, 0.0, wall_dir_x)
            emit_box(mb, (center_u, zc, center_v), wx_bx, wx_by, bz_u,
                     span_half, thick_half, slat_h * 0.5, "GB_BoxSlats", uv_scale=1.4)

    # Back wall (at v = -box_hw + 0.015)
    back_v = -box_hw + 0.015
    add_slat_wall(cx + fnx * back_v, cz + fnz * back_v, box_hl - 0.04, 0.016, rtx, rtz)
    # Sides (at u = +/- (box_hl - 0.015), running along front normal fn)
    for su in (-1.0, 1.0):
        scx = cx + rtx * su * (box_hl - 0.015)
        scz = cz + rtz * su * (box_hl - 0.015)
        add_slat_wall(scx, scz, box_hw - 0.04, 0.016, fnx, fnz)

    # Front slatted door panels (two leaves / n_doors = 2 for 4-bin box)
    front_v = box_hw - 0.015
    fc_x = cx + fnx * front_v
    fc_z = cz + fnz * front_v
    # Two door leaves: centered at u = -box_hl*0.5 and +box_hl*0.5, each spanning ~box_hl - 0.09
    door_span = (box_hl - 0.055) * 0.5  # half-width of each leaf
    for side in (-1.0, 1.0):
        dcx = fc_x + rtx * side * (box_hl * 0.5)
        dcz = fc_z + rtz * side * (box_hl * 0.5)
        # Vertical stiles (outer & inner)
        for ds in (-1.0, 1.0):
            stx = dcx + rtx * ds * (door_span - 0.018)
            stz = dcz + rtz * ds * (door_span - 0.018)
            emit_box(mb, (stx, y_pad + 0.5 * z_slat_hi + 0.04, stz), bx_v, by_n, bz_u,
                     0.022, 0.024, (z_slat_hi - 0.06) * 0.5, "GB_AnthraciteTrim", uv_scale=0.8)
        # Horizontal slats on each door leaf (slightly narrower to leave fine door seam)
        for si in range(n_slats):
            zc = y_pad + z_slat_lo + (si + 0.5) * gap_band
            emit_box(mb, (dcx, zc, dcz), bx_v, by_n, bz_u,
                     door_span - 0.03, 0.018, slat_h * 0.5, "GB_BoxSlats", uv_scale=1.4)
        # Stainless/galvanized pull handle at inner edge of each leaf
        hnd_u = -side * (door_span - 0.035)  # toward center seam
        hx = dcx + rtx * hnd_u + fnx * 0.032
        hz = dcz + rtz * hnd_u + fnz * 0.032
        emit_tube(mb, (hx, y_pad + 0.62, hz), (hx, y_pad + 0.90, hz), 0.012, "GB_Galv", segs=5, uv_scale=1.0, cap_ends=True)
        for hy_off in (0.65, 0.87):
            emit_tube(mb, (hx - fnx * 0.03, y_pad + hy_off, hz - fnz * 0.03),
                      (hx, y_pad + hy_off, hz), 0.009, "GB_Galv", segs=4, uv_scale=1.0)

    # 4. Upper horizontal rail ring at z_rail (anthracite frame around top of slats)
    emit_box(mb, (cx + fnx * (-box_hw + 0.025), y_pad + z_rail, cz + fnz * (-box_hw + 0.025)),
             bx_v, by_n, bz_u, box_hl, 0.025, 0.032, "GB_AnthraciteTrim", uv_scale=1.0)
    emit_box(mb, (cx + fnx * (box_hw - 0.025), y_pad + z_rail, cz + fnz * (box_hw - 0.025)),
             bx_v, by_n, bz_u, box_hl, 0.025, 0.032, "GB_AnthraciteTrim", uv_scale=1.0)
    for side in (-1.0, 1.0):
        emit_box(mb, (cx + rtx * side * (box_hl - 0.025) + fnx * 0.0, y_pad + z_rail, cz + rtz * side * (box_hl - 0.025)),
                 bx_v, by_n, bz_u, 0.025, box_hw, 0.032, "GB_AnthraciteTrim", uv_scale=1.0)

    # 5. Roof canopy slab (overhanging 0.03 m, concrete coping edge + dark bitumen top)
    roof_hl = box_hl + 0.035
    roof_hw = box_hw + 0.035
    roof_mid_y = y_pad + 0.5 * (z_roof_bot + z_roof_top)
    emit_box(mb, (cx, roof_mid_y - 0.02, cz), bx_v, by_n, bz_u,
             roof_hl, roof_hw, 0.028, "GB_ConcreteCoping", uv_scale=1.6, skip_faces=("pz",))
    emit_box(mb, (cx, y_pad + z_roof_top - 0.008, cz), bx_v, by_n, bz_u,
             roof_hl - 0.015, roof_hw - 0.015, 0.010, "GB_BitumenRoof", uv_scale=1.8)

    # 6. 4-color German waste-sorting indicator strip on front top rail (blue, yellow, brown, grey)
    ind_u = rtx * 0.0
    ix = cx + fnx * (box_hw + 0.005)
    iz = cz + fnz * (box_hw + 0.005)
    iy = y_pad + z_rail
    emit_box(mb, (ix, iy, iz), bx_v, by_n, bz_u, 0.24, 0.008, 0.050, "GB_WhiteTrim", uv_scale=0.5)
    color_mats = ("GB_BinLidBlue", "GB_BinLidYellow", "GB_BinLidBrown", "GB_BinLidDarkGrey")
    for ci, cm in enumerate(color_mats):
        off_u = -0.165 + ci * 0.11
        cix = ix + rtx * off_u + fnx * 0.012
        ciz = iz + rtz * off_u + fnz * 0.012
        emit_box(mb, (cix, iy, ciz), bx_v, by_n, bz_u, 0.036, 0.006, 0.032, cm, uv_scale=0.5)

    # 6b. Small rear concrete ventilation/access slot cap at upper side
    # 7. Four authentic 240L wheeled German bins inside the enclosure (4-color)
    # Layout: blue Paper (Altpapier), yellow Gelbe Tonne, brown Bio, dark grey Restmuell
    bin_specs = [
        (-1.08, "GB_BinLidBlue"),
        (-0.36, "GB_BinLidYellow"),
        ( 0.36, "GB_BinLidBrown"),
        ( 1.08, "GB_BinLidDarkGrey"),
    ]
    for bu, lid_mat in bin_specs:
        # Place bins flush against rear posts (v_center=-0.185 -> rear face -0.475)
        # with 0.58 m body width (authentic 240L bin); adjacent bins (0.72 m pitch)
        # and outer bins-to-corner-posts stay within the 0.15 m weld cell so the
        # full waste box remains a single grounded connected component.
        bcx = cx + rtx * bu - fnx * 0.185
        bcz = cz + rtz * bu - fnz * 0.185
        body_bot = y_pad + 0.015
        # Bin body (0.58 wide along u, 0.58 deep along fn, height 0.90)
        body_h = 0.90
        emit_box(mb, (bcx, body_bot + body_h * 0.5, bcz), bx_v, by_n, bz_u,
                 0.29, 0.29, body_h * 0.5, "GB_BinAnthracite", uv_scale=0.9)
        # Reinforcing top rim collar
        emit_box(mb, (bcx, body_bot + body_h + 0.02, bcz), bx_v, by_n, bz_u,
                 0.30, 0.315, 0.035, "GB_BinAnthracite", uv_scale=0.9)
        # Hinged domed lid (colored: blue / yellow / brown / dark grey)
        lid_y = body_bot + body_h + 0.075
        emit_box(mb, (bcx, lid_y, bcz), bx_v, by_n, bz_u,
                 0.305, 0.32, 0.028, lid_mat, uv_scale=0.9)
        emit_box(mb, (bcx, lid_y + 0.038, bcz), bx_v, by_n, bz_u,
                 0.265, 0.27, 0.022, lid_mat, uv_scale=0.9)
        # Rear hinge bar / handle
        h_bx = bcx - fnx * 0.335
        h_bz = bcz - fnz * 0.335
        emit_tube(mb, (h_bx - rtx * 0.22, lid_y + 0.01, h_bz - rtz * 0.22),
                  (h_bx + rtx * 0.22, lid_y + 0.01, h_bz + rtz * 0.22), 0.018, lid_mat, segs=4, uv_scale=1.0)
        # 2 rear rubber wheels resting exactly on pad_top (bottom y == y_pad)
        for ws in (-1.0, 1.0):
            wx_p = bcx - fnx * 0.24 + rtx * ws * 0.22
            wz_p = bcz - fnz * 0.24 + rtz * ws * 0.22
            emit_box(mb, (wx_p, y_pad + 0.075, wz_p), bx_v, by_n, bz_u, 0.028, 0.075, 0.075, "GB_RubberWheel", uv_scale=0.5)


def emit_bike_hoops(mb, item, idx):
    cx, cz = item["cx"], item["cz"]
    L, W = float(item["L"]), float(item["W"])
    yaw = float(item["yaw"])
    gmin, gmax, y_bot, y_floor, _dl = sample_item_ground(idx, cx, cz, L, W, yaw)

    rad = math.radians(yaw)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -math.sin(rad), math.cos(rad)
    bx_v = (ux, 0.0, uz)
    by_n = (vx, 0.0, vz)
    bz_u = (0.0, 1.0, 0.0)

    hl = L * 0.5
    hw = W * 0.5
    pad_top = gmax + 0.022

    # 1. Concrete/anthracite ground pad flush with terrain, grounded to y_bot
    emit_box(mb, (cx, 0.5 * (y_bot + pad_top), cz), bx_v, by_n, bz_u,
             hl + 0.08, hw + 0.05, 0.5 * (pad_top - y_bot), "GB_PadBaseAnthracite", uv_scale=2.0, skip_faces=("nz",))

    # 2. Four galvanized U-hoops (Fahrrad-Anlehnbuegel) spaced along u
    hoop_offsets = (-1.11, -0.37, 0.37, 1.11)
    for hu in hoop_offsets:
        hcx = cx + ux * hu
        hcz = cz + uz * hu
        emit_arched_hoop(mb, hcx, hcz, y_bot, pad_top, ux, uz, vx, vz,
                         half_w=0.24, height=1.04, radius=0.023, mat_name="GB_Galv")
        # Central low wheel-stabilizer cross bar (optional authentic detail: horizontal tie between legs at z=0.36)
        # Not connecting legs (classic Anlehnbuegel is pure U); keep clean U silhouette!


def make_pbr_mat(name, diff_file, nor_file=None, rough_file=None, roughness=0.80, metallic=0.0, spec=0.25, nor_strength=0.75, tint=None):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    dpath = os.path.join(TEX_DIR, diff_file)
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(dpath, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    if tint is not None:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(tex_d.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    if nor_file:
        npath = os.path.join(TEX_DIR, nor_file)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(npath, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(nor_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if rough_file:
        rpath = os.path.join(TEX_DIR, rough_file)
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(rpath, check_existing=True)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def make_solid_mat(name, rgb, roughness=0.65, metallic=0.0, spec=0.30):
    import bpy
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials():
    mats = {}
    # DriveSim shared / THA 5-7 gold-standard materials
    mats["GarageDoorSteelDE"] = make_pbr_mat(
        "GarageDoorSteelDE", "gb_garage_door_steel.jpg",
        roughness=0.44, metallic=0.20, spec=0.40,
    )
    mats["SpandrelPanelDE"] = make_solid_mat(
        "SpandrelPanelDE", (0.052, 0.057, 0.065), roughness=0.48, metallic=0.12, spec=0.34,
    )
    mats["GB_PrecastConc"] = make_pbr_mat(
        "GB_PrecastConc", "gb_precast_diff.jpg", "gb_precast_nor.jpg", "gb_precast_rough.jpg",
        roughness=0.86, metallic=0.0, spec=0.16, nor_strength=0.72, tint=(1.08, 1.06, 1.02),
    )
    mats["GB_ConcreteCoping"] = make_pbr_mat(
        "GB_ConcreteCoping", "gb_conc_ribbed.jpg",
        roughness=0.84, metallic=0.0, spec=0.18,
    )
    mats["GB_BitumenRoof"] = make_pbr_mat(
        "GB_BitumenRoof", "gb_bitumen_roof.jpg",
        roughness=0.88, metallic=0.0, spec=0.14, tint=(0.72, 0.74, 0.78),
    )
    mats["GB_CobbleApron"] = make_pbr_mat(
        "GB_CobbleApron", "gb_cobble_apron.jpg",
        roughness=0.84, metallic=0.0, spec=0.18, tint=(0.92, 0.91, 0.89),
    )
    mats["GB_PadBaseAnthracite"] = make_pbr_mat(
        "GB_PadBaseAnthracite", "gb_pavers_anthracite.jpg",
        roughness=0.84, metallic=0.0, spec=0.18,
    )
    mats["GB_BoxSlats"] = make_pbr_mat(
        "GB_BoxSlats", "gb_box_slats.jpg", "gb_box_slats_nor.jpg",
        roughness=0.56, metallic=0.14, spec=0.34, nor_strength=0.82,
    )
    mats["GB_Galv"] = make_pbr_mat(
        "GB_Galv", "gb_galv_diff.jpg", "gb_galv_nor.jpg", "gb_galv_rough.jpg",
        roughness=0.38, metallic=0.78, spec=0.48, nor_strength=0.65,
    )
    mats["GB_WhiteTrim"] = make_solid_mat("GB_WhiteTrim", (0.91, 0.91, 0.89), roughness=0.36, metallic=0.06, spec=0.45)
    mats["GB_AnthraciteTrim"] = make_solid_mat("GB_AnthraciteTrim", (0.11, 0.12, 0.14), roughness=0.46, metallic=0.25, spec=0.40)
    mats["GB_BinAnthracite"] = make_solid_mat("GB_BinAnthracite", (0.12, 0.13, 0.145), roughness=0.50, metallic=0.04, spec=0.28)
    mats["GB_BinLidBlue"] = make_solid_mat("GB_BinLidBlue", (0.07, 0.27, 0.74), roughness=0.42, metallic=0.02, spec=0.36)
    mats["GB_BinLidYellow"] = make_solid_mat("GB_BinLidYellow", (0.90, 0.70, 0.07), roughness=0.40, metallic=0.02, spec=0.36)
    mats["GB_BinLidBrown"] = make_solid_mat("GB_BinLidBrown", (0.34, 0.20, 0.11), roughness=0.52, metallic=0.02, spec=0.26)
    mats["GB_BinLidDarkGrey"] = make_solid_mat("GB_BinLidDarkGrey", (0.105, 0.115, 0.13), roughness=0.46, metallic=0.04, spec=0.30)
    mats["GB_RubberWheel"] = make_solid_mat("GB_RubberWheel", (0.055, 0.055, 0.058), roughness=0.86, metallic=0.0, spec=0.12)
    return mats


def finalize_and_pack_glb(src_path, dst_path, max_mib=2.50):
    """Replace Blender-encoded images with pre-encoded baseline SOF0 JPEGs from TEX_DIR,
    guarantee 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic, <= max_mib."""
    with open(src_path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67 and version == 2
    json_len, json_type = struct.unpack_from("<II", data, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    bin_hdr = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, bin_hdr)
    assert bin_type == 0x004E4942
    bin_data = data[bin_hdr + 8 : bin_hdr + 8 + bin_len]

    for key in ("extensionsUsed", "extensionsRequired"):
        if key in gltf:
            gltf[key] = [e for e in gltf[key] if e not in ("KHR_draco_mesh_compression", "EXT_texture_webp")]
            if not gltf[key]:
                del gltf[key]

    images = gltf.get("images", [])
    bvs = gltf.get("bufferViews", [])
    img_bv_to_idx = {im["bufferView"]: idx for idx, im in enumerate(images) if "bufferView" in im}

    tex_lookup = {
        "gb_garage_door_steel": ("gb_garage_door_steel.jpg", "image/jpeg"),
        "gb_precast_diff": ("gb_precast_diff.jpg", "image/jpeg"),
        "gb_precast_nor": ("gb_precast_nor.jpg", "image/jpeg"),
        "gb_precast_rough": ("gb_precast_rough.jpg", "image/jpeg"),
        "gb_conc_ribbed": ("gb_conc_ribbed.jpg", "image/jpeg"),
        "gb_bitumen_roof": ("gb_bitumen_roof.jpg", "image/jpeg"),
        "gb_cobble_apron": ("gb_cobble_apron.jpg", "image/jpeg"),
        "gb_pavers_anthracite": ("gb_pavers_anthracite.jpg", "image/jpeg"),
        "gb_box_slats_nor": ("gb_box_slats_nor.jpg", "image/jpeg"),
        "gb_box_slats": ("gb_box_slats.jpg", "image/jpeg"),
        "gb_galv_diff": ("gb_galv_diff.jpg", "image/jpeg"),
        "gb_galv_nor": ("gb_galv_nor.jpg", "image/jpeg"),
        "gb_galv_rough": ("gb_galv_rough.jpg", "image/jpeg"),
    }

    new_bin = bytearray()
    new_bvs = []
    for bv_idx, bv in enumerate(bvs):
        orig_off = bv.get("byteOffset", 0)
        orig_len = bv["byteLength"]
        raw = bin_data[orig_off : orig_off + orig_len]
        new_bv = dict(bv)
        if bv_idx in img_bv_to_idx:
            im = images[img_bv_to_idx[bv_idx]]
            iname = str(im.get("name", "")).lower()
            replaced = False
            for stem, (fname, mime) in tex_lookup.items():
                if stem in iname:
                    raw = open(os.path.join(TEX_DIR, fname), "rb").read()
                    assert b"\xff\xc2" not in raw, f"SOF2 in {fname}"
                    im["mimeType"] = mime
                    im["name"] = fname
                    replaced = True
                    break
            if not replaced:
                if im.get("mimeType", "").lower().endswith("png") or raw[:8] == b"\x89PNG\r\n\x1a\n":
                    im["mimeType"] = "image/png"
                elif raw[:2] == b"\xff\xd8":
                    assert b"\xff\xc2" not in raw, f"SOF2 detected in {iname}"
                    im["mimeType"] = "image/jpeg"
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["byteLength"] = len(raw)
        new_bin.extend(raw)
        new_bvs.append(new_bv)

    while len(new_bin) % 4 != 0:
        new_bin.append(0)

    gltf["bufferViews"] = new_bvs
    gltf["buffers"][0]["byteLength"] = len(new_bin)

    json_bytes = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_out = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    assert total_out <= int(max_mib * 1048576), f"GLB exceeds {max_mib} MiB: {total_out/1048576.0:.3f} MiB"

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_path = dst_path + ".tmp"
    with open(tmp_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_out))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942))
        f.write(new_bin)
    os.replace(tmp_path, dst_path)
    return len(data), total_out


def main():
    t0 = time.time()
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    idx = fx.ExactFSBIndex()
    mask_rz = rc.RedZoneMask()
    ay = float(idx.hgt_at(ANCHOR_X, ANCHOR_Z))
    print(f"[build] FSB ready ({time.time()-t0:.1f}s) anchor=({ANCHOR_X},{ANCHOR_Z}) ay={ay:.4f}", flush=True)

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()
    mb = MeshAcc(ANCHOR_X, ay, ANCHOR_Z)

    placed = []
    for it in plan["items"]:
        kind = it["kind"]
        if kind.startswith("garage_"):
            emit_garage_row(mb, it, idx)
        elif kind.startswith("bins_"):
            emit_muelltonnenbox(mb, it, idx)
        elif kind.startswith("bike_"):
            emit_bike_hoops(mb, it, idx)
        else:
            raise ValueError(f"Unknown kind: {kind}")
        placed.append({
            "id": it["id"], "kind": kind, "zone": it["zone"],
            "cx": it["cx"], "cz": it["cz"], "L": it["L"], "W": it["W"], "yaw": it["yaw"],
            "door": it.get("door"), "apron_d": float(it.get("apron_d", 1.50)),
            "apron_shear": float(it.get("apron_shear", 0.0)), "apron_inset": float(it.get("apron_inset", 0.0)),
            "hmin": it["hmin"], "hmax": it["hmax"],
        })

    print(f"[build] items={len(placed)} verts={len(mb.verts)} faces={len(mb.faces)} tris={mb.stats['tris']}", flush=True)

    # Pre-export vertex-level audit (asphalt / THA57 / ZOB / RedZoneMask)
    wx = np.array([mb.ax + v[0] for v in mb.verts], dtype=np.float64)
    wy = np.array([mb.ay + v[2] for v in mb.verts], dtype=np.float64)
    wz = np.array([mb.az - v[1] for v in mb.verts], dtype=np.float64)
    xz = np.round(np.column_stack([wx, wz]), 3)
    uniq, inv = np.unique(xz, axis=0, return_inverse=True)
    u_asph = np.zeros(len(uniq), dtype=bool)
    u_pad50 = np.zeros(len(uniq), dtype=bool)
    u_rz = np.zeros(len(uniq), dtype=bool)
    for i, (qx, qz) in enumerate(uniq):
        qx, qz = float(qx), float(qz)
        if idx.has_asphalt(qx, qz):
            u_asph[i] = True
        if idx.has_asphalt_pad(qx, qz, pad=0.50):
            u_pad50[i] = True
        if mask_rz.contains(qx, qz, margin_px=0):
            u_rz[i] = True
    road_hits = int(np.sum(u_asph[inv]))
    pad50_hits = int(np.sum(u_pad50[inv]))
    rz_out = int(np.sum(~u_rz[inv]))
    tha_hits = int(np.sum((wx >= 720.0) & (wx <= 880.0) & (wz >= 130.0) & (wz <= 240.0)))
    zob_hits = int(np.sum((wx >= 520.0) & (wx <= 735.0) & (wz >= -95.0) & (wz <= 95.0)))
    print(f"[pre-audit] verts={len(wx)} road_hits={road_hits} pad50_hits={pad50_hits} rz_out={rz_out} tha57={tha_hits} zob={zob_hits}", flush=True)
    if road_hits or rz_out or tha_hits or zob_hits:
        for k in np.where(inv >= 0)[0]:
            if u_asph[inv[k]] or not u_rz[inv[k]]:
                print("  BAD:", round(wx[k], 2), round(wz[k], 2), mb.face_mats[0])
                break
        raise RuntimeError(f"Pre-export audit failed: road={road_hits} rz_out={rz_out} tha={tha_hits} zob={zob_hits}")

    # Build Blender mesh
    mesh = bpy.data.meshes.new(LID + "_Mesh")
    mesh.from_pydata(mb.verts, [], mb.faces)

    uniq_mats = []
    mat_to_idx = {}
    for mn in mb.face_mats:
        if mn not in mat_to_idx:
            mat_to_idx[mn] = len(uniq_mats)
            uniq_mats.append(mn)
    for mn in uniq_mats:
        mesh.materials.append(mats[mn])

    uv_layer = mesh.uv_layers.new(name="UVMap")
    mesh.polygons.foreach_set("material_index", [mat_to_idx[mn] for mn in mb.face_mats])
    mesh.polygons.foreach_set("use_smooth", mb.face_smooth)
    loop_uvs = []
    for face_uvs in mb.face_uvs:
        for (u, v) in face_uvs:
            loop_uvs.extend((u, v))
    uv_layer.data.foreach_set("uv", loop_uvs)
    mesh.update()
    mesh.validate(clean_customdata=False)

    obj = bpy.data.objects.new(LID, mesh)
    bpy.context.collection.objects.link(obj)

    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = OUT_GLB + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    _, final_sz = finalize_and_pack_glb(raw_glb, OUT_GLB, max_mib=2.50)
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    print(f"[build] exported {OUT_GLB}: {final_sz/1048576.0:.4f} MiB (<= 2.50 MiB) in {time.time()-t0:.1f}s", flush=True)

    manifest = {
        "id": LID,
        "module": "mz_garages_bins",
        "title": "Baunatal Red-Zone German Fertiggaragen, Muelltonnenboxen & Fahrrad-Anlehnbuegel",
        "anchor_xz": [ANCHOR_X, ANCHOR_Z],
        "anchor_y": round(ay, 5),
        "radius": RADIUS,
        "glb": f"landmarks/{LID}.glb",
        "glb_size_mib": round(final_sz / 1048576.0, 4),
        "counts": plan["counts"],
        "zones_covered": plan["zones_covered"],
        "vertices": len(mb.verts),
        "triangles": int(mb.stats["tris"]),
        "materials": uniq_mats,
        "items": placed,
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=True)
    print(f"[build] manifest saved: {OUT_MANIFEST}", flush=True)


if __name__ == "__main__":
    main()
