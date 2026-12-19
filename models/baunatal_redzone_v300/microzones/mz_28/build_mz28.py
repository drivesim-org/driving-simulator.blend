#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz28.py -- High-precision 1:1 Microzone MZ-28 (Altenbauna Far North Edge,
wx in [1035, 1230], wz in [-740, -680], center 51.258776, 9.417469).

Builds smooth rounded granite kerbs + warm-grey paver footpaths (anti-wave
majorized elevation profiles with fsb_kerb + 0.032 m clearance), flush cobble
driveways and connected paver walkways, sandstone retaining walls, dense organic
alpha-MASK hedges, 13 detailed Hessian homes/garages with recessed windows/doors/
garages, gutters, chimneys, balconies, verge streetlamps/StVO signs, and native
tree_instances (prefix mz28_tree_*). Strictly 0 baked 3D trees, 0 procedural
parked cars, 0 Cyrillic, <= 2.50 MiB.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_28/build_mz28.py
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

TILES = [(402, 398)]
ANCHOR_XZ = (1130.33, -685.17)
RADIUS = 165.0
BBOX = (1035.0, 1230.0, -740.0, -680.0)
CENTER_LAT = 51.258776
CENTER_LON = 9.417469

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz28_altenbauna_fnorth.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz28_manifest.json")

MZ28_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


# ==============================================================================
# 1. Anti-wave Curb + Footpath with strict fsb_kerb + 0.03 m clearance
# ==============================================================================

def _densify_xz(pts_xz, step=0.75):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 1e-4:
            continue
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _curv_metrics(s, y):
    s = np.asarray(s, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    ds = np.maximum(np.diff(s), 1e-4)
    d1 = np.diff(y) / ds
    d2 = 2.0 * np.diff(d1) / (ds[1:] + ds[:-1]) if len(d1) >= 2 else np.array([0.0])
    max_curv_fine = float(np.max(np.abs(d2))) if len(d2) else 0.0
    span = float(s[-1] - s[0])
    nbin = max(2, int(math.ceil(span / 1.0)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2))) if len(bd2) else 0.0
    max_step_1m = float(np.max(np.abs(np.diff(by)))) if len(by) > 1 else 0.0
    return max_curv_fine, max_curv_1m, max_step_1m


def _qp_majorant(s, lo, lam):
    """Minimal smooth majorant y >= lo minimizing 0.5*||y-lo||^2 + 0.5*lam*||D2 y||^2."""
    s = np.asarray(s, dtype=np.float64)
    lo = np.asarray(lo, dtype=np.float64)
    n = len(s)
    if n <= 2:
        return lo.copy()
    ds = np.maximum(np.diff(s), 1e-4)
    D = np.zeros((n - 2, n), dtype=np.float64)
    for i in range(n - 2):
        a = ds[i + 1]
        b = ds[i]
        D[i, i] = 2.0 / ((a + b) * b)
        D[i, i + 1] = -2.0 / (a * b)
        D[i, i + 2] = 2.0 / ((a + b) * a)
    DtD = D.T @ D
    A = np.eye(n) + float(lam) * DtD
    fixed = np.zeros(n, dtype=bool)
    y = np.linalg.solve(A, lo)
    for _ in range(300):
        viol = y < (lo - 1e-9)
        if viol.any():
            fixed |= viol
        grad = (y - lo) + float(lam) * (DtD @ y)
        rel = fixed & (grad < -1e-7)
        if rel.any():
            fixed[np.where(rel)[0][0]] = False
        if (not viol.any()) and (not rel.any()):
            break
        free = ~fixed
        if not free.any():
            return lo.copy()
        Aff = A[np.ix_(free, free)]
        rhs = lo[free] - (A[np.ix_(free, fixed)] @ lo[fixed] if fixed.any() else 0.0)
        y[free] = np.linalg.solve(Aff, rhs)
        y[fixed] = lo[fixed]
    return np.maximum(y, lo)


def _asph_dist_out(fsb, px, pz, ox, oz, max_d=2.4):
    """Signed clearance (m) outside GM_ASPHALT along outward unit vector (ox, oz)."""
    def inside(qx, qz):
        return is_asphalt(fsb, qx, qz)
    if inside(px, pz):
        return -0.02
    d = 0.0
    hit = False
    while d < max_d:
        d += 0.08
        if inside(px - ox * d, pz - oz * d):
            hit = True
            break
    if not hit:
        return max_d
    lo, hi = d - 0.08, d
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if inside(px - ox * mid, pz - oz * mid):
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def _asph_y_edge(fsb, px, pz, ox, oz):
    """Exact GM_ASPHALT elevation at the nearest road edge inward from (px, pz)."""
    for k in range(1, 16):
        d = 0.04 * k
        qx, qz = px - ox * d, pz - oz * d
        if is_asphalt(fsb, qx, qz):
            y = float(fsb.surface_y(qx, qz, mode="road"))
            hh = float(fsb.hgt_at(qx, qz))
            if abs(y - hh) > 1.5:
                y = hh
            return y
    return float(fsb.hgt_at(px, pz))


