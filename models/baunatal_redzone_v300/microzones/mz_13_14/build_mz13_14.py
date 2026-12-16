#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz13_14.py -- High-precision 1:1 Streetscape & Courtyard Micro-Architecture
for Microzones MZ-13 & MZ-14:
  Rudolf-Diesel-Str. North #1..2 & Friedrich-Ebert-Allee Central Courtyard Corridor
  Bounding box: wx in [316, 663], wz in [-442, -160]
  Anchor: (490.0, -300.0), radius: 260.0
  GLB ID: bz_mz13_14_rd_fea_detail

Builds authentic Hessian streetscape and courtyard micro-architecture on verified
FREE ground strictly outside live FSB GM_ASPHALT (road_hits == 0), outside all
existing landmarks.json building masks (>= 0.8 m clearance), and strictly wz >= -355.0
for wx in [548..646] (zero Z2 Musikschule overlap):
  - Smooth granite curbs (curb_h=0.13 m, max_curv <= 0.015) + warm-grey concrete
    paver footpaths via redzone_curb_smooth.py (fsb_kerb + 0.03 m clearance)
  - Flush cobble courtyard driveways (<= +0.022 m above FSB)
  - Low sandstone/concrete retaining walls (Natursteinmauer)
  - German Fertiggaragen courtyard rows (recessed frames, GarageDoorSteelDE panels
    strictly offset in front of solid concrete backing so zero stucco covers them)
  - Bicycle parking shelters (Fahrradunterstand) with U-hoops & timber slat screens
  - Mulltonnenboxen (Mulltonnenbox) with 4 colored 240L wheeled bins
  - Dense continuous trimmed hedges (dark core + grounded alphaMode="MASK" leaf cards)
  - Grounded galvanized LED streetlamps and StVO signs
  - Native trees registered with prefix mz13_14_tree_* (0 baked 3D trees in GLB)
  - ZERO procedural/origami parked cars; <= 2.50 MiB; 0 Cyrillic.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../microzones/mz_13_14/build_mz13_14.py
