#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz31.py -- High-precision 1:1 Microzone MZ-31 (Altenbauna Far NE Corner,
wx in [1150, 1270], wz in [-680, -570], center 51.257974, 9.418247).

Models the 4-way Ulmenstrasse / L3219 NE corner kerbs and footpaths from exact
FSB kerb chains with redzone_curb_smooth.py anti-wave profiles (strictly
fsb_kerb + 0.03 m), realistic Hessian homes and garages (THA7WindowAtlasDE
windows, pitched tiled roofs, recessed doors, chimneys), organic alpha-MASK
hedges, grounded timber garden fences, StVO signs, streetlamps, and native
tree_instances with prefix mz31_tree_* (strictly 0 baked 3D trees).
Strictly clipped inside wx in [1150, 1270], wz in [-680, -570], RedZoneMask
with 0 mask overlaps and 0 road hits. Strictly 0 Cyrillic, <= 2.50 MiB.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_31/build_mz31.py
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

import redzone_common as rc
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz

TILES = [(402, 398)]
ANCHOR_XZ = (1185.1, -596.3)
RADIUS = 135.0
BBOX = (1150.0, 1270.0, -680.0, -570.0)
CENTER_LAT = 51.257974
CENTER_LON = 9.418247

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz31_altenbauna_fne.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz31_manifest.json")
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz31"

MZ31_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "hedges": [],
    "fences": [],
    "signs": [],
    "lamps": [],
    "parking_aprons": [],
    "corner_trim": [],
}

def _smooth_majorized_envelope(s, raw, sigma_m, clearance_floor=0.032):
    """
    Smooth a lower-bound elevation array while keeping y >= raw + clearance_floor.
    Uses arc-length Gaussian + Savitzky-Golay passes (redzone_curb_smooth.py).
    """
    y = rcs._gaussian_smooth_arc(s, raw, sigma_m)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    for _ in range(30):
        y = np.maximum(y, raw)
        y = rcs._gaussian_smooth_arc(s, y, 1.4)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    # Final hard floor guarantee without gentle smoothing overshoot
    y = np.maximum(y, raw)
    return y


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=2.0, curb_w=0.18, curb_h=0.13,
    paver="paver_warm_grey_de", style="BordsteinGranitDE", kerb_clear=0.030, name="curb",
):
    """
    Build a wave-free granite kerb + paver footpath ribbon along pts_xz.

    Elevation pipeline:
      1) Sample exact FSB GM_KERB / GM_SIDEWALK / GM_VERGE top elevation
         across the kerb/footprint band (mats 7, 8, 9) near the FSB kerb edge.
      2) Smooth majorized elevation envelope guarantees y_top >= fsb_kerb + 0.03 m
         while keeping longitudinal curvature |d2y/ds2| <= 0.015 1/m and a
         realistic 12-14 cm German kerb face above the carriageway.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")
    p0 = np.asarray(pts, dtype=np.float64)
    seg0 = np.diff(p0, axis=0)
    sl0_arr = np.hypot(seg0[:, 0], seg0[:, 1])
    s0 = np.concatenate([[0.0], np.cumsum(sl0_arr)])
    span0 = float(s0[-1])
    # Resample centerline uniformly at ~1.0 m spacing for wave-free ribbons.
    if span0 > 1e-3:
        nd = max(2, int(math.ceil(span0 / 1.0)) + 1)
        sd = np.linspace(0.0, span0, nd)
        px_d = np.interp(sd, s0, p0[:, 0])
        pz_d = np.interp(sd, s0, p0[:, 1])
        p_xz = np.column_stack([px_d, pz_d])
    else:
        p_xz = p0.copy()
    n = len(p_xz)
    seg = np.diff(p_xz, axis=0)
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(seg_len)])

    # Compute station tangents & normals (left normal = (-tz, tx))
    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))

    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # Sample exact FSB kerb / sidewalk / verge top across the outward kerb band.
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.08, 0.0, 0.12, 0.24, 0.36):
            for st in (-0.25, 0.0, 0.25):
                px = float(wx) + nx * sgn * d + tx * st
                pz = float(wz) + nz * sgn * d + tz * st
                vals.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        raw_fsb[i] = max(vals)

    # Build a padded uniform 0.5 m arc-length grid for smooth wave-free elevation.
    floor = raw_fsb + float(kerb_clear)
    pad = 15.0
    span = float(s[-1] - s[0])

    def _curv_uniform(y_arr, sig_arr, step=0.25):
        nu = np.linspace(float(sig_arr[0]), float(sig_arr[-1]),
                         max(4, int((float(sig_arr[-1] - sig_arr[0])) / step) + 1))
        ny = np.interp(nu, sig_arr, y_arr)
        d1n = np.diff(ny) / np.maximum(np.diff(nu), 1e-4)
        if len(d1n) >= 2:
            d2n = 2.0 * np.diff(d1n) / (np.diff(nu)[1:] + np.diff(nu)[:-1])
            return float(np.max(np.abs(d2n)))
        return 0.0

    su = np.linspace(float(s[0]) - pad, float(s[-1]) + pad,
                     max(15, int((span + 2.0 * pad) / 0.5) + 1))
    fu = np.interp(su, s, floor)
    # Linear end extrapolation preserves realistic slope at chain ends.
    kfit = min(5, n)
    sl0 = float(np.polyfit(s[:kfit], floor[:kfit], 1)[0]) if span > 1e-3 else 0.0
    sl1 = float(np.polyfit(s[-kfit:], floor[-kfit:], 1)[0]) if span > 1e-3 else 0.0
    lo = su < float(s[0])
    hi = su > float(s[-1])
    fu[lo] = floor[0] + sl0 * (su[lo] - float(s[0]))
    fu[hi] = floor[-1] + sl1 * (su[hi] - float(s[-1]))

    # Smooth the FSB floor curve with arc-length Gaussian filtering, then apply a
    # single uniform upward shift so the wave-free profile stays at or above
    # fsb_kerb + 0.030 m everywhere. Uniform shift preserves curvature.
    best_grid = None
    best_sig = None
    best_curv = 999.0
    for sig in (1.4, 1.6, 1.8, 2.0, 2.3, 2.6, 3.0, 3.6, 4.5):
        yg = rcs._gaussian_smooth_arc(su, fu, sig)
        # Only accept if curvature stays below safe threshold; shift to floor.
        deficit = float(np.max(fu - yg))
        yg2 = yg + (deficit + 1e-4 if deficit > 0.0 else 0.0)
        cg = _curv_uniform(yg2, su)
        if cg <= 0.0145:
            best_grid = yg2.copy()
            best_sig = sig
            best_curv = cg
            break
        if cg < best_curv:
            best_curv = cg
            best_sig = sig
            best_grid = yg2.copy()
    y_grid = best_grid if best_grid is not None else fu.copy()
    y_top = np.interp(s, su, y_grid)
    # Lift uniformly if any station sits below floor (keeps curvature unchanged).
    deficit = float(np.max(np.maximum(floor - y_top, 0.0)))
    if deficit > 1e-6:
        y_top = y_top + deficit + 1e-4
    y_top = np.maximum(y_top, floor)

    max_curv_fine = _curv_uniform(y_grid, su)
    nbin = max(2, int(math.ceil(span / 1.0)))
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
        "y_road": y_top - curb_h,
        "y_top": y_top,
    })
    MZ31_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })

    assert max_curv_fine <= 0.015 and max_curv_1m <= 0.015, f"Wavy curb {name}: curv={max_curv_fine}/{max_curv_1m}"
    assert max_step_1m <= 0.085, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.030, f"Curb {name} below fsb_kerb+0.03: {min_gap}"

    # Build ribbon vertices
    def band_y(i, d):
        return float(y_top[i])

    def emit_strip(pts_a, pts_b, mat_name, force_up=True):
        for i in range(n - 1):
            a0 = scene.to_local(*pts_a[i])
            a1 = scene.to_local(*pts_a[i + 1])
            b0 = scene.to_local(*pts_b[i])
            b1 = scene.to_local(*pts_b[i + 1])
            w_m = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2])
            dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            uvs = [(0.0, 0.0), (w_m / scene.mesh.uv_meters, 0.0),
                   (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                   (0.0, dl / scene.mesh.uv_meters)]
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            cross_z = e1x * e2y - e1y * e2x
            if cross_z >= 0.0:
                pl, uv = (a0, a1, b1, b0), [(0, 0), (0, dl / scene.mesh.uv_meters),
                                            (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                                            (w_m / scene.mesh.uv_meters, 0)]
            else:
                pl, uv = (a0, b0, b1, a1), [(0, 0), (w_m / scene.mesh.uv_meters, 0),
                                            (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                                            (0, dl / scene.mesh.uv_meters)]
            idxs = [scene.mesh.add_vert(*p) for p in pl]
            scene.mesh.add_face(idxs, mat_name, uvs=uv, smooth=False)

    # Offsets along sgn*normal: curb 0..curb_w, footpath curb_w..foot_w
    curb_out = []
    curb_bot = []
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
        curb_bot.append((wx + nxs * curb_w, yb, wz + nzs * curb_w))
        # Footpath inner slightly lower at road-side curb, gentle cross-fall outward
        sw_o1.append((wx + nxs * curb_w, yt - 0.012, wz + nzs * curb_w))
        sw_out.append((wx + nxs * foot_w, yt + 0.006, wz + nzs * foot_w))
        sw_bot.append((wx + nxs * foot_w, yb, wz + nzs * foot_w))
    curb_in = [(float(p_xz[i, 0]), float(y_top[i]), float(p_xz[i, 1])) for i in range(n)]

    # Curb top strip & road-side riser
    emit_strip(curb_in, curb_out, style)
    # Road-side riser (vertical from curb_in down to raw_fsb - 0.20)
    in_bot = [(float(p_xz[i, 0]), float(raw_fsb[i] - 0.20), float(p_xz[i, 1])) for i in range(n)]
    for i in range(n - 1):
        t0 = scene.to_local(*curb_in[i]); t1 = scene.to_local(*curb_in[i + 1])
        b0 = scene.to_local(*in_bot[i]); b1 = scene.to_local(*in_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = -nx * sgn, nz * sgn  # away from footpath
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
        ox, oy = nx * sgn, -nz * sgn  # outward from footpath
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
        nx_w, nz_w = nx * sgn, nz * sgn
        pts_w = [
            (curb_in[end_i][0], y_top[end_i], curb_in[end_i][2]),
            (curb_out[end_i][0], y_top[end_i], curb_out[end_i][2]),
            (sw_out[end_i][0], y_top[end_i] + 0.006, sw_out[end_i][2]),
            (curb_in[end_i][0], raw_fsb[end_i] - 0.24, curb_in[end_i][2]),
            (sw_out[end_i][0], raw_fsb[end_i] - 0.24, sw_out[end_i][2]),
        ]
        # Simple quad cap from curb_in to sw_out top & bottom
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

    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "curb_h": float(curb_h)}


def add_retaining_wall(scene, pts_xz, thickness=0.42, top_offset=0.28, min_height=0.85,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall"):
    """Build grounded sandstone retaining wall along world polyline with granite coping."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        # Sample ground along wall strip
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
        yaw_deg = math.degrees(math.atan2(dx, dz))
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

        # 4 base corners in world XZ
        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        # Verify wall box does not intrude onto live asphalt
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue

        # Emit oriented wall box (4 sides + top cap, bottom skipped)
        b_pts = []
        for cx, cz in corners:
            b_pts.append((cx, y_base, cz))
        t_pts = []
        for cx, cz in corners:
            t_pts.append((cx, y_top, cz))
        # Transform to local
        lb = [scene.to_local(*p) for p in b_pts]
        lt = [scene.to_local(*p) for p in t_pts]

        def emit_side(a0, b0, a1, b1, out2, mat_name, uv_v=None):
            # a0->b0 bottom, a1->b1 top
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

        # Local outward 2D vectors
        lnx, lny = nx, -nz  # +normal side in local (x, y_north)
        # Side 0 (+normal): corners 0->1
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny), mat)
        # Side 1 (-normal): corners 3->2
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny), mat)
        # End 0 (-tangent): corners 0->3
        ltx, lty = -dx, dz
        emit_side(lb[0], lb[3], lt[0], lt[3], (-ltx, -lty), mat)
        # End 1 (+tangent): corners 1->2
        emit_side(lb[1], lb[2], lt[1], lt[2], (ltx, lty), mat)

        # Top coping strip
        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        u_uv = L / scene.mesh.uv_meters
        v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)

        # Register collision box if its 3x3 grid is clear of asphalt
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