def _solve_bounded_smooth(s, raw, clear=0.030, cap=0.035, iters=30000):
    """Bounded curvature-minimizing QP profile (same formulation as MZ-24 K1/K24/K35)."""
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


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.10, curb_w=0.18, curb_h=0.13,
    paver="warm_grey_blockde", style="granite_de", kerb_clear=0.032, name="curb",
):
    """Build wave-free rounded grey-granite kerb + paver footpath hugging GM_ASPHALT edge."""
    p = np.array(_densify_xz(pts_xz, 0.65), dtype=np.float64)
    n = len(p)
    if n < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    def _normals(pp):
        nn = []
        m = len(pp)
        for i in range(m):
            i0 = max(0, i - 1)
            i1 = min(m - 1, i + 1)
            tx = float(pp[i1, 0] - pp[i0, 0])
            tz = float(pp[i1, 1] - pp[i0, 1])
            tl = math.hypot(tx, tz) or 1.0
            nn.append((-tz / tl, tx / tl, tx / tl, tz / tl))
        return nn

    # Snap curb inner face ~0.038 m outside live GM_ASPHALT (0.025..0.05 m rule)
    margin = 0.038
    for _outer in range(5):
        for _it in range(12):
            nrm = _normals(p)
            mx = 0.0
            for i in range(n):
                ox, oz = nrm[i][0] * sgn, nrm[i][1] * sgn
                cl = _asph_dist_out(scene.fsb, float(p[i, 0]), float(p[i, 1]), ox, oz)
                err = cl - margin
                if abs(err) > 0.0008:
                    p[i, 0] -= ox * err
                    p[i, 1] -= oz * err
                    mx = max(mx, abs(err))
            if mx < 0.0008:
                break
        nrm = _normals(p)
        changed = False
        for i in range(n - 1):
            a = p[i]
            b = p[i + 1]
            Lseg = math.hypot(float(b[0] - a[0]), float(b[1] - a[1]))
            nn = max(1, int(math.ceil(Lseg / 0.12)))
            worst = 9.0
            for k in range(nn + 1):
                t = k / float(nn)
                qx = float(a[0] + (b[0] - a[0]) * t)
                qz = float(a[1] + (b[1] - a[1]) * t)
                ox = nrm[i][0] * sgn * (1.0 - t) + nrm[i + 1][0] * sgn * t
                oz = nrm[i][1] * sgn * (1.0 - t) + nrm[i + 1][1] * sgn * t
                ll = math.hypot(ox, oz) or 1.0
                cl = _asph_dist_out(scene.fsb, qx, qz, ox / ll, oz / ll)
                if cl < worst:
                    worst = cl
            if worst < margin - 0.004:
                push = margin - worst
                p[i, 0] += nrm[i][0] * sgn * push * 0.85
                p[i, 1] += nrm[i][1] * sgn * push * 0.85
                p[i + 1, 0] += nrm[i + 1][0] * sgn * push * 0.85
                p[i + 1, 1] += nrm[i + 1][1] * sgn * push * 0.85
                changed = True
        if not changed:
            break

    normals = _normals(p)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])))])

    # Sample the exact GM_ASPHALT edge elevation via median inward probes (same
    # reference convention as MZ-24 / redzone_curb_smooth: kerb top = road_s + 0.118 m).
    def _exact_hits(wx, wz):
        cell = float(scene.fsb.cell_size)
        cx = int(math.floor(wx / cell)); cz = int(math.floor(wz / cell))
        out = {}
        for tid in scene.fsb.grid.get((cx, cz), ()):
            y = scene.fsb._bary_tri_y(scene.fsb.tris[tid], wx, wz)
            if y is not None:
                m = int(scene.fsb.tri_mats[tid])
                if m not in out or y > out[m]:
                    out[m] = float(y)
        return out
    def _road_base_median(wx, wz, nx, nz, sg):
        vals = []
        for din in (0.35, 0.60, 0.90, 1.30, 1.80, 2.40, 3.00):
            h = _exact_hits(wx - nx * sg * din, wz - nz * sg * din)
            if 0 in h:
                vals.append(h[0])
        if not vals:
            return float(scene.fsb.road_y_near(wx, wz, search_r=3.0))
        vals.sort()
        return float(vals[len(vals) // 2])
    road_raw = np.array([
        _road_base_median(float(p[i, 0]), float(p[i, 1]), normals[i][0], normals[i][1], sgn)
        for i in range(n)
    ], dtype=np.float64)
    best_y = None; best_metrics = None; road_s = None
    for sig in (1.0, 2.0, 3.0, 5.0):
        road_s = rcs._gaussian_smooth_arc(s, road_raw, sig)
        raw_fsb = road_s + 0.118
        y_try = _solve_bounded_smooth(s, raw_fsb, clear=0.030, cap=0.035)
        cf, c1, st1 = _curv_metrics(s, y_try)
        if best_metrics is None or max(cf, c1) < max(best_metrics[0], best_metrics[1]):
            best_y = y_try; best_metrics = (cf, c1, st1); road_best = road_s
        if cf <= 0.0140 and c1 <= 0.0140:
            best_y = y_try; best_metrics = (cf, c1, st1); road_best = road_s
            break
    y_top = best_y
    road_s = road_best
    raw_fsb = road_s + 0.118
    max_curv_fine, max_curv_1m, max_step_1m = best_metrics
    min_gap = float(np.min(y_top - raw_fsb))
    if max(max_curv_fine, max_curv_1m) > 0.015:
        raise AssertionError(f"Wavy curb {name}: curv_fine={max_curv_fine:.5f} curv1m={max_curv_1m:.5f}")
    if min_gap < 0.030:
        raise AssertionError(f"Curb {name} below fsb_kerb+0.03: {min_gap:.4f}")

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max(max_curv_fine, max_curv_1m),
        "max_curv_allowed": 0.015,
        "pts_xz": p,
        "y_road": y_top - float(curb_h),
        "y_top": y_top,
    })
    MZ28_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "lam": 1.0,
    })

    def emit_strip(pts_a, pts_b, mat_name):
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
            if e1x * e2y - e1y * e2x >= 0.0:
                pl, uv = (a0, a1, b1, b0), [(0, 0), (0, dl / scene.mesh.uv_meters),
                                            (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                                            (w_m / scene.mesh.uv_meters, 0)]
            else:
                pl, uv = (a0, b0, b1, a1), [(0, 0), (w_m / scene.mesh.uv_meters, 0),
                                            (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters),
                                            (0, dl / scene.mesh.uv_meters)]
            scene.mesh.add_face([scene.mesh.add_vert(*pt) for pt in pl], mat_name, uvs=uv, smooth=False)

    curb_out, sw_o1, sw_out, sw_bot, in_bot = [], [], [], [], []
    for i in range(n):
        wx, wz = float(p[i, 0]), float(p[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        ox_w, oz_w = wx + nxs * foot_w, wz + nzs * foot_w
        hgt_in = float(scene.fsb.hgt_at(wx, wz))
        hgt_out = float(scene.fsb.hgt_at(ox_w, oz_w))
        g_out = float(scene.fsb.surface_y(ox_w, oz_w, mode="max_ground"))
        if g_out > hgt_out + 1.25 or g_out < hgt_out - 2.0:
            g_out = hgt_out
        # Keep paver footpath top strictly >= local FSB sidewalk render plane (+0.012)
        yt_sw = max(yt - 0.004, g_out + 0.012)
        yb_in = min(float(road_raw[i]), hgt_in, float(raw_fsb[i])) - 0.26
        yb_out = min(float(road_raw[i]), g_out, hgt_out, yt_sw) - 0.26
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        sw_o1.append((wx + nxs * curb_w, yt - 0.010, wz + nzs * curb_w))
        sw_out.append((ox_w, yt_sw, oz_w))
        sw_bot.append((ox_w, yb_out, oz_w))
        in_bot.append((wx, yb_in, wz))
    curb_in = [(float(p[i, 0]), float(y_top[i]), float(p[i, 1])) for i in range(n)]

    emit_strip(curb_in, curb_out, style)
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
            qpts = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            qpts = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*pt) for pt in qpts], style, uvs=uvs, smooth=False)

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
            qpts = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            qpts = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*pt) for pt in qpts], paver, uvs=uvs, smooth=False)

    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        ox_w = -tx * sgn_t
        oz_w = -tz * sgn_t
        pts_w = [
            (curb_in[end_i][0], y_top[end_i], curb_in[end_i][2]),
            (curb_out[end_i][0], y_top[end_i], curb_out[end_i][2]),
            (sw_out[end_i][0], y_top[end_i] + 0.004, sw_out[end_i][2]),
            (curb_in[end_i][0], in_bot[end_i][1], curb_in[end_i][2]),
            (sw_out[end_i][0], sw_bot[end_i][1], sw_out[end_i][2]),
        ]
        cap_quads = [
            (pts_w[0], pts_w[1], (pts_w[1][0], pts_w[3][1], pts_w[1][2]), pts_w[3]),
            (pts_w[1], pts_w[2], (pts_w[2][0], pts_w[4][1], pts_w[2][2]), (pts_w[1][0], pts_w[3][1], pts_w[1][2])),
        ]
        for qw in cap_quads:
            ql = [scene.to_local(*pt) for pt in qw]
            e1 = (ql[1][0] - ql[0][0], ql[1][1] - ql[0][1], ql[1][2] - ql[0][2])
            e2 = (ql[3][0] - ql[0][0], ql[3][1] - ql[0][1], ql[3][2] - ql[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            qpts = ql if (fnx * ox_w + fny * oz_w >= 0.0) else [ql[0], ql[3], ql[2], ql[1]]
            scene.mesh.add_face([scene.mesh.add_vert(*pt) for pt in qpts], style,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)

    for i in range(n):
        nx, nz, _, _ = normals[i]
        cl_v = _asph_dist_out(scene.fsb, float(p[i, 0]), float(p[i, 1]), nx * sgn, nz * sgn)
        if cl_v < 0.020:
            raise AssertionError(f"Curb {name} inner vertex too close to asphalt at ({p[i,0]:.2f},{p[i,1]:.2f}): {cl_v:.3f}")
    return {
        "s": s, "pts_xz": p, "y_road": y_top - float(curb_h), "y_top": y_top,
        "curb_h": float(curb_h), "max_curv_achieved": max(max_curv_fine, max_curv_1m),
    }


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, crevice-free, buried skirt, collider)
# ==============================================================================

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

    # Sample telemetry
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
    MZ28_TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


# ==============================================================================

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
    MZ28_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_eave_gutters(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Add horizontal half-round-style gutter trough + brackets along eave overhang."""
    y_g = bld.eave_y - 0.18
    over = 0.40
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        # Horizontal trough: 3 thin faces (outer, bottom, inner) forming visible half-box
        _emit_face_box(scene, fr, 0.05, L - 0.05, y_g - 0.07, y_g, over - 0.07, over, mat)
        _emit_face_box(scene, fr, 0.05, L - 0.05, y_g, y_g + 0.065, over - 0.015, over, mat)
        # 4 downspout hopper brackets along length
        for frac in (0.12, 0.38, 0.62, 0.88):
            u = L * frac
            _emit_face_box(scene, fr, u - 0.035, u + 0.035, y_g - 0.10, y_g + 0.02, over - 0.09, over + 0.02, mat)
    MZ28_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "eave_gutters"})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.08, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Hessian front portal: protruding grey-granite surround, dark anthracite door leaf
    strictly IN FRONT of the wall plane (+0.03 m) with frosted-glass insert & stainless
    handle, grounded granite steps, and a rain canopy centered exactly on doorway centerline."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    half = 0.5 * float(width)
    u0, u1 = u_c - half, u_c + half

    # 1) Protruding +0.10 m deep grey granite portal surround (pilasters + lintel)
    p_out = 0.12  # projection outward from wall plane
    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.04, y1 + 0.20, -0.02, p_out, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, -0.02, p_out + 0.02, "granite_de")
    # Dark reveal backing plate flush against wall plane (no cream stucco inside portal)
    _emit_face_quad(scene, fr, u0 + 0.01, u1 - 0.01, y0 + 0.01, y1 - 0.01, 0.018, frame_mat)

    # 2) Dark anthracite entry door leaf IN FRONT of solid wall (+0.03..+0.055 m)
    leaf_d0, leaf_d1 = 0.025, 0.055
    lu0, lu1 = u0 + 0.07, u1 - 0.07
    ly0, ly1 = y0 + 0.035, y1 - 0.055
    # Outer dark door frame
    _emit_face_box(scene, fr, u0 + 0.015, lu0 + 0.012, y0 + 0.015, y1 - 0.015, 0.015, 0.075, frame_mat)
    _emit_face_box(scene, fr, lu1 - 0.012, u1 - 0.015, y0 + 0.015, y1 - 0.015, 0.015, 0.075, frame_mat)
    _emit_face_box(scene, fr, u0 + 0.015, u1 - 0.015, ly1 - 0.012, y1 - 0.015, 0.015, 0.075, frame_mat)
    # Door leaf panel (anthracite wood)
    _emit_face_box(scene, fr, lu0, lu1, ly0, ly1, leaf_d0, leaf_d1, door_mat)
    # Recessed vertical relief panels on leaf face (lower pair + upper pair around glass)
    panel_c = 0.5 * (lu0 + lu1)
    for pu0, pu1 in ((lu0 + 0.09, panel_c - 0.045), (panel_c + 0.045, lu1 - 0.09)):
        _emit_face_box(scene, fr, pu0, pu1, ly0 + 0.14, ly0 + 0.82, leaf_d1, leaf_d1 + 0.018, frame_mat)
    # Frosted-glass insert in upper-middle of leaf (vertical slit window)
    gl_w = 0.26
    gl_u0, gl_u1 = panel_c - gl_w * 0.5, panel_c + gl_w * 0.5
    gl_y0, gl_y1 = ly0 + 1.18, ly1 - 0.16
    _emit_face_box(scene, fr, gl_u0 - 0.035, gl_u1 + 0.035, gl_y0 - 0.035, gl_y1 + 0.035, leaf_d1, leaf_d1 + 0.024, frame_mat)
    _emit_face_box(scene, fr, gl_u0, gl_u1, gl_y0, gl_y1, leaf_d1, leaf_d1 + 0.012, "FrostedGlassDE")
    # Upper relief panels flanking glass
    for pu0, pu1 in ((lu0 + 0.09, gl_u0 - 0.05), (gl_u1 + 0.05, lu1 - 0.09)):
        if pu1 - pu0 > 0.11:
            _emit_face_box(scene, fr, pu0, pu1, ly0 + 0.95, ly0 + 1.38, leaf_d1, leaf_d1 + 0.015, frame_mat)
    # Stainless vertical pull handle + stand-off bosses
    h_u = lu1 - 0.14
    _emit_face_box(scene, fr, h_u - 0.022, h_u + 0.022, y0 + 0.88, y0 + 1.32, leaf_d1 + 0.015, leaf_d1 + 0.085, "GalvSteelDE")
    for hy in (y0 + 0.96, y0 + 1.24):
        _emit_face_box(scene, fr, h_u - 0.018, h_u + 0.018, hy - 0.02, hy + 0.02, leaf_d1, leaf_d1 + 0.04, "GalvSteelDE")
    # Threshold plate
    _emit_face_box(scene, fr, u0 - 0.06, u1 + 0.06, y0 - 0.045, y0 + 0.035, -0.02, 0.18, "granite_de")

    # 3) Grounded grey-granite entry steps stepping down to actual front ground
    import math as _m
    ox_n, oz_n = fr["nx"], fr["nz"]
    p_mid = _face_pt(fr, u_c, y0, 0.55)
    g_front = sample_ground_y(scene.fsb, p_mid[0], p_mid[2])
    drop = max(0.10, y0 - g_front)
    n_steps = max(2, min(5, int(_m.ceil(drop / 0.165))))
    rise = drop / float(n_steps + 1)
    for k in range(n_steps):
        dz0 = 0.06 + 0.30 * k
        dz1 = dz0 + 0.32
        top_y = y0 - rise * (k + 1)
        ext = 0.10 + 0.07 * k
        p_edge = _face_pt(fr, u_c, top_y, dz1)
        g_edge = sample_ground_y(scene.fsb, p_edge[0], p_edge[2])
        bot_y = min(float(bld.ground_y_min), g_edge, g_front) - 0.30
        _emit_face_box(scene, fr, u0 - ext, u1 + ext, bot_y, top_y, dz0, dz1, "granite_de")

    # 4) Flat zinc rain canopy strictly symmetric around door centerline dx == 0
    if with_canopy:
        c_half = half + 0.28
        _emit_face_box(scene, fr, u_c - c_half, u_c + c_half, y1 + 0.22, y1 + 0.30, -0.02, 1.04, "roof_metal_de")
        # Front drip edge
        _emit_face_box(scene, fr, u_c - c_half, u_c + c_half, y1 + 0.17, y1 + 0.30, 0.97, 1.05, "roof_metal_de")
        for sgn_b in (-1.0, 1.0):
            bu = u_c + sgn_b * (half + 0.20)
            _emit_face_box(scene, fr, bu - 0.032, bu + 0.032, y1 - 0.14, y1 + 0.24, 0.04, 0.86, frame_mat)
            # Diagonal-style brace under bracket
            _emit_face_box(scene, fr, bu - 0.025, bu + 0.025, y1 - 0.40, y1 - 0.12, 0.03, 0.14, frame_mat)
    MZ28_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "recessed_door", "face": face,
        "u": round(u_c, 2), "dx": 0.0, "leaf_out_m": leaf_d1,
    })


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) in front of wall plane with concrete surround."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    y_embed = float(getattr(bld, "ground_y_min", y0 - 0.6)) - 0.35
    y_jamb_bot = min(y0 - 0.05, y_embed)
    # Protruding concrete surround (buried deeply below local terrain)
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y_jamb_bot, y1 + 0.14, -0.02, 0.11, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.13, "concrete_conc")
    # Ribbed steel door panel at +0.025 m in front of wall face
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, 0.022, "GarageDoorSteelDE")
    # 4 horizontal steel section ribs
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, 0.022, 0.050, "GalvSteelDE")
    # Vertical door stiles weld ribs to panel + grounded surround
    for st_u0, st_u1 in ((u0 + 0.035, u0 + 0.10), (u1 - 0.10, u1 - 0.035)):
        _emit_face_box(scene, fr, st_u0, st_u1, y_jamb_bot, y1 - 0.02, 0.018, 0.050, "GalvSteelDE")
    MZ28_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


# ==============================================================================
# 4b. Compact Architectural Helpers (geometry budget <= 2.5 MiB)
#     Monkey-patches mapkit.architecture internals for THIS process only so
#     walls are properly cut around real recessed openings without box bloat.
# ==============================================================================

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
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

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


def add_compact_hedge(scene, pts_xz, height=1.15, width=0.80, seed=42, spacing=0.95):
    """Compact trimmed hedge: 4 alpha-MASK leaf card layers per station
    (2 sides + 1 perpendicular cross + 1 crown), zero opaque cores, all card bottoms
    buried 0.35 m below the lowest local ground (no floating cards)."""
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    spacing = min(float(spacing), 0.60)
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
            if is_asphalt(scene.fsb, wx, wz):
                raise RuntimeError(f"Hedge on asphalt ({wx:.2f},{wz:.2f})")
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = gy
            for ox in (-0.75, -0.375, 0.0, 0.375, 0.75):
                for oz in (-0.75, -0.375, 0.0, 0.375, 0.75):
                    gmin = min(gmin, float(sample_ground_y(scene.fsb, wx + ox, wz + oz)))
            samples.append((wx, wz, gy, gmin))
    if len(samples) < 2:
        return
    n_s = len(samples)

    def add_vertical_card(px, y_bot, y_top, pz, dir_local, half_u, mat_c):
        py_c = 0.5 * (y_bot + y_top)
        hv = 0.5 * (y_top - y_bot)
        scene.add_foliage_card(scene.to_local(px, py_c, pz),
                               (dir_local[0], dir_local[1], 0.0), (0.0, 0.0, 1.0),
                               half_u, hv, mat_name=mat_c)

    half_u_side = max(0.42, 0.62 * spacing)
    for idx, (wx, wz, gy, gmin) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        tan_l = (ux, -uz)
        nor_l = (nx, -nz)
        y_bot = gmin - 0.35
        y_top = gy + height + 0.03
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.86 + rng.uniform(-0.015, 0.02))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            ang = rng.uniform(-0.14, 0.14)
            ca, sa = math.cos(ang), math.sin(ang)
            dir_l = (tan_l[0] * ca - tan_l[1] * sa, tan_l[0] * sa + tan_l[1] * ca)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 2 == 0) else "BotanicalLeafDarkDE"
            add_vertical_card(px, y_bot, y_top, pz, dir_l, half_u_side, mat_c)
        px = wx + nx * rng.uniform(-0.02, 0.02)
        pz = wz + nz * rng.uniform(-0.02, 0.02)
        ang = rng.uniform(-0.12, 0.12)
        ca, sa = math.cos(ang), math.sin(ang)
        dir_l = (nor_l[0] * ca - nor_l[1] * sa, nor_l[0] * sa + nor_l[1] * ca)
        add_vertical_card(px, y_bot, y_top, pz, dir_l,
                          max(0.32, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
        dg = (tan_l[0] + nor_l[0], tan_l[1] + nor_l[1])
        dl = math.hypot(dg[0], dg[1]) or 1.0
        add_vertical_card(px, y_bot, y_top + 0.02, pz, (dg[0] / dl, dg[1] / dl),
                          max(0.30, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy, gmin = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        ex = wx + ux * sgn * 0.06
        ez = wz + uz * sgn * 0.06
        add_vertical_card(ex, gmin - 0.35, gy + height + 0.03, ez, (nx, -nz),
                          max(0.32, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE")


# ==============================================================================
# 5. Native Tree Registration with mz28_tree_* Prefix
# ==============================================================================

def add_mz28_tree(scene, idx, pos_xz, species="linden", scale=0.75, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz28_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. Build Full MZ-28 Scene
# ==============================================================================

def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz28_altenbauna_fnorth",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    # Frosted glass insert for entry door leaves
    scene.mat_bank.register_solid_mat("FrostedGlassDE", (0.56, 0.64, 0.68), roughness=0.28, metallic=0.02, spec=0.45)
    # Warm-grey German paver PBR derived from rectangular paving (~#87827A)
    # Cool medium grey granite kerb/portal stone (#8A8A88) derived from stock granite_de:
    # granite_tile_02 mean RGB (98.0, 79.3, 65.3) * tint -> (138, 138, 136) neutral grey.
    scene.mat_bank._tex_specs["granite_de"]["tint"] = (1.408, 1.740, 2.083)
    scene.mat_bank._tex_specs["granite_de"]["roughness"] = 0.80
    scene.mat_bank._tex_specs["granite_de"]["metallic"] = 0.02
    scene.mat_bank._tex_specs["granite_de"]["nor_strength"] = 0.68
    scene.mat_bank._tex_specs["warm_grey_blockde"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }
    print(f"  [mz28] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ------------------------------------------------------------------
    # A) Wave-free rounded granite kerbs & warm-grey paver footpaths
    # ------------------------------------------------------------------
    add_smooth_curb_and_footpath(
        scene,
        [(1171.00, -680.55), (1174.56, -681.27), (1178.12, -681.99), (1181.68, -682.70),
         (1185.24, -683.42), (1188.80, -684.14), (1192.36, -684.86), (1195.40, -685.72)],
        side=-1, foot_w=1.68, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_NE_north",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1211.9, -681.9), (1214.8, -682.75), (1216.6, -683.75)],
        side=-1, foot_w=1.68, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_NE_corner",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1080.76, -694.50), (1084.36, -696.02), (1087.96, -697.54), (1091.64, -699.08),
         (1093.86, -699.72), (1094.98, -699.88), (1101.00, -700.32), (1107.00, -700.76),
         (1108.78, -700.74), (1112.20, -700.42), (1113.30, -700.26)],
        side=-1, foot_w=1.68, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_CENT_north",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1079.04, -688.06), (1082.60, -689.56), (1086.22, -691.08), (1089.84, -692.58),
         (1093.38, -694.06), (1095.64, -694.60), (1101.56, -695.04), (1107.48, -695.48),
         (1111.94, -695.18), (1112.80, -695.04)],
        side=+1, foot_w=1.68, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_CENT_south",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1112.40, -680.60), (1112.50, -682.20), (1113.00, -683.80), (1113.90, -685.40),
         (1114.80, -687.00), (1115.20, -688.80), (1115.30, -690.60), (1114.90, -692.20)],
        side=-1, foot_w=0.80, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_273875_W",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1118.30, -680.90), (1118.60, -682.40), (1119.20, -684.00), (1120.10, -685.60)],
        side=+1, foot_w=1.68, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_273875_E",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1122.30, -700.95), (1123.75, -703.05), (1125.15, -705.05)],
        side=-1, foot_w=0.70, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_273876_NW",
    )
    add_smooth_curb_and_footpath(
        scene,
        [(1054.30, -684.85), (1056.00, -685.07), (1061.45, -686.45), (1066.90, -687.83)],
        side=-1, foot_w=1.68, curb_w=0.18, curb_h=0.13, paver="warm_grey_blockde",
        style="granite_de", name="K_SW_road",
    )

    # ------------------------------------------------------------------
    # B) Flush cobble driveways & connected paver walkways (<= +0.022 m)
    # ------------------------------------------------------------------
    FLATS = [
        ("Walk_ne_EW", 1158.5, 1190.5, -686.18, -685.28, "warm_grey_blockde"),
        ("Walk_ne1_door", 1163.5, 1164.9, -686.37, -685.9, "warm_grey_blockde"),
        ("Walk_ne2_door", 1179.0, 1180.4, -686.37, -685.9, "warm_grey_blockde"),
        ("Walk_ne3_door", 1195.3, 1196.7, -687.3, -686.45, "warm_grey_blockde"),
        ("Walk_ne4", 1158.2, 1159.6, -693.75, -692.8, "warm_grey_blockde"),
        ("Walk_ne4b", 1158.2, 1159.6, -692.8, -691.6, "warm_grey_blockde"),
        ("Walk_cw1", 1085.1, 1086.5, -702.37, -701.5, "warm_grey_blockde"),
        ("Walk_cw2", 1094.6, 1096.0, -702.37, -701.5, "warm_grey_blockde"),
        ("Walk_ce1", 1106.4, 1107.8, -702.27, -701.45, "warm_grey_blockde"),
        ("Walk_ce2", 1115.6, 1117.0, -702.27, -701.45, "warm_grey_blockde"),
        ("Walk_nc1", 1090.1, 1091.5, -689.70, -688.85, "warm_grey_blockde"),
        ("Walk_nc2", 1108.3, 1109.7, -686.85, -686.12, "warm_grey_blockde"),
        ("Walk_sw", 1053.6, 1055.0, -687.50, -685.6, "warm_grey_blockde"),
        ("Apr_nc1_front", 1085.4, 1096.0, -689.6, -688.85, "cobble_cool_de"),
        ("Apr_nc2_front", 1104.6, 1109.8, -686.85, -686.12, "cobble_cool_de"),
        ("Apr_sw_front", 1050.4, 1057.8, -687.50, -686.65, "cobble_cool_de"),
        ("Apr_cw1b", 1082.2, 1089.4, -701.25, -698.9, "cobble_cool_de"),
        ("Apr_ce2b", 1116.6, 1119.8, -701.20, -698.9, "cobble_cool_de"),
        ("Apr_ne_left", 1185.0, 1187.4, -686.30, -684.6, "cobble_cool_de"),
        ("Apr_ne3", 1192.4, 1199.8, -687.30, -686.45, "cobble_cool_de"),
        ("Apr_G5", 1122.4, 1125.8, -687.52, -686.5, "cobble_cool_de"),
        ("Apr_G6_S1", 1135.4, 1138.4, -702.90, -702.1, "cobble_cool_de"),
        ("Apr_G6_E1", 1139.2, 1140.8, -707.40, -704.4, "cobble_cool_de"),
        ("Apr_ne4_S", 1158.5, 1163.5, -693.75, -692.9, "cobble_cool_de"),
    ]
    for nm, xa, xb, za, zb, mat in FLATS:
        add_flush_cobble_apron(scene, (xa, xb, za, zb), mat=mat, grid_step=1.6, name=nm)

    # ------------------------------------------------------------------
    # C) Sandstone Retaining Walls with granite coping
    # ------------------------------------------------------------------
    add_retaining_wall(
        scene, [(1158.6, -692.95), (1186.0, -692.95)], thickness=0.34, top_offset=0.25,
        min_height=0.85, mat="stone_wall_de", cap_mat="granite_de", name="wall_ne_back",
    )
    add_retaining_wall(
        scene, [(1172.0, -691.9), (1172.0, -687.3)], thickness=0.28, top_offset=0.22,
        min_height=0.70, mat="stone_wall_de", cap_mat="granite_de", name="wall_ne_div",
    )
    add_retaining_wall(
        scene, [(1098.3, -687.85), (1105.7, -687.85)], thickness=0.36, top_offset=0.24,
        min_height=0.75, mat="stone_wall_de", cap_mat="granite_de", name="wall_nc_terr",
    )
    add_retaining_wall(
        scene, [(1090.8, -706.0), (1090.8, -703.4)], thickness=0.30, top_offset=0.20,
        min_height=0.62, mat="stone_wall_de", cap_mat="granite_de", name="wall_cw_div",
    )
    add_retaining_wall(
        scene, [(1157.4, -696.55), (1165.0, -696.55)], thickness=0.30, top_offset=0.22,
        min_height=0.68, mat="stone_wall_de", cap_mat="granite_de", name="wall_ne4_back",
    )

    # ------------------------------------------------------------------
    # D) 13 Detailed Hessian Homes / Garages
    # ------------------------------------------------------------------
    def _ground_clear_plinth(x0, x1, z0, z1, base_plinth_h):
        """Raise plinth_h so the plinth top clears the highest rendered FSB ground
        across the footprint (prevents slopes burying doors/garage bays)."""
        cx_g, cz_g = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        gmin_e = float(footprint_min_ground_y(scene.fsb, cx_g, cz_g, footprint_r=1.0))
        gsamp = [(cx_g, cz_g), (x0, z0), (x1, z0), (x1, z1), (x0, z1),
                 (cx_g, z0), (cx_g, z1), (x0, cz_g), (x1, cz_g)]
        for px, pz in gsamp:
            gmin_e = min(gmin_e, float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8)))
        gmax_e = max(float(sample_ground_y(scene.fsb, px, pz)) for px, pz in gsamp)
        return max(float(base_plinth_h), round(gmax_e + 0.12 - gmin_e, 2))

    def make_windowed_house(
        name, x0, x1, z0, z1, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_u, chim_xy, gutter_faces=("S", "N"), stair_face=None, stair_u=None,
        stair_top="semicircular_arch", balcony_face=None, balcony_bays=(1,), balcony_floors=(1,),
        garage_face=None, garage_u=None, curtain_face=None, door_canopy=True,
    ):
        plinth_h = _ground_clear_plinth(x0, x1, z0, z1, plinth_h)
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
                nb = 2 if fn in ("N", "E", "W") else min(2, side_bays)
                bld.add_window_grid(fn, floors=list(range(floors)), bays=nb, style="casement_de", recess=0.10)
        if stair_face is not None:
            fr_s = bld._resolve_face(stair_face)
            su = fr_s["L"] * 0.5 if stair_u is None else stair_u
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.10, top=stair_top, grid=(3, 8))
        if balcony_face is not None:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=1.02, style="metal_picket", parapet_h=1.0, flowers="normal",
            )
        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=garage_u if garage_u is not None else bld.faces[garage_face]["L"] * 0.5)
        add_recessed_entry_door(scene, bld, front_face, center_u=door_u, with_canopy=door_canopy)
        add_compact_gutter(scene, bld, faces=gutter_faces)
        if chim_xy is not None and roof in ("gable", "hip"):
            add_chimney(scene, bld, chim_xy[0], chim_xy[1])
        return bld

    def make_garage(name, x0, x1, z0, z1, floor_h=2.55, plinth_h=0.18,
                    wall_mat="plaster_grey_de", garage_face="S", garage_u=None,
                    win_count=(1, 1, 1)):
        plinth_h = _ground_clear_plinth(x0, x1, z0, z1, plinth_h)
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bld = scene.add_building(
            fp, floors=1, floor_h=floor_h, roof="flat", roof_mat="roof_clay_de",
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        fr_g = bld._resolve_face(garage_face)
        gu = fr_g["L"] * 0.5 if garage_u is None else garage_u
        add_recessed_garage_door(scene, bld, garage_face, center_u=gu, width=min(2.35, fr_g["L"] * 0.60), height=2.05)
        wi = 0
        for fn in ("S", "N", "E", "W"):
            if fn == garage_face:
                continue
            nb = int(win_count[min(wi, len(win_count) - 1)])
            wi += 1
            if nb >= 1:
                bld.add_window_grid(fn, floors=[0], bays=min(nb, max(1, int(bld.faces[fn]["L"] / 1.8))), style="casement_de", recess=0.10)
        add_compact_gutter(scene, bld, faces=("S", "N"))
        return bld

    # NE Birkenallee row
    make_windowed_house(
        "altenbauna_fnorth_ne1_wohnhaus", 1158.2, 1170.2, -690.8, -686.4,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.85, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=6.0, chim_xy=(1164.0, -688.6), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,),
    )
    make_windowed_house(
        "altenbauna_fnorth_ne2_buergerhaus", 1173.8, 1185.6, -691.8, -686.4,
        floors=2, floor_h=2.95, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.72, front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.9, chim_xy=(1179.8, -689.2), gutter_faces=("S", "N"),
    )
    make_garage(
        "altenbauna_fnorth_ne3_garage", 1191.8, 1200.6, -690.1, -687.4,
        floor_h=2.62, plinth_h=0.18, wall_mat="plaster_grey_de",
        garage_face="S", garage_u=4.4, win_count=(2, 1, 1),
    )
    make_windowed_house(
        "altenbauna_fnorth_ne4_kurzwohnhaus", 1157.4, 1164.8, -696.0, -693.8,
        floors=2, floor_h=2.80, roof="gable", roof_mat="roof_clay_de", wall_mat="brick_red_de",
        plinth_h=0.90, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=1,
        door_u=3.7, chim_xy=(1161.2, -694.9), gutter_faces=("S", "N"),
    )

    # Central row (facing south to central residential lane)
    make_windowed_house(
        "altenbauna_fnorth_cw1_stadthaus", 1081.6, 1090.0, -706.9, -702.4,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_warm_de",
        plinth_h=0.80, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.2, chim_xy=(1085.8, -704.6), gutter_faces=("S", "N"),
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,),
    )
    make_windowed_house(
        "altenbauna_fnorth_cw2_doppelhaus", 1092.2, 1098.8, -706.7, -702.4,
        floors=2, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.75, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=3.3, chim_xy=(1095.5, -704.5), gutter_faces=("S", "N"),
    )
    make_windowed_house(
        "altenbauna_fnorth_ce1_mehrfamilienhaus", 1103.0, 1111.2, -706.6, -702.3,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_grey_de",
        plinth_h=0.62, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.1, chim_xy=(1107.2, -704.4), gutter_faces=("S", "N"),
        curtain_face="E",
    )
    make_windowed_house(
        "altenbauna_fnorth_ce2_reihenhaus", 1112.2, 1120.2, -706.6, -702.3,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.65, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.0, chim_xy=(1116.2, -704.4), gutter_faces=("S", "N"),
    )

    # North-central row (facing north toward the diagonal upper lane)
    make_windowed_house(
        "altenbauna_fnorth_nc1_bergvilla", 1084.8, 1096.5, -688.8, -682.8,
        floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.75, front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_u=5.85, chim_xy=(1090.6, -685.6), gutter_faces=("N", "S"),
        stair_face="E", stair_u=3.0, stair_top="semicircular_arch",
    )
    make_windowed_house(
        "altenbauna_fnorth_nc2_eckhaus", 1105.8, 1112.2, -685.8, -682.2,
        floors=2, floor_h=2.80, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_warm_de",
        plinth_h=0.85, front_face="N", front_bays_upper=2, front_bays_ground=2, side_bays=1,
        door_u=3.2, chim_xy=(1109.0, -684.0), gutter_faces=("N", "S"),
    )

    # South-west garden house + small garages
    make_windowed_house(
        "altenbauna_fnorth_sw_gartenhaus", 1049.8, 1058.4, -691.2, -687.6,
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de",
        plinth_h=0.55, front_face="S", front_bays_upper=2, front_bays_ground=2, side_bays=2,
        door_u=4.3, chim_xy=(1054.1, -689.4), gutter_faces=("S", "N"),
    )
    make_garage(
        "altenbauna_fnorth_g5_garage", 1122.2, 1126.2, -689.4, -687.6,
        floor_h=2.35, plinth_h=0.15, wall_mat="plaster_grey_de",
        garage_face="S", garage_u=2.0, win_count=(1, 0, 0),
    )
    make_garage(
        "altenbauna_fnorth_g6_garage", 1134.8, 1138.8, -707.8, -703.0,
        floor_h=2.50, plinth_h=0.24, wall_mat="plaster_grey_de",
        garage_face="N", garage_u=2.4, win_count=(1, 1, 0),
    )

    # ------------------------------------------------------------------
    # E) Dense Continuous Organic Alpha-MASK Hedges
    # ------------------------------------------------------------------
    add_compact_hedge(scene, [(1100.6, -705.9), (1100.6, -702.95)], height=1.10, width=0.68, seed=281, spacing=0.88)
    add_compact_hedge(scene, [(1097.6, -687.0), (1097.6, -683.3)], height=1.05, width=0.62, seed=282, spacing=0.88)
    add_compact_hedge(scene, [(1189.0, -691.2), (1189.0, -687.5)], height=1.15, width=0.64, seed=283, spacing=0.88)
    add_compact_hedge(scene, [(1049.9, -692.2), (1058.3, -692.2)], height=1.00, width=0.58, seed=284, spacing=0.88)
    add_compact_hedge(scene, [(1156.2, -691.7), (1156.2, -687.5)], height=1.08, width=0.60, seed=285, spacing=0.88)

    # ------------------------------------------------------------------
    # F) Verge Streetlamps and StVO Signs (carriageway verges only)
    # ------------------------------------------------------------------
    scene.add_lamp_row([(1100.3, -700.5)], spacing=15.0, style="de_galv_led", min_dedup_m=11.0)
    scene.add_lamp_row([(1180.5, -684.6)], spacing=15.0, style="de_galv_led", min_dedup_m=11.0)
    scene.add_lamp_row([(1084.6, -696.4)], spacing=15.0, style="de_galv_led", min_dedup_m=11.0)
    scene.add_stvo_sign((1182.2, -683.2), yaw=180.0, code="Z205", height=2.30)
    scene.add_stvo_sign((1094.0, -700.9), yaw=0.0, code="Z350", height=2.28)
    scene.add_stvo_sign((1114.2, -692.1), yaw=90.0, code="Z283", height=2.28)

    # ------------------------------------------------------------------
    # G) Native Tree Instances (mz28_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1155.9, -689.8), "linden", 0.78, 25.0),
        ((1202.8, -690.4), "oak", 0.85, 115.0),
        ((1068.5, -701.8), "linden", 0.80, 210.0),
        ((1094.5, -691.2), "birch", 0.82, 310.0),
        ((1062.0, -688.4), "oak", 0.84, 65.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz28_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz28_telemetry"] = MZ28_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-28 ALTENBAUNA FAR NORTH EDGE -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ28_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
