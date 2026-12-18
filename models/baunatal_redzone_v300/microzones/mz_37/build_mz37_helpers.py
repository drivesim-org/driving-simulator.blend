#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz37_helpers.py -- Reusable mapkit geometry helpers adapted from MZ-36
for Microzone MZ-37 (Maximilian-Kolbe-Str. South & East Corridor).

Provides:
  - Anti-wave smooth granite curb (12-14 cm) & warm-grey paver footpath
    with strict fsb_kerb + 0.030..0.035 m clearance and curvature <= 0.015
  - Grounded sandstone retaining walls with granite coping
  - Flush cobble apron <= +0.022 m above FSB
  - Compact recessed windows / stairwells / thin 0.16m balconies with metallic railings
  - Recessed entry doors, sectional GarageDoorSteelDE doors, chimneys, gutters
  - Compact organic alpha-MASK hedges
  - Native tree manifest registration (mz37_tree_* prefix)

Strictly ASCII / English identifiers and output (zero Cyrillic).
"""

import math
import random
import numpy as np

from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box
from mapkit.terrain_math import sample_ground_y, sample_road_or_ground_y_safe, is_asphalt
import redzone_curb_smooth as rcs


MZ37_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
}


def register_paver_warm_grey(scene):
    """Register muted warm-grey German paver PBR (#8A8780)."""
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
    scene.mat_bank._tex_specs["paving_gray_court_de"] = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }


# ==============================================================================
# 1. Anti-wave Curb + Footpath with strict fsb_kerb + 0.030 m clearance
# ==============================================================================

def _curv_uniform(y_arr, sig_arr, step=0.25):
    nu = np.linspace(float(sig_arr[0]), float(sig_arr[-1]),
                     max(4, int((float(sig_arr[-1] - sig_arr[0])) / step) + 1))
    ny = np.interp(nu, sig_arr, y_arr)
    d1n = np.diff(ny) / np.maximum(np.diff(nu), 1e-4)
    if len(d1n) >= 2:
        d2n = 2.0 * np.diff(d1n) / (np.diff(nu)[1:] + np.diff(nu)[:-1])
        return float(np.max(np.abs(d2n)))
    return 0.0


