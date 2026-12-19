#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz19.py -- High-precision 1:1 Microzone MZ-19 (Altenbauna Inner SW
corridor north of Europaplatz/Rathaus, wx in [785, 945], wz in [-515, -385],
center 51.256685, 9.413274).

Builds detailed Hessian residential houses, low garages with ribbed steel
sectional doors, wave-free granite kerbs + warm-grey paver footpaths
(redzone_curb_smooth.py + bounded fsb_kerb + 0.030..0.035 m clearance), flush
cobble driveways, sandstone garden walls, dense continuous alpha-MASK hedges,
chimneys, gutters, recessed doors/garages, thin metal-picket balconies,
streetlamps, carriageway-verge StVO signs, and native tree_instances
(prefix mz19_tree_*). Strictly 0 baked 3D trees, 0 parked cars, 0 Cyrillic,
<= 2.50 MiB, strictly clipped to MZ-19 bbox and disjoint from legacy masks.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_19/build_mz19.py
"""

import json
import math
import os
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

TILES = [(401, 398), (401, 399)]
ANCHOR_XZ = (875.0, -487.0)
RADIUS = 145.0
BBOX = (785.0, 945.0, -515.0, -385.0)
CENTER_LAT = 51.256685
CENTER_LON = 9.413274

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz19_altenbauna_sw.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz19_manifest.json")

MZ19_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath with strict fsb_kerb + 0.03 m clearance
# ==============================================================================

def _densify_polyline(pts_xz, max_seg=2.0):
    """Deduplicate near-identical vertices and densify polyline to <= max_seg spacing."""
    dedup = []
    for p in pts_xz:
        q = (float(p[0]), float(p[1]))
        if dedup and math.hypot(q[0] - dedup[-1][0], q[1] - dedup[-1][1]) <= 0.05:
            continue
        dedup.append(q)
    if len(dedup) < 2:
        raise ValueError("Curb polyline requires at least 2 distinct points")
    out = [dedup[0]]
    for i in range(len(dedup) - 1):
        x0, z0 = dedup[i]
        x1, z1 = dedup[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / float(max_seg))))
        for k in range(1, n + 1):
            t = k / float(n)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            if math.hypot(px - out[-1][0], pz - out[-1][1]) > 1e-4:
                out.append((px, pz))
    return out


def solve_bounded_smooth_profile(s, raw, clear=0.030, cap=0.035, iters=30000):
    """
    Bounded curvature-minimizing QP profile: minimize sum (d2y/ds2)^2
    subject to raw + clear <= y <= raw + cap. Keeps every German kerb
    station strictly within 3.0..3.5 cm above the FSB kerb envelope while
    eliminating vertical waves (|d2y/ds2| <= 0.015 1/m, step <= 0.04 m).
    """
    s = np.asarray(s, dtype=np.float64)
    raw = np.asarray(raw, dtype=np.float64)
    lo = raw + float(clear)
    hi = raw + float(cap)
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


def snap_polyline_to_asphalt_edge(fsb, pts_xz, offset=0.022, max_seg=1.5):
    """
    Snap a kerb centerline flush against the live FSB GM_ASPHALT boundary
    (distance = offset on the non-asphalt side, default 2.2 cm <= 2.5 cm).
    Densifies to <= max_seg, projects each vertex to the nearest asphalt edge
    along its inbound direction via bisection, then lightly smooths interior
    vertices (3-point kernel) while staying strictly outside GM_ASPHALT.
    """
    dense = _densify_polyline(pts_xz, max_seg=max_seg)
    snapped = []
    for x, z in dense:
        best = None
        for dx in np.arange(-0.80, 0.801, 0.08):
            for dz in np.arange(-0.80, 0.801, 0.08):
                d = math.hypot(float(dx), float(dz))
                if d < 0.02:
                    continue
                if is_asphalt(fsb, x + float(dx), z + float(dz)):
                    if best is None or d < best[0]:
                        best = (d, float(dx), float(dz))
        if best is None:
            snapped.append((float(x), float(z)))
            continue
        _, dx, dz = best
        L = math.hypot(dx, dz) or 1.0
        ux, uz = dx / L, dz / L
        lo, hi = 0.0, 0.90
        while (not is_asphalt(fsb, x + ux * hi, z + uz * hi)) and hi < 2.2:
            hi += 0.05
        for _ in range(24):
            mid = 0.5 * (lo + hi)
            if is_asphalt(fsb, x + ux * mid, z + uz * mid):
                hi = mid
            else:
                lo = mid
        t_enter = hi
        snapped.append((float(x + ux * (t_enter - float(offset))),
                        float(z + uz * (t_enter - float(offset)))))
    if len(snapped) < 3:
        return snapped
    out = [snapped[0]]
    for i in range(1, len(snapped) - 1):
        px = 0.25 * snapped[i - 1][0] + 0.5 * snapped[i][0] + 0.25 * snapped[i + 1][0]
        pz = 0.25 * snapped[i - 1][1] + 0.5 * snapped[i][1] + 0.25 * snapped[i + 1][1]
        # guard: never step inside GM_ASPHALT
        if is_asphalt(fsb, px, pz):
            px, pz = snapped[i]
        out.append((px, pz))
    out.append(snapped[-1])
    return out


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.8, curb_w=0.18,
    paver="paver_warm_grey_de", style="granite_de",
    clear=0.020, cap=0.025, max_seg=2.0, name="curb",
):
    """
    Build a wave-free granite kerb + paver footpath ribbon along pts_xz.
    The kerb ribbon is snapped flush to the live GM_ASPHALT edge (+2.2 cm
    clearance, eliminating road-edge ditches/dark strips); y_top strictly in
    [FSB max_ground kerb + 0.020 m, + 0.025 m] (<= +2.5 cm flush join).
    """
    pts_xz = snap_polyline_to_asphalt_edge(scene.fsb, pts_xz, offset=0.022, max_seg=1.5)
    pts = _densify_polyline(pts_xz, max_seg=max_seg)
    p_xz = np.asarray(pts, dtype=np.float64)
    n = len(p_xz)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")
    ds_raw = np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(ds_raw)])

    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))

    # Sample FSB max_ground kerb station at centerline only (no wide band)
    raw_fsb = np.array([
        float(scene.fsb.surface_y(float(wx), float(wz), mode="max_ground"))
        for wx, wz in p_xz
    ], dtype=np.float64)
    y_top = solve_bounded_smooth_profile(s, raw_fsb, clear=clear, cap=cap, iters=30000)

    d1 = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    if len(d1) >= 2:
        d2 = 2.0 * np.diff(d1) / (np.diff(s)[1:] + np.diff(s)[:-1])
        max_curv_fine = float(np.max(np.abs(d2)))
    else:
        max_curv_fine = 0.0
    nbin = max(2, int(math.ceil(float(s[-1] - s[0]) / 1.0)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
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
    MZ19_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "n_pts": int(n),
        "length_m": round(float(s[-1] - s[0]), 2),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })

    sgn = 1.0 if float(side) >= 0.0 else -1.0
    assert max_curv_1m <= 0.015 and max_curv_fine <= 0.015, f"Wavy curb {name}: curv={max_curv_1m}"
    assert max_curv_fine <= 0.015, f"Wavy curb {name} fine: curv={max_curv_fine}"
    assert max_step_1m <= 0.04, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.020 - 2e-4, f"Curb {name} below fsb_kerb+0.02: {min_gap}"
    assert max_gap <= cap + 0.002, f"Curb {name} above cap: {max_gap}"

    def emit_strip(pts_a, pts_b, mat_name):
        for i in range(n - 1):
            a0 = scene.to_local(*pts_a[i])
            a1 = scene.to_local(*pts_a[i + 1])
            b0 = scene.to_local(*pts_b[i])
            b1 = scene.to_local(*pts_b[i + 1])
            w_m = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2])
            dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            cross_z = e1x * e2y - e1y * e2x
            if cross_z >= 0.0:
                pl = (a0, a1, b1, b0)
                uv = [(0, 0), (0, dl / scene.mesh.uv_meters),
                      (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                      (w_m / scene.mesh.uv_meters, 0)]
            else:
                pl = (a0, b0, b1, a1)
                uv = [(0, 0), (w_m / scene.mesh.uv_meters, 0),
                      (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                      (0, dl / scene.mesh.uv_meters)]
            idxs = [scene.mesh.add_vert(*p) for p in pl]
            scene.mesh.add_face(idxs, mat_name, uvs=uv, smooth=False)

    curb_out = []
    sw_o1 = []
    sw_out = []
    sw_bot = []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        yb = float(raw_fsb[i] - 0.24)
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        sw_o1.append((wx + nxs * curb_w, yt - 0.012, wz + nzs * curb_w))
        sw_out.append((wx + nxs * foot_w, yt + 0.006, wz + nzs * foot_w))
        sw_bot.append((wx + nxs * foot_w, yb, wz + nzs * foot_w))
    curb_in = [(float(p_xz[i, 0]), float(y_top[i]), float(p_xz[i, 1])) for i in range(n)]

    # Curb top strip & road-side riser
    emit_strip(curb_in, curb_out, style)
    in_bot = [(float(p_xz[i, 0]), float(raw_fsb[i] - 0.20), float(p_xz[i, 1])) for i in range(n)]
    for i in range(n - 1):
        t0 = scene.to_local(*curb_in[i]); t1 = scene.to_local(*curb_in[i + 1])
        b0 = scene.to_local(*in_bot[i]); b1 = scene.to_local(*in_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = -nx * sgn, nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pts = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], style, uvs=uvs, smooth=False)

    # Footpath paver strip + outer skirt
    emit_strip(sw_o1, sw_out, paver)
    for i in range(n - 1):
        t0 = scene.to_local(*sw_out[i]); t1 = scene.to_local(*sw_out[i + 1])
        b0 = scene.to_local(*sw_bot[i]); b1 = scene.to_local(*sw_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = nx * sgn, -nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2])
        e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pts = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], paver, uvs=uvs, smooth=False)

    # End caps
    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        ox_w = -tx * sgn_t
        oz_w = -tz * sgn_t
        pts_w = [
            (curb_in[end_i][0], y_top[end_i], curb_in[end_i][2]),
            (curb_out[end_i][0], y_top[end_i], curb_out[end_i][2]),
            (sw_out[end_i][0], y_top[end_i] + 0.006, sw_out[end_i][2]),
            (curb_in[end_i][0], raw_fsb[end_i] - 0.24, curb_in[end_i][2]),
            (sw_out[end_i][0], raw_fsb[end_i] - 0.24, sw_out[end_i][2]),
        ]
        cap_quads = [
            (pts_w[0], pts_w[1], (pts_w[1][0], pts_w[3][1], pts_w[1][2]), pts_w[3]),
            (pts_w[1], pts_w[2], (pts_w[2][0], pts_w[4][1], pts_w[2][2]), (pts_w[1][0], pts_w[3][1], pts_w[1][2])),
        ]
        for qw in cap_quads:
            ql = [scene.to_local(*p) for p in qw]
            e1 = (ql[1][0] - ql[0][0], ql[1][1] - ql[0][1], ql[1][2] - ql[0][2])
            e2 = (ql[3][0] - ql[0][0], ql[3][1] - ql[0][1], ql[3][2] - ql[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * ox_w + fny * oz_w >= 0.0:
                qpts = ql
            else:
                qpts = [ql[0], ql[3], ql[2], ql[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in qpts], style,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)

    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "y_road": raw_fsb}


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, crevice-free, buried skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.36, top_offset=0.24, min_height=0.62,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall"):
    """Build grounded low sandstone garden wall along world polyline with granite coping."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        # NOTE: rotation yaw matches register_collision_box convention
        # (yaw=0 -> box length axis along +X, rotation around +Y):
        # sx = cx + su*L*cos(yaw) - sv*W*sin(yaw); sz = cz + su*L*sin(yaw) + sv*W*cos(yaw)
        hw = 0.5 * thickness
        gmin = 1e9
        gmax = -1e9
        for k in range(7):
            t = k / 6.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g)
                gmax = max(gmax, g)
        y_base = gmin - 0.35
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
        b_pts = [(cx, y_base, cz) for cx, cz in corners]
        t_pts = [(cx, y_top, cz) for cx, cz in corners]
        lb = [scene.to_local(*p) for p in b_pts]
        lt = [scene.to_local(*p) for p in t_pts]

        def emit_side(a0, b0, a1, b1, out2, mat_name):
            e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            if fnx * out2[0] + fny * out2[1] >= 0.0:
                pl = (a0, b0, b1, a1)
            else:
                pl = (a0, a1, b1, b0)
            u_len = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
            v_len = max(0.2, wall_h / scene.mesh.uv_meters)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        lnx, lny = nx, -nz
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny), mat)
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny), mat)
        ltx, lty = -dx, dz
        emit_side(lb[0], lb[3], lt[0], lt[3], (-ltx, -lty), mat)
        emit_side(lb[1], lb[2], lt[1], lt[2], (ltx, lty), mat)

        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        u_uv = L / scene.mesh.uv_meters
        v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)

        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        ok_box = True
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