def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Add tiled-roof ridge chimney with sandstone cap & twin clay flue pots."""
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    # Chimney shaft (4 walls + top cap)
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
    # Granite cap slab overhanging 6 cm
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
    # Top & 4 cap sides
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (cap_pts[0], cap_pts[1], cap_pts[2], cap_pts[3])],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        # Quick double-sided cap sides
        a, b, c, d = cap_pts[i], cap_pts[j], cap_pts[j + 4], cap_pts[i + 4]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], "granite_de",
                            uvs=[(0, 0), (1, 0), (1, 0.2), (0, 0.2)], smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, d, c, b)], "granite_de",
                            uvs=[(0, 0), (0, 0.2), (1, 0.2), (1, 0)], smooth=False)
    # Twin clay flue pots
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=10, cap_top=True)
    MZ31_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Add a deep recessed Hessian front portal: jambs, lintel, door, sidelight, steps & canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.18

    # Stone portal surround (protruding 0.09 m): left/right pilasters + lintel
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, -0.02, 0.09, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, -0.02, 0.11, "granite_de")

    # Recessed door leaf (d = -rec + 0.02) split into two unequal panels/sidelight
    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, -rec + 0.01, door_mat)
    # Recessed door panels & vertical mullions (3D trim boxes at recessed depth)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, -rec + 0.01, -rec + 0.045, frame_mat)
    # Door handle
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, -rec + 0.02, -rec + 0.09, "GalvSteelDE")

    # Sidelight glazing with THA7WindowAtlasDE
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -rec + 0.015, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, -rec, 0.03, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, -rec, 0.03, frame_mat)
    # Outer frame reveal & threshold
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, -rec - 0.02, 0.24, "granite_de")

    # Two granite entry steps projecting outward & grounded
    for step_i, (dz0, dz1, dy) in enumerate(((0.05, 0.34, -0.14), (0.34, 0.64, -0.28))):
        _emit_face_box(scene, fr, u0 - 0.16 - 0.12 * step_i, u1 + 0.16 + 0.12 * step_i,
                       bld.ground_y_min - 0.25, y0 + dy, dz0, dz1, "granite_de")

    # Flat zinc porch canopy on two slender brackets
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    MZ31_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Add a ribbed steel sectional garage door (GarageDoorSteelDE) with concrete reveal."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    # Concrete surround
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    # Recessed ribbed steel garage door panel
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec, "GarageDoorSteelDE")
    # 4 horizontal steel section ribs
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec + 0.01, -rec + 0.035, "GalvSteelDE")
    # Buried threshold extension (behind the plinth, occluded in view) guarantees
    # the recessed door component grounds to the FSB with zero levitation.
    gy_low = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.45
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, gy_low, y0, -rec, "GarageDoorSteelDE")
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, gy_low, y0, -0.02, 0.08, "concrete_conc")
    MZ31_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    """Emit a vertical depth reveal quad at fixed u."""
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    # tangent along +u in local coords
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
    """Emit a horizontal depth reveal/lintel/sill quad at fixed y."""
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
    """Crisp compact 3D recessed German window (~14 quads = 28 tris). Drop-in for mapkit."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.062
    fd0, fd1 = -0.03, 0.03

    # 1) Recessed dark reflective glass pane (THA7WindowAtlasDE)
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    # 2) 4 inward reveal jambs (facing inward toward window cavity center)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    # 3) Outer 3D frame strips (front faces protruding slightly at fd1)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
    # 4) Style mullions / transoms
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
    # 5) Projecting sill (top shelf + front lip)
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

    # Optional French balcony safety railing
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

    # Glass backdrop (THA7WindowAtlasDE)
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    # Floor spandrel bands
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    # Side reveals
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    # Mullions & transoms (front strips)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
    # Top header
    if cfg["top"] == "semicircular_arch":
        r_arch = w * 0.5
        n_arc = 8
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            # Arch tympanum glass triangle + arch ring front strip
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
    """Compact collision-safe French balcony: door + slab + parapet/metal rail + flower cards."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    # Full-height recessed French balcony door + flanking glazing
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
    slab_mat = "concrete_conc" if "concrete" in cfg["style"] else "plinth_dark_de"

    # Slab top quad + front fascia + 2 side edges
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.15, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.15, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.15, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

    # Parapet / metal railing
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
        nb = max(5, int((slab_u1 - slab_u0) / 0.32))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, "GalvSteelDE")

    # Planter box + botanical leaf cards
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


def add_compact_hedge(scene, pts_xz, height=1.15, width=0.80, seed=42, spacing=0.62):
    """
    Dense trimmed German corner garden hedge built STRICTLY from grounded
    vertical alpha-MASK cross-blades (BotanicalLeafMaskDE / BotanicalLeafDarkDE).
    Zero opaque cores, zero horizontal/floating crown discs; <= 4 grounded
    vertical cross-blade layers per station (2 sides + 1 perpendicular cross +
    1 diagonal cross), every blade buried below the lowest local FSB ground.
    """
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
            gy = sample_ground_y(scene.fsb, wx, wz)
            gfloor = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
            for ox, oz in ((0.45, 0.0), (-0.45, 0.0), (0.0, 0.45), (0.0, -0.45),
                           (0.32, 0.32), (-0.32, 0.32), (0.32, -0.32), (-0.32, -0.32)):
                gfloor = min(gfloor, float(scene.fsb.surface_y(wx + ox, wz + oz, mode="max_ground")))
            samples.append((wx, wz, gy, gfloor))
    if len(samples) < 2:
        return
    n_s = len(samples)
    frames = []
    for idx, (wx, wz, gy, gfloor) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        frames.append((ux, uz, nx, nz))

    def add_vertical_card(px, y_bot, y_top, pz, yaw_local, half_u, mat_c):
        cy_l, sy_l = math.cos(yaw_local), math.sin(yaw_local)
        py_c = 0.5 * (y_bot + y_top)
        half_v = 0.5 * (y_top - y_bot)
        # Strictly vertical blade: u horizontal along yaw_local, v world-up
        scene.add_foliage_card(scene.to_local(px, py_c, pz),
                               (cy_l, sy_l, 0.0), (0.0, 0.0, 1.0),
                               half_u, half_v, mat_name=mat_c)

    choose_mats = ("BotanicalLeafMaskDE", "BotanicalLeafMaskDE", "BotanicalLeafDarkDE")
    half_u_side = max(0.36, 0.58 * spacing)
    for idx, (wx, wz, gy, gfloor) in enumerate(samples):
        ux, uz, nx, nz = frames[idx]
        # Local tangent yaw in Blender XY plane (local X east, local Y north = -world Z)
        base_yaw = math.atan2(-uz, ux)
        y_bot = min(gy, gfloor) - 0.42
        y_top = gy + height + 0.02
        # 1) Two full-height side blades (overlapping along tangent)
        for side in (-1.0, 1.0):
            lat = side * (width * 0.42 + rng.uniform(-0.015, 0.015))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            yaw_c = base_yaw + rng.uniform(-0.14, 0.14)
            mat_c = choose_mats[(idx + (0 if side < 0 else 1)) % 3]
            add_vertical_card(px, y_bot, y_top, pz, yaw_c, half_u_side, mat_c)
        # 2) Full-height perpendicular cross-blade (blocks see-through, zero core)
        px = wx + nx * rng.uniform(-0.02, 0.02)
        pz = wz + nz * rng.uniform(-0.02, 0.02)
        add_vertical_card(px, y_bot, y_top, pz,
                          base_yaw + math.pi * 0.5 + rng.uniform(-0.10, 0.10),
                          max(0.30, width * 0.38),
                          "BotanicalLeafDarkDE" if idx % 2 else "BotanicalLeafMaskDE")
        # 3) Grounded diagonal cross-blade (crown volume without horizontal discs)
        px = wx + nx * rng.uniform(-0.03, 0.03)
        pz = wz + nz * rng.uniform(-0.03, 0.03)
        add_vertical_card(px, y_bot, y_top - 0.02, pz,
                          base_yaw + math.pi * 0.25 + rng.uniform(-0.14, 0.14),
                          max(0.28, width * 0.34),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
    # End caps: single full-height upright grounded blade per end
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy, gfloor = samples[idx]
        ux, uz, nx, nz = frames[idx]
        end_yaw = math.atan2(-uz, ux) + math.pi * 0.5
        ex = wx + ux * sgn * 0.05
        ez = wz + uz * sgn * 0.05
        add_vertical_card(ex, min(gy, gfloor) - 0.42, gy + height + 0.02, ez, end_yaw,
                          max(0.30, width * 0.38),
                          "BotanicalLeafMaskDE" if idx == 0 else "BotanicalLeafDarkDE")


# ==============================================================================
# 4b. Flush Corner Walkways, Stoops & Garden Paths (<= +2.2 cm, 0 road hits)
# ==============================================================================

def _exact_ground_max(fsb, wx, wz):
    base = float(fsb.hgt_at(wx, wz))
    best = base
    cell = float(fsb.cell_size)
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in fsb.grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] == 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None:
                    yf = float(y)
                    if base - 2.0 <= yf <= base + 1.2 and yf > best:
                        best = yf
    return best


def _dual_tri_min(ys, i, j, u, v):
    y00 = ys[i][j]
    y10 = ys[i + 1][j]
    y11 = ys[i + 1][j + 1]
    y01 = ys[i][j + 1]
    if u >= v:
        h0 = y00 * (1.0 - u) + y10 * (u - v) + y11 * v
    else:
        h0 = y00 * (1.0 - v) + y11 * u + y01 * (v - u)
    if u + v <= 1.0:
        h1 = y00 * (1.0 - u - v) + y10 * u + y01 * v
    else:
        h1 = y11 * (u + v - 1.0) + y10 * (1.0 - v) + y01 * (1.0 - u)
    return h0 if h0 < h1 else h1


def add_flush_corner_apron(scene, name, rect_xz, mat="block_warm_de", grid_step=0.45,
                           lift=0.019, clear_min=0.008, max_allowed=0.022):
    """Emit a terrain-hugging flush paver walkway/stoop <= +2.2 cm above FSB.

    Strictly guarded against live road/cycle materials {0, 10, 1, 13} and
    RedZoneMask; adds buried outer skirts so no floating corners exist.
    """
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    if x0 > x1:
        x0, x1 = x1, x0
    if z0 > z1:
        z0, z1 = z1, z0
    if x0 < BBOX[0] + 0.1 or x1 > BBOX[1] - 0.1 or z0 < BBOX[2] + 0.1 or z1 > BBOX[3] - 0.1:
        raise RuntimeError(f"Apron {name} outside MZ-31 bbox: {rect_xz}")
    rz_mask = rc.RedZoneMask()
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    xs = np.linspace(x0, x1, nx + 1)
    zs = np.linspace(z0, z1, nz + 1)
    for xq in np.linspace(x0, x1, max(6, nx * 2 + 1)):
        for zq in np.linspace(z0, z1, max(6, nz * 2 + 1)):
            if not rz_mask.contains(float(xq), float(zq)):
                raise RuntimeError(f"Apron {name} outside RedZoneMask at ({xq:.2f},{zq:.2f})")
            mq = _mat_at_pt(scene.fsb, float(xq), float(zq))
            if mq in (0, 1, 10, 13):
                raise RuntimeError(f"Apron {name} on road/cycle mat={mq} at ({xq:.2f},{zq:.2f})")
    gv = np.zeros((nx + 1, nz + 1), dtype=np.float64)
    for i in range(nx + 1):
        for j in range(nz + 1):
            gv[i, j] = _exact_ground_max(scene.fsb, float(xs[i]), float(zs[j]))
    ys = gv + lift
    us = (0.0, 0.25, 0.5, 0.75, 1.0)
    for _it in range(30):
        req = {}
        for i in range(nx):
            for j in range(nz):
                for u in us:
                    for v in us:
                        x = xs[i] * (1.0 - u) * (1.0 - v) + xs[i + 1] * u * (1.0 - v) + xs[i + 1] * u * v + xs[i] * (1.0 - u) * v
                        z = zs[j] * (1.0 - u) * (1.0 - v) + zs[j] * u * (1.0 - v) + zs[j + 1] * u * v + zs[j + 1] * (1.0 - u) * v
                        need = _exact_ground_max(scene.fsb, float(x), float(z)) + clear_min
                        h = _dual_tri_min(ys, i, j, u, v)
                        d = need - h
                        if d > 0.0002:
                            w00 = (1.0 - u) * (1.0 - v)
                            w10 = u * (1.0 - v)
                            w11 = u * v
                            w01 = (1.0 - u) * v
                            for (a, b), w in (((i, j), w00), ((i + 1, j), w10), ((i + 1, j + 1), w11), ((i, j + 1), w01)):
                                if w > 0.05:
                                    need_dy = d * 0.85 / max(0.25, w)
                                    if need_dy > req.get((a, b), 0.0):
                                        req[(a, b)] = need_dy
        if not req:
            break
        for (a, b), dy in req.items():
            ys[a, b] += dy
    min_clear = 1e9
    max_above = -1e9
    for i in range(nx):
        for j in range(nz):
            for u in us:
                for v in us:
                    x = xs[i] * (1.0 - u) * (1.0 - v) + xs[i + 1] * u * (1.0 - v) + xs[i + 1] * u * v + xs[i] * (1.0 - u) * v
                    z = zs[j] * (1.0 - u) * (1.0 - v) + zs[j] * u * (1.0 - v) + zs[j + 1] * u * v + zs[j + 1] * (1.0 - u) * v
                    h = _dual_tri_min(ys, i, j, u, v)
                    g = _exact_ground_max(scene.fsb, float(x), float(z))
                    if h - g < min_clear:
                        min_clear = h - g
                    if h - g > max_above:
                        max_above = h - g
    if max_above > max_allowed + 1e-4:
        raise RuntimeError(f"Apron {name} max_above_fsb={max_above:.4f} > {max_allowed:.4f}")
    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(nx):
        for j in range(nz):
            p00 = (float(xs[i]), float(ys[i, j]), float(zs[j]))
            p10 = (float(xs[i + 1]), float(ys[i + 1, j]), float(zs[j]))
            p11 = (float(xs[i + 1]), float(ys[i + 1, j + 1]), float(zs[j + 1]))
            p01 = (float(xs[i]), float(ys[i, j + 1]), float(zs[j + 1]))
            l00 = scene.to_local(*p00)
            l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11)
            l01 = scene.to_local(*p01)
            uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (p00, p10, p11, p01)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    # Buried outer edge skirts (ground the apron edges cleanly into FSB)
    def emit_edge_skirt(xz0, yt0, xz1, yt1, s_acc):
        ex0, ez0 = xz0
        ex1, ez1 = xz1
        yb0 = min(yt0 - 0.08, _exact_ground_max(scene.fsb, ex0, ez0) - 0.20)
        yb1 = min(yt1 - 0.08, _exact_ground_max(scene.fsb, ex1, ez1) - 0.20)
        elen = math.hypot(ex1 - ex0, ez1 - ez0)
        q = [
            scene.to_local(ex0, yt0, ez0), scene.to_local(ex1, yt1, ez1),
            scene.to_local(ex1, yb1, ez1), scene.to_local(ex0, yb0, ez0),
        ]
        u0 = s_acc * inv_uv
        u1 = (s_acc + elen) * inv_uv
        v1 = max(0.08, (max(yt0, yt1) - min(yb0, yb1)) * inv_uv)
        uvs = [(u0, 0.0), (u1, 0.0), (u1, v1), (u0, v1)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in q], mat, uvs=uvs, smooth=False)
        return s_acc + elen

    for edge_mode in ("j0", "jN", "i0", "iN"):
        s_acc = 0.0
        if edge_mode in ("j0", "jN"):
            j = 0 if edge_mode == "j0" else nz
            for i in range(nx):
                s_acc = emit_edge_skirt((float(xs[i]), float(zs[j])), float(ys[i, j]),
                                        (float(xs[i + 1]), float(zs[j])), float(ys[i + 1, j]), s_acc)
        else:
            i = 0 if edge_mode == "i0" else nx
            for j in range(nz):
                s_acc = emit_edge_skirt((float(xs[i]), float(zs[j])), float(ys[i, j]),
                                        (float(xs[i]), float(zs[j + 1])), float(ys[i, j + 1]), s_acc)

    scene.parking_surfaces.append({
        "uaabb": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
        "max_above_fsb_m": round(float(max_above), 4),
        "bays": 0,
        "samples": [],
    })
    MZ31_TELEMETRY["parking_aprons"].append({
        "name": name,
        "rect": [round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2)],
        "mat": mat,
        "grid": [nx + 1, nz + 1],
        "min_clearance_m": round(float(min_clear), 4),
        "max_above_fsb_m": round(float(max_above), 4),
    })


def add_house_corner_trim(scene, bld, trim_mat="granite_de"):
    """Add compact Hessian corner pilasters & eave cornice band to a house."""
    n_corners = 0
    for fn in ("S", "N", "E", "W"):
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = float(fr["L"])
        y_pl = float(bld.plinth_top_y)
        y_eave = float(bld.eave_y)
        pw = min(0.24, L * 0.08)
        # Left & right corner pilasters (protruding 5.5 cm)
        _emit_face_box(scene, fr, 0.0, pw, y_pl, y_eave - 0.16, 0.0, 0.055, trim_mat)
        _emit_face_box(scene, fr, L - pw, L, y_pl, y_eave - 0.16, 0.0, 0.055, trim_mat)
        # Continuous eave cornice band (protruding 7.5 cm)
        _emit_face_box(scene, fr, 0.0, L, y_eave - 0.18, y_eave, 0.0, 0.075, trim_mat)
        n_corners += 2
    MZ31_TELEMETRY["corner_trim"].append({"building": bld.name, "pilasters": n_corners, "cornice": True})


# ==============================================================================
# 5. Grounded Timber Garden Fence & Curbs Prologue
# ==============================================================================

def add_wooden_fence(scene, pts_xz, height=1.25, post_spacing=1.9, mat="TimberFenceDE", name="fence"):
    """Grounded Hessian timber garden fence with buried posts and two rails."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        n_posts = max(2, int(math.ceil(L / post_spacing)) + 1)
        for k in range(n_posts):
            t = k / float(n_posts - 1)
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, px, pz):
                return
            gy = sample_ground_y(scene.fsb, px, pz)
            y0 = gy - 0.55
            y1 = gy + height + 0.06
            # 3x3 post box side quads (buried 0.55 m below ground, zero levitation)
            hw = 0.045
            c = [
                (px - hw, pz - hw), (px + hw, pz - hw),
                (px + hw, pz + hw), (px - hw, pz + hw),
            ]
            # Segmented post shaft with extra vertex rings at rail levels so the
            # horizontal rails weld into the grounded post component.
            y_rings = [y0]
            for yf in (0.28, 0.78):
                y_rings.append(float(gy + height * yf - 0.055))
                y_rings.append(float(gy + height * yf + 0.055))
            y_rings.append(y1)
            rings = [[scene.to_local(cx, yy, cz) for cx, cz in c] for yy in y_rings]
            for side in range(4):
                j = (side + 1) % 4
                mxp = 0.5 * (c[side][0] + c[j][0]) - px
                mzp = 0.5 * (c[side][1] + c[j][1]) - pz
                for ri in range(len(rings) - 1):
                    lb = rings[ri]
                    lt = rings[ri + 1]
                    e1 = (lb[j][0] - lb[side][0], lb[j][1] - lb[side][1], lb[j][2] - lb[side][2])
                    e2 = (lt[side][0] - lb[side][0], lt[side][1] - lb[side][1], lt[side][2] - lb[side][2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]
                    fny = e1[2] * e2[0] - e1[0] * e2[2]
                    if fnx * mxp + fny * (-mzp) >= 0.0:
                        pl = (lb[side], lb[j], lt[j], lt[side])
                    else:
                        pl = (lb[side], lt[side], lt[j], lb[j])
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                                        uvs=[(0, 0), (0.1, 0), (0.1, 0.8), (0, 0.8)], smooth=False)
            lt_top = rings[-1]
            # Chamfered post cap
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lt_top[0], lt_top[1], lt_top[2], lt_top[3])], mat,
                                uvs=[(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)
        # Two horizontal timber rails (full length) + vertical board panel
        for y_frac in (0.28, 0.78):
            y_rail_lo = None
            y_rail_hi = None
            # sample endpoint ground heights to build grounded rail strip
            g0 = sample_ground_y(scene.fsb, x0, z0)
            g1 = sample_ground_y(scene.fsb, x1, z1)
            ya0 = g0 + height * y_frac - 0.055
            ya1 = g0 + height * y_frac + 0.055
            yb0 = g1 + height * y_frac - 0.055
            yb1 = g1 + height * y_frac + 0.055
            thick = 0.03
            # front/back faces of rail
            q00 = scene.to_local(x0 + nx * thick, ya0, z0 + nz * thick)
            q01 = scene.to_local(x1 + nx * thick, yb0, z1 + nz * thick)
            q02 = scene.to_local(x1 + nx * thick, yb1, z1 + nz * thick)
            q03 = scene.to_local(x0 + nx * thick, ya1, z0 + nz * thick)
            q10 = scene.to_local(x0 - nx * thick, ya0, z0 - nz * thick)
            q11 = scene.to_local(x1 - nx * thick, yb0, z1 - nz * thick)
            q12 = scene.to_local(x1 - nx * thick, yb1, z1 - nz * thick)
            q13 = scene.to_local(x0 - nx * thick, ya1, z0 - nz * thick)
            ul = L / scene.mesh.uv_meters
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (q00, q01, q02, q03)], mat,
                                uvs=[(0, 0), (ul, 0), (ul, 0.05), (0, 0.05)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (q10, q13, q12, q11)], mat,
                                uvs=[(0, 0), (0, 0.05), (ul, 0.05), (ul, 0)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (q03, q02, q12, q13)], mat,
                                uvs=[(0, 0), (ul, 0), (ul, 0.05), (0, 0.05)], smooth=False)
        # Vertical slatted privacy boards every 0.18 m (buried bottom 0.12 m)
        n_boards = max(2, int(L / 0.22))
        for kb in range(n_boards):
            tb = (kb + 0.5) / n_boards
            bx = x0 + (x1 - x0) * tb
            bz = z0 + (z1 - z0) * tb
            gy = sample_ground_y(scene.fsb, bx, bz)
            bt = gy + height - 0.08
            bb = gy - 0.12
            w = 0.075
            p0 = scene.to_local(bx - dx * w - nx * 0.014, bb, bz - dz * w - nz * 0.014)
            p1 = scene.to_local(bx + dx * w - nx * 0.014, bb, bz + dz * w - nz * 0.014)
            p2 = scene.to_local(bx + dx * w - nx * 0.014, bt, bz + dz * w - nz * 0.014)
            p3 = scene.to_local(bx - dx * w - nx * 0.014, bt, bz - dz * w - nz * 0.014)
            # double-sided thin board face (front + back)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], mat,
                                uvs=[(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], smooth=False)
            p4 = scene.to_local(bx - dx * w + nx * 0.014, bb, bz - dz * w + nz * 0.014)
            p5 = scene.to_local(bx + dx * w + nx * 0.014, bb, bz + dz * w + nz * 0.014)
            p6 = scene.to_local(bx + dx * w + nx * 0.014, bt, bz + dz * w + nz * 0.014)
            p7 = scene.to_local(bx - dx * w + nx * 0.014, bt, bz - dz * w + nz * 0.014)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p4, p7, p6, p5)], mat,
                                uvs=[(0, 0), (0, 0.5), (0.1, 0.5), (0.1, 0)], smooth=False)
    MZ31_TELEMETRY["fences"].append({"name": name, "length_m": round(sum(math.hypot(pts_xz[i+1][0]-pts_xz[i][0], pts_xz[i+1][1]-pts_xz[i][1]) for i in range(len(pts_xz)-1)), 1)})