"""

import json
import math
import os
import random
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap

TILES = [(400, 399), (401, 399), (400, 398), (401, 398)]
ANCHOR_XZ = (490.0, -300.0)
RADIUS = 260.0
BBOX = (316.0, 663.0, -442.0, -160.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz13_14_rd_fea_detail.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz13_14_manifest.json")

MZ13_14_TELEMETRY = {
    "kerb_profiles": [],
    "parking_aprons": [],
    "garages": [],
    "bike_shelters": [],
    "bin_boxes": [],
    "hedges": [],
    "walls": [],
    "lamps": [],
    "signs": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath with strict fsb_kerb + 0.03 m clearance
# ==============================================================================

def _qp_bounded_profile(s, lo, hi, iters=60000):
    """Bounded curvature-minimizing QP profile: min sum (d2y/ds2)^2 s.t. lo<=y<=hi."""
    s = np.asarray(s, dtype=np.float64)
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    n = len(s)
    ds = np.diff(s)
    a = ds[1:]
    b = ds[:-1]
    den = 0.5 * (a + b)
    c1 = 2.0 / (den * a)
    c2 = 2.0 / (den * b)
    y = np.clip(0.5 * (lo + hi), lo, hi)
    for _ in range(int(iters)):
        d2 = c1 * (y[2:] - y[1:-1]) - c2 * (y[1:-1] - y[:-2])
        g = np.zeros(n)
        diag = np.zeros(n)
        g[1:-1] += -2.0 * (c1 + c2) * d2
        g[2:] += 2.0 * c1 * d2
        g[:-2] += 2.0 * c2 * d2
        diag[1:-1] += 2.0 * (c1 + c2) ** 2
        diag[2:] += 2.0 * c1 ** 2
        diag[:-2] += 2.0 * c2 ** 2
        diag = np.maximum(diag, 1e-12)
        yn = y - 0.7 * g / diag
        yn[1:-1] = np.clip(yn[1:-1], lo[1:-1], hi[1:-1])
        yn[0] = lo[0]
        yn[-1] = lo[-1]
        if float(np.max(np.abs(yn - y))) < 2e-5:
            y = yn
            break
        y = yn
    return y


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.35, curb_w=0.16,
    paver="paver_warm_de", style="BordsteinGranitDE", clear=0.036, cap=0.044, name="curb",
):
    """Build a wave-free real 3D beveled German Hochbordstein granite kerb (12-14 cm
    high chamfered BordsteinGranitDE with strict metric (s_along, z_up) UVs) plus a
    muted warm-grey concrete paver footpath (paver_warm_de #8A8780).

    - Bounded QP profile: y_top strictly in [raw_fsb+0.036, raw_fsb+0.044] so the
      ribbon clears the live rendered FSB GM_SIDEWALK / GM_KERB surface by +3.6..4.4 cm
      with zero Z-fighting and zero grass gap between asphalt and curb.
    - Road-side buried skirt down to road level -0.25 m; outer footpath skirt buried
      into lower yards so there is never a floating ribbon edge.
    """
    p_xz = np.asarray(pts_xz, dtype=np.float64).copy()
    n = len(p_xz)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")

    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))

    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # Nudge any station that landed on live GM_ASPHALT outward by 1 cm steps
    for i in range(n):
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        k = 0
        while is_asphalt(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1])) and k < 20:
            p_xz[i, 0] += nx * 0.01
            p_xz[i, 1] += nz * 0.01
            k += 1

    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])
    raw_fsb = np.zeros(n)
    outer_min = np.zeros(n)
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, tx, tz = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        vals = []
        for d in (-0.02, 0.0, 0.05, 0.10, 0.16):
            for st in (-0.15, 0.0, 0.15):
                px = wx + nxs * d + tx * st
                pz = wz + nzs * d + tz * st
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        raw_fsb[i] = max(vals)
        ov = []
        for st in (-0.30, 0.0, 0.30):
            px = wx + nxs * foot_w + tx * st
            pz = wz + nzs * foot_w + tz * st
            ov.append(float(sample_ground_y(scene.fsb, px, pz)))
        outer_min[i] = min(ov)

    lo = raw_fsb + float(clear)
    hi = raw_fsb + float(cap)
    y_top = _qp_bounded_profile(s, lo, hi, iters=60000)
    y_top = np.clip(y_top, lo, hi)
    max_curv_fine = float(np.max(np.abs(2.0 * np.diff(np.diff(y_top) / np.maximum(np.diff(s), 1e-4)) / (np.diff(s)[1:] + np.diff(s)[:-1])))) if n >= 3 else 0.0
    nbin = max(2, int(math.ceil(float(s[-1]) / 1.0)))
    bu = np.linspace(0.0, float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_fine,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": raw_fsb,
        "y_top": y_top,
    })
    MZ13_14_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "n_pts": int(n),
        "length_m": round(float(s[-1]), 2),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })

    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}/{max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.035, f"Curb {name} below fsb_sidewalk+0.035: {min_gap}"
    assert max_gap <= 0.0455, f"Curb {name} above cap: {max_gap}"

    # Real 3D beveled Hochbordstein profile: buried road skirt -> riser -> 3 cm chamfer -> flat top
    bev = min(0.03, float(curb_w) * 0.25)
    n_side = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_road = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
    in_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
    in_bot = []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        yb = min(float(raw_fsb[i]) - 0.25, float(outer_min[i]) - 0.16)
        in_bot.append((wx, yb, wz))
    bev_top = [(float(p_xz[i, 0]) + n_side[i][0] * bev, float(y_top[i]),
                float(p_xz[i, 1]) + n_side[i][1] * bev) for i in range(n)]
    top_out = [(float(p_xz[i, 0]) + n_side[i][0] * curb_w, float(y_top[i]),
                float(p_xz[i, 1]) + n_side[i][1] * curb_w) for i in range(n)]
    sw_out = [(float(p_xz[i, 0]) + n_side[i][0] * foot_w, float(y_top[i]) + 0.008,
               float(p_xz[i, 1]) + n_side[i][1] * foot_w) for i in range(n)]
    sw_bot = []
    for i in range(n):
        yb = min(float(raw_fsb[i]) - 0.25, float(outer_min[i]) - 0.14)
        sw_bot.append((sw_out[i][0], yb, sw_out[i][2]))

    _emit_oriented_curb_strip(scene, in_bot, in_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, in_top, bev_top, style, n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, bev_top, top_out, style, n_road, uv_s=1.0, v_from_z=False)

    _emit_oriented_curb_strip(scene, top_out, sw_out, paver, n_side,
                              uv_s=float(scene.mesh.uv_meters), v_from_z=False)
    _emit_oriented_curb_strip(scene, sw_bot, sw_out, paver, n_side,
                              uv_s=float(scene.mesh.uv_meters), v_from_z=True)

    _add_vertical_cap(scene, top_out[0], sw_out[0], in_bot[0], sw_bot[0],
                      (-(p_xz[1, 0] - p_xz[0, 0]), -(p_xz[1, 1] - p_xz[0, 1])), style)
    _add_vertical_cap(scene, top_out[-1], sw_out[-1], in_bot[-1], sw_bot[-1],
                      (p_xz[-1, 0] - p_xz[-2, 0], p_xz[-1, 1] - p_xz[-2, 1]), style)

    return {"pts_xz": p_xz, "y_top": y_top, "normals": normals, "s": s, "raw_fsb": raw_fsb}


# ==============================================================================
# 2. Flush Cobble Courtyard Apron (strictly <= +0.022 m above FSB)
# ==============================================================================

def _safe_y(scene, x, z):
    return max(
        float(sample_road_or_ground_y_safe(scene.fsb, float(x), float(z))),
        float(scene.fsb.hgt_at(float(x), float(z))),
    )


def _interp_anti(x0, x1, z0, z1, ys, x, z):
    """Exact interpolation on the anti-diagonal split (p10-p01) matching FSB terrain."""
    u = (x - x0) / (x1 - x0)
    v = (z - z0) / (z1 - z0)
    y00, y10, y11, y01 = ys
    if u + v <= 1.0:
        return y00 + (y10 - y00) * u + (y01 - y00) * v
    return y11 + (y01 - y11) * (1.0 - u) + (y10 - y11) * (1.0 - v)


def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=1.6, lift=0.021, name="apron"):
    """Terrain-hugging flush cobble courtyard apron (<= +0.025 m above live FSB).

    Adaptive quadtree mesh aligned to the 5 m FSB terrain grid and split along
    the exact terrain anti-diagonal (p10-p01), recursively refined wherever the
    local FSB surface (terrain peaks, raised mat=2 paving islands) rises more
    than 2.8 mm above the interpolated mesh. Eliminates all grass/paving pokes
    through cobblestone while keeping every vertex strictly <= +0.025 m over
    the live FSB surface and zero vertices on GM_ASPHALT.
    """
    x0, x1, z0, z1 = [float(v) for v in rect_xz]

    # Hot elevated FSB non-asphalt ground vertices (paving islands above terrain)
    if not hasattr(scene, "_mz13_hot_ground"):
        hot_grid = {}
        for tid, tri in enumerate(scene.fsb.tris):
            if scene.fsb.tri_mats[tid] == 0:
                continue
            for p in tri:
                hx, hz, hy = float(p[0]), float(p[2]), float(p[1])
                if hy > float(scene.fsb.hgt_at(hx, hz)) + 0.002:
                    hot_grid.setdefault((int(math.floor(hx / 8.0)), int(math.floor(hz / 8.0))), []).append((hx, hz))
        scene._mz13_hot_ground = hot_grid
    hot_grid = scene._mz13_hot_ground

    def axis_coords(a0, a1):
        pts = {a0, a1}
        k0 = int(math.ceil(a0 / 5.0 - 1e-9))
        k1 = int(math.floor(a1 / 5.0 + 1e-9))
        grid5 = [k * 5.0 for k in range(k0, k1 + 1) if a0 + 1e-6 < k * 5.0 < a1 - 1e-6]
        pts.update(grid5)
        edges = [a0] + grid5 + [a1]
        for u, v in zip(edges[:-1], edges[1:]):
            if v - u > grid_step + 1e-6:
                n = int(math.ceil((v - u) / grid_step))
                for i in range(1, n):
                    pts.add(u + (v - u) * i / n)
        return sorted(pts)

    fr = (0.01, 0.14, 0.3, 0.5, 0.7, 0.86, 0.99)
    dense = [(fu, fv) for fu in fr for fv in fr]
    tol = 0.0028
    hover_max = 0.0245
    max_depth = 5

    def cell_err(a, b, c, d):
        ys = (_safe_y(scene, a, c) + lift, _safe_y(scene, b, c) + lift,
              _safe_y(scene, b, d) + lift, _safe_y(scene, a, d) + lift)
        e = -9.0
        for fu, fv in dense:
            x = a + (b - a) * fu
            z = c + (d - c) * fv
            yq = _interp_anti(a, b, c, d, ys, x, z)
            sy = _safe_y(scene, x, z)
            poke = sy - yq
            hover = (yq - sy) - hover_max
            if poke > e:
                e = poke
            if hover > e:
                e = hover
        gx0, gx1 = int(math.floor(a / 8.0)), int(math.floor(b / 8.0))
        gz0, gz1 = int(math.floor(c / 8.0)), int(math.floor(d / 8.0))
        for gx in range(gx0, gx1 + 1):
            for gz in range(gz0, gz1 + 1):
                for hx, hz in hot_grid.get((gx, gz), ()):
                    if a - 1e-6 <= hx <= b + 1e-6 and c - 1e-6 <= hz <= d + 1e-6:
                        yq = _interp_anti(a, b, c, d, ys, hx, hz)
                        sy = _safe_y(scene, hx, hz)
                        poke = sy - yq
                        hover = (yq - sy) - hover_max
                        if poke > e:
                            e = poke
                        if hover > e:
                            e = hover
        return e

    leaves = []

    def rec(a, b, c, d, depth):
        if depth >= max_depth or cell_err(a, b, c, d) <= tol:
            leaves.append((a, b, c, d))
            return
        xm = 0.5 * (a + b)
        zm = 0.5 * (c + d)
        rec(a, xm, c, zm, depth + 1)
        rec(xm, b, c, zm, depth + 1)
        rec(a, xm, zm, d, depth + 1)
        rec(xm, b, zm, d, depth + 1)

    xs = axis_coords(x0, x1)
    zs = axis_coords(z0, z1)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            rec(xs[i], xs[i + 1], zs[j], zs[j + 1], 0)

    # Cache vertex heights and validate no vertex lies on live GM_ASPHALT
    vcache = {}

    def vert(a, c):
        key = (round(a, 5), round(c, 5))
        if key in vcache:
            return vcache[key]
        if is_asphalt(scene.fsb, a, c):
            raise RuntimeError(f"Apron {name} vertex on live asphalt: ({a:.2f}, {c:.2f})")
        y = _safe_y(scene, a, c) + lift
        vcache[key] = (a, y, c)
        return vcache[key]

    inv_uv = 1.0 / scene.mesh.uv_meters

    def emit_tri(p0, p1, p2):
        l0 = scene.to_local(*p0)
        l1 = scene.to_local(*p1)
        l2 = scene.to_local(*p2)
        # Upward-facing winding in Blender local coordinates (X east, Y north, Z up)
        e1x, e1y = l1[0] - l0[0], l1[1] - l0[1]
        e2x, e2y = l2[0] - l0[0], l2[1] - l0[1]
        if e1x * e2y - e1y * e2x < 0.0:
            p1, p2 = p2, p1
            l1, l2 = l2, l1
        uvs = [(p0[0] * inv_uv, p0[2] * inv_uv), (p1[0] * inv_uv, p1[2] * inv_uv),
               (p2[0] * inv_uv, p2[2] * inv_uv)]
        scene.mesh.add_face([scene.mesh.add_vert(*l0), scene.mesh.add_vert(*l1), scene.mesh.add_vert(*l2)],
                            mat, uvs=uvs, smooth=False)

    max_above = 0.0
    for (a, b, c, d) in leaves:
        p00, p10 = vert(a, c), vert(b, c)
        p11, p01 = vert(b, d), vert(a, d)
        # Split along anti-diagonal p10-p01 (matching FSB terrain triangulation)
        emit_tri(p00, p10, p01)
        emit_tri(p10, p11, p01)
        ys = (p00[1], p10[1], p11[1], p01[1])
        for fu in (0.0, 0.5, 1.0):
            for fv in (0.0, 0.5, 1.0):
                x = a + (b - a) * fu
                z = c + (d - c) * fv
                yq = _interp_anti(a, b, c, d, ys, x, z)
                above = yq - _safe_y(scene, x, z)
                if above > max_above:
                    max_above = above
    for p in vcache.values():
        above = p[1] - _safe_y(scene, p[0], p[2])
        if above > max_above:
            max_above = above

    scene.parking_surfaces.append({
        "uaabb": [x0, x1, z0, z1],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ13_14_TELEMETRY["parking_aprons"].append({
        "name": name, "rect": [x0, x1, z0, z1], "quads": len(leaves),
        "max_above_fsb_m": round(max_above, 4),
    })


def add_flush_ramp_mouth(scene, z_or_x_list, edge_pts, inner_edge, along_x=True, mat="cobble_cool_de",
                         grid_step=0.45, lift=0.020, name="ramp"):
    """Flush cobble ramp strip connecting a courtyard apron across the FSB verge
    slope (GM_VERGE mat 9) to within 3 cm of the live GM_ASPHALT road edge.
    Edge points are the exact road-edge coordinates; strip ends 0.03 m short of
    the asphalt and follows terrain elevation so it hugs the verge without gaps.
    """
    u_vals = [float(v) for v in z_or_x_list]
    edge_x = [float(v) for v in edge_pts]
    n_u = len(u_vals)
    n_v = max(2, int(math.ceil(abs(inner_edge - edge_x[0]) / grid_step)))
    pts = []
    for i, u in enumerate(u_vals):
        ex = edge_x[i]
        d_edge = 0.03 if inner_edge > ex else -0.03
        outer = ex + d_edge
        row = []
        for j in range(n_v + 1):
            t = j / float(n_v)
            p = outer + (inner_edge - outer) * t
            wx, wz = (p, u) if along_x else (u, p)
            if is_asphalt(scene.fsb, wx, wz):
                raise RuntimeError(f"Ramp {name} vertex on live asphalt: ({wx:.2f}, {wz:.2f})")
            gy = sample_road_or_ground_y_safe(scene.fsb, wx, wz)
            row.append((wx, gy + lift, wz))
        pts.append(row)

    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(n_u - 1):
        for j in range(n_v):
            p00, p10 = pts[i][j], pts[i][j + 1]
            p11, p01 = pts[i + 1][j + 1], pts[i + 1][j]
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [
                (p00[0] * inv_uv, p00[2] * inv_uv),
                (p10[0] * inv_uv, p10[2] * inv_uv),
                (p11[0] * inv_uv, p11[2] * inv_uv),
                (p01[0] * inv_uv, p01[2] * inv_uv),
            ]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    for i in range(n_u):
        for j in range(n_v + 1):
            p = pts[i][j]
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    xs = [p[0] for row in pts for p in row]
    zs = [p[2] for row in pts for p in row]
    scene.parking_surfaces.append({
        "uaabb": [min(xs), max(xs), min(zs), max(zs)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ13_14_TELEMETRY["parking_aprons"].append({
        "name": name, "rect": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
        "max_above_fsb_m": round(max_above, 4),
    })


# ==============================================================================
# 3. Low Sandstone Concrete Retaining Wall (Natursteinmauer, buried skirt)
# ==============================================================================

def add_low_retaining_wall(scene, pts_xz, thickness=0.34, top_offset=0.26, min_height=0.52, name="wall"):
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        gmin, gmax = 1e9, -1e9
        for k in range(5):
            t = k / 4.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g)
                gmax = max(gmax, g)
        y_base = gmin - 0.55
        y_top = max(gmax + top_offset, gmin + min_height)
        wall_h = y_top - y_base
        yaw_deg = math.degrees(math.atan2(dz, dx))
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue

        lb = [scene.to_local(cx, y_base, cz) for cx, cz in corners]
        lt = [scene.to_local(cx, y_top, cz) for cx, cz in corners]

        def emit_side(a0, b0, a1, b1, out2, mat_name):
            e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            pl = (a0, b0, b1, a1) if (fnx * out2[0] + fny * out2[1] >= 0.0) else (a0, a1, b1, b0)
            u_len = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
            v_len = max(0.2, wall_h / scene.mesh.uv_meters)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        lnx, lny = nx, -nz
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny), "stone_wall_de")
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny), "stone_wall_de")
        ltx, lty = -dx, dz
        emit_side(lb[0], lb[3], lt[0], lt[3], (-ltx, -lty), "stone_wall_de")
        emit_side(lb[1], lb[2], lt[1], lt[2], (ltx, lty), "stone_wall_de")

        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        u_uv = L / scene.mesh.uv_meters
        v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], "granite_de",
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)

        ok_box = True
        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                sx = mid_x + su * L * ca - sv * thickness * sa
                sz = mid_z + su * L * sa + sv * thickness * ca
                if is_asphalt(scene.fsb, sx, sz):
                    ok_box = False
                    break
            if not ok_box:
                break
        if ok_box:
            scene.register_collision_box(
                f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                yaw_deg, gmin, wall_h,
            )
        MZ13_14_TELEMETRY["walls"].append({"name": f"{name}_{i:02d}", "mid": [round(mid_x, 1), round(mid_z, 1)], "L": round(L, 2)})


# ==============================================================================
# 4. Oriented Local-Frame Box Helper + German Fertiggarage Row
# ==============================================================================

def _oriented_box(scene, cx, cz, yaw_deg, base_y, sx0, sy0, sz0, sx1, sy1, sz1, mat, uv_scale=None):
    """
    Emit an oriented box. Local frame (world XZ yaw):
      world (wx, wz) = (cx, cz) + u * (cos yaw, sin yaw) + v * (-sin yaw, cos yaw)
    World y = base_y + sy.
    """
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def to_w(su, sy, sv):
        wx = cx + su * ca - sv * sa
        wz = cz + su * sa + sv * ca
        return (wx, base_y + sy, wz)

    def pt(su, sy, sv):
        return scene.to_local(*to_w(su, sy, sv))

    u0 = float(uv_scale) if uv_scale is not None else (1.0 / scene.mesh.uv_meters)
    # 8 corners
    v000 = pt(sx0, sy0, sz0); v100 = pt(sx1, sy0, sz0)
    v110 = pt(sx1, sy1, sz0); v010 = pt(sx0, sy1, sz0)
    v001 = pt(sx0, sy0, sz1); v101 = pt(sx1, sy0, sz1)
    v111 = pt(sx1, sy1, sz1); v011 = pt(sx0, sy1, sz1)

    def quad(a, b, c, d, uw, vh, out_w):
        # a,b,c,d are already in local Blender coordinates
        la, lb, lc, ld = a, b, c, d
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        # world out -> local blender: (owx, -owz, owy)
        ol = (out_w[0], -out_w[2], out_w[1])
        if nx * ol[0] + ny * ol[1] + nz * ol[2] >= 0.0:
            pl = (a, b, c, d)
        else:
            pl = (a, d, c, b)
        idxs = [scene.mesh.add_vert(*p) for p in pl]
        scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (uw, 0), (uw, vh), (0, vh)], smooth=False)

    du = abs(sx1 - sx0) * u0
    dv = abs(sz1 - sz0) * u0
    dh = abs(sy1 - sy0) * u0
    # outward normals in world:
    nu_neg = (-ca, 0.0, -sa)
    nu_pos = (ca, 0.0, sa)
    nv_neg = (sa, 0.0, -ca)
    nv_pos = (-sa, 0.0, ca)
    # 6 faces
    quad(v010, v110, v111, v011, du, dv, (0.0, 1.0, 0.0))   # top (+Y)
    quad(v000, v100, v110, v010, du, dh, nv_neg)            # -V
    quad(v001, v101, v111, v011, du, dh, nv_pos)            # +V
    quad(v000, v001, v011, v010, dv, dh, nu_neg)            # -U
    quad(v100, v101, v111, v110, dv, dh, nu_pos)            # +U
    quad(v000, v100, v101, v001, du, dv, (0.0, -1.0, 0.0))  # bottom (-Y)


def add_fertiggarage_row(
    scene, name, cx, cz, bays, yaw_deg=0.0, bay_w=2.90, depth=5.20,
    wall_mat="plaster_cream_de", door_facing="front", skip_collider=False, collider_dx=0.0,
):
    """Build an authentic German Fertiggaragen row with stepped per-bay floor
    levels following the courtyard slope (precast concrete + stucco side/rear,
    GarageDoorSteelDE sectional doors strictly offset 0.028 m proud in front of
    recessed concrete backing, concrete thresholds, side piers & lintels, flat
    monolith roof with overhang and fascia, galvanized downspout). Deep buried
    skirt to y_bot = min(gmin, min(y_floor_bays)) - 0.95 -> zero levitation.
    """
    if door_facing == "back":
        yaw_deg = float(yaw_deg) + 180.0
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    L = bays * bay_w
    W = float(depth)
    hl = 0.5 * L
    hw = 0.5 * W
    v_front = -hw

    # Sample ground across full footprint for gmin / gmax
    gmin = 1e9
    gmax = -1e9
    for su in np.linspace(-hl, hl, bays * 2 + 1):
        for sv in np.linspace(-hw, hw, 5):
            wx = cx + su * ca - sv * sa
            wz = cz + su * sa + sv * ca
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = min(gmin, gy)
            gmax = max(gmax, gy)

    # Per-bay front elevation: examine ground along the bay front edge plus a
    # 15 cm apron lip just in front of the wall so every door sill sits cleanly
    # above its local cobble apron (never floating, never buried).
    y_floor_bays = []
    for b in range(bays):
        bu0 = -hl + b * bay_w
        bu1 = -hl + (b + 1) * bay_w
        vals = []
        for su in np.linspace(bu0, bu1, 9):
            for sv in (v_front, v_front - 0.15):
                wx = cx + su * ca - sv * sa
                wz = cz + su * sa + sv * ca
                vals.append(sample_ground_y(scene.fsb, wx, wz))
        y_floor_bays.append(max(vals) + 0.035)

    y_floor_max = max(y_floor_bays)
    y_floor_min = min(y_floor_bays)
    y_bot = min(gmin, y_floor_min) - 0.95
    body_h = 2.42
    y_lintel = y_floor_max + body_h
    roof_h = 0.16
    y_roof = y_lintel + roof_h

    return _build_fertiggarage_row_clean(
        scene, name, cx, cz, yaw_deg, bays, bay_w, W, wall_mat,
        gmin, gmax, y_floor_bays, y_bot, body_h, y_lintel, roof_h, y_roof,
        skip_collider=skip_collider, collider_dx=collider_dx,
    )


def _build_fertiggarage_row_clean(scene, name, cx, cz, yaw_deg, bays, bay_w, W, wall_mat,
                                  gmin, gmax, y_floor_bays, y_bot, body_h, y_lintel, roof_h, y_roof,
                                  skip_collider=False, collider_dx=0.0):
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    hl = 0.5 * bays * bay_w
    hw = 0.5 * W
    v_front = -hw
    v_back = +hw

    def w_pt(su, sy, sv):
        return (cx + su * ca - sv * sa, sy, cz + su * sa + sv * ca)

    def emit_quad_world(a, b, c, d, mat, uw, vh, out_w, uv_rect=None):
        la = scene.to_local(*a); lb = scene.to_local(*b)
        lc = scene.to_local(*c); ld = scene.to_local(*d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        ol = (out_w[0], -out_w[2], out_w[1])
        flipped = (nx * ol[0] + ny * ol[1] + nz * ol[2] < 0.0)
        pl = (a, d, c, b) if flipped else (a, b, c, d)
        if uv_rect is not None:
            u0, v0, u1, v1 = uv_rect
            base_uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            if flipped:
                base_uv = [base_uv[0], base_uv[3], base_uv[2], base_uv[1]]
            uvs = base_uv
        else:
            uvs = [(0, 0), (uw, 0), (uw, vh), (0, vh)]
        idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pl]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    def obox(su0, su1, sy0, sy1, sv0, sv1, mat):
        _oriented_box(scene, cx, cz, yaw_deg, 0.0, su0, sy0, sv0, su1, sy1, sv1, mat)

    # 1) Rear & side walls (solid concrete backing)
    obox(-hl, hl, y_bot, y_lintel, v_back - 0.22, v_back, "concrete_conc")
    obox(-hl, -hl + 0.22, y_bot, y_lintel, v_front, v_back, "concrete_conc")
    obox(hl - 0.22, hl, y_bot, y_lintel, v_front, v_back, "concrete_conc")

    # 2) Interior partition piers between bays (concrete, thickness 0.20 m)
    for b in range(1, bays):
        u_p = -hl + b * bay_w
        obox(u_p - 0.10, u_p + 0.10, y_bot, y_lintel, v_front + 0.18, v_back - 0.22, "concrete_conc")

    # 3) Front bays: per-bay stepped floor levels, recessed concrete backing,
    #    concrete threshold, stucco piers reaching full lintel height, and
    #    GarageDoorSteelDE strictly offset in front of solid concrete backing.
    n_vec = (sa, 0.0, -ca)  # outward -V normal in world
    uv_m = scene.mesh.uv_meters
    for b in range(bays):
        y_floor = float(y_floor_bays[b])
        u0 = -hl + b * bay_w + 0.10
        u1 = -hl + (b + 1) * bay_w - 0.10
        uc = 0.5 * (u0 + u1)
        bw = u1 - u0

        # Concrete backing wall recessed 0.12 m behind front plane (solid wall face!)
        obox(u0, u1, y_bot, y_lintel, v_front + 0.12, v_front + 0.22, "concrete_conc")

        # Concrete garage threshold / floor apron band under the doorway
        obox(u0, u1, y_bot, y_floor + 0.002, v_front, v_front + 0.14, "concrete_conc")

        # Side concrete reveal jambs (from recessed backing to front plane)
        obox(u0, u0 + 0.07, y_bot, y_lintel, v_front, v_front + 0.14, "plaster_grey_de")
        obox(u1 - 0.07, u1, y_bot, y_lintel, v_front, v_front + 0.14, "plaster_grey_de")

        # Front lintel fascia above doorway (stucco at front plane, above door top)
        door_top = y_floor + 2.06
        obox(u0, u1, door_top + 0.06, y_lintel, v_front, v_front + 0.24, wall_mat)
        # Concrete lintel beam lip over door opening
        obox(u0 - 0.02, u1 + 0.02, door_top, door_top + 0.09, v_front - 0.025, v_front + 0.14, "concrete_conc")

        # Stucco side pier strips on front face (left/right of each bay, cleanly OUTSIDE opening)
        for pu0, pu1 in ((-hl + b * bay_w, u0), (u1, -hl + (b + 1) * bay_w)):
            if pu1 - pu0 > 0.04:
                obox(pu0, pu1, y_bot, y_lintel, v_front, v_front + 0.16, wall_mat)

        # GarageDoorSteelDE panel: strictly OFFSET 0.028 m IN FRONT of recessed concrete backing
        # (backing face at v_front + 0.12; door panel at v_front + 0.092 -> 0.028 m proud; zero stucco covers it!)
        d_v = v_front + 0.092
        p_bl = w_pt(u0 + 0.07, y_floor + 0.012, d_v)
        p_br = w_pt(u1 - 0.07, y_floor + 0.012, d_v)
        p_tr = w_pt(u1 - 0.07, door_top - 0.02, d_v)
        p_tl = w_pt(u0 + 0.07, door_top - 0.02, d_v)
        # Exact 0..1 single-panel UV fit for GarageDoorSteelDE
        emit_quad_world(p_bl, p_br, p_tr, p_tl, "GarageDoorSteelDE",
                        bw - 0.14, door_top - y_floor - 0.032, n_vec, uv_rect=(0.02, 0.02, 0.98, 0.98))

        # Horizontal sectional ribs (GalvSteelDE) proud in front of door panel
        for k in range(1, 6):
            yr = y_floor + (door_top - y_floor) * (k / 6.0)
            _oriented_box(scene, cx, cz, yaw_deg, 0.0,
                          u0 + 0.10, yr - 0.018, d_v - 0.022,
                          u1 - 0.10, yr + 0.018, d_v - 0.004, "GalvSteelDE")
        # Center vertical lock bar / handle (GalvSteelDE) proud
        _oriented_box(scene, cx, cz, yaw_deg, 0.0,
                      uc - 0.045, y_floor + 0.40, d_v - 0.032,
                      uc + 0.045, y_floor + 0.70, d_v - 0.006, "GalvSteelDE")

    # 4) Roof slab with overhang 0.22 m all around + fascia trim
    ov = 0.22
    obox(-hl - ov, hl + ov, y_lintel, y_roof, v_front - ov, v_back + 0.10, "plaster_grey_de")
    obox(-hl - ov + 0.08, hl + ov - 0.08, y_roof, y_roof + 0.025, v_front - ov + 0.08, v_back + 0.02, "roof_metal_de")
    obox(-hl - ov, hl + ov, y_lintel - 0.05, y_roof + 0.03, v_front - ov - 0.04, v_front - ov, "plinth_dark_de")
    obox(-hl - ov, hl + ov, y_lintel - 0.04, y_roof + 0.03, v_back + 0.08, v_back + 0.12, "plinth_dark_de")
    obox(-hl - ov - 0.03, -hl - ov, y_lintel - 0.04, y_roof + 0.03, v_front - ov, v_back + 0.12, "plinth_dark_de")
    obox(hl + ov, hl + ov + 0.03, y_lintel - 0.04, y_roof + 0.03, v_front - ov, v_back + 0.12, "plinth_dark_de")

    # 5) Galvanized rainwater downspout at one end corner (vertical pipe grounded)
    ds_u = hl - 0.12
    ds_v = v_front - 0.06
    ds_pos = scene.to_local(*w_pt(ds_u, gmin - 0.15, ds_v))
    scene.mesh.add_cylinder_world(ds_pos[0], ds_pos[1], y_bot - scene.anchor_y, y_roof - scene.anchor_y,
                                  0.045, "GalvSteelDE", segs=8, cap_top=True)

    # 6) SpandrelPanelDE + THA7WindowAtlasDE roofline transom on rear wall
    back_n = (-sa, 0.0, ca)  # outward +V
    for ri in range(2):
        ru0 = -hl + 0.35 + ri * 1.15
        if ru0 + 0.85 > hl - 0.30:
            break
        py0 = y_lintel - 0.52
        py1 = y_lintel - 0.12
        emit_quad_world(
            w_pt(ru0, py0, v_back + 0.028), w_pt(ru0 + 0.85, py0, v_back + 0.028),
            w_pt(ru0 + 0.85, py1, v_back + 0.028), w_pt(ru0, py1, v_back + 0.028),
            "SpandrelPanelDE", 0.85 / uv_m, 0.40 / uv_m, back_n,
        )
        wy0 = y_lintel - 1.05
        wy1 = y_lintel - 0.62
        emit_quad_world(
            w_pt(ru0 + 0.10, wy0, v_back + 0.030), w_pt(ru0 + 0.75, wy0, v_back + 0.030),
            w_pt(ru0 + 0.75, wy1, v_back + 0.030), w_pt(ru0 + 0.10, wy1, v_back + 0.030),
            "THA7WindowAtlasDE", 0.65 / uv_m, 0.43 / uv_m, back_n, uv_rect=(0.05, 0.05, 0.45, 0.95),
        )

    # 7) Collision box + telemetry
    if not skip_collider:
        scene.register_collision_box(
            f"{scene.name}_{name}", "garage", cx + float(collider_dx), cz, hl * 2.0, W, yaw_deg, gmin, y_roof - gmin,
        )
    MZ13_14_TELEMETRY["garages"].append({
        "name": name, "cx": round(cx, 2), "cz": round(cz, 2), "bays": int(bays),
        "yaw": round(yaw_deg, 1), "gmin": round(gmin, 3), "gmax": round(gmax, 3),
        "y_floor_bays": [round(float(v), 3) for v in y_floor_bays],
        "y_lintel": round(float(y_lintel), 3), "y_roof": round(float(y_roof), 3),
    })


# ==============================================================================
# 5. Bicycle Parking Shelter (Fahrradunterstand) & Mulltonnenbox
# ==============================================================================

def add_bike_shelter(scene, name, cx, cz, yaw_deg=0.0, L=4.6, W=2.0):
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    hl, hw = 0.5 * L, 0.5 * W

    gmin = 1e9
    gmax = -1e9
    for su in np.linspace(-hl, hl, 5):
        for sv in np.linspace(-hw, hw, 3):
            wx = cx + su * ca - sv * sa
            wz = cz + su * sa + sv * ca
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = min(gmin, gy)
            gmax = max(gmax, gy)
    y_floor = gmax + 0.03
    y_pad_bot = gmin - 0.95
    y_post_top_back = y_floor + 2.45
    y_post_top_front = y_floor + 2.22  # mono-pitch slope toward courtyard

    def w2l(su, sy, sv):
        return scene.to_local(cx + su * ca - sv * sa, sy, cz + su * sa + sv * ca)

    # Concrete pad base (buried)
    _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl - 0.10, y_pad_bot, -hw - 0.08, hl + 0.10, y_floor, hw + 0.08, "concrete_conc")

    # 4 posts buried to y_pad_bot
    for pu in (-hl + 0.14, hl - 0.14):
        for pv in (-hw + 0.14, hw - 0.14):
            pt = w2l(pu, 0.0, pv)
            top_y = (y_post_top_back if pv > 0 else y_post_top_front) - scene.anchor_y
            scene.mesh.add_cylinder_world(pt[0], pt[1], y_pad_bot - scene.anchor_y, top_y,
                                          0.045, "plinth_dark_de", segs=8, cap_top=True)

    # Mono-pitch canopy roof slab
    for k in range(2):
        y0 = y_post_top_front + (0.02 if k == 0 else -0.08)
        y1 = y_post_top_back + (0.02 if k == 0 else -0.08)
        s = 0.06 if k == 0 else 0.10  # overhang
        p00 = scene.to_local(cx + (-hl - s) * ca - (-hw - s) * sa, y0, cz + (-hl - s) * sa + (-hw - s) * ca)
        p10 = scene.to_local(cx + (hl + s) * ca - (-hw - s) * sa, y0, cz + (hl + s) * sa + (-hw - s) * ca)
        p11 = scene.to_local(cx + (hl + s) * ca - (hw + 0.12) * sa, y1, cz + (hl + s) * sa + (hw + 0.12) * ca)
        p01 = scene.to_local(cx + (-hl - s) * ca - (hw + 0.12) * sa, y1, cz + (-hl - s) * sa + (hw + 0.12) * ca)
        pts = (p00, p10, p11, p01)
        if k == 0:
            # top upward winding check
            e1 = (p10[0] - p00[0], p10[1] - p00[1])
            e2 = (p01[0] - p00[0], p01[1] - p00[1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                pts = (p00, p01, p11, p10)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "plaster_grey_de",
                                uvs=[(0, 0), (L / 2.0, 0), (L / 2.0, W / 2.0), (0, W / 2.0)], smooth=False)
            # add slight thickness by emitting underside reversed
            pts_u = (pts[0], pts[3], pts[2], pts[1])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_u], "plinth_dark_de",
                                uvs=[(0, 0), (0, W / 2.0), (L / 2.0, W / 2.0), (L / 2.0, 0)], smooth=False)
    # Timber fascia beam along front (-V)
    _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl - 0.05, y_post_top_front - 0.10, -hw - 0.12,
                  hl + 0.05, y_post_top_front + 0.02, -hw - 0.06, "block_warm_de")

    # 4 galvanized bike U-hoops anchored into pad
    n_hoops = 4
    for k in range(n_hoops):
        hu = -hl + 0.62 + (L - 1.24) * k / max(1, n_hoops - 1)
        hv = 0.0
        pL = w2l(hu, 0.0, hv - 0.28)
        pR = w2l(hu, 0.0, hv + 0.28)
        scene.mesh.add_cylinder_world(pL[0], pL[1], y_pad_bot - scene.anchor_y, y_floor + 0.78 - scene.anchor_y,
                                      0.022, "GalvSteelDE", segs=6, cap_top=True)
        scene.mesh.add_cylinder_world(pR[0], pR[1], y_pad_bot - scene.anchor_y, y_floor + 0.78 - scene.anchor_y,
                                      0.022, "GalvSteelDE", segs=6, cap_top=True)
        # Top cross-bar
        _oriented_box(scene, cx, cz, yaw_deg, 0.0, hu - 0.022, y_floor + 0.74, hv - 0.28,
                      hu + 0.022, y_floor + 0.78, hv + 0.28, "GalvSteelDE")

    # Timber vertical-slat back windbreak screen along +V side, grounded with buried skirt
    n_slats = max(4, int(L / 0.32))
    for k in range(n_slats):
        su = -hl + 0.18 + (L - 0.36) * k / max(1, n_slats - 1)
        _oriented_box(scene, cx, cz, yaw_deg, 0.0, su - 0.075, y_pad_bot, hw - 0.04,
                      su + 0.075, y_floor + 1.35, hw, "block_warm_de")

    scene.register_collision_box(f"{scene.name}_{name}", "bike_shelter", cx, cz, L, W, yaw_deg, gmin, 2.45)
    MZ13_14_TELEMETRY["bike_shelters"].append({"name": name, "cx": round(cx, 2), "cz": round(cz, 2), "yaw": round(yaw_deg, 1)})


def add_muelltonnenbox(scene, name, cx, cz, yaw_deg=0.0, L=3.6, W=1.45):
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    hl, hw = 0.5 * L, 0.5 * W

    gmin = 1e9
    gmax = -1e9
    for su in np.linspace(-hl, hl, 5):
        for sv in np.linspace(-hw, hw, 3):
            wx = cx + su * ca - sv * sa
            wz = cz + su * sa + sv * ca
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = min(gmin, gy)
            gmax = max(gmax, gy)
    y_floor = gmax + 0.02
    y_bot = gmin - 0.92
    H = 1.38

    # Concrete slab pad
    _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl - 0.06, y_bot, -hw - 0.05, hl + 0.06, y_floor, hw + 0.05, "concrete_conc")

    # 4 corner + 2 mid anthracite steel posts
    post_us = [-hl + 0.06, 0.0, hl - 0.06]
    for pu in post_us:
        for pv in (-hw + 0.06, hw - 0.06):
            p = scene.to_local(cx + pu * ca - pv * sa, 0.0, cz + pu * sa + pv * ca)
            scene.mesh.add_cylinder_world(p[0], p[1], y_bot - scene.anchor_y, y_floor + H - scene.anchor_y,
                                          0.042, "plinth_dark_de", segs=8, cap_top=True)

    # Back wall timber slats (+V) and one side (-U)
    for k in range(6):
        yy = y_floor + 0.18 + k * 0.20
        _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl + 0.05, yy, hw - 0.04,
                      hl - 0.05, yy + 0.13, hw, "block_warm_de")
        _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl, yy, -hw + 0.05,
                      -hl + 0.04, yy + 0.13, hw - 0.06, "block_warm_de")

    # Top frame rails + mono-pitch cover roof
    _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl, y_floor + H - 0.08, -hw, hl, y_floor + H, -hw + 0.08, "plinth_dark_de")
    _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl, y_floor + H + 0.06, hw - 0.08, hl, y_floor + H + 0.14, hw, "plinth_dark_de")
    _oriented_box(scene, cx, cz, yaw_deg, 0.0, -hl - 0.08, y_floor + H - 0.02, -hw - 0.10,
                  hl + 0.08, y_floor + H + 0.08, hw + 0.08, "plaster_grey_de")

    # 4 German 240L wheeled bins inside (Restmull dark grey, Papier blue, Wertstoff yellow, Biotonne brown)
    bin_colors = [
        (0.16, 0.17, 0.19),  # Restmull
        (0.14, 0.34, 0.62),  # Papier (blue)
        (0.76, 0.62, 0.10),  # Wertstoff (yellow)
        (0.34, 0.20, 0.12),  # Biotonne (brown)
    ]
    inner_L = L - 0.24
    for bi in range(4):
        b_cx = cx + (-hl + 0.24 + inner_L * (bi + 0.5) / 4.0) * ca - 0.02 * sa
        b_cz = cz + (-hl + 0.24 + inner_L * (bi + 0.5) / 4.0) * sa + (-0.02) * ca
        mat_key = f"MZ13BinCol_{bi}"
        scene.mat_bank.register_solid_mat(mat_key, bin_colors[bi], roughness=0.62, metallic=0.0, spec=0.30)
        # Bin body
        _oriented_box(scene, b_cx, b_cz, yaw_deg, 0.0, -0.24, y_floor + 0.10, -0.26, 0.24, y_floor + 0.90, 0.26, mat_key)
        # Sloped lid (two stacked boxes or proud cap)
        _oriented_box(scene, b_cx, b_cz, yaw_deg, 0.0, -0.27, y_floor + 0.90, -0.29, 0.27, y_floor + 1.03, 0.27, mat_key)
        _oriented_box(scene, b_cx, b_cz, yaw_deg, 0.0, -0.25, y_floor + 1.03, 0.04, 0.25, y_floor + 1.08, 0.24, "plinth_dark_de")
        # Grounded wheel base skid blocks (dark rubber) extending to buried base so
        # every bin+wheels forms a grounded connected component (zero float gap).
        _oriented_box(scene, b_cx, b_cz, yaw_deg, 0.0, -0.20, y_bot, -0.27, -0.11, y_floor + 0.10, -0.20, "plinth_dark_de")
        _oriented_box(scene, b_cx, b_cz, yaw_deg, 0.0, 0.11, y_bot, -0.27, 0.20, y_floor + 0.10, -0.20, "plinth_dark_de")

    scene.register_collision_box(f"{scene.name}_{name}", "bin_box", cx, cz, L, W, yaw_deg, gmin, H + 0.14)
    MZ13_14_TELEMETRY["bin_boxes"].append({"name": name, "cx": round(cx, 2), "cz": round(cz, 2), "yaw": round(yaw_deg, 1)})


# ==============================================================================
# 6. Grounded Botanical Hedge (dark core + anchored alphaMode="MASK" leaf cards)
# ==============================================================================

def add_grounded_hedge(scene, pts_xz, height=1.02, width=0.68, seed=42, spacing=0.52):
    """Dense continuous trimmed Hessian privet hedge built EXCLUSIVELY from
    overlapping alphaMode="MASK" botanical leaf cards (zero solid opaque box
    core). Vertical double-sided card layers on both sides + perpendicular
    cross-blades + organic tilted crown cards, every card bottom extending
    down to buried ground level (-0.20 m) so no component ever floats.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, wx, wz)
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return
    n_s = len(samples)
    leaf_mats = ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE")

    def local_min_ground(px, pz, half_extent):
        vals = [sample_ground_y(scene.fsb, px, pz)]
        for ox, oz in ((half_extent, 0.0), (-half_extent, 0.0), (0.0, half_extent), (0.0, -half_extent)):
            vals.append(sample_ground_y(scene.fsb, px + ox, pz + oz))
        return min(vals)

    def card(u_vec, v_vec, half_u, half_v, mat_c, top_w, bot_w):
        scene.add_foliage_card(scene.to_local(top_w[0], top_w[1], top_w[2]),
                               u_vec, v_vec, half_u, half_v, mat_name=mat_c)
        bot_w = bot_w if bot_w is not None else top_w

    # 1) Vertical double-sided side layers along both faces of the hedge
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        tang_yaw = math.atan2(uz, ux)
        for side in (-1.0, 1.0):
            for layer in (0.0, 1.0):
                lat = side * (0.5 * width * (0.82 + 0.16 * layer) + rng.uniform(-0.04, 0.04))
                px = wx + nx * lat + ux * rng.uniform(-0.18, 0.18)
                pz = wz + nz * lat + uz * rng.uniform(-0.18, 0.18)
                mg = local_min_ground(px, pz, 0.22)
                y_bot = mg - 0.20
                top_y = gy + height * rng.uniform(0.84, 1.04 if layer == 0.0 else 1.10)
                hh = max(0.45, top_y - y_bot)
                cy = y_bot + 0.5 * hh
                yaw_c = tang_yaw + rng.uniform(-0.20, 0.20)
                u_vec = (math.cos(yaw_c), math.sin(yaw_c), 0.0)
                v_vec = (0.0, 0.0, 1.0)
                half_u = rng.uniform(0.42, 0.62)
                mat_c = leaf_mats[(idx + (0 if side < 0 else 1) + int(layer)) % 2]
                scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                                       half_u, 0.5 * hh, mat_name=mat_c)

    # 2) Perpendicular cross-blades at every station for solid organic depth
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        perp_yaw = math.atan2(nz, nx)
        for kx, kt in ((0.0, 1.05), (-0.15, 0.94), (0.15, 0.94)):
            px = wx + ux * kx
            pz = wz + uz * kx
            mg = local_min_ground(px, pz, 0.28)
            y_bot = mg - 0.20
            top_y = gy + height * kt * rng.uniform(0.92, 1.05)
            hh = max(0.45, top_y - y_bot)
            cy = y_bot + 0.5 * hh
            yaw_c = perp_yaw + rng.uniform(-0.16, 0.16)
            u_vec = (math.cos(yaw_c), math.sin(yaw_c), 0.0)
            v_vec = (0.0, 0.0, 1.0)
            half_u = width * rng.uniform(0.46, 0.56)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(round(abs(kx) * 100))) % 2 == 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                                   half_u, 0.5 * hh, mat_name=mat_c)

    # 3) Organic tilted crown cards along the full top ridge
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        for j in range(2):
            px = wx + nx * rng.uniform(-0.16, 0.16) + ux * rng.uniform(-0.12, 0.12)
            pz = wz + nz * rng.uniform(-0.16, 0.16) + uz * rng.uniform(-0.12, 0.12)
            mg = local_min_ground(px, pz, 0.30)
            y_bot = mg - 0.20
            top_y = gy + height * rng.uniform(0.96, 1.08)
            hh = max(0.50, top_y - y_bot)
            cy = y_bot + 0.5 * hh
            yaw_c = rng.uniform(0.0, math.tau)
            tilt_c = rng.uniform(-0.20, 0.20)
            cyw, syw = math.cos(yaw_c), math.sin(yaw_c)
            ct, st_ = math.cos(tilt_c), math.sin(tilt_c)
            u_vec = (cyw * ct, syw * ct, st_)
            v_vec = (-syw * 0.25, cyw * 0.25, 0.96)
            half_u = width * rng.uniform(0.52, 0.68)
            mat_c = leaf_mats[(idx + j) % 2]
            scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                                   half_u, 0.5 * hh, mat_name=mat_c)

    # 4) End caps at both hedge ends
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        end_yaw = math.atan2(nz, nx)
        for ox in (-0.10, 0.10):
            px = wx + ux * sgn * 0.05 + nx * ox
            pz = wz + uz * sgn * 0.05 + nz * ox
            mg = local_min_ground(px, pz, 0.28)
            y_bot = mg - 0.20
            top_y = gy + height * rng.uniform(0.92, 1.04)
            hh = max(0.45, top_y - y_bot)
            cy = y_bot + 0.5 * hh
            yaw_c = end_yaw + rng.uniform(-0.22, 0.22)
            u_vec = (math.cos(yaw_c), math.sin(yaw_c), 0.0)
            v_vec = (0.0, 0.0, 1.0)
            scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                                   width * 0.56, 0.5 * hh, mat_name="BotanicalLeafMaskDE")

    MZ13_14_TELEMETRY["hedges"].append({"p0": [round(pts[0][0], 1), round(pts[0][1], 1)],
                                        "p1": [round(pts[-1][0], 1), round(pts[-1][1], 1)],
                                        "stations": int(n_s),
                                        "len_m": round(sum(math.hypot(pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1]) for i in range(len(pts)-1)), 1),
                                        "solid_core": False})