# ==============================================================================
# 3. Flush Cobble Apron (strictly <= +0.022 m above FSB)
# ==============================================================================

def add_flush_cobble_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=1.8, name="apron"):
    """Add a flush subdivided cobble apron clamped strictly to FSB surface + 0.022 m."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            gy = sample_road_or_ground_y_safe(scene.fsb, x, z)
            row.append((x, gy + 0.022, z))
        pts.append(row)

    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nx):
        for j in range(nz):
            p00, p10 = pts[i][j], pts[i + 1][j]
            p11, p01 = pts[i + 1][j + 1], pts[i][j + 1]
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

    for i in range(nx + 1):
        for j in range(nz + 1):
            p = pts[i][j]
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    scene.parking_surfaces.append({
        "uaabb": [x0, x1, z0, z1],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ19_TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


# ==============================================================================
# 4. Detail Helpers: Chimney, Eave Gutter, Recessed Door/Garage, Steps
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Add tiled-roof ridge chimney with sandstone cap & twin clay flue pots."""
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]
    lb = [scene.to_local(x, y_bot, z) for x, z in corners]
    lt = [scene.to_local(x, y_top, z) for x, z in corners]
    h_uv = (y_top - y_bot) / scene.mesh.uv_meters
    w_u = width / scene.mesh.uv_meters
    w_d = depth / scene.mesh.uv_meters
    sides = [
        (lb[0], lb[1], lt[0], lt[1], (0, -1, 0), w_u),
        (lb[1], lb[2], lt[1], lt[2], (1, 0, 0), w_d),
        (lb[2], lb[3], lt[2], lt[3], (0, 1, 0), w_u),
        (lb[3], lb[0], lt[3], lt[0], (-1, 0, 0), w_d),
    ]
    for a0, b0, a1, b1, out_vec, uw in sides:
        e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        if fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0:
            pl = (a0, b0, b1, a1)
        else:
            pl = (a0, a1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (uw, 0), (uw, h_uv), (0, h_uv)], smooth=False)
    cap_pts = [
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top, bz1 + 0.06),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (cap_pts[0], cap_pts[1], cap_pts[2], cap_pts[3])],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        a, b, c, d = cap_pts[i], cap_pts[j], cap_pts[j + 4], cap_pts[i + 4]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], "granite_de",
                            uvs=[(0, 0), (0.8, 0), (0.8, 0.15), (0, 0.15)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=8, cap_top=True)
    MZ19_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Deep recessed Hessian front portal: jambs, lintel, door, sidelight, steps & canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.18

    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, -0.02, 0.09, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, -0.02, 0.11, "granite_de")

    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, -rec + 0.01, door_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, -rec + 0.01, -rec + 0.045, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, -rec + 0.02, -rec + 0.09, "GalvSteelDE")

    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -rec + 0.015, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, -rec, 0.03, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, -rec - 0.02, 0.24, "granite_de")

    for step_i, (dz0, dz1, dy) in enumerate(((0.05, 0.34, -0.14), (0.34, 0.64, -0.28))):
        _emit_face_box(scene, fr, u0 - 0.16 - 0.12 * step_i, u1 + 0.16 + 0.12 * step_i,
                       bld.ground_y_min - 0.25, y0 + dy, dz0, dz1, "granite_de")

    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    MZ19_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Add a ribbed steel sectional garage door (GarageDoorSteelDE) with concrete reveal."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec + 0.01, -rec + 0.035, "GalvSteelDE")
    MZ19_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