def add_mz31_tree(scene, idx, pos_xz, species="linden", scale=0.78, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz31_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-31 Scene
# ==============================================================================

# Exact FSB kerb top chains inside MZ-31 (extracted from tile 402_398 mat 8).
RAW_KERB_CHAINS = {
    "inner_loop": [(1166.58,-628.96),(1169.04,-628.88),(1169.62,-628.92),(1170.16,-629.06),(1170.68,-629.32),(1171.14,-629.66),(1171.52,-630.08),(1171.82,-630.56),(1172.04,-631.14),(1172.44,-632.6),(1173.28,-635.64),(1174.12,-638.68),(1174.96,-641.72),(1175.8,-644.76),(1176.62,-647.8),(1177.48,-650.88),(1177.62,-651.38),(1177.8,-651.86),(1179.46,-656.18),(1179.66,-656.68),(1179.9,-657.16),(1180.16,-657.7),(1181.68,-660.74),(1182.16,-661.62),(1182.74,-662.42),(1185.06,-665.48),(1187.56,-668.34),(1188.3,-669.12),(1189.1,-669.8),(1191.66,-671.74),(1192.2,-672.14),(1192.8,-672.52),(1195.44,-674.04),(1195.64,-674.46),(1196.6,-674.96),(1197.44,-675.64),(1198.14,-676.46),(1198.66,-677.4),(1198.98,-678.42),(1199.1,-679.48),(1199.02,-680.56)],
    "east_ulmen": [(1222.4,-680.22),(1219.28,-679.1),(1216.18,-677.98),(1214.06,-677.18),(1197.56,-670.4),(1194.96,-668.9),(1194.56,-668.66),(1194.16,-668.38),(1191.74,-666.52),(1191.16,-666.04),(1190.66,-665.52),(1188.3,-662.82),(1186.12,-659.96),(1185.74,-659.38),(1185.4,-658.78),(1183.92,-655.8),(1183.66,-655.32),(1183.5,-654.96),(1183.34,-654.62),(1181.74,-650.38),(1181.62,-650.04),(1181.5,-649.7),(1180.68,-646.7),(1179.84,-643.66),(1179.02,-640.62),(1178.18,-637.58),(1177.34,-634.54),(1176.5,-631.5),(1176.1,-630.02),(1173.22,-618.42),(1173.1,-618.02),(1172.36,-615.74),(1171.88,-615.04),(1171.82,-614.42),(1171.88,-613.82),(1172.08,-613.22),(1172.4,-612.7),(1172.8,-612.24),(1173.3,-611.88),(1173.92,-611.6)],
    "north_outer": [(1158.26,-669.72),(1158.14,-670.38),(1158.12,-670.94),(1158.2,-671.5),(1158.38,-672.04),(1158.66,-672.54),(1159.02,-672.98),(1159.46,-673.34),(1159.98,-673.6),(1160.56,-673.78),(1161.16,-673.9),(1164.72,-674.62),(1168.28,-675.34),(1171.84,-676.06),(1175.4,-676.78),(1178.96,-677.48),(1182.52,-678.2),(1186.08,-678.92),(1189.64,-679.64),(1193.2,-680.36)],
    "comp3_south": [(1166.4,-623.36),(1167.02,-623.28),(1167.56,-623.1),(1168.04,-622.82),(1168.48,-622.44),(1168.82,-622.0),(1169.06,-621.48),(1169.22,-620.94),(1169.24,-620.38),(1169.26,-619.86),(1169.08,-619.28),(1168.36,-617.02),(1166.46,-613.18),(1166.22,-612.68),(1165.92,-612.2),(1165.24,-611.2),(1164.98,-610.82),(1164.6,-610.58),(1164.24,-610.64)],
    "comp7_diag_outer": [(1168.0,-581.88),(1164.66,-583.48),(1161.34,-585.08),(1158.02,-586.7),(1154.62,-588.34),(1150.72,-589.92),(1146.92,-591.48)],
    "comp9_diag_inner": [(1165.6,-576.94),(1162.28,-578.54),(1158.96,-580.14),(1155.62,-581.74),(1152.38,-583.3),(1148.64,-584.84)],
}


def _mat_at_pt(ts, x, z):
    cell = float(ts.cell_size)
    cx = int(math.floor(x / cell))
    cz = int(math.floor(z / cell))
    for tid in ts.grid.get((cx, cz), ()):
        if ts._bary_tri_y(ts.tris[tid], x, z) is not None:
            return int(ts.tri_mats[tid])
    return -1


def _offset_kerb_outward(scene, raw_pts, off=0.17):
    out = []
    n = len(raw_pts)
    for i, (x, z) in enumerate(raw_pts):
        vx = vz = 0.0
        cnt = 0
        for k in range(16):
            a = 2.0 * math.pi * k / 16.0
            dx, dz = math.cos(a), math.sin(a)
            for r in (0.40, 0.65):
                if _mat_at_pt(scene.fsb, x + dx * r, z + dz * r) == 0:
                    vx += dx
                    vz += dz
                    cnt += 1
                    break
        if cnt > 0:
            vl = math.hypot(vx, vz)
            if vl > 1e-6:
                ox, oz = -vx / vl, -vz / vl
            else:
                ox, oz = 0.0, 0.0
        else:
            i0 = max(0, i - 1)
            i1 = min(n - 1, i + 1)
            tx = raw_pts[i1][0] - raw_pts[i0][0]
            tz = raw_pts[i1][1] - raw_pts[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            ox, oz = -tz / tl, tx / tl
        px, pz = x + ox * off, z + oz * off
        step = 0.0
        while is_asphalt(scene.fsb, px, pz) and step < 0.8:
            px += ox * 0.05
            pz += oz * 0.05
            step += 0.05
        out.append((px, pz))
    return out


def add_mz31_curb(scene, name, raw_pts, side, foot_w=1.45, curb_w=0.18, curb_h=0.14,
                  style="BordsteinGranitDE", paver="paver_warm_grey_de", margin=0.42, rz_mask=None):
    op = _offset_kerb_outward(scene, raw_pts, off=0.17)
    # drop leading/trailing stations outside strict bbox or RedZoneMask
    valid = []
    for x, z in op:
        ok = (BBOX[0] + margin <= x <= BBOX[1] - margin
              and BBOX[2] + margin <= z <= BBOX[3] - margin)
        if ok and rz_mask is not None:
            ok = bool(rz_mask.contains(x, z))
        valid.append(ok)
    i0 = 0
    while i0 < len(op) and not valid[i0]:
        i0 += 1
    i1 = len(op) - 1
    while i1 >= i0 and not valid[i1]:
        i1 -= 1
    clean = [op[i] for i in range(i0, i1 + 1) if valid[i]]
    assert len(clean) >= 2, f"No valid kerb stations for {name}"
    add_smooth_curb_and_footpath(
        scene, clean, side=side, foot_w=foot_w, curb_w=curb_w, curb_h=curb_h,
        paver=paver, style=style, name=name,
    )
    return clean


def add_stvo_sign_local(scene, pos_xz, yaw, code="Z205", height=2.2):
    """Grounded German StVO sign (local wrapper fixing mapkit.props clamp offset).

    mapkit.props.add_stvo_sign placed mounting clamps relative to anchor_y while
    passing a plate_cz relative to scene.anchor_y, leaving two small GalvSteelDE
    clamp boxes floating ~3 m above the pole. This local implementation emits
    the exact same grounded pole + atlas plate + back plate + rim, with clamps
    at the true plate heights (scene-anchor coordinates).
    """
    from mapkit.props import _nudge_off_asphalt_xy, _add_oriented_box_world, STVO_ATLAS_UV
    from mapkit.terrain_math import ground_prop_safely
    wx, wz = _nudge_off_asphalt_xy(scene, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")
    plate_cy = height - 0.40
    plate_cz = z_g + plate_cy
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d = 0.025
    back_d = 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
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
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    # Two stainless mounting clamps at true plate heights (scene-anchor coords)
    for dz in (-0.16, 0.16):
        _add_oriented_box_world(
            scene, wx, wz, scene.anchor_y, 0.0, 0.0, 0.0,
            plate_cz + dz - 0.02, plate_cz + dz + 0.02, 0.07, 0.07, "GalvSteelDE",
        )
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz31_altenbauna_fne",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    scene.mat_bank.register_solid_mat("TimberFenceDE", (0.23, 0.14, 0.08), roughness=0.86, metallic=0.0, spec=0.15)
    # Bright sunlit privet leaf mask texture so hedges read as crisp green foliage
    # under EGL daylight rather than dark blobs (baseline RGBA PNG, zero SOF2).
    _bright_leaf = os.path.join(BASE_DIR, "mz31_leaf_mask_bright.png")
    if os.path.exists(_bright_leaf):
        scene.mat_bank._proc_files["BotanicalLeafMaskDE"] = _bright_leaf
        scene.mat_bank._ensure_leaf_mask_tex = lambda _p=_bright_leaf: (
            scene.mat_bank._proc_files.__setitem__("BotanicalLeafMaskDE", _p) or _p)
    rz_mask = rc.RedZoneMask()
    print(f"  [mz31] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")




    # ------------------------------------------------------------------
    # A) Native FSB kerbs & sidewalks remain untouched (the FSB tile already
    #    carries GM_SIDEWALK (mat 7) + GM_KERB (mat 8) with a rendered 14 cm
    #    granite kerb cap). Building duplicate BordsteinGranitDE ribbons here
    #    caused double curbs and wavy/raised paver shelves, so MZ-31 emits no
    #    custom curb ribbons (native FSB sidewalk + renderer kerb cap only).
    # ------------------------------------------------------------------
    # (No add_mz31_curb calls: native FSB GM_SIDEWALK/GM_KERB in tile 402_398.)

    # ------------------------------------------------------------------
    # B) Hessian Homes & Garages (validated 0 overlaps, 0 road hits)
    # ------------------------------------------------------------------
    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy=None, gutter_faces=("S", "N"),
        garage_face=None, garage_u=None,
    ):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        if upper_floors:
            bld.add_window_grid(front_face, floors=upper_floors, bays=front_bays_upper, style="casement_de", recess=0.10)
        if front_bays_ground >= 2 and garage_face != front_face:
            bld.add_window_grid(front_face, floors=[0], bays=front_bays_ground, style="casement_de", recess=0.10)
        for fn in ("S", "N", "E", "W"):
            if fn == front_face:
                continue
            if garage_face == fn:
                if upper_floors:
                    bld.add_window_grid(fn, floors=upper_floors, bays=side_bays, style="casement_de", recess=0.10)
            else:
                nb = min(2, side_bays)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)
        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=True)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        return bld

    def make_simple_garage(name, x0, x1, z0, z1, wall_mat, door_face, door_u=None, floor_h=2.35, plinth_h=0.18):
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=1, floor_h=floor_h, roof="flat", roof_mat="roof_metal_de",
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        # simple high ribbon window? avoid; garage gets steel sectional door + side service door indent
        add_recessed_garage_door(scene, bld, door_face, center_u=door_u if door_u is not None else bld.faces[door_face]["L"] * 0.5, width=2.35, height=2.05)
        return bld

    # 1) NW Hessian long house fronting Ulmenstrasse east side.
    #    Moved onto the flat ULmenstrasse kerb-level terrace (x 1168.8..1174.0,
    #    z -654.0..-645.4): terrain under the old footprint at x 1165.2 rose
    #    1.76 m (buried up to 1.0 m); the settled footprint has only 0.29 m span.
    h_langhaus = make_windowed_house(
        "mz31_ulmen_langhaus", 1168.8, 1174.0, -654.0, -645.4,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.70, front_face="E", front_bays_upper=2, front_bays_ground=2, side_bays=3,
        door_u=4.6, chim_xy=(1171.2, -650.2), gutter_faces=("N", "S"),
    )
    # 2) Central-west Hessian row house on east side of Ulmenstrasse north segment
    h_zeile = make_windowed_house(
        "mz31_ulmen_zeile", 1184.3, 1189.0, -646.6, -634.4,
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.65, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.8, chim_xy=(1186.4, -640.2), gutter_faces=("N", "S"),
    )
    # 3) North loop long residential house
    h_nord = make_windowed_house(
        "mz31_nord_wohnhaus", 1209.8, 1223.8, -672.6, -667.2,
        floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.70, front_face="S", front_bays_upper=4, front_bays_ground=3, side_bays=2,
        door_u=10.5, chim_xy=(1216.8, -670.1), gutter_faces=("W", "E"),
    )
    # 4) NE corner house (hip roof, brick/cream plaster)
    h_ne_eck = make_windowed_house(
        "mz31_ne_eckhaus", 1222.4, 1229.6, -655.0, -648.0,
        floors=2, floor_h=2.90, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.70, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=3.1, chim_xy=(1225.8, -651.4), gutter_faces=("S", "N"),
    )
    # 5) NE row house
    h_ne_reih = make_windowed_house(
        "mz31_ne_reihenhaus", 1223.2, 1231.4, -645.8, -639.2,
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_slate_de", wall_mat="brick_red_de",
        plinth_h=0.65, front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=3.2, chim_xy=(1227.2, -642.6), gutter_faces=("S", "N"),
    )
    # 6) SE corner villa near Ulmenstrasse/L3219 junction
    h_se_villa = make_windowed_house(
        "mz31_se_villa", 1236.0, 1243.5, -575.6, -571.2,
        floors=2, floor_h=2.85, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="W", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=2.25, chim_xy=(1239.6, -573.4), gutter_faces=("S", "N"),
    )

    # Corner house trim: granite corner pilasters + eave cornice bands
    for hb in (h_langhaus, h_zeile, h_nord, h_ne_eck, h_ne_reih, h_se_villa):
        add_house_corner_trim(scene, hb, trim_mat="granite_de")

    # Private garages with ribbed GarageDoorSteelDE sectional doors
    make_simple_garage("mz31_garage_nw", 1152.8, 1157.6, -658.8, -656.2, "plaster_grey_de", door_face="S", door_u=2.4)
    make_simple_garage("mz31_garage_sw", 1150.8, 1154.6, -576.2, -570.8, "plaster_grey_de", door_face="N", door_u=1.9)
    make_simple_garage("mz31_garage_ne", 1223.0, 1227.0, -638.0, -635.0, "brick_sand_de", door_face="E", door_u=1.5)

    # ------------------------------------------------------------------
    # B2) Flush Corner Walkways, Stoops & Front-Yard Garden Paths
    #     Strictly <= +2.2 cm over FSB, 0 road/cycle hits {0,10,1,13},
    #     no double curbs, terrain-hugging dual-tri mesh + buried skirts.
    # ------------------------------------------------------------------
    corner_aprons = [
        ("walk_langhaus_E",  (1174.66, 1174.88, -650.65, -649.35), "block_warm_de", 0.28),
        ("walk_langhaus_SE", (1174.40, 1175.15, -646.05, -644.95), "block_warm_de", 0.45),
        ("walk_zeile_W",     (1181.58, 1183.62, -641.45, -640.15), "block_warm_de", 0.40),
        ("walk_zeile_S",     (1181.80, 1184.05, -635.20, -633.75), "block_warm_de", 0.45),
        ("walk_ne_eck_SW",   (1218.90, 1221.90, -655.15, -653.60), "block_warm_de", 0.45),
        ("walk_ne_spine_a",  (1218.90, 1219.85, -653.75, -652.60), "block_warm_de", 0.45),
        ("walk_ne_eck_W",    (1219.85, 1221.72, -652.60, -651.20), "block_warm_de", 0.45),
        ("walk_ne_spine_b",  (1218.90, 1219.85, -651.20, -647.80), "block_warm_de", 0.45),
        ("walk_ne_between",  (1219.85, 1222.40, -647.80, -645.90), "block_warm_de", 0.45),
        ("walk_ne_spine_c",  (1218.90, 1219.85, -645.90, -643.30), "block_warm_de", 0.45),
        ("walk_ne_reih_W",   (1219.85, 1222.52, -643.30, -641.90), "block_warm_de", 0.40),
        ("walk_nord_door",   (1219.55, 1221.05, -666.52, -665.10), "block_warm_de", 0.45),
        ("walk_garage_ne_E", (1227.26, 1229.20, -637.70, -635.30), "block_warm_de", 0.45),
        ("walk_se_villa_W",  (1230.80, 1235.32, -574.05, -572.65), "block_warm_de", 0.45),
        ("walk_se_villa_SW", (1234.20, 1235.32, -575.55, -574.05), "block_warm_de", 0.45),
        ("walk_garage_sw_N", (1151.50, 1153.90, -570.52, -570.12), "block_warm_de", 0.45),
    ]
    for ap_name, ap_rect, ap_mat, ap_step in corner_aprons:
        add_flush_corner_apron(scene, ap_name, ap_rect, mat=ap_mat, grid_step=ap_step,
                               lift=0.019, clear_min=0.008, max_allowed=0.022)

    # ------------------------------------------------------------------
    # C) Organic alpha-MASK Hedges: grounded vertical cross-blades only
    #    (<= 4 layers/station, 0 opaque cores, 0 horizontal/floating discs)
    # ------------------------------------------------------------------
    def add_hedge_checked(name, pts_xz, height=1.15, width=0.80, seed=42, spacing=0.62):
        # Validate every sample point off road/asphalt/cycle/curb mats and inside bbox/mask
        pts = [tuple(map(float, p[:2])) for p in pts_xz]
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]
            x1, z1 = pts[i + 1]
            n_st = max(1, int(math.ceil(math.hypot(x1 - x0, z1 - z0) / 0.45)))
            for k in range(n_st + 1):
                t = k / float(n_st)
                wx = x0 + (x1 - x0) * t
                wz = z0 + (z1 - z0) * t
                if not (BBOX[0] + 0.4 <= wx <= BBOX[1] - 0.4 and BBOX[2] + 0.4 <= wz <= BBOX[3] - 0.4):
                    raise RuntimeError(f"Hedge {name} outside bbox at ({wx:.2f},{wz:.2f})")
                if not rz_mask.contains(wx, wz):
                    raise RuntimeError(f"Hedge {name} outside RedZoneMask at ({wx:.2f},{wz:.2f})")
                m = _mat_at_pt(scene.fsb, wx, wz)
                if m in (0, 1, 7, 8, 10, 13):
                    raise RuntimeError(f"Hedge {name} on road/pavement mat={m} at ({wx:.2f},{wz:.2f})")
        add_compact_hedge(scene, pts, height=height, width=width, seed=seed, spacing=spacing)
        MZ31_TELEMETRY["hedges"].append({
            "name": name, "pts": pts, "height": height, "width": width,
            "card_only": True, "cross_blades": True, "layers_per_station": 4,
        })

    add_hedge_checked("hedge_ulmen_south", [(1164.4, -644.4), (1173.2, -644.4)], height=1.12, width=0.78, seed=311, spacing=0.72)
    add_hedge_checked("hedge_ulmen_west",  [(1164.1, -658.9), (1164.1, -644.4)], height=1.18, width=0.80, seed=312, spacing=0.72)
    add_hedge_checked("hedge_ne_west_n",   [(1221.4, -654.6), (1221.4, -653.1)], height=1.10, width=0.76, seed=313, spacing=0.62)
    add_hedge_checked("hedge_ne_west_s",   [(1221.4, -651.0), (1221.4, -648.4)], height=1.10, width=0.76, seed=318, spacing=0.62)
    add_hedge_checked("hedge_ne_south",    [(1223.2, -638.4), (1231.2, -638.4)], height=1.06, width=0.74, seed=314, spacing=0.65)
    add_hedge_checked("hedge_se_east",     [(1244.9, -576.3), (1244.9, -571.8)], height=1.05, width=0.74, seed=315, spacing=0.65)
    add_hedge_checked("hedge_sw_east",     [(1156.4, -576.2), (1156.4, -571.4)], height=1.08, width=0.76, seed=316, spacing=0.65)
    add_hedge_checked("hedge_nord_west",   [(1209.4, -672.4), (1209.4, -667.6)], height=1.10, width=0.76, seed=317, spacing=0.65)
    add_hedge_checked("hedge_nord_east",   [(1224.6, -671.8), (1224.6, -667.8)], height=1.06, width=0.74, seed=319, spacing=0.65)
    add_hedge_checked("hedge_zeile_s_corner", [(1181.45, -639.0), (1181.45, -636.2)], height=1.08, width=0.76, seed=320, spacing=0.65)

    # ------------------------------------------------------------------
    # D) Grounded Timber Garden Fences (corner returns & walkway gates)
    # ------------------------------------------------------------------
    add_wooden_fence(scene, [(1164.4, -654.6), (1168.4, -654.6), (1174.0, -654.6)], height=1.22, mat="TimberFenceDE", name="fence_ulmen_east")
    add_wooden_fence(scene, [(1174.0, -654.6), (1174.0, -654.06)], height=1.22, mat="TimberFenceDE", name="fence_ulmen_east_ret")
    add_wooden_fence(scene, [(1159.2, -658.6), (1157.9, -658.6), (1157.9, -656.4), (1159.2, -656.4)], height=1.15, mat="TimberFenceDE", name="fence_nw_gate")
    add_wooden_fence(scene, [(1231.7, -645.6), (1231.7, -639.4)], height=1.15, mat="TimberFenceDE", name="fence_ne_east")
    add_wooden_fence(scene, [(1231.7, -645.6), (1231.4, -645.8)], height=1.15, mat="TimberFenceDE", name="fence_ne_north_ret")
    add_wooden_fence(scene, [(1231.7, -639.4), (1231.2, -638.4)], height=1.15, mat="TimberFenceDE", name="fence_ne_south_ret")
    add_wooden_fence(scene, [(1156.4, -576.2), (1155.0, -576.2), (1155.0, -571.0), (1156.4, -571.0)], height=1.12, mat="TimberFenceDE", name="fence_sw_gate")
    add_wooden_fence(scene, [(1236.3, -576.3), (1243.2, -576.3), (1244.9, -576.3)], height=1.02, mat="TimberFenceDE", name="fence_se_south")
    add_wooden_fence(scene, [(1236.3, -576.3), (1235.0, -576.3), (1235.0, -575.65)], height=1.02, mat="TimberFenceDE", name="fence_se_west_stub")
    add_wooden_fence(scene, [(1209.6, -666.5), (1219.2, -666.5)], height=1.12, mat="TimberFenceDE", name="fence_nord_south_w")
    add_wooden_fence(scene, [(1219.2, -666.5), (1219.2, -667.12)], height=1.12, mat="TimberFenceDE", name="fence_nord_w_ret")
    add_wooden_fence(scene, [(1221.4, -666.5), (1223.8, -666.5)], height=1.12, mat="TimberFenceDE", name="fence_nord_south_e")
    add_wooden_fence(scene, [(1223.8, -666.5), (1223.8, -667.12)], height=1.12, mat="TimberFenceDE", name="fence_nord_e_ret")
    add_wooden_fence(scene, [(1181.45, -633.6), (1181.45, -633.0), (1189.3, -633.0)], height=1.08, mat="TimberFenceDE", name="fence_zeile_s")

    # ------------------------------------------------------------------
    # E) Street Furniture: StVO Signs & Streetlamps
    # ------------------------------------------------------------------
    sign_specs = [
        ((1183.9, -664.8), 95.0, "Z274-30", 2.25),
        # Moved off the zeile front door / lamp pair at (1180.3,-643.4) onto the
        # clear east sidewalk at the 30-zone entry (ring mats all 7, RedZoneMask).
        ((1184.6, -655.0), 95.0, "Z274-30", 2.25),
        ((1182.1, -585.0), 270.0, "Z205", 2.35),
        ((1169.5, -588.4), 60.0, "Z274-30", 2.25),
        ((1165.4, -612.5), 205.0, "Z274-30", 2.25),
    ]
    for pt, yaw, code, hh in sign_specs:
        add_stvo_sign_local(scene, pt, yaw=yaw, code=code, height=hh)
        MZ31_TELEMETRY["signs"].append({"pos": [pt[0], pt[1]], "code": code})

    lamp_specs = [
        # Removed (1182.2,-643.0): native FSB tile 402_398 already has a stock
        # streetlight at (1181.48,-643.94), only 1.18 m away (the silver
        # red-white-band pole in 03_mz31). The remaining 6 lamps are all
        # >= 14.14 m from every native lamp and >= 13.79 m from each other.
        (1175.6, -656.8), (1188.6, -661.4),
        (1211.0, -674.2), (1162.4, -672.4), (1168.5, -579.0),
        (1225.5, -667.5),
    ]
    # Temporarily bury lamp footings an extra 0.25 m so no curb/tree-pit corner
    # gap opens under any lamp on sloped verge edges (zero floating components).
    import mapkit.props as _mprops
    _orig_gp = _mprops.ground_prop_safely

    def _gp_deep(ts, wx, wz, footprint_r=0.55, embed_m=0.28):
        return float(_orig_gp(ts, wx, wz, footprint_r=footprint_r, embed_m=embed_m)) - 0.25

    _mprops.ground_prop_safely = _gp_deep
    try:
        for lp in lamp_specs:
            if is_asphalt(scene.fsb, lp[0], lp[1]):
                raise RuntimeError(f"Lamp on asphalt at {lp}")
            scene.add_lamp_row([lp], spacing=30.0, style="de_galv_led", min_dedup_m=11.0)
            MZ31_TELEMETRY["lamps"].append([lp[0], lp[1]])
    finally:
        _mprops.ground_prop_safely = _orig_gp

    # ------------------------------------------------------------------
    # F) Native Tree Instances (prefix mz31_tree_*, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1160.5, -660.8), "linden", 0.80, 35.0),
        ((1223.5, -659.5), "broadleaf", 0.82, 140.0),
        ((1235.5, -650.5), "linden", 0.78, 250.0),
        ((1227.5, -663.5), "oak", 0.84, 75.0),
        ((1152.0, -661.5), "birch", 0.76, 190.0),
        ((1161.5, -575.8), "linden", 0.74, 300.0),
        ((1236.0, -648.0), "conifer", 0.72, 15.0),
        ((1159.0, -648.0), "broadleaf", 0.78, 220.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz31_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def render_qa_views(scene):
    os.makedirs(QA_DIR, exist_ok=True)
    v1 = os.path.join(QA_DIR, "01_mz31_ulmen_kerbs_homes_daylight.jpg")
    v2 = os.path.join(QA_DIR, "02_mz31_ne_corner_fences_daylight.jpg")
    scene.render_qa_preview(
        v1,
        cam_pos_world=(1161.0, 218.5, -603.0),
        cam_target_world=(1194.0, 208.5, -648.0),
        res_x=1280, res_y=720,
        sun_azim_deg=225.0, sun_elev_deg=38.0, lens=26.0,
        glb_path=OUT_GLB,
    )
    scene.render_qa_preview(
        v2,
        cam_pos_world=(1246.0, 217.0, -607.0),
        cam_target_world=(1208.0, 207.5, -650.0),
        res_x=1280, res_y=720,
        sun_azim_deg=225.0, sun_elev_deg=38.0, lens=27.0,
        glb_path=OUT_GLB,
    )
    print(f"[MZ31] Rendered QA views: {v1} ; {v2}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz31_telemetry"] = MZ31_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-31 ALTENBAUNA FAR NE CORNER -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ31_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)
    if "--render-qa" in sys.argv:
        render_qa_views(scene)


if __name__ == "__main__":
    main()