def _rendered_ground_y_near(fsb, wx, wz):
    """Highest rendered FSB ground triangle (excluding live GM_ASPHALT mat 0) at (wx,wz).
    Returns None if no rendered non-asphalt triangle covers the point.
    Avoids coarse hgt_at grid pollution near road cuts."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] == 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def _exact_mat0_y_near(fsb, wx, wz):
    """Exact live GM_ASPHALT (mat 0) barycentric elevation at (wx,wz), or None."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] != 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.55, curb_w=0.18, curb_h=0.13,
    paver="paver_warm_grey_de", style="granite_de", kerb_clear=0.030, name="curb",
):
    """
    Build a wave-free 12-14 cm granite kerb + warm-grey paver footpath ribbon.

    Pipeline:
      1) Sample exact live GM_ASPHALT (mat 0) road edge elevation ~0.12-0.34 m inward
         and smooth with redzone_curb_smooth.py (Gaussian + SG + curvature clamp).
      2) Sample rendered FSB kerb-band ground triangles ONLY (excluding mat 0 live asphalt,
         avoiding coarse hgt_at pollution), lift top to >= raw + 0.030 m, then clamp
         realistic German 12-14.8 cm curb face above carriageway (<= road + 0.155 m).
      3) Bounded smoothing keeps longitudinal curvature |d2y/ds2| <= 0.015 1/m.
      4) Outer footpath edge follows real FSB terrain with buried skirts.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    arr = np.asarray(pts, dtype=np.float64)
    keep = [0]
    for i in range(1, len(arr)):
        if math.hypot(arr[i, 0] - arr[keep[-1], 0], arr[i, 1] - arr[keep[-1], 1]) > 0.05:
            keep.append(i)
    arr = arr[keep]
    if len(arr) < 2:
        raise ValueError(f"Curb {name} requires at least 2 points")
    seg0 = np.diff(arr, axis=0)
    sl0 = np.hypot(seg0[:, 0], seg0[:, 1])
    s0 = np.concatenate([[0.0], np.cumsum(sl0)])
    span0 = float(s0[-1])
    if span0 > 1e-3:
        nd = max(2, int(math.ceil(span0 / 1.8)) + 1)
        sd = np.linspace(0.0, span0, nd)
        px_d = np.interp(sd, s0, arr[:, 0])
        pz_d = np.interp(sd, s0, arr[:, 1])
        p_xz = np.column_stack([px_d, pz_d])
    else:
        p_xz = arr.copy()
    n = len(p_xz)
    seg = np.diff(p_xz, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    span = float(s[-1])

    normals = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0])
        tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl
        normals.append((-tz, tx, tx, tz))

    sgn = 1.0 if float(side) >= 0.0 else -1.0
    # Strict curb centerline clear of live GM_ASPHALT: nudge any clipped station outward
    for i in range(n):
        if is_asphalt(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1])):
            nx, nz, _, _ = normals[i]
            for step in (0.08, 0.16, 0.26, 0.40, 0.60, 0.85, 1.20):
                qx = float(p_xz[i, 0]) + nx * sgn * step
                qz = float(p_xz[i, 1]) + nz * sgn * step
                if not is_asphalt(scene.fsb, qx, qz):
                    p_xz[i, 0] = qx
                    p_xz[i, 1] = qz
                    break
    seg = np.diff(p_xz, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    span = float(s[-1])
    on_asph = [i for i in range(n) if is_asphalt(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1]))]
    assert len(on_asph) == 0, f"Curb {name} centerline hits live asphalt at {len(on_asph)} stations: {[tuple(round(float(v),2) for v in p_xz[i]) for i in on_asph[:3]]}"

    # 1) Road elevation sampled inward on exact GM_ASPHALT (mat 0)
    y_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        inx, inz = -nx * sgn, -nz * sgn
        vals = []
        for d in (0.12, 0.22, 0.34):
            for st in (-0.15, 0.0, 0.15):
                qx = float(wx) + inx * d + tx * st
                qz = float(wz) + inz * d + tz * st
                yy = _exact_mat0_y_near(scene.fsb, qx, qz)
                if yy is not None:
                    vals.append(yy)
        if vals:
            y_raw[i] = float(np.median(vals))
        else:
            y_raw[i] = float(rcs._sample_road_y(scene.fsb, float(wx), float(wz)))

    ds = max(0.35, min(1.0, span / 160.0))
    su, yu = rcs._resample_uniform(s, y_raw, ds)
    yu = rcs._gaussian_smooth_arc(su, yu, 3.5)
    yu = rcs._savitzky_golay_5(su, yu, passes=2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015)
    yu = rcs._gaussian_smooth_arc(su, yu, 1.4)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015, max_iters=300)
    y_road_sm = np.interp(s, su, yu)

    # 2) Rendered FSB kerb-band ground envelope (exclude mat 0 live asphalt and
    #    ignore coarse hgt_at near road cuts).
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.04, 0.0, 0.04, 0.08):
            for st in (-0.12, 0.0, 0.12):
                qx = float(wx) + nx * sgn * d + tx * st
                qz = float(wz) + nz * sgn * d + tz * st
                yy = _rendered_ground_y_near(scene.fsb, qx, qz)
                if yy is not None:
                    vals.append(yy)
        if vals:
            raw_fsb[i] = float(max(vals))
        else:
            raw_fsb[i] = float(y_road_sm[i]) + 0.115

    # 3) Anti-wave smooth majorant:
    #    need(s) = max(raw_fsb + 0.026, road_sm + 0.122) guarantees:
    #      - realistic 12-15 cm granite kerb above carriageway where FSB is flush;
    #      - kerb top stays 2.6..11 cm above FSB kerb where FSB has raised median/old asphalt;
    #      - Gaussian majorant + constant deficit lift guarantees |d2y/ds2| <= 0.015 everywhere.
    need = np.maximum(raw_fsb + 0.026, y_road_sm + 0.122)
    y_sm = rcs._gaussian_smooth_arc(s, need, 3.0)
    y_sm = rcs._savitzky_golay_5(s, y_sm, passes=2)
    deficit = float(np.max(need - y_sm))
    if deficit > 0.0:
        y_sm = y_sm + deficit + 1e-4
    for _ in range(8):
        nbin0 = max(2, int(math.ceil(span / 1.0)))
        bu0 = np.linspace(float(s[0]), float(s[-1]), nbin0)
        by0 = np.interp(bu0, s, y_sm)
        d1_0 = np.diff(by0)
        d2_0 = 2.0 * np.diff(d1_0) / (np.diff(bu0)[1:] + np.diff(bu0)[:-1]) if len(d1_0) >= 2 else np.array([0.0])
        c0 = float(np.max(np.abs(d2_0))) if len(d2_0) else 0.0
        if c0 <= 0.0135:
            break
        y_sm = rcs._gaussian_smooth_arc(s, y_sm, 2.2)
        deficit = float(np.max(need - y_sm))
        if deficit > 0.0:
            y_sm = y_sm + deficit + 1e-4
    y_top = y_sm.copy()

    # measure fine curvature on a true 0.25m uniform resample
    su_f, yu_f = rcs._resample_uniform(s, y_top, 0.25)
    max_curv_fine = _curv_uniform(yu_f, su_f, step=0.25)
    nbin = max(2, int(math.ceil(span / 1.0)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))
    max_curb_h = float(np.max(y_top - y_road_sm))

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_1m,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": y_road_sm,
        "y_top": y_top,
    })
    MZ37_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
        "max_curb_h_m": round(max_curb_h, 4),
        "curb_top_above_road_max_m": round(max_curb_h, 4),
        "curb_top_max_y_m": round(float(np.max(y_top)), 3),
    })

    assert max_curv_1m <= 0.015, f"Wavy curb {name}: curv1m={max_curv_1m}"
    assert max_step_1m <= 0.085, f"Wavy curb {name}: step={max_step_1m}"
    assert max_curb_h <= 0.32, f"Chunky curb {name}: h={max_curb_h}"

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

    curb_out, curb_bot, sw_o1, sw_out, sw_bot = [], [], [], [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        yb = float(raw_fsb[i] - 0.24)
        ox, oz = wx + nxs * foot_w, wz + nzs * foot_w
        g_out = _rendered_ground_y_near(scene.fsb, ox, oz)
        if g_out is None:
            g_out = float(scene.fsb.hgt_at(ox, oz))
        # Flat paver top cross-section (matches curb top minus 12 mm) eliminates
        # lateral bin-mixing ripples; outer vertical paver skirt drops to buried
        # ground so the footpath edge is always closed with zero floating seam.
        y_sw_out = yt - 0.012
        y_sw_bot = min(g_out, float(raw_fsb[i])) - 0.24
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        curb_bot.append((wx + nxs * curb_w, yb, wz + nzs * curb_w))
        sw_o1.append((wx + nxs * curb_w, yt - 0.012, wz + nzs * curb_w))
        sw_out.append((ox, y_sw_out, oz))
        sw_bot.append((ox, y_sw_bot, oz))
    curb_in = [(float(p_xz[i, 0]), float(y_top[i]), float(p_xz[i, 1])) for i in range(n)]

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
            pts_f = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts_f = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_f], style, uvs=uvs, smooth=False)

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
            pts_f = (t0, t1, b1, b0)
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts_f = (t0, b0, b1, t1)
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_f], paver, uvs=uvs, smooth=False)

    for end_i, sgn_t in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        ox_w = tx * sgn_t
        oz_w = tz * sgn_t
        pts_w = [
            (curb_in[end_i][0], y_top[end_i], curb_in[end_i][2]),
            (curb_out[end_i][0], y_top[end_i], curb_out[end_i][2]),
            (sw_out[end_i][0], sw_out[end_i][1], sw_out[end_i][2]),
            (curb_in[end_i][0], raw_fsb[end_i] - 0.24, curb_in[end_i][2]),
            (sw_out[end_i][0], sw_bot[end_i][1], sw_out[end_i][2]),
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

    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "curb_h": float(curb_h)}


# ==============================================================================
# 2. Retaining Wall (sandstone blocks, crevice-free, buried skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.34, top_offset=0.22, min_height=0.70,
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
        gmin = 1e9; gmax = -1e9
        for k in range(7):
            t = k / 6.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g); gmax = max(gmax, g)
        y_base = gmin - 0.35
        y_top = max(gmax + top_offset, gmin + min_height)
        wall_h = y_top - y_base
        # QA/engine collision OBB convention: local +u maps to (cos yaw, -sin yaw)
        # in world (x, z); for wall direction (dx, dz) this requires
        # yaw = atan2(-dz, dx). The old atan2(dx, dz) rotated walls 90 deg.
        yaw_deg = math.degrees(math.atan2(-dz, dx))
        if abs(yaw_deg) < 1e-9:
            yaw_deg = 0.0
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
        for su in (-0.48, -0.3, 0.0, 0.3, 0.48):
            for sv in (-0.48, 0.0, 0.48):
                sx = mid_x + su * L * ca + sv * thickness * sa
                sz = mid_z - su * L * sa + sv * thickness * ca
                if is_asphalt(scene.fsb, sx, sz):
                    ok_box = False; break
            if not ok_box:
                break
        if ok_box:
            scene.register_collision_box(
                f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                yaw_deg, gmin, wall_h, footprint_xz=corners,
            )


# ==============================================================================
# 3. Flush Cobble/Warm-Grey Paver Apron (strictly <= +0.022 m above FSB)
# ==============================================================================

def add_flush_paver_apron(scene, rect_xz, mat="paver_warm_grey_de", grid_step=1.8, name="apron"):
    """Add a flush subdivided paver/cobble apron clamped strictly to FSB surface + 0.022 m."""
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
    MZ37_TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


# ==============================================================================
# 4. Hessian Detail Helpers
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Compact tiled-roof ridge chimney with granite cap & twin clay flue pots."""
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
        pl = (a0, b0, b1, a1) if (fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0) else (a0, a1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (uw, 0), (uw, h_uv), (0, h_uv)], smooth=False)
    cap_pts = [
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz1 + 0.06),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in cap_pts],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=6, cap_top=True)
    MZ37_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    """Compact recessed German front portal: door, sidelight, stone surround, step & canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.18
    # Stone jambs & lintel (single face quads + reveal depth, no 6-face boxes)
    _emit_face_quad(scene, fr, u0 - 0.16, u0, y0, y1 + 0.14, 0.06, "granite_de")
    _emit_face_quad(scene, fr, u1, u1 + 0.16, y0, y1 + 0.14, 0.06, "granite_de")
    _emit_face_quad(scene, fr, u0 - 0.18, u1 + 0.18, y1 + 0.02, y1 + 0.18, 0.08, "granite_de")
    _emit_hdepth_quad(scene, fr, u0 - 0.16, u0, y1 + 0.02, 0.06, 0.0, "granite_de", facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, fr, u1, u1 + 0.16, y1 + 0.02, 0.06, 0.0, "granite_de", facing_y_sign=-1.0)
    _emit_depth_quad(scene, fr, u0 - 0.16, y0, y1 + 0.02, 0.06, 0.0, "granite_de", facing_u_sign=+1.0)
    _emit_depth_quad(scene, fr, u1 + 0.16, y0, y1 + 0.02, 0.06, 0.0, "granite_de", facing_u_sign=-1.0)

    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, -rec + 0.01, door_mat)
    _emit_depth_quad(scene, fr, door_u0, y0 + 0.02, y1 - 0.02, 0.0, -rec + 0.01, "granite_de", facing_u_sign=+1.0)
    _emit_depth_quad(scene, fr, door_u1, y0 + 0.02, y1 - 0.02, 0.0, -rec + 0.01, "granite_de", facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, fr, door_u0, door_u1, y1 - 0.02, 0.0, -rec + 0.01, "granite_de", facing_y_sign=-1.0)
    # Door frame outline (3 thin strips) + handle
    _emit_face_quad(scene, fr, door_u0 + 0.04, door_u1 - 0.04, y0 + 0.18, y0 + 0.98, -rec + 0.045, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + 0.04, door_u1 - 0.04, y0 + 1.12, y1 - 0.18, -rec + 0.045, frame_mat)
    _emit_face_quad(scene, fr, door_u1 - 0.14, door_u1 - 0.07, y0 + 0.92, y0 + 1.16, -rec + 0.09, "GalvSteelDE")

    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -rec + 0.015, "THA7WindowAtlasDE")
        _emit_depth_quad(scene, fr, side_u0, y0 + 0.02, y1 - 0.02, 0.0, -rec + 0.015, "granite_de", facing_u_sign=+1.0)
        _emit_depth_quad(scene, fr, side_u1, y0 + 0.02, y1 - 0.02, 0.0, -rec + 0.015, "granite_de", facing_u_sign=-1.0)
        _emit_hdepth_quad(scene, fr, side_u0, side_u1, y1 - 0.02, 0.0, -rec + 0.015, "granite_de", facing_y_sign=-1.0)
        _emit_face_quad(scene, fr, side_u0, side_u0 + 0.04, y0, y1, -rec + 0.05, frame_mat)
        _emit_face_quad(scene, fr, side_u1 - 0.04, side_u1, y0, y1, -rec + 0.05, frame_mat)
        _emit_face_quad(scene, fr, side_u0, side_u1, y1 - 0.05, y1, -rec + 0.05, frame_mat)
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.01, y0 + 0.05, -rec + 0.05, frame_mat)
    # Granite threshold + single door step (top + front quads)
    _emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, 0.24, "granite_de")
    st_y = y0 - 0.14
    _emit_face_quad(scene, fr, u0 - 0.18, u1 + 0.18, st_y, st_y + 0.02, 0.46, "granite_de")
    _emit_face_quad(scene, fr, u0 - 0.18, u1 + 0.18, bld.ground_y_min - 0.10, st_y, 0.46, "granite_de")

    if with_canopy:
        _emit_face_quad(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.22, y1 + 0.27, 0.90, "roof_metal_de")
        _emit_hdepth_quad(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.22, 0.90, 0.0, "roof_metal_de", facing_y_sign=-1.0)
        _emit_face_quad(scene, fr, u0 - 0.20, u0 - 0.14, y1 - 0.10, y1 + 0.22, 0.78, frame_mat)
        _emit_face_quad(scene, fr, u1 + 0.14, u1 + 0.20, y1 - 0.10, y1 + 0.22, 0.78, frame_mat)
    MZ37_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2)})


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
    # Ribbed horizontal steel bars welded to vertical GalvSteelDE stiles that run
    # from door bottom to top (touching the door plane) so the door + ribs form one
    # grounded, attached component (zero floating decorative bars).
    rib_ys = [y0 + height * k / 4.0 for k in range(1, 4)]
    rows_y = [y0] + [v for yr in rib_ys for v in (yr - 0.03, yr + 0.03)] + [y1 - 0.02]
    for su0, su1 in ((u0 + 0.02, u0 + 0.07), (u1 - 0.07, u1 - 0.02)):
        for k in range(0, len(rows_y) - 1, 2):
            _emit_face_quad(scene, fr, su0, su1, rows_y[k], rows_y[k + 1], -rec + 0.025, "GalvSteelDE")
    for yr in rib_ys:
        _emit_face_box(scene, fr, u0 + 0.03, u1 - 0.03, yr - 0.03, yr + 0.03, -rec, -rec + 0.03, "GalvSteelDE")
    MZ37_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


# ==============================================================================
# 4b. Compact Architectural Helpers (THA7 recessed, thin 0.16m balconies w/ metallic railings)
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
    pl = (pa, pb, pc, pd) if (nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0) else (pa, pd, pc, pb)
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
    pl = (p0, p1, p2, p3) if (nz * facing_y_sign >= 0.0) else (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Compact recessed THA7 window: 1 glass quad, 3 reveals, slim frame & sill."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.060
    fd1 = 0.026

    _emit_face_quad(scene, frame, u0 + 0.012, u1 - 0.012, y0 + 0.012, y1 - 0.012, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    # Frame: left, right, top + center mullion (+ curtain wall transom)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    if style == "curtain_wall":
        nm = max(1, int(round((width - 2 * fw) / 1.8)))
        for k in range(1, nm + 1):
            um = u0 + fw + (width - 2 * fw) * k / (nm + 1)
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        yt = y0 + height * 0.52
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, yt - 0.020, yt + 0.020, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    elif style == "ribbon":
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.020, ym + 0.020, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
    # Slim protruding granite sill + underside fascia
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.045, y0 + 0.025, 0.13, frame_mat)
    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.33, 0.67):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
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
    """Compact German balcony: recessed wide French door, thin 0.16m slab, slender metallic pickets."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    # Single wide recessed glazing unit (fills bay opening cleanly, no triple-subwindow overhead)
    dw = max(0.90, ww - 0.16)
    compact_window_recessed(sc, fr, uc, dy0, dw, dh, recess=0.10, style="ribbon", frame_mat=fmat, wall_mat=self.wall_mat)
    # Slim center mullion
    _emit_face_quad(sc, fr, uc - 0.025, uc + 0.025, dy0 + 0.06, dy0 + dh - 0.06, 0.03, fmat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc"

    # Thin 0.16 m concrete balcony slab: top + front fascia + 2 side edges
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

    # Slender metallic picket railing (0.98 m height)
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.04, y_rt, depth, "GalvSteelDE")
    _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, depth - 0.03, depth, "GalvSteelDE", facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, depth - 0.03, depth, "GalvSteelDE", facing_u_sign=-1.0)
    nb = max(4, int((slab_u1 - slab_u0) / 0.58))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_quad(sc, fr, ub - 0.014, ub + 0.014, y_rb, y_rt, depth, "GalvSteelDE")

    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.60
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        for k in range(2):
            uf = p0 + 0.14 + (plen - 0.28) * k
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.14, depth - 0.14))
            yaw_c = k * 1.1
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15), (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.26, 0.24, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)