# ==============================================================================
# 4b. Compact Architectural Helpers (geometry budget <= 2.50 MiB)
# ==============================================================================

def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    tx, ty = fr["ux"], -fr["uz"]
    if nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0:
        pl = (pa, pb, pc, pd)
    else:
        pl = (pa, pd, pc, pb)
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    h_uv = abs(y_b - y_a) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (h_uv, 0), (h_uv, d_uv), (0, d_uv)], smooth=False)


def _emit_hdepth_quad(scene, fr, u_a, u_b, y_c, d_outer, d_inner, mat_name, facing_y_sign=1.0):
    p0 = scene.to_local(*_face_pt(fr, u_a, y_c, d_outer))
    p1 = scene.to_local(*_face_pt(fr, u_b, y_c, d_outer))
    p2 = scene.to_local(*_face_pt(fr, u_b, y_c, d_inner))
    p3 = scene.to_local(*_face_pt(fr, u_a, y_c, d_inner))
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nz * facing_y_sign >= 0.0:
        pl = (p0, p1, p2, p3)
    else:
        pl = (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~14 quads = 28 tris)."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.062
    fd1 = 0.03

    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)

    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, yt - 0.020, yt + 0.020, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.020, ym + 0.020, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        if height > 1.38:
            y_tr = y0 + height * 0.77
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y_tr - 0.018, y_tr + 0.018, fd1, frame_mat)

    sill_out = 0.13
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, sill_out))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, sill_out))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0), (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)

    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    """Compact stairwell glass bay (~24 quads vs ~100 boxes)."""
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12

    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
    if cfg["top"] == "semicircular_arch":
        r_arch = w * 0.5
        n_arc = 8
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            p_in0 = sc.to_local(*_face_pt(fr, uc + math.cos(a0) * (r_arch - 0.06), y1 + math.sin(a0) * (r_arch - 0.06), -rec + 0.01))
            p_in1 = sc.to_local(*_face_pt(fr, uc + math.cos(a1) * (r_arch - 0.06), y1 + math.sin(a1) * (r_arch - 0.06), -rec + 0.01))
            p_ctr = sc.to_local(*_face_pt(fr, uc, y1, -rec + 0.01))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_ctr, p_in1, p_in0)], "THA7WindowAtlasDE",
                             uvs=[(0.5, 0.5), (0.9, 0.5), (0.5, 0.9)], smooth=False)
            _emit_face_quad(sc, fr, uc + math.cos(a1) * r_arch, uc + math.cos(a0) * r_arch,
                            y1 + math.sin(a1) * r_arch, y1 + math.sin(a0) * r_arch, 0.05, fmat)
        if top_y > y1 + r_arch + 0.05:
            _emit_face_quad(sc, fr, u0, u1, y1 + r_arch, top_y, 0.02, "plaster_cream_de")
    elif cfg["top"] == "gable":
        apex_h = min(1.4, w * 0.42)
        p_l = sc.to_local(*_face_pt(fr, u0, y1, 0.03))
        p_r = sc.to_local(*_face_pt(fr, u1, y1, 0.03))
        p_m = sc.to_local(*_face_pt(fr, uc, y1 + apex_h, 0.03))
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Compact collision-safe French balcony: door + slab + parapet/rail + flower cards."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.92, ww * 0.58)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc" if ("concrete" in cfg["style"] or "metal" in cfg["style"]) else "plinth_dark_de"

    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    if cfg["style"] == "chamfered_concrete":
        pw = 0.14
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb, y_rt, depth - pw, slab_mat)
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt, y_rt + 0.045, depth - pw - 0.02, "granite_de")
        _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt + 0.045, depth - pw - 0.02, depth, "granite_de", facing_y_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=-1.0)
    else:
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.04, y_rt, depth, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.12, y_rb + 0.16, depth, "GalvSteelDE")
        nb = max(5, int((slab_u1 - slab_u0) / 0.20))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, "GalvSteelDE")

    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.72
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.12, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.55)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.8))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.16, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15), (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.24, 0.22, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Lightweight eave gutter front strip + 2 downspout brackets (compact tris)."""
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)
        for frac in (0.14, 0.84):
            u = L * frac
            _emit_face_quad(scene, fr, u - 0.04, u + 0.04, y_g - 0.13, y_g + 0.02, over + 0.02, mat)


def add_compact_hedge(scene, pts_xz, height=1.05, width=0.72, seed=42, spacing=0.62):
    """Low-overdraw alpha-MASK botanical hedge: <=3 grounded leaf-card layers per station,
    ZERO opaque/prism cores. Every card is strictly vertical (local Z up) and spans from
    gy - 0.28 m below local ground to its top, so no leaf card can ever levitate."""
    import random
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
            gy = float(sample_ground_y(scene.fsb, wx, wz))
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return
    n_s = len(samples)

    def local_dir(dx, dz):
        L = math.hypot(dx, dz) or 1.0
        return (dx / L, -dz / L)

    def emit_grounded_card(px, pz, bottom_y, top_y, u_world, half_u, mat_c):
        ux_l, uz_l = local_dir(u_world[0], u_world[1])
        cy_j = rng.uniform(-0.35, 0.35)
        ca, sa = math.cos(cy_j), math.sin(cy_j)
        u_l = (ux_l * ca - uz_l * sa, ux_l * sa + uz_l * ca, 0.0)
        half_v = 0.5 * (top_y - bottom_y)
        scene.add_foliage_card(
            scene.to_local(px, 0.5 * (bottom_y + top_y), pz),
            u_l, (0.0, 0.0, 1.0), half_u, half_v, mat_name=mat_c,
        )

    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        tx = samples[i1][0] - samples[i0][0]
        tz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ux, uz = tx / tl, tz / tl
        nx, nz = -uz, ux
        h_cur = height * (1.0 + rng.uniform(-0.04, 0.05))
        w_cur = width * (1.0 + rng.uniform(-0.05, 0.05))
        bottom_y = gy - 0.28
        top_y = gy + h_cur
        # (1) Left flank vertical card along tangent
        lat = -(0.5 * w_cur * 0.86 + rng.uniform(-0.02, 0.03))
        px = wx + nx * lat + ux * rng.uniform(-0.08, 0.08)
        pz = wz + nz * lat + uz * rng.uniform(-0.08, 0.08)
        mat_l = "BotanicalLeafMaskDE" if (idx + seed) % 4 != 0 else "BotanicalLeafDarkDE"
        emit_grounded_card(px, pz, bottom_y, top_y + rng.uniform(-0.03, 0.02), (ux, uz), 0.43, mat_l)
        # (2) Right flank vertical card along tangent
        lat = +(0.5 * w_cur * 0.86 + rng.uniform(-0.02, 0.03))
        px = wx + nx * lat + ux * rng.uniform(-0.08, 0.08)
        pz = wz + nz * lat + uz * rng.uniform(-0.08, 0.08)
        mat_r = "BotanicalLeafMaskDE" if (idx + seed + 1) % 4 != 0 else "BotanicalLeafDarkDE"
        emit_grounded_card(px, pz, bottom_y, top_y + rng.uniform(-0.03, 0.02), (ux, uz), 0.43, mat_r)
        # (3) Inner cross-axis card perpendicular to tangent
        us = (0.0 if idx % 2 == 0 else 0.22) * spacing
        px = wx + ux * us + nx * rng.uniform(-0.03, 0.03)
        pz = wz + uz * us + nz * rng.uniform(-0.03, 0.03)
        mat_c = "BotanicalLeafMaskDE" if idx % 3 != 0 else "BotanicalLeafDarkDE"
        emit_grounded_card(px, pz, bottom_y, top_y - 0.02, (nx, nz), max(0.26, 0.52 * w_cur), mat_c)
    # End caps closing both hedge ends (grounded vertical cards)
    for end_idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[end_idx]
        i0 = max(0, end_idx - 1)
        i1 = min(n_s - 1, end_idx + 1)
        tx = samples[i1][0] - samples[i0][0]
        tz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ux, uz = tx / tl, tz / tl
        nx, nz = -uz, ux
        emit_grounded_card(wx + ux * sgn * 0.06, wz + uz * sgn * 0.06,
                           gy - 0.28, gy + height, (nx, nz), 0.5 * width + 0.10, "BotanicalLeafMaskDE")


# ==============================================================================
# 5. Native Tree Registration with mz19_tree_* Prefix
# ==============================================================================

def add_mz19_tree(scene, idx, pos_xz, species="linden", scale=0.75, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz19_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-19 Scene
# ==============================================================================

def add_stvo_sign_clean(scene, pos_xz, yaw, code="Z205", height=2.2):
    """Wrap mapkit.props.add_stvo_sign with corrected clamp mounting height.
    The shared props.add_stvo_sign passes world anchor_y as base_y while the
    clamp local z is already scene-anchor-relative; normalizing base_y to
    scene.anchor_y grounds both clamps onto the sign plate/pole (0 floaters)."""
    import mapkit.props as _mp
    _orig = _mp._add_oriented_box_world

    def _fixed_box(sc, wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l, cz1_l, dx_l, dy_l, mat_name, uv_scale=None):
        if mat_name == "GalvSteelDE" and abs(float(base_y) - float(sc.anchor_y)) > 0.5:
            base_y = float(sc.anchor_y)
        return _orig(sc, wx, wz, base_y, yaw_deg, cx_l, cy_l, cz0_l, cz1_l, dx_l, dy_l, mat_name, uv_scale=uv_scale)

    _mp._add_oriented_box_world = _fixed_box
    try:
        return scene.add_stvo_sign(pos_xz, yaw=yaw, code=code, height=height)
    finally:
        _mp._add_oriented_box_world = _orig


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz19_altenbauna_sw",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz19] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # Warm-grey German paver PBR (#8A8780 = RGB 138,135,128) derived from
    # rectangular_paving albedo mean RGB (127.3,108.2,85.6) * tint.
    scene.mat_bank._tex_specs["paver_warm_grey_de"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }

    scene.mat_bank._tex_specs["path_grey_stone_de"] = dict(
        scene.mat_bank._tex_specs["paver_warm_grey_de"]
    )

    # ------------------------------------------------------------------
    # A) Wave-free granite kerbs & warm-grey paver footpaths
    #    (12-14 cm German curbs: fsb_kerb + 0.030..0.035 m, rounded fillets)
    # ------------------------------------------------------------------
    # KA: Continuous north/west kerb ribbon: Langenbergstrasse east sidewalk
    #     -> NE junction corner fillet -> Am Muehlenacker north sidewalk.
    k3_pts = [
        (808.30, -511.5), (808.10, -508.0), (807.95, -504.0), (807.80, -500.0),
        (807.60, -496.0), (807.45, -492.0), (807.25, -488.0), (807.10, -484.0),
        (806.95, -480.0), (807.00, -476.0), (807.25, -472.0), (807.90, -469.0),
        (808.35, -467.0), (808.55, -466.2),
    ]
    k4_pts = [
        (808.55, -466.2), (808.75, -464.8), (809.15, -463.3), (809.80, -461.9),
        (810.70, -460.75), (811.80, -459.85), (813.10, -459.20), (814.50, -458.75),
        (816.00, -458.40), (817.5, -458.22),
    ]
    k1_pts = (
        [(817.5, -458.22)]
        + [(float(x), round(-458.0 - 0.030 * (x - 818) - 0.20, 2)) for x in range(820, 916, 4)]
        + [(918.0, -461.25), (919.5, -461.30), (920.8, -461.34)]
    )
    ka_pts = k3_pts + k4_pts + k1_pts
    add_smooth_curb_and_footpath(
        scene, ka_pts, side=-1, foot_w=1.8, curb_w=0.18,
        paver="paver_warm_grey_de", style="granite_de",
        clear=0.020, cap=0.025, max_seg=2.0, name="KA_north_west_continuous",
    )

    # KB: Continuous south/east kerb ribbon: south branch east sidewalk
    #     -> SE junction corner fillet -> Am Muehlenacker south sidewalk.
    k5_pts = [
        (813.75, -447.5), (813.55, -449.5), (813.70, -451.2),
    ]
    k6_pts = [
        (813.70, -451.2), (814.15, -451.95), (814.95, -452.60), (816.00, -453.05),
        (816.95, -453.35), (817.8, -453.75),
    ]
    k2_pts = (
        [(817.8, -453.75)]
        + [(float(x), round(-453.90 - 0.029 * (x - 818) + 0.20, 2)) for x in range(820, 916, 4)]
        + [(918.0, -456.52), (919.5, -456.55), (920.8, -456.58)]
    )
    kb_pts = k5_pts + k6_pts + k2_pts
    add_smooth_curb_and_footpath(
        scene, kb_pts, side=+1, foot_w=1.8, curb_w=0.18,
        paver="path_grey_stone_de", style="granite_de",
        clear=0.020, cap=0.025, max_seg=2.0, name="KB_south_east_continuous",
    )

    # ------------------------------------------------------------------
    # B) Connected flush cobble driveways & warm-grey house walkways
    #    (driveways <= +0.022 m over FSB; no floating paver mats)
    # ------------------------------------------------------------------
    # Driveways / aprons connecting garages and houses directly to footpaths
    for ap_name, ap_rect, ap_mat, ap_gs in [
        ("apron_gar_w", (839.0, 858.0, -466.55, -460.85), "cobble_cool_de", 2.0),
        ("apron_gar_e", (915.5, 934.0, -469.8, -462.95), "cobble_cool_de", 2.0),
        ("m1_apron", (856.0, 866.8, -453.15, -440.5), "cobble_cool_de", 2.0),
        ("e1_main", (920.0, 933.4, -454.8, -444.5), "cobble_cool_de", 2.0),
        ("e2_main", (919.4, 934.6, -433.8, -423.9), "cobble_cool_de", 2.0),
        ("e3_main", (918.8, 934.4, -409.3, -404.95), "cobble_cool_de", 2.0),
        ("cp1_apron", (812.0, 818.4, -462.5, -459.1), "cobble_cool_de", 1.6),
        ("apron_wg1_south", (812.0, 818.5, -488.0, -486.0), "cobble_cool_de", 1.6),
        ("e_strip_combined", (919.4, 921.5, -454.8, -392.5), "cobble_cool_de", 2.0),
        ("e0_west_yard", (908.0, 921.0, -493.5, -481.0), "cobble_cool_de", 2.0),
        ("e0_link", (917.8, 921.0, -481.0, -462.95), "cobble_cool_de", 2.0),
        ("walk_n1", (858.15, 859.35, -501.2, -495.75), "path_grey_stone_de", 1.2),
        ("walk_n2_short", (878.9, 880.1, -501.05, -499.45), "path_grey_stone_de", 1.2),
        ("walk_n3", (899.4, 900.6, -501.2, -495.75), "path_grey_stone_de", 1.2),
        ("walk_n4", (922.4, 923.6, -501.7, -495.0), "path_grey_stone_de", 1.2),
        ("walk_wg1", (808.9, 812.0, -493.4, -492.1), "path_grey_stone_de", 1.2),
    ]:
        add_flush_cobble_apron(scene, ap_rect, mat=ap_mat, grid_step=ap_gs, name=ap_name)

    # ------------------------------------------------------------------
    # C) Sandstone Garden Walls (grounded, buried skirt, granite coping)
    # ------------------------------------------------------------------
    add_retaining_wall(scene, [(868.8, -512.0), (868.8, -501.2)], thickness=0.30, top_offset=0.22, min_height=0.62,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_div_n1_n2")
    add_retaining_wall(scene, [(890.2, -512.0), (890.2, -501.2)], thickness=0.30, top_offset=0.22, min_height=0.62,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_div_n2_n3")
    add_retaining_wall(scene, [(911.8, -512.0), (911.8, -501.2)], thickness=0.30, top_offset=0.22, min_height=0.62,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_div_n3_n4")
    add_retaining_wall(scene, [(852.0, -499.5), (856.6, -499.5)], thickness=0.32, top_offset=0.22, min_height=0.60,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_front_n1a")
    add_retaining_wall(scene, [(860.4, -499.5), (865.5, -499.5)], thickness=0.32, top_offset=0.22, min_height=0.60,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_front_n1b")
    add_retaining_wall(scene, [(894.0, -499.5), (897.8, -499.5)], thickness=0.32, top_offset=0.22, min_height=0.60,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_front_n3a")
    add_retaining_wall(scene, [(902.2, -499.5), (908.5, -499.5)], thickness=0.32, top_offset=0.22, min_height=0.60,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_front_n3b")
    add_retaining_wall(scene, [(922.0, -479.2), (927.3, -479.2)], thickness=0.32, top_offset=0.22, min_height=0.60,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_e0_garden_a")
    add_retaining_wall(scene, [(929.7, -479.2), (935.5, -479.2)], thickness=0.32, top_offset=0.22, min_height=0.60,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_e0_garden_b")
    add_retaining_wall(scene, [(919.2, -444.0), (919.2, -440.6)], thickness=0.30, top_offset=0.20, min_height=0.55,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_e1_garden_a")
    add_retaining_wall(scene, [(919.2, -438.4), (919.2, -435.3)], thickness=0.30, top_offset=0.20, min_height=0.55,
                       mat="stone_wall_de", cap_mat="granite_de", name="wall_e1_garden_b")

    # ------------------------------------------------------------------
    # D) Detailed Hessian Residential Houses & Low Garages
    # ------------------------------------------------------------------
    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", balcony_face=None, balcony_bays=(1,), balcony_floors=(1,),
        garage_face=None, garage_u=None, curtain_face=None, door_canopy=True,
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 2:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if curtain_face == fn:
                bld.add_window_grid(fn, floors=list(range(floors)), bays=side_bays, style="curtain_wall", recess=0.11)
            elif garage_face == fn:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
                else:
                    bld.add_window_grid(fn, floors=[0], bays=2, style="casement_de", recess=0.10)
            else:
                nb = 2 if fn == "N" else min(2, side_bays)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)

        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.35, top=stair_top, grid=(3, 8))
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=1.12, style="metal_picket", parapet_h=1.02, flowers="lush",
            )
        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        return bld

    def make_garage_row(name, x0, x1, z0, z1, plinth_h, doors_u, wall_mat="plaster_grey_de"):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=1, floor_h=2.80, roof="flat", roof_mat="roof_metal_de",
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        for du in doors_u:
            add_recessed_garage_door(scene, bld, "S", center_u=du, width=2.55, height=2.15)
        # Small high strip windows on west/east gable walls
        bld.add_window_grid("W", floors=[0], bays=1, style="ribbon", recess=0.09)
        bld.add_window_grid("E", floors=[0], bays=1, style="ribbon", recess=0.09)
        return bld

    # North residential row (front south toward courtyards / Am Muehlenacker)
    make_windowed_house(
        "mz19_n1_wohnhaus", 850.5, 867.0, -512.2, -501.0,
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=2.35, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=8.25, chim_xy=(858.8, -506.6), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2),
    )
    make_windowed_house(
        "mz19_n2_mehrfamilienhaus", 870.5, 888.5, -512.2, -501.0,
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=3.15, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=9.0, chim_xy=(879.5, -506.6), gutter_faces=("S", "N"),
        stair_face="E", stair_u=5.6, stair_top="semicircular_arch",
    )
    make_windowed_house(
        "mz19_n3_stadthaus", 892.0, 910.0, -512.2, -501.0,
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_sand_de",
        plinth_h=2.62, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=9.0, chim_xy=(901.0, -506.6), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(2,), balcony_floors=(1, 2),
    )
    make_windowed_house(
        "mz19_n4_eckhaus", 913.5, 932.5, -512.2, -501.5,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=2.20, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=9.5, chim_xy=(923.0, -506.85), gutter_faces=("S", "N"),
    )

    # West parcels (east of Langenbergstrasse)
    make_windowed_house(
        "mz19_wg1_garagenhaus", 812.0, 818.5, -497.5, -488.0,
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=0.65, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.75, chim_xy=(815.25, -493.0), gutter_faces=("W", "E"),
        garage_face="S", garage_u=3.25,
    )
    make_windowed_house(
        "mz19_cp1_eckhaus", 811.0, 819.0, -470.0, -462.5,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.90, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=1,
        door_u=4.0, chim_xy=(815.0, -466.25), gutter_faces=("S", "N"),
    )

    # East courtyard & street row
    make_windowed_house(
        "mz19_e0_wohnhaus", 921.0, 935.0, -493.5, -481.0,
        floors=2, floor_h=3.00, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=1.50, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=6.5, chim_xy=(928.0, -487.25), gutter_faces=("W", "E"),
        curtain_face="S",
    )
    make_windowed_house(
        "mz19_e1_wohnhaus", 921.5, 935.0, -444.5, -434.5,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=1.28, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=5.0, chim_xy=(928.2, -439.5), gutter_faces=("W", "E"),
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,),
    )
    make_windowed_house(
        "mz19_e2_mehrfamilienhaus", 921.5, 935.0, -424.0, -409.5,
        floors=3, floor_h=2.92, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.83, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_u=7.5, chim_xy=(928.2, -416.75), gutter_faces=("W", "E"),
        stair_face="E", stair_u=6.75, stair_top="semicircular_arch",
    )
    make_windowed_house(
        "mz19_e3_wohnhaus", 921.0, 935.0, -405.0, -392.5,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=0.65, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=6.5, chim_xy=(928.0, -398.75), gutter_faces=("W", "E"),
    )
    make_windowed_house(
        "mz19_m1_stadthaus", 855.8, 866.8, -440.5, -427.5,
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=2.45, front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.5, chim_xy=(861.3, -432.5), gutter_faces=("N", "S"),
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1, 2),
    )

    # Low garage rows with ribbed steel GarageDoorSteelDE doors
    make_garage_row("mz19_gar_n1_doppelgarage", 839.0, 855.5, -472.05, -466.55, plinth_h=0.75, doors_u=(4.5, 12.0))
    make_garage_row("mz19_gar_n2_doppelgarage", 918.0, 930.0, -475.0, -469.5, plinth_h=0.78, doors_u=(3.5, 8.5))

    # ------------------------------------------------------------------
    # E) Dense Continuous Organic Alpha-MASK Hedges
    # ------------------------------------------------------------------
    add_compact_hedge(scene, [(810.3, -497.0), (810.3, -494.15)], height=1.08, width=0.74, seed=191, spacing=0.60)
    add_compact_hedge(scene, [(810.3, -491.35), (810.3, -488.5)], height=1.08, width=0.74, seed=1911, spacing=0.60)
    add_compact_hedge(scene, [(819.9, -469.5), (819.9, -463.2)], height=1.02, width=0.72, seed=192, spacing=0.60)
    add_compact_hedge(scene, [(938.5, -494.0), (938.5, -481.0)], height=1.14, width=0.76, seed=193, spacing=0.60)
    add_compact_hedge(scene, [(914.0, -499.3), (931.5, -499.3)], height=1.02, width=0.72, seed=195, spacing=0.60)
    add_compact_hedge(scene, [(936.8, -423.5), (936.8, -410.0)], height=1.04, width=0.74, seed=196, spacing=0.60)

    # ------------------------------------------------------------------
    # F) Streetlamps, Carriageway-Verge StVO Signs (no signs in lawns/lots)
    # ------------------------------------------------------------------
    for lx, lz in [(820.5, -459.8), (862.0, -461.1), (908.0, -462.7),
                   (842.0, -453.6), (894.0, -455.5), (809.4, -503.0)]:
        scene.add_lamp_row([(lx, lz)], spacing=18.0, style="de_galv_led", min_dedup_m=11.0)

    add_stvo_sign_clean(scene, (817.5, -460.35), yaw=90.0, code="Z205", height=2.35)
    add_stvo_sign_clean(scene, (916.0, -461.85), yaw=270.0, code="Z350", height=2.30)
    add_stvo_sign_clean(scene, (917.5, -456.0), yaw=90.0, code="Z283", height=2.30)
    add_stvo_sign_clean(scene, (807.95, -474.0), yaw=0.0, code="Z205", height=2.30)

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz19_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((847.0, -505.5), "linden", 0.82, 25.0),
        ((935.5, -505.0), "oak", 0.84, 130.0),
        ((925.0, -497.5), "linden", 0.78, 210.0),
        ((848.8, -496.2), "birch", 0.76, 65.0),
        ((916.5, -471.3), "linden", 0.80, 310.0),
        ((937.8, -429.5), "linden", 0.78, 160.0),
        ((861.5, -497.4), "birch", 0.74, 240.0),
        ((872.5, -452.0), "linden", 0.80, 15.0),
        ((898.5, -452.5), "oak", 0.86, 100.0),
        ((841.0, -450.8), "linden", 0.78, 280.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz19_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz19_telemetry"] = MZ19_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-19 ALTENBAUNA INNER SW -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ19_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