# ==============================================================================
# 7. Native Trees (prefix mz13_14_tree_*, 0 baked 3D trees in GLB)
# ==============================================================================

def add_mz13_14_tree(scene, idx, pos_xz, species="linden", scale=0.80, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} on live asphalt: ({wx}, {wz})")
    if not (BBOX[0] + 0.5 <= wx <= BBOX[1] - 0.5 and BBOX[2] + 0.5 <= wz <= BBOX[3] - 0.5):
        raise RuntimeError(f"Tree {idx} outside bbox: ({wx}, {wz})")
    tid = f"mz13_14_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 8. Build Full MZ-13/14 Scene
# ==============================================================================

def build_scene():
    scene = MapScene(
        name="bz_mz13_14_rd_fea_detail",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz13_14] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ------------------------------------------------------------------
    # A) Wave-free beveled BordsteinGranitDE curbs & warm-grey paver (paver_warm_de)
    # ------------------------------------------------------------------
    # Warm-grey German concrete paver PBR (#8A8780) from rectangular_paving albedo
    # mean RGB (127.3, 108.2, 85.6) * tint (1.084, 1.248, 1.4953).
    scene.mat_bank._tex_specs["paver_warm_de"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }

    # K1: east edge of NS road (exact FSB mat3/mat10 boundary, z=-290..-214; pts run S->N)
    k1_pts = [
        (396.00, -290.0), (396.00, -288.0), (395.95, -286.0), (395.95, -284.0),
        (395.95, -282.0), (395.95, -280.0), (395.95, -278.0), (395.95, -276.0),
        (395.90, -274.0), (395.90, -272.0), (395.90, -270.0), (395.90, -268.0),
        (395.90, -266.0), (395.90, -264.0), (395.90, -262.0), (395.85, -260.0),
        (395.85, -258.0), (395.85, -256.0), (395.85, -254.0), (395.85, -252.0),
        (395.85, -250.0), (395.82, -248.0), (395.80, -246.0), (395.80, -244.0),
        (395.80, -242.0), (395.80, -240.0), (395.80, -238.0), (395.77, -236.0),
        (395.75, -234.0), (395.72, -232.0), (395.70, -230.0), (395.67, -228.0),
        (395.65, -226.0), (395.62, -224.0), (395.60, -222.0), (395.57, -220.0),
        (395.55, -218.0), (395.52, -216.0), (395.50, -214.0),
    ]
    # K2: west edge of branch road (exact FSB mat7/mat2 boundary, z=-266..-176; pts run S->N)
    k2_tab = {
        -266: 529.81, -264: 530.29, -262: 530.75, -260: 531.23, -258: 531.71,
        -256: 532.19, -254: 532.67, -252: 533.15, -250: 533.63, -248: 534.11,
        -246: 534.59, -244: 535.07, -242: 535.55, -240: 536.03, -238: 536.51,
        -236: 536.99, -234: 537.47, -232: 537.95, -230: 538.43, -228: 538.89,
        -226: 539.37, -224: 539.83, -222: 540.41, -220: 541.09, -218: 541.69,
        -216: 542.21, -214: 542.71, -212: 543.23, -210: 543.73, -208: 544.25,
        -206: 544.75, -204: 545.27, -202: 545.71, -200: 546.15, -198: 546.61,
        -196: 547.05, -194: 547.49, -192: 547.93, -190: 548.37, -188: 548.81,
        -186: 549.25, -184: 549.69, -182: 550.13, -180: 550.57, -178: 551.01,
        -176: 551.37,
    }
    k2_pts = [(k2_tab[z], float(z)) for z in range(-266, -175, 2)]
    # K3: south edge of Rudolf-Diesel-Str. (exact road-edge + 10 mm, x=518..545.5, pts run W->E)
    k3_tab = [
        (518.0, -167.242), (520.0, -167.261), (522.0, -167.271), (524.0, -167.282),
        (526.0, -167.292), (528.0, -167.302), (530.0, -167.312), (532.0, -167.322),
        (534.0, -167.333), (536.0, -167.343), (538.0, -167.353), (540.0, -167.367),
        (542.0, -167.387), (544.0, -167.403), (545.5, -167.409),
    ]
    k3_pts = [(x, z + 0.010) for x, z in k3_tab]
    add_smooth_curb_and_footpath(
        scene, k1_pts, side=-1.0, foot_w=1.55, curb_w=0.16, clear=0.036, cap=0.044,
        paver="paver_warm_de", style="BordsteinGranitDE", name="K1_ns_road_east",
    )
    add_smooth_curb_and_footpath(
        scene, k2_pts, side=+1.0, foot_w=1.86, curb_w=0.16, clear=0.036, cap=0.044,
        paver="paver_warm_de", style="BordsteinGranitDE", name="K2_branch_road_west",
    )
    add_smooth_curb_and_footpath(
        scene, k3_pts, side=+1.0, foot_w=1.32, curb_w=0.16, clear=0.036, cap=0.044,
        paver="paver_warm_de", style="BordsteinGranitDE", name="K3_rds_north_south",
    )

    # ------------------------------------------------------------------
    # B) Flush cobble courtyard driveways (<= +0.022 m above FSB) + road ramps
    # ------------------------------------------------------------------
    add_flush_cobble_apron(scene, (448.2, 466.4, -289.0, -262.0), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A1_cobble_court")
    add_flush_cobble_apron(scene, (448.2, 466.4, -262.0, -248.9), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A1_cobble_south")
    add_flush_cobble_apron(scene, (444.9, 448.6, -276.0, -257.6), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A1_link_1c")
    add_flush_cobble_apron(scene, (466.2, 468.8, -276.0, -268.0), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A1_link_1b")
    add_flush_cobble_apron(scene, (486.6, 492.2, -289.5, -248.0), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A2_alley_1b_1a")
    add_flush_cobble_apron(scene, (512.7, 526.8, -266.0, -226.0), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A3_cobble_court")
    add_flush_cobble_apron(scene, (420.2, 427.9, -291.0, -251.0), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="A5_cobble_west1c")
    # P4 (FG5 3-bay): merged forecourt from garage doors (+Z front at z=-181.9)
    # across bare yard and down the FSB verge bank to 3 cm short of RDS asphalt.
    add_flush_cobble_apron(scene, (531.8, 543.6, -193.4, -174.7), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="P4_cobble_rd1")
    add_flush_ramp_mouth(
        scene,
        z_or_x_list=[531.8, 533.5, 535.0, 536.5, 538.0, 539.5, 541.0, 542.0, 543.0, 543.6],
        edge_pts=[-172.922, -172.932, -172.938, -172.942, -172.947, -172.956, -172.965, -172.972, -172.976, -172.980],
        inner_edge=-174.7, along_x=False, grid_step=0.45, name="P4_ramp_rds",
    )
    # P5 (FG4 4-bay, doors now face -X to east road): forecourt + ramp mouth
    add_flush_cobble_apron(scene, (646.6, 660.2, -276.2, -247.0), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="P5_cobble_rds2")
    p5_zs = [-267, -266, -265, -264, -263, -262, -261, -260, -259, -258, -257, -256, -255, -254]
    p5_edges = [644.676, 644.732, 644.788, 644.844, 644.900, 644.956, 645.012, 645.068,
                645.124, 645.180, 645.236, 645.292, 645.348, 645.404]
    add_flush_ramp_mouth(
        scene, z_or_x_list=p5_zs, edge_pts=p5_edges,
        inner_edge=646.6, along_x=True, grid_step=0.45, name="P5_ramp_e_road",
    )
    # P6 (FG6 4-bay): forecourt + ramp mouth to west road
    add_flush_cobble_apron(scene, (630.6, 639.3, -275.0, -252.8), mat="cobble_cool_de", grid_step=5.0, lift=0.020, name="P6_cobble_rds2_e")
    p6_zs = [-270, -269, -268, -267, -266, -265, -264, -263, -262, -261, -260, -259, -258]
    p6_edges = [640.514, 640.571, 640.627, 640.683, 640.738, 640.793, 640.844, 640.895,
                640.946, 640.999, 641.055, 641.111, 641.167]
    add_flush_ramp_mouth(
        scene, z_or_x_list=p6_zs, edge_pts=p6_edges,
        inner_edge=639.3, along_x=True, grid_step=0.45, name="P6_ramp_w_road",
    )

    # ------------------------------------------------------------------
    # C) Low sandstone/concrete retaining walls (Natursteinmauer)
    # ------------------------------------------------------------------
    add_low_retaining_wall(scene, [(448.6, -288.9), (452.1, -288.9)], thickness=0.32, top_offset=0.22, min_height=0.46, name="wall_A1_n_w")
    add_low_retaining_wall(scene, [(466.3, -288.9), (467.6, -288.9)], thickness=0.32, top_offset=0.22, min_height=0.46, name="wall_A1_n_e")
    add_low_retaining_wall(scene, [(513.6, -265.4), (515.2, -265.4)], thickness=0.32, top_offset=0.22, min_height=0.46, name="wall_A3_n_w")
    add_low_retaining_wall(scene, [(525.2, -265.4), (526.6, -265.4)], thickness=0.32, top_offset=0.22, min_height=0.46, name="wall_A3_n_e")

    # ------------------------------------------------------------------
    # D) German Fertiggaragen Courtyard Rows (17 bays total, per-bay stepped floors)
    # ------------------------------------------------------------------
    add_fertiggarage_row(scene, "FG1_A1_3bay", 459.4, -276.8, bays=3, yaw_deg=0.0, bay_w=2.90, depth=5.2,
                         wall_mat="plaster_cream_de")
    add_fertiggarage_row(scene, "FG1b_A1_2bay", 460.7, -265.8, bays=2, yaw_deg=0.0, bay_w=2.90, depth=4.2,
                         wall_mat="plaster_warm_de")
    add_fertiggarage_row(scene, "FG2_A3_3bay", 519.8, -238.8, bays=3, yaw_deg=0.0, bay_w=2.90, depth=5.2,
                         wall_mat="plaster_cream_de")
    add_fertiggarage_row(scene, "FG3_P2_2bay", 424.8, -282.8, bays=2, yaw_deg=90.0, bay_w=2.90, depth=3.8,
                         wall_mat="plaster_grey_de")
    # FG4 doors face -X (west) toward the east road; collider shifted +0.6 m X so
    # the welded forecourt+garage component stays centered on its collider box.
    add_fertiggarage_row(scene, "FG4_P5_4bay", 653.8, -270.0, bays=4, yaw_deg=90.0, bay_w=2.90, depth=5.2,
                         wall_mat="plaster_cream_de", door_facing="back", collider_dx=0.6)
    add_fertiggarage_row(scene, "FG5_P4_3bay", 537.5, -184.5, bays=3, yaw_deg=0.0, bay_w=2.90, depth=5.2,
                         wall_mat="plaster_warm_de", door_facing="back")
    # FG6 doors face +X (east) toward the west road; collider center shifted +0.6 m X
    # so the merged forecourt+ramp+garage component aligns within 0.9 m of its box.
    add_fertiggarage_row(scene, "FG6_P6_4bay", 634.4, -264.2, bays=4, yaw_deg=90.0, bay_w=2.90, depth=5.2,
                         wall_mat="plaster_grey_de", collider_dx=0.6)

    # ------------------------------------------------------------------
    # E) Bicycle parking shelters & Mulltonnenboxen
    # ------------------------------------------------------------------
    add_bike_shelter(scene, "BS1_A3", 520.0, -257.2, yaw_deg=0.0, L=4.6, W=2.0)
    add_bike_shelter(scene, "BS2_A1", 455.0, -286.6, yaw_deg=0.0, L=4.6, W=2.0)
    add_bike_shelter(scene, "BS3_P5", 658.8, -264.5, yaw_deg=90.0, L=4.6, W=2.0)
    add_bike_shelter(scene, "BS4_P4", 534.8, -190.4, yaw_deg=0.0, L=4.4, W=2.0)
    add_bike_shelter(scene, "BS5_P2", 424.2, -268.0, yaw_deg=90.0, L=4.4, W=1.9)

    add_muelltonnenbox(scene, "MB1_A3", 520.0, -250.6, yaw_deg=0.0, L=3.6, W=1.45)
    add_muelltonnenbox(scene, "MB2_A1", 462.4, -286.6, yaw_deg=0.0, L=3.4, W=1.45)
    add_muelltonnenbox(scene, "MB3_P5", 654.0, -261.0, yaw_deg=0.0, L=3.6, W=1.45)
    add_muelltonnenbox(scene, "MB4_P4", 540.4, -190.6, yaw_deg=90.0, L=3.4, W=1.45)
    add_muelltonnenbox(scene, "MB5_P2", 424.8, -257.8, yaw_deg=90.0, L=3.4, W=1.45)

    # ------------------------------------------------------------------
    # F) Dense Continuous Trimmed Hedges (grounded alphaMode="MASK")
    # ------------------------------------------------------------------
    add_grounded_hedge(scene, [(452.6, -288.4), (466.2, -288.4)], height=0.96, width=0.60, seed=1301)
    add_grounded_hedge(scene, [(466.8, -287.8), (466.8, -281.2)], height=0.94, width=0.58, seed=1302)
    add_grounded_hedge(scene, [(514.4, -265.0), (514.4, -260.2)], height=0.92, width=0.58, seed=1303)
    add_grounded_hedge(scene, [(515.4, -249.6), (524.8, -249.6)], height=0.90, width=0.56, seed=1304)
    add_grounded_hedge(scene, [(420.6, -290.2), (420.6, -282.0)], height=0.96, width=0.60, seed=1305)
    add_grounded_hedge(scene, [(420.6, -276.2), (420.6, -256.0)], height=0.94, width=0.58, seed=1306)
    add_grounded_hedge(scene, [(542.6, -181.6), (549.4, -181.6)], height=0.92, width=0.56, seed=1307)
    add_grounded_hedge(scene, [(660.8, -276.4), (660.8, -271.4)], height=0.94, width=0.58, seed=1308)
    add_grounded_hedge(scene, [(660.8, -259.0), (660.8, -247.2)], height=0.94, width=0.58, seed=1309)
    add_grounded_hedge(scene, [(629.8, -274.0), (629.8, -258.0)], height=1.02, width=0.58, seed=1310)

    # ------------------------------------------------------------------
    # G) Grounded Galvanized LED Streetlamps & StVO Signs
    # ------------------------------------------------------------------
    for lp in [(446.0, -283.5), (418.4, -261.0), (530.5, -228.5), (545.4, -180.9), (646.6, -246.0)]:
        n_added = scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=11.0)
        if n_added:
            MZ13_14_TELEMETRY["lamps"].append([round(lp[0], 2), round(lp[1], 2)])

    scene.add_stvo_sign((442.5, -289.5), yaw=180.0, code="Z205", height=2.30)
    scene.add_stvo_sign((528.0, -242.2), yaw=180.0, code="Z205", height=2.30)
    scene.add_stvo_sign((529.0, -174.3), yaw=90.0, code="Z274-30", height=2.25)
    MZ13_14_TELEMETRY["signs"] = [
        {"pos": [442.5, -289.5], "code": "Z205"},
        {"pos": [528.0, -242.2], "code": "Z205"},
        {"pos": [529.0, -174.3], "code": "Z274-30"},
    ]

    # ------------------------------------------------------------------
    # G2) Surgical FSB stock-tree suppression boxes (clearTrees): ONLY around
    #     our 13 cobble aprons/ramps and 7 garage footprints (+0.6 m) so zero
    #     stock trees stand inside any apron, ramp, garage bay or door mouth.
    # ------------------------------------------------------------------
    clear_rects = [
        (448.2, 466.4, -289.0, -262.0), (448.2, 466.4, -262.0, -248.9),
        (444.9, 448.6, -276.0, -257.6), (466.2, 468.8, -276.0, -268.0),
        (486.6, 492.2, -289.5, -248.0), (512.7, 526.8, -266.0, -226.0),
        (420.2, 427.9, -291.0, -251.0), (531.8, 543.6, -193.4, -174.7),
        (531.8, 543.6, -174.7, -173.0), (646.6, 660.2, -276.2, -247.0),
        (644.6, 646.6, -267.0, -254.0), (630.6, 639.3, -275.0, -252.8),
        (637.4, 641.2, -270.0, -258.0),
        (455.05, 463.75, -279.4, -274.2), (457.8, 463.6, -267.9, -263.7),
        (515.45, 524.15, -241.4, -236.2), (422.9, 426.7, -285.7, -279.9),
        (651.2, 656.4, -275.8, -264.2), (532.9, 542.1, -187.1, -181.9),
        (631.8, 637.0, -270.0, -258.4),
    ]
    margin = 0.6
    clear_trees = []
    for (x0, x1, z0, z1) in clear_rects:
        bx0 = max(BBOX[0] + 0.1, x0 - margin)
        bx1 = min(BBOX[1] - 0.1, x1 + margin)
        bz0 = max(BBOX[2] + 0.1, z0 - margin)
        bz1 = min(BBOX[3] - 0.1, z1 + margin)
        # skip duplicate / contained boxes
        if any(bx0 >= cb["minX"] - 0.05 and bx1 <= cb["maxX"] + 0.05 and
               bz0 >= cb["minZ"] - 0.05 and bz1 <= cb["maxZ"] + 0.05 for cb in clear_trees):
            continue
        clear_trees.append({
            "minX": round(bx0, 2), "maxX": round(bx1, 2),
            "minZ": round(bz0, 2), "maxZ": round(bz1, 2),
        })
    MZ13_14_TELEMETRY["clear_trees"] = clear_trees

    # ------------------------------------------------------------------
    # H) Native Tree Instances (mz13_14_tree_* prefix, 0 baked 3D trees)
    #    Every tree stands on verified open lawn (>= 4.4 m clear of all cobble
    #    aprons/ramps, garage footprints and door mouths; zero trees on paving).
    # ------------------------------------------------------------------
    tree_specs = [
        ((476.0, -293.0), "linden", 0.78, 30.0),
        ((443.0, -251.0), "oak", 0.82, 140.0),
        ((414.5, -274.5), "linden", 0.74, 215.0),
        ((415.0, -258.0), "birch", 0.72, 85.0),
        ((535.0, -229.0), "linden", 0.76, 260.0),
        ((508.5, -242.0), "oak", 0.84, 15.0),
        ((529.8, -198.0), "linden", 0.76, 190.0),
        ((541.5, -198.0), "broadleaf", 0.82, 310.0),
        ((648.5, -242.6), "linden", 0.78, 120.0),
        ((659.8, -242.4), "birch", 0.74, 55.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz13_14_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz13_14_telemetry"] = MZ13_14_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-13/14 RUDOLF-DIESEL NORTH & FEA CENTRAL COURTYARD -- BUILD REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(MZ13_14_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