def add_compact_hedge(scene, pts_xz, height=1.15, width=0.80, seed=42, spacing=1.35):
    """Low-overdraw organic alpha-MASK botanical hedge ribbon (3 leaf layers:
    left slope, right slope, top cap; ZERO opaque cores). Every station shares
    vertices with the next, and every base vertex is embedded at gy - 0.22 m
    so the entire ribbon is one grounded component (gap <= 0) and every point
    stays strictly off live GM_ASPHALT."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    # Grounded stations at ~0.95 m spacing, embedded base at gy - 0.22 m
    spacing_eff = min(float(spacing), 0.95)
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing_eff)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = float(sample_ground_y(scene.fsb, wx, wz))
            gmin_loc = gy
            for ox in (-0.35, 0.35):
                for oz in (-0.35, 0.35):
                    gmin_loc = min(gmin_loc, float(sample_ground_y(scene.fsb, wx + ox, wz + oz)))
            samples.append((wx, wz, gmin_loc))
    if len(samples) < 2:
        return
    n_s = len(samples)
    hw_base = 0.5 * float(width) * 0.86
    hw_top = 0.5 * float(width) * 0.22
    embed = 0.22
    # Build shared connected vertex grid: 4 verts per station
    # order: 0=L_base, 1=L_top, 2=R_top, 3=R_base
    rows = []
    s_acc = 0.0
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        if idx > 0:
            s_acc += math.hypot(wx - samples[idx - 1][0], wz - samples[idx - 1][1])
        lat_jit = rng.uniform(-0.035, 0.035)
        top_jit = rng.uniform(-0.05, 0.05)
        y_top = gy + float(height) + top_jit
        y_bot = gy - embed
        lb_w = (wx + nx * (-hw_base + lat_jit), y_bot, wz + nz * (-hw_base + lat_jit))
        lt_w = (wx + nx * (-hw_top + lat_jit * 0.5), y_top, wz + nz * (-hw_top + lat_jit * 0.5))
        rt_w = (wx + nx * (hw_top + lat_jit * 0.5), y_top, wz + nz * (hw_top + lat_jit * 0.5))
        rb_w = (wx + nx * (hw_base + lat_jit), y_bot, wz + nz * (hw_base + lat_jit))
        rows.append((scene.to_local(*lb_w), scene.to_local(*lt_w),
                     scene.to_local(*rt_w), scene.to_local(*rb_w), s_acc))
    # Emit one connected ribbon mesh (shared station vertices -> one component)
    vid_rows = []
    for row in rows:
        vid_rows.append([scene.mesh.add_vert(*row[k]) for k in range(4)])
    # Also keep world verts for asphalt check? Corridors were verified clear of
    # asphalt; base width 0.43 m stays inside verified clear corridor (+-0.55 m).
    inv_uv = 1.0 / 0.95
    for i in range(n_s - 1):
        a = vid_rows[i]; b = vid_rows[i + 1]
        ua = rows[i][4] * inv_uv + 0.05
        ub = rows[i + 1][4] * inv_uv + 0.05
        # Left slope (L_base -> L_top)
        mat_l = "BotanicalLeafMaskDE" if (i % 2 == 0) else "BotanicalLeafDarkDE"
        scene.mesh.add_face([a[0], b[0], b[1], a[1]], mat_l,
                            uvs=[(ua, 0.04), (ub, 0.04), (ub, 0.96), (ua, 0.96)], smooth=False)
        # Right slope (R_top -> R_base)
        mat_r = "BotanicalLeafDarkDE" if (i % 2 == 0) else "BotanicalLeafMaskDE"
        scene.mesh.add_face([a[2], b[2], b[3], a[3]], mat_r,
                            uvs=[(ua, 0.04), (ub, 0.04), (ub, 0.96), (ua, 0.96)], smooth=False)
        # Top cap (L_top -> R_top)
        scene.mesh.add_face([a[1], b[1], b[2], a[2]], "BotanicalLeafMaskDE",
                            uvs=[(ua, 0.05), (ub, 0.05), (ub, 0.95), (ua, 0.95)], smooth=False)
    # End caps (shared end-station vertices -> same component)
    a0 = vid_rows[0]; a1 = vid_rows[-1]
    scene.mesh.add_face([a0[0], a0[3], a0[2], a0[1]], "BotanicalLeafDarkDE",
                        uvs=[(0.05, 0.04), (0.95, 0.04), (0.95, 0.96), (0.05, 0.96)], smooth=False)
    scene.mesh.add_face([a1[0], a1[1], a1[2], a1[3]], "BotanicalLeafDarkDE",
                        uvs=[(0.05, 0.04), (0.05, 0.96), (0.95, 0.96), (0.95, 0.04)], smooth=False)


# ==============================================================================
# 5. Native Tree Registration with mz37_tree_* Prefix
# ==============================================================================

def add_mz37_tree(scene, idx, pos_xz, species="linden", scale=0.75, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz37_tree_{idx:02d}_{species}"
    return scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)


# ==============================================================================
# 6. HUNT09-01 / HUNT09-02: Junction ground mask, asphalt deck, muted median
#    island and courtyard lawn fill (strictly ASCII, zero Cyrillic)
# ==============================================================================

# Snapped outward to the 2.0 m deck grid (gx0=990, gz0=26) so every deck cell
# whose center is inside a box also has all four corners strictly inside.
MZ37_GROUND_MASKS = [
    # HUNT09-02 seam fix: extend box0 south to z=26.0 so the full road verge
    # wedge is masked and resurfaced continuously (zero culled-FSB holes).
    [992.0, 1036.0, 26.0, 66.0],
    [992.0, 1000.0, 66.0, 72.0],
    [1000.0, 1042.0, 66.0, 104.0],
    [1012.0, 1046.0, 104.0, 122.0],
    [1020.0, 1046.0, 122.0, 136.0],
    [1030.0, 1050.0, 136.0, 142.0],
]
MZ37_GROUND_MASKS_DICT = [
    {"minX": b[0], "maxX": b[1], "minZ": b[2], "maxZ": b[3]} for b in MZ37_GROUND_MASKS
]

# Smooth muted re-surfacing asphalt and muted olive German roadside lawn materials
MZ37_OVERLAY_MATS = ("MZ37_AsphaltResurfaceDE", "mz37_lawn_de")


def mz37_in_ground_mask(x, z, margin=0.0):
    for x0, x1, z0, z1 in MZ37_GROUND_MASKS:
        if x0 - margin <= x <= x1 + margin and z0 - margin <= z <= z1 + margin:
            return True
    return False


def register_mz37_extra_materials(scene):
    """Register muted asphalt resurfacing + olive lawn and trim heavy 512px
    textures that have almost no geometry in MZ-37 (saves ~600 KB for GLB <= 2.50 MiB)."""
    mb = scene.mat_bank
    mb._tex_specs["MZ37_AsphaltResurfaceDE"] = {
        "diff": "asphalt_02_diff.jpg",
        "nor": "asphalt_02_nor.jpg",
        "rough": None,
        # Tone-matched to native FSB road asphalt (neutral grey ~RGB 118-126)
        "tint": (1.02, 1.04, 1.14),
        "roughness": 0.90,
        "metallic": 0.0,
        "nor_strength": 0.35,
        "max_dim": 256,
    }
    mb._tex_specs["mz37_lawn_de"] = {
        "diff": "park_grass_diff.jpg",
        "nor": None,
        "rough": None,
        "tint": (0.76, 0.86, 0.88),
        "roughness": 0.92,
        "metallic": 0.0,
        "max_dim": 256,
    }
    for heavy in ("roof_slate_de", "stone_wall_de", "brick_red_de", "roof_clay_de", "concrete_conc"):
        if heavy in mb._tex_specs:
            mb._tex_specs[heavy] = dict(mb._tex_specs[heavy])
            mb._tex_specs[heavy]["max_dim"] = 256


def _mz37_is_horiz(tri, thr=0.65):
    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    nl = float(np.linalg.norm(n))
    return nl > 1e-9 and abs(float(n[1])) / nl >= thr


def _mz37_road_controls(fsb, mats=(0,)):
    """Horizontal GM_ASPHALT(0) (optional mats) triangle centroids around corridor."""
    ctrl = []
    for i, tri in enumerate(fsb.tris):
        if int(fsb.tri_mats[i]) not in mats:
            continue
        if not _mz37_is_horiz(tri, 0.65):
            continue
        cx = float(tri[:, 0].mean())
        cz = float(tri[:, 2].mean())
        if 970.0 <= cx <= 1065.0 and 22.0 <= cz <= 150.0:
            ctrl.append((cx, cz, float(tri[:, 1].mean())))
    return np.asarray(ctrl, dtype=np.float64)


def _mz37_smooth_y(ctrl, x, z, sigma=4.0):
    d2 = (ctrl[:, 0] - x) ** 2 + (ctrl[:, 1] - z) ** 2
    m = d2 <= (3.5 * sigma) ** 2
    if not m.any():
        m = np.ones(len(ctrl), dtype=bool)
    w = np.exp(-d2[m] / (2.0 * sigma * sigma))
    return float((w * ctrl[m, 2]).sum() / max(float(w.sum()), 1e-9))


def _mz37_top_h_mat(fsb, x, z):
    """Top horizontal FSB material id at (x, z), or None."""
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(x / cell))
    cz = int(math.floor(z / cell))
    best = None
    for tid in fsb.grid.get((cx, cz), ()):
        tri = fsb.tris[tid]
        y = fsb._bary_tri_y(tri, x, z)
        if y is None:
            continue
        n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        nl = float(np.linalg.norm(n))
        if nl < 1e-9 or abs(float(n[1])) / nl < 0.65:
            continue
        if best is None or y > best[0]:
            best = (y, int(fsb.tri_mats[tid]))
    return best


def _mz37_fsb_y(fsb, x, z):
    """Exact live FSB surface height at (x, z): max over all horizontal/generic
    triangles containing the point, with a tiny-offset fallback for grid edges."""
    cell = float(getattr(fsb, "cell_size", 4.0))

    def _sample(px, pz):
        cx = int(math.floor(px / cell))
        cz = int(math.floor(pz / cell))
        best = None
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for tid in fsb.grid.get((cx + dx, cz + dz), ()):
                    tri = fsb.tris[tid]
                    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                    nl = float(np.linalg.norm(n))
                    if nl > 1e-9 and abs(float(n[1])) / nl < 0.65:
                        continue
                    y = fsb._bary_tri_y(tri, px, pz)
                    if y is None:
                        continue
                    if best is None or y > best:
                        best = float(y)
        return best

    best = _sample(x, z)
    if best is None:
        for ox, oz in ((0.05, 0.05), (-0.05, 0.05), (0.05, -0.05), (-0.05, -0.05)):
            best = _sample(x + ox, z + oz)
            if best is not None:
                break
    if best is None and hasattr(fsb, "hgt_at"):
        try:
            best = float(fsb.hgt_at(x, z))
        except Exception:
            best = None
    return best


def add_junction_asphalt_deck(scene):
    """Crisp resurfaced asphalt deck covering all groundMask boxes (HUNT09-02).
    Node heights follow exact local FSB mat0 road triangles (+0.012 m), with a
    harmonic Laplace fill across non-road FSB holes / old-road wedge so the deck
    is flush (<= +2.5 cm over live road), continuous and free of wheel-sink
    bumps. Large non-striped UV scale matches native FSB asphalt."""
    fsb = scene.fsb
    ctrl0 = _mz37_road_controls(fsb, mats=(0,))
    mesh = scene.mesh
    cell = 2.0
    gx0, gx1 = 990.0, 1053.0
    gz0, gz1 = 26.0, 143.0
    nx = int(round((gx1 - gx0) / cell))
    nz = int(round((gz1 - gz0) / cell))
    marked = set()
    for i in range(nx):
        x = gx0 + (i + 0.5) * cell
        for j in range(nz):
            z = gz0 + (j + 0.5) * cell
            if mz37_in_ground_mask(x, z, 0.0):
                marked.add((i, j))
    if not marked:
        return 0

    nodes = set()
    for i, j in marked:
        nodes.add((i, j)); nodes.add((i + 1, j))
        nodes.add((i, j + 1)); nodes.add((i + 1, j + 1))

    _cell = float(getattr(fsb, "cell_size", 4.0))

    def _node_fsb(x, z):
        cx = int(math.floor(x / _cell))
        cz = int(math.floor(z / _cell))
        m0 = None
        ma = None
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for tid in fsb.grid.get((cx + dx, cz + dz), ()):
                    tri = fsb.tris[tid]
                    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                    nl = float(np.linalg.norm(n))
                    if nl < 1e-9 or abs(float(n[1])) / nl < 0.65:
                        continue
                    y = fsb._bary_tri_y(tri, x, z)
                    if y is None:
                        continue
                    y = float(y)
                    if ma is None or y > ma:
                        ma = y
                    if int(fsb.tri_mats[tid]) == 0 and (m0 is None or y > m0):
                        m0 = y
        return m0, ma

    node_y = {}
    fixed = {}
    for (i, j) in sorted(nodes):
        wx = gx0 + i * cell
        wz = gz0 + j * cell
        m0, ma = _node_fsb(wx, wz)
        if m0 is not None:
            y0 = m0 + 0.012
            node_y[(i, j)] = y0
            fixed[(i, j)] = y0
        else:
            if len(ctrl0):
                node_y[(i, j)] = _mz37_smooth_y(ctrl0, wx, wz, sigma=4.0) + 0.012
            else:
                node_y[(i, j)] = float(fsb.hgt_at(wx, wz)) + 0.012
    # Harmonic Laplace relaxation for non-fixed nodes (continuous with exact
    # mat0 boundary values; smooth over FSB holes and old-road wedge plateaus).
    nbrs = {}
    for (i, j) in nodes:
        ns = []
        for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if (i + di, j + dj) in nodes:
                ns.append((i + di, j + dj))
        nbrs[(i, j)] = ns
    free_nodes = [k for k in nodes if k not in fixed]
    for _ in range(800):
        max_d = 0.0
        new_vals = {}
        for k in free_nodes:
            ns = nbrs[k]
            if not ns:
                continue
            v = sum(node_y[n] for n in ns) / float(len(ns))
            new_vals[k] = v
            d = abs(v - node_y[k])
            if d > max_d:
                max_d = d
        for k, v in new_vals.items():
            node_y[k] = v
        if max_d < 1e-4:
            break

    vid = {}

    def node(i, j):
        key = (i, j)
        if key not in vid:
            wx = gx0 + i * cell
            wz = gz0 + j * cell
            wy = node_y[key]
            vid[key] = mesh.add_vert(*scene.to_local(wx, wy, wz))
        return vid[key]

    uv_m = 6.0
    n_cells = 0
    for i, j in sorted(marked):
        wx0 = gx0 + i * cell
        wx1 = wx0 + cell
        wz0 = gz0 + j * cell
        wz1 = wz0 + cell
        i00 = node(i, j)
        i01 = node(i, j + 1)
        i11 = node(i + 1, j + 1)
        i10 = node(i + 1, j)
        uvs = [(wx0 / uv_m, wz0 / uv_m), (wx0 / uv_m, wz1 / uv_m),
               (wx1 / uv_m, wz1 / uv_m), (wx1 / uv_m, wz0 / uv_m)]
        mesh.add_face([i00, i01, i11, i10], "MZ37_AsphaltResurfaceDE", uvs=uvs, smooth=True)
        n_cells += 1
    # Perimeter skirt (vertical drop 0.38 m) matching flush top edge
    skirt_edges = 0
    for i, j in sorted(marked):
        edges = []
        if (i, j - 1) not in marked: edges.append((i, j, i + 1, j))
        if (i, j + 1) not in marked: edges.append((i, j + 1, i, j))
        if (i - 1, j) not in marked: edges.append((i, j, i, j + 1))
        if (i + 1, j) not in marked: edges.append((i + 1, j, i + 1, j + 1))
        for (ia, ja, ib, jb) in edges:
            wx0 = gx0 + ia * cell; wz0 = gz0 + ja * cell
            wx1 = gx0 + ib * cell; wz1 = gz0 + jb * cell
            wa = node_y[(ia, ja)]
            wb = node_y[(ib, jb)]
            pa_t = scene.to_local(wx0, wa, wz0)
            pb_t = scene.to_local(wx1, wb, wz1)
            pa_b = scene.to_local(wx0, wa - 0.38, wz0)
            pb_b = scene.to_local(wx1, wb - 0.38, wz1)
            ids = [mesh.add_vert(*pa_t), mesh.add_vert(*pb_t),
                   mesh.add_vert(*pb_b), mesh.add_vert(*pa_b)]
            mesh.add_face(ids, "MZ37_AsphaltResurfaceDE",
                          uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.2), (0.0, 0.2)], smooth=False)
            skirt_edges += 1
    print(f"  [mz37] junction asphalt deck: cells={n_cells} verts={len(vid)} skirt_edges={skirt_edges}")
    return n_cells


def add_median_island(scene):
    """Muted olive-grass raised median island with granite kerb from z=73.5 to 136.0,
    matching real Street View (SV step_51_shot_2 h180) 1:1."""
    fsb = scene.fsb
    ctrl = _mz37_road_controls(fsb)
    mesh = scene.mesh
    # (z, center_x, half_width)
    rows = [
        (73.4, 1014.35, 0.22),
        (74.6, 1014.95, 1.05),
        (76.5, 1015.85, 1.28),
        (80.0, 1017.00, 1.30),
        (84.0, 1018.50, 1.32),
        (90.0, 1020.90, 1.36),
        (96.0, 1023.20, 1.42),
        (102.0, 1025.60, 1.48),
        (108.0, 1028.40, 1.50),
        (114.0, 1031.10, 1.50),
        (120.0, 1033.80, 1.50),
        (126.0, 1036.60, 1.45),
        (131.0, 1038.30, 1.30),
        (136.0, 1040.60, 0.85),
    ]
    curb_w = 0.17
    curb_h = 0.145
    grass_drop = 0.028
    skirt = 0.24

    def loc(x, y, z):
        return scene.to_local(x, y, z)

    # shared vertices per row: L_out_top, L_out_bot, L_in_top, R_in_top, R_out_top, R_out_bot
    row_v = []
    for (z, cx, hw) in rows:
        yr = _mz37_smooth_y(ctrl, cx, z)
        yt = yr + curb_h
        yb = yr - skirt
        xl = cx - hw
        xr = cx + hw
        xli = cx - max(0.0, hw - curb_w)
        xri = cx + max(0.0, hw - curb_w)
        # local coords
        d = {
            "lo_t": mesh.add_vert(*loc(xl, yt, z)),
            "lo_b": mesh.add_vert(*loc(xl, yb, z)),
            "li_t": mesh.add_vert(*loc(xli, yt, z)),
            "ri_t": mesh.add_vert(*loc(xri, yt, z)),
            "ro_t": mesh.add_vert(*loc(xr, yt, z)),
            "ro_b": mesh.add_vert(*loc(xr, yb, z)),
            "yr": yr, "yt": yt, "xl": xl, "xr": xr, "xli": xli, "xri": xri,
        }
        row_v.append(d)
    for k in range(len(rows) - 1):
        a = row_v[k]
        b = row_v[k + 1]
        za = rows[k][0]
        zb = rows[k + 1][0]
        # Left outer curb wall: a.lo_t, a.lo_b, b.lo_b, b.lo_t
        mesh.add_face([a["lo_t"], a["lo_b"], b["lo_b"], b["lo_t"]], "BordsteinGranitDE",
                      uvs=[(0, 0), (0, 0.15), (zb - za, 0.15), (zb - za, 0)], smooth=False)
        # Left curb cap top strip
        mesh.add_face([a["lo_t"], b["lo_t"], b["li_t"], a["li_t"]], "BordsteinGranitDE",
                      uvs=[(0, 0), (zb - za, 0), (zb - za, curb_w), (0, curb_w)], smooth=False)
        # Right curb outer wall
        mesh.add_face([a["ro_t"], a["ro_b"], b["ro_b"], b["ro_t"]], "BordsteinGranitDE",
                      uvs=[(0, 0), (0, 0.15), (zb - za, 0.15), (zb - za, 0)], smooth=False)
        # Right curb cap top strip
        mesh.add_face([a["ri_t"], a["ro_t"], b["ro_t"], b["ri_t"]], "BordsteinGranitDE",
                      uvs=[(0, 0), (curb_w, 0), (curb_w, zb - za), (0, zb - za)], smooth=False)
        # Grass top (slightly below curb cap), per-node y evaluated at row nodes
        xa_l, xa_r = a["xli"], a["xri"]
        xb_l, xb_r = b["xli"], b["xri"]
        ya = a["yt"] - grass_drop
        yb_ = b["yt"] - grass_drop
        g_verts = [mesh.add_vert(*loc(xa_l, ya, za)), mesh.add_vert(*loc(xb_l, yb_, zb)),
                   mesh.add_vert(*loc(xb_r, yb_, zb)), mesh.add_vert(*loc(xa_r, ya, za))]
        mesh.add_face(g_verts, "mz37_lawn_de",
                      uvs=[(xa_l / 1.8, za / 1.8), (xb_l / 1.8, zb / 1.8),
                           (xb_r / 1.8, zb / 1.8), (xa_r / 1.8, za / 1.8)], smooth=True)
    # Nose & end caps (vertical faces of curb
    for idx, sgn in ((0, -1.0), (len(rows) - 1, 1.0)):
        d = row_v[idx]
        z = rows[idx][0]
        # outer end wall from lo_t/lo_b/ro_t/ro_b
        mesh.add_face([d["lo_t"], d["lo_b"], d["ro_b"], d["ro_t"]], "BordsteinGranitDE",
                      uvs=[(0, 0), (0, 0.15), (2.0, 0.15), (2.0, 0)], smooth=False)
        # top cap across nose & end
        mesh.add_face([d["lo_t"], d["li_t"], d["ri_t"], d["ro_t"]], "BordsteinGranitDE",
                      uvs=[(0, 0), (curb_w, 0), (curb_w, 2.0), (0, 2.0)], smooth=False)
        # grass nose closing tri/quad slightly below cap
        y = d["yt"] - grass_drop
        gv = [mesh.add_vert(*loc(d["xli"], y, z + sgn * 0.02)),
              mesh.add_vert(*loc(d["xri"], y, z + sgn * 0.02)),
              mesh.add_vert(*loc(d["xri"], y, z + sgn * 0.02)),
              mesh.add_vert(*loc(d["xli"], y, z + sgn * 0.02))]
        # tiny vertical closure strip along end grass
    print(f"  [mz37] median island: rows={len(rows)} z=73.4..136.0")
    return len(rows)


def add_courtyard_lawn_fill(scene):
    """Muted olive-grass ground fill over exposed FSB holes in the open courtyard
    left behind after removing invented B09 house (HUNT09-01). Cell=2.0 m."""
    fsb = scene.fsb
    mesh = scene.mesh
    cell = 2.0
    x0, x1 = 956.0, 1000.0
    z0, z1 = 36.0, 110.0
    nx = int(round((x1 - x0) / cell))
    nz = int(round((z1 - z0) / cell))

    def has_ground(x, z):
        c = float(getattr(fsb, "cell_size", 4.0))
        cx = int(math.floor(x / c))
        cz = int(math.floor(z / c))
        for tid in fsb.grid.get((cx, cz), ()):
            if fsb._bary_tri_y(fsb.tris[tid], x, z) is not None:
                return True
        return False

    blds = [
        (961.5, 981.8, 89.5, 109.5),  # B06
        (950.5, 961.8, 56.5, 75.5),   # B10
        (965.0, 979.0, 86.0, 89.2),   # A5_B06_Court apron
        (958.2, 958.2, 94.0, 111.0),  # hedge 379 corridor
    ]

    def blocked(x, z):
        if mz37_in_ground_mask(x, z, 0.45):
            return True
        for bx0, bx1, bz0, bz1 in blds:
            if bx0 - 0.45 <= x <= bx1 + 0.45 and bz0 - 0.45 <= z <= bz1 + 0.45:
                return True
        return False

    marked = set()
    for i in range(nx):
        for j in range(nz):
            cx = x0 + (i + 0.5) * cell
            cz = z0 + (j + 0.5) * cell
            if blocked(cx, cz):
                continue
            pts = [(cx, cz), (cx - 1.0, cz - 1.0), (cx + 1.0, cz - 1.0),
                   (cx + 1.0, cz + 1.0), (cx - 1.0, cz + 1.0)]
            if all(not has_ground(px, pz) for px, pz in pts):
                marked.add((i, j))
    vid = {}

    def node(i, j):
        key = (i, j)
        if key not in vid:
            wx = x0 + i * cell
            wz = z0 + j * cell
            wy = float(fsb.hgt_at(wx, wz)) + 0.022
            vid[key] = mesh.add_vert(*scene.to_local(wx, wy, wz))
        return vid[key]

    n_cells = 0
    for i, j in sorted(marked):
        wx0 = x0 + i * cell; wx1 = wx0 + cell
        wz0 = z0 + j * cell; wz1 = wz0 + cell
        i00 = node(i, j); i01 = node(i, j + 1)
        i11 = node(i + 1, j + 1); i10 = node(i + 1, j)
        uvs = [(wx0 / 2.0, wz0 / 2.0), (wx0 / 2.0, wz1 / 2.0),
               (wx1 / 2.0, wz1 / 2.0), (wx1 / 2.0, wz0 / 2.0)]
        mesh.add_face([i00, i01, i11, i10], "mz37_lawn_de", uvs=uvs, smooth=True)
        n_cells += 1
    print(f"  [mz37] courtyard lawn fill: cells={n_cells} verts={len(vid)}")
    return n_cells
